"""Calibrate the mixed preset: the weight of state firms among new firms that leaves state firms
with about 5% of employment (real economies: 0.5% to 8%).

Bisection on the log of the founding weight. The run of seed s uses the graph from
default_rng([s, 0, 0]) and the economy from default_rng([s, 1, 0]), the same for every weight,
so results do not depend on the number of worker processes.

Usage: uv run python -m experiments.economy.calibrate_mixed [--target 0.05] [--quick] [--workers N]
"""

import argparse
import json
import math
import os
import pathlib
import sys
import time
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.firms import type_shares
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import SystemConfig

SEEDS = (0, 1, 2, 3, 4)
TOLERANCE = 0.01  # "reached" when within one percentage point


def _run_one(args: tuple) -> float:
    weight, seed, n_agents, n_nodes, years, burn_in_years = args
    graph = build_graph(n_nodes, "random", np.random.default_rng([seed, 0, 0]))
    rng = np.random.default_rng([seed, 1, 0])
    system = SystemConfig(firm_type_weights=(1.0 - weight, 0.0, weight))
    economy = Economy(EconomyConfig(n_agents=n_agents), graph, rng, MIXED_ECONOMY_POLICY,
                      system=system)
    shares = []
    for month in range(years * 12):
        record = economy.step_month()
        if month >= burn_in_years * 12:
            shares.append(type_shares(record)["state"])
    return float(np.nanmean(shares)) if not np.all(np.isnan(shares)) else math.nan


def state_employment_share(weight: float, *, seeds: Sequence[int], n_agents: int = 2000,
                           n_nodes: int = 10, years: int = 20, burn_in_years: int = 5,
                           workers: int = 1) -> tuple[float, float]:
    """Mean and sd over seeds of the state firms' share of employed people, averaged over the
    months after burn-in, for the mixed preset with state weight `weight`."""
    if not 0.0 <= weight <= 1.0:
        raise ValueError(f"weight must be in [0, 1], got {weight}")
    if not 0 <= burn_in_years < years:
        raise ValueError(f"burn_in_years must be in [0, years), got {burn_in_years}")
    if len(seeds) == 0:
        raise ValueError("seeds must not be empty")
    tasks = [(weight, int(s), n_agents, n_nodes, years, burn_in_years) for s in seeds]
    if workers > 1 and len(tasks) > 1:
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
            values = list(pool.map(_run_one, tasks))
    else:
        values = [_run_one(t) for t in tasks]
    arr = np.array(values, dtype=float)
    return float(arr.mean()), float(arr.std(ddof=1)) if len(arr) > 1 else 0.0


def calibrate_state_weight(target: float, *, seeds: Sequence[int], lo: float = 0.0005,
                           hi: float = 0.05, iters: int = 8, **kw) -> dict:
    """Bisection on log weight for the state employment share `target`. Returns the closest
    weight evaluated and the search; `reached` if within one percentage point."""
    if not 0.0 < lo < hi <= 1.0:
        raise ValueError(f"need 0 < lo < hi <= 1, got lo={lo}, hi={hi}")
    if not 0.0 < target < 1.0:
        raise ValueError(f"target must be in (0, 1), got {target}")
    if iters < 1:
        raise ValueError(f"iters must be at least 1, got {iters}")
    evaluations: list[list[float]] = []
    a, b = math.log(lo), math.log(hi)
    for _ in range(iters):
        w = math.exp((a + b) / 2)
        mean, sd = state_employment_share(w, seeds=seeds, **kw)
        evaluations.append([w, mean, sd])
        if mean < target:
            a = math.log(w)
        else:
            b = math.log(w)
    best = min(evaluations, key=lambda e: abs(e[1] - target))
    return {"weight": best[0], "achieved_mean": best[1], "achieved_sd": best[2],
            "target": target, "evaluations": evaluations,
            "reached": abs(best[1] - target) <= TOLERANCE}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", type=float, default=0.05)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", default="results")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args()
    kw = dict(n_agents=500, years=6, burn_in_years=2) if args.quick else {}
    seeds = SEEDS[:2] if args.quick else SEEDS
    iters = 4 if args.quick else 8
    started = time.perf_counter()
    out = calibrate_state_weight(args.target, seeds=seeds, iters=iters, workers=args.workers, **kw)
    out["wall_seconds"] = time.perf_counter() - started
    out["seeds"] = list(seeds)
    out["quick"] = args.quick
    for w, m, s in out["evaluations"]:
        print(f"weight {w:.5f}  share {m:.4f} +- {s:.4f}", file=sys.stderr, flush=True)
    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "calibrate_mixed.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

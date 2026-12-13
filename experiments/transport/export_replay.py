"""Record the grid row of the transport experiment month by month, for the blog's 3D replay.

Re-runs the published runs of experiment B on the 6 x 6 grid (torus of 36 markets, pattern of
length 6 along the columns, size 0.3, shoppers blind to price (s 0) by default, reach 0.5, 10 seeds, held 24 months then followed 48,
and the fresh twins) with the same Task fields and generators as `transport.py`, so the runs are
the ones the results describe. Per month it keeps, averaged over the seeds:

- x at the start (after any placing) and at the end of the month, per market: money / mean - 1;
- the net jobs on each road: workers employed across it one way minus the other way.

It also recomputes the decay ratio three months after the last placing and D in the first and
steady held months, to check the replay against docs/results/15-transport.md.

Usage: uv run python -m experiments.transport.export_replay [--out path.json] [--workers 3]
"""
import argparse
import json
import math
import pathlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes import transport as tr
from econostockes.shocks import place_pattern
from experiments.transport.transport import (AFTER_MONTHS, AGENTS_PER_MARKET, BURN_IN_MONTHS,
                                             DECAY_MONTH, HELD_MONTHS, PATTERN_REACH, PATTERNS,
                                             SIZE, STEADY_FROM, Task, _Run)

def _row(sensitivity: float) -> tuple:
    """The published grid row at length 6 with this price sensitivity."""
    return next(r for r in PATTERNS if r[0] == "torus" and r[2] == 6 and r[3] == sensitivity)


def _task(seed_index: int, run: str, seed: int, row: tuple) -> Task:
    graph, k, length, sensitivity, size, _, _ = row
    held = HELD_MONTHS if run == "held" else 0
    return Task("patterns", PATTERNS.index(row), seed_index, seed, graph, k, AGENTS_PER_MARKET,
                sensitivity, BURN_IN_MONTHS, held + AFTER_MONTHS, reach=PATTERN_REACH, run=run,
                length=length, size=size, placings=held + 1, steady_from=STEADY_FROM)


def _record(args) -> dict:
    seed_index, run_name, seed, row = args
    task = _task(seed_index, run_name, seed, row)
    run = _Run(task)
    k, m, graph = task.n_markets, run.mean_money, run.graph
    pattern = tr.cosine_pattern(np.arange(k) % math.isqrt(k), task.length)
    shrink = tr.shrink_factor(task.length)
    edges = np.asarray(graph.edges)
    starts, ends, jobs_net, d_all = [], [], [], []
    placed = math.nan
    for month in run.months:
        if 1 <= month <= task.placings:
            place_pattern(run.economy, pattern, task.size)
        start, _, record = run.step()
        if month < 1:
            continue
        x0, x1 = start / m - 1.0, record.node_money / m - 1.0
        starts.append(x0)
        ends.append(x1)
        jobs = tr.jobs_between(record.agent_home, record.agent_class, record.agent_firm, k)
        jobs_net.append(jobs[edges[:, 0], edges[:, 1]] - jobs[edges[:, 1], edges[:, 0]])
        if month <= task.placings:
            placed = tr.pattern_size(x0, pattern)
            d_all.append(tr.diffusion_from_sizes(placed, tr.pattern_size(x1, pattern), shrink))
    after = [float(tr.pattern_size(e, pattern)) / placed for e in ends[task.placings - 1:]]
    return {"seed_index": seed_index, "run": run_name, "start": np.array(starts),
            "end": np.array(ends), "jobs": np.array(jobs_net, dtype=float), "d": d_all,
            "decay": after[DECAY_MONTH - 1], "edges": edges.tolist()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results/transport_replay.json"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--sensitivity", type=float, default=0.0, choices=(0.0, 0.5))
    args = parser.parse_args()
    row = _row(args.sensitivity)
    n_seeds = row[5]
    jobs = [(i, run, args.seed, row) for run in ("held", "fresh") for i in range(n_seeds)]
    with ProcessPoolExecutor(args.workers) as pool:
        runs = list(pool.map(_record, jobs))
    out: dict = {"row": {"graph": "torus", "n_markets": 36, "length": 6, "size": SIZE,
                         "price_sensitivity": args.sensitivity, "reach": PATTERN_REACH, "n_seeds": n_seeds,
                         "held_months": HELD_MONTHS, "after_months": AFTER_MONTHS,
                         "seed": args.seed},
                 "edges": runs[0]["edges"]}
    for name in ("held", "fresh"):
        mine = [r for r in runs if r["run"] == name]
        decay = np.array([r["decay"] for r in mine])
        entry = {key: np.round(np.mean([r[key] for r in mine], axis=0), 4).tolist()
                 for key in ("start", "end", "jobs")}
        entry["decay_ratio"] = {"mean": float(decay.mean()), "sd": float(decay.std(ddof=1))}
        if name == "held":
            d = np.array([r["d"] for r in mine])
            entry["d_first"] = {"mean": float(d[:, 0].mean()), "sd": float(d[:, 0].std(ddof=1))}
            steady = d[:, STEADY_FROM - 1:HELD_MONTHS].mean(axis=1)
            entry["d_steady"] = {"mean": float(steady.mean()), "sd": float(steady.std(ddof=1))}
        out[name] = entry
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, separators=(",", ":")))
    print(json.dumps({n: {k: v for k, v in out[n].items() if k not in ("start", "end", "jobs")}
                      for n in ("held", "fresh")}, indent=1))


if __name__ == "__main__":
    main()

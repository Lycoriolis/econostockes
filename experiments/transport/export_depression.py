"""Record one well-doing market on the 6 x 6 grid month by month, for the blog's model-vs-agents figure.

The owner's fluid picture: a well-doing company is a depression, and capital flows into it. The
agent version: the torus of 36 markets at the defaults of stage 4c (shoppers see prices, s 0.5,
mobility 0.05, 200 agents a market, 60 months of burn-in), with the productivity of one market
raised by `delta` (A = 1 + delta there, 1 elsewhere) from month 1 on, followed for `months`
months. Graph and economy generators are keyed as in stage 4c, with this experiment's own index,
so the runs are new runs, not a replay of a published row.

Per month it keeps, averaged over the seeds:
- x per market at the end of the month: money / mean - 1;
- owners per market over the mean number of owners a market, minus 1;
and per seed, x at the well-doing market and the mean x of its four neighbours, for error bars.

Usage: uv run python -m experiments.transport.export_depression [--out path.json] [--seeds 40]
       [--delta 0.4] [--months 120] [--workers 3]
"""
import argparse
import json
import math
import pathlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.record import CAPITALISTS

K, SIDE, AGENTS_PER_MARKET, BURN_IN = 36, 6, 200, 60
WELL = 3 * SIDE + 3                    # the well-doing market, at column 3, row 3
EXPERIMENT_INDEX = 7                   # this experiment's own key (stage 4c used 1 to 6)


def neighbours(node: int) -> list[int]:
    gx, gy = node % SIDE, node // SIDE
    return [((gx + dx) % SIDE) + ((gy + dy) % SIDE) * SIDE
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]


def _run(args) -> dict:
    seed_index, seed, delta, months = args
    graph = build_graph(K, "torus", np.random.default_rng([seed, 0, seed_index]))
    rng = np.random.default_rng([seed, EXPERIMENT_INDEX, 0, seed_index])
    economy = Economy(EconomyConfig(n_agents=K * AGENTS_PER_MARKET, price_sensitivity=0.5,
                                    mobility=0.05), graph, rng)
    total = economy.total_money()
    mean = total / K
    dial = np.ones(K)
    dial[WELL] = 1.0 + delta
    near = neighbours(WELL)
    xs, owners, at_well, at_near = [], [], [], []
    for month in range(1 - BURN_IN, months + 1):
        if month == 1:
            economy.set_market_productivity(dial)
        record = economy.step_month()
        if record.total_money != total:
            raise RuntimeError(f"total money changed in month {record.month}")
        if month < 0:
            continue
        x = record.node_money / mean - 1.0
        caps = np.bincount(record.agent_home[record.agent_class == CAPITALISTS], minlength=K)
        xs.append(x)
        owners.append(caps / max(caps.mean(), 1e-9) - 1.0)
        at_well.append(float(x[WELL]))
        at_near.append(float(x[near].mean()))
    return {"x": np.array(xs), "owners": np.array(owners), "well": at_well, "near": at_near}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default="depression_replay.json")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--seeds", type=int, default=40)
    p.add_argument("--delta", type=float, default=0.4)
    p.add_argument("--months", type=int, default=120)
    p.add_argument("--workers", type=int, default=3)
    a = p.parse_args()
    tasks = [(i, a.seed, a.delta, a.months) for i in range(a.seeds)]
    with ProcessPoolExecutor(a.workers) as pool:
        runs = list(pool.map(_run, tasks))
    x = np.mean([r["x"] for r in runs], axis=0)
    owners = np.mean([r["owners"] for r in runs], axis=0)
    well = np.array([r["well"] for r in runs])
    near = np.array([r["near"] for r in runs])
    se = lambda v: (v.std(axis=0, ddof=1) / math.sqrt(len(v))).tolist()  # noqa: E731
    out = {
        "settings": {"markets": K, "side": SIDE, "well": WELL, "delta": a.delta,
                     "price_sensitivity": 0.5, "mobility": 0.05, "agents_per_market":
                     AGENTS_PER_MARKET, "burn_in": BURN_IN, "months": a.months,
                     "seeds": a.seeds, "seed": a.seed},
        "x": np.round(x, 5).tolist(),                 # month 0 .. months, per market
        "owners": np.round(owners, 5).tolist(),
        "well": {"mean": well.mean(axis=0).round(5).tolist(), "se": np.round(se(well), 5).tolist()},
        "near": {"mean": near.mean(axis=0).round(5).tolist(), "se": np.round(se(near), 5).tolist()},
    }
    pathlib.Path(a.out).write_text(json.dumps(out))
    w, n = out["well"]["mean"], out["near"]["mean"]
    print(f"well: month 12 {w[12]:.3f}, 36 {w[min(36, a.months)]:.3f}, last {w[-1]:.3f}; "
          f"near: last {n[-1]:.3f}; se last {out['well']['se'][-1]:.3f}")


if __name__ == "__main__":
    main()

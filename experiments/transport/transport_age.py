"""The age control of stage 4b: is the faster decay after a hold the hold's, or the economy's age?

In the patterns experiment a held pattern is placed before each of months 1 to 25 and released,
and its decay is read over months 25 to 27; its fresh twin is placed once, before month 1, and
read over months 1 to 3. The two decays differ (the second sign of memory, document 15), but
they are read two years apart in the life of the economy. This control places the same pattern
once, before month 25, on an economy that saw no pattern before: a fresh pattern as old as the
released one. It runs the verdict's row (ring of 32, pattern 8 markets long, size 0.3, shoppers
blind to price, reach 0.5, 20 seeds) with that row's seed keys, so each control run shares its
five-year start with the held and fresh runs of the same seed.

Fixed before the runs. The measure is the decay ratio of the patterns experiment: the pattern's
size three months after its placing over the size placed. Two paired gaps, seed by seed, against
the stored values of `results/transport.json`: late - released (same age, with and without a
hold) and late - fresh (no hold, two years apart in age). They differ when the gap is beyond
three standard errors (design section 6). Reading: "hold" when late - released differs and
late - fresh does not; "age" when late - fresh differs and late - released does not; otherwise
"not separated". As a check on the keys, every fresh run is run again here and must reproduce
the stored fresh values exactly.

Usage: uv run python -m experiments.transport.transport_age [--quick] [--out results] [--workers N]
"""

import argparse
import json
import math
import os
import pathlib
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes import transport as tr
from econostockes.shocks import place_pattern
from experiments.common import log
from experiments.transport.transport import (DECAY_MONTH, PATTERN_REACH, PATTERNS, QUICK_SEEDS, Task,
                                             _paired, _Run, _ratio, _series, _sizes, _stat)

ROW = 2                         # the verdict's row in PATTERNS: ring of 32, length 8, s 0
PATTERN_SEED = 0                # the seed of the full run


def _after_from(task: Task, start: int) -> list:
    """The pattern placed once, before month `start`; its size over the size placed, by month
    from `start` on."""
    run = _Run(task)
    k, m = task.n_markets, run.mean_money
    pattern = tr.cosine_pattern(np.arange(k), task.length)
    after, placed = [], math.nan
    for month in run.months:
        if month == start:
            place_pattern(run.economy, pattern, task.size)
        begin, _, record = run.step()
        if month < start:
            continue
        if month == start:
            placed = tr.pattern_size(begin / m - 1.0, pattern)
        after.append(_ratio(tr.pattern_size(record.node_money / m - 1.0, pattern), placed))
    if run.unexplained:
        raise RuntimeError(f"{run.unexplained} coins unexplained in a month of {task.key}")
    return after


def _job(args) -> tuple:
    task, start = args
    started = time.perf_counter()
    return _after_from(task, start), time.perf_counter() - started


def run_age(out_dir, quick: bool = False, workers: int | None = None,
            stored: dict | None = None) -> dict:
    """Run the control and write `transport_age.json`. `stored` is the patterns row to compare
    with (by default row ROW of `out_dir/transport.json`); in quick mode the fresh and released
    values are run here instead."""
    out_dir = pathlib.Path(out_dir)
    sizes = _sizes(quick)
    graph, k, length, sensitivity, size, n, _ = PATTERNS[ROW]
    held, after = sizes["held_months"], sizes["after_months"]
    seeds = range(QUICK_SEEDS if quick else n)
    late_start = held + 1                     # the month the released pattern's decay starts

    def task(s, months, run, placings) -> Task:
        return Task("patterns", ROW, s, PATTERN_SEED, graph, k, sizes["agents_per_market"],
                    sensitivity, sizes["burn_in_months"], months, reach=PATTERN_REACH, run=run,
                    length=length, size=size, placings=placings,
                    steady_from=sizes["steady_from"])

    jobs = [(task(s, held + after, "late", 0), late_start) for s in seeds]
    jobs += [(task(s, after, "fresh", 1), 1) for s in seeds]
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers or os.cpu_count() or 1) as pool:
        outs = []
        for i, out in enumerate(pool.map(_job, jobs)):
            outs.append(out)
            t = jobs[i][0]
            log(f"  [{i + 1}/{len(jobs)}] seed {t.seed_index} {t.run}: {out[1]:.1f} s")
    late = [o[0] for o in outs[:len(seeds)]]
    fresh_again = [o[0] for o in outs[len(seeds):]]

    if stored is None and not quick:
        stored = json.loads((out_dir / "transport.json").read_text())["patterns"]["rows"][ROW]
    if stored is None:                        # quick: the released and fresh runs, made here
        from experiments.transport.transport import _pattern_run
        released, fresh = [], []
        for s in seeds:
            for t, into in ((task(s, held + after, "held", held + 1), released),
                            (task(s, after, "fresh", 1), fresh)):
                into.append(_pattern_run(t, _Run(t))["after"][DECAY_MONTH - 1])
    else:
        released = stored["held"]["after"]["decay_ratio"]["values"]
        fresh = stored["fresh"]["after"]["decay_ratio"]["values"]

    ratio = [path[DECAY_MONTH - 1] for path in late]
    again = [path[DECAY_MONTH - 1] for path in fresh_again]
    hold, age = _paired(ratio, released), _paired(ratio, fresh)
    differs = {name: bool(abs(gap["in_se"]) > 3) for name, gap in (("hold", hold), ("age", age))}
    reading = ("hold" if differs["hold"] and not differs["age"] else
               "age" if differs["age"] and not differs["hold"] else "not separated")
    result = {
        "settings": {**sizes, "row": ROW, "graph": graph, "n_markets": k, "length": length,
                     "price_sensitivity": sensitivity, "reach": PATTERN_REACH, "size": size,
                     "n_seeds": len(seeds), "seed": PATTERN_SEED, "quick": quick,
                     "late_start": late_start, "decay_month": DECAY_MONTH},
        "late": {"by_month": _series(late), "decay_ratio": _stat(ratio)},
        "released": _stat(released), "fresh": _stat(fresh),
        "late_minus_released": hold, "late_minus_fresh": age,
        "fresh_reproduced": {"largest_gap": float(np.max(np.abs(np.subtract(again, fresh)))),
                             "exact": bool(np.array_equal(again, fresh))},
        "differs": differs, "reading": reading,
        "wall_seconds": time.perf_counter() - started,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "transport_age.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    result = run_age(args.out, quick=args.quick, workers=args.workers)
    for key in ("late_minus_released", "late_minus_fresh"):
        gap = result[key]
        print(f"{key}: {gap['mean']:+.4f} ± {gap['sd']:.4f} ({gap['in_se']:+.2f} se)")
    print(f"fresh reproduced exactly: {result['fresh_reproduced']['exact']}; "
          f"reading: {result['reading']}")


if __name__ == "__main__":
    main()

"""Stage 4d: founders chase returns.

See docs/superpowers/specs/2026-12-12-founders-chase-returns-design.md, section 7.

The pilot (section 7.0): can a founder comparing its own market's recent owner return with one
neighbour's see which market is the more productive? On stage 4c's default row (ring of 32,
delta 0.2, L 16, s 0.5, `mobility` 0.05), 10 seeds, the economies are exactly stage 4c's: each run
is `transport_c.Task("returns", 6, j, seed, ...)`, the same rng keys, run by
`transport_c._returns_run`, with no model change. The step is wrapped, read-only and drawing
nothing (as in `experiments/check_r1_employers.py`), to keep each month's owner revenue and wages
per market (`transport_c._owner_sums`) from month 1 (the dial's first month) to the last. From
them, for W in 3, 12 and 36 months and the estimators "sums" and "mean",
`transport.published_return` gives R-hat at the end of each month (nan until W months are seen),
and `transport.aim_rate` the share of (month, edge) comparisons over the steady window in which
R-hat is higher at the end with the higher A_i (the dial actually used), over the steepest half of
the edges and over all of them. Per seed and pooled over seeds (the mean of the seeds' rates).
Beside them, for the report's signal to noise: per market the mean and sd over the steady window
of the monthly coin return (revenue - wages) / wages, and per (W, estimator) the gap between
neighbours of the window-mean R-hat, signed toward the higher A_i, and the sd of R-hat over the
window. `transport.pilot_choice` on the pooled steepest-half rates gives the choice: (W, estimator)
or None, which stops the stage (section 7.0).

The main runs (section 7.1) come after the pilot's choice is written into FOUNDER_SIGNAL.

Usage: uv run python -m experiments.transport.founders [--quick] [--only pilot|main ...] [--out results]
           [--seed 0] [--workers N]
By default the pilot alone while FOUNDER_SIGNAL is None, else the main runs; `--only` names them
explicitly. Writes `founders.json` in the output folder.
"""

import argparse
import json
import math
import os
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

if __package__ in (None, ""):          # run as a file: make the `experiments` package importable
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402

from econostockes import transport as tr  # noqa: E402
from experiments.transport import transport_c as tc  # noqa: E402
from experiments.transport.transport import _clean  # noqa: E402
from experiments.common import log, nanmean  # noqa: E402

EXPERIMENTS = ("pilot", "main")

# The pilot's choice (spec 7.0), written here before the main runs: (W, estimator), or None while
# the pilot has not run or if it found no usable signal. STAGE_STOPPED: True if the pilot stopped
# the stage, None until the pilot has run.
# Set by the pilot, spec 7.0 (2026-12-12): no window reaches an aim rate of 0.60 (best 0.5387,
# 36 months, window sums), so the stage stops at the pilot.
FOUNDER_SIGNAL: tuple[int, str] | None = None
STAGE_STOPPED: bool | None = True

PILOT_SETTING = (0.2, 16, 0.5, 0.05)                   # (delta, L, s, mobility): the default row
PILOT_SETTING_INDEX = tc.RETURNS_SETTINGS.index(PILOT_SETTING)
PILOT_SEEDS = 10
PILOT_WINDOWS = (3, 12, 36)
PILOT_ESTIMATORS = ("sums", "mean")
AIM_THRESHOLD = 0.6


def _key(w: int, estimator: str) -> str:
    return f"{w} {estimator}"


def _steepest(dial, edges) -> np.ndarray:
    """The edges `transport.aim_rate` keeps with steepest_half: the ceil(E / 2) largest |dA|."""
    d_a = dial[edges[:, 1]] - dial[edges[:, 0]]
    return np.argsort(-np.abs(d_a), kind="stable")[: math.ceil(len(edges) / 2)]


def _sd(a) -> np.ndarray:
    """Per column, the sd (ddof 0) of the finite values; nan where there are none (no warning)."""
    a = np.asarray(a, dtype=float)
    ok = np.isfinite(a)
    n = ok.sum(axis=0)
    mean = nanmean(np.where(ok, a, np.nan), axis=0)
    dev = np.where(ok, a - mean, 0.0)
    out = np.full(n.shape, np.nan)
    np.divide((dev * dev).sum(axis=0), n, out=out, where=n > 0)
    return np.sqrt(out)


# ----- the pilot -----------------------------------------------------------------------------

def _pilot_tasks(seed: int, quick: bool) -> list:
    """Stage 4c's default-row tasks (`transport_c._plan`'s returns row 6), seed indices 0 .. 9."""
    sizes = tc._sizes(quick)
    agents, burn = sizes["agents_per_market"], sizes["burn_in_months"]
    months = tc.QUICK_MONTHS - burn if quick else tc.RETURNS_MONTHS
    steady_from = months - (tc.QUICK_RETURNS_WINDOW if quick else tc.RETURNS_WINDOW) + 1
    delta, length, s, mobility = PILOT_SETTING
    n_seeds = tc.QUICK_SEEDS if quick else PILOT_SEEDS
    return [tc.Task("returns", PILOT_SETTING_INDEX, j, seed, "ring", tc.RETURNS_MARKETS, 0,
                    agents, s, burn, months, mobility=mobility, delta=delta, length=length,
                    steady_from=steady_from, record_spenders=True)
            for j in range(n_seeds)]


def _pilot_one(task) -> dict:
    """One pilot run: stage 4c's returns run, the step wrapped to keep each month's owner revenue
    and wages per market, months 1 .. task.months (row t - 1 is month t)."""
    started = time.perf_counter()
    run = tc._Run(task)
    k = task.n_markets
    revenue, wages = [], []
    state = {"month": min(run.months) - 1}
    step = run.step

    def kept_step():
        state["month"] += 1
        record = step()
        if state["month"] >= 1:
            rev, wag = tc._owner_sums(record, k)
            revenue.append(rev)
            wages.append(wag)
        return record

    run.step = kept_step
    out = tc._returns_run(task, run)
    revenue, wages = np.array(revenue), np.array(wages)
    assert revenue.shape == (task.months, k)
    dial = task.dial_scale * tc._dial(task.delta, task.length, k)
    edges = np.asarray(run.graph.edges)
    steady = slice(task.steady_from - 1, None)          # rows of months steady_from .. months
    steep = _steepest(dial, edges)
    toward = np.sign(dial[edges[:, 1]] - dial[edges[:, 0]])

    paid = wages[steady] > 0
    monthly = np.full(paid.shape, np.nan)
    np.divide(revenue[steady] - wages[steady], wages[steady], out=monthly, where=paid)
    by_signal = {}
    for w in PILOT_WINDOWS:
        for e in PILOT_ESTIMATORS:
            r_hat = tr.published_return(revenue, wages, w, e)
            mean_r = nanmean(r_hat[steady], axis=0)
            gap = toward * (mean_r[edges[:, 1]] - mean_r[edges[:, 0]])
            by_signal[_key(w, e)] = {
                "steepest_half": tr.aim_rate(r_hat, dial, edges, steady, steepest_half=True),
                "all_edges": tr.aim_rate(r_hat, dial, edges, steady, steepest_half=False),
                "gap_steepest_half": nanmean(gap[steep]),
                "gap_all_edges": nanmean(gap),
                "r_hat_sd": nanmean(_sd(r_hat[steady]))}
    return {"x": out["x"], "sizes": {"money": out["sizes"]["money"],
                                     "coin_return": out["sizes"]["coin_return"]},
            "signal": by_signal,
            "monthly_return_mean": nanmean(monthly, axis=0).tolist(),
            "monthly_return_sd": _sd(monthly).tolist(),
            "months_without_wages": int((~paid).sum()),
            "seconds": time.perf_counter() - started}


def _pilot_result(tasks: list, runs: list, quick: bool, seed: int) -> dict:
    """Per (W, estimator): the aim rates pooled (mean over seeds) and per seed, the signal-to-noise
    readouts; the choice by `transport.pilot_choice` on the pooled steepest-half rates."""
    aim, signal_to_noise, pooled = {}, {}, {}
    for w in PILOT_WINDOWS:
        for e in PILOT_ESTIMATORS:
            key = _key(w, e)
            seeds = [r["signal"][key] for r in runs]
            steepest = [s["steepest_half"] for s in seeds]
            every = [s["all_edges"] for s in seeds]
            aim[key] = {"steepest_half": float(np.mean(steepest)),
                        "all_edges": float(np.mean(every)),
                        "steepest_half_by_seed": steepest, "all_edges_by_seed": every}
            pooled[(w, e)] = aim[key]["steepest_half"]
            signal_to_noise[key] = {
                name: {"mean": nanmean([s[name] for s in seeds]),
                       "by_seed": [s[name] for s in seeds]}
                for name in ("gap_steepest_half", "gap_all_edges", "r_hat_sd")}
    sd = np.array([r["monthly_return_sd"] for r in runs])
    mean = np.array([r["monthly_return_mean"] for r in runs])
    choice = tr.pilot_choice(pooled, threshold=AIM_THRESHOLD)
    t = tasks[0]
    delta, length, s, mobility = PILOT_SETTING
    return {
        "settings": {"setting_index": PILOT_SETTING_INDEX, "delta": delta, "length": length,
                     "price_sensitivity": s, "mobility": mobility, "n_markets": t.n_markets,
                     "agents_per_market": t.agents_per_market, "burn_in_months": t.burn_in,
                     "months": t.months, "steady_from": t.steady_from, "n_seeds": len(tasks),
                     "seed": seed, "quick": quick, "windows": list(PILOT_WINDOWS),
                     "estimators": list(PILOT_ESTIMATORS), "threshold": AIM_THRESHOLD,
                     "note": "stage 4c's default-row economies (experiment key returns, setting "
                             "index 6, seed indices from 0); R-hat at month t from months "
                             "t - W + 1 .. t, revenue and wages kept from month 1; aim rates "
                             "over months steady_from .. months, ties and nan as misses; "
                             "pooled rate = mean of the seeds' rates; gaps signed toward the "
                             "higher A_i"},
        "aim_rate": aim,
        "choice": None if choice is None else [choice[0], choice[1]],
        "signal_to_noise": {
            "monthly_return": {"mean_by_market": nanmean(mean, axis=0).tolist(),
                               "sd_by_market": nanmean(sd, axis=0).tolist(),
                               "sd_mean": nanmean(sd),
                               "mean_by_seed": mean.tolist(), "sd_by_seed": sd.tolist(),
                               "months_without_wages_by_seed":
                                   [r["months_without_wages"] for r in runs]},
            "published_return": signal_to_noise},
        "x_by_seed": [r["x"] for r in runs],
        "x_seed0": runs[0]["x"],
        "sizes_by_seed": [r["sizes"] for r in runs],
        "seconds_by_seed": [r["seconds"] for r in runs]}


def default_x_seed0(result: dict) -> list:
    """The x series of the first seed of stage 4c's default returns row (setting index 6), from a
    `transport_c.run_transport_c` result (quick or full: stored the same way)."""
    return result["returns"]["rows"][PILOT_SETTING_INDEX]["series"]["x"]["by_seed"][0]


# ----- driver --------------------------------------------------------------------------------

def _default_only() -> tuple:
    """The pilot alone while FOUNDER_SIGNAL is None, else the main runs."""
    return ("pilot",) if FOUNDER_SIGNAL is None else ("main",)


def _map(fn, tasks: list, workers: int) -> list:
    started = time.perf_counter()
    order = sorted(range(len(tasks)), key=lambda i: -tasks[i].n_agents * tasks[i].total_months)
    results: list = [None] * len(tasks)

    def keep(done: int, i: int, out: dict) -> None:
        results[i] = out
        t = tasks[i]
        log(f"  [{done + 1}/{len(tasks)}] {t.label} seed {t.seed_index}: {out['seconds']:.1f} s "
            f"({time.perf_counter() - started:.0f} s elapsed)")

    if workers == 1:
        for done, i in enumerate(order):
            keep(done, i, fn(tasks[i]))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for done, (i, out) in enumerate(zip(order, pool.map(fn, [tasks[i] for i in order]))):
                keep(done, i, out)
    return results


def run_founders(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0,
                 workers: int | None = None, only=None) -> dict:
    """Run the parts in `only` ("pilot", "main"); write `founders.json` and return what it holds.
    `only` None means the pilot alone while FOUNDER_SIGNAL is None. `main` raises while
    FOUNDER_SIGNAL is None. An undefined value is None in the file and the result."""
    if only is None:
        only = _default_only()
    unknown = set(only) - set(EXPERIMENTS)
    if unknown:
        raise ValueError(f"only must name parts from {EXPERIMENTS}, got {sorted(unknown)}")
    if "main" in only:
        if FOUNDER_SIGNAL is None:
            raise RuntimeError("main needs FOUNDER_SIGNAL: run the pilot, apply its rule "
                               "(spec 7.0) and write the choice into FOUNDER_SIGNAL first")
        raise NotImplementedError("the main runs are not built yet (stage 4d, Task 5)")
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    workers = workers or os.cpu_count() or 1
    started = time.perf_counter()
    result: dict = {}
    if "pilot" in only:
        tasks = _pilot_tasks(seed, quick)
        runs = _map(_pilot_one, tasks, workers)
        result["pilot"] = _pilot_result(tasks, runs, quick, seed)
    result["wall_seconds"] = time.perf_counter() - started
    result["workers"] = workers
    undefined: list = []
    result = json.loads(json.dumps(_clean(result, undefined)))
    if undefined:
        log(f"note: {len(undefined)} undefined values recorded as null, e.g. {undefined[:3]}")
    (out_dir / "founders.json").write_text(json.dumps(result, indent=1))
    log(f"wall time {result['wall_seconds']:.1f} s with {workers} workers")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--only", nargs="+", choices=EXPERIMENTS, default=None, metavar="NAME",
                        help=f"parts to run, from {', '.join(EXPERIMENTS)}; default: the pilot "
                             "alone while FOUNDER_SIGNAL is None, else main (now: "
                             f"{' '.join(_default_only())})")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    result = run_founders(args.out, quick=args.quick, seed=args.seed, workers=args.workers,
                          only=None if args.only is None else tuple(args.only))
    if "pilot" in result:
        p = result["pilot"]
        for key, v in p["aim_rate"].items():
            log(f"pilot: W {key}: aim rate {v['steepest_half']} (steepest half), "
                f"{v['all_edges']} (all edges)")
        log(f"pilot: choice {p['choice']}" if p["choice"] is not None
            else "pilot: no rate reaches the threshold; the stage stops at the pilot")


if __name__ == "__main__":
    main()

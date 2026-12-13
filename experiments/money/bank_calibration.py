"""Calibration of the several-banks stage (plan A): the deposit cover.

`cover`: rung 7 of the causal-credit ladder with one bank, five seeds (100-104). Each seed gives
the 99th percentile of agents' money at the end of month 60 (record 59), in month-12 prices,
round(p99 x I12 / I60) with I the price index (the cover is indexed each January from its
month-12 base, so the base must not carry the prices of month 60 as well; preflight S11). The
cover is the rounded mean over seeds; it is stored as `banking.DEPOSIT_COVER_COINS`. Quick runs
use 300 agents and 4 nodes (60 months too, so record 59 exists; preflight S5).

`switch` (Task 12, spec call 4b-a): `switch_cost` of the logit bank choice, fitted on the same
seeds to a household switching rate of 4% a year (`banking_measures.switching_rate`, records 12 to
59) in `LAYER2`, the one free parameter; the firm rate at the fit is reported, not fitted.
Bisection of [0, 20] in 10 halvings (the rate falls as the cost rises), on the mean over seeds;
the fit, rounded to 2 decimals, is `banking.CALIBRATED_SWITCH_COST`. Calibration only: the results
of the several-banks experiment come from fresh seeds.

Usage: uv run python -m experiments.money.bank_calibration cover|switch [--quick] [--workers 8]
       [--out results]
"""

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes.banking import BankingConfig
from econostockes.banking_measures import switching_rate
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import SYSTEMS
from experiments.money.credit_causes import FULL, QUICK, TOP_RUNG, _build, arm_config
from experiments.money.money_smoke import DENSITY
from experiments.common import add_common_args

SEEDS = (100, 101, 102, 103, 104)
MONTHS = 60
QUANTILE = 99
REF_MONTH = 12  # the cover's prices: the end of month 12 (record 11)

# Layer 2 on rung 7: ten banks, mixed footprints, and every layer-2 switch (no `switch_cost`).
LAYER2 = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors",
              bank_footprints="mixed", dgs_enabled=True, clearing_enabled=True,
              bank_choice_enabled=True, second_lender=True, large_exposure_cap=0.25,
              main_bank_pricing=True, deposit_rates=True)
SWITCH_TARGET = 0.04
SWITCH_RANGE = (0.0, 20.0)
HALVINGS = 10


def cover_for_seed(seed: int, quick: bool = False) -> int:
    """round(p99 of agent_money at record 59 x I12 / I60) for one seed of rung 7, one bank."""
    size = dict(QUICK if quick else FULL, months=MONTHS)
    econ, money = arm_config(TOP_RUNG)
    economy = _build(seed, size, econ, money)
    records = [economy.step_month() for _ in range(MONTHS)]
    p99 = round(float(np.percentile(records[MONTHS - 1].agent_money, QUANTILE)))
    ref = records[REF_MONTH - 1].monetary.price_index
    last = records[MONTHS - 1].monetary.price_index
    if not (np.isfinite(ref) and np.isfinite(last) and last > 0):
        raise ValueError(f"the price index is not known at month {REF_MONTH} and {MONTHS}")
    return round(p99 * ref / last)


def calibrate_cover(seeds: tuple[int, ...] = SEEDS, quick: bool = False) -> int:
    """The rounded mean over `seeds` of `cover_for_seed`."""
    return round(float(np.mean([cover_for_seed(s, quick) for s in seeds])))


def build_layer2(seed: int, size: dict, switch_cost: float) -> Economy:
    """Rung 7 with `LAYER2` and the given `switch_cost`, on the graph and keys of `_build`."""
    econ, money = arm_config(TOP_RUNG)
    graph = build_graph(size["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    return Economy(EconomyConfig(n_agents=size["n_agents"], **econ), graph, rng,
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                   banking=BankingConfig(**LAYER2, switch_cost=switch_cost))


def switching_rates(task: tuple[float, int, bool]) -> tuple[float, float]:
    """(household, firm) switching rates of one 60-month run: (switch_cost, seed, quick)."""
    cost, seed, quick = task
    size = dict(QUICK if quick else FULL, months=MONTHS)
    economy = build_layer2(seed, size, cost)
    records = [economy.step_month() for _ in range(MONTHS)]
    return (switching_rate(records, "households"), switching_rate(records, "firms"))


def household_rate(cost: float, seed: int, quick: bool = False) -> float:
    return switching_rates((cost, seed, quick))[0]


def fit_switch_cost(seeds: tuple[int, ...] = SEEDS, quick: bool = False, workers: int = 1,
                    log=lambda text: None) -> dict:
    """Bisect `SWITCH_RANGE` for the cost at which the mean household rate is `SWITCH_TARGET`.

    Returns the rounded fit, the search path (cost, mean household rate) and the household and
    firm rates per seed at the fit (one more run of each seed there)."""
    pool = ProcessPoolExecutor(workers) if workers > 1 else None
    run = (lambda tasks: list(pool.map(switching_rates, tasks))) if pool else \
        (lambda tasks: [switching_rates(t) for t in tasks])
    try:
        lo, hi = SWITCH_RANGE
        path = []
        for _ in range(HALVINGS):
            mid = (lo + hi) / 2
            rates = run([(mid, s, quick) for s in seeds])
            mean = float(np.mean([r[0] for r in rates]))
            path.append((mid, mean))
            log(f"cost {mid:.4f}: household rate {mean:.4f}")
            lo, hi = (mid, hi) if mean > SWITCH_TARGET else (lo, mid)
        fit = round((lo + hi) / 2, 2)
        rates = run([(fit, s, quick) for s in seeds])
    finally:
        if pool:
            pool.shutdown()
    return {"switch_cost": fit, "path": path,
            "household_rate": dict(zip(seeds, (r[0] for r in rates))),
            "firm_rate": dict(zip(seeds, (r[1] for r in rates)))}


def calibrate_switch_cost(seeds: tuple[int, ...] = SEEDS, quick: bool = False) -> float:
    """The fitted `switch_cost` (see `fit_switch_cost`)."""
    return fit_switch_cost(seeds, quick)["switch_cost"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("cover", "switch"))
    add_common_args(parser)
    args = parser.parse_args()
    if args.command == "switch":
        fit = fit_switch_cost(SEEDS, args.quick, args.workers,
                              lambda t: print(t, file=sys.stderr, flush=True))
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "bank_switch_cost.json").write_text(json.dumps(
            {"seeds": SEEDS, "quick": args.quick, "target": SWITCH_TARGET, **fit}, indent=2))
        print(f"switch cost: {fit['switch_cost']}; household {fit['household_rate']}; "
              f"firm {fit['firm_rate']}", file=sys.stderr)
        return
    per_seed = {}
    for s in SEEDS:
        per_seed[s] = cover_for_seed(s, args.quick)
        print(f"seed {s}: {per_seed[s]}", file=sys.stderr, flush=True)
    cover = round(float(np.mean(list(per_seed.values()))))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "bank_cover.json").write_text(json.dumps(
        {"seeds": SEEDS, "quick": args.quick, "per_seed": per_seed, "cover": cover}, indent=2))
    print(f"deposit cover: {cover}", file=sys.stderr)


if __name__ == "__main__":
    main()

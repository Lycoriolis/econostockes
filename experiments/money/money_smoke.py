"""Smoke run of every money and credit arm (stage 3, plan 3a, task 11).

One seed of each arm: bank off, price response only, firm credit, household credit, both, a
fixed policy rate, a state-owned bank, issuance at a fixed rate, and three path arms that replay
the "both" arm's net monthly money change by issuance (to everyone, the treasury, employers),
plus a pulse. Capitalism with the mixed-economy policy on a random graph. The numbers are
one-seed and uncalibrated: they are reported, nothing is tuned. Calibration targets are copied
from spec section 5 (docs/superpowers/specs/2026-11-20-money-and-inflation-design.md), which
takes them from reports/Bank credit and inflation in ABM.md.

Usage: uv run python -m experiments.money.money_smoke [--quick] [--seed 0] [--out results]
"""

import argparse
import dataclasses
import json
import math
import pathlib
import time

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.inflation import (
    annual_growth,
    capitalist_closure_rate,
    credit_summary,
    net_gini,
    net_mobility,
    net_top_share,
    real_net_wealth,
)
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.record import UNEMPLOYED
from econostockes.system import SYSTEMS
from econostockes.timeseries import output_per_head
from experiments.common import log

ARMS: tuple[str, ...] = (
    "off", "no_bank", "firm_credit", "household_credit", "both", "fixed_rate", "state_bank",
    "issuance_rate", "path_everyone", "path_treasury", "path_employers", "pulse",
)
PATH_ARMS = {"path_everyone": "everyone", "path_treasury": "treasury",
             "path_employers": "employers"}

DENSITY = 0.3
FULL = {"n_agents": 1000, "n_nodes": 10, "months": 120, "pulse_month": 24}
QUICK = {"n_agents": 300, "n_nodes": 4, "months": 36, "pulse_month": 12}
MOBILITY_LAGS = (1, 3, 6)
ISSUANCE_RATE = 0.004
TARGETS_SOURCE = ("docs/superpowers/specs/2026-11-20-money-and-inflation-design.md section 5; "
                  "reports/Bank credit and inflation in ABM.md")


def _target(name: str, value: str, measure: str | None = None) -> dict:
    return {"target": name, "value": value, "source": TARGETS_SOURCE, "measure": measure}


# Section 5, "Calibration targets", verbatim; `measure` names the field of the arm row (inside
# "credit" where it says so) that is compared with it, None where the smoke run has no measure.
TARGETS = [
    _target("firms with a loan in a month", "15-40%", "credit.firms_with_loan_share"),
    _target("firm loan default", "0.35-0.45%/month", "credit.firm_default_rate"),
    _target("households with debt", "28-45%, rising with income",
            "credit.households_with_debt_share"),
    _target("debtors' median debt-service ratio", "10-15%", "credit.median_dsr"),
    _target("share of debtors with debt-service ratio above 40%", "about 5-7%",
            "credit.share_dsr_above_40"),
    _target("household write-offs", "0.25-0.4%/month", "credit.hh_chargeoff_rate"),
    _target("real wage after a one-off price shock",
            "bottoming at about half the shock near 12 months and recovering in 24-36 months"),
    _target("inflation persistence", "0.4-0.7"),
    _target("capitalist closure rate under credit", "reported against 0.7-1.2%/month",
            "capitalist_closure_rate"),
]


def arm_config(arm: str, *, both_path: tuple[int, ...] = (), pulse_month: int = 24,
               m0: int = 0) -> MoneyConfig:
    """The `MoneyConfig` of one arm. `both_path` is replayed by the path arms; the pulse arm
    issues round(0.1 * m0) at `pulse_month`."""
    price = dict(price_response_enabled=True)
    bank = dict(price, bank_enabled=True)
    if arm == "off":
        return MoneyConfig()
    if arm == "no_bank":
        return MoneyConfig(**price)
    if arm == "firm_credit":
        return MoneyConfig(**bank, hh_credit_enabled=False)
    if arm == "household_credit":
        return MoneyConfig(**bank, firm_credit_enabled=False)
    if arm == "both":
        return MoneyConfig(**bank)
    if arm == "fixed_rate":
        return MoneyConfig(**bank, policy_rate_rule="fixed")
    if arm == "state_bank":
        return MoneyConfig(**bank, bank_owner="treasury")
    if arm == "issuance_rate":
        return MoneyConfig(**price, issuance_rate=ISSUANCE_RATE, issuance_target="everyone")
    if arm in PATH_ARMS:
        return MoneyConfig(**price, issuance_path=tuple(both_path),
                           issuance_target=PATH_ARMS[arm])
    if arm == "pulse":
        path = [0] * (pulse_month + 1)
        path[pulse_month] = round(0.1 * m0)
        return MoneyConfig(**price, issuance_path=tuple(path))
    raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")


def _nanmean(values) -> float:
    a = np.asarray(list(values), dtype=float)
    ok = np.isfinite(a)
    return float(a[ok].mean()) if ok.any() else math.nan


def _clean(v):
    """JSON-ready copy: numpy to Python, tuples to lists, NaN and infinities to None."""
    if isinstance(v, dict):
        return {str(k): _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, np.ndarray):
        return _clean(v.tolist())
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _build(seed: int, size: dict, money: MoneyConfig | None) -> Economy:
    """The same graph and generator for every arm, so the arms are paired."""
    graph = build_graph(size["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    return Economy(EconomyConfig(n_agents=size["n_agents"]), graph, rng,
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money)


def _real_net_measures(window: list) -> tuple[float, float]:
    ginis, tops = [], []
    for r in window:
        try:
            w = real_net_wealth(r)
            ginis.append(net_gini(w))
            tops.append(net_top_share(w))
        except ValueError:  # NaN index, or no positive total
            pass
    return _nanmean(ginis), _nanmean(tops)


def _row(config: MoneyConfig, records: list, months: int) -> dict:
    window = records[months // 2:]
    n = records[0].agent_money.size
    row = {
        "config": dataclasses.asdict(config),
        "unemployment": _nanmean(r.class_counts[:, UNEMPLOYED].sum() / n for r in window),
        "output_per_head": output_per_head(window),
        "max_abs_identity_gap": None,
    }
    nan = math.nan
    if records[0].monetary is None:
        row.update(annual_inflation=nan, money_growth=nan, loans_to_money=nan,
                   capital_ratio=nan, credit=None, capitalist_closure_rate=nan,
                   net_gini=nan, net_top_share=nan, policy_rate=nan,
                   **{f"net_mobility_{lag}m": nan for lag in MOBILITY_LAGS})
        return row
    ms = [r.monetary for r in window]
    row["max_abs_identity_gap"] = max(abs(int(r.monetary.identity_gap)) for r in records)
    credit = credit_summary(window)
    row["annual_inflation"] = _nanmean(m.inflation_year for m in ms)
    row["money_growth"] = annual_growth(np.array([m.money_stock for m in ms], dtype=float))
    row["loans_to_money"] = credit["loans_to_money"]
    row["capital_ratio"] = credit["capital_ratio"]
    row["credit"] = credit
    row["capitalist_closure_rate"] = capitalist_closure_rate(window)
    row["net_gini"], row["net_top_share"] = _real_net_measures(window)
    for lag in MOBILITY_LAGS:
        row[f"net_mobility_{lag}m"] = net_mobility(window, lag)
    row["policy_rate"] = _nanmean(m.policy_rate for m in ms)
    return row


def identity_exact(arms: dict) -> bool:
    """Every arm with a measured identity gap has gap 0, and at least one arm measured it."""
    gaps = [a["max_abs_identity_gap"] for a in arms.values()
            if a["max_abs_identity_gap"] is not None]
    return bool(gaps) and all(g == 0 for g in gaps)


def run_smoke(out_dir: pathlib.Path, *, seed: int = 0, quick: bool = False) -> dict:
    size = QUICK if quick else FULL
    months = size["months"]
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    arms, finals, both_path = {}, {}, ()
    m0 = _build(seed, size, MoneyConfig()).total_money()
    for arm in ARMS:
        started = time.perf_counter()
        config = arm_config(arm, both_path=both_path, pulse_month=size["pulse_month"], m0=m0)
        economy = _build(seed, size, config)
        records = [economy.step_month() for _ in range(months)]
        if arm == "both":
            both_path = tuple(int(r.monetary.money_change) for r in records)
        finals[arm] = (economy.total_money(), economy.home.copy(), economy.employer.copy())
        arms[arm] = _row(config, records, months)
        arms[arm]["final_money"] = int(finals[arm][0])
        log(f"{arm}: {time.perf_counter() - started:.1f} s")
    control = _build(seed, size, None)
    for _ in range(months):
        control.step_month()
    off = finals["off"]
    both_money = finals["both"][0]
    checks = {
        "identity_exact": identity_exact(arms),
        "off_matches_no_money": bool(
            off[0] == control.total_money()
            and np.array_equal(off[1], control.home)
            and np.array_equal(off[2], control.employer)),
    }
    # how far each replay of the "both" arm's money path ends from it: reported, not checked
    replay_money_gap = {a: int(finals[a][0]) / int(both_money) - 1 for a in PATH_ARMS}
    result = _clean({"seed": seed, "quick": quick, "size": size, "arms": arms,
                     "checks": checks, "replay_money_gap": replay_money_gap,
                     "targets": TARGETS})
    (out_dir / "money_smoke.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    args = parser.parse_args()
    start = time.perf_counter()
    run_smoke(args.out, seed=args.seed, quick=args.quick)
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

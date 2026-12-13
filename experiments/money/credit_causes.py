"""Experiments A and B of the causal-credit spec (docs/superpowers/specs/2026-11-21-causal-credit-
design.md, section 5), plus the section 7 sweep.

A: the Wright switches (monthly payroll, owner keeps payroll, both) with all money off, against
today's model. B: the cumulative credit ladder, with both credit channels on and the bank-failure
rule "bankrupt" from rung 0: rung k adds the first k switches of `LADDER`; each switch is also run
alone on rung 0, and the rescue rule "recapitalise" is a dial on rungs 0 and 7. The sweep varies
one parameter at a time at rung 7: the underwriting window, the bank's founding capital and the
investors' share (0 included); `no_investors_2` is rung 2 with no investors. Five seeds per arm, paired by seed (same graph and generator keys). Capitalism
with the mixed-economy policy on a random graph, set up as `money_smoke._build` does. Nothing is
tuned: the numbers are reported against the calibration targets of the money-and-inflation spec
(`money_smoke.TARGETS`).

Usage: uv run python -m experiments.money.credit_causes [--quick] [--workers 8] [--out results]
"""

import argparse
import json
import math
import pathlib
import time

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.inflation import (
    capitalist_closure_rate,
    capitalist_median_life,
    credit_summary,
    zero_wage_run_share,
    zero_wage_share,
)
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.system import SYSTEMS
from experiments.money.money_smoke import DENSITY, TARGETS, _clean, _nanmean
from experiments.common import add_common_args, log, run_pool

FULL = {"n_agents": 1000, "n_nodes": 10, "months": 120}
QUICK = {"n_agents": 300, "n_nodes": 4, "months": 36}
SEEDS = (0, 1, 2, 3, 4)

ECONOMY_SWITCHES = ("monthly_payroll", "owner_keeps_payroll")
WRIGHT_ARMS = ("wright_base", "monthly_payroll", "owner_keeps_payroll", "both_wright")
_WRIGHT = {"wright_base": (), "monthly_payroll": ("monthly_payroll",),
           "owner_keeps_payroll": ("owner_keeps_payroll",), "both_wright": ECONOMY_SWITCHES}

# Spec 5B order: 4.1, 4.3, 4.4 (smoothing, then the trigger), 4.2, 4.5, 4.6.
LADDER = ("monthly_payroll", "hh_reserve_instalments", "smooth_underwriting",
          "hh_smoothing_trigger", "owner_keeps_payroll", "cash_interest_income",
          "payout_above_target")
_LADDER = {f"rung{k}": LADDER[:k] for k in range(len(LADDER) + 1)}
_LADDER |= {f"alone_{s}": (s,) for s in LADDER}
_DIALS = {"dial_recapitalise_0": "rung0", "dial_recapitalise_7": f"rung{len(LADDER)}"}
# The investors' role: rung 2 (the first rung without failures) with `invest_share` 0.
_NO_INVESTORS = {"no_investors_2": "rung2"}
LADDER_ARMS = tuple(_LADDER) + tuple(_DIALS) + tuple(_NO_INVESTORS)

# Spec section 7 sweep: one parameter at a time at rung 7, the default value
# being rung 7 itself.
TOP_RUNG = f"rung{len(LADDER)}"
SWEEP = {"underwriting_months": (3, 6, 12), "bank_equity_init": (0.01, 0.03, 0.1),
         "invest_share": (0.0, 0.1, 0.2, 0.4)}
_SWEEP = {f"sweep_{p}_{v}": (p, v) for p, vs in SWEEP.items() for v in vs
          if v != getattr(MoneyConfig(), p)}
SWEEP_ARMS = tuple(_SWEEP)

ARMS = WRIGHT_ARMS + LADDER_ARMS + SWEEP_ARMS
BANK = dict(bank_enabled=True, price_response_enabled=True, firm_credit_enabled=True,
            hh_credit_enabled=True)

CLASS_FIELDS = ("capitalist_share", "worker_share", "unemployment")
CREDIT_TARGET_FIELDS = ("firms_with_loan_share", "firm_default_rate",
                        "households_with_debt_share", "median_dsr", "share_dsr_above_40",
                        "hh_chargeoff_rate")


def _switched(switches: tuple[str, ...], failure: str, extra: dict | None = None
              ) -> tuple[dict, MoneyConfig]:
    econ = {s: True for s in switches if s in ECONOMY_SWITCHES}
    money = {s: True for s in switches if s not in ECONOMY_SWITCHES}
    return econ, MoneyConfig(**BANK, **money, bank_failure=failure, **(extra or {}))


def arm_config(arm: str) -> tuple[dict, MoneyConfig]:
    """The `EconomyConfig` keyword arguments and the `MoneyConfig` of one arm."""
    if arm in _WRIGHT:
        return {s: True for s in _WRIGHT[arm]}, MoneyConfig()
    if arm in _LADDER:
        return _switched(_LADDER[arm], "bankrupt")
    if arm in _DIALS:
        return _switched(_LADDER[_DIALS[arm]], "recapitalise")
    if arm in _NO_INVESTORS:
        return _switched(_LADDER[_NO_INVESTORS[arm]], "bankrupt", {"invest_share": 0.0})
    if arm in _SWEEP:
        param, value = _SWEEP[arm]
        return _switched(LADDER, "bankrupt", {param: value})
    raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")


def baseline_of(arm: str) -> str | None:
    """The arm a step is measured against: the rung before, rung 0, `wright_base`, the dial's
    rung, rung 2 for the no-investor arm, or rung 7 for the sweep."""
    if arm in _WRIGHT:
        return None if arm == "wright_base" else "wright_base"
    if arm.startswith("rung"):
        k = int(arm[4:])
        return f"rung{k - 1}" if k > 0 else None
    if arm.startswith("alone_"):
        return "rung0"
    if arm in _DIALS:
        return _DIALS[arm]
    if arm in _NO_INVESTORS:
        return _NO_INVESTORS[arm]
    if arm in _SWEEP:
        return TOP_RUNG
    raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")


def _build(seed: int, size: dict, econ: dict, money: MoneyConfig | None) -> Economy:
    """`money_smoke._build`'s setup with `EconomyConfig` switches."""
    graph = build_graph(size["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    return Economy(EconomyConfig(n_agents=size["n_agents"], **econ), graph, rng,
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money)


def _count_household_lending(economy: Economy) -> list[list[int]]:
    """Measurement only: wrap the bank's `lend_household` so that each principal lent to a
    household is recorded; the returned list's last entry holds the current month's loans."""
    tally: list[list[int]] = [[]]
    lend = economy.bank.lend_household

    def counted(agent, principal, rate_ppb, term):
        tally[-1].append(int(principal))
        return lend(agent, principal, rate_ppb, term)

    economy.bank.lend_household = counted
    return tally


def _rate(num: float, den: float) -> float:
    return float(num / den) if den > 0 else math.nan


def _median(parts: list[np.ndarray]) -> float:
    v = np.concatenate(parts) if parts else np.array([])
    return float(np.median(v)) if v.size else math.nan


def _credit(window: list, hh_loans: list[list[int]]) -> dict:
    """Six target fields of `credit_summary`, the counts behind the credit rates, and the
    household loss and size measures.

    `hh_write_offs_to_loan_stock` (the primary household loss measure) is the window's
    household write-offs over the sum, over its months, of the household loan stock (sum of
    `agent_debt`, principal + suspense), a monthly rate. `hh_write_offs_to_window_lending` is
    the window's write-offs over the principal lent in the window: loans made before the
    window are written off inside it, so it can exceed 1. Medians pool the window's months:
    principal at origination, debt per debtor (`agent_debt > 0`) and debt over expected income
    per debtor with expected income > 0.
    """
    summary = credit_summary(window)
    ms = [r.monetary for r in window]
    tot = lambda name: int(sum(getattr(m, name) for m in ms))
    out = {k: summary[k] for k in CREDIT_TARGET_FIELDS}
    debtor_months, loan_months = tot("households_with_debt"), tot("firms_with_loan")
    principals = [p for month in hh_loans for p in month]
    lent, written = int(sum(principals)), tot("hh_write_offs")
    stock = int(sum(int(m.agent_debt.sum()) for m in ms))
    debts = [m.agent_debt[m.agent_debt > 0].astype(float) for m in ms]
    dti = [m.agent_debt[ok] / m.agent_income[ok]
           for m in ms for ok in [(m.agent_debt > 0) & (m.agent_income > 0)]]
    out.update(
        hh_write_offs=written, hh_loan_stock_months=stock,
        hh_write_offs_to_loan_stock=_rate(written, stock),
        hh_chargeoffs=tot("hh_chargeoffs"), debtor_months=debtor_months,
        hh_lent=lent, hh_write_offs_to_window_lending=_rate(written, lent),
        firm_defaults=tot("firm_defaults"), firm_loan_months=loan_months,
        firm_defaults_per_loan_month=_rate(tot("firm_defaults"), loan_months),
        hh_median_principal=float(np.median(principals)) if principals else math.nan,
        hh_median_debt=_median(debts),
        hh_median_debt_to_income=_median(dti),
    )
    return out


def _row(records: list, hh_loans: list[list[int]] | None) -> dict:
    window = records[len(records) // 2:]
    n = records[0].agent_money.size
    share = lambda c: _nanmean(r.class_counts[:, c].sum() / n for r in window)
    row = {
        "capitalist_share": share(CAPITALISTS),
        "worker_share": share(WORKERS),
        "unemployment": share(UNEMPLOYED),
        "capitalist_closure_rate": capitalist_closure_rate(window),
        "capitalist_median_life": capitalist_median_life(window),
        "zero_wage_share": zero_wage_share(window),
        "zero_wage_run_share": zero_wage_run_share(window),
    }
    if hh_loans is None:
        return row
    ms = [r.monetary for r in window]
    row.update(
        credit=_credit(window, hh_loans[len(records) // 2:]),
        bank_failures=int(sum(r.monetary.bank_failures for r in records)),
        invested=int(sum(r.monetary.invested for r in records)),
        bail_in=int(sum(r.monetary.bail_in for r in records)),
        bank_equity=_nanmean(m.bank_equity for m in ms),
        money_stock=int(records[-1].monetary.money_stock),
        price_index=float(records[-1].monetary.price_index),
        inflation_year=_nanmean(m.inflation_year for m in ms),
        max_abs_identity_gap=max(abs(int(r.monetary.identity_gap)) for r in records),
    )
    return row


def _run_one(task: tuple) -> dict:
    """One arm and seed (or the `money_config=None` control when arm is None)."""
    arm, seed, size = task
    started = time.perf_counter()
    if arm is None:
        econ, money = {}, None
    else:
        econ, money = arm_config(arm)
    economy = _build(seed, size, econ, money)
    tally = _count_household_lending(economy) if economy.bank is not None else None
    records = []
    for _ in range(size["months"]):
        records.append(economy.step_month())
        if tally is not None:
            tally.append([])
    hh_loans = tally[:-1] if tally is not None else None
    return {
        "row": None if arm is None else _row(records, hh_loans),
        "final": (int(economy.total_money()), economy.home.copy(), economy.employer.copy()),
        "seconds": time.perf_counter() - started,
    }


def _finite(values) -> list[float]:
    return [float(v) for v in values if v is not None and math.isfinite(v)]


def _mean_sd(values) -> dict:
    """Mean, sd (ddof 1) and n over the finite values; NaN where too few."""
    v = _finite(values)
    return {"mean": float(np.mean(v)) if v else math.nan,
            "sd": float(np.std(v, ddof=1)) if len(v) > 1 else math.nan, "n": len(v)}


def _flat(row: dict) -> dict:
    """Numeric fields of a row, with the credit fields as `credit.<name>`."""
    out = {k: v for k, v in row.items() if k != "credit"}
    out |= {f"credit.{k}": v for k, v in row.get("credit", {}).items()}
    return out


def _summary(rows: list[dict]) -> dict:
    flat = [_flat(r) for r in rows]
    return {k: _mean_sd(f[k] for f in flat) for k in flat[0]}


def _steps(rows: list[dict], base: list[dict]) -> dict:
    """Seed-paired differences, over seeds where both are finite."""
    a, b = [_flat(r) for r in rows], [_flat(r) for r in base]
    out = {}
    for k in a[0]:
        if k not in b[0]:
            continue
        d = [x[k] - y[k] for x, y in zip(a, b)
             if x[k] is not None and y[k] is not None
             and math.isfinite(x[k]) and math.isfinite(y[k])]
        out[k] = _mean_sd(d)
    return out


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm on every seed; write `credit_causes.json` into `out_dir`.

    `workers` processes run in parallel; results do not depend on it, since each run has its
    own generators.
    """
    size = QUICK if quick else FULL
    arms = ARMS if arms is None else tuple(arms)
    for arm in arms:
        arm_config(arm)
    seeds = tuple(int(s) for s in seeds)
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    tasks = [(arm, s, size) for arm in arms for s in seeds]
    if "wright_base" in arms:
        tasks.append((None, seeds[0], size))
    outputs = run_pool(_run_one, tasks, workers, started)
    by_task = dict(zip(((t[0], t[1]) for t in tasks), outputs))
    rows = {arm: [by_task[(arm, s)]["row"] for s in seeds] for arm in arms}
    summary = {arm: _summary(r) for arm, r in rows.items()}
    steps = {}
    for arm in arms:
        base = baseline_of(arm)
        if base is not None and base in rows:
            steps[arm] = _steps(rows[arm], rows[base])
    sweep = {}
    for param, values in SWEEP.items():
        for v in values:
            arm = TOP_RUNG if v == getattr(MoneyConfig(), param) else f"sweep_{param}_{v}"
            if arm in summary:
                sweep.setdefault(param, {})[str(v)] = {"arm": arm, **summary[arm]}
    ladder = [arm for arm in arms if arm_config(arm)[1].bank_enabled]
    gaps = [r["max_abs_identity_gap"] for arm in ladder for r in rows[arm]]
    checks = {"identity_exact": all(g == 0 for g in gaps) if gaps else None,
              "wright_base_matches_no_money": None}
    if "wright_base" in arms:
        got = by_task[("wright_base", seeds[0])]["final"]
        want = by_task[(None, seeds[0])]["final"]
        checks["wright_base_matches_no_money"] = bool(
            got[0] == want[0] and np.array_equal(got[1], want[1])
            and np.array_equal(got[2], want[2]))
    result = _clean({
        "size": size, "seeds": seeds, "arms": arms, "ladder": LADDER, "rows": rows,
        "summary": summary, "steps": steps, "sweep": sweep, "checks": checks,
        "targets": TARGETS, "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "credit_causes.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

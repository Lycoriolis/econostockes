"""The capital experiment, plan A: design steps 0-2 (spec
docs/superpowers/specs/2026-11-25-capital-design.md, sections 5-6).

Every arm is the several-banks `layer2_banks5` arm (rung 7, layer 2, 5 banks) with a
`CapitalConfig` that records firms (`record_firms`):

- `base`: step 0, measurement only (the dynamics of the base; `record_only_matches_base`);
- `steady`: `monthly_production` (steady output, no Poisson noise);
- `exit`: `smooth_firing` and `exit_rule="net_worth"` (step 1); `exit_steady`: plus steady output;
- `capital`: `exit` plus `capital_enabled` (step 2, internal funds only); `capital_steady`: plus
  steady output; `capital_last_worker`: `capital_enabled` alone, under Wright's closure with
  smooth firing off (ruling N12), so its step against `base` isolates capital;
- sweeps at `capital` (`capital_<field>_<value>`): `dormancy_max` 0, 24; `exit_patience` 3, 12;
  `capital_bonus` 0.25, 1.0; `depreciation` 0.005, 0.018; `fire_sale_haircut` 0.3, 0.8.

Runs: 360 months with the first 120 discarded, seeds 0-4, 1,000 agents on 10 nodes (quick: 300
agents, 4 nodes, 48 months, 12 discarded); paired by seed (the several-banks graph and generator
keys, ruling N11). Measures cover the window (records from the discard on) and capitalist firms
only (`firm_measures`). Survival is the Kaplan-Meier curve of the firms born in the window, read
two ways (ruling N10): dormancy counted as alive (`survival_*`, the model's firm), and the first
dormant month end counted as an exit (`survival_employer_*`, comparable with the employer-firm
benchmark). Hazards (by age, by net-worth decile) follow every firm alive at a window month end.
The aggregate exit rate is the window's capitalist exits over its capitalist firm month ends
(dormant firms included). Diagnostics for the write-up: goods sold a month and the mean price
level; the return gate (`Economy._wanted_units` is wrapped, read-only: for every staffed
capitalist firm-month evaluated, whether `capital.expected_unit_return` beats the monthly loan
rate, the firm's share of last month's node sales, and the share below which the gate passes);
exits by cause as counts and shares; the mean policy rate (the gate's loan rate is it plus
`firm_spread`).

`summary[arm][field]` is the mean, sd (ddof 1) and n over seeds where the field is finite;
`steps[arm]` seed-paired differences against `baseline_of(arm)`. Checks: the money identity and
the bank books exact every month, the capital identity (`Economy.capital_identity_gap`) 0 every
month, and `base` (record_firms only) equal to the `capital=None` run on every seed (final money,
homes, employers, and goods sold every month). Nothing is tuned: the numbers are reported
against the report's check table (`TARGETS`).

Usage: uv run python -m experiments.money.capital_a [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import math
import pathlib
import time

import numpy as np

from econostockes.banking import BankingConfig
from econostockes.capital import EXIT_CAUSES, CapitalConfig, expected_unit_return
from econostockes.economy import Economy, EconomyConfig
from econostockes.firm_measures import (
    capital_output_months,
    firm_spells,
    hazard_by_age,
    hazard_by_net_worth,
    investment_share,
    investment_stats,
    investment_volatility,
    loans_share_of_assets,
    nominal_output,
    size_by_age,
    survival,
)
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, coins_per_unit
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.system import CAPITALIST, SYSTEMS
from experiments.money.money_smoke import DENSITY, _clean, _nanmean
from experiments.money.several_banks import _flat, _steps, _summary
from experiments.money.several_banks import arm_config as banks_config
from experiments.common import add_common_args, log, run_pool

BASE_ARM = "layer2_banks5"
FULL = {"n_agents": 1000, "n_nodes": 10, "months": 360, "discard": 120}
QUICK = {"n_agents": 300, "n_nodes": 4, "months": 48, "discard": 12}
SEEDS = (0, 1, 2, 3, 4)
SURVIVAL_AGES = (12, 60, 120)
AGE_EDGES = (0, 12, 60, 120, math.inf)
AGE_BINS = ("0_12", "12_60", "60_120", "120_plus")

_EXIT = dict(smooth_firing=True, exit_rule="net_worth")
_CAPITAL = dict(_EXIT, capital_enabled=True)
_ARMS = {
    "base": {},
    "steady": dict(monthly_production=True),
    "exit": dict(_EXIT),
    "exit_steady": dict(_EXIT, monthly_production=True),
    "capital": dict(_CAPITAL),
    "capital_steady": dict(_CAPITAL, monthly_production=True),
    "capital_last_worker": dict(capital_enabled=True),
}
_BASELINE = {"base": None, "steady": "base", "exit": "base", "exit_steady": "exit",
             "capital": "exit", "capital_steady": "capital", "capital_last_worker": "base"}
SWEEPS = {"dormancy_max": (0, 24), "exit_patience": (3, 12), "capital_bonus": (0.25, 1.0),
          "depreciation": (0.005, 0.018), "fire_sale_haircut": (0.3, 0.8)}
for _field, _values in SWEEPS.items():
    for _v in _values:
        _ARMS[f"capital_{_field}_{_v}"] = dict(_CAPITAL, **{_field: _v})
        _BASELINE[f"capital_{_field}_{_v}"] = "capital"
ARMS = tuple(_ARMS)

# The report's check table ("Capital and credit demand for the ABM", reports/), with the spec's
# built-in / genuine split (section 6, binding for the write-up).
_BDS = "https://www.nber.org/papers/w25382.pdf"
TARGETS = [
    {"check": "M + E - L = M0 + E0 + C and R_b + L_b = D_b + A_b + E_b every month",
     "target": "exact", "type": "code", "source": "identity",
     "fields": ["checks.identity_exact", "checks.bank_books_exact"]},
    {"check": "installed + pending + listed units = start + bought - failed - scrapped",
     "target": "exact every month", "type": "code", "source": "capital identity (plan task 6)",
     "fields": ["checks.capital_identity_exact"]},
    {"check": "record_firms changes records only", "target": "same run as capital=None",
     "type": "code", "source": "regression rule", "fields": ["checks.record_only_matches_base"]},
    {"check": "survival at 12 / 60 / 120 months", "target": "about 80% / 50% / 34%",
     "type": "E", "source": "https://www.bls.gov/bdm/us_age_naics_00_table7.txt; "
     "https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-"
     "were-still-operating-in-2023.htm", "built_in": "genuine shape; level partly set by exit "
     "parameters", "fields": ["survival_12m", "survival_60m", "survival_120m", "median_life",
                              "survival_employer_12m", "survival_employer_60m",
                              "survival_employer_120m", "median_life_employer"],
     "note": "BDS/BED count employer firms; a dormant firm has no employee, so the employer "
             "reading (first dormant month = exit) is the like-for-like one (ruling N10)"},
    {"check": "monthly hazard at age 1 / 5 / 21-25 years", "target": "about 2.0% / 0.9% / 0.43%",
     "type": "D", "source": _BDS, "built_in": "genuine",
     "fields": [f"hazard_age.{b}" for b in AGE_BINS] + ["hazard_net_worth"],
     "note": "age bins 0-12, 12-60, 60-120, 120+ months; 21-25 years needs ages a 240-month "
             "window cannot reach"},
    {"check": "aggregate employer exit", "target": "0.6-0.9%/month", "type": "D",
     "source": "BDS 7.5-9.5%/yr", "built_in": "outcome, not a target to fit",
     "fields": ["exit_rate", "exit_shares"]},
    {"check": "size rises with age", "target": "6 -> 24 employees, age 0 -> 21-25",
     "type": "E", "source": _BDS, "built_in": "genuine",
     "fields": [f"size_age.{b}" for b in AGE_BINS]},
    {"check": "capital / monthly output", "target": "14-24 months", "type": "D",
     "source": "https://fred.stlouisfed.org/series/K1PTOTL1ES000; https://www.bea.gov/sites/"
     "default/files/methodologies/Fixed-Assets-1925-97.pdf",
     "built_in": "mostly built in (capital_per_worker, capital_bonus)",
     "fields": ["capital_output_months"]},
    {"check": "gross investment / output", "target": "15-22%", "type": "E/D",
     "source": "https://tradingeconomics.com/united-states/gross-fixed-capital-formation-"
     "percent-of-gdp-wb-data.html", "built_in": "mostly built in (depreciation)",
     "fields": ["investment_share"]},
    {"check": "zero-investment firm-years; spikes >= 20%", "target": "about 16%; about 16%",
     "type": "E", "source": "https://www.nber.org/papers/w13157.pdf",
     "built_in": "partly built in (investment_band)",
     "fields": ["investment.zero_share", "investment.spike_share", "investment.small_share",
                "investment.n"]},
    {"check": "share of investment in top-8% spikers", "target": "about 25%", "type": "E",
     "source": "https://www.minneapolisfed.org:443/research/sr/sr302.pdf", "built_in": "genuine",
     "fields": ["investment.top8_share"]},
    {"check": "investment sd / output sd", "target": "about 4.5", "type": "E (US), M (Caiani)",
     "source": "https://business.columbia.edu/sites/default/files-efs/imce-uploads/"
     "Joseph_Stiglitz/Agent%20based-stock%20flow.pdf", "built_in": "genuine",
     "fields": ["investment_volatility"]},
    {"check": "loans / bank assets", "target": "about 54%", "type": "E",
     "source": "https://www.federalreserve.gov/releases/h8/current/default.htm",
     "built_in": "built in by identity given L", "fields": ["loans_share_of_assets"]},
    {"check": "firm default per loan-month", "target": "0.35-0.45%", "type": "D",
     "source": "earlier report", "built_in": "genuine",
     "fields": ["firm_defaults_per_loan_month"]},
    {"check": "price drift from credit-created money", "target": "reported, not a target",
     "type": "code", "source": "spec section 6", "built_in": "built in (clearing rule)",
     "fields": ["price_drift", "mean_price", "nominal_output", "goods_sold_month"]},
    {"check": "fall in closures once dormancy is allowed", "target": "reported, not a target",
     "type": "code", "source": "spec section 6", "built_in": "built in by definition",
     "fields": ["exit_rate", "dormant_share"]},
    {"check": "SMEs applying for a bank loan per quarter; start-up financing mix; NFC credit / "
     "GDP; loan composition; debtors' DSR", "target": "see report", "type": "E/D",
     "source": "reports/Capital and credit demand for the ABM.md", "fields": [],
     "note": "investment loans and credit-financed entry are plan B (design steps 3-4)"},
]


def arm_config(arm: str) -> tuple[dict, MoneyConfig, BankingConfig, CapitalConfig]:
    """The `EconomyConfig` keyword arguments, `MoneyConfig` and `BankingConfig` of the
    `layer2_banks5` arm, and the arm's `CapitalConfig` (always `record_firms`)."""
    if arm not in _ARMS:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    econ, money, banking = banks_config(BASE_ARM)
    return econ, money, banking, CapitalConfig(record_firms=True, **_ARMS[arm])


def baseline_of(arm: str) -> str | None:
    """The arm a step is measured against: `steady` and `exit` against `base`, `exit_steady`
    against `exit`, `capital` against `exit`, `capital_steady` against `capital`,
    `capital_last_worker` against `base`, every sweep against `capital`."""
    if arm not in _BASELINE:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    return _BASELINE[arm]


def _build(seed: int, size: dict, econ: dict, money: MoneyConfig, banking: BankingConfig,
           capital: CapitalConfig | None) -> Economy:
    """`several_banks._build` (same graph and generator keys) with `capital` (ruling N11)."""
    graph = build_graph(size["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    kw = {} if capital is None else {"capital": capital}
    return Economy(EconomyConfig(n_agents=size["n_agents"], **econ), graph, rng,
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                   banking=banking, **kw)


def _instrument_gate(economy: Economy, money: MoneyConfig) -> list[list[tuple]]:
    """Read-only: wrap `_wanted_units` to note, per call (a staffed capitalist firm at step 7b),
    (gate passes, firm share of last month's node sales, threshold share, units wanted). The
    last list is the current month's."""
    cap = economy.capital
    notes: list[list[tuple]] = [[]]
    wanted_units = economy._wanted_units

    def noted(head, staff_sum, k):
        share = float(economy.firm_share_last[head])
        rate = (economy.policy_rate + money.firm_spread) / 12
        gain = expected_unit_return(cap.capital_bonus, cap.capital_per_worker, share,
                                    cap.depreciation)
        threshold = 1 - cap.capital_per_worker * (rate + cap.depreciation) / cap.capital_bonus \
            if cap.capital_bonus > 0 else -math.inf
        units = wanted_units(head, staff_sum, k)
        notes[-1].append((gain > rate, share, threshold, int(units)))
        return units

    economy._wanted_units = noted
    return notes


def _median_life(spells, last_month: int) -> float:
    """The first age at which the Kaplan-Meier curve is at or below 0.5; NaN if never."""
    if not spells:
        return math.nan
    top = max((last_month if end is None else end) - born for _, born, end, _ in spells)
    curve = survival(spells, range(top + 1), last_month)
    for age, s in curve.items():
        if math.isfinite(s) and s <= 0.5:
            return float(age)
    return math.nan


def _employer_spells(spells, window) -> list:
    """Spells with the first dormant month end (a capitalist head with no staff) as the exit
    (cause "dormant_entry"), when it comes before the recorded end (ruling N10)."""
    first: dict[tuple[int, int], int] = {}
    for rec in window:
        c = rec.capital
        heads = np.flatnonzero((c.born >= 0) & (rec.firm_type == CAPITALIST) & (c.staff == 0))
        for h in heads:
            first.setdefault((int(h), int(c.born[h])), rec.month - 1)
    out = []
    for head, born, end, cause in spells:
        d = first.get((head, born))
        if d is not None and d >= born and (end is None or d < end):
            out.append((head, born, d, "dormant_entry"))
        else:
            out.append((head, born, end, cause))
    return out


def _row(records: list, start: int, gate: list, banks_on: bool) -> dict:
    window = records[start:]
    last = window[-1].month - 1
    n = records[0].agent_money.size
    spells = firm_spells(records, start)
    employer = _employer_spells(spells, window)
    s = survival(spells, SURVIVAL_AGES, last)
    se = survival(employer, SURVIVAL_AGES, last)
    caps = [r.capital for r in window]
    exits = {c: 0 for c in EXIT_CAUSES}
    for c in caps:
        for *_, cause, ftype in c.exits:
            if ftype == CAPITALIST:
                exits[cause] += 1
    total_exits = sum(exits.values())
    firm_months = sum(int((r.firm_type == CAPITALIST).sum()) for r in window)
    share = lambda k: _nanmean(r.class_counts[:, k].sum() / n for r in window)
    ms = [r.monetary for r in window]
    loan_months = sum(int(m.firms_with_loan) for m in ms)
    passes = [g for month in gate for g in month]
    passed = [g for g in passes if g[0]]
    invest = investment_stats(records, start)
    row = {
        "entrants": len(spells),
        **{f"survival_{a}m": s[a] for a in SURVIVAL_AGES},
        "median_life": _median_life(spells, last),
        **{f"survival_employer_{a}m": se[a] for a in SURVIVAL_AGES},
        "median_life_employer": _median_life(employer, last),
        "hazard_age": dict(zip(AGE_BINS, hazard_by_age(records, start, AGE_EDGES).tolist())),
        "hazard_net_worth": {f"d{i}": x for i, x in
                             enumerate(hazard_by_net_worth(records, start).tolist())},
        "exit_rate": total_exits / firm_months if firm_months else math.nan,
        "exits": exits,
        "exit_shares": {c: (k / total_exits if total_exits else math.nan)
                        for c, k in exits.items()},
        "capitalist_firms": firm_months / len(window),
        "dormant_share": _nanmean(c.dormant / k for c, r in zip(caps, window)
                                  if (k := int((r.firm_type == CAPITALIST).sum()))),
        "size_age": dict(zip(AGE_BINS, size_by_age(records, start, AGE_EDGES).tolist())),
        "capitalist_share": share(CAPITALISTS),
        "worker_share": share(WORKERS),
        "unemployment": share(UNEMPLOYED),
        "capital_output_months": capital_output_months(records, start),
        "investment_share": investment_share(records, start),
        "investment": invest,
        "investment_volatility": investment_volatility(records, start),
        "installed_units": _nanmean(int(c.capital.sum()) for c in caps),
        "loans_share_of_assets": _nanmean(loans_share_of_assets(r) for r in window),
        "nominal_output": _nanmean(nominal_output(r) for r in window),
        "goods_sold_month": _nanmean(float(np.sum(r.goods_sold)) for r in window),
        "mean_price": _nanmean(m.price_level for m in ms),
        "mean_unit_price": _nanmean(coins_per_unit(r.price, r.goods_sold) for r in window),
        "policy_rate": _nanmean(m.policy_rate for m in ms),
        "price_drift": float(ms[-1].price_index / ms[0].price_index)
        if ms[0].price_index > 0 else math.nan,
        "firm_defaults_per_loan_month": sum(int(m.firm_defaults) for m in ms) / loan_months
        if loan_months else math.nan,
        "bank_failures": int(sum(int(m.bank_failures) for m in ms)),
        "bank_failures_run": int(sum(int(r.monetary.bank_failures) for r in records)),
        "gate": {
            "evaluated": len(passes),
            "pass_share": len(passed) / len(passes) if passes else math.nan,
            "mean_share_passing": _nanmean(g[1] for g in passed),
            "mean_share": _nanmean(g[1] for g in passes),
            "threshold_share": _nanmean(g[2] for g in passes),
            "ordering_share": (sum(g[3] > 0 for g in passes) / len(passes)) if passes
            else math.nan,
        },
        "used": {k: int(sum(int(getattr(c, k)) for c in caps))
                 for k in ("failed_units", "used_listed", "used_sold", "used_orphaned",
                           "scrapped")},
        "max_abs_identity_gap": max(abs(int(r.monetary.identity_gap)) for r in records),
        "max_abs_book_gap": max(int(np.abs(r.monetary.banks.book_gap).max()) for r in records)
        if banks_on else 0,
    }
    return row


def _final(economy: Economy, records: list) -> tuple:
    return (int(economy.total_money()), economy.home.copy(), economy.employer.copy(),
            [int(np.sum(r.goods_sold)) for r in records])


def _run_one(task: tuple) -> dict:
    """One arm and seed, or the `capital=None` control of the base when arm is None."""
    arm, seed, size = task
    started = time.perf_counter()
    econ, money, banking, capital = arm_config("base" if arm is None else arm)
    economy = _build(seed, size, econ, money, banking, None if arm is None else capital)
    gate = _instrument_gate(economy, money) if arm is not None else None
    records, capital_gaps = [], []
    for month in range(size["months"]):
        records.append(economy.step_month())
        if arm is not None:
            capital_gaps.append(int(economy.capital_identity_gap()))
            if month < size["discard"]:
                gate[-1] = []
            gate.append([])
    if arm is None:
        return {"row": None, "final": _final(economy, records),
                "seconds": time.perf_counter() - started}
    row = _row(records, size["discard"], gate[size["discard"]:-1],
               records[0].monetary.banks is not None)
    row["max_abs_capital_gap"] = max(abs(g) for g in capital_gaps)
    return {"row": row, "final": _final(economy, records),
            "seconds": time.perf_counter() - started}


def _same(a: tuple, b: tuple) -> bool:
    return (a[0] == b[0] and np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])
            and a[3] == b[3])


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm on every seed; write `capital_a.json` into `out_dir`. `workers` processes
    run in parallel; results do not depend on it."""
    size = QUICK if quick else FULL
    arms = ARMS if arms is None else tuple(arms)
    for arm in arms:
        arm_config(arm)
    seeds = tuple(int(s) for s in seeds)
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    tasks = [(arm, s, size) for arm in arms for s in seeds]
    if "base" in arms:
        tasks += [(None, s, size) for s in seeds]
    outputs = run_pool(_run_one, tasks, workers, started)
    by_task = dict(zip(((t[0], t[1]) for t in tasks), outputs))
    rows = {arm: [by_task[(arm, s)]["row"] for s in seeds] for arm in arms}
    summary = {arm: _summary(r) for arm, r in rows.items()}
    steps = {arm: _steps(rows[arm], rows[baseline_of(arm)]) for arm in arms
             if baseline_of(arm) in rows}
    flat = [_flat(r) for arm in arms for r in rows[arm]]
    checks = {
        "identity_exact": all(f["max_abs_identity_gap"] == 0 for f in flat),
        "capital_identity_exact": all(f["max_abs_capital_gap"] == 0 for f in flat),
        "bank_books_exact": all(f["max_abs_book_gap"] == 0 for f in flat),
        "record_only_matches_base": all(
            _same(by_task[("base", s)]["final"], by_task[(None, s)]["final"]) for s in seeds)
        if "base" in arms else None,
    }
    result = _clean({
        "size": size, "seeds": seeds, "window": [size["discard"], size["months"]],
        "arms": arms, "baselines": {arm: baseline_of(arm) for arm in arms},
        "capital": {arm: dataclasses.asdict(arm_config(arm)[3]) for arm in arms},
        "rows": rows, "summary": summary, "steps": steps, "checks": checks,
        "targets": TARGETS,
        "run_seconds": {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["seconds"] for t in tasks},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "capital_a.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

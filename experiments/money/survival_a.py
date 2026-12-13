"""The firm-survival experiment, plan A: layers 1-2 (spec
docs/superpowers/specs/2026-11-29-firm-survival-design.md, section 7).

Every arm is capital A's base (`capital_a.arm_config`: the several-banks `layer2_banks5` arm)
with a `CapitalConfig` that records firms (`record_firms`) and a `SurvivalConfig` that records
the labour market and the books (`record_survival`):

- `capital`, `exit`: capital A's arms, rerun (`record_survival` changes records only);
- layer 1 on `capital`: `posted` (`posted_wage`), `search` (+ `wage_search`), `wages`
  (+ `vacancy_wages`), `wages_taylor` (+ adaptive u*), `wages_vu` (+ the V/U rule),
  `wages_rent` (+ `rent_sharing`); `wages_exit`: `wages`'s switches on `exit`;
- layer 2: `books_only` (`capital` with `exit_rule="books"` and `firm_books`), `books`
  (`wages_taylor` plus the books, plan A's top), `books_guarantee` (+ `guarantee`);
- sweeps (`<arm>_<field>_<value>`): against `wages`, `raise_step` 0.01, 0.03, `cut_patience`
  12, 48, `search_sample` 3, 7, `otj_search` 0, 0.3, `reservation_decay` 0.05, 0.2; against
  `books`, `equity_months` 2, 12, `buffer_days` 13, 62, and capital's `exit_patience` 3, 12
  and `dormancy_max` 3, 12.

Baselines (spec section 7): `posted`, `books_only` and `exit` against `capital` (capital A
measured `exit` the other way round; here every step is diff = arm - baseline); `search`
against `posted`; `wages` against `search`; `wages_taylor`, `wages_vu`, `wages_rent` against
`wages`; `wages_exit` against `exit`; `books` against `wages_taylor`; `books_guarantee`
against `books`.

Runs: 360 months with the first 120 discarded, seeds 0-4, 1,000 agents on 10 nodes (quick: 300
agents, 4 nodes, 48 months, 12 discarded), paired by seed (capital A's graph and generator
keys). Measures cover the window and capitalist firms only (`firm_measures`,
`survival_measures`): survival at 12 / 60 / 120 months in both of capital A's readings (dormant
alive; first dormant month an exit); hazard and size by age (bins 0-12, 12-24, 24-60, 60-120,
120-240 months); hazard by staff (1, 2-4, 5+); exits by cause, by cause x age bin and by cause x
staff at the month before (0 = dormant, 1, 2-4, 5+; an exit whose firm was not alive at the
window month before is unbinned and counted apart), their shares and the solvent share; the
wage-bill share; the profit-pool terms (monthly means) and the margin (capitalist profit over
capitalist revenue); unemployment, all and searching; the Phillips and Beveridge curves; the
job-to-job rate; the stayers' no-change, cut and raise shares; raises and cuts a year; owner
draws and injections (total and per capitalist firm-month); buffer days; founding stakes
(founding equity over the founder's posted wage, or one wage <w> without posted wages, in
months); recoveries on written-off claims; class shares; the policy rate; price drift.
Measures that an arm's switches leave undefined (buffer days, draws, injections and stakes
without the books; searching u and job-to-job moves without search) are NaN (null in JSON).

`summary[arm][field]` is the mean, sd (ddof 1) and n over seeds where the field is finite;
`steps[arm]` the seed-paired differences arm - baseline (`fields`), with `arm` and `baseline`
named. Checks, every month of every run: the money identity, the bank books, the capital
identity, the firm-cash identity (`SurvivalRecord.firm_cash_gap` and `Economy.firm_cash_gap`),
the profit pool (the record's identity and the cross-check against the economy's pool terms),
no agent money or firm cash below 0; and `capital` equal to capital A's `capital` arm (no
survival config) on every seed (final money, per-agent money, homes, employers, goods sold). Nothing is tuned: the numbers
are reported against spec section 7's targets (`TARGETS`, with sources and the built-in /
genuine split).

Usage: uv run python -m experiments.money.survival_a [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import math
import pathlib
import time

import numpy as np

from econostockes.banking import BankingConfig
from econostockes.capital import BOOK_EXIT_CAUSES, EXIT_CAUSES, CapitalConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.firm_measures import (
    _bin_of,
    _capitalist_exits,
    firm_spells,
    hazard_by_age,
    size_by_age,
    survival,
)
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, coins_per_unit
from econostockes.policy import MIXED_ECONOMY_POLICY, PolicyConfig
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.survival import SurvivalConfig
from econostockes.survival_measures import (
    SOLVENT_CAUSES,
    buffer_days,
    hazard_by_size,
    job_to_job_rate,
    phillips_beveridge,
    wage_bill_share,
    wage_change_shares,
)
from econostockes.system import CAPITALIST, SYSTEMS
from experiments.money import capital_a
from experiments.money.capital_a import FULL, QUICK, SEEDS, SURVIVAL_AGES, _employer_spells, _median_life
from experiments.money.money_smoke import DENSITY, _clean, _nanmean
from experiments.money.several_banks import _flat, _steps, _summary
from experiments.common import add_common_args, log, run_pool

AGE_EDGES = (0, 12, 24, 60, 120, 240)
AGE_BINS = ("0_12", "12_24", "24_60", "60_120", "120_240")
SIZE_EDGES = (1, 2, 5)
SIZE_BINS = ("1", "2_4", "5_plus")
CAUSES = EXIT_CAUSES + BOOK_EXIT_CAUSES  # ruling B1: capital A's `_row` knows only the first

_L1 = dict(posted_wage=True, wage_search=True, vacancy_wages=True)
_BOOKS = dict(firm_books=True)
# arm: (capital A arm, capital overrides, survival switches)
_ARMS: dict[str, tuple[str, dict, dict]] = {
    "capital": ("capital", {}, {}),
    "exit": ("exit", {}, {}),
    "posted": ("capital", {}, dict(posted_wage=True)),
    "search": ("capital", {}, dict(posted_wage=True, wage_search=True)),
    "wages": ("capital", {}, dict(_L1)),
    "wages_taylor": ("capital", {}, dict(_L1, u_star_rule="adaptive")),
    "wages_vu": ("capital", {}, dict(_L1, u_star_rule="vu")),
    "wages_rent": ("capital", {}, dict(_L1, rent_sharing=True)),
    "wages_exit": ("exit", {}, dict(_L1)),
    "books_only": ("capital", dict(exit_rule="books"), dict(_BOOKS)),
    "books": ("capital", dict(exit_rule="books"), dict(_L1, u_star_rule="adaptive", **_BOOKS)),
    "books_guarantee": ("capital", dict(exit_rule="books"),
                        dict(_L1, u_star_rule="adaptive", guarantee=True, **_BOOKS)),
}
_BASELINE = {"capital": None, "exit": "capital", "posted": "capital", "search": "posted",
             "wages": "search", "wages_taylor": "wages", "wages_vu": "wages",
             "wages_rent": "wages", "wages_exit": "exit", "books_only": "capital",
             "books": "wages_taylor", "books_guarantee": "books"}
SWEEPS = {
    "wages": {"raise_step": (0.01, 0.03), "cut_patience": (12, 48), "search_sample": (3, 7),
              "otj_search": (0, 0.3), "reservation_decay": (0.05, 0.2)},
    "books": {"equity_months": (2, 12), "buffer_days": (13, 62), "exit_patience": (3, 12),
              "dormancy_max": (3, 12)},
}
_CAPITAL_FIELDS = ("exit_patience", "dormancy_max")
for _base, _sweeps in SWEEPS.items():
    _from, _cap, _surv = _ARMS[_base]
    for _field, _values in _sweeps.items():
        for _v in _values:
            if _field in _CAPITAL_FIELDS:
                _ARMS[f"{_base}_{_field}_{_v}"] = (_from, dict(_cap, **{_field: _v}), _surv)
            else:
                _ARMS[f"{_base}_{_field}_{_v}"] = (_from, _cap, dict(_surv, **{_field: _v}))
            _BASELINE[f"{_base}_{_field}_{_v}"] = _base
ARMS = tuple(_ARMS)

# Spec section 7's measures with their targets, sources and the built-in / genuine split
# (sources: reports/Firm survival for the ABM.md).
_BDS = "https://www.nber.org/papers/w25382.pdf"
_REPORT = "reports/Firm survival for the ABM.md"
TARGETS = [
    {"check": "M + E - L = M0 + E0 + C and R_b + L_b = D_b + A_b + E_b every month",
     "target": "exact", "type": "code", "source": "identity", "built_in": "code",
     "fields": ["checks.identity_exact", "checks.bank_books_exact"]},
    {"check": "capital identity; firm cash changes only by its booked flows", "target": "exact",
     "type": "code", "source": "capital plan task 6; survival plan task 8", "built_in": "code",
     "fields": ["checks.capital_identity_exact", "checks.firm_cash_exact",
                "checks.nonnegative"]},
    {"check": "profit = owner spending + investment - non-owner net saving - non-capitalist "
     "revenue (Kalecki)", "target": "exact every month", "type": "code",
     "source": "spec section 6", "built_in": "the identity is built in; its terms are genuine",
     "fields": ["checks.pool_exact", "pool"]},
    {"check": "record_survival changes records only", "target": "capital = capital A's capital",
     "type": "code", "source": "regression rule", "built_in": "code",
     "fields": ["checks.capital_matches_capital_a"]},
    {"check": "survival at 1 / 5 / 10 years", "target": "79.6 / 50.6 / 34.7%", "type": "E",
     "source": "https://www.bls.gov/bdm/us_age_naics_00_table7.txt; "
     "https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-"
     "were-still-operating-in-2023.htm", "built_in": "genuine",
     "fields": ["survival_12m", "survival_60m", "survival_120m", "median_life",
                "survival_employer_12m", "survival_employer_60m", "survival_employer_120m",
                "median_life_employer"],
     "note": "the employer reading (first dormant month an exit) is the BLS comparison; a "
             "240-month window cannot see 120-month survival of late entrants"},
    {"check": "monthly hazard by age", "target": "2.03% at age 1 falling to 0.43% at 21-25 "
     "years", "type": "D", "source": _BDS, "built_in": "genuine",
     "fields": [f"hazard_age.{b}" for b in AGE_BINS],
     "note": "bins in months; ages 21-25 years are beyond a 240-month window"},
    {"check": "hazard by size (staff 1, 2-4, 5+)", "target": "reported; expected to fall with "
     "size (mean profit scales with n, noise with sqrt n)", "type": "derived",
     "source": f"{_REPORT}; https://www.nber.org/papers/W16300", "built_in": "genuine",
     "fields": [f"hazard_size.{b}" for b in SIZE_BINS]},
    {"check": "aggregate employer exit", "target": "0.6-0.9%/month", "type": "D",
     "source": "BDS 7.5-9.5%/yr", "built_in": "outcome, not a target to fit",
     "fields": ["exit_rate"]},
    {"check": "size rises with age", "target": "6 -> 24 employees, read as a fourfold rise",
     "type": "E", "source": _BDS, "built_in": "genuine",
     "fields": [f"size_age.{b}" for b in AGE_BINS]},
    {"check": "wage-bill share of capitalist revenue; margin", "target": "reported (99.4% in "
     "capital A); a margin of 15-20% of revenue above the owner's threshold is what the "
     "survival fit needs", "type": "derived", "source": _REPORT, "built_in": "genuine",
     "fields": ["wage_bill_share", "pool.margin"]},
    {"check": "unemployment, all and searching", "target": "reported", "type": "code",
     "source": "spec section 7", "built_in": "genuine",
     "fields": ["unemployment", "searching_unemployment"]},
    {"check": "Phillips curve (annual posted-wage growth on the vacancy rate) and Beveridge "
     "curve (searching u on the vacancy rate)", "target": "positive slope; negative Beveridge "
     "correlation", "type": "M (Lengnick), E", "source": "https://legacy.econ.tuwien.ac.at/lva/"
     "compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf; "
     "https://www.frbsf.org/wp-content/uploads/wp2024-22.pdf", "built_in": "genuine",
     "fields": ["phillips_beveridge"]},
    {"check": "job-to-job moves per employed month", "target": "reported", "type": "E",
     "source": "https://econpapers.repec.org/RePEc:aea:aecrev:v:107:y:2017:i:5:p:364-68",
     "built_in": "in part built in (otj_search phi)", "fields": ["job_to_job_rate"]},
    {"check": "stayers with no base-wage change / a cut in a year", "target": "about 1/3 / 2.4%",
     "type": "E", "source": "https://www.nber.org/system/files/working_papers/w25628/w25628.pdf",
     "built_in": "genuine (the raise step delta 0.019 is built in)",
     "fields": ["wage_changes", "raises_per_year", "cuts_per_year"]},
    {"check": "exits by cause; solvent share of closures", "target": "solvent about 1/3",
     "type": "E", "source": "https://ideas.repec.org/a/kap/sbusec/v21y2003i1d10.1023_"
     "a1024433630958.html", "built_in": "genuine",
     "fields": ["exits", "exit_shares", "exits_age", "exits_size"]},
    {"check": "owner draws and injections", "target": "reported; transfers flow both ways",
     "type": "E", "source": "https://www.jpmorganchase.com/institute/all-topics/business-growth-"
     "and-entrepreneurship/report-cash-flows-balances-and-buffer-days",
     "built_in": "built in (the draws themselves)", "fields": ["draws", "injections"]},
    {"check": "firm cash buffer in days", "target": "median 27, IQR 13-62", "type": "E",
     "source": "https://www.jpmorganchase.com/institute/all-topics/business-growth-and-"
     "entrepreneurship/report-cash-flows-balances-and-buffer-days",
     "built_in": "the median is built in (buffer_days 27); the spread is genuine",
     "fields": ["buffer_days"]},
    {"check": "founding stake in months of the posted wage", "target": "about 6-8 months",
     "type": "E", "source": "https://nber.org/system/files/working_papers/w16272/w16272.pdf",
     "built_in": "capped by equity_months 6 (built in)", "fields": ["founding_stake"]},
    {"check": "Taylor gap u - u* averaging zero", "target": "built in", "type": "code",
     "source": "spec section 7", "built_in": "built in",
     "fields": ["taylor_gap", "policy_rate", "searching_unemployment"]},
    {"check": "entry flow (firm entry rate per capitalist firm-month)",
     "target": "reported against BDS entry rates", "type": "D", "source": _REPORT,
     "built_in": "genuine", "fields": ["entry_rate", "entrants"],
     "note": "spec section 7 lists the entry flow as genuine without a figure; the source "
             "is the report"},
    {"check": "recoveries on written-off claims; price drift", "target": "reported",
     "type": "code", "source": "spec section 7", "built_in": "genuine",
     "fields": ["recoveries", "price_drift", "mean_price"]},
    {"check": "profit-noise / type-spread ratio; entrant-incumbent type gap",
     "target": "4-8; FHS 41% at age 0", "type": "derived", "source": _REPORT,
     "built_in": "plan B (types)", "fields": [], "note": "layers 3-5 are plan B"},
]


def arm_config(arm: str) -> tuple[dict, MoneyConfig, BankingConfig, CapitalConfig,
                                  SurvivalConfig]:
    """The `EconomyConfig` keyword arguments, `MoneyConfig` and `BankingConfig` of capital A's
    base, the arm's `CapitalConfig` (`record_firms`) and `SurvivalConfig`
    (`record_survival`)."""
    if arm not in _ARMS:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    base, cap, surv = _ARMS[arm]
    econ, money, banking, capital = capital_a.arm_config(base)
    return (econ, money, banking, dataclasses.replace(capital, **cap),
            SurvivalConfig(record_survival=True, **surv))


def baseline_of(arm: str) -> str | None:
    """The arm a step is measured against (spec section 7): see the module docstring."""
    if arm not in _BASELINE:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    return _BASELINE[arm]


def _build(seed: int, size: dict, econ: dict, money: MoneyConfig, banking: BankingConfig,
           capital: CapitalConfig, survival_config: SurvivalConfig | None, *,
           policy: PolicyConfig = MIXED_ECONOMY_POLICY) -> Economy:
    """`capital_a._build` (same graph and generator keys) with `survival_config` and `policy`
    (the mixed-economy policy unless given; public finance task 6)."""
    graph = build_graph(size["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    kw = {} if survival_config is None else {"survival": survival_config}
    return Economy(EconomyConfig(n_agents=size["n_agents"], **econ), graph, rng,
                   policy, system=SYSTEMS["capitalism"], money_config=money,
                   banking=banking, capital=capital, **kw)


def _quantiles(values) -> dict:
    v = np.asarray(list(values), dtype=float)
    if v.size == 0:
        return {"median": math.nan, "q25": math.nan, "q75": math.nan, "n": 0}
    q25, median, q75 = np.percentile(v, [25, 50, 75])
    return {"median": float(median), "q25": float(q25), "q75": float(q75), "n": int(v.size)}


def _exits_binned(window, causes: tuple[str, ...] = CAUSES) -> tuple[dict, dict, int, int]:
    """Capitalist exits in window[i + 1] of firms alive at window[i], by cause x the firm's age
    bin and by cause x its staff at window[i] (0, 1, 2-4, 5+), plus the exits left out of
    each (born after window[i], older than the last age edge, or in window[0]). `causes` is
    the cause list of the keys (plan A's by default; plan B adds its learning exit)."""
    by_age = {f"{c}.{b}": 0 for c in causes for b in AGE_BINS}
    size_bins = ("0", *SIZE_BINS)
    by_size = {f"{c}.{b}": 0 for c in causes for b in size_bins}
    total = sum(len(_capitalist_exits(window, i)) for i in range(len(window)))
    age_n = size_n = 0
    for i in range(len(window) - 1):
        rec = window[i]
        for head, born, _, cause in _capitalist_exits(window, i + 1):
            if int(rec.capital.born[head]) != born or rec.firm_type[head] != CAPITALIST:
                continue
            a = _bin_of(np.array([rec.month - 1 - born]), AGE_EDGES)[0]
            if a >= 0:
                by_age[f"{cause}.{AGE_BINS[a]}"] += 1
                age_n += 1
            staff = int(rec.capital.staff[head])
            s = 0 if staff == 0 else 1 + int(_bin_of(np.array([staff]),
                                                       (*SIZE_EDGES, math.inf))[0])
            by_size[f"{cause}.{size_bins[s]}"] += 1
            size_n += 1
    return by_age, by_size, total - age_n, total - size_n


def _per_firm_month(total: int, firm_months: int, on: bool) -> dict:
    if not on:
        return {"total": math.nan, "per_firm_month": math.nan}
    return {"total": total, "per_firm_month": total / firm_months if firm_months else math.nan}


def _row(records: list, start: int, sv: SurvivalConfig, stakes: list[float],
         banks_on: bool, causes: tuple[str, ...] = CAUSES) -> dict:
    """One run's measures over the window `records[start:]` (see the module docstring);
    `causes` the exit causes of the exits dict and the binned exits (plan A's by default)."""
    window = records[start:]
    last = window[-1].month - 1
    n = records[0].agent_money.size
    years = len(window) / 12
    spells = firm_spells(records, start)
    employer = _employer_spells(spells, window)
    s = survival(spells, SURVIVAL_AGES, last)
    se = survival(employer, SURVIVAL_AGES, last)
    caps = [r.capital for r in window]
    svs = [r.survival for r in window]
    exits = {c: 0 for c in causes}
    for c in caps:
        for *_, cause, ftype in c.exits:
            if ftype == CAPITALIST:
                exits[cause] = exits.get(cause, 0) + 1
    total_exits = sum(exits.values())
    shares = {c: (k / total_exits if total_exits else math.nan) for c, k in exits.items()}
    # a solvent cause outside `causes` (plan B's learning exit in a plan A arm) never occurs
    shares["solvent"] = (sum(exits.get(c, 0) for c in SOLVENT_CAUSES) / total_exits
                         if total_exits else math.nan)
    by_age, by_size, unbinned_age, unbinned_size = _exits_binned(window, causes)
    capitalist = [r.firm_type == CAPITALIST for r in window]
    firm_months = sum(int(c.sum()) for c in capitalist)

    def share(k):
        return _nanmean(r.class_counts[:, k].sum() / n for r in window)

    ms = [r.monetary for r in window]
    loan_months = sum(int(m.firms_with_loan) for m in ms)
    pool_keys = ("profit", "owner_spending", "investment", "nonowner_net_saving",
                 "noncapitalist_revenue")
    cap_revenue = sum(int(r.revenue) - x.noncapitalist_revenue for r, x in zip(window, svs))
    pool = {k: _nanmean(getattr(x, k) for x in svs) for k in pool_keys}
    pool["capitalist_revenue"] = cap_revenue / len(window)
    pool["margin"] = (sum(x.profit for x in svs) / cap_revenue) if cap_revenue else math.nan
    books = sv.firm_books
    draws = sum(int(x.draws[c].sum()) for x, c in zip(svs, capitalist))
    injected = sum(int(x.injected[c].sum()) for x, c in zip(svs, capitalist))
    hs = hazard_by_size(records, start, SIZE_EDGES)
    return {
        "entrants": len(spells),
        **{f"survival_{a}m": s[a] for a in SURVIVAL_AGES},
        "median_life": _median_life(spells, last),
        **{f"survival_employer_{a}m": se[a] for a in SURVIVAL_AGES},
        "median_life_employer": _median_life(employer, last),
        "hazard_age": dict(zip(AGE_BINS, hazard_by_age(records, start, AGE_EDGES).tolist())),
        "hazard_size": dict(zip(SIZE_BINS, hs.tolist())),
        "size_age": dict(zip(AGE_BINS, size_by_age(records, start, AGE_EDGES).tolist())),
        "exit_rate": total_exits / firm_months if firm_months else math.nan,
        "exits": exits,
        "exit_shares": shares,
        "exits_age": by_age,
        "exits_unbinned_age": unbinned_age,
        "exits_size": by_size,
        "exits_unbinned_size": unbinned_size,
        "capitalist_firms": firm_months / len(window),
        "dormant_share": _nanmean(c.dormant / k for c, f in zip(caps, capitalist)
                                  if (k := int(f.sum()))),
        "wage_bill_share": wage_bill_share(records, start),
        "pool": pool,
        "capitalist_share": share(CAPITALISTS),
        "worker_share": share(WORKERS),
        "unemployment": share(UNEMPLOYED),
        "searching_unemployment": _nanmean(x.searching_unemployed / n for x in svs)
        if sv.wage_search else math.nan,
        # mean of (searching u - recorded u*) over the window; months with u* NaN are skipped
        # (null when u* is never set: arms without a Taylor rule)
        "taylor_gap": _nanmean(x.searching_unemployed / n - x.u_star for x in svs)
        if sv.wage_search else math.nan,
        "entry_rate": len(spells) / firm_months if firm_months else math.nan,
        "phillips_beveridge": phillips_beveridge(records, start),
        "job_to_job_rate": job_to_job_rate(records, start) if sv.wage_search else math.nan,
        "wage_changes": wage_change_shares(records, start),
        "raises_per_year": sum(x.raises for x in svs) / years,
        "cuts_per_year": sum(x.cuts for x in svs) / years,
        "draws": _per_firm_month(draws, firm_months, books),
        "injections": _per_firm_month(injected, firm_months, books),
        "buffer_days": buffer_days(records, start) if books else _quantiles([]),
        "founding_stake": _quantiles(stakes) if books else _quantiles([]),
        "recoveries": sum(x.recoveries for x in svs),
        "vacancies_month": _nanmean(x.vacancies_total for x in svs),
        "policy_rate": _nanmean(m.policy_rate for m in ms),
        "mean_price": _nanmean(m.price_level for m in ms),
        "mean_unit_price": _nanmean(coins_per_unit(r.price, r.goods_sold) for r in window),
        "price_drift": float(ms[-1].price_index / ms[0].price_index)
        if ms[0].price_index > 0 else math.nan,
        "firm_defaults_per_loan_month": sum(int(m.firm_defaults) for m in ms) / loan_months
        if loan_months else math.nan,
        "bank_failures": int(sum(int(m.bank_failures) for m in ms)),
        "max_abs_identity_gap": max(abs(int(r.monetary.identity_gap)) for r in records),
        "max_abs_book_gap": max(int(np.abs(r.monetary.banks.book_gap).max()) for r in records)
        if banks_on else 0,
        "min_money": min(int(r.agent_money.min()) for r in records),
        "min_firm_cash": min(int(r.firm_cash.min()) for r in records),
    }


def _pool_gap(economy: Economy, rec) -> int:
    """The record's pool identity and the cross-check against the economy's pool terms
    (`Economy._pool`, read-only): the largest absolute gap, 0 when exact. Government
    purchases (public finance task 4, preflight B4; 0 off) are a demand term of both."""
    s, p = rec.survival, economy._pool
    return max(abs(s.profit - (s.owner_spending + s.investment + s.government_spending
                               - s.nonowner_net_saving - s.noncapitalist_revenue)),
               abs(p["capitalist_revenue"] + p["noncapitalist_revenue"] - p["final_spending"]),
               abs(p["final_spending"] - p["owner_spending"] - p["other_spending"]
                   - p["investment"] - p["government_spending"]),
               abs(s.government_spending - p["government_spending"]),
               abs(int(rec.revenue) - p["final_spending"]))


def _stakes(economy: Economy, rec) -> list[float]:
    """Founding equity in months of the founder's wage for the capitalist firms founded this
    month: the posted wage, or without posted wages one wage <w> (`_two_avg_wage // 2`)."""
    # the `or` fallback applies only to arms without posted wages (posted_wage is all 0 there);
    # with posted wages a founder's month-end posted wage is positive
    out = []
    founded = (rec.capital.born == rec.month - 1) & (rec.firm_type == CAPITALIST)
    for h in np.flatnonzero(founded).tolist():
        wage = int(rec.survival.posted_wage[h]) or economy._two_avg_wage // 2
        if wage > 0:
            out.append(int(rec.survival.equity[h]) / wage)
    return out


def _final(economy: Economy, records: list) -> tuple:
    return (int(economy.total_money()), economy.home.copy(), economy.employer.copy(),
            economy.money.copy(), [int(np.sum(r.goods_sold)) for r in records])


def _run_one(task: tuple) -> dict:
    """One arm and seed, or capital A's `capital` arm without a survival config (arm None)."""
    arm, seed, size = task
    started = time.perf_counter()
    if arm is None:
        econ, money, banking, capital = capital_a.arm_config("capital")
        economy = _build(seed, size, econ, money, banking, capital, None)
        records = [economy.step_month() for _ in range(size["months"])]
        return {"row": None, "final": _final(economy, records),
                "seconds": time.perf_counter() - started}
    econ, money, banking, capital, sv = arm_config(arm)
    economy, records, stakes, gaps = _simulate(seed, size, econ, money, banking, capital, sv)
    row = _row(records, size["discard"], sv, stakes, records[0].monetary.banks is not None)
    for k, g in gaps.items():
        row[f"max_abs_{k}_gap"] = g
    return {"row": row, "final": _final(economy, records),
            "seconds": time.perf_counter() - started}


def _simulate(seed: int, size: dict, econ: dict, money: MoneyConfig, banking: BankingConfig,
              capital: CapitalConfig, sv: SurvivalConfig, *,
              policy: PolicyConfig = MIXED_ECONOMY_POLICY) -> tuple[Economy, list, list, dict]:
    """One run of `size["months"]` months under `policy` (`_build`): the economy at the end,
    its records, the founding stakes of the window months (under `firm_books`) and the largest
    gaps of the capital, the firm-cash and the pool identities (checked every month)."""
    economy = _build(seed, size, econ, money, banking, capital, sv, policy=policy)
    records, stakes = [], []
    gaps = {"capital": 0, "firm_cash": 0, "pool": 0}
    for month in range(size["months"]):
        rec = economy.step_month()
        records.append(rec)
        gaps["capital"] = max(gaps["capital"], abs(int(economy.capital_identity_gap())))
        gaps["firm_cash"] = max(gaps["firm_cash"], abs(int(rec.survival.firm_cash_gap)),
                                abs(int(economy.firm_cash_gap())))
        gaps["pool"] = max(gaps["pool"], _pool_gap(economy, rec))
        if month >= size["discard"] and sv.firm_books:
            stakes += _stakes(economy, rec)
    return economy, records, stakes, gaps


def _same(a: tuple, b: tuple) -> bool:
    return (a[0] == b[0] and np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])
            and np.array_equal(a[3], b[3]) and a[4] == b[4])


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm on every seed; write `survival_a.json` into `out_dir`. `workers` processes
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
    if "capital" in arms:
        tasks += [(None, s, size) for s in seeds]
    outputs = run_pool(_run_one, tasks, workers, started)
    by_task = dict(zip(((t[0], t[1]) for t in tasks), outputs))
    rows = {arm: [by_task[(arm, s)]["row"] for s in seeds] for arm in arms}
    summary = {arm: _summary(r) for arm, r in rows.items()}
    steps = {arm: {"arm": arm, "baseline": baseline_of(arm), "diff": "arm - baseline",
                   "fields": _steps(rows[arm], rows[baseline_of(arm)])}
             for arm in arms if baseline_of(arm) in rows}
    flat = [_flat(r) for arm in arms for r in rows[arm]]
    checks = {
        "identity_exact": all(f["max_abs_identity_gap"] == 0 for f in flat),
        "bank_books_exact": all(f["max_abs_book_gap"] == 0 for f in flat),
        "capital_identity_exact": all(f["max_abs_capital_gap"] == 0 for f in flat),
        "firm_cash_exact": all(f["max_abs_firm_cash_gap"] == 0 for f in flat),
        "pool_exact": all(f["max_abs_pool_gap"] == 0 for f in flat),
        "nonnegative": all(f["min_money"] >= 0 and f["min_firm_cash"] >= 0 for f in flat),
        "capital_matches_capital_a": all(
            _same(by_task[("capital", s)]["final"], by_task[(None, s)]["final"]) for s in seeds)
        if "capital" in arms else None,
    }
    result = _clean({
        "size": size, "seeds": seeds, "window": [size["discard"], size["months"]],
        "arms": arms, "baselines": {arm: baseline_of(arm) for arm in arms},
        "capital": {arm: dataclasses.asdict(arm_config(arm)[3]) for arm in arms},
        "survival": {arm: dataclasses.asdict(arm_config(arm)[4]) for arm in arms},
        "rows": rows, "summary": summary, "steps": steps, "checks": checks,
        "targets": TARGETS,
        "run_seconds": {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["seconds"] for t in tasks},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "survival_a.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

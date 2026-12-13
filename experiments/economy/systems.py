"""Economic-system experiments: capitalism, worker co-ops, state firms and the mixed economy.

Five experiments (docs/superpowers/specs/2026-11-18-economic-systems-design.md, section 5): the
presets against their scorecards, a demand shock under capitalism and co-ops, monopoly under
increasing returns with and without the marginal-revenue hiring brake, the soft budget
constraint of state firms, and the phase indicators of thesis Q1 with the stage 5 boundary rule.

Usage: uv run python -m experiments.economy.systems [--quick] [--out results] [--seed 0] [--workers N]
"""

import argparse
import dataclasses
import json
import math
import os
import pathlib
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from econostockes.economy import Economy, EconomyConfig  # noqa: E402
from econostockes.firms import (  # noqa: E402
    firm_exit_hazard,
    firm_producers,
    firm_sizes,
    labour_income_share,
    local_hhi,
    size_tail_exponent,
    type_shares,
)
from econostockes.graph import build_graph  # noqa: E402
from econostockes.metrics import gini, top_share  # noqa: E402
from econostockes.policy import MIXED_ECONOMY_POLICY, PolicyConfig  # noqa: E402
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS  # noqa: E402
from econostockes.response import log_ratio  # noqa: E402
from econostockes.shocks import step_schedule  # noqa: E402
from econostockes.system import (  # noqa: E402
    CAPITALIST,
    COOPERATIVE,
    NO_FIRM,
    STATE,
    SYSTEMS,
)
from econostockes.timeseries import mobility, output_per_head, tax_take  # noqa: E402
from experiments.common import clean, log, ratio, summary  # noqa: E402

EXPERIMENTS = ("presets", "shock", "monopoly", "soft_budget", "phases")

MONTHS_PER_YEAR = 12
YEARS, BURN_IN_YEARS, SEEDS = 25, 5, 5
N_NODES, DENSITY, N_AGENTS = 10, 0.3, 2000
QUICK_AGENT_DIVISOR, QUICK_YEAR_DIVISOR, QUICK_MIN_YEARS, QUICK_BURN_IN_YEARS = 10, 5, 3, 1
QUICK_SEEDS = 2
MIN_AGENTS_PER_MARKET_QUICK = 20

# Preset name -> (system preset, policy name).
PRESETS = {
    "capitalism": ("capitalism", "none"),
    "cooperative": ("cooperative", "none"),
    "cooperative_wealth_tax": ("cooperative", "wealth_tax"),
    "state": ("state", "none"),
    "mixed": ("mixed", "mixed"),
}
POLICIES = {"none": None, "wealth_tax": PolicyConfig(wealth_tax_rate=0.02),
            "mixed": MIXED_ECONOMY_POLICY}

SHOCK_SYSTEMS = ("capitalism", "cooperative")
SHOCK_FACTOR = 2.0
# Months of the full 25-year run; scaled to fit in quick mode. The shock runs from shock_start
# to shock_end - 1 (months 120 to 143); paths cover path_start to path_end - 1 (108 to 179).
SHOCK_WINDOWS = {"path_start": 108, "shock_start": 120, "shock_end": 144, "path_end": 180,
                 "last": 12}

SCALE_EXPONENTS = (1.0, 1.1, 1.2, 1.3)
HIRE_RULES = ("cash", "marginal_revenue")
BAILOUT_PROBS = (0.0, 0.25, 0.5, 0.75, 0.95, 1.0)

HHI_THRESHOLD, HHI_LOWER_THRESHOLD = 1800.0, 1000.0
MOBILITY_LAGS = (1, 3, 6)
INDICATORS = ("oligarchy", "stratification", "concentration")
TYPE_NAMES = {CAPITALIST: "capitalist", COOPERATIVE: "cooperative", STATE: "state"}

# ----- scorecard targets (reports/Economic system parameters for ABM.md, section "Stylised facts
# give each preset a falsifiable scorecard"). `measure` and `range` are added where a target
# is a numeric band on a quantity stored here; everything else is copied as text. ------------

_ILO = ("ILO/OECD 2015, https://g20.utoronto.ca/2015/The-Labour-Share-in-G20-Economies.pdf; "
        "ILO WESO 2024, https://en.amwalalghad.com/wp-content/uploads/2024/09/"
        "WESO-September-2024-Updat.pdf")
_WRIGHT = "Wright 2005, https://arxiv.org/abs/cond-mat/0401053"
_PEROTIN = ("Pérotin 2015, https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/"
            "5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf")
_HSIEH = "Hsieh & Song 2015, https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf"
_WB = ("World Bank 10820, https://documents1.worldbank.org/curated/en/"
       "099123406252440384/pdf/IDU149dc671915bcb141051b0d4105d073392111.pdf")
_IMF = "IMF WP/17/221, https://www.imf.org/-/media/files/publications/wp/2017/wp17221.pdf.md"


def _t(target, value, source, measure=None, lo=None, hi=None):
    row = {"target": target, "value": value, "source": source}
    if measure is not None:
        row["measure"] = measure
        row["range"] = [lo, hi]
    return row


_ALL_TARGETS = [
    _t("Local-market HHI", "report share of markets above 1,800 and above 1,000; leader turnover",
       "2023 Merger Guidelines, https://www.justice.gov/d9/2023-12/2023%20Merger%20Guidelines.pdf"),
]
_CAPITALISM_TARGETS = [
    _t("Wage share (wages / revenue)", "0.55–0.66 (ILO global 0.53; OECD adjusted 0.617–0.661)",
       _ILO, "wage_share", 0.55, 0.66),
    _t("Profit share", "0.25–0.45", f"Foley & Michl via {_WRIGHT}"),
    _t("Firm size CCDF exponent", "1.0–1.1",
       "Axtell 2001, https://faculty.sites.iastate.edu/tesfatsi/archive/tesfatsi/"
       "USFirmSizesAreZipfDistributed.RAxtell2001.pdf", "firm_size_tail_exponent", 1.0, 1.1),
    _t("Growth-rate shape; s.d. slope on size", "tent-shaped; −0.06 to −0.16",
       "Axtell 2016, https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf"),
    _t("Survival of new establishments", "~35% at 10 years; first-year drop largest",
       "BLS TED 2024, https://www.bls.gov/opub/ted/2024/"
       "34-7-percent-of-business-establishments-born-in-2013-were-still-operating-in-2023.htm"),
    _t("Year-to-year survival, early years", "~82%, rising above 86% by year 5",
       "Knaup & Piazza 2007, https://www.bls.gov/opub/mlr/2007/09/art1full.pdf"),
    _t("Cohort jobs lost to exit by age 5; annual exit (manufacturing establishments)",
       "~50%; ~8%", "Decker et al. 2014, https://www.econ.umd.edu/sites/www.econ.umd.edu/files/"
       "pubs/JEP_DHJM.pdf"),
    _t("Monthly firm exit hazard (from the survival figures above, report text after the table)",
       "about 0.69% to 1.15% a month, front-loaded",
       "BLS TED 2024; Knaup & Piazza 2007; Decker et al. 2014 (converted in the report)",
       "firm_exit_hazard", 0.0069, 0.0115),
    _t("Slope of ln(output) on ln(size)", "≈ 1",
       "Basu & Fernald 1997, https://econpapers.repec.org/RePEc:ucp:jpolec:v:105:y:1997:i:2:"
       "p:249-83"),
    _t("90–10 TFP ratio (if firm productivity is heterogeneous)", "~1.92",
       "Syverson 2011, https://www.nber.org/system/files/working_papers/w15712/w15712.pdf"),
    _t("Class shares (model benchmark)", "~71% workers, 12% owners, 17% unemployed", _WRIGHT,
       "unemployment", 0.17, 0.17),
]
_COOP_TARGETS = [
    _t("Response to demand shock", "income per member falls; headcount near flat; no negative "
       "employment response to price",
       "Craig & Pencavel 1992, https://ideas.repec.org/a/aea/aecrev/v82y1992i5p1083-105.html; "
       + _PEROTIN),
    _t("Volatility vs capitalist", "employment lower, pay higher; within-firm dispersion lower",
       "Burdín & Dean 2009, https://econpapers.repec.org/RePEc:eee:jcecon:v:37:y:2009:i:4:"
       "p:517-533"),
    _t("Dissolution hazard ratio vs capitalist",
       "0.71–0.75 overall; 0.54 low-capital; ~1.0 capital-intensive (France ~1.0)",
       "Burdín 2013, https://docs.iza.org/dp7412.pdf"),
    _t("Mean and median size vs capitalist", "≥ 1 (Italy 1.25× mean, 2.1× median)", _PEROTIN),
    _t("Within-firm top/bottom income", "≤ 3 structural, ≤ 6 overall",
       "Mondragon history, https://www.mondragon-corporation.com/en/history/page/2/; CSM 2024, "
       "https://csmonitor.com/Business/2024/0513/"
       "income-inequality-capitalism-mondragon-corporation"),
    _t("Member share of workforce", "≥ 0.75 with guard; degeneration only without it", _PEROTIN),
]
_STATE_TARGETS = [
    _t("Annual exit rate (soft budget)", "<1% vs 12–13% private; ~13% once hardened", _HSIEH),
    _t("Labour productivity vs private", "0.60–0.75 (China); 0.62–0.68 (Europe)",
       f"{_HSIEH}; {_WB}"),
    _t("Profit margin vs private", "6.3–7.8 pp lower", _WB),
    _t("Excess employment; wage per worker", "10–40% overstaffing; pay above private",
       f"{_HSIEH}; {_IMF}"),
    _t("Entry rate vs private", "~0.28× (2.1% vs 7.6% per year)", _HSIEH),
    _t("Productivity gap with competition vs without", "larger with competing sellers",
       "Mühlenkamp 2013, https://mpra.ub.uni-muenchen.de/47570/1/MPRA_paper_47570.pdf"),
]
_MIXED_TARGETS = [
    _t("Tax / output", "0.18–0.45, centre 0.34",
       "OECD 2025, https://www.oecd.org/en/publications/revenue-statistics-2025_3a264267-en/"
       "full-report/tax-revenue-trends-1965-2024_98c75833.html", "tax_to_output", 0.18, 0.45),
    _t("Social transfers / output", "0.15–0.30, centre ~0.21",
       "OECD social spending, https://www.oecd.org/en/topics/social-spending.html",
       "welfare_to_output", 0.15, 0.30),
    _t("SOE share of employment", "0.005–0.08", _IMF, "state_type_share", 0.005, 0.08),
    _t("Volatility vs capitalism", "lower at similar growth (model benchmark)",
       "Dosi et al. 2012, https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf"),
]
TARGETS = {
    "capitalism": _CAPITALISM_TARGETS + _ALL_TARGETS,
    "cooperative": _COOP_TARGETS + _ALL_TARGETS,
    "cooperative_wealth_tax": _COOP_TARGETS + _ALL_TARGETS,
    "state": _STATE_TARGETS + _ALL_TARGETS,
    "mixed": _MIXED_TARGETS + _ALL_TARGETS,
}
TARGETS_SOURCE = ("reports/Economic system parameters for ABM.md, section 'Stylised facts give "
                  "each preset a falsifiable scorecard'")

GENERATORS_NOTE = (
    "graph from default_rng([seed, 0, seed_index]), shared by every setting of an experiment; "
    "economy from default_rng([seed, experiment_index + 1, setting_index, seed_index]) "
    "(experiment_index is the position in EXPERIMENTS; +1 because numpy's SeedSequence treats "
    "trailing zeros as absent). A treated run and its control use the same economy key in two "
    "separately built generators. The soft budget's capitalist reference is the presets "
    "experiment's capitalism run of the same seed (same keys).")

MEASURE_NOTES = {
    "window": "every run discards its first burn_in_years; measures are over the kept months",
    "class_shares": "capitalists, workers, unemployed over agents, mean over kept months",
    "unemployment": "the unemployed class share",
    "type_shares": "firms.type_shares (share of employed people by firm type), mean over the "
                   "kept months that have any (nan months skipped)",
    "output_per_head": "timeseries.output_per_head",
    "labour_income_share": "firms.labour_income_share over the kept months",
    "wage_share": "summed wage_bill / summed MonthRecord.revenue over the kept months (revenue "
                  "of every firm type; wage_bill has no co-op distributions); null when there is "
                  "no revenue",
    "firm_exit_hazard": "firms.firm_exit_hazard over the kept months; *_by_type the same pooled "
                        "count restricted to firms of that type in the earlier month",
    "firm_size": "firms.firm_sizes pooled over all firm-months of the kept months: mean and "
                 "median; tail exponent firms.size_tail_exponent of the pooled sizes "
                 "(tail_fraction 0.1)",
    "largest_firm_share": "per month the largest firm size over the sum of firm sizes, mean over "
                          "kept months",
    "hhi": "firms.local_hhi pooled over all market-months with sales: median, and share above "
           "1,800 and above 1,000",
    "gini_before_payout": "metrics.gini of agent_money - agent_welfare, mean over kept months",
    "top1_before_payout": "metrics.top_share(., 0.01) of agent_money - agent_welfare, mean over "
                          "kept months",
    "mobility": "timeseries.mobility(kept months, lag) of agent_money for lags 1, 3, 6",
    "treasury_share, firm_cash_share": "treasury and summed firm cash over total money, mean over "
                                       "kept months",
    "tax_take": "timeseries.tax_take (taxes over MonthRecord.revenue)",
    "tax_to_output, welfare_to_output": "summed taxes / welfare over the value of goods sold "
                                        "(sum of price * goods sold)",
    "bailouts_per_month": "mean over kept months of MonthRecord.bailouts",
    "bailout_coverage": "summed bailouts over the summed state wage shortfall, the shortfall of a "
                        "wage payment being the state wage minus the firm's cash before any "
                        "bailout; it equals bailout coins plus wage coins left unpaid, counted in "
                        "the worker by wrapping Economy._pay_wage (no behaviour changed); null "
                        "where there was no shortfall",
    "goods_per_worker_*": "summed firm_sold of heads of that type over the summed people working "
                          "in firms of that type (firms.firm_sizes) over the kept months",
    "state_productivity_relative": "goods_per_worker_state of a soft-budget run over "
                                   "goods_per_worker_capitalist of the capitalism preset run of "
                                   "the same seed",
    "shock_paths": "for the firms whose head lives at the hub (most neighbours, lowest index on a "
                   "tie): log(treated / control) per month of goods sold at the hub, of people "
                   "working in those firms, and of pay per worker (capitalism: gross wage income "
                   "of their staff per staff member; co-ops: member income per member), mean and "
                   "sd over seeds",
    "headcount_response, pay_response": "per seed, mean of the headcount / pay path over the last "
                                        "12 months of the shock; ratio = headcount / pay response "
                                        "per seed",
    "phases": "oligarchy = top1_before_payout; stratification = 1 - mobility_6m; concentration "
              "= share of market-months with HHI above 1,800; shock settings use the control "
              "runs",
    "boundary_rule": "between adjacent settings, change = difference of seed means; passes when "
                     "|change| exceeds the larger of the two settings' seed sds and every seed's "
                     "change (paired by seed index) has the sign of the mean change",
    "sd": "sample standard deviation (ddof 1) over the finite seed values",
}


# ----- sizes ---------------------------------------------------------------------------------

def _agents(quick: bool) -> int:
    if not quick:
        return N_AGENTS
    return max(N_AGENTS // QUICK_AGENT_DIVISOR, MIN_AGENTS_PER_MARKET_QUICK * N_NODES)


def _years(quick: bool) -> tuple[int, int]:
    if not quick:
        return YEARS, BURN_IN_YEARS
    return max(YEARS // QUICK_YEAR_DIVISOR, QUICK_MIN_YEARS), QUICK_BURN_IN_YEARS


def _shock_windows(n_months: int) -> dict:
    """SHOCK_WINDOWS scaled from the 300-month run to `n_months` (identity at 300)."""
    full = YEARS * MONTHS_PER_YEAR
    if n_months == full:
        return dict(SHOCK_WINDOWS)
    scale = n_months / full
    w = {k: max(1, round(v * scale)) for k, v in SHOCK_WINDOWS.items()}
    w["path_end"] = min(w["path_end"], n_months)
    return w


# ----- one run -------------------------------------------------------------------------------

@dataclass(frozen=True)
class Task:
    experiment: str
    setting_index: int
    seed_index: int
    seed: int
    n_agents: int
    months: int
    burn_months: int
    system: str  # a key of SYSTEMS
    policy: str = "none"  # a key of POLICIES
    overrides: tuple = ()  # (field, value) pairs replacing the preset's SystemConfig fields
    shocked: bool = False
    shock_start: int = 0
    shock_end: int = 0
    pay_kind: str = "wage"  # "wage" or "member": pay measured in the shock paths

    @property
    def key(self) -> tuple:
        return (self.experiment, self.setting_index, self.seed_index, self.shocked)


def _hub(degrees) -> int:
    """The market with the most neighbours, lowest index on a tie."""
    return int(np.argmax(np.asarray(degrees)))


def _nanmean(values) -> float:
    a = np.asarray(values, dtype=float)
    ok = np.isfinite(a)
    return float(a[ok].mean()) if ok.any() else math.nan


def _hub_month(record, hub: int, pay_kind: str) -> tuple[float, float, float, float]:
    """(goods sold at the hub, people working in firms headed there, pay of the paid people of
    those firms, number of those paid people)."""
    heads, people = firm_producers(record)
    at_hub = record.agent_home[heads] == hub
    headcount = float(people[at_hub].sum())
    firm = record.agent_firm
    head_home = np.where(firm >= 0, record.agent_home[np.maximum(firm, 0)], -1)
    head_type = np.where(firm >= 0, record.firm_type[np.maximum(firm, 0)], NO_FIRM)
    in_hub_firm = (firm >= 0) & (head_home == hub)
    if pay_kind == "wage":  # staff of capitalist firms (the owner is not paid a wage)
        paid = in_hub_firm & (head_type == CAPITALIST) & (firm != np.arange(len(firm)))
        pay = float(record.agent_wage_income[paid].sum())
    else:  # members of co-ops, the head included
        paid = in_hub_firm & (head_type == COOPERATIVE)
        pay = float(record.agent_member_income[paid].sum())
    return float(record.goods_sold[hub]), headcount, pay, float(paid.sum())


def _exit_hazard_of(records, firm_type: int) -> float:
    exits = firm_months = 0
    for before, after in zip(records[:-1], records[1:]):
        present = before.firm_type == firm_type
        exits += int((present & (after.firm_type == NO_FIRM)).sum())
        firm_months += int(present.sum())
    return exits / firm_months if firm_months else math.nan


def _window_measures(kept: list, shortfall: int) -> dict:
    """Every per-run measure over the kept months (see MEASURE_NOTES)."""
    n = len(kept[0].agent_money)
    total_money = float(kept[0].total_money)
    counts = np.array([r.class_counts.sum(axis=0) for r in kept], dtype=float).mean(axis=0) / n
    shares = [type_shares(r) for r in kept]
    sizes = [firm_sizes(r) for r in kept]
    pooled = np.concatenate(sizes) if sizes else np.zeros(0)
    try:
        tail = size_tail_exponent(pooled)
    except ValueError:
        tail = math.nan
    largest = [ratio(s.max(), s.sum()) if s.size else math.nan for s in sizes]
    hhi = np.array([local_hhi(r) for r in kept], dtype=float)
    hhi = hhi[np.isfinite(hhi)]
    before = [r.agent_money - r.agent_welfare for r in kept]
    value = sum(float(np.nansum(r.price * r.goods_sold)) for r in kept)
    taxes = sum(int(r.taxes.sum()) for r in kept)
    welfare = sum(int(r.welfare.sum()) for r in kept)
    revenue = sum(int(r.revenue) for r in kept)
    bailouts = sum(int(r.bailouts) for r in kept)
    goods_by_type = dict.fromkeys(TYPE_NAMES, 0.0)
    people_by_type = dict.fromkeys(TYPE_NAMES, 0.0)
    for r in kept:
        heads, people = firm_producers(r)
        types = r.firm_type[heads]
        for t in TYPE_NAMES:
            goods_by_type[t] += float(r.firm_sold[heads[types == t]].sum())
            people_by_type[t] += float(people[types == t].sum())
    m = {
        "class_shares": {"capitalists": float(counts[CAPITALISTS]),
                         "workers": float(counts[WORKERS]),
                         "unemployed": float(counts[UNEMPLOYED])},
        "unemployment": float(counts[UNEMPLOYED]),
        "output_per_head": output_per_head(kept),
        "labour_income_share": labour_income_share(kept),
        "wage_share": ratio(sum(int(r.wage_bill) for r in kept), revenue),
        "firm_exit_hazard": firm_exit_hazard(kept),
        "mean_firm_size": float(pooled.mean()) if pooled.size else math.nan,
        "median_firm_size": float(np.median(pooled)) if pooled.size else math.nan,
        "firm_size_tail_exponent": tail,
        "largest_firm_share": _nanmean(largest),
        "median_hhi": float(np.median(hhi)) if hhi.size else math.nan,
        "share_markets_hhi_above_1800": float((hhi > HHI_THRESHOLD).mean()) if hhi.size
        else math.nan,
        "share_markets_hhi_above_1000": float((hhi > HHI_LOWER_THRESHOLD).mean()) if hhi.size
        else math.nan,
        "gini_before_payout": float(np.mean([gini(b) for b in before])),
        "top1_before_payout": float(np.mean([top_share(b, 0.01) for b in before])),
        "treasury_share": float(np.mean([r.treasury for r in kept])) / total_money,
        "firm_cash_share": float(np.mean([r.firm_cash.sum() for r in kept])) / total_money,
        "tax_take": tax_take(kept),
        "tax_to_output": ratio(taxes, value),
        "welfare_to_output": ratio(welfare, value),
        "bailouts_per_month": bailouts / len(kept),
        "bailout_coverage": ratio(bailouts, shortfall),
    }
    for t, name in TYPE_NAMES.items():
        m[f"{name}_type_share"] = _nanmean([s[name] for s in shares])
        m[f"exit_hazard_{name}"] = _exit_hazard_of(kept, t)
        m[f"goods_per_worker_{name}"] = ratio(goods_by_type[t], people_by_type[t])
    for lag in MOBILITY_LAGS:
        m[f"mobility_{lag}m"] = mobility(kept, lag)
    return m


def _run_one(task: Task) -> dict:
    started = time.perf_counter()
    graph = build_graph(N_NODES, "random", np.random.default_rng([task.seed, 0, task.seed_index]),
                        density=DENSITY)
    rng = np.random.default_rng([task.seed, EXPERIMENTS.index(task.experiment) + 1,
                                 task.setting_index, task.seed_index])
    system = dataclasses.replace(SYSTEMS[task.system], **dict(task.overrides))
    config = EconomyConfig(n_agents=task.n_agents)
    economy = Economy(config, graph, rng, POLICIES[task.policy], system=system)
    # The state wage shortfall is not recorded: count the wage coins state firms leave unpaid
    # (state wage minus wage paid); shortfall = bailout coins + unpaid coins. The wrapper only
    # counts, so the run is unchanged.
    state_wage = round((1 + system.state_wage_premium) * config.average_wage)
    unpaid = [0]
    pay_wage = economy._pay_wage

    def counting_pay_wage(head: int, worker: int, w: int) -> None:
        if economy.firm_type[head] == STATE:
            unpaid[0] += state_wage - w
        pay_wage(head, worker, w)

    economy._pay_wage = counting_pay_wage
    degrees = [int(len(nb)) for nb in graph.neighbors]
    hub = _hub(degrees)
    schedule = (step_schedule(N_NODES, hub, SHOCK_FACTOR, task.shock_start, task.shock_end)
                if task.shocked else None)
    initial = economy.total_money()
    conserved = True
    kept, hub_series = [], []
    shortfall = 0
    for t in range(task.months):
        if schedule is not None:
            economy.set_demand_boost(schedule(t))
        unpaid_before = unpaid[0]
        record = economy.step_month()
        conserved = conserved and int(record.total_money) == initial
        if task.experiment == "shock":
            hub_series.append(_hub_month(record, hub, task.pay_kind))
        if t >= task.burn_months:
            kept.append(record)
            shortfall += int(record.bailouts) + unpaid[0] - unpaid_before
    return {
        "measures": _window_measures(kept, shortfall),
        "hub_series": np.array(hub_series, dtype=float),
        "hub": hub, "degrees": degrees, "money_conserved": conserved,
        "seconds": time.perf_counter() - started,
    }


# ----- task lists ----------------------------------------------------------------------------

def _plan(seed: int, quick: bool) -> dict:
    """Per experiment: its parameters, its settings and its tasks (phases has none)."""
    n = _agents(quick)
    years, burn = _years(quick)
    months, burn_months = years * MONTHS_PER_YEAR, burn * MONTHS_PER_YEAR
    seeds = QUICK_SEEDS if quick else SEEDS
    params = {"n_nodes": N_NODES, "graph_kind": "random", "graph_density": DENSITY,
              "n_agents": n, "years": years, "burn_in_years": burn, "seeds": seeds,
              "seed": seed, "quick": quick}
    base = dict(seed=seed, n_agents=n, months=months, burn_months=burn_months)
    plans: dict = {}

    plans["presets"] = {"params": params, "settings": list(PRESETS), "tasks": [
        Task("presets", i, s, system=PRESETS[name][0], policy=PRESETS[name][1], **base)
        for i, name in enumerate(PRESETS) for s in range(seeds)]}

    w = _shock_windows(months)
    shock_tasks = []
    for i, name in enumerate(SHOCK_SYSTEMS):
        pay = "wage" if name == "capitalism" else "member"
        for s in range(seeds):
            for shocked in (False, True):
                shock_tasks.append(Task("shock", i, s, system=name, shocked=shocked,
                                        shock_start=w["shock_start"], shock_end=w["shock_end"],
                                        pay_kind=pay, **base))
    plans["shock"] = {"params": {**params, "factor": SHOCK_FACTOR, "windows": w,
                                 "target": "hub"},
                      "settings": list(SHOCK_SYSTEMS), "tasks": shock_tasks}

    grid = [(rho, rule) for rho in SCALE_EXPONENTS for rule in HIRE_RULES]
    plans["monopoly"] = {"params": {**params, "system": "capitalism"}, "settings": grid,
                         "tasks": [Task("monopoly", i, s, system="capitalism",
                                        overrides=(("scale_exponent", rho), ("hire_rule", rule)),
                                        **base)
                                   for i, (rho, rule) in enumerate(grid) for s in range(seeds)]}

    reference = [t for t in plans["presets"]["tasks"] if t.setting_index == 0]
    plans["soft_budget"] = {
        "params": {**params, "system": "state"}, "settings": list(BAILOUT_PROBS),
        "reference": reference,
        "tasks": [Task("soft_budget", i, s, system="state", overrides=(("bailout_prob", p),),
                       **base) for i, p in enumerate(BAILOUT_PROBS) for s in range(seeds)]
        + reference}
    plans["phases"] = {"params": params, "tasks": []}
    return plans


# ----- aggregation ---------------------------------------------------------------------------

def _path_summary(paths: np.ndarray) -> dict:
    """Per month: mean and sample sd over the seeds (rows) with a finite value."""
    cols = [summary(paths[:, j]) for j in range(paths.shape[1])]
    return {"mean": [c["mean"] for c in cols], "sd": [c["sd"] for c in cols],
            "values": paths.tolist()}


def _summarise(measures: list[dict]) -> dict:
    """Seed summaries of a list of per-seed measure dicts (nested dicts summarised per key)."""
    out = {}
    for k, v in measures[0].items():
        if isinstance(v, dict):
            out[k] = _summarise([m[k] for m in measures])
        else:
            out[k] = summary([m[k] for m in measures])
    return out


def _runs_info(tasks, outs) -> list:
    return [{"seed_index": t.seed_index, "shocked": t.shocked, "hub": outs[t.key]["hub"],
             "degrees": outs[t.key]["degrees"],
             "money_conserved": outs[t.key]["money_conserved"]} for t in tasks]


def _setting_tasks(plan, experiment, i):
    return [t for t in plan["tasks"] if t.experiment == experiment and t.setting_index == i
            and not t.shocked]


def _presets(plan, outs) -> dict:
    result = {}
    for i, name in enumerate(plan["settings"]):
        tasks = _setting_tasks(plan, "presets", i)
        row = _summarise([outs[t.key]["measures"] for t in tasks])
        row["targets"] = TARGETS[name]
        row["targets_source"] = TARGETS_SOURCE
        system, policy = PRESETS[name]
        row["settings"] = {**plan["params"], "system": system, "policy": policy,
                           "runs": _runs_info(tasks, outs)}
        result[name] = row
    return result


SHOCK_PATHS = ("output", "headcount", "pay_per_worker")


def _shock(plan, outs) -> dict:
    params = plan["params"]
    w = params["windows"]
    a, b = w["path_start"], w["path_end"]
    result = {}
    for i, name in enumerate(plan["settings"]):
        controls = _setting_tasks(plan, "shock", i)
        paths = {q: [] for q in SHOCK_PATHS}
        for c in controls:
            ctrl = outs[c.key]["hub_series"][a:b]
            trt = outs[(c.experiment, c.setting_index, c.seed_index, True)]["hub_series"][a:b]
            paths["output"].append(log_ratio(trt[:, 0], ctrl[:, 0]))
            paths["headcount"].append(log_ratio(trt[:, 1], ctrl[:, 1]))
            per_t = np.full(b - a, np.nan)
            per_c = np.full(b - a, np.nan)
            np.divide(trt[:, 2], trt[:, 3], out=per_t, where=trt[:, 3] > 0)
            np.divide(ctrl[:, 2], ctrl[:, 3], out=per_c, where=ctrl[:, 3] > 0)
            paths["pay_per_worker"].append(log_ratio(per_t, per_c))
        paths = {q: np.array(v) for q, v in paths.items()}
        last = slice(w["shock_end"] - w["last"] - a, w["shock_end"] - a)
        head = [_nanmean(p[last]) for p in paths["headcount"]]
        pay = [_nanmean(p[last]) for p in paths["pay_per_worker"]]
        ratio = [h / p if math.isfinite(h) and math.isfinite(p) and p != 0 else math.nan
                 for h, p in zip(head, pay)]
        result[name] = {
            "months": list(range(a, b)),
            "paths": {q: _path_summary(v) for q, v in paths.items()},
            "headcount_response": summary(head),
            "pay_response": summary(pay),
            "headcount_to_pay_response": summary(ratio),
            "pay_measure": "wage income per worker" if name == "capitalism"
            else "member income per member",
            "settings": {**params, "system": name,
                         "runs": _runs_info([t for t in plan["tasks"] if t.setting_index == i],
                                            outs)},
        }
    return result


MONOPOLY_KEYS = ("median_hhi", "share_markets_hhi_above_1800", "share_markets_hhi_above_1000",
                 "largest_firm_share", "firm_size_tail_exponent", "unemployment",
                 "output_per_head")


def _monopoly(plan, outs) -> list:
    rows = []
    for i, (rho, rule) in enumerate(plan["settings"]):
        tasks = _setting_tasks(plan, "monopoly", i)
        s = _summarise([outs[t.key]["measures"] for t in tasks])
        rows.append({"scale_exponent": rho, "hire_rule": rule,
                     **{k: s[k] for k in MONOPOLY_KEYS},
                     "settings": {**plan["params"], "runs": _runs_info(tasks, outs)}})
    return rows


SOFT_KEYS = ("exit_hazard_state", "unemployment", "output_per_head", "bailouts_per_month",
             "bailout_coverage", "mean_firm_size", "goods_per_worker_state")


def _soft_budget(plan, outs) -> list:
    ref = {t.seed_index: outs[t.key]["measures"]["goods_per_worker_capitalist"]
           for t in plan["reference"]}
    rows = []
    for i, p in enumerate(plan["settings"]):
        tasks = _setting_tasks(plan, "soft_budget", i)
        measures = [outs[t.key]["measures"] for t in tasks]
        s = _summarise(measures)
        rel = [ratio(m["goods_per_worker_state"], ref[t.seed_index])
               for m, t in zip(measures, tasks)]
        rows.append({"bailout_prob": p, **{k: s[k] for k in SOFT_KEYS},
                     "state_productivity_relative": summary(rel),
                     "settings": {**plan["params"], "runs": _runs_info(tasks, outs)}})
    return rows


def _indicator_values(measures: list[dict]) -> dict:
    return {
        "oligarchy": summary([m["top1_before_payout"] for m in measures]),
        "stratification": summary([1.0 - m["mobility_6m"] for m in measures]),
        "concentration": summary([m["share_markets_hhi_above_1800"] for m in measures]),
    }


def _boundary(a: dict, b: dict) -> dict:
    """The stage 5 boundary rule between two settings' seed summaries of one indicator."""
    va, vb = np.array(a["values"], dtype=float), np.array(b["values"], dtype=float)
    change = b["mean"] - a["mean"]
    larger_sd = max(a["sd"], b["sd"])
    diffs = vb - va
    finite = (math.isfinite(change) and math.isfinite(larger_sd)
              and bool(np.isfinite(diffs).all()))
    exceeds = finite and abs(change) > larger_sd
    same = finite and change != 0 and bool((np.sign(diffs) == np.sign(change)).all())
    return {"change": change, "larger_sd": larger_sd, "seed_changes": diffs.tolist(),
            "direction": "up" if change > 0 else "down" if change < 0 else "none",
            "exceeds_larger_sd": exceeds, "every_seed_same_direction": same,
            "pass": exceeds and same}


def _family_boundaries(labels, indicators) -> list:
    out = []
    for (la, ia), (lb, ib) in zip(zip(labels, indicators), zip(labels[1:], indicators[1:])):
        for name in INDICATORS:
            out.append({"from": la, "to": lb, "indicator": name,
                        **_boundary(ia[name], ib[name])})
    return out


def _phases(plans, outs) -> dict:
    def measures(experiment, i):
        return [outs[t.key]["measures"] for t in _setting_tasks(plans[experiment], experiment, i)]

    ind = {
        "presets": {name: _indicator_values(measures("presets", i))
                    for i, name in enumerate(plans["presets"]["settings"])},
        "shock_controls": {name: _indicator_values(measures("shock", i))
                           for i, name in enumerate(plans["shock"]["settings"])},
        "monopoly": [{"scale_exponent": rho, "hire_rule": rule,
                      **_indicator_values(measures("monopoly", i))}
                     for i, (rho, rule) in enumerate(plans["monopoly"]["settings"])],
        "soft_budget": [{"bailout_prob": p, **_indicator_values(measures("soft_budget", i))}
                        for i, p in enumerate(plans["soft_budget"]["settings"])],
    }
    boundaries = {}
    for rule in HIRE_RULES:
        rows = [r for r in ind["monopoly"] if r["hire_rule"] == rule]
        boundaries[f"monopoly_{rule}"] = _family_boundaries(
            [r["scale_exponent"] for r in rows], rows)
    boundaries["soft_budget"] = _family_boundaries(
        [r["bailout_prob"] for r in ind["soft_budget"]], ind["soft_budget"])
    return {"indicators": ind, "boundaries": boundaries,
            "definitions": {k: MEASURE_NOTES[k] for k in ("phases", "boundary_rule")},
            "notes": {"generators": GENERATORS_NOTE, "measures": MEASURE_NOTES,
                      "params": plans["phases"]["params"]}}


AGGREGATORS = {"presets": _presets, "shock": _shock, "monopoly": _monopoly,
               "soft_budget": _soft_budget}


# ----- driver --------------------------------------------------------------------------------

def run_systems(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0,
                workers: int | None = None, only: tuple[str, ...] | None = None) -> dict:
    """Run the experiments in `only` (default all five); write `systems.json` and PNGs.

    `phases` needs the runs of every other experiment and `soft_budget` the capitalism preset
    runs; those are run when needed, but only the experiments in `only` are reported.
    `workers` processes run in parallel (default: the number of CPUs); results do not depend on
    it. Wall-clock timings go to `systems_timing.json`, not into the result.
    """
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    only = EXPERIMENTS if only is None else tuple(only)
    unknown = set(only) - set(EXPERIMENTS)
    if unknown:
        raise ValueError(f"only must name experiments from {EXPERIMENTS}, got {sorted(unknown)}")
    only = tuple(e for e in EXPERIMENTS if e in only)
    plans = _plan(seed, quick)
    needed = EXPERIMENTS if "phases" in only else only
    tasks, seen = [], set()
    for e in needed:
        for t in plans[e]["tasks"]:
            if t.key not in seen:
                seen.add(t.key)
                tasks.append(t)
    workers = workers or os.cpu_count() or 1
    started = time.perf_counter()
    results: list = [None] * len(tasks)
    if workers == 1:
        for i, t in enumerate(tasks):
            results[i] = _run_one(t)
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i, out in enumerate(pool.map(_run_one, tasks)):
                results[i] = out
                t = tasks[i]
                log(f"  [{i + 1}/{len(tasks)}] {t.experiment} setting {t.setting_index} "
                    f"seed {t.seed_index}{' shocked' if t.shocked else ''}: "
                    f"{out['seconds']:.1f} s ({time.perf_counter() - started:.0f} s elapsed)")
    wall = time.perf_counter() - started
    outs = {t.key: out for t, out in zip(tasks, results)}
    result = {}
    for e in only:
        result[e] = _phases(plans, outs) if e == "phases" else AGGREGATORS[e](plans[e], outs)
    warnings: list = []
    result = json.loads(json.dumps(clean(result, warnings)))
    if warnings:
        log(f"note: {len(warnings)} undefined values recorded as null, e.g. {warnings[:3]}")
    (out_dir / "systems.json").write_text(json.dumps(result, indent=1))
    timing = {"wall_seconds": wall, "workers": workers, "n_runs": len(tasks),
              "runs": [{"experiment": t.experiment, "setting_index": t.setting_index,
                        "seed_index": t.seed_index, "shocked": t.shocked,
                        "n_agents": t.n_agents, "months": t.months,
                        "seconds": out["seconds"]} for t, out in zip(tasks, results)]}
    (out_dir / "systems_timing.json").write_text(json.dumps(timing, indent=1))
    log(f"wall time of the {len(tasks)} runs {wall:.1f} s with {workers} workers")
    _plot(out_dir, result)
    return result


# ----- figures -------------------------------------------------------------------------------

def _num(v):
    return np.nan if v is None else v


def _ms(stat):
    return _num(stat["mean"]), (0.0 if stat["sd"] is None else stat["sd"])


def _plot(out_dir, result):
    if "presets" in result:
        _plot_presets(out_dir, result["presets"])
    if "shock" in result:
        _plot_shock(out_dir, result["shock"])
    if "monopoly" in result:
        _plot_monopoly(out_dir, result["monopoly"])
    if "soft_budget" in result:
        _plot_soft_budget(out_dir, result["soft_budget"])
    if "phases" in result:
        _plot_phases(out_dir, result["phases"])


def _plot_presets(out_dir, presets):
    panels = (("unemployment", "unemployment"), ("gini_before_payout", "Gini before payout"),
              ("labour_income_share", "labour income share"),
              ("firm_exit_hazard", "firm exit hazard per month"),
              ("median_hhi", "median local HHI"))
    names = list(presets)
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, len(panels), figsize=(18, 4))
    for ax, (key, title) in zip(axes, panels):
        for xi, name in zip(x, names):
            vals = [_num(v) for v in presets[name][key]["values"]]
            ax.scatter([xi] * len(vals), vals, color="C0", s=12, alpha=0.5)
            m, s = _ms(presets[name][key])
            ax.errorbar(xi + 0.15, m, yerr=s, color="C1", fmt="o", capsize=3)
            # The scorecard band for this quantity (wage share stands in for labour income
            # share under capitalism, where the two agree).
            for tgt in presets[name]["targets"]:
                measure = tgt.get("measure")
                if measure == key or (key == "labour_income_share" and measure == "wage_share"):
                    lo, hi = tgt["range"]
                    if hi > lo:
                        ax.add_patch(plt.Rectangle((xi - 0.3, lo), 0.6, hi - lo, color="C2",
                                                   alpha=0.3, lw=0))
                    else:
                        ax.plot([xi - 0.3, xi + 0.3], [lo, lo], color="C2", lw=2)
        if key == "median_hhi":
            ax.axhline(HHI_THRESHOLD, color="C3", lw=0.8, ls="--", label="1,800")
            ax.legend(fontsize=7)
        ax.set_xticks(x, [n.replace("_", "\n") for n in names], fontsize=7)
        ax.set_title(title, fontsize=9)
    fig.suptitle("Presets: points are seeds, orange mean ± sd, green the scorecard target",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "systems_presets.png", dpi=120)
    plt.close(fig)


def _plot_shock(out_dir, shock):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharex=True)
    for c, name in enumerate(shock):
        months = np.array(shock[name]["months"])
        w = shock[name]["settings"]["windows"]
        for ax, q in zip(axes, SHOCK_PATHS):
            p = shock[name]["paths"][q]
            mean = np.array([_num(v) for v in p["mean"]], dtype=float)
            sd = np.array([_num(v) for v in p["sd"]], dtype=float)
            if c == 0:
                ax.axvspan(w["shock_start"], w["shock_end"], color="0.85")
                ax.axhline(0, color="k", lw=0.5)
            ax.fill_between(months, mean - sd, mean + sd, color=f"C{c}", alpha=0.2, lw=0)
            ax.plot(months, mean, color=f"C{c}", lw=1.3, label=f"{name}: {shock[name]['pay_measure']}"
                    if q == "pay_per_worker" else name)
            ax.set_title(f"hub firms: log {q.replace('_', ' ')}, treated / control", fontsize=9)
            ax.set_xlabel("month")
    axes[0].legend(fontsize=7)
    axes[2].legend(fontsize=7)
    fig.suptitle("Demand doubled at the hub in the shaded months: mean ± sd over seeds",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "systems_shock_paths.png", dpi=120)
    plt.close(fig)


def _plot_monopoly(out_dir, rows):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, (key, title) in zip(axes, (("median_hhi", "median local HHI"),
                                       ("largest_firm_share",
                                        "largest firm's share of employment"))):
        for c, rule in enumerate(HIRE_RULES):
            sel = [r for r in rows if r["hire_rule"] == rule]
            m, s = zip(*(_ms(r[key]) for r in sel))
            ax.errorbar([r["scale_exponent"] for r in sel], m, yerr=s, marker="o", capsize=3,
                        color=f"C{c}", label=f"hire rule {rule}")
        if key == "median_hhi":
            ax.axhline(HHI_THRESHOLD, color="C3", lw=0.8, ls="--")
        ax.set_xlabel("scale exponent")
        ax.set_title(title, fontsize=9)
    axes[0].legend(fontsize=8)
    fig.suptitle("Monopoly under increasing returns (capitalism), mean ± sd over seeds",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "systems_monopoly.png", dpi=120)
    plt.close(fig)


def _plot_soft_budget(out_dir, rows):
    panels = (("exit_hazard_state", "state firm exit hazard per month"),
              ("unemployment", "unemployment"),
              ("state_productivity_relative", "state goods per worker / capitalist"))
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    p = [r["bailout_prob"] for r in rows]
    for ax, (key, title) in zip(axes, panels):
        for r in rows:
            vals = [_num(v) for v in r[key]["values"]]
            ax.scatter([r["bailout_prob"]] * len(vals), vals, color="C0", s=10, alpha=0.4)
        m, s = zip(*(_ms(r[key]) for r in rows))
        ax.errorbar(p, m, yerr=s, color="C1", marker="o", capsize=3)
        if key == "state_productivity_relative":
            ax.axhspan(0.60, 0.75, color="C2", alpha=0.2, label="target 0.60–0.75")
            ax.legend(fontsize=7)
        ax.set_xlabel("bailout probability")
        ax.set_title(title, fontsize=9)
    fig.suptitle("Soft budget constraint (state preset): points are seeds, line mean ± sd",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "systems_soft_budget.png", dpi=120)
    plt.close(fig)


def _plot_phases(out_dir, phases):
    ind = phases["indicators"]
    labels, rows = [], []
    for name, r in ind["presets"].items():
        labels.append(f"preset {name}")
        rows.append(r)
    for name, r in ind["shock_controls"].items():
        labels.append(f"shock control {name}")
        rows.append(r)
    for r in ind["monopoly"]:
        labels.append(f"rho {r['scale_exponent']:g} {r['hire_rule']}")
        rows.append(r)
    for r in ind["soft_budget"]:
        labels.append(f"bailout {r['bailout_prob']:g}")
        rows.append(r)
    y = np.arange(len(rows))
    fig, axes = plt.subplots(1, 3, figsize=(14, 0.28 * len(rows) + 1.5), sharey=True)
    titles = {"oligarchy": "oligarchy: top-1% share before payout",
              "stratification": "stratification: 1 − mobility at 6 months",
              "concentration": "concentration: share of markets HHI > 1,800"}
    for ax, name in zip(axes, INDICATORS):
        m, s = zip(*(_ms(r[name]) for r in rows))
        ax.errorbar(m, y, xerr=s, fmt="o", color="C0", capsize=2, ms=4)
        ax.set_title(titles[name], fontsize=9)
        ax.grid(axis="x", lw=0.3)
    axes[0].set_yticks(y, labels, fontsize=7)
    axes[0].invert_yaxis()
    fig.suptitle("Phase indicators for every setting, mean ± sd over seeds", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "systems_phases.png", dpi=120)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    start = time.perf_counter()
    run_systems(args.out, quick=args.quick, seed=args.seed, workers=args.workers)
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

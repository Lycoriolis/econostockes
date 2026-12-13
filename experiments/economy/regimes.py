"""Flow-regime experiments: how local markets respond to the demand that reaches them.

Six experiments (see docs/superpowers/specs/2026-11-17-flow-regimes-design.md, sections 5-6):
natural variation across 20 markets, a two-year doubling of demand at the hub and at the leaf,
a sweep of held demand at the hub and at the leaf, market size, the shock under hiring reach x
mobility, and graph structure and price sensitivity.

Usage: uv run python -m experiments.economy.regimes [--quick] [--out results] [--seed 0] [--workers N]
"""

import argparse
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
from econostockes.graph import build_graph  # noqa: E402
from econostockes.metrics import gini  # noqa: E402
from econostockes.record import UNEMPLOYED  # noqa: E402
from econostockes.response import (  # noqa: E402
    coefficient_of_variation,
    cross_market_elasticity,
    elasticity,
    half_time,
    load,
    log_ratio,
    market_series,
    short_run_response,
)
from econostockes.shocks import step_schedule  # noqa: E402
from experiments.common import clean, log, nanmean, ratio, summary  # noqa: E402

EXPERIMENTS = ("natural", "shock", "load_sweep", "thin_markets", "capacity_drivers",
               "structure")

MONTHS_PER_YEAR = 12
BURN_IN_YEARS = 5
QUICK_AGENT_DIVISOR, QUICK_YEAR_DIVISOR, QUICK_MIN_YEARS, QUICK_BURN_IN_YEARS = 10, 5, 3, 1
QUICK_SEEDS = 2
MIN_AGENTS_PER_MARKET_QUICK = 20

DEFAULT_NODES, DEFAULT_DENSITY, DEFAULT_AGENTS = 10, 0.3, 2000

NATURAL = {"n_nodes": 20, "n_agents": 4000, "density": 0.2, "seeds": 5, "years": 25}
SHOCK = {"seeds": 8, "years": 15, "factor": 2.0}
# Shock windows in months of the full 15-year run; scaled to fit in quick mode.
SHOCK_WINDOWS = {"path_start": 72, "shock_start": 84, "shock_end": 108, "first": 3, "last": 12,
                 "release_start": 120, "release_end": 132}
LOAD_SWEEP = {"factors": (0.125, 0.25, 0.5, 1, 2, 4, 8), "seeds": 5, "years": 20}
THIN = {"sizes": (500, 1000, 2000, 4000, 8000), "seeds": 5, "years": 20}
CAPACITY = {"reach": (0.0, 0.5, 1.0), "mobility": (0.0, 0.05, 0.5), "seeds": 5}
STRUCTURE = {"kinds": ("ring", "random", "complete", "star"),
             "price_sensitivity": (0.25, 0.5, 1.0, 1.5), "seeds": 5, "years": 20}

TARGETS = ("hub", "leaf")
PATH_QUANTITIES = ("spending", "price", "output", "firms", "residents")
NEIGHBOUR_QUANTITIES = ("spending", "price", "output")

GENERATORS_NOTE = (
    "graph from default_rng([seed, 0, seed_index]), shared by every setting of an experiment; "
    "economy from default_rng([seed, experiment_index + 1, setting_index, seed_index]) "
    "(experiment_index is the position in EXPERIMENTS; +1 because numpy's SeedSequence treats "
    "trailing zeros as absent, so [seed, 0, 0, 0] would equal the graph key [seed, 0, 0]). A "
    "treated run and its control use the same economy key in two separately built generators.")

MEASURE_NOTES = {
    "window": "every run discards its first burn_in_years; measures over the kept months unless "
              "a month range is given",
    "load": "response.load: mean spending per resident over economy-wide spending per resident",
    "mean_price": "mean of the market's monthly price over the months that had one",
    "price_cv": "response.coefficient_of_variation of the market's monthly price (population sd "
                "over mean, months without a price ignored)",
    "output_cv": "the same for the market's monthly goods sold",
    "output_per_resident": "summed goods sold / summed residents over the kept months",
    "unemployed_share": "summed unemployed / summed residents over the kept months "
                        "(residents-weighted)",
    "spare_labour": "unemployed share over the target market and its neighbours together, "
                    "summed over the kept months (residents-weighted)",
    "share_months_without_price": "share of kept months in which the market had no price",
    "aggregate_price_cv": "coefficient of variation over months of the economy-wide "
                          "spending-weighted price (total spending / total goods sold)",
    "total_output_cv": "coefficient of variation over months of total goods sold",
    "share_months_with_priceless_market": "share of kept months in which some market had no price",
    "degree_cv": "population sd over mean of the number of neighbours across markets",
    "economy_unemployed_share": "unemployed agents / agents, mean over kept months",
    "economy_output_per_head": "total goods sold / agents, mean over kept months",
    "economy_gini_last_month": "metrics.gini of agent money in the last month",
    "shock_paths": "per month, the mean (and sd) over seeds of log(treated / control) of the "
                   "target's quantity (unemployed_share: treated minus control); neighbour paths "
                   "use the mean over the target's neighbours (price: over those with a price)",
    "push": "mean of the target's spending log ratio during the shock",
    "price_first_3_months": "mean price log ratio over the first 3 months of the shock",
    "price_last_12_months": "mean price log ratio over the last 12 months of the shock",
    "output_last_12_months": "mean output log ratio over the last 12 months of the shock",
    "residents_last_12_months": "mean residents log ratio over the last 12 months of the shock",
    "adaptive_elasticity": "response.elasticity(output_last_12_months, push), per seed",
    "output_half_time": "response.half_time of the seed-mean output path from the shock start, "
                        "target the mean of that path over the last 12 months of the shock; "
                        "months; one number, as it is computed on the seed-mean path",
    "price_after_release_12_months": "mean price log ratio over months 120 to 131",
    "correlations": "Pearson correlation across markets, computed per seed over the markets "
                    "where both values are finite",
    "volatility_size_slope": "per seed, least-squares slope across the five sizes of "
                             "log(mean over markets of price_cv) on log(mean output per market)",
    "sd": "sample standard deviation (ddof 1) over the finite seed values",
}


# ----- sizes ---------------------------------------------------------------------------------

def _agents(n_agents: int, n_nodes: int, quick: bool) -> int:
    if not quick:
        return n_agents
    return max(n_agents // QUICK_AGENT_DIVISOR, MIN_AGENTS_PER_MARKET_QUICK * n_nodes)


def _years(years: int, quick: bool) -> tuple[int, int]:
    """(years run, years discarded)."""
    if not quick:
        return years, BURN_IN_YEARS
    return max(years // QUICK_YEAR_DIVISOR, QUICK_MIN_YEARS), QUICK_BURN_IN_YEARS


def _seeds(n: int, quick: bool) -> int:
    return QUICK_SEEDS if quick else n


def _shock_windows(n_months: int) -> dict:
    """SHOCK_WINDOWS scaled from the 180-month run to `n_months` (identity at 180)."""
    full = SHOCK["years"] * MONTHS_PER_YEAR
    if n_months == full:
        return dict(SHOCK_WINDOWS)
    scale = n_months / full
    w = {k: max(1, round(v * scale)) for k, v in SHOCK_WINDOWS.items()}
    w["release_end"] = min(w["release_end"], n_months)
    return w


# ----- one run -------------------------------------------------------------------------------

@dataclass(frozen=True)
class Task:
    experiment: str
    setting_index: int
    seed_index: int
    seed: int
    n_nodes: int
    kind: str
    density: float
    n_agents: int
    months: int
    reach: float = 0.5
    mobility: float = 0.05
    price_sensitivity: float = 0.5
    target: str | None = None  # "hub", "leaf" or None (no boost)
    factor: float = 1.0
    start: int = 0
    end: int | None = None

    @property
    def key(self) -> tuple:
        return (self.experiment, self.setting_index, self.seed_index, self.target)


@dataclass(frozen=True)
class _Month:
    """The fields of a MonthRecord that `response` reads."""

    price: np.ndarray
    goods_sold: np.ndarray
    class_counts: np.ndarray


def _hub_leaf(degrees) -> tuple[int, int]:
    """Most and fewest neighbours, lowest index on a tie."""
    d = np.asarray(degrees)
    return int(np.argmax(d)), int(np.argmin(d))


def _run_one(task: Task) -> dict:
    started = time.perf_counter()
    graph = build_graph(task.n_nodes, task.kind,
                        np.random.default_rng([task.seed, 0, task.seed_index]),
                        density=task.density)
    rng = np.random.default_rng([task.seed, EXPERIMENTS.index(task.experiment) + 1,
                                 task.setting_index, task.seed_index])
    config = EconomyConfig(n_agents=task.n_agents, reach=task.reach, mobility=task.mobility,
                           price_sensitivity=task.price_sensitivity)
    economy = Economy(config, graph, rng)
    degrees = [int(len(nb)) for nb in graph.neighbors]
    hub, leaf = _hub_leaf(degrees)
    schedule = None
    if task.target is not None:
        node = hub if task.target == "hub" else leaf
        schedule = step_schedule(task.n_nodes, node, task.factor, task.start, task.end)
    initial = economy.total_money()
    price, goods, counts = [], [], []
    conserved = True
    record = None
    for t in range(task.months):
        if schedule is not None:
            economy.set_demand_boost(schedule(t))
        record = economy.step_month()
        price.append(record.price)
        goods.append(record.goods_sold)
        counts.append(record.class_counts)
        conserved = conserved and int(record.total_money) == initial
    return {
        "price": np.array(price, dtype=float),
        "goods_sold": np.array(goods, dtype=np.int64),
        "class_counts": np.array(counts, dtype=np.int64),
        "final_gini": gini(record.agent_money) if record.agent_money.sum() > 0 else math.nan,
        "degrees": degrees,
        "neighbours": [nb.tolist() for nb in graph.neighbors],
        "hub": hub, "leaf": leaf,
        "money_conserved": conserved,
        "seconds": time.perf_counter() - started,
    }


def _months(out: dict, start: int, stop: int | None = None) -> list[_Month]:
    stop = len(out["price"]) if stop is None else stop
    return [_Month(out["price"][t], out["goods_sold"][t], out["class_counts"][t])
            for t in range(start, stop)]


def _run_info(task: Task, out: dict) -> dict:
    return {"seed_index": task.seed_index, "setting_index": task.setting_index,
            "target": task.target, "hub": out["hub"], "leaf": out["leaf"],
            "degrees": out["degrees"], "money_conserved": out["money_conserved"]}


# ----- numerics ------------------------------------------------------------------------------

def _corr(x, y) -> float:
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if x.size < 3:
        return math.nan
    dx, dy = x - x.mean(), y - y.mean()
    den = math.sqrt(float(dx @ dx) * float(dy @ dy))
    return float(dx @ dy) / den if den > 0 else math.nan


def _slope(x, y) -> float:
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if x.size < 2:
        return math.nan
    dx = x - x.mean()
    sxx = float(dx @ dx)
    return float(dx @ (y - y.mean())) / sxx if sxx > 0 else math.nan


def _log_pos(v: float) -> float:
    return math.log(v) if math.isfinite(v) and v > 0 else math.nan


def _path_summary(paths: np.ndarray) -> dict:
    """Per month: mean and sample sd over the seeds (rows) with a finite value."""
    ok = np.isfinite(paths)
    n = ok.sum(axis=0)
    mean = nanmean(paths, axis=0)
    dev = np.where(ok, paths - mean, 0.0)
    sd = np.full(paths.shape[1], np.nan)
    np.divide((dev ** 2).sum(axis=0), n - 1, out=sd, where=n >= 2)
    return {"mean": mean.tolist(), "sd": np.sqrt(sd).tolist(), "values": paths.tolist()}


def _aggregate_price(s: dict) -> np.ndarray:
    """Economy-wide spending-weighted price per month, shape (T, 1)."""
    spend, out = s["spending"].sum(axis=1), s["output"].sum(axis=1)
    p = np.full(spend.shape, np.nan)
    np.divide(spend, out, out=p, where=out > 0)
    return p[:, None]


def _market_measures(months: list[_Month]) -> dict:
    """Per-market arrays over the window, shape (K,)."""
    s = market_series(months)
    counts = np.array([m.class_counts for m in months], dtype=float)
    unemployed = counts[:, :, UNEMPLOYED].sum(axis=0)
    residents = s["residents"].sum(axis=0)
    unemp = np.full(residents.shape, np.nan)
    np.divide(unemployed, residents, out=unemp, where=residents > 0)
    opr = np.full(residents.shape, np.nan)
    np.divide(s["output"].sum(axis=0), residents, out=opr, where=residents > 0)
    return {
        "series": s,
        "load": load(months),
        "mean_price": nanmean(s["price"], axis=0),
        "price_cv": coefficient_of_variation(s["price"]),
        "output_cv": coefficient_of_variation(s["output"]),
        "mean_output": s["output"].mean(axis=0),
        "output_per_resident": opr,
        "unemployed_share": unemp,
        "unemployed": unemployed,
        "residents_sum": residents,
        "mean_residents": s["residents"].mean(axis=0),
        "mean_firms": s["firms"].mean(axis=0),
        "share_months_without_price": np.isnan(s["price"]).mean(axis=0),
    }


def _economy_measures(months: list[_Month], n_agents: int, degrees) -> dict:
    s = market_series(months)
    counts = np.array([m.class_counts for m in months], dtype=float)
    deg = np.asarray(degrees, dtype=float)
    return {
        "price_cv_mean_over_markets": nanmean(coefficient_of_variation(s["price"])),
        "output_cv_mean_over_markets": nanmean(coefficient_of_variation(s["output"])),
        "aggregate_price_cv": float(coefficient_of_variation(_aggregate_price(s))[0]),
        "total_output_cv": float(coefficient_of_variation(s["output"].sum(axis=1)[:, None])[0]),
        "mean_output_per_market": float(s["output"].mean()),
        "unemployed_share": float(counts[:, :, UNEMPLOYED].sum(axis=1).mean() / n_agents),
        "output_per_head": float(s["output"].sum(axis=1).mean() / n_agents),
        "share_months_with_priceless_market": float(np.isnan(s["price"]).any(axis=1).mean()),
        "degree_cv": float(deg.std() / deg.mean()) if deg.mean() > 0 else math.nan,
    }


# ----- task lists ----------------------------------------------------------------------------

def _plan(seed: int, quick: bool, only) -> dict:
    """Per experiment: its parameters and its tasks."""
    plans: dict = {}
    k0 = DEFAULT_NODES

    if "natural" in only:
        years, burn = _years(NATURAL["years"], quick)
        n = _agents(NATURAL["n_agents"], NATURAL["n_nodes"], quick)
        seeds = _seeds(NATURAL["seeds"], quick)
        plans["natural"] = {
            "params": {"n_nodes": NATURAL["n_nodes"], "n_agents": n, "graph_kind": "random",
                       "graph_density": NATURAL["density"], "years": years,
                       "burn_in_years": burn, "seeds": seeds},
            "tasks": [Task("natural", 0, s, seed, NATURAL["n_nodes"], "random",
                           NATURAL["density"], n, years * MONTHS_PER_YEAR)
                      for s in range(seeds)]}

    def shock_tasks(experiment, setting_index, s, n, months, targets, **cfg):
        w = _shock_windows(months)
        base = dict(seed=seed, n_nodes=k0, kind="random", density=DEFAULT_DENSITY,
                    n_agents=n, months=months, **cfg)
        tasks = [Task(experiment, setting_index, s, **base)]
        tasks += [Task(experiment, setting_index, s, **base, target=t, factor=SHOCK["factor"],
                       start=w["shock_start"], end=w["shock_end"]) for t in targets]
        return tasks

    if "shock" in only:
        years, burn = _years(SHOCK["years"], quick)
        n = _agents(DEFAULT_AGENTS, k0, quick)
        seeds = _seeds(SHOCK["seeds"], quick)
        months = years * MONTHS_PER_YEAR
        plans["shock"] = {
            "params": {"n_nodes": k0, "n_agents": n, "graph_kind": "random",
                       "graph_density": DEFAULT_DENSITY, "years": years, "burn_in_years": burn,
                       "seeds": seeds, "factor": SHOCK["factor"],
                       "windows": _shock_windows(months)},
            "tasks": [t for s in range(seeds)
                      for t in shock_tasks("shock", 0, s, n, months, TARGETS)]}

    if "load_sweep" in only:
        years, burn = _years(LOAD_SWEEP["years"], quick)
        n = _agents(DEFAULT_AGENTS, k0, quick)
        seeds = _seeds(LOAD_SWEEP["seeds"], quick)
        tasks = []
        for i, f in enumerate(LOAD_SWEEP["factors"]):
            # Factor 1 is no boost: one run per seed serves both targets.
            for target in (TARGETS if f != 1 else (None,)):
                tasks += [Task("load_sweep", i, s, seed, k0, "random", DEFAULT_DENSITY, n,
                               years * MONTHS_PER_YEAR, target=target, factor=float(f))
                          for s in range(seeds)]
        plans["load_sweep"] = {
            "params": {"n_nodes": k0, "n_agents": n, "graph_kind": "random",
                       "graph_density": DEFAULT_DENSITY, "years": years, "burn_in_years": burn,
                       "seeds": seeds, "factors": list(LOAD_SWEEP["factors"]),
                       "boost_from_month": 0},
            "tasks": tasks}

    if "thin_markets" in only:
        years, burn = _years(THIN["years"], quick)
        seeds = _seeds(THIN["seeds"], quick)
        sizes = [(nominal, _agents(nominal, k0, quick)) for nominal in THIN["sizes"]]
        plans["thin_markets"] = {
            "params": {"n_nodes": k0, "graph_kind": "random", "graph_density": DEFAULT_DENSITY,
                       "years": years, "burn_in_years": burn, "seeds": seeds,
                       "n_agents_run": [n for _, n in sizes]},
            "sizes": sizes,
            "tasks": [Task("thin_markets", i, s, seed, k0, "random", DEFAULT_DENSITY, n,
                           years * MONTHS_PER_YEAR)
                      for i, (_, n) in enumerate(sizes) for s in range(seeds)]}

    if "capacity_drivers" in only:
        years, burn = _years(SHOCK["years"], quick)
        n = _agents(DEFAULT_AGENTS, k0, quick)
        seeds = _seeds(CAPACITY["seeds"], quick)
        months = years * MONTHS_PER_YEAR
        grid = [(r, m) for r in CAPACITY["reach"] for m in CAPACITY["mobility"]]
        plans["capacity_drivers"] = {
            "params": {"n_nodes": k0, "n_agents": n, "graph_kind": "random",
                       "graph_density": DEFAULT_DENSITY, "years": years, "burn_in_years": burn,
                       "seeds": seeds, "factor": SHOCK["factor"], "target": "hub",
                       "windows": _shock_windows(months)},
            "grid": grid,
            "tasks": [t for g, (r, m) in enumerate(grid) for s in range(seeds)
                      for t in shock_tasks("capacity_drivers", g, s, n, months, ("hub",),
                                           reach=r, mobility=m)]}

    if "structure" in only:
        years, burn = _years(STRUCTURE["years"], quick)
        n = _agents(DEFAULT_AGENTS, k0, quick)
        seeds = _seeds(STRUCTURE["seeds"], quick)
        settings = [("kind", kind, kind, 0.5) for kind in STRUCTURE["kinds"]]
        settings += [("price_sensitivity", ps, "random", ps)
                     for ps in STRUCTURE["price_sensitivity"]]
        plans["structure"] = {
            "params": {"n_nodes": k0, "n_agents": n, "graph_density": DEFAULT_DENSITY,
                       "years": years, "burn_in_years": burn, "seeds": seeds},
            "settings": settings,
            "tasks": [Task("structure", i, s, seed, k0, kind, DEFAULT_DENSITY, n,
                           years * MONTHS_PER_YEAR, price_sensitivity=ps)
                      for i, (_, _, kind, ps) in enumerate(settings) for s in range(seeds)]}
    return plans


# ----- aggregation ---------------------------------------------------------------------------

def _natural(plan, outs) -> dict:
    params = plan["params"]
    burn = params["burn_in_years"] * MONTHS_PER_YEAR
    per_seed: dict[str, list] = {}

    def add(name, v):
        per_seed.setdefault(name, []).append(v)

    runs = []
    for task in plan["tasks"]:
        out = outs[task.key]
        post = _months(out, burn)
        mm = _market_measures(post)
        for k, v in short_run_response(post).items():
            add(f"srr_{k}", v)
        add("cross", cross_market_elasticity(post))
        inv_sqrt = np.full(mm["mean_output"].shape, np.nan)
        pos = mm["mean_output"] > 0
        inv_sqrt[pos] = 1.0 / np.sqrt(mm["mean_output"][pos])
        add("load_mean_price", _corr(mm["load"], mm["mean_price"]))
        add("load_price_cv", _corr(mm["load"], mm["price_cv"]))
        add("load_unemployed_share", _corr(mm["load"], mm["unemployed_share"]))
        add("price_cv_inv_sqrt_output", _corr(mm["price_cv"], inv_sqrt))
        for q in ("load", "mean_price", "price_cv"):
            vals = mm[q][np.isfinite(mm[q])]
            add(f"min_{q}", float(vals.min()) if vals.size else math.nan)
            add(f"max_{q}", float(vals.max()) if vals.size else math.nan)
        runs.append(_run_info(task, out))
    return {
        "short_run_response": {k: summary(per_seed[f"srr_{k}"])
                               for k in ("price_on_spending", "output_on_spending",
                                         "output_on_spending_next_month")},
        "cross_market_elasticity": summary(per_seed["cross"]),
        "correlations": {
            "load_vs_mean_price": summary(per_seed["load_mean_price"]),
            "load_vs_price_cv": summary(per_seed["load_price_cv"]),
            "load_vs_unemployed_share": summary(per_seed["load_unemployed_share"]),
            "price_cv_vs_inverse_sqrt_mean_output": summary(per_seed["price_cv_inv_sqrt_output"]),
        },
        "ranges": {q: {"min": summary(per_seed[f"min_{q}"]), "max": summary(per_seed[f"max_{q}"])}
                   for q in ("load", "mean_price", "price_cv")},
        "settings": {**params, "runs": runs},
    }


def _shock_response(pairs, role: str, w: dict, n_months: int) -> dict:
    """`pairs`: (control output, treated output) per seed; `role` "hub" or "leaf"."""
    path = slice(w["path_start"], n_months)
    paths = {q: [] for q in (*PATH_QUANTITIES, "unemployed_share")}
    npaths = {q: [] for q in NEIGHBOUR_QUANTITIES}
    for control, treated in pairs:
        node = treated[role]
        nbrs = treated["neighbours"][node]
        sc = market_series(_months(control, 0))
        st = market_series(_months(treated, 0))
        for q in PATH_QUANTITIES:
            paths[q].append(log_ratio(st[q][path, node], sc[q][path, node]))
        paths["unemployed_share"].append(st["unemployed_share"][path, node]
                                         - sc["unemployed_share"][path, node])
        for q in NEIGHBOUR_QUANTITIES:
            if nbrs:
                npaths[q].append(log_ratio(nanmean(st[q][path][:, nbrs], axis=1),
                                           nanmean(sc[q][path][:, nbrs], axis=1)))
            else:  # an isolated market has no neighbours to average
                npaths[q].append(np.full(n_months - w["path_start"], np.nan))
    paths = {q: np.array(v) for q, v in paths.items()}
    npaths = {q: np.array(v) for q, v in npaths.items()}

    def window(q, a, b):  # per-seed mean of a path over months a <= t < b
        return nanmean(paths[q][:, a - w["path_start"]:b - w["path_start"]], axis=1)

    s0, s1 = w["shock_start"], w["shock_end"]
    push = window("spending", s0, s1)
    out_last = window("output", s1 - w["last"], s1)
    mean_output = np.asarray(nanmean(paths["output"], axis=0))
    shock_path = mean_output[s0 - w["path_start"]:s1 - w["path_start"]]
    target = nanmean(shock_path[-w["last"]:])
    return {
        "months": list(range(w["path_start"], n_months)),
        "paths": {q: _path_summary(v) for q, v in paths.items()},
        "neighbour_paths": {q: _path_summary(v) for q, v in npaths.items()},
        "push": summary(push),
        "price_first_3_months": summary(window("price", s0, s0 + w["first"])),
        "price_last_12_months": summary(window("price", s1 - w["last"], s1)),
        "output_last_12_months": summary(out_last),
        "residents_last_12_months": summary(window("residents", s1 - w["last"], s1)),
        "adaptive_elasticity": summary([elasticity(o, p) for o, p in zip(out_last, push)]),
        "output_half_time": half_time(shock_path, target),
        "price_after_release_12_months":
            summary(window("price", w["release_start"], w["release_end"])),
        "target_nodes": [t[role] for _, t in pairs],
    }


def _shock(plan, outs) -> dict:
    params = plan["params"]
    months = params["years"] * MONTHS_PER_YEAR
    controls = [t for t in plan["tasks"] if t.target is None]
    result = {}
    for role in TARGETS:
        pairs = [(outs[c.key], outs[(c.experiment, c.setting_index, c.seed_index, role)])
                 for c in controls]
        r = _shock_response(pairs, role, params["windows"], months)
        del r["residents_last_12_months"]
        result[role] = r
    result["settings"] = {**params, "runs": [_run_info(t, outs[t.key]) for t in plan["tasks"]]}
    return result


SWEEP_TARGET = ("load", "mean_price", "price_cv", "output_per_resident", "output_cv",
                "unemployed_share", "mean_residents", "mean_firms", "share_months_without_price")


def _load_sweep(plan, outs) -> dict:
    params = plan["params"]
    burn = params["burn_in_years"] * MONTHS_PER_YEAR
    seeds = params["seeds"]
    result = {}
    for role in TARGETS:
        rows = []
        for i, f in enumerate(LOAD_SWEEP["factors"]):
            vals: dict[str, list] = {}
            nodes = []
            for s in range(seeds):
                out = outs[("load_sweep", i, s, role if f != 1 else None)]
                node = out[role]
                nodes.append(node)
                mm = _market_measures(_months(out, burn))
                for q in SWEEP_TARGET:
                    vals.setdefault(q, []).append(float(mm[q][node]))
                group = [node, *out["neighbours"][node]]
                vals.setdefault("spare_labour", []).append(
                    ratio(mm["unemployed"][group].sum(), mm["residents_sum"][group].sum()))
                eco = _economy_measures(_months(out, burn), params["n_agents"], out["degrees"])
                vals.setdefault("economy_unemployed_share", []).append(eco["unemployed_share"])
                vals.setdefault("economy_output_per_head", []).append(eco["output_per_head"])
                vals.setdefault("economy_gini_last_month", []).append(out["final_gini"])
            rows.append({"factor": f, **{q: summary(v) for q, v in vals.items()},
                         "target_nodes": nodes})
        result[role] = rows
    result["settings"] = {**params, "runs": [_run_info(t, outs[t.key]) for t in plan["tasks"]]}
    return result


def _thin_markets(plan, outs) -> dict:
    params = plan["params"]
    burn = params["burn_in_years"] * MONTHS_PER_YEAR
    seeds = params["seeds"]
    keys = ("price_cv_mean_over_markets", "output_cv_mean_over_markets", "aggregate_price_cv",
            "mean_output_per_market")
    rows = []
    for i, (nominal, n) in enumerate(plan["sizes"]):
        per = {k: [] for k in keys}
        for s in range(seeds):
            out = outs[("thin_markets", i, s, None)]
            eco = _economy_measures(_months(out, burn), n, out["degrees"])
            for k in keys:
                per[k].append(eco[k])
        rows.append({"n_agents": nominal, "n_agents_run": n,
                     **{k: summary(v) for k, v in per.items()}})
    slopes = [_slope([_log_pos(r["mean_output_per_market"]["values"][s]) for r in rows],
                     [_log_pos(r["price_cv_mean_over_markets"]["values"][s]) for r in rows])
              for s in range(seeds)]
    return {"sizes": rows, "volatility_size_slope": summary(slopes),
            "settings": {**params,
                         "runs": [_run_info(t, outs[t.key]) for t in plan["tasks"]]}}


def _capacity_drivers(plan, outs) -> dict:
    params = plan["params"]
    months = params["years"] * MONTHS_PER_YEAR
    seeds = params["seeds"]
    rows = []
    for g, (reach, mob) in enumerate(plan["grid"]):
        pairs = [(outs[("capacity_drivers", g, s, None)], outs[("capacity_drivers", g, s, "hub")])
                 for s in range(seeds)]
        r = _shock_response(pairs, "hub", params["windows"], months)
        rows.append({"reach": reach, "mobility": mob,
                     **{k: r[k] for k in ("push", "adaptive_elasticity", "output_half_time",
                                          "price_last_12_months", "residents_last_12_months",
                                          "target_nodes")}})
    return {"settings_grid": rows,
            "settings": {**params,
                         "runs": [_run_info(t, outs[t.key]) for t in plan["tasks"]]}}


STRUCTURE_KEYS = ("price_cv_mean_over_markets", "aggregate_price_cv", "total_output_cv",
                  "unemployed_share", "share_months_with_priceless_market", "degree_cv")


def _structure(plan, outs) -> dict:
    params = plan["params"]
    burn = params["burn_in_years"] * MONTHS_PER_YEAR
    result = {"graph_kind": [], "price_sensitivity": []}
    for i, (family, value, kind, ps) in enumerate(plan["settings"]):
        per = {k: [] for k in STRUCTURE_KEYS}
        for s in range(params["seeds"]):
            out = outs[("structure", i, s, None)]
            eco = _economy_measures(_months(out, burn), params["n_agents"], out["degrees"])
            for k in STRUCTURE_KEYS:
                per[k].append(eco[k])
        row = {k: summary(v) for k, v in per.items()}
        if family == "kind":
            result["graph_kind"].append({"kind": kind, "price_sensitivity": ps, **row})
        else:
            result["price_sensitivity"].append({"price_sensitivity": ps, "kind": kind, **row})
    result["settings"] = {**params, "runs": [_run_info(t, outs[t.key]) for t in plan["tasks"]]}
    return result


AGGREGATORS = {"natural": _natural, "shock": _shock, "load_sweep": _load_sweep,
               "thin_markets": _thin_markets, "capacity_drivers": _capacity_drivers,
               "structure": _structure}


# ----- driver --------------------------------------------------------------------------------

def run_regimes(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0,
                workers: int | None = None, only=EXPERIMENTS) -> dict:
    """Run the experiments in `only` (default all six); write `regimes.json` and PNGs.

    `workers` processes run in parallel (default: the number of CPUs); results do not depend on
    it. Wall-clock timings go to `regimes_timing.json`, not into the result.
    """
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    unknown = set(only) - set(EXPERIMENTS)
    if unknown:
        raise ValueError(f"only must name experiments from {EXPERIMENTS}, got {sorted(unknown)}")
    only = tuple(e for e in EXPERIMENTS if e in only)
    plans = _plan(seed, quick, only)
    tasks = [t for e in only for t in plans[e]["tasks"]]
    # Longest first, so the large runs do not finish last.
    order = sorted(range(len(tasks)), key=lambda i: -tasks[i].n_agents * tasks[i].months)
    workers = workers or os.cpu_count() or 1
    started = time.perf_counter()
    results: list = [None] * len(tasks)
    if workers == 1:
        for i in order:
            results[i] = _run_one(tasks[i])
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for done, (i, out) in enumerate(zip(order, pool.map(_run_one,
                                                                 [tasks[i] for i in order]))):
                results[i] = out
                t = tasks[i]
                log(f"  [{done + 1}/{len(tasks)}] {t.experiment} setting {t.setting_index} "
                    f"seed {t.seed_index} {t.target or 'control'}: {out['seconds']:.1f} s "
                    f"({time.perf_counter() - started:.0f} s elapsed)")
    wall = time.perf_counter() - started
    outs = {t.key: out for t, out in zip(tasks, results)}
    result = {}
    for e in only:
        result[e] = AGGREGATORS[e](plans[e], outs)
        result[e]["settings"].update(
            {"seed": seed, "quick": quick, "generators": GENERATORS_NOTE,
             "measures": MEASURE_NOTES})
    warnings: list = []
    result = json.loads(json.dumps(clean(result, warnings)))
    if warnings:
        log(f"note: {len(warnings)} undefined values recorded as null, e.g. {warnings[:3]}")
    (out_dir / "regimes.json").write_text(json.dumps(result, indent=1))
    timing = {"wall_seconds": wall, "workers": workers, "n_runs": len(tasks),
              "runs": [{"experiment": t.experiment, "setting_index": t.setting_index,
                        "seed_index": t.seed_index, "target": t.target,
                        "n_agents": t.n_agents, "months": t.months,
                        "seconds": out["seconds"]} for t, out in zip(tasks, results)]}
    (out_dir / "regimes_timing.json").write_text(json.dumps(timing, indent=1))
    log(f"wall time of the {len(tasks)} runs {wall:.1f} s with {workers} workers")
    _plot(out_dir, result)
    return result


# ----- figures -------------------------------------------------------------------------------

def _num(v):
    return np.nan if v is None else v


def _ms(stat):
    return _num(stat["mean"]), (0.0 if stat["sd"] is None else stat["sd"])


def _plot(out_dir, result):
    if "shock" in result:
        _plot_shock(out_dir, result["shock"])
    if "load_sweep" in result:
        _plot_load_sweep(out_dir, result["load_sweep"])
    if "thin_markets" in result:
        _plot_thin(out_dir, result["thin_markets"])
    if "capacity_drivers" in result:
        _plot_capacity(out_dir, result["capacity_drivers"])
    if "structure" in result:
        _plot_structure(out_dir, result["structure"])


def _plot_shock(out_dir, shock):
    w = shock["settings"]["windows"]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True)
    for row, role in enumerate(TARGETS):
        months = np.array(shock[role]["months"])
        for col, q in enumerate(("spending", "price", "output")):
            ax = axes[row, col]
            p = shock[role]["paths"][q]
            mean = np.array([_num(v) for v in p["mean"]], dtype=float)
            sd = np.array([_num(v) for v in p["sd"]], dtype=float)
            ax.axvspan(w["shock_start"], w["shock_end"], color="C1", alpha=0.12)
            ax.fill_between(months, mean - sd, mean + sd, color="C0", alpha=0.25, lw=0)
            ax.plot(months, mean, color="C0", lw=1.3, label="target, mean ± sd over seeds")
            nb = np.array([_num(v) for v in shock[role]["neighbour_paths"][q]["mean"]],
                          dtype=float)
            ax.plot(months, nb, color="C2", lw=1, ls="--", label="neighbours, mean")
            ax.axhline(0, color="k", lw=0.5)
            ax.set_title(f"{role}: log {q} ratio, treated / control", fontsize=9)
            if row == 1:
                ax.set_xlabel("month")
    axes[0, 0].legend(fontsize=7)
    fig.suptitle(f"Demand × {shock['settings']['factor']:g} in the shaded window", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "regimes_shock_paths.png", dpi=120)
    plt.close(fig)


def _plot_load_sweep(out_dir, sweep):
    panels = (("mean_price", "mean price", False), ("price_cv", "price sd / mean", True),
              ("unemployed_share", "unemployed share", False),
              ("output_per_resident", "goods sold per resident per month", False))
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.8))
    for ax, (q, label, logy) in zip(axes, panels):
        for c, role in enumerate(TARGETS):
            rows = sweep[role]
            for row in rows:
                ax.scatter([_num(v) for v in row["load"]["values"]],
                           [_num(v) for v in row[q]["values"]], color=f"C{c}", s=8, alpha=0.35)
            lm = [_ms(r["load"])[0] for r in rows]
            ym, ys = zip(*(_ms(r[q]) for r in rows))
            ax.errorbar(lm, ym, yerr=ys, color=f"C{c}", marker="o", capsize=3, label=role)
        ax.set_xscale("log")
        if logy:
            ax.set_yscale("log")
        ax.set_xlabel("load (spending per resident / economy mean)")
        ax.set_title(label, fontsize=9)
    axes[0].legend(fontsize=8)
    fig.suptitle("Held demand at one market: points are seeds, line mean ± sd", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "regimes_load_sweep.png", dpi=120)
    plt.close(fig)


def _plot_thin(out_dir, thin):
    rows = thin["sizes"]
    fig, ax = plt.subplots(figsize=(6, 4.5))
    xs, ys = [], []
    for row in rows:
        x = [_num(v) for v in row["mean_output_per_market"]["values"]]
        y = [_num(v) for v in row["price_cv_mean_over_markets"]["values"]]
        ax.scatter(x, y, s=14, alpha=0.6, label=f"{row['n_agents']} agents")
        xs += x
        ys += y
    x, y = np.log(np.array(xs, dtype=float)), np.log(np.array(ys, dtype=float))
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() >= 2:
        b, a = np.polyfit(x[ok], y[ok], 1)
        grid = np.linspace(x[ok].min(), x[ok].max(), 20)
        ax.plot(np.exp(grid), np.exp(a + b * grid), color="k", lw=1,
                label=f"pooled fit, slope {b:.2f}")
    m, s = _ms(thin["volatility_size_slope"])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("mean goods sold per market per month")
    ax.set_ylabel("price sd / mean, mean over markets")
    ax.set_title(f"Market size and price volatility (per-seed slope {m:.2f} ± {s:.2f})",
                 fontsize=9)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out_dir / "regimes_thin_markets.png", dpi=120)
    plt.close(fig)


def _plot_capacity(out_dir, cap):
    rows = cap["settings_grid"]
    reach = sorted({r["reach"] for r in rows})
    mob = sorted({r["mobility"] for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, key, label in ((axes[0], "adaptive_elasticity", "adaptive elasticity (mean)"),
                           (axes[1], "output_half_time", "output half-time, months")):
        grid = np.full((len(reach), len(mob)), np.nan)
        for r in rows:
            v = r[key]["mean"] if isinstance(r[key], dict) else r[key]
            grid[reach.index(r["reach"]), mob.index(r["mobility"])] = _num(v)
        im = ax.imshow(grid, origin="lower", cmap="viridis")
        for i in range(len(reach)):
            for j in range(len(mob)):
                ax.text(j, i, "–" if np.isnan(grid[i, j]) else f"{grid[i, j]:.2f}",
                        ha="center", va="center", color="w", fontsize=9)
        ax.set_xticks(range(len(mob)), [f"{m:g}" for m in mob])
        ax.set_yticks(range(len(reach)), [f"{r:g}" for r in reach])
        ax.set_xlabel("mobility")
        ax.set_ylabel("reach")
        ax.set_title(label, fontsize=9)
        fig.colorbar(im, ax=ax)
    fig.suptitle("Hub shock under hiring reach × mobility", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "regimes_capacity_drivers.png", dpi=120)
    plt.close(fig)


def _plot_structure(out_dir, st):
    keys = (("price_cv_mean_over_markets", "market price sd / mean"),
            ("aggregate_price_cv", "economy price sd / mean"),
            ("total_output_cv", "total output sd / mean"))
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5))
    for row, (family, label_key) in enumerate((("graph_kind", "kind"),
                                               ("price_sensitivity", "price_sensitivity"))):
        rows = st[family]
        labels = [f"{r[label_key]}" for r in rows]
        x = np.arange(len(rows))
        for ax, (key, title) in zip(axes[row], keys):
            for xi, r in zip(x, rows):
                vals = [_num(v) for v in r[key]["values"]]
                ax.scatter([xi] * len(vals), vals, color="C0", s=12, alpha=0.5)
            m, s = zip(*(_ms(r[key]) for r in rows))
            ax.errorbar(x + 0.15, m, yerr=s, color="C1", fmt="o", capsize=3)
            ax.set_xticks(x, labels)
            ax.set_title(f"{title} by {family.replace('_', ' ')}", fontsize=9)
    fig.suptitle("Volatility by structure: points are seeds, orange mean ± sd", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "regimes_structure.png", dpi=120)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    start = time.perf_counter()
    run_regimes(args.out, quick=args.quick, seed=args.seed, workers=args.workers)
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

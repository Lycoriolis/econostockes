"""Money transport experiments (stage 4b): how money moves between markets.

Four experiments (see docs/superpowers/specs/2026-12-08-money-transport-design.md, sections 5-8):
ordinary runs, for the known answers and for what a regression sees; a pattern of money placed
once, and one held in place for two years and then released; a steady pump from one market to
the opposite one; and the patterns again with hiring across markets switched off and turned up.
No money is created: money that exists is moved between markets (`shocks.place_pattern`,
`shocks.shift_money`). `read_verdict` reads the verdict of section 8 from the stored rows.

Usage: uv run python -m experiments.transport.transport [--quick] [--only NAME ...] [--out results]
           [--seed 0] [--workers N]
"""

import argparse
import itertools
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

from econostockes import transport as tr  # noqa: E402
from econostockes.economy import Economy, EconomyConfig  # noqa: E402
from econostockes.graph import build_graph  # noqa: E402
from econostockes.record import CAPITALISTS, MIGRATION, SPENDING, UNEMPLOYED, WAGES  # noqa: E402
from econostockes.shocks import place_pattern, shift_money  # noqa: E402
from experiments.common import log, nanmean  # noqa: E402

EXPERIMENTS = ("ordinary", "patterns", "pump", "reach")

MONTHS_PER_YEAR = 12
AGENTS_PER_MARKET, QUICK_AGENTS_PER_MARKET = 200, 20
BURN_IN_MONTHS, QUICK_BURN_IN_MONTHS = 60, 6          # discarded before anything is measured or moved
HELD_MONTHS, STEADY_FROM, AFTER_MONTHS = 24, 13, 48
QUICK_HELD_MONTHS, QUICK_STEADY_FROM, QUICK_AFTER_MONTHS = 8, 5, 8
DECAY_MONTH, WINDOW, SIZE, SMALL_SIZE = 3, 6, 0.3, 0.15
QUICK_SEEDS, QUICK_MONTHS, QUICK_PUMP_DISCARD = 2, 24, 18   # an ordinary or pump run in quick mode

# (graph, markets, price sensitivity); 5 seeds; 30 years, the first 5 discarded
ORDINARY = [("ring", 16, 0.0), ("ring", 16, 0.25), ("ring", 16, 0.5), ("ring", 16, 0.75),
            ("ring", 32, 0.0), ("ring", 32, 0.5), ("torus", 36, 0.0), ("torus", 36, 0.5)]
ORDINARY_SEEDS, ORDINARY_YEARS = 5, 30
# (graph, markets, length, price sensitivity, size, seeds, fresh twin too); reach 0.5
PATTERNS = [("ring", 32, 4, 0.0, SIZE, 20, True), ("ring", 32, 4, 0.5, SIZE, 10, True),
            ("ring", 32, 8, 0.0, SIZE, 20, True), ("ring", 32, 8, 0.5, SIZE, 20, True),
            ("ring", 32, 16, 0.0, SIZE, 10, True), ("ring", 32, 16, 0.5, SIZE, 10, True),
            ("ring", 32, 8, 0.0, SMALL_SIZE, 10, False), ("ring", 32, 8, 0.5, SMALL_SIZE, 10, False),
            ("torus", 36, 6, 0.0, SIZE, 10, True), ("torus", 36, 6, 0.5, SIZE, 10, True)]
PATTERN_REACH = 0.5
# (markets, coins a month, price sensitivity, years, years discarded); ring; 5 seeds
PUMP = [(16, 400, 0.0, 30, 10), (16, 400, 0.5, 30, 10), (16, 800, 0.0, 30, 10),
        (16, 800, 0.5, 30, 10), (16, 1200, 0.0, 30, 10), (16, 1200, 0.5, 30, 10),
        (32, 400, 0.0, 40, 20), (32, 400, 0.5, 40, 20)]
PUMP_SEEDS, QUICK_PUMP_DIVISOR = 5, 10
# (length, price sensitivity, reach); ring of 32, size 0.3, 10 seeds, fresh and held
REACH = [(4, 0.0, 0.0), (8, 0.0, 0.0), (8, 0.5, 0.0), (8, 0.0, 1.0)]
REACH_MARKETS, REACH_SEEDS = 32, 10

KINDS = ("all", "spending", "wages", "movers")          # D and a pump's flow: in all, and its parts
FLOWS = {"spending": SPENDING, "wages": WAGES, "movers": MIGRATION}
STOCKS = ("employers", "residents", "unemployed_share", "employer_money_share", "log_price")

# The verdict (design section 8): read on the ring with shoppers blind to price.
VERDICT_LENGTH, OVERSHOOT_LENGTHS, PROPORTION_MARKETS = 8, (4, 8), 16
DIFFER_SE, OVERSHOOT_SE = 3, 4      # two means differ beyond 3 standard errors; a dip beyond 4
VERDICT_NAMES = {1: "plain seepage", 2: "seepage with memory",
                 3: "seepage with memory and overshoot", 4: "undecided"}

GENERATORS_NOTE = (
    "graph from default_rng([seed, 0, seed_index]) (a ring or a grid draws nothing from it); "
    "economy from default_rng([seed, experiment_index + 1, setting_index, seed_index]), "
    "experiment_index the position in EXPERIMENTS and setting_index the row's position in its "
    "experiment (+1 because numpy's SeedSequence treats trailing zeros as absent, so "
    "[seed, 0, 0, 0] would equal the graph key [seed, 0, 0]). A held run and its fresh twin use "
    "the same economy key in two separately built generators: they are one run up to the second "
    "placing, and are compared seed by seed. Moving money draws nothing.")


# ----- numerics ------------------------------------------------------------------------------

def _ratio(num: float, den: float) -> float:
    """num / den; nan when den is 0."""
    return float(num) / float(den) if den != 0 else math.nan


def _per_market(num, den) -> np.ndarray:
    """num / den market by market; nan where den is not above 0 (no numpy warning)."""
    num = np.asarray(num, dtype=float)
    den = np.broadcast_to(np.asarray(den, dtype=float), num.shape)
    out = np.full(num.shape, np.nan)
    np.divide(num, den, out=out, where=den > 0)
    return out


def _stat(values) -> dict:
    """S: mean and sample standard deviation (ddof 1) over the finite values, plus the values."""
    values = [float(v) for v in values]
    ok = [v for v in values if math.isfinite(v)]
    mean = float(np.mean(ok)) if ok else math.nan
    sd = float(np.std(ok, ddof=1)) if len(ok) >= 2 else math.nan
    return {"mean": mean, "sd": sd, "values": values}


def _stats(runs, *path) -> dict:
    """S over the runs of the value each holds at `path`."""
    values = []
    for value in runs:
        for key in path:
            value = value[key]
        values.append(value)
    return _stat(values)


def _series(paths) -> dict:
    """M: per month (or step), the mean and sample sd over the seeds (rows) with a finite value."""
    paths = np.asarray(paths, dtype=float)
    ok = np.isfinite(paths)
    n = ok.sum(axis=0)
    mean = nanmean(np.where(ok, paths, np.nan), axis=0)
    dev = np.where(ok, paths - mean, 0.0)
    var = np.full(paths.shape[1], np.nan)
    np.divide((dev ** 2).sum(axis=0), n - 1, out=var, where=n >= 2)
    return {"mean": mean.tolist(), "sd": np.sqrt(var).tolist()}


def _paired(a, b) -> dict:
    """S of a - b seed by seed, and that gap in its standard errors (the paired difference)."""
    return {**_stat(np.subtract(a, b)), "in_se": tr.gap_in_se(a, b, paired=True)}


def _across(jobs) -> float:
    """The jobs between different markets in a (K, K) table of `transport.jobs_between`."""
    return jobs.sum() - np.trace(jobs)


# ----- one run -------------------------------------------------------------------------------

@dataclass(frozen=True)
class Task:
    """One run. Months are counted from 1 after the burn-in, and `months` is the last of them."""

    experiment: str
    setting_index: int
    seed_index: int
    seed: int
    graph: str
    n_markets: int
    agents_per_market: int
    price_sensitivity: float
    burn_in: int
    months: int
    reach: float = PATTERN_REACH
    run: str = ""               # "held" or "fresh" for a pattern run
    length: int = 0             # of the pattern, in markets
    size: float = 0.0           # of the pattern as placed
    placings: int = 0           # the pattern is placed before each of months 1 to `placings`
    steady_from: int = 0        # the first held month of the steady stretch
    coins: int = 0              # a pump run moves this many coins before every month
    measured_from: int = 1      # a pump run keeps the months from this one on

    @property
    def key(self) -> tuple:
        return (self.experiment, self.setting_index, self.seed_index, self.run)

    @property
    def n_agents(self) -> int:
        return self.n_markets * self.agents_per_market

    @property
    def total_months(self) -> int:
        return self.burn_in + self.months


class _Run:
    """The economy of one run, stepped a month at a time with every whole coin accounted for."""

    def __init__(self, task: Task):
        k = task.n_markets
        self.graph = build_graph(k, task.graph,
                                 np.random.default_rng([task.seed, 0, task.seed_index]))
        rng = np.random.default_rng([task.seed, EXPERIMENTS.index(task.experiment) + 1,
                                     task.setting_index, task.seed_index])
        config = EconomyConfig(n_agents=task.n_agents, price_sensitivity=task.price_sensitivity,
                               reach=task.reach)
        self.economy = Economy(config, self.graph, rng)
        self.price_sensitivity = task.price_sensitivity
        self.months = range(1 - task.burn_in, task.months + 1)    # month 1 follows the burn-in
        self.total_money = self.economy.total_money()
        self.mean_money = self.total_money / k
        self.unexplained = 0    # K8: the most coins a month's flows left unexplained at a market

    def step(self):
        """One month: each market's money at its start, the weights its shoppers use, its record."""
        economy, k = self.economy, self.graph.n_nodes
        start = np.zeros(k, dtype=np.int64)
        np.add.at(start, economy.home, economy.money)
        s = self.price_sensitivity
        weights = np.ones(k) if s == 0 else economy.last_price ** -s
        record = economy.step_month()
        if record.total_money != self.total_money:
            raise RuntimeError(f"total money changed from {self.total_money} to "
                               f"{record.total_money} in month {record.month}")
        flows = record.flows
        left = start + flows.sum(axis=(0, 1)) - flows.sum(axis=(0, 2)) - record.node_money
        self.unexplained = max(self.unexplained, int(np.abs(left).max()))
        return start, weights, record


def _stocks(record, k: int) -> dict:
    """Each market's stocks at a month's end, (K,) each; nan for a market without residents,
    money or a price."""
    counts = record.class_counts
    residents = counts.sum(axis=1)
    employers = counts[:, CAPITALISTS]
    owns = record.agent_class == CAPITALISTS
    employer_money = np.bincount(record.agent_home[owns], weights=record.agent_money[owns],
                                 minlength=k)
    log_price = np.full(k, np.nan)
    np.log(record.price, out=log_price, where=record.price > 0)
    return {"employers": _per_market(employers, employers.mean()),
            "residents": _per_market(residents, residents.mean()),
            "unemployed_share": _per_market(counts[:, UNEMPLOYED], residents),
            "employer_money_share": _per_market(employer_money, record.node_money),
            "log_price": log_price}


def _ordinary_run(task: Task, run: _Run) -> dict:
    """No intervention: the known answers K1 to K3, and what a regression on its months sees."""
    k, m, graph = task.n_markets, run.mean_money, run.graph
    ones = np.ones(k)
    spent, flows, shares, x, log_price, jobs = [], [], [], [], [], []
    revenue = 0
    for month in run.months:
        _, weights, record = run.step()
        if month < 1:
            continue
        spent.append(record.revenue / record.total_money)
        revenue += record.revenue
        flows.append(record.flows)
        rule = tr.rule_spending(ones, weights, graph.neighbors, 1.0)
        shares.append(rule / rule.sum(axis=1, keepdims=True))
        x.append(record.node_money / m - 1.0)
        log_price.append(np.log(run.economy.last_price))
        jobs.append(_across(tr.jobs_between(record.agent_home, record.agent_class,
                                            record.agent_firm, k)))
    flows = np.array(flows)                                       # (T, 3, K, K)
    gap, slope = tr.share_check(flows[:, SPENDING], np.array(shares))
    net = tr.edge_net(flows, graph.edges) / m                     # (T, 3, E)
    money = tr.edge_gap(np.array(x), graph.edges)
    price = tr.edge_gap(np.array(log_price), graph.edges)
    on_both = tr.lagged_coefficients(net[:, SPENDING], [money, price])
    return {
        "spent_share": float(np.mean(spent)),
        "leaving_share": _ratio(flows[:, SPENDING].sum(), revenue),
        "share_gap": gap,
        "share_slope": slope,
        "spending_on_money": float(tr.lagged_coefficients(net[:, SPENDING], [money])[0]),
        "spending_on_money_and_price": {"money": float(on_both[0]), "price": float(on_both[1])},
        "wages_on_money": float(tr.lagged_coefficients(net[:, WAGES], [money])[0]),
        "all_on_money": float(tr.lagged_coefficients(net.sum(axis=1), [money])[0]),
        "cross_jobs_each_way": float(np.mean(jobs)) / (2 * len(graph.edges)),
        "cross_wage": _ratio(flows[:, WAGES].sum(), sum(jobs)),
    }


def _pattern_run(task: Task, run: _Run) -> dict:
    """A pattern placed before each of months 1 to `task.placings`, then left to itself."""
    k, m, graph = task.n_markets, run.mean_money, run.graph
    positions = np.arange(k) % math.isqrt(k) if task.graph == "torus" else np.arange(k)
    pattern = tr.cosine_pattern(positions, task.length)
    shrink = tr.shrink_factor(task.length)
    spent = tr.spent_share(task.n_agents)
    held = task.placings - 1                      # the held months; none in a fresh run
    d = {kind: [] for kind in KINDS}              # one entry for each month that starts placed
    rule, imbalance, after = [], [], []
    stocks = {name: [] for name in STOCKS}
    placed = math.nan
    wages = jobs_across = 0
    for month in run.months:
        if 1 <= month <= task.placings:
            place_pattern(run.economy, pattern, task.size)
        start, weights, record = run.step()
        if month < 1:
            continue
        end = tr.pattern_size(record.node_money / m - 1.0, pattern)
        jobs = tr.jobs_between(record.agent_home, record.agent_class, record.agent_firm, k)
        wages += int(record.flows[WAGES].sum())
        jobs_across += int(_across(jobs))
        if month <= task.placings:
            placed = tr.pattern_size(start / m - 1.0, pattern)    # the size actually placed
            d["all"].append(tr.diffusion_from_sizes(placed, end, shrink))
            for kind, flow in FLOWS.items():
                d[kind].append(tr.diffusion_from_flow(record.flows[flow], pattern, m, placed,
                                                      shrink))
            by_rule = tr.rule_spending(start, weights, graph.neighbors, spent)
            rule.append(tr.diffusion_from_flow(by_rule, pattern, m, placed, shrink))
            imbalance.append(tr.imbalance_size(jobs, pattern, graph.edges, placed))
        if month >= task.placings:                # from the last placing on
            after.append(_ratio(end, placed))
        if month <= held:
            for name, values in _stocks(record, k).items():
                stocks[name].append(values)
    steady = slice(task.steady_from - 1, held)
    return {"d": d, "rule_spending": rule, "jobs": imbalance, "after": after,
            "stocks": {name: tr.pattern_size(nanmean(np.array(values[steady]), axis=0), pattern)
                       for name, values in stocks.items()} if held else None,
            "cross_market_wages": wages, "cross_market_jobs": jobs_across}


def _pump_run(task: Task, run: _Run) -> dict:
    """On a ring, `task.coins` coins go from market 0 to the opposite one before every month."""
    k, m = task.n_markets, run.mean_money
    fed = k // 2
    shift = np.zeros(k, dtype=np.int64)
    shift[0], shift[fed] = -task.coins, task.coins
    x, flows, tables = [], [], []
    for month in run.months:
        if month >= 1:
            shift_money(run.economy, shift)
        _, _, record = run.step()
        if month < task.measured_from:
            continue
        x.append(record.node_money / m - 1.0)
        flows.append(record.flows)
        tables.append(tr.jobs_between(record.agent_home, record.agent_class, record.agent_firm, k))
    flow = np.mean(flows, axis=0)                 # (3, K, K), coins a month
    jobs = np.mean(tables, axis=0)                # (K, K)
    profile = tr.arc_profile(np.mean(x, axis=0), fed)
    fall, r2 = tr.fall_per_edge(profile)
    edge = {"all": tr.arc_flow(flow.sum(axis=0), fed),
            **{kind: tr.arc_flow(flow[i], fed) for kind, i in FLOWS.items()}}
    d_pump = {"all": tr.pump_coefficient(task.coins / 2, m, fall),
              **{kind: tr.pump_coefficient(edge[kind], m, fall) for kind in FLOWS}}
    return {"profile": profile.tolist(), "fall_per_edge": fall, "r2": r2, "edge_flow": edge,
            "d_pump": d_pump, "net_jobs_per_edge": tr.arc_flow(jobs, fed),
            "cross_wage": _ratio(flow[WAGES].sum(), _across(jobs))}


RUNNERS = {"ordinary": _ordinary_run, "patterns": _pattern_run, "pump": _pump_run,
           "reach": _pattern_run}


def _run_one(task: Task) -> dict:
    started = time.perf_counter()
    run = _Run(task)
    out = RUNNERS[task.experiment](task, run)
    out.update(run=task.run, mean_money=run.mean_money, unexplained_coins=run.unexplained,
               seconds=time.perf_counter() - started)
    return out


# ----- task lists ----------------------------------------------------------------------------

def _sizes(quick: bool) -> dict:
    if quick:
        return {"agents_per_market": QUICK_AGENTS_PER_MARKET,
                "burn_in_months": QUICK_BURN_IN_MONTHS, "held_months": QUICK_HELD_MONTHS,
                "steady_from": QUICK_STEADY_FROM, "after_months": QUICK_AFTER_MONTHS}
    return {"agents_per_market": AGENTS_PER_MARKET, "burn_in_months": BURN_IN_MONTHS,
            "held_months": HELD_MONTHS, "steady_from": STEADY_FROM, "after_months": AFTER_MONTHS}


def _degree(graph: str, n_markets: int) -> int:
    """The number of neighbours of every market: 2 on a ring, 4 on the grid."""
    return len(build_graph(n_markets, graph, np.random.default_rng(0)).neighbors[0])


def _plan(seed: int, quick: bool, only) -> dict:
    """Per experiment: its settings and, for each row, the row's fixed fields and its tasks."""
    sizes = _sizes(quick)
    agents, burn = sizes["agents_per_market"], sizes["burn_in_months"]
    held, after = sizes["held_months"], sizes["after_months"]
    plans: dict = {}

    def seeds(n: int) -> range:
        return range(QUICK_SEEDS if quick else n)

    def task(experiment, i, s, graph, k, sensitivity, months, **more) -> Task:
        return Task(experiment, i, s, seed, graph, k, agents, sensitivity, burn, months, **more)

    def pattern_rows(experiment, settings) -> dict:
        rows = []
        for i, (graph, k, length, sensitivity, reach, size, n, fresh) in enumerate(settings):
            head = {"graph": graph, "n_markets": k, "length": length,
                    "price_sensitivity": sensitivity, "reach": reach, "size": size,
                    "n_seeds": len(seeds(n)),
                    "known": {"d_no_memory": tr.spent_share(k * agents) / (_degree(graph, k) + 1)}}
            common = dict(reach=reach, length=length, size=size, steady_from=sizes["steady_from"])
            tasks = [task(experiment, i, s, graph, k, sensitivity, held + after, run="held",
                          placings=held + 1, **common) for s in seeds(n)]
            if fresh:
                tasks += [task(experiment, i, s, graph, k, sensitivity, after, run="fresh",
                               placings=1, **common) for s in seeds(n)]
            rows.append((head, tasks))
        return {"settings": {**sizes, "decay_month": DECAY_MONTH, "window": WINDOW},
                "rows": rows}

    if "ordinary" in only:
        months = (QUICK_MONTHS if quick else ORDINARY_YEARS * MONTHS_PER_YEAR) - burn
        rows = []
        for i, (graph, k, sensitivity) in enumerate(ORDINARY):
            blind, d = sensitivity == 0, _degree(graph, k)
            head = {"graph": graph, "n_markets": k, "price_sensitivity": sensitivity,
                    "n_seeds": len(seeds(ORDINARY_SEEDS)), "months": months,
                    "known": {"spent_share": tr.spent_share(k * agents),
                              "leaving_share": d / (d + 1) if blind else None,
                              "share_slope": None if blind else 1.0}}
            rows.append((head, [task("ordinary", i, s, graph, k, sensitivity, months)
                                for s in seeds(ORDINARY_SEEDS)]))
        plans["ordinary"] = {"settings": {"agents_per_market": agents, "burn_in_months": burn},
                             "rows": rows}

    if "patterns" in only:
        plans["patterns"] = pattern_rows("patterns", [
            (graph, k, length, sensitivity, PATTERN_REACH, size, n, fresh)
            for graph, k, length, sensitivity, size, n, fresh in PATTERNS])

    if "pump" in only:
        rows = []
        for i, (k, coins, sensitivity, years, years_discarded) in enumerate(PUMP):
            months, discarded = years * MONTHS_PER_YEAR, years_discarded * MONTHS_PER_YEAR
            if quick:
                coins, months, discarded = (coins // QUICK_PUMP_DIVISOR, QUICK_MONTHS,
                                            QUICK_PUMP_DISCARD)
            head = {"n_markets": k, "coins": coins, "price_sensitivity": sensitivity,
                    "n_seeds": len(seeds(PUMP_SEEDS)), "months": months,
                    "discarded_months": discarded, "known": {"edge_flow": coins / 2}}
            rows.append((head, [task("pump", i, s, "ring", k, sensitivity, months - burn,
                                     coins=coins, measured_from=discarded - burn + 1)
                                for s in seeds(PUMP_SEEDS)]))
        plans["pump"] = {"settings": {"agents_per_market": agents, "burn_in_months": burn},
                         "rows": rows}

    if "reach" in only:
        plans["reach"] = pattern_rows("reach", [
            ("ring", REACH_MARKETS, length, sensitivity, reach, SIZE, REACH_SEEDS, True)
            for length, sensitivity, reach in REACH])
    return plans


# ----- rows ----------------------------------------------------------------------------------

def _ordinary_row(head: dict, runs: list, settings: dict) -> dict:
    return {**head,
            **{q: _stats(runs, q) for q in ("spent_share", "leaving_share", "share_gap",
                                            "share_slope", "spending_on_money")},
            "spending_on_money_and_price": {
                push: _stats(runs, "spending_on_money_and_price", push)
                for push in ("money", "price")},
            **{q: _stats(runs, q) for q in ("wages_on_money", "all_on_money",
                                            "cross_jobs_each_way", "cross_wage")},
            "unexplained_coins": max(r["unexplained_coins"] for r in runs)}


def _after(runs: list, shrink: float) -> dict:
    """The months followed from the last placing: the size left, over the size placed."""
    paths = np.array([r["after"] for r in runs])
    ratio = paths[:, DECAY_MONTH - 1]
    dip, rebound = tr.dip_and_rebound(paths, WINDOW)
    return {"by_month": _series(paths), "decay_ratio": _stat(ratio),
            "decay_d": _stat([tr.decay_coefficient(v, DECAY_MONTH, shrink) for v in ratio]),
            "dip": dip, "rebound": rebound}


def _pattern_row(head: dict, runs: list, settings: dict) -> dict:
    held = [r for r in runs if r["run"] == "held"]          # seed by seed, as are the fresh
    fresh = [r for r in runs if r["run"] == "fresh"]
    months, steady_from = settings["held_months"], settings["steady_from"]
    shrink = tr.shrink_factor(head["length"])

    def hold(*path) -> dict:
        """A series of the held runs over the held months: by month, its first, its steady."""
        paths = []
        for series in held:
            for key in path:
                series = series[key]
            paths.append(series[:months])
        first, steady = zip(*(tr.first_and_steady(p, steady_from) for p in paths))
        return {"by_month": _series(paths), "first": _stat(first), "steady": _stat(steady)}

    def build_up(part: dict) -> int | None:
        return tr.build_up_month(part["by_month"]["mean"], part["steady"]["mean"])

    d = {kind: hold("d", kind) for kind in KINDS}
    jobs = hold("jobs")
    after = _after(held, shrink)
    row = {**head, "held": {
        "d": d,
        "steady_minus_first": {kind: _paired(d[kind]["steady"]["values"],
                                             d[kind]["first"]["values"])
                               for kind in ("all", "wages")},
        "rule_spending": hold("rule_spending"),
        "jobs": jobs,
        "build_up_month": {"wages": build_up(d["wages"]), "jobs": build_up(jobs)},
        "coins_per_net_job": _stat([
            _ratio(wage * r["mean_money"], net_jobs)
            for r, wage, net_jobs in zip(held, d["wages"]["steady"]["values"],
                                         jobs["steady"]["values"])]),
        "stocks": {name: _stats(held, "stocks", name) for name in STOCKS},
        "after": after},
        "fresh": None, "decay_held_minus_fresh": None}
    if fresh:
        fresh_after = _after(fresh, shrink)
        row["fresh"] = {"d_first": {kind: _stat([r["d"][kind][0] for r in fresh])
                                    for kind in KINDS},
                        "after": fresh_after}
        row["decay_held_minus_fresh"] = _paired(after["decay_ratio"]["values"],
                                                fresh_after["decay_ratio"]["values"])
    for name in ("unexplained_coins", "cross_market_wages", "cross_market_jobs"):
        row[name] = sum(r[name] for r in runs)
    return row


def _pump_row(head: dict, runs: list, settings: dict) -> dict:
    return {**head,
            "profile": _series([r["profile"] for r in runs]),
            "fall_per_edge": _stats(runs, "fall_per_edge"),
            "r2": _stats(runs, "r2"),
            "edge_flow": {kind: _stats(runs, "edge_flow", kind) for kind in KINDS},
            "d_pump": {kind: _stats(runs, "d_pump", kind) for kind in KINDS},
            "net_jobs_per_edge": _stats(runs, "net_jobs_per_edge"),
            "cross_wage": _stats(runs, "cross_wage"),
            "unexplained_coins": max(r["unexplained_coins"] for r in runs)}


ROWS = {"ordinary": _ordinary_row, "patterns": _pattern_row, "pump": _pump_row,
        "reach": _pattern_row}


# ----- the verdict ---------------------------------------------------------------------------

def _float(value) -> float:
    """A stored number as a float: None, which is how the file holds an undefined value, as nan."""
    return math.nan if value is None else float(value)


def read_verdict(patterns: dict, pump: dict) -> dict:
    """The verdict of design section 8, from the rows of the `patterns` and `pump` experiments:
    those of the ring with shoppers blind to price. It takes the rows in memory (nan for an
    undefined value) and the rows read back from `transport.json` (None) alike."""

    def pattern(length: int, size: float = SIZE) -> dict:
        return next(r for r in patterns["rows"]
                    if (r["graph"], r["length"], r["price_sensitivity"], r["size"])
                    == ("ring", length, 0, size))

    def values(stat: dict) -> list:
        return [_float(v) for v in stat["values"]]

    def dip(row: dict, run: str) -> dict | None:
        found = row[run]["after"]["dip"]
        if found is None:
            return None
        return {**found, **{key: _float(found[key]) for key in ("mean", "se", "in_se")}}

    main = pattern(VERDICT_LENGTH)
    sizes = tr.gap_in_se(values(main["held"]["d"]["all"]["steady"]),
                         values(pattern(VERDICT_LENGTH, SMALL_SIZE)["held"]["d"]["all"]["steady"]),
                         paired=False)
    strengths = sorted((r for r in pump["rows"] if r["n_markets"] == PROPORTION_MARKETS
                        and r["price_sensitivity"] == 0), key=lambda r: r["coins"])
    pumps = [tr.gap_in_se(values(a["d_pump"]["all"]), values(b["d_pump"]["all"]), paired=False)
             for a, b in itertools.combinations(strengths, 2)]
    gaps = [sizes, *pumps]
    if any(abs(gap) > DIFFER_SE for gap in gaps):
        proportional = False
    elif any(math.isnan(gap) for gap in gaps):
        proportional = None                       # it cannot be told
    else:
        proportional = True
    flow = _float(main["held"]["steady_minus_first"]["all"]["in_se"])
    state = _float(main["decay_held_minus_fresh"]["in_se"])
    dips = [{"length": length, "run": run, "dip": dip(pattern(length), run)}
            for length in OVERSHOOT_LENGTHS for run in ("fresh", "held")]
    found = any(d["dip"] is not None and d["dip"]["in_se"] < -OVERSHOOT_SE for d in dips)
    number = tr.verdict(flow, state, found)
    return {"proportion": {"sizes_in_se": sizes, "pump_in_se": pumps,
                           "proportional": proportional},
            "flow_builds": {"in_se": flow, "sign": abs(flow) > DIFFER_SE},
            "state_matters": {"in_se": state, "sign": abs(state) > DIFFER_SE},
            "overshoot": {"dips": dips, "found": found},
            "number": number, "name": VERDICT_NAMES[number]}


# ----- driver --------------------------------------------------------------------------------

def _clean(obj, undefined: list, path="result"):
    """JSON-ready copy: numpy scalars to Python, non-finite floats to None."""
    if isinstance(obj, dict):
        return {str(k): _clean(v, undefined, f"{path}.{k}") for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v, undefined, f"{path}[{i}]") for i, v in enumerate(obj)]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        if not math.isfinite(obj):
            undefined.append(path)
            return None
        return float(obj)
    return obj


def run_transport(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0,
                  workers: int | None = None, only=EXPERIMENTS) -> dict:
    """Run the experiments in `only` (default all four); write `transport.json`,
    `transport_timing.json` and the figures, and return what `transport.json` holds.

    `workers` processes run in parallel (default: the number of CPUs); results do not depend on
    it. The verdict is read when `patterns` and `pump` both ran. An undefined value is None in
    the file and in the result.
    """
    unknown = set(only) - set(EXPERIMENTS)
    if unknown:
        raise ValueError(f"only must name experiments from {EXPERIMENTS}, got {sorted(unknown)}")
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    only = tuple(e for e in EXPERIMENTS if e in only)
    plans = _plan(seed, quick, only)
    tasks = [t for e in only for _, row_tasks in plans[e]["rows"] for t in row_tasks]
    # Longest first, so the large runs do not finish last.
    order = sorted(range(len(tasks)), key=lambda i: -tasks[i].n_agents * tasks[i].total_months)
    workers = workers or os.cpu_count() or 1
    started = time.perf_counter()
    results: list = [None] * len(tasks)

    def keep(done: int, i: int, out: dict) -> None:
        results[i] = out
        t = tasks[i]
        log(f"  [{done + 1}/{len(tasks)}] {t.experiment} setting {t.setting_index} "
            f"seed {t.seed_index}{' ' + t.run if t.run else ''}: {out['seconds']:.1f} s "
            f"({time.perf_counter() - started:.0f} s elapsed)")

    if workers == 1:
        for done, i in enumerate(order):
            keep(done, i, _run_one(tasks[i]))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for done, (i, out) in enumerate(zip(order, pool.map(_run_one,
                                                                 [tasks[i] for i in order]))):
                keep(done, i, out)
    wall = time.perf_counter() - started
    outs = {t.key: out for t, out in zip(tasks, results)}
    result: dict = {}
    for e in only:
        settings = plans[e]["settings"]
        result[e] = {
            "settings": {**settings, "seed": seed, "quick": quick, "generators": GENERATORS_NOTE},
            "rows": [ROWS[e](head, [outs[t.key] for t in row_tasks], settings)
                     for head, row_tasks in plans[e]["rows"]]}
    if "patterns" in result and "pump" in result:
        result["verdict"] = read_verdict(result["patterns"], result["pump"])
    undefined: list = []
    result = json.loads(json.dumps(_clean(result, undefined)))
    if undefined:
        log(f"note: {len(undefined)} undefined values recorded as null, e.g. {undefined[:3]}")
    (out_dir / "transport.json").write_text(json.dumps(result, indent=1))
    timing = {"wall_seconds": wall, "workers": workers, "n_runs": len(tasks),
              "runs": [{"experiment": t.experiment, "setting_index": t.setting_index,
                        "seed_index": t.seed_index, "run": t.run, "n_agents": t.n_agents,
                        "months": t.total_months, "seconds": out["seconds"]}
                       for t, out in zip(tasks, results)]}
    (out_dir / "transport_timing.json").write_text(json.dumps(timing, indent=1))
    log(f"wall time of the {len(tasks)} runs {wall:.1f} s with {workers} workers")
    _plot(out_dir, result)     # after the files are written: a figure never costs the runs
    return result


# ----- figures, drawn from the stored result alone (None where a value is undefined) -----------

COLOURS = {"all": "k", "spending": "C0", "wages": "C1", "movers": "C2"}
LABELS = {"all": "all flows", "spending": "spending", "wages": "wages",
          "movers": "money carried by movers"}
RULE_STYLE = {"color": "0.4", "ls": "--", "lw": 1}
D_LABEL = "D, markets² a month"


def _arr(values) -> np.ndarray:
    return np.array([_float(v) for v in values], dtype=float)


def _ms(stat: dict) -> tuple:
    """Mean and sample sd of a stored S (no spread drawn where the sd is undefined)."""
    return _float(stat["mean"]), (0.0 if stat["sd"] is None else stat["sd"])


def _select(experiment: dict | None, **fields) -> list:
    """The rows of a stored experiment holding these values; none if it did not run."""
    if experiment is None:
        return []
    return [r for r in experiment["rows"] if all(r[k] == v for k, v in fields.items())]


def _band(ax, series: dict, colour: str, label: str) -> None:
    """A stored M against its months: the mean over seeds, one sample sd either way shaded."""
    mean, sd = _arr(series["mean"]), _arr(series["sd"])
    months = np.arange(1, mean.size + 1)
    ax.fill_between(months, mean - sd, mean + sd, color=colour, alpha=0.2, lw=0)
    ax.plot(months, mean, color=colour, lw=1.3, label=label)


def _save(fig, out_dir, name: str, title: str) -> None:
    fig.suptitle(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / name, dpi=120)
    plt.close(fig)


def _plot(out_dir, result: dict) -> None:
    patterns, pump, reach = (result.get(e) for e in ("patterns", "pump", "reach"))
    if patterns is not None:
        _plot_build_up(out_dir, patterns, reach)
        _plot_jobs(out_dir, patterns)
        _plot_decay(out_dir, patterns)
        _plot_distance(out_dir, patterns, pump)
    if pump is not None:
        _plot_pump(out_dir, pump)


def _plot_build_up(out_dir, patterns: dict, reach: dict | None) -> None:
    panels = []
    for row in sorted(_select(patterns, graph="ring", price_sensitivity=0, size=SIZE),
                      key=lambda r: r["length"]):
        panels.append((f"length {row['length']}", row))
        if row["length"] == VERDICT_LENGTH:      # the control beside it, where that one ran
            panels += [(f"length {row['length']}, hiring kept inside markets (reach 0)", control)
                       for control in _select(reach, graph="ring", length=row["length"],
                                              price_sensitivity=0, reach=0, size=SIZE)]
    if not panels:
        return
    fig, axes = plt.subplots(1, len(panels), figsize=(4 * len(panels), 4), sharey=True,
                             squeeze=False)
    for ax, (title, row) in zip(axes[0], panels):
        held = row["held"]
        for kind in KINDS:
            _band(ax, held["d"][kind]["by_month"], COLOURS[kind], LABELS[kind])
        rule = _arr(held["rule_spending"]["by_month"]["mean"])
        ax.plot(np.arange(1, rule.size + 1), rule, label="spending by the shopping rule",
                **RULE_STYLE)
        ax.axhline(0, color="k", lw=0.5)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("held month")
    axes[0, 0].set_ylabel(D_LABEL)
    axes[0, 0].legend(fontsize=7)
    _save(fig, out_dir, "transport_build_up.png",
          "The flow that answers a pattern held in place, shoppers blind to price "
          "(mean ± sd over seeds)")


def _plot_jobs(out_dir, patterns: dict) -> None:
    rows = sorted(_select(patterns, graph="ring", length=VERDICT_LENGTH, size=SIZE),
                  key=lambda r: r["price_sensitivity"])
    if not rows:
        return
    fig, axes = plt.subplots(len(rows), 2, figsize=(10, 3.5 * len(rows)), sharex=True,
                             squeeze=False)
    for line, row in zip(axes, rows):
        held = row["held"]
        for ax, key, part, colour, what, unit in (
                (line[0], "jobs", held["jobs"], "C3", "job imbalance",
                 "net jobs for each unit of money difference"),
                (line[1], "wages", held["d"]["wages"], COLOURS["wages"], "wage part of D",
                 D_LABEL)):
            _band(ax, part["by_month"], colour, "mean ± sd over seeds")
            build = held["build_up_month"][key]
            if build is not None:
                ax.axvline(build, color="0.4", ls=":", lw=1.2,
                           label=f"build-up month: {build}")
            ax.axhline(0, color="k", lw=0.5)
            ax.set_title(f"{what}, price sensitivity {row['price_sensitivity']:g}", fontsize=9)
            ax.set_ylabel(unit)
            ax.legend(fontsize=7)
    for ax in axes[-1]:
        ax.set_xlabel("held month")
    _save(fig, out_dir, "transport_jobs.png",
          f"Jobs across markets and the wages they carry, pattern {VERDICT_LENGTH} markets long "
          "held in place")


def _plot_decay(out_dir, patterns: dict) -> None:
    rows = [r for r in _select(patterns, size=SIZE) if r["fresh"] is not None]
    if not rows:
        return
    shapes = sorted({(r["graph"], r["length"]) for r in rows})
    sensitivities = sorted({r["price_sensitivity"] for r in rows})
    window = patterns["settings"]["window"]
    fig, axes = plt.subplots(len(sensitivities), len(shapes), sharex=True, sharey=True,
                             figsize=(3.8 * len(shapes), 3.3 * len(sensitivities)),
                             squeeze=False)
    for i, sensitivity in enumerate(sensitivities):
        for j, (graph, length) in enumerate(shapes):
            ax = axes[i, j]
            for row in rows:
                if (row["graph"], row["length"], row["price_sensitivity"]) == (graph, length,
                                                                             sensitivity):
                    for run, colour, label in (("fresh", "C0", "fresh"),
                                               ("held", "C3", "released after the hold")):
                        after = row[run]["after"]
                        _band(ax, after["by_month"], colour, label)
                        if after["dip"] is not None:
                            first = after["dip"]["start"]
                            ax.axvspan(first, first + window - 1, color=colour, alpha=0.1, lw=0)
            ax.axhline(0, color="k", lw=0.5)
            ax.set_title(f"{'grid' if graph == 'torus' else graph}, length {length}, "
                         f"price sensitivity {sensitivity:g}", fontsize=9)
            if i == len(sensitivities) - 1:
                ax.set_xlabel("months after the last placing")
        axes[i, 0].set_ylabel("size left, over the size placed")
    next(ax for ax in axes.flat if ax.get_legend_handles_labels()[0]).legend(fontsize=7)
    _save(fig, out_dir, "transport_decay.png",
          "A pattern after its last placing (mean ± sd over seeds); pale bars: the "
          f"{window} months of each curve's dip, its lowest running mean below zero")


def _plot_pump(out_dir, pump: dict) -> None:
    rows = pump["rows"]
    sensitivities = sorted({r["price_sensitivity"] for r in rows})
    fig, axes = plt.subplots(1, len(sensitivities) + 1, squeeze=False,
                             figsize=(5 * (len(sensitivities) + 1), 4.3))
    for ax, sensitivity in zip(axes[0], sensitivities):
        for c, row in enumerate(_select(pump, price_sensitivity=sensitivity)):
            mean, sd = _arr(row["profile"]["mean"]), _arr(row["profile"]["sd"])
            steps = np.arange(mean.size)
            ax.errorbar(steps, mean, yerr=sd, color=f"C{c}", fmt="o", ms=3, capsize=2,
                        label=f"{row['n_markets']} markets, {row['coins']} coins a month")
            fall, inner = row["fall_per_edge"]["mean"], steps[1:-1]
            if fall is not None and inner.size:   # the fitted line, on the markets between
                ax.plot(inner, mean[1:-1].mean() - fall * (inner - inner.mean()), color=f"C{c}",
                        lw=1)
        ax.axhline(0, color="k", lw=0.5)
        ax.set_title(f"money along the ring, price sensitivity {sensitivity:g}", fontsize=9)
        ax.set_xlabel("markets from the fed market, towards the drained one")
        ax.set_ylabel("money over the mean of a market, minus 1")
        ax.legend(fontsize=7)
    ax = axes[0, -1]
    width = 0.25
    for i, row in enumerate(rows):
        first = i == 0
        for j, kind in enumerate(FLOWS):
            mean, sd = _ms(row["edge_flow"][kind])
            ax.bar(i + (j - 1) * width, mean, width, yerr=sd, color=COLOURS[kind], capsize=2,
                   label=LABELS[kind] if first else None)
        ax.plot(i, _float(row["edge_flow"]["all"]["mean"]), "kx", ms=7,
                label="all flows" if first else None)
        ax.plot([i - 0.45, i + 0.45], [row["known"]["edge_flow"]] * 2, color="k", lw=1, ls="--",
                label="half the pump" if first else None)
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xticks(range(len(rows)),
                  [f"{r['n_markets']}\n{r['coins']}\n{r['price_sensitivity']:g}" for r in rows],
                  fontsize=7)
    ax.set_xlabel("markets / coins a month / price sensitivity")
    ax.set_ylabel("coins a month")
    ax.set_title("net flow through each edge, away from the fed market", fontsize=9)
    ax.legend(fontsize=7)
    _save(fig, out_dir, "transport_pump.png",
          "A steady pump from one market to the opposite one (mean ± sd over seeds); "
          "lines: the fitted fall per edge")


def _plot_distance(out_dir, patterns: dict, pump: dict | None) -> None:
    ring = _select(patterns, graph="ring", size=SIZE)
    if not ring:
        return
    settings = patterns["settings"]
    whens = (("first", "first held month"),
             ("steady", f"held months {settings['steady_from']} to {settings['held_months']}"))
    sensitivities = sorted({r["price_sensitivity"] for r in ring})
    fig, axes = plt.subplots(len(sensitivities), 2, figsize=(11, 3.9 * len(sensitivities)),
                             sharex=True, sharey="row", squeeze=False)
    distances = set()
    for i, sensitivity in enumerate(sensitivities):
        rows = sorted(_select(patterns, graph="ring", size=SIZE, price_sensitivity=sensitivity),
                      key=lambda r: r["length"])
        grid = _select(patterns, graph="torus", size=SIZE, price_sensitivity=sensitivity)
        pumped = _select(pump, price_sensitivity=sensitivity)
        x = [r["length"] / 2 for r in rows]
        distances.update(x)
        for j, (when, title) in enumerate(whens):
            ax = axes[i, j]
            for kind in KINDS:
                mean, sd = zip(*(_ms(r["held"]["d"][kind][when]) for r in rows))
                ax.errorbar(x, mean, yerr=sd, color=COLOURS[kind], marker="o", ms=4, lw=1.2,
                            capsize=2, label=LABELS[kind])
            ax.plot(x, [_float(r["held"]["rule_spending"][when]["mean"]) for r in rows],
                    marker=".", label="spending by the shopping rule", **RULE_STYLE)
            for row in grid:
                at = row["length"] / 2
                distances.add(at)
                for kind in KINDS:
                    mean, sd = _ms(row["held"]["d"][kind][when])
                    ax.errorbar(at, mean, yerr=sd, color=COLOURS[kind], marker="s", ms=5,
                                mfc="none", capsize=2,
                                label="the grid" if kind == "all" else None)
                ax.plot(at, _float(row["held"]["rule_spending"][when]["mean"]), marker="s", ms=5,
                        mfc="none", color=RULE_STYLE["color"], ls="")
            if when == "steady":
                for row in pumped:
                    same = [r["coins"] for r in pumped if r["n_markets"] == row["n_markets"]]
                    spread = sorted(same).index(row["coins"]) - (len(same) - 1) / 2
                    distances.add(row["n_markets"] / 2)
                    at = row["n_markets"] / 2 * 1.06 ** spread     # the strengths side by side
                    for kind in KINDS:
                        mean, sd = _ms(row["d_pump"][kind])
                        ax.errorbar(at, mean, yerr=sd, color=COLOURS[kind], marker="*", ms=7,
                                    capsize=2, label="under the pump"
                                    if kind == "all" and row is pumped[0] else None)
            ax.axhline(0, color="k", lw=0.5)
            ax.set_title(f"{title}, price sensitivity {sensitivity:g}", fontsize=9)
            ax.set_xscale("log", base=2)
        axes[i, 0].set_ylabel(D_LABEL)
    ticks = sorted(distances)
    for ax in axes[-1]:
        ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
        ax.minorticks_off()
        ax.set_xlabel("markets from the richest to the poorest")
    axes[0, 1].legend(fontsize=7)
    _save(fig, out_dir, "transport_distance.png",
          "D and its parts by distance: half a pattern's length, or half the ring under the pump "
          "(mean ± sd over seeds)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--only", nargs="+", choices=EXPERIMENTS, default=EXPERIMENTS,
                        metavar="NAME")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    start = time.perf_counter()
    result = run_transport(args.out, quick=args.quick, seed=args.seed, workers=args.workers,
                           only=tuple(args.only))
    if "verdict" in result:
        log(f"verdict {result['verdict']['number']}: {result['verdict']['name']}")
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

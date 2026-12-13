"""Stage 4c experiments: the price swing, returns, and noise against size.

See docs/superpowers/specs/2026-12-10-swing-returns-noise-design.md, sections 5 to 8: the swing
(experiment S, section 6.1), the threshold (experiment T, section 6.2) and the threshold's pilot,
which picks the readout that defines the onset, returns (experiment R, section 6.3) and noise
against size (experiment N, section 6.4), and the three verdicts of section 7.

The swing: for each graph and price sensitivity s, the price patterns (left eigenvectors of QP)
are fixed once from the seed-averaged mean money and mean prices of the kept months, grouped in
classes of near-equal eigenvalue mu, and each seed's monthly log revenue coordinate is
regressed on last month's log price and log money coordinates, class by class; the price
coefficient is measured against -s (1 - mu) (S1). The threshold: three readouts per run, (a) the
share of kept months in which some market has goods on sale but no spending, (b) the lag-1
autocorrelation of the log-price coordinate of the class with the smallest mu, (c) price sd over
mean; the onset of a graph is the smallest s at which the readout `ONSET_READOUT` crosses its
mark in at least three seeds, compared with 1 / (1 - mu_min) (S2; 0.9 / (1 - mu_min) for (b))
and ordered across graphs (S3). `threshold` refuses to run until the pilot's choice is written
into `ONSET_READOUT`; `pilot` runs regardless and records all three readouts.

Returns: on the ring of 32 the dial A_i = 1 + delta cos(2 pi i / L) is switched on before month 1
(after the burn-in) and stays on; sizes along that wave are means over the steady window (the
last 240 of 300 months), series by month run from month 0 (the last burn-in month), and the
flow-follows-returns regression uses the months before the window. Noise: the three random
graphs at five sizes, per run the variance split of log spending and log goods and the mean
square-root Herfindahl of spenders and of firms; slopes against log agents per (graph, seed).

Usage: uv run python -m experiments.transport.transport_c [--quick] [--only NAME ...] [--out results]
           [--seed 0] [--workers N]
By default every experiment runs except `threshold` while ONSET_READOUT is None (it would
refuse); `--only` names them explicitly.
"""

import argparse
import json
import math
import os
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

if __package__ in (None, ""):          # run as a file: make the `experiments` package importable
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from econostockes import granular as gr  # noqa: E402
from econostockes import swing as sw  # noqa: E402
from econostockes import transport as tr  # noqa: E402
from econostockes.economy import Economy, EconomyConfig  # noqa: E402
from econostockes.graph import build_graph  # noqa: E402
from econostockes.record import (CAPITALISTS, MIGRATION, SPENDING, UNEMPLOYED,  # noqa: E402
                                 WAGES)
from econostockes.transport import gap_in_se  # noqa: E402
from experiments.transport.transport import (_clean, _float, _per_market,  # noqa: E402
                                             _save, _series, _stat)
from experiments.common import log, nanmean  # noqa: E402

EXPERIMENTS = ("pilot", "swing", "threshold", "returns", "noise")

# The readout that defines the onset, chosen by the pilot's rule (spec 6.2) and written here
# before the main runs: "no_price" (a), "autocorr" (b) or "cv" (c). None: not chosen yet.
ONSET_READOUT: str | None = "no_price"  # chosen by the pilot, spec 6.2 (2026-12-11)
READOUTS = ("no_price", "autocorr", "cv")

MONTHS_PER_YEAR = 12
AGENTS_PER_MARKET, QUICK_AGENTS_PER_MARKET = 200, 20
BURN_IN_MONTHS, QUICK_BURN_IN_MONTHS = 60, 6           # discarded before anything is measured
QUICK_SEEDS, QUICK_MONTHS = 2, 24                      # quick: 24 months in all, 18 kept
DENSITY = 0.3                                          # of the random graphs (audit 4.1)

# (graph, markets, graph index); s 0.25, 0.5, 0.75; 10 seeds; 20 years kept
SWING_GRAPHS = [("ring", 16, 0), ("ring", 32, 0), ("torus", 36, 0), ("random", 10, 0),
                ("random", 10, 1), ("random", 10, 2), ("star", 10, 0), ("complete", 10, 0)]
SWING_S = (0.25, 0.5, 0.75)
SWING_SEEDS, SWING_YEARS = 10, 20
# (graph, markets, graph index); s 0.85 to 1.20 by 0.025; 5 seeds; 10 years kept
THRESHOLD_GRAPHS = [("ring", 16, 0), ("random", 10, 0), ("star", 10, 0), ("complete", 10, 0)]
THRESHOLD_S = tuple(round(0.85 + 0.025 * i, 3) for i in range(15))
THRESHOLD_SEEDS, THRESHOLD_YEARS = 5, 10
PILOT_SEED_INDEX = 99                                  # one seed, outside the main set
# Returns: ring of 32; (delta, L, s, mobility); 10 seeds; 300 months, the last 240 the window
RETURNS_MARKETS, RETURNS_SEEDS = 32, 10
RETURNS_SETTINGS = ([(0.2, length, s, 0.05) for length in (8, 16, 32)
                     for s in (0, 0.25, 0.5, 0.75)]
                    + [(0.1, 16, 0.5, 0.05), (0.4, 16, 0.5, 0.05),
                       (0.2, 16, 0, 0), (0.2, 16, 0.5, 0)])
RETURNS_MONTHS, RETURNS_WINDOW = 300, 240
QUICK_RETURNS_WINDOW = 12                             # quick: 18 months kept, the last 12
FLOW_KINDS = {"spending": SPENDING, "wages": WAGES, "movers": MIGRATION}
# The returns verdict's rows (spec 7, controller's ruling): all at delta 0.2, L 16.
VERDICT_ROWS = {"closed": (0.2, 16, 0, 0), "default": (0.2, 16, 0.5, 0.05),
                "shoppers": (0.2, 16, 0.5, 0), "movers": (0.2, 16, 0, 0.05)}
PROPORTION_DELTAS = (0.1, 0.2, 0.4)                   # at L 16, s 0.5, mobility 0.05
DIFFER_SE = 3
# Noise: the random graphs of the swing (10 markets, indices 0-2), agents in all, s 0.5,
# 5 seeds, 20 years kept
NOISE_GRAPH_INDICES, NOISE_MARKETS = (0, 1, 2), 10
NOISE_AGENTS, QUICK_NOISE_AGENTS = (500, 1000, 2000, 4000, 8000), (100, 200, 400, 800, 1600)
NOISE_S, NOISE_SEEDS, NOISE_YEARS = 0.5, 5, 20

CLASS_TOL, DROP_ABOVE = 0.01, 0.99                     # classes of patterns (spec 6.1)
S1_SE, S1_SHARE, S1_LIMIT = 3.0, 0.9, 0.75             # S1 and the swing verdict (spec 6.1, 7)
ONSET_SEEDS = 3                                        # seeds that must cross (of five)
NO_PRICE_MARK, AUTOCORR_MARK, CV_FACTOR = 0.01, -0.9, 2.0
ABOVE = {"no_price": True, "autocorr": False, "cv": True}   # the side of the mark that crosses
PREDICTION = {"no_price": 1.0, "autocorr": 0.9, "cv": 1.0}  # onset predicted at this / (1 - mu_min)
S2_TOL = 0.05

GENERATORS_NOTE = (
    "graph from default_rng([seed, 0, graph_index]): keyed by its graph index, not the seed "
    "index, so every seed and sensitivity of a setting, and every experiment, shares one graph "
    "(the random graph of index 0 is the same in swing, threshold and pilot; rings, the grid, "
    "the star and the complete graph draw nothing); economy from default_rng([seed, "
    "experiment_index + 1, setting_index, seed_index]), experiment_index the position in "
    "EXPERIMENTS and setting_index the (graph, sensitivity) setting's position in its experiment "
    "(+1 so that no economy key equals a graph key). The pilot's seed index is 99. Counting the "
    "goods on sale before clearing, setting the dial and recording spenders draw nothing.")


# ----- one run -------------------------------------------------------------------------------

@dataclass(frozen=True)
class Task:
    """One run. Months are counted from 1 after the burn-in, and `months` is the last of them.
    Returns runs carry the dial (delta, length) and the first month of the steady window."""

    experiment: str
    setting_index: int
    seed_index: int
    seed: int
    graph: str
    n_markets: int
    graph_index: int
    agents_per_market: int
    price_sensitivity: float
    burn_in: int
    months: int
    mobility: float = 0.05
    delta: float = 0.0
    length: int = 0
    steady_from: int = 1
    record_spenders: bool = False
    # Stage 4d (experiments/founders.py): the founder move and the dial's scale. With the
    # defaults a run is stage 4c's, bit for bit: the founder fields reach the config only when
    # founder_mobility is not 0, and the dial is multiplied by 1.0.
    founder_mobility: float = 0.0
    founder_window: int = 3
    founder_estimator: str = "sums"
    dial_scale: float = 1.0

    @property
    def key(self) -> tuple:
        return (self.experiment, self.setting_index, self.seed_index)

    @property
    def n_agents(self) -> int:
        return self.n_markets * self.agents_per_market

    @property
    def total_months(self) -> int:
        return self.burn_in + self.months

    @property
    def label(self) -> str:
        if self.experiment == "returns":
            return (f"returns delta {self.delta:g} L {self.length} s {self.price_sensitivity:g} "
                    f"mobility {self.mobility:g}")
        if self.experiment == "noise":
            return f"noise random #{self.graph_index} agents {self.n_agents}"
        return f"{self.experiment} {self.graph} {self.n_markets} s {self.price_sensitivity:g}"


def _graph(seed: int, graph: str, k: int, graph_index: int):
    return build_graph(k, graph, np.random.default_rng([seed, 0, graph_index]), density=DENSITY)


class _Run:
    """The economy of one run, stepped a month at a time, its total money checked every month.

    Readout (a) needs the units each market has on sale, which the record does not keep (it
    keeps units sold, and goods perish at clearing): they are counted, read-only, just before
    each month's clearing."""

    def __init__(self, task: Task):
        k = task.n_markets
        self.graph = _graph(task.seed, task.graph, k, task.graph_index)
        rng = np.random.default_rng([task.seed, EXPERIMENTS.index(task.experiment) + 1,
                                     task.setting_index, task.seed_index])
        founder = ({} if task.founder_mobility == 0 else
                   {"founder_mobility": task.founder_mobility,
                    "founder_return_window": task.founder_window,
                    "founder_return_estimator": task.founder_estimator})
        config = EconomyConfig(n_agents=task.n_agents, price_sensitivity=task.price_sensitivity,
                               mobility=task.mobility, record_spenders=task.record_spenders,
                               **founder)
        self.economy = economy = Economy(config, self.graph, rng)
        self.months = range(1 - task.burn_in, task.months + 1)    # month 1 follows the burn-in
        self.total_money = economy.total_money()
        self.on_sale = np.zeros(k, dtype=np.int64)
        clear = economy._clear_markets

        def counted_clear():
            on_sale = np.zeros(k, dtype=np.int64)
            for owner, units in economy.goods.items():
                on_sale[economy.home[owner]] += units
            self.on_sale = on_sale
            clear()

        economy._clear_markets = counted_clear

    def step(self):
        record = self.economy.step_month()
        if record.total_money != self.total_money:
            raise RuntimeError(f"total money changed from {self.total_money} to "
                               f"{record.total_money} in month {record.month}")
        return record


def _log_positive(values) -> np.ndarray:
    """log of values; nan where a value is not above 0 (no numpy warning)."""
    values = np.asarray(values, dtype=float)
    out = np.full(values.shape, np.nan)
    np.log(values, out=out, where=values > 0)
    return out


def _price_run(task: Task, run: _Run) -> dict:
    """The kept months' series, (T, K) each: log price (the price shoppers see, a market's last
    price, kept through a month without clearing), log revenue (price x units sold, which is the
    market's spending, R2; nan in a month with no revenue) and log money (of the market's
    residents). Readouts (a) and (c), and the means the patterns are built from."""
    price, log_revenue, money = [], [], []
    no_price = 0
    for month in run.months:
        record = run.step()
        if month < 1:
            continue
        price.append(run.economy.last_price.copy())
        log_revenue.append(_log_positive(record.price * record.goods_sold))
        money.append(record.node_money.astype(float))
        no_price += bool(np.any((run.on_sale > 0) & ~(record.price > 0)))   # goods, no spending
    price, money, log_revenue = np.array(price), np.array(money), np.array(log_revenue)
    months = price.shape[0]
    return {"log_price": np.log(price), "log_revenue": log_revenue,
            "log_money": _log_positive(money),
            "mean_price": price.mean(axis=0), "mean_money": money.mean(axis=0),
            "no_price": no_price / months,
            "cv": float(np.mean(price.std(axis=0) / price.mean(axis=0))),
            "months_without_revenue": int(np.any(~np.isfinite(log_revenue), axis=1).sum())}


def _dial(delta: float, length: int, k: int) -> np.ndarray:
    """A_i = 1 + delta cos(2 pi i / length), i = 0 .. k - 1."""
    return 1.0 + delta * tr.cosine_pattern(np.arange(k), length)


# The coin return (spec 6.3) counts as capitalists the earners of the window's revenue: every
# agent, since only an agent who headed a firm has revenue or wages paid. An owner whose firm
# ended during a month is no longer of class CAPITALISTS at month end but earned that month's
# revenue as a capitalist (in a run about a tenth of a month's revenue), and with every earner
# counted a market's revenue equals the coins spent there (R2). The headline and the verdict's
# return pattern use this; `coin_return_month_end_class` (class at month end) is kept as a check.
COIN_RETURN_CAPITALISTS_ONLY = False


def _owner_sums(record, k: int) -> tuple:
    """Per market, the month's revenue and wages paid summed over every agent living there (the
    owners: no one else has any), for R2 and profit per capitalist."""
    home = record.agent_home
    return (np.bincount(home, weights=record.agent_revenue, minlength=k),
            np.bincount(home, weights=record.agent_wages_paid, minlength=k))


def _window_coin_return(months: list, k: int, capitalists_only: bool) -> np.ndarray:
    """`transport.coin_return` over several months: `months` holds each month's per-agent
    (home, class, revenue, wages paid), each entry booked at that month's home and class."""
    home, cls, revenue, wages = (np.concatenate(part) for part in zip(*months))
    return tr.coin_return(home, cls, revenue, wages, k, capitalists_only=capitalists_only)


def _relative(values) -> np.ndarray:
    """values over their mean over markets, minus 1; nan if that mean is not above 0."""
    return _per_market(values, nanmean(values)) - 1.0


# The per-market stocks averaged over the steady window; relative ones are taken relative to
# their mean over markets after averaging (see `_returns_run`).
WINDOW_STOCKS = ("money_per_resident", "residents", "employers", "unemployed_share",
                 "goods_sold", "log_price", "revenue")
ABSOLUTE = ("unemployed_share", "log_price")


def _returns_run(task: Task, run: _Run) -> dict:
    """The dial switched on before month 1. Series from month 0: x (money pattern size relative
    to the mean money of a market), the return pattern (the month's coin return per market,
    absolute) and the net inflow pattern by kind (coins received minus sent over the mean money
    of a market). Over the steady window: every size of spec 6.3, the net flow per edge by kind,
    R2 (owners' revenue at a market equals the coins spent there, every month)."""
    k, graph = task.n_markets, run.graph
    c = tr.cosine_pattern(np.arange(k), task.length)
    m = run.total_money / k
    dial = task.dial_scale * _dial(task.delta, task.length, k)
    x, r = [], []
    net = {kind: [] for kind in FLOW_KINDS}
    stocks = {name: [] for name in WINDOW_STOCKS}
    money = []
    edges = {kind: [] for kind in FLOW_KINDS}
    rev_sum, wag_sum, caps_sum = np.zeros(k), np.zeros(k), np.zeros(k)
    owners = []                         # the window's per-agent (home, class, revenue, wages)
    no_goods = r2_off = 0
    r2_gap = 0.0
    for month in run.months:
        if month == 1:
            run.economy.set_market_productivity(dial)
        record = run.step()
        if month < 0:
            continue
        revenue, wages = _owner_sums(record, k)
        month_owners = (record.agent_home, record.agent_class, record.agent_revenue,
                        record.agent_wages_paid)
        x.append(tr.pattern_size(record.node_money / m - 1.0, c))
        r.append(tr.pattern_size(_window_coin_return(
            [month_owners], k, COIN_RETURN_CAPITALISTS_ONLY), c))
        for kind, f in FLOW_KINDS.items():
            flow = record.flows[f].astype(float)
            net[kind].append(tr.pattern_size((flow.sum(axis=0) - flow.sum(axis=1)) / m, c))
        if month < 1:
            continue
        no_goods += bool(np.any(run.on_sale == 0))
        gap = np.abs(revenue - record.spent)
        r2_off += bool(gap.max() > 0)
        r2_gap = max(r2_gap, float(gap.max()))
        if month < task.steady_from:
            continue
        counts = record.class_counts
        residents = counts.sum(axis=1)
        money.append(record.node_money.astype(float))
        stocks["money_per_resident"].append(_per_market(record.node_money, residents))
        stocks["residents"].append(residents.astype(float))
        stocks["employers"].append(counts[:, CAPITALISTS].astype(float))
        stocks["unemployed_share"].append(_per_market(counts[:, UNEMPLOYED], residents))
        stocks["goods_sold"].append(record.goods_sold.astype(float))
        stocks["log_price"].append(np.log(run.economy.last_price))
        stocks["revenue"].append(record.spent.astype(float))
        rev_sum += revenue
        wag_sum += wages
        owners.append(month_owners)
        caps_sum += counts[:, CAPITALISTS]
        for kind, f in FLOW_KINDS.items():
            edges[kind].append(tr.edge_net(record.flows[f], graph.edges) / m)
    window = slice(task.steady_from, None)        # series index t is month t
    sizes = {"money": tr.pattern_size(np.mean(money, axis=0) / m - 1.0, c)}
    for name, values in stocks.items():
        mean = nanmean(np.array(values), axis=0)
        sizes[name] = tr.pattern_size(mean if name in ABSOLUTE else _relative(mean), c)
    sizes["coin_return"] = tr.pattern_size(
        _window_coin_return(owners, k, COIN_RETURN_CAPITALISTS_ONLY), c)
    sizes["coin_return_month_end_class"] = tr.pattern_size(
        _window_coin_return(owners, k, capitalists_only=True), c)
    sizes["profit_per_capitalist"] = tr.pattern_size(
        _relative(_per_market(rev_sum - wag_sum, caps_sum)), c)
    for kind in FLOW_KINDS:
        sizes[f"net_flow_{kind}"] = float(np.mean(net[kind][window]))
    accounts = run.economy.dial_accounts()
    expected = float(accounts["expected"].sum())
    flow_from = task.steady_from - 1                 # the months before the window
    return {"sizes": sizes, "x": x, "return_pattern": r, "net_flow_pattern": net,
            "net_edge_flow": {kind: np.mean(v, axis=0).tolist() for kind, v in edges.items()},
            "flow_follows_returns": _flow_follows(x, r, flow_from),
            "dial": {"units_over_expected": float(accounts["units"].sum()) / expected,
                     "dropped_over_expected": float(accounts["dropped"].sum()) / expected,
                     "units_over_expected_by_market":
                         _per_market(accounts["units"], accounts["expected"]).tolist()},
            "months_without_goods": no_goods, "r2_months_off": r2_off, "r2_largest_gap": r2_gap}


def _flow_follows(x, r, months: int) -> dict:
    """Spec 6.3's readout for one seed: OLS with an intercept of the change in x from month t - 1
    to t on last month's return pattern and x, over t = 1 .. `months`; `x` and `r` are series
    from month 0. A month whose change in x, last month's return pattern or last month's x is not
    finite is skipped; `months_used` counts the rest. nan with fewer than 3 months used or when
    the regressors do not vary independently."""
    x = np.asarray(x, dtype=float)[:months + 1]
    r = np.asarray(r, dtype=float)[:months + 1]
    y = np.diff(x)
    lagged = np.column_stack([r[:-1], x[:-1]])
    ok = np.isfinite(y) & np.isfinite(lagged).all(axis=1)
    y, lagged = y[ok], lagged[ok]
    out = {"return": math.nan, "x": math.nan, "months_used": int(ok.sum())}
    if y.size < 3:
        return out
    centred = lagged - lagged.mean(axis=0)
    if np.linalg.matrix_rank(centred) < 2:
        return out
    coef = np.linalg.lstsq(centred, y - y.mean(), rcond=None)[0]
    return {**out, "return": float(coef[0]), "x": float(coef[1])}


def _goods_hhi(firm_sold, agent_home, k: int) -> np.ndarray:
    """H_G per market: the Herfindahl of the firms' units sold, each firm at its owner's home;
    nan for a market where nothing was sold."""
    firm_sold = np.asarray(firm_sold)
    sellers = np.flatnonzero(firm_sold > 0)
    home = np.asarray(agent_home)[sellers]
    shares = []
    for i in range(k):
        sold = firm_sold[sellers[home == i]].astype(float)
        shares.append(sold / sold.sum() if sold.size else sold)
    return gr.herfindahl(shares)


def _noise_run(task: Task, run: _Run) -> dict:
    """Per market and kept month: log S (coins spent there, `spent`), log G (units sold), H_S
    (`spender_hhi`) and H_G; the variance split, sd of each side, mean sqrt H of each."""
    k = task.n_markets
    log_s, log_g, hs, hg = [], [], [], []
    for month in run.months:
        record = run.step()
        if month < 1:
            continue
        log_s.append(_log_positive(record.spent))
        log_g.append(_log_positive(record.goods_sold))
        hs.append(record.spender_hhi)
        hg.append(_goods_hhi(record.firm_sold, record.agent_home, k))
    log_s, log_g = np.array(log_s), np.array(log_g)
    split = gr.variance_split(log_s, log_g)
    return {**split, "sd_s": math.sqrt(split["var_s"]), "sd_g": math.sqrt(split["var_g"]),
            "sqrt_hs": nanmean(np.sqrt(np.array(hs, dtype=float))),
            "sqrt_hg": nanmean(np.sqrt(np.array(hg, dtype=float))),
            "market_months": int((np.isfinite(log_s) & np.isfinite(log_g)).sum())}


RUNNERS = {"pilot": _price_run, "swing": _price_run, "threshold": _price_run,
           "returns": _returns_run, "noise": _noise_run}


def _run_one(task: Task) -> dict:
    started = time.perf_counter()
    out = RUNNERS[task.experiment](task, _Run(task))
    out["seconds"] = time.perf_counter() - started
    return out


# ----- measures on the runs of a setting ------------------------------------------------------

def _dev(series: np.ndarray) -> np.ndarray:
    """(T, K) deviations from each market's mean over the kept months in which it is finite
    (a month with no revenue at a market stays nan, and its lag pairs are dropped)."""
    return series - nanmean(series, axis=0)


def _means(runs: list) -> dict:
    """The mean money and mean price of each market over the kept months, averaged over the runs
    (seeds): what the patterns are built from, stored in the row so mu can be re-derived."""
    return {"mean_money": np.mean([r["mean_money"] for r in runs], axis=0).tolist(),
            "mean_price": np.mean([r["mean_price"] for r in runs], axis=0).tolist()}


def _classes(graph, means: dict, s: float) -> list:
    """The pattern classes of a setting (spec 6.1): QP from S_i, the mean money of market i, and
    its mean price (`_means`), at sensitivity s."""
    price = np.asarray(means["mean_price"])
    return sw.pattern_classes(sw.choice_matrix(graph.neighbors, price, s),
                              np.asarray(means["mean_money"]), CLASS_TOL, DROP_ABOVE)


def _multiplier(run: dict, patterns) -> float:
    """One seed's swing multiplier for a class; nan only when the regression is singular.

    The rule for months with an undefined log (no revenue at a market, or a market without
    money): every lag pair (t - 1, t) in which some market is not finite in log price, log
    revenue or log money at t - 1 or t is dropped from the regression (`_dropped` counts them,
    stored per seed), rather than dropping the whole seed."""
    # money_dev: the log-money deviation from each market's mean, like price and revenue.
    return sw.class_multiplier(_dev(run["log_price"]), _dev(run["log_revenue"]),
                               _dev(run["log_money"]), patterns, drop_nonfinite=True)


def _dropped(run: dict) -> int:
    """The lag pairs `_multiplier` drops for this seed (the same for every class)."""
    return sw.dropped_pairs(run["log_price"], run["log_revenue"], run["log_money"])


def _lag1(x) -> float:
    """Lag-1 autocorrelation of the columns of x (T, m), pooled over the columns; nan when x
    does not vary."""
    x = np.asarray(x, dtype=float)
    a, b = x[:-1].ravel(), x[1:].ravel()
    a, b = a - a.mean(), b - b.mean()
    den = math.sqrt(float((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 0 else math.nan


def _readouts(runs: list, smallest) -> dict:
    """Per seed: (a), (b) on the patterns `smallest` (of the class with the smallest mu), (c)."""
    return {"no_price": [r["no_price"] for r in runs],
            "autocorr": [_lag1(_dev(r["log_price"]) @ smallest.T) for r in runs],
            "cv": [r["cv"] for r in runs]}


def _by_seed(values) -> dict:
    return {"mean": nanmean(values), "by_seed": list(values)}


# ----- task lists ----------------------------------------------------------------------------

def _sizes(quick: bool) -> dict:
    if quick:
        return {"agents_per_market": QUICK_AGENTS_PER_MARKET,
                "burn_in_months": QUICK_BURN_IN_MONTHS}
    return {"agents_per_market": AGENTS_PER_MARKET, "burn_in_months": BURN_IN_MONTHS}


def _plan(seed: int, quick: bool, only) -> dict:
    """Per experiment: its settings and, for each row, the row's fixed fields and its tasks."""
    sizes = _sizes(quick)
    agents, burn = sizes["agents_per_market"], sizes["burn_in_months"]
    plans: dict = {}

    def kept(years: int) -> int:
        return QUICK_MONTHS - burn if quick else years * MONTHS_PER_YEAR

    def seeds(n: int) -> range:
        return range(QUICK_SEEDS if quick else n)

    if "swing" in only:
        months, rows, i = kept(SWING_YEARS), [], 0
        for graph, k, gi in SWING_GRAPHS:
            for s in SWING_S:
                head = {"graph": graph, "n_markets": k, "graph_index": gi,
                        "price_sensitivity": s, "n_seeds": len(seeds(SWING_SEEDS)),
                        "months": months}
                rows.append((head, [Task("swing", i, j, seed, graph, k, gi, agents, s, burn,
                                         months) for j in seeds(SWING_SEEDS)]))
                i += 1
        plans["swing"] = {"settings": {**sizes, "months": months}, "rows": rows}

    for experiment in ("pilot", "threshold"):
        if experiment not in only:
            continue
        months = kept(THRESHOLD_YEARS)
        indices = [PILOT_SEED_INDEX] if experiment == "pilot" else seeds(THRESHOLD_SEEDS)
        rows = []
        for g, (graph, k, gi) in enumerate(THRESHOLD_GRAPHS):
            head = {"graph": graph, "n_markets": k, "graph_index": gi,
                    "sensitivities": list(THRESHOLD_S), "n_seeds": len(indices),
                    "months": months}
            tasks = [Task(experiment, g * len(THRESHOLD_S) + i, j, seed, graph, k, gi, agents,
                          s, burn, months)
                     for i, s in enumerate(THRESHOLD_S) for j in indices]  # by s, then seed
            rows.append((head, tasks))
        settings = {**sizes, "months": months, "onset_seeds": ONSET_SEEDS,
                    "onset_readout": ONSET_READOUT if experiment == "threshold" else None}
        plans[experiment] = {"settings": settings, "rows": rows}

    if "returns" in only:
        months = QUICK_MONTHS - burn if quick else RETURNS_MONTHS
        steady_from = months - (QUICK_RETURNS_WINDOW if quick else RETURNS_WINDOW) + 1
        k, rows = RETURNS_MARKETS, []
        for i, (delta, length, s, mobility) in enumerate(RETURNS_SETTINGS):
            head = {"graph": "ring", "n_markets": k, "graph_index": 0, "delta": delta,
                    "length": length, "price_sensitivity": s, "mobility": mobility,
                    "n_seeds": len(seeds(RETURNS_SEEDS)), "months": months}
            rows.append((head, [Task("returns", i, j, seed, "ring", k, 0, agents, s, burn,
                                     months, mobility=mobility, delta=delta, length=length,
                                     steady_from=steady_from, record_spenders=True)
                                for j in seeds(RETURNS_SEEDS)]))
        settings = {**sizes, "months": months, "steady_from": steady_from,
                    "coin_return": "headline and verdict: every earner of the revenue (owners "
                                   "whose firm ended in the month included), transport."
                                   "coin_return(capitalists_only=False); sizes."
                                   "coin_return_month_end_class: class CAPITALISTS at month "
                                   "end only, a check",
                    "flow_follows_returns_months": steady_from - 1,
                    "series": "index t is month t; month 0 is the last burn-in month, before "
                              "the dial is switched on"}
        plans["returns"] = {"settings": settings, "rows": rows}

    if "noise" in only:
        months, k, rows = kept(NOISE_YEARS), NOISE_MARKETS, []
        n_seeds = len(seeds(NOISE_SEEDS))
        for a, n_agents in enumerate(QUICK_NOISE_AGENTS if quick else NOISE_AGENTS):
            head = {"graph": "random", "n_markets": k, "n_agents": n_agents,
                    "graph_indices": list(NOISE_GRAPH_INDICES), "price_sensitivity": NOISE_S,
                    "n_seeds": n_seeds, "months": months}
            tasks = [Task("noise", a * len(NOISE_GRAPH_INDICES) + g, j, seed, "random", k, gi,
                          n_agents // k, NOISE_S, burn, months, record_spenders=True)
                     for g, gi in enumerate(NOISE_GRAPH_INDICES) for j in seeds(NOISE_SEEDS)]
            rows.append((head, tasks))                            # by graph, then seed
        settings = {"burn_in_months": burn, "months": months,
                    "agents": list(QUICK_NOISE_AGENTS if quick else NOISE_AGENTS)}
        plans["noise"] = {"settings": settings, "rows": rows}
    return plans


# ----- rows ----------------------------------------------------------------------------------

def _swing_row(head: dict, runs: list, settings: dict, seed: int) -> dict:
    s = head["price_sensitivity"]
    graph = _graph(seed, head["graph"], head["n_markets"], head["graph_index"])
    means = _means(runs)
    classes = _classes(graph, means, s)
    out = []
    for c in classes:
        mu = c["mu"]
        m = [_multiplier(r, c["patterns"]) for r in runs]
        ok = [v for v in m if math.isfinite(v)]
        stat = _stat(ok)
        predicted = -s * (1.0 - mu)
        out.append({
            "mu": mu, "n_patterns": len(c["patterns"]), "s_one_minus_mu": s * (1.0 - mu),
            "tested": s * (1.0 - mu) <= S1_LIMIT, "predicted": predicted,
            "multiplier_by_seed": m, "n_nan": len(m) - len(ok),
            "mean": stat["mean"], "sd": stat["sd"],
            "se": stat["sd"] / math.sqrt(len(ok)) if len(ok) >= 2 else math.nan,
            "gap_in_se": gap_in_se(ok, [predicted] * len(ok), paired=True),
            "passes": sw.s1_class_passes(ok, s, [mu] * len(ok), S1_SE) if ok else False})
    readouts = _readouts(runs, classes[0]["patterns"])
    return {**head, **means, "classes": out,
            "readouts": {name: _by_seed(v) for name, v in readouts.items()},
            "months_without_revenue_by_seed": [r["months_without_revenue"] for r in runs],
            "dropped_pairs_by_seed": [_dropped(r) for r in runs]}


def _s1(rows: list) -> dict:
    """S1 pooled over every class of every graph and sensitivity; the 90% counts the classes
    with s (1 - mu) <= 0.75 (spec 6.1)."""
    tested = [c for r in rows for c in r["classes"] if c["tested"]]
    passed = sum(bool(c["passes"]) for c in tested)
    gaps = [c["mean"] - c["predicted"] for c in tested if math.isfinite(c["mean"])]
    return {"n_classes": sum(len(r["classes"]) for r in rows), "n_tested": len(tested),
            "n_passed": passed, "share": passed / len(tested) if tested else math.nan,
            "passes": bool(tested) and passed / len(tested) >= S1_SHARE,
            "n_nan_seeds": sum(c["n_nan"] for c in tested),
            "dropped_pairs": sum(sum(r["dropped_pairs_by_seed"]) for r in rows),
            "measured_minus_rule": {k: v for k, v in _stat(gaps).items() if k != "values"}}


def _onset_row(head: dict, runs: list, settings: dict, seed: int) -> dict:
    """A graph over the threshold grid: patterns from its runs at the lowest s (0.85), whose
    seed-averaged mean money and prices the row keeps, the three readouts per s and seed, each
    readout's onset and its S2."""
    grid, n = head["sensitivities"], head["n_seeds"]
    by_s = [runs[i * n:(i + 1) * n] for i in range(len(grid))]
    graph = _graph(seed, head["graph"], head["n_markets"], head["graph_index"])
    means = _means(by_s[0])
    classes = _classes(graph, means, grid[0])
    mu_min = classes[0]["mu"]
    values = [_readouts(group, classes[0]["patterns"]) for group in by_s]
    marks = {"no_price": NO_PRICE_MARK, "autocorr": AUTOCORR_MARK,
             "cv": CV_FACTOR * nanmean(values[0]["cv"])}
    min_seeds = min(ONSET_SEEDS, n)
    onsets, s2, predicted = {}, {}, {}
    for name in READOUTS:
        found = sw.onset({s: v[name] for s, v in zip(grid, values)}, marks[name], ABOVE[name],
                         min_seeds)
        predicted[name] = PREDICTION[name] / (1.0 - mu_min)
        onsets[name] = {"s": found[0], "note": found[1]}
        s2[name] = sw.s2_passes(found, predicted[name], (grid[0], grid[-1]), S2_TOL)
    row = {**head, **means, "mu_min": mu_min, "classes_mu": [c["mu"] for c in classes],
           "n_smallest_patterns": len(classes[0]["patterns"]), "marks": marks,
           "min_seeds": min_seeds, "predicted": predicted, "onsets": onsets,
           "s2_by_readout": s2,
           "by_s": [{"s": s, "readouts": {name: _by_seed(v[name]) for name in READOUTS},
                     "months_without_revenue_by_seed": [r["months_without_revenue"]
                                                        for r in group]}
                    for s, v, group in zip(grid, values, by_s)]}
    chosen = settings["onset_readout"]
    if chosen is not None:
        row["onset"], row["s2"] = onsets[chosen], s2[chosen]
    return row


def _suggested_readout(rows: list) -> dict:
    """The pilot's rule (spec 6.2): (a) if it crosses its mark inside the grid on every graph,
    else (b) if it does, else (c). Crossing inside the grid: crossed at some s of the grid,
    0.85 included (an onset "0.85 or below" is a crossing; only "above 1.20" is not), as spec
    6.2 treats "0.85 or below" as a reportable onset."""
    inside = {name: {f"{r['graph']} {r['n_markets']}": r["onsets"][name]["note"] != "above"
                     for r in rows} for name in READOUTS}
    choice = next((name for name in READOUTS[:2] if all(inside[name].values())), READOUTS[2])
    return {"crosses_inside_grid": inside, "suggested_readout": choice}


def _s3(rows: list) -> str:
    onsets = {r["graph"]: (r["onset"]["s"], r["onset"]["note"]) for r in rows
              if r["graph"] in ("star", "ring", "complete")}
    return sw.s3_order(onsets, (THRESHOLD_S[0], THRESHOLD_S[-1]))


def _spread(values) -> dict:
    """Over seeds: mean, sample sd and standard error of the finite values, the mean in standard
    errors from 0 (`gap_in_se` against 0, paired; nan with a nan seed), and every seed's value."""
    stat = _stat(values)
    n = sum(math.isfinite(v) for v in stat["values"])
    return {"mean": stat["mean"], "sd": stat["sd"],
            "se": stat["sd"] / math.sqrt(n) if n >= 2 else math.nan,
            "in_se": gap_in_se(stat["values"], [0.0] * len(stat["values"]), paired=True),
            "by_seed": stat["values"]}


def _with_seeds(paths: list) -> dict:
    """A series by month: mean and sd over seeds (`_series`), and each seed's."""
    paths = [[float(v) for v in p] for p in paths]
    return {**_series(paths), "by_seed": paths}


def _returns_row(head: dict, runs: list, settings: dict, seed: int) -> dict:
    """A returns setting: each size over seeds (`sizes["money"]` is x, `sizes["coin_return"]` the
    return pattern), x / delta, the net flow per edge, the series, the flow-follows-returns
    readout, the dial's accounts (R5), months with a market without goods, and R2."""
    sizes = {name: _spread([r["sizes"][name] for r in runs]) for name in runs[0]["sizes"]}
    by_market = [r["dial"]["units_over_expected_by_market"] for r in runs]
    return {
        **head, "sizes": sizes,
        "x_over_delta": _spread([r["sizes"]["money"] / head["delta"] for r in runs]),
        "net_edge_flow": {kind: {"mean": np.mean([r["net_edge_flow"][kind] for r in runs],
                                                 axis=0).tolist(),
                                 "by_seed": [r["net_edge_flow"][kind] for r in runs]}
                          for kind in FLOW_KINDS},
        "series": {"x": _with_seeds([r["x"] for r in runs]),
                   "return_pattern": _with_seeds([r["return_pattern"] for r in runs]),
                   "net_flow_pattern": {kind: _with_seeds([r["net_flow_pattern"][kind]
                                                           for r in runs])
                                        for kind in FLOW_KINDS}},
        "flow_follows_returns": {
            **{name: _spread([r["flow_follows_returns"][name] for r in runs])
               for name in ("return", "x")},
            "months_used_by_seed": [r["flow_follows_returns"]["months_used"] for r in runs]},
        "dial": {"units_over_expected": _by_seed([r["dial"]["units_over_expected"]
                                                  for r in runs]),
                 "dropped_over_expected": _by_seed([r["dial"]["dropped_over_expected"]
                                                    for r in runs]),
                 "units_over_expected_by_market": {
                     "mean": nanmean(np.array(by_market), axis=0).tolist(),
                     "by_seed": by_market}},
        "months_without_goods_by_seed": [r["months_without_goods"] for r in runs],
        "r2_months_off_by_seed": [r["r2_months_off"] for r in runs],
        "r2_largest_gap_by_seed": [r["r2_largest_gap"] for r in runs]}


NOISE_PARTS = ("var_s", "var_g", "cov", "var_p", "g_share", "sd_s", "sd_g", "sqrt_hs",
               "sqrt_hg", "market_months")
NOISE_SLOPES = ("sd_s", "sd_g", "sqrt_hs", "sqrt_hg")


def _noise_row(head: dict, runs: list, settings: dict, seed: int) -> dict:
    """A size: every run's parts, by graph then seed (`by_run`); g = the mean of the runs'
    g_share (nan if any is nan); the covariance's share of var(log p), -2 cov / var_p."""
    n = head["n_seeds"]
    by_run = {"graph_index": [gi for gi in head["graph_indices"] for _ in range(n)],
              "seed_index": [j for _ in head["graph_indices"] for j in range(n)]}
    by_run.update({part: [r[part] for r in runs] for part in NOISE_PARTS})
    by_run["cov_share"] = [-2 * r["cov"] / r["var_p"] if r["var_p"] > 0 else math.nan
                           for r in runs]
    return {**head, "by_run": by_run, "g_share": float(np.mean(by_run["g_share"])),
            "means": {part: nanmean(by_run[part]) for part in (*NOISE_PARTS, "cov_share")}}


def _noise_slopes(rows: list) -> dict:
    """Per (graph, seed) pair, in the rows' run order: the slope of log value against log agents
    over the sizes, for sd(log S), sd(log G), sqrt H_S and sqrt H_G."""
    agents = [r["n_agents"] for r in rows]
    n_runs = len(rows[0]["by_run"]["g_share"])
    out = {}
    for name in NOISE_SLOPES:
        values = [gr.log_slope(agents, [r["by_run"][name][j] for r in rows])
                  for j in range(n_runs)]
        stat = _stat(values)
        out[name] = {"mean": stat["mean"], "sd": stat["sd"], "by_run": stat["values"]}
    return out


ROWS = {"pilot": _onset_row, "swing": _swing_row, "threshold": _onset_row,
        "returns": _returns_row, "noise": _noise_row}


def _returns_at(rows: list, key: tuple) -> dict:
    found = [r for r in rows
             if (r["delta"], r["length"], r["price_sensitivity"], r["mobility"]) == key]
    if len(found) != 1:
        raise ValueError(f"expected one returns row at {key}, found {len(found)}")
    return found[0]


def read_returns(returns: dict) -> dict:
    """The returns verdict of spec 7 (`transport.read_returns_verdict` on x per seed of the four
    rows in `VERDICT_ROWS` and the default's return pattern), with the proportion check (x /
    delta at delta 0.1, 0.2, 0.4 agree pairwise within three standard errors, unpaired) and the
    default's flow-follows-returns readout beside it."""
    rows = returns["rows"]
    picked = {name: _returns_at(rows, key) for name, key in VERDICT_ROWS.items()}
    inputs = {name: {"x": row["sizes"]["money"]["by_seed"]} for name, row in picked.items()}
    inputs["default"]["return_pattern"] = picked["default"]["sizes"]["coin_return"]["by_seed"]
    out = tr.read_returns_verdict(inputs)
    ratios = {d: _returns_at(rows, (d, 16, 0.5, 0.05))["x_over_delta"]
              for d in PROPORTION_DELTAS}
    pairs = {f"{a:g} vs {b:g}": gap_in_se(ratios[a]["by_seed"], ratios[b]["by_seed"],
                                          paired=False)
             for i, a in enumerate(PROPORTION_DELTAS) for b in PROPORTION_DELTAS[i + 1:]}
    flow = picked["default"]["flow_follows_returns"]
    out.update({
        "rows": {name: {"delta": k[0], "length": k[1], "price_sensitivity": k[2],
                        "mobility": k[3]} for name, k in VERDICT_ROWS.items()},
        "proportion": {"x_over_delta": {f"{d:g}": ratios[d]["mean"] for d in PROPORTION_DELTAS},
                       "pairs_in_se": pairs,
                       "proportional": all(math.isfinite(g) and abs(g) <= DIFFER_SE
                                           for g in pairs.values())},
        "flow_follows_returns": {"return": flow["return"]["mean"],
                                 "return_in_se": flow["return"]["in_se"],
                                 "x": flow["x"]["mean"], "x_in_se": flow["x"]["in_se"],
                                 "months_used_by_seed": flow["months_used_by_seed"],
                                 "follows": flow["return"]["in_se"] > DIFFER_SE}})
    return out


def read_noise(noise: dict) -> dict:
    """The noise verdict of spec 7 (`granular.read_noise_verdict`), with g and the covariance's
    share of var(log p) per size beside it."""
    rows, slopes = noise["rows"], noise["slopes"]
    out = gr.read_noise_verdict([r["g_share"] for r in rows],
                                *(slopes[name]["by_run"] for name in NOISE_SLOPES))
    out.update({"agents": [r["n_agents"] for r in rows],
                "g_shares": [r["g_share"] for r in rows],
                "cov_shares": [r["means"]["cov_share"] for r in rows]})
    return out


def read_swing_s1(swing: dict) -> dict:
    """The swing's part that needs no threshold: S1; S2 and S3 not run, no verdict read."""
    return {"s1": swing["s1"]["passes"], "s2": "not run", "s3": "not run", "name": None,
            "note": "threshold not run: S2 and S3 are not measured and the swing verdict is "
                    "not read"}


def read_verdict(swing: dict, threshold: dict) -> dict:
    """The swing verdict of spec 7 from the stored swing and threshold experiments."""
    class_rows = [{"s": r["price_sensitivity"], "mu": c["mu"], "passes": c["passes"]}
                  for r in swing["rows"] for c in r["classes"]]
    s2 = {f"{r['graph']} {r['n_markets']}": bool(r["s2"]) for r in threshold["rows"]}
    s3 = threshold["s3"]
    return {"s1": swing["s1"]["passes"], "s2": s2, "s3": s3,
            "name": sw.read_swing_verdict(class_rows, s2, s3, S1_SHARE, S1_LIMIT)}


# ----- driver --------------------------------------------------------------------------------

def _default_only() -> tuple:
    """Every experiment, except `threshold` while ONSET_READOUT is None (it would refuse)."""
    return tuple(e for e in EXPERIMENTS if e != "threshold" or ONSET_READOUT is not None)


def run_transport_c(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0,
                    workers: int | None = None, only=None) -> dict:
    """Run the experiments in `only`; write `transport_c.json`, `transport_c_timing.json` and
    the figures (prefix `16-`), and return what `transport_c.json` holds.

    `workers` processes run in parallel (default: the number of CPUs); results do not depend on
    it. `only` None means `_default_only()`. `threshold` raises while `ONSET_READOUT` is None.
    `result["verdicts"]` holds "swing" when `swing` ran (S1 only unless `threshold` ran too),
    "returns" and "noise" when those ran. An undefined value is None in the file and the result.
    """
    if only is None:
        only = _default_only()
    unknown = set(only) - set(EXPERIMENTS)
    if unknown:
        raise ValueError(f"only must name experiments from {EXPERIMENTS}, got {sorted(unknown)}")
    if "threshold" in only and ONSET_READOUT is None:
        raise RuntimeError("threshold needs ONSET_READOUT: run the pilot, apply its rule "
                           "(spec 6.2) and write the choice into ONSET_READOUT first")
    if "threshold" in only and ONSET_READOUT not in READOUTS:
        raise ValueError(f"ONSET_READOUT must be one of {READOUTS}, got {ONSET_READOUT!r}")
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
        log(f"  [{done + 1}/{len(tasks)}] {t.label} seed {t.seed_index}: {out['seconds']:.1f} s "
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
            "rows": [ROWS[e](head, [outs[t.key] for t in row_tasks], settings, seed)
                     for head, row_tasks in plans[e]["rows"]]}
    if "swing" in result:
        result["swing"]["s1"] = _s1(result["swing"]["rows"])
    if "pilot" in result:
        result["pilot"].update(_suggested_readout(result["pilot"]["rows"]))
    if "threshold" in result:
        result["threshold"]["s3"] = _s3(result["threshold"]["rows"])
    if "noise" in result:
        result["noise"]["slopes"] = _noise_slopes(result["noise"]["rows"])
    verdicts: dict = {}
    if "swing" in result:
        verdicts["swing"] = (read_verdict(result["swing"], result["threshold"])
                             if "threshold" in result else read_swing_s1(result["swing"]))
    if "returns" in result:
        verdicts["returns"] = read_returns(result["returns"])
    if "noise" in result:
        verdicts["noise"] = read_noise(result["noise"])
    if verdicts:
        result["verdicts"] = verdicts
    undefined: list = []
    result = json.loads(json.dumps(_clean(result, undefined)))
    if undefined:
        log(f"note: {len(undefined)} undefined values recorded as null, e.g. {undefined[:3]}")
    (out_dir / "transport_c.json").write_text(json.dumps(result, indent=1))
    timing = {"wall_seconds": wall, "workers": workers, "n_runs": len(tasks),
              "runs": [{"experiment": t.experiment, "setting_index": t.setting_index,
                        "seed_index": t.seed_index, "graph": t.graph, "n_markets": t.n_markets,
                        "price_sensitivity": t.price_sensitivity, "mobility": t.mobility,
                        "delta": t.delta, "length": t.length, "n_agents": t.n_agents,
                        "months": t.total_months, "seconds": out["seconds"]}
                       for t, out in zip(tasks, results)]}
    (out_dir / "transport_c_timing.json").write_text(json.dumps(timing, indent=1))
    log(f"wall time of the {len(tasks)} runs {wall:.1f} s with {workers} workers")
    _plot(out_dir, result)     # after the files are written: a figure never costs the runs
    return result


# ----- figures, drawn from the stored result alone (None where a value is undefined) -----------

READOUT_LABELS = {"no_price": "(a) share of months with goods but no spending",
                  "autocorr": "(b) lag-1 autocorrelation, smallest-mu price pattern",
                  "cv": "(c) price sd over mean"}


def _plot(out_dir, result: dict) -> None:
    if "swing" in result:
        _plot_swing(out_dir, result["swing"])
    for e in ("pilot", "threshold"):
        if e in result:
            _plot_readouts(out_dir, result[e], e)
    if "returns" in result:
        _plot_returns(out_dir, result["returns"])
    if "noise" in result:
        _plot_noise(out_dir, result["noise"])


def _graph_name(row: dict) -> str:
    name = f"{row['graph']} {row['n_markets']}"
    return f"{name} #{row['graph_index']}" if row["graph"] == "random" else name


def _plot_swing(out_dir, swing: dict) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 6))
    names = list(dict.fromkeys(_graph_name(row) for row in swing["rows"]))
    labelled = set()
    for row in swing["rows"]:
        name = _graph_name(row)
        for c in row["classes"]:
            ax.errorbar(c["predicted"], _float(c["mean"]), yerr=_float(c["se"]) * S1_SE,
                        color=f"C{names.index(name)}", fmt="o" if c["tested"] else "x", ms=4,
                        capsize=2, label=None if name in labelled else name)
            labelled.add(name)
    lo = min(-0.8, *(c["predicted"] for r in swing["rows"] for c in r["classes"]))
    ax.plot([lo, 0], [lo, 0], color="0.4", ls="--", lw=1, label="-s (1 - mu)")
    ax.set_xlabel("rule: -s (1 - mu)")
    ax.set_ylabel("measured multiplier (mean over seeds, ± 3 se)")
    ax.legend(fontsize=7)
    _save(fig, out_dir, "16-swing_multipliers.png",
          "Swing multiplier by class (o: s (1 - mu) <= 0.75, counted in S1; x: not counted)")


def _plot_readouts(out_dir, experiment: dict, name: str) -> None:
    rows = experiment["rows"]
    fig, axes = plt.subplots(1, len(READOUTS), figsize=(5 * len(READOUTS), 4), squeeze=False)
    for ax, readout in zip(axes[0], READOUTS):
        for c, row in enumerate(rows):
            grid = row["sensitivities"]
            mean = [_float(b["readouts"][readout]["mean"]) for b in row["by_s"]]
            ax.plot(grid, mean, color=f"C{c}", marker=".", lw=1.2,
                    label=f"{row['graph']} {row['n_markets']}")
            ax.axvline(_float(row["predicted"][readout]), color=f"C{c}", ls=":", lw=1)
            if readout == "cv":
                ax.axhline(_float(row["marks"]["cv"]), color=f"C{c}", ls="--", lw=0.7)
        if readout != "cv":
            ax.axhline(_float(rows[0]["marks"][readout]), color="0.4", ls="--", lw=1)
        ax.set_title(READOUT_LABELS[readout], fontsize=9)
        ax.set_xlabel("price sensitivity s")
    axes[0, 0].legend(fontsize=7)
    _save(fig, out_dir, f"16-{name}_readouts.png",
          f"{name}: the three readouts against s (mean over seeds); dashed: marks; "
          "dotted: predicted onset")


def _plot_returns(out_dir, returns: dict) -> None:
    """x and the return pattern by month for the four verdict rows (mean over seeds, ± sd)."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for c, (name, key) in enumerate(VERDICT_ROWS.items()):
        row = _returns_at(returns["rows"], key)
        for ax, series in zip(axes, ("x", "return_pattern")):
            mean = np.array([_float(v) for v in row["series"][series]["mean"]])
            sd = np.array([_float(v) for v in row["series"][series]["sd"]])
            months = np.arange(mean.size)
            ax.plot(months, mean, color=f"C{c}", lw=1.2,
                    label=f"{name} (s {key[2]:g}, mobility {key[3]:g})")
            ax.fill_between(months, mean - sd, mean + sd, color=f"C{c}", alpha=0.15, lw=0)
    for ax, label in zip(axes, ("x: money pattern size", "return pattern size")):
        ax.axhline(0, color="0.4", lw=0.8)
        ax.axvline(returns["settings"]["steady_from"], color="0.4", ls=":", lw=1)
        ax.set_xlabel("month after the dial (0: last burn-in month)")
        ax.set_ylabel(label)
    axes[0].legend(fontsize=7)
    _save(fig, out_dir, "16-returns_build_up.png",
          "Returns at delta 0.2, L 16: build-up by month (dotted: the steady window starts)")


def _plot_noise(out_dir, noise: dict) -> None:
    """sd(log S), sd(log G), sqrt H_S, sqrt H_G against agents, log-log (mean over runs)."""
    fig, ax = plt.subplots(figsize=(6, 4.5))
    agents = [r["n_agents"] for r in noise["rows"]]
    labels = {"sd_s": "sd(log S)", "sd_g": "sd(log G)", "sqrt_hs": "sqrt H_S",
              "sqrt_hg": "sqrt H_G"}
    for c, name in enumerate(NOISE_SLOPES):
        mean = [_float(r["means"][name]) for r in noise["rows"]]
        slope = _float(noise["slopes"][name]["mean"])
        ax.plot(agents, mean, color=f"C{c}", marker="o", ms=3,
                ls="-" if name.startswith("sd") else "--",
                label=f"{labels[name]} (slope {slope:.2f})")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("agents")
    ax.legend(fontsize=7)
    _save(fig, out_dir, "16-noise_against_size.png",
          "Noise against size: each side's sd and its candidate's sqrt H (mean over runs)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--only", nargs="+", choices=EXPERIMENTS, default=None, metavar="NAME",
                        help=f"experiments to run, from {', '.join(EXPERIMENTS)}; default: all "
                             "of them, except threshold while ONSET_READOUT is None (now: "
                             f"{' '.join(_default_only())})")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    start = time.perf_counter()
    result = run_transport_c(args.out, quick=args.quick, seed=args.seed, workers=args.workers,
                             only=None if args.only is None else tuple(args.only))
    if "pilot" in result:
        log(f"pilot: suggested readout {result['pilot']['suggested_readout']}")
    verdicts = result.get("verdicts", {})
    if "swing" in verdicts:
        v = verdicts["swing"]
        log(f"swing verdict: {v['name']}" if v["name"] is not None
            else f"swing: S1 {'passes' if v['s1'] else 'fails'}; {v['note']}")
    if "returns" in verdicts:
        log(f"returns verdict: {verdicts['returns']['name']}")
    if "noise" in verdicts:
        log(f"noise verdict: {verdicts['noise']['verdict']} "
            f"(carries: {verdicts['noise']['carries']})")
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

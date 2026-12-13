"""Flow measurement experiments: a price-sensitivity sweep across seeds, the shape of the flow
between markets, what the spending potential follows, and a control on regular graphs.

Usage: uv run python -m experiments.transport.flow_measurement [--quick] [--out results] [--seed 0]
"""

import argparse
import json
import math
import pathlib
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from econostockes.economy import Economy, EconomyConfig, run  # noqa: E402
from econostockes.explain import explain, standardise_within  # noqa: E402
from econostockes.flows import counterflow_balance, decompose, divergence  # noqa: E402
from econostockes.graph import build_graph  # noqa: E402
from econostockes.record import MIGRATION, SPENDING, UNEMPLOYED, WAGES  # noqa: E402
from econostockes.timeseries import (  # noqa: E402
    inequality_series,
    mobility,
    node_averages,
    price_statistics,
    total_flows,
)
from experiments.common import log, summary  # noqa: E402

QUICK_FACTOR_AGENTS = 10
QUICK_FACTOR_YEARS = 5
QUICK_SEEDS = 2
MONTHS_PER_YEAR = 12
BURN_IN_YEARS = 5
QUICK_BURN_IN_YEARS = 1
GRAPH_DENSITY = 0.3
# Run index = setting index * RUN_INDEX_STRIDE + replicate, so a replicate keeps its random
# stream whatever the number of replicates.
RUN_INDEX_STRIDE = 1000
FLOW_TYPES = {"spending": SPENDING, "wages": WAGES, "migration": MIGRATION}
COVARIATES = ("degree", "mean_log_price", "mean_firms")

# Experiment index (second entry of the random stream key) per experiment.
SWEEP_INDEX, FLOW_INDEX, RANDOM_INDEX, REGULAR_INDEX = 0, 1, 2, 3

SWEEP_SENSITIVITIES = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5)
SWEEP_SEEDS, SWEEP_YEARS = 5, 20
FLOW_SEEDS, FLOW_YEARS = 5, 30
RANDOM_NODES, RANDOM_AGENTS, RANDOM_SEEDS, RANDOM_YEARS = 30, 6000, 10, 20
REGULAR_KINDS = ("ring", "complete", "random")
REGULAR_NODES, REGULAR_SEEDS, REGULAR_YEARS = 10, 5, 20


def _sizes(quick: bool, n_agents: int, years: int, seeds: int) -> tuple[int, int, int, int]:
    """(n_agents, years, burn-in years, seeds) for full or quick mode."""
    if not quick:
        return n_agents, years, BURN_IN_YEARS, seeds
    return (n_agents // QUICK_FACTOR_AGENTS, max(2, years // QUICK_FACTOR_YEARS),
            QUICK_BURN_IN_YEARS, QUICK_SEEDS)


def _simulate(seed: int, experiment: int, run_index: int, *, kind: str, n_nodes: int,
              n_agents: int, years: int, burn_years: int, price_sensitivity: float = 0.5):
    """One run. Returns (graph, all records, post-burn-in records, settings)."""
    rng = np.random.default_rng([seed, experiment, run_index])
    graph = build_graph(n_nodes, kind, rng, density=GRAPH_DENSITY)
    config = EconomyConfig(n_agents=n_agents, price_sensitivity=price_sensitivity)
    economy = Economy(config, graph, rng)
    months = years * MONTHS_PER_YEAR
    started = time.perf_counter()
    records = run(economy, months)
    burn = burn_years * MONTHS_PER_YEAR
    settings = {
        "seed": seed, "experiment_index": experiment, "run_index": run_index,
        "graph_kind": kind, "n_nodes": n_nodes, "n_edges": int(len(graph.edges)),
        "node_degree": [int(len(nb)) for nb in graph.neighbors],
        "graph_density": GRAPH_DENSITY if kind == "random" else None,
        "n_agents": n_agents, "years": years, "months": months, "burn_in_years": burn_years,
        "burn_in_months": burn, "money_per_agent": config.money_per_agent,
        "wage_min": config.wage_min, "wage_max": config.wage_max,
        "revenue_rule": config.revenue_rule, "reach": config.reach,
        "mobility": config.mobility, "price_sensitivity": config.price_sensitivity,
        "final_total_money": int(economy.total_money()),
    }
    log(f"  run exp {experiment} idx {run_index} ({kind}, {n_nodes} nodes, {n_agents} agents, "
        f"{years} y): {time.perf_counter() - started:.1f} s")
    return graph, records, records[burn:], settings


def _potential_spread(potential: np.ndarray, spending: np.ndarray, n_edges: int) -> float:
    """Population sd of the potential over nodes / mean gross spending flow per edge."""
    per_edge = spending.sum() / n_edges if n_edges else 0.0
    return float(potential.std() / per_edge) if per_edge > 0 else math.nan


def _construction_potentials(graph, spending: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Spending potentials the shopping rule gives at equal prices, by construction.

    At equal prices a shopper of node i picks among i and its d_i neighbours uniformly, so
    each neighbour gets the same share of i's cross-node spending. "graph": every node's
    residents spend the same amount, flow[i, j] = 1 / (d_i + 1) per neighbour j. "outflow":
    each node's observed cross-node spending, split equally among its neighbours.
    """
    k = graph.n_nodes
    degree = np.array([len(nb) for nb in graph.neighbors], dtype=float)
    out = spending.sum(axis=1)
    by_graph = np.zeros((k, k))
    by_outflow = np.zeros((k, k))
    for i in range(k):
        nb = graph.neighbors[i]
        if len(nb):
            by_graph[i, nb] = 1.0 / (degree[i] + 1)
            by_outflow[i, nb] = out[i] / degree[i]
    potentials = []
    for flow in (by_graph, by_outflow):
        p = decompose(flow, graph).potential
        # On a regular graph the graph-only potential is zero; drop least-squares round-off
        # so it is exactly constant and explain() treats it as unusable.
        p[np.abs(p) < 1e-9 * max(flow.max(), 1e-300)] = 0.0
        potentials.append(p)
    return potentials[0], potentials[1]


def _split_half_spearman(post, graph) -> float:
    """Spearman correlation of the spending potential of the window's two halves."""
    half = len(post) // 2
    a = decompose(total_flows(post[:half])[SPENDING], graph).potential
    b = decompose(total_flows(post[half:])[SPENDING], graph).potential
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return math.nan
    return float(stats.spearmanr(a, b).statistic)


# ----- experiment A: sensitivity sweep -------------------------------------------------------

def _sweep(quick: bool, seed: int) -> list[dict]:
    n_agents, years, burn_years, n_seeds = _sizes(quick, 2000, SWEEP_YEARS, SWEEP_SEEDS)
    rows = []
    for s, sensitivity in enumerate(SWEEP_SENSITIVITIES):
        per_run = []
        stats_by_run = []
        unemployed = []
        for rep in range(n_seeds):
            _, _, post, settings = _simulate(
                seed, SWEEP_INDEX, s * RUN_INDEX_STRIDE + rep, kind="random", n_nodes=10,
                n_agents=n_agents, years=years, burn_years=burn_years,
                price_sensitivity=sensitivity)
            stats_by_run.append(price_statistics(post))
            counts = np.array([r.class_counts.sum(axis=0) for r in post])
            unemployed.append(float(counts[:, UNEMPLOYED].mean() / n_agents))
            per_run.append({"replicate": rep, **settings})
        row: dict = {"price_sensitivity": sensitivity}
        for key in stats_by_run[0]:
            row[key] = summary([st[key] for st in stats_by_run])
        row["unemployed_share"] = summary(unemployed)
        row["settings"] = {"runs": per_run, "sd": "sample standard deviation over replicates"}
        rows.append(row)
    return rows


# ----- experiment B: flow structure at the default --------------------------------------------

def _flow_structure(quick: bool, seed: int) -> dict:
    n_agents, years, burn_years, n_seeds = _sizes(quick, 2000, FLOW_YEARS, FLOW_SEEDS)
    measures = {name: {k: [] for k in ("gross_share", "net_over_gross", "divergence_over_gross",
                                       "circular_share")} for name in FLOW_TYPES}
    total_balance, gini_last, top1_last, mob1, mob5, per_run = [], [], [], [], [], []
    gini_series = None
    for rep in range(n_seeds):
        graph, records, post, settings = _simulate(
            seed, FLOW_INDEX, rep, kind="random", n_nodes=10, n_agents=n_agents, years=years,
            burn_years=burn_years)
        flows = total_flows(post).astype(float)
        gross_all = flows.sum()
        for name, t in FLOW_TYPES.items():
            f = flows[t]
            m = measures[name]
            m["gross_share"].append(f.sum() / gross_all if gross_all else math.nan)
            m["net_over_gross"].append(counterflow_balance(f))
            m["divergence_over_gross"].append(
                np.abs(divergence(f)).sum() / 2 / f.sum() if f.sum() else math.nan)
            m["circular_share"].append(decompose(f, graph).circular_share)
        total_balance.append(counterflow_balance(flows.sum(axis=0)))
        ineq = inequality_series(post)
        gini_last.append(ineq["gini"][-1])
        top1_last.append(ineq["top1_share"][-1])
        mob1.append(_mobility(post, MONTHS_PER_YEAR))
        mob5.append(_mobility(post, 5 * MONTHS_PER_YEAR))
        if rep == 0:
            gini_series = inequality_series(records)["gini"].tolist()
        per_run.append({"replicate": rep, **settings})
    out: dict = {name: {k: summary(v) for k, v in m.items()} for name, m in measures.items()}
    out.update({
        "counterflow_balance": summary(total_balance),
        "gini": summary(gini_last),
        "top1_share": summary(top1_last),
        "mobility_1y": summary(mob1),
        "mobility_5y": summary(mob5),
        "gini_series_seed0": gini_series,
        "settings": {
            "runs": per_run,
            "flows": "summed over the months after burn-in",
            "gini_series_seed0": "every month of replicate 0, burn-in included",
            "gini_top1": "agent money in the last month",
            "mobility": "timeseries.mobility over the months after burn-in, lag 12 and 60 months; "
                        "null when the window is shorter than the lag",
            "sd": "sample standard deviation over replicates",
        },
    })
    return out


def _mobility(post, lag: int) -> float:
    if lag >= len(post):
        return math.nan
    return mobility(post, lag)


# ----- experiments C and D: what the potential follows ----------------------------------------

def _potential_rows(seed, experiment, setting_index, kind, n_nodes, n_agents, years, burn_years,
                    n_seeds):
    """Per-node rows over replicates, plus per-replicate measures and run settings."""
    rows, per_run = [], []
    per_seed = {k: [] for k in ("potential_spread", "split_half_spearman", "spending_net_over_gross",
                                "wages_net_over_gross", "spending_circular_share",
                                "wages_circular_share")}
    example = None
    for rep in range(n_seeds):
        graph, _, post, settings = _simulate(
            seed, experiment, setting_index * RUN_INDEX_STRIDE + rep, kind=kind,
            n_nodes=n_nodes, n_agents=n_agents, years=years, burn_years=burn_years)
        flows = total_flows(post).astype(float)
        dec_s = decompose(flows[SPENDING], graph)
        dec_w = decompose(flows[WAGES], graph)
        avg = node_averages(post)
        degree = np.array([len(nb) for nb in graph.neighbors])
        built_graph, built_outflow = _construction_potentials(graph, flows[SPENDING])
        for node in range(n_nodes):
            rows.append({
                "seed": rep, "node": node,
                "spending_potential": float(dec_s.potential[node]),
                "wage_potential": float(dec_w.potential[node]),
                "degree": int(degree[node]),
                "mean_log_price": float(avg["mean_log_price"][node]),
                "mean_firms": float(avg["mean_firms"][node]),
                "mean_money": float(avg["mean_money"][node]),
                "mean_unemployed_share": float(avg["mean_unemployed_share"][node]),
                "construction_potential_graph": float(built_graph[node]),
                "construction_potential_outflow": float(built_outflow[node]),
            })
        per_seed["potential_spread"].append(
            _potential_spread(dec_s.potential, flows[SPENDING], len(graph.edges)))
        per_seed["split_half_spearman"].append(_split_half_spearman(post, graph))
        per_seed["spending_net_over_gross"].append(counterflow_balance(flows[SPENDING]))
        per_seed["wages_net_over_gross"].append(counterflow_balance(flows[WAGES]))
        per_seed["spending_circular_share"].append(dec_s.circular_share)
        per_seed["wages_circular_share"].append(dec_w.circular_share)
        if rep == 0:
            example = {"graph": graph, "potential": dec_s.potential, "degree": degree}
        per_run.append({"replicate": rep, **settings})
    return rows, per_seed, per_run, example


def _columns(rows, *names):
    return [np.array([r[n] for r in rows], dtype=float) for n in names]


def _explain_pooled(rows, target: str, covariates=COVARIATES) -> dict:
    """explain() on the target and covariates, each standardised within seed."""
    seeds = np.array([r["seed"] for r in rows])
    y, *xs = _columns(rows, target, *covariates)
    return explain(standardise_within(y, seeds),
                   {k: standardise_within(x, seeds) for k, x in zip(covariates, xs)})


def _explain_construction(rows) -> dict:
    """Spending potential against the potentials the shopping rule gives by construction."""
    return {
        "graph_only": _explain_pooled(rows, "spending_potential",
                                      ("construction_potential_graph",)),
        "outflow": _explain_pooled(rows, "spending_potential",
                                   ("construction_potential_outflow",)),
        "graph_with_price_firms": _explain_pooled(
            rows, "spending_potential",
            ("construction_potential_graph", "mean_log_price", "mean_firms")),
        "outflow_with_price_firms": _explain_pooled(
            rows, "spending_potential",
            ("construction_potential_outflow", "mean_log_price", "mean_firms")),
    }


def _explain_by_seed(rows, target: str) -> dict:
    """explain() within each seed separately; R-squared and Spearman summarised over seeds."""
    seeds = np.array([r["seed"] for r in rows])
    fits = []
    for s in np.unique(seeds):
        sub = [r for r, keep in zip(rows, seeds == s) if keep]
        y, *xs = _columns(sub, target, *COVARIATES)
        try:
            fits.append(explain(y, dict(zip(COVARIATES, xs))))
        except ValueError as err:
            log(f"warning: explain {target} undefined for seed {s} ({err}); skipped")
    nan = math.nan
    return {
        "r2_each": {k: summary([f["r2_each"][k] for f in fits]) for k in COVARIATES},
        "r2_all": summary([f["r2_all"] for f in fits]),
        "spearman": {k: summary([f["spearman"][k] for f in fits]) for k in COVARIATES},
        "n_fits": len(fits),
    } if fits else {"r2_each": nan, "r2_all": nan, "spearman": nan, "n_fits": 0}


def _spearman_by_seed(rows, a: str, b: str) -> dict:
    seeds = np.array([r["seed"] for r in rows])
    x, y = _columns(rows, a, b)
    values = []
    for s in np.unique(seeds):
        keep = seeds == s
        ok = keep & np.isfinite(x) & np.isfinite(y)
        if ok.sum() >= 3 and np.ptp(x[ok]) > 0 and np.ptp(y[ok]) > 0:
            values.append(float(stats.spearmanr(x[ok], y[ok]).statistic))
        else:
            values.append(math.nan)
    return summary(values)


def _potential_random(quick: bool, seed: int):
    n_agents, years, burn_years, n_seeds = _sizes(quick, RANDOM_AGENTS, RANDOM_YEARS, RANDOM_SEEDS)
    rows, per_seed, per_run, example = _potential_rows(
        seed, RANDOM_INDEX, 0, "random", RANDOM_NODES, n_agents, years, burn_years, n_seeds)
    seeds = np.array([r["seed"] for r in rows])
    zs, zw = (standardise_within(v, seeds)
              for v in _columns(rows, "spending_potential", "wage_potential"))
    ok = np.isfinite(zs) & np.isfinite(zw)
    out = {
        "rows": rows,
        "explain_spending": _explain_pooled(rows, "spending_potential"),
        "explain_wages": _explain_pooled(rows, "wage_potential"),
        "explain_spending_construction": _explain_construction(rows),
        "explain_spending_by_seed": _explain_by_seed(rows, "spending_potential"),
        "explain_wages_by_seed": _explain_by_seed(rows, "wage_potential"),
        "spending_wage_potential_spearman": {
            "pooled": float(stats.spearmanr(zs[ok], zw[ok]).statistic),
            "by_seed": _spearman_by_seed(rows, "spending_potential", "wage_potential"),
        },
        "spending_potential_money_spearman": _spearman_by_seed(
            rows, "spending_potential", "mean_money"),
        **{k: summary(v) for k, v in per_seed.items()},
        "settings": {
            "runs": per_run,
            "potentials": "decompose() of the flow summed over the months after burn-in",
            "explain": "target and covariates standardised within seed, then pooled",
            "explain_by_seed": "explain() on raw values within each seed",
            "potential_spread": "population sd of spending potential over nodes / "
                                "(total spending flow / number of edges), per seed",
            "construction_potential": "potential of the spending flow the shopping rule gives "
                                      "at equal prices: graph = equal spending per node, "
                                      "outflow = observed outflow split equally over neighbours",
            "split_half_spearman": "Spearman of the spending potentials of the first and second "
                                   "half of the measurement window, per seed",
            "sd": "sample standard deviation over seeds",
        },
    }
    return out, example


def _potential_regular(quick: bool, seed: int) -> dict:
    n_agents, years, burn_years, n_seeds = _sizes(quick, 2000, REGULAR_YEARS, REGULAR_SEEDS)
    out = {}
    for i, kind in enumerate(REGULAR_KINDS):
        rows, per_seed, per_run, _ = _potential_rows(
            seed, REGULAR_INDEX, i, kind, REGULAR_NODES, n_agents, years, burn_years, n_seeds)
        out[kind] = {
            "net_over_gross": {"spending": summary(per_seed["spending_net_over_gross"]),
                               "wages": summary(per_seed["wages_net_over_gross"])},
            "circular_share": {"spending": summary(per_seed["spending_circular_share"]),
                               "wages": summary(per_seed["wages_circular_share"])},
            "potential_spread": summary(per_seed["potential_spread"]),
            "split_half_spearman": summary(per_seed["split_half_spearman"]),
            "explain_spending": _explain_pooled(rows, "spending_potential"),
            "explain_wages": _explain_pooled(rows, "wage_potential"),
            "explain_spending_construction": _explain_construction(rows),
            "spending_wage_potential_spearman": _spearman_by_seed(
                rows, "spending_potential", "wage_potential"),
            "rows": rows,
            "settings": {"runs": per_run, "sd": "sample standard deviation over seeds"},
        }
    return out


# ----- output ---------------------------------------------------------------------------------

def _clean(obj, path="result"):
    """JSON-ready copy: numpy scalars to Python, non-finite floats to None (with a warning)."""
    if isinstance(obj, dict):
        return {str(k): _clean(v, f"{path}.{k}") for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v, f"{path}[{i}]") for i, v in enumerate(obj)]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        if not math.isfinite(obj):
            log(f"warning: {path} is undefined; recorded as null")
            return None
        return float(obj)
    return obj


def run_flow_measurement(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0) -> dict:
    """Run the four experiments; write `flow_measurement.json` and PNGs into `out_dir`."""
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    timings = {}
    result: dict = {}
    for name, fn in (("sensitivity_sweep", _sweep), ("flow_structure", _flow_structure)):
        start = time.perf_counter()
        log(f"{name} ...")
        result[name] = fn(quick, seed)
        timings[name] = time.perf_counter() - start
    start = time.perf_counter()
    log("potential_random ...")
    result["potential_random"], example = _potential_random(quick, seed)
    timings["potential_random"] = time.perf_counter() - start
    start = time.perf_counter()
    log("potential_regular ...")
    result["potential_regular"] = _potential_regular(quick, seed)
    timings["potential_regular"] = time.perf_counter() - start
    log("timings (s): " + ", ".join(f"{k} {v:.1f}" for k, v in timings.items()))
    result = json.loads(json.dumps(_clean(result)))
    (out_dir / "flow_measurement.json").write_text(json.dumps(result, indent=1))
    _plot_sweep(out_dir, result["sensitivity_sweep"])
    _plot_potential_graph(out_dir, example)
    _plot_potential_vs_properties(out_dir, result["potential_random"]["rows"])
    _plot_spread(out_dir, result["potential_regular"])
    return result


def _plot_sweep(out_dir, sweep):
    keys = [("price_dispersion", "price dispersion across nodes"),
            ("share_months_with_priceless_node", "share of months with a price-less node"),
            ("log_price_lag1_autocorrelation", "lag-1 autocorrelation of log price")]
    x = np.array([row["price_sensitivity"] for row in sweep])
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, (key, label) in zip(axes, keys):
        for xi, row in zip(x, sweep):
            vals = [v for v in row[key]["values"] if v is not None]
            ax.scatter([xi] * len(vals), vals, color="C0", s=12, alpha=0.5)
        mean = [np.nan if row[key]["mean"] is None else row[key]["mean"] for row in sweep]
        sd = [0.0 if row[key]["sd"] is None else row[key]["sd"] for row in sweep]
        ax.errorbar(x, mean, yerr=sd, color="C1", marker="o", capsize=3, label="mean ± sd")
        ax.set_xlabel("price sensitivity")
        ax.set_title(label, fontsize=10)
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(out_dir / "price_sensitivity_sweep.png", dpi=120)
    plt.close(fig)


def _layout(graph, iterations: int = 300) -> np.ndarray:
    """Deterministic force-directed layout (Fruchterman-Reingold), starting on a circle."""
    k = graph.n_nodes
    angle = 2 * np.pi * np.arange(k) / k
    pos = np.column_stack([np.cos(angle), np.sin(angle)])
    ideal = 1.0 / np.sqrt(k)
    i, j = graph.edges[:, 0], graph.edges[:, 1]
    for step in range(iterations):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 1e-6)
        force = (delta / dist[..., None] * (ideal ** 2 / dist)[..., None]).sum(axis=1)
        d = pos[i] - pos[j]
        dl = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
        pull = d * (dl / ideal)[:, None]
        np.add.at(force, i, -pull)
        np.add.at(force, j, pull)
        temp = 0.1 * (1 - step / iterations) + 0.005
        length = np.maximum(np.linalg.norm(force, axis=1), 1e-9)
        pos += force / length[:, None] * np.minimum(length, temp)[:, None]
    return pos


def _plot_potential_graph(out_dir, example):
    graph, potential, degree = example["graph"], example["potential"], example["degree"]
    pos = _layout(graph)
    fig, ax = plt.subplots(figsize=(7, 6))
    for a, b in graph.edges:
        ax.plot(*zip(pos[a], pos[b]), color="C7", lw=0.6, zorder=1)
    lim = np.abs(potential).max() or 1.0
    sc = ax.scatter(pos[:, 0], pos[:, 1], s=40 + 60 * degree, c=potential, cmap="coolwarm",
                    vmin=-lim, vmax=lim, edgecolors="k", linewidths=0.5, zorder=2)
    for n in range(graph.n_nodes):
        ax.annotate(str(degree[n]), pos[n], ha="center", va="center", fontsize=7, zorder=3)
    fig.colorbar(sc, ax=ax, label="spending potential (coins); low = net spending flows in")
    ax.set_title("potential_random, replicate 0\ncolour = spending potential, "
                 "size and label = number of neighbours", fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_dir / "potential_graph.png", dpi=120)
    plt.close(fig)


def _plot_potential_vs_properties(out_dir, rows):
    seeds = np.array([r["seed"] for r in rows])
    y = standardise_within(np.array([r["spending_potential"] for r in rows], dtype=float), seeds)
    labels = {"degree": "number of neighbours", "mean_log_price": "mean log price",
              "mean_firms": "mean number of firms"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for ax, key in zip(axes, COVARIATES):
        raw = np.array([np.nan if r[key] is None else r[key] for r in rows], dtype=float)
        x = standardise_within(raw, seeds)
        ax.scatter(x, y, s=10, alpha=0.6)
        ax.set_xlabel(f"{labels[key]} (standardised within seed)")
    axes[0].set_ylabel("spending potential (standardised within seed)")
    fig.suptitle("potential_random, all seeds pooled", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "potential_vs_properties.png", dpi=120)
    plt.close(fig)


def _plot_spread(out_dir, regular):
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    for i, kind in enumerate(REGULAR_KINDS):
        s = regular[kind]["potential_spread"]
        vals = [v for v in s["values"] if v is not None]
        ax.scatter([i] * len(vals), vals, color="C0", s=14, alpha=0.6)
        if s["mean"] is not None:
            ax.errorbar([i + 0.15], [s["mean"]], yerr=[s["sd"] or 0.0], color="C1",
                        marker="o", capsize=3)
    ax.set_xticks(range(len(REGULAR_KINDS)), REGULAR_KINDS)
    ax.set_ylabel("sd of spending potential / gross flow per edge")
    ax.set_title("potential_regular: spread of the spending potential (10 nodes)", fontsize=9)
    fig.tight_layout()
    fig.savefig(out_dir / "potential_spread_by_graph.png", dpi=120)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    start = time.perf_counter()
    run_flow_measurement(args.out, quick=args.quick, seed=args.seed)
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

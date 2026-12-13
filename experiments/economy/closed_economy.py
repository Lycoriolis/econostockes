"""Closed-economy experiment: Wright's anchor, the same economy with goods, the graph, and a
price-sensitivity sweep of the graph economy.

Usage: uv run python -m experiments.economy.closed_economy [--quick] [--out results] [--seed 0]
"""

import argparse
import json
import pathlib
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from econostockes.economy import Economy, EconomyConfig  # noqa: E402
from econostockes.graph import build_graph  # noqa: E402
from econostockes.metrics import gini, hill_exponent, rank_mobility, top_share  # noqa: E402
from econostockes.record import (  # noqa: E402
    CAPITALISTS,
    MIGRATION,
    SPENDING,
    UNEMPLOYED,
    WAGES,
    WORKERS,
)

QUICK_FACTOR = 10
MONTHS_PER_YEAR = 12
BURN_IN_YEARS = 5
MOBILITY_YEARS = 5
TAIL_FRACTION = 0.1
SEED_OFFSETS = (0, 1, 2)
GRAPH_DENSITY = 0.3  # edge probability of the random graph, passed to build_graph
# The stage 2a runs were made at price sensitivity 1.0, the model default at the time. The
# default is now 0.5 (Gate A decision, 2026-11-15); these runs stay pinned to 1.0 so the
# stored results and docs/results/02-closed-economy.md remain reproducible.
STAGE_2A_PRICE_SENSITIVITY = 1.0
CLASS_NAMES = {CAPITALISTS: "capitalists", WORKERS: "workers", UNEMPLOYED: "unemployed"}

# name -> (run index for the random streams, n_agents, n_nodes, revenue rule, years)
RUNS = {
    "wright_anchor": (1, 1000, 1, "wright", 100),
    "single_market_goods": (2, 1000, 1, "output", 100),
    "graph_default": (3, 2000, 10, "output", 50),
}

# Price-sensitivity sweep: the graph_default economy (same graph, rebuilt from graph_default's
# random stream) for 20 years at each sensitivity. Its run indices come after every run above,
# so the runs above keep their random streams.
SWEEP_BASE = "graph_default"
SWEEP_SENSITIVITIES = (0.0, 0.5, 1.0, 2.0)
SWEEP_YEARS = 20
SWEEP_FIRST_RUN_INDEX = max(spec[0] for spec in RUNS.values()) + 1


def _metric(fn, *args, run_name="", **kwargs):
    """Return fn(*args) as a float, or None when the state makes it undefined."""
    try:
        return float(fn(*args, **kwargs))
    except ValueError as err:
        # The metrics raise ValueError when a state leaves them undefined; record null
        # and say so on stderr instead of aborting the experiment.
        print(f"warning: metric {fn.__name__} undefined in run {run_name} ({err}); "
              "recorded as null", file=sys.stderr)
        return None


def _wealth_summary(money: np.ndarray, run_name: str) -> dict:
    return {
        "gini": _metric(gini, money, run_name=run_name),
        "top1_share": _metric(top_share, money, 0.01, run_name=run_name),
        "hill_exponent": _metric(hill_exponent, money, TAIL_FRACTION, run_name=run_name),
    }


def _simulate(name: str, seed: int, quick: bool, *, run_index: int | None = None,
              years: int | None = None, price_sensitivity: float | None = None):
    """Run one economy. Returns (economy, records, snapshot of money at the mobility start, settings).

    `name` picks the RUNS entry. `run_index`, `years` and `price_sensitivity` override it
    (for the sweep); with another `run_index` the graph is still built from the stream of
    `name`'s own run index, so it is the same graph, and the economy uses the new stream.
    """
    graph_index, n_agents, n_nodes, rule, base_years = RUNS[name]
    run_index = graph_index if run_index is None else run_index
    years = base_years if years is None else years
    f = QUICK_FACTOR if quick else 1
    n_agents //= f
    years = max(2, years // f)
    burn_years = max(1, BURN_IN_YEARS // f) if quick else BURN_IN_YEARS
    mobility_years = min(MOBILITY_YEARS, max(1, years // 2))
    rng = np.random.default_rng([seed, run_index])
    graph_rng = rng if run_index == graph_index else np.random.default_rng([seed, graph_index])
    graph = build_graph(n_nodes, "random" if n_nodes > 1 else "empty", graph_rng,
                        density=GRAPH_DENSITY)
    if price_sensitivity is None:
        price_sensitivity = STAGE_2A_PRICE_SENSITIVITY
    config = EconomyConfig(n_agents=n_agents, revenue_rule=rule,
                           price_sensitivity=price_sensitivity)
    economy = Economy(config, graph, rng)
    months = years * MONTHS_PER_YEAR
    snapshot_at = months - mobility_years * MONTHS_PER_YEAR
    records = []
    snapshot = None
    for m in range(months):
        if m == snapshot_at:
            snapshot = economy.money.copy()
        records.append(economy.step_month())
    settings = {
        "seed": seed, "run_index": run_index, "n_agents": n_agents, "n_nodes": n_nodes,
        "n_edges": int(len(graph.edges)), "revenue_rule": rule, "years": years,
        "months": months, "burn_in_years": burn_years, "burn_in_months": burn_years * 12,
        "mobility_years": mobility_years, "tail_fraction": TAIL_FRACTION,
        "money_per_agent": config.money_per_agent, "wage_min": config.wage_min,
        "wage_max": config.wage_max, "reach": config.reach, "mobility": config.mobility,
        "price_sensitivity": config.price_sensitivity, "graph_density": GRAPH_DENSITY,
        "graph_run_index": graph_index,
        "node_degree": [int(len(nb)) for nb in graph.neighbors],
    }
    return economy, records, snapshot, settings


def _class_shares(records, burn_months: int, n_agents: int) -> dict:
    counts = np.array([r.class_counts.sum(axis=0) for r in records[burn_months:]])
    mean = counts.mean(axis=0) / n_agents
    return {CLASS_NAMES[c]: float(mean[c]) for c in CLASS_NAMES}


def _wage_share(records, burn_months: int):
    """Wright's wage share X_w = W / X: wages paid over revenue received by firms.

    Both are summed over the months after burn-in. None if no revenue was received.
    """
    wages = sum(r.wage_bill for r in records[burn_months:])
    revenue = sum(r.revenue for r in records[burn_months:])
    return float(wages / revenue) if revenue > 0 else None


def _analyse(name: str, quick: bool, seed: int) -> tuple[dict, dict]:
    """Full analysis of the main run, plus the class shares of two more seeds."""
    economy, records, snapshot, settings = _simulate(name, seed, quick)
    burn = settings["burn_in_months"]
    n = settings["n_agents"]
    k = settings["n_nodes"]
    post = records[burn:]
    shares = _class_shares(records, burn, n)
    out: dict = {
        "settings": settings,
        "class_shares": shares,
        "wage_share": _wage_share(records, burn),
        **_wealth_summary(economy.money, name),
        "rank_mobility": _metric(rank_mobility, snapshot, economy.money, run_name=name),
        "final_total_money": int(economy.total_money()),
        "initial_total_money": n * settings["money_per_agent"],
    }
    if settings["revenue_rule"] == "output":
        prices = np.array([r.price for r in post])  # months x nodes, NaN without trade
        out["price_mean"] = _nan_float(np.nanmean(prices))
        out["price_std"] = _nan_float(np.nanstd(prices))
        out["months_without_price"] = int(np.isnan(prices).any(axis=1).sum())
        if k > 1:
            out["share_months_with_priceless_node"] = _share_months_priceless(prices)
            out["log_price_lag1_autocorrelation"] = _log_price_lag1_autocorrelation(prices)
    if k > 1:
        out["per_node"] = _per_node(economy, records, burn, settings, name)
        out.update(_graph_outputs(economy, post, records, settings, k))
    by_seed = [{"seed": seed, **shares}]
    for off in SEED_OFFSETS[1:]:
        s = seed + off
        eco, recs, _, st = _simulate(name, s, quick)
        by_seed.append({"seed": s, **_class_shares(recs, st["burn_in_months"], st["n_agents"])})
    out["class_shares_by_seed"] = by_seed
    series = {
        "class_share_series": np.array([r.class_counts.sum(axis=0) for r in records]) / n,
        "money": economy.money.copy(),
    }
    if k > 1:
        series["node_money"] = records[-1].node_money.copy()
        series["edge_flow"] = _edge_flow(economy, post)
    return out, series


def _nan_float(x):
    return None if not np.isfinite(x) else float(x)


def _per_node(economy, records, burn, settings, name) -> list[dict]:
    k = settings["n_nodes"]
    post = records[burn:]
    counts = np.array([r.class_counts for r in post])  # months x k x 3
    residents = counts.sum(axis=2)  # months x k
    prices = np.array([r.price for r in post])
    sold = np.array([r.goods_sold for r in post])
    rows = []
    for node in range(k):
        here = economy.home == node
        mean_res = residents[:, node].mean()
        row = {
            "node": node,
            "mean_residents": float(mean_res),
            "class_shares": {
                CLASS_NAMES[c]: float(counts[:, node, c].mean() / mean_res) if mean_res else None
                for c in CLASS_NAMES
            },
            "price_mean": _nan_float(np.nanmean(prices[:, node])) if (~np.isnan(prices[:, node])).any() else None,
            "goods_sold_mean": float(sold[:, node].mean()),
            "final_residents": int(here.sum()),
            "final_money": int(economy.money[here].sum()),
        }
        row.update(_wealth_summary(economy.money[here], f"{name} node {node}"))
        rows.append(row)
    return rows


def _price_dispersions(prices: np.ndarray) -> list[float]:
    """Per month (row): population std / mean of the node prices, over nodes with a price.

    Months with fewer than two priced nodes are skipped.
    """
    dispersions = []
    for row in prices:
        ok = row[~np.isnan(row)]
        if len(ok) >= 2 and ok.mean() > 0:
            dispersions.append(float(ok.std() / ok.mean()))
    return dispersions


def _share_months_priceless(prices: np.ndarray) -> float:
    """Share of months (rows) in which at least one node had no price."""
    return float(np.isnan(prices).any(axis=1).mean())


def _log_price_lag1_autocorrelation(prices: np.ndarray):
    """Mean over nodes of the lag-1 autocorrelation of log price.

    Per node: x = log price minus the node's mean log price (over its months with a
    price); over the pairs of consecutive months that both have a price,
    r = sum(x_t x_{t+1}) / sqrt(sum x_t^2 * sum x_{t+1}^2). Nodes with fewer than two
    such pairs or no variation are skipped; None if every node is skipped.
    """
    values = []
    for p in prices.T:
        ok = np.isfinite(p) & (p > 0)
        if ok.sum() < 3:
            continue
        x = np.full(len(p), np.nan)
        x[ok] = np.log(p[ok])
        x -= np.nanmean(x)
        a, b = x[:-1], x[1:]
        pair = np.isfinite(a) & np.isfinite(b)
        denom = np.sqrt(np.sum(a[pair] ** 2) * np.sum(b[pair] ** 2))
        if pair.sum() >= 2 and denom > 0:
            values.append(float(np.sum(a[pair] * b[pair]) / denom))
    return float(np.mean(values)) if values else None


def _sweep(quick: bool, seed: int) -> list[dict]:
    """graph_default's economy at each price sensitivity, one seed, SWEEP_YEARS years."""
    rows = []
    for i, sensitivity in enumerate(SWEEP_SENSITIVITIES):
        economy, records, _, settings = _simulate(
            SWEEP_BASE, seed, quick, run_index=SWEEP_FIRST_RUN_INDEX + i,
            years=SWEEP_YEARS, price_sensitivity=sensitivity)
        burn = settings["burn_in_months"]
        prices = np.array([r.price for r in records[burn:]])
        dispersions = _price_dispersions(prices)
        shares = _class_shares(records, burn, settings["n_agents"])
        rows.append({
            "price_sensitivity": sensitivity,
            "price_dispersion": float(np.mean(dispersions)) if dispersions else None,
            "price_dispersion_months": len(dispersions),
            "share_months_with_priceless_node": _share_months_priceless(prices),
            "log_price_lag1_autocorrelation": _log_price_lag1_autocorrelation(prices),
            "class_shares": shares,
            "unemployed_share": shares["unemployed"],
            "final_total_money": int(economy.total_money()),
            "settings": settings,
        })
    return rows


def _graph_outputs(economy, post, records, settings, k) -> dict:
    prices = np.array([r.price for r in post])
    dispersions = _price_dispersions(prices)
    totals = np.array([r.flows.sum(axis=(1, 2)) for r in post]).sum(axis=0)
    spent = sum(float(np.nansum(r.price * r.goods_sold)) for r in post)
    initial = np.bincount(np.arange(settings["n_agents"]) % k, minlength=k)
    final = records[-1].class_counts.sum(axis=1)
    mig = np.array([r.flows[MIGRATION] for r in records]).sum(axis=0)  # coins carried, whole run
    return {
        "price_dispersion": float(np.mean(dispersions)) if dispersions else None,
        "price_dispersion_months": len(dispersions),
        "total_spending": spent,
        "flow_totals": {
            "spending": int(totals[SPENDING]), "wages": int(totals[WAGES]),
            "migration": int(totals[MIGRATION]),
        },
        "flow_shares": {
            "spending": float(totals[SPENDING] / spent) if spent else None,
            "wages": float(totals[WAGES] / spent) if spent else None,
            "migration": float(totals[MIGRATION] / spent) if spent else None,
        },
        "net_migration": {
            "initial_residents": initial.tolist(),
            "final_residents": [int(x) for x in final],
            "net_change": [int(x) for x in (final - initial)],
            "net_coins_carried": [int(x) for x in (mig.sum(axis=0) - mig.sum(axis=1))],
        },
        "migration_flows_whole_run_total": int(mig.sum()),
    }


def _edge_flow(economy, post) -> np.ndarray:
    k = economy.graph.n_nodes
    total = np.zeros((k, k))
    for r in post:
        total += r.flows.sum(axis=0)
    return total + total.T


def run_closed_economy(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0) -> dict:
    """Run the three experiments and the sweep, write `closed_economy.json` and PNGs into `out_dir`."""
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    result: dict = {}
    series: dict = {}
    for name in RUNS:
        result[name], series[name] = _analyse(name, quick, seed)
    result["price_sensitivity_sweep"] = _sweep(quick, seed)
    result = json.loads(json.dumps(result))
    (out_dir / "closed_economy.json").write_text(json.dumps(result, indent=2))
    _plot_class_shares(out_dir, series, result)
    _plot_wealth(out_dir, series)
    _plot_graph(out_dir, series["graph_default"], result["graph_default"])
    return result


def _plot_class_shares(out_dir, series, result):
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for ax, (name, s) in zip(axes, series.items()):
        t = np.arange(1, len(s["class_share_series"]) + 1) / MONTHS_PER_YEAR
        for c, label in CLASS_NAMES.items():
            ax.plot(t, s["class_share_series"][:, c], label=label, lw=0.8)
        ax.axvline(result[name]["settings"]["burn_in_years"], color="grey", ls=":")
        ax.set_title(name)
        ax.set_xlabel("year")
    axes[0].set_ylabel("share of agents")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(out_dir / "class_shares.png", dpi=120)
    plt.close(fig)


def _plot_wealth(out_dir, series):
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, (name, s) in zip(axes, series.items()):
        w = s["money"][s["money"] > 0] / s["money"].mean()
        bins = np.logspace(np.log10(w.min()), np.log10(w.max()), 50)
        ax.hist(w, bins=bins, density=True, histtype="step")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(name)
        ax.set_xlabel("money / mean (final month)")
    axes[0].set_ylabel("density")
    fig.tight_layout()
    fig.savefig(out_dir / "wealth_distribution.png", dpi=120)
    plt.close(fig)


def _plot_graph(out_dir, s, res):
    k = res["settings"]["n_nodes"]
    angle = 2 * np.pi * np.arange(k) / k
    pos = np.column_stack([np.cos(angle), np.sin(angle)])
    flow = s["edge_flow"]
    fig, ax = plt.subplots(figsize=(6, 6))
    peak = flow.max() if flow.max() > 0 else 1.0
    for i in range(k):
        for j in range(i + 1, k):
            if flow[i, j] > 0:
                ax.plot(*zip(pos[i], pos[j]), color="C7", lw=0.3 + 5 * flow[i, j] / peak, zorder=1)
    money = s["node_money"].astype(float)
    ax.scatter(pos[:, 0], pos[:, 1], s=200 + 1800 * money / money.max(), color="C0", zorder=2)
    for i in range(k):
        ax.annotate(str(i), pos[i], ha="center", va="center", color="white", zorder=3)
    ax.set_title("graph_default: node size = money, edge width = total flow")
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_dir / "graph_flows.png", dpi=120)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    start = time.perf_counter()
    run_closed_economy(args.out, quick=args.quick, seed=args.seed)
    print(f"wall time {time.perf_counter() - start:.1f} s", file=sys.stderr)


if __name__ == "__main__":
    main()

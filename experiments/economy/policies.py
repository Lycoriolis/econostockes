"""Policy experiments: 14 policy settings (wealth, income and estate taxes with welfare) against
the no-policy baseline, five seeds each, on the default 10-market random graph.

Usage: uv run python -m experiments.economy.policies [--quick] [--out results] [--seed 0] [--workers N]
"""

import argparse
import json
import math
import os
import pathlib
import time
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from econostockes.economy import Economy, EconomyConfig, run  # noqa: E402
from econostockes.flows import decompose  # noqa: E402
from econostockes.graph import build_graph  # noqa: E402
from econostockes.metrics import gini, hill_exponent, top_share  # noqa: E402
from econostockes.policy import WEALTH_TAX, PolicyConfig  # noqa: E402
from econostockes.record import CAPITALISTS, SPENDING, UNEMPLOYED  # noqa: E402
from econostockes.timeseries import (  # noqa: E402
    TOP_FRACTION,
    inequality_series,
    market_money_dispersion,
    mobility,
    output_per_head,
    price_statistics,
    profit_rates,
    tax_take,
    total_flows,
)
from experiments.common import log, summary  # noqa: E402

MONTHS_PER_YEAR = 12
N_NODES = 10
GRAPH_DENSITY = 0.3
N_AGENTS, YEARS, BURN_IN_YEARS, N_SEEDS = 2000, 30, 5, 5
QUICK_FACTOR_AGENTS, QUICK_YEARS, QUICK_BURN_IN_YEARS, QUICK_SEEDS = 10, 4, 1, 2
MOBILITY_LAG_MONTHS = 60
SHORT_MOBILITY_LAGS = (1, 3, 6)
HILL_TAIL_FRACTION = 0.1
DEATH_RATE = 1 / 480
# Two-sided 5% critical value of a paired t-test is used for "exceeds the seed spread".
PAIRED_ALPHA = 0.05

SETTINGS: dict[str, PolicyConfig | None] = {
    "baseline": None,
    **{f"wealth_{r}": PolicyConfig(wealth_tax_rate=r, wealth_tax_exemption=0,
                                    welfare_target="all")
       for r in (0.002, 0.005, 0.01, 0.02)},
    **{f"income_{r}": PolicyConfig(income_tax_rate=r, welfare_target="all")
       for r in (0.1, 0.2, 0.4)},
    "income_0.2_unemployed": PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed"),
    "income_progressive": PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.5,
                                       income_tax_threshold=500, welfare_target="all"),
    **{f"estate_{r}": PolicyConfig(death_rate=DEATH_RATE, estate_tax_rate=r,
                                    welfare_target="all")
       for r in (0, 0.2, 0.5, 1.0)},
}

# Per-run measures stored as {"mean", "sd", "values"} and compared with the baseline.
MEASURES = (
    "gini", "top1_share", "hill_exponent", "mobility_5y", "unemployed_share",
    "capitalist_share", "output_per_head", "mean_price", "share_months_with_priceless_node",
    "wage_share", "tax_take", "market_money_dispersion", "spending_potential_spread",
    "median_profit_rate",
    # Additions beyond the brief, for reading the above:
    "gini_window_mean", "top1_share_window_mean", "tax_take_wage", "tax_take_profit",
    "tax_take_wealth", "tax_take_estate", "revenue_over_money", "wage_bill_over_money",
    "tax_over_money", "welfare_over_money", "deaths_per_month",
    # Inequality before the month-end payout, and mobility at short lags:
    "gini_window_mean_before_payout", "top1_share_window_mean_before_payout",
    *(f"mobility_{lag}m" for lag in SHORT_MOBILITY_LAGS),
)

MEASURE_NOTES = {
    "gini": "Gini of agent money in the last month",
    "top1_share": "share of money held by the richest 1% in the last month",
    "hill_exponent": "Hill estimate of the Pareto exponent, top 10% of agent money, last month",
    "mobility_5y": "timeseries.mobility over the kept months at the lag in settings.mobility_lag",
    "unemployed_share": "mean over kept months of unemployed agents / agents",
    "capitalist_share": "mean over kept months of capitalists / agents",
    "output_per_head": "timeseries.output_per_head over the kept months",
    "mean_price": "mean over all kept node-months that had a price",
    "share_months_with_priceless_node": "timeseries.price_statistics over the kept months",
    "wage_share": "sum of wage_bill / sum of revenue over the kept months",
    "tax_take": "timeseries.tax_take total over the kept months (taxes / revenue)",
    "market_money_dispersion": "timeseries.market_money_dispersion over the kept months",
    "spending_potential_spread": "population sd over nodes of the spending potential of the "
                                 "kept months' summed spending flow / (summed spending flow / "
                                 "number of edges), as in experiments/flow_measurement.py",
    "median_profit_rate": "median of timeseries.profit_rates over the kept months",
    "gini_window_mean": "mean over kept months of the monthly Gini",
    "top1_share_window_mean": "mean over kept months of the monthly top-1% share",
    "tax_take_wage": "timeseries.tax_take wage part",
    "tax_take_profit": "timeseries.tax_take profit part",
    "tax_take_wealth": "timeseries.tax_take wealth part",
    "tax_take_estate": "timeseries.tax_take estate part",
    "revenue_over_money": "mean over kept months of firm revenue / total money",
    "wage_bill_over_money": "mean over kept months of wages paid / total money",
    "tax_over_money": "mean over kept months of all taxes collected / total money",
    "welfare_over_money": "mean over kept months of welfare paid / total money",
    "deaths_per_month": "mean over kept months of the number of deaths",
    "gini_window_mean_before_payout": "mean over kept months of the Gini of agent_money - "
                                      "agent_welfare (money just before the month-end payout)",
    "top1_share_window_mean_before_payout": "mean over kept months of the top-1% share of "
                                            "agent_money - agent_welfare",
    **{f"mobility_{lag}m": f"timeseries.mobility over the kept months at lag {lag}"
       for lag in SHORT_MOBILITY_LAGS},
}

# Stored only for the wealth-tax settings, under "wealth_tax_effective".
WEALTH_EFFECTIVE_NOTES = {
    "effective_rate": "mean over kept months of wealth tax collected / total money",
    "effective_over_nominal": "effective_rate / the nominal wealth_tax_rate",
}


def _sizes(quick: bool) -> tuple[int, int, int, int]:
    """(n_agents, years, burn-in years, seeds) for full or quick mode."""
    if quick:
        return N_AGENTS // QUICK_FACTOR_AGENTS, QUICK_YEARS, QUICK_BURN_IN_YEARS, QUICK_SEEDS
    return N_AGENTS, YEARS, BURN_IN_YEARS, N_SEEDS


def _policy_fields(policy: PolicyConfig | None) -> dict | None:
    if policy is None:
        return None
    return {k: getattr(policy, k) for k in PolicyConfig.__dataclass_fields__}


def _generators(seed: int, setting_index: int, seed_index: int):
    """(graph generator, economy generator).

    The graph of seed `seed_index` is built first from `default_rng([seed, 0, seed_index])`, the
    baseline's generator, so every setting runs on the same five graphs. The economy then draws
    from `default_rng([seed, setting_index, seed_index])`; for the baseline (index 0) that is the
    same generator, continued after the graph.
    """
    graph_rng = np.random.default_rng([seed, 0, seed_index])
    if setting_index == 0:
        return graph_rng, graph_rng
    return graph_rng, np.random.default_rng([seed, setting_index, seed_index])


def _safe_hill(money: np.ndarray) -> float:
    try:
        return hill_exponent(money, HILL_TAIL_FRACTION)
    except ValueError:
        return math.nan


def _spending_potential_spread(post, graph) -> float:
    spending = total_flows(post)[SPENDING].astype(float)
    potential = decompose(spending, graph).potential
    n_edges = len(graph.edges)
    per_edge = spending.sum() / n_edges if n_edges else 0.0
    return float(potential.std() / per_edge) if per_edge > 0 else math.nan


def _run_one(task: tuple) -> dict:
    """One run of one setting on one seed; returns its measures and settings."""
    seed, setting_index, seed_index, name, n_agents, years, burn_years = task
    policy = SETTINGS[name]
    graph_rng, rng = _generators(seed, setting_index, seed_index)
    graph = build_graph(N_NODES, "random", graph_rng, density=GRAPH_DENSITY)
    config = EconomyConfig(n_agents=n_agents)
    economy = Economy(config, graph, rng, policy)
    months = years * MONTHS_PER_YEAR
    burn = burn_years * MONTHS_PER_YEAR
    started = time.perf_counter()
    initial_money = economy.total_money()
    records = run(economy, months)
    post = records[burn:]
    lag = MOBILITY_LAG_MONTHS if len(post) >= 2 * MOBILITY_LAG_MONTHS else len(post) // 2

    last = post[-1].agent_money
    ineq = inequality_series(post)
    counts = np.array([r.class_counts.sum(axis=0) for r in post], dtype=float)
    prices = np.array([r.price for r in post], dtype=float)
    revenue = sum(int(r.revenue) for r in post)
    rates = profit_rates(post)
    taxes = tax_take(post)
    money = np.array([r.total_money for r in post], dtype=float)
    before_payout = [r.agent_money - r.agent_welfare for r in post]
    values = {
        "gini": ineq["gini"][-1],
        "top1_share": ineq["top1_share"][-1],
        "hill_exponent": _safe_hill(last),
        "mobility_5y": mobility(post, lag),
        "unemployed_share": float(counts[:, UNEMPLOYED].mean() / n_agents),
        "capitalist_share": float(counts[:, CAPITALISTS].mean() / n_agents),
        "output_per_head": output_per_head(post),
        "mean_price": float(np.nanmean(prices)) if np.isfinite(prices).any() else math.nan,
        "share_months_with_priceless_node":
            price_statistics(post)["share_months_with_priceless_node"],
        "wage_share": sum(int(r.wage_bill) for r in post) / revenue if revenue else math.nan,
        "tax_take": taxes["total"],
        "market_money_dispersion": market_money_dispersion(post),
        "spending_potential_spread": _spending_potential_spread(post, graph),
        "median_profit_rate": float(np.median(rates)) if len(rates) else math.nan,
        "gini_window_mean": float(ineq["gini"].mean()),
        "top1_share_window_mean": float(ineq["top1_share"].mean()),
        **{f"tax_take_{k}": taxes[k] for k in ("wage", "profit", "wealth", "estate")},
        "revenue_over_money": float(np.mean([r.revenue for r in post] / money)),
        "wage_bill_over_money": float(np.mean([r.wage_bill for r in post] / money)),
        "tax_over_money": float(np.mean([int(r.taxes.sum()) for r in post] / money)),
        "welfare_over_money": float(np.mean([int(r.welfare.sum()) for r in post] / money)),
        "deaths_per_month": float(np.mean([r.deaths for r in post])),
        "gini_window_mean_before_payout": float(np.mean([gini(m) for m in before_payout])),
        "top1_share_window_mean_before_payout":
            float(np.mean([top_share(m, TOP_FRACTION) for m in before_payout])),
        **{f"mobility_{lag}m": mobility(post, lag) for lag in SHORT_MOBILITY_LAGS},
    }
    if policy is not None and policy.wealth_tax_rate > 0:
        rate = float(np.mean([int(r.taxes[WEALTH_TAX].sum()) for r in post] / money))
        values["wealth_effective_rate"] = rate
        values["wealth_effective_over_nominal"] = rate / policy.wealth_tax_rate
    run_settings = {
        "seed": seed, "setting_index": setting_index, "seed_index": seed_index,
        "n_edges": int(len(graph.edges)),
        "node_degree": [int(len(nb)) for nb in graph.neighbors],
        "initial_total_money": int(initial_money),
        "money_conserved": all(int(r.total_money) == initial_money for r in records),
        "final_treasury": int(records[-1].treasury),
        "mobility_lag": lag,
        "seconds": time.perf_counter() - started,
    }
    return {"values": values, "settings": run_settings}


def _paired(values, base_values) -> dict:
    """Per-seed differences from the baseline, their summary and a paired t-test."""
    diff = [float(a) - float(b) for a, b in zip(values, base_values)]
    out = summary(diff)
    ok = np.array([d for d in diff if math.isfinite(d)])
    if len(ok) >= 2 and out["sd"] > 0:
        t = float(out["mean"] / (out["sd"] / math.sqrt(len(ok))))
        p = float(2 * stats.t.sf(abs(t), len(ok) - 1))
    elif len(ok) >= 2 and out["mean"] != 0:  # identical non-zero differences in every seed
        t, p = math.inf if out["mean"] > 0 else -math.inf, 0.0
    else:
        t, p = math.nan, math.nan
    out.update({"t": t, "p": p,
                "exceeds_seed_spread": bool(math.isfinite(p) and p < PAIRED_ALPHA),
                "n_same_sign": int(max((ok > 0).sum(), (ok < 0).sum())) if len(ok) else 0})
    return out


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


def run_policies(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0,
                 workers: int | None = None) -> dict:
    """Run every setting on every seed; write `policies.json` and PNGs into `out_dir`.

    `workers` processes run in parallel (default: the number of CPUs); results do not depend
    on it, since each run has its own generators.
    """
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    n_agents, years, burn_years, n_seeds = _sizes(quick)
    tasks = [(seed, i, s, name, n_agents, years, burn_years)
             for i, name in enumerate(SETTINGS) for s in range(n_seeds)]
    workers = workers or os.cpu_count() or 1
    started = time.perf_counter()
    if workers == 1:
        outputs = [_run_one(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outputs = []
            for task, out in zip(tasks, pool.map(_run_one, tasks)):
                outputs.append(out)
                log(f"  {task[3]} seed {task[2]}: {out['settings']['seconds']:.1f} s "
                    f"({time.perf_counter() - started:.0f} s elapsed)")
    wall = time.perf_counter() - started
    by_setting = {name: [outputs[i * n_seeds + s] for s in range(n_seeds)]
                  for i, name in enumerate(SETTINGS)}
    base = by_setting["baseline"]
    result: dict = {}
    for name, runs in by_setting.items():
        row: dict = {}
        for key in MEASURES:
            vals = [r["values"][key] for r in runs]
            row[key] = summary(vals)
        if name != "baseline":
            row["vs_baseline"] = {key: _paired([r["values"][key] for r in runs],
                                               [b["values"][key] for b in base])
                                  for key in MEASURES}
        if "wealth_effective_rate" in runs[0]["values"]:
            row["wealth_tax_effective"] = {
                "nominal_rate": SETTINGS[name].wealth_tax_rate,
                "effective_rate": summary([r["values"]["wealth_effective_rate"] for r in runs]),
                "effective_over_nominal":
                    summary([r["values"]["wealth_effective_over_nominal"] for r in runs]),
                "notes": WEALTH_EFFECTIVE_NOTES,
            }
        runs_settings = [r["settings"] for r in runs]
        row["settings"] = {
            "policy": _policy_fields(SETTINGS[name]),
            "n_agents": n_agents, "n_nodes": N_NODES, "graph_kind": "random",
            "graph_density": GRAPH_DENSITY, "years": years, "burn_in_years": burn_years,
            "kept_months": (years - burn_years) * MONTHS_PER_YEAR, "seeds": n_seeds,
            "mobility_lag": runs_settings[0]["mobility_lag"],
            "hill_tail_fraction": HILL_TAIL_FRACTION,
            "runs": runs_settings,
            "generators": "graph from default_rng([seed, 0, seed_index]) built first; economy "
                          "from default_rng([seed, setting_index, seed_index]) (the same "
                          "generator, continued, for the baseline)",
            "sd": "sample standard deviation (ddof 1) over seeds",
            "vs_baseline": "per-seed difference setting minus baseline on the same graph; "
                           f"paired t-test, exceeds_seed_spread when p < {PAIRED_ALPHA}",
            "measures": MEASURE_NOTES,
        }
        result[name] = row
    log(f"wall time of the runs {wall:.1f} s with {workers} workers")
    result = json.loads(json.dumps(_clean(result)))
    (out_dir / "policies.json").write_text(json.dumps(result, indent=1))
    _plot_inequality_vs_rate(out_dir, result)
    _plot_per_setting(out_dir, result, ("unemployed_share", "output_per_head"),
                      ("unemployed share", "goods sold per agent per month"),
                      "policies_costs.png")
    _plot_gini_mobility(out_dir, result)
    _plot_per_setting(out_dir, result, ("market_money_dispersion", "spending_potential_spread"),
                      ("money per resident across markets, sd / mean",
                       "spending potential spread"),
                      "policies_markets.png")
    return result


# ----- figures --------------------------------------------------------------------------------

def _finite(values):
    return [v for v in values if v is not None]


def _mean_sd(stat):
    mean = np.nan if stat["mean"] is None else stat["mean"]
    sd = 0.0 if stat["sd"] is None else stat["sd"]
    return mean, sd


def _plot_inequality_vs_rate(out_dir, result):
    families = {"wealth tax (monthly rate)": [k for k in result if k.startswith("wealth_")],
                "flat income tax (rate)": ["income_0.1", "income_0.2", "income_0.4"]}
    # Each panel: (y label, [(measure, legend label, colour), ...])
    panels = (
        ("Gini, window mean", [("gini_window_mean", "after payout", "C1"),
                               ("gini_window_mean_before_payout", "before payout", "C3")]),
        ("top-1% share, window mean",
         [("top1_share_window_mean", "after payout", "C1"),
          ("top1_share_window_mean_before_payout", "before payout", "C3")]),
        ("Gini, last month (after payout)", [("gini", "after payout", "C1")]),
    )
    fig, axes = plt.subplots(len(panels), 2, figsize=(10, 10))
    for col, (family, names) in enumerate(families.items()):
        rates = [float(n.split("_")[1]) for n in names]
        for row_i, (label, series) in enumerate(panels):
            ax = axes[row_i, col]
            for key, legend, colour in series:
                bm, bs = _mean_sd(result["baseline"][key])
                ax.axhspan(bm - bs, bm + bs, color=colour, alpha=0.12)
                ax.axhline(bm, color=colour, lw=1, ls="--",
                           label=f"baseline {legend}, mean ± sd")
                for x, n in zip(rates, names):
                    vals = _finite(result[n][key]["values"])
                    ax.scatter([x] * len(vals), vals, color=colour, s=12, alpha=0.4)
                means, sds = zip(*(_mean_sd(result[n][key]) for n in names))
                ax.errorbar(rates, means, yerr=sds, color=colour, marker="o", capsize=3,
                            label=f"{legend}, mean ± sd over seeds")
            ax.set_xlabel(family)
            ax.set_ylabel(label)
            if col == 0:
                ax.legend(fontsize=7)
    fig.suptitle("Inequality against tax rate (points: seeds; dashed line and band: "
                 "baseline)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "policies_inequality_vs_rate.png", dpi=120)
    plt.close(fig)


def _plot_per_setting(out_dir, result, keys, labels, filename):
    names = list(result)
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, len(keys), figsize=(13, 4.2))
    for ax, key, label in zip(axes, keys, labels):
        bm, bs = _mean_sd(result["baseline"][key])
        ax.axhspan(bm - bs, bm + bs, color="C7", alpha=0.25)
        for xi, n in zip(x, names):
            vals = _finite(result[n][key]["values"])
            ax.scatter([xi] * len(vals), vals, color="C0", s=12, alpha=0.5)
        means, sds = zip(*(_mean_sd(result[n][key]) for n in names))
        ax.errorbar(x + 0.2, means, yerr=sds, color="C1", fmt="o", capsize=3)
        ax.set_xticks(x, names, rotation=70, fontsize=8)
        ax.set_title(label, fontsize=10)
    fig.suptitle("Per setting: seeds (points), mean ± sd, baseline band", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / filename, dpi=120)
    plt.close(fig)


def _plot_gini_mobility(out_dir, result):
    fig, ax = plt.subplots(figsize=(7, 5))
    for i, (name, row) in enumerate(result.items()):
        gm, gs = _mean_sd(row["gini"])
        mm, ms = _mean_sd(row["mobility_5y"])
        ax.errorbar(mm, gm, xerr=ms, yerr=gs, fmt="os^"[i // 10], color=f"C{i % 10}",
                    capsize=2, label=name)
    ax.set_xlabel(f"rank mobility at lag {result['baseline']['settings']['mobility_lag']} months")
    ax.set_ylabel("Gini, last month")
    ax.legend(fontsize=7, ncol=2)
    ax.set_title("Inequality against mobility, mean ± sd over seeds", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "policies_gini_vs_mobility.png", dpi=120)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    start = time.perf_counter()
    run_policies(args.out, quick=args.quick, seed=args.seed, workers=args.workers)
    log(f"wall time {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()

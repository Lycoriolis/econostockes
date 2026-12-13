"""Baseline experiment: run the three models, write baselines.json and one figure per model.

Usage: uv run python -m experiments.wealth.baselines [--quick] [--out results] [--seed 0]
"""

import argparse
import json
import math
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from econostockes.bouchaud_mezard import simulate_bouchaud_mezard  # noqa: E402
from econostockes.exchange import simulate_exchange  # noqa: E402
from econostockes.metrics import gini, hill_exponent, rank_mobility, top_share  # noqa: E402
from econostockes.yardsale import simulate_yardsale  # noqa: E402

EXCHANGE_N = 20_000
BM_N = 20_000
BM_DT = 1e-3
BM_SIGMA = 1.0
BM_STEPS = 20_000
YARDSALE_N = 200
YARDSALE_CHI = 0.05
YARDSALE_RATIOS = [0.0, 0.5, 0.8, 1.0, 1.25, 2.0, 4.0]
YARDSALE_TIME = 400.0
QUICK_FACTOR = 20


def _metric(fn, *args):
    """Return fn(*args) as a float, or None when the state makes it undefined."""
    try:
        return float(fn(*args))
    except ValueError as err:
        # The metrics raise ValueError when the state leaves them undefined (for example
        # too few positive entries for a Hill estimate); the report records that as null
        # rather than aborting the whole experiment, so say so on stderr.
        print(f"warning: metric {fn.__name__} undefined for this run ({err}); recorded as null",
              file=sys.stderr)
        return None


def _summary(before: np.ndarray, after: np.ndarray) -> dict:
    return {
        "gini": _metric(gini, after),
        "top1_share": _metric(top_share, after, 0.01),
        "hill_exponent": _metric(hill_exponent, after),
        "rank_mobility": _metric(rank_mobility, before, after),
    }


def _split(n: int) -> tuple[int, int]:
    first = int(0.9 * n)
    return first, n - first


def _run_exchange(saving, n_agents, n_sweeps, rng):
    first, rest = _split(n_sweeps)
    s = saving(n_agents, rng) if callable(saving) else saving
    w90 = simulate_exchange(np.ones(n_agents), s, first, rng)
    w = simulate_exchange(w90, s, rest, rng)
    return w90, w


def _hist_loglog(ax, w, label="simulation"):
    w = w[w > 0]
    bins = np.logspace(np.log10(w.min()), np.log10(w.max()), 60)
    ax.hist(w, bins=bins, density=True, histtype="step", color="C0", label=label)
    ax.set_xscale("log")
    ax.set_yscale("log")


def run_baselines(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0) -> dict:
    """Run all baselines, write `baselines.json` and three PNGs into `out_dir`."""
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    f = QUICK_FACTOR if quick else 1
    result: dict = {"exchange": {}, "bouchaud_mezard": {}, "yardsale": {"sweep": []}}
    finals: dict = {"exchange": {}, "bouchaud_mezard": {}}
    run_index = 0

    def new_rng():
        nonlocal run_index
        run_index += 1
        return np.random.default_rng([seed, run_index])

    # Exchange (Task 3 cases)
    n = EXCHANGE_N // f
    cases = {
        "no_saving": (0.0, 400),
        "uniform_saving_0.5": (0.5, 400),
        "heterogeneous_saving": (lambda m, rng: rng.uniform(0, 1, m), 2000),
    }
    for name, (saving, sweeps) in cases.items():
        rng = new_rng()
        sweeps //= f
        w90, w = _run_exchange(saving, n, sweeps, rng)
        result["exchange"][name] = {
            **_summary(w90, w), "n_agents": n, "n_sweeps": sweeps, "seed": seed,
        }
        finals["exchange"][name] = w

    # Bouchaud-Mezard
    n = BM_N // f
    steps = BM_STEPS // f
    for name, J in {"J=2,sigma=1": 2.0, "J=0.5,sigma=1": 0.5}.items():
        rng = new_rng()
        mu = 1 + J / BM_SIGMA**2
        first, rest = _split(steps)
        w90 = simulate_bouchaud_mezard(np.ones(n), J, BM_SIGMA, BM_DT, first, rng)
        w = simulate_bouchaud_mezard(w90, J, BM_SIGMA, BM_DT, rest, rng)
        result["bouchaud_mezard"][name] = {
            **_summary(w90, w), "J": J, "sigma": BM_SIGMA, "mu": mu,
            "n_agents": n, "dt": BM_DT, "n_steps": steps, "seed": seed,
        }
        finals["bouchaud_mezard"][name] = (w, mu)

    # Yard-sale sweep
    n = YARDSALE_N // f
    for ratio in YARDSALE_RATIOS:
        rng = new_rng()
        chi = YARDSALE_CHI
        zeta = ratio * chi
        dt = min(0.01, 0.5 / (zeta * n) ** 2) if zeta > 0 else 0.01
        n_sweeps = math.ceil(YARDSALE_TIME / f / dt)
        first, rest = _split(n_sweeps)
        r1 = simulate_yardsale(np.ones(n), first, rng, dt=dt, chi=chi, zeta=zeta)
        r2 = simulate_yardsale(r1.wealth, rest, rng, dt=dt, chi=chi, zeta=zeta)
        w = r2.wealth
        result["yardsale"]["sweep"].append({
            "chi": chi, "zeta": zeta, "ratio": ratio,
            "oligarch_share": float(w.max() / w.sum()),
            "predicted_share": max(0.0, 1.0 - chi / zeta) if zeta > 0 else 0.0,
            "clipped_trades": r1.clipped_trades + r2.clipped_trades,
            "n_agents": n, "dt": dt, "n_sweeps": n_sweeps, "seed": seed,
            **_summary(r1.wealth, w),
        })

    # Clipping diagnostic: one supercritical run at the plain dt = 0.01, to measure how much
    # clipping limits the oligarch. Last run index, so the runs above keep their streams.
    n = 500 // f
    chi, zeta, dt = YARDSALE_CHI, 2 * YARDSALE_CHI, 0.01
    n_sweeps = 20_000 // f
    rng = new_rng()
    first, rest = _split(n_sweeps)
    r1 = simulate_yardsale(np.ones(n), first, rng, dt=dt, chi=chi, zeta=zeta)
    r2 = simulate_yardsale(r1.wealth, rest, rng, dt=dt, chi=chi, zeta=zeta)
    result["yardsale"]["clipping_diagnostic"] = {
        "n_agents": n, "dt": dt, "chi": chi, "zeta": zeta, "ratio": zeta / chi,
        "n_sweeps": n_sweeps,
        "oligarch_share": float(r2.wealth.max() / r2.wealth.sum()),
        "predicted_share": max(0.0, 1.0 - chi / zeta),
        "clipped_trades": r1.clipped_trades + r2.clipped_trades,
    }

    result = json.loads(json.dumps(result))
    (out_dir / "baselines.json").write_text(json.dumps(result, indent=2))
    _plot_exchange(out_dir, finals["exchange"])
    _plot_bm(out_dir, finals["bouchaud_mezard"])
    _plot_yardsale(out_dir, result["yardsale"]["sweep"])
    return result


def _plot_exchange(out_dir, finals):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    refs = {
        "no_saving": ("exponential", lambda x: np.exp(-x)),
        "uniform_saving_0.5": ("gamma, shape 4", lambda x: stats.gamma(4, scale=0.25).pdf(x)),
        "heterogeneous_saving": ("slope -2 (tail exponent 1)", None),
    }
    for ax, (name, w) in zip(axes, finals.items()):
        _hist_loglog(ax, w)
        label, pdf = refs[name]
        x = np.logspace(np.log10(w[w > 0].min()), np.log10(w.max()), 200)
        if pdf is not None:
            ax.plot(x, pdf(x), "r--", label=label)
        else:
            tail = x[x > 1]
            ax.plot(tail, tail ** -2.0 * 0.5, "r--", label=label)
        ax.set_title(name)
        ax.set_xlabel("wealth / mean")
        ax.set_ylabel("density")
        ax.set_ylim(bottom=1e-6)
        ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "exchange.png", dpi=120)
    plt.close(fig)


def _plot_bm(out_dir, finals):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, (name, (w, mu)) in zip(axes, finals.items()):
        _hist_loglog(ax, w)
        x = np.logspace(np.log10(w.min()), np.log10(w.max()), 200)
        ax.plot(x, stats.invgamma(a=mu, scale=mu - 1).pdf(x), "r--", label=f"inverse gamma, mu={mu}")
        ax.set_title(name)
        ax.set_xlabel("wealth / mean")
        ax.set_ylabel("density")
        ax.set_ylim(bottom=1e-6)
        ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "bouchaud_mezard.png", dpi=120)
    plt.close(fig)


def _plot_yardsale(out_dir, rows):
    fig, ax = plt.subplots(figsize=(5.5, 4))
    ratio = [r["ratio"] for r in rows]
    ax.plot(ratio, [r["oligarch_share"] for r in rows], "o-", label="measured")
    grid = np.linspace(0.01, max(ratio), 300)
    ax.plot(grid, np.maximum(0, 1 - 1 / grid), "r--", label="1 - chi/zeta")
    ax.set_xlabel("zeta / chi")
    ax.set_ylabel("richest agent's share of wealth")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "yardsale.png", dpi=120)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    run_baselines(args.out, quick=args.quick, seed=args.seed)


if __name__ == "__main__":
    main()

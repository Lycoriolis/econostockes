"""Tests of the adapted fluid definitions on US sector data (Fed Z.1 + Baa spread).

The first checks (ns_checks.py) rejected the Navier–Stokes momentum law under the first meanings:
no inertia, pressure (net debt) pushing the wrong way, friction (spread) falling as flow rises,
heat from friction a size effect, no turbulence. The adapted definitions (2026-12-13, my proposal
from that evidence and the research in reports/, not confirmed by the owner):

- flow law: Darcy-type, flow = (potential difference) / resistance, relaxing within a few quarters
  (overdamped), plus sources and sinks (holding gains, new credit). No momentum term.
- resistance R: the Baa spread (cost of pushing credit through); conductance 1/R. Darcy predicts
  flow FALLS when R rises (what ns_checks found), unlike Newtonian stress.
- depression (low potential that draws funds): for business, the profit share of GDP; it should
  draw borrowing in.
- relaxation time tau_i: quarters for a sector's flow to lose 63% of a deviation (from AR(1)).
- sources: holding gains and new credit; reported as their share of stock changes.
- heat: agitation of a sector's flow relative to its own size (std of the change in net lending /
  own financial assets over four quarters), so that big flows are not hot by size alone.
- strain (what an anomaly is made of): private nonfinancial liabilities / GDP rising over three
  years (households and nonfinancial business);
  an anomaly warning is strain high before stress (spread in its top tenth within 12 quarters).

Predictions written before the run:
 D1 borrowing_t = a + b depression_{t-1} + c conductance_{t-1}: b > 0, c > 0; the Darcy product
    depression x conductance fits at least as well as the two terms apart.
 D2 every sector relaxes within a year (tau < 4 quarters).
 D4 heat, scale-free: persists and spreads (others' heat raises own heat next quarter).
 D5 strain warns: AUROC of strain for stress within 12 quarters above 0.5, and above the first
    "pressure" (sector net debt), out of sample on 1990 on after fitting nothing (a raw signal).

Usage: uv run python -m experiments.realdata.ns_definitions [--start 1970]
"""
import argparse
import math

import numpy as np

from experiments.realdata.ns_checks import SECTORS, fmt, load_fred, load_z1, ols


def auroc(score, label) -> float:
    s, y = np.asarray(score, float), np.asarray(label, bool)
    pos, neg = s[y], s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(np.mean([(p > neg).mean() + 0.5 * (p == neg).mean() for p in pos]))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--start", type=int, default=1970)
    a = p.parse_args()
    z = load_z1()
    sp = load_fred("BAA10Y")
    g = z["FU086902005.Q"]
    qs = [t for t in range(a.start * 4, max(g) + 1)
          if all(t - k in g for k in range(4)) and t in sp]
    T = len(qs)
    gdp = np.array([sum(g[t - k] for k in range(4)) for t in qs])

    def get(code):
        ser = z[code + ".Q"]
        return np.array([ser.get(t, np.nan) for t in qs])

    def sector(c, kind):
        prefix = "FA" if kind.startswith("5") or kind == "4090005t" else "FL"
        kind = kind.rstrip("t")
        if c is None:
            return sector("79", kind) - sector("70", kind)
        return get(prefix + c + kind)

    R = np.array([sp[t] for t in qs])
    print(f"{T} quarters from {qs[0] // 4}")

    # D1 Darcy flow into business ------------------------------------------------------------
    borrow = get("FA144104005") / gdp                  # business debt incurred, SAAR / GDP
    profit = get("FA106060005") / gdp                  # depression: corporate profit share
    cond = 1.0 / R
    y, dep, con = borrow[1:], profit[:-1], cond[:-1]
    one = np.ones(len(y))
    b, se = ols(y, np.column_stack([one, dep, con]))
    print("\nD1 business borrowing / GDP on last quarter's depression and conductance")
    print("  " + fmt("b depression (profit share)", b[1], se[1]))
    print("  " + fmt("c conductance (1 / spread)", b[2], se[2]))
    rss_sep = float(np.sum((y - np.column_stack([one, dep, con]) @ b) ** 2))
    bd, sed = ols(y, np.column_stack([one, dep * con]))
    rss_d = float(np.sum((y - np.column_stack([one, dep * con]) @ bd) ** 2))
    print("  " + fmt("Darcy product depression x conductance", bd[1], sed[1])
          + f"; rss Darcy {rss_d:.4f} (2 params) vs apart {rss_sep:.4f} (3 params)")

    # D2 relaxation time ---------------------------------------------------------------------
    print("\nD2 relaxation time of each sector's flow (net lending / GDP), from AR(1)")
    for nm, c in SECTORS.items():
        u = sector(c, "5000005") / gdp
        X = np.column_stack([np.ones(T - 1), u[:-1]])
        bb, ss = ols(u[1:], X)
        rho = bb[1]
        tau = -1 / math.log(rho) if 0 < rho < 1 else float("nan")
        print(f"  {nm:20s} persistence {rho:+.2f} (se {ss[1]:.2f}) -> tau {tau:.1f} quarters")

    # D3 sources: holding gains vs flows in household net worth --------------------------------
    nw = get("FL152090005")
    tx = get("FA155000005") / 4
    dnw = np.diff(nw)
    gains = dnw - tx[1:]
    print("\nD3 sources: households' net worth change = net lending + holding gains and other")
    print(f"  mean |net lending| {np.nanmean(np.abs(tx[1:])) / 1e3:.0f} bn a quarter, "
          f"mean |gains and other| {np.nanmean(np.abs(gains)) / 1e3:.0f} bn")

    # D4 heat, scale-free --------------------------------------------------------------------
    names = list(SECTORS)
    rel = np.array([sector(c, "5000005") / np.abs(sector(c, "4090005")) for c in SECTORS.values()])
    d = np.diff(rel, axis=1)
    H = np.full_like(rel, np.nan)
    for t in range(4, T):
        H[:, t] = np.nanstd(d[:, t - 4:t], axis=1)
    H = np.log(H)
    ys, Xs = [], []
    for i in range(len(names)):
        for t in range(5, T - 1):
            row = [H[i, t], np.nanmean(np.delete(H[:, t], i))]
            if np.all(np.isfinite(row)) and np.isfinite(H[i, t + 1]):
                x = np.zeros(2 + len(names))
                x[:2] = row
                x[2 + i] = 1
                ys.append(H[i, t + 1])
                Xs.append(x)
    b, se = ols(ys, Xs)
    print("\nD4 heat (log std of the change in own-size flow), next quarter on own and others'")
    print("  " + fmt("own persistence", b[0], se[0]))
    print("  " + fmt("others' heat (spreading)", b[1], se[1]))

    # D5 strain as an early warning ------------------------------------------------------------
    debt = (get("FL154190005") + get("FL144190005")) / gdp   # total liabilities
    strain = np.full(T, np.nan)
    strain[12:] = debt[12:] - debt[:-12]
    netdebt = (sector("15", "4190005") + sector("10", "4190005") + sector("11", "4190005")
               - sector("15", "4090005") - sector("10", "4090005") - sector("11", "4090005")) / gdp
    stress = R > np.quantile(R, 0.9)
    ahead = np.array([stress[t + 1:t + 13].any() if t + 13 <= T else np.nan for t in range(T)])
    now = np.array([stress[t] for t in range(T)])
    test = np.array([q // 4 >= 1990 for q in qs]) & np.isfinite(ahead) & np.isfinite(strain) & ~now
    lab = ahead[test].astype(bool)
    print(f"\nD5 warning of stress (spread in its top tenth) within 12 quarters, 1990 on, "
          f"{test.sum()} quarters not already in stress, {lab.sum()} with stress ahead")
    print(f"  AUROC strain (3-year rise in private liabilities / GDP) {auroc(strain[test], lab):.3f}")
    print(f"  AUROC first 'pressure' (private net debt / GDP)  {auroc(netdebt[test], lab):.3f}")
    print(f"  AUROC spread level now                           {auroc(R[test], lab):.3f}")
    stress_q = [f"{qs[t] // 4}Q{qs[t] % 4 + 1}" for t in range(T) if stress[t]]
    print(f"  stress quarters: {stress_q[0]} .. ({len(stress_q)}): " + " ".join(stress_q))


if __name__ == "__main__":
    main()

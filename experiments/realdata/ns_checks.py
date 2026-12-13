"""First checks: do US sector quantities vary the way their Navier–Stokes counterparts do?

Data: Fed Z.1 financial accounts (data/raw/z1, the current release) and FRED (data/raw/fred:
BAA10Y, the Baa corporate bond spread over 10-year Treasuries). Quarterly, from 1952 Q1.

Nodes, eight sectors: households (15), nonfinancial corporate (10), nonfinancial noncorporate (11),
federal government (31), state and local government (21), private depository institutions (70),
other financial incl. the Fed (79 minus 70), rest of the world (26). Scale: GDP over the last four
quarters. The meanings are the ones proposed on 2026-12-13, not yet confirmed by the owner:

- density rho_i  = financial assets / GDP
- flow u_i       = net lending / GDP (funds sent out to the other sectors; < 0 means drawn in)
- pressure p_i   = (liabilities - financial assets) / GDP, net financial debt ("strain")
- friction       = Baa spread (the cost of pushing credit through)
- heat h_i       = 4-quarter standard deviation of the change in u_i (how agitated the flow is)

Predictions written before the run (what each fluid law implies for these series):
 P1 continuity: the u_i sum to zero up to the discrepancy; a node's stock changes by its flow plus
    revaluation. Reported: how much of the change in assets is flow vs revaluation (sources).
 P2 momentum: du_i/dt = b (p_i - mean p) - g u_i + noise, with b > 0 (a strained node pushes funds
    out) and 0 < g (damping); with inertia, u_i is better fit by AR(2) than AR(1) and its AR(2)
    roots are complex (overshoot and swing back).
 P3 viscosity (Newtonian): friction rises in proportion to flow, spread = a + c |u_bus|^k with
    k = 1 and c > 0 (u_bus = business borrowing); carrying capacity (owner, 2026-11-14): quarters of
    unusually high flow are followed by higher volatility of the spread.
 P4 compressibility: equity revaluation rises with net inflow into equities (positive slope).
 P5 heat: heat spreads (others' heat last quarter raises a node's heat beyond its own persistence)
    and friction makes heat (u^2 x spread raises next-quarter heat).
 P6 turbulence: when inertia over friction (|u_bus| / spread) is high, flow changes are larger
    and fatter-tailed than when it is low.

Usage: uv run python -m experiments.realdata.ns_checks [--start 1952]
"""
import argparse
import csv
import glob
import math
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2] / "data" / "raw"
SECTORS = {"households": "15", "nonfin corporate": "10", "nonfin noncorporate": "11",
           "federal government": "31", "state and local": "21", "banks": "70",
           "other financial": None, "rest of world": "26"}


def load_z1() -> dict:
    """Every quarterly Z.1 series, code -> {quarter index: value}; quarter index = year*4 + q-1."""
    out = {}
    for f in sorted(glob.glob(str(ROOT / "z1" / "csv" / "*.csv"))):
        with open(f) as fh:
            rows = list(csv.reader(fh))
        if not rows or rows[0][0] != "date" or len(rows) < 2 or ":Q" not in rows[1][0]:
            continue
        head = rows[0]
        for j, code in enumerate(head[1:], 1):
            if code in out:
                continue
            series = {}
            for r in rows[1:]:
                y, q = r[0].split(":Q")
                try:
                    series[int(y) * 4 + int(q) - 1] = float(r[j])
                except (ValueError, IndexError):
                    pass
            out[code] = series
    return out


def load_fred(name: str) -> dict:
    """Quarterly mean of a FRED series, quarter index -> value."""
    acc = {}
    with open(ROOT / "fred" / f"{name}.csv") as fh:
        r = csv.reader(fh)
        next(r)
        for d, v in r:
            try:
                x = float(v)
            except ValueError:
                continue
            y, m = int(d[:4]), int(d[5:7])
            acc.setdefault(y * 4 + (m - 1) // 3, []).append(x)
    return {k: float(np.mean(v)) for k, v in acc.items()}


def ols(y, X, lags: int = 4):
    """OLS with Newey–West standard errors. Returns (coef, se)."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += w * (G + G.T)
    V = XtXi @ S @ XtXi * n / (n - k)
    return b, np.sqrt(np.diag(V))


def fmt(name, b, se):
    return f"{name} {b:+.4g} (se {se:.2g}, t {b / se:+.2f})"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--start", type=int, default=1952)
    a = p.parse_args()
    z = load_z1()

    def s(code):
        return z[code + ".Q"]

    gdp_q = s("FU086902005")
    quarters = [t for t in range(a.start * 4, max(gdp_q) + 1)
                if all(t - k in gdp_q for k in range(4))]
    T = len(quarters)
    gdp = np.array([sum(gdp_q[t - k] for k in range(4)) for t in quarters])

    def sector(code, kind):           # kind: assets "4090005", liabilities "4190005", NL "5000005"
        prefix = "FA" if kind == "5000005" else "FL"
        if code is None:              # other financial = domestic financial (79) minus banks (70)
            return sector("79", kind) - sector("70", kind)
        ser = s(prefix + code + kind)
        return np.array([ser.get(t, np.nan) for t in quarters])

    names = list(SECTORS)
    A = np.array([sector(c, "4090005") for c in SECTORS.values()]) / gdp
    Lb = np.array([sector(c, "4190005") for c in SECTORS.values()]) / gdp
    U = np.array([sector(c, "5000005") for c in SECTORS.values()]) / gdp   # SAAR / annual GDP
    P = Lb - A
    print(f"{T} quarters, {quarters[0] // 4}Q{quarters[0] % 4 + 1} to "
          f"{quarters[-1] // 4}Q{quarters[-1] % 4 + 1}; missing values: {int(np.isnan(U).sum())}")

    # P1 continuity ------------------------------------------------------------------------
    print("\nP1 continuity")
    tot = np.nansum(U, axis=0)
    print(f"  sum of sector net lending / GDP: mean {tot.mean():+.4f}, mean |.| {np.abs(tot).mean():.4f}"
          f" (vs mean |u_i| {np.nanmean(np.abs(U)):.4f})")
    dA = np.diff(A * gdp, axis=1)
    # net acquisition of financial assets (transactions) vs change in level, all sectors pooled
    for i, (nm, c) in enumerate(SECTORS.items()):
        if c is None:
            fa = np.array([s("FA794090005").get(t, np.nan) - s("FA704090005").get(t, np.nan)
                           for t in quarters])
        else:
            ser = z.get("FA" + c + "4090005.Q", {})
            fa = np.array([ser.get(t, np.nan) for t in quarters])
        flows = fa[1:] / 4
        ok = np.isfinite(flows) & np.isfinite(dA[i])
        share = np.sum(np.abs(flows[ok])) / max(np.sum(np.abs(dA[i][ok] - flows[ok])) +
                                                np.sum(np.abs(flows[ok])), 1e-9)
        print(f"  {nm:20s} flows are {share:5.1%} of |flows| + |revaluation and other changes|")

    # P2 momentum and inertia -------------------------------------------------------------
    print("\nP2 momentum: du_i = b (p_i - mean p) - g u_i, pooled with sector intercepts")
    dU = np.diff(U, axis=1)
    rows_y, rows_X = [], []
    for i in range(len(names)):
        for t in range(1, T - 1):
            if np.isfinite(dU[i, t]) and np.isfinite(P[i, t]) and np.isfinite(U[i, t]):
                x = np.zeros(2 + len(names))
                x[0], x[1], x[2 + i] = P[i, t] - np.nanmean(P[:, t]), U[i, t], 1
                rows_y.append(dU[i, t])
                rows_X.append(x)
    b, se = ols(rows_y, rows_X)
    print("  " + fmt("b (pressure gap -> more outflow next quarter)", b[0], se[0]))
    print("  " + fmt("-g (damping of flow)", b[1], se[1]))
    print("  per sector: AR(1) vs AR(2) on u_i (BIC), AR(2) roots")
    for i, nm in enumerate(names):
        u = U[i][np.isfinite(U[i])]
        res = {}
        for k in (1, 2):
            Y = u[k:]
            X = np.column_stack([np.ones(len(Y))] + [u[k - j:-j] for j in range(1, k + 1)])
            bb, *_ = np.linalg.lstsq(X, Y, rcond=None)
            rss = float(np.sum((Y - X @ bb) ** 2))
            res[k] = (len(Y) * math.log(rss / len(Y)) + (k + 1) * math.log(len(Y)), bb)
        a1, a2 = res[2][1][1], res[2][1][2]
        disc = a1 * a1 + 4 * a2
        roots = "complex (swings)" if disc < 0 else "real (no swing)"
        period = (2 * math.pi / math.acos(a1 / (2 * math.sqrt(-a2))) / 4) if disc < 0 and a2 < 0 \
            else float("nan")
        best = "AR(2)" if res[2][0] < res[1][0] else "AR(1)"
        print(f"  {nm:20s} best {best}; AR(2) a1 {a1:+.3f} a2 {a2:+.3f}: {roots}"
              + (f", period {period:.1f} years, modulus {math.sqrt(-a2):.2f}" if disc < 0 else ""))

    # friction data ------------------------------------------------------------------------
    try:
        spread_q = load_fred("BAA10Y")
    except FileNotFoundError:
        print("\n(no data/raw/fred/BAA10Y.csv: P3, P5 heat-from-friction and P6 skipped)")
        spread_q = None
    bus = -(U[names.index("nonfin corporate")] + U[names.index("nonfin noncorporate")])
    if spread_q:
        sp = np.array([spread_q.get(t, np.nan) for t in quarters])
        ok = np.isfinite(sp) & np.isfinite(bus)
        print(f"\nP3 viscosity: spread vs business borrowing / GDP, {ok.sum()} quarters")
        best = None
        for k in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
            X = np.column_stack([np.ones(ok.sum()), np.abs(bus[ok]) ** k])
            bb, *_ = np.linalg.lstsq(X, sp[ok], rcond=None)
            rss = float(np.sum((sp[ok] - X @ bb) ** 2))
            print(f"  k {k:4.2f}: slope {bb[1]:+.3f}, rss {rss:.2f}")
            best = min(best or (rss, k), (rss, k))
        b, se = ols(sp[ok], np.column_stack([np.ones(ok.sum()), bus[ok]]))
        print("  " + fmt("linear slope of spread on borrowing", b[1], se[1]) + f"; best k {best[1]}")
        vol = np.array([np.nanstd(sp[t + 1:t + 5]) if t + 5 <= T else np.nan for t in range(T)])
        ok2 = np.isfinite(vol) & np.isfinite(bus)
        hi = bus[ok2] > np.quantile(bus[ok2], 0.8)
        print(f"  carrying capacity: next-year spread volatility after top-fifth borrowing quarters "
              f"{vol[ok2][hi].mean():.3f} vs others {vol[ok2][~hi].mean():.3f}")
        b, se = ols(vol[ok2], np.column_stack([np.ones(ok2.sum()), bus[ok2]]))
        print("  " + fmt("slope of next-year spread volatility on borrowing", b[1], se[1]))

    # P4 compressibility -------------------------------------------------------------------
    lev = s("FL893064105")
    buys = s("FA153064105")          # households' net purchases of corporate equities (SAAR)
    rev, inflow = [], []
    for t in quarters[1:]:
        if t in lev and t - 1 in lev and t in buys and lev[t - 1] > 0:
            total_flow = s("FA893064105").get(t, np.nan) / 4
            rev.append((lev[t] - lev[t - 1] - total_flow) / lev[t - 1])
            inflow.append(buys[t] / 4 / lev[t - 1])
    rev, inflow = np.array(rev), np.array(inflow)
    b, se = ols(rev, np.column_stack([np.ones(len(rev)), inflow]))
    print(f"\nP4 compressibility: equity revaluation (share of market) on households' net buying "
          f"(share of market), {len(rev)} quarters")
    print("  " + fmt("same-quarter slope (multiplier)", b[1], se[1]))
    b, se = ols(rev[1:], np.column_stack([np.ones(len(rev) - 1), inflow[:-1]]))
    print("  " + fmt("next-quarter slope", b[1], se[1]))

    # P5 heat ------------------------------------------------------------------------------
    H = np.full_like(U, np.nan)
    for t in range(4, T):
        H[:, t] = np.nanstd(dU[:, t - 4:t], axis=1)
    rows_y, rows_X = [], []
    for i in range(len(names)):
        for t in range(5, T - 1):
            others = np.nanmean(np.delete(H[:, t], i))
            row = [H[i, t], others]
            if spread_q:
                row.append(U[i, t] ** 2 * sp[t] if np.isfinite(sp[t]) else np.nan)
            if np.isfinite(H[i, t + 1]) and np.all(np.isfinite(row)):
                x = np.zeros(len(row) + len(names))
                x[:len(row)] = row
                x[len(row) + i] = 1
                rows_y.append(H[i, t + 1])
                rows_X.append(x)
    b, se = ols(rows_y, rows_X)
    print("\nP5 heat: next-quarter heat on own heat, others' heat, (flow^2 x spread)")
    print("  " + fmt("own persistence", b[0], se[0]))
    print("  " + fmt("others' heat (spreading)", b[1], se[1]))
    if spread_q:
        print("  " + fmt("flow^2 x spread (friction heating)", b[2], se[2]))

    # P6 turbulence ------------------------------------------------------------------------
    if spread_q:
        re = np.abs(bus) / sp
        d = np.diff(bus)
        ok = np.isfinite(re[:-1]) & np.isfinite(d)
        hi = re[:-1][ok] > np.median(re[:-1][ok])
        for lab, m in (("high", hi), ("low", ~hi)):
            x = d[ok][m]
            kurt = np.mean((x - x.mean()) ** 4) / np.var(x) ** 2
            print(("\nP6 turbulence: change in business borrowing / GDP when |flow| / spread is"
                   if lab == "high" else "") + f"\n  {lab}: sd {x.std():.4f}, kurtosis {kurt:.2f}, "
                  f"{m.sum()} quarters")


if __name__ == "__main__":
    main()

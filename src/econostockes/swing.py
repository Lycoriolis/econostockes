"""Price-swing measures (stage 4c): choice matrix, QP price patterns, the swing multiplier, and
the threshold onset and its verdicts. Pure functions; no model changes."""

import math

import numpy as np

from econostockes.transport import gap_in_se

_EPS = 1e-9


def choice_matrix(neighbors, mean_price, s: float) -> np.ndarray:
    """P_ij, the share of market i's shoppers going to j: proportional to mean_price[j] ** -s over
    i and its neighbours, zero elsewhere. Rows sum to 1."""
    price = np.asarray(mean_price, dtype=float)
    n = len(neighbors)
    p = np.zeros((n, n))
    for i, near in enumerate(neighbors):
        choice = np.concatenate(([i], np.asarray(near, dtype=np.int64)))
        w = price[choice] ** (-s)
        p[i, choice] = w / w.sum()
    return p


def qp_matrix(P: np.ndarray, money) -> np.ndarray:
    """QP with Q_ji = S_i P_ij / R_j, R_j = sum_i S_i P_ij (revenue of j)."""
    spend = np.asarray(money, dtype=float)
    flow = spend[:, None] * P            # flow[i, j] = S_i P_ij
    return (flow / flow.sum(axis=0)[None, :]).T @ P


def pattern_classes(P: np.ndarray, money, tol: float = 0.01, drop_above: float = 0.99) -> list[dict]:
    """Left eigenvectors of QP (`qp_matrix(P, money)`) as patterns (real, unit norm), sorted by
    eigenvalue mu ascending and grouped: eigenvalues within `tol` of a class's first member join
    it. Eigenvalues above `drop_above` (the uniform pattern) are left out. Each class is
    {"mu": mean of members, "patterns": (m, K)}, m the number of eigenvalues in the class; the
    patterns of a class are linearly independent (full rank m).

    How: QP = D_R^-1 B0 with B0 = P^T D_S P symmetric (Q_ji = S_i P_ij / R_j, so
    (QP)_jk = sum_i S_i P_ij P_ik / R_j). So QP is similar to the symmetric
    B = D_R^-1/2 B0 D_R^-1/2, and w^T QP = mu w^T exactly when w = D_R^1/2 u with B u = mu u.
    `eigh` on B gives real eigenvalues and an orthonormal u for every eigenvalue, repeated ones
    included, so each class gets a real basis of full rank. A general eigensolver (`linalg.eig`)
    returns a repeated eigenvalue as complex pairs mu +- i eps with conjugate eigenvectors; taking
    real parts then stores one direction twice and loses another (the mu ~ 0 class of the
    complete graph and of the 6 x 6 grid). For a single eigenvalue w is unique up to sign and
    scale, so the result agrees with `eig`'s; within a repeated eigenvalue the basis is eigh's
    orthonormal u mapped by D_R^1/2. Needs every R_j > 0."""
    spend = np.asarray(money, dtype=float)
    flow = spend[:, None] * np.asarray(P, dtype=float)      # flow[i, j] = S_i P_ij
    revenue = flow.sum(axis=0)
    if not (revenue > 0).all():
        raise ValueError("pattern_classes needs every market's revenue R_j > 0")
    root = np.sqrt(revenue)
    b = (np.asarray(P, dtype=float).T @ flow) / (root[:, None] * root[None, :])
    mu, u = np.linalg.eigh((b + b.T) / 2.0)                 # ascending
    vl = root[:, None] * u                                  # columns: left eigenvectors of QP
    classes: list[dict] = []
    members: list[int] = []
    for idx in range(len(mu)):
        if mu[idx] > drop_above:
            continue
        if members and mu[idx] - mu[members[0]] > tol:
            classes.append(_class(mu, vl, members))
            members = []
        members.append(idx)
    if members:
        classes.append(_class(mu, vl, members))
    return classes


def _class(mu, vl, members) -> dict:
    pats = vl[:, members].T
    pats = pats / np.linalg.norm(pats, axis=1, keepdims=True)
    return {"mu": float(mu[members].mean()), "patterns": pats}


def _kept_pairs(log_price, log_revenue, money_dev) -> np.ndarray:
    """(T - 1,) bool: lag pair (t - 1, t) is kept when every market is finite in all three
    inputs at both t - 1 and t."""
    ok = np.ones(np.shape(log_price)[0], dtype=bool)
    for a in (log_price, log_revenue, money_dev):
        ok &= np.isfinite(np.asarray(a, dtype=float)).all(axis=1)
    return ok[:-1] & ok[1:]


def dropped_pairs(log_price, log_revenue, money_dev) -> int:
    """The lag pairs `class_multiplier(..., drop_nonfinite=True)` drops."""
    return int((~_kept_pairs(log_price, log_revenue, money_dev)).sum())


def class_multiplier(log_price, log_revenue, money_dev, patterns, *,
                     drop_nonfinite: bool = False) -> float:
    """OLS of the revenue coordinate at t on the price and money coordinates at t-1, stacked over
    the class's patterns (no intercept: inputs are deviations). Returns the price coefficient;
    nan if the regression is singular. Inputs are (T, K); patterns (m, K).

    With `drop_nonfinite`, every lag pair (t - 1, t) in which some market is not finite in any of
    the three inputs at t - 1 or t is left out (a month with no revenue at a market, say); with
    all inputs finite the result is the same as without it."""
    pats = np.asarray(patterns, dtype=float)
    lp, lr, md = (np.asarray(a, dtype=float) for a in (log_price, log_revenue, money_dev))
    keep = slice(None)
    if drop_nonfinite:
        keep = _kept_pairs(lp, lr, md)
        lp, lr, md = (np.where(np.isfinite(a), a, 0.0) for a in (lp, lr, md))  # dropped anyway
    price = lp @ pats.T
    rev = lr @ pats.T
    money = md @ pats.T
    y = rev[1:][keep].ravel()
    x = np.column_stack([price[:-1][keep].ravel(), money[:-1][keep].ravel()])
    if y.size < 3 or np.linalg.matrix_rank(x) < 2:
        return float("nan")
    return float(np.linalg.lstsq(x, y, rcond=None)[0][0])


def s1_class_passes(multipliers, s: float, mus, n_se: float = 3.0) -> bool:
    """S1 for one class: the mean multiplier over seeds is within `n_se` standard errors of
    -s (1 - mu), mu the mean over seeds."""
    m = np.asarray(multipliers, dtype=float)
    predicted = -s * (1.0 - float(np.mean(mus)))
    gap = gap_in_se(m, np.full(m.size, predicted), paired=True)
    return bool(abs(gap) <= n_se) if not math.isnan(gap) else False


def onset(values_by_s, mark: float, above: bool, min_seeds: int = 3):
    """Smallest s at which at least `min_seeds` seeds cross `mark` (above: value > mark, else
    value < mark). (s, "") if so; (lowest s, "at or below") if crossed already at the lowest s;
    (None, "above") if never."""
    grid = sorted(values_by_s)
    for s in grid:
        v = np.asarray(values_by_s[s], dtype=float)
        n = int((v > mark).sum() if above else (v < mark).sum())
        if n >= min_seeds:
            return (s, "at or below") if s == grid[0] else (s, "")
    return (None, "above")


def _interval(result, grid):
    s, note = result
    if note == "":
        return s, s
    if note == "at or below":
        return -math.inf, s
    return grid[1] + _EPS, math.inf          # "above": strictly past the top of the grid


def s2_passes(onset_result, predicted: float, grid, tol: float = 0.05) -> bool:
    """S2: the onset is within `tol` of the prediction. An onset known only as a bound passes
    unless the bound excludes [predicted - tol, predicted + tol]."""
    lo, hi = _interval(onset_result, grid)
    return lo <= predicted + tol and hi >= predicted - tol


def s3_order(onsets, grid=(0.85, 1.20)) -> str:
    """S3: the star's onset above the ring's and the complete graph's (keys "star", "ring",
    "complete"). "passes" if the bounds put the star above both; "fails" if they put it at or
    below one; else "not decided"."""
    star_lo, star_hi = _interval(onsets["star"], grid)
    others = [_interval(onsets[k], grid) for k in ("ring", "complete")]
    if all(star_lo > hi for _, hi in others):
        return "passes"
    if any(star_hi <= lo for lo, _ in others):
        return "fails"
    return "not decided"


def read_swing_verdict(class_rows, s2, s3: str, share: float = 0.9, limit: float = 0.75) -> str:
    """Spec 7. class_rows: dicts with "s", "mu", "passes". S1 holds if at least `share` of the
    classes with s (1 - mu) <= `limit` pass. "holds" if S1, all of S2 and S3 pass; "holds where
    linear" if S1 passes and anything in S2 or S3 is not a pass (fails, or S3 "not decided": it is
    neither a pass nor a fail, and does not override S1's pass); "fails" if S1 does not pass."""
    tested = [r for r in class_rows if r["s"] * (1.0 - r["mu"]) <= limit]
    s1 = bool(tested) and sum(bool(r["passes"]) for r in tested) / len(tested) >= share
    s2_ok = all(s2.values())
    if s1 and s2_ok and s3 == "passes":
        return "holds"
    if s1:
        return "holds where linear"
    return "fails"

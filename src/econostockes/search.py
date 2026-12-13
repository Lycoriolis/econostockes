"""Tools for searching dial space: sampling, noise-aware domination, sensitivity."""

import numpy as np
from scipy import stats


def latin_hypercube(
    n: int, bounds: dict[str, tuple[float, float]], rng: np.random.Generator
) -> dict[str, np.ndarray]:
    """`n` samples; each dial's values are one uniform draw per equal-width stratum, shuffled."""
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError(f"n must be a positive integer, got {n!r}")
    out = {}
    for name, (lo, hi) in bounds.items():
        if not (np.isfinite(lo) and np.isfinite(hi) and lo < hi):
            raise ValueError(f"bounds for {name} must be finite with low < high, got {(lo, hi)!r}")
        u = (np.arange(n) + rng.uniform(size=n)) / n
        out[name] = lo + (hi - lo) * rng.permutation(u)
    return out


def dominates(
    a_mean: np.ndarray, a_sd: np.ndarray, b_mean: np.ndarray, b_sd: np.ndarray
) -> bool:
    """Whether `a` beats `b` on maximised objectives beyond their noise.

    `a` dominates when `a_mean >= b_mean - tol` everywhere and `a_mean > b_mean + tol`
    somewhere, with `tol = max(a_sd, b_sd)` elementwise. Any `nan` gives `False`.
    """
    arrays = [np.asarray(x, dtype=float) for x in (a_mean, a_sd, b_mean, b_sd)]
    if any(np.isnan(x).any() for x in arrays):
        return False
    a_mean, a_sd, b_mean, b_sd = arrays
    tol = np.maximum(a_sd, b_sd)
    return bool(np.all(a_mean >= b_mean - tol) and np.any(a_mean > b_mean + tol))


def frontier(means: np.ndarray, sds: np.ndarray) -> np.ndarray:
    """Sorted indices of rows of `means` (n, m) that no other row dominates.

    A row containing `nan` (in `means` or `sds`) is never on the frontier and never
    dominates another row.

    Dominance within noise is not transitive and can close into rings (a dominates b, b
    dominates c, c dominates a). A point that only its own ring dominates stays off the
    frontier. When that leaves no row at all although some row is valid, the frontier is
    the top rings: the rows of the strongly connected parts of the dominance graph that no
    row outside them dominates. That is a guard, so that a set of points always has a
    frontier; whenever the rule leaves a point, the rule's frontier is returned.
    """
    means = np.asarray(means, dtype=float)
    sds = np.asarray(sds, dtype=float)
    if means.ndim != 2 or means.shape != sds.shape:
        raise ValueError("means and sds must be 2-D arrays of the same shape")
    valid = ~(np.isnan(means).any(axis=1) | np.isnan(sds).any(axis=1))
    keep = []
    for i in np.flatnonzero(valid):
        if not any(
            dominates(means[j], sds[j], means[i], sds[i])
            for j in np.flatnonzero(valid)
            if j != i
        ):
            keep.append(i)
    if keep or not valid.any():
        return np.array(keep, dtype=int)
    rows = np.flatnonzero(valid)
    # reach[a, b]: a chain of dominance leads from row a to row b (Warshall's closure)
    reach = np.array([[a != b and dominates(means[a], sds[a], means[b], sds[b])
                       for b in rows] for a in rows])
    for k in range(len(rows)):
        reach |= np.outer(reach[:, k], reach[k, :])
    # b is in a top ring when every row that reaches b is reached from b
    top = [b for b in range(len(rows)) if np.all(~reach[:, b] | reach[b, :])]
    return rows[top]


def sensitivity(
    dials: dict[str, np.ndarray], objective: np.ndarray
) -> dict[str, dict[str, float]]:
    """Per dial, the Spearman correlation and standardised regression coefficient (`src`).

    Rows where the objective or any non-empty dial is `nan` are dropped. A dial that is
    all `nan` or constant over the remaining rows is unusable: `nan` results and
    `"usable": False`, and it is left out of the single joint least-squares fit of the
    standardised objective on the standardised usable dials. A constant objective gives
    `nan` for every result.
    """
    y = np.asarray(objective, dtype=float)
    cols = {k: np.asarray(v, dtype=float) for k, v in dials.items()}
    for k, v in cols.items():
        if v.shape != y.shape:
            raise ValueError(f"dial {k} has shape {v.shape}, objective has {y.shape}")
    keep = ~np.isnan(y)
    for v in cols.values():
        if not np.isnan(v).all():
            keep &= ~np.isnan(v)
    y = y[keep]
    usable = [k for k, v in cols.items() if keep.any() and np.ptp(v[keep]) > 0]
    nan = float("nan")
    out = {k: {"spearman": nan, "src": nan, "usable": k in usable} for k in cols}
    if not usable or y.size == 0 or np.ptp(y) == 0:
        return out
    zy = (y - y.mean()) / y.std()
    z = np.column_stack([(cols[k][keep] - cols[k][keep].mean()) / cols[k][keep].std()
                         for k in usable])
    coef = np.linalg.lstsq(z, zy, rcond=None)[0]
    for k, c in zip(usable, coef):
        out[k]["src"] = float(c)
        out[k]["spearman"] = float(stats.spearmanr(cols[k][keep], y).statistic)
    return out

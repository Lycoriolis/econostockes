"""Explaining a per-market quantity by other per-market properties."""

import numpy as np
from scipy import stats


def standardise_within(values: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Subtract each group's mean and divide by its population standard deviation.

    A group whose values are all equal (or have no finite value) becomes all `nan`.
    Non-finite inputs stay `nan` and are ignored when computing group statistics.
    """
    values = np.asarray(values, dtype=float)
    groups = np.asarray(groups)
    if values.shape != groups.shape:
        raise ValueError("values and groups must have the same shape")
    out = np.full(values.shape, np.nan)
    for g in np.unique(groups):
        in_group = groups == g
        ok = in_group & np.isfinite(values)
        if not ok.any():
            continue
        sd = values[ok].std()
        if sd == 0:
            continue
        out[ok] = (values[ok] - values[ok].mean()) / sd
    return out


def _r2(y: np.ndarray, design: np.ndarray) -> tuple[float, np.ndarray]:
    """R-squared and coefficients of a least-squares fit; `nan` R-squared if y is constant."""
    coef = np.linalg.lstsq(design, y, rcond=None)[0]
    ss_tot = float(((y - y.mean()) ** 2).sum())
    if ss_tot == 0:
        return float("nan"), coef
    ss_res = float(((y - design @ coef) ** 2).sum())
    return 1.0 - ss_res / ss_tot, coef


def explain(target: np.ndarray, covariates: dict[str, np.ndarray]) -> dict:
    """How much of `target` is explained by each covariate, alone and jointly.

    Rows where the target or any usable covariate is `nan` are dropped. A covariate
    that is entirely `nan`, or constant over the remaining rows, is listed in
    `unusable`, gets `nan` results and is left out of the joint fit. The joint fit
    standardises each covariate and includes an intercept.
    """
    target = np.asarray(target, dtype=float)
    cov = {k: np.asarray(v, dtype=float) for k, v in covariates.items()}
    for name, v in cov.items():
        if v.shape != target.shape:
            raise ValueError(f"covariate {name} has shape {v.shape}, target has {target.shape}")

    candidates = [k for k, v in cov.items() if not np.isnan(v).all()]
    keep = ~np.isnan(target)
    for k in candidates:
        keep &= ~np.isnan(cov[k])
    n = int(keep.sum())
    y = target[keep]

    usable = [k for k in candidates if n > 0 and np.ptp(cov[k][keep]) > 0]
    unusable = [k for k in cov if k not in usable]
    if n < len(usable) + 2:
        raise ValueError(f"target has {n} complete rows, need at least {len(usable) + 2}")

    nan = float("nan")
    spearman = {k: nan for k in cov}
    r2_each = {k: nan for k in cov}
    coefficients = {k: nan for k in cov}
    r2_all = nan
    y_varies = np.ptp(y) > 0

    for k in usable:
        x = cov[k][keep]
        if y_varies:
            spearman[k] = float(stats.spearmanr(x, y).statistic)
        r2_each[k] = _r2(y, np.column_stack([np.ones(n), x]))[0]

    if usable:
        z = np.column_stack([(cov[k][keep] - cov[k][keep].mean()) / cov[k][keep].std() for k in usable])
        r2_all, coef = _r2(y, np.column_stack([np.ones(n), z]))
        r2_all = float(r2_all)
        for k, c in zip(usable, coef[1:]):
            coefficients[k] = float(c)

    return {
        "n": n,
        "spearman": spearman,
        "r2_each": r2_each,
        "r2_all": r2_all,
        "coefficients": coefficients,
        "unusable": unusable,
    }

"""Inequality and mobility metrics for wealth distributions."""

import math

import numpy as np
from scipy import stats


def _validate_wealth(wealth: np.ndarray, name: str = "wealth") -> np.ndarray:
    """Return `wealth` as a 1-D float array, or raise ValueError naming `name`."""
    w = np.asarray(wealth, dtype=float)
    if w.ndim != 1 or w.size == 0:
        raise ValueError(f"{name} must be a non-empty 1-D array")
    if not np.all(np.isfinite(w)):
        raise ValueError(f"{name} must contain only finite values")
    if np.any(w < 0):
        raise ValueError(f"{name} must be non-negative")
    return w


def _validate_positive_total(w: np.ndarray) -> None:
    if w.sum() <= 0:
        raise ValueError("wealth must have a positive total")


def gini(wealth: np.ndarray) -> float:
    """Gini coefficient of a wealth distribution."""
    w = np.sort(_validate_wealth(wealth))
    _validate_positive_total(w)
    n = w.size
    ranks = np.arange(1, n + 1)
    return float(2.0 * np.sum(ranks * w) / (n * w.sum()) - (n + 1) / n)


def top_share(wealth: np.ndarray, fraction: float) -> float:
    """Share of total wealth held by the richest `fraction` of agents."""
    w = _validate_wealth(wealth)
    if not 0.0 < fraction <= 1.0:
        raise ValueError(f"fraction must be in (0, 1], got {fraction}")
    _validate_positive_total(w)
    k = math.ceil(fraction * w.size)
    return float(np.sort(w)[-k:].sum() / w.sum())


def hill_exponent(wealth: np.ndarray, tail_fraction: float = 0.05) -> float:
    """Hill estimate of the Pareto exponent alpha, where P(W > w) ~ w^(-alpha)."""
    w = _validate_wealth(wealth)
    if not 0.0 < tail_fraction < 1.0:
        raise ValueError(f"tail_fraction must be in (0, 1), got {tail_fraction}")
    _validate_positive_total(w)
    k = math.ceil(tail_fraction * w.size)
    if k >= w.size:
        raise ValueError("tail_fraction leaves no observation as tail threshold")
    ordered = np.sort(w)[::-1]
    threshold = ordered[k]
    if threshold <= 0:
        raise ValueError("wealth tail threshold must be positive")
    log_excess = np.sum(np.log(ordered[:k] / threshold))
    if log_excess <= 0:
        raise ValueError("wealth tail has no spread above the threshold")
    return float(k / log_excess)


def rank_mobility(before: np.ndarray, after: np.ndarray) -> float:
    """Mobility as 1 minus the Spearman rank correlation of two wealth vectors."""
    b = _validate_wealth(before, "before")
    a = _validate_wealth(after, "after")
    if b.size != a.size:
        raise ValueError("before and after must have the same length")
    if b.size < 2 or np.ptp(b) == 0 or np.ptp(a) == 0:
        raise ValueError("before and after must each have at least two distinct values")
    return float(1.0 - stats.spearmanr(b, a).statistic)

"""Criterion A (dynamical realism) scores of Stage 4: MMD misspecification distance with a
predictive envelope, and the predictive log score (design §6 Stage 4, ruling R7).

Both compare the observed summary vector (`summaries.flow_summaries`, J-based, ruling R24)
with a model's predictive sample of summary vectors: the posterior predictive of an ABC fit
(`compare.posterior_predictive`) or, for the agent model M4, its fixed bank (zero fitted).

MMD. Gaussian kernel k(a, b) = exp(-||a - b||_w^2 / (2 h^2)) on the weighted summaries
(||v||_w^2 = sum_k w_k v_k^2, the same weights as the ABC distance). The bandwidth h is an
argument (Stage 0 freezes it; `median_bandwidth` gives the median heuristic). `mmd2(x, y)` is
the unbiased two-sample estimate; a sample of one point uses k(y, y) = 1 for its own term.
`mmd_check` scores the single observed vector against the model sample:
    value = 1 + mean_{i != j} k(x_i, x_j) - 2 mean_i k(y, x_i).
Envelope: the same statistic with each model draw in turn playing the observed vector against
the other n - 1 draws (leave one out). The pre-registered envelope is the `quantile` of these n
values; the observed vector is outside (misspecified) when its value exceeds it
(`nulls.null_test`, rank p-value). This calibrates the bias of the one-point statistic.

Log score. The Gaussian synthetic likelihood (Wood 2010): log N(s_obs; mean, Sigma) of the
model sample, over the summaries with positive weight, with Sigma shrunk towards its diagonal,
Sigma_s = (1 - shrinkage) Sigma + shrinkage diag(Sigma) (`shrinkage` is an argument, Stage 0).
Higher is better. Only components with w_k > 0 enter; their values are not rescaled, so scores
of different models on the same summaries and weights are comparable. A component with zero
variance in the model sample (a point mass) raises ValueError: weight it 0 for every model.

A fitted model's posterior predictive uses the observed data twice (fit, then score); the
agent-model bank does not. Read in-sample Criterion A values with that in mind.
"""

from dataclasses import dataclass

import numpy as np
from scipy import stats
from scipy.spatial.distance import cdist, pdist

from econostockes.discovery.nulls import null_test

__all__ = ["MMDCheck", "gaussian_log_score", "median_bandwidth", "mmd2", "mmd_check"]


def _scaled(x, weights) -> np.ndarray:
    x = np.atleast_2d(np.asarray(x, dtype=float))
    w = np.asarray(weights, dtype=float)
    if w.shape != (x.shape[1],) or np.any(w < 0) or not np.isfinite(w).all():
        raise ValueError(f"weights must be {x.shape[1]} finite non-negative values")
    if not np.isfinite(x).all():
        raise ValueError("summaries must be finite (drop failed rollouts first)")
    return x * np.sqrt(w)


def median_bandwidth(x, *, weights) -> float:
    """Median weighted Euclidean distance between distinct rows of x (the median heuristic)."""
    d = pdist(_scaled(x, weights))
    h = float(np.median(d))
    if not h > 0:
        raise ValueError("median distance is 0")
    return h


def _gram(a, b, h):
    return np.exp(-cdist(a, b, "sqeuclidean") / (2 * h * h))


def _within(K: np.ndarray) -> float:
    n = len(K)
    return 1.0 if n == 1 else float((K.sum() - np.trace(K)) / (n * (n - 1)))


def mmd2(x, y, *, bandwidth: float, weights) -> float:
    """Unbiased squared MMD between samples x (n, K) and y (m, K)."""
    if not bandwidth > 0:
        raise ValueError("bandwidth must be positive")
    xs, ys = _scaled(x, weights), _scaled(y, weights)
    return (_within(_gram(xs, xs, bandwidth)) + _within(_gram(ys, ys, bandwidth))
            - 2 * float(_gram(xs, ys, bandwidth).mean()))


@dataclass(frozen=True)
class MMDCheck:
    """value: MMD^2 of the observed vector; envelope: quantile of the leave-one-out values."""

    value: float
    envelope: float
    quantile: float
    p_value: float
    n: int
    outside: bool


def mmd_check(observed, sample, *, bandwidth: float, weights, quantile: float) -> MMDCheck:
    """The observed summary vector against a model's predictive sample, with its envelope."""
    if not bandwidth > 0:
        raise ValueError("bandwidth must be positive")
    xs = _scaled(sample, weights)
    ys = _scaled(observed, weights)
    n = len(xs)
    if n < 3 or len(ys) != 1:
        raise ValueError("need one observed vector and at least 3 model draws")
    K = _gram(xs, xs, bandwidth)
    np.fill_diagonal(K, 0.0)
    total, rows = K.sum(), K.sum(axis=1)
    value = 1.0 + total / (n * (n - 1)) - 2 * float(_gram(ys, xs, bandwidth).mean())
    loo = 1.0 + (total - 2 * rows) / ((n - 1) * (n - 2)) - 2 * rows / (n - 1)
    test = null_test(value, loo, quantile=quantile)
    return MMDCheck(value=float(value), envelope=test.threshold, quantile=test.quantile,
                    p_value=test.p_value, n=n, outside=test.beats)


def gaussian_log_score(observed, sample, *, weights, shrinkage: float) -> float:
    """log N(observed; mean, shrunk covariance) of the sample, over summaries with w > 0."""
    if not 0 <= shrinkage <= 1:
        raise ValueError("shrinkage must be in [0, 1]")
    w = np.asarray(weights, dtype=float)
    _scaled(sample, w)
    keep = w > 0
    x = np.atleast_2d(np.asarray(sample, dtype=float))[:, keep]
    y = np.asarray(observed, dtype=float)[keep]
    if not np.isfinite(y).all():
        raise ValueError("the observed summary must be finite")
    if len(x) <= x.shape[1]:
        raise ValueError(f"need more than {x.shape[1]} model draws for the covariance")
    cov = np.atleast_2d(np.cov(x, rowvar=False))
    flat = np.flatnonzero(keep)[np.diag(cov) <= 0]
    if len(flat):
        raise ValueError(f"summaries {flat.tolist()} have zero variance in the model sample (a "
                         "point mass, such as an AR(2) angle with only real roots); the Gaussian "
                         "log score is undefined for them: give them weight 0")
    cov = (1 - shrinkage) * cov + shrinkage * np.diag(np.diag(cov))
    return float(stats.multivariate_normal(x.mean(axis=0), cov).logpdf(y))

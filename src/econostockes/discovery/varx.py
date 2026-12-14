"""M3: the matched VARX baseline on the eight sector inflows (design §6 Stage 3 test 3, Stage 4).

Model, for sector i at target quarter t (slack node excluded):

    J_i,t = c_i + sum_{l=1..p} sum_j A_l[i, j] J_j,t-l + b_i S_i,t-1 + d_i / spread_t-1 + e_i,t,
    e_t ~ N(0, Sigma) (8 x 8).

The exogenous terms are lagged, like every fluid contender. S_t cannot enter the equation for
J_t: S_t = Delta(FL^A - FL^L)_t / Y_t + J_t holds by construction, so S_t contains J_t. In a
forecast S_t0+k comes from the shared exogenous forecast (`forecast.forecast_exogenous`), never
from data.

Selection (`fit_varx`): edges and lag order by one sparsity criterion, on one estimation sample
(quarters max(lags) .. end, so every p is scored on the same rows).
- Edges. For each p in `lags`, each equation keeps its intercept and selects among its
  K = 8 p + 2 candidate regressors. Forward stepwise regression (Gram-Schmidt, so each step is
  exact OLS) builds the path. The path is cut at the minimum of the extended BIC
  n log(RSS / n) + (k + 1) log n + 2 gamma log C(K, k) (Chen & Chen 2008; gamma = `ebic_gamma`,
  which must be > 0, ruling R22). Its penalty per parameter per observation is the
  O(log N / N) of the plan. The selected support is refitted by OLS.
- Lag order. The p with the smallest summed equation criterion wins; ties go to the smaller p.
  gamma > 0 charges the candidate-set size. Without it (the plain BIC, gamma = 0) a larger
  candidate set can only lower the criterion through chance selections: in planted VARX(1)
  and VARX(2) worlds it chose p = 4 in 17 of 20 seeds each, so gamma <= 0 is refused.
- A p is skipped when the dense VARX(p) could not be fitted (n <= K + 1 observations per
  equation), because the BIC path is then not trustworthy near saturation.
- A dense multivariate BIC was tried first and rejected. A sparse lag-2 structure (8 useful
  coefficients in 64) could never pay for the 64 coefficients the dense criterion charges.

Ridge fallback. The ridge is used:
- when `method="ridge"`;
- when no p in `lags` is feasible;
- when the selected model is explosive (spectral radius of the companion matrix >= 1), which
  free simulation cannot use.
The ridge fits each equation on all candidates of the lag order chosen above (the smallest p
in `lags` when none is feasible). Columns are standardised; the intercept is not penalised;
lambda is chosen per equation by generalised cross-validation. A ridge fit is not forced to be
stable: `spectral_radius` reports it. The parameter count of
a ridge fit is its effective degrees of freedom.

`n_params` counts the mean coefficients (intercepts and nonzero slopes, or the ridge's effective
degrees of freedom); `n_cov_params` = 36 counts the noise covariance. Later comparisons match
complexity on these.

Forecasting (`simulate_varx`, `varx_forecaster`). Free simulation from the cut panel:
- J_t0-p+1 .. J_t0 come from data; later lags are simulated.
- The exogenous terms at step k use S, spread of quarter t0+k-1: data for k = 1, exogenous
  path m for k >= 2.
- The shocks are N(0, Sigma).
`varx_forecaster` refits the VARX at every origin on the cut panel; it takes the holdout
unlock from the harness (`exog.allow_holdout`), so the final evaluation sets it once.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from econostockes.discovery.forecast import (
    ExogenousForecast,
    Forecaster,
    check_holdout,
    gaussian_draws,
)
from econostockes.discovery.panel import DiscoveryPanel

N = 8
LAGS = (1, 2, 4)
METHODS = ("bic", "ridge")
_RIDGE_GRID = np.logspace(-4, 4, 81)
_COLLINEAR = 1e-10

__all__ = ["LAGS", "VARXFit", "fit_varx", "simulate_varx", "varx_forecaster"]


@dataclass(frozen=True)
class VARXFit:
    """A fitted VARX. A[l][i][j] is the coefficient of J_j,t-1-l in the equation of J_i,t.

    criterion: str(p) -> summed equation-wise extended BIC of the selected sparse VARX(p)
    (None when p is not feasible on the sample).
    support: per equation, the names of the selected regressors ("J{j}_lag{l}", "S", "inv_spread").
    """

    p: int
    lags: list[int]
    criterion: dict
    method: str
    fallback_reason: str | None
    ebic_gamma: float
    sample: list[str]
    n_obs: int
    intercept: list[float]
    A: list
    b_source: list[float]
    d_inv_spread: list[float]
    sigma: list
    support: list
    n_params: float
    n_cov_params: int
    spectral_radius: float
    ridge_lambda: list[float] | None


def _regressor_names(p: int) -> list[str]:
    return [f"J{j}_lag{lag}" for lag in range(1, p + 1) for j in range(N)] + ["S", "inv_spread"]


def _candidates(J, S, spread, rows, p, i) -> np.ndarray:
    """(n, 8 p + 2): J_t-1 .. J_t-p (all sectors), S_i,t-1, 1 / spread_t-1 for target rows."""
    cols = [J[rows - lag] for lag in range(1, p + 1)]
    cols += [S[rows - 1, i][:, None], (1.0 / spread[rows - 1])[:, None]]
    return np.hstack(cols)


def _ols(X: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """Intercept, slopes and residuals of y on [1, X]."""
    Z = np.column_stack([np.ones(len(y)), X])
    coef = np.linalg.lstsq(Z, y, rcond=None)[0]
    return float(coef[0]), coef[1:], y - Z @ coef


def _stepwise_ebic(X: np.ndarray, y: np.ndarray, gamma: float) -> tuple[list[int], float]:
    """Forward stepwise path (exact OLS at each step) cut at its minimum extended BIC."""
    n, K = X.shape
    q = X - X.mean(axis=0)
    r = y - y.mean()
    norms0 = (q**2).sum(axis=0)
    order, path_rss = [], [float(r @ r)]
    for _ in range(min(K, n - 2)):
        nq = (q**2).sum(axis=0)
        usable = (nq > _COLLINEAR * np.maximum(norms0, 1e-300)) & ~np.isin(np.arange(K), order)
        if not usable.any():
            break
        gain = np.where(usable, (q.T @ r) ** 2 / np.where(usable, nq, 1.0), -np.inf)
        j = int(np.argmax(gain))
        u = q[:, j] / np.sqrt(nq[j])
        r = r - (u @ r) * u
        q = q - np.outer(u, u @ q)
        order.append(j)
        path_rss.append(float(r @ r))

    def ebic(k):
        return (n * math.log(max(path_rss[k], 1e-300) / n) + (k + 1) * math.log(n)
                + 2 * gamma * (math.lgamma(K + 1) - math.lgamma(k + 1) - math.lgamma(K - k + 1)))

    best = min(range(len(path_rss)), key=ebic)
    return sorted(order[:best]), ebic(best)


def _ridge(X: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray, float, float]:
    """Intercept, slopes, lambda and effective degrees of freedom (with intercept), by GCV."""
    n = len(y)
    mx, sx = X.mean(axis=0), X.std(axis=0)
    keep = sx > 0
    Z = (X[:, keep] - mx[keep]) / sx[keep]
    yc = y - y.mean()
    U, d, Vt = np.linalg.svd(Z, full_matrices=False)
    uy = U.T @ yc
    best = None
    for lam in _RIDGE_GRID * n:
        shrink = d**2 / (d**2 + lam)
        df = 1.0 + shrink.sum()
        rss = float(((yc - U @ (shrink * uy)) ** 2).sum())
        gcv = n * rss / (n - df) ** 2 if n > df else np.inf
        if best is None or gcv < best[0]:
            best = (gcv, lam, df)
    _, lam, df = best
    beta_z = Vt.T @ (d / (d**2 + lam) * uy)
    slopes = np.zeros(X.shape[1])
    slopes[keep] = beta_z / sx[keep]
    return float(y.mean() - mx @ slopes), slopes, float(lam), float(df)


def _companion_radius(A: np.ndarray) -> float:
    p = len(A)
    top = np.hstack(list(A))
    comp = np.vstack([top, np.eye(N * (p - 1), N * p)]) if p > 1 else top
    return float(np.abs(np.linalg.eigvals(comp)).max())


def _unpack(coefs: list[np.ndarray], p: int):
    """Per-equation slope vectors -> A (p, 8, 8), b (8,), d (8,)."""
    A = np.zeros((p, N, N))
    for i, c in enumerate(coefs):
        A[:, i, :] = c[:N * p].reshape(p, N)
    return A, np.array([c[N * p] for c in coefs]), np.array([c[N * p + 1] for c in coefs])


def fit_varx(panel: DiscoveryPanel, *, lags: Sequence[int] = LAGS, ebic_gamma: float,
             method: str = "bic", allow_holdout: bool = False) -> VARXFit:
    """Fit the VARX on every quarter of `panel` (cut it at the origin first to forecast)."""
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    lags = sorted({int(p) for p in lags})
    if not lags or lags[0] < 1:
        raise ValueError("lags must be >= 1")
    if not ebic_gamma > 0:
        raise ValueError("ebic_gamma must be > 0: at 0 the criterion favours the largest lag set")
    check_holdout(panel.quarters, allow_holdout)
    J, S, spread = panel.J[:, :N], panel.S, panel.spread
    rows = np.arange(lags[-1], len(J))
    if len(rows) < 3:
        raise ValueError(f"{len(J)} quarters leave fewer than 3 observations at lag {lags[-1]}")
    if not (np.isfinite(J).all() and np.isfinite(S).all() and (spread > 0).all()):
        raise ValueError("J, S must be finite and the spread positive")
    n = len(rows)
    sparse, criterion = {}, {}
    for p in lags:
        if n <= 1 + N * p + 2:
            criterion[str(p)] = None
            continue
        Xs = [_candidates(J, S, spread, rows, p, i) for i in range(N)]
        sel = [_stepwise_ebic(X, J[rows, i], ebic_gamma) for i, X in enumerate(Xs)]
        sparse[p] = (Xs, [s for s, _ in sel])
        criterion[str(p)] = float(sum(c for _, c in sel))
    reason = None
    if sparse:
        p = min(sparse, key=lambda q: (criterion[str(q)], q))
    else:
        p, reason = lags[0], "no lag order is feasible on this sample"
    names = _regressor_names(p)
    Xs = sparse[p][0] if p in sparse else [_candidates(J, S, spread, rows, p, i) for i in range(N)]
    ys = [J[rows, i] for i in range(N)]

    lambdas = None
    if method == "bic" and reason is None:
        intercepts, coefs, support = [], [], []
        for X, y, sel in zip(Xs, ys, sparse[p][1]):
            c0, slopes, _ = _ols(X[:, sel], y)
            full = np.zeros(X.shape[1])
            full[sel] = slopes
            intercepts.append(c0)
            coefs.append(full)
            support.append([names[j] for j in sel])
        A, b, d = _unpack(coefs, p)
        radius = _companion_radius(A)
        if radius >= 1:
            reason = f"selected VARX({p}) is explosive (spectral radius {radius:.3f})"
        n_params = float(N + sum(len(s) for s in support))
    if method == "ridge" or reason is not None:
        intercepts, coefs, lambdas, dfs = [], [], [], []
        for X, y in zip(Xs, ys):
            c0, slopes, lam, df = _ridge(X, y)
            intercepts.append(c0)
            coefs.append(slopes)
            lambdas.append(lam)
            dfs.append(df)
        support = [list(names) for _ in range(N)]
        A, b, d = _unpack(coefs, p)
        radius = _companion_radius(A)
        n_params = float(sum(dfs))
    resid = np.column_stack([y - c0 - X @ c for X, y, c0, c in zip(Xs, ys, intercepts, coefs)])
    return VARXFit(
        p=p, lags=lags, criterion=criterion, method="ridge" if lambdas is not None else "bic",
        fallback_reason=reason, ebic_gamma=float(ebic_gamma),
        sample=[panel.quarters[rows[0]], panel.quarters[rows[-1]]], n_obs=n,
        intercept=[float(v) for v in intercepts], A=A.tolist(), b_source=b.tolist(),
        d_inv_spread=d.tolist(), sigma=(resid.T @ resid / n).tolist(), support=support,
        n_params=n_params, n_cov_params=N * (N + 1) // 2, spectral_radius=radius,
        ridge_lambda=lambdas)


def simulate_varx(fit: VARXFit, info: DiscoveryPanel, exog: ExogenousForecast,
                  rng: np.random.Generator) -> np.ndarray:
    """(n_paths, H, 8) free-simulation paths of J after the last quarter of `info`."""
    p, n_paths, H = fit.p, exog.n_paths, exog.horizon
    if len(info.quarters) < p:
        raise ValueError(f"need {p} quarters of history")
    A = np.asarray(fit.A)
    c, b, d = (np.asarray(v) for v in (fit.intercept, fit.b_source, fit.d_inv_spread))
    state = np.broadcast_to(info.J[-p:, :N], (n_paths, p, N)).copy()     # oldest first
    shocks = gaussian_draws(np.asarray(fit.sigma), (n_paths, H), rng)
    out = np.empty((n_paths, H, N))
    for k in range(H):
        s_lag = info.S[-1] if k == 0 else exog.S[:, k - 1]
        spread_lag = info.spread[-1] if k == 0 else exog.spread[:, k - 1, None]
        new = (c + sum(state[:, p - 1 - lag] @ A[lag].T for lag in range(p)) + b * s_lag
               + d / spread_lag + shocks[:, k])
        out[:, k] = new
        state = np.concatenate([state[:, 1:], new[:, None]], axis=1)
    return out


def varx_forecaster(**fit_kwargs) -> Forecaster:
    """A forecaster that refits the VARX on the cut panel at every origin (keywords of fit_varx).

    The holdout unlock comes from the harness through `exog.allow_holdout`, not from here.
    """
    if "allow_holdout" in fit_kwargs:
        raise ValueError("pass allow_holdout to forecast_origin / rolling_forecasts instead")

    def forecast(info: DiscoveryPanel, exog: ExogenousForecast, rng: np.random.Generator):
        fit = fit_varx(info, allow_holdout=exog.allow_holdout, **fit_kwargs)
        return simulate_varx(fit, info, exog, rng)
    return forecast

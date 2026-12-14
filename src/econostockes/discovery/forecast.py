"""Rolling-origin free simulation shared by every model (design §6 Stage 3 test 3, Criterion B).

Symmetric conditioning on t0 information. At each origin t0 the panel is cut at t0
(`panel_until`), and only that cut panel reaches the forecasters: a model cannot read a quarter
after t0. The exogenous inputs over the horizon (sources S, dilution g, the Baa-10y spread) come
from one exogenous forecast fitted on the cut panel (`forecast_exogenous`). The same
`ExogenousForecast` object, path for path, goes to every model at that origin. No model gets
realised future values.

A forecaster is a callable `f(info, exog, rng) -> paths`:
- `info` is the cut DiscoveryPanel, whose last quarter is t0.
- `paths` is (n_paths, H, 8): the inflows J_t0+1 .. J_t0+H of the eight sectors (slack
  excluded). Path m must use exogenous path m.

The density paths follow from the exact continuity identity
rho_t = (1 - g_t) rho_t-1 - J_t + S_t, started at the observed rho_t0 and driven by the same
exogenous S and g. Every model's rho is therefore built the same way (autonomous rho updates).

Exogenous model (`forecast_exogenous`). z_t = (S_t (8), g_t, log spread_t); log keeps the
simulated spread positive.
- model="ar": each series is an AR(p) with intercept.
- model="var": one VAR(p) over all ten.
Both are fitted by OLS on the cut panel. Shocks are Gaussian with the full residual covariance,
so shocks that are common across sectors stay common.

Scores, per model, target and horizon h, over the origins and the eight sectors. J is the primary
(Criterion B) target; rho is secondary and reported only, since its error adds the shared
S and g forecast errors, and the revaluation forecast error dominates it (ruling R24):
- RMSE of the ensemble mean;
- the ensemble CRPS (`crps_ensemble`, the CRPS of the empirical distribution of the paths).
The per-origin losses (mean over sectors) are kept for the Diebold-Mariano test
(`diebold_mariano`). It uses a rectangular HAC with h - 1 lags (Bartlett if that variance is not
positive), the Harvey-Leybourne-Newbold small-sample factor, and a t(n - 1) reference.

Holdout lock: a panel that reaches past 2014Q4 is refused unless `allow_holdout=True` (only
the final evaluation passes it).
"""

import zlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np
from scipy import stats

from econostockes.discovery.panel import FIT_END, DiscoveryPanel, quarter_index

N_SECTORS = 8
HORIZONS = (1, 2, 4, 8)
EXOGENOUS_MODELS = ("ar", "var")
PRIMARY_TARGET = "J"            # Criterion B is decided on J (ruling R24)
SECONDARY_TARGETS = ("rho",)    # reported only
TARGETS = (PRIMARY_TARGET, *SECONDARY_TARGETS)

__all__ = ["DMTest", "EXOGENOUS_MODELS", "PRIMARY_TARGET", "SECONDARY_TARGETS", "ExogenousForecast", "ForecastScores", "Forecaster",
           "HORIZONS", "check_holdout", "crps_ensemble", "density_paths", "diebold_mariano",
           "forecast_exogenous", "forecast_origin", "gaussian_draws", "panel_until",
           "rolling_forecasts"]


@dataclass(frozen=True, eq=False)
class ExogenousForecast:
    """Exogenous paths for quarters t0+1 .. t0+H: S (n_paths, H, 8); g, spread (n_paths, H).

    `allow_holdout` is the unlock the forecast was made with; forecasters that refit (the VARX)
    pass it on, so the final evaluation sets it once on the harness.
    """

    origin: str
    S: np.ndarray
    g: np.ndarray
    spread: np.ndarray
    p: int
    model: str
    allow_holdout: bool = False

    @property
    def n_paths(self) -> int:
        return self.S.shape[0]

    @property
    def horizon(self) -> int:
        return self.S.shape[1]


Forecaster = Callable[[DiscoveryPanel, ExogenousForecast, np.random.Generator], np.ndarray]


def check_holdout(quarters: Sequence[str], allow_holdout: bool) -> None:
    if not allow_holdout and any(quarter_index(q) > quarter_index(FIT_END) for q in quarters):
        raise RuntimeError(f"panel holds holdout quarters (after {FIT_END}); pass "
                           "allow_holdout=True only for the final evaluation")


def panel_until(panel: DiscoveryPanel, origin: str) -> DiscoveryPanel:
    """The panel cut after quarter `origin` on both the target and the history axis."""
    t = panel.quarters.index(origin) + 1
    h = panel.history_quarters.index(origin) + 1
    cut = {}
    for name in ("rho", "rho_prev", "J", "S", "g", "Y", "spread", "continuity_residual"):
        cut[name] = getattr(panel, name)[:t].copy()
    for name in ("fl_assets", "fl_liabilities", "fu_assets", "fu_liabilities", "gross_saving",
                 "gdp_history", "Y_history", "spread_history"):
        cut[name] = getattr(panel, name)[:h].copy()
    return replace(panel, quarters=list(panel.quarters[:t]),
                   history_quarters=list(panel.history_quarters[:h]), **cut)


def gaussian_draws(cov: np.ndarray, size: tuple, rng: np.random.Generator) -> np.ndarray:
    """N(0, cov) draws of shape size + (k,), through a symmetric square root (PSD-safe)."""
    cov = np.atleast_2d(np.asarray(cov, dtype=float))
    vals, vecs = np.linalg.eigh(0.5 * (cov + cov.T))
    root = vecs * np.sqrt(np.clip(vals, 0.0, None))
    return rng.standard_normal(size + (len(cov),)) @ root.T


# --- the shared exogenous forecast --------------------------------------------------------------

def _lagged(z: np.ndarray, p: int) -> tuple[np.ndarray, np.ndarray]:
    """Targets z_t (t >= p) and regressors [1, z_t-1, ..., z_t-p]."""
    n = len(z) - p
    X = np.column_stack([np.ones(n)] + [z[p - lag:len(z) - lag] for lag in range(1, p + 1)])
    return z[p:], X


def _fit_exogenous(z: np.ndarray, p: int, model: str):
    """Intercept c (k,), lag matrices A (p, k, k) and residual covariance (k, k)."""
    k = z.shape[1]
    y, X = _lagged(z, p)
    n_coef = 1 + (k * p if model == "var" else p)
    if len(y) <= n_coef:
        raise ValueError(f"exogenous {model.upper()}({p}) needs more than {n_coef} quarters, "
                         f"has {len(y)}")
    c, A = np.zeros(k), np.zeros((p, k, k))
    if model == "var":
        B = np.linalg.lstsq(X, y, rcond=None)[0]                     # (1 + k p, k)
        c = B[0]
        for lag in range(p):
            A[lag] = B[1 + lag * k:1 + (lag + 1) * k].T
    else:
        for j in range(k):
            Xj = np.column_stack([X[:, 0]] + [X[:, 1 + lag * k + j] for lag in range(p)])
            b = np.linalg.lstsq(Xj, y[:, j], rcond=None)[0]
            c[j] = b[0]
            A[:, j, j] = b[1:]
    resid = y - (c + sum(z[p - 1 - lag:len(z) - 1 - lag] @ A[lag].T for lag in range(p)))
    return c, A, resid.T @ resid / len(resid)


def forecast_exogenous(info: DiscoveryPanel, *, horizon: int, p: int, n_paths: int,
                       rng: np.random.Generator, model: str = "ar",
                       allow_holdout: bool = False) -> ExogenousForecast:
    """Paths of S, g and the spread for the `horizon` quarters after the last quarter of `info`.

    Fitted on `info` only (every quarter of it), so cut the panel at the origin first
    (`panel_until`; `forecast_origin` does).
    """
    if model not in EXOGENOUS_MODELS:
        raise ValueError(f"model must be one of {EXOGENOUS_MODELS}")
    check_holdout(info.quarters, allow_holdout)
    if horizon < 1 or p < 1 or n_paths < 1:
        raise ValueError("horizon, p and n_paths must be >= 1")
    n = info.S.shape[1]
    z = np.column_stack([info.S, info.g, np.log(info.spread)])
    if not np.isfinite(z).all():
        raise ValueError("exogenous history is not finite (spread must be positive)")
    c, A, cov = _fit_exogenous(z, p, model)
    shocks = gaussian_draws(cov, (n_paths, horizon), rng)
    state = np.broadcast_to(z[-p:], (n_paths, p, z.shape[1])).copy()   # oldest first
    out = np.empty((n_paths, horizon, z.shape[1]))
    for step in range(horizon):
        new = c + sum(state[:, p - 1 - lag] @ A[lag].T for lag in range(p)) + shocks[:, step]
        out[:, step] = new
        state = np.concatenate([state[:, 1:], new[:, None]], axis=1)
    return ExogenousForecast(origin=info.quarters[-1], S=out[..., :n], g=out[..., n],
                             spread=np.exp(out[..., n + 1]), p=p, model=model,
                             allow_holdout=allow_holdout)


# --- scores ---------------------------------------------------------------------------------------

def crps_ensemble(paths: np.ndarray, observed: np.ndarray) -> np.ndarray:
    """CRPS of the empirical distribution of `paths` (m, ...) at `observed` (...).

    E|X - y| - E|X - X'| / 2, the second term from the sorted members:
    E|X - X'| = 2 / m^2 sum_i (2 i - m - 1) x_(i).
    """
    x = np.sort(np.asarray(paths, dtype=float), axis=0)
    m = x.shape[0]
    first = np.abs(x - observed).mean(axis=0)
    weights = (2 * np.arange(1, m + 1) - m - 1).reshape((m,) + (1,) * (x.ndim - 1))
    spread = 2.0 * (weights * x).sum(axis=0) / m**2
    return first - 0.5 * spread


@dataclass(frozen=True)
class DMTest:
    """Diebold-Mariano on loss_a - loss_b: statistic < 0 means model a has the lower loss."""

    statistic: float
    p_value: float
    mean_difference: float
    n: int
    horizon: int


def diebold_mariano(loss_a, loss_b, *, horizon: int) -> DMTest:
    """DM test with an h - 1 lag HAC variance and the Harvey-Leybourne-Newbold correction."""
    d = np.asarray(loss_a, dtype=float) - np.asarray(loss_b, dtype=float)
    n = len(d)
    if n < 3 or horizon < 1:
        raise ValueError("need at least 3 paired losses and horizon >= 1")
    dc = d - d.mean()
    gamma = [dc[k:] @ dc[:n - k] / n for k in range(min(horizon, n))]
    var = gamma[0] + 2 * sum(gamma[1:])
    if not var > 0:     # the rectangular kernel can go negative: fall back to Bartlett weights
        var = gamma[0] + 2 * sum((1 - k / horizon) * g for k, g in enumerate(gamma) if k)
    if not var > 0:
        stat = 0.0 if d.mean() == 0 else float(np.sign(d.mean()) * np.inf)
        return DMTest(statistic=stat, p_value=float(d.mean() == 0), mean_difference=float(d.mean()),
                      n=n, horizon=horizon)
    hln = np.sqrt((n + 1 - 2 * horizon + horizon * (horizon - 1) / n) / n)
    stat = float(d.mean() / np.sqrt(var / n) * hln)
    p = float(2 * stats.t.sf(abs(stat), df=n - 1))
    return DMTest(statistic=stat, p_value=p, mean_difference=float(d.mean()), n=n, horizon=horizon)


# --- rolling origins ------------------------------------------------------------------------------

def _model_rng(seed: int, t0: int, name: str) -> np.random.Generator:
    """One stream per (seed, origin, model name): results do not depend on model order."""
    return np.random.default_rng([seed, t0, zlib.crc32(name.encode())])


def forecast_origin(panel: DiscoveryPanel, origin: str, forecasters: Mapping[str, Forecaster], *,
                    horizon: int, exog_p: int, n_paths: int, seed: int, exog_model: str = "ar",
                    allow_holdout: bool = False):
    """(exog, {name: paths}) at one origin; every forecaster sees only the panel cut at it."""
    t0 = panel.quarters.index(origin)
    check_holdout(panel.quarters[:t0 + 1], allow_holdout)
    info = panel_until(panel, origin)
    exog = forecast_exogenous(info, horizon=horizon, p=exog_p, n_paths=n_paths,
                              rng=np.random.default_rng([seed, t0]), model=exog_model,
                              allow_holdout=allow_holdout)
    paths = {}
    for name, forecaster in forecasters.items():
        out = np.asarray(forecaster(info, exog, _model_rng(seed, t0, name)), dtype=float)
        if out.shape != (n_paths, horizon, N_SECTORS):
            raise ValueError(f"{name} returned shape {out.shape}, expected "
                             f"{(n_paths, horizon, N_SECTORS)}")
        paths[name] = out
    return exog, paths


def density_paths(info: DiscoveryPanel, exog: ExogenousForecast, J: np.ndarray) -> np.ndarray:
    """rho paths from rho_t0 through rho_t = (1 - g_t) rho_t-1 - J_t + S_t."""
    rho = np.empty_like(J)
    prev = np.broadcast_to(info.rho[-1], J[:, 0].shape)
    for k in range(J.shape[1]):
        prev = (1 - exog.g[:, k, None]) * prev - J[:, k] + exog.S[:, k]
        rho[:, k] = prev
    return rho


@dataclass(frozen=True)
class ForecastScores:
    """rmse / crps: target -> model -> str(h) -> float, over origins and sectors.

    losses: target -> model -> str(h) -> {"se", "crps"}, one value per origin (mean over sectors).
    `primary_target` "J" is the Criterion B target. `secondary_targets` ("rho") are reported
    only: the rho error is the J error plus the error of the shared S and g forecasts, and the
    revaluation (S) forecast error, common to all models, dominates it (ruling R24).
    """

    models: list[str]
    horizons: list[int]
    origins: list[str]
    n_paths: int
    exog_p: int
    exog_model: str
    seed: int
    rmse: dict
    crps: dict
    losses: dict
    primary_target: str = PRIMARY_TARGET
    secondary_targets: tuple = SECONDARY_TARGETS

    def compare(self, a: str, b: str, *, target: str, horizon: int, loss: str) -> DMTest:
        la = self.losses[target][a][str(horizon)][loss]
        lb = self.losses[target][b][str(horizon)][loss]
        return diebold_mariano(la, lb, horizon=horizon)


def rolling_forecasts(panel: DiscoveryPanel, forecasters: Mapping[str, Forecaster], *,
                      origins: Sequence[str], exog_p: int, n_paths: int, seed: int,
                      horizons: Sequence[int] = HORIZONS, exog_model: str = "ar",
                      allow_holdout: bool = False) -> ForecastScores:
    """Free simulation of every model from every origin; all models get the same exogenous paths.

    Each origin must leave room for the longest horizon inside the panel, so every model and
    horizon is scored on the same origins.
    """
    check_holdout(panel.quarters, allow_holdout)
    horizons = sorted(int(h) for h in horizons)
    if not horizons or horizons[0] < 1 or not origins:
        raise ValueError("need origins and horizons >= 1")
    H, T = horizons[-1], len(panel.quarters)
    idx = [panel.quarters.index(o) for o in origins]
    if max(idx) + H >= T:
        raise ValueError(f"origin {panel.quarters[max(idx)]} leaves no room for horizon {H}")
    names = list(forecasters)
    se = {tg: {m: {h: [] for h in horizons} for m in names} for tg in TARGETS}
    cr = {tg: {m: {h: [] for h in horizons} for m in names} for tg in TARGETS}
    for origin, t0 in zip(origins, idx):
        exog, paths = forecast_origin(panel, origin, forecasters, horizon=H, exog_p=exog_p,
                                      n_paths=n_paths, seed=seed, exog_model=exog_model,
                                      allow_holdout=allow_holdout)
        info = panel_until(panel, origin)
        for m in names:
            sim = {"J": paths[m], "rho": density_paths(info, exog, paths[m])}
            for tg in TARGETS:
                actual = panel.J[:, :N_SECTORS] if tg == "J" else panel.rho
                for h in horizons:
                    ens, y = sim[tg][:, h - 1], actual[t0 + h]
                    se[tg][m][h].append(float(np.mean((ens.mean(axis=0) - y) ** 2)))
                    cr[tg][m][h].append(float(np.mean(crps_ensemble(ens, y))))
    rmse = {tg: {m: {str(h): float(np.sqrt(np.mean(se[tg][m][h]))) for h in horizons}
                 for m in names} for tg in TARGETS}
    crps = {tg: {m: {str(h): float(np.mean(cr[tg][m][h])) for h in horizons} for m in names}
            for tg in TARGETS}
    losses = {tg: {m: {str(h): {"se": se[tg][m][h], "crps": cr[tg][m][h]} for h in horizons}
                   for m in names} for tg in TARGETS}
    return ForecastScores(models=names, horizons=horizons, origins=list(origins),
                          n_paths=n_paths, exog_p=exog_p, exog_model=exog_model, seed=seed,
                          rmse=rmse, crps=crps, losses=losses)

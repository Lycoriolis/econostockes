"""Stage 0a (B): calibration on the real fit window only (1953Q3-2014Q4, allow_holdout=False).

Only cross-validation losses and residual statistics are recorded here, never the real fit's
coefficients or inclusions (those belong to the Task 7 fit, after the freeze).

- Rung-1 penalties (l1_phi, l1_c): blocked K-fold CV over contiguous quarters, one-SE rule.
- Block length b: Politis-White automatic block length (Politis & White 2004, corrected by
  Patton, Politis & White 2009), circular/moving-block version, per sector on the residuals of
  the full-sample rung-1 fit at the chosen penalties; b = median over sectors, rounded, >= 1.
- Exogenous AR order: min of the summed per-series BIC (S per sector, g, log spread).
- VARX (lag set, EBIC gamma): rolling-origin CV of J CRPS over horizons 1, 2, 4, 8 with the
  shared exogenous forecaster.
- DMDc (delays d, rank r): rolling-origin one-step error of the 1-perp projection of J, with the
  inputs (S_t, 1/spread_t).
The rules are in `stage0_design`.
"""

import numpy as np

from econostockes.discovery import stage0_design as design
from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.fit_core import assemble, select_rows, solve_bilinear
from econostockes.discovery.forecast import rolling_forecasts
from econostockes.discovery.panel import DiscoveryPanel
from econostockes.discovery.spectral import fit_dmdc, project_ones_complement
from econostockes.discovery.varx import varx_forecaster

N = 8


def standardisation(contenders: ContenderSet) -> dict:
    s = contenders.stats
    return {"window": [contenders.quarters[0], contenders.quarters[-1]],
            "means": {k: float(v) for k, v in s.means.items()},
            "stds": {k: float(v) for k, v in s.stds.items()},
            "first_valid": dict(contenders.first_valid),
            "note": "phi and strain contenders are (x - mean) / sd; c and T contenders x / sd "
                    "(pooled over sectors, off-diagonal pairs for edges, ddof 0)"}


# --- rung-1 penalties -------------------------------------------------------------------------

def _predict(design_, idx, sol) -> tuple[np.ndarray, np.ndarray]:
    y, G, _, _ = select_rows(design_, idx)
    return y, np.tensordot(sol.theta, G, axes=1) @ sol.w


def rung1_cv(panel: DiscoveryPanel, contenders: ContenderSet, *, grid, n_folds: int) -> dict:
    """CV table over grid x grid and the one-SE choice; residuals of the chosen full fit."""
    d = assemble(panel, contenders, list(design.PHI_NAMES), list(design.C_NAMES))
    t = len(d.quarters)
    everything = np.arange(t)
    folds = np.array_split(everything, n_folds)
    table = []
    for l1_phi in grid:
        for l1_c in grid:
            mse = []
            for fold in folds:
                sol = solve_bilinear(d, np.setdiff1d(everything, fold), l1_phi, l1_c)
                y, fitted = _predict(d, fold, sol)
                mse.append(float(np.mean((y - fitted) ** 2)))
            table.append({"l1_phi": float(l1_phi), "l1_c": float(l1_c),
                          "cv_mse": float(np.mean(mse)),
                          "se": float(np.std(mse, ddof=1) / np.sqrt(n_folds)), "fold_mse": mse})
    best = min(table, key=lambda r: r["cv_mse"])
    limit = best["cv_mse"] + best["se"]
    chosen = max((r for r in table if r["cv_mse"] <= limit),
                 key=lambda r: (r["l1_phi"] + r["l1_c"], r["l1_phi"], r["l1_c"]))
    sol = solve_bilinear(d, everything, chosen["l1_phi"], chosen["l1_c"])
    y, fitted = _predict(d, everything, sol)
    residuals = ((y - fitted).reshape(t, -1)) * d.scale
    return {"grid": [float(g) for g in grid], "n_folds": n_folds, "folds": [
        [d.quarters[f[0]], d.quarters[f[-1]]] for f in folds],
        "units": "J divided by its rms over the sample", "table": table,
        "best": {"l1_phi": best["l1_phi"], "l1_c": best["l1_c"], "cv_mse": best["cv_mse"],
                 "se": best["se"]},
        "chosen": {"l1_phi": chosen["l1_phi"], "l1_c": chosen["l1_c"],
                   "cv_mse": chosen["cv_mse"]},
        "sample": [d.quarters[0], d.quarters[-1]]}, residuals


# --- block length ---------------------------------------------------------------------------

def politis_white_block_length(x) -> float:
    """Optimal circular / moving block length of a series (Politis & White 2004; Patton,
    Politis & White 2009): b = (2 G^2 / D)^(1/3) n^(1/3), D = 4/3 g(0)^2, with the flat-top lag
    window at bandwidth M = 2 m_hat; m_hat is the smallest lag after which K_n = max(5,
    sqrt(log10 n)) autocorrelations are all below 2 sqrt(log10 n / n). Capped at
    ceil(min(3 sqrt(n), n / 3))."""
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = len(x)
    b_max = float(np.ceil(min(3 * np.sqrt(n), n / 3)))
    kn = max(5, int(np.ceil(np.sqrt(np.log10(n)))))
    m_max = int(np.ceil(np.sqrt(n))) + kn
    var = x @ x / n
    acv = np.array([x[k:] @ x[:n - k] / n for k in range(m_max + 1)])
    rho = np.abs(acv / var)
    crit = 2.0 * np.sqrt(np.log10(n) / n)
    m_hat = None
    for m in range(0, m_max - kn + 1):
        if np.all(rho[m + 1:m + kn + 1] < crit):
            m_hat = m
            break
    M = m_max if m_hat is None else min(2 * max(m_hat, 1), m_max)
    G, g0 = 0.0, acv[0]
    for k in range(1, M + 1):
        lam = 1.0 if k / M <= 0.5 else 2.0 * (1 - k / M)
        G += 2 * lam * k * acv[k]
        g0 += 2 * lam * acv[k]
    D = 4.0 / 3.0 * g0**2
    if D <= 0:
        return 1.0
    return float(min((2 * G**2 / D) ** (1 / 3) * n ** (1 / 3), b_max))


def block_length(residuals: np.ndarray) -> dict:
    per_sector = [politis_white_block_length(residuals[:, i]) for i in range(residuals.shape[1])]
    return {"method": "Politis-White (Patton-Politis-White 2009), circular block, per sector "
                      "on full-sample rung-1 residuals at the chosen penalties; median",
            "per_sector": per_sector,
            "block_len": max(1, int(round(float(np.median(per_sector)))))}


# --- exogenous AR order ---------------------------------------------------------------------

def exogenous_order(panel: DiscoveryPanel, grid) -> dict:
    """Per-series AR(p) with intercept on (S, g, log spread), common rows; summed BIC."""
    z = np.column_stack([panel.S, panel.g, np.log(panel.spread)])
    pmax = max(grid)
    bic = {}
    for p in grid:
        rows = np.arange(pmax, len(z))
        total = 0.0
        for j in range(z.shape[1]):
            X = np.column_stack([np.ones(len(rows))] + [z[rows - lag, j] for lag in range(1, p + 1)])
            y = z[rows, j]
            coef = np.linalg.lstsq(X, y, rcond=None)[0]
            rss = float(np.sum((y - X @ coef) ** 2))
            total += len(rows) * np.log(rss / len(rows)) + (p + 1) * np.log(len(rows))
        bic[str(p)] = float(total)
    p = min(grid, key=lambda q: (bic[str(q)], q))
    return {"model": design.EXOG_MODEL, "grid": list(grid), "bic": bic, "p": int(p)}


# --- VARX -----------------------------------------------------------------------------------

def rolling_origins(panel: DiscoveryPanel, start: str, step: int, room: int) -> list[str]:
    i0 = panel.quarters.index(start)
    return [panel.quarters[i] for i in range(i0, len(panel.quarters) - room, step)]


def varx_cv(panel: DiscoveryPanel, *, lag_sets, gammas, exog_p: int, origins, n_paths: int,
            seed: int) -> dict:
    """Mean J CRPS over origins and horizons per (lag set, gamma); all configs share the
    exogenous paths (same seed, same origins)."""
    names = {f"lags={','.join(map(str, ls))};gamma={g}": (ls, g)
             for ls in lag_sets for g in gammas}
    forecasters = {name: varx_forecaster(lags=ls, ebic_gamma=g) for name, (ls, g) in names.items()}
    scores = rolling_forecasts(panel, forecasters, origins=origins, exog_p=exog_p,
                               n_paths=n_paths, seed=seed, horizons=design.FORECAST_HORIZONS,
                               exog_model=design.EXOG_MODEL)
    table = []
    for name, (ls, g) in names.items():
        crps = scores.crps["J"][name]
        table.append({"lags": list(ls), "ebic_gamma": float(g), "crps_by_h": crps,
                      "mean_crps": float(np.mean(list(crps.values())))})
    chosen = min(table, key=lambda r: (r["mean_crps"], len(r["lags"]), -r["ebic_gamma"]))
    return {"origins": [origins[0], origins[-1]], "n_origins": len(origins),
            "origin_step": design.VARX_CV_ORIGIN_STEP if len(origins) < 2 else
            panel.quarters.index(origins[1]) - panel.quarters.index(origins[0]),
            "horizons": list(design.FORECAST_HORIZONS), "n_paths": n_paths, "seed": seed,
            "exog_p": exog_p, "table": table,
            "chosen": {"lags": chosen["lags"], "ebic_gamma": chosen["ebic_gamma"],
                       "mean_crps": chosen["mean_crps"]}}


# --- DMDc -----------------------------------------------------------------------------------

def dmdc_inputs(panel: DiscoveryPanel) -> np.ndarray:
    """u_t driving J_t -> J_t+1: S_t (8) and 1 / spread_t."""
    return np.column_stack([panel.S, 1.0 / panel.spread])


def _one_step(fit, z: np.ndarray, u: np.ndarray, t0: int) -> np.ndarray:
    """Predicted z_t0+1 from the fit's delay state at t0."""
    d = fit.delays
    state = np.concatenate([z[t0 - lag] for lag in range(d)])
    x = fit.basis.T @ (state - fit.centre)
    nxt = fit.A @ x + fit.B @ u[t0] + (0 if fit.intercept is None else fit.intercept)
    return (fit.centre + fit.basis @ nxt)[:z.shape[1]]


def dmdc_cv(panel: DiscoveryPanel, *, delays, ranks, origin_start: str) -> dict:
    J = panel.J[:, :N]
    z = project_ones_complement(J)
    u = dmdc_inputs(panel)
    t_start = panel.quarters.index(origin_start)
    table = []
    for d in delays:
        for r in ranks:
            if r is not None and not r < 7 * d:
                continue
            errs = []
            for t0 in range(t_start, len(J) - 1):
                fit = fit_dmdc(J[:t0 + 1], u[:t0 + 1], delays=d, rank=r)
                errs.append(float(np.mean((_one_step(fit, z, u, t0) - z[t0 + 1]) ** 2)))
            table.append({"delays": int(d), "rank": r, "mse": float(np.mean(errs))})
    chosen = min(table, key=lambda row: (row["mse"], row["delays"], row["rank"] is not None,
                                         row["rank"] or 0))
    return {"inputs": "S_t (8 sectors) and 1/spread_t, driving J_t -> J_t+1",
            "origins": [origin_start, panel.quarters[len(J) - 2]],
            "loss": "mean squared one-step error of the 1-perp projection of J", "table": table,
            "chosen": {"delays": chosen["delays"], "rank": chosen["rank"], "mse": chosen["mse"]}}

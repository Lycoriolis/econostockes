"""Stage 0a (B): calibration on the real fit window only (1953Q3-2014Q4, allow_holdout=False).

Only cross-validation losses, residual statistics and, for the rung-1 fits at the selected
penalties, whether the full-sample fit is empty and how many potential / conductance terms it
has are recorded here, never the real fit's coefficients or which contenders it selects (those
belong to the Task 7 fit, after the freeze; stage0a-3 recorded them, disclosed in
`stage0_design.POST_HOC_CHANGES`).

- Rung-1 penalties (l1_phi, l1_c): blocked K-fold CV over contiguous quarters, paired one-SE
  rule on the 1-perp loss, then the plateau tie-break (the smallest penalties giving the same
  real CV fit); the raw-J loss, selection_v1 (unpaired) and selection_v2 (paired, simplest)
  reported beside it.
- Block length b: Politis-White automatic block length (Politis & White 2004, corrected by
  Patton, Politis & White 2009), circular/moving-block version, per sector on the 1-perp
  residuals of the full-sample rung-1 fit at the chosen penalties; b = median over sectors,
  rounded, >= 1.
- The check that the rung-1 fit ignores the slack's all-ones share (ruling R36).
- Exogenous AR order: min of the summed per-series BIC (S per sector, g, log spread).
- VARX (lag set, EBIC gamma): rolling-origin CV of J CRPS over horizons 1, 2, 4, 8 with the
  shared exogenous forecaster.
- DMDc (delays d, rank r): rolling-origin one-step error of the 1-perp projection of J, with the
  inputs (S_t, 1/spread_t).
- at_grid_edge: every chosen value on the first or last value of its grid.
The rules are in `stage0_design`.
"""

import dataclasses

import numpy as np

from econostockes.discovery import stage0_design as design
from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.fit_core import assemble, select_rows, solve_bilinear
from econostockes.discovery.forecast import rolling_forecasts
from econostockes.discovery.panel import DiscoveryPanel
from econostockes.discovery.spectral import fit_dmdc, project_ones_complement
from econostockes.discovery.stage0_worlds import N, P_PROJ
from econostockes.discovery.varx import varx_forecaster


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


def one_se_choice(table: list[dict], loss: str, *, paired: bool) -> tuple[dict, dict, list]:
    """(best cell, chosen cell, cells in the band) of the one-SE rule (`stage0_design`).

    paired: c is in the band when the mean of its fold-wise differences to the best cell is at
    most their standard error; unpaired: when its mean loss is at most the best's plus the
    best's standard error. The chosen cell is the simplest in the band: the largest
    l1_phi + l1_c, ties to the larger l1_phi, then the larger l1_c.
    """
    best = min(table, key=lambda r: r[loss])
    if paired:
        ref = np.asarray(best["fold_mse" if loss == "cv_mse" else "fold_mse_raw"])
        band = []
        for r in table:
            d = np.asarray(r["fold_mse" if loss == "cv_mse" else "fold_mse_raw"]) - ref
            if d.mean() <= d.std(ddof=1) / np.sqrt(len(d)):
                band.append(r)
    else:
        band = [r for r in table if r[loss] <= best[loss] + best[f"{loss}_se"]]
    chosen = max(band, key=lambda r: (r["l1_phi"] + r["l1_c"], r["l1_phi"], r["l1_c"]))
    return best, chosen, band


def _active(d, sol) -> dict:
    phi = [n for n, w in zip(d.phi_names, sol.w[d.n_alpha:]) if w != 0]
    c = [n for n, th in zip(d.c_names, sol.theta[1:]) if th != 0]
    return {"empty": not phi and not c, "active_phi": phi, "active_c": c}


def _counts(active: dict) -> dict:
    """What Stage 0 records of a real fit: emptiness and term counts, never the names."""
    return {"empty": active["empty"], "n_active_phi": len(active["active_phi"]),
            "n_active_c": len(active["active_c"])}


def active_terms(panel: DiscoveryPanel, contenders: ContenderSet, *, l1_phi: float,
                 l1_c: float) -> dict:
    """The potential and conductance contender terms of the full-sample rung-1 fit; "empty"
    when there are none (alpha and the baseline conductance alone). Not written to Stage 0
    output for real data (`_counts`)."""
    d = assemble(panel, contenders, list(design.PHI_NAMES), list(design.C_NAMES))
    return _active(d, solve_bilinear(d, np.arange(len(d.quarters)), l1_phi, l1_c))


def same_fit(a: dict, b: dict) -> bool:
    """Identical CV fits: the same active terms in every fold and fold losses equal within
    rtol PLATEAU_RTOL (`stage0_design`)."""
    return (list(a["_fold_active"]) == list(b["_fold_active"])
            and bool(np.allclose(a["fold_mse"], b["fold_mse"], rtol=design.PLATEAU_RTOL,
                                 atol=0.0)))


def plateau_tie_break(chosen: dict, band: list[dict]) -> tuple[dict, dict]:
    """Ruling R40: the smallest l1_c among the in-band cells with chosen's l1_phi and its real
    CV fit, then the smallest l1_phi among the in-band cells with that l1_c and the same fit."""
    on_c = [r for r in band if r["l1_phi"] == chosen["l1_phi"] and same_fit(r, chosen)]
    c1 = min(on_c, key=lambda r: r["l1_c"])
    on_phi = [r for r in band if r["l1_c"] == c1["l1_c"] and same_fit(r, chosen)]
    c2 = min(on_phi, key=lambda r: r["l1_phi"])
    axes = [axis for axis, members in (("l1_c", on_c), ("l1_phi", on_phi)) if len(members) > 1]
    return c2, {"rule": "smallest tied penalty (ruling R40)", "rtol": design.PLATEAU_RTOL,
                "axes": axes, "members_l1_c": sorted(r["l1_c"] for r in on_c),
                "members_l1_phi": sorted(r["l1_phi"] for r in on_phi)}


def _plateau(table: list[dict], chosen: dict, key: str, grid) -> bool | None:
    """Whether the chosen value, on its grid's edge, gives the same real CV fit (`same_fit`) as
    the next value inward (the other penalty fixed); None when it is not on an edge."""
    grid = list(grid)
    v = chosen[key]
    if len(grid) < 2 or v not in (grid[0], grid[-1]):
        return None
    inner = grid[1] if v == grid[0] else grid[-2]
    other = "l1_c" if key == "l1_phi" else "l1_phi"
    row = next(r for r in table if r[key] == inner and r[other] == chosen[other])
    return same_fit(row, chosen)


EMPTY_NOTE = ("the chosen full-sample rung-1 fit is empty (no potential and no conductance "
              "contender term): its residual is the 1-perp J itself, so the R37 bootstrap "
              "resamples real P J, the inclusion-threshold calibration is vacuous (nothing in "
              "the phi slot is ever selected at these penalties) and the ones-invariance check "
              "compares two zero fits")


def rung1_cv(panel: DiscoveryPanel, contenders: ContenderSet, *, phi_grid, c_grid,
             n_folds: int) -> tuple[dict, np.ndarray, np.ndarray]:
    """CV table over phi_grid x c_grid and the paired one-SE choice on the 1-perp loss; the
    raw and 1-perp residuals (J units) of the chosen full-sample fit."""
    d = assemble(panel, contenders, list(design.PHI_NAMES), list(design.C_NAMES))
    t = len(d.quarters)
    everything = np.arange(t)
    folds = np.array_split(everything, n_folds)
    table = []
    for l1_phi in phi_grid:
        for l1_c in c_grid:
            perp, raw, active_c, fold_active = [], [], [], []
            for fold in folds:
                sol = solve_bilinear(d, np.setdiff1d(everything, fold), l1_phi, l1_c)
                y, fitted = _predict(d, fold, sol)
                err = (y - fitted).reshape(len(fold), N)
                raw.append(float(np.mean(err**2)))
                perp.append(float(np.mean((err @ P_PROJ) ** 2)))
                active_c.append(int(np.count_nonzero(sol.theta[1:])))
                terms = _active(d, sol)
                fold_active.append(frozenset(terms["active_phi"] + terms["active_c"]))
            table.append({"l1_phi": float(l1_phi), "l1_c": float(l1_c),
                          "cv_mse": float(np.mean(perp)),
                          "cv_mse_se": float(np.std(perp, ddof=1) / np.sqrt(n_folds)),
                          "cv_mse_raw": float(np.mean(raw)),
                          "cv_mse_raw_se": float(np.std(raw, ddof=1) / np.sqrt(n_folds)),
                          "fold_mse": perp, "fold_mse_raw": raw,
                          "fold_active_conductance": active_c, "_fold_active": fold_active})
    best, simplest, band = one_se_choice(table, "cv_mse", paired=True)
    chosen, tie = plateau_tie_break(simplest, band)
    _, chosen_v1, band_v1 = one_se_choice(table, "cv_mse", paired=False)
    best_raw, chosen_raw, _ = one_se_choice(table, "cv_mse_raw", paired=True)
    sol = solve_bilinear(d, everything, chosen["l1_phi"], chosen["l1_c"])
    y, fitted = _predict(d, everything, sol)
    residuals = ((y - fitted).reshape(t, -1)) * d.scale
    fit = _counts(_active(d, sol))
    if fit["empty"]:
        fit["note"] = EMPTY_NOTE
    fit_of = lambda r: _counts(_active(d, solve_bilinear(d, everything, r["l1_phi"], r["l1_c"])))
    fit_v1, fit_v2 = fit_of(chosen_v1), fit_of(simplest)
    plateau = {"l1_phi": _plateau(table, chosen, "l1_phi", phi_grid),
               "l1_c": _plateau(table, chosen, "l1_c", c_grid)}
    for row in table:
        del row["_fold_active"]
    pick = lambda r, loss: {"l1_phi": r["l1_phi"], "l1_c": r["l1_c"], loss: r[loss],
                            f"{loss}_se": r[f"{loss}_se"]}
    return {"grid_phi": [float(g) for g in phi_grid], "grid_c": [float(g) for g in c_grid],
            "n_folds": n_folds, "folds": [[d.quarters[f[0]], d.quarters[f[-1]]] for f in folds],
            "units": "J divided by its rms over the sample",
            "loss": "mean squared error of the 1-perp projection of held-out J / scale",
            "rule": "paired one-SE, smallest tied penalty", "table": table,
            "best": pick(best, "cv_mse"), "chosen": pick(chosen, "cv_mse"),
            "band": {"n_in_band": len(band), "n_cells": len(table),
                     "cells": [[r["l1_phi"], r["l1_c"]] for r in band]},
            "plateau_tie_break": tie, "plateau": plateau, "chosen_fit": fit,
            "selection_v2": {"rule": "paired one-SE, simplest tie-break",
                             "l1_phi": simplest["l1_phi"], "l1_c": simplest["l1_c"],
                             "cv_mse": simplest["cv_mse"], "empty_fit": fit_v2["empty"],
                             "n_active_phi": fit_v2["n_active_phi"],
                             "n_active_c": fit_v2["n_active_c"]},
            "selection_v1": {"rule": "unpaired one-SE", "l1_phi": chosen_v1["l1_phi"],
                             "l1_c": chosen_v1["l1_c"], "n_in_band": len(band_v1),
                             "n_cells": len(table), "empty_fit": fit_v1["empty"],
                             "n_active_phi": fit_v1["n_active_phi"],
                             "n_active_c": fit_v1["n_active_c"]},
            "raw_loss": {"best": pick(best_raw, "cv_mse_raw"),
                         "chosen": pick(chosen_raw, "cv_mse_raw")},
            "chosen_active_conductance_by_fold": chosen["fold_active_conductance"],
            "sample": [d.quarters[0], d.quarters[-1]]}, residuals, residuals @ P_PROJ


def ones_invariance(panel: DiscoveryPanel, contenders: ContenderSet, *, l1_phi: float,
                    l1_c: float) -> dict:
    """Ruling R36's check: the full-sample rung-1 fit on J and on its 1-perp projection at the
    same scale (the fitted flows lie in 1-perp, so the all-ones share only adds a constant to
    the loss), the ratio of the two rms scales, and the block length of the raw and 1-perp
    residuals."""
    d = assemble(panel, contenders, list(design.PHI_NAMES), list(design.C_NAMES))
    d_perp = dataclasses.replace(d, y=d.y @ P_PROJ)
    rows = np.arange(len(d.quarters))
    sol, sol_perp = (solve_bilinear(x, rows, l1_phi, l1_c) for x in (d, d_perp))
    (y, fitted), (_, fitted_perp) = _predict(d, rows, sol), _predict(d_perp, rows, sol_perp)
    resid = (y - fitted).reshape(len(rows), N) * d.scale
    coef = np.concatenate([sol.w, sol.theta]) - np.concatenate([sol_perp.w, sol_perp.theta])
    return {"penalties": {"l1_phi": float(l1_phi), "l1_c": float(l1_c)},
            "max_abs_coefficient_difference": float(np.abs(coef).max()),
            "max_abs_fitted_difference": float(np.abs(fitted - fitted_perp).max() * d.scale),
            "max_abs_fitted_sector_sum": float(np.abs(fitted.reshape(len(rows), N).sum(axis=1))
                                               .max() * d.scale),
            "scale_raw": d.scale, "scale_perp": float(np.sqrt(np.mean(d_perp.y**2)) * d.scale),
            "scale_ratio_perp_to_raw": float(np.sqrt(np.mean(d_perp.y**2))),
            "residual_block_length_raw": block_length(resid),
            "residual_block_length_perp": block_length(resid @ P_PROJ),
            "note": "the penalised fit is the same on J and on its 1-perp projection at the same "
                    "scale, and so is every bag of the moving-block bagging (each bag is the "
                    "same fit on resampled quarters); the normalising scale (rms of J) includes "
                    "the slack's share, so a fit on the 1-perp projection with its own scale "
                    "would set the penalties at scale_ratio times their level; residual-based "
                    "statistics (block length, residual autocorrelation, surrogate tests on "
                    "residuals) do carry the share unless projected"}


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
    return {"method": "Politis-White (Patton-Politis-White 2009), circular block, per sector; "
                      "median",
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
            lags = [z[rows - lag, j] for lag in range(1, p + 1)]
            X = np.column_stack([np.ones(len(rows)), *lags])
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
    return {"lag_sets": [list(ls) for ls in lag_sets], "gammas": [float(g) for g in gammas],
            "origins": [origins[0], origins[-1]], "n_origins": len(origins),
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
    return {"delays": [int(d) for d in delays], "ranks": list(ranks),
            "inputs": "S_t (8 sectors) and 1/spread_t, driving J_t -> J_t+1",
            "origins": [origin_start, panel.quarters[len(J) - 2]],
            "loss": "mean squared one-step error of the 1-perp projection of J", "table": table,
            "chosen": {"delays": chosen["delays"], "rank": chosen["rank"], "mse": chosen["mse"]}}


# --- grid edges -----------------------------------------------------------------------------

def _edge(setting: str, value, grid: list, plateau=None, whole=None) -> list[dict]:
    if len(grid) < 2 or value not in (grid[0], grid[-1]):
        return []
    return [{"setting": setting, "value": value, "grid": grid,
             "edge": "lower" if value == grid[0] else "upper", "plateau": plateau,
             "whole_grid_in_band": whole}]


def grid_edges(cv: dict) -> list[dict]:
    """Every chosen value on the first or last value of its grid; the DMDc rank against the
    numeric ranks allowed at the chosen d (None, the full delay state, is not an edge). For the
    rung-1 penalties also whether the edge is a plateau (`_plateau`) and whether every cell of
    the grid is in the one-SE band; None for the settings chosen by the lowest loss."""
    r1, varx, dmdc = cv["rung1"], cv["varx"], cv["dmdc"]
    d, r = dmdc["chosen"]["delays"], dmdc["chosen"]["rank"]
    ranks = [k for k in dmdc["ranks"] if k is not None and k < 7 * d]
    whole = r1["band"]["n_in_band"] == r1["band"]["n_cells"]
    return [*_edge("l1_phi", r1["chosen"]["l1_phi"], r1["grid_phi"], r1["plateau"]["l1_phi"],
                   whole),
            *_edge("l1_c", r1["chosen"]["l1_c"], r1["grid_c"], r1["plateau"]["l1_c"], whole),
            *_edge("varx_lags", varx["chosen"]["lags"], varx["lag_sets"]),
            *_edge("varx_ebic_gamma", varx["chosen"]["ebic_gamma"], varx["gammas"]),
            *_edge("exog_p", cv["exogenous"]["p"], cv["exogenous"]["grid"]),
            *_edge("dmdc_delays", d, dmdc["delays"]),
            *([] if r is None else _edge("dmdc_rank", r, ranks))]

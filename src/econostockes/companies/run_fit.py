"""Stage 19 fit runner on fit companies, 2012-2022 (plan Task 7, spec 5, 7.3, 7.4).

No holdout row is ever read here: `run_fit` refuses an unlocked panel and any row outside
fit companies / fiscal years 2012-2022. Every fitted model is serialized with its exact
coefficients and year effects so Task 8's holdout scores them with zero refitting.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import pathlib

import numpy as np

from econostockes.companies import design, models
from econostockes.companies.calibrate import fit_rows, load_frozen
from econostockes.companies.design import FIT_YEARS
from econostockes.companies.inference import block_permutation, coef_test, cv_keep
from econostockes.companies.models import CONTROLS, FittedModel, _as_index, _term
from econostockes.companies.panel import CompanyPanel
from econostockes.discovery.stage0_config import git_state, jsonable, write_json

LADDER = ("darcy", "drag", "viscosity")
SENSITIVITY_MODELS = ("base", "darcy", "cf", "cf_plus_darcy")
SIC2_MIN_ROWS = 200
SENSITIVITY_NAMES = (
    "no_loss_makers",
    "industry_demeaned_P",
    "identity_ok_only",
    "outcome_J",
    "outcome_dK",
    "by_sic2",
    "by_size_quintile",
    "drain",
)


def serialize_model(fitted: FittedModel, panel: CompanyPanel) -> dict:
    """Serialize a FittedModel for zero-refit scoring and JSON output."""
    idx = fitted.rows
    y = getattr(panel, fitted.outcome)[idx].astype(float)
    e = fitted.residuals
    mse = float(np.mean(e ** 2))
    mae = float(np.mean(np.abs(e)))
    denom = float(np.sum((y - y.mean()) ** 2))
    r2 = float(1.0 - fitted.ssr / denom) if denom > 0 else None
    mean_a = float(np.mean(list(fitted.year_effects.values())))
    out = {
        "name": fitted.name,
        "outcome": fitted.outcome,
        "base_terms": fitted.base_terms,
        "params": {k: float(v) for k, v in fitted.params.items()},
        "linear_coef": {k: float(v) for k, v in fitted.linear_coef.items()},
        "nonlinear": {k: float(v) for k, v in fitted.nonlinear.items()},
        "year_effects": {str(k): float(v) for k, v in fitted.year_effects.items()},
        "mean_year_effect": mean_a,
        "n": int(idx.size),
        "n_companies": int(np.unique(fitted.firm).size),
        "n_years": int(np.unique(fitted.year).size),
        "ssr": float(fitted.ssr),
        "mse": mse,
        "mae": mae,
        "r2": r2,
        "converged": bool(fitted.converged),
        "message": str(fitted.message),
    }
    if r2 is None:
        out["r2_reason"] = "zero outcome variance"
    return out


def predict_from_dict(model_dict: dict, panel: CompanyPanel, rows) -> np.ndarray:
    """Predict from a serialized model dict (zero refit), matching FittedModel.predict."""
    idx = _as_index(panel, rows)
    mean_a = float(model_dict["mean_year_effect"])
    ye = model_dict["year_effects"]
    out = np.array([float(ye.get(str(int(t)), mean_a)) for t in panel.fy[idx].tolist()],
                   dtype=float)
    for col, b in model_dict["linear_coef"].items():
        out = out + float(b) * getattr(panel, col)[idx].astype(float)
    nl = model_dict.get("nonlinear") or {}
    if nl:
        name = model_dict["name"]
        on = model_dict["base_terms"]
        names = models._nonlinear_names(name, on)
        theta = [float(nl[k]) for k in names]
        out = out + _term(name, on, theta, panel.P_prev[idx].astype(float),
                          panel.sigma_prev[idx].astype(float))
    return out


def _assert_locked_fit_panel(panel: CompanyPanel) -> None:
    if panel.allow_holdout:
        raise RuntimeError("holdout: run_fit refuses an unlocked panel")
    if len(panel) and (
        bool(np.any(~panel.is_fit))
        or bool(np.any(panel.holdout_set != ""))
        or bool(np.any(panel.fy > FIT_YEARS[-1]))
    ):
        raise RuntimeError("holdout: run_fit received rows outside fit companies or 2012-2022")


def _confound_report(panel: CompanyPanel, idx: np.ndarray) -> dict:
    """Spec 5.4: correlation between P_{t-1} and S_{t-1}, and VIF of P_{t-1} in cf_plus_darcy."""
    p = panel.P_prev[idx].astype(float)
    s = panel.S_prev[idx].astype(float)
    corr_ps = float(np.corrcoef(p, s)[0, 1])
    years = sorted(set(panel.fy[idx].tolist()))
    cols = ("I_prev", "S_prev") + CONTROLS
    Z = models._design(panel, idx, years, cols)
    coef, _, _, _ = np.linalg.lstsq(Z, p, rcond=None)
    resid = p - Z @ coef
    denom = float(np.sum((p - p.mean()) ** 2))
    r2 = float(1.0 - (resid @ resid) / denom) if denom > 0 else 0.0
    vif = float(1.0 / (1.0 - r2)) if r2 < 1.0 else None
    out = {
        "corr_P_S": corr_ps,
        "r2_P_on_cf_controls_and_years": r2,
        "vif_P_in_cf_plus_darcy": vif,
        "n": int(idx.size),
        "note": "operating income and operating cash flow overlap heavily (spec 5.4)",
    }
    if vif is None:
        out["vif_P_in_cf_plus_darcy_reason"] = "perfect collinearity (R^2 = 1)"
    return out


def _fit_bundle(panel: CompanyPanel, rows: np.ndarray, *, outcome: str = "I") -> dict:
    fitted = {name: models.fit_model(name, panel, rows, outcome=outcome)
              for name in SENSITIVITY_MODELS}
    return {
        "n": int(rows.sum()),
        "n_companies": int(np.unique(panel.cik[rows]).size),
        "n_years": int(np.unique(panel.fy[rows]).size),
        "outcome": outcome,
        "models": {name: serialize_model(m, panel) for name, m in fitted.items()},
        "darcy_test_greater": coef_test(fitted["darcy"], "c", one_sided="greater"),
        "darcy_test_two_sided": coef_test(fitted["darcy"], "c", one_sided=None),
        "cf_plus_darcy_test_greater": coef_test(fitted["cf_plus_darcy"], "c", one_sided="greater"),
    }


def apply_industry_demean(panel: CompanyPanel, medians_fy_sic2: dict[str, float],
                          medians_fy: dict[str, float], overall: float) -> CompanyPanel:
    """Replace P_prev with R_prev minus fit-sample (fy, sic2) median (no refit on holdout)."""
    sic2 = panel.sic // 100
    p_new = np.empty(len(panel), dtype=float)
    for i in range(len(panel)):
        fy_s = str(int(panel.fy[i]))
        key = f"{fy_s}|{int(sic2[i]):02d}"
        med = medians_fy_sic2.get(key, medians_fy.get(fy_s, overall))
        p_new[i] = float(panel.R_prev[i]) - float(med)
    return dataclasses.replace(panel, P_prev=p_new)


def _industry_medians(panel: CompanyPanel, idx: np.ndarray) -> tuple[dict, dict, float]:
    sic2 = panel.sic[idx] // 100
    fy = panel.fy[idx]
    r_prev = panel.R_prev[idx].astype(float)
    overall = float(np.median(r_prev))
    by_fy: dict[str, float] = {}
    for y in sorted(set(fy.tolist())):
        by_fy[str(int(y))] = float(np.median(r_prev[fy == y]))
    by_fy_sic: dict[str, float] = {}
    for y in sorted(set(fy.tolist())):
        for s in sorted(set(sic2[fy == y].tolist())):
            m = (fy == y) & (sic2 == s)
            by_fy_sic[f"{int(y)}|{int(s):02d}"] = float(np.median(r_prev[m]))
    return by_fy_sic, by_fy, overall


def _sensitivity(panel: CompanyPanel, rows: np.ndarray) -> dict:
    """Spec 7.4 sensitivity variants, fitted strictly on the locked fit rows."""
    idx = np.flatnonzero(rows)
    out: dict = {}

    # 1. Without loss-makers (R_{t-1} < 0)
    m_noloss = rows & (panel.R_prev >= 0.0)
    out["no_loss_makers"] = _fit_bundle(panel, m_noloss)

    # 2. P demeaned by industry (2-digit SIC) and fiscal year
    med_fs, med_f, overall = _industry_medians(panel, idx)
    p_ind = apply_industry_demean(panel, med_fs, med_f, overall)
    ind_res = _fit_bundle(p_ind, rows)
    ind_res["medians_fy_sic2"] = med_fs
    ind_res["medians_fy"] = med_f
    ind_res["overall_median"] = overall
    out["industry_demeaned_P"] = ind_res

    # 3. Identity-OK rows only
    m_id = rows & panel.identity_ok
    out["identity_ok_only"] = _fit_bundle(panel, m_id)

    # 4. Outside money J as outcome
    m_j = rows & np.isfinite(panel.J)
    out["outcome_J"] = _fit_bundle(panel, m_j, outcome="J")

    # 5. Total capital growth dK as outcome
    m_dk = rows & np.isfinite(panel.dK)
    out["outcome_dK"] = _fit_bundle(panel, m_dk, outcome="dK")

    # 6. c by 2-digit SIC (>= 200 common fit rows)
    sic2_all = panel.sic // 100
    by_sic: dict[str, dict] = {}
    for s in sorted(set(sic2_all[idx].tolist())):
        ms = rows & (sic2_all == s)
        cnt = int(ms.sum())
        if cnt < SIC2_MIN_ROWS:
            continue
        if np.unique(panel.cik[ms]).size < 2 or np.unique(panel.fy[ms]).size < 2:
            continue
        d_fit = models.fit_model("darcy", panel, ms, outcome="I")
        by_sic[f"{int(s):02d}"] = {
            "rows": cnt,
            "companies": int(np.unique(panel.cik[ms]).size),
            "years": int(np.unique(panel.fy[ms]).size),
            "darcy_test": coef_test(d_fit, "c", one_sided="greater"),
            "darcy_model": serialize_model(d_fit, panel),
        }
    out["by_sic2"] = {"min_rows": SIC2_MIN_ROWS, "sectors": by_sic}

    # 7. c by size quintile (log_K_prev)
    edges = np.quantile(panel.log_K_prev[idx], [0.2, 0.4, 0.6, 0.8])
    q_assign = np.digitize(panel.log_K_prev, edges, right=False)
    quintiles: dict[str, dict] = {}
    for q in range(5):
        mq = rows & (q_assign == q)
        d_fit = models.fit_model("darcy", panel, mq, outcome="I")
        quintiles[f"q{q + 1}"] = {
            "rows": int(mq.sum()),
            "companies": int(np.unique(panel.cik[mq]).size),
            "years": int(np.unique(panel.fy[mq]).size),
            "darcy_test": coef_test(d_fit, "c", one_sided="greater"),
            "darcy_model": serialize_model(d_fit, panel),
        }
    out["by_size_quintile"] = {"edges": [float(x) for x in edges], "quintiles": quintiles}

    # 8. The drain: outside money J for low-pull (P_{t-1} < 0) vs high-pull (P_{t-1} >= 0)
    low = m_j & (panel.P_prev < 0.0)
    high = m_j & (panel.P_prev >= 0.0)
    j_low = panel.J[low]
    j_high = panel.J[high]
    out["drain"] = {
        "n_low": int(j_low.size),
        "n_high": int(j_high.size),
        "mean_J_low_P": float(np.mean(j_low)) if j_low.size else None,
        "median_J_low_P": float(np.median(j_low)) if j_low.size else None,
        "mean_J_high_P": float(np.mean(j_high)) if j_high.size else None,
        "median_J_high_P": float(np.median(j_high)) if j_high.size else None,
        "mean_J_high_minus_low": (float(np.mean(j_high) - np.mean(j_low))
                                  if j_low.size and j_high.size else None),
        "darcy_on_J_test_less": coef_test(
            models.fit_model("darcy", panel, m_j, outcome="J"), "c", one_sided="less"
        ),
    }
    return out


def run_fit(panel: CompanyPanel, frozen: dict, *, draws: int | None = None,
            inputs: dict | None = None) -> dict:
    """Run Stage 19 fit strictly on fit companies, 2012-2022."""
    _assert_locked_fit_panel(panel)
    rows = fit_rows(panel)
    idx = np.flatnonzero(rows)
    if idx.size == 0:
        raise ValueError("no common fit rows available")

    cv_seed = int(frozen["seeds"]["cv"])
    folds = int(frozen["folds"])
    perm_seed = int(frozen["seeds"]["perm"])
    n_draws = int(frozen["draws"] if draws is None else draws)

    # Spec 5.3 ladder: darcy vs base, drag vs last kept, viscosity on last kept
    last_kept = "base"
    steps: dict[str, dict] = {}
    for term in LADDER:
        res = cv_keep(panel, rows, last_kept, term, seed=cv_seed, folds=folds, outcome="I")
        steps[term] = res
        if res["keep"]:
            last_kept = term
    ladder_out = {"steps": steps, "last_kept": last_kept}

    # Fit and serialize all 6 models (viscosity built on last_kept)
    fitted_models = {}
    for name in models.MODELS:
        on = last_kept if name == "viscosity" else None
        fitted_models[name] = models.fit_model(name, panel, rows, outcome="I", base_terms=on)

    # Verdict tests 1 and 2 (fit-sample part)
    t1_gt = coef_test(fitted_models["darcy"], "c", one_sided="greater")
    t1_lt = coef_test(fitted_models["darcy"], "c", one_sided="less")
    cf_c_gt = coef_test(fitted_models["cf_plus_darcy"], "c", one_sided="greater")
    t2 = block_permutation(panel, rows, draws=n_draws, seed=perm_seed, outcome="I")

    fy = panel.fy[idx]
    years, counts = np.unique(fy, return_counts=True)
    sha, dirty = git_state()
    body = {
        "design_version": frozen["design_version"],
        "frozen_checksum": frozen["checksum"],
        "git_sha": sha,
        "git_dirty": dirty,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "last_fy": int(fy.max()),
        "common_sample": {
            "rows": int(idx.size),
            "companies": int(np.unique(panel.cik[idx]).size),
            "years": [int(y) for y in years.tolist()],
            "rows_by_year": {str(int(y)): int(c) for y, c in zip(years.tolist(), counts.tolist())},
        },
        "ladder": ladder_out,
        "models": {name: serialize_model(m, panel) for name, m in fitted_models.items()},
        "test1": t1_gt,
        "test1_less": t1_lt,
        "cf_plus_darcy_c_test": cf_c_gt,
        "test2": t2,
        "confound": _confound_report(panel, idx),
        "sensitivity": _sensitivity(panel, rows),
        "inputs": inputs or {},
    }
    bad: list[str] = []
    clean = jsonable(body, bad)
    if bad:
        raise ValueError(f"non-finite values in fit output at {bad}")
    return clean


def write_fit(path: pathlib.Path | str, body: dict) -> dict:
    bad: list[str] = []
    clean = jsonable(body, bad)
    if bad:
        raise ValueError(f"non-finite values in fit output at {bad}")
    write_json(pathlib.Path(path), clean)
    return clean


def load_fit(path: pathlib.Path | str, frozen_path: pathlib.Path | str | None = None) -> dict:
    import json
    fit = json.loads(pathlib.Path(path).read_text())
    if frozen_path is not None:
        frozen = load_frozen(frozen_path)
        if fit.get("frozen_checksum") != frozen["checksum"]:
            raise RuntimeError("fit.json frozen_checksum does not match frozen_rules.json")
    return fit

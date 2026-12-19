"""Stage 19 calibration before the real fit (spec 6, 7.1) and the frozen rules.

What may be computed on the real data before freezing (spec 7.1): counts, cut points, and each
variable's own distribution and autocorrelation, including the base model's residual
autocorrelation. Nothing involving P together with a flow. Here, on the locked panel's common
fit rows (fit companies, fiscal years 2012-2022, `panel.common`; ruling R12):
- P_{t-1} and S_{t-1} alone: standard deviation and within-company lag-1 autocorrelation;
- the base model (I on year effects, I_{t-1}, S_{t-1}), fitted once on a copy of the panel with
  P, R and sigma blinded (`blind`): rho-hat, gamma-hat, the spread of its year effects, and its
  residuals' scale, kurtosis and within-company lag-1 autocorrelation.
No model with P is ever fitted on real rows (a test spies on every fit).

Synthetic panels (`fluidnet.company_panel`) have the real common rows exactly: one synthetic
company per real company, a row in each of its common fit company-years, and the generator's
mask observing those years and the two before each (the lags and sigma_{t-1}). They are
winsorised as the real panel is (I, S, R at their 1st/99th percentiles, P from clipped R minus
its yearly median, sigma from clipped R; `winsorised`). The generator settings are matched to
the real statistics:
- p_scale, p_ar, s_scale, s_ar: the real P_{t-1} and S_{t-1} standard deviations and lag-1
  autocorrelations; gamma and year_sd from the real base fit.
- rho and e_ar by indirect inference (ruling R14): over the declared grid, the base model is
  fitted on synthetic panels (same seeds at every grid point) and the point whose mean rho-hat
  and residual lag-1 autocorrelation are nearest (squared distance) the real ones is chosen.
  Residual autocorrelation biases rho-hat up, so the real residual autocorrelation is not
  plugged in. On that grid t_df comes from the residual kurtosis by the AR(1) inversion
  (`t_df_for`); then, at the chosen rho and e_ar, t_df is chosen on its own grid so that the
  synthetic (winsorised) residual kurtosis is nearest the real one. e_scale, p_scale and
  s_scale start at the real sds and are rescaled once by the real-over-synthetic (winsorised)
  sd at the chosen point, since clipping shrinks the synthetic sds.
- sp_corr (S-P innovation correlation) cannot be estimated before freezing (it relates P to a
  flow): every calibration is run at sp_corr in SP_CORRS and the power the verdict uses is the
  lowest of them (ruling R13).

Calibration results (spec 6.2), per sp_corr:
- power of test 1 (Darcy c > 0, two-way clustered, t with G - 1 df, one-sided 5%) at
  c = c_min = EFFECT_PER_SD / sd(P), and the mean bias of c-hat there;
- false keeps: the ladder of spec 5.3 run as frozen (Darcy vs base, then drag vs the last kept,
  then viscosity on the last kept, `cv_keep`, 10 company folds, seed 19001) in the base world
  (no P term), with the size of test 1 beside it;
- recovery of planted drag and viscosity (NLS estimates against the planted values);
- the sign of Darcy's c in the payout world (flows fall with P by c_min).
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import json
import pathlib

import fluidnet
import numpy as np
from scipy import stats

from econostockes.companies import design, models
from econostockes.companies.design import (
    EFFECT_PER_SD,
    FIT_YEARS,
    N_FOLDS,
    N_PERM,
    SEEDS,
    WINSOR,
)
from econostockes.companies.inference import coef_test, cv_keep
from econostockes.companies.panel import (
    COMMON_REQUIRES,
    EXCLUSION_REASONS,
    CompanyPanel,
    _sigma,
    fit_statistics,
)
from econostockes.discovery.stage0_config import (
    finalise,
    git_state,
    jsonable,
    verify_checksum,
    write_json,
)

SP_CORRS = (0.0, 0.5, 0.8)
ALPHA = 0.05
POWER_THRESHOLD = 0.8
SMALL_SAMPLE = "t(G-1), CGM per-part G/(G-1)(N-1)/(N-K)"
LADDER = ("darcy", "drag", "viscosity")
BLINDED = ("P_prev", "R", "R_prev", "sigma_prev")
# planted terms: drag and viscosity at PLANT_MULTIPLE c_min; drag's beta makes the drag cut the
# flow of a one-sd pull by 38% (beta y = 1); viscosity's theta makes exp(-theta sigma) fall by
# exp(-VISC_FALL) from the 10th to the 90th percentile of sigma_{t-1}, c0 giving
# PLANT_MULTIPLE c_min at the median sigma; the payout world takes flows down by c_min.
PLANT_MULTIPLE = 5.0
VISC_FALL = 2.0
PAYOUT_MULTIPLE = 1.0
RHO_GRID = tuple(round(float(x), 2) for x in np.arange(0.0, 0.951, 0.05))
E_AR_GRID = tuple(round(float(x), 2) for x in np.arange(-0.3, 0.851, 0.05))
T_DF_GRID = (3.0, 3.5, 4.0, 4.5, 5.0, 6.0, 7.0, 8.0, 10.0, 12.0, 15.0, 20.0, 30.0, 50.0,
             float("inf"))
QUICK_RHO_GRID = (0.2, 0.4, 0.6)
QUICK_T_DF_GRID = (4.0, 6.0, float("inf"))
QUICK_E_AR_GRID = (0.0, 0.3)
RUNS = {
    "full": dict(power=500, false_keep=200, recovery=100, payout=200, grid_reps=8, check=50),
    "quick": dict(power=5, false_keep=5, recovery=5, payout=5, grid_reps=2, check=2),
}
# seed of a synthetic world: SeedSequence([SEEDS["gen"], block, *keys]); grid points share the
# seeds of their replications (common random numbers)
BLOCKS = {"grid": 1, "check": 2, "power": 3, "false_keep": 4, "drag": 5, "viscosity": 6,
          "payout": 7, "theta": 8}
SETTINGS = ("rho", "gamma", "p_ar", "s_ar", "e_ar", "t_df", "e_scale", "p_scale", "s_scale",
            "year_sd")
REQUIRED_KEYS = ("design_version", "git_sha", "git_dirty", "generated_at", "mode", "stand_in",
                 "salt", "holdout_share", "years", "exclusions", "winsor", "cut_points",
                 "median_R", "common_sample", "sd_P", "effect_per_sd", "c_min", "seeds",
                 "folds", "draws", "alpha", "small_sample", "models", "keep_rule",
                 "verdict_rules", "generator", "calibration", "inputs", "checksum")


# --- frozen file -------------------------------------------------------------------------------

def write_frozen(path, body: dict) -> dict:
    """Write `body` with its checksum (sha256 of the canonical JSON without the checksum
    field); refuses non-finite numbers. Returns what was written."""
    bad: list[str] = []
    clean = jsonable(body, bad)
    if bad:
        raise ValueError(f"non-finite values without a reason at {bad}")
    cfg = finalise(clean)
    write_json(pathlib.Path(path), cfg)
    return cfg


def load_frozen(path) -> dict:
    """The frozen rules, refused unless their checksum verifies."""
    cfg = json.loads(pathlib.Path(path).read_text())
    if not isinstance(cfg, dict) or not verify_checksum(cfg):
        raise RuntimeError(f"{path}: checksum mismatch (changed after freezing); refusing it")
    return cfg


# --- real-data statistics (spec 7.1 only) ------------------------------------------------------

def c_min(sd_P: float) -> float:
    """The smallest effect of interest: a one-sd rise in P raises I by 1% of capital."""
    if not (np.isfinite(sd_P) and sd_P > 0):
        raise ValueError(f"sd(P) must be positive and finite, got {sd_P}")
    return EFFECT_PER_SD / float(sd_P)


def fit_rows(panel: CompanyPanel) -> np.ndarray:
    """Common rows of fit companies in fit years; refuses an unlocked panel."""
    if panel.allow_holdout:
        raise RuntimeError("holdout: calibration reads the locked panel only")
    return (panel.common & panel.is_fit & (panel.holdout_set == "")
            & (panel.fy >= FIT_YEARS[0]) & (panel.fy <= FIT_YEARS[-1]))


def sd_p(panel: CompanyPanel) -> float:
    """sd (ddof 1) of P_{t-1} over the common fit rows (winsorised R, spec 4.5, 6.2)."""
    return float(np.std(panel.P_prev[fit_rows(panel)], ddof=1))


def blind(panel: CompanyPanel) -> CompanyPanel:
    """The panel with P, R and sigma set to NaN: nothing fitted on it can involve P."""
    return dataclasses.replace(panel, **{f: np.full(len(panel), np.nan) for f in BLINDED})


def _pairs(cik: np.ndarray, fy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Positions (r, r_prev) of rows whose company has a row in the previous year."""
    key = cik.astype(np.int64) * 10_000 + fy.astype(np.int64)
    order = np.argsort(key, kind="stable")
    sk = key[order]
    pos = np.searchsorted(sk, sk - 1)
    ok = (pos < len(sk)) & (sk[np.minimum(pos, max(len(sk) - 1, 0))] == sk - 1)
    return order[ok], order[pos[ok]]


def _lag1(x: np.ndarray, pairs) -> float:
    a, b = x[pairs[0]], x[pairs[1]]
    if a.size < 3 or np.std(a) == 0 or np.std(b) == 0:
        raise ValueError("a lag-1 autocorrelation needs 3 consecutive-year pairs and variation")
    return float(np.corrcoef(a, b)[0, 1])


def _own(x: np.ndarray, pairs) -> dict:
    return {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)),
            "lag1_autocorr": _lag1(x, pairs)}


def base_moments(panel: CompanyPanel, rows) -> dict:
    """The base model on `rows`: rho-hat, gamma-hat, year-effect sd, residual moments."""
    fitted = models.fit_model("base", panel, rows)
    e = fitted.residuals
    pairs = _pairs(fitted.firm, fitted.year)
    return {"rho_hat": fitted.params["rho"], "gamma_hat": fitted.params["gamma"],
            "year_sd": float(np.std(list(fitted.year_effects.values()), ddof=1)),
            "resid_sd": float(np.std(e, ddof=1)),
            "resid_kurtosis": float(stats.kurtosis(e, fisher=False)),
            "resid_lag1_autocorr": _lag1(e, pairs), "resid_pairs": int(pairs[0].size)}


def real_statistics(panel: CompanyPanel) -> dict:
    """Every real-data number the calibration uses (spec 7.1: one variable at a time, and the
    base model fitted with P blinded)."""
    rows = fit_rows(panel)
    idx = np.flatnonzero(rows)
    companies = int(np.unique(panel.cik[idx]).size)
    if companies < N_FOLDS:
        raise ValueError(f"{companies} companies in the common fit rows: fewer than the "
                         f"{N_FOLDS} cross-validation folds (cv_keep would give NaN)")
    pairs = _pairs(panel.cik[idx], panel.fy[idx])
    fy = panel.fy[idx]
    years, n = np.unique(fy, return_counts=True)
    return {"rows": int(idx.size), "companies": companies,
            "rows_by_year": {str(y): int(k) for y, k in zip(years.tolist(), n.tolist())},
            "P_prev": _own(panel.P_prev[idx], pairs), "S_prev": _own(panel.S_prev[idx], pairs),
            "lag1_pairs": int(pairs[0].size),
            "base": base_moments(blind(panel), rows)}


def t_df_for(kurtosis: float, e_ar: float) -> float:
    """Student-t degrees of freedom of the generator's shocks giving AR(1) residuals with this
    (Pearson) kurtosis: innovation excess kurtosis k_u = k_e (1 + a^2) / (1 - a^2), and a
    unit-variance t has 6 / (df - 4). Normal shocks (inf) when k_e <= 0."""
    k_e = float(kurtosis) - 3.0
    if k_e <= 0:
        return float("inf")
    k_u = k_e * (1 + e_ar ** 2) / (1 - e_ar ** 2)
    return 4.0 + 6.0 / k_u


# --- synthetic panels --------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Layout:
    """The real common fit rows as generator coordinates: per row its company and year column;
    the mask observes each row's year and the two before it."""
    company: np.ndarray
    col: np.ndarray
    fy: np.ndarray
    first_year: int
    mask: np.ndarray

    @classmethod
    def from_panel(cls, panel: CompanyPanel, rows) -> Layout:
        idx = models._as_index(panel, rows)
        _, company = np.unique(panel.cik[idx], return_inverse=True)
        fy = panel.fy[idx].astype(np.int64)
        first = int(fy.min()) - 2
        col = fy - first
        mask = np.zeros((int(company.max()) + 1, int(col.max()) + 1), dtype=bool)
        for lag in (0, 1, 2):
            mask[company, col - lag] = True
        return cls(company=company.ravel(), col=col, fy=fy, first_year=first, mask=mask)

    def summary(self) -> dict:
        return {"companies": int(self.mask.shape[0]), "rows": int(self.fy.size),
                "first_generator_year": self.first_year,
                "last_year": self.first_year + self.mask.shape[1] - 1,
                "observed_company_years": int(self.mask.sum()),
                "mask_rule": "each common fit row's year and the two before it"}


def world_params(settings: dict, **terms) -> dict:
    return {k: float(v) for k, v in {**settings, **terms}.items()}


def _seed(block: str, *keys: int) -> int:
    ss = np.random.SeedSequence([SEEDS["gen"], BLOCKS[block], *[int(k) for k in keys]])
    return int(ss.generate_state(1, np.uint32)[0])


def _cut(x: np.ndarray, at: np.ndarray) -> np.ndarray:
    lo, hi = np.quantile(at[np.isfinite(at)], WINSOR)
    return np.clip(x, lo, hi)


def winsorised(out: dict, layout: Layout) -> dict:
    """The generator's arrays as the panel would make them (spec 4.5, panel.build_panel): I, S
    and R clipped at their 1st/99th percentiles over the layout's rows; P = clipped R minus its
    yearly median over observed company-years; sigma from clipped R over consecutive observed
    years (panel._sigma), then clipped likewise."""
    ci, ti = layout.company, layout.col
    w = {k: _cut(out[k], out[k][ci, ti]) for k in ("I", "S", "R")}
    oc, ot = np.nonzero(layout.mask)
    med = np.full(layout.mask.shape[1], np.nan)
    for t in np.unique(ot).tolist():
        med[t] = np.median(w["R"][oc[ot == t], t])
    w["P"] = w["R"] - med[None, :]
    row = np.full(layout.mask.shape, -1, dtype=np.int64)
    row[oc, ot] = np.arange(oc.size)
    prev = np.where(ot > 0, row[oc, np.maximum(ot - 1, 0)], -1)
    sigma = np.full(layout.mask.shape, np.nan)
    sigma[oc, ot] = _sigma(w["R"][oc, ot], prev)
    w["sigma"] = _cut(sigma, sigma[ci, ti])
    return w


def synthetic(layout: Layout, params: dict, seed: int) -> CompanyPanel:
    """A synthetic panel on the layout's rows, winsorised as the real panel is (`winsorised`);
    fields the generator does not make are NaN."""
    out = winsorised(fluidnet.company_panel(layout.mask, params, int(seed)), layout)
    ci, ti = layout.company, layout.col
    n = ci.size
    nan = np.full(n, np.nan)
    yes, no = np.ones(n, dtype=bool), np.zeros(n, dtype=bool)
    cols = {
        "cik": (1000 + ci).astype(np.int64), "fy": layout.fy.copy(),
        "sic": np.zeros(n, dtype=np.int32), "K_prev": nan, "I": out["I"][ci, ti],
        "S": out["S"][ci, ti], "J": nan, "R": out["R"][ci, ti], "R_prev": out["R"][ci, ti - 1],
        "P_prev": out["P"][ci, ti - 1], "I_prev": out["I"][ci, ti - 1],
        "S_prev": out["S"][ci, ti - 1], "sigma_prev": out["sigma"][ci, ti - 1],
        "log_K_prev": nan, "leverage_prev": nan, "cash_prev": nan, "sales_growth_prev": nan,
        "dK": nan, "identity_residual": nan, "identity_ok": no, "continuing_fallback": no,
        "is_fit": yes, "holdout_set": np.full(n, "", dtype="<U1"), "common": yes,
        "collisions": np.zeros(n, dtype=np.int64),
    }
    return CompanyPanel(**cols, tag_used={}, cut_points={}, median_R={}, exclusions={},
                        allow_holdout=False)


def _all(panel: CompanyPanel) -> np.ndarray:
    return np.ones(len(panel), dtype=bool)


def _fixed_settings(real: dict) -> dict:
    b = real["base"]
    return {"gamma": b["gamma_hat"], "p_ar": real["P_prev"]["lag1_autocorr"],
            "s_ar": real["S_prev"]["lag1_autocorr"], "p_scale": real["P_prev"]["sd"],
            "s_scale": real["S_prev"]["sd"], "year_sd": b["year_sd"], "e_scale": b["resid_sd"]}


def match_generator(real: dict, layout: Layout, *, rho_grid=RHO_GRID, e_ar_grid=E_AR_GRID,
                    t_df_grid=T_DF_GRID, reps: int = RUNS["full"]["grid_reps"]) -> dict:
    """Indirect inference for rho and e_ar (ruling R14); see the module docstring."""
    b = real["base"]
    target = (b["rho_hat"], b["resid_lag1_autocorr"])
    fixed = _fixed_settings(real)
    table = []
    for rho in rho_grid:
        for e_ar in e_ar_grid:
            t_df = t_df_for(b["resid_kurtosis"], e_ar)
            params = world_params(fixed, rho=rho, e_ar=e_ar, t_df=t_df)
            ms = [base_moments(syn, _all(syn))
                  for syn in (synthetic(layout, params, _seed("grid", r)) for r in range(reps))]
            mean = {k: float(np.mean([m[k] for m in ms]))
                    for k in ("rho_hat", "resid_lag1_autocorr", "resid_sd")}
            dist = ((mean["rho_hat"] - target[0]) ** 2
                    + (mean["resid_lag1_autocorr"] - target[1]) ** 2)
            table.append({"rho": rho, "e_ar": e_ar,
                          "t_df": t_df if np.isfinite(t_df) else None,
                          "mean_rho_hat": mean["rho_hat"],
                          "mean_resid_lag1_autocorr": mean["resid_lag1_autocorr"],
                          "mean_resid_sd": mean["resid_sd"], "distance": float(dist)})
    best = min(table, key=lambda r: r["distance"])
    edge = (best["rho"] in (min(rho_grid), max(rho_grid))
            or best["e_ar"] in (min(e_ar_grid), max(e_ar_grid)))
    tails = []
    for t_df in t_df_grid:
        params = world_params(fixed, rho=best["rho"], e_ar=best["e_ar"], t_df=t_df)
        ms = []
        for r in range(reps):
            syn = synthetic(layout, params, _seed("grid", r))
            ms.append(base_moments(syn, _all(syn))
                      | {"P_sd": float(np.std(syn.P_prev, ddof=1)),
                         "S_sd": float(np.std(syn.S_prev, ddof=1))})
        mean = {k: float(np.mean([m[k] for m in ms]))
                for k in ("resid_kurtosis", "resid_sd", "P_sd", "S_sd")}
        tails.append({"t_df": t_df if np.isfinite(t_df) else None,
                      "mean_resid_kurtosis": mean["resid_kurtosis"],
                      "mean_resid_sd": mean["resid_sd"], "mean_P_prev_sd": mean["P_sd"],
                      "mean_S_prev_sd": mean["S_sd"],
                      "distance": abs(mean["resid_kurtosis"] - b["resid_kurtosis"])})
    k_best = min(range(len(tails)), key=lambda i: tails[i]["distance"])
    chosen = tails[k_best]
    scale = {"e_scale": (fixed["e_scale"], b["resid_sd"] / chosen["mean_resid_sd"]),
             "p_scale": (fixed["p_scale"], real["P_prev"]["sd"] / chosen["mean_P_prev_sd"]),
             "s_scale": (fixed["s_scale"], real["S_prev"]["sd"] / chosen["mean_S_prev_sd"])}
    settings = {**fixed, "rho": best["rho"], "e_ar": best["e_ar"],
                "t_df": float(t_df_grid[k_best]),
                **{k: start * f for k, (start, f) in scale.items()}}
    return {"targets": {"rho_hat": target[0], "resid_lag1_autocorr": target[1]},
            "distance": "(mean rho-hat - real)^2 + (mean residual lag-1 autocorr - real)^2",
            "grid": {"rho": list(rho_grid), "e_ar": list(e_ar_grid),
                     "t_df": [t if np.isfinite(t) else None for t in t_df_grid]},
            "reps": int(reps),
            "table": table, "chosen": best, "on_grid_edge": bool(edge),
            "t_df_stage": {"rule": "at the chosen rho and e_ar, the t_df whose mean synthetic "
                                   "residual kurtosis is nearest the real one (grid stage: "
                                   "t_df_for, the AR(1) inversion without winsorising)",
                           "target_resid_kurtosis": b["resid_kurtosis"], "table": tails,
                           "chosen_t_df": tails[k_best]["t_df"],
                           "on_grid_edge": k_best in (0, len(tails) - 1)},
            "scale_correction": {
                "rule": "each scale rescaled once by the real sd over the mean synthetic "
                        "(winsorised) sd at the chosen rho, e_ar and t_df: residual sd for "
                        "e_scale, P_{t-1} sd for p_scale, S_{t-1} sd for s_scale",
                **{k: {"start": start, "factor": float(f), "final": settings[k]}
                   for k, (start, f) in scale.items()}},
            "settings": {k: settings[k] for k in SETTINGS}}


def check_match(real: dict, layout: Layout, settings: dict, reps: int) -> dict:
    """Synthetic means of every matched statistic at the final settings, beside the real."""
    rows = []
    for r in range(reps):
        syn = synthetic(layout, world_params(settings), _seed("check", r))
        idx = np.arange(len(syn))
        pairs = _pairs(syn.cik, syn.fy)
        m = base_moments(syn, idx)
        for name in ("P_prev", "S_prev"):
            own = _own(getattr(syn, name), pairs)
            m[f"{name}_sd"], m[f"{name}_lag1_autocorr"] = own["sd"], own["lag1_autocorr"]
        rows.append(m)
    b = real["base"]
    want = {**{k: b[k] for k in ("rho_hat", "gamma_hat", "year_sd", "resid_sd",
                                 "resid_kurtosis", "resid_lag1_autocorr")},
            "P_prev_sd": real["P_prev"]["sd"],
            "P_prev_lag1_autocorr": real["P_prev"]["lag1_autocorr"],
            "S_prev_sd": real["S_prev"]["sd"],
            "S_prev_lag1_autocorr": real["S_prev"]["lag1_autocorr"]}
    return {"reps": int(reps),
            "statistics": {k: {"real": float(v),
                               "synthetic_mean": float(np.mean([m[k] for m in rows]))}
                           for k, v in want.items()}}


# --- calibration worlds ------------------------------------------------------------------------

def _rate(flags, *, empty_reason: str = "no completed worlds") -> dict:
    x = np.asarray(flags, dtype=bool)
    if x.size == 0:
        return {"count": 0, "rate": None, "rate_reason": empty_reason,
                "mc_se": None, "mc_se_reason": empty_reason}
    p = float(x.mean())
    return {"count": int(x.sum()), "rate": p, "mc_se": float(np.sqrt(p * (1 - p) / x.size))}


def _summary(values, *, empty_reason: str = "no completed worlds") -> dict:
    v = np.asarray(values, dtype=float)
    if v.size == 0:
        return {"n": 0, "mean": None, "mean_reason": empty_reason,
                "median": None, "median_reason": empty_reason,
                "q05": None, "q05_reason": empty_reason,
                "q95": None, "q95_reason": empty_reason,
                "sd": None, "sd_reason": empty_reason}
    out = {"n": int(v.size), "mean": float(v.mean()), "median": float(np.median(v)),
           "q05": float(np.quantile(v, 0.05)), "q95": float(np.quantile(v, 0.95))}
    if v.size > 1:
        out["sd"] = float(v.std(ddof=1))
    else:
        out.update(sd=None, sd_reason="one value")
    return out


def _failure_fields(worlds: int, completed: int, failed: list[dict]) -> dict:
    return {"worlds": worlds, "completed_worlds": completed,
            "failed_worlds": len(failed), "failed_examples": failed[:5]}


def _fmt_opt(val: float | None) -> str:
    return "none" if val is None else f"{val:.3f}"


def _sp_key(sp: float) -> str:
    return f"{sp:g}"


def ladder(panel: CompanyPanel, rows) -> dict:
    """Spec 5.3: Darcy, drag, viscosity, each by cv_keep against the last kept model."""
    last, steps = "base", {}
    for term in LADDER:
        r = cv_keep(panel, rows, last, term)
        if not (np.isfinite(r["mean_gain"]) and np.isfinite(r["se_gain"])):
            raise ValueError(f"cv_keep gave a non-finite gain for {term} vs {last}")
        steps[term] = {"vs": last, "keep": r["keep"], "mean_gain": r["mean_gain"],
                       "se_gain": r["se_gain"], "all_converged": r["all_converged"]}
        if r["keep"]:
            last = term
    return {"steps": steps, "last_kept": last}


def _darcy_test(syn: CompanyPanel, one_sided: str) -> dict:
    t = coef_test(models.fit_model("darcy", syn, _all(syn)), "c", one_sided=one_sided)
    if t.get("p_value") is None:
        raise ValueError("zero clustered variance in a synthetic Darcy fit")
    return t


def power_block(layout, settings, cmin, worlds, progress) -> dict:
    out = {}
    for j, sp in enumerate(SP_CORRS):
        params = world_params(settings, c=cmin, sp_corr=sp)
        est, rej, cover, failed = [], [], [], []
        for w in range(worlds):
            try:
                t = _darcy_test(synthetic(layout, params, _seed("power", j, w)), "greater")
            except Exception as exc:
                failed.append({"world": int(w), "error": f"{type(exc).__name__}: {exc}"})
                continue
            est.append(t["estimate"])
            rej.append(t["p_value"] < ALPHA)
            cover.append(t["ci95"][0] <= cmin <= t["ci95"][1])
        r = _rate(rej)
        rec = {**_failure_fields(worlds, len(est), failed),
               "sp_corr": sp, "c": cmin, "rejections": r["count"],
               "power": r["rate"], "mc_se": r["mc_se"], "c_hat": _summary(est),
               "ci95_coverage": _rate(cover)["rate"]}
        if r["rate"] is None:
            rec["power_reason"] = r["rate_reason"]
            rec["mc_se_reason"] = r["mc_se_reason"]
            rec["ci95_coverage_reason"] = "no completed worlds"
        if est:
            mean = float(np.mean(est))
            rec["mean_bias_c_hat"] = mean - cmin
            rec["relative_bias_c_hat"] = (mean - cmin) / cmin
        else:
            rec["mean_bias_c_hat"] = None
            rec["mean_bias_c_hat_reason"] = "no completed worlds"
            rec["relative_bias_c_hat"] = None
            rec["relative_bias_c_hat_reason"] = "no completed worlds"
        out[_sp_key(sp)] = rec
        progress(f"power sp_corr={sp:g}: {_fmt_opt(r['rate'])} (failed {len(failed)})")
    valid = [k for k, v in out.items() if v["power"] is not None]
    if valid:
        lowest_key = min(valid, key=lambda k: out[k]["power"])
        return {"test": "Darcy c > 0, two-way clustered t(G-1), one-sided, alpha 0.05",
                "by_sp_corr": out, "lowest": out[lowest_key]["power"],
                "lowest_at_sp_corr": out[lowest_key]["sp_corr"]}
    return {"test": "Darcy c > 0, two-way clustered t(G-1), one-sided, alpha 0.05",
            "by_sp_corr": out, "lowest": None, "lowest_reason": "no completed worlds",
            "lowest_at_sp_corr": None, "lowest_at_sp_corr_reason": "no completed worlds"}


def false_keep_block(layout, settings, worlds, progress) -> dict:
    out = {}
    for j, sp in enumerate(SP_CORRS):
        params = world_params(settings, sp_corr=sp)
        keeps = {t: [] for t in LADDER}
        conv = {t: [] for t in LADDER}
        vs = {t: {} for t in LADDER}
        size, failed = [], []
        for w in range(worlds):
            try:
                syn = synthetic(layout, params, _seed("false_keep", j, w))
                lad = ladder(syn, _all(syn))
                t1 = _darcy_test(syn, "greater")
            except Exception as exc:
                failed.append({"world": int(w), "error": f"{type(exc).__name__}: {exc}"})
                continue
            for t in LADDER:
                s = lad["steps"][t]
                keeps[t].append(s["keep"])
                conv[t].append(bool(s["all_converged"]))
                vs[t][s["vs"]] = vs[t].get(s["vs"], 0) + 1
            size.append(t1["p_value"] < ALPHA)
        r_size = _rate(size)
        rec = {**_failure_fields(worlds, len(size), failed),
               "sp_corr": sp,
               "size_test1_count": r_size["count"],
               "size_test1": r_size["rate"],
               "size_test1_mc_se": r_size["mc_se"]}
        if r_size["rate"] is None:
            rec["size_test1_reason"] = r_size["rate_reason"]
            rec["size_test1_mc_se_reason"] = r_size["mc_se_reason"]
        for t in LADDER:
            r = _rate(keeps[t])
            rec[f"{t}_keep_rate"], rec[f"{t}_keep_mc_se"] = r["rate"], r["mc_se"]
            if r["rate"] is None:
                rec[f"{t}_keep_rate_reason"] = r["rate_reason"]
                rec[f"{t}_keep_mc_se_reason"] = r["mc_se_reason"]
            rec[f"{t}_tested_against"] = vs[t]
            r_cshare = _rate(conv[t])
            rec[f"{t}_converged_worlds"] = int(sum(conv[t]))
            rec[f"{t}_all_cv_fits_converged_share"] = r_cshare["rate"]
            if r_cshare["rate"] is None:
                rec[f"{t}_all_cv_fits_converged_share_reason"] = r_cshare["rate_reason"]
            conv_keeps = [k for k, c in zip(keeps[t], conv[t]) if c]
            r_conv = _rate(conv_keeps, empty_reason="no converged worlds")
            rec[f"{t}_keep_rate_converged"] = r_conv["rate"]
            rec[f"{t}_keep_mc_se_converged"] = r_conv["mc_se"]
            if r_conv["rate"] is None:
                rec[f"{t}_keep_rate_converged_reason"] = r_conv["rate_reason"]
                rec[f"{t}_keep_mc_se_converged_reason"] = r_conv["mc_se_reason"]
        out[_sp_key(sp)] = rec
        progress(f"false keep sp_corr={sp:g}: drag {_fmt_opt(rec['drag_keep_rate'])}, "
                 f"viscosity {_fmt_opt(rec['viscosity_keep_rate'])}, "
                 f"size1 {_fmt_opt(rec['size_test1'])} (failed {len(failed)})")
    valid = [k for k, v in out.items() if v["size_test1"] is not None]
    if valid:
        max_key = max(valid, key=lambda k: out[k]["size_test1"])
        size_top = {"max_size_test1": out[max_key]["size_test1"],
                    "max_size_test1_at_sp_corr": out[max_key]["sp_corr"]}
    else:
        size_top = {"max_size_test1": None, "max_size_test1_reason": "no completed worlds",
                    "max_size_test1_at_sp_corr": None,
                    "max_size_test1_at_sp_corr_reason": "no completed worlds"}
    return {"world": "base (no P term), the ladder of spec 5.3 as frozen",
            **size_top,
            "size_test1_note": ("false-alarm rate of test 1 (Darcy c > 0, one-sided 5%) in "
                                "the winsorised base world (no pull planted); checks whether "
                                "clipping inflates false alarms"),
            "by_sp_corr": out}


def planted_terms(layout, settings, cmin) -> dict:
    c_plant = PLANT_MULTIPLE * cmin
    syn = synthetic(layout, world_params(settings), _seed("theta", 0))
    q10, q50, q90 = np.quantile(syn.sigma_prev, [0.1, 0.5, 0.9])
    theta = VISC_FALL / float(q90 - q10)
    sd_P = EFFECT_PER_SD / cmin
    return {"drag": {"c": c_plant, "beta": 1.0 / (c_plant * sd_P)},
            "viscosity": {"c0": c_plant * float(np.exp(theta * q50)), "theta": theta},
            "payout": {"payout": PAYOUT_MULTIPLE * cmin},
            "rules": {"plant_multiple_of_c_min": PLANT_MULTIPLE,
                      "drag_beta": "1 / (c sd(P)): beta |y| = 1 at a one-sd pull",
                      "viscosity_theta": f"{VISC_FALL:g} / (q90 - q10 of synthetic sigma_prev)",
                      "viscosity_c0": "c0 exp(-theta median sigma_prev) = c",
                      "synthetic_sigma_prev_quantiles": {"q10": float(q10), "q50": float(q50),
                                                         "q90": float(q90)},
                      "payout_multiple_of_c_min": PAYOUT_MULTIPLE}}


def recovery_block(layout, settings, planted, worlds, progress) -> dict:
    out = {}
    for term in ("drag", "viscosity"):
        by = {}
        for j, sp in enumerate(SP_CORRS):
            params = world_params(settings, sp_corr=sp, **planted[term])
            est = {k: [] for k in planted[term]}
            conv, failed = [], []
            for w in range(worlds):
                try:
                    syn = synthetic(layout, params, _seed(term, j, w))
                    fitted = models.fit_model(term, syn, _all(syn))
                    vals = {k: fitted.nonlinear[k] for k in est}
                except Exception as exc:
                    failed.append({"world": int(w), "error": f"{type(exc).__name__}: {exc}"})
                    continue
                for k, val in vals.items():
                    est[k].append(val)
                conv.append(bool(fitted.converged))
            r_conv = _rate(conv)
            rec = {**_failure_fields(worlds, len(conv), failed),
                   "sp_corr": sp,
                   "converged_worlds": int(sum(conv)),
                   "converged_share": r_conv["rate"],
                   "estimates": {k: _summary(v) for k, v in est.items()},
                   "estimates_converged": {
                       k: _summary([val for val, c in zip(v, conv) if c],
                                   empty_reason="no converged worlds")
                       for k, v in est.items()}}
            if r_conv["rate"] is None:
                rec["converged_share_reason"] = r_conv["rate_reason"]
            by[_sp_key(sp)] = rec
        out[term] = {"planted": planted[term], "by_sp_corr": by}
        progress(f"recovery {term} done")
    return out


def payout_block(layout, settings, planted, cmin, worlds, progress) -> dict:
    out = {}
    for j, sp in enumerate(SP_CORRS):
        params = world_params(settings, sp_corr=sp, **planted["payout"])
        est, less, greater, failed = [], [], [], []
        for w in range(worlds):
            try:
                syn = synthetic(layout, params, _seed("payout", j, w))
                t = _darcy_test(syn, "less")
                t_gt = _darcy_test(syn, "greater")
            except Exception as exc:
                failed.append({"world": int(w), "error": f"{type(exc).__name__}: {exc}"})
                continue
            est.append(t["estimate"])
            less.append(t["p_value"] < ALPHA)
            greater.append(t_gt["p_value"] < ALPHA)
        r_neg = _rate(np.asarray(est, dtype=float) < 0)
        r_less = _rate(less)
        r_gt = _rate(greater)
        rec = {**_failure_fields(worlds, len(est), failed),
               "sp_corr": sp,
               "share_c_negative": r_neg["rate"],
               "share_c_below_zero_at_5pct": r_less["rate"],
               "share_test1_passes": r_gt["rate"],
               "c_hat": _summary(est)}
        if not est:
            rec["share_c_negative_reason"] = r_neg["rate_reason"]
            rec["share_c_below_zero_at_5pct_reason"] = r_less["rate_reason"]
            rec["share_test1_passes_reason"] = r_gt["rate_reason"]
        out[_sp_key(sp)] = rec
    progress("payout done")
    return {"planted": planted["payout"], "c_min": cmin, "by_sp_corr": out}


# --- the whole calibration ---------------------------------------------------------------------

def _settings_json(settings: dict) -> dict:
    out = {k: settings[k] for k in SETTINGS}
    if not np.isfinite(out["t_df"]):
        out["t_df"] = None
    return out


VERDICT_WORDS = {
    "present": "tests 1-4 all pass",
    "reversed": "tests 1 and 2 pass with c < 0, and test 3 passes",
    "absent": "the 95% interval for c lies below c_min, with power >= 0.8 at c_min",
    "fails test N": "none of the above; every failed test is named",
    "not testable": "power < 0.8 at c_min",
}


def calibrate(panel: CompanyPanel, *, quick: bool = False, stand_in: bool = False,
              inputs: dict | None = None, progress=None) -> dict:
    """The frozen-rules body (without its checksum) from the locked panel."""
    say = progress or (lambda msg: None)
    n = RUNS["quick" if quick else "full"]
    real = real_statistics(panel)
    rows = fit_rows(panel)
    sd = real["P_prev"]["sd"]
    cmin = c_min(sd)
    layout = Layout.from_panel(panel, rows)
    say(f"real: {real['rows']} rows, {real['companies']} companies; c_min {cmin:.4g}")
    match = match_generator(real, layout,
                            rho_grid=QUICK_RHO_GRID if quick else RHO_GRID,
                            e_ar_grid=QUICK_E_AR_GRID if quick else E_AR_GRID,
                            t_df_grid=QUICK_T_DF_GRID if quick else T_DF_GRID,
                            reps=n["grid_reps"])
    settings = match["settings"]
    say(f"matched rho {settings['rho']}, e_ar {settings['e_ar']}")
    match["check"] = check_match(real, layout, settings, n["check"])
    power = power_block(layout, settings, cmin, n["power"], say)
    match["mean_bias_c_hat_at_c_min"] = {
        k: {"mean_bias": v["mean_bias_c_hat"], "relative_bias": v["relative_bias_c_hat"]}
        for k, v in power["by_sp_corr"].items()}
    match["settings"] = _settings_json(settings)
    planted = planted_terms(layout, settings, cmin)
    false_keep = false_keep_block(layout, settings, n["false_keep"], say)
    recovery = recovery_block(layout, settings, planted, n["recovery"], say)
    payout = payout_block(layout, settings, planted, cmin, n["payout"], say)
    lowest = power["lowest"]
    frozen = fit_statistics(panel)
    sha, dirty = git_state()
    t_df_note = ({"t_df_reason": "normal shocks matched the real residual kurtosis best"}
                 if not np.isfinite(settings["t_df"]) else {})
    return {
        "design_version": design.DESIGN_VERSION, "git_sha": sha, "git_dirty": dirty,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "mode": "quick" if quick else "full", "stand_in": bool(stand_in),
        "salt": design.SALT, "holdout_share": design.HOLDOUT_SHARE,
        "years": {"first_target_year": design.FIRST_TARGET_YEAR,
                  "fit_years": [FIT_YEARS[0], FIT_YEARS[-1]],
                  "holdout_years": [design.HOLDOUT_YEARS[0], design.HOLDOUT_YEARS[-1]]},
        "exclusions": {"excluded_sic": [list(r) for r in design.EXCLUDED_SIC],
                       "min_assets_usd": design.MIN_ASSETS,
                       "company_years_dropped": {r: panel.exclusions.get(r, {})
                                                 for r in EXCLUSION_REASONS}},
        "winsor": frozen["winsor"], "cut_points": frozen["cut_points"],
        "median_R": {str(y): m for y, m in frozen["median_R"].items()},
        "common_sample": {"requires": list(COMMON_REQUIRES), "rows": real["rows"],
                          "companies": real["companies"], "rows_by_year": real["rows_by_year"],
                          "rule": "panel.common & fit company & fiscal years 2012-2022"},
        "sd_P": sd, "sd_P_definition": "sd (ddof 1) of P_{t-1} over the common fit rows",
        "effect_per_sd": EFFECT_PER_SD, "c_min": cmin,
        "seeds": dict(SEEDS), "folds": N_FOLDS, "draws": N_PERM, "alpha": ALPHA,
        "small_sample": SMALL_SAMPLE,
        "models": list(models.MODELS),
        "keep_rule": ("a term is kept when its mean paired gain in 10-fold company CV squared "
                      "error (seed 19001) over the last kept model exceeds one standard error "
                      "sd(ddof 1)/sqrt(10); ladder: darcy vs base, drag vs last kept, "
                      "viscosity on last kept"),
        "verdict_rules": {
            "power_at_c_min": lowest,
            "power_rule": "lowest power of test 1 at c_min over sp_corr in {0, 0.5, 0.8} "
                          "(ruling R13)",
            "power_threshold": POWER_THRESHOLD,
            "testable": bool(lowest is not None and lowest >= POWER_THRESHOLD),
            "test1": "Darcy c > 0 on the fit sample, two-way clustered (company, year), "
                     "t with G - 1 df, one-sided 5%",
            "test2": "block permutation of whole company P histories, 1000 draws, seed 19002, "
                     "one-sided p < 0.05",
            "test3": "Darcy beats base on holdout sets A and B (clustered DM, one-sided 5%)",
            "test4": "cf_plus_darcy beats cf on A and B with c > 0 there (clustered DM)",
            "words": VERDICT_WORDS},
        "generator": {"matched_from_fit_sample": real, "settings": match["settings"],
                      **t_df_note, "layout": layout.summary(), "indirect_inference": match,
                      "planted": planted,
                      "seed_rule": "SeedSequence([19003, block, *keys]).generate_state(1, "
                                   "uint32)[0]",
                      "blocks": dict(BLOCKS),
                      "worlds": dict(n)},
        "calibration": {"c_min": cmin, "power_test1": power, "false_keep": false_keep,
                        "recovery": recovery, "payout": payout},
        "inputs": inputs or {},
    }


# --- a synthetic stand-in for the real panel (tests, --stand-in) -------------------------------

STAND_IN_WORLD = dict(gamma=0.3, p_ar=0.7, s_ar=0.6, t_df=5.0, e_scale=0.05, p_scale=0.08,
                      s_scale=0.06, year_sd=0.02)


def stand_in_panel(n_companies: int = 150, seed: int = 19_006, *, rho: float = 0.4,
                   e_ar: float = 0.2, c: float = 0.0, sp_corr: float = 0.5) -> CompanyPanel:
    """A locked "real" panel drawn from the generator (companies enter and leave, some with a
    one-year hole), fiscal years 2009-2022, common rows from 2012 with every lag."""
    rng = np.random.default_rng(seed)
    first, n_years = 2008, 15
    start = rng.integers(0, n_years // 2, n_companies)
    stop = n_years - rng.integers(0, n_years // 3, n_companies)
    years = np.arange(n_years)
    mask = (years >= start[:, None]) & (years < stop[:, None])
    hole = rng.random(n_companies) < 0.2
    mask[hole, rng.integers(0, n_years, int(hole.sum()))] = False
    params = world_params(STAND_IN_WORLD, rho=rho, e_ar=e_ar, c=c, sp_corr=sp_corr)
    out = fluidnet.company_panel(mask, params, seed)
    keep = mask.copy()
    keep[:, 2:] &= mask[:, 1:-1] & mask[:, :-2]
    keep[:, :2] = False
    keep &= (first + years >= design.FIRST_TARGET_YEAR)
    ci, ti = np.nonzero(keep)
    n = ci.size
    zero, yes, no = np.zeros(n), np.ones(n, dtype=bool), np.zeros(n, dtype=bool)
    cols = {
        "cik": (500_000 + ci).astype(np.int64), "fy": (first + ti).astype(np.int64),
        "sic": np.full(n, 3571, dtype=np.int32), "K_prev": np.full(n, 1e8),
        "I": out["I"][ci, ti], "S": out["S"][ci, ti], "J": zero, "R": out["R"][ci, ti],
        "R_prev": out["R"][ci, ti - 1], "P_prev": out["P"][ci, ti - 1],
        "I_prev": out["I"][ci, ti - 1], "S_prev": out["S"][ci, ti - 1],
        "sigma_prev": out["sigma"][ci, ti - 1], "log_K_prev": zero, "leverage_prev": zero,
        "cash_prev": zero, "sales_growth_prev": zero, "dK": zero, "identity_residual": zero,
        "identity_ok": yes, "continuing_fallback": no, "is_fit": yes,
        "holdout_set": np.full(n, "", dtype="<U1"), "common": yes,
        "collisions": np.zeros(n, dtype=np.int64),
    }
    cuts = {k: tuple(float(q) for q in np.quantile(cols[k], (0.01, 0.99)))
            for k in ("I", "S", "R")}
    return CompanyPanel(**cols, tag_used={}, cut_points=cuts,
                        median_R={y: 0.08 for y in range(design.FIRST_TARGET_YEAR - 1,
                                                         FIT_YEARS[-1] + 1)},
                        exclusions={r: {} for r in EXCLUSION_REASONS}, allow_holdout=False)

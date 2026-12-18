"""Stage 19 inference (spec 5.3, 7.3): two-way clustered t tests, the CV keep rule, the block
permutation of P histories and the company-clustered Diebold-Mariano test.

- Two-way clustered covariance (Cameron, Gelbach and Miller 2011): V = V_firm + V_year -
  V_firm-year, each part the OLS sandwich clustered on that grouping with its own small-sample
  factor G/(G - 1) (N - 1)/(N - K). When V has a materially negative eigenvalue (below
  -1e-10 times the largest in size) the negative eigenvalues are set to 0 and `psd_fixed` is
  recorded. The t test has G - 1 degrees of freedom, G the number of year clusters (spec 7.3).
  coef_test absorbs the year effects first (Frisch-Waugh: slopes residualised on the year
  dummies, K still counting them), so V is the covariance of the slopes alone. That is the
  slope block of the full sandwich; the full matrix nearly always has negative eigenvalues in
  the year-dummy directions (their year-cluster scores are zero by construction), which would
  flag a fix that does not concern the slopes.
- CV keep rule (spec 5.3): 10 folds by company, fixed seed; per fold the mean squared error of
  the current and the candidate model fitted on the other folds; the candidate is kept when
  the mean of the paired fold gains exceeds their standard error sd(ddof 1) / sqrt(folds)
  (the paired one-SE idea of Stage 18's stage0_cv.one_se_choice).
- Block permutation (spec 7.3 test 2): whole company histories of P_{t-1} are reassigned among
  companies covering exactly the same fiscal years; a company alone in its coverage keeps its
  own history. Darcy is refitted per draw; p = (1 + #{c_perm >= c}) / (draws + 1).
- Clustered DM (spec 7.3 tests 3-4): d = loss_a - loss_b, its mean over a company-clustered
  standard error (factor G/(G - 1)), t with G - 1 degrees of freedom, one-sided p that model a
  has the lower expected loss.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

from econostockes.companies.design import N_FOLDS, N_PERM, SEEDS
from econostockes.companies.models import LINEAR_COLUMNS, PARAM_NAME, _as_index, _design, fit_model

PSD_TOL = 1e-10


class TwoWayCov(tuple):
    """(cov, df), unpackable as a pair; also carries psd_fixed, min_eigenvalue and the cluster
    counts n_firm_clusters, n_year_clusters."""

    def __new__(cls, cov, df, **info):
        obj = super().__new__(cls, (cov, df))
        obj.__dict__.update(info)
        return obj


def _codes(groups) -> tuple[np.ndarray, int]:
    _, inv = np.unique(np.asarray(groups), return_inverse=True)
    inv = inv.ravel()
    return inv, int(inv.max()) + 1 if inv.size else 0


def _clustered_meat(scores, codes, g):
    sums = np.zeros((g, scores.shape[1]))
    np.add.at(sums, codes, scores)
    return sums.T @ sums


def twoway_clustered(X, e, firm, year, *, absorbed: int = 0) -> TwoWayCov:
    """Cameron-Gelbach-Miller two-way clustered covariance of OLS coefficients; df = G_year - 1.

    absorbed: columns partialled out of X beforehand (year effects), counted in K for the
    small-sample factor (N - 1) / (N - K).
    """
    X = np.asarray(X, dtype=float)
    e = np.asarray(e, dtype=float)
    n, k = X.shape
    k_all = k + absorbed
    if n <= k_all:
        raise ValueError("need more rows than coefficients")
    f, gf = _codes(firm)
    t, gt = _codes(year)
    if gf < 2 or gt < 2:
        raise ValueError("two-way clustering needs at least two firms and two years")
    cell, gc = _codes(f.astype(np.int64) * gt + t)
    bread = np.linalg.inv(X.T @ X)
    scores = X * e[:, None]
    small = (n - 1) / (n - k_all)
    v = np.zeros((k, k))
    for sign, codes, g in ((1, f, gf), (1, t, gt), (-1, cell, gc)):
        if g < 2:
            continue
        v += sign * g / (g - 1) * small * (bread @ _clustered_meat(scores, codes, g) @ bread)
    v = (v + v.T) / 2
    lam, vecs = np.linalg.eigh(v)
    scale = float(np.max(np.abs(lam))) if lam.size else 0.0
    fixed = bool(lam.min() < -PSD_TOL * scale)
    if fixed:
        v = (vecs * np.clip(lam, 0, None)) @ vecs.T
    return TwoWayCov(v, gt - 1, psd_fixed=fixed,
                     min_eigenvalue=float(lam.min() / scale) if scale > 0 else 0.0,
                     n_firm_clusters=gf, n_year_clusters=gt)


def coef_test(fitted, name: str = "c", *, one_sided: str | None = "greater") -> dict:
    """t test of one coefficient of a linear model with the two-way clustered covariance.

    one_sided: "greater" (H1: coefficient > 0), "less", or None (two-sided). ci95 is the
    two-sided 95% interval, t with G - 1 degrees of freedom.
    """
    if not fitted.is_linear:
        raise ValueError(f"coef_test needs a linear model; {fitted.name} is fitted by NLS")
    if one_sided not in ("greater", "less", None):
        raise ValueError("one_sided must be 'greater', 'less' or None")
    cols = [PARAM_NAME.get(c, c) for c in fitted.columns]
    if name not in cols or name.startswith("year_"):
        raise ValueError(f"{fitted.name} has no slope coefficient {name!r}")
    ny = sum(c.startswith("year_") for c in fitted.columns)
    dummies, slopes = fitted.X[:, :ny], fitted.X[:, ny:]
    slopes = slopes - dummies @ np.linalg.lstsq(dummies, slopes, rcond=None)[0]
    j = cols.index(name) - ny
    res = twoway_clustered(slopes, fitted.residuals, fitted.firm, fitted.year, absorbed=ny)
    cov, df = res
    est = float(fitted.params[name])
    se = float(np.sqrt(cov[j, j]))
    q = float(stats.t.ppf(0.975, df))
    out = {"parameter": name, "model": fitted.name, "outcome": fitted.outcome,
           "estimate": est, "se": se, "df": int(df), "one_sided": one_sided,
           "ci95": [est - q * se, est + q * se], "n": int(len(fitted.residuals)),
           "n_firm_clusters": res.n_firm_clusters, "n_year_clusters": res.n_year_clusters,
           "psd_fixed": res.psd_fixed}
    if se > 0:
        tstat = est / se
        p = {"greater": stats.t.sf(tstat, df), "less": stats.t.cdf(tstat, df),
             None: 2 * stats.t.sf(abs(tstat), df)}[one_sided]
        out.update(t=float(tstat), p_value=float(p))
    else:
        out.update(t=None, p_value=None, note="zero clustered variance: no t statistic")
    return out


# --- the CV keep rule --------------------------------------------------------------------------

def company_folds(cik, folds: int = N_FOLDS, seed: int = SEEDS["cv"]) -> np.ndarray:
    """Fold per row: companies (sorted CIKs) are shuffled with the seed and dealt round-robin."""
    companies, inv = np.unique(np.asarray(cik), return_inverse=True)
    order = np.random.default_rng(seed).permutation(len(companies))
    fold_of = np.empty(len(companies), dtype=np.int64)
    fold_of[order] = np.arange(len(companies)) % folds
    return fold_of[inv.ravel()]


def cv_keep(panel, rows, current: str, candidate: str, *, seed: int = SEEDS["cv"],
            folds: int = N_FOLDS, outcome: str = "I") -> dict:
    """Spec 5.3 keep rule: keep the candidate if its mean paired fold gain in squared error
    over the current model exceeds one standard error. A viscosity candidate is built on the
    current model (its last kept model)."""
    idx = _as_index(panel, rows)
    fold = company_folds(panel.cik[idx], folds, seed)
    cand_on = current if candidate == "viscosity" else None
    y = getattr(panel, outcome)
    mse = {"current": [], "candidate": []}
    mae = {"current": [], "candidate": []}
    converged = True
    for k in range(folds):
        train, test = idx[fold != k], idx[fold == k]
        for role, name, on in (("current", current, None), ("candidate", candidate, cand_on)):
            fitted = fit_model(name, panel, train, outcome=outcome, base_terms=on)
            converged &= fitted.converged
            err = y[test] - fitted.predict(panel, test)
            mse[role].append(float(np.mean(err ** 2)))
            mae[role].append(float(np.mean(np.abs(err))))
    gain = np.asarray(mse["current"]) - np.asarray(mse["candidate"])
    se = float(gain.std(ddof=1) / np.sqrt(folds))
    mean_gain = float(gain.mean())
    return {"current": current, "candidate": candidate, "candidate_base_terms": cand_on,
            "outcome": outcome, "seed": seed, "folds": folds, "n": int(idx.size),
            "n_companies": int(np.unique(panel.cik[idx]).size),
            "fold_mse_current": mse["current"], "fold_mse_candidate": mse["candidate"],
            "fold_mae_current": mae["current"], "fold_mae_candidate": mae["candidate"],
            "cv_mse_current": float(np.mean(mse["current"])),
            "cv_mse_candidate": float(np.mean(mse["candidate"])),
            "cv_mae_current": float(np.mean(mae["current"])),
            "cv_mae_candidate": float(np.mean(mae["candidate"])),
            "fold_gain": gain.tolist(), "mean_gain": mean_gain, "se_gain": se,
            "keep": bool(mean_gain > se), "all_converged": bool(converged)}


# --- block permutation -------------------------------------------------------------------------

def _strata(cik, fy) -> tuple[list[np.ndarray], dict]:
    """Per coverage pattern with at least two companies, an (m, T) matrix of row positions,
    companies in CIK order, years ascending; strata in sorted order of their year sets."""
    order = np.lexsort((fy, cik))
    cik_s, fy_s = cik[order], fy[order]
    starts = np.flatnonzero(np.r_[True, cik_s[1:] != cik_s[:-1]])
    ends = np.r_[starts[1:], len(cik_s)]
    groups: dict[tuple, list[np.ndarray]] = {}
    for a, b in zip(starts.tolist(), ends.tolist()):
        groups.setdefault(tuple(fy_s[a:b].tolist()), []).append(order[a:b])
    strata = [np.vstack(groups[key]) for key in sorted(groups) if len(groups[key]) > 1]
    n_companies = len(starts)
    n_permuted = int(sum(s.shape[0] for s in strata))
    return strata, {"n_companies": int(n_companies), "n_permuted": n_permuted,
                    "n_alone": int(n_companies - n_permuted), "n_strata": len(strata)}


def _apply(p, strata, rng) -> np.ndarray:
    out = p.copy()
    for s in strata:
        out[s] = p[s[rng.permutation(s.shape[0])]]
    return out


def permute_histories(panel, rows, rng) -> tuple[np.ndarray, dict]:
    """One draw of P_{t-1} on the given rows (aligned to them) with whole company histories
    reassigned among companies of identical year coverage, and the stratum counts."""
    idx = _as_index(panel, rows)
    strata, info = _strata(panel.cik[idx], panel.fy[idx])
    return _apply(panel.P_prev[idx].astype(float), strata, rng), info


def block_permutation(panel, rows, *, draws: int = N_PERM, seed: int = SEEDS["perm"],
                      outcome: str = "I", keep_draws: bool = False) -> dict:
    """Spec 7.3 test 2: Darcy's c against its distribution under reassigned P histories.

    Darcy is refitted per draw through Frisch-Waugh (P residualised on the year effects,
    I_{t-1} and S_{t-1}), which is the same OLS c. p_greater (p_less) counts draws at or
    above (below) the observed c, plus one, over draws + 1.
    """
    idx = _as_index(panel, rows)
    fitted = fit_model("darcy", panel, idx, outcome=outcome)
    years = sorted(set(panel.fy[idx].tolist()))
    Q, _ = np.linalg.qr(_design(panel, idx, years, LINEAR_COLUMNS["base"]))
    y = getattr(panel, outcome)[idx].astype(float)
    y_res = y - Q @ (Q.T @ y)

    def c_of(p):
        p_res = p - Q @ (Q.T @ p)
        return float(p_res @ y_res / (p_res @ p_res))

    p0 = panel.P_prev[idx].astype(float)
    c_obs = c_of(p0)
    strata, info = _strata(panel.cik[idx], panel.fy[idx])
    rng = np.random.default_rng(seed)
    c_perm = np.array([c_of(_apply(p0, strata, rng)) for _ in range(draws)])
    out = {"c": float(fitted.params["c"]), "c_frisch_waugh": c_obs, "outcome": outcome,
           "draws": int(draws), "seed": int(seed),
           "p_greater": float((1 + np.sum(c_perm >= c_obs)) / (draws + 1)),
           "p_less": float((1 + np.sum(c_perm <= c_obs)) / (draws + 1)),
           "perm_c_mean": float(c_perm.mean()) if draws else None,
           "perm_c_sd": float(c_perm.std(ddof=1)) if draws > 1 else None, **info}
    if keep_draws:
        out["c_draws"] = c_perm.tolist()
    return out


# --- clustered Diebold-Mariano -----------------------------------------------------------------

def clustered_dm(loss_a, loss_b, firm) -> dict:
    """Mean of loss_a - loss_b over its company-clustered SE; one-sided p that a is better."""
    a = np.asarray(loss_a, dtype=float)
    b = np.asarray(loss_b, dtype=float)
    d = a - b
    codes, g = _codes(firm)
    if g < 2:
        raise ValueError("need at least two companies")
    n = d.size
    mean = float(d.mean())
    sums = np.bincount(codes, weights=d - mean, minlength=g)
    se = float(np.sqrt(g / (g - 1) * np.sum(sums ** 2)) / n)
    out = {"mean_difference": mean, "mean_loss_a": float(a.mean()),
           "mean_loss_b": float(b.mean()), "se": se, "df": g - 1, "n": int(n),
           "n_firms": int(g)}
    if se > 0:
        stat = mean / se
        out.update(statistic=float(stat), p_value=float(stats.t.cdf(stat, g - 1)))
    else:
        out.update(statistic=None, p_value=0.0 if mean < 0 else 1.0,
                   note="zero clustered variance: p set from the sign of the mean difference")
    return out

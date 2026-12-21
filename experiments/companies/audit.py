"""Stage 19 audit after the holdout -> results/companies/audit.json (added 2026-12-21).

    uv run python -m experiments.companies.audit

Post hoc and descriptive: nothing here changes the frozen rules, the fit or the verdict. It
compares the calibration's synthetic worlds with the real fit (tail heaviness, spread of c-hat,
power with the real standard error), counts what each field of the common sample costs, and
redoes the cash-identity check as spec 7.4 words it (drop failing rows, keep unchecked ones).
The holdout lock stays on (allow_holdout=False). On the larger sample without the leverage
requirement only counts and each variable alone are reported: no model is fitted there, so a
new test on it can still be frozen first.
"""
from __future__ import annotations

import datetime as dt
import json

import numpy as np
from scipy import optimize, stats

from econostockes.companies import models
from econostockes.companies.calibrate import ALPHA, fit_rows, load_frozen
from econostockes.companies.inference import coef_test
from econostockes.companies.panel import COMMON_REQUIRES, CompanyPanel, load_company_panel
from econostockes.companies.sec_download import ROOT
from econostockes.discovery.holdout import sha256_file
from econostockes.discovery.stage0_config import git_state, jsonable, write_json

RESULTS = ROOT / "results" / "companies"
RAW = ROOT / "data" / "raw" / "sec"
FACTS = ROOT / "data" / "interim" / "sec" / "facts.npz"
OUT = RESULTS / "audit.json"


def power_with_se(c: float, se: float, df: int, alpha: float = ALPHA) -> float:
    """Power of the one-sided t test for a true slope c when its standard error is se."""
    return float(1.0 - stats.nct.cdf(stats.t.ppf(1.0 - alpha, df), df, c / se))


def calibration_gap(frozen: dict, fit: dict) -> dict:
    se, df = float(fit["test1"]["se"]), int(fit["test1"]["df"])
    cmin, sd_p = float(frozen["c_min"]), float(frozen["sd_P"])
    ii = frozen["generator"]["indirect_inference"]
    kurt = ii["check"]["statistics"]["resid_kurtosis"]
    by_sp = {}
    for k, v in frozen["calibration"]["power_test1"]["by_sp_corr"].items():
        sd = float(v["c_hat"]["sd"])
        by_sp[k] = {"calibrated_power": v["power"], "synthetic_sd_c_hat": sd,
                    "real_se_over_synthetic_sd": se / sd}
    c80 = float(optimize.brentq(lambda c: power_with_se(c, se, df) - 0.8, 0.0, 50 * se))
    grid = sorted(ii["table"], key=lambda r: r["distance"])[:7]
    return {
        "resid_kurtosis": {"real": kurt["real"], "synthetic_mean": kurt["synthetic_mean"]},
        "real_se_c": se, "df": df, "c_min": cmin, "by_sp_corr": by_sp,
        "power_at_c_min_with_real_se": power_with_se(cmin, se, df),
        "power_rule": "noncentral t with the fitted Darcy SE and G - 1 df; assumes that SE is "
                      "the true sampling spread, so it is approximate",
        "c_for_80pct_power_with_real_se": c80,
        "c_for_80pct_power_as_share_of_capital_per_sd_P": c80 * sd_p,
        "nearest_grid_points": [{k: r[k] for k in ("rho", "e_ar", "distance")} for r in grid],
    }


def _make_up(panel: CompanyPanel, rows: np.ndarray) -> dict:
    return {
        "rows": int(rows.sum()),
        "companies": int(np.unique(panel.cik[rows]).size),
        "median_K_prev": float(np.exp(np.median(panel.log_K_prev[rows]))),
        "share_loss_making_prev_year": float(np.mean(panel.R_prev[rows] < 0)),
        "sd_P_prev": float(np.std(panel.P_prev[rows], ddof=1)),
    }


def sample_cost(panel: CompanyPanel, rows: np.ndarray) -> dict:
    finite = {f: np.isfinite(getattr(panel, f)) for f in COMMON_REQUIRES}
    without = {f: np.logical_and.reduce([v for k, v in finite.items() if k != f])
               for f in COMMON_REQUIRES}
    return {"rows_in_sample": len(panel),
            "rows_if_field_not_required": {f: int(m.sum()) for f, m in without.items()},
            "common": _make_up(panel, rows),
            "without_leverage_requirement": _make_up(panel, without["leverage_prev"])}


def _darcy(panel: CompanyPanel, rows: np.ndarray) -> dict:
    t = coef_test(models.fit_model("darcy", panel, rows), "c", one_sided="greater")
    return {"rows": int(rows.sum()), "c": t["estimate"], "se": t["se"], "p_greater": t["p_value"]}


def identity_check(panel: CompanyPanel, rows: np.ndarray) -> dict:
    checked = np.isfinite(panel.identity_residual)
    failing = rows & checked & ~panel.identity_ok
    return {"failing": int(failing.sum()), "unchecked": int((rows & ~checked).sum()),
            "as_run_ok_rows_only": _darcy(panel, rows & panel.identity_ok),
            "as_spec_7_4_drop_failing_only": _darcy(panel, rows & ~failing)}


def main() -> None:
    frozen = load_frozen(RESULTS / "frozen_rules.json")
    fit = json.loads((RESULTS / "fit.json").read_text())
    panel = load_company_panel(FACTS, RAW / "submissions.zip", allow_holdout=False)
    rows = fit_rows(panel)
    main_fit = _darcy(panel, rows)
    if main_fit["c"] != fit["test1"]["estimate"]:
        raise RuntimeError("the panel does not reproduce fit.json's Darcy slope")
    sha, dirty = git_state()
    industry = fit["sensitivity"]["industry_demeaned_P"]
    body = {
        "note": "post hoc audit, no verdict; holdout lock on",
        "git_sha": sha, "git_dirty": dirty,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "inputs": {"frozen_checksum": frozen["checksum"],
                   "fit_sha256": sha256_file(RESULTS / "fit.json"),
                   "facts_sha256": sha256_file(FACTS)},
        "calibration_gap": calibration_gap(frozen, fit),
        "sample_cost": sample_cost(panel, rows),
        "identity_check": identity_check(panel, rows),
        "industry_medians_last_year": max(int(y) for y in industry["medians_fy"]),
    }
    bad: list[str] = []
    clean = jsonable(body, bad)
    if bad:
        raise ValueError(f"non-finite values in audit output at {bad}")
    write_json(OUT, clean)
    print(json.dumps(clean, indent=1))


if __name__ == "__main__":
    main()

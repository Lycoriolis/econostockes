"""Data-quality counts of the Stage 19 fit sample -> results/companies/data_counts.json.

Spec 7.1: before the rules are frozen only counts, cut points and each variable's own
distribution and autocorrelation are computed. Nothing here relates one variable to another;
in particular nothing pairs P (or R) with a flow (I, J, S, dK). The panel is loaded with the
holdout lock on (allow_holdout=False), so every number comes from fit companies, 2012-2022.
"""
from __future__ import annotations

import datetime as dt
import json

import numpy as np

from econostockes.companies import design
from econostockes.companies.facts import TAGS, tag_choices
from econostockes.companies.panel import (
    COMMON_REQUIRES,
    IDENTITY_TOL,
    CompanyPanel,
    fit_statistics,
    load_company_panel,
)
from econostockes.companies.sec_download import ROOT
from econostockes.discovery.stage0_config import git_state, jsonable, write_json

RAW = ROOT / "data" / "raw" / "sec"
FACTS = ROOT / "data" / "interim" / "sec" / "facts.npz"
OUT = ROOT / "results" / "companies" / "data_counts.json"
VARIABLES = ("K_prev", "I", "S", "J", "R", "dK", "R_prev", "P_prev", "I_prev", "S_prev",
             "sigma_prev", "log_K_prev", "leverage_prev", "cash_prev", "sales_growth_prev",
             "identity_residual")
QUANTILES = (0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1.0)


def _by(keys: np.ndarray, mask: np.ndarray | None = None) -> dict[str, int]:
    k = keys if mask is None else keys[mask]
    vals, n = np.unique(k, return_counts=True)
    return {str(v): int(c) for v, c in zip(vals.tolist(), n.tolist())}


def _lag1_pairs(panel: CompanyPanel, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Indices (r, r_prev) of rows whose company has a row in the previous fiscal year."""
    idx = np.flatnonzero(rows)
    key = panel.cik[idx].astype(np.int64) * 10_000 + panel.fy[idx].astype(np.int64)
    order = np.argsort(key)
    idx, key = idx[order], key[order]
    pos = np.searchsorted(key, key - 1)
    ok = (pos < len(key)) & (key[np.minimum(pos, max(len(key) - 1, 0))] == key - 1)
    return idx[ok], idx[pos[ok]]


def own_distribution(x: np.ndarray, rows: np.ndarray, pairs) -> dict:
    """One variable alone: its quantiles and its within-company lag-1 autocorrelation."""
    v = x[rows]
    fin = v[np.isfinite(v)]
    out = {"rows": int(v.size), "missing": int(v.size - fin.size)}
    if fin.size:
        out.update(mean=float(fin.mean()), sd=None,
                   quantiles={f"q{q:g}": float(np.quantile(fin, q)) for q in QUANTILES})
        if fin.size > 1:
            out["sd"] = float(fin.std(ddof=1))
        else:
            out["sd_reason"] = "one finite value"
    else:
        out.update(mean=None, sd=None, quantiles=None, reason="no finite value")
    a, b = x[pairs[0]], x[pairs[1]]
    ok = np.isfinite(a) & np.isfinite(b)
    ac = {"pairs": int(ok.sum()), "value": None}
    if ok.sum() < 3:
        ac["reason"] = "fewer than 3 consecutive-year pairs"
    elif np.std(a[ok]) == 0 or np.std(b[ok]) == 0:
        ac["reason"] = "constant variable"
    else:
        ac["value"] = float(np.corrcoef(a[ok], b[ok])[0, 1])
    out["lag1_autocorr"] = ac
    return out


def counts(panel: CompanyPanel) -> dict:
    """Every count and own-variable statistic allowed by spec 7.1, from a locked panel."""
    if panel.allow_holdout or not np.all(panel.is_fit):
        raise RuntimeError("holdout: data counts are computed on the locked fit panel only")
    fy = panel.fy.astype(str)
    sic2 = np.char.zfill((panel.sic // 100).astype(str), 2)
    common = panel.common
    all_rows = np.ones(len(panel), dtype=bool)

    def companies(mask):
        return {y: int(np.unique(panel.cik[mask & (fy == y)]).size)
                for y in sorted(set(fy[mask].tolist()))}

    tags = {}
    for name in TAGS:
        used = panel.tag_used[name]
        choices = tag_choices(name)
        tags[name] = {"missing": int((used < 0).sum()),
                      "missing_by_year": _by(fy, used < 0),
                      "tag_used": {choices[i]: int((used == i).sum())
                                   for i in range(len(choices))}}
    tu = {n: panel.tag_used[n] >= 0 for n in ("ltd_noncurrent", "debt_current", "ltd",
                                               "short_term_borrowings")}
    prim = tu["ltd_noncurrent"] & tu["debt_current"]
    prim_part = (tu["ltd_noncurrent"] ^ tu["debt_current"]) & ~prim
    fb = ~prim & tu["ltd"] & tu["short_term_borrowings"]
    fb_part = ~prim & ~fb & (tu["ltd"] ^ tu["short_term_borrowings"])

    checked = np.isfinite(panel.identity_residual)
    failed = checked & ~panel.identity_ok

    def identity(keys):
        return {k: {"checked": int((checked & (keys == k)).sum()),
                    "failed": int((failed & (keys == k)).sum()),
                    "unchecked": int((~checked & (keys == k)).sum())}
                for k in sorted(set(keys.tolist()))}

    frozen = fit_statistics(panel)
    pairs_all = _lag1_pairs(panel, all_rows)
    pairs_common = _lag1_pairs(panel, common)
    return {
        "sample": {
            "rows": int(len(panel)), "companies": int(np.unique(panel.cik).size),
            "rows_by_year": _by(fy), "companies_by_year": companies(all_rows),
            "rows_by_sic2": _by(sic2),
            "common_rows": int(common.sum()),
            "common_companies": int(np.unique(panel.cik[common]).size),
            "common_rows_by_year": _by(fy, common), "common_companies_by_year": companies(common),
            "common_rows_by_sic2": _by(sic2, common),
            "common_requires": list(COMMON_REQUIRES),
        },
        "exclusions": {"by_reason": {r: sum(d.values()) for r, d in panel.exclusions.items()},
                       "by_reason_and_year": {r: {str(y): n for y, n in d.items()}
                                              for r, d in panel.exclusions.items()}},
        "tags": tags,
        "leverage_pairs_in_year_t": {
            "primary_both": int(prim.sum()), "primary_one_only": int(prim_part.sum()),
            "fallback_both": int(fb.sum()), "fallback_one_only": int(fb_part.sum()),
            "neither": int((~prim & ~fb & ~prim_part & ~fb_part).sum())},
        "operating_income_missing_by_sic2": _by(sic2, ~np.isfinite(panel.R)),
        "identity": {"tolerance_share_of_K_prev": IDENTITY_TOL,
                     "checked": int(checked.sum()), "failed": int(failed.sum()),
                     "unchecked": int((~checked).sum()),
                     "by_year": identity(fy), "by_sic2": identity(sic2)},
        "fiscal_year_collisions": {"rows": int((panel.collisions > 0).sum()),
                                   "losing_periods": int(panel.collisions.sum()),
                                   "rows_by_year": _by(fy, panel.collisions > 0)},
        "continuing_fallback": {"rows": int(panel.continuing_fallback.sum()),
                                "rows_by_year": _by(fy, panel.continuing_fallback)},
        "frozen": {**frozen, "median_R": {str(y): m for y, m in frozen["median_R"].items()}},
        "variables": {
            "all_rows": {v: own_distribution(getattr(panel, v), all_rows, pairs_all)
                         for v in VARIABLES},
            "common_rows": {v: own_distribution(getattr(panel, v), common, pairs_common)
                            for v in VARIABLES},
        },
    }


def build(facts_path=FACTS, submissions_path=RAW / "submissions.zip",
          manifest_path=RAW / "manifest.json") -> dict:
    panel = load_company_panel(facts_path, submissions_path, allow_holdout=False)
    sha, dirty = git_state()
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    bad: list[str] = []
    out = jsonable({
        "design_version": design.DESIGN_VERSION, "git_sha": sha, "git_dirty": dirty,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "holdout_lock": "allow_holdout=False: fit companies, fiscal years 2012-2022",
        "inputs": {n: {k: r.get(k) for k in ("sha256", "bytes", "downloaded_at", "url")}
                   for n, r in manifest.items()},
        **counts(panel)}, bad)
    if bad:
        raise ValueError(f"non-finite values without a reason at {bad}")
    return out


def main() -> None:
    out = build()
    write_json(OUT, out)
    print(f"wrote {OUT}: {out['sample']['rows']} rows, {out['sample']['common_rows']} common")


if __name__ == "__main__":
    main()

"""Stage 19: the annual company panel with its holdout lock (spec 4.3-4.6, 7.1-7.2).

One row per company-year t (the target year). With K_{t-1} = Assets at the end of t-1:
- I = -NetCashProvidedByUsedInInvestingActivities_t / K_{t-1} (capital inflow),
  S = operating cash flow_t / K_{t-1}, J = financing cash flow_t / K_{t-1},
  R = operating income_t / K_{t-1} (OperatingIncomeLoss, else Revenues - CostsAndExpenses),
  dK = (K_t - K_{t-1}) / K_{t-1}.
- P_s = R_s - median of R_s over fit companies in year s; P_prev = P_{t-1}.
- sigma_s = sample standard deviation (ddof 1) of R over years s, s-1, s-2 when at least two
  of them exist; sigma_prev = sigma_{t-1}, i.e. R over the 2-3 years before t.
- Controls dated t-1: log K, leverage = (LongTermDebtNoncurrent + DebtCurrent) / K, else
  (LongTermDebt + ShortTermBorrowings) / K (a pair counts only when both of its tags are
  reported: a missing value is never imputed), cash = CashAndCashEquivalentsAtCarryingValue / K,
  sales growth = revenue_t / revenue_{t-1} - 1 (revenue_{t-1} > 0).
- Cash identity S + J - I + FX - dCash / K_{t-1}, reported, never used to drop rows. A missing
  FX line counts as no exchange-rate effect; a missing cash-flow or dCash term leaves the
  identity unchecked (residual NaN).

Sample (spec 4.4): SIC from submissions.zip, financials (6000-6999) and utilities (4900-4949)
out, a company absent from submissions or without a SIC out (counted, never assigned an
industry); K_{t-1} >= 10 million USD; target years 2012-2025.

Winsorising (spec 4.5): each yearly series (I, S, J, R, dK, leverage, cash, sales growth,
log K, sigma) is clipped at its 1st/99th percentile over fit rows (fit companies, target years
2012-2022, in the sample), frozen, applied to every row; lags take the clipped value. P is built
from the clipped R. The identity residual is a diagnostic and is not clipped.

Holdout lock (spec 7.2): without `allow_holdout=True` the held-out companies and every fiscal
year >= 2023 are removed from the facts before anything is computed. Statistics come from fit
rows only in both modes, so unlocking changes no fit-side number.
"""
from __future__ import annotations

import dataclasses
import json
import re
import zipfile

import numpy as np

from econostockes.companies.design import (
    EXCLUDED_SIC,
    FIRST_TARGET_YEAR,
    FIT_YEARS,
    HOLDOUT_YEARS,
    MIN_ASSETS,
    WINSOR,
    is_holdout_company,
)
from econostockes.companies.facts import FactTable

WINSORISED = ("I", "S", "J", "R", "dK", "leverage", "cash", "sales_growth", "log_K", "sigma")
COMMON_REQUIRES = ("I", "I_prev", "S_prev", "P_prev", "sigma_prev", "log_K_prev",
                   "leverage_prev", "cash_prev", "sales_growth_prev")
IDENTITY_TOL = 1e-3          # |residual| <= 0.1% of K_{t-1}
EXCLUSION_REASONS = ("no_submissions", "missing_sic", "financial_sic", "utility_sic",
                     "no_lagged_assets", "small_lagged_assets")
LAST_FIT_YEAR = FIT_YEARS[-1]
TARGET_YEARS = range(FIRST_TARGET_YEAR, HOLDOUT_YEARS[-1] + 1)
_SUBMISSION = re.compile(r"(?:^|/)CIK(\d{10})\.json$")

ROW_FIELDS = ("cik", "fy", "sic", "K_prev", "I", "S", "J", "R", "R_prev", "P_prev", "I_prev",
              "S_prev", "sigma_prev", "log_K_prev", "leverage_prev", "cash_prev",
              "sales_growth_prev", "dK", "identity_residual", "identity_ok",
              "continuing_fallback", "is_fit", "holdout_set", "common", "collisions")


@dataclasses.dataclass(frozen=True)
class CompanyPanel:
    """Aligned arrays, one row per company-year in the sample (see the module docstring).

    identity_ok: the identity could be checked and holds within IDENTITY_TOL.
    continuing_fallback: a cash flow the row uses (cfi, cfo, cff at t; cfi, cfo at t-1) came
    from a continuing-operations tag. holdout_set: "" fit row, "A" held-out company and
    fy <= 2022, "B" fit company and fy >= 2023, "C" held-out company and fy >= 2023.
    common: the target I and every predictor of every model in spec 5.2-5.4 exist (spec 4.6).
    tag_used: per logical name of facts.TAGS, the tag index used in year t (-1 missing).
    cut_points: series -> (low, high), frozen from fit rows. median_R: year -> median of R over
    fit companies. exclusions: reason -> fiscal year -> company-years dropped.
    """
    cik: np.ndarray
    fy: np.ndarray
    sic: np.ndarray
    K_prev: np.ndarray
    I: np.ndarray  # noqa: E741 (the spec's name)
    S: np.ndarray
    J: np.ndarray
    R: np.ndarray
    R_prev: np.ndarray
    P_prev: np.ndarray
    I_prev: np.ndarray
    S_prev: np.ndarray
    sigma_prev: np.ndarray
    log_K_prev: np.ndarray
    leverage_prev: np.ndarray
    cash_prev: np.ndarray
    sales_growth_prev: np.ndarray
    dK: np.ndarray
    identity_residual: np.ndarray
    identity_ok: np.ndarray
    continuing_fallback: np.ndarray
    is_fit: np.ndarray
    holdout_set: np.ndarray
    common: np.ndarray
    collisions: np.ndarray
    tag_used: dict
    cut_points: dict
    median_R: dict
    exclusions: dict
    allow_holdout: bool

    def __len__(self) -> int:
        return len(self.cik)


def parse_sic(value) -> int | None:
    s = str(value).strip() if value is not None else ""
    return int(s) if s.isdigit() and int(s) > 0 else None


def load_sic(submissions_path, *, ciks=None) -> dict[int, int | None]:
    """CIK -> SIC code (None when empty) from the per-company members CIK##########.json.

    Members are read one at a time; the paginated history files are skipped.
    """
    out: dict[int, int | None] = {}
    with zipfile.ZipFile(submissions_path) as zf:
        for info in zf.infolist():
            m = _SUBMISSION.search(info.filename)
            if not m:
                continue
            cik = int(m.group(1))
            if ciks is not None and cik not in ciks:
                continue
            with zf.open(info) as fh:
                out[cik] = parse_sic(json.load(fh).get("sic"))
    return out


def _subset(t: FactTable, keep: np.ndarray) -> FactTable:
    return FactTable(cik=t.cik[keep], fy=t.fy[keep], period_start=t.period_start[keep],
                     period_end=t.period_end[keep],
                     values={n: v[keep] for n, v in t.values.items()},
                     tag_used={n: v[keep] for n, v in t.tag_used.items()},
                     collisions=t.collisions[keep])


def _holdout_mask(cik: np.ndarray) -> np.ndarray:
    flags = {c: is_holdout_company(c) for c in np.unique(cik).tolist()}
    return np.array([flags[c] for c in cik.tolist()], dtype=bool)


def _lag(x: np.ndarray, prev: np.ndarray) -> np.ndarray:
    out = np.full(x.shape, np.nan)
    ok = prev >= 0
    out[ok] = x[prev[ok]]
    return out


def _div(num: np.ndarray, den: np.ndarray) -> np.ndarray:
    out = np.full(num.shape, np.nan)
    ok = np.isfinite(num) & np.isfinite(den) & (den > 0)
    out[ok] = num[ok] / den[ok]
    return out


def _cut(x: np.ndarray, rows: np.ndarray, name: str) -> tuple[float, float]:
    v = x[rows & np.isfinite(x)]
    if v.size == 0:
        raise ValueError(f"no fit rows with {name}; cannot set its winsorising cut points")
    lo, hi = np.quantile(v, WINSOR)
    return float(lo), float(hi)


def _clip(x: np.ndarray, cut: tuple[float, float]) -> np.ndarray:
    return np.where(np.isfinite(x), np.clip(x, *cut), np.nan)


def _sigma(r: np.ndarray, prev: np.ndarray) -> np.ndarray:
    prev2 = np.where(prev >= 0, prev[np.maximum(prev, 0)], -1)
    stack = np.vstack([r, _lag(r, prev), _lag(r, prev2)])
    n = np.isfinite(stack).sum(axis=0)
    out = np.full(r.shape, np.nan)
    ok = n >= 2
    if ok.any():
        out[ok] = np.nanstd(stack[:, ok], axis=0, ddof=1)
    return out


def _exclusion_reason(sic: dict, cik: np.ndarray, k_prev: np.ndarray) -> np.ndarray:
    """Per row the first reason it leaves the sample, "" when it stays."""
    (f_lo, f_hi), (u_lo, u_hi) = EXCLUDED_SIC
    reason = np.full(cik.shape, "", dtype="<U24")
    for i, c in enumerate(cik.tolist()):
        if c not in sic:
            reason[i] = "no_submissions"
        elif sic[c] is None:
            reason[i] = "missing_sic"
        elif f_lo <= sic[c] <= f_hi:
            reason[i] = "financial_sic"
        elif u_lo <= sic[c] <= u_hi:
            reason[i] = "utility_sic"
    left = reason == ""
    reason[left & ~np.isfinite(k_prev)] = "no_lagged_assets"
    reason[left & np.isfinite(k_prev) & (k_prev < MIN_ASSETS)] = "small_lagged_assets"
    return reason


def build_panel(facts: FactTable, sic: dict[int, int | None], *,
                allow_holdout: bool = False) -> CompanyPanel:
    """The panel from a FactTable and a CIK -> SIC map (see load_company_panel)."""
    if not allow_holdout:
        facts = _subset(facts, ~_holdout_mask(facts.cik) & (facts.fy <= LAST_FIT_YEAR))
    order = np.lexsort((facts.fy, facts.cik))
    facts = _subset(facts, order)
    key = facts.cik.astype(np.int64) * 10_000 + facts.fy.astype(np.int64)
    if np.any(np.diff(key) == 0):
        raise ValueError("the facts table has more than one row for a company and fiscal year")
    pos = np.searchsorted(key, key - 1)
    prev = np.where((pos < len(key)) & (key[np.minimum(pos, len(key) - 1)] == key - 1), pos, -1)
    prev = prev.astype(np.int64)

    v = facts.values
    k = v["assets"]
    k_prev = _lag(k, prev)
    oi = np.where(np.isfinite(v["op_income"]), v["op_income"],
                  v["revenues_for_oi"] - v["costs_and_expenses"])
    primary = v["ltd_noncurrent"] + v["debt_current"]
    debt = np.where(np.isfinite(primary), primary, v["ltd"] + v["short_term_borrowings"])
    rev_prev = _lag(v["revenue"], prev)
    raw = {
        "I": _div(-v["cfi"], k_prev), "S": _div(v["cfo"], k_prev), "J": _div(v["cff"], k_prev),
        "R": _div(oi, k_prev), "dK": _div(k - k_prev, k_prev),
        "leverage": _div(debt, k), "cash": _div(v["cash"], k),
        "sales_growth": _div(v["revenue"], rev_prev) - 1.0,
        "log_K": np.log(np.where(k > 0, k, np.nan)),
    }
    fx = np.where(np.isfinite(v["fx"]), v["fx"], 0.0)
    residual = _div(v["cfo"] + v["cff"] + v["cfi"] + fx - v["dcash"], k_prev)

    holdout_co = _holdout_mask(facts.cik)
    reason = _exclusion_reason(sic, facts.cik, k_prev)
    in_sample = reason == ""
    fy = facts.fy
    fit_rows = in_sample & ~holdout_co & (fy >= FIT_YEARS[0]) & (fy <= LAST_FIT_YEAR)

    cut_points: dict[str, tuple[float, float]] = {}
    w: dict[str, np.ndarray] = {}
    for name in WINSORISED:
        x = _sigma(w["R"], prev) if name == "sigma" else raw[name]
        cut_points[name] = _cut(x, fit_rows, name)
        w[name] = _clip(x, cut_points[name])

    median_rows = in_sample & ~holdout_co & np.isfinite(w["R"]) & (fy >= FIRST_TARGET_YEAR - 1)
    median_R = {int(y): float(np.median(w["R"][median_rows & (fy == y)]))
                for y in np.unique(fy[median_rows]).tolist()}
    med = np.array([median_R.get(int(y), np.nan) for y in fy.tolist()])
    p = w["R"] - med

    cont = np.zeros(len(fy), dtype=bool)
    for name in ("cfi", "cfo", "cff"):
        cont |= facts.continuing_fallback(name)
    for name in ("cfi", "cfo"):
        cont |= _lag(facts.continuing_fallback(name).astype(float), prev) == 1.0

    target = (fy >= TARGET_YEARS[0]) & (fy <= TARGET_YEARS[-1])
    rows = np.flatnonzero(target & in_sample)
    exclusions = {r: {} for r in EXCLUSION_REASONS}
    for r, y in zip(reason[target & ~in_sample].tolist(), fy[target & ~in_sample].tolist()):
        exclusions[r][int(y)] = exclusions[r].get(int(y), 0) + 1

    ho, late = holdout_co[rows], fy[rows] > LAST_FIT_YEAR
    if not allow_holdout and (ho.any() or late.any()):
        raise RuntimeError("holdout")
    hset = np.full(len(rows), "", dtype="<U1")
    hset[ho & ~late], hset[~ho & late], hset[ho & late] = "A", "B", "C"
    cols = {
        "cik": facts.cik[rows], "fy": fy[rows],
        "sic": np.array([sic[c] for c in facts.cik[rows].tolist()], dtype=np.int32),
        "K_prev": k_prev[rows], "I": w["I"][rows], "S": w["S"][rows], "J": w["J"][rows],
        "R": w["R"][rows], "R_prev": _lag(w["R"], prev)[rows], "P_prev": _lag(p, prev)[rows],
        "I_prev": _lag(w["I"], prev)[rows], "S_prev": _lag(w["S"], prev)[rows],
        "sigma_prev": _lag(w["sigma"], prev)[rows], "log_K_prev": _lag(w["log_K"], prev)[rows],
        "leverage_prev": _lag(w["leverage"], prev)[rows],
        "cash_prev": _lag(w["cash"], prev)[rows],
        "sales_growth_prev": _lag(w["sales_growth"], prev)[rows], "dK": w["dK"][rows],
        "identity_residual": residual[rows],
        "identity_ok": np.isfinite(residual[rows]) & (np.abs(residual[rows]) <= IDENTITY_TOL),
        "continuing_fallback": cont[rows], "is_fit": hset == "", "holdout_set": hset,
        "collisions": facts.collisions[rows],
    }
    cols["common"] = np.logical_and.reduce([np.isfinite(cols[n]) for n in COMMON_REQUIRES])
    return CompanyPanel(**cols, tag_used={n: u[rows] for n, u in facts.tag_used.items()},
                        cut_points=cut_points, median_R=median_R,
                        exclusions={r: dict(sorted(d.items())) for r, d in exclusions.items()},
                        allow_holdout=allow_holdout)


def load_company_panel(facts_path, submissions_path, *, allow_holdout: bool = False,
                       years=None, ciks=None) -> CompanyPanel:
    """The panel from facts.npz (facts.FactTable.save) and submissions.zip.

    Without allow_holdout, held-out companies and fiscal years >= 2023 are dropped from the
    facts before any statistic is computed, and asking for them through `years` or `ciks`
    raises RuntimeError("holdout"). `years` and `ciks` only restrict the rows returned; the
    statistics (cut points, medians) always come from every fit row.
    """
    if not allow_holdout:
        if years is not None and any(int(y) > LAST_FIT_YEAR for y in years):
            raise RuntimeError("holdout")
        if ciks is not None and any(is_holdout_company(int(c)) for c in ciks):
            raise RuntimeError("holdout")
    facts = FactTable.load(facts_path)
    sic = load_sic(submissions_path, ciks=set(np.unique(facts.cik).tolist()))
    panel = build_panel(facts, sic, allow_holdout=allow_holdout)
    if years is None and ciks is None:
        return panel
    keep = np.ones(len(panel), dtype=bool)
    if years is not None:
        keep &= np.isin(panel.fy, np.array(list(years), dtype=np.int64))
    if ciks is not None:
        keep &= np.isin(panel.cik, np.array(list(ciks), dtype=np.int64))
    return select_rows(panel, keep)


def select_rows(panel: CompanyPanel, keep: np.ndarray) -> CompanyPanel:
    """The same panel restricted to some rows; frozen statistics unchanged."""
    return dataclasses.replace(panel, **{f: getattr(panel, f)[keep] for f in ROW_FIELDS},
                               tag_used={n: u[keep] for n, u in panel.tag_used.items()})


def fit_statistics(panel: CompanyPanel) -> dict:
    """Winsorising cut points and the yearly medians of R through 2022, from fit rows only."""
    return {"winsor": list(WINSOR),
            "cut_points": {n: list(c) for n, c in panel.cut_points.items()},
            "median_R": {y: m for y, m in panel.median_R.items() if y <= LAST_FIT_YEAR}}

import json
import math
import re
import zipfile

import numpy as np
import pytest

from econostockes.companies import design
from econostockes.companies.design import is_holdout_company
from econostockes.companies.facts import TAGS, FactTable
from econostockes.companies.panel import (
    COMMON_REQUIRES,
    fit_statistics,
    load_company_panel,
    load_sic,
)
from experiments.companies import data_counts

YEARS = range(2007, 2026)


def pick(start, n, held):
    out, c = [], start
    while len(out) < n:
        if is_holdout_company(c) == held:
            out.append(c)
        c += 1
    return out


BACKGROUND = pick(100_000, 40, held=False)
HELD = pick(150_000, 10, held=True)
(OI_FB, NO_SIC, NOT_IN_SUB, FIN, UTIL, WASTE, SMALL, SIGMA, GAP, BROKEN, NOFX,
 CONT) = pick(200_000, 12, held=False)
SICS = {**{c: "3571" for c in BACKGROUND + HELD}, OI_FB: "3571", NO_SIC: "", FIN: "6021",
        UTIL: "4911", WASTE: "4955", SMALL: "3571", SIGMA: "2834", GAP: "3571",
        BROKEN: "3571", NOFX: "3571", CONT: "3571"}


def series(cik, scale=1.0, k_path=None):
    """Year -> logical name -> value; ratios drawn per year, cash identity exact."""
    rng = np.random.default_rng(cik)
    prev_k = 1e8 * (1 + cik % 5)
    out = {}
    for y in YEARS:
        k = k_path[y] if k_path else prev_k * (1 + rng.normal(0.05, 0.05))
        r, s, i, j = (rng.normal(m, sd) * scale for m, sd in
                      ((0.08, 0.05), (0.10, 0.04), (0.08, 0.04), (-0.01, 0.04)))
        v = {"assets": k, "op_income": r * prev_k, "cfo": s * prev_k, "cfi": -i * prev_k,
             "cff": j * prev_k, "fx": rng.normal(0, 0.002) * prev_k,
             "revenue": rng.uniform(1.5, 2.5) * k, "cash": rng.uniform(0.05, 0.2) * k,
             "ltd_noncurrent": rng.uniform(0.1, 0.3) * k, "debt_current": rng.uniform(0, 0.1) * k}
        v["dcash"] = v["cfo"] + v["cff"] + v["cfi"] + v["fx"]
        out[y] = v
        prev_k = k
    return out


def build_data():
    data = {c: series(c) for c in BACKGROUND}
    data.update({c: series(c, scale=3.0) for c in HELD})       # very unlike the fit companies
    for c in BACKGROUND:                                       # fit companies after 2022 differ too
        for y in range(2023, 2026):
            data[c][y]["op_income"] *= 1.5
            data[c][y]["cfi"] *= 1.5
    mid, k14 = data[BACKGROUND[3]][2015], data[BACKGROUND[3]][2014]["assets"]
    mid.update(op_income=0.08 * k14, cfo=0.10 * k14, cfi=-0.08 * k14, cff=-0.01 * k14)
    mid["dcash"] = mid["cfo"] + mid["cff"] + mid["cfi"] + mid["fx"]
    for c in (NO_SIC, NOT_IN_SUB, FIN, UTIL, WASTE, GAP, BROKEN, NOFX, CONT):
        data[c] = series(c)
    oi = data[OI_FB] = series(OI_FB)
    prev_k = None
    for y in YEARS:
        r = oi[y].pop("op_income") / prev_k if prev_k else 0.05
        oi[y]["revenues_for_oi"], oi[y]["costs_and_expenses"] = 3e8, 3e8 - r * (prev_k or 1e8)
        prev_k = oi[y]["assets"]
    data[SMALL] = series(SMALL, k_path={y: {2014: 9.9e6, 2016: 1e7}.get(y, 2e7) for y in YEARS})
    sg = data[SIGMA] = series(SIGMA)
    for y in YEARS:
        if y < 2013:
            sg[y]["op_income"] = np.nan
    for y, r in {2013: 0.0, 2014: 0.06, 2015: 0.08, 2016: 0.10}.items():
        sg[y]["op_income"] = r * sg[y - 1]["assets"]
    data[GAP][2015]["revenue"] = np.nan
    data[BROKEN][2016]["dcash"] += 0.05 * data[BROKEN][2015]["assets"]
    data[BROKEN][2017]["dcash"] = np.nan
    for y in YEARS:
        data[NOFX][y]["dcash"] -= data[NOFX][y]["fx"]
        data[NOFX][y]["fx"] = np.nan
    return data


def write_facts(path, data, tag_overrides=None):
    keys = sorted((c, y) for c, per in data.items() for y in per)
    vals = {n: np.full(len(keys), np.nan) for n in TAGS}
    used = {n: np.full(len(keys), -1, dtype=np.int8) for n in TAGS}
    for row, (c, y) in enumerate(keys):
        for n, x in data[c][y].items():
            vals[n][row] = x
            if np.isfinite(x):
                used[n][row] = (tag_overrides or {}).get((c, y, n), 0)
    fy = np.array([y for _, y in keys], dtype=np.int32)
    FactTable(cik=np.array([c for c, _ in keys], dtype=np.int64), fy=fy,
              period_start=np.array([f"{y}-01-01" for y in fy], dtype="datetime64[D]"),
              period_end=np.array([f"{y}-12-31" for y in fy], dtype="datetime64[D]"),
              values=vals, tag_used=used,
              collisions=np.zeros(len(keys), dtype=np.int16)).save(path)


def write_submissions(path, sics):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for c, sic in sics.items():
            zf.writestr(f"CIK{c:010d}.json", json.dumps({"cik": str(c), "name": f"Co {c}",
                                                         "sic": sic, "filings": {}}))
            zf.writestr(f"CIK{c:010d}-submissions-001.json", json.dumps({"accessionNumber": []}))


@pytest.fixture(scope="module")
def tiny_sec(tmp_path_factory):
    d = tmp_path_factory.mktemp("sec")
    write_facts(d / "facts.npz", build_data(), {(CONT, 2016, "cfi"): 1})
    write_submissions(d / "submissions.zip", {c: s for c, s in SICS.items() if c != NOT_IN_SUB})
    return d / "facts.npz", d / "submissions.zip"


@pytest.fixture(scope="module")
def locked(tiny_sec):
    return load_company_panel(*tiny_sec)


@pytest.fixture(scope="module")
def unlocked(tiny_sec):
    return load_company_panel(*tiny_sec, allow_holdout=True)


@pytest.fixture(scope="module")
def raw():
    return build_data()


def row(panel, cik, fy):
    idx = np.flatnonzero((panel.cik == cik) & (panel.fy == fy))
    assert idx.size == 1, (cik, fy)
    return int(idx[0])


def clipped(panel, name, x):
    lo, hi = panel.cut_points[name]
    assert lo < x < hi, "pick a value inside the cut points so the test means something"
    return x


# ---- the brief's tests ---------------------------------------------------------------------

def test_design_constants():
    assert design.DESIGN_VERSION == "stage19-1"
    assert design.SALT == "econostockes-stage19-2026-12-18"
    assert (design.HOLDOUT_SHARE, design.FIRST_TARGET_YEAR) == (20, 2012)
    assert design.FIT_YEARS == range(2012, 2023) and design.HOLDOUT_YEARS == range(2023, 2026)
    assert design.MIN_ASSETS == 10_000_000
    assert design.EXCLUDED_SIC == ((6000, 6999), (4900, 4949))
    assert design.WINSOR == (0.01, 0.99)
    assert design.SEEDS == {"cv": 19001, "perm": 19002, "gen": 19003}
    assert (design.N_FOLDS, design.N_PERM, design.EFFECT_PER_SD) == (10, 1000, 0.01)


def test_holdout_split_is_stable_and_about_20pct():
    flags = [is_holdout_company(c) for c in range(1, 20001)]
    assert 0.18 < sum(flags) / len(flags) < 0.22
    assert is_holdout_company(320193) == is_holdout_company(320193)
    import hashlib
    h = int(hashlib.sha256(b"econostockes-stage19-2026-12-18:320193").hexdigest(), 16)
    assert is_holdout_company(320193) == (h % 100 < 20)


def test_loader_refuses_holdout_without_flag(tiny_sec, locked, unlocked):
    assert locked.fy.max() <= 2022 and not np.isin(locked.cik, HELD).any()
    assert np.all(locked.is_fit) and set(locked.holdout_set.tolist()) == {""}
    assert unlocked.fy.max() == 2025 and np.isin(unlocked.cik, HELD).any()
    with pytest.raises(RuntimeError, match="holdout"):
        load_company_panel(*tiny_sec, years=[2022, 2023])
    with pytest.raises(RuntimeError, match="holdout"):
        load_company_panel(*tiny_sec, ciks=[HELD[0]])
    p = load_company_panel(*tiny_sec, years=[2015], ciks=[BACKGROUND[0], BACKGROUND[1]])
    assert len(p) == 2 and set(p.fy.tolist()) == {2015}
    assert p.cut_points == locked.cut_points
    q = load_company_panel(*tiny_sec, allow_holdout=True, years=[2024], ciks=[HELD[0]])
    assert len(q) == 1 and q.holdout_set[0] == "C"


def test_holdout_rows_are_dropped_before_any_statistic(tiny_sec, monkeypatch):
    from econostockes.companies import panel as panel_mod
    seen = []
    real_cut = panel_mod._cut

    def spy(x, rows, name):
        seen.append(len(x))
        return real_cut(x, rows, name)

    monkeypatch.setattr(panel_mod, "_cut", spy)
    load_company_panel(*tiny_sec)
    facts = FactTable.load(tiny_sec[0])
    n_fit = int(np.sum(~np.isin(facts.cik, HELD) & (facts.fy <= 2022)))
    assert seen and set(seen) == {n_fit}


def test_fit_statistics_ignore_holdout_rows(tiny_sec, locked, unlocked):
    a = fit_statistics(load_company_panel(*tiny_sec))
    b = fit_statistics(load_company_panel(*tiny_sec, allow_holdout=True))
    assert a == b
    assert set(a["median_R"]) == set(range(2011, 2023))
    # the medians of 2023+ (used by P_prev of the holdout years) come from fit companies only
    fit23 = unlocked.R[(unlocked.fy == 2023) & (unlocked.holdout_set == "B")]
    all23 = unlocked.R[unlocked.fy == 2023]
    assert unlocked.median_R[2023] == pytest.approx(np.median(fit23))
    assert np.median(all23) != pytest.approx(np.median(fit23))


def test_ratios_use_lagged_assets(locked, raw):
    c, t = BACKGROUND[3], 2015
    r, k_prev = row(locked, c, t), raw[c][t - 1]["assets"]
    assert locked.K_prev[r] == k_prev
    assert locked.I[r] == pytest.approx(clipped(locked, "I", -raw[c][t]["cfi"] / k_prev))
    assert locked.R[r] == pytest.approx(clipped(locked, "R", raw[c][t]["op_income"] / k_prev))
    assert locked.S[r] == pytest.approx(clipped(locked, "S", raw[c][t]["cfo"] / k_prev))
    assert locked.J[r] == pytest.approx(clipped(locked, "J", raw[c][t]["cff"] / k_prev))
    assert locked.dK[r] == pytest.approx(raw[c][t]["assets"] / k_prev - 1)
    q = row(locked, c, t - 1)
    assert (locked.I_prev[r], locked.S_prev[r], locked.R_prev[r]) == (
        locked.I[q], locked.S[q], locked.R[q])
    assert locked.P_prev[r] == pytest.approx(locked.R[q] - locked.median_R[t - 1])
    assert locked.log_K_prev[r] == pytest.approx(math.log(k_prev))
    v = raw[c][t - 1]
    assert locked.leverage_prev[r] == pytest.approx(
        (v["ltd_noncurrent"] + v["debt_current"]) / k_prev)
    assert locked.cash_prev[r] == pytest.approx(v["cash"] / k_prev)
    assert locked.sales_growth_prev[r] == pytest.approx(
        v["revenue"] / raw[c][t - 2]["revenue"] - 1)


def test_values_are_winsorised_at_frozen_fit_cut_points(locked, unlocked):
    for name in ("I", "S", "J", "R", "dK"):
        lo, hi = locked.cut_points[name]
        x = getattr(unlocked, name)
        assert np.nanmin(x) >= lo and np.nanmax(x) <= hi
    # the held-out companies (scale 3) would sit beyond the fit cut points
    assert np.sum(unlocked.R[unlocked.holdout_set == "A"] == locked.cut_points["R"][1]) > 5


def test_identity_residual(locked, raw):
    for c in (BACKGROUND[0], NOFX):
        r = row(locked, c, 2016)
        assert locked.identity_residual[r] == pytest.approx(0.0, abs=1e-12)
        assert locked.identity_ok[r]
    r = row(locked, BROKEN, 2016)
    assert locked.identity_residual[r] == pytest.approx(-0.05)
    assert not locked.identity_ok[r]
    r = row(locked, BROKEN, 2017)
    assert math.isnan(locked.identity_residual[r]) and not locked.identity_ok[r]
    assert row(locked, BROKEN, 2016) >= 0                    # never used to drop rows


def test_operating_income_fallback(locked, raw):
    for t in (2014, 2019):
        r = row(locked, OI_FB, t)
        v, k_prev = raw[OI_FB][t], raw[OI_FB][t - 1]["assets"]
        expected = (v["revenues_for_oi"] - v["costs_and_expenses"]) / k_prev
        assert locked.R[r] == pytest.approx(clipped(locked, "R", expected))


def test_missing_sic_is_excluded_and_counted(tiny_sec, locked):
    assert load_sic(tiny_sec[1])[NO_SIC] is None
    assert NOT_IN_SUB not in load_sic(tiny_sec[1])
    assert not np.isin(locked.cik, [NO_SIC, NOT_IN_SUB]).any()
    ex = {k: sum(v.values()) for k, v in locked.exclusions.items()}
    assert ex["missing_sic"] == 11 and ex["no_submissions"] == 11     # fiscal years 2012-2022
    assert locked.exclusions["missing_sic"][2012] == 1


def test_exclusions_and_min_assets(locked, unlocked):
    assert not np.isin(locked.cik, [FIN, UTIL]).any()
    assert np.sum(locked.cik == WASTE) == 11
    ex = {k: sum(v.values()) for k, v in locked.exclusions.items()}
    assert ex["financial_sic"] == 11 and ex["utility_sic"] == 11
    small = locked.fy[locked.cik == SMALL].tolist()
    assert 2015 not in small and 2016 in small and 2017 in small        # K_2016 = 1e7 is in
    assert locked.exclusions["small_lagged_assets"] == {2015: 1}
    assert set(locked.sic[locked.cik == WASTE].tolist()) == {4955}


def test_sigma_uses_two_or_three_years(locked):
    sd = lambda *r: np.clip(np.std(r, ddof=1), *locked.cut_points["sigma"])
    assert math.isnan(locked.sigma_prev[row(locked, SIGMA, 2014)])     # only R_2013
    assert locked.sigma_prev[row(locked, SIGMA, 2015)] == pytest.approx(sd(0.0, 0.06))
    assert locked.sigma_prev[row(locked, SIGMA, 2016)] == pytest.approx(sd(0.0, 0.06, 0.08))
    assert locked.sigma_prev[row(locked, SIGMA, 2017)] == pytest.approx(sd(0.06, 0.08, 0.10))
    assert locked.sigma_prev[row(locked, SIGMA, 2017)] != pytest.approx(
        np.std([0.0, 0.06, 0.08, 0.10], ddof=1))


def test_common_mask_requires_every_predictor(locked):
    predictors = {"I_prev", "S_prev", "P_prev", "sigma_prev", "log_K_prev", "leverage_prev",
                  "cash_prev", "sales_growth_prev"}
    assert predictors <= set(COMMON_REQUIRES) and "I" in COMMON_REQUIRES
    expected = np.logical_and.reduce([np.isfinite(getattr(locked, n)) for n in COMMON_REQUIRES])
    np.testing.assert_array_equal(locked.common, expected)
    assert not locked.common[row(locked, GAP, 2016)] and not locked.common[row(locked, GAP, 2017)]
    assert locked.common[row(locked, GAP, 2018)] and locked.common[row(locked, GAP, 2015)]
    assert not locked.common[row(locked, SIGMA, 2014)]
    assert locked.common[row(locked, BACKGROUND[0], 2012)]


def test_holdout_sets(unlocked):
    hs = unlocked.holdout_set
    held = np.isin(unlocked.cik, HELD)
    late = unlocked.fy >= 2023
    np.testing.assert_array_equal(hs == "A", held & ~late)
    np.testing.assert_array_equal(hs == "B", ~held & late)
    np.testing.assert_array_equal(hs == "C", held & late)
    np.testing.assert_array_equal(unlocked.is_fit, hs == "")
    assert {"", "A", "B", "C"} == set(hs.tolist())


def test_continuing_fallback_flags_the_year_and_the_next(locked):
    flags = {t: bool(locked.continuing_fallback[row(locked, CONT, t)]) for t in range(2014, 2019)}
    assert flags == {2014: False, 2015: False, 2016: True, 2017: True, 2018: False}


# ---- data_counts.json ------------------------------------------------------------------------

FLOWS = {"I", "J", "S", "dK"}
PULL = {"P", "R"}


def _paths(obj, path=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _paths(v, path + (str(k),))
    elif isinstance(obj, list):
        for v in obj:
            yield from _paths(v, path)
    else:
        yield path + ((obj,) if isinstance(obj, str) else ())


def _tokens(path):
    return {t for part in path for t in re.split(r"[^A-Za-z0-9]+|_", part) if t}


@pytest.fixture(scope="module")
def counts_json(tiny_sec, tmp_path_factory):
    manifest = tmp_path_factory.mktemp("m") / "manifest.json"
    manifest.write_text(json.dumps({"companyfacts": {"sha256": "sha256:x", "bytes": 1}}))
    return data_counts.build(*tiny_sec, manifest)


def test_data_counts_never_pair_P_with_a_flow(counts_json):
    for path in _paths(counts_json):
        toks = _tokens(path)
        assert not (toks & PULL and toks & FLOWS), path
    assert "P_prev" in counts_json["variables"]["all_rows"]
    assert "I" in counts_json["variables"]["all_rows"]


def test_data_counts_content(counts_json, locked):
    assert counts_json["design_version"] == "stage19-1" and counts_json["git_sha"]
    assert counts_json["sample"]["rows"] == len(locked)
    assert max(int(y) for y in counts_json["sample"]["rows_by_year"]) == 2022
    assert counts_json["exclusions"]["by_reason"]["missing_sic"] == 11
    assert counts_json["identity"]["failed"] >= 1 and counts_json["identity"]["unchecked"] >= 1
    assert counts_json["tags"]["cfi"]["tag_used"][
        "NetCashProvidedByUsedInInvestingActivitiesContinuingOperations"] == 1
    ac = counts_json["variables"]["all_rows"]["I"]["lag1_autocorr"]
    assert ac["pairs"] > 100 and -1 <= ac["value"] <= 1
    assert counts_json["frozen"]["cut_points"]["R"] == list(locked.cut_points["R"])
    text = json.dumps(counts_json, allow_nan=False)
    assert "NaN" not in text


def test_data_counts_refuses_unlocked_panel(unlocked):
    with pytest.raises(RuntimeError, match="holdout"):
        data_counts.counts(unlocked)

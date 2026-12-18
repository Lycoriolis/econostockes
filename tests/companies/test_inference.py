import dataclasses

import numpy as np
import pytest
from scipy import stats

from econostockes.companies.inference import (
    block_permutation,
    clustered_dm,
    coef_test,
    company_folds,
    cv_keep,
    permute_histories,
    twoway_clustered,
)
from econostockes.companies.models import fit_model


def all_rows(panel):
    return np.arange(len(panel))


def _cluster_meat(scores, groups):
    _, inv = np.unique(groups, return_inverse=True, axis=0)
    sums = np.zeros((inv.max() + 1, scores.shape[1]))
    np.add.at(sums, inv, scores)
    return sums.T @ sums, inv.max() + 1


def test_twoway_df_is_years_minus_one(make_panel):
    panel = make_panel(120, years=range(2014, 2021), seed=20)
    fitted = fit_model("darcy", panel, all_rows(panel))
    cov, df = twoway_clustered(fitted.X, fitted.residuals, panel.cik, panel.fy)
    assert df == 7 - 1
    assert cov.shape == (fitted.X.shape[1],) * 2
    assert coef_test(fitted, "c")["df"] == 6


def _cgm_by_hand(X, e, firm, year):
    """V_firm + V_year - V_firm-year, each with G/(G-1) (N-1)/(N-K), no eigenvalue fix."""
    n, k = X.shape
    bread = np.linalg.inv(X.T @ X)
    scores = X * e[:, None]
    parts = []
    for groups in (firm, year, np.column_stack([firm, year])):
        meat, g = _cluster_meat(scores, groups)
        parts.append(g / (g - 1) * (n - 1) / (n - k) * bread @ meat @ bread)
    return parts[0] + parts[1] - parts[2]


@pytest.mark.parametrize("seed", [21, 34, 35])
def test_twoway_is_cameron_gelbach_miller(make_panel, monkeypatch, seed):
    from econostockes.companies import inference
    panel = make_panel(60, gap_share=0.3, seed=seed)
    fitted = fit_model("cf_plus_darcy", panel, all_rows(panel))
    X, e = fitted.X, fitted.residuals
    expected = _cgm_by_hand(X, e, panel.cik, panel.fy)
    # the raw sandwich, compared entry by entry (no PSD branch can skip it)
    monkeypatch.setattr(inference, "PSD_TOL", np.inf)
    raw = twoway_clustered(X, e, panel.cik, panel.fy)
    monkeypatch.undo()
    assert not raw.psd_fixed
    assert np.allclose(raw[0], expected, rtol=1e-9, atol=1e-15 * abs(expected).max())
    # with the default tolerance: the eigenvalue fix of the same matrix, by hand
    res = twoway_clustered(X, e, panel.cik, panel.fy)
    cov, df = res
    lam, vecs = np.linalg.eigh(expected)
    assert res.psd_fixed == bool(lam.min() < -1e-10 * abs(lam).max())
    clipped = (vecs * np.clip(lam, 0, None)) @ vecs.T if res.psd_fixed else expected
    assert np.allclose(cov, clipped, rtol=1e-8, atol=1e-12 * abs(expected).max())
    assert np.all(np.linalg.eigvalsh(cov) >= -1e-12 * abs(lam).max())
    assert df == 10 and res.n_firm_clusters == 60 and res.n_year_clusters == 11


@pytest.mark.parametrize("model", ["darcy", "cf_plus_darcy"])
@pytest.mark.parametrize("seed", [21, 40, 41, 42, 43])
def test_coef_test_se_matches_hand_cgm(make_panel, model, seed):
    panel = make_panel(150, gap_share=0.3, c=0.03, seed=seed)
    fitted = fit_model(model, panel, all_rows(panel))
    expected = _cgm_by_hand(fitted.X, fitted.residuals, panel.cik, panel.fy)
    ny = sum(c.startswith("year_") for c in fitted.columns)
    block = expected[ny:, ny:]                     # the slopes' block of the full sandwich
    lam, vecs = np.linalg.eigh(block)
    fixed = bool(lam.min() < -1e-10 * abs(lam).max())
    if fixed:                                      # the eigenvalue fix, by hand
        block = (vecs * np.clip(lam, 0, None)) @ vecs.T
    j = list(fitted.columns).index("P_prev") - ny
    se = np.sqrt(block[j, j])
    test = coef_test(fitted, "c", one_sided="greater")
    assert test["psd_fixed"] is fixed
    assert test["se"] == pytest.approx(se, rel=1e-9)
    assert test["t"] == pytest.approx(fitted.params["c"] / se, rel=1e-9)
    assert test["p_value"] == pytest.approx(stats.t.sf(fitted.params["c"] / se, 10), rel=1e-9)
    assert test["df"] == 10


def test_coef_test_uses_slope_block_with_year_effects_absorbed(make_panel, monkeypatch):
    from econostockes.companies import inference
    panel = make_panel(300, gap_share=0.3, seed=33)
    fitted = fit_model("darcy", panel, all_rows(panel))
    monkeypatch.setattr(inference, "PSD_TOL", np.inf)     # the raw sandwich, no eigen fix
    full, _ = twoway_clustered(fitted.X, fitted.residuals, panel.cik, panel.fy)
    monkeypatch.undo()
    test = coef_test(fitted, "c")
    assert test["se"] == pytest.approx(np.sqrt(full[-1, -1]), rel=1e-9)
    assert test["psd_fixed"] is False
    with pytest.raises(ValueError, match="slope"):
        coef_test(fitted, "year_2012")


def test_twoway_eigenvalue_fix_is_recorded():
    # firm sums and year sums of the scores are zero: V = -V_cell, negative definite
    X = np.ones((8, 1))
    e = np.array([1.0, -1.0, 1.0, -1.0, -1.0, 1.0, -1.0, 1.0])
    firm = np.array([1, 2, 3, 4, 1, 2, 3, 4])
    year = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    res = twoway_clustered(X, e, firm, year)
    cov, df = res
    assert res.psd_fixed
    assert np.all(np.linalg.eigvalsh(cov) >= 0)
    assert df == 1


def test_coef_test_sides(make_panel):
    panel = make_panel(150, c=0.02, seed=22)
    fitted = fit_model("darcy", panel, all_rows(panel))
    up = coef_test(fitted, "c", one_sided="greater")
    down = coef_test(fitted, "c", one_sided="less")
    two = coef_test(fitted, "c", one_sided=None)
    assert up["p_value"] + down["p_value"] == pytest.approx(1.0)
    assert two["p_value"] == pytest.approx(2 * min(up["p_value"], down["p_value"]))
    q = stats.t.ppf(0.975, up["df"])
    assert up["ci95"] == pytest.approx([up["estimate"] - q * up["se"],
                                        up["estimate"] + q * up["se"]])
    assert up["n_year_clusters"] == 11 and up["n_firm_clusters"] == 150
    with pytest.raises(ValueError):
        coef_test(fit_model("drag", panel, all_rows(panel)), "c")


def test_company_folds_are_by_company_and_seeded(make_panel):
    panel = make_panel(95, gap_share=0.3, seed=23)
    a = company_folds(panel.cik, 10, 19001)
    b = company_folds(panel.cik, 10, 19001)
    assert np.array_equal(a, b)
    for c in np.unique(panel.cik):
        assert len(set(a[panel.cik == c].tolist())) == 1
    assert set(a.tolist()) == set(range(10))
    assert not np.array_equal(a, company_folds(panel.cik, 10, 1))


def test_cv_keep_rejects_noise_term(make_panel):
    panel = make_panel(300, p_noise=True, seed=24)
    out = cv_keep(panel, all_rows(panel), "base", "darcy", seed=19001)
    assert out["keep"] is False
    assert out["seed"] == 19001 and out["folds"] == 10
    assert len(out["fold_gain"]) == 10
    gain = np.asarray(out["fold_mse_current"]) - np.asarray(out["fold_mse_candidate"])
    assert np.allclose(out["fold_gain"], gain)
    assert out["mean_gain"] == pytest.approx(gain.mean())
    assert out["se_gain"] == pytest.approx(gain.std(ddof=1) / np.sqrt(10))


def test_cv_keep_keeps_a_real_term(make_panel):
    panel = make_panel(300, c=0.3, seed=25)
    out = cv_keep(panel, all_rows(panel), "base", "darcy")
    assert out["keep"] is True and out["mean_gain"] > out["se_gain"] > 0


def test_cv_keep_builds_viscosity_on_current(make_panel):
    panel = make_panel(120, c=0.3, seed=26)
    out = cv_keep(panel, all_rows(panel), "drag", "viscosity")
    assert out["candidate_base_terms"] == "drag"
    assert isinstance(out["keep"], bool) and out["all_converged"] in (True, False)


def _histories(panel, rows, p):
    out = {}
    for c in np.unique(panel.cik[rows]).tolist():
        m = panel.cik[rows] == c
        order = np.argsort(panel.fy[rows][m])
        out[c] = (tuple(panel.fy[rows][m][order].tolist()), tuple(p[m][order].tolist()))
    return out


def test_block_permutation_keeps_company_histories(make_panel):
    panel = make_panel(80, gap_share=0.5, seed=27)
    rows = all_rows(panel)
    before = _histories(panel, rows, panel.P_prev[rows])
    p, info = permute_histories(panel, rows, np.random.default_rng(1))
    after = _histories(panel, rows, p)
    moved = 0
    for c, (yrs, hist) in after.items():
        same_cover = {h for (y2, h) in before.values() if y2 == yrs}
        assert hist in same_cover                       # a whole history, same years
        moved += hist != before[c][1]
    # within each coverage stratum the histories are a permutation of the originals
    for yrs in {y for y, _ in before.values()}:
        old = sorted(h for y, h in before.values() if y == yrs)
        new = sorted(h for y, h in after.values() if y == yrs)
        assert old == new
    singles = [c for c, (yrs, _) in before.items()
               if sum(y == yrs for y, _ in before.values()) == 1]
    for c in singles:
        assert after[c][1] == before[c][1]
    assert info["n_companies"] == len(before)
    assert info["n_permuted"] == len(before) - len(singles)
    assert info["n_alone"] == len(singles) and len(singles) > 0
    assert moved > 0


def test_block_permutation_p_values(make_panel):
    strong = make_panel(150, c=0.3, seed=28)
    out = block_permutation(strong, all_rows(strong), draws=199, seed=19002)
    assert out["p_greater"] == pytest.approx(1 / 200)
    assert out["p_less"] == pytest.approx(1.0)
    assert out["c"] == pytest.approx(fit_model("darcy", strong, all_rows(strong)).params["c"])
    again = block_permutation(strong, all_rows(strong), draws=199, seed=19002)
    assert again == out
    noise = make_panel(150, p_noise=True, seed=29)
    out = block_permutation(noise, all_rows(noise), draws=199)
    assert out["seed"] == 19002 and out["draws"] == 199
    assert 0.05 < out["p_greater"] < 0.95
    assert out["n_permuted"] == 150


def test_block_permutation_matches_refit(make_panel):
    panel = make_panel(40, gap_share=0.4, seed=30)
    rows = all_rows(panel)
    out = block_permutation(panel, rows, draws=3, seed=5, keep_draws=True)
    rng = np.random.default_rng(5)
    for c_draw in out["c_draws"]:
        p, _ = permute_histories(panel, rows, rng)
        refit = fit_model("darcy", dataclasses.replace(panel, P_prev=p), rows)
        assert c_draw == pytest.approx(refit.params["c"], rel=1e-9, abs=1e-12)


def test_clustered_dm_sign():
    rng = np.random.default_rng(31)
    firm = np.repeat(np.arange(200), 5)
    common = rng.gamma(2.0, 1.0, 1000) + rng.normal(0, 0.5, 200)[firm] ** 2
    better = common * 0.9
    out = clustered_dm(better, common, firm)
    assert out["mean_difference"] < 0 and out["p_value"] < 0.05
    assert out["df"] == 199 and out["n"] == 1000 and out["n_firms"] == 200
    assert clustered_dm(common, better, firm)["p_value"] > 0.95


def test_clustered_dm_se_is_company_clustered():
    rng = np.random.default_rng(32)
    firm = np.repeat(np.arange(30), 4)
    a, b = rng.normal(1, 1, 120), rng.normal(1, 1, 120)
    d = a - b
    sums = np.bincount(firm, weights=d - d.mean())
    se = np.sqrt(30 / 29 * np.sum(sums ** 2)) / 120
    out = clustered_dm(a, b, firm)
    assert out["se"] == pytest.approx(se)
    assert out["statistic"] == pytest.approx(d.mean() / se)
    assert out["p_value"] == pytest.approx(stats.t.cdf(d.mean() / se, 29))

"""The Rust synthetic company panels (Stage 19 plan Task 5, spec 5.1-5.3 and 6.1)."""
from __future__ import annotations

import hashlib

import fluidnet
import numpy as np
import pytest
from scipy import stats

from econostockes.companies.inference import coef_test
from econostockes.companies.models import fit_model
from econostockes.companies.panel import CompanyPanel, _sigma

FIRST_YEAR = 2009
QUIET = dict(rho=0.0, gamma=0.0, c=0.0, beta=0.0, c0=0.0, theta=0.0, p_ar=0.0, s_ar=0.0,
             e_ar=0.0, t_df=np.inf, e_scale=0.05, p_scale=0.08, s_scale=0.06, year_sd=0.0,
             payout=0.0)
WORLD = QUIET | dict(rho=0.4, gamma=0.3, p_ar=0.7, s_ar=0.6, t_df=5.0, year_sd=0.02)


def sample_mask(n_companies, n_years, *, seed=0, gap_share=0.3):
    """Companies enter and leave at random years, some with a one-year hole."""
    rng = np.random.default_rng(seed)
    start = rng.integers(0, n_years // 2, n_companies)
    stop = n_years - rng.integers(0, n_years // 3, n_companies)
    years = np.arange(n_years)
    mask = (years >= start[:, None]) & (years < stop[:, None])
    hole = rng.random(n_companies) < gap_share
    mask[hole, rng.integers(0, n_years, hole.sum())] = False
    return mask


def to_panel(out, mask, *, first_target=3):
    """CompanyPanel rows: company-years observed with every lag the models use (spec 4.6)."""
    n_companies, n_years = mask.shape
    lag = {k: np.full_like(out[k], np.nan) for k in ("I", "S", "P", "sigma")}
    for k in lag:
        lag[k][:, 1:] = out[k][:, :-1]
    years = np.arange(n_years)
    keep = mask & (years >= first_target)
    for k in lag:
        keep &= np.isfinite(lag[k])
    ci, ti = np.nonzero(keep)
    n = len(ci)
    z, f = np.zeros(n), np.zeros(n, dtype=bool)
    cols = {
        "cik": (1000 + ci).astype(np.int64), "fy": (FIRST_YEAR + ti).astype(np.int64),
        "sic": np.full(n, 3571, dtype=np.int32), "K_prev": np.full(n, 1e8),
        "I": out["I"][ci, ti], "S": out["S"][ci, ti], "J": z, "R": out["R"][ci, ti],
        "R_prev": out["R"][ci, ti - 1], "P_prev": lag["P"][ci, ti], "I_prev": lag["I"][ci, ti],
        "S_prev": lag["S"][ci, ti], "sigma_prev": lag["sigma"][ci, ti], "log_K_prev": z,
        "leverage_prev": z, "cash_prev": z, "sales_growth_prev": z, "dK": z,
        "identity_residual": z, "identity_ok": ~f, "continuing_fallback": f, "is_fit": ~f,
        "holdout_set": np.full(n, "", dtype="<U1"), "common": ~f,
        "collisions": np.zeros(n, dtype=np.int64),
    }
    return CompanyPanel(**cols, tag_used={}, cut_points={}, median_R={}, exclusions={},
                        allow_holdout=True)


def lag1_autocorrelation(x):
    """Pooled within-company lag-1 correlation over adjacent observed years."""
    a, b = x[:, 1:].ravel(), x[:, :-1].ravel()
    ok = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def test_deterministic_by_seed():
    mask = sample_mask(50, 14)
    a = fluidnet.company_panel(mask, WORLD, 19003)
    b = fluidnet.company_panel(mask, WORLD, 19003)
    c = fluidnet.company_panel(mask, WORLD, 19004)
    assert set(a) == {"I", "S", "P", "R", "sigma"}
    for k in a:
        assert a[k].shape == mask.shape and a[k].dtype == np.float64
        np.testing.assert_array_equal(a[k], b[k])
    assert not np.allclose(a["I"][mask], c["I"][mask])
    # a company's path is fixed by (seed, company) alone, not by how many companies there are
    head = fluidnet.company_panel(mask[:7], WORLD, 19003)
    for k in a:
        np.testing.assert_array_equal(head[k], a[k][:7])


def test_mask_is_respected():
    mask = sample_mask(80, 14, gap_share=0.5)
    out = fluidnet.company_panel(mask, WORLD | dict(c=0.05), 3)
    for k in ("I", "S", "P", "R"):
        assert np.all(np.isfinite(out[k][mask])) and np.all(np.isnan(out[k][~mask])), k
    np.testing.assert_allclose(out["R"][mask] - out["P"][mask], 0.08)
    # sigma_t: sample sd (ddof 1) of R over t and the consecutive observed years before it
    # (at most t-2) when that gives at least two values; a masked year ends the walk
    for i, t in [(i, t) for i in range(80) for t in range(14)]:
        window = []
        for s in range(t, max(t - 3, -1), -1):
            if not mask[i, s]:
                break
            window.append(out["R"][i, s])
        if mask[i, t] and len(window) >= 2:
            assert out["sigma"][i, t] == pytest.approx(np.std(window, ddof=1), rel=1e-12)
        else:
            assert np.isnan(out["sigma"][i, t])
    # without viscosity the mask hides years; it does not change a company's path
    full = fluidnet.company_panel(np.ones_like(mask), WORLD | dict(c=0.05), 3)
    for k in ("I", "S", "P", "R"):
        np.testing.assert_array_equal(out[k][mask], full[k][mask])


def test_input_checks():
    mask = np.ones((3, 5), dtype=bool)
    with pytest.raises(ValueError, match="unknown"):
        fluidnet.company_panel(mask, WORLD | dict(kappa=1.0), 0)
    with pytest.raises(ValueError, match="e_scale"):
        fluidnet.company_panel(mask, {k: v for k, v in WORLD.items() if k != "e_scale"}, 0)
    for bad in (dict(t_df=2.5), dict(beta=-0.1), dict(payout=-0.1), dict(p_ar=1.0),
                dict(e_scale=-1.0), dict(rho=1.0), dict(c=0.05, c0=0.05), dict(gamma=np.nan)):
        with pytest.raises(ValueError):
            fluidnet.company_panel(mask, WORLD | bad, 0)
    with pytest.raises(ValueError, match="2 axes"):
        fluidnet.company_panel(np.ones(5, dtype=bool), WORLD, 0)
    with pytest.raises((TypeError, ValueError)):
        fluidnet.company_panel(np.ones((3, 5)), WORLD, 0)
    # the world terms default to off
    short = {k: v for k, v in WORLD.items() if k not in ("c", "beta", "c0", "theta", "payout")}
    np.testing.assert_array_equal(fluidnet.company_panel(mask, short, 1)["I"],
                                  fluidnet.company_panel(mask, WORLD, 1)["I"])


def test_darcy_world_recovered_by_models_fit():
    mask = sample_mask(1500, 14, seed=1)
    out = fluidnet.company_panel(mask, WORLD | dict(c=0.05), 19003)
    panel = to_panel(out, mask)
    fitted = fit_model("darcy", panel, np.ones(len(panel), dtype=bool))
    test = coef_test(fitted, "c")
    assert abs(test["estimate"] - 0.05) < 3 * test["se"], test
    assert test["p_value"] < 0.01
    for name, true in (("rho", 0.4), ("gamma", 0.3)):
        assert fitted.params[name] == pytest.approx(true, abs=0.03), name


def test_base_world_gives_no_c():
    mask = sample_mask(1500, 14, seed=2)
    panel = to_panel(fluidnet.company_panel(mask, WORLD, 19003), mask)
    test = coef_test(fit_model("darcy", panel, np.ones(len(panel), dtype=bool)), "c")
    assert abs(test["estimate"]) < 3 * test["se"], test


def test_payout_world_gives_negative_c():
    mask = sample_mask(1500, 14, seed=3)
    out = fluidnet.company_panel(mask, WORLD | dict(payout=0.1), 19003)
    panel = to_panel(out, mask)
    test = coef_test(fit_model("darcy", panel, np.ones(len(panel), dtype=bool)), "c",
                     one_sided="less")
    assert test["estimate"] < 0 and test["p_value"] < 0.01, test
    assert abs(test["estimate"] + 0.1) < 3 * test["se"], test


def test_drag_and_viscosity_worlds_recovered():
    mask = sample_mask(2000, 14, seed=4)
    drag = fluidnet.company_panel(mask, WORLD | dict(c=1.0, beta=8.0, p_scale=0.15), 19003)
    panel = to_panel(drag, mask)
    fitted = fit_model("drag", panel, np.ones(len(panel), dtype=bool))
    assert fitted.nonlinear["c"] == pytest.approx(1.0, rel=0.25)
    assert fitted.nonlinear["beta"] == pytest.approx(8.0, rel=0.5)
    visc = fluidnet.company_panel(mask, WORLD | dict(c0=0.3, theta=20.0), 19003)
    panel = to_panel(visc, mask)
    fitted = fit_model("viscosity", panel, np.ones(len(panel), dtype=bool))
    assert fitted.nonlinear["c0"] == pytest.approx(0.3, rel=0.25)
    assert fitted.nonlinear["theta"] == pytest.approx(20.0, rel=0.5)


def test_heavy_tails():
    mask = np.ones((5000, 20), dtype=bool)
    heavy = fluidnet.company_panel(mask, QUIET | dict(t_df=3.0), 5)["I"].ravel()
    light = fluidnet.company_panel(mask, QUIET, 5)["I"].ravel()
    assert heavy.size == 100_000
    assert stats.kurtosis(heavy, fisher=False) > 6
    assert stats.kurtosis(light, fisher=False) == pytest.approx(3.0, abs=0.1)
    # shocks are scaled to unit variance, so e_scale is the sd whatever the tails
    t10 = fluidnet.company_panel(mask, QUIET | dict(t_df=10.0), 5)["I"].ravel()
    assert np.std(t10) == pytest.approx(0.05, rel=0.03)
    assert stats.kurtosis(t10, fisher=False) == pytest.approx(4.0, abs=0.4)


def test_autocorrelations_match_params():
    mask = sample_mask(3000, 20, seed=6)
    out = fluidnet.company_panel(mask, QUIET | dict(e_ar=0.4, p_ar=0.7, s_ar=0.5, t_df=5.0), 7)
    assert lag1_autocorrelation(out["I"]) == pytest.approx(0.4, abs=0.05)
    assert lag1_autocorrelation(out["P"]) == pytest.approx(0.7, abs=0.05)
    assert lag1_autocorrelation(out["S"]) == pytest.approx(0.5, abs=0.05)
    # the scales are stationary standard deviations
    assert np.nanstd(out["I"]) == pytest.approx(0.05, rel=0.05)
    assert np.nanstd(out["P"]) == pytest.approx(0.08, rel=0.05)
    assert np.nanstd(out["S"]) == pytest.approx(0.06, rel=0.05)


def test_year_level_is_shared_by_companies():
    mask = np.ones((4000, 10), dtype=bool)
    out = fluidnet.company_panel(mask, QUIET | dict(year_sd=0.05, e_scale=0.01), 8)
    means = out["I"].mean(axis=0)
    assert np.std(means, ddof=1) == pytest.approx(0.05, rel=0.6)
    within = out["I"] - means
    assert np.std(within) == pytest.approx(0.01, rel=0.05)


def innovations(x, ar):
    """x_t - ar x_{t-1} over adjacent observed years (the scaled innovation of an AR(1))."""
    return (x[:, 1:] - ar * x[:, :-1]).ravel()


def test_sp_corr_correlates_same_year_innovations_of_s_and_p():
    mask = sample_mask(3000, 20, seed=10)
    params = QUIET | dict(p_ar=0.7, s_ar=0.5, t_df=5.0, sp_corr=0.8)
    out = fluidnet.company_panel(mask, params, 11)
    u_p, u_s = innovations(out["P"], 0.7), innovations(out["S"], 0.5)
    ok = np.isfinite(u_p) & np.isfinite(u_s)
    assert np.corrcoef(u_p[ok], u_s[ok])[0, 1] == pytest.approx(0.8, abs=0.05)
    # the marginal scales are kept
    assert np.nanstd(out["S"]) == pytest.approx(0.06, rel=0.05)
    assert np.nanstd(out["P"]) == pytest.approx(0.08, rel=0.05)
    # and the stationary levels carry sp_corr sqrt((1 - p^2)(1 - s^2)) / (1 - p s)
    level = 0.8 * np.sqrt((1 - 0.7**2) * (1 - 0.5**2)) / (1 - 0.7 * 0.5)
    both = mask.ravel()
    assert np.corrcoef(out["P"].ravel()[both], out["S"].ravel()[both])[0, 1] == pytest.approx(
        level, abs=0.05)
    for bad in (0.995, -1.0, np.inf):
        with pytest.raises(ValueError, match="sp_corr"):
            fluidnet.company_panel(mask[:3], params | dict(sp_corr=bad), 0)


# sha256 of I, S, P, R, sigma for (sample_mask(40, 12, seed=9), seed 19003). First recorded
# from the generator before ruling R13 added sp_corr (commit 1a41d2a); re-recorded in Task 5
# fix round 1, when sigma stopped reaching across masked years. That fix changed only sigma
# in the drag world and only sigma and I in the viscosity world; S, P and R kept their hashes.
FINGERPRINTS = {
    "drag": (dict(c=0.05, beta=2.0),
             "ba923d96cdd5e4342bf1cdcc6746218c5aa91772443a0e6cdcf2d645d0936581"),
    "viscosity_payout": (dict(c0=0.3, theta=20.0, payout=0.05),
                         "e162f3652887067858cfe6d8a5e6076657a06f3526b8ddc5ead17c9314064c89"),
}
FIELDS = ("I", "S", "P", "R", "sigma")


@pytest.mark.parametrize("world", sorted(FINGERPRINTS))
@pytest.mark.parametrize("explicit", [False, True])
def test_zero_sp_corr_is_bit_identical_to_leaving_it_out(world, explicit):
    extra, digest = FINGERPRINTS[world]
    mask = sample_mask(40, 12, seed=9)
    out = fluidnet.company_panel(mask, WORLD | extra | (dict(sp_corr=0.0) if explicit else {}),
                                 19003)
    blob = b"".join(np.ascontiguousarray(out[k]).tobytes() for k in FIELDS)
    assert hashlib.sha256(blob).hexdigest() == digest
    default = fluidnet.company_panel(mask, WORLD | extra, 19003)
    for k in FIELDS:
        np.testing.assert_array_equal(out[k], default[k])


def panel_sigma(r, mask):
    """sigma by econostockes.companies.panel._sigma on the observed company-years of `mask`."""
    ci, ti = np.nonzero(mask)
    row = np.full(mask.shape, -1, dtype=np.int64)
    row[ci, ti] = np.arange(len(ci))
    prev = np.where(ti > 0, row[ci, np.maximum(ti - 1, 0)], -1)
    out = np.full(mask.shape, np.nan)
    out[ci, ti] = _sigma(r[ci, ti], prev)
    return out


REVIEW_MASK = np.array([[True, True, False, True, True, True]])


@pytest.mark.parametrize("mask", [
    REVIEW_MASK,
    sample_mask(300, 14, seed=12, gap_share=0.6),
    sample_mask(300, 14, seed=13, gap_share=1.0),
    np.random.default_rng(14).random((300, 14)) < 0.7,
], ids=["review", "gaps60", "gaps100", "scattered"])
def test_sigma_is_the_panels_sigma(mask):
    out = fluidnet.company_panel(mask, WORLD | dict(c0=0.3, theta=20.0), 15)
    want = panel_sigma(out["R"], mask)
    np.testing.assert_array_equal(np.isnan(out["sigma"]), np.isnan(want))
    ok = np.isfinite(want)
    np.testing.assert_allclose(out["sigma"][ok], want[ok], rtol=1e-12, atol=0)
    if mask is REVIEW_MASK:   # the gap at year 2 leaves sigma_3 missing, as in the panel
        assert np.isnan(out["sigma"][0, 3]) and np.isfinite(out["sigma"][0, 4])

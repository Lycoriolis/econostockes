import dataclasses

import numpy as np
import pytest

from econostockes.companies.inference import coef_test
from econostockes.companies.models import MODELS, fit_model, forchheimer_inverse


def all_rows(panel):
    return np.arange(len(panel))


def test_models_ladder_names():
    assert MODELS == ("base", "darcy", "drag", "viscosity", "cf", "cf_plus_darcy")


def test_forchheimer_inverse_limits():
    y = np.array([-1e6, -1.0, 0.0, 1e-9, 2.0, 1e6])
    assert np.allclose(forchheimer_inverse(y, 0.0), y)
    x = forchheimer_inverse(y, 0.5)
    assert np.all(np.isfinite(x)) and np.allclose(x + 0.5 * np.abs(x) * x, y)


def test_forchheimer_inverse_continuous_at_zero_beta_and_refuses_negative():
    y = np.array([-3.0, -1e-12, 1e-12, 0.4, 1e8])
    assert np.allclose(forchheimer_inverse(y, 1e-14), y, rtol=1e-6)
    assert np.array_equal(forchheimer_inverse(y, 0.0), y)
    with pytest.raises(ValueError):
        forchheimer_inverse(y, -0.1)


def test_darcy_recovers_planted_c(make_panel):
    panel = make_panel(364, c=0.05, seed=1)
    assert 3900 <= len(panel) <= 4100
    fitted = fit_model("darcy", panel, all_rows(panel))
    test = coef_test(fitted, "c", one_sided="greater")
    assert abs(fitted.params["c"] - 0.05) < 3 * test["se"]
    assert set(fitted.params) == {"rho", "gamma", "c"}
    assert abs(fitted.params["rho"] - 0.4) < 0.05 and abs(fitted.params["gamma"] - 0.3) < 0.05


def test_year_effects_absorb_pool_level(make_panel):
    panel = make_panel(200, seed=2)
    shift = {t: 0.1 * (t - 2012) ** 1.5 for t in range(2012, 2023)}
    moved = dataclasses.replace(panel, I=panel.I + np.array([shift[t] for t in panel.fy]))
    a = fit_model("darcy", panel, all_rows(panel))
    b = fit_model("darcy", moved, all_rows(moved))
    for k in a.params:
        assert b.params[k] == pytest.approx(a.params[k], abs=1e-10)
    for t, v in a.year_effects.items():
        assert b.year_effects[t] == pytest.approx(v + shift[t], abs=1e-10)
    assert np.allclose(a.residuals, b.residuals)


@pytest.mark.parametrize("name", ["base", "darcy", "drag", "cf_plus_darcy"])
def test_holdout_years_use_mean_year_effect(make_panel, name):
    panel = make_panel(150, c=0.3, seed=3)
    fit_rows = np.flatnonzero(panel.fy <= 2020)
    late = np.flatnonzero(panel.fy > 2020)
    fitted = fit_model(name, panel, fit_rows)
    assert sorted(fitted.year_effects) == list(range(2012, 2021))
    own = fitted.predict(panel, fit_rows)
    assert np.allclose(own, panel.I[fit_rows] - fitted.residuals)
    # a 2021 row predicted as if it were a 2020 row, minus the 2020 effect, plus the mean effect
    as_2020 = dataclasses.replace(panel, fy=np.where(panel.fy > 2020, 2020, panel.fy))
    mean_a = np.mean(list(fitted.year_effects.values()))
    expected = fitted.predict(as_2020, late) - fitted.year_effects[2020] + mean_a
    assert np.allclose(fitted.predict(panel, late), expected)


def test_predict_accepts_boolean_mask(make_panel):
    panel = make_panel(60, seed=4)
    mask = panel.fy >= 2015
    fitted = fit_model("darcy", panel, mask)
    assert len(fitted.residuals) == mask.sum()
    assert np.allclose(fitted.predict(panel, mask), fitted.predict(panel, np.flatnonzero(mask)))


def test_cf_plus_darcy_nests_cf(make_panel):
    panel = make_panel(200, c=0.05, seed=5)
    cf = fit_model("cf", panel, all_rows(panel))
    both = fit_model("cf_plus_darcy", panel, all_rows(panel))
    assert set(cf.params) == {"rho", "gamma", "log_K_prev", "leverage_prev", "cash_prev",
                              "sales_growth_prev"}
    assert set(both.params) == set(cf.params) | {"c"}
    assert both.ssr <= cf.ssr
    # with c held at the cf_plus_darcy estimate, cf on y - c P reproduces cf_plus_darcy
    shifted = dataclasses.replace(panel, I=panel.I - both.params["c"] * panel.P_prev)
    again = fit_model("cf", shifted, all_rows(shifted))
    assert again.ssr == pytest.approx(both.ssr, rel=1e-9)
    base = fit_model("base", panel, all_rows(panel))
    assert cf.ssr <= base.ssr


def test_drag_nests_darcy_and_beta_bounded(make_panel):
    panel = make_panel(200, c=0.05, seed=6)
    darcy = fit_model("darcy", panel, all_rows(panel))
    drag = fit_model("drag", panel, all_rows(panel))
    assert drag.converged
    assert drag.params["beta"] >= 0
    assert set(drag.params) == {"rho", "gamma", "c", "beta"}
    assert drag.ssr <= darcy.ssr * (1 + 1e-12)


def test_drag_recovers_planted_beta(make_panel):
    panel = make_panel(800, c=0.6, beta=20.0, e_scale=0.01, firm_sd=0.005, seed=7)
    drag = fit_model("drag", panel, all_rows(panel))
    darcy = fit_model("darcy", panel, all_rows(panel))
    assert drag.params["beta"] == pytest.approx(20.0, rel=0.3)
    assert drag.params["c"] == pytest.approx(0.6, rel=0.15)
    assert drag.ssr < darcy.ssr


def test_viscosity_recovers_planted_theta_and_nests_darcy(make_panel):
    panel = make_panel(800, c=0.6, theta=15.0, e_scale=0.01, firm_sd=0.005, seed=8)
    visc = fit_model("viscosity", panel, all_rows(panel))
    darcy = fit_model("darcy", panel, all_rows(panel))
    assert visc.base_terms == "darcy"
    assert set(visc.params) == {"rho", "gamma", "c0", "theta"}
    assert visc.params["theta"] == pytest.approx(15.0, rel=0.3)
    assert visc.params["c0"] == pytest.approx(0.6, rel=0.15)
    assert visc.ssr < darcy.ssr


def test_viscosity_on_drag_has_beta(make_panel):
    panel = make_panel(200, c=0.3, seed=9)
    visc = fit_model("viscosity", panel, all_rows(panel), base_terms="drag")
    drag = fit_model("drag", panel, all_rows(panel))
    assert set(visc.params) == {"rho", "gamma", "c0", "theta", "beta"}
    assert visc.params["beta"] >= 0
    assert visc.ssr <= drag.ssr * (1 + 1e-9)


def test_base_terms_only_for_viscosity(make_panel):
    panel = make_panel(40, seed=10)
    with pytest.raises(ValueError, match="base_terms"):
        fit_model("darcy", panel, all_rows(panel), base_terms="drag")
    with pytest.raises(ValueError, match="base_terms"):
        fit_model("viscosity", panel, all_rows(panel), base_terms="cf")
    with pytest.raises(ValueError, match="unknown model"):
        fit_model("darcy2", panel, all_rows(panel))


def test_fit_refuses_rows_with_missing_values(make_panel):
    panel = make_panel(40, seed=11)
    p = panel.P_prev.copy()
    p[3] = np.nan
    broken = dataclasses.replace(panel, P_prev=p)
    with pytest.raises(ValueError, match="P_prev"):
        fit_model("darcy", broken, all_rows(broken))
    fit_model("base", broken, all_rows(broken))      # base does not use P


def test_outcome_switch(make_panel):
    panel = make_panel(80, seed=12)
    fitted = fit_model("darcy", panel, all_rows(panel), outcome="J")
    assert fitted.outcome == "J"
    assert np.allclose(fitted.predict(panel, all_rows(panel)) + fitted.residuals, panel.J)
    with pytest.raises(ValueError, match="outcome"):
        fit_model("darcy", panel, all_rows(panel), outcome="P_prev")

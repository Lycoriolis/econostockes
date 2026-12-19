"""Stage 19 calibration and the frozen rules (plan Task 6, spec 6 and 7.1)."""
from __future__ import annotations

import dataclasses
import json

import fluidnet
import numpy as np
import pytest

from econostockes.companies import calibrate, design, inference, models
from econostockes.companies.design import EFFECT_PER_SD
from econostockes.companies.models import _as_index
from experiments.companies import calibrate as cli

P_MODELS = ("darcy", "drag", "viscosity", "cf_plus_darcy")


# --- the checksum ------------------------------------------------------------------------------

BODY = {"design_version": design.DESIGN_VERSION, "c_min": 0.1, "nested": {"b": [1, 2], "a": None}}


def test_checksum_round_trip(tmp_path):
    path = tmp_path / "frozen_rules.json"
    written = calibrate.write_frozen(path, BODY)
    assert written["checksum"].startswith("sha256:")
    loaded = calibrate.load_frozen(path)
    assert loaded == written
    assert {k: v for k, v in loaded.items() if k != "checksum"} == BODY
    # key order does not matter, only content
    shuffled = dict(reversed(list(loaded.items())))
    path.write_text(json.dumps(shuffled, indent=3))
    assert calibrate.load_frozen(path) == written


def test_load_frozen_refuses_tampered_file(tmp_path):
    path = tmp_path / "frozen_rules.json"
    calibrate.write_frozen(path, BODY)
    cfg = json.loads(path.read_text())
    cfg["c_min"] = 0.2
    path.write_text(json.dumps(cfg))
    with pytest.raises(RuntimeError, match="checksum"):
        calibrate.load_frozen(path)
    del cfg["checksum"]
    path.write_text(json.dumps(cfg))
    with pytest.raises(RuntimeError, match="checksum"):
        calibrate.load_frozen(path)


def test_write_frozen_refuses_nan(tmp_path):
    with pytest.raises(ValueError, match="x"):
        calibrate.write_frozen(tmp_path / "f.json", {"x": float("nan")})


def test_c_min_definition():
    assert calibrate.c_min(0.05) == pytest.approx(0.2)
    assert calibrate.c_min(0.05) == EFFECT_PER_SD / 0.05
    panel = calibrate.stand_in_panel(n_companies=60, seed=3)
    rows = calibrate.fit_rows(panel)
    sd = float(np.std(panel.P_prev[rows], ddof=1))
    assert calibrate.sd_p(panel) == pytest.approx(sd, rel=1e-12)
    with pytest.raises(ValueError):
        calibrate.c_min(0.0)


# --- guards ------------------------------------------------------------------------------------

def test_refuses_unlocked_panel():
    panel = dataclasses.replace(calibrate.stand_in_panel(n_companies=30, seed=1),
                                allow_holdout=True)
    with pytest.raises(RuntimeError, match="holdout"):
        calibrate.fit_rows(panel)


def test_fit_rows_are_common_fit_company_fit_year_rows():
    panel = calibrate.stand_in_panel(n_companies=40, seed=2)
    common = panel.common.copy()
    common[:5] = False
    is_fit = panel.is_fit.copy()
    is_fit[5:9] = False
    panel = dataclasses.replace(panel, common=common, is_fit=is_fit)
    rows = calibrate.fit_rows(panel)
    assert not rows[:9].any()
    np.testing.assert_array_equal(rows[9:], (panel.fy[9:] >= 2012) & (panel.fy[9:] <= 2022))


def test_refuses_fewer_companies_than_folds():
    panel = calibrate.stand_in_panel(n_companies=8, seed=1)
    with pytest.raises(ValueError, match="folds"):
        calibrate.calibrate(panel, quick=True)


def test_blind_panel_hides_p_and_r():
    panel = calibrate.stand_in_panel(n_companies=20, seed=1)
    blind = calibrate.blind(panel)
    for f in calibrate.BLINDED:
        assert np.all(np.isnan(getattr(blind, f)))
    np.testing.assert_array_equal(blind.I, panel.I)


# --- the synthetic layout and the generator settings -------------------------------------------

def test_synthetic_panel_has_the_real_common_rows():
    panel = calibrate.stand_in_panel(n_companies=50, seed=4)
    rows = calibrate.fit_rows(panel)
    layout = calibrate.Layout.from_panel(panel, rows)
    params = calibrate.world_params(dict(rho=0.3, gamma=0.2, p_ar=0.6, s_ar=0.5, e_ar=0.1,
                                         t_df=6.0, e_scale=0.05, p_scale=0.07, s_scale=0.06,
                                         year_sd=0.01))
    syn = calibrate.synthetic(layout, params, seed=7)
    assert len(syn) == rows.sum()
    np.testing.assert_array_equal(syn.fy, panel.fy[rows])
    # one synthetic company per real company, rows in the same company-year positions
    _, real_co = np.unique(panel.cik[rows], return_inverse=True)
    _, syn_co = np.unique(syn.cik, return_inverse=True)
    np.testing.assert_array_equal(real_co, syn_co)
    for f in ("I", "I_prev", "S_prev", "P_prev", "sigma_prev"):
        assert np.all(np.isfinite(getattr(syn, f))), f
    assert syn.common.all() and syn.is_fit.all() and not syn.allow_holdout


def test_synthetic_panel_is_winsorised_like_the_real_one():
    panel = calibrate.stand_in_panel(n_companies=80, seed=6)
    layout = calibrate.Layout.from_panel(panel, calibrate.fit_rows(panel))
    params = calibrate.world_params(calibrate.STAND_IN_WORLD, rho=0.3, e_ar=0.1)
    out = fluidnet.company_panel(layout.mask, params, 9)
    w = calibrate.winsorised(out, layout)
    ci, ti = layout.company, layout.col
    for k in ("I", "S", "R"):
        lo, hi = np.quantile(out[k][ci, ti], design.WINSOR)
        assert np.nanmin(w[k]) == pytest.approx(lo) and np.nanmax(w[k]) == pytest.approx(hi)
        np.testing.assert_array_equal(np.isnan(w[k]), np.isnan(out[k]))
    # P is clipped R less its yearly median over observed company-years
    oc, ot = np.nonzero(layout.mask)
    for t in np.unique(ot).tolist():
        assert np.median(w["P"][oc[ot == t], t]) == pytest.approx(0.0, abs=1e-12)
    # sigma from the clipped R (ddof 1 over consecutive observed years), then clipped
    i, t = ci[0], ti[0]
    window = [w["R"][i, s] for s in (t, t - 1, t - 2) if s >= 0 and layout.mask[i, s]]
    raw = np.std(window, ddof=1)
    lo, hi = np.nanquantile(np.where(np.isfinite(w["sigma"][ci, ti]), w["sigma"][ci, ti],
                                     np.nan), (0, 1))
    assert w["sigma"][i, t] == pytest.approx(np.clip(raw, lo, hi))
    syn = calibrate.synthetic(layout, params, 9)
    np.testing.assert_array_equal(syn.I, w["I"][ci, ti])
    np.testing.assert_array_equal(syn.P_prev, w["P"][ci, ti - 1])
    np.testing.assert_array_equal(syn.sigma_prev, w["sigma"][ci, ti - 1])


def test_t_df_from_kurtosis():
    # AR(1) with innovation excess kurtosis k_u has excess kurtosis k_u (1 - a^2) / (1 + a^2);
    # a unit-variance Student t has 6 / (df - 4)
    assert calibrate.t_df_for(3.0 + 6.0 / 6.0, 0.0) == pytest.approx(10.0)
    k_u = 6.0 / (7.0 - 4.0)
    k_e = k_u * (1 - 0.5**2) / (1 + 0.5**2)
    assert calibrate.t_df_for(3.0 + k_e, 0.5) == pytest.approx(7.0)
    assert calibrate.t_df_for(2.9, 0.3) == np.inf
    assert calibrate.t_df_for(3.0, 0.0) == np.inf


@pytest.mark.slow
def test_indirect_inference_finds_the_planted_rho_and_e_ar():
    """A stand-in drawn with rho 0.4 and e_ar 0.3: the plug-in rho (the biased base-model fit)
    is off, the matched values are on the planted grid point."""
    truth = dict(rho=0.4, e_ar=0.3)
    panel = calibrate.stand_in_panel(n_companies=1500, seed=11, **truth)
    rows = calibrate.fit_rows(panel)
    real = calibrate.real_statistics(panel)
    assert real["base"]["rho_hat"] > truth["rho"] + 0.05      # the AR residuals bias rho up
    layout = calibrate.Layout.from_panel(panel, rows)
    match = calibrate.match_generator(real, layout, rho_grid=(0.2, 0.3, 0.4, 0.5, 0.6),
                                      e_ar_grid=(0.0, 0.15, 0.3, 0.45), t_df_grid=(5.0,),
                                      reps=4)
    assert match["chosen"]["rho"] == truth["rho"]
    assert match["chosen"]["e_ar"] == truth["e_ar"]
    assert not match["on_grid_edge"]


# --- the quick run -----------------------------------------------------------------------------

def spied_run(out, monkeypatch, *, stand_in=None, runs=None):
    """The CLI's quick run on the synthetic stand-in, with every fit_model call recorded."""
    calls = []
    if stand_in is not None:
        monkeypatch.setattr(cli, "STAND_IN", stand_in)
    if runs is not None:
        monkeypatch.setitem(calibrate.RUNS, "quick", runs)
    panel = calibrate.stand_in_panel(**cli.STAND_IN)
    real_i = panel.I[np.isfinite(panel.I)]
    original = models.fit_model

    def spy(name, panel, rows, **kw):
        idx = _as_index(panel, rows)
        calls.append({"name": name, "real": bool(np.isin(panel.I[idx], real_i).any()),
                      "p_finite": bool(np.isfinite(panel.P_prev[idx]).any())})
        return original(name, panel, rows, **kw)

    monkeypatch.setattr(models, "fit_model", spy)
    monkeypatch.setattr(inference, "fit_model", spy)
    cli.main(["--quick", "--stand-in", "--out", str(out)])
    return {"path": out, "calls": calls, "stand_in": panel}


@pytest.fixture(scope="module")
def quick_run(tmp_path_factory):
    with pytest.MonkeyPatch.context() as mp:
        return spied_run(tmp_path_factory.mktemp("frozen") / "frozen_rules.json", mp)


def assert_no_p_model_on_real_rows(calls):
    on_real = [c for c in calls if c["real"]]
    # the spy works: the base model is fitted on the real rows, P models on synthetic ones
    assert [c["name"] for c in on_real] == ["base"]
    assert not on_real[0]["p_finite"]          # and with P (and R) blinded
    assert any(c["name"] == "darcy" and not c["real"] for c in calls)
    assert any(c["name"] == "drag" and not c["real"] for c in calls)
    assert any(c["name"] == "viscosity" and not c["real"] for c in calls)
    assert not [c for c in on_real if c["name"] in P_MODELS]


def test_calibration_reads_no_relation_between_P_and_flows(tmp_path, monkeypatch):
    """Every block once, on a small stand-in (fast); the 5-world run is checked below."""
    one = dict(power=1, false_keep=1, recovery=1, payout=1, grid_reps=1, check=1)
    run = spied_run(tmp_path / "f.json", monkeypatch, runs=one,
                    stand_in=dict(n_companies=40, seed=5))
    assert_no_p_model_on_real_rows(run["calls"])
    assert calibrate.load_frozen(run["path"])["calibration"]["c_min"] > 0


@pytest.mark.slow
def test_quick_calibration_writes_schema_valid_file(quick_run):
    cfg = calibrate.load_frozen(quick_run["path"])
    for key in calibrate.REQUIRED_KEYS:
        assert key in cfg, key
    assert cfg["mode"] == "quick" and cfg["stand_in"] is True
    assert cfg["salt"] == design.SALT and cfg["design_version"] == design.DESIGN_VERSION
    assert cfg["seeds"] == design.SEEDS and cfg["folds"] == 10 and cfg["draws"] == 1000
    assert cfg["small_sample"] == "t(G-1), CGM per-part G/(G-1)(N-1)/(N-K)"
    assert cfg["c_min"] == pytest.approx(EFFECT_PER_SD / cfg["sd_P"])
    sd = float(np.std(quick_run["stand_in"].P_prev[calibrate.fit_rows(quick_run["stand_in"])],
                      ddof=1))
    assert cfg["sd_P"] == pytest.approx(sd)
    cal = cfg["calibration"]
    keys = {"0", "0.5", "0.8"}
    assert set(cal["power_test1"]["by_sp_corr"]) == keys
    assert set(cal["false_keep"]["by_sp_corr"]) == keys
    for v in cal["power_test1"]["by_sp_corr"].values():
        assert v["worlds"] == 5 and v["completed_worlds"] == 5
        assert v["failed_worlds"] == 0 and v["failed_examples"] == []
        assert 0 <= v["power"] <= 1
        assert "mean_bias_c_hat" in v
    lowest = min(v["power"] for v in cal["power_test1"]["by_sp_corr"].values())
    assert cal["power_test1"]["lowest"] == lowest
    assert cfg["verdict_rules"]["power_at_c_min"] == lowest
    assert cfg["verdict_rules"]["testable"] == (lowest >= 0.8)
    fk = cal["false_keep"]
    assert "max_size_test1" in fk and "max_size_test1_at_sp_corr" in fk
    assert fk["max_size_test1"] == max(v["size_test1"] for v in fk["by_sp_corr"].values())
    for v in fk["by_sp_corr"].values():
        assert v["worlds"] == 5 and v["completed_worlds"] == 5
        assert v["failed_worlds"] == 0 and v["failed_examples"] == []
        assert "all_cv_fits_converged_share" not in v
        assert 0 <= v["size_test1"] <= 1 and 0 <= v["size_test1_count"] <= 5
        assert v["size_test1_mc_se"] >= 0
        for term in ("darcy", "drag", "viscosity"):
            assert 0 <= v[f"{term}_keep_rate"] <= 1
            assert 0 <= v[f"{term}_all_cv_fits_converged_share"] <= 1
            assert 0 <= v[f"{term}_converged_worlds"] <= 5
            if v[f"{term}_converged_worlds"] > 0:
                assert 0 <= v[f"{term}_keep_rate_converged"] <= 1
                assert v[f"{term}_keep_mc_se_converged"] >= 0
            else:
                assert v[f"{term}_keep_rate_converged"] is None
                assert v[f"{term}_keep_mc_se_converged"] is None
    for term in ("drag", "viscosity"):
        rec = cal["recovery"][term]
        assert set(rec["by_sp_corr"]) == keys and rec["planted"]
        for v in rec["by_sp_corr"].values():
            assert v["worlds"] == 5 and v["completed_worlds"] == 5
            assert v["failed_worlds"] == 0 and v["failed_examples"] == []
            assert 0 <= v["converged_worlds"] <= 5
            assert "estimates_converged" in v
    for v in cal["payout"]["by_sp_corr"].values():
        assert v["worlds"] == 5 and v["completed_worlds"] == 5
        assert v["failed_worlds"] == 0 and v["failed_examples"] == []
    assert set(cal["payout"]["by_sp_corr"]) == keys
    gen = cfg["generator"]
    ii = gen["indirect_inference"]
    assert {"grid", "targets", "table", "chosen", "check", "mean_bias_c_hat_at_c_min"} <= set(ii)
    assert len(ii["table"]) == len(ii["grid"]["rho"]) * len(ii["grid"]["e_ar"])
    assert set(gen["settings"]) == {"rho", "gamma", "p_ar", "s_ar", "e_ar", "t_df", "e_scale",
                                    "p_scale", "s_scale", "year_sd"}
    # no NaN anywhere (json.loads would read NaN; the writer refuses it)
    text = quick_run["path"].read_text()
    assert "NaN" not in text and "Infinity" not in text


@pytest.mark.slow
def test_quick_run_fits_no_p_model_on_real_rows(quick_run):
    assert_no_p_model_on_real_rows(quick_run["calls"])


def test_cli_refuses_quick_or_stand_in_to_the_frozen_path():
    with pytest.raises(SystemExit):
        cli.main(["--quick", "--stand-in"])
    with pytest.raises(SystemExit):
        cli.main(["--stand-in", "--out", str(cli.OUT)])


def test_cli_refuses_to_replace_frozen_rules_or_run_without_inputs(tmp_path, monkeypatch):
    frozen = tmp_path / "frozen_rules.json"
    monkeypatch.setattr(cli, "OUT", frozen)
    monkeypatch.setattr(cli, "FACTS", tmp_path / "absent.npz")
    with pytest.raises(SystemExit, match="missing inputs"):
        cli.main([])
    frozen.write_text("{}")
    with pytest.raises(SystemExit):
        cli.main([])
    assert frozen.read_text() == "{}"


# --- task 6 review fixes -----------------------------------------------------------------------

def _small_layout_and_settings():
    panel = calibrate.stand_in_panel(n_companies=40, seed=13)
    rows = calibrate.fit_rows(panel)
    layout = calibrate.Layout.from_panel(panel, rows)
    settings = calibrate.world_params(calibrate.STAND_IN_WORLD, rho=0.4, e_ar=0.2)
    return layout, settings


def test_false_keep_reports_per_term_convergence_and_converged_only_rates(monkeypatch):
    layout, settings = _small_layout_and_settings()
    visc_calls = {"n": 0}

    def fake_cv_keep(panel, rows, last, term):
        if term == "viscosity":
            idx = visc_calls["n"] % 5
            visc_calls["n"] += 1
            conv = idx in (3, 4)
            return {"keep": not conv, "mean_gain": 0.01, "se_gain": 0.005, "all_converged": conv}
        return {"keep": False, "mean_gain": 0.0, "se_gain": 0.01, "all_converged": True}

    monkeypatch.setattr(calibrate, "cv_keep", fake_cv_keep)
    res = calibrate.false_keep_block(layout, settings, worlds=5, progress=lambda _: None)
    assert "max_size_test1" in res and "max_size_test1_at_sp_corr" in res
    for v in res["by_sp_corr"].values():
        assert "all_cv_fits_converged_share" not in v
        assert v["darcy_all_cv_fits_converged_share"] == pytest.approx(1.0)
        assert v["drag_all_cv_fits_converged_share"] == pytest.approx(1.0)
        assert v["viscosity_all_cv_fits_converged_share"] == pytest.approx(0.4)
        assert v["viscosity_converged_worlds"] == 2
        assert v["viscosity_keep_rate"] == pytest.approx(0.6)
        assert v["viscosity_keep_rate_converged"] == pytest.approx(0.0)


def test_recovery_reports_converged_only_estimates(monkeypatch):
    layout, settings = _small_layout_and_settings()
    planted = calibrate.planted_terms(layout, settings, cmin=0.2)
    real_fit = models.fit_model
    counts = {("drag", sp): 0 for sp in calibrate.SP_CORRS} | {
        ("viscosity", sp): 0 for sp in calibrate.SP_CORRS}
    seen = {}

    def fake_fit(name, panel, rows, **kw):
        fitted = real_fit(name, panel, rows, **kw)
        if name in ("drag", "viscosity"):
            k = (name, seen["sp"])
            idx = counts[k]
            counts[k] += 1
            if idx == 0:
                bad_nl = {pk: 1e6 for pk in fitted.nonlinear}
                return dataclasses.replace(fitted, nonlinear=bad_nl, converged=False)
            return dataclasses.replace(fitted, converged=True)
        return fitted

    monkeypatch.setattr(models, "fit_model", fake_fit)
    monkeypatch.setattr(calibrate, "SP_CORRS", (0.0,))
    seen["sp"] = 0.0
    res = calibrate.recovery_block(layout, settings, planted, worlds=4, progress=lambda _: None)
    for term in ("drag", "viscosity"):
        v = res[term]["by_sp_corr"]["0"]
        assert v["worlds"] == 4 and v["completed_worlds"] == 4 and v["failed_worlds"] == 0
        assert v["converged_worlds"] == 3
        assert v["converged_share"] == pytest.approx(0.75)
        for pk in planted[term]:
            assert v["estimates"][pk]["mean"] > 1e5
            assert v["estimates_converged"][pk]["n"] == 3
            assert abs(v["estimates_converged"][pk]["mean"]) < 1e4


def test_failed_world_is_recorded_without_aborting(tmp_path, monkeypatch):
    layout, settings = _small_layout_and_settings()
    cmin = 0.2
    planted = calibrate.planted_terms(layout, settings, cmin=cmin)
    monkeypatch.setattr(calibrate, "SP_CORRS", (0.0,))
    real_syn = calibrate.synthetic
    call_n = {"n": 0}

    def flaky_syn(lay, params, seed):
        call_n["n"] += 1
        if call_n["n"] == 2:
            raise RuntimeError("boom")
        return real_syn(lay, params, seed)

    monkeypatch.setattr(calibrate, "synthetic", flaky_syn)
    out = {}
    for name, fn in (
        ("power", lambda: calibrate.power_block(layout, settings, cmin, 3, lambda _: None)),
        ("false_keep", lambda: calibrate.false_keep_block(layout, settings, 3, lambda _: None)),
        ("recovery", lambda: calibrate.recovery_block(layout, settings, planted, 3, lambda _: None)),
        ("payout", lambda: calibrate.payout_block(layout, settings, planted, cmin, 3,
                                                  lambda _: None)),
    ):
        call_n["n"] = 0
        res = fn()
        out[name] = res
        if name == "recovery":
            # drag hits call 2 (fails once); viscosity gets 3 clean calls
            v_drag = res["drag"]["by_sp_corr"]["0"]
            assert v_drag["failed_worlds"] == 1 and v_drag["completed_worlds"] == 2
            assert len(v_drag["failed_examples"]) == 1
            assert "boom" in v_drag["failed_examples"][0]["error"]
            v_visc = res["viscosity"]["by_sp_corr"]["0"]
            assert v_visc["failed_worlds"] == 0 and v_visc["completed_worlds"] == 3
        else:
            v = res["by_sp_corr"]["0"]
            assert v["failed_worlds"] == 1 and v["completed_worlds"] == 2
            assert len(v["failed_examples"]) == 1
            assert "boom" in v["failed_examples"][0]["error"]
    calibrate.write_frozen(tmp_path / "frozen.json", out)

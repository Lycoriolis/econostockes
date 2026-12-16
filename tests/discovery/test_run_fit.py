"""Task 7: the real-data role discovery run (Stages 1-3), its gate logic and its output schema.

The verdict-rule and era-gate tests are pure logic. The same-sample, tampered-config and
end-to-end tests need data/raw (Z.1 and FRED); they assert structure only, never a value of
the real fit.
"""

import json
import math
import re

import numpy as np
import pytest
from econostockes.discovery import fit_design as fd
from econostockes.discovery import fit_gate as gate
from econostockes.discovery.fit import ContenderEvidence, RungFit, identify_roles
from econostockes.discovery.panel import RAW
from econostockes.discovery.stage0_config import ROOT, finalise, stage0a_checksum, verify_checksum

HAVE_DATA = (RAW / "z1").exists()
FROZEN = ROOT / fd.FROZEN_CONFIG
N = 8

POWERED = {"power": 0.95, "setting": "SNR 0.25"}
UNDERPOWERED = {"power": 0.75, "setting": "SNR 0.25"}
UNMEASURED = {"power": None, "setting": None}


def four_tests(t1=True, t2=True, t3=True, t4=True, role="identified"):
    return {"test1": {"passed": t1, "role": role}, "test2": {"passed": t2},
            "test3": {"passed": t3}, "test4": {"gate": t4, "strict": t4}}


# --- the verdict rule ---------------------------------------------------------------------------

def test_all_four_tests_passed_is_present_whatever_the_power():
    for power in (POWERED, UNDERPOWERED, UNMEASURED):
        assert gate.term_verdict(four_tests(), power) == "present"


@pytest.mark.parametrize("failed", ["t1", "t2", "t3", "t4"])
def test_power_below_target_is_never_labelled_absent(failed):
    tests = four_tests(**{failed: False})
    assert gate.term_verdict(tests, POWERED).startswith("absent (tested: Stage 0 power 0.95")
    for power in (UNDERPOWERED, UNMEASURED):
        verdict = gate.term_verdict(tests, power)
        assert verdict.startswith("not testable (") and "absent" not in verdict


def test_an_unrun_test_without_a_failure_is_not_testable():
    tests = four_tests(t3=None)
    tests["test3"]["reason"] = "not run"
    assert gate.term_verdict(tests, POWERED) == "not testable (test3: not run)"


def test_role_swapping_gives_not_identified_before_any_other_reading():
    tests = four_tests(t1=False, t2=False, role="not identified")
    for power in (POWERED, UNDERPOWERED, UNMEASURED):
        assert gate.term_verdict(tests, power) == "not identified"


def test_the_strict_era_reading_is_a_separate_verdict():
    tests = four_tests()
    tests["test4"] = {"gate": True, "strict": False}
    assert gate.term_verdict(tests, POWERED) == "present"
    assert gate.term_verdict(tests, POWERED, era_key="strict").startswith("absent")


def evidence(name, slot, bag_effects, era_effects):
    return ContenderEvidence(
        name=name, slot=slot, coefficient=1.0, effect=float(np.mean(bag_effects)), inclusion=1.0,
        bag_coefficients=[1.0] * len(bag_effects), bag_effects=bag_effects,
        era_coefficients=[1.0] * 3, era_t=[3.0] * 3, era_effects=era_effects)


def one_fit(*evs):
    return RungFit(rung=1, sample=["1953Q3", "2014Q4"], n_quarters=246, eras=[], penalties={},
                   n_bags=4, block_len=8, alpha=[0.0] * N, baseline=1.0, kappa=None, r2=0.5,
                   flux_scale=1.0, weights=[], contenders={e.name: e for e in evs})


def test_a_variable_swapping_roles_across_bags_is_not_identified():
    # the valuation return carries the larger effect as a potential in half the bags and as a
    # temperature in the other half: the one-role rule fails and so does test 1
    fits = [one_fit(evidence("val_return_4q_lag", "phi", [0.3, 0.1, 0.3, 0.1], [0.2] * 3),
                    evidence("val_return_4q_vol", "T", [0.1, 0.3, 0.1, 0.3], [0.1] * 3))]
    roles = identify_roles(fits, 0.8, winner_share=0.8, variables=fd.VARIABLES)
    role = roles["contenders"]["val_return_4q_lag"]["verdict"]
    assert role == "not identified"
    t1 = gate.inclusion_test(1.0, 0.8, role)
    assert t1["passed"] is False
    tests = {"test1": t1, "test2": {"passed": True}, "test3": {"passed": True},
             "test4": {"gate": True, "strict": True}}
    assert gate.term_verdict(tests, POWERED) == "not identified"


def test_inclusion_below_threshold_fails_test1():
    assert gate.inclusion_test(0.79, 0.8, "identified")["passed"] is False
    assert gate.inclusion_test(0.8, 0.8, "identified")["passed"] is True
    assert gate.inclusion_test(0.9, 0.8, "excluded")["passed"] is False
    assert gate.inclusion_test(None, 0.8, None)["passed"] is None


# --- the era gate -------------------------------------------------------------------------------

def test_signed_era_gate_reads_the_two_recent_eras_and_a_significant_opposite_early_era():
    g = gate.era_sign_gate([0.5, 1.0, 2.0], [3.0, 3.0, 3.0], 1.96, signed=True)
    assert g["gate"] and g["strict"]
    g = gate.era_sign_gate([-0.5, 1.0, 2.0], [-1.0, 3.0, 3.0], 1.96, signed=True)
    assert g["gate"] and not g["strict"]
    g = gate.era_sign_gate([-0.5, 1.0, 2.0], [-2.5, 3.0, 3.0], 1.96, signed=True)
    assert not g["gate"] and g["era1_opposite_significant"]
    g = gate.era_sign_gate([0.5, 1.0, -2.0], [3.0, 3.0, -3.0], 1.96, signed=True)
    assert not g["gate"]
    g = gate.era_sign_gate([0.5, 0.0, 0.0], [3.0, None, None], 1.96, signed=True)
    assert not g["gate"] and not g["strict"]
    assert gate.era_sign_gate([0.5, None, 1.0], [None] * 3, 1.96, signed=True)["gate"] is None


def test_sign_constrained_era_gate_asks_for_presence_in_the_two_recent_eras():
    g = gate.era_sign_gate([0.0, 1.0, 2.0], [None] * 3, 1.96, signed=False)
    assert g["gate"] and not g["strict"]
    assert not gate.era_sign_gate([1.0, 0.0, 2.0], [None] * 3, 1.96, signed=False)["gate"]


# --- forecast test ------------------------------------------------------------------------------

def scores(model_crps, model_rmse, base=1.0):
    hs = ["1", "2"]
    tab = lambda v: {"J": {"m": dict.fromkeys(hs, v), "varx": dict.fromkeys(hs, base),
                           "rw": dict.fromkeys(hs, base)}}
    dm = {"m": {b: {h: {"crps": None, "se": None} for h in hs} for b in fd.BASELINES}}
    return {"horizons": [1, 2], "crps": tab(model_crps), "rmse": tab(model_rmse), "dm": dm}


def test_forecast_test_needs_lower_j_crps_and_rmse_than_both_baselines_at_every_h():
    assert gate.forecast_test(scores(0.9, 0.9), "m")["passed"] is True
    assert gate.forecast_test(scores(0.9, 1.1), "m")["passed"] is False
    assert gate.forecast_test(scores(1.1, 0.9), "m")["passed"] is False
    assert gate.forecast_test(scores(0.9, 0.9), "other")["passed"] is None


# --- the Dirichlet-energy null ------------------------------------------------------------------

def test_dirichlet_null_is_degenerate_on_an_edge_uniform_complete_graph():
    rng = np.random.default_rng(0)
    phi = rng.standard_normal((40, N))
    cond = np.broadcast_to(np.ones((N, N)) - np.eye(N), (40, N, N)) * 0.3
    out = gate.dirichlet_null(phi, cond, n_null=20, quantile=0.95, rng=rng)
    assert out["degenerate"] and out["sector_permutation"]["p_two_sided"] is None
    assert math.isclose(out["observed"], 0.3 * N)


def test_dirichlet_null_has_spread_when_the_conductance_is_not_uniform():
    rng = np.random.default_rng(1)
    phi = rng.standard_normal((40, N))
    w = rng.uniform(0.1, 1.0, (N, N))
    cond = np.broadcast_to((w + w.T) * (1 - np.eye(N)), (40, N, N))
    out = gate.dirichlet_null(phi, cond, n_null=20, quantile=0.95, rng=rng)
    assert not out["degenerate"] and out["sector_permutation"]["p_two_sided"] is not None


# --- the frozen config --------------------------------------------------------------------------

@pytest.mark.skipif(not FROZEN.exists(), reason="frozen config not generated yet")
def test_the_committed_frozen_config_is_the_pinned_one():
    from econostockes.discovery.run_fit import load_frozen

    cfg = load_frozen(FROZEN)
    # Task 9 fills the Stage 0b section later; the Stage 0a part stays the pinned config
    assert stage0a_checksum(cfg) == fd.FROZEN_CHECKSUM


@pytest.mark.skipif(not FROZEN.exists(), reason="frozen config not generated yet")
def test_a_tampered_frozen_config_is_refused(tmp_path):
    from econostockes.discovery.run_fit import load_frozen

    cfg = json.loads(FROZEN.read_text())
    cfg["thresholds"]["inclusion_threshold"] = 0.6
    path = tmp_path / "tampered.json"
    path.write_text(json.dumps(cfg))
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        load_frozen(path)
    # a tampered config with a recomputed checksum verifies but is not the pinned config
    refrozen = finalise(cfg)
    assert verify_checksum(refrozen)
    path.write_text(json.dumps(refrozen))
    with pytest.raises(RuntimeError, match="is not the frozen config"):
        load_frozen(path)


# --- samples (data needed; structure only) ------------------------------------------------------

@pytest.fixture(scope="module")
def real():
    from econostockes.discovery.contenders import build_contender_tensors
    from econostockes.discovery.panel import FIT_END, load_discovery_panel
    from econostockes.discovery.run_fit import frozen_settings, load_frozen

    panel = load_discovery_panel(FIT_END, allow_holdout=False)
    cs = build_contender_tensors(panel)
    return panel, cs, frozen_settings(load_frozen(FROZEN))


def context(real, support_phi=("gross_saving_gdp",), support_c=()):
    panel, cs, s = real
    return gate.GateContext(panel=panel, contenders=cs, cfg=s, support_phi=support_phi,
                            support_c=support_c, rung1_fit=None, n_bags=1, n_surrogates=1)


@pytest.mark.skipif(not HAVE_DATA, reason="needs data/raw (Z.1 and FRED)")
def test_a_surrogate_statistic_is_compared_on_the_data_sample_when_a_contender_starts_late(real):
    ctx = context(real)
    names = gate.block_names("rung2", ctx)
    assert fd.STRAIN_NAME in names and gate.same_sample(ctx.contenders, names) == "1956Q1"
    data = gate.data_statistic("rung2", ctx)
    assert data["sample"][0] == "1956Q1"
    runs = [gate.surrogate_unit(ctx, ("rung2", fam, 0)) for fam in ("phase", "shuffle")]
    assert all(r["sample"] == data["sample"] for r in runs)
    gate.check_same_samples(data, runs)
    with pytest.raises(RuntimeError, match="fitted on"):
        gate.check_same_samples(data, [{**runs[0], "sample": ["1953Q3", "2014Q4"]}])


@pytest.mark.skipif(not HAVE_DATA, reason="needs data/raw (Z.1 and FRED)")
def test_a_bag_keeps_the_quarter_labels_and_an_era_slice_its_span(real):
    panel, cs, s = real
    idx = np.array([5, 6, 7, 0, 1])
    bp, bc = gate.resample(panel, cs, idx)
    assert bp.quarters == panel.quarters and np.allclose(bp.J, np.asarray(panel.J)[idx])
    for k in cs:
        assert np.array_equal(bc.standardized[k], cs.standardized[k][idx], equal_nan=True)
    ep, ec = gate.era_slice(panel, cs, s["eras"][1])
    assert [ep.quarters[0], ep.quarters[-1]] == s["eras"][1] and ec.quarters == ep.quarters


# --- end to end ---------------------------------------------------------------------------------

LATE = re.compile(r"\b(20(1[5-9]|[2-9]\d))(Q[1-4]|-\d\d)")


@pytest.mark.slow
@pytest.mark.skipif(not HAVE_DATA, reason="needs data/raw (Z.1 and FRED)")
def test_a_quick_run_writes_the_full_schema_with_no_nan_and_no_holdout(tmp_path):
    from econostockes.discovery.run_fit import run_fit

    out = run_fit(quick=True, workers=1, out_dir=tmp_path, log=lambda m: None)
    text = (tmp_path / "fit_roles.json").read_text()
    written = json.loads(text)
    assert written == json.loads(json.dumps(out))
    for key in ("git_sha", "git_dirty", "frozen_config", "last_quarter", "verdicts", "terms",
                "slots", "per_era_fits", "rung_diagnostics", "caveats", "checkpoint",
                "forecast", "dirichlet_energy_null", "spectral_check", "seconds"):
        assert key in written
    assert written["last_quarter"] == fd.LAST_QUARTER
    assert written["frozen_config"]["checksum"] == fd.FROZEN_CHECKSUM
    assert written["non_finite_values"] == []
    assert "NaN" not in text and "Infinity" not in text
    assert not LATE.search(text)
    assert set(written["verdicts"]) == set(fd.PHI_NAMES + fd.C_NAMES + fd.T_NAMES
                                           + ("rung1", "circulation", "memory", "inertia",
                                              "forchheimer", "carreau"))
    for name, term in written["terms"].items():
        v = term["verdict"]
        assert v == "present" or v.startswith(("not identified", "absent (tested: test 1",
                                               "not testable (", "fails gate: ")), (name, v)
        if v.startswith("absent"):
            p = term["stage0_power"]["power"]
            assert term["tests"]["test1"]["passed"] is False, name
            assert p is not None and p >= fd.POWER_TARGET, name
        for test in term["tests"].values():
            if test.get("passed") is None:
                assert test.get("reason") or test.get("gate") is not None, name
        if term["tests"]["test3"].get("passed") is not None:
            assert "varx_matched" in term["tests"]["test3"]["against"]
            assert "test3_varx_cvbest" in term and "k_fluid" in term["tests"]["test3"]
    for k in fd.T_NAMES:
        assert written["terms"][k]["tests"]["test2"]["uninformative"] is True
    assert written["matched_varx"]["by_model"]["rung1"]["k_fluid"] >= N - 1
    for spec in ("M1", "M2"):
        assert written["checkpoint"][spec]["parameters"]["sample"] == ["1953Q3", "2014Q4"]
    assert written["caveats"].keys() >= {"circulation", "inertia", "inv_spread", "exog_p"}


@pytest.mark.skipif(not HAVE_DATA, reason="needs data/raw (Z.1 and FRED)")
def test_a_ladder_forecast_uses_no_contender_row_after_the_origin_plus_one(real):
    from dataclasses import replace

    from econostockes.discovery.fit_models import ModelSpec, ladder_forecaster
    from econostockes.discovery.forecast import forecast_origin
    from econostockes.discovery.run_fit import model_settings

    panel, cs, s = real
    origin = "1990Q4"
    r1 = cs.quarters.index(origin) + 1
    late = replace(cs, standardized={k: np.where(np.arange(len(v)).reshape(-1, *[1] * (v.ndim - 1))
                                                 > r1, 7.0 * v + 3.0, v)
                                     for k, v in cs.standardized.items()})
    paths = []
    for contenders in (cs, late):
        spec = ModelSpec("m", fd.PHI_NAMES, fd.C_NAMES, heat=fd.T_NAMES, refit=True,
                         memory=True)
        fc = {"m": ladder_forecaster(spec, model_settings(s), contenders)}
        _, out = forecast_origin(panel, origin, fc, horizon=4, exog_p=s["exog_p"], n_paths=8,
                                 seed=1, exog_model=s["exog_model"])
        paths.append(out["m"])
    assert np.array_equal(paths[0], paths[1])



# --- fix round 1: the R41 verdicts, the matched VARX, collinearity --------------------------------

def test_a_failure_of_a_test_without_measured_power_is_never_absent():
    v = gate.verdict_r41(four_tests(t3=False), POWERED)
    assert v["label"] == "fails gate"
    assert v["verdict"] == "fails gate: test 3 (power unmeasured); passes tests 1, 2, 4"
    v = gate.verdict_r41(four_tests(t2=False, t3=False, t4=False), POWERED)
    assert v["verdict"] == "fails gate: tests 2, 3, 4 (power unmeasured); passes test 1"


def test_absent_needs_the_failing_test_one_with_power_at_least_the_target():
    v = gate.verdict_r41(four_tests(t1=False, t3=False), POWERED)
    assert v["label"] == "absent" and v["verdict"].startswith("absent (tested: test 1 failed;")
    assert "test 3 (power unmeasured)" in v["verdict"]
    v = gate.verdict_r41(four_tests(t1=False), UNDERPOWERED)
    assert v["label"] == "not testable" and "0.75 < 0.8" in v["verdict"]
    v = gate.verdict_r41(four_tests(t1=False), UNMEASURED)
    assert v["label"] == "fails gate" and v["verdict"].startswith("fails gate: test 1")


def test_an_uninformative_test_never_feeds_a_verdict():
    tests = four_tests(t2=False)
    tests["test2"]["uninformative"] = True
    v = gate.verdict_r41(tests, POWERED)
    assert v["label"] == "not testable" and "test 2 uninformative" in v["verdict"]
    tests["test3"]["passed"] = False
    v = gate.verdict_r41(tests, POWERED)
    assert v["verdict"] == ("fails gate: test 3 (power unmeasured); passes tests 1, 4; test 2 "
                            "uninformative (zero power by construction)")


def test_role_swapping_and_non_identifiability_give_not_identified_under_the_new_rule():
    v = gate.verdict_r41(four_tests(t1=False, role="not identified"), POWERED)
    assert v["verdict"] == "not identified (role-swapping)"
    v = gate.verdict_r41(four_tests(t1=None, t2=None, t4=None), POWERED, not_identified="why")
    assert v["verdict"] == "not identified (why)"
    assert gate.verdict_r41(four_tests(), UNMEASURED)["label"] == "present"


def test_the_matched_varx_is_the_closest_count_then_fewer_parameters_then_shorter_lag():
    cands = [{"lags": [1, 2, 4], "n_params": 31, "order": 0},
             {"lags": [1], "n_params": 13, "order": 1},
             {"lags": [1, 2], "n_params": 9, "order": 2},
             {"lags": [1, 2], "n_params": 11, "order": 3},
             {"lags": [1], "n_params": 11, "order": 4}]
    assert gate.match_varx(12, cands)["order"] == 4      # 11 and 13 tie: fewer; then lag 1
    assert gate.match_varx(30, cands)["order"] == 0
    assert gate.match_varx(9, cands)["order"] == 2
    assert gate.varx_name([1, 2, 4], 1.0) == "varx_lags1-2-4_g1"


def test_k_fluid_counts_mean_parameters_only():
    from types import SimpleNamespace

    spec = SimpleNamespace(inertia=True, drag="carreau")
    fit = SimpleNamespace(beta=np.array([0.5, 0.0]), theta=np.array([0.0, 2.0]), spec=spec,
                          circulation_inflow=np.zeros(N), mem_gain=0.1, slack={"a": [0.3]},
                          T0=1.0, gamma=np.array([1.0, 1.0]))
    # alpha 7 + beta 1 + theta0 1 + theta 1 + circulation 7 + memory 2 + tau 1 + Carreau 2
    # + slack intercept and AR(1) 2; T0 and gamma are noise parameters
    assert gate.mean_param_count(fit) == 7 + 1 + 1 + 1 + 7 + 2 + 1 + 2 + 2


def test_circulation_is_flagged_only_when_structurally_and_numerically_collinear():
    out = gate.circulation_identifiability((), [1e-15, -3e-16, None])
    assert not out["identifiable"] and out["reason"] == fd.CIRCULATION_COLLINEAR
    assert gate.circulation_identifiability(("pair_mass",), [1e-15])["identifiable"]
    assert gate.circulation_identifiability((), [1e-15, 0.02])["identifiable"]


def test_the_revision_refuses_a_file_that_is_not_the_first_full_run(tmp_path):
    from econostockes.discovery.fit_revise import load_first_run

    good = {"git_sha": fd.FIRST_RUN["git_sha"], "git_dirty": False, "mode": "full",
            "frozen_config": {"checksum": fd.FROZEN_CHECKSUM}}
    path = tmp_path / "f.json"
    path.write_text(json.dumps(good))
    assert load_first_run(path) == good
    for bad in ({**good, "git_dirty": True}, {**good, "mode": "quick"},
                {**good, "revision": {"round": 1}}):
        path.write_text(json.dumps(bad))
        with pytest.raises(RuntimeError):
            load_first_run(path)


# --- the checkpoint through fluidnet (review M5) -------------------------------------------------

@pytest.mark.skipif(not HAVE_DATA, reason="needs data/raw (Z.1 and FRED)")
def test_the_checkpoint_rolls_one_quarter_through_fluidnet_as_fit_models_simulates_it(real):
    import dataclasses

    import fluidnet
    from econostockes.discovery.fit_checkpoint import fluidnet_mapping
    from econostockes.discovery.fit_models import ModelSpec, fit_ladder, simulate
    from econostockes.discovery.forecast import ExogenousForecast, panel_until
    from econostockes.discovery.run_fit import model_settings

    panel, cs, s = real
    origin = "2005Q4"
    info = panel_until(panel, origin)
    t1 = panel.quarters.index(origin) + 1
    spec = ModelSpec("rt", ("net_fin_worth_gdp", "gross_saving_gdp"), ("pair_mass",),
                     select=False, edge_noise=True)
    fit = fit_ladder(info, gate.slice_contenders(cs, 0, len(info.quarters)), spec,
                     model_settings(s))
    assert fit.kappa and np.count_nonzero(fit.theta) and np.count_nonzero(fit.beta) == 2
    # noise off: zero temperature and a slack AR without shocks
    quiet = dataclasses.replace(fit, T0=0.0, gamma=np.zeros_like(fit.gamma),
                                slack={**fit.slack, "model": {**fit.slack["model"],
                                                              "cov": np.zeros((1, 1))}})
    S, g = np.asarray(panel.S, float)[t1], float(panel.g[t1])
    exog = ExogenousForecast(origin=origin, S=S[None, None], g=np.array([[g]]),
                             spread=np.array([[float(panel.spread[t1])]]), p=1, model="ar")
    J_fm = simulate(quiet, info, cs, exog, np.random.default_rng(0))[0, 0]
    slack = fit.slack["c"] + fit.slack["a"][0] * float(info.J[-1, N])
    assert abs(slack) > 0

    m = fluidnet_mapping(fit.parameters(), cs.stats.stds, cs.stats.means)
    w = np.asarray(fit.parameters()["weights"])
    cond = m["conductance"]["theta0"] * w
    for name, th in zip(m["conductance"]["names"], m["conductance"]["theta"]):
        cond = cond + th * np.where(np.eye(N, dtype=bool), 0.0, cs.standardized[name][t1])
    x_phi = np.stack([cs.standardized[k][t1] for k in m["x_phi"]["names"]], axis=-1)
    rho0 = np.asarray(info.rho[-1], float)
    stocks, inflows, _ = fluidnet.simulate_batch(
        rho0, (S + slack / N)[None], np.array([g]), cond[None], np.asarray(m["alpha"]),
        kappa=m["kappa"], x_phi=x_phi[None], beta=np.asarray(m["beta"]), tau=m["tau"],
        substeps=4, seed=0)
    assert np.allclose(inflows[0, 0] - slack / N, J_fm, rtol=1e-9, atol=1e-12)
    assert np.allclose(stocks[0, 0], (1 - g) * rho0 - J_fm + S, rtol=1e-9, atol=1e-12)

"""Task 10: the single-shot holdout (holdout, holdout_design, experiments.discovery.run_holdout).

Every test runs on synthetic panels or on copies of the committed frozen files; none reads a
real quarter after 2014Q4 (the panel loader is replaced wherever a run path is exercised).
"""

import dataclasses
import json
import shutil
import types

import numpy as np
import pytest
from econostockes.discovery import forecast
from econostockes.discovery import holdout as ho
from econostockes.discovery import holdout_design as hd
from econostockes.discovery import stage4_models as sm
from econostockes.discovery.contenders import ContenderSet, FitStandardization
from econostockes.discovery.fit_models import (
    NFW,
    ModelSpec,
    Settings,
    fit_ladder,
    simulate,
    slice_contenders,
)
from econostockes.discovery.nulls import random_walk_forecaster
from econostockes.discovery.panel import FIT_START, DiscoveryPanel, quarter_index, quarter_label
from econostockes.discovery.stage0_config import ROOT, finalise, write_json
from econostockes.discovery.summaries import summary_names
from econostockes.discovery.varx import fit_varx, varx_forecaster

N = 8
OFF = ~np.eye(N, dtype=bool)
T = 246
QUARTERS = [quarter_label(quarter_index(FIT_START) + k) for k in range(T)]
SETTINGS = Settings(l1_phi=0.05, l1_c=0.01, l1_T=0.05, mem_taus=(0.0, 0.5, 1.0, 2.0, 4.0, 8.0),
                    tau_max=8.0, exog_p=1)
FROZEN_FILES = [hd.CHECKPOINT, hd.FROZEN_CONFIG, "results/discovery/fit_roles.json",
                "results/discovery/stage4_m3_bank.npz",
                "results/discovery/abm_bank_500/abm_bank.npz"]
HAVE_FROZEN = all((ROOT / f).exists() for f in FROZEN_FILES)


def refuse(constant):
    raise ValueError(f"non-finite JSON value {constant}")


# --- a synthetic world --------------------------------------------------------------------------

def ar1(rng, shape, a, sd):
    x = np.empty(shape)
    x[0] = rng.normal(scale=sd, size=shape[1:])
    for t in range(1, shape[0]):
        x[t] = a * x[t - 1] + rng.normal(scale=sd * np.sqrt(1 - a * a), size=shape[1:])
    return x


def synthetic_panel(seed=0, quarters=QUARTERS):
    """J, S, g, spread with the exact continuity identity; history = target quarters."""
    rng = np.random.default_rng(seed)
    t = len(quarters)
    alpha = rng.normal(0, 0.01, N)
    J8 = alpha - alpha.mean() + ar1(rng, (t, N), 0.3, 0.01)
    S = 0.002 + ar1(rng, (t, N), 0.2, 0.01)
    g = 0.015 + ar1(rng, (t,), 0.5, 0.004)
    spread = 2.0 * np.exp(ar1(rng, (t,), 0.9, 0.3))
    rho = np.empty((t, N))
    prev = rng.normal(0, 0.5, N)
    rho_prev = np.empty((t, N))
    for k in range(t):
        rho_prev[k] = prev
        prev = (1 - g[k]) * prev - J8[k] + S[k]
        rho[k] = prev
    zeros, ones = np.zeros((t, N)), np.ones(t)
    return DiscoveryPanel(
        quarters=list(quarters), sectors=[f"s{i}" for i in range(N)], rho=rho,
        rho_prev=rho_prev, J=np.column_stack([J8, -J8.sum(axis=1)]), S=S, g=g, Y=ones,
        spread=spread, continuity_residual=zeros, history_quarters=list(quarters),
        fl_assets=zeros, fl_liabilities=zeros, fu_assets=zeros, fu_liabilities=zeros,
        gross_saving=zeros, gdp_history=ones, Y_history=ones, spread_history=spread)


def synthetic_contenders(panel, seed=1):
    rng = np.random.default_rng(seed)
    t = len(panel.quarters)
    nfw_mean, nfw_sd = float(panel.rho_prev.mean()), float(panel.rho_prev.std())
    inv = (1.0 / np.concatenate([[panel.spread[0]], panel.spread[:-1]]))[:, None, None] * OFF
    std = {NFW: (panel.rho_prev - nfw_mean) / nfw_sd,
           "gross_saving_gdp": ar1(rng, (t, N), 0.9, 1.0),
           "inv_spread": inv / inv[:, OFF].std(),
           "credit_growth_3y": ar1(rng, (t, N), 0.9, 1.0)}
    slots = {NFW: "phi", "gross_saving_gdp": "phi", "inv_spread": "c",
             "credit_growth_3y": "strain"}
    means = dict.fromkeys(std, 0.0)
    means[NFW] = nfw_mean
    stds = dict.fromkeys(std, 1.0)
    stds[NFW] = nfw_sd
    return ContenderSet(quarters=list(panel.quarters), standardized=std, raw=dict(std),
                        slots=slots, first_valid=dict.fromkeys(std, panel.quarters[0]),
                        stats=FitStandardization(means=means, stds=stds), weights=None)


def synthetic_frozen(panel, cs, *, roles=True):
    """A Frozen bundle built like the checkpoint's, on synthetic data."""
    specs = {"M1": ModelSpec("M1", (), (), select=False, edge_noise=True),
             "M2": ModelSpec("M2", (NFW,), (), select=False, edge_noise=True)}
    fits = {k: fit_ladder(panel, cs, s, SETTINGS) for k, s in specs.items()}
    rng = np.random.default_rng(5)
    particles = {}
    for name, fit in fits.items():
        kappa = name == "M2"
        names = sm.parameter_names(kappa)
        centre = np.concatenate([fit.alpha[:N - 1], [fit.kappa] if kappa else [],
                                 [fit.theta0, fit.T0]])
        theta = centre + rng.normal(0, 0.02, (30, len(centre))) * np.abs(centre)
        particles[name] = (names, theta, np.full(30, 1 / 30))
    exog = sm.fit_exogenous(panel, p=1, model="ar")
    fit3 = fit_varx(panel, lags=(1, 2), ebic_gamma=1.0)
    bank3 = sm.build_varx_bank(fit3, panel, exog, n_rows=hd.QUICK["m3_rows"], seed=92000, T=T,
                               burn_in=20)
    J = np.asarray(panel.J[:, :N])
    role_fits = dict(fits)
    if roles:
        phi, c = ("gross_saving_gdp", NFW), ("inv_spread",)
        for spec in (ModelSpec("rung1", phi, c), ModelSpec("rung3_inertia", phi, c, refit=True,
                                                           inertia=True),
                     ModelSpec("rung2_memory", phi, c, refit=True, memory=True),
                     ModelSpec("rung4_forchheimer", phi, c, refit=True, drag="forchheimer")):
            role_fits[spec.name] = fit_ladder(panel, cs, spec, SETTINGS)
    return ho.Frozen(
        fit_panel=panel, cs_fit=cs, fits=fits, particles=particles, m3_fit=fit3,
        m3_bank_J=bank3["J"], m3_seed=92000,
        m4_J=np.random.default_rng(6).normal(0, 0.01, (hd.QUICK["m4_rows"], 300, N)), exog=exog,
        rw_cov=np.cov(np.diff(J, axis=0), rowvar=False),
        single=sm.fit_single_sector(J, (1, 2, 4, 8)), role_fits=role_fits,
        stage0b={"summary_weights": np.ones(len(summary_names())), "mmd_bandwidth": 5.0,
                 "mmd_quantile": 0.95, "log_score_shrinkage": 0.1, "predictive_draws": 40},
        seeds=dict(compare_predictive=95000, forecast=96000, references=97000, m3_bank=92000),
        n_paths=hd.QUICK["n_paths"], horizons=(1, 2, 4, 8), burn_in=20,
        dmdc={"delays": 5, "rank": 10})


@pytest.fixture(scope="module")
def world():
    panel = synthetic_panel()
    cs = synthetic_contenders(panel)
    return panel, cs, synthetic_frozen(panel, cs)


# --- the CLI and the input checks ---------------------------------------------------------------

def test_run_holdout_refuses_without_confirm_frozen(monkeypatch):
    from experiments.discovery import run_holdout

    called = []
    monkeypatch.setattr(ho, "run", lambda **kw: called.append(kw))
    with pytest.raises(SystemExit) as err:
        run_holdout.main([])
    assert err.value.code == 2 and not called


@pytest.fixture()
def frozen_copy(tmp_path):
    """The committed frozen files under tmp_path (large banks linked, the rest copied)."""
    for rel in FROZEN_FILES:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(".npz"):
            dst.symlink_to(ROOT / rel)
        else:
            shutil.copy(ROOT / rel, dst)
    return tmp_path


CLEAN = lambda root: {"git_sha": "0" * 40, "tracked_changes": [],
                      "untracked_in_guarded_dirs": [], "clean": True}


@pytest.mark.skipif(not HAVE_FROZEN, reason="needs the committed frozen files")
def test_the_committed_frozen_files_verify(frozen_copy):
    rec = ho.verify_inputs(root=frozen_copy, git=CLEAN)
    assert rec["ok"] and all(c["ok"] for c in rec["checks"].values())


def _replace(root, rel, mutate):
    path = root / rel
    data = (ROOT / rel).read_bytes()
    if path.is_symlink():
        path.unlink()
    path.write_bytes(mutate(data))


TAMPERS = {
    "checkpoint": lambda root: _replace(root, hd.CHECKPOINT, lambda b: b + b" "),
    "fit_roles": lambda root: _replace(root, "results/discovery/fit_roles.json",
                                       lambda b: b + b" "),
    "m3_bank": lambda root: _replace(root, "results/discovery/stage4_m3_bank.npz",
                                     lambda b: b[:-1] + bytes([b[-1] ^ 1])),
    "abm_bank": lambda root: _replace(root, "results/discovery/abm_bank_500/abm_bank.npz",
                                      lambda b: b[:-1] + bytes([b[-1] ^ 1])),
    "config_value": lambda root: _write_config(root, refinalise=False),
    "config_refinalised": lambda root: _write_config(root, refinalise=True),
}


def _write_config(root, *, refinalise):
    cfg = json.loads((ROOT / hd.FROZEN_CONFIG).read_text())
    cfg["thresholds"]["inclusion_threshold"] = 0.75
    write_json(root / hd.FROZEN_CONFIG, finalise(cfg) if refinalise else cfg)


@pytest.mark.skipif(not HAVE_FROZEN, reason="needs the committed frozen files")
@pytest.mark.parametrize("what", sorted(TAMPERS) + ["dirty_tree", "untracked_file"])
def test_the_run_refuses_a_changed_input_or_tree_before_reading_any_data(frozen_copy, what,
                                                                         monkeypatch):
    git = CLEAN
    if what == "dirty_tree":
        git = lambda root: {**CLEAN(root), "tracked_changes": [" M src/x.py"], "clean": False}
    elif what == "untracked_file":
        git = lambda root: {**CLEAN(root), "untracked_in_guarded_dirs": ["?? tests/x.py"],
                            "clean": False}
    else:
        TAMPERS[what](frozen_copy)

    def no_data(*a, **k):
        raise AssertionError("data loaded before the inputs were verified")

    monkeypatch.setattr(ho, "load_discovery_panel", no_data)
    monkeypatch.setattr(ho, "load_frozen", no_data)
    for rehearsal in (False, True):
        with pytest.raises(RuntimeError, match="refusing to run"):
            ho.run(rehearsal=rehearsal, root=frozen_copy, git=git, log=lambda m: None)


def test_the_real_run_refuses_when_the_holdout_was_already_scored(tmp_path, monkeypatch):
    out = tmp_path / hd.OUTPUT
    out.parent.mkdir(parents=True)
    out.write_text("{}")
    monkeypatch.setattr(ho, "verify_inputs", lambda **k: pytest.fail("verified"))
    with pytest.raises(RuntimeError, match="no second run"):
        ho.run(rehearsal=False, root=tmp_path, git=CLEAN, log=lambda m: None)


def test_the_git_state_sees_tracked_changes_and_untracked_guarded_files():
    state = ho.git_tree_state(ROOT)
    assert set(state) == {"git_sha", "tracked_changes", "untracked_in_guarded_dirs", "clean"}
    assert len(state["git_sha"]) == 40


# --- slices and origins -------------------------------------------------------------------------

def _pos(q):
    return quarter_index(q) - quarter_index(hd.WINDOW["first"])


def test_a_forecast_belongs_to_the_slice_of_its_target_quarter():
    assert ho.slice_of(_pos("2019Q4")) == ["full", "ex_covid"]
    assert ho.slice_of(_pos("2020Q1")) == ["full", "pandemic"]
    assert ho.slice_of(_pos("2021Q4")) == ["full", "pandemic"]
    assert ho.slice_of(_pos("2022Q1")) == ["full", "ex_covid"]
    assert ho.slice_of(_pos("2015Q1")) == ["full", "ex_covid"]
    assert ho.slice_of(_pos("2026Q3")) == ["full", "ex_covid"]
    assert sorted(hd.SLICES["ex_covid"] + hd.SLICES["pandemic"]) == list(hd.SLICES["full"])


def test_the_origins_rule_gives_the_expected_counts_for_47_quarters():
    labels = [quarter_label(quarter_index(FIT_START) + k)
              for k in range(quarter_index("2026Q3") - quarter_index(FIT_START) + 1)]
    fake = types.SimpleNamespace(quarters=labels)            # labels only, no data
    got = ho.origins_by_h(hd.WINDOW, fake, (1, 2, 4, 8))
    assert {h: len(v) for h, v in got.items()} == {1: 47, 2: 46, 4: 44, 8: 40}
    assert all(v[0] == "2014Q4" for v in got.values())
    assert {h: v[-1] for h, v in got.items()} == {1: "2026Q2", 2: "2026Q1", 4: "2025Q3",
                                                   8: "2024Q3"}
    for h, origins in got.items():
        targets = [_pos(quarter_label(quarter_index(o) + h)) for o in origins]
        n = {s: sum(s in ho.slice_of(p) for p in targets) for s in hd.SLICES}
        assert n == {"full": 47 - (h - 1), "ex_covid": 39 - (h - 1), "pandemic": 8}


def test_dm_is_null_with_a_reason_when_the_slice_is_too_short():
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=8), rng.normal(size=8)
    assert ho.dm_or_null(a, b, 8)["statistic"] is None and "Leybourne" in \
        ho.dm_or_null(a, b, 8)["reason"]
    assert ho.dm_or_null(a[:2], b[:2], 1)["reason"] == "fewer than 3 paired forecasts"
    ok = ho.dm_or_null(a, b, 1)
    assert ok["statistic"] == forecast.diebold_mariano(a, b, horizon=1).statistic


# --- zero refit, the shared scoring code --------------------------------------------------------

def test_the_frozen_exogenous_forecast_equals_forecast_exogenous_at_a_fitted_origin(world):
    panel = world[0]
    info = forecast.panel_until(panel, "1990Q4")
    exog = sm.fit_exogenous(info, p=1, model="ar")
    a = ho.frozen_exogenous(info, exog, horizon=8, n_paths=20,
                            rng=np.random.default_rng([1, 2]), allow_holdout=False)
    b = forecast.forecast_exogenous(info, horizon=8, p=1, n_paths=20,
                                    rng=np.random.default_rng([1, 2]), model="ar")
    for k in ("S", "g", "spread"):
        assert np.allclose(getattr(a, k), getattr(b, k), rtol=1e-12, atol=1e-15)


def test_the_window_loop_reproduces_rolling_forecasts_on_common_origins(world):
    panel = world[0]
    fc = {"rw": random_walk_forecaster, "M3": varx_forecaster(lags=(1,), ebic_gamma=1.0)}
    window = dict(origin="2008Q4", first="2009Q1", last="2014Q4", n_quarters=24)
    exo = lambda info, **kw: forecast.forecast_exogenous(info, p=1, model="ar", **kw)
    rec = ho.rolling_window(panel, fc, window=window, horizons=(1, 2, 4, 8), n_paths=12,
                            seed=7, exogenous=exo, allow_holdout=False)
    common = [panel.quarters[t] for t in range(panel.quarters.index("2008Q4"),
                                               panel.quarters.index("2014Q4") - 8 + 1)]
    ref = forecast.rolling_forecasts(panel, fc, origins=common, exog_p=1, n_paths=12, seed=7)
    for tg in ("J", "rho"):
        for m in fc:
            for h in (1, 2, 4, 8):
                mine = [r for r in rec[tg][m][h] if r["origin"] in common]
                for loss in ("se", "crps"):
                    assert np.allclose([r[loss] for r in mine],
                                       ref.losses[tg][m][str(h)][loss], rtol=1e-12)


def test_scoring_a_synthetic_panel_refits_nothing_and_leaves_every_parameter_unchanged(
        world, monkeypatch):
    panel, cs, frozen = world
    info = forecast.panel_until(panel, hd.REHEARSAL["origin"])
    sims = ho.simulate_window(frozen, info, 47, allow_holdout=False, quick=True,
                              log=lambda m: None)
    before = ho.snapshot(frozen)
    params = {k: f.parameters() for k, f in frozen.role_fits.items()}

    def no_fit(*a, **k):
        raise AssertionError("a model was refitted during scoring")

    from econostockes.discovery import fit_models, varx

    for mod, name in ((fit_models, "fit_ladder"), (varx, "fit_varx"), (ho, "fit_ladder"),
                      (ho, "fit_varx"), (forecast, "_fit_exogenous"),
                      (forecast, "forecast_exogenous"), (sm, "fit_exogenous")):
        monkeypatch.setattr(mod, name, no_fit)
    out = ho.score(frozen, sims, panel, cs, hd.REHEARSAL, allow_holdout=False, quick=True,
                   log=lambda m: None)
    assert ho.snapshot(frozen) == before
    assert {k: f.parameters() for k, f in frozen.role_fits.items()} == params
    assert out["criterion_b"]["models"] == ["M1", "M2", "M3", "rw"]
    for sl in hd.SLICES:
        assert "M4" not in out["criterion_b"][sl]["crps"]["J"]


def test_the_one_step_path_matches_simulate_at_the_fit_end(world):
    panel, cs, frozen = world
    end = len(panel.quarters) - 1
    origin = panel.quarters[end - 1]
    info = forecast.panel_until(panel, origin)
    exog = ho.frozen_exogenous(info, frozen.exog, horizon=1, n_paths=1,
                               rng=np.random.default_rng(0), allow_holdout=False)
    for name, fit in frozen.role_fits.items():
        cut = forecast.panel_until(panel, origin)
        first = cs.quarters.index(fit.sample[0])
        sub = slice_contenders(cs, 0, end)
        refit = fit_ladder(cut, sub, fit.spec, SETTINGS)
        quiet = dataclasses.replace(refit, resid_cov_perp=np.zeros((N, N)),
                                    T0=0.0 if refit.T0 is not None else None,
                                    gamma=np.zeros_like(refit.gamma)
                                    if refit.gamma is not None else None)
        J = simulate(quiet, info, cs, exog, np.random.default_rng(1))[0, 0]
        mine = ho.deterministic_path(refit, cs, first, end + 1)[-1]
        perp = np.eye(N) - 1 / N
        assert np.allclose(mine @ perp, J @ perp, rtol=1e-10, atol=1e-14), name


def test_the_rehearsal_path_never_passes_allow_holdout_true(world, monkeypatch):
    panel, cs, frozen = world
    calls = []

    class Stop(Exception):
        pass

    def fake_loader(max_quarter="2014Q4", allow_holdout=False):
        calls.append((max_quarter, allow_holdout))
        raise Stop

    monkeypatch.setattr(ho, "load_discovery_panel", fake_loader)
    monkeypatch.setattr(ho, "verify_inputs", lambda **k: {"git": {"git_sha": "0" * 40}})
    monkeypatch.setattr(ho, "load_frozen", lambda **k: frozen)
    monkeypatch.setattr(ho, "simulate_window", lambda *a, **k: {"_seconds": 0.0})
    with pytest.raises(Stop):
        ho.run(rehearsal=True, root=ROOT, git=CLEAN, log=lambda m: None)
    assert calls == [("2014Q4", False)]


# --- the quick end-to-end -----------------------------------------------------------------------

def test_a_quick_synthetic_run_writes_a_schema_valid_file_without_nan(world, tmp_path):
    panel, cs, frozen = world
    info = forecast.panel_until(panel, hd.REHEARSAL["origin"])
    sims = ho.simulate_window(frozen, info, 47, allow_holdout=False, quick=True,
                              log=lambda m: None)
    out = ho.build_output(frozen, sims, panel, cs, hd.REHEARSAL, mode="quick",
                          allow_holdout=False, quick=True, checks={"before": {"ok": True}},
                          log=lambda m: None)
    path = tmp_path / "holdout_quick.json"
    write_json(path, out)
    got = json.loads(path.read_text(), parse_constant=refuse)
    assert got["non_finite_values"] == []
    for key in ("criterion_a", "criterion_b", "role_stability", "input_dsa", "summary",
                "owner_notes", "deviations", "design_version", "first_quarter", "last_quarter",
                "n_quarters", "started", "finished", "seconds", "checks", "slices"):
        assert key in got, key
    assert got["design_version"] == hd.DESIGN_VERSION and got["n_quarters"] == 47
    b = got["criterion_b"]
    for sl in hd.SLICES:
        for tg in ("J", "rho"):
            assert set(b[sl]["crps"][tg]) == {"M1", "M2", "M3", "rw"}
        assert set(b[sl]["diebold_mariano"]["J"]) == {f"{x}_vs_{y}" for x, y in hd.DM_PAIRS}
    assert b["full"]["n_forecasts"] == {"1": 47, "2": 46, "4": 44, "8": 40}
    assert b["pandemic"]["n_forecasts"] == {"1": 8, "2": 8, "4": 8, "8": 8}
    assert b["pandemic"]["diebold_mariano"]["J"]["M1_vs_M3"]["8"]["crps"]["reason"]
    a = got["criterion_a"]
    assert set(a["scores"]) == {"M1", "M2", "M3", "M4"}
    assert set(a["references"]) == {"rw", "single_sector"}
    assert a["m3_rows_reproduced"] == hd.QUICK["m3_rows"]
    for m in ("M1", "M2"):
        assert set(a["verdicts"][m]) == {"inside_envelope", "against", "passes"}
    assert set(got["role_stability"]["models"]) == set(frozen.role_fits)
    for rec in got["role_stability"]["models"].values():
        assert set(rec["slices"]) == set(hd.SLICES)
    assert abs(got["role_stability"]["models"]["M1"]["slices"]["full"]["r2"]) < 1e-9
    assert got["input_dsa"]["models"]["M4"]["with_input"] is None
    assert got["input_dsa"]["models"]["M1"]["with_input"]["procrustes_input_dsa"] >= 0
    assert set(got["summary"]["overall"]) == {"M1", "M2"}

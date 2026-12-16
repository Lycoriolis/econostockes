"""Task 9: Stage 0b on the Stage 4 models and the fit-window comparison (stage4, stage4_models).

Pure-logic tests use synthetic inputs. Tests on the real panel (data/raw needed) assert
structure, determinism and identities only, never a value of the real comparison.
"""

import json
import re
import subprocess
import sys

import numpy as np
import pytest
from econostockes.discovery import fit_design as fd
from econostockes.discovery import stage4_design as d4
from econostockes.discovery import stage4_models as sm
from econostockes.discovery.compare import BankModel
from econostockes.discovery.panel import RAW
from econostockes.discovery.stage0_config import (
    ROOT,
    fill_stage0b,
    stage0a_checksum,
    verify_checksum,
    write_json,
)

HAVE_DATA = (RAW / "z1").exists()
FROZEN = ROOT / fd.FROZEN_CONFIG
BANK = ROOT / d4.ABM_BANK
N, T = 8, 60
LATE = re.compile(r"\b(20(1[5-9]|[2-9]\d))(Q[1-4]|-\d\d)")


def toy_exogenous(seed=0) -> sm.Exogenous:
    """S, g, log spread as AR(1)s with means (small, 0.015, 0) and S shocks correlated."""
    rng = np.random.default_rng(seed)
    mean = np.concatenate([rng.normal(0, 1e-3, N), [0.015], [0.0]])
    a = np.concatenate([np.full(N, 0.2), [0.5], [0.9]])
    cov = np.diag(np.concatenate([np.full(N, 1e-4), [1e-5], [0.01]]))
    cov[:N, :N] += 2e-5
    return sm.Exogenous(c=mean * (1 - a), A=np.diag(a)[None], cov=cov, model="ar", p=1)


def toy_simulator(with_kappa: bool, T=T) -> sm.FluidSimulator:
    return sm.FluidSimulator(names=sm.parameter_names(with_kappa), rho0=np.linspace(-1, 1, N),
                             weights=np.ones((N, N)) - np.eye(N), exogenous=toy_exogenous(),
                             slack_c=0.005, slack_a=np.array([0.2]), slack_sigma=0.02, T=T,
                             burn_in=20)


def toy_theta(with_kappa: bool, n: int, rng) -> np.ndarray:
    a = rng.normal(0, 1, (n, N - 1))
    extra = [rng.normal(1.0, 0.2, (n, 1))] if with_kappa else []
    return np.hstack([a] + extra + [rng.uniform(5e-4, 1e-3, (n, 1)),
                                    rng.uniform(1e-3, 1e-2, (n, 1))])


def refuse(constant):
    raise ValueError(f"non-finite JSON value {constant}")


# --- the frozen config: Stage 0b filled, Stage 0a byte for byte -----------------------------------

@pytest.mark.skipif(not FROZEN.exists(), reason="frozen config not generated yet")
def test_filling_stage0b_leaves_the_stage0a_part_byte_for_byte_and_the_checksum_verifies(
        tmp_path):
    from econostockes.discovery.run_fit import load_frozen
    from econostockes.discovery.stage4 import pending_copy

    pending = pending_copy(json.loads(FROZEN.read_text()))
    assert pending["checksum"] == fd.FROZEN_CHECKSUM
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    write_json(before, pending)
    section = {**pending["stage0b"], "status": "filled", "summary_weights": [1.0, 2.0],
               "mmd_bandwidth": 3.0, "bank_adequacy": {"M4": {"adequate": True}}}
    filled = fill_stage0b(pending, section)
    write_json(after, filled)
    assert verify_checksum(filled) and filled["checksum"] != pending["checksum"]
    assert stage0a_checksum(filled) == fd.FROZEN_CHECKSUM
    assert list(filled) == list(pending)
    for key in pending:
        if key not in ("stage0b", "checksum"):
            assert json.dumps(filled[key]) == json.dumps(pending[key])
    # the file text outside the stage0b block and the checksum line is identical
    def outside(path):
        lines = path.read_text().splitlines()
        start = lines.index(' "stage0b": {')
        end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(' }'))
        return [ln for i, ln in enumerate(lines[:-2])
                if not start <= i <= end] + [lines[-1]]
    assert outside(before) == outside(after)
    assert load_frozen(after)["stage0b"]["status"] == "filled"     # Task 7's loader accepts it
    with pytest.raises(RuntimeError, match="already filled"):
        fill_stage0b(filled, section)
    # a changed Stage 0a value is caught even after re-finalising
    from econostockes.discovery.stage0_config import finalise
    tampered = json.loads(json.dumps(filled))
    tampered["thresholds"]["inclusion_threshold"] = 0.6
    with pytest.raises(RuntimeError, match="Stage 0a part"):
        stage0a_checksum(finalise(tampered))


# --- M1 / M2 simulators -------------------------------------------------------------------------

@pytest.mark.parametrize("with_kappa", [False, True])
def test_absorbing_theta0_into_alpha_kappa_and_temperature_is_exact(with_kappa):
    sim = toy_simulator(with_kappa)
    theta = toy_theta(with_kappa, 5, np.random.default_rng(1))
    a = sim(theta, np.random.default_rng(7))
    b = sim(theta, np.random.default_rng(7), direct=True)
    assert a.shape == (5, T, N)
    assert np.allclose(a, b, rtol=1e-10, atol=1e-14)
    assert np.array_equal(a, sim(theta, np.random.default_rng(7)))
    assert not np.allclose(a, sim(theta, np.random.default_rng(8)))


def test_the_slack_enters_as_an_equal_share_with_its_ar_moments():
    sim = toy_simulator(True, T=400)
    rng = np.random.default_rng(2)
    J = sim(toy_theta(True, 50, rng), rng)
    slack = -J.sum(axis=2)                    # fluidnet conserves: sector sum = -J_9
    mean, sd = 0.005 / 0.8, 0.02 / np.sqrt(1 - 0.04)
    assert abs(slack.mean() - mean) < 0.001
    assert abs(slack.std() / sd - 1) < 0.05
    lag1 = np.mean([np.corrcoef(s[1:], s[:-1])[0, 1] for s in slack])
    assert abs(lag1 - 0.2) < 0.05


def test_run_ar_starts_at_the_mean_and_has_the_stationary_moments():
    c, A, cov = np.array([1.0]), np.array([[[0.5]]]), np.array([[1.0]])
    z = sm.run_ar(c, A, cov, 2000, 50, np.random.default_rng(3), burn_in=30)[..., 0]
    assert abs(z.mean() - 2.0) < 0.05 and abs(z.var() - 1 / 0.75) < 0.05


# --- the references -----------------------------------------------------------------------------

def test_the_single_sector_null_has_no_cross_sector_coupling_and_the_rw_simulates_every_row():
    rng = np.random.default_rng(4)
    J = rng.normal(size=(200, N))
    fits = sm.fit_single_sector(J, (1, 2, 4, 8))
    assert len(fits) == N and all(f["p"] in (1, 2, 4, 8) for f in fits)
    paths = sm.single_sector_paths(fits, 300, 200, rng, burn_in=50)
    corr = np.corrcoef(paths[:, :, 0].ravel(), paths[:, :, 1].ravel())[0, 1]
    assert paths.shape == (300, 200, N) and abs(corr) < 0.02
    rw = sm.random_walk_paths(J, 7, rng)
    assert rw.shape == (7, 200, N) and not np.isclose(rw[:, 0], J[0]).all()


# --- the design ---------------------------------------------------------------------------------

def test_m4_never_enters_criterion_b_and_the_random_walk_enters_both_reference_tables():
    assert "M4" not in d4.CRITERION_B_MODELS
    assert set(d4.CRITERION_B_MODELS) == {"M1", "M2", "M3", "rw"}
    assert "rw" in d4.REFERENCES and "single_sector" in d4.REFERENCES
    assert d4.MODELS == ("M1", "M2", "M3", "M4")
    seeds = list(d4.SEEDS.values())
    assert len(set(seeds)) == len(seeds) and min(seeds) > 85000    # fresh: Tasks 1-8 used less


# --- real data: priors, the M3 bank, the M4 bank ------------------------------------------------

@pytest.fixture(scope="module")
def real():
    from econostockes.discovery import stage4

    cfg = stage4.pending_copy(json.loads(FROZEN.read_text()))
    return cfg


@pytest.fixture(scope="module")
def ctx(tmp_path_factory, real):
    from econostockes.discovery import stage4

    path = tmp_path_factory.mktemp("cfg") / "frozen_config.json"
    write_json(path, real)
    return stage4.prepare(config_path=path, status="pending", quick=True)


@pytest.mark.skipif(not HAVE_DATA or not FROZEN.exists(), reason="needs data/raw and the config")
def test_the_prior_centres_are_the_checkpoint_fits_and_the_bags_resample_quarters(ctx):
    for with_kappa in (False, True):
        design, J = sm.law_design(ctx.panel, ctx.contenders, with_kappa)
        sd = ctx.contenders.stats.stds[sm.NFW] if with_kappa else None
        full = sm.law_parameters(design, J, np.arange(len(J)), sd)
        want = ctx.fit_roles["checkpoint"]["M2" if with_kappa else "M1"]["parameters"]
        assert np.allclose(full["alpha"], want["alpha"], rtol=1e-8, atol=1e-12)
        assert np.isclose(full["theta0"], want["theta0"], rtol=1e-8)
        assert np.isclose(full["T0"], want["temperature"]["T0"], rtol=1e-8)
        if with_kappa:
            assert np.isclose(full["kappa"], want["kappa"], rtol=1e-8)
        prior, rec = sm.bootstrap_prior(ctx.panel, ctx.contenders, with_kappa=with_kappa,
                                        n_boot=3, block_len=21, width_se=2.0,
                                        positive=("theta0", "T0"),
                                        rng=np.random.default_rng(0))
        assert rec["names"] == list(sm.parameter_names(with_kappa))
        assert all(s > 0 for s in rec["bootstrap_se"])
        assert (prior.sample(200, np.random.default_rng(1))[:, -2:] >= 0).all()


@pytest.mark.skipif(not HAVE_DATA or not FROZEN.exists(), reason="needs data/raw and the config")
def test_m3_bank_rows_are_simulations_at_bootstrap_draws_of_the_matched_varx(ctx):
    from econostockes.discovery.stage4 import matched_varx_choice
    from econostockes.discovery.varx import fit_varx

    choice = matched_varx_choice(ctx)
    assert choice["varx"] == ctx.fit_roles["matched_varx"]["by_model"]["rung1"]["varx"]
    fit = fit_varx(ctx.panel, lags=tuple(choice["lags"]), ebic_gamma=choice["ebic_gamma"])
    exog = sm.fit_exogenous(ctx.panel, p=1, model="ar")
    kw = dict(T=d4.N_QUARTERS, burn_in=d4.BURN_IN)
    bank = sm.build_varx_bank(fit, ctx.panel, exog, n_rows=3, seed=5, **kw)
    assert bank["J"].shape == (3, d4.N_QUARTERS, N) and bank["summaries"].shape == (3, 42)
    again = sm.build_varx_bank(fit, ctx.panel, exog, n_rows=4, seed=5, **kw)
    assert np.array_equal(again["J"][:3], bank["J"])               # enlarging keeps the rows
    other = sm.build_varx_bank(fit, ctx.panel, exog, n_rows=3, seed=6, **kw)
    assert not np.allclose(other["J"], bank["J"])
    # row r is: draw r's residual-bootstrap refit, then one simulation at it
    resid, m = sm.varx_residuals(fit, ctx.panel)
    assert m == max(fit.lags) and np.allclose(resid.mean(axis=0), 0, atol=1e-15)
    r = bank["draws"][1]["draw"]
    rng = np.random.default_rng([5, r])
    star = sm.bootstrap_refit(fit, ctx.panel, resid, m, rng)
    assert star.lags == fit.lags and star.ebic_gamma == fit.ebic_gamma
    assert star.p != fit.p or not np.allclose(star.A, fit.A)
    assert np.array_equal(sm.varx_simulate(star, exog, 1, d4.N_QUARTERS, rng, d4.BURN_IN)[0],
                          bank["J"][1])


@pytest.mark.skipif(not BANK.exists(), reason="needs the Task 8 bank")
def test_bank_truths_are_held_out_runs_never_bank_rows():
    from econostockes.discovery.stage0_choice import _observe

    m4 = sm.load_abm_bank(BANK, n_rows=30, n_heldout=3)
    for h in m4["J_heldout"]:
        assert not any(np.allclose(h, row) for row in m4["J"])
    bank = BankModel("M4", m4["summaries"])
    rng = np.random.default_rng(0)
    for _ in range(5):
        label, obs = _observe(bank, rng, m4["J_heldout"])
        assert any(np.array_equal(obs, h) for h in m4["J_heldout"])
        assert not any(np.array_equal(obs, row) for row in m4["J"])


# --- end to end ---------------------------------------------------------------------------------

@pytest.mark.slow
@pytest.mark.skipif(not HAVE_DATA or not FROZEN.exists() or not BANK.exists(),
                    reason="needs data/raw, the frozen config and the bank")
def test_a_quick_run_fills_stage0b_and_writes_the_comparison_and_the_checkpoint(tmp_path):
    from econostockes.discovery.stage4 import pending_copy

    subprocess.run([sys.executable, "-m", "experiments.discovery.stage4_compare", "--quick",
                    "--out", str(tmp_path)], cwd=ROOT, check=True, capture_output=True)
    cfg = json.loads((tmp_path / "frozen_config.json").read_text())
    assert verify_checksum(cfg) and stage0a_checksum(cfg) == fd.FROZEN_CHECKSUM
    pending = pending_copy(json.loads(FROZEN.read_text()))
    for key in pending:
        if key not in ("stage0b", "checksum"):
            assert json.dumps(cfg[key]) == json.dumps(pending[key])
    s0b = cfg["stage0b"]
    assert s0b["status"] == "filled" and s0b["mode"] == "quick"
    for key in ("summary_weights", "mmd_bandwidth", "model_choice", "bank_adequacy", "stage4"):
        assert key in s0b
    assert set(s0b["model_choice"]["confusion"]) == set(d4.MODELS)
    assert set(s0b["bank_adequacy"]) == set(d4.BANKS)
    assert s0b["stage4"]["bank_rows"] == {"M3": d4.QUICK["bank_rows"],
                                          "M4": d4.QUICK["bank_rows"]}
    for name in ("stage4_abc_fit.json", "stage4_checkpoint.json"):
        text = (tmp_path / name).read_text()
        json.loads(text, parse_constant=refuse)             # no NaN / Infinity values
        assert not LATE.search(text)
    out = json.loads((tmp_path / "stage4_abc_fit.json").read_text())
    for key in ("git_sha", "git_dirty", "inputs", "models", "criterion_a", "criterion_b",
                "summary", "owner_notes", "non_finite_values", "null_reasons", "stage0b"):
        assert key in out
    assert out["last_quarter"] == d4.LAST_QUARTER and out["n_quarters"] == d4.N_QUARTERS
    a, b = out["criterion_a"], out["criterion_b"]
    assert set(a["model_probabilities"]) == set(d4.MODELS)
    assert abs(sum(a["model_probabilities"].values()) - 1) < 1e-9
    assert set(a["scores"]) == set(d4.MODELS) and set(a["references"]) == set(d4.REFERENCES)
    assert all("bank_hits" in g for g in a["generations"])
    assert b["models"] == list(d4.CRITERION_B_MODELS) and "M4" not in b["crps"]["J"]
    assert set(b["crps"]) == {"J", "rho"}
    assert {n["id"] for n in out["owner_notes"]} >= {"R33", "R34", "in_sample", "stage0a",
                                                     "bank_eps_cap", "T8_burn_in", "hygiene"}
    chk = json.loads((tmp_path / "stage4_checkpoint.json").read_text())
    assert chk["last_quarter"] == d4.LAST_QUARTER
    for key in ("M1", "M2", "M3", "M4", "rw", "single_sector"):
        assert key in chk["models"]
    for key in ("fit_roles", "abm_bank", "frozen_config", "m3_bank"):
        assert chk["inputs"][key]
    assert chk["models"]["M1"]["abc_posterior"]["theta"] is not None

"""Stage 0 gate: the frozen config's schema, checksum and holdout hygiene; a --quick run end to
end; the Stage 0b procedure on a toy bank; the pieces Stage 0 is built from (real-structure
synthetic worlds, Politis-White block length, the go/no-go rule); and the era tie-break fix of
`identify_roles` (an era in which no slot carries any effect has no winner).
"""

import copy
import json
import pathlib
import re

import numpy as np
import pytest
from econostockes.discovery import stage0_design as design
from econostockes.discovery.contenders import ContenderSet, FitStandardization
from econostockes.discovery.fit import ContenderEvidence, RungFit, identify_roles
from econostockes.discovery.nulls import DETRENDS
from econostockes.discovery.panel import RAW, DiscoveryPanel, quarter_index, quarter_label
from econostockes.discovery.stage0_config import checksum, finalise, holdout_mentions, verify_checksum
from econostockes.discovery.stage0_cv import politis_white_block_length
from econostockes.discovery.stage0_worlds import RealStructure, go_no_go, synthetic_world

ROOT = pathlib.Path(__file__).resolve().parents[2]
FROZEN = ROOT / "results" / "discovery" / "frozen_config.json"
N = 8
OFF = ~np.eye(N, dtype=bool)
CONTENDERS = ("gross_saving_gdp", "net_fin_worth_gdp", "leverage_ratio", "val_return_4q_lag",
              "inv_spread", "pair_mass", "gravity", "gross_turnover_vol", "val_return_4q_vol",
              "credit_growth_3y")
HAVE_DATA = (RAW / "z1").exists()


# --- the frozen config's schema -----------------------------------------------------------------

def assert_valid_config(cfg: dict) -> None:
    for key in ("config_version", "git_sha", "git_dirty", "checksum", "fit_window", "eras",
                "holdout", "standardisation", "thresholds", "cv", "go_no_go", "stage0a",
                "stage0b", "pre_declared", "post_hoc_changes", "replicate_reductions"):
        assert key in cfg, key
    assert re.fullmatch(r"[0-9a-f]{40}", cfg["git_sha"])
    assert verify_checksum(cfg)
    assert holdout_mentions(cfg) == []
    assert cfg["fit_window"] == {"start": "1953Q3", "end": "2014Q4", "n_quarters": 246}
    hold = cfg["holdout"]
    assert hold["declaration_only"] is True
    assert (hold["start"], hold["end"], hold["n_quarters"]) == ("2015Q1", "2026Q3", 47)
    assert set(hold) == {"declaration_only", "start", "end", "n_quarters"}

    std = cfg["standardisation"]
    assert set(std["means"]) == set(std["stds"]) == set(CONTENDERS)
    assert all(np.isfinite(v) and v > 0 for v in std["stds"].values())
    assert std["window"] == ["1953Q3", "2014Q4"]

    th = cfg["thresholds"]
    s0a = cfg["stage0a"]
    # thresholds calibrated on the synthetic sweeps are null only when those could not run
    # (stopped at no-go, or no SNR of the grid feasible) and are then listed as such
    for key in th["not_calibrated"]:
        assert th[key] is None, key
    if th["not_calibrated"]:
        assert s0a["status"] != "run" or not s0a["feasible_snrs"]
    if th["inclusion_threshold"] is not None:
        assert 0 < th["inclusion_threshold"] < 1
    if th["min_gain"] is not None:
        assert np.isfinite(th["min_gain"]) and th["min_gain"] >= 0
    assert 0 < th["winner_share"] < 1
    assert th["n_bags"] >= 1 and th["block_len"] >= 1
    assert th["n_surrogates"] >= 19 and 0 < th["surrogate_quantile"] < 1
    assert th["detrend"] in DETRENDS
    assert th["era_t_threshold"] == 1.96 and th["era_t_disclosure"]
    assert th["l1_phi"] > 0 and th["l1_c"] > 0 and th["l1_T"] > 0
    assert 0 < th["rung3_alpha"] < 1 and 0 < th["rung4_alpha"] < 1
    assert th["rung2_folds"] >= 2

    cv = cfg["cv"]
    assert cv["rung1"]["chosen"]["l1_phi"] > 0 and cv["rung1"]["chosen"]["l1_c"] > 0
    assert cv["block_length"]["block_len"] >= 1
    assert cv["varx"]["chosen"]["ebic_gamma"] > 0
    assert all(int(p) >= 1 for p in cv["varx"]["chosen"]["lags"])
    assert cv["exogenous"]["p"] >= 1
    d, r = cv["dmdc"]["chosen"]["delays"], cv["dmdc"]["chosen"]["rank"]
    assert d >= 1 and (r is None or 1 <= r < 7 * d)

    gate = cfg["go_no_go"]
    assert gate["verdict"] in ("go", "no-go")
    assert gate["margin"] > 0 and gate["effect_size_snr"] > 0

    assert s0a["status"] in ("run", "stopped at no-go")
    assert (s0a["status"] == "stopped at no-go") == (gate["verdict"] == "no-go"
                                                     and not cfg["continued_after_no_go"])
    if s0a["status"] == "run":
        for key in ("rung1", "rung2", "rung3_tau_floor", "temperature", "model_choice"):
            assert key in s0a, key
        assert "mmd_power" in s0a["model_choice"]

    s0b = cfg["stage0b"]
    assert s0b["status"] in ("pending", "filled")
    assert s0b["procedure"] == "econostockes.discovery.stage0b.run_stage0b"
    assert s0b["settings"]["max_simulations"] > 0
    if s0b["status"] == "filled":
        assert all(w >= 0 for w in s0b["summary_weights"])
        assert s0b["mmd_bandwidth"] > 0
    assert isinstance(cfg["post_hoc_changes"], list)
    json.dumps(cfg, allow_nan=False)


@pytest.mark.skipif(not FROZEN.exists(), reason="frozen config not generated yet")
def test_the_committed_frozen_config_passes_the_gate():
    cfg = json.loads(FROZEN.read_text())
    assert_valid_config(cfg)
    assert cfg["mode"] == "full"


def test_checksum_covers_every_value_but_itself():
    cfg = finalise({"a": 1, "b": {"c": [1.5, "x"]}, "post_hoc_changes": []})
    assert cfg["checksum"].startswith("sha256:")
    assert verify_checksum(cfg)
    assert checksum(cfg) == cfg["checksum"]
    changed = copy.deepcopy(cfg)
    changed["b"]["c"][0] = 1.5000001
    assert not verify_checksum(changed)
    reordered = dict(reversed(list(cfg.items())))
    assert verify_checksum(reordered)


def test_holdout_scan_flags_late_quarters_and_dates_outside_the_declaration():
    cfg = {"a": "2014Q4", "b": ["window 1990Q1-2015Q1"], "c": {"2016Q3": 1},
           "d": "made 2019-05-02", "e": 2020, "f": "seed a2017b",
           "holdout": {"start": "2015Q1", "end": "2026Q3"}}
    assert holdout_mentions(cfg) == ["b[0]", "c.2016Q3", "d"]


# --- the pieces ---------------------------------------------------------------------------------

def test_go_no_go_compares_the_effect_size_signal_with_the_per_sector_discrepancy():
    go = go_no_go(var_J=1.0, var_discrepancy=0.8, effect_size_snr=0.25)
    assert go["verdict"] == "go"
    assert go["signal_var"] == pytest.approx(0.2)
    assert go["discrepancy_var_per_sector"] == pytest.approx(0.1)
    assert go["margin"] == pytest.approx(2.0)
    assert go["margin_whole_discrepancy"] == pytest.approx(0.25)
    assert go_no_go(var_J=1.0, var_discrepancy=2.0, effect_size_snr=0.25)["verdict"] == "no-go"


def ar1(rng, n, phi):
    x = np.empty(n)
    x[0] = rng.normal()
    for t in range(1, n):
        x[t] = phi * x[t - 1] + rng.normal() * np.sqrt(1 - phi**2)
    return x


def test_politis_white_block_length_grows_with_persistence():
    rng = np.random.default_rng(3)
    white = [politis_white_block_length(rng.normal(size=246)) for _ in range(5)]
    red = [politis_white_block_length(ar1(rng, 246, 0.9)) for _ in range(5)]
    print("PW white", np.round(white, 2), "AR(0.9)", np.round(red, 2))
    assert max(white) < 3
    assert min(red) > 8
    assert max(red) <= np.ceil(min(3 * np.sqrt(246), 246 / 3))


def fake_structure(seed=0, T=246, var_discrepancy=2e-6):
    """A real-structure stand-in built from random series (no Z.1 data needed)."""
    rng = np.random.default_rng(seed)
    quarters = [quarter_label(quarter_index("1953Q3") + k) for k in range(T)]
    zeros = np.zeros((T, N))
    S = rng.normal(scale=0.01, size=(T, N))
    g = 0.015 + rng.normal(scale=0.003, size=T)
    rho_prev = np.tile(rng.normal(size=N), (T, 1))
    J = np.column_stack([zeros, np.zeros(T)])
    panel = DiscoveryPanel(
        quarters=quarters, sectors=[f"s{i}" for i in range(N)], rho=rho_prev, rho_prev=rho_prev,
        J=J, S=S, g=g, Y=np.ones(T), spread=np.ones(T), continuity_residual=zeros,
        history_quarters=quarters, fl_assets=zeros, fl_liabilities=zeros, fu_assets=zeros,
        fu_liabilities=zeros, gross_saving=zeros, gdp_history=np.ones(T), Y_history=np.ones(T),
        spread_history=np.ones(T))
    node = lambda: np.cumsum(rng.normal(size=(T, N)), axis=0) / 10 + rng.normal(size=N)
    inv = np.exp(np.cumsum(rng.normal(scale=0.05, size=T)))[:, None, None] * OFF
    pair = rng.uniform(0.5, 2, size=(N, N))
    pair = (pair + pair.T)[None] * OFF * np.ones((T, 1, 1))
    std = {"gross_saving_gdp": node(), "net_fin_worth_gdp": rho_prev - rho_prev.mean(),
           "leverage_ratio": node(), "val_return_4q_lag": node(), "inv_spread": inv,
           "pair_mass": pair, "gravity": pair * inv, "gross_turnover_vol": np.abs(node()) + 0.5,
           "val_return_4q_vol": np.abs(node()) + 0.5, "credit_growth_3y": node()}
    std["gross_turnover_vol"][:2] = np.nan
    std["credit_growth_3y"][:10] = np.nan
    first = {k: quarters[2] if k == "gross_turnover_vol" else quarters[10]
             if k == "credit_growth_3y" else quarters[0] for k in std}
    slots = {**dict.fromkeys(design.PHI_NAMES, "phi"), **dict.fromkeys(design.C_NAMES, "c"),
             **dict.fromkeys(design.T_NAMES, "T"), "credit_growth_3y": "strain"}
    cs = ContenderSet(quarters=quarters, standardized=std, raw=dict(std), slots=slots,
                      first_valid=first,
                      stats=FitStandardization(means=dict.fromkeys(std, 0.0),
                                               stds=dict.fromkeys(std, 1.0)),
                      weights=OFF.astype(float))
    return RealStructure(panel=panel, contenders=cs, var_J=1e-5, var_discrepancy=var_discrepancy,
                         discrepancy_ar1=0.3, residual_ar1=0.4)


def test_synthetic_world_has_the_real_structure_and_the_requested_snr():
    st = fake_structure()
    world = synthetic_world(st, seed=5, snr=1.0)
    info, panel, cs = world.info, world.panel, world.contenders
    assert info["feasible"]
    assert info["signal_var"] == pytest.approx(st.var_J / 2, rel=1e-9)
    assert info["discrepancy_var_per_sector"] == pytest.approx(st.var_discrepancy / N)
    assert info["residual_var"] == pytest.approx(st.var_J / 2 - st.var_discrepancy / N)
    J8 = panel.J[:, :N]
    clean = world.truth["clean"]
    noise = J8 - clean
    realised = noise.var(axis=0).mean()
    print("noise var realised / target:", realised / info["noise_var"],
          "slack var / target:", panel.J[:, N].var() / st.var_discrepancy)
    assert 0.7 < realised / info["noise_var"] < 1.3
    assert 0.5 < panel.J[:, N].var() / st.var_discrepancy < 1.6
    np.testing.assert_allclose(panel.J.sum(axis=1), 0.0, atol=1e-15)
    resid = panel.rho - panel.rho_prev - (-J8 + panel.S - panel.g[:, None] * panel.rho_prev)
    assert np.abs(resid).max() < 1e-12
    np.testing.assert_array_equal(panel.rho_prev[0], st.panel.rho_prev[0])
    np.testing.assert_allclose(cs["net_fin_worth_gdp"], panel.rho_prev)
    assert cs.first_valid == st.contenders.first_valid
    again = synthetic_world(st, seed=5, snr=1.0)
    np.testing.assert_array_equal(again.panel.J, panel.J)


def test_an_snr_beyond_the_discrepancy_floor_is_flagged_infeasible():
    st = fake_structure(var_discrepancy=8 * 0.3e-5)          # per sector 0.3 V_J
    assert synthetic_world(st, seed=1, snr=2.0).info["feasible"] is True    # noise 0.33 V_J
    world = synthetic_world(st, seed=1, snr=4.0)                            # noise 0.2 V_J
    assert world.info["feasible"] is False
    assert world.info["residual_var"] == 0.0


# --- the era tie-break fix ----------------------------------------------------------------------

def evidence(name, slot, bag_effects, era_effects):
    return ContenderEvidence(
        name=name, slot=slot, coefficient=1.0, effect=float(np.mean(bag_effects)), inclusion=1.0,
        bag_coefficients=[1.0 if e > 0 else 0.0 for e in bag_effects], bag_effects=bag_effects,
        era_coefficients=[1.0] * len(era_effects), era_t=[3.0] * len(era_effects),
        era_effects=era_effects)


def one_fit(*evs):
    return RungFit(rung=1, sample=["1953Q3", "2014Q4"], n_quarters=246, eras=[], penalties={},
                   n_bags=4, block_len=8, alpha=[0.0] * N, baseline=1.0, kappa=None, r2=0.5,
                   flux_scale=1.0, weights=OFF.tolist(), contenders={e.name: e for e in evs})


def test_an_era_where_no_slot_carries_an_effect_has_no_winner():
    # phi wins every bag and eras 1 and 3; in era 2 both era effects are exactly 0. Before
    # the fix the era winner was picked by string order ("phi" > "c"), so x was identified.
    fits = [one_fit(evidence("x_phi", "phi", [0.3] * 4, [0.2, 0.0, 0.2]),
                    evidence("x_c", "c", [0.1] * 4, [0.1, 0.0, 0.1]))]
    roles = identify_roles(fits, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    var = roles["variables"]["x"]
    assert var["era_winners"] == ["phi", None, "phi"]
    assert var["verdict"] == "not identified"
    # an exact tie between slots at a positive effect has no winner either
    tie = [one_fit(evidence("x_phi", "phi", [0.3] * 4, [0.2, 0.1, 0.2]),
                   evidence("x_c", "c", [0.1] * 4, [0.1, 0.1, 0.1]))]
    tied = identify_roles(tie, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    assert tied["variables"]["x"]["era_winners"] == ["phi", None, "phi"]
    # a clear winner in every era is unchanged
    clear = [one_fit(evidence("x_phi", "phi", [0.3] * 4, [0.2, 0.3, 0.2]),
                     evidence("x_c", "c", [0.1] * 4, [0.1, 0.1, 0.1]))]
    ok = identify_roles(clear, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    assert ok["variables"]["x"]["verdict"] == "identified"


# --- end to end ---------------------------------------------------------------------------------

@pytest.mark.skipif(not HAVE_DATA, reason="needs data/raw (Z.1 and FRED)")
def test_a_quick_run_end_to_end_gives_a_config_that_passes_the_gate(tmp_path):
    from econostockes.discovery.stage0 import run_stage0

    quiet = lambda msg: None
    for go_on in (False, True):
        out = tmp_path / str(go_on)
        cfg = run_stage0(quick=True, workers=1, out_dir=out, log=quiet,
                         continue_after_no_go=go_on)
        written = json.loads((out / "frozen_config.json").read_text())
        assert written == cfg
        assert (out / "stage0_report.json").exists()
        assert cfg["mode"] == "quick" and cfg["continued_after_no_go"] is go_on
        assert cfg["stage0b"]["status"] == "pending"
        assert_valid_config(cfg)
    assert "model_choice" in cfg["stage0a"]


@pytest.mark.slow
def test_the_synthetic_sweeps_run_and_calibrate_on_a_feasible_structure():
    from econostockes.discovery.stage0 import _plan, synthetic_part

    cv = {"rung1": {"chosen": {"l1_phi": 0.05, "l1_c": 0.05}}, "block_length": {"block_len": 8}}
    out, raw = synthetic_part(fake_structure(), _plan(True), cv, 1, lambda msg: None)
    assert out["status"] == "run" and out["feasible_snrs"] == [1.0]
    assert out["rung1"]["inclusion_threshold"] in design.INCLUSION_CANDIDATES
    assert set(out["rung1"]["by_snr"]["1.0"]["mean_inclusion"]) == set(design.PHI_NAMES
                                                                      + design.C_NAMES)
    gain = out["rung2"]["min_gain_calibration"]["min_gain"]
    assert np.isfinite(gain) and gain >= 0
    assert set(out["rung2"]["evaluation"]) == {"null", "circulation", "memory"}
    assert set(out["rung3_tau_floor"]["table"]["1.0"]) == {"0.0", "1.5"}
    assert set(out["temperature"]["by_hot"]) == {"0.0", "0.8"}
    assert len(raw["rung1"]) == design.QUICK["rung1_seeds"]


def test_stage0b_procedure_fills_its_section_on_a_toy_bank():
    from econostockes.discovery.compare import BankModel
    from econostockes.discovery.stage0_models import M2, M3
    from econostockes.discovery.stage0b import run_stage0b
    from econostockes.discovery.summaries import flow_summaries

    rng = np.random.default_rng(9)
    runs = M3.simulate(M3.prior.sample(64, rng), rng)
    bank = BankModel("M4", flow_summaries(runs[:60]))
    out = run_stage0b([M2, M3, bank], {"M4": runs[60:]}, quick=True)
    assert out["status"] == "filled"
    assert len(out["summary_weights"]) == bank.summaries.shape[1]
    assert out["mmd_bandwidth"] > 0
    assert set(out["model_choice"]["confusion"]) == {"M2", "M3", "M4"}
    assert out["bank_adequacy"]["M4"]["adequate"] in (True, False)
    assert out["settings"]["max_simulations"] > 0
    json.dumps(out, allow_nan=False)

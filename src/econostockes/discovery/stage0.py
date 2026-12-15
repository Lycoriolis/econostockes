"""Stage 0a calibration: run every pre-declared part and write frozen_config.json (design §6
Stage 0; rulings R8, R35). Grids, seeds, replicate counts and rules: `stage0_design`.

Order: (B) the real fit-window cross-validation (penalties, block length, exogenous order,
VARX, DMDc), the check that the rung-1 fit ignores the slack's all-ones share, the grid edges,
and the real-structure constants (within-sector variance of J and of its 1-perp part, size and
autocorrelation of the slack, the 1-perp residuals the synthetic noise is bootstrapped from)
-> the go/no-go gates (gate_v1, independent sector errors, reported; the deciding gate, the
slack is a node) -> (A) the
synthetic sweeps on real-structure worlds at the frozen penalties and block length (rung 1 ->
inclusion threshold; rung 2 null -> min_gain -> rates; rung 3 -> tau_min(SNR); temperature) ->
the model-choice study (confusion of M1/M2/M3, MMD power). Stage 0b is written as "pending".
The holdout (2015Q1-2026Q3) is never loaded: the panel is loaded with allow_holdout=False.
"""

import pathlib
import time

import numpy as np

from econostockes.discovery import stage0_design as design
from econostockes.discovery.contenders import build_contender_tensors
from econostockes.discovery.fit import MEM_TAUS
from econostockes.discovery.panel import ERAS, FIT_END, FIT_START, load_discovery_panel
from econostockes.discovery.stage0_choice import calibration, run_tasks, study
from econostockes.discovery.stage0_config import (
    finalise,
    git_state,
    holdout_mentions,
    jsonable,
    write_json,
)
from econostockes.discovery.stage0_cv import (
    block_length,
    dmdc_cv,
    exogenous_order,
    grid_edges,
    ones_invariance,
    rolling_origins,
    rung1_cv,
    standardisation,
    varx_cv,
)
from econostockes.discovery.stage0_models import MODELS
from econostockes.discovery import stage0_power as power
from econostockes.discovery.stage0_worlds import (
    P_PROJ,
    RealStructure,
    gate_v2,
    go_no_go,
    lag1_autocorr,
    within_var,
)
from econostockes.discovery.stage0b import pending_section
from econostockes.discovery.summaries import SUMMARY_LAGS

HOLDOUT = {"declaration_only": True, "start": "2015Q1", "end": "2026Q3", "n_quarters": 47}


def _plan(quick: bool) -> dict:
    q = design.QUICK_GRIDS
    return {"snr": q["snr"] if quick else design.SNR_GRID,
            "tau": q["tau"] if quick else design.TAU_GRID,
            "rung2_snrs": q["rung2_snrs"] if quick else design.RUNG2_SNRS,
            "l1_phi_grid": q["l1_phi_grid"] if quick else design.L1_PHI_GRID,
            "l1_c_grid": q["l1_c_grid"] if quick else design.L1_C_GRID,
            "varx_lag_sets": q["varx_lag_sets"] if quick else design.VARX_LAG_SETS,
            "varx_gammas": q["varx_gammas"] if quick else design.VARX_GAMMAS,
            "varx_origin_step": q["varx_origin_step"] if quick else design.VARX_CV_ORIGIN_STEP,
            "varx_paths": q["varx_paths"] if quick else design.VARX_CV_PATHS,
            "dmdc_delays": q["dmdc_delays"] if quick else design.DMDC_DELAYS,
            "dmdc_ranks": q["dmdc_ranks"] if quick else design.DMDC_RANKS,
            "n_bags": q["n_bags"] if quick else design.N_BAGS,
            "rung2_eval_bags": q["rung2_eval_bags"] if quick else design.RUNG2_EVAL_BAGS,
            "pilot_per_model": q["pilot_per_model"] if quick else design.PILOT_PER_MODEL,
            "predictive_draws": q["predictive_draws"] if quick else design.PREDICTIVE_DRAWS,
            "abc": q["abc"] if quick else design.ABC_CANDIDATE,
            "replicates": design.QUICK if quick else design.FULL}


def real_part(plan: dict, log) -> tuple[dict, RealStructure, dict]:
    """(B): CV on the fit window and the real-structure constants."""
    t0 = time.perf_counter()
    panel = load_discovery_panel(FIT_END, allow_holdout=False)
    cs = build_contender_tensors(panel)
    log("CV of the rung-1 penalties")
    cv1, raw_residuals, residuals = rung1_cv(panel, cs, phi_grid=plan["l1_phi_grid"],
                                             c_grid=plan["l1_c_grid"], n_folds=design.CV_FOLDS)
    blocks = block_length(residuals)
    J8, slack = panel.J[:, :8], panel.J[:, 8]
    structure = RealStructure(panel=panel, contenders=cs, var_J=within_var(J8),
                              var_perp=within_var(J8 @ P_PROJ),
                              var_discrepancy=float(np.var(slack)),
                              discrepancy_ar1=lag1_autocorr(slack[:, None]),
                              residuals=residuals, block_len=blocks["block_len"],
                              residual_ar1=lag1_autocorr(residuals))
    exog = exogenous_order(panel, design.EXOG_P_GRID)
    log("VARX CV")
    origins = rolling_origins(panel, design.VARX_CV_ORIGIN_START, plan["varx_origin_step"],
                              max(design.FORECAST_HORIZONS))
    varx = varx_cv(panel, lag_sets=plan["varx_lag_sets"], gammas=plan["varx_gammas"],
                   exog_p=exog["p"], origins=origins, n_paths=plan["varx_paths"],
                   seed=design.SEEDS["varx_cv"])
    log("DMDc CV")
    dmdc = dmdc_cv(panel, delays=plan["dmdc_delays"], ranks=plan["dmdc_ranks"],
                   origin_start=design.DMDC_CV_ORIGIN_START)
    chosen = cv1["chosen"]
    cv = {"rung1": cv1,
          "block_length": {**blocks, "on": "1-perp residuals",
                           "residual_ar1": structure.residual_ar1,
                           "raw_residuals": {**block_length(raw_residuals),
                                             "residual_ar1": lag1_autocorr(raw_residuals)}},
          "ones_invariance": ones_invariance(panel, cs, l1_phi=chosen["l1_phi"],
                                             l1_c=chosen["l1_c"]),
          "exogenous": exog, "varx": varx, "dmdc": dmdc}
    cv["at_grid_edge"] = grid_edges(cv)
    cv["seconds"] = time.perf_counter() - t0
    real = {"var_J": structure.var_J, "var_perp": structure.var_perp,
            "var_discrepancy": structure.var_discrepancy,
            "slack_share_var_per_sector": structure.var_discrepancy / 64,
            "discrepancy_ar1": structure.discrepancy_ar1, "residual_ar1": structure.residual_ar1,
            "residual_within_var": within_var(residuals),
            "residual_share_of_var_perp": within_var(residuals) / structure.var_perp,
            "chosen_fit_empty": cv1["chosen_fit"]["empty"],
            "units": "J / Y_t (quarterly amounts / 4-quarter GDP); variances within sector, "
                     "pooled over the 8 sectors; discrepancy = slack J_9; var_perp = the same "
                     "for the 1-perp projection of J (= var_J - var_discrepancy / 64); "
                     "residual_share_of_var_perp = 1 when the chosen rung-1 fit is empty (the "
                     "residual is then P J itself)"}
    return cv, structure, real


def feasible_snrs(structure: RealStructure, snrs, discrepancy_perp_var: float = 0.0
                  ) -> tuple[list, list]:
    """SNRs whose 1-perp residual budget covers the discrepancy's 1-perp variance (0 when the
    slack is a node, so every SNR)."""
    ok = [s for s in snrs if structure.var_perp / (1 + s) >= discrepancy_perp_var]
    return ok, [s for s in snrs if s not in ok]


def synthetic_part(structure: RealStructure, plan: dict, cv: dict, workers: int, log) -> dict:
    """(A): the sweeps on real-structure worlds."""
    reps = plan["replicates"]
    l1_phi, l1_c = cv["rung1"]["chosen"]["l1_phi"], cv["rung1"]["chosen"]["l1_c"]
    b = cv["block_length"]["block_len"]
    snrs, infeasible = feasible_snrs(structure, plan["snr"])
    rung2_snrs = [s for s in plan["rung2_snrs"] if s in snrs]
    out, raw, seconds = {}, {}, {}

    def sweep(name, fn, tasks):
        log(f"{name}: {len(tasks)} units")
        t0 = time.perf_counter()
        res = run_tasks(fn, tasks, workers, initializer=power.init_worker,
                        initargs=(structure,))
        seconds[name] = time.perf_counter() - t0
        raw[name] = res
        log(f"{name}: {seconds[name]:.0f} s")
        return res

    runs = sweep("rung1", power.rung1_unit, [(s, k, l1_phi, l1_c, plan["n_bags"], b)
                                             for s in snrs for k in range(reps["rung1_seeds"])])
    out["rung1"] = power.summarise_rung1(runs, plan["snr"], infeasible)
    threshold = out["rung1"]["inclusion_threshold"]

    runs = sweep("rung2_calibration", power.rung2_calibration_unit,
                 [(s, k, b) for s in rung2_snrs for k in range(reps["rung2_calibration_seeds"])])
    calib = power.min_gain_from_null(runs)
    runs = [] if calib["min_gain"] is None else sweep(
        "rung2_evaluation", power.rung2_evaluation_unit,
        [(kind, s, k, calib["min_gain"], plan["rung2_eval_bags"], b, threshold)
         for kind in power.RUNG2_WORLDS for s in rung2_snrs
         for k in range(reps["rung2_evaluation_seeds"])])
    out["rung2"] = {"snrs": rung2_snrs, "min_gain_calibration": calib,
                    "evaluation": power.summarise_rung2(runs, rung2_snrs),
                    "planted": {"curl": design.PLANTED_CURL, "memory": design.PLANTED_MEMORY,
                                "mem_tau": design.PLANTED_MEM_TAU}}

    runs = sweep("rung3", power.rung3_unit, [(tau, s, k) for s in snrs for tau in plan["tau"]
                                             for k in range(reps["rung3_seeds"])])
    out["rung3_tau_floor"] = power.summarise_rung3(runs, plan["tau"], snrs)

    if design.TEMPERATURE_SNR in snrs:
        runs = sweep("temperature", power.temperature_unit,
                     [(hot, k, l1_phi, l1_c, l1_phi, plan["n_bags"], b)
                      for hot in design.TEMPERATURE_HOT for k in range(reps["temperature_seeds"])])
        out["temperature"] = power.summarise_temperature(runs, threshold)
    else:
        out["temperature"] = {"skipped": f"SNR {design.TEMPERATURE_SNR} infeasible"}
    out.update(seconds=seconds, status="run", feasible_snrs=snrs, infeasible_snrs=infeasible)
    return out, raw


def model_choice_part(plan: dict, workers: int, log) -> tuple[dict, list]:
    t0 = time.perf_counter()
    calib = calibration(MODELS, per_model=plan["pilot_per_model"],
                        seed=design.SEEDS["confusion_pilot"], mmd_quantile=design.MMD_QUANTILE,
                        shrinkage=design.LOG_SCORE_SHRINKAGE)
    log(f"model choice: {3 * plan['replicates']['confusion_seeds']} ABC runs")
    res = study(MODELS, seeds_per_truth=plan["replicates"]["confusion_seeds"],
                seed_bases=(design.SEEDS["confusion_world"], design.SEEDS["confusion_abc"],
                            design.SEEDS["confusion_predictive"]),
                settings=dict(plan["abc"]), calib=calib, draws=plan["predictive_draws"],
                workers=workers, log=log)
    summary = {k: v for k, v in res.items() if k != "runs"}
    summary.update(models={"M1": "Darcy + kappa rho + edge noise + inertia tau",
                           "M2": "Darcy + kappa rho + edge noise (Task 5's M1)",
                           "M3": "VARX(1) (Task 5's M3)"},
                   settings=dict(plan["abc"]), n_pilot=calib["n_pilot"],
                   summary_weights=[float(w) for w in calib["weights"]],
                   mmd_bandwidth=float(calib["bandwidth"]), mmd_quantile=design.MMD_QUANTILE,
                   seconds=time.perf_counter() - t0,
                   mean_run_seconds=float(np.mean([r["seconds"] for r in res["runs"]])))
    return summary, res["runs"]


# Thresholds calibrated on the synthetic sweeps; None ("not calibrated") when Stage 0a stopped
# at no-go or no SNR of the grid was feasible.
SYNTHETIC_THRESHOLDS = ("inclusion_threshold", "min_gain", "tau_min_by_snr")


def thresholds(cv: dict, synthetic: dict, gate: dict) -> dict:
    rung1 = synthetic.get("rung1", {})
    rung2 = synthetic.get("rung2", {}).get("min_gain_calibration", {})
    floor = synthetic.get("rung3_tau_floor", {}).get("tau_min") or None
    out = {
        "inclusion_threshold": rung1.get("inclusion_threshold"),
        "inclusion_rule": "smallest of (0.8, 0.9, 0.95) with pooled null false-selection "
                          "rate <= 0.05 (stage0_design)",
        "winner_share": design.WINNER_SHARE,
        "min_gain": rung2.get("min_gain"),
        "n_bags": design.N_BAGS, "block_len": cv["block_length"]["block_len"],
        "n_surrogates": design.N_SURROGATES, "surrogate_quantile": design.SURROGATE_QUANTILE,
        "detrend": design.DETREND, "era_t_threshold": design.ERA_T_THRESHOLD,
        "era_t_disclosure": design.ERA_T_DISCLOSURE,
        "l1_phi": cv["rung1"]["chosen"]["l1_phi"], "l1_c": cv["rung1"]["chosen"]["l1_c"],
        "l1_T": cv["rung1"]["chosen"]["l1_phi"],
        "rung2_folds": design.RUNG2_FOLDS, "mem_taus": list(MEM_TAUS),
        "rung3_alpha": design.RUNG3_ALPHA, "rung4_alpha": design.RUNG4_ALPHA,
        "tau_max": design.TAU_MAX,
        "tau_min_by_snr": floor,
        "varx_lags": cv["varx"]["chosen"]["lags"],
        "varx_ebic_gamma": cv["varx"]["chosen"]["ebic_gamma"],
        "exog_model": design.EXOG_MODEL, "exog_p": cv["exogenous"]["p"],
        "forecast_horizons": list(design.FORECAST_HORIZONS),
        "forecast_paths": design.FORECAST_PATHS,
        "dmdc_delays": cv["dmdc"]["chosen"]["delays"], "dmdc_rank": cv["dmdc"]["chosen"]["rank"],
        "dmdc_inputs": cv["dmdc"]["inputs"], "iaaft_max_iter": design.IAAFT_MAX_ITER,
        "summary_lags": list(SUMMARY_LAGS),
        "snr_floor_effect_size": gate["effect_size_snr"], "snr_gate_verdict": gate["verdict"]}
    out["not_calibrated"] = [k for k in SYNTHETIC_THRESHOLDS if out[k] is None]
    return out


def pre_declared(plan: dict) -> dict:
    return {"module": "econostockes.discovery.stage0_design",
            "planted_law": {"active_phi": design.ACTIVE, "active_c": design.ACTIVE_C,
                            "baseline_share": design.BASELINE_SHARE, "nulls": list(design.NULLS),
                            "alpha_sd": design.ALPHA_SD},
            "grids": {"snr": list(plan["snr"]), "tau": list(plan["tau"]),
                      "rung2_snrs": list(plan["rung2_snrs"]),
                      "l1_phi": list(plan["l1_phi_grid"]), "l1_c": list(plan["l1_c_grid"]),
                      "inclusion": list(design.INCLUSION_GRID),
                      "varx_lag_sets": [list(x) for x in plan["varx_lag_sets"]],
                      "varx_gammas": list(plan["varx_gammas"]),
                      "exog_p": list(design.EXOG_P_GRID),
                      "dmdc_delays": list(plan["dmdc_delays"]),
                      "dmdc_ranks": list(plan["dmdc_ranks"])},
            "seeds": dict(design.SEEDS), "replicates": dict(plan["replicates"]),
            "n_bags_synthetic": plan["n_bags"], "abc": dict(plan["abc"]),
            "pilot_per_model": plan["pilot_per_model"],
            "predictive_draws": plan["predictive_draws"],
            "residual_noise": design.RESIDUAL_NOISE,
            "effect_size_snr": design.EFFECT_SIZE_SNR, "target_power": design.TARGET_POWER,
            "min_gain_quantile": design.MIN_GAIN_QUANTILE}


def run_stage0(*, quick: bool, workers: int = 1, out_dir: pathlib.Path, log=print,
               continue_after_no_go: bool = False) -> dict:
    """Run Stage 0a and write frozen_config.json and stage0_report.json into out_dir.

    On a "no-go" gate the run records the verdict and stops after the real fit-window part
    (ruling R8: record no-go and stop, never adjust the effect size); the synthetic sweeps and
    the model-choice study then run only with `continue_after_no_go`.
    """
    started = time.perf_counter()
    sha, dirty = git_state()
    plan = _plan(quick)
    cv, structure, real = real_part(plan, log)
    gate1 = go_no_go(var_J=structure.var_J, var_discrepancy=structure.var_discrepancy,
                     effect_size_snr=design.EFFECT_SIZE_SNR)
    gate = gate_v2(var_perp=structure.var_perp, effect_size_snr=design.EFFECT_SIZE_SNR)
    log(f"gate_v1 (independent sector errors, reported): {gate1['verdict']} "
        f"(margin {gate1['margin']:.3f}); go/no-go (slack is a node): {gate['verdict']}")
    if gate["verdict"] == "no-go" and not continue_after_no_go:
        snrs, infeasible = feasible_snrs(structure, plan["snr"])
        synthetic, raw, choice_runs = {
            "status": "stopped at no-go",
            "reason": "the go/no-go gate failed; ruling R8: record no-go and stop",
            "feasible_snrs": snrs, "infeasible_snrs": infeasible}, {}, []
        log("stopped at no-go: synthetic sweeps and model-choice study not run")
    else:
        synthetic, raw = synthetic_part(structure, plan, cv, workers, log)
        choice, choice_runs = model_choice_part(plan, workers, log)
        synthetic["model_choice"] = choice
    cfg = {"config_version": design.CONFIG_VERSION, "mode": "quick" if quick else "full",
           "git_sha": sha, "git_dirty": dirty, "continued_after_no_go": continue_after_no_go,
           "fit_window": {"start": FIT_START, "end": FIT_END,
                          "n_quarters": len(structure.panel.quarters)},
           "eras": [list(e) for e in ERAS], "holdout": dict(HOLDOUT),
           "standardisation": standardisation(structure.contenders), "real_structure": real,
           "thresholds": thresholds(cv, synthetic, gate), "cv": cv, "go_no_go": gate,
           "gate_v1": gate1,
           "stage0a": synthetic, "stage0b": pending_section(), "pre_declared": pre_declared(plan),
           "replicate_reductions": list(design.REPLICATE_REDUCTIONS),
           "post_hoc_changes": list(design.POST_HOC_CHANGES),
           "seconds": time.perf_counter() - started}
    non_finite: list[str] = []
    cfg = jsonable(cfg, non_finite)
    cfg["non_finite_values"] = non_finite
    cfg = finalise(cfg)
    late = holdout_mentions(cfg)
    if late:
        raise RuntimeError(f"holdout quarters in the config: {late}")
    write_json(out_dir / "frozen_config.json", cfg)
    write_json(out_dir / "stage0_report.json",
               jsonable({"config_checksum": cfg["checksum"], "synthetic_runs": raw,
                         "model_choice_runs": choice_runs}))
    log(f"Stage 0a done in {cfg['seconds']:.0f} s -> {out_dir}")
    return cfg

"""Stage 0a pilot: time one unit of each sweep and extrapolate the full run (no result is kept).

Each synthetic unit is timed on the real structure at SNR 1 and the mid tau of the grid. The
model-choice unit is one full ABC run per true model. The extrapolation divides by the number
of workers (the units are independent). The output records the git SHA and dirty state.
"""

import time

from econostockes.discovery import stage0_design as design
from econostockes.discovery import stage0_power as power
from econostockes.discovery.stage0 import _plan, feasible_snrs, real_part
from econostockes.discovery.stage0_choice import calibration, model_choice_run, seed_of
from econostockes.discovery.stage0_config import git_state
from econostockes.discovery.stage0_models import MODELS


def _timed(fn, task) -> float:
    t0 = time.perf_counter()
    fn(task)
    return time.perf_counter() - t0


def run_pilot(*, workers: int, log=print) -> dict:
    sha, dirty = git_state()
    plan = _plan(False)
    t0 = time.perf_counter()
    cv, structure, _ = real_part(plan, log)
    real_seconds = time.perf_counter() - t0
    power.init_worker(structure)
    l1_phi, l1_c = cv["rung1"]["chosen"]["l1_phi"], cv["rung1"]["chosen"]["l1_c"]
    b = structure.block_len
    reps, snr, tau = plan["replicates"], 1.0, 1.5
    unit = {
        "rung1": _timed(power.rung1_unit, (snr, 0, l1_phi, l1_c, plan["n_bags"], b)),
        "rung2_calibration": _timed(power.rung2_calibration_unit, (snr, 0, b)),
        "rung2_evaluation": _timed(power.rung2_evaluation_unit,
                                   ("memory", snr, 0, 0.01, plan["rung2_eval_bags"], b, 0.8)),
        "rung3": _timed(power.rung3_unit, (tau, snr, 0)),
        "temperature": _timed(power.temperature_unit,
                              (0.8, 0, l1_phi, l1_c, l1_phi, plan["n_bags"], b))}
    calib = calibration(MODELS, per_model=plan["pilot_per_model"],
                        seed=design.SEEDS["confusion_pilot"] + 1, mmd_quantile=design.MMD_QUANTILE,
                        shrinkage=design.LOG_SCORE_SHRINKAGE)
    choice = {}
    for m in MODELS:
        seeds = tuple(seed_of(base + 1, 0, 0) for base in (design.SEEDS["confusion_world"],
                                                           design.SEEDS["confusion_abc"],
                                                           design.SEEDS["confusion_predictive"]))
        task = (list(MODELS), m.name, None, seeds, dict(plan["abc"]), calib,
                plan["predictive_draws"])
        choice[m.name] = _timed(model_choice_run, task)
    unit["model_choice"] = sum(choice.values()) / len(choice)
    n_snr, n_r2 = len(design.SNR_GRID), len(design.RUNG2_SNRS)
    counts = {"rung1": n_snr * reps["rung1_seeds"],
              "rung2_calibration": n_r2 * reps["rung2_calibration_seeds"],
              "rung2_evaluation": 3 * n_r2 * reps["rung2_evaluation_seeds"],
              "rung3": n_snr * len(design.TAU_GRID) * reps["rung3_seeds"],
              "temperature": len(design.TEMPERATURE_HOT) * reps["temperature_seeds"],
              "model_choice": len(MODELS) * reps["confusion_seeds"]}
    hours = {k: counts[k] * unit[k] / workers / 3600 for k in counts}
    feasible, infeasible = feasible_snrs(structure, design.SNR_GRID)
    out = {"git_sha": sha, "git_dirty": dirty, "workers": workers,
           "real_part_seconds": real_seconds, "unit_seconds": unit,
           "model_choice_unit_by_truth": choice, "units": counts,
           "extrapolated_hours_all_snrs": hours,
           "extrapolated_total_hours_all_snrs": sum(hours.values()) + real_seconds / 3600,
           "feasible_snrs": feasible, "infeasible_snrs": infeasible}
    for k in counts:
        log(f"{k}: {unit[k]:.1f} s/unit x {counts[k]} units / {workers} workers = "
            f"{hours[k]:.2f} h")
    log(f"total (every SNR feasible): {out['extrapolated_total_hours_all_snrs']:.2f} h; "
        f"feasible SNRs on the real structure: {feasible}")
    return out

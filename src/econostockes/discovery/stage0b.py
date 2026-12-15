"""Stage 0b: the settings that need the agent bank, as a procedure declared before the bank exists.

Run once, unchanged, after Task 8 builds the M4 bank and before Task 9 compares models on real
data, on synthetic data and the bank only (never real J) (ruling R35). Inputs: the Stage 4
models (simulator models with their priors and bank models, as Task 9 defines them) and, for
every bank, held-out runs that are not among its rows (J arrays (m, T, 8)) to serve as that
bank's "true" worlds. Settings and seeds are `stage0_design.STAGE0B_*` / `SEEDS["stage0b_*"]`.
Steps:
1. pilot: PILOT_PER_MODEL prior-predictive runs of each simulator model plus every bank row;
   summary weights = scale_weights (1/MAD^2), MMD bandwidth = median heuristic on it;
2. model-choice study with STAGE0B_ABC (always a max_simulations budget; min_bank_hits refuses
   a generation in which a bank has too few rows within eps), STAGE0B_SEEDS_PER_TRUTH worlds per
   model as the truth: confusion matrix, P(true) > 0.8 rate, MMD power / size, log score;
3. bank adequacy per bank: adequate when its argmax rate as the truth is >= TARGET_POWER and
   fewer than half of all runs stopped on min_bank_hits. If a bank is not adequate the declared
   response is to enlarge it once to STAGE0B_BANK_ENLARGED rows and rerun this unchanged.
The returned dict is the "stage0b" section of frozen_config.json (status "filled"), with the
git SHA and dirty state of the code that filled it.
"""

from econostockes.discovery import stage0_design as design
from econostockes.discovery.compare import BankModel
from econostockes.discovery.stage0_choice import calibration, study
from econostockes.discovery.stage0_config import git_state


def _settings(quick: bool) -> dict:
    if not quick:
        return dict(design.STAGE0B_ABC)
    return {**design.QUICK_GRIDS["abc"], "min_bank_hits": 2}


def pending_section() -> dict:
    """The "stage0b" block written by Stage 0a: the procedure, its settings and seeds."""
    return {"status": "pending", "procedure": "econostockes.discovery.stage0b.run_stage0b",
            "runs_after": "Task 8 (agent bank) and before Task 9 touches real data",
            "data": "synthetic worlds and the bank only, never real J",
            "settings": dict(design.STAGE0B_ABC),
            "pilot_per_model": design.PILOT_PER_MODEL,
            "seeds_per_truth": design.STAGE0B_SEEDS_PER_TRUTH,
            "mmd_quantile": design.MMD_QUANTILE, "log_score_shrinkage": design.LOG_SCORE_SHRINKAGE,
            "predictive_draws": design.PREDICTIVE_DRAWS,
            "seeds": {k: v for k, v in design.SEEDS.items() if k.startswith("stage0b")},
            "bank_adequacy_rule": {"argmax_rate_at_least": design.TARGET_POWER,
                                   "min_bank_hits_stops_below": 0.5,
                                   "response": f"enlarge to {design.STAGE0B_BANK_ENLARGED} rows "
                                               "once and rerun unchanged"},
            "to_fill": ["summary_weights", "mmd_bandwidth", "model_choice", "bank_adequacy"]}


def run_stage0b(models, bank_heldout: dict, *, quick: bool = False, workers: int = 1,
                log=None) -> dict:
    """Run the procedure (module docstring); returns the filled "stage0b" section."""
    for m in models:
        if isinstance(m, BankModel) and m.name not in bank_heldout:
            raise ValueError(f"bank {m.name} needs held-out runs (not bank rows)")
    sha, dirty = git_state()
    settings = _settings(quick)
    per_model = design.QUICK_GRIDS["pilot_per_model"] if quick else design.PILOT_PER_MODEL
    draws = design.QUICK_GRIDS["predictive_draws"] if quick else design.PREDICTIVE_DRAWS
    seeds_per_truth = 1 if quick else design.STAGE0B_SEEDS_PER_TRUTH
    calib = calibration(models, per_model=per_model, seed=design.SEEDS["stage0b_pilot"],
                        mmd_quantile=design.MMD_QUANTILE, shrinkage=design.LOG_SCORE_SHRINKAGE)
    result = study(models, seeds_per_truth=seeds_per_truth,
                   seed_bases=(design.SEEDS["stage0b_world"], design.SEEDS["stage0b_abc"],
                               design.SEEDS["stage0b_predictive"]),
                   settings=settings, calib=calib, draws=draws, heldout=bank_heldout,
                   workers=workers, log=log)
    runs = result["runs"]
    hit_stops = sum(r["stop_reason"] == "min_bank_hits" for r in runs) / len(runs)
    adequacy = {}
    for m in models:
        if isinstance(m, BankModel):
            rate = result["confusion"][m.name]["argmax_rate"][m.name]
            adequacy[m.name] = {"n_rows": int(len(m.summaries)), "argmax_rate_as_truth": rate,
                                "share_of_runs_stopped_on_min_bank_hits": hit_stops,
                                "adequate": bool(rate >= design.TARGET_POWER and hit_stops < 0.5)}
    section = pending_section()
    section.update(status="filled", settings=settings, mode="quick" if quick else "full",
                   git_sha=sha, git_dirty=dirty,
                   summary_weights=[float(w) for w in calib["weights"]],
                   mmd_bandwidth=float(calib["bandwidth"]), n_pilot=calib["n_pilot"],
                   models=[m.name for m in models],
                   model_choice={k: v for k, v in result.items() if k != "runs"},
                   bank_adequacy=adequacy)
    section["model_choice"]["runs"] = [{k: v for k, v in r.items() if k != "scores"}
                                       for r in runs]
    return section

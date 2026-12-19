"""Stage 19 single-shot holdout scoring and verdicts (plan Task 8, spec 7.2-7.4).

Zero refitting: every prediction comes from `fit.json` via `predict_from_dict`.
The real holdout is guarded by `--confirm-frozen`, pin verification before and after scoring,
an output-exists refusal, and an append-only attempt log written *before* the holdout panel
is loaded.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

import numpy as np

from econostockes.companies import models
from econostockes.companies.calibrate import ALPHA, load_frozen
from econostockes.companies.inference import clustered_dm
from econostockes.companies.panel import CompanyPanel
from econostockes.companies.run_fit import apply_industry_demean, predict_from_dict
from econostockes.discovery.holdout import sha256_file
from econostockes.discovery.stage0_config import git_state, jsonable, write_json

HOLDOUT_SETS = ("A", "B", "C")
SENSITIVITY_VARIANTS = (
    "no_loss_makers",
    "industry_demeaned_P",
    "identity_ok_only",
    "outcome_J",
    "outcome_dK",
)


def _score_models(model_map: dict, panel: CompanyPanel, mask: np.ndarray,
                  *, outcome: str = "I") -> dict:
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return {"n": 0, "n_companies": 0, "models": {}, "best_model": None,
                "reason": "no rows"}
    y = getattr(panel, outcome)[idx].astype(float)
    firm = panel.cik[idx]
    scores: dict[str, dict] = {}
    se_by_model: dict[str, np.ndarray] = {}
    for name, md in model_map.items():
        pred = predict_from_dict(md, panel, idx)
        err = y - pred
        se = err ** 2
        se_by_model[name] = se
        scores[name] = {
            "mse": float(np.mean(se)),
            "rmse": float(np.sqrt(np.mean(se))),
            "mae": float(np.mean(np.abs(err))),
            "n": int(idx.size),
        }
    best = min(scores, key=lambda k: scores[k]["mse"])
    out: dict = {
        "n": int(idx.size),
        "n_companies": int(np.unique(firm).size),
        "n_years": int(np.unique(panel.fy[idx]).size),
        "outcome": outcome,
        "models": scores,
        "best_model": best,
    }
    if np.unique(firm).size >= 2:
        if "darcy" in se_by_model and "base" in se_by_model:
            out["test3"] = clustered_dm(se_by_model["darcy"], se_by_model["base"], firm)
        if "cf_plus_darcy" in se_by_model and "cf" in se_by_model:
            out["test4"] = clustered_dm(se_by_model["cf_plus_darcy"], se_by_model["cf"], firm)
    else:
        out["dm_reason"] = "fewer than 2 companies"
    return out


def decide_verdict(frozen: dict, fit: dict, sets: dict) -> dict:
    """Apply spec 7.3 verdict rules using frozen power/alpha/c_min and fit/holdout tests."""
    alpha = float(frozen.get("alpha", ALPHA))
    vr = frozen["verdict_rules"]
    power = float(vr["power_at_c_min"])
    threshold = float(vr["power_threshold"])
    testable = bool(vr["testable"]) and (power >= threshold)
    c_min = float(frozen["c_min"])

    t1 = fit["test1"]
    t1_less = fit["test1_less"]
    t2 = fit["test2"]
    cf_c = float(fit["cf_plus_darcy_c_test"]["estimate"])

    t1_pass = (t1.get("p_value") is not None) and (float(t1["p_value"]) < alpha)
    t1_neg_pass = (
        (float(t1["estimate"]) < 0.0)
        and (t1_less.get("p_value") is not None)
        and (float(t1_less["p_value"]) < alpha)
    )
    t2_pass = float(t2["p_greater"]) < alpha
    t2_neg_pass = float(t2["p_less"]) < alpha

    t3_a = sets["A"].get("test3")
    t3_b = sets["B"].get("test3")
    t3_a_pass = (t3_a is not None) and (float(t3_a["p_value"]) < alpha)
    t3_b_pass = (t3_b is not None) and (float(t3_b["p_value"]) < alpha)
    t3_pass = t3_a_pass and t3_b_pass

    t4_a = sets["A"].get("test4")
    t4_b = sets["B"].get("test4")
    c_cf_pos = cf_c > 0.0
    t4_a_pass = (t4_a is not None) and (float(t4_a["p_value"]) < alpha) and c_cf_pos
    t4_b_pass = (t4_b is not None) and (float(t4_b["p_value"]) < alpha) and c_cf_pos
    t4_pass = t4_a_pass and t4_b_pass

    failed = [num for num, ok in (("1", t1_pass), ("2", t2_pass), ("3", t3_pass), ("4", t4_pass))
              if not ok]
    ci_hi = float(t1["ci95"][1])

    if t1_pass and t2_pass and t3_pass and t4_pass:
        verdict_if_testable = "present"
    elif t1_neg_pass and t2_neg_pass and t3_pass:
        verdict_if_testable = "reversed"
    elif testable and (ci_hi < c_min):
        verdict_if_testable = "absent"
    else:
        verdict_if_testable = f"fails test {', '.join(failed)}"

    verdict = verdict_if_testable if testable else "not testable"
    return {
        "verdict": verdict,
        "verdict_if_testable": verdict_if_testable,
        "testable": testable,
        "power_at_c_min": power,
        "power_threshold": threshold,
        "c_min": c_min,
        "alpha": alpha,
        "ci95_upper": ci_hi,
        "ci95_below_c_min": bool(ci_hi < c_min),
        "cf_plus_darcy_c_positive": c_cf_pos,
        "tests": {
            "test1": t1_pass,
            "test1_negative": t1_neg_pass,
            "test2": t2_pass,
            "test2_negative": t2_neg_pass,
            "test3_A": t3_a_pass,
            "test3_B": t3_b_pass,
            "test3": t3_pass,
            "test4_A": t4_a_pass,
            "test4_B": t4_b_pass,
            "test4": t4_pass,
        },
        "failed_tests": failed,
    }


def score_holdout(panel: CompanyPanel, frozen: dict, fit: dict) -> dict:
    """Zero-refit holdout scoring of fit.json models on sets A, B (verdict) and C (reported)."""
    if not panel.allow_holdout:
        raise RuntimeError("holdout scoring requires a panel loaded with allow_holdout=True")
    model_map = {name: fit["models"][name] for name in models.MODELS}
    sets: dict[str, dict] = {}
    for sname in HOLDOUT_SETS:
        mask = panel.common & (panel.holdout_set == sname)
        sets[sname] = _score_models(model_map, panel, mask, outcome="I")

    sens_out: dict[str, dict] = {}
    sens_fit = fit.get("sensitivity") or {}
    for vname in SENSITIVITY_VARIANTS:
        if vname not in sens_fit:
            continue
        bundle = sens_fit[vname]
        v_models = bundle["models"]
        v_panel = panel
        outcome = bundle.get("outcome", "I")
        extra = np.ones(len(panel), dtype=bool)
        if vname == "no_loss_makers":
            extra = panel.R_prev >= 0.0
        elif vname == "industry_demeaned_P":
            v_panel = apply_industry_demean(
                panel, bundle["medians_fy_sic2"], bundle["medians_fy"],
                float(bundle["overall_median"]),
            )
        elif vname == "identity_ok_only":
            extra = panel.identity_ok
        elif vname == "outcome_J":
            extra = np.isfinite(panel.J)
        elif vname == "outcome_dK":
            extra = np.isfinite(panel.dK)
        sens_out[vname] = {
            sname: _score_models(v_models, v_panel,
                                 v_panel.common & (v_panel.holdout_set == sname) & extra,
                                 outcome=outcome)
            for sname in ("A", "B")
        }

    return {
        "sets": sets,
        "verdict": decide_verdict(frozen, fit, sets),
        "best_model_A": sets["A"]["best_model"],
        "best_model_B": sets["B"]["best_model"],
        "best_model_C": sets["C"]["best_model"],
        "sensitivity": sens_out,
        "zero_refit": True,
    }


def _append_log(log_path: pathlib.Path, entry: dict) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
        fh.flush()


def _verify_pins(frozen_path: pathlib.Path, fit_path: pathlib.Path,
                 *, expected_fit_sha: str | None = None,
                 facts_path: pathlib.Path | None = None,
                 expected_facts_sha: str | None = None,
                 require_clean: bool = True) -> tuple[dict, dict, dict]:
    sha, dirty = git_state()
    if require_clean and dirty:
        raise RuntimeError("dirty git tree: commit or stash tracked changes before holdout")
    frozen = load_frozen(frozen_path)
    fit_sha = sha256_file(fit_path)
    if expected_fit_sha is not None and fit_sha != expected_fit_sha:
        raise RuntimeError(f"fit.json sha256 mismatch: {fit_sha} != {expected_fit_sha}")
    fit = json.loads(fit_path.read_text())
    if fit.get("frozen_checksum") != frozen["checksum"]:
        raise RuntimeError("fit.json frozen_checksum does not match frozen_rules.json")
    pins = {
        "git_sha": sha,
        "git_dirty": bool(dirty),
        "frozen_checksum": frozen["checksum"],
        "fit_sha256": fit_sha,
    }
    if facts_path is not None:
        fsha = sha256_file(facts_path)
        if expected_facts_sha is not None and fsha != expected_facts_sha:
            raise RuntimeError(f"facts.npz sha256 mismatch: {fsha} != {expected_facts_sha}")
        pins["facts_sha256"] = fsha
    return frozen, fit, pins


def run_single_shot(*, frozen_path: pathlib.Path, fit_path: pathlib.Path,
                    out_path: pathlib.Path, log_path: pathlib.Path,
                    loader, confirm_frozen: bool,
                    facts_path: pathlib.Path | None = None,
                    require_clean: bool = True) -> dict:
    """Execute the single-shot holdout with pin checks and pre-load attempt logging."""
    if not confirm_frozen:
        raise RuntimeError("refusing holdout run without --confirm-frozen")
    out_path = pathlib.Path(out_path)
    if out_path.exists():
        raise RuntimeError(f"{out_path} already exists: the holdout runs once")
    frozen, fit, pins_before = _verify_pins(
        pathlib.Path(frozen_path), pathlib.Path(fit_path),
        facts_path=pathlib.Path(facts_path) if facts_path is not None else None,
        require_clean=require_clean,
    )
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    _append_log(pathlib.Path(log_path), {
        "event": "attempt",
        "timestamp": now,
        "pins": pins_before,
        "out_path": str(out_path),
    })
    panel = loader()
    scored = score_holdout(panel, frozen, fit)
    _, _, pins_after = _verify_pins(
        pathlib.Path(frozen_path), pathlib.Path(fit_path),
        expected_fit_sha=pins_before["fit_sha256"],
        facts_path=pathlib.Path(facts_path) if facts_path is not None else None,
        expected_facts_sha=pins_before.get("facts_sha256"),
        require_clean=require_clean,
    )
    if pins_before != pins_after:
        raise RuntimeError("pins changed during holdout scoring")

    body = {
        "design_version": frozen["design_version"],
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "pins_before": pins_before,
        "pins_after": pins_after,
        **scored,
    }
    bad: list[str] = []
    clean = jsonable(body, bad)
    if bad:
        raise ValueError(f"non-finite values in holdout output at {bad}")
    write_json(out_path, clean)
    out_sha = sha256_file(out_path)
    _append_log(pathlib.Path(log_path), {
        "event": "complete",
        "timestamp": clean["generated_at"],
        "out_path": str(out_path),
        "output_sha256": out_sha,
        "verdict": clean["verdict"]["verdict"],
    })
    return clean

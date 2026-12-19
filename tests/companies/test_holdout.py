"""Stage 19 single-shot holdout tests (plan Task 8, spec 7.2-7.4)."""
from __future__ import annotations

import dataclasses
import json

import numpy as np
import pytest

from econostockes.companies import calibrate, design, holdout, models, run_fit
from experiments.companies import run_holdout as cli


def _setup_artifacts(tmp_path, *, power: float = 0.85, c_min: float = 0.05):
    frozen = calibrate.write_frozen(tmp_path / "frozen_rules.json", {
        "design_version": design.DESIGN_VERSION,
        "seeds": dict(design.SEEDS),
        "folds": design.N_FOLDS,
        "draws": 20,
        "alpha": 0.05,
        "c_min": c_min,
        "verdict_rules": {
            "power_at_c_min": power,
            "power_threshold": 0.8,
            "testable": bool(power >= 0.8),
        },
    })
    panel = _synth_panel(n_companies=60, seed=31)
    fit = run_fit.run_fit(panel, frozen, draws=20)
    fit_path = tmp_path / "fit.json"
    run_fit.write_fit(fit_path, fit)
    facts_path = tmp_path / "facts.npz"
    facts_path.write_bytes(b"facts-placeholder")
    return frozen, fit, fit_path, facts_path


def _synth_panel(n_companies: int = 60, seed: int = 31):
    base = calibrate.stand_in_panel(n_companies=n_companies, seed=seed, c=0.05)
    rng = np.random.default_rng(seed)
    n = len(base)
    return dataclasses.replace(
        base,
        sic=rng.choice([3571, 2834], size=n).astype(np.int32),
        J=rng.normal(0.0, 0.03, size=n),
        dK=rng.normal(0.02, 0.08, size=n),
        log_K_prev=rng.normal(18.0, 1.5, size=n),
        leverage_prev=rng.uniform(0.0, 0.5, size=n),
        cash_prev=rng.uniform(0.0, 0.3, size=n),
        sales_growth_prev=rng.normal(0.05, 0.1, size=n),
        identity_ok=np.ones(n, dtype=bool),
    )


def _unlocked_holdout_panel(seed: int = 41):
    p = _synth_panel(n_companies=90, seed=seed)
    hs = np.array(["A", "B", "C"][i % 3] for i in range(len(p)))
    return dataclasses.replace(p, holdout_set=hs, is_fit=np.zeros(len(p), dtype=bool),
                               allow_holdout=True)


def test_refuses_without_confirm_flag(tmp_path):
    _setup_artifacts(tmp_path)
    with pytest.raises(RuntimeError, match="confirm-frozen"):
        cli.main([])
    with pytest.raises(RuntimeError, match="confirm-frozen"):
        holdout.run_single_shot(
            frozen_path=tmp_path / "frozen_rules.json",
            fit_path=tmp_path / "fit.json",
            out_path=tmp_path / "holdout.json",
            log_path=tmp_path / "attempts.jsonl",
            facts_path=tmp_path / "facts.npz",
            confirm_frozen=False,
            loader=_unlocked_holdout_panel,
            require_clean=False,
        )


def test_refuses_on_changed_pin_or_dirty_tree(tmp_path, monkeypatch):
    _setup_artifacts(tmp_path)
    # 1. Dirty git tree refused
    monkeypatch.setattr(holdout, "git_state", lambda: ("abc123", True))
    with pytest.raises(RuntimeError, match="dirty"):
        holdout.run_single_shot(
            frozen_path=tmp_path / "frozen_rules.json",
            fit_path=tmp_path / "fit.json",
            out_path=tmp_path / "holdout.json",
            log_path=tmp_path / "attempts.jsonl",
            facts_path=tmp_path / "facts.npz",
            confirm_frozen=True,
            loader=_unlocked_holdout_panel,
            require_clean=True,
        )
    # 2. Tampered frozen_rules.json refused
    monkeypatch.setattr(holdout, "git_state", lambda: ("abc123", False))
    fpath = tmp_path / "frozen_rules.json"
    cfg = json.loads(fpath.read_text())
    cfg["c_min"] = 0.999
    fpath.write_text(json.dumps(cfg))
    with pytest.raises(RuntimeError, match="checksum"):
        holdout.run_single_shot(
            frozen_path=fpath,
            fit_path=tmp_path / "fit.json",
            out_path=tmp_path / "holdout.json",
            log_path=tmp_path / "attempts.jsonl",
            facts_path=tmp_path / "facts.npz",
            confirm_frozen=True,
            loader=_unlocked_holdout_panel,
            require_clean=True,
        )


def test_refuses_if_output_exists(tmp_path):
    _setup_artifacts(tmp_path)
    out = tmp_path / "holdout.json"
    out.write_text("{}")
    with pytest.raises(RuntimeError, match="already exists"):
        holdout.run_single_shot(
            frozen_path=tmp_path / "frozen_rules.json",
            fit_path=tmp_path / "fit.json",
            out_path=out,
            log_path=tmp_path / "attempts.jsonl",
            facts_path=tmp_path / "facts.npz",
            confirm_frozen=True,
            loader=_unlocked_holdout_panel,
            require_clean=False,
        )


def test_verdict_words():
    def mk(power, est, p_gt, p_lt, ci_hi, perm_gt, perm_lt, p3a, p3b, p4a, p4b, cf_c=0.05):
        frozen = {"alpha": 0.05, "c_min": 0.05, "verdict_rules": {
            "power_at_c_min": power, "power_threshold": 0.8, "testable": power >= 0.8}}
        fit = {
            "test1": {"estimate": est, "p_value": p_gt, "ci95": [-0.01, ci_hi]},
            "test1_less": {"estimate": est, "p_value": p_lt},
            "test2": {"p_greater": perm_gt, "p_less": perm_lt},
            "cf_plus_darcy_c_test": {"estimate": cf_c},
        }
        sets = {
            "A": {"test3": {"p_value": p3a}, "test4": {"p_value": p4a}},
            "B": {"test3": {"p_value": p3b}, "test4": {"p_value": p4b}},
        }
        return holdout.decide_verdict(frozen, fit, sets)

    assert mk(0.9, 0.08, 0.01, 0.99, 0.12, 0.01, 0.99, 0.01, 0.01, 0.01, 0.01)["verdict"] == "present"
    assert mk(0.9, -0.08, 0.99, 0.01, -0.02, 0.99, 0.01, 0.01, 0.01, 0.5, 0.5)["verdict"] == "reversed"
    assert mk(0.9, 0.01, 0.4, 0.6, 0.04, 0.3, 0.7, 0.5, 0.5, 0.5, 0.5)["verdict"] == "absent"
    # Not absent when CI upper >= c_min: falls through to fails test ...
    f = mk(0.9, 0.03, 0.2, 0.8, 0.08, 0.01, 0.99, 0.5, 0.5, 0.5, 0.5)
    assert f["verdict"] == "fails test 1, 3, 4"
    # Power < 0.8 -> not testable, while preserving verdict_if_testable
    nt = mk(0.72, 0.08, 0.01, 0.99, 0.12, 0.01, 0.99, 0.01, 0.01, 0.01, 0.01)
    assert nt["verdict"] == "not testable" and nt["verdict_if_testable"] == "present"


def test_zero_refit(tmp_path, monkeypatch):
    frozen, fit, _, _ = _setup_artifacts(tmp_path)
    before = json.dumps(fit["models"], sort_keys=True)
    calls = []
    orig = models.fit_model

    def spy(*a, **kw):
        calls.append(a[0])
        return orig(*a, **kw)

    monkeypatch.setattr(models, "fit_model", spy)
    res = holdout.score_holdout(_unlocked_holdout_panel(), frozen, fit)
    assert calls == []
    assert json.dumps(fit["models"], sort_keys=True) == before
    assert res["zero_refit"] is True
    assert set(res["sets"]) == {"A", "B", "C"}


def test_attempts_log_written_before_load(tmp_path):
    _setup_artifacts(tmp_path)
    log = tmp_path / "attempts.jsonl"

    def boom_loader():
        assert log.exists()
        lines = log.read_text().splitlines()
        assert len(lines) == 1
        assert json.loads(lines[0])["event"] == "attempt"
        raise RuntimeError("loader failed")

    with pytest.raises(RuntimeError, match="loader failed"):
        holdout.run_single_shot(
            frozen_path=tmp_path / "frozen_rules.json",
            fit_path=tmp_path / "fit.json",
            out_path=tmp_path / "holdout.json",
            log_path=log,
            facts_path=tmp_path / "facts.npz",
            confirm_frozen=True,
            loader=boom_loader,
            require_clean=False,
        )
    assert len(log.read_text().splitlines()) == 1

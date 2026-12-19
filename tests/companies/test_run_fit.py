"""Stage 19 fit runner tests (plan Task 7, spec 5, 7.3, 7.4)."""
from __future__ import annotations

import dataclasses
import json

import numpy as np
import pytest

from econostockes.companies import calibrate, design, models, run_fit
from experiments.companies import run_fit as cli


def _fake_frozen(tmp_path):
    body = {
        "design_version": design.DESIGN_VERSION,
        "seeds": dict(design.SEEDS),
        "folds": design.N_FOLDS,
        "draws": 20,
        "c_min": 0.05,
        "verdict_rules": {"power_at_c_min": 0.85, "power_threshold": 0.8, "testable": True},
    }
    return calibrate.write_frozen(tmp_path / "frozen_rules.json", body)


def _rich_stand_in(n_companies: int = 80, seed: int = 19, c: float = 0.06):
    panel = calibrate.stand_in_panel(n_companies=n_companies, seed=seed, c=c)
    rng = np.random.default_rng(seed)
    n = len(panel)
    sic = rng.choice([3571, 2834, 7372], size=n).astype(np.int32)
    return dataclasses.replace(
        panel,
        sic=sic,
        J=rng.normal(0.0, 0.03, size=n),
        dK=rng.normal(0.02, 0.08, size=n),
        log_K_prev=rng.normal(18.0, 1.5, size=n),
        leverage_prev=rng.uniform(0.0, 0.6, size=n),
        cash_prev=rng.uniform(0.0, 0.3, size=n),
        sales_growth_prev=rng.normal(0.05, 0.15, size=n),
        identity_ok=(rng.random(n) > 0.1),
    )


def test_refuses_changed_frozen_rules(tmp_path):
    _fake_frozen(tmp_path)
    fpath = tmp_path / "frozen_rules.json"
    cfg = json.loads(fpath.read_text())
    cfg["c_min"] = 0.99
    fpath.write_text(json.dumps(cfg))
    with pytest.raises(RuntimeError, match="checksum"):
        cli.main(["--stand-in", "--frozen", str(fpath), "--out", str(tmp_path / "fit.json")])


def test_no_row_after_2022_or_heldout_company(tmp_path):
    frozen = _fake_frozen(tmp_path)
    panel = _rich_stand_in()
    unlocked = dataclasses.replace(panel, allow_holdout=True)
    with pytest.raises(RuntimeError, match="holdout"):
        run_fit.run_fit(unlocked, frozen)
    fy_bad = panel.fy.copy()
    fy_bad[0] = 2023
    with pytest.raises(RuntimeError, match="holdout"):
        run_fit.run_fit(dataclasses.replace(panel, fy=fy_bad), frozen)
    hs_bad = panel.holdout_set.copy()
    hs_bad[0] = "A"
    with pytest.raises(RuntimeError, match="holdout"):
        run_fit.run_fit(dataclasses.replace(panel, holdout_set=hs_bad), frozen)
    fit_bad = panel.is_fit.copy()
    fit_bad[0] = False
    with pytest.raises(RuntimeError, match="holdout"):
        run_fit.run_fit(dataclasses.replace(panel, is_fit=fit_bad), frozen)


def test_quick_run_writes_schema_valid_fit(tmp_path):
    frozen = _fake_frozen(tmp_path)
    panel = _rich_stand_in(n_companies=100, seed=21, c=0.08)
    fit = run_fit.run_fit(panel, frozen, draws=20)
    out = tmp_path / "fit.json"
    run_fit.write_fit(out, fit)
    text = out.read_text()
    assert "NaN" not in text and "Infinity" not in text

    assert fit["frozen_checksum"] == frozen["checksum"]
    assert fit["last_fy"] <= 2022
    assert set(fit["models"]) == set(models.MODELS)
    assert fit["ladder"]["last_kept"] in ("base", "darcy", "drag", "viscosity")
    for k in ("estimate", "se", "df", "p_value", "ci95"):
        assert k in fit["test1"]
    assert "p_greater" in fit["test2"] and fit["test2"]["draws"] == 20
    assert "corr_P_S" in fit["confound"] and "vif_P_in_cf_plus_darcy" in fit["confound"]

    # predict_from_dict matches FittedModel.predict to machine precision
    rows = calibrate.fit_rows(panel)
    for name in models.MODELS:
        on = fit["ladder"]["last_kept"] if name == "viscosity" else None
        fm = models.fit_model(name, panel, rows, base_terms=on)
        np.testing.assert_allclose(
            run_fit.predict_from_dict(fit["models"][name], panel, rows),
            fm.predict(panel, rows),
            rtol=1e-12,
            atol=1e-12,
        )


def test_sensitivity_variants_listed(tmp_path):
    frozen = _fake_frozen(tmp_path)
    panel = _rich_stand_in(n_companies=100, seed=22)
    fit = run_fit.run_fit(panel, frozen, draws=10)
    sens = fit["sensitivity"]
    assert set(sens) == set(run_fit.SENSITIVITY_NAMES)
    assert "medians_fy_sic2" in sens["industry_demeaned_P"]
    assert len(sens["by_size_quintile"]["quintiles"]) == 5
    assert "darcy_on_J_test_less" in sens["drain"]
    assert sens["by_sic2"]["min_rows"] == run_fit.SIC2_MIN_ROWS

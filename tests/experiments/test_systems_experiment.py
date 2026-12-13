import json
import math
import pytest
from experiments.common import summary
from experiments.economy.systems import run_systems, EXPERIMENTS, _boundary

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_systems(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "systems.json").read_text()) == result
    assert EXPERIMENTS == ("presets", "shock", "monopoly", "soft_budget", "phases")
    assert set(result) == set(EXPERIMENTS)
    assert set(result["presets"]) >= {"capitalism", "cooperative", "cooperative_wealth_tax",
                                      "state", "mixed"}
    for row in result["presets"].values():
        assert {"unemployment", "labour_income_share", "firm_exit_hazard", "median_hhi",
                "gini_before_payout", "mobility_6m", "targets"} <= set(row)
        assert set(row["unemployment"]) == {"mean", "sd", "values"}
    assert set(result["shock"]) == {"capitalism", "cooperative"}
    assert len(result["monopoly"]) == 8 and len(result["soft_budget"]) == 6
    assert {"indicators", "boundaries"} <= set(result["phases"])
    assert len(list(tmp_path.glob("*.png"))) >= 4

@pytest.mark.slow
def test_results_do_not_depend_on_worker_count(tmp_path):
    a = run_systems(tmp_path / "a", quick=True, seed=1, workers=1, only=("shock", "soft_budget"))
    b = run_systems(tmp_path / "b", quick=True, seed=1, workers=2, only=("shock", "soft_budget"))
    assert a == b


# ----- the boundary rule, on hand-made seed summaries ----------------------------------------


def test_boundary_passes_a_large_change_in_every_seed():
    r = _boundary(summary([1, 2, 3, 4, 5]), summary([11, 12, 13, 14, 15]))
    assert r["change"] == 10 and r["larger_sd"] == pytest.approx(math.sqrt(2.5))
    assert r["seed_changes"] == [10] * 5 and r["direction"] == "up"
    assert r["exceeds_larger_sd"] and r["every_seed_same_direction"] and r["pass"]


def test_boundary_fails_on_size():
    # every seed up by 1, but 1 < sd 1.58 of both settings
    r = _boundary(summary([1, 2, 3, 4, 5]), summary([2, 3, 4, 5, 6]))
    assert r["change"] == 1 and r["every_seed_same_direction"]
    assert not r["exceeds_larger_sd"] and not r["pass"]


def test_boundary_fails_on_direction_in_one_seed():
    # the mean falls by 7.8 (beyond both sds, the larger 4.92), but the last seed rises
    r = _boundary(summary([20, 20, 20, 20, 20]), summary([10, 10, 10, 10, 21]))
    assert r["change"] == pytest.approx(-7.8) and r["direction"] == "down"
    assert r["larger_sd"] == pytest.approx(summary([10, 10, 10, 10, 21])["sd"])
    assert r["exceeds_larger_sd"] and not r["every_seed_same_direction"] and not r["pass"]


def test_boundary_fails_with_a_non_finite_value():
    r = _boundary(summary([1, 2, 3, 4, 5]), summary([11, 12, math.nan, 14, 15]))
    assert not r["exceeds_larger_sd"] and not r["every_seed_same_direction"]
    assert not r["pass"]

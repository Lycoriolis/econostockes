import pytest
from experiments.economy.calibrate_mixed import state_employment_share, calibrate_state_weight
from econostockes.system import SYSTEMS

@pytest.mark.slow
def test_share_rises_with_weight():
    lo, _ = state_employment_share(0.001, seeds=[0], n_agents=500, years=6, burn_in_years=2)
    hi, _ = state_employment_share(0.05, seeds=[0], n_agents=500, years=6, burn_in_years=2)
    assert 0 <= lo < hi <= 1

@pytest.mark.slow
def test_calibration_reports_its_search():
    out = calibrate_state_weight(0.05, seeds=[0], iters=3, n_agents=500, years=6, burn_in_years=2)
    assert {"weight", "achieved_mean", "achieved_sd", "target", "evaluations", "reached"} <= set(out)
    assert len(out["evaluations"]) >= 3 and 0.0005 <= out["weight"] <= 0.05

def test_mixed_preset_weight_is_small():
    w = SYSTEMS["mixed"].firm_type_weights
    assert w[1] == 0 and 0 < w[2] < 0.05 and w[0] == pytest.approx(1 - w[2])

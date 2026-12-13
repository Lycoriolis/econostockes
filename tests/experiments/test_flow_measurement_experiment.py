import json
import pytest
from experiments.transport.flow_measurement import run_flow_measurement

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_flow_measurement(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "flow_measurement.json").read_text()) == result
    assert set(result) == {"sensitivity_sweep", "flow_structure", "potential_random",
                           "potential_regular"}
    sweep = result["sensitivity_sweep"]
    assert [row["price_sensitivity"] for row in sweep] == [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
    for row in sweep:
        assert {"price_dispersion", "share_months_with_priceless_node",
                "log_price_lag1_autocorrelation", "unemployed_share", "settings"} <= set(row)
        assert set(row["price_dispersion"]) == {"mean", "sd", "values"}
    fs = result["flow_structure"]
    assert {"spending", "wages", "migration", "counterflow_balance", "mobility_1y",
            "mobility_5y", "gini_series_seed0", "settings"} <= set(fs)
    assert {"gross_share", "net_over_gross", "divergence_over_gross",
            "circular_share"} <= set(fs["spending"])
    pr = result["potential_random"]
    assert {"rows", "explain_spending", "explain_wages",
            "spending_wage_potential_spearman", "potential_spread", "settings"} <= set(pr)
    assert {"spending_potential", "wage_potential", "degree", "mean_log_price",
            "mean_firms", "seed"} <= set(pr["rows"][0])
    assert set(result["potential_regular"]) == {"ring", "complete", "random"}
    assert "degree" in result["potential_regular"]["ring"]["explain_spending"]["unusable"]
    assert len(list(tmp_path.glob("*.png"))) >= 3

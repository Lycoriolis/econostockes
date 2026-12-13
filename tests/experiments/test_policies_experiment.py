import json
import pytest
from experiments.economy.policies import run_policies, SETTINGS

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_policies(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "policies.json").read_text()) == result
    assert list(result) == list(SETTINGS) and len(SETTINGS) == 14 and "baseline" in SETTINGS
    fields = {"gini", "top1_share", "hill_exponent", "mobility_5y", "unemployed_share",
              "capitalist_share", "output_per_head", "mean_price",
              "share_months_with_priceless_node", "wage_share", "tax_take",
              "market_money_dispersion", "spending_potential_spread", "median_profit_rate",
              "settings"}
    for name, row in result.items():
        assert fields <= set(row), name
        assert set(row["gini"]) == {"mean", "sd", "values"}
    assert result["baseline"]["tax_take"]["mean"] == 0
    assert result["income_0.2"]["tax_take"]["mean"] > 0
    assert len(list(tmp_path.glob("*.png"))) >= 3
    new = {"gini_window_mean_before_payout", "top1_share_window_mean_before_payout",
           "mobility_1m", "mobility_3m", "mobility_6m", "mobility_5y"}
    for name, row in result.items():
        assert new <= set(row), name
        if name != "baseline":
            assert new <= set(row["vs_baseline"]), name
            assert {"mean", "sd", "values", "t", "p", "exceeds_seed_spread"} \
                <= set(row["vs_baseline"]["mobility_1m"])
        assert ("wealth_tax_effective" in row) == name.startswith("wealth_"), name
    base = result["baseline"]
    # no payout without a policy, so before and after are the same money
    assert base["gini_window_mean_before_payout"] == base["gini_window_mean"]
    assert base["top1_share_window_mean_before_payout"] == base["top1_share_window_mean"]
    # an equal payout to all lowers the Gini of every month it is paid in
    flat = result["income_0.2"]
    assert all(b > a for a, b in zip(flat["gini_window_mean"]["values"],
                                     flat["gini_window_mean_before_payout"]["values"]))
    for name in ("wealth_0.002", "wealth_0.02"):
        eff = result[name]["wealth_tax_effective"]
        assert eff["nominal_rate"] == float(name.split("_")[1])
        assert 0 < eff["effective_rate"]["mean"] <= eff["nominal_rate"]
        assert eff["effective_over_nominal"]["mean"] == pytest.approx(
            eff["effective_rate"]["mean"] / eff["nominal_rate"])

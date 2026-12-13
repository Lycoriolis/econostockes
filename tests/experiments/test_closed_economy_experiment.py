import json
from types import SimpleNamespace

import pytest

from experiments.economy.closed_economy import RUNS, _wage_share, run_closed_economy


def test_wage_share_is_wage_bill_over_revenue():
    # Wright's income shares measure: X_w = W / X, X the revenue received by firms.
    recs = [SimpleNamespace(wage_bill=999, revenue=1), SimpleNamespace(wage_bill=30, revenue=40),
            SimpleNamespace(wage_bill=30, revenue=60)]
    assert _wage_share(recs, 1) == pytest.approx(0.6)
    assert _wage_share([SimpleNamespace(wage_bill=5, revenue=0)], 0) is None


@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_closed_economy(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "closed_economy.json").read_text()) == result
    assert set(result) == set(RUNS) | {"price_sensitivity_sweep"}
    for name in RUNS:
        run_ = result[name]
        assert {"settings", "class_shares", "class_shares_by_seed", "gini", "wage_share"} <= set(run_)
        assert len(run_["class_shares_by_seed"]) == 3
    graph = result["graph_default"]
    assert {"price_dispersion", "flow_shares", "net_migration", "log_price_lag1_autocorrelation",
            "share_months_with_priceless_node"} <= set(graph)
    assert graph["settings"]["graph_density"] == 0.3
    assert len(graph["settings"]["node_degree"]) == graph["settings"]["n_nodes"]
    assert sum(graph["settings"]["node_degree"]) == 2 * graph["settings"]["n_edges"]
    sweep = result["price_sensitivity_sweep"]
    assert [row["price_sensitivity"] for row in sweep] == [0.0, 0.5, 1.0, 2.0]
    fields = {"price_sensitivity", "price_dispersion", "share_months_with_priceless_node",
              "log_price_lag1_autocorrelation", "class_shares", "unemployed_share"}
    for row in sweep:
        assert fields <= set(row)
        assert row["unemployed_share"] == row["class_shares"]["unemployed"]
    assert len(list(tmp_path.glob("*.png"))) >= 3

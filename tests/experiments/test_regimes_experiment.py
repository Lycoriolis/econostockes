import json
import pytest
from experiments.economy.regimes import run_regimes, EXPERIMENTS

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_regimes(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "regimes.json").read_text()) == result
    assert EXPERIMENTS == ("natural", "shock", "load_sweep", "thin_markets",
                           "capacity_drivers", "structure")
    assert set(result) == set(EXPERIMENTS)
    nat = result["natural"]
    assert {"short_run_response", "cross_market_elasticity", "settings"} <= set(nat)
    assert set(nat["short_run_response"]) == {"price_on_spending", "output_on_spending",
                                              "output_on_spending_next_month"}
    assert set(nat["cross_market_elasticity"]) == {"mean", "sd", "values"}
    for target in ("hub", "leaf"):
        sh = result["shock"][target]
        assert {"push", "price_first_3_months", "price_last_12_months", "output_last_12_months",
                "adaptive_elasticity", "output_half_time", "price_after_release_12_months",
                "paths", "neighbour_paths"} <= set(sh)
        assert {"spending", "price", "output", "firms", "residents",
                "unemployed_share"} <= set(sh["paths"])
        assert sh["push"]["mean"] > 0
    sweep = result["load_sweep"]
    assert [row["factor"] for row in sweep["hub"]] == [0.125, 0.25, 0.5, 1, 2, 4, 8]
    assert len(sweep["leaf"]) == 7
    loads = [row["load"]["mean"] for row in sweep["hub"]]
    assert loads[0] < loads[3] < loads[6]
    assert [row["n_agents"] for row in result["thin_markets"]["sizes"]] == [500, 1000, 2000, 4000, 8000]
    assert "volatility_size_slope" in result["thin_markets"]
    assert len(result["capacity_drivers"]["settings_grid"]) == 9
    assert [row["kind"] for row in result["structure"]["graph_kind"]] == ["ring", "random", "complete", "star"]
    assert [row["price_sensitivity"] for row in result["structure"]["price_sensitivity"]] == [0.25, 0.5, 1.0, 1.5]
    assert len(list(tmp_path.glob("*.png"))) >= 4

@pytest.mark.slow
def test_results_do_not_depend_on_worker_count(tmp_path):
    # Only shock and load_sweep: the whole quick run on one worker exceeds the slow-test limit.
    only = ("shock", "load_sweep")
    a = run_regimes(tmp_path / "a", quick=True, seed=1, workers=1, only=only)
    b = run_regimes(tmp_path / "b", quick=True, seed=1, workers=2, only=only)
    assert set(a) == set(only)
    strip = lambda d: json.loads(json.dumps(d).replace("NaN", "null"))
    drop_time = lambda d: {k: v for k, v in d.items() if k != "timing"}
    assert strip(drop_time(a)) == strip(drop_time(b))

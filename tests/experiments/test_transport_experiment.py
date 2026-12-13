import json
import pytest
from econostockes.transport import verdict
from experiments.transport.transport import EXPERIMENTS, run_transport

KINDS = ("all", "spending", "wages", "movers")
STAT = {"mean", "sd", "values"}

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_transport(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "transport.json").read_text()) == result
    assert (tmp_path / "transport_timing.json").exists()
    assert EXPERIMENTS == ("ordinary", "patterns", "pump", "reach")
    assert set(result) == set(EXPERIMENTS) | {"verdict"}
    assert [len(result[e]["rows"]) for e in EXPERIMENTS] == [8, 10, 8, 4]
    assert all(row["unexplained_coins"] == 0 for e in EXPERIMENTS for row in result[e]["rows"])   # K8

    ordinary = result["ordinary"]["rows"]
    for row in ordinary:
        assert {"spent_share", "leaving_share", "share_gap", "share_slope", "spending_on_money",
                "wages_on_money", "all_on_money", "cross_jobs_each_way", "cross_wage"} <= set(row)
        assert set(row["spending_on_money_and_price"]) == {"money", "price"}
        assert row["spent_share"]["mean"] == pytest.approx(row["known"]["spent_share"], abs=0.04)  # K1
    assert [(r["graph"], r["n_markets"], r["price_sensitivity"]) for r in ordinary] == [
        ("ring", 16, 0.0), ("ring", 16, 0.25), ("ring", 16, 0.5), ("ring", 16, 0.75),
        ("ring", 32, 0.0), ("ring", 32, 0.5), ("torus", 36, 0.0), ("torus", 36, 0.5)]
    for row, share in ((ordinary[0], 2 / 3), (ordinary[4], 2 / 3), (ordinary[6], 4 / 5)):         # K2
        assert row["known"]["leaving_share"] == pytest.approx(share)
        assert row["leaving_share"]["mean"] == pytest.approx(share, abs=0.04)
        assert row["share_slope"]["mean"] is None          # blind shoppers: the rule's shares never vary
    assert ordinary[2]["known"]["leaving_share"] is None
    assert ordinary[2]["share_slope"]["mean"] == pytest.approx(1.0, abs=0.3)                       # K3

    for name in ("patterns", "reach"):
        s = result[name]["settings"]
        assert (s["agents_per_market"], s["burn_in_months"], s["held_months"], s["steady_from"],
                s["after_months"]) == (20, 6, 8, 5, 8)
        for row in result[name]["rows"]:
            held = row["held"]
            assert set(held["d"]) == set(KINDS)
            for kind in KINDS:
                assert len(held["d"][kind]["by_month"]["mean"]) == 8
                assert set(held["d"][kind]["first"]) == STAT == set(held["d"][kind]["steady"])
            for month in range(8):                         # K8 as the design states it
                parts = sum(held["d"][kind]["by_month"]["mean"][month] for kind in KINDS[1:])
                assert parts == pytest.approx(held["d"]["all"]["by_month"]["mean"][month], abs=1e-9)
            assert set(held["steady_minus_first"]) == {"all", "wages"}
            assert set(held["steady_minus_first"]["all"]) == STAT | {"in_se"}
            assert set(held["build_up_month"]) == {"wages", "jobs"}
            assert set(held["stocks"]) == {"employers", "residents", "unemployed_share",
                                           "employer_money_share", "log_price"}
            assert {"rule_spending", "jobs", "coins_per_net_job"} <= set(held)
            assert len(held["after"]["by_month"]["mean"]) == 8
            assert set(held["after"]) == {"by_month", "decay_ratio", "decay_d", "dip", "rebound"}
            assert set(held["after"]["decay_d"]) == STAT
            if row["price_sensitivity"] == 0:              # K5, through the rule: sigma / (d + 1)
                assert held["rule_spending"]["first"]["mean"] == pytest.approx(
                    row["known"]["d_no_memory"], rel=1e-3)
            if row["fresh"] is None:
                assert row["size"] == 0.15 and row["decay_held_minus_fresh"] is None
            else:                                          # twins share their first placed month
                assert row["fresh"]["d_first"]["all"]["values"] == held["d"]["all"]["first"]["values"]
                assert len(row["fresh"]["after"]["by_month"]["mean"]) == 8
                assert set(row["decay_held_minus_fresh"]) == STAT | {"in_se"}
    patterns = result["patterns"]["rows"]
    assert [(r["graph"], r["length"], r["price_sensitivity"], r["size"]) for r in patterns] == [
        ("ring", 4, 0.0, 0.3), ("ring", 4, 0.5, 0.3), ("ring", 8, 0.0, 0.3), ("ring", 8, 0.5, 0.3),
        ("ring", 16, 0.0, 0.3), ("ring", 16, 0.5, 0.3), ("ring", 8, 0.0, 0.15),
        ("ring", 8, 0.5, 0.15), ("torus", 6, 0.0, 0.3), ("torus", 6, 0.5, 0.3)]
    assert patterns[0]["known"]["d_no_memory"] == pytest.approx(0.1312, abs=1e-4)
    assert patterns[8]["known"]["d_no_memory"] == pytest.approx(0.0787, abs=1e-4)
    reach = result["reach"]["rows"]
    assert [(r["length"], r["price_sensitivity"], r["reach"]) for r in reach] == [
        (4, 0.0, 0.0), (8, 0.0, 0.0), (8, 0.5, 0.0), (8, 0.0, 1.0)]
    for row in reach:                                      # K4
        assert (row["cross_market_wages"] + row["cross_market_jobs"] == 0) == (row["reach"] == 0)
        if row["reach"] == 0:
            assert row["held"]["d"]["wages"]["steady"]["values"] == [0.0, 0.0]
            assert row["held"]["jobs"]["steady"]["values"] == [0.0, 0.0]

    pump = result["pump"]["rows"]
    assert [(r["n_markets"], r["coins"], r["price_sensitivity"]) for r in pump] == [
        (16, 40, 0.0), (16, 40, 0.5), (16, 80, 0.0), (16, 80, 0.5), (16, 120, 0.0), (16, 120, 0.5),
        (32, 40, 0.0), (32, 40, 0.5)]
    for row in pump:
        assert len(row["profile"]["mean"]) == row["n_markets"] // 2 + 1
        assert set(row["d_pump"]) == set(KINDS) == set(row["edge_flow"])
        assert row["known"]["edge_flow"] == row["coins"] / 2                                       # K7
        assert {"fall_per_edge", "r2", "net_jobs_per_edge", "cross_wage"} <= set(row)

    v = result["verdict"]
    assert set(v) == {"proportion", "flow_builds", "state_matters", "overshoot", "number", "name"}
    assert v["flow_builds"]["in_se"] == patterns[2]["held"]["steady_minus_first"]["all"]["in_se"]
    assert v["state_matters"]["in_se"] == patterns[2]["decay_held_minus_fresh"]["in_se"]
    assert [(d["length"], d["run"]) for d in v["overshoot"]["dips"]] == [
        (4, "fresh"), (4, "held"), (8, "fresh"), (8, "held")]
    assert len(v["proportion"]["pump_in_se"]) == 3
    assert v["number"] == verdict(v["flow_builds"]["in_se"], v["state_matters"]["in_se"],
                                  v["overshoot"]["found"])
    assert len(list(tmp_path.glob("*.png"))) >= 4

@pytest.mark.slow
def test_results_do_not_depend_on_worker_count(tmp_path):
    # Only the reach experiment: the whole quick run on one worker exceeds the slow-test limit.
    a = run_transport(tmp_path / "a", quick=True, seed=1, workers=1, only=("reach",))
    b = run_transport(tmp_path / "b", quick=True, seed=1, workers=2, only=("reach",))
    assert a == b and set(a) == {"reach"}

def test_unknown_experiment_raises(tmp_path):
    with pytest.raises(ValueError, match="only"):
        run_transport(tmp_path, quick=True, only=("patterns", "tides"))

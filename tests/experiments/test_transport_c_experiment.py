import json

import numpy as np
import pytest

import econostockes.transport as tr
import experiments.transport.transport_c as tc
from experiments.transport.transport_c import EXPERIMENTS, run_transport_c


def _seed_lists(obj, found):
    """Every list stored under a key ending in "by_seed", anywhere in obj."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key.endswith("by_seed"):
                found.append(value)
            else:
                _seed_lists(value, found)
    elif isinstance(obj, list):
        for value in obj:
            _seed_lists(value, found)
    return found


def test_lag1_of_an_alternating_series_is_minus_one():
    x = np.array([[1.0, -2.0], [-1.0, 2.0], [1.0, -2.0], [-1.0, 2.0]])
    assert tc._lag1(x) == pytest.approx(-1.0)
    assert np.isnan(tc._lag1(np.zeros((5, 2))))


def test_threshold_refuses_while_no_readout_is_chosen(tmp_path, monkeypatch):
    monkeypatch.setattr(tc, "ONSET_READOUT", None)
    with pytest.raises(RuntimeError, match="ONSET_READOUT"):
        run_transport_c(tmp_path, quick=True, only=("pilot", "threshold"))
    assert not (tmp_path / "transport_c.json").exists()


def test_unknown_experiment_raises(tmp_path):
    with pytest.raises(ValueError, match="only"):
        run_transport_c(tmp_path, quick=True, only=("swing", "tides"))


@pytest.mark.slow
def test_quick_pilot_and_swing(tmp_path):
    assert EXPERIMENTS == ("pilot", "swing", "threshold", "returns", "noise")
    a = run_transport_c(tmp_path / "a", quick=True, seed=0, workers=2, only=("pilot", "swing"))
    assert json.loads((tmp_path / "a" / "transport_c.json").read_text()) == a
    assert (tmp_path / "a" / "transport_c_timing.json").exists()
    assert set(a) == {"pilot", "swing", "verdicts"}
    assert list((tmp_path / "a").glob("16-*.png"))
    sv = a["verdicts"]["swing"]       # threshold not run: S1 only, no verdict read
    assert set(a["verdicts"]) == {"swing"}
    assert sv["s2"] == sv["s3"] == "not run" and sv["name"] is None
    assert sv["s1"] == a["swing"]["s1"]["passes"]

    swing = a["swing"]["rows"]
    assert len(swing) == 8 * 3
    assert [(r["graph"], r["n_markets"], r["graph_index"]) for r in swing[::3]] == [
        ("ring", 16, 0), ("ring", 32, 0), ("torus", 36, 0), ("random", 10, 0),
        ("random", 10, 1), ("random", 10, 2), ("star", 10, 0), ("complete", 10, 0)]
    assert [r["price_sensitivity"] for r in swing[:3]] == [0.25, 0.5, 0.75]
    for row in swing:
        assert row["n_seeds"] == 2
        assert row["classes"]
        for c in row["classes"]:
            assert c["predicted"] == pytest.approx(-row["price_sensitivity"] * (1 - c["mu"]))
            assert c["n_nan"] == sum(v is None for v in c["multiplier_by_seed"])
        assert set(row["readouts"]) == {"no_price", "autocorr", "cv"}
        assert len(row["mean_money"]) == len(row["mean_price"]) == row["n_markets"]
    complete = [r for r in swing if r["graph"] == "complete"][0]
    assert [c["n_patterns"] for c in complete["classes"]] == [9]    # one class of nine
    lengths = {len(v) for v in _seed_lists(swing, [])}
    assert lengths == {2}
    assert set(a["swing"]["s1"]) >= {"n_tested", "n_passed", "share", "passes"}

    pilot = a["pilot"]["rows"]
    assert [(r["graph"], r["n_markets"]) for r in pilot] == [
        ("ring", 16), ("random", 10), ("star", 10), ("complete", 10)]
    for row in pilot:
        assert row["sensitivities"] == pytest.approx([0.85 + 0.025 * i for i in range(15)])
        assert len(row["by_s"]) == 15
        assert {len(v) for v in _seed_lists(row, [])} == {1}
        assert set(row["onsets"]) == {"no_price", "autocorr", "cv"}
        assert len(row["mean_money"]) == len(row["mean_price"]) == row["n_markets"]
    assert a["pilot"]["suggested_readout"] in ("no_price", "autocorr", "cv")

    b = run_transport_c(tmp_path / "b", quick=True, seed=0, workers=1, only=("pilot", "swing"))
    c = run_transport_c(tmp_path / "c", quick=True, seed=0, workers=2, only=("pilot", "swing"))
    assert a == b == c


@pytest.mark.slow
def test_quick_threshold_and_verdicts(tmp_path, monkeypatch):
    monkeypatch.setattr(tc, "ONSET_READOUT", "cv")
    r = run_transport_c(tmp_path, quick=True, seed=0, workers=2,
                        only=("swing", "threshold", "returns", "noise"))
    t = r["threshold"]
    assert t["settings"]["onset_readout"] == "cv"
    assert [row["graph"] for row in t["rows"]] == ["ring", "random", "star", "complete"]
    for row in t["rows"]:
        assert {len(v) for v in _seed_lists(row, [])} == {2}
        mu = row["mu_min"]
        assert row["predicted"]["cv"] == pytest.approx(1 / (1 - mu))
        assert row["predicted"]["autocorr"] == pytest.approx(0.9 / (1 - mu))
        assert isinstance(row["s2"], bool)
        assert len(row["mean_money"]) == len(row["mean_price"]) == row["n_markets"]
    assert t["s3"] in ("passes", "fails", "not decided")
    v = r["verdicts"]
    assert set(v) == {"swing", "returns", "noise"}
    assert v["swing"]["name"] in ("holds", "holds where linear", "fails")
    assert v["returns"]["name"] in ("the control fails", "money does not follow productivity",
                                    "money follows productivity",
                                    "money moves away from productivity", "undetermined")
    assert v["noise"]["verdict"] in ("firms", "spenders", "both", "neither")


def test_counting_goods_on_sale_changes_nothing():
    from econostockes.economy import Economy, EconomyConfig
    t = tc.Task("swing", 3, 1, 0, "star", 10, 0, 20, 0.9, 6, 30)
    run = tc._Run(t)
    plain = Economy(EconomyConfig(n_agents=200, price_sensitivity=0.9), run.graph,
                    np.random.default_rng([0, 2, 3, 1]))
    seen = 0
    for _ in range(t.total_months):
        a, b = run.step(), plain.step_month()
        assert np.array_equal(a.node_money, b.node_money)
        assert np.array_equal(a.price, b.price, equal_nan=True)
        seen += int(run.on_sale.sum())
    assert seen > 0


def test_multiplier_of_a_run_drops_only_the_bad_pairs():
    rng = np.random.default_rng(4)
    t, k = 200, 3
    price = rng.standard_normal((t, k))
    money = rng.standard_normal((t, k))
    revenue = np.zeros((t, k))
    revenue[1:] = -0.3 * price[:-1] + 0.2 * money[:-1]
    revenue[50, 0] = np.nan
    run = {"log_price": price, "log_revenue": revenue, "log_money": money}
    assert tc._multiplier(run, np.eye(k)) == pytest.approx(-0.3, abs=0.02)
    assert tc._dropped(run) == 2


def test_default_experiments_skip_threshold_until_a_readout_is_chosen(monkeypatch):
    monkeypatch.setattr(tc, "ONSET_READOUT", None)
    assert tc._default_only() == ("pilot", "swing", "returns", "noise")
    monkeypatch.setattr(tc, "ONSET_READOUT", "cv")
    assert tc._default_only() == EXPERIMENTS


def test_dial_is_a_cosine_around_one():
    dial = tc._dial(0.2, 16, 32)
    assert dial.shape == (32,)
    assert dial[0] == pytest.approx(1.2) and dial[8] == pytest.approx(0.8)
    assert dial[16] == pytest.approx(1.2) and dial[4] == pytest.approx(1.0)


def test_flow_follows_returns_recovers_the_coefficients():
    rng = np.random.default_rng(1)
    months = 60
    r = rng.standard_normal(months + 1)
    x = np.zeros(months + 1)
    for t in range(1, months + 1):
        x[t] = x[t - 1] + 0.5 * r[t - 1] - 0.1 * x[t - 1] + 0.01
    coef = tc._flow_follows(x, r, months)
    assert coef["return"] == pytest.approx(0.5)
    assert coef["x"] == pytest.approx(-0.1)
    assert coef["months_used"] == months
    short = tc._flow_follows(x[:3], r[:3], 2)
    assert np.isnan(short["return"]) and np.isnan(short["x"])
    assert short["months_used"] == 2


def test_flow_follows_returns_skips_months_with_a_nan():
    rng = np.random.default_rng(2)
    months = 30
    r = rng.standard_normal(months + 1)
    x = np.zeros(months + 1)
    for t in range(1, months + 1):
        x[t] = x[t - 1] + 0.5 * r[t - 1] - 0.1 * x[t - 1]
    r[[3, 10, 11]] = np.nan              # drops the rows of months 4, 11 and 12
    x_bad = x.copy()
    x_bad[20] = np.nan                   # drops months 20 (change) and 21 (change and lag)
    coef = tc._flow_follows(x_bad, r, months)
    assert coef["months_used"] == months - 5
    assert coef["return"] == pytest.approx(0.5) and coef["x"] == pytest.approx(-0.1)
    r_most = np.full(months + 1, np.nan)
    r_most[[0, 1, 2]] = r[[0, 1, 2]]     # three months left: still fitted
    three = tc._flow_follows(x, r_most, months)
    assert three["months_used"] == 3 and np.isfinite(three["return"])
    r_most[2] = np.nan                   # two left: nan
    two = tc._flow_follows(x, r_most, months)
    assert two["months_used"] == 2 and np.isnan(two["return"])


def test_window_coin_return_books_each_month_at_that_month_home():
    from econostockes.record import CAPITALISTS, UNEMPLOYED
    # agent 0 owns at market 0 in month 1, its firm ends (unemployed at month end, revenue
    # still its own), and it owns again at market 1 in month 2
    months = [(np.array([0, 1]), np.array([UNEMPLOYED, CAPITALISTS]),
               np.array([30.0, 10.0]), np.array([20.0, 5.0])),
              (np.array([1, 1]), np.array([CAPITALISTS, CAPITALISTS]),
               np.array([12.0, 10.0]), np.array([10.0, 5.0]))]
    all_owners = tc._window_coin_return(months, 2, capitalists_only=False)
    assert all_owners[0] == pytest.approx((30 - 20) / 20)
    assert all_owners[1] == pytest.approx((32 - 20) / 20)
    month_end = tc._window_coin_return(months, 2, capitalists_only=True)
    assert np.isnan(month_end[0])
    assert month_end[1] == pytest.approx((32 - 20) / 20)


def test_goods_concentration_groups_firms_by_owner_home():
    firm_sold = np.array([3, 0, 1, 0, 2, 2])
    home = np.array([0, 0, 0, 1, 2, 2])
    h = tc._goods_hhi(firm_sold, home, 4)
    assert h[0] == pytest.approx(0.75 ** 2 + 0.25 ** 2)
    assert np.isnan(h[1]) and np.isnan(h[3])
    assert h[2] == pytest.approx(0.5)


@pytest.mark.slow
def test_quick_returns_and_noise(tmp_path):
    a = run_transport_c(tmp_path / "a", quick=True, seed=0, workers=2, only=("returns", "noise"))
    assert json.loads((tmp_path / "a" / "transport_c.json").read_text()) == a
    assert set(a) == {"returns", "noise", "verdicts"}
    assert set(a["verdicts"]) == {"returns", "noise"}

    ret = a["returns"]
    months, steady = ret["settings"]["months"], ret["settings"]["steady_from"]
    assert 1 < steady <= months
    rows = ret["rows"]
    assert len(rows) == 16
    assert all(r["n_markets"] == 32 and r["graph"] == "ring" for r in rows)
    keys = [(r["delta"], r["length"], r["price_sensitivity"], r["mobility"]) for r in rows]
    assert keys[:12] == [(0.2, L, s, 0.05) for L in (8, 16, 32) for s in (0, 0.25, 0.5, 0.75)]
    assert keys[12:] == [(0.1, 16, 0.5, 0.05), (0.4, 16, 0.5, 0.05),
                         (0.2, 16, 0, 0), (0.2, 16, 0.5, 0)]
    closed = [r for r in rows if r["price_sensitivity"] == 0 and r["mobility"] == 0]
    assert len(closed) == 1 and closed[0]["delta"] == 0.2 and closed[0]["length"] == 16
    for row in rows:
        assert {len(v) for v in _seed_lists(row, [])} == {2}
        assert set(row["sizes"]) >= {"money", "money_per_resident", "residents", "employers",
                                     "unemployed_share", "goods_sold", "log_price", "revenue",
                                     "coin_return", "profit_per_capitalist"}
        for name in ("x", "return_pattern"):
            assert all(len(s) == months + 1 for s in row["series"][name]["by_seed"])
        for kind in ("spending", "wages", "movers"):
            assert all(len(s) == months + 1
                       for s in row["series"]["net_flow_pattern"][kind]["by_seed"])
            assert all(len(e) == 32 for e in row["net_edge_flow"][kind]["by_seed"])
        assert set(row["flow_follows_returns"]) == {"return", "x", "months_used_by_seed"}
        assert all(0 <= n <= steady - 1 for n in row["flow_follows_returns"]["months_used_by_seed"])
        assert row["r2_months_off_by_seed"] == [0, 0]
    rv = a["verdicts"]["returns"]
    assert set(rv) >= {"number", "name", "proportion", "flow_follows_returns"}
    default = [r for r in rows if (r["delta"], r["length"], r["price_sensitivity"],
                                   r["mobility"]) == (0.2, 16, 0.5, 0.05)][0]
    assert rv["gaps_se"]["return_pattern"] == pytest.approx(
        tr.gap_in_se(default["sizes"]["coin_return"]["by_seed"], [0.0, 0.0], paired=True))
    assert "capitalists_only=False" in ret["settings"]["coin_return"]

    noise = a["noise"]
    assert [r["n_agents"] for r in noise["rows"]] == list(tc.QUICK_NOISE_AGENTS)
    for row in noise["rows"]:
        runs = row["by_run"]
        assert runs["graph_index"] == [0, 0, 1, 1, 2, 2]
        assert runs["seed_index"] == [0, 1, 0, 1, 0, 1]
        assert {len(v) for v in runs.values()} == {6}
    slopes = noise["slopes"]
    assert set(slopes) == {"sd_s", "sd_g", "sqrt_hs", "sqrt_hg"}
    assert {len(v["by_run"]) for v in slopes.values()} == {6}
    assert a["verdicts"]["noise"]["verdict"] in ("firms", "spenders", "both", "neither")

    b = run_transport_c(tmp_path / "b", quick=True, seed=0, workers=1, only=("returns", "noise"))
    assert a == b

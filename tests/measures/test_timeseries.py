import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import MonthRecord
from econostockes.timeseries import (inequality_series, mobility, total_flows,
                                     price_statistics, node_averages)

@pytest.fixture(scope="module")
def records():
    rng = np.random.default_rng(1)
    e = Economy(EconomyConfig(n_agents=400), build_graph(4, "complete", rng), rng)
    return run(e, 30)

def test_inequality_series(records):
    s = inequality_series(records)
    assert s["gini"].shape == (30,) and s["top1_share"].shape == (30,)
    assert ((0 <= s["gini"]) & (s["gini"] < 1)).all()
    assert s["gini"][-1] > s["gini"][0]

def test_mobility(records):
    assert mobility(records, 1) < mobility(records, 12)
    assert 0 <= mobility(records, 1) <= 2
    with pytest.raises(ValueError, match="lag_months"):
        mobility(records, 30)

def test_total_flows(records):
    t = total_flows(records)
    assert t.shape == (3, 4, 4) and t.sum() == sum(int(r.flows.sum()) for r in records)

def test_price_statistics_keys_and_ranges(records):
    p = price_statistics(records)
    assert set(p) == {"price_dispersion", "share_months_with_priceless_node",
                      "log_price_lag1_autocorrelation"}
    assert p["price_dispersion"] >= 0 and 0 <= p["share_months_with_priceless_node"] <= 1

def test_node_averages(records):
    a = node_averages(records)
    assert set(a) == {"mean_log_price", "mean_firms", "mean_residents", "mean_money",
                      "mean_unemployed_share"}
    assert all(v.shape == (4,) for v in a.values())
    assert a["mean_residents"].sum() == pytest.approx(400)
    assert a["mean_money"].sum() == pytest.approx(40_000)

def test_empty_records_raise():
    with pytest.raises(ValueError, match="records"):
        inequality_series([])


def record(price, counts=None):
    """A hand-built MonthRecord with the given prices; other fields are minimal placeholders."""
    price = np.asarray(price, dtype=float)
    k = len(price)
    counts = np.ones((k, 3), dtype=np.int64) if counts is None else np.asarray(counts, dtype=np.int64)
    n = int(counts.sum())
    return MonthRecord(
        month=0, total_money=0, class_counts=counts, node_money=np.zeros(k, dtype=np.int64),
        price=price, goods_sold=np.zeros(k, dtype=np.int64),
        flows=np.zeros((3, k, k), dtype=np.int64), wage_bill=0, revenue=0,
        agent_money=np.zeros(n, dtype=np.int64), agent_home=np.zeros(n, dtype=np.int64),
        agent_class=np.zeros(n, dtype=np.int64), treasury=0,
        taxes=np.zeros((4, k), dtype=np.int64), welfare=np.zeros(k, dtype=np.int64), deaths=0,
        agent_revenue=np.zeros(n, dtype=np.int64), agent_wages_paid=np.zeros(n, dtype=np.int64),
        agent_wage_income=np.zeros(n, dtype=np.int64), agent_welfare=np.zeros(n, dtype=np.int64),
        agent_firm=np.full(n, -1, dtype=np.int64), firm_type=np.full(n, -1, dtype=np.int64),
        firm_cash=np.zeros(n, dtype=np.int64), firm_sold=np.zeros(n, dtype=np.int64), agent_member_income=np.zeros(n, dtype=np.int64),
        bailouts=0)


def test_price_statistics_with_a_priceless_node():
    nan = np.nan
    recs = [record([1.0, 3.0, 2.0]), record([1.0, 3.0, nan]),
            record([2.0, 2.0, 2.0]), record([1.0, 3.0, nan])]
    p = price_statistics(recs)
    assert p["share_months_with_priceless_node"] == pytest.approx(0.5)
    # dispersion per month over priced nodes only: std/mean of [1,3,2], [1,3], [2,2,2], [1,3]
    expected = np.mean([np.std([1, 3, 2]) / 2, 0.5, 0.0, 0.5])
    assert p["price_dispersion"] == pytest.approx(expected)


def test_price_dispersion_is_nan_when_no_month_has_two_priced_nodes():
    nan = np.nan
    recs = [record([1.0, nan, nan]), record([nan, nan, nan]), record([nan, 2.0, nan])]
    p = price_statistics(recs)
    assert np.isnan(p["price_dispersion"])
    assert p["share_months_with_priceless_node"] == 1.0


def test_lag1_autocorrelation_of_an_alternating_price_is_negative():
    recs = [record([1.0, 4.0]) if t % 2 == 0 else record([2.0, 2.0]) for t in range(12)]
    assert price_statistics(recs)["log_price_lag1_autocorrelation"] < -0.9


def test_node_averages_with_a_never_priced_node_and_an_empty_node():
    nan = np.nan
    # node 1 never has a price; node 2 has no residents in the first two months
    counts_empty = [[1, 2, 1], [1, 1, 2], [0, 0, 0]]
    counts_full = [[1, 2, 1], [1, 1, 2], [1, 0, 3]]
    recs = [record([1.0, nan, nan], counts_empty), record([nan, nan, nan], counts_empty),
            record([np.e, nan, 2.0], counts_full), record([np.e, nan, 2.0], counts_full)]
    a = node_averages(recs)
    assert np.isnan(a["mean_log_price"][1])
    assert a["mean_log_price"][0] == pytest.approx(2 / 3)  # log 1, log e, log e over 3 months
    assert a["mean_log_price"][2] == pytest.approx(np.log(2.0))
    assert a["mean_unemployed_share"][2] == pytest.approx(0.75)  # months with residents only
    assert a["mean_unemployed_share"][1] == pytest.approx(0.5)
    assert a["mean_residents"][2] == pytest.approx(2.0)
    assert a["mean_firms"][2] == pytest.approx(0.5)

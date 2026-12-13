import numpy as np
import pytest
from econostockes.record import MonthRecord, CAPITALISTS, WORKERS, UNEMPLOYED
from econostockes.response import (market_series, coefficient_of_variation, load,
                                   short_run_response, cross_market_elasticity, log_ratio,
                                   half_time, elasticity)

def record(month, price, goods, classes):
    """A hand-built record for K markets; `classes` is a (K, 3) list in the order of the constants."""
    k = len(price)
    cc = np.zeros((k, 3), dtype=np.int64)
    for i, (c, w, u) in enumerate(classes):
        cc[i, CAPITALISTS], cc[i, WORKERS], cc[i, UNEMPLOYED] = c, w, u
    return MonthRecord(
        month=month, total_money=0, class_counts=cc, node_money=np.zeros(k, dtype=np.int64),
        price=np.array(price, dtype=float), goods_sold=np.array(goods, dtype=np.int64),
        flows=np.zeros((3, k, k), dtype=np.int64), wage_bill=0, revenue=0,
        agent_money=np.zeros(1, dtype=np.int64), agent_home=np.zeros(1, dtype=np.int64),
        agent_class=np.zeros(1, dtype=np.int64), treasury=0,
        taxes=np.zeros((4, k), dtype=np.int64), welfare=np.zeros(k, dtype=np.int64), deaths=0,
        agent_revenue=np.zeros(1, dtype=np.int64), agent_wages_paid=np.zeros(1, dtype=np.int64),
        agent_wage_income=np.zeros(1, dtype=np.int64), agent_welfare=np.zeros(1, dtype=np.int64),
        agent_firm=np.full(1, -1, dtype=np.int64), firm_type=np.full(1, -1, dtype=np.int64),
        firm_cash=np.zeros(1, dtype=np.int64), firm_sold=np.zeros(1, dtype=np.int64), agent_member_income=np.zeros(1, dtype=np.int64),
        bailouts=0)

RECS = [record(0, [2.0, np.nan], [10, 5], [(1, 6, 3), (0, 0, 0)]),
        record(1, [4.0, 1.0], [10, 8], [(2, 6, 2), (1, 2, 1)])]

def test_market_series():
    s = market_series(RECS)
    assert s["spending"].tolist() == [[20.0, 0.0], [40.0, 8.0]]
    assert s["output"].tolist() == [[10.0, 5.0], [10.0, 8.0]]
    assert np.isnan(s["price"][0, 1]) and s["price"][1].tolist() == [4.0, 1.0]
    assert s["residents"].tolist() == [[10.0, 0.0], [10.0, 4.0]]
    assert s["unemployed_share"][0, 0] == pytest.approx(0.3) and np.isnan(s["unemployed_share"][0, 1])
    assert s["firms"].tolist() == [[1.0, 0.0], [2.0, 1.0]]

def test_coefficient_of_variation():
    cv = coefficient_of_variation(np.array([[2.0, np.nan, 0.0], [4.0, 1.0, 0.0], [6.0, np.nan, 0.0]]))
    assert cv[0] == pytest.approx(np.std([2, 4, 6]) / 4) and np.isnan(cv[1]) and np.isnan(cv[2])

def test_load():
    # market 0: mean spending 30 over mean residents 10 = 3; market 1: 4 over 2 = 2; overall 68/24
    assert load(RECS) == pytest.approx([3 / (68 / 24), 2 / (68 / 24)])

def series_records(spending, output):
    """T months, one market, built so that price * goods reproduces `spending` exactly."""
    return [record(t, [s / q], [q], [(1, 1, 1)]) for t, (s, q) in enumerate(zip(spending, output))]

def test_short_run_response_recovers_known_slopes():
    rng = np.random.default_rng(0)
    q = rng.integers(50, 150, 200)
    s = rng.uniform(5000.0, 15000.0, 200)         # spending drawn independently of output
    r = short_run_response(series_records(s, q))
    # price = s / q, so d log p = d log s - d log q, and d log q is independent of d log s
    assert r["price_on_spending"] == pytest.approx(1.0, abs=0.1)
    assert r["output_on_spending"] == pytest.approx(0.0, abs=0.1)
    assert set(r) == {"price_on_spending", "output_on_spending", "output_on_spending_next_month"}

def test_short_run_response_sees_a_lagged_output_reaction():
    rng = np.random.default_rng(1)
    s = np.exp(np.cumsum(rng.normal(0, 0.1, 300))) * 1000
    q = np.empty(300); q[0] = 100
    for t in range(1, 300):
        q[t] = q[t - 1] * (s[t - 1] / s[t - 2]) ** 0.5 if t > 1 else 100
    r = short_run_response(series_records(s, np.round(q).astype(int)))
    assert r["output_on_spending_next_month"] == pytest.approx(0.5, abs=0.1)

def test_cross_market_elasticity():
    recs = [record(0, [1.0, 1.0, 1.0], [10, 40, 160], [(1, 1, 1)] * 3)]   # spending 10, 40, 160
    assert cross_market_elasticity(recs) == pytest.approx(1.0)
    recs = [record(0, [10.0, 20.0, 40.0], [10, 20, 40], [(1, 1, 1)] * 3)]  # spending 100, 400, 1600
    assert cross_market_elasticity(recs) == pytest.approx(0.5)

def test_log_ratio():
    out = log_ratio(np.array([2.0, 0.0, 4.0, np.nan]), np.array([1.0, 1.0, 0.0, 1.0]))
    assert out[0] == pytest.approx(np.log(2)) and np.isnan(out[1:]).all()

def test_half_time():
    assert half_time(np.array([0.0, 0.1, 0.3, 0.6, 0.9]), 1.0) == 3.0
    assert half_time(np.array([0.0, -0.2, -0.6]), -1.0) == 2.0
    assert np.isnan(half_time(np.array([0.0, 0.1, 0.2]), 1.0))
    assert np.isnan(half_time(np.array([0.0, 0.5]), 0.0))

def test_elasticity():
    assert elasticity(0.3, 0.6) == pytest.approx(0.5)
    assert np.isnan(elasticity(0.3, 0.0)) and np.isnan(elasticity(np.nan, 1.0))

def test_empty_records_raise():
    for fn in (market_series, load, short_run_response, cross_market_elasticity):
        with pytest.raises(ValueError, match="records"):
            fn([])

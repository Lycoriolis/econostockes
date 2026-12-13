import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig, WAGE_TAX, PROFIT_TAX, WEALTH_TAX, ESTATE_TAX
from econostockes.record import MonthRecord
from econostockes.timeseries import (output_per_head, profit_rates, tax_take,
                                     market_money_dispersion)

@pytest.fixture(scope="module")
def records():
    rng = np.random.default_rng(2)
    policy = PolicyConfig(income_tax_rate=0.2, wealth_tax_rate=0.01)
    e = Economy(EconomyConfig(n_agents=400), build_graph(4, "complete", rng), rng, policy)
    return run(e, 30)

def test_output_per_head(records):
    expected = np.mean([r.goods_sold.sum() for r in records]) / 400
    assert output_per_head(records) == pytest.approx(expected) and 0 < expected < 1

def test_profit_rates(records):
    rates = profit_rates(records)
    assert rates.ndim == 1 and len(rates) > 0 and (rates >= -1).all()
    n = sum(int((r.agent_wages_paid > 0).sum()) for r in records)
    assert len(rates) == n

def test_tax_take(records):
    t = tax_take(records)
    assert set(t) == {"wage", "profit", "wealth", "estate", "total"}
    assert t["estate"] == 0 and t["wealth"] > 0
    assert t["total"] == pytest.approx(t["wage"] + t["profit"] + t["wealth"] + t["estate"])

def test_market_money_dispersion(records):
    assert market_money_dispersion(records) >= 0

def test_empty_records_raise():
    for fn in (output_per_head, profit_rates, tax_take, market_money_dispersion):
        with pytest.raises(ValueError, match="records"):
            fn([])


# ----- hand-built records ----------------------------------------------------------------

def hand_record(k=2, n=3, **fields):
    """A MonthRecord of k nodes and n agents with zero placeholders, overridden by `fields`."""
    base = dict(
        month=0, total_money=0, class_counts=np.ones((k, 3), dtype=np.int64),
        node_money=np.zeros(k, dtype=np.int64), price=np.ones(k),
        goods_sold=np.zeros(k, dtype=np.int64), flows=np.zeros((3, k, k), dtype=np.int64),
        wage_bill=0, revenue=0, agent_money=np.zeros(n, dtype=np.int64),
        agent_home=np.zeros(n, dtype=np.int64), agent_class=np.zeros(n, dtype=np.int64),
        treasury=0, taxes=np.zeros((4, k), dtype=np.int64), welfare=np.zeros(k, dtype=np.int64),
        deaths=0, agent_revenue=np.zeros(n, dtype=np.int64),
        agent_wages_paid=np.zeros(n, dtype=np.int64),
        agent_wage_income=np.zeros(n, dtype=np.int64), agent_welfare=np.zeros(n, dtype=np.int64),
        agent_firm=np.full(n, -1, dtype=np.int64), firm_type=np.full(n, -1, dtype=np.int64),
        firm_cash=np.zeros(n, dtype=np.int64), firm_sold=np.zeros(n, dtype=np.int64),
        agent_member_income=np.zeros(n, dtype=np.int64), bailouts=0)
    base.update({key: np.asarray(v) if isinstance(v, list) else v for key, v in fields.items()})
    return MonthRecord(**base)

def test_market_money_dispersion_by_hand():
    month1 = hand_record(k=3, class_counts=[[1, 1, 0], [0, 0, 1], [0, 0, 0]],
                         node_money=[300, 100, 0])
    month2 = hand_record(k=2, class_counts=[[0, 1, 0], [0, 1, 0]], node_money=[0, 0])
    month3 = hand_record(k=2, class_counts=[[1, 0, 0], [3, 0, 0]], node_money=[60, 60])
    # Month 1: node 2 has no residents; money per head 150 and 100, mean 125,
    # population sd 25, so 0.2. Month 2: mean 0, skipped. Month 3: 60 and 20, mean 40, sd 20,
    # so 0.5. Mean of the qualifying months: (0.2 + 0.5) / 2 = 0.35.
    assert market_money_dispersion([month1, month2, month3]) == pytest.approx(0.35)
    assert np.isnan(market_money_dispersion([month2]))

def test_tax_take_by_hand():
    taxes1 = np.zeros((4, 2), dtype=np.int64)
    taxes1[WAGE_TAX] = [3, 1]
    taxes1[PROFIT_TAX] = [0, 6]
    taxes2 = np.zeros((4, 2), dtype=np.int64)
    taxes2[WEALTH_TAX] = [2, 2]
    taxes2[ESTATE_TAX] = [0, 6]
    recs = [hand_record(taxes=taxes1, revenue=60), hand_record(taxes=taxes2, revenue=40)]
    # Revenue 100 in all; wage 4, profit 6, wealth 4, estate 6, total 20.
    assert tax_take(recs) == pytest.approx(
        {"wage": 0.04, "profit": 0.06, "wealth": 0.04, "estate": 0.06, "total": 0.2})
    assert all(np.isnan(v) for v in tax_take([hand_record(taxes=taxes1)]).values())

def test_profit_rates_by_hand():
    month1 = hand_record(agent_revenue=[150, 0, 30], agent_wages_paid=[100, 0, 60])
    month2 = hand_record(agent_revenue=[0, 80, 999], agent_wages_paid=[40, 80, 0])
    # Agent-months with wages paid, in month then agent order:
    # (150 - 100) / 100 = 0.5, (30 - 60) / 60 = -0.5, (0 - 40) / 40 = -1, (80 - 80) / 80 = 0.
    # Agent 2 in month 2 paid no wages and is left out whatever its revenue.
    assert profit_rates([month1, month2]).tolist() == [0.5, -0.5, -1.0, 0.0]

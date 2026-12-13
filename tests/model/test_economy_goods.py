import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import CAPITALISTS, WORKERS

def goods_economy(n=300, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(1, "empty", rng), rng)

def test_money_conserved_every_month():
    e = goods_economy()
    for rec in run(e, 36):
        assert rec.total_money == 30_000
    assert (e.money >= 0).all()

def test_money_conserved_mid_month():
    e = goods_economy(n=100)
    e.step_month()
    for a in range(100):
        e._activate(a)
        assert e.total_money() == 10_000

def test_price_is_spending_over_goods():
    e = goods_economy()
    for rec in run(e, 36):
        if rec.goods_sold[0] > 0 and not np.isnan(rec.price[0]):
            assert rec.price[0] == pytest.approx(rec.revenue / rec.goods_sold[0])

def test_goods_sold_bounded_by_worker_activations():
    e = goods_economy()
    for rec in run(e, 12):
        assert 0 <= rec.goods_sold[0] <= 300

def test_first_month_refunds_when_nothing_is_produced():
    e = goods_economy(n=50)
    rec = e.step_month()
    assert rec.total_money == 5000 and int(e.money.sum()) == 5000

def test_classes_emerge():
    e = goods_economy(n=1000)
    rec = run(e, 60)[-1]
    assert rec.class_counts[0, WORKERS] > 300 and rec.class_counts[0, CAPITALISTS] > 10

def test_zero_money_spender_is_harmless():
    e = goods_economy(n=50, money_per_agent=0)
    rec = e.step_month()
    assert rec.total_money == 0


def instrument(e):
    """Count coins actually moved by wage payment and received by firm owners."""
    moved = {"wages": 0, "revenue": 0}
    pay, clear, sample = e._wage_payment_rule, e._clear_markets, e._market_sample_rule

    def paying(a):
        staff = e.employees_of(a)
        before_a, before_staff = int(e.money[a]), int(e.money[staff].sum())
        pay(a)
        assert before_a - int(e.money[a]) == int(e.money[staff].sum()) - before_staff
        moved["wages"] += before_a - int(e.money[a])

    def clearing():
        owners = list(e.goods)
        before = int(e.money[owners].sum())
        clear()
        moved["revenue"] += int(e.money[owners].sum()) - before

    def sampling(a):
        owner = int(e.employer[a]) if e.employer[a] >= 0 else a
        before = int(e.money[owner])
        sample(a)
        moved["revenue"] += int(e.money[owner]) - before

    e._wage_payment_rule, e._clear_markets, e._market_sample_rule = paying, clearing, sampling
    return moved


@pytest.mark.parametrize("rule", ["output", "wright"])
def test_wage_bill_and_revenue_are_the_coins_moved(rule):
    # One node: in output mode every coin spent clears at the market the owners sell in,
    # so no refund reaches an owner. A few rich agents make hiring and wage shortfalls likely.
    rng = np.random.default_rng(1)
    e = Economy(EconomyConfig(n_agents=40, revenue_rule=rule), build_graph(1, "empty", rng), rng)
    e.money[:] = 20
    e.money[:4] = 410
    moved = instrument(e)
    recs = []
    for _ in range(6):
        moved["wages"] = moved["revenue"] = 0
        rec = e.step_month()
        recs.append(rec)
        assert rec.wage_bill == moved["wages"]
        assert rec.revenue == moved["revenue"]
    assert sum(r.wage_bill for r in recs) > 0 and sum(r.revenue for r in recs) > 0

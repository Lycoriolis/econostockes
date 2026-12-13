import numpy as np
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import SPENDING, WAGES, MIGRATION

def economy(kind, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    cfg = EconomyConfig(n_agents=n, mobility=0.0, **kw)
    return Economy(cfg, build_graph(k, kind, rng), rng)

def test_agents_are_spread_evenly():
    e = economy("ring")
    assert np.bincount(e.home, minlength=4).tolist() == [100, 100, 100, 100]

def test_money_conserved_on_a_graph():
    e = economy("complete")
    for rec in run(e, 24):
        assert rec.total_money == 40_000
        assert rec.node_money.sum() == 40_000

def test_no_edges_means_isolated_markets():
    e = economy("empty")
    for rec in run(e, 24):
        assert rec.flows.sum() == 0
        assert rec.node_money.tolist() == [10_000] * 4
    for a in range(400):
        if e.employer[a] >= 0:
            assert e.home[e.employer[a]] == e.home[a]

def test_reach_zero_keeps_jobs_local():
    e = economy("complete", reach=0.0)
    recs = run(e, 24)
    assert sum(r.flows[WAGES].sum() for r in recs) == 0
    assert all(e.home[e.employer[a]] == e.home[a] for a in range(400) if e.employer[a] >= 0)

def test_edges_carry_spending_and_wages():
    e = economy("complete")
    recs = run(e, 24)
    assert sum(r.flows[SPENDING].sum() for r in recs) > 0
    assert sum(r.flows[WAGES].sum() for r in recs) > 0
    assert all(r.flows[MIGRATION].sum() == 0 for r in recs)
    assert all(np.trace(r.flows[t]) == 0 for r in recs for t in (SPENDING, WAGES))

def test_flows_only_along_edges():
    e = economy("ring", k=6, n=600)
    adj = np.zeros((6, 6), dtype=bool)
    for a, b in e.graph.edges:
        adj[a, b] = adj[b, a] = True
    for rec in run(e, 12):
        assert rec.flows[:, ~adj].sum() == 0

def test_price_sensitivity_steers_spending_to_the_cheap_market():
    e = economy("complete", k=2, n=200, price_sensitivity=8.0)
    e.last_price[:] = [1.0, 100.0]
    rec = e.step_month()
    assert rec.flows[SPENDING, 1, 0] > 5 * max(rec.flows[SPENDING, 0, 1], 1)

def test_spending_without_goods_is_refunded_to_each_spender():
    e = economy("complete", money_per_agent=40)  # 40 < average wage: nobody can hire
    for rec in run(e, 3):
        assert rec.flows.sum() == 0
    assert (e.money == 40).all()

def test_money_conserved_mid_month_on_a_graph():
    e = economy("random", k=5, n=300, reach=0.1)
    e.step_month()
    for a in range(300):
        e._activate(a)
        assert e.total_money() == 30_000

def test_goods_are_sold_and_paid_at_the_employer_node():
    # Employer 0 lives at node 0, its worker 1 at node 1; agents 2 and 3 only spend.
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=4, mobility=0.0), build_graph(2, "complete", rng), rng)
    e.home[:] = [0, 1, 0, 1]
    e._hire(0, 1)
    for _ in range(3):
        e._production_rule(1)
    for a in (0, 1, 2, 3, 0, 1, 2, 3):
        e._expenditure_rule(a)
    spent = e._spent.copy()
    assert spent[0] > 0 and spent[1] > 0  # both markets received spending
    money_before = e.money.copy()
    e._clear_markets()
    rec = e._record()
    assert rec.goods_sold.tolist() == [3, 0]
    assert np.isnan(rec.price[1]) and rec.price[0] == spent[0] / 3
    assert rec.revenue == spent[0]
    # The employer receives what cleared at node 0, plus any refund of its own spending at node 1.
    refund_0 = e.money[0] - money_before[0] - spent[0]
    assert 0 <= refund_0 and e.money.sum() == money_before.sum() + spent.sum()
    assert e.money[1:].sum() - money_before[1:].sum() == spent[1] - refund_0


def jobs(reach, months=12):
    e = economy("complete", n=400, reach=reach)
    run(e, months)
    workers = np.flatnonzero(e.employer >= 0)
    same = int((e.home[e.employer[workers]] == e.home[workers]).sum())
    return same, len(workers) - same


def test_hiring_prefers_the_same_node():
    same_near, cross_near = jobs(0.1)
    same_far, cross_far = jobs(1.0)
    assert same_near > 2 * cross_near
    assert cross_far / (same_far + cross_far) > cross_near / (same_near + cross_near) + 0.3


def test_same_seed_same_history_on_a_random_graph_with_migration():
    def history():
        rng = np.random.default_rng(7)
        cfg = EconomyConfig(n_agents=300, mobility=0.2)
        e = Economy(cfg, build_graph(5, "random", rng), rng)
        recs = run(e, 6)
        return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
                e.money.tolist(), e.home.tolist())
    a, b = history(), history()
    assert sum(np.sum(f[2]) for f in a[1]) > 0  # migration happened
    assert a == b

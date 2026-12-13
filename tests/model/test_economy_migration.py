import numpy as np
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import MIGRATION

def economy(kind="complete", k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, kind, rng), rng)

def test_mobility_zero_means_nobody_moves():
    e = economy(mobility=0.0)
    home = e.home.copy()
    recs = run(e, 12)
    assert np.array_equal(e.home, home) and all(r.flows[MIGRATION].sum() == 0 for r in recs)

def test_people_move_and_money_is_conserved():
    e = economy(mobility=0.5)
    home = e.home.copy()
    recs = run(e, 24)
    assert (e.home != home).any()
    assert all(r.total_money == 40_000 and r.node_money.sum() == 40_000 for r in recs)
    assert all(r.class_counts.sum() == 400 for r in recs)

def test_workers_stay_within_reach_of_their_employer():
    # Only the unemployed move, so a worker always lives in its employer's node or a neighbour.
    e = economy(kind="ring", k=6, n=600, mobility=1.0)
    run(e, 12)
    for a in range(600):
        if e.employer[a] >= 0:
            boss = e.employer[a]
            assert e.home[boss] == e.home[a] or e.home[a] in e.graph.neighbors[e.home[boss]]

def test_attractiveness_of_empty_node_is_zero():
    e = economy(k=3, n=30, mobility=0.0)
    e.home[:] = 0
    assert e.attractiveness()[1] == 0 and e.attractiveness()[2] == 0

def test_emptied_market_does_not_crash():
    e = economy(k=3, n=30, mobility=0.5)
    e.home[:] = 0
    recs = run(e, 12)
    assert all(r.total_money == 3000 for r in recs)

def test_no_migration_without_edges():
    e = economy(kind="empty", mobility=1.0)
    home = e.home.copy()
    run(e, 6)
    assert np.array_equal(e.home, home)

def test_movers_go_toward_the_cheaper_market():
    e = economy(k=2, n=200, mobility=1.0, reach=0.0, price_sensitivity=0.0)
    e.last_price[:] = [1.0, 50.0]
    rec = e.step_month()
    assert rec.flows[MIGRATION].sum() > 0
    assert rec.flows[MIGRATION, 1, 0] > rec.flows[MIGRATION, 0, 1]

def test_wright_mode_never_migrates():
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=100, revenue_rule="wright", mobility=1.0),
                build_graph(1, "empty", rng), rng)
    assert all(r.flows[MIGRATION].sum() == 0 for r in run(e, 3))

def test_a_firm_owner_holding_stock_does_not_move():
    # Agents 0-3 live at node 0, all unemployed (attractiveness 0). Agents 4-9 live at
    # node 1, where 4 employs 5, so node 1 is strictly more attractive. Agent 3 has no
    # staff and no employer but still holds goods on sale, so only the stock keeps it home.
    e = economy(k=2, n=10, mobility=1.0)
    e.home[:] = [0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
    e._hire(4, 5)
    e.goods[3] = 5
    attract = e.attractiveness()
    assert attract[1] > attract[0]
    for _ in range(50):
        e._migration_rule(3)
        e._migration_rule(2)
    assert e.home[3] == 0
    assert e.home[2] == 1  # the same agent without stock does move

def test_class_counts_and_node_money_follow_residence():
    e = economy(mobility=0.5)
    for rec in run(e, 6):
        assert rec.class_counts.sum() == 400
    assert rec.class_counts.sum(axis=1).tolist() == np.bincount(e.home, minlength=4).tolist()
    assert rec.node_money.tolist() == np.bincount(e.home, weights=e.money, minlength=4).astype(int).tolist()

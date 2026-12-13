import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.system import SystemConfig, SYSTEMS, CAPITALIST, COOPERATIVE, STATE, NO_FIRM

def economy(system=None, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng,
                   system=system)

def history(e, months=24):
    recs = run(e, months)
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_default_system_equals_no_system():
    assert history(economy()) == history(economy(SystemConfig()))

def test_capitalist_firms_are_marked():
    e = economy()
    rec = run(e, 12)[-1]
    heads = [a for a in range(400) if e.employees_of(a)]
    assert heads and all(e.firm_type[h] == CAPITALIST for h in heads)
    assert all(e.firm_type[a] == NO_FIRM for a in range(400) if not e.employees_of(a))
    for a in range(400):
        expected = a if e.employees_of(a) else int(e.employer[a])
        assert rec.agent_firm[a] == expected
    assert rec.firm_cash.sum() == 0 and rec.agent_member_income.sum() == 0 and rec.bailouts == 0

def test_firm_sold_matches_goods_sold():
    # A head that fires its last worker mid-month still sells the goods made before, so a
    # seller can be NO_FIRM at month end; check instead that each seller sold exactly the
    # goods it had on sale, and only where its market had a price.
    e = economy()
    on_sale = []
    clear = e._clear_markets
    def spy():
        on_sale.append(dict(e.goods))
        clear()
    e._clear_markets = spy
    recs = run(e, 12)
    for rec, goods in zip(recs, on_sale, strict=True):
        assert rec.firm_sold.sum() == rec.goods_sold.sum()
        expected = np.zeros(400, dtype=np.int64)
        for owner, units in goods.items():
            if not np.isnan(rec.price[rec.agent_home[owner]]):
                expected[owner] = units
        assert rec.firm_sold.tolist() == expected.tolist()

@pytest.mark.parametrize("weights,expected", [((0, 1, 0), COOPERATIVE), ((0, 0, 1), STATE)])
def test_new_firms_take_the_drawn_type(weights, expected):
    e = economy(SystemConfig(firm_type_weights=weights))
    run(e, 6)
    heads = [a for a in range(400) if e.employees_of(a)]
    assert heads and all(e.firm_type[h] == expected for h in heads)

@pytest.mark.slow
def test_mixed_weights_give_a_mix():
    e = economy(SYSTEMS["mixed"], n=2000, k=10)
    run(e, 24)
    types = [int(e.firm_type[a]) for a in range(2000) if e.employees_of(a)]
    assert types.count(CAPITALIST) > types.count(STATE) > 0

def test_total_money_includes_firm_cash():
    e = economy()
    e.firm_cash[3] = 50
    assert e.total_money() == 40_000 + 50

def test_non_default_system_rejected_in_wright_mode():
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="system"):
        Economy(EconomyConfig(n_agents=100, revenue_rule="wright"), build_graph(1, "empty", rng),
                rng, system=SYSTEMS["cooperative"])
def test_firm_type_follows_hiring_firing_and_deaths():
    from econostockes.policy import PolicyConfig
    rng = np.random.default_rng(3)
    e = Economy(EconomyConfig(n_agents=300), build_graph(3, "random", rng), rng,
                policy=PolicyConfig(death_rate=0.05), system=SYSTEMS["mixed"])
    for _ in range(12):
        rec = e.step_month()
        heads = np.array([bool(e.employees_of(a)) for a in range(300)])
        assert ((rec.firm_type != NO_FIRM) == heads).all()
        assert set(rec.firm_type[heads].tolist()) <= {CAPITALIST, STATE}
        assert rec.total_money == 30_000
    assert e.generation.sum() > 0

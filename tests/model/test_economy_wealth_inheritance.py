import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig, WEALTH_TAX, ESTATE_TAX
from econostockes.metrics import gini

def economy(policy, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng, policy)

def check_structure(e):
    for a in range(len(e.money)):
        for w in e.employees_of(a):
            assert e.employer[w] == a
        if e.employer[a] >= 0:
            assert a in e.employees_of(e.employer[a]) and not e.employees_of(a)

@pytest.mark.slow
def test_wealth_tax_is_collected_and_conserved():
    e = economy(PolicyConfig(wealth_tax_rate=0.01, wealth_tax_exemption=50), mobility=0.3)
    recs = run(e, 36)
    assert all(r.total_money == 40_000 for r in recs)
    assert sum(int(r.taxes[WEALTH_TAX].sum()) for r in recs) > 0
    assert (e.money >= 0).all()

@pytest.mark.slow
def test_wealth_tax_with_equal_payout_lowers_inequality():
    # Direction only. Measured drops in mean Gini (months 60 to 120): seed 0 0.016,
    # seed 1 0.026, seed 2 0.016. The size of the effect is studied in
    # experiments/economy/policies.py, not asserted here. Three seeds take about 30.5 s, over the
    # 30 s slow-test limit, so this checks seeds 0 and 1.
    for seed in (0, 1):
        base = economy(None, n=1000, k=1, seed=seed)
        taxed = economy(PolicyConfig(wealth_tax_rate=0.02), n=1000, k=1, seed=seed)
        g_base = np.mean([gini(r.agent_money) for r in run(base, 120)[60:]])
        g_taxed = np.mean([gini(r.agent_money) for r in run(taxed, 120)[60:]])
        assert g_taxed < g_base


def test_exemption_shields_small_holdings():
    e = economy(PolicyConfig(wealth_tax_rate=0.5, wealth_tax_exemption=10**9))
    assert all(r.taxes[WEALTH_TAX].sum() == 0 for r in run(e, 6))

@pytest.mark.slow
def test_deaths_happen_at_about_the_rate():
    e = economy(PolicyConfig(death_rate=0.05), n=1000)
    recs = run(e, 24)
    deaths = sum(r.deaths for r in recs)
    assert 900 < deaths < 1500          # expected 1,200
    assert e.generation.sum() == deaths
    assert all(r.total_money == 100_000 for r in recs)
    check_structure(e)

def test_no_estate_tax_without_a_rate():
    e = economy(PolicyConfig(death_rate=0.05))
    assert all(r.taxes[ESTATE_TAX].sum() == 0 for r in run(e, 12))

def test_estate_tax_is_collected():
    e = economy(PolicyConfig(death_rate=0.05, estate_tax_rate=0.5))
    recs = run(e, 24)
    assert sum(int(r.taxes[ESTATE_TAX].sum()) for r in recs) > 0
    assert all(r.total_money == 40_000 for r in recs)

def test_a_dead_worker_loses_the_job_and_a_dead_owner_keeps_the_firm():
    e = economy(PolicyConfig(death_rate=1e-9), k=1, n=200)
    run(e, 24)
    owner = next(a for a in range(200) if e.employees_of(a))
    staff = list(e.employees_of(owner))
    worker = staff[0]
    e._die(worker)
    assert e.employer[worker] == -1 and worker not in e.employees_of(owner)
    e._die(owner)
    assert e.employees_of(owner) == staff[1:]
    assert e.generation[worker] == 1 and e.generation[owner] == 1
    check_structure(e)

@pytest.mark.slow
def test_identity_holds_with_every_policy_on():
    policy = PolicyConfig(income_tax_rate=0.2, wealth_tax_rate=0.01, death_rate=0.01,
                          estate_tax_rate=0.3)
    e = economy(policy, k=6, n=600, mobility=0.3)
    before = np.bincount(e.home, weights=e.money, minlength=6).astype(np.int64)
    for rec in run(e, 36):
        total = rec.flows.sum(axis=0)
        change = total.sum(axis=0) - total.sum(axis=1) - rec.taxes.sum(axis=0) + rec.welfare
        assert change.tolist() == (rec.node_money - before).tolist()
        assert rec.total_money == 60_000
        before = rec.node_money

def history(e, months):
    recs = run(e, months)
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_zero_death_rate_draws_nothing():
    # An estate tax with no deaths is an active policy (so the welfare step runs, with an
    # always empty treasury) but must leave the run exactly as with no policy: no random draw
    # for deaths, no tax, no payout.
    taxed = economy(PolicyConfig(estate_tax_rate=0.9), mobility=0.3)
    assert taxed.policy.is_active
    assert history(taxed, 12) == history(economy(None, mobility=0.3), 12)
    assert taxed.treasury == 0

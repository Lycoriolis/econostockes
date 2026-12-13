import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import CAPITALISTS, WORKERS, UNEMPLOYED

def wright(n=1000, seed=0):
    rng = np.random.default_rng(seed)
    cfg = EconomyConfig(n_agents=n, revenue_rule="wright")
    return Economy(cfg, build_graph(1, "empty", rng), rng)

def test_initial_state():
    e = wright()
    assert (e.money == 100).all() and (e.employer == -1).all()
    assert e.total_money() == 100_000

def test_money_conserved_every_month():
    e = wright(n=200)
    for rec in run(e, 24):
        assert rec.total_money == 20_000
    assert (e.money >= 0).all()

def test_class_structure_is_consistent():
    e = wright(n=200)
    run(e, 12)
    cls = e.class_of()
    for a in range(200):
        staff = e.employees_of(a)
        assert a not in staff
        if staff:
            assert cls[a] == CAPITALISTS and e.employer[a] == -1
        for w in staff:
            assert e.employer[w] == a and cls[w] == WORKERS and not e.employees_of(w)

def test_same_seed_same_history():
    a = [r.class_counts.tolist() for r in run(wright(n=200, seed=3), 6)]
    b = [r.class_counts.tolist() for r in run(wright(n=200, seed=3), 6)]
    assert a == b

def test_nobody_can_hire_when_everyone_is_poor():
    rng = np.random.default_rng(0)
    cfg = EconomyConfig(n_agents=50, money_per_agent=40, revenue_rule="wright")
    e = Economy(cfg, build_graph(1, "empty", rng), rng)
    recs = run(e, 3)
    assert recs[-1].class_counts[0, WORKERS] == 0 and recs[-1].total_money == 2000

def test_wright_mode_needs_one_node():
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="revenue_rule"):
        Economy(EconomyConfig(revenue_rule="wright"), build_graph(3, "ring", rng), rng)

@pytest.mark.parametrize("kwargs,name", [
    (dict(n_agents=1), "n_agents"), (dict(money_per_agent=-1), "money_per_agent"),
    (dict(wage_min=50, wage_max=40), "wage"), (dict(revenue_rule="x"), "revenue_rule"),
    (dict(reach=1.5), "reach"), (dict(mobility=float("nan")), "mobility"),
    (dict(price_sensitivity=-1.0), "price_sensitivity"),
])
def test_bad_config_raises(kwargs, name):
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match=name):
        Economy(EconomyConfig(**kwargs), build_graph(1, "empty", rng), rng)

@pytest.mark.slow
def test_class_shares_match_wright():
    # Wright reports averages of about 71.2% workers, 12.3% capitalists, 16.6% unemployed
    # over 100 years. Here: 5 years of burn-in, then 10 years averaged.
    e = wright()
    recs = run(e, 180)[60:]
    shares = np.mean([r.class_counts[0] for r in recs], axis=0) / 1000
    assert shares[WORKERS] == pytest.approx(0.712, abs=0.05)
    assert shares[CAPITALISTS] == pytest.approx(0.123, abs=0.03)
    assert shares[UNEMPLOYED] == pytest.approx(0.166, abs=0.05)

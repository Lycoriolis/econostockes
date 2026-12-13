import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import SPENDING
from econostockes.shocks import constant_boost, step_schedule, run_with_schedule

def economy(kind="complete", k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, kind, rng), rng)

def history(recs, e):
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_boost_starts_at_one():
    assert economy().demand_boost.tolist() == [1.0] * 4

@pytest.mark.slow
def test_all_ones_changes_nothing():
    a = economy(kind="random", k=6, n=600, seed=3)
    b = economy(kind="random", k=6, n=600, seed=3)
    b.set_demand_boost(np.ones(6))
    ra = run(a, 24)
    rb = run_with_schedule(b, 24, lambda t: np.ones(6))
    assert history(ra, a) == history(rb, b)

def test_boost_pulls_spending_toward_the_market():
    plain, pushed = economy(seed=1), economy(seed=1)
    pushed.set_demand_boost(constant_boost(4, 2, 8.0))
    into = lambda recs: sum(int(r.flows[SPENDING][:, 2].sum()) for r in recs)
    # One month: over 24 months the price at the boosted market rises and cuts the ratio to
    # about 1.9-2.1 (measured, seeds 1-4); in the first month it is 2.4-3.1.
    assert into(run(pushed, 1)) > 2 * into(run(plain, 1))

def test_boost_below_one_pushes_spending_away():
    plain, starved = economy(seed=1), economy(seed=1)
    starved.set_demand_boost(constant_boost(4, 2, 0.125))
    into = lambda recs: sum(int(r.flows[SPENDING][:, 2].sum()) for r in recs)
    assert into(run(starved, 24)) < 0.5 * into(run(plain, 24))

def test_money_is_conserved_under_a_boost():
    e = economy(kind="random", k=6, n=600, mobility=0.3)
    e.set_demand_boost(constant_boost(6, 0, 8.0))
    assert all(r.total_money == 60_000 for r in run(e, 36))
    assert (e.money >= 0).all()

def test_boost_takes_effect_from_the_next_month():
    a, b = economy(seed=5), economy(seed=5)
    run(a, 6); run(b, 6)
    first_a = a.step_month()
    b.set_demand_boost(constant_boost(4, 1, 8.0))
    first_b = b.step_month()
    assert first_a.flows.tolist() != first_b.flows.tolist()

def test_setting_the_boost_draws_nothing():
    a, b = economy(seed=7), economy(seed=7)
    b.set_demand_boost(np.full(4, 3.0))     # the same factor everywhere changes no choice
    assert history(run(a, 12), a) == history(run(b, 12), b)

def test_the_caller_cannot_mutate_the_boost_in_place():
    e = economy()
    with pytest.raises(ValueError):
        e.demand_boost[0] = 5.0
    given = np.array([1.0, 2.0, 1.0, 1.0])
    e.set_demand_boost(given)
    given[1] = 9.0
    assert e.demand_boost[1] == 2.0

@pytest.mark.parametrize("bad", [np.ones(3), np.array([1, 0, 1, 1.0]), np.array([1, -2, 1, 1.0]),
                                 np.array([1, np.nan, 1, 1.0]), np.array([1, np.inf, 1, 1.0])])
def test_bad_boost_raises(bad):
    with pytest.raises(ValueError, match="boost"):
        economy().set_demand_boost(bad)

def test_step_schedule():
    s = step_schedule(4, 2, 3.0, start=5, end=8)
    assert [s(t)[2] for t in (0, 4, 5, 7, 8, 20)] == [1, 1, 3, 3, 1, 1]
    assert s(6).tolist() == [1, 1, 3, 1]
    forever = step_schedule(4, 0, 0.5, start=2, end=None)
    assert forever(1)[0] == 1 and forever(2)[0] == 0.5 and forever(999)[0] == 0.5

@pytest.mark.parametrize("kwargs,name", [
    (dict(node=4, factor=2.0, start=0, end=1), "node"),
    (dict(node=0, factor=0.0, start=0, end=1), "factor"),
    (dict(node=0, factor=2.0, start=3, end=3), "end"),
    (dict(node=0, factor=2.0, start=-1, end=1), "start"),
])
def test_bad_schedule_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        step_schedule(4, **kwargs)

def test_run_with_schedule_applies_the_boost_month_by_month():
    e = economy(seed=2)
    seen = []
    def schedule(t):
        seen.append(t)
        return constant_boost(4, 0, 2.0) if t >= 3 else np.ones(4)
    recs = run_with_schedule(e, 6, schedule)
    assert seen == [0, 1, 2, 3, 4, 5] and len(recs) == 6 and e.demand_boost[0] == 2.0

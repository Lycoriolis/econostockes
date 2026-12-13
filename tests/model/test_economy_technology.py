import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.system import SystemConfig

def economy(system=None, k=1, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "empty", rng), rng,
                   system=system)

def test_constant_returns_unchanged():
    a, b = economy(seed=3), economy(SystemConfig(scale_exponent=1.0), seed=3)
    ra, rb = run(a, 12), run(b, 12)
    assert [r.goods_sold.tolist() for r in ra] == [r.goods_sold.tolist() for r in rb]
    assert (b.firm_carry == 0).all()

def test_increasing_returns_raise_output_per_worker():
    flat, rising = economy(seed=1), economy(SystemConfig(scale_exponent=1.2), seed=1)
    per_worker = lambda recs: (sum(int(r.goods_sold.sum()) for r in recs)
                               / sum(int(r.class_counts[:, 1].sum()) for r in recs))
    assert per_worker(run(rising, 24)) > 1.05 * per_worker(run(flat, 24))

def test_output_carry_is_conserved():
    e = economy(SystemConfig(scale_exponent=0.9), seed=2)
    recs = run(e, 24)
    assert all(r.total_money == 40_000 for r in recs)
    assert ((e.firm_carry >= 0) & (e.firm_carry < 1)).all()

@pytest.mark.slow
def test_marginal_revenue_rule_caps_firm_share():
    # One seed is chaotic (a single run can go either way), so compare the mean largest firm
    # over several seeds; the rule lowers it (seeds 0-7: 205 under cash, 148 under the rule).
    def mean_top(rule):
        tops = []
        for seed in range(8):
            e = economy(SystemConfig(scale_exponent=1.3, hire_rule=rule), n=600, seed=seed)
            run(e, 60)
            tops.append(max(len(e.employees_of(a)) for a in range(600)))
        return sum(tops) / len(tops)
    assert mean_top("marginal_revenue") < mean_top("cash")

def test_marginal_revenue_never_exceeds_cash_rule_hiring():
    # The rule only adds a condition; with constant returns firms are never larger than under cash.
    cash = economy(n=600, seed=5)
    mr = economy(SystemConfig(hire_rule="marginal_revenue"), n=600, seed=5)
    run(cash, 1); run(mr, 1)
    assert sum(len(mr.employees_of(a)) for a in range(600)) <= \
        sum(len(cash.employees_of(a)) for a in range(600))

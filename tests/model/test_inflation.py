import numpy as np
import pytest

from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.inflation import (
    annual_growth, capitalist_closure_rate, credit_summary, inflation_series, net_gini,
    net_mobility, net_top_share, paired_gains, real_net_wealth, real_value_loss,
)
from econostockes.money import MoneyConfig


def economy(money=None, n=200, k=1, seed=0, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, None, None, money_config=money)


def test_real_value_loss_is_39_percent():
    assert real_value_loss(0.05, 10) == pytest.approx(0.3861, abs=1e-4)


def test_net_gini_allows_debt():
    assert net_gini(np.array([1.0, 1.0, 1.0])) == pytest.approx(0.0)
    assert net_gini(np.array([-1.0, 0.0, 4.0])) > net_gini(np.array([0.0, 0.0, 3.0]))
    with pytest.raises(ValueError):
        net_gini(np.array([-2.0, 1.0]))
    assert net_top_share(np.array([-1.0] * 99 + [199.0]), 0.01) == pytest.approx(199 / 100)


def test_annual_growth():
    assert annual_growth(1.01 ** np.arange(36)) == pytest.approx(12 * np.log(1.01))


def test_measures_on_a_credit_run():
    recs = run(economy(MoneyConfig(bank_enabled=True, price_response_enabled=True,
                                   bank_equity_init=0.1), n=300, k=3), 24)
    s = credit_summary(recs)
    assert {"firms_with_loan_share", "firm_default_rate", "median_dsr", "capital_ratio"} <= set(s)
    w = real_net_wealth(recs[-1]); assert w.shape == (300,) and np.isfinite(w).all()
    assert 0 <= net_mobility(recs, 3) <= 2
    assert set(inflation_series(recs)) == {
        "price_index", "inflation_month", "inflation_year", "money_stock", "loans",
        "bank_equity", "policy_rate"}
    assert 0 <= capitalist_closure_rate(recs) <= 1


def test_paired_gains_of_identical_runs_are_zero():
    a = run(economy(MoneyConfig(price_response_enabled=True), n=200), 6)
    b = run(economy(MoneyConfig(price_response_enabled=True), n=200), 6)
    g = paired_gains(a, b, 1, 5)
    assert len(g["decile"]) == 10 and all(x == 0 for x in g["decile"] if not np.isnan(x))
    assert set(g["class"]) == {"capitalists", "workers", "unemployed"}


def test_no_monetary_part_raises():
    rec = run(economy(), 2)[-1]
    with pytest.raises(ValueError):
        real_net_wealth(rec)


def test_closed_capitalist_owner_keeps_firm_debt_but_coop_does_not():
    import dataclasses
    from econostockes.system import COOPERATIVE, NO_FIRM
    rec = run(economy(MoneyConfig(bank_enabled=True, price_response_enabled=True,
                                  bank_equity_init=0.1), n=50), 3)[-1]
    m = rec.monetary
    debt = np.zeros(50, dtype=np.int64); debt[0] = 100; debt[1] = 100
    ftype = np.full(50, NO_FIRM); ftype[1] = COOPERATIVE
    m2 = dataclasses.replace(m, firm_debt=debt, agent_debt=np.zeros(50, dtype=np.int64),
                             agent_bank_payout=np.zeros(50, dtype=np.int64), price_index=1.0)
    r2 = dataclasses.replace(rec, monetary=m2, firm_type=ftype,
                             agent_welfare=np.zeros(50, dtype=np.int64))
    w = real_net_wealth(r2)
    assert w[0] == rec.agent_money[0] - 100 and w[1] == rec.agent_money[1]

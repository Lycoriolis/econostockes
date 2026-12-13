import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig, WAGE_TAX, PROFIT_TAX, WEALTH_TAX, ESTATE_TAX
from econostockes.record import SPENDING, WAGES

def economy(policy, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng, policy)

FLAT = PolicyConfig(income_tax_rate=0.2)

def test_money_is_conserved_with_taxes_and_welfare():
    e = economy(FLAT, mobility=0.3)
    for rec in run(e, 36):
        assert rec.total_money == 40_000
        assert rec.agent_money.sum() + rec.treasury == 40_000
    assert (e.money >= 0).all()

def test_taxes_are_collected_and_paid_out():
    e = economy(FLAT)
    recs = run(e, 36)
    assert sum(r.taxes[WAGE_TAX].sum() for r in recs) > 0
    assert sum(r.taxes[PROFIT_TAX].sum() for r in recs) > 0
    assert all(r.taxes[WEALTH_TAX].sum() == 0 and r.taxes[ESTATE_TAX].sum() == 0 for r in recs)
    collected = sum(int(r.taxes.sum()) for r in recs)
    paid = sum(int(r.welfare.sum()) for r in recs)
    assert collected == paid + recs[-1].treasury
    assert all(r.treasury < 400 for r in recs)      # only the indivisible remainder is kept

@pytest.mark.slow
def test_wage_tax_is_about_the_rate_times_the_wage_bill():
    e = economy(FLAT, n=1000)
    recs = run(e, 24)[6:]
    wages = sum(r.wage_bill for r in recs)
    tax = sum(int(r.taxes[WAGE_TAX].sum()) for r in recs)
    assert 0.18 * wages < tax <= 0.2 * wages         # rounding down loses under one coin a payment

TWO_BAND = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.5, income_tax_threshold=60)
UNEMPLOYED_ONLY = PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed")

@pytest.mark.slow
@pytest.mark.parametrize("policy", [FLAT, UNEMPLOYED_ONLY, TWO_BAND],
                         ids=["flat", "unemployed_only", "two_band"])
def test_inflow_outflow_taxes_and_welfare_explain_node_money(policy):
    e = economy(policy, k=6, n=600, mobility=0.3)
    before = np.bincount(e.home, weights=e.money, minlength=6).astype(np.int64)
    recs = run(e, 36)
    for rec in recs:
        total = rec.flows.sum(axis=0)
        change = total.sum(axis=0) - total.sum(axis=1) - rec.taxes.sum(axis=0) + rec.welfare
        assert change.tolist() == (rec.node_money - before).tolist()
        assert rec.total_money == 60_000 == rec.agent_money.sum() + rec.treasury
        assert (rec.agent_money >= 0).all()
        before = rec.node_money
    assert sum(int(r.welfare.sum()) for r in recs) > 0
    if policy is TWO_BAND:
        # the high band was used: a flat 0.1 would take at most a tenth of the wage bill
        wage_tax = sum(int(r.taxes[WAGE_TAX].sum()) for r in recs)
        assert wage_tax > 0.1 * sum(r.wage_bill for r in recs)

@pytest.mark.parametrize("policy", [FLAT, UNEMPLOYED_ONLY], ids=["all", "unemployed_only"])
def test_agent_welfare_records_the_payout(policy):
    e = economy(policy, k=3, n=200)
    original = e._welfare_step
    before_payout = []
    def spy():
        before_payout.append(e.money.copy())
        original()
    e._welfare_step = spy
    recs = run(e, 12)
    assert len(before_payout) == len(recs)
    for rec, money_before in zip(recs, before_payout):
        assert rec.agent_welfare.dtype == np.int64 and rec.agent_welfare.shape == (200,)
        assert rec.agent_welfare.sum() == rec.welfare.sum()
        assert ((rec.agent_money - rec.agent_welfare) == money_before).all()
        assert (rec.agent_money - rec.agent_welfare >= 0).all()
        assert np.bincount(rec.agent_home, weights=rec.agent_welfare,
                           minlength=3).astype(np.int64).tolist() == rec.welfare.tolist()
    assert sum(int(r.welfare.sum()) for r in recs) > 0
    first = e.step_month()
    first_welfare = first.agent_welfare.copy()
    e.step_month()
    assert np.array_equal(first.agent_welfare, first_welfare)   # a copy, not a view

def test_agent_welfare_is_zero_without_a_policy():
    e = economy(None, k=3, n=200)
    for rec in run(e, 6):
        assert rec.agent_welfare.dtype == np.int64 and rec.agent_welfare.shape == (200,)
        assert not rec.agent_welfare.any()

def test_agent_welfare_is_reset_each_month():
    e = economy(FLAT, k=1, n=50)
    e.treasury = 5_000          # 100 a head paid at the end of this month
    first = e.step_month()
    assert first.agent_welfare.min() >= 100
    second = e.step_month()     # only this month's tax is paid out now
    assert second.agent_welfare.sum() == second.welfare.sum() < first.welfare.sum()

def test_welfare_to_all_is_equal_per_head():
    e = economy(FLAT, k=1, n=200)
    e.treasury = 1_003          # the policy is active, so the payout step runs
    rec = e.step_month()
    assert rec.welfare.sum() % 200 == 0
    assert rec.treasury < 200

def test_welfare_to_the_unemployed_only():
    # Five agents on two nodes (agent i lives at node i mod 2): agent 0 (node 0) employs
    # agent 1 (node 1); agents 2 (node 0), 3 (node 1) and 4 (node 0) are unemployed.
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=5), build_graph(2, "complete", rng), rng,
                PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed"))
    e._hire(0, 1)
    e.treasury = 100
    before = e.money.copy()
    e._welfare_step()
    # 100 coins over 3 unemployed: 33 each, 1 coin left in the treasury.
    assert (e.money - before).tolist() == [0, 0, 33, 33, 33]
    assert e.treasury == 1
    assert e._welfare.tolist() == [66, 33]          # node 0: agents 2 and 4; node 1: agent 3
    assert e._agent_welfare.tolist() == [0, 0, 33, 33, 33]
    assert e.total_money() == 5 * 100 + 100

def test_treasury_keeps_the_money_when_nobody_is_eligible():
    policy = PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed")
    e = economy(policy, k=1, n=50)
    e.treasury = 500
    # with a fresh economy everyone is unemployed at first, so force the empty case directly
    assert e._pay_welfare(eligible=np.zeros(50, dtype=bool)) == 0 and e.treasury == 500

@pytest.mark.slow
def test_high_band_taxes_profits_harder():
    low = economy(PolicyConfig(income_tax_rate=0.1), n=1000)
    high = economy(PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.6,
                                income_tax_threshold=200), n=1000)
    t_low = sum(int(r.taxes[PROFIT_TAX].sum()) for r in run(low, 36))
    t_high = sum(int(r.taxes[PROFIT_TAX].sum()) for r in run(high, 36))
    assert t_high > 1.5 * t_low


# ----- hand-built cases ---------------------------------------------------------------

def two_node_economy(policy):
    """Two agents on two connected nodes: agent 0 lives at node 0, agent 1 at node 1."""
    rng = np.random.default_rng(0)
    graph = build_graph(2, "complete", rng)
    # wage_min == wage_max, so the drawn wage is exactly 50
    config = EconomyConfig(n_agents=2, money_per_agent=100, wage_min=50, wage_max=50)
    return Economy(config, graph, rng, policy)

def test_wage_tax_by_hand():
    e = two_node_economy(FLAT)
    e._hire(0, 1)                 # agent 0 (node 0) employs agent 1 (node 1)
    e._wage_payment_rule(0)
    # gross wage 50; tax floor(0.2 * 50) = 10 to the treasury; worker gets 40.
    assert e.money.tolist() == [50, 140]
    assert e.treasury == 10
    assert e._wage_bill == 50 and e._agent_wages_paid[0] == 50 and e._agent_wage_income[1] == 50
    assert e._flows[WAGES, 0, 1] == 40          # net coins reaching the worker's node
    # The tax leaves node 0 (the employer's money): node 0 changes by -50 = -40 - 10,
    # node 1 by +40, so the tax is attributed to the employer's home for the identity.
    assert e._taxes[WAGE_TAX].tolist() == [10, 0]
    assert e.total_money() == 200

def test_profit_tax_by_hand():
    e = two_node_economy(FLAT)
    # Agent 0 at node 0 owns 3 units; agent 1 (node 1) spent 100 coins at node 0;
    # agent 0 paid 30 in wages this month (bookkeeping only).
    e.money[1] -= 100
    e._spent[0] = 100
    e._spent_from[1, 0] = 100
    e._spenders[0] = {1: 100}
    e.goods = {0: 3}
    e._agent_wages_paid[0] = 30
    e._clear_markets()
    # revenue 100, profit 100 - 30 = 70, tax floor(0.2 * 70) = 14; owner keeps 86.
    assert e.money.tolist() == [186, 0]
    assert e.treasury == 14
    assert e._revenue == 100 and e._agent_revenue[0] == 100
    assert e._taxes[PROFIT_TAX].tolist() == [14, 0]
    assert e._flows[SPENDING, 1, 0] == 100
    assert e.total_money() == 200

def test_profit_tax_is_zero_on_a_loss():
    e = two_node_economy(FLAT)
    e.money[1] -= 20
    e._spent[0] = 20
    e._spent_from[1, 0] = 20
    e._spenders[0] = {1: 20}
    e.goods = {0: 1}
    e._agent_wages_paid[0] = 50   # revenue 20 < wages 50: no profit, no tax
    e._clear_markets()
    assert e.money.tolist() == [120, 80] and e.treasury == 0

class _ScriptedRng:
    """Stands in for the generator in a wage payment: returns scripted values in order and
    records the arguments of each `integers` call."""

    def __init__(self, values):
        self.values = list(values)
        self.calls = []

    def integers(self, *args):
        self.calls.append(args)
        return self.values.pop(0)

@pytest.mark.parametrize("employer_money, short_draw, paid, tax", [
    # Employer holds 30 < the drawn wage 50, so the wage is redrawn from [0, 30]; the script
    # returns 25: tax floor(0.2 * 25) = 5, the worker gets 20, the employer keeps 30 - 25 = 5.
    (30, 25, 25, 5),
    # Employer holds 4: redraw from [0, 4] returns 4: tax floor(0.8) = 0, the worker gets 4.
    (4, 4, 4, 0),
    # Employer holds 30 but the redraw from [0, 30] returns 0: nothing moves, no tax.
    (30, 0, 0, 0),
    # Employer holds 0: the redraw from [0, 0] can only be 0.
    (0, 0, 0, 0),
])
def test_short_pay_wage_with_tax_by_hand(employer_money, short_draw, paid, tax):
    e = two_node_economy(FLAT)
    e._hire(0, 1)
    e.money[0] = employer_money
    e.rng = _ScriptedRng([50, short_draw])
    e._wage_payment_rule(0)
    # first draw from [50, 50] (integers(50, 51)); then the redraw from [0, m_a]
    assert e.rng.calls == [(50, 51), (employer_money + 1,)]
    assert e.money.tolist() == [employer_money - paid, 100 + paid - tax]
    assert e.treasury == tax
    assert e._wage_bill == paid and e._agent_wages_paid[0] == paid
    assert e._agent_wage_income[1] == paid
    assert e._flows[WAGES, 0, 1] == paid - tax
    assert e._taxes[WAGE_TAX].tolist() == [tax, 0]
    assert e.total_money() == employer_money + 100

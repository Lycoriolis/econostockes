import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import CAPITALISTS, WORKERS
from econostockes.policy import PolicyConfig, N_TAXES

def economy(policy=None, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng, policy)

def history(e, months=24):
    recs = run(e, months)
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_default_policy_equals_no_policy():
    assert history(economy()) == history(economy(PolicyConfig()))

def test_record_has_policy_and_return_fields():
    e = economy()
    for rec in run(e, 12):
        assert rec.treasury == 0 and rec.deaths == 0
        assert rec.taxes.shape == (N_TAXES, 4) and rec.taxes.sum() == 0
        assert rec.welfare.shape == (4,) and rec.welfare.sum() == 0
        assert rec.agent_revenue.shape == (400,) and rec.agent_revenue.sum() == rec.revenue
        assert rec.agent_wages_paid.sum() == rec.wage_bill
        assert rec.agent_wage_income.sum() == rec.wage_bill

def test_wright_mode_return_fields_add_up():
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=300, revenue_rule="wright"),
                build_graph(1, "empty", rng), rng)
    recs = run(e, 12)
    assert any(r.revenue > 0 for r in recs)
    for rec in recs:
        assert rec.agent_revenue.sum() == rec.revenue
        assert rec.agent_wages_paid.sum() == rec.wage_bill
        assert rec.agent_wage_income.sum() == rec.wage_bill

def test_revenue_goes_to_firm_owners_and_wage_income_to_workers():
    e = economy(n=600)
    recs = run(e, 24)
    assert all((r.agent_revenue >= 0).all() and (r.agent_wages_paid >= 0).all() for r in recs)
    # Firms hire and fire inside the month, so an agent's class at month end need not be the
    # role it had when it was paid. The per-agent property is therefore not exact; what holds
    # is that most revenue ends with month-end capitalists and most wage income with
    # month-end workers (measured here: about 89% of revenue and 76% of wage income; the
    # rest goes to agents fired, or who fired their last employee, later in the month).
    revenue = sum(int(r.agent_revenue.sum()) for r in recs)
    to_capitalists = sum(int(r.agent_revenue[r.agent_class == CAPITALISTS].sum()) for r in recs)
    income = sum(int(r.agent_wage_income.sum()) for r in recs)
    to_workers = sum(int(r.agent_wage_income[r.agent_class == WORKERS].sum()) for r in recs)
    assert revenue > 0 and income > 0
    assert to_capitalists >= 0.8 * revenue
    assert to_workers >= 0.7 * income


def test_return_arrays_are_copies_and_reset_monthly():
    e = economy()
    first = e.step_month()
    kept = first.agent_wages_paid.copy()
    second = e.step_month()
    assert np.array_equal(first.agent_wages_paid, kept)
    assert second.agent_wages_paid.sum() == second.wage_bill

def test_total_money_counts_the_treasury():
    e = economy()
    e.treasury = 123
    assert e.total_money() == 40_000 + 123

def test_active_policy_is_rejected_in_wright_mode():
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="policy"):
        Economy(EconomyConfig(n_agents=100, revenue_rule="wright"), build_graph(1, "empty", rng),
                rng, PolicyConfig(wealth_tax_rate=0.01))

"""Spec 4.5 (`cash_interest_income`): unpaid interest is held in suspense, income only when paid."""

import numpy as np
import pytest
from econostockes.bank import Bank
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, monthly_rate_ppb
from econostockes.policy import PolicyConfig
from econostockes.system import CAPITALIST, COOPERATIVE, SystemConfig


def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system, money_config=money)


HH = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.1,
                 cash_interest_income=True)
HH_OFF = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.1)
FIRM = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1,
                   cash_interest_income=True)
DEATH = PolicyConfig(death_rate=0.5, estate_tax_rate=0.5)


def keep(e, agent, money, other=1):
    """`agent` holds `money`; `other` takes the difference, so the money stock is kept."""
    e.money[other] += e.money[agent] - money; e.money[agent] = money


# ----- the bank's books -------------------------------------------------------------

def test_suspend_leaves_the_books():
    b = Bank(equity=100, n_agents=3)
    loan = b.lend_household(0, 50, 0, 10); b.lend_firm(1, 40)
    e0, l0, out0 = b.equity, b.loans, b.coins_out
    b.household_suspend(loan, 3); b.firm_suspend(1, 2)
    assert b.identity_gap() == 0 and (b.equity, b.loans, b.coins_out) == (e0, l0, out0)
    assert b.month.interest_suspended == 5 and loan.suspense == 3 and b.firm_suspense[1] == 2
    assert b.household_debt(0) == 53 and b.household_debts()[0] == 53
    assert b.month.interest_capitalised == 0 and b.profit() == 0


def test_paid_suspense_is_income_then():
    b = Bank(equity=100, n_agents=3)
    loan = b.lend_household(0, 50, 0, 10); b.household_suspend(loan, 5)
    b.household_payment(0, loan, 0, 0, suspense=5)
    assert b.equity == 105 and b.month.interest_paid == 5 and loan.suspense == 0
    assert b.loans == 50 and b.identity_gap() == 0 and b.household_debt(0) == 50
    b.lend_firm(1, 40); b.firm_suspend(1, 4); b.firm_payment(1, 1, 0, suspense=4)
    assert b.equity == 110 and b.month.interest_paid == 10 and b.firm_suspense[1] == 0
    with pytest.raises(ValueError, match="suspense"):
        b.household_payment(0, loan, 0, 0, suspense=1)
    with pytest.raises(ValueError, match="suspense"):
        b.firm_payment(1, 0, 0, suspense=1)


def test_loan_closes_only_without_principal_and_suspense():
    b = Bank(equity=100, n_agents=2)
    loan = b.lend_household(0, 5, 0, 1); b.household_suspend(loan, 2)
    b.household_payment(0, loan, 0, 5, suspense=2)
    assert 0 not in b.hh_loans and b.identity_gap() == 0


def test_instalments_due_counts_suspense():
    b = Bank(equity=100, n_agents=2)
    loan = b.lend_household(0, 3, 0, 1)            # instalment 3
    assert b.instalments_due(0) == 3
    loan.instalment = 10; b.household_suspend(loan, 4)
    assert b.instalments_due(0) == 7


def test_write_off_cancels_suspense():
    b = Bank(equity=100, n_agents=3)
    loan = b.lend_household(0, 50, 0, 10); b.household_suspend(loan, 6)
    assert b.household_write_off(0) == 50
    assert b.equity == 50 and b.loans == 0 and b.month.interest_cancelled == 6
    b.lend_firm(1, 40); b.firm_suspend(1, 3)
    assert b.firm_write_off(1) == 40
    assert b.equity == 10 and b.firm_suspense[1] == 0 and b.month.interest_cancelled == 9
    assert b.month.firm_write_offs == 40 and b.month.hh_write_offs == 50
    assert b.identity_gap() == 0


# ----- step 4 -----------------------------------------------------------------------

def borrow_90(e):
    """Agent 0 borrows 90 at 12%/yr over 24 months (instalment 5) and holds 100 coins."""
    e._income_last[0] = 50; keep(e, 0, 10); e._household_borrowing()


def test_missed_month_suspends_not_capitalises():
    for cfg, principal, suspense in ((HH, 90, 1), (HH_OFF, 91, 0)):
        e = economy(cfg); borrow_90(e); keep(e, 0, 0)
        e._household_instalments(); e._household_instalments()  # 0.9 + 0.9: 1 whole coin
        loan, = e.bank.hh_loans[0]
        assert loan.principal == principal and loan.suspense == suspense
        assert e.bank.household_debt(0) == 91 and e.money_identity_gap() == 0
        m = e.bank.month
        if cfg.cash_interest_income:
            assert m.interest_capitalised == 0 and m.interest_suspended == 1
        else:
            assert m.interest_capitalised == 1 and m.interest_suspended == 0


def test_next_paid_month_pays_suspense_before_principal():
    e = economy(HH); borrow_90(e); keep(e, 0, 0)
    e._household_instalments(); e._household_instalments()       # suspense 1, milli 800
    keep(e, 0, 100); e.bank.start_month(); e._household_instalments()  # 1 coin accrues
    loan, = e.bank.hh_loans[0]
    # due 5: interest 1, suspense 1, principal 3
    assert e.money[0] == 95 and loan.suspense == 0 and loan.principal == 87
    assert e.bank.month.interest_paid == 2 and e.bank.month.principal_repaid == 3
    assert e.bank.hh_missed[0] == 0 and e.money_identity_gap() == 0


def test_interest_above_the_instalment_is_suspended():
    e = economy(HH); borrow_90(e); loan, = e.bank.hh_loans[0]
    loan.instalment = 1; loan.milli = 1500        # 2 coins accrue, the instalment pays 1
    e._household_instalments()
    assert loan.principal == 90 and loan.suspense == 1 and e.money[0] == 99
    assert e.bank.month.interest_capitalised == 0 and e.money_identity_gap() == 0


def test_charge_off_cancels_the_suspense():
    e = economy(HH); borrow_90(e); keep(e, 0, 0)
    for month in range(3):
        e.month = month; e._household_instalments()
    assert e.bank.household_debt(0) == 0 and e.bank.month.hh_chargeoffs == 1
    assert e.bank.month.hh_write_offs == 90 and e.bank.month.interest_cancelled == 2
    assert e.money_identity_gap() == 0


# ----- death ------------------------------------------------------------------------

def loan_with_suspense(e, estate):
    """Agent 0 owes principal 100, suspense 9 and 1 whole coin of accrued interest, and holds
    `estate` coins."""
    loan = e.bank.lend_household(0, 100, monthly_rate_ppb(0.12), 24); e.money[0] += 100
    loan.milli = 1000; e.bank.household_suspend(loan, 9)
    keep(e, 0, estate)


def test_death_with_suspense():
    e = economy(HH, policy=DEATH); loan_with_suspense(e, 40); e._die(0)
    m = e.bank.month
    assert m.interest_paid == 1 + 9 and m.principal_repaid == 30
    assert m.hh_write_offs == 70 and m.interest_cancelled == 0
    assert e.bank.household_debt(0) == 0 and e.money[0] == 0 and e.money_identity_gap() == 0
    e = economy(HH, policy=DEATH); loan_with_suspense(e, 5); e._die(0)
    m = e.bank.month
    assert m.interest_paid == 1 + 4 and m.principal_repaid == 0
    assert m.hh_write_offs == 100 and m.interest_cancelled == 5
    assert e.bank.household_debt(0) == 0 and e.money_identity_gap() == 0


# ----- step 10 and co-op recovery ---------------------------------------------------

def firm(e, head=0, staff=(1,), money=0, sales=1000, wages=600):
    for w in staff: e._hire(head, w)
    e.money[2] += e.money[head] - money
    e.firm_type[head] = CAPITALIST; e.money[head] = money
    e._revenue_last[head] = sales; e._wages_paid_last[head] = wages; e._founded_month[head] = -1


def borrowed(e, amount, keep_):
    e.bank.lend_firm(0, amount); e.money[0] += amount
    e.money[2] += e.money[0] - keep_; e.money[0] = keep_


def test_firm_roll_and_default_suspend():
    # nothing in the account, the test passes: rolled, the interest suspended
    e = economy(FIRM); firm(e); borrowed(e, 20, keep_=0); e.bank.firm_milli[0] = 999
    e._agent_revenue[0] = 1000; e._agent_wages_paid[0] = 0; e._firm_repayments()
    assert e.bank.firm_debt[0] == 20 and e.bank.firm_suspense[0] == 1
    assert e.bank.month.interest_capitalised == 0 and e.bank.month.firm_defaults == 0
    assert e.money_identity_gap() == 0
    # next month the account pays interest, suspense, then principal
    e.bank.start_month(); e.money[2] -= 100; e.money[0] += 100; e._firm_repayments()
    assert e.bank.firm_debt[0] == 0 and e.bank.firm_suspense[0] == 0
    assert e.bank.month.interest_paid == 1 and e.money[0] == 79 and e.money_identity_gap() == 0
    # nothing in the account, fails the test: the interest is suspended, then cancelled
    e = economy(FIRM); firm(e); borrowed(e, 100, keep_=0); e.bank.firm_milli[0] = 999
    e._agent_revenue[0] = 0; e._firm_repayments()
    m = e.bank.month
    assert m.firm_defaults == 1 and m.firm_write_offs == 100 and m.interest_cancelled == 1
    assert m.interest_suspended == 1 and m.interest_capitalised == 0
    assert e.bank.firm_suspense[0] == 0 and e.bank.firm_debt[0] == 0
    assert e.money_identity_gap() == 0


def test_rollover_test_counts_the_suspense():
    # cash flow 17: PD 0.0028 on owed 20 rolls, PD 0.0067 on owed 20 + 2 of suspense defaults
    for suspense, rolled in ((0, True), (2, False)):
        e = economy(FIRM); firm(e); borrowed(e, 20, keep_=0)
        if suspense:
            e.bank.firm_suspend(0, suspense)
        e._agent_revenue[0] = 17; e._agent_wages_paid[0] = 0; e._firm_repayments()
        assert (e.bank.month.firm_defaults == 0) == rolled and e.money_identity_gap() == 0


def test_coop_recovery_takes_suspense_first():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 1, 0)))
    e._hire(0, 1); e.firm_type[0] = COOPERATIVE
    e.bank.lend_firm(0, 50); e.bank.firm_suspend(0, 5)
    e.firm_cash[0] = 30; e.money[2] += 20
    e._dissolve(0)
    m = e.bank.month
    assert m.interest_paid == 5 and m.principal_repaid == 25 and m.firm_write_offs == 25
    assert m.interest_cancelled == 0 and e.bank.firm_suspense[0] == 0
    assert e.money_identity_gap() == 0


# ----- whole runs -------------------------------------------------------------------

BANK = dict(bank_enabled=True, price_response_enabled=True)


def test_identity_monthly_with_suspense():
    pol = PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed", death_rate=0.01,
                       estate_tax_rate=0.3)
    e = economy(MoneyConfig(**BANK, cash_interest_income=True), n=200, k=3, policy=pol,
                system=SystemConfig(firm_type_weights=(0.8, 0.15, 0.05)))
    recs = run(e, 24)
    m_last, e_last = 200 * 100, e.bank.equity0
    for r in recs:
        m = r.monetary
        assert m.identity_gap == 0 and m.interest_capitalised == 0
        assert m.money_change == m.money_stock - m_last
        parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax
                 + m.bank_payout + m.legal_costs - m.recap_from_treasury + m.issued
                 - m.withdrawn)
        assert m.money_change == parts
        equity_parts = (m.interest_paid - m.firm_write_offs - m.hh_write_offs - m.legal_costs
                        - m.bank_tax - m.bank_payout + m.recap_from_treasury + m.recap_created)
        assert m.bank_equity - e_last == equity_parts
        m_last, e_last = m.money_stock, m.bank_equity
    assert sum(r.monetary.interest_suspended for r in recs) > 0
    assert sum(r.monetary.interest_paid for r in recs) > 0
    # invariant: suspense only on a loan with principal
    assert all(x.principal > 0 for loans in e.bank.hh_loans.values() for x in loans)
    assert not np.any((e.bank.firm_suspense > 0) & (e.bank.firm_debt == 0))


def test_risk_premium_counts_the_suspense():
    # the premium's PD is on what the firm owes, balance + suspense, as in the rollover test
    from econostockes.money import risk_premium
    rates = []
    for suspense in (0, 60):
        e = economy(FIRM); firm(e, sales=1000, wages=600); borrowed(e, 200, keep_=0)
        if suspense:
            e.bank.firm_suspend(0, suspense)
        e._agent_revenue[0] = 1000; e._agent_wages_paid[0] = 0
        base = e._base_firm_rate_ppb()
        cfg = e.money_config
        pd = min(e._firm_pd(400, 200 + suspense, base), cfg.firm_pd_target)
        assert 0 < pd < cfg.firm_pd_target
        e._firm_repayments()
        want = monthly_rate_ppb(e.policy_rate + cfg.firm_spread + risk_premium(pd))
        assert e.bank.firm_rate_ppb[0] == want and e.money_identity_gap() == 0
        rates.append(int(e.bank.firm_rate_ppb[0]))
    assert rates[1] > rates[0]

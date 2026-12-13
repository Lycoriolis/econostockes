import pytest
from econostockes.bank import Bank
from econostockes.money import MoneyConfig, monthly_rate_ppb

def test_every_operation_keeps_the_books():
    b = Bank(equity=100, n_agents=5)
    b.lend_firm(0, 50); b.firm_payment(0, interest=2, principal=30)
    loan = b.lend_household(1, 90, monthly_rate_ppb(0.12), 24)
    assert loan.instalment == 5 and b.loans == 110
    b.household_payment(1, loan, interest=1, principal=4); b.household_capitalise(loan, 1)
    b.firm_write_off(0); b.pay_out(3, "payout"); b.recapitalise(from_treasury=5, created=7)
    assert b.identity_gap() == 0 and b.loans == 87 and b.firm_debt[0] == 0
    assert b.equity == 100 + 2 + 1 + 1 - 20 - 3 + 12 and b.created == 7
    assert b.month.new_loans == 140 and b.month.bank_failures == 1

def test_paid_off_loan_is_removed():
    b = Bank(equity=10, n_agents=2)
    loan = b.lend_household(0, 5, 0, 1)
    b.household_payment(0, loan, interest=0, principal=5)
    assert b.hh_loans.get(0, []) == [] and b.household_debt(0) == 0

@pytest.mark.parametrize("call", [
    lambda b: b.lend_firm(0, -1), lambda b: b.firm_payment(0, 0, 1), lambda b: b.pay_out(-2, "tax"),
    lambda b: b.pay_out(1, "gift")])
def test_bad_amounts_raise(call):
    with pytest.raises(ValueError):
        call(Bank(equity=10, n_agents=2))

def test_room_tightens_with_bad_debt():
    b = Bank(equity=80, n_agents=2)
    assert b.room(MoneyConfig()) == 1000 and b.bad_debt_share() == 0.0
    b.lend_firm(0, 100); b.firm_write_off(0)
    assert b.bad_debt_share() == pytest.approx(1.0)
    assert b.equity < 0 and b.room(MoneyConfig()) == 0

def test_window_and_start_month():
    b = Bank(equity=1000, n_agents=2)
    b.lend_firm(0, 100); b.firm_write_off(0)
    b.start_month(); b.start_month(); b.start_month()
    assert b.bad_debt_share() == 0.0 and b.month.new_loans == 0
    b.lend_firm(1, 10)
    b.start_month()
    assert b.firm_had_debt.tolist() == [False, True]

def test_accrual_keeps_milli_and_pay_out_allows_negative_equity():
    b = Bank(equity=1, n_agents=1)
    b.lend_firm(0, 1000); b.firm_rate_ppb[0] = monthly_rate_ppb(0.006)  # 0.5 coin a month
    assert [b.accrue_firm(0) for _ in range(4)] == [0, 1, 0, 1]
    b.pay_out(5, "legal")
    assert b.equity == -4 and b.month.legal_costs == 5 and b.identity_gap() == 0

def test_public_recapitalisation_counts_an_episode_only_from_positive_equity():
    b = Bank(equity=100, n_agents=2)
    b.start_month()
    b.lend_firm(0, 100); b.firm_write_off(0)
    assert b.equity == 0 and b.equity_start == 100
    b.recapitalise(from_treasury=4, created=0)
    assert b.month.bank_failures == 1 and b.month.failure_episodes == 1
    b.start_month()  # begins at equity 4 > 0: a new failure is a new episode
    b.recapitalise(from_treasury=0, created=1)
    assert b.month.failure_episodes == 1
    b.equity = 0  # a bank that begins a month at equity <= 0 and is recapitalised again
    b.start_month()
    b.recapitalise(from_treasury=0, created=1)
    assert b.month.bank_failures == 1 and b.month.failure_episodes == 0


def test_first_failure_after_losses_reach_exactly_zero_is_an_episode():
    # whole-coin losses can leave a bank at exactly 0 without failing; its first failure from
    # there is a new episode, its repeat failures at 0 are not
    b = Bank(equity=10, n_agents=2)
    b.start_month()
    b.pay_out(10, "premium")
    b.start_month()  # begins at 0, never failed
    b.recapitalise(from_treasury=0, created=0)
    assert b.month.bank_failures == 1 and b.month.failure_episodes == 1
    b.start_month()  # still 0: the same episode
    b.recapitalise(from_treasury=0, created=0)
    assert b.month.bank_failures == 1 and b.month.failure_episodes == 0

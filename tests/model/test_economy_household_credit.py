import numpy as np
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, monthly_rate_ppb
from econostockes.policy import PolicyConfig


def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system, money_config=money)


HH = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.1)


# ----- Task 7: household credit and death -------------------------------------------

def keep(e, money):
    """Agent 0 holds `money`; agent 1 takes the difference, so the money stock is kept."""
    e.money[1] += e.money[0] - money; e.money[0] = money


def test_household_borrows_to_its_target():
    e = economy(HH); e._income_last[0] = 50; keep(e, 10)
    e._household_borrowing()
    loan, = e.bank.hh_loans[0]
    assert e.money[0] == 100 and loan.principal == 90 and loan.instalment == 5
    assert e.money_identity_gap() == 0


def test_payment_cap_binds():
    e = economy(HH); e._income_last[0] = 50; e.money[0] = 0
    e.bank.lend_household(0, 100, monthly_rate_ppb(0.12), 24); e.bank.hh_loans[0][0].instalment = 18
    e._household_borrowing()
    assert e.bank.household_debt(0) == 100 + 42


def test_debt_cap_binds():
    e = economy(HH); e._income_last[0] = 50; e.money[0] = 0
    e.bank.lend_household(0, 140, 0, 24)  # instalment 6: the payment cap allows far more
    e._household_borrowing()
    assert e.bank.household_debt(0) == 150


def test_no_loan_without_income_when_banned_or_above_trigger():
    e = economy(HH); e._income_last[0] = 0; e.money[0] = 0
    e._income_last[1] = 50; e.bank.ban_until[1] = 99; e.money[1] = 0
    e._income_last[2] = 50; e.money[2] = 60
    e._household_borrowing()
    assert e.bank.loans == 0 and e.money[0] == 0


def test_bank_room_limits_the_loan():
    e = economy(MoneyConfig(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.0))
    e._income_last[0] = 50; e.money[0] = 10
    e._household_borrowing()
    assert e.bank.loans == 0 and 0 not in e.bank.hh_loans


def test_rate_is_policy_rate_plus_spread():
    e = economy(HH); e.policy_rate = 0.05; e._income_last[0] = 50; e.money[0] = 10
    e._household_borrowing()
    assert e.bank.hh_loans[0][0].rate_ppb == monthly_rate_ppb(0.15)


def borrow_90(e):
    """Agent 0 borrows 90 at 12%/yr over 24 months (instalment 5) and holds 100 coins."""
    e._income_last[0] = 50; keep(e, 10); e._household_borrowing()


def move_out(e, money):
    keep(e, money)


def test_instalment_paid_interest_first():
    e = economy(HH); borrow_90(e)
    e._household_instalments()   # 0.9 coin of interest accrues: 0 whole coins, all 5 principal
    assert e.money[0] == 95 and e.bank.household_debt(0) == 85
    assert e._agent_instalments[0] == 5 and e.money_identity_gap() == 0


def test_instalments_and_charge_off():
    e = economy(HH); borrow_90(e); move_out(e, 0)
    for month in range(3):
        e.month = month; e._household_instalments()
    assert e.bank.household_debt(0) == 0 and e.bank.month.hh_chargeoffs == 1
    assert e.bank.ban_until[0] == 2 + 60 and e.money_identity_gap() == 0
    assert e.bank.hh_missed[0] == 0


def test_missed_count_resets_after_a_payment():
    e = economy(HH); borrow_90(e); move_out(e, 0)
    e._household_instalments(); e._household_instalments()   # 1 coin of interest capitalised
    e.money[0] = 100; e.money[1] -= 100; e._household_instalments()
    assert e.bank.hh_missed[0] == 0 and e.money[0] == 95 and e.bank.household_debt(0) == 87


def test_hiring_test_is_net_of_consumer_debt():
    e = economy(HH); e.money[:] = 0; e.money[2] = 80
    e.bank.lend_household(2, 60, 0, 24)
    e._hiring_rule(3)
    assert e.employer[3] == -1


def test_firing_test_is_net_of_consumer_debt():
    e = economy(HH)
    e._hire(0, 1); e._hire(0, 2)
    move_out(e, 100); e.bank.lend_household(0, 150, 0, 24)   # debt above money: keeps nobody
    e._firing_rule(0)
    assert e.employees_of(0) == []


DEATH = PolicyConfig(death_rate=0.5, estate_tax_rate=0.5)


def test_death_pays_the_bank_first():
    e = economy(HH, policy=DEATH); borrow_90(e)          # no interest accrued yet: claim 90
    e._die(0)
    assert e.money[0] == 5 and e.treasury == 5          # estate 10, tax 5, heir 5
    assert e.bank.household_debt(0) == 0 and e.money_identity_gap() == 0


def test_death_with_debt_above_estate():
    e = economy(HH, policy=DEATH); borrow_90(e); move_out(e, 30)
    e.bank.hh_missed[0] = 2; e.bank.ban_until[0] = 50
    e._die(0)
    assert e.money[0] == 0 and e.treasury == 0 and e.bank.month.hh_write_offs == 60
    assert e.bank.hh_missed[0] == 0 and not e.bank.banned(0, 1) and e.money_identity_gap() == 0


def test_heir_starts_without_a_ban_whichever_credit_is_on():
    for firm_on, hh_on in ((True, False), (True, True), (False, False)):
        cfg = MoneyConfig(bank_enabled=True, bank_equity_init=0.1,
                          firm_credit_enabled=firm_on, hh_credit_enabled=hh_on)
        e = economy(cfg, policy=DEATH)
        e.bank.hh_missed[0] = 2; e.bank.ban_until[0] = 50
        e._die(0)
        assert e.bank.hh_missed[0] == 0 and e.bank.ban_until[0] == 0 and not e.bank.banned(0, 1)
        assert e.money_identity_gap() == 0


def test_death_claim_counts_whole_coins_of_accrued_interest():
    e = economy(HH, policy=DEATH); borrow_90(e)
    e.bank.lend_household(0, 10, 0, 24); e.money[0] += 10   # money 110
    e.bank.hh_loans[0][0].milli = 600; e.bank.hh_loans[0][1].milli = 500
    e._die(0)
    # claim 100 + 1 coin of interest; estate 9, tax 4, heir 5
    assert e.bank.month.interest_paid == 1 and e.money[0] == 5 and e.treasury == 4
    assert e.money_identity_gap() == 0


def test_identity_every_month_with_household_credit():
    pol = PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed", death_rate=0.01,
                       estate_tax_rate=0.3)
    recs = run(economy(HH, n=300, k=3, policy=pol), 24)
    assert all(r.monetary.identity_gap == 0 for r in recs)
    assert max(r.monetary.households_with_debt for r in recs) > 0


def test_household_credit_off_changes_nothing():
    pol = PolicyConfig(death_rate=0.02, estate_tax_rate=0.3)
    off = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, hh_credit_enabled=False,
                      price_response_enabled=True)
    ref = MoneyConfig(price_response_enabled=True)
    a, b = economy(off, policy=pol), economy(ref, policy=pol)
    run(a, 12); run(b, 12)
    assert np.array_equal(a.money, b.money) and np.array_equal(a.employer, b.employer)

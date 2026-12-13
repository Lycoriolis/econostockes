import numpy as np
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, monthly_rate_ppb
from econostockes.system import CAPITALIST, COOPERATIVE, STATE, SystemConfig


def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system, money_config=money)


FIRM = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1)


def firm(e, head=0, staff=(1,), money=0, sales=1000, wages=600):
    for w in staff: e._hire(head, w)
    # agent 2 takes or gives the difference, so the money stock and the identity are kept
    e.money[2] += e.money[head] - money
    e.firm_type[head] = CAPITALIST; e.money[head] = money
    e._revenue_last[head] = sales; e._wages_paid_last[head] = wages; e._founded_month[head] = -1


# ----- Task 6: firm credit ---------------------------------------------------------

def test_line_follows_the_cash_flow_test():
    e = economy(FIRM); firm(e); e._set_firm_lines()
    assert e.firm_line[0] == 489
    e.bank.ban_until[0] = 99; e._set_firm_lines(); assert e.firm_line[0] == 0


def test_state_firms_get_no_line():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 0, 1)))
    firm(e); e.firm_type[0] = STATE; e._set_firm_lines()
    assert e.firm_line[0] == 0


def test_firm_borrows_the_wage_shortfall():
    e = economy(FIRM, wage_min=50, wage_max=50); firm(e, money=10); e.firm_line[0] = 42
    e._wage_payment_rule(0)
    assert e.money[1] == 150 and e.bank.firm_debt[0] == 40 and e.money_identity_gap() == 0


def test_no_borrowing_when_the_line_is_short():
    e = economy(FIRM, wage_min=50, wage_max=50); firm(e, money=10); e.firm_line[0] = 30
    e._wage_payment_rule(0)
    assert e.bank.firm_debt[0] == 0 and 100 <= e.money[1] <= 110


def test_bank_without_equity_lends_nothing():
    e = economy(MoneyConfig(bank_enabled=True, bank_equity_init=0.0), wage_min=50, wage_max=50)
    firm(e, money=10); e.firm_line[0] = 42; e._wage_payment_rule(0)
    assert e.bank.loans == 0 and e.money_identity_gap() == 0


def test_hiring_and_firing_count_the_unused_line():
    e = economy(FIRM); firm(e, staff=(1, 2), money=50); e.firm_line[0] = 50
    e._firing_rule(0); assert len(e.employees_of(0)) == 2
    e.firm_line[0] = 0; e._firing_rule(0); assert len(e.employees_of(0)) == 1
    e = economy(FIRM); firm(e, money=30); e.money[1:] = 0; e.firm_line[0] = 30
    e._hiring_rule(5); assert e.employer[5] == 0


def test_unused_line_is_capped_at_the_bank_room():
    # no equity, no room: the line cannot be funded, so hiring and firing do not count it
    e = economy(MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.0))
    firm(e, money=30); e.firm_line[0] = 500
    assert e.bank.room(e.money_config) == 0 and e._credit_money(0) == 30
    e = economy(FIRM); firm(e, money=30); e.firm_line[0] = 10**9
    room = e.bank.room(e.money_config)
    assert 0 < room < 10**9 and e._credit_money(0) == 30 + room
    e = economy(MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.0))
    firm(e, staff=(1, 2), money=50); e.firm_line[0] = 50
    e._firing_rule(0); assert len(e.employees_of(0)) == 1


def borrowed(e, amount, keep):
    """Lend `amount` to head 0 as coins in its account, then move all but `keep` to agent 2."""
    e.bank.lend_firm(0, amount); e.money[0] += amount
    e.money[2] += e.money[0] - keep; e.money[0] = keep


def test_repayment_rollover_and_default():
    # paid from this month's revenue (100 coins at 4%/yr accrue 333 milli: no whole coin yet)
    e = economy(FIRM); firm(e); borrowed(e, 100, keep=600); e._agent_revenue[0] = 500
    e._firm_repayments()
    assert e.bank.firm_debt[0] == 0 and e.money[0] == 500 and e.money_identity_gap() == 0
    # nothing in the account, but this month's cash flow passes the test: rolled
    e = economy(FIRM); firm(e); borrowed(e, 20, keep=0)
    e._agent_revenue[0] = 1000; e._agent_wages_paid[0] = 0; e._firm_repayments()
    assert e.bank.firm_debt[0] == 20 and e.bank.month.firm_defaults == 0
    # short and fails: owner pays all it has, 70 written off, 7 legal cost to the treasury, ban
    e = economy(FIRM); firm(e); borrowed(e, 100, keep=30); e._agent_revenue[0] = 0
    t0 = e.treasury; e._firm_repayments()
    assert e.money[0] == 0 and e.bank.firm_debt[0] == 0 and e.bank.month.firm_write_offs == 70
    assert e.treasury - t0 == e.bank.month.legal_costs == 7 and e.bank.month.firm_defaults == 1
    assert e.bank.ban_until[0] == e.month + 60 and e.money_identity_gap() == 0


def test_coop_debt_is_recovered_from_its_reserve():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 1, 0)))
    e._hire(0, 1); e.firm_type[0] = COOPERATIVE
    e.bank.lend_firm(0, 50); e.firm_cash[0] = 30; e.money[2] += 20; t0 = e.treasury
    e._dissolve(0)
    assert e.bank.firm_debt[0] == 0 and e.bank.month.firm_write_offs == 20
    assert e.treasury - t0 == 2 and e.money_identity_gap() == 0


def test_identity_every_month_with_firm_credit():
    e = economy(FIRM, n=300, k=3)
    recs = run(e, 24)
    assert all(r.monetary.identity_gap == 0 for r in recs)
    assert sum(r.monetary.new_loans for r in recs) > 0


# ----- Task 6: further checks --------------------------------------------------------

def test_no_line_for_a_firm_founded_this_month_or_without_a_firm():
    e = economy(FIRM); firm(e); e._founded_month[0] = e.month; e._set_firm_lines()
    assert e.firm_line[0] == 0
    e._revenue_last[3] = 1000; e._set_firm_lines(); assert e.firm_line[3] == 0  # no staff


def test_coop_line_uses_the_firm_revenue_and_distributions():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 1, 0)))
    e._hire(0, 1); e.firm_type[0] = COOPERATIVE
    e._revenue_last[0] = 1000; e._wages_paid_last[0] = 600; e._set_firm_lines()
    assert e.firm_line[0] == 489


def test_step_5_stores_the_base_rate_and_step_10_adds_the_premium():
    e = economy(FIRM); firm(e); e._set_firm_lines()
    base = monthly_rate_ppb(0.04)
    assert e.bank.firm_rate_ppb[0] == base
    # a balance near the line: the premium is positive but no more than at p*
    borrowed(e, 489, keep=0); e._agent_revenue[0] = 1000; e._firm_repayments()
    rate = int(e.bank.firm_rate_ppb[0])
    assert base < rate <= monthly_rate_ppb(0.04 + 12 * 0.004 / 0.996) + 1
    # with the premium off, the base rate stands
    e = economy(MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1,
                            firm_risk_premium=False))
    firm(e); borrowed(e, 489, keep=0); e._agent_revenue[0] = 1000; e._firm_repayments()
    assert e.bank.firm_rate_ppb[0] == base


def test_closed_capitalist_firm_owner_is_liable():
    # this month's cash flow would pass the test, but a closed firm cannot roll its balance
    e = economy(FIRM); firm(e); borrowed(e, 50, keep=30); e._agent_revenue[0] = 1000
    e._agent_wages_paid[0] = 0
    e._fire(0, 1)                                   # the firm closes; the owner keeps the debt
    assert e.bank.firm_debt[0] == 50
    e._firm_repayments()                            # the owner pays what it has, the rest defaults
    assert e.bank.firm_debt[0] == 0 and e.money[0] == 0 and e.bank.month.firm_write_offs == 20
    assert e.bank.month.firm_defaults == 1 and e.bank.ban_until[0] == e.month + 60
    assert e.money_identity_gap() == 0


def test_coop_borrows_the_income_floor_gap():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 1, 0)))
    e._hire(0, 1); e.firm_type[0] = COOPERATIVE; e.firm_cash[0] = 10; e.money[2] -= 10
    e.firm_line[0] = 42
    e._coop_month_end()                             # floor 25 a member, 2 members: 50 needed
    assert e.bank.firm_debt[0] == 40 and e.firm_cash[0] == 0
    assert e.money[0] == e.money[1] == 125 and e.money_identity_gap() == 0
    # the next month's repayment comes from the co-op's reserve, not its members
    e.firm_cash[0] = 60; e._coop_revenue[0] = 60; e._firm_repayments()
    assert e.bank.firm_debt[0] == 0 and e.firm_cash[0] == 20 and e.money[0] == 125


def test_banned_head_cannot_borrow():
    e = economy(FIRM, wage_min=50, wage_max=50); firm(e, money=10)
    e.bank.ban_until[0] = 99; e._set_firm_lines(); e._wage_payment_rule(0)
    assert e.bank.loans == 0


def test_firm_credit_off_changes_nothing():
    base = MoneyConfig(price_response_enabled=True)
    off = MoneyConfig(price_response_enabled=True, bank_enabled=True,
                      firm_credit_enabled=False, hh_credit_enabled=False)
    a, b = economy(base, n=300, k=3), economy(off, n=300, k=3)
    for _ in range(12):
        a.step_month(); b.step_month()
    assert np.array_equal(a.money, b.money) and np.array_equal(a.employer, b.employer)
    assert b.bank.loans == 0


# ----- Task 6 fix round 1 ---------------------------------------------------------

def test_a_passing_firm_repays_from_its_money_rather_than_rolling():
    # revenue 10 covers half of the 20 due and the rest would pass the test, but the owner has
    # 50 coins: the line is repaid from them (spec 3.3: revenue, then the owner's money)
    e = economy(FIRM); firm(e); borrowed(e, 20, keep=50)
    e._agent_revenue[0] = 10; e._agent_wages_paid[0] = 0; e._firm_repayments()
    assert e.bank.firm_debt[0] == 0 and e.money[0] == 30 and e.bank.month.firm_defaults == 0
    assert e.money_identity_gap() == 0


def test_coop_reserve_stays_whole_after_a_repayment():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 1, 0)))
    e._hire(0, 1); e.firm_type[0] = COOPERATIVE
    e.bank.lend_firm(0, 80); e.money[2] += 80 - 100
    e.firm_cash[0] = 100; e._coop_revenue[0] = 100
    e._firm_repayments(); assert e.bank.firm_debt[0] == 0 and e.firm_cash[0] == 20
    e._coop_month_end()
    assert e.firm_cash[0] >= 0 and e.money[0] == e.money[1] == 110
    assert e.money_identity_gap() == 0


def test_identity_every_month_with_firm_credit_and_coops():
    e = economy(FIRM, n=300, k=3, system=SystemConfig(firm_type_weights=(0.7, 0.3, 0)))
    recs = run(e, 24)
    assert all(r.monetary.identity_gap == 0 for r in recs)
    assert all(r.firm_cash.min() >= 0 for r in recs)
    assert sum(r.monetary.new_loans for r in recs) > 0

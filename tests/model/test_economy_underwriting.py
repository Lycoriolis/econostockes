"""Household underwriting switches (causal-credit spec 4.3 onwards)."""

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, line_limit, monthly_rate_ppb
from econostockes.system import CAPITALIST

HH = dict(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.1)


def economy(money=None, n=200, seed=0, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(1, "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, None, None, money_config=money)


def loan(e, agent, instalment):
    e.bank.lend_household(agent, 100, monthly_rate_ppb(0.12), 24)
    e.bank.hh_loans[agent][0].instalment = instalment


# ----- hh_reserve_instalments (spec 4.3) ----------------------------------------------------


def test_reserve_keeps_the_next_instalment():
    e = economy(MoneyConfig(**HH, hh_reserve_instalments=True))
    loan(e, 0, 30)
    e.money[0] = 100
    assert e.bank.instalments_due(0) == 30
    assert e._spend_cap(0) == 70
    e.money[0] = 20
    assert e._spend_cap(0) == 0
    e.money[1] = 100
    assert e._spend_cap(1) == 100  # no loans
    off = economy(MoneyConfig(**HH))
    loan(off, 0, 30)
    off.money[0] = 100
    assert off._spend_cap(0) == 100


def test_reserve_and_payroll_both_apply():
    e = economy(MoneyConfig(**HH, hh_reserve_instalments=True), owner_keeps_payroll=True)
    e._hire(0, 1)
    e.firm_type[0] = CAPITALIST
    e._two_avg_wage = 100  # one staff member keeps 50
    loan(e, 0, 30)
    e.money[0] = 100
    assert e._spend_cap(0) == 20
    e.money[0] = 70
    assert e._spend_cap(0) == 0


def test_reserve_without_credit_changes_nothing():
    e = economy(MoneyConfig(hh_reserve_instalments=True))
    e.money[0] = 100
    assert e._spend_cap(0) == 100


# ----- smooth_underwriting (spec 4.4) -------------------------------------------------------

SMOOTH = dict(HH, smooth_underwriting=True)


def test_expected_income_is_trailing_mean():
    e = economy(MoneyConfig(**SMOOTH))
    e._income_window.push(np.full(200, 10, dtype=np.int64))
    e._income_window.push(np.full(200, 40, dtype=np.int64))
    e._income_last[:] = 40
    e.month = 2
    # full window (spec 4.4 amended): the 10 missing months count as zero
    assert e._expected_income()[0] == 50 // 12
    e._income_start[0] = 1
    assert e._expected_income()[0] == 40 // 12
    short = economy(MoneyConfig(**SMOOTH, underwriting_months=2))
    short._income_window.push(np.full(200, 10, dtype=np.int64))
    short._income_window.push(np.full(200, 40, dtype=np.int64))
    short.month = 2
    assert short._expected_income()[0] == 25
    short._income_start[0] = 1
    assert short._expected_income()[0] == 40 // 2
    off = economy(MoneyConfig(**HH))
    off._income_last[0] = 77
    assert off._expected_income()[0] == 77


def test_young_and_heir_use_available_months():
    e = economy(MoneyConfig(**SMOOTH))
    for _ in range(4):
        e._income_window.push(np.full(200, 100, dtype=np.int64))
    e.month = 4
    e._die(0)
    assert e._income_start[0] == 5
    e._income_window.push(np.full(200, 100, dtype=np.int64))
    e.month = 5
    e.money[:] = 0
    assert e._expected_income()[0] == 0 and e._expected_income()[1] == 500 // 12
    e._household_borrowing()
    assert e.bank.household_debt(0) == 0 and e.bank.household_debt(1) > 0
    # month 0: no months available, nobody borrows, nothing divides by zero
    e = economy(MoneyConfig(**SMOOTH))
    e.money[:] = 0
    e._money_save_last_month()  # step 1 pushes month -1's (empty) row
    e._household_borrowing()
    assert (e._expected_income() == 0).all() and e.bank.loans == 0


def test_no_top_up_with_a_loan():
    for on, borrows in ((True, False), (False, True)):
        cfg = MoneyConfig(**HH, smooth_underwriting=on)
        e = economy(cfg)
        loan(e, 0, 5)
        if on:
            e._income_window.push(np.full(200, 100, dtype=np.int64))
        e._income_last[:] = 100
        e.month = 1
        e.money[0] = 0
        debt = e.bank.household_debt(0)
        e._household_borrowing()
        assert (e.bank.household_debt(0) > debt) == borrows


FIRM_SMOOTH = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1,
                          smooth_underwriting=True)


def firm_history(e, sales, wages, head=0):
    for s, w in zip(sales, wages):
        row_s = np.zeros(200, dtype=np.int64); row_s[head] = s
        row_w = np.zeros(200, dtype=np.int64); row_w[head] = w
        e._sales_window.push(row_s)
        e._wages_window.push(row_w)
    e.month = len(sales)
    e._founded_month[head] = e.month - len(sales)


def test_firm_line_on_trailing_sales():
    e = economy(FIRM_SMOOTH)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST
    firm_history(e, [0, 200, 200, 200, 200], [0, 50, 50, 50, 50])
    e._revenue_last[0] = 200; e._wages_paid_last[0] = 50
    e._set_firm_lines()
    rate = e._base_firm_rate_ppb()
    # full window (spec 4.4 amended): sales 800 // 12, wages 200 // 12
    assert e.firm_line[0] == line_limit(66 - 16, 66, rate, e.money_config)
    assert e.firm_line[0] != line_limit(150, 200, rate, e.money_config)


def test_rollover_on_trailing_window():
    for on, defaults in ((True, 0), (False, 1)):
        e = economy(MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1,
                                smooth_underwriting=on))
        e._hire(0, 1); e.firm_type[0] = CAPITALIST
        if on:
            firm_history(e, [1000] * 6, [100] * 6)
        else:
            e.month = 6; e._founded_month[0] = 0
        e._revenue_last[0] = 1000; e._wages_paid_last[0] = 100
        e.bank.lend_firm(0, 100); e.money[2] += e.money[0] + 100; e.money[0] = 0
        e._agent_revenue[0] = 0; e._agent_wages_paid[0] = 0
        e._firm_repayments()
        assert e.bank.month.firm_defaults == defaults
        assert (e.bank.firm_debt[0] > 0) == on
        assert e.money_identity_gap() == 0


def test_record_reports_the_expected_income_used():
    from econostockes.economy import run
    # no policy, so no deaths: `_income_start` stays 0 and step 7's y is recomputable here
    e = economy(MoneyConfig(**SMOOTH, price_response_enabled=True))
    assert e.policy.death_rate == 0
    recs = run(e, 3)
    e.month = 2  # month 2's step 7 read the trailing mean of months 0 and 1
    assert (recs[2].monetary.agent_income == e._expected_income()).all()
    assert (recs[0].monetary.agent_income == 0).all() and recs[2].monetary.agent_income.any()


# ----- hh_smoothing_trigger (spec 4.4) ------------------------------------------------------

TRIGGER = dict(HH, smooth_underwriting=True, hh_smoothing_trigger=True, underwriting_months=2)


def trigger_economy(last=50, money=30):
    e = economy(MoneyConfig(**TRIGGER))
    for _ in range(2):
        e._income_window.push(np.full(200, 100, dtype=np.int64))
    e.month = 2
    e._income_last[:] = last
    e.money[:] = money
    assert e._trailing_income()[0] == 100
    return e


def test_smoothing_loan_covers_the_gap():
    e = trigger_economy()
    e._household_borrowing()
    assert e.bank.household_debt(0) == 70 and e.money[0] == 100


def test_no_loan_without_a_shortfall():
    e = trigger_economy(last=100, money=0)  # last month's income is not below the mean
    e._household_borrowing()
    assert e.bank.loans == 0
    e = trigger_economy(last=50, money=100)  # money is not below the mean
    e._household_borrowing()
    assert e.bank.loans == 0


def test_trigger_without_smoothing_lends_nothing_at_last_income_zero():
    # without smooth_underwriting the caps use last month's income: ybar = 100 makes the agent
    # a candidate, but y = 0 caps its debt at 0, so it gets no loan; with smoothing (y = ybar)
    # the same agent borrows the gap
    off = MoneyConfig(**dict(TRIGGER, smooth_underwriting=False))
    for config, debt in ((off, 0), (MoneyConfig(**TRIGGER), 100)):
        e = economy(config)
        for _ in range(2):
            e._income_window.push(np.full(200, 100, dtype=np.int64))
        e.month = 2
        e._income_last[:] = 0
        e.money[:] = 0
        assert e._trailing_income()[0] == 100
        e._household_borrowing()
        assert e.bank.household_debt(0) == debt


def test_room_cuts_the_loan():
    e = trigger_economy()
    e.bank.room = lambda cfg: 20
    e._household_borrowing()
    assert e.bank.household_debt(0) == 20


def test_trigger_replaces_the_reflex_trigger():
    # with the trigger on, an agent with money 0 < ybar = 100 and last income 50 < ybar
    # borrows the gap ybar - money = 100, not the reflex target 2 x y - money
    e = trigger_economy(last=50, money=0)
    e._household_borrowing()
    assert e.bank.household_debt(0) == 100
    off = economy(MoneyConfig(**dict(TRIGGER, hh_smoothing_trigger=False)))
    for _ in range(2):
        off._income_window.push(np.full(200, 100, dtype=np.int64))
    off.month = 2
    off._income_last[:] = 100
    off.money[:] = 0
    off._household_borrowing()
    assert off.bank.household_debt(0) == 200  # the reflex target 2 x y

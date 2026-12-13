"""Firm cash and founding equity (survival plan A, task 8; spec section 5, layer 2 "Firm cash",
"Equity at founding", 5b-j, k). Under `firm_books` a capitalist firm's revenue (less profit
tax), wages, line borrowing and repayment, capital orders, used lots and refunds go through its
`firm_cash` at its `cash_bank`; its credit money is firm cash plus its unused line (household
debt no longer enters); a founder moves min(own money net of household debt, `equity_months` x
one wage) into firm cash; the owner keeps no wage reserve. The firm-cash identity
`firm_cash_gap()` is 0 every month."""

from dataclasses import replace

import numpy as np
import pytest
from econostockes.economy import _AGENT_ACCOUNT, _COOP_ACCOUNT
from econostockes.record import SurvivalRecord
from econostockes.system import CAPITALIST, NO_FIRM
from test_survival_helpers import CAPITAL_ARM, set_node_price, survival_economy

HEAD, A, B = 0, 1, 2
BOOKS = replace(CAPITAL_ARM, exit_rule="books")
LAYER1 = dict(posted_wage=True, wage_search=True, vacancy_wages=True)


def _economy(seed=3, **kw):
    return survival_economy(seed, capital=BOOKS, firm_books=True, **kw)


def _firm(e, head, staff, cash=0, money=0, index=1.0):
    """`head`'s capitalist books firm at `index` with `staff`, founded three months ago."""
    for w in (head, *staff):
        if e.employer[w] >= 0:
            e._fire(int(e.employer[w]), w)
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = e.month - 3
    e.cash_bank[head] = e.deposit_bank[head]
    e.wage_index[head] = index
    for w in staff:
        e._hire(head, w)
    e.firm_cash[head] = cash
    e.money[head] = money


def test_revenue_goes_to_firm_cash():
    e = _economy()
    _firm(e, HEAD, [A], money=500)
    cash, treasury = int(e.firm_cash[HEAD]), e.treasury
    e._book_revenue(HEAD, CAPITALIST, 100, int(e.home[HEAD]))
    assert e.firm_cash[HEAD] - cash + e.treasury - treasury == 100
    assert e.treasury > treasury  # profit tax on 100 of profit
    assert e.money[HEAD] == 500
    assert e._agent_revenue[HEAD] == 100


def test_founding_moves_equity():
    e = _economy()
    e.firm_type[HEAD] = CAPITALIST
    e._firm_founded(HEAD)
    e.money[HEAD] = 400
    e._found_equity(HEAD, 50)
    assert (e.firm_cash[HEAD], e.money[HEAD], e._equity[HEAD]) == (300, 100, 300)
    e = _economy()
    e._household_debt = lambda agent: 150 if agent == HEAD else 0
    e.firm_type[HEAD] = CAPITALIST
    e._firm_founded(HEAD)
    e.money[HEAD] = 400
    e._found_equity(HEAD, 50)
    assert (e.firm_cash[HEAD], e.money[HEAD], e._equity[HEAD]) == (250, 150, 250)


def test_h1_founding_moves_equity_against_one_wage():
    # without posted wages one wage is <w> = `_two_avg_wage / 2`; the cash condition is own
    # money net of household debt against it (today's strict inequality)
    e = _economy()
    e._activation_pos = 0
    w2 = e._two_avg_wage
    a, c = A, A + e.graph.n_nodes  # both at node 1
    e.money[:] = 0
    e.money[c] = w2 // 2  # 2 m = <w> x 2 at most: not above
    e._hiring_rule(a)
    assert e.firm_type[c] == NO_FIRM and e.employer[a] < 0
    e.money[c] = 10 * w2
    e._hiring_rule(a)
    assert e.firm_type[c] == CAPITALIST and e.employer[a] == c
    moved = 6 * w2 // 2  # equity_months x one wage
    assert e.firm_cash[c] == moved == e._equity[c]
    assert e.money[c] == 10 * w2 - moved


def test_dormant_firm_keeps_its_cash_at_rehire():
    e = _economy()
    e._activation_pos = 0
    c = A + e.graph.n_nodes  # at A's node
    _firm(e, c, [], cash=500)
    e._firm_owner[c] = False  # dormant
    e._equity[c] = 300
    e.money[:] = 0
    e.money[c] = 1  # the owner's own money is not the firm's; its cash weighs in H1
    e._hiring_rule(A)
    assert e.employer[A] == c and e.firm_cash[c] == 500 and e._equity[c] == 300


def test_h1_founding_at_posted_wage():
    # with posted wages one wage is the posted wage the founder will pay (50 at index 1)
    e = _economy(posted_wage=True)
    e._activation_pos = 0
    a, c = A, A + e.graph.n_nodes
    e.money[:] = 0
    e.money[c] = 50  # not above w_f
    e._hiring_rule(a)
    assert e.firm_type[c] == NO_FIRM
    e.money[c] = 400
    e._hiring_rule(a)
    assert e.firm_type[c] == CAPITALIST and e._posted(c) == 50
    assert (e.firm_cash[c], e.money[c], e._equity[c]) == (300, 100, 300)


def test_firm_cash_takes_the_firms_triggers():
    # ruling N17: a refusal and a resolution mark the firm's cash account
    e = _economy()
    _firm(e, HEAD, [A], cash=70)
    b = int(e.cash_bank[HEAD])
    e._triggers[:] = False
    e._set_trigger(e._firm_account(HEAD), "credit_refused", HEAD)
    e._set_trigger_at_bank("resolution", b)
    assert e._triggers[_COOP_ACCOUNT, :, HEAD].sum() == 2
    assert not e._triggers[_AGENT_ACCOUNT, 0, HEAD]


def test_wages_and_line_from_firm_cash():
    e = _economy(posted_wage=True)
    _firm(e, HEAD, [A, B], cash=200, money=500)
    e._payroll_paid.clear()
    e._pay_staff(HEAD)
    assert e.firm_cash[HEAD] == 100 and e.money[HEAD] == 500
    assert e._agent_wage_income[[A, B]].tolist() == [50, 50]
    e._exposure_cap = None
    owed = e._firm_owed(HEAD)
    e.firm_cash[HEAD] = 30
    e.firm_line[HEAD] = owed + 100
    e._payroll_paid.clear()
    e._pay_staff(HEAD)
    assert e._firm_owed(HEAD) - owed == 70
    assert e.firm_cash[HEAD] == 0 and e.money[HEAD] == 500
    assert not e._arrears[[A, B]].any()


def test_wright_wage_from_firm_cash():
    # without posted wages W1's draw and shortfall rule read firm cash
    e = _economy()
    _firm(e, HEAD, [A], cash=1000, money=7)
    e._payroll_paid.clear()
    e._pay_staff(HEAD)
    paid = int(e._agent_wages_paid[HEAD])
    assert paid > 0 and e.firm_cash[HEAD] == 1000 - paid and e.money[HEAD] == 7


def test_credit_money_is_firm_cash_plus_line():
    e = _economy()
    _firm(e, HEAD, [A], cash=60, money=500)
    e._household_debt = lambda agent: 400 if agent == HEAD else 0
    e._exposure_cap = None
    e.firm_line[HEAD] = e._firm_owed(HEAD) + 40
    assert e._credit_money(HEAD) == 100


def test_owner_spends_without_reserve():
    e = _economy()
    _firm(e, HEAD, [A, B], cash=0, money=300)
    assert e._wage_reserve(HEAD) == 0
    assert e._spend_cap(HEAD) == 300


def test_firm_account_is_its_cash():
    # ruling N17: the firm borrows at its cash bank, its cash takes `credit_refused` and is
    # insured as a co-op's cash is
    e = _economy()
    _firm(e, HEAD, [A], cash=70, money=10)
    e.cash_bank[HEAD] = (int(e.deposit_bank[HEAD]) + 1) % len(e.banks)
    assert e._main_bank(HEAD) == int(e.cash_bank[HEAD])
    assert e._firm_account(HEAD) == _COOP_ACCOUNT
    assert e._firm_account(A) == _AGENT_ACCOUNT
    cover = e._cover
    assert e.covered_by_bank()[e.cash_bank[HEAD]] >= min(70, cover)
    covered = e.covered_deposits()
    e.firm_cash[HEAD] = 0
    assert covered - e.covered_deposits() == min(70, cover)


def test_repayment_from_firm_cash():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=1000)
    b = e._main_bank(HEAD)
    e._lend_firm(HEAD, b, 60)
    assert e.firm_cash[HEAD] == 60 and e.money[HEAD] == 1000
    e.firm_cash[HEAD] = 500
    e._repay_head(HEAD, e._trailing_firm_tests() if e._smooth_on else None)
    assert e._firm_owed(HEAD) == 0
    assert e.firm_cash[HEAD] < 500 and e.money[HEAD] == 1000


def test_investment_budget_and_orders_from_firm_cash():
    # ruling S8: firm cash - buffer - step 10's due (`_firm_due`, task 9), at least 0
    e = _economy()
    _firm(e, HEAD, [A], cash=400, money=900)
    e._buffer[HEAD] = 90
    e._firm_due = lambda head: 60 if head == HEAD else 0
    assert e._investment_budget(HEAD) == 250
    e._buffer[HEAD] = 500
    assert e._investment_budget(HEAD) == 0


def test_capital_order_paid_and_refunded_from_firm_cash():
    e = _economy()
    _firm(e, HEAD, [A], cash=400, money=900)
    node = int(e.home[HEAD])
    e.last_price[node] = 20.0
    e._buffer[HEAD] = 0
    e._wanted_units = lambda head, s, k: 5 if head == HEAD else 0
    e._investment_step()
    assert e.firm_cash[HEAD] == 300 and e.money[HEAD] == 900
    assert e._capital_orders[node] == {HEAD: 100}
    e.goods = {}
    e._clear_markets()  # no goods at the node: the order is refunded
    assert e.firm_cash[HEAD] == 400 and e.money[HEAD] == 900


def test_closure_pays_cash_and_shares_to_owner():
    # ruling B2 b, 5b-k: no treasury; the remaining cash and the firm's bank shares go to the
    # owner
    e = _economy()
    _firm(e, HEAD, [], cash=120, money=5)
    e._firm_owner[HEAD] = False
    bank = e.banks[0]
    bank.firm_shares[HEAD] = 7
    shares = int(bank.shares[HEAD])
    treasury = e.treasury
    e._equity[HEAD] = 50
    e._undrawn[HEAD] = 30
    e._start_cash_month()
    e._cash_start = e._capitalist_cash()  # the test set the cash outside the books
    e._end_firm(HEAD, "voluntary")
    assert e.firm_cash[HEAD] == 0 and e.money[HEAD] == 125 and e.treasury == treasury
    assert bank.firm_shares[HEAD] == 0 and bank.shares[HEAD] == shares + 7
    assert e._equity[HEAD] == 0 and e._undrawn[HEAD] == 0
    assert e.firm_cash_gap() == 0


def test_heir_keeps_books_firm():
    # Review Focus 2: no estate tax on firm cash, the heir keeps the firm and its books
    e = _economy(posted_wage=True)
    e.policy = replace(e.policy, estate_tax_rate=0.5)
    _firm(e, HEAD, [A, B], cash=250, money=1000, index=1.2)
    b = e._main_bank(HEAD)
    e._lend_firm(HEAD, b, 40)
    e.firm_cash[HEAD] = 250
    e._arrears[A] = True
    e._undrawn[HEAD] = 77
    e._equity[HEAD] = 200
    e._firm_revenue_window.push(np.arange(e.config.n_agents, dtype=np.int64))
    window = e._firm_revenue_window._rows.copy()
    posted, owed, line = e._posted(HEAD), e._firm_owed(HEAD), int(e.firm_line[HEAD])
    exits = list(e._exits)
    e._die(HEAD)
    assert e.money[HEAD] < 1000  # the estate tax took household money
    assert e.firm_cash[HEAD] == 250
    assert e._firm_owed(HEAD) == owed == 40 and int(e.firm_line[HEAD]) == line
    assert e._posted(HEAD) == posted and e._undrawn[HEAD] == 77 and e._equity[HEAD] == 200
    assert e.firm_type[HEAD] == CAPITALIST and e._staff[HEAD] == [A, B]
    assert e._arrears[A] and e._exits == exits
    assert (e._firm_revenue_window._rows == window).all()


def test_income_counts_draws_not_profit():
    # step 1 under books: an owner's expected income is its draws, not revenue - wages
    e = _economy()
    _firm(e, HEAD, [A], cash=100)
    e._agent_revenue[HEAD] = 500
    e._agent_wages_paid[HEAD] = 50
    e._draws[HEAD] = 20
    e._money_save_last_month()
    assert e._income_last[HEAD] == 20


def test_record_carries_equity_and_gap():
    e = _economy(record_survival=True)
    r = e.step_month()
    assert isinstance(r.survival, SurvivalRecord)
    assert (r.survival.equity == e._equity).all() and r.survival.equity.sum() > 0
    assert r.survival.firm_cash_gap == 0


def test_deposit_interest_on_firm_cash():
    e = _economy()
    _firm(e, HEAD, [A], cash=100_000, money=0)
    for bank in e.banks:
        bank.deposit_rate = 0.12
    e._cash_start = e._capitalist_cash()
    for term in e._cash_flows:
        e._cash_flows[term] = 0
    e._pay_deposit_interest()
    assert e.firm_cash[HEAD] > 100_000 and e._cash_flows["interest"] > 0
    assert e.firm_cash_gap() == 0


def _check_month(e, r):
    assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
    assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
    assert not e.bank_identity_gaps().any()
    assert e.capital_identity_gap() == 0
    assert (e.money >= 0).all() and (e.firm_cash >= 0).all()


@pytest.mark.slow
@pytest.mark.parametrize("layer1", [False, True])
def test_firm_cash_gap_zero(layer1):
    e = _economy(0, **(LAYER1 if layer1 else {}))
    flows = dict.fromkeys(e._cash_flows, 0)
    for _ in range(36):
        r = e.step_month()
        _check_month(e, r)
        for k, v in e._cash_flows.items():
            flows[k] += v
    for term in ("revenue", "equity", "wages", "borrowed", "repaid", "invested"):
        assert flows[term] > 0, term
    # deposit interest on firm cash: rates sit at 0 in these runs (`test_deposit_interest_on_
    # firm_cash` checks the term)
    assert (e.firm_cash[e.firm_type == CAPITALIST] > 0).any()


def _layoff_case(books):
    """HEAD's capitalist firm (posted 50) with 5 staff and firm cash or money 150 at p_hat 75:
    step 6c wants 3 (D(3) = 150)."""
    kw = dict(firm_books=True) if books else {}
    capital = BOOKS if books else CAPITAL_ARM
    e = survival_economy(3, capital=capital, posted_wage=True, wage_search=True, **kw)
    staff = [h for h in range(1, 30) if e.employer[h] < 0 and not e._firm_owner[h]][:5]
    _firm(e, HEAD, staff, cash=150 if books else 0, money=0 if books else 150)
    e.firm_line[HEAD] = 0
    set_node_price(e, int(e.home[HEAD]), (75,))
    e._payroll_paid.clear()
    e._paid_month[:] = False
    assert e._credit_money(HEAD) == 150
    return e, staff


def test_books_layoff_at_6c_owes_nothing():
    # R5: the layoff decided at step 6c takes effect at once, before the month's work: no
    # final pay, no arrears, and the laid-off are unpaid this month (a new employer pays them)
    e, staff = _layoff_case(books=True)
    gap = e.firm_cash_gap()  # the test set the cash outside the books
    e._vacancy_step()
    kept = e._staff[HEAD]
    assert len(kept) == 3 and e._vacancy_target[HEAD] == 3
    gone = [w for w in staff if w not in kept]
    assert len(gone) == 2 and all(e.employer[w] < 0 for w in gone)
    assert e.firm_cash[HEAD] == 150 and e._wage_bill == 0
    assert not e._arrears[gone].any() and not e._paid_month[gone].any()
    assert e._reservation[gone].tolist() == [50.0, 50.0]
    assert e.firm_cash_gap() == gap  # nothing booked: no coin moved
    e._firing_rule(HEAD)  # F1 then has nothing left to do
    assert len(e._staff[HEAD]) == 3 and e._wage_bill == 0


def test_layoff_at_6c_only_under_books():
    # without firm books step 6c only posts; F1 lays off at the head's activation, as before
    e, staff = _layoff_case(books=False)
    e._vacancy_step()
    assert len(e._staff[HEAD]) == 5 and e._vacancy_target[HEAD] == 3


def test_books_layoff_draws_from_the_economy_generator():
    # who goes is F1's choice, drawn as F1 draws it (economy generator); nothing else draws
    e, _ = _layoff_case(books=True)
    surv = e._survival_rng.bit_generator.state
    econ = e.rng.bit_generator.state
    e._vacancy_step()
    assert e._survival_rng.bit_generator.state == surv
    assert e.rng.bit_generator.state != econ


def test_cash_start_carries_last_months_booked_end():
    # task 8 review M1: a change to firm cash booked nowhere between two months is not
    # absorbed by the next month's start
    e = _economy()
    _firm(e, HEAD, [A], cash=0)
    e._start_cash_month()
    assert e.firm_cash_gap() == 0  # no firm had cash: booked end 0, cash 0
    e.firm_cash[HEAD] += 7  # booked nowhere
    e._start_cash_month()
    assert e.firm_cash_gap() == 7


def test_used_lot_bought_from_firm_cash():
    # task 8 review M4: a books buyer pays a used lot from firm cash, booked as invested
    e = _economy()
    _firm(e, HEAD, [A], cash=500)
    seller = B + 3
    e._start_cash_month()
    e._cash_start = e._capitalist_cash()
    money = int(e.money[seller])
    e._pay_lot(HEAD, seller, 120)
    assert e.firm_cash[HEAD] == 380 and e.money[seller] == money + 120
    assert e._cash_flows["invested"] == 120 and e.firm_cash_gap() == 0


def test_bail_in_cuts_of_firm_cash_are_booked():
    # task 8 review M4: only capitalist firms' cuts join the identity's bail-in term
    e = _economy()
    _firm(e, HEAD, [A], cash=100)
    e._start_cash_month()
    e._cash_start = e._capitalist_cash()
    cuts = np.zeros(e.config.n_agents, dtype=np.int64)
    cuts[HEAD] = 30
    cuts[B] = 5  # not a capitalist firm
    e.firm_cash[HEAD] -= 30
    e._book_firm_cuts(cuts)
    assert e._cash_flows["bail_in"] == 30 and e.firm_cash_gap() == 0


def test_bank_payouts_to_firm_cash_are_booked():
    # task 8 review M4: a bank's payout by shares to a capitalist firm's cash is booked
    e = _economy()
    _firm(e, HEAD, [A], cash=100)
    e._start_cash_month()
    e._cash_start = e._capitalist_cash()
    bank = e.banks[0]
    n = e.config.n_agents
    firms = np.zeros(n, dtype=np.int64)
    firms[HEAD] = 40
    bank.profit = lambda: 1_000_000
    bank.split_by_shares = lambda payout: (np.zeros(n, dtype=np.int64), firms.copy(), 0)
    bank.fund_payout = lambda payout: 0
    bank.equity += 1_000_000
    e._bank_month_end_at(0)
    assert e.firm_cash[HEAD] == 140
    assert e._cash_flows["payouts"] == 40 and e.firm_cash_gap() == 0

"""Exits on the firm's books, closure and limited liability (survival plan A, task 10; spec
section 5, layer 2 "Exit", "Closure", "Limited liability"). Under `exit_rule="books"` a
capitalist firm closes at 10b for the first of: a line default this month ("distress_loan"), a
posted wage it paid short this month ("distress_wage"), and, only while its cash plus its
capital at fire-sale value covers what it owes, `exit_patience` loss months (the founding month
left out, "solvent_loss") or dormancy beyond `dormancy_max` ("solvent_dormant"). An insolvent
firm keeps running; net worth and household debt close no firm. At closure the staff are paid
pro rata from what the firm holds (the owner does not inject), its cash pays its lenders pari
passu (suspense first), under `guarantee` the owner's net money pays the rest, and what is left
is written off; the rest of the cash goes to the owner. Written-off principal becomes a claim
on the firm's used lot, recovered from its sale (`Bank.recover`)."""

from dataclasses import replace

import numpy as np
import pytest
from econostockes.capital import BOOK_EXIT_CAUSES
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM
from test_survival_books import BOOKS, LAYER1, _check_month, _firm
from test_survival_helpers import survival_economy

HEAD, A, B, C, BUYER = 0, 1, 2, 3, 4


def _economy(seed=3, **kw):
    return survival_economy(seed, capital=BOOKS, firm_books=True, **kw)


def _start_books(e):
    """The firm-cash identity from the state a test has set."""
    e._cash_start = e._capitalist_cash()
    for term in e._cash_flows:
        e._cash_flows[term] = 0


def _gaps(e):
    """The money identity and the per-bank book gaps, the clearing ledger settled first."""
    e._books.settle()
    return e.money_identity_gap(), e.bank_identity_gaps().tolist()


def _owe(e, head, b, coins):
    """`head`'s firm borrows `coins` at bank `b` (into its cash)."""
    e.firm_line[head] = max(int(e.firm_line[head]), e._firm_owed(head) + coins)
    e._lend_firm(head, b, coins)


def _set_cash(e, head, coins):
    """Firm cash to `coins`, the money moved from or to the owner (identities kept)."""
    delta = coins - int(e.firm_cash[head])
    e.money[head] -= delta
    e.firm_cash[head] += delta


def _zero_rate(e):
    e.money_config = replace(e.money_config, firm_risk_premium=False)
    e._base_firm_rate_ppb = lambda: 0


def test_unpaid_wage_is_distress():
    e = _economy(posted_wage=True)
    _firm(e, HEAD, [A, B], cash=40, money=0)
    e.firm_line[HEAD] = 0
    e._pay_posted(HEAD, [A, B])
    assert e._wage_unpaid[HEAD]
    assert e._exit_cause(HEAD) == "distress_wage"
    e._exit_step()
    assert e.firm_type[HEAD] == NO_FIRM
    assert e._exits[-1][0] == HEAD and e._exits[-1][3] == "distress_wage"


def test_default_is_distress():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=0)
    _owe(e, HEAD, 0, 50)
    _set_cash(e, HEAD, 0)
    e._firm_default(HEAD, ban=True, b=0)
    assert e._exit_cause(HEAD) == "distress_loan"
    e._wage_unpaid[HEAD] = True  # the loan comes first
    assert e._exit_cause(HEAD) == "distress_loan"


def test_solvent_loss_pays_creditors_then_owner():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=500)
    b = e._main_bank(HEAD)
    _owe(e, HEAD, b, 50)
    _set_cash(e, HEAD, 120)
    e._payroll_paid[HEAD] = {A}  # paid this month
    e._loss_months[HEAD] = 6
    assert e._exit_cause(HEAD) == "solvent_loss"
    _start_books(e)
    gaps, money, treasury = _gaps(e), int(e.money[HEAD]), e.treasury
    bank = e.banks[b]
    loans, equity = bank.loans, bank.equity
    e._close_firm(HEAD, "solvent_loss")
    assert e._firm_owed(HEAD) == 0 and bank.loans == loans - 50 and bank.equity == equity
    assert e.money[HEAD] == money + 70 and e.treasury == treasury
    assert e.firm_cash[HEAD] == 0 and not e._defaulted[HEAD]
    assert e._cash_flows["creditors"] == 50 and e._cash_flows["to_owner"] == 70
    assert e.firm_cash_gap() == 0 and _gaps(e) == gaps


def test_insolvent_firm_keeps_running():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=0)
    _owe(e, HEAD, e._main_bank(HEAD), 50)
    _set_cash(e, HEAD, 20)
    e._loss_months[HEAD] = 6
    assert e._book_coins(HEAD) == 0
    assert e._exit_cause(HEAD) is None
    e._firm_owner[HEAD] = False
    e._dormant_months[HEAD] = 7
    assert e._exit_cause(HEAD) is None


def test_assets_count_capital_at_fire_sale_value():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=0)
    _owe(e, HEAD, e._main_bank(HEAD), 50)
    _set_cash(e, HEAD, 20)
    e._loss_months[HEAD] = 6
    e._book_coins = lambda head, month=None: 60 if head == HEAD else 0
    assert e._exit_cause(HEAD) == "solvent_loss"  # 20 + 30 >= 50
    e._book_coins = lambda head, month=None: 58 if head == HEAD else 0
    assert e._exit_cause(HEAD) is None  # 20 + 29 < 50


def test_founding_month_excluded_from_loss():
    e = _economy()
    _firm(e, HEAD, [A], cash=1000, money=0)
    e._founded_month[HEAD] = e.month - 2
    n = e.config.n_agents
    for p in (-100, 10, 10):
        row = np.zeros(n, dtype=np.int64)
        row[HEAD] = p
        e._firm_profit_window.push(row)
    e._firm_pushed = 1
    assert e._firm_profit_window.mean(e._firm_months())[HEAD] < 0  # with the founding month
    e._loss_months[HEAD] = 5
    e._exit_step()
    assert e._loss_months[HEAD] == 0 and e.firm_type[HEAD] == CAPITALIST


def test_loss_month_counted_without_founding_month():
    e = _economy()
    _firm(e, HEAD, [A], cash=1000, money=0)
    e._founded_month[HEAD] = e.month - 2
    n = e.config.n_agents
    for p in (100, -10, -10):
        row = np.zeros(n, dtype=np.int64)
        row[HEAD] = p
        e._firm_profit_window.push(row)
    e._firm_pushed = 1
    e._exit_step()
    assert e._loss_months[HEAD] == 1


def test_solvent_dormant():
    e = _economy()
    _firm(e, HEAD, [], cash=10, money=0)
    e._firm_owner[HEAD] = False
    e._dormant_months[HEAD] = 6
    assert e._exit_cause(HEAD) is None
    e._dormant_months[HEAD] = 7
    assert e._exit_cause(HEAD) == "solvent_dormant"


def _two_lenders(e, cash, money=0, staff=()):
    _firm(e, HEAD, list(staff), cash=0, money=money)
    _owe(e, HEAD, 0, 40)
    _owe(e, HEAD, 1, 20)
    _set_cash(e, HEAD, cash)
    e.money[HEAD] = money
    _start_books(e)


def test_limited_liability_pro_rata():
    for cause, ban in (("solvent_loss", False), ("distress_loan", True)):
        e = _economy()
        _two_lenders(e, cash=30, money=25)
        gaps = _gaps(e)
        b0, b1 = e.banks[0], e.banks[1]
        r0, r1 = b0.loans, b1.loans
        e._end_firm(HEAD, cause)
        assert (r0 - b0.loans, r1 - b1.loans) == (40, 20)
        assert (b0.month.firm_write_offs, b1.month.firm_write_offs) == (20, 10)
        assert e._cash_flows["creditors"] == 30 and e._cash_flows["to_owner"] == 0
        assert e.money[HEAD] == 25 and e._firm_owed(HEAD) == 0
        assert not e._owner_debt[HEAD]
        assert e._banned(HEAD) == ban
        assert e.firm_cash_gap() == 0 and _gaps(e) == gaps


def test_suspense_paid_first():
    e = _economy()
    _firm(e, HEAD, [], cash=0, money=0)
    _owe(e, HEAD, 0, 40)
    e.banks[0].firm_suspense[HEAD] = 10
    _set_cash(e, HEAD, 25)
    e.money[HEAD] = 0
    _start_books(e)
    equity = e.banks[0].equity
    e._end_firm(HEAD, "solvent_loss")
    # 10 of suspense (income) and 15 of principal paid; 25 of principal written off
    assert e.banks[0].month.firm_write_offs == 25
    legal = e.banks[0].month.legal_costs
    assert e.banks[0].equity == equity + 10 - 25 - legal
    assert e.firm_cash_gap() == 0


def test_guarantee_owner_pays():
    e = _economy(guarantee=True)
    _two_lenders(e, cash=30, money=25)
    gaps = _gaps(e)
    b0, b1 = e.banks[0], e.banks[1]
    r0, r1 = b0.loans, b1.loans
    e._end_firm(HEAD, "solvent_loss")
    assert (r0 - b0.loans, r1 - b1.loans) == (40, 20)
    assert (b0.month.firm_write_offs, b1.month.firm_write_offs) == (3, 2)
    assert e.money[HEAD] == 0 and e._firm_owed(HEAD) == 0
    assert e._cash_flows["creditors"] == 30  # the owner's 25 is not firm cash
    assert e.firm_cash_gap() == 0 and _gaps(e) == gaps


def test_guarantee_net_of_household_debt():
    e = _economy(guarantee=True)
    e._household_debt = lambda agent: 15 if agent == HEAD else 0
    _two_lenders(e, cash=30, money=25)
    e._end_firm(HEAD, "solvent_loss")
    # net money 10 pays 7 and 3 of the 20 and 10 left
    assert (e.banks[0].month.firm_write_offs, e.banks[1].month.firm_write_offs) == (13, 7)
    assert e.money[HEAD] == 15


def test_lot_proceeds_recover_claims():
    e = _economy()
    _firm(e, HEAD, [], cash=0, money=0)
    e._endow_capital(HEAD, 10, 50_000)
    _owe(e, HEAD, 0, 20)
    _owe(e, HEAD, 1, 10)
    _set_cash(e, HEAD, 0)
    e.money[HEAD] = 0
    _firm(e, BUYER, [], cash=1000, money=0)
    _start_books(e)
    e._end_firm(HEAD, "distress_loan")
    assert e._lot_claims[HEAD] == {0: 20, 1: 10}
    assert any(lot[0] == HEAD for lot in e._used_lots)
    gaps = _gaps(e)
    b0, b1 = e.banks[0], e.banks[1]
    eq = (b0.equity, b1.equity)
    e._pay_lot(BUYER, HEAD, 15)
    assert (b0.recovered, b1.recovered) == (10, 5)
    assert (b0.equity - eq[0], b1.equity - eq[1]) == (10, 5)
    assert e.money[HEAD] == 0 and e._lot_claims[HEAD] == {0: 10, 1: 5}
    e._pay_lot(BUYER, HEAD, 30)
    assert (b0.recovered, b1.recovered) == (20, 10)
    assert e.money[HEAD] == 15 and HEAD not in e._lot_claims
    assert e.firm_cash[BUYER] == 955
    assert _gaps(e) == gaps and e.firm_cash_gap() == 0
    assert all(bank.identity_gap() == 0 for bank in e.banks)


def test_recover_counts_in_profit_and_resets():
    e = _economy()
    bank = e.banks[0]
    profit, cash = bank.profit(), bank.cash_profit()
    equity, out = bank.equity, bank.coins_out
    bank.recover(7)
    assert bank.recovered == 7 and bank.equity == equity + 7 and bank.coins_out == out - 7
    assert bank.profit() == profit + 7 and bank.cash_profit() == cash + 7
    assert bank.identity_gap() == 0
    bank.start_month()
    assert bank.recovered == 0


def test_claims_dropped_with_no_lot_left():
    e = _economy()
    _firm(e, HEAD, [], cash=0, money=0)
    e._endow_capital(HEAD, 10, 50_000)
    _owe(e, HEAD, 0, 20)
    _set_cash(e, HEAD, 0)
    _start_books(e)
    e._end_firm(HEAD, "distress_loan")
    assert e._lot_claims[HEAD] == {0: 20}
    e._used_lots = [lot for lot in e._used_lots if lot[0] != HEAD]  # scrapped
    e._age_used_lots()
    assert HEAD not in e._lot_claims


def test_no_claim_without_lot():
    e = _economy()
    _firm(e, HEAD, [], cash=0, money=0)
    _owe(e, HEAD, 0, 20)
    _set_cash(e, HEAD, 0)
    _start_books(e)
    e._end_firm(HEAD, "distress_loan")
    assert HEAD not in e._lot_claims


def test_household_debt_closes_no_firm():
    e = _economy()
    _firm(e, HEAD, [A], cash=300, money=10)
    e._household_debt = lambda agent: 400 if agent == HEAD else 0
    assert e._net_worth(HEAD) < 0  # "net_worth" would close it; "books" does not
    assert e._exit_cause(HEAD) is None


def test_arrears_worker_at_closure():
    # Review Focus 3: paid pro rata from what is held, once; no injection by the closing owner
    e = _economy(posted_wage=True, wage_search=True)
    _firm(e, HEAD, [A, B, C], cash=90, money=200)
    e.firm_line[HEAD] = 0
    assert e._posted(HEAD) == 50
    e._pay_posted(HEAD, [A])  # A is paid in full this month
    e._wage_unpaid[HEAD] = True
    assert e._owner_continues(HEAD)
    _start_books(e)
    e._close_firm(HEAD, e._exit_cause(HEAD))
    assert e._exits[-1][3] == "distress_wage"
    assert e._injected[HEAD] == 0 and e.money[HEAD] == 200
    assert e._agent_wage_income[A] == 50
    assert e._agent_wage_income[B] == e._agent_wage_income[C] == 20
    assert e._arrears[B] and e._arrears[C] and not e._arrears[A]
    for w in (A, B, C):
        assert e.employer[w] == -1 and e._reservation[w] == 50
    assert e.firm_cash_gap() == 0


def test_no_injection_at_closure_wright_wage():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=10_000)
    e.firm_line[HEAD] = 0
    e._close_firm(HEAD, "solvent_dormant")
    assert e._injected[HEAD] == 0 and e.money[HEAD] == 10_000
    assert e._agent_wage_income[A] == 0


def test_dormant_line_called():
    # Review Focus 5 (rate 0, ruling N13)
    for money, injected, cause in ((100, 20, None), (0, 0, "distress_loan")):
        e = _economy()
        _zero_rate(e)
        _firm(e, HEAD, [A], cash=0, money=money)
        _owe(e, HEAD, e._main_bank(HEAD), 50)
        _set_cash(e, HEAD, 30)
        e.money[HEAD] = money
        e._fire(HEAD, A)
        assert not e._firm_owner[HEAD] and e._owner_continues(HEAD)
        e._repay_head(HEAD, e._trailing_firm_tests() if e._smooth_on else None)
        assert e._injected[HEAD] == injected
        assert e._exit_cause(HEAD) == cause
        if cause is None:
            assert e._firm_owed(HEAD) == 0 and e.money[HEAD] == 80


def test_draw_keeps_next_due():
    # Task 9 review M3: the owner keeps next month's debt payment in the firm
    e = _economy()
    _zero_rate(e)
    _firm(e, HEAD, [A], cash=0, money=0)
    _owe(e, HEAD, e._main_bank(HEAD), 40)
    e.banks[e._main_bank(HEAD)].firm_rate_ppb[HEAD] = 0
    e.firm_cash[HEAD] = 300
    e._wanted_units = lambda head, s, k: 0
    e._buffer[HEAD] = 90
    e._undrawn[HEAD] = 500
    assert e._firm_due(HEAD) == 40
    e._owner_draws()
    assert e._draws[HEAD] == 170 and e.firm_cash[HEAD] == 130


def _firm_debt(e):
    return sum(int(bank.firm_debt.sum()) for bank in e.banks)


def test_closing_firm_does_not_borrow():
    # Task 10 review I-1: a bank does not lend to a firm winding up; the final pay is pro rata
    # from what the firm holds and its debt is unchanged
    e = _economy(posted_wage=True, wage_search=True)
    _firm(e, HEAD, [A, B, C], cash=120, money=0)
    e.firm_line[HEAD] = 1_000
    assert e._unused_line(HEAD, e._main_bank(HEAD)) >= 30  # the shortfall would fit
    debt = _firm_debt(e)
    _start_books(e)
    e._close_firm(HEAD, "solvent_dormant")
    assert _firm_debt(e) == debt and e._firm_owed(HEAD) == 0
    for w in (A, B, C):
        assert e._agent_wage_income[w] == 40 and e._arrears[w]
    assert e.firm_cash_gap() == 0


def test_closing_firm_does_not_borrow_w1():
    # the same under W1's final pay: nothing on the line, the draw from what the firm holds
    # (with the line this seed borrows 49 and pays 89)
    e = _economy()
    _firm(e, HEAD, [A], cash=40, money=0)
    e.firm_line[HEAD] = 1_000
    debt = _firm_debt(e)
    e._close_firm(HEAD, "solvent_dormant")
    assert _firm_debt(e) == debt
    assert e._agent_wage_income[A] <= 40


def test_coop_default_leaves_no_lot_claim():
    # review m-3: only a capitalist (books) firm's write-off becomes a claim on its lot
    e = _economy()
    e.firm_type[HEAD] = COOPERATIVE
    e.cash_bank[HEAD] = e.deposit_bank[HEAD]
    b = e._main_bank(HEAD)
    _owe(e, HEAD, b, 30)
    e._firm_default(HEAD, ban=False, b=b)
    assert HEAD not in e._written_month


def _buffer_firm(staff, paid, index=1.0):
    """HEAD's books firm under layer 1 with `staff` at `index`, `paid` wages paid this month,
    three months of 10-coin outlay rows, cash 300, no due, wanting no capital."""
    e = _economy(**LAYER1)
    _zero_rate(e)
    _firm(e, HEAD, staff, cash=300, money=0, index=index)
    e.firm_line[HEAD] = 0
    e._wanted_units = lambda head, s, k: 0
    n = e.config.n_agents
    for _ in range(3):
        row = np.zeros(n, dtype=np.int64)
        row[HEAD] = 10
        e._firm_outlay_window.push(row)
    e._firm_pushed = 1
    e._agent_wages_paid[HEAD] = paid
    return e


def test_buffer_holds_payroll_owed_after_late_hire():
    # Task 10 review (b): the only hire came after payday (no wage paid this month); the
    # buffer keeps next month's payroll from the investment budget and the owner's draw
    e = _buffer_firm([A], paid=0)
    e._set_buffers()
    assert e._buffer[HEAD] == 50
    assert e._investment_budget(HEAD) == 250
    e._undrawn[HEAD] = 500
    e._owner_draws()
    assert e._draws[HEAD] == 250 and e.firm_cash[HEAD] == 50


def test_buffer_holds_raised_payroll():
    # paid 2 x 50 this month, then raised to 60: the buffer keeps the new payroll, 120
    e = _buffer_firm([A, B], paid=100)
    e.wage_index[HEAD] = 1.2
    assert e._posted(HEAD) == 60
    e._set_buffers()
    assert e._buffer[HEAD] == 120
    assert e._investment_budget(HEAD) == 180


def test_budget_keeps_payroll_due_after_month_start_hire():
    # Task 10 fix round 2: 10b set the buffer for one worker (50); a hire after 10b raises this
    # month's bill to 100, and the 7b budget keeps all of it (none paid yet this month)
    e = _buffer_firm([A], paid=50)
    e._set_buffers()
    assert e._buffer[HEAD] == 50
    e._hire(HEAD, B)
    e._payroll_paid.clear()  # before step 8 no wage of this month is paid
    assert e._investment_budget(HEAD) == 200


def test_budget_skips_workers_paid_this_month():
    # a worker already paid this month (one wage a month) is not due again
    e = _buffer_firm([A, B, C], paid=0)
    e._buffer[HEAD] = 0
    e._payroll_paid.clear()
    e._payroll_paid[HEAD] = {A}
    assert e._investment_budget(HEAD) == 200


def test_budget_keeps_wages_of_open_vacancies():
    # Task 10 fix round 3: 2 open vacancies at 50 are committed payroll, kept out of the budget
    e = _buffer_firm([A], paid=50)
    e._set_buffers()
    e._payroll_paid.clear()
    assert e._investment_budget(HEAD) == 250
    e._vacancy_target[HEAD] = 3
    assert e._vacancies(HEAD) == 2
    assert e._investment_budget(HEAD) == 150


def test_no_wage_counts_paid_at_7b():
    # last month's payroll does not count as this month's at 7b: every worker's wage is due
    e = _economy(0, **LAYER1)
    seen = []
    orig = e._investment_step

    def step():
        seen.append((sum(len(p) for p in e._payroll_paid.values()), int(e._paid_month.sum())))
        orig()

    e._investment_step = step
    for _ in range(3):
        e.step_month()
    assert seen == [(0, 0)] * 3


@pytest.mark.slow
@pytest.mark.parametrize("arm", ["books_only", "books", "books_guarantee"])
def test_book_exits_keep_identities(arm):
    kw = {} if arm == "books_only" else dict(LAYER1)
    if arm == "books_guarantee":
        kw["guarantee"] = True
    e = _economy(0, **kw)
    causes = []
    for _ in range(36):
        r = e.step_month()
        _check_month(e, r)
        causes += [x[3] for x in e._exits]
    assert causes and set(causes) <= set(BOOK_EXIT_CAUSES)
    assert (e._undrawn[e.firm_type != CAPITALIST] == 0).all()
    assert (e.firm_cash[e.firm_type == NO_FIRM] == 0).all()


def test_guarantee_reaches_step_10_default():
    # an owner whose continuation test fails lets the line default at step 10 (no injection);
    # under `guarantee` the closure the same month recovers the written-off principal from
    # its net money; without it the owner keeps its money
    for guarantee, money, recovered in ((False, 100, 0), (True, 80, 20)):
        e = _economy(guarantee=guarantee)
        _zero_rate(e)
        _firm(e, HEAD, [], cash=0, money=0)
        bank = e.banks[e._main_bank(HEAD)]
        _owe(e, HEAD, e._main_bank(HEAD), 50)
        _set_cash(e, HEAD, 30)
        e.money[HEAD] = 100
        e._firm_owner[HEAD] = False
        e._loss_months[HEAD] = e.capital.exit_patience
        _start_books(e)
        e._repay_head(HEAD, e._trailing_firm_tests() if e._smooth_on else None)
        assert e._injected[HEAD] == 0 and e._defaulted[HEAD]
        gaps = _gaps(e)
        cause = e._exit_cause(HEAD)
        assert cause == "distress_loan"
        e._close_firm(HEAD, cause)
        assert e.money[HEAD] == money and bank.recovered == recovered
        assert _gaps(e) == gaps and e.firm_cash_gap() == 0

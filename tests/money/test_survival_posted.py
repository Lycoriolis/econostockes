"""Posted wages (survival plan A, task 3; spec section 5, "Posted wage"): under `posted_wage` a
capitalist pays each unpaid worker its posted wage round(index x <w>_0) at the payroll slot, with
no draw; a short firm borrows the whole shortfall on its line, else splits what it holds pro rata
(`bank.pro_rata_cuts`). A worker paid less is in arrears and the firm's wage is unpaid this
month. Co-ops and state firms read the staff-weighted mean posted wage where they read <w>."""

import math
from fractions import Fraction

import numpy as np
from econostockes.system import CAPITALIST
from test_survival_helpers import survival_economy

HEAD, A, B = 0, 1, 2


def _economy(**kw):
    return survival_economy(3, posted_wage=True, **kw)


def _firm(e, head, staff, index=1.0):
    for w in (head, *staff):
        if e.employer[w] >= 0:
            e._fire(int(e.employer[w]), w)
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = e.month
    e.wage_index[head] = index
    for w in staff:
        e._hire(head, w)


def _pay(e, head, money, line=0):
    e.money[head] = money
    e.firm_line[head] = line
    e._payroll_paid.clear()
    e._agent_wages_paid[:] = 0
    e._agent_wage_income[:] = 0
    e._arrears[:] = False
    e._wage_unpaid[:] = False
    e._pay_staff(head)


def test_posted_wage_is_rounded_index_times_average_wage():
    e = _economy()
    _firm(e, HEAD, [A, B], index=1.3)
    assert e._posted(HEAD) == 65


def test_pays_posted_wage_without_draw():
    e = _economy()
    _firm(e, HEAD, [A, B], index=1.3)
    e.money[HEAD] = 500
    e.firm_line[HEAD] = 0
    e._agent_wages_paid[:] = 0
    e._payroll_paid.clear()
    state = e.rng.bit_generator.state
    e._pay_staff(HEAD)
    assert e.rng.bit_generator.state == state
    assert e._agent_wages_paid[HEAD] == 130
    assert e.money[HEAD] == 370
    assert not e._arrears[[A, B]].any() and not e._wage_unpaid[HEAD]


def test_shortfall_paid_pro_rata():
    e = _economy()
    _firm(e, HEAD, [A, B])
    _pay(e, HEAD, 80)
    assert e._agent_wage_income[[A, B]].tolist() == [40, 40]
    assert e.money[HEAD] == 0
    assert e._arrears[[A, B]].all() and e._wage_unpaid[HEAD]
    _pay(e, HEAD, 81)
    assert e._agent_wage_income[[A, B]].tolist() == [41, 40]
    assert e.money[HEAD] == 0


def test_shortfall_borrowed_first():
    e = _economy()
    _firm(e, HEAD, [A, B])
    e._exposure_cap = None  # the month-0 bank's large-exposure cap would refuse 70
    owed = e._firm_owed(HEAD)
    _pay(e, HEAD, 30, line=owed + 100)
    assert e._firm_owed(HEAD) - owed == 70
    assert e._agent_wage_income[[A, B]].tolist() == [50, 50]
    assert e.money[HEAD] == 0
    assert not e._arrears[[A, B]].any() and not e._wage_unpaid[HEAD]


def test_final_pay_posted():
    e = _economy()
    _firm(e, HEAD, [A, B])
    e.money[HEAD] = 500
    e._payroll_paid.clear()
    e._agent_wage_income[:] = 0
    state = e.rng.bit_generator.state
    e._final_pay(HEAD, A)
    e._fire(HEAD, A)
    assert e.rng.bit_generator.state == state
    assert e._agent_wage_income[A] == 50
    e._final_pay(HEAD, A)  # paid once a month
    assert e._agent_wage_income[A] == 50


def test_short_final_pay_borrows_then_flags():
    # ruling N2: a final pay takes W1's shortfall rule, line first, then what is held
    e = _economy()
    _firm(e, HEAD, [A, B])
    owed = e._firm_owed(HEAD)
    e.money[HEAD] = 20
    e.firm_line[HEAD] = owed + 100
    e._payroll_paid.clear()
    e._agent_wage_income[:] = 0
    e._final_pay(HEAD, A)  # 30 borrowed: paid in full
    assert e._firm_owed(HEAD) - owed == 30
    assert e._agent_wage_income[A] == 50 and e.money[HEAD] == 0
    assert not e._arrears[A] and not e._wage_unpaid[HEAD]
    e.money[HEAD] = 20
    e.firm_line[HEAD] = e._firm_owed(HEAD) + 10
    e._final_pay(HEAD, B)  # the line gives 10 of the 30: paid 30, flagged
    assert e._agent_wage_income[B] == 30 and e.money[HEAD] == 0
    assert e._arrears[B] and e._wage_unpaid[HEAD] and not e._arrears[A]


def test_shortfall_borrowed_in_part():
    # controller ruling (task 3 review): the line lends what it can, the rest is split pro rata
    e = _economy()
    _firm(e, HEAD, [A, B])
    e._exposure_cap = None
    owed = e._firm_owed(HEAD)
    refusals = e._firm_refusals
    _pay(e, HEAD, 30, line=owed + 60)
    assert e._firm_owed(HEAD) - owed == 60
    assert e._agent_wage_income[[A, B]].tolist() == [45, 45]
    assert e.money[HEAD] == 0
    assert e._arrears[[A, B]].all() and e._wage_unpaid[HEAD]
    assert e._firm_refusals == refusals  # the line itself fell short: no bank refused


def test_bank_cut_lends_its_room_and_refuses_the_rest():
    # the month-0 exposure cap (57 to one borrower) cuts a 70-coin request within the line
    e = _economy()
    _firm(e, HEAD, [A, B])
    owed = e._firm_owed(HEAD)
    e.firm_line[HEAD] = owed + 100
    room = e._unused_line(HEAD)
    assert 0 < room < 70
    refusals = e._firm_refusals
    e.money[HEAD] = 30
    e._payroll_paid.clear()
    e._agent_wage_income[:] = 0
    e._pay_staff(HEAD)
    # the main bank lends its room; the rest is a refusal, and the second lender (on in this
    # arm) is asked for it
    assert e.banking.second_lender
    main = e._main_bank(HEAD)
    assert e.banks[main].firm_debt[HEAD] == room
    assert e._firm_owed(HEAD) - owed == 70 and e.second_bank[HEAD] not in (-1, main)
    assert e._agent_wage_income[[A, B]].tolist() == [50, 50]
    assert e._firm_refusals == refusals + 1


def test_closure_pays_unpaid_staff_pro_rata():
    # ruling S4: at closure the unpaid staff share what is held, not in hire order
    e = _economy()
    _firm(e, HEAD, [A, B, 3])
    e._payroll_paid.clear()
    e._agent_wage_income[:] = 0
    e.money[HEAD] = 500
    e._final_pay(HEAD, 3)  # paid this month: not paid again
    e.money[HEAD] = 60
    e.firm_line[HEAD] = 0
    e._close_firm(HEAD, "bankrupt")
    assert e._agent_wage_income[[A, B, 3]].tolist() == [30, 30, 50]
    assert e._arrears[[A, B]].all() and not e._arrears[3]
    assert (e.employer[[A, B, 3]] == -1).all()


def test_coops_read_mean_posted_wage():
    e = _economy()
    _firm(e, 10, [11], index=1.0)
    _firm(e, 20, [21, 22, 23, 24], index=1.2)
    for h in np.flatnonzero(e._firm_owner):
        if h not in (10, 20):
            for w in list(e._staff[h]):
                e._fire(int(h), w)
    assert e._mean_posted() == 58.0
    e._set_mean_wage()
    assert e._avg_wage == 58.0
    assert e._two_avg_wage == 116
    assert e._state_wage == max(round((1 + e.system.state_wage_premium) * 58.0), 1)
    assert e._coop_floor == math.ceil(Fraction(e.system.coop_income_floor) * 58)


def test_mean_posted_none_without_firm():
    # ruling S5: None with no staffed capitalist firm; <w> falls back to the mean index's wage
    e = _economy()
    _clear_firms(e)
    assert e._mean_posted() is None
    e._set_mean_wage()
    assert e._avg_wage == 50.0 and e._two_avg_wage == 100


def _clear_firms(e):
    for h in np.flatnonzero(e._firm_owner):
        for w in list(e._staff[h]):
            e._fire(int(h), w)


def test_mean_posted_at_nodes():
    # ruling S5's local form: the mean over the firms at the given nodes
    e = _economy()
    _clear_firms(e)
    _firm(e, 10, [11], index=1.0)
    _firm(e, 20, [21, 22, 23, 24], index=1.2)
    n10, n20 = int(e.home[10]), int(e.home[20])
    at_10 = [(1, 50)] + ([(4, 60)] if n20 == n10 else [])
    assert e._mean_posted([n10]) == sum(s * w for s, w in at_10) / sum(s for s, _ in at_10)
    assert e._mean_posted([n10, n20]) == 58.0
    empty = [n for n in range(e.graph.n_nodes) if n not in (n10, n20)]
    assert e._mean_posted(empty) is None


def test_wage_unpaid_resets_each_month():
    # ruling N1: the distress flag is this month's, cleared at month start
    e = _economy()
    e._wage_unpaid[:] = True
    e._pay_posted = lambda head, workers: None  # no wage paid, so none can be short
    e.step_month()
    assert not e._wage_unpaid.any()


def test_posted_wage_recorded():
    e = _economy(record_survival=True)
    rec = e.step_month().survival
    cap = e.firm_type == CAPITALIST
    expected = np.where(cap, np.maximum(np.round(e.wage_index * 50.0), 1), 0)
    assert rec.posted_wage.tolist() == expected.astype(np.int64).tolist()
    assert rec.arrears.tolist() == e._arrears.tolist()


def test_identities_and_arrears_under_posted_wages():
    # every coin accounted for each month; short months really happen, and their flag is set
    e = _economy()
    unpaid = 0
    borrowed = []
    part = e._borrow_part_for_wage
    e._borrow_part_for_wage = lambda head, short: borrowed.append(part(head, short)) or borrowed[-1]
    for _ in range(24):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert (e.money >= 0).all() and r.firm_cash.min() >= 0
        unpaid += int(e._wage_unpaid.sum())
    assert unpaid > 0 and e._arrears.any()
    assert sum(borrowed) > 0  # payroll shortfalls really drew on the line


class _Order:
    """A survival generator whose `permutation` returns a set order."""

    def __init__(self, order):
        self.order = order
        self.calls = 0

    def permutation(self, n):
        self.calls += 1
        return np.array(self.order[:n])


def test_remainder_coins_go_to_a_drawn_order():
    # final review m1: 100 coins for three wages of 50 split 34, 33, 33; with search on, the
    # extra coin goes to the worker drawn first, not to the earliest hire
    e = survival_economy(3, posted_wage=True, wage_search=True)
    c = next(h for h in range(10, 40) if e.employer[h] < 0 and not e._firm_owner[h])
    _firm(e, HEAD, [A, B, c])
    e._survival_rng = _Order([2, 0, 1])
    _pay(e, HEAD, 100)
    assert e._agent_wage_income[[A, B, c]].tolist() == [33, 33, 34]
    assert e._survival_rng.calls == 1
    e._survival_rng = _Order([2, 0, 1])
    _pay(e, HEAD, 90)  # 30 each: no remainder, no draw
    assert e._agent_wage_income[[A, B, c]].tolist() == [30, 30, 30]
    assert e._survival_rng.calls == 0

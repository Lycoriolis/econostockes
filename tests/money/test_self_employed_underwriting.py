"""Self-employed underwriting of household loans (owner-credit spec, task 3)."""

import numpy as np

from econostockes.money import MoneyConfig
from econostockes.system import CAPITALIST

from test_economy_underwriting import HH, economy

TRIGGER12 = dict(HH, smooth_underwriting=True, hh_smoothing_trigger=True)


def head_economy(on, age, pushes, last=50, money=30, start=0):
    """Agent 0 heads a capitalist firm founded `age` months ago; `pushes` is the list of
    monthly incomes pushed in the window (oldest first)."""
    e = economy(MoneyConfig(**TRIGGER12, self_employed_underwriting=on))
    for v in pushes:
        e._income_window.push(np.full(200, v, dtype=np.int64))
    e.month = len(pushes)
    e.firm_type[0] = CAPITALIST
    e._founded_month[0] = e.month - age
    e._income_start[0] = start
    e._income_last[:] = last
    e.money[:] = money
    return e


def test_young_head_gets_no_household_loan():
    e = head_economy(True, 5, [100] * 12)
    assert e._trailing_income()[0] == 100
    e._household_borrowing()
    assert e.bank.household_debt(0) == 0 and e.money[0] == 30
    off = head_economy(False, 5, [100] * 12)
    off._household_borrowing()
    assert off.bank.household_debt(0) == 70 and off.money[0] == 100


def test_old_head_borrows_on_income_since_founding():
    e = head_economy(True, 13, [40] * 13, last=10)
    e._household_borrowing()
    assert e.bank.household_debt(0) == 10 and e.money[0] == 40


def test_worker_unchanged():
    e = head_economy(True, 5, [100] * 12)
    off = head_economy(False, 5, [100] * 12)
    e._household_borrowing()
    off._household_borrowing()
    assert e.bank.household_debt(1) == off.bank.household_debt(1) == 70
    assert e.money[1] == off.money[1] == 100


def test_heir_counts_only_its_own_months():
    pushes = [200] * 9 + [60] * 3
    e = head_economy(True, 30, pushes, start=9)
    assert e._verified_income(e._trailing_income())[0] == 3 * 60 // 12 == 15


def test_verified_income_is_a_copy():
    e = head_economy(True, 5, [100] * 12)
    y = e._trailing_income()
    z = e._verified_income(y)
    assert z is not y and y[0] == 100 and z[0] == 0 and z[1] == 100

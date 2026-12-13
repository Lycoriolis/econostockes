"""Vacancy raises, rigidity, the reset without slack and rent sharing (survival plan A, task 6;
spec section 5, "Raises", "Rigidity", "Annual reset", "Rent sharing").

Under `vacancy_wages` step 1d flags last month's unfilled vacancies (`_unfilled`: vacancies
posted at 6c and no hire) and counts the months in a row without one (`_full_months`). At step
6, after the resets, each capitalist head (each its own wage) raises its wage index by
eps = random x `raise_step` when its vacancy went unfilled, kept only if a hire still pays at
the new posted wage (n + 1 within both n_MR at step 6c's revenues per unit and the one
affordability rule, `_affordable_staff`); cuts by the same step after `cut_patience` months
without a vacancy or in distress (funds below last 10b's buffer and a negative trailing mean
profit, the founding month left out; ruling N6). A firm short of its buffer never raises
(ruling N5). The reset is 0.6 x inflation since reset plus b x the growth of revenue per
worker (rent sharing), at least 0: no slack term and no catch-up.

The brief's raise case has credit money 200. Under the one affordability rule (task 4 review,
amendment R4) the n kept must have this month's wages still due in credit money and next
month's in what is left plus the revenue they earn at p_hat: at w 51 and p_hat 65 two workers
need 102 now and 210 - 102 + 130 >= 102, so the raise is kept with the credit money 210 the
tests give the firm, and blocked with 100 < 102."""

import math

import numpy as np
import pytest
from econostockes.system import CAPITALIST
from test_survival_helpers import set_node_price, survival_economy

HEAD = 0
STAFF = [1, 2, 3, 4, 5]


class _Stub:
    """A survival generator whose `random()` returns a set value."""

    def __init__(self, value: float) -> None:
        self.value = value
        self.calls = 0

    def random(self, *args):
        self.calls += 1
        return self.value


def _economy(**kw):
    return survival_economy(3, posted_wage=True, wage_search=True, vacancy_wages=True, **kw)


def _firm(e, staff, months=3, money=210, price=65):
    """HEAD's capitalist firm at index 1.0 (posted 50) with `staff`, founded `months` months
    ago, no window row (k 0), p_hat `price` at a node that sold nothing last month (a unit
    earns p_hat), money `money`, no line, no household debt."""
    for w in (HEAD, *staff):
        if e.employer[w] >= 0:
            e._fire(int(e.employer[w]), w)
    e.firm_type[HEAD] = CAPITALIST
    e.wage_index[HEAD] = 1.0
    for w in staff:
        e._hire(HEAD, w)
    e._founded_month[HEAD] = e.month - months
    e._firm_month_start()
    set_node_price(e, int(e.home[HEAD]), (price,))
    e.money[HEAD] = money
    e.firm_line[HEAD] = 0
    e._payroll_paid.clear()
    assert e._household_debt(HEAD) == 0
    assert e._posted(HEAD) == 50 and e._credit_money(HEAD) == money


def _only_head(e):
    """Leave HEAD the only capitalist firm, so step 6 touches no other head."""
    others = np.flatnonzero(e.firm_type == CAPITALIST)
    e.firm_type[others[others != HEAD]] = 0


def test_raise_when_vacancy_unfilled():
    e = _economy()
    _firm(e, STAFF[:1])
    _only_head(e)
    e._unfilled[HEAD] = True
    e._survival_rng = _Stub(0.8)
    e._wage_changes()
    assert e._survival_rng.calls == 1
    assert e.wage_index[HEAD] == pytest.approx(1.0152)
    assert e._posted(HEAD) == 51
    assert e._raises == 1 and e._cuts == 0


def test_raise_blocked_when_hire_stops_paying():
    # p_hat 50.5 pays 50 but not 51
    e = _economy()
    _firm(e, STAFF[:1], price=50.5)
    _only_head(e)
    e._unfilled[HEAD] = True
    e._survival_rng = _Stub(0.8)
    e._wage_changes()
    assert e._survival_rng.calls == 1  # drawn, then not kept
    assert e.wage_index[HEAD] == 1.0
    assert e._raises == 0


def test_raise_blocked_when_hire_is_not_affordable():
    # credit 100 < 2 x 51, the wages of two still due this month
    e = _economy()
    _firm(e, STAFF[:1], money=100)
    _only_head(e)
    e._unfilled[HEAD] = True
    e._survival_rng = _Stub(0.8)
    e._wage_changes()
    assert e.wage_index[HEAD] == 1.0 and e._raises == 0


def test_cut_after_patience():
    e = _economy(cut_patience=24)
    _firm(e, STAFF[:1])
    _only_head(e)
    e._full_months[HEAD] = 24
    e._survival_rng = _Stub(0.5)
    e._wage_changes()
    assert e.wage_index[HEAD] == pytest.approx(0.9905)
    assert e._full_months[HEAD] == 0
    assert e._cuts == 1 and e._raises == 0
    e = _economy(cut_patience=24)
    _firm(e, STAFF[:1])
    _only_head(e)
    e._full_months[HEAD] = 23
    e._survival_rng = _Stub(0.5)
    e._wage_changes()
    assert e.wage_index[HEAD] == 1.0 and e._cuts == 0 and e._survival_rng.calls == 0


def _losing(e, profit=-5, rows=3):
    """`rows` profit rows of `profit` for HEAD (founded `rows` months ago, the oldest row its
    founding month)."""
    n = e.config.n_agents
    e._founded_month[HEAD] = e.month - rows
    for _ in range(rows):
        row = np.zeros(n, dtype=np.int64)
        row[HEAD] = profit
        e._firm_profit_window.push(row)


def test_cut_in_distress():
    e = _economy()
    _firm(e, STAFF[:1], money=10)
    _only_head(e)
    _losing(e, -5)
    e._buffer[HEAD] = 90
    e._survival_rng = _Stub(0.5)
    e._wage_changes()
    assert e.wage_index[HEAD] == pytest.approx(0.9905) and e._cuts == 1


def test_short_of_buffer_with_profit_holds_and_does_not_raise():
    # ruling N5: short of its buffer, an unfilled firm does not raise; profit positive: holds
    e = _economy()
    _firm(e, STAFF[:1], money=210)
    _only_head(e)
    _losing(e, 5)
    e._buffer[HEAD] = 300
    e._unfilled[HEAD] = True
    e._survival_rng = _Stub(0.8)
    e._wage_changes()
    assert e.wage_index[HEAD] == 1.0 and e._raises == 0 and e._cuts == 0
    assert e._survival_rng.calls == 0


def test_founding_month_profit_is_left_out():
    # ruling N6: only the founding row is negative; the trailing mean leaves it out
    e = _economy()
    _firm(e, STAFF[:1], money=10)
    _only_head(e)
    n = e.config.n_agents
    e._founded_month[HEAD] = e.month - 2
    for profit in (-50, 5):
        row = np.zeros(n, dtype=np.int64)
        row[HEAD] = profit
        e._firm_profit_window.push(row)
    e._buffer[HEAD] = 90
    e._survival_rng = _Stub(0.5)
    e._wage_changes()
    assert e.wage_index[HEAD] == 1.0 and e._cuts == 0


def test_distress_funds_are_net_of_household_debt():
    e = _economy()
    _firm(e, STAFF[:1], money=100)
    assert e._owner_net_money(HEAD) == 100
    e._household_debt = lambda agent: 30 if agent == HEAD else 0
    assert e._owner_net_money(HEAD) == 70


def _due_reset(e, inflation, u=0.05):
    """HEAD's firm at its first anniversary: reset price 1, index now 1 + inflation."""
    months = e.money_config.wage_reset_months
    e.month = months  # founded in month 0
    _firm(e, STAFF[:1], months=months)
    _only_head(e)
    e._price_at_reset[HEAD] = 1.0
    e._index_at_found[HEAD] = 2.0  # a catch-up would raise toward it
    e._price_at_found[HEAD] = 1.0
    e.price_index = 1.0 + inflation
    e._unemployment_last = u


def test_reset_without_slack_or_catchup():
    e = _economy()
    _due_reset(e, 0.05)
    e._wage_resets()
    assert e.wage_index[HEAD] == pytest.approx(1.03)
    assert e._price_at_reset[HEAD] == pytest.approx(1.05)
    e = _economy()
    _due_reset(e, -0.02, u=0.3)
    e._wage_resets()
    assert e.wage_index[HEAD] == 1.0


def _rows(e, revenue, staff, k):
    n = e.config.n_agents
    for _ in range(k):
        r, s = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
        r[HEAD], s[HEAD] = revenue, staff
        e._firm_revenue_window.push(r)
        e._firm_staff_window.push(s)


def test_rent_sharing():
    e = _economy(rent_sharing=True)
    _due_reset(e, 0.05)
    _rows(e, 240, 2, e.money_config.wage_reset_months)
    e._rpw_at_reset[HEAD] = 100.0
    e._wage_resets()
    assert e.wage_index[HEAD] == pytest.approx(1.05)
    assert e._rpw_at_reset[HEAD] == pytest.approx(120.0)


def test_rent_growth_ignored_without_rent_sharing_and_at_first_reset():
    e = _economy()
    _due_reset(e, 0.05)
    _rows(e, 240, 2, e.money_config.wage_reset_months)
    e._rpw_at_reset[HEAD] = 100.0
    e._wage_resets()
    assert e.wage_index[HEAD] == pytest.approx(1.03)
    e = _economy(rent_sharing=True)
    _due_reset(e, 0.05)
    _rows(e, 240, 2, e.money_config.wage_reset_months)
    assert math.isnan(e._rpw_at_reset[HEAD])  # first reset: no stored value (N10)
    e._wage_resets()
    assert e.wage_index[HEAD] == pytest.approx(1.03)
    assert e._rpw_at_reset[HEAD] == pytest.approx(120.0)


def test_raises_draw_only_from_survival_rng():
    states = []
    for unfilled in (True, False):
        e = _economy()
        _firm(e, STAFF[:1])
        e._unfilled[:] = False
        e._full_months[:] = 0
        e._unfilled[HEAD] = unfilled
        before = e._survival_rng.bit_generator.state
        e._wage_resets()
        moved = e._survival_rng.bit_generator.state != before
        assert moved == unfilled
        states.append(e.rng.bit_generator.state)
        if unfilled:
            assert e.wage_index[HEAD] > 1.0
    assert states[0] == states[1]


def test_unfilled_and_full_months_at_step_1d():
    e = _economy()
    for h in (HEAD, 10, 20):
        e.firm_type[h] = CAPITALIST
        e._founded_month[h] = e.month - 5
    e._founded_month[20] = e.month - 1  # founded last month: it posted nothing at 6c
    e._vacancies_start[:] = 0
    e._vacancies_start[HEAD] = 2
    e._hires[:] = 0
    e._full_months[10] = 7
    e._full_months[20] = 3
    e._full_months[HEAD] = 4
    e._survival_month_start()
    assert e._unfilled[HEAD] and not e._unfilled[10] and not e._unfilled[20]
    assert e._full_months[HEAD] == 0 and e._full_months[10] == 8 and e._full_months[20] == 0
    e._vacancies_start[HEAD] = 2
    e._hires[HEAD] = 1
    e._survival_month_start()
    assert not e._unfilled[HEAD]


def test_buffer_from_outlays():
    e = _economy()
    _firm(e, STAFF[:1], months=2)
    _only_head(e)
    n = e.config.n_agents
    for _ in range(3):
        row = np.zeros(n, dtype=np.int64)
        row[HEAD] = 100
        e._firm_outlay_window.push(row)
    e._firm_pushed = 1
    e._agent_wages_paid[HEAD] = 50
    e._set_buffers()
    assert e._buffer[HEAD] == 90 and e._outlays_mean[HEAD] == 100
    for w in STAFF[1:3]:  # the floor is the payroll owed next month (task 10 review)
        e._hire(HEAD, w)
    e._set_buffers()
    assert e._buffer[HEAD] == 150


def test_wages_arm_runs_with_identities():
    e = survival_economy(0, posted_wage=True, wage_search=True, vacancy_wages=True)
    changes = 0
    for _ in range(24):
        rec = e.step_month()
        s = rec.survival
        assert (s.raises, s.cuts) == (e._raises, e._cuts)
        changes += s.raises + s.cuts
        assert rec.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert (e.money >= 0).all() and (e.firm_cash >= 0).all()
        assert e.capital_identity_gap() == 0
        capitalist = e.firm_type == CAPITALIST
        assert (s.buffer[~capitalist] == 0).all()
        assert (s.buffer[capitalist] >= 0).all()
        # the outlay row: wages + interest and suspense + principal paid this month
        assert (e._outlay_month >= e._agent_wages_paid * capitalist).all()
        assert (s.outlays[capitalist] >= 0).all()
    # at this seed vacancies are filled (slack), so the wage changes are cuts
    assert changes > 0

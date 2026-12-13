"""Firm windows and firing on trailing revenue (capital plan A, task 4; spec 4b-d): under
`smooth_firing` a capitalist keeps floor(2 x (R + credit money) / (2<w>)) staff, R the mean of
its revenue over the months it has existed (the founding month included, plan ruling S2)."""

from econostockes.economy import run
from econostockes.system import CAPITALIST, COOPERATIVE, STATE
from test_capital_helpers import base_economy


def _firm(e, head, firm_type, staff, founded):
    e.firm_type[head] = firm_type
    e._founded_month[head] = founded
    for w in staff:
        e._hire(head, w)


def _month_end(e, head, revenue):
    """Step 10b for a month in which `head` sold `revenue`, then the month counter moves on."""
    e._agent_revenue[:] = 0
    e._agent_wages_paid[:] = 0
    e._firm_interest_paid[:] = 0
    e._agent_revenue[head] = revenue
    e._firm_month_end()
    e.month += 1


def _no_cash(e, head):
    e.money[head] = 0
    e.firm_line[head] = 0  # no unused line, so the credit money is 0


def test_smooth_firing_keeps_staff_trailing_revenue_pays():
    e = base_economy(1, smooth_firing=True)
    _firm(e, 0, CAPITALIST, [1, 2, 3, 4, 5], founded=e.month)
    for _ in range(3):
        _month_end(e, 0, 150)
    e._firm_month_start()
    _no_cash(e, 0)
    e._two_avg_wage = 100  # <w> 50
    e._firing_rule(0)
    assert len(e._staff[0]) == 3


def test_smooth_firing_new_firm_uses_cash_only():
    e = base_economy(1, smooth_firing=True)
    # an earlier firm of the same head sold well; the firm founded now has no history
    _firm(e, 0, CAPITALIST, [1], founded=e.month)
    for _ in range(2):
        _month_end(e, 0, 400)
    e._firm_month_start()
    e._fire(0, 1)
    _firm(e, 0, CAPITALIST, [1, 2, 3, 4, 5], founded=e.month)
    e.money[0] = 100
    e.firm_line[0] = 0
    e._two_avg_wage = 100
    e._firing_rule(0)
    assert len(e._staff[0]) == 2


def test_window_mean_over_months_existed():
    e = base_economy(1, smooth_firing=True)
    _firm(e, 0, CAPITALIST, [1], founded=0)
    _month_end(e, 0, 999)  # month 0, an earlier firm of this head
    e._founded_month[0] = e.month  # founded again in month 1
    _month_end(e, 0, 60)  # the founding month counts
    _month_end(e, 0, 120)
    e._firm_month_start()
    assert e._firm_age()[0] == 2
    assert (e._firm_revenue_sum[0], e._firm_revenue_k[0]) == (180, 2)  # R = 90
    # at step 10b, after the push, the windows hold this month too (ruling S2)
    _month_end(e, 0, 30)
    e.month -= 1
    assert e._firm_months()[0] == 3
    assert e._firm_revenue_window.mean(e._firm_months())[0] == 70


def test_profit_window_subtracts_wages_wear_and_interest():
    e = base_economy(1, smooth_firing=True)
    _firm(e, 0, CAPITALIST, [1, 2], founded=e.month)
    e._agent_revenue[0] = 200
    e._agent_wages_paid[0] = 120
    e._wear_month[0] = 10
    e._firm_interest_paid[0] = 5
    e._firm_month_end()
    assert e._firm_profit_window.mean(e._firm_months())[0] == 65
    assert e._firm_staff_window.mean(e._firm_months())[0] == 2


def test_coop_and_state_unchanged():
    for firm_type in (COOPERATIVE, STATE):
        e = base_economy(1, smooth_firing=True)
        _firm(e, 0, firm_type, [1, 2, 3], founded=e.month)
        _month_end(e, 0, 500)
        assert e._firm_revenue_window.mean(e._firm_months())[0] == 0  # 0 for non-capitalists
        e._firm_month_start()
        _no_cash(e, 0)
        e._firing_rule(0)
        assert len(e._staff[0]) == 3


def test_switch_off_fires_on_cash():
    e = base_economy(1)
    assert not hasattr(e, "_firm_revenue_window")
    _firm(e, 0, CAPITALIST, [1, 2, 3, 4, 5], founded=e.month)
    e.money[0] = 100
    e.firm_line[0] = 0
    e._two_avg_wage = 100
    e._firing_rule(0)
    assert len(e._staff[0]) == 2


def test_smooth_firing_month_keeps_identities():
    e = base_economy(2, smooth_firing=True)
    for _ in run(e, 4):
        assert e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
    assert e._firm_revenue_window._count == 4


def test_smooth_firing_doubles_the_exact_mean():
    # floor(2 (S / k + credit money) / 2<w>) in integers: S 101 over k 2 months, <w> 50.5.
    # Flooring the mean first (50) would keep floor(100 / 101) = 0 workers; exactly it is 1.
    e = base_economy(1, smooth_firing=True)
    _firm(e, 0, CAPITALIST, [1, 2, 3], founded=e.month)
    _month_end(e, 0, 50)
    _month_end(e, 0, 51)
    e._firm_month_start()
    _no_cash(e, 0)
    e._two_avg_wage = 101
    e._firing_rule(0)
    assert len(e._staff[0]) == 1

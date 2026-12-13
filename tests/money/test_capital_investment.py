"""Investment from internal funds (capital plan A, task 7; spec "Investment", "Financing", 4b-a,
c, j).

At step 7b each capitalist head with staff, in index order, targets K* = ceil(25 x expected
staff) units (the staff window's exact mean over the months the firm has existed), orders only
when installed + pending units fall below (1 - band) K* and the expected unit return beats the
monthly loan rate, wants K* - K - pending (cut to ceil(growth x K) once K > 0), and spends at
most its money less household debt less the wage buffer, never less than one unit's price. The
coins wait at the CB as spending at the home market. At clearing the units are allocated by
largest remainder, pending, then installed at the end of step 9; a market without goods refunds
the order. Investment draws nothing."""

import numpy as np
from econostockes.capital import (
    allocate_units,
    capital_target,
    capital_wanted,
    expected_unit_return,
)
from econostockes.economy import run
from econostockes.system import CAPITALIST
from test_capital_helpers import base_economy

ON = {"capital_enabled": True}


def _firm(e, head, staff, founded=0):
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = founded
    for w in staff:
        e._hire(head, w)


def _staff_history(e, head, staff, months):
    """Push `months` rows of `staff` for `head` (0 for everyone else) and move the month on."""
    row = np.zeros(e.config.n_agents, dtype=np.int64)
    row[head] = staff
    for _ in range(months):
        e._firm_staff_window.push(row)
    e.month = e._founded_month[head] + months


def test_allocate_units_largest_remainder():
    assert allocate_units(10, 100, {3: 25, 7: 25}) == {3: 3, 7: 2}  # tie to the lower head
    assert allocate_units(10, 100, {3: 24, 7: 27}) == {3: 2, 7: 3}
    # total floor(goods x sum / spent): every coin of a market made only of orders buys
    assert allocate_units(7, 30, {1: 10, 2: 20}) == {1: 2, 2: 5}
    assert sum(allocate_units(3, 1_000, {1: 1, 2: 1}).values()) == 0  # too few coins: 0 units
    assert allocate_units(0, 50, {4: 50}) == {4: 0}


def test_capital_target_exact_mean():
    # ruling S6: ceil(per_worker x sum / k) in integers, not 25 x floor(mean)
    assert capital_target(19, 10, 25) == 48  # mean staff 1.9
    assert capital_target(20, 10, 25) == 50
    assert capital_target(0, 0, 25) == 0  # no month yet


def test_band_and_target():
    assert capital_wanted(210, 0, 250, 0.2, 0.5) == 0  # within the band
    assert capital_wanted(190, 0, 250, 0.2, 0.5) == 60  # up to K*, the cap 95 does not bind
    assert capital_wanted(100, 0, 250, 0.2, 0.5) == 50  # wants 150, cut to ceil(0.5 x 100)
    assert capital_wanted(150, 50, 250, 0.2, 0.5) == 0  # pending units count
    assert capital_wanted(199, 0, 250, 0.2, None) == 51  # no growth cap
    assert capital_wanted(200, 0, 250, 0.2, 0.5) == 0  # exactly (1 - band) K*: no order
    # through the economy: K* = 250 from 10 staff
    e = base_economy(1, **ON)
    _firm(e, 0, list(range(1, 11)))
    _staff_history(e, 0, 10, 3)
    e.money[0] = 100_000
    e._endow_capital(0, 210, 1_000)
    assert e._investment_units(0) == 0
    e._vintages[0] = []
    e._endow_capital(0, 190, 1_000)
    assert e._investment_units(0) == 60


def test_first_purchase_reaches_target():
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    _staff_history(e, 0, 2, 4)
    e.money[0] = 100_000
    assert e._investment_units(0) == 50  # K = 0: no growth cap (4b-a)
    assert capital_wanted(0, 0, 50, 0.2, 0.5) == 50


def test_buffer_limits_the_order():
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    e._two_avg_wage = 100  # <w> = 50
    e.money[0] = 400
    assert e.capital.cash_buffer_months == 3
    assert e._investment_budget(0) == 400 - 3 * 2 * 50
    assert e._spend_cap(0) == 100  # the same reserve in the spending cap (ruling S13)
    # with the buffer below one month, owner_keeps_payroll's month still holds
    f = base_economy(1, capital_enabled=True, cash_buffer_months=0)
    _firm(f, 0, [1, 2])
    f._two_avg_wage = 100
    f.money[0] = 400
    assert f._investment_budget(0) == 300 and f._spend_cap(0) == 300
    # the budget is never negative and nets household debt
    e.money[0] = 250
    assert e._investment_budget(0) == 0


def test_order_spends_within_budget_at_home():
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    _staff_history(e, 0, 2, 4)
    e._two_avg_wage = 100
    home = int(e.home[0])
    e.last_price[home] = 2.5
    e.money[0] = 400  # budget 100 < ceil(50 x 2.5) = 125
    total = e.total_money()
    state = e.rng.bit_generator.state
    cap_state = e._capital_rng.bit_generator.state
    e._investment_step()
    assert e.rng.bit_generator.state == state  # investment draws nothing
    assert e._capital_rng.bit_generator.state == cap_state
    assert e.money[0] == 300
    assert e._spent[home] == 100 and e._spent_from[home, home] == 100
    assert e._capital_orders[home] == {0: 100}
    assert 0 not in e._spenders[home]  # ruling N15: own book-keeping
    assert e.total_money() == total
    # no order below one unit's price
    f = base_economy(1, **ON)
    _firm(f, 0, [1, 2])
    _staff_history(f, 0, 2, 4)
    f._two_avg_wage = 100
    f.last_price[int(f.home[0])] = 5.0
    f.money[0] = 304  # budget 4 < 5
    f._investment_step()
    assert f.money[0] == 304 and not f._capital_orders[int(f.home[0])]


def test_gate_blocks_at_high_rate():
    # 0.5 x (1 - 0) / 25 - 0.0094 = 0.0106 a month against (r + 0.02) / 12
    assert expected_unit_return(0.5, 25, 0.0, 0.0094) == 0.5 / 25 - 0.0094
    for rate, orders in ((0.2, False), (0.02, True)):
        e = base_economy(1, **ON)
        _firm(e, 0, [1, 2])
        _staff_history(e, 0, 2, 4)
        e.money[0] = 100_000
        e.firm_share_last[0] = 0.0
        e.policy_rate = rate
        assert (e._investment_units(0) > 0) == orders
    # off under return_gate=False
    e = base_economy(1, capital_enabled=True, return_gate=False)
    _firm(e, 0, [1, 2])
    _staff_history(e, 0, 2, 4)
    e.money[0] = 100_000
    e.policy_rate = 0.2
    assert e._investment_units(0) == 50


def test_units_installed_at_clearing():
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    _firm(e, 4, [5])
    home = int(e.home[0])
    e.home[4] = home
    _staff_history(e, 0, 2, 4)
    e.money[0] = 100_000
    e.last_price[home] = 2.0
    e._investment_step()  # 50 units at 2 coins: 100 coins
    assert e._capital_orders[home] == {0: 100}
    # another spender adds 100 coins; 30 units on sale (one firm's own goods included)
    e._spent[home] += 100
    e._spent_from[home, home] += 100
    e._spenders[home][9] = 100
    e.goods = {4: 20, 0: 10}
    total = e.total_money()
    e._clear_markets()
    # floor(30 x 100 / 200) = 15 units at 1000 x 100 / 15 milli
    assert e._vintages[0] == [[15, 100_000 // 15, e.month]]
    assert e._capital_pending[0] == 0
    assert e._capital_bought == 15 and e.capital_identity_gap() == 0
    assert e._invested_units[0] == 15 and e._invested_coins[0] == 100
    assert e.total_money() == total  # the coins are revenue to the sellers


def test_zero_units_allocated_coins_are_final():
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    _firm(e, 4, [5])
    home = int(e.home[0])
    e.home[4] = home
    _staff_history(e, 0, 2, 4)
    e.money[0] = 100_000
    e.last_price[home] = 1.0
    e._investment_step()  # 50 coins
    e._spent[home] += 10_000
    e._spenders[home][9] = 10_000
    e.goods = {4: 10}  # floor(10 x 50 / 10050) = 0 units
    e._clear_markets()
    assert e._vintages[0] == [] and e._capital_pending[0] == 0
    assert e._capital_bought == 0 and e.capital_identity_gap() == 0
    assert e._invested_coins[0] == 50 and e._invested_units[0] == 0
    assert e.money[0] == 100_000 - 50  # not refunded


def test_order_without_goods_refunded():
    # Review Focus 3: a capital order at a market with no goods is refunded in full
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    _staff_history(e, 0, 2, 4)
    e.money[0] = 100_000
    home = int(e.home[0])
    bank_gaps = e.bank_identity_gaps()  # the test set the owner's money without posting
    e._investment_step()
    assert e.money[0] < 100_000
    total, gap = e.total_money(), e.money_identity_gap()
    e.goods = {}
    e._clear_markets()
    assert e.money[0] == 100_000
    assert e._vintages[0] == [] and e._capital_pending[0] == 0
    assert e._capital_bought == 0 and e.capital_identity_gap() == 0
    assert e._invested_coins[0] == 0
    assert e.total_money() == total and e.money_identity_gap() == gap
    assert (e.bank_identity_gaps() == bank_gaps).all()
    assert e._capital_orders[home] == {}


def test_investment_month_keeps_identities():
    # A fast check over whole months (exit rule off; the 60-month test with closures of
    # capital-holding firms is Task 8's).
    e = base_economy(3, **ON)
    invested = sold = orphaned = 0
    for _ in range(8):
        r = e.step_month()
        assert e.capital_identity_gap() == 0
        assert e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert (r.capital.invested_units >= 0).all()
        invested += int(r.capital.invested_units.sum())
        sold += r.capital.used_sold
        orphaned += r.capital.used_orphaned
    assert invested > 0
    # units are bought new or used (task 8); those of a firm that ended before clearing are
    # listed on arrival instead of installed
    assert e._capital_bought + sold == invested + orphaned


def test_capital_off_runs_no_investment():
    e = base_economy(2)
    run(e, 2)
    assert e._capital_bought == 0 and all(not o for o in e._capital_orders)

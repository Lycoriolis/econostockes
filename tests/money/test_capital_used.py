"""The used-capital market (capital plan A, task 8; spec 4b-b, Review Focus 4).

A capitalist firm that ends holding capital lists its vintages as one lot [seller, node, units,
unit price, months listed] at its owner's home node, priced at max(1, floor(`fire_sale_haircut`
x book / units)) coins a unit. At step 7b every investing firm's wanted units are collected
first; then each lot, oldest first (ties to the lower seller), is split over the buyers whose
home is the lot's node or a neighbour, pro rata to their wanted units (capped by budget at the
lot price) with `allocate_units`' largest remainder. Payment goes at once from the buyer to the
seller's account; while the former owner owes on its line, the proceeds pay its lenders pari
passu first. Bought units are pending at the price paid and installed at clearing; the market
order is for the rest. At 10b each lot offered this month ages a month and is scrapped unsold
after `used_unsold_months`. The used market draws nothing."""

import numpy as np
import pytest
from econostockes.economy import run
from econostockes.system import CAPITALIST, NO_FIRM
from test_capital_helpers import base_economy

ON = {"capital_enabled": True, "exit_rule": "net_worth"}


def _firm(e, head, staff, founded=0):
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = founded
    for w in staff:
        e._hire(head, w)


def _staff_history(e, head, staff, months):
    row = np.zeros(e.config.n_agents, dtype=np.int64)
    row[head] = staff
    for _ in range(months):
        e._firm_staff_window.push(row)
    e.month = e._founded_month[head] + months


def _no_gate(e):
    e.firm_share_last[:] = 0.0
    e.policy_rate = 0.0
    e._price_known[:] = True  # every node has cleared at a price


def test_closure_lists_capital_at_haircut():
    e = base_economy(1, **ON)
    _firm(e, 0, [1])
    e.month = 5
    e._endow_capital(0, 40, 100_000)  # 40 units at 100 coins, installed now: book 4,000
    assert e._book_coins(0) == 4_000
    e._close_firm(0, "voluntary")
    assert e._used_lots == [[0, int(e.home[0]), 40, 50, 0]]  # 0.5 x 4,000 / 40
    assert e._vintages[0] == [] and e.firm_type[0] == NO_FIRM
    assert e._listed_month == 40 and e._capital_scrapped == 0
    assert e.capital_identity_gap() == 0
    # the price is at least one coin
    f = base_economy(1, **ON)
    _firm(f, 0, [1])
    f._endow_capital(0, 10, 100, month_installed=-100)  # fully amortised: book 0
    f._close_firm(0, "voluntary")
    assert f._used_lots[0][2:4] == [10, 1]


def test_buyer_takes_used_units_first():
    e = base_economy(1, **ON)
    _no_gate(e)
    _firm(e, 0, [1])
    e._endow_capital(0, 30, 100_000)  # book 3,000: 30 units at 50
    e._close_firm(0, "voluntary")
    _firm(e, 4, [5, 6])  # home node 0, as the seller
    _staff_history(e, 4, 2, 4)  # K* = 50
    e.money[4] = 100_000
    home = int(e.home[4])
    e.last_price[home] = 60.0  # new units cost more than the lot's 50
    seller_money = int(e.money[0])
    total = e.total_money()
    state = e.rng.bit_generator.state
    cap_state = e._capital_rng.bit_generator.state
    e._investment_step()
    assert e.rng.bit_generator.state == state  # the used market draws nothing
    assert e._capital_rng.bit_generator.state == cap_state
    assert e._used_lots == []  # 30 used units bought first
    assert e._capital_pending[4] == 30 and e._pending_cost[4] == 1_500
    assert e.money[0] == seller_money + 1_500
    assert e._capital_orders[home] == {4: 1_200}  # the other 20 units at the market, at 60
    assert e.money[4] == 100_000 - 1_500 - 1_200
    assert e._used_sold_month == 30 and e._invested_coins[4] == 1_500
    assert e.total_money() == total and e.capital_identity_gap() == 0
    # installed at clearing with the market's units, at the price paid
    e._spent[home] += 58_800
    e._spent_from[home, home] += 58_800
    e._spenders[home][9] = 58_800
    e.goods = {8: 1_000}  # 1,000 x 1,200 / 60,000 = 20 units
    e._clear_markets()
    assert e.capital_units(4) == 50 and e._capital_pending[4] == 0
    assert e.capital_identity_gap() == 0


def test_used_units_split_pro_rata_and_by_reach():
    e = base_economy(1, **ON)
    _no_gate(e)
    _firm(e, 0, [8])
    e._endow_capital(0, 20, 100_000)  # 20 units at 50 at node 0
    e._close_firm(0, "voluntary")
    _firm(e, 4, [12, 16, 20])  # node 0, wants 75
    _firm(e, 1, [13])  # node 1, a neighbour of node 0, wants 25
    _firm(e, 2, [14, 18])  # node 2, also a neighbour; budget for 2 units only
    _firm(e, 9, [17])  # node 1
    assert e.home[9] == 1
    row = np.zeros(e.config.n_agents, dtype=np.int64)
    for head, staff in ((4, 3), (1, 1), (2, 2), (9, 1)):
        row[head] = staff
        e.money[head] = 100_000
    for _ in range(4):
        e._firm_staff_window.push(row)
    e.month = 4
    e._two_avg_wage = 0
    e.money[2] = 100
    e.last_price[:] = 1_000.0  # no market order
    e._investment_step()
    # demands 75, 25, 2, 25 for 20 units: floors 11, 3, 0, 3, the rest by largest remainder
    bought = {h: int(e._capital_pending[h]) for h in (4, 1, 2, 9)}
    assert sum(bought.values()) == 20
    assert bought == {4: 12, 1: 4, 2: 0, 9: 4}
    assert e._used_lots == []
    # node 2 does not reach node 1: a lot there is not offered to the firm at node 2
    f = base_economy(1, **ON)
    _no_gate(f)
    _firm(f, 5, [8])  # home node 1
    f._endow_capital(5, 20, 100_000)
    f._close_firm(5, "voluntary")
    _firm(f, 2, [14, 18])  # node 2
    _staff_history(f, 2, 2, 4)
    f.money[2] = 100_000
    f.last_price[:] = 1_000.0
    assert 1 not in f._destinations[2]
    f._investment_step()
    assert f._capital_pending[2] == 0 and f._used_lots[0][2] == 20


def test_oldest_lot_first():
    e = base_economy(1, **ON)
    _no_gate(e)
    _firm(e, 8, [12])
    e._endow_capital(8, 10, 100_000)
    e._close_firm(8, "voluntary")  # node 0, price 50
    e._used_lots[0][4] = 3  # listed three months ago
    _firm(e, 0, [16])
    e._endow_capital(0, 10, 50_000)
    e._close_firm(0, "voluntary")  # node 0, price 25, listed now
    _firm(e, 4, [20])  # wants 25
    _staff_history(e, 4, 1, 4)
    e.money[4] = 100_000
    e._two_avg_wage = 0
    e.last_price[:] = 1_000.0
    e._investment_step()
    # the older lot (seller 8) first, then 10 of the newer: 25 wanted, 20 on offer
    assert e._used_lots == []
    assert e._pending_cost[4] == 10 * 50 + 10 * 25
    # same age: the lower seller first
    f = base_economy(1, **ON)
    _no_gate(f)
    for seller in (8, 0):
        _firm(f, seller, [12 + seller])
        f._endow_capital(seller, 20, 100_000)
        f._close_firm(seller, "voluntary")
    _firm(f, 4, [20])
    _staff_history(f, 4, 1, 4)
    f.money[4] = 100_000
    f._two_avg_wage = 0
    f.last_price[:] = 1_000.0
    f._investment_step()
    assert f._used_lots == [[8, 0, 15, 50, 0]]


def test_seller_never_buys_its_own_lot():
    # a former owner that has founded again does not buy back its closure capital
    e = base_economy(1, **ON)
    _no_gate(e)
    _firm(e, 0, [1])
    e._endow_capital(0, 20, 100_000)
    e._close_firm(0, "voluntary")
    _firm(e, 0, [2])  # founded again, at the lot's node
    _staff_history(e, 0, 1, 4)
    e.money[0] = 100_000
    e._two_avg_wage = 0
    e.last_price[:] = 1_000.0
    e._investment_step()
    assert e._capital_pending[0] == 0 and e._used_lots[0][2] == 20
    assert e._used_sold_month == 0
    assert e._capital_orders[int(e.home[0])] == {0: 25_000}  # new units only


def _lot_and_buyer(price_at_home, known=True):
    e = base_economy(1, **ON)
    _no_gate(e)
    e._price_known[:] = known
    _firm(e, 0, [1])
    e._endow_capital(0, 20, 100_000)  # lot price 50 at node 0
    e._close_firm(0, "voluntary")
    _firm(e, 4, [5])  # node 0
    _staff_history(e, 4, 1, 4)
    e.money[4] = 100_000
    e._two_avg_wage = 0
    e.last_price[:] = price_at_home
    e._investment_step()
    return e


def test_used_units_only_below_the_local_market_price():
    # controller ruling: a lot is bought only when its price is below the buyer's most
    # recent market price, what it expects to pay for new units
    cheaper = _lot_and_buyer(51.0)
    assert cheaper._capital_pending[4] == 20 and cheaper._used_lots == []
    for price in (50.0, 40.0):  # not below: new units only
        dear = _lot_and_buyer(price)
        assert dear._capital_pending[4] == 0 and dear._used_lots[0][2] == 20
        assert dear._capital_orders[0] == {4: int(25 * price)}
    # a node that has never cleared at a price: no used units
    unknown = _lot_and_buyer(1_000.0, known=False)
    assert unknown._capital_pending[4] == 0 and unknown._used_lots[0][2] == 20
    # the most recent price counts: a node that cleared once keeps it through empty months
    e = base_economy(1, **ON)
    e._spent[0] = 100
    e._spenders[0][9] = 100
    e.goods = {8: 2}
    e._clear_markets()
    assert e._price_known[0] and e.last_price[0] == 50.0
    e._clear_markets()  # a month without a price at node 0
    assert e._price_known[0] and e.last_price[0] == 50.0


def test_unsold_lot_scrapped_after_twelve_months():
    e = base_economy(1, **ON)
    _firm(e, 0, [1])
    e._endow_capital(0, 40, 100_000)
    e._close_firm(0, "voluntary")
    assert e.capital.used_unsold_months == 12
    for months in range(1, 12):
        e._lots_offered = len(e._used_lots)
        e._age_used_lots()
        assert e._used_lots[0][4] == months
    e._scrapped_month = 0
    e._lots_offered = len(e._used_lots)
    e._age_used_lots()
    assert e._used_lots == []
    assert e._capital_scrapped == 40 and e._scrapped_month == 40
    assert e.capital_identity_gap() == 0
    # a lot listed after this month's offers does not age this month
    _firm(e, 0, [1])
    e._endow_capital(0, 5, 100_000)
    e._lots_offered = 0
    e._close_firm(0, "voluntary")
    e._age_used_lots()
    assert e._used_lots[0][4] == 0


def _owing_seller(e, debts):
    """Head 0 closes with 40 units (book 4,000, lot price 50) owing `debts` {bank: (principal,
    suspense)} on its line."""
    _firm(e, 0, [1])
    for b, (principal, suspense) in debts.items():
        bank = e.banks[b]
        bank.firm_debt[0] = principal
        bank.firm_suspense[0] = suspense
        bank.loans += principal
    e._owner_debt[0] = True
    e._endow_capital(0, 40, 100_000)
    e._close_firm(0, "voluntary")


def _buyer(e, head=4, staff=(5,)):
    _firm(e, head, list(staff))
    _staff_history(e, head, len(staff), 4)  # K* = 25 a worker
    e.money[head] = 1_000  # budget 1,000: 20 units at 50, no market order
    e._two_avg_wage = 0
    e.last_price[:] = 1_000.0


def test_proceeds_go_to_former_owner_who_stays_liable():
    # Review Focus 4, ruling S8: while the former owner owes, the proceeds pay its lenders
    # (suspense, then principal), and only the rest goes to the owner
    e = base_economy(1, **ON)
    _no_gate(e)
    _owing_seller(e, {0: (600, 100)})
    _buyer(e)  # buys 20 units: 1,000 coins
    owner = int(e.money[0])
    loans, equity = int(e.banks[0].loans), int(e.banks[0].equity)
    total = e.total_money()
    e._investment_step()
    assert e._pending_cost[4] == 1_000
    assert e.banks[0].firm_debt[0] == 0 and e.banks[0].firm_suspense[0] == 0
    assert e.money[0] == owner + 300
    assert e.banks[0].loans == loans - 600 and e.banks[0].equity == equity + 100
    assert not e._owner_debt[0]
    assert e.total_money() == total - 700  # paid to the bank: out of money
    # the owner owes more than the proceeds: two lenders pari passu, the rest called at step 10
    f = base_economy(1, **ON)
    _no_gate(f)
    _owing_seller(f, {0: (1_000, 0), 2: (3_000, 0)})
    _buyer(f)
    f.money[0] = 5_000
    f._investment_step()  # 1,000 coins of proceeds: 250 and 750
    assert f.banks[0].firm_debt[0] == 750 and f.banks[2].firm_debt[0] == 2_250
    assert f.money[0] == 5_000
    paid_before = int(f.banks[0].month.principal_repaid + f.banks[2].month.principal_repaid)
    f._firm_repayments()  # step 10: the former owner pays on what is left
    paid = int(f.banks[0].month.principal_repaid + f.banks[2].month.principal_repaid)
    left = int(f.banks[0].firm_debt[0] + f.banks[2].firm_debt[0])
    assert paid > paid_before and not f._defaulted[0]
    # nothing collected twice: proceeds + step 10's principal + what is left = the debt
    assert 1_000 + (paid - paid_before) + left == 4_000
    assert f.money[0] <= 5_000 - (paid - paid_before)  # from the owner's money
    # a debt-free former owner keeps every coin
    g = base_economy(1, **ON)
    _no_gate(g)
    _owing_seller(g, {})
    _buyer(g)
    owner = int(g.money[0])
    g._investment_step()
    assert g.money[0] == owner + 1_000


def test_pending_units_of_closed_firm_are_listed():
    # controller ruling: units ordered by a firm that ends before they are installed belong to
    # the former owner and are listed as its lot; a firm it founds again starts without capital
    e = base_economy(1, **ON)
    _no_gate(e)
    _firm(e, 4, [5])
    _staff_history(e, 4, 1, 4)
    e.money[4] = 100_000
    home = int(e.home[4])
    e.last_price[home] = 2.0
    e._investment_step()  # 25 units, 50 coins
    assert e._capital_orders[home] == {4: 50}
    e._fire(4, 5)
    e._end_firm(4, "voluntary")  # as a dormancy or Wright closure would
    _firm(e, 4, [6])  # founded again before clearing
    e._spent[home] += 1_950
    e._spent_from[home, home] += 1_950
    e._spenders[home][9] = 1_950
    e.goods = {8: 1_000}  # 1,000 x 50 / 2,000 = 25 units
    e._clear_markets()
    assert e._vintages[4] == [] and e._capital_pending[4] == 0
    assert e._used_lots == [[4, home, 25, 1, 0]]  # 0.5 x 50 / 25
    assert e._orphan_listed_month == 25 and e._listed_month == 25
    assert e._invested_units[4] == 0 and e._invested_coins[4] == 0  # listed, not invested
    assert e.capital_identity_gap() == 0


def test_closed_firm_capital_not_kept_by_refounded_firm():
    e = base_economy(1, **ON)
    _firm(e, 0, [1])
    e._endow_capital(0, 10, 100_000)
    e._close_firm(0, "dormant")
    _firm(e, 0, [2])
    assert e.capital_units(0) == 0 and e._used_lots[0][0] == 0


@pytest.mark.slow
def test_identities_with_investment():
    # ruling B1: capital, investment and the exit rule on for 60 months; the money, bank and
    # capital identities hold every month, and capital passes through the used market
    e = base_economy(3, **ON)
    listed = sold = scrapped = failed = orphaned = invested = 0
    for _ in range(60):
        r = e.step_month()
        c = r.capital
        assert e.capital_identity_gap() == 0
        assert e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert (e.money >= 0).all()
        assert all(lot[2] > 0 and lot[3] >= 1 for lot in e._used_lots)
        listed += c.used_listed
        sold += c.used_sold
        scrapped += c.scrapped
        failed += c.failed_units
        orphaned += c.used_orphaned
        invested += int(c.invested_units.sum())
    assert listed > 0 and sold > 0
    assert invested + orphaned == e._capital_bought + sold  # every unit bought is accounted
    on_lots = sum(lot[2] for lot in e._used_lots)
    assert listed == sold + scrapped + on_lots
    assert e._capital_scrapped == scrapped and e._capital_failed == failed


def test_capital_off_has_no_used_market():
    e = base_economy(2)
    run(e, 2)
    assert e._used_lots == [] and e._listed_month == 0 and e._used_sold_month == 0

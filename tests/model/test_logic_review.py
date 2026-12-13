"""Reproductions of the ten defects in section 3 of the outside review of `main` at 739c037
(`codebase_and_logic_review.md`, 2026-12-09, kept outside the repository), each on the real
code, with the review's own numbers where it gives them.

Each reproduction states what should hold, and failed on the code the review read (commit
3cc895d marks each an expected failure). The fixes followed, test first, with the cases each
fix needed beside its reproduction. Where a finding could be fixed in more than one way, the
reproduction asserts only what every fix shares. The price level of 3.2 is a recorded ruling
the owner kept: its test pins the ruling, and coins per unit is reported beside it. The design
is `docs/superpowers/specs/2026-12-09-logic-review-fixes-design.md`."""

import dataclasses
import math

import numpy as np
import pytest
from econostockes.banking_measures import switching_rate
from econostockes.economy import Economy, EconomyConfig
from econostockes.firms import firm_sizes, type_shares
from econostockes.graph import build_graph
from econostockes.inflation import _net_nominal
from econostockes.money import coins_per_unit, price_level
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.search import frontier
from econostockes.survival import SurvivalConfig, owner_draw, wanted_staff
from econostockes.survival_measures import public_shares
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, PUBLIC, STATE, SYSTEMS
from experiments.money.capital_a import arm_config
from experiments.money.money_smoke import DENSITY
from experiments.money.several_banks import arm_config as several_banks_arm
from fingerprint_util import BOOKS_ARM, BOOKS_SWITCHES
from test_capital_helpers import base_economy
from test_capital_investment import _staff_history
from test_public_finance_benefits import pf_economy
from test_public_finance_experiment import pub, with_public
from test_survival_books import BOOKS, _firm
from test_survival_checks import PLAN_B_ON
from test_survival_draws import _start_books
from test_survival_helpers import survival_economy
from test_survival_measures import record

HEAD, A, B = 0, 1, 2


def _books_economy(seed: int = 3, **switches):
    return survival_economy(seed, capital=BOOKS, firm_books=True, **switches)


# ----- 3.1 capital wear and the order that buys no unit ----------------------------------------


def test_wear_below_a_coin_a_month_adds_up_to_the_book():
    """Two units bought at 50 coins each lose 943 or 944 milli-coins of book a month over the
    106 months of `book_life`. The book goes from 100 coins to 0, so the wear recorded over
    those months is 100 coins. Today each month's wear is floored to 0 and the total is 0."""
    e = base_economy(1, capital_enabled=True, depreciation=0.0)
    e.firm_type[HEAD] = CAPITALIST
    e._hire(HEAD, A)
    e._endow_capital(HEAD, 2, 50_000, month_installed=0)
    assert e._book_coins(HEAD) == 100
    recorded = 0
    for month in range(1, 107):
        e.month = month
        e._wear_month[:] = 0  # as `step_month` does before step 1c
        e._wear_step()
        recorded += int(e._wear_month[HEAD])
    assert e._book_coins(HEAD) == 0 and e.capital_units(HEAD) == 2  # no unit failed
    assert recorded == 100


def test_order_that_buys_no_unit_is_a_cost_in_the_firm_books():
    """A books firm orders 50 coins of capital at last month's price of 1; the market clears
    at 1,005, so the order buys no unit and the coins are final (`test_capital_investment.
    test_zero_units_allocated_coins_are_final`). The firm paid 50 coins and holds nothing for
    them, so by the end of the next month its undrawn profit is 50 lower. Today it never
    moves: the owner may draw those 50 coins a second time, out of founding equity."""
    e = _books_economy()
    seller, worker = 4, 5
    _firm(e, HEAD, [A, B], cash=100_000)
    _firm(e, seller, [worker])
    home = int(e.home[HEAD])
    e.home[seller] = home
    _staff_history(e, HEAD, 2, 4)
    e.last_price[home] = 1.0
    e._undrawn[HEAD] = 500
    _start_books(e)
    e._investment_step()
    assert e._capital_orders[home] == {HEAD: 50} and e.firm_cash[HEAD] == 100_000 - 50
    e._spent[home] += 10_000
    e._spenders[home][9] = 10_000
    e.goods = {seller: 10}  # floor(10 x 50 / 10,050) = 0 units
    e._clear_markets()
    assert e._vintages[HEAD] == [] and e._capital_pending[HEAD] == 0
    assert e._invested_coins[HEAD] == 50 and e.firm_cash_gap() == 0
    for _ in range(2):  # 10b of this month, then step 1c and 10b of the next
        e._agent_wages_paid[:] = 0
        e._firm_interest_paid[:] = 0
        e._book_undrawn()
        e.month += 1
        e._wear_month[:] = 0
        e._wear_step()
    assert e._undrawn[HEAD] == 500 - 50


def test_wear_carry_is_booked_by_a_head_without_vintages():
    """A head whose only capital order bought nothing holds a carry and no vintage: step 1c
    books its whole coins all the same and keeps the rest."""
    e = base_economy(1, capital_enabled=True, depreciation=0.0)
    e.firm_type[HEAD] = CAPITALIST
    e._wear_milli[HEAD] = 2_500
    e._wear_month[:] = 0
    e._wear_step()
    assert (e._wear_month[HEAD], e._wear_milli[HEAD]) == (2, 500)


def test_wear_carry_is_cleared_when_the_firm_ends():
    """The carry is the firm's: when the firm ends, a firm its head founds again starts at 0."""
    e = base_economy(1, capital_enabled=True, depreciation=0.0)
    e.firm_type[HEAD] = CAPITALIST
    e._wear_milli[HEAD] = 700
    e._end_firm(HEAD, "last_worker")
    assert e._wear_milli[HEAD] == 0


@pytest.mark.parametrize("fate, carried", [("live", 50_000), ("closed", 0), ("founded_again", 0)])
def test_lost_order_of_an_ended_firm_is_not_carried(fate, carried):
    """A books firm orders capital at 7b and its order buys no unit at clearing. While the firm
    lives, the coins are its next month's wear. If it closes before clearing, the order is
    orphaned (`_orphaned`): its coins are final and a cost of no firm, so nothing is carried,
    also when the head has founded a new firm by clearing time."""
    e = _books_economy()
    seller, worker = 4, 5
    _firm(e, HEAD, [A, B], cash=100_000)
    _firm(e, seller, [worker])
    home = int(e.home[HEAD])
    e.home[seller] = home
    _staff_history(e, HEAD, 2, 4)
    e.last_price[home] = 1.0
    _start_books(e)
    e._investment_step()
    assert e._capital_orders[home] == {HEAD: 50}
    if fate != "live":
        e._close_firm(HEAD, "bankrupt")
        assert HEAD in e._orphaned and e.firm_type[HEAD] == NO_FIRM
    if fate == "founded_again":
        e.firm_type[HEAD] = CAPITALIST
        e._firm_founded(HEAD)
    e._spent[home] += 10_000
    e._spenders[home][9] = 10_000
    e.goods = {seller: 10}  # floor(10 x 50 / 10,050) = 0 units
    e._clear_markets()
    assert e._wear_milli[HEAD] == carried


# ----- 3.2 the price level ---------------------------------------------------------------------


# One market sells 100 units for 5,000 coins, a thin one sells 1 unit for 5,000 coins: 101 units
# for 10,000 coins, 99.01 coins a unit.
PRICES = np.array([50.0, 5_000.0])
SOLD = np.array([100, 1])


def test_price_level_is_the_spending_weighted_mean():
    """The review argued that the price level should be coins per unit sold. The money plan
    records the spending-weighted mean (ruling T4), and the owner kept it (decision 2a):
    2,525 here, which `coins_per_unit` reports beside it."""
    assert price_level(PRICES, SOLD) == 2_525.0


def test_coins_per_unit_sold():
    """Coins per unit sold is the unit-weighted mean price, and the price level is it times one
    plus the squared relative spread of prices weighted by units."""
    mean = coins_per_unit(PRICES, SOLD)
    assert mean == pytest.approx(10_000 / 101)
    spread = float((SOLD / SOLD.sum() * (PRICES - mean) ** 2).sum()) / mean ** 2
    assert price_level(PRICES, SOLD) == pytest.approx(mean * (1 + spread))
    assert math.isnan(coins_per_unit(np.array([np.nan]), np.array([0])))  # no priced node
    assert math.isnan(coins_per_unit(np.array([5.0, np.nan]), np.array([0, 3])))  # none sold


# ----- 3.3 the bail-in of firm cash -------------------------------------------------------------


def _books_firm_bailed_in(equity: int, undrawn: int):
    """A books firm holding 1,000 coins (`equity` + `undrawn`) at a bank whose equity is -100,
    through the real step 15. Every agent's money there is under the cover, so the bail-in
    cuts the firm's cash by 100 and gives it 100 shares."""
    e = _books_economy()
    _firm(e, HEAD, [A], cash=1_000)
    e._equity[HEAD] = equity
    e._undrawn[HEAD] = undrawn
    b = int(e.cash_bank[HEAD])
    bank = e.banks[b]
    assert e.money[e.deposit_bank == b].max() <= e._cover < 1_000
    debtor = int(np.flatnonzero((e.deposit_bank == b) & (np.arange(e.config.n_agents) > B))[0])
    bank.lend_firm(debtor, bank.equity + 100)
    bank.firm_write_off(debtor)
    assert bank.equity == -100
    _start_books(e)
    e._bank_month_end()
    assert e.firm_cash[HEAD] == 900 and bank.firm_shares[HEAD] == 100  # the cut, the shares
    assert e._cash_flows["bail_in"] == 100 and e.firm_cash_gap() == 0  # the cash identity
    return e


def test_bail_in_cut_of_firm_cash_is_a_loss_in_the_firm_books():
    """600 of founding equity and 400 of undrawn profit: after the cut the firm's own funds
    are 900. Before the fix equity and undrawn profit still summed to 1,000, so the owner could
    draw the whole 400 and leave 500 where 600 was put in. The loss comes out of undrawn
    profit; founding equity is not touched."""
    e = _books_firm_bailed_in(600, 400)
    assert (e._equity[HEAD], e._undrawn[HEAD]) == (600, 300)


def test_bail_in_cut_of_a_firm_already_in_loss_deepens_it():
    """Undrawn profit already at -50 goes to -150, and the owner draws nothing until the
    losses since founding are made good (`survival.owner_draw`)."""
    e = _books_firm_bailed_in(1_050, -50)
    assert e._undrawn[HEAD] == -150
    assert owner_draw(int(e.firm_cash[HEAD]), 0, 0, int(e._undrawn[HEAD])) == 0


# ----- 3.4 the staff a firm wants under increasing returns ---------------------------------------


def test_wanted_staff_looks_past_a_first_worker_that_does_not_pay():
    """With rho 1.3, price 50, 100 other units at the market and a wage of 55: the first
    worker adds 49.50 coins of revenue, the second to the fifth add 70.65, 80.05, 85.61 and
    88.98. Profit is -5.50 with one worker and 99.79 with five, the most the cash allows.
    `wanted_staff` stops at the first worker and returns 0. (`affordable_staff`, just below
    it, scans every size when rho > 1.)"""
    assert wanted_staff(50.0, 100, 0, 55, 5, 0, 25, 0.5, 1.3) == 5


def test_wanted_staff_for_rho_above_one_at_the_edges():
    """A node that has never cleared skips the test, and no cash allows no hire, as before.
    At a node that sold nothing a unit earns the price, so with rho 1.3 five workers pay
    (profit 130.15) though the first alone does not (-5)."""
    assert wanted_staff(None, 100, 0, 55, 5, 0, 25, 0.5, 1.3) == 5
    assert wanted_staff(50.0, 100, 0, 55, 0, 0, 25, 0.5, 1.3) == 0
    assert wanted_staff(50.0, 0, 0, 55, 5, 0, 25, 0.5, 1.3) == 5


def test_wanted_staff_ties_go_to_the_larger_size():
    """rho 2 at price 1 where nothing sold: m workers earn m^2 exactly. At a wage of 3 the
    profits of 0 to 3 hires are 0, -2, -2 and 0: the tie goes to 3."""
    assert wanted_staff(1.0, 0, 0, 3, 3, 0, 25, 0.5, 2.0) == 3


# ----- 3.5 occupational founding in a system that is not capitalist ------------------------------


def _system_economy(system: str, seed: int = 0, **survival) -> Economy:
    """`survival_economy`'s books arm under `SYSTEMS[system]`."""
    econ, money, banking, _ = arm_config("capital")
    graph = build_graph(4, "random", np.random.default_rng([seed, 0]), density=DENSITY)
    return Economy(EconomyConfig(n_agents=300, **econ), graph,
                   np.random.default_rng([seed, 1]), MIXED_ECONOMY_POLICY,
                   system=SYSTEMS[system], money_config=money, banking=banking,
                   capital=BOOKS_ARM, survival=SurvivalConfig(**{**BOOKS_SWITCHES, **survival}))


@pytest.mark.parametrize("system", ["cooperative", "state", "mixed"])
def test_occupational_founding_needs_an_all_capitalist_system(system):
    """With plan B's switches on, `occupational_founding` retires H1's founding draw and founds
    every firm capitalist (ruling N17: "the switch requires" an all-capitalist economy). Before
    the fix nothing refused the combination: a co-operative system ran 24 months with no co-op
    or state firm and about 2,100 capitalist firm-months. The economy now refuses it."""
    with pytest.raises(ValueError, match="occupational_founding"):
        _system_economy(system, **PLAN_B_ON)


def test_occupational_founding_builds_under_capitalism():
    """The refusal leaves the one system the switch is meant for: it builds and steps."""
    e = _system_economy("capitalism", **PLAN_B_ON)
    assert np.count_nonzero(e.step_month().firm_type == CAPITALIST) > 0


# ----- 3.6 firm sizes under a working owner and under public employment --------------------------


def test_firm_sizes_count_the_working_owner():
    """Under `working_owner` a capitalist head produces, and a firm without staff is a solo
    firm of one producer (`Economy._producers`, recorded as `SurvivalRecord.producers`).
    Before the fix `firm_sizes` still subtracted the head: every capitalist firm was one short
    and every solo firm had size 0, which `size_tail_exponent` refuses. The sizes are the
    producers of the firms that have any."""
    e = survival_economy(0, capital=BOOKS_ARM, **BOOKS_SWITCHES, **PLAN_B_ON)
    for _ in range(12):
        rec = e.step_month()
    heads = np.flatnonzero(rec.firm_type != NO_FIRM)
    assert (rec.firm_type[heads] == CAPITALIST).all() and rec.survival.solo_firms > 0
    producers = rec.survival.producers[heads]
    assert np.array_equal(firm_sizes(rec), producers[producers > 0])


def test_firm_measures_agree_on_which_heads_are_firms():
    """Under `public_finance` a public employer is typed `PUBLIC`; it makes no goods
    (`Economy._producers` is 0). Before the fix `firm_sizes` gave it a size (itself and its
    staff) while `type_shares` knows only capitalist, co-operative and state firms. `firm_sizes`
    has no size for a head whose type `type_shares` does not count."""
    e = pf_economy(0, n_agents=200, n_nodes=3)
    for _ in range(12):
        rec = e.step_month()
    assert np.count_nonzero(rec.firm_type == PUBLIC) > 0
    code = {"capitalist": CAPITALIST, "cooperative": COOPERATIVE, "state": STATE,
            "public": PUBLIC}
    named = [code[name] for name in type_shares(rec)]
    # `<=`: a fix may also leave a firm without a producer (a dormant one) without a size
    assert len(firm_sizes(rec)) <= np.count_nonzero(np.isin(rec.firm_type, named))


def test_a_firm_with_no_producer_has_no_size():
    """In the same run some capitalist heads work for the public employer while their own firm
    has no staff (dormant): before the fix such a firm had size -1. No size is below 1."""
    e = pf_economy(0, n_agents=200, n_nodes=3)
    smallest = []
    for _ in range(12):
        sizes = firm_sizes(e.step_month())
        smallest.append(int(sizes.min()) if len(sizes) else 1)
    assert min(smallest) >= 1


@pytest.mark.parametrize("system", ["capitalism", "cooperative"])
def test_firm_sizes_of_a_base_model_record_are_today(system):
    """A base-model record has no survival part: a size is still the present count, staff
    plus the head unless the firm is capitalist, and no firm there lacks a producer, so every
    base-model measure of documents 05 to 07 is unchanged."""
    graph = build_graph(4, "random", np.random.default_rng([0, 0]))
    e = Economy(EconomyConfig(n_agents=300), graph, np.random.default_rng([0, 1]),
                system=SYSTEMS[system])
    for _ in range(24):
        rec = e.step_month()
        assert rec.survival is None
        heads = np.flatnonzero(rec.firm_type != NO_FIRM)
        members = np.bincount(rec.agent_firm[rec.agent_firm >= 0], minlength=len(rec.agent_firm))
        today = members[heads] - (rec.firm_type[heads] == CAPITALIST)
        assert np.array_equal(firm_sizes(rec), today)


# ----- 3.7 the switching rate under firm books ---------------------------------------------------


def test_firm_switching_rate_follows_the_firm_cash_account():
    """Under `firm_books` a capitalist firm's main bank is its `cash_bank`
    (`Economy._firm_account`, `_lender_totals`) and the owner's `deposit_bank` reviews as a
    household's. Before the fix `_firm_accounts` still labelled the firm by `deposit_bank`: a
    firm that moved its cash account did not switch, and an owner who moved their own account
    did."""
    e = _books_economy()
    e.step_month()  # a first month, so that a record can be made
    _firm(e, HEAD, [A], cash=100)
    before = e._record()
    e.cash_bank[HEAD] = (int(e.cash_bank[HEAD]) + 1) % len(e.banks)
    moved_firm = e._record()
    e.deposit_bank[HEAD] = (int(e.deposit_bank[HEAD]) + 2) % len(e.banks)
    moved_owner = e._record()
    assert switching_rate([before, moved_firm], "firms", start=0) > 0
    assert switching_rate([before, moved_firm], "households", start=0) == 0
    assert switching_rate([moved_firm, moved_owner], "firms", start=0) == 0
    assert switching_rate([moved_firm, moved_owner], "households", start=0) > 0


def _without_cash_accounts(rec):
    """`rec` as a record made before `BanksRecord.cash_accounts` existed."""
    banks = dataclasses.replace(rec.monetary.banks, cash_accounts=None)
    return dataclasses.replace(rec, monetary=dataclasses.replace(rec.monetary, banks=banks))


@pytest.mark.parametrize("system", ["capitalism", "cooperative"])
def test_switching_rate_without_firm_books_is_today(system):
    """The `layer2_banks5` arm (300 agents, 36 months), without firm books: both rates equal
    those of the same records read without `cash_accounts`, as a record made before the field
    is read (the co-ops alone on their cash account)."""
    econ, money, banking = several_banks_arm("layer2_banks5")
    graph = build_graph(4, "random", np.random.default_rng([0, 0]), density=DENSITY)
    e = Economy(EconomyConfig(n_agents=300, **econ), graph, np.random.default_rng([0, 1]),
                MIXED_ECONOMY_POLICY, system=SYSTEMS[system], money_config=money,
                banking=banking)
    records = [e.step_month() for _ in range(36)]
    old = [_without_cash_accounts(r) for r in records]
    for kind in ("households", "firms"):
        assert switching_rate(records, kind) == switching_rate(old, kind)
    assert switching_rate(records, "households") > 0


# ----- 3.8 the frontier ------------------------------------------------------------------------


# Three candidates, each noisy on the one objective where it is worst: A dominates B, B
# dominates C and C dominates A, a ring of dominance within noise.
RING_MEANS = np.array([[10.0, 0.0, 5.0], [5.0, 10.0, 0.0], [0.0, 5.0, 10.0]])
RING_SDS = np.array([[0.1, 11.0, 0.1], [0.1, 0.1, 11.0], [11.0, 0.1, 0.1]])


def test_frontier_is_never_empty():
    """Document 07 says the relation is not transitive; it does not say it can close into a
    ring. In the ring each candidate is dominated, and before the fix `frontier` returned no
    candidate, which the policy search divides by. The ring is now the frontier."""
    assert frontier(RING_MEANS, RING_SDS).tolist() == [0, 1, 2]


def test_frontier_keeps_only_the_top_ring():
    """Two rings of three, every member of the first dominating every member of the second
    (the same ring 100 lower on every objective): only the first is the frontier."""
    means = np.vstack([RING_MEANS, RING_MEANS - 100.0])
    sds = np.vstack([RING_SDS, RING_SDS])
    assert frontier(means, sds).tolist() == [0, 1, 2]


def test_frontier_leaves_a_ring_below_an_undominated_point_off():
    """A fourth candidate dominates all three of the ring and nothing dominates it: the rule
    leaves a point, so the frontier is that point alone, as before the fix."""
    means = np.vstack([RING_MEANS, [20.0, 20.0, 20.0]])
    sds = np.vstack([RING_SDS, [0.1, 0.1, 0.1]])
    assert frontier(means, sds).tolist() == [3]


def test_frontier_of_nan_rows_is_empty():
    """No valid row, no frontier: the guard needs a valid row."""
    assert frontier(np.full((2, 3), np.nan), np.ones((2, 3))).size == 0


# ----- 3.9 net wealth and net worth --------------------------------------------------------------


def test_founding_a_books_firm_costs_its_owner_no_net_wealth():
    """An agent with 1,000 coins founds a books firm: 300 coins move into firm cash as
    equity, and the firm borrows 100 into firm cash. Nothing was lost: the owner holds 700
    and a firm with 400 of cash and 100 of debt. Before the fix `_net_nominal` (behind
    `real_net_wealth`, `net_mobility` and `paired_gains`) fell by 400: it subtracted the firm's
    debt and counted none of its cash. It now reads `CapitalRecord.net_worth`."""
    e = _books_economy()
    e.step_month()  # a first month, so that a record can be made
    founder = int(np.flatnonzero((e.firm_type == NO_FIRM) & (e.employer < 0))[0])
    assert e._household_debt(founder) == 0
    e.money[founder] = 1_000
    before = _net_nominal(e._record())[founder]
    e.firm_type[founder] = CAPITALIST
    e._firm_founded(founder)
    e._found_equity(founder, 50)
    assert (e.money[founder], e.firm_cash[founder]) == (700, 300)
    e.banks[int(e.cash_bank[founder])].lend_firm(founder, 100)
    e.firm_cash[founder] += 100
    assert _net_nominal(e._record())[founder] == before


def test_net_worth_stops_at_the_company_under_limited_liability():
    """Under `firm_books` without `guarantee` the owner is not liable for the company
    (`_close_firm`: its creditors are paid from the firm, the rest is written off). An owner
    with 500 coins whose firm holds 50 and owes 200 is worth 500, not 350."""
    e = _books_economy()
    assert not e.survival.guarantee
    _firm(e, HEAD, [A], cash=50, money=500)
    assert e._household_debt(HEAD) == 0
    e.banks[int(e.cash_bank[HEAD])].lend_firm(HEAD, 200)
    assert e._capital_record().net_worth[HEAD] == 500


def test_net_worth_under_a_guarantee_keeps_the_company_loss():
    """With `guarantee` the owner pays what the firm's cash does not (`_end_books_firm`), so
    the company's negative equity is the owner's: 500 + 50 - 200 = 350."""
    e = _books_economy(guarantee=True)
    _firm(e, HEAD, [A], cash=50, money=500)
    assert e._household_debt(HEAD) == 0
    e.banks[int(e.cash_bank[HEAD])].lend_firm(HEAD, 200)
    assert e._capital_record().net_worth[HEAD] == 350


def test_net_worth_keeps_the_debt_of_a_closed_firm():
    """Without firm books the owner stays liable for what the firm owes after it closes
    (`_close_firm`: "step 10 collects from the owner"). A former owner with 500 coins who
    still owes 200 on the firm's line is worth 300. Before the fix the record counted firm debt
    only while the head was typed capitalist, so the debt vanished at closure and came back as
    repayments. (`inflation._net_nominal` kept it.)"""
    e = base_economy(3, record_firms=True)
    if e.employer[HEAD] >= 0:
        e._fire(int(e.employer[HEAD]), HEAD)
    assert e.firm_type[HEAD] == NO_FIRM and e._household_debt(HEAD) == 0
    e.money[HEAD] = 500
    e.banks[int(e.deposit_bank[HEAD])].lend_firm(HEAD, 200)
    assert e._capital_record().net_worth[HEAD] == 300


def test_net_nominal_without_a_capital_part_is_today():
    """A run whose records have no capital part (the `layer2_banks5` arm, capital off): money
    less welfare and bank payout received, household debt, and the firm debt of every head
    that is not a co-op, as before the fix."""
    e = base_economy(0)
    for _ in range(24):
        rec = e.step_month()
        assert rec.capital is None
        m = rec.monetary
        today = (rec.agent_money.astype(float) - rec.agent_welfare - m.agent_bank_payout
                 - m.agent_debt - np.where(rec.firm_type == COOPERATIVE, 0, m.firm_debt))
        assert np.array_equal(_net_nominal(rec), today)


# ----- 3.10 the narrative form of the pool -------------------------------------------------------


def test_narrative_gap_is_not_reported_as_a_check():
    """`public_shares` reported `narrative_gap` as the check that the pool closes with public
    wages and transfers in non-owners' income and their taxes out of it. It added the public
    net to both sides, so the terms cancelled: a record with a thousand coins of transfers that
    nobody received still showed a gap of 0. A check that cannot fail is not reported; the
    narrative lines stay."""
    rec = with_public(record(0, profit=70, noncap=5),
                      pub(public_wages=100, transfers=30, nonowner_taxes=40,
                          purchases_by_node=[10, 0]),
                      owner_spending=50, investment=5, government_spending=10,
                      nonowner_net_saving=-10)
    rec.public.transfers += 1_000
    shares = public_shares([rec], 0)
    assert "narrative_gap" not in shares
    assert shares["narrative_public_net"] == 100 + 1_030 - 40

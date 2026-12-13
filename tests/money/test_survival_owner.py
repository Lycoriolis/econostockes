"""The working owner (survival plan B, task 2; spec "Working owner", preflight B1, S9, N12).

Under `working_owner` the head of a capitalist firm produces like a worker; a firm without
staff is solo, not dormant: it keeps producing, selling, borrowing and investing, its owner is
a capitalist (employed, never a seeker, never on welfare). n_MR and affordability count hires
only, the owner's unit inframarginal; K* counts the owner. Off, every rule is plan A's."""

import copy
import math
from dataclasses import replace

import numpy as np
import pytest
from econostockes.economy import run
from econostockes.record import CAPITALISTS, UNEMPLOYED
from econostockes.survival import affordable_staff, wanted_staff
from econostockes.system import CAPITALIST, output_units
from fingerprint_util import BOOKS_ARM, BOOKS_SWITCHES, books_fingerprints
from test_survival_b_pins import BOOKS_FINGERPRINT_09ca88c
from test_survival_helpers import set_node_price as _set_prices
from test_survival_helpers import survival_economy

HEAD, A, B = 0, 1, 2
OWNER = {**BOOKS_SWITCHES, "working_owner": True}


def set_node_price(e, node, prices, units=0):
    """`test_survival_helpers.set_node_price` with the last price over the whole window, so
    p_hat is that price."""
    _set_prices(e, node, prices[-1:] * len(e._node_prices), units)


def _economy(seed=3, **kw):
    """The `books_owner` arm: plan A's `books` switches with `working_owner`."""
    return survival_economy(seed, capital=BOOKS_ARM, **{**OWNER, **kw})


def _firm(e, head, staff, cash=0, money=0, index=1.0):
    """`head`'s capitalist books firm at `index` with `staff`, founded three months ago."""
    for w in (head, *staff):
        if e.employer[w] >= 0:
            e._fire(int(e.employer[w]), w)
        for x in list(e._staff[w]):
            e._fire(w, x)
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = e.month - 3
    e.cash_bank[head] = e.deposit_bank[head]
    e.wage_index[head] = index
    for w in staff:
        e._hire(head, w)
    e.firm_cash[head] = cash
    e.money[head] = money


def test_producers_and_solo():
    e = _economy()
    _firm(e, HEAD, [], cash=500)
    assert e._solo(HEAD) and e._producers(HEAD) == 1
    assert not e._firm_owner[HEAD] and e._runs_firm[HEAD]  # "has staff" stays plan A's
    _firm(e, B, [A], cash=500)
    assert not e._solo(B) and e._producers(B) == 2
    assert e._producers(A) == 0 and not e._solo(A)  # a worker runs no firm
    e._owner_on = False  # off: plan A's counts
    assert e._producers(B) == 1 and not e._solo(HEAD) and not e._runs_firm[HEAD]


def test_owner_produces():
    # ruling N12: one unit an activation (rho 1), so a solo firm activated once makes one
    e = _economy()
    _firm(e, HEAD, [], cash=500)
    e.goods = {}
    e._production_rule(HEAD)
    assert e.goods == {HEAD: 1}
    # ... and sells it at its node
    node = int(e.home[HEAD])
    e._spent[:] = 0
    e._spent[node] = 60
    e._clear_markets()
    assert e._firm_sold[HEAD] == 1 and e._agent_revenue[HEAD] == 60
    # monthly production: one unit a month
    e.goods = {}
    e._monthly_production()
    assert e.goods == {HEAD: 1}
    # off, the head of a firm without staff makes nothing
    e._owner_on = False
    e.goods = {}
    e._production_rule(HEAD)
    e._monthly_production()
    assert e.goods == {}


def test_owner_unit_in_output():
    e = _economy()
    e.system = replace(e.system, scale_exponent=0.8)
    _firm(e, HEAD, [A, B], cash=500)
    e.goods = {}
    e.firm_carry[HEAD] = 0.0
    e._monthly_production()
    q3 = output_units(3, 0.8, 1)
    assert e.goods[HEAD] == int(q3)
    assert e.firm_carry[HEAD] == pytest.approx(q3 - int(q3))
    # by activation: each of the three producers adds q(3) / 3
    e.goods = {}
    e.firm_carry[HEAD] = 0.0
    for a in (HEAD, A, B):
        e._production_rule(a)
    assert e.goods.get(HEAD, 0) + e.firm_carry[HEAD] == pytest.approx(q3)


def test_capital_bonus_counts_producers():
    # B1: a solo firm with capital (coverage by producers, no ZeroDivisionError)
    e = _economy()
    _firm(e, HEAD, [], cash=500)
    e._vintages[HEAD] = [[10, 1000, e.month - 1]]
    assert e._capital_bonus(HEAD, e._producers(HEAD)) == pytest.approx(0.5 * 10 / 25)
    e.goods = {}
    e._production_rule(HEAD)  # no error
    e._monthly_production()  # 1 + 0.5 x 0.4 x 1 units
    assert HEAD in e.goods


def test_nmr_counts_hires_only():
    # the pure rule: owner=1 puts the owner's unit inframarginal, q(m) = q_firm(m + 1)
    # Q_o = 0: the first hire's gain S [q(1)/q(1) - q(0)/q(0)] is 0
    assert wanted_staff(60.0, 1, 1, 50, 5, 0, 25, 0.5, 1.0, owner=1) == 0
    assert wanted_staff(60.0, 1, 1, 50, 5, 0, 25, 0.5, 1.0) == 1  # plan A: 60 x 1/1 >= 50
    # Q_o = 10, S = 600: 600 (2/12 - 1/11) = 45.45 < 50
    assert wanted_staff(600 / 11, 11, 1, 50, 5, 0, 25, 0.5, 1.0, owner=1) == 0
    # S = 1000: 1000 (2/12 - 1/11) = 75.8 >= 50; the second hire 1000 (3/13 - 2/12) = 64.1,
    # the third 1000 (4/14 - 3/13) = 54.9, the fourth 1000 (5/15 - 4/14) = 47.6 < 50
    assert wanted_staff(1000 / 11, 11, 1, 50, 5, 0, 25, 0.5, 1.0, owner=1) == 3
    assert wanted_staff(1000 / 11, 11, 1, 50, 1, 0, 25, 0.5, 1.0, owner=1) == 1
    # the economy's scan, for a solo firm that sold its one unit last month
    e = _economy()
    _firm(e, HEAD, [], cash=10_000)
    node = int(e.home[HEAD])
    assert e._posted(HEAD) == 50
    e._sold_last[HEAD] = 1
    set_node_price(e, node, [60.0], units=1)
    assert e._staff_wanted_at(HEAD, 1) == 0
    set_node_price(e, node, [600 / 11], units=11)
    assert e._staff_wanted_at(HEAD, 1) == 0
    set_node_price(e, node, [1000 / 11], units=11)
    assert e._staff_wanted_at(HEAD, 1) == 1
    e._owner_on = False  # plan A: q(1) = 1 against q(0) = 0
    assert e._staff_wanted_at(HEAD, 5) == wanted_staff(1000 / 11, 11, 1, 50, 5, 0, 25, 0.5,
                                                       1.0)


def test_may_found_tests_first_hire_with_owner_unit():
    # ruling S9: q(2) against q(1); at Q_o = 10, S = 600 the first hire's gain 45.45 < 50
    e = _economy()
    c = A + e.graph.n_nodes
    node = int(e.home[c])
    e.money[c] = 10_000
    set_node_price(e, node, [60.0], units=10)  # S = 600, Q_o = 10 (no units of its own)
    assert not e._may_found(c, 50, 40.0)
    e._owner_on = False  # plan A: 600 x 1/11 = 54.5 >= 50
    assert e._may_found(c, 50, 40.0)
    e._owner_on = True
    set_node_price(e, node, [100.0], units=10)  # S = 1000: 75.8 >= 50
    assert e._may_found(c, 50, 40.0)


def test_affordability_counts_owner_unit():
    # one hire already paid (D = 0), price 30, wage 50, credit money 10: without the owner's
    # unit 10 + 30 < 50; with it 10 + 60 >= 50
    assert affordable_staff(10, 1, 50, 30.0, 0, 25, 0.5, 1.0) == 0
    assert affordable_staff(10, 1, 50, 30.0, 0, 25, 0.5, 1.0, owner=1) == 1
    # R(n) = p q(n + 1): at 200 coins, price 30, wage 50, none paid: n = 2 needs
    # 200 - 100 + 30 x 3 = 190 >= 100, n = 3 needs 200 - 150 + 120 = 170 >= 150, n = 4 fails D
    assert affordable_staff(200, 0, 50, 30.0, 0, 25, 0.5, 1.0, owner=1) == 4 - 1
    e = _economy()
    _firm(e, HEAD, [A], cash=10)
    set_node_price(e, int(e.home[HEAD]), [30.0])
    assert e._affordable_staff(HEAD, 10, 1) == 1
    e._owner_on = False
    assert e._affordable_staff(HEAD, 10, 1) == 0


def test_hire_pays_at_uses_hires_only_scan():
    e = _economy()
    _firm(e, HEAD, [], cash=10_000)
    node = int(e.home[HEAD])
    e._sold_last[HEAD] = 1
    set_node_price(e, node, [600 / 11], units=11)
    assert not e._hire_pays_at(HEAD, 50)  # 45.45 < 50
    set_node_price(e, node, [1000 / 11], units=11)
    assert e._hire_pays_at(HEAD, 50)


def test_k_star_counts_owner():
    e = _economy()
    _firm(e, HEAD, [], cash=10_000)
    e.firm_share_last[HEAD] = 0.0
    e.policy_rate = 0.0
    # K* = ceil(25 x (mean staff 0 + 1)) = 25 over three months of window
    assert e._wanted_units(HEAD, 0, 3) == 25
    assert e._wanted_units(HEAD, 3, 3) == 50  # mean staff 1: ceil(25 x 2)
    assert e._wanted_units(HEAD, 1, 3) == math.ceil(25 * (1 / 3 + 1))
    assert e._wanted_units(HEAD, 0, 0) == 0  # the founding month: K* = 0
    e._owner_on = False
    assert e._wanted_units(HEAD, 0, 3) == 0 and e._wanted_units(HEAD, 3, 3) == 25


def test_solo_not_dormant():
    e = _economy()
    _firm(e, HEAD, [A], cash=5_000)
    e._fire(HEAD, A)  # the staff leave
    assert e.firm_type[HEAD] == CAPITALIST and e._solo(HEAD)
    for _ in range(13):  # positive (here zero) profit: no loss month
        e._exit_step()
        assert e._dormant_months[HEAD] == 0
        assert e.firm_type[HEAD] == CAPITALIST
    # off: the same firm is dormant and closes as "solvent_dormant"
    e._owner_on = False
    for _ in range(e.capital.dormancy_max + 1):
        e._exit_step()
    assert e.firm_type[HEAD] != CAPITALIST


def test_owner_not_searching():
    e = _economy()
    _firm(e, HEAD, [], cash=500)
    e._reservation[HEAD] = 1.0
    seekers = e._seekers()
    e._search_rule(HEAD)
    assert e.employer[HEAD] == -1 and e._reservation[HEAD] == 1.0
    assert e._seekers() == seekers
    e._hiring_rule(HEAD)  # H1 as an actor: a solo owner is not hired
    assert e.employer[HEAD] == -1
    assert e.class_of()[HEAD] == CAPITALISTS
    unemployed = np.count_nonzero(e.class_of() == UNEMPLOYED)
    assert e._unemployed_share() == unemployed / e.config.n_agents
    e._owner_on = False
    assert e.class_of()[HEAD] == UNEMPLOYED


def _staffed_firm_with(e, test):
    """A staffed capitalist head of a running economy for which `test(head)` holds; its staff
    leave, so it is solo."""
    heads = [h for h in range(e.config.n_agents)
             if e.firm_type[h] == CAPITALIST and e._staff[h] and test(h)]
    assert heads, "no such firm in this run"
    head = heads[0]
    for w in list(e._staff[head]):
        e._fire(head, w)
    assert e._solo(head)
    return head


def test_solo_firm_welfare_and_attractiveness():
    """B1: a solo owner is not paid welfare as unemployed and counts employed at its node."""
    e = _economy()
    _firm(e, HEAD, [], cash=5_000)
    node = int(e.home[HEAD])
    seen = []
    e._pay_welfare = lambda eligible: seen.append(eligible.copy())
    e._welfare_step()
    e._owner_on = False
    e._welfare_step()
    assert not seen[0][HEAD] and seen[1][HEAD]
    off = e.attractiveness()[node]
    e._owner_on = True
    assert e.attractiveness()[node] > off


def test_solo_firm_keeps_its_line():
    """B1: step 5 sets a solo firm's line (plan A sets a dormant firm's to 0)."""
    e = _economy()
    run(e, 8)
    head = _staffed_firm_with(e, lambda h: e.firm_line[h] > 0)
    e._set_firm_lines()
    line = int(e.firm_line[head])
    assert line > 0
    e._owner_on = False
    e._set_firm_lines()
    assert e.firm_line[head] == 0


def test_solo_line_not_called():
    """B1: a solo firm with debt is alive at step 10, so a due it cannot pay rolls into
    suspense; plan A's dormant firm has its line called and defaults."""
    e = _economy()
    run(e, 8)
    head = _staffed_firm_with(e, lambda h: e.firm_line[h] > 0)
    b = int(e._main_bank(head))
    e._lend_firm(head, b, 100)
    e.firm_cash[head] = 0  # nothing to repay with
    e.money[head] = 0  # nor to inject
    e._agent_revenue[head] = 10 ** 6  # sales pass the rollover test
    off = copy.deepcopy(e)
    off._owner_on = False

    def repay(econ):
        tests = econ._trailing_firm_tests() if econ._smooth_on else None
        if tests is not None:
            tests["capitalist_sales"][head] = 10 ** 6
            tests["capitalist_wages"][head] = 0
        econ._repay_head(head, tests)

    repay(e)
    assert not e._defaulted[head] and e.banks[b].firm_debt[head] == 100
    repay(off)
    assert off._defaulted[head]


def test_solo_firm_invests():
    """B1: a solo firm (producers 1 > 0) orders capital at step 7b; plan A's dormant firm
    does not."""
    e = _economy()
    run(e, 8)
    head = _staffed_firm_with(e, lambda h: e._founded_month[h] < e.month - 2)
    e.firm_cash[head] = 10 ** 6
    e.firm_share_last[head] = 0.0
    e.policy_rate = 0.0
    e._vintages[head] = []
    e._capital_pending[head] = 0
    e._used_lots = []
    assert e._investment_units(head) > 0
    off = copy.deepcopy(e)
    off._owner_on = False
    e._investment_step()
    assert any(head in orders for orders in e._capital_orders)
    off._investment_step()
    assert not any(head in orders for orders in off._capital_orders)


@pytest.mark.slow
def test_solo_firm_survives_every_rule():
    """Review Focus 1: the books_owner arm for 24 months. Identities exact every month; every
    solo firm (owner only) at the record is a capitalist, employed, off welfare, its own firm,
    one producer and not dormant; solo firms produce and sell, hold lines, invest, and live on;
    no firm closes for dormancy or a last worker."""
    e = _economy(0)
    from econostockes.capital import BOOK_EXIT_CAUSES
    solo_seen = sold = lines = invested = lived_on = 0
    prev_solo: set[int] = set()
    for _ in range(24):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        assert (e.money >= 0).all() and (e.firm_cash >= 0).all()
        s, c = r.survival, r.capital
        assert s.profit == (s.owner_spending + s.investment - s.nonowner_net_saving
                            - s.noncapitalist_revenue)
        assert c.dormant == 0
        for x in c.exits:
            assert x[3] in BOOK_EXIT_CAUSES and x[3] != "solvent_dormant"
        solo = np.flatnonzero((r.firm_type == CAPITALIST) & (c.staff == 0))
        assert s.solo_firms == len(solo)
        staffed = np.flatnonzero((r.firm_type == CAPITALIST) & (c.staff > 0))
        assert (s.producers[staffed] == c.staff[staffed] + 1).all()
        for h in solo.tolist():
            assert r.agent_class[h] == CAPITALISTS
            assert r.agent_firm[h] == h
            assert r.agent_welfare[h] == 0
            assert s.producers[h] == 1
            solo_seen += 1
            sold += int(r.firm_sold[h] > 0)
            lines += int(e.firm_line[h] > 0)
            invested += int(c.invested_units[h] > 0 or c.capital[h] > 0)
        lived_on += len(prev_solo & set(np.flatnonzero(r.firm_type == CAPITALIST).tolist()))
        prev_solo = set(solo.tolist())
    assert solo_seen > 0 and sold > 0 and lines > 0 and invested > 0 and lived_on > 0


@pytest.mark.slow
def test_books_owner_off_matches_books():
    """Pre-flight S6: with `working_owner` off the plan A `books` arm is unchanged."""
    assert books_fingerprints(working_owner=False)[-1] == BOOKS_FINGERPRINT_09ca88c


def test_f1_may_take_staff_to_zero():
    """F1 fires down to 0 when the firm can afford no one; the firm stays, solo, and
    produces."""
    e = _economy()
    _firm(e, HEAD, [A], cash=0)
    e.firm_line[HEAD] = 0
    e._firing_rule(HEAD)
    assert e.employer[A] == -1 and e.firm_type[HEAD] == CAPITALIST and e._solo(HEAD)
    e.goods = {}
    e._production_rule(HEAD)
    assert e.goods == {HEAD: 1}


def test_solo_buffer_floor_is_zero():
    """The buffer floor is the posted wage x staff, 0 for a solo firm; the outlay-window term
    remains."""
    e = _economy()
    _firm(e, HEAD, [], cash=500)
    e._set_buffers()
    assert e._buffer[HEAD] == 0
    _firm(e, HEAD, [A], cash=500)
    e._set_buffers()
    assert e._buffer[HEAD] == e._posted(HEAD)


# ----- fix round 1 (review I1): a solo firm has no wage contract ----------------------------


def test_solo_wage_not_indexed_at_reset():
    """The wage reset skips a solo firm (no one is paid the wage it would index); a staffed
    firm at the same reset is indexed."""
    e = _economy()
    run(e, 13)  # founding months >= 0 for a reset now
    _firm(e, HEAD, [], cash=5_000)
    _firm(e, B, [A], cash=5_000)
    reset = e.money_config.wage_reset_months
    for h in (HEAD, B):
        e._founded_month[h] = e.month - reset
        e._price_at_reset[h] = e.price_index / 1.1  # 10% inflation since the last reset
        e.wage_index[h] = 1.0
    e._wage_resets()
    assert e.wage_index[HEAD] == 1.0
    assert e.wage_index[B] > 1.0
    e._owner_on = False  # plan A: a firm without staff is indexed like any
    e._price_at_reset[HEAD] = e.price_index / 1.1
    e._wage_resets()
    assert e.wage_index[HEAD] > 1.0


def test_solo_hire_decision_at_local_mean():
    """Step 6c prices a solo firm's first hire at the founder's cap, the local mean posted
    wage (R3): a stale high index does not block the hire."""
    e = _economy()
    _firm(e, HEAD, [], cash=10_000, index=2.0)  # posted 100
    _firm(e, B, [A], cash=10_000)  # the local mean posted wage: 50
    node = int(e.home[HEAD])
    e.home[B] = node
    e._sold_last[HEAD] = 1
    set_node_price(e, node, [1000 / 11], units=11)  # first hire gains 75.8: >= 50, < 100
    cap_index, cap = e._founding_wage(HEAD, math.nan)
    assert cap == 50
    e._vacancy_step()
    assert e._posted(HEAD) == cap and e._vacancy_target[HEAD] >= 1
    # (`_hire_pays_at` prices raises only; `_wage_changes` skips solo firms: final-review
    # minor 1 removed its dead solo branch)
    e._owner_on = False
    e.wage_index[HEAD] = 2.0
    e._vacancy_step()
    assert e._vacancy_target[HEAD] == 0


def test_solo_rehire_posts_founder_wage():
    """A solo firm's hire sets its posted wage by R3: the seeker's reservation wage rounded up,
    capped at the local mean; indexation resumes from the price index then."""
    e = _economy()
    run(e, 3)
    _firm(e, HEAD, [], cash=10_000, index=2.0)
    e._reservation[A] = 40.3
    e._vacancy_hire(HEAD, A)
    assert e._posted(HEAD) == 41 and e._staff[HEAD] == [A]
    assert e._price_at_reset[HEAD] == e.price_index
    # a seeker asking more than the local mean gets the cap
    _firm(e, HEAD, [], cash=10_000, index=2.0)
    e._reservation[A] = 10_000.0
    e._vacancy_hire(HEAD, A)
    assert e._posted(HEAD) == e._founding_wage(HEAD, math.nan)[1]
    # a staffed firm's hire keeps its posted wage
    e._reservation[B] = 40.3
    before = e._posted(HEAD)
    e._vacancy_hire(HEAD, B)
    assert e._posted(HEAD) == before

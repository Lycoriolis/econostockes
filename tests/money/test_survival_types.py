"""Hidden firm types that sell through appeal (survival plan B, task 3; spec layer 3 "Type",
preflight B3, S6, S8, N8, N10, N13, N15).

Under `firm_types` each capitalist firm has a log productivity drawn at founding from its
stationary law N(0, type_sd^2) on `_firm_rng` and drifting monthly at 10b (AR(1), rho). The
type acts on demand: the capitalist share of a node's spending is split by units x appeal
(largest remainder); co-op and state goods keep their unit share. The owner does not see the
type: its hiring rules use its own price relative to the node's (a_hat). Off, nothing changes."""

import copy
import math

import numpy as np
import pytest
from econostockes.economy import POOL_TERMS
from econostockes.firm_learning import type_step
from econostockes.market import clear_market
from econostockes.survival import affordable_staff, wanted_staff
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM
from fingerprint_util import BOOKS_ARM, books_fingerprints
from test_survival_b_pins import BOOKS_FINGERPRINT_09ca88c, BOOKS_OWNER_FINGERPRINT
from test_survival_helpers import sell_at_node, survival_economy
from test_survival_owner import OWNER, _firm

TYPES = {**OWNER, "firm_types": True}


def _economy(seed=3, **kw):
    """The `types` arm: the `books_owner` switches with `firm_types`."""
    return survival_economy(seed, capital=BOOKS_ARM, **{**TYPES, **kw})


def _same_node(e, k):
    """k agents at one node."""
    node = int(e.home[0])
    return [int(a) for a in np.flatnonzero(e.home == node)[:k]], node


def _spend(e, b, node, m):
    """Consumer b spends m coins at `node`, as E1 does (money to the central bank)."""
    e.money[b] -= m
    e._post(e.deposit_bank[b], e._cb_bank, m)
    origin = int(e.home[b])
    e._spent[node] += m
    e._spent_from[origin, node] += m
    e._spenders[node][b] = e._spenders[node].get(b, 0) + m
    if e.firm_type[b] == CAPITALIST:
        e._owner_spent[node] += m
    else:
        e._other_spent[node] += m


def _clear(e, node, goods, spent, buyer):
    """Clear `node` with `goods` {owner: units} after `buyer` spent `spent` there."""
    e.goods = {}
    e._goods_by_type = {}
    for owner, (firm_type, units) in goods.items():
        e._add_goods(owner, firm_type, units)
    e._agent_revenue[:] = 0
    e._pool = dict.fromkeys(POOL_TERMS, 0)
    e._spent[:] = 0
    e._gaps0 = _gaps(e)  # the tests set money and cash by hand: clearing must not move them
    _spend(e, buyer, node, spent)
    e._clear_markets()


def _gaps(e):
    e._books.settle()  # net settlement: the per-bank books hold after settling
    return e.money_identity_gap(), e.bank_identity_gaps().copy(), e.firm_cash_gap()


def _identities(e):
    """The money, per-bank and firm-cash identities hold across the clearing."""
    money, banks, cash = _gaps(e)
    assert money == e._gaps0[0]
    assert (banks == e._gaps0[1]).all()
    assert cash == e._gaps0[2]


def test_theta_drawn_at_founding_from_firm_rng():
    e = _economy()
    off = survival_economy(3, capital=BOOKS_ARM, **OWNER)
    assert off._firm_rng is None and np.isnan(off._log_theta).all()
    # spawned after every other generator: the survival generator is the books_owner arm's
    assert (e._survival_rng.bit_generator.state == off._survival_rng.bit_generator.state)
    assert e.rng.bit_generator.state == off.rng.bit_generator.state
    head = int(np.flatnonzero(e.firm_type == NO_FIRM)[0])
    assert math.isnan(e._log_theta[head])
    econ, surv = e.rng.bit_generator.state, e._survival_rng.bit_generator.state
    expect = copy.deepcopy(e._firm_rng)
    e.firm_type[head] = CAPITALIST
    e._firm_founded(head)
    assert e._log_theta[head] == pytest.approx(0.25 * expect.standard_normal(), abs=0)
    assert e._firm_rng.bit_generator.state == expect.bit_generator.state
    assert e.rng.bit_generator.state == econ
    assert e._survival_rng.bit_generator.state == surv
    assert e._appeal(head) == math.exp(e._log_theta[head])
    # closure clears it
    e._end_firm(head, "solvent_loss")
    assert math.isnan(e._log_theta[head]) and e._appeal(head) == 1.0


def test_theta_drifts_monthly():
    e = _economy()
    (h1, h2, h3, h4), _ = _same_node(e, 4)
    for h in (h1, h2, h3):
        _firm(e, h, [], cash=1_000)
    e._log_theta[[h1, h2, h3]] = [0.1, -0.2, 0.3]
    e._founded_month[h3] = e.month  # founded this month: no drift (ruling N8)
    expect = copy.deepcopy(e._firm_rng)
    e._type_drift()
    sv = e.survival
    shocks = [expect.standard_normal(), expect.standard_normal()]
    assert e._log_theta[h1] == type_step(0.1, sv.type_rho, sv.type_sd, shocks[0])
    assert e._log_theta[h2] == type_step(-0.2, sv.type_rho, sv.type_sd, shocks[1])
    assert e._log_theta[h3] == 0.3
    assert math.isnan(e._log_theta[h4])  # no firm
    assert e._firm_rng.bit_generator.state == expect.bit_generator.state
    # in the run: every capitalist firm has a type, nothing else does, and it moves
    e = _economy(0)
    prev = None
    moved = 0
    for _ in range(6):
        r = e.step_month()
        cap = r.firm_type == CAPITALIST
        assert np.isfinite(r.survival.log_theta[cap]).all()
        assert np.isnan(r.survival.log_theta[~cap]).all()
        if prev is not None:
            both = cap & np.isfinite(prev)
            moved += int((r.survival.log_theta[both] != prev[both]).sum())
        prev = r.survival.log_theta.copy()
    assert moved > 0


def test_equal_appeal_matches_unit_split():
    """Review Focus 2: theta all 1 at one node gives the unit-proportional largest-remainder
    split (integer reference), summing to spending, within one coin per firm of
    `clear_market` (ruling B3, N10); identities exact."""
    e = _economy()
    (h1, h2, h3, buyer), node = _same_node(e, 4)
    for h in (h1, h2, h3):
        _firm(e, h, [], cash=0)
        e._log_theta[h] = 0.0
    e.money[buyer] = 5_000
    goods = {h1: (CAPITALIST, 3), h2: (CAPITALIST, 3), h3: (CAPITALIST, 1)}
    _clear(e, node, goods, 1000, buyer)
    # floors 428, 428, 142; remainders 4/7, 4/7, 6/7: h3 first, then h1 (equal weight, lower)
    got = [int(e._agent_revenue[h]) for h in (h1, h2, h3)]
    assert got == [429, 428, 143] and sum(got) == 1000
    _, old = clear_market(1000, {h1: 3, h2: 3, h3: 1})
    assert old == {h1: 430, h2: 428, h3: 142}
    assert all(abs(got[i] - old[h]) <= 1 for i, h in enumerate((h1, h2, h3)))
    assert e._month_spent[node] == 1000 and e._month_price[node] == 1000 / 7
    assert e._month_goods_sold[node] == 7
    assert e._pool["capitalist_revenue"] == 1000 and e._pool["final_spending"] == 1000
    assert [int(e._firm_sold[h]) for h in (h1, h2, h3)] == [3, 3, 1]
    _identities(e)
    # off: clear_market's split exactly
    e._types_on = False
    _clear(e, node, goods, 1000, buyer)
    assert [int(e._agent_revenue[h]) for h in (h1, h2, h3)] == [430, 428, 142]
    _identities(e)


def test_high_type_sells_more():
    e = _economy()
    (h1, h2, buyer), node = _same_node(e, 3)
    for h in (h1, h2):
        _firm(e, h, [], cash=0)
    e._log_theta[h1] = math.log(2.0)
    e._log_theta[h2] = 0.0
    e.money[buyer] = 5_000
    _clear(e, node, {h1: (CAPITALIST, 1), h2: (CAPITALIST, 1)}, 900, buyer)
    assert int(e._agent_revenue[h1]) == 600 and int(e._agent_revenue[h2]) == 300
    assert e._month_price[node] == 450.0  # the node price stays spending / units
    assert e._pool["capitalist_revenue"] == 900
    _identities(e)


def test_coop_goods_keep_unit_share():
    """A co-op with 1 of 4 units gets 1/4 of spending; the capitalist rest is split by
    units x appeal (ruling B3, N15)."""
    e = _economy()
    (h1, h2, coop, buyer), node = _same_node(e, 4)
    _firm(e, h1, [], cash=0)
    _firm(e, h2, [], cash=0)
    e._log_theta[h1] = math.log(2.0)  # 2 units x 2 = weight 4
    e._log_theta[h2] = 0.0  # 1 unit x 1 = weight 1
    e.firm_type[coop] = COOPERATIVE
    e.cash_bank[coop] = e.deposit_bank[coop]
    e.money[buyer] = 5_000
    cash0 = int(e.firm_cash[coop])
    goods = {h1: (CAPITALIST, 2), h2: (CAPITALIST, 1), coop: (COOPERATIVE, 1)}
    _clear(e, node, goods, 1000, buyer)
    assert int(e.firm_cash[coop]) - cash0 == 250 and e._coop_revenue[coop] == 250
    assert int(e._agent_revenue[h1]) == 600 and int(e._agent_revenue[h2]) == 150
    assert e._pool["noncapitalist_revenue"] == 250 and e._pool["capitalist_revenue"] == 750
    _identities(e)


def test_appeal_rel_price_pure_rules():
    # a_hat = 1.2, S = 1000, Q_o = 10, owner's unit inframarginal: gains 86.4, 71.2, 59.6,
    # 50.7, then 43.6 < 50 (a_hat = 1: three hires)
    assert wanted_staff(1000 / 11, 11, 1, 50, 9, 0, 25, 0.5, 1.0, owner=1, rel_price=1.2) == 4
    assert wanted_staff(1000 / 11, 11, 1, 50, 9, 0, 25, 0.5, 1.0, owner=1) == 3
    # R(n) = a_hat p q(n + 1): none due, one paid, price 20: 20 x 2 = 40 < 50; at 1.5, 60
    assert affordable_staff(0, 1, 50, 20.0, 0, 25, 0.5, 1.0, owner=1) == 0
    assert affordable_staff(0, 1, 50, 20.0, 0, 25, 0.5, 1.0, owner=1, rel_price=1.5) == 1


def test_own_price_relative():
    e = _economy()
    (head, other), node = _same_node(e, 2)
    _firm(e, head, [], cash=10_000)
    assert math.isnan(e._own_price(head)) and e._rel_price(head) == 1.0  # no sale yet
    n = e.config.n_agents
    for rev, units in ((120, 2), (180, 3)):
        r, u = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
        r[head], u[head] = rev, units
        e._firm_revenue_window.push(r)
        e._firm_units_window.push(u)
    assert e._own_price(head) == 60.0  # 300 coins / 5 units
    assert e._rel_price(head) == 1.0  # the node sold nothing in those months
    for _ in range(2):  # the node over the same two months: 1000 coins / 20 units = 50
        sell_at_node(e, node, 500, 10)
    assert e._rel_price(head) == pytest.approx(1.2)
    e._sold_last[head] = 1
    e._month_goods_sold[node] = 11
    a_hat, p_hat = e._rel_price(head), e._price_estimate(head)
    assert e._staff_wanted_at(head, 9) == wanted_staff(p_hat, 11, 1, 50, 9, 0, 25, 0.5, 1.0,
                                                       owner=1, rel_price=a_hat)
    assert e._affordable_staff(head, 100, 0) == affordable_staff(
        100, 0, 50, p_hat, 0, 25, 0.5, 1.0, owner=1, rel_price=a_hat)
    # a firm founded this month (its head's window is another firm's): a_hat = 1
    e._founded_month[head] = e.month
    assert math.isnan(e._own_price(head)) and e._rel_price(head) == 1.0
    # off: a_hat = 1
    e._founded_month[head] = e.month - 3
    e._types_on = False
    assert e._rel_price(head) == 1.0


def test_heir_keeps_theta():
    """Review Focus 4: an heir keeps the type and its own-price window."""
    e = _economy()
    (head, worker), _ = _same_node(e, 2)
    _firm(e, head, [worker], cash=1_000)
    e._log_theta[head] = 0.17
    n = e.config.n_agents
    r, u = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
    r[head], u[head] = 100, 2
    e._firm_revenue_window.push(r)
    e._firm_units_window.push(u)
    e.money[head] = 1_000
    e._die(head)
    assert e.firm_type[head] == CAPITALIST and e._log_theta[head] == 0.17
    assert e._own_price(head) == 50.0
    # a firm founded again by the head starts afresh: a new draw, an empty window
    e._end_firm(head, "solvent_loss")
    expect = copy.deepcopy(e._firm_rng)
    e.firm_type[head] = CAPITALIST
    e._firm_founded(head)
    assert e._log_theta[head] == 0.25 * expect.standard_normal()
    assert math.isnan(e._own_price(head))


@pytest.mark.slow
def test_types_arm_identities():
    """The `types` arm for 24 months: identities and the profit pool exact every month."""
    e = _economy(0)
    for _ in range(24):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        s = r.survival
        assert s.profit == (s.owner_spending + s.investment - s.nonowner_net_saving
                            - s.noncapitalist_revenue)


@pytest.mark.slow
def test_types_off_bit_identical():
    """Pre-flight S6: with `firm_types` off the books_owner and books arms are unchanged."""
    assert books_fingerprints(working_owner=True, firm_types=False)[-1] == BOOKS_OWNER_FINGERPRINT
    assert books_fingerprints(firm_types=False)[-1] == BOOKS_FINGERPRINT_09ca88c



def test_rel_price_same_months_young_firm():
    """Ruling T3 I1: a_hat's denominator is the node's price over exactly the firm's months.
    A firm three months old whose own price equals the node's month by month gets a_hat = 1
    exactly, though the node's earlier months (in p_hat's window) were dearer."""
    e = _economy()
    (head,), node = _same_node(e, 1)
    _firm(e, head, [], cash=10_000)  # founded three months ago
    n = e.config.n_agents
    for _ in range(len(e._node_prices) - 3):
        sell_at_node(e, node, 1500, 10)  # before the firm: price 150
    for spent in (1000, 900, 800):  # the firm's months: 100, 90, 80, it sells a fifth
        sell_at_node(e, node, spent, 10)
        r, u = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
        r[head], u[head] = spent // 5, 2
        e._firm_revenue_window.push(r)
        e._firm_units_window.push(u)
    assert e._own_price(head) == 90.0
    assert e._price_estimate(head) > 90.0  # p_hat covers the dearer months too
    assert e._rel_price(head) == 1.0
    assert e._own_price(head) / e._price_estimate(head) < 1.0  # p_hat's window: biased
    # two months old: the last two months on both sides, (180 + 160) / 4 = 85
    e._founded_month[head] = e.month - 2
    assert e._own_price(head) == 85.0 and e._rel_price(head) == 1.0


def test_type_sd_zero_is_flat():
    """Task 8's `types_flat` control arm: type_sd 0 gives log theta 0 (theta = 1, appeal 1)
    for every firm at founding and after drift, never NaN; the owner's a_hat is finite."""
    e = _economy(0, type_sd=0.0)
    for _ in range(12):
        r = e.step_month()
        heads = np.flatnonzero(e.firm_type == CAPITALIST)
        assert len(heads) and (e._log_theta[heads] == 0.0).all()
        assert (r.survival.log_theta[heads] == 0.0).all()
        assert all(e._appeal(int(h)) == 1.0 for h in heads)
        assert all(math.isfinite(e._rel_price(int(h))) for h in heads)

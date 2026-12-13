"""Customer capital (survival plan B, task 5; spec layer 4, preflight S13).

Under `customer_capital` each capitalist firm holds a stock Z of customers: Z <- (1 - d)(Z +
capitalist units sold this month) at 10b, 0 at the start, lost at closure, kept by an heir.
At clearing a firm's appeal is theta x ((Z + b g) / (Z_bar + b g))^elasticity, with g and Z_bar
last month's node means over the capitalist firms that sold. Off, nothing changes."""

import math

import numpy as np
import pytest
from econostockes.firm_learning import walk_in_months
from econostockes.system import CAPITALIST
from fingerprint_util import BOOKS_ARM, books_fingerprints
from test_survival_b_pins import CUSTOMERS_FINGERPRINT
from test_survival_helpers import survival_economy
from test_survival_learning import LEARNING
from test_survival_owner import _firm
from test_survival_types import _clear, _economy as _types_economy, _identities, _same_node

CUSTOMERS = {**LEARNING, "customer_capital": True}
D = 0.0174


def _economy(seed=3, **kw):
    return survival_economy(seed, capital=BOOKS_ARM, **{**CUSTOMERS, **kw})


def test_stock_accumulates():
    e = _economy()
    (head, _), _ = _same_node(e, 2)
    _firm(e, head, [], cash=1_000)
    assert e._customer_stock[head] == 0
    for _ in range(3):
        e._cap_units[head] = 10
        e._customer_step()
    d = D
    assert e._customer_stock[head] == pytest.approx((1 - d) * (10 + (1 - d) * (10 + (1 - d) * 10)))


def test_entrant_appeal_041():
    e = _economy()
    (old, new, _), node = _same_node(e, 3)
    _firm(e, old, [], cash=1_000)
    _firm(e, new, [], cash=1_000)
    g = 12.0
    zstar = (1 - D) * g / D
    e._customer_stock[old] = zstar
    e._customer_stock[new] = 0.0
    e._log_theta[[old, new]] = 0.2
    e._g_bar[node] = g
    e._z_bar[node] = zstar  # the old firm is the node's stationary mean
    assert e._appeal(new) / e._appeal(old) == pytest.approx(0.41, abs=0.001)
    # no selling firm last month: the appeal is theta
    e._g_bar[node] = 0.0
    assert e._appeal(new) == pytest.approx(math.exp(0.2))


def test_node_means_after_update():
    """S13: g_bar and Z_bar over capitalist firms that sold this month, post-update Z."""
    e = _economy()
    (a, b, c), node = _same_node(e, 3)
    for h in (a, b, c):
        _firm(e, h, [], cash=1_000)
    e._customer_stock[[a, b, c]] = [0.0, 10.0, 50.0]
    e._cap_units[:] = 0
    e._cap_units[[a, b]] = [4, 8]  # c sold nothing: not in the means
    e._customer_step()
    za, zb, zc = (1 - D) * 4, (1 - D) * (10 + 8), (1 - D) * 50
    assert e._customer_stock[[a, b, c]] == pytest.approx([za, zb, zc])
    assert e._g_bar[node] == pytest.approx(6.0)
    assert e._z_bar[node] == pytest.approx((za + zb) / 2)


def test_stock_lost_at_closure():
    e = _economy()
    (head, _), _ = _same_node(e, 2)
    _firm(e, head, [], cash=1_000)
    e._customer_stock[head] = 40.0
    e._end_firm(head, "solvent_loss")
    assert e._customer_stock[head] == 0.0
    assert math.isnan(e._appeal(head)) is False and e._appeal(head) == 1.0


def test_heir_keeps_stock():
    e = _economy()
    (head, worker), _ = _same_node(e, 2)
    _firm(e, head, [worker], cash=1_000)
    e._customer_stock[head] = 40.0
    e.money[head] = 1_000
    e._die(head)
    assert e.firm_type[head] == CAPITALIST and e._customer_stock[head] == 40.0


def test_clearing_uses_customer_appeal():
    """Equal theta, last month's means: the entrant gets the 0.41 share of the old firm's."""
    e = _economy()
    (old, new, buyer), node = _same_node(e, 3)
    _firm(e, old, [], cash=1_000)
    _firm(e, new, [], cash=1_000)
    g = 10.0
    zstar = (1 - D) * g / D
    e._log_theta[[old, new]] = 0.0
    e._customer_stock[[old, new]] = [zstar, 0.0]
    e._g_bar[node], e._z_bar[node] = g, zstar
    e._cap_units[:] = 0
    _clear(e, node, {old: (CAPITALIST, 10), new: (CAPITALIST, 10)}, 1_410, buyer)
    r_old, r_new = int(e._agent_revenue[old]), int(e._agent_revenue[new])
    assert r_old + r_new == 1_410
    assert r_new / r_old == pytest.approx(0.41, abs=0.01)
    _identities(e)
    assert e._cap_units[old] == 10 and e._cap_units[new] == 10


def test_off_has_no_stock():
    e = _types_economy()
    assert not e._customer_on
    (head, _), _ = _same_node(e, 2)
    _firm(e, head, [], cash=1_000)
    assert e._appeal(head) == math.exp(e._log_theta[head]) if not math.isnan(e._log_theta[head]) else True


@pytest.mark.slow
def test_customers_identities():
    e = _economy(0)
    for _ in range(36):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        s = r.survival
        cap = r.firm_type == CAPITALIST
        assert np.isfinite(s.customer_stock[cap]).all()
        assert np.isnan(s.customer_stock[~cap]).all()
        assert s.profit == (s.owner_spending + s.investment - s.nonowner_net_saving
                            - s.noncapitalist_revenue)


@pytest.mark.slow
def test_customers_arm_fingerprint():
    assert books_fingerprints(working_owner=True, firm_types=True, learning_exit=True,
                              customer_capital=True)[-1] == CUSTOMERS_FINGERPRINT


def test_walk_in_b():
    assert walk_in_months(D, 0.92, 0.41) == pytest.approx(34.5, abs=0.1)

"""Steady monthly production (capital plan A, task 3): under `monthly_production` an activation
makes nothing and step 8b gives each firm its month's output at once."""

import numpy as np
from econostockes.system import CAPITALIST, COOPERATIVE, output_units
from test_capital_helpers import base_economy


def _firm(e, head, firm_type, staff):
    e.firm_type[head] = firm_type
    for w in staff:
        e._hire(head, w)


def test_steady_firm_makes_exactly_its_staff():
    e = base_economy(1, monthly_production=True)
    _firm(e, 0, CAPITALIST, [1, 2, 3])
    e._monthly_production()
    assert e.goods == {0: 3}
    e._production_rule(1)  # an activation makes nothing under the switch
    assert e.goods == {0: 3}


def test_steady_coop_includes_head():
    e = base_economy(1, monthly_production=True)
    _firm(e, 0, COOPERATIVE, [1])
    e._monthly_production()
    rho, prod = e.system.scale_exponent, e._productivity(COOPERATIVE)
    want = output_units(2, rho, prod)
    assert e.goods[0] == int(want)
    assert np.isclose(e.firm_carry[0], want - int(want))


def test_switch_off_activation_still_produces():
    e = base_economy(1)
    _firm(e, 0, CAPITALIST, [1, 2, 3])
    e._production_rule(1)
    assert e.goods.get(0, 0) >= 1 or e.firm_carry[0] > 0

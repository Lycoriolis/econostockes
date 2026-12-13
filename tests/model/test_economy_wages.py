import math

import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.policy import PolicyConfig
from econostockes.system import CAPITALIST, COOPERATIVE, SystemConfig


def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system, money_config=money)


PR = MoneyConfig(price_response_enabled=True)


# ----- Task 5: wage index and price response ---------------------------------------

def test_wages_scale_with_the_index():
    e = economy(PR, wage_min=50, wage_max=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0; e.money[0] = 500
    e._wage_payment_rule(0)
    assert e.money[1] == 100 + 100                 # 100 at the start plus a wage of 2 x 50


def test_reset_on_the_anniversary():
    e = economy(PR, n=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e._founded_month[0] = 0
    e._price_at_found[0] = e._price_at_reset[0] = 10.0; e._index_at_found[0] = 1.0
    e.price_index = 11.0; e._unemployment_last = 0.25
    e.month = 11; e._wage_resets(); assert e.wage_index[0] == 1.0
    e.month = 12; e._wage_resets(); assert e.wage_index[0] == pytest.approx(1.06)
    e.price_index = 11.0; e.month = 24; e._wage_resets()
    assert e.wage_index[0] == pytest.approx(1.06 * (1 + 0.4 * (1.1 / 1.06 - 1)))


def test_wage_floor_unless_the_firm_cannot_pay():
    def cut(money):
        e = economy(PR, n=50); e._hire(0, 1); e.firm_type[0] = CAPITALIST
        e._founded_month[0] = 0; e._price_at_found[0] = e._price_at_reset[0] = 10.0
        e._index_at_found[0] = 1.0; e.price_index = 10.0; e._unemployment_last = 0.45
        e.money[0] = money; e.month = 12; e._wage_resets()
        return e.wage_index[0]
    assert cut(1000) == 1.0 and cut(0) == pytest.approx(1 - 0.3 * 0.2)


def test_new_firm_index_and_mean_wage():
    for mode, expected in (("mean", 2.0), ("one", 1.0)):
        e = economy(MoneyConfig(price_response_enabled=True, new_firm_wage_index=mode), n=50)
        e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0
        e.money[:] = 0; e.money[2] = 500
        e._hiring_rule(3)                          # only agent 2 can be drawn; it founds a firm
        assert e.employer[3] == 2 and e.wage_index[2] == expected


def test_mean_index_moves_thresholds_and_state_wage():
    e = economy(PR, n=50, system=SystemConfig(firm_type_weights=(0.5, 0, 0.5)))
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0
    e.month = 1; e._wage_resets()
    assert e._two_avg_wage == 200 and e._state_wage == 110
    e.money[:] = 0; e.money[2] = 60; e._hiring_rule(3)
    assert e.employer[3] == -1                     # 60 coins no longer exceed <w> = 100


def test_twice_the_mean_wage_is_at_least_one():
    # a tiny mean index would round 2<w> to 0; F1 divides by it
    e = economy(PR, n=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 1e-6
    e._set_mean_wage()
    assert e._two_avg_wage == 1
    e._firing_rule(0)                              # runs without dividing by zero


def test_thresholds_indexed_each_january():
    pol = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.3, income_tax_threshold=500,
                       wealth_tax_rate=0.01, wealth_tax_exemption=100)
    e = economy(PR, policy=pol); e._index_ref = 10.0; e.price_index = 12.0
    e.month = 24; e._index_thresholds()
    assert e.policy.income_tax_threshold == 600 and e.policy.wealth_tax_exemption == 120
    e = economy(MoneyConfig(price_response_enabled=True, index_thresholds=False), policy=pol)
    e._index_ref = 10.0; e.price_index = 12.0; e.month = 24; e._index_thresholds()
    assert e.policy.income_tax_threshold == 500


# ----- Task 5: extra checks --------------------------------------------------------

def test_thresholds_only_in_january_and_none_stays_none():
    pol = PolicyConfig(income_tax_rate=0.1, wealth_tax_rate=0.01, wealth_tax_exemption=100)
    e = economy(PR, policy=pol); e._index_ref = 10.0; e.price_index = 12.0
    e.month = 23; e._index_thresholds()
    assert e.policy.wealth_tax_exemption == 100
    e.month = 24; e._index_thresholds()
    assert e.policy.wealth_tax_exemption == 120 and e.policy.income_tax_threshold is None
    e.price_index = 15.0; e.month = 36; e._index_thresholds()
    assert e.policy.wealth_tax_exemption == 150    # from the base, not compounded on 120


def test_reference_index_is_the_end_of_month_twelve():
    pol = PolicyConfig(wealth_tax_rate=0.01, wealth_tax_exemption=100)
    e = economy(PR, policy=pol)
    e._index_history = [math.nan] * 11 + [8.0]; e.price_index = 8.0
    e.month = 12; e._index_thresholds()
    assert e._index_ref == 8.0 and e.policy.wealth_tax_exemption == 100


def test_nan_founding_price_gives_no_shortfall():
    e = economy(PR, n=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e._founded_month[0] = 0
    e._price_at_found[0] = math.nan; e._price_at_reset[0] = 10.0; e._index_at_found[0] = 1.0
    e.wage_index[0] = 0.5                          # a large real gap if P0 were known
    e.price_index = 10.0; e._unemployment_last = 0.25
    e.month = 12; e._wage_resets()
    assert e.wage_index[0] == 0.5


def test_founding_prices_set_at_month_end():
    e = economy(PR, n=300, k=3)
    run(e, 6)
    heads = np.flatnonzero((e.firm_type == CAPITALIST) & (e._founded_month >= 0))
    assert len(heads) and not np.isnan(e._price_at_found[heads]).all()
    # No reset is due within 6 months, so the price at the last reset is still the founding one.
    assert np.array_equal(e._price_at_found[heads], e._price_at_reset[heads], equal_nan=True)
    for h in heads:
        p = e._index_history[int(e._founded_month[h])]
        assert (math.isnan(p) and math.isnan(e._price_at_found[h])) or e._price_at_found[h] == p


def test_index_one_keeps_todays_constants():
    system = SystemConfig(firm_type_weights=(0.4, 0.3, 0.3), coop_income_floor=0.3)
    e = economy(PR, n=50, system=system)
    before = (e._two_avg_wage, e._state_wage, e._coop_floor, e._avg_wage)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST
    e.month = 1; e._wage_resets()
    assert (e._two_avg_wage, e._state_wage, e._coop_floor, e._avg_wage) == before
    assert e._coop_floor == 15 and isinstance(e._coop_floor, int)


def test_price_response_off_recomputes_nothing():
    e = economy(MoneyConfig(bank_enabled=True), n=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0
    e._founded_month[0] = 0; e.month = 12; e._wage_resets()
    assert e.wage_index[0] == 2.0 and e._two_avg_wage == 100 and e._mean_wage_index == 1.0


def test_coop_founding_keeps_index_one_and_coop_floor_scales():
    system = SystemConfig(firm_type_weights=(0.5, 0.5, 0))
    e = economy(PR, n=50, system=system)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0
    e.month = 1; e._wage_resets()
    assert e._coop_floor == math.ceil(system.coop_income_floor * 100)
    e.firm_type[5] = COOPERATIVE; e.wage_index[5] = 3.0; e._firm_founded(5)
    assert e.wage_index[5] == 1.0

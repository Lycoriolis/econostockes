"""Installed capital, wear and the output bonus (capital plan A, task 6; decisions 3-4,
spec 4b-c, k).

Each capitalist head keeps vintages [units, unit cost in milli-coins, month installed], oldest
first. At step 1c each vintage loses binomial(units, depreciation) units drawn from
`_capital_rng` only; the book amortises linearly over `book_life`; the month's wear (book before
minus after, coins) is deducted from taxable profit with last month's firm interest. A producing
activation adds 1 + a Bernoulli extra unit with probability capital_bonus x coverage. The
capital identity holds every month."""

import numpy as np
import pytest
from econostockes.capital import vintage_book
from econostockes.economy import run
from econostockes.policy import income_tax
from econostockes.system import CAPITALIST, COOPERATIVE
from test_capital_helpers import base_economy

ON = {"capital_enabled": True}


def _firm(e, head, staff, founded=0):
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = founded
    for w in staff:
        e._hire(head, w)


class _FixedFailures:
    """A stand-in for `_capital_rng` whose binomial fails `k` units of every vintage."""

    def __init__(self, k):
        self.k = k

    def binomial(self, n, p):
        return min(self.k, n)


def test_vintage_book_linear():
    assert vintage_book(10, 1_000, 53, 106) == 5_000
    assert vintage_book(10, 1_000, 0, 106) == 10_000
    assert vintage_book(10, 1_000, 106, 106) == 0
    assert vintage_book(10, 1_000, 200, 106) == 0
    assert vintage_book(3, 1_000, 1, 106) == 3 * 1_000 * 105 // 106  # floored, integer
    assert vintage_book(0, 1_000, 5, 106) == 0


def test_capital_off_has_no_generator_and_no_state():
    e = base_economy(1)
    assert e._capital_rng is None
    assert e._vintages[0] == [] and e.capital_units(0) == 0 and e.capital_identity_gap() == 0


def test_failures_draw_only_from_capital_rng():
    # Ruling S9: across one direct call of the wear step and of one producing activation with
    # K > 0, the economy's generator does not move and `_capital_rng` does.
    e = base_economy(1, **ON)
    _firm(e, 0, [1, 2])
    e._endow_capital(0, 400, 1_000)
    e._endow_capital(0, 100, 2_000)
    e.month = 1
    state = e.rng.bit_generator.state
    cap_state = e._capital_rng.bit_generator.state
    e._wear_step()
    assert e.rng.bit_generator.state == state
    assert e._capital_rng.bit_generator.state != cap_state
    cap_state = e._capital_rng.bit_generator.state
    e._production_rule(1)
    assert e.rng.bit_generator.state == state
    assert e._capital_rng.bit_generator.state != cap_state
    # without capital, neither step draws from either generator
    f = base_economy(1, **ON)
    _firm(f, 0, [1])
    state, cap_state = f.rng.bit_generator.state, f._capital_rng.bit_generator.state
    f._wear_step()
    f._production_rule(1)
    assert f.rng.bit_generator.state == state
    assert f._capital_rng.bit_generator.state == cap_state


def test_failure_rate_near_depreciation():
    e = base_economy(1, **ON)
    for head in range(10):  # 10 heads x 10,000 units, in two vintages each
        _firm(e, head, [])
        e._endow_capital(head, 6_000, 1_000)
        e._endow_capital(head, 4_000, 1_000)
    rates = []
    for month in range(1, 13):
        e.month = month
        before = sum(e.capital_units(h) for h in range(10))
        e._failed_month = 0
        e._wear_step()
        after = sum(e.capital_units(h) for h in range(10))
        assert before - after == e._failed_month
        rates.append((before - after) / before)
        assert e.capital_identity_gap() == 0
    assert abs(np.mean(rates) - 0.0094) < 0.0005
    assert e._capital_failed == 100_000 - sum(e.capital_units(h) for h in range(10))


def test_wear_is_book_before_minus_after():
    e = base_economy(1, capital_enabled=True, depreciation=0.0)
    _firm(e, 0, [1])
    e._endow_capital(0, 10, 106_000, month_installed=0)
    e.month = 1
    e._wear_step()  # amortisation only: 10 x 106 coins x 1/106
    assert e._wear_month[0] == 10
    assert e._book_coins(0) == 10 * 106 * 105 // 106
    e._capital_rng = _FixedFailures(2)
    e.month = 2
    e._wear_month[:] = 0
    e._wear_step()  # 10 units at age 1 -> 8 units at age 2
    before = vintage_book(10, 106_000, 1, 106)
    after = vintage_book(8, 106_000, 2, 106)
    assert e._wear_month[0] == (before - after) // 1000
    assert e._vintages[0] == [[8, 106_000, 0]]
    # a vintage whose units all fail is dropped
    e._capital_rng = _FixedFailures(8)
    e.month = 3
    e._wear_step()
    assert e._vintages[0] == [] and e.capital_units(0) == 0
    assert e.capital_identity_gap() == 0


def test_bonus_at_full_coverage():
    for k, mean in ((250, 1.5), (125, 1.25), (500, 1.5)):  # coverage 1, 1/2, capped at 1
        e = base_economy(1, **ON)
        _firm(e, 0, list(range(1, 11)))
        e._endow_capital(0, k, 1_000)
        for _ in range(20_000):
            e._production_rule(1)
        assert abs(e.goods[0] / 20_000 - mean) < 0.02, k
    # without capital an activation makes exactly one unit
    e = base_economy(1, **ON)
    _firm(e, 0, [1])
    for _ in range(100):
        e._production_rule(1)
    assert e.goods[0] == 100


def test_bonus_under_monthly_production():
    e = base_economy(1, capital_enabled=True, monthly_production=True)
    _firm(e, 0, list(range(1, 11)))
    e._endow_capital(0, 125, 1_000)  # coverage 1/2: 0.5 x 0.5 x 10 = 2.5 extra
    state = e._capital_rng.bit_generator.state
    e._monthly_production()
    assert e.goods[0] == 12 and e.firm_carry[0] == pytest.approx(0.5)
    assert e._capital_rng.bit_generator.state == state  # steady production draws nothing


def test_wear_reduces_profit_tax():
    e = base_economy(1, **ON)
    assert e.policy.income_tax_on
    _firm(e, 0, [1])
    e._agent_wages_paid[0] = 100
    e._wear_month[0] = 30
    e._firm_interest_last[0] = 20
    e._firm_interest_paid[0] = 999  # this month's interest is not deducted
    assert e._profit_tax(0, 1_000) == income_tax(1_000 - 100 - 30 - 20, e.policy)
    e._wear_month[0] = 2_000  # a loss pays no tax
    assert e._profit_tax(0, 1_000) == 0
    # capital off: wages only
    f = base_economy(1)
    f._agent_wages_paid[0] = 100
    f._wear_month[0] = 30
    assert f._profit_tax(0, 1_000) == income_tax(900, f.policy)


def test_last_months_interest_is_kept_at_month_start():
    e = base_economy(1, **ON)
    e._firm_interest_paid[5] = 7
    e._firm_interest_paid[6] = 3
    e.step_month()
    assert e._firm_interest_last[5] == 7 and e._firm_interest_last[6] == 3


def test_heir_keeps_vintages():
    e = base_economy(1, capital_enabled=True, exit_rule="net_worth")
    _firm(e, 0, [1, 2])
    e._endow_capital(0, 40, 1_000)
    e._endow_capital(0, 10, 3_000, month_installed=0)
    vintages = [list(v) for v in e._vintages[0]]
    e._die(0)
    assert e._vintages[0] == vintages and e.capital_units(0) == 50
    assert e.firm_type[0] == CAPITALIST
    # a dormant firm's heir keeps them too
    e._fire(0, 1)
    e._fire(0, 2)
    assert not e._firm_owner[0]
    e._die(0)
    assert e._vintages[0] == vintages
    assert e.capital_identity_gap() == 0


def test_book_enters_net_worth_and_liquidation_value():
    e = base_economy(1, capital_enabled=True, exit_rule="net_worth")
    _firm(e, 0, [1])
    e.money[0] = 10
    e._endow_capital(0, 10, 4_000, month_installed=0)  # 40 coins at age 0
    assert e._book_coins(0) == 40
    assert e._net_worth(0) == 50
    assert e._liquidation_value(0) == 10 + 20  # half the book at the default haircut
    e.month = 53
    assert e._book_coins(0) == 20


def test_closure_retires_capital_keeping_identity():
    e = base_economy(1, capital_enabled=True, exit_rule="net_worth")
    _firm(e, 0, [1])
    e._endow_capital(0, 30, 1_000)
    e._scrapped_month = 0
    e._close_firm(0, "voluntary")
    assert e._vintages[0] == [] and e.capital_units(0) == 0
    # listed on the used market (task 8), not scrapped
    assert e._capital_scrapped == 0 and e._scrapped_month == 0
    assert [lot[2] for lot in e._used_lots] == [30]
    assert e.capital_identity_gap() == 0


def test_capital_month_keeps_identities():
    e = base_economy(3, capital_enabled=True, exit_rule="net_worth")
    run(e, 3)
    heads = np.flatnonzero((e.firm_type == CAPITALIST) & e._firm_owner).tolist()
    assert heads
    for head in heads:
        e._endow_capital(head, 25 * len(e._staff[head]), 1_500, month_installed=e.month)
    failed = scrapped = listed = 0
    for _ in range(6):
        r = e.step_month()
        c = r.capital
        assert e.capital_identity_gap() == 0
        assert e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        units = np.array([e.capital_units(h) for h in range(e.config.n_agents)])
        assert (c.capital == units).all()
        assert (c.wear == e._wear_month).all() and (c.wear >= 0).all()
        assert (c.book == [e._book_coins(h, r.month - 1) for h in range(e.config.n_agents)]).all()
        capitalist = r.firm_type == CAPITALIST
        # the firm debt still owed, a former owner's included (none for a co-op head)
        firm_debt = np.where(r.firm_type == COOPERATIVE, 0, r.monetary.firm_debt)
        expected = (r.agent_money - r.monetary.agent_debt - firm_debt
                    + np.where(capitalist, c.book, 0))
        assert (c.net_worth == expected).all()
        failed += c.failed_units
        scrapped += c.scrapped
        listed += c.used_listed
    assert failed > 0 and listed > 0  # closures with capital happen (listed, task 8)
    assert e._capital_failed == failed and e._capital_scrapped == scrapped

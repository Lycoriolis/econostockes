"""Validation, defaults and cross-field rules of the capital switches (plan A, Task 1)."""

import numpy as np
import pytest
from econostockes.capital import EXIT_CAUSES, CapitalConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig

NAN = float("nan")
BOOLS = ("record_firms", "monthly_production", "smooth_firing", "capital_enabled",
         "return_gate")
# Whole numbers and their minimum.
WHOLES = {"firing_window": 1, "dormancy_max": 0, "exit_patience": 1, "capital_per_worker": 1,
          "book_life": 1, "investment_window": 1, "cash_buffer_months": 0,
          "used_unsold_months": 1}
FLOATS = ("capital_bonus", "depreciation", "investment_band", "max_capital_growth",
          "fire_sale_haircut")

BAD = (
    [(name, lo - 1) for name, lo in WHOLES.items()]
    + [(name, v) for name in (*WHOLES, "net_worth_floor") for v in (2.0, True)]
    + [("exit_rule", "oldest")]
    + [(name, NAN) for name in FLOATS]
    + [("depreciation", 1.0), ("fire_sale_haircut", 1.5), ("max_capital_growth", 0.0),
       ("max_capital_growth", float("inf")), ("capital_bonus", -0.1),
       ("capital_bonus", 1.5), ("investment_band", 1.0), ("depreciation", -0.01)]
    + [(b, v) for b in BOOLS for v in (0, "on", None)]
)


@pytest.mark.parametrize("name, value", BAD)
def test_bad_value_raises_naming_the_field(name, value):
    with pytest.raises(ValueError, match=name):
        CapitalConfig(**{name: value})


def test_edges_are_valid():
    CapitalConfig(dormancy_max=0, cash_buffer_months=0, net_worth_floor=-5, capital_bonus=0.0,
                  depreciation=0.0, investment_band=0.0, fire_sale_haircut=1.0,
                  max_capital_growth=None, exit_rule="net_worth")
    CapitalConfig(capital_bonus=1.0, fire_sale_haircut=0.0, max_capital_growth=3.0)


def test_defaults_pinned_to_the_report():
    c = CapitalConfig()
    assert (c.record_firms, c.monthly_production, c.smooth_firing, c.capital_enabled) == (
        False, False, False, False)
    assert c.return_gate is True
    assert (c.firing_window, c.exit_rule, c.dormancy_max, c.exit_patience,
            c.net_worth_floor) == (12, "last_worker", 6, 6, 0)
    assert (c.capital_bonus, c.capital_per_worker, c.depreciation, c.book_life) == (
        0.5, 25, 0.0094, 106)
    assert (c.investment_band, c.investment_window, c.max_capital_growth,
            c.cash_buffer_months) == (0.2, 12, 0.5, 3)
    assert (c.fire_sale_haircut, c.used_unsold_months) == (0.5, 12)
    assert EXIT_CAUSES == ("last_worker", "dissolved", "default", "bankrupt", "voluntary",
                           "dormant")


def test_is_default_and_records():
    assert CapitalConfig().is_default and not CapitalConfig().records
    on = CapitalConfig(record_firms=True)
    assert on.is_default and on.records
    for kw in (dict(monthly_production=True), dict(smooth_firing=True),
               dict(exit_rule="net_worth"), dict(capital_enabled=True)):
        c = CapitalConfig(**kw)
        assert not c.is_default and c.records
    # Parameters alone switch nothing on.
    assert CapitalConfig(capital_bonus=0.9, dormancy_max=0, return_gate=False).is_default


def _economy(capital, money=None, rule="output"):
    rng = np.random.default_rng(0)
    n_nodes = 1 if rule == "wright" else 3
    return Economy(EconomyConfig(n_agents=30, revenue_rule=rule),
                   build_graph(n_nodes, "random", rng), rng, money_config=money, capital=capital)


def test_economy_rejects_bad_capital():
    with pytest.raises(ValueError, match="capital"):
        _economy("on")
    with pytest.raises(ValueError, match="capital"):
        _economy(object())
    with pytest.raises(ValueError, match="capital"):
        _economy(CapitalConfig(smooth_firing=True), rule="wright")
    with pytest.raises(ValueError, match="capital"):
        _economy(CapitalConfig(capital_enabled=True),
                 money=MoneyConfig(price_response_enabled=True))
    # Allowed: the defaults anywhere, record_firms under Wright, capital with a bank.
    _economy(None)
    _economy(CapitalConfig(), rule="wright")
    _economy(CapitalConfig(record_firms=True), rule="wright")
    _economy(CapitalConfig(exit_rule="net_worth"))
    _economy(CapitalConfig(capital_enabled=True), money=MoneyConfig(bank_enabled=True))

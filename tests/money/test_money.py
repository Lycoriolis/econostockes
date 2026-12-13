import math
import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import (MoneyConfig, monthly_rate_ppb, accrue_interest, annuity_instalment,
    max_principal, default_probability, line_limit, risk_premium, lending_room, taylor_rate,
    wage_reset_growth, price_level)

NAN = float("nan")
BAD = [("bank_enabled", 1), ("price_response_enabled", "on"), ("firm_credit_enabled", None),
       ("hh_credit_enabled", 0), ("capital_ratio_min", 0.0), ("capital_ratio_min", NAN),
       ("capital_fragility", -0.1), ("bank_equity_init", 1.5), ("bank_payout", NAN),
       ("bank_owner", "bank"), ("firm_credit_cap", 0), ("firm_loan_term", 0),
       ("firm_loan_term", 1.5), ("firm_amortisation_months", 0), ("firm_amortisation_months", 2.5),
       ("firm_pd_target", 0.0), ("firm_pd_target", 0.5),
       ("firm_risk_aversion", NAN), ("firm_spread", -0.01), ("firm_risk_premium", 1),
       ("legal_cost", 1.2), ("hh_borrow_trigger", -1), ("hh_borrow_target", NAN),
       ("hh_debt_cap", math.inf), ("hh_dsti_cap", 1.1), ("hh_loan_term", 0), ("hh_spread", NAN),
       ("hh_chargeoff_months", 0), ("hh_credit_ban", -1), ("hh_credit_ban", True),
       ("price_index_months", 0), ("wage_reset_months", 0), ("wage_indexation", 1.1),
       ("wage_catchup", NAN), ("wage_slack_beta", -0.1), ("u_star", 1.5), ("wage_floor", "yes"),
       ("new_firm_wage_index", "two"), ("index_thresholds", None), ("policy_rate_rule", "auto"),
       ("policy_rate", NAN), ("inflation_target", -0.01), ("taylor_gamma_pi", NAN),
       ("taylor_gamma_u", -1), ("rate_smoothing", 1.5), ("issuance_rate", NAN),
       ("issuance_target", "banks"), ("issuance_path", (1, 2.5)), ("issuance_path", (True,)),
       ("issuance_path", [1, 2])]

@pytest.mark.parametrize("name,value", BAD)
def test_bad_value_raises_naming_the_field(name, value):
    with pytest.raises(ValueError, match=name):
        MoneyConfig(**{name: value})

def test_rate_and_path_together_raise():
    with pytest.raises(ValueError, match="issuance_path"):
        MoneyConfig(issuance_rate=0.01, issuance_path=(5,))

def test_defaults_are_off_and_pinned():
    c = MoneyConfig()
    assert c.is_default and not c.credit_on
    assert (c.capital_ratio_min, c.bank_payout, c.firm_credit_cap, c.hh_debt_cap, c.hh_loan_term,
            c.wage_indexation, c.rate_smoothing) == (0.08, 0.6, 1.5, 3.0, 24, 0.6, 0.9)
    assert not MoneyConfig(price_response_enabled=True).is_default
    assert not MoneyConfig(issuance_path=(0,)).is_default
    assert MoneyConfig(firm_credit_cap=4.0, policy_rate_rule="fixed").is_default

def test_accrual_in_milli_coins():
    r = monthly_rate_ppb(0.12)
    assert r == 10_000_000
    assert accrue_interest(100, r, 0) == (1, 0)
    coins, milli = accrue_interest(50, r, 0)
    assert (coins, milli) == (0, 500) and accrue_interest(50, r, milli) == (1, 0)

def test_annuity():
    r = monthly_rate_ppb(0.12)
    assert annuity_instalment(150, r, 24) == 8 and annuity_instalment(90, r, 24) == 5
    assert annuity_instalment(100, 0, 24) == 5 and annuity_instalment(0, r, 24) == 0
    assert max_principal(8, r, 24) == 169 and max_principal(20, r, 24) == 424
    assert max_principal(2, r, 24) == 42 and max_principal(0, r, 24) == 0


def test_max_principal_with_a_cap_is_the_least_of_the_two():
    r = monthly_rate_ppb(0.12)
    for budget in (0, 1, 2, 8, 20, 333):
        for cap in (0, 1, 41, 42, 43, 169, 170, 10**6):
            assert max_principal(budget, r, 24, cap) == min(max_principal(budget, r, 24), cap)
    assert max_principal(5, 0, 24, 200) == 120 and max_principal(5, 0, 24, 100) == 100

def test_cash_flow_test():
    assert default_probability(10.0, 0.0, 3.92) == 0.0
    assert default_probability(3.92 * 50, 50.0, 3.92) == pytest.approx(0.5)
    assert default_probability(1e6, 1.0, 3.92) < 1e-9
    assert default_probability(-1e6, 1.0, 3.92) == pytest.approx(1.0)
    r = monthly_rate_ppb(0.04)
    assert line_limit(400, 1000, r, MoneyConfig()) == 489
    assert line_limit(400, 1000, r, MoneyConfig(firm_amortisation_months=1)) == 42
    assert line_limit(100, 100, r, MoneyConfig(firm_risk_aversion=0.5, firm_loan_term=12)) == 150
    assert line_limit(0, 1000, r, MoneyConfig()) == 0
    assert risk_premium(0.004) == pytest.approx(12 * 0.004 / 0.996)

def test_lending_room():
    c = MoneyConfig()
    assert lending_room(80, 0, 0.0, c) == 1000 and lending_room(80, 0, 0.5, c) == 666
    assert lending_room(80, 1000, 0.0, c) == 0 and lending_room(0, 0, 0.0, c) == 0
    assert lending_room(-5, 0, 0.0, c) == 0

def test_taylor_rule():
    c = MoneyConfig()
    assert taylor_rate(0.02, 0.02, 0.25, c) == pytest.approx(0.02)
    assert taylor_rate(0.02, 0.04, 0.25, c) == pytest.approx(0.9 * 0.02 + 0.1 * 0.042)
    assert taylor_rate(0.0, -0.5, 0.25, c) == 0.0

def test_wage_reset_growth():
    c = MoneyConfig()
    assert wage_reset_growth(0.10, 0.0, 0.25, c) == pytest.approx(0.06)
    assert wage_reset_growth(0.10, 0.05, 0.25, c) == pytest.approx(0.08)
    assert wage_reset_growth(0.0, -0.2, 0.35, c) == pytest.approx(-0.03)

def test_price_level():
    assert price_level(np.array([2.0, 4.0, NAN]), np.array([10, 5, 0])) == pytest.approx(3.0)
    assert math.isnan(price_level(np.array([NAN, NAN]), np.array([0, 0])))

def test_economy_rejects_bad_money_config():
    def make(mc, **kw):
        rng = np.random.default_rng(0)
        k = kw.pop("k", 4)
        return Economy(EconomyConfig(n_agents=100, **kw), build_graph(k, "random", rng), rng,
                       money_config=mc)
    with pytest.raises(ValueError, match="money_config"):
        make("x")
    with pytest.raises(ValueError, match="wright"):
        make(MoneyConfig(bank_enabled=True), revenue_rule="wright", k=1)
    assert make(MoneyConfig(firm_credit_cap=4.0), revenue_rule="wright", k=1).money_config

"""Validation and defaults of the causal-credit switches."""

import pytest
from econostockes.economy import EconomyConfig
from econostockes.money import MoneyConfig

NAN = float("nan")
BOOLS = ("hh_reserve_instalments", "smooth_underwriting", "hh_smoothing_trigger",
         "cash_interest_income", "payout_above_target",
         "self_employed_underwriting")


@pytest.mark.parametrize(
    "cls, name, value",
    [
        (EconomyConfig, "monthly_payroll", 1),
        (EconomyConfig, "owner_keeps_payroll", "on"),
        (MoneyConfig, "hh_reserve_instalments", 0),
        (MoneyConfig, "smooth_underwriting", None),
        (MoneyConfig, "hh_smoothing_trigger", 1),
        (MoneyConfig, "cash_interest_income", "yes"),
        (MoneyConfig, "payout_above_target", 0),
        (MoneyConfig, "underwriting_months", 0),
        (MoneyConfig, "underwriting_months", 2.5),
        (MoneyConfig, "underwriting_months", True),
        (MoneyConfig, "capital_target_ratio", 0.0),
        (MoneyConfig, "capital_target_ratio", NAN),
        (MoneyConfig, "invest_share", 1.5),
        (MoneyConfig, "invest_share", NAN),
        (MoneyConfig, "bank_failure", "rescue"),
    ],
)
def test_bad_value_raises_naming_the_field(cls, name, value):
    with pytest.raises(ValueError, match=name):
        cls(**{name: value})


def test_bankrupt_needs_private_owners():
    with pytest.raises(ValueError, match="bank_failure"):
        MoneyConfig(bank_failure="bankrupt", bank_owner="treasury")


def test_defaults_off_and_pinned():
    m = MoneyConfig()
    assert not any(getattr(m, k) for k in BOOLS)
    assert m.bank_failure == "recapitalise"
    assert (m.underwriting_months, m.capital_target_ratio, m.invest_share) == (12, 0.18, 0.2)
    e = EconomyConfig()
    assert e.monthly_payroll is False and e.owner_keeps_payroll is False
    assert MoneyConfig(**{k: True for k in BOOLS}, bank_failure="bankrupt").is_default


def test_self_employed_underwriting_needs_windows():
    on = dict(self_employed_underwriting=True)
    for bad in (dict(), dict(hh_credit_enabled=False, smooth_underwriting=True)):
        with pytest.raises(ValueError, match="self_employed_underwriting"):
            MoneyConfig(**on, **bad)
    MoneyConfig(**on, smooth_underwriting=True)
    MoneyConfig(**on, hh_smoothing_trigger=True)

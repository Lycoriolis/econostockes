from fractions import Fraction

import numpy as np
import pytest
from econostockes.policy import (PolicyConfig, income_tax, wealth_tax, estate_tax,
                                 welfare_share, N_TAXES)

def test_default_policy_is_inactive():
    assert not PolicyConfig().is_active
    assert PolicyConfig(wealth_tax_rate=0.01).is_active
    assert PolicyConfig(death_rate=0.001).is_active
    assert N_TAXES == 4

def test_income_tax_on():
    assert not PolicyConfig().income_tax_on
    assert not PolicyConfig(wealth_tax_rate=0.01, death_rate=0.1).income_tax_on
    assert PolicyConfig(income_tax_rate=0.1).income_tax_on
    # a zero low band with a positive high band still taxes incomes above the threshold
    assert PolicyConfig(income_tax_high_rate=0.5, income_tax_threshold=100).income_tax_on
    assert not PolicyConfig(income_tax_high_rate=0.0, income_tax_threshold=100).income_tax_on

def test_flat_income_tax_rounds_down():
    p = PolicyConfig(income_tax_rate=0.25)
    assert [income_tax(x, p) for x in (0, 3, 4, 90, 1000)] == [0, 0, 1, 22, 250]
    assert income_tax(-5, p) == 0

def test_two_band_income_tax():
    p = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.5, income_tax_threshold=100)
    assert income_tax(100, p) == 10
    assert income_tax(300, p) == 110
    assert income_tax(50, p) == 5

def test_wealth_tax_with_exemption():
    p = PolicyConfig(wealth_tax_rate=0.02, wealth_tax_exemption=100)
    out = wealth_tax(np.array([0, 100, 149, 150, 10_100], dtype=np.int64), p)
    assert out.dtype == np.int64 and out.tolist() == [0, 0, 0, 1, 200]

def test_estate_tax():
    assert estate_tax(999, PolicyConfig(estate_tax_rate=0.5)) == 499
    assert estate_tax(999, PolicyConfig(estate_tax_rate=1.0)) == 999
    assert estate_tax(999, PolicyConfig()) == 0

def test_welfare_share():
    assert welfare_share(103, 10) == (10, 3)
    assert welfare_share(7, 10) == (0, 7)
    assert welfare_share(50, 0) == (0, 50)

@pytest.mark.parametrize("kwargs,name", [
    (dict(income_tax_rate=1.5), "income_tax_rate"),
    (dict(income_tax_rate=float("nan")), "income_tax_rate"),
    (dict(income_tax_high_rate=0.5), "income_tax_threshold"),
    (dict(income_tax_threshold=100), "income_tax_high_rate"),
    (dict(wealth_tax_rate=-0.1), "wealth_tax_rate"),
    (dict(wealth_tax_exemption=-1), "wealth_tax_exemption"),
    (dict(welfare_target="poor"), "welfare_target"),
    (dict(death_rate=2.0), "death_rate"),
    (dict(estate_tax_rate=1.1), "estate_tax_rate"),
])
def test_bad_policy_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        PolicyConfig(**kwargs)


@pytest.mark.parametrize("rate", [0.29, 0.57])
def test_taxes_are_exact_when_the_float_product_falls_short(rate):
    expected = int(rate * 100 + 0.5)
    assert income_tax(100, PolicyConfig(income_tax_rate=rate)) == expected
    assert wealth_tax(np.array([100], dtype=np.int64), PolicyConfig(wealth_tax_rate=rate)).tolist() == [expected]
    assert estate_tax(100, PolicyConfig(estate_tax_rate=rate)) == expected
    two_band = PolicyConfig(income_tax_rate=rate, income_tax_high_rate=rate, income_tax_threshold=50)
    assert income_tax(100, two_band) == expected


def test_taxes_match_exact_fraction_reference():
    amounts = list(range(0, 1001, 7)) + [100, 200, 300, 1000]
    money = np.array(amounts, dtype=np.int64)
    for hundredths in range(1, 100):
        rate = hundredths / 100
        exact = Fraction(hundredths, 100)
        flat = PolicyConfig(income_tax_rate=rate, wealth_tax_rate=rate, estate_tax_rate=rate)
        assert [income_tax(x, flat) for x in amounts] == [int(exact * x) for x in amounts]
        assert [estate_tax(x, flat) for x in amounts] == [int(exact * x) for x in amounts]
        assert wealth_tax(money, flat).tolist() == [int(exact * x) for x in amounts]
        high = Fraction((hundredths * 7) % 100 + 1, 100)
        band = PolicyConfig(income_tax_rate=rate, income_tax_high_rate=float(high),
                            income_tax_threshold=250)
        assert [income_tax(x, band) for x in amounts] == [
            int(exact * min(x, 250) + high * max(x - 250, 0)) for x in amounts]

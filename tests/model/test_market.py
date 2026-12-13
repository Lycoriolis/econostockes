import pytest
from econostockes.market import clear_market

def test_price_and_proportional_revenue():
    price, rev = clear_market(100, {7: 30, 9: 10})
    assert price == pytest.approx(2.5) and rev == {7: 75, 9: 25}

def test_remainder_goes_to_largest_seller():
    price, rev = clear_market(10, {1: 1, 2: 1, 3: 1})
    assert sum(rev.values()) == 10 and rev == {1: 4, 2: 3, 3: 3}

def test_no_spending():
    assert clear_market(0, {1: 5}) == (None, {1: 0})

def test_no_goods():
    assert clear_market(50, {}) == (None, {})

@pytest.mark.parametrize("spent,goods", [(-1, {1: 1}), (5, {1: -2})])
def test_negative_inputs_raise(spent, goods):
    with pytest.raises(ValueError):
        clear_market(spent, goods)

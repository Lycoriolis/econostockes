import numpy as np
import pytest
from econostockes.metrics import gini, top_share, hill_exponent, rank_mobility

def test_gini_equal_is_zero():
    assert gini(np.ones(4)) == pytest.approx(0.0)

def test_gini_one_owner():
    assert gini(np.array([0.0, 0.0, 0.0, 1.0])) == pytest.approx(0.75)

def test_gini_exponential_is_half():
    w = np.random.default_rng(0).exponential(1.0, 200_000)
    assert gini(w) == pytest.approx(0.5, abs=0.01)

def test_top_share():
    assert top_share(np.array([1.0, 1.0, 1.0, 5.0]), 0.25) == pytest.approx(5 / 8)

def test_hill_recovers_pareto_exponent():
    w = np.random.default_rng(0).pareto(2.0, 100_000) + 1.0
    assert hill_exponent(w, tail_fraction=0.1) == pytest.approx(2.0, abs=0.1)

def test_rank_mobility_extremes():
    a = np.array([1.0, 2.0, 3.0, 4.0])
    assert rank_mobility(a, a) == pytest.approx(0.0)
    assert rank_mobility(a, a[::-1]) == pytest.approx(2.0)

@pytest.mark.parametrize("fn", [gini, lambda w: top_share(w, 0.1), hill_exponent])
def test_all_zero_wealth_raises(fn):
    with pytest.raises(ValueError, match="wealth"):
        fn(np.zeros(10))

def test_bad_fraction_raises():
    with pytest.raises(ValueError, match="fraction"):
        top_share(np.ones(10), 1.5)

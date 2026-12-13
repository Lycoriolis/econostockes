import numpy as np
import pytest

from econostockes.pairing import random_pairs, validate_wealth


def test_pairs_are_disjoint_and_cover_even_n():
    i, j = random_pairs(10, np.random.default_rng(0))
    assert len(i) == len(j) == 5
    assert sorted(np.concatenate([i, j])) == list(range(10))


def test_odd_n_leaves_one_out():
    i, j = random_pairs(7, np.random.default_rng(0))
    assert len(i) == len(j) == 3
    assert len(set(np.concatenate([i, j]))) == 6


def test_same_seed_same_pairs():
    a = random_pairs(100, np.random.default_rng(42))
    b = random_pairs(100, np.random.default_rng(42))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])


def test_negative_n_rejected():
    with pytest.raises(ValueError, match="n"):
        random_pairs(-1, np.random.default_rng(0))


@pytest.mark.parametrize(
    "bad",
    [np.array([]), np.array([1.0]), np.array([1.0, -0.1]), np.zeros(5), np.array([1.0, np.nan])],
)
def test_validate_wealth_rejects(bad):
    with pytest.raises(ValueError, match="wealth"):
        validate_wealth(bad)


def test_validate_wealth_accepts_valid():
    assert validate_wealth(np.array([0.0, 1.0])) is None

"""The pure rules of firm types, learning and customer capital (survival plan B, Task 1)."""

import math
from fractions import Fraction

import numpy as np
import pytest
from econostockes.firm_learning import (
    appeal,
    drift_var,
    kalman_step,
    outside_option,
    type_step,
    walk_in_months,
    weighted_shares,
)
from econostockes.market import clear_market


def test_type_step_stationary():
    rng = np.random.default_rng(0)
    rho, sd = 0.995, 0.25
    x = rng.normal(0.0, sd, 10_000)
    for _ in range(200):
        x = rho * x + sd * math.sqrt(1 - rho * rho) * rng.normal(size=x.size)
    assert abs(float(x.std()) - sd) < 0.01
    assert type_step(1.0, 0.5, 0.25, 0.0) == 0.5
    assert type_step(0.0, 0.5, 0.25, 1.0) == pytest.approx(0.25 * math.sqrt(0.75))


def test_kalman_step():
    assert kalman_step(0.0, 1.0, 2.0, 1.0, 0.0) == (1.0, 0.5)
    mean, var = kalman_step(0.0, 1.0, 2.0, 1.0, 1.0)  # predict var 2, gain 2/3
    assert mean == pytest.approx(4 / 3) and var == pytest.approx(2 / 3)


def test_drift_var():
    assert drift_var(0.25, 0.995) == pytest.approx(0.000623, abs=1e-6)
    assert drift_var(0.25, 1.0) == 0.0


def test_outside_option():
    assert outside_option(0.35, 50, 0.1) == pytest.approx(29.25)


def test_walk_in_months():
    b = walk_in_months(0.0174, 0.92, 0.41)
    assert b == pytest.approx(34.5, abs=0.05)
    k = (1 - 0.0174) / 0.0174
    assert (b / (k + b)) ** 0.92 == pytest.approx(0.41)


def test_appeal_equal_firms():
    assert appeal(1.3, 5.0, 5.0, 2.0, 34.5, 0.92) == pytest.approx(1.3)
    assert appeal(1.3, 5.0, 8.0, 0.0, 34.5, 0.92) == 1.3
    assert appeal(1.0, 0.0, 10.0, 1.0, 34.5, 0.92) < 1.0 < appeal(1.0, 20.0, 10.0, 1.0, 34.5, 0.92)


def test_weighted_shares_equal_weight_per_unit_is_largest_remainder():
    units = {0: 3, 1: 3, 2: 1}
    shares = weighted_shares(1000, {k: float(u) for k, u in units.items()})
    assert shares == {0: 429, 1: 428, 2: 143}  # exact: 428.57, 428.57, 142.86
    assert sum(shares.values()) == 1000
    _, revenue = clear_market(1000, units)
    assert all(abs(shares[k] - revenue[k]) <= 1 for k in units)


def test_weighted_shares_sum():
    rng = np.random.default_rng(1)
    for _ in range(300):
        n = int(rng.integers(1, 9))
        weights = {int(k): float(w) for k, w in enumerate(rng.random(n) * 10)}
        spent = int(rng.integers(0, 10**7))
        shares = weighted_shares(spent, weights)
        assert sum(shares.values()) == spent
        assert set(shares) == set(weights) and all(v >= 0 for v in shares.values())


def _shares_by_fractions(spent, weights):
    """The definition, in `Fraction`s: what `weighted_shares` must equal exactly."""
    fw = {k: Fraction(w) for k, w in weights.items()}
    total = sum(fw.values())
    exact = {k: spent * w / total for k, w in fw.items()}
    shares = {k: math.floor(x) for k, x in exact.items()}
    leftover = spent - sum(shares.values())
    order = sorted(weights, key=lambda k: (-(exact[k] - shares[k]), -weights[k], k))
    for k in order[:leftover]:
        shares[k] += 1
    return shares


def test_weighted_shares_equal_the_rational_definition(trials=600):
    rng = np.random.default_rng(2)
    pools = (
        lambda n: rng.random(n) * 100,  # ordinary weights
        lambda n: rng.integers(0, 4, n).astype(float),  # many ties and zeros
        lambda n: rng.choice([5e-324, 1e-300, 1.0, 1e300], n),  # far-apart magnitudes
        lambda n: np.exp(rng.normal(0, 0.25, n)) * rng.integers(1, 30, n),  # units x appeal
    )
    for trial in range(trials):
        n = int(rng.integers(1, 60))
        values = pools[trial % len(pools)](n)
        weights = {int(k): float(w) for k, w in zip(rng.permutation(1000)[:n], values)}
        if not any(weights.values()):
            continue
        spent = int(rng.integers(0, 10**7)) if trial % 3 else int(rng.integers(0, 10**18))
        got = weighted_shares(spent, weights)
        want = _shares_by_fractions(spent, weights)
        assert got == want and list(got) == list(want)  # the same shares in the same order


def test_weighted_shares_ties_and_edges():
    # Equal remainders: the larger weight first, then the lower key.
    assert weighted_shares(1, {5: 1.0, 2: 1.0, 9: 1.0}) == {5: 0, 2: 1, 9: 0}
    assert weighted_shares(1, {0: 1.0, 1: 1.0}) == {0: 1, 1: 0}
    assert weighted_shares(0, {0: 1.0, 1: 2.0}) == {0: 0, 1: 0}
    assert weighted_shares(7, {3: 2.0}) == {3: 7}
    assert weighted_shares(0, {}) == {}
    assert weighted_shares(10, {0: 0.0, 1: 4.0}) == {0: 0, 1: 10}
    with pytest.raises(ValueError):
        weighted_shares(5, {})
    with pytest.raises(ValueError):
        weighted_shares(5, {0: 0.0, 1: 0.0})

import numpy as np
import pytest

from econostockes.transport import aim_rate, pilot_choice, published_return


def test_published_return_sums_and_mean():
    rev = np.array([[3.0, 0.0], [5.0, 4.0], [4.0, 4.0]])
    wag = np.array([[2.0, 0.0], [2.0, 2.0], [4.0, 2.0]])
    s = published_return(rev, wag, 2, "sums")
    assert np.isnan(s[0]).all()
    assert s[1] == pytest.approx([(8 - 4) / 4, (4 - 2) / 2])
    m = published_return(rev, wag, 2, "mean")
    assert m[1] == pytest.approx([(0.5 + 1.5) / 2, 1.0])   # market 1: only the month with wages
    assert m[2] == pytest.approx([(1.5 + 0.0) / 2, (1.0 + 1.0) / 2])


def test_published_return_rejects_unknown_estimator():
    with pytest.raises(ValueError):
        published_return(np.ones((3, 2)), np.ones((3, 2)), 2, "median")


def test_aim_rate_counts_missing_as_miss():
    r_hat = np.array([[1.0, 2.0, np.nan]])          # one month, three markets
    dial = np.array([1.0, 1.2, 1.4])
    edges = np.array([[0, 1], [1, 2]])
    assert aim_rate(r_hat, dial, edges, slice(0, 1), steepest_half=False) == 0.5


def test_aim_rate_steepest_half_and_ties():
    r_hat = np.array([[1.0, 1.0, 3.0, 0.0]])
    dial = np.array([1.0, 1.1, 1.5, 1.0])
    edges = np.array([[0, 1], [1, 2], [2, 3], [3, 0]])   # |dA| .1 .4 .5 0
    assert aim_rate(r_hat, dial, edges, slice(0, 1)) == 1.0          # edges (1,2), (2,3)
    assert aim_rate(r_hat, dial, edges, slice(0, 1), steepest_half=False) == 0.5  # tie (0,1) and flat (3,0) miss


def test_pilot_choice_rule():
    assert pilot_choice({(3, "sums"): .55, (3, "mean"): .52, (12, "sums"): .61,
                         (12, "mean"): .64, (36, "sums"): .9, (36, "mean"): .9}) == (12, "mean")
    assert pilot_choice({(3, "sums"): .6, (3, "mean"): .6}) == (3, "sums")
    assert pilot_choice({(3, "sums"): .5, (36, "mean"): .59}) is None

"""Trailing means over the months available (causal-credit spec 4.4)."""

import numpy as np
import pytest

from econostockes.window import Trailing, ring_sum


def test_means_over_the_available_months():
    t = Trailing(3, 1)
    for v in (1, 2, 3, 4, 5):
        t.push(np.array([v]))
    assert t.mean(np.array([9])).tolist() == [4]
    assert t.mean(np.array([1])).tolist() == [5]
    assert t.mean(np.array([0])).tolist() == [0]
    assert t.mean_with(np.array([10]), np.array([9])).tolist() == [6]
    assert t.mean_with(np.array([10]), np.array([0])).tolist() == [10]


def test_per_index_and_fewer_rows_than_months():
    t = Trailing(12, 3)
    assert t.mean(np.array([5, 0, 1])).tolist() == [0, 0, 0]
    assert t.mean_with(np.array([7, 8, 9]), np.array([5, 0, 1])).tolist() == [7, 8, 9]
    t.push(np.array([10, 20, 30]))
    t.push(np.array([20, 40, 61]))
    assert t.mean(np.array([5, 1, 2])).tolist() == [15, 40, 45]
    assert t.mean(np.array([5, 1, 2])).dtype == np.int64


def test_push_stores_a_copy():
    t = Trailing(2, 1)
    v = np.array([4])
    t.push(v)
    v[0] = 100
    assert t.mean(np.array([1])).tolist() == [4]


def test_invalid_arguments_raise():
    with pytest.raises(ValueError, match="months"):
        Trailing(0, 1)
    with pytest.raises(ValueError, match="values"):
        Trailing(3, 2).push(np.array([1, 2, 3]))


def test_full_window_counts_missing_months_as_zero():
    t = Trailing(3, 1)
    for v in (1, 2, 3, 4, 5):
        t.push(np.array([v]))
    assert t.mean(np.array([9]), full=True).tolist() == [4]
    assert t.mean(np.array([1]), full=True).tolist() == [5 // 3]
    assert t.mean(np.array([0]), full=True).tolist() == [0]
    assert t.mean_with(np.array([10]), np.array([9]), full=True).tolist() == [6]
    assert t.mean_with(np.array([10]), np.array([0]), full=True).tolist() == [10 // 3]
    young = Trailing(12, 2)
    young.push(np.array([120, 0]))
    assert young.mean(np.array([5, 5]), full=True).tolist() == [10, 0]


def test_sum_at_is_the_sum_of_the_last_rows_in_every_ring_state():
    # against the definition: the rows at ring positions next - 1, next - 2, ..., k of them
    rng = np.random.default_rng(0)
    for months in (1, 2, 5, 12):
        t = Trailing(months, 3)
        for _ in range(3 * months + 2):
            for i in range(3):
                for available in range(-1, months + 3):
                    k = min(max(available, 0), months, t._count)
                    rows = (t._next - 1 - np.arange(k)) % months
                    want = (int(t._rows[rows, i].sum()), k)
                    assert t.sum_at(i, available) == want
                    assert want == tuple(int(x[i]) for x in t.sums(np.full(3, available)))
            t.push(rng.integers(-10**12, 10**12, size=3))
    assert type(t.sum_at(0, 3)[0]) is int


def test_ring_sum_one_stretch_or_two():
    column = np.array([1, 2, 4, 8, 16])
    assert ring_sum(column, 4, 3) == 2 + 4 + 8  # no wrap
    assert ring_sum(column, 1, 3) == 1 + 16 + 8  # wraps
    assert ring_sum(column, 0, 5) == 31 and ring_sum(column, 3, 5) == 31  # the whole ring
    assert ring_sum(column, 2, 0) == 0

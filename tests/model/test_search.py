import numpy as np
import pytest
from econostockes.search import latin_hypercube, dominates, frontier, sensitivity

def test_latin_hypercube_covers_every_stratum():
    s = latin_hypercube(10, {"a": (0.0, 1.0), "b": (2.0, 4.0)}, np.random.default_rng(0))
    assert set(s) == {"a", "b"} and s["a"].shape == (10,)
    assert sorted(np.floor(s["a"] * 10).astype(int)) == list(range(10))
    assert sorted(np.floor((s["b"] - 2) / 0.2).astype(int)) == list(range(10))

def test_latin_hypercube_is_reproducible():
    a = latin_hypercube(5, {"x": (0, 1)}, np.random.default_rng(3))
    b = latin_hypercube(5, {"x": (0, 1)}, np.random.default_rng(3))
    assert np.array_equal(a["x"], b["x"])

def test_dominates_with_noise():
    z = np.zeros(2)
    assert dominates(np.array([1.0, 1.0]), z, np.array([0.0, 1.0]), z)
    assert not dominates(np.array([1.0, 1.0]), z, np.array([1.0, 1.0]), z)
    assert not dominates(np.array([1.1, 1.0]), np.array([0.2, 0.0]),
                         np.array([1.0, 1.0]), np.array([0.2, 0.0]))     # within noise
    assert not dominates(np.array([2.0, 0.0]), z, np.array([0.0, 2.0]), z)
    assert not dominates(np.array([np.nan, 5.0]), z, np.array([0.0, 0.0]), z)

def test_frontier():
    means = np.array([[3, 1], [1, 3], [2, 2], [1, 1], [0.5, 0.5]], dtype=float)
    assert frontier(means, np.zeros_like(means)).tolist() == [0, 1, 2]

def test_frontier_keeps_ties_within_noise():
    means = np.array([[1.0, 1.0], [1.05, 1.0]])
    sds = np.full_like(means, 0.1)
    assert frontier(means, sds).tolist() == [0, 1]

def test_frontier_excludes_nan_rows_and_they_dominate_nothing():
    means = np.array([[np.nan, 9.0], [1.0, 1.0], [0.0, 0.0]])
    assert frontier(means, np.zeros_like(means)).tolist() == [1]

def test_sensitivity_finds_the_dial_that_matters():
    rng = np.random.default_rng(0)
    a, b = rng.uniform(size=300), rng.uniform(size=300)
    y = 3 * a + 0.05 * rng.normal(size=300)
    out = sensitivity({"a": a, "b": b, "c": np.full(300, 0.5)}, y)
    assert out["a"]["spearman"] > 0.95 and abs(out["b"]["spearman"]) < 0.15
    assert abs(out["a"]["src"]) > 10 * abs(out["b"]["src"])
    assert out["c"]["usable"] is False and np.isnan(out["c"]["src"])

def test_sensitivity_handles_nan_and_constant_objective_quietly():
    a = np.arange(6.0)
    out = sensitivity({"a": a, "n": np.full(6, np.nan)}, np.full(6, 2.0))
    assert np.isnan(out["a"]["src"]) and np.isnan(out["n"]["spearman"])
    assert out["n"]["usable"] is False

@pytest.mark.parametrize("kwargs,name", [
    (dict(n=0, bounds={"a": (0, 1)}), "n"),
    (dict(n=5, bounds={"a": (1, 0)}), "bounds"),
    (dict(n=5, bounds={"a": (0, float("nan"))}), "bounds"),
])
def test_bad_latin_hypercube_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        latin_hypercube(rng=np.random.default_rng(0), **kwargs)

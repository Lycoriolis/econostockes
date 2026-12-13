import numpy as np
import pytest
from econostockes.explain import standardise_within, explain

def data(n=400, seed=0):
    rng = np.random.default_rng(seed)
    a, b = rng.normal(size=n), rng.normal(size=n)
    return a, b, 2 * a + 0.1 * rng.normal(size=n)

def test_standardise_within():
    v = np.array([1.0, 3.0, 10.0, 20.0, 5.0, 5.0])
    g = np.array([0, 0, 1, 1, 2, 2])
    out = standardise_within(v, g)
    assert out[:4] == pytest.approx([-1, 1, -1, 1]) and np.isnan(out[4:]).all()

def test_finds_the_covariate_that_matters():
    a, b, y = data()
    r = explain(y, {"a": a, "b": b})
    assert r["n"] == 400 and r["unusable"] == []
    assert r["r2_each"]["a"] > 0.95 and r["r2_each"]["b"] < 0.05
    assert r["spearman"]["a"] > 0.95 and abs(r["spearman"]["b"]) < 0.15
    assert r["r2_all"] >= r["r2_each"]["a"]
    assert r["coefficients"]["a"] > 10 * abs(r["coefficients"]["b"])

def test_sign_of_the_relationship():
    a, b, y = data()
    r = explain(-y, {"a": a})
    assert r["spearman"]["a"] < -0.95 and r["coefficients"]["a"] < 0

def test_constant_covariate_is_unusable_not_fatal():
    a, b, y = data()
    r = explain(y, {"a": a, "degree": np.full(400, 2.0)})
    assert r["unusable"] == ["degree"] and np.isnan(r["r2_each"]["degree"])
    assert r["r2_all"] == pytest.approx(r["r2_each"]["a"])

def test_rows_with_nan_are_dropped():
    a, b, y = data()
    a = a.copy(); a[:50] = np.nan
    assert explain(y, {"a": a, "b": b})["n"] == 350

def test_all_nan_covariate_does_not_drop_every_row():
    a, b, y = data()
    r = explain(y, {"a": a, "price": np.full(400, np.nan)})
    assert r["n"] == 400 and r["unusable"] == ["price"]

def test_too_few_rows_raises():
    with pytest.raises(ValueError, match="target"):
        explain(np.array([1.0, 2.0]), {"a": np.array([1.0, 2.0]), "b": np.array([0.0, 1.0])})

def test_length_mismatch_raises():
    with pytest.raises(ValueError, match="a"):
        explain(np.zeros(5), {"a": np.zeros(4)})

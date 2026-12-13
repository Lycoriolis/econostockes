import numpy as np
import pytest
from econostockes.yardsale import simulate_yardsale
from econostockes.metrics import gini, top_share

N, SWEEPS = 500, 20_000

def test_conserves_wealth_and_stays_non_negative():
    r = simulate_yardsale(np.ones(501), 200, np.random.default_rng(0), chi=0.1, zeta=0.05)
    assert r.wealth.sum() == pytest.approx(501.0)
    assert (r.wealth >= 0).all()

@pytest.mark.slow
def test_no_policy_condenses():
    r = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0))
    assert gini(r.wealth) > 0.9

@pytest.mark.slow
def test_redistribution_alone_prevents_condensation():
    free = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0))
    taxed = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0), chi=0.1)
    assert gini(taxed.wealth) < gini(free.wealth) - 0.05
    assert top_share(taxed.wealth, 1 / N) < top_share(free.wealth, 1 / N) / 2

@pytest.mark.slow
def test_supercritical_has_oligarch_and_subcritical_does_not():
    # At these settings the bias is clipped, so this is a qualitative check only; the
    # quantitative 1 - chi/zeta prediction is measured in experiments/wealth/baselines.py.
    sub = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0), chi=0.1, zeta=0.05)
    sup = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0), chi=0.05, zeta=0.1)
    assert top_share(sup.wealth, 1 / N) > 0.2
    assert top_share(sub.wealth, 1 / N) < top_share(sup.wealth, 1 / N) / 2

def test_clipping_is_counted():
    w0 = np.ones(100); w0[0] = 10_000.0
    r = simulate_yardsale(w0, 5, np.random.default_rng(0), zeta=1.0)
    assert r.clipped_trades > 0

@pytest.mark.parametrize("kwargs", [dict(dt=0.0), dict(gamma=-1.0), dict(chi=-0.1), dict(zeta=-0.1)])
def test_bad_parameters_raise(kwargs):
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        simulate_yardsale(np.ones(10), 1, np.random.default_rng(0), **kwargs)

# Checks for the package-wide constraints, beyond the brief's tests.

def test_input_not_modified_and_seed_reproducible():
    w0 = np.ones(100)
    a = simulate_yardsale(w0, 50, np.random.default_rng(1), chi=0.1, zeta=0.05)
    b = simulate_yardsale(w0, 50, np.random.default_rng(1), chi=0.1, zeta=0.05)
    assert np.array_equal(w0, np.ones(100))
    assert np.array_equal(a.wealth, b.wealth)
    assert a.clipped_trades == b.clipped_trades

def test_no_clipping_in_ordinary_runs():
    r = simulate_yardsale(np.ones(100), 50, np.random.default_rng(0), chi=0.05, zeta=0.1)
    assert r.clipped_trades == 0

@pytest.mark.parametrize("kwargs", [
    dict(dt=float("nan")), dict(gamma=0.0), dict(gamma=float("nan")),
    dict(chi=float("nan")), dict(zeta=float("nan")), dict(n_sweeps=-1),
    dict(gamma=200.0), dict(chi=200.0),
])
def test_more_bad_parameters_raise(kwargs):
    args = dict(n_sweeps=1, dt=0.01, gamma=1.0, chi=0.0, zeta=0.0) | kwargs
    n_sweeps = args.pop("n_sweeps")
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        simulate_yardsale(np.ones(10), n_sweeps, np.random.default_rng(0), **args)

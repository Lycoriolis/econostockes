import numpy as np
import pytest
from scipy import stats

from econostockes.bouchaud_mezard import simulate_bouchaud_mezard


def test_mean_stays_one_and_positive():
    w = simulate_bouchaud_mezard(np.ones(1000), 2.0, 1.0, 1e-3, 500, np.random.default_rng(0))
    assert w.mean() == pytest.approx(1.0)
    assert (w > 0).all()


@pytest.mark.slow
def test_stationary_distribution_is_inverse_gamma():
    J, sigma = 2.0, 1.0
    mu = 1 + J / sigma**2  # 3.0
    w = simulate_bouchaud_mezard(np.ones(20_000), J, sigma, 1e-3, 10_000, np.random.default_rng(0))
    ks = stats.kstest(w, stats.invgamma(a=mu, scale=mu - 1).cdf).statistic
    print(f"KS statistic: {ks:.5f}")
    assert ks < 0.03


@pytest.mark.parametrize("kwargs", [dict(exchange_rate=-1.0), dict(sigma=-1.0), dict(dt=0.0)])
def test_bad_parameters_raise(kwargs):
    args = dict(exchange_rate=1.0, sigma=1.0, dt=1e-3)
    args.update(kwargs)
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        simulate_bouchaud_mezard(np.ones(10), n_steps=1, rng=np.random.default_rng(0), **args)


def test_input_unmodified_and_seed_reproducible():
    w0 = np.ones(50)
    a = simulate_bouchaud_mezard(w0, 1.0, 1.0, 1e-2, 20, np.random.default_rng(3))
    b = simulate_bouchaud_mezard(w0, 1.0, 1.0, 1e-2, 20, np.random.default_rng(3))
    assert (w0 == 1.0).all()
    assert np.array_equal(a, b)


@pytest.mark.parametrize("name", ["exchange_rate", "sigma"])
def test_nan_parameters_raise(name):
    args = dict(exchange_rate=1.0, sigma=1.0, dt=1e-3)
    args[name] = float("nan")
    with pytest.raises(ValueError, match=name):
        simulate_bouchaud_mezard(np.ones(10), n_steps=1, rng=np.random.default_rng(0), **args)


def test_too_large_dt_raises_instead_of_returning_negative_wealth():
    with pytest.raises(ValueError, match="dt"):
        simulate_bouchaud_mezard(np.ones(1000), 1.0, 1.0, 0.1, 200, np.random.default_rng(0))

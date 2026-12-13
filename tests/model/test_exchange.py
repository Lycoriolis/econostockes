import numpy as np
import pytest
from scipy import stats
from econostockes.exchange import simulate_exchange
from econostockes.metrics import gini, top_share

N = 20_000

def test_total_wealth_conserved_odd_n():
    w0 = np.ones(1001)
    w = simulate_exchange(w0, 0.3, 50, np.random.default_rng(0))
    assert w.sum() == pytest.approx(1001.0)
    assert (w >= 0).all()

def test_input_not_modified_and_seed_reproducible():
    w0 = np.ones(100)
    a = simulate_exchange(w0, 0.0, 20, np.random.default_rng(1))
    b = simulate_exchange(w0, 0.0, 20, np.random.default_rng(1))
    assert np.array_equal(w0, np.ones(100))
    assert np.array_equal(a, b)

def test_full_saving_means_no_change():
    w0 = np.random.default_rng(0).exponential(1.0, 100)
    assert np.allclose(simulate_exchange(w0, 1.0, 10, np.random.default_rng(0)), w0)

@pytest.mark.slow
def test_no_saving_gives_exponential():
    w = simulate_exchange(np.ones(N), 0.0, 400, np.random.default_rng(0))
    assert stats.kstest(w, "expon").statistic < 0.02
    assert gini(w) == pytest.approx(0.5, abs=0.01)

@pytest.mark.slow
def test_uniform_saving_half_gives_gamma_like():
    # Patriarca et al. fit: gamma with shape 1 + 3λ/(1−λ) = 4 at λ = 0.5, whose Gini is 6.5625/24.
    w = simulate_exchange(np.ones(N), 0.5, 400, np.random.default_rng(0))
    assert gini(w) == pytest.approx(6.5625 / 24, abs=0.015)

@pytest.mark.slow
def test_heterogeneous_saving_gives_heavier_tail():
    rng = np.random.default_rng(0)
    w = simulate_exchange(np.ones(N), rng.uniform(0, 1, N), 2000, rng)
    exponential_top1 = 0.01 * (1 + np.log(100))   # ≈ 0.056
    assert top_share(w, 0.01) > 2 * exponential_top1

@pytest.mark.parametrize("saving", [-0.1, 1.1, np.full(7, 0.5)])
def test_bad_saving_raises(saving):
    with pytest.raises(ValueError, match="saving"):
        simulate_exchange(np.ones(10), saving, 1, np.random.default_rng(0))

def test_negative_sweeps_raises():
    with pytest.raises(ValueError, match="n_sweeps"):
        simulate_exchange(np.ones(10), 0.0, -1, np.random.default_rng(0))

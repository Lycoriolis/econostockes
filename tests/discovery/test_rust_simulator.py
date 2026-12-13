"""The Rust fluid simulator against the NumPy reference, its invariants and its speed (plan Phase 1)."""

import threading
import time

import fluidnet
import numpy as np
import pytest
from econostockes.discovery import reference_sim


def graph_case(n, t, seed):
    """A tiny noise-free case: symmetric conductance, contenders, sources and dilution."""
    rng = np.random.default_rng(seed)
    upper = np.triu(rng.uniform(0.01, 0.05, size=(t, n, n)), 1)
    return dict(
        rho0=rng.normal(size=n),
        source=rng.normal(scale=0.01, size=(t, n)),
        dilution=0.015 + rng.normal(scale=0.005, size=t),
        conductance=upper + upper.transpose(0, 2, 1),
        alpha=rng.normal(scale=0.5, size=n),
        x_phi=rng.normal(size=(t, n, 2)),
        beta=rng.normal(scale=0.3, size=2),
    )


def full_case(n=8, t=40, seed=0):
    """Every rung on: noise, circulation, strain memory."""
    case = graph_case(n, t, seed)
    rng = np.random.default_rng(seed + 1)
    curl = np.triu(rng.normal(scale=0.002, size=(n, n)), 1)
    strain = np.triu(rng.normal(scale=0.01, size=(t, n, n)), 1)
    case.update(curl=curl - curl.T, strain=strain - strain.transpose(0, 2, 1),
                temperature=0.01 * np.abs(rng.normal(size=(t, n))),
                kappa=0.3, tau=0.7, mem_gain=0.5, mem_tau=2.0)
    return case


@pytest.mark.parametrize("n", [3, 4])
@pytest.mark.parametrize("tau", [0.0, 0.6])
@pytest.mark.parametrize("kappa", [-0.4, 0.5])
@pytest.mark.parametrize("substeps", [1, 16])
def test_rust_matches_numpy_reference(n, tau, kappa, substeps):
    case = graph_case(n, 6, seed=n)
    stocks, inflows, edges = fluidnet.simulate_batch(**case, kappa=kappa, tau=tau, substeps=substeps)
    ref_stocks, ref_inflows = reference_sim.simulate(**case, kappa=kappa, tau=tau, substeps=substeps)
    assert edges is None
    assert np.max(np.abs(stocks[0] - ref_stocks)) < 1e-10
    assert np.max(np.abs(inflows[0] - ref_inflows)) < 1e-10


def time_varying_strain(n, t, seed):
    rng = np.random.default_rng(seed)
    upper = np.triu(rng.normal(scale=0.01, size=(t, n, n)), 1)
    return upper - upper.transpose(0, 2, 1)


@pytest.mark.parametrize("substeps", [1, 16])
@pytest.mark.parametrize("tau", [0.0, 0.6])
@pytest.mark.parametrize("mem_tau", [0.0, 1.5])
def test_rust_matches_numpy_reference_with_strain_memory(substeps, tau, mem_tau):
    case = {**graph_case(4, 8, seed=7), "strain": time_varying_strain(4, 8, seed=8)}
    opts = dict(kappa=0.5, tau=tau, mem_gain=0.7, mem_tau=mem_tau, substeps=substeps)
    stocks, inflows, _ = fluidnet.simulate_batch(**case, **opts)
    ref_stocks, ref_inflows = reference_sim.simulate(**case, **opts)
    assert np.max(np.abs(stocks[0] - ref_stocks)) < 1e-10
    assert np.max(np.abs(inflows[0] - ref_inflows)) < 1e-10


@pytest.mark.parametrize("substeps", [1, 16])
def test_memory_without_relaxation_uses_the_quarters_strain(substeps):
    # mem_tau = 0 and tau = 0: quarter t sees strain row t, J = Darcy + mem_gain * sum_j E_t,ij.
    case = {**graph_case(8, 12, seed=9), "strain": time_varying_strain(8, 12, seed=10)}
    stocks, inflows, _ = fluidnet.simulate_batch(**case, kappa=0.4, mem_gain=0.7, substeps=substeps)
    rho_prev = np.vstack([case["rho0"], stocks[0, :-1]])
    phi = case["alpha"] + 0.4 * rho_prev + case["x_phi"] @ case["beta"]
    darcy = (case["conductance"] * (phi[:, None, :] - phi[:, :, None])).sum(axis=2)
    expected = darcy + 0.7 * case["strain"].sum(axis=2)
    assert np.max(np.abs(inflows[0] - expected)) < 1e-12


def test_darcy_rung_does_not_depend_on_substeps():
    case = graph_case(8, 30, seed=5)
    for sim in (fluidnet.simulate_batch, reference_sim.simulate):
        stocks_1, inflows_1 = sim(**case, kappa=0.4, substeps=1)[:2]
        stocks_16, inflows_16 = sim(**case, kappa=0.4, substeps=16)[:2]
        # Equal up to rounding (16 sub-step amounts summed vs one), on values that grow to ~30.
        np.testing.assert_allclose(stocks_16, stocks_1, rtol=1e-14, atol=1e-15)
        np.testing.assert_allclose(inflows_16, inflows_1, rtol=1e-14, atol=1e-15)


def test_outputs_are_contiguous_float64_with_batch_shapes():
    case = full_case()
    stocks, inflows, edges = fluidnet.simulate_batch(**case, batch=5, return_edges=True)
    for a, shape in [(stocks, (5, 40, 8)), (inflows, (5, 40, 8)), (edges, (5, 40, 8, 8))]:
        assert a.shape == shape and a.dtype == np.float64 and a.flags.c_contiguous


def test_invariants_hold_through_the_binding():
    case = full_case()
    stocks, inflows, edges = fluidnet.simulate_batch(**case, batch=4, seed=3, drag="carreau",
                                                     carreau_ratio=4.0, carreau_scale=0.01,
                                                     carreau_index=0.4, return_edges=True)
    assert np.max(np.abs(inflows.sum(axis=2))) < 1e-12
    np.testing.assert_array_equal(edges, -edges.transpose(0, 1, 3, 2))
    prev = np.concatenate([np.broadcast_to(case["rho0"], (4, 1, 8)), stocks[:, :-1]], axis=1)
    residual = stocks - prev - (-inflows + case["source"] - case["dilution"][:, None] * prev)
    # Exact up to rounding of terms that grow to ~1e4 here (kappa > 0 with shear thinning).
    assert np.max(np.abs(residual) / (1.0 + np.abs(prev) + np.abs(inflows))) < 1e-14


def test_fixed_seed_reproduces_and_seeds_differ():
    case = full_case()
    a = fluidnet.simulate_batch(**case, batch=6, seed=11)
    b = fluidnet.simulate_batch(**case, batch=6, seed=11)
    c = fluidnet.simulate_batch(**case, batch=6, seed=12)
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1], b[1])
    assert np.max(np.abs(a[1] - c[1])) > 1e-4
    assert np.max(np.abs(a[1][0] - a[1][1])) > 1e-4, "members must draw their own noise"
    small = fluidnet.simulate_batch(**case, batch=2, seed=11)
    np.testing.assert_array_equal(small[1], a[1][:2])


def test_shared_inputs_equal_explicit_batch_axes():
    case = full_case()
    shared = fluidnet.simulate_batch(**case, batch=3, seed=1)
    tiled = {k: np.broadcast_to(np.asarray(v, dtype=float), (3, *np.shape(v))) for k, v in case.items()}
    explicit = fluidnet.simulate_batch(**tiled, seed=1)
    np.testing.assert_array_equal(shared[0], explicit[0])
    np.testing.assert_array_equal(shared[1], explicit[1])


def test_parameters_vary_per_member():
    case = graph_case(8, 10, seed=2)
    kappas = np.array([-0.5, 0.0, 0.5])
    stocks, _, _ = fluidnet.simulate_batch(**case, kappa=kappas, tau=0.3)
    for b, kappa in enumerate(kappas):
        single, _, _ = fluidnet.simulate_batch(**case, kappa=kappa, tau=0.3)
        np.testing.assert_array_equal(stocks[b], single[0])


def test_bad_inputs_raise_value_error():
    case = graph_case(4, 5, seed=0)
    bad = case["conductance"].copy()
    bad[2, 0, 1] += 0.01
    with pytest.raises(ValueError, match="symmetric"):
        fluidnet.simulate_batch(**{**case, "conductance": bad})
    with pytest.raises(ValueError, match="batch sizes disagree"):
        fluidnet.simulate_batch(**case, kappa=np.zeros(3), tau=np.zeros(2))
    with pytest.raises(ValueError, match="source"):
        fluidnet.simulate_batch(**{**case, "source": case["source"][:, :3]})
    with pytest.raises(ValueError, match="go together"):
        fluidnet.simulate_batch(**{k: v for k, v in case.items() if k != "beta"})
    with pytest.raises(ValueError, match="drag"):
        fluidnet.simulate_batch(**case, drag="quadratic")


def benchmark_case():
    """256 rollouts of 247 quarters on 8 sectors, noise and every rung on."""
    case = full_case(n=8, t=247, seed=4)
    return case, dict(batch=256, substeps=16, seed=0)


def test_benchmark_256_by_247_quarters_well_under_a_second():
    case, opts = benchmark_case()
    fluidnet.simulate_batch(**case, **opts)  # warm the thread pool
    timings = []
    for _ in range(3):
        start = time.perf_counter()
        fluidnet.simulate_batch(**case, **opts)
        timings.append(time.perf_counter() - start)
    print(f"256 x 247 quarters, 16 sub-steps: best {min(timings):.3f} s of {timings}")
    assert min(timings) < 1.0


def test_gil_is_released_during_the_batch():
    case, opts = benchmark_case()
    start = time.perf_counter()
    fluidnet.simulate_batch(**case, **opts)
    duration = time.perf_counter() - start
    worker = threading.Thread(target=fluidnet.simulate_batch, kwargs={**case, **opts})
    ticks = []
    worker.start()
    while worker.is_alive():
        ticks.append(time.perf_counter())
    worker.join()
    # Holding the GIL would freeze this loop for the whole call.
    assert max(np.diff(ticks), default=0.0) < 0.5 * duration

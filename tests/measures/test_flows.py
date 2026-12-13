import numpy as np
import pytest
from econostockes.graph import Graph, build_graph
from econostockes.flows import net_flow, divergence, counterflow_balance, decompose

RNG = lambda: np.random.default_rng(0)

def graph_from_edges(k, edges):
    nb = [[] for _ in range(k)]
    for a, b in edges:
        nb[a].append(b); nb[b].append(a)
    return Graph(k, tuple(np.array(sorted(n), dtype=np.int64) for n in nb),
                 np.array(sorted(edges), dtype=np.int64).reshape(-1, 2))

def flow_matrix(k, entries):
    f = np.zeros((k, k))
    for (i, j), v in entries.items():
        f[i, j] = v
    return f

CHAIN = graph_from_edges(3, [(0, 1), (1, 2)])
TRIANGLE = graph_from_edges(3, [(0, 1), (0, 2), (1, 2)])

def test_net_flow_and_divergence():
    f = flow_matrix(3, {(0, 1): 5, (1, 0): 2, (1, 2): 4})
    assert net_flow(f)[0, 1] == 3 and net_flow(f)[1, 0] == -3
    assert divergence(f).tolist() == [-3, -1, 4]

def test_one_way_chain_is_all_potential():
    d = decompose(flow_matrix(3, {(0, 1): 5, (1, 2): 5}), CHAIN)
    assert d.potential == pytest.approx([5, 0, -5])
    assert d.circular_share == pytest.approx(0.0, abs=1e-12)
    assert np.allclose(d.circular, 0)

def test_loop_is_all_circulation():
    d = decompose(flow_matrix(3, {(0, 1): 4, (1, 2): 4, (2, 0): 4}), TRIANGLE)
    assert d.potential == pytest.approx([0, 0, 0], abs=1e-12)
    assert d.circular_share == pytest.approx(1.0)

def test_mixture_is_split_correctly():
    # potential [2, 0, -2] plus a loop of 3 around 0 -> 1 -> 2 -> 0
    d = decompose(flow_matrix(3, {(0, 1): 5, (1, 2): 5, (0, 2): 1}), TRIANGLE)
    assert d.potential == pytest.approx([2, 0, -2])
    assert d.circular[0, 1] == pytest.approx(3) and d.circular[2, 0] == pytest.approx(3)
    assert d.circular_share == pytest.approx(27 / 51)

def test_parts_are_orthogonal_and_circular_has_no_sources():
    g = build_graph(8, "random", RNG(), density=0.5)
    f = np.zeros((8, 8))
    draws = RNG()
    for a, b in g.edges:
        f[a, b], f[b, a] = draws.integers(0, 50, 2) + a + b
    d = decompose(f, g)
    assert np.allclose(d.gradient + d.circular, net_flow(f))
    assert np.allclose(d.circular.sum(axis=1), 0, atol=1e-9)
    assert np.triu(d.gradient * d.circular).sum() == pytest.approx(0, abs=1e-6)
    assert d.potential.sum() == pytest.approx(0, abs=1e-9)

def test_perfectly_balanced_flow():
    f = flow_matrix(3, {(0, 1): 7, (1, 0): 7, (1, 2): 3, (2, 1): 3})
    d = decompose(f, CHAIN)
    assert np.allclose(d.potential, 0) and np.isnan(d.circular_share)
    assert counterflow_balance(f) == 0.0

def test_counterflow_balance():
    assert counterflow_balance(flow_matrix(2, {(0, 1): 6, (1, 0): 2})) == pytest.approx(0.5)
    assert np.isnan(counterflow_balance(np.zeros((3, 3))))

def test_two_components_are_centred_separately():
    g = graph_from_edges(4, [(0, 1), (2, 3)])
    d = decompose(flow_matrix(4, {(0, 1): 4, (2, 3): 10}), g)
    assert d.potential == pytest.approx([2, -2, 5, -5])

def test_graph_without_edges():
    d = decompose(np.zeros((3, 3)), build_graph(3, "empty", RNG()))
    assert np.allclose(d.potential, 0) and np.isnan(d.circular_share)

def test_flow_off_the_graph_raises():
    with pytest.raises(ValueError, match="flow"):
        decompose(flow_matrix(3, {(0, 2): 1}), CHAIN)

@pytest.mark.parametrize("bad", [np.zeros((2, 3)), np.full((3, 3), np.nan), -np.ones((3, 3))])
def test_bad_flow_raises(bad):
    with pytest.raises(ValueError, match="flow"):
        decompose(bad, TRIANGLE if bad.shape == (3, 3) else CHAIN)

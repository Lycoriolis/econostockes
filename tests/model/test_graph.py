import numpy as np
import pytest
from econostockes.graph import build_graph, is_connected

RNG = lambda: np.random.default_rng(0)

def test_empty_has_no_edges():
    g = build_graph(5, "empty", RNG())
    assert g.edges.shape == (0, 2) and all(len(n) == 0 for n in g.neighbors)

def test_ring():
    g = build_graph(5, "ring", RNG())
    assert len(g.edges) == 5 and all(len(n) == 2 for n in g.neighbors)

def test_two_node_ring_has_one_edge():
    g = build_graph(2, "ring", RNG())
    assert len(g.edges) == 1 and all(len(n) == 1 for n in g.neighbors)

def test_complete():
    g = build_graph(6, "complete", RNG())
    assert len(g.edges) == 15 and all(len(n) == 5 for n in g.neighbors)

@pytest.mark.parametrize("density", [0.0, 0.05, 0.3, 1.0])
def test_random_is_always_connected(density):
    for seed in range(20):
        g = build_graph(10, "random", np.random.default_rng(seed), density=density)
        assert is_connected(g)

def test_neighbors_are_symmetric_and_match_edges():
    g = build_graph(10, "random", RNG())
    for a, b in g.edges:
        assert a < b and b in g.neighbors[a] and a in g.neighbors[b]
    assert sum(len(n) for n in g.neighbors) == 2 * len(g.edges)
    assert all(np.all(np.diff(n) > 0) for n in g.neighbors)

def test_same_seed_same_graph():
    a, b = build_graph(10, "random", RNG()), build_graph(10, "random", RNG())
    assert np.array_equal(a.edges, b.edges)

def test_single_node_graph():
    for kind in ["empty", "ring", "complete", "random"]:
        g = build_graph(1, kind, RNG())
        assert g.n_nodes == 1 and len(g.edges) == 0

def test_is_connected_detects_disconnected():
    assert not is_connected(build_graph(3, "empty", RNG()))
    assert is_connected(build_graph(1, "empty", RNG()))

@pytest.mark.parametrize("kwargs,name", [
    (dict(n_nodes=0, kind="ring"), "n_nodes"),
    (dict(n_nodes=5, kind="hexagon"), "kind"),
    (dict(n_nodes=5, kind="random", density=1.5), "density"),
    (dict(n_nodes=5, kind="random", density=float("nan")), "density"),
])
def test_bad_parameters_raise(kwargs, name):
    with pytest.raises(ValueError, match=name):
        build_graph(rng=RNG(), **kwargs)

def test_star():
    g = build_graph(6, "star", RNG())
    assert len(g.edges) == 5 and len(g.neighbors[0]) == 5
    assert all(g.neighbors[i].tolist() == [0] for i in range(1, 6))
    assert is_connected(g) and len(build_graph(1, "star", RNG()).edges) == 0

def test_torus():
    g = build_graph(36, "torus", RNG())
    assert len(g.edges) == 72 and all(len(set(n.tolist())) == 4 for n in g.neighbors)
    assert g.neighbors[0].tolist() == [1, 5, 6, 30] and g.neighbors[7].tolist() == [1, 6, 8, 13]
    assert all(i in g.neighbors[j] for i in range(36) for j in g.neighbors[i])
    assert is_connected(g)
    assert build_graph(9, "torus", RNG()).neighbors[0].tolist() == [1, 2, 3, 6]

@pytest.mark.parametrize("n_nodes", [1, 4, 12, 35])
def test_torus_needs_a_square_of_side_three_or_more(n_nodes):
    with pytest.raises(ValueError, match="n_nodes"):
        build_graph(n_nodes, "torus", RNG())

"""Graph of local markets: nodes are markets, edges link markets agents can migrate between."""

import math
from dataclasses import dataclass

import numpy as np

KINDS = ("empty", "ring", "complete", "random", "star", "torus")


@dataclass(frozen=True)
class Graph:
    """Undirected graph.

    `neighbors[i]` is the sorted array of node `i`'s neighbours; `edges` has
    shape `(E, 2)` with `edges[:, 0] < edges[:, 1]`.
    """

    n_nodes: int
    neighbors: tuple[np.ndarray, ...]
    edges: np.ndarray


def _from_edges(n_nodes: int, edges: list[tuple[int, int]]) -> Graph:
    arr = np.array(sorted(set(edges)), dtype=np.int64).reshape(-1, 2)
    adj: list[list[int]] = [[] for _ in range(n_nodes)]
    for a, b in arr:
        adj[a].append(int(b))
        adj[b].append(int(a))
    neighbors = tuple(np.array(sorted(x), dtype=np.int64) for x in adj)
    return Graph(n_nodes=n_nodes, neighbors=neighbors, edges=arr)


def _component(neighbors: list[set[int]], start: int) -> set[int]:
    seen = {start}
    stack = [start]
    while stack:
        for m in neighbors[stack.pop()]:
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return seen


def is_connected(graph: Graph) -> bool:
    """True if every node can reach every other node."""
    seen = _component([set(map(int, n)) for n in graph.neighbors], 0)
    return len(seen) == graph.n_nodes


def build_graph(
    n_nodes: int, kind: str, rng: np.random.Generator, *, density: float = 0.3
) -> Graph:
    """Build a graph of `n_nodes` nodes.

    `kind` is "empty", "ring", "complete", "star" or "random". "star" joins node 0 to every
    other node and has no other edge. "random" draws each
    possible edge with probability `density`, then joins components with
    random edges until the graph is connected. "torus" is a square grid that wraps round:
    `n_nodes` must be a square of side 3 or more, node `i` sits at row `i // side`, column
    `i % side`, and is joined to the nodes one step away along its row and its column
    (wrapping), so every node has four neighbours. It draws nothing.
    """
    if n_nodes < 1:
        raise ValueError(f"n_nodes must be at least 1, got {n_nodes}")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}, got {kind!r}")
    if not 0.0 <= density <= 1.0:  # False for NaN
        raise ValueError(f"density must be in [0, 1], got {density}")

    edges: list[tuple[int, int]] = []
    if kind == "torus":
        side = math.isqrt(n_nodes)
        if side < 3 or side * side != n_nodes:
            raise ValueError(f"n_nodes must be a square of side 3 or more for a torus, got {n_nodes}")
        for i in range(n_nodes):
            r, c = divmod(i, side)
            for j in (r * side + (c + 1) % side, ((r + 1) % side) * side + c):
                edges.append((min(i, j), max(i, j)))
    elif kind == "ring":
        if n_nodes > 1:
            edges = [(min(i, (i + 1) % n_nodes), max(i, (i + 1) % n_nodes)) for i in range(n_nodes)]
    elif kind == "complete":
        edges = [(i, j) for i in range(n_nodes) for j in range(i + 1, n_nodes)]
    elif kind == "star":
        edges = [(0, j) for j in range(1, n_nodes)]
    elif kind == "random":
        adj: list[set[int]] = [set() for _ in range(n_nodes)]
        for i in range(n_nodes):
            for j in range(i + 1, n_nodes):
                if rng.random() < density:
                    adj[i].add(j)
                    adj[j].add(i)
        while True:
            first = _component(adj, 0)
            if len(first) == n_nodes:
                break
            rest = sorted(set(range(n_nodes)) - first)
            a = int(rng.choice(sorted(first)))
            b = int(rng.choice(rest))
            adj[a].add(b)
            adj[b].add(a)
        edges = [(i, j) for i in range(n_nodes) for j in adj[i] if i < j]
    return _from_edges(n_nodes, edges)

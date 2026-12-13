"""Flow measurement: split money flow between markets into potential and circular parts."""

from dataclasses import dataclass

import numpy as np

from econostockes.graph import Graph


@dataclass(frozen=True)
class Decomposition:
    """Net flow split into a part explained by a potential and a circular remainder.

    `gradient[i, j] = potential[i] - potential[j]` on edges and 0 elsewhere;
    `circular = net - gradient`. Both are antisymmetric. `circular_share` is the
    share of the net flow's squared size (over edges) that is circular, `nan`
    when the net flow is zero everywhere.
    """

    potential: np.ndarray
    gradient: np.ndarray
    circular: np.ndarray
    circular_share: float


def net_flow(flow: np.ndarray) -> np.ndarray:
    """Money moved from i to j minus money moved from j to i."""
    return flow - flow.T


def divergence(flow: np.ndarray) -> np.ndarray:
    """Inflow minus outflow per node."""
    return flow.sum(axis=0) - flow.sum(axis=1)


def counterflow_balance(flow: np.ndarray) -> float:
    """Sum of |net flow| over node pairs, divided by total flow; `nan` if no flow."""
    total = flow.sum()
    if total == 0:
        return float("nan")
    return float(np.abs(np.triu(net_flow(flow), k=1)).sum() / total)


def _check_flow(flow: np.ndarray, graph: Graph) -> np.ndarray:
    flow = np.asarray(flow)
    k = graph.n_nodes
    if flow.shape != (k, k):
        raise ValueError(f"flow must have shape ({k}, {k}), got {flow.shape}")
    flow = flow.astype(float)
    if not np.all(np.isfinite(flow)):
        raise ValueError("flow must be finite")
    if np.any(flow < 0):
        raise ValueError("flow must be non-negative")
    flow = flow.copy()
    np.fill_diagonal(flow, 0.0)
    on_graph = np.zeros((k, k), dtype=bool)
    on_graph[graph.edges[:, 0], graph.edges[:, 1]] = True
    on_graph[graph.edges[:, 1], graph.edges[:, 0]] = True
    if np.any(flow[~on_graph] != 0):
        raise ValueError("flow must be zero between nodes the graph does not link")
    return flow


def _components(graph: Graph) -> list[list[int]]:
    seen: set[int] = set()
    comps: list[list[int]] = []
    for start in range(graph.n_nodes):
        if start in seen:
            continue
        seen.add(start)
        stack = [start]
        comp = []
        while stack:
            node = stack.pop()
            comp.append(node)
            for m in graph.neighbors[node]:
                if int(m) not in seen:
                    seen.add(int(m))
                    stack.append(int(m))
        comps.append(comp)
    return comps


def decompose(flow: np.ndarray, graph: Graph) -> Decomposition:
    """Least-squares potential over the graph's edges, plus the circular remainder."""
    flow = _check_flow(flow, graph)
    k = graph.n_nodes
    net = net_flow(flow)

    adjacency = np.zeros((k, k))
    adjacency[graph.edges[:, 0], graph.edges[:, 1]] = 1.0
    adjacency[graph.edges[:, 1], graph.edges[:, 0]] = 1.0
    laplacian = np.diag(adjacency.sum(axis=1)) - adjacency
    potential = np.linalg.lstsq(laplacian, -divergence(flow), rcond=None)[0]
    for comp in _components(graph):
        potential[comp] -= potential[comp].mean()

    gradient = (potential[:, None] - potential[None, :]) * adjacency
    circular = net - gradient

    i, j = graph.edges[:, 0], graph.edges[:, 1]
    net_size = float((net[i, j] ** 2).sum())
    if net_size == 0:
        share = float("nan")
    else:
        share = float((circular[i, j] ** 2).sum() / net_size)
    return Decomposition(potential, gradient, circular, share)

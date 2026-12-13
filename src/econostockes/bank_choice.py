"""Where banks are and which bank an account starts at (stage 3, several banks; spec 4b-f).

`bank_footprints` gives the nodes where each bank has a branch: under "national" every bank
covers every node; under "mixed" banks 0 to n_national - 1 are national and regional bank
n_national + j covers its home node j * K // n_regional (K nodes, n_regional = n_banks -
n_national) and that node's neighbours. `reachable_banks` gives, per node, the sorted banks with
a branch at the node or at a neighbour. `assign_initial_banks` draws each account's month-0 bank
uniformly among the banks reachable from its home node, in one `integers` call. Footprints and
reachability draw nothing.

At a review (layer 2, spec 5 "Choice and switching"): `sample_candidates` draws up to k other
reachable banks without replacement, a bank with a branch at the account's node weighing q and
one only next door p (the economy's `reach` = p / q, as in H1), so distance enters through the
sample. Each option's utility is `bank_utility`: `rate_sensitivity` x deposit rate -
`risk_penalty` x perceived PD x the account's uninsured share, plus `switch_cost` for the
current bank, and `choice_probabilities` is their softmax (logit). `perceived_pd` reads the
bank's public 12-month profit against its equity at the window's start.
"""

import numpy as np

from econostockes.graph import Graph

FOOTPRINT_KINDS = ("national", "mixed")


def bank_footprints(
    graph: Graph, n_banks: int, kind: str, n_national: int
) -> tuple[np.ndarray, ...]:
    """Per bank, the sorted nodes where it has a branch."""
    if kind not in FOOTPRINT_KINDS:
        raise ValueError(f"bank_footprints must be one of {FOOTPRINT_KINDS}, got {kind!r}")
    k = graph.n_nodes
    every = np.arange(k, dtype=np.int64)
    if kind == "national":
        return tuple(every.copy() for _ in range(n_banks))
    if not 0 <= n_national <= n_banks:
        raise ValueError(f"n_national_banks must be in [0, {n_banks}], got {n_national}")
    n_regional = n_banks - n_national
    out = [every.copy() for _ in range(n_national)]
    for j in range(n_regional):
        home = j * k // n_regional
        nodes = np.concatenate(([home], graph.neighbors[home])).astype(np.int64)
        out.append(np.unique(nodes))
    return tuple(out)


def reachable_banks(graph: Graph, footprints: tuple[np.ndarray, ...]) -> tuple[np.ndarray, ...]:
    """Per node, the sorted banks with a branch at the node or at one of its neighbours."""
    k = graph.n_nodes
    covers = np.zeros((len(footprints), k), dtype=bool)
    for b, nodes in enumerate(footprints):
        covers[b, nodes] = True
    out = []
    for node in range(k):
        near = np.concatenate(([node], graph.neighbors[node])).astype(np.int64)
        out.append(np.flatnonzero(covers[:, near].any(axis=1)).astype(np.int64))
    return tuple(out)


def assign_initial_banks(
    home: np.ndarray, reachable: tuple[np.ndarray, ...], rng: np.random.Generator
) -> np.ndarray:
    """Each account's bank, uniform among the banks reachable from its home node: one
    `rng.integers(sizes[home])` call, `sizes` the number of reachable banks per node."""
    sizes = np.array([len(r) for r in reachable], dtype=np.int64)
    home = np.asarray(home, dtype=np.int64)
    if (sizes[home] == 0).any():
        raise ValueError("bank_footprints leave a node with no reachable bank")
    table = np.full((len(reachable), max(int(sizes.max()), 1)), -1, dtype=np.int64)
    for node, banks in enumerate(reachable):
        table[node, : len(banks)] = banks
    draws = rng.integers(sizes[home])
    return table[home, draws].astype(np.int64)


def sample_candidates(
    current: int,
    reachable: np.ndarray,
    at_node: np.ndarray,
    reach: tuple[int, int],
    k: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Up to `k` banks of `reachable` other than `current`, drawn without replacement.

    `at_node[j]` says whether `reachable[j]` has a branch at the account's node: it weighs q,
    a bank only next door p, with `reach` = (p, q) the economy's integer hiring weights (H1),
    so with reach 0 only banks at the node are drawn. Each pick is one `rng.integers(total
    weight left)`; the sample has min(k, banks with weight) entries, in the order drawn.
    """
    p, q = reach
    banks = np.asarray(reachable, dtype=np.int64)
    weights = np.where(np.asarray(at_node, dtype=bool), q, p).astype(np.int64)
    weights[banks == current] = 0
    picks = []
    for _ in range(min(k, int(np.count_nonzero(weights)))):
        cdf = np.cumsum(weights)
        j = int(np.searchsorted(cdf, rng.integers(int(cdf[-1])), side="right"))
        picks.append(int(banks[j]))
        weights[j] = 0
    return np.array(picks, dtype=np.int64)


def bank_utility(
    rate: np.ndarray,
    pd: np.ndarray,
    uninsured: float,
    is_current: np.ndarray,
    rate_sensitivity: float,
    risk_penalty: float,
    switch_cost: float,
) -> np.ndarray:
    """Per option: `rate_sensitivity` x annual deposit rate - `risk_penalty` x perceived PD x
    the account's uninsured share, plus `switch_cost` for the bank it is at now."""
    u = (rate_sensitivity * np.asarray(rate, dtype=float)
         - risk_penalty * np.asarray(pd, dtype=float) * uninsured)
    return u + switch_cost * np.asarray(is_current, dtype=bool)


def choice_probabilities(u: np.ndarray) -> np.ndarray:
    """The logit (softmax) of the utilities, computed stably (the largest is subtracted)."""
    u = np.asarray(u, dtype=float)
    e = np.exp(u - u.max())
    return e / e.sum()


def perceived_pd(profit_12: int, equity_start: int) -> float:
    """A bank's default probability as an outsider reads it from public figures:
    clip(-profit_12 / equity_start, 0, 1). At equity_start <= 0 it is 1 unless the profit is
    positive (then 0)."""
    if equity_start <= 0:
        return 1.0 if profit_12 <= 0 else 0.0
    return min(max(-profit_12 / equity_start, 0.0), 1.0)


def uninsured_share(balance: int, cover: int) -> float:
    """max(balance - cover, 0) / balance; 0 at a balance of 0 (cover 0: the fund is off)."""
    if balance <= 0:
        return 0.0
    return max(balance - cover, 0) / balance

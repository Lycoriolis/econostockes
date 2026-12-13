"""Random pairing of agents and input validation shared by the model modules."""

import numpy as np


def random_pairs(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Pair `n` agents at random.

    Returns index arrays `(i, j)` of length `n // 2`; each agent appears at
    most once across both. With odd `n`, one agent is left out.
    """
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    order = rng.permutation(n)
    half = n // 2
    return order[:half], order[half : 2 * half]


def validate_wealth(wealth: np.ndarray) -> None:
    """Raise ValueError unless `wealth` has 2+ agents, no negatives, positive total."""
    w = np.asarray(wealth, dtype=float)
    if w.ndim != 1 or w.size < 2:
        raise ValueError("wealth must be a 1-D array with at least 2 agents")
    if not np.all(np.isfinite(w)):
        raise ValueError("wealth must contain only finite values")
    if np.any(w < 0):
        raise ValueError("wealth must be non-negative")
    if w.sum() <= 0:
        raise ValueError("wealth must have a positive total")

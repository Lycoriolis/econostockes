"""Kinetic wealth-exchange models with saving propensity.

Covers no saving (Dragulescu-Yakovenko), uniform saving (Chakraborti-Chakrabarti)
and heterogeneous saving (Chatterjee-Chakrabarti-Manna).
"""

import numpy as np

from econostockes.pairing import random_pairs, validate_wealth


def simulate_exchange(
    wealth: np.ndarray,
    saving: float | np.ndarray,
    n_sweeps: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Run `n_sweeps` sweeps of pairwise exchange and return the new wealth array.

    In each sweep agents are randomly paired and every pair trades once. For a
    pair (i, j) with saving propensities lambda_i, lambda_j and eps ~ U[0, 1):

        pool = (1 - lambda_i) w_i + (1 - lambda_j) w_j
        w_i' = lambda_i w_i + eps * pool
        w_j' = lambda_j w_j + (1 - eps) * pool

    `saving` is a scalar in [0, 1] or one value per agent. The input is not modified.
    """
    validate_wealth(wealth)
    w = np.array(wealth, dtype=float)
    n = w.size
    if n_sweeps < 0:
        raise ValueError(f"n_sweeps must be non-negative, got {n_sweeps}")
    lam = np.asarray(saving, dtype=float)
    if lam.ndim == 0:
        lam = np.full(n, float(lam))
    elif lam.shape != (n,):
        raise ValueError(f"saving must be a scalar or have shape ({n},), got {lam.shape}")
    if not np.all((lam >= 0) & (lam <= 1)):
        raise ValueError("saving must lie in [0, 1]")

    for _ in range(n_sweeps):
        i, j = random_pairs(n, rng)
        eps = rng.random(i.size)
        pool = (1 - lam[i]) * w[i] + (1 - lam[j]) * w[j]
        w[i], w[j] = lam[i] * w[i] + eps * pool, lam[j] * w[j] + (1 - eps) * pool
    return w

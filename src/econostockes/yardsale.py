"""Yard-sale model with redistribution and wealth-attained advantage (WAA).

Rule checked against Boghosian, Devitt-Lee, Johnson, Li, Marcq, Wang, "Oligarchy as
a phase transition", Physica A 476 (2017) 15-37, arXiv:1511.00770. Equation numbers
below are those of the arXiv LaTeX source (journal numbering may differ). The paper
writes the redistribution rate as tau; this module calls it chi, as the later papers
(arXiv:1604.02370, Eqs. 1-2) do.

For a transaction between agents with wealth w and x, mean wealth W/N:

    Eq. 31:  dw = (tau dt)(W/N - w) + sqrt(gamma dt) min(w, x) eta,  eta in {-1, +1}
    Eq. 62:  E[eta] = zeta (N/W) sqrt(dt / gamma) (w - x)

so the bias is normalised by the mean wealth, and agent i wins with probability
(1 + E[eta]) / 2. In the supercritical regime zeta > chi the oligarch holds a fraction
1 - chi/zeta of all wealth (Eq. 78), in the limit of small dt and many agents.

One sweep pairs agents at random, each pair trades once, then every agent receives the
redistribution term chi dt (wbar - w). Each agent thus sees one transaction time dt per
sweep (an unpaired agent with odd N only receives redistribution).
"""

from dataclasses import dataclass

import numpy as np

from econostockes.pairing import random_pairs, validate_wealth


@dataclass(frozen=True)
class YardSaleResult:
    """Final wealth and the number of trades whose win probability left [0, 1]."""

    wealth: np.ndarray
    clipped_trades: int


def simulate_yardsale(
    wealth: np.ndarray,
    n_sweeps: int,
    rng: np.random.Generator,
    *,
    dt: float = 0.01,
    gamma: float = 1.0,
    chi: float = 0.0,
    zeta: float = 0.0,
) -> YardSaleResult:
    """Run `n_sweeps` sweeps of the extended yard-sale model and return the result.

    With wbar the mean wealth, each pair (i, j) in a sweep trades as

        stake      = sqrt(gamma dt) min(w_i, w_j)
        P(i wins)  = (1 + zeta sqrt(dt / gamma) (w_i - w_j) / wbar) / 2, clipped to [0, 1]

    and the winner takes the stake from the loser; then every agent gets
    w <- w + chi dt (wbar - w). `clipped_trades` counts trades whose probability had to
    be clipped, a sign that dt is too large for the bias to stay a small perturbation.
    gamma dt and chi dt must be at most 1 so wealth stays non-negative. Total wealth is
    conserved and the input is not modified.
    """
    validate_wealth(wealth)
    if n_sweeps < 0:
        raise ValueError(f"n_sweeps must be non-negative, got {n_sweeps}")
    if not dt > 0:
        raise ValueError(f"dt must be positive, got {dt}")
    if not gamma > 0:
        raise ValueError(f"gamma must be positive, got {gamma}")
    if not chi >= 0:
        raise ValueError(f"chi must be non-negative, got {chi}")
    if not zeta >= 0:
        raise ValueError(f"zeta must be non-negative, got {zeta}")
    if gamma * dt > 1:
        raise ValueError(f"gamma * dt must be at most 1, got gamma={gamma}, dt={dt}")
    if chi * dt > 1:
        raise ValueError(f"chi * dt must be at most 1, got chi={chi}, dt={dt}")

    w = np.array(wealth, dtype=float)
    n = w.size
    wbar = w.mean()  # conserved by every step below
    stake_scale = np.sqrt(gamma * dt)
    bias_scale = zeta * np.sqrt(dt / gamma) / wbar
    clipped = 0
    for _ in range(n_sweeps):
        i, j = random_pairs(n, rng)
        p = 0.5 * (1.0 + bias_scale * (w[i] - w[j]))
        clipped += int(np.count_nonzero((p < 0) | (p > 1)))
        i_wins = rng.random(i.size) < np.clip(p, 0.0, 1.0)
        stake = stake_scale * np.minimum(w[i], w[j])
        transfer = np.where(i_wins, stake, -stake)
        w[i] += transfer
        w[j] -= transfer
        if chi:
            w += chi * dt * (wbar - w)
    return YardSaleResult(wealth=w, clipped_trades=clipped)

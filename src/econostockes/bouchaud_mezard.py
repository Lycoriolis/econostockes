"""Bouchaud-Mezard mean-field wealth model (cond-mat/0002374, section 2).

Convention check against the paper: this convention was derived from the paper's
equations as read through a summarised mirror (not the PDF), and the noise correlator
was inferred, not verified against the PDF. As read, Eq. 3 is
dW_i/dt = eta_i W_i + J (Wbar - W_i) with Gaussian noise of variance 2 sigma^2, in the
Stratonovich sense. After normalising by the mean (Eq. 5) and converting to Ito, the
extra sigma^2 w term cancels the -sigma^2 w drift, leaving
dw = J (1 - w) dt + sqrt(2) sigma w dW. This is the rule below, and the stationary law
(Eq. 7) is inverse-gamma with mu = 1 + J / sigma^2.

Unlike the exchange and yard-sale models, which conserve the total wealth they are
given, `simulate_bouchaud_mezard` rescales wealth to mean 1.0, including the input.
"""

import numpy as np

from econostockes.pairing import validate_wealth


def simulate_bouchaud_mezard(
    wealth: np.ndarray,
    exchange_rate: float,
    sigma: float,
    dt: float,
    n_steps: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Run `n_steps` Euler-Maruyama steps of the mean-field model and return new wealth.

    With wbar the current mean and xi ~ N(0, 1) per agent, each step is

        w <- w + J (wbar - w) dt + sqrt(2 dt) * sigma * w * xi

    followed by a rescale so the mean is exactly 1.0 (the input is rescaled too, so its
    total is not conserved). If any wealth is <= 0 after a step, the time step is too
    large for the noise strength and a `ValueError` naming `dt` is raised, rather than
    returning negative wealth. The stationary distribution is
    inverse-gamma with shape mu = 1 + J / sigma^2 and scale mu - 1. The input is not
    modified.
    """
    validate_wealth(wealth)
    if not exchange_rate >= 0:
        raise ValueError(f"exchange_rate must be non-negative, got {exchange_rate}")
    if not sigma >= 0:
        raise ValueError(f"sigma must be non-negative, got {sigma}")
    if not dt > 0:
        raise ValueError(f"dt must be positive, got {dt}")
    if n_steps < 0:
        raise ValueError(f"n_steps must be non-negative, got {n_steps}")

    w = np.array(wealth, dtype=float)
    w /= w.mean()
    amp = np.sqrt(2 * dt) * sigma
    for _ in range(n_steps):
        w = w + exchange_rate * (w.mean() - w) * dt + amp * w * rng.standard_normal(w.size)
        if not (w > 0).all():
            raise ValueError(
                f"wealth became non-positive: dt={dt} is too large for sigma={sigma}; "
                "reduce dt"
            )
        w /= w.mean()
    return w

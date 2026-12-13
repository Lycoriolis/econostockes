"""A small NumPy integrator of the noise-free linear rungs, the reference the Rust simulator
(`fluidnet.simulate_batch`) is checked against on tiny graphs. Not for production runs.

It follows the same law as `rust/fluidnet/src/sim.rs`, written with dense matrices: each quarter
is cut into `substeps` sub-steps of length `h`; on each one the potential is
`phi = alpha + kappa * rho + X @ beta` with `rho` the running density, the Darcy flux into `i`
from `j` is `Q_ij = c_ij (phi_j - phi_i)`, the edge flux follows `tau dq/dt + q = Q` exactly over
the sub-step, and `rho` moves by the inflow and by `S h`. The quarter's inflow `J_t` is the total
over its sub-steps and `rho_t = rho_{t-1} - J_t + S_t - g_t rho_{t-1}`.
"""

import numpy as np


def simulate(rho0, source, dilution, conductance, alpha, kappa=0.0, x_phi=None, beta=None,
             tau=0.0, substeps=16):
    """One rollout: stocks `(T, N)` at the end of each quarter and inflows `(T, N)` per quarter.

    Shapes: `rho0 (N,)`, `source (T, N)`, `dilution (T,)`, `conductance (T, N, N)` symmetric,
    `alpha (N,)`, `x_phi (T, N, K)` with `beta (K,)`. Flows are quarterly amounts.
    """
    source = np.asarray(source, dtype=float)
    quarters, n = source.shape
    h = 1.0 / substeps
    fixed = np.broadcast_to(np.asarray(alpha, dtype=float), (quarters, n)).copy()
    if x_phi is not None:
        fixed += np.asarray(x_phi, dtype=float) @ np.asarray(beta, dtype=float)
    decay = np.exp(-h / tau) if tau > 0 else 0.0
    gain = -tau * np.expm1(-h / tau) if tau > 0 else 0.0

    stocks = np.empty((quarters, n))
    inflows = np.empty((quarters, n))
    rho_prev = np.asarray(rho0, dtype=float).copy()
    q = None
    for t in range(quarters):
        rho = rho_prev.copy()
        inflow = np.zeros(n)
        for _ in range(substeps):
            phi = fixed[t] + kappa * rho
            q_eq = conductance[t] * (phi[None, :] - phi[:, None])
            if q is None:
                q = q_eq
            amount = q_eq * h + (q - q_eq) * gain
            q = q_eq + (q - q_eq) * decay
            step = amount.sum(axis=1)
            inflow += step
            rho += source[t] * h - step
        stocks[t] = rho_prev - inflow + source[t] - dilution[t] * rho_prev
        inflows[t] = inflow
        rho_prev = stocks[t]
    return stocks, inflows

"""A small NumPy integrator of the noise-free linear rungs, the reference the Rust simulator
(`fluidnet.simulate_batch`) is checked against on tiny graphs. Not for production runs.

It follows the same law as `rust/fluidnet/src/sim.rs`, written with dense matrices. The Darcy
target of quarter `t` is fixed from start-of-quarter values: `phi = alpha + kappa * rho_{t-1} +
X_t @ beta` and `D_ij = c_ij (phi_j - phi_i)` into `i` from `j`. The quarter is cut into
`substeps` sub-steps of length `h`. On each, the strain memory follows `mem_tau dM/dt + M = E_t`
exactly and its exact sub-step average `Mbar` gives `Q = D + mem_gain * Mbar`; the edge flux
follows `tau dq/dt + q = Q` exactly with `Q` held. The quarter's inflow `J_t` is the total over
its sub-steps and `rho_t = rho_{t-1} - J_t + S_t - g_t rho_{t-1}`. Diagonals are ignored.
"""

import numpy as np


def _relaxation(h, tc):
    """Fraction of a gap left after `h` with time constant `tc`, and its integral per unit gap."""
    if tc > 0:
        return np.exp(-h / tc), -tc * np.expm1(-h / tc)
    return 0.0, 0.0


def simulate(rho0, source, dilution, conductance, alpha, kappa=0.0, x_phi=None, beta=None,
             tau=0.0, strain=None, mem_gain=0.0, mem_tau=0.0, substeps=16):
    """One rollout: stocks `(T, N)` at the end of each quarter and inflows `(T, N)` per quarter.

    Shapes: `rho0 (N,)`, `source (T, N)`, `dilution (T,)`, `conductance (T, N, N)` symmetric,
    `alpha (N,)`, `x_phi (T, N, K)` with `beta (K,)`, `strain (T, N, N)` antisymmetric.
    Flows are quarterly amounts.
    """
    source = np.asarray(source, dtype=float)
    quarters, n = source.shape
    h = 1.0 / substeps
    diagonal = np.eye(n, dtype=bool)
    conductance = np.where(diagonal, 0.0, np.asarray(conductance, dtype=float))
    strain = (np.zeros((quarters, n, n)) if strain is None
              else np.where(diagonal, 0.0, np.asarray(strain, dtype=float)))
    fixed = np.broadcast_to(np.asarray(alpha, dtype=float), (quarters, n)).copy()
    if x_phi is not None:
        fixed += np.asarray(x_phi, dtype=float) @ np.asarray(beta, dtype=float)
    q_decay, q_gain = _relaxation(h, tau)
    m_decay, m_gain = _relaxation(h, mem_tau)

    stocks = np.empty((quarters, n))
    inflows = np.empty((quarters, n))
    rho_prev = np.asarray(rho0, dtype=float).copy()
    memory = strain[0].copy()
    q = None
    for t in range(quarters):
        phi = fixed[t] + kappa * rho_prev
        darcy = conductance[t] * (phi[None, :] - phi[:, None])
        inflow = np.zeros(n)
        for _ in range(substeps):
            q_eq = darcy + mem_gain * (strain[t] + (memory - strain[t]) * m_gain / h)
            if q is None:
                q = q_eq
            amount = q_eq * h + (q - q_eq) * q_gain
            q = q_eq + (q - q_eq) * q_decay
            memory = strain[t] + (memory - strain[t]) * m_decay
            inflow += amount.sum(axis=1)
        stocks[t] = rho_prev - inflow + source[t] - dilution[t] * rho_prev
        inflows[t] = inflow
        rho_prev = stocks[t]
    return stocks, inflows

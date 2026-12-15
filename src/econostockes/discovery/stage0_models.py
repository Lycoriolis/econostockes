"""The synthetic M1 / M2 / M3 of the Stage 0 model-choice study (Task 5's gate worlds).

The structure, constants and priors of M2 and M3 are those of Task 5's synthetic gate
(tests/discovery/test_spectral_and_compare.py, its "M1" and "M3"), so the confusion rates
measured here read directly against its single-seed P(M3) = 0.806:
- M2: fluidnet Darcy on a fixed weighted K8 with kappa rho feedback, one AR(0.9) node contender
  and conservative edge noise, constant GDP dilution 0.015, substeps 1; theta = (kappa,
  log10 temperature), prior U(-0.6, 0) x U(-2, 0).
- M1: M2 plus homogeneous inertia tau (the Rung 3 ladder step); theta = (kappa, log10 T, tau),
  tau ~ U(0, 4) quarters (`stage0_design.TAU_PRIOR`). M2 is M1 at tau = 0 (nested pair).
- M3: VARX(1) J_t = a J_t-1 + d P x_t + P e_t, e ~ N(0, I), P the sector-mean projection (both
  families conserve the sector sum); theta = (a, d), prior U(-0.5, 0.95) x U(0, 2).
"""

import fluidnet
import numpy as np
from scipy import stats

from econostockes.discovery import stage0_design as design
from econostockes.discovery.compare import Prior, SimulatorModel

N = 8
T = 246
G = 0.015
P_PROJ = np.eye(N) - 1.0 / N


def _ar1(rng, shape, phi, sd=1.0):
    x = np.empty(shape)
    x[0] = rng.normal(scale=sd, size=shape[1:])
    for t in range(1, shape[0]):
        x[t] = phi * x[t - 1] + rng.normal(scale=sd * np.sqrt(1 - phi**2), size=shape[1:])
    return x


X_PATH = _ar1(np.random.default_rng(1001), (T + 1, N), 0.9)
ALPHA = np.linspace(-0.5, 0.5, N)
_c = np.random.default_rng(2024).uniform(0.2, 1.0, size=(N, N))
CONDUCTANCE = 0.3 * np.triu(_c, 1) + 0.3 * np.triu(_c, 1).T


def _fluid(theta: np.ndarray, rng: np.random.Generator, tau=None) -> np.ndarray:
    n = len(theta)
    if n == 0:
        return np.empty((0, T, N))
    seed = int(rng.integers(2**63))
    extra = {} if tau is None else {"tau": np.ascontiguousarray(tau)}
    _, inflows, _ = fluidnet.simulate_batch(
        np.zeros(N), np.zeros((T, N)), np.full(T, G),
        np.ascontiguousarray(np.broadcast_to(CONDUCTANCE, (T, N, N))), ALPHA,
        kappa=np.ascontiguousarray(theta[:, 0]), x_phi=np.ascontiguousarray(X_PATH[1:, :, None]),
        beta=np.array([1.0]),
        temperature=np.ascontiguousarray(np.broadcast_to(10.0 ** theta[:, 1, None, None],
                                                         (n, T, N))),
        substeps=1, seed=seed, batch=n, **extra)
    return inflows


def m2_simulate(theta: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    return _fluid(np.asarray(theta, dtype=float), rng)


def m1_simulate(theta: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    theta = np.asarray(theta, dtype=float)
    return _fluid(theta, rng, tau=theta[:, 2] if len(theta) else None)


def m3_simulate(theta: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    theta = np.asarray(theta, dtype=float)
    n = len(theta)
    a, d = theta[:, 0, None], theta[:, 1, None]
    x = X_PATH[1:]
    J = np.empty((n, T, N))
    prev = np.zeros((n, N))
    for t in range(T):
        prev = a * prev + d * (x[t] @ P_PROJ) + rng.normal(size=(n, N)) @ P_PROJ
        J[:, t] = prev
    return J


_KAPPA = stats.uniform(-0.6, 0.6)
_LOG_T = stats.uniform(-2.0, 2.0)
_TAU = stats.uniform(design.TAU_PRIOR[0], design.TAU_PRIOR[1] - design.TAU_PRIOR[0])
M1 = SimulatorModel("M1", Prior(("kappa", "log10_temperature", "tau"), (_KAPPA, _LOG_T, _TAU)),
                    m1_simulate)
M2 = SimulatorModel("M2", Prior(("kappa", "log10_temperature"), (_KAPPA, _LOG_T)), m2_simulate)
M3 = SimulatorModel("M3", Prior(("a", "d"), (stats.uniform(-0.5, 1.45), stats.uniform(0.0, 2.0))),
                    m3_simulate)
MODELS = (M1, M2, M3)

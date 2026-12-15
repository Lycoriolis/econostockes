"""The model-neutral, scale-free summary vector of Stage 4 (design §6 Stage 4, ruling R7).

ABC-SMC, the MMD and the log score compare models through this vector. It is computed from the
eight sector inflows J only (the primary target, ruling R24), so the same function applies to
data, to fluidnet and VARX rollouts and to the agent-model bank (M4 enters as summaries only).
Every entry is unchanged when J is multiplied by a positive constant, so a model in other units
(the agent model) is compared on shape, not on scale. Nothing is Darcy-specific.

Sector-label free (ruling R31): the agent model M4 has eight nodes but no Z.1 sector labels
(spec §9), so no entry may depend on which column is which sector. Per-sector quantities are
therefore sorted across sectors (their distribution, not their owners); the DMD eigenvalues and
the cross-correlation norms are invariant to a relabelling already (a sector permutation acts
on the 1-perp subspace as an orthogonal similarity). Permuting the columns of J leaves the
vector unchanged. Sector-specific comparisons belong to the spectral check (`spectral`), not
here.

Per member, with x_i = J_i minus its mean over the sample:
- lag1_autocorr_r (8): lag-1 autocorrelations sum x_t x_t-1 / sum x_t^2 of the sectors,
  sorted in decreasing order (r = rank): the distribution of per-sector relaxation. The relaxation time is -1/ln(r1) when 0 < r1 < 1 (`relaxation_times`);
  the summary keeps r1 itself because an anti-persistent flow (r1 <= 0, as a Darcy flow of a
  noisy stock gives) has no relaxation time.
- ar2_modulus_r, ar2_angle_r (16): the root of largest modulus of each sector's AR(2)
  x_t = a0 + a1 x_t-1 + a2 x_t-2 (OLS); modulus and |argument| in [0, pi] (0 for a positive
  real root, pi for a negative one). Sectors sorted by decreasing modulus, each angle kept with
  its modulus: the AR(2) root distribution.
- dmd_real_j, dmd_imag_j (7 + 7): real parts and |imaginary parts| of the eigenvalues of the
  one-delay DMD operator of the 1-perp projection (`spectral.member_operators`, intercept, no
  inputs, since the agent model has no Z.1 inputs), sorted by modulus. A weighted Euclidean
  distance on them is a spectral (eigenvalue) distance between operators. Real and imaginary
  parts, not modulus and argument: the argument of a near-zero eigenvalue is arbitrary, and it
  jumped by up to pi between rollouts of one model (seen in the first model-choice run).
- cross_corr_lag0_rms (1): the root mean square of the contemporaneous correlations between
  distinct sectors. (Not their mean: when the eight inflows sum to zero, the mean is fixed
  near -1/7 by that identity, and a weight from its tiny pilot spread amplified noise.)
- cross_corr_lag{l}_rms (one per lag in `lags`): the root mean square of the lag-l
  cross-correlations corr(J_i,t, J_j,t-l) between distinct sectors (normalised lagged
  autocovariances: cross-sector autocovariance ratios).

A member with a non-finite value anywhere gets an all-NaN row (a failed rollout); ABC rejects
it. These are the candidate summaries; Stage 0 freezes the function and its weights.
"""

from collections.abc import Sequence

import numpy as np

from econostockes.discovery.spectral import member_operators

N_SECTORS = 8
SUMMARY_LAGS = (1, 2, 4)

__all__ = ["SUMMARY_LAGS", "flow_summaries", "relaxation_times", "summary_names"]


def summary_names(lags: Sequence[int] = SUMMARY_LAGS) -> list[str]:
    n, k = N_SECTORS, N_SECTORS - 1
    return ([f"lag1_autocorr_r{i}" for i in range(n)] + [f"ar2_modulus_r{i}" for i in range(n)]
            + [f"ar2_angle_r{i}" for i in range(n)] + [f"dmd_real_{j}" for j in range(k)]
            + [f"dmd_imag_{j}" for j in range(k)] + ["cross_corr_lag0_rms"]
            + [f"cross_corr_lag{lag}_rms" for lag in lags])


def _lag1(x: np.ndarray) -> np.ndarray:
    """(B, 8) lag-1 autocorrelations of demeaned (B, T, 8) series."""
    return (x[:, 1:] * x[:, :-1]).sum(axis=1) / (x**2).sum(axis=1)


def _ar2_roots(J: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Modulus and |argument| of the dominant root of each sector's AR(2) with intercept."""
    y, x1, x2 = J[:, 2:], J[:, 1:-1], J[:, :-2]
    X = np.stack([np.ones_like(y), x1, x2], axis=-1)                   # (B, T-2, 8, 3)
    XtX = np.einsum("btsi,btsj->bsij", X, X)
    Xty = np.einsum("btsi,bts->bsi", X, y)
    coef = np.linalg.solve(XtX, Xty[..., None])[..., 0]
    a1, a2 = coef[..., 1], coef[..., 2]
    disc = a1**2 + 4 * a2
    sq = np.sqrt(np.abs(disc))
    big = np.where(np.abs(a1 + sq) >= np.abs(a1 - sq), a1 + sq, a1 - sq) / 2
    modulus = np.where(disc >= 0, np.abs(big), np.sqrt(np.abs(a2)))
    cos = np.clip(a1 / (2 * np.sqrt(np.abs(a2)) + (disc >= 0)), -1, 1)
    angle = np.where(disc >= 0, np.where(big >= 0, 0.0, np.pi), np.arccos(cos))
    return modulus, angle


def _cross(x: np.ndarray, lags: Sequence[int]) -> np.ndarray:
    """(B, 1 + len(lags)): rms lag-0 and lag-l correlations between distinct sectors."""
    T = x.shape[1]
    sd = np.sqrt((x**2).mean(axis=1))                                    # (B, 8)
    off = ~np.eye(N_SECTORS, dtype=bool)
    out = []
    c0 = np.einsum("bti,btj->bij", x, x) / T / (sd[:, :, None] * sd[:, None, :])
    out.append(np.sqrt((c0[:, off] ** 2).mean(axis=1)))
    for lag in lags:
        cl = np.einsum("bti,btj->bij", x[:, lag:], x[:, :T - lag]) / T
        cl /= sd[:, :, None] * sd[:, None, :]
        out.append(np.sqrt((cl[:, off] ** 2).mean(axis=1)))
    return np.stack(out, axis=1)


def flow_summaries(J: np.ndarray, *, lags: Sequence[int] = SUMMARY_LAGS) -> np.ndarray:
    """Summary vectors of J (T, 8) -> (K,) or (members, T, 8) -> (members, K)."""
    J = np.asarray(J, dtype=float)
    single = J.ndim == 2
    Jb = J[None] if single else J
    if Jb.ndim != 3 or Jb.shape[2] != N_SECTORS:
        raise ValueError(f"J must be (T, {N_SECTORS}) or (members, T, {N_SECTORS})")
    if Jb.shape[1] <= 2 * max(max(lags), 2) + 10:
        raise ValueError("series too short for the summaries")
    out = np.full((len(Jb), len(summary_names(lags))), np.nan)
    good = np.isfinite(Jb).all(axis=(1, 2))
    if good.any():
        Jg = Jb[good]
        x = Jg - Jg.mean(axis=1, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            r1 = _lag1(x)
            mod, ang = _ar2_roots(Jg)
            eig = np.linalg.eigvals(member_operators(Jg))
            order = np.argsort(-np.abs(eig), axis=1, kind="stable")
            eig = np.take_along_axis(eig, order, axis=1)
            cross = _cross(x, lags)
        r1 = -np.sort(-r1, axis=1)
        by_mod = np.argsort(-mod, axis=1, kind="stable")
        mod = np.take_along_axis(mod, by_mod, axis=1)
        ang = np.take_along_axis(ang, by_mod, axis=1)
        out[good] = np.hstack([r1, mod, ang, eig.real, np.abs(eig.imag), cross])
    return out[0] if single else out


def relaxation_times(J: np.ndarray) -> np.ndarray:
    """Per-sector e-folding times -1/ln(r1) in quarters (NaN where r1 <= 0, inf at r1 >= 1)."""
    J = np.asarray(J, dtype=float)
    Jb = J[None] if J.ndim == 2 else J
    x = Jb - Jb.mean(axis=1, keepdims=True)
    r1 = _lag1(x)
    with np.errstate(divide="ignore", invalid="ignore"):
        tau = np.where(r1 <= 0, np.nan, np.where(r1 >= 1, np.inf, -1.0 / np.log(r1)))
    return tau[0] if J.ndim == 2 else tau

"""Stage 3 spectral check: input-conditioned DMDc (InputDSA) on the 1-perp subspace of J (design
§6 Stage 3, ruling of Task 5).

Projection. The eight sector inflows J_t are projected on the 7-D subspace orthogonal to the
all-ones direction, z_t = U' J_t, with U the fixed orthonormal Helmert basis `ONES_COMPLEMENT`
(8 x 7). This removes the eight-sector sum (the Z.1 discrepancy carried by the slack node), so
only the exchanges between sectors are analysed. The basis is fixed, so operators of different
data sets live in the same "sector" coordinates and can be compared entry by entry.

Model (DMD with control, Proctor, Brunton & Kutz 2016), with d delays:
    x_t = [z_t, z_t-1, ..., z_t-d+1]   (7d)
    x_t+1 = A x_t + B u_t + c + e_t.
`inputs[t]` (u_t) drives the step from t to t+1: the caller aligns and lags it (for the fluid
law, the contender rows used in quarter t+1, S_t, ...). The exogenous inputs are separated by
fitting B jointly with A (one least-squares fit), so A describes only the internal dynamics; an
intercept c (on by default) absorbs the constant inflows (static sector roles). Without
`rank` the fit stays in sector coordinates; with `rank` = r the delay states are first reduced to
their r leading (centred) singular directions (HAVOK-style), and A is r x r in data-dependent
coordinates, so only basis-free distances apply.

Valid range (ruling R25). Leading rows where J or an input is not finite (a contender that
starts later) are dropped; the fit uses the common valid span. A non-finite value after that
start raises ValueError (no zero filling). The last input row is never used and may be NaN.
Batches (members, T, 8) are pooled into one fit: each member contributes its own regression
pairs, and no pair crosses a member boundary. A model's operator is the DMDc of its simulated
trajectories under the same inputs: the same estimator on both sides, so its finite-sample bias
(for instance from moving-average noise) is shared.

Report (`spectral_report`): eigenvalues sorted by modulus, complex pairs, the continuous-time
rates s = log(lambda) per quarter, relaxation times -1/Re(s) and periods 2 pi/|Im(s)|. Embeddable
means A has a real principal logarithm G (A = expm(G)), which holds when no eigenvalue lies on
the closed negative real axis. (Culver 1966: a non-principal real logarithm also exists when
every negative real eigenvalue has Jordan blocks in pairs; that needs exactly repeated negative
eigenvalues, which an estimated operator does not have.)

Reading the report. Under small flow-to-stock feedback the reciprocal fluid law has real roots
(spec §6), but the DMDc estimate of J's operator does not inherit them: a Darcy flow of a noisy
stock carries near-unit moving-average noise, J_t = ((1-g)I + kappa L) J_t-1 + ... + e_t -
(1-g) e_t-1, which biases the one-delay operator and produces complex pairs (the tests'
reciprocal path-graph world, with no circulation and no inertia, gave 2 complex pairs and
moduli 0.11-0.50 against law eigenvalues 0.6-0.97). So the data's complex pairs, negative real
eigenvalues or embeddability prove nothing alone. `spectral_reference` applies the same
estimator to model rollouts or surrogates and reports where the data verdict falls in their
distribution; only a data value outside that distribution is evidence (for instance of
non-reciprocal circulation or long inertia when the reference model has neither).

Distances (`operator_distance`):
- "frobenius": ||A_a - A_b||_F in sector coordinates; sees which sector does what, so a
  relabelling of sectors counts. With `include_input`, ||B_a - B_b||_F is added in quadrature.
- "procrustes": the DSA shape distance min over orthogonal C of ||A_a - C A_b C'||_F (Ostrow et
  al. 2023), plus ||B_a - C B_b||_F with `include_input` (InputDSA). Invariant to an orthogonal
  change of state coordinates. Minimised by Riemannian gradient descent on O(k) with polar
  retraction from the identity, from the eigenvector alignment of the symmetric parts (which
  recovers an exact orthogonal relabelling) and from `n_starts - 2` random orthogonal starts
  (fixed seed); a local minimiser, so it is an upper bound of the true distance.
- "spectral": the 1-Wasserstein distance between the two eigenvalue sets in the complex plane
  (optimal matching, mean |lambda_i - mu_pi(i)|); invariant to any similarity transform.

Surrogates (`surrogate_operator_test`): the data operator against operators fitted to surrogate
series (for example J with its cross-sector and input coupling destroyed, inputs held). The
statistic is the mean distance to the surrogate operators; each surrogate's null value is its
mean distance to the other surrogates. `nulls.null_test` decides.

Pure NumPy/SciPy (no dsa-metric dependency).
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy import linalg
from scipy.optimize import linear_sum_assignment

from econostockes.discovery.nulls import NullTest, null_test

N_SECTORS = 8
DISTANCES = ("frobenius", "procrustes", "spectral")

__all__ = ["DISTANCES", "DMDcFit", "ONES_COMPLEMENT", "SpectralReference", "SpectralReport",
           "fit_dmdc", "member_operators", "ones_complement_basis", "operator_distance",
           "project_ones_complement", "spectral_reference", "spectral_report",
           "surrogate_operator_test"]


def ones_complement_basis(n: int = N_SECTORS) -> np.ndarray:
    """(n, n-1) orthonormal Helmert basis of the subspace orthogonal to the all-ones vector."""
    U = np.zeros((n, n - 1))
    for k in range(1, n):
        U[:k, k - 1] = 1.0
        U[k, k - 1] = -k
        U[:, k - 1] /= np.sqrt(k * (k + 1))
    return U


ONES_COMPLEMENT = ones_complement_basis()


def project_ones_complement(J: np.ndarray) -> np.ndarray:
    """(..., 8) sector inflows -> (..., 7) coordinates in the 1-perp subspace."""
    J = np.asarray(J, dtype=float)
    if J.shape[-1] != N_SECTORS:
        raise ValueError(f"J must have {N_SECTORS} sector columns (slack excluded), "
                         f"got {J.shape[-1]}")
    return J @ ONES_COMPLEMENT


@dataclass(frozen=True, eq=False)
class DMDcFit:
    """x_t+1 = A x_t + B u_t + intercept, in sector (1-perp x delays) or reduced coordinates.

    basis maps the (7 delays) delay state to the fit coordinates (x = basis' (state - centre));
    `start` is the first row of the common valid span; n_obs counts regression pairs over all
    members.
    """

    A: np.ndarray
    B: np.ndarray
    intercept: np.ndarray | None
    delays: int
    rank: int | None
    coordinates: str
    basis: np.ndarray
    centre: np.ndarray
    eigenvalues: np.ndarray
    residual_cov: np.ndarray
    n_obs: int
    n_members: int
    start: int


def _valid_start(J: np.ndarray, u: np.ndarray | None) -> int:
    """First row from which J and the used input rows are finite in every member."""
    ok = np.isfinite(J).all(axis=(0, 2))
    if u is not None:
        ok_u = np.isfinite(u).all(axis=(0, 2))
        ok_u[-1] = True                                  # the last input row is never used
        ok &= ok_u
    if not ok.any():
        raise ValueError("no finite row in J and inputs")
    start = int(np.argmax(ok))
    if not ok[start:].all():
        raise ValueError("J or inputs are not finite at an interior row after the valid span "
                         "starts (no zero filling)")
    return start


def _as_batch(x: np.ndarray, name: str) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 2:
        return x[None]
    if x.ndim != 3:
        raise ValueError(f"{name} must be (T, k) or (members, T, k)")
    return x


def _delay_pairs(z: np.ndarray, u: np.ndarray | None, delays: int):
    """Stacked delay states X (n, 7d), next states Y (n, 7d) and inputs U (n, m)."""
    members, length, k = z.shape
    rows = np.arange(delays - 1, length - 1)
    if len(rows) == 0:
        raise ValueError("series too short for the delays")
    state = np.concatenate([z[:, rows - lag] for lag in range(delays)], axis=2)
    nxt = np.concatenate([z[:, rows + 1 - lag] for lag in range(delays)], axis=2)
    X = state.reshape(-1, k * delays)
    Y = nxt.reshape(-1, k * delays)
    U = None if u is None else u[:, rows].reshape(-1, u.shape[2])
    return X, Y, U


def fit_dmdc(J: np.ndarray, inputs: np.ndarray | None = None, *, delays: int,
             rank: int | None = None, intercept: bool = True) -> DMDcFit:
    """Input-conditioned DMD of the 1-perp projection of J (T, 8) or (members, T, 8).

    inputs: (T, m) or (members, T, m), or None; inputs[t] drives the step t -> t+1. A shared
    (T, m) input is broadcast to every member.
    """
    if delays < 1:
        raise ValueError("delays must be >= 1")
    Jb = _as_batch(J, "J")
    if Jb.shape[2] != N_SECTORS:
        raise ValueError(f"J must have {N_SECTORS} sector columns (slack excluded)")
    ub = None
    if inputs is not None:
        ub = _as_batch(inputs, "inputs")
        if ub.shape[1] != Jb.shape[1]:
            raise ValueError("inputs and J need the same number of rows")
        ub = np.broadcast_to(ub, (Jb.shape[0],) + ub.shape[1:])
    start = _valid_start(Jb, ub)
    z = project_ones_complement(Jb[:, start:])
    X, Y, U = _delay_pairs(z, None if ub is None else ub[:, start:], delays)
    dim = X.shape[1]
    if rank is None:
        basis, centre, coords = np.eye(dim), np.zeros(dim), "sector"
    else:
        if not 1 <= rank <= dim:
            raise ValueError(f"rank must be in 1..{dim}")
        centre = X.mean(axis=0)
        basis = linalg.svd(X - centre, full_matrices=False)[2][:rank].T
        coords = "reduced"
    Xr, Yr = (X - centre) @ basis, (Y - centre) @ basis
    m = 0 if U is None else U.shape[1]
    design = [Xr] + ([U] if m else []) + ([np.ones((len(Xr), 1))] if intercept else [])
    D = np.hstack(design)
    if len(D) <= D.shape[1]:
        raise ValueError(f"{len(D)} regression pairs for {D.shape[1]} regressors")
    coef, *_ = linalg.lstsq(D, Yr)
    k = Xr.shape[1]
    A, B = coef[:k].T, coef[k:k + m].T
    c = coef[k + m].copy() if intercept else None
    resid = Yr - D @ coef
    eig = linalg.eigvals(A)
    eig = eig[np.lexsort((-eig.imag, -np.abs(eig)))]
    return DMDcFit(A=A, B=B, intercept=c, delays=delays, rank=rank, coordinates=coords,
                   basis=basis, centre=centre, eigenvalues=eig,
                   residual_cov=resid.T @ resid / len(resid), n_obs=len(D),
                   n_members=Jb.shape[0], start=start)


def member_operators(J: np.ndarray) -> np.ndarray:
    """(members, 7, 7) one-delay DMD operators of each member, with an intercept, no inputs.

    J (members, T, 8) must be finite; the fit of member b is fit_dmdc(J[b], delays=1).A.
    """
    z = project_ones_complement(_as_batch(J, "J"))
    X = np.concatenate([z[:, :-1], np.ones(z.shape[:1] + (z.shape[1] - 1, 1))], axis=2)
    Y = z[:, 1:]
    XtX = np.einsum("bti,btj->bij", X, X)
    XtY = np.einsum("bti,btj->bij", X, Y)
    try:
        coef = np.linalg.solve(XtX, XtY)
    except np.linalg.LinAlgError:
        coef = np.linalg.pinv(XtX) @ XtY
    return np.swapaxes(coef[:, :-1], 1, 2)


# --- the spectral report ------------------------------------------------------------------------

@dataclass(frozen=True, eq=False)
class SpectralReport:
    """Eigen-structure of a discrete operator per quarter (sorted by modulus, descending).

    rates = log(lambda) (principal); relaxation_times = -1/Re(rate) (inf for |lambda| = 1,
    negative for growing modes); periods = 2 pi / |Im(rate)| (inf for real eigenvalues).
    generator: the real principal logarithm when `embeddable`, else None.
    """

    eigenvalues: np.ndarray
    rates: np.ndarray
    relaxation_times: np.ndarray
    periods: np.ndarray
    n_complex_pairs: int
    n_negative_real: int
    n_unstable: int
    embeddable: bool
    generator: np.ndarray | None


def spectral_report(fit_or_operator, *, imag_tol: float = 1e-9) -> SpectralReport:
    """Eigenvalues, complex pairs and continuous-time embeddability of A (or a DMDcFit's A).

    An eigenvalue is real when |Im| <= imag_tol * max(1, |lambda|).
    """
    A = fit_or_operator.A if isinstance(fit_or_operator, DMDcFit) else np.asarray(fit_or_operator)
    eig = linalg.eigvals(A)
    eig = eig[np.lexsort((-eig.imag, -np.abs(eig)))]
    real = np.abs(eig.imag) <= imag_tol * np.maximum(1.0, np.abs(eig))
    singular = np.abs(eig) <= imag_tol
    negative = real & (eig.real < 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        rates = np.log(np.where(singular, np.nan, eig).astype(complex))
        relax = np.where(rates.real == 0, np.inf, -1.0 / rates.real)
        periods = np.where(real, np.inf, 2 * np.pi / np.abs(rates.imag))
    embeddable = not (negative.any() or singular.any())
    generator = None
    if embeddable:
        G = linalg.logm(A)
        generator = np.real(G) if np.iscomplexobj(G) else G
    return SpectralReport(eigenvalues=eig, rates=rates, relaxation_times=relax, periods=periods,
                          n_complex_pairs=int((~real).sum() // 2),
                          n_negative_real=int(negative.sum()),
                          n_unstable=int((np.abs(eig) >= 1).sum()), embeddable=embeddable,
                          generator=generator)


@dataclass(frozen=True, eq=False)
class SpectralReference:
    """The data's spectral verdict against the same estimator on reference fits.

    Arrays have one entry per reference fit (model rollouts or surrogates, each fitted alone
    exactly like the data). p values are upper-tail rank p values,
    (1 + #{reference >= data}) / (n + 1); `embeddable_share` is the share of embeddable
    references. eigenvalues (n, k) are sorted by modulus like the data's.
    """

    observed: SpectralReport
    n_complex_pairs: np.ndarray
    n_negative_real: np.ndarray
    n_unstable: np.ndarray
    embeddable: np.ndarray
    eigenvalues: np.ndarray
    p_complex_pairs: float
    p_negative_real: float
    embeddable_share: float


def spectral_reference(observed: DMDcFit, references: Sequence[DMDcFit], *,
                       imag_tol: float = 1e-9) -> SpectralReference:
    """Where the data's complex pairs, negative roots and embeddability fall among references."""
    if len(references) < 2:
        raise ValueError("need at least 2 reference fits")
    if any(r.A.shape != observed.A.shape for r in references):
        raise ValueError("reference fits must have the data fit's shape (same delays and rank)")
    obs = spectral_report(observed, imag_tol=imag_tol)
    reps = [spectral_report(r, imag_tol=imag_tol) for r in references]
    n = len(reps)
    cp = np.array([r.n_complex_pairs for r in reps])
    neg = np.array([r.n_negative_real for r in reps])
    rank_p = lambda ref, val: float((1 + (ref >= val).sum()) / (n + 1))
    return SpectralReference(
        observed=obs, n_complex_pairs=cp, n_negative_real=neg,
        n_unstable=np.array([r.n_unstable for r in reps]),
        embeddable=np.array([r.embeddable for r in reps]),
        eigenvalues=np.array([r.eigenvalues for r in reps]),
        p_complex_pairs=rank_p(cp, obs.n_complex_pairs),
        p_negative_real=rank_p(neg, obs.n_negative_real),
        embeddable_share=float(np.mean([r.embeddable for r in reps])))


# --- distances between operators ----------------------------------------------------------------

def _polar(M: np.ndarray) -> np.ndarray:
    U, _, Vt = linalg.svd(M)
    return U @ Vt


def _procrustes_objective(C, A1, A2, B1, B2):
    R = A1 @ C - C @ A2
    f = float((R**2).sum())
    grad = 2 * (A1.T @ R - R @ A2.T)
    if B1 is not None:
        Q = B1 - C @ B2
        f += float((Q**2).sum())
        grad -= 2 * Q @ B2.T
    return f, grad


def _eigen_start(A1, A2, B1, B2) -> np.ndarray:
    """C = V1 D V2' aligning the eigenvectors of the symmetric parts, signs D chosen best.

    If A1 = Q A2 Q' with distinct eigenvalues of the symmetric part, Q is one of these C, so an
    orthogonal relabelling is found exactly. Signs: all 2^k patterns for k <= 10, otherwise
    greedy single flips until none improves.
    """
    V1 = linalg.eigh(0.5 * (A1 + A1.T))[1]
    V2 = linalg.eigh(0.5 * (A2 + A2.T))[1]
    k = len(A1)
    f = lambda d: _procrustes_objective((V1 * d) @ V2.T, A1, A2, B1, B2)[0]
    if k <= 10:
        signs = 1 - 2 * ((np.arange(2**k)[:, None] >> np.arange(k)) & 1)
        d = signs[int(np.argmin([f(row) for row in signs]))]
    else:
        d, best, improved = np.ones(k), None, True
        best = f(d)
        while improved:
            improved = False
            for i in range(k):
                d[i] = -d[i]
                val = f(d)
                if val < best:
                    best, improved = val, True
                else:
                    d[i] = -d[i]
    return (V1 * d) @ V2.T


def _procrustes(A1, A2, B1, B2, n_starts: int, seed: int, max_iter: int = 2000) -> float:
    k = len(A1)
    rng = np.random.default_rng(seed)
    starts = [np.eye(k), _eigen_start(A1, A2, B1, B2)]
    starts += [linalg.qr(rng.normal(size=(k, k)))[0] for _ in range(n_starts - 2)]
    best = np.inf
    for C in starts:
        f, g = _procrustes_objective(C, A1, A2, B1, B2)
        step = 1.0
        for _ in range(max_iter):
            if f <= 1e-30:
                break
            rgrad = g - C @ g.T @ C                     # Riemannian gradient (times 2) on O(k)
            if np.sqrt((rgrad**2).sum()) <= 1e-14 * max(1.0, f):
                break
            while step > 1e-16:
                Cn = _polar(C - step * rgrad)
                fn, gn = _procrustes_objective(Cn, A1, A2, B1, B2)
                if fn < f:
                    break
                step *= 0.5
            if step <= 1e-16:
                break
            improvement = f - fn
            C, f, g = Cn, fn, gn
            step *= 2.0
            if improvement <= 1e-15 * max(f, 1e-300):
                break
        best = min(best, f)
    return float(np.sqrt(max(best, 0.0)))


def operator_distance(a: DMDcFit, b: DMDcFit, *, kind: str, include_input: bool = False,
                      n_starts: int = 8, seed: int = 0) -> float:
    """Distance between two DMDc operators (see the module docstring for the three kinds)."""
    if kind not in DISTANCES:
        raise ValueError(f"kind must be one of {DISTANCES}")
    if a.A.shape != b.A.shape:
        raise ValueError(f"operators differ in shape: {a.A.shape} vs {b.A.shape}")
    if include_input and a.B.shape != b.B.shape:
        raise ValueError("input operators differ in shape (fit both with the same inputs)")
    if kind == "spectral":
        if include_input:
            raise ValueError("the spectral distance compares eigenvalues of A only")
        cost = np.abs(a.eigenvalues[:, None] - b.eigenvalues[None, :])
        rows, cols = linear_sum_assignment(cost)
        return float(cost[rows, cols].mean())
    if kind == "frobenius":
        if a.coordinates != "sector" or b.coordinates != "sector":
            raise ValueError("the frobenius distance needs both fits in sector coordinates "
                             "(rank=None)")
        sq = ((a.A - b.A) ** 2).sum()
        if include_input:
            sq += ((a.B - b.B) ** 2).sum()
        return float(np.sqrt(sq))
    if n_starts < 2:
        raise ValueError("n_starts must be >= 2 (identity and eigenvector alignment)")
    B1, B2 = (a.B, b.B) if include_input else (None, None)
    return _procrustes(a.A, b.A, B1, B2, n_starts, seed)


def surrogate_operator_test(observed: DMDcFit, surrogates: Sequence[DMDcFit], *, kind: str,
                            quantile: float, include_input: bool = False,
                            **distance_kwargs) -> NullTest:
    """Is the data operator atypical among surrogate operators?

    observed statistic: mean distance from the data operator to the surrogates; null: for each
    surrogate, its mean distance to the other surrogates. beats = observed above the quantile.
    """
    n = len(surrogates)
    if n < 3:
        raise ValueError("need at least 3 surrogates")
    dist = lambda x, y: operator_distance(x, y, kind=kind, include_input=include_input,
                                          **distance_kwargs)
    obs = float(np.mean([dist(observed, s) for s in surrogates]))
    pair = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            pair[i, j] = pair[j, i] = dist(surrogates[i], surrogates[j])
    null = pair.sum(axis=1) / (n - 1)
    return null_test(obs, null, quantile=quantile)

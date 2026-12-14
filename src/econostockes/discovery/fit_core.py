"""Internals of the flux-ladder fits: design assembly, penalty scales, the penalised bilinear
solver and the block bootstrap. Methods: `econostockes.discovery.fit`.
"""

import math
from dataclasses import dataclass

import numpy as np

from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.panel import ERAS, FIT_END, DiscoveryPanel, quarter_index

_MAX_ITER = 500
_TOL = 1e-10
MIN_ERA_QUARTERS = 12   # an era cut shorter than this by the sample start is refused


# --- design -------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Design:
    quarters: list[str]
    y: np.ndarray       # (T, n) J / scale
    scale: float
    basis: np.ndarray   # (T, n, P): n-1 alpha columns, then the potential contenders
    cond: np.ndarray    # (M, T, n, n): baseline weights, then the conductance contenders
    G: np.ndarray       # (M, T, n, P) inflow per unit coefficient
    phi_names: list[str]
    c_names: list[str]
    penalty: "Penalty"
    weights: np.ndarray  # (n, n) the w_ij of the contender set

    @property
    def n_alpha(self) -> int:
        return self.y.shape[1] - 1


def check_window(panel: DiscoveryPanel, contenders: ContenderSet) -> None:
    last = quarter_index(FIT_END)
    if any(quarter_index(q) > last for q in [*panel.quarters, *contenders.quarters]):
        raise RuntimeError(f"panel holds holdout quarters (after {FIT_END}); fits use the fit "
                           "window only")
    if list(contenders.quarters) != list(panel.quarters):
        raise ValueError("contenders and panel are on different quarters")


def slot_names(contenders: ContenderSet, slot: str, names) -> list[str]:
    if names is None:
        return [k for k, s in contenders.slots.items() if s == slot]
    wrong = [k for k in names if contenders.slots.get(k) != slot]
    if wrong:
        raise ValueError(f"not {slot} contenders: {wrong}")
    return list(names)


def contender_weights(contenders: ContenderSet, n: int) -> np.ndarray:
    """The w_ij the edge contenders were built with (1 off the diagonal if none recorded)."""
    return check_weights(getattr(contenders, "weights", None), n)


def check_weights(weights, n: int) -> np.ndarray:
    if weights is None:
        return np.ones((n, n)) - np.eye(n)
    w = np.asarray(weights, dtype=float)
    if (w.shape != (n, n) or not np.isfinite(w).all() or not np.array_equal(w, w.T)
            or (w < 0).any() or (np.diag(w) != 0).any()):
        raise ValueError("weights must be symmetric, non-negative and zero on the diagonal")
    return w


def node_flux(cond: np.ndarray, x: np.ndarray) -> np.ndarray:
    """sum_j c_ij (x_j - x_i) for cond (T, n, n) and x (T, n)."""
    return np.einsum("tij,tj->ti", cond, x) - cond.sum(axis=2) * x


def assemble(panel, contenders, phi_names, c_names, start_names=()) -> Design:
    """The sample from the first quarter where every named contender exists to the end.

    The baseline conductance is the contender set's own w_ij, the weights its edge contenders
    already carry, so c = theta_0 w + sum theta_m C_m has a single source of w.
    """
    check_window(panel, contenders)
    n = len(panel.sectors)
    used = [*phi_names, *c_names, *start_names]
    first = contenders.common_valid_range(used)[0] if used else panel.quarters[0]
    start = panel.quarters.index(first)
    J = np.asarray(panel.J[start:, :n], dtype=float)
    t = len(J)
    scale = float(np.sqrt(np.mean(J**2)))
    if not scale > 0:
        raise ValueError("J is zero on the sample")
    alpha_basis = np.vstack([np.eye(n - 1), -np.ones(n - 1)])
    columns = [np.broadcast_to(alpha_basis, (t, n, n - 1))]
    columns += [np.asarray(contenders[k][start:], dtype=float)[:, :, None] for k in phi_names]
    basis = np.concatenate(columns, axis=2)
    off = ~np.eye(n, dtype=bool)
    weights = contender_weights(contenders, n)
    cond = [np.broadcast_to(weights, (t, n, n))]
    cond += [np.where(off, np.asarray(contenders[k][start:], dtype=float), 0.0) for k in c_names]
    cond = np.stack(cond)
    if not (np.isfinite(basis).all() and np.isfinite(cond).all() and np.isfinite(J).all()):
        raise ValueError("non-finite values on the sample")
    if (cond < 0).any():
        raise ValueError("conductance contenders must be non-negative")
    G = np.einsum("mtij,tjp->mtip", cond, basis) - cond.sum(axis=3)[..., None] * basis[None]
    penalty = penalty_scales(G[0], cond, n - 1)
    return Design(quarters=list(panel.quarters[start:]), y=J / scale, scale=scale, basis=basis,
                  cond=cond, G=G, phi_names=list(phi_names), c_names=list(c_names),
                  penalty=penalty, weights=weights)


def residual_rms(x: np.ndarray, span: np.ndarray) -> float:
    """rms of the part of x (R,) not explained by the columns of span (R, k)."""
    coef = np.linalg.lstsq(span, x, rcond=None)[0]
    return float(np.sqrt(np.mean((x - span @ coef)**2)))


def penalty_scales(g_base: np.ndarray, cond: np.ndarray, n_alpha: int) -> Penalty:
    """Penalty weights from the parts of each column the unpenalised terms cannot carry.

    A potential contender is weighed by the rms of its inflow at c = w beyond what alpha can
    absorb; a conductance contender by the rms of its edge values beyond the baseline w. The
    potential penalty is scaled by the conductance level, so it also takes the plain rms.
    """
    flat = g_base.reshape(-1, g_base.shape[-1])
    phi = np.zeros(flat.shape[1])
    phi[n_alpha:] = [residual_rms(flat[:, k], flat[:, :n_alpha])
                     for k in range(n_alpha, flat.shape[1])]
    off = ~np.eye(cond.shape[-1], dtype=bool)
    edges = cond[:, :, off].reshape(len(cond), -1)
    level = np.sqrt(np.mean(edges**2, axis=1))
    spread = np.array([level[0]] + [residual_rms(e, edges[0][:, None]) for e in edges[1:]])
    # inflow sum_j w_ij (phi_j - phi_i) of iid unit-variance phi: variance
    # sum_j w_ij^2 + (sum_j w_ij)^2 at node i; s_hat is its rms over nodes and quarters.
    w = cond[0]
    s_hat = math.sqrt(float(np.mean(np.sum(w**2, axis=2) + np.sum(w, axis=2)**2)))
    # Both inflow scales are per unit of conductance level (divided by the rms of w), so that
    # rescaling every conductance, a change of units, leaves the penalties unchanged.
    return Penalty(phi=phi / level[0], level=level, excess=spread, s_hat=s_hat / level[0])


def check_bagging(n_bags: int, block_len: int) -> None:
    if n_bags < 1 or block_len < 1:
        raise ValueError(f"n_bags and block_len must be >= 1 (got {n_bags}, {block_len})")


def block_bootstrap(t: int, block_len: int, rng: np.random.Generator) -> np.ndarray:
    """Moving-block bootstrap of t quarter indices (blocks of block_len, cut to t)."""
    if block_len < 1:
        raise ValueError(f"block_len must be >= 1 (got {block_len})")
    block_len = min(block_len, t)
    starts = rng.integers(0, t - block_len + 1, size=-(-t // block_len))
    return (starts[:, None] + np.arange(block_len)).ravel()[:t]


def era_rows(quarters: list[str]) -> list[tuple[list[str], np.ndarray]]:
    """Each era of ERAS cut to the sample: ([first, last], rows). Too short a cut raises."""
    keys = np.array([quarter_index(q) for q in quarters])
    out = []
    for first, last in ERAS:
        rows = np.flatnonzero((keys >= quarter_index(first)) & (keys <= quarter_index(last)))
        if 0 < len(rows) < MIN_ERA_QUARTERS:
            raise ValueError(f"era {first}-{last} keeps only {len(rows)} quarters of the sample "
                             f"(minimum {MIN_ERA_QUARTERS})")
        if len(rows):
            out.append(([quarters[rows[0]], quarters[rows[-1]]], rows))
    return out


# --- the penalised bilinear solver --------------------------------------------------------------

def _support_step(H, g, lam, nonneg, x):
    """Active-set step on the support and signs of x: (new x, True if it is optimal).

    Solves the problem with the zero coordinates held at zero and the signs fixed. If a sign
    would flip, moves toward that solution until the first coordinate reaches zero instead.
    """
    on = x != 0
    sign = np.sign(x)
    z = np.zeros(len(x))
    if on.any():
        try:
            z[on] = np.linalg.solve(H[np.ix_(on, on)], g[on] - lam[on] * sign[on])
        except np.linalg.LinAlgError:
            return x, False
        flipped = on & (np.sign(z) != sign)
        if flipped.any():
            ratio = x[flipped] / (x[flipped] - z[flipped])
            k = np.flatnonzero(flipped)[np.argmin(ratio)]
            x = x + ratio.min() * (z - x)
            x[k] = 0.0
            return x, False
    grad = g - H @ z
    slack = 1e-10 * (1.0 + np.abs(g).max())
    off = ~on
    return z, not (np.where(nonneg, grad, np.abs(grad))[off] > lam[off] + slack).any()


def _cd(H, g, lam, nonneg, x, sweeps=5000, tol=1e-13):
    """Minimise 1/2 x'Hx - g'x + sum lam_k |x_k| (x_k >= 0 where nonneg).

    Coordinate descent sweeps find the support (and add coordinates that violate the KKT
    conditions); active-set steps on the support finish it exactly.
    """
    x = np.array(x, dtype=float)
    d = np.diag(H)
    for _ in range(sweeps):
        change = 0.0
        for k in range(len(x)):
            if d[k] <= 0:
                x[k] = 0.0
                continue
            r = g[k] - H[k] @ x + d[k] * x[k]
            if nonneg[k]:
                new = max(r - lam[k], 0.0) / d[k]
            else:
                new = math.copysign(max(abs(r) - lam[k], 0.0), r) / d[k]
            change = max(change, abs(new - x[k]))
            x[k] = new
        if change <= tol * (1.0 + np.abs(x).max()):
            break
        for _ in range(len(x) + 1):
            x, optimal = _support_step(H, g, lam, nonneg, x)
            if optimal:
                return x
            if not np.any(x):
                break
    return x


def penalised_qp(H, g, lam, nonneg, x0):
    """Same problem; unpenalised free coordinates are solved exactly, the rest by descent."""
    free = (lam == 0) & ~nonneg
    rest = ~free
    x = np.zeros(len(g))
    if not rest.any():
        return np.linalg.pinv(H) @ g
    if free.any():
        inv = np.linalg.pinv(H[np.ix_(free, free)])
        cross = H[np.ix_(rest, free)]
        x[rest] = _cd(H[np.ix_(rest, rest)] - cross @ inv @ cross.T,
                      g[rest] - cross @ inv @ g[free], lam[rest], nonneg[rest], x0[rest])
        x[free] = inv @ (g[free] - cross.T @ x[rest])
    else:
        x[:] = _cd(H, g, lam, nonneg, x0)
    return x


@dataclass(frozen=True)
class Penalty:
    """Fixed column scales that make the penalties read as correlation-scale thresholds."""

    phi: np.ndarray     # (P,) 0 for alpha; see penalty_scales
    level: np.ndarray   # (M,) rms of each conductance off the diagonal (baseline w first)
    excess: np.ndarray  # (M,) rms of each conductance contender beyond the baseline
    s_hat: float        # rms inflow at c = w of a unit-variance potential iid across nodes


@dataclass(frozen=True)
class Solution:
    w: np.ndarray       # (P,) potential coefficients, Var(phi) = 1 on the rows fitted
    theta: np.ndarray   # (M,) conductance coefficients, internal units
    v: np.ndarray       # (Q,) coefficients of the extra linear columns
    sse: float          # internal units
    objective: float


def bilinear(y, G, basis, F, pen: "Penalty", l1_phi, l1_c, theta0, w0=None) -> Solution:
    """y (R,), G (M, R, P), basis (R, P), F (R, Q) or None; method in `discovery.fit`."""
    r_obs = y.size
    m, _, p = G.shape
    q = 0 if F is None else F.shape[1]
    cov = np.cov(basis, rowvar=False, bias=True)
    pen_w = np.concatenate([pen.phi, np.zeros(q)])
    free_w = np.zeros(p + q, dtype=bool)
    excess = pen.excess.copy()
    excess[0] = 0.0
    nonneg_t = np.ones(m, dtype=bool)
    theta = np.array(theta0, dtype=float)
    x = np.zeros(p + q) if w0 is None else np.concatenate([w0, np.zeros(q)])
    best, previous = None, np.inf
    for _ in range(_MAX_ITER):
        a = np.tensordot(theta, G, axes=1)
        design = a if F is None else np.hstack([a, F])
        H = design.T @ design / r_obs
        H[:p, :p] += l1_c * pen.s_hat * float(excess @ theta) * cov
        x = penalised_qp(H, design.T @ y / r_obs, pen_w * l1_phi * float(pen.level @ theta), free_w, x)
        w, v = x[:p], x[p:]
        s = math.sqrt(max(float(w @ cov @ w), 0.0))
        if s < 1e-12:
            break
        w = w / s
        theta = theta * s
        x[:p] = w
        target = y if F is None else y - F @ v
        a = np.einsum("mrp,p->rm", G, w)
        phi_size = float(pen.phi @ np.abs(w))
        lam = l1_phi * phi_size * pen.level + l1_c * pen.s_hat * excess
        theta = penalised_qp(a.T @ a / r_obs, a.T @ target / r_obs, lam, nonneg_t, theta)
        resid = target - a @ theta
        sse = float(resid @ resid)
        objective = 0.5 * sse / r_obs + float(lam @ theta)
        if best is None or objective < best.objective:
            best = Solution(w=w.copy(), theta=theta.copy(), v=v.copy(), sse=sse, objective=objective)
        if previous - objective <= _TOL * max(1.0, abs(objective)):
            break
        previous = objective
    if best is None:
        raise RuntimeError("degenerate fit: the potential vanished")
    return best


def select_rows(design: Design, idx, F=None):
    t, n = design.y.shape
    m, _, _, p = design.G.shape
    out = (design.y[idx].reshape(-1), design.G[:, idx].reshape(m, -1, p),
           design.basis[idx].reshape(-1, p))
    return out + ((None if F is None else F[idx].reshape(-1, F.shape[-1])),)


def solve_bilinear(design, idx, l1_phi, l1_c, F=None, starts=None) -> Solution:
    y, G, basis, f = select_rows(design, idx, F)
    m = G.shape[0]
    if starts is None:
        starts = [np.eye(m)[0], np.ones(m)]
    sols = [bilinear(y, G, basis, f, design.penalty, l1_phi, l1_c, s) for s in starts]
    return min(sols, key=lambda s: s.objective)


def flux_shares(design, idx, sol) -> np.ndarray:
    """Per potential contender, then per conductance contender: |its flux| / |fitted flux|."""
    _, G, _, _ = select_rows(design, idx)
    na = design.n_alpha
    a = np.tensordot(sol.theta, G, axes=1)
    total = np.linalg.norm(a @ sol.w)
    if total == 0:
        return np.zeros(len(design.phi_names) + len(design.c_names))
    phi = [np.linalg.norm(a[:, k] * sol.w[k]) for k in range(na, len(sol.w))]
    cond = [np.linalg.norm(sol.theta[k] * (G[k] @ sol.w)) for k in range(1, len(sol.theta))]
    return np.array(phi + cond) / total


def coefficients(design, sol) -> np.ndarray:
    """beta (Var(phi) = 1) per potential contender, then theta (J units) per conductance one."""
    return np.concatenate([sol.w[design.n_alpha:], sol.theta[1:] * design.scale])



"""The flux ladder fitted on observed quarterly inflows (design §5 ladder, §6 Stages 1+2, §11).

Every fit takes a `DiscoveryPanel` and its `ContenderSet` (row t of a contender is what the law
uses in quarter t; the contenders are already lagged) and refuses a panel that reaches into the
holdout. Thresholds and penalties are arguments; results are plain dataclasses of floats, lists
and dicts (`dataclasses.asdict` gives JSON).

Rung 1, the joint reduced-rank bilinear Darcy law, on the n = 8 sector nodes:

    J_i,t = sum_j c_ij,t (phi_j,t - phi_i,t),
    phi_i,t = alpha_i + sum_k beta_k X_k,i,t                (sum_i alpha_i = 0, Var(phi) = 1)
    c_ij,t = theta_0 w_ij + sum_m theta_m C_m,ij,t >= 0     (theta >= 0, C_m >= 0 scale-only)

with X the potential contenders (net_fin_worth_gdp is rho_{t-1}: its beta is kappa times the
contender's sd, sign free) and C the conductance contenders. Var(phi) = 1 pooled over the
sample's sector-quarters fixes the scale, c >= 0 fixes the sign, and sum alpha = 0 the level.
J is divided by its root mean square over the sample before fitting (`flux_scale`); theta is
reported back in J units per unit of phi gap.

Estimator: the flux is linear in the rank-1 outer product theta beta^T, and the sparse penalty
is a weighted group lasso on its rows and columns, which does not depend on the gauge:

    1/(2R) ||y - yhat||^2 + l1_phi (u'theta) sum_k s_k |beta_k|
                          + l1_c s_hat sd(phi) sum_{m>=1} v_m theta_m

(R observations; alpha and theta_0 unpenalised). The fixed weights make l1 read as a
correlation-scale threshold on the part of each contender that the unpenalised terms cannot
carry: s_k is the rms inflow of contender k at c = w beyond what alpha absorbs, u_m the rms
level of conductance m, v_m the rms of conductance m beyond the baseline w, and s_hat the rms
inflow at c = w of a unit-variance potential independent across nodes. It is minimised by
block coordinate descent: given theta, the potential block is a lasso (unpenalised alpha
solved exactly, beta by coordinate descent finished by active-set steps) with sd(phi)
majorised by a quadratic (MM); phi is then rescaled to Var = 1 and theta by the inverse (the
objective is unchanged); given phi, theta >= 0 solves a non-negative lasso. No step raises the
objective. Two starts (theta = baseline only; theta all equal); the lower objective wins.

Graded evidence per contender: inclusion frequency over `n_bags` moving-block bootstrap
resamples of quarters (all eight sectors of a quarter move together); the full-sample
coefficient; its `effect`, the norm of the flux it carries over the norm of the fitted flux;
and unpenalised refits on each era of `ERAS` (intersected with the sample) with t-like
statistics, the era coefficient over the sd of its coefficient across `n_bags` block bootstrap
resamples of that era.

Temperature (`fit_temperature`): the rung-1 residuals e_i,t have E[e_i,t^2] =
sum_j c_ij,t (T_i,t + T_j,t) under the conservative edge noise sqrt(2 c Tbar) of the simulator;
T_i,t = T_0 + sum_k gamma_k Z_k,i,t >= 0 over the temperature contenders, fitted as a
non-negative lasso on the squared residuals (scaled to rms 1; each contender weighed by the
rms of its column beyond the T_0 column), on the quarters where the contenders exist.

Rung 2 (`fit_rung2`): adds to rung 1 an antisymmetric circulation W (constant edge flux,
W_ij = -W_ji) and/or strain memory from an edge strain E_ij = x_j - x_i of a node contender x
(credit_growth_3y): mem_tau dM/dt + M = E, flux mem_gain * M, integrated exactly over each
quarter as the simulator does. Node balances see W only through its node inflows
r_i = sum_j W_ij (sum r = 0); its 21 divergence-free cycle modes on K_8 leave no trace in J,
so the minimum-norm W_ij = (r_i - r_j)/n is reported. r is told apart from alpha only through
the time variation of the conductance. Rungs 2-4 are unpenalised refits on a given support
(normally the one rung 1 identified). Each rung-2 variant is compared with rung 1 on the same
sample by blocked K-fold cross-validation over contiguous runs of quarters.

Rung 3 (`fit_rung3`): homogeneous inertia tau dq/dt + q = Q^Darcy with Q held over the quarter
gives, exactly, J_t = (1 - b) D_t + (b - a) D_{t-1} + a J_{t-1} for the Darcy inflow D (a =
exp(-1/tau), b = tau (1 - a); started in equilibrium), the same law as `fluidnet`. The
encompassing model J = H_tau(D) + u, u_t = rho u_{t-1} + e is fitted by conditional least
squares (profile over tau and rho; alpha, beta, theta refitted unpenalised at each). Two
likelihood-ratio tests against it: the common-factor (COMFAC) restriction tau = 0, where all
dynamics sit in AR(1) errors (rejecting it means inertia is needed beyond residual
autocorrelation; boundary at tau = 0, so p = chi2_1 tail / 2), and the inertia reading rho = 0,
where all dynamics is inertia (rejecting it means residual autocorrelation is left, e.g. the
inertia reading of an AR(1)-error world fails).

Rung 4 (`fit_rung4`): Forchheimer drag (q + beta |q| q = d) against bounded Carreau thinning
(q mu(|q|) = d, mu from 1 down to 1/r, index 0) on the edge drives d = c (phi_j - phi_i), with
1/Baa spread always in the conductance. Fitted by non-linear least squares on the exact
quarterly balances (no weak form needed). Each law is tested against linear Darcy by a
likelihood ratio (boundary chi2 mixture; Carreau Bonferroni over its grid of flux scales).

`identify_roles` applies one variable, one role (§11) to the evidence of any set of fits.
"""

import dataclasses
import math
from dataclasses import dataclass

import numpy as np
from scipy import optimize, signal, stats

from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.panel import ERAS, FIT_END, DiscoveryPanel, quarter_index

__all__ = ["ContenderEvidence", "MEM_TAUS", "Rung2Fit", "Rung3Fit", "Rung4Fit", "RungFit",
           "VariantFit", "darcy_inertia_filter", "fit_rung1", "fit_rung2", "fit_rung3",
           "fit_rung4", "fit_temperature", "identify_roles"]

MEM_TAUS = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
TAU_GRID = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0)
RHO_GRID = (-0.6, -0.3, 0.0, 0.2, 0.4, 0.6, 0.8, 0.9)
CARREAU_QUANTILES = (0.5, 0.9)
SPREAD_CONTROL = "inv_spread"
_MAX_ITER = 500
_TOL = 1e-10


# --- results ------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ContenderEvidence:
    """Graded evidence for one contender in one slot (coefficients in the fit's gauge)."""

    name: str
    slot: str
    coefficient: float          # full sample, penalised
    effect: float               # |flux it carries| / |fitted flux| (variance share for T)
    inclusion: float            # fraction of bags (folds for rung 2) where it is selected
    bag_coefficients: list[float]
    bag_effects: list[float]
    era_coefficients: list[float]   # unpenalised refit per era
    era_t: list[float | None]       # era coefficient / its block-bootstrap sd (None if sd = 0)
    era_effects: list[float]


@dataclass(frozen=True)
class RungFit:
    """Rung 1 (kind "darcy": phi and c slots) or the temperature slot (kind "temperature")."""

    rung: int
    sample: list[str]           # first and last quarter fitted
    n_quarters: int
    eras: list[list[str]]       # era ranges actually fitted (an era cut by the sample start)
    penalties: dict[str, float]
    n_bags: int
    block_len: int
    alpha: list[float]          # node baseline potentials, sum 0, Var(phi) = 1 gauge
    baseline: float             # theta_0 (J units, conductance) or T_0 (temperature)
    kappa: float | None         # beta of net_fin_worth_gdp per unit of rho, if offered
    r2: float
    flux_scale: float           # rms of J over the sample
    contenders: dict[str, ContenderEvidence]
    kind: str = "darcy"


@dataclass(frozen=True)
class VariantFit:
    """One rung-2 variant against rung 1 on the same sample."""

    name: str
    sse: float                  # in-sample, J units squared
    heldout_mse: float
    heldout_gain: float         # 1 - heldout_mse / heldout_mse of rung 1
    fold_gains: list[float]
    circulation_inflow: list[float] | None    # r_i = sum_j W_ij, J units, sum 0
    circulation: list[list[float]] | None     # minimum-norm W with those inflows
    mem_gain: float | None      # J units per unit of standardised strain
    mem_tau: float | None
    era_circulation_inflow: list[list[float]] | None
    era_mem_gain: list[float] | None


@dataclass(frozen=True)
class Rung2Fit:
    sample: list[str]
    n_quarters: int
    n_folds: int
    min_gain: float
    variants: dict[str, VariantFit]     # "darcy", "circulation", "memory", "circulation+memory"
    circulation_selected: bool
    memory_selected: bool
    contenders: dict[str, ContenderEvidence]    # the strain contender


@dataclass(frozen=True)
class Rung3Fit:
    sample: list[str]
    n_obs: int
    tau: float                  # inertia model (white errors)
    tau_encompassing: float
    rho_encompassing: float
    rho_ar1: float              # AR(1)-error Darcy (the common-factor model)
    sse_darcy: float
    sse_inertia: float
    sse_ar1: float
    sse_encompassing: float
    tau_lr: float               # inertia against static Darcy
    tau_p: float
    common_factor_lr: float     # H0: tau = 0 with AR(1) errors
    common_factor_p: float
    inertia_reading_lr: float   # H0: rho = 0, all dynamics is inertia
    inertia_reading_p: float
    alpha: float
    inertia_identified: bool    # common factor rejected at alpha with tau > 0
    eras: list[list[str]]
    era_tau: list[float]


@dataclass(frozen=True)
class Rung4Fit:
    sample: list[str]
    n_obs: int
    c_names: list[str]
    sse_linear: float
    sse_forchheimer: float
    sse_carreau: float
    forchheimer_beta: float     # per J unit of edge flux
    carreau_ratio: float
    carreau_scale: float        # J units
    forchheimer_lr: float
    forchheimer_p: float
    carreau_lr: float
    carreau_p: float
    alpha: float
    verdict: str                # "linear", "forchheimer" or "carreau"


# --- design -------------------------------------------------------------------------------------

@dataclass(frozen=True)
class _Design:
    quarters: list[str]
    y: np.ndarray       # (T, n) J / scale
    scale: float
    basis: np.ndarray   # (T, n, P): n-1 alpha columns, then the potential contenders
    cond: np.ndarray    # (M, T, n, n): baseline weights, then the conductance contenders
    G: np.ndarray       # (M, T, n, P) inflow per unit coefficient
    phi_names: list[str]
    c_names: list[str]
    penalty: "_Penalty"

    @property
    def n_alpha(self) -> int:
        return self.y.shape[1] - 1


def _check_window(panel: DiscoveryPanel, contenders: ContenderSet) -> None:
    last = quarter_index(FIT_END)
    if any(quarter_index(q) > last for q in [*panel.quarters, *contenders.quarters]):
        raise RuntimeError(f"panel holds holdout quarters (after {FIT_END}); fits use the fit "
                           "window only")
    if list(contenders.quarters) != list(panel.quarters):
        raise ValueError("contenders and panel are on different quarters")


def _names(contenders: ContenderSet, slot: str, names) -> list[str]:
    if names is None:
        return [k for k, s in contenders.slots.items() if s == slot]
    wrong = [k for k in names if contenders.slots.get(k) != slot]
    if wrong:
        raise ValueError(f"not {slot} contenders: {wrong}")
    return list(names)


def _weights(weights, n: int) -> np.ndarray:
    if weights is None:
        return np.ones((n, n)) - np.eye(n)
    w = np.asarray(weights, dtype=float)
    if (w.shape != (n, n) or not np.isfinite(w).all() or not np.array_equal(w, w.T)
            or (w < 0).any() or (np.diag(w) != 0).any()):
        raise ValueError("weights must be symmetric, non-negative and zero on the diagonal")
    return w


def _node_flux(cond: np.ndarray, x: np.ndarray) -> np.ndarray:
    """sum_j c_ij (x_j - x_i) for cond (T, n, n) and x (T, n)."""
    return np.einsum("tij,tj->ti", cond, x) - cond.sum(axis=2) * x


def _assemble(panel, contenders, phi_names, c_names, weights, start_names=()) -> _Design:
    _check_window(panel, contenders)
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
    cond = [np.broadcast_to(_weights(weights, n), (t, n, n))]
    cond += [np.where(off, np.asarray(contenders[k][start:], dtype=float), 0.0) for k in c_names]
    cond = np.stack(cond)
    if not (np.isfinite(basis).all() and np.isfinite(cond).all() and np.isfinite(J).all()):
        raise ValueError("non-finite values on the sample")
    if (cond < 0).any():
        raise ValueError("conductance contenders must be non-negative")
    G = np.einsum("mtij,tjp->mtip", cond, basis) - cond.sum(axis=3)[..., None] * basis[None]
    penalty = _penalty_scales(G[0], cond, n - 1)
    return _Design(quarters=list(panel.quarters[start:]), y=J / scale, scale=scale, basis=basis,
                   cond=cond, G=G, phi_names=list(phi_names), c_names=list(c_names),
                   penalty=penalty)


def _residual_rms(x: np.ndarray, span: np.ndarray) -> float:
    """rms of the part of x (R,) not explained by the columns of span (R, k)."""
    coef = np.linalg.lstsq(span, x, rcond=None)[0]
    return float(np.sqrt(np.mean((x - span @ coef)**2)))


def _penalty_scales(g_base: np.ndarray, cond: np.ndarray, n_alpha: int) -> _Penalty:
    """Penalty weights from the parts of each column the unpenalised terms cannot carry.

    A potential contender is weighed by the rms of its inflow at c = w beyond what alpha can
    absorb; a conductance contender by the rms of its edge values beyond the baseline w. The
    potential penalty is scaled by the conductance level, so it also takes the plain rms.
    """
    flat = g_base.reshape(-1, g_base.shape[-1])
    phi = np.zeros(flat.shape[1])
    phi[n_alpha:] = [_residual_rms(flat[:, k], flat[:, :n_alpha])
                     for k in range(n_alpha, flat.shape[1])]
    off = ~np.eye(cond.shape[-1], dtype=bool)
    edges = cond[:, :, off].reshape(len(cond), -1)
    level = np.sqrt(np.mean(edges**2, axis=1))
    spread = np.array([level[0]] + [_residual_rms(e, edges[0][:, None]) for e in edges[1:]])
    return _Penalty(phi=phi, level=level, excess=spread,
                    s_hat=math.sqrt(2.0 * np.mean(np.sum(cond[0]**2, axis=2))))


def _block_bootstrap(t: int, block_len: int, rng: np.random.Generator) -> np.ndarray:
    block_len = min(block_len, t)
    starts = rng.integers(0, t - block_len + 1, size=-(-t // block_len))
    return (starts[:, None] + np.arange(block_len)).ravel()[:t]


def _era_rows(quarters: list[str]) -> list[tuple[list[str], np.ndarray]]:
    keys = np.array([quarter_index(q) for q in quarters])
    out = []
    for first, last in ERAS:
        rows = np.flatnonzero((keys >= quarter_index(first)) & (keys <= quarter_index(last)))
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


def _qp(H, g, lam, nonneg, x0):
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
class _Penalty:
    """Fixed column scales that make the penalties read as correlation-scale thresholds."""

    phi: np.ndarray     # (P,) 0 for alpha; see _penalty_scales
    level: np.ndarray   # (M,) rms of each conductance off the diagonal (baseline w first)
    excess: np.ndarray  # (M,) rms of each conductance contender beyond the baseline
    s_hat: float        # rms inflow of a unit-variance potential independent across nodes, c = w


@dataclass(frozen=True)
class _Sol:
    w: np.ndarray       # (P,) potential coefficients, Var(phi) = 1 on the rows fitted
    theta: np.ndarray   # (M,) conductance coefficients, internal units
    v: np.ndarray       # (Q,) coefficients of the extra linear columns
    sse: float          # internal units
    objective: float


def _bilinear(y, G, basis, F, pen: "_Penalty", l1_phi, l1_c, theta0, w0=None) -> _Sol:
    """y (R,), G (M, R, P), basis (R, P), F (R, Q) or None; see the module docstring."""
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
        x = _qp(H, design.T @ y / r_obs, pen_w * l1_phi * float(pen.level @ theta), free_w, x)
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
        theta = _qp(a.T @ a / r_obs, a.T @ target / r_obs, lam, nonneg_t, theta)
        resid = target - a @ theta
        sse = float(resid @ resid)
        objective = 0.5 * sse / r_obs + float(lam @ theta)
        if best is None or objective < best.objective:
            best = _Sol(w=w.copy(), theta=theta.copy(), v=v.copy(), sse=sse, objective=objective)
        if previous - objective <= _TOL * max(1.0, abs(objective)):
            break
        previous = objective
    if best is None:
        raise RuntimeError("degenerate fit: the potential vanished")
    return best


def _rows(design: _Design, idx, F=None):
    t, n = design.y.shape
    m, _, _, p = design.G.shape
    out = (design.y[idx].reshape(-1), design.G[:, idx].reshape(m, -1, p),
           design.basis[idx].reshape(-1, p))
    return out + ((None if F is None else F[idx].reshape(-1, F.shape[-1])),)


def _solve(design, idx, l1_phi, l1_c, F=None, starts=None) -> _Sol:
    y, G, basis, f = _rows(design, idx, F)
    m = G.shape[0]
    if starts is None:
        starts = [np.eye(m)[0], np.ones(m)]
    sols = [_bilinear(y, G, basis, f, design.penalty, l1_phi, l1_c, s) for s in starts]
    return min(sols, key=lambda s: s.objective)


def _effects(design, idx, sol) -> np.ndarray:
    """Per potential contender, then per conductance contender: |its flux| / |fitted flux|."""
    _, G, _, _ = _rows(design, idx)
    na = design.n_alpha
    a = np.tensordot(sol.theta, G, axes=1)
    total = np.linalg.norm(a @ sol.w)
    if total == 0:
        return np.zeros(len(design.phi_names) + len(design.c_names))
    phi = [np.linalg.norm(a[:, k] * sol.w[k]) for k in range(na, len(sol.w))]
    cond = [np.linalg.norm(sol.theta[k] * (G[k] @ sol.w)) for k in range(1, len(sol.theta))]
    return np.array(phi + cond) / total


def _coefficients(design, sol) -> np.ndarray:
    """beta (Var(phi) = 1) per potential contender, then theta (J units) per conductance one."""
    return np.concatenate([sol.w[design.n_alpha:], sol.theta[1:] * design.scale])


def _t_like(value: float, draws: np.ndarray) -> float | None:
    sd = float(np.std(draws, ddof=1)) if len(draws) > 1 else 0.0
    return float(value / sd) if sd > 0 else None


def _evidence(names, slots, full, effects, bags, bag_effects, eras, era_t, era_effects):
    out = {}
    for k, name in enumerate(names):
        bag = bags[:, k]
        out[name] = ContenderEvidence(
            name=name, slot=slots[k], coefficient=float(full[k]), effect=float(effects[k]),
            inclusion=float(np.mean(bag != 0)) if len(bag) else 0.0,
            bag_coefficients=[float(b) for b in bag],
            bag_effects=[float(e) for e in bag_effects[:, k]],
            era_coefficients=[float(e[k]) for e in eras],
            era_t=[t[k] for t in era_t], era_effects=[float(e[k]) for e in era_effects])
    return out


# --- rung 1 -------------------------------------------------------------------------------------

def fit_rung1(panel: DiscoveryPanel, contenders: ContenderSet, *, l1_phi: float, l1_c: float,
              n_bags: int, block_len: int, rng: np.random.Generator, phi_names=None,
              c_names=None, weights=None) -> RungFit:
    """Joint bilinear Darcy fit with bagged inclusion and per-era refits (module docstring).

    `phi_names` / `c_names` default to every potential / conductance contender of the set;
    `weights` are the w_ij of the baseline conductance (default 1 off the diagonal, R17).
    """
    phi_names = _names(contenders, "phi", phi_names)
    c_names = _names(contenders, "c", c_names)
    design = _assemble(panel, contenders, phi_names, c_names, weights)
    t = len(design.quarters)
    everything = np.arange(t)
    full = _solve(design, everything, l1_phi, l1_c)
    names = phi_names + c_names
    slots = ["phi"] * len(phi_names) + ["c"] * len(c_names)

    bags, bag_effects = [], []
    for _ in range(n_bags):
        idx = _block_bootstrap(t, block_len, rng)
        sol = _solve(design, idx, l1_phi, l1_c)
        bags.append(_coefficients(design, sol))
        bag_effects.append(_effects(design, idx, sol))
    eras, era_coefs, era_t, era_effects = [], [], [], []
    for span, rows in _era_rows(design.quarters):
        sol = _solve(design, rows, 0.0, 0.0)
        coefs = _coefficients(design, sol)
        draws = np.array([_coefficients(design, _solve(
            design, rows[_block_bootstrap(len(rows), block_len, rng)], 0.0, 0.0))
            for _ in range(n_bags)]).reshape(n_bags, len(names))
        eras.append(span)
        era_coefs.append(coefs)
        era_t.append([_t_like(coefs[k], draws[:, k]) for k in range(len(names))])
        era_effects.append(_effects(design, rows, sol))

    y, G, _, _ = _rows(design, everything)
    fitted = np.tensordot(full.theta, G, axes=1) @ full.w
    alpha = np.append(full.w[:design.n_alpha], -full.w[:design.n_alpha].sum())
    kappa = None
    if "net_fin_worth_gdp" in phi_names:
        beta = full.w[design.n_alpha + phi_names.index("net_fin_worth_gdp")]
        kappa = float(beta / contenders.stats.stds["net_fin_worth_gdp"])
    return RungFit(
        rung=1, sample=[design.quarters[0], design.quarters[-1]], n_quarters=t, eras=eras,
        penalties={"l1_phi": float(l1_phi), "l1_c": float(l1_c)}, n_bags=int(n_bags),
        block_len=int(block_len), alpha=[float(a) for a in alpha],
        baseline=float(full.theta[0] * design.scale), kappa=kappa,
        r2=float(1 - np.sum((y - fitted)**2) / np.sum((y - y.mean())**2)),
        flux_scale=design.scale,
        contenders=_evidence(names, slots, _coefficients(design, full),
                             _effects(design, everything, full),
                             np.array(bags).reshape(n_bags, len(names)),
                             np.array(bag_effects).reshape(n_bags, len(names)),
                             era_coefs, era_t, era_effects))


def _rung1_flux(design: _Design, fit: RungFit) -> tuple[np.ndarray, np.ndarray]:
    """Fitted Darcy inflow (T, n) and conductance (T, n, n), J units, from a rung-1 result."""
    w = np.concatenate([fit.alpha[:-1], [fit.contenders[k].coefficient for k in design.phi_names]])
    theta = np.array([fit.baseline] + [fit.contenders[k].coefficient for k in design.c_names])
    cond = np.tensordot(theta, design.cond, axes=1)
    return _node_flux(cond, design.basis @ w), cond


# --- temperature --------------------------------------------------------------------------------

def fit_temperature(panel: DiscoveryPanel, contenders: ContenderSet, rung1: RungFit, *,
                    l1_T: float, n_bags: int, block_len: int, rng: np.random.Generator,
                    t_names=None, weights=None) -> RungFit:
    """Temperature contenders from the squared rung-1 residuals (module docstring).

    Fitted on the quarters where every temperature contender and the rung-1 contenders exist.
    """
    t_names = _names(contenders, "T", t_names)
    phi_names = [k for k, e in rung1.contenders.items() if e.slot == "phi"]
    c_names = [k for k, e in rung1.contenders.items() if e.slot == "c"]
    design = _assemble(panel, contenders, phi_names, c_names, weights, start_names=t_names)
    flux, cond = _rung1_flux(design, rung1)
    resid2 = (design.y * design.scale - flux)**2
    scale = float(np.sqrt(np.mean(resid2**2)))
    start = panel.quarters.index(design.quarters[0])
    degree = cond.sum(axis=2)
    columns = [2 * degree]
    for k in t_names:
        z = np.asarray(contenders[k][start:], dtype=float)
        columns.append(z * degree + np.einsum("tij,tj->ti", cond, z))
    X = np.stack(columns, axis=-1) / scale
    target = resid2 / scale
    t, m = len(design.quarters), len(columns)
    flat = X.reshape(-1, m)
    lam = np.array([0.0] + [l1_T * _residual_rms(flat[:, k], flat[:, :1]) for k in range(1, m)])
    nonneg = np.ones(m, dtype=bool)

    def solve(idx, penalty):
        a, b = X[idx].reshape(-1, m), target[idx].reshape(-1)
        coef = _qp(a.T @ a / len(b), a.T @ b / len(b), lam * penalty, nonneg, np.zeros(m))
        parts = [np.linalg.norm(a[:, k] * coef[k]) for k in range(1, m)]
        total = np.linalg.norm(a @ coef)
        return coef, np.array(parts) / total if total > 0 else np.zeros(m - 1)

    everything = np.arange(t)
    full, effects = solve(everything, 1.0)
    bags, bag_effects = [], []
    for _ in range(n_bags):
        coef, eff = solve(_block_bootstrap(t, block_len, rng), 1.0)
        bags.append(coef[1:])
        bag_effects.append(eff)
    eras, era_coefs, era_t, era_effects = [], [], [], []
    for span, rows in _era_rows(design.quarters):
        coef, eff = solve(rows, 0.0)
        draws = np.array([solve(rows[_block_bootstrap(len(rows), block_len, rng)], 0.0)[0][1:]
                          for _ in range(n_bags)]).reshape(n_bags, m - 1)
        eras.append(span)
        era_coefs.append(coef[1:])
        era_t.append([_t_like(coef[1 + k], draws[:, k]) for k in range(m - 1)])
        era_effects.append(eff)
    fitted = X.reshape(-1, m) @ full
    flat = target.reshape(-1)
    return RungFit(
        rung=1, sample=[design.quarters[0], design.quarters[-1]], n_quarters=t, eras=eras,
        penalties={"l1_T": float(l1_T)}, n_bags=int(n_bags), block_len=int(block_len),
        alpha=list(rung1.alpha), baseline=float(full[0]), kappa=rung1.kappa,
        r2=float(1 - np.sum((flat - fitted)**2) / np.sum((flat - flat.mean())**2)),
        flux_scale=design.scale, kind="temperature",
        contenders=_evidence(t_names, ["T"] * len(t_names), full[1:], effects,
                             np.array(bags).reshape(n_bags, m - 1),
                             np.array(bag_effects).reshape(n_bags, m - 1),
                             era_coefs, era_t, era_effects))


# --- rung 2 -------------------------------------------------------------------------------------

def _relaxation(tc: float) -> tuple[float, float]:
    """Gap left after one quarter with time constant tc, and the quarter's mean gap per unit."""
    if tc <= 0:
        return 0.0, 0.0
    return math.exp(-1.0 / tc), -tc * math.expm1(-1.0 / tc)


def _memory(x: np.ndarray, mem_tau: float) -> np.ndarray:
    """Quarter means of m with mem_tau dm/dt + m = x_t over quarter t, m starting at x_0."""
    decay, mean_gap = _relaxation(mem_tau)
    out = np.empty_like(x)
    m = x[0].copy()
    for t in range(len(x)):
        out[t] = x[t] + (m - x[t]) * mean_gap
        m = x[t] + (m - x[t]) * decay
    return out


def _strain_column(x: np.ndarray, mem_tau: float) -> np.ndarray:
    """(T, n, 1): node inflow sum_j (mbar_j - mbar_i) of the memory of E_ij = x_j - x_i."""
    mbar = _memory(x, mem_tau)
    return (mbar.sum(axis=1, keepdims=True) - x.shape[1] * mbar)[:, :, None]


def _fit_variant(design, idx, F_circ, x_strain, mem_taus):
    """Best unpenalised (solution, extra columns, mem_tau) of a variant on rows idx."""
    candidates = [None] if x_strain is None else list(mem_taus)
    best = None
    for tc in candidates:
        cols = [] if F_circ is None else [F_circ]
        if tc is not None:
            cols.append(_strain_column(x_strain, tc))
        F = np.concatenate(cols, axis=2) if cols else None
        sol = _solve(design, idx, 0.0, 0.0, F=F)
        if best is None or sol.sse < best[0].sse:
            best = (sol, F, tc)
    return best


def _predict(design, idx, sol, F):
    y, G, _, f = _rows(design, idx, F)
    fitted = np.tensordot(sol.theta, G, axes=1) @ sol.w
    if f is not None:
        fitted = fitted + f @ sol.v
    return y, fitted


def fit_rung2(panel: DiscoveryPanel, contenders: ContenderSet, *, n_folds: int,
              min_gain: float, phi_names=None, c_names=None,
              strain_name: str = "credit_growth_3y", mem_taus=MEM_TAUS,
              weights=None) -> Rung2Fit:
    """Circulation and strain memory against rung 1 by blocked K-fold (module docstring).

    Unpenalised refits on the given support (`phi_names`, `c_names`; default every contender
    of the slot): a lasso would let the unpenalised circulation absorb the shrunken alpha.
    Every variant, rung 1 included, is fitted on the quarters where the strain contender exists.
    A component is selected when its held-out gain over rung 1 exceeds `min_gain`.
    """
    phi_names = _names(contenders, "phi", phi_names)
    c_names = _names(contenders, "c", c_names)
    _names(contenders, "strain", [strain_name])
    design = _assemble(panel, contenders, phi_names, c_names, weights, start_names=[strain_name])
    t, n = design.y.shape
    start = panel.quarters.index(design.quarters[0])
    x = np.asarray(contenders[strain_name][start:], dtype=float)
    F_circ = np.broadcast_to(np.vstack([np.eye(n - 1), -np.ones(n - 1)]), (t, n, n - 1))
    specs = {"darcy": (None, None), "circulation": (F_circ, None), "memory": (None, x),
             "circulation+memory": (F_circ, x)}
    folds = np.array_split(np.arange(t), n_folds)
    everything = np.arange(t)
    eras = _era_rows(design.quarters)

    fold_sse = {}
    for name, (fc, xs) in specs.items():
        per_fold = []
        for fold in folds:
            train = np.setdiff1d(everything, fold)
            sol, F, _ = _fit_variant(design, train, fc, xs, mem_taus)
            y, fitted = _predict(design, fold, sol, F)
            per_fold.append(float(np.sum((y - fitted)**2)))
        fold_sse[name] = np.array(per_fold)
    base = fold_sse["darcy"]
    variants = {}
    for name, (fc, xs) in specs.items():
        sol, F, tc = _fit_variant(design, everything, fc, xs, mem_taus)
        inflow = circulation = era_inflow = mem_gain = era_mem = None
        if fc is not None:
            r = F_circ[0] @ sol.v[:n - 1] * design.scale
            inflow = [float(v) for v in r]
            circulation = ((r[:, None] - r[None, :]) / n).tolist()
        if xs is not None:
            mem_gain = float(sol.v[-1] * design.scale)
        if eras and (fc is not None or xs is not None):
            era_inflow, era_mem = [], []
            for _, rows in eras:
                es, _, _ = _fit_variant(design, rows, fc, xs,
                                        [tc] if tc is not None else mem_taus)
                if fc is not None:
                    era_inflow.append([float(v) for v in F_circ[0] @ es.v[:n - 1] * design.scale])
                if xs is not None:
                    era_mem.append(float(es.v[-1] * design.scale))
        heldout = fold_sse[name].sum() / (t * n) * design.scale**2
        variants[name] = VariantFit(
            name=name, sse=float(sol.sse * design.scale**2), heldout_mse=float(heldout),
            heldout_gain=float(1 - fold_sse[name].sum() / base.sum()),
            fold_gains=[float(g) for g in 1 - fold_sse[name] / base],
            circulation_inflow=inflow, circulation=circulation,
            mem_gain=mem_gain, mem_tau=None if tc is None else float(tc),
            era_circulation_inflow=era_inflow if fc is not None else None,
            era_mem_gain=era_mem if xs is not None else None)

    memory = variants["memory"]
    sol, F, _ = _fit_variant(design, everything, None, x, [memory.mem_tau])
    _, G, _, f = _rows(design, everything, F)
    total = np.linalg.norm(np.tensordot(sol.theta, G, axes=1) @ sol.w + f @ sol.v)
    effect = float(np.linalg.norm(f[:, -1] * sol.v[-1]) / total) if total > 0 else 0.0
    strain = ContenderEvidence(
        name=strain_name, slot="strain", coefficient=memory.mem_gain, effect=effect,
        inclusion=float(np.mean(np.array(memory.fold_gains) > min_gain)),
        bag_coefficients=[], bag_effects=[], era_coefficients=list(memory.era_mem_gain or []),
        era_t=[], era_effects=[])
    return Rung2Fit(
        sample=[design.quarters[0], design.quarters[-1]], n_quarters=t, n_folds=int(n_folds),
        min_gain=float(min_gain), variants=variants,
        circulation_selected=variants["circulation"].heldout_gain > min_gain,
        memory_selected=memory.heldout_gain > min_gain, contenders={strain_name: strain})


# --- rung 3 -------------------------------------------------------------------------------------

def darcy_inertia_filter(darcy: np.ndarray, tau: float) -> np.ndarray:
    """Quarterly inflows of tau dq/dt + q = Q_t, Q_t held over quarter t, along axis 0.

    Exact: J_t = (1 - b) D_t + (b - a) D_{t-1} + a J_{t-1}, a = exp(-1/tau), b = tau (1 - a),
    started in equilibrium (q = D_0), as `fluidnet.simulate_batch` integrates it.
    """
    darcy = np.asarray(darcy, dtype=float)
    if tau <= 0:
        return darcy.copy()
    a, b = _relaxation(tau)
    num, den = [1 - b, b - a], [1.0, -a]
    zi = signal.lfilter_zi(num, den).reshape((1,) + (1,) * (darcy.ndim - 1)) * darcy[:1]
    return signal.lfilter(num, den, darcy, axis=0, zi=zi)[0]


def _dynamic_design(design: _Design, tau: float, rho: float):
    """(y, G, basis) on quarters 1..T-1 for J = H_tau(D) + u, u AR(1) with rho, quasi-differenced."""
    G = design.G if tau <= 0 else np.moveaxis(darcy_inertia_filter(
        np.moveaxis(design.G, 1, 0), tau), 0, 1)
    y = design.y[1:] - rho * design.y[:-1]
    G = G[:, 1:] - rho * G[:, :-1]
    m, _, _, p = G.shape
    return y.reshape(-1), G.reshape(m, -1, p), design.basis[1:].reshape(-1, p)


def _dynamic_sse(design, tau, rho, theta0) -> float:
    """Unpenalised SSE of the encompassing model at (tau, rho), alpha, beta, theta refitted."""
    y, G, basis = _dynamic_design(design, tau, rho)
    return _bilinear(y, G, basis, None, design.penalty, 0.0, 0.0, theta0).sse


def _profile(design, grid, bounds, theta0):
    """Minimise the SSE over the free (tau, rho) coordinates: best grid point, then L-BFGS-B.

    `bounds` holds (low, high) for a free coordinate and None for one held at its grid value.
    """
    best_sse, best = min((_dynamic_sse(design, *g, theta0), g) for g in grid)
    free = [k for k in range(2) if bounds[k] is not None]

    def point(z):
        out = list(best)
        for k, value in zip(free, z, strict=True):
            out[k] = float(value)
        return tuple(out)

    res = optimize.minimize(lambda z: _dynamic_sse(design, *point(z), theta0),
                            [best[k] for k in free], method="L-BFGS-B",
                            bounds=[bounds[k] for k in free])
    refined = point(res.x)
    value = _dynamic_sse(design, *refined, theta0)
    return (refined, value) if value <= best_sse else (best, best_sse)


def _lr(n_obs, sse_restricted, sse_free) -> float:
    return float(max(n_obs * math.log(sse_restricted / sse_free), 0.0))


def _boundary_p(lr: float) -> float:
    return float(0.5 * stats.chi2.sf(lr, 1)) if lr > 0 else 1.0


def fit_rung3(panel: DiscoveryPanel, contenders: ContenderSet, *, alpha: float, phi_names=None,
              c_names=None, tau_max: float = 8.0, weights=None) -> Rung3Fit:
    """Homogeneous inertia tau and the common-factor test (module docstring); unpenalised."""
    phi_names = _names(contenders, "phi", phi_names)
    c_names = _names(contenders, "c", c_names)
    design = _assemble(panel, contenders, phi_names, c_names, weights)
    t, n = design.y.shape
    theta0 = _solve(design, np.arange(t), 0.0, 0.0).theta     # warm start: static Darcy
    taus = [tc for tc in TAU_GRID if tc <= tau_max]
    rho_bounds = (-0.95, 0.95)
    darcy_sse = _dynamic_sse(design, 0.0, 0.0, theta0)
    (tau_i, _), sse_i = _profile(design, [(tc, 0.0) for tc in taus], [(0.0, tau_max), None],
                                 theta0)
    (_, rho_a), sse_a = _profile(design, [(0.0, r) for r in RHO_GRID], [None, rho_bounds],
                                 theta0)
    grid = [(tc, r) for tc in taus for r in RHO_GRID] + [(tau_i, 0.0), (0.0, rho_a)]
    (tau_e, rho_e), sse_e = _profile(design, grid, [(0.0, tau_max), rho_bounds], theta0)
    sse_e = min(sse_e, sse_i, sse_a)
    n_obs = (t - 1) * n
    tau_lr = _lr(n_obs, darcy_sse, sse_i)
    cf_lr = _lr(n_obs, sse_a, sse_e)
    ir_lr = _lr(n_obs, sse_i, sse_e)
    cf_p = _boundary_p(cf_lr)
    era_spans, era_tau = [], []
    for span, rows in _era_rows(design.quarters):     # the first quarter only lags
        sub = dataclasses.replace(design, quarters=[design.quarters[r] for r in rows],
                                  y=design.y[rows], basis=design.basis[rows],
                                  cond=design.cond[:, rows], G=design.G[:, rows])
        (tc, _), _ = _profile(sub, [(tc, 0.0) for tc in taus], [(0.0, tau_max), None], theta0)
        era_spans.append([design.quarters[rows[1]], span[1]])
        era_tau.append(float(tc))
    scale2 = design.scale**2
    return Rung3Fit(
        sample=[design.quarters[1], design.quarters[-1]], n_obs=n_obs, tau=float(tau_i),
        tau_encompassing=float(tau_e), rho_encompassing=float(rho_e), rho_ar1=float(rho_a),
        sse_darcy=darcy_sse * scale2, sse_inertia=sse_i * scale2, sse_ar1=sse_a * scale2,
        sse_encompassing=sse_e * scale2, tau_lr=tau_lr, tau_p=_boundary_p(tau_lr),
        common_factor_lr=cf_lr, common_factor_p=cf_p, inertia_reading_lr=ir_lr,
        inertia_reading_p=float(stats.chi2.sf(ir_lr, 1)), alpha=float(alpha),
        inertia_identified=bool(cf_p < alpha and tau_e > 0), eras=era_spans, era_tau=era_tau)


# --- rung 4 -------------------------------------------------------------------------------------

def _forchheimer(d: np.ndarray, beta: float) -> np.ndarray:
    """q with q + beta |q| q = d, beta >= 0."""
    return 2.0 * d / (1.0 + np.sqrt(1.0 + 4.0 * beta * np.abs(d)))


def _carreau(d: np.ndarray, ratio: float, scale: float) -> np.ndarray:
    """q with q mu(|q|) = d, mu(x) = 1/r + (1 - 1/r) / sqrt(1 + (x / scale)^2) (index 0)."""
    drive = np.abs(d)
    if ratio <= 1.0:
        return d.copy()
    mu_inf = 1.0 / ratio
    lo, hi = drive.copy(), drive * ratio
    x = drive.copy()
    for _ in range(60):
        u2 = (x / scale)**2
        mu = mu_inf + (1 - mu_inf) / np.sqrt(1 + u2)
        resid = x * mu - drive
        hi = np.where(resid > 0, x, hi)
        lo = np.where(resid <= 0, x, lo)
        slope = mu_inf + (1 - mu_inf) * (1 + u2)**-1.5
        newton = x - resid / slope
        x = np.where((newton > lo) & (newton < hi), newton, 0.5 * (lo + hi))
    return np.sign(d) * x


def _law_fit(design, sol, law, law0, law_bounds):
    """Least squares over (alpha, beta, theta, law parameters), Var(phi) = 1 pinned."""
    y, basis, cond = design.y, design.basis, design.cond
    p, m = len(sol.w), len(sol.theta)
    flat_basis = basis.reshape(-1, p)
    pin = math.sqrt(y.size)

    def residuals(z):
        w, theta, extra = z[:p], z[p:p + m], z[p + m:]
        phi = basis @ w
        c = np.tensordot(theta, cond, axes=1)
        d = c * (phi[:, None, :] - phi[:, :, None])
        flux = law(d, *extra).sum(axis=2)
        return np.append((y - flux).ravel(), pin * (np.std(flat_basis @ w) - 1.0))

    z0 = np.concatenate([sol.w, sol.theta, law0])
    lower = np.concatenate([np.full(p, -np.inf), np.zeros(m), [b[0] for b in law_bounds]])
    upper = np.concatenate([np.full(p, np.inf), np.full(m, np.inf), [b[1] for b in law_bounds]])
    res = optimize.least_squares(residuals, np.clip(z0, lower, upper), bounds=(lower, upper),
                                 x_scale="jac")
    sse = float(np.sum(res.fun[:-1]**2))
    return sse, res.x[p + m:]


def fit_rung4(panel: DiscoveryPanel, contenders: ContenderSet, *, alpha: float, phi_names=None,
              c_names=None, weights=None) -> Rung4Fit:
    """Forchheimer against Carreau after the 1/Baa spread conductance (module docstring)."""
    phi_names = _names(contenders, "phi", phi_names)
    c_names = _names(contenders, "c", c_names)
    if SPREAD_CONTROL not in c_names and contenders.slots.get(SPREAD_CONTROL) == "c":
        c_names.append(SPREAD_CONTROL)
    design = _assemble(panel, contenders, phi_names, c_names, weights)
    t, n = design.y.shape
    sol = _solve(design, np.arange(t), 0.0, 0.0)
    sse_lin = sol.sse
    phi = design.basis @ sol.w
    drive = np.abs(np.tensordot(sol.theta, design.cond, axes=1)
                   * (phi[:, None, :] - phi[:, :, None]))
    typical = float(np.median(drive[drive > 0]))
    sse_f, (beta,) = _law_fit(design, sol, _forchheimer, [0.1 / typical], [(0.0, np.inf)])
    if sse_f >= sse_lin:
        sse_f, beta = sse_lin, 0.0
    best_c = (sse_lin, 1.0, typical)
    for qtl in CARREAU_QUANTILES:
        scale = float(np.quantile(drive[drive > 0], qtl))
        sse, (ratio,) = _law_fit(design, sol, lambda d, r, s=scale: _carreau(d, r, s),
                                 [2.0], [(1.0, 1e3)])
        if sse < best_c[0]:
            best_c = (sse, float(ratio), scale)
    n_obs = t * n
    f_lr = _lr(n_obs, sse_lin, sse_f)
    c_lr = _lr(n_obs, sse_lin, best_c[0])
    f_p = _boundary_p(f_lr)
    c_p = min(1.0, len(CARREAU_QUANTILES) * _boundary_p(c_lr))
    passed = {"forchheimer": (f_p, sse_f), "carreau": (c_p, best_c[0])}
    passed = {k: v for k, v in passed.items() if v[0] < alpha}
    verdict = min(passed, key=lambda k: passed[k][1]) if passed else "linear"
    s2 = design.scale**2
    return Rung4Fit(
        sample=[design.quarters[0], design.quarters[-1]], n_obs=n_obs, c_names=list(c_names),
        sse_linear=sse_lin * s2, sse_forchheimer=sse_f * s2, sse_carreau=best_c[0] * s2,
        forchheimer_beta=float(beta / design.scale), carreau_ratio=best_c[1],
        carreau_scale=best_c[2] * design.scale, forchheimer_lr=f_lr, forchheimer_p=f_p,
        carreau_lr=c_lr, carreau_p=c_p, alpha=float(alpha), verdict=verdict)


# --- one variable, one role ---------------------------------------------------------------------

def identify_roles(fits, threshold: float, *, variables=None) -> dict:
    """One variable, one role (§11) over the contender evidence of `fits`.

    `variables` maps a contender name to the economic variable behind it (default: itself), so
    one variable offered in two slots can be caught. A contender with inclusion below
    `threshold` is "empty". A variable included at or above it in two or more slots keeps one
    role only if the same slot carries the larger effect in at least `threshold` of the bags in
    which any of them is selected and in every era; the winner is then "identified" and the
    other slots' contenders "excluded"; otherwise all of them are "not identified". A slot is
    "filled" (with its identified contenders), "not identified", or "empty". Each contender
    must come from one fit only.
    """
    variables = dict(variables or {})
    evidence = [(f, ev) for f, fit in enumerate(fits) for ev in fit.contenders.values()]
    names = [ev.name for _, ev in evidence]
    if len(set(names)) != len(names):
        raise ValueError("a contender appears in more than one fit")
    by_var: dict[str, list] = {}
    for f, ev in evidence:
        by_var.setdefault(variables.get(ev.name, ev.name), []).append((f, ev))

    contenders, var_out = {}, {}
    for var, items in by_var.items():
        strong = [(f, ev) for f, ev in items if ev.inclusion >= threshold]
        slots = sorted({ev.slot for _, ev in strong})
        verdicts = {ev.name: "empty" for _, ev in items}
        role, share, era_winners = None, None, []
        if len(slots) == 1:
            role = slots[0]
            verdicts.update({ev.name: "identified" for _, ev in strong})
        elif len(slots) > 1:
            role, share, era_winners = _winner(strong)
            if role is not None and share >= threshold and all(w == role for w in era_winners):
                for _, ev in strong:
                    verdicts[ev.name] = "identified" if ev.slot == role else "excluded"
            else:
                role = None
                verdicts.update({ev.name: "not identified" for _, ev in strong})
        verdict = ("not identified" if len(slots) > 1 and role is None
                   else "identified" if role is not None else "empty")
        var_out[var] = {"verdict": verdict, "role": role, "slots_included": slots,
                        "winner_share": share, "era_winners": era_winners,
                        "contenders": [ev.name for _, ev in items]}
        for _, ev in items:
            contenders[ev.name] = {
                "variable": var, "slot": ev.slot, "verdict": verdicts[ev.name],
                "inclusion": ev.inclusion, "coefficient": ev.coefficient, "effect": ev.effect,
                "era_signs": [int(np.sign(c)) for c in ev.era_coefficients], "era_t": ev.era_t}

    slots_out: dict[str, dict] = {}
    for name, info in contenders.items():
        entry = slots_out.setdefault(info["slot"], {"identified": [], "verdict": "empty"})
        if info["verdict"] == "identified":
            entry["identified"].append(name)
    for slot, entry in slots_out.items():
        states = {c["verdict"] for c in contenders.values() if c["slot"] == slot}
        entry["verdict"] = ("filled" if entry["identified"] else
                            "not identified" if "not identified" in states else "empty")
    return {"threshold": float(threshold), "contenders": contenders, "variables": var_out,
            "slots": slots_out}


def _winner(strong):
    """Slot with the larger effect per bag (same fit only) and per era."""
    fits = {f for f, _ in strong}
    if len(fits) != 1:
        return None, 0.0, []
    bag_slots = []
    n_bags = min(len(ev.bag_effects) for _, ev in strong)
    for b in range(n_bags):
        live = [(ev.bag_effects[b], ev.slot) for _, ev in strong if ev.bag_coefficients[b] != 0]
        if live:
            bag_slots.append(max(live)[1])
    if not bag_slots:
        return None, 0.0, []
    counts = {s: bag_slots.count(s) for s in set(bag_slots)}
    role = max(counts, key=counts.get)
    n_eras = min(len(ev.era_effects) for _, ev in strong)
    era_winners = [max((ev.era_effects[e], ev.slot) for _, ev in strong)[1]
                   for e in range(n_eras)]
    return role, counts[role] / len(bag_slots), era_winners

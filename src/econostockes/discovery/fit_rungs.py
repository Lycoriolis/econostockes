"""Rungs 1-4 and the temperature slot of the flux ladder. Methods: `econostockes.discovery.fit`."""

import dataclasses
import math
from dataclasses import dataclass

import numpy as np
from scipy import optimize, signal, stats

from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.fit_core import (
    Design,
    assemble,
    bilinear,
    block_bootstrap,
    check_bagging,
    coefficients,
    era_rows,
    flux_shares,
    node_flux,
    penalised_qp,
    residual_rms,
    select_rows,
    slot_names,
    solve_bilinear,
)
from econostockes.discovery.panel import DiscoveryPanel

MEM_TAUS = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
TAU_GRID = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0)
RHO_GRID = (-0.6, -0.3, 0.0, 0.2, 0.4, 0.6, 0.8, 0.9)
CARREAU_QUANTILES = (0.5, 0.9)
SPREAD_CONTROL = "inv_spread"

# --- results ------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ContenderEvidence:
    """Graded evidence for one contender in one slot (coefficients in the fit's gauge)."""

    name: str
    slot: str
    coefficient: float          # full sample, penalised
    effect: float               # |flux it carries| / |fitted flux| (variance share for T)
    inclusion: float            # fraction of block-bootstrap bags where it is selected
    bag_coefficients: list[float]
    bag_effects: list[float]
    era_coefficients: list[float]   # unpenalised refit per era
    era_t: list[float | None]       # era coefficient / its block-bootstrap sd (None if sd = 0)
    era_effects: list[float]        # per era, from the same model the bags use (same penalties)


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
    weights: list[list[float]]  # the w_ij of the contender set fitted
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
    n_bags: int
    block_len: int
    variants: dict[str, VariantFit]     # "darcy", "circulation", "memory", "circulation+memory"
    circulation_selected: bool
    memory_selected: bool
    contenders: dict[str, ContenderEvidence]    # the strain contender, bagged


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
              c_names=None) -> RungFit:
    """Joint bilinear Darcy fit with bagged inclusion and per-era refits (`discovery.fit`).

    `phi_names` / `c_names` default to every potential / conductance contender of the set.
    The baseline conductance is the set's own w_ij (`contenders.weights`, R17).
    """
    check_bagging(n_bags, block_len)
    phi_names = slot_names(contenders, "phi", phi_names)
    c_names = slot_names(contenders, "c", c_names)
    design = assemble(panel, contenders, phi_names, c_names)
    t = len(design.quarters)
    everything = np.arange(t)
    full = solve_bilinear(design, everything, l1_phi, l1_c)
    names = phi_names + c_names
    slots = ["phi"] * len(phi_names) + ["c"] * len(c_names)

    bags, bag_effects = [], []
    for _ in range(n_bags):
        idx = block_bootstrap(t, block_len, rng)
        sol = solve_bilinear(design, idx, l1_phi, l1_c)
        bags.append(coefficients(design, sol))
        bag_effects.append(flux_shares(design, idx, sol))
    eras, era_coefs, era_t, era_effects = [], [], [], []
    for span, rows in era_rows(design.quarters):
        sol = solve_bilinear(design, rows, 0.0, 0.0)
        coefs = coefficients(design, sol)
        draws = np.array([coefficients(design, solve_bilinear(
            design, rows[block_bootstrap(len(rows), block_len, rng)], 0.0, 0.0))
            for _ in range(n_bags)]).reshape(n_bags, len(names))
        eras.append(span)
        era_coefs.append(coefs)
        era_t.append([_t_like(coefs[k], draws[:, k]) for k in range(len(names))])
        penalised = solve_bilinear(design, rows, l1_phi, l1_c)
        era_effects.append(flux_shares(design, rows, penalised))

    y, G, _, _ = select_rows(design, everything)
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
        flux_scale=design.scale, weights=design.weights.tolist(),
        contenders=_evidence(names, slots, coefficients(design, full),
                             flux_shares(design, everything, full),
                             np.array(bags).reshape(n_bags, len(names)),
                             np.array(bag_effects).reshape(n_bags, len(names)),
                             era_coefs, era_t, era_effects))


def _rung1_flux(design: Design, fit: RungFit) -> tuple[np.ndarray, np.ndarray]:
    """Fitted Darcy inflow (T, n) and conductance (T, n, n), J units, from a rung-1 result."""
    w = np.concatenate([fit.alpha[:-1], [fit.contenders[k].coefficient for k in design.phi_names]])
    theta = np.array([fit.baseline] + [fit.contenders[k].coefficient for k in design.c_names])
    cond = np.tensordot(theta, design.cond, axes=1)
    return node_flux(cond, design.basis @ w), cond


# --- temperature --------------------------------------------------------------------------------

def fit_temperature(panel: DiscoveryPanel, contenders: ContenderSet, rung1: RungFit, *,
                    l1_T: float, n_bags: int, block_len: int, rng: np.random.Generator,
                    t_names=None) -> RungFit:
    """Temperature contenders from the squared rung-1 residuals (`discovery.fit`).

    Fitted on the quarters where every temperature contender and the rung-1 contenders exist,
    with the same w_ij as `rung1` (a contender set with other weights is refused).
    """
    check_bagging(n_bags, block_len)
    t_names = slot_names(contenders, "T", t_names)
    phi_names = [k for k, e in rung1.contenders.items() if e.slot == "phi"]
    c_names = [k for k, e in rung1.contenders.items() if e.slot == "c"]
    design = assemble(panel, contenders, phi_names, c_names, start_names=t_names)
    if not np.array_equal(design.weights, np.asarray(rung1.weights)):
        raise ValueError("contenders carry other weights w_ij than the rung-1 fit")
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
    lam = np.array([0.0] + [l1_T * residual_rms(flat[:, k], flat[:, :1]) for k in range(1, m)])
    nonneg = np.ones(m, dtype=bool)

    def solve(idx, penalty):
        a, b = X[idx].reshape(-1, m), target[idx].reshape(-1)
        coef = penalised_qp(a.T @ a / len(b), a.T @ b / len(b), lam * penalty, nonneg, np.zeros(m))
        parts = [np.linalg.norm(a[:, k] * coef[k]) for k in range(1, m)]
        total = np.linalg.norm(a @ coef)
        return coef, np.array(parts) / total if total > 0 else np.zeros(m - 1)

    everything = np.arange(t)
    full, effects = solve(everything, 1.0)
    bags, bag_effects = [], []
    for _ in range(n_bags):
        coef, eff = solve(block_bootstrap(t, block_len, rng), 1.0)
        bags.append(coef[1:])
        bag_effects.append(eff)
    eras, era_coefs, era_t, era_effects = [], [], [], []
    for span, rows in era_rows(design.quarters):
        coef, _ = solve(rows, 0.0)
        draws = np.array([solve(rows[block_bootstrap(len(rows), block_len, rng)], 0.0)[0][1:]
                          for _ in range(n_bags)]).reshape(n_bags, m - 1)
        eras.append(span)
        era_coefs.append(coef[1:])
        era_t.append([_t_like(coef[1 + k], draws[:, k]) for k in range(m - 1)])
        era_effects.append(solve(rows, 1.0)[1])
    fitted = X.reshape(-1, m) @ full
    flat = target.reshape(-1)
    return RungFit(
        rung=1, sample=[design.quarters[0], design.quarters[-1]], n_quarters=t, eras=eras,
        penalties={"l1_T": float(l1_T)}, n_bags=int(n_bags), block_len=int(block_len),
        alpha=list(rung1.alpha), baseline=float(full[0]), kappa=rung1.kappa,
        r2=float(1 - np.sum((flat - fitted)**2) / np.sum((flat - flat.mean())**2)),
        flux_scale=design.scale, weights=design.weights.tolist(), kind="temperature",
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
        sol = solve_bilinear(design, idx, 0.0, 0.0, F=F)
        if best is None or sol.sse < best[0].sse:
            best = (sol, F, tc)
    return best


def _predict(design, idx, sol, F):
    y, G, _, f = select_rows(design, idx, F)
    fitted = np.tensordot(sol.theta, G, axes=1) @ sol.w
    if f is not None:
        fitted = fitted + f @ sol.v
    return y, fitted


def _strain_share(design, idx, sol, F) -> float:
    """|inflow carried by the strain memory| / |fitted inflow| on rows idx."""
    _, G, _, f = select_rows(design, idx, F)
    total = np.linalg.norm(np.tensordot(sol.theta, G, axes=1) @ sol.w + f @ sol.v)
    return float(np.linalg.norm(f[:, -1] * sol.v[-1]) / total) if total > 0 else 0.0


def _strain_bag(design, idx, x, mem_taus, min_gain):
    """One bag: rung 1 and the memory variant fitted on the bag's quarters, compared on the
    quarters the bag left out. Returns (mem_gain, share), both 0 unless the gain > min_gain."""
    out = np.setdiff1d(np.arange(design.y.shape[0]), idx)
    if not len(out):
        return 0.0, 0.0
    base, F0, _ = _fit_variant(design, idx, None, None, mem_taus)
    mem, F, _ = _fit_variant(design, idx, None, x, mem_taus)
    y, fit0 = _predict(design, out, base, F0)
    _, fit1 = _predict(design, out, mem, F)
    if 1 - np.sum((y - fit1)**2) / np.sum((y - fit0)**2) <= min_gain:
        return 0.0, 0.0
    return float(mem.v[-1] * design.scale), _strain_share(design, idx, mem, F)


def fit_rung2(panel: DiscoveryPanel, contenders: ContenderSet, *, n_folds: int,
              min_gain: float, n_bags: int, block_len: int, rng: np.random.Generator,
              phi_names=None, c_names=None, strain_name: str = "credit_growth_3y",
              mem_taus=MEM_TAUS) -> Rung2Fit:
    """Circulation and strain memory against rung 1 (`discovery.fit`).

    Unpenalised refits on the given support (`phi_names`, `c_names`; default every contender
    of the slot): a lasso would let the unpenalised circulation absorb the shrunken alpha.
    Every variant, rung 1 included, is fitted on the quarters where the strain contender exists.
    A component is selected when its blocked K-fold held-out gain over rung 1 exceeds
    `min_gain`. The strain contender's evidence is bagged like rung 1's: in each of `n_bags`
    moving-block bootstrap resamples of quarters, rung 1 and the memory variant are fitted on
    the bag and compared on the quarters it left out; the term is selected in that bag when
    the gain there exceeds `min_gain`.
    """
    if n_folds < 2:
        raise ValueError(f"n_folds must be >= 2 (got {n_folds})")
    check_bagging(n_bags, block_len)
    phi_names = slot_names(contenders, "phi", phi_names)
    c_names = slot_names(contenders, "c", c_names)
    slot_names(contenders, "strain", [strain_name])
    design = assemble(panel, contenders, phi_names, c_names, start_names=[strain_name])
    t, n = design.y.shape
    if n_folds > t:
        raise ValueError(f"n_folds ({n_folds}) exceeds the {t} quarters of the sample")
    start = panel.quarters.index(design.quarters[0])
    x = np.asarray(contenders[strain_name][start:], dtype=float)
    F_circ = np.broadcast_to(np.vstack([np.eye(n - 1), -np.ones(n - 1)]), (t, n, n - 1))
    specs = {"darcy": (None, None), "circulation": (F_circ, None), "memory": (None, x),
             "circulation+memory": (F_circ, x)}
    folds = np.array_split(np.arange(t), n_folds)
    everything = np.arange(t)
    eras = era_rows(design.quarters)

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
        if fc is not None or xs is not None:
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
    bags = np.array([_strain_bag(design, block_bootstrap(t, block_len, rng), x, mem_taus,
                                 min_gain) for _ in range(n_bags)])
    era_t, era_effects = [], []
    for (_, rows), coef in zip(eras, memory.era_mem_gain, strict=True):
        draws = np.array([_fit_variant(design, rows[block_bootstrap(len(rows), block_len, rng)],
                                       None, x, [memory.mem_tau])[0].v[-1] * design.scale
                          for _ in range(n_bags)])
        era_t.append(_t_like(coef, draws))
        es, Fe, _ = _fit_variant(design, rows, None, x, [memory.mem_tau])
        era_effects.append(_strain_share(design, rows, es, Fe))
    strain = ContenderEvidence(
        name=strain_name, slot="strain", coefficient=memory.mem_gain,
        effect=_strain_share(design, everything, sol, F),
        inclusion=float(np.mean(bags[:, 0] != 0)),
        bag_coefficients=[float(b) for b in bags[:, 0]],
        bag_effects=[float(b) for b in bags[:, 1]],
        era_coefficients=list(memory.era_mem_gain), era_t=era_t, era_effects=era_effects)
    return Rung2Fit(
        sample=[design.quarters[0], design.quarters[-1]], n_quarters=t, n_folds=int(n_folds),
        min_gain=float(min_gain), n_bags=int(n_bags), block_len=int(block_len),
        variants=variants, circulation_selected=variants["circulation"].heldout_gain > min_gain,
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


def _dynamic_design(design: Design, tau: float, rho: float):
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
    return bilinear(y, G, basis, None, design.penalty, 0.0, 0.0, theta0).sse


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
              c_names=None, tau_max: float = 8.0) -> Rung3Fit:
    """Homogeneous inertia tau and the common-factor test (`discovery.fit`); unpenalised."""
    phi_names = slot_names(contenders, "phi", phi_names)
    c_names = slot_names(contenders, "c", c_names)
    design = assemble(panel, contenders, phi_names, c_names)
    t, n = design.y.shape
    theta0 = solve_bilinear(design, np.arange(t), 0.0, 0.0).theta     # warm start: static Darcy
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
    for span, rows in era_rows(design.quarters):     # the first quarter only lags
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
              c_names=None) -> Rung4Fit:
    """Forchheimer against Carreau after the 1/Baa spread conductance (`discovery.fit`)."""
    phi_names = slot_names(contenders, "phi", phi_names)
    c_names = slot_names(contenders, "c", c_names)
    if contenders.slots.get(SPREAD_CONTROL) != "c":
        raise ValueError(f"rung 4 needs the 1/Baa spread control: {SPREAD_CONTROL!r} must be a "
                         "conductance contender of the set")
    if SPREAD_CONTROL not in c_names:
        c_names.append(SPREAD_CONTROL)
    design = assemble(panel, contenders, phi_names, c_names)
    t, n = design.y.shape
    sol = solve_bilinear(design, np.arange(t), 0.0, 0.0)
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


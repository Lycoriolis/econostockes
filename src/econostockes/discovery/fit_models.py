"""Fluid-ladder models fitted on a panel and simulated forward from its last quarter (design §6
Stage 3 test 3; the Task 9 checkpoint). Pre-registration: `fit_design`.

A `ModelSpec` names the potential and conductance contenders offered and the ladder terms:
- select=True: the penalised rung-1 fit (frozen l1_phi, l1_c) picks the support; with
  refit=False its penalised coefficients are the model (the rung-1 model), with refit=True the
  support is refitted unpenalised with the higher-rung term (as fit_rung2/3/4 do);
- select=False: the names are the support, refitted unpenalised (the checkpoint models);
- circulation / memory (rung 2, `fit_rungs._fit_variant`), inertia (rung 3, white errors,
  tau profiled as in fit_rung3), drag "forchheimer" / "carreau" (rung 4, 1/spread always in the
  conductance, as fit_rung4);
- heat: temperature contenders of the conservative edge noise (penalised l1_T when select,
  else unpenalised), or `edge_noise=True` with none for a constant temperature T_0.
`fit_ladder` fits a spec on the quarters of a panel (cut at a forecast origin, or the whole fit
window); `simulate` rolls it forward from that panel's last quarter t0 with the shared
exogenous paths, using only t0 information (see `fit_design`, test 3).

Units: J (quarterly amounts / Y_t); conductances in J per unit potential gap; potential
coefficients beta on the standardised contenders in the Var(phi) = 1 gauge, alpha with sum 0.
"""

import math
from dataclasses import dataclass, field, replace

import numpy as np
from scipy import optimize

from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.fit_core import (
    assemble,
    bilinear,
    penalised_qp,
    residual_rms,
    solve_bilinear,
)
from econostockes.discovery.fit_rungs import (
    CARREAU_QUANTILES,
    TAU_GRID,
    _carreau,
    _dynamic_design,
    _fit_variant,
    _forchheimer,
    _profile,
    _relaxation,
    darcy_inertia_filter,
)
from econostockes.discovery.forecast import ExogenousForecast, _fit_exogenous, gaussian_draws
from econostockes.discovery.panel import DiscoveryPanel

N = 8
P_PERP = np.eye(N) - np.ones((N, N)) / N
NFW = "net_fin_worth_gdp"
SPREAD = "inv_spread"
MASS_EDGES = ("pair_mass", "gravity")
DRAGS = ("linear", "forchheimer", "carreau")


@dataclass(frozen=True)
class ModelSpec:
    name: str
    phi_names: tuple = ()
    c_names: tuple = ()
    select: bool = True
    refit: bool = False
    circulation: bool = False
    memory: bool = False
    inertia: bool = False
    drag: str = "linear"
    heat: tuple = ()
    edge_noise: bool = False
    strain_name: str = "credit_growth_3y"

    def __post_init__(self):
        if self.drag not in DRAGS:
            raise ValueError(f"drag must be one of {DRAGS}")
        if sum([self.circulation or self.memory, self.inertia, self.drag != "linear"]) > 1:
            raise ValueError("one higher-rung term family per model")


@dataclass(frozen=True)
class Settings:
    l1_phi: float
    l1_c: float
    l1_T: float
    mem_taus: tuple
    tau_max: float
    exog_p: int


@dataclass(eq=False)
class LadderFit:
    """A fitted model (JSON part: `parameters()`) and the state its simulation starts from."""

    spec: ModelSpec
    sample: list
    phi_names: list
    c_names: list
    alpha: np.ndarray
    beta: np.ndarray
    theta0: float
    theta: np.ndarray
    kappa: float | None
    circulation_inflow: np.ndarray | None
    mem_gain: float | None
    mem_tau: float | None
    tau: float
    drag_beta: float
    carreau_ratio: float
    carreau_scale: float
    t_names: list
    T0: float | None
    gamma: np.ndarray | None
    resid_cov_perp: np.ndarray
    slack: dict
    r2_perp: float
    weights: np.ndarray
    stats: object
    state: dict = field(default_factory=dict)

    @property
    def n_params(self) -> int:
        """alpha (n-1), non-zero slopes and conductances, higher-rung and noise parameters."""
        k = (N - 1) + int(np.count_nonzero(self.beta)) + 1 + int(np.count_nonzero(self.theta))
        k += (N - 1) if self.circulation_inflow is not None else 0
        k += 2 if self.mem_gain is not None else 0
        k += 1 if self.spec.inertia else 0
        k += {"linear": 0, "forchheimer": 1, "carreau": 2}[self.spec.drag]
        if self.T0 is not None:
            k += 1 + int(np.count_nonzero(self.gamma))
        else:
            k += N * (N - 1) // 2
        return k + 2 + len(self.slack["a"])

    def parameters(self) -> dict:
        return {
            "model": self.spec.name, "sample": list(self.sample),
            "phi_names": list(self.phi_names), "beta": [float(b) for b in self.beta],
            "alpha": [float(a) for a in self.alpha], "kappa": self.kappa,
            "c_names": list(self.c_names), "theta0": float(self.theta0),
            "theta": [float(t) for t in self.theta],
            "circulation_inflow": None if self.circulation_inflow is None
            else [float(v) for v in self.circulation_inflow],
            "mem_gain": self.mem_gain, "mem_tau": self.mem_tau, "strain_name":
            self.spec.strain_name if self.mem_gain is not None else None,
            "tau": float(self.tau), "drag": self.spec.drag, "drag_beta": float(self.drag_beta),
            "carreau_ratio": float(self.carreau_ratio),
            "carreau_scale": float(self.carreau_scale), "carreau_index": 0.0,
            "temperature": None if self.T0 is None else {
                "T0": float(self.T0), "t_names": list(self.t_names),
                "gamma": [float(g) for g in self.gamma]},
            "resid_cov_perp": self.resid_cov_perp.tolist(),
            "slack_ar": {"intercept": float(self.slack["c"]),
                         "a": [float(a) for a in self.slack["a"]],
                         "sigma": float(self.slack["sigma"])},
            "r2_perp": float(self.r2_perp), "n_params": self.n_params,
            "weights": self.weights.tolist()}


# --- slicing ------------------------------------------------------------------------------------

def slice_panel(panel: DiscoveryPanel, start: int, stop: int | None = None) -> DiscoveryPanel:
    """Target quarters [start:stop] (the history axis is cut at the new last quarter)."""
    stop = len(panel.quarters) if stop is None else stop
    quarters = list(panel.quarters[start:stop])
    h = panel.history_quarters.index(quarters[-1]) + 1
    cut = {k: getattr(panel, k)[start:stop].copy() for k in
           ("rho", "rho_prev", "J", "S", "g", "Y", "spread", "continuity_residual")}
    cut.update({k: getattr(panel, k)[:h].copy() for k in
                ("fl_assets", "fl_liabilities", "fu_assets", "fu_liabilities", "gross_saving",
                 "gdp_history", "Y_history", "spread_history")})
    return replace(panel, quarters=quarters, history_quarters=list(panel.history_quarters[:h]),
                   **cut)


def slice_contenders(cs: ContenderSet, start: int, stop: int | None = None) -> ContenderSet:
    """Rows [start:stop]; a first valid quarter before the new start moves to it."""
    stop = len(cs.quarters) if stop is None else stop
    quarters = list(cs.quarters[start:stop])
    first = {k: (v if cs.quarters.index(v) >= start else quarters[0])
             for k, v in cs.first_valid.items()}
    return replace(cs, quarters=quarters,
                   standardized={k: v[start:stop] for k, v in cs.standardized.items()},
                   raw={k: v[start:stop] for k, v in cs.raw.items()}, first_valid=first)


# --- fitting ------------------------------------------------------------------------------------

def _law(drag: str, beta: float, ratio: float, scale: float):
    if drag == "forchheimer":
        return lambda d: _forchheimer(d, beta)
    if drag == "carreau":
        return lambda d: _carreau(d, ratio, scale)
    return lambda d: d


def _law_fit(design, sol, law, law0, law_bounds):
    """fit_rungs._law_fit, returning the potential and conductance coefficients as well."""
    y, basis, cond = design.y, design.basis, design.cond
    p, m = len(sol.w), len(sol.theta)
    flat_basis = basis.reshape(-1, p)
    pin = math.sqrt(y.size)

    def residuals(z):
        w, theta, extra = z[:p], z[p:p + m], z[p + m:]
        phi = basis @ w
        c = np.tensordot(theta, cond, axes=1)
        d = c * (phi[:, None, :] - phi[:, :, None])
        return np.append((y - law(d, *extra).sum(axis=2)).ravel(),
                         pin * (np.std(flat_basis @ w) - 1.0))

    z0 = np.concatenate([sol.w, sol.theta, law0])
    lower = np.concatenate([np.full(p, -np.inf), np.zeros(m), [b[0] for b in law_bounds]])
    upper = np.concatenate([np.full(p, np.inf), np.full(m, np.inf), [b[1] for b in law_bounds]])
    res = optimize.least_squares(residuals, np.clip(z0, lower, upper), bounds=(lower, upper),
                                 x_scale="jac")
    return float(np.sum(res.fun[:-1] ** 2)), res.x[:p], res.x[p:p + m], res.x[p + m:]


def _drag_fit(design, lin, drag):
    """(w, theta, beta, ratio, scale) in design units; the linear fit when the law does not
    lower the SSE (as fit_rung4)."""
    phi = design.basis @ lin.w
    drive = np.abs(np.tensordot(lin.theta, design.cond, axes=1)
                   * (phi[:, None, :] - phi[:, :, None]))
    if not (drive > 0).any():
        return lin.w, lin.theta, 0.0, 1.0, 1.0
    typical = float(np.median(drive[drive > 0]))
    if drag == "forchheimer":
        sse, w, th, (beta,) = _law_fit(design, lin, _forchheimer, [0.1 / typical],
                                       [(0.0, np.inf)])
        return (w, th, float(beta), 1.0, 1.0) if sse < lin.sse else (lin.w, lin.theta, 0.0,
                                                                      1.0, 1.0)
    best = (lin.sse, lin.w, lin.theta, 1.0, typical)
    for qtl in CARREAU_QUANTILES:
        scale = float(np.quantile(drive[drive > 0], qtl))
        sse, w, th, (ratio,) = _law_fit(design, lin, lambda d, r, s=scale: _carreau(d, r, s),
                                        [2.0], [(1.0, 1e3)])
        if sse < best[0]:
            best = (sse, w, th, float(ratio), scale)
    return best[1], best[2], 0.0, best[3], best[4]


def _ar_fit(z: np.ndarray, p: int) -> dict:
    """Per-series AR(p) with intercept (forecast.py's exogenous "ar" model) on z (T, k)."""
    c, A, cov = _fit_exogenous(z, p, "ar")
    return {"c": c, "A": A, "cov": cov, "last": z[-p:].copy()}


def _ar_paths(model: dict, steps: int, n_paths: int, rng, last=None) -> np.ndarray:
    """(n_paths, steps, k) continuations of the AR from `last` (p, k) (default: the fit's)."""
    p = model["A"].shape[0]
    state = np.broadcast_to(model["last"] if last is None else last,
                            (n_paths, p, model["c"].shape[0])).copy()
    shocks = gaussian_draws(model["cov"], (n_paths, steps), rng)
    out = np.empty((n_paths, steps, model["c"].shape[0]))
    for s in range(steps):
        new = model["c"] + sum(state[:, p - 1 - lag] @ model["A"][lag].T for lag in range(p)) \
            + shocks[:, s]
        out[:, s] = new
        state = np.concatenate([state[:, 1:], new[:, None]], axis=1)
    return out


def _heat_fit(J, flux, cond, zs: list, l1: float):
    """fit_temperature's non-negative lasso of the squared residuals: (T_0, gamma)."""
    resid2 = (J - flux) ** 2
    scale = float(np.sqrt(np.mean(resid2 ** 2)))
    degree = cond.sum(axis=2)
    cols = [2 * degree] + [z * degree + np.einsum("tij,tj->ti", cond, z) for z in zs]
    m = len(cols)
    flat = (np.stack(cols, axis=-1) / scale).reshape(-1, m)
    target = (resid2 / scale).reshape(-1)
    lam = np.array([0.0] + [l1 * residual_rms(flat[:, k], flat[:, :1]) for k in range(1, m)])
    coef = penalised_qp(flat.T @ flat / len(target), flat.T @ target / len(target), lam,
                        np.ones(m, dtype=bool), np.zeros(m))
    return float(coef[0]), coef[1:]


def _support(panel, cs, spec, settings, extra):
    if not spec.select:
        return list(spec.phi_names), list(spec.c_names), None
    d0 = assemble(panel, cs, list(spec.phi_names), list(spec.c_names), start_names=extra)
    sol = solve_bilinear(d0, np.arange(len(d0.quarters)), settings.l1_phi, settings.l1_c)
    na = d0.n_alpha
    phi = [k for k, w in zip(d0.phi_names, sol.w[na:]) if w != 0]
    c = [k for k, t in zip(d0.c_names, sol.theta[1:]) if t != 0]
    return phi, c, (d0, sol)


def fit_ladder(panel: DiscoveryPanel, cs: ContenderSet, spec: ModelSpec,
               settings: Settings) -> LadderFit:
    """Fit `spec` on every quarter of `panel` (cut at the origin) from the common valid start."""
    extra = ([spec.strain_name] if spec.memory else []) + list(spec.heat)
    phi, c, penalised = _support(panel, cs, spec, settings, extra)
    if spec.drag != "linear" and SPREAD not in c:
        c = c + [SPREAD]
    if penalised is not None and not spec.refit:
        design, sol = penalised
        phi, c = list(design.phi_names), list(design.c_names)
    else:
        design = assemble(panel, cs, phi, c, start_names=extra)
    t = len(design.quarters)
    idx = np.arange(t)
    start = panel.quarters.index(design.quarters[0])
    x_strain = np.asarray(cs[spec.strain_name][start:], dtype=float) if spec.memory else None
    tau, beta_d, ratio, cscale = 0.0, 0.0, 1.0, 1.0
    F = None
    mem_tau = None
    if penalised is not None and not spec.refit:
        pass
    elif spec.circulation or spec.memory:
        F_circ = (np.broadcast_to(np.vstack([np.eye(N - 1), -np.ones(N - 1)]), (t, N, N - 1))
                  if spec.circulation else None)
        sol, F, mem_tau = _fit_variant(design, idx, F_circ, x_strain, settings.mem_taus)
    elif spec.inertia:
        theta0 = solve_bilinear(design, idx, 0.0, 0.0).theta
        taus = [tc for tc in TAU_GRID if tc <= settings.tau_max]
        (tau, _), _ = _profile(design, [(tc, 0.0) for tc in taus],
                               [(0.0, settings.tau_max), None], theta0)
        y, G, basis = _dynamic_design(design, tau, 0.0)
        sol = bilinear(y, G, basis, None, design.penalty, 0.0, 0.0, theta0)
    else:
        sol = solve_bilinear(design, idx, 0.0, 0.0)
        if spec.drag != "linear":
            w, th, beta_d, ratio, cscale = _drag_fit(design, sol, spec.drag)
            sol = replace(sol, w=w, theta=th)
    s = design.scale
    na = design.n_alpha
    w = sol.w[:na + len(phi)]
    alpha = np.append(w[:na], -w[:na].sum())
    beta = w[na:]
    theta_all = sol.theta * s
    cond = np.tensordot(theta_all, design.cond, axes=1)             # (t, n, n) J units
    pot = design.basis @ w
    drive = cond * (pot[:, None, :] - pot[:, :, None])
    law = _law(spec.drag, beta_d / s, ratio, cscale * s)
    darcy = law(drive).sum(axis=2)
    circ = mem_gain = None
    fitted = darcy.copy()
    if F is not None:
        v = sol.v * s
        if spec.circulation:
            circ = np.vstack([np.eye(N - 1), -np.ones(N - 1)]) @ v[:N - 1]
            fitted = fitted + circ
        if spec.memory:
            mem_gain = float(v[-1])
            fitted = fitted + F[:, :, -1] * mem_gain
    if spec.inertia:
        fitted = darcy_inertia_filter(darcy, tau)
    J = np.asarray(panel.J[start:, :N], dtype=float)
    resid = J - fitted
    perp = resid @ P_PERP
    jp = J @ P_PERP
    r2 = 1.0 - float(np.sum(perp ** 2) / np.sum((jp - jp.mean(axis=0)) ** 2))
    T0 = gamma = None
    t_names = list(spec.heat)
    if spec.heat or spec.edge_noise:
        zs = [np.asarray(cs[k][start:], dtype=float) for k in t_names]
        T0, gamma = _heat_fit(J, fitted, cond, zs, settings.l1_T if spec.select else 0.0)
    slack = np.asarray(panel.J[start:, N], dtype=float)
    slack_ar = _ar_fit(slack[:, None], settings.exog_p)
    state = {"darcy_last": darcy[-1].copy(), "fitted_last": fitted[-1].copy()}
    if spec.memory:
        decay, gap = _relaxation(mem_tau)
        m = x_strain[0].copy()
        for row in x_strain:
            m = row + (m - row) * decay
        state["memory"] = m
        state["mem_decay_gap"] = (decay, gap)
    kappa = None
    if NFW in phi:
        kappa = float(beta[phi.index(NFW)] / cs.stats.stds[NFW])
    out = LadderFit(
        spec=spec, sample=[design.quarters[0], design.quarters[-1]], phi_names=phi, c_names=c,
        alpha=alpha, beta=np.asarray(beta, dtype=float), theta0=float(theta_all[0]),
        theta=np.asarray(theta_all[1:], dtype=float), kappa=kappa, circulation_inflow=circ,
        mem_gain=mem_gain, mem_tau=None if mem_tau is None else float(mem_tau), tau=float(tau),
        drag_beta=float(beta_d / s), carreau_ratio=float(ratio), carreau_scale=float(cscale * s),
        t_names=t_names, T0=T0, gamma=gamma, resid_cov_perp=np.cov(perp, rowvar=False),
        slack={"c": float(slack_ar["c"][0]), "a": slack_ar["A"][:, 0, 0].copy(),
               "sigma": float(np.sqrt(slack_ar["cov"][0, 0])), "model": slack_ar},
        r2_perp=r2, weights=np.asarray(design.weights), stats=cs.stats, state=state)
    out.state["contender_ar"] = _contender_models(panel, cs, out, settings.exog_p)
    return out


# --- forecasting contenders ---------------------------------------------------------------------

def _active(names, coefs) -> list[str]:
    return [k for k, v in zip(names, coefs) if v != 0]


def _needed(fit: LadderFit) -> list[str]:
    """The contenders the fitted law uses (non-zero coefficient)."""
    names = _active(fit.phi_names, fit.beta) + _active(fit.c_names, fit.theta)
    if fit.T0 is not None:
        names += _active(fit.t_names, fit.gamma)
    if fit.mem_gain is not None:
        names.append(fit.spec.strain_name)
    return names


def _node_mass(panel: DiscoveryPanel) -> np.ndarray:
    """log node mass (FL^A + FL^L) / Y on the history quarters with a genuine Y."""
    m = (panel.fl_assets + panel.fl_liabilities) / panel.Y_history[:, None]
    ok = np.isfinite(m).all(axis=1)
    return np.log(m[np.argmax(ok):])


def _contender_models(panel, cs, fit, p) -> dict:
    """AR(p) models of the node contenders the law needs beyond the origin (fit_design)."""
    models = {}
    for k in _needed(fit):
        if k in (NFW, SPREAD) or k in models:
            continue
        if k in MASS_EDGES:
            if "log_mass" not in models:
                models["log_mass"] = _ar_fit(_node_mass(panel), p)
            continue
        x = np.asarray(cs[k], dtype=float)
        first = cs.quarters.index(cs.first_valid[k])
        models[k] = _ar_fit(x[first:], p)
    return models


def _contender_paths(fit: LadderFit, cs_full: ContenderSet, t0: str, exog: ExogenousForecast,
                     rng) -> dict:
    """Per name, the standardised contender rows t0+1 .. t0+H for every path, except
    net_fin_worth_gdp beyond t0+1 (it follows the model's own density path)."""
    n_paths, H = exog.n_paths, exog.horizon
    r1 = cs_full.quarters.index(t0) + 1
    stats, w = cs_full.stats, fit.weights
    models = fit.state["contender_ar"]
    sims = {}
    for k, model in models.items():
        p = model["A"].shape[0]
        if k == "log_mass":
            last = model["last"]                                     # log mass up to t0
            sims[k] = _ar_paths(model, max(H - 1, 0), n_paths, rng, last=last)
        else:
            last = np.asarray(cs_full[k][r1 - p + 1:r1 + 1], dtype=float)
            sims[k] = _ar_paths(model, max(H - 1, 0), n_paths, rng, last=last)
    out = {}
    for k in _needed(fit):
        known = np.asarray(cs_full[k][r1], dtype=float)
        arr = np.empty((n_paths, H) + known.shape)
        arr[:, 0] = known
        if H > 1:
            if k == NFW:
                arr[:, 1:] = np.nan
            elif k == SPREAD:
                arr[:, 1:] = (w / exog.spread[:, :H - 1, None, None]) / stats.stds[k]
            elif k in MASS_EDGES:
                m = np.exp(sims["log_mass"])                         # mass at t0+1 .. t0+H-1
                pair = np.sqrt(m[..., :, None] * m[..., None, :]) * w
                if k == "gravity":
                    pair = pair / exog.spread[:, :H - 1, None, None]
                arr[:, 1:] = pair / stats.stds[k]
            else:
                arr[:, 1:] = sims[k]
        out[k] = arr
    return out


# --- simulation ---------------------------------------------------------------------------------

def simulate(fit: LadderFit, info: DiscoveryPanel, cs_full: ContenderSet,
             exog: ExogenousForecast, rng: np.random.Generator) -> np.ndarray:
    """(n_paths, H, 8) inflow paths J_t0+1 .. J_t0+H of the fitted model from info's last quarter.

    Path m uses exogenous path m (S, g, spread). rho follows the exact continuity identity, so
    the kappa rho feedback uses the model's own density path.
    """
    t0 = info.quarters[-1]
    n_paths, H = exog.n_paths, exog.horizon
    X = _contender_paths(fit, cs_full, t0, exog, rng)
    stats = cs_full.stats
    law = _law(fit.spec.drag, fit.drag_beta, fit.carreau_ratio, fit.carreau_scale)
    rho = np.broadcast_to(np.asarray(info.rho[-1], dtype=float), (n_paths, N)).copy()
    slack_model = fit.slack["model"]
    slack_last = np.asarray(info.J[-len(fit.slack["a"]):, N], dtype=float)[:, None]
    slack = _ar_paths(slack_model, H, n_paths, rng, last=slack_last)[..., 0]
    a = b = None
    if fit.spec.inertia and fit.tau > 0:
        a, b = _relaxation(fit.tau)              # exp(-1/tau), tau (1 - exp(-1/tau))
    x_prev = np.broadcast_to(fit.state["fitted_last"], (n_paths, N)).copy()
    d_prev = np.broadcast_to(fit.state["darcy_last"], (n_paths, N)).copy()
    mem = (np.broadcast_to(fit.state["memory"], (n_paths, N)).copy()
           if fit.mem_gain is not None else None)
    out = np.empty((n_paths, H, N))
    off = ~np.eye(N, dtype=bool)
    for k in range(H):
        phi = np.broadcast_to(fit.alpha, (n_paths, N)).copy()
        for j, name in enumerate(fit.phi_names):
            if fit.beta[j] == 0:
                continue
            if name == NFW and k > 0:
                x = (rho - stats.means[NFW]) / stats.stds[NFW]
            else:
                x = X[name][:, k]
            phi += fit.beta[j] * x
        cond = np.broadcast_to(fit.theta0 * fit.weights, (n_paths, N, N)).copy()
        for j, name in enumerate(fit.c_names):
            if fit.theta[j] == 0:
                continue
            cond += fit.theta[j] * np.where(off, X[name][:, k], 0.0)
        darcy = law(cond * (phi[:, None, :] - phi[:, :, None])).sum(axis=2)
        det = darcy
        if fit.circulation_inflow is not None:
            det = det + fit.circulation_inflow
        if mem is not None:
            decay, gap = fit.state["mem_decay_gap"]
            xs = X[fit.spec.strain_name][:, k]
            mbar = xs + (mem - xs) * gap
            mem = xs + (mem - xs) * decay
            det = det + fit.mem_gain * (mbar.sum(axis=1, keepdims=True) - N * mbar)
        if a is not None:
            det = (1 - b) * darcy + (b - a) * d_prev + a * x_prev
        x_prev, d_prev = det, darcy
        if fit.T0 is not None:
            temp = np.full((n_paths, N), fit.T0)
            for j, name in enumerate(fit.t_names):
                if fit.gamma[j] == 0:
                    continue
                temp += fit.gamma[j] * X[name][:, k]
            temp = np.clip(temp, 0.0, None)
            tbar = 0.5 * (temp[:, :, None] + temp[:, None, :])
            upper = np.triu(rng.standard_normal((n_paths, N, N)), 1)
            eta = upper - np.swapaxes(upper, 1, 2)
            noise = (np.sqrt(2 * np.clip(cond, 0.0, None) * tbar) * eta).sum(axis=2)
        else:
            noise = gaussian_draws(fit.resid_cov_perp, (n_paths,), rng)
        J = det + noise - slack[:, k, None] / N
        out[:, k] = J
        rho = (1 - exog.g[:, k, None]) * rho - J + exog.S[:, k]
    return out


def ladder_forecaster(spec: ModelSpec, settings: Settings, cs_full: ContenderSet):
    """A forecast.py forecaster: refit `spec` on the cut panel, simulate from its last quarter."""
    def forecaster(info, exog, rng):
        cs = slice_contenders(cs_full, 0, len(info.quarters))
        if list(cs.quarters) != list(info.quarters):
            raise ValueError("contenders and the cut panel are on different quarters")
        return simulate(fit_ladder(info, cs, spec, settings), info, cs_full, exog, rng)
    return forecaster

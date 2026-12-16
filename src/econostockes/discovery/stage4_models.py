"""Task 9 models (definitions and declared settings: `stage4_design`).

- `Exogenous`: the shared exogenous model of forecast.py (S, g, log spread), fitted on the fit
  window, simulated from its mean with a burn-in: every simulated member gets its own path.
- `FluidSimulator`: M1 / M2 through rust/fluidnet (a picklable callable for `SimulatorModel`).
- `bootstrap_prior`: the ABC prior of M1 / M2 from a moving-block bootstrap of the fit.
- `build_varx_bank`: the M3 bank (residual-bootstrap draws of the matched VARX, one simulation
  each), rows in draw-index order.
- `load_abm_bank`: the M4 bank and its held-out runs.
- `random_walk_paths`, `fit_single_sector`, `single_sector_paths`: Criterion A references.
"""

import dataclasses
import math

import fluidnet
import numpy as np
from scipy import stats

from econostockes.discovery.fit_core import assemble, block_bootstrap, solve_bilinear
from econostockes.discovery.fit_models import NFW, _heat_fit
from econostockes.discovery.forecast import _fit_exogenous, gaussian_draws
from econostockes.discovery.summaries import flow_summaries, summary_names
from econostockes.discovery.varx import fit_varx

N = 8


# --- the shared exogenous model -----------------------------------------------------------------

def run_ar(c: np.ndarray, A: np.ndarray, cov: np.ndarray, n: int, steps: int,
           rng: np.random.Generator, burn_in: int) -> np.ndarray:
    """(n, steps, k) paths of z_t = c + sum_l A_l z_t-l + e_t, e ~ N(0, cov), started at the
    mean (I - sum A)^-1 c and run `burn_in` steps before the kept ones."""
    c = np.asarray(c, dtype=float)
    A = np.asarray(A, dtype=float)
    p, k = A.shape[0], len(c)
    mean = np.linalg.solve(np.eye(k) - A.sum(axis=0), c)
    state = np.broadcast_to(mean, (n, p, k)).copy()                    # oldest first
    shocks = gaussian_draws(cov, (n, burn_in + steps), rng)
    out = np.empty((n, steps, k))
    for s in range(burn_in + steps):
        new = c + sum(state[:, p - 1 - lag] @ A[lag].T for lag in range(p)) + shocks[:, s]
        state = np.concatenate([state[:, 1:], new[:, None]], axis=1)
        if s >= burn_in:
            out[:, s - burn_in] = new
    return out


@dataclasses.dataclass(frozen=True, eq=False)
class Exogenous:
    """z_t = (S_t (8), g_t, log spread_t): forecast.py's exogenous model, fitted on a panel."""

    c: np.ndarray
    A: np.ndarray
    cov: np.ndarray
    model: str
    p: int

    def paths(self, n: int, steps: int, rng: np.random.Generator, burn_in: int) -> np.ndarray:
        return run_ar(self.c, self.A, self.cov, n, steps, rng, burn_in)

    def to_json(self) -> dict:
        return {"model": self.model, "p": self.p, "series": "S_1..S_8, g, log spread",
                "c": self.c.tolist(), "A": self.A.tolist(), "cov": self.cov.tolist()}


def fit_exogenous(panel, *, p: int, model: str) -> Exogenous:
    z = np.column_stack([panel.S, panel.g, np.log(panel.spread)])
    c, A, cov = _fit_exogenous(z, p, model)
    radius = max(abs(np.linalg.eigvals(_companion(A))))
    if radius >= 1:
        raise RuntimeError(f"the exogenous model is not stationary (radius {radius:.3f})")
    return Exogenous(c=c, A=A, cov=cov, model=model, p=p)


def _companion(A: np.ndarray) -> np.ndarray:
    p, k = A.shape[0], A.shape[1]
    top = np.hstack(list(A))
    return np.vstack([top, np.eye(k * (p - 1), k * p)]) if p > 1 else top


# --- M1 / M2 through fluidnet -------------------------------------------------------------------

ALPHA_NAMES = tuple(f"alpha_{i}" for i in range(1, N))


def parameter_names(with_kappa: bool) -> tuple:
    return ALPHA_NAMES + (("kappa",) if with_kappa else ()) + ("theta0", "T0")


@dataclasses.dataclass(frozen=True, eq=False)
class FluidSimulator:
    """J (n, T, 8) of the Darcy law with kappa rho feedback (kappa 0 for M1) on w_ij, constant
    temperature T0, the slack node's AR outside fluidnet, and exogenous S, g paths per member.

    theta rows: alpha_1 .. alpha_7 [, kappa], theta0, T0 (`parameter_names`). theta0 is absorbed
    into alpha, kappa and the temperature (exact: `direct=True` passes theta0 w as the
    conductance instead; tested equal).
    """

    names: tuple
    rho0: np.ndarray
    weights: np.ndarray
    exogenous: Exogenous
    slack_c: float
    slack_a: np.ndarray
    slack_sigma: float
    T: int
    burn_in: int
    substeps: int = 1

    def unpack(self, theta: np.ndarray):
        idx = {k: i for i, k in enumerate(self.names)}
        a = theta[:, [idx[k] for k in ALPHA_NAMES]]
        alpha = np.column_stack([a, -a.sum(axis=1)])
        kappa = theta[:, idx["kappa"]] if "kappa" in idx else np.zeros(len(theta))
        return alpha, kappa, theta[:, idx["theta0"]], theta[:, idx["T0"]]

    def __call__(self, theta, rng: np.random.Generator, direct: bool = False) -> np.ndarray:
        theta = np.atleast_2d(np.asarray(theta, dtype=float))
        n, T = len(theta), self.T
        if n == 0:
            return np.empty((0, T, N))
        z = self.exogenous.paths(n, T, rng, self.burn_in)
        S, g = z[..., :N], z[..., N]
        slack = run_ar([self.slack_c], np.asarray(self.slack_a, dtype=float)[:, None, None],
                       np.array([[self.slack_sigma**2]]), n, T, rng, self.burn_in)[..., 0]
        alpha, kappa, theta0, T0 = self.unpack(theta)
        seed = int(rng.integers(2**63))
        if direct:
            cond = theta0[:, None, None, None] * self.weights
            cond = np.broadcast_to(cond, (n, T, N, N))
            alpha_in, kappa_in, temp = alpha, kappa, T0
        else:
            cond = np.broadcast_to(self.weights, (T, N, N))
            alpha_in, kappa_in, temp = theta0[:, None] * alpha, theta0 * kappa, theta0 * T0
        temperature = np.broadcast_to(np.asarray(temp)[:, None, None], (n, T, N))
        _, inflows, _ = fluidnet.simulate_batch(
            np.asarray(self.rho0, dtype=float), np.ascontiguousarray(S + slack[..., None] / N),
            np.ascontiguousarray(g), np.ascontiguousarray(cond),
            np.ascontiguousarray(alpha_in), kappa=np.ascontiguousarray(kappa_in),
            temperature=np.ascontiguousarray(temperature), substeps=self.substeps, seed=seed,
            batch=n)
        return inflows - slack[..., None] / N


# --- the ABC prior of M1 / M2 -------------------------------------------------------------------

def law_design(panel, cs, with_kappa: bool):
    """The rung-1 design of M1 (alpha only) or M2 (alpha and net_fin_worth_gdp), and its J."""
    design = assemble(panel, cs, [NFW] if with_kappa else [], [])
    start = panel.quarters.index(design.quarters[0])
    return design, np.asarray(panel.J[start:, :N], dtype=float)


def law_parameters(design, J: np.ndarray, idx: np.ndarray, nfw_sd: float | None) -> dict:
    """alpha (8), kappa, theta0, T0 of the unpenalised fit on rows `idx`, as fit_ladder fits
    them (linear Darcy, no contender conductance, constant temperature T0)."""
    sol = solve_bilinear(design, idx, 0.0, 0.0)
    s, na = design.scale, design.n_alpha
    w = sol.w
    alpha = np.append(w[:na], -w[:na].sum())
    beta = w[na:]
    theta_all = sol.theta * s
    cond = np.tensordot(theta_all, design.cond, axes=1)
    pot = design.basis @ w
    fitted = (cond * (pot[:, None, :] - pot[:, :, None])).sum(axis=2)
    T0, _ = _heat_fit(J[idx], fitted[idx], cond[idx], [], 0.0)
    return {"alpha": alpha, "kappa": None if nfw_sd is None else float(beta[0] / nfw_sd),
            "theta0": float(theta_all[0]), "T0": float(T0)}


def parameter_vector(par: dict, with_kappa: bool) -> np.ndarray:
    return np.concatenate([par["alpha"][:N - 1], [par["kappa"]] if with_kappa else [],
                           [par["theta0"], par["T0"]]])


def bootstrap_prior(panel, cs, *, with_kappa: bool, n_boot: int, block_len: int,
                    width_se: float, positive: tuple, rng: np.random.Generator):
    """(Prior, record): independent normal priors centred at the full-sample fit, sd =
    width_se x the moving-block bootstrap standard error, truncated at 0 for `positive`."""
    from econostockes.discovery.compare import Prior

    design, J = law_design(panel, cs, with_kappa)
    nfw_sd = cs.stats.stds[NFW] if with_kappa else None
    t = len(design.quarters)
    names = parameter_names(with_kappa)
    centre = parameter_vector(law_parameters(design, J, np.arange(t), nfw_sd), with_kappa)
    bags = np.array([parameter_vector(law_parameters(design, J, block_bootstrap(t, block_len,
                                                                                rng), nfw_sd),
                                      with_kappa) for _ in range(n_boot)])
    se = bags.std(axis=0, ddof=1)
    if not (np.isfinite(se).all() and (se > 0).all()):
        raise RuntimeError(f"degenerate bootstrap standard errors: {dict(zip(names, se))}")
    dists, kinds = [], []
    for name, c, e in zip(names, centre, se):
        scale = width_se * e
        if name in positive:
            if c < 0:
                raise RuntimeError(f"{name} fitted negative ({c}) but its sign is fixed")
            dists.append(stats.truncnorm((0.0 - c) / scale, np.inf, loc=c, scale=scale))
            kinds.append("normal truncated at 0")
        else:
            dists.append(stats.norm(loc=c, scale=scale))
            kinds.append("normal")
    record = {"names": list(names), "centre": centre.tolist(), "bootstrap_se": se.tolist(),
              "prior_sd_before_truncation": (width_se * se).tolist(), "kind": kinds,
              "n_boot": n_boot, "block_len": block_len, "width_se": width_se,
              "sample": [design.quarters[0], design.quarters[-1]],
              "bootstrap_quantiles_5_50_95": np.quantile(bags, [0.05, 0.5, 0.95],
                                                         axis=0).T.tolist()}
    return Prior(names, tuple(dists)), record


# --- M3: the matched VARX bank ------------------------------------------------------------------

def varx_arrays(fit):
    return (np.asarray(fit.intercept), np.asarray(fit.A), np.asarray(fit.b_source),
            np.asarray(fit.d_inv_spread), np.asarray(fit.sigma))


def varx_residuals(fit, panel) -> tuple[np.ndarray, int]:
    """Centred residual rows of the fit on its own sample (rows max(lags) .. end) and that start."""
    c, A, b, d, _ = varx_arrays(fit)
    J, S, spread = np.asarray(panel.J[:, :N]), np.asarray(panel.S), np.asarray(panel.spread)
    m = max(fit.lags)
    rows = np.arange(m, len(J))
    pred = c + sum(J[rows - 1 - lag] @ A[lag].T for lag in range(len(A)))
    pred = pred + b * S[rows - 1] + d * (1.0 / spread[rows - 1])[:, None]
    resid = J[rows] - pred
    return resid - resid.mean(axis=0), m


def bootstrap_refit(fit, panel, resid: np.ndarray, m: int, rng: np.random.Generator):
    """One residual-bootstrap parameter draw: J* rebuilt with resampled residual rows (the
    first m quarters and the lagged S, spread realised), refitted with the same settings."""
    c, A, b, d, _ = varx_arrays(fit)
    J, S, spread = np.asarray(panel.J[:, :N]), np.asarray(panel.S), np.asarray(panel.spread)
    e = resid[rng.integers(len(resid), size=len(resid))]
    Js = J.copy()
    for t in range(m, len(J)):
        Js[t] = (c + sum(Js[t - 1 - lag] @ A[lag].T for lag in range(len(A)))
                 + b * S[t - 1] + d / spread[t - 1] + e[t - m])
    star = dataclasses.replace(panel, J=np.column_stack([Js, -Js.sum(axis=1)]))
    return fit_varx(star, lags=tuple(fit.lags), ebic_gamma=fit.ebic_gamma, method=fit.method)


def varx_simulate(fit, exogenous: Exogenous, n: int, T: int, rng: np.random.Generator,
                  burn_in: int) -> np.ndarray:
    """(n, T, 8): the VARX from zero lags, burn_in quarters then T kept, driven by exogenous
    paths (S_t-1 and spread_t-1 of the path), shocks N(0, Sigma)."""
    c, A, b, d, sigma = varx_arrays(fit)
    p = len(A)
    z = exogenous.paths(n, burn_in + T, rng, burn_in)        # row k: the quarter before step k
    shocks = gaussian_draws(sigma, (n, burn_in + T), rng)
    state = np.zeros((n, p, N))
    out = np.empty((n, T, N))
    for k in range(burn_in + T):
        s_lag, spread_lag = z[:, k, :N], np.exp(z[:, k, N + 1])
        new = (c + sum(state[:, p - 1 - lag] @ A[lag].T for lag in range(p)) + b * s_lag
               + d / spread_lag[:, None] + shocks[:, k])
        state = np.concatenate([state[:, 1:], new[:, None]], axis=1)
        if k >= burn_in:
            out[:, k - burn_in] = new
    return out


def _draw_record(fit) -> dict:
    return {"p": fit.p, "method": fit.method, "n_params": float(fit.n_params),
            "spectral_radius": float(fit.spectral_radius),
            "max_terms_per_equation": max(len(s) for s in fit.support),
            "fallback_reason": fit.fallback_reason}


def build_varx_bank(fit, panel, exogenous: Exogenous, *, n_rows: int, seed: int, T: int,
                    burn_in: int, max_attempts: int | None = None, log=None) -> dict:
    """The first n_rows finite simulations in draw-index order (draw r: default_rng([seed, r]));
    failed draws (non-finite J or summaries) are recorded and skipped."""
    resid, m = varx_residuals(fit, panel)
    max_attempts = max_attempts or 2 * n_rows
    rows, summ, draws, failed = [], [], [], []
    r = 0
    while len(rows) < n_rows:
        if r >= max_attempts:
            raise RuntimeError(f"M3 bank: {len(failed)} failed draws in {r} attempts")
        rng = np.random.default_rng([seed, r])
        star = bootstrap_refit(fit, panel, resid, m, rng)
        J = varx_simulate(star, exogenous, 1, T, rng, burn_in)[0]
        s = (flow_summaries(J) if np.isfinite(J).all()
             else np.full(len(summary_names()), np.nan))
        if np.isfinite(s).all():
            rows.append(J)
            summ.append(s)
            draws.append({"draw": r, **_draw_record(star)})
        else:
            failed.append({"draw": r, **_draw_record(star)})
        r += 1
        if log and r % 100 == 0:
            log(f"  M3 draws: {r} ({len(rows)} rows)")
    return {"J": np.stack(rows), "summaries": np.stack(summ), "draws": draws, "failed": failed,
            "n_attempts": r, "seed": seed}


# --- M4: the agent-model bank -------------------------------------------------------------------

def load_abm_bank(path, *, n_rows: int | None = None, n_heldout: int | None = None) -> dict:
    """J (rows, T, 8) and the held-out runs; the stored summaries must match flow_summaries."""
    with np.load(path) as f:
        J, H = f["J"], f["J_heldout"]
        stored, stored_h = f["summaries"], f["summaries_heldout"]
        quarters = [str(q) for q in f["quarters"]]
    J = J if n_rows is None else J[:n_rows]
    H = H if n_heldout is None else H[:n_heldout]
    summ = flow_summaries(J)
    if not np.allclose(summ, stored[:len(J)], rtol=1e-9, atol=1e-12):
        raise RuntimeError("the bank's stored summaries differ from flow_summaries of its J")
    if not np.allclose(flow_summaries(H), stored_h[:len(H)], rtol=1e-9, atol=1e-12):
        raise RuntimeError("the held-out summaries differ from flow_summaries of the held-out J")
    return {"J": J, "summaries": summ, "J_heldout": H, "quarters": quarters}


# --- Criterion A references ---------------------------------------------------------------------

def random_walk_paths(J: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """(n, T, 8): J_0 plus Gaussian increments with the fit-window cov of Delta J; all T rows
    simulated (the first is one step after J_0)."""
    J = np.asarray(J, dtype=float)
    cov = np.cov(np.diff(J, axis=0), rowvar=False)
    return J[0] + np.cumsum(gaussian_draws(cov, (n, len(J)), rng), axis=1)


def fit_single_sector(J: np.ndarray, lags=(1, 2, 4, 8)) -> list[dict]:
    """Per sector: AR(p) with intercept by OLS, p by BIC over `lags` on the common rows
    max(lags) .. end."""
    J = np.asarray(J, dtype=float)
    m = max(lags)
    out = []
    for i in range(J.shape[1]):
        y = J[m:, i]
        n = len(y)
        best = None
        for p in lags:
            X = np.column_stack([np.ones(n)] + [J[m - lag:len(J) - lag, i]
                                                for lag in range(1, p + 1)])
            coef = np.linalg.lstsq(X, y, rcond=None)[0]
            rss = float(np.sum((y - X @ coef) ** 2))
            bic = n * math.log(rss / n) + (p + 1) * math.log(n)
            if best is None or bic < best["bic"]:
                best = {"p": p, "c": float(coef[0]), "a": coef[1:].tolist(),
                        "sigma": math.sqrt(rss / n), "bic": bic}
        out.append(best)
    return out


def single_sector_paths(fits: list[dict], n: int, T: int, rng: np.random.Generator,
                        burn_in: int) -> np.ndarray:
    """(n, T, 8) of independent per-sector AR paths (from each mean, burn_in quarters)."""
    out = np.empty((n, T, len(fits)))
    for i, f in enumerate(fits):
        a = np.asarray(f["a"])[:, None, None]
        out[:, :, i] = run_ar([f["c"]], a, np.array([[f["sigma"] ** 2]]), n, T, rng,
                              burn_in)[..., 0]
    return out

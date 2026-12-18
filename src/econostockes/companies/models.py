"""Stage 19 model ladder (spec 5.1-5.4): year effects, persistence, own cash, fluid terms, rivals.

Every model has one effect a_t per fiscal year among the fitted rows (spec 5.1); a row whose year
was not fitted (a holdout year) gets the mean of the fitted effects. With I = outcome:
- base:           a_t + rho I_{t-1} + gamma S_{t-1}
- darcy:          base + c P_{t-1}
- drag:           base + g(c P_{t-1}; beta), x = g(y; beta) solving x + beta |x| x = y, beta >= 0
- viscosity:      the last kept model (`base_terms`: "darcy" by default, "base" or "drag") with
                  c replaced by c0 exp(-theta sigma_{t-1})
- cf:             base + log K + leverage + cash + sales growth (all at t-1)
- cf_plus_darcy:  cf + c P_{t-1}
The regressors stay the same whatever the outcome (I, J or dK): I_{t-1} and S_{t-1} are the
persistence and own-cash terms of spec 5.2-5.3.

Linear models are fitted by OLS. Drag and viscosity are fitted by nonlinear least squares
(scipy.optimize.least_squares, trf, beta bounded at 0) over their nonlinear parameters with the
linear ones (year effects, rho, gamma) profiled out by OLS at every step; the search starts
from the Darcy OLS fit (viscosity on drag starts from the drag fit) and the start is kept
when the search does not lower the squared error.
"""
from __future__ import annotations

import dataclasses

import numpy as np
from scipy.optimize import least_squares

MODELS: tuple[str, ...] = ("base", "darcy", "drag", "viscosity", "cf", "cf_plus_darcy")
OUTCOMES = ("I", "J", "dK")
BASE_COLUMNS = ("I_prev", "S_prev")
CONTROLS = ("log_K_prev", "leverage_prev", "cash_prev", "sales_growth_prev")
LINEAR_COLUMNS = {
    "base": BASE_COLUMNS,
    "darcy": BASE_COLUMNS + ("P_prev",),
    "drag": BASE_COLUMNS,
    "viscosity": BASE_COLUMNS,
    "cf": BASE_COLUMNS + CONTROLS,
    "cf_plus_darcy": BASE_COLUMNS + CONTROLS + ("P_prev",),
}
PARAM_NAME = {"I_prev": "rho", "S_prev": "gamma", "P_prev": "c"}   # controls keep their names
VISCOSITY_ON = ("base", "darcy", "drag")
_EXP_CAP = 700.0


def forchheimer_inverse(y: np.ndarray, beta: float) -> np.ndarray:
    """x solving x + beta |x| x = y: sign(y) (sqrt(1 + 4 beta |y|) - 1) / (2 beta), y at beta = 0.

    Computed as sign(y) 2|y| / (1 + sqrt(1 + 4 beta |y|)), the same number without the
    cancellation at small beta |y|.
    """
    if not beta >= 0:
        raise ValueError(f"beta must be >= 0, got {beta}")
    y = np.asarray(y, dtype=float)
    a = np.abs(y)
    return np.sign(y) * (2.0 * a / (1.0 + np.sqrt(1.0 + 4.0 * beta * a)))


def _nonlinear_names(name: str, on: str | None) -> tuple[str, ...]:
    if name == "drag":
        return ("c", "beta")
    if name == "viscosity":
        return ("c0", "theta", "beta") if on == "drag" else ("c0", "theta")
    return ()


def _term(name, on, theta, p, sigma, *, jac=False):
    """The nonlinear fluid term and, with jac, its derivatives in theta (n x len(theta))."""
    if name == "drag":
        c, beta = theta
        y, dy = c * p, [p]
    else:
        c0, th = theta[0], theta[1]
        visc = np.exp(np.clip(-th * sigma, -_EXP_CAP, _EXP_CAP))
        y = c0 * visc * p
        dy = [visc * p, -sigma * y]
        beta = theta[2] if on == "drag" else None
    if beta is None:
        return (y, np.column_stack(dy)) if jac else y
    x = forchheimer_inverse(y, beta)
    if not jac:
        return x
    slope = 1.0 / (1.0 + 2.0 * beta * np.abs(x))
    cols = [slope * d for d in dy] + [-np.abs(x) * x * slope]
    return x, np.column_stack(cols)


def _as_index(panel, rows) -> np.ndarray:
    rows = np.asarray(rows)
    if rows.dtype == bool:
        if rows.shape != (len(panel),):
            raise ValueError("a boolean row mask must have one entry per panel row")
        return np.flatnonzero(rows)
    return rows.astype(np.int64)


def required_fields(name: str, outcome: str, base_terms: str | None = None) -> tuple[str, ...]:
    """The panel fields a model reads: the outcome, its linear columns, P and sigma."""
    _check(name, outcome, base_terms)
    extra = {"drag": ("P_prev",), "viscosity": ("P_prev", "sigma_prev")}.get(name, ())
    return (outcome,) + LINEAR_COLUMNS[name] + extra


def _check(name, outcome, base_terms):
    if name not in MODELS:
        raise ValueError(f"unknown model {name!r}; expected one of {MODELS}")
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {OUTCOMES}, got {outcome!r}")
    if name != "viscosity":
        if base_terms is not None:
            raise ValueError("base_terms names the last kept model of viscosity only")
        return None
    on = "darcy" if base_terms is None else base_terms
    if on not in VISCOSITY_ON:
        raise ValueError(f"viscosity base_terms must be one of {VISCOSITY_ON}, got {on!r}")
    return on


def _design(panel, idx, years, columns) -> np.ndarray:
    fy = panel.fy[idx]
    dummies = (fy[:, None] == np.asarray(years)[None, :]).astype(float)
    return np.column_stack([dummies] + [getattr(panel, c)[idx] for c in columns])


@dataclasses.dataclass(frozen=True)
class FittedModel:
    """One fitted model. X is the design of the linear part (year dummies, then `columns`)
    on the fitted rows; for linear models it is the whole regression (used by coef_test)."""
    name: str
    outcome: str
    base_terms: str | None
    params: dict
    year_effects: dict
    rows: np.ndarray
    residuals: np.ndarray
    ssr: float
    X: np.ndarray
    columns: tuple
    firm: np.ndarray
    year: np.ndarray
    linear_coef: dict
    nonlinear: dict
    converged: bool
    message: str

    @property
    def is_linear(self) -> bool:
        return not self.nonlinear

    def predict(self, panel, rows) -> np.ndarray:
        idx = _as_index(panel, rows)
        mean_a = float(np.mean(list(self.year_effects.values())))
        out = np.array([self.year_effects.get(int(t), mean_a) for t in panel.fy[idx].tolist()])
        for col, b in self.linear_coef.items():
            out = out + b * getattr(panel, col)[idx]
        if self.nonlinear:
            names = _nonlinear_names(self.name, self.base_terms)
            theta = [self.nonlinear[k] for k in names]
            out = out + _term(self.name, self.base_terms, theta, panel.P_prev[idx],
                              panel.sigma_prev[idx])
        return out


def _ols(Z, y):
    b, _, rank, _ = np.linalg.lstsq(Z, y, rcond=None)
    if rank < Z.shape[1]:
        raise ValueError(f"collinear design: rank {rank} < {Z.shape[1]} columns")
    return b


def _profiled_nls(name, on, Z, y, p, sigma, x0, lower):
    """Nonlinear parameters by least_squares with the linear ones profiled out."""
    Q, Rz = np.linalg.qr(Z)

    def project_out(v):
        return v - Q @ (Q.T @ v)

    def fun(theta):
        return project_out(y - _term(name, on, theta, p, sigma))

    def jac(theta):
        _, d = _term(name, on, theta, p, sigma, jac=True)
        return -project_out(d)

    x0 = np.asarray(x0, dtype=float)
    start_cost = float(fun(x0) @ fun(x0))
    res = least_squares(fun, x0, jac=jac, bounds=(lower, np.inf), method="trf",
                        x_scale="jac", ftol=1e-12, xtol=1e-12, gtol=1e-12, max_nfev=2000)
    theta, converged, message = res.x, bool(res.success), str(res.message)
    if not float(res.fun @ res.fun) <= start_cost:
        theta, message = x0, f"start kept: {message}"
    b = np.linalg.solve(Rz, Q.T @ (y - _term(name, on, theta, p, sigma)))
    return theta, b, converged, message


def fit_model(name: str, panel, rows, *, outcome: str = "I", base_terms=None) -> FittedModel:
    """Fit one model of MODELS on the given rows (indices or a boolean mask) of a CompanyPanel.

    Every field the model uses must be finite on those rows (the caller passes the common
    sample, spec 4.6). base_terms: for viscosity only, the last kept model whose c becomes
    c0 exp(-theta sigma) ("darcy" when None, or "base" or "drag").
    """
    on = _check(name, outcome, base_terms)
    idx = _as_index(panel, rows)
    if idx.size == 0:
        raise ValueError("no rows to fit")
    bad = [f for f in required_fields(name, outcome, base_terms)
           if not np.all(np.isfinite(getattr(panel, f)[idx]))]
    if bad:
        raise ValueError(f"non-finite values on the fitted rows in {bad}")
    years = sorted(set(panel.fy[idx].tolist()))
    columns = LINEAR_COLUMNS[name]
    Z = _design(panel, idx, years, columns)
    y = getattr(panel, outcome)[idx].astype(float)
    nonlinear: dict[str, float] = {}
    converged, message = True, "ols"
    if name in ("drag", "viscosity"):
        p, sigma = panel.P_prev[idx], panel.sigma_prev[idx]
        darcy = _ols(_design(panel, idx, years, LINEAR_COLUMNS["darcy"]), y)
        c_start = float(darcy[-1])
        if name == "drag":
            x0, lower = [c_start, 0.0], [-np.inf, 0.0]
        elif on == "drag":
            drag = fit_model("drag", panel, idx, outcome=outcome)
            x0 = [drag.nonlinear["c"], 0.0, drag.nonlinear["beta"]]
            lower = [-np.inf, -np.inf, 0.0]
        else:
            x0, lower = [c_start, 0.0], [-np.inf, -np.inf]
        theta, b, converged, message = _profiled_nls(name, on, Z, y, p, sigma, x0, lower)
        nonlinear = dict(zip(_nonlinear_names(name, on), (float(t) for t in theta)))
        fitted_values = Z @ b + _term(name, on, theta, p, sigma)
    else:
        b = _ols(Z, y)
        fitted_values = Z @ b
    nyears = len(years)
    year_effects = {int(t): float(v) for t, v in zip(years, b[:nyears])}
    linear_coef = {c: float(v) for c, v in zip(columns, b[nyears:])}
    params = {PARAM_NAME.get(c, c): v for c, v in linear_coef.items()} | nonlinear
    residuals = y - fitted_values
    return FittedModel(name=name, outcome=outcome, base_terms=on, params=params,
                       year_effects=year_effects, rows=idx, residuals=residuals,
                       ssr=float(residuals @ residuals), X=Z,
                       columns=tuple(f"year_{t}" for t in years) + columns,
                       firm=panel.cik[idx].copy(), year=panel.fy[idx].copy(),
                       linear_coef=linear_coef, nonlinear=nonlinear, converged=converged,
                       message=message)

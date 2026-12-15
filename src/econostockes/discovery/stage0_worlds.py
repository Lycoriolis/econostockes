"""Stage 0a synthetic panels with the real structure, and the go/no-go SNR gate.

A world plants the Darcy law of `stage0_design` (phi = alpha + 0.5 gross_saving + 0.4 leverage,
c = cbar (w / 2 + inv_spread / (2 mean inv_spread)), kappa = 0) on the real standardised
contenders of the fit window, and simulates it with `fluidnet.simulate_batch` on the real S and
g, from the real density at 1953Q2. Boxcar quarterly flows: J_t is the total over quarter t.
Options add inertia tau, a gradient circulation W, strain memory from credit_growth_3y, or
conservative edge noise with a temperature driven by gross_turnover_vol.

Variances are within sector (around each sector's mean over the 246 quarters) and pooled over
the 8 sectors. The planted signal (the Darcy part, without W or memory) is scaled to
Var = V_J SNR / (1 + SNR), V_J the real one, so a world's J has the real total variance. The noise
budget V_J / (1 + SNR) is the Z.1 discrepancy (iid AR(1) series per sector with variance
Var(J_9) / 8 and the slack's lag-1 autocorrelation, so their sum has the real slack's variance)
plus, for the rest, an AR(1) residual with the real rung-1 residual autocorrelation projected
on the sector-sum-zero subspace (or conservative edge noise in a temperature world). An SNR
whose budget is below the discrepancy alone is infeasible: flagged, residual set to 0.
The observed density follows the exact identity rho_t = (1 - g_t) rho_t-1 - J_t + S_t, the
slack is J_9 = -sum J_i, and net_fin_worth_gdp is the world's own rho_t-1 standardised with
the real fit-window constants; every other contender is the real one.
"""

import dataclasses
from dataclasses import dataclass

import fluidnet
import numpy as np

from econostockes.discovery import stage0_design as design
from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.panel import DiscoveryPanel

N = 8
P_PROJ = np.eye(N) - 1.0 / N


@dataclass(frozen=True, eq=False)
class RealStructure:
    """What a synthetic world copies from the real fit window (no holdout quarter)."""

    panel: DiscoveryPanel
    contenders: ContenderSet
    var_J: float                # mean over sectors of Var_t(J_i), fit window
    var_discrepancy: float      # Var_t(J_9), the slack (Z.1 instrument discrepancy)
    discrepancy_ar1: float      # lag-1 autocorrelation of J_9
    residual_ar1: float         # pooled lag-1 autocorrelation of the real rung-1 residuals


@dataclass(frozen=True, eq=False)
class World:
    panel: DiscoveryPanel
    contenders: ContenderSet
    info: dict                  # realised variances and flags (JSON-ready floats)
    truth: dict                 # planted arrays (clean J, alpha, ...)


def within_var(x: np.ndarray) -> float:
    """Mean over columns of the variance over rows (each column around its own mean)."""
    return float(np.mean(np.var(np.asarray(x, dtype=float), axis=0)))


def lag1_autocorr(x: np.ndarray) -> float:
    """Pooled lag-1 autocorrelation of the columns of x (each demeaned)."""
    x = np.asarray(x, dtype=float)
    x = (x - x.mean(axis=0)).reshape(len(x), -1)
    return float(np.sum(x[1:] * x[:-1]) / np.sum(x * x))


def go_no_go(*, var_J: float, var_discrepancy: float, effect_size_snr: float) -> dict:
    """The plan's SNR gate at the pre-specified effect size (`stage0_design.EFFECT_SIZE_SNR`)."""
    signal = var_J * effect_size_snr / (1 + effect_size_snr)
    per_sector = var_discrepancy / N
    margin = signal / per_sector
    return {"effect_size_snr": float(effect_size_snr), "var_J": float(var_J),
            "var_discrepancy": float(var_discrepancy), "signal_var": float(signal),
            "discrepancy_var_per_sector": float(per_sector), "margin": float(margin),
            "margin_whole_discrepancy": float(signal / var_discrepancy),
            "max_feasible_snr": float(var_J / per_sector - 1),
            "verdict": "go" if margin > 1 else "no-go"}


def ar1_series(rng: np.random.Generator, shape: tuple, phi: float, sd: float) -> np.ndarray:
    """Stationary AR(1) along axis 0 with stationary standard deviation sd."""
    x = np.empty(shape)
    x[0] = rng.normal(scale=sd, size=shape[1:])
    innov = sd * np.sqrt(1 - phi**2)
    for t in range(1, shape[0]):
        x[t] = phi * x[t - 1] + rng.normal(scale=innov, size=shape[1:])
    return x


def _filled(x: np.ndarray) -> np.ndarray:
    """x with leading NaN rows replaced by its first complete row (simulator inputs only)."""
    x = np.array(x, dtype=float)
    ok = np.isfinite(x.reshape(len(x), -1)).all(axis=1)
    x[:int(np.argmax(ok))] = x[int(np.argmax(ok))]
    return x


def synthetic_world(structure: RealStructure, *, seed: int, snr: float, tau: float = 0.0,
                    curl: float = 0.0, mem: float = 0.0, mem_tau: float = design.PLANTED_MEM_TAU,
                    hot: float | None = None) -> World:
    """One real-structure world (module docstring). `curl` / `mem`: sd of the planted
    circulation / memory inflow relative to the sd of the Darcy signal; `hot`: edge-noise world
    with temperature (1 - hot) + hot * gross_turnover_vol instead of the AR(1) residual."""
    rng = np.random.default_rng(seed)
    real, cs = structure.panel, structure.contenders
    T = len(real.quarters)
    w = np.asarray(cs.weights, dtype=float)
    off = ~np.eye(N, dtype=bool)
    x_phi = np.ascontiguousarray(np.stack([cs[k] for k in design.ACTIVE], axis=-1))
    beta = np.array(list(design.ACTIVE.values()))
    inv = cs[design.ACTIVE_C]
    unit_c = (design.BASELINE_SHARE * w[None]
              + (1 - design.BASELINE_SHARE) * inv / inv[:, off].mean())
    alpha = rng.normal(scale=design.ALPHA_SD, size=N)
    alpha -= alpha.mean()
    rho0 = np.asarray(real.rho_prev[0], dtype=float)
    base = dict(rho0=rho0, source=np.ascontiguousarray(real.S), dilution=np.asarray(real.g),
                alpha=alpha, x_phi=x_phi, beta=beta, tau=float(tau))
    _, unit_j, _ = fluidnet.simulate_batch(conductance=np.ascontiguousarray(unit_c), **base)
    signal_var = structure.var_J * snr / (1 + snr)
    scale = np.sqrt(signal_var / within_var(unit_j[0]))
    args = dict(base, conductance=np.ascontiguousarray(unit_c * scale))
    _, darcy, _ = fluidnet.simulate_batch(**args)
    darcy = darcy[0]
    sd_signal = np.sqrt(signal_var)

    W = np.zeros((N, N))
    if curl:
        u = rng.normal(size=N)
        W = u[:, None] - u[None, :]
        W *= curl * sd_signal / W.sum(axis=1).std()
        args["curl"] = W
    if mem:
        x = np.nan_to_num(np.asarray(cs[design.STRAIN_NAME], dtype=float))
        strain = np.ascontiguousarray(x[:, None, :] - x[:, :, None])
        args.update(strain=strain, mem_gain=mem * sd_signal / strain.sum(axis=2).std(),
                    mem_tau=float(mem_tau))

    noise_var = structure.var_J / (1 + snr)
    disc = structure.var_discrepancy / N
    residual_var = noise_var - disc
    feasible = residual_var >= 0
    residual_var = max(residual_var, 0.0)
    if hot is not None:
        heat_base = (1 - hot) + hot * _filled(cs["gross_turnover_vol"])
        cond = args["conductance"]
        unit = float(np.mean(cond.sum(axis=2) * heat_base
                             + np.einsum("tij,tj->ti", cond, heat_base)))
        args["temperature"] = np.ascontiguousarray(heat_base * residual_var / unit)
    _, flows, _ = fluidnet.simulate_batch(**args, seed=seed)
    clean = flows[0]
    if hot is not None:
        _, clean, _ = fluidnet.simulate_batch(**{k: v for k, v in args.items()
                                                 if k != "temperature"})
        clean = clean[0]
    J8 = flows[0].copy()
    if hot is None and residual_var > 0:
        u = ar1_series(rng, (T, N), structure.residual_ar1, np.sqrt(residual_var * N / (N - 1)))
        J8 += u @ P_PROJ
    J8 += ar1_series(rng, (T, N), structure.discrepancy_ar1, np.sqrt(disc))

    rho = np.empty((T, N))
    prev = rho0
    for t in range(T):
        prev = (1 - real.g[t]) * prev - J8[t] + real.S[t]
        rho[t] = prev
    rho_prev = np.vstack([rho0, rho[:-1]])
    resid = rho - rho_prev - (-J8 + real.S - real.g[:, None] * rho_prev)
    panel = dataclasses.replace(real, J=np.column_stack([J8, -J8.sum(axis=1)]), rho=rho,
                                rho_prev=rho_prev, continuity_residual=resid)
    m, s = cs.stats.means["net_fin_worth_gdp"], cs.stats.stds["net_fin_worth_gdp"]
    contenders = dataclasses.replace(
        cs, standardized={**cs.standardized, "net_fin_worth_gdp": (rho_prev - m) / s},
        raw={**cs.raw, "net_fin_worth_gdp": rho_prev})
    info = {"snr": float(snr), "feasible": bool(feasible), "signal_var": float(signal_var),
            "realised_signal_var": within_var(darcy), "noise_var": float(noise_var),
            "residual_var": float(residual_var), "discrepancy_var_per_sector": float(disc),
            "tau": float(tau), "curl": float(curl), "mem": float(mem),
            "hot": None if hot is None else float(hot)}
    truth = {"clean": clean, "darcy": darcy, "alpha": alpha, "curl": W}
    return World(panel=panel, contenders=contenders, info=info, truth=truth)

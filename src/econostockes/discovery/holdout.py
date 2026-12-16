"""Task 10: the single-shot holdout 2015Q1-2026Q3 and its in-sample rehearsal.

Pre-registration: `holdout_design` (ruling R48). Steps, each its own call:
- `verify_inputs`: the pinned checksums (frozen config, Stage 0a, the checkpoint file and every
  input the checkpoint records) and a clean git tree; run before and after the real run.
- `load_frozen`: the frozen models from stage4_checkpoint.json / frozen_config.json, checked
  against deterministic fit-window reconstructions; fit-window data only.
- `simulate_window`: Criterion A trajectories of every model and reference over the window,
  from the observed state at the window origin (the origin is a fit-window quarter).
- `score`: Criterion B (rolling zero-refit forecasts), Criterion A, role stability, InputDSA on
  the observed window. Nothing is fitted here.
- `run`: the whole path for the real run (`--confirm-frozen`) or the rehearsal (`--rehearsal`).
"""

import copy
import dataclasses
import datetime
import hashlib
import json
import pathlib
import subprocess
import time

import fluidnet
import numpy as np

from econostockes.discovery import holdout_design as hd
from econostockes.discovery import stage4_models as sm
from econostockes.discovery.contenders import build_contender_tensors
from econostockes.discovery.fit_models import (
    P_PERP,
    LadderFit,
    ModelSpec,
    _ar_paths,
    _law,
    fit_ladder,
    simulate,
)
from econostockes.discovery.fit_rungs import _relaxation
from econostockes.discovery.forecast import (
    ExogenousForecast,
    _model_rng,
    check_holdout,
    crps_ensemble,
    density_paths,
    diebold_mariano,
    gaussian_draws,
    panel_until,
)
from econostockes.discovery.panel import FIT_END, load_discovery_panel
from econostockes.discovery.realism import gaussian_log_score, mmd_check
from econostockes.discovery.spectral import fit_dmdc, operator_distance
from econostockes.discovery.stage0_choice import ANGLES
from econostockes.discovery.stage0_config import (
    ROOT,
    canonical_json,
    holdout_mentions,
    jsonable,
    stage0a_checksum,
    verify_checksum,
    write_json,
)
from econostockes.discovery.summaries import flow_summaries
from econostockes.discovery.varx import VARXFit, fit_varx, simulate_varx

N = 8
TARGETS = ("J", "rho")
OFF = ~np.eye(N, dtype=bool)


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


# --- input checks -------------------------------------------------------------------------------

def git_tree_state(root: pathlib.Path = ROOT) -> dict:
    """HEAD, tracked changes anywhere, untracked files under holdout_design.UNTRACKED_GUARD."""
    run = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True,
                                    check=True).stdout
    sha = run("rev-parse", "HEAD").strip()
    tracked = [ln for ln in run("status", "--porcelain", "--untracked-files=no").splitlines()
               if ln.strip()]
    untracked = [ln for ln in run("status", "--porcelain", "--untracked-files=all", "--",
                                  *hd.UNTRACKED_GUARD).splitlines() if ln.startswith("??")]
    return {"git_sha": sha, "tracked_changes": tracked, "untracked_in_guarded_dirs": untracked,
            "clean": not tracked and not untracked}


def verify_inputs(*, root: pathlib.Path = ROOT, checkpoint: str = hd.CHECKPOINT,
                  config: str = hd.FROZEN_CONFIG, git=git_tree_state) -> dict:
    """Every pin of holdout_design, or RuntimeError (nothing past 2014Q4 is read here)."""
    root = pathlib.Path(root)
    rec = {"time": now(), "checks": {}}
    ck_path, cfg_path = root / checkpoint, root / config

    def check(name, got, want):
        rec["checks"][name] = {"got": got, "want": want, "ok": got == want}
        if got != want:
            raise RuntimeError(f"{name}: {got} is not the frozen {want}; refusing to run")

    check("checkpoint_sha256", sha256_file(ck_path), hd.CHECKPOINT_SHA256)
    ck = json.loads(ck_path.read_text())
    check("checkpoint_mode", (ck["mode"], ck["git_dirty"], ck["last_quarter"]),
          ("full", False, FIT_END))
    cfg = json.loads(cfg_path.read_text())
    check("frozen_config_checksum_verifies", verify_checksum(cfg), True)
    check("frozen_config_checksum", cfg["checksum"], hd.FROZEN_CONFIG_CHECKSUM)
    try:
        s0a = stage0a_checksum(cfg)
    except (RuntimeError, KeyError) as err:
        s0a = f"error: {err}"
    check("stage0a_checksum", s0a, hd.STAGE0A_CHECKSUM)
    check("stage0b_filled", cfg["stage0b"].get("status") != "pending", True)
    inputs = ck["inputs"]
    check("checkpoint_records_config", (inputs["frozen_config"]["checksum"],
                                        inputs["frozen_config"]["stage0a_checksum"]),
          (hd.FROZEN_CONFIG_CHECKSUM, hd.STAGE0A_CHECKSUM))
    for key, field in hd.CHECKPOINT_INPUTS.items():
        path = cfg_path if key == "frozen_config" else root / inputs[key]["path"]
        check(f"{key}_sha256", sha256_file(path), inputs[key][field])
    tree = git(root)
    rec["git"] = tree
    check("git_tree_clean", tree["clean"], True)
    rec["ok"] = True
    return rec


# --- the frozen models --------------------------------------------------------------------------

@dataclasses.dataclass(eq=False)
class Frozen:
    """Everything the holdout scores with (fit-window objects only)."""

    fit_panel: object
    cs_fit: object
    fits: dict                  # "M1", "M2" -> LadderFit (stored parameters)
    particles: dict             # "M1", "M2" -> (names, theta (n, d), weights (n,))
    m3_fit: VARXFit
    m3_bank_J: np.ndarray       # stored fit-window bank rows (rows, T_fit, 8)
    m3_seed: int
    m4_J: np.ndarray            # agent bank (rows, T_bank, 8)
    exog: sm.Exogenous
    rw_cov: np.ndarray
    single: list
    role_fits: dict             # name -> LadderFit
    stage0b: dict               # summary_weights, mmd_bandwidth, mmd_quantile, shrinkage, draws
    seeds: dict
    n_paths: int
    horizons: tuple
    burn_in: int
    dmdc: dict
    checks: dict = dataclasses.field(default_factory=dict)


def _close(a, b, rtol=1e-9, atol=1e-13) -> float:
    """Max |a - b| / (atol + rtol |b|) (<= 1 means equal within the tolerance)."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape:
        return float("inf")
    return float(np.max(np.abs(a - b) / (atol + rtol * np.abs(b)), initial=0.0))


def ladder_from_parameters(spec: ModelSpec, par: dict, recon: LadderFit) -> LadderFit:
    """The LadderFit of stored parameters (`recon`, the deterministic fit-window fit, supplies
    only the simulation state: the last fitted flux and the contender AR models)."""
    if par["c_names"] or par["tau"] or par["mem_gain"] is not None or \
            par["circulation_inflow"] is not None or par["drag"] != "linear":
        raise NotImplementedError(f"{spec.name}: terms beyond the intercept / kappa Darcy law")
    sl = par["slack_ar"]
    a = np.asarray(sl["a"], dtype=float)
    slack_model = {"c": np.array([sl["intercept"]]), "A": a[:, None, None],
                   "cov": np.array([[sl["sigma"] ** 2]]), "last": None}
    temp = par["temperature"]
    return LadderFit(
        spec=spec, sample=list(par["sample"]), phi_names=list(par["phi_names"]),
        c_names=list(par["c_names"]), alpha=np.asarray(par["alpha"], dtype=float),
        beta=np.asarray(par["beta"], dtype=float), theta0=float(par["theta0"]),
        theta=np.asarray(par["theta"], dtype=float), kappa=par["kappa"],
        circulation_inflow=None, mem_gain=None, mem_tau=None, tau=float(par["tau"]),
        drag_beta=float(par["drag_beta"]), carreau_ratio=float(par["carreau_ratio"]),
        carreau_scale=float(par["carreau_scale"]), t_names=list(temp["t_names"]),
        T0=float(temp["T0"]), gamma=np.asarray(temp["gamma"], dtype=float),
        resid_cov_perp=np.asarray(par["resid_cov_perp"], dtype=float),
        slack={"c": float(sl["intercept"]), "a": a, "sigma": float(sl["sigma"]),
               "model": slack_model},
        r2_perp=float(par["r2_perp"]), weights=np.asarray(par["weights"], dtype=float),
        stats=recon.stats, state=recon.state)


def role_specs() -> dict:
    from econostockes.discovery.run_fit import forecast_specs

    specs = forecast_specs(rung4=True)
    return {k: specs[k] for k in hd.ROLE_MODELS if k in specs}


def load_frozen(*, root: pathlib.Path = ROOT, checkpoint: str = hd.CHECKPOINT,
                config: str = hd.FROZEN_CONFIG, log=print) -> Frozen:
    """The frozen models from the checkpoint, on the fit-window panel (allow_holdout=False)."""
    from econostockes.discovery.run_fit import (
        check_standardisation,
        frozen_settings,
        model_settings,
    )

    root = pathlib.Path(root)
    t0 = time.perf_counter()
    ck = json.loads((root / checkpoint).read_text())
    cfg = json.loads((root / config).read_text())
    s = frozen_settings(cfg)
    ms = model_settings(s)
    fit_panel = load_discovery_panel(FIT_END, allow_holdout=False)
    cs_fit = build_contender_tensors(fit_panel)
    check_standardisation(cs_fit, cfg)
    checks = {}
    fits, particles = {}, {}
    for name in ("M1", "M2"):
        m = ck["models"][name]
        spec = ModelSpec(**{k: tuple(v) if isinstance(v, list) else v
                            for k, v in m["spec"].items()})
        recon = fit_ladder(fit_panel, cs_fit, spec, ms)
        par = m["fit_window_parameters"]
        got = recon.parameters()
        diffs = {k: _close(got[k], par[k]) for k in ("alpha", "beta", "theta0", "theta",
                                                      "resid_cov_perp", "weights", "r2_perp")}
        diffs["kappa"] = _close(got["kappa"] or 0.0, par["kappa"] or 0.0)
        diffs["T0"] = _close(got["temperature"]["T0"], par["temperature"]["T0"])
        diffs["slack_ar"] = _close([got["slack_ar"]["intercept"], *got["slack_ar"]["a"],
                                    got["slack_ar"]["sigma"]],
                                   [par["slack_ar"]["intercept"], *par["slack_ar"]["a"],
                                    par["slack_ar"]["sigma"]])
        if max(diffs.values()) > 1:
            raise RuntimeError(f"{name}: the fit-window reconstruction differs from the stored "
                               f"parameters: {diffs}")
        checks[f"{name}_stored_vs_reconstruction"] = diffs
        fits[name] = ladder_from_parameters(spec, par, recon)
        post = m["abc_posterior"]
        particles[name] = (tuple(m["prior"]["names"]), np.asarray(post["theta"], dtype=float),
                           np.asarray(post["weights"], dtype=float))
    m3 = ck["models"]["M3"]
    fw = dict(m3["full_window_fit"])
    m3_fit = VARXFit(**fw)
    recon3 = fit_varx(fit_panel, lags=tuple(m3_fit.lags), ebic_gamma=m3_fit.ebic_gamma,
                      method=m3_fit.method)
    d3 = {k: _close(getattr(recon3, k), getattr(m3_fit, k))
          for k in ("intercept", "A", "b_source", "d_inv_spread", "sigma")}
    if max(d3.values()) > 1 or recon3.support != m3_fit.support:
        raise RuntimeError(f"M3: the stored full-window VARX differs from its reconstruction {d3}")
    checks["M3_stored_vs_reconstruction"] = d3
    with np.load(root / ck["inputs"]["m3_bank"]["path"]) as f:
        m3_bank_J, draws = f["J"], f["draw"]
    if not np.array_equal(draws, np.arange(len(draws))) or len(draws) != m3["rows"]:
        raise RuntimeError("the M3 bank rows are not draws 0..rows-1")
    m4 = sm.load_abm_bank(root / ck["inputs"]["abm_bank"]["path"])
    m4_J = m4["J"][:ck["models"]["M4"]["rows"]]
    ex = ck["exogenous"]
    exog = sm.Exogenous(c=np.asarray(ex["c"]), A=np.asarray(ex["A"]), cov=np.asarray(ex["cov"]),
                        model=ex["model"], p=int(ex["p"]))
    refit_ex = sm.fit_exogenous(fit_panel, p=exog.p, model=exog.model)
    checks["exogenous_stored_vs_reconstruction"] = {
        k: _close(getattr(refit_ex, k), getattr(exog, k)) for k in ("c", "A", "cov")}
    if max(checks["exogenous_stored_vs_reconstruction"].values()) > 1:
        raise RuntimeError("the stored exogenous model differs from its reconstruction")
    J = np.asarray(fit_panel.J[:, :N], dtype=float)
    rw_cov = np.asarray(ck["models"]["rw"]["cov_delta_J"], dtype=float)
    checks["rw_cov_stored_vs_reconstruction"] = _close(np.cov(np.diff(J, axis=0), rowvar=False),
                                                       rw_cov)
    single = ck["models"]["single_sector"]
    sb = ck["stage0b"]
    for k in ("summary_weights", "mmd_bandwidth", "mmd_quantile", "log_score_shrinkage",
              "predictive_draws"):
        if sb[k] != cfg["stage0b"][k]:
            raise RuntimeError(f"stage0b {k} in the checkpoint differs from the frozen config")
    log(f"  frozen M1, M2, M3 and the references checked ({time.perf_counter() - t0:.0f} s); "
        "fitting the Task 7 rung models on the fit window")
    role_fits = {"M1": fits["M1"], "M2": fits["M2"]}
    for name, spec in role_specs().items():
        role_fits[name] = fit_ladder(fit_panel, cs_fit, spec, ms)
    cb = ck["criterion_b"]
    return Frozen(
        fit_panel=fit_panel, cs_fit=cs_fit, fits=fits, particles=particles, m3_fit=m3_fit,
        m3_bank_J=m3_bank_J, m3_seed=int(ck["seeds"]["m3_bank"]), m4_J=m4_J, exog=exog,
        rw_cov=rw_cov, single=single,
        role_fits=role_fits,
        stage0b={"summary_weights": np.asarray(sb["summary_weights"], dtype=float),
                 "mmd_bandwidth": float(sb["mmd_bandwidth"]),
                 "mmd_quantile": float(sb["mmd_quantile"]),
                 "log_score_shrinkage": float(sb["log_score_shrinkage"]),
                 "predictive_draws": int(sb["predictive_draws"])},
        seeds=dict(ck["seeds"]), n_paths=int(cb["n_paths"]),
        horizons=tuple(int(h) for h in cb["horizons"]),
        burn_in=int(ck["models"]["M1"]["simulator"]["burn_in"]),
        dmdc={"delays": int(s["dmdc_delays"]), "rank": int(s["dmdc_rank"])}, checks=checks)


def snapshot(frozen: Frozen) -> str:
    """sha256 of every frozen parameter (to show scoring changes none of them)."""
    h = hashlib.sha256()

    def add(x):
        h.update(np.ascontiguousarray(np.asarray(x, dtype=float)).tobytes())

    for name, fit in sorted(frozen.role_fits.items()) + sorted(frozen.fits.items()):
        par = fit.parameters()
        for k in ("alpha", "beta", "theta0", "theta", "resid_cov_perp", "tau", "drag_beta",
                  "carreau_ratio", "carreau_scale", "weights"):
            add(par[k])
        add(par["kappa"] or 0.0)
        add([par["temperature"]["T0"], *par["temperature"]["gamma"]] if par["temperature"]
            else [0.0])
    for _, theta, w in frozen.particles.values():
        add(theta)
        add(w)
    for k in ("intercept", "A", "b_source", "d_inv_spread", "sigma"):
        add(getattr(frozen.m3_fit, k))
    for k in ("c", "A", "cov"):
        add(getattr(frozen.exog, k))
    add(frozen.rw_cov)
    add(frozen.m3_bank_J)
    add(frozen.m4_J)
    add(frozen.stage0b["summary_weights"])
    return "sha256:" + h.hexdigest()


# --- the frozen exogenous forecast and forecasters ----------------------------------------------

def exogenous_state(info) -> np.ndarray:
    return np.column_stack([info.S, info.g, np.log(info.spread)])


def frozen_exogenous(info, exog: sm.Exogenous, *, horizon: int, n_paths: int,
                     rng: np.random.Generator, allow_holdout: bool) -> ExogenousForecast:
    """forecast.forecast_exogenous with the frozen fit-window parameters (no refit), stepped
    from the observed z of the last p quarters of `info`; same generator use."""
    check_holdout(info.quarters, allow_holdout)
    z = exogenous_state(info)
    n, p = info.S.shape[1], exog.p
    shocks = gaussian_draws(exog.cov, (n_paths, horizon), rng)
    state = np.broadcast_to(z[-p:], (n_paths, p, z.shape[1])).copy()
    out = np.empty((n_paths, horizon, z.shape[1]))
    for step in range(horizon):
        new = exog.c + sum(state[:, p - 1 - lag] @ exog.A[lag].T for lag in range(p)) \
            + shocks[:, step]
        out[:, step] = new
        state = np.concatenate([state[:, 1:], new[:, None]], axis=1)
    return ExogenousForecast(origin=info.quarters[-1], S=out[..., :n], g=out[..., n],
                             spread=np.exp(out[..., n + 1]), p=p, model=exog.model,
                             allow_holdout=allow_holdout)


def frozen_forecasters(frozen: Frozen, cs_full) -> dict:
    """M1, M2 (fit_models.simulate at the stored parameters), M3 (varx.simulate_varx at the
    stored fit), random walk (the stored covariance); none refits."""
    cov = frozen.rw_cov

    def rw(info, exog, rng):
        J = np.asarray(info.J[:, :N], dtype=float)
        return J[-1] + np.cumsum(gaussian_draws(cov, (exog.n_paths, exog.horizon), rng), axis=1)

    return {"M1": lambda info, exog, rng: simulate(frozen.fits["M1"], info, cs_full, exog, rng),
            "M2": lambda info, exog, rng: simulate(frozen.fits["M2"], info, cs_full, exog, rng),
            "M3": lambda info, exog, rng: simulate_varx(frozen.m3_fit, info, exog, rng),
            "rw": rw}


# --- windows and slices -------------------------------------------------------------------------

def window_rows(panel, window: dict) -> tuple[int, int, int]:
    """(origin index, first index, last index) of the window in the panel."""
    q = panel.quarters
    o, a, b = q.index(window["origin"]), q.index(window["first"]), q.index(window["last"])
    if a != o + 1 or b - a + 1 != window["n_quarters"]:
        raise RuntimeError(f"the window {window} is not {window['n_quarters']} quarters after "
                           "its origin in the panel")
    return o, a, b


def slice_of(position: int) -> list[str]:
    return [k for k, pos in hd.SLICES.items() if position in pos]


def origins_by_h(window: dict, panel, horizons) -> dict:
    o, _, b = window_rows(panel, window)
    return {h: [panel.quarters[t] for t in range(o, b - h + 1)] for h in horizons}


# --- Criterion B --------------------------------------------------------------------------------

def rolling_window(panel, forecasters: dict, *, window: dict, horizons, n_paths: int, seed: int,
                   exogenous, allow_holdout: bool) -> dict:
    """Per origin from the window origin to its last quarter - 1: one max(h)-quarter simulation
    per model, scored at every h whose target is in the window (forecast.rolling_forecasts'
    generator streams and per-origin losses). `exogenous(info, horizon, n_paths, rng)`."""
    check_holdout(panel.quarters, allow_holdout)
    horizons = sorted(int(h) for h in horizons)
    H = horizons[-1]
    o, a, b = window_rows(panel, window)
    names = list(forecasters)
    rec = {tg: {m: {h: [] for h in horizons} for m in names} for tg in TARGETS}
    for t0 in range(o, b):
        origin = panel.quarters[t0]
        check_holdout(panel.quarters[:t0 + 1], allow_holdout)
        info = panel_until(panel, origin)
        exog = exogenous(info, horizon=H, n_paths=n_paths, rng=np.random.default_rng([seed, t0]))
        for m in names:
            out = np.asarray(forecasters[m](info, exog, _model_rng(seed, t0, m)), dtype=float)
            if out.shape != (n_paths, H, N):
                raise ValueError(f"{m} returned {out.shape}")
            sim = {"J": out, "rho": density_paths(info, exog, out)}
            for tg in TARGETS:
                actual = panel.J[:, :N] if tg == "J" else panel.rho
                for h in horizons:
                    if t0 + h > b:
                        continue
                    ens, y = sim[tg][:, h - 1], actual[t0 + h]
                    rec[tg][m][h].append({
                        "origin": origin, "target": panel.quarters[t0 + h],
                        "position": t0 + h - a,
                        "se": float(np.mean((ens.mean(axis=0) - y) ** 2)),
                        "crps": float(np.mean(crps_ensemble(ens, y)))})
    return rec


def dm_or_null(la, lb, h: int) -> dict:
    n = len(la)
    out = {"n": n, "statistic": None, "p_value": None,
           "mean_difference": float(np.mean(np.subtract(la, lb))) if n else None}
    if n < 3:
        return {**out, "reason": "fewer than 3 paired forecasts"}
    if n + 1 - 2 * h + h * (h - 1) / n <= 0:
        return {**out, "reason": "Harvey-Leybourne-Newbold factor not positive "
                                 f"(n {n}, h {h}): the statistic would be identically 0"}
    t = diebold_mariano(la, lb, horizon=h)
    if not np.isfinite(t.statistic):
        return {**out, "reason": "HAC variance not positive after the Bartlett fallback"}
    return {**out, "statistic": t.statistic, "p_value": t.p_value}


def criterion_b(rec: dict, horizons) -> dict:
    horizons = sorted(int(h) for h in horizons)
    models = list(rec["J"])
    out = {}
    for sl in hd.SLICES:
        sec = {"n_forecasts": {}, "rmse": {}, "crps": {}, "diebold_mariano": {}, "beats": {}}
        for tg in TARGETS:
            sec["rmse"][tg], sec["crps"][tg] = {}, {}
            for m in models:
                sec["rmse"][tg][m], sec["crps"][tg][m] = {}, {}
                for h in horizons:
                    rows = [r for r in rec[tg][m][h] if sl in slice_of(r["position"])]
                    sec["n_forecasts"][str(h)] = len(rows)
                    sec["rmse"][tg][m][str(h)] = (float(np.sqrt(np.mean([r["se"] for r in rows])))
                                                  if rows else None)
                    sec["crps"][tg][m][str(h)] = (float(np.mean([r["crps"] for r in rows]))
                                                  if rows else None)
            sec["diebold_mariano"][tg] = {}
            for a, b in hd.DM_PAIRS:
                if a not in models or b not in models:
                    continue
                sec["diebold_mariano"][tg][f"{a}_vs_{b}"] = {}
                for h in horizons:
                    ra = [r for r in rec[tg][a][h] if sl in slice_of(r["position"])]
                    rb = [r for r in rec[tg][b][h] if sl in slice_of(r["position"])]
                    if [r["origin"] for r in ra] != [r["origin"] for r in rb]:
                        raise RuntimeError("models scored on different origins")
                    sec["diebold_mariano"][tg][f"{a}_vs_{b}"][str(h)] = {
                        loss: dm_or_null([r[loss] for r in ra], [r[loss] for r in rb], h)
                        for loss in ("crps", "se")}
        for m in ("M1", "M2"):
            if m not in models:
                continue
            sec["beats"][m] = {}
            for b in ("M3", "rw"):
                c = [sec["crps"]["J"][m][str(h)] < sec["crps"]["J"][b][str(h)] for h in horizons]
                r = [sec["rmse"]["J"][m][str(h)] < sec["rmse"]["J"][b][str(h)] for h in horizons]
                sec["beats"][m][b] = {"crps_every_h": all(c), "rmse_every_h": all(r),
                                      "both": all(c) and all(r)}
            sec["beats"][m]["passes"] = all(sec["beats"][m][b]["both"] for b in ("M3", "rw"))
        out[sl] = sec
    return out


# --- Criterion A trajectories -------------------------------------------------------------------

@dataclasses.dataclass(frozen=True, eq=False)
class WindowFluid:
    """stage4_models.FluidSimulator from an observed state: rho_t0, z_t0, J_9,t0; no burn-in.
    Returns J (n, T, 8) and the simulated inputs u = (S, 1 / spread) (n, T, 9)."""

    names: tuple
    rho0: np.ndarray
    weights: np.ndarray
    exog: sm.Exogenous
    z_last: np.ndarray
    slack_c: float
    slack_a: np.ndarray
    slack_sigma: float
    slack_last: np.ndarray
    T: int
    substeps: int = 1

    unpack = sm.FluidSimulator.unpack

    def __call__(self, theta, rng):
        theta = np.atleast_2d(np.asarray(theta, dtype=float))
        n, T = len(theta), self.T
        ex = {"c": self.exog.c, "A": self.exog.A, "cov": self.exog.cov, "last": self.z_last}
        z = _ar_paths(ex, T, n, rng)
        S, g = z[..., :N], z[..., N]
        sl = {"c": np.array([self.slack_c]), "A": np.asarray(self.slack_a)[:, None, None],
              "cov": np.array([[self.slack_sigma ** 2]]), "last": self.slack_last[:, None]}
        slack = _ar_paths(sl, T, n, rng)[..., 0]
        alpha, kappa, theta0, T0 = self.unpack(theta)
        seed = int(rng.integers(2**63))
        cond = np.broadcast_to(self.weights, (T, N, N))
        temperature = np.broadcast_to(np.asarray(theta0 * T0)[:, None, None], (n, T, N))
        _, inflows, _ = fluidnet.simulate_batch(
            np.asarray(self.rho0, dtype=float), np.ascontiguousarray(S + slack[..., None] / N),
            np.ascontiguousarray(g), np.ascontiguousarray(cond),
            np.ascontiguousarray(theta0[:, None] * alpha),
            kappa=np.ascontiguousarray(theta0 * kappa),
            temperature=np.ascontiguousarray(temperature), substeps=self.substeps, seed=seed,
            batch=n)
        u = np.concatenate([S, 1.0 / np.exp(z[..., N + 1:N + 2])], axis=2)
        return inflows - slack[..., None] / N, u


def _exog_window(exog: sm.Exogenous, info, T: int, rng, allow_holdout: bool):
    return frozen_exogenous(info, exog, horizon=T, n_paths=1, rng=rng,
                            allow_holdout=allow_holdout)


def m3_window_bank(frozen: Frozen, info, T: int, n_rows: int, *, allow_holdout: bool,
                   log=print) -> dict:
    """The M3 bank draws regenerated from their seeds (each checked against the stored
    fit-window row), each continued from the window origin's state for T quarters."""
    fit, panel = frozen.m3_fit, frozen.fit_panel
    resid, m = sm.varx_residuals(fit, panel)
    T_fit = frozen.m3_bank_J.shape[1]
    J, U, failed = [], [], []
    for r in range(n_rows):
        rng = np.random.default_rng([frozen.m3_seed, r])
        star = sm.bootstrap_refit(fit, panel, resid, m, rng)
        check = copy.deepcopy(rng)
        again = sm.varx_simulate(star, frozen.exog, 1, T_fit, check, frozen.burn_in)[0]
        if not np.array_equal(again, frozen.m3_bank_J[r]):
            raise RuntimeError(f"M3 draw {r} does not reproduce its stored bank row")
        ex = _exog_window(frozen.exog, info, T, rng, allow_holdout)
        path = simulate_varx(star, info, ex, rng)[0]
        J.append(path)
        U.append(np.column_stack([ex.S[0], 1.0 / ex.spread[0]]))
        if not np.isfinite(path).all():
            failed.append(r)
        if log and (r + 1) % 100 == 0:
            log(f"  M3 window draws: {r + 1} (each reproduces its stored row)")
    return {"J": np.stack(J), "u": np.stack(U), "failed": failed, "rows_reproduced": n_rows}


def simulate_window(frozen: Frozen, info, T: int, *, allow_holdout: bool, quick: bool = False,
                    log=print) -> dict:
    """Criterion A draws of M1-M4 and the references over T quarters after info's last quarter
    (the window origin), from its observed state; only `info` (to the origin) is read."""
    t0 = time.perf_counter()
    draws = hd.QUICK["predictive_draws"] if quick else frozen.stage0b["predictive_draws"]
    rng = np.random.default_rng(frozen.seeds["compare_predictive"])
    out = {}
    z_last = exogenous_state(info)[-frozen.exog.p:]
    for name in ("M1", "M2"):
        fit = frozen.fits[name]
        names, theta, w = frozen.particles[name]
        sim = WindowFluid(names=names, rho0=np.asarray(info.rho[-1], dtype=float),
                          weights=fit.weights, exog=frozen.exog, z_last=z_last,
                          slack_c=fit.slack["c"], slack_a=fit.slack["a"],
                          slack_sigma=fit.slack["sigma"],
                          slack_last=np.asarray(info.J[-len(fit.slack["a"]):, N], dtype=float),
                          T=T)
        pick = theta[rng.choice(len(theta), size=draws, p=w)]
        J, u = sim(pick, rng)
        out[name] = {"J": J, "u": u, "n_particles": int(len(theta))}
    n3 = hd.QUICK["m3_rows"] if quick else len(frozen.m3_bank_J)
    bank3 = m3_window_bank(frozen, info, T, n3, allow_holdout=allow_holdout, log=log)
    idx = rng.integers(n3, size=draws)
    out["M3"] = {"J": bank3["J"][idx], "u": bank3["u"][idx], "bank_rows": n3,
                 "rows_reproduced": bank3["rows_reproduced"], "failed_rows": bank3["failed"],
                 "bank_J": bank3["J"]}
    n4 = hd.QUICK["m4_rows"] if quick else len(frozen.m4_J)
    bank4 = frozen.m4_J[:n4, -T:]
    idx = rng.integers(n4, size=draws)
    out["M4"] = {"J": bank4[idx], "u": None, "bank_rows": n4, "bank_J": bank4}
    rr = np.random.default_rng(frozen.seeds["references"])
    J0 = np.asarray(info.J[:, :N], dtype=float)
    out["rw"] = {"J": J0[-1] + np.cumsum(gaussian_draws(frozen.rw_cov, (draws, T), rr), axis=1),
                 "u": None}
    single = np.empty((draws, T, N))
    for i, f in enumerate(frozen.single):
        p = len(f["a"])
        model = {"c": np.array([f["c"]]), "A": np.asarray(f["a"])[:, None, None],
                 "cov": np.array([[f["sigma"] ** 2]]), "last": None}
        single[:, :, i] = _ar_paths(model, T, draws, rr, last=J0[-p:, i][:, None])[..., 0]
    out["single_sector"] = {"J": single, "u": None}
    out["_seconds"] = time.perf_counter() - t0
    out["_draws"] = draws
    return out


# --- Criterion A scores -------------------------------------------------------------------------

def criterion_a(frozen: Frozen, sims: dict, observed_J: np.ndarray) -> dict:
    sb = frozen.stage0b
    weights = sb["summary_weights"]
    s_obs = flow_summaries(observed_J)
    if not np.isfinite(s_obs).all():
        raise RuntimeError("the observed summary vector is not finite")
    names = ("M1", "M2", "M3", "M4", "rw", "single_sector")
    samples, dropped = {}, {}
    for k in names:
        pp = flow_summaries(sims[k]["J"])
        ok = np.isfinite(pp).all(axis=1)
        samples[k], dropped[k] = pp[ok], int((~ok).sum())
    log_w = np.where(ANGLES, 0.0, weights)
    zero_var = sorted({int(j) for k in names if len(samples[k]) > 1
                       for j in np.flatnonzero((log_w > 0) & (samples[k].var(axis=0) <= 0))})
    log_w[zero_var] = 0.0
    scores = {}
    for k in names:
        pp = samples[k]
        sc = {"n_draws": int(len(pp)), "n_dropped_non_finite": dropped[k]}
        if len(pp) < 10:
            scores[k] = {**sc, "reason": "fewer than 10 finite predictive draws"}
            continue
        mm = mmd_check(s_obs, pp, bandwidth=sb["mmd_bandwidth"], weights=weights,
                       quantile=sb["mmd_quantile"])
        sc.update(mmd=mm.value, envelope=mm.envelope, p_value=mm.p_value, outside=mm.outside,
                  verdict="outside the envelope" if mm.outside else "inside the envelope")
        try:
            sc["log_score"] = gaussian_log_score(s_obs, pp, weights=log_w,
                                                 shrinkage=sb["log_score_shrinkage"])
        except ValueError as err:
            sc["log_score"], sc["log_score_reason"] = None, str(err)
        scores[k] = sc
    verdicts, null_checks = {}, {}
    cmp = lambda a, b, key, better: (None if scores[a].get(key) is None or
                                     scores[b].get(key) is None else
                                     bool(better(scores[a][key], scores[b][key])))
    for m in ("M1", "M2"):
        rows = {o: {"lower_mmd": cmp(m, o, "mmd", lambda x, y: x < y),
                    "higher_log_score": cmp(m, o, "log_score", lambda x, y: x > y)}
                for o in ("M3", "M4")}
        inside = None if "outside" not in scores[m] else not scores[m]["outside"]
        need = [inside] + [v for r in rows.values() for v in r.values()]
        verdicts[m] = {"inside_envelope": inside, "against": rows,
                       "passes": None if any(v is None for v in need) else all(need)}
    for m in ("M1", "M2", "M3", "M4"):
        null_checks[m] = {r: {"lower_mmd": cmp(m, r, "mmd", lambda x, y: x < y),
                              "higher_log_score": cmp(m, r, "log_score", lambda x, y: x > y)}
                          for r in ("rw", "single_sector")}
    return {"observed_summary": s_obs, "scores": {k: scores[k] for k in ("M1", "M2", "M3",
                                                                          "M4")},
            "references": {k: scores[k] for k in ("rw", "single_sector")},
            "verdicts": verdicts, "null_checks": null_checks,
            "summary_rule": {"rule": hd.SUMMARY_RULE, "zero_variance_log_score_summaries":
                             zero_var, "dropped_non_finite_draws": dropped},
            "predictive_draws": sims["_draws"],
            "bank_rows": {"M3": sims["M3"]["bank_rows"], "M4": sims["M4"]["bank_rows"]},
            "m3_rows_reproduced": sims["M3"]["rows_reproduced"],
            "m3_failed_rows": sims["M3"]["failed_rows"],
            "particles": {m: sims[m]["n_particles"] for m in ("M1", "M2")},
            "settings": {"mmd_bandwidth": sb["mmd_bandwidth"], "mmd_quantile": sb["mmd_quantile"],
                         "log_score_shrinkage": sb["log_score_shrinkage"],
                         "summary_function": "summaries.flow_summaries (lags 1, 2, 4)"},
            "rule": "spec §6 Stage 4 Criterion A on the holdout summary vector: M1 / M2 inside "
                    "the envelope, lower MMD and higher log score than M3 and M4"}


# --- role stability -----------------------------------------------------------------------------

def deterministic_path(fit: LadderFit, cs, start: int, stop: int) -> np.ndarray:
    """(stop - start, 8) deterministic one-step inflows of the fitted law on rows start .. stop-1
    of `cs` (observed contenders of each target quarter, fit_models.simulate's first step
    without noise), the inertia / memory state carried from rows before; started at the fit's
    first sample row in equilibrium (darcy_inertia_filter, fit_rungs._memory)."""
    law = _law(fit.spec.drag, fit.drag_beta, fit.carreau_ratio, fit.carreau_scale)
    a = b = None
    if fit.spec.inertia and fit.tau > 0:
        a, b = _relaxation(fit.tau)
    first = cs.quarters.index(fit.sample[0])
    if start < first:
        raise ValueError("start before the fit's first sample quarter")
    out = np.empty((stop - start, N))
    x_prev = d_prev = mem = None
    for t in range(first, stop):
        phi = fit.alpha.astype(float).copy()
        for j, name in enumerate(fit.phi_names):
            if fit.beta[j] != 0:
                phi = phi + fit.beta[j] * np.asarray(cs[name][t], dtype=float)
        cond = fit.theta0 * fit.weights
        for j, name in enumerate(fit.c_names):
            if fit.theta[j] != 0:
                cond = cond + fit.theta[j] * np.where(OFF, cs[name][t], 0.0)
        darcy = law(cond * (phi[None, :] - phi[:, None])).sum(axis=1)
        det = darcy
        if fit.circulation_inflow is not None:
            det = det + fit.circulation_inflow
        if fit.mem_gain is not None:
            decay, gap = fit.state["mem_decay_gap"]
            xs = np.asarray(cs[fit.spec.strain_name][t], dtype=float)
            mem = xs.copy() if mem is None else mem
            mbar = xs + (mem - xs) * gap
            mem = xs + (mem - xs) * decay
            det = det + fit.mem_gain * (mbar.sum() - N * mbar)
        if a is not None:
            if x_prev is None:
                x_prev = d_prev = darcy
            det = (1 - b) * darcy + (b - a) * d_prev + a * x_prev
        x_prev, d_prev = det, darcy
        if t >= start:
            out[t - start] = det
    return out


def role_stability(frozen: Frozen, panel, cs, window: dict) -> dict:
    _, a, b = window_rows(panel, window)
    fit_J = np.asarray(frozen.fit_panel.J[:, :N], dtype=float) @ P_PERP
    mean_perp = fit_J.mean(axis=0)                       # the frozen intercept-only model
    J = np.asarray(panel.J[:, :N], dtype=float) @ P_PERP
    f0 = cs.quarters.index(frozen.fit_panel.quarters[0])
    f1 = cs.quarters.index(frozen.fit_panel.quarters[-1])
    out = {}
    for name, fit in frozen.role_fits.items():
        first = cs.quarters.index(fit.sample[0])
        pred = deterministic_path(fit, cs, first, b + 1) @ P_PERP
        rec = {"fit_window_r2_perp": float(fit.r2_perp), "sample": list(fit.sample)}
        own = J[first:f1 + 1]
        again = float(1 - np.sum((own - pred[:f1 - first + 1]) ** 2)
                      / np.sum((own - own.mean(axis=0)) ** 2))
        rec["fit_window_r2_perp_recomputed"] = again
        if abs(again - fit.r2_perp) > 1e-8:
            raise RuntimeError(f"{name}: the one-step path does not reproduce the fit's in-sample "
                               f"R^2 ({again} vs {fit.r2_perp})")
        fw = slice(max(first, f0) - first, f1 - first + 1)
        Jfw = J[max(first, f0):f1 + 1]
        rec["fit_window_r2_vs_frozen_intercept"] = float(
            1 - np.sum((Jfw - pred[fw]) ** 2) / np.sum((Jfw - mean_perp) ** 2))
        rec["slices"] = {}
        for sl, pos in hd.SLICES.items():
            rows = np.array([a + p for p in pos])
            e_m = J[rows] - pred[rows - first]
            e_0 = J[rows] - mean_perp
            sse_m, sse_0 = float(np.sum(e_m ** 2)), float(np.sum(e_0 ** 2))
            rec["slices"][sl] = {"n_quarters": int(len(rows)), "r2": 1 - sse_m / sse_0,
                                 "sse_model": sse_m, "sse_intercept_only": sse_0}
        out[name] = rec
    return {"models": out, "definition": "R^2 = 1 - SSE(one-step deterministic law) / "
                                         "SSE(frozen fit-window mean of P_perp J) on the 1-perp "
                                         "projection, by target quarter",
            "m1_flux_vs_intercept_only_max_abs": float(np.max(np.abs(
                deterministic_path(frozen.fits["M1"], cs, f0, f0 + 1) @ P_PERP - mean_perp)))}


# --- InputDSA -----------------------------------------------------------------------------------

def input_dsa(frozen: Frozen, sims: dict, observed_J, observed_u) -> dict:
    d, r = frozen.dmdc["delays"], frozen.dmdc["rank"]
    kw = dict(n_starts=hd.INPUT_DSA["n_starts"], seed=hd.INPUT_DSA["seed"])
    obs_in = fit_dmdc(observed_J, observed_u, delays=d, rank=r)
    obs_blind = fit_dmdc(observed_J, None, delays=d, rank=r)
    out = {}
    for k in ("M1", "M2", "M3", "M4", "rw", "single_sector"):
        rec = {}
        if sims[k]["u"] is not None:
            fit = fit_dmdc(sims[k]["J"], sims[k]["u"], delays=d, rank=r)
            rec["with_input"] = {
                "procrustes_input_dsa": operator_distance(obs_in, fit, kind="procrustes",
                                                          include_input=True, **kw),
                "spectral": operator_distance(obs_in, fit, kind="spectral")}
        else:
            rec["with_input"] = None
            rec["with_input_reason"] = "no Z.1 inputs (the agent bank and the references have " \
                                       "no S or spread; R32)"
        blind = fit_dmdc(sims[k]["J"], None, delays=d, rank=r)
        rec["input_blind"] = {"procrustes": operator_distance(obs_blind, blind,
                                                              kind="procrustes", **kw),
                              "spectral": operator_distance(obs_blind, blind, kind="spectral")}
        rec["n_members"] = int(len(sims[k]["J"]))
        out[k] = rec
    return {"models": out, "delays": d, "rank": r, "inputs": hd.INPUT_DSA["inputs"],
            "observed_eigenvalues_abs_with_input": np.abs(obs_in.eigenvalues),
            "note": "descriptive only (R47); no verdict rides on it",
            "rehearsal_finding": hd.INPUT_DSA["rehearsal_finding"]}


# --- scoring ------------------------------------------------------------------------------------

def score(frozen: Frozen, sims: dict, panel, cs, window: dict, *, allow_holdout: bool,
          quick: bool = False, log=print) -> dict:
    """Every holdout table on the observed window; nothing is fitted."""
    check_holdout(panel.quarters, allow_holdout)
    _, a, b = window_rows(panel, window)
    t0 = time.perf_counter()
    n_paths = hd.QUICK["n_paths"] if quick else frozen.n_paths
    fc = frozen_forecasters(frozen, cs)
    exo = lambda info, **kw: frozen_exogenous(info, frozen.exog, allow_holdout=allow_holdout,
                                              **kw)
    rec = rolling_window(panel, fc, window=window, horizons=frozen.horizons, n_paths=n_paths,
                         seed=frozen.seeds["forecast"], exogenous=exo,
                         allow_holdout=allow_holdout)
    crit_b = criterion_b(rec, frozen.horizons)
    crit_b.update(models=list(fc), horizons=list(frozen.horizons), n_paths=n_paths,
                  seed=frozen.seeds["forecast"],
                  origins={str(h): v for h, v in origins_by_h(window, panel,
                                                              frozen.horizons).items()},
                  losses=rec, seconds=time.perf_counter() - t0,
                  rule="spec §6 Stage 4 Criterion B: a model passes only with lower J CRPS and "
                       "lower J RMSE than M3 and the random walk at every h in {1, 2, 4, 8}, on "
                       "the full holdout (slices reported beside it)")
    log(f"  Criterion B scored ({crit_b['seconds']:.0f} s)")
    observed = np.asarray(panel.J[a:b + 1, :N], dtype=float)
    obs_u = np.column_stack([panel.S[a:b + 1], 1.0 / panel.spread[a:b + 1]])
    t1 = time.perf_counter()
    crit_a = criterion_a(frozen, sims, observed)
    crit_a["seconds"] = time.perf_counter() - t1
    t2 = time.perf_counter()
    roles = role_stability(frozen, panel, cs, window)
    roles["seconds"] = time.perf_counter() - t2
    t3 = time.perf_counter()
    dsa = input_dsa(frozen, sims, observed, obs_u)
    dsa["seconds"] = time.perf_counter() - t3
    log(f"  Criterion A, role stability and InputDSA scored ({time.perf_counter() - t1:.0f} s)")
    return {"criterion_b": crit_b, "criterion_a": crit_a, "role_stability": roles,
            "input_dsa": dsa}


def summary(scored: dict) -> dict:
    b, a = scored["criterion_b"]["full"], scored["criterion_a"]
    return {"criterion_b_passes": {m: b["beats"][m]["passes"] for m in ("M1", "M2")},
            "criterion_a_passes": {m: a["verdicts"][m]["passes"] for m in ("M1", "M2")},
            "mmd_verdicts": {m: a["scores"][m].get("verdict") for m in ("M1", "M2", "M3", "M4")},
            "criterion_a_against_M4": {m: a["verdicts"][m]["against"]["M4"]
                                       for m in ("M1", "M2")},
            "overall": {m: (None if a["verdicts"][m]["passes"] is None else
                            bool(a["verdicts"][m]["passes"] and b["beats"][m]["passes"]))
                        for m in ("M1", "M2")},
            "overall_rule": "spec §6 Stage 4: superiority requires both Criterion A and "
                            "Criterion B"}


# --- the run ------------------------------------------------------------------------------------

def load_window_panel(window: dict, *, rehearsal: bool):
    """The rehearsal reads the fit window only (allow_holdout=False, always); the real run
    unlocks the holdout once."""
    if rehearsal:
        return load_discovery_panel(FIT_END, allow_holdout=False)
    return load_discovery_panel(window["last"], allow_holdout=True)


def _same_fit_rows(panel, cs, frozen: Frozen) -> None:
    n = len(frozen.fit_panel.quarters)
    if panel.quarters[:n] != frozen.fit_panel.quarters:
        raise RuntimeError("the window panel does not start with the fit window")
    for k in ("J", "rho", "rho_prev", "S", "g", "Y", "spread"):
        if not np.array_equal(getattr(panel, k)[:n], getattr(frozen.fit_panel, k)):
            raise RuntimeError(f"the window panel's fit-window {k} differs from the fit panel")
    for k in frozen.cs_fit:
        if not np.array_equal(np.asarray(cs[k])[:n], np.asarray(frozen.cs_fit[k]),
                              equal_nan=True):
            raise RuntimeError(f"contender {k} differs on the fit window")


def _append_attempt(root: pathlib.Path, rec: dict) -> None:
    path = root / hd.ATTEMPTS_LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec) + "\n")


def build_output(frozen: Frozen, sims: dict, panel, cs, window: dict, *, mode: str,
                 allow_holdout: bool, quick: bool = False, checks: dict | None = None,
                 started: str | None = None, extra_seconds: dict | None = None,
                 log=print) -> dict:
    """Score the window and assemble the output (JSON-ready, zero NaN: null with a reason)."""
    wall = time.perf_counter()
    snap0 = snapshot(frozen)
    scored = score(frozen, sims, panel, cs, window, allow_holdout=allow_holdout, quick=quick,
                   log=log)
    snap1 = snapshot(frozen)
    if snap1 != snap0:
        raise RuntimeError("a frozen parameter changed during scoring")
    _, a, _ = window_rows(panel, window)
    labels = {"holdout": "Task 10: the single-shot holdout",
              "rehearsal": "Task 10 rehearsal (in-sample; NOT a holdout result)",
              "quick": "Task 10 quick synthetic run (tests only)"}
    out = {
        "task": labels[mode], "mode": mode, "label": window["label"],
        "design": "econostockes.discovery.holdout_design", "design_version": hd.DESIGN_VERSION,
        "first_quarter": window["first"], "last_quarter": window["last"],
        "origin": window["origin"], "n_quarters": window["n_quarters"],
        "allow_holdout": allow_holdout, "started": started or now(),
        "slices": {k: {"positions": ([[0, 19], [28, 46]] if k == "ex_covid"
                                     else [min(v), max(v)]),
                       "dates_in_the_holdout": hd.SLICE_DATES[k],
                       "first_and_last_quarter_here": [panel.quarters[a + min(v)],
                                                       panel.quarters[a + max(v)]]}
                   for k, v in hd.SLICES.items()},
        "checks": {**(checks or {}), "frozen_reconstruction": frozen.checks,
                   "frozen_parameters_sha256_before_and_after_scoring": [snap0, snap1]},
        **scored,
        "summary": summary(scored),
        "owner_notes": hd.OWNER_NOTES,
        "deviations": hd.DEVIATIONS,
        "null_reasons": {
            "dm": hd.DM_NULL_RULE,
            "slices": hd.SLICE_NULL_REASON,
            "scores": "a score is null when fewer than 10 finite draws remain or the Gaussian "
                      "covariance is singular (reason beside it)",
            "verdicts": "null when a score they need is null"},
        "seconds": {**(extra_seconds or {}), "simulate_window": sims["_seconds"],
                    **{k: scored[k]["seconds"] for k in ("criterion_a", "criterion_b",
                                                         "role_stability", "input_dsa")},
                    "score_total": time.perf_counter() - wall},
    }
    if mode != "holdout":
        late = holdout_mentions({k: out[k] for k in ("criterion_a", "criterion_b",
                                                     "role_stability", "input_dsa")})
        if late:
            raise RuntimeError(f"holdout quarters in the {mode} scores: {late[:5]}")
    out["finished"] = now()
    bad: list[str] = []
    out = jsonable(out, bad)
    out["non_finite_values"] = bad
    canonical_json(out)
    return out


def run(*, rehearsal: bool, root: pathlib.Path = ROOT, git=git_tree_state, log=print) -> dict:
    """The real run (rehearsal=False, once) or the in-sample rehearsal."""
    root = pathlib.Path(root)
    started, wall = now(), time.perf_counter()
    window = hd.REHEARSAL if rehearsal else hd.WINDOW
    out_path = root / (hd.REHEARSAL_OUTPUT if rehearsal else hd.OUTPUT)
    if not rehearsal and out_path.exists():
        raise RuntimeError(f"{out_path} exists: the holdout has been scored; there is no second "
                           "run")
    before = verify_inputs(root=root, git=git)
    log(f"inputs verified at {before['git']['git_sha'][:7]} (clean tree); loading the frozen "
        "models (fit window only)")
    frozen = load_frozen(root=root, log=log)
    info = panel_until(frozen.fit_panel, window["origin"])
    log(f"simulating the {window['n_quarters']} window quarters from the {window['origin']} "
        "state (Criterion A draws; fit-window data only)")
    sims = simulate_window(frozen, info, window["n_quarters"], allow_holdout=False, log=log)
    pre = time.perf_counter() - wall
    if not rehearsal:
        _append_attempt(root, {"time": now(), "git_sha": before["git"]["git_sha"],
                               "event": "loading the holdout panel (allow_holdout=True)"})
    panel = load_window_panel(window, rehearsal=rehearsal)
    cs = build_contender_tensors(panel, fit_stats=frozen.cs_fit.stats)
    _same_fit_rows(panel, cs, frozen)
    out = build_output(frozen, sims, panel, cs, window,
                       mode="rehearsal" if rehearsal else "holdout",
                       allow_holdout=not rehearsal, checks={"before": before}, started=started,
                       extra_seconds={"verify_load_and_simulate": pre}, log=log)
    out["seconds"]["total"] = time.perf_counter() - wall
    write_json(out_path, out)
    after = verify_inputs(root=root, git=git)
    out["checks"]["after"] = jsonable(after)
    out["checks"]["after_note"] = ("re-verified after the first write of this file; the file "
                                   "was then rewritten with this record (scores unchanged)")
    write_json(out_path, out)
    if not rehearsal:
        _append_attempt(root, {"time": now(), "event": "written", "path": hd.OUTPUT,
                               "sha256": sha256_file(out_path)})
    log(f"written {out_path} ({out['seconds']['total']:.0f} s)")
    return out

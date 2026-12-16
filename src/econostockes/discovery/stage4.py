"""Task 9: Stage 0b on the Stage 4 models, then the whole-model comparison on the fit window.

Pre-registration: `stage4_design` (models, priors, seeds, order). Steps, each its own call:
- `prepare`: the frozen config (checksum verified, Stage 0a part pinned), the fit-window panel
  (allow_holdout=False), the contenders (frozen standardisation), fit_roles.json and the
  checkpoint specs, checked against a refit.
- `build_models`: M1, M2 (fluidnet simulators with bootstrap priors), M3 (matched VARX bank),
  M4 (agent bank), the held-out bank truths.
- `stage0b_step`: stage0b.run_stage0b, unchanged, on synthetic worlds and the banks only.
- `compare_step`: Criterion A (ABC-SMC model probabilities, MMD, log score, references) and
  Criterion B (rolling forecasts) on the observed fit window, and the checkpoint for Task 10.
"""

import dataclasses
import hashlib
import json
import pathlib
import time

import numpy as np

from econostockes.discovery import fit_design as fd
from econostockes.discovery import fit_gate as gate
from econostockes.discovery import stage0_design as s0
from econostockes.discovery import stage4_design as d4
from econostockes.discovery import stage4_models as sm
from econostockes.discovery.compare import (
    BankModel,
    SimulatorModel,
    abc_smc,
    posterior_predictive,
)
from econostockes.discovery.contenders import build_contender_tensors
from econostockes.discovery.fit_models import NFW, ModelSpec, fit_ladder, ladder_forecaster
from econostockes.discovery.forecast import rolling_forecasts
from econostockes.discovery.nulls import random_walk_forecaster
from econostockes.discovery.panel import FIT_END, FIT_START, load_discovery_panel
from econostockes.discovery.realism import gaussian_log_score, mmd_check
from econostockes.discovery.run_fit import (
    check_standardisation,
    frozen_settings,
    model_settings,
    plan,
)
from econostockes.discovery.stage0_choice import ANGLES, calibration, study
from econostockes.discovery.stage0_config import (
    ROOT,
    canonical_json,
    fill_stage0b,
    finalise,
    git_state,
    holdout_mentions,
    jsonable,
    stage0a_checksum,
    verify_checksum,
    write_json,
)
from econostockes.discovery.stage0b import run_stage0b
from econostockes.discovery.summaries import flow_summaries
from econostockes.discovery.varx import fit_varx, varx_forecaster

N = 8
PAIRS = (("M1", "M3"), ("M1", "rw"), ("M2", "M3"), ("M2", "rw"), ("M3", "rw"), ("M1", "M2"))
BF_PAIRS = (("M1", "M2"), ("M1", "M3"), ("M1", "M4"), ("M2", "M3"), ("M2", "M4"), ("M3", "M4"))


def _rel(path) -> str:
    path = pathlib.Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


# --- the frozen config --------------------------------------------------------------------------

def load_config(path: pathlib.Path, *, status: str) -> dict:
    """The frozen config, refused unless its checksum verifies, its Stage 0a part is the pinned
    config and its Stage 0b section has `status` ("pending" or "filled")."""
    cfg = json.loads(pathlib.Path(path).read_text())
    if not verify_checksum(cfg):
        raise RuntimeError(f"{path}: checksum mismatch; refusing to run")
    if stage0a_checksum(cfg) != fd.FROZEN_CHECKSUM:
        raise RuntimeError(f"{path}: Stage 0a part is not the pinned config {fd.FROZEN_CHECKSUM}")
    if cfg.get("config_version") != fd.FROZEN_CONFIG_VERSION:
        raise RuntimeError(f"config version {cfg.get('config_version')} is not "
                           f"{fd.FROZEN_CONFIG_VERSION}")
    if cfg["stage0b"].get("status") != status:
        raise RuntimeError(f"Stage 0b section is {cfg['stage0b'].get('status')}, need {status}")
    return cfg


def pending_copy(cfg: dict) -> dict:
    """The config as Stage 0a froze it (for quick runs on a copy after 0b is filled)."""
    if cfg["stage0b"].get("status") == "pending":
        return cfg
    body = {k: (cfg["stage0b"]["replaced_pending"] if k == "stage0b" else v)
            for k, v in cfg.items() if k != "checksum"}
    out = finalise(body)
    if out["checksum"] != stage0a_checksum(cfg):
        raise RuntimeError("could not rebuild the Stage 0a config")
    return out


# --- inputs -------------------------------------------------------------------------------------

@dataclasses.dataclass(eq=False)
class Context:
    cfg: dict
    config_path: pathlib.Path
    settings: dict
    panel: object
    contenders: object
    fit_roles: dict
    specs: dict
    quick: bool


def checkpoint_specs(fit_roles: dict) -> dict:
    """M1 / M2 specs of the Task 7 checkpoint (as fit_checkpoint.checkpoint builds them)."""
    chk = fit_roles["checkpoint"]
    if chk["gated_rung"] is not None or chk["present_higher_terms"]:
        raise NotImplementedError("the Stage 4 simulator covers the linear Darcy law only; the "
                                  f"checkpoint's gated rung is {chk['gated_rung']}")
    specs = {}
    for name in d4.SIMULATORS:
        par = chk[name]["parameters"]
        if par["c_names"] or par["temperature"]["t_names"] or par["tau"] or par["drag"] != \
                "linear" or par["circulation_inflow"] is not None or par["mem_gain"] is not None:
            raise NotImplementedError(f"{name}: terms beyond the intercept/kappa Darcy law")
        want = [] if name == "M1" else [NFW]
        if par["phi_names"] != want:
            raise NotImplementedError(f"{name}: potential contenders {par['phi_names']}")
        specs[name] = ModelSpec(name, tuple(par["phi_names"]), (), select=False,
                                edge_noise=True)
    return specs


def prepare(*, config_path: pathlib.Path, status: str, quick: bool,
            fit_roles_path: pathlib.Path | None = None) -> Context:
    cfg = load_config(config_path, status=status)
    s = frozen_settings(cfg)
    panel = load_discovery_panel(FIT_END, allow_holdout=False)
    cs = build_contender_tensors(panel)
    check_standardisation(cs, cfg)
    fr = json.loads(pathlib.Path(fit_roles_path or ROOT / d4.FIT_ROLES).read_text())
    if fr["frozen_config"]["checksum"] != fd.FROZEN_CHECKSUM or fr["last_quarter"] != \
            d4.LAST_QUARTER:
        raise RuntimeError("fit_roles.json is not the Task 7 output on the frozen config")
    if not quick and (fr["mode"] != "full" or fr["git_dirty"]):
        raise RuntimeError("fit_roles.json is not a clean full run")
    if panel.quarters[-1] != d4.LAST_QUARTER or len(panel.quarters) != d4.N_QUARTERS:
        raise RuntimeError("the panel is not the fit window")
    specs = checkpoint_specs(fr)
    for name, spec in specs.items():
        got = fit_ladder(panel, cs, spec, model_settings(s)).parameters()
        want = fr["checkpoint"][name]["parameters"]
        for key in ("alpha", "beta", "theta0", "kappa"):
            if want[key] is None:
                continue
            if not np.allclose(got[key], want[key], rtol=1e-8, atol=1e-12):
                raise RuntimeError(f"{name}: refit {key} differs from the Task 7 checkpoint")
        if not np.isclose(got["temperature"]["T0"], want["temperature"]["T0"], rtol=1e-8):
            raise RuntimeError(f"{name}: refit T0 differs from the Task 7 checkpoint")
    return Context(cfg=cfg, config_path=pathlib.Path(config_path), settings=s, panel=panel,
                   contenders=cs, fit_roles=fr, specs=specs, quick=quick)


def matched_varx_choice(ctx: Context) -> dict:
    """R42 / R46: the frozen-grid VARX closest in mean-parameter count to M1 and M2."""
    cands = ctx.fit_roles["matched_varx"]["candidates"]
    out = {}
    for name, spec in ctx.specs.items():
        fit = fit_ladder(ctx.panel, ctx.contenders, spec, model_settings(ctx.settings))
        k = gate.mean_param_count(fit)
        best = gate.match_varx(k, cands)
        out[name] = {"k_fluid": k, "varx": best["name"], "lags": best["lags"],
                     "ebic_gamma": best["ebic_gamma"], "n_params": best["n_params"]}
    if len({v["varx"] for v in out.values()}) != 1:
        raise NotImplementedError(f"M1 and M2 match different VARX: {out}")
    first = next(iter(out.values()))
    return {"rule": "R42 (fit_gate.match_varx over fit_roles.json matched_varx.candidates)",
            "by_model": out, "varx": first["varx"], "lags": first["lags"],
            "ebic_gamma": first["ebic_gamma"], "n_params": first["n_params"]}


# --- the models ---------------------------------------------------------------------------------

def bank_sizes(ctx: Context, enlarged: bool) -> dict:
    if ctx.quick:
        return {"rows": d4.QUICK["bank_rows"], "heldout": d4.QUICK["heldout"],
                "m4_path": ROOT / d4.ABM_BANK}
    rows = s0.STAGE0B_BANK_ENLARGED if enlarged else None
    return {"rows": rows, "heldout": None,
            "m4_path": ROOT / (d4.ABM_BANK_ENLARGED if enlarged else d4.ABM_BANK)}


def build_models(ctx: Context, *, enlarged: bool = False, log=print) -> dict:
    s, panel, cs = ctx.settings, ctx.panel, ctx.contenders
    started = time.perf_counter()
    exog = sm.fit_exogenous(panel, p=s["exog_p"], model=s["exog_model"])
    chk = ctx.fit_roles["checkpoint"]
    models, records = [], {}
    n_boot = d4.QUICK["n_boot"] if ctx.quick else d4.PRIOR["n_boot"]
    for k, name in enumerate(d4.SIMULATORS, start=1):
        par = chk[name]["parameters"]
        with_kappa = name == "M2"
        prior, rec = sm.bootstrap_prior(
            panel, cs, with_kappa=with_kappa, n_boot=n_boot, block_len=s["block_len"],
            width_se=d4.PRIOR["width_se"], positive=d4.PRIOR["positive"],
            rng=np.random.default_rng([d4.SEEDS["prior_bootstrap"], k]))
        want = np.concatenate([par["alpha"][:N - 1], [par["kappa"]] if with_kappa else [],
                               [par["theta0"], par["temperature"]["T0"]]])
        if not np.allclose(rec["centre"], want, rtol=1e-8, atol=1e-12):
            raise RuntimeError(f"{name}: the prior centre is not the Task 7 checkpoint fit")
        sim = sm.FluidSimulator(
            names=tuple(rec["names"]), rho0=np.asarray(panel.rho_prev[0], dtype=float),
            weights=np.asarray(par["weights"], dtype=float), exogenous=exog,
            slack_c=par["slack_ar"]["intercept"], slack_a=np.asarray(par["slack_ar"]["a"]),
            slack_sigma=par["slack_ar"]["sigma"], T=d4.N_QUARTERS, burn_in=d4.BURN_IN,
            substeps=d4.SUBSTEPS)
        models.append(SimulatorModel(name, prior, sim))
        records[name] = {"prior": rec, "fluidnet": chk[name]["fluidnet"],
                         "rho0": "panel.rho_prev[0] (real rho at 1953Q2)",
                         "slack_ar": par["slack_ar"], "burn_in": d4.BURN_IN,
                         "substeps": d4.SUBSTEPS}
    sizes = bank_sizes(ctx, enlarged)
    m4 = sm.load_abm_bank(sizes["m4_path"])
    n_rows = sizes["rows"] or len(m4["J"])
    n_held = sizes["heldout"] or len(m4["J_heldout"])
    if len(m4["J"]) < n_rows or len(m4["J_heldout"]) < n_held:
        raise RuntimeError(f"the M4 bank has {len(m4['J'])} rows, {n_rows} needed")
    m4 = {**m4, "J": m4["J"][:n_rows], "summaries": m4["summaries"][:n_rows],
          "J_heldout": m4["J_heldout"][:n_held]}
    choice = matched_varx_choice(ctx)
    fit3 = fit_varx(panel, lags=tuple(choice["lags"]), ebic_gamma=choice["ebic_gamma"])
    t0 = time.perf_counter()
    bank3 = sm.build_varx_bank(fit3, panel, exog, n_rows=n_rows, seed=d4.SEEDS["m3_bank"],
                               T=d4.N_QUARTERS, burn_in=d4.BURN_IN, log=log)
    held3 = sm.build_varx_bank(fit3, panel, exog, n_rows=n_held, seed=d4.SEEDS["m3_heldout"],
                               T=d4.N_QUARTERS, burn_in=d4.BURN_IN)
    m3_seconds = time.perf_counter() - t0
    models += [BankModel("M3", bank3["summaries"]), BankModel("M4", m4["summaries"])]
    records["M3"] = {"matched_varx": choice, "full_window_fit": dataclasses.asdict(fit3),
                     "rows": len(bank3["J"]), "heldout": len(held3["J"]),
                     "seed": d4.SEEDS["m3_bank"], "heldout_seed": d4.SEEDS["m3_heldout"],
                     "n_attempts": bank3["n_attempts"], "failed_draws": bank3["failed"],
                     "heldout_failed_draws": held3["failed"],
                     "draw_summary": _draw_summary(bank3["draws"]),
                     "seconds": m3_seconds}
    records["M4"] = {"file": str(sizes["m4_path"].relative_to(ROOT)),
                     "sha256": sha256_file(sizes["m4_path"]), "rows": n_rows,
                     "heldout": n_held}
    records["exogenous"] = exog.to_json()
    log(f"models built in {time.perf_counter() - started:.0f} s (M3 bank {m3_seconds:.0f} s, "
        f"{len(bank3['failed'])} failed draws)")
    return {"models": models, "heldout": {"M3": held3["J"], "M4": m4["J_heldout"]},
            "records": records, "exogenous": exog, "m3_fit": fit3, "m3_bank": bank3,
            "m3_heldout": held3, "m4": m4, "choice": choice}


def _draw_summary(draws: list[dict]) -> dict:
    arr = lambda k: np.array([d[k] for d in draws], dtype=float)
    q = lambda x: np.quantile(x, [0.05, 0.5, 0.95]).tolist()
    return {"p_counts": {str(int(p)): int((arr("p") == p).sum()) for p in sorted(set(arr("p")))},
            "methods": {m: sum(d["method"] == m for d in draws)
                        for m in sorted({d["method"] for d in draws})},
            "n_params_q05_50_95": q(arr("n_params")),
            "spectral_radius_q05_50_95": q(arr("spectral_radius")),
            "max_terms_per_equation_max": int(arr("max_terms_per_equation").max())}


def save_m3_bank(path: pathlib.Path, built: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.npz")
    np.savez_compressed(tmp, J=built["m3_bank"]["J"], summaries=built["m3_bank"]["summaries"],
                        J_heldout=built["m3_heldout"]["J"],
                        draw=np.array([d["draw"] for d in built["m3_bank"]["draws"]]),
                        heldout_draw=np.array([d["draw"] for d in built["m3_heldout"]["draws"]]))
    tmp.replace(path)


# --- Stage 0b -----------------------------------------------------------------------------------

def stage0b_step(ctx: Context, built: dict, *, workers: int, log=print) -> dict:
    """run_stage0b unchanged on (M1, M2, M3, M4), the held-out bank runs as the bank truths."""
    t0 = time.perf_counter()
    section = run_stage0b(built["models"], built["heldout"], quick=ctx.quick, workers=workers,
                          log=log)
    section["stage4"] = {
        "design": "econostockes.discovery.stage4_design", "version": d4.DESIGN_VERSION,
        "model_records": built["records"],
        "bank_rows": {"M3": int(len(built["m3_bank"]["J"])), "M4": int(len(built["m4"]["J"]))},
        "heldout_runs": {k: int(len(v)) for k, v in built["heldout"].items()},
        "null_reasons": {"final_epsilon": "a run that stopped after generation 0 has epsilon "
                                          "inf (no finite value exists): null, listed in "
                                          "non_finite_values"},
        "seconds": time.perf_counter() - t0}
    bad: list[str] = []
    section = jsonable(section, bad)
    section["non_finite_values"] = bad
    return section


def adequate(section: dict) -> bool:
    return all(v["adequate"] for v in section["bank_adequacy"].values())


def write_filled_config(ctx: Context, section: dict, out_path: pathlib.Path) -> dict:
    cfg = fill_stage0b(ctx.cfg, section)
    late = holdout_mentions(cfg)
    if late:
        raise RuntimeError(f"holdout quarters in the config: {late}")
    write_json(out_path, cfg)
    return cfg


# --- Criterion A --------------------------------------------------------------------------------

def _scores(s_obs, pp, *, weights, bandwidth, quantile, shrinkage) -> dict:
    pp = pp[np.isfinite(pp).all(axis=1)]
    out = {"n_draws": int(len(pp))}
    if len(pp) < 10:
        out["reason"] = "fewer than 10 finite predictive draws"
        return out
    mm = mmd_check(s_obs, pp, bandwidth=bandwidth, weights=weights, quantile=quantile)
    out.update(mmd=float(mm.value), envelope=float(mm.envelope), p_value=float(mm.p_value),
               outside=bool(mm.outside), verdict="outside the envelope" if mm.outside else
               "inside the envelope")
    log_w = np.where(ANGLES, 0.0, weights)
    try:
        out["log_score"] = float(gaussian_log_score(s_obs, pp, weights=log_w,
                                                    shrinkage=shrinkage))
    except ValueError as err:
        out["log_score"] = None
        out["log_score_reason"] = str(err)
    return out


def _posterior_summary(res, model) -> dict:
    theta, w = res.posterior(model.name)
    if len(theta) == 0:
        return {"n_particles": 0, "reason": "no particles in the final generation"}
    mean = w @ theta
    sd = np.sqrt(np.maximum(w @ (theta - mean) ** 2, 0.0))
    qs = []
    for j in range(theta.shape[1]):
        order = np.argsort(theta[:, j])
        cw = np.cumsum(w[order])
        qs.append([float(theta[order, j][np.searchsorted(cw, q * cw[-1])])
                   for q in (0.05, 0.5, 0.95)])
    return {"names": list(model.prior.names), "n_particles": int(len(theta)),
            "ess": float(1.0 / np.sum(w**2)), "mean": mean.tolist(), "sd": sd.tolist(),
            "quantiles_5_50_95": qs, "prior_mean": [float(d.mean()) for d in model.prior.dists],
            "prior_sd": [float(d.std()) for d in model.prior.dists]}


def _generation_table(res) -> list[dict]:
    return [{"generation": i, "epsilon": g.epsilon, "acceptance_rate": g.acceptance_rate,
             "n_simulations": g.n_simulations, "n_outside": g.n_outside,
             "n_nonfinite": g.n_nonfinite, "ess": g.ess,
             "model_probabilities": g.model_probabilities, "evidence": g.evidence,
             "bank_hits": g.bank_hits, "n_proposals": g.n_proposals}
            for i, g in enumerate(res.generations)]


def reference_paths(ctx: Context, n: int) -> dict:
    J = np.asarray(ctx.panel.J[:, :N], dtype=float)
    rng = np.random.default_rng(d4.SEEDS["references"])
    single = sm.fit_single_sector(J, d4.SINGLE_SECTOR_LAGS)
    return {"rw": sm.random_walk_paths(J, n, rng),
            "single_sector": sm.single_sector_paths(single, n, len(J), rng, d4.BURN_IN),
            "params": {"rw": {"cov_delta_J": np.cov(np.diff(J, axis=0), rowvar=False).tolist(),
                              "start": "J at 1953Q3; all 246 rows simulated"},
                       "single_sector": single}}


def criterion_a(ctx: Context, built: dict, section: dict, *, log=print) -> dict:
    observed = np.asarray(ctx.panel.J[:, :N], dtype=float)
    weights = np.asarray(section["summary_weights"], dtype=float)
    bandwidth = float(section["mmd_bandwidth"])
    quantile = float(section["mmd_quantile"])
    shrinkage = float(section["log_score_shrinkage"])
    draws = d4.QUICK["predictive_draws"] if ctx.quick else int(section["predictive_draws"])
    settings = dict(section["settings"])
    t0 = time.perf_counter()
    res = abc_smc(built["models"], observed, summary=flow_summaries, weights=weights,
                  rng=np.random.default_rng(d4.SEEDS["compare_abc"]), **settings)
    abc_seconds = time.perf_counter() - t0
    log(f"ABC: {len(res.generations)} generations, stop {res.stop_reason}, "
        f"{abc_seconds:.0f} s")
    s_obs = flow_summaries(observed)
    rng = np.random.default_rng(d4.SEEDS["compare_predictive"])
    kw = dict(weights=weights, bandwidth=bandwidth, quantile=quantile, shrinkage=shrinkage)
    scores, posteriors = {}, {}
    for m in built["models"]:
        try:
            pp = posterior_predictive(res, m, n=draws, rng=rng)
        except ValueError as err:
            scores[m.name] = {"n_draws": 0, "reason": str(err)}
            continue
        scores[m.name] = _scores(s_obs, pp, **kw)
        if isinstance(m, SimulatorModel):
            posteriors[m.name] = _posterior_summary(res, m)
    refs = reference_paths(ctx, draws)
    ref_scores = {k: _scores(s_obs, flow_summaries(refs[k]), **kw) for k in d4.REFERENCES}
    final = res.final
    probs = {k: float(v) for k, v in res.model_probabilities.items()}
    bf = {f"{a}/{b}": res.bayes_factor(a, b) for a, b in BF_PAIRS}
    verdicts = {}
    for m in d4.SIMULATORS:
        sc = scores.get(m, {})
        rows = {}
        for other in d4.BANKS:
            o = scores.get(other, {})
            ok = "mmd" in sc and "mmd" in o
            rows[other] = {
                "lower_mmd": bool(sc["mmd"] < o["mmd"]) if ok else None,
                "higher_log_score": (bool(sc["log_score"] > o["log_score"])
                                     if sc.get("log_score") is not None
                                     and o.get("log_score") is not None else None)}
        inside = (not sc["outside"]) if "outside" in sc else None
        needed = [inside] + [v for r in rows.values() for v in r.values()]
        passes = None if any(v is None for v in needed) else all(needed)
        verdicts[m] = {"inside_envelope": inside, "against": rows, "passes": passes}
    null_checks = {}
    for m in d4.MODELS:
        sc = scores.get(m, {})
        null_checks[m] = {r: {"lower_mmd": (bool(sc["mmd"] < ref_scores[r]["mmd"])
                                            if "mmd" in sc and "mmd" in ref_scores[r] else None),
                              "higher_log_score": (bool(sc["log_score"]
                                                        > ref_scores[r]["log_score"])
                                                   if sc.get("log_score") is not None and
                                                   ref_scores[r].get("log_score") is not None
                                                   else None)}
                          for r in d4.REFERENCES}
    return {
        "model_probabilities": probs, "argmax": max(probs, key=probs.get),
        "bayes_factors": bf, "stop_reason": res.stop_reason,
        "n_generations": len(res.generations), "final_epsilon": float(final.epsilon),
        "final_bank_hits": {k: int(v) for k, v in final.bank_hits.items()},
        "n_simulations": int(res.n_simulations), "generations": _generation_table(res),
        "settings": res.settings, "posteriors": posteriors, "scores": scores,
        "references": ref_scores, "reference_params": refs["params"],
        "rule": "spec §6 Stage 4 Criterion A: M1 / M2 inside the pre-registered envelope, "
                "lower MMD and higher log score than M3 and M4",
        "verdicts": verdicts, "null_checks": null_checks,
        "observed_summary": s_obs.tolist(), "predictive_draws": draws,
        "seconds": time.perf_counter() - t0, "_result": res}


# --- Criterion B --------------------------------------------------------------------------------

def criterion_b(ctx: Context, choice: dict, *, log=print) -> dict:
    s = ctx.settings
    origins = plan(s, quick=False)["origins"]
    n_paths = s["forecast_paths"]
    if ctx.quick:
        origins, n_paths = origins[:d4.QUICK["n_origins"]], d4.QUICK["n_paths"]
    ms = model_settings(s)
    forecasters = {"M1": ladder_forecaster(ctx.specs["M1"], ms, ctx.contenders),
                   "M2": ladder_forecaster(ctx.specs["M2"], ms, ctx.contenders),
                   "M3": varx_forecaster(lags=tuple(choice["lags"]),
                                         ebic_gamma=choice["ebic_gamma"]),
                   "rw": random_walk_forecaster}
    t0 = time.perf_counter()
    sc = rolling_forecasts(ctx.panel, forecasters, origins=origins, exog_p=s["exog_p"],
                           n_paths=n_paths, seed=d4.SEEDS["forecast"],
                           horizons=s["forecast_horizons"], exog_model=s["exog_model"])
    log(f"Criterion B: {len(origins)} origins in {time.perf_counter() - t0:.0f} s")
    hs = [str(h) for h in sc.horizons]
    skill = {tg: {m: {b: {"crps": {h: 1 - sc.crps[tg][m][h] / sc.crps[tg][b][h] for h in hs},
                          "rmse": {h: 1 - sc.rmse[tg][m][h] / sc.rmse[tg][b][h] for h in hs}}
                      for b in ("M3", "rw") if b != m}
                  for m in d4.CRITERION_B_MODELS}
             for tg in sc.rmse}
    dm = {}
    for tg in sc.rmse:
        dm[tg] = {}
        for a, b in PAIRS:
            dm[tg][f"{a}_vs_{b}"] = {}
            for h in sc.horizons:
                row = {}
                for loss in ("crps", "se"):
                    t = sc.compare(a, b, target=tg, horizon=h, loss=loss)
                    row[loss] = {"statistic": t.statistic, "p_value": t.p_value,
                                 "mean_difference": t.mean_difference, "n": t.n}
                dm[tg][f"{a}_vs_{b}"][str(h)] = row
    beats = {}
    for m in d4.SIMULATORS:
        beats[m] = {}
        for b in ("M3", "rw"):
            crps = all(sc.crps["J"][m][h] < sc.crps["J"][b][h] for h in hs)
            rmse = all(sc.rmse["J"][m][h] < sc.rmse["J"][b][h] for h in hs)
            beats[m][b] = {"crps_every_h": crps, "rmse_every_h": rmse, "both": crps and rmse}
        beats[m]["passes"] = all(beats[m][b]["both"] for b in ("M3", "rw"))
    return {"models": list(sc.models), "origins": list(sc.origins), "horizons": sc.horizons,
            "n_paths": sc.n_paths, "exog_p": sc.exog_p, "exog_model": sc.exog_model,
            "seed": sc.seed, "primary_target": sc.primary_target,
            "secondary_targets": list(sc.secondary_targets), "rmse": sc.rmse, "crps": sc.crps,
            "skill": skill, "diebold_mariano": dm, "losses": sc.losses,
            "rule": "spec §6 Stage 4 Criterion B (here on the fit window, the in-sample "
                    "reference): lower J CRPS and RMSE than M3 and the random walk at every "
                    "h in {1, 2, 4, 8} (point estimates, as test 3's strict rule); DM beside",
            "beats": beats, "matched_varx": choice,
            "seconds": time.perf_counter() - t0}


# --- the comparison and the checkpoint ----------------------------------------------------------

def _particles(res, name: str) -> dict:
    theta, w = res.posterior(name)
    return {"theta": theta.tolist(), "weights": w.tolist(),
            "probability": float(res.model_probabilities[name])}


def compare_step(ctx: Context, built: dict, *, out_dir: pathlib.Path, m3_bank_path: pathlib.Path,
                 log=print) -> tuple[dict, dict]:
    started = time.perf_counter()
    sha, dirty = git_state()
    section = ctx.cfg["stage0b"]
    want_rows = section["stage4"]["bank_rows"]
    got_rows = {"M3": int(len(built["m3_bank"]["J"])), "M4": int(len(built["m4"]["J"]))}
    if want_rows != got_rows:
        raise RuntimeError(f"bank rows {got_rows} differ from Stage 0b's {want_rows}")
    for name in d4.SIMULATORS:
        used = section["stage4"]["model_records"][name]["prior"]
        now = jsonable(built["records"][name]["prior"])
        if (used["centre"], used["bootstrap_se"]) != (now["centre"], now["bootstrap_se"]):
            raise RuntimeError(f"{name}: the prior differs from the one Stage 0b used")
    if m3_bank_path.exists():
        with np.load(m3_bank_path) as f:
            if not (np.array_equal(f["J"], built["m3_bank"]["J"])
                    and np.array_equal(f["J_heldout"], built["m3_heldout"]["J"])):
                raise RuntimeError("the rebuilt M3 bank differs from the saved one")
    elif not ctx.quick:
        raise RuntimeError(f"{m3_bank_path} is missing (written by the Stage 0b step)")
    crit_a = criterion_a(ctx, built, section, log=log)
    res = crit_a.pop("_result")
    crit_b = criterion_b(ctx, built["choice"], log=log)
    inputs = {
        "fit_roles": {"path": d4.FIT_ROLES, "sha256": sha256_file(ROOT / d4.FIT_ROLES)},
        "abm_bank": {"path": built["records"]["M4"]["file"],
                     "sha256": built["records"]["M4"]["sha256"]},
        "frozen_config": {"path": _rel(ctx.config_path), "file_sha256":
                          sha256_file(ctx.config_path), "checksum": ctx.cfg["checksum"],
                          "stage0a_checksum": stage0a_checksum(ctx.cfg)},
        "m3_bank": {"path": _rel(m3_bank_path), "sha256": sha256_file(m3_bank_path)
                    if m3_bank_path.exists() else None}}
    s = ctx.settings
    summary_b = {m: crit_b["beats"][m]["passes"] for m in d4.SIMULATORS}
    out = {
        "task": "Stage 4 whole-model comparison on the fit window (Task 9)",
        "mode": "quick" if ctx.quick else "full", "git_sha": sha, "git_dirty": dirty,
        "design": "econostockes.discovery.stage4_design", "design_version": d4.DESIGN_VERSION,
        "first_quarter": FIT_START, "last_quarter": ctx.panel.quarters[-1],
        "n_quarters": len(ctx.panel.quarters), "inputs": inputs,
        "stage0b": {"git_sha": section["git_sha"], "git_dirty": section["git_dirty"],
                    "mode": section["mode"], "bank_adequacy": section["bank_adequacy"],
                    "settings": section["settings"], "mmd_bandwidth": section["mmd_bandwidth"],
                    "first_run_kept": "first_run" in section},
        "models": {
            "M1": {"definition": "Task 7 checkpoint M1 (gated ladder, no rung passed: "
                                 "intercepts, uniform baseline conductance, constant "
                                 "temperature)",
                   "prior": built["records"]["M1"]["prior"]},
            "M2": {"definition": "Task 7 checkpoint M2 (Darcy with kappa rho feedback)",
                   "prior": built["records"]["M2"]["prior"]},
            "M3": {k: v for k, v in built["records"]["M3"].items()
                   if k not in ("full_window_fit",)},
            "M4": built["records"]["M4"]},
        "criterion_a": crit_a,
        "criterion_b": crit_b,
        "summary": {"P(M|y_fit)": crit_a["model_probabilities"],
                    "mmd_verdicts": {m: crit_a["scores"][m].get("verdict")
                                     for m in d4.MODELS},
                    "log_scores": {m: crit_a["scores"][m].get("log_score")
                                   for m in d4.MODELS},
                    "criterion_a_passes": {m: crit_a["verdicts"][m]["passes"]
                                           for m in d4.SIMULATORS},
                    "criterion_b_passes_fit_window": summary_b},
        "owner_notes": d4.OWNER_NOTES,
        "alpha_note": d4.ATTRIBUTE_ALPHA,
        "seconds": {"total": time.perf_counter() - started,
                    "criterion_a": crit_a["seconds"], "criterion_b": crit_b["seconds"]},
    }
    bad: list[str] = []
    out = jsonable(out, bad)
    out["non_finite_values"] = bad
    out["null_reasons"] = {
        "bayes_factors": "null when both model probabilities are 0 (no factor exists); a "
                         "factor against a model with probability 0 is infinite and written "
                         "as null too (listed in non_finite_values)",
        "scores": "a score is null when the posterior predictive has fewer than 10 finite "
                  "draws or the Gaussian covariance is singular (reason beside it)",
        "verdicts": "null when a score it needs is null",
        "epsilon": "generation 0 is rejection ABC from the prior at epsilon = inf (no finite "
                   "value exists); written as null and listed in non_finite_values"}
    chk = {
        "task": "Stage 4 checkpoint for Task 10 (the holdout is scored only after the owner is "
                "asked)", "mode": out["mode"], "git_sha": sha, "git_dirty": dirty,
        "design_version": d4.DESIGN_VERSION, "first_quarter": FIT_START,
        "last_quarter": ctx.panel.quarters[-1], "inputs": inputs, "seeds": d4.SEEDS,
        "stage0b": {k: section[k] for k in ("summary_weights", "mmd_bandwidth", "settings",
                                            "mmd_quantile", "log_score_shrinkage",
                                            "predictive_draws", "git_sha")},
        "summary_function": "econostockes.discovery.summaries.flow_summaries (lags 1, 2, 4)",
        "models": {
            "M1": {"spec": dataclasses.asdict(ctx.specs["M1"]),
                   "fit_window_parameters": ctx.fit_roles["checkpoint"]["M1"]["parameters"],
                   "fluidnet": built["records"]["M1"]["fluidnet"],
                   "simulator": {k: built["records"]["M1"][k] for k in
                                 ("rho0", "slack_ar", "burn_in", "substeps")},
                   "prior": built["records"]["M1"]["prior"],
                   "abc_posterior": _particles(res, "M1")},
            "M2": {"spec": dataclasses.asdict(ctx.specs["M2"]),
                   "fit_window_parameters": ctx.fit_roles["checkpoint"]["M2"]["parameters"],
                   "fluidnet": built["records"]["M2"]["fluidnet"],
                   "simulator": {k: built["records"]["M2"][k] for k in
                                 ("rho0", "slack_ar", "burn_in", "substeps")},
                   "prior": built["records"]["M2"]["prior"],
                   "abc_posterior": _particles(res, "M2")},
            "M3": {**built["records"]["M3"], "bank_file": _rel(m3_bank_path),
                   "simulation": "stage4_models.build_varx_bank (residual bootstrap draw, "
                                 "then varx_simulate)"},
            "M4": built["records"]["M4"],
            "rw": crit_a["reference_params"]["rw"],
            "single_sector": crit_a["reference_params"]["single_sector"]},
        "exogenous": built["records"]["exogenous"],
        "criterion_b": {"origins_rule": "frozen VARX CV origins (run_fit.plan)",
                        "n_paths": crit_b["n_paths"], "seed": d4.SEEDS["forecast"],
                        "horizons": crit_b["horizons"], "exog_p": s["exog_p"],
                        "exog_model": s["exog_model"],
                        "forecasters": {"M1": "fit_models.ladder_forecaster(spec M1)",
                                        "M2": "fit_models.ladder_forecaster(spec M2)",
                                        "M3": "varx.varx_forecaster(lags, ebic_gamma) of "
                                              "models.M3.matched_varx",
                                        "rw": "nulls.random_walk_forecaster"},
                        "settings": dataclasses.asdict(model_settings(s))},
        "owner_notes": d4.OWNER_NOTES,
    }
    bad_c: list[str] = []
    chk = jsonable(chk, bad_c)
    chk["non_finite_values"] = bad_c
    for name, obj in (("stage4_abc_fit.json", out), ("stage4_checkpoint.json", chk)):
        late = holdout_mentions(obj)
        if late:
            raise RuntimeError(f"holdout quarters in {name}: {late}")
        canonical_json(obj)
    write_json(out_dir / "stage4_abc_fit.json", out)
    write_json(out_dir / "stage4_checkpoint.json", chk)
    log(f"done in {out['seconds']['total']:.0f} s -> {out_dir}")
    return out, chk


# --- the pilot ----------------------------------------------------------------------------------

def pilot(ctx: Context, built: dict, *, workers: int, log=print) -> dict:
    """Times one batch of simulations, one ABC world per truth and one forecast origin, and
    extrapolates Stage 0b and the real comparison (pilot seeds, not Stage 0b's)."""
    out = {"git_sha": git_state()[0], "git_dirty": git_state()[1], "workers": workers}
    rng = np.random.default_rng(d4.SEEDS["pilot"])
    batch = {}
    for m in built["models"]:
        if isinstance(m, SimulatorModel):
            theta = m.prior.sample(400, rng)
            t0 = time.perf_counter()
            for _ in range(3):
                flow_summaries(m.simulate(theta, rng))
            batch[m.name] = (time.perf_counter() - t0) / 3
    out["seconds_per_400_simulations"] = batch
    out["m3_bank_seconds"] = built["records"]["M3"]["seconds"]
    t0 = time.perf_counter()
    calib = calibration(built["models"], per_model=s0.PILOT_PER_MODEL, seed=d4.SEEDS["pilot"],
                        mmd_quantile=s0.MMD_QUANTILE, shrinkage=s0.LOG_SCORE_SHRINKAGE)
    out["calibration_seconds"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    res = study(built["models"], seeds_per_truth=1,
                seed_bases=(d4.SEEDS["pilot"] + 1, d4.SEEDS["pilot"] + 2, d4.SEEDS["pilot"] + 3),
                settings=dict(s0.STAGE0B_ABC), calib=calib, draws=s0.PREDICTIVE_DRAWS,
                heldout=built["heldout"], workers=workers, log=log)
    wall = time.perf_counter() - t0
    runs = res["runs"]
    out["worlds"] = [{"truth": r["truth"], "seconds": r["seconds"],
                      "n_generations": r["n_generations"], "n_simulations": r["n_simulations"],
                      "stop_reason": r["stop_reason"]} for r in runs]
    out["worlds_wall_seconds"] = wall
    n_runs = len(d4.MODELS) * s0.STAGE0B_SEEDS_PER_TRUTH
    per_run = np.mean([r["seconds"] for r in runs])
    out["stage0b_extrapolated_hours"] = (out["calibration_seconds"] + 2 * out["m3_bank_seconds"]
                                         + n_runs * per_run / max(workers, 1) * 1.1) / 3600
    t0 = time.perf_counter()
    b = criterion_b(dataclasses.replace(ctx, quick=True), built["choice"], log=log)
    one_origin = (time.perf_counter() - t0) / len(b["origins"]) * \
        (ctx.settings["forecast_paths"] / d4.QUICK["n_paths"])
    n_origins = len(plan(ctx.settings, quick=False)["origins"])
    out["criterion_b_seconds_per_origin_at_full_paths_upper"] = one_origin
    out["compare_extrapolated_hours"] = (max(r["seconds"] for r in runs)
                                         + n_origins * one_origin + out["m3_bank_seconds"]) / 3600
    out["note"] = ("Stage 0b: calibration + M3 bank (built twice: 0b and compare) + 32 worlds / "
                   "workers x mean world time x 1.1; compare: the slowest pilot world + 39 "
                   "origins (one origin's time scaled to the full paths, an upper bound)")
    return jsonable(out)

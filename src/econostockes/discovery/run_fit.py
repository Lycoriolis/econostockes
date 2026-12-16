"""Task 7: real-data role discovery on the fit window 1953Q3-2014Q4 (design §6 Stages 1-3).

`run_fit` reads the frozen Stage 0 config (refusing it on a checksum mismatch), fits the flux
ladder and the temperature slot on the real panel (Stages 1+2), runs the four-test gate on
every slot contender and flux-rung term with graded evidence (Stage 3, `fit_gate`), the
Dirichlet-energy null and the spectral check, labels every term (`fit_gate.term_verdict`),
and writes fit_roles.json with the Task 9 checkpoint (`fit_models`). What is run and how is
pre-registered in `fit_design`. The holdout is never loaded (allow_holdout=False).
"""

import json
import math
import pathlib
import time

import numpy as np

from econostockes.discovery import fit_design as fd
from econostockes.discovery import fit_gate as gate
from econostockes.discovery.contenders import build_contender_tensors
from econostockes.discovery.fit import fit_rung1, fit_rung2, fit_rung3, fit_rung4, fit_temperature
from econostockes.discovery.fit import identify_roles
from econostockes.discovery.fit_core import assemble
from econostockes.discovery.fit_checkpoint import checkpoint
from econostockes.discovery.fit_models import (
    N,
    P_PERP,
    ModelSpec,
    Settings,
    fit_ladder,
    ladder_forecaster,
)
from econostockes.discovery.forecast import diebold_mariano
from econostockes.discovery.nulls import random_walk_forecaster
from econostockes.discovery.panel import ERAS, FIT_END, FIT_START, load_discovery_panel
from econostockes.discovery.spectral import (
    fit_dmdc,
    spectral_reference,
    spectral_report,
    surrogate_operator_test,
)
from econostockes.discovery.stage0_config import (
    ROOT,
    canonical_json,
    git_state,
    holdout_mentions,
    jsonable,
    stage0a_checksum,
    verify_checksum,
    write_json,
)
from econostockes.discovery.varx import fit_varx, varx_forecaster

CONFIG_PATH = ROOT / fd.FROZEN_CONFIG


# --- the frozen config --------------------------------------------------------------------------

def load_frozen(path: pathlib.Path = CONFIG_PATH, *, pinned: str = fd.FROZEN_CHECKSUM) -> dict:
    """The frozen Stage 0 config, refused unless its checksum verifies and its Stage 0a part is
    the pinned one (a config whose Stage 0b section was filled later, Task 9, keeps its Stage 0a
    part byte for byte: `stage0_config.stage0a_checksum`)."""
    cfg = json.loads(pathlib.Path(path).read_text())
    if not verify_checksum(cfg):
        raise RuntimeError(f"{path}: checksum mismatch (the file was changed after freezing); "
                           "refusing to run")
    try:
        got = stage0a_checksum(cfg)
    except RuntimeError as err:
        got = f"(none: {err})"
    if got != pinned:
        raise RuntimeError(f"{path}: checksum {got} is not the frozen config {pinned}; "
                           "refusing to run")
    if cfg.get("config_version") != fd.FROZEN_CONFIG_VERSION:
        raise RuntimeError(f"config version {cfg.get('config_version')} is not "
                           f"{fd.FROZEN_CONFIG_VERSION}")
    th = cfg["thresholds"]
    if th["not_calibrated"] or cfg["non_finite_values"] or cfg["go_no_go"]["verdict"] != "go":
        raise RuntimeError("the frozen config is not a complete go config")
    return cfg


def frozen_settings(cfg: dict) -> dict:
    """Every value the run uses, read from the config (nothing set here)."""
    th = cfg["thresholds"]
    keys = ("inclusion_threshold", "winner_share", "min_gain", "n_bags", "block_len",
            "n_surrogates", "surrogate_quantile", "detrend", "era_t_threshold", "l1_phi", "l1_c",
            "l1_T", "rung2_folds", "mem_taus", "rung3_alpha", "rung4_alpha", "tau_max",
            "varx_lags", "varx_ebic_gamma", "exog_model", "exog_p", "forecast_horizons",
            "forecast_paths", "dmdc_delays", "dmdc_rank", "iaaft_max_iter",
            "snr_floor_effect_size")
    out = {k: th[k] for k in keys}
    out["eras"] = [list(e) for e in cfg["eras"]]
    out["varx_origins"] = list(cfg["cv"]["varx"]["origins"])
    out["varx_origin_step"] = int(cfg["cv"]["varx"]["origin_step"])
    out["n_varx_origins"] = int(cfg["cv"]["varx"]["n_origins"])
    return out


def check_standardisation(contenders, cfg: dict) -> None:
    """The contenders' standardisation must be the frozen one."""
    frozen = cfg["standardisation"]
    for k in contenders:
        for got, want in ((contenders.stats.means[k], frozen["means"][k]),
                          (contenders.stats.stds[k], frozen["stds"][k])):
            if not math.isclose(got, want, rel_tol=1e-12, abs_tol=1e-15):
                raise RuntimeError(f"standardisation of {k} differs from the frozen config")
        if contenders.first_valid[k] != frozen["first_valid"][k]:
            raise RuntimeError(f"first valid quarter of {k} differs from the frozen config")


def stage0_power(cfg: dict) -> dict:
    """Stage 0 power per term at the frozen setting (fit_design, verdicts)."""
    s0 = cfg["stage0a"]
    th = cfg["thresholds"]
    snr = str(th["snr_floor_effect_size"])
    thr = str(th["inclusion_threshold"])
    out = {}
    rung1 = s0["rung1"]["by_snr"][snr]
    for k in fd.PHI_NAMES + fd.C_NAMES:
        if k in fd.STAGE0_PLANTED:
            out[k] = {"power": rung1["selection_rate"][thr][k],
                      "count": rung1["selection_ci95"][thr][k],
                      "setting": f"SNR {snr}, inclusion threshold {thr}",
                      "source": f"stage0a.rung1.by_snr.{snr}.selection_rate.{thr}"}
        else:
            out[k] = {"power": None, "setting": None,
                      "source": "a Stage 0 null contender (never planted): power not measured"}
    out["rung1"] = {"power": max(out[k]["power"] for k in fd.STAGE0_PLANTED),
                    "setting": f"SNR {snr}, inclusion threshold {thr}",
                    "source": "largest selection rate of a planted rung-1 contender (a lower "
                              "bound of finding at least one)"}
    hot = s0["temperature"]["by_hot"]["0.8"]
    for k in fd.T_NAMES:
        if k == fd.STAGE0_PLANTED_T:
            out[k] = {"power": hot["selection_rate"][k], "count": hot["selection_ci95"][k],
                      "setting": f"SNR {s0['temperature']['snr']} (the only temperature setting "
                                 f"measured), hot 0.8, inclusion threshold {thr}",
                      "source": "stage0a.temperature.by_hot.0.8.selection_rate"}
        else:
            out[k] = {"power": None, "setting": None,
                      "source": "a Stage 0 null temperature contender: power not measured"}
    ev = s0["rung2"]["evaluation"]
    out["memory"] = {"power": ev["memory"][snr]["strain_selected_rate"],
                     "count": ev["memory"][snr]["ci95"]["strain_selected"],
                     "setting": f"SNR {snr}, planted memory 0.5, inclusion threshold {thr}",
                     "source": f"stage0a.rung2.evaluation.memory.{snr}.strain_selected_rate",
                     "by_snr": {s: ev["memory"][s]["strain_selected_rate"] for s in ev["memory"]}}
    out["circulation"] = {
        "power": ev["circulation"][snr]["circulation_selected_rate"],
        "count": ev["circulation"][snr]["ci95"]["circulation_selected"],
        "setting": f"SNR {snr}, planted circulation 0.5, min_gain {th['min_gain']:.4g}",
        "source": f"stage0a.rung2.evaluation.circulation.{snr}.circulation_selected_rate",
        "by_snr": {s: ev["circulation"][s]["circulation_selected_rate"]
                   for s in ev["circulation"]}}
    floor = s0["rung3_tau_floor"]
    tau_min = floor["tau_min"][snr]
    out["inertia"] = {
        "power": None if tau_min is None else floor["table"][snr][str(tau_min)]["detection_rate"],
        "count": None if tau_min is None else floor["table"][snr][str(tau_min)]["ci95"],
        "setting": f"SNR {snr}, tau >= tau_min = {tau_min} quarters (inertia below it not "
                   f"testable), alpha {th['rung3_alpha']}",
        "tau_min": tau_min, "source": f"stage0a.rung3_tau_floor.table.{snr}"}
    for law in ("forchheimer", "carreau"):
        out[law] = {"power": None, "setting": None,
                    "source": "rung 4 was not in the Stage 0 power sweeps: power not measured"}
    return out


CAVEATS = {
    "circulation": "Stage 0: synthetic false circulation 4/20 in memory worlds (selection by "
                   "held-out gain over rung 1 alone, so an omitted memory inflow with non-zero "
                   "node means can pass as circulation: a design confound of fit_rung2).",
    "inertia": "Stage 0: synthetic false inertia 3/20 [0.03, 0.38] (4/20 at SNR 0.25); "
               "tau_min is censored at the first positive grid tau (0.25) for SNR >= 0.5.",
    "inv_spread": "Stage 0 measured no null with inv_spread's own time profile; the reviewer's "
                  "probe reached an unplanted inclusion of 0.56 (SNR 0.25). Read the real "
                  "inclusion value, not only the verdict.",
    "exog_p": "The frozen exogenous order p = 1 is fragile to the sample start (Stage 0 "
              "round 3); it sets the shared S, g, spread forecasts of test 3 and every AR "
              "forecast of contenders.",
    "power_is_test1": "Stage 0 measured the power of test 1 only (selection / detection); "
                      "tests 2, 3 and 4 have no measured power, so their failures give "
                      "'fails gate', never 'absent' (R41).",
    "inertia_statistic": "The inertia test-2 statistic (common-factor LR) is not monotone in "
                         "Darcy-driven inertia: it rises when the support is phase-randomised "
                         "(review M2).",
    "sign_constrained_eras": "The sign-constrained era reading (theta, gamma, tau, Forchheimer "
                             "beta > 0, Carreau ratio > 1) has little power at a boundary: a "
                             "non-linear fit that lowers the SSE at all shows a positive value, "
                             "so Carreau's era pass is weak evidence (review M3).",
    "rung1_power": "Rung 1's Stage 0 power is the largest planted selection rate, inv_spread's "
                   "1.0, the contender with no null of its own time profile (review M4).",
    "dynamic_bags": "Bags of rungs 3 and 4 treat block joins as consecutive quarters (about 12 "
                    "spurious jumps per bag), biasing tau (review M7).",
    "test3_baseline": "Test 3 uses the matched-complexity VARX (R42, owner decision 'Matched "
                      "size', made after the first run's result: post hoc); the frozen "
                      "CV-best VARX, tuned on the same 39 origins, is kept beside as "
                      "test3_varx_cvbest.",
}


# --- plan ---------------------------------------------------------------------------------------

def plan(settings: dict, quick: bool) -> dict:
    origins = []
    q = settings["varx_origins"][0]
    from econostockes.discovery.panel import quarter_index, quarter_label

    i, last = quarter_index(q), quarter_index(settings["varx_origins"][1])
    while i <= last:
        origins.append(quarter_label(i))
        i += settings["varx_origin_step"]
    if len(origins) != settings["n_varx_origins"]:
        raise RuntimeError("the forecast origins do not reproduce the frozen VARX CV origins")
    if quick:
        Q = fd.QUICK
        return {"n_bags": Q["n_bags"], "n_surrogates": Q["n_surrogates"],
                "rung4_surrogates": Q["rung4_surrogates"], "rung4_bags": Q["rung4_bags"],
                "rung4_eras": Q["rung4_eras"], "rung4_forecast": Q["rung4_forecast"],
                "origins": origins[:Q["n_origins"]], "n_paths": Q["n_paths"]}
    return {"n_bags": settings["n_bags"], "n_surrogates": settings["n_surrogates"],
            "rung4_surrogates": settings["n_surrogates"], "rung4_bags": settings["n_bags"],
            "rung4_eras": True, "rung4_forecast": True, "origins": origins,
            "n_paths": settings["forecast_paths"]}


def model_settings(settings: dict) -> Settings:
    return Settings(l1_phi=settings["l1_phi"], l1_c=settings["l1_c"], l1_T=settings["l1_T"],
                    mem_taus=tuple(settings["mem_taus"]), tau_max=settings["tau_max"],
                    exog_p=settings["exog_p"])


def forecast_specs(rung4: bool) -> dict:
    phi, c = fd.PHI_NAMES, fd.C_NAMES
    specs = {
        "rung1": ModelSpec("rung1", phi, c),
        "rung1_heat": ModelSpec("rung1_heat", phi, c, heat=fd.T_NAMES),
        "rung2_circulation": ModelSpec("rung2_circulation", phi, c, refit=True, circulation=True),
        "rung2_memory": ModelSpec("rung2_memory", phi, c, refit=True, memory=True),
        "rung3_inertia": ModelSpec("rung3_inertia", phi, c, refit=True, inertia=True)}
    if rung4:
        specs["rung4_forchheimer"] = ModelSpec("rung4_forchheimer", phi, c, refit=True,
                                               drag="forchheimer")
        specs["rung4_carreau"] = ModelSpec("rung4_carreau", phi, c, refit=True, drag="carreau")
    for k in phi + c:
        specs[f"rung1_without_{k}"] = ModelSpec(f"rung1_without_{k}",
                                                tuple(x for x in phi if x != k),
                                                tuple(x for x in c if x != k))
    return specs


# --- the worker side ----------------------------------------------------------------------------

_CTX = None


def init_worker(ctx) -> None:
    global _CTX
    _CTX = ctx


def build_forecasters(ctx) -> dict:
    fc = ctx.forecast
    out = {"varx": varx_forecaster(lags=tuple(fc["varx_lags"]), ebic_gamma=fc["ebic_gamma"]),
           "rw": random_walk_forecaster}
    for name, (lags, gamma) in fc.get("matched_varx", {}).items():
        out[name] = varx_forecaster(lags=tuple(lags), ebic_gamma=gamma)
    for name, spec in fc["specs"].items():
        out[name] = ladder_forecaster(spec, fc["settings"], ctx.contenders)
    return out


def run_unit(task):
    """Dispatch one unit of work to fit_gate (picklable: a tuple)."""
    kind = task[0]
    t0 = time.perf_counter()
    ctx = _CTX
    if kind == "surrogate":
        out = gate.surrogate_unit(ctx, task[1:])
    elif kind == "bag":
        fn = {"circulation": gate.circulation_bag, "rung3": gate.rung3_bag,
              "rung4": gate.rung4_bag}[task[1]]
        out = fn(ctx, task[2])
    elif kind == "era":
        out = gate.era_unit(ctx, task[1:])
    elif kind == "origin":
        if "forecasters" not in ctx.forecast:
            ctx.forecast["forecasters"] = build_forecasters(ctx)
        out = gate.origin_unit(ctx, task[1])
    else:
        raise ValueError(kind)
    return {"task": list(task), "seconds": time.perf_counter() - t0, "out": out}


def run_pool(tasks, workers: int, ctx, log) -> list:
    from concurrent.futures import ProcessPoolExecutor

    started = time.perf_counter()
    step = max(1, len(tasks) // 20)
    out = []
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, initializer=init_worker,
                                 initargs=(ctx,)) as pool:
            for i, res in enumerate(pool.map(run_unit, tasks)):
                out.append(res)
                if (i + 1) % step == 0 or i + 1 == len(tasks):
                    log(f"  {i + 1}/{len(tasks)} units ({time.perf_counter() - started:.0f} s)")
    else:
        init_worker(ctx)
        for i, task in enumerate(tasks):
            out.append(run_unit(task))
            if (i + 1) % step == 0 or i + 1 == len(tasks):
                log(f"  {i + 1}/{len(tasks)} units ({time.perf_counter() - started:.0f} s)")
    return out


# --- Stages 1+2 ---------------------------------------------------------------------------------

def stages_1_2(panel, cs, s: dict, n_bags: int, log) -> dict:
    thr, share = s["inclusion_threshold"], s["winner_share"]
    log("rung 1")
    rung1 = fit_rung1(panel, cs, l1_phi=s["l1_phi"], l1_c=s["l1_c"], n_bags=n_bags,
                      block_len=s["block_len"], rng=np.random.default_rng(fd.SEEDS["rung1"]),
                      phi_names=list(fd.PHI_NAMES), c_names=list(fd.C_NAMES))
    heat = fit_temperature(panel, cs, rung1, l1_T=s["l1_T"], n_bags=n_bags,
                           block_len=s["block_len"],
                           rng=np.random.default_rng(fd.SEEDS["temperature"]),
                           t_names=list(fd.T_NAMES))
    roles0 = identify_roles([rung1, heat], thr, winner_share=share, variables=fd.VARIABLES)
    sup_phi = tuple(k for k in fd.PHI_NAMES if roles0["contenders"][k]["verdict"] == "identified")
    sup_c = tuple(k for k in fd.C_NAMES if roles0["contenders"][k]["verdict"] == "identified")
    log("rung 2")
    rung2 = fit_rung2(panel, cs, n_folds=s["rung2_folds"], min_gain=s["min_gain"],
                      n_bags=n_bags, block_len=s["block_len"],
                      rng=np.random.default_rng(fd.SEEDS["rung2"]), phi_names=list(sup_phi),
                      c_names=list(sup_c), mem_taus=tuple(s["mem_taus"]))
    log("rung 3")
    rung3 = fit_rung3(panel, cs, alpha=s["rung3_alpha"], phi_names=list(sup_phi),
                      c_names=list(sup_c), tau_max=s["tau_max"])
    log("rung 4")
    rung4 = fit_rung4(panel, cs, alpha=s["rung4_alpha"], phi_names=list(sup_phi),
                      c_names=list(sup_c))
    roles = identify_roles([rung1, heat, rung2], thr, winner_share=share,
                           variables=fd.VARIABLES)
    return {"rung1": rung1, "heat": heat, "rung2": rung2, "rung3": rung3, "rung4": rung4,
            "roles": roles, "support_phi": sup_phi, "support_c": sup_c}


# --- assembling the tests -----------------------------------------------------------------------

def _tasks(ctx, p: dict, s: dict) -> list:
    tasks = []
    n4, n = p["rung4_surrogates"], p["n_surrogates"]
    if gate.block_names("rung4", ctx):
        tasks += [("surrogate", "rung4", fam, i) for fam in ("iaaft", "shuffle")
                  for i in range(n4)]
    tasks += [("bag", "rung4", b) for b in range(p["rung4_bags"])]
    if p["rung4_eras"]:
        tasks += [("era", "rung4", e) for e in range(len(s["eras"]))]
    tasks += [("origin", o) for o in p["origins"]]
    for rung in ("rung3", "rung2", "heat", "rung1"):
        if gate.block_names(rung, ctx):
            tasks += [("surrogate", rung, fam, i) for fam in ("phase", "shuffle")
                      for i in range(n)]
    tasks += [("bag", "rung3", b) for b in range(p["n_bags"])]
    tasks += [("bag", "circulation", b) for b in range(p["n_bags"])]
    tasks += [("era", rung, e) for rung in ("rung1", "rung2", "rung3", "circulation_t")
              for e in range(len(s["eras"]))]
    return tasks


def forecast_scores(origin_results: list, models: list, horizons: list,
                    baselines=fd.BASELINES) -> dict:
    """RMSE / CRPS per target, model and h over the origins, and DM tests against baselines."""
    by_origin = sorted(origin_results, key=lambda r: r["origin"])
    targets = ("J", "rho", "J_perp")
    loss = lambda m, tg, h, kind: [r["losses"][m][tg][str(h)][kind] for r in by_origin]
    rmse = {tg: {m: {str(h): float(np.sqrt(np.mean(loss(m, tg, h, "se")))) for h in horizons}
                 for m in models} for tg in targets}
    crps = {tg: {m: {str(h): float(np.mean(loss(m, tg, h, "crps"))) for h in horizons}
                 for m in models} for tg in targets}
    dm = {}
    for m in models:
        dm[m] = {}
        for base in baselines:
            if m == base:
                continue
            dm[m][base] = {}
            for h in horizons:
                entry = {}
                for kind in ("crps", "se"):
                    if len(by_origin) < 3:
                        entry[kind] = None
                        continue
                    t = diebold_mariano(loss(m, "J", h, kind), loss(base, "J", h, kind),
                                        horizon=h)
                    entry[kind] = {"statistic": t.statistic, "p_value": t.p_value,
                                   "mean_difference": t.mean_difference, "n": t.n}
                dm[m][base][str(h)] = entry
    return {"origins": [r["origin"] for r in by_origin], "horizons": list(horizons),
            "models": list(models), "primary_target": "J", "rmse": rmse, "crps": crps, "dm": dm}


def _collect(results: list) -> dict:
    out = {"surrogate": {}, "bag": {}, "era": {}, "origin": [], "seconds": {}}
    for r in results:
        task, res = r["task"], r["out"]
        kind = task[0]
        key = kind if kind == "origin" else f"{kind}:{task[1]}"
        out["seconds"][key] = out["seconds"].get(key, 0.0) + r["seconds"]
        if kind == "surrogate":
            out["surrogate"].setdefault(task[1], {}).setdefault(task[2], []).append(res)
        elif kind == "bag":
            out["bag"].setdefault(task[1], []).append(res)
        elif kind == "era":
            out["era"].setdefault(task[1], {})[task[2]] = res
        else:
            out["origin"].append(res)
    return out


def test2(rung: str, key: str, data: dict | None, sur: dict, q: float,
          contender: str | None = None) -> dict:
    """Beats the q-quantile of both surrogate families on statistic `key` (of `contender`)."""
    if data is None:
        return {"passed": None, "reason": "the rung has no contender to randomise (empty "
                                          "support)"}
    fams = sur.get(rung, {})
    if not fams:
        return {"passed": None, "reason": "no surrogates were run"}
    value = (lambda d: d[key]) if contender is None else (lambda d: d[key][contender])
    tests = {}
    for fam, runs in fams.items():
        gate.check_same_samples(data, runs)
        tests[fam] = gate.surrogate_test(value(data), [value(r) for r in runs], q)
    return {"passed": all(t["beats"] for t in tests.values()), "sample": data["sample"],
            "statistic": key if contender is None else f"{key} of {contender}",
            "families": tests}


def _evidence(ev) -> dict:
    return {"coefficient": ev.coefficient, "effect": ev.effect, "inclusion": ev.inclusion,
            "era_coefficients": list(ev.era_coefficients), "era_t": list(ev.era_t),
            "era_effects": list(ev.era_effects),
            "bag_coefficient_quantiles": [float(x) for x in
                                          np.quantile(ev.bag_coefficients, [0.05, 0.5, 0.95])]}


def drop_one(scores: dict, k: str) -> dict | None:
    name = f"rung1_without_{k}"
    if name not in scores["crps"]["J"]:
        return None
    return {str(h): {"crps_without": scores["crps"]["J"][name][str(h)],
                     "crps_with": scores["crps"]["J"]["rung1"][str(h)],
                     "contribution": scores["crps"]["J"][name][str(h)]
                     - scores["crps"]["J"]["rung1"][str(h)]}
            for h in scores["horizons"]}


def build_terms(st: dict, data_stats: dict, col: dict, scores: dict | None, s: dict,
                power: dict, quick: bool) -> dict:
    thr, q, tthr = s["inclusion_threshold"], s["surrogate_quantile"], s["era_t_threshold"]
    roles = st["roles"]["contenders"]
    sur = col["surrogate"]
    terms = {}

    def f3(model):
        if scores is None:
            return {"passed": None, "reason": "no forecasts"}
        return gate.forecast_test(scores, model) if model in scores["crps"]["J"] else \
            {"passed": None, "model": model, "reason": "not run in quick mode" if quick
             else "model not forecast"}

    def finish(name, tests, extra):
        tests["test4"].setdefault("passed", tests["test4"].get("gate"))
        verdict = gate.term_verdict(tests, power[name])
        strict = gate.term_verdict(tests, power[name], era_key="strict")
        terms[name] = {"verdict": verdict, "verdict_strict": strict, "tests": tests,
                       "stage0_power": power[name], **extra}

    for k in fd.PHI_NAMES + fd.C_NAMES:
        ev = st["rung1"].contenders[k]
        slot = "phi" if k in fd.PHI_NAMES else "c"
        tests = {"test1": gate.inclusion_test(ev.inclusion, thr, roles[k]["verdict"]),
                 "test2": test2("rung1", "effect", data_stats["rung1"], sur, q, k),
                 "test3": f3("rung1"),
                 "test4": gate.era_sign_gate(ev.era_coefficients, ev.era_t, tthr,
                                             signed=slot == "phi")}
        extra = {"slot": slot, "evidence": _evidence(ev),
                 "forecast_contribution": None if scores is None else drop_one(scores, k),
                 "per_era_penalised": {e: {"inclusion": col["era"].get("rung1", {}).get(e, {})
                                           .get("inclusion", {}).get(k),
                                           "coefficient": col["era"].get("rung1", {}).get(e, {})
                                           .get("coefficient", {}).get(k)}
                                       for e in range(len(s["eras"]))}}
        if k == "net_fin_worth_gdp":
            extra["kappa"] = st["rung1"].kappa
        if k == fd.SPREAD_NAME:
            extra["caveats"] = [CAVEATS["inv_spread"]]
            extra["real_inclusion"] = ev.inclusion
        finish(k, tests, extra)

    for k in fd.T_NAMES:
        ev = st["heat"].contenders[k]
        tests = {"test1": gate.inclusion_test(ev.inclusion, thr, roles[k]["verdict"]),
                 "test2": test2("heat", "effect", data_stats["heat"], sur, q, k),
                 "test3": f3("rung1_heat"),
                 "test4": gate.era_sign_gate(ev.era_coefficients, ev.era_t, tthr, signed=False)}
        finish(k, tests, {"slot": "T", "evidence": _evidence(ev)})

    # rung 1 as a term
    bags = np.array([[ev.bag_coefficients[b] for ev in st["rung1"].contenders.values()]
                     for b in range(len(next(iter(st["rung1"].contenders.values()))
                                        .bag_coefficients))])
    era1 = col["era"].get("rung1", {})
    present = [float(any(v >= thr for v in era1[e]["inclusion"].values()))
               if e in era1 else None for e in range(len(s["eras"]))]
    tests = {"test1": gate.inclusion_test(float(np.mean((bags != 0).any(axis=1))), thr, None),
             "test2": test2("rung1", "r2", data_stats["rung1"], sur, q),
             "test3": f3("rung1"),
             "test4": gate.era_sign_gate(present, [None] * 3, tthr, signed=False)}
    finish("rung1", tests, {"evidence": {"r2": st["rung1"].r2, "kappa": st["rung1"].kappa,
                                         "baseline_conductance": st["rung1"].baseline,
                                         "alpha": st["rung1"].alpha,
                                         "flux_scale": st["rung1"].flux_scale}})

    # rung 2: circulation and memory
    r2 = st["rung2"]
    circ_bags = col["bag"].get("circulation", [])
    full_r = np.asarray(r2.variants["circulation"].circulation_inflow)
    unit = full_r / np.linalg.norm(full_r) if np.linalg.norm(full_r) > 0 else full_r
    ct = col["era"].get("circulation_t", {})
    proj, proj_t = [], []
    for e in range(len(s["eras"])):
        if e not in ct:
            proj.append(None)
            proj_t.append(None)
            continue
        val = float(np.asarray(ct[e]["inflow"]) @ unit)
        proj.append(val)
        proj_t.append(gate.t_like(val, [np.asarray(d) @ unit for d in ct[e]["draws"]]))
    tests = {"test1": gate.inclusion_test(float(np.mean([b["selected"] for b in circ_bags]))
                                          if circ_bags else None, thr, None),
             "test2": test2("rung2", "circulation", data_stats["rung2"], sur, q),
             "test3": f3("rung2_circulation"),
             "test4": gate.era_sign_gate(proj, proj_t, tthr, signed=True)}
    finish("circulation", tests, {
        "evidence": {"heldout_gain": r2.variants["circulation"].heldout_gain,
                     "fold_gains": r2.variants["circulation"].fold_gains,
                     "selected_by_kfold": r2.circulation_selected,
                     "circulation_inflow": r2.variants["circulation"].circulation_inflow,
                     "era_projection_on_full_inflow": proj, "era_projection_t": proj_t,
                     "bag_gains": [b["gain"] for b in circ_bags]},
        "caveats": [CAVEATS["circulation"]]})
    strain = r2.contenders[fd.STRAIN_NAME]
    tests = {"test1": gate.inclusion_test(strain.inclusion, thr, roles[fd.STRAIN_NAME]["verdict"]),
             "test2": test2("rung2", "memory", data_stats["rung2"], sur, q),
             "test3": f3("rung2_memory"),
             "test4": gate.era_sign_gate(strain.era_coefficients, strain.era_t, tthr,
                                         signed=True)}
    finish("memory", tests, {"contender": fd.STRAIN_NAME, "evidence": {
        **_evidence(strain), "heldout_gain": r2.variants["memory"].heldout_gain,
        "fold_gains": r2.variants["memory"].fold_gains, "mem_tau": r2.variants["memory"].mem_tau,
        "selected_by_kfold": r2.memory_selected}})

    # rung 3
    r3 = st["rung3"]
    b3 = col["bag"].get("rung3", [])
    era3 = col["era"].get("rung3", {})
    taus = [era3[e]["tau"] if e in era3 else None for e in range(len(s["eras"]))]
    tests = {"test1": gate.inclusion_test(float(np.mean([b["selected"] for b in b3]))
                                          if b3 else None, thr, None),
             "test2": test2("rung3", "inertia", data_stats["rung3"], sur, q),
             "test3": f3("rung3_inertia"),
             "test4": gate.era_sign_gate(taus, [None] * 3, tthr, signed=False)}
    finish("inertia", tests, {"evidence": {
        "tau": r3.tau, "tau_encompassing": r3.tau_encompassing,
        "rho_encompassing": r3.rho_encompassing, "rho_ar1": r3.rho_ar1,
        "common_factor_lr": r3.common_factor_lr, "common_factor_p": r3.common_factor_p,
        "inertia_reading_p": r3.inertia_reading_p, "tau_p": r3.tau_p,
        "inertia_identified": r3.inertia_identified, "era_tau_full_fit": r3.era_tau,
        "bag_tau_quantiles": [float(x) for x in np.quantile([b["tau"] for b in b3],
                                                            [0.05, 0.5, 0.95])] if b3 else None},
        "caveats": [CAVEATS["inertia"]]})

    # rung 4
    r4 = st["rung4"]
    b4 = col["bag"].get("rung4", [])
    era4 = col["era"].get("rung4", {})
    for law, key, param in (("forchheimer", "forchheimer", "forchheimer_beta"),
                            ("carreau", "carreau", "carreau_ratio")):
        vals = [None if e not in era4 else
                (era4[e][param] if law == "forchheimer" else era4[e][param] - 1.0)
                for e in range(len(s["eras"]))]
        t4 = gate.era_sign_gate(vals, [None] * 3, tthr, signed=False)
        if not era4:
            t4 = {"gate": None, "strict": None, "reason": "per-era rung-4 fits not run in quick "
                                                          "mode" if quick else "no era fits"}
        tests = {"test1": gate.inclusion_test(float(np.mean([b["verdict"] == law for b in b4]))
                                              if b4 else None, thr, None),
                 "test2": test2("rung4", key, data_stats["rung4"], sur, q),
                 "test3": f3(f"rung4_{law}"),
                 "test4": t4}
        finish(law, tests, {"evidence": {
            "verdict_full_sample": r4.verdict, "sse_linear": r4.sse_linear,
            f"sse_{law}": getattr(r4, f"sse_{law}"), f"{law}_lr": getattr(r4, f"{law}_lr"),
            f"{law}_p": getattr(r4, f"{law}_p"), param: getattr(r4, param),
            "era_fits": [era4.get(e) for e in range(len(s["eras"]))]}})
    return terms


def slot_summary(terms: dict) -> dict:
    slots = {"phi": fd.PHI_NAMES, "c": fd.C_NAMES, "T": fd.T_NAMES}
    out = {}
    for slot, names in slots.items():
        groups = {"present": [], "absent": [], "fails gate": [], "not identified": [],
                  "not testable": []}
        for k in names:
            groups[terms[k].get("label") or next(g for g in groups
                                                  if terms[k]["verdict"].startswith(g))].append(k)
        verdict = ("filled" if groups["present"] else "not identified"
                   if groups["not identified"] else "empty")
        out[slot] = {"verdict": verdict, **groups}
    return out


# --- fix round 1: matched VARX and the R41 verdicts (fit_design.FIX_ROUND_1) --------------------

def matched_varx(panel, cs, specs: dict, cfg: dict, settings: Settings) -> dict:
    """k_fluid of every fluid model under test and its matched grid VARX (R42)."""
    grid = cfg["cv"]["varx"]
    candidates = []
    for lags in grid["lag_sets"]:
        for gamma in grid["gammas"]:
            fit = fit_varx(panel, lags=tuple(lags), ebic_gamma=gamma)
            candidates.append({"name": gate.varx_name(lags, gamma), "lags": list(lags),
                               "ebic_gamma": float(gamma), "n_params": float(fit.n_params),
                               "p": fit.p, "method": fit.method, "order": len(candidates)})
    by_model = {}
    for name in fd.FORECAST_MODELS:
        if name not in specs:
            continue
        fit = fit_ladder(panel, cs, specs[name], settings)
        k = gate.mean_param_count(fit)
        best = gate.match_varx(k, candidates)
        by_model[name] = {"k_fluid": k, "n_params_with_noise": fit.n_params,
                          "phi_names": list(fit.phi_names), "c_names": list(fit.c_names),
                          "varx": best["name"], "varx_lags": best["lags"],
                          "varx_ebic_gamma": best["ebic_gamma"],
                          "varx_n_params": best["n_params"]}
    return {"rule": "fit_design.FIX_ROUND_1 item 5 (R42)", "sample": [panel.quarters[0],
                                                                       panel.quarters[-1]],
            "candidates": candidates, "by_model": by_model}


def _tau_quantiles(bags, key="tau"):
    vals = [b[key] for b in bags]
    return [float(x) for x in np.quantile(vals, [0.05, 0.5, 0.95])] if vals else None


def finalise_terms(terms: dict, scores: dict, matched: dict, support_c, rung3_bags: list,
                   per_era: dict, power: dict, quick: bool) -> dict:
    """Apply fit_design.FIX_ROUND_1 to the terms of `build_terms` (or of the first run)."""
    out = {}
    era3 = per_era.get("rung3", {})
    for name, term in terms.items():
        term = json.loads(json.dumps(term))           # a copy, JSON-shaped
        tests = term["tests"]
        original = {"verdict": term.pop("verdict"), "verdict_strict": term.pop("verdict_strict"),
                    "rule": "fit_design as first committed (power of test 1 quoted for any "
                            "failure; test 3 against the CV-best VARX)"}
        model = tests["test3"].get("model")
        if model is not None and model in matched["by_model"]:
            m = matched["by_model"][model]
            cvbest = gate.forecast_test(scores, model)
            new3 = gate.forecast_test(scores, model, {"varx_matched": m["varx"], "rw": "rw"})
            new3.update(k_fluid=m["k_fluid"], varx_n_params=m["varx_n_params"],
                        varx_lags=m["varx_lags"], varx_ebic_gamma=m["varx_ebic_gamma"])
            tests["test3"] = new3
            term["test3_varx_cvbest"] = {
                **cvbest, "note": "the first run's test 3 against the frozen CV-best VARX, "
                                  "kept beside the matched one (owner decision after seeing "
                                  "the result: post hoc)"}
        elif model is not None:
            tests["test3"] = {"passed": None, "model": model,
                              "reason": "not run in quick mode" if quick else
                              "no matched VARX for this model"}
        not_identified = None
        if term.get("slot") == "T":
            tests["test2"] = {**tests["test2"], "passed": None, "uninformative": True,
                              "reason": fd.T_TEST2_UNINFORMATIVE}
        if name == "circulation":
            ev = term["evidence"]
            gains = [ev.get("heldout_gain")] + list(ev.get("fold_gains") or []) + \
                list(ev.get("bag_gains") or [])
            ident = gate.circulation_identifiability(support_c, gains)
            term["identifiability"] = ident
            if not ident["identifiable"]:
                for k in ("test1", "test2", "test4"):
                    tests[k] = {**tests[k], "passed": None, "gate": None, "strict": None,
                                "reason": fd.CIRCULATION_COLLINEAR}
                not_identified = "collinear with the sector intercepts on this support"
        if name == "inertia":
            ev = term["evidence"]
            if rung3_bags:
                ev["bag_tau_quantiles"] = _tau_quantiles(rung3_bags)
                ev["bag_tau_encompassing_quantiles"] = _tau_quantiles(rung3_bags,
                                                                      "tau_encompassing")
            tau_min = power["inertia"].get("tau_min")
            eras = [era3.get(e, era3.get(str(e))) for e in range(3)]
            fam = tests["test2"].get("families", {})
            term["tau_reading"] = (
                "tau of the inertia model (white errors) throughout: full sample, eras (test 4) "
                "and bags; the detector's decision is inertia_identified (common-factor test, "
                "tau_encompassing > 0), the decision Stage 0's detection power refers to")
            term["detector"] = {
                "tau": ev["tau"], "tau_encompassing": ev["tau_encompassing"],
                "tau_min": tau_min, "inertia_identified": ev["inertia_identified"],
                "found_tau_at_least_tau_min": bool(tau_min is not None and ev["tau"] >= tau_min),
                "common_factor_p": ev["common_factor_p"]}
            term["fragility"] = {
                "phase_surrogates_exceed_data": None if "phase" not in fam else {
                    "data_common_factor_lr": fam["phase"]["observed"],
                    "phase_q95": fam["phase"]["threshold"],
                    "reading": "the common-factor LR rises when the support is phase-randomised: "
                               "the rejection reflects J's own dynamics, not relaxation toward "
                               "Darcy (review M2)"},
                "bag_tau_median": None if not rung3_bags else _tau_quantiles(rung3_bags)[1],
                "era_tau": [None if e is None else e.get("tau") for e in eras],
                "era_tau_encompassing": [None if e is None else e.get("tau_encompassing")
                                         for e in eras],
                "era_inertia_identified": [None if e is None else e.get("inertia_identified")
                                           for e in eras],
                "bag_joins": "rung-3 bags treat block joins as consecutive quarters (about 12 "
                             "spurious jumps per bag), which bias tau (review M7)"}
        gate_v = gate.verdict_r41(tests, power[name], not_identified=not_identified)
        strict_v = gate.verdict_r41(tests, power[name], era_key="strict",
                                    not_identified=not_identified)
        out[name] = {"verdict": gate_v["verdict"], "label": gate_v["label"],
                     "verdict_strict": strict_v["verdict"], "verdict_parts": gate_v,
                     "verdict_original_rule": original, **term}
    return out


# --- graded nulls beside the gate ---------------------------------------------------------------

def rung1_fields(panel, cs, rung1):
    """Fitted potential (T, n), conductance (T, n, n) and Darcy inflow (T, n) of the rung-1 fit."""
    d = assemble(panel, cs, list(fd.PHI_NAMES), list(fd.C_NAMES))
    w = np.concatenate([rung1.alpha[:-1], [rung1.contenders[k].coefficient for k in d.phi_names]])
    theta = np.array([rung1.baseline] + [rung1.contenders[k].coefficient for k in d.c_names])
    phi = d.basis @ w
    cond = np.tensordot(theta, d.cond, axes=1)
    flux = (cond * (phi[:, None, :] - phi[:, :, None])).sum(axis=2)
    return phi, cond, flux


def spectral_check(panel, flux, s: dict, n: int) -> dict:
    J = np.asarray(panel.J[:, :N], dtype=float)
    u = np.column_stack([panel.S, 1.0 / panel.spread])
    d, r = s["dmdc_delays"], s["dmdc_rank"]
    data = fit_dmdc(J, u, delays=d, rank=r)
    resid = (J - flux) @ P_PERP
    ones = J - J @ P_PERP
    T, b = len(J), s["block_len"]
    refs = []
    for i in range(n):
        rng = np.random.default_rng([fd.SEEDS["spectral"], i])
        starts = rng.integers(0, T, size=-(-T // b))
        rows = ((starts[:, None] + np.arange(b)) % T).ravel()[:T]
        refs.append(fit_dmdc(flux + resid[rows] + ones, u, delays=d, rank=r))
    ref = spectral_reference(data, refs)
    rep = spectral_report(data)
    test = surrogate_operator_test(data, refs, kind="spectral", quantile=s["surrogate_quantile"])
    return {
        "delays": d, "rank": r, "inputs": "S_t (8 sectors) and 1/spread_t",
        "surrogates": f"{n} macro-conditioned: rung-1 Darcy inflow on the real contenders plus "
                      f"circular block bootstrap (b = {b}) of the real 1-perp residuals",
        "data": {"eigenvalues_abs": np.abs(rep.eigenvalues).tolist(),
                 "n_complex_pairs": rep.n_complex_pairs, "n_negative_real": rep.n_negative_real,
                 "n_unstable": rep.n_unstable, "embeddable": rep.embeddable,
                 "relaxation_times": [float(x) for x in rep.relaxation_times
                                      if np.isfinite(x)],
                 "periods": [float(x) for x in rep.periods if np.isfinite(x)]},
        "reference": {"p_complex_pairs": ref.p_complex_pairs,
                      "p_negative_real": ref.p_negative_real,
                      "embeddable_share": ref.embeddable_share,
                      "complex_pairs_quantiles": [float(x) for x in np.quantile(
                          ref.n_complex_pairs, [0.05, 0.5, 0.95])],
                      "negative_real_quantiles": [float(x) for x in np.quantile(
                          ref.n_negative_real, [0.05, 0.5, 0.95])]},
        "operator_test": {"distance": "spectral (1-Wasserstein between eigenvalue sets)",
                          "observed": test.observed, "threshold": test.threshold,
                          "p_value": test.p_value, "beats": test.beats, "n": test.n}}


# --- the run ------------------------------------------------------------------------------------

def _fit_dict(obj, drop=("bag_coefficients", "bag_effects")) -> dict:
    from dataclasses import asdict

    d = asdict(obj)

    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if k not in drop}
        if isinstance(x, list):
            return [strip(v) for v in x]
        return x
    return strip(d)


def prepare(*, quick: bool, config_path=None, log=print) -> dict:
    cfg = load_frozen(config_path or CONFIG_PATH)
    s = frozen_settings(cfg)
    p = plan(s, quick)
    panel = load_discovery_panel(FIT_END, allow_holdout=False)
    cs = build_contender_tensors(panel)
    check_standardisation(cs, cfg)
    return {"cfg": cfg, "settings": s, "plan": p, "panel": panel, "contenders": cs}


def score_origins(ctx, origin_results: list, s: dict) -> dict:
    baselines = ["varx", "rw"] + list(ctx.forecast["matched_varx"])
    models = baselines + list(ctx.forecast["specs"])
    return forecast_scores(origin_results, models, s["forecast_horizons"], baselines)


def make_context(prep: dict, st: dict) -> gate.GateContext:
    s, p = prep["settings"], prep["plan"]
    cfg_t = dict(s)
    specs = forecast_specs(p["rung4_forecast"])
    matched = matched_varx(prep["panel"], prep["contenders"], specs, prep["cfg"],
                           model_settings(s))
    fc = {"specs": specs, "settings": model_settings(s), "varx_lags": s["varx_lags"],
          "matched": matched,
          "matched_varx": {c["name"]: (c["lags"], c["ebic_gamma"]) for c in
                           matched["candidates"]
                           if c["name"] in {m["varx"] for m in matched["by_model"].values()}},
          "ebic_gamma": s["varx_ebic_gamma"], "exog_p": s["exog_p"],
          "exog_model": s["exog_model"], "n_paths": p["n_paths"],
          "horizons": list(s["forecast_horizons"]), "seed": fd.SEEDS["forecast"]}
    return gate.GateContext(panel=prep["panel"], contenders=prep["contenders"], cfg=cfg_t,
                            support_phi=st["support_phi"], support_c=st["support_c"],
                            rung1_fit=st["rung1"], n_bags=p["n_bags"],
                            n_surrogates=p["n_surrogates"], forecast=fc)


def run_fit(*, quick: bool, workers: int = 1, out_dir: pathlib.Path, log=print,
            config_path=None) -> dict:
    started = time.perf_counter()
    sha, dirty = git_state()
    prep = prepare(quick=quick, config_path=config_path, log=log)
    cfg, s, p, panel, cs = (prep[k] for k in ("cfg", "settings", "plan", "panel", "contenders"))
    log(f"frozen config {stage0a_checksum(cfg)} verified; mode {'quick' if quick else 'full'}")
    t0 = time.perf_counter()
    st = stages_1_2(panel, cs, s, p["n_bags"], log)
    seconds = {"stages_1_2": time.perf_counter() - t0}
    ctx = make_context(prep, st)
    log("data statistics")
    data_stats = {r: gate.data_statistic(r, ctx) for r in ("rung1", "heat", "rung2", "rung3",
                                                           "rung4")}
    tasks = _tasks(ctx, p, s)
    log(f"Stage 3: {len(tasks)} units on {workers} workers")
    t0 = time.perf_counter()
    col = _collect(run_pool(tasks, workers, ctx, log))
    seconds["stage3_units_wall"] = time.perf_counter() - t0
    seconds["stage3_units_cpu"] = col["seconds"]
    scores = score_origins(ctx, col["origin"], s)
    power = stage0_power(cfg)
    terms = finalise_terms(build_terms(st, data_stats, col, scores, s, power, quick), scores,
                           ctx.forecast["matched"], st["support_c"], col["bag"].get("rung3", []),
                           col["era"], power, quick)
    log("Dirichlet-energy null, spectral check, checkpoint")
    phi, cond, flux = rung1_fields(panel, cs, st["rung1"])
    dirichlet = gate.dirichlet_null(phi, cond, n_null=p["n_surrogates"],
                                    quantile=s["surrogate_quantile"],
                                    rng=np.random.default_rng(fd.SEEDS["dirichlet"]))
    spectral = spectral_check(panel, flux, s, p["n_surrogates"])
    chk = checkpoint(panel, cs, terms, model_settings(s))
    varx_full = fit_varx(panel, lags=tuple(s["varx_lags"]), ebic_gamma=s["varx_ebic_gamma"])
    out = {
        "task": "fluid role discovery, Stages 1-3 on the fit window (Task 7)",
        "mode": "quick" if quick else "full", "git_sha": sha, "git_dirty": dirty,
        "frozen_config": {"path": fd.FROZEN_CONFIG, "checksum": stage0a_checksum(cfg),
                          "config_version": cfg["config_version"],
                          "code_sha": cfg["git_sha"]},
        "pre_registration": "econostockes.discovery.fit_design",
        "first_quarter": FIT_START, "last_quarter": panel.quarters[-1],
        "n_quarters": len(panel.quarters), "eras": [list(e) for e in ERAS],
        "frozen_settings": s, "plan": p,
        "verdicts": {k: v["verdict"] for k, v in terms.items()},
        "verdicts_strict_era": {k: v["verdict_strict"] for k, v in terms.items()},
        "slots": slot_summary(terms),
        "terms": terms,
        "roles": st["roles"],
        "support": {"phi": list(st["support_phi"]), "c": list(st["support_c"]),
                    "rule": "rung-1 contenders identified by identify_roles over rung 1 and "
                            "temperature (inclusion >= threshold, one role)"},
        "rung_diagnostics": {
            "rung1": _fit_dict(st["rung1"]), "temperature": _fit_dict(st["heat"]),
            "rung2": _fit_dict(st["rung2"]), "rung3": _fit_dict(st["rung3"]),
            "rung4": _fit_dict(st["rung4"])},
        "per_era_fits": col["era"],
        "data_statistics": data_stats,
        "forecast": scores,
        "matched_varx": ctx.forecast["matched"],
        "varx_full_sample": {"p": varx_full.p, "n_params": varx_full.n_params,
                             "n_cov_params": varx_full.n_cov_params,
                             "method": varx_full.method,
                             "spectral_radius": varx_full.spectral_radius},
        "dirichlet_energy_null": dirichlet,
        "spectral_check": spectral,
        "caveats": dict(CAVEATS),
        "checkpoint": chk,
        "seconds": {**seconds, "total": time.perf_counter() - started},
    }
    bad: list[str] = []
    out = jsonable(out, bad)
    out["non_finite_values"] = bad
    out["null_reasons"] = {
        "era_t": "null when the block-bootstrap sd of the era coefficient is 0",
        "tests": "a test entry with passed null carries its reason",
        "non_finite_values": "paths of values that were not finite and are written as null"}
    late = holdout_mentions(out)
    if late:
        raise RuntimeError(f"holdout quarters in the output: {late}")
    canonical_json(out)
    write_json(out_dir / "fit_roles.json", out)
    log(f"done in {out['seconds']['total']:.0f} s -> {out_dir / 'fit_roles.json'}")
    return out

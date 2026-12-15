"""Stage 0a (A): synthetic power analysis on real-structure worlds (`stage0_worlds`).

Units (one world, one fit; picklable tasks for a process pool) and their summaries:
- rung 1: inclusion of every potential / conductance contender, actives and nulls, over the SNR
  grid; the inclusion threshold rule (`stage0_design`);
- rung 2: null held-out gains -> min_gain; then false-selection and recovery rates at it;
- rung 3: inertia detection over tau x SNR -> tau_min(SNR) and the false inertia rate;
- temperature: inclusion of the T contenders with and without a planted turnover temperature.
Fits use the fit-window API of Task 3 on the planted support where the rung needs one (rungs
2-3: gross_saving, leverage, inv_spread), as the real fit passes rung 1's identified support.
A world's seed depends on its replicate index, not on the SNR or tau (common random numbers):
the same world draws recur in every cell of a sweep, so cells are paired, not independent.
Every rate comes with its count, n and Clopper-Pearson 95 % interval (`stage0_rates`), and the
false selections with the replicate indices of the worlds that made them.
"""

import time

import numpy as np

from econostockes.discovery import stage0_design as design
from econostockes.discovery.fit import fit_rung1, fit_rung2, fit_rung3, fit_temperature
from econostockes.discovery.stage0_choice import seed_of
from econostockes.discovery.stage0_rates import rate_ci95
from econostockes.discovery.stage0_worlds import synthetic_world

SUPPORT_PHI = list(design.ACTIVE)
SUPPORT_C = [design.ACTIVE_C]
_STRUCTURE = None


def init_worker(structure) -> None:
    global _STRUCTURE
    _STRUCTURE = structure


def _world(seed, **kw):
    return synthetic_world(_STRUCTURE, seed=seed, **kw)


# --- units ------------------------------------------------------------------------------------

def rung1_unit(task) -> dict:
    snr, k, l1_phi, l1_c, n_bags, block_len = task
    start = time.perf_counter()
    w = _world(seed_of(design.SEEDS["rung1"], k), snr=snr)
    fit = fit_rung1(w.panel, w.contenders, l1_phi=l1_phi, l1_c=l1_c, n_bags=n_bags,
                    block_len=block_len, rng=np.random.default_rng([design.SEEDS["rung1"], k, 1]),
                    phi_names=list(design.PHI_NAMES), c_names=list(design.C_NAMES))
    return {"snr": snr, "k": k, "r2": fit.r2,
            "inclusion": {n: ev.inclusion for n, ev in fit.contenders.items()},
            "sign_ok": {n: fit.contenders[n].coefficient > 0 for n in design.ACTIVE},
            "seconds": time.perf_counter() - start}


def rung2_calibration_unit(task) -> dict:
    snr, k, block_len = task
    start = time.perf_counter()
    w = _world(seed_of(design.SEEDS["rung2_calibration"], k), snr=snr)
    fit = fit_rung2(w.panel, w.contenders, n_folds=design.RUNG2_FOLDS, min_gain=0.0, n_bags=1,
                    block_len=block_len,
                    rng=np.random.default_rng([design.SEEDS["rung2_calibration"], k, 1]),
                    phi_names=SUPPORT_PHI, c_names=SUPPORT_C)
    return {"snr": snr, "k": k, "circulation_gain": fit.variants["circulation"].heldout_gain,
            "memory_gain": fit.variants["memory"].heldout_gain,
            "seconds": time.perf_counter() - start}


RUNG2_WORLDS = {"null": {}, "circulation": {"curl": design.PLANTED_CURL},
                "memory": {"mem": design.PLANTED_MEMORY}}


def rung2_evaluation_unit(task) -> dict:
    kind, snr, k, min_gain, n_bags, block_len, threshold = task
    start = time.perf_counter()
    w = _world(seed_of(design.SEEDS["rung2_evaluation"], k), snr=snr, **RUNG2_WORLDS[kind])
    fit = fit_rung2(w.panel, w.contenders, n_folds=design.RUNG2_FOLDS, min_gain=min_gain,
                    n_bags=n_bags, block_len=block_len,
                    rng=np.random.default_rng([design.SEEDS["rung2_evaluation"], k, 1]),
                    phi_names=SUPPORT_PHI, c_names=SUPPORT_C)
    inc = fit.contenders[design.STRAIN_NAME].inclusion
    out = {"kind": kind, "snr": snr, "k": k, "circulation_selected": fit.circulation_selected,
           "memory_selected": fit.memory_selected, "strain_inclusion": inc,
           "strain_selected": inc >= threshold,
           "circulation_gain": fit.variants["circulation"].heldout_gain,
           "memory_gain": fit.variants["memory"].heldout_gain}
    if kind == "circulation":
        got = np.asarray(fit.variants["circulation"].circulation_inflow)
        out["circulation_corr"] = float(np.corrcoef(w.truth["curl"].sum(axis=1), got)[0, 1])
    out["seconds"] = time.perf_counter() - start
    return out


def rung3_unit(task) -> dict:
    tau, snr, k = task
    start = time.perf_counter()
    w = _world(seed_of(design.SEEDS["rung3"], k), snr=snr, tau=tau)
    fit = fit_rung3(w.panel, w.contenders, alpha=design.RUNG3_ALPHA, phi_names=SUPPORT_PHI,
                    c_names=SUPPORT_C, tau_max=design.TAU_MAX)
    return {"tau": tau, "snr": snr, "k": k, "identified": fit.inertia_identified,
            "tau_hat": fit.tau, "common_factor_p": fit.common_factor_p,
            "inertia_reading_p": fit.inertia_reading_p, "seconds": time.perf_counter() - start}


def temperature_unit(task) -> dict:
    hot, k, l1_phi, l1_c, l1_T, n_bags, block_len = task
    start = time.perf_counter()
    w = _world(seed_of(design.SEEDS["temperature"], k), snr=design.TEMPERATURE_SNR, hot=hot)
    rng = np.random.default_rng([design.SEEDS["temperature"], k, 1])
    r1 = fit_rung1(w.panel, w.contenders, l1_phi=l1_phi, l1_c=l1_c, n_bags=1,
                   block_len=block_len, rng=rng, phi_names=SUPPORT_PHI, c_names=SUPPORT_C)
    heat = fit_temperature(w.panel, w.contenders, r1, l1_T=l1_T, n_bags=n_bags,
                           block_len=block_len, rng=rng, t_names=list(design.T_NAMES))
    return {"hot": hot, "k": k,
            "inclusion": {n: ev.inclusion for n, ev in heat.contenders.items()},
            "seconds": time.perf_counter() - start}


# --- summaries --------------------------------------------------------------------------------

def _rate(values) -> float | None:
    values = list(values)
    return float(np.mean(values)) if values else None


def summarise_rung1(runs, snrs, infeasible) -> dict:
    names = list(design.PHI_NAMES) + list(design.C_NAMES)
    actives = list(design.ACTIVE) + [design.ACTIVE_C]
    by_snr = {}
    for snr in snrs:
        rs = [r for r in runs if r["snr"] == snr]
        if not rs:
            by_snr[str(snr)] = {"feasible": False}
            continue
        by_snr[str(snr)] = {
            "feasible": True, "n_worlds": len(rs),
            "mean_r2": float(np.mean([r["r2"] for r in rs])),
            "mean_inclusion": {n: float(np.mean([r["inclusion"][n] for r in rs])) for n in names},
            "selection_rate": {str(th): {n: float(np.mean([r["inclusion"][n] >= th for r in rs]))
                                         for n in names} for th in design.INCLUSION_GRID},
            "selection_ci95": {str(th): {n: rate_ci95(r["inclusion"][n] >= th for r in rs)
                                         for n in names} for th in design.INCLUSION_GRID},
            "active_sign_correct": {n: float(np.mean([r["sign_ok"][n] for r in rs]))
                                    for n in design.ACTIVE}}
    pooled_null = {str(th): _rate(r["inclusion"][n] >= th for r in runs for n in design.NULLS)
                   for th in design.INCLUSION_GRID}
    pooled_active = {str(th): _rate(r["inclusion"][n] >= th for r in runs for n in actives)
                     for th in design.INCLUSION_GRID}
    threshold, flagged = (design.INCLUSION_CANDIDATES[-1], True) if runs else (None, None)
    for th in design.INCLUSION_CANDIDATES if runs else ():
        rate = pooled_null[str(th)]
        if rate is not None and rate <= design.MAX_NULL_FALSE_SELECTION:
            threshold, flagged = th, False
            break
    pooled_ci = {kind: {str(th): rate_ci95(r["inclusion"][n] >= th for r in runs for n in ns)
                        for th in design.INCLUSION_GRID}
                 for kind, ns in (("null", design.NULLS), ("active", actives))}
    return {"actives": actives, "nulls": list(design.NULLS), "by_snr": by_snr,
            "infeasible_snrs": infeasible, "pooled_null_false_selection": pooled_null,
            "pooled_null_false_selection_ci95": pooled_ci["null"],
            "pooled_active_recovery": pooled_active,
            "pooled_active_recovery_ci95": pooled_ci["active"],
            "pooled_note": "pooled over contenders x worlds x SNRs; the SNR cells share their "
                           "world draws (common random numbers), so the pooled interval treats "
                           "dependent trials as independent",
            "inclusion_threshold": threshold,
            "threshold_rule_failed": flagged}


def min_gain_from_null(runs) -> dict:
    if not runs:
        return {"quantile": design.MIN_GAIN_QUANTILE, "n_null_worlds": 0, "min_gain": None,
                "note": "no feasible SNR: not calibrated"}
    circ = np.array([r["circulation_gain"] for r in runs])
    mem = np.array([r["memory_gain"] for r in runs])
    q = design.MIN_GAIN_QUANTILE
    qc, qm = float(np.quantile(circ, q)), float(np.quantile(mem, q))
    return {"quantile": q, "n_null_worlds": len(runs), "circulation_q": qc, "memory_q": qm,
            "circulation_gains": circ.tolist(), "memory_gains": mem.tolist(),
            "min_gain": max(0.0, qc, qm)}


def summarise_rung2(runs, snrs) -> dict:
    out = {}
    for kind in RUNG2_WORLDS:
        for snr in snrs:
            rs = [r for r in runs if r["kind"] == kind and r["snr"] == snr]
            if not rs:
                continue
            cell = {"n_worlds": len(rs),
                    "circulation_selected_rate": _rate(r["circulation_selected"] for r in rs),
                    "memory_selected_rate": _rate(r["memory_selected"] for r in rs),
                    "strain_mean_inclusion": _rate(r["strain_inclusion"] for r in rs),
                    "strain_selected_rate": _rate(r["strain_selected"] for r in rs),
                    "ci95": {key: rate_ci95(r[key] for r in rs)
                             for key in ("circulation_selected", "memory_selected",
                                         "strain_selected")},
                    "worlds": {key: [r["k"] for r in rs if r[key]]
                               for key in ("circulation_selected", "memory_selected",
                                           "strain_selected")}}
            if kind == "circulation":
                cell["mean_circulation_corr"] = _rate(r["circulation_corr"] for r in rs)
            out.setdefault(kind, {})[str(snr)] = cell
    return out


def summarise_rung3(runs, taus, snrs) -> dict:
    table, floor, size, censored, false_worlds = {}, {}, {}, {}, {}
    for snr in snrs:
        rates = {}
        for tau in taus:
            rs = [r for r in runs if r["snr"] == snr and r["tau"] == tau]
            if rs:
                rates[str(tau)] = {
                    "detection_rate": float(np.mean([r["identified"] for r in rs])),
                    "ci95": rate_ci95(r["identified"] for r in rs),
                    "n_worlds": len(rs),
                    "median_tau_hat": float(np.median([r["tau_hat"] for r in rs]))}
        if not rates:
            continue
        table[str(snr)] = rates
        positive = [t for t in taus if t > 0 and str(t) in rates]
        tau_min = None
        for i, t in enumerate(positive):
            if all(rates[str(u)]["detection_rate"] >= design.TARGET_POWER for u in positive[i:]):
                tau_min = t
                break
        floor[str(snr)] = tau_min
        censored[str(snr)] = tau_min is not None and tau_min == min(t for t in taus if t > 0)
        size[str(snr)] = rates["0.0"]["detection_rate"] if "0.0" in rates else None
        false_worlds[str(snr)] = sorted(r["k"] for r in runs
                                        if r["snr"] == snr and r["tau"] == 0 and r["identified"])
    notes = []
    if any(v is None for v in floor.values()):
        notes.append("tau_min None: the target power is not reached on the grid (> its largest "
                     "tau)")
    if any(censored.values()):
        notes.append("tau_min on the first positive grid tau is censored: the floor is at most "
                     "that tau, not equal to it")
    return {"target_power": design.TARGET_POWER, "alpha": design.RUNG3_ALPHA, "table": table,
            "tau_min": floor, "censored_at_first_positive_tau": censored,
            "false_inertia_rate": size, "false_inertia_worlds": false_worlds,
            "note": "; ".join(notes) or "tau_min reached above the first positive grid tau"}


def summarise_temperature(runs, threshold) -> dict:
    out = {}
    for hot in sorted({r["hot"] for r in runs}):
        rs = [r for r in runs if r["hot"] == hot]
        out[str(hot)] = {
            "n_worlds": len(rs),
            "mean_inclusion": {n: float(np.mean([r["inclusion"][n] for r in rs]))
                               for n in design.T_NAMES},
            "selection_rate": {n: float(np.mean([r["inclusion"][n] >= threshold for r in rs]))
                               for n in design.T_NAMES},
            "selection_ci95": {n: rate_ci95(r["inclusion"][n] >= threshold for r in rs)
                               for n in design.T_NAMES}}
    return {"snr": design.TEMPERATURE_SNR, "planted": "gross_turnover_vol when hot > 0",
            "by_hot": out}

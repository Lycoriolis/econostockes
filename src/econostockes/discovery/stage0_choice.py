"""Model-choice studies for Stage 0 (0a: synthetic M1/M2/M3; 0b: the same plus the banks).

One run: draw a world from the true model (a simulator model: theta from its prior; a bank
model: one of its held-out runs, never one of its rows), run ABC-SMC over all models, and
score every model's posterior predictive against the observed summaries with the MMD check
(envelope at `quantile`) and the Gaussian log score. A study repeats this over pre-declared
seeds and reports the confusion matrix (mean posterior probability and argmax frequency per
true model), the rate of P(true) > 0.8, the MMD power (wrong model outside its envelope) and
size (true model outside), and the log-score ranking.
"""

import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes.discovery.compare import (
    BankModel,
    abc_smc,
    posterior_predictive,
    scale_weights,
)
from econostockes.discovery.realism import gaussian_log_score, median_bandwidth, mmd_check
from econostockes.discovery.stage0_rates import rate_ci95
from econostockes.discovery.summaries import flow_summaries, summary_names

ANGLES = np.array([n.startswith("ar2_angle") for n in summary_names()])
GATE = 0.8                      # Task 5's P(true) gate


def seed_of(*key: int) -> int:
    """A 63-bit integer seed fixed by the key (for fluidnet, which takes an int)."""
    return int(np.random.SeedSequence([int(k) for k in key]).generate_state(2, np.uint64)[0]
               >> np.uint64(1))


def pilot(models, *, per_model: int, seed: int) -> np.ndarray:
    """Pooled prior-predictive summaries of the simulator models plus every bank row."""
    rng = np.random.default_rng(seed)
    rows = []
    for m in models:
        if isinstance(m, BankModel):
            rows.append(np.asarray(m.summaries, dtype=float))
        else:
            rows.append(flow_summaries(m.simulate(m.prior.sample(per_model, rng), rng)))
    p = np.vstack(rows)
    return p[np.isfinite(p).all(axis=1)]


def calibration(models, *, per_model: int, seed: int, mmd_quantile: float,
                shrinkage: float) -> dict:
    """Summary weights (1/MAD^2) and MMD bandwidth (median heuristic) from the pooled pilot,
    with the envelope quantile and log-score shrinkage the runs use."""
    p = pilot(models, per_model=per_model, seed=seed)
    weights = scale_weights(p)
    return {"weights": weights, "bandwidth": median_bandwidth(p, weights=weights),
            "n_pilot": int(len(p)), "mmd_quantile": float(mmd_quantile),
            "shrinkage": float(shrinkage)}


def _observe(model, rng, heldout):
    """(theta or held-out index, observed J); redraws a non-finite world (at most 20 times)."""
    for _ in range(20):
        if isinstance(model, BankModel):
            i = int(rng.integers(len(heldout)))
            obs, label = heldout[i], {"heldout_run": i}
        else:
            theta = model.prior.sample(1, rng)
            obs, label = model.simulate(theta, rng)[0], {"theta": theta[0].tolist()}
        if np.isfinite(flow_summaries(obs)).all():
            return label, obs
    raise RuntimeError(f"{model.name}: no finite world in 20 draws")


def model_choice_run(task) -> dict:
    """One world and one ABC run (task: models, truth, heldout, seeds, settings, calib, draws)."""
    models, truth, heldout, (s_world, s_abc, s_pred), settings, calib, draws = task
    start = time.perf_counter()
    names = [m.name for m in models]
    label, observed = _observe(models[names.index(truth)], np.random.default_rng(s_world),
                               heldout)
    res = abc_smc(models, observed, summary=flow_summaries, weights=calib["weights"],
                  rng=np.random.default_rng(s_abc), **settings)
    probs = {k: float(v) for k, v in res.model_probabilities.items()}
    s_obs = flow_summaries(observed)
    rng = np.random.default_rng(s_pred)
    log_w = np.where(ANGLES, 0.0, calib["weights"])
    scores = {}
    for m in models:
        try:
            pp = posterior_predictive(res, m, n=draws, rng=rng)
        except ValueError as err:
            scores[m.name] = {"error": str(err)}
            continue
        pp = pp[np.isfinite(pp).all(axis=1)]
        out = {"n_draws": int(len(pp))}
        if len(pp) >= 10:
            mm = mmd_check(s_obs, pp, bandwidth=calib["bandwidth"], weights=calib["weights"],
                           quantile=calib["mmd_quantile"])
            out.update(mmd=float(mm.value), envelope=float(mm.envelope),
                       p_value=float(mm.p_value), outside=bool(mm.outside))
            try:
                out["log_score"] = float(gaussian_log_score(s_obs, pp, weights=log_w,
                                                            shrinkage=calib["shrinkage"]))
            except ValueError as err:
                out["log_score_error"] = str(err)
        scores[m.name] = out
    final = res.final
    return {"truth": truth, **label, "probabilities": probs,
            "argmax": max(probs, key=probs.get), "stop_reason": res.stop_reason,
            "n_generations": len(res.generations), "final_epsilon": float(final.epsilon),
            "n_simulations": int(res.n_simulations),
            "final_acceptance": float(final.acceptance_rate),
            "bank_hits": {k: int(v) for k, v in final.bank_hits.items()},
            "scores": scores, "seconds": time.perf_counter() - start}


def run_tasks(fn, tasks, workers: int, log=None, initializer=None, initargs=()) -> list:
    """fn over tasks in order, in `workers` processes when more than one; `initializer(*initargs)`
    runs once in every process that runs tasks (this one when workers is 1)."""
    started = time.perf_counter()
    out = []
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, initializer=initializer,
                                 initargs=initargs) as pool:
            for i, res in enumerate(pool.map(fn, tasks)):
                out.append(res)
                if log:
                    log(f"  {i + 1}/{len(tasks)} done ({time.perf_counter() - started:.0f} s)")
    else:
        if initializer is not None:
            initializer(*initargs)
        for i, task in enumerate(tasks):
            out.append(fn(task))
            if log:
                log(f"  {i + 1}/{len(tasks)} done ({time.perf_counter() - started:.0f} s)")
    return out


def summarise(runs: list[dict], names: list[str]) -> dict:
    """Confusion matrix, P(true) > 0.8 rate, MMD power / size and log-score ranking."""
    confusion, power_pairs, size_pairs, log_wins = {}, [], [], []
    for truth in names:
        rs = [r for r in runs if r["truth"] == truth]
        if not rs:
            continue
        confusion[truth] = {
            "n_worlds": len(rs),
            "mean_probability": {m: float(np.mean([r["probabilities"][m] for r in rs]))
                                 for m in names},
            "argmax_rate": {m: float(np.mean([r["argmax"] == m for r in rs])) for m in names},
            "argmax_ci95": {m: rate_ci95(r["argmax"] == m for r in rs) for m in names},
            "p_true_above_gate_rate": float(np.mean([r["probabilities"][truth] > GATE
                                                     for r in rs])),
            "p_true_above_gate_ci95": rate_ci95(r["probabilities"][truth] > GATE for r in rs),
            "p_true": [r["probabilities"][truth] for r in rs],
            "stop_reasons": {s: sum(r["stop_reason"] == s for r in rs)
                             for s in sorted({r["stop_reason"] for r in rs})}}
        for r in rs:
            for m in names:
                sc = r["scores"].get(m, {})
                if "outside" in sc:
                    (size_pairs if m == truth else power_pairs).append(sc["outside"])
            true_ls = r["scores"].get(truth, {}).get("log_score")
            for m in names:
                other = r["scores"].get(m, {}).get("log_score")
                if m != truth and true_ls is not None and other is not None:
                    log_wins.append(true_ls > other)
    return {"confusion": confusion,
            "mmd_power": {"wrong_model_outside_rate": float(np.mean(power_pairs))
                          if power_pairs else None, "n_pairs": len(power_pairs),
                          "true_model_outside_rate": float(np.mean(size_pairs))
                          if size_pairs else None, "n_true": len(size_pairs),
                          "wrong_model_outside_ci95": rate_ci95(power_pairs),
                          "true_model_outside_ci95": rate_ci95(size_pairs),
                          "note": "pairs of one world share its data, so the intervals treat "
                                  "dependent pairs as independent"},
            "log_score": {"true_beats_wrong_rate": float(np.mean(log_wins)) if log_wins
                          else None, "n_pairs": len(log_wins),
                          "true_beats_wrong_ci95": rate_ci95(log_wins)}}


def study(models, *, seeds_per_truth: int, seed_bases: tuple[int, int, int], settings: dict,
          calib: dict, draws: int, heldout: dict | None = None, workers: int = 1,
          log=None) -> dict:
    """The model-choice study over every model as the truth (module docstring)."""
    heldout = heldout or {}
    names = [m.name for m in models]
    tasks = []
    for t, m in enumerate(models):
        if isinstance(m, BankModel) and m.name not in heldout:
            continue
        for k in range(seeds_per_truth):
            seeds = tuple(seed_of(base, t, k) for base in seed_bases)
            tasks.append((list(models), m.name, heldout.get(m.name), seeds, settings, calib,
                          draws))
    runs = run_tasks(model_choice_run, tasks, workers, log)
    return {"runs": runs, **summarise(runs, names)}

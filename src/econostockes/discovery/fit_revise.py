"""Task 7 fix round 1 (fit_design.FIX_ROUND_1): rerun test 3 with the matched VARX and the
rung-3 bags, and reassemble the verdicts, on top of the first run's fit_roles.json.

Stages 1+2 are recomputed (deterministic) and checked equal to the first run; the 39 forecast
origins are rerun for every fluid model, the random walk, the CV-best VARX and every matched
VARX setting, and the first run's fluid, CV-best VARX and random-walk scores are checked to be
reproduced; the rung-3 bags are rerun to record the one tau reading. Surrogate, era and the
other bag results are the first run's, unchanged.
"""

import json
import math
import pathlib
import time

import numpy as np

from econostockes.discovery import fit_design as fd
from econostockes.discovery.fit_checkpoint import checkpoint
from econostockes.discovery.run_fit import (
    CAVEATS,
    _collect,
    finalise_terms,
    make_context,
    model_settings,
    prepare,
    run_pool,
    score_origins,
    slot_summary,
    stage0_power,
    stages_1_2,
)
from econostockes.discovery.stage0_config import (
    ROOT,
    canonical_json,
    git_state,
    holdout_mentions,
    jsonable,
    write_json,
)

FIRST_RUN_PATH = ROOT / fd.FIRST_RUN["path"]


def load_first_run(path: pathlib.Path = FIRST_RUN_PATH) -> dict:
    old = json.loads(pathlib.Path(path).read_text())
    if old.get("revision"):
        raise RuntimeError(f"{path} is already a revised output; revise the first run's file "
                           f"(git show {fd.FIRST_RUN['commit']}:{fd.FIRST_RUN['path']})")
    want = (fd.FIRST_RUN["git_sha"], False, fd.FROZEN_CHECKSUM, "full")
    got = (old["git_sha"], old["git_dirty"], old["frozen_config"]["checksum"], old["mode"])
    if got != want:
        raise RuntimeError(f"{path} is not the first full run: {got} != {want}")
    return old


def _same(a, b) -> bool:
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-15)


def check_stages(st: dict, old: dict) -> dict:
    """Stages 1+2 recomputed must equal the first run's."""
    r1 = old["rung_diagnostics"]["rung1"]
    checks = {
        "rung1_r2": _same(st["rung1"].r2, r1["r2"]),
        "rung1_inclusion": all(_same(st["rung1"].contenders[k].inclusion,
                                     r1["contenders"][k]["inclusion"]) for k in r1["contenders"]),
        "support": [list(st["support_phi"]), list(st["support_c"])]
        == [old["support"]["phi"], old["support"]["c"]],
        "rung3_tau": _same(st["rung3"].tau, old["rung_diagnostics"]["rung3"]["tau"]),
        "rung4_verdict": st["rung4"].verdict == old["rung_diagnostics"]["rung4"]["verdict"]}
    if not all(checks.values()):
        raise RuntimeError(f"Stages 1+2 do not reproduce the first run: {checks}")
    return checks


def check_scores(scores: dict, old: dict) -> dict:
    """The first run's forecast scores (fluid models, CV-best VARX, RW) must be reproduced."""
    worst = 0.0
    for kind in ("crps", "rmse"):
        for tg, models in old["forecast"][kind].items():
            for m, by_h in models.items():
                for h, v in by_h.items():
                    worst = max(worst, abs(scores[kind][tg][m][h] - v) / max(abs(v), 1e-300))
    if worst > 1e-9:
        raise RuntimeError(f"the rerun does not reproduce the first run's scores ({worst:.3g})")
    return {"max_relative_difference": worst, "models": len(old["forecast"]["models"])}


def check_rung3_bags(bags: list, old: dict) -> dict:
    share = float(np.mean([b["selected"] for b in bags]))
    first = old["terms"]["inertia"]["tests"]["test1"]["inclusion"]
    if not _same(share, first):
        raise RuntimeError(f"rung-3 bag decisions changed: {share} != {first}")
    return {"inclusion": share}


def revise(*, workers: int, out_dir: pathlib.Path, log=print,
           first_run: pathlib.Path = FIRST_RUN_PATH) -> dict:
    started = time.perf_counter()
    sha, dirty = git_state()
    old = load_first_run(first_run)
    prep = prepare(quick=False, log=log)
    cfg, s, p, panel, cs = (prep[k] for k in ("cfg", "settings", "plan", "panel", "contenders"))
    log("Stages 1+2 (check against the first run)")
    st = stages_1_2(panel, cs, s, p["n_bags"], log)
    checks = {"stages_1_2": check_stages(st, old)}
    log("matched VARX")
    ctx = make_context(prep, st)
    tasks = [("origin", o) for o in p["origins"]] + [("bag", "rung3", b)
                                                     for b in range(p["n_bags"])]
    log(f"test 3 and rung-3 bags: {len(tasks)} units on {workers} workers")
    t0 = time.perf_counter()
    col = _collect(run_pool(tasks, workers, ctx, log))
    wall = time.perf_counter() - t0
    scores = score_origins(ctx, col["origin"], s)
    checks["forecast_scores"] = check_scores(scores, old)
    checks["rung3_bags"] = check_rung3_bags(col["bag"]["rung3"], old)
    power = stage0_power(cfg)
    terms = finalise_terms(old["terms"], scores, ctx.forecast["matched"], st["support_c"],
                           col["bag"]["rung3"], old["per_era_fits"], power, quick=False)
    out = dict(old)
    out.update({
        "git_sha": sha, "git_dirty": dirty,
        "verdicts": {k: v["verdict"] for k, v in terms.items()},
        "verdicts_strict_era": {k: v["verdict_strict"] for k, v in terms.items()},
        "slots": slot_summary(terms), "terms": terms, "forecast": scores,
        "matched_varx": ctx.forecast["matched"], "caveats": dict(CAVEATS),
        "checkpoint": checkpoint(panel, cs, terms, model_settings(s)),
        "revision": {
            "round": 1, "rulings": ["R41", "R42"],
            "owner_decisions": {"test3_varx": "Matched size",
                                "test3_rule": "Keep the strict rule"},
            "declared": "econostockes.discovery.fit_design.FIX_ROUND_1 (committed before this "
                        "rerun)",
            "post_hoc": "decided after the first run's results were seen",
            "first_run": dict(fd.FIRST_RUN),
            "recomputed": ["Stages 1+2 (checked equal)", "the 39 forecast origins (every model; "
                           "first-run scores checked reproduced)", "matched VARX selection",
                           "rung-3 bags (tau reading; decisions checked unchanged)",
                           "verdicts", "slots", "checkpoint"],
            "from_first_run": ["surrogate tests (test 2)", "per-era fits (test 4)",
                               "circulation and rung-4 bags", "data statistics",
                               "rung diagnostics", "Dirichlet null", "spectral check"],
            "checks": checks, "seconds": {"units_wall": wall,
                                          "total": time.perf_counter() - started}},
    })
    bad: list[str] = []
    out = jsonable(out, bad)
    out["non_finite_values"] = bad
    late = holdout_mentions(out)
    if late:
        raise RuntimeError(f"holdout quarters in the output: {late}")
    canonical_json(out)
    write_json(out_dir / "fit_roles.json", out)
    log(f"done in {time.perf_counter() - started:.0f} s -> {out_dir / 'fit_roles.json'}")
    return out

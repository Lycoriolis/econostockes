"""Task 7 pilot: time one unit of each heavy step at the full settings and extrapolate the run
(no result of the fit is kept)."""

import time

from econostockes.discovery import fit_gate as gate
from econostockes.discovery.run_fit import _tasks, init_worker, make_context, prepare, run_unit
from econostockes.discovery.run_fit import stages_1_2
from econostockes.discovery.stage0_config import git_state


def _unit_key(task) -> str:
    if task[0] == "surrogate":
        return ":".join(map(str, task[:3]))
    return "origin" if task[0] == "origin" else ":".join(map(str, task[:2]))


def run_pilot(*, workers: int, log=print) -> dict:
    """Time one unit of each heavy step at the full settings and extrapolate (no result kept)."""
    sha, dirty = git_state()
    prep = prepare(quick=False)
    s, p, panel, cs = prep["settings"], prep["plan"], prep["panel"], prep["contenders"]
    t0 = time.perf_counter()
    st = stages_1_2(panel, cs, s, p["n_bags"], lambda m: None)
    stage12 = time.perf_counter() - t0
    ctx = make_context(prep, st)
    init_worker(ctx)
    probe = [("surrogate", "rung4", "iaaft", 0), ("surrogate", "rung4", "shuffle", 0),
             ("bag", "rung4", 0), ("era", "rung4", 1), ("origin", p["origins"][0]),
             ("surrogate", "rung3", "phase", 0), ("surrogate", "rung2", "phase", 0),
             ("surrogate", "heat", "phase", 0), ("surrogate", "rung1", "phase", 0),
             ("surrogate", "rung1", "shuffle", 0), ("bag", "rung3", 0),
             ("bag", "circulation", 0), ("era", "rung1", 1), ("era", "rung2", 1),
             ("era", "rung3", 1), ("era", "circulation_t", 1)]
    unit = {}
    for task in probe:
        if task[0] == "surrogate" and not gate.block_names(task[1], ctx):
            continue
        unit[_unit_key(task)] = run_unit(task)["seconds"]
    counts: dict = {}
    for task in _tasks(ctx, p, s):
        counts[_unit_key(task)] = counts.get(_unit_key(task), 0) + 1
    per = {}
    for key, n in counts.items():
        same_rung = [u for u in unit if u.split(":")[:2] == key.split(":")[:2]]
        per[key] = n * unit.get(key, unit[same_rung[0]] if same_rung else 0.0)
    cpu = float(sum(per.values()))
    t0 = time.perf_counter()
    gate.data_statistic("rung4", ctx)
    data_stat = time.perf_counter() - t0 + sum(unit.get(f"surrogate:{r}:phase", 0)
                                               for r in ("rung1", "heat", "rung2", "rung3"))
    hours = (cpu / workers + stage12 + data_stat + 120) / 3600
    out = {"git_sha": sha, "git_dirty": dirty, "workers": workers, "stage_1_2_seconds": stage12,
           "unit_seconds": unit, "units": counts, "cpu_seconds_by_kind": per,
           "cpu_seconds": cpu, "extrapolated_hours": hours}
    for k, v in sorted(per.items(), key=lambda kv: -kv[1]):
        log(f"{k}: {counts[k]} units, {v / 60:.1f} cpu-min")
    log(f"stages 1+2 {stage12:.0f} s; extrapolated wall time on {workers} workers: {hours:.2f} h")
    return out

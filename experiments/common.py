"""Helpers that several experiment scripts share, written once.

Only functions whose bodies were equal in two or more scripts live here (see the consolidate
refactor); a helper named alike but written differently stays local to its script.
"""

import argparse
import math
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def clean(obj, warnings: list, path="result"):
    """JSON-ready copy: numpy scalars to Python, non-finite floats to None."""
    if isinstance(obj, dict):
        return {str(k): clean(v, warnings, f"{path}.{k}") for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v, warnings, f"{path}[{i}]") for i, v in enumerate(obj)]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        if not math.isfinite(obj):
            warnings.append(path)
            return None
        return float(obj)
    return obj


def nanmean(a, axis=None):
    """Mean ignoring nan; nan where nothing is finite (no numpy warning)."""
    a = np.asarray(a, dtype=float)
    ok = ~np.isnan(a)
    n = ok.sum(axis=axis)
    s = np.where(ok, a, 0.0).sum(axis=axis)
    out = np.full(np.shape(n), np.nan)
    np.divide(s, n, out=out, where=n > 0)
    return out if np.ndim(out) else float(out)


def ratio(num: float, den: float) -> float:
    return float(num) / float(den) if den > 0 else math.nan


def summary(values) -> dict:
    """Mean and sample standard deviation (ddof 1) over the finite values, plus the values."""
    values = [float(v) for v in values]
    ok = [v for v in values if math.isfinite(v)]
    mean = float(np.mean(ok)) if ok else math.nan
    sd = float(np.std(ok, ddof=1)) if len(ok) >= 2 else math.nan
    return {"mean": mean, "sd": sd, "values": values}


def nan(x) -> float:
    return math.nan if x is None else float(x)


def run_pool(run_one, tasks: list, workers: int, started: float) -> list:
    """`run_one` over the (arm, seed, ...) tasks, in order, in `workers` processes when more than
    one; logs each run's seconds (and, in the pool, the time since `started`)."""
    outputs = []
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for task, out in zip(tasks, pool.map(run_one, tasks)):
                outputs.append(out)
                log(f"{task[0]} seed {task[1]}: {out['seconds']:.1f} s "
                    f"({time.perf_counter() - started:.0f} s elapsed)")
    else:
        for task in tasks:
            outputs.append(run_one(task))
            log(f"{task[0]} seed {task[1]}: {outputs[-1]['seconds']:.1f} s")
    return outputs


def add_common_args(parser: argparse.ArgumentParser) -> None:
    """`--quick`, `--workers` (default 1) and `--out` (default `results`), in that order."""
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results"))

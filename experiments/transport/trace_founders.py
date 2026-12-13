"""Number trace for stage 4d (pilot only: the pilot stopped the stage, so no main rows exist).

Prints every number the results document quotes from `results/founders.json`: the settings and
seconds, the aim rate table, the signal-to-noise, the pilot choice, and the reproduction check of
the pilot's money pattern sizes against stage 4c's default row in `results/transport_c.json`.
It runs no model. Stored numbers are recomputed from the stored per-seed values (pooled rate =
mean of the seeds; choice by `transport.pilot_choice`; seconds total; means of the gaps) and
compared; each difference prints as MISMATCH.

Exit status 1 if any checked value differs, else 0.

Usage: PYTHONPATH=. uv run python -m experiments.transport.trace_founders [--require-4c] [founders.json [transport_c.json]]
"""

import json
import math
import pathlib
import statistics
import sys

from econostockes import transport as tr
from experiments.common import nan

MINUS = "−"
PROBLEMS: list[str] = []
CHECKED = {"numbers": 0}
DEFAULT_ROW = (0.2, 16, 0.5, 0.05)


def _finite(values) -> list[float]:
    return [x for x in (nan(v) for v in values) if math.isfinite(x)]


def _n(x, sig: int = 4) -> str:
    if x is None or not math.isfinite(x):
        return "undefined"
    if x == 0:
        return "0"
    if abs(x) < 1e-4:
        return f"{x:.{sig - 1}e}".replace("-", MINUS)
    digits = sig - 1 - math.floor(math.log10(abs(x)))
    text = f"{round(x):,}" if digits <= 0 or abs(x) >= 1e4 else f"{x:.{digits}f}"
    return text.replace("-", MINUS)


def _ms(values) -> str:
    ok = _finite(values)
    if not ok:
        return f"undefined (n = 0 of {len(values)})"
    sd = _n(statistics.stdev(ok), 2) if len(ok) >= 2 else "undefined"
    se = _n(statistics.stdev(ok) / math.sqrt(len(ok)), 2) if len(ok) >= 2 else "undefined"
    return f"{_n(statistics.fmean(ok))} ± {sd} (n = {len(ok)} of {len(values)}), se {se}"


def _same(a, b) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    fa, fb = nan(a), nan(b)   # the file stores nan as null
    if not math.isfinite(fa) or not math.isfinite(fb):
        return not math.isfinite(fa) and not math.isfinite(fb)
    return math.isclose(fa, fb, rel_tol=1e-9, abs_tol=1e-12)


def _check(what: str, stored, recomputed) -> bool:
    CHECKED["numbers"] += 1
    if _same(stored, recomputed):
        return True
    PROBLEMS.append(what)
    print(f"  MISMATCH {what}: stored {stored!r}, recomputed {recomputed!r}")
    return False


def _mean(values) -> float:
    ok = _finite(values)
    return statistics.fmean(ok) if ok else math.nan


def trace(data: dict, transport_c: dict | None = None, transport_note: str = "",
          require: bool = False) -> None:
    p = data["pilot"]
    s = p["settings"]
    windows, estimators = s["windows"], s["estimators"]

    print("== Settings")
    for k, v in s.items():
        if k != "note":
            print(f"  {k}: {v}")
    print(f"  note: {s['note']}")
    secs = p["seconds_by_seed"]
    print(f"  seconds per seed: {[_n(x, 4) for x in secs]}")
    print(f"  seconds, sum over seeds: {_n(sum(secs))}; wall_seconds {_n(data.get('wall_seconds'))}"
          f", workers {data.get('workers')}")
    _check("seeds: n_seeds against seconds_by_seed", s["n_seeds"], len(secs))
    if "seconds" in p:
        _check("seconds: stored total = sum over seeds", p["seconds"], sum(secs))
    _check("seeds: n_seeds against sizes_by_seed", s["n_seeds"], len(p["sizes_by_seed"]))

    print("\n== Aim rates (months steady_from .. months; ties and nan as misses)")
    pooled = {}
    for w in windows:
        for e in estimators:
            a = p["aim_rate"][f"{w} {e}"]
            steep, every = a["steepest_half_by_seed"], a["all_edges_by_seed"]
            pooled[(w, e)] = a["steepest_half"]
            print(f"  W {w:>2} {e:<5} steepest half, pooled {_n(a['steepest_half'])}: {_ms(steep)}")
            print(f"  {'':10} all edges, pooled {_n(a['all_edges'])}: {_ms(every)}")
            _check(f"aim W {w} {e}: pooled steepest half = mean of seeds",
                   a["steepest_half"], _mean(steep))
            _check(f"aim W {w} {e}: pooled all edges = mean of seeds",
                   a["all_edges"], _mean(every))

    print("\n== Signal to noise")
    sn = p["signal_to_noise"]
    for w in windows:
        for e in estimators:
            r = sn["published_return"][f"{w} {e}"]
            print(f"  W {w:>2} {e:<5}")
            for name, label in (("gap_steepest_half", "gap, steep edges"),
                                ("gap_all_edges", "gap, all edges"),
                                ("r_hat_sd", "sd of R-hat")):
                v = r[name]
                print(f"    {label}: mean {_n(v['mean'])}; per seed "
                      f"{[_n(nan(x), 3) for x in v['by_seed']]}")
                _check(f"W {w} {e} {name}: mean = mean of seeds", v["mean"], _mean(v["by_seed"]))
    mr = sn["monthly_return"]
    print(f"  monthly coin return: sd_mean {_n(mr['sd_mean'])}")
    _check("monthly return sd_mean = mean of sd_by_seed", mr["sd_mean"],
           _mean([_mean(row) for row in mr["sd_by_seed"]]))
    mww = mr["months_without_wages_by_seed"]
    print(f"  months without wages per seed: {mww} (total {sum(mww)})")

    print("\n== Pilot choice")
    recomputed_rates = {}
    for w in windows:
        for e in estimators:
            recomputed_rates[(w, e)] = _mean(p["aim_rate"][f"{w} {e}"]["steepest_half_by_seed"])
    recomputed = tr.pilot_choice(recomputed_rates, threshold=s["threshold"])
    stored = p["choice"]
    stored_c = None if stored is None else list(stored)
    recomputed_c = None if recomputed is None else list(recomputed)
    print(f"  threshold {s['threshold']}; stored choice {stored_c}; recomputed {recomputed_c}")
    _check("choice: stored = recomputed from the mean of the seeds' rates", stored_c, recomputed_c)
    best = max(pooled.items(), key=lambda kv: kv[1])
    print(f"  highest pooled steepest-half rate: W {best[0][0]} {best[0][1]} at {_n(best[1])}")

    print("\n== Stored x")
    xs, x0 = p["x_by_seed"], p["x_seed0"]
    print(f"  x_by_seed: {len(xs)} seeds of {len(xs[0]) if xs else 0} months; "
          f"x_seed0: {len(x0)} months")
    _check("x_seed0 = x_by_seed[0]", x0, xs[0])
    _check("x_by_seed seeds = n_seeds", s["n_seeds"], len(xs))

    print("\n== Reproduction against stage 4c's default row (exact equality)")
    sizes = p["sizes_by_seed"]
    if transport_c is None:
        if require:
            print(f"  required but {transport_note}")
            _check("stage 4c file present", True, False)
        else:
            print(f"  skipped: {transport_note}")
    else:
        rows = [r for r in transport_c["returns"]["rows"]
                if (r["delta"], r["length"], r["price_sensitivity"], r["mobility"]) == DEFAULT_ROW]
        _check("stage 4c: exactly one default row", 1, len(rows))
        if len(rows) == 1:
            row = rows[0]["sizes"]
            for name in ("money", "coin_return"):
                ref = row[name]["by_seed"]
                if not _check(f"{name}: seed counts equal stage 4c", len(ref), len(sizes)):
                    continue
                for i, (r, b) in enumerate(zip(sizes, ref)):
                    a = r[name]
                    ok = a is not None and b is not None and a == b
                    CHECKED["numbers"] += 1
                    if not ok:
                        PROBLEMS.append(f"seed {i} {name}")
                        print(f"  MISMATCH seed {i} {name}: pilot {a!r}, stage 4c {b!r}")
                    elif name == "money":
                        print(f"  seed {i}: pilot {a!r}, stage 4c {b!r}: equal")
    print(f"  money pattern size, pilot: {_ms([r['money'] for r in sizes])}")
    print(f"  coin-return pattern size, pilot: {_ms([r['coin_return'] for r in sizes])}")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    require = "--require-4c" in argv
    argv = [a for a in argv if a != "--require-4c"]
    path = pathlib.Path(argv[0] if argv else "results/founders.json")
    tpath = pathlib.Path(argv[1] if len(argv) > 1 else "results/transport_c.json")
    PROBLEMS.clear()
    CHECKED["numbers"] = 0
    data = json.loads(path.read_text())
    tc, note = None, ""
    if tpath.exists():
        tc = json.loads(tpath.read_text())
    else:
        note = f"{tpath} not found"
    trace(data, tc, note, require)
    print(f"\nchecked {CHECKED['numbers']} stored values against recomputation: "
          f"{len(PROBLEMS)} mismatches")
    return 1 if PROBLEMS else 0


if __name__ == "__main__":
    sys.exit(main())

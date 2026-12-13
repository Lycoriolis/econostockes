"""Number trace for docs/results/15-transport.md: prints every number the document quotes from
`results/transport.json` (written by `uv run python -m experiments.transport.transport --out results
--workers 8`), and the wall time from `transport_timing.json` in the same folder, under the
document's section headings, in the document's order, recomputing what the file lets it. It runs
no model and imports nothing that runs one: only the pure measures of `econostockes.transport`.
The few numbers the document quotes from the design rather than from the file are printed as
"quoted from the design".

An S of the file (`{"mean", "sd", "values"}`) is printed as "mean ± sd": the mean and the sample
standard deviation (ddof 1), recomputed here from its `values` over the seeds where the value is
defined, and asserted equal to the stored `mean` and `sd` where those are not null. "(n = k of N)"
is added where only k of the row's N seeds have a value. A null is read as nan before it reaches
`transport.gap_in_se` or `transport.verdict`. A line marked "computed" holds a number that is not
a field of the file, with the method. "in se" is a gap in standard errors of that gap. A curve by
month (`by_month`) is stored only as its mean and sd over seeds, so its monthly means are printed
as stored; they are tied to recomputed values at a held curve's first month and its mean over the
steady months, and at the decay month of a curve after a last placing (below).

Asserted: the two identities of the run (every `unexplained_coins` is 0; with `reach` 0 no wage
and no job crosses markets); that `verdict.number` is `transport.verdict` of the three stored
inputs; that every stored gap in standard errors between two sets of stored values is
`transport.gap_in_se` of them, and a dip's or rebound's is its mean over its stored standard error
(the seeds' own curves are not stored, so that standard error is not recomputed); that each held
run and its fresh twin share their first month; and that each stored summary agrees with the
stored series it summarises (first and steady values, decay ratio, `decay_d`, build-up month, dip
and rebound against the monthly means of the seeds).

The age control (`experiments/transport_age.py`) is read from `transport_age.json` in the same
folder, if present, and printed at the end of section 4: its S recomputed as above, its two paired
gaps recomputed with `transport.gap_in_se`, its released and fresh values asserted equal to the
main file's, and its reading recomputed from the gaps.

Usage: uv run python -m experiments.transport.trace_transport [transport.json]
"""

import json
import math
import os
import statistics
import sys

import numpy as np
from scipy import stats

from econostockes import transport as tr
from experiments.money.trace_survival_b import _num

EXPERIMENTS = ("ordinary", "patterns", "pump", "reach")
KINDS = ("all", "spending", "wages", "movers")
STOCKS = ("employers", "residents", "unemployed_share", "employer_money_share", "log_price")
DIFFER_SE, OVERSHOOT_SE = 3, 4      # design section 6: means differ beyond 3 se; a dip beyond 4
K9_RANGE = (0.87, 1.01)             # design section 5: the diagnostics' measured ÷ rule
SIZE, SMALL = 0.3, 0.15
# Quoted from the design (its section 11), not from the file: what the runs can see, and the pumps.
UNSEEN_OVERSHOOT, UNSEEN_SEEDS = 0.05, 20   # an overshoot below about 5% of the size, 20 seeds
PUMP_SHARE = "2% to 6%"                     # a pump of 2% to 6% of a market's money a month
# The design's names of the verdicts (its section 8), as experiments/transport.py stores them.
VERDICT_NAMES = {1: "plain seepage", 2: "seepage with memory",
                 3: "seepage with memory and overshoot", 4: "undecided"}
MINUS = "−"
CHECKED = {"S": 0, "in_se": 0, "series": 0}
SEEN: set = set()                   # the distinct S recomputed, by identity


# ----- numbers ---------------------------------------------------------------------------------

def _nan(x) -> float:
    return math.nan if x is None else float(x)


def _vals(stat: dict) -> list[float]:
    return [_nan(x) for x in stat["values"]]


def _n(x, sig: int = 3) -> str:
    """A number as the document prints it: `sig` significant digits, a true minus sign."""
    if x is None or math.isnan(x):
        return "undefined"
    return _num(x, sig).replace("-", MINUS)


def _ms(values, scale: float = 1.0) -> str:
    """'mean ± sd' over the defined values, '(n = k of N)' where some are undefined."""
    ok = [x * scale for x in values if x is not None and math.isfinite(x)]
    if not ok:
        return "undefined"
    sd = _n(statistics.stdev(ok), 2) if len(ok) >= 2 else "undefined"
    tail = f" (n = {len(ok)} of {len(values)})" if len(ok) < len(values) else ""
    return f"{_n(statistics.fmean(ok))} ± {sd}{tail}"


def _s(stat: dict, scale: float = 1.0) -> str:
    """A stored S, recomputed from its values and checked against its stored mean and sd."""
    ok = [x for x in stat["values"] if x is not None]
    assert all(math.isfinite(x) for x in ok)
    if stat["mean"] is None:
        assert not ok
    else:
        assert math.isclose(statistics.fmean(ok), stat["mean"], rel_tol=1e-9, abs_tol=1e-12)
    if stat["sd"] is None:
        assert len(ok) < 2
    else:
        assert math.isclose(statistics.stdev(ok), stat["sd"], rel_tol=1e-9, abs_tol=1e-12)
    CHECKED["S"] += 1
    SEEN.add(id(stat))
    return _ms(stat["values"], scale)


def _count_s(o) -> int:
    """The S of the file: every object holding a mean, an sd and the seeds' values."""
    if isinstance(o, dict):
        return int({"mean", "sd", "values"} <= o.keys()) + sum(_count_s(v) for v in o.values())
    if isinstance(o, list):
        return sum(_count_s(v) for v in o)
    return 0


def _mean(stat: dict) -> float:
    ok = [x for x in stat["values"] if x is not None]
    return statistics.fmean(ok) if ok else math.nan


def _range(values, sig: int = 3) -> str:
    return f"{_n(min(values), sig)} to {_n(max(values), sig)}"


def _against(values, value: float) -> float:
    """computed: (mean of `values` − `value`) over the standard error of that mean, sd / √n:
    `transport.gap_in_se` with the fixed value on the other side."""
    values = [_nan(x) for x in values]
    return tr.gap_in_se(values, [value] * len(values), paired=False)


def _apart(a: dict, b: dict) -> float:
    """computed: two independent means, in standard errors of the gap (`transport.gap_in_se`)."""
    return tr.gap_in_se(_vals(a), _vals(b), paired=False)


def _paired(a: dict, b: dict) -> float:
    """computed: the paired difference seed by seed, in its standard errors."""
    return tr.gap_in_se(_vals(a), _vals(b), paired=True)


def _at_n(stat: dict, n: int) -> float:
    """computed: a paired difference's mean over its sd / √n, the gap in standard errors that n
    seeds would show at the strength of the row it comes from."""
    ok = [x for x in stat["values"] if x is not None]
    return statistics.fmean(ok) / (statistics.stdev(ok) / math.sqrt(n))


def _ratio_se(num: dict, den: dict) -> tuple[float, float]:
    """computed: the ratio of the means of two quantities from the same runs, and its standard
    error by the delta method: the sd over seeds of num − ratio × den, over √n times the mean of
    den."""
    a, b = _vals(num), _vals(den)
    ratio = statistics.fmean(a) / statistics.fmean(b)
    rest = [x - ratio * y for x, y in zip(a, b)]
    return ratio, statistics.stdev(rest) / (math.sqrt(len(a)) * statistics.fmean(b))


def _months(flags: list) -> str:
    """The months, counted from 1, where `flags` holds, as runs: '15 to 16, 18 to 27, 32'."""
    out, start = [], None
    for i, flag in enumerate(list(flags) + [False]):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            out.append(f"{start + 1}" if i - 1 == start else f"{start + 1} to {i}")
            start = None
    return ", ".join(out)


def _check_paired(stored: dict, a: dict, b: dict) -> None:
    """A stored paired difference is a − b seed by seed, and its in_se is gap_in_se of a and b."""
    diff = [x - y for x, y in zip(_vals(a), _vals(b))]
    for got, want in zip(stored["values"], diff):
        assert (got is None and math.isnan(want)) or math.isclose(got, want, abs_tol=1e-12)
    _s(stored)
    recomputed = tr.gap_in_se(_vals(a), _vals(b), paired=True)
    assert (stored["in_se"] is None and math.isnan(recomputed)) or math.isclose(
        stored["in_se"], recomputed, rel_tol=1e-9)
    CHECKED["in_se"] += 1


def _table(header: list, rows: list) -> None:
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(str(c) for c in row) + " |")


# ----- rows ------------------------------------------------------------------------------------

def _row(d: dict, experiment: str, **fields) -> dict:
    found = [r for r in d[experiment]["rows"] if all(r[k] == v for k, v in fields.items())]
    assert len(found) == 1, (experiment, fields)
    return found[0]


def _pat(d: dict, length: int, s: float, size: float = SIZE, graph: str = "ring") -> dict:
    return _row(d, "patterns", graph=graph, length=length, price_sensitivity=s, size=size)


def _ctl(d: dict, length: int, s: float, reach: float) -> dict:
    return _row(d, "reach", length=length, price_sensitivity=s, reach=reach)


def _pump(d: dict, k: int, coins: int, s: float) -> dict:
    return _row(d, "pump", n_markets=k, coins=coins, price_sensitivity=s)


def _ord(d: dict, graph: str, k: int, s: float) -> dict:
    return _row(d, "ordinary", graph=graph, n_markets=k, price_sensitivity=s)


def _label(r: dict) -> str:
    where = "grid" if r["graph"] == "torus" else "ring"
    out = f"{where}, length {r['length']}, s {r['price_sensitivity']:g}"
    if r["size"] != SIZE:
        out += f", size {r['size']:g}"
    if r["reach"] != 0.5:
        out += f", reach {r['reach']:g}"
    return out


def _where(r: dict) -> str:
    """An ordinary or pump row's graph, as the document names it."""
    return f"{'grid' if r.get('graph') == 'torus' else 'ring'} of {r['n_markets']}"


def _held_rows(d: dict) -> list:
    return [r for e in ("patterns", "reach") for r in d[e]["rows"]]


def _curves(d: dict) -> list:
    """Every curve after a last placing: (row, run)."""
    return [(r, run) for r in _held_rows(d) for run in ("fresh", "held") if r[run] is not None]


def _runs(d: dict, experiment: str) -> int:
    return sum(r["n_seeds"] * (2 if r.get("fresh") is not None else 1)
               for r in d[experiment]["rows"])


def _steady(d: dict) -> str:
    p = d["patterns"]["settings"]
    return f"{p['steady_from']} to {p['held_months']}"


def _ages(d: dict) -> dict:
    """computed from the settings: experiments/transport.py places a held pattern before months 1
    to held_months + 1 and a fresh one before month 1, months counted after the burn-in, and reads
    the decay ratio decay_month months after the last placing."""
    p = d["patterns"]["settings"]
    burn, held, decay = p["burn_in_months"], p["held_months"], p["decay_month"]
    assert all(d[e]["settings"]["burn_in_months"] == burn and d[e]["settings"]["held_months"]
               == held and d[e]["settings"]["decay_month"] == decay for e in ("patterns", "reach"))
    return {"burn": burn, "released": held + 1, "fresh_run": burn + 1,
            "released_run": burn + held + 1, "released_read": held + decay, "decay": decay,
            "apart": held}


def _k9(r: dict, when: str) -> tuple[float, float]:
    """computed: the spending part over the rule's value (the ratio of their means over seeds),
    and their paired difference, spending part − rule, in its standard errors."""
    sp, rule = r["held"]["d"]["spending"][when], r["held"]["rule_spending"][when]
    return _mean(sp) / _mean(rule), _paired(sp, rule)


def _k9_out(r: dict, when: str) -> bool:
    return not K9_RANGE[0] <= _k9(r, when)[0] <= K9_RANGE[1]


def _k9_fails(r: dict, when: str) -> bool:
    """This report's test of K9: outside the design's range and beyond three standard errors."""
    return _k9_out(r, when) and abs(_k9(r, when)[1]) > DIFFER_SE


def _dips(d: dict) -> list:
    """Every dip after a last placing: (row, run, dip, the spread across seeds it implies), that
    spread computed as the stored standard error × √n, n the row's seeds."""
    return [(r, run, r[run]["after"]["dip"],
             r[run]["after"]["dip"]["se"] * math.sqrt(r["n_seeds"]))
            for r, run in _curves(d) if r[run]["after"]["dip"] is not None]


# ----- checks of the summaries against the series ----------------------------------------------

def _check_series(d: dict) -> None:
    held_months = d["patterns"]["settings"]["held_months"]
    steady_from = d["patterns"]["settings"]["steady_from"]
    decay, window = d["patterns"]["settings"]["decay_month"], d["patterns"]["settings"]["window"]
    for r in _held_rows(d):
        h = r["held"]
        parts = [h["d"][kind] for kind in KINDS] + [h["rule_spending"], h["jobs"]]
        for part in parts:
            month = part["by_month"]["mean"]
            assert len(month) == held_months
            assert math.isclose(month[0], _mean(part["first"]), rel_tol=1e-9, abs_tol=1e-12)
            assert math.isclose(statistics.fmean(month[steady_from - 1:]), _mean(part["steady"]),
                                rel_tol=1e-9, abs_tol=1e-12)
            CHECKED["series"] += 1
        for key, part in (("wages", h["d"]["wages"]), ("jobs", h["jobs"])):
            steady = _nan(part["steady"]["mean"])
            assert h["build_up_month"][key] == tr.build_up_month(part["by_month"]["mean"], steady)
        _check_paired(h["steady_minus_first"]["all"], h["d"]["all"]["steady"],
                      h["d"]["all"]["first"])
        _check_paired(h["steady_minus_first"]["wages"], h["d"]["wages"]["steady"],
                      h["d"]["wages"]["first"])
        shrink = tr.shrink_factor(r["length"])
        for run in ("held", "fresh"):
            if r[run] is None:
                continue
            after = r[run]["after"]
            month = np.array(after["by_month"]["mean"])
            assert month.size == d["patterns"]["settings"]["after_months"]
            assert math.isclose(month[decay - 1], _mean(after["decay_ratio"]), rel_tol=1e-9)
            for got, ratio in zip(after["decay_d"]["values"], after["decay_ratio"]["values"]):
                want = tr.decay_coefficient(ratio, decay, shrink)
                assert (got is None and math.isnan(want)) or math.isclose(got, want, rel_tol=1e-12)
            _s(after["decay_d"])
            running = np.convolve(month, np.ones(window) / window, mode="valid")
            low = int(np.argmin(running))
            dip, rebound = after["dip"], after["rebound"]
            if running[low] < 0:
                assert dip["start"] == low + 1 and math.isclose(dip["mean"], running[low],
                                                                abs_tol=1e-12)
                later = running[low + window:]
                if later.size and later.max() > 0:
                    high = low + window + int(np.argmax(later))
                    assert rebound["start"] == high + 1 and math.isclose(
                        rebound["mean"], running[high], abs_tol=1e-12)
                else:
                    assert rebound is None
            else:
                assert dip is None and rebound is None
            for entry in (dip, rebound):
                if entry is not None:
                    assert math.isclose(entry["in_se"], entry["mean"] / entry["se"], rel_tol=1e-12)
            CHECKED["series"] += 1
        if r["fresh"] is not None:            # twins: one run up to the second placing
            for kind in KINDS:
                assert r["fresh"]["d_first"][kind]["values"] == h["d"][kind]["first"]["values"]
            _check_paired(r["decay_held_minus_fresh"], h["after"]["decay_ratio"],
                          r["fresh"]["after"]["decay_ratio"])


def _nulls(d: dict) -> dict:
    """Every null of the file by what it is: an undefined number (by field), or a field with
    nothing to store (no rule's value, no fresh twin, no dip or rebound, no build-up month)."""
    out: dict = {"undefined": {}, "nothing": {}}

    def count(group: str, name: str) -> None:
        out[group][name] = out[group].get(name, 0) + 1

    def walk(o, path, key):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}", k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]", key)
        elif o is None:
            if ".known." in path:
                count("nothing", "rule's value")
            elif ".build_up_month." in path:
                count("nothing", "build_up_month")
            elif key in ("fresh", "decay_held_minus_fresh", "dip", "rebound"):
                count("nothing", key)
            else:
                count("undefined", next(f for f in ("share_slope", "decay_d",
                                                    "coins_per_net_job", "in_se")
                                        if f".{f}" in path))

    walk(d, "result", "")
    return out


# ----- the document's sections, each in the document's order ------------------------------------

def header(d: dict, timing: dict | None) -> None:
    print("## header (before section 1)")
    settings = [d[e]["settings"] for e in EXPERIMENTS]
    seed = settings[0]["seed"]
    assert all(s["seed"] == seed and not s["quick"] for s in settings)
    total = sum(_runs(d, e) for e in EXPERIMENTS)
    if timing is None:
        print(f"seed {seed}; quick false in all {len(EXPERIMENTS)} experiments; {total} runs")
    else:
        assert timing["n_runs"] == total
        print(f"command: --workers {timing['workers']}; seed {seed}; quick false in all "
              f"{len(EXPERIMENTS)} experiments; {total} runs on {timing['workers']} workers; wall "
              f"time of the runs {timing['wall_seconds']:,.1f} s")
    rows = [r for e in EXPERIMENTS for r in d[e]["rows"]]
    assert all(r["unexplained_coins"] == 0 for r in rows)
    zero = [r for r in d["reach"]["rows"] if r["reach"] == 0]
    assert all(r["cross_market_wages"] == 0 and r["cross_market_jobs"] == 0 for r in zero)
    print(f"identities asserted: K8 (unexplained_coins 0 in all {len(rows)} rows) and K4 (no wage "
          f"and no job between markets in the {len(zero)} rows with reach 0)")
    decay = d["patterns"]["settings"]["decay_month"]
    print(f"printed as stored: the monthly means over seeds (by_month); checked at a held curve's "
          f"first month and its mean over months {_steady(d)} (its first and steady values) and "
          f"at month {decay} after a last placing (its decay ratio); build-up months, dips and "
          f"rebounds recomputed from them; the dips' se as stored")
    print(f"conventions: sample standard deviation (ddof 1); means differ beyond {DIFFER_SE} se; a "
          f"dip is an overshoot beyond {OVERSHOOT_SE} se")

    nulls = _nulls(d)
    undefined, nothing = nulls["undefined"], nulls["nothing"]
    decay_nulls = [(r, run) for r, run in _curves(d)
                   for x in r[run]["after"]["decay_d"]["values"] if x is None]
    assert len(decay_nulls) == undefined["decay_d"]
    assert all(run == "held" and r["length"] == 4 for r, run in decay_nulls)
    rule = nothing["rule's value"]
    print(f"nulls: {sum(undefined.values()) + sum(nothing.values())}; undefined numbers "
          f"{sum(undefined.values())}: share_slope {undefined['share_slope']}, decay_d "
          f"{undefined['decay_d']} (all in released runs at length 4), coins_per_net_job "
          f"{undefined['coins_per_net_job']}, in_se {undefined['in_se']}; nothing to store "
          f"{sum(nothing.values())}: rule's value {rule}, fresh {nothing['fresh']}, "
          f"decay_held_minus_fresh {nothing['decay_held_minus_fresh']}, dip {nothing['dip']}, "
          f"rebound {nothing['rebound']}, build_up_month {nothing['build_up_month']}")

    v, main = d["verdict"], _pat(d, 8, 0.0)
    h = main["held"]
    print(f"in short: ring of {main['n_markets']}, verdict {v['number']}, {v['name']}; length 8: "
          f"D first {_s(h['d']['all']['first'])}, D steady {_s(h['d']['all']['steady'])} over "
          f"held months {_steady(d)} ({_n(_nan(v['flow_builds']['in_se']))} se)")
    print(f"in short: wage part {_s(h['d']['wages']['first'])} to {_s(h['d']['wages']['steady'])};"
          f" job imbalance {_s(h['jobs']['first'])} to {_s(h['jobs']['steady'])}")
    print(f"in short: decay ratio released {_s(h['after']['decay_ratio'])} against fresh "
          f"{_s(main['fresh']['after']['decay_ratio'])} "
          f"({_n(_nan(v['state_matters']['in_se']))} se); the released one read "
          f"{_ages(d)['apart']} months later in the run (computed, section 4)")
    dips = [x["dip"]["in_se"] for x in v["overshoot"]["dips"]]
    print(f"in short: dips of the verdict's {len(dips)} curves {_n(max(dips))} to {_n(min(dips))} "
          f"se, none beyond {OVERSHOOT_SE}; quoted from the design: an overshoot below about "
          f"{UNSEEN_OVERSHOOT:.0%} of the size is not seen with {UNSEEN_SEEDS} seeds")
    zero8 = _ctl(d, 8, 0.0, 0.0)
    n = zero8["n_seeds"]
    print(f"in short: reach 0, length 8, s 0: flow builds "
          f"{_n(_nan(zero8['held']['steady_minus_first']['all']['in_se']))} se; D steady "
          f"{_s(zero8['held']['d']['all']['steady'])} against "
          f"{_n(zero8['known']['d_no_memory'])}; {n} seeds, which at the main row's strength "
          f"(computed, section 7) would show the flow building at "
          f"{_n(_at_n(h['steady_minus_first']['all'], n))} se and the faster decay at "
          f"{_n(_at_n(main['decay_held_minus_fresh'], n))} se")
    beyond = [(r, run) for r, run, dip, _ in _dips(d) if dip["in_se"] < -OVERSHOOT_SE]
    print(f"in short: curves after a last placing {len(_curves(d))}; dips beyond {OVERSHOOT_SE} "
          "se: " + "; ".join(f"{_label(r)}, {run}, {_n(r[run]['after']['dip']['in_se'])} se"
                             for r, run in beyond))
    ring32 = _ord(d, "ring", 32, 0.0)
    print(f"in short: regression, ring of 32, s 0: {_s(ring32['all_on_money'])}; against D first "
          f"{_n(_apart(ring32['all_on_money'], h['d']['all']['first']))} se, against D steady "
          f"{_n(_apart(ring32['all_on_money'], h['d']['all']['steady']))} se")
    ords = d["ordinary"]["rows"]
    k1 = sum(abs(_against(r["spent_share"]["values"], r["known"]["spent_share"])) > DIFFER_SE
             for r in ords)
    k9 = sorted({r["length"] for r in _held_rows(d) if _k9_fails(r, "steady")})
    print(f"in short: known answers failing in part: K1 in {k1} of {len(ords)} settings; K9 at "
          f"length {', '.join(str(x) for x in k9)} by this report's test")


def runs_and_method(d: dict) -> None:
    print("\n## 1. Runs and method")
    p = d["patterns"]["settings"]
    held = p["held_months"]
    print(f"placing: size {SIZE:g} ({SMALL:g} for the small size); a fresh pattern placed before "
          f"month 1; a held one before months 1 to {held + 1}, held months 1 to {held}; followed "
          f"for {p['after_months']} months after the last placing")
    agents = {d[e]["settings"]["agents_per_market"] for e in EXPERIMENTS}
    burn = {d[e]["settings"]["burn_in_months"] for e in EXPERIMENTS}
    assert len(agents) == 1 and len(burn) == 1
    burn_in = burn.pop()
    print(f"pump: from market 0 to the opposite market, before every month after the first "
          f"{burn_in}")
    assert all(r["reach"] == 0.5 for r in d["patterns"]["rows"])
    print(f"model: the base model; agents per market {agents.pop()}; reach 0.5 in every row of B; "
          f"the first {burn_in} months of every run discarded")

    rows = d["ordinary"]["rows"]
    months = {r["months"] for r in rows}
    assert len(months) == 1 and len({r["n_seeds"] for r in rows}) == 1
    graphs = list(dict.fromkeys(_where(r) for r in rows))
    side = math.isqrt(_ord(d, "torus", 36, 0.0)["n_markets"])
    named = [f"grid of {side} × {side} (torus of 36)" if g == "grid of 36" else g for g in graphs]
    by_graph = "; ".join(
        f"{g} at s " + ", ".join(f"{r['price_sensitivity']:g}" for r in rows if _where(r) == g)
        for g in graphs)
    print(f"A ordinary: {months.pop()} months kept; " + ", ".join(named) + f"; {by_graph}; seeds "
          f"{rows[0]['n_seeds']}; runs {_runs(d, 'ordinary')}")

    rows = d["patterns"]["rows"]
    groups = list(dict.fromkeys((r["graph"], r["length"], r["size"]) for r in rows))
    parts = []
    for graph, length, size in groups:
        members = [r for r in rows if (r["graph"], r["length"], r["size"]) == (graph, length, size)]
        head = f"the grid at length {length}" if graph == "torus" else f"length {length}"
        if size != SIZE:
            head += f" at size {size:g}"
        if all(r["fresh"] is None for r in members):
            head += ", held only"
        parts.append(head + " at " + ", ".join(f"s {r['price_sensitivity']:g} ({r['n_seeds']} "
                                               "seeds)" for r in members))
    seeds = sorted({r["n_seeds"] for r in rows})
    print(f"B patterns: ring of 32, grid of {side} × {side}; " + "; ".join(parts) + "; seeds "
          + " or ".join(str(x) for x in seeds) + f"; runs {_runs(d, 'patterns')}")

    rows = d["pump"]["rows"]
    parts = []
    for k in dict.fromkeys(r["n_markets"] for r in rows):
        members = [r for r in rows if r["n_markets"] == k]
        coins = list(dict.fromkeys(r["coins"] for r in members))
        sens = list(dict.fromkeys(r["price_sensitivity"] for r in members))
        months = {(r["months"], r["discarded_months"]) for r in members}
        assert len(months) == 1
        kept, dropped = months.pop()
        parts.append(f"ring of {k} at " + ", ".join(f"{c:,}" for c in coins) + " coins a month, s "
                     + " and ".join(f"{s:g}" for s in sens) + f", {kept} months with the first "
                     f"{dropped} discarded")
    assert len({r["n_seeds"] for r in rows}) == 1
    print("C pump: " + ", ".join(f"ring of {k}" for k in dict.fromkeys(r["n_markets"] for r in rows))
          + "; " + "; ".join(parts) + f"; seeds {rows[0]['n_seeds']}; runs {_runs(d, 'pump')}")

    rows = d["reach"]["rows"]
    assert all(r["graph"] == "ring" and r["n_markets"] == 32 and r["size"] == SIZE
               and r["fresh"] is not None for r in rows)
    assert len({r["n_seeds"] for r in rows}) == 1
    reaches = list(dict.fromkeys(r["reach"] for r in rows))
    parts = [f"reach {x:g} at " + "; ".join(f"length {r['length']} and s {r['price_sensitivity']:g}"
                                           for r in rows if r["reach"] == x) for x in reaches]
    print("D reach: reach " + " or ".join(f"{x:g}" for x in reaches) + "; ring of 32; "
          + "; ".join(parts) + f"; size {SIZE:g}, fresh and held; seeds {rows[0]['n_seeds']}; "
          f"runs {_runs(d, 'reach')}")

    print(f"twins: a held run and its fresh twin share held month 1 in every row with a twin "
          f"(asserted); D first and D over held months {_steady(d)} come from the same held runs")
    print(f"measures: D first is held month 1, D steady the mean over held months {_steady(d)}; "
          f"coins per net job over held months {_steady(d)}; the decay ratio "
          f"{p['decay_month']} months after the last placing; dip and rebound over "
          f"{p['window']}-month running means")
    print(f"the rule's D with no memory (known.d_no_memory, K5): ring "
          f"{_n(_pat(d, 8, 0.0)['known']['d_no_memory'])}, grid "
          f"{_n(_pat(d, 6, 0.0, graph='torus')['known']['d_no_memory'])}")


def known_answers(d: dict) -> None:
    print("\n## 2. Known answers")
    print(f"a known answer holds within {DIFFER_SE} se of the measured mean (computed: (mean − "
          "rule) / (sd / √n), transport.gap_in_se with the rule's value on the other side)")
    ords = d["ordinary"]["rows"]
    zero = [r for r in d["reach"]["rows"] if r["reach"] == 0]
    held = _held_rows(d)

    print("\n### the summary table")
    rules = {_n(r["known"]["spent_share"], 4) for r in ords}      # the same to four digits
    assert len(rules) == 1
    k1 = [(r, _against(r["spent_share"]["values"], r["known"]["spent_share"])) for r in ords]
    k1_fails = [(r, g) for r, g in k1 if abs(g) > DIFFER_SE]
    print(f"K1: rule {rules.pop()}; measured {_range([_mean(r['spent_share']) for r in ords])}"
          f" in the {len(ords)} ordinary settings; fails in {len(k1_fails)} of {len(ords)}: "
          + "; ".join(f"the {_where(r)} at s {r['price_sensitivity']:g}, {_s(r['spent_share'])}, "
                      f"{_n(g)} se" for r, g in k1_fails)
          + f"; holds in the other {len(ords) - len(k1_fails)}")
    k2 = [(r, _against(r["leaving_share"]["values"], r["known"]["leaving_share"])) for r in ords
          if r["known"]["leaving_share"] is not None]
    assert all(r["price_sensitivity"] == 0 for r, _ in k2)
    assert all(math.isclose(r["known"]["leaving_share"], 4 / 5 if r["graph"] == "torus" else 2 / 3)
               for r, _ in k2)
    print("K2 (s 0): rule 2/3 on a ring, 4/5 on the grid; measured "
          + ", ".join(f"{_s(r['leaving_share'])} ({_where(r)})" for r, _ in k2)
          + f"; in se {_range([g for _, g in k2])}; holds in "
          f"{sum(abs(g) <= DIFFER_SE for _, g in k2)} of {len(k2)}")
    k3 = [(r, _against(r["share_slope"]["values"], 1.0)) for r in ords
          if r["known"]["share_slope"] is not None]
    assert {id(r) for r, _ in k3} == {id(r) for r in ords if r["price_sensitivity"] > 0}
    lo = min((r for r, _ in k3), key=lambda r: _mean(r["share_slope"]))
    hi = max((r for r, _ in k3), key=lambda r: _mean(r["share_slope"]))
    print(f"K3: slope from {_s(lo['share_slope'])} to {_s(hi['share_slope'])}, against 1, in the "
          f"{len(k3)} settings with s above 0; in se {_range([g for _, g in k3])}; holds in "
          f"{sum(abs(g) <= DIFFER_SE for _, g in k3)} of {len(k3)}")
    print(f"K4 (reach 0): rule none; {sum(r['cross_market_wages'] for r in zero)} coins and "
          f"{sum(r['cross_market_jobs'] for r in zero)} jobs between markets in all "
          f"{sum(2 * r['n_seeds'] for r in zero)} runs; holds")
    rule = {r["known"]["d_no_memory"] for r in zero}
    assert len(rule) == 1
    rule = rule.pop()
    s0 = [r for r in zero if r["price_sensitivity"] == 0]
    k5 = [_against(r["held"]["d"]["all"][w]["values"], rule) for r in s0
          for w in ("first", "steady")]
    print(f"K5 (reach 0, s 0; checked on D first and D steady, not month by month): rule "
          f"{_n(rule)}; D steady "
          + " and ".join(f"{_s(r['held']['d']['all']['steady'])} at length {r['length']}"
                         for r in s0)
          + "; D first " + " and ".join(_s(r["held"]["d"]["all"]["first"]) for r in s0)
          + f"; in se {_range(k5)}; holds in {sum(abs(g) <= DIFFER_SE for g in k5)} of {len(k5)}")
    k6 = [_against(r["held"]["d"]["all"]["first"]["values"], rule) for r in zero]
    print(f"K6 (reach 0, first held month): rule {_n(rule)}; "
          + ", ".join(f"{_s(r['held']['d']['all']['first'])} at s {r['price_sensitivity']:g}"
                      for r in zero)
          + f"; in se {_range(k6)}; holds in {sum(abs(g) <= DIFFER_SE for g in k6)} of {len(k6)}")
    pumps = d["pump"]["rows"]
    assert all(math.isclose(r["known"]["edge_flow"], r["coins"] / 2) for r in pumps)
    k7 = [_against(r["edge_flow"]["all"]["values"], r["known"]["edge_flow"]) for r in pumps]
    print(f"K7: rule half the pump; {len(k7)} pump rows; in se {_range(k7)}; holds in "
          f"{sum(abs(g) <= DIFFER_SE for g in k7)} of {len(k7)}")
    total = sum(_runs(d, e) for e in EXPERIMENTS)
    print(f"K8: identity; 0 coins unexplained in every market and month of all {total} runs; holds")
    ratios = [_k9(r, "steady")[0] for r in held]
    fails = [(r, w) for r in held for w in ("first", "steady") if _k9_fails(r, w)]
    assert all(w == "steady" for _, w in fails) and len({r["length"] for r, _ in fails}) == 1
    print(f"K9: measured ÷ rule (computed) {_range(ratios, 4)} over held months {_steady(d)}; "
          f"fails at length {fails[0][0]['length']} over held months {_steady(d)}, at "
          + " and at ".join(f"s {r['price_sensitivity']:g}" for r, _ in fails)
          + f"; holds in the other {len(held) - len(fails)} held rows, and in every first month")

    print("\n### K1 to K3, ordinary runs (gap in se, computed: (mean − rule) / (sd / √n))")
    rows = []
    for r in ords:
        k = r["known"]
        k2_cell = (f"{_s(r['leaving_share'])} vs {_n(k['leaving_share'])}, "
                   f"{_n(_against(r['leaving_share']['values'], k['leaving_share']))}"
                   if k["leaving_share"] is not None else "–")
        k3_cell = (f"{_s(r['share_slope'])} vs 1, {_n(_against(r['share_slope']['values'], 1.0))}"
                   if k["share_slope"] is not None else _s(r["share_slope"]))
        rows.append([_where(r), f"{r['price_sensitivity']:g}", _n(k["spent_share"], 4),
                     _s(r["spent_share"]),
                     _n(_against(r["spent_share"]["values"], k["spent_share"])), k2_cell, k3_cell,
                     _s(r["share_gap"])])
    _table(["graph", "s", "K1 rule", "K1 measured", "K1 in se", "K2 measured vs rule, in se",
            "K3 slope vs rule, in se", "K3 largest gap"], rows)
    (r, g), = k1_fails
    assert r is _ord(d, "ring", 16, 0.0)
    assert all(x < r["known"]["spent_share"] for x in r["spent_share"]["values"])
    others = [(o, x) for o, x in k1 if o is not r]
    assert all(abs(x) <= DIFFER_SE for _, x in others)
    ring32 = next(x for o, x in others if o is _ord(d, "ring", 32, 0.0))
    print(f"K1 on the ring of 16 at s 0: all {r['n_seeds']} seeds below the rule's value: "
          + ", ".join(_n(x, 4) for x in r["spent_share"]["values"])
          + f"; by {_n(_mean(r['spent_share']) / r['known']['spent_share'] - 1, 2)} of it "
          f"(computed: the mean over the rule's value, minus 1); within {DIFFER_SE} se in the other "
          f"{len(others)} settings, the ring of 32 at s 0 among them ({_n(ring32)} se)")
    # computed: the chance that a true answer fails a check of three standard errors, P(|t| > 3)
    # for Student's t with n − 1 degrees of freedom, n the seeds behind the check
    by_ord = ([x["spent_share"] for x in ords] + [x["leaving_share"] for x, _ in k2]
              + [x["share_slope"] for x, _ in k3] + [x["edge_flow"]["all"] for x in pumps])
    by_zero = ([x["held"]["d"]["all"][w] for x in s0 for w in ("first", "steady")]
               + [x["held"]["d"]["all"]["first"] for x in zero if x["price_sensitivity"] != 0])
    assert len(by_zero) == len(k5) + len(k6) - len(s0)     # K6 at s 0 is K5's D first
    n_of = lambda c: sum(v is not None for v in c["values"])     # the seeds behind a check
    chance = lambda n: 2 * stats.t.sf(DIFFER_SE, n - 1)
    few, many = {n_of(c) for c in by_ord}, {n_of(c) for c in by_zero}
    assert len(few) == 1 and len(many) == 1
    few, many = few.pop(), many.pop()
    chances = [chance(n_of(c)) for c in by_ord + by_zero]
    count, expected = len(chances), sum(chances)
    print(f"K1, K2, K3, K5, K6 and K7: with {few} seeds a true answer fails a check of {DIFFER_SE} "
          f"se with chance {_n(chance(few))}; over the {count} checks against a rule's value "
          f"(those K5 and K6 share counted once; on {few} seeds or, in the reach 0 rows, {many}) "
          f"{_n(expected)} failures expected if every answer held (computed: P(|t| > {DIFFER_SE}) "
          f"for Student's t with n − 1 degrees of freedom, n the seeds behind the check, "
          f"scipy.stats.t; the count the sum of the {count} chances); K9 not among them, its test "
          "also asking for the ratio outside a range")
    blind = [r for r in ords if r["share_slope"]["mean"] is None]
    assert all(r["price_sensitivity"] == 0 for r in blind)
    print(f"K3: the slope is 1 if shoppers follow the weights, 0 if they ignore them, undefined in "
          f"the {len(blind)} settings at s 0; the largest gap, row means "
          f"{_range([_mean(r['share_gap']) for r in ords])} in every setting")

    print("\n### K4, K5 and K6: the reach 0 rows (rule: known.d_no_memory; in se computed, as above)")
    rows = []
    for r in zero:
        h = r["held"]
        rows.append([_label(r), r["cross_market_wages"], r["cross_market_jobs"], _n(rule),
                     _s(h["d"]["all"]["first"]),
                     _n(_against(h["d"]["all"]["first"]["values"], rule)),
                     _s(h["d"]["all"]["steady"]),
                     _n(_against(h["d"]["all"]["steady"]["values"], rule)),
                     _s(h["d"]["wages"]["first"]), _s(h["d"]["wages"]["steady"])])
    _table(["row", "wages between markets", "jobs between markets", "rule", "D first", "in se",
            "D steady", "in se", "wage part first", "wage part steady"], rows)
    half = _ctl(d, 8, 0.5, 0.0)
    print(f"cross_market_wages and cross_market_jobs: summed over the {2 * zero[0]['n_seeds']} "
          f"runs of a row and every month after the first "
          f"{d['reach']['settings']['burn_in_months']}; K5 checked on D first and on D steady, "
          f"held months {_steady(d)}; read at s 0 only; at s 0.5 D steady "
          f"{_s(half['held']['d']['all']['steady'])}")

    print("\n### K7, the pump (rule: known.edge_flow; in se computed, as above)")
    rows = []
    for r in pumps:
        rule7 = r["known"]["edge_flow"]
        rows.append([_where(r), f"{r['coins']:,}", f"{r['price_sensitivity']:g}", _n(rule7),
                     _s(r["edge_flow"]["all"]),
                     _n(_against(r["edge_flow"]["all"]["values"], rule7))])
    _table(["graph", "coins a month", "s", "half the pump", "net flow per edge", "in se"], rows)

    every = [r["unexplained_coins"] for e in EXPERIMENTS for r in d[e]["rows"]]
    print(f"\nK8: checked in every market and month, the "
          f"{d['ordinary']['settings']['burn_in_months']} discarded months included; "
          f"unexplained_coins (a row's largest over its runs, the sum for pattern and reach rows) "
          f"is {max(every)} in all {len(every)} rows")

    print("\n### K9: the spending part of D against the rule (rule_spending)")
    print("÷ (computed): mean of the spending part over seeds ÷ mean of the rule's value; in se "
          "(computed): the paired difference, spending part − rule, seed by seed")
    rows = []
    for r in held:
        cells = [_label(r)]
        for when in ("first", "steady"):
            ratio, gap = _k9(r, when)
            cells += [_s(r["held"]["d"]["spending"][when]), _s(r["held"]["rule_spending"][when]),
                      _n(ratio, 4), _n(gap)]
        rows.append(cells)
    _table(["row", "first: spending part", "rule", "÷", "in se", "13 to 24: spending part",
            "rule", "÷", "in se"], rows)
    print(f"the design's diagnostic range: {(K9_RANGE[1] - 1):.0%} above the rule's value to "
          f"{(1 - K9_RANGE[0]):.0%} below it, measured ÷ rule from {K9_RANGE[0]} to {K9_RANGE[1]}")
    print(f"fails (outside the range and beyond {DIFFER_SE} se): "
          + "; ".join(f"length {r['length']}, held months {_steady(d)}: {_n(_k9(r, 'steady')[0], 4)}"
                      f" at s {r['price_sensitivity']:g} ({_n(_k9(r, 'steady')[1])} se)"
                      for r, _ in fails))
    beyond_only = [(r, w) for r in held for w in ("first", "steady")
                   if abs(_k9(r, w)[1]) > DIFFER_SE and not _k9_out(r, w)]
    print(f"beyond {DIFFER_SE} se only: "
          + "; ".join(f"length {r['length']} at s {r['price_sensitivity']:g}, held months "
                      f"{_steady(d) if w == 'steady' else 1}: {_n(_k9(r, w)[0], 4)}, "
                      f"{_n(_k9(r, w)[1])}" for r, w in beyond_only))
    out_steady = [r for r in held if _k9_out(r, "steady") and not _k9_fails(r, "steady")]
    assert all(_k9(r, "steady")[0] > K9_RANGE[1] and abs(_k9(r, "steady")[1]) < 1
               for r in out_steady)
    out_first = [r for r in held if _k9_out(r, "first") and not _k9_fails(r, "first")]
    print(f"outside the range only: held months {_steady(d)}, {len(out_steady)} rows, all above it, "
          f"÷ {_range([_k9(r, 'steady')[0] for r in out_steady], 4)}, each within 1 se; first "
          f"held month, {len(out_first)} rows")
    dist = []
    for r, _ in fails:
        ratio, se = _ratio_se(r["held"]["d"]["spending"]["steady"],
                              r["held"]["rule_spending"]["steady"])
        assert math.isclose(ratio, _k9(r, "steady")[0], rel_tol=1e-12)
        dist.append((r, (K9_RANGE[0] - ratio) / se, se))
    assert all(x <= DIFFER_SE for _, x, _ in dist)
    print(f"the failing ratios below {K9_RANGE[0]}, in their own standard errors (computed: "
          f"({K9_RANGE[0]} − ratio) / se): "
          + " and ".join(f"{_n(x)} (s {r['price_sensitivity']:g})" for r, x, _ in dist)
          + f" below {K9_RANGE[0]}, within {DIFFER_SE}; the standard errors (computed: the delta "
          "method for a ratio of two means from the same runs, the sd over seeds of spending "
          "part − ratio × rule, over √n times the mean of the rule): "
          + " and ".join(_n(se, 2) for _, _, se in dist))
    firsts = [_k9(r, "first")[1] for r in held]
    print(f"first held month: largest gap {_n(max(abs(g) for g in firsts))} se")
    zero_ratios = [_k9(r, "steady")[0] for r in zero]
    assert all(x >= 1 for x in zero_ratios)
    print(f"reach 0 rows, held months {_steady(d)}: ÷ {_range(zero_ratios, 4)}")


def held_flow(d: dict) -> None:
    print("\n## 3. The flow that answers a held difference")
    print(f"ring of 32, s 0, size {SIZE:g}; steady − first is stored for all flows and wages, "
          "computed seed by seed for spending and movers (in se: transport.gap_in_se, paired)")
    rows, movers = [], []
    for length in (4, 8, 16):
        h = _pat(d, length, 0.0)["held"]
        for kind in KINDS:
            first, steady = h["d"][kind]["first"], h["d"][kind]["steady"]
            if kind in h["steady_minus_first"]:
                gap = h["steady_minus_first"][kind]
                diff, in_se = _s(gap), _n(_nan(gap["in_se"]))
            else:
                values = [s - f for s, f in zip(_vals(steady), _vals(first))]
                diff = _ms(values) + " (computed)"
                in_se = _n(_paired(steady, first)) + " (computed)"
                if kind == "movers":
                    movers += [_mean(first), _mean(steady), statistics.fmean(values)]
            build = h["build_up_month"]["wages"] if kind == "wages" else "–"
            rows.append([length, kind, _s(first), _s(steady), diff, in_se, build])
    _table(["length", "part", "D first", "D steady", "steady − first", "in se",
            "build-up month"], rows)
    h = _pat(d, 8, 0.0)["held"]
    print(f"length 8: D first {_s(h['d']['all']['first'])}, D steady {_s(h['d']['all']['steady'])}"
          f" over held months {_steady(d)}; steady − first {_s(h['steady_minus_first']['all'])}, "
          f"{_n(h['steady_minus_first']['all']['in_se'])} se; wage part "
          f"{_s(h['d']['wages']['first'])} to {_s(h['d']['wages']['steady'])}, "
          f"{_n(h['steady_minus_first']['wages']['in_se'])} se")
    wages, every = h["d"]["wages"]["by_month"]["mean"], h["d"]["all"]["by_month"]["mean"]
    print("length 8, wage part, seed means: " + ", ".join(_n(x) for x in wages[:6])
          + f" in held months 1 to 6; past half its steady value in month "
          f"{h['build_up_month']['wages']}, its build-up month; at {_n(wages[3])} by month 4")
    print("length 8, all flows, seed means: " + ", ".join(_n(x) for x in every[:6])
          + " in the same months")
    print(f"length 8: spending part {_s(h['d']['spending']['first'])} to "
          f"{_s(h['d']['spending']['steady'])}, "
          f"{_n(_paired(h['d']['spending']['steady'], h['d']['spending']['first']))} se "
          f"(computed); movers' part at most {_n(max(abs(x) for x in movers))} in size in every "
          "mean of the table")
    four, sixteen = _pat(d, 4, 0.0)["held"], _pat(d, 16, 0.0)
    s16 = sixteen["held"]
    print(f"length 4: D {_s(four['d']['all']['first'])} to {_s(four['d']['all']['steady'])} "
          f"({_n(four['steady_minus_first']['all']['in_se'])} se); wage part "
          f"{_s(four['d']['wages']['first'])} to {_s(four['d']['wages']['steady'])} "
          f"({_n(four['steady_minus_first']['wages']['in_se'])}); build-up month "
          f"{four['build_up_month']['wages']}")
    print(f"length 16: D steady {_s(s16['d']['all']['steady'])}; wage part "
          f"{_s(s16['d']['wages']['first'])} to {_s(s16['d']['wages']['steady'])} "
          f"({_n(s16['steady_minus_first']['wages']['in_se'])} se); build-up month "
          f"{s16['build_up_month']['wages']}; D steady − first "
          f"{_n(s16['steady_minus_first']['all']['in_se'])} se; {sixteen['n_seeds']} seeds at "
          "length 16")
    rows = [_pat(d, length, 0.0)["held"] for length in (4, 8, 16)]
    print(f"wage part in held month 1 at lengths 4, 8, 16: "
          f"{_range([_mean(x['d']['wages']['first']) for x in rows])}; job imbalance at the end of "
          f"held month 1: {_range([_mean(x['jobs']['first']) for x in rows])} ("
          + ", ".join(_s(x["jobs"]["first"]) for x in rows) + ")")
    z = _ctl(d, 8, 0.0, 0.0)["held"]
    assert all(x == 0 for x in z["d"]["wages"]["by_month"]["mean"])
    print("figure 15-build_up: in the panel with reach 0 the wage part is 0 in every held month")


def fresh_against_released(d: dict) -> None:
    print("\n## 4. Fresh against released")
    rows = []
    for r in d["patterns"]["rows"]:
        if r["fresh"] is None:
            continue
        gap = r["decay_held_minus_fresh"]
        rows.append([_label(r), _s(r["fresh"]["after"]["decay_ratio"]),
                     _s(r["held"]["after"]["decay_ratio"]), _s(gap), _n(_nan(gap["in_se"])),
                     _s(r["fresh"]["after"]["decay_d"]), _s(r["held"]["after"]["decay_d"])])
    _table(["row", "decay ratio, fresh", "released", "released − fresh", "in se",
            "decay_d, fresh", "decay_d, released"], rows)
    main = _pat(d, 8, 0.0)
    gap = main["decay_held_minus_fresh"]
    print(f"length 8, s 0: fresh {_s(main['fresh']['after']['decay_ratio'])}, released "
          f"{_s(main['held']['after']['decay_ratio'])}; released − fresh {_s(gap)}, "
          f"{_n(gap['in_se'])} se")
    a = _ages(d)
    print(f"age (computed from the settings): months counted after the {a['burn']} months of "
          f"burn-in; fresh placed before month 1, month {a['fresh_run']} of the run; released "
          f"placed last before month {a['released']}, month {a['released_run']} of the run; its "
          f"three months {a['released']} to {a['released_read']}, {a['apart']} months after the "
          f"fresh one's, 1 to {a['decay']}")
    print(f"length 8, s 0: decay_d fresh {_s(main['fresh']['after']['decay_d'])}, released "
          f"{_s(main['held']['after']['decay_d'])}; D first {_s(main['held']['d']['all']['first'])}"
          f", D steady {_s(main['held']['d']['all']['steady'])}")
    pats = [r for r in d["patterns"]["rows"] if r["fresh"] is not None]
    beyond = [_pat(d, 8, 0.0), _pat(d, 8, 0.5), _pat(d, 4, 0.0), _pat(d, 6, 0.0, graph="torus"),
              _pat(d, 6, 0.5, graph="torus")]
    within = [_pat(d, 16, 0.0), _pat(d, 16, 0.5), _pat(d, 4, 0.5)]
    assert {id(r) for r in pats if abs(r["decay_held_minus_fresh"]["in_se"]) > DIFFER_SE} == {
        id(r) for r in beyond}
    assert {id(r) for r in pats} == {id(r) for r in beyond + within}
    print(f"released − fresh below zero in {sum(r['decay_held_minus_fresh']['mean'] < 0 for r in pats)}"
          f" of {len(pats)} rows; beyond {DIFFER_SE} se in {len(beyond)}: "
          + "; ".join(f"{_label(r)}, {_n(r['decay_held_minus_fresh']['in_se'])}" for r in beyond)
          + "; within: "
          + "; ".join(f"{_label(r)}, {_n(r['decay_held_minus_fresh']['in_se'])}" for r in within))
    four = {s: _pat(d, 4, s) for s in (0.0, 0.5)}
    missing = {s: [i for i, x in enumerate(r["held"]["after"]["decay_d"]["values"]) if x is None]
               for s, r in four.items()}
    ratios = {s: [four[s]["held"]["after"]["decay_ratio"]["values"][i] for i in missing[s]]
              for s in four}
    assert all(x <= 0 for s in four for x in ratios[s])
    assert all(x is not None for s in four for x in four[s]["fresh"]["after"]["decay_d"]["values"])
    assert all(x is not None for r, run in _curves(d)
               for x in r[run]["after"]["decay_ratio"]["values"])
    print("decay_d at length 4:")
    print(f"length 4: released ratio {_s(four[0.0]['held']['after']['decay_ratio'])} at s 0; "
          f"decay_d undefined in {len(missing[0.0])} of {four[0.0]['n_seeds']} released runs at "
          f"s 0 and {len(missing[0.5])} of {four[0.5]['n_seeds']} at s 0.5, ratios "
          + ", ".join(_n(x) for x in ratios[0.0]) + "; " + ", ".join(_n(x) for x in ratios[0.5])
          + f"; decay_d over the other seeds {_s(four[0.0]['held']['after']['decay_d'])} and "
          f"{_s(four[0.5]['held']['after']['decay_d'])}; decay ratios defined in every seed")
    window = d["patterns"]["settings"]["window"]
    rows = []
    for r, run in _curves(d):
        cells = [_label(r), "fresh" if run == "fresh" else "released"]
        for entry in (r[run]["after"]["dip"], r[run]["after"]["rebound"]):
            if entry is None:
                cells += ["none", "", "", ""]
            else:
                cells += [f"{entry['start']} to {entry['start'] + window - 1}", _n(entry["mean"]),
                          _n(entry["se"], 2), _n(entry["in_se"])]
        rows.append(cells)
    _table(["row", "run", "dip: months", "mean", "se", "in se", "rebound: months", "mean", "se",
            "in se"], rows)
    vd = d["verdict"]["overshoot"]["dips"]
    means = [x["dip"]["mean"] for x in vd]
    assert all(abs(x) < UNSEEN_OVERSHOOT for x in means)
    print(f"the verdict's {len(vd)} curves (lengths 4 and 8, s 0, fresh and released): dips "
          + ", ".join(_n(x["dip"]["in_se"]) for x in vd)
          + f" se; six-month means {_n(max(means))} to {_n(min(means))}; none beyond "
          f"{OVERSHOOT_SE}")
    print(f"quoted from the design: an overshoot below about {UNSEEN_OVERSHOOT:.0%} of the size is "
          f"not seen with {UNSEEN_SEEDS} seeds (its section 11); the threshold of {OVERSHOOT_SE} "
          f"is for the deepest of some forty windows on each of the verdict's {len(vd)} curves "
          "(its section 6)")
    dips = _dips(d)
    found = [x for x in dips if x[2]["in_se"] < -OVERSHOOT_SE]
    assert len(found) == 1
    r, run, dip, sd = found[0]
    others = [x[3] for x in dips if x is not found[0]]
    assert dip["se"] == min(x[2]["se"] for x in dips) and sd < min(others)
    print(f"all {len(_curves(d))} curves: one dip beyond {OVERSHOOT_SE} se, {_label(r)}, {run}: "
          f"{_n(dip['in_se'])} se, months {dip['start']} to {dip['start'] + window - 1}, mean "
          f"{_n(dip['mean'])}, se {_n(dip['se'], 2)}")
    print(f"its se is the smallest of the {len(dips)} dips; the spread across seeds it implies "
          f"(computed: the stored se × √n, n the row's seeds) {_n(sd, 2)}, against "
          f"{_range(others, 2)} for the other {len(others)}")
    rebounds = [(r, run, r[run]["after"]["rebound"], r[run]["after"]["dip"])
                for r, run in _curves(d) if r[run]["after"]["rebound"] is not None]
    r, run, top, before = max(rebounds, key=lambda x: x[2]["in_se"])
    assert top["in_se"] <= OVERSHOOT_SE
    print(f"largest rebound {_n(top['in_se'])} se ({_label(r)}, "
          f"{'released' if run == 'held' else 'fresh'}, months {top['start']} to "
          f"{top['start'] + window - 1}), after a dip of {_n(before['in_se'])} se; no rebound "
          f"beyond {OVERSHOOT_SE}")


def age_control(d: dict, age: dict | None) -> None:
    """The end of section 4: a fresh pattern placed as late in the run as the released one."""
    if age is None:
        print("age control: no transport_age.json beside the file")
        return
    st = age["settings"]
    main = _pat(d, st["length"], st["price_sensitivity"])
    assert age["released"]["values"] == main["held"]["after"]["decay_ratio"]["values"]
    assert age["fresh"]["values"] == main["fresh"]["after"]["decay_ratio"]["values"]
    assert age["fresh_reproduced"]["exact"]
    late = age["late"]["decay_ratio"]
    hold = _paired(late, age["released"])
    old = _paired(late, age["fresh"])
    for stored, a, b in ((age["late_minus_released"], late, age["released"]),
                         (age["late_minus_fresh"], late, age["fresh"])):
        _check_paired(stored, a, b)
    differs = {"hold": abs(hold) > 3, "age": abs(old) > 3}
    reading = ("hold" if differs["hold"] and not differs["age"] else
               "age" if differs["age"] and not differs["hold"] else "not separated")
    assert differs == age["differs"] and reading == age["reading"]
    print(f"age control (transport_age.json; {st['n_seeds']} seeds, length {st['length']}, "
          f"s {st['price_sensitivity']:g}): placed once before month {st['late_start']}, its decay "
          f"ratio read at the end of month {st['late_start'] + st['decay_month'] - 1}; every fresh "
          f"run re-run and reproduced exactly")
    print(f"late {_s(late)}; released {_s(age['released'])}; fresh {_s(age['fresh'])}")
    print(f"late − released {_s(age['late_minus_released'])}, {_n(hold)} se (paired); "
          f"late − fresh {_s(age['late_minus_fresh'])}, {_n(old)} se (paired); reading: {reading}")
    print(f"wall time {age['wall_seconds']:.0f} s")


def proportion(d: dict) -> None:
    print("\n## 5. Proportion")
    v = d["verdict"]["proportion"]
    steady = _steady(d)
    print("two sizes, length 8:")
    for s in (0.0, 0.5):
        big, small = _pat(d, 8, s), _pat(d, 8, s, SMALL)
        b, m = big["held"], small["held"]
        stored = f"stored {_n(v['sizes_in_se'])}" if s == 0 else "computed the same way"
        print(f"s {s:g}: D steady {_s(b['d']['all']['steady'])} at size {SIZE:g} "
              f"({big['n_seeds']} seeds), {_s(m['d']['all']['steady'])} at size {SMALL:g} "
              f"({small['n_seeds']} seeds); in se ({stored}) "
              f"{_n(_apart(b['d']['all']['steady'], m['d']['all']['steady']))}; D first "
              f"{_s(b['d']['all']['first'])} and {_s(m['d']['all']['first'])}; wage part over "
              f"held months {steady} {_s(b['d']['wages']['steady'])} and "
              f"{_s(m['d']['wages']['steady'])}")
    assert math.isclose(v["sizes_in_se"], _apart(_pat(d, 8, 0.0)["held"]["d"]["all"]["steady"],
                                                 _pat(d, 8, 0.0, SMALL)["held"]["d"]["all"]
                                                 ["steady"]), rel_tol=1e-9)
    print("three strengths, ring of 16:")
    rows = []
    for s in (0.0, 0.5):
        for coins in (400, 800, 1200):
            r = _pump(d, 16, coins, s)
            rows.append([f"{s:g}", f"{coins:,}", _s(r["fall_per_edge"]), _s(r["r2"]),
                         _s(r["d_pump"]["all"])])
    _table(["s", "coins a month", "fall per edge", "R²", "D_pump"], rows)
    names = ("400 against 800", "400 against 1,200", "800 against 1,200")
    for s in (0.0, 0.5):
        pumps = [_pump(d, 16, c, s)["d_pump"]["all"] for c in (400, 800, 1200)]
        gaps = [_apart(pumps[i], pumps[j]) for i, j in ((0, 1), (0, 2), (1, 2))]
        if s == 0:
            for got, want in zip(v["pump_in_se"], gaps):
                assert math.isclose(got, want, rel_tol=1e-9)
        print(f"s {s:g}, D_pump in se ({'stored' if s == 0 else 'computed the same way'}): "
              + ", ".join(f"{_n(g)} ({n})" for g, n in zip(gaps, names)))
    low = {s: _pump(d, 16, 400, s) for s in (0.0, 0.5)}
    print(f"at 400 coins: R² {_s(low[0.0]['r2'])} at s 0, {_s(low[0.5]['r2'])} at s 0.5; D_pump "
          f"{_s(low[0.0]['d_pump']['all'])} at s 0")
    print(f"proportional (stored): {v['proportional']}")
    print("figure 15-pump: s 0 and s 0.5")


def carrier(d: dict) -> None:
    print("\n## 6. The carrier")
    steady = _steady(d)
    print(f"rows with hiring across markets; coins per net job over held months {steady}; in se "
          "computed, two independent means")
    across = [r for r in _held_rows(d) if r["reach"] != 0]
    rows = []
    for r in across:
        h = r["held"]
        base = _ord(d, r["graph"], r["n_markets"], r["price_sensitivity"])
        rows.append([_label(r), _s(h["jobs"]["first"]), _s(h["jobs"]["steady"]),
                     h["build_up_month"]["jobs"], h["build_up_month"]["wages"],
                     _s(h["coins_per_net_job"]), _s(base["cross_wage"]),
                     _n(_apart(h["coins_per_net_job"], base["cross_wage"]))])
    _table(["row", "job imbalance, first", "steady", "build-up: jobs", "build-up: wages",
            "coins per net job", "cross-market wage, ordinary runs", "in se (computed)"], rows)
    h = _pat(d, 8, 0.0)["held"]
    months = h["jobs"]["by_month"]["mean"][:6]
    print(f"length 8, s 0: job imbalance {_s(h['jobs']['first'])} at the end of held month 1, "
          f"{_s(h['jobs']['steady'])} over held months {steady}; seed means "
          + ", ".join(_n(x) for x in months) + " in held months 1 to 6; build-up month: jobs "
          f"{h['build_up_month']['jobs']}, wage part {h['build_up_month']['wages']}")
    months = [(r, r["held"]["build_up_month"]["jobs"], r["held"]["build_up_month"]["wages"])
              for r in across]
    shared = [r for r, j, w in months if w == j]
    after = [r for r, j, w in months if w == j + 1]
    before = [r for r, j, w in months if w == j - 1]
    assert len(shared) + len(after) + len(before) == len(across)
    print(f"build-up months in the {len(across)} rows: shared in {len(shared)} of {len(across)}; "
          f"the wage part's one month after the jobs' in {len(after)}; one month before in "
          f"{len(before)} (" + "; ".join(_label(r) for r in before) + "); the jobs no later than "
          f"the wages in {len(shared) + len(after)} of {len(across)}")
    base = _ord(d, "ring", 32, 0.0)
    waged = [_mean(r["cross_wage"]) for r in d["ordinary"]["rows"]]
    print(f"length 8, s 0: coins per net job {_s(h['coins_per_net_job'])} against "
          f"{_s(base['cross_wage'])} (ordinary runs, ring of 32, s 0; row means {_range(waged)} "
          f"over the {len(waged)} ordinary settings): "
          f"{_n(_apart(h['coins_per_net_job'], base['cross_wage']))} se")
    gaps = [(r, _apart(r["held"]["coins_per_net_job"],
                       _ord(d, r["graph"], r["n_markets"], r["price_sensitivity"])["cross_wage"]))
            for r in across]
    within = [r for r, g in gaps if abs(g) <= DIFFER_SE]
    print(f"coins per net job above the mean wage beyond {DIFFER_SE} se in "
          f"{sum(g > DIFFER_SE for _, g in gaps)} of {len(gaps)} rows; within in {len(within)} ("
          + "; ".join(_label(r) for r in within) + "); below beyond "
          f"{DIFFER_SE} se in {sum(g < -DIFFER_SE for _, g in gaps)}")
    print("\nunder the pump (coins per net job computed per seed: edge_flow.wages / "
          "net_jobs_per_edge; in se computed, paired, since both come from the same runs)")
    rows, pumped = [], []
    for r in d["pump"]["rows"]:
        wages, jobs = _vals(r["edge_flow"]["wages"]), _vals(r["net_jobs_per_edge"])
        per_job = [w / j for w, j in zip(wages, jobs)]
        gap = tr.gap_in_se(per_job, _vals(r["cross_wage"]), paired=True)
        pumped.append((r, gap))
        rows.append([_where(r), f"{r['coins']:,}", f"{r['price_sensitivity']:g}",
                     _s(r["net_jobs_per_edge"]), _s(r["edge_flow"]["wages"]), _ms(per_job),
                     _s(r["cross_wage"]), _n(gap)])
    _table(["graph", "coins a month", "s", "net jobs per edge", "wage flow per edge",
            "coins per net job (computed)", "cross-market wage, same runs", "in se (computed)"],
           rows)
    within = [r for r, g in pumped if abs(g) <= DIFFER_SE]
    print(f"pump rows: coins per net job above the mean wage beyond {DIFFER_SE} se in "
          f"{sum(g > DIFFER_SE for _, g in pumped)} of {len(pumped)}; within in {len(within)}: "
          + "; ".join(f"{r['coins']:,} coins a month on the ring of {r['n_markets']}, s "
                      f"{r['price_sensitivity']:g}" for r in within)
          + f"; below beyond {DIFFER_SE} se in {sum(g < -DIFFER_SE for _, g in pumped)}")
    print(f"\nother stocks, sizes over held months {steady}, beside the money pattern's size "
          f"{SIZE:g}")
    stocked = [r for r in d["patterns"]["rows"] if r["size"] == SIZE]
    _table(["row", *STOCKS], [[_label(r)] + [_s(r["held"]["stocks"][name]) for name in STOCKS]
                              for r in stocked])
    sizes = {name: [_mean(r["held"]["stocks"][name]) for r in stocked] for name in STOCKS}
    assert all(x < 0 for x in sizes["unemployed_share"])
    four, sixteen = _pat(d, 4, 0.0)["held"]["stocks"], _pat(d, 16, 0.0)["held"]["stocks"]
    print(f"residents at most {_n(max(sizes['residents']))}; unemployed share "
          f"{_n(max(sizes['unemployed_share']))} to {_n(min(sizes['unemployed_share']))}, below "
          f"zero in every row; employers' share of money {_range(sizes['employer_money_share'])}; "
          f"length 4, s 0: employers {_s(four['employers'])}, log price {_s(four['log_price'])}; "
          f"length 16, s 0: employers {_s(sixteen['employers'])}, log price "
          f"{_s(sixteen['log_price'])}")
    print("figure 15-jobs: length 8, s 0 and s 0.5")


def controls(d: dict) -> None:
    print("\n## 7. The controls")
    zero = [r for r in d["reach"]["rows"] if r["reach"] == 0]
    z4, z8 = _ctl(d, 4, 0.0, 0.0), _ctl(d, 8, 0.0, 0.0)
    rule = z8["known"]["d_no_memory"]
    print(f"reach 0: no wage and no job between markets in any of its "
          f"{sum(2 * r['n_seeds'] for r in zero)} runs; s 0: D steady "
          f"{_s(z4['held']['d']['all']['steady'])} at length 4 and "
          f"{_s(z8['held']['d']['all']['steady'])} at length 8, against {_n(rule)}: "
          f"{_n(_against(z4['held']['d']['all']['steady']['values'], rule))} and "
          f"{_n(_against(z8['held']['d']['all']['steady']['values'], rule))} se")
    flow = _nan(z8["held"]["steady_minus_first"]["all"]["in_se"])
    state = _nan(z8["decay_held_minus_fresh"]["in_se"])
    dips = {(r["length"], run): r[run]["after"]["dip"] for r in (z4, z8)
            for run in ("fresh", "held")}
    assert dips[(8, "fresh")] is None and dips[(8, "held")] is None
    found = any(x is not None and x["in_se"] < -OVERSHOOT_SE for x in dips.values())
    number = tr.verdict(flow, state, found)
    print(f"reach 0, length 8, s 0: flow builds {_n(flow)} se (paired); released − fresh "
          f"{_n(state)} se; dips at lengths 4 and 8: {_n(dips[(4, 'fresh')]['in_se'])} fresh and "
          f"{_n(dips[(4, 'held')]['in_se'])} released at length 4, none at length 8; overshoot "
          f"{found}; transport.verdict (computed) {number}, {VERDICT_NAMES[number]}")
    main = _pat(d, 8, 0.0)
    n = z8["n_seeds"]
    print(f"seeds: the control {n}, the main row {main['n_seeds']}; at {n} seeds, the main row's "
          f"strength (computed: its mean paired difference over its sd / √{n})")
    builds = (_at_n(main["held"]["steady_minus_first"]["all"], n),
              _apart(main["held"]["steady_minus_first"]["all"],
                     z8["held"]["steady_minus_first"]["all"]))
    decays = (_at_n(main["decay_held_minus_fresh"], n),
              _apart(main["decay_held_minus_fresh"], z8["decay_held_minus_fresh"]))
    # the build-up is tested by the control, the faster decay is not (section 7)
    assert all(x > DIFFER_SE for x in builds) and abs(flow) <= DIFFER_SE
    assert all(abs(x) <= DIFFER_SE for x in decays)
    print(f"the flow builds: {n} seeds at the main row's strength {_n(builds[0])} se; the control "
          f"{_n(flow)}; main row against control, steady − first (computed, two independent "
          f"means) {_n(builds[1])}")
    print(f"the faster decay: {n} seeds at the main row's strength {_n(decays[0])} se; the "
          f"control {_n(state)}; main row against control, released − fresh (computed, two "
          f"independent means) {_n(decays[1])}")

    one = _ctl(d, 8, 0.0, 1.0)
    print("\nreach 1, length 8, s 0, beside the main row (reach 0.5); in se computed, two "
          "independent means")
    parts = (("D first", lambda h: h["d"]["all"]["first"]),
             ("D steady", lambda h: h["d"]["all"]["steady"]),
             ("wage part, first", lambda h: h["d"]["wages"]["first"]),
             ("wage part, steady", lambda h: h["d"]["wages"]["steady"]),
             ("spending part, steady", lambda h: h["d"]["spending"]["steady"]),
             ("job imbalance, steady", lambda h: h["jobs"]["steady"]),
             ("coins per net job", lambda h: h["coins_per_net_job"]),
             ("decay ratio, released", lambda h: h["after"]["decay_ratio"]))
    gap = {}
    rows = []
    for name, get in parts:
        a, b = get(one["held"]), get(main["held"])
        gap[name] = _apart(a, b)
        rows.append([name, _s(a), _s(b), _n(gap[name])])
    fresh = (one["fresh"]["after"]["decay_ratio"], main["fresh"]["after"]["decay_ratio"])
    rows.append(["decay ratio, fresh", _s(fresh[0]), _s(fresh[1]), _n(_apart(*fresh))])
    _table(["length 8, s 0", "reach 1", "reach 0.5", "in se (computed, independent)"], rows)
    h1, h = one["held"], main["held"]
    print(f"reach 1: D steady {_s(h['d']['all']['steady'])} to {_s(h1['d']['all']['steady'])} "
          f"({_n(gap['D steady'])} se); wage part {_s(h['d']['wages']['steady'])} to "
          f"{_s(h1['d']['wages']['steady'])} ({_n(gap['wage part, steady'])}); job imbalance "
          f"{_n(gap['job imbalance, steady'])} se; coins per net job "
          f"{_n(gap['coins per net job'])} se; spending part {_n(gap['spending part, steady'])} se;"
          f" D first {_n(gap['D first'])} se")
    assert h1["build_up_month"] == h["build_up_month"]
    print(f"build-up months the same as at reach 0.5: jobs {h['build_up_month']['jobs']}, wage "
          f"part {h['build_up_month']['wages']}")
    print(f"reach 1: flow builds {_n(h1['steady_minus_first']['all']['in_se'])} se (wage part "
          f"{_n(h1['steady_minus_first']['wages']['in_se'])}), released − fresh "
          f"{_n(one['decay_held_minus_fresh']['in_se'])} se; the main row "
          f"{_n(h['steady_minus_first']['all']['in_se'])} "
          f"({_n(h['steady_minus_first']['wages']['in_se'])}) and "
          f"{_n(main['decay_held_minus_fresh']['in_se'])}, from {main['n_seeds']} seeds")
    means = one["fresh"]["after"]["by_month"]["mean"]
    assert all(x != 0 for x in means)
    low = min(range(len(means)), key=lambda i: means[i])
    print(f"reach 1, fresh: seed mean below zero in months {_months([x < 0 for x in means])}; "
          f"above zero in months {_months([x > 0 for x in means])}; lowest month {low + 1}, at "
          f"{_n(means[low], 2)} (computed from the stored monthly means)")
    window = d["reach"]["settings"]["window"]
    dip = one["fresh"]["after"]["dip"]
    print(f"dip: months {dip['start']} to {dip['start'] + window - 1}, mean {_n(dip['mean'])}, se "
          f"{_n(dip['se'], 2)}: {_n(dip['in_se'])} se, beyond {OVERSHOOT_SE}")
    dips_all = _dips(d)
    mine = next(x for x in dips_all if x[0] is one and x[1] == "fresh")
    others = [x[3] for x in dips_all if x is not mine]
    assert dip["se"] == min(x[2]["se"] for x in dips_all) and mine[3] < min(others)
    print(f"the threshold set for the verdict's {len(d['verdict']['overshoot']['dips'])} curves; "
          f"this dip found by searching all {len(_curves(d))}; its se the smallest of the "
          f"{len(dips_all)} dips: the spread across seeds it implies (computed: the stored se × "
          f"√n) {_n(mine[3], 2)}, against {_range(others, 2)} for the other {len(others)}")
    print(f"the rebound after it {_n(one['fresh']['after']['rebound']['in_se'])} se; the "
          f"released pattern's dip {_n(one['held']['after']['dip']['in_se'])} se; "
          f"{one['n_seeds']} seeds")


def by_distance(d: dict) -> None:
    print("\n## 8. D by distance")
    print(f"distance: half a pattern's length; under the pump the drained market is "
          f"{_pump(d, 16, 400, 0.0)['n_markets'] // 2} (ring of 16) or "
          f"{_pump(d, 32, 400, 0.0)['n_markets'] // 2} (ring of 32) markets from the fed one; "
          f"patterns: D steady over held months {_steady(d)}")
    for s in (0.0, 0.5):
        rows = []
        for length in (4, 8, 16):
            h = _pat(d, length, s)["held"]
            rows.append([length // 2, f"pattern, length {length}", _s(h["d"]["all"]["first"]),
                         _s(h["d"]["all"]["steady"])]
                        + [_s(h["d"][kind]["steady"]) for kind in KINDS[1:]])
        grid = _pat(d, 6, s, graph="torus")["held"]
        rows.insert(1, [3, "grid, length 6", _s(grid["d"]["all"]["first"]),
                        _s(grid["d"]["all"]["steady"])]
                    + [_s(grid["d"][kind]["steady"]) for kind in KINDS[1:]])
        for k, coins in ((16, 400), (16, 800), (16, 1200), (32, 400)):
            r = _pump(d, k, coins, s)
            rows.append([k // 2, f"pump, ring of {k}, {coins:,} coins", "–",
                         _s(r["d_pump"]["all"])] + [_s(r["d_pump"][kind]) for kind in KINDS[1:]])
        print(f"\ns {s:g}")
        _table(["markets, richest to poorest", "source", "D first", "D steady or D_pump",
                "spending", "wages", "movers"], rows)

    def steady(length, kind, s=0.0):
        return _pat(d, length, s)["held"]["d"][kind]["steady"]

    steps = ((4, 8), (8, 16))
    step = {kind: [_apart(steady(b, kind), steady(a, kind)) for a, b in steps]
            for kind in ("all", "spending", "wages")}
    print("\nring of 32, s 0: D steady " + ", ".join(_s(steady(x, "all")) for x in (4, 8, 16))
          + " at distances " + ", ".join(str(x // 2) for x in (4, 8, 16)) + "; longer minus "
          "shorter (computed, two independent means): "
          + ", ".join(f"{a // 2} to {b // 2} {_n(g)}" for (a, b), g in zip(steps, step["all"]))
          + " se; wage part "
          + ", ".join(_s(steady(x, "wages")) for x in (4, 8, 16))
          + f": {_n(step['wages'][0])}, {_n(step['wages'][1])}; spending part "
          + ", ".join(_s(steady(x, "spending")) for x in (4, 8, 16))
          + f": {_n(step['spending'][0])}, {_n(step['spending'][1])}; D first "
          + ", ".join(_s(_pat(d, x, 0.0)["held"]["d"]["all"]["first"]) for x in (4, 8, 16)))
    l16 = steady(16, "all")
    pumps = [_pump(d, 16, c, 0.0) for c in (400, 800, 1200)]
    print("ring of 16, s 0: D_pump " + ", ".join(_s(r["d_pump"]["all"]) for r in pumps)
          + " at 400, 800, 1,200 coins a month; against D steady at length 16 (computed, two "
          "independent means): " + ", ".join(_n(_apart(r["d_pump"]["all"], l16)) for r in pumps))
    far = _pump(d, 32, 400, 0.0)
    print(f"ring of 32: {far['n_markets'] // 2} markets from source to drain; D_pump "
          f"{_s(far['d_pump']['all'])}")
    zero = [r for r in d["pump"]["rows"] if r["price_sensitivity"] == 0]
    lo = min(zero, key=lambda r: _mean(r["d_pump"]["wages"]))
    hi = max(zero, key=lambda r: _mean(r["d_pump"]["wages"]))
    print(f"the pump's wage part at s 0 from {_s(lo['d_pump']['wages'])} to "
          f"{_s(hi['d_pump']['wages'])}, against {_s(steady(16, 'wages'))} under the hold at "
          "length 16")
    rule = _pat(d, 16, 0.0)["known"]["d_no_memory"]
    assert all(_mean(r["d_pump"]["spending"]) > rule for r in zero)
    lo = min(zero, key=lambda r: _mean(r["d_pump"]["spending"]))
    hi = max(zero, key=lambda r: _mean(r["d_pump"]["spending"]))
    print(f"the pump's spending part above the rule's {_n(rule)} in mean in every pump row at s 0 "
          f"({_s(lo['d_pump']['spending'])} to {_s(hi['d_pump']['spending'])}); under the hold at "
          f"length 16 {_s(steady(16, 'spending'))}")
    l16h = steady(16, "all", 0.5)
    gaps = [_apart(_pump(d, 16, c, 0.5)["d_pump"]["all"], l16h) for c in (400, 800, 1200)]
    print(f"s 0.5: the pumps against the hold at length 16 ({_s(l16h)}): {_n(gaps[1])} (800 coins),"
          f" {_n(gaps[2])} (1,200 coins); {_n(gaps[0])} at 400 coins (computed the same way)")
    grid, side = _pat(d, 6, 0.0, graph="torus"), math.isqrt(_pat(d, 6, 0.0, graph="torus")["n_markets"])
    g, ordinary = grid["held"], _ord(d, "torus", 36, 0.0)
    k9 = _k9(grid, "steady")
    print(f"grid ({side} × {side}, length 6, distance 3), s 0: D first {_s(g['d']['all']['first'])}"
          f", D steady {_s(g['d']['all']['steady'])}, wage part {_s(g['d']['wages']['steady'])} "
          f"over held months {_steady(d)}; K2 {_s(ordinary['leaving_share'])} against "
          f"{_n(ordinary['known']['leaving_share'])}; K5's value on the grid "
          f"{_n(grid['known']['d_no_memory'])}; rows with reach 0 on the grid: "
          f"{sum(r['graph'] == 'torus' for r in d['reach']['rows'])}; the rule's spending part at "
          f"s 0 {_s(g['rule_spending']['steady'])}; spending part {_s(g['d']['spending']['first'])} "
          f"in held month 1, {_s(g['d']['spending']['steady'])} over held months {_steady(d)} "
          f"(K9: {_n(k9[1])} se, holds)")
    print(f"figure 15-distance: held months {_steady(d)}; s 0 and s 0.5; the patterns on the ring "
          f"of 32; the pumps near distance 8: the ring of 16 at 400, 800 and 1,200 coins a month; "
          f"length 16 at distance 8; at distance 16 the ring of 32")


def regression(d: dict) -> None:
    print("\n## 9. What regression sees")
    rows = []
    for r in d["ordinary"]["rows"]:
        both = r["spending_on_money_and_price"]
        rows.append([_where(r), f"{r['price_sensitivity']:g}", _s(r["spending_on_money"]),
                     _s(r["wages_on_money"]), _s(r["all_on_money"]), _s(both["money"]),
                     _s(both["price"])])
    _table(["graph", "s", "spending on money", "wages on money", "all flows on money",
            "spending on money, with price", "spending on price"], rows)
    rows = []
    for s in (0.0, 0.5):
        for length, graph in ((4, "ring"), (8, "ring"), (16, "ring"), (6, "torus")):
            h = _pat(d, length, s, graph=graph)["held"]
            rows.append([f"{'grid' if graph == 'torus' else 'ring'}, length {length}", f"{s:g}",
                         _s(h["d"]["all"]["first"]), _s(h["d"]["all"]["steady"]),
                         _s(h["d"]["wages"]["first"]), _s(h["d"]["wages"]["steady"])])
    _table(["row", "s", "D first", "D steady", "wage part, first", "wage part, steady"], rows)
    print("in se: computed, the regression's coefficient minus D, two independent means")

    def against(fit, s, when, lengths=(4, 8, 16), graph="ring"):
        return [_apart(fit, _pat(d, x, s, graph=graph)["held"]["d"]["all"][when]) for x in lengths]

    fit, r16 = _ord(d, "ring", 32, 0.0)["all_on_money"], _ord(d, "ring", 16, 0.0)["all_on_money"]
    first, steady = against(fit, 0.0, "first"), against(fit, 0.0, "steady")
    assert all(abs(g) <= DIFFER_SE for g in first) and all(g < -DIFFER_SE for g in steady)
    pats = [_pat(d, x, 0.0)["held"] for x in (4, 8, 16)]
    print(f"s 0: all flows on money {_s(fit)} on the ring of 32 ({_s(r16)} on the ring of 16)")
    print("against D first (" + ", ".join(_s(h["d"]["all"]["first"]) for h in pats) + "): "
          + ", ".join(_n(g) for g in first))
    print("against D steady (" + ", ".join(_s(h["d"]["all"]["steady"]) for h in pats) + "): "
          + ", ".join(_n(g) for g in steady))
    gfit, g = _ord(d, "torus", 36, 0.0)["all_on_money"], _pat(d, 6, 0.0, graph="torus")["held"]
    print(f"grid: {_s(gfit)}; against D first {_s(g['d']['all']['first'])}: "
          f"{_n(_apart(gfit, g['d']['all']['first']))}; against D steady "
          f"{_s(g['d']['all']['steady'])}: {_n(_apart(gfit, g['d']['all']['steady']))}")
    wage = _ord(d, "ring", 32, 0.0)["wages_on_money"]
    print(f"wage coefficient {_s(wage)} on the ring of 32; the wage part in held month 1 "
          f"{_range([_mean(h['d']['wages']['first']) for h in pats])}, steady "
          f"{_range([_mean(h['d']['wages']['steady']) for h in pats])}")
    fit = _ord(d, "ring", 32, 0.5)["all_on_money"]
    first, steady = against(fit, 0.5, "first"), against(fit, 0.5, "steady")
    gfit, g = _ord(d, "torus", 36, 0.5)["all_on_money"], _pat(d, 6, 0.5, graph="torus")["held"]
    print(f"s 0.5: {_s(fit)} on the ring of 32; against D steady at lengths 8 and 16: "
          f"{_n(steady[1])}, {_n(steady[2])}; at length 4: {_n(steady[0])}; against D first at "
          f"lengths 4 and 8: {_n(first[0])}, {_n(first[1])}; {_n(first[2])} at length 16; grid "
          f"{_s(gfit)}: against D first {_n(_apart(gfit, g['d']['all']['first']))}, against D "
          f"steady {_n(_apart(gfit, g['d']['all']['steady']))}")
    rings = [r for r in d["ordinary"]["rows"] if r["graph"] == "ring"]
    sixteen = [r for r in rings if r["n_markets"] == 16]
    print(f"with log price: spending on money "
          f"{_range([_mean(r['spending_on_money_and_price']['money']) for r in rings])} on the "
          "rings at every sensitivity; on price "
          + ", ".join(_s(r["spending_on_money_and_price"]["price"]) for r in sixteen)
          + " at s " + ", ".join(f"{r['price_sensitivity']:g}" for r in sixteen)
          + " on the ring of 16")


def default_sensitivity(d: dict) -> None:
    print("\n## 10. At the default sensitivity")
    print("at s 0.5 the first sign is read from the wage part alone")
    main, ctl = _pat(d, 8, 0.5), _ctl(d, 8, 0.5, 0.0)
    h = main["held"]
    assert h["build_up_month"]["wages"] == _pat(d, 8, 0.0)["held"]["build_up_month"]["wages"]
    print(f"s 0.5, length 8: wage part {_s(h['d']['wages']['first'])} in held month 1, "
          f"{_s(h['d']['wages']['steady'])} over held months {_steady(d)}; steady − first "
          f"{_s(h['steady_minus_first']['wages'])}, "
          f"{_n(_nan(h['steady_minus_first']['wages']['in_se']))} se; build-up month "
          f"{h['build_up_month']['wages']}, as at s 0; D {_s(h['d']['all']['first'])} to "
          f"{_s(h['d']['all']['steady'])}, {_n(_nan(h['steady_minus_first']['all']['in_se']))} se")
    print("decay ratios, beside the control (reach 0)")
    rows = []
    for r in (main, ctl):
        gap = r["decay_held_minus_fresh"]
        rows.append([_label(r), _s(r["fresh"]["after"]["decay_ratio"]),
                     _s(r["held"]["after"]["decay_ratio"]), _s(gap), _n(_nan(gap["in_se"]))])
    _table(["row", "decay ratio, fresh", "released", "released − fresh", "in se"], rows)
    agree = _apart(main["decay_held_minus_fresh"], ctl["decay_held_minus_fresh"])
    assert abs(agree) <= DIFFER_SE    # the control agrees with the main row's gap
    print(f"s 0.5: released {_s(h['after']['decay_ratio'])} against fresh "
          f"{_s(main['fresh']['after']['decay_ratio'])}, "
          f"{_n(main['decay_held_minus_fresh']['in_se'])} se; control "
          f"{_s(ctl['held']['after']['decay_ratio'])} against "
          f"{_s(ctl['fresh']['after']['decay_ratio'])}, {_n(ctl['decay_held_minus_fresh']['in_se'])}"
          f" se; main row against control, released − fresh (computed, two independent means) "
          f"{_n(agree)} se")
    c = ctl["held"]
    k9 = _k9(ctl, "steady")
    assert not _k9_fails(ctl, "steady")
    print(f"control at s 0.5: D {_s(c['d']['all']['first'])} in held month 1, "
          f"{_s(c['d']['all']['steady'])} over held months {_steady(d)}; steady − first "
          f"{_s(c['steady_minus_first']['all'])}, {_n(_nan(c['steady_minus_first']['all']['in_se']))}"
          f" se; wage part {_s(c['d']['wages']['steady'])}; the rule's spending part "
          f"{_s(c['rule_spending']['first'])} in held month 1, {_s(c['rule_spending']['steady'])} "
          f"over held months {_steady(d)} (K9: {_n(k9[1])} se, holds); log price "
          f"{_s(c['stocks']['log_price'])}")
    print("so at s 0.5 the total builds without the carrier; the verdict is read at s 0")
    rows = {length: _pat(d, length, 0.5)["held"] for length in (4, 8, 16)}
    print(f"held months {_steady(d)}, s 0.5: log price at length 4 "
          f"{_s(rows[4]['stocks']['log_price'])}; at lengths 8 and 16 "
          f"{_s(rows[8]['stocks']['log_price'])}, {_s(rows[16]['stocks']['log_price'])}; the rule's"
          f" spending part " + ", ".join(_s(rows[x]["rule_spending"]["steady"]) for x in rows)
          + f"; against {_n(_pat(d, 8, 0.0)['known']['d_no_memory'])} at s 0")


def verdict(d: dict) -> None:
    print("\n## 11. Verdict")
    v = d["verdict"]
    main = _pat(d, 8, 0.0)
    flow, state = _nan(v["flow_builds"]["in_se"]), _nan(v["state_matters"]["in_se"])
    assert flow == _nan(main["held"]["steady_minus_first"]["all"]["in_se"])
    assert state == _nan(main["decay_held_minus_fresh"]["in_se"])
    dips = [_pat(d, length, 0.0)[run]["after"]["dip"] for length in (4, 8)
            for run in ("fresh", "held")]
    assert [x["dip"] for x in v["overshoot"]["dips"]] == dips
    found = any(dip is not None and dip["in_se"] < -OVERSHOOT_SE for dip in dips)
    assert found == v["overshoot"]["found"]
    assert v["number"] == tr.verdict(flow, state, v["overshoot"]["found"])
    assert VERDICT_NAMES[v["number"]] == v["name"]
    print(f"verdict {v['number']}: {v['name']} (verdict.number {v['number']}); ring of "
          f"{main['n_markets']}, s 0; transport.verdict({_n(flow)}, {_n(state)}, "
          f"{v['overshoot']['found']}) = {tr.verdict(flow, state, found)}")
    h = main["held"]
    print(f"the flow builds: length 8, steady − first {_s(h['steady_minus_first']['all'])} (D "
          f"{_s(h['d']['all']['first'])} to {_s(h['d']['all']['steady'])}), {_n(flow)} se; sign "
          f"{v['flow_builds']['sign']}")
    print(f"the state matters: released − fresh {_s(main['decay_held_minus_fresh'])} "
          f"({_s(h['after']['decay_ratio'])} against {_s(main['fresh']['after']['decay_ratio'])}),"
          f" {_n(state)} se; sign {v['state_matters']['sign']}")
    print(f"the same way, as verdict {v['number']} requires: {flow * state < 0}")
    print("no overshoot: dips at lengths 4 and 8, fresh and released: "
          + ", ".join(_n(x["dip"]["in_se"]) for x in v["overshoot"]["dips"]) + " se (means "
          + ", ".join(_n(x["dip"]["mean"]) for x in v["overshoot"]["dips"])
          + f"); found {v['overshoot']['found']}")
    p = v["proportion"]
    print(f"proportion: sizes {_n(p['sizes_in_se'])} se; pumps "
          + ", ".join(_n(x) for x in p["pump_in_se"]) + f" se; proportional {p['proportional']}")
    print(f"the second sign: {_n(state)} se from {main['n_seeds']} paired seeds")
    a = _ages(d)
    print(f"two ages: released read over months {a['released']} to {a['released_read']}, fresh "
          f"over months 1 to {a['decay']}, {a['apart']} months earlier (computed, section 4)")
    zero = {length: _ctl(d, length, 0.0, 0.0) for length in (8, 4)}
    assert all(abs(z["decay_held_minus_fresh"]["in_se"]) <= DIFFER_SE for z in zero.values())
    print("reach 0, s 0: released − fresh "
          + " and ".join(f"{_s(z['decay_held_minus_fresh'])} at length {length} "
                         f"({_n(z['decay_held_minus_fresh']['in_se'])} se, paired)"
                         for length, z in zero.items()) + f"; within {DIFFER_SE} at both")
    n = {z["n_seeds"] for z in zero.values()}
    assert len(n) == 1
    n = n.pop()
    strength = {length: _at_n(_pat(d, length, 0.0)["decay_held_minus_fresh"], n)
                for length in zero}
    assert all(abs(x) <= DIFFER_SE for x in strength.values())
    print(f"{n} seeds at the main row's strength (computed as in section 7): "
          + " and ".join(f"{_n(x)} at length {length}" for length, x in strength.items()))
    print(f"the verdict, the design's rule on the three stored inputs: {v['number']}")


def meaning(d: dict) -> None:
    print("\n## 12. What this means for the audit and the thesis")
    main, ring32 = _pat(d, 8, 0.0), _ord(d, "ring", 32, 0.0)
    h = main["held"]
    print(f"regression, ring of 32, s 0: {_s(ring32['all_on_money'])}; D first "
          f"{_s(h['d']['all']['first'])} at length 8 (agrees: "
          f"{_n(_apart(ring32['all_on_money'], h['d']['all']['first']))} se); D steady "
          f"{_s(h['d']['all']['steady'])}")
    print(f"job imbalance, length 8, s 0: {_s(h['jobs']['first'])} to {_s(h['jobs']['steady'])}")
    print(f"a pattern released after a hold against a fresh one read {_ages(d)['apart']} months "
          "earlier in the run (computed, section 4)")
    vd = d["verdict"]["overshoot"]["dips"]
    print(f"the verdict's {len(vd)} curves: dips {_n(max(x['dip']['in_se'] for x in vd))} to "
          f"{_n(min(x['dip']['in_se'] for x in vd))} se, six-month means "
          f"{_n(max(x['dip']['mean'] for x in vd))} to {_n(min(x['dip']['mean'] for x in vd))}; "
          f"quoted from the design: an overshoot below about {UNSEEN_OVERSHOOT:.0%} of the size "
          f"is not seen with {UNSEEN_SEEDS} seeds")
    found = [(r, run) for r, run, dip, _ in _dips(d) if dip["in_se"] < -OVERSHOOT_SE]
    print("one dip, " + "; ".join(f"reach {r['reach']:g} ({_label(r)}, {run})" for r, run in found)
          + f", beyond {OVERSHOOT_SE} se in a search of all {len(_curves(d))} curves")
    z8 = _ctl(d, 8, 0.0, 0.0)
    print(f"K5, reach 0: {_s(z8['held']['d']['all']['steady'])} against "
          f"{_n(z8['known']['d_no_memory'])} at length 8")
    across = [r for r in _held_rows(d) if r["reach"] != 0 and r["price_sensitivity"] == 0]
    print(f"hiring across markets: spending part ÷ rule "
          f"{_range([_k9(r, 'steady')[0] for r in across], 4)} at s 0 over held months "
          f"{_steady(d)} (computed, as in section 2, over the {len(across)} rows); in the "
          f"verdict's row {_n(_k9(main, 'steady')[1])} se")


def limits(d: dict) -> None:
    print("\n## 13. Limits and open questions")
    graphs = sorted({_where(r) for r in d["ordinary"]["rows"]})
    print(f"the base model; one size of market, {d['patterns']['settings']['agents_per_market']} "
          f"agents; " + ", ".join(graphs))
    print("the verdict read at s 0; the default s 0.5")
    coins = [r["coins"] for r in d["pump"]["rows"]]
    print(f"pushes: a pattern of size {SIZE:g} ({SMALL:g} for the small size), a pump of "
          f"{min(coins):,} to {max(coins):,} coins a month; quoted from the design: {PUMP_SHARE} "
          "of a market's money")
    sixteen = _pat(d, 16, 0.0)
    print(f"length 16, {sixteen['n_seeds']} seeds: D first {_s(sixteen['held']['d']['all']['first'])}")
    dips = _dips(d)
    depths = [abs(x[2]["mean"]) for x in dips]
    print(f"quoted from the design: an overshoot below about {UNSEEN_OVERSHOOT:g} of the size is "
          f"not seen with {UNSEEN_SEEDS} seeds; dips in {len(dips)} of the {len(_curves(d))} "
          f"curves, {_n(min(depths), 2)} to {_n(max(depths), 2)} of the placed size deep; beyond "
          f"{OVERSHOOT_SE} se: {sum(x[2]['in_se'] < -OVERSHOOT_SE for x in dips)}")
    print(f"shortest pattern: length {min(r['length'] for r in _held_rows(d))}")
    a = _ages(d)
    print(f"a released pattern read {a['apart']} months later in the run than a fresh one: fresh "
          f"placed before month 1, month {a['fresh_run']} of the run; released last before month "
          f"{a['released']}, month {a['released_run']}; decay ratios read at the ends of months "
          f"{a['decay']} and {a['released_read']}; open: a fresh pattern placed before month "
          f"{a['released']} with no hold before it")
    print(f"K9 fails at length "
          f"{', '.join(str(x) for x in sorted({r['length'] for r in _held_rows(d) if _k9_fails(r, 'steady')}))}")
    four = {s: _pat(d, 4, s)["held"]["after"] for s in (0.0, 0.5)}
    kept = {s: sum(x is not None for x in four[s]["decay_d"]["values"]) for s in four}
    print(f"decay_d at length 4 rests on {kept[0.0]} of {len(four[0.0]['decay_d']['values'])} and "
          f"{kept[0.5]} of {len(four[0.5]['decay_d']['values'])} seeds; released ratio "
          f"{_s(four[0.0]['decay_ratio'])} at s 0 ({_s(four[0.5]['decay_ratio'])} at s 0.5)")
    h, base = _pat(d, 8, 0.0)["held"], _ord(d, "ring", 32, 0.0)
    print(f"open: coins per net job {_s(h['coins_per_net_job'])} against "
          f"{_s(base['cross_wage'])} at length 8, s 0")
    one = _ctl(d, 8, 0.0, 1.0)
    print(f"open: the reach 1 control's dip: one fresh curve of the {len(_curves(d))} searched, "
          f"{_n(one['fresh']['after']['dip']['in_se'])} se; {one['n_seeds']} seeds")
    print("open: the pump's spending part above the rule's value in mean in every pump row at s 0;"
          " at s 0.5 the two stronger pumps against the hold at length 16 (section 8)")
    print(f"the grid has {sum(r['graph'] == 'torus' for r in d['reach']['rows'])} rows with reach 0;"
          f" K3's slope at s 0 is undefined in "
          f"{sum(r['share_slope']['mean'] is None for r in d['ordinary']['rows'])} settings")


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "results/transport.json"
    with open(path) as f:
        d = json.load(f)
    timing_path = os.path.join(os.path.dirname(path) or ".", "transport_timing.json")
    timing = None
    if os.path.exists(timing_path):
        with open(timing_path) as f:
            timing = json.load(f)
    _check_series(d)
    header(d, timing)
    runs_and_method(d)
    known_answers(d)
    held_flow(d)
    fresh_against_released(d)
    age_path = os.path.join(os.path.dirname(path) or ".", "transport_age.json")
    age = None
    if os.path.exists(age_path):
        with open(age_path) as f:
            age = json.load(f)
    age_control(d, age)
    proportion(d)
    carrier(d)
    controls(d)
    by_distance(d)
    regression(d)
    default_sensitivity(d)
    verdict(d)
    meaning(d)
    limits(d)
    print(f"\nchecked: {len(SEEN)} distinct S of the {_count_s(d)} in the file recomputed from their "
          f"values ({CHECKED['S']} recomputations), {CHECKED['in_se']} stored gaps in se "
          f"recomputed, {CHECKED['series']} summaries against their series")


if __name__ == "__main__":
    main()

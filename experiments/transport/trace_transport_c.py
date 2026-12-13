"""Number trace for the stage 4c report: prints every number the report quotes from
`results/transport_c.json` (written by `uv run python -m experiments.transport.transport_c --out results
--workers 8`), recomputing what the file lets it. It runs no model: it reads the file, rebuilds the
graphs (which draw from their own key, `default_rng([seed, 0, graph_index])`, as transport_c does)
and calls the pure measures of `econostockes.swing`, `econostockes.transport` and
`econostockes.granular`.

"mean ± sd (n = k of N)" is recomputed from the per-seed (or per-run) values over the finite ones
and checked against the stored mean, sd, standard error and gap in standard errors. Each pattern
class's mu is re-derived from the row's stored mean money and mean prices (choice matrix, QP,
classes) and checked against the stored mu; each class's patterns are checked to have full rank
and to be left eigenvectors of QP built directly with `swing.qp_matrix` (a check of the
decomposition that does not go through `swing.pattern_classes`); onsets, S2, S3, S1, the pilot's
suggested readout, the returns proportion, the noise g and slopes are recomputed from the stored
values and checked.
Each verdict (swing, returns, noise) is recomputed from its stored inputs with the library readers
(`swing.read_swing_verdict`, `transport.read_returns_verdict`, `granular.read_noise_verdict`) and
printed stored against recomputed.

The flow-follows-returns readout is recomputed over the finite seeds only (`follows`); with no
finite seed, or too few for a standard error, it is undetermined (None). The stored `follows`
reads False when a seed is nan; the two are printed side by side and checked equal only when
every seed is finite.

Exit status 1 if any recomputed verdict or checked number differs from the stored one (each is
printed as MISMATCH), else 0.

Usage: uv run python -m experiments.transport.trace_transport_c [transport_c.json]
"""

import json
import math
import statistics
import sys

import numpy as np

from econostockes import granular as gr
from econostockes import swing as sw
from econostockes import transport as tr
from econostockes.graph import build_graph
from experiments.transport import transport_c as tc
from experiments.common import nan

MINUS = "−"
PROBLEMS: list[str] = []
CHECKED = {"numbers": 0}


# ----- numbers ---------------------------------------------------------------------------------

def _vals(values) -> list[float]:
    return [nan(x) for x in values]


def _finite(values) -> list[float]:
    return [x for x in _vals(values) if math.isfinite(x)]


def _n(x, sig: int = 4) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "undefined" if x is None or math.isnan(x) else ("inf" if x > 0 else f"{MINUS}inf")
    if isinstance(x, bool):
        return str(x)
    if x == 0:
        return "0"
    if abs(x) < 1e-4:
        return f"{x:.{sig - 1}e}".replace("-", MINUS)
    digits = sig - 1 - math.floor(math.log10(abs(x)))
    text = f"{round(x):,}" if digits <= 0 or abs(x) >= 1e4 else f"{x:.{digits}f}"
    return text.replace("-", MINUS)


def _ms(values) -> str:
    """'mean ± sd (n = k of N)' over the finite values."""
    ok = _finite(values)
    if not ok:
        return f"undefined (n = 0 of {len(values)})"
    sd = _n(statistics.stdev(ok), 2) if len(ok) >= 2 else "undefined"
    return f"{_n(statistics.fmean(ok))} ± {sd} (n = {len(ok)} of {len(values)})"


def _same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
        return a == b
    if (a is None or isinstance(a, (int, float))) and (b is None or isinstance(b, (int, float))):
        fa, fb = nan(a), nan(b)
        if not math.isfinite(fa) or not math.isfinite(fb):   # the file stores nan and inf as null
            return not math.isfinite(fa) and not math.isfinite(fb)
        return math.isclose(fa, fb, rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def _check(what: str, stored, recomputed) -> bool:
    CHECKED["numbers"] += 1
    if _same(stored, recomputed):
        return True
    PROBLEMS.append(what)
    print(f"  MISMATCH {what}: stored {stored!r}, recomputed {recomputed!r}")
    return False


def _gap(values, value: float) -> float:
    """computed: (mean of the finite values − value) over its standard error, sd / √n."""
    ok = _finite(values)
    return tr.gap_in_se(ok, [value] * len(ok), paired=True)


def _spread(what: str, stat: dict) -> str:
    """A stored `_spread` (mean, sd, se, in_se, by_seed), recomputed from by_seed and checked."""
    values = _vals(stat["by_seed"])
    ok = _finite(values)
    _check(f"{what} mean", stat["mean"], statistics.fmean(ok) if ok else math.nan)
    sd = statistics.stdev(ok) if len(ok) >= 2 else math.nan
    _check(f"{what} sd", stat["sd"], sd)
    _check(f"{what} se", stat["se"], sd / math.sqrt(len(ok)) if len(ok) >= 2 else math.nan)
    in_se = tr.gap_in_se(values, [0.0] * len(values), paired=True)
    _check(f"{what} in_se", stat["in_se"], in_se)
    return f"{_ms(values)}, {_n(in_se, 3)} se from 0"


def _by_seed(what: str, stat: dict) -> str:
    """A stored `_by_seed` (mean, by_seed), its mean recomputed and checked."""
    ok = _finite(stat["by_seed"])
    _check(f"{what} mean", stat["mean"], statistics.fmean(ok) if ok else math.nan)
    return _ms(stat["by_seed"])


def _graph(seed: int, row: dict):
    return build_graph(row["n_markets"], row["graph"],
                       np.random.default_rng([seed, 0, row["graph_index"]]), density=tc.DENSITY)


def _classes(seed: int, row: dict, s: float) -> list:
    """The pattern classes re-derived from the row's stored mean money and prices."""
    p = sw.choice_matrix(_graph(seed, row).neighbors, np.asarray(row["mean_price"]), s)
    return sw.pattern_classes(p, np.asarray(row["mean_money"]), tc.CLASS_TOL, tc.DROP_ABOVE)


def _check_basis(where: str, seed: int, row: dict, s: float, dc: dict) -> None:
    """A check of the decomposition that does not go through `pattern_classes`: the class's
    patterns have full rank, and each is a left eigenvector of QP built directly with
    `qp_matrix`, to 1e-8, at an eigenvalue in the class (within the class tolerance)."""
    pats = dc["patterns"]
    _check(f"{where} patterns full rank", len(pats), int(np.linalg.matrix_rank(pats, tol=1e-8)))
    p = sw.choice_matrix(_graph(seed, row).neighbors, np.asarray(row["mean_price"]), s)
    qp = sw.qp_matrix(p, np.asarray(row["mean_money"]))
    rayleigh = np.einsum("mk,mk->m", pats @ qp, pats)          # unit-norm rows
    residual = np.abs(pats @ qp - rayleigh[:, None] * pats).max()
    _check(f"{where} patterns are left eigenvectors of QP", True,
           bool(residual < 1e-8 and np.abs(rayleigh - dc["mu"]).max() <= tc.CLASS_TOL))


def _name(row: dict) -> str:
    name = f"{row['graph']} {row['n_markets']}"
    return f"{name} #{row['graph_index']}" if row["graph"] == "random" else name


def _onset_text(onset: dict) -> str:
    s, note = onset["s"], onset["note"]
    if note == "above":
        return f"above {tc.THRESHOLD_S[-1]:g}"
    if note == "at or below":
        return f"{s:g} or below"
    return f"{s:g}"


# ----- swing -----------------------------------------------------------------------------------

def swing(d: dict) -> None:
    sec = d["swing"]
    seed = sec["settings"]["seed"]
    print(f"\n== Swing (experiment S): {len(sec['rows'])} settings, "
          f"{sec['rows'][0]['n_seeds']} seeds, {sec['settings']['months']} months kept ==")
    for row in sec["rows"]:
        s = row["price_sensitivity"]
        print(f"\n{_name(row)}, s {s:g}")
        derived = _classes(seed, row, s)
        _check(f"swing {_name(row)} s {s:g} number of classes", len(row["classes"]), len(derived))
        for c, dc in zip(row["classes"], derived):
            where = f"swing {_name(row)} s {s:g} mu {c['mu']:.4f}"
            _check(f"{where} mu re-derived", c["mu"], dc["mu"])
            _check(f"{where} n_patterns", c["n_patterns"], len(dc["patterns"]))
            _check_basis(where, seed, row, s, dc)
            m = _vals(c["multiplier_by_seed"])
            ok = _finite(m)
            stat = tc._stat(ok)
            _check(f"{where} mean", c["mean"], stat["mean"])
            _check(f"{where} sd", c["sd"], stat["sd"])
            _check(f"{where} n_nan", c["n_nan"], len(m) - len(ok))
            gap = tr.gap_in_se(ok, [c["predicted"]] * len(ok), paired=True)
            _check(f"{where} gap_in_se", c["gap_in_se"], gap)
            _check(f"{where} predicted", c["predicted"], -s * (1.0 - c["mu"]))
            _check(f"{where} tested", c["tested"], s * (1.0 - c["mu"]) <= tc.S1_LIMIT)
            passes = sw.s1_class_passes(ok, s, [c["mu"]] * len(ok), tc.S1_SE) if ok else False
            _check(f"{where} passes", c["passes"], passes)
            print(f"  mu {_n(c['mu'])} ({c['n_patterns']} patterns), s(1−mu) "
                  f"{_n(c['s_one_minus_mu'])}{'' if c['tested'] else ' (not tested)'}: "
                  f"multiplier {_ms(m)}, rule {_n(c['predicted'])}, gap {_n(gap, 3)} se: "
                  f"{'passes' if passes else 'fails'}")
        for name, stat in row["readouts"].items():
            print(f"  readout {name}: {_by_seed(f'swing {_name(row)} s {s:g} {name}', stat)}")
        print(f"  months without revenue by seed {row['months_without_revenue_by_seed']}; "
              f"dropped lag pairs by seed {row['dropped_pairs_by_seed']}")
    s1 = sec["s1"]
    tested = [(r, c) for r in sec["rows"] for c in r["classes"] if c["tested"]]
    passed = sum(bool(c["passes"]) for _, c in tested)
    share = passed / len(tested) if tested else math.nan
    gaps = [nan(c["mean"]) - c["predicted"] for _, c in tested]
    _check("S1 n_classes", s1["n_classes"], sum(len(r["classes"]) for r in sec["rows"]))
    _check("S1 n_tested", s1["n_tested"], len(tested))
    _check("S1 n_passed", s1["n_passed"], passed)
    _check("S1 share", s1["share"], share)
    _check("S1 passes", s1["passes"], bool(tested) and share >= tc.S1_SHARE)
    ok = _finite(gaps)
    _check("S1 measured minus rule mean", s1["measured_minus_rule"]["mean"],
           statistics.fmean(ok) if ok else math.nan)
    _check("S1 measured minus rule sd", s1["measured_minus_rule"]["sd"],
           statistics.stdev(ok) if len(ok) >= 2 else math.nan)
    print(f"\nS1: {passed} of {len(tested)} tested classes pass ({_n(share, 3)}; "
          f"{s1['n_classes']} classes in all), needs {tc.S1_SHARE:g}: "
          f"{'passes' if s1['passes'] else 'fails'}; measured − rule over tested classes "
          f"{_ms(gaps)}; nan seeds {s1['n_nan_seeds']}, dropped lag pairs {s1['dropped_pairs']}")
    print("S1 by class (tested only):")
    for r, c in tested:
        print(f"  {_name(r)} s {r['price_sensitivity']:g} mu {_n(c['mu'])}: "
              f"{'pass' if c['passes'] else 'FAIL'} ({_n(c['gap_in_se'], 3)} se)")


# ----- pilot and threshold ---------------------------------------------------------------------

def _onset_rows(d: dict, experiment: str) -> None:
    sec = d[experiment]
    seed = sec["settings"]["seed"]
    chosen = sec["settings"].get("onset_readout")
    for row in sec["rows"]:
        grid = row["sensitivities"]
        name = _name(row)
        derived = _classes(seed, row, grid[0])
        _check(f"{experiment} {name} mu_min re-derived", row["mu_min"], derived[0]["mu"])
        _check(f"{experiment} {name} classes_mu re-derived", row["classes_mu"],
               [c["mu"] for c in derived])
        _check(f"{experiment} {name} n_smallest_patterns", row["n_smallest_patterns"],
               len(derived[0]["patterns"]))
        _check_basis(f"{experiment} {name} smallest class", seed, row, grid[0], derived[0])
        marks = dict(row["marks"])
        cv0 = _finite(row["by_s"][0]["readouts"]["cv"]["by_seed"])
        _check(f"{experiment} {name} cv mark", marks["cv"],
               tc.CV_FACTOR * statistics.fmean(cv0) if cv0 else math.nan)
        print(f"\n{name}: mu_min {_n(row['mu_min'])} (re-derived {_n(derived[0]['mu'])}), "
              f"1/(1−mu_min) {_n(1 / (1 - row['mu_min']))}; marks: "
              + ", ".join(f"{k} {_n(v, 3)}" for k, v in marks.items()))
        for b in row["by_s"]:
            parts = []
            for r in tc.READOUTS:
                v = _vals(b["readouts"][r]["by_seed"])
                cross = sum((x > marks[r]) if tc.ABOVE[r] else (x < marks[r]) for x in v)
                parts.append(f"{r} {_by_seed(f'{experiment} {name} s {b['s']:g} {r}', b['readouts'][r])}"
                             f" [{cross} cross]")
            print(f"  s {b['s']:g}: " + "; ".join(parts))
        for r in tc.READOUTS:
            values = {b["s"]: _vals(b["readouts"][r]["by_seed"]) for b in row["by_s"]}
            found = sw.onset(values, nan(marks[r]), tc.ABOVE[r], row["min_seeds"])
            predicted = tc.PREDICTION[r] / (1.0 - row["mu_min"])
            s2 = sw.s2_passes(found, predicted, (grid[0], grid[-1]), tc.S2_TOL)
            _check(f"{experiment} {name} {r} onset", row["onsets"][r],
                   {"s": found[0], "note": found[1]})
            _check(f"{experiment} {name} {r} predicted", row["predicted"][r], predicted)
            _check(f"{experiment} {name} {r} S2", row["s2_by_readout"][r], s2)
            tag = " (chosen)" if r == chosen else ""
            print(f"  onset {r}{tag}: {_onset_text(row['onsets'][r])}, predicted "
                  f"{_n(predicted)} ± {tc.S2_TOL:g}: S2 {'passes' if s2 else 'fails'}")
        if chosen is not None:
            _check(f"{experiment} {name} chosen onset", row["onset"], row["onsets"][chosen])
            _check(f"{experiment} {name} chosen S2", row["s2"], row["s2_by_readout"][chosen])


def pilot(d: dict) -> None:
    sec = d["pilot"]
    print(f"\n== Pilot: seed index {tc.PILOT_SEED_INDEX}, {len(sec['rows'])} graphs ==")
    _onset_rows(d, "pilot")
    rule = tc._suggested_readout(sec["rows"])        # the pilot's rule, on the stored onsets
    inside, choice = rule["crosses_inside_grid"], rule["suggested_readout"]
    _check("pilot crosses inside grid", sec["crosses_inside_grid"], inside)
    _check("pilot suggested readout", sec["suggested_readout"], choice)
    print(f"\npilot: crosses inside the grid {inside}; suggested readout {choice} "
          f"(ONSET_READOUT {tc.ONSET_READOUT})")


def threshold(d: dict) -> None:
    sec = d["threshold"]
    print(f"\n== Threshold (experiment T): {len(sec['rows'])} graphs, "
          f"{sec['rows'][0]['n_seeds']} seeds, onset readout {sec['settings']['onset_readout']} ==")
    _onset_rows(d, "threshold")
    onsets = {r["graph"]: (r["onset"]["s"], r["onset"]["note"]) for r in sec["rows"]
              if r["graph"] in ("star", "ring", "complete")}
    s3 = sw.s3_order(onsets, (tc.THRESHOLD_S[0], tc.THRESHOLD_S[-1]))
    _check("S3", sec["s3"], s3)
    print("\nS2 by graph (chosen readout):")
    for r in sec["rows"]:
        others = ", ".join(f"{k} {_onset_text(r['onsets'][k])}" for k in tc.READOUTS
                           if k != sec["settings"]["onset_readout"])
        print(f"  {_name(r)}: onset {_onset_text(r['onset'])}, predicted "
              f"{_n(r['predicted'][sec['settings']['onset_readout']])}: "
              f"{'passes' if r['s2'] else 'fails'} (others: {others})")
    print(f"S3 (star above ring and complete): {s3}")


def swing_verdict(d: dict) -> dict:
    stored = d["verdicts"]["swing"]
    class_rows = [{"s": r["price_sensitivity"], "mu": c["mu"], "passes": c["passes"]}
                  for r in d["swing"]["rows"] for c in r["classes"]]
    if "threshold" in d:
        s2 = {f"{r['graph']} {r['n_markets']}": bool(r["s2"]) for r in d["threshold"]["rows"]}
        s3 = d["threshold"]["s3"]
        name = sw.read_swing_verdict(class_rows, s2, s3, tc.S1_SHARE, tc.S1_LIMIT)
        s1 = sw.read_swing_verdict(class_rows, {}, "passes", tc.S1_SHARE, tc.S1_LIMIT) != "fails"
        out = {"s1": s1, "s2": s2, "s3": s3, "name": name}
    else:
        s1 = sw.read_swing_verdict(class_rows, {}, "passes", tc.S1_SHARE, tc.S1_LIMIT) != "fails"
        out = {"s1": s1, "s2": "not run", "s3": "not run", "name": None}
    for key, value in out.items():
        _check(f"swing verdict {key}", stored[key], value)
    print(f"\nswing verdict: stored {stored['name']!r}, recomputed {out['name']!r} "
          f"(S1 {out['s1']}, S2 {out['s2']}, S3 {out['s3']})")
    return out


# ----- returns ---------------------------------------------------------------------------------

def follows(by_seed) -> dict:
    """The flow-follows-returns readout over the finite seeds only: the return coefficient's mean
    in standard errors from 0, and whether that is beyond three. None (undetermined) when there
    is no finite seed or the gap is undefined (fewer than two finite seeds, or no spread)."""
    ok = _finite(by_seed)
    gap = tr.gap_in_se(ok, [0.0] * len(ok), paired=True) if ok else math.nan
    return {"follows": None if math.isnan(gap) else bool(gap > tc.DIFFER_SE),
            "in_se": gap, "n_finite": len(ok), "n": len(by_seed)}


def _key(row: dict) -> tuple:
    return (row["delta"], row["length"], row["price_sensitivity"], row["mobility"])


def _returns_label(row: dict) -> str:
    return (f"delta {row['delta']:g} L {row['length']} s {row['price_sensitivity']:g} "
            f"mobility {row['mobility']:g}")


def _check_series(what: str, series: dict) -> None:
    paths = np.asarray(_vals([v for p in series["by_seed"] for v in p]),
                       dtype=float).reshape(len(series["by_seed"]), -1)
    recomputed = tc._series(paths)
    _check(f"{what} series mean", series["mean"], recomputed["mean"])
    _check(f"{what} series sd", series["sd"], recomputed["sd"])


def returns(d: dict) -> None:
    sec = d["returns"]
    st = sec["settings"]
    print(f"\n== Returns (experiment R): {len(sec['rows'])} settings, ring of "
          f"{sec['rows'][0]['n_markets']}, {sec['rows'][0]['n_seeds']} seeds, {st['months']} "
          f"months, window from month {st['steady_from']}, flow-follows over months 1 to "
          f"{st['flow_follows_returns_months']} ==")
    for row in sec["rows"]:
        label = _returns_label(row)
        print(f"\n{label}")
        for name, stat in row["sizes"].items():
            print(f"  {name}: {_spread(f'returns {label} {name}', stat)}")
        x = _vals(row["sizes"]["money"]["by_seed"])
        _check(f"returns {label} x_over_delta by_seed", row["x_over_delta"]["by_seed"],
               [v / row["delta"] for v in x])
        print(f"  x / delta: {_spread(f'returns {label} x_over_delta', row['x_over_delta'])}")
        for kind, flow in row["net_edge_flow"].items():
            _check(f"returns {label} net edge flow {kind} mean", flow["mean"],
                   np.mean(np.asarray(flow["by_seed"], dtype=float), axis=0).tolist())
            print(f"  net flow per edge, {kind}: mean over edges and seeds "
                  f"{_n(float(np.mean(flow['mean'])))}")
        _check_series(f"returns {label} x", row["series"]["x"])
        _check_series(f"returns {label} return_pattern", row["series"]["return_pattern"])
        for kind, series in row["series"]["net_flow_pattern"].items():
            _check_series(f"returns {label} net_flow_pattern {kind}", series)
        ff = row["flow_follows_returns"]
        for name in ("return", "x"):
            print(f"  flow follows returns, {name} coefficient: "
                  f"{_spread(f'returns {label} flow {name}', ff[name])}")
        f = follows(ff["return"]["by_seed"])
        print(f"  flow follows returns over the finite seeds ({f['n_finite']} of {f['n']}): "
              f"{_n(f['in_se'], 3)} se, follows {f['follows']}; months used by seed "
              f"{ff['months_used_by_seed']}")
        dial = row["dial"]
        print(f"  R5 dial: units / expected {_by_seed(f'returns {label} units', dial['units_over_expected'])}; "
              f"dropped / expected {_by_seed(f'returns {label} dropped', dial['dropped_over_expected'])}")
        print(f"  R2: months off by seed {row['r2_months_off_by_seed']}, largest gap "
              f"{_n(max(_vals(row['r2_largest_gap_by_seed'])))}; months with a market without "
              f"goods by seed {row['months_without_goods_by_seed']}")
    known_returns(d)


def known_returns(d: dict) -> None:
    rows = d["returns"]["rows"]
    closed = tc._returns_at(rows, tc.VERDICT_ROWS["closed"])
    delta = closed["delta"]
    print(f"\nKnown answers, returns (R1, R3, R4 at the closed row, {_returns_label(closed)}):")
    r1 = []
    for name in ("money", "residents", "employers"):
        # as the returns verdict reads its control: seeds all exactly 0 are 0 se from 0
        g = tr._from_zero(_vals(closed["sizes"][name]["by_seed"]))
        ok = math.isfinite(g) and abs(g) <= tc.DIFFER_SE
        r1.append(ok)
        print(f"  R1 {name}: {_ms(closed['sizes'][name]['by_seed'])}, {_n(g, 3)} se from 0: "
              f"{'passes' if ok else 'fails'}")
    print(f"  R1: {'passes' if all(r1) else 'fails'}")
    goods = closed["sizes"]["goods_sold"]["by_seed"]
    g3 = _gap(goods, delta)
    print(f"  R3 goods size {_ms(goods)} against delta {delta:g}: {_n(g3, 3)} se: "
          f"{'passes' if math.isfinite(g3) and abs(g3) <= tc.DIFFER_SE else 'fails'}")
    lp = closed["sizes"]["log_price"]["by_seed"]
    g4 = _gap(lp, -delta)
    print(f"  R4 log-price size {_ms(lp)} against −delta {MINUS}{delta:g}: {_n(g4, 3)} se "
          f"(first order: {'within' if math.isfinite(g4) and abs(g4) <= tc.DIFFER_SE else 'beyond'} 3)")
    off = [(_returns_label(r), sum(r["r2_months_off_by_seed"])) for r in rows]
    print(f"  R2 months off over every row and seed: {sum(v for _, v in off)}; largest gap "
          f"{_n(max(max(_vals(r['r2_largest_gap_by_seed'])) for r in rows))}")
    units = [v for r in rows for v in _finite(r["dial"]["units_over_expected"]["by_seed"])]
    dropped = [v for r in rows for v in _finite(r["dial"]["dropped_over_expected"]["by_seed"])]
    print(f"  R5 units / expected over every run {_ms(units)} (range {_n(min(units))} to "
          f"{_n(max(units))}); dropped / expected {_ms(dropped)}; units + dropped "
          f"{_ms([u + p for u, p in zip(units, dropped)])}")


def returns_verdict(d: dict) -> dict:
    rows = d["returns"]["rows"]
    stored = d["verdicts"]["returns"]
    picked = {name: tc._returns_at(rows, key) for name, key in tc.VERDICT_ROWS.items()}
    inputs = {name: {"x": _vals(row["sizes"]["money"]["by_seed"])} for name, row in picked.items()}
    inputs["default"]["return_pattern"] = _vals(picked["default"]["sizes"]["coin_return"]["by_seed"])
    print("\nreturns verdict inputs (x per seed, in se from 0):")
    for name, row in picked.items():
        print(f"  {name} ({_returns_label(row)}): x {_ms(inputs[name]['x'])}")
    print(f"  default return pattern {_ms(inputs['default']['return_pattern'])}")
    out = tr.read_returns_verdict(inputs)
    for key in ("number", "name", "routes", "gap", "gaps_se", "nan_inputs"):
        _check(f"returns verdict {key}", stored[key], out[key])
    print("  gaps in se: " + ", ".join(f"{k} {_n(v, 3)}" for k, v in out["gaps_se"].items()))
    ratios = {dl: tc._returns_at(rows, (dl, 16, 0.5, 0.05))["x_over_delta"]
              for dl in tc.PROPORTION_DELTAS}
    pairs = {f"{a:g} vs {b:g}": tr.gap_in_se(_vals(ratios[a]["by_seed"]),
                                              _vals(ratios[b]["by_seed"]), paired=False)
             for i, a in enumerate(tc.PROPORTION_DELTAS) for b in tc.PROPORTION_DELTAS[i + 1:]}
    proportional = all(math.isfinite(g) and abs(g) <= tc.DIFFER_SE for g in pairs.values())
    _check("returns proportion pairs", stored["proportion"]["pairs_in_se"], pairs)
    _check("returns proportional", stored["proportion"]["proportional"], proportional)
    print("  proportion, x / delta: " + ", ".join(f"{dl:g}: {_ms(ratios[dl]['by_seed'])}"
                                                 for dl in tc.PROPORTION_DELTAS))
    print("  pairs in se: " + ", ".join(f"{k} {_n(v, 3)}" for k, v in pairs.items())
          + f"; proportional {proportional}")
    ff = picked["default"]["flow_follows_returns"]
    f = follows(ff["return"]["by_seed"])
    sf = stored["flow_follows_returns"]
    if f["n_finite"] == f["n"]:
        _check("returns flow follows (every seed finite)", sf["follows"], f["follows"])
    print(f"  flow follows returns (default): return {_n(nan(sf['return']))} "
          f"({_n(nan(sf['return_in_se']), 3)} se stored), x {_n(nan(sf['x']))} "
          f"({_n(nan(sf['x_in_se']), 3)} se); finite seeds {f['n_finite']} of {f['n']}: "
          f"{_n(f['in_se'], 3)} se, follows stored {sf['follows']}, recomputed {f['follows']}"
          + ("" if f["follows"] is not None else " (undetermined)"))
    print(f"returns verdict: stored {stored['number']} {stored['name']!r}, recomputed "
          f"{out['number']} {out['name']!r}; routes {out['routes']}, return gap {out['gap']}")
    return out


# ----- noise -----------------------------------------------------------------------------------

def noise(d: dict) -> None:
    sec = d["noise"]
    rows = sec["rows"]
    print(f"\n== Noise (experiment N): sizes {[r['n_agents'] for r in rows]}, graphs "
          f"{rows[0]['graph_indices']}, {rows[0]['n_seeds']} seeds, s {rows[0]['price_sensitivity']:g} ==")
    for r in rows:
        by_run = r["by_run"]
        g = _vals(by_run["g_share"])
        _check(f"noise {r['n_agents']} g_share", r["g_share"], float(np.mean(g)))
        cov_share = [(-2 * c / v) if (v is not None and c is not None and v > 0) else math.nan
                     for c, v in zip(_vals(by_run["cov"]), _vals(by_run["var_p"]))]
        _check(f"noise {r['n_agents']} cov_share by run", by_run["cov_share"], cov_share)
        for part in (*tc.NOISE_PARTS, "cov_share"):
            ok = _finite(by_run[part])
            _check(f"noise {r['n_agents']} {part} mean", r["means"][part],
                   statistics.fmean(ok) if ok else math.nan)
        n_nan = sum(not math.isfinite(v) for v in g)
        print(f"\n{r['n_agents']} agents: g {_n(nan(r['g_share']))} ({n_nan} nan runs of {len(g)}), "
              f"g by run {_ms(g)}")
        for part in (*tc.NOISE_PARTS, "cov_share"):
            print(f"  {part}: {_ms(by_run[part])}")
    agents = [r["n_agents"] for r in rows]
    n_runs = len(rows[0]["by_run"]["g_share"])
    print("\nslopes against log agents, per run (graph, seed):")
    for name in tc.NOISE_SLOPES:
        values = [gr.log_slope(agents, [nan(r["by_run"][name][j]) for r in rows])
                  for j in range(n_runs)]
        stored = sec["slopes"][name]
        _check(f"noise slope {name} by run", stored["by_run"], values)
        ok = _finite(values)
        _check(f"noise slope {name} mean", stored["mean"], statistics.fmean(ok) if ok else math.nan)
        _check(f"noise slope {name} sd", stored["sd"],
               statistics.stdev(ok) if len(ok) >= 2 else math.nan)
        print(f"  {name}: {_ms(values)}; by run " + ", ".join(_n(v, 3) for v in values))


def noise_verdict(d: dict) -> dict:
    rows, slopes = d["noise"]["rows"], d["noise"]["slopes"]
    stored = d["verdicts"]["noise"]
    g_shares = [nan(r["g_share"]) for r in rows]
    out = gr.read_noise_verdict(g_shares, *(_vals(slopes[name]["by_run"])
                                            for name in tc.NOISE_SLOPES))
    for key in ("verdict", "carries", "gaps_se"):
        _check(f"noise verdict {key}", stored[key], out[key])
    side = ["above 2/3" if g > 2 / 3 else "below 1/3" if g < 1 / 3
            else "between" if g == g else "undefined" for g in g_shares]
    print("\nnoise verdict inputs: g by size "
          + ", ".join(f"{r['n_agents']}: {_n(g, 3)} ({where})"
                      for r, g, where in zip(rows, g_shares, side))
          + f"; carries {out['carries']} (goods: g above 2/3 at every size, spending: below 1/3 "
          f"at every size); gaps in se: H_S vs sd_S "
          f"{_n(out['gaps_se']['spenders'], 3)}, H_G vs sd_G {_n(out['gaps_se']['firms'], 3)}; "
          f"cov share by size {[_n(nan(c), 3) for c in stored['cov_shares']]}")
    print(f"noise verdict: stored {stored['verdict']!r} (carries {stored['carries']}), "
          f"recomputed {out['verdict']!r} (carries {out['carries']})")
    return out


# ----- driver ----------------------------------------------------------------------------------

def trace(d: dict) -> dict:
    """Print the trace of a loaded transport_c.json; return the recomputed verdicts and the list
    of mismatches (empty when every check agrees)."""
    PROBLEMS.clear()
    CHECKED["numbers"] = 0
    print(f"experiments in the file: {[e for e in tc.EXPERIMENTS if e in d]}; seed "
          f"{next(d[e]['settings']['seed'] for e in tc.EXPERIMENTS if e in d)}; quick "
          f"{next(d[e]['settings']['quick'] for e in tc.EXPERIMENTS if e in d)}")
    verdicts: dict = {}
    if "pilot" in d:
        pilot(d)
    if "swing" in d:
        swing(d)
    if "threshold" in d:
        threshold(d)
    if "swing" in d:
        verdicts["swing"] = swing_verdict(d)
    if "returns" in d:
        returns(d)
        verdicts["returns"] = returns_verdict(d)
    if "noise" in d:
        noise(d)
        verdicts["noise"] = noise_verdict(d)
    print(f"\nchecked {CHECKED['numbers']} stored values against recomputation: "
          f"{len(PROBLEMS)} mismatches")
    return {"verdicts": verdicts, "problems": list(PROBLEMS)}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    path = argv[0] if argv else "results/transport_c.json"
    with open(path) as f:
        d = json.load(f)
    out = trace(d)
    if out["problems"]:
        print("MISMATCHES: " + "; ".join(out["problems"]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

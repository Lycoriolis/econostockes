"""Turn the capital-fluid runs into a summary and the blog's figure files.

Reads results/fluid/*.json (written by rust/capitalfluid and export_depression), writes
results/fluid/summary.json, and with --blog the figure data under that Jekyll site. Nothing is
simulated or fitted here, except the one time scale of the fluid-vs-agents figure (see `versus`).

Usage: uv run python -m experiments.fluid.export_blog [--blog ../Lycoriolis.github.io]
"""
import argparse
import json
import pathlib

import numpy as np

RESULTS = pathlib.Path("results/fluid")
LEVELS = 14                      # dot sizes, as in the blog's _plugins/wired_flow_figures.rb
CREDIT = [(0, "No credit", "paper2"), (3, "Some credit", "signal"),
          (30, "Lots of credit", "alarm")]
WHO = {"x": 0.40, "y": 0.55, "r": 0.14, "tone": "paper2"}


def load(name):
    return json.loads((RESULTS / f"{name}.json").read_text())


def dots(cells):
    """One character per cell; the dot's area grows with the capital there (1000 = average)."""
    level = np.clip(np.rint(6 * np.sqrt(np.asarray(cells) / 1000.0)), 0, LEVELS).astype(int)
    return "".join(chr(48 + v) for v in level)


def r(values, digits=4):
    return [round(float(v), digits) for v in values]


def one(summary):
    runs = load("one")
    times = np.arange(len(runs[0]["near"])) * runs[0]["dt"]
    keep = times <= 40
    pct = {(q["credit"], q["depth"], q["heat"]):
           100 * (np.array(q["near"]) / q["base"] - 1) for q in runs}
    goal = 100 * (runs[0]["goal"] / runs[0]["base"] - 1)
    share = {c: 100 * pct[c, 1.5, 0.0] / goal for c, _, _ in CREDIT}
    summary["one"] = {
        "goal_pct": goal,
        "end_pct": {str(k): float(v[-1]) for k, v in pct.items()},
        "share_of_goal": {f"{c}@{t}": float(share[c][int(t / 0.25)])
                          for c in share for t in (2, 4, 6, 10, 20, 40, 60)},
        "peak_share": {str(c): float(v.max()) for c, v in share.items()},
        "conservation": max(abs(q["total_end"] / q["total_start"] - 1) for q in runs)}
    stops = [int(t / 0.25) for t in (0, 1, 2, 3, 4, 6, 8, 10, 15, 20, 30, 40)]
    base = {"type": "curves", "x": r(times[keep], 2), "x_ticks": [0, 10, 20, 30, 40],
            "x_label": "time", "x_header": "Time", "stop_prefix": "Time ", "stops": stops,
            "suffix": "%", "digits": 0}
    heat = base | {
        "id": "econostockes-heat", "default_index": 11,
        "y_label": "capital around the company, change from the start",
        "y_domain": [-50, 110], "y_ticks": [-50, 0, 50, 100],
        "series": [
            {"label": "doing well", "tone": "signal", "values": r(pct[3.0, 1.5, 0.0][keep], 2)},
            {"label": "doing well, but overheated", "short_label": "well + overheated",
             "tone": "paper2", "values": r(pct[3.0, 1.5, 1.5][keep], 2)},
            {"label": "just overheated", "tone": "alarm",
             "values": r(pct[3.0, 0.0, 1.5][keep], 2)}]}
    alone = next(q for q in runs if q["credit"] == 0 and q["frames"])
    grown = lambda s: pct[0, 1.5, 0.0][int(s / 0.25)]  # noqa: E731
    summary["one"]["alone_pct"] = {str(s): float(grown(s)) for s in (0, 2, 6, 30)}
    dip = {"id": "econostockes-dip", "type": "flow_map", "cells": 32, "default_index": 3,
           "table_header": "Moment",
           "panels": [{"label": f"time {s}", "dots": dots(alone["frames"][2 * s]), "rings": [WHO],
                       "readout": [{"label": "money around the company", "tone": "signal",
                                    "value": f"{grown(s):+.0f}%" if s else "as everywhere else"}]}
                      for s in (0, 2, 6, 30)]}
    flows = [next(q for q in runs if q["credit"] == c and q["frames"]) for c, _, _ in CREDIT]
    start = 8                    # frame at time 4
    note = lambda c, k: f"{share[c][2 * k]:.0f}% arrived"  # noqa: E731
    flow = {"id": "econostockes-flow", "type": "flow_map", "cells": 32, "default_index": 1,
            "table_header": "Economy (time 4)",
            "panels": [{"label": name, "note": note(c, start), "dots": dots(q["frames"][start]),
                        "rings": [WHO],
                        "readout": [{"label": "arrived at time 4",
                                     "value": f"{share[c][16]:.0f}%", "tone": "signal"}]}
                       for (c, name, _), q in zip(CREDIT, flows)]}
    replay = {"cells": 32, "levels": LEVELS, "dt": 0.5, "start": start,
              "notes": [[note(c, k) for k in range(81)] for c, _, _ in CREDIT],
              "panels": [[dots(m) for m in q["frames"][:81]] for q in flows]}
    return {"econostockes-dip": dip, "econostockes-heat": heat, "econostockes-flow": flow}, {"flow-credit": replay}


def sweep(summary):
    rows = load("sweep")
    by = {g: sorted((q for q in rows if q["gamma0"] == g), key=lambda q: q["credit"])
          for g in (1.0, 2.0, 4.0)}
    summary["sweep"] = {str(g): {"credit": [q["credit"] for q in v],
                                 "settle": [q["settle"] for q in v],
                                 "settled": all(q["settled"] for q in v),
                                 "best": min(v, key=lambda q: q["settle"])["credit"]}
                        for g, v in by.items()}
    summary["grid"] = load("grid")
    main = by[2.0]
    took = {q["credit"]: q["settle"] for q in main}
    best = min(took, key=took.get)
    xs = [q["credit"] for q in main]
    return {"econostockes-sweet": {
        "id": "econostockes-sweet", "type": "curves", "x_log": True, "x": xs,
        "x_ticks": [0, 1, 3, 10, 30, 100], "x_digits": 1, "stop_prefix": "Credit ",
        "x_label": "amount of credit (0 = none)", "x_header": "Credit",
        "y_label": "time for money to settle", "digits": 1,
        "y_log": True, "y_domain": [2, 250], "y_ticks": [3, 10, 30, 100],
        "default_index": xs.index(best), "label_width": 40,
        "notes": [
            {"x": xs[0], "y": took[xs[0]], "offset": [2, -16], "tone": "paper2",
             "label": f"no credit: {took[xs[0]]:.0f}"},
            {"x": best, "y": took[best], "offset": [0, 18], "anchor": "middle", "tone": "signal",
             "label": f"sweet spot: {took[best]:.0f}", "dot": True},
            {"x": xs[-1], "y": took[xs[-1]], "offset": [-12, -6], "anchor": "end",
             "tone": "paper2", "label": f"far too much: {took[xs[-1]]:.0f}"}], "series": [
            {"label": "", "short_label": "settles after", "tone": "signal", "points": True,
             "values": r([q["settle"] for q in main], 2)}]}}, {}


def economy(summary):
    rows = load("economy")
    credits = sorted({q["credit"] for q in rows})
    cols = {k: np.array([[q[k] for q in rows if q["credit"] == c] for c in credits])
            for k in ("misplaced", "agitation")}
    n = cols["misplaced"].shape[1]
    summary["economy"] = {
        "credit": credits, "seeds": n, "drift": max(abs(q["drift"]) for q in rows),
        **{k: {"mean": v.mean(1).tolist(), "se": (v.std(1, ddof=1) / n ** 0.5).tolist()}
           for k, v in cols.items()}}
    gap = 100 * cols["misplaced"].mean(1)
    speed = cols["agitation"].mean(1)
    speed = speed / speed[0]
    summary["economy"]["agitation_ratio"] = speed.tolist()
    top = 5 * (int(gap.max() / 5) + 1)
    gap_fig = {
        "id": "econostockes-gap", "type": "curves", "x_log": True, "x": credits,
        "x_ticks": [0, 1, 3, 10, 30, 100], "stop_prefix": "Credit ",
        "x_label": "amount of credit (0 = none)", "x_header": "Credit",
        "y_label": "capital in the wrong place", "suffix": "%", "digits": 1,
        "y_domain": [0, top], "y_ticks": list(range(0, top + 1, 5)),
        "default_index": int(gap.argmin()), "label_width": 40,
        "series": [{"label": "", "short_label": "in the wrong place", "tone": "signal",
                    "points": True, "values": r(gap, 2)}]}
    pic = next(q["picture"] for q in rows if q["picture"] and q["credit"] == 3.0)
    depth = np.array(pic["depth"])
    cells = np.array(pic["map"])
    summary["economy"]["picture"] = {"max": cells.max() / 1000, "min": cells.min() / 1000}
    city = {"id": "econostockes-economy", "type": "flow_map", "cells": 48, "default_index": 0,
            "panels": [{
                "label": "120 companies", "dots": dots(cells),
                "rings": [{"x": round(x / 24, 4), "y": round(y / 24, 4),
                           "r": round(0.012 + 0.014 * d, 4), "tone": "faint"}
                          for x, y, d in zip(pic["x"], pic["y"], depth) if d > 0],
                "readout": [{"label": "busiest spot", "tone": "signal",
                             "value": f"{cells.max() / 1000:.1f}× the average"},
                            {"label": "emptiest", "value": f"{cells.min() / 1000:.1f}×"}]}]}
    return {"econostockes-gap": gap_fig, "econostockes-economy": city}, {}


def crunch(summary):
    rows = load("crunch")
    get = lambda after, k: np.array(  # noqa: E731
        [q[k] for q in sorted(rows, key=lambda q: q["seed"]) if q["after"] == after])
    kept, cut = 100 * get(10.0, "misplaced"), 100 * get(0.0, "misplaced")
    t = 0.5 * np.arange(1, kept.shape[1] + 1)
    late = t > 60
    diff = cut[:, late].mean(1) - kept[:, late].mean(1)
    summary["crunch"] = {
        "seeds": len(kept), "kept": float(kept[:, late].mean()), "cut": float(cut[:, late].mean()),
        "diff": float(diff.mean()), "diff_se": float(diff.std(ddof=1) / len(diff) ** 0.5),
        "agitation_kept": float(get(10.0, "agitation")[:, late].mean()),
        "agitation_cut": float(get(0.0, "agitation")[:, late].mean())}
    show = t >= 20
    x = t[show]
    top = 5 * (int(cut.mean(0)[show].max() / 5) + 1)
    return {"econostockes-crunch": {
        "id": "econostockes-crunch", "type": "curves", "x": r(x, 1),
        "x_ticks": [20, 40, 60, 80], "x_label": "time", "x_header": "Time",
        "stop_prefix": "Time ", "stops": [int(2 * (v - 20)) for v in range(20, 81, 5)],
        "default_index": 12, "y_label": "capital in the wrong place", "suffix": "%", "digits": 1,
        "y_domain": [0, top], "y_ticks": list(range(0, top + 1, 5)),
        "mark": {"x": 40, "label": "credit disappears"},
        "series": [{"label": "credit withdrawn", "tone": "alarm", "values": r(cut.mean(0)[show], 2)},
                   {"label": "credit kept", "tone": "signal",
                    "values": r(kept.mean(0)[show], 2)}]}}, {}


def failure(summary):
    rows = {q["credit"]: q for q in load("failure")}
    out = {}
    for c, q in rows.items():
        near = np.array(q["near"])
        change = 100 * (near / near[:, :1] - 1)
        out[str(c)] = {"peak_gain": float(change.max(1).mean()), "low": float(change.min(1).mean()),
                       "end": float(change[:, -1].mean()),
                       "goal": float((100 * (np.array(q["goal"]) / near[:, 0] - 1)).mean()),
                       "big": r(np.array(q["big"]) / q["big"][0], 3)[::8]}
    summary["failure"] = out
    spots = [(7.6, 5.2), (5.3, 7.5), (2.5, 4.6), (4.9, 2.3)]
    rings = [{"x": 0.5, "y": 0.5, "r": 0.14}] + [
        {"x": x / 10, "y": y / 10, "r": 0.1, "tone": "paper2"} for x, y in spots]
    start = 6                    # frame at time 3
    fig = {"id": "econostockes-failure", "type": "flow_map", "cells": 32, "default_index": 2,
           "table_header": "Economy",
           "panels": [{"label": name, "dots": dots(rows[c]["frames"][start]), "rings": rings,
                       "readout": [{"label": "neighbours swing up", "tone": tone,
                                    "value": f"{out[str(c)]['peak_gain']:+.0f}%"},
                                   {"label": "then down to",
                                    "value": f"{out[str(c)]['low']:+.0f}%"}]}
                      for c, name, tone in CREDIT]}
    replay = {"cells": 32, "levels": LEVELS, "dt": 0.5, "start": start,
              "panels": [[dots(m) for m in rows[c]["frames"]] for c, _, _ in CREDIT]}
    return {"econostockes-failure": fig}, {"flow-failure": replay}


def versus(summary):
    """Extra money on one side, let go: the fluid against the agent economy.

    The fluid has no months, so its clock is stretched once: the no-credit run is made to lose
    half of the gap in the same month as the agents. The shape of the curves is not adjusted.
    """
    agents = load("agents_release")
    left = 100 * np.array(agents["left"])
    months = np.arange(len(left))
    after = int(np.argmax(left <= 50))
    half = after - 1 + (left[after - 1] - 50) / (left[after - 1] - left[after])
    runs = {q["credit"]: 100 * np.array(q["left"]) for q in load("release")}
    t = 0.1 * np.arange(len(runs[0]))
    scale = half / float(np.interp(-50, -runs[0], t))
    end = 24
    pts = list(range(end + 1))
    fine = [m / 4 for m in range(4 * end + 1)]
    fluid = {c: np.interp(fine, t * scale, v) for c, v in runs.items()}
    summary["versus"] = {
        "half_month": float(half), "months_per_time": scale,
        "rms_no_credit": float(np.sqrt(np.mean((left[pts] - fluid[0][::4]) ** 2))),
        "rms_lots": float(np.sqrt(np.mean((left[pts] - fluid[30][::4]) ** 2))),
        "low": {"agents": float(left.min()), **{str(c): float(v.min()) for c, v in fluid.items()}},
        "agents": r(left[pts], 1), "fluid": {str(c): r(v[::4], 1) for c, v in fluid.items()}}
    one = load("agents_one_market")
    x = np.array(one["x"])[13:].mean(0)
    others = np.delete(x, one["settings"]["well"])
    summary["one_market"] = {"before": one["well"]["mean"][0], "well": float(x[one["settings"]["well"]]),
                             "se_month": float(np.mean(one["well"]["se"])),
                             "others_sd": float(others.std(ddof=1)), "others_max": float(others.max()),
                             "seeds": one["settings"]["seeds"], "delta": one["settings"]["delta"]}
    joined = r(np.interp(fine, months, left), 1)
    return {"econostockes-versus": {
        "id": "econostockes-versus", "type": "curves", "x": fine,
        "x_ticks": [0, 6, 12, 18, 24], "x_label": "months", "x_header": "Month",
        "stop_prefix": "Month ", "stops": [4 * m for m in range(end + 1)],
        "default_index": 6, "y_label": "how much of the gap is left", "suffix": "%", "digits": 0,
        "y_domain": [-75, 100], "y_ticks": [-50, 0, 50, 100],
        "series": [
            {"label": "my fluid, lots of credit", "short_label": "fluid, lots of credit",
             "tone": "muted", "dashed": True, "values": r(fluid[30], 1),
             "label_at": [4.1, -62]},
            {"label": "agent economy", "tone": "signal", "values": joined, "label_dy": 9},
            {"label": "my fluid, no credit", "short_label": "fluid, no credit",
             "tone": "paper2", "values": r(fluid[0], 1), "label_dy": -9}]}}, {}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--blog", type=pathlib.Path)
    a = p.parse_args()
    summary, figures, replays = {}, {}, {}
    for part, needs in ((one, "one"), (sweep, "sweep"), (economy, "economy"), (crunch, "crunch"),
                        (failure, "failure"), (versus, "release")):
        if not (RESULTS / f"{needs}.json").exists():
            print(f"skipped {part.__name__}: no {needs}.json yet")
            continue
        f, m = part(summary)
        figures |= f
        replays |= m
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    if a.blog:
        out = a.blog / "assets/data/econostockes"
        out.mkdir(parents=True, exist_ok=True)
        for name, spec in figures.items():
            # JSON is valid YAML, one key a line keeps it readable.
            body = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in spec.items())
            (a.blog / "_data/figures" / f"{name}.yml").write_text(body + "\n")
        for name, data in replays.items():
            (out / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"{len(figures)} figures, {len(replays)} replays")


if __name__ == "__main__":
    main()

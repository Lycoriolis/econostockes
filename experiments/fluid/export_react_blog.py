"""Turn the two-fluid runs (companies that can overheat) into the blog's figure files.

Reads results/fluid/react/, writes figure data under the Jekyll site. Nothing is simulated or fitted
here. The moment shown on the map is the one whose share of burning companies is closest to the
average of the whole recording, so it is not picked for its looks.

Usage: uv run python -m experiments.fluid.export_react_blog [--blog ../Lycoriolis.github.io]
"""
import argparse
import json
import pathlib

import numpy as np

from experiments.fluid import chances
from experiments.fluid.export_blog import LEVELS, dots, r

RESULTS = pathlib.Path("results/fluid/react")


def load(name):
    return json.loads((RESULTS / f"{name}.json").read_text())


def spark():
    """The same good news for one company, at three amounts of credit."""
    runs = {q["credit"]: q for q in load("grid") if q["hype_per_volume"] == 1}
    calm = runs[0]["calm"] * 10
    keep = slice(calm - 50, calm + 301, 2)
    t = np.arange(-50, 301, 2) / 10
    line = lambda c: r(100 * (np.array(runs[c]["money"])[keep] / runs[c]["money"][calm] - 1), 1)  # noqa: E731
    show = [-5, 0, 1, 2, 3, 4, 6, 8, 10, 15, 20, 30]
    out = {"id": "econostockes-spark", "type": "curves", "x": r(t, 1),
           "x_ticks": [0, 10, 20, 30], "x_label": "time after the good news", "x_header": "Time",
           "stop_prefix": "Time ", "stops": [int(round((s + 5) * 5)) for s in show],
           "default_index": 5, "y_label": "money around the company, change", "suffix": "%",
           "digits": 0, "y_domain": [-90, 50], "y_ticks": [-50, 0, 50],
           "mark": {"x": 0, "label": "good news"},
           "series": [{"label": "credit 1", "tone": "signal",
                       "values": line(1), "label_dy": -9},
                      {"label": "no credit", "tone": "paper2", "values": line(0), "label_dy": 9},
                      {"label": "credit 4", "tone": "alarm",
                       "values": line(4)}]}
    crash = np.array(out["series"][2]["values"])
    low = int(crash.argmin())
    fire = runs[4]["fires"][0] - runs[4]["calm"]
    assert len(runs[4]["fires"]) == 1 and 0 < fire < t[low]
    out["notes"] = [{"x": round(float(t[low]), 1), "y": float(crash[low]), "tone": "alarm",
                     "dot": True, "offset": [14, 8],
                     "label": f"it catches fire: {-crash[low]:.0f}% of its money flees",
                     "short_label": f"fire: {-crash[low]:.0f}% flees"}]
    for s in out["series"]:
        v = s["values"]
        print("spark", s["label"], "highest", max(v), "lowest", min(v), "end", v[-1])
    return out


def fires():
    calm, busy = load("film")
    share = np.array([len(b) / n for b, n in zip(busy["burning"], busy["alive"], strict=True)])
    k = int(np.argmin(np.abs(share - share.mean())))
    now = calm["from"] + k * calm["dt"]
    print(f"film seed {calm['seed']}: frame {k} (time {now}), burning now {share[k]:.3f}, "
          f"average {share.mean():.3f}, range {share.min():.3f} to {share.max():.3f}; "
          f"burning without credit: {max(map(len, calm['burning']))}")
    panels = [{"label": name, "dots": dots(q["maps"][k]), "fires": q["burning"][k],
               "readout": [{"label": f"on fire at time {k * calm['dt']:.0f}", "tone": tone,
                            "value": f"{len(q['burning'][k])} of {q['alive'][k]}"}]}
              for name, tone, q in (("No credit", "paper2", calm), ("With credit", "alarm", busy))]
    fig = {"id": "econostockes-fires", "type": "flow_map", "cells": calm["cells"], "fire_r": 0.021,
           "default_index": 1, "table_header": "Economy", "panels": panels}
    replay = {"cells": calm["cells"], "levels": LEVELS, "dt": calm["dt"], "start": k,
              "panels": [[dots(m) for m in q["maps"]] for q in (calm, busy)],
              "fires": [q["burning"] for q in (calm, busy)]}
    return fig, replay


def blaze():
    rows = load("summary")["economy"]
    return {"id": "econostockes-blaze", "type": "curves", "x_log": True,
            "x": [q["credit"] for q in rows], "x_ticks": [0, 1, 2, 4, 8, 16], "x_digits": 1,
            "stop_prefix": "Credit ", "x_label": "amount of credit (0 = none)", "x_header": "Credit",
            "y_label": "companies on fire at the same time", "suffix": "%", "digits": 0,
            "y_domain": [0, 80], "y_ticks": [0, 20, 40, 60, 80], "default_index": 3,
            "label_width": 40,
            "series": [{"label": "", "short_label": "on fire", "tone": "alarm", "points": True,
                        "values": r([100 * q["share_on_fire"][0] for q in rows], 1)}]}


def tinder():
    """How often big good news ends in a fire. No credit: seeds 0 to 4, which never had one."""
    got = load("triggers")
    assert load("summary")["economy"][0]["fires"][0] == 0
    vals = [("No credit", 0)] + [(f"Credit {c}", 100 * got[f"new credit {c}"]["of_which_burn_within_3"])
                                 for c in (1, 2, 4, 8)]
    return {"id": "econostockes-tinder", "type": "bars", "max": 100, "suffix": "%", "digits": 0,
            "title": "big good news that ends in a fire", "value_label": "ends in a fire",
            "row_header": "Economy", "label_width": 110, "default_index": 2,
            "rows": [{"label": n, "value": round(v, 1), "tone": "alarm"} for n, v in vals]}


def prevention():
    audit = RESULTS / "prevention_audit.json"
    got = json.loads(audit.read_text()) if audit.exists() else load("prevention_tested")
    rows = []
    for c in ("2", "4"):
        for name, key, tone in (("lenders wait for the fire", "less_credit", "alarm"),
                                ("lenders act early", "prevention", "signal")):
            rows.append({"label": f"Credit {c}, {name}", "tone": tone,
                         "value": round(100 * got[c][key]["on_fire"], 1)})
    return {"id": "econostockes-prevention", "type": "bars", "max": 50, "suffix": "%", "digits": 0,
            "title": "companies on fire at the same time", "value_label": "on fire",
            "row_header": "Economy", "label_width": 250, "default_index": 1, "gap_after": [1],
            "rows": rows}


def clock():
    """Output against credit for three lengths of chance: average change over the five test economies."""
    runs = chances.load(RESULTS, range(15, 20))

    def change(w):
        none = runs[w, 0.0, False]["output"]
        return r([100 * (runs[w, c, False]["output"] / none - 1).mean() for c in chances.LEVELS], 1)

    names = ((1.0, "very short chances", "signal", 0), (1.5, "short chances", "paper2", -4),
             (3.0, "long chances", "muted", 5))
    series = [{"label": n, "tone": t, "points": w < 3, "dashed": w == 3,
               "values": change(w), "label_dy": dy} for w, n, t, dy in names]
    notes = []
    for s, offset in zip(series[:2], ([0, -14], [12, 18]), strict=True):
        k = int(np.argmax(s["values"]))
        notes.append({"x": chances.LEVELS[k], "y": s["values"][k], "offset": offset, "tone": s["tone"],
                      "anchor": "middle", "dot": True, "label": f"+{s['values'][k]:.0f}%"})
    return {"id": "econostockes-clock", "type": "curves", "x_log": True, "x": list(chances.LEVELS),
            "x_ticks": [0, 0.5, 1, 2, 4], "x_digits": 1, "stop_prefix": "Credit ",
            "x_label": "amount of credit (0 = none)", "x_header": "Credit",
            "y_label": "what the economy produces, change", "suffix": "%", "digits": 0,
            "y_domain": [-30, 65], "y_ticks": [-20, 0, 20, 40, 60], "default_index": 2,
            "ref": {"value": 0, "label": "same as no credit"}, "notes": notes, "series": series}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--blog", type=pathlib.Path)
    a = p.parse_args()
    city, replay = fires()
    figures = [spark(), city, blaze(), tinder(), prevention(), clock()]
    for f in figures[2:]:
        print(f["id"], f.get("rows") or [q["values"] for q in f["series"]])
    if a.blog:
        for f in figures:
            # JSON is valid YAML, one key a line keeps it readable.
            body = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in f.items())
            (a.blog / "_data/figures" / f"{f['id']}.yml").write_text(body + "\n")
        out = a.blog / "assets/data/econostockes/flow-fires.json"
        out.write_text(json.dumps(replay, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()

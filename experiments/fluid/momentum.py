"""Does momentum matter? The pure oil economies with a tenth of the momentum, against their twins.
Rules: docs/company-reactions-design.md, "Does momentum matter?", written before the runs.

Usage: uv run python -m experiments.fluid.momentum [--dir results/fluid]
"""
import argparse
import json
import pathlib

import numpy as np

from experiments.fluid.chances import KEYS, measure

SEEDS = range(20, 25)
LEVELS = (0.0, 1.0, 4.0, 16.0)


def load(d, name):
    """{(credit, hype): {measure: one value per seed}} for chances of 1 and lending that follows pull."""
    out = {}
    for s in SEEDS:
        for run in json.loads((d / "react" / f"{name}_{s}.json").read_text()):
            if run["window"] != 1 or not run["eq_lending"]:
                continue
            assert run["money_only_hype"] and abs(run["drift"]) < 1e-9
            assert run.get("inertia", 1) == (0.1 if name == "light" else 1)
            key = float(run["credit"]), float(run["hype_per_volume"])
            for k, v in measure(run).items():
                out.setdefault(key, {}).setdefault(k, []).append(v)
    return {k: {m: np.array(v) for m, v in r.items()} for k, r in out.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid"))
    a = p.parse_args()
    box = {}
    for q in json.loads((a.dir / "momentum.json").read_text()):
        box.setdefault(q["inertia"], {})[q["credit"]] = q["settle"] if q["settled"] else None
    for m, r in sorted(box.items()):
        print("box, momentum", m, r)
    best_box = {m: min((v, c) for c, v in r.items() if v is not None)[1] for m, r in box.items()}
    full, light = load(a.dir, "oil"), load(a.dir, "light")
    for key in sorted(light, key=lambda k: (k[1], k[0])):
        for name, runs in (("full", full), ("tenth", light)):
            print("credit", key[0], "hype", key[1], f"{name:5}",
                  *(f"{k} {runs[key][k].mean():.4f}" for k in KEYS))
    change = {f"credit {c} hype {h}": light[c, h]["output"] / full[c, h]["output"] - 1
              for c, h in light}
    best = {name: max(LEVELS, key=lambda c: runs[c, 1.0]["output"].mean())
            for name, runs in (("full", full), ("tenth", light))}
    small = {c: abs(change[f"credit {c} hype 1.0"].mean()) < 0.05 for c in (0.0, 1.0, 4.0)}
    fires = light[4.0, 4.0]["on_fire"].mean() / full[4.0, 4.0]["on_fire"].mean() - 1
    holds = {
        "M1": best_box[0.1] >= 5 and best_box[0.01] >= 20,
        "M2": all(abs(r[0] / box[1][0] - 1) <= 0.1 for r in box.values()),
        "M3": small[0.0] and small[1.0],
        "M4": change["credit 16.0 hype 1.0"].mean() >= 0.05,
        "M5": fires <= -1 / 3,
    }
    nothing = all(small.values()) and best["full"] == best["tenth"]
    print("best credit, box", best_box, "economy", best)
    for k, v in change.items():
        print("output,", k, "mean", round(v.mean(), 3), "seeds", v.round(3).tolist())
    print("companies on fire, credit 4, strong hype:", round(fires, 3))
    print({k: bool(v) for k, v in holds.items()}, "momentum adds nothing:", bool(nothing))
    out = {"holds": {k: bool(v) for k, v in holds.items()}, "adds_nothing": bool(nothing),
           "best_box": best_box, "best_economy": best, "box": box,
           "output_change": {k: v.round(4).tolist() for k, v in change.items()},
           "fires_change": round(float(fires), 4),
           "runs": [{"credit": c, "hype": h, "momentum": m,
                     **{k: round(float(runs[c, h][k].mean()), 4) for k in KEYS}}
                    for c, h in sorted(light) for m, runs in ((1, full), (0.1, light))]}
    (a.dir / "react" / "momentum_tested.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

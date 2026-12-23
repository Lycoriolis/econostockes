"""Is credit worth its fires when good chances do not wait for money?
Rules: docs/company-reactions-design.md, "Giving credit a job", written before the runs.

`choose` reads seeds 0 and 1 and saves the best credit level for each length of chance; `test` judges
the predictions on seeds 15 to 19.

Usage: uv run python -m experiments.fluid.chances <choose|test> [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

START, BIG = 20.0, 0.3
WINDOWS, LEVELS = (1.0, 1.5, 3.0), (0.0, 0.5, 1.0, 2.0, 4.0)
KEYS = ["output", "seized", "on_fire", "fires", "failures", "misplaced"]


def measure(run):
    first = round(START / run["dt"])
    big = [c for c in run["chances"] if c[0] >= START and c[3] > BIG]
    return {"output": float(np.mean(run["output"][first:])),
            "seized": float(np.mean([c[4] for c in big])),
            "on_fire": float(np.mean(run["on_fire"][first:]) / run["firms"]),
            "fires": sum(e[0] > START for e in run["fires"]),
            "failures": sum(e[0] > START for e in run["failures"]),
            "misplaced": float(np.mean(run["misplaced"][first:]))}


def load(d, seeds):
    """{(window, credit, prevention): {measure: one value per seed}}"""
    out = {}
    for s in seeds:
        for run in json.loads((d / f"chance_{s}.json").read_text()):
            key = run["window"], float(run["credit"]), run["warn_hype"] > 0
            for k, v in measure(run).items():
                out.setdefault(key, {}).setdefault(k, []).append(v)
    return {k: {m: np.array(v) for m, v in r.items()} for k, r in out.items()}


def table(runs):
    for (w, c, p), r in sorted(runs.items()):
        print(f"chance {w} credit {c} {'prevention' if p else '':10}",
              *(f"{k} {r[k].mean():.3f}" for k in KEYS))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["choose", "test"])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    runs = load(a.dir, (0, 1) if a.step == "choose" else range(15, 20))
    table(runs)
    file = a.dir / "chances_chosen.json"
    if a.step == "choose":
        best = {k: {str(w): max(LEVELS, key=lambda c: runs[w, c, False][k].mean()) for w in WINDOWS}
                for k in ("output", "seized")}
        file.write_text(json.dumps(best))
        print("best credit", best)
        return
    best = json.loads(file.read_text())

    def more(w, c, k, prevention=False, against=0.0):
        """Gain over credit `against`: a share of output, or points of chances seized."""
        x, y = runs[w, c, prevention][k], runs[w, against, False][k]
        return x / y - 1 if k == "output" else x - y

    c1, c3 = best["seized"]["1.5"], best["output"]
    gains = {
        "C1": more(1.5, c1, "seized"),
        **{f"C2 credit {c}": more(3.0, c, "seized") for c in LEVELS[1:]},
        **{f"C3 chance {w}": more(w, c3[str(w)], "output") for w in (1.0, 1.5)},
        **{f"C4 chance {w}": more(w, 4.0, "output") for w in WINDOWS},
        **{f"C5 chance {w}": more(w, 2.0, "output", True, c3[str(w)]) for w in (1.0, 1.5)},
    }

    def every(name, rule):
        return all(rule(v) for k, v in gains.items() if k.startswith(name))

    holds = {
        "C1": c1 in (0.5, 1.0) and every("C1", lambda v: v.mean() >= 0.15),
        "C2": every("C2", lambda v: v.mean() < 0.10),
        "C3": every("C3", lambda v: v.min() >= 0.05),
        "C4": every("C4", lambda v: v.mean() < 0),
        "C5": every("C5", lambda v: v.mean() > 0),
    }
    print("chosen", best)
    for k, v in gains.items():
        print(k, "mean", round(v.mean(), 3), "seeds", v.round(3).tolist())
    print({k: bool(v) for k, v in holds.items()})
    out = {"chosen": best, "holds": {k: bool(v) for k, v in holds.items()},
           "gains": {k: v.round(4).tolist() for k, v in gains.items()},
           "runs": [{"chance": w, "credit": c, "prevention": p,
                     **{k: round(float(r[k].mean()), 4) for k in KEYS}}
                    for (w, c, p), r in sorted(runs.items())]}
    (a.dir / "chances_tested.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""Is credit worth having when it is pure oil, and good chances do not wait for money?
Rules: docs/company-reactions-design.md, "Credit as pure oil", written before the runs.

`choose` reads seeds 0 and 1 and saves the best credit for each length of chance; `test` judges the
predictions on seeds 20 to 24.

Usage: uv run python -m experiments.fluid.oil <choose|test> [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

from experiments.fluid.chances import KEYS, WINDOWS, measure

LEVELS = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0)
BEFORE = {1.0: 0.53, 1.5: 0.28}  # gain of the best credit when credit's volume also made hype


def load(d, seeds):
    """{(window, credit, hype, even lending): {measure: one value per seed}}"""
    out = {}
    for s in seeds:
        for run in json.loads((d / f"oil_{s}.json").read_text()):
            assert run["money_only_hype"] and abs(run["drift"]) < 1e-9
            key = (float(run["window"]), float(run["credit"]), float(run["hype_per_volume"]),
                   not run["eq_lending"])
            for k, v in measure(run).items():
                out.setdefault(key, {}).setdefault(k, []).append(v)
    return {k: {m: np.array(v) for m, v in r.items()} for k, r in out.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["choose", "test"])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    runs = load(a.dir, (0, 1) if a.step == "choose" else range(20, 25))
    for (w, c, h, even), r in sorted(runs.items()):
        print(f"chance {w} credit {c:4} hype {h} {'even' if even else '':4}",
              *(f"{k} {r[k].mean():.4f}" for k in KEYS))
    file = a.dir / "oil_chosen.json"
    if a.step == "choose":
        best = {str(w): max(LEVELS, key=lambda c: runs[w, c, 1.0, False]["output"].mean())
                for w in WINDOWS}
        file.write_text(json.dumps(best))
        print("best credit", best)
        return
    best = {float(w): c for w, c in json.loads(file.read_text()).items()}

    def more(w, c, against=0.0, hype=1.0):
        """Gain in output over credit `against`, one value per seed."""
        return runs[w, c, hype, False]["output"] / runs[w, against, hype, False]["output"] - 1

    short = (1.0, 1.5)
    gains = {**{f"chance {w} credit {c}": more(w, c) for w in WINDOWS for c in LEVELS[1:]},
             **{f"O4 chance {w}": more(w, 16.0, best[w]) for w in short},
             "O6": more(1.0, 4.0, 1.0, 4.0)}
    calm = [r["on_fire"].mean() for (w, c, h, even), r in runs.items()
            if h == 1 and c <= 4 and not even]
    holds = {
        "O1": max(calm) < 0.02,
        "O2": all(best[w] >= 2 for w in short),
        "O3": all(more(w, best[w]).mean() >= BEFORE[w] for w in short),
        "O4": all(gains[f"O4 chance {w}"].mean() <= -0.05 for w in short),
        "O5": all(more(3.0, c).mean() < 0.05 for c in LEVELS[1:]),
        "O6": gains["O6"].mean() < 0,
    }
    print("chosen", best)
    for k, v in gains.items():
        print(k, "mean", round(v.mean(), 3), "seeds", v.round(3).tolist())
    print({k: bool(v) for k, v in holds.items()})
    out = {"chosen": best, "holds": {k: bool(v) for k, v in holds.items()},
           "gains": {k: v.round(4).tolist() for k, v in gains.items()},
           "runs": [{"chance": w, "credit": c, "hype": h, "even_lending": even,
                     **{k: round(float(r[k].mean()), 4) for k in KEYS}}
                    for (w, c, h, even), r in sorted(runs.items())]}
    (a.dir / "oil_tested.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

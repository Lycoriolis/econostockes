"""Follow-ups to the momentum test: finer grid, no hype, long chances.
Rules: docs/company-reactions-design.md, "Follow-up checks".

Usage: uv run python -m experiments.fluid.momentum_checks [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

from experiments.fluid.chances import measure


def load(d, name, seeds, window, hype):
    """{(momentum, credit): {measure: one value per seed}}"""
    out = {}
    for s in seeds:
        for run in json.loads((d / f"{name}_{s}.json").read_text()):
            if run["window"] != window or run["hype_per_volume"] != hype or not run["eq_lending"]:
                continue
            assert run["money_only_hype"] and abs(run["drift"]) < 1e-9
            for k, v in measure(run).items():
                out.setdefault((run.get("inertia", 1), float(run["credit"])), {}).setdefault(k, []).append(v)
    return {k: {m: np.array(v) for m, v in r.items()} for k, r in out.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    d = p.parse_args().dir
    change = lambda r, c: r[0.1, c]["output"] / r[1, c]["output"] - 1
    usual = load(d, "oil", (20, 21), 1, 1) | load(d, "light", (20, 21), 1, 1)
    fine = load(d, "light_fine", (20, 21), 1, 1)
    calm = load(d, "light_calm", range(20, 25), 1, 0)
    long = load(d, "oil", range(20, 23), 3, 1) | load(d, "light_long", range(20, 23), 3, 1)
    out = {"fine": {}, "calm": {}, "long": {}}
    for name, runs in (("usual", usual), ("fine", fine), ("calm", calm), ("long", long)):
        for (m, c), r in sorted(runs.items()):
            print(f"{name:5} momentum {m} credit {c:4}", *(f"{k} {v.mean():.4f}" for k, v in r.items()))
    for c in (0.0, 1.0, 4.0):
        f, u = change(fine, c), change(usual, c)
        ok = np.all(np.sign(f) == np.sign(f[0])) and abs(f.mean()) >= max(0.05, abs(u.mean()) / 2) \
            and f.mean() * u.mean() > 0
        out["fine"][c] = {"usual": u.round(4).tolist(), "fine": f.round(4).tolist(), "trusted": bool(ok)}
    for m in (1, 0.1):
        v = calm[m, 16.0]["output"] / calm[m, 4.0]["output"] - 1
        out["calm"][f"credit 16 against 4, momentum {m}"] = v.round(4).tolist()
    for c in (0.0, 2.0):
        out["long"][c] = change(long, c).round(4).tolist()
    print(json.dumps(out, indent=1))
    (d / "momentum_checks.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""What sets companies on fire, and how fragile the economy is when good news comes.

Written after the warning-sign test failed (docs/company-reactions-design.md). First looked at on
seeds 0 to 4, then repeated unchanged on seeds 5 to 9.

Usage: uv run python -m experiments.fluid.fire_triggers [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

from experiments.fluid.warning_sign import auc

FIRST = 40  # t = 20


def trace(run, rng):
    n, dt = run["firms"], run["dt"]
    t = {k: np.array(v).reshape(-1, n) for k, v in run["table"].items()}
    alive, steps = t["alive"] > 0, len(t["depth"])
    jump = np.diff(t["depth"], axis=0, prepend=t["depth"][:1])
    good = (jump > 0.05) & alive

    def since(k, i):
        j = np.nonzero(good[: k + 1, i])[0]
        return (k - j[-1]) * dt if len(j) else np.inf

    burn = np.zeros((steps + 8, n), bool)
    after = []
    for when, i, *_ in run["fires"]:
        k = min(int(np.ceil(when / dt)) - 1, steps - 1)
        burn[k, int(i)] = True
        if k >= FIRST:
            after.append(since(k, int(i)))
    chance = [since(rng.integers(FIRST, steps), rng.integers(n)) for _ in range(1000)]
    big = [(jump[k, i], burn[k:k + 7, i].any()) for k, i in zip(*np.nonzero((jump > 0.3) & alive),
                                                              strict=True)
           if FIRST <= k < steps - 8 and alive[k - 1, i] and t["temp"][k - 1, i] < 1.3]
    return np.array(after), np.array(chance), np.array(big, float)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    out = {}
    for name, seeds in (("known", range(5)), ("new", range(5, 10))):
        by, rng = {}, np.random.default_rng(0)
        for s in seeds:
            for r in json.loads((a.dir / f"warn_{s}.json").read_text()):
                by.setdefault(r["credit"], []).append(trace(r, rng))
        for c, rows in by.items():
            after, chance, big = (np.concatenate(v) for v in zip(*rows, strict=True))
            out[f"{name} credit {c}"] = {
                "fires_within_2_of_good_news": round(float((after <= 2).mean()), 3),
                "any_moment_within_2_of_good_news": round(float((chance <= 2).mean()), 3),
                "big_good_news": len(big), "of_which_burn_within_3": round(float(big[:, 1].mean()), 3),
                "size_of_news_tells_burning": round(auc(big[:, 0], big[:, 1] > 0), 3)}
    (a.dir / "triggers.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    main()

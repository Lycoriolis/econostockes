"""Tests predictions R1 to R7 of docs/company-reactions-design.md on the two-fluid runs.

The rules below were written before any 120-company result was read.
Fires before t = 20 are ignored (settling in). Two fires are linked when they are less than 2.5
apart on the map and less than 2 time units apart. "Chance" = the same places with shuffled times.

Usage: uv run python -m experiments.fluid.react_report [--dir results/fluid/react]
"""
import argparse
import collections
import glob
import json
import pathlib

import numpy as np

START, NEAR, SOON, SHUFFLES = 20.0, 2.5, 2.0, 300
LAGS = [0.5, 1.0, 2.0, 3.0, 5.0, 8.0]


def load(pattern):
    return [r for f in sorted(glob.glob(pattern)) for r in json.loads(pathlib.Path(f).read_text())]


def mean_se(v):
    v = np.asarray(v, float)
    se = v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else float("nan")
    return [round(float(v.mean()), 4), round(float(se), 4)]


def events(rows):
    e = np.array(rows, float).reshape(-1, 4)
    return e[e[:, 0] > START]


def links(t, near):
    return near & (np.abs(t[:, None] - t[None]) < SOON)


def groups(linked):
    """Sizes of the connected groups of fires."""
    left, sizes = set(range(len(linked))), []
    while left:
        todo, size = [left.pop()], 0
        while todo:
            size += 1
            new = left & set(np.nonzero(linked[todo.pop()])[0].tolist())
            left -= new
            todo += new
        sizes.append(size)
    return np.array(sizes)


def clustering(run, rng):
    e = events(run["fires"])
    d = np.hypot(e[:, 2, None] - e[None, :, 2], e[:, 3, None] - e[None, :, 3])
    near = (d < NEAR) & (e[:, 1, None] != e[None, :, 1])
    real = links(e[:, 0], near)
    chance = [links(rng.permutation(e[:, 0]), near) for _ in range(SHUFFLES)]
    return {"pairs": int(real.sum() // 2), "chance_pairs": np.array([c.sum() // 2 for c in chance]),
            "sizes": groups(real), "chance_largest": [groups(c).max() for c in chance[:60]]}


def auc(bad, good):
    """Chance that a company about to burn shows more than one that is not. 0.5 = useless."""
    v = np.concatenate([bad, good])
    _, where, count = np.unique(v, return_inverse=True, return_counts=True)
    rank = (np.cumsum(count) - (count - 1) / 2)[where]
    return float((rank[: len(bad)].sum() - len(bad) * (len(bad) + 1) / 2) / len(bad) / len(good))


def warning(run):
    """How well each reading, taken `lag` before a fire, tells the company from calm ones."""
    n, dt = run["firms"], run["dt"]
    tab = {k: np.array(v).reshape(-1, n) for k, v in run["table"].items()}
    fires = np.array(run["fires"], float).reshape(-1, 4)
    steps = len(tab["temp"])
    first = int(START / dt)
    busy = np.zeros((steps, n), bool)  # burning, just burnt, or about to burn within 8
    for t, i, *_ in fires:
        k = int(t / dt)
        busy[max(k - 16, 0):k + 10, int(i)] = True
    calm = (tab["alive"] > 0) & ~busy
    calm[:first] = False
    out = {k: {} for k in ("credit", "temp", "hype", "money")}
    for lag in LAGS:
        rows = []
        for t, i, *_ in fires:
            k, i = int(np.floor((t - lag) / dt)) - 1, int(i)
            prior = [u for u, j, *_ in fires if int(j) == i and u < t]
            clean = not prior or t - lag - max(prior) > 5
            if k >= first and clean and tab["alive"][k, i] > 0:
                rows.append((k, i))
        if len(rows) >= 10:
            k, i = np.array(rows).T
            for name in out:
                out[name][str(lag)] = auc(tab[name][k, i], tab[name][calm])
    return out


def after_fire(run, within=5.0):
    """Failures that came within `within` of the company's own fire, and all failures."""
    fires = collections.defaultdict(list)
    for t, i, *_ in run["fires"]:
        fires[i].append(t)
    bad = [e for e in run["failures"] if e[0] > START]
    burnt = sum(any(0 <= t - u < within for u in fires[i]) for t, i, *_ in bad)
    return burnt, len(bad)


def late(run, key):
    return float(np.mean(run[key][int(START / run["dt"]):]))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", default="results/fluid/react")
    a = p.parse_args()
    d, rng, out = a.dir, np.random.default_rng(0), {}

    grid = load(f"{d}/grid.json")
    out["R1_R2_one_company"] = [
        {"credit": r["credit"], "hype": r["hype_per_volume"], "fires": len(r["fires"]),
         "peak_T": round(max(r["temp"]), 2), "money_before": round(r["money"][r["calm"] * 10], 2),
         "money_least_after": round(min(r["money"][r["calm"] * 10:]), 2)} for r in grid]

    runs = load(f"{d}/economy_*.json")
    by = collections.defaultdict(list)
    for r in runs:
        by[r["credit"]].append(r)
    out["largest_money_drift"] = max(abs(r["drift"]) for r in runs)
    out["economy"] = []
    for c, rs in sorted(by.items()):
        burnt = [after_fire(r) for r in rs]
        row = {"credit": c, "seeds": len(rs), "fires": mean_se([len(events(r["fires"])) for r in rs]),
               "failures": mean_se([b[1] for b in burnt]),
               "failures_after_fire": mean_se([b[0] for b in burnt]),
               "misplaced": mean_se([late(r, "misplaced") for r in rs]),
               "agitation": mean_se([late(r, "agitation") for r in rs]),
               "alive": mean_se([late(r, "alive") for r in rs]),
               # Added after reading the results: a company that never cools counts as one fire.
               "share_on_fire": mean_se([late(r, "on_fire") / r["firms"] for r in rs])}
        if min(len(events(r["fires"])) for r in rs) >= 10:
            cl = [clustering(r, rng) for r in rs]
            real = sum(x["pairs"] for x in cl)
            chance = sum(x["chance_pairs"] for x in cl)
            sizes = np.sort(np.concatenate([x["sizes"] for x in cl]))[::-1]
            top = max(1, round(len(sizes) / 10))
            row |= {"linked_pairs": real, "linked_pairs_by_chance": round(float(chance.mean()), 1),
                    "p_chance": round((1 + int((chance >= real).sum())) / (SHUFFLES + 1), 4),
                    "crises": len(sizes), "alone": int((sizes == 1).sum()),
                    "largest": int(sizes[0]),
                    "largest_by_chance": round(float(np.mean(
                        np.max([x["chance_largest"] for x in cl], axis=0))), 1),
                    "share_of_fires_in_top_tenth": round(float(sizes[:top].sum() / sizes.sum()), 3)}
            w = [warning(r) for r in rs]
            row["warning"] = {k: {g: round(float(np.mean([x[k][g] for x in w if g in x[k]])), 3)
                                  for g in map(str, LAGS) if any(g in x[k] for x in w)}
                              for k in w[0]}
        out["economy"].append(row)

    out["freeze"] = []
    kept = {(r["seed"], r["credit"]): r for r in runs}
    off = collections.defaultdict(list)
    for r in load(f"{d}/freeze_*.json"):
        off[r["credit"]].append((kept[r["seed"], r["credit"]], r))
    for c, pairs in sorted(off.items()):
        diff = lambda f: mean_se([f(on) - f(no) for on, no in pairs])  # noqa: E731
        out["freeze"].append({
            "credit": c,
            "share_on_fire_without": mean_se([late(no, "on_fire") / no["firms"] for _, no in pairs]),
            "with_minus_without": {
                "failures_after_fire": diff(lambda r: after_fire(r)[0]),
                "failures": diff(lambda r: after_fire(r)[1]),
                "fires": diff(lambda r: len(events(r["fires"]))),
                "misplaced": diff(lambda r: late(r, "misplaced"))}})
    out["hype"] = [{"credit": r["credit"], "hype": r["hype_per_volume"], "seed": r["seed"],
                    "fires": len(events(r["fires"])), "failures": after_fire(r)[1]}
                   for r in load(f"{d}/hype*.json")]
    pathlib.Path(d, "summary.json").write_text(json.dumps(out, indent=1))
    for k in ("largest_money_drift", "economy", "freeze", "hype"):
        print(k, *(out[k] if isinstance(out[k], list) else [out[k]]), sep="\n  ")


if __name__ == "__main__":
    main()

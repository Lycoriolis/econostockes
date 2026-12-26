"""Turn the real industries and the growing companies into the blog's figure files.

Reads data/interim/french/ and results/fluid/growing/, writes figure data under the Jekyll site. Nothing is
simulated or fitted here. Rules and results: docs/growing-companies.md.

Usage: uv run python -m experiments.fluid.export_growing_blog [--blog ../Lycoriolis.github.io]
"""
import argparse
import json
import pathlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from experiments.fluid import growing as g
from experiments.fluid.export_blog import r

RESULTS = pathlib.Path("results/fluid/growing")
# The first setting of each file is the one that was tested. Later settings are twins.
TRIES = ("fluid", "fluid2", "fluid3", "fluid4", "fluid5")
TWINS = ("none", "none2", "none3", "none4", "none5")


def first(name):
    return [x for _, x in next(iter(g.load(RESULTS / f"{name}.json").values()))]


def one(job):
    """Months, booms and paths around doublings of one economy, or of the real industries (name None)."""
    name, k = job
    real, mkt = g.real()
    x = real if name is None else first(name)[k][:, : real.shape[1]]
    return name, g.ordinary(x, mkt), g.booms(x, mkt), paths(x, mkt)


def paths(x, mkt):
    """Money around each doubling (log, 0 when the boom is first seen), 24 months before to 24 after; and if it crashed."""
    out = []
    for i in range(len(x)):
        level = np.concatenate([[0], np.cumsum(np.nan_to_num(x[i]) + mkt)])
        for row in g.booms(x[i:i + 1], mkt)[0][1.0]:
            t = int(row[8])
            out.append((bool(row[0]), level[t - g.M: t + g.M + 1] - level[t]))
    return out


def rises(x, mkt):
    """Average change of a share after it rose by 0.5 or more (log) in two years: {market then: path of 25 months}, moments."""
    c = np.concatenate([np.zeros((len(x), 1)), np.cumsum(np.nan_to_num(x), axis=1)], axis=1)
    gaps = np.concatenate([np.zeros((len(x), 1)), np.cumsum(~np.isfinite(x), axis=1)], axis=1)
    total = np.concatenate([[0], np.cumsum(mkt)])
    t = np.arange(g.M, x.shape[1] - g.M + 1)
    ok = (gaps[:, t + g.M] == gaps[:, t - g.M]) & (c[:, t] - c[:, t - g.M] >= 0.5)
    then = total[t] - total[t - g.M]
    path = np.stack([c[:, t + h] - c[:, t] for h in range(g.M + 1)], axis=-1)
    return {n: (path[ok & when].mean(0), int((ok & when).sum()), int((ok & when).any(1).sum()))
            for n, when in (("rose", then >= 0.3), ("fell", then < 0))}


def percent(v):
    return r(100 * (np.exp(v) - 1), 1)


def bars(id_, title, rows, **more):
    return {"id": id_, "type": "bars", "max": 100, "suffix": "%", "digits": 0, "title": title,
            "value_label": "crash within two years", "label_width": 250, **more,
            "rows": [{"label": n, "value": round(100 * float(v), 1), "tone": t} for n, v, t in rows]}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--blog", type=pathlib.Path)
    a = p.parse_args()
    with ProcessPoolExecutor(6) as pool:
        got = list(pool.map(one, [(None, 0)] + [(n, k) for n in TRIES + TWINS for k in range(6)]))
    _, target, seen, real_paths = got[0]
    by = {n: [q for q in got if q[0] == n] for n in TRIES + TWINS}
    real, sims = g.summary([seen]), {n: g.summary([q[2] for q in v]) for n, v in by.items()}
    figures = [bars("econostockes-booms", "industries that crash within two years", [
        ("Any two years", real["any"], "mint"), ("After growing 50%", real["crash50"], "alarm"),
        ("After doubling", real["crash100"], "alarm"), ("After growing 150%", real["crash150"], "alarm")],
        row_header="Industry", default_index=2, label_width=180)]
    figures.append(bars("econostockes-tries", "booms that crash, among companies that doubled", [
        ("Real industries", real["crash100"], "mint"),
        *((n, sims[k]["crash100"], "signal") for n, k in zip((
            "1. News that lasts", "2. Shared news and storms", "3. A crowd that follows",
            "4. Fear after a boom", "5. The whole gain counts"), TRIES, strict=True))],
        row_header="Version", max=70, default_index=5, gap_after=[0], label_width=210))

    m = np.arange(-g.M, g.M + 1)
    lines = {}
    for name, rows in (("real", real_paths), ("mine", [q for e in by["fluid5"] for q in e[3]])):
        for crashed in (True, False):
            some = np.array([v for c, v in rows if c == crashed])
            lines[name, crashed] = percent(np.median(some, axis=0))
            print("paths", name, "crashed" if crashed else "did not", len(some), lines[name, crashed][::12])
    figures.append({
        "id": "econostockes-paths", "type": "curves", "x": m.tolist(), "x_ticks": [-24, -12, 0, 12, 24],
        "x_label": "months before and after the boom is seen", "x_header": "Month", "stop_prefix": "Month ",
        "stops": list(range(0, 49, 3)), "default_index": 16, "y_label": "money in the company, change", "suffix": "%",
        "digits": 0, "y_domain": [-65, 65], "y_ticks": [-50, 0, 50], "mark": {"x": 0, "label": "it has doubled"},
        "series": [{"label": "real, no crash", "tone": "paper2", "values": lines["real", False]},
                   {"label": "mine, no crash", "tone": "paper2", "dashed": True, "values": lines["mine", False]},
                   {"label": "real, crash", "tone": "alarm", "values": lines["real", True], "label_dy": 7},
                   {"label": "mine, crash", "tone": "alarm", "dashed": True, "values": lines["mine", True], "label_dy": -8}]})

    after = rises(*g.real())
    print("rises: moments, industries", {k: v[1:] for k, v in after.items()})
    figures.append({
        "id": "econostockes-whole", "type": "curves", "x": list(range(g.M + 1)), "x_ticks": [0, 6, 12, 18, 24],
        "x_label": "months after the rise", "x_header": "Month", "stop_prefix": "Month ",
        "stops": list(range(0, 25, 2)), "default_index": 12, "y_label": "its share of the market, change", "suffix": "%",
        "digits": 0, "y_domain": [-30, 12], "y_ticks": [-30, -20, -10, 0, 10],
        "series": [{"label": "the market was falling", "tone": "paper2", "values": percent(after["fell"][0])},
                   {"label": "the market was soaring", "tone": "alarm", "values": percent(after["rose"][0])}]})

    far = {n: g.distance(g.average([q[1] for q in v]), target, g.ALL) for n, v in by.items()}
    closer = [sum(g.distance(f[1], target, g.ALL) < g.distance(n[1], target, g.ALL) for f, n in zip(by[u], by[w], strict=True))
              for u, w in zip(TRIES, TWINS, strict=True)]
    print("closer with the fluid, of six economies", closer)
    figures.append({
        "id": "econostockes-worth", "type": "curves", "x": [1, 2, 3, 4, 5], "x_ticks": [1, 2, 3, 4, 5],
        "x_label": "version of the model", "x_header": "Version", "stop_prefix": "Version ", "default_index": 4,
        "y_label": "distance from real months (lower is better)", "digits": 1, "y_domain": [0, 60],
        "y_ticks": [0, 20, 40, 60],
        "series": [{"label": "without the fluid", "tone": "muted", "points": True, "values": r([far[n] for n in TWINS], 1), "label_dy": 8},
                   {"label": "with the fluid", "tone": "signal", "points": True, "values": r([far[n] for n in TRIES], 1), "label_dy": -8}]})
    for f in figures:
        print(f["id"], f.get("rows") or {q["label"]: (q["values"][0], q["values"][-1]) for q in f["series"]})
    print(figures[-1]["series"])
    if a.blog:
        for f in figures:
            body = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in f.items())
            (a.blog / "_data/figures" / f"{f['id']}.yml").write_text(body + "\n")


if __name__ == "__main__":
    main()

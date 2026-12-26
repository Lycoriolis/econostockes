"""Do the model's booms and crashes look like real ones?
Rules and sources: docs/real-life-booms.md, written before the runs.

`choose` reads seeds 30 and 31, sets each setting's clock and picks one; `test` scores it, and its twin
without hype, on seeds 32 to 36.

Usage: uv run python -m experiments.fluid.booms <choose|test> [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

START, MONTHS, ANY, FEWEST = 20.0, 24, 0.14, 20
CLOCKS = [2.4, *np.arange(3.0, 61.0)]
REAL = {"crash50": (0.19, 0.2), "crash100": (0.54, 0.2), "crash150": (0.81, 0.2), "survivors": (0.48, 0.3),
        "average": (0.0, 0.2), "peak_month": (5.8, 3.0), "peak_gain": (0.29, 0.15), "sudden": (0.82, 0.2)}


def monthly(money, dt, two_years):
    """Money once a month, when two years last `two_years` units of the model's time. 0 = no company."""
    at = np.round(np.arange(START, money.shape[1] * dt, two_years / MONTHS) / dt).astype(int)
    return money[:, at[at < money.shape[1]]].astype(float)


def futures(m):
    """What follows each month t: worst fall from a high, and the paths. Shape (points, months)."""
    n = m.shape[1] - MONTHS
    paths = np.stack([m[:, k:k + n] for k in range(MONTHS + 1)], axis=-1)
    dead = np.minimum.accumulate(paths, axis=-1) <= 0
    for k in range(1, MONTHS + 1):
        paths[..., k] = np.where(dead[..., k], paths[..., k - 1], paths[..., k])
    alive = paths[..., 0] > 0
    fall = paths / np.where(alive[..., None], np.maximum.accumulate(paths, axis=-1), 1) - 1
    return paths, fall, dead[..., -1], alive


def any_crash(series):
    hit = [((fall.min(-1) <= -0.4) | dead)[alive] for _, fall, dead, alive in map(futures, series)]
    return float(np.concatenate(hit).mean())


def booms(m, size):
    """Every boom of at least `size`: (crashed, change after two years, month of high, gain, sudden)."""
    paths, fall, dead, _ = futures(m)
    out = []
    for i in range(m.shape[0]):
        t = MONTHS
        while t < paths.shape[1]:
            past = m[i, t - MONTHS:t + 1]
            if past.min() <= 0 or past[-1] < (1 + size) * past[0]:
                t += 1
                continue
            p, low = paths[i, t], int(fall[i, t].argmin())
            high = int(p[:low + 1].argmax())
            steps = p[high + 1:low + 1] / p[high:low]
            crashed = fall[i, t, low] <= -0.4 or dead[i, t]
            out.append((crashed, p[-1] / p[0] - 1, high, p[high] / p[0] - 1, bool((steps <= 0.8).any())))
            t += MONTHS
    return out


def score(series):
    """The study's numbers, for a list of monthly tables."""
    seen = {x: np.array([b for m in series for b in booms(m, x)], float).reshape(-1, 5) for x in (0.5, 1, 1.5)}
    all_, mean = seen[1], lambda v: float(v.mean()) if len(v) else float("nan")
    crashed = all_[all_[:, 0] == 1]
    out = {f"crash{round(100 * x)}": mean(v[:, 0]) for x, v in seen.items()}
    out |= {"survivors": mean(all_[all_[:, 0] == 0][:, 1]), "average": mean(all_[:, 1]),
            "peak_month": mean(crashed[:, 2]), "peak_gain": mean(crashed[:, 3]), "sudden": mean(crashed[:, 4]),
            "booms": [len(seen[x]) for x in (0.5, 1, 1.5)], "any": any_crash(series)}
    return out


def verdict(s):
    enough = s["booms"][1] >= FEWEST
    b = {"B1": 0.4 <= s["crash100"] <= 0.7,
         "B2": 0.14 <= s["crash50"] <= 0.45 and 0.6 <= s["crash150"] <= 0.9
         and s["crash50"] < s["crash100"] < s["crash150"],
         "B3": s["survivors"] >= 0.2, "B4": abs(s["average"]) <= 0.2,
         "B5": 2.5 <= s["peak_month"] <= 9 and 0.15 <= s["peak_gain"] <= 0.45, "B6": s["sudden"] >= 0.6}
    return {k: bool(v and enough) for k, v in b.items()}


def distance(s):
    return sum(min(abs(s[k] - real) / scale, 3) if s[k] == s[k] else 3 for k, (real, scale) in REAL.items())


def clock(runs, dt):
    """The length of two years at which 14% of all moments are followed by a crash."""
    rates = [any_crash([monthly(m, dt, w) for m in runs]) for w in CLOCKS]
    best = int(np.argmin(np.abs(np.array(rates) - ANY)))
    return float(CLOCKS[best]), rates[best]


def load(d, seeds):
    out = {}
    for s in seeds:
        for r in json.loads((d / f"booms_{s}.json").read_text()):
            out.setdefault((float(r["credit"]), float(r["hype"])), []).append(np.array(r["money"]))
            dt = r["dt"]
    return out, dt


def show(name, s):
    print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()}, verdict(s))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["choose", "test"])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    file = a.dir / "booms_chosen.json"
    runs, dt = load(a.dir, (30, 31) if a.step == "choose" else range(32, 37))
    if a.step == "choose":
        clocks, rank = {}, []
        for key, r in sorted(runs.items()):
            w, rate = clock(r, dt)
            clocks[key] = w
            s = score([monthly(m, dt, w) for m in r])
            ok = 0.1 <= rate <= 0.18
            show(f"credit {key[0]} hype {key[1]} two years = {w} clock {'ok' if ok else 'FAILS'}", s)
            if key[1] > 0:
                rank.append((-ok, -sum(verdict(s).values()), distance(s), key))
        credit, hype = min(rank)[3]
        chosen = {"credit": credit, "hype": hype, "clock": clocks[credit, hype], "twin_clock": clocks[credit, 0.0],
                  "clock_ok": bool(-min(rank)[0])}
        print("chosen", chosen)
        file.write_text(json.dumps(chosen))
        return
    c = json.loads(file.read_text())
    out = {"chosen": c}
    for name, hype, w in (("fire", c["hype"], c["clock"]), ("twin", 0.0, c["twin_clock"])):
        s = score([monthly(m, dt, w) for m in runs[c["credit"], hype]])
        show(name, s)
        out[name] = s | {"targets": verdict(s), "distance": distance(s)}
    fire, twin = (out[k]["targets"] for k in ("fire", "twin"))
    out["fire_stays"] = bool(c["clock_ok"] and sum(fire.values()) >= 5 and fire["B1"] and fire["B2"]
                             and sum(fire.values()) > sum(twin.values()))
    print("fire stays:", out["fire_stays"])
    (a.dir / "booms_tested.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

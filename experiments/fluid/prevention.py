"""Does calling credit back when hype builds prevent fires, better than just having less credit?
Rules: docs/company-reactions-design.md, "Preventing fires", written before the runs.

`choose` reads seeds 0 and 1 and prints the number of the chosen setting; `test` judges it on seeds
10 to 14.

Usage: uv run python -m experiments.fluid.prevention <choose|test> [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

FIRST, AHEAD = 40, 4  # t = 20; 2 time units
KEYS = ["on_fire", "delivered", "misplaced", "failures"]
SETTINGS = [(0.1, 1.0), (0.2, 1.0), (0.4, 1.0), (0.1, 0.25), (0.2, 0.25), (0.4, 0.25)]


def measure(run):
    n = run["firms"]
    t = {k: np.array(v).reshape(-1, n) for k, v in run["table"].items()}
    alive, jump = t["alive"] > 0, np.diff(t["depth"], axis=0, prepend=t["depth"][:1])
    ks, i = np.nonzero((jump > 0.3) & alive)
    ok = (ks >= FIRST) & (ks < len(jump) - AHEAD)
    ks, i = ks[ok], i[ok]
    ok = alive[ks - 1, i] & (t["temp"][ks - 1, i] < 1.3)
    ks, i = ks[ok], i[ok]
    before = t["money"][ks - 1, i]
    should = t["gap"][ks, i] + t["money"][ks, i]
    gain = np.where(alive[ks + AHEAD, i], t["money"][ks + AHEAD, i], 0.0) - before
    return {"credit_present": float(np.mean(run["credit_present"][FIRST:])),
            "on_fire": float(np.mean(run["on_fire"][FIRST:]) / n),
            "delivered": float(np.mean(np.minimum(gain, np.maximum(should - before, 0)))),
            "misplaced": float(np.mean(run["misplaced"][FIRST:])),
            "failures": sum(e[0] > 20 for e in run["failures"])}


def compare(d, seed, extra_less=False):
    """{(credit, setting): (prevention, fair opponent, no prevention, clamped)} for one seed."""
    less_runs = json.loads((d / f"less_{seed}.json").read_text())
    if extra_less:
        high = d / f"audit_less_high_{seed}.json"
        if high.exists():
            less_runs = less_runs + json.loads(high.read_text())
    less = {r["credit"]: measure(r) for r in less_runs}
    line = sorted(less.values(), key=lambda m: m["credit_present"])
    x = [m["credit_present"] for m in line]
    out = {}
    for r in json.loads((d / f"prevent_{seed}.json").read_text()):
        m = measure(r)
        clamped = m["credit_present"] > max(x) or m["credit_present"] < min(x)
        fair = {k: float(np.interp(m["credit_present"], x, [v[k] for v in line])) for k in KEYS}
        out[r["credit"], SETTINGS.index((r["warn_hype"], r["warn_time"]))] = (
            m, fair, less[r["credit"]], clamped
        )
    return out


def mean(rows):
    return {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["choose", "test", "audit"])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    seeds = range(2) if a.step == "choose" else range(10, 15)
    runs = [compare(a.dir, s, extra_less=(a.step == "audit")) for s in seeds]
    show = lambda m: " ".join(f"{k} {v:.4f}" for k, v in m.items())  # noqa: E731
    if a.step == "choose":
        best = []
        for k in range(len(SETTINGS)):
            got, fair = (mean([r[c, k][j] for r in runs for c in (2, 4)]) for j in (0, 1))
            fine = got["delivered"] >= fair["delivered"] and got["misplaced"] <= fair["misplaced"]
            best.append((not fine, got["on_fire"] if fine else -got["delivered"], k))
            print(k, SETTINGS[k], "fine" if fine else "no", "|", show(got), "| fair:", show(fair))
        (a.dir / "prevention_chosen.txt").write_text(str(min(best)[2]))
        print("chosen", min(best)[2])
        return
    out = {}
    for c in (2, 4):
        rows = [v for r in runs for (cc, _), v in r.items() if cc == c]
        got, fair, none = (mean([r[j] for r in rows]) for j in range(3))
        clamped_seeds = sum(bool(r[3]) for r in rows)
        gap = {k: np.array([r[0][k] - r[1][k] for r in rows]) for k in KEYS}
        out[c] = {"prevention": got, "less_credit": fair, "no_prevention": none,
                  "clamped_seeds": clamped_seeds,
                  "prevention_minus_less_credit": {
                      k: [round(float(v.mean()), 4), round(float(v.std(ddof=1) / len(v) ** 0.5), 4)]
                      for k, v in gap.items()},
                  "halves_fire": got["on_fire"] <= 0.5 * fair["on_fire"],
                  "delivers_no_less": got["delivered"] >= fair["delivered"],
                  "misplaces_no_more": got["misplaced"] <= fair["misplaced"]}
        print("credit", c, *(f"{k}: {show(v) if 'credit_present' in v or k == 'less_credit' else v}"
                             if isinstance(v, dict) else f"{k}: {v}" for k, v in out[c].items()),
              sep="\n  ")
    target = "prevention_audit.json" if a.step == "audit" else "prevention_tested.json"
    (a.dir / target).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

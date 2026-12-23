"""Looks for a sign that a company is about to catch fire (docs/company-reactions-design.md,
"Looking for the warning sign", where the rules were written before the runs).

`choose` uses seeds 0 to 4 and saves the chosen signs. `test` applies them, unchanged, to seeds 5 to 9,
and refuses to run twice.

Usage: uv run python -m experiments.fluid.warning_sign <choose|test> [--dir results/fluid/react]
"""
import argparse
import json
import pathlib

import numpy as np

START, EVERY, AHEAD, BACK = 20.0, 2.0, (2.0, 5.0), 2.0
NAMES = ["money", "credit", "temp", "hype", "depth", "nearby", "gap", "money_change", "credit_change"]
CREDITS = [1, 2, 4, 8]


def readings(run):
    """One row per company not on fire, every 2 time units: readings, and whether it burns soon."""
    n, dt = run["firms"], run["dt"]
    tab = {k: np.array(v).reshape(-1, n) for k, v in run["table"].items()}
    fires = np.array(run["fires"], float).reshape(-1, 4)
    back = round(BACK / dt)
    X, y, when = [], [], []
    for k in range(round(START / dt), len(tab["temp"]) - round(AHEAD[1] / dt), round(EVERY / dt)):
        now = (k + 1) * dt
        soon = np.zeros(n, bool)
        soon[fires[(fires[:, 0] > now + AHEAD[0]) & (fires[:, 0] <= now + AHEAD[1]), 1].astype(int)] = 1
        ok = (tab["alive"][k] > 0) & (tab["alive"][k - back] > 0) & (tab["temp"][k] < 1.3)
        cols = [tab[c][k] for c in NAMES[:7]]
        cols += [tab[c][k] - tab[c][k - back] for c in ("money", "credit")]
        X.append(np.array(cols).T[ok])
        y.append(soon[ok])
        when.append(np.full(ok.sum(), now))
    return np.concatenate(X), np.concatenate(y), np.concatenate(when)


def auc(score, y):
    _, where, count = np.unique(score, return_inverse=True, return_counts=True)
    rank = (np.cumsum(count) - (count - 1) / 2)[where]
    a, b = y.sum(), (~y).sum()
    return float((rank[y].sum() - a * (a + 1) / 2) / a / b)


def caught(score, y, when, share=0.1):
    """Share of coming fires among the `share` of companies with the highest score at each moment."""
    hit = 0
    for t in np.unique(when):
        i = np.nonzero(when == t)[0]
        top = i[np.argsort(-score[i], kind="stable")[: max(1, round(share * len(i)))]]
        hit += y[top].sum()
    return float(hit / y.sum())


def fit(X, y):
    """Logistic regression by Newton's method, with a small ridge."""
    Z = np.c_[np.ones(len(X)), X]
    w = np.zeros(Z.shape[1])
    ridge = np.diag([0.0] + [1.0] * X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-Z @ w))
        w += np.linalg.solve((Z * (p * (1 - p))[:, None]).T @ Z + ridge, Z.T @ (y - p) - ridge @ w)
    return w


def load(d, seeds):
    """{credit: [one (X, y, when) per seed]}"""
    out = {c: [] for c in CREDITS}
    for s in seeds:
        for r in json.loads((d / f"warn_{s}.json").read_text()):
            out[int(r["credit"])].append(readings(r))
    return out


def judge(data, score):
    """Mean over economies, with its standard error, at each credit level."""
    rows = {}
    for c, runs in data.items():
        a = [auc(score(X), y) for X, y, _ in runs]
        k = [caught(score(X), y, w) for X, y, w in runs]
        se = lambda v: float(np.std(v, ddof=1) / len(v) ** 0.5)  # noqa: E731
        rows[c] = {"auc": round(float(np.mean(a)), 3), "auc_se": round(se(a), 3),
                   "caught_in_top_tenth": round(float(np.mean(k)), 3), "caught_se": round(se(k), 3),
                   "burn_soon": round(float(np.mean([y.mean() for _, y, _ in runs])), 3)}
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["choose", "test"])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    chosen, tested = a.dir / "warning_chosen.json", a.dir / "warning_tested.json"
    if a.step == "choose":
        assert not tested.exists(), "already tested: choosing again would use the answer"
        data = load(a.dir, range(5))
        single = {n: judge(data, lambda X, j=j: X[:, j]) for j, n in enumerate(NAMES)}
        # The best single reading is the one whose worst credit level is best, in either direction.
        worst = {(n, s): min(s * (v["auc"] - 0.5) for v in r.values())
                 for n, r in single.items() for s in (1, -1)}
        name, sign = max(worst, key=worst.get)
        X = np.concatenate([x for runs in data.values() for x, _, _ in runs])
        y = np.concatenate([v for runs in data.values() for _, v, _ in runs])
        mu, sd = X.mean(0), X.std(0)
        w = fit((X - mu) / sd, y)
        out = {"single": name, "sign": sign, "mean": mu.tolist(), "sd": sd.tolist(), "w": w.tolist()}
        chosen.write_text(json.dumps(out, indent=1))
        for n, r in single.items():
            print(f"{n:14}", *(f"{v['auc']:.3f}" for v in r.values()))
        print("chosen:", name, sign, dict(zip(NAMES, np.round(w[1:], 2), strict=True)))
    else:
        assert not tested.exists(), "the test may only be run once"
        out, data = json.loads(chosen.read_text()), load(a.dir, range(5, 10))
    j, w = NAMES.index(out["single"]), np.array(out["w"])
    mu, sd = np.array(out["mean"]), np.array(out["sd"])
    res = {out["single"]: judge(data, lambda X: out["sign"] * X[:, j]),
           "combined": judge(data, lambda X: ((X - mu) / sd) @ w[1:])}
    if a.step == "test":
        tested.write_text(json.dumps(res, indent=1))
    for n, r in res.items():
        print(n, *(f"credit {c}: {v}" for c, v in r.items()), sep="\n  ")


if __name__ == "__main__":
    main()

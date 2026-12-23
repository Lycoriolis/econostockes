"""Design sketch: can a company overheat when credit does nothing except help money move?

Credit makes no heat and is never counted as capital: it only divides the time money takes to move.
Hype is made by money rushing in, fades by itself, and burns faster when the company is hot.
At t = 50 the company gets good news (its dip deepens) and money comes. One company, no space,
nothing fitted. See docs/company-reactions-design.md.

Usage: uv run python -m experiments.fluid.oil_only_sketch [--out results/fluid/oil_only.json]
"""
import argparse
import json
import pathlib

import numpy as np

P = {"depth": 1.0, "money_rate": 0.25, "fade_time": 2.0, "burn": 0.05, "heat": 4.0, "E": 12.0,
     "cooling_time": 1.0, "news_at": 50.0}


def run(credit, hype_per_money=1.0, news=0.5, end=150.0, dt=0.005, fear_time=None, **changes):
    """Rows of (money, temperature, hype) every 0.1.

    fear_time: lenders pull the credit out above T = 1.5 and bring it back over this long.
    """
    p = {**P, **changes}
    credit, hype_per_money, news = np.broadcast_arrays(*(np.asarray(v, float) for v in
                                                         (credit, hype_per_money, news)))
    m = np.full(credit.shape, np.exp(p["depth"]))
    T, h, rows = np.ones(credit.shape), np.zeros(credit.shape), []
    trust = np.ones(credit.shape)
    for i in range(int(end / dt) + 1):
        if i % round(0.1 / dt) == 0:
            rows.append((m, T, h))
        depth = p["depth"] + news * (i * dt >= p["news_at"])
        burnt = p["burn"] * h * np.exp(np.minimum(p["E"] * (1 - 1 / T), 12))
        dm = p["money_rate"] * (1 + credit * trust) * (np.exp(depth / T) / T - m)
        dT = p["heat"] * burnt - (T - 1) / p["cooling_time"]
        dh = hype_per_money * np.maximum(dm, 0) - h / p["fade_time"] - burnt
        if fear_time:
            trust = np.where(T > 1.5, 0.0, trust + dt * (1 - trust) / fear_time)
        m, T, h = m + dt * dm, T + dt * dT, np.maximum(h + dt * dh, 0)
    return np.array(rows)


def fires(x):
    T = x[:, 1]
    return ((T[1:] > 1.5) & (T[:-1] <= 1.5)).sum(0)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default="results/fluid/oil_only.json")
    a = p.parse_args()
    credit = np.array([0, 0.5, 1, 2, 4, 8, 16])
    hype = np.array([0.25, 0.5, 1, 2, 4])
    news = np.array([0.1, 0.25, 0.5, 1.0])
    out = {"settings": P, "credit": credit.tolist(), "hype_per_money": hype.tolist(),
           "news": news.tolist()}
    for name, x in (("by_hype", run(credit[None], hype[:, None])),
                    ("by_news", run(credit[None], 1.0, news[:, None])),
                    ("by_hype_half_step", run(credit[None], hype[:, None], dt=0.0025))):
        out[name] = {"fires": fires(x).tolist(), "peak_T": x[:, 1].max(0).round(2).tolist(),
                     "least_money_after": x[500:, 0].min(0).round(2).tolist(),
                     "still_cycling": (x[-300:, 1].max(0) > 1.5).tolist()}
    out["freeze"] = {}
    for fear in (None, 0.5, 5.0, 20.0):
        x = run(credit[3:6], fear_time=fear)
        low = 500 + x[500:, 0].argmin(0)
        back = [int(np.argmax(x[i:, 0, j] >= 0.9 * np.exp(1.5))) for j, i in enumerate(low)]
        out["freeze"][str(fear)] = {"credit": credit[3:6].tolist(), "fires": fires(x).tolist(),
                                    "peak_T": x[:, 1].max(0).round(2).tolist(),
                                    "least_money": x[500:, 0].min(0).round(2).tolist(),
                                    "time_to_recover": [round(0.1 * b, 1) for b in back]}
    y = run(np.array([1.0, 4.0]))[450:701]
    out["example"] = {"credit": [1.0, 4.0], "news_at": 5.0, "step": 0.1,
                      "T": y[:, 1].T.round(2).tolist(), "money": y[:, 0].T.round(2).tolist()}
    pathlib.Path(a.out).write_text(json.dumps(out))
    for k, v in out.items():
        if k == "example":
            continue
        print(k, *(v.items() if isinstance(v, dict) else [v]), sep="\n   ")


if __name__ == "__main__":
    main()

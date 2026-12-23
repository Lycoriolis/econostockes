"""Design sketch: which Navier-Stokes reactions can overheat a company by themselves?

One well-mixed company, no space, nothing fitted. Outside, capital = 1 and temperature = 1.
A fluid at temperature T rests in a dip of depth D with capital exp(D/T)/T, and capital moves
towards that level at rate 0.5 (1 + credit). One reaction is switched on at a time.
This only screens ideas for docs/company-reactions-design.md; it is not the 2D simulator.

Usage: uv run python -m experiments.fluid.reaction_sketch [--out results/fluid/reactions.json]
"""
import argparse
import json
import pathlib

import numpy as np

SETTINGS = {"depth": 1.0, "cooling_time": 1.0, "rate": 0.5, "burn": 0.02, "heat": 4.0, "E": 12.0}
KINDS = ("none", "compression", "friction", "crowding", "self_feeding", "fuel")


def run(kind, credit=3.0, fuel_rate=0.08, strength=1.0, E=None, fear=0.0, spread=0.0, end=200.0,
        dt=0.004):
    """Capital, temperature and fuel over time; every argument may be an array.

    With `spread` > 0 the last axis is two companies that exchange heat at that rate.
    """
    s = SETTINGS
    E = s["E"] if E is None else E
    credit, fuel_rate, strength, E, fear = np.broadcast_arrays(
        *[np.asarray(v, float) for v in (credit, fuel_rate, strength, E, fear)])
    m, T, F = np.ones(credit.shape), np.ones(credit.shape), np.zeros(credit.shape)
    rows = []
    for i in range(int(end / dt) + 1):
        if i % 50 == 0:
            rows.append((m, T, F))
        goal = np.exp(s["depth"] / T) / T
        dm = s["rate"] * (1 + credit) / (1 + fear * np.maximum(T - 1, 0) ** 2) * (goal - m)
        spark = np.exp(np.minimum(E * (1 - 1 / T), 12))
        burnt = np.zeros_like(m)
        if kind == "compression":
            q = 0.4 * T * dm / m
        elif kind == "friction":
            q = strength * (dm / m) ** 2 / (1 + credit)
        elif kind == "crowding":
            q = strength * np.maximum(m - 1.5, 0)
        elif kind == "self_feeding":
            q = 0.05 * strength * m * spark
        elif kind == "fuel":
            burnt = s["burn"] * F * spark
            q = s["heat"] * burnt
        else:
            q = 0.0
        dT = q - (T - 1) / s["cooling_time"]
        if spread:
            dT = dT + spread * (T[..., ::-1] - T)
        m, T = m + dt * dm, T + dt * dT
        if kind == "fuel":
            F = np.maximum(F + dt * (fuel_rate * m - burnt), 0)
    return np.array(rows)


def fires(T):
    return ((T[1:] > 1.5) & (T[:-1] <= 1.5)).sum(0)


def state(rows):
    late = rows[len(rows) // 2:, 1]
    return np.where(fires(late) > 1, "boom and bust", np.where(late[-1] > 1.5, "stays hot", "calm"))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default="results/fluid/reactions.json")
    a = p.parse_args()
    out = {"settings": SETTINGS, "alone": {}}
    for kind in KINDS:
        x = run(kind)
        out["alone"][kind] = {"state": str(state(x)), "peak_T": round(float(x[:, 1].max()), 2),
                              "end_T": round(float(x[-1, 1]), 2),
                              "end_capital": round(float(x[-1, 0]), 2)}
    rates = np.array([0.005, 0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64])
    coarse, fine = run("fuel", fuel_rate=rates), run("fuel", fuel_rate=rates, dt=0.002)
    out["fuel_rate"] = {"rate": rates.tolist(), "state": state(coarse).tolist(),
                        "fires": fires(coarse[:, 1]).tolist(),
                        "peak_T": coarse[:, 1].max(0).round(2).tolist(),
                        "same_at_half_step": bool((fires(fine[:, 1]) == fires(coarse[:, 1])).all())}
    Es = np.array([0, 2, 4, 6, 8, 10, 12, 16.0])
    grid = state(run("fuel", E=Es[:, None], fuel_rate=rates[None]))
    out["self_feeding_needed"] = {str(e): bool((g == "boom and bust").any()) for e, g in zip(Es, grid)}
    credit = np.array([0, 1, 2, 4, 8, 16, 32.0])
    x = run("fuel", credit=credit, fuel_rate=0.01 * credit)
    out["credit_leaves_fuel"] = dict(zip(map(str, credit), state(x).tolist()))
    fear = np.array([0, 1, 5, 20.0])
    x = run("fuel", fear=fear)[500:]
    out["fear"] = {"fear": fear.tolist(), "peak_T": x[:, 1].max(0).round(2).tolist(),
                   "least_capital": x[:, 0].min(0).round(2).tolist()}
    out["neighbour"] = {}
    for spread in (0.05, 0.2, 0.5):
        pair = run("fuel", fuel_rate=np.array([0.08, 0.01]), spread=spread)
        out["neighbour"][str(spread)] = {"fires": fires(pair[:, 1]).tolist(),
                                         "peak_T": pair[:, 1].max(0).round(2).tolist()}
    x = run("fuel", fuel_rate=np.array([0.02, 0.08, 0.64]), end=60.0)
    out["example"] = {"dt": 0.2, "rates": [0.02, 0.08, 0.64], "T": x[:, 1].round(3).T.tolist(),
                      "capital": x[:, 0].round(3).T.tolist(), "fuel": x[:, 2].round(3).T.tolist()}
    pathlib.Path(a.out).write_text(json.dumps(out))
    print(json.dumps({k: v for k, v in out.items() if k != "example"}, indent=1))


if __name__ == "__main__":
    main()

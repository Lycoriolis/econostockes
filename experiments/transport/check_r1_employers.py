"""Why the employers pattern fails R1 in stage 4c (results 16, section 2): a check of the
integer-goods channel.

With both routes closed (s 0, `mobility` 0) money and residents hold R1, but more productive
markets hold more owners of a firm. The candidate mechanism: `market.clear_market` splits a
market's spending among its owners in proportion to the whole units each has on sale
(src/econostockes/market.py:24), and production floors A_i times an activation's output to whole
units, carrying the fraction in `firm_carry` and dropping it when the firm ends. At A_i < 1 a
small or new firm more often has a month with no units and so no revenue, while it still pays
wages; it ends more often, and its share of the market's spending goes to the larger firms of
the same market. Fewer owners, the same money.

The check reruns returns rows of `experiments/transport_c.py` through its own `Task`, `_Run` and
`_returns_run`, with the same seeds (seed 0, the stored seed indices), changing only the dial:

- `sign` multiplies delta: +1 as run, -1 the wave reversed, 0 a flat dial of ones (the integer
  path, no flooring at all);
- `scale` multiplies the whole dial: at 100 every activation makes about 100 units, so flooring
  is negligible while the shares within a market are unchanged.

Arms (row, sign, scale, seed indices):

    closed  +1    1   0-2   as run; the per-seed sizes must equal results/transport_c.json
    closed  -1    1   0-2   the wave reversed: the employers pattern should change sign
    closed  +1  100   0-5   flooring removed
    closed  -1  100   0-2   flooring removed, wave reversed
    closed   0    1   0-5   flat dial: the null spread of the employers size
    default +1    1   0-5   as run (s 0.5, `mobility` 0.05)
    default +1  100   0-5   flooring removed: how much of x goes through this channel

Per run, read-only instrumentation that draws nothing: firm endings by the owner's market (a
wrapper on `Economy._end_firm`), and the share of capitalist-months with no unit sold
(`record.firm_sold == 0`), both over the steady window, as sizes along the wave.

"a ± b" below is the mean and the sample sd over seeds; se = sd / sqrt(n). The dial-driven part
of a size is, seed by seed, (size at sign +1 minus size at sign -1) / 2.

Usage: uv run python -m experiments.transport.check_r1_employers [--workers 3] [--out PATH.json]
           [--stored results/transport_c.json]
At most 3 worker processes (the cap is enforced). 33 runs of 360 months on the ring of 32 with
200 agents a market: about 25 minutes on 3 workers.
"""

import argparse
import json
import math
import pathlib
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor

if __package__ in (None, ""):          # run as a file: make the `experiments` package importable
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402

from econostockes import transport as tr  # noqa: E402
from econostockes.record import CAPITALISTS  # noqa: E402
from experiments.transport import transport_c as tc  # noqa: E402

MAX_WORKERS = 3
SEED = 0
K, LENGTH, DELTA = 32, 16, 0.2
# row name: (setting index in transport_c.RETURNS_SETTINGS, s, mobility)
ROWS = {"closed": (14, 0.0, 0.0), "default": (6, 0.5, 0.05)}
ARMS = [("closed", 1, 1, range(3)), ("closed", -1, 1, range(3)),
        ("closed", 1, 100, range(6)), ("closed", -1, 100, range(3)),
        ("closed", 0, 1, range(6)),
        ("default", 1, 1, range(6)), ("default", 1, 100, range(6))]
SIZES = ("money", "employers", "residents", "profit_per_capitalist")


def _one(row: str, sign: int, scale: float, j: int) -> dict:
    """One run of `row` with the dial scale * (1 + sign * delta cos(2 pi i / L))."""
    index, s, mobility = ROWS[row]
    assert tc.RETURNS_SETTINGS[index] == (DELTA, LENGTH, s, mobility)
    months, window = tc.RETURNS_MONTHS, tc.RETURNS_WINDOW
    task = tc.Task("returns", index, j, SEED, "ring", K, 0, tc.AGENTS_PER_MARKET, s,
                   tc.BURN_IN_MONTHS, months, mobility=mobility, delta=DELTA, length=LENGTH,
                   steady_from=months - window + 1, record_spenders=True)
    original = tc._dial
    tc._dial = lambda d, length, k: scale * original(sign * d, length, k)
    try:
        run = tc._Run(task)
        eco = run.economy
        endings = np.zeros(K)
        zero, capitalist_months = np.zeros(K), np.zeros(K)
        state = {"month": min(run.months) - 1}
        end_firm = eco._end_firm

        def counted_end(head, *args, **kwargs):
            if state["month"] >= task.steady_from:
                endings[eco.home[head]] += 1
            return end_firm(head, *args, **kwargs)

        eco._end_firm = counted_end
        step = run.step

        def counted_step():
            state["month"] += 1
            record = step()
            if state["month"] >= task.steady_from:
                cap = record.agent_class == CAPITALISTS
                np.add.at(capitalist_months, record.agent_home[cap], 1)
                np.add.at(zero, record.agent_home[cap & (record.firm_sold == 0)], 1)
            return record

        run.step = counted_step
        start = time.perf_counter()
        out = tc._returns_run(task, run)
    finally:
        tc._dial = original
    c = tr.cosine_pattern(np.arange(K), LENGTH)
    share = zero / capitalist_months
    return {"row": row, "sign": sign, "scale": scale, "seed_index": j,
            "seconds": time.perf_counter() - start,
            "sizes": {n: out["sizes"][n] for n in SIZES},
            "dropped_over_expected": out["dial"]["dropped_over_expected"],
            "zero_sale_share": float(zero.sum() / capitalist_months.sum()),
            "zero_sale_pattern": tr.pattern_size(share - share.mean(), c),
            "endings_pattern": tr.pattern_size(endings / endings.mean() - 1.0, c)}


def _f(v: float) -> str:
    """Four significant figures, as the trace prints; minus as U+2212."""
    if v == 0:
        return "0"
    digits = max(0, 3 - int(math.floor(math.log10(abs(v)))))
    return f"{v:.{digits}f}".replace("-", "−")


def _ms(values) -> str:
    values = list(values)
    if len(values) < 2:
        return f"{_f(values[0])} (n = 1)"
    sd = statistics.stdev(values)
    return f"{_f(statistics.mean(values))} ± {_f(sd)} (n = {len(values)}; se {_f(sd / math.sqrt(len(values)))})"


def _in_se(values) -> str:
    values = list(values)
    sd = statistics.stdev(values)
    return _f(statistics.mean(values) / (sd / math.sqrt(len(values)))) if sd > 0 else "undefined"


def summarise(runs: list[dict], stored: dict | None) -> list[str]:
    by = {}
    for r in runs:
        by.setdefault((r["row"], r["sign"], r["scale"]), {})[r["seed_index"]] = r
    lines = []

    def arm(row, sign, scale):
        return by[(row, sign, scale)]

    for row, sign, scale, seeds in ARMS:
        a = arm(row, sign, scale)
        js = sorted(a)
        lines.append(f"{row}, sign {sign:+d}, scale {scale:g}, seeds {js[0]}-{js[-1]}:")
        for n in SIZES:
            vals = [a[j]["sizes"][n] for j in js]
            lines.append(f"  {n}: {_ms(vals)}; by seed {', '.join(_f(v) for v in vals)}")
        for n in ("zero_sale_share", "zero_sale_pattern", "endings_pattern",
                  "dropped_over_expected"):
            vals = [a[j][n] for j in js]
            lines.append(f"  {n}: {_ms(vals)}; by seed {', '.join(_f(v) for v in vals)}")

    for scale in (1, 100):
        plus, minus = arm("closed", 1, scale), arm("closed", -1, scale)
        js = sorted(set(plus) & set(minus))
        for n in ("employers", "money"):
            half = [(plus[j]["sizes"][n] - minus[j]["sizes"][n]) / 2 for j in js]
            even = [(plus[j]["sizes"][n] + minus[j]["sizes"][n]) / 2 for j in js]
            lines.append(f"closed, scale {scale:g}, {n}: dial-driven part (+ minus −)/2 "
                         f"{_ms(half)}; sign-independent part (+ plus −)/2 {_ms(even)}")

    big = [r["sizes"]["employers"] for k in ((1, 100), (-1, 100))
           for r in arm("closed", *k).values()]
    flat = [r["sizes"]["employers"] for r in arm("closed", 0, 1).values()]
    lines.append(f"closed, scale 100, both signs, employers: {_ms(big)}, {_in_se(big)} se from 0")
    lines.append(f"closed, flat dial, employers: {_ms(flat)}, {_in_se(flat)} se from 0")

    one, hundred = arm("default", 1, 1), arm("default", 1, 100)
    js = sorted(set(one) & set(hundred))
    x1 = [one[j]["sizes"]["money"] for j in js]
    x100 = [hundred[j]["sizes"]["money"] for j in js]
    diff = [a - b for a, b in zip(x1, x100)]
    lines.append(f"default, x at scale 1: {_ms(x1)}")
    lines.append(f"default, x at scale 100: {_ms(x100)}, {_in_se(x100)} se from 0")
    lines.append(f"default, x scale 1 minus scale 100, paired: {_ms(diff)}, {_in_se(diff)} se "
                 f"from 0; as a share of x at scale 1: {_f(statistics.mean(diff) / statistics.mean(x1))}")
    e1 = [one[j]["sizes"]["employers"] for j in js]
    e100 = [hundred[j]["sizes"]["employers"] for j in js]
    lines.append(f"default, employers at scale 1: {_ms(e1)}; at scale 100: {_ms(e100)}")

    if stored is not None:
        rows = stored["returns"]["rows"]
        worst = 0.0
        for row, (index, _, _) in ROWS.items():
            a = arm(row, 1, 1)
            for j, r in a.items():
                for n in SIZES:
                    worst = max(worst, abs(r["sizes"][n] - rows[index]["sizes"][n]["by_seed"][j]))
        lines.append(f"reproduction: sign +1, scale 1 runs against the stored per-seed sizes, "
                     f"largest difference {worst:.3g}")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=MAX_WORKERS,
                        help=f"worker processes, at most {MAX_WORKERS}")
    parser.add_argument("--out", type=pathlib.Path, default=None,
                        help="write every run's numbers and the summary as JSON")
    parser.add_argument("--stored", type=pathlib.Path,
                        default=pathlib.Path("results/transport_c.json"),
                        help="the stage 4c run, to check the as-run arms reproduce it "
                             "(skipped if missing)")
    args = parser.parse_args()
    workers = max(1, min(args.workers, MAX_WORKERS))
    jobs = [(row, sign, scale, j) for row, sign, scale, seeds in ARMS for j in seeds]
    start = time.perf_counter()
    runs = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_one, *job) for job in jobs]
        for i, future in enumerate(futures, 1):
            r = future.result()
            runs.append(r)
            print(f"  [{i}/{len(jobs)}] {r['row']} sign {r['sign']:+d} scale {r['scale']:g} "
                  f"seed {r['seed_index']}: employers {_f(r['sizes']['employers'])}, "
                  f"money {_f(r['sizes']['money'])} ({r['seconds']:.1f} s)", flush=True)
    stored = json.loads(args.stored.read_text()) if args.stored.exists() else None
    lines = summarise(runs, stored)
    print("\n".join(lines))
    print(f"{len(jobs)} runs on {workers} workers, wall time {time.perf_counter() - start:.1f} s")
    if args.out is not None:
        args.out.write_text(json.dumps({"runs": runs, "summary": lines}, indent=1))


if __name__ == "__main__":
    main()

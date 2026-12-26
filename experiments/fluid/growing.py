"""Do growing companies move like real industries, and do their booms and crashes look real?
Rules and results: docs/growing-companies.md. Real data: experiments/fluid/french_data.py.

Real and simulated histories go through the same code. `swings` measures ordinary months and is used for
tuning. `booms` counts booms and crashes as in Greenwood, Shleifer and You (2016 draft) and is the test.

Usage: uv run python -m experiments.fluid.growing <market|swings|booms|real|test|later|fresh> [file ...]
"""
import json
import pathlib
import sys

import numpy as np

DATA = pathlib.Path("data/interim/french/industries.npz")
M = 24  # months in two years
SIZES = (0.5, 1.0, 1.5)
LAST = 201403  # the study's last month
# How far off counts as one point of distance, for each measure of ordinary months.
SCALE = {"swing": 0.002, "spread": 0.1, "tails": 1.0, "again1": 0.02, "size1": 0.03, "size6": 0.03,
         "size12": 0.03, "size24": 0.03, "over12": 0.04, "over24": 0.06, "over60": 0.08, "over120": 0.1,
         "low2": 0.2, "low1": 0.1, "high1": 0.1, "high2": 0.2, "follow": 0.04}
# What companies share. Added for the second version, after the first final test.
SHARED = {"kin": 0.02, "close": 0.04, "storms": 0.02, "stormy": 0.04, "tide": 0.08, "storm1": 0.08, "storm12": 0.08}
# What happens after rises and falls, and how lasting the link with the market is. Added for the third version.
TURNS = {"next12": 0.04, "next24": 0.04, "next36": 0.04, "next60": 0.05, "sway5": 0.03, "keeps5": 0.08, "keeps15": 0.08}
ALL = SCALE | SHARED | TURNS
EARLY = 522  # months before January 1970
# What follows a rise that ended before 1970. Added for the fourth version, which may learn from those booms only.
AFTER = {"fell1": 0.06, "fell2": 0.06, "fell3": 0.1, "wild0": 0.1, "wild2": 0.1, "wild3": 0.1, "flight": 0.005,
         "crash50": 0.06, "crash100": 0.11, "crash150": 0.2}
# The same for all rises up to March 2012, for the fifth version, and two more: `alone`, `bunch`.
# hot, cold: the same after a share rose by 0.5 or more while the market rose by 0.3 or more, or fell.
WHOLE = AFTER | {"alone": 0.08, "bunch": 0.25, "hot_fell": 0.08, "hot_far": 0.06, "hot_alone": 0.1, "hot_wild": 0.1,
                 "cold_fell": 0.08, "cold_far": 0.06, "cold_alone": 0.1}
RISES = {0: (-9, -0.4), 1: (0.35, 0.5), 2: (0.5, 0.7), 3: (0.7, 9)}
BINS = {"low2": (-9, -0.4), "low1": (-0.4, -0.2), "mid": (-0.2, 0.2), "high1": (0.2, 0.4), "high2": (0.4, 9)}


def real(last=LAST):
    """(log of each industry's return over the market, by month, nan where under ten firms; market log changes)."""
    d = np.load(DATA)
    s = d["months"] <= last
    mkt = np.log1p(d["market"][s])
    x = np.log1p(d["returns"][:48, s]) - mkt
    x[d["firms"][:48, s] < 10] = np.nan
    return x, mkt


def together(a, b):
    k = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[k], b[k])[0, 1])


def swings(x, mkt):
    """Ordinary months, from changes in the log of each share of the market."""
    sd = np.nanstd(x, axis=1)
    z = (x - np.nanmean(x, axis=1)[:, None]) / sd[:, None]
    c = np.where(np.isfinite(x), np.nancumsum(x, axis=1), np.nan)
    out = {"swing": float(np.median(sd)), "spread": float(np.log(np.percentile(sd, 95) / np.percentile(sd, 5))),
           "tails": float(np.median(np.nanmean(z**4, axis=1))), "again1": together(z[:, 1:], z[:, :-1])}
    size = np.abs(z)
    out |= {f"size{k}": together(size[:, k:], size[:, :-k]) for k in (1, 6, 12, 24)}
    for k in (12, 24, 60, 120):
        far = np.nanstd(c[:, k:] - c[:, :-k], axis=1)
        out[f"over{k}"] = float(np.nanmedian(far / np.sqrt(k) / sd))
    # Size of next month's change, by how far the share stands from its average over the last 48 months.
    w = np.lib.stride_tricks.sliding_window_view(c, 48, axis=1)[:, :-2]
    gap, after = c[:, 48:-1] - w.mean(-1), size[:, 49:]
    near = {k: float(after[(gap >= a) & (gap < b) & np.isfinite(after)].mean()) for k, (a, b) in BINS.items()}
    out |= {k: near[k] / near["mid"] for k in BINS if k != "mid"}
    slope = [np.polyfit(mkt[k], r[k], 1)[0] for r in x if (k := np.isfinite(r)).sum() > 60]
    return out | {"follow": float(np.std(slope))}


def shared(x, mkt, least=360, firms=48):
    """What companies have in common, with the market taken out. Only the first 48, as many as the real ones.

    kin, close: spread and 95th percentile of the correlation between two companies. storms: average
    correlation between the sizes of their months. stormy: spread of the average size of a month over all
    companies; tide: its link with the size of the market's move; storm1, storm12: with itself later."""
    z = x[:firms].copy()
    for r in z:
        k = np.isfinite(r)
        r[k] -= np.polyval(np.polyfit(mkt[k], r[k], 1), mkt[k])
    z /= np.nanstd(z, axis=1)[:, None]
    ok, size = np.isfinite(z), np.abs(z)
    pairs = [(i, j) for i in range(len(z)) for j in range(i) if (ok[i] & ok[j]).sum() >= least]
    move = np.array([together(z[i], z[j]) for i, j in pairs])
    n = ok.sum(0) >= 10
    typical = np.where(n, np.where(ok, size, 0).sum(0) / np.maximum(ok.sum(0), 1), np.nan)
    return {"kin": float(move.std()), "close": float(np.percentile(move, 95)),
            "storms": float(np.mean([together(size[i], size[j]) for i, j in pairs])),
            "stormy": float(np.nanstd(typical)), "tide": together(typical, np.abs(mkt)),
            "storm1": together(typical[1:], typical[:-1]), "storm12": together(typical[12:], typical[:-12])}


def turns(x, mkt):
    """next12 to next60: link between the change over the last h months and over the next h, for each share.
    sway5: spread of how companies follow the market, over five-year windows; keeps5, keeps15: its link with
    the same thing five and fifteen years later."""
    sd, out = np.nanstd(x, axis=1)[:, None], {}
    c = np.where(np.isfinite(x), np.nancumsum(x, axis=1), np.nan) / sd
    for h in (12, 24, 36, 60):
        out[f"next{h}"] = together(c[:, h:-h] - c[:, :-2 * h], c[:, 2 * h:] - c[:, h:-h])
    n = x.shape[1] // 60
    y, m = x[:, :60 * n].reshape(len(x), n, 60), mkt[:60 * n].reshape(n, 60)
    m = m - m.mean(1)[:, None]
    slope = (y * m).sum(-1) / (m * m).sum(-1)  # nan where a month is missing
    return out | {"sway5": float(np.nanstd(slope)), "keeps5": together(slope[:, 1:], slope[:, :-1]),
                  "keeps15": together(slope[:, 3:], slope[:, :-3])}


def after(x, mkt, until=EARLY, since=0):
    """What follows a rise of a share over two years, for rises that end in the first `until` months (before 1970), but not before
    month `since`.

    fell1 to fell3: its change over the next two years, by size of the rise. wild0 to wild3: its swings then,
    over its swings during the rise (0 is after a fall). flight: extra change in a month when the market falls
    by 5% or more, for shares up by 0.35 or more now or a year before. crash50 to crash150: as in `summary`.
    alone: doublings after which the share itself falls by 40% from a high, whatever the market does.
    hot_far: how much the later change varies. bunch: how much big rises (0.5 or more) come at the same dates: spread over dates of the part of shares
    that rose so much, over its average."""
    x, mkt = x[:, :until + M], mkt[:until + M]
    k = np.isfinite(x)
    f, zero = np.where(k, x, 0), np.zeros((len(x), 1))
    c, gaps = (np.concatenate([zero, np.cumsum(v, axis=1)], axis=1) for v in (f, ~k))
    t = np.arange(max(M, since), until + 1)
    whole, rise = gaps[:, t + M] == gaps[:, t - M], c[:, t] - c[:, t - M]
    fell = c[:, t + M] - c[:, t]
    sd = np.lib.stride_tricks.sliding_window_view(f, M, axis=1).std(-1)
    grew = np.log(np.maximum(sd[:, t], 1e-9) / np.maximum(sd[:, t - M], 1e-9))
    out = {}
    for n, (a, b) in RISES.items():
        ok = whole & (rise >= a) & (rise < b)
        out |= {f"fell{n}": float(fell[ok].mean()), f"wild{n}": float(np.exp(grew[ok].mean()))} if ok.any() else {
            f"fell{n}": 0.0, f"wild{n}": 1.0}
    t = np.arange(max(M, since), until + 1)
    total = np.concatenate([[0], np.cumsum(mkt)])
    path = np.lib.stride_tricks.sliding_window_view(c, M + 1, axis=1)[:, t]
    alone = (path - np.maximum.accumulate(path, axis=-1)).min(-1) <= np.log(0.6)
    market = total[t] - total[t - M]
    for n, when in (("hot", market >= 0.3), ("cold", market < 0)):
        ok = whole & (rise >= 0.5) & when
        if ok.sum() > 1:
            out |= {f"{n}_fell": float(fell[ok].mean()), f"{n}_far": float(fell[ok].std()),
                    f"{n}_alone": float(alone[ok].mean()), f"{n}_wild": float(np.exp(grew[ok].mean()))}
        else:
            out |= {f"{n}_fell": 0.0, f"{n}_far": 0.0, f"{n}_alone": 0.0, f"{n}_wild": 1.0}
    left = x[:, :until].copy()
    for r in left:
        q = np.isfinite(r)
        if q.sum() > 60:
            r[q] -= np.polyfit(mkt[:until][q], r[q], 1)[0] * mkt[:until][q]
        else:
            r[:] = np.nan
    late = []
    for lag in (0, 12):
        t = np.arange(M + lag, until)
        ok = (c[:, t - lag] - c[:, t - lag - M] >= 0.35) & k[:, t - lag - M] & np.isfinite(left[:, t]) & (mkt[t] < -0.05)
        late.append(left[:, t][ok].mean() if ok.any() else 0.0)
    seen = booms(x, mkt, since, until)
    s = summary([seen])
    t = np.arange(max(M, since), until + 1)
    big = np.where(gaps[:, t] == gaps[:, t - M], rise >= 0.5, np.nan)
    part = np.nanmean(big, axis=0)
    out |= {"alone": float(seen[0][1.0][:, 7].mean()) if len(seen[0][1.0]) else 0.0,
            "bunch": float(part.std() / part.mean()) if part.any() else 0.0}
    out = {n: out[n] for n in WHOLE if n in out} | {"flight": float(np.mean(late))}
    return out | {n: s[n] for n in ("crash50", "crash100", "crash150")}


def ordinary(x, mkt):
    """All measures of ordinary months."""
    return swings(x, mkt) | shared(x, mkt) | turns(x, mkt)


def booms(x, mkt, since=0, until=10**6):
    """Booms and what follows. {size: rows}, share of moments followed by a crash, two-year spans watched.

    A boom: up by `size` in two years, raw and net of the market, and up by 50% in five years when known.
    Row: crashed, change after two years, month of the high, gain at the high, had a month of -20%,
    gain over the swings of the year before the boom, growth of swings in its last year, whether the share
    alone, without the market, fell by 40% from a high, month the boom is seen.
    Only moments with at least `since` and at most `until` months gone by are counted."""
    known = np.isfinite(x)
    path = np.concatenate([np.zeros((len(x), 1)), np.cumsum(np.where(known, x, 0) + mkt, axis=1)], axis=1)
    total = np.concatenate([[0], np.cumsum(mkt)])
    gaps = np.concatenate([np.zeros((len(x), 1)), np.cumsum(~known, axis=1)], axis=1)
    seen, crashes, months = {s: [] for s in SIZES}, 0, 0
    first = 18  # January 1928 for the real data, which starts in July 1926
    for i in range(len(x)):
        last = dict.fromkeys(SIZES, -M)
        for t in range(max(M, first), x.shape[1] + 1 - M):
            if gaps[i, t + M] != gaps[i, t - M]:
                continue
            p = np.exp(path[i, t:t + M + 1] - path[i, t])
            fall = p / np.maximum.accumulate(p) - 1
            low = int(fall.argmin())
            crashed = fall[low] <= -0.4
            inside = since <= t <= until
            crashes, months = crashes + (crashed and inside), months + inside
            gain = np.exp(path[i, t] - path[i, t - M]) - 1
            if gain < SIZES[0]:
                continue
            net = gain - np.exp(total[t] - total[t - M]) + 1
            if t >= 60 and gaps[i, t] == gaps[i, t - 60] and path[i, t] - path[i, t - 60] < np.log(1.5):
                continue
            row = None
            for s in SIZES:
                if gain >= s and net >= s and t >= last[s] + M:
                    last[s] = t
                    if not inside:
                        continue
                    if row is None:
                        high = int(p[: low + 1].argmax())
                        steps = np.exp(np.diff(path[i, max(t - 36, 0):t + 1])) - 1
                        calm = gain / np.sqrt(M) / steps[:12].std(ddof=1) if len(steps) == 36 else np.nan
                        grew = np.log(steps[-12:].std() / steps[-24:-12].std())
                        share = path[i, t:t + M + 1] - total[t:t + M + 1]
                        alone = (share - np.maximum.accumulate(share)).min() <= np.log(0.6)
                        row = (crashed, p[-1] - 1, high, p[high] - 1,
                               (p[high + 1: low + 1] / p[high:low] <= 0.8).any(), calm, grew, alone, t)
                    seen[s].append(row)
    return {s: np.array(v, float).reshape(-1, 9) for s, v in seen.items()}, crashes / months, months / M


def summary(parts):
    """The study's numbers from the outputs of `booms`."""
    seen = {s: np.concatenate([p[0][s] for p in parts]) for s in SIZES}
    spans, b = sum(p[2] for p in parts), seen[1.0]
    crashed, not_ = b[b[:, 0] == 1], b[b[:, 0] == 0]

    def mean(v):
        return float(np.nanmean(v)) if np.isfinite(v).any() else float("nan")

    return {"any": sum(p[1] * p[2] for p in parts) / spans,
            **{f"crash{round(100 * s)}": mean(seen[s][:, 0]) for s in SIZES},
            "survivors": mean(not_[:, 1]), "average": mean(b[:, 1]), "peak_month": mean(crashed[:, 2]),
            "peak_gain": mean(crashed[:, 3]), "sudden": mean(crashed[:, 4]),
            **{f"often{round(100 * s)}": len(seen[s]) / spans for s in SIZES},
            "booms": [len(seen[s]) for s in SIZES]}


def unseen(parts):
    """H1 and H2 of the plan: calm before the boom, and growth of swings in crashes minus the others."""
    b = np.concatenate([p[0][1.0] for p in parts])
    return {"calm_start": float(np.nanmean(b[:, 5])),
            "swings_grow": float(np.nanmean(b[b[:, 0] == 1][:, 6]) - np.nanmean(b[b[:, 0] == 0][:, 6]))}


def distance(s, target, scale=SCALE):
    return sum(min(abs(s[k] - target[k]) / v, 4) for k, v in scale.items())


def marks(parts):
    """The pass marks B1 to B8 and H1, H2 (docs/growing-companies.md), for the test economies together."""
    s, h, each = summary(parts), unseen(parts), [unseen([p])["swings_grow"] for p in parts]
    c50, c100, c150 = (s[f"crash{k}"] for k in (50, 100, 150))
    return {"B1": 0.4 <= c100 <= 0.7, "B2": 0.14 <= c50 <= 0.45 and 0.6 <= c150 <= 0.9 and c50 < c100 < c150,
            "B3": s["survivors"] >= 0.2, "B4": abs(s["average"]) <= 0.2,
            "B5": 2.5 <= s["peak_month"] <= 9 and 0.15 <= s["peak_gain"] <= 0.45, "B6": s["sudden"] >= 0.6,
            "B7": 0.01 <= s["often100"] <= 0.04, "B8": 0.1 <= s["any"] <= 0.18,
            "H1": 3.5 <= h["calm_start"] <= 8, "H2": h["swings_grow"] > 0 and sum(e > 0 for e in each) >= 4}


def works(m):
    return m["B1"] and m["B2"] and m["B7"] and sum(m[f"B{k}"] for k in range(1, 7)) >= 5


def in_place(economies, mkt, target, draws=200, firms=48, since=0):
    """C: {number: (low, high, real one inside)}, the middle 90% over imaginary histories of 48 companies."""
    alone = [[booms(x[i:i + 1], mkt, since) for i in range(len(x))] for x in economies]
    rng = np.random.default_rng(0)
    rows = []
    for _ in range(draws):
        one = alone[rng.integers(len(alone))]
        rows.append(summary([one[i] for i in rng.choice(len(one), firms, replace=False)]))
    out = {}
    for k in target:
        if k != "booms":
            low, high = np.nanpercentile([r[k] for r in rows], [5, 95])
            out[k] = (float(low), float(high), bool(low <= target[k] <= high))
    return out


def brier(parts, seen):
    """How far off the crashes of real booms of +50% or more are from the chances a model gives them, by size of
    the boom: +50%, +100%, +150%. 0 is perfect. Also the chances, and the real (crashes, booms)."""
    def split(b):  # a boom that goes on to double is counted again as a doubling, as in the study
        return [b[s][:, 0] for s in SIZES]

    chance = [float(np.concatenate(v).mean()) for v in zip(*(split(p[0]) for p in parts))]
    real_ = split(seen[0])
    miss = np.concatenate([(v - c) ** 2 for v, c in zip(real_, chance)])
    return float(miss.mean()), chance, [(int(v.sum()), len(v)) for v in real_]


def fresh(files):
    """The last test: booms whose two years after end later than March 2014. Rules in docs/growing-companies.md."""
    x, mkt = real(10**6)
    old, end = np.searchsorted(np.load(DATA)["months"], LAST, side="right"), x.shape[1] - M
    since = old - M + 1
    seen = booms(x, mkt, since)
    target, facts = summary([seen]), after(x, mkt, end, since)
    print("real", target, {k: round(facts[k], 3) for k in facts if k[:3] in ("hot", "col")})
    months = ordinary(x[:, :old], mkt[:old])
    for k, v in load(*files).items():
        sims = [r for _, r in v]
        before = [booms(r[:, :old], mkt[:old]) for r in sims]
        m = marks(before)
        print(f"\n{' '.join(f'{a:g}' for a in k)}  seeds {[s for s, _ in v]}\nup to {LAST}: works {works(m)}",
              " ".join(f"{a}:{'pass' if b else 'FAIL'}" for a, b in m.items()), summary(before), unseen(before))
        each = [ordinary(r[:, :old], mkt[:old]) for r in sims]
        print("ordinary months, distance", round(distance(average(each), months, ALL), 2),
              [round(distance(e, months, ALL), 2) for e in each])
        parts = [booms(r, mkt, since) for r in sims]
        place = in_place(sims, mkt, {a: b for a, b in target.items() if a == "booms" or np.isfinite(b)}, since=since)
        what = average([after(r, mkt, end, since) for r in sims])
        print("new months", summary(parts), {a: round(what[a], 3) for a in what if a[:3] in ("hot", "col")})
        print(f"in place {sum(q[2] for q in place.values())} of {len(place)}", place, "\nbrier", brier(parts, seen))


def load(*files):
    """{setting: [(seed, changes in the log of each share)]}. The first month only gives a starting level."""
    out = {}
    for f in files:
        for r in json.loads(pathlib.Path(f).read_text()):
            x = np.diff(np.log(np.array(r["money"])), axis=1)
            out.setdefault(tuple(r["setting"]), []).append((r["seed"], np.concatenate([0 * x[:, :1], x], axis=1)))
    return out


def average(rows):
    return {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}


def main():
    what, files = sys.argv[1], sys.argv[2:]
    x, mkt = real()
    if what == "market":
        print("\n".join(f"{v:.6f}" for v in mkt))
    elif what == "real":
        print(ordinary(x, mkt), summary([booms(x, mkt)]), sep="\n")
    elif what == "swings":
        cols, target = ALL, ordinary(x, mkt)
        print(" " * 86, " ".join(f"{k[-6:]:>6}" for k in cols))
        print(f"{'real':86}", " ".join(f"{target[k]:6.3f}" for k in cols))
        rows = [(average([ordinary(r, mkt) for _, r in v]), k) for k, v in load(*files).items()]
        for s, k in sorted(rows, key=lambda r: distance(r[0], target, cols)):
            print(f"{distance(s, target, cols):5.1f} {distance(s, target):5.1f} {' '.join(f'{v:g}' for v in k):74}",
                  " ".join(f"{s[k]:6.3f}" for k in cols))
    elif what == "booms":
        cols = [k for k in summary([booms(x, mkt)]) if k != "booms"]
        print(" " * 54, " ".join(f"{k[-6:]:>6}" for k in cols))
        rows = [("real", summary([booms(x, mkt)]))]
        rows += [(" ".join(f"{v:g}" for v in k), summary([booms(r, mkt) for _, r in v])) for k, v in load(*files).items()]
        for name, s in rows:
            print(f"{name:54}", " ".join(f"{s[k]:6.3f}" for k in cols), s["booms"])
    elif what == "fresh":
        fresh(files)
    elif what in ("test", "later"):  # the final test, for each setting; later: on booms from 1970 only
        since = EARLY + 1 if what == "later" else 0
        target, months = summary([booms(x, mkt, since)]), ordinary(x, mkt)
        print("real", target, unseen([booms(x, mkt, since)]))
        for k, v in load(*files).items():
            parts = [booms(r, mkt, since) for _, r in v]
            m = marks(parts)
            each = [ordinary(r, mkt) for _, r in v]
            far, whole = [distance(e, months, ALL) for e in each], distance(average(each), months, ALL)
            place = in_place([r for _, r in v], mkt, target, since=since)
            print(f"\n{' '.join(f'{a:g}' for a in k)}  seeds {[s for s, _ in v]}  works: {works(m)}")
            print(" ".join(f"{a}:{'pass' if b else 'FAIL'}" for a, b in m.items()))
            print("numbers", summary(parts), unseen(parts), [round(unseen([p])["swings_grow"], 3) for p in parts])
            print("ordinary months, distance", round(whole, 2), [round(d, 2) for d in far],
                  "first 17", round(distance(average(each), months), 2),
                  "first 24", round(distance(average(each), months, SCALE | SHARED), 2))
            print(f"C {sum(p[2] for p in place.values())} of {len(place)}", place)


if __name__ == "__main__":
    main()

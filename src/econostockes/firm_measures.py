"""Firm measures over records (capital plan A, step 0): pure functions, no model changes.

Month convention (ruling S3). `MonthRecord.month` is the step month + 1, while `CapitalRecord.born`
and the months in `CapitalRecord.exits` are step months. Everything here converts first:
step month = `rec.month - 1`. A firm's age at exit is exit month - born; a censored firm's age
is (last record's step month) - born; the age of a live firm at month end t is t - born.
`start` is the first record index of the window (earlier records are never read), and the first
window month's step month is `records[start].month - 1`, so the cohort born in it is kept.

Capitalist firms only: co-ops and state firms are unchanged by this plan and the benchmark is
private firms, so every measure here counts heads with `firm_type == CAPITALIST` (dormant
firms included). Each exit tuple (head, born, month, cause, firm_type) carries the firm type at closure.

Which firms: `firm_spells` and `survival` follow the firms BORN in the window (a clean cohort
with no left truncation). `hazard_by_age`, `hazard_by_net_worth` and `size_by_age` follow EVERY
firm alive at a window month end, including firms born before `start`. The two sets differ, so
a hazard and a Kaplan-Meier curve from the same run need not agree (note N8).

Capital fields are per head (ruling S5): `staff` excludes the head. Ratios with nothing in the
denominator return NaN, never a division error.
"""

from __future__ import annotations

import math

import numpy as np

from econostockes.system import CAPITALIST

Spell = tuple[int, int, "int | None", "str | None"]


def _step(rec) -> int:
    return rec.month - 1


def _capitalist_exits(window, i: int) -> list:
    """Exits recorded in window[i] of capitalist firms (the exit tuple carries the type)."""
    return [(h, b, m, c) for h, b, m, c, ftype in window[i].capital.exits
            if ftype == CAPITALIST]


def firm_spells(records, start: int) -> list[Spell]:
    """Spells (head, born, end, cause) of the firms born at or after the window's first step
    month: ended by a recorded exit (`end` = exit step month) or censored (`end` None, cause
    None) if alive at the last record. Built from the exits plus the survivors (note N9)."""
    window = records[start:]
    if not window:
        return []
    s0 = _step(window[0])
    spells: list[Spell] = []
    for i, rec in enumerate(window):
        if rec.capital is None:
            continue
        for head, born, month, cause in _capitalist_exits(window, i):
            if born >= s0:
                spells.append((int(head), int(born), int(month), cause))
    last = window[-1]
    if last.capital is not None:
        # An exit resets born to -1, so a head alive now with born >= s0 is a distinct,
        # censored firm even if the same head closed another firm earlier this month.
        for head in np.flatnonzero((last.capital.born >= s0) & (last.firm_type == CAPITALIST)):
            spells.append((int(head), int(last.capital.born[head]), None, None))
    spells.sort(key=lambda s: (s[1], s[0]))
    return spells


def survival(spells, ages, last_month: int) -> dict[int, float]:
    """Kaplan-Meier S(a) for each age in `ages`. `last_month` is the last record's step month
    (`records[-1].month - 1`): a spell with no end is censored at last_month - born and is at
    risk up to and including that age. NaN where nobody is at risk at that age."""
    durations = np.array([(last_month if end is None else end) - born
                          for _, born, end, _ in spells], dtype=np.int64)
    events = np.array([end is not None for _, _, end, _ in spells], dtype=bool)
    out: dict[int, float] = {}
    for a in ages:
        if not (durations >= a).any():
            out[a] = math.nan
            continue
        s = 1.0
        for t in np.unique(durations[events & (durations <= a)]):
            at_risk = (durations >= t).sum()
            deaths = (events & (durations == t)).sum()
            s *= 1.0 - deaths / at_risk
        out[a] = float(s)
    return out


def _bin_of(ages: np.ndarray, edges) -> np.ndarray:
    """Bin index of each age in [edges[i], edges[i+1]); -1 outside the edges."""
    idx = np.searchsorted(np.asarray(edges), ages, side="right") - 1
    idx[(idx < 0) | (idx >= len(edges) - 1)] = -1
    return idx


def _exit_keys(window, i: int) -> set:
    return {(int(h), int(b)) for h, b, _, _ in _capitalist_exits(window, i)}


def hazard_by_age(records, start: int, edges) -> np.ndarray:
    """Exits in month t+1 of firms alive at the end of month t, by the firm's age at t, over
    those firm-months; one value per bin [edges[i], edges[i+1]), NaN with no firm-months.
    Covers every firm alive in the window, whenever born."""
    nb = len(edges) - 1
    exits = np.zeros(nb)
    months = np.zeros(nb)
    window = records[start:]
    for i, (rec, nxt) in enumerate(zip(window[:-1], window[1:])):
        if rec.capital is None or nxt.capital is None:
            continue
        born = rec.capital.born
        heads = np.flatnonzero((born >= 0) & (rec.firm_type == CAPITALIST))
        bins = _bin_of(_step(rec) - born[heads], edges)
        np.add.at(months, bins[bins >= 0], 1)
        gone = _exit_keys(window, i + 1)
        for h, b in zip(heads, bins):
            if b >= 0 and (int(h), int(born[h])) in gone:
                exits[b] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(months > 0, exits / np.where(months > 0, months, 1), np.nan)


def hazard_by_net_worth(records, start: int, n: int = 10) -> np.ndarray:
    """The same hazard by decile (n groups, 0 = poorest) of `net_worth` among the live
    capitalist heads at month t (ties broken by head index). NaN for an empty group."""
    exits = np.zeros(n)
    months = np.zeros(n)
    window = records[start:]
    for i, (rec, nxt) in enumerate(zip(window[:-1], window[1:])):
        if rec.capital is None or nxt.capital is None:
            continue
        heads = np.flatnonzero((rec.firm_type == CAPITALIST) & (rec.capital.born >= 0))
        if len(heads) == 0:
            continue
        order = np.argsort(rec.capital.net_worth[heads], kind="stable")
        group = np.empty(len(heads), dtype=np.int64)
        group[order] = np.arange(len(heads)) * n // len(heads)
        np.add.at(months, group, 1)
        gone = _exit_keys(window, i + 1)
        for h, g in zip(heads, group):
            if (int(h), int(rec.capital.born[h])) in gone:
                exits[g] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(months > 0, exits / np.where(months > 0, months, 1), np.nan)


def size_by_age(records, start: int, edges) -> np.ndarray:
    """Mean staff (per head, the head not counted) of the firms alive at month ends in the
    window, by age bin; NaN for an empty bin."""
    nb = len(edges) - 1
    total = np.zeros(nb)
    count = np.zeros(nb)
    for rec in records[start:]:
        if rec.capital is None:
            continue
        heads = np.flatnonzero((rec.capital.born >= 0) & (rec.firm_type == CAPITALIST))
        bins = _bin_of(_step(rec) - rec.capital.born[heads], edges)
        ok = bins >= 0
        np.add.at(total, bins[ok], rec.capital.staff[heads][ok])
        np.add.at(count, bins[ok], 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, total / np.where(count > 0, count, 1), np.nan)


def investment_stats(records, start: int) -> dict:
    """Firm-year investment rates I/K, over 12-month blocks from `start` (a trailing partial
    block is dropped), for firms with installed capital K > 0 at the first record of the block.
    I is the units installed over the block while the firm keeps its founding month. Keys:
    `zero_share` (I = 0), `small_share` (0 < I/K < 0.02), `spike_share` (I/K >= 0.2),
    `top8_share` (units invested by the top 8% of firm-years by I/K, over all units invested;
    at least one firm-year) and `n` firm-years. Shares are NaN when n is 0."""
    rates, units = [], []
    window = records[start:]
    for k in range(len(window) // 12):
        block = window[12 * k: 12 * k + 12]
        if any(r.capital is None for r in block):
            continue
        first = block[0].capital
        heads = np.flatnonzero((first.capital > 0) & (first.born >= 0))
        for h in heads:
            invested = sum(int(r.capital.invested_units[h]) for r in block
                           if r.capital.born[h] == first.born[h])
            rates.append(invested / first.capital[h])
            units.append(invested)
    n = len(rates)
    nan = math.nan
    if n == 0:
        return {"zero_share": nan, "small_share": nan, "spike_share": nan,
                "top8_share": nan, "n": 0}
    r = np.array(rates)
    u = np.array(units, dtype=float)
    top = np.argsort(-r, kind="stable")[: max(1, math.ceil(0.08 * n))]
    return {"zero_share": float((u == 0).mean()),
            "small_share": float(((r > 0) & (r < 0.02)).mean()),
            "spike_share": float((r >= 0.2).mean()),
            "top8_share": float(u[top].sum() / u.sum()) if u.sum() > 0 else nan,
            "n": n}


def nominal_output(record) -> float:
    """nansum(price x goods_sold) over the nodes; capital purchases are spending, so included."""
    return float(np.nansum(np.asarray(record.price, dtype=float)
                           * np.asarray(record.goods_sold, dtype=float)))


def _ratio(a: float, b: float) -> float:
    return a / b if b > 0 else math.nan


def capital_output_months(records, start: int) -> float:
    """Mean installed units over the window's month ends divided by mean units sold a month."""
    window = records[start:]
    if not window or any(r.capital is None for r in window):
        return math.nan
    installed = np.mean([r.capital.capital.sum() for r in window])
    sold = np.mean([np.sum(r.goods_sold) for r in window])
    return _ratio(float(installed), float(sold))


def investment_share(records, start: int) -> float:
    """Units invested over units sold, summed over the window."""
    window = records[start:]
    if not window or any(r.capital is None for r in window):
        return math.nan
    invested = sum(int(r.capital.invested_units.sum()) for r in window)
    sold = sum(float(np.sum(r.goods_sold)) for r in window)
    return _ratio(float(invested), sold)


def investment_volatility(records, start: int) -> float:
    """sd of yearly growth of invested units over sd of yearly growth of units sold (12-month
    blocks from `start`; growth = this year / last year - 1; years with a zero base are skipped
    for both; at least two growths needed, else NaN)."""
    window = records[start:]
    if any(r.capital is None for r in window):
        return math.nan
    years = len(window) // 12
    inv = np.array([sum(int(r.capital.invested_units.sum()) for r in window[12 * y:12 * y + 12])
                    for y in range(years)], dtype=float)
    sold = np.array([sum(float(np.sum(r.goods_sold)) for r in window[12 * y:12 * y + 12])
                     for y in range(years)], dtype=float)
    if years < 3:
        return math.nan
    ok = (inv[:-1] > 0) & (sold[:-1] > 0)
    if ok.sum() < 2:
        return math.nan
    g_inv = (inv[1:] / np.where(inv[:-1] > 0, inv[:-1], 1) - 1)[ok]
    g_sold = (sold[1:] / np.where(sold[:-1] > 0, sold[:-1], 1) - 1)[ok]
    sd_sold = float(np.std(g_sold, ddof=1))
    return float(np.std(g_inv, ddof=1)) / sd_sold if sd_sold > 0 else math.nan


def loans_share_of_assets(record) -> float:
    """Sum of loans over (sum of reserves + sum of loans) from `monetary.banks`; NaN without
    banks or with no assets."""
    monetary = record.monetary
    banks = None if monetary is None else monetary.banks
    if banks is None:
        return math.nan
    loans = float(np.sum(banks.loans))
    return _ratio(loans, float(np.sum(banks.reserves)) + loans)

"""Survival measures over records (survival plan A, task 11; plan B, task 7): pure functions, no
model changes.

Conventions as `firm_measures`: `start` is the first record index of the window (earlier records
are never read); step month = `rec.month - 1`; capitalist firms only (`firm_type ==
CAPITALIST`, dormant firms included where a measure says so); a firm is (head, founding month),
so a head that closed and founded again is a new firm. Ratios with nothing in the denominator
return NaN, never a division error.

The labour-market measures read `MonthRecord.survival` (`record.SurvivalRecord`), the firm
measures `MonthRecord.capital`; a record without the part a measure reads is skipped. A worker
of a capitalist firm is an agent of class `WORKERS` whose `agent_firm` is a capitalist head;
"employed" below means those workers, except in `labour_force_u` and `job_to_job_rate`, which
count public employees too (`_employees`; public finance task 6). Yearly measures use
12-month blocks from `start`, a trailing partial block dropped. The public-finance measures
(`public_shares`) read `MonthRecord.public` (`record.PublicRecord`), None unless
`public_finance`."""

from __future__ import annotations

import math

import numpy as np

from econostockes.capital import BOOK_EXIT_CAUSES, EXIT_CAUSES, LEARNING_EXIT_CAUSES
from econostockes.firm_measures import _bin_of, _exit_keys, survival
from econostockes.record import WORKERS
from econostockes.system import CAPITALIST, NO_FIRM, PUBLIC

# Solvent closures (Headd): the book causes of a solvent firm and plan B's learning exit
# (pre-flight B2).
SOLVENT_CAUSES = ("solvent_loss", "solvent_dormant", "outside_option")


def _ratio(a: float, b: float) -> float:
    return a / b if b > 0 else math.nan


def _staff_counts(rec) -> np.ndarray:
    """Per head, the workers of class `WORKERS` whose `agent_firm` is that head, for capitalist
    heads (0 for every other agent)."""
    n = len(rec.firm_type)
    workers = (rec.agent_class == WORKERS) & (rec.agent_firm >= 0)
    counts = np.bincount(rec.agent_firm[workers], minlength=n)[:n].astype(np.int64)
    return np.where(rec.firm_type == CAPITALIST, counts, 0)


def _employees(rec) -> int:
    """The employees of capitalist and public firms (public finance task 6, preflight S8): the
    agents of class `WORKERS` whose `agent_firm` is a capitalist or a public head, the public
    managers (class `WORKERS`, `agent_firm` themselves) included; capitalist owners are not
    counted. Without a public head (every plan B run) it is `_staff_counts(rec).sum()`."""
    workers = (rec.agent_class == WORKERS) & (rec.agent_firm >= 0)
    heads = rec.agent_firm[workers]
    ok = (rec.firm_type[heads] == CAPITALIST) | (rec.firm_type[heads] == PUBLIC)
    return int(np.count_nonzero(ok))


def hazard_by_size(records, start: int, edges=(1, 2, 5)) -> np.ndarray:
    """Exits in month t+1 of the capitalist firms with staff at the end of month t, over those
    firm-months, by the staff at t (`CapitalRecord.staff`, the head not counted): one value per
    bin [edges[i], edges[i+1]), the last bin [edges[-1], inf); the defaults are 1, 2-4, 5+.
    A firm whose staff is below edges[0] is in no bin: with the defaults a firm with no staff
    (dormant, or a working owner's solo firm), while edges (0, 1, 5) give 0 / 1-4 / 5+ with
    those firms in bin 0 (plan B). NaN for a bin with no firm-months."""
    nb = len(edges)
    bounds = (*edges, math.inf)
    exits = np.zeros(nb)
    months = np.zeros(nb)
    window = records[start:]
    for i, (rec, nxt) in enumerate(zip(window[:-1], window[1:])):
        if rec.capital is None or nxt.capital is None:
            continue
        born = rec.capital.born
        heads = np.flatnonzero((born >= 0) & (rec.firm_type == CAPITALIST))
        bins = _bin_of(rec.capital.staff[heads], bounds)
        np.add.at(months, bins[bins >= 0], 1)
        gone = _exit_keys(window, i + 1)
        for h, b in zip(heads, bins):
            if b >= 0 and (int(h), int(born[h])) in gone:
                exits[b] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(months > 0, exits / np.where(months > 0, months, 1), np.nan)


def wage_change_shares(records, start: int) -> dict:
    """Wage changes of job stayers (Grigsby): over 12-month blocks from `start`, a worker-year
    is a worker of the same capitalist firm (head and founding month) at the block's first
    record and at the record 12 months on; its wage is the firm's posted wage
    (`SurvivalRecord.posted_wage`, both ends > 0). Keys: `no_change`, `cut` and `raise`, the
    shares of worker-years whose posted wage stayed, fell or rose, and `n` the worker-years;
    shares NaN when n is 0."""
    window = records[start:]
    same = cut = up = 0
    for k in range(0, len(window) - 12, 12):
        a, b = window[k], window[k + 12]
        if a.survival is None or b.survival is None:
            continue
        stay = ((a.agent_class == WORKERS) & (b.agent_class == WORKERS)
                & (a.agent_firm >= 0) & (a.agent_firm == b.agent_firm))
        workers = np.flatnonzero(stay)
        heads = a.agent_firm[workers]
        ok = (a.firm_type[heads] == CAPITALIST) & (b.firm_type[heads] == CAPITALIST)
        if a.capital is not None and b.capital is not None:
            ok &= a.capital.born[heads] == b.capital.born[heads]
        w0 = a.survival.posted_wage[heads]
        w1 = b.survival.posted_wage[heads]
        ok &= (w0 > 0) & (w1 > 0)
        same += int(np.count_nonzero(ok & (w1 == w0)))
        cut += int(np.count_nonzero(ok & (w1 < w0)))
        up += int(np.count_nonzero(ok & (w1 > w0)))
    n = same + cut + up
    return {"no_change": _ratio(same, n), "cut": _ratio(cut, n), "raise": _ratio(up, n), "n": n}


def buffer_days(records, start: int, employer: bool | None = None) -> dict:
    """Firm cash buffers in days (ruling S9): for each capitalist head with a positive trailing
    mean outlay (`SurvivalRecord.outlays`) at a window month end, 30 x `firm_cash` / outlays.
    Firm cash is the capitalist firm's own only under `firm_books` (otherwise 0). `employer`
    True keeps the firm-months with staff >= 1 (`CapitalRecord.staff`), False the solo ones
    (staff 0, whose outlays are interest and principal only; final-review minor 2), None all.
    Keys: `median`, `q25`, `q75` (numpy linear percentiles over the firm-months) and `n` the
    firm-months; NaN when n is 0."""
    days = []
    for rec in records[start:]:
        if rec.survival is None:
            continue
        if employer is not None and rec.capital is None:
            continue
        outlays = rec.survival.outlays
        keep = (rec.firm_type == CAPITALIST) & (outlays > 0)
        if employer is not None:
            keep &= (rec.capital.staff >= 1) == employer
        heads = np.flatnonzero(keep)
        days.append(30.0 * rec.firm_cash[heads] / outlays[heads])
    d = np.concatenate(days) if days else np.zeros(0)
    if d.size == 0:
        return {"median": math.nan, "q25": math.nan, "q75": math.nan, "n": 0}
    q25, median, q75 = np.percentile(d, [25, 50, 75])
    return {"median": float(median), "q25": float(q25), "q75": float(q75), "n": int(d.size)}


def job_to_job_rate(records, start: int) -> float:
    """Hires of employed searchers (`SurvivalRecord.job_to_job`) over the employed months (the
    employees of capitalist and public firms at each month end, `_employees`: public employees
    search on the job too, preflight N15), summed over the window."""
    moves = employed = 0
    for rec in records[start:]:
        if rec.survival is None:
            continue
        moves += rec.survival.job_to_job
        employed += _employees(rec)
    return _ratio(moves, employed)


def wage_bill_share(records, start: int) -> float:
    """Capitalist wages paid over capitalist revenue (pre-tax), summed over the window, from the
    profit-pool terms: capitalist revenue = `revenue` - `noncapitalist_revenue`, wages = that
    revenue - `profit`."""
    revenue = wages = 0
    for rec in records[start:]:
        if rec.survival is None:
            continue
        cap = int(rec.revenue) - rec.survival.noncapitalist_revenue
        revenue += cap
        wages += cap - rec.survival.profit
    return _ratio(wages, revenue)


def _fit(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """OLS slope of y on x and their correlation; NaN with fewer than 3 points or no spread."""
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return math.nan, math.nan
    slope = float(np.polyfit(x, y, 1)[0])
    return slope, float(np.corrcoef(x, y)[0, 1])


def phillips_beveridge(records, start: int) -> dict:
    """Phillips and Beveridge curves over 12-month blocks from `start`. Each month: the
    staff-weighted mean posted wage of capitalist firms with staff, the vacancy rate
    V / (V + employed) (V = `vacancies_total`) and searching unemployment
    `searching_unemployed` / N. A year's value is the mean of its months (months without a
    value left out). Wage growth in year y is its mean posted wage over year y-1's, minus 1,
    paired with year y's vacancy rate (years 1 on). Keys: `slope` (OLS of growth on the vacancy
    rate) and `corr` (Phillips), `beveridge_corr` (searching u against the vacancy rate, the
    same years) and `n` the years used; NaN with fewer than 3 years or no spread."""
    window = records[start:]
    levels, rates, unemp = [], [], []
    for y in range(len(window) // 12):
        w_m, v_m, u_m = [], [], []
        for rec in window[12 * y: 12 * y + 12]:
            if rec.survival is None:
                continue
            staff = _staff_counts(rec)
            employed = int(staff.sum())
            if employed:
                w_m.append(float((rec.survival.posted_wage * staff).sum()) / employed)
            vac = rec.survival.vacancies_total
            if vac + employed:
                v_m.append(vac / (vac + employed))
            u_m.append(rec.survival.searching_unemployed / len(rec.firm_type))
        levels.append(np.mean(w_m) if w_m else math.nan)
        rates.append(np.mean(v_m) if v_m else math.nan)
        unemp.append(np.mean(u_m) if u_m else math.nan)
    g, v, u = [], [], []
    for y in range(1, len(levels)):
        if levels[y - 1] > 0 and np.isfinite(levels[y]) and np.isfinite(rates[y]):
            g.append(levels[y] / levels[y - 1] - 1)
            v.append(rates[y])
            u.append(unemp[y])
    x = np.array(v)
    slope, corr = _fit(x, np.array(g))
    _, beveridge = _fit(x, np.array(u))
    return {"slope": slope, "corr": corr, "beveridge_corr": beveridge, "n": len(g)}


def exit_cause_shares(spells) -> dict:
    """Shares of the ended spells (`firm_measures.firm_spells`: end not None) by cause, one key
    per cause of `capital.EXIT_CAUSES` and `capital.BOOK_EXIT_CAUSES` (and any other cause
    found), `solvent` the share of the solvent book causes (Headd) and `n` the ended spells;
    shares NaN when n is 0."""
    causes = [c for _, _, end, c in spells if end is not None]
    n = len(causes)
    keys = list(EXIT_CAUSES) + list(BOOK_EXIT_CAUSES) + list(LEARNING_EXIT_CAUSES)
    keys += sorted({c for c in causes if c not in keys})
    out: dict = {c: _ratio(causes.count(c), n) for c in keys}
    out["solvent"] = _ratio(sum(causes.count(c) for c in SOLVENT_CAUSES), n)
    out["n"] = n
    return out


# ----- plan B (task 7) ---------------------------------------------------------------------------


def employer_survival(spells, records, horizons,
                      start_month: int | None = None) -> dict[int, float]:
    """Kaplan-Meier survival (`firm_measures.survival`) at each of `horizons` months over the
    spells (head, born, end, cause) of employer firms: firms (head, founding month) with at
    least one employee (`CapitalRecord.staff` >= 1, the owner not counted) at some month end
    of `records`. As BLS BED dates an establishment's birth from its first quarter with
    positive employment, each spell starts at the firm's first such step month (not at
    founding) and ends at its closure as recorded; firms that never hire are left out.
    `last_month` is the last record's step month. With `start_month`, `records` should be the
    whole run and `spells` every firm's: only the employer births (first-employee months) at
    or after `start_month` are kept, so a firm founded before the window that first hires in
    it counts and one that hired before it does not (final-review minor 3)."""
    first: dict[tuple[int, int], int] = {}
    for rec in records:
        if rec.capital is None:
            continue
        c = rec.capital
        heads = np.flatnonzero((c.born >= 0) & (rec.firm_type == CAPITALIST) & (c.staff >= 1))
        for h in heads.tolist():
            first.setdefault((h, int(c.born[h])), rec.month - 1)
    if not records:
        return {a: math.nan for a in horizons}
    kept = [(h, first[(h, b)], end, cause) for h, b, end, cause in spells
            if (h, b) in first and (start_month is None or first[(h, b)] >= start_month)]
    return survival(kept, horizons, records[-1].month - 1)


def _firm_months(records, start: int):
    """Per record from `start` with a capital and a survival part: the record, its step month
    and the capitalist heads alive at its end (`CapitalRecord.born` >= 0)."""
    for rec in records[start:]:
        if rec.capital is None or rec.survival is None:
            continue
        heads = np.flatnonzero((rec.capital.born >= 0) & (rec.firm_type == CAPITALIST))
        yield rec, rec.month - 1, heads


def noise_spread_ratio(records, start: int) -> float:
    """Noise over spread of value added per producer (spec section 7, Amendment 2; ruling S7):
    the pooled within-firm sd of the monthly observation v (`SurvivalRecord.observation`, the
    firm's real value added per producer, counted only in months with `producers` >= 1 and v
    finite) over the sd (ddof 1) of the firm means across firms, both over the firms (head,
    founding month) with at least 2 observations in the window. The pooled within variance is
    the sum of squared deviations from each firm's mean over the sum of (observations - 1).
    NaN with fewer than 2 such firms or no spread."""
    obs: dict[tuple[int, int], list[float]] = {}
    for rec, _, heads in _firm_months(records, start):
        v = rec.survival.observation[heads]
        ok = np.isfinite(v) & (rec.survival.producers[heads] >= 1)
        for h, x in zip(heads[ok].tolist(), v[ok].tolist()):
            obs.setdefault((h, int(rec.capital.born[h])), []).append(x)
    series = [np.array(x) for x in obs.values() if len(x) >= 2]
    if len(series) < 2:
        return math.nan
    within = sum(float(((x - x.mean()) ** 2).sum()) for x in series)
    df = sum(len(x) - 1 for x in series)
    spread = float(np.std([x.mean() for x in series], ddof=1))
    return math.sqrt(within / df) / spread if spread > 0 else math.nan


def entrant_type_gap(records, start: int) -> float:
    """Mean log theta (`SurvivalRecord.log_theta`) over the firm-months of capitalist firms aged
    at most 12 months (step month - founding month) minus its mean over every live capitalist
    firm-month, pooled over the window; NaN without a young firm-month (or no type)."""
    young: list[float] = []
    every: list[float] = []
    for rec, step, heads in _firm_months(records, start):
        theta = rec.survival.log_theta[heads]
        ok = np.isfinite(theta)
        age = step - rec.capital.born[heads]
        every += theta[ok].tolist()
        young += theta[ok & (age <= 12)].tolist()
    if not young:
        return math.nan
    return float(np.mean(young) - np.mean(every))


def heads_share(records, start: int) -> float:
    """Mean over the window's months of the capitalist firm heads (`firm_type == CAPITALIST`,
    solo and dormant firms included) over the agents; NaN on an empty window."""
    shares = [np.count_nonzero(rec.firm_type == CAPITALIST) / len(rec.firm_type)
              for rec in records[start:]]
    return float(np.mean(shares)) if shares else math.nan


def labour_force_u(records, start: int) -> float:
    """Mean over the window's months of searching unemployment over the labour force: the
    seekers (`SurvivalRecord.searching_unemployed`) over seekers + the employees of capitalist
    and public firms (`_employees`, public managers included, owners not counted; preflight
    S8); months without a labour force are left out, NaN if none."""
    rates = []
    for rec in records[start:]:
        if rec.survival is None:
            continue
        seekers = rec.survival.searching_unemployed
        force = seekers + _employees(rec)
        if force > 0:
            rates.append(seekers / force)
    return float(np.mean(rates)) if rates else math.nan


# ----- plan B (task 8): the experiment's extra measures ----------------------------------------


def _quantile_dict(values) -> dict:
    v = np.asarray(list(values), dtype=float)
    if v.size == 0:
        return {"median": math.nan, "q25": math.nan, "q75": math.nan, "n": 0}
    q25, median, q75 = np.percentile(v, [25, 50, 75])
    return {"median": float(median), "q25": float(q25), "q75": float(q75), "n": int(v.size)}


def _outside_terms(rec, after_tax) -> tuple[float, float, float]:
    """A month's economy-wide terms of the outside income (Amendment 3): the staff-weighted
    mean posted wage of capitalist firms with staff net of tax (`after_tax`; NaN without
    staff), searching u = seekers / N (the model's published u) and welfare per recipient b
    (`agent_welfare` over the agents paid any; 0 when nobody is)."""
    staff = _staff_counts(rec)
    employed = int(staff.sum())
    wage = (after_tax(float((rec.survival.posted_wage * staff).sum()) / employed)
            if employed else math.nan)
    u = rec.survival.searching_unemployed / len(rec.firm_type)
    paid = rec.agent_welfare > 0
    b = float(rec.agent_welfare[paid].sum()) / int(paid.sum()) if paid.any() else 0.0
    return wage, u, b


def _split_benefits(public) -> tuple[float, float, float]:
    """Of a `PublicRecord`: UI per UI recipient net of its tax ((`ui_paid` - `ui_tax`) /
    `ui_recipients`; UI is taxed like a wage, ruling N2), the same gross, and assistance
    (untaxed) per assistance recipient; 0 when nobody is paid that kind."""
    n = public.ui_recipients
    ui_net = (public.ui_paid - public.ui_tax) / n if n else 0.0
    ui_gross = public.ui_paid / n if n else 0.0
    assist = (public.assistance_paid / public.assist_recipients
              if public.assist_recipients else 0.0)
    return ui_net, ui_gross, assist


def owner_sacrifice(records, start: int, after_tax=float, benefit: bool = True) -> dict:
    """Owners' realised sacrifice (spec layer 5, Amendment 3), from the records: for each live
    capitalist firm (head, founding month) the mean over its window months of (outside income
    - the owner's draws that month) / w, outside income = w (1 - u) + u x b with w, u, b of
    `_outside_terms` (economy-wide, this month's; b counts 0 unless `benefit`: under universal
    welfare an owner keeps it) and draws `SurvivalRecord.draws` (untaxed). Under public
    finance (`MonthRecord.public` set; preflight N16) b is the assistance per assistance
    recipient: an owner closing its own firm is never eligible for UI (`_closing_income`); its
    asset test is not applied here, so b is the most it could get. Months without a net mean
    wage are skipped. Quantiles over the firms (`median`, `q25`, `q75`, `n`)."""
    per_firm: dict[tuple[int, int], list[float]] = {}
    for rec, _, heads in _firm_months(records, start):
        wage, u, b = _outside_terms(rec, after_tax)
        if not wage > 0:
            continue
        public = getattr(rec, "public", None)
        if public is not None:
            b = _split_benefits(public)[2]
        outside = wage * (1 - u) + (u * b if benefit else 0.0)
        draws = rec.survival.draws[heads]
        for h, d in zip(heads.tolist(), draws.tolist()):
            per_firm.setdefault((h, int(rec.capital.born[h])), []).append((outside - d) / wage)
    return _quantile_dict(float(np.mean(x)) for x in per_firm.values())


def welfare_vs_wage(records, start: int, after_tax=float) -> dict:
    """Means over the window's months of welfare per recipient (months with a recipient) and of
    the net mean posted wage (`_outside_terms`; months with staff), and their ratio. Under
    public finance (records with `MonthRecord.public`; preflight N16) welfare per recipient
    mixes UI and assistance, so the dict adds `ui_per_recipient` (UI paid net of its tax, per
    UI recipient: UI is taxed like a wage, ruling N2, as the outside option reads it; months
    with one), `ui_per_recipient_gross` (the same before tax), `assistance_per_recipient`
    (untaxed; months with one) and the net figures' ratios to the net mean wage (`ui_ratio`,
    `assistance_ratio`); without it the dict is plan B's."""
    bs, ws, uis, uis_gross, assists = [], [], [], [], []
    public_on = False
    for rec in records[start:]:
        if rec.survival is None:
            continue
        wage, _, b = _outside_terms(rec, after_tax)
        if (rec.agent_welfare > 0).any():
            bs.append(b)
        if math.isfinite(wage):
            ws.append(wage)
        public = getattr(rec, "public", None)
        if public is not None:
            public_on = True
            ui, ui_gross, assist = _split_benefits(public)
            if public.ui_recipients:
                uis.append(ui)
                uis_gross.append(ui_gross)
            if public.assist_recipients:
                assists.append(assist)
    b = float(np.mean(bs)) if bs else math.nan
    w = float(np.mean(ws)) if ws else math.nan
    out = {"welfare_per_recipient": b, "mean_net_wage": w,
           "ratio": b / w if w > 0 else math.nan}
    if public_on:
        ui = float(np.mean(uis)) if uis else math.nan
        assist = float(np.mean(assists)) if assists else math.nan
        out |= {"ui_per_recipient": ui,
                "ui_per_recipient_gross": float(np.mean(uis_gross)) if uis_gross else math.nan,
                "assistance_per_recipient": assist,
                "ui_ratio": ui / w if w > 0 else math.nan,
                "assistance_ratio": assist / w if w > 0 else math.nan}
    return out


def foundings_by_status(records, start: int) -> dict:
    """Capitalist firms founded in the window's months (alive at the founding month's end,
    `CapitalRecord.born` = that step month) by the founder's status at the month before's end:
    `owner` (heading a firm), `employed` (working for a firm, `agent_firm` >= 0) or
    `unemployed` (`agent_firm` < 0, with or without search); `unbinned` the foundings without a record of the month
    before (the first record)."""
    out = {"employed": 0, "unemployed": 0, "owner": 0, "unbinned": 0}
    for i in range(start, len(records)):
        rec = records[i]
        if rec.capital is None:
            continue
        born = rec.capital.born
        new = np.flatnonzero((born == rec.month - 1) & (rec.firm_type == CAPITALIST))
        if i == 0:
            out["unbinned"] += len(new)
            continue
        prev = records[i - 1]
        for h in new.tolist():
            if prev.firm_type[h] != NO_FIRM:
                out["owner"] += 1
            elif prev.agent_firm[h] >= 0:
                out["employed"] += 1
            else:
                out["unemployed"] += 1
    return out


def solo_share(records, start: int) -> float:
    """Mean over the window's months with a live capitalist firm of the solo firms
    (`SurvivalRecord.solo_firms`: a working owner, no staff) over the live capitalist firms."""
    shares = []
    for rec, _, heads in _firm_months(records, start):
        if len(heads):
            shares.append(rec.survival.solo_firms / len(heads))
    return float(np.mean(shares)) if shares else math.nan


# ----- public finance (task 6) -------------------------------------------------------------------


def _mean(values) -> float:
    v = list(values)
    return float(np.mean(v)) if v else math.nan


def public_shares(records, start: int) -> dict:
    """The public finances over the window's months with a `MonthRecord.public` (preflight S8),
    each a mean over those months of the month's value (months where it is undefined left
    out; NaN if none):

    - `ui_gdp`, `assistance_gdp`, `public_wages_gdp`, `purchases_gdp`: UI, assistance, public
      wages (gross) and government purchases spent at markets with goods
      (`purchases_by_node` summed) over GDP = final spending at markets with goods
      (`MonthRecord.revenue`, the government's included) + public wages (non-market output at
      cost). Transfers are not part of GDP; the spec's references are shares of GDP;
    - `public_employment_share`: public employees (`public_employees`, managers included) over
      all employees, the agents of class `WORKERS` (capitalist and public staff, the public
      managers, and state and co-op workers when there are any);
    - `replacement_gross`: UI paid over the sum of the recipients' bases (`ui_base_paid`, the
      lost jobs' contracted gross wages, this month's UI recipients only), and
      `replacement_net`: UI net of its tax over the bases net of tax (`ui_base_net_paid`);
      months with a recipient;
    - `shortfall_months` (count) and `shortfall_share` (share of months) with a shortfall;
    - `treasury_over_budget`: the treasury at month end over the annual budget (months with a
      budget);
    - `treasury_share_of_money` and `treasury_share_of_money_max`: the treasury at month end
      over total money (`MonthRecord.total_money`), the mean and the largest over the months
      (the final review's hoard measure; spec Amendment 1);
    - `public_vacancies`, `public_hires`: per month;
    - `purchases_refund_share`: purchases refunded at nodes without goods over purchases paid,
      summed over the window (NaN without purchases);
    - the spec's narrative form of the pool (preflight S7) as derived lines, means over the
      months with a `SurvivalRecord`: `narrative_saving` S_n = nonowner_net_saving + public
      wages + transfers - nonowner_taxes, and `narrative_public_net` = public wages + transfers
      - nonowner_taxes. With S_n so built, profit = owner_spending + investment +
      government_spending + narrative_public_net - S_n - noncapitalist_revenue is the pool
      identity itself (the public net is on both sides), so no gap of it is reported: it
      could not see the public terms (outside review of 2026-12-09, finding 3.10).

    `months` counts the months read."""
    ui, assist, pw, purchases, emp, gross, net, treasury, of_money = ([] for _ in range(9))
    saving, public_net = [], []
    shortfall = months = vacancies = hires = paid = refunded = 0
    for rec in records[start:]:
        p = getattr(rec, "public", None)
        if p is None:
            continue
        months += 1
        gdp = int(rec.revenue) + p.public_wages
        if gdp > 0:
            ui.append(p.ui_paid / gdp)
            assist.append(p.assistance_paid / gdp)
            pw.append(p.public_wages / gdp)
            purchases.append(int(np.sum(p.purchases_by_node)) / gdp)
        employees = int(np.count_nonzero(rec.agent_class == WORKERS))
        if employees:
            emp.append(p.public_employees / employees)
        if p.ui_base_paid > 0:
            gross.append(p.ui_paid / p.ui_base_paid)
        if p.ui_base_net_paid > 0:
            net.append((p.ui_paid - p.ui_tax) / p.ui_base_net_paid)
        shortfall += p.shortfall > 0
        if p.budget > 0:
            treasury.append(int(rec.treasury) / p.budget)
        if rec.total_money > 0:
            of_money.append(int(rec.treasury) / int(rec.total_money))
        vacancies += p.public_vacancies
        hires += p.public_hires
        paid += p.purchases_paid
        refunded += p.purchases_refunded
        s = rec.survival
        if s is not None:
            pn = p.public_wages + p.transfers - p.nonowner_taxes
            saving.append(s.nonowner_net_saving + pn)
            public_net.append(pn)
    return {
        "ui_gdp": _mean(ui), "assistance_gdp": _mean(assist), "public_wages_gdp": _mean(pw),
        "purchases_gdp": _mean(purchases), "public_employment_share": _mean(emp),
        "replacement_gross": _mean(gross), "replacement_net": _mean(net),
        "shortfall_months": int(shortfall), "shortfall_share": _ratio(shortfall, months),
        "treasury_over_budget": _mean(treasury),
        "treasury_share_of_money": _mean(of_money),
        "treasury_share_of_money_max": max(of_money) if of_money else math.nan,
        "public_vacancies": _ratio(vacancies, months), "public_hires": _ratio(hires, months),
        "purchases_refund_share": _ratio(refunded, paid),
        "narrative_saving": _mean(saving), "narrative_public_net": _mean(public_net),
        "months": months,
    }

"""Measures of money, credit, prices and real net wealth (spec 2026-11-20, section 4)."""

import math

import numpy as np
from scipy import stats

from econostockes.record import CAPITALISTS, MonetaryRecord, MonthRecord, UNEMPLOYED, WORKERS
from econostockes.system import CAPITALIST, COOPERATIVE

TOP_FRACTION = 0.01


def _monetary(record: MonthRecord) -> MonetaryRecord:
    if record.monetary is None:
        raise ValueError("record has no monetary part (money_config is the default)")
    return record.monetary


def _net_nominal(record: MonthRecord) -> np.ndarray:
    """Money net of welfare and bank payout received (the stage 2b fixed point) and of debt.

    With a capital part in the record, its net worth (`CapitalRecord.net_worth`: a capitalist
    owner's company counted, and stopped at 0 where the owner is not liable for it; a former
    owner's firm debt kept) net of welfare and bank payout received. Without one, firm debt is
    subtracted for every head that is not a live co-op: a closed capitalist firm's owner stays
    liable. Co-op debt belongs to the firm and is settled at its end.
    """
    m = _monetary(record)
    if record.capital is not None:
        return (record.capital.net_worth.astype(float) - record.agent_welfare
                - m.agent_bank_payout)
    firm_debt = np.where(record.firm_type == COOPERATIVE, 0, m.firm_debt)
    return (
        record.agent_money.astype(float) - record.agent_welfare - m.agent_bank_payout
        - m.agent_debt - firm_debt
    )


def real_net_wealth(record: MonthRecord) -> np.ndarray:
    """(money - welfare received - bank payout received - household debt - firm debt of a
    non-co-op head) / price index, per agent, with an owner's company counted when the record
    has a capital part (`_net_nominal`). NaN while the price index is NaN."""
    return _net_nominal(record) / _monetary(record).price_index


def _net_total(values: np.ndarray) -> np.ndarray:
    w = np.asarray(values, dtype=float)
    if w.ndim != 1 or w.size == 0 or not np.all(np.isfinite(w)):
        raise ValueError("values must be a non-empty 1-D array of finite numbers")
    if w.sum() <= 0:
        raise ValueError("values must have a positive total")
    return np.sort(w)


def net_gini(values: np.ndarray) -> float:
    """Gini coefficient of values that may be negative; the total must be positive."""
    w = _net_total(values)
    n = w.size
    return float(2.0 * np.sum(np.arange(1, n + 1) * w) / (n * w.sum()) - (n + 1) / n)


def net_top_share(values: np.ndarray, fraction: float = TOP_FRACTION) -> float:
    """Share of the total held by the richest `fraction`; values may be negative."""
    if not 0.0 < fraction <= 1.0:
        raise ValueError(f"fraction must be in (0, 1], got {fraction}")
    w = _net_total(values)
    return float(w[-math.ceil(fraction * w.size):].sum() / w.sum())


def net_mobility(records: list[MonthRecord], lag_months: int) -> float:
    """Mean over months t >= lag of 1 - Spearman of real net wealth at t - lag and t.

    Ranks are unchanged by dividing by a month's price index, so the nominal net position
    is ranked (this also works in months where the index is NaN). Months where either
    vector is constant are skipped; NaN if none remain.
    """
    if isinstance(lag_months, bool) or not isinstance(lag_months, (int, np.integer)):
        raise ValueError(f"lag_months must be an integer, got {lag_months!r}")
    if not 1 <= lag_months < len(records):
        raise ValueError(
            f"lag_months must be in [1, {len(records) - 1}] for {len(records)} records, "
            f"got {lag_months}"
        )
    net = [_net_nominal(r) for r in records]
    out = []
    for t in range(lag_months, len(records)):
        a, b = net[t - lag_months], net[t]
        if np.ptp(a) == 0 or np.ptp(b) == 0:
            continue
        out.append(1.0 - stats.spearmanr(a, b).statistic)
    return float(np.mean(out)) if out else math.nan


def inflation_series(records: list[MonthRecord]) -> dict[str, np.ndarray]:
    """Per-month price index, inflation, money stock, loans, bank equity and policy rate."""
    ms = [_monetary(r) for r in records]

    def col(name: str) -> np.ndarray:
        return np.array([getattr(m, name) for m in ms], dtype=float)

    return {k: col(k) for k in (
        "price_index", "inflation_month", "inflation_year", "money_stock", "loans",
        "bank_equity", "policy_rate",
    )}


def annual_growth(series: np.ndarray, months_per_year: int = 12) -> float:
    """Least-squares slope of log(series) per month, times `months_per_year`."""
    s = np.asarray(series, dtype=float)
    if s.ndim != 1 or s.size < 2 or not np.all(np.isfinite(s)) or np.any(s <= 0):
        raise ValueError("series must be 1-D, at least 2 long, finite and positive")
    return float(np.polyfit(np.arange(s.size), np.log(s), 1)[0] * months_per_year)


def real_value_loss(extra_inflation: float, years: float) -> float:
    """Share of a nominal position's real value lost to `extra_inflation` a year over `years`."""
    if not math.isfinite(extra_inflation) or extra_inflation <= -1:
        raise ValueError(f"extra_inflation must be finite and above -1, got {extra_inflation}")
    if not math.isfinite(years) or years < 0:
        raise ValueError(f"years must be finite and non-negative, got {years}")
    return float(1.0 - (1.0 + extra_inflation) ** (-years))


def _ratio(num: float, den: float) -> float:
    return float(num / den) if den > 0 else math.nan


def credit_summary(records: list[MonthRecord]) -> dict[str, float]:
    """Credit scorecard over a run; NaN where a denominator is 0.

    `hh_chargeoff_rate` counts all household charge-offs, including write-offs at death.
    Debt-service ratios pool, over months, debtors (household debt > 0) with expected
    income > 0.
    """
    ms = [_monetary(r) for r in records]
    sum_ = lambda name: float(sum(getattr(m, name) for m in ms))
    dsr = []
    for m in ms:
        ok = (m.agent_debt > 0) & (m.agent_income > 0)
        dsr.append(m.agent_instalments[ok] / m.agent_income[ok])
    dsr = np.concatenate(dsr) if dsr else np.array([])
    wo = [(m.firm_write_offs + m.hh_write_offs) / m.loans for m in ms if m.loans > 0]
    ltm = [m.loans / m.money_stock for m in ms if m.money_stock > 0]
    cap = [m.bank_equity / m.loans for m in ms if m.loans > 0]
    nan = math.nan
    return {
        "firms_with_loan_share": _ratio(sum_("firms_with_loan"), sum_("firms")),
        "households_with_debt_share": _ratio(
            sum_("households_with_debt"), sum(r.agent_money.size for r in records)),
        "firm_default_rate": _ratio(sum_("firm_defaults"), sum_("firms_with_loan")),
        "hh_chargeoff_rate": _ratio(sum_("hh_chargeoffs"), sum_("households_with_debt")),
        "write_offs_to_loans": float(np.mean(wo)) if wo else nan,
        "median_dsr": float(np.median(dsr)) if dsr.size else nan,
        "share_dsr_above_40": float(np.mean(dsr > 0.4)) if dsr.size else nan,
        "loans_to_money": float(np.mean(ltm)) if ltm else nan,
        "capital_ratio": float(np.mean(cap)) if cap else nan,
        "bank_failures": sum_("bank_failures"),
    }


def capitalist_closure_rate(records: list[MonthRecord]) -> float:
    """Capitalist heads present in a month and absent the next, over capitalist firm-months
    (months with a successor); NaN if there are none."""
    closed = months = 0
    for a, b in zip(records[:-1], records[1:]):
        present = a.firm_type == CAPITALIST
        months += int(present.sum())
        closed += int((present & (b.firm_type != CAPITALIST)).sum())
    return _ratio(closed, months)


def paired_gains(treated: list[MonthRecord], control: list[MonthRecord],
                 start: int, end: int) -> dict:
    """Gain of agent i: change in real net wealth from record `start` to `end` in the
    treated run minus the same in the control run.

    `"decile"` is 10 means by decile of control real net wealth at `start` (lowest first;
    NaN for an empty decile); `"class"` means keyed `capitalists`, `workers`, `unemployed`
    by class at `start` in the control run (NaN for an empty class).
    """
    for name, i in (("start", start), ("end", end)):
        if not 0 <= i < min(len(treated), len(control)):
            raise ValueError(f"{name} must index both runs, got {i}")
    gain = (real_net_wealth(treated[end]) - real_net_wealth(treated[start])) - (
        real_net_wealth(control[end]) - real_net_wealth(control[start]))
    order = np.argsort(real_net_wealth(control[start]), kind="stable")
    deciles = [float(gain[g].mean()) if g.size else math.nan
               for g in np.array_split(order, 10)]
    cls = control[start].agent_class
    by_class = {}
    for name, c in (("capitalists", CAPITALISTS), ("workers", WORKERS),
                    ("unemployed", UNEMPLOYED)):
        by_class[name] = float(gain[cls == c].mean()) if np.any(cls == c) else math.nan
    return {"decile": deciles, "class": by_class}


def _staying_workers(records: list, t: int) -> np.ndarray:
    """Agents who are workers at the end of records t - 1 and t with the same `agent_firm`,
    that firm not a co-op at t (these read only class, firm and firm type)."""
    a, b = records[t - 1], records[t]
    firm = np.asarray(b.agent_firm)
    same = ((np.asarray(a.agent_class) == WORKERS) & (np.asarray(b.agent_class) == WORKERS)
            & (np.asarray(a.agent_firm) == firm) & (firm >= 0))
    ftype = np.asarray(b.firm_type)
    same[same] = ftype[firm[same]] != COOPERATIVE
    return same


def zero_wage_share(records: list) -> float:
    """Among worker-months where agent i is a worker at the end of months t - 1 and t with
    the same `agent_firm`, that firm not a co-op, the share with `agent_wage_income == 0`
    in month t. NaN if there are none."""
    zero = months = 0
    for t in range(1, len(records)):
        stay = _staying_workers(records, t)
        months += int(stay.sum())
        zero += int((stay & (np.asarray(records[t].agent_wage_income) == 0)).sum())
    return _ratio(zero, months)


def zero_wage_run_share(records: list, months: int = 3) -> float:
    """Share of the worker-months of `zero_wage_share` that are the `months`-th or later in
    a row of records (record 0 included) in which the agent was a worker of the same firm with
    zero wage income. NaN if there are no such worker-months."""
    if isinstance(months, bool) or not isinstance(months, (int, np.integer)) or months < 1:
        raise ValueError(f"months must be a positive integer, got {months!r}")
    if not records:
        return math.nan

    def zero_worker(r) -> np.ndarray:
        return (np.asarray(r.agent_class) == WORKERS) & (np.asarray(r.agent_wage_income) == 0)

    run = zero_worker(records[0]).astype(np.int64)
    long = total = 0
    for t in range(1, len(records)):
        now = zero_worker(records[t])
        same = np.asarray(records[t].agent_firm) == np.asarray(records[t - 1].agent_firm)
        run = np.where(now, np.where(same & (run > 0), run + 1, 1), 0)
        stay = _staying_workers(records, t)
        total += int(stay.sum())
        long += int((stay & (run >= months)).sum())
    return _ratio(long, total)


def capitalist_median_life(records: list) -> float:
    """Median length, in records, of completed spells of `firm_type[head] == CAPITALIST`,
    leaving out spells cut by the first or the last record. NaN if there are none."""
    if not records:
        return math.nan
    cap = np.array([np.asarray(r.firm_type) == CAPITALIST for r in records])
    lives = []
    for column in cap.T:
        edges = np.diff(np.concatenate(([0], column.astype(np.int8), [0])))
        starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
        for s, e in zip(starts, ends):
            if s > 0 and e < len(records):
                lives.append(e - s)
    return float(np.median(lives)) if lives else math.nan

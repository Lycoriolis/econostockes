"""Seed-0 diagnostics and one-seed variants of the capital experiment, plan A: the figures
docs/results/10-capital-a.md marks "diagnostic, seed 0" and "variant, seed 0", which are not in
`capital_a.json`.

Seed 0 of seven arms of `experiments.money.capital_a` (`ARMS`) is run again exactly as the experiment
runs it (its `arm_config`, `_build`, `_instrument_gate` and `_row`), with the month-end records
kept and wrappers that only read around the economy's methods:

- `_firm_founded`: the founder's money net of household debt and the wage unit at a founding;
- `_activate`, `_hire`, `_add_goods`: the units made in an activation with a hire, and all units;
- `_firm_default`: every write-off at step 10, whether the firm had ended, and its month's
  revenue and wages paid;
- `_close_firm`: every closure at step 10b, with the terms of the exit tests;
- `_wanted_units`: every firm-month that wants units at step 7b (below the band and through
  the return gate), with the owner's money, wage reserve and budget and the price.

`rows[arm]` is the wrapped run's row; `checks.rows_match_capital_a` is true when every row
equals the same arm's row of that seed in the `capital_a.json` beside the output, so the
wrappers change nothing (null when that file is absent or of another size).

`diagnostics[arm]`, over the window (step months from the discard on; a month here is a step
month, `MonthRecord.month` - 1; "window-born" is a firm founded in the window; <w> is the mean
wage `Economy._two_avg_wage` / 2 at the month end):

- `founding_month_ends`: window-born firms ended in the month they were founded, by cause;
- `exits_by_age_3`: of the ended window-born firms, those ended by age 3;
- `founders`: at window foundings, money net of household debt in mean wages (median, number
  below 2) and in coins;
- `window`: the wage bill over revenue (`MonthRecord.wage_bill` and `revenue`, sums over the
  window and over its last 60 months), the wage bill over the workers' month ends, <w> (window,
  first and last 60 months), the mean price level, the units made a month (all, and those of
  an activation in which the producer is hired), the workers at the month end, the goods sold
  a month, and the defaulting firms (`firm_defaults` of the monetary record, summed);
- `one_worker`: firm-months of window-born firms with one worker at the month end, the
  founding month left out: revenue - wages paid (mean, sd) and the sd of each term;
- `staffed_transitions`: staffed capitalist firms at a window month end (the last one left
  out) and those that are not the same staffed firm at the next month end;
- `dormant_spells`: runs of month ends at which the same capitalist firm has no staff, with a
  month end in the window, and those followed by the same firm with staff;
- `closures`: step-10b closures of window-born firms by age and, by cause, what the owner and
  the firm held when the test ran;
- `voluntary_at_age_5`: of the voluntary closures at age 5, the founding month's wages paid
  and revenue, and the revenue at ages 4 and 5;
- `first_month_end`: window-born firms alive at the end of their founding month, and those
  with no staff then;
- `ledger_by_age`: at each age 0-12, over the months from the founding to the closing month,
  the mean of revenue - wages paid and of the owner's money at the month end;
- `defaults`: write-offs, those of firms that had ended, and the wages those firms paid;
- `wanting`: the firm-months that want units against the money, reserve and budget.

`variants[name]`: seed 0 of an arm with one setting of its `MoneyConfig` or `CapitalConfig`
changed (`VARIANTS`), run as the experiment runs an arm; `row` is the arm's standard row.
`head_debt`: debt is per head, not per firm, so a head that refounds could be closed as
"default" for its predecessor's called line; the `capital` arm is run for 150 months on seeds 0
and 1, and the "default" exits within a month of the same head's previous exit are counted.

Usage: uv run python -m experiments.money.capital_a_diagnostics [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import math
import pathlib
import time
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import numpy as np

from econostockes.firm_measures import firm_spells
from econostockes.record import WORKERS
from econostockes.system import CAPITALIST
from experiments.money import capital_a
from experiments.money.capital_a import FULL, QUICK
from experiments.money.money_smoke import _clean, _nanmean
from experiments.common import add_common_args, log

ARMS = ("base", "steady", "exit", "exit_steady", "capital", "capital_steady",
        "capital_last_worker")
SEED = 0
# name: (arm, changed MoneyConfig fields, changed CapitalConfig fields)
VARIANTS = {
    "exit_no_wage_slack": ("exit", {"wage_slack_beta": 0.0}, {}),
    "exit_fixed_rate": ("exit", {"policy_rate_rule": "fixed", "policy_rate": 0.02}, {}),
    "capital_no_buffer": ("capital", {}, {"cash_buffer_months": 0}),
    "capital_no_gate": ("capital", {}, {"return_gate": False}),
    "capital_no_growth_cap": ("capital", {}, {"max_capital_growth": None}),
}
HEAD_DEBT_ARM = "capital"
HEAD_DEBT_MONTHS = 150
HEAD_DEBT_SEEDS = (0, 1)
LEDGER_AGES = range(13)
EDGE = 60  # months of the window's first and last stretch


class Panel(NamedTuple):
    """Month-end arrays of the records, [step month, agent]: the founding month of the firm the
    agent heads (-1 for none), its staff, its type, and the agent's revenue, wages paid and
    money that month."""
    born: np.ndarray
    staff: np.ndarray
    firm_type: np.ndarray
    revenue: np.ndarray
    wages: np.ndarray
    money: np.ndarray


class Founding(NamedTuple):
    """A capitalist firm's founding: the founder's money net of household debt, and twice the
    mean wage, then."""
    month: int
    net_money: int
    two_avg_wage: int


class Default(NamedTuple):
    """One write-off at step 10: whether the head's firm had ended, and the head's revenue and
    wages paid that month."""
    month: int
    ended: bool
    revenue: int
    wages: int


class Closure(NamedTuple):
    """A closure at step 10b, read before the firm closes."""
    month: int
    head: int
    born: int
    cause: str
    staff: int
    firm_owed: int
    money: int
    household_debt: int
    household_loan: bool
    net_worth: int
    two_avg_wage: int


class Order(NamedTuple):
    """A firm that wants `units` at step 7b, before any purchase: the last price at its market,
    the owner's money, wage reserve and investment budget, and the units installed."""
    month: int
    units: int
    price: float
    money: int
    reserve: int
    budget: int
    installed: int


def _mean(values) -> float:
    a = np.asarray(values, dtype=float)
    return float(a.mean()) if a.size else math.nan


def _median(values) -> float:
    a = np.asarray(values, dtype=float)
    return float(np.median(a)) if a.size else math.nan


def _sd(values) -> float:
    a = np.asarray(values, dtype=float)
    return float(a.std(ddof=1)) if a.size > 1 else math.nan


def founding_month_ends(spells) -> dict:
    """Of the window-born firms (`firm_spells`), those ended in the month they were founded."""
    causes: dict[str, int] = {}
    for _, born, end, cause in spells:
        if end is not None and end == born:
            causes[cause] = causes.get(cause, 0) + 1
    return {"entrants": len(spells), "n": sum(causes.values()), "by_cause": causes}


def exits_by_age(spells, age: int) -> dict:
    """Of the ended window-born firms, those ended at `age` months or before."""
    ages = [end - born for _, born, end, _ in spells if end is not None]
    return {"exits": len(ages), "n": sum(a <= age for a in ages)}


def dormant_spells(panel: Panel, start: int) -> dict:
    """Runs of month ends at which the same capitalist firm has no staff, with a month end at
    or after `start`; a run is rehired when the same firm has staff at the month end after
    it."""
    born, staff = panel.born, panel.staff
    dormant = (panel.firm_type == CAPITALIST) & (born >= 0) & (staff == 0)
    same = born[1:] == born[:-1]
    last = dormant.copy()  # the run's last month end
    last[:-1] &= ~(dormant[1:] & same)
    last[:start] = False
    rehired = last[:-1] & same & (staff[1:] > 0)
    return {"spells": int(last.sum()), "rehired": int(rehired.sum())}


def staffed_transitions(panel: Panel, start: int) -> dict:
    """Staffed capitalist firms at a month end from `start` on (the last month left out), and
    those that are not the same firm with staff at the next month end."""
    staffed = (panel.firm_type == CAPITALIST) & (panel.staff > 0)
    now = staffed[start:-1]
    kept = now & staffed[start + 1:] & (panel.born[start + 1:] == panel.born[start:-1])
    return {"staffed": int(now.sum()), "lost": int(now.sum() - kept.sum())}


def one_worker(panel: Panel, start: int) -> dict:
    """Firm-months from `start` on of capitalist firms born at or after `start`, with one
    worker at the month end, the founding month left out: revenue - wages paid."""
    months = np.arange(start, panel.born.shape[0])[:, None]
    born = panel.born[start:]
    mask = ((panel.staff[start:] == 1) & (panel.firm_type[start:] == CAPITALIST)
            & (born >= start) & (born < months))
    revenue = panel.revenue[start:][mask].astype(np.int64)
    wages = panel.wages[start:][mask].astype(np.int64)
    profit = revenue - wages
    return {"n": int(profit.size), "profit_mean": _mean(profit), "profit_sd": _sd(profit),
            "revenue_sd": _sd(revenue), "wages_sd": _sd(wages)}


def first_month_end(spells, panel: Panel) -> dict:
    """Window-born firms alive at the end of their founding month, and those with no staff
    then."""
    alive = [(head, born) for head, born, end, _ in spells if end is None or end > born]
    return {"firms": len(spells), "alive": len(alive),
            "no_staff": sum(int(panel.staff[born, head]) == 0 for head, born in alive)}


def ledger_by_age(spells, panel: Panel, ages) -> list[dict]:
    """Window-born firms, every month from the founding month to the closing month: at each
    age, the mean of revenue - wages paid that month and of the owner's money at its end."""
    months = panel.revenue.shape[0]
    out = []
    for age in ages:
        cells = [(born + age, head) for head, born, end, _ in spells
                 if born + age < months and (end is None or end >= born + age)]
        profit = [int(panel.revenue[c]) - int(panel.wages[c]) for c in cells]
        out.append({"age": int(age), "firm_months": len(cells), "profit": _mean(profit),
                    "owner_money": _mean([int(panel.money[c]) for c in cells])})
    return out


def closure_stats(closures, start: int) -> dict:
    """Closures of firms born at or after `start`: by age (closing month - founding month),
    and by cause what the test saw: firms owing a bank, with no staff, the owner's money in
    mean wages, household loans and debt, net worth."""
    born_in = [c for c in closures if c.born >= start]
    ages = [c.month - c.born for c in born_in]
    out = {"n": len(born_in), "before_age_5": sum(a < 5 for a in ages),
           "at_age_5": sum(a == 5 for a in ages), "at_age_0": sum(a == 0 for a in ages),
           "by_cause": {}}
    for cause in dict.fromkeys(c.cause for c in born_in):
        rows = [c for c in born_in if c.cause == cause]
        out["by_cause"][cause] = {
            "n": len(rows),
            "owing_a_bank": sum(c.firm_owed > 0 for c in rows),
            "no_staff": sum(c.staff == 0 for c in rows),
            "median_money_wages": _median([c.money / (c.two_avg_wage / 2) for c in rows]),
            "household_loan": sum(bool(c.household_loan) for c in rows),
            "mean_household_debt": _mean([c.household_debt for c in rows]),
            "median_net_worth": _median([c.net_worth for c in rows]),
            "at_age_5": sum(c.month - c.born == 5 for c in rows),
        }
    return out


def voluntary_at_age(closures, panel: Panel, start: int, age: int) -> dict:
    """Voluntary closures at `age` of firms born at or after `start`: the mean wages paid and
    revenue of the founding month, and the mean revenue the month before closing and in the
    closing month."""
    rows = [c for c in closures
            if c.born >= start and c.cause == "voluntary" and c.month - c.born == age]
    return {
        "n": len(rows),
        "founding_wages": _mean([int(panel.wages[c.born, c.head]) for c in rows]),
        "founding_revenue": _mean([int(panel.revenue[c.born, c.head]) for c in rows]),
        "revenue_before": _mean([int(panel.revenue[c.month - 1, c.head]) for c in rows]),
        "revenue_at": _mean([int(panel.revenue[c.month, c.head]) for c in rows]),
    }


def founder_stats(foundings, start: int) -> dict:
    """Foundings from `start` on: the founder's money net of household debt, in mean wages
    (two_avg_wage / 2) and in coins."""
    rows = [f for f in foundings if f.month >= start]
    wages = [f.net_money / (f.two_avg_wage / 2) for f in rows]
    return {"n": len(rows), "median_net_wages": _median(wages),
            "below_2_wages": sum(w < 2 for w in wages),
            "median_net_coins": _median([f.net_money for f in rows])}


def default_stats(defaults, start: int) -> dict:
    """Write-offs from `start` on: those of firms that had ended, those of them with no
    revenue that month, and the mean wages paid that month."""
    rows = [d for d in defaults if d.month >= start]
    ended = [d for d in rows if d.ended]
    return {"write_offs": len(rows), "by_ended_firms": len(ended),
            "ended_zero_revenue": sum(d.revenue == 0 for d in ended),
            "mean_wages_paid": _mean([d.wages for d in rows]),
            "mean_wages_paid_ended": _mean([d.wages for d in ended])}


def wanting_stats(orders, start: int) -> dict:
    """Firm-months from `start` on that want units: the order's cost ceil(units x price)
    against the owner's money, wage reserve and investment budget."""
    rows = [o for o in orders if o.month >= start]
    cost = [math.ceil(o.units * o.price) for o in rows]
    return {
        "n": len(rows),
        "median_units": _median([o.units for o in rows]),
        "median_cost": _median(cost),
        "median_money": _median([o.money for o in rows]),
        "median_reserve": _median([o.reserve for o in rows]),
        "money_below_reserve": sum(o.money < o.reserve for o in rows),
        "budget_zero": sum(o.budget == 0 for o in rows),
        "budget_below_price": sum(o.budget < o.price for o in rows),
        "budget_covers_order": sum(o.budget >= c for o, c in zip(rows, cost)),
        "median_cost_over_money": _median([c / o.money for o, c in zip(rows, cost)
                                           if o.money > 0]),
        "none_installed": sum(o.installed == 0 for o in rows),
    }


def default_after_exit(exits) -> dict:
    """Exits (head, month, cause) in the order they happened: the "default" exits, and those
    within a month of the same head's previous exit."""
    last: dict[int, int] = {}
    total = close = 0
    for head, month, cause in exits:
        if cause == "default":
            total += 1
            close += head in last and month - last[head] <= 1
        last[head] = month
    return {"default_exits": total, "within_a_month": close}


def window_stats(months: dict, start: int, edge: int = EDGE) -> dict:
    """From per-month lists, over the months from `start` on: sums over sums for the wage
    share and the wage per worker, monthly means for the rest; `edge` months for the first and
    last stretch."""
    w = {key: np.asarray(values[start:], dtype=float) for key, values in months.items()}
    wage = w["two_avg_wage"] / 2
    return {
        "wage_share": float(w["wage_bill"].sum() / w["revenue"].sum()),
        "wage_share_last": float(w["wage_bill"][-edge:].sum() / w["revenue"][-edge:].sum()),
        "wage_per_worker": float(w["wage_bill"].sum() / w["workers"].sum()),
        "mean_wage": _mean(wage),
        "mean_wage_first": _mean(wage[:edge]),
        "mean_wage_last": _mean(wage[-edge:]),
        "mean_price": _nanmean(w["price"]),
        "units_month": _mean(w["units"]),
        "hire_units_month": _mean(w["hire_units"]),
        "workers_month_end": _mean(w["workers"]),
        "goods_sold_month": _mean(w["goods_sold"]),
        "defaulting_firms": int(w["firm_defaults"].sum()),
    }


class _Probe:
    """The read-only wrappers of one economy and what they noted."""

    def __init__(self, economy) -> None:
        self.economy = economy
        self.foundings: list[Founding] = []
        self.defaults: list[Default] = []
        self.closures: list[Closure] = []
        self.orders: list[Order] = []
        self.months: dict[str, list] = {key: [] for key in (
            "wage_bill", "revenue", "workers", "two_avg_wage", "price", "goods_sold", "units",
            "hire_units", "firm_defaults")}
        self._units = self._hire_units = 0
        self._active = False  # inside an activation
        self._hired = False  # the activation hired
        self._made = 0  # units the activation made
        for name in ("_firm_founded", "_hire", "_add_goods", "_activate", "_firm_default",
                     "_close_firm", "_wanted_units"):
            setattr(economy, name, getattr(self, name)(getattr(economy, name)))

    def _firm_founded(self, inner):
        eco = self.economy

        def noted(head):
            if eco.firm_type[head] == CAPITALIST:
                self.foundings.append(Founding(
                    int(eco.month), int(eco.money[head]) - int(eco._household_debt(head)),
                    int(eco._two_avg_wage)))
            return inner(head)
        return noted

    def _hire(self, inner):
        def noted(employer, worker):
            self._hired = True
            return inner(employer, worker)
        return noted

    def _add_goods(self, inner):
        def noted(owner, firm_type, units):
            self._units += int(units)
            if self._active:
                self._made += int(units)
            return inner(owner, firm_type, units)
        return noted

    def _activate(self, inner):
        def noted(a):
            self._active, self._hired, self._made = True, False, 0
            out = inner(a)
            self._active = False
            if self._hired:
                self._hire_units += self._made
            return out
        return noted

    def _firm_default(self, inner):
        eco = self.economy

        def noted(head, ban, b):
            self.defaults.append(Default(
                int(eco.month), bool(eco.firm_type[head] != CAPITALIST),
                int(eco._agent_revenue[head]), int(eco._agent_wages_paid[head])))
            return inner(head, ban, b)
        return noted

    def _close_firm(self, inner):
        eco = self.economy

        def noted(head, cause):
            self.closures.append(Closure(
                int(eco.month), int(head), int(eco._founded_month[head]), cause,
                len(eco._staff[head]), int(eco._firm_owed(head)), int(eco.money[head]),
                int(eco._household_debt(head)), bool(eco._has_hh_loan(head)),
                int(eco._net_worth(head)), int(eco._two_avg_wage)))
            return inner(head, cause)
        return noted

    def _wanted_units(self, inner):
        eco = self.economy

        def noted(head, staff_sum, k):
            units = inner(head, staff_sum, k)
            if units > 0:
                self.orders.append(Order(
                    int(eco.month), int(units), float(eco.last_price[int(eco.home[head])]),
                    int(eco.money[head]), int(eco._wage_reserve(head)),
                    int(eco._investment_budget(head)), int(eco.capital_units(head))))
            return units
        return noted

    def month_end(self, rec) -> None:
        m = self.months
        m["wage_bill"].append(int(rec.wage_bill))
        m["revenue"].append(int(rec.revenue))
        m["workers"].append(int(rec.class_counts[:, WORKERS].sum()))
        m["two_avg_wage"].append(int(self.economy._two_avg_wage))
        m["price"].append(float(rec.monetary.price_level))
        m["goods_sold"].append(int(np.sum(rec.goods_sold)))
        m["units"].append(self._units)
        m["hire_units"].append(self._hire_units)
        m["firm_defaults"].append(int(rec.monetary.firm_defaults))
        self._units = self._hire_units = 0


def _simulate(arm: str, seed: int, size: dict, money_kw: dict, capital_kw: dict,
              probed: bool) -> tuple[dict, list, _Probe | None]:
    """`capital_a._run_one` for one arm and seed, with the changed settings and, if `probed`,
    the wrappers: the row, the records and the probe."""
    econ, money, banking, capital = capital_a.arm_config(arm)
    money = dataclasses.replace(money, **money_kw)
    capital = dataclasses.replace(capital, **capital_kw)
    economy = capital_a._build(seed, size, econ, money, banking, capital)
    gate = capital_a._instrument_gate(economy, money)
    probe = _Probe(economy) if probed else None
    records, capital_gaps = [], []
    for month in range(size["months"]):
        records.append(economy.step_month())
        capital_gaps.append(int(economy.capital_identity_gap()))
        if month < size["discard"]:
            gate[-1] = []
        gate.append([])
        if probe is not None:
            probe.month_end(records[-1])
    row = capital_a._row(records, size["discard"], gate[size["discard"]:-1],
                         records[0].monetary.banks is not None)
    row["max_abs_capital_gap"] = max(abs(g) for g in capital_gaps)
    return row, records, probe


def _panel(records) -> Panel:
    stack = lambda get: np.stack([np.asarray(get(r)) for r in records])
    return Panel(stack(lambda r: r.capital.born), stack(lambda r: r.capital.staff),
                 stack(lambda r: r.firm_type), stack(lambda r: r.agent_revenue),
                 stack(lambda r: r.agent_wages_paid), stack(lambda r: r.agent_money))


def run_arm(task: tuple) -> dict:
    """Seed `seed` of `arm` with the wrappers: the experiment's row and the diagnostics."""
    arm, seed, size = task
    started = time.perf_counter()
    row, records, probe = _simulate(arm, seed, size, {}, {}, True)
    start = size["discard"]
    spells = firm_spells(records, start)
    panel = _panel(records)
    diagnostics = {
        "founding_month_ends": founding_month_ends(spells),
        "exits_by_age_3": exits_by_age(spells, 3),
        "founders": founder_stats(probe.foundings, start),
        "window": window_stats(probe.months, start),
        "one_worker": one_worker(panel, start),
        "staffed_transitions": staffed_transitions(panel, start),
        "dormant_spells": dormant_spells(panel, start),
        "closures": closure_stats(probe.closures, start),
        "voluntary_at_age_5": voluntary_at_age(probe.closures, panel, start, 5),
        "first_month_end": first_month_end(spells, panel),
        "ledger_by_age": ledger_by_age(spells, panel, LEDGER_AGES),
        "defaults": default_stats(probe.defaults, start),
        "wanting": wanting_stats(probe.orders, start),
    }
    return {"row": row, "diagnostics": diagnostics, "seconds": time.perf_counter() - started}


def run_variant(task: tuple) -> dict:
    """Seed `seed` of `arm` with the given `MoneyConfig` and `CapitalConfig` fields changed,
    run as the experiment runs an arm: its row."""
    arm, money_kw, capital_kw, seed, size = task
    started = time.perf_counter()
    row, _, _ = _simulate(arm, seed, size, money_kw, capital_kw, False)
    return {"row": row, "seconds": time.perf_counter() - started}


def _run_exits(task: tuple) -> dict:
    """Every exit (head, month, cause) of the `capital` arm on one seed, in order."""
    seed, size = task
    started = time.perf_counter()
    econ, money, banking, capital = capital_a.arm_config(HEAD_DEBT_ARM)
    economy = capital_a._build(seed, size, econ, money, banking, capital)
    exits = []
    for _ in range(size["months"]):
        rec = economy.step_month()
        exits += [(int(head), int(month), cause) for head, _, month, cause, _ in
                  rec.capital.exits]
    return {"exits": exits, "seconds": time.perf_counter() - started}


def _run_task(task: tuple) -> dict:
    kind, *rest = task
    return {"arm": run_arm, "variant": run_variant, "exits": _run_exits}[kind](tuple(rest))


def _rows_match(path: pathlib.Path, rows: dict, size: dict, seed: int = SEED) -> bool | None:
    """Whether every wrapped row equals the same arm's row of `seed` in the experiment's JSON
    at `path`; None when that file is absent, of another size or without the seed or the
    arms."""
    if not path.exists():
        return None
    ref = json.loads(path.read_text())
    arms = [arm for arm in rows if arm in ref["rows"]]
    if ref["size"] != size or seed not in ref["seeds"] or not arms:
        return None
    index = ref["seeds"].index(seed)
    return all(_clean(rows[arm]) == ref["rows"][arm][index] for arm in arms)


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False, workers: int = 1,
                   arms: tuple[str, ...] | None = None,
                   variants: tuple[str, ...] | None = None) -> dict:
    """Run seed 0 of every arm with the wrappers, every variant, and the head-debt runs (when
    `capital` is among the arms); write `capital_a_diagnostics.json` into `out_dir`. `workers`
    processes run in parallel; results do not depend on it."""
    size = QUICK if quick else FULL
    arms = ARMS if arms is None else tuple(arms)
    for arm in arms:
        capital_a.arm_config(arm)
    variants = tuple(VARIANTS) if variants is None else tuple(variants)
    for name in variants:
        if name not in VARIANTS:
            raise ValueError(f"variant must be one of {tuple(VARIANTS)}, got {name!r}")
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    short = {**size, "months": min(HEAD_DEBT_MONTHS, size["months"])}
    tasks = {f"{arm}/{SEED}": ("arm", arm, SEED, size) for arm in arms}
    tasks |= {f"{name}/{SEED}": ("variant", *VARIANTS[name], SEED, size) for name in variants}
    if HEAD_DEBT_ARM in arms:
        tasks |= {f"head_debt/{seed}": ("exits", seed, short) for seed in HEAD_DEBT_SEEDS}
    outputs = {}
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for name, out in zip(tasks, pool.map(_run_task, tasks.values())):
                outputs[name] = out
                log(f"{name}: {out['seconds']:.1f} s "
                    f"({time.perf_counter() - started:.0f} s elapsed)")
    else:
        for name, task in tasks.items():
            outputs[name] = _run_task(task)
            log(f"{name}: {outputs[name]['seconds']:.1f} s")
    rows = {arm: outputs[f"{arm}/{SEED}"]["row"] for arm in arms}
    head_debt = None
    if HEAD_DEBT_ARM in arms:
        counts = [default_after_exit(outputs[f"head_debt/{seed}"]["exits"])
                  for seed in HEAD_DEBT_SEEDS]
        head_debt = {"arm": HEAD_DEBT_ARM, "months": short["months"], "seeds": HEAD_DEBT_SEEDS,
                     **{key: sum(c[key] for c in counts) for key in counts[0]}}
    result = _clean({
        "size": size, "seed": SEED, "window": [size["discard"], size["months"]], "arms": arms,
        "rows": rows,
        "diagnostics": {arm: outputs[f"{arm}/{SEED}"]["diagnostics"] for arm in arms},
        "variants": {name: {"arm": VARIANTS[name][0], "money": VARIANTS[name][1],
                            "capital": VARIANTS[name][2],
                            "row": outputs[f"{name}/{SEED}"]["row"]} for name in variants},
        "head_debt": head_debt,
        "checks": {"rows_match_capital_a": _rows_match(out_dir / "capital_a.json", rows, size)},
        "run_seconds": {name: out["seconds"] for name, out in outputs.items()},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "capital_a_diagnostics.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

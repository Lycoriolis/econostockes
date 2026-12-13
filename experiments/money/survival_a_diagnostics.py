"""Seed-0 diagnostics of the firm-survival experiment, plan A: the figures
docs/results/11-survival-a.md marks "diagnostic, seed 0", which are not in `survival_a.json`.

Seed 0 of six arms of `experiments.money.survival_a` (`ARMS`) is run again exactly as the experiment
runs it (its `arm_config`, `_build`, the monthly checks of `_simulate`, and `_row`), with the
employer of every agent read before and after each month and wrappers that only read around
the economy's methods:

- `_fire_chosen`: the workers F1 fires at an activation;
- `_lay_off`: the workers laid off at step 6c (under `firm_books`);
- `_pay_firm_claims` with `cash` false: a call on the owner's guarantee when a firm that owes
  a bank closes, with the owner's money, household debt and money net of it before the call
  and the coins the call takes from the owner.

`rows[arm]` is the wrapped run's row; `checks.rows_match_survival_a` is true when every row
equals the same arm's row of that seed in the `survival_a.json` beside the output, so the
wrappers change nothing (null when that file is absent or of another size).

`diagnostics[arm]` (the window is the step months from the discard on):

- `separations`, over the window: `employed_start` the agents with an employer at the start
  of each month, summed, and as shares of it the F1 firings, the 6c layoffs, the records'
  job-to-job moves and arrears quits, and `employer_changed`, the workers employed at a
  month's start whose employer at its end differs (closures included; a worker fired and
  rehired by the same firm within the month is not counted, so it can be below the sum);
- `guarantee`: the calls of the whole run (`run`) and of the window (`window`): their number,
  those where the owner's money exceeds its household debt, and the sums of the owners' money,
  of their household debt and of the coins paid;
- `blocks`: means over five consecutive blocks of the window (48 months each at full size)
  of the workers (class count), the unemployed job seekers (NaN without `wage_search`), the
  posted wage of the employed (the mean over the workers of capitalist firms of their
  employer's posted wage; NaN without `posted_wage`) and the price level.

Usage: uv run python -m experiments.money.survival_a_diagnostics [--quick] [--workers 8] [--out results]
"""

import argparse
import json
import math
import pathlib
import time
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import numpy as np

from econostockes.record import WORKERS
from econostockes.system import CAPITALIST
from experiments.money import survival_a
from experiments.money.capital_a import FULL, QUICK
from experiments.money.capital_a_diagnostics import _rows_match
from experiments.money.money_smoke import _clean, _nanmean
from experiments.common import add_common_args, log

ARMS = ("search", "wages", "wages_taylor", "books", "books_guarantee", "books_only")
SEED = 0
BLOCKS = 5
_FLOWS = ("fired_f1", "laid_off_6c", "job_to_job", "arrears_quits", "employer_changed")


class Call(NamedTuple):
    """A call on the guarantee: the owner's money, household debt and money net of it before
    the call, and the coins the call took from the owner."""
    month: int
    owner_money: int
    household_debt: int
    net_money: int
    paid: int


def changed_employer(before: np.ndarray, after: np.ndarray) -> int:
    """Agents with an employer in `before` whose employer in `after` differs (none counts)."""
    return int(((before >= 0) & (after != before)).sum())


def separation_shares(months: dict, start: int) -> dict:
    """From per-month lists, over the months from `start` on: employment at the month start
    summed, and each flow's sum as a share of it."""
    employed = int(sum(months["employed_start"][start:]))
    return {"employed_start": employed,
            **{key: sum(months[key][start:]) / employed for key in _FLOWS}}


def guarantee_stats(calls, start: int = 0) -> dict:
    """The calls from month `start` on: their number, those with the owner's money above its
    household debt, and the sums of the owners' money, household debt and coins paid."""
    rows = [c for c in calls if c.month >= start]
    return {"calls": len(rows), "owner_net_positive": sum(c.net_money > 0 for c in rows),
            "owner_money": sum(c.owner_money for c in rows),
            "household_debt": sum(c.household_debt for c in rows),
            "paid": sum(c.paid for c in rows)}


def block_means(values, start: int, blocks: int = BLOCKS) -> list[float]:
    """The means of `blocks` consecutive blocks of the months from `start` on (the first
    blocks a month longer when the window does not divide); months with no value skipped."""
    window = np.asarray(values[start:], dtype=float)
    return [_nanmean(block) for block in np.array_split(window, blocks)]


def posted_wage_of_employed(employer: np.ndarray, firm_type: np.ndarray,
                            posted_wage: np.ndarray) -> float:
    """The mean over the workers of capitalist firms of their employer's posted wage; NaN
    with none."""
    heads = employer[employer >= 0]
    wages = posted_wage[heads[firm_type[heads] == CAPITALIST]]
    return float(wages.mean()) if wages.size else math.nan


class _Probe:
    """The read-only wrappers of one economy and what they and the records say each month."""

    def __init__(self, economy, sv) -> None:
        self.economy, self.sv = economy, sv
        self.calls: list[Call] = []
        self.months: dict[str, list] = {key: [] for key in (
            "employed_start", *_FLOWS, "workers", "job_seekers", "posted_wage_employed",
            "price")}
        self._fired = self._laid_off = 0
        self._before = economy.employer.copy()
        for name in ("_fire_chosen", "_lay_off", "_pay_firm_claims"):
            setattr(economy, name, getattr(self, name)(getattr(economy, name)))

    def _fire_chosen(self, inner):
        def noted(a, staff, u):
            self._fired += int(u)
            return inner(a, staff, u)
        return noted

    def _lay_off(self, inner):
        def noted(head, u):
            self._laid_off += int(u)
            return inner(head, u)
        return noted

    def _pay_firm_claims(self, inner):
        eco = self.economy

        def noted(head, lenders, funds, cash, written):
            if cash:  # the firm's own cash, not the guarantee
                return inner(head, lenders, funds, cash, written)
            money = int(eco.money[head])
            debt = int(eco._household_debt(head)) if eco._hh_credit_on else 0
            net = int(eco._owner_net_money(head))
            out = inner(head, lenders, funds, cash, written)
            self.calls.append(Call(int(eco.month), money, debt, net,
                                   money - int(eco.money[head])))
            return out
        return noted

    def month_start(self) -> None:
        self._before = self.economy.employer.copy()
        self._fired = self._laid_off = 0

    def month_end(self, rec) -> None:
        eco, m, s = self.economy, self.months, rec.survival
        m["employed_start"].append(int((self._before >= 0).sum()))
        m["fired_f1"].append(self._fired)
        m["laid_off_6c"].append(self._laid_off)
        m["job_to_job"].append(int(s.job_to_job))
        m["arrears_quits"].append(int(s.arrears_quits))
        m["employer_changed"].append(changed_employer(self._before, eco.employer))
        m["workers"].append(int(rec.class_counts[:, WORKERS].sum()))
        m["job_seekers"].append(int(s.searching_unemployed) if self.sv.wage_search
                                else math.nan)
        m["posted_wage_employed"].append(
            posted_wage_of_employed(eco.employer, eco.firm_type, np.asarray(s.posted_wage))
            if self.sv.posted_wage else math.nan)
        m["price"].append(float(rec.monetary.price_level))


def run_arm(task: tuple) -> dict:
    """Seed `seed` of `arm` with the wrappers, as `survival_a._run_one` runs it (the loop of
    its `_simulate`): the experiment's row and the diagnostics."""
    arm, seed, size = task
    started = time.perf_counter()
    start = size["discard"]
    econ, money, banking, capital, sv = survival_a.arm_config(arm)
    economy = survival_a._build(seed, size, econ, money, banking, capital, sv)
    probe = _Probe(economy, sv)
    records, stakes = [], []
    gaps = {"capital": 0, "firm_cash": 0, "pool": 0}
    for month in range(size["months"]):
        probe.month_start()
        rec = economy.step_month()
        records.append(rec)
        gaps["capital"] = max(gaps["capital"], abs(int(economy.capital_identity_gap())))
        gaps["firm_cash"] = max(gaps["firm_cash"], abs(int(rec.survival.firm_cash_gap)),
                                abs(int(economy.firm_cash_gap())))
        gaps["pool"] = max(gaps["pool"], survival_a._pool_gap(economy, rec))
        if month >= start and sv.firm_books:
            stakes += survival_a._stakes(economy, rec)
        probe.month_end(rec)
    row = survival_a._row(records, start, sv, stakes, records[0].monetary.banks is not None)
    for k, g in gaps.items():
        row[f"max_abs_{k}_gap"] = g
    diagnostics = {
        "separations": separation_shares(probe.months, start),
        "guarantee": {"run": guarantee_stats(probe.calls),
                      "window": guarantee_stats(probe.calls, start)},
        "blocks": {key: block_means(probe.months[key], start)
                   for key in ("workers", "job_seekers", "posted_wage_employed", "price")},
    }
    return {"row": row, "diagnostics": diagnostics, "seconds": time.perf_counter() - started}


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run seed 0 of every arm with the wrappers; write `survival_a_diagnostics.json` into
    `out_dir`. `workers` processes run in parallel; results do not depend on it."""
    size = QUICK if quick else FULL
    arms = ARMS if arms is None else tuple(arms)
    for arm in arms:
        survival_a.arm_config(arm)
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    tasks = [(arm, SEED, size) for arm in arms]
    outputs = {}
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for arm, out in zip(arms, pool.map(run_arm, tasks)):
                outputs[arm] = out
                log(f"{arm} seed {SEED}: {out['seconds']:.1f} s "
                    f"({time.perf_counter() - started:.0f} s elapsed)")
    else:
        for arm, task in zip(arms, tasks):
            outputs[arm] = run_arm(task)
            log(f"{arm} seed {SEED}: {outputs[arm]['seconds']:.1f} s")
    rows = {arm: outputs[arm]["row"] for arm in arms}
    result = _clean({
        "size": size, "seed": SEED, "window": [size["discard"], size["months"]], "arms": arms,
        "rows": rows,
        "diagnostics": {arm: outputs[arm]["diagnostics"] for arm in arms},
        "checks": {"rows_match_survival_a": _rows_match(out_dir / "survival_a.json", rows,
                                                        size, SEED)},
        "run_seconds": {f"{arm}/{SEED}": outputs[arm]["seconds"] for arm in arms},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "survival_a_diagnostics.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

"""The owner-credit ladder (plan task 5): the 16 plan B and public-finance bases rerun with
three default-off switches turned on one rung at a time, each rung adding one to the one before.

Bases (`BASES`): the pooled plan B arms (`public_finance.POOLED`) and the same arms under
public finance (`<arm>_pf`). Rungs (`RUNGS`), arm = base + rung:
- `""`: the base itself, unchanged (its rows must equal `results/public_finance.json`'s);
- `_legal`: `SurvivalConfig.legal_form` and `guarantee` (the owner pays its household debt from
  the firm);
- `_legal_uw`: plus `MoneyConfig.self_employed_underwriting`;
- `_legal_uw_recap`: plus `BankingConfig.bail_in_amount = "recapitalise"`.
A step is measured against the previous rung (`baseline_of`; rung 0 has none). Each row is plan B's
row plus `credit` (`banking_measures.failure_measures`), and on the `_pf` bases `public_shares`
and `government_spending` in `pool`, as `public_finance._run_one`. Nothing is drawn by the
switches.

Checks: plan B's, `treasury_nonnegative`, and `rung0_matches_public_finance` (every rung-0 row
equals `public_finance.json`'s row of the same arm and seed on the fields both hold; null, with a
logged note, when the file is absent, at another size, or lacks an arm or a seed).

Usage: uv run python -m experiments.money.owner_credit [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import pathlib
import time

from econostockes.banking_measures import failure_measures
from econostockes.survival_measures import public_shares
from experiments.money import public_finance, survival_b
from experiments.money.capital_a import FULL, QUICK, SEEDS
from experiments.money.money_smoke import _clean
from experiments.money.public_finance import _pooled_matches
from experiments.money.several_banks import _flat, _steps, _summary
from experiments.common import add_common_args, log, run_pool

BASES = public_finance.POOLED + tuple(f"{a}_pf" for a in public_finance.POOLED)
RUNGS = ("", "_legal", "_legal_uw", "_legal_uw_recap")
ARMS = tuple(b + r for b in BASES for r in RUNGS)
_RUNG_OF = {b + r: (b, i) for b in BASES for i, r in enumerate(RUNGS)}


def _check(arm: str) -> tuple[str, int]:
    if arm not in _RUNG_OF:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    return _RUNG_OF[arm]


def arm_config(arm: str) -> tuple:
    """(economy keywords, `MoneyConfig`, `BankingConfig`, `CapitalConfig`, `SurvivalConfig`,
    `PolicyConfig`): the base's `public_finance.arm_config` with the switches of its rung on."""
    base, rung = _check(arm)
    econ, money, banking, capital, sv, policy = public_finance.arm_config(base)
    if rung >= 1:
        sv = dataclasses.replace(sv, legal_form=True, guarantee=True)
    if rung >= 2:
        money = dataclasses.replace(money, self_employed_underwriting=True)
    if rung >= 3:
        banking = dataclasses.replace(banking, bail_in_amount="recapitalise")
    return econ, money, banking, capital, sv, policy


def baseline_of(arm: str) -> str | None:
    """The previous rung of the same base; None for rung 0."""
    base, rung = _check(arm)
    return None if rung == 0 else base + RUNGS[rung - 1]


def runs_needed(arms) -> tuple[str, ...]:
    """`arms` with their baselines, recursively, in `ARMS` order."""
    want: set[str] = set()
    for arm in arms:
        while arm is not None and arm not in want:
            want.add(arm)
            arm = baseline_of(arm)
    return tuple(a for a in ARMS if a in want)


def _run_one(task: tuple) -> dict:
    """One arm and seed: plan B's row under the arm's configuration and policy, plus `credit`;
    on a public-finance arm also `public_shares` and `government_spending` in `pool`."""
    arm, seed, size = task
    started = time.perf_counter()
    config = arm_config(arm)
    policy = config[5]
    base = _check(arm)[0].removesuffix("_pf")
    row, _, records = survival_b._plan_b_row(base, seed, size, policy, config=config[:5])
    start = size["discard"]
    row["credit"] = failure_measures(records, start)
    if policy.public_finance:
        window = records[start:]
        row["pool"]["government_spending"] = sum(
            r.survival.government_spending for r in window) / len(window)
        row["public_shares"] = public_shares(records, start)
    return {"row": row, "min_treasury": min(int(r.treasury) for r in records),
            "seconds": time.perf_counter() - started}


def rung0_matches_public_finance(path: pathlib.Path, rows: dict, size: dict) -> bool | None:
    """`public_finance._pooled_matches` pointed at `public_finance.json`: whether every rung-0 row
    (rows[arm][seed]) equals the file's row of the same arm and seed on the fields both hold."""
    return _pooled_matches(path, rows, size, name="rung0_matches_public_finance")


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm (with its baselines) on every seed; write `owner_credit.json` into
    `out_dir` (read `public_finance.json` there for the rung-0 check; never write it)."""
    size = QUICK if quick else FULL
    arms = runs_needed(ARMS if arms is None else tuple(arms))
    seeds = tuple(int(s) for s in seeds)
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    tasks = [(arm, s, size) for arm in arms for s in seeds]
    outputs = run_pool(_run_one, tasks, workers, started)
    by_task = dict(zip(((t[0], t[1]) for t in tasks), outputs))
    rows = {arm: [by_task[(arm, s)]["row"] for s in seeds] for arm in arms}
    summary = {arm: _summary(r) for arm, r in rows.items()}
    steps = {arm: {"arm": arm, "baseline": baseline_of(arm), "diff": "arm - baseline",
                   "fields": _steps(rows[arm], rows[baseline_of(arm)])}
             for arm in arms if baseline_of(arm) in rows}
    flat = [_flat(r) for arm in arms for r in rows[arm]]
    rung0 = {arm: dict(zip(seeds, rows[arm])) for arm in arms if arm in BASES}
    min_treasury = {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["min_treasury"] for t in tasks}
    checks = {
        **survival_b._plan_b_checks(flat),
        "treasury_nonnegative": all(v >= 0 for v in min_treasury.values()),
        "rung0_matches_public_finance": rung0_matches_public_finance(
            out_dir / "public_finance.json", rung0, size),
    }
    result = _clean({
        "size": size, "seeds": seeds, "window": [size["discard"], size["months"]],
        "arms": arms, "baselines": {arm: baseline_of(arm) for arm in arms},
        "policy": {arm: dataclasses.asdict(arm_config(arm)[5]) for arm in arms},
        "money": {arm: dataclasses.asdict(arm_config(arm)[1]) for arm in arms},
        "banking": {arm: dataclasses.asdict(arm_config(arm)[2]) for arm in arms},
        "capital": {arm: dataclasses.asdict(arm_config(arm)[3]) for arm in arms},
        "survival": {arm: dataclasses.asdict(arm_config(arm)[4]) for arm in arms},
        "rows": rows, "summary": summary, "steps": steps, "checks": checks,
        "min_treasury": min_treasury,
        "run_seconds": {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["seconds"] for t in tasks},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "owner_credit.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

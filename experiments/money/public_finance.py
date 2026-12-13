"""The public-finance experiment (spec docs/superpowers/specs/2026-12-04-welfare-design.md,
"Evaluation"; plan task 6, preflight S8, S9): plan B's arms rerun with `public_finance` on,
next to the same arms pooled.

Arms:
- `<arm>_pf` for each plan B arm (`survival_b`'s arms without its sweeps: `books`,
  `books_owner`, `types`, `types_flat`, `learning`, `learning_no_owner`, `customers`,
  `founding`): the plan B arm's configuration (`survival_b.arm_config`) under
  `MIXED_ECONOMY_POLICY` with `public_finance=True` (spec defaults: UI 0.5 of the last gross
  wage for 6 months, assistance 0.3 of the mean net posted wage with a 3-month asset test,
  `public_wage_share` 0.5, the budget the mean tax intake over 12 months plus 1/36 of the
  treasury above the reserve a month, spec Amendment 1), measured against the same arm
  pooled;
- the pooled arms `<arm>` themselves, ALWAYS rerun with this code and the switch off (never
  read from a file): their rows are plan B's rows, and the check
  `pooled_matches_survival_b` compares them field by field with `results/survival_b.json`
  (in `out_dir`; plan B's run writes it), the end-to-end bit-identity of the switch off;
- sweeps on `founding_pf` (`sweep_name`, against `founding_pf`): `ui_months` 12
  (`founding_pf_ui_months_12`), `assist_share` 0.2 and 0.4 (`founding_pf_assist_share_0.2`,
  `..._0.4`), `budget_release` 1/12 and 1/60 (Amendment 1; `founding_pf_release_12`,
  `founding_pf_release_60`).
Asking for an arm runs its baselines too (`runs_needed`).

Runs, windows, seeds and sizes are plan B's (`survival_a`'s: 360 months, 120 discarded, seeds
0-4, 1,000 agents on 10 nodes; quick: 300 agents, 4 nodes, 48 months, 12 discarded). Each row
is plan B's row (`survival_a._row` with plan B's causes, `survival_b._extra`); the pf rows add
`public_shares` (`survival_measures.public_shares`: UI, assistance, public wages and purchases
as shares of GDP, the public employment share, the realised gross and net replacement rates,
shortfall months, treasury over the budget, treasury over total money (mean and max), public
vacancies and hires, the refund share of purchases, the narrative pool lines),
`government_spending` in `pool`, and `welfare_vs_wage` split into UI and assistance (it reads
`MonthRecord.public`). The pooled rows are plan B's, unchanged (no new field).

Checks, every month of every run: plan B's (money identity, bank books, capital identity, firm
cash, the profit pool with its government term, no money or firm cash below 0),
`treasury_nonnegative` (the treasury never below 0 at a month end, every run), and
`pooled_matches_survival_b`: True when every pooled row equals `survival_b.json`'s row of the
same arm and seed on the fields both hold; False, with a logged note, when a row shares no
field with it; null, with a logged note, when the file is absent, was run at another size, or
lacks an arm or a seed. Plan B's `books_matches_survival_a` is left out on purpose: the
pooled `books` rows equal plan B's (`pooled_matches_survival_b`), and plan B's run checked
those against plan A's, so it holds transitively. Nothing is tuned: every measure is
reported against its real reference (`TARGETS`).

Usage: uv run python -m experiments.money.public_finance [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import pathlib
import time

from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.survival_measures import public_shares
from experiments.money import survival_b
from experiments.money.capital_a import FULL, QUICK, SEEDS
from experiments.money.money_smoke import _clean
from experiments.money.several_banks import _flat, _steps, _summary
from experiments.common import add_common_args, log, run_pool

POOLED = tuple(a for a in survival_b.ARMS if not any(
    a.startswith(f"{base}_{field}_") for base, sweeps in survival_b.SWEEPS.items()
    for field in sweeps))
PF_POLICY = dataclasses.replace(MIXED_ECONOMY_POLICY, public_finance=True)
SWEEPS = {"ui_months": (12,), "assist_share": (0.2, 0.4), "budget_release": (1 / 12, 1 / 60)}
SWEEP_BASE = "founding_pf"


def sweep_name(field: str, value) -> str:
    """A sweep arm's short name: `founding_pf_<field>_<value>`, except `budget_release` 1/n,
    named `founding_pf_release_<n>` (e.g. `founding_pf_release_12` for 1/12)."""
    if field == "budget_release":
        return f"{SWEEP_BASE}_release_{round(1 / value)}"
    return f"{SWEEP_BASE}_{field}_{value}"


# arm: (plan B arm, policy)
_ARMS: dict[str, tuple[str, object]] = {a: (a, MIXED_ECONOMY_POLICY) for a in POOLED}
_BASELINE: dict[str, str | None] = dict.fromkeys(POOLED)
for _a in POOLED:
    _ARMS[f"{_a}_pf"] = (_a, PF_POLICY)
    _BASELINE[f"{_a}_pf"] = _a
for _field, _values in SWEEPS.items():
    for _v in _values:
        _ARMS[sweep_name(_field, _v)] = (
            _ARMS[SWEEP_BASE][0], dataclasses.replace(PF_POLICY, **{_field: _v}))
        _BASELINE[sweep_name(_field, _v)] = SWEEP_BASE
# the public-finance arms (the pooled arms run as their baselines)
ARMS = tuple(a for a in _ARMS if a not in POOLED)

_SPEC = "docs/superpowers/specs/2026-12-04-welfare-design.md"
TARGETS = [
    {"check": "the pooled arms rerun with the switch off reproduce plan B's rows",
     "target": "equal on every arm and seed", "type": "code", "source": "preflight S9",
     "built_in": "code", "fields": ["checks.pooled_matches_survival_b"]},
    {"check": "money, bank books, capital, firm cash and the profit pool (with government "
     "purchases) exact; money, firm cash and the treasury never below 0",
     "target": "every month of every run", "type": "code", "source": _SPEC,
     "built_in": "code",
     "fields": ["checks.identity_exact", "checks.bank_books_exact",
                "checks.capital_identity_exact", "checks.firm_cash_exact",
                "checks.pool_exact", "checks.nonnegative", "checks.treasury_nonnegative"]},
    {"check": "UI spending over GDP", "target": "about 0.5-1% of GDP", "type": "E",
     "source": _SPEC + " (Evaluation)", "built_in": "genuine (UI 0.5 x 6 months is built in)",
     "fields": ["public_shares.ui_gdp"],
     "note": "plan B's 6c layoff churn (about 13% of employment a month) makes UI large; "
             "reported, not tuned (ruling N1)"},
    {"check": "assistance spending over GDP", "target": "about 1% of GDP", "type": "E",
     "source": _SPEC + " (Evaluation)",
     "built_in": "genuine (assist_share 0.3, asset test 3 months built in)",
     "fields": ["public_shares.assistance_gdp"]},
    {"check": "public employment over all jobs", "target": "15-20% of jobs", "type": "E",
     "source": _SPEC + " (Evaluation)",
     "built_in": "genuine (public_wage_share 0.5 of the budget left built in)",
     "fields": ["public_shares.public_employment_share"]},
    {"check": "public wages and purchases over GDP", "target": "reported", "type": "derived",
     "source": _SPEC + " (Evaluation)", "built_in": "genuine",
     "fields": ["public_shares.public_wages_gdp", "public_shares.purchases_gdp",
                "public_shares.purchases_refund_share"]},
    {"check": "realised replacement rate (UI over the recipients' last wage)",
     "target": "US 40-50% gross; OECD 55-65% net at the start of a spell", "type": "E",
     "source": _SPEC + " (Unemployment insurance)",
     "built_in": "the gross rate 0.5 is built in (floors and shortfalls lower it)",
     "fields": ["public_shares.replacement_gross", "public_shares.replacement_net"]},
    {"check": "treasury balance and shortfalls", "target": "reported; no borrowing",
     "type": "derived", "source": _SPEC + " (The budget; Amendment 1)",
     "built_in": "the release rate (budget_release 1/36 a month) is built in; the balance "
                 "it leaves follows from growth and that rate, with no target",
     "fields": ["public_shares.treasury_over_budget", "public_shares.treasury_share_of_money",
                "public_shares.treasury_share_of_money_max", "public_shares.shortfall_months",
                "public_shares.shortfall_share", "public_shares.public_vacancies",
                "public_shares.public_hires"]},
    {"check": "UI and assistance per recipient against the net mean wage", "target":
     "reported", "type": "derived", "source": "preflight N16", "built_in": "genuine",
     "fields": ["welfare_vs_wage.ui_ratio", "welfare_vs_wage.assistance_ratio"]},
    {"check": "plan B's measures (survival at 1 / 5 / 10 years, hazard by age and size, "
     "heads share, labour-force u with public employees employed)",
     "target": "as plan B's targets (survival_b.TARGETS)", "type": "E",
     "source": "docs/results/12-survival-b.md", "built_in": "genuine",
     "fields": ["survival_employer_firms_12m", "survival_employer_firms_60m",
                "survival_employer_firms_120m", "hazard_age", "hazard_size_b",
                "heads_share", "labour_force_u"]},
]


def arm_config(arm: str) -> tuple:
    """The arm's plan B configuration (`survival_b.arm_config` of its plan B arm) and its
    policy: (economy keywords, `MoneyConfig`, `BankingConfig`, `CapitalConfig`,
    `SurvivalConfig`, `PolicyConfig`)."""
    if arm not in _ARMS:
        raise ValueError(f"arm must be one of {tuple(_ARMS)}, got {arm!r}")
    base, policy = _ARMS[arm]
    return (*survival_b.arm_config(base), policy)


def baseline_of(arm: str) -> str | None:
    """The arm a step is measured against: the pooled arm for `<arm>_pf`, `founding_pf` for
    its sweeps, None for a pooled arm."""
    if arm not in _BASELINE:
        raise ValueError(f"arm must be one of {tuple(_ARMS)}, got {arm!r}")
    return _BASELINE[arm]


def runs_needed(arms) -> tuple[str, ...]:
    """`arms` with their baselines, recursively, in `_ARMS` order (pooled arms first)."""
    want: set[str] = set()
    for arm in arms:
        while arm is not None and arm not in want:
            want.add(arm)
            arm = baseline_of(arm)
    return tuple(a for a in _ARMS if a in want)


def _run_one(task: tuple) -> dict:
    """One arm and seed: plan B's row (`survival_b._plan_b_row` of its plan B arm) under the
    arm's policy; under the switch also `public_shares` and `government_spending` in `pool`.
    Also the lowest month-end treasury."""
    arm, seed, size = task
    started = time.perf_counter()
    base, policy = _ARMS[arm]
    row, _, records = survival_b._plan_b_row(base, seed, size, policy)
    if policy.public_finance:
        start = size["discard"]
        window = records[start:]
        row["pool"]["government_spending"] = sum(
            r.survival.government_spending for r in window) / len(window)
        row["public_shares"] = public_shares(records, start)
    return {"row": row, "min_treasury": min(int(r.treasury) for r in records),
            "seconds": time.perf_counter() - started}


def _pooled_matches(path: pathlib.Path, rows: dict, size: dict,
                    name: str = "pooled_matches_survival_b") -> bool | None:
    """Preflight S9: whether every pooled row (rows[arm][seed], JSON-cleaned) equals the row of
    the same arm and seed in plan B's `survival_b.json` at `path`, on the fields both hold
    (`survival_b._common_equal`); False, with a logged note, when a row shares no field with
    it. None, with a logged note, when the file is absent, was run at another size, or lacks
    an arm or a seed."""
    if not path.exists():
        log(f"{name} skipped: {path} not found")
        return None
    ref = json.loads(path.read_text())
    if ref.get("size") != size:
        log(f"{name} skipped: {path} was run at another size")
        return None
    ok = True
    for arm, by_seed in rows.items():
        if arm not in ref.get("rows", {}):
            log(f"{name} skipped: {path} has no {arm} arm")
            return None
        theirs = dict(zip(ref["seeds"], ref["rows"][arm]))
        if not set(by_seed) <= set(theirs):
            log(f"{name} skipped: {path} lacks seeds {sorted(set(by_seed) - set(theirs))} "
                f"of {arm}")
            return None
        for s, row in by_seed.items():
            mine = json.loads(json.dumps(_clean(row)))
            if not mine.keys() & theirs[s].keys():
                log(f"{name} False: {arm} seed {s} shares no field with {path}")
                return False
            if ok and not survival_b._common_equal(mine, theirs[s]):
                field = next((k for k in sorted(mine.keys() & theirs[s].keys())
                              if not survival_b._common_equal(mine[k], theirs[s][k])), None)
                log(f"{name} False: {arm} seed {s} differs from {path} first at {field!r}")
                ok = False
    return ok


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm (with its baselines, `runs_needed`) on every seed; write
    `public_finance.json` into `out_dir` (read plan B's `survival_b.json` there for the
    pooled check; never write it). `workers` processes run in parallel; results do not
    depend on it."""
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
    pooled = {arm: dict(zip(seeds, rows[arm])) for arm in arms if arm in POOLED}
    min_treasury = {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["min_treasury"] for t in tasks}
    checks = {
        **survival_b._plan_b_checks(flat),
        "treasury_nonnegative": all(v >= 0 for v in min_treasury.values()),
        "pooled_matches_survival_b": _pooled_matches(out_dir / "survival_b.json", pooled, size),
    }
    result = _clean({
        "size": size, "seeds": seeds, "window": [size["discard"], size["months"]],
        "arms": arms, "baselines": {arm: baseline_of(arm) for arm in arms},
        "plan_b_arm": {arm: _ARMS[arm][0] for arm in arms},
        "policy": {arm: dataclasses.asdict(arm_config(arm)[5]) for arm in arms},
        "capital": {arm: dataclasses.asdict(arm_config(arm)[3]) for arm in arms},
        "survival": {arm: dataclasses.asdict(arm_config(arm)[4]) for arm in arms},
        "rows": rows, "summary": summary, "steps": steps, "checks": checks,
        "min_treasury": min_treasury, "targets": TARGETS,
        "run_seconds": {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["seconds"] for t in tasks},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "public_finance.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

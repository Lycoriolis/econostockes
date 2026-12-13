"""The firm-survival experiment, plan B: layers 3-5 (spec
docs/superpowers/specs/2026-11-29-firm-survival-design.md, section 7, with Amendments 2 and 3).

Every arm is plan A's `books` arm (`survival_a.arm_config("books")`: capital A's base with
`exit_rule="books"`, layer 1, the adaptive u* and the firm books) with plan B's switches added
in a chain, each arm measured against the one before:

- `books`: plan A's top, rerun (no baseline);
- `books_owner` (+ `working_owner`) against `books`; `types` (+ `firm_types`) against
  `books_owner`; `learning` (+ `learning_exit`) against `types`; `customers`
  (+ `customer_capital`) against `learning`; `founding` (+ `occupational_founding`, plan B's
  top) against `customers`;
- controls: `learning_no_owner` (`learning` without `working_owner`) against `learning`, and
  `types_flat` (`types` with `type_sd` 0: every theta 1, so the step separates the type
  spread from the noise of the owner's a_hat; ruling T3 I1) against `types`;
- sweeps (`<arm>_<field>_<value>`), against their layer's arm: `type_sd` 0.15, 0.35 and
  `type_rho` 1, 0.99 against `types`; `outside_h` 0.2, 0.5 against `learning`;
  `h_dispersion` 0.25, 1 against `founding`.

Runs, windows, seeds, the steps and the summary are plan A's (`survival_a`: 360 months with
the first 120 discarded, seeds 0-4, 1,000 agents on 10 nodes; quick: 300 agents, 4 nodes, 48
months, 12 discarded), and each row is plan A's `survival_a._row` (ruling N20) with plan B's
exit cause (`capital.LEARNING_EXIT_CAUSES`, "outside_option", solvent) in the exit counts,
plus: survival at 12 / 60 / 120 months of employer firms (`survival_employer_firms_*`: firms
with at least one employee at some month end, the spell from the first month with one, the
BLS BED reading, births in the window whenever the firm was founded); plan A's
`survival_employer_*` and `median_life_employer` (capital A's first-dormant-month reading,
which under `working_owner` ends a firm at its first solo month) are kept in the `books` rows
only; cash buffers in days of employer and solo firms apart (`buffer_days_employer`,
`buffer_days_solo`); hazard by staff 0 / 1-4 / 5+
(`hazard_size_b`); the solo share of live firms; firm heads over agents and searching
unemployment over the labour force (seekers + employees); noise over spread of value added
per producer; the entrant type gap (log theta of firms aged <= 12 months minus all); the
occupational foundings and the foundings by the founder's status the month before; owners'
realised sacrifice ((w (1 - u) + u b - draws) / w per firm, w the net mean posted wage, u the
searching share, b welfare per recipient, all economy-wide and this month's); welfare per
recipient against the net mean posted wage. Measures an arm leaves undefined are null.

Checks, every month of every run: plan A's (money identity, bank books, capital identity, firm
cash, profit pool, no money or firm cash below 0), and `books_matches_survival_a`: the `books`
rows equal `survival_a.json`'s `books` rows (in `out_dir`, as plan A's run writes it) field by
field on every seed, fields present in both (pre-flight S6), and false, with a logged note,
when the rows share no field; null, with a logged note, when the file, its size or a seed is
missing. Nothing is tuned: the numbers are reported against spec
section 7's targets (`TARGETS`).

Usage: uv run python -m experiments.money.survival_b [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import pathlib
import time

from econostockes.capital import BOOK_EXIT_CAUSES, EXIT_CAUSES, LEARNING_EXIT_CAUSES
from econostockes.firm_measures import firm_spells
from econostockes.policy import MIXED_ECONOMY_POLICY, PolicyConfig
from econostockes.system import CAPITALIST
from econostockes.survival_measures import (
    buffer_days,
    employer_survival,
    entrant_type_gap,
    foundings_by_status,
    hazard_by_size,
    heads_share,
    labour_force_u,
    noise_spread_ratio,
    owner_sacrifice,
    solo_share,
    welfare_vs_wage,
)
from experiments.money import survival_a
from experiments.money.capital_a import FULL, QUICK, SEEDS, SURVIVAL_AGES
from experiments.money.money_smoke import _clean
from experiments.money.several_banks import _flat, _steps, _summary
from experiments.common import add_common_args, log, run_pool

CAUSES = EXIT_CAUSES + BOOK_EXIT_CAUSES + LEARNING_EXIT_CAUSES
SIZE_B_EDGES = (0, 1, 5)
SIZE_B_BINS = ("0", "1_4", "5_plus")

_OWNER = dict(working_owner=True)
_TYPES = dict(_OWNER, firm_types=True)
_LEARNING = dict(_TYPES, learning_exit=True)
_CUSTOMERS = dict(_LEARNING, customer_capital=True)
# arm: survival switches and parameters added to plan A's `books` arm
_ARMS: dict[str, dict] = {
    "books": {},
    "books_owner": _OWNER,
    "types": _TYPES,
    "types_flat": dict(_TYPES, type_sd=0.0),
    "learning": _LEARNING,
    "learning_no_owner": dict(_LEARNING, working_owner=False),
    "customers": _CUSTOMERS,
    "founding": dict(_CUSTOMERS, occupational_founding=True),
}
_BASELINE = {"books": None, "books_owner": "books", "types": "books_owner",
             "types_flat": "types", "learning": "types", "learning_no_owner": "learning",
             "customers": "learning", "founding": "customers"}
SWEEPS = {
    "types": {"type_sd": (0.15, 0.35), "type_rho": (1, 0.99)},
    "learning": {"outside_h": (0.2, 0.5)},
    "founding": {"h_dispersion": (0.25, 1)},
}
for _base, _sweeps in SWEEPS.items():
    for _field, _values in _sweeps.items():
        for _v in _values:
            _ARMS[f"{_base}_{_field}_{_v}"] = dict(_ARMS[_base], **{_field: float(_v)})
            _BASELINE[f"{_base}_{_field}_{_v}"] = _base
ARMS = tuple(_ARMS)

_CENSUS = "https://www.census.gov/programs-surveys/nonemployer-statistics.html"
_REPORT = "reports/Firm survival for the ABM.md"
# Plan A's first-dormant employer reading, kept in the `books` rows only (pre-flight S6's
# comparison; final-review minor 5): under `working_owner` it ends a firm at its first solo month.
PLAN_A_EMPLOYER = tuple(f"survival_employer_{a}m" for a in SURVIVAL_AGES) + (
    "median_life_employer",)


def _plan_a_target(t: dict) -> dict:
    """Plan A's target `t` without plan A's employer reading (`PLAN_A_EMPLOYER`)."""
    if not set(t["fields"]) & set(PLAN_A_EMPLOYER):
        return t
    return {**t, "fields": [f for f in t["fields"] if f not in PLAN_A_EMPLOYER],
            "note": "plan B's employer reading is survival_employer_firms_* (below); plan A's "
                    "survival_employer_* stays in the books rows only"}


# Plan A's targets with its last two rows replaced (the `capital` regression check is plan A's;
# plan B's measures follow).
TARGETS = [_plan_a_target(t) for t in survival_a.TARGETS
           if "checks.capital_matches_capital_a" not in t["fields"]
           and "plan B" not in t["built_in"]] + [
    {"check": "the books arm with plan B's switches off reproduces plan A's books rows",
     "target": "equal on every seed", "type": "code", "source": "pre-flight S6",
     "built_in": "code", "fields": ["checks.books_matches_survival_a"]},
    {"check": "survival at 1 / 5 / 10 years of employer firms (>= 1 employee; BLS reading)",
     "target": "79.6 / 50.6 / 34.7%", "type": "E",
     "source": "https://www.bls.gov/bdm/us_age_naics_00_table7.txt", "built_in": "genuine",
     "fields": [f"survival_employer_firms_{a}m" for a in SURVIVAL_AGES],
     "note": "spells run from the first month with an employee (BLS BED birth), births in "
             "the window, firms founded before it included"},
    {"check": "cash buffer of employer firms (staff >= 1) and of solo firms, in days",
     "target": "employer firms: median 27 days (as plan A's buffer_days); solo firms reported",
     "type": "derived", "source": "spec section 7", "built_in": "the median is built in "
     "(buffer_days 27); the spread is genuine",
     "fields": ["buffer_days_employer", "buffer_days_solo"],
     "note": "a solo firm's outlays are interest and principal only, so plan A's buffer_days "
             "mixes two populations under working_owner"},
    {"check": "hazard by size (0 employees, 1-4, 5+)", "target": "reported; expected to fall "
     "with size", "type": "derived", "source": "spec section 7", "built_in": "genuine",
     "fields": [f"hazard_size_b.{b}" for b in SIZE_B_BINS]},
    {"check": "solo (nonemployer) share of firms; firm heads over agents",
     "target": "nonemployers about 4/5 of businesses; self-employment about 10-15% of "
     "workers", "type": "E", "source": _CENSUS, "built_in": "genuine",
     "fields": ["solo_share", "heads_share"]},
    {"check": "profit-noise / type-spread ratio (value added per producer, Amendment 2)",
     "target": "4-8", "type": "derived", "source": _REPORT, "built_in": "genuine",
     "fields": ["noise_spread_ratio"]},
    {"check": "entrant-incumbent type gap (selection of types)", "target": "reported; "
     "entrants' appeal 41% of incumbents' at age 0 (FHS) is built in through b",
     "type": "derived", "source": "https://www.nber.org/papers/w11555", "built_in":
     "genuine (the 41% appeal deficit is built in)", "fields": ["entrant_type_gap"]},
    {"check": "occupational foundings and the founders' prior status; owners' realised "
     "sacrifice; welfare per recipient against the net wage", "target": "reported",
     "type": "derived", "source": "spec layer 5, Amendment 3", "built_in": "genuine",
     "fields": ["occupational_foundings", "foundings_by_status", "owner_sacrifice",
                "welfare_vs_wage", "labour_force_u"]},
]


def arm_config(arm: str) -> tuple:
    """Plan A's `books` arm (`survival_a.arm_config`) with the arm's plan B switches and
    parameters: (economy keywords, `MoneyConfig`, `BankingConfig`, `CapitalConfig`,
    `SurvivalConfig`)."""
    if arm not in _ARMS:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    econ, money, banking, capital, sv = survival_a.arm_config("books")
    return econ, money, banking, capital, dataclasses.replace(sv, **_ARMS[arm])


def baseline_of(arm: str) -> str | None:
    """The arm a step is measured against: the arm before it in the chain (module docstring)."""
    if arm not in _BASELINE:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    return _BASELINE[arm]


def _extra(records: list, start: int, economy) -> dict:
    """Plan B's row fields (module docstring)."""
    window = records[start:]
    spells = firm_spells(records, start)
    # employer births in the window, firms founded before it included (final-review minor 3)
    emp = employer_survival(firm_spells(records, 0), records, SURVIVAL_AGES,
                            start_month=window[0].month - 1)
    employers = _employers(window)
    occupational = sum(r.survival.occupational_foundings for r in window)
    after_tax = economy._after_tax
    benefit = economy.policy.welfare_target == "unemployed"  # Amendment 3: b, else 0
    return {
        **{f"survival_employer_firms_{a}m": emp[a] for a in SURVIVAL_AGES},
        "employer_firms": sum(1 for s in spells if s[:2] in employers),
        "hazard_size_b": dict(zip(SIZE_B_BINS,
                                  hazard_by_size(records, start, SIZE_B_EDGES).tolist())),
        "buffer_days_employer": buffer_days(records, start, employer=True),
        "buffer_days_solo": buffer_days(records, start, employer=False),
        "solo_share": solo_share(records, start),
        "heads_share": heads_share(records, start),
        "labour_force_u": labour_force_u(records, start),
        "noise_spread_ratio": noise_spread_ratio(records, start),
        "entrant_type_gap": entrant_type_gap(records, start),
        "occupational_foundings": {"total": occupational,
                                   "per_month": occupational / len(window)},
        "foundings_by_status": foundings_by_status(records, start),
        "owner_sacrifice": owner_sacrifice(records, start, after_tax, benefit),
        "welfare_vs_wage": welfare_vs_wage(records, start, after_tax),
    }


def _employers(window) -> set:
    """The capitalist firms (head, founding month) with at least one employee at some month end
    (as `employer_survival` reads them)."""
    out = set()
    for rec in window:
        c = rec.capital
        live = (c.born >= 0) & (rec.firm_type == CAPITALIST) & (c.staff >= 1)
        for h in live.nonzero()[0].tolist():
            out.add((h, int(c.born[h])))
    return out


def _plan_b_row(arm: str, seed: int, size: dict,
                policy: PolicyConfig = MIXED_ECONOMY_POLICY,
                config: tuple | None = None) -> tuple[dict, object, list]:
    """One run of plan B arm `arm` under `policy` (the mixed-economy policy unless given; the
    public-finance experiment passes its own): plan A's row (with plan B's causes), the
    identity gaps and plan B's fields, with the economy at the end and the records. `config`
    is (economy keywords, money, banking, capital, survival) and defaults to `arm_config(arm)`
    (the owner-credit ladder passes its own)."""
    econ, money, banking, capital, sv = arm_config(arm) if config is None else config
    economy, records, stakes, gaps = survival_a._simulate(seed, size, econ, money, banking,
                                                          capital, sv, policy=policy)
    start = size["discard"]
    row = survival_a._row(records, start, sv, stakes, records[0].monetary.banks is not None,
                          CAUSES)
    for k, g in gaps.items():
        row[f"max_abs_{k}_gap"] = g
    row.update(_extra(records, start, economy))
    if arm != "books":
        for key in PLAN_A_EMPLOYER:
            row.pop(key)
    return row, economy, records


def _plan_b_checks(flat: list[dict]) -> dict:
    """Plan B's identity checks over every run's flattened row (`several_banks._flat`)."""
    return {
        "identity_exact": all(f["max_abs_identity_gap"] == 0 for f in flat),
        "bank_books_exact": all(f["max_abs_book_gap"] == 0 for f in flat),
        "capital_identity_exact": all(f["max_abs_capital_gap"] == 0 for f in flat),
        "firm_cash_exact": all(f["max_abs_firm_cash_gap"] == 0 for f in flat),
        "pool_exact": all(f["max_abs_pool_gap"] == 0 for f in flat),
        "nonnegative": all(f["min_money"] >= 0 and f["min_firm_cash"] >= 0 for f in flat),
    }


def _run_one(task: tuple) -> dict:
    """One arm and seed: `_plan_b_row` under the mixed-economy policy."""
    arm, seed, size = task
    started = time.perf_counter()
    row, _, _ = _plan_b_row(arm, seed, size)
    return {"row": row, "seconds": time.perf_counter() - started}


def _common_equal(a, b) -> bool:
    """a == b on the keys both dicts hold, recursively; otherwise plain equality. Two dicts
    that share no key are unequal unless both are empty, so a renamed or restructured row
    never passes without a comparison (final-review D18-2)."""
    if isinstance(a, dict) and isinstance(b, dict):
        common = a.keys() & b.keys()
        if not common:
            return not a and not b
        return all(_common_equal(a[k], b[k]) for k in common)
    return a == b


def _books_matches(path: pathlib.Path, rows: dict, size: dict) -> bool | None:
    """Pre-flight S6: whether each seed's `books` row (rows[seed], JSON-cleaned) equals the
    `books` row of the same seed in plan A's `survival_a.json` at `path`, on the fields both
    hold; False, with a logged note, when a seed's rows share no field (D18-2). None, with a
    logged note, when the file is absent, was run at another size, or lacks the arm or a
    seed."""
    if not path.exists():
        log(f"books_matches_survival_a skipped: {path} not found")
        return None
    ref = json.loads(path.read_text())
    if ref.get("size") != size or "books" not in ref.get("rows", {}):
        log(f"books_matches_survival_a skipped: {path} has another size or no books arm")
        return None
    by_seed = dict(zip(ref["seeds"], ref["rows"]["books"]))
    if not set(rows) <= set(by_seed):
        log(f"books_matches_survival_a skipped: {path} lacks seeds "
            f"{sorted(set(rows) - set(by_seed))}")
        return None
    cleaned = {s: json.loads(json.dumps(_clean(row))) for s, row in rows.items()}
    for s, row in cleaned.items():
        if not row.keys() & by_seed[s].keys():
            log(f"books_matches_survival_a False: seed {s}'s row shares no field with {path}")
            return False
    return all(_common_equal(row, by_seed[s]) for s, row in cleaned.items())


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm on every seed; write `survival_b.json` into `out_dir` (read plan A's
    `survival_a.json` there for the `books` check). `workers` processes run in parallel;
    results do not depend on it."""
    size = QUICK if quick else FULL
    arms = ARMS if arms is None else tuple(arms)
    for arm in arms:
        arm_config(arm)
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
    checks = {
        **_plan_b_checks(flat),
        "books_matches_survival_a": _books_matches(
            out_dir / "survival_a.json", dict(zip(seeds, rows["books"])), size)
        if "books" in arms else None,
    }
    result = _clean({
        "size": size, "seeds": seeds, "window": [size["discard"], size["months"]],
        "arms": arms, "baselines": {arm: baseline_of(arm) for arm in arms},
        "capital": {arm: dataclasses.asdict(arm_config(arm)[3]) for arm in arms},
        "survival": {arm: dataclasses.asdict(arm_config(arm)[4]) for arm in arms},
        "rows": rows, "summary": summary, "steps": steps, "checks": checks,
        "targets": TARGETS,
        "run_seconds": {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["seconds"] for t in tasks},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "survival_b.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()

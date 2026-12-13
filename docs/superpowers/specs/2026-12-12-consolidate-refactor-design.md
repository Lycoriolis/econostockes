# Consolidate the repository, behaviour unchanged: design

Date: 2026-12-12. Status: draft for the owner's approval. Approach A of three (below), chosen by
the owner.

## 1. Intent

The code grew stage by stage, each stage adding switches and a script. The results are written up
(`docs/writeup.md`, tag `v1.0-writeup`), and the owner wants the repository restructured and
refactored before anything else is built on it, so that a reader coming from the blog can find
their way and the next stage (ownership across markets) starts from clean parts.

The one thing that must not change is what the code computes. Every one of the 17 results
documents stays valid without rerunning anything, because every run stays bit-identical.

## 2. Goals, non-goals, anti-goals

**Goals**

1. A fast exactness check, built first, that says in about a minute whether any run changed.
2. `src/econostockes/economy.py` cut from 2,621 lines to the core (config, `__init__`,
   `step_month`, activation), the rest moved into parts like the six that already exist.
3. The helpers the experiment scripts copy into each other written once.
4. Experiments and tests grouped by topic instead of flat folders of 33 and 133 files.
5. README commands and layout table that match the new tree.

**Non-goals**

- No change to any rule, any random draw or its order, any default, any output value.
- No redesign of the core (approach B): the mixin parts and the on/off switches stay.
- No regrouping of `src/econostockes/` into subpackages: about 160 files import from it, and its
  module names already say what they hold. Revisit with the next stage if a seam asks for it.
- No edits to the results documents, specs or plans. Their file and line citations and their
  commands refer to the tag `v1.0-writeup` (README says so since a2645d5).
- No new features, no performance work.

**Anti-goals** (a failure even if everything runs)

- Any changed fingerprint or any changed experiment output, however small.
- A helper merged across scripts that was not the same function in each (same name, different
  body), silently changing one script.
- Fewer tests, or a test weakened to pass.
- Names that tests or experiments import from `econostockes.economy` no longer importable from
  there.

## 3. Constraints

- Work on a branch in a worktree; merge only on the owner's word. Commits have no attribution
  trailer.
- The full suite (1,817 tests, about 14 minutes) runs alone, in the background, on a hot 4-core
  laptop. It runs at the end of each phase, not after every step; the fast check runs after
  every step.
- `ruff check` clean after every step.
- Python 3.14, uv; no new dependencies.

## 4. Approaches considered

- **A. Consolidate, behaviour unchanged (chosen).** Exactness check first; move code verbatim
  into parts; shared experiment helpers; group folders. Moderate work, low risk, checkable at
  every step; the 17 results stay valid.
- **B. Redesign the core** into components on a monthly pipeline under one config tree. Cleaner
  to extend, but it rewrites the order of operations, so bit-identity is very hard to keep and a
  break would mean rerunning and rechecking all 17 results. Ruled out unless a feature needs it.
- **C. Only the seams the next stage needs** (founding, revenue booking, firm ends). Smallest, but
  leaves most of the repository as it is, which is not what was asked.

## 5. The design

### 5.1 Phase 1: the exactness check

Two layers.

**Run fingerprints** (fast, every step). `tools/golden.py` with `record` and `check`. For a fixed
list of about 20 configurations, each a small economy (a few hundred agents) run for 24 to 36
months on one seed, it hashes every month (sha256, cumulative, NaN-safe as in
`tests/fingerprint_util.py`):

- the per-agent arrays (money, home, employer, firm type, firm cash and the other state the
  parts keep per agent or per firm), and
- every field of the month's `MonthRecord` and of each sub-record that is switched on.

The list covers every switch family at least once: Wright revenue; output revenue at the
defaults; the 2b policies (income, wealth and estate tax, welfare, deaths); co-op and state
systems; the money and credit rungs; several banks with failure and bail-in; capital; firm
survival plan A and B (books, types, learning, customers); public finance; owner credit;
transport holds and market productivity; demand boost; the founders pilot's settings. The digests
are recorded once at `v1.0-writeup` into `tests/golden/fingerprints.json` (committed) and
`tests/test_golden.py` compares against them. Target: under a minute.

**Experiment outputs** (slower, end of each phase that touches experiments). Every experiment in
the README table runs with `--quick` at the tag and on the branch; the JSON files must be equal
after dropping wall-time and worker-count fields (`tools/golden.py experiments`). The tag's
outputs are computed once into the ignored `results/golden/`. `experiments/money_smoke.py`
(quick mode) is in this list although the README table does not name it.

**Scripts the quick runs do not reach** (my call, after the builder check):

- The `trace_*.py` scripts run at the tag and on the branch against the same full JSONs in
  `results/`; what they print (and their exit code) must be equal. Cheap; end of phases 3 and 4.
- `check_r1_employers.py` and `splice_transport_c.py` have no quick mode and were run once each;
  they are moved, with only their import lines changed, and take no merged helper. Checked by
  importing them and by `--help` where they have one; not rerun.
- Figures are not compared. Plotting code (the `_plot*` functions of nine scripts) takes no merged
  helper and is moved as it is, so nothing that draws can change.

**Text that names old paths** (my call). Two outputs contain experiment paths as text
(`experiments/several_banks.py` writes "experiments/bank_calibration.py (cover, switch); ...",
`experiments/policies.py` a description ending "as in experiments/flow_measurement.py"). They are
kept unchanged, so outputs stay identical; like the citations in the documents, they refer to the
tag. The comparison ignores nothing beyond wall time and worker count.

### 5.2 Phase 2: split `economy.py`

Methods move verbatim (same name, same body, same signature) out of `Economy` into new mixin
parts, in the existing pattern (`_economy_*.py`, a `_<Name>Mixin` class, its own imports):

| New part | Methods (current names) |
|---|---|
| `_economy_market.py` | spending (`_spend_cap`, `_expenditure_rule`, `_update_destination_weights`, `attractiveness`), production (`_production_rule`, `_monthly_production`, `_add_goods`), clearing and prices (`_clear_markets`, `_book_by_appeal`, `_appeal`, `_own_window`, `_own_price`, `_node_price_over`, `_rel_price`, `_revenue_by_type`, `_book_revenue`), `_market_sample_rule` |
| `_economy_labour.py` | `_hire`, `_fire`, `_separation`, `_end_ui`, `_hiring_rule`, `_worth_hiring`, `_firing_rule`, `_fire_chosen`, wages and payroll (`_wage_draw_terms`, `_pay_one`, `_pay_wage`, `_draw_payroll_slots`, `_assign_founding_slot`, `_run_payroll`), `_migration_rule` |
| `_economy_systems.py` | co-ops and the state firm (`_found_state_firm`, `_state_staff_cap`, `_state_may_hire`, `_coop_admits`, `_coop_month_end`, `_coop_quits`, `_state_month_end`, `_state_wages_rule`, `_dissolve`), `_productivity`, `_founding_type` |
| `_economy_policy.py` | `_profit_tax`, `_wealth_tax_step`, `_die`, `_death_step`, `_reserve_target`, `_pay_welfare`, `_welfare_step` |
| `_economy_firms.py` | `_end_firm`, `_end_books_firm`, `_pay_firm_claims`, and the small firm queries (`_runs_firm`, `_runs`, `_solo`, `_producers`, `_owner_units`, `employees_of`, `class_of`) |

`economy.py` keeps `EconomyConfig` and its checks, `Economy.__init__`, the public setters and
accounting (`set_demand_boost`, `set_market_productivity`, `total_money`, `money_identity_gap`,
...), `_activate`, `step_month` and `run`. Its 700-line module docstring (the rules of the model)
moves to `docs/model.md`, and the module keeps a short docstring that points there and lists the
parts. Every name importable from `econostockes.economy` today stays importable (re-exported if
it moves). `tests/test_economy_mixins.py` keeps guarding against a name defined twice; its list of
allowed bases gains the new parts.

Order of moves: one part per commit, fingerprints checked after each.

### 5.3 Phase 3: shared experiment helpers

`experiments/common.py` takes the helpers that are the same function in several scripts: logging
(`_log`), the process-pool runner (`_run_one` and the pool set-up in 20 scripts), number formats
(`_ms`), statistics (`_nanmean`, seed-paired differences), JSON writing and the shared
command-line arguments (`--quick`, `--out`, `--workers`). Trace scripts may share helpers only where the merged body is
equal; plotting code shares none (5.1). Rule: a helper is merged only where the
bodies are equal, or equal up to a parameter that every caller passes explicitly; the others stay
local under their own name. Experiment outputs checked at the end of the phase.

### 5.4 Phase 4: group experiments and tests

Experiments go into four packages by block, each trace script and one-off next to its experiment:

| Package | Scripts (results documents) |
|---|---|
| `experiments/wealth/` | baselines (01) |
| `experiments/economy/` | closed economy, policies, regimes, calibrate mixed, systems, policy search (02, 04–07) |
| `experiments/money/` | money smoke, credit causes, bank calibration, several banks, capital A and diagnostics, survival A and diagnostics, survival B, public finance, owner credit and their traces (08–14) |
| `experiments/transport/` | flow measurement, transport, transport age, transport C, splice, check R1, founders and their traces (03, 15–17) |

Every experiment runs as a module (`uv run python -m experiments.transport.founders`). Tests go
into folders that mirror this: `tests/model/` (the economy and its parts), `tests/measures/`,
`tests/money/`, `tests/experiments/`, with shared helpers (`fingerprint_util`,
`*_helpers`) importable as they are now (a `conftest.py` or `pythonpath` entry, no import
rewrites inside the helpers' bodies beyond the module path). Experiment outputs and the full
suite checked at the end of the phase.

### 5.5 Phase 5: README

The layout table, the command column of the results table and the running section match the new
tree; the code-citation note stays. Links checked.

## 6. Checks at each phase end

| Phase | Fingerprints | Experiment outputs | Full suite | ruff |
|---|---|---|---|---|
| 1 | recorded at the tag | recorded at the tag | – | yes |
| 2 | every commit | once | yes | yes |
| 3 | yes | yes | – | yes |
| 4 | yes | yes | yes | yes |
| 5 | – | – | – | yes |

## 7. Left to the builder

The exact configurations of the fingerprint list (within the coverage above); which arrays each
part contributes to the hash; the test folder each file lands in; whether a merged helper takes a
parameter or stays local. Anything that would change an output is not the builder's call: stop
and report.

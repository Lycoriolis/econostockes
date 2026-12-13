# Public Finance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the pooled welfare payout, behind one policy switch, with real public-finance institutions: unemployment insurance, means-tested assistance, a public employer hiring through the job search, and government purchases. All of it runs from an annual budget, and the plan B arms are rerun under it.

**Architecture:**
- The pure rules (benefit levels, the annual budget, the budget split, the public headcount) go in a new module, `src/econostockes/public_finance.py`.
- The switch and its parameters extend `PolicyConfig`.
- Stateful code goes in `economy.py`, next to what it changes: separations, the welfare step, the job search, clearing and the outside option.
- The public employer is an agent head with a new firm type, `PUBLIC`, one per node. It follows the template of the existing STATE firms, but never sells and is never founded or closed by agents.
- A new `experiments/public_finance.py` reruns the plan B arms with the switch on, next to their pooled rows. `docs/results/13-public-finance.md` reports the results.

**Tech Stack:** Python 3.14, uv, numpy, pytest (`@pytest.mark.slow` ≤ 30 s each).

**Spec:** `docs/superpowers/specs/2026-12-04-welfare-design.md`. Background:
- The diagnosis: `.superpowers/sdd/2026-12-04-firm-survival-b/welfare-diagnosis.md`.
- Plan B's spec: `docs/superpowers/specs/2026-11-29-firm-survival-design.md`, Amendments 3–4, which define the outside option this plan feeds.
- Plan B's results: `docs/results/12-survival-b.md`.

## Global Constraints

- **Default off, bit-identical.** `PolicyConfig.public_finance` defaults to False. With it off, every existing pin and fingerprint is bit-identical:
  - the six plan A pins;
  - `tests/test_survival_checks.py`;
  - all plan B fingerprints in `tests/test_survival_b_pins.py`;
  - `results/survival_b.json` rows when rerun.
- **Whole coins and exact identities.** Money is whole coins in int64, and every treasury movement is posted through `_post` with `_treasury_bank`. These hold exactly in every month of every arm:
  - M + E − L = M₀ + E₀ + C;
  - the per-bank books;
  - the capital identity;
  - `firm_cash_gap()`;
  - the profit pool, with a new `government_spending` term, and its cross-check
    `capitalist_revenue + noncapitalist_revenue == final_spending == owner_spending + other_spending + investment + government_spending`.
- **New draws from a new generator.** They come only from `_public_rng`, spawned when `public_finance` is on, after every existing generator. Off, nothing is drawn, and no existing generator's sequence changes.
- **Spec values** (calibration, from the spec's named sources):
  - `ui_replacement` 0.5 of the last gross wage, for `ui_months` 6;
  - `assist_share` 0.3 of the mean net posted wage;
  - `assist_asset_test` 3 months of the benefit;
  - `public_wage_share` 0.5;
  - the budget is the mean monthly tax intake over the last 12 months.
- **UI eligibility.**
  - Eligible: a layoff (F1, step 6c, a state- or public-employer layoff), the firm's closure (any `_close_firm` cause or a last-worker end) or a distress exit.
  - Not eligible: voluntary quits, job-to-job moves, arrears quits, co-op quits and dissolution, an occupational founder's own quit, death, and owners or former owners of their own firm.
- **No forcing.** No quotas, no imposed orderings, no headcount layoffs except when the payroll cannot be paid, and no parameter fitted to survival or employment. Report the results, never tune them.
- **Commits.** No attribution trailer on any commit.

## Review Focus

1. **A month where the treasury cannot cover the entitlements and the payroll.** Both are paid pro rata in whole coins. The sum paid is at most the treasury, the shortfall is recorded, and no identity breaks. Pinned in Task 2 and Task 3.
2. **A node with no goods when government purchases arrive.** The purchase is refunded to the treasury, not to an agent index, and the pool stays exact. Pinned in Task 4.
3. **The public manager dies or quits.** The public employer keeps its staff, and a successor is drawn from them by `_public_rng`. With no staff, a manager is drawn from the node's jobless, and then from any resident. Pinned in Task 3.
4. **An agent laid off twice, or rehired mid-spell then laid off again.** UI restarts from the new last wage with full months. A quit after a rehire gives no UI. Pinned in Task 2.
5. **Month 0 and the first year.** The budget is the mean over the months available (0 at month 0), and the public wage is ⟨w⟩ until the first January. No division by zero. Pinned in Task 1 and Task 3.

---

### Task 1: Config, pure rules, records

**Files:**
- Modify: `src/econostockes/policy.py`, `src/econostockes/record.py`.
- Create: `src/econostockes/public_finance.py`.
- Test: `tests/test_public_finance_rules.py`; extend `tests/test_policy.py`.

**Interfaces — Produces:**
- **`PolicyConfig` new fields:** `public_finance: bool = False`, `ui_replacement: float = 0.5`, `ui_months: int = 6`, `assist_share: float = 0.3`, `assist_asset_test: int = 3`, `public_wage_share: float = 0.5`.
  - Validation: the rates in [0, 1], the months whole and ≥ 0.
  - `public_finance` requires `welfare_target == "unemployed"`; otherwise ValueError.
  - Economy init raises if `public_finance` is on without `wage_search` (vacancies are needed).
- **`public_finance.ui_benefit(last_wage: int, replacement: float) -> int`:** floor of the exact fraction × wage, using `policy._exact`.
- **`public_finance.assistance(mean_net_wage: float, share: float) -> int`:** floor; 0 if the wage is NaN.
- **`public_finance.annual_budget(intakes: Sequence[int]) -> int`:** floor of the mean of the last ≤ 12 values; 0 when empty.
- **`public_finance.pro_rata(dues: np.ndarray, available: int) -> np.ndarray`:**
  - pays every due in full when the sum ≤ available;
  - otherwise pays floor(due × available ÷ Σdues), then gives the leftover coins one each to the largest remainders (ties to lower index);
  - Σ paid ≤ available always.
- **`public_finance.public_headcount(payroll_budget: int, wage: int) -> int`:** floor; 0 if the wage < 1.
- **`record.PublicRecord`:** a new optional sub-record on `MonthRecord.public`, `None` when off, with fields:
  - `ui_paid`, `assistance_paid`, `public_wages`, `purchases`, `shortfall`, `budget`, `treasury` (ints);
  - `ui_recipients`, `assist_recipients`, `public_employees` (ints);
  - `ui_months_left` (per agent, int);
  - `public_staff_by_node`, `purchases_by_node` (per node).

- [ ] **Step 1: Failing tests.**
  - `test_ui_benefit` (wage 50, 0.5 → 25; wage 51 → 25).
  - `test_assistance` (net wage 35.0, 0.3 → 10; NaN → 0).
  - `test_annual_budget` ([] → 0; [120] → 120; fifteen values → the mean of the last 12, floored).
  - `test_pro_rata` ([30, 20, 10] with 60 → same; with 30 → [15, 10, 5]; with 31 → sums to 31 with the extra coin to the largest remainder).
  - `test_public_headcount`.
  - Config tests: defaults off; each validation raises; `public_finance` with `welfare_target "all"` raises.
- [ ] **Step 2: Run** `uv run pytest tests/test_public_finance_rules.py tests/test_policy.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the two files and every pin file (slow included). Expected: PASS, pins unchanged.
- [ ] **Step 5: Commit** `git commit -m "feat: public finance config, rules and records"`

### Task 2: Separations, unemployment insurance, assistance and the annual budget

**Files:**
- Modify: `economy.py` (`_fire`, every caller listed under Global Constraints, `_close_firm`, `_welfare_step`, `_pay_welfare`, the per-month intake counter).
- Test: `tests/test_public_finance_benefits.py`.

**Interfaces:**
- **Consumes:** Task 1.
- **Produces:**
  - `Economy._separation(worker: int, kind: str) -> None` sets UI on an eligible kind. The kinds are `"layoff"`, `"closure"`, `"distress"`, `"quit"`, `"move"`, `"coop"`, `"founder"` and `"death"`. Only the first three are eligible.
  - `_fire` gains a `kind` parameter. Its default is `"quit"` only where the call site is a quit; every call site passes a kind explicitly.
  - Per agent: `_ui_left` (int64 months) and `_ui_amount` (int64).
  - `_intake_window` (Trailing, 12 months of treasury inflows from taxes and payouts).
  - `Economy._budget() -> int`.
  - `Economy._assist_eligible() -> np.ndarray[bool]`.

**Rules:**
- **Setting UI.** At an eligible separation, `_ui_amount = ui_benefit(gross wage last paid, ui_replacement)` and `_ui_left = ui_months`. A former owner of its own firm gets 0.
- **Paying at step 16 (under `public_finance`).** The order is:
  1. UI to every agent with `_ui_left > 0` and no job and no firm;
  2. assistance to the eligible: no job, no firm, `_ui_left == 0`, money < `assist_asset_test` × the assistance level, at the level `assistance(mean net posted wage last month, assist_share)`.
- **Funding.** Both are paid from min(treasury above the reserve, `_budget()`) with `pro_rata` if short. `_ui_left` falls by 1 for each UI month paid, even when the payment was cut.
- **Ending UI.** UI ends (`_ui_left = 0`) on a hire, on founding, or when the months run out.
- **The rest.** Whatever the budget leaves after the entitlements stays in the treasury for Tasks 3–4.
- **Records.** `agent_welfare` counts both UI and assistance; `PublicRecord` splits them.

- [ ] **Step 1: Failing tests.**
  - `test_layoff_gets_ui` (posted wage 50 → 25 a month for 6 months, then assistance if poor).
  - `test_quit_gets_no_ui`.
  - `test_job_to_job_no_ui`.
  - `test_closure_staff_get_ui`.
  - `test_former_owner_no_ui`.
  - `test_hire_ends_ui`.
  - **[Review Focus 4]** `test_relayoff_restarts_ui` and `test_quit_after_rehire_no_ui`.
  - `test_assistance_asset_test` (money at the test boundary: below → paid; at or above → not).
  - **[Review Focus 1]** `test_shortfall_pro_rata` (a treasury below dues: Σ paid = treasury above reserve, shortfall recorded, identities exact).
  - **[Review Focus 5]** `test_budget_first_year` (month 0 → budget 0, nothing paid, no error).
  - `test_off_unchanged` (pooled welfare, bit-identical, the plan B fingerprints).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, `tests/test_survival_b_pins.py`, `tests/test_survival_checks.py` and the pin files. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: unemployment insurance, assistance and an annual budget"`

### Task 3: The public employer

**Files:**
- Modify: `src/econostockes/system.py` (`PUBLIC = 3`, outside `firm_type_weights`).
- Modify `economy.py`: init, `class_of`, `_runs_firm`, `_best_offer`, `_search_rule` on-the-job search, the wage step, the January reset, `_die`, and every `np.isin(firm_type, (COOPERATIVE, STATE))`-style site (treat PUBLIC as never capitalist, never selling, never closing).
- Test: `tests/test_public_employer.py`.

**Interfaces:**
- **Consumes:** Tasks 1–2.
- **Produces:**
  - `Economy._public_head` (int array, one head per node).
  - `Economy._public_wage` (int).
  - `Economy._public_target(node) -> int`.
  - `Economy._public_rng`.

**Rules:**
- **Init (under `public_finance`).** For each node, a manager is drawn uniformly from its residents by `_public_rng`: `firm_type = PUBLIC`, no `firm_cash`, no goods.
  - The manager is an employee of the public employer (WORKERS class, paid the public wage, UI-eligible on layoff), not an owner.
- **The public wage.**
  - Until the first January: ⟨w⟩ rounded by `posted_wage`.
  - From each January: the mean capitalist posted wage over the last 12 months (staff-weighted monthly means, averaged).
- **Hiring.**
  - At step 6c, after the private vacancy step: payroll budget = `public_wage_share` × max(`_budget()` − this month's expected entitlements, 0), spread by population share.
  - target(node) = `public_headcount(budget_node, public_wage)`.
  - vacancies = max(target − staff, 0). The public employer joins `_best_offer`'s tickets at its node with weight like a capitalist head's, at `posted = _public_wage`.
  - `_vacancy_hire` for a public head adds staff (no payroll slot, no solo logic).
- **Shrinking.** Above target there is a hiring freeze; staff leave only by their own quits and moves.
  - Public employees search on the job like capitalist employees (`_otj_pending`) and move if the offer beats `_public_wage`.
- **Payroll.** Paid at the payroll step from the treasury, taxed as any wage.
  - If the treasury cannot pay it (after entitlements), it is paid `pro_rata` and staff above the payable headcount are laid off, chosen by `_public_rng` (kind `"layoff"`, UI-eligible).
- **Manager death or quit (Review Focus 3).** A successor is drawn from the staff by `_public_rng`. With no staff, from the node's jobless; with none of those, from any resident not heading a firm.
- **Status.** A public employee is employed: they count in the labour force and are not a seeker.

- [ ] **Step 1: Failing tests.**
  - `test_one_public_employer_per_node`.
  - `test_public_vacancies_in_search` (a seeker with a public vacancy at its node and the public wage above its reservation is hired).
  - `test_public_wage_resets_in_january`.
  - `test_hiring_freeze_above_target` (no layoff when the budget falls but the treasury pays).
  - **[Review Focus 1]** `test_unpayable_payroll_lays_off` (pro rata; layoffs get UI).
  - **[Review Focus 3]** `test_manager_succession` (death and quit, with and without staff).
  - **[Review Focus 5]** `test_public_wage_first_year`.
  - `test_public_never_sells_or_closes`.
  - `test_public_employee_class_and_u`.
  - `test_public_off_unchanged`.
- [ ] **Step 2–4:** run (FAIL), implement, run the file plus the pins and `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: a public employer hiring through the job search"`

### Task 4: Government purchases

**Files:**
- Modify `economy.py`: `_clear_markets` or just before it, the no-goods refund, `_pool`/`POOL_TERMS`, `_pool_record`.
- Modify `tests/test_survival_checks.py::_check_pool`, to include `government_spending`.
- Test: `tests/test_public_purchases.py`.

**Interfaces:**
- **Consumes:** Tasks 2–3.
- **Produces:** `_purchases_next` (int), the new pool term `government_spending`, and `PublicRecord.purchases` / `purchases_by_node`.

**Rules:**
- **How much.** At step 16, after entitlements and the public payroll: purchases = max(budget − entitlements paid − public wages paid this month, 0), capped at the treasury above the reserve.
- **When and where.** It is set aside for next month. At step 9, just before clearing, it is split across nodes by population share in whole coins (largest remainder) and added to `_spent[node]`, debited from the treasury and posted from treasury bank to central bank as household spending is.
- **Classification.** It is kept in a separate `_gov_spent[node]`, not in `_spenders`.
- **No goods at a node.** The node's purchase returns to the treasury (Review Focus 2).
- **Pool.** The pool's `final_spending` includes it. The identity gains `government_spending` on the demand side (profit = owner_spending + investment + government_spending − nonowner_net_saving − noncapitalist_revenue, with the non-owners' saving now net of public wages and transfers received and taxes paid). Derive the exact terms so that the test holds every month.
- **Prices and appeal.** These follow from `_spent` as today.

- [ ] **Step 1: Failing tests.**
  - `test_purchases_split_by_population`.
  - `test_purchases_raise_node_spending_and_price`.
  - **[Review Focus 2]** `test_no_goods_refund_to_treasury`.
  - `test_pool_exact_with_government` (36 months, `founding` arm with `public_finance`: pool and cross-check exact every month).
  - `test_purchases_off_unchanged`.
- [ ] **Step 2–4:** run (FAIL), implement, run the file plus `tests/test_survival_checks.py` and the pins. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: government purchases"`

### Task 5: The outside option under public finance

**Files:**
- Modify `economy.py`: `_publish_stats`, `_jobless_income`, `_outside_income`, `_considers_founding`, `_learning_exit`, `_owning_value` callers.
- Test: `tests/test_public_outside_option.py`.

**Rules (the spec's "outside option"):**
- **w̄.** The published node mean posted wage includes public employees at `_public_wage` (staff-weighted).
- **An owner deciding to close:** after_tax(w̄)(1 − u) + u × (assistance level if its own money after closing would pass the asset test, else 0). Money after closing is its money + max(L, 0). No UI.
- **A jobless agent deciding to found:** after_tax(w̄)(1 − u) + u × (its own `_ui_amount` while `_ui_left > 0`, else the assistance it passes the test for, else 0).
- **An employee (including public):** its own net wage, unchanged.
- **u:** the labour-force u as in Amendment 4.
- **Pooled regime.** Under the pooled regime nothing changes.

- [ ] **Step 1: Failing tests.**
  - `test_owner_exit_no_ui`.
  - `test_owner_exit_assistance_by_asset_test`.
  - `test_founder_gives_up_ui`.
  - `test_wbar_includes_public`.
  - `test_pooled_outside_unchanged`.
- [ ] **Step 2–4:** run (FAIL), implement, run the file, the pins and `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: the outside option reads each agent's own entitlement"`

### Task 6: Measures, acceptance and the experiment

**Files:**
- Modify: `src/econostockes/survival_measures.py`, `tests/test_survival_checks.py`.
- Create: `experiments/public_finance.py`.
- Test: `tests/test_public_finance_experiment.py`.

**Interfaces — Produces:**
- **`public_shares(records, start) -> dict`:** means over months ≥ start of:
  - UI, assistance, public wages and purchases, each as a share of total income (wages + profits + transfers);
  - the public employment share of employees;
  - the realised replacement rate (UI paid ÷ the recipients' last gross wage);
  - shortfall months;
  - the treasury ÷ the monthly budget.
- **`experiments/public_finance.py`:**
  - the arms `<arm>_pf` for every plan B arm (`books` … `founding`, `learning_no_owner`, `types_flat`), each with `public_finance=True` on `MIXED_ECONOMY_POLICY`, baseline the same arm pooled (from `results/survival_b.json` when present, else rerun);
  - sweeps on `founding_pf`: `ui_months` 12, `assist_share` 0.2 and 0.4;
  - rows: plan B's row plus `public_shares` and `welfare_vs_wage`;
  - checks: plan B's, plus `pooled_matches_survival_b` (the pooled rows equal `results/survival_b.json` field by field; skipped with a note if absent; False if no shared field);
  - writes `results/public_finance.json`; same CLI as `survival_b`.

- [ ] **Step 1: Failing tests.**
  - One synthetic test per measure.
  - `test_identities_everything_on_pf` (slow: `founding_pf`, seeds 0 and 1, 120 months: every identity, the pool and its cross-check exact; money ≥ 0; UI, assistance, public employment and purchases all > 0).
  - `test_public_finance_inert_off` (slow: changed public-finance parameters with the switch off → every pin).
  - `test_quick_public_finance_writes_json` (slow: `books_pf`, `founding_pf`, seeds 0–1, quick; every check true; ≤ 30 s).
- [ ] **Step 2–4:** run (FAIL), implement, run `uv run pytest -q --durations=10`. Expected: PASS, every slow test ≤ 30 s.
- [ ] **Step 5: Commit** `git commit -m "feat: public finance measures and experiment"`

### Task 7: Run and write `docs/results/13-public-finance.md`

- [ ] **Step 1: Run** `uv run python -m experiments.public_finance --workers 8 --out results` in the background. Every check must be true; otherwise stop and report.
- [ ] **Step 2: Write** the document, in the style of `12-survival-b.md`. Sections:
  1. setup;
  2. benefits: UI and assistance against 0.5–1% and about 1% of income, and the replacement rate realised;
  3. the public employer: share of jobs against 15–20%, and the public wage;
  4. purchases and the budget: the treasury balance and shortfalls;
  5. firm survival, pooled against public finance, per arm: 1, 5 and 10 years against 79.6 / 50.6 / 34.7%, plus hazard by age and size;
  6. heads and solo share, labour-force u;
  7. the profit pool;
  8. built in against genuine;
  9. sweeps and limits (no pensions, no borrowing, full take-up, the missing fixed operating cost).
- [ ] **Step 3: Trace.** Every number is traced to the JSON by a committed script, `experiments/trace_public_finance.py`. Report the mean ± sd (ddof 1) with n = 5, and paired steps against the pooled arm.
- [ ] **Step 4: Commit** `git commit -m "docs: public finance results"`

## Done when

- `uv run pytest -q` passes, slow tests included.
- Every check in `results/public_finance.json` is true.
- The results document traces every number to that file.

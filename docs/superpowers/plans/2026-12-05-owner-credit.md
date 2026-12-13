# Owner Credit and Bank Resolution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Behind three switches, add:
- the firm's legal form (a sole proprietor's one pot; a company's lawful distributions);
- self-employed underwriting of household loans;
- a bail-in that recapitalises the bank.

The plan also counts bank failures as episodes, and reruns the plan B arms, pooled and under public finance, as a ladder of the three switches.

**Architecture:**
- Each switch extends the config of the layer it changes:
  - `SurvivalConfig.legal_form`;
  - `MoneyConfig.self_employed_underwriting`;
  - `BankingConfig.bail_in_amount`.
- Stateful code goes in `economy.py`, beside the step it changes:
  - step 4, `_instalments_at`;
  - step 7, `_household_borrowing`;
  - step 15, `_bank_month_end_at`.
- Failure episodes are counted in `bank.py`'s `BankMonth` and reported on `BanksRecord`. A pure measure in `banking_measures.py` reads them.
- A new `experiments/owner_credit.py` runs the ladder. `docs/results/14-owner-credit.md` reports it and corrects the failure counts in `13-public-finance.md`.

**Tech Stack:** Python 3.14, uv, numpy, pytest (`@pytest.mark.slow` ≤ 30 s each).

**Spec:** `docs/superpowers/specs/2026-12-05-owner-credit-design.md`. Background:
- The diagnosis: `.superpowers/sdd/2026-12-04-public-finance/bank-failure-diagnosis.md`.
- Its trace scripts: `.superpowers/sdd/2026-12-04-public-finance/bank-failure-trace/`.
- The bail-in rules: `docs/superpowers/specs/2026-11-21-causal-credit-design.md` §4.7.
- The owner's books, draws and the `guarantee` rule: `docs/superpowers/specs/2026-11-29-firm-survival-design.md`, layer 2.

## Global Constraints

- **Default off, bit-identical.** All three switches default off (`legal_form=False`, `self_employed_underwriting=False`, `bail_in_amount="loss"`). With them off these are bit-identical:
  - every existing pin and fingerprint (the plan A pins, `tests/test_survival_checks.py`, `tests/test_survival_b_pins.py`);
  - the public-finance experiment's rows.
  The new record fields change no behaviour.
- **Nothing is drawn.** No switch draws a random number, on or off.
- **Whole coins and exact identities**, in every month of every arm:
  - M + E − L = M₀ + E₀ + C;
  - the per-bank books;
  - the capital identity;
  - `firm_cash_gap()`;
  - the profit pool.
  Every coin moved is posted with `_post`.
- **Spec values:**
  - Legal form follows the staff each month: no staff = sole proprietor; staff = company.
  - The company's distribution tests:
    - ability to pay: cash after the draw ≥ `_payroll_owed(head)` + `_firm_due(head)`;
    - balance sheet: cash after the draw + `_book_coins(head)` ≥ `_firm_owed(head)`.
  - Self-employed underwriting: a capitalist head whose firm is younger than `underwriting_months` (12) has verified income 0.
  - The recapitalisation amount is loss + max(ceil(`capital_ratio_min` × loans), `equity0`).
- **`legal_form` needs `guarantee`**, which is the closure liability for both forms. It is validated in `_NEEDS`, not implied.
- **No forcing.** Nothing is tuned to failures, survival or the heads share. Report the results, never tune them.
- **Commits.** No attribution trailer on any commit.

## Review Focus

1. **A head owing at two banks with firm cash for only one instalment.** Lenders are served in index order (ruling S9). The first lender's draw is made and paid. The second lender sees what is left and is missed if it is short. Pinned in Task 2.
2. **A company whose payroll and debt due exceed its cash, or whose book equity is negative.** It draws 0, the instalment is missed as today, and the firm's own obligations are untouched. Pinned in Task 2.
3. **A recapitalisation the creditors cannot fully cover** (few uninsured balances, fund off or at its cap). All they hold is converted. Equity ends below the target, or below 0 with the existing deficit and `insolvent` flag, and both identities stay exact. Pinned in Task 4.
4. **An heir taking over an old firm.** Its verified income counts only its own months: the window starts at `_income_start`, and the firm's age decides the 12-month test. No heir borrows on the dead owner's draws. Pinned in Task 3.
5. **A bank already at zero equity with the switch off.** It is counted in `zero_equity` every month. Its repeat bail-ins count in `bank_failures` but not in `failure_episodes`. Pinned in Task 1.

---

### Task 1: Failure episodes, zero-equity months and the failure measures

**Files:**
- Modify: `src/econostockes/bank.py` (`BankMonth`, `Bank.start_month`, `Bank.bail_in`), `src/econostockes/record.py` (`BanksRecord`), `src/econostockes/economy.py` (`_banks_record`, about line 6955), `src/econostockes/banking_measures.py`.
- Test: `tests/test_bank_failure_count.py`.

**Interfaces — Produces:**
- **`BankMonth.failure_episodes: int = 0`**, and **`Bank.equity_start: int`**, set in `start_month()` to the equity at that moment (the previous month's end, after the investors).
- **`Bank.bail_in(...)`** adds `int(failure and self.equity_start > 0)` to `month.failure_episodes`.
- **`BanksRecord`**, two fields appended with defaults:
  - `failure_episodes: np.ndarray | None = None`, int64 per bank;
  - `zero_equity: np.ndarray | None = None`, bool per bank, equity ≤ 0 at record time.
  `_banks_record` fills both.
- **`banking_measures.failure_measures(records, start: int) -> dict`**, over months ≥ `start`. It returns NaN-free numbers, or None for a run without `banks` records. The keys:
  - `bank_failures`, the sum of `monetary.bank_failures`;
  - `failure_episodes`, the sum over banks and months;
  - `zero_equity_bank_months`;
  - `credit_dead_months`, months with every bank zero-equity;
  - `hh_write_offs` and `firm_write_offs`, sums of the monetary fields;
  - `mean_loans` and `mean_money_stock`, means of `monetary.loans` and `monetary.money_stock`.

- [ ] **Step 1: Write the failing tests** (helpers `failed` and `economy` as in `tests/test_economy_bail_in_banks.py`).
  - `test_first_failure_is_an_episode`: as `test_loss_stays_at_the_failed_bank` (a bank with its own founding equity), call `bank.start_month()` while equity > 0, write off to −100, then `e._bank_month_end()`. Assert `bank.month.bank_failures == 1`, `bank.month.failure_episodes == 1`, and the record's `failure_episodes[b] == 1` and `zero_equity[b]` True.
  - **[Review Focus 5]** `test_repeat_failure_at_zero_is_not_an_episode`: after the first failure, call `bank.start_month()` (equity 0) and impose a 2-coin loss (`bank.pay_out(2, "premium")`), then `_bank_month_end()`. Assert `bank_failures == 1` and `failure_episodes == 0`.
  - `test_failure_measures_counts`: synthetic records, three months, two banks: episodes `[1,0],[0,0],[0,0]`; zero_equity `[T,F],[T,F],[T,T]`; `bank_failures` 1, 1, 2. With start 0, expect `failure_episodes == 1`, `zero_equity_bank_months == 4`, `credit_dead_months == 1`, `bank_failures == 4`.
  - `test_failure_measures_none_without_banks`: records with `monetary.banks` None → None.
- [ ] **Step 2: Run** `uv run pytest tests/test_bank_failure_count.py -q`. Expected: FAIL (`failure_episodes` undefined).
- [ ] **Step 3: Implement** the fields, the count in `Bank.bail_in` and `failure_measures`.
- [ ] **Step 4: Run** the file, `tests/test_economy_bail_in_banks.py`, `tests/test_economy_bank_failure.py`, `tests/test_survival_b_pins.py` and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: count bank failure episodes and zero-equity months"`

### Task 2: Legal form: the owner pays its household debt from the firm

**Files:**
- Modify: `src/econostockes/survival.py` (`legal_form: bool = False`, added to `_BOOLS` and `_SWITCHES`; `("legal_form", "guarantee")` in `_NEEDS`), `src/econostockes/economy.py` (`_instalments_at`, about line 5754; a new `_owner_debt_draw`).
- Test: `tests/test_owner_debt.py`; extend `tests/test_survival_config.py`.

**Interfaces:**
- **Consumes:** `_payroll_owed`, `_firm_due`, `_book_coins` and `_firm_owed` (existing).
- **Produces:**
  - `Economy._lawful_draw(head: int) -> int`: the most the firm may pay its owner now.
    - A firm with no staff (`len(self._staff[head]) == 0`) is a sole proprietor: `firm_cash[head]`.
    - Otherwise: max(0, min(cash − `_payroll_owed(head)` − `_firm_due(head)`, cash + `_book_coins(head)` − `_firm_owed(head)`)).
  - `Economy._owner_debt_draw(head: int, gap: int) -> int`: draws c = gap if `_lawful_draw(head)` ≥ gap, else 0 (a part would not save the loan, so nothing moves), and returns it. Booking:
    - `firm_cash` −c, `money` +c, `_post(cash_bank, deposit_bank, c)`, `_draws` +c;
    - `_undrawn` −u, with u = min(c, max(`_undrawn`, 0)), and `_equity` −(c − u);
    - `_cash_flow("draws", c)`.

**Rule:** in `_instalments_at`, after `total` is computed and before the all-or-nothing test. Under `survival.legal_form`, a `CAPITALIST` head with `money < total` calls `_owner_debt_draw(agent, total − money)`. Everything after that is unchanged. Each lender is handled in index order, so the next lender sees the cash left.

- [ ] **Step 1: Write the failing tests** (helpers `_economy`, `_firm` and `_start_books` from `tests/test_survival_books.py` and `tests/test_survival_draws.py`; household credit on, `legal_form=True, guarantee=True`; a loan with instalment 30 via `bank.lend_household` with the instalment set as in `tests/test_economy_underwriting.loan`).
  - `test_sole_proprietor_pays_from_firm_cash`: no staff, money 10, cash 100. After `e._household_instalments()`: the loan is paid, `firm_cash == 80`, `_draws == 20`, `hh_missed == 0`, `firm_cash_gap() == 0`, and the bank identities hold.
  - `test_draw_takes_undrawn_then_equity`: undrawn 5 and a gap of 20 → `_undrawn == 0` and `_equity` down by 15.
  - `test_company_draws_within_the_tests`: one employee at a posted wage of 50, cash 100, `_firm_due` 0, book ≥ owed, money 0, instalment 30. The lawful draw is 50 ≥ 30, so it draws 30, the loan is paid, and `firm_cash == 70`.
  - **[Review Focus 2]** `test_company_keeps_payroll_and_debt_due`: the same firm with cash 60. The lawful draw is 10 < 30, so it draws 0, the instalment is missed (`hh_missed == 1`), and `firm_cash == 60`, `money == 0`.
  - **[Review Focus 2]** `test_company_with_negative_book_equity_draws_nothing`: `_firm_owed` > cash + book → draw 0, the instalment missed, `firm_cash` unchanged.
  - **[Review Focus 1]** `test_two_lenders_served_in_order`: loans at banks 0 and 1, instalment 30 each, money 0, solo cash 40. Bank 0 is paid from a draw of 30. Bank 1's gap of 30 exceeds the 10 left, so it draws 0 and is missed. `firm_cash == 10`.
  - `test_switch_off_unchanged`: same setup, `legal_form=False` → missed, `firm_cash == 100`.
  - In `tests/test_survival_config.py`: `test_legal_form_needs_guarantee` (ValueError).
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, `tests/test_survival_draws.py`, `tests/test_survival_books.py`, `tests/test_survival_config.py`, `tests/test_survival_b_pins.py` and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: legal form, the owner pays its household debt from the firm"`

### Task 3: Self-employed underwriting

**Files:**
- Modify: `src/econostockes/money.py` (`self_employed_underwriting: bool = False` in `MoneyConfig`, added to the bool list. Validation: it needs `hh_credit_enabled` and one of `smooth_underwriting`, `hh_smoothing_trigger`, else ValueError), `src/econostockes/economy.py` (`_household_borrowing`, about line 6100; a new `_verified_income`).
- Test: `tests/test_self_employed_underwriting.py`; extend `tests/test_causal_config.py`.

**Interfaces — Produces:**
- **`Economy._verified_income(income: np.ndarray) -> np.ndarray`:** a copy of `income`.
  - For each `CAPITALIST` head with `month − _founded_month < underwriting_months`, the value is 0.
  - For older heads it is the trailing mean over `month − max(_income_start, _founded_month)` months (`_income_window.mean(available, full=True)`), the founding month included.
  - Every other agent keeps its value.
- Under the switch, `_household_borrowing` passes both `ybar` (`_trailing_income()`) and `income` (`_expected_income()`) through `_verified_income`. The payment cap and the trigger then read verified income.

- [ ] **Step 1: Write the failing tests** (helpers `economy` and `trigger_economy` from `tests/test_economy_underwriting.py`; switch on).
  - `test_young_head_gets_no_household_loan`: agent 0 a capitalist head founded 5 months ago, trailing income 100, money 30, last income 50 → no loan. The same agent with the switch off borrows 70.
  - `test_old_head_borrows_on_income_since_founding`: founded 13 months ago, with a 12-month window of 40 (pushed after founding) → borrows 40 − money.
  - `test_worker_unchanged`: a non-head borrows as without the switch.
  - **[Review Focus 4]** `test_heir_counts_only_its_own_months`: firm age 30, `_income_start = month − 3`, the last 3 window months 60 and the earlier ones 200 → verified income = 3 × 60 ÷ 12 = 15.
  - In `tests/test_causal_config.py`: `test_self_employed_underwriting_needs_windows` (ValueError without both trailing switches, and without household credit).
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, `tests/test_economy_underwriting.py`, `tests/test_economy_household_credit.py` and the pins. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: self-employed underwriting of household loans"`

### Task 4: A bail-in that recapitalises

**Files:**
- Modify: `src/econostockes/banking.py` (`BAIL_IN_AMOUNTS = ("loss", "recapitalise")`, `bail_in_amount: str = "loss"`, `_require_choice`), `src/econostockes/economy.py` (init check: "recapitalise" needs `money_config.bank_failure == "bankrupt"`, else ValueError; `_bank_month_end_at`, about line 6600; a new `_recap_target`).
- Test: `tests/test_recap_bail_in.py`; extend `tests/test_banking_config.py`.

**Interfaces — Produces:**
- **`Economy._recap_target(b: int) -> int`:** max(ceil(`_exact_fraction(capital_ratio_min)` × `bank.loans`), `bank.equity0`).
- **In `_bank_month_end_at`, under "bankrupt":** with `loss > 0` the call becomes `_bail_in(b, loss + target, failure=not bank.insolvent)`, with target = `_recap_target(b)` under "recapitalise" and 0 otherwise.
- **Unchanged:** `_bail_in_bank` and `_bail_in_all_holders` (they cut the amount they are given), the `insolvent` and `deficit` lines after, and the investors.

- [ ] **Step 1: Write the failing tests** (helper `failed(balances, loss, ...)` from `tests/test_economy_bail_in_banks.py`, with `bail_in_amount="recapitalise"`; its bank has `equity0` 0).
  - `test_bail_in_restores_the_capital_requirement`: `failed([500, 500], 100, cover=100)`, so loans 900 and target ceil(0.08 × 900) = 72. After `e._bank_month_end()`: `bank.equity == 72`, `bank.month.bail_in == 172`, the creditors' cuts sum to 172 and match their new shares, `not bank.insolvent`, and the identities hold.
  - `test_target_floor_is_founding_capital`: set `bank.equity0` above the ratio term → equity ends at `equity0`.
  - **[Review Focus 3]** `test_short_creditors_leave_a_deficit`:
    - `failed([150], 100, cover=150, dgs=False)`: loans 50, target 4, nothing uninsured to cut;
    - equity stays −100, `bank.insolvent` and `deficit == 100`, identities hold.
  - `test_fund_pays_the_recapitalisation_within_cover`: `failed([150], 100, cover=150, fund=50)`. The fund pays min(100 + 4, insured total 150) = 104 (balance first, then the treasury loan or creation, as `GuaranteeFund.pay`). Equity ends at 4 and the identities hold.
  - `test_loss_amount_unchanged`: the same failure with `bail_in_amount="loss"` → equity 0 (today).
  - In `tests/test_banking_config.py`: a bad `bail_in_amount` → ValueError; "recapitalise" without "bankrupt" → ValueError at `Economy` init.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, `tests/test_economy_bail_in_banks.py`, `tests/test_economy_bank_failure.py`, `tests/test_dgs.py` and the pins. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: a bail-in that recapitalises to the capital requirement"`

### Task 5: The ladder experiment

**Files:**
- Modify: `experiments/survival_b.py` (`_plan_b_row` gains `config: tuple | None = None`, which is (econ, money, banking, capital, sv) and defaults to `arm_config(arm)`).
- Create: `experiments/owner_credit.py`.
- Test: `tests/test_owner_credit_experiment.py`.

**Interfaces:**
- **Consumes:**
  - `public_finance.arm_config(arm)` → (econ, money, banking, capital, sv, policy);
  - `public_finance.POOLED`;
  - `survival_b._plan_b_row`, `survival_b._plan_b_checks`;
  - `banking_measures.failure_measures` (Task 1);
  - the three switches (Tasks 2–4).
- **Produces** `experiments/owner_credit.py` with:
  - **`BASES`**: `public_finance.POOLED` + `tuple(f"{a}_pf" for a in public_finance.POOLED)`.
  - **`RUNGS`**: `("", "_legal", "_legal_uw", "_legal_uw_recap")`. Each rung adds one switch to the one before:
    - `_legal`: `sv.legal_form = sv.guarantee = True`;
    - `_legal_uw`: `money.self_employed_underwriting = True`;
    - `_legal_uw_recap`: `banking.bail_in_amount = "recapitalise"`.
  - **`ARMS`** = base + rung for every pair; `baseline_of(arm)` is the previous rung, or None for rung 0.
  - **`arm_config(arm) -> tuple`**: the six-tuple, as `public_finance.arm_config`.
  - **`run_experiment(out_dir, *, quick=False, seeds=SEEDS, workers=1, arms=None) -> dict`**. It writes `owner_credit.json` with the same layout as `public_finance.json`:
    - each row is plan B's row, plus `credit` (`failure_measures(records, start)`), plus `public_shares` and `pool.government_spending` on the `_pf` bases, as `public_finance._run_one` does;
    - `steps` are against `baseline_of`.
  - **Checks:**
    - plan B's checks;
    - `treasury_nonnegative`;
    - `rung0_matches_public_finance`: every rung-0 row equals `results/public_finance.json`'s row of the same arm and seed on the fields both hold (`survival_b._common_equal`). It is None with a logged note when the file is absent, at another size, or missing an arm or a seed.
  - CLI as `experiments.public_finance`.

- [ ] **Step 1: Write the failing tests.**
  - `test_arm_names_and_baselines`: 16 bases × 4 rungs; `baseline_of("books_pf_legal_uw") == "books_pf_legal"`; `baseline_of("books") is None`.
  - `test_rung_configs_add_one_switch_each`: compare the configs of consecutive rungs.
  - `test_rung0_is_public_finance_config`: `arm_config("founding_pf") == public_finance.arm_config("founding_pf")`.
  - (slow) `test_quick_ladder_writes_json`: `books_pf` with its rungs, seeds 0–1, quick. Every check true or None; `credit` in every row; ≤ 30 s.
  - (slow) `test_identities_full_ladder_top`: `founding_pf_legal_uw_recap`, seeds 0 and 1, 120 months at the quick size. Every identity exact every month, money and firm cash ≥ 0.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q --durations=10`. Expected: PASS, every slow test ≤ 30 s.
- [ ] **Step 5: Commit** `git commit -m "feat: owner credit ladder experiment"`

### Task 6: Run, `docs/results/14-owner-credit.md`, and the correction to 13

- [ ] **Step 1: Run.**
  - In the background: `uv run python -m experiments.owner_credit --workers 8 --out results`. That is 320 runs, about 2.5 hours at 8 workers.
  - Every check must be true, with `rung0_matches_public_finance` True. Otherwise stop and report.
- [ ] **Step 2: Write** `docs/results/14-owner-credit.md`, in the style of `13-public-finance.md`. Sections:
  1. setup and the three switches;
  2. bank failures, as episodes, zero-equity bank-months and credit-dead months, by rung, pooled and PF, against the calm-time reference of about 0.1 a decade for ten banks;
  3. the credit books: household and firm write-offs, mean loans, the money stock;
  4. firm survival at 1, 5 and 10 years and hazards, by rung, against plan B's targets;
  5. heads, solo share, labour-force u;
  6. the public-finance measures under the top rung;
  7. built in against genuine;
  8. limits: no sale to a healthy bank (several-banks layer 3); legal form follows the staff; every company's bank debt is guaranteed.
- [ ] **Step 3: Correct** `docs/results/13-public-finance.md`, section 4 and the summary lines that quote bank failures.
  - Add the rung-0 `failure_episodes` and `zero_equity_bank_months` beside `bank_failures`.
  - Name the PF arms whose banks were credit-dead for the window.
  - Replace "cause not found" with a pointer to the diagnosis and to `14-owner-credit.md`.
- [ ] **Step 4: Trace.** Every number is traced to the JSON by `experiments/trace_owner_credit.py`, in the pattern of `experiments/trace_public_finance.py`: mean ± sd (ddof 1), n = 5, paired steps against the previous rung. Update `trace_public_finance.py` for the numbers added to 13.
- [ ] **Step 5: Commit** `git commit -m "docs: owner credit results; bank failures in 13 restated as episodes"`

## Done when

- `uv run pytest -q` passes, slow tests included.
- Every check in `results/owner_credit.json` is true.
- Both results documents trace every number to their JSON files.

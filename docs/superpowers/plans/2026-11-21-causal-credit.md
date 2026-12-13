# Causal Credit (Stage 3 Addendum) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give agents and the bank the nine behaviours of the causal-credit addendum (monthly payroll, payroll kept apart, instalments reserved, trailing-window underwriting, the smoothing trigger, real non-accrual, payout above a target, bank failure with bail-in and investors), each behind its own switch that defaults off, then measure them: experiment A (the Wright switches with the bank off) and experiment B (the cumulative credit ladder), written up as `docs/results/08-credit-causes.md`.

**Architecture:** The two Wright switches go in `EconomyConfig`, because they change Wright's rules W1 and E1, which `economy.py` owns. The seven credit switches go in `MoneyConfig`. Trailing means are kept by a small `Trailing` class in a new `window.py`. The bank's books (`bank.py`) gain interest in suspense, a share register, bail-in and investment, and as today they never hold coins. `Economy` moves the coins at the month steps fixed below. A new experiment script writes `results/credit_causes.json`, and the report is written from that file.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-21-causal-credit-design.md` (binding), whose parent is `docs/superpowers/specs/2026-11-20-money-and-inflation-design.md` (section 5 targets). Evidence: `.superpowers/sdd/2026-11-20-money-and-inflation-3a/rootcause-report.md`. The scratch counterfactuals in `rc_lib.py` (`monthly_wage`, `reserve_debt`, `wc_reserve`, `ocf_smooth`, `cash_profit`) are the tested prototypes for Tasks 2–7. Where this plan differs from them, the plan follows the addendum: for example, payroll draws come from the economy's generator, and the rollover is not unconditional.

## Global Constraints

- Python `>=3.14`; only `numpy`, `scipy`, `matplotlib`, plus `pytest` for development; everything runs through `uv run`.
- **No forced behaviour (owner's rule).** No top-up to a set level, no quota, and no ordering chosen to make the numbers come out. Every rule below is a behaviour the addendum names.
- **Every new switch defaults off, and with all switches off the model is bit-identical.** Both fingerprints in `tests/test_snapshots.py` must pass, and that file is not modified. Every test in `tests/test_money_checks.py` must pass unmodified.
- **The Wright switches live in `EconomyConfig`:** `monthly_payroll: bool = False` and `owner_keeps_payroll: bool = False`, both valid in either revenue mode. They add random draws only when on, and only `monthly_payroll` draws at all.
- **Credit switches live in `MoneyConfig`:** `hh_reserve_instalments`, `smooth_underwriting`, `hh_smoothing_trigger`, `cash_interest_income`, `payout_above_target` (all `bool = False`) and `bank_failure: str = "recapitalise"`. None of them changes `is_default`, so with the bank off they are inert. None of them draws a random number.
- **Parameters** (spec values): `underwriting_months = 12` (spec range 3–12; valid: whole ≥ 1); `capital_target_ratio = 0.18` (valid (0, 1]); `invest_share = 0.2` (valid [0, 1]); `bank_failure` is one of `("recapitalise", "bankrupt")`. Constants in `money.py`: `INVESTOR_WINDOW_MONTHS = 12` and `INVESTOR_BUFFER_MONTHS = 3`.
- Combining `bank_failure="bankrupt"` with `bank_owner="treasury"` raises `ValueError` naming `bank_failure`, because a share register needs private owners.
- Every invalid value raises `ValueError` naming the field, NaN included. A bool must be a `bool`, and a whole number an `int`/`np.integer` that is not a `bool`.
- Money is whole coins. Agents' money, firm cash and the treasury never go negative.
- **Identity, exact every month:** M + E − L = M₀ + E₀ + C. Interest in suspense is outside both L and E, so suspending it or cancelling it leaves M, E and L unchanged; paying it moves coins from M to E. A bail-in moves coins from M to E. An investment moves coins from M to E. A share purchase or bail-in creates nothing, so C is unchanged. The month's money change adds up as: new loans − principal − interest paid (suspense paid included) + bank tax + payout + legal − recap from treasury + issued − withdrawn − `bail_in` − `invested`.
- Experiments and reports: nothing is tuned between arms or rungs. `results/` is git-ignored.
- Tests marked `@pytest.mark.slow` run up to 30 s each; all others under 1 s.
- Not modified: `tests/test_snapshots.py`, `tests/test_money_checks.py`, every other existing test, `experiments/money_smoke.py` (only imported), earlier result documents, the specs, `policy.py` and `system.py`.
- Commit messages are plain, with no `Co-Authored-By` or other attribution trailer. Each commit step stages the files listed under its task.

## Review Focus

1. **A firm that ends and is founded again within one month, or is founded at the month's last activation.** The new staff are paid once at the new slot (month end for the last activation), and the old bucket entry pays nothing. The test goes in Task 2.
2. **A bail-in where most holders have 0 or 1 coins.** The cuts add up to the loss exactly, nobody goes below 0, and the identity holds. The test goes in Task 9.
3. **Investment just after a failure, at equity 0 with shares outstanding.** Each coin buys one share. A purchase that would buy 0 shares takes no coins. The test goes in Task 10.
4. **A borrower with interest in suspense who is charged off or dies.** At death the estate pays accrued interest, then suspense, then principal. Anything unpaid is written off: only the principal is a loss, and the suspense is cancelled. The heir starts with no debt. The test goes in Task 7.
5. **Fewer months of history than the window** (month 0, an heir, a firm founded last month). The mean is taken over the months available, with no division by zero, and 0 months gives an expected income of 0, so no loan is made. The test goes in Task 5.

## Month order (decision; the addendum leaves it to the builder)

Step numbers follow the `economy.py` docstring. Steps marked † are new or changed.

| # | Step | Change | Task |
|---|---|---|---|
| 1 † | Save last month's values | Push the last month's income, sales and wage bill onto the trailing windows | 5 |
| 4 † | Household instalments | Under 4.5: suspend unpaid interest; pay interest, then suspense, then principal | 7 |
| 5 † | Firm lines | Under 4.4: trailing-window sales and cash flow | 5 |
| 7 † | Household borrowing | Under 4.4: trailing income and no top-up; under the trigger: the smoothing rule | 5, 6 |
| 8 † | Activations | Under 4.1: the activation sequence is drawn as today, then the payroll slots (one `rng.integers(N, size=k)` call). W1 never runs inside an activation. Payroll bucket s runs right after activation s, and bucket N after the last activation, before clearing. E1's upper bound is `_spend_cap` (4.2, 4.3) | 2, 3, 4 |
| 10 † | Firm repayment | Under 4.4: the rollover test on the trailing window including this month; under 4.5: suspense | 5, 7 |
| 14 † | Deaths | The heir's income window restarts; the bank's claim includes suspense; shares stay with the slot | 5, 7, 9 |
| 15 † | Bank month end | Profit and tax as today. Payout: today's rule, or under 4.6 the equity above the target; split by shares under `"bankrupt"`. Then, if E < 0: bail-in (`"bankrupt"`) or recapitalisation (`"recapitalise"`) | 8, 9 |
| 17b † | Investors (`"bankrupt"` only), after the price index and the policy rate, so that the 12-month inflation and profit windows both end this month; then the bank records month-end equity | 10 |

The failed bank is resolved in place at step 15: it keeps its loans and carries on with equity 0, so no new bank is founded.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/economy.py` (modify) | `EconomyConfig` switches; payroll slots; `_spend_cap`; windows; suspense handling; payout, bail-in and investor steps |
| `src/econostockes/money.py` (modify) | New `MoneyConfig` fields and validation; `investors_buy`; investor constants |
| `src/econostockes/bank.py` (modify) | Suspense; `capital_target`; share register; `bail_in`; `invest`; profit and equity windows; new `BankMonth` fields |
| `src/econostockes/window.py` (create) | `Trailing`: per-index trailing means over the available months |
| `src/econostockes/record.py` (modify) | `MonetaryRecord` gains the four new `BankMonth` fields |
| `src/econostockes/inflation.py` (modify) | `zero_wage_share`, `zero_wage_run_share`, `capitalist_median_life` |
| `experiments/credit_causes.py` (create) | Experiments A and B, writing `results/credit_causes.json` |
| `docs/results/08-credit-causes.md` (create) | The results document |
| Tests | `tests/test_causal_config.py`, `tests/test_causal_checks.py`, `tests/test_window.py`, `tests/test_economy_payroll.py`, `tests/test_economy_underwriting.py`, `tests/test_economy_suspense.py`, `tests/test_economy_bank_failure.py`, `tests/test_credit_causes_experiment.py` |

Every economy test file uses the helper from plan 3a (`economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw)`) together with `BANK = dict(bank_enabled=True, price_response_enabled=True)`. Hand-built states (a firm, a loan, window rows) are set directly on the economy and the bank, and then the single step under test is called.

---

### Task 1: Switches, validation and the bit-identity checks

**Files:**
- Modify: `src/econostockes/economy.py` (`EconomyConfig`), `src/econostockes/money.py` (`MoneyConfig`), `src/econostockes/bank.py` (`BankMonth`), `src/econostockes/record.py` (`MonetaryRecord`)
- Test: `tests/test_causal_config.py`, `tests/test_causal_checks.py`

**Interfaces:**
- Produces: the `EconomyConfig` and `MoneyConfig` fields listed in Global Constraints. `BankMonth` and `MonetaryRecord` gain `interest_suspended`, `interest_cancelled`, `bail_in` and `invested` (int, 0 by default in `BankMonth`). They are placed after `hh_chargeoffs`, which keeps `test_economy_money`'s check that the record carries every `BankMonth` field.
- Produces, in `tests/test_causal_checks.py`: `CREDIT_SWITCHES`, a list of `(name, MoneyConfig kwargs)` pairs: `hh_reserve_instalments`, `smooth_underwriting`, `hh_smoothing_trigger`, `cash_interest_income`, `payout_above_target`, and `bank_failure="bankrupt"`. Also `run_hash(money, economy_kw) -> str`: 300 agents, a random graph of 4 nodes, `MIXED_ECONOMY_POLICY`, 24 months, with seed 5. It hashes the class counts, flows, node money, taxes, welfare and treasury each month, the `MonetaryRecord` scalars `money_stock`, `loans` and `bank_equity` when present, and the final money, homes and employers.

- [ ] **Step 1: Write the failing tests.** `tests/test_causal_config.py`:
  - `test_bad_value_raises_naming_the_field`, parametrised over `("monthly_payroll", 1)`, `("owner_keeps_payroll", "on")` (both `EconomyConfig`), `("hh_reserve_instalments", 0)`, `("smooth_underwriting", None)`, `("hh_smoothing_trigger", 1)`, `("cash_interest_income", "yes")`, `("payout_above_target", 0)`, `("underwriting_months", 0)`, `("underwriting_months", 2.5)`, `("underwriting_months", True)`, `("capital_target_ratio", 0.0)`, `("capital_target_ratio", NAN)`, `("invest_share", 1.5)`, `("invest_share", NAN)` and `("bank_failure", "rescue")`. Each must raise `ValueError` matching the name.
  - `test_bankrupt_needs_private_owners`: `MoneyConfig(bank_failure="bankrupt", bank_owner="treasury")` raises, matching `bank_failure`.
  - `test_defaults_off_and_pinned`: every switch is False, `bank_failure == "recapitalise"`, `(underwriting_months, capital_target_ratio, invest_share) == (12, 0.18, 0.2)`, and `MoneyConfig(**{k: True for k in the five bools}, bank_failure="bankrupt").is_default`.

  `tests/test_causal_checks.py`. The tests tagged **[bit-identity]** are the ones that prove each switch leaves the off model unchanged:
  - **[bit-identity]** `test_new_fields_inert_with_bank_off_match_fingerprints`: the two fingerprint runs of `test_money_checks.test_everything_off_is_bit_identical`, with `MoneyConfig(**all five bools True, bank_failure="bankrupt", underwriting_months=3, invest_share=0.5)`, give `FINGERPRINT_SEED7` and `FINGERPRINT_POLICY_SEED7`.
  - **[bit-identity]** `test_wright_switches_off_match_fingerprints`: the same two runs with `EconomyConfig(n_agents=600, monthly_payroll=False, owner_keeps_payroll=False)` give the same fingerprints.
  - **[bit-identity]** `test_credit_switch_alone_with_credit_off_is_bit_identical[name]`, over `CREDIT_SWITCHES`: `run_hash(MoneyConfig(**BANK, firm_credit_enabled=False, hh_credit_enabled=False, **kw), {})` equals the same call without `kw`.
- [ ] **Step 2: Run them to verify they fail.** `uv run pytest tests/test_causal_config.py tests/test_causal_checks.py -v`: they FAIL with `TypeError` (unexpected keyword).
- [ ] **Step 3: Add the fields and their validation.** Use the existing `_require_*` helpers in `money.py`. `EconomyConfig` needs a bool check with the same message form.
- [ ] **Step 4: Run them to verify they pass, then run the whole suite.** `uv run pytest -q -m "not slow"`: all PASS.
- [ ] **Step 5: Commit.** `git add src/econostockes/{economy,money,bank,record}.py tests/test_causal_config.py tests/test_causal_checks.py && git commit -m "feat: causal-credit switches, all off by default"`

---

### Task 2: Monthly payroll (4.1, `monthly_payroll`)

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_payroll.py`

**Interfaces:**
- Consumes: `EconomyConfig.monthly_payroll`.
- Produces, on `Economy`:
  - `_payroll_slot: np.ndarray`: per head, the bucket for this month (int64, −1 for none).
  - `_payroll_due: list[list[int]]`: N + 1 buckets of heads, in the order they were appended.
  - `_activation_pos: int`: the position of the activation now running.
  - `_draw_payroll_slots() -> None`: at the start of step 8, every head with staff whose type is CAPITALIST or STATE, in index order, gets `rng.integers(N, size=k)`.
  - `_assign_founding_slot(head: int) -> None`: called at the capitalist founding in H1 and at the manager's founding in `_found_state_firm`, only when the switch is on. With t = `_activation_pos`, the slot is `t + 1 + rng.integers(N − t − 1)` when t < N − 1, and N otherwise. It overwrites any earlier slot.
  - `_run_payroll(bucket: int) -> None`: for each head in the bucket whose `_payroll_slot` still equals `bucket` and that has staff, a CAPITALIST head runs `_pay_staff(head)` and a STATE head runs `_state_wages_rule(head)`. A STATE head's bailout draw and its firing for lack of cash therefore happen at its payroll slot. A co-op runs nothing.
  - `_pay_staff(head: int) -> None`: today's capitalist W1 body, moved unchanged. Under the switch, `_wage_payment_rule` does nothing; with the switch off it calls `_pay_staff` or `_state_wages_rule` as today.
- H1 and F1 still run at every activation.

- [ ] **Step 1: Write the failing tests.**
  - `test_never_activated_employer_still_pays_once`: head 0 with staff [1, 2], money 1,000, `monkeypatch.setattr(e, "_activate", lambda a: None)`. After one month with the switch on, `agent_wage_income[[1, 2]]` are both in [10, 90] and `agent_wages_paid[0]` is their sum. With the switch off, both are 0.
  - `test_each_employee_paid_at_most_once_per_employer_a_month`: wrap `_pay_wage` to log `(month, head, worker)`, run n = 200 for 12 months, and assert no tuple appears twice.
  - `test_state_firm_paid_at_its_slot`: `SystemConfig(firm_type_weights=(0, 0, 1))`, a manager with 2 staff, `firm_cash` 3 × the state wage, activations patched out. After one month, the manager and the staff each received the state wage once.
  - `test_founding_slot_is_later_in_the_month`: for t in (0, 50, N − 2), set `_activation_pos = t` and repeat `_assign_founding_slot`; every slot lies in [t + 1, N − 1]. For t = N − 1 the slot is N.
  - `test_refounded_firm_pays_new_staff_once` (Review Focus 1): a head is founded and paid at its slot, then its last worker is fired, then it is founded again at a later position with a new worker. The new worker is paid exactly once, at the new slot, and the old bucket entry pays nothing.
  - `test_wright_mode_payroll_conserves_money`: `revenue_rule="wright"` with the switch on; `total_money()` stays at `N × money_per_agent` for 6 months.
- [ ] **Step 2: Run them to verify they fail.** `uv run pytest tests/test_economy_payroll.py -v`: FAIL.
- [ ] **Step 3: Implement** the interfaces above.
- [ ] **Step 4: Run** `uv run pytest tests/test_economy_payroll.py tests/test_causal_checks.py tests/test_snapshots.py tests/test_money_checks.py -q`: PASS (the **[bit-identity]** tests included).
- [ ] **Step 5: Commit.** `git commit -m "feat: monthly payroll at one drawn slot per employer"`

---

### Task 3: Payroll kept apart from the owner's spending (4.2, `owner_keeps_payroll`)

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_payroll.py`

**Interfaces:**
- Produces: `Economy._spend_cap(b: int) -> int`, E1's upper bound: `money[b]` minus `len(staff[b]) × _two_avg_wage // 2` when the switch is on and `firm_type[b] == CAPITALIST`, floored at 0. `_two_avg_wage` is ⟨w⟩ × 2 scaled by the mean wage index, which follows decision 11 of the parent spec. E1 draws `rng.integers(_spend_cap(b) + 1)`, which is the same draw count as today.

- [ ] **Step 1: Write the failing tests.**
  - `test_owner_keeps_payroll_caps_spending`: a capitalist head with 2 staff (⟨w⟩ = 50) has cap 20 at money 120 and cap 0 at money 80. With the switch off, the cap at money 120 is 120. A worker's cap is its money. A co-op head's and a state manager's caps are their money.
  - `test_cap_follows_the_mean_wage_index`: with `_two_avg_wage = 120`, 2 staff and money 200, the cap is 80.
  - `test_e1_uses_the_cap`: with `monkeypatch.setattr(e, "_spend_cap", lambda b: 0)`, one month moves no coin into `_spent`; `revenue == 0`.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement** `_spend_cap` and call it from `_expenditure_rule`.
- [ ] **Step 4: Run** the payroll tests and the **[bit-identity]** tests: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: owners keep the payroll apart from their spending"`

---

### Task 4: Instalments reserved before spending (4.3, `hh_reserve_instalments`)

**Files:**
- Modify: `src/econostockes/economy.py` (`_spend_cap`)
- Test: `tests/test_economy_underwriting.py`

**Interfaces:**
- `_spend_cap(b)` also subtracts `bank.instalments_due(b)` when household credit is on, the switch is on, and b has loans, so both deductions apply before the floor at 0. Decision: the amount reserved is the instalment due at the next step 4. This month's instalment has already been paid at step 4, before spending.

- [ ] **Step 1: Write the failing tests.**
  - `test_reserve_keeps_the_next_instalment`: an agent with one loan of instalment 30 has cap 70 at money 100 and cap 0 at money 20. Without loans, the cap is its money. With the switch off, the cap is its money.
  - `test_reserve_and_payroll_both_apply`: an owner with 1 staff, money 100 and instalment 30 has cap 20 with both switches on.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** with `tests/test_causal_checks.py`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: households keep the next instalment back from spending"`

---

### Task 5: Trailing-window underwriting (4.4, `smooth_underwriting`)

**Files:**
- Create: `src/econostockes/window.py`
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_window.py`, `tests/test_economy_underwriting.py`

**Interfaces:**
- `Trailing(months: int, n: int)`: raises `ValueError` naming `months` if months < 1.
  - `push(values: np.ndarray) -> None`: stores a copy and keeps only the last `months` rows. A wrong shape raises `ValueError` naming `values`.
  - `mean(available: np.ndarray) -> np.ndarray`: int64. For each index, the floor of the mean of the last kᵢ = min(availableᵢ, months, rows pushed) rows, and 0 where kᵢ = 0.
  - `mean_with(current: np.ndarray, available: np.ndarray) -> np.ndarray`: the same mean over `current` plus the last kᵢ − 1 rows, with kᵢ = min(availableᵢ + 1, months, rows + 1).
- `Economy._windows_on`: credit is on and any of `smooth_underwriting`, `hh_smoothing_trigger` or `bank_failure == "bankrupt"` is set. When it is on, the economy keeps `_income_window`, `_sales_window` and `_wages_window` (`Trailing(underwriting_months, N)`), pushed at step 1 from `_income_last`, `_revenue_last` and `_wages_paid_last`. It also keeps `_income_start` (int64, 0), which `_die` sets to `month + 1`.
- `Economy._trailing_income() -> np.ndarray`: `_income_window.mean(month − _income_start)`.
- `Economy._expected_income() -> np.ndarray`: `_trailing_income()` under `smooth_underwriting`, otherwise `_income_last`. Step 7 uses it for y in the trigger, the target and both caps. `MonetaryRecord.agent_income` records it, as its docstring says (the expected income used this month).
- Firms under the switch use firm age a = month − `_founded_month[head]`:
  - Step 5: sales = `_sales_window.mean(a)`, and the cash flow is sales minus `_wages_window.mean(a)`. The risk premium at step 10 uses this same cash flow.
  - Step 10: a capitalist's sales and wages are `mean_with(this month's, a)`. A co-op's revenue is `mean_with(this month's)`, and its wages are `_wages_window.mean(a)` (its distributions come after step 10, as today). A live firm that passes rolls the balance; a firm that fails pays from the account and defaults on the rest, as now.
- No top-up under the switch: an agent with any household loan (which covers any missed instalment) takes no new loan at step 7.

- [ ] **Step 1: Write the failing tests.** `tests/test_window.py`:
  - Push 1, 2, 3, 4, 5 with months 3: `mean([9])` is `[4]`, `mean([1])` is `[5]` and `mean([0])` is `[0]`; `mean_with([10], [9])` is `[6]` and `mean_with([10], [0])` is `[10]`.
  - `Trailing(0, 1)` raises, matching `months`; a wrong-shape push raises, matching `values`.

  `tests/test_economy_underwriting.py`:
  - `test_expected_income_is_trailing_mean`: incomes [10, 40] pushed, month 2, start 0 gives 25; start 1 gives 40; switch off gives `_income_last`.
  - `test_young_and_heir_use_available_months` (Review Focus 5): after `_die(i)` at month 4, `_income_start[i] == 5`. At month 5, i's expected income is 0 and it borrows nothing. At month 0 nobody borrows, and nothing divides by zero.
  - `test_no_top_up_with_a_loan`: an agent with a loan and money 0 borrows nothing with the switch on, and does borrow with it off.
  - `test_firm_line_on_trailing_sales`: a head founded 5 months ago with sales [0, 200, 200, 200, 200] and wages [0, 50, 50, 50, 50] has `firm_line[head] == line_limit(160 − 40, 160, rate, cfg)`.
  - `test_rollover_on_trailing_window`: a live firm with debt 100, no revenue this month, and 6 strong months behind it rolls the balance (`firm_defaults == 0`, debt > 0) with the switch on, and defaults with it off.
- [ ] **Step 2: Run them to verify they fail.** `uv run pytest tests/test_window.py tests/test_economy_underwriting.py -v`: FAIL.
- [ ] **Step 3: Implement** `window.py` with a NumPy ring buffer of shape `(months, n)`, then the economy hooks.
- [ ] **Step 4: Run** the files above together with `tests/test_causal_checks.py` and `tests/test_economy_household_credit.py` and `tests/test_economy_firm_credit.py`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: underwriting on trailing-window income and cash flow"`

---

### Task 6: Borrowing to smooth a shortfall (4.4, `hh_smoothing_trigger`)

**Files:**
- Modify: `src/econostockes/economy.py` (`_household_borrowing`)
- Test: `tests/test_economy_underwriting.py`

**Interfaces:**
- Under the switch, ȳ = `_trailing_income()`, whether or not `smooth_underwriting` is on. An agent borrows only if `money < ȳ` and `_income_last < ȳ`. Decision: "this month's income" means the last completed month, because step 7 runs before this month's wages.
- The loan is X = min(ȳ − money, floor(`hh_debt_cap` × y) − debt, room), then cut by the DSTI cap on y, with y = `_expected_income()`. A loan is made only if X ≥ 1. This replaces `hh_borrow_trigger` and `hh_borrow_target`. The ban still applies, and so does the no-top-up rule when `smooth_underwriting` is on.

- [ ] **Step 1: Write the failing tests.**
  - `test_smoothing_loan_covers_the_gap`: ȳ = 100, last income 50, money 30, no debt, room large: the loan is 70.
  - `test_no_loan_without_a_shortfall`: with last income 100 = ȳ and money 0, there is no loan. With money 100 ≥ ȳ, there is no loan.
  - `test_room_cuts_the_loan`: the same setup as the first test, with `bank.room` patched to return 20: the loan is 20.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** with `tests/test_causal_checks.py`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: households borrow to bridge a shortfall against trailing income"`

---

### Task 7: Interest counted when paid (4.5, `cash_interest_income`)

**Files:**
- Modify: `src/econostockes/bank.py`, `src/econostockes/economy.py`
- Test: `tests/test_economy_suspense.py`

**Interfaces (bank):**
- `HouseholdLoan.suspense: int = 0` and `Bank.firm_suspense: np.ndarray` (int64).
- `household_suspend(loan, interest)` and `firm_suspend(head, interest)` add to suspense and `month.interest_suspended`. They leave equity, loans and `coins_out` unchanged.
- `household_payment(agent, loan, interest, principal, suspense=0)` and `firm_payment(head, interest, principal, suspense=0)` treat paid suspense exactly like paid interest (equity +, `coins_out` −, counted in `interest_paid`). A loan closes when both principal and suspense are 0. Paid suspense above the loan's suspense raises `ValueError` naming `suspense`.
- `household_write_off` and `firm_write_off` remove only the principal from L and E. They zero the suspense and add it to `month.interest_cancelled`.
- `household_debt`, `household_debts` and `instalments_due` count principal plus suspense; `instalments_due` sums min(instalment, principal + suspense).
- `profit()` is unchanged: under the switch nothing is capitalised, so profit is interest received in coins minus write-offs and legal costs.

**Interfaces (economy, switch on):**
- Step 4: each loan's due is min(instalment, interest + suspense + principal), paid in the order interest, suspense, principal. An unpaid month, and interest above the instalment, are suspended instead of capitalised.
- Death: the claim is the coins of accrued interest, then suspense, then principal, and the rest is written off.
- Step 10: the due is interest + suspense + ceil(balance / term), paid in the same order. Owed = balance + unpaid interest + suspense. A roll suspends the unpaid interest. A default pays what the account allows, then suspends the rest of the interest, which the write-off cancels.
- Co-op recovery takes suspense first, then principal.
- Invariant: suspense > 0 only on a loan whose principal is > 0.

- [ ] **Step 1: Write the failing tests.**
  - `test_suspend_leaves_the_books`: `identity_gap() == 0`, equity and loans unchanged, `interest_suspended` counted.
  - `test_paid_suspense_is_income_then`: paying suspense 5 raises equity by 5 and `interest_paid` by 5.
  - `test_write_off_cancels_suspense`: the loss equals the principal, and `interest_cancelled` equals the suspense.
  - `test_missed_month_suspends_not_capitalises`: with the switch on, after a missed step 4 the principal is unchanged, the suspense equals the accrued coins, and `interest_capitalised == 0`. With the switch off, the principal grows by the accrued coins (today's behaviour).
  - `test_next_paid_month_pays_suspense_before_principal`.
  - `test_death_with_suspense` (Review Focus 4): with an estate of 40, accrued interest 1, suspense 9 and principal 100, the bank takes 1 + 9 + 30, writes off 70 of principal, and cancels no suspense. With an estate of 5, it takes 1 + 4, writes off 100 of principal, and cancels 5. The heir's `household_debt` is 0.
  - `test_firm_roll_and_default_suspend`: a rolled firm has `firm_suspense > 0` and its debt is unchanged by the interest. A defaulting firm's write-off cancels its suspense.
  - `test_identity_monthly_with_suspense`: `BANK` with the switch on, 200 agents, 24 months, `identity_gap == 0` every month, and the month's parts add up as in Global Constraints.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement** the bank methods, then the economy branches.
- [ ] **Step 4: Run** with `tests/test_bank.py` and `tests/test_causal_checks.py`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: interest in suspense on unpaid loans, income only when paid"`

---

### Task 8: Payout above a capital target (4.6, `payout_above_target`)

**Files:**
- Modify: `src/econostockes/bank.py`, `src/econostockes/economy.py` (`_bank_month_end`)
- Test: `tests/test_economy_bank_failure.py`

**Interfaces:**
- `Bank.capital_target(ratio: float) -> int`: max(ceil(`Fraction(ratio)` × loans), equity0), with the ratio made exact as `_exact_fraction` does. Task 10 uses it too.
- Step 15 under the switch:
  1. The tax on positive profit is taken as today.
  2. Then, every month whatever the profit's sign, the payout is max(equity − target, 0), and `bank_payout` is not read.
  3. It goes to the owner: the treasury, households by money held, or households by shares under `"bankrupt"` (Task 9).
  4. Undistributed coins stay in equity. Below the target nothing is paid.
- Failure is still E < 0; recapitalisation is unchanged.

- [ ] **Step 1: Write the failing tests.**
  - `test_no_payout_below_target`: loans 10,000, equity 1,500 and profit 100 give a payout of 0.
  - `test_pays_all_above_target`: loans 10,000 and equity 2,000 against a target of 1,800 give a payout of 200 less rounding, and the equity left minus the target is less than the number of holders.
  - `test_target_floor_is_founding_capital`: at loans 0 the target is `equity0`.
  - `test_bank_payout_is_ignored`: `bank_payout` 0.3 and 1.0 give the same payout.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** with `tests/test_causal_checks.py` and `tests/test_economy_money.py`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: bank pays out equity above its capital target"`

---

### Task 9: Share register and bail-in (4.7, `bank_failure="bankrupt"`, part 1)

**Files:**
- Modify: `src/econostockes/bank.py`, `src/econostockes/economy.py`
- Test: `tests/test_economy_bank_failure.py`

**Interfaces:**
- `Bank.shares` (per agent slot), `Bank.firm_shares` (per head, held by the firm) and `Bank.treasury_shares: int`, plus `Bank.total_shares() -> int`.
- Under `"bankrupt"`, at construction, `bank.shares = money.copy()`: households' money at month 0, one share per coin. Shares stay with the slot at death, which is how they pass to the heir.
- At `_end_firm`, `firm_shares[head]` moves to `treasury_shares`, following the asset lock.
- Payout under `"bankrupt"`: each holder gets floor(payout × s / S). Agents are paid into `money` (and `_agent_bank_payout`), firms into `firm_cash`, and the treasury into the treasury. The remainder stays in equity.
- `Economy._bail_in() -> None`, run at step 15 when E < 0 under `"bankrupt"`:
  1. The loss is X = −E. The holders are each agent's money, each head's `firm_cash`, and the treasury, with H their total.
  2. Each holder's cut is floor(X × h / H), then one more coin goes to the largest remainders (ties to the lower index, treasury last) until the cuts total X. H ≥ X follows from the identity; assert it.
  3. `Bank.bail_in(cuts_agents, cuts_firms, cut_treasury)`: equity += X, `coins_out` −= X, `month.bail_in` += X, `month.bank_failures` += 1. The old shares are cancelled, and the new shares equal the coins each holder lost.
  4. Loans are kept.
- `"recapitalise"` is unchanged.

- [ ] **Step 1: Write the failing tests.**
  - `test_register_from_month0_money`: `money_per_agent` 100 gives shares of 100 each, with firm and treasury shares 0.
  - `test_shares_stay_with_the_slot_at_death`.
  - `test_payout_by_shares_not_money`: shares [3, 1, 0, …], equal money, payout 8 gives [6, 2, 0, …].
  - `test_bail_in_pro_rata`: money [600, 300, 100] and equity −100 give cuts [60, 30, 10]; shares become [60, 30, 10]; equity 0; loans unchanged; `bank_failures == 1`; `recap_created == 0`; `identity_gap() == 0`.
  - `test_bail_in_small_holdings` (Review Focus 2): money 1 for seven agents and 0 for the rest, with loss 3, give cuts that sum to 3, each 0 or 1, and nobody negative.
  - `test_firm_cash_and_treasury_take_shares`: a co-op's cash is cut and the firm's shares are set. When the co-op ends, its shares are in `treasury_shares`.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** with `tests/test_causal_checks.py`, `tests/test_bank.py` and `tests/test_money_checks.py`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: bank failure with bail-in of money holders, who take the new shares"`

---

### Task 10: Investors who choose to recapitalise (4.7, part 2) and the everything-on identity

**Files:**
- Modify: `src/econostockes/money.py`, `src/econostockes/bank.py`, `src/econostockes/economy.py`
- Test: `tests/test_economy_bank_failure.py`, `tests/test_causal_checks.py`

**Interfaces:**
- `investors_buy(profit_12: int, equity_start: int, inflation_12: float) -> bool`, in `money.py`: False if the inflation is NaN. If `equity_start ≤ 0`, it returns `profit_12 > 0`. Otherwise it returns `profit_12 > −inflation_12 × equity_start`, the addendum's test (ROE beats −π) multiplied out, so there is no division by zero.
- `Bank` keeps a window of the cash profit of the last 12 months (interest paid − write-offs − legal, appended at step 15) and a window of the last 13 month-end equities (appended at the end of step 17b). `Bank.invest(agent, coins, new_shares)` adds equity and shares, lowers `coins_out`, and counts `month.invested`.
- `Economy._investor_step() -> None` (step 17b, `"bankrupt"` only). It acts only when the profit window is full, equity is below `capital_target(capital_target_ratio)`, and `investors_buy(sum of the profits, oldest equity, _inflation_year)` is true. Then:
  1. Agents are taken in descending money order, with ties to the lower index.
  2. Each agent's amount is min(floor(`invest_share` × max(money − 3 × ȳᵢ, 0)), target − equity), with ȳ from `_trailing_income()`.
  3. The shares bought are the amount when E == 0 or S == 0, and floor(amount × S / E) otherwise, all at the price before this purchase.
  4. A purchase of 0 shares is skipped, and the step stops at the target.

- [ ] **Step 1: Write the failing tests.**
  - `test_investors_buy_rule`: `(120, 1000, 0.0)` True; `(-1, 1000, 0.0)` False; `(-10, 1000, 0.02)` True; `(0, 0, 0.0)` False; `(5, 0, 0.0)` True; `(5, 1000, nan)` False.
  - `test_investors_fill_to_target_in_wealth_order`: E = 0, target 300, ȳ = 50 for everyone, money [1000, 500, 400] with everyone else at 0, and `invest_share` 0.2. The richest puts in 170, the next 70 and the third 50, so equity ends at 290, short of the target. Equity is exactly the coins put in, and `identity_gap() == 0`.
  - `test_shares_at_current_price` (Review Focus 3): E = 50 and S = 100 give 20 shares for 10 coins. E = 0 with S > 0 gives 10 shares for 10 coins. A 1-coin purchase at E = 1,000 and S = 10 is skipped, and the investor's money is unchanged.
  - `test_no_investment_before_12_months_or_when_the_test_fails`.

  Slow tests in `tests/test_causal_checks.py`:
  - `test_identity_every_month_with_every_switch_on` (`@slow`): `BANK` with every credit switch on and `bank_failure="bankrupt"`, `EconomyConfig(n_agents=500, monthly_payroll=True, owner_keeps_payroll=True)`, `SystemConfig(firm_type_weights=(0.8, 0.15, 0.05))`, and the stage 2b policy with deaths, run for 60 months. Every month: `identity_gap == 0`; the money change equals the parts sum of Global Constraints; no money, firm cash or treasury is negative.
  - `test_failures_resolve_by_bail_in` (`@slow`): `BANK`, `bank_failure="bankrupt"` and `bank_equity_init=0.001`, run for 36 months: at least one month has `bail_in > 0`, `recap_created` is 0 throughout, and `identity_gap == 0` every month.
- [ ] **Step 2: Run them to verify they fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the full suite.** `uv run pytest -q`: PASS, slow tests included, and `tests/test_snapshots.py` unmodified.
- [ ] **Step 5: Commit.** `git commit -m "feat: investors buy new bank shares when the bank's return beats holding money"`

---

### Task 11: Experiment script for A and B

**Files:**
- Modify: `src/econostockes/inflation.py`
- Create: `experiments/credit_causes.py`
- Test: `tests/test_credit_causes_experiment.py`

**Interfaces:**
- Measure functions in `inflation.py`. They read only `agent_class`, `agent_firm`, `firm_type` and `agent_wage_income`, so they work on bank-off records:
  - `zero_wage_share(records) -> float`: among worker-months where agent i is a worker at the end of months t − 1 and t with the same `agent_firm`, and that firm is not a co-op, the share with `agent_wage_income == 0`.
  - `zero_wage_run_share(records, months: int = 3) -> float`: the share of those worker-months that are the `months`-th or later in a row of records (record 0 included) in which the agent was a worker of the same firm with zero wage income.
  - `capitalist_median_life(records) -> float`: the median length of completed spells of `firm_type[head] == CAPITALIST`, leaving out spells cut by the first or last record. It is NaN if there are none.
- `WRIGHT_ARMS = ("wright_base", "monthly_payroll", "owner_keeps_payroll", "both_wright")`: `MoneyConfig()` (all money off) with the named `EconomyConfig` switches.
- `LADDER = ("monthly_payroll", "hh_reserve_instalments", "smooth_underwriting", "hh_smoothing_trigger", "owner_keeps_payroll", "cash_interest_income", "payout_above_target")`, the addendum's order.
- `LADDER_ARMS`:
  - `rung0` is `BANK` with both channels on and `bank_failure="bankrupt"`.
  - `rung1` … `rung7` add the first k of `LADDER`.
  - `alone_<switch>` is rung0 plus that one switch, for each switch.
  - `dial_recapitalise_0` and `dial_recapitalise_7` are rung0 and rung7 with `"recapitalise"`.
- `arm_config(arm: str) -> tuple[dict, MoneyConfig]` returns the `EconomyConfig` keyword arguments and the `MoneyConfig`. An unknown arm raises `ValueError` naming `arm`.
- `run_experiment(out_dir: pathlib.Path, *, quick: bool = False, seeds: tuple[int, ...] = (0, 1, 2, 3, 4), workers: int = 1, arms: tuple[str, ...] | None = None) -> dict`:
  - Runs use `money_smoke._build`'s setup (capitalism, `MIXED_ECONOMY_POLICY`, a random graph with density 0.3, keys `[seed, 0]` and `[seed, 1]`, so arms are paired by seed). The full size is 1,000 agents, 10 nodes and 120 months; the quick size is 300 agents, 4 nodes and 36 months.
  - Measures are means over the second half of the run.
  - Every arm's row per seed: class shares, unemployment, `capitalist_closure_rate`, `capitalist_median_life`, `zero_wage_share` and `zero_wage_run_share`.
  - Ladder rows add: the six target fields of `credit_summary`, `bank_failures` over the whole run, mean `bank_equity`, final `money_stock`, final `price_index`, mean `inflation_year`, and `max_abs_identity_gap`.
  - `summary[arm][field]` holds `{"mean", "sd"}` (sd with ddof 1).
  - `steps` holds the seed-paired differences, also as mean and sd: rung k − rung k−1, `alone_*` − rung0, each Wright arm − `wright_base`, and each dial − its rung.
  - `checks` holds `identity_exact` (every ladder arm's gap is 0) and `wright_base_matches_no_money` (seed 0's final money, homes and employers equal a `money_config=None` run).
  - The output also carries `targets` (`money_smoke.TARGETS`), `size`, `seeds` and `wall_time_s`.
  - NaN is stored as null. Runs use a `ProcessPoolExecutor` when `workers > 1`, and the results do not depend on `workers`. The script writes `out_dir / "credit_causes.json"`.
- Command line: `uv run python -m experiments.credit_causes [--quick] [--workers 8] [--out results]`.

- [ ] **Step 1: Write the failing tests.**
  - `test_arm_configs`: `rung0` has `bank_failure == "bankrupt"`, both channels on and no switch. `rung3` has exactly `monthly_payroll` (in the `EconomyConfig` keyword arguments), `hh_reserve_instalments` and `smooth_underwriting`. `alone_cash_interest_income` has only that switch. Every `WRIGHT_ARMS` entry has `MoneyConfig().is_default`. The dials have `"recapitalise"`. `"helicopter"` raises, matching `arm`.
  - `test_wage_measures_on_synthetic_records`: on `SimpleNamespace` records (two workers of one capitalist firm over 4 months, wage incomes [0, 0, 0, 5] and [5, 5, 5, 5]), `zero_wage_share` is 2/6 (records 1–3 count) and `zero_wage_run_share` is 1/6 (record 2 is the third zero in a row). A head that is capitalist in records 1–2 of 5 has median life 2.
  - `test_quick_experiment_writes_json` (`@slow`): arms `("wright_base", "monthly_payroll", "rung0", "rung1", "alone_hh_reserve_instalments")`, seeds `(0, 1)` and quick mode. The JSON on disk equals the return value; both checks are True; `steps["rung1"]` and `steps["monthly_payroll"]` have mean and sd for `unemployment`; every ladder row has `credit` target fields.
- [ ] **Step 2: Run them to verify they fail.** `uv run pytest tests/test_credit_causes_experiment.py -v`: FAIL with `ModuleNotFoundError`.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the full suite.** `uv run pytest -q`: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat: experiment script for the Wright switches and the credit ladder"`

---

### Task 12: Run the experiments and write `docs/results/08-credit-causes.md`

**Files:**
- Create: `docs/results/08-credit-causes.md`

- [ ] **Step 1: Run the experiment.** `uv run python -m experiments.credit_causes --workers 8 --out results`. Expected: `results/credit_causes.json` exists, both checks are true, and `wall_time_s` is recorded. If a check is false, stop and report it; do not write the document.
- [ ] **Step 2: Write the document.** Its sections:
  1. Question, setup, seeds and pairing, the measurement window, and the labels.
  2. Experiment A: a table of the four Wright arms with their steps against `wright_base`.
  3. Experiment B: the ladder table, rung by rung against the five section 5 targets plus bank equity, money stock, price index, unemployment and bank failures, with each step against the rung before.
  4. Each switch alone against rung0.
  5. The rescue dial (`dial_recapitalise_*` against its rung).
  6. Which results are mechanical.
  7. Limits.

  The rules:
  - Every number is a field of `results/credit_causes.json`, named the first time it is used. A derived number says "computed" and how.
  - "a ± b" means the mean ± sd over five seeds, ddof 1. Steps are paired by seed.
  - Explanations are labelled **tested** (an arm isolates the cause), **likely** or **consistent with**. **Mechanical** marks results that follow from the rules: fewer zero-wage months under monthly payroll; the identity through bail-in; credit lowering closures (parent anti-goal); dividends at a fixed target.
  - Wright switches are reported as changes to Wright's economy, not as findings about credit.
  - No tuning, and no process wording: no "we ran", "first we", "the plan", "the task".
- [ ] **Step 3: Trace every number.** Print the summary and steps from the JSON with `uv run python -c "import json; …"` and check each number in the document against it. Expected: every number matches, or the line says "computed".
- [ ] **Step 4: Commit.** `git add docs/results/08-credit-causes.md && git commit -m "docs: credit causes results"`

---

## Done when

- `uv run pytest -q` passes, slow tests included, with `tests/test_snapshots.py` and `tests/test_money_checks.py` unmodified.
- `results/credit_causes.json` reports `identity_exact` and `wright_base_matches_no_money` as true.
- `docs/results/08-credit-causes.md` traces every number to that file.

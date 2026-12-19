# Several Banks, Plan A (Layers 0–2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Several banks in the natural regime, each part behind a switch that defaults off, measured in `docs/results/09-several-banks-a.md`:

- **Layer 0:** labelled books, a guarantee fund, and bail-in limited to the failed bank's creditors.
- **Layer 1:** clearing, the treasury held at the central bank, and a standing facility.
- **Layer 2:** footprints, reviews and choice, a main bank per firm, a credit register, an exposure cap, main-bank pricing and deposit rates.

**Architecture:** `BankingConfig` (`banking.py`) goes to `Economy(..., banking=...)`. `Economy.banks` lists today's `Bank` books, which gain reserves and advances. Each coin movement between accounts posts payer bank → payee bank through `BankBooks` (`books.py`), gross (reserves move at once) or into a ledger netted at month end. Index `n_banks` is the central bank (CB), which holds the treasury when it is there, the fund, and uncleared spending. Pure rules live in `dgs.py`, `bank_choice.py` and `banking_measures.py`.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-24-several-banks-design.md` (binding, 4b included); defaults and ranges from the tables of `docs/reports/Several banks for the ABM.md` (binding); notes in `.superpowers/sdd/several-banks/builder-check-notes.md`.

## Global Constraints

- **Tooling:** Python ≥ 3.14; only numpy, scipy, matplotlib and pytest; run everything through `uv run`.
- **No forced behaviour:** no top-up, quota or ordering chosen to make the numbers come out.
- **Bit-identity:** every new switch defaults off. `banking=None` and `BankingConfig()` are bit-identical to `e07b733`: the four pins (`FINGERPRINT_SEED7`, `FINGERPRINT_POLICY_SEED7`, `FINGERPRINT_BANK_ON`, `FINGERPRINT_BANK_ON_FIRM_TYPES_DEATHS`) and every existing test pass unmodified.
- **Validation:** invalid values raise `ValueError` naming the field, NaN included. A bool is a `bool`; a whole number is an int that is not a bool. Reuse `money._require_*`.
- **Coins:** whole coins only. Agents' money, firm cash, the treasury and the fund never go negative.
- **Identities, exact every month:** M + E − L = M₀ + E₀ + C (M includes `fund.balance`, C includes `fund.created`); R_b + L_b = D_b + A_b + E_b, where D_b is the money of agents with `deposit_bank == b`, the cash of heads with `cash_bank == b`, and the treasury if it is at bank 0.
- **Draws:** banking draws come only from `_bank_rng = rng.spawn(1)[0]`, made when `n_banks > 1` or `deposit_rates` is on. The economy's own stream is untouched.
- **Report values** are the Task 1 defaults; the arms use 10 banks (2 national; 3 and 5 as checks), capital 0.03 of each bank's own initial deposits, and an exposure cap of 0.25. No reserve requirement, no interest on reserves.
- **Calibration:** only `switch_cost` (to 4%/yr household switching, the middle of 3–5%) and the cover (p99 household balance at month 60 of a stored run), both on seeds 100–104 and documented; results use seeds 0–4.
- **Test time:** slow tests ≤ 30 s; others < 1 s.
- **Unmodified:** existing tests, `money_smoke.py`, `credit_causes.py` (imported only), earlier results, the specs, `policy.py`, `system.py`.
- **Commits:** plain, with no trailer, staging only the task's files.

## Review Focus

1. **Bail-in at cover.** A balance exactly at the cover, or of 0, when the uninsured total is below the loss: insured coins are untouched, the fund pays the rest, nobody goes negative. Tested in Task 5.
2. **Two lenders after a switch.** Loans at two banks, with one instalment paid and one missed, or a death: each lender is settled separately, in bank order, and the totals add up. Tested in Task 2.
3. **A co-op ending with debt at two banks.** Its cash repays them in index order; the rest is written off at each. Tested in Task 10.
4. **A bank with no depositors at month 0.** Its equity, reserves and shares are 0, its payout is skipped, and no measure divides by zero. Tested in Tasks 2 and 13.
5. **Same-bank and CB postings under netting.** A same-bank payment makes no entry; the CB row is inside Σ net = 0; a withdrawal posts in reverse. Tested in Task 7.

## Month order (decision; design §9 leaves it to the builder)

Steps follow the `economy.py` docstring; † marks a new or changed step. Banks go in index order, borrowers in agent order.

| # | Step | Change | Task |
|---|---|---|---|
| 1b † | Bank month start | `start_month` for each bank. With choice on: reviews (last month's triggers plus hazard draws); a switch posts the whole balance | 2, 9 |
| 2 † | January | The cover is indexed: round(base × I / I_ref), I_ref as for the thresholds | 4 |
| 3–7 † | Issuance … borrowing | Every flow posts. Instalments go per lender. Lines are set at the main bank. Households borrow at their own bank, within the cap | 2, 3, 10 |
| 8–9 † | Activations, clearing | E1 posts payer → CB; clearing posts CB → owner. A refused firm asks a second bank, and the refusal is a trigger | 3, 10 |
| 10 † | Firm repayment | Per bank; priced by the main bank or by the class hazard | 2, 11 |
| 15 † | Bank month end | Per bank: deposit interest, premium, profit, tax, payout (by register when `n_banks > 1`), failure; then next month's deposit rate | 2, 4, 5, 11 |
| 16 † | Welfare | Posts from the treasury's account | 3 |
| 17b † | Investors | Per bank; any agent may buy any bank; spare money is recomputed per bank | 2 |
| 17c † | Settlement | Clearing on: net the ledger into reserves; then the facility | 7, 8 |
| 18 † | Record | `MonetaryRecord.banks: BanksRecord` | 3 |

Settlement follows the month's last payment, so gross and net settlement end each month with equal stocks.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/banking.py` (new) | `BankingConfig`, validation, `REVIEW_TRIGGERS`, calibrated constants |
| `src/econostockes/books.py` (new) | `BankBooks`: postings, gross moves or the ledger, settlement, gaps |
| `src/econostockes/dgs.py` (new) | `GuaranteeFund`, `insured`, `risk_multiplier`, `bail_in_cuts` |
| `src/econostockes/bank_choice.py` (new) | Footprints, reachability, month-0 assignment, sampling, logit choice, perceived PD |
| `src/econostockes/banking_measures.py` (new) | Switching, CR5/HHI, pass-through, reserve ratio, per-bank credit and losses |
| `src/econostockes/bank.py` | Reserves, advances, deposit rate, fund shares, new `BankMonth` fields, `book_gap` |
| `src/econostockes/economy.py` | `banks`, labels, routing, postings, steps 1b/15/17c, reviews, second lender |
| `src/econostockes/record.py` | `BanksRecord`; `MonetaryRecord` gains each new `BankMonth` field and `banks` |
| `experiments/bank_calibration.py` (new) | Cover and `switch_cost` → `results/bank_calibration.json` |
| `experiments/several_banks.py` (new) | Experiment → `results/several_banks.json` |

Tests use the plan-3a `economy(...)` helper plus `banking=None`, `BANK = dict(bank_enabled=True, price_response_enabled=True)`, `TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")`, and `FIRM_TYPES`, `DEATH_POLICY` and `STAGE_2B_POLICY` from `test_causal_checks`.

---

### Task 1: `BankingConfig`, validation, bit-identity guards

**Files:** create `src/econostockes/banking.py`; change the `Economy.__init__` signature. Tests: `tests/test_banking_config.py`, `tests/test_banking_checks.py`.

**Interfaces:** `BankingConfig` is a frozen dataclass. Each field is given as `name = default (valid) [task]`.

- **Layer 0:** `n_banks = 1` (whole ≥ 1) [2]; `bank_footprints = "national"` (or `"mixed"`) [9]; `n_national_banks = 2` (≤ `n_banks` under `"mixed"`) [9]; `treasury_at_cb = False` [3]; `bail_in_rule = "all_holders"` (or `"own_creditors"`) [5]; `dgs_enabled = False` [4]; `deposit_cover: int | None = None` (whole ≥ 0) [4]; `dgs_target = 0.008` ((0, 1]) [4]; `dgs_premium_rate = 0.0008`/yr ([0, 1]) [4]; `dgs_premium_basis = "risk"` (or `"flat"`) [4].
- **Layer 1:** `clearing_enabled = False` [7]; `slf_spread = 0.0025` ([0, 1]) [8]; `slf_haircut_loans = 0.3` ([0, 1]) [8].
- **Layer 2:** `bank_choice_enabled = False` [9]; `hh_review_hazard = firm_review_hazard = 0.024` ([0, 1]) [9]; `review_triggers = REVIEW_TRIGGERS = ("credit_refused", "moved", "resolution", "dividend_cut")` [9]; `bank_search_set = 3` (whole ≥ 1) [9]; `switch_cost: float | None = None` (finite ≥ 0) [9]; `rate_sensitivity = 124.0` and `risk_penalty = 13.3` (finite ≥ 0) [9]; `second_lender = False` [10]; `large_exposure_cap: float | None = None` ((0, 1]) [10]; `main_bank_pricing = False` [11]; `deposit_rates = False` [11]; `deposit_rate_init = 0.25` ([0, 1]) [11]; `deposit_rate_step = 0.0005`/yr (finite ≥ 0) [11].
- **Sources:** `rate_sensitivity` (D) = 0.56 / (0.005 × 0.9), Egan et al.'s elasticity in the logit at r = 0.5%, s = 0.1; `risk_penalty` (D) = 0.12 / (0.01 × 0.9); `dgs_premium_rate` (D) = 0.8% over the DGSD's 10 years; `deposit_rate_step` (M).
- **Cross-field rules,** each raising `ValueError` naming the missing field: `n_banks > 1` needs `treasury_at_cb` and `bail_in_rule="own_creditors"`; choice needs `switch_cost`; the DGS needs `deposit_cover`.
- `is_default` is true when `n_banks == 1` and every switch is off.
- `Economy.__init__(..., banking=None)` raises naming `banking` for anything that is not a `BankingConfig`, and for a non-default config without `bank_enabled`.
- `run_hash_banking(money, banking, policy=MIXED_ECONOMY_POLICY, system=None)` hashes what `test_causal_checks.run_hash` hashes.

- [ ] **Step 1: Write the failing tests.**
  - `test_bad_value_raises_naming_the_field` covers: `n_banks` set to 0, 2.0 or True; unknown strings for `bank_footprints`, `bail_in_rule` and `dgs_premium_basis`; `deposit_cover` −1; `dgs_target` 0.0 or NaN; NaN for `dgs_premium_rate`, `slf_spread`, `hh_review_hazard`, `risk_penalty` and `deposit_rate_init`; `slf_haircut_loans` 1.5; `firm_review_hazard` 1.1; `review_triggers` `("moved", "rumour")`; `bank_search_set` 0; `switch_cost` NaN or −1.0; `rate_sensitivity` inf; `large_exposure_cap` 0.0 or NaN; `deposit_rate_step` −0.001; each bool set to 0, `"on"` or None.
  - `test_cross_field_rules`: the three rules above, plus `"mixed"` with `n_banks=2` and `n_national_banks=3`.
  - `test_defaults_off_and_pinned`.
  - `test_economy_rejects_bad_banking`.
  - **[bit-identity]** `test_default_banking_matches_fingerprints`: `_fingerprints` with `BankingConfig()` gives both seed-7 pins.
  - **[bit-identity]** `test_one_bank_inert_switches_match_bank_on_pins`: `BankingConfig(treasury_at_cb=True, clearing_enabled=True, bank_choice_enabled=True, switch_cost=1.0, second_lender=True)` gives `FINGERPRINT_BANK_ON`, and also `FINGERPRINT_BANK_ON_FIRM_TYPES_DEATHS` with `DEATH_POLICY` and `FIRM_TYPES`.
- [ ] **Step 2: Run** `uv run pytest tests/test_banking_config.py tests/test_banking_checks.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q -m "not slow"`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: banking config for several banks, all off by default"`

---

### Task 2: Per-bank books, routing, month-0 assignment, registers (4b-f)

**Files:** create `bank_choice.py`; change `economy.py` and `bank.py`. Test: `tests/test_economy_banks.py`.

**Interfaces:**

- **Footprints and assignment:** `bank_footprints(graph, n_banks, kind, n_national)`: under `"national"`, every bank covers every node. Under `"mixed"`, regional bank `n_national + j` covers home node `j × K // n_regional` and its neighbours. No draw. `reachable_banks(graph, footprints)`: per node, the sorted banks with a branch at the node or at a neighbour. `assign_initial_banks(home, reachable, rng)`: one `rng.integers(sizes[home])` call, uniform over the reachable banks.
- **Economy attributes:** `banks: list[Bank]`. `bank` is `banks[0]` when there is exactly one bank, else None; internal code no longer uses `bank`. `deposit_bank` is all zeros, with no draw, for one bank. `cash_bank` is set to `deposit_bank[head]` in `_firm_founded`. `_main_bank(head)` is the `cash_bank` of co-op and state heads, and the `deposit_bank` otherwise. Totals over banks: `_household_debt`, `_household_debts`, `_instalments_due`, `_firm_owed` (debt + suspense), and `_banned` (banned at any bank).
- **Capital and registers:** Founding capital is `floor(bank_equity_init × D_b(0))`. When `n_banks > 1`, shares are the month-0 money of the bank's own depositors, and payout always splits by shares (the treasury owner takes it all). `_end_firm` moves the firm's shares to the treasury at every bank.
- **Routing:** Households borrow at their own bank; a loan stays with its lender after a switch. Step 4 is all-or-nothing per lender. Death claims are paid lender by lender. Lines and wage borrowing use `_main_bank`. The unused line is max(line − `_firm_owed`, 0). Steps 10, 15 and 17b loop over banks; the default and recovery helpers take a bank index. Record scalars and `BankMonth` fields are sums over banks.

- [ ] **Step 1: Write the failing tests.**
  - `test_one_bank_draws_nothing`: the generator state after construction equals a bank-off economy's.
  - `test_footprints_on_a_ring`: 10 nodes, 10 banks, `"mixed"`. Bank 2 covers {0, 1, 9}; bank 9 covers {7, 8, 9}; the banks reachable from node 5 are [0, 1, 5, 6, 7, 8].
  - `test_month0_assignment_uniform_among_reachable`: 5,000 agents with 10 national banks give 500 ± 100 per bank; on the mixed ring, every assigned bank is reachable.
  - `test_founding_capital_and_registers_per_bank`.
  - `test_bank_with_no_depositors` (Review Focus 4): 10 banks, 4 agents. The empty bank's equity, reserves and shares are 0, and a month runs.
  - `test_loans_at_two_banks_paid_and_claimed_in_bank_order` (Review Focus 2): instalments of 30 at bank 1 and 30 at bank 3 against money 40 pay bank 1 and miss bank 3. At death with an estate of 20, bank 1 takes 20, and both banks write off the rest.
  - `test_firm_borrows_at_its_main_bank`: a co-op with `cash_bank` 4 borrows from bank 4.
  - `test_payout_goes_to_the_banks_own_shareholders`.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** it with `test_banking_checks.py` and the bank-failure, firm-credit and household-credit tests. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: per-bank books, routing and share registers"`

---

### Task 3: Reserves follow payments; treasury at the CB; per-bank identity

**Files:** create `books.py`; change `economy.py`, `bank.py` and `record.py`. Test: `tests/test_economy_reserves.py`.

**Interfaces:**

- **`BankBooks(banks)`,** with `cb = len(banks)`: `post(payer, payee, coins)` moves reserves at once. A payment inside one bank, or of 0 coins, does nothing. `post_many(payers, payees, coins)` is the array form, and `gaps(deposits)` returns R + L − D − A − E per bank.
- **`Bank`** gains: `reserves`, starting at D_b(0) + equity0; `advances = 0`; `book_gap(deposits)`.
- **Economy:** `_post` and `_post_many` do nothing when the bank is off. `_treasury_bank` is `cb` under `treasury_at_cb`, else 0. A treasury at the CB is never bailed in (decision 5). New methods `deposits_by_bank()` and `bank_identity_gaps()`.
- **Postings:** E1 posts payer → CB. Clearing posts CB → owner, or back to the spender as a refund. Revenue and profit tax; wages, co-op distributions, state payouts and bailouts; wealth tax, estate tax, welfare; the asset lock. Issuance moves between the CB and accounts. Lending, repayment, death claims and co-op recovery move between an account and its lender. Bank tax and legal costs post to the treasury, and the payout to its holders. A recapitalisation comes from the treasury's account; a created one posts CB → b. An investment posts investor bank → b. A bail-in posts nothing.
- **`BanksRecord`** (frozen) holds per-bank arrays: `reserves`, `deposits`, `loans`, `equity`, `advances`, `new_loans`, `firm_write_offs`, `hh_write_offs`, `firm_defaults`, `interest_paid`, `book_gap`, and `deposit_rate` (annual). Later tasks add the fields their Interfaces name.
- **`MonetaryRecord.banks`** is set whenever the banking config is not the default, and None otherwise.

- [ ] **Step 1: Write the failing tests.**
  - `test_reserves_start_as_deposits_plus_capital`.
  - `test_wage_between_banks_moves_reserves`: a wage of 30 paid from bank 0 to bank 1 moves reserves by −30 and +30, with gaps 0.
  - `test_spending_waits_at_the_cb_until_clearing`: gaps are 0 after E1 and after clearing.
  - `test_treasury_at_cb_moves_reserves`: welfare of 10 paid to bank 2 raises R₂ by 10.
  - `test_identity_every_month_ten_banks`: 200 agents on 4 nodes with `TEN`, `FIRM_TYPES`, `DEATH_POLICY` and `issuance_path=(50, -50) * 6`. Both identities hold in each of 12 months.
  - `test_one_bank_reserves_are_the_base`: with the treasury at the bank, R₀ = M₀ + E₀ + C.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: reserves move with payments between banks; treasury at the central bank"`

---

### Task 4: Guarantee fund, cover, premiums (4b-h, decision 4)

**Files:** create `dgs.py` and `experiments/bank_calibration.py`; change `economy.py`, `bank.py`, `record.py` and `banking.py`. Tests: `tests/test_dgs.py`, `tests/test_bank_calibration.py`.

**Interfaces:**

- **Cover:** `insured(balances, cover, covered)` is min(balance, cover) where `covered`, else 0. Agents' money and co-op cash are covered; state-firm cash and the treasury (public bodies) are not. `cover` is reset at step 2 to round(`deposit_cover` × `_index_ratio()`), where `_index_ratio()` is extracted from `_index_thresholds` without changing it. A NaN ratio keeps the base.
- **Risk:** `risk_multiplier(equity, loans, ratio_min, ratio_target) -> Fraction` returns 3/2 when loans > 0 and equity < ceil(min × loans), 3/4 when equity ≥ ceil(target × loans) (loans 0 included), else 1. The band follows EBA GL/2015/10 (M; not in the report).
- **Fund:** `GuaranteeFund(n_banks)` holds `balance`, `debt` (owed to the treasury), `created` and a `milli` per bank. `premium(b, base, rate_ppb)` accrues with the milli rule. With the DGS on, `total_money()` adds `fund.balance` and `money_created()` adds `fund.created`.
- **Premium,** at step 15 before profit, charged only while `fund.balance` < floor(`dgs_target` × covered deposits): base floor((D_b + A_b) × multiplier) (multiplier 1 under `"flat"`), rate `monthly_rate_ppb(dgs_premium_rate)`, paid with `pay_out(coins, "premium")` (`BankMonth.dgs_premium`) and posted b → CB; it repays `fund.debt` first; `profit()` and `cash_profit()` subtract it.
- **Record:** `BanksRecord` gains `dgs_fund`, `fund_debt`, `covered_deposits` and `cover`.
- **Calibration:** `calibrate_cover(seeds=(100, …, 104), quick=False)` runs rung 7 with one bank and takes the p99 of `agent_money` at record 59. Its rounded mean becomes `DEPOSIT_COVER_COINS`, the default for `deposit_cover`. CLI: `cover`.

- [ ] **Step 1: Write the failing tests.**
  - `test_insured_parts`: balances [50, 150, 300], cover 100 and covered [T, T, F] give [50, 100, 0].
  - `test_risk_multiplier`: loans 1,000 with equity 50, 100 and 200 give 3/2, 1 and 3/4; loans 0 gives 3/4.
  - `test_premium_accrues_in_milli`: a base of 10,000 at 0.0008 pays 0, 1, 0, 1 coins in months 1–4, and 7 coins with milli 992 over 12 months.
  - `test_premium_stops_at_target_and_repays_debt_first`.
  - `test_cover_indexed_each_january`: a ratio of 1.1 at month 24 gives round(base × 1.1); NaN keeps the base.
  - `test_fund_in_both_identities`: `TEN` with the DGS on (cover 150), 200 agents, 24 months. Both identities hold, and Σ premiums = `fund.balance`.
  - `test_calibrate_cover_quick` (slow): one quick seed returns a whole number > 0 equal to its record's p99.
- [ ] **Step 2: Run** the files. Expected: FAIL.
- [ ] **Step 3: Implement.** Then run `uv run python -m experiments.bank_calibration cover --out results` and write the result into `DEPOSIT_COVER_COINS`.
- [ ] **Step 4: Run** the files and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: deposit guarantee fund with risk-based premiums and an indexed cover"`

---

### Task 5: Bail-in limited to the failed bank's own creditors

**Files:** change `dgs.py`, `bank.py`, `economy.py` and `record.py`. Test: `tests/test_economy_bail_in_banks.py`.

**Interfaces:**

- `bail_in_cuts(loss, balances, insured)` returns `pro_rata_cuts(min(loss, U), balances − insured)` and the remainder, U being the uninsured total.
- `_bail_in_bank(b)` runs at step 15 when E_b < 0 under `"bankrupt"` and `"own_creditors"`. It cuts only b's depositors (the treasury only if it banks at b); with the fund off nothing is insured. The fund pays the remainder from its balance (posting CB → b); if short, the treasury lends what it holds (`fund.debt`) and the CB creates the rest (`fund.created`). The levy on survivors is in plan B.
- **Fund shares:** `Bank.bail_in(..., fund_paid=0)` sets `fund_shares`, which count in `total_shares()`. `fund_payout(payout)` pays the fund's part into `fund.balance`.
- **Record:** `BankMonth` gains `dgs_paid_in` and `dgs_created`; `BanksRecord` gains `bail_in` (per bank), `fund_paid`, and `insured_cut` = Σ max(min(before, cover) − after, 0). `insured_cut` is 0 by construction; the experiment checks it.
- `"all_holders"` is unchanged, except that a treasury at the CB is skipped.

- [ ] **Step 1: Write the failing tests.**
  - `test_loss_stays_at_the_failed_bank`: 2 banks with E₁ = −100. Bank 0 is untouched, and no reserves move.
  - `test_insured_balances_never_cut`: cover 100, balances [300, 150, 80] and a loss of 100 give cuts and shares of [80, 20, 0].
  - `test_balance_at_cover_is_fully_insured` (Review Focus 1): balances [100, 0, 120] and a loss of 50 give cuts [0, 0, 20]; the fund pays 30 and receives 30 shares.
  - `test_fund_short_borrows_then_creates`: fund 10, treasury 5, remainder 30 give debt 5 and created 15, and the identities hold.
  - `test_treasury_at_cb_not_bailed_in`.
  - `test_fund_paid_dividends_on_its_shares`.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** it with `test_economy_bank_failure.py` and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: bail-in confined to the failed bank's uninsured creditors, the fund behind cover"`

---

### Task 6: Layer-0 acceptance

**Files:** `tests/test_banking_checks.py`.

- [ ] **Step 1: Write the slow tests.**
  - `test_ten_identical_banks_match_one_bank` (slow): rung 7, seeds 0–4, 300 agents on a 4-node random graph (density 0.3), 60 months. One bank (`treasury_at_cb`, `"own_creditors"`) against `TEN` with national footprints and no reviews. For loans, Σ equity, unemployment, the share of firms with a loan and of households with debt (means over months 31–60), and the final money stock: |mean₁₀ − mean₁| ≤ 2 sd₁ (ddof 1), or equal where sd₁ = 0. Gaps are 0 every month. If a field fails, stop and report it; do not loosen the bound.
  - `test_identity_every_month_with_layer0_on` (slow): `TEN`, DGS with cover 150, `"bankrupt"`, `bank_equity_init=0.001`, `FIRM_TYPES`, `STAGE_2B_POLICY`, monthly payroll, `issuance_path=(300, -300) * 30`, 500 agents, 60 months. Every month both identities hold, nothing is negative, and the `_check_month` parts add up with `+ dgs_premium − dgs_paid_in + dgs_created`.
- [ ] **Step 2: Run** `uv run pytest tests/test_banking_checks.py -v`. Expected: PASS.
- [ ] **Step 3: Commit** `git commit -m "test: ten identical banks match one bank; layer-0 identities"`

---

### Task 7: Clearing ledger, month-end netting (layer 1)

**Files:** change `books.py`, `economy.py` and `record.py`. Test: `tests/test_clearing.py`.

**Interfaces:**

- `BankBooks(banks, net=True)`: `post` adds to a (B+1)² ledger instead of moving reserves; `settle()` returns the net positions (column sums − row sums), moves reserves, records the gross total, and clears the ledger.
- `month_outflow(b)` is the bank's net reserve loss this month, under either mode.
- `_settlement_step()` runs at step 17c.
- `BanksRecord` gains `net_position`, `cb_position`, `net_sum` and `gross_cleared`.

- [ ] **Step 1: Write the failing tests.**
  - `test_ledger_nets_multilaterally`: postings (0→1, 50), (1→2, 30), (2→0, 20) and (0→cb, 5) give net [−35, 20, 10, 5], Σ 0, gross 105.
  - `test_same_bank_and_cb_postings` (Review Focus 5): (2→2, 9) makes no entry; a withdrawal of 4 at bank 1 posts (1→cb, 4); a created recapitalisation of 6 posts (cb→0, 6).
  - `test_net_and_gross_give_identical_month_end_stocks`: `TEN`, 200 agents, 12 months, clearing on and off. Month-end reserves, final money and homes are equal; every month `net_sum` is 0 and the gaps are 0.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: clearing ledger netted in reserves at month end"`

---

### Task 8: Standing facility (layer 1)

**Files:** change `bank.py`, `economy.py` and `record.py`. Test: `tests/test_standing_facility.py`.

**Interfaces:** At step 17c, after netting, each bank:

1. Pays interest on its advances at the rate in force + `slf_spread`, with the milli rule. It pays with `pay_out(coins, "slf")`, booked in `BankMonth.slf_interest`, posted to the treasury account (the CB remits its income).
2. Repays min(A_b, max(R_b, 0)).
3. If R_b < 0, borrows −R_b against collateral of floor((1 − haircut) × L_b) − A_b.
4. Books any need beyond that collateral as an advance too, and flags the bank `illiquid`; resolution comes in plan B.

There is no facility without clearing. `BanksRecord` gains `facility_draws`, `illiquid` and `slf_interest`.

- [ ] **Step 1: Write the failing tests.**
  - `test_short_bank_borrows_against_loans`: L 1,000 and R −200 give A 200, R 0 and gap 0.
  - `test_beyond_collateral_flags_illiquid`: L 100 and R −100 give A 100 and `illiquid`.
  - `test_repaid_from_surplus`.
  - `test_interest_at_policy_plus_25bp_to_treasury`: A 10,000 at policy 0.02 accrues 1,875,000 ppb, which is 18 coins with milli 750, paid to the treasury.
  - `test_natural_regime_never_uses_the_facility` (slow): `TEN` with clearing, 300 agents, 36 months; A stays 0.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: standing facility at policy + 25 bp against loan collateral"`

---

### Task 9: Footprints in use, reviews, bank choice (layer 2)

**Files:** change `bank_choice.py`, `economy.py` and `record.py`. Test: `tests/test_bank_choice.py`.

**Interfaces:**

- **Sampling:** `sample_candidates(current, reachable, at_node, reach, k, rng)` draws up to k other reachable banks without replacement. A bank with a branch at the node weighs q; one only next door weighs p (the economy's `reach`, as in H1). This is how distance enters.
- **Choice:** `choice_probabilities(u)` is a numerically stable softmax; `bank_utility` = `rate_sensitivity` × rate − `risk_penalty` × pd × uninsured share, and the current bank adds `switch_cost`; `perceived_pd(profit_12, equity_start)` = clip(−profit_12 / equity_start, 0, 1). When equity_start ≤ 0 it is 1.0 if profit_12 ≤ 0, else 0.0. Windows are kept per bank under choice.
- **Reviews:** `_bank_review_step()` at step 1b draws nothing with one bank. Otherwise it draws `_bank_rng.random(N)` for agents and again for co-op accounts; an account reviews if its draw is below the hazard or it was triggered last month. Reviewers, in index order, pick from the current bank plus the sample with one CDF draw; a switch posts the whole balance and relabels the account. Capitalist heads review as households; state cash never reviews. The uninsured share is max(balance − cover, 0) / balance (1 with the fund off, 0 at a zero balance). The current bank is always in the set, so moving never forces a switch.
- **Triggers** (month t, review at t + 1): `credit_refused`, when the bank's room or cap cut a loan the rules allowed (X ≥ 1) below 1; `moved`, set in `_migration_rule`; `resolution`, a bail-in at the account's bank; `dividend_cut`, in January, at a bank whose last-12-month payout is below the 12 months before.
- **State and record:** `first_bank` keeps the month-0 labels. `BanksRecord` gains `hh_switches`, `firm_switches`, `reviews`, and copies of `deposit_bank` and `cash_bank`.

- [ ] **Step 1: Write the failing tests.**
  - `test_sample_excludes_current_and_unreachable`.
  - `test_reach_zero_samples_only_banks_at_the_node`.
  - `test_choice_probabilities`: equal utilities give thirds; a stay bonus of ln 3 against three equal rivals gives P(stay) = 0.5.
  - `test_perceived_pd`: (−50, 1,000) → 0.05; (100, 1,000) → 0; (−1, 0) → 1.0.
  - `test_switch_moves_the_balance_through_reserves`.
  - `test_no_review_no_switch`: hazard 0 and no triggers give no switch in 12 months.
  - `test_trigger_reviews_next_month`, with `_bank_rng` patched.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: rare bank reviews and logit choice among nearby banks"`

---

### Task 10: Main bank, second lender, register, exposure cap (4b-e)

**Files:** change `economy.py` and `record.py`. Test: `tests/test_second_lender.py`.

**Interfaces:**

- **Exposure:** `_exposure(b, slot)` sums the slot's firm debt, suspense and household debt at bank b (one borrower); `_exposure_room(b, slot)` is max(floor(cap × max(E_b, 0)) − exposure, 0), unlimited with no cap.
- **Register:** `_unused_line(head, b)` is max(line − `_firm_owed`, 0), capped by b's room and its exposure room: every bank sees the firm's total debt. Household borrowing is also capped by exposure room.
- **Second lender:** with `second_lender` on, a firm refused by its main bank borrows from `second_bank[head]`, chosen once as the reachable non-main bank with the most room (a public figure; ties to the lower index; no draw). The refusal is a trigger. `second_bank` resets to −1 once nothing is owed there after step 10.
- **Recovery:** co-op recovery and owner liability run per lender, in bank order.
- **Record:** `BanksRecord` gains `refusals`, `second_bank_debt`, `firms_two_banks`, `main_bank_debt` and `firm_debt_total`.

- [ ] **Step 1: Write the failing tests.**
  - `test_refused_firm_borrows_from_second_bank_within_its_line`: line 500, main room 100, shortfall 200; the second bank lends 200.
  - `test_register_stops_double_credit`: with debt 450 on a line of 500, both banks refuse 100.
  - `test_exposure_cap_on_households_and_firms`: E 400 at cap 0.25 allows at most 100 per borrower.
  - `test_coop_end_recovers_debt_from_both_lenders` (Review Focus 3): cash 60 against 50 at bank 1 and 40 at bank 4 pays bank 1 in full and 10 to bank 4, which writes off 30.
  - `test_second_relationship_ends_when_repaid`.
  - `test_no_second_lender_without_the_switch`.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** it with the credit tests and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: second lender after refusal, credit register and large-exposure cap"`

---

### Task 11: Main-bank pricing (4b-d); deposit rates on the funding gap (4b-k)

**Files:** change `bank.py`, `economy.py` and `record.py`. Test: `tests/test_bank_pricing.py`.

**Interfaces:**

- **Class hazard:** `_class_hazard(young)` is firm defaults per firm loan-month over the last 12 months, across all banks. Firms are split by age (under 12 months, or older); with no loan-months it is 0.
- **Pricing** at step 10, under `main_bank_pricing`: the main bank prices as today; other lenders use PD = min(max(cash-flow PD, class hazard), p*), so the premium for having no record comes from the class hazard and today's cap.
- **Deposit interest** at the start of step 15, under `deposit_rates`: `deposit_rate_ppb` starts at `monthly_rate_ppb(deposit_rate_init × policy)`; each depositor earns (milli + balance × rate_ppb // 10**6) // 1000, vectorised over agents and firm cash, paid with `pay_out(sum, "deposit_interest")` (`BankMonth.deposit_interest`) and no posting; profit subtracts it; a treasury at the CB earns none.
- **Rate update** at the end of step 15: funding gap g = (L_b + `month_outflow(b)` − D_b) / max(D_b, 1); the rate moves by ±U(0, `deposit_rate_step`) (one `_bank_rng.random(B)` a month), up if g > 0 and down otherwise, clipped to [0, policy]; `BanksRecord.deposit_rate` stores it annual.

- [ ] **Step 1: Write the failing tests.**
  - `test_main_bank_on_record_outsider_on_class_hazard`: a cash-flow PD of 0.001 and a hazard of 0.07 give the main bank base + `risk_premium(0.001)`, and the second bank base + `risk_premium(0.004)`.
  - `test_class_hazard`: 2 defaults in 40 young loan-months give 0.05.
  - `test_deposit_interest_paid_from_equity`: 0.012/yr (1,000,000 ppb) on 1,000 coins pays 1 coin a month.
  - `test_deposit_rate_moves_on_the_gap_within_bounds`.
  - `test_natural_regime_rates_fall` (slow): layer 2, 300 agents, 36 months. The mean rate ends below its start.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and the bit-identity guards. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: main-bank pricing and deposit rates on the funding gap"`

---

### Task 12: Calibrate `switch_cost` (4b-a)

**Files:** create `banking_measures.py`; change `experiments/bank_calibration.py` and `banking.py`. Tests: `tests/test_banking_measures.py`, `tests/test_bank_calibration.py`.

**Interfaces:**

- **Switching rate:** `switching_rate(records, kind, start=12)` counts label changes per account-year from record `start` on. `kind` is `"households"` or `"firms"` (main-bank changes of live capitalist and co-op firms).
- **Layer-2 arm:** `LAYER2` is imported by the experiment. It is rung 7 with `TEN`, mixed footprints, and the DGS, clearing, choice, the second lender, cap 0.25, main-bank pricing and deposit rates all on.
- **Calibration:** `calibrate_switch_cost(seeds=(100, …, 104), quick=False)` bisects [0, 20] in 10 halvings towards a household switching rate of 0.04.
  - It stores the search path and the firm switching rate at the fit; the firm rate is reported, not fitted.
  - The fit, rounded to 2 decimals, becomes `CALIBRATED_SWITCH_COST`, the default for `switch_cost`.
  - CLI: `switch`.

- [ ] **Step 1: Write the failing tests.**
  - `test_switching_rate_on_synthetic_records`: 2 accounts over 25 records, with one change after record 12, give 0.5.
  - `test_calibration_quick` (slow): one quick seed returns a value in [0, 20], at which switching is within 0.01 of 0.04.
- [ ] **Step 2: Run** the files. Expected: FAIL.
- [ ] **Step 3: Implement.** Then run `uv run python -m experiments.bank_calibration switch --workers 8 --out results` and write the result into `CALIBRATED_SWITCH_COST`.
- [ ] **Step 4: Run** `uv run pytest -q -m "not slow"`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: switching cost calibrated on calibration seeds"`

---

### Task 13: Measures and experiment script

**Files:** change `banking_measures.py`; create `experiments/several_banks.py`. Tests: `tests/test_banking_measures.py`, `tests/test_several_banks_experiment.py`.

**Interfaces:**

- **Measures:** `concentration(assets) -> (CR5, HHI)`: CR5 is the share of the top 5, or of all when there are 5 or fewer. HHI = Σ(100 s)². NaN when the total is 0; `pass_through_beta(deposit_rates, policy_rates)`: the OLS slope of the mean deposit rate on the policy rate; NaN when the policy rate is constant; `reserves_to_deposits`; `kept_first_bank_share(records, first_bank)`; `banks_per_borrowing_firm`; `main_bank_credit_share`; `insured_share`; `per_bank_credit_and_losses`: per bank, the loans, new loans, write-offs, and `firm_loss_share` (the firm share of losses, NaN at 0; decision 3).
- **Arms,** read by `arm_config(arm) -> (dict, MoneyConfig, BankingConfig)`, which raises naming `arm` for an unknown one: `one_bank` (rung 7, `BankingConfig()`); `layer0` (`TEN`, national footprints, DGS on); `layer1` (plus clearing); `layer2` (`LAYER2`); `layer2_banks3` and `layer2_banks5` (3 or 5 banks, 2 national).
- **Runner:** `run_experiment(out_dir, *, quick=False, seeds=(0, …, 4), workers=1, arms=None)` builds runs as `credit_causes._build` does, paired by seed (full: 1,000 agents, 10 nodes, 120 months; quick: 300, 4, 36). Measures are second-half means; `summary[arm][field]` holds {mean, sd, n}; `steps` are seed-paired differences against the layer before (the 3- and 5-bank arms against `layer2`). `checks`: `identity_exact`, `net_sum_zero`, `one_bank_matches_rung7` (seed 0's final money, homes and employers equal a `banking=None` run) and `covered_never_cut`. It also stores `targets` (the report's check rows, with sources) and `calibration`, writing `results/several_banks.json` with NaN as null.

- [ ] **Step 1: Write the failing tests.**
  - `test_concentration_report_example`: shares 25/15/12/9/8/7/7/6/6/5 give CR5 0.69 and HHI 1,334.
  - `test_beta`: deposit rates of 0.25 × policy give 0.25; a constant policy gives NaN.
  - `test_measures_survive_an_empty_bank` (Review Focus 4).
  - `test_arm_configs`.
  - `test_quick_experiment_writes_json` (slow): arms `one_bank` and `layer2`, seeds 0 and 1, quick. The JSON equals the return value, and every check is true.
- [ ] **Step 2: Run** the files. Expected: FAIL.
- [ ] **Step 3: Implement.** CLI: `uv run python -m experiments.several_banks [--quick] [--workers 8] [--out results]`.
- [ ] **Step 4: Run** `uv run pytest -q`, slow tests included. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: several-banks experiment for layers 0-2"`

---

### Task 14: Run and write `docs/results/09-several-banks-a.md`

**Files:** create `docs/results/09-several-banks-a.md`.

- [ ] **Step 1: Run** `uv run python -m experiments.several_banks --workers 8 --out results`. Every check must be true; otherwise stop and report.
- [ ] **Step 2: Write** the document in seven sections:
  1. Setup: the seeds, the calibration seeds and both fitted values, the measurement window, the labels.
  2. Ten identical banks against one bank.
  3. Netting, reserves ÷ deposits, and facility use.
  4. Layer 2: household and firm switching, and the share keeping their first bank; CR5 and HHI; deposit rates and pass-through; banks per borrowing firm, and the share of credit from the main bank; credit and losses per bank, with the share from firm defaults; the insured share of deposits, and the fund ÷ covered deposits.
  5. Three, five and ten banks.
  6. Mechanical against genuine results, per the report's table. Mechanical: the identities, Σ net = 0, net = gross, the facility unused, rates at the floor, insured balances never cut, and concentration partly mechanical (footprints and uniform assignment).
  7. Limits.
- [ ] **Step 3: Check the writing rules.**
  - Each number traces to the JSON and is named at first use; computed numbers say how.
  - "a ± b (n = 5)" is the mean ± sd, ddof 1. Steps are paired by seed and say whether they exceed the spread.
  - Explanations are labelled tested, likely, or consistent with.
  - Results are reported against the targets, never tuned to them, with no process wording.
- [ ] **Step 4: Trace** every number against the JSON with `uv run python -c "import json; …"`.
- [ ] **Step 5: Commit** `git add docs/results/09-several-banks-a.md && git commit -m "docs: several banks, layers 0-2 results"`

---

## Done when

- `uv run pytest -q` passes, slow tests included, with existing tests unmodified and the four pins unchanged.
- Every check in `results/several_banks.json` is true, and `results/bank_calibration.json` holds both calibrated values.
- The results document traces every number to those two files.

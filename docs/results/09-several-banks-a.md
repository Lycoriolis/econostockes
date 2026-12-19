# Several banks, layers 0–2: labelled books, settlement and choice

Every measured number below comes from `results/several_banks.json`, written by `uv run python -m
experiments.several_banks --workers 8 --out results` at commit e6fb55b (the model code of 72f8c5b),
after the audit fixes of 977a0c6 (1,000 agents, 10 nodes, 120 months, `size`; seeds 0 to 4, `seeds`;
nine arms of five seeds each plus five rung-7 runs with no banking layer, one per seed, 50 runs in
all, `run_seconds`; wall time 189 s, `wall_time_s`). `results/` is git-ignored, so the command
regenerates it; the runs are deterministic. Where a number is not a field of the JSON but is
computed from its fields, the text says "computed" and gives the method.

**Re-run on 2026-12-08 after the audit fixes.** The audit fixes of commit 977a0c6 changed the
banking and credit code under every arm of this experiment. It was run again and this document
rewritten from the new JSON; every statement about what is inside or beyond the seed spread was
derived again from the new numbers. Against the previous run (before the audit fixes; not kept in
this JSON, its figures are quoted only in this note):

- No arm is row-identical to the previous run (computed by comparing the two JSON files' rows). All
  four checks are still true, `layer1` still equals `layer0` in every field, and there is still no
  failure, no facility draw and no fund payout in any arm.
- The levels move little. In `layer2` household switching was 5.27 ± 0.47%/yr and is 4.94 ± 0.65%,
  now at the top of the 3–5% band instead of just above it; CR5 was 64.8 ± 1.6% and is 64.0 ± 1.8%,
  HHI 1,131 ± 20 and 1,113 ± 27, the main-bank share of new firm credit 90.3 ± 2.5% and 91.2 ± 2.4%,
  reserves ÷ deposits 94.2 ± 0.15% and 94.3 ± 0.036%, the fund at month 120 0.534 ± 0.002% and
  0.538 ± 0.004% of covered deposits.
- One conclusion changes. The step in bank equity from one bank to ten was −168 ± 139 coins, beyond
  its spread, and the payout-off pair (+52 ± 228) tested it as a consequence of the per-bank payout
  rule. The step is now −156 ± 220 coins, inside its spread, as the payout-off pair's still is
  (+83 ± 267): this run does not show an equity effect of splitting (section 2).
- Other wording that changed with the spread. From one bank to ten, the step in new firm loans was
  −2,091 ± 1,529 coins, beyond its spread, and is 876 ± 2,236, inside it; of the three steps that
  exceeded the spread only investment still does. For `one_bank_cb` against `one_bank` the
  unemployment step is now beyond its spread (0.41 ± 0.45 points before, 0.36 ± 0.30 now). In the
  payout-off pair, splitting no longer moves the share of firms with a loan beyond the spread
  (0.37 ± 0.14 points before, 0.06 ± 0.13 now) and now moves unemployment (−0.29 ± 0.91 points
  before, −0.43 ± 0.28 now) and investment (34 ± 35 coins before, 55 ± 25 now). From `layer1` to
  `layer2` the steps in new firm loans and in the share of firms with a loan were beyond their
  spread (1,494 ± 1,114 coins and 0.23 ± 0.21 points) and are inside it (−788 ± 3,002 and
  −0.01 ± 0.65). With three banks, new firm lending no longer falls beyond the spread
  (−1,861 ± 1,240 coins before, −482 ± 1,070 now) and bank equity now rises narrowly beyond it
  (60 ± 113 coins before, 110 ± 104 now).
- The calibrated constants predate the audit fixes. The model still uses the switching cost 2.96 and
  the deposit cover 462 coins. Fitted again on the current code they come out at 3.04 and 437 coins
  (section 1); before the audit fixes the cost 2.96 gave household switching of 4.53 ± 0.55%/yr on
  the calibration seeds and the cover was 439 to 488 coins per seed. The constants were not changed
  for this re-run.

"a ± b" is the mean and sample standard deviation (ddof 1) over the five seeds, as stored in
`summary` (`mean`, `sd`, `n`); n is 5 for every cell quoted, so it is not repeated. **Steps are
paired by seed**: an arm and its baseline share the graph and the generator keys of each seed,
the per-seed difference is taken first, and its mean ± sd is given (`steps`). A step **exceeds
the seed spread** when its mean is larger than its sd. Explanations are labelled **tested** (an
arm isolates the cause), **likely** or **consistent with** (not isolated).
**Mechanical** marks a result that follows from the model's rules or its starting balance sheet
rather than from behaviour. Shares and rates are in percent (the field × 100); HHI is on the
0–10,000 scale; money is in coins.

## 1. Setup

**The question.** The several-banks design
(`docs/superpowers/specs/2026-11-24-several-banks-design.md`) splits the single bank of the
causal-credit stage into several banks, built in layers, each behind its own switch. This document
measures layers 0 to 2 against the check table of `docs/reports/Several banks for the ABM.md` (the JSON's
`targets`):

- **Layer 0, bank-labelled books.** Every deposit has a bank, the books are per bank, the
  treasury banks at the central bank, a failed bank's losses fall only on its own creditors with
  insured balances exempt, and a deposit guarantee fund collects premiums.
- **Layer 1, settlement.** Payments between banks go through a clearing ledger and are settled net
  in reserves at month end; a bank short of reserves can borrow at a standing facility.
- **Layer 2, choice and pricing.** Two national banks (all nodes) and eight regional ones (home
  node and neighbours); households and firms review their bank and may switch; a firm's main bank
  prices its loans on the firm's own repayment record and other banks add a premium; a refused
  firm may borrow from a second bank, which sees the firm's total debt; a bank's claim on one
  borrower is capped at 25% of its equity; banks set deposit rates from their funding gap.

Everything runs on rung 7 of the causal-credit ladder (every credit switch on, failure rule
`"bankrupt"`) in the **natural regime**: the model's money is the agents' starting coins, so
reserves are most of what banks hold.

**The arms** (`arms`, `banking`; each step is taken against `baselines`):

| arm | what it adds | baseline |
|---|---|---|
| `one_bank` | today's single bank, `BankingConfig()` | – |
| `one_bank_cb` | one bank; treasury at the central bank, own-creditor bail-in, guarantee fund | `one_bank` |
| `layer0` | ten banks, national footprints, agents assigned uniformly, fixed | `one_bank_cb` |
| `layer1` | + clearing ledger, month-end netting, standing facility | `layer0` |
| `layer2` | + mixed footprints, switching, second lender, 25% exposure cap, main-bank pricing, deposit rates | `layer1` |
| `layer2_banks3`, `layer2_banks5` | `layer2` with 3 or 5 banks (2 national) | `layer2` |
| `one_bank_cb_payout_off` | `one_bank_cb` with rung 7's `payout_above_target` off | `one_bank` |
| `layer0_payout_off` | `layer0` with `payout_above_target` off | `one_bank_cb_payout_off` |

`layer0` against `one_bank_cb` differs only in the number of banks, so that step isolates
splitting; so does `layer0_payout_off` against `one_bank_cb_payout_off`, with the payout rule
off in both. `layer2` against `layer1` adds several mechanisms at once, so its step is not
attributed to any one of them.

**Calibration.** Two values were fitted on separate calibration seeds 100 to 104
(`calibration.seeds`); the results here are measured on fresh seeds 0 to 4, and the experiment
refuses calibration seeds. Both were fitted before the audit fixes and are the constants the model
still uses (`CALIBRATED_SWITCH_COST` and `DEPOSIT_COVER_COINS` in `econostockes.banking`;
`calibration.switch_cost`, `calibration.deposit_cover`). For this re-run the two calibration
commands were run again on the current code, before the experiment (`uv run python -m
experiments.bank_calibration cover --out results`, then the same with `switch --workers 8`); the
experiment copies the files they write into `calibration.files`. The constants were not changed.

- The **switching cost** in the choice logit, 2.96 (`calibration.switch_cost`), was fitted to
  household switching of 4%/yr (`switch_target`). On the current code the same bisection ends at
  3.04 (`calibration.files["bank_switch_cost.json"].switch_cost`), where the calibration seeds give
  household switching of 4.24 ± 0.36%/yr (computed: mean and sd of `household_rate` in that file,
  4.00 to 4.87% per seed) and firm switching of 4.27%/yr (computed, same file, `firm_rate`). The end
  of the bisection is inside seed noise: its last four points (`path`, costs 2.97 to 3.05) give 3.98
  to 4.43% and are not monotone in the cost (3.01 gives 4.05%, 3.03 gives 4.09%), while the seed sd
  is 0.36 points. At the 2.96 the model uses, the calibration seeds give household switching of
  4.54 ± 0.18%/yr (4.34 to 4.76% per seed) and firm switching of 4.74%/yr on the current code
  (diagnostic, not in the JSON: `experiments.bank_calibration.switching_rates` at cost 2.96 on seeds
  100 to 104).
- The **deposit cover**, 462 coins (`calibration.deposit_cover`): the 99th percentile of agents'
  money at month 60 of the calibration runs, averaged over the seeds. On the current code the same
  calibration gives 437 coins (411 to 466 per seed, `calibration.files["bank_cover.json"]`). The
  cover is indexed yearly by the price index (468.6 ± 2.9 coins at month 120 in `layer2`,
  `banking.cover`).

Nothing else was fitted, and nothing was adjusted after the fresh-seed runs.

**The measurement window** (`window`) is the second half of each run, months 61 to 120. Shares,
rates and stocks are window means; switching rates are measured over the window; refusals,
switches, reviews, new loans and write-offs are window sums. Bank failures, insolvent-bank-months,
facility draws, illiquid months, fund payouts, coins created for the fund and the minimum reserves
of any bank (`min_bank_reserves_run`) are counted over all 120 months.

**Checks.** All four `checks` are true:

- `identity_exact`: M + E − L = M₀ + E₀ + C every month of every arm
  (`max_abs_identity_gap` 0 ± 0 everywhere) and, per bank, R_b + L_b = D_b + A_b + E_b every
  month in every arm with per-bank books, all but `one_bank` (`banking.max_abs_book_gap` 0 ± 0).
- `one_bank_matches_rung7`: on each of the five seeds, `one_bank` ends with the same total
  money, homes and employers as the rung-7 run of the same seed with no banking layer
  (`banking=None`).
- `net_sum_zero`: net settlement positions, the treasury's and central bank's included, sum to 0
  every month (`banking.max_abs_net_sum` 0 ± 0).
- `covered_never_cut`: no insured balance is cut in any bail-in (`banking.insured_cut` 0). With
  no failures in any arm (below) this check is never exercised.

## 2. Ten identical banks against one bank

| arm | unemployment % | closures %/month | firms with a loan % | firm default %/loan-month | new firm loans (coins) | bank equity (coins) | coins invested |
|---|---|---|---|---|---|---|---|
| `one_bank` | 24.6 ± 0.19 | 24.0 ± 0.39 | 9.65 ± 0.28 | 7.59 ± 1.3 | 29,180 ± 2,060 | 3,555 ± 75 | 100 ± 67 |
| `one_bank_cb` | 24.9 ± 0.29 | 24.2 ± 0.43 | 9.60 ± 0.40 | 7.11 ± 0.17 | 28,700 ± 1,930 | 3,593 ± 204 | 144 ± 84 |
| `layer0` | 24.7 ± 0.38 | 24.0 ± 0.42 | 9.69 ± 0.53 | 7.03 ± 0.84 | 29,580 ± 2,610 | 3,440 ± 51 | 304 ± 76 |

| step | unemployment pts | closures pts | firms with a loan pts | firm default pts | new firm loans | bank equity | coins invested |
|---|---|---|---|---|---|---|---|
| `one_bank_cb` − `one_bank` | 0.36 ± 0.30 | 0.20 ± 0.093 | −0.05 ± 0.48 | −0.47 ± 1.3 | −481 ± 3,350 | 38 ± 219 | 44 ± 27 |
| `layer0` − `one_bank_cb` | −0.20 ± 0.50 | −0.19 ± 0.81 | 0.09 ± 0.18 | −0.08 ± 0.84 | 876 ± 2,236 | −156 ± 220 | 161 ± 35 |

Fields: `unemployment`, `capitalist_closure_rate`, `credit.firms_with_loan_share`,
`credit.firm_default_rate`, `banking.firm_new_loans`, `bank_equity`, `invested`.

- **The treasury at the central bank, own-creditor bail-in and the fund** (`one_bank_cb` −
  `one_bank`) raise unemployment by 0.36 ± 0.30 points, the closure rate by 0.20 ± 0.093 points and
  investment by 44 ± 27 coins, all three beyond the spread; the other fields stay inside it. Three
  rules change at once and no failure occurs, so none of these steps is attributed.
- **Splitting into ten banks** (`layer0` − `one_bank_cb`) leaves unemployment, closures, firms with
  a loan and firm default inside the seed spread, as the report's table expects for ten identical
  banks. Of the other three steps one exceeds the spread:
  - **Coins invested in banks, +161 ± 35.** Not isolated.
  - **Bank equity, −156 ± 220 coins** (about −4%, computed as the step over `one_bank_cb`'s mean),
    is inside the spread: the step is negative in three seeds and positive in two (−480 to +53
    coins, computed per seed). With `payout_above_target` off in both arms the same step,
    `layer0_payout_off` − `one_bank_cb_payout_off`, is +83 ± 267 coins, also inside the spread
    (table below). The payout rule is applied per bank: each bank pays out its equity above its own
    target and keeps its shortfall, so ten banks pay out the surpluses of the ones above target
    without netting the shortfalls of the ones below, and one bank with the same total does not.
    That is a property of the rule (**mechanical**), but this run does not show its effect on
    equity: neither step exceeds its seed spread.
  - **New firm loans, +876 ± 2,236 coins** (and 17 ± 28 more loans, `firm_new_loan_count`), inside
    the spread. No fall in firm lending from each bank's smaller lending room is observed.

The payout-off pair (same fields, steps against `baselines`):

| step | unemployment pts | closures pts | firms with a loan pts | firm default pts | new firm loans | bank equity | coins invested |
|---|---|---|---|---|---|---|---|
| `one_bank_cb_payout_off` − `one_bank` | 1.05 ± 0.43 | 1.10 ± 0.53 | −0.04 ± 0.22 | −0.60 ± 1.6 | −1,240 ± 2,897 | 2,141 ± 333 | 44 ± 27 |
| `layer0_payout_off` − `one_bank_cb_payout_off` | −0.43 ± 0.28 | −0.30 ± 0.46 | 0.06 ± 0.13 | −0.52 ± 0.62 | 989 ± 2,091 | 83 ± 267 | 55 ± 25 |

The first row bundles four rule changes (the three of `one_bank_cb` and the payout rule off), so its
2,141 ± 333 coins of extra equity are not attributed to any one of them; **consistent with** banks
keeping the surplus the payout rule would pay out. In the second row, splitting with the payout rule
off leaves equity, new firm loans and the share of firms with a loan inside the spread; unemployment
falls by 0.43 ± 0.28 points and investment rises by 55 ± 25 coins, both beyond the spread, not
isolated.

## 3. Netting, reserves ÷ deposits and the facility

Adding the clearing ledger and netting (`layer1` − `layer0`) changes **no field at all**: every
step is 0 ± 0. **Mechanical.** Reserves are about 94% of deposits:

| arm | reserves ÷ deposits % (target natural ≈94, bills ≈15) | lowest reserves of any bank, any month (coins) | bank-months with negative reserves | facility draws | illiquid bank-months |
|---|---|---|---|---|---|
| `one_bank_cb` | 94.3 ± 0.23 | 102,200 ± 37 | 0 | 0 | 0 |
| `layer0` | 94.0 ± 0.21 | 6,671 ± 449 | 0 | 0 | 0 |
| `layer1` | 94.0 ± 0.21 | 6,671 ± 449 | 0 | 0 | 0 |
| `layer2` | 94.3 ± 0.036 | 3,498 ± 749 | 0 | 0 | 0 |

Fields: `banking.reserves_to_deposits`, `banking.min_bank_reserves_run`,
`banking.banks_negative_reserves_months`, `banking.facility_draws`, `banking.illiquid_bank_months`.

No bank comes near running out of reserves: the lowest balance of any bank in any month of `layer2`
is still 3,498 ± 749 coins, so a month's net outflow never exceeds its reserves, netting and gross
settlement end the month with the same balances, and the facility is never drawn. The 94% is the
report's figure for the natural regime, so meeting it is mechanical, not a calibration result. The
settlement code is exercised (`banking.gross_cleared`, 101,990 ± 443 coins a month in `layer2`,
about the whole money stock of 109,100 ± 293, `money_stock`), but nothing in this regime makes it
matter.

## 4. Layer 2: choice and pricing

### Switching and the first bank

| measure | field | target | `layer2` |
|---|---|---|---|
| household switching %/yr | `banking.hh_switching_rate` | 3–5 | 4.94 ± 0.65 |
| firm main-bank switching %/yr | `banking.firm_switching_rate` | ≈4 | 5.34 ± 0.98 |
| households keeping their first bank over 120 months, % (implied) | `banking.kept_first_bank_share_120m_implied` | over half (≈74 at 3%/yr) | 60.4 ± 4.1 |
| households that never switched over their household months, % | `banking.kept_first_bank_share` | (not like-for-like) | 71.6 ± 2.8 |
| mean household months behind that share | `banking.household_months` | – | 85.1 ± 0.45 |

- **Household switching** on the fresh seeds is 4.94 ± 0.65%/yr (4.30 to 5.78% per seed), at the top
  of the 3–5% band (two seeds of five are above 5%) and above the 4.54 ± 0.18% the same cost gives
  on the calibration seeds (diagnostic, section 1). The difference, 0.40 points, is about 0.8 seed
  sds (computed, unpaired, against the pooled sd of the two seed sets, which share no graph),
  **consistent with** seed variation. The cost was fitted to 4%, not to the band's top; it is
  reported as measured.
- **Firm switching**, 5.34 ± 0.98%/yr, is above the ≈4% target and above its 4.74% on the
  calibration seeds at the same cost (diagnostic, section 1). It was not fitted.
- **Keeping the first bank.** The like-for-like figure against the evidence that over half of
  households keep their bank for ten years is the survival the window's switching hazard implies
  over 120 months, (1 − household switching)^10: 60.4 ± 4.1%, above half and below the 74% that 3% a
  year would give, as a 4.9% rate implies. The share of agents that never switched while they were
  households is higher, 71.6 ± 2.8%, because it covers only 85.1 ± 0.45 household months on average:
  almost every agent heads a staffed firm at some point in 120 months, and its account then reviews
  as a firm's. That share is not a 120-month figure.
- Reviews: 1,801 ± 188 in the window (`banking.reviews`), of which 321.8 ± 178 triggered by a
  dividend cut, 48.6 ± 14 by refused credit and 37.4 ± 10 by a move (`banking.trigger_reviews.*`);
  188.2 ± 27 household and 62.2 ± 11 firm switches (`banking.hh_switches`, `banking.firm_switches`).

### Concentration

| arm | CR5 of assets % (target ≈69, range 34–95) | HHI (target ≈1,334) | largest bank's share % |
|---|---|---|---|
| `layer0`, `layer1` | 55.3 ± 0.56 | 1,018 ± 3.3 | 12.4 ± 0.36 |
| `layer2` | 64.0 ± 1.8 | 1,113 ± 27 | 15.3 ± 0.65 |
| step `layer2` − `layer1` | 8.67 ± 2.1 | 95 ± 28 | 2.88 ± 0.74 |

Fields: `banking.cr5`, `banking.hhi`, `banking.largest_bank_asset_share` (assets = reserves +
loans; the deposit-based figures, `deposit_cr5` and `deposit_hhi`, agree to within 0.1 point and
2 HHI).

- **Layer 0 is mechanical.** Ten national banks with agents assigned uniformly start with equal
  shares in expectation, and nobody switches: ten equal banks give CR5 50% and HHI 1,000 (computed);
  the measured 55.3% and 1,018 are that plus sampling noise.
- **Layer 2 concentrates**, by 8.67 ± 2.1 points of CR5 and 95 ± 28 HHI, both beyond the spread, but
  stays below the targets: CR5 64.0 ± 1.8% (inside the 34–95% range, below ≈69%) and HHI 1,113 ± 27
  against ≈1,334. **Partly mechanical**: the two national banks are reachable from every node, so
  uniform assignment among reachable banks gives them more customers from month 0, and they are the
  two largest (14.7% and 13.6% of assets, `per_bank.layer2.asset_share`, banks 0 and 1). How much of
  the rise is footprints and how much is switching is not isolated: `layer2` changes both at once.

### Firm credit: banks per firm, the main bank and the exposure cap

| arm | banks per borrowing firm (target ≈1.0–1.3) | main-bank share of new firm credit % (target ≈90) | firm refusals (window) | household refusals |
|---|---|---|---|---|
| `layer0`, `layer1` | 1 ± 0 | 100 ± 0 | 0 | 0 |
| `layer2` | 1.027 ± 0.007 | 91.2 ± 2.4 | 58.0 ± 21 | 0 |

Fields: `banking.banks_per_borrowing_firm`, `banking.main_bank_new_loan_share` (the flow of new
firm loans; the month-end stock measure is unreliable because firm loans are repaid within the
month), `banking.firm_refusals`, `banking.hh_refusals`.

A firm borrows from a second bank only after its main bank refuses a loan the credit rules allow, by
its lending room or the exposure cap. A firm plans hiring, firing and its wage floor (H1's cash
condition, F1) on its main bank's line only, already cut to that bank's room and exposure room; only
a wage borrowing (W1) or the co-op floor that the main bank cuts counts as a refusal and marks the
`credit_refused` review trigger. A plan scaled down to the main bank's capped line is neither, so
the refusal count leaves out plans cut by the room or the cap (not measured here). In `layer2` such
refusals happen 58.0 ± 21 times in the window, the refused firms borrow the rest from a second
lender, and the main bank provides 91.2 ± 2.4% of new firm credit, at the target, with 1.027 ± 0.007
banks per borrowing firm, at the low end of its range. With no cap and no second lender (layers 0
and 1) both are 1 by construction.

**The exposure cap** (pooled over the seeds' window loans, `exposure`; ratio = the lender's
claims on the borrower after the loan, its firm debt and suspense and the head's household debt
there, the measure the cap reads, ÷ the lender's equity):

| arm | loans | median | 90th pct | 99th pct | max | share above 0.25 % |
|---|---|---|---|---|---|---|
| `one_bank_cb` | 7,902 | 0.005 | 0.017 | 0.037 | 0.067 | 0 |
| `layer0` (no cap) | 7,988 | 0.056 | 0.174 | 0.358 | 0.850 | 4.02 |
| `layer2` (cap 0.25) | 7,904 | 0.051 | 0.151 | 0.231 | 0.250 | 0 |

- Without the cap, 4.02% of firm loans in ten banks would leave the lender with claims above 25% of
  its equity on one borrower; with it, none do. No change in firm lending beyond the seed spread is
  observed: from `layer1` to `layer2` the step in new firm loans is −788 ± 3,002 coins
  (`steps.layer2.banking.firm_new_loans`) and the step in the share of firms with a loan
  −0.01 ± 0.65 points, both inside the spread. The step bundles all of layer 2, so the cap's own
  effect on volume is not isolated.
- **Why the cap binds.** Not undercapitalisation: system equity is about 36% of loans in `layer2`
  (computed: `bank_equity` 3,440 over the sum of `per_bank.layer2.loans`, 9,638), against the 8%
  minimum (`capital_ratio_min`). It binds because each bank is small relative to its borrowers:
  about 344 coins of equity per bank (computed, `bank_equity` ÷ 10), against a mean new firm loan of
  18.2 coins (computed, `firm_new_loans` ÷ `firm_new_loan_count`), and about 2.6 new firm loans per
  bank per month (computed, `firm_new_loan_count` ÷ 10 banks ÷ 60 months). A firm that rolls loans
  with one small bank can reach a quarter of its equity. In real banking systems a single
  small-business loan is a negligible share of a bank's capital, so the cap's binding here is a
  property of the model's scale.

**Main-bank pricing.** An outside bank prices a firm loan at PD = min(max(the firm's cash-flow PD,
the default rate of its age class), p*), p* being the probability target `firm_pd_target`, 0.4% a
month. The class hazards outside lenders read, sampled after each window month, average 7.04 ± 0.74%
per loan-month for young firms and 5.79 ± 1.0% for older ones in `layer2`
(`banking.class_hazard_young`, `banking.class_hazard_old`), about 18 and 14 times p* (computed). The
young-firm hazard is at or above p* in every window month of every seed
(`banking.class_hazard_young_at_cap_share` 100 ± 0%), the older-firm hazard in 94.0 ± 6.5% of them
(85.0 to 100% per seed, `banking.class_hazard_old_at_cap_share`). In those months an outsider's PD
is p* whatever the firm's own record: **the outsider's price is set by the cap, not by the class
hazard** (mechanical, given the hazard). In the few months with the older-firm hazard below p*, the
outside price is the larger of the cash-flow PD and the hazard; those months are not broken down
further. The firm default rate itself is 6.78 ± 0.57% per loan-month (`credit.firm_default_rate`).

### Deposit rates and pass-through

| arm | mean deposit rate % | pass-through beta (target, bills regime: 0–0.4; sight ≈0.25) | policy rate % (window mean; within-run sd) |
|---|---|---|---|
| `layer0`, `layer1` | – (off) | – (off) | 1.26 ± 0.49; 1.05 ± 0.36 |
| `layer2` | 0 ± 0 | 0 ± 0 | 0.89 ± 0.25; 0.83 ± 0.16 |

Fields: `banking.deposit_rate`, `banking.pass_through_beta` (null where `deposit_rates` is off),
`banking.policy_rate_mean`, `banking.policy_rate_sd`; deposit interest paid is 0 coins
(`banking.deposit_interest`).

**Mechanical.** The deposit-rate rule raises a bank's rate when its funding gap (loans plus the
month's outflows against deposits) is positive and lowers it otherwise, within 0 and the policy
rate. The outflow is the net of the month's payments posted before the rate update at step 15
(`BankBooks.month_outflow`); welfare (step 16) and the postings of step 17, month-end settlement
included, come after it and are not in that month's gap. With reserves at 94% of deposits no bank
has a funding need, so every rate sits at the floor of 0 through the window, and the slope on the
policy rate is 0 although the policy rate moves. The beta target belongs to the bills regime, which
is deferred (section 7).

### Credit and losses per bank

| bank (`layer2`) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| asset share % | 14.7 | 13.6 | 9.78 | 8.85 | 12.3 | 6.84 | 8.98 | 8.02 | 10.1 | 6.78 |
| mean loans (coins) | 1,515 | 1,372 | 969 | 831 | 1,169 | 617 | 867 | 766 | 923 | 609 |
| firm write-offs (window) | 149 | 159 | 111 | 128 | 137 | 66 | 105 | 78 | 87 | 68 |
| household write-offs (window) | 1.8 | 0 | 4.4 | 10.4 | 0 | 3.0 | 18.0 | 0 | 12.6 | 8.2 |
| share of losses from firm defaults % | 99.0 | 100 | 95.6 | 91.9 | 100 | 96.3 | 87.9 | 100 | 90.6 | 94.5 |

Means over the seeds of `per_bank.layer2` (banks 0 and 1 are national). Across the system, firm
defaults are 94.8 ± 5.0% of losses (`banking.firm_loss_share_system`, 87.3 to 100% per seed);
household write-offs total 58 ± 55 coins in the window (`credit.hh_write_offs`) against about 1,088
coins of firm write-offs (computed, sum of the per-bank means). That high share is **mechanical** in
the sense that household loans are tiny gap loans with 2 ± 2 charge-offs in the window
(`credit.hh_chargeoffs`): banks' losses are firm losses because firms are what default. Losses scale
with size: the two national banks hold the largest books and the largest firm write-offs. No bank is
ever insolvent (`per_bank.layer2.insolvent_months` 0 for every bank).

### Insurance and the guarantee fund

- **Insured share of deposits**: 98.3 ± 0.36% (`banking.insured_share`). Near-universal cover is the
  design's choice (cover at the 99th percentile of balances).
- **Fund ÷ covered deposits**: the window mean is 0.403 ± 0.001% (`banking.fund_to_covered`). The
  fund grows through the run, so its **month-120 value** is the relevant comparison: 0.538 ± 0.004%
  (`banking.fund_to_covered_end`: `dgs_fund`, 573.0 ± 1.0 coins, over
  `banking.covered_deposits_end`, 106,455 ± 906 coins). The target is ≈0.8% at steady state, and the
  premium rate, 0.08% a year, is the EU's 0.8% spread over ten years, so 120 months would reach 0.8%
  only at full rate on covered deposits. At month 120 every bank of every seed is at the risk
  multiplier 3/4 that applies to banks with equity at or above their capital target
  (`banking.premium_multiplier_3_4_share_end` 100 ± 0%; read from month-end equity and loans). At
  3/4 throughout, the ten-year accumulation is capped near 0.61% (computed: 0.75 × 0.08% × 10 ×
  `banking.deposits_to_covered_end`, deposits being 1.0173 ± 0.0068 times covered deposits).
  **Likely** that the multiplier applied in every month, not only the last: equity stays far above
  the target (about 36% of loans, section 4, against an 18% target, `capital_target_ratio`), but
  only month 120 is read. The measured premium flow, 290.2 ± 0.84 coins in the window
  (`banking.dgs_premium`), is 58.0 coins a year (computed, ÷ 5 years); at 3/4 of 0.08% a year on
  month-120 deposits (`covered_deposits_end` × `deposits_to_covered_end`, 108,293 coins on average)
  it would be 65.0 coins a year (computed), so the measured flow is 10.7 ± 0.2% below it (computed
  per seed as 1 − measured ÷ that rate). Deposits at month 120 are not the window's deposits, and
  the remainder is not isolated. The premium base is all deposits and advances, insured or not,
  which pushes the other way.
- **No payouts.** `fund_paid`, `fund_created` and `fund_debt` are 0 in every arm: no bank failed, so
  the fund was never used. The rule that the central bank creates what a fund short of money must
  pay (a labelled stand-in until the levy of the next plan) is therefore untested here.

## 5. Three, five and ten banks

| arm | household switching %/yr | implied 120-month keep % | CR5 % | HHI | largest share % | firm refusals | main-bank share % | banks per borrowing firm | new firm loans |
|---|---|---|---|---|---|---|---|---|---|
| `layer2_banks3` | 2.46 ± 0.42 | 78.0 ± 3.4 | 100 | 3,498 ± 254 | 38.6 ± 4.7 | 0.6 ± 1.3 | 99.9 ± 0.23 | 1.000 ± 0.001 | 28,300 ± 1,280 |
| `layer2_banks5` | 3.94 ± 0.63 | 67.0 ± 4.4 | 100 | 2,247 ± 79 | 27.4 ± 2.4 | 7.2 ± 4.9 | 98.9 ± 0.66 | 1.004 ± 0.003 | 30,130 ± 2,770 |
| `layer2` (10) | 4.94 ± 0.65 | 60.4 ± 4.1 | 64.0 ± 1.8 | 1,113 ± 27 | 15.3 ± 0.65 | 58.0 ± 21 | 91.2 ± 2.4 | 1.027 ± 0.007 | 28,790 ± 823 |

| step against `layer2` | household switching pts | HHI | firm refusals | main-bank share pts | new firm loans | bank equity |
|---|---|---|---|---|---|---|
| 3 banks | −2.48 ± 0.88 | 2,385 ± 241 | −57.4 ± 20 | 8.70 ± 2.2 | −482 ± 1,070 | 110 ± 104 |
| 5 banks | −1.00 ± 1.02 | 1,134 ± 99 | −50.8 ± 24 | 7.69 ± 2.8 | 1,340 ± 3,300 | 48 ± 54 |

- **CR5 is 100% with five or fewer banks by definition** (mechanical). HHI is 3,498 and 2,247, above
  the 3,333 and 2,000 of equal shares (computed), with the national banks again the largest.
- **Fewer banks, fewer refusals.** Bigger banks rarely meet the exposure cap: refusals fall by
  57.4 ± 20 (3 banks) and 50.8 ± 24 (5 banks), both beyond the spread, and the main bank provides
  almost all firm credit. **Consistent with** the cap binding through bank size (section 4).
- **Switching falls with three banks**, by 2.48 ± 0.88 points, beyond the spread, to 2.46%/yr, below
  the band; with five the step, −1.00 ± 1.02 points, is inside its spread. **Consistent with** fewer
  alternatives to compare and with no dividend-cut reviews in any seed of the three-bank arm
  (`trigger_reviews.dividend_cut` 0, against 321.8 ± 178 with ten); not isolated. The switching cost
  was fitted with ten banks.
- New firm lending is inside the spread with three banks (−482 ± 1,070 coins) and with five
  (1,340 ± 3,300), and so is unemployment. Bank equity rises by 110 ± 104 coins with three banks,
  narrowly beyond the spread, and is inside it with five (48 ± 54). Not isolated.

## 6. Mechanical against genuine

Following the report's table ("Most stability results will be built in unless stress arms are
run"), and the anti-goal of reporting stability that follows from ample reserves:

**Mechanical (true by construction or by the starting balance sheet):**

- The identities, per-bank books, Σ net settlement = 0, and `one_bank` reproducing rung 7: code
  checks (section 1).
- Netting equal to gross, `layer1` identical to `layer0` in every field, no facility use, no
  illiquid month, reserves ÷ deposits ≈94%: no bank is ever short of reserves (section 3).
- Deposit rates at the floor and beta 0 in layer 2; null where the feature is off (section 4).
- No failures, no insolvent bank-month, no fund payout, no coins created for the fund, no insured
  balance cut: nothing in these arms stresses a bank, so the resolution rules are not exercised.
  Zero failures in 120 months is also what the evidence predicts for calm times (about 0.1 per
  decade for ten banks, in the report).
- Layer-0 concentration near 1/n, and CR5 = 100% with three or five banks.
- In layers 0 and 1: zero switching, a kept share of 100%, one bank per firm and a main-bank share
  of 100% (no choice is offered).
- Firm defaults as most of the losses (94.8 ± 5.0%): household write-offs are small.
- The per-bank payout rule: each bank pays out its own surplus. Its effect on equity is not shown by
  this run: the equity step from one bank to ten is −156 ± 220 coins and the payout-off pair's
  +83 ± 267, both inside the spread (section 2).
- The fund's shortfall against 0.8% after ten years, 0.538 ± 0.004% at month 120: the premium rate
  spreads 0.8% over ten years and every bank is at the 3/4 multiplier at month 120, which caps the
  ten-year sum near 0.61%; the further 10.7% gap between the measured premium flow and that rate is
  not isolated (section 4).
- The outsider's price set by the cap p*: the class hazards average about 18 and 14 times p* and are
  at or above it in every young-firm month and 94.0 ± 6.5% of older-firm months (section 4).

**Genuine (behaviour, measured against targets):**

- Household and firm switching, 4.94 ± 0.65 and 5.34 ± 0.98%/yr, and the implied 120-month survival
  of the first bank, 60.4 ± 4.1%.
- The concentration rise in layer 2 (CR5 +8.67 ± 2.1 points), partly footprint design.
- Banks per borrowing firm, 1.027, and the main-bank share of new firm credit, 91.2%, from the
  exposure cap and the second lender. With the cap, no change in firm lending beyond the seed spread
  is observed at full size; the cap's own effect on volume is not isolated.

## 7. Limits

- **Why the bills regime, liquidity-draining runs and the interbank market are deferred.** In a
  bills regime banks would hold treasury bills instead of most of their reserves. Real bills are
  top-quality liquid assets a bank can sell or borrow against at par almost at once, so reserves
  plus bills would stay at about 94% of deposits and the bills regime would be as inert as the
  natural one; making bills hard to sell only so that shortages appear would be forced behaviour.
  Banks become fragile when loans dominate their assets, and that depends on how much households and
  firms borrow. Here loans are about a tenth of bank assets (computed: per-bank mean loans sum to
  9,638 coins in `layer2`, against a money stock of 109,100 coins held almost entirely as deposits
  that are 94% backed by reserves). Runs that drain liquidity and the interbank market do nothing
  until reserves are scarce, so layers 5 and 6 wait until credit demand has been addressed.
- **No stress.** No arm shocks a bank, so failure, the creditor order and the fund are untested by
  these runs; they are tested only by the unit tests of the code.
- **One size, one length, five seeds.** 1,000 agents, 10 nodes, 120 months. The exposure cap's
  effects depend on bank size and are reported at full size only.
- **Wright's firm churn is untouched.** Firm default per loan-month is 6.78 ± 0.57% in layer 2, far
  above the causal-credit target of 0.35–0.45%, and 9.68 ± 0.24% of firms have a loan
  (`credit.firms_with_loan_share`) against 15–40%. Bank losses, and the outsider price, are
  dominated by that churn.
- **Not measured here:** the uninsured share's response to a default-probability gap (no such
  experiment; only the insured share is reported), interbank claims (no market; 0 by construction),
  and every layer-3 to layer-6 target (resolution mix, fund loss, run size, entry, cascades).
- **Deposit cover and premiums** come from rules sourced in the report; the premium rate and the
  multiplier were not swept.

## 8. Open questions for the owner

1. **Credit demand and Wright's firm churn as the condition for layers 5 and 6.** Fragility needs
   loans to dominate bank assets. With a quarter of capitalist firms closing each month and
   households borrowing a median of 22 coins, loans stay about a tenth of assets and the bills
   regime, runs and interbank market would be inert. Should the firm-survival and credit-demand
   questions of the causal-credit stage be taken up before layers 5 and 6, and on what terms?
2. **Proceed to plan B (failure, resolution, entry)?** Layers 3 and 4 can be built and tested with
   stress arms (a loss or demand shock to one bank), as the report recommends, without the bills
   regime. Their results would be conditional on the shocks, and in the natural regime resolution
   costs will be low mechanically (failed banks' assets are mostly reserves).
3. **Concentration below target.** CR5 64.0% and HHI 1,113 sit inside the observed range but below
   the ≈69% and ≈1,334 of the example. Is a mixed-footprint system that concentrates this much
   acceptable, or should the footprint design (two national banks, uniform assignment at month 0) be
   revisited on evidence, rather than to reach the number?
4. **The calibration predates the audit fixes.** The model uses the switching cost 2.96 and the
   deposit cover 462 coins fitted before the audit fixes; on the current code the same fits give
   3.04 and 437 coins (section 1). With 2.96, household switching is 4.94%/yr on seeds 0 to 4, at
   the top of the band, and 4.54% on the calibration seeds, against the 4% target. Should the two
   constants be fitted again, which would move every result from this stage on, and should the
   calibration use more seeds before plan B relies on switching (for example for run destinations)?
5. **The per-bank payout rule.** Each bank pays out its own surplus without netting the others'
   shortfalls. In this run its effect on ten-bank equity is inside the seed spread (−156 ± 220 coins
   against one bank, about −4%). Is paying each bank's surplus without netting the realistic rule
   (banks are separate companies), or was the rule meant as a system-level target?

# The ten findings of the outside review: design

Status: waiting for approval. Nothing below is built. Written 2026-12-09 against `main` at
`739c037`.

## Why

An outside review of `main` (`codebase_and_logic_review.md`, section 3) lists ten defects. All
ten reproduce on the real code. `tests/test_logic_review.py` holds 15 cases, at least one per
finding. Each states what should hold and fails today. They are marked expected-to-fail, so the
suite stays green, and a fix has to remove the mark. To see them fail:
`uv run pytest --runxfail tests/test_logic_review.py`.

The ten are of three kinds.

- **Two are defects in the model's accounting**: 3.1 under `capital_enabled` and 3.3 under
  `firm_books`. Fixing them moves stored results.
- **Three are recorded choices**, not slips: the price level (3.2), founding under
  `occupational_founding` (3.5, ruling N17) and dominance within noise (3.8, stated in document
  07). The review argues against them. Whether to keep them is yours. Changing 3.2 would move
  every run with money.
- **Five are wrong only where no experiment goes, or check nothing**: one rule (3.4), three
  measures written before a later switch existed (3.6, 3.7, 3.9) and one check (3.10).

## Goals

- Each finding is either fixed or kept as a recorded choice, with the reason written where the
  next reader will look for it.
- No stored result changes unless you decided it.
- With `capital_enabled` and `firm_books` off, every run is bit-identical.
  `tests/test_snapshots.py` is not touched.

## Non-goals

- No new economics: no co-op or state founding by occupational choice, no re-fit of a
  calibrated constant, no answer to sections 4 to 6 of the review.
- No experiment is re-run under this design until you say so.

## Anti-goals

- No fix chosen because it leaves a number where it is, or moves it.

## The findings

"Moves" is what a fix would change in the stored results. The measurements behind the sizes are
at the end.

| # | What happens today | Verdict | Moves |
|---|---|---|---|
| 3.1 | A month's wear is floored to whole coins and the rest is dropped. Wear under one coin a month is never recorded. | Defect | 10 (13 of 17 arms), 11 (28 of 30), 12 to 14 (every arm) |
| 3.1 | A capital order that buys no unit: the coins are final, and no cost is ever booked. | Defect | the same |
| 3.2 | The price level is the spending-weighted mean of node prices, not coins per unit sold. | Recorded choice | none if kept; 08 to 14 and two calibrations if changed |
| 3.3 | A bail-in cuts a books firm's cash and leaves its undrawn profit and equity as they were. | Defect | 11 (its 11 firm-books arms), 12 to 14 (every arm) |
| 3.4 | `wanted_staff` stops at the first worker that does not pay, also when rho > 1. | Defect, dormant | none: rho is 1 in every experiment |
| 3.5 | `occupational_founding` founds capitalist firms in any system. | Recorded ruling, not enforced | none: every arm is capitalist |
| 3.6 | `firm_sizes` leaves out the working owner; it counts public employers, `type_shares` does not. | Defect in a measure | none |
| 3.7 | `switching_rate` reads a books firm's bank from the owner's own account. | Defect in a measure | none |
| 3.8 | A cycle of dominance leaves the frontier empty. | Recorded choice with an unhandled case | none, or 07 (your choice) |
| 3.9 | `real_net_wealth` and `CapitalRecord.net_worth` misstate an owner's wealth under `firm_books`, and after a closure. | Defect in a measure | none |
| 3.10 | `narrative_gap` cancels the public terms it is reported as checking. | Defect in a check | no number; three sentences in 13 and two in 14 |

Three things the reproduction turned up:

- **Changing 3.2 would reach documents 08 and 09 too**, not only 10 to 14. The price index runs
  in every run with money, and the two bank calibrations (cover 462, switch cost 2.96) were
  fitted on such runs.
- **The stored policy search has dominance cycles.** Each of the four frontiers taken over 200
  or 300 points has 3 to 8 groups of points that dominate each other in a ring. So 3.8 is not
  only a constructed case.
- **`firm_sizes` gives a firm with no producer a size of -1**, and `type_shares` counts it as
  -1 worker. In a small public-finance run 6 of 30 capitalist firms have none at month 12, and
  some firm has none in every month of three seeds. The fix of 3.6 covers it. Base-model runs
  have no such firm (four systems, two seeds, 240 months each), so documents 05 to 07 keep
  their numbers.

## Decisions that are yours

Each has my recommendation, marked as mine.

**1. Fix 3.1 and 3.3, and when to re-run documents 10 to 14.** Both change the model, so the
fix and the re-run have to land together: otherwise five documents describe a model `main` no
longer runs. The stored runs took 4 hours 1 minute in all with 8 workers (19, 48, 36, 38 and
101 minutes, `wall_time_s` in each JSON), before the diagnostics and the rewriting of five
documents.

- (a) Approve both. I build them on this branch, test first, and nothing merges until the
  re-run is done. The re-run waits until stage 4b's experiment has finished: 4b runs the base
  model, so its results do not depend on these fixes, but it needs the laptop.
  **[my recommendation]**
- (b) Approve both, but not now: the fixes stay unmerged on this branch, and documents 10 to 14
  get a short note of the two defects with the measured sizes.
- (c) Put each fix behind a switch that is off by default. Documents 10 to 14 stand as run;
  later stages switch it on. I advise against: the default would be the wrong accounting, and
  two code paths stay for good.

I expect small changes in documents 11 to 14: in the firm-books arms the floor drops 5 to 6%
of the write-down, the orders that buy nothing are under 3% of capital spending, and the
bail-in cuts are tens to hundreds of coins in a run. In document 10's `capital` arm the shares
are larger (36% and 8%), where about fifty times less capital is written down. All of this is
likely, not tested.

**2. The price level (3.2).** The money plan and spec both record it as "spending-weighted mean
of node prices", and ruling T4 makes it the owners' deflator. On the substance I think the
review is right: the model has one good, so coins per unit sold is its price level. The present
index equals that times (1 + the squared relative spread of node prices, weighted by units
sold), so it also moves when prices spread out. On one seed of four stored arms it is 6% to 29%
above coins per unit, and its 12-month inflation is more volatile (19.2 points of standard
deviation against 10.3 in `founding_pf`). The two readings have opposite signs in 15 to 24% of
months. The Taylor rule, wage resets, thresholds and the deposit cover all read this index.
Both series come from the same runs, in which the model reacted to the present index; what a
run would do on the other index is not known.

- (a) Keep the ruling for now. Say in the docstring and in the money spec what the index does
  with price spread. Add coins per unit sold as a measure beside it (computed from the
  records; the model does not read it), so documents can report both. Bit-identical.
  **[my recommendation with this design]**
- (b) Change the model's index to coins per unit sold. Every run with money moves: documents
  08 to 14 and both calibrations. That is 4 hours 12 minutes of stored run time, the two
  calibrations on top (their times are not stored), a possible re-fit, and seven documents. If
  you take 1(a), the same re-run can carry it and documents 10 to 14 are rewritten once; the
  effect of the index can then not be told apart from that of 3.1 and 3.3.
- (c) Add a switch for the rule, the present one the default, and run one pair of arms. It is
  the only way to see what the index does by itself before paying for seven documents: two
  arms on five seeds, a small experiment of its own after stage 4b.
  **[my recommendation as the next step]**

**3. Founding in a system that is not capitalist (3.5).** Ruling N17 says the switch requires
an all-capitalist economy. Nothing enforces it.

- (a) Enforce it: `Economy` refuses `occupational_founding` with a system that is not
  all-capitalist. **[my recommendation]**
- (b) Let co-ops and state firms be founded by occupational choice. That is new economics and
  needs its own design.

**4. The frontier (3.8).** Document 07 states the rule and says it is not transitive.

- (a) Keep the rule and the stored frontier. `frontier` gets one more case: when the rule
  leaves no candidate, it returns the candidates that only their own ring dominates. Document
  07 gains one sentence with the count of rings. Bit-identical. This is a guard, not a cure:
  on a frontier that is not empty, a point that only its own ring dominates stays off, as
  today. **[my recommendation: document 07 is far from the work in hand]**
- (b) Treat rings the same way everywhere. Then document 07 changes: with co-ops the final
  frontier goes from 9 to 10 points; without, the first frontier goes from 14 to 23 and the
  final from 7 to 11. The refinement starts from the first frontier, so the policy search has
  to run again (92 minutes) and the document is rewritten.
- (c) The policy-search spec read literally ("at least as good on all three", no tolerance).
  It has no rings. Frontiers grow to 46 and 65 candidates. Re-run as in (b).

**5. The narrative form of the pool (3.10).** The record defines the narrative saving as
non-owners' net saving plus public wages and transfers less their taxes. So `narrative_gap`
reduces to the pool identity, which is checked already, and it cannot fail on the public
terms. What does check those terms is a test: `tests/test_public_purchases.py` compares
transfers and non-owners' taxes with independent totals of the record, every month of a small
run. I ran the same comparisons over one full-size run of `founding_pf` (seed 0, 360 months)
and every month agrees to the coin. So the claim of documents 13 and 14 holds where I looked;
the field they cite cannot show it.

- (a) Stop reporting it as a check: remove `narrative_gap` from `public_shares`, from the
  experiment's list of checks and from the two trace scripts, and keep the two derived lines.
  Documents 13 and 14 say that the narrative form follows from the pool identity, and name
  the test that checks its public terms. No number changes. **[my recommendation]**
- (b) As (a), and the test's comparison moves into the measure, so every run reports the
  largest difference between a public term and its record total. As written it holds only
  under capitalism without state firms, which is every stored arm.
- (c) A real identity for the saving itself: an account of everything that moves non-owners'
  money in a month. That is about ten terms, and its own plan.

**6. A former owner's net worth (3.9).** `CapitalRecord.net_worth` is documented as money less
household debt for anyone who heads no capitalist firm. Without firm books a closed firm's
owner still owes its line, so the debt vanishes at closure and comes back as repayments. I
propose to subtract it. This changes a documented definition and the expected values in two
existing tests. No stored result reads it. **[my recommendation: change it]**

## The fixes

All of these are my calls. Each is the smallest change that makes its reproduction pass.

**3.1, wear.** Each head carries the milli-coins of wear not yet booked, as a loan does for
its interest. Step 1c adds the month's write-down to the carry, books the whole coins and
keeps the rest. Over a vintage's life the wear booked equals its cost. The carry is cleared
when the firm ends.

**3.1, an order that buys no unit.** The coins stay final, as today
(`test_zero_units_allocated_coins_are_final`). They go into the same carry, so they are wear
of the next month, everywhere wear is read: taxable profit, the profit window, undrawn profit
and the value added an owner learns from. An order that buys units is installed at its whole
cost (less under a milli-coin a unit), so only this case loses coins.

**3.3, bail-in.** The cut of a books firm's cash is deducted from its undrawn profit, which may
go negative like any loss. Founding equity is not touched. Dividends on the shares stay income,
as today.

**3.4, staff wanted.** For rho > 1 `wanted_staff` scans every size the cash allows and returns
the most profitable one, ties to the larger. For rho of 1 or less the present scan stays, since
it finds the same size. This mirrors `affordable_staff`. The spec's "largest n whose marginal
revenue covers the wage" has no single reading once marginal revenue can rise with size; the
most profitable size is what it gives whenever it is well defined.

**3.6, firm sizes.** A firm's size is its producers, as the model counts them: staff, plus the
head where the head works. A public employer and a dormant firm have none and get no size.
`type_shares` stays over the three firm types; its docstring says where public employment is
measured. `firm_exit_hazard` counts the three firm types only.

**3.7, switching rate.** The record says which account is each firm's, by the model's own rule
(`Economy._firm_account`). The measure reads it. Under firm books the owner's own account
counts as a household's.

**3.9, net wealth.** `CapitalRecord.net_worth` stops at 0 for the company's part when the
owner is not liable (`firm_books` without `guarantee`), and keeps what a former owner still
owes (decision 6). `real_net_wealth` reads that figure when the record has it, and a run with
firm books always has it. Records without it are computed as today.

## Left to the builder

- The names of the carry and of the record field.
- Whether the write-off of a lost order enters the same month's tax or the next (the test
  allows either; the carry gives the next).
- The list of pinned fingerprints that 3.1 and 3.3 change. I know of six:
  `FINGERPRINT_CAPITAL_ARM` and the five in `tests/test_survival_b_pins.py`. The plan lists
  every one and each is refreshed in the commit that changes it.

## Evaluation

What would count as working:

- The 15 reproductions pass with their marks removed. A kept ruling turns its test into a test
  of the ruling.
- The whole suite passes, run alone. `ruff check` passes.
- **Fixes that must move nothing** (3.4 to 3.10, and 3.2 and 3.8 under option a): every pinned
  fingerprint is unchanged, and a `--quick` run of each experiment that computes a touched
  measure gives the same rows before and after (`calibrate_mixed`, `systems`, `policy_search`,
  `several_banks`, `money_smoke`, and `public_finance` apart from the field decision 5
  removes).
- **3.1 and 3.3**: the money, bank, capital, firm-cash and pool identities stay exact every
  month. Wear booked over a vintage's life equals its cost to the coin. With `capital_enabled`
  and `firm_books` off, every fingerprint is unchanged.
- **After the re-run**, if you approve it: each of documents 10 to 14 is checked against its
  new JSON, with the trace scripts for 12 to 14, and every changed number is rewritten. A
  result that moves outside its old seed spread is reported as a finding.

What I could not check: how far 3.1 and 3.3 move any reported measure. That needs the re-run.

## Measured on stored arms

One seed (0) of each arm at the experiments' full size (1,000 agents, 10 markets, 360 months),
with counters that read and change nothing. These are sizes on today's path, not the effect of
a fix. They are not stored as results. The scripts and their output are kept outside the
repository, in `~/.config/Claude/side-session-notes/local_5d81a4d3-cea0-41d1-a16b-8d3c9f7a27c4/logic-review-fixes/`,
which a cleanup may remove.

| Arm (document) | Book written down | Wear recorded | Orders that bought nothing | Firm cash cut in bail-ins |
|---|---|---|---|---|
| `capital` (10) | 9,081 coins | 5,821 (64%) | 41 of 284 orders, 8.0% of the coins | none |
| `books` (11, 12) | 493,705 | 466,806 (95%) | 728 of 9,694, 2.7% | 8 cuts, 45 coins |
| `founding_pf` (13, 14) | 1,336,112 | 1,256,656 (94%) | 1,651 of 23,111, 2.8% | 156 cuts, 536 coins |

Owner draws over the same runs were 1,039,085 coins in `books` and 6,082,831 in `founding_pf`.

The price level against coins per unit sold, months 120 to 360, both as the 3-month index. The
first column is the mean and range of their ratio; the second is the standard deviation of
12-month inflation on each; the third is the mean absolute difference between the two:

| Arm (document) | Level ÷ coins per unit | 12-month inflation, sd | Mean gap | Opposite signs |
|---|---|---|---|---|
| `layer2_banks5` (09; run here for 360 months, the document's runs have 120) | 1.06 (1.02 to 1.12) | 3.7 against 3.2 points | 2.0 points | 24% of months |
| `capital` (10) | 1.06 (1.02 to 1.17) | 4.9 against 3.7 | 1.9 | 15% |
| `books` (11, 12) | 1.13 (1.04 to 1.34) | 7.3 against 4.3 | 3.8 | 23% |
| `founding_pf` (13, 14) | 1.29 (1.10 to 1.81) | 19.2 against 10.3 | 11.0 | 22% |

The stored policy search (`policy_search.json`), recomputed with the code's own rule, which
reproduces every stored frontier:

| Frontier | Points | Rings | Stored | Rings kept (4b) | Spec read literally (4c) |
|---|---|---|---|---|---|
| with co-ops, sample | 200 | 3 | 11 | 11 | 25 |
| with co-ops, sample and refinement | 300 | 4 | 9 | 10 | 46 |
| without co-ops, sample | 200 | 3 | 14 | 23 | 53 |
| without co-ops, sample and refinement | 300 | 8 | 7 | 11 | 65 |

## Which test reproduces which finding

| # | Test in `tests/test_logic_review.py` | Today |
|---|---|---|
| 3.1 | `test_wear_below_a_coin_a_month_adds_up_to_the_book` | 0 coins booked, 100 written down |
| 3.1 | `test_order_that_buys_no_unit_is_a_cost_in_the_firm_books` | undrawn profit 500, should be 450 |
| 3.2 | `test_price_level_is_coins_per_unit_sold` | 2,525 against 99.01 |
| 3.3 | `test_bail_in_cut_of_firm_cash_is_a_loss_in_the_firm_books` | equity and undrawn sum to 1,000, cash is 900 |
| 3.4 | `test_wanted_staff_looks_past_a_first_worker_that_does_not_pay` | 0 staff, 5 pay |
| 3.5 | `test_occupational_founding_does_not_turn_a_system_capitalist` (co-operative, state) | 2,146 and 2,115 capitalist firm-months, no other firm |
| 3.6 | `test_firm_sizes_count_the_working_owner` | 117 of 139 firms have size 0 |
| 3.6 | `test_firm_measures_agree_on_which_heads_are_firms` | 33 sizes for 30 firms |
| 3.7 | `test_firm_switching_rate_follows_the_firm_cash_account` | rate 0 after the firm moved bank |
| 3.8 | `test_frontier_is_never_empty` | no candidate |
| 3.9 | `test_founding_a_books_firm_costs_its_owner_no_net_wealth` | 969 falls to 569 |
| 3.9 | `test_net_worth_stops_at_the_company_under_limited_liability` | 350, should be 500 |
| 3.9 | `test_net_worth_keeps_the_debt_of_a_closed_firm` | 500, should be 300 |
| 3.10 | `test_narrative_gap_sees_public_terms_that_do_not_add_up` | gap 0 with 1,000 coins of transfers added |

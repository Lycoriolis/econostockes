# Public finance: unemployment insurance, assistance, a public employer and purchases

Every measured number below comes from `results/public_finance.json`, written by `uv run python -m
experiments.public_finance --workers 8 --out results` at commit a40b71b, after the audit fixes of
977a0c6 and the fixes of an outside review (the note below; 1,000 agents, 10 nodes, 360 months with
the first 120 discarded, `size`; seeds 0 to 4, `seeds`; 21 arms of five seeds each, 105 runs,
`run_seconds`; wall time 1,650 s, `wall_time_s`). `results/` is git-ignored, so the command
regenerates the file; the runs are deterministic. The pooled rows are compared with plan B's
`results/survival_b.json`, which this run reads and does not write. Section 4's bank failure counts
were restated after `14-owner-credit.md`: the episode, zero-equity and credit-dead counts added
there are fields of `results/owner_credit.json`'s rung-0 rows, which equal this file's rows on every
field both hold. This file has no `credit` block, so `trace_public_finance` reads those counts from
`owner_credit.json`. `uv run python -m experiments.trace_public_finance` recomputes every number in
this document from the three JSON files, `owner_credit.json` among them. It first asserts that its
means and paired differences equal the JSON's `summary` and `steps`, and that the pooled rows equal
plan B's on the traced fields. Where a number is not a field of the JSON but is computed from its
fields, the text says "computed" and gives the method. A few numbers come from diagnostics made
while the code was written. They are marked "development diagnostic" and are not in this JSON.

**Re-run on 2026-12-09 after fixes 3.1 and 3.3 of the outside review.** An outside review of the
code found two errors in the model's books that every arm here reaches. Fix 3.1: step 1c booked only
the whole coins of each month's write-down, so wear under a coin a month never became a cost, and an
order that bought no unit was never one either; each head now carries its unbooked milli-coins from
month to month, and the coins of an order that buys no unit become the next month's wear. Fix 3.3
takes a bail-in cut of a books firm's cash out of its undrawn profit, which the owner could
otherwise still draw. Every arm here holds capital and keeps firm books. The command was run again
at commit a40b71b, after plan B's (`12-survival-b.md`), and the run of `14-owner-credit.md`, whose
rung-0 counts section 4 reads, was repeated on the same commit. Every number below and every
statement about the seed spread were derived again from the new JSON files; `uv run python -m
experiments.trace_public_finance` passes on them. The previous version of this document quoted the
run at commit 72f8c5b (wall time 2,251 s). Against that run (its figures are quoted only in this
note):

- Every arm moved. All eight checks are true, `pooled_matches_survival_b` included: the pooled rows
  equal plan B's new rows.
- The headline levels. In `founding_pf` employer survival at 1 / 5 / 10 years was 60.8 ± 9.7 /
  39.6 ± 8.7 / 29.3 ± 6.4% and is 63.5 ± 8.3 / 42.3 ± 8.1 / 32.5 ± 10%; in `learning_pf` it was
  51.8 ± 6.7 / 38.6 ± 5.9 / 32.5 ± 5.3% and is 49.7 ± 3.8 / 35.8 ± 3.3 / 29.5 ± 3.1%, each inside
  its previous spread. `founding_pf` had 112 ± 91 bank failures a run and has 108 ± 89; repeats were
  94.4 ± 2.0% of the `_pf` failures and are 94.7 ± 2.9%.
- **Findings:** results now outside their previous seed spread (the new mean more than one previous
  sd from the old one), none isolated. In `founding_pf` the hazard at age 1 fell from 5.72 ± 0.57%
  to 4.95 ± 0.68% a month (2.82 ± 0.28 times the target before, 2.44 ± 0.34 now, computed),
  labour-force unemployment from 17.8 ± 1.8% to 15.6 ± 1.3%, the share of entrants that ever hire
  from 3.89 ± 0.33% to 3.29 ± 1.1% (computed), the solo share from 89.0 ± 1.5% to 87.2 ± 1.2%, the
  treasury's share of money from 7.45 ± 0.20% to 7.12 ± 0.17% and the policy rate from 4.61 ± 0.30%
  to 3.89 ± 0.47% a year. In `learning_pf` the hazard at age 1 rose from 0.841 ± 0.20% to
  1.09 ± 0.23% a month and the exit rate from 0.476 ± 0.074% to 0.555 ± 0.057%; the solo share fell
  from 83.8 ± 0.71% to 80.7 ± 0.27%, heads from 45.0 ± 0.81% to 43.7 ± 0.60% of agents, and
  capitalist revenue from 42,211 ± 111 to 41,328 ± 311 coins a month. `books_pf` employer survival
  at a year fell from 52.6 ± 1.8% to 49.9 ± 2.2% and `types_pf`'s at ten years from 95.4 ± 1.8% to
  92.1 ± 3.9%; `types_pf` bank failures rose from 53.6 ± 6.2 to 63.4 ± 15 a run. At the first rung
  of `14-owner-credit.md` employer survival is lower than it was: `learning_pf_legal` 45.9 ± 3.8 /
  30.3 ± 3.6 / 24.0 ± 3.5% before and 40.5 ± 4.4 / 25.8 ± 4.5 / 18.6 ± 4.0% now, `founding_pf_legal`
  70.4 ± 9.0% at a year and 25.3 ± 4.7% at ten years before, 58.7 ± 13% and 18.8 ± 9.1% now. In the
  sweep with assistance at 0.2, employer survival fell from 67.6 ± 8.9% to 56.3 ± 12% at a year and
  from 47.6 ± 7.1% to 35.0 ± 11% at five, and labour-force unemployment rose from 16.0 ± 0.45% to
  18.7 ± 2.4%. The pooled columns are plan B's re-run, whose moves `12-survival-b.md` reports; among
  them `founding`'s labour-force unemployment, 43.0 ± 2.8% before and 39.3 ± 2.4% now, `books`' bank
  failures, 4.80 ± 5.1 and 18.2 ± 22 a run, and `founding`'s, none before and 8 in seed 0 now. The
  rest are moves of one to a few previous sds in hazards, solo shares, pool terms, public shares and
  the other sweep readings.
- Wording that changed with the spread. `books_pf` now lowers employer survival at a year beyond the
  spread (−0.849 ± 3.9 points before, −6.62 ± 4.2 now), and `types_pf` now raises it at five years
  beyond it (1.39 ± 1.5 before, 1.77 ± 1.1 now; section 5). `founding_pf`'s hazard at age 1 is no
  longer above pooled beyond the spread (0.981 ± 0.96 points before, −0.0662 ± 2.4 now). `books_pf`
  no longer falls short in any month (0.200 ± 0.45 shortfall months a run before). The seeds with
  every bank credit-dead for the whole window changed (section 4): `types_pf` has four instead of
  five (the fifth has 239 such months), `types_flat_pf` one instead of three, `books_pf` two instead
  of one, and `founding_pf`'s seed 3, which had 6 such months, now has 239. The first rung of
  `14-owner-credit.md` now lowers `learning_pf` employer survival beyond the spread at a year too
  (−5.96 ± 8.4 points before, −9.19 ± 7.4 now), and `founding_pf`'s beyond it at ten years
  (−4.06 ± 5.3 before, −13.7 ± 6.5 now). In the sweeps (section 9), 12 months of UI now raise UI's
  share of GDP inside the spread (0.362 ± 0.33 points before, 0.262 ± 0.26 now) and move the
  treasury's share inside it (−0.231 ± 0.19 before, 0.0716 ± 0.31 now), and now lower assistance's
  share (−0.0773 ± 0.12 before, −0.0825 ± 0.037 now) and raise shortfall months (0 ± 1.9 before,
  1.20 ± 1.1 now) beyond it. An assistance share of 0.4 now raises assistance spending beyond the
  spread (0.190 ± 0.23 before, 0.221 ± 0.053 now); employer survival at five years now rises with
  the share, both steps beyond the spread (7.98 ± 7.2 at 0.2 and 7.01 ± 17 at 0.4 before,
  −7.21 ± 5.8 and 5.68 ± 4.7 now), where before both shares sat above the middle one; and a share of
  0.2 now raises labour-force u beyond the spread (−1.81 ± 2.1 before, 3.10 ± 2.2 now). A release of
  1/60 now raises the treasury's share of money inside the spread (0.391 ± 0.23 before, 0.351 ± 0.51
  now). In the sweep table further steps of the public share, the treasury and shortfall months
  crossed the spread, both ways. At ten years plan B's `founding` now has a reading in all five
  seeds and `books` and `customers` in four (section 5). Several steps change sign inside their
  spread.
- The rows now also carry `mean_unit_price`, the coins paid per unit sold (finding 3.2 of the
  review), beside the price level `mean_price` that this document reads.

"a ± b" is the mean and sample standard deviation (ddof 1) over the five seeds, as stored in
`summary`; n is 5 unless a cell says otherwise. **Steps are paired by seed**: `<arm>_pf` against the
pooled `<arm>`, and each sweep against `founding_pf`. An arm and its baseline share the graph and
the generator keys of each seed. The per-seed difference is taken first, and its mean ± sd is given
(`steps`). A step **exceeds the seed spread** when its mean is larger than its sd. Explanations are
labelled **tested** (a run isolates the cause), **likely** or **consistent with** (not isolated).
**Mechanical** marks a result that follows from the model's rules. Shares, rates, survival and
hazards are in percent (the field × 100); money is in coins; pool terms are monthly means in coins.

## 1. Setup

**The question.** Plan B (`docs/results/12-survival-b.md`) tested new firms against an outside
option that held plan A's pooled welfare: the whole tax take paid in equal shares to everyone
without a job or a firm, 2.33 to 14.6 net wages per recipient. The design
(`docs/superpowers/specs/2026-12-04-welfare-design.md`) replaces it, behind one switch
(`PolicyConfig.public_finance`, off by default), with real institutions:

- **Unemployment insurance (UI).** 0.5 of the lost job's contracted gross wage for 6 months
  (`ui_replacement`, `ui_months`), after a layoff, a closure or a distress exit. Not after a
  quit, a job-to-job move, a founder's own quit, a co-op exit or death, and never to an owner of
  its own firm.
- **Means-tested assistance.** 0.3 of last month's mean net posted wage (`assist_share`), with
  no time limit, for an agent with no job, no firm and no UI whose money is below 3 months of the
  benefit (`assist_asset_test`).
- **A public employer** per node. Its payroll is `public_wage_share` 0.5 of the budget left after
  entitlements, spread by population. It pays the mean private posted wage of the last 12
  months, set each January, and hires through the same job search as firms.
- **Government purchases** of consumption goods with the rest of the budget, cleared like
  household spending.
- **The outside option** (plan B's Amendment 3) reads the agent's own entitlement: an owner
  deciding to close counts only the assistance it would get; a jobless founder counts its UI
  while months remain, else its assistance.

**The budget, with Amendment 1.** The spec set B as the mean monthly tax intake over the last 12
months. The final review found that this hoards: a trailing mean of a growing intake runs about
5.5 months behind, so a surplus builds every month and nothing spends it. Purchases refunded at
nodes without goods also stayed in the treasury. The user chose the fix (spec Amendment 1):

- **B = the trailing 12-month mean tax intake + max(treasury − reserve, 0) × `budget_release`**,
  with `budget_release` 1/36 a month, so a balance is spent down over about three years. 1/36 is
  the modeller's choice, loosely after a Swiss three-year correction horizon.
- Refunded purchases are carried into next month's purchases, as an unspent appropriation.
- Entitlements are paid first and are not capped by B; the payroll comes next and purchases take
  the rest. There is no borrowing.

The fix's effect on `books_pf` at full size, seeds 0 to 2 (development diagnostic, from
`.superpowers/sdd/2026-12-04-public-finance/final-fix-report.md`; months 120 to 359):

| seed | treasury ÷ money, mean (before → after) | treasury ÷ money, max | shortfall months | public share of jobs |
|---|---|---|---|---|
| 0 | 0.364 → 0.060 | 0.379 → 0.084 | 0 → 0 | 0.172 → 0.170 |
| 1 | 0.597 → 0.061 | 0.729 → 0.102 | 0 → 0 | 0.166 → 0.183 |
| 2 | 0.275 → 0.058 | 0.293 → 0.073 | 0 → 0 | 0.165 → 0.175 |

Before the fix the treasury held 28 to 60% of all money for the whole run; after it, about 6%.
That table's "treasury ÷ B" column is left out here, because the two sides divide by different
budgets (below).

**A Markov-switching budget was considered and rejected**
(`docs/reports/Government budget rule for the ABM.md`). The published regime-switching fiscal rules
switch the tax response to government debt, which this model does not have; their regimes are
exogenous labels, not causes; and no macro ABM found uses one. The hoarding had a deterministic
cause, a missing feedback from the stock, so the fix is a feedback rule.

**Details of the budget that shape the reading:**

- **The first-year budget comes from few months.** B is the mean over the months available, 0 at
  month 0, so at month 1 it is a single month's intake. That drove a large month-1 public hiring
  and later layoffs (final review, development diagnostic). The window opens at month 120, long
  after.
- **The release at 6c counts last month's purchase set-aside**, which is still in the treasury
  until step 9 spends it. So the payroll target read at 6c is up to 1/36 of that set-aside higher
  than the budget at step 16. At step 16 the carried refunds are also in the release base, about
  1/36 of them counted twice, and capped by the treasury.
- **`treasury_over_budget`'s denominator includes the release.** It is the treasury at month end
  over B as defined above, so it is not comparable with runs before Amendment 1.

**Rulings that shape the reading** (`progress.md`):

- **UI is taxed as income like a wage; assistance is not** (N2). This follows US practice; OECD
  net replacement figures are after tax.
- **UI is large because of plan B's layoff churn** (N1). The 6c layoffs of plan B are about 13% of
  employment a month, against a real US layoff rate near 1 to 1.5% (preflight estimate,
  development diagnostic). Every such layoff is UI-eligible. This is a genuine result, not tuned.
- **No waiting week** (N24): a worker fired by F1 mid-month gets its final pay and, at step 16, UI
  for the same month.
- **Full take-up**: every eligible agent is paid.
- **The heir keeps the public employer** (S1). The manager is a head, so it never searches or
  founds; there is no succession. The death rate is 0 in these arms, so no heir appears.
- **The manager is a public employee** paid the public wage, and is kept even when unpaid.

**The arms** (`arms`, `baselines`, `policy`). Each plan B arm runs twice: pooled (`<arm>`, the
switch off, plan B's row) and with public finance (`<arm>_pf`). The sweeps run on `founding_pf`:

| arm | what it changes | baseline |
|---|---|---|
| `<arm>` (8 arms: `books` … `founding`) | plan B's arm, switch off | – |
| `<arm>_pf` | + public finance at the spec values | `<arm>` |
| `founding_pf_ui_months_12` | UI for 12 months | `founding_pf` |
| `founding_pf_assist_share_0.2`, `_0.4` | assistance 0.2 / 0.4 of the net wage | `founding_pf` |
| `founding_pf_release_12`, `_60` | `budget_release` 1/12 / 1/60 | `founding_pf` |

**Measures.** Plan B's measures (section 1 of `12-survival-b.md`), with public employees counted
as employed in labour-force u. The public-finance measures (`public_shares`) are means over the
window's months:

- UI, assistance, public wages and purchases as shares of **GDP** = final spending at markets
  with goods (the government's included) + public wages (non-market output at cost). Transfers
  are not part of GDP (preflight S8).
- The public employment share is public employees (managers included) over all employees.
- The realised replacement rate is UI paid over the recipients' lost gross wages (gross), and UI
  net of its tax over those wages net of tax (net).

**Measures that need a caveat:**

- **`owner_sacrifice` under public finance is an upper bound.** It counts the assistance per
  recipient as the owner's b without applying the owner's asset test, so b is the most it could
  get.
- **The asset test reads gross money**, not money net of household debt (N10).
- **Dormant heads get no assistance** (N12). Under the pooled payout they got welfare; under the
  switch they have a firm, so they get nothing. This is part of the `books_pf` and
  `learning_no_owner_pf` steps.
- **A public employee who leaves mid-month is not paid that month** by the public employer
  (N22), and a short public wage does not set arrears.

**Checks.** All eight `checks` are true:

- the money identity and every bank's books, exact every month of every run (`identity_exact`,
  `bank_books_exact`);
- the capital identity and firm cash (`capital_identity_exact`, `firm_cash_exact`);
- the profit pool with its government term (`pool_exact`);
- no agent money or firm cash below 0 (`nonnegative`), and the treasury never below 0 at a month
  end (`treasury_nonnegative`; the lowest month-end treasury over all 105 runs is 0);
- **`pooled_matches_survival_b`**: every pooled row, rerun with this code and the switch off,
  equals plan B's row of the same arm and seed field by field, in all 8 arms and 5 seeds. That is
  the end-to-end bit-identity of the switch off at full size, which the Task 6 review deferred to
  this run.

The spec's narrative form of the pool, non-owners' saving out of their whole income
(`public_shares.narrative_saving`, `narrative_public_net`), is the pool identity rewritten: the
public terms stand on both sides, so it is exact in every month in which the pool is (`pool_exact`,
every month of every run), and it is not a check of its own. Two of its public terms, transfers
and non-owners' taxes, are checked against independent record totals in
`tests/test_public_purchases.py`. (The run reported a `narrative_gap` until the outside review of
2026-12-09 showed it could not see the public terms; it is no longer reported.)

## Results at a glance

| measure | target | `founding` | `founding_pf` | step | `learning_pf` |
|---|---|---|---|---|---|
| employer firms 12 m % | 79.6 | 22.0 ± 6.9 | 63.5 ± 8.3 | 41.5 ± 14 | 49.7 ± 3.8 |
| employer firms 60 m % | 50.6 | 7.05 ± 2.6 | 42.3 ± 8.1 | 35.2 ± 9.9 | 35.8 ± 3.3 |
| employer firms 120 m % | 34.7 | 4.93 ± 2.1 | 32.5 ± 10 | 27.5 ± 12 | 29.5 ± 3.1 |
| survival 12 m, all firms % | – | 5.61 ± 1.6 | 14.3 ± 2.9 | 8.70 ± 3.4 | 49.6 ± 3.8 |
| hazard at age 1 %/month | 2.03 | 5.02 ± 2.0 | 4.95 ± 0.68 | −0.0662 ± 2.4 | 1.09 ± 0.23 |
| exit rate %/month | 0.6–0.9 | 22.5 ± 3.6 | 5.49 ± 1.4 | −17.0 ± 3.5 | 0.555 ± 0.057 |
| heads ÷ (heads + workers) % (computed) | 10–15 | 26.0 ± 2.5 | 36.9 ± 3.8 | – | 45.5 ± 0.64 |
| solo share of firms % | ≈80 | 79.4 ± 2.0 | 87.2 ± 1.2 | 7.77 ± 2.7 | 80.7 ± 0.27 |
| labour-force u % | – | 39.3 ± 2.4 | 15.6 ± 1.3 | −23.7 ± 3.3 | 6.82 ± 0.22 |
| UI % of GDP | 0.5–1 | – | 1.72 ± 0.24 | – | 1.37 ± 0.054 |
| assistance % of GDP | ≈1 | – | 0.436 ± 0.020 | – | 0.0202 ± 0.0019 |
| public employment % of jobs | 15–20 | – | 34.1 ± 0.38 | – | 30.9 ± 0.27 |
| replacement, gross / net % | 40–50 / 55–65 | – | 49.3 / 50.4 | – | 49.4 / 50.3 |
| treasury % of money | – | – | 7.12 ± 0.17 | – | 6.32 ± 0.062 |

Fields: `survival_employer_firms_*`, `survival_12m`, `hazard_age.12_24`, `exit_rate`,
`heads_share`, `worker_share`, `solo_share`, `labour_force_u`, `public_shares.*`. Heads ÷ (heads +
workers) is computed per seed, as in plan B.

**Public finance moves employer-firm survival most of the way to the targets in `founding` and
`learning`, and most public-finance shares miss their references.**

- In `founding_pf`, 63.5 / 42.3 / 32.5% of new employer firms are alive at 1 / 5 / 10 years, against
  79.6 / 50.6 / 34.7%: below each target, and 41.5 / 35.2 / 27.5 points above the pooled arm, all
  beyond the spread.
- In `learning_pf` employer survival rises by 47.5 ± 3.7 points at a year, to 49.7%, and to 29.5% at
  ten years.
- UI is 1 to 4% of GDP against 0.5 to 1% (closest in `types_pf`, 1.05%); assistance is at most 0.44%
  against about 1%; public employment is 17.5 to 36.7% of jobs against 15 to 20% (inside only in
  `books_pf` and `learning_no_owner_pf`). The gross replacement rate is inside the US range; the net
  rate is below the OECD's.
- The arms without a voluntary exit (`books_owner`, `types`, `types_flat`) keep plan B's near-total
  survival: their exit does not read the outside option (**mechanical**).
- Bank failures rise sharply in six of the eight arms (section 4), but most are the same banks
  counted again: 0 to 13.4 failure episodes a run, and four arms ran with banks at zero equity and
  almost no credit for most of the window. A diagnosis and the ladder of `14-owner-credit.md` are
  **consistent with** repeat counts of dead banks; the cause is not isolated.

## 2. Benefits

| measure | target | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|---|
| UI % of GDP | 0.5–1 | 4.14 ± 0.31 | 1.65 ± 0.11 | 1.05 ± 0.049 | 1.32 ± 0.057 | 1.37 ± 0.054 | 3.60 ± 0.15 | 2.16 ± 0.12 | 1.72 ± 0.24 |
| assistance % of GDP | ≈1 | 0.156 ± 0.024 | 0.00365 ± 0.00055 | 0.00245 ± 0.00060 | 0.00183 ± 0.00062 | 0.0202 ± 0.0019 | 0.0816 ± 0.0048 | 0.301 ± 0.039 | 0.436 ± 0.020 |
| replacement gross % | 40–50 | 49.4 ± 0.030 | 49.3 ± 0.028 | 49.4 ± 0.025 | 49.2 ± 0.057 | 49.4 ± 0.030 | 49.3 ± 0.048 | 49.1 ± 0.058 | 49.3 ± 0.045 |
| replacement net % | 55–65 | 50.3 ± 0.47 | 49.4 ± 0.092 | 49.5 ± 0.037 | 49.0 ± 0.11 | 50.3 ± 0.091 | 50.0 ± 0.097 | 50.3 ± 0.048 | 50.4 ± 0.074 |
| UI per recipient, net | – | 16.0 ± 0.79 | 12.5 ± 0.18 | 14.6 ± 0.15 | 12.3 ± 0.047 | 13.7 ± 0.14 | 13.2 ± 0.15 | 10.1 ± 0.32 | 12.4 ± 0.62 |
| assistance per recipient | – | 8.73 ± 0.42 | 6.95 ± 0.12 | 8.00 ± 0 | 6.90 ± 0.13 | 7.33 ± 0.22 | 7.12 ± 0.14 | 5.65 ± 0.15 | 6.10 ± 0.27 |
| net mean posted wage | – | 30.7 ± 1.5 | 24.1 ± 0.31 | 28.5 ± 0.27 | 23.8 ± 0.11 | 26.4 ± 0.34 | 25.9 ± 0.26 | 20.1 ± 0.49 | 21.8 ± 1.0 |
| UI ÷ net wage | – | 0.520 | 0.520 | 0.511 | 0.516 | 0.518 | 0.512 | 0.504 | 0.567 ± 0.0089 |
| assistance ÷ net wage | – | 0.284 | 0.289 | 0.281 | 0.289 | 0.277 | 0.275 | 0.282 | 0.280 ± 0.0028 |
| pooled welfare ÷ net wage (switch off) | – | 2.37 | 13.3 | 14.0 | 14.6 | 4.74 | 3.60 | 3.09 | 2.33 ± 0.34 |

Fields: `public_shares.ui_gdp`, `assistance_gdp`, `replacement_gross`, `replacement_net`;
`welfare_vs_wage.ui_per_recipient` (net of UI's tax), `assistance_per_recipient`, `mean_net_wage`,
`ui_ratio`, `assistance_ratio`; the last row is the pooled arms' `welfare_vs_wage.ratio`. The sds of
the two `_pf` ratios are at most 0.012 except where shown; those of the pooled ratio are 0.076 to
0.61.

**The benefit per recipient falls from 2 to 15 net wages to about half a net wage (UI) and
about 0.28 (assistance).** That is the design's purpose; the levels are built in
(`ui_replacement`, `assist_share`).

**UI is 1.05 to 4.14% of GDP, above 0.5–1% in every arm; `types_pf` is closest (1.05 ± 0.049).**

- **Consistent with** plan B's layoff churn (ruling N1): UI is paid on every 6c layoff, and those
  are about 13% of employment a month against about 1 to 1.5% in the US (preflight estimate). The
  JSON has no layoff count, so this is not isolated.
- It is highest where employees are many and firms churn: `books_pf` 4.14% and
  `learning_no_owner_pf` 3.60%. It is lowest where most agents head a solo firm that never lays off
  (`types_pf`, heads 55.2% of agents).
- In `founding_pf` it is 1.75, 1.38, 1.63, 2.04 and 1.81% by seed: seed 3 is the highest, and has
  the lowest employer survival of the five (section 5).
- This is genuine, not tuned.

**Assistance is far below 1% of GDP: 0.0018 to 0.44%.**

- In the arms where most agents head a firm (`books_owner_pf`, `types_pf`, `types_flat_pf`) it is
  0.002 to 0.004%: almost no one is jobless without UI and below the asset test.
- It is largest in `founding_pf` (0.436 ± 0.020%) and `customers_pf` (0.301%), where labour-force u
  is highest.
- **Consistent with** the asset test: 3 months of a benefit of 0.3 net wages is about one net wage,
  and the test reads gross money (N10). It is also consistent with UI covering the first 6 months of
  most spells. Neither is isolated. The `assist_share` sweeps (section 9) move it in the rule's
  direction, by −0.151 ± 0.049 and +0.221 ± 0.053 points, both beyond the spread, against 0.145
  either way if spending moved in proportion to the level.

**The realised replacement rate is 49.1 to 49.4% gross and 49.0 to 50.4% net.**

- **Gross**: at the top of the US 40–50% range. It is built in at 0.5; floors to whole coins and
  rare pro-rata months bring it just below (**mechanical**).
- **Net**: below the OECD's 55–65% at the start of a spell. UI is taxed like a wage (ruling N2), so
  the net rate is near the gross rate. Untaxed, it would have been about 0.71 of the net wage
  (preflight N2, from τ = 0.3). This follows from the ruling, not from behaviour.
- The ratio of UI per recipient to the net mean posted wage, 0.50 to 0.57, is a different measure:
  it divides by the economy's mean posted wage, not the recipients' own lost wages.

## 3. The public employer

| measure | target | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|---|
| public employment % of jobs | 15–20 | 17.5 ± 0.24 | 30.5 ± 0.98 | 36.7 ± 0.95 | 35.2 ± 0.62 | 30.9 ± 0.27 | 19.6 ± 0.13 | 29.1 ± 1.2 | 34.1 ± 0.38 |
| public wages % of GDP | – | 13.5 ± 0.21 | 11.1 ± 0.49 | 12.8 ± 0.11 | 11.4 ± 0.32 | 12.9 ± 0.11 | 13.3 ± 0.044 | 14.0 ± 0.13 | 13.1 ± 0.10 |
| public vacancies a month | – | 2.05 ± 1.9 | 21.4 ± 6.9 | 2.59 ± 0.78 | 18.8 ± 4.0 | 1.34 ± 1.1 | 0.561 ± 0.070 | 0.740 ± 0.14 | 3.82 ± 0.77 |
| public hires a month | – | 1.70 ± 0.31 | 3.18 ± 0.21 | 1.65 ± 0.22 | 2.74 ± 0.33 | 1.15 ± 0.33 | 1.09 ± 0.20 | 1.15 ± 0.16 | 3.87 ± 0.81 |
| workers % of agents | – | 73.3 ± 1.5 | 48.1 ± 2.7 | 42.2 ± 1.5 | 43.4 ± 1.1 | 52.4 ± 0.63 | 81.1 ± 0.42 | 76.1 ± 1.9 | 56.4 ± 2.8 |

Fields: `public_shares.public_employment_share`, `public_wages_gdp`, `public_vacancies`,
`public_hires`; `worker_share`.

**Public employment is inside 15–20% of jobs only in the two arms with no working owner, `books_pf`
(17.5%) and `learning_no_owner_pf` (19.6%). Elsewhere it is 29 to 37%.**

- Public wages take a similar share of GDP in every arm, 11.1 to 14.0%. Employees (`worker_share`,
  public employees included) are 73 to 81% of agents in the two arms inside the range, and 42.2 to
  56.4% in `books_owner_pf`, `types_pf`, `types_flat_pf`, `learning_pf` and `founding_pf`, where 33
  to 55% of agents head their own firm. For those five the high share is **consistent with** a
  public payroll set by the budget against a small private workforce. `customers_pf` does not fit
  that reading: employees are 76.1% of agents and the public share is still 29.1%. Not isolated.
- The payroll's share is built in (`public_wage_share` 0.5 of the budget left after entitlements);
  the share of jobs that results is genuine.

**The public wage** is the mean private posted wage over the last 12 months, set each January
(built in). The JSON does not record its level, only the public wage bill (above).

**Vacancies and the freeze.** Public vacancies outnumber public hires in five of the eight arms,
most in `books_owner_pf` (21.4 vacancies a month against 3.18 hires) and `types_flat_pf` (18.8
against 2.74). Few agents in those two arms are jobless (searching unemployment 4.35% and 3.51% of
agents), so vacancies stay open. In `learning_no_owner_pf`, `customers_pf` and `founding_pf` hires
are the larger number (1.09 against 0.561, 1.15 against 0.740, 3.87 against 3.82), with searching
unemployment at 10.5 to 13.9% of agents. Vacancies are counted once, when they are posted at 6c, and
hires through the whole month, so a post vacated after 6c can be filled the same month: **consistent
with** hires above the count, not measured. Above target the employer freezes hiring and shrinks
only by attrition (on-the-job moves, occupational quits; deaths are 0), so the freeze is slow (N8).
The JSON has no monthly paths, so how long the public staff stays above target is not measured.

## 4. Purchases, the budget and the treasury

| measure | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|
| purchases % of GDP | 13.8 ± 0.27 | 14.6 ± 0.55 | 13.4 ± 0.097 | 14.6 ± 0.29 | 13.1 ± 0.12 | 12.7 ± 0.033 | 12.8 ± 0.097 | 13.1 ± 0.22 |
| public wages + purchases % of GDP (computed) | 27.3 ± 0.12 | 25.7 ± 0.12 | 26.2 ± 0.042 | 26.0 ± 0.047 | 26.0 ± 0.087 | 26.0 ± 0.055 | 26.7 ± 0.20 | 26.2 ± 0.16 |
| purchases refunded % of paid | 2.29 ± 5.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| treasury % of money, mean | 5.92 ± 0.14 | 6.65 ± 0.21 | 6.62 ± 0.075 | 6.57 ± 0.12 | 6.32 ± 0.062 | 5.79 ± 0.081 | 7.17 ± 0.26 | 7.12 ± 0.17 |
| treasury % of money, max | 8.14 ± 1.0 | 8.99 ± 0.59 | 8.19 ± 0.36 | 8.45 ± 0.31 | 8.36 ± 0.14 | 8.55 ± 0.25 | 12.4 ± 1.2 | 11.6 ± 0.55 |
| treasury ÷ budget (months) | 0.464 ± 0.028 | 0.550 ± 0.018 | 0.503 ± 0.0044 | 0.538 ± 0.011 | 0.495 ± 0.0075 | 0.460 ± 0.0077 | 0.552 ± 0.019 | 0.552 ± 0.020 |
| shortfall months a run (of 240) | 0 | 0 | 0 | 0 | 0 | 0.200 ± 0.45 | 0.800 ± 0.84 | 0.200 ± 0.45 |
| bank failures a run | 106 ± 85 | 54.0 ± 20 | 63.4 ± 15 | 94.8 ± 11 | 54.8 ± 15 | 0 ± 0 | 0 ± 0 | 108 ± 89 |
| bank failures, pooled arm | 18.2 ± 22 | 9.40 ± 7.8 | 7.20 ± 4.3 | 16.2 ± 5.9 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 1.60 ± 3.6 |
| failure episodes (rung 0 of `14-owner-credit.md`) | 13.4 ± 13 | 9.60 ± 3.6 | 0.200 ± 0.45 | 2.00 ± 1.9 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0.200 ± 0.45 |
| failure episodes, pooled arm | 4.80 ± 4.0 | 4.00 ± 1.9 | 0 ± 0 | 7.40 ± 2.2 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0.600 ± 1.3 |
| zero-equity bank-months (of 1,200) | 815 ± 370 | 944 ± 172 | 1,200 ± 0.45 | 1,176 ± 45 | 1,200 ± 0 | 0 ± 0 | 0 ± 0 | 1,200 ± 0.45 |
| credit-dead months (of 240) | 121 ± 118 | 105 ± 85 | 240 ± 0.45 | 217 ± 45 | 240 ± 0 | 0 ± 0 | 0 ± 0 | 240 ± 0.45 |

Fields: `public_shares.purchases_gdp`, `public_wages_gdp`, `purchases_refund_share`,
`treasury_share_of_money`, `treasury_share_of_money_max`, `treasury_over_budget`,
`shortfall_months`; `bank_failures`. The last four rows are `credit.failure_episodes`,
`zero_equity_bank_months` and `credit_dead_months` of `owner_credit.json`'s rung-0 rows (the
`_pf` arms, and the pooled arm for the second); they are not fields of this file.

**Government consumption, public wages plus purchases, is 25.7 to 27.3% of GDP**, against the 18–20%
of real government consumption the spec cites (about half of it wages). Purchases are 12.7 to 14.6%
of GDP and public wages 11.1 to 14.0%. **Consistent with** the budget spending the whole tax take,
with plan A's tax rates, and with entitlements small next to it. Nothing caps the level; it is
reported, not tuned.

**The treasury holds 5.8 to 7.2% of all money**, and at most 8.1 to 12.4% in any month. That is
about half a month of the budget (0.46 to 0.55). The buffer's size follows from growth and the
release rate (built in: `budget_release` 1/36), with no target. The before/after table in section 1
shows what the rule removed.

**Shortfalls are rare.** In five arms no month falls short. In `learning_no_owner_pf`,
`customers_pf` and `founding_pf` the treasury cannot cover entitlements and the payroll in 0.2 to
0.8 months of 240 on average; both are then paid pro rata. The lowest month-end treasury over all
months of all runs, the discarded months included, is 0 (`min_treasury`), never below
(`treasury_nonnegative`).

**Refunds are rare.** Only `books_pf` refunds purchases at nodes without goods (2.29 ± 5.1% of
purchases paid); refunds are carried into next month's purchases (Amendment 1).

**Bank failures rise sharply under public finance, but most of the rise is the same banks
counted again.** Restated after `14-owner-credit.md`; this section first read "not isolated".

- In five arms failures rise by 44.6 to 88.0 a run in the window (`books_pf` 88.0 ± 66,
  `books_owner_pf` 44.6 ± 23, `types_pf` 56.2 ± 14, `types_flat_pf` 78.6 ± 17, `learning_pf`
  54.8 ± 15), all beyond the spread.
- `founding_pf` has 187, 70, 57, 10 and 217 failures by seed (108 ± 89), against 8 in pooled seed 0
  and none in the other pooled seeds (step 107 ± 87, beyond the spread), and failure episodes only
  in seed 3 (1; 0.200 ± 0.45).
- `learning_no_owner_pf` and `customers_pf` have none, as do their pooled arms.
- **As episodes** (a failure that opens an episode: one of a bank not already failed since its
  equity was last above 0) the `_pf` arms have 0 to 13.4 a run (last rows of the table): 13.4 ± 13
  in `books_pf` and 9.60 ± 3.6 in `books_owner_pf`, and 0 to 2.00 in the rest. The rest of the
  failures are repeats, of banks that had already failed and had not been above zero equity since:
  94.7 ± 2.9% of all `_pf` failures (computed in `14-owner-credit.md`, which measures the repeats).
  The diagnosis there names the deposit-guarantee premium as the trigger; that is not measured here.
- **Four `_pf` arms ran with credit-dead banks.** In `learning_pf` every bank was at zero equity in
  all 240 months of all five seeds (mean loans 0.0242 coins); in `types_pf` and `founding_pf` in
  four of five seeds and in 239 months of the fifth (1.04 and 0.258 coins); in `types_flat_pf` in
  one of five, and in 217 ± 45 of the 240 months on average (59.8 coins). `books_pf` had two such
  seeds. **Results of these arms in this document, survival included, were measured mostly without
  bank credit (see above).** With the first rung of `14-owner-credit.md` (banks lend again)
  `learning_pf` employer survival at 1 / 5 / 10 years goes from 49.7 / 35.8 / 29.5% to 40.5 / 25.8 /
  18.6%, and `founding_pf` from 63.5 / 42.3 / 32.5% to 58.7 / 32.9 / 18.8% (the `_legal` arms).
  `learning_pf` falls beyond the seed spread at every horizon (−9.19 ± 7.4, −9.99 ± 7.4 and
  −10.9 ± 6.4 points); `founding_pf` falls inside it at 1 and 5 years (−4.80 ± 15 and −9.36 ± 11)
  and beyond it at 10 (−13.7 ± 6.5).
- **Cause.** A diagnosis found three rules that no real economy has: a firm head defaults on its
  household loan while its own firm holds the cash, a head borrows on a wage it no longer earns, and
  a bailed-in bank is left at exactly zero equity for good (spec
  `docs/superpowers/specs/2026-12-05-owner-credit-design.md`, section Why). The diagnosis is a
  development diagnostic, not in any JSON. The ladder of `14-owner-credit.md` is **consistent with**
  it: the first rung (legal form and the closure guarantee together) removes the failures, episodes
  and zero-equity months in all 16 bases. The first rung bundles two switches, and the third
  replacement (the recapitalising bail-in) is not exercised, because no bank fails from the first
  rung on. The cause is not isolated.

## 5. Firm survival, pooled against public finance

**Employer firms at 1 / 5 / 10 years** (target 79.6 / 50.6 / 34.7%):

| arm | pooled | public finance | step 12 m | step 60 m |
|---|---|---|---|---|
| `books` | 56.5 / 3.63 / 0.252 (n = 4) | 49.9 ± 2.2 / 5.90 ± 1.5 / 0.183 ± 0.16 (n = 3) | −6.62 ± 4.2 | 2.27 ± 1.5 |
| `books_owner` | 98.4 / 96.7 / 90.9 | 99.3 ± 1.1 / 97.1 ± 1.8 / 89.3 ± 2.5 | 0.893 ± 1.6 | 0.402 ± 2.5 |
| `types` | 98.7 / 95.7 / 93.8 | 99.6 ± 0.82 / 97.4 ± 1.9 / 92.1 ± 3.9 | 0.890 ± 1.4 | 1.77 ± 1.1 |
| `types_flat` | 99.0 / 97.8 / 94.1 | 99.4 ± 0.43 / 98.2 ± 1.4 / 93.6 ± 3.1 | 0.340 ± 0.36 | 0.400 ± 1.7 |
| `learning` | 2.19 / 0.792 / 0.498 | 49.7 ± 3.8 / 35.8 ± 3.3 / 29.5 ± 3.1 | 47.5 ± 3.7 | 35.0 ± 3.3 |
| `learning_no_owner` | 2.77 / 0.532 / 0.177 | 5.31 ± 0.32 / 1.34 ± 0.064 / 0.592 ± 0.062 | 2.53 ± 0.43 | 0.807 ± 0.088 |
| `customers` | 0.0621 / 0.0186 / 0.0174 (n = 4) | 1.30 ± 0.36 / 0.266 ± 0.040 / 0.126 ± 0.044 (n = 4) | 1.23 ± 0.37 | 0.247 ± 0.040 |
| `founding` | 22.0 / 7.05 / 4.93 | 63.5 ± 8.3 / 42.3 ± 8.1 / 32.5 ± 10 | 41.5 ± 14 | 35.2 ± 9.9 |

Fields: `survival_employer_firms_12m`, `_60m`, `_120m` (pooled sds in `12-survival-b.md`). In every
arm but `founding` every entrant hires (`employer_firms` equals `entrants`), so the employer reading
is within 0.2 points of the all-firm reading; the two differ because the employer spell starts at
the first month with an employee, not at founding.

**Where the exit reads the outside option, public finance raises survival by tens of points; where
it does not, survival moves by a few points at most.**

- **`learning`**: survival at a year rises from 2.19% to 49.7%, the largest step of any arm, and at
  ten years to 29.5%, below the 34.7% target. The first-year hazard falls from 67.9% to 6.84% a
  month, and the median life from 1 month to 13.0 ± 5.7.
- **`founding`**: employer survival reaches 63.5 / 42.3 / 32.5%, below each target. Per seed at a
  year: 69.6, 66.8, 62.2, 49.5, 69.1. Seed 3 is the low one at every horizon (17.2% at ten years
  against 29.6 to 45.9% for the others), with the highest UI share of GDP (2.04%).
- **`books_owner`, `types`, `types_flat`**: every step is inside the spread but one, `types` at five
  years (1.77 ± 1.1 points, to 97.4%). Their exit is layer 2's trailing loss test, which does not
  read the outside option (**mechanical**).
- **`books`**: survival at a year falls by 6.62 ± 4.2 points, beyond the spread; at five years it
  rises by 2.27 ± 1.5 points, also beyond it, but from 3.63%. Its exit does not read the outside
  option either.
- **`learning_no_owner`, `customers`**: survival rises beyond the spread but stays near zero (5.31%
  and 1.30% at a year).

**Tested and not tested.** Each `_pf` arm differs from its pooled arm only by the switch, so the
switch as a whole is **tested**. The switch changes the outside option, adds demand (purchases) and
adds an employer at once; which of these moves survival is not isolated. That the outside option is
the main channel is **consistent with** the pattern: survival moves by tens of points only in arms
whose exit reads it, and the benefit an owner or founder counts falls from 2 to 15 net wages to
about 0.28 (assistance) or 0.5 (UI).

**All-firm survival in `founding_pf` is far lower than the employer reading.** 14.3 ± 2.9% of all
new firms are alive at a year (step 8.70 ± 3.4). Only 3.29 ± 1.1% of entrants ever hire, against
9.72 ± 2.0% pooled (computed, `employer_firms` ÷ `entrants`). So the employer reading follows a
small, selected group: the solo founders who close within months are outside it, as in the BLS
benchmark.

**Hazard by age and by size:**

| measure | target | `founding` | `founding_pf` | `learning` | `learning_pf` | `customers_pf` |
|---|---|---|---|---|---|---|
| hazard 0–12 m %/month | – | 41.9 ± 4.5 | 18.5 ± 1.9 | 67.9 ± 2.7 | 6.84 ± 0.79 | 61.0 ± 5.5 |
| hazard 12–24 m (age 1) | 2.03 | 5.02 ± 2.0 | 4.95 ± 0.68 | 3.69 ± 0.43 | 1.09 ± 0.23 | 5.42 ± 1.1 |
| hazard 24–60 m | falling | 2.32 ± 1.4 | 2.72 ± 0.29 | 1.75 ± 0.32 | 0.603 ± 0.081 | 2.67 ± 0.61 |
| hazard 60–120 m | falling | 0.856 ± 0.15 | 1.17 ± 0.27 | 0.899 ± 0.19 | 0.347 ± 0.060 | 1.45 ± 0.48 |
| hazard 120–240 m | 0.43 at 21–25 yrs | 0.585 ± 0.28 | 0.578 ± 0.075 | 0.824 ± 0.24 | 0.176 ± 0.026 | 0.716 ± 0.16 |
| hazard, 0 employees | falls with size | 25.9 ± 4.4 | 6.14 ± 1.7 | 34.3 ± 4.5 | 0.387 ± 0.047 | 18.9 ± 1.3 |
| hazard, 1–4 employees | | 16.8 ± 3.3 | 1.53 ± 0.86 | 72.4 ± 2.1 | 1.66 ± 0.25 | 69.1 ± 2.5 |
| hazard, 5+ employees | | 2.30 ± 0.56 | 0.781 ± 0.22 | 2.38 ± 0.30 | 0.473 ± 0.031 | 0.577 ± 0.26 |
| exit rate %/month | 0.6–0.9 | 22.5 ± 3.6 | 5.49 ± 1.4 | 33.8 ± 1.9 | 0.555 ± 0.057 | 33.5 ± 1.2 |

Fields: `hazard_age.*`, `hazard_size_b.*`, `exit_rate`.

- **The hazard falls with age in every arm with learning.** In `founding_pf` it goes 18.5 → 4.95 →
  2.72 → 1.17 → 0.578% a month. At age 1 it is 0.0662 ± 2.4 points below pooled, inside the spread,
  and 2.44 ± 0.34 times the target (computed). The fall in the first year is what moves survival.
- **`learning_pf` is below the target at age 1**: 1.09%, 0.539 ± 0.11 times 2.03% (computed). Its
  exit rate, 0.555% a month, is the only one near the BDS 0.6–0.9% (below it).
- **By size**, `founding_pf`'s hazard falls 6.14 → 1.53 → 0.781%, the expected order.
  `learning_pf`'s is highest at 1–4 employees (1.66%), as in pooled `learning`.
- The exit rate in `founding_pf`, 5.49% a month, is still six times the BDS range.

## 6. Heads, the solo share and unemployment

| measure | target | `books_pf` | `books_owner_pf` | `types_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|
| firm heads % of agents | – | 17.6 ± 1.1 | 47.6 ± 3.0 | 55.2 ± 1.6 | 43.7 ± 0.60 | 7.51 ± 0.15 | 9.94 ± 0.89 | 33.0 ± 3.8 |
| step against pooled | – | −5.43 ± 2.0 | −9.89 ± 3.5 | −7.62 ± 2.9 | 34.0 ± 0.55 | −0.996 ± 0.28 | −2.99 ± 1.1 | 15.4 ± 4.3 |
| heads ÷ (heads + workers) % (computed) | 10–15 | 19.4 ± 1.3 | 49.7 ± 2.9 | 56.7 ± 1.6 | 45.5 ± 0.64 | 8.47 ± 0.19 | 11.6 ± 1.2 | 36.9 ± 3.8 |
| solo share % | ≈80 | 0 | 61.6 ± 3.4 | 87.7 ± 1.1 | 80.7 ± 0.27 | 0 | 36.9 ± 5.0 | 87.2 ± 1.2 |
| labour-force u % | – | 11.1 ± 0.76 | 8.27 ± 0.18 | 5.77 ± 0.16 | 6.82 ± 0.22 | 12.3 ± 0.35 | 15.5 ± 1.4 | 15.6 ± 1.3 |
| step against pooled | – | −3.96 ± 0.55 | −2.09 ± 0.56 | −3.68 ± 0.32 | −7.38 ± 1.0 | −4.76 ± 1.2 | −14.3 ± 2.4 | −23.7 ± 3.3 |
| occupational foundings a month | – | 0 | 0 | 0 | 0 | 0 | 0 | 17.1 ± 2.9 |

Fields: `heads_share`, `worker_share`, `solo_share`, `labour_force_u`,
`occupational_foundings.per_month`. `types_flat_pf`: heads 53.1 ± 1.2%, solo 72.2 ± 1.0%,
labour-force u 7.47 ± 0.24%.

**Labour-force unemployment falls in every arm**, beyond the spread, by 2.1 to 23.7 points. In
`founding_pf` it is 15.6 ± 1.3%, from 39.3%. Public employees count as employed. **Consistent with**
two causes, not separated: public jobs absorb seekers, and a jobless agent's outside option no
longer rises with u (in plan B, with welfare above the wage, it did).

**Heads rise where survival rises, and the self-employment benchmark is missed by more.**

- In `learning_pf` heads rise by 34.0 ± 0.55 points, to 43.7% of agents; the solo share goes from
  2.01% to 80.7%. New firms survive, and most keep no employee.
- In `founding_pf` heads are 36.9 ± 3.8% of the employed (computed), against 26.0% pooled and a
  self-employment rate of 10–15%. Founding falls, from 39.4 to 17.1 a month, but founders stay.
- The solo share in `founding_pf`, 87.2%, is above the Census four in five.
- In the arms without a learning exit, heads fall by 5.4 to 9.9 points: **consistent with** public
  jobs drawing agents who would have founded by H1's draw. Not isolated.
- **Constant returns and no fixed operating cost** make a solo firm as productive per person as a
  staffed one (**mechanical**). Once the outside option no longer closes them, nothing else does.
  This is **likely** part of the high heads share; no arm tests it (section 9).

## 7. The profit pool

Profit = owners' spending + investment + government spending − non-owners' net saving −
non-capitalist revenue, exact every month (`checks.pool_exact`). Non-capitalist revenue is 0 in
every arm. Monthly means in coins:

| arm | profit | owner spending | investment | government spending | non-owner net saving | capitalist revenue | margin % |
|---|---|---|---|---|---|---|---|
| `books_pf` | 10,317 ± 515 | 3,036 ± 224 | 3,353 ± 417 | 5,722 ± 318 | 1,795 ± 203 | 35,940 ± 1,677 | 28.7 ± 0.49 |
| `books_owner_pf` | 29,141 ± 880 | 14,457 ± 755 | 6,972 ± 144 | 6,619 ± 242 | −1,094 ± 111 | 40,263 ± 435 | 72.4 ± 1.9 |
| `types_pf` | 32,102 ± 667 | 17,267 ± 443 | 6,370 ± 74 | 6,575 ± 76 | −1,890 ± 131 | 42,751 ± 249 | 75.1 ± 1.2 |
| `types_flat_pf` | 30,883 ± 434 | 16,309 ± 308 | 6,418 ± 53 | 6,608 ± 130 | −1,548 ± 71 | 40,155 ± 186 | 76.9 ± 0.79 |
| `learning_pf` | 27,886 ± 339 | 14,258 ± 104 | 6,250 ± 174 | 6,193 ± 36 | −1,185 ± 78 | 41,328 ± 311 | 67.5 ± 0.41 |
| `learning_no_owner_pf` | 14,389 ± 145 | 6,111 ± 127 | 3,724 ± 151 | 5,604 ± 23 | 1,050 ± 48 | 38,432 ± 101 | 37.4 ± 0.39 |
| `customers_pf` | 24,320 ± 864 | 15,247 ± 852 | 2,367 ± 404 | 5,825 ± 37 | −881 ± 357 | 39,735 ± 172 | 61.2 ± 2.2 |
| `founding_pf` | 28,757 ± 497 | 16,725 ± 241 | 3,993 ± 324 | 6,044 ± 135 | −1,994 ± 102 | 40,441 ± 725 | 71.1 ± 0.66 |

Fields: `pool.*`. The pooled arms are in `12-survival-b.md`, section 7.

- **Government spending is 14.6 to 16.5% of capitalist revenue** (computed per seed), 5,604 to 6,619
  coins a month. It enters the pool as demand.
- **Non-owners dissave less in every arm**: the step in their net saving is +2,531 to +5,854 coins a
  month, all beyond the spread. In `books_pf` and `learning_no_owner_pf` they now save. **Consistent
  with** the pooled payout's end: under it, the jobless were paid 2 to 15 net wages and spent them.
- **Profit rises** in seven arms beyond the spread, most in `learning_pf` (+11,647 ± 427), where
  many more firms live. It is unchanged in `customers_pf` (+704 ± 1,398).
- **Capitalist revenue rises in every arm**, by 1,929 to 7,461 coins a month: about the size of
  government spending, which is **consistent with** purchases adding to firm revenue.
- **Prices rise** in every arm but `founding`: by 5.48 to 14.5 in mean price. In `founding_pf` the
  nominal side settles: the policy rate is 3.89 ± 0.47%/yr against 25.3 ± 17 pooled, and the mean
  price 53.0 ± 2.2 against 82.2 ± 21. Not isolated.
- The spec's narrative form of the pool, non-owners' saving out of their whole income including
  public wages and transfers, follows from the pool identity, which closes to the coin every month
  of every run; its transfers and non-owners' taxes are checked against independent record totals in
  `tests/test_public_purchases.py`.

## 8. Built in against genuine

**Built in (true by the rules or by definition):**

- **The benefit levels**: UI 0.5 of the lost gross wage for 6 months; assistance 0.3 of the mean
  net posted wage, with a 3-month asset test. Hence UI ≈ 0.5 of the recipients' own wages and
  assistance ≈ 0.28 of the window's net mean wage.
- **The gross replacement rate** at 49.1 to 49.4%: 0.5 less floors and pro-rata months.
- **The net replacement rate** near the gross rate: UI is taxed like a wage (ruling N2).
- **The budget rule**: B = the 12-month mean intake + 1/36 of the balance above the reserve a
  month (Amendment 1). Its order: entitlements first and uncapped, then the payroll, then
  purchases. No borrowing; pro rata in a shortfall.
- **`public_wage_share` 0.5** of the budget after entitlements, spread by population. The public
  wage is the mean private posted wage over 12 months, set each January.
- **Full take-up, no waiting week**, and the eligibility rules (who gets UI and who does not).
- **Exact accounting**: every identity, and the pool with its government term (its narrative form
  follows from it).
- **The off switch**: the pooled rows equal plan B's (`pooled_matches_survival_b`).
- **No parameter was set to move a result.** The spec values are calibration from named sources;
  1/36 is the modeller's choice for the release, made to stop the hoard, not to hit a measure.

**Genuine (behaviour, against targets):**

- **Survival** in `founding_pf`: 63.5 / 42.3 / 32.5% of employer firms at 1 / 5 / 10 years, against
  79.6 / 50.6 / 34.7%. In `learning_pf` 49.7 / 35.8 / 29.5%.
- **The hazard's shape**: it falls with age in every learning arm and with size in `founding_pf`. At
  age 1 it is 2.44 times the target in `founding_pf` and 0.54 times in `learning_pf`.
- **UI's share of GDP**, 1.05 to 4.14% against 0.5–1%, from plan B's layoff churn.
- **Assistance's share of GDP**, at most 0.44% against about 1%.
- **The public share of jobs**, 17.5 to 36.7% against 15–20%; inside the range only without the
  working owner.
- **Government consumption** at 26 to 27% of GDP, against 18–20%.
- **The treasury's level**, 5.8 to 7.2% of money; the rare shortfalls.
- **Heads and the solo share**: 36.9% of the employed in `founding_pf`, against 10–15%; 87.2% solo,
  against about 80%.
- **Labour-force u**, 15.6% in `founding_pf`, from 39.3%.
- **The pool's terms**, prices and the policy rate.
- **Bank failures**, sharply up in six of eight arms, mostly repeat counts of banks at zero equity;
  `14-owner-credit.md` is **consistent with** a diagnosed cause (section 4's restatement), not
  isolated.

## 9. Sweeps and limits

**Sweeps on `founding_pf`** (steps against `founding_pf`, in points):

| arm | employer 12 m % | employer 60 m % | labour-force u % | UI % GDP | assistance % GDP | public share % | treasury % money | treasury ÷ B | shortfall months |
|---|---|---|---|---|---|---|---|---|---|
| `founding_pf` | 63.5 ± 8.3 | 42.3 ± 8.1 | 15.6 ± 1.3 | 1.72 ± 0.24 | 0.436 ± 0.020 | 34.1 ± 0.38 | 7.12 ± 0.17 | 0.552 ± 0.020 | 0.200 ± 0.45 |
| UI 12 months | 64.2 ± 21 | 48.2 ± 19 | 16.1 ± 1.7 | 1.98 ± 0.26 | 0.353 ± 0.040 | 35.7 ± 2.2 | 7.19 ± 0.20 | 0.560 ± 0.0087 | 1.40 ± 1.3 |
| step | 0.785 ± 16 | 5.91 ± 14 | 0.488 ± 1.3 | 0.262 ± 0.26 | −0.0825 ± 0.037 | 1.56 ± 2.3 | 0.0716 ± 0.31 | 0.00736 ± 0.021 | 1.20 ± 1.1 |
| assist 0.2 | 56.3 ± 12 | 35.0 ± 11 | 18.7 ± 2.4 | 2.41 ± 0.94 | 0.285 ± 0.047 | 34.1 ± 2.4 | 7.04 ± 0.19 | 0.546 ± 0.016 | 0.800 ± 0.45 |
| step | −7.15 ± 7.6 | −7.21 ± 5.8 | 3.10 ± 2.2 | 0.690 ± 0.78 | −0.151 ± 0.049 | −0.0705 ± 2.2 | −0.0867 ± 0.23 | −0.00566 ± 0.028 | 0.600 ± 0.55 |
| assist 0.4 | 65.6 ± 16 | 47.9 ± 11 | 16.2 ± 2.2 | 2.19 ± 0.83 | 0.657 ± 0.069 | 32.8 ± 2.5 | 6.96 ± 0.27 | 0.545 ± 0.019 | 2.00 ± 1.9 |
| step | 2.11 ± 8.6 | 5.68 ± 4.7 | 0.638 ± 1.3 | 0.472 ± 0.66 | 0.221 ± 0.053 | −1.32 ± 2.2 | −0.158 ± 0.39 | −0.00679 ± 0.033 | 1.80 ± 2.2 |
| release 1/12 | 65.8 ± 16 | 46.5 ± 13 | 17.1 ± 3.3 | 2.05 ± 0.69 | 0.457 ± 0.088 | 35.6 ± 1.5 | 6.14 ± 0.17 | 0.464 ± 0.012 | 2.20 ± 3.8 |
| step | 2.30 ± 8.5 | 4.25 ± 6.3 | 1.55 ± 2.5 | 0.333 ± 0.53 | 0.0214 ± 0.077 | 1.44 ± 1.6 | −0.984 ± 0.30 | −0.0885 ± 0.028 | 2.00 ± 3.4 |
| release 1/60 | 59.0 ± 16 | 39.4 ± 16 | 17.2 ± 2.3 | 2.29 ± 0.87 | 0.487 ± 0.090 | 32.8 ± 2.7 | 7.47 ± 0.35 | 0.586 ± 0.025 | 0.200 ± 0.45 |
| step | −4.44 ± 10 | −2.84 ± 9.7 | 1.59 ± 1.8 | 0.569 ± 0.72 | 0.0518 ± 0.082 | −1.31 ± 2.5 | 0.351 ± 0.51 | 0.0337 ± 0.042 | 0 ± 0 |

Arm names are shortened: `founding_pf_ui_months_12`, `founding_pf_assist_share_0.2`,
`founding_pf_assist_share_0.4`, `founding_pf_release_12`, `founding_pf_release_60`. Fields:
`survival_employer_firms_*`, `labour_force_u`, `public_shares.*`.

- **UI for 12 months** moves survival, u, the public share of jobs, UI's share of GDP (0.262 ± 0.26
  points) and the treasury's share of money inside the spread. Assistance's share falls by
  0.0825 ± 0.037 points and shortfall months rise by 1.20 ± 1.1 a run, both beyond it. The
  directions are what a longer entitlement implies (more UI, less assistance); the small size of the
  UI step is **consistent with** most spells ending in a hire well before 6 months. Not isolated.
- **Assistance 0.2 / 0.4** moves assistance spending by −0.151 ± 0.049 and +0.221 ± 0.053 points,
  both beyond the spread. The direction is **mechanical** in the level; in proportion to it the
  steps would be 0.145 points either way (spending is 0.285, 0.436 and 0.657% of GDP at 0.2, 0.3 and
  0.4), and the asset test scales with the level too. Employer survival moves with the share: at 0.2
  it is 7.15 ± 7.6 points lower at a year, inside the spread, and 7.21 ± 5.8 lower at five, beyond
  it; at 0.4 it is 2.11 ± 8.6 points higher at a year, inside the spread, and 5.68 ± 4.7 higher at
  five, beyond it. At 0.2 labour-force u also rises, by 3.10 ± 2.2 points, beyond the spread; at 0.4
  it moves inside it (**tested**, one setting each). Why survival follows the share is not isolated.
- **The release rate** sets the buffer (**tested**): at 1/12 the treasury holds 0.984 ± 0.30 points
  less of the money, beyond the spread; at 1/60 it holds 0.351 ± 0.51 points more, inside it.
  Shortfall months move inside the spread at both (2.00 ± 3.4 and 0 ± 0 a run), and so does employer
  survival: 2.30 ± 8.5 and −4.44 ± 10 points at a year, 4.25 ± 6.3 and −2.84 ± 9.7 at five.
- No sweep brings UI, assistance or the public share inside its reference.

**Limits.**

- **No pensions.** The model has no ageing, so there are no retirees and no pension spending.
- **No borrowing.** The treasury cannot run a deficit beyond its balance; in a shortfall,
  entitlements and the payroll are cut pro rata. Real governments borrow through downturns.
- **No separate health or education.** Both are inside public employment and purchases.
- **The missing fixed operating cost.** Production has constant returns and no fixed cost, so a solo
  producer is as productive as an employee (**mechanical**). With the outside option no longer
  closing new firms, the heads share (36.9% of the employed in `founding_pf`) and the solo share
  (87.2%) are above their benchmarks. A fixed operating cost would act against both; adding it is a
  new mechanism and remains **an open decision for the user**.
- **Bank failures** rise sharply under the switch in six of eight arms (section 4), from 0 to 18.2 a
  run pooled to 54.0 to 108, but nearly all are repeats of banks already at zero equity (0 to 13.4
  episodes a run), and four arms ran with banks that made almost no loans. `14-owner-credit.md` is
  **consistent with** a diagnosed cause and its first rung removes the failures; the cause is not
  isolated.
- **UI's size comes from plan B's 6c layoff churn** (N1), about ten times the real layoff rate. The
  JSON has no layoff count, so the link is a preflight estimate, not measured here.
- **Full take-up and no waiting week** (N24) put UI at the top of what a real scheme would pay.
- **`owner_sacrifice` under public finance is an upper bound** (no asset test for the owner): for
  example 0.910 ± 0.017 in `founding_pf`, against 1.20 pooled.
- **The asset test reads gross money** (N10); **dormant heads get no assistance** (N12); **a public
  employee who leaves mid-month is not paid** that month (N22); **the heir keeps the public
  employer** (S1), untested here since deaths are 0; **the manager is kept even when unpaid**.
- **The public freeze is slow** (N8): above target, the public staff shrinks only by attrition.
  Public vacancies exceed hires in five of eight arms, and the JSON has no monthly paths to show how
  long the staff stays above target.
- **The budget's details**: a first-year budget from few months; the 6c release counting last
  month's set-aside; `treasury_over_budget` dividing by B with the release (section 1).
- One size, one length, five seeds. `founding_pf`'s seed 3 is low on every survival horizon.

**What public finance achieves.**

- The pooled payout is replaced by UI, assistance, a public employer and purchases, with every
  identity exact and the switch off bit-identical to plan B at full size.
- The benefit an owner or founder counts falls from 2 to 15 net wages to about 0.28 to 0.57.
- Employer survival in `founding_pf` rises to 63.5 / 42.3 / 32.5% at 1 / 5 / 10 years, against 79.6
  / 50.6 / 34.7%; in `learning_pf` to 49.7 / 35.8 / 29.5%.
- Labour-force unemployment falls in every arm, to 15.6% in `founding_pf`, and the nominal
  instability of plan B's `founding` is gone.
- The treasury holds 5.8 to 7.2% of money, with shortfalls in at most 0.8 months in 240 on average.

**What it does not achieve.**

- Survival stays below every target in `founding_pf`, and the hazard at age 1 stays 2.4 times the
  target.
- UI is 1 to 4% of GDP against 0.5–1%, and assistance at most 0.44% against about 1%.
- Public employment is 29 to 37% of jobs wherever owners work, against 15–20%; government
  consumption is 26 to 27% of GDP against 18–20%.
- The net replacement rate, about 50%, is below the OECD's 55–65%.
- Heads are 36.9% of the employed in `founding_pf`, further from the 10–15% benchmark than plan B.
- Bank failures rise sharply, though mostly as repeat counts of banks at zero equity, and four arms
  ran without bank credit; the first rung of `14-owner-credit.md` removes the failures (consistent
  with a diagnosed cause, not isolated; its recapitalising bail-in is not exercised), lowers
  `learning_pf` survival further below the targets (beyond the spread at every horizon), and lowers
  `founding_pf` survival at ten years beyond the spread, leaving it within the spread at 1 and 5
  years.

Two settings are the user's call, reported and not changed here:

- production without a fixed operating cost;
- plan B's 6c layoff churn, which drives UI's size.

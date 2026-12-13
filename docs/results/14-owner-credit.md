# Owner credit: legal form, self-employed underwriting and a bail-in that recapitalises

Every measured number below comes from `results/owner_credit.json`, written by `uv run python -m
experiments.owner_credit --workers 8 --out results` at commit a40b71b, after the audit fixes of
977a0c6 and the fixes of an outside review (the first note below; 1,000 agents, 10 nodes, 360 months
with the first 120 discarded, `size`; seeds 0 to 4, `seeds`; 64 arms of five seeds each, 320 runs,
`run_seconds`; wall time 4,941 s, `wall_time_s`). `results/` is git-ignored, so the command
regenerates the file; the runs are deterministic. The rung-0 rows are compared with
`results/public_finance.json` and `results/survival_b.json`, which the run reads and does not
write. `uv run python -m experiments.trace_owner_credit` recomputes every number in this
document from the three JSON files. It first asserts that its means and paired differences equal
the JSON's `summary` and `steps`, and that the rung-0 rows equal `public_finance.json`'s on every
field both hold (3,880 arm-and-field pairs in all 16 bases) and `survival_b.json`'s on the traced
survival fields. Where a number is not a field of the JSON but is computed from its fields, the
text says "computed" and gives the method.

**Re-run on 2026-12-09 after fixes 3.1 and 3.3 of the outside review.** An outside review of the
code found two errors in the model's books that every arm here reaches. Fix 3.1: step 1c booked only
the whole coins of each month's write-down, so wear under a coin a month never became a cost, and an
order that bought no unit was never one either; each head now carries its unbooked milli-coins from
month to month, and the coins of an order that buys no unit become the next month's wear. Fix 3.3
takes a bail-in cut of a books firm's cash out of its undrawn profit, which the owner could
otherwise still draw. The command was run again at commit a40b71b, after plan B's
(`12-survival-b.md`) and public finance's (`13-public-finance.md`) runs on the same commit. Every
number below and every statement about the seed spread were derived again from the new JSON; `uv run
python -m experiments.trace_owner_credit` passes on it. The previous version of this document quoted
the run at commit 72f8c5b (wall time 6,054 s). Against that run (its figures are quoted only in this
note):

- Every arm moved. All eight checks are true, `rung0_matches_public_finance` included: the rung-0
  rows equal 13's new rows. Every bank failure, episode, zero-equity month and credit-dead month is
  still 0 at every rung from `_legal` on, and `_legal_uw_recap` still equals `_legal_uw` in every
  field.
- **Rung 0 moved with 12 and 13**, as those documents report. Employer survival at 1 / 5 / 10 years
  in `founding_pf` was 60.8 / 39.6 / 29.3% and is 63.5 / 42.3 / 32.5%; in `learning_pf` it was
  51.8 / 38.6 / 32.5% and is 49.7 / 35.8 / 29.5%; in the pooled `founding` it was 25.1 / 11.8 /
  5.91% and is 22.0 / 7.05 / 4.93%. Rung-0 failures in the six `_pf` bases that fail were 48.4 to
  112 a run and are 54.0 to 108; 94.7 ± 2.9% of them are repeats (94.4 ± 2.0% before). The pooled
  `founding` had no bank failure at rung 0 and now has 8, all in seed 0.
- **Findings:** results now outside their previous seed spread (the new mean more than one previous
  sd from the old one), none isolated. `learning_pf` at the top rung was 45.4 ± 0.95 / 30.5 ± 2.0 /
  24.1 ± 2.0% and is 41.0 ± 2.3 / 26.9 ± 2.6 / 19.4 ± 2.8%; at `_legal` it was 45.9 ± 3.8 / 30.3 ±
  3.6 / 24.0 ± 3.5% and is 40.5 ± 4.4 / 25.8 ± 4.5 / 18.6 ± 4.0%. `founding_pf_legal` was 70.4 ±
  9.0% at a year and 25.3 ± 4.7% at ten years and is 58.7 ± 13% and 18.8 ± 9.1%. Labour-force
  unemployment at the top rung of `founding_pf` was 21.4 ± 1.9% and is 24.1 ± 2.6%, and its UI
  share of GDP was 4.05 ± 0.27% and is 4.45 ± 0.46%. The rest are moves of one to a few previous
  sds in single arms: survival in the arms where nearly every firm survives, loans, write-offs,
  hazards, unemployment, and the solo and heads shares.
- **Wording that changed with the spread.** The top rung now lowers `learning_pf` survival beyond
  the spread at all three horizons (at 5 and 10 years only before: the 1-year step was −6.40 ± 7.2
  and is −8.63 ± 3.5), and lowers `founding_pf` survival beyond it at 10 years (−6.24 ± 12 before,
  −14.5 ± 8.1 now, almost all at the first rung). `founding_pf`'s second rung no longer takes a
  1-year step beyond the spread (−14.0 ± 8.4 before, −3.99 ± 22 now), and its first rung no longer
  rises at a year (9.61 ± 10 before, −4.80 ± 15 now). `founding_pf`'s hazard at age 1 now rises
  beyond the spread over the ladder (−0.0370 ± 1.4 before, 1.61 ± 0.24 now), and its labour-force
  unemployment too (3.60 ± 3.5 before, 8.51 ± 2.0 now). The seeds with every bank credit-dead for
  the whole window at rung 0 changed as in 13 (section 2).

**Earlier runs of this ladder.** This is the fourth run.

1. The first build counted the whole step-4 debt draw, the part withdrawn from equity included,
   as the owner's draw and so as its income.
2. The spec amendment of 2026-12-06 (`docs/superpowers/specs/2026-12-05-owner-credit-design.md`,
   section 1, "How the draw is booked", and its "Amendment (2026-12-06)" paragraph) counts only
   the part from undrawn profit; the part from equity is a return of capital, booked as its own
   firm-cash term, and is no longer the owner's income for household credit at any rung, nor
   verified income under underwriting, nor part of `SurvivalRecord.draws` and `owner_sacrifice`.
   The ladder was re-run under the amended rule. Against the first run, `founding_pf` no longer
   dropped at the first rung, and the pooled `founding` no longer rose toward its targets at the
   second.
3. The audit fixes of commit 977a0c6 (validation, records, banking and survival logic) changed
   the code under 12, 13 and this ladder, and the failure-episode rule was amended (section 1,
   Measures). All three experiments were re-run at commit 72f8c5b.
4. The outside review's fixes 3.1 and 3.3 (the note above), at commit a40b71b.

"a ± b" is the mean and sample standard deviation (ddof 1) over the five seeds, as stored in
`summary`; n is 5 unless a cell says otherwise. **Steps are paired by seed and against the
previous rung**: `<base>_legal` against `<base>`, `<base>_legal_uw` against `<base>_legal`, and
`<base>_legal_uw_recap` against `<base>_legal_uw`. The per-seed difference is taken first, and
its mean ± sd is given (`steps`). A step **exceeds the seed spread** when its mean is larger than
its sd. Where a table gives the whole ladder, "step, top − rung 0" is the top rung against the
base. Explanations are labelled **tested** (a run isolates the cause), **likely** or **consistent
with** (not isolated). **Mechanical** marks a result that follows from the model's rules. Shares,
rates, survival and hazards are in percent (the field × 100); money is in coins; write-offs are
sums over the 240 window months, in coins; pool terms are monthly means in coins. Survival is
the survival of employer firms unless a row says "all firms".

## 1. Setup

Under public finance (`13-public-finance.md`), bank failures jumped from 0 to 18.2 a run pooled
to 54.0 to 108. A diagnosis (spec `docs/superpowers/specs/2026-12-05-owner-credit-design.md`,
section Why, a development diagnostic not in this JSON) found three rules that no real economy
has, which public finance exposed rather than created. This ladder is **consistent with** that
diagnosis and does not isolate it:

1. **A firm head defaults on its household loan while its own firm holds the cash.** The
   instalment is paid from the head's own money only, and the owner's draw never draws to meet
   it. In the diagnosis 78–96% of household write-offs belonged to a head whose firm held at
   least the whole debt. The pooled payout hid this behind a large book of sound loans to
   workers; public finance removed that book (development diagnostic, not in this JSON).
2. **A head borrows on a wage it no longer earns.** Household underwriting read the trailing
   12-month income, and the months before founding counted.
3. **A bailed-in bank is left at exactly zero equity for good.** It cannot lend, so it earns
   nothing, and the deposit-guarantee premium takes its equity below 0 every month, counting a
   new "failure" each time. Section 2 measures the repeats; the diagnosis names the premium as
   the trigger, which is not measured here.

Each rule is replaced by a real institution, behind one default-off switch:

- **Legal form** (`SurvivalConfig.legal_form`). A firm with no staff is a sole proprietorship; a
  firm with staff is a company. Most nonemployer businesses are sole proprietorships (US Census,
  Nonemployer Statistics). A sole proprietor has one pot: a head short of its household
  instalments pays them from its money plus its firm's cash. A company may pay its owner only
  what the distribution tests allow (Model Business Corporation Act §6.40(c)): cash after the
  draw covers this month's payroll and the firm's debt service, and cash plus the capital book
  covers what the firm owes. Otherwise the instalment is missed. Nothing is drawn early and no
  parameter is chosen.
- **Self-employed underwriting** (`MoneyConfig.self_employed_underwriting`). A lender judges the
  self-employed on self-employment income with a track record (Fannie Mae Selling Guide
  B3-3.2-01: at least 12 months from the current business). A head whose firm is under
  `underwriting_months` (12) old has no verified income and gets no household loan; after that
  its verified income is the draws since founding. Workers, the jobless and public employees are
  unchanged.
- **A bail-in that recapitalises** (`BankingConfig.bail_in_amount` = "recapitalise"). Under the
  EU Bank Recovery and Resolution Directive (2014/59/EU, Art. 46) the bail-in amount restores the
  capital ratio. The model converts creditors' claims up to the loss plus the larger of
  `capital_ratio_min` (0.08) × loans and the founding capital (`equity0`), instead of only the
  loss. The waterfall is unchanged.

**How the legal-form draw is booked** (spec section 1, "How the draw is booked", with its Amendment
of 2026-12-06). The draw that meets a household instalment (`_owner_debt_draw`, step 4) comes out of
the owner's undrawn profit first, then out of its equity stake. Only the part from undrawn profit is
the owner's draw: it enters `_draws` and the "draws" term, and so the owner's income. The part from
equity is a return of capital: it is booked as its own firm-cash term, "equity_returned", and never
enters `_draws`, so it is not the owner's income for household credit at any rung, not verified
income under self-employed underwriting, and not part of `SurvivalRecord.draws` or
`owner_sacrifice`. No lender counts a return of the owner's own capital as income. The first run of
this ladder booked the whole draw as income; every later run uses the amended rule (the list at
the top).

**The arms** (`arms`, `baselines`). The 16 bases are plan B's eight pooled arms (`books` …
`founding`) and the same eight under public finance (`<arm>_pf`). Each runs four times, one rung
adding one switch to the one before:

| arm | what it changes | baseline |
|---|---|---|
| `<base>` (rung 0) | the base unchanged | – |
| `<base>_legal` | + `legal_form`, and the closure `guarantee` | `<base>` |
| `<base>_legal_uw` | + `self_employed_underwriting` | `<base>_legal` |
| `<base>_legal_uw_recap` | + `bail_in_amount` "recapitalise" | `<base>_legal_uw` |

**The first rung switches two things.** `legal_form` implies the closure guarantee for both
forms (the owner's money, net of its household debt, covers the firm's bank debt at closure), and
`guarantee` is off in all 16 bases. The ladder cannot separate the two. The rungs are cumulative,
so a later switch is never measured alone.

**Measures.** Plan B's measures (`12-survival-b.md`, section 1) and the public-finance measures
(`13-public-finance.md`, section 1), plus the new `credit` block, in every run:

- `bank_failures`: the monthly count of bank failures in the window, as in 13.
- `failure_episodes`: failures that start an episode. An episode opens at a bank's failure and
  closes when the bank next begins a month with equity above 0, so a bank that fails again
  without its equity having been above 0 since is not a new episode. The first two runs used an
  earlier rule, "the bank began its month with equity above 0", which also skipped a first
  failure from exactly 0 (amended 2026-12-06; the tables below are under the amended rule).
- `zero_equity_bank_months`: bank-months in the window that end with equity at most 0. There are
  5 banks and 240 months, so the most is 1,200.
- `credit_dead_months`: months in which every bank is at zero equity, so none can lend. The most
  is 240.
- `hh_write_offs` and `firm_write_offs`: the sums of the window's write-offs, in coins.
- `mean_loans` and `mean_money_stock`: window means, in coins.

**Checks.** All eight `checks` are true:

- the money identity and every bank's books, exact every month of every run (`identity_exact`,
  `bank_books_exact`);
- the capital identity, firm cash and the profit pool (`capital_identity_exact`,
  `firm_cash_exact`, `pool_exact`);
- no agent money or firm cash below 0 (`nonnegative`), and the treasury never below 0 at a month
  end (`treasury_nonnegative`; the lowest month-end treasury over all 320 runs is 0);
- **`rung0_matches_public_finance`**: every rung-0 row, rerun with this code, equals
  `public_finance.json`'s row of the same arm and seed on the fields both hold. That is the
  end-to-end bit-identity of the three switches off at full size, in all 16 bases.

`public_finance.json` has no `credit` block (it was written before the switches existed), so the
rung-0 failure episodes, zero-equity months and credit-dead months, and the `credit` write-offs
and loans, come from `owner_credit.json`'s rung-0 rows. They equal `public_finance.json`'s on
every field both files hold, including `bank_failures`.

## Results at a glance

| measure | `founding` rung 0 | `founding` top | `founding` step | `founding_pf` rung 0 | `founding_pf` top | `founding_pf` step | `learning_pf` rung 0 | `learning_pf` top | `learning_pf` step |
|---|---|---|---|---|---|---|---|---|---|
| employer firms 12 m % | 22.0 ± 6.9 | 18.5 ± 6.3 | −3.51 ± 9.4 | 63.5 ± 8.3 | 54.7 ± 17 | −8.79 ± 15 | 49.7 ± 3.8 | 41.0 ± 2.3 | −8.63 ± 3.5 |
| employer firms 60 m % | 7.05 ± 2.6 | 6.35 ± 5.3 | −0.698 ± 7.4 | 42.3 ± 8.1 | 31.3 ± 13 | −10.9 ± 11 | 35.8 ± 3.3 | 26.9 ± 2.6 | −8.82 ± 3.6 |
| employer firms 120 m % | 4.93 ± 2.1 | 3.55 ± 4.2 | −1.38 ± 5.8 | 32.5 ± 10 | 18.0 ± 11 | −14.5 ± 8.1 | 29.5 ± 3.1 | 19.4 ± 2.8 | −10.1 ± 4.1 |
| hazard 12–24 m (age 1) %/month | 5.02 ± 2.0 | 4.42 ± 0.61 | −0.597 ± 2.1 | 4.95 ± 0.68 | 6.56 ± 0.87 | 1.61 ± 0.24 | 1.09 ± 0.23 | 1.25 ± 0.32 | 0.157 ± 0.32 |
| firm heads % of agents | 17.6 ± 1.5 | 17.6 ± 2.6 | 0.0378 ± 3.4 | 33.0 ± 3.8 | 23.8 ± 3.5 | −9.26 ± 2.6 | 43.7 ± 0.60 | 34.8 ± 0.89 | −8.92 ± 0.58 |
| solo share of firms % | 79.4 ± 2.0 | 79.0 ± 4.9 | −0.375 ± 6.2 | 87.2 ± 1.2 | 86.4 ± 0.71 | −0.789 ± 1.1 | 80.7 ± 0.27 | 66.9 ± 1.1 | −13.8 ± 1.1 |
| labour-force u % | 39.3 ± 2.4 | 39.8 ± 3.0 | 0.548 ± 2.0 | 15.6 ± 1.3 | 24.1 ± 2.6 | 8.51 ± 2.0 | 6.82 ± 0.22 | 7.15 ± 0.24 | 0.326 ± 0.40 |
| bank failures a run | 1.60 ± 3.6 | 0 ± 0 | −1.60 ± 3.6 | 108 ± 89 | 0 ± 0 | −108 ± 89 | 54.8 ± 15 | 0 ± 0 | −54.8 ± 15 |
| failure episodes | 0.600 ± 1.3 | 0 ± 0 | −0.600 ± 1.3 | 0.200 ± 0.45 | 0 ± 0 | −0.200 ± 0.45 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| zero-equity bank-months (of 1,200) | 1.60 ± 3.6 | 0 ± 0 | −1.60 ± 3.6 | 1,200 ± 0.45 | 0 ± 0 | −1,200 ± 0.45 | 1,200 ± 0 | 0 ± 0 | −1,200 ± 0 |
| credit-dead months (of 240) | 0 ± 0 | 0 ± 0 | 0 ± 0 | 240 ± 0.45 | 0 ± 0 | −240 ± 0.45 | 240 ± 0 | 0 ± 0 | −240 ± 0 |
| household write-offs (coins) | 6,232 ± 2,075 | 492 ± 241 | −5,740 ± 2,018 | 4.40 ± 9.8 | 631 ± 288 | 626 ± 293 | 0 ± 0 | 1,410 ± 185 | 1,410 ± 185 |
| firm write-offs (coins) | 157 ± 72 | 535 ± 247 | 378 ± 198 | 0 ± 0 | 212 ± 133 | 212 ± 133 | 0 ± 0 | 1,165 ± 120 | 1,165 ± 120 |
| mean loans (coins) | 6,051 ± 402 | 5,046 ± 347 | −1,004 ± 163 | 0.258 ± 0.58 | 3,559 ± 110 | 3,559 ± 110 | 0.0242 ± 0.054 | 4,490 ± 91 | 4,490 ± 91 |

Fields: `survival_employer_firms_*`, `hazard_age.12_24`, `heads_share`, `solo_share`,
`labour_force_u`, `credit.*`. The pooled arm `founding` has 8 bank failures at rung 0, all in seed
0; the other two are public-finance arms.

**Every bank failure, episode, zero-equity bank-month and credit-dead month is gone from the
first rung on, in all 16 bases and all five seeds. Firm survival falls beyond the seed spread in
`learning_pf` at 1, 5 and 10 years, and in `founding_pf` at 10 years.**

- At rung 0, six of the eight `_pf` bases fail: 54.0 to 108 failures a run, but only 0 to 13.4
  failure episodes. Where there are 108 failures (`founding_pf`) there are 0.200 episodes. 94.7 ±
  2.9% of all public-finance failures are repeats, of a bank that had already failed and had not
  been above zero equity since (computed).
- At `_legal` and above every one of these counts is 0 in every run (**tested**: the first rung
  removes them). Calm-time failures are about 0.1 a decade for ten banks; zero is below that
  reference, not at it (section 2).
- **Household write-offs fall and firm write-offs rise** where banks were lending, the
  substitution the spec expects. In `books_pf` firm write-offs go from 811 to 10,373 coins. Where
  banks were dead, both rise from about 0, because lending restarts (section 3).
- **The top rung is identical to the one below it, in every field of every run.** No bank fails
  at any rung from `_legal` on, so the recapitalising bail-in never triggers. That switch is
  untested by events in this ladder; its correctness rests on its unit tests and on an organic
  slow test at rung 0 of `books_pf` (section 2).
- **Survival falls in `learning_pf`, and in `founding_pf` at 10 years.** In `founding_pf` employer
  survival goes from 63.5 / 42.3 / 32.5% to 54.7 / 31.3 / 18.0% at 1 / 5 / 10 years, against
  79.6 / 50.6 / 34.7%; the steps (−8.79 ± 15, −10.9 ± 11, −14.5 ± 8.1) are inside the seed spread
  at 1 and 5 years and beyond it at 10. In `learning_pf` it goes from 49.7 / 35.8 / 29.5% to 41.0 /
  26.9 / 19.4%, beyond the spread at all three (−8.63 ± 3.5, −8.82 ± 3.6, −10.1 ± 4.1). In the
  pooled `founding` it goes from 22.0 / 7.05 / 4.93% to 18.5 / 6.35 / 3.55%, inside the spread.
  Most of the fall in `learning_pf` and `founding_pf` is at the first rung. That is a finding,
  not a fault to correct (section 4).
- Heads and solo shares fall in the arms with a working owner, by up to 14.4 and 49.7 points
  (section 5).

## 2. Bank failures

The calm-time reference is about 0.1 failures a decade for ten banks (several-banks spec,
section 8). The model has 5 banks and a 20-year window, so by linear scaling (computed) the
reference is about 0.1 a run, or about 24 failures over the 240 runs at rungs 1 to 3. The
references are reported, not tuned.

**Rung 0, as 13 reported it, and as episodes:**

| base | bank failures | failure episodes | zero-equity bank-months | credit-dead months |
|---|---|---|---|---|
| `books` | 18.2 ± 22 | 4.80 ± 4.0 | 280 ± 386 | 2.60 ± 5.8 |
| `books_owner` | 9.40 ± 7.8 | 4.00 ± 1.9 | 145 ± 108 | 0 ± 0 |
| `types` | 7.20 ± 4.3 | 0 ± 0 | 480 ± 294 | 0 ± 0 |
| `types_flat` | 16.2 ± 5.9 | 7.40 ± 2.2 | 373 ± 65 | 0 ± 0 |
| `learning` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `learning_no_owner` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `customers` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `founding` | 1.60 ± 3.6 | 0.600 ± 1.3 | 1.60 ± 3.6 | 0 ± 0 |
| `books_pf` | 106 ± 85 | 13.4 ± 13 | 815 ± 370 | 121 ± 118 |
| `books_owner_pf` | 54.0 ± 20 | 9.60 ± 3.6 | 944 ± 172 | 105 ± 85 |
| `types_pf` | 63.4 ± 15 | 0.200 ± 0.45 | 1,200 ± 0.45 | 240 ± 0.45 |
| `types_flat_pf` | 94.8 ± 11 | 2.00 ± 1.9 | 1,176 ± 45 | 217 ± 45 |
| `learning_pf` | 54.8 ± 15 | 0 ± 0 | 1,200 ± 0 | 240 ± 0 |
| `learning_no_owner_pf` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `customers_pf` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `founding_pf` | 108 ± 89 | 0.200 ± 0.45 | 1,200 ± 0.45 | 240 ± 0.45 |

Fields: `credit.bank_failures`, `failure_episodes`, `zero_equity_bank_months` (of 1,200),
`credit_dead_months` (of 240). The first column equals `bank_failures` in `13-public-finance.md`
section 4 for every base.

**At every rung from `_legal` on, all four counts are 0 in all 16 bases** (computed: the only
value over the 240 runs at those rungs is 0). Means over the eight bases:

| mean over the 8 pooled bases | rung 0 | `_legal` | `_legal_uw` | `_legal_uw_recap` |
|---|---|---|---|---|
| bank failures a run | 6.58 ± 2.6 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| failure episodes | 2.10 ± 0.87 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| zero-equity bank-months (of 1,200) | 160 ± 69 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| credit-dead months (of 240) | 0.325 ± 0.73 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| household write-offs (coins) | 9,749 ± 940 | 2,068 ± 216 | 1,482 ± 140 | 1,482 ± 140 |
| firm write-offs (coins) | 865 ± 239 | 2,994 ± 323 | 3,412 ± 471 | 3,412 ± 471 |
| mean loans (coins) | 6,889 ± 272 | 8,600 ± 265 | 7,052 ± 204 | 7,052 ± 204 |
| mean money stock (coins) | 107,403 ± 158 | 108,129 ± 257 | 106,582 ± 200 | 106,582 ± 200 |

| mean over the 8 `_pf` bases | rung 0 | `_legal` | `_legal_uw` | `_legal_uw_recap` |
|---|---|---|---|---|
| bank failures a run | 60.2 ± 9.7 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| failure episodes | 3.17 ± 1.8 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| zero-equity bank-months (of 1,200) | 817 ± 61 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| credit-dead months (of 240) | 145 ± 24 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| household write-offs (coins) | 2,712 ± 972 | 2,282 ± 152 | 1,721 ± 172 | 1,721 ± 172 |
| firm write-offs (coins) | 222 ± 92 | 3,107 ± 204 | 3,186 ± 246 | 3,186 ± 246 |
| mean loans (coins) | 1,519 ± 170 | 5,357 ± 132 | 4,264 ± 75 | 4,264 ± 75 |
| mean money stock (coins) | 103,679 ± 113 | 104,916 ± 146 | 103,811 ± 86 | 103,811 ± 86 |

**Failures against episodes.** In the six `_pf` bases with failures, nearly all failures are
repeats: a bank that has failed, and has not been above zero equity since, failing again.

- 94.7 ± 2.9% of failures at rung 0 are not episodes (computed: failures minus episodes over
  failures, summed over the eight `_pf` bases per seed). The sums are 481 ± 77 failures and
  25.4 ± 15 episodes a run. In the pooled bases the share is 67.2 ± 9.7%, with 52.6 ± 21
  failures and 16.8 ± 7.0 episodes.
- **`founding_pf` has 108 ± 89 failures and 0.200 ± 0.45 episodes** (187, 70, 57, 10 and 217
  failures by seed; one episode, in seed 3). In seeds 0, 1, 2 and 4 every bank sat at zero equity
  in every month (1,200 of 1,200 bank-months, `credit_dead_months` 240), so every one of their
  failures is a repeat. Seed 3 sat at zero equity in 1,199 bank-months, with 10 failures, one of
  them an episode, and 239 credit-dead months.
- `types_pf` has 63.4 ± 15 failures and 0.200 ± 0.45 episodes (one, in seed 4), with all 1,200
  bank-months at zero equity in four seeds and 1,199 in seed 4. `learning_pf` has 54.8 ± 15
  failures and no episode, with all 1,200 in every seed. `books_pf` and `books_owner_pf` have the
  most episodes, 13.4 ± 13 and 9.60 ± 3.6, against 106 ± 85 and 54.0 ± 20 failures.
- **This matches the third rule of the diagnosis**: a bank left at zero equity, whose premium
  re-counts it each month. The failure counts of 13 were mostly the same few banks dead.
  **Consistent with** the diagnosis: the counts show the repeats, the diagnosis shows the
  mechanism (spec, Why).

**Which public-finance arms ran without bank credit.** Counting the seeds in which every bank
was at zero equity for all 240 months (computed from `credit_dead_months`):

| arm | seeds credit-dead for the whole window | mean loans, rung 0 (coins) | credit-dead months |
|---|---|---|---|
| `learning_pf` | 5 of 5 | 0.0242 ± 0.054 | 240 ± 0 |
| `types_pf` | 4 of 5 | 1.04 ± 2.3 | 240 ± 0.45 |
| `founding_pf` | 4 of 5 | 0.258 ± 0.58 | 240 ± 0.45 |
| `books_pf` | 2 of 5 | 1,233 ± 1,189 | 121 ± 118 |
| `types_flat_pf` | 1 of 5 | 59.8 ± 121 | 217 ± 45 |

In `types_pf` and `founding_pf` the fifth seed has 239 credit-dead months. `books_owner_pf` has
105 ± 85 credit-dead months and no seed with all 240; `learning_no_owner_pf` and `customers_pf`
have none. **The headline survival results of 13 for `learning_pf` and `founding_pf` were measured
in runs where banks made almost no loans** (mean loans 0.0242 and 0.258 coins against 5,078 and
4,757 once banks lend, at `_legal`). That is a finding about 13's setup, and it is why 13 is
restated (section 4).

**The recapitalising bail-in was never exercised in the ladder.** `_legal_uw_recap` equals
`_legal_uw` in every field of every row, in all 16 bases and five seeds (computed: the rows are
identical). No bank fails from `_legal` on (zero failures in all 240 runs there), so the
recapitalising bail-in has no event to act on. The top rung's switch is **untested by events** in
this ladder; its correctness rests on its unit tests, not on this experiment. A separate slow
test, `test_organic_failures_recapitalise_keeps_banks_lending` in `tests/test_recap_bail_in.py`,
does exercise it: `books_pf` at rung 0 (no `legal_form`), 120 months at the quick size (300
agents, 4 nodes), under "loss" and under "recapitalise". Banks fail organically under both. Under
recapitalise every failure is a fresh episode, there is no credit-dead month, and zero-equity
bank-months are under a tenth of those under "loss", as the test asserts (a bank can rest at
exactly 0 before its first failure, which is not yet a failure); all identities are exact. That is
one run per rule outside this JSON, and not a result of the ladder.

**What the ladder shows and does not.**

- **The first rung removes the failures** (**tested**: `_legal` against rung 0, 0 failures in 16
  of 16 bases). Two switches change together (legal form and the guarantee), so which one does it
  is not isolated.
- **Why** is **consistent with** the diagnosis: heads now meet their household instalments out
  of the firm's cash, so fewer household loans are written off (section 3), and the banks'
  equity is not eaten. The JSON does not record which borrower defaulted, so the 78–96% share of
  the diagnosis is not re-measured here.
- Zero failures in 240 runs is below the reference of about 24 (computed). The banks are not
  stressed at all at these rungs. A bank that can only fail through a firm-loan wave has not been
  shown to fail here; the bail-in rule has no events to show it.
- Whether the second and third rungs would remove the failures **without** the first is not
  tested: the ladder is cumulative, and the first rung already leaves nothing to remove.

## 3. The credit books

Household and firm write-offs, in coins summed over the 240 window months:

| base | hh rung 0 | hh _legal | hh _legal_uw | firm rung 0 | firm _legal | firm _legal_uw |
|---|---|---|---|---|---|---|
| `books` | 12,039 ± 6,581 | 4,924 ± 1,527 | 1,327 ± 597 | 3,447 ± 1,886 | 11,760 ± 2,526 | 13,601 ± 3,560 |
| `books_owner` | 17,351 ± 754 | 2,939 ± 117 | 2,775 ± 252 | 1,240 ± 214 | 4,779 ± 552 | 5,028 ± 106 |
| `types` | 12,745 ± 987 | 2,455 ± 390 | 2,330 ± 305 | 452 ± 97 | 1,131 ± 345 | 1,266 ± 204 |
| `types_flat` | 16,226 ± 1,455 | 2,857 ± 192 | 2,604 ± 269 | 635 ± 118 | 4,680 ± 636 | 5,115 ± 136 |
| `learning` | 5,718 ± 370 | 686 ± 184 | 683 ± 131 | 176 ± 25 | 292 ± 71 | 270 ± 119 |
| `learning_no_owner` | 6,953 ± 567 | 1,668 ± 300 | 1,481 ± 538 | 751 ± 117 | 838 ± 273 | 1,400 ± 655 |
| `customers` | 725 ± 329 | 221 ± 113 | 165 ± 239 | 65.6 ± 92 | 93.4 ± 119 | 84.6 ± 128 |
| `founding` | 6,232 ± 2,075 | 793 ± 320 | 492 ± 241 | 157 ± 72 | 374 ± 88 | 535 ± 247 |
| `books_pf` | 6,346 ± 6,208 | 6,255 ± 1,077 | 2,438 ± 846 | 811 ± 891 | 10,373 ± 1,946 | 11,726 ± 1,277 |
| `books_owner_pf` | 3,912 ± 2,381 | 2,556 ± 306 | 2,508 ± 95 | 181 ± 118 | 5,187 ± 147 | 4,832 ± 668 |
| `types_pf` | 7.40 ± 17 | 2,250 ± 182 | 2,463 ± 165 | 0 ± 0 | 1,153 ± 303 | 1,061 ± 168 |
| `types_flat_pf` | 216 ± 419 | 2,447 ± 224 | 2,747 ± 301 | 0 ± 0 | 4,796 ± 284 | 5,169 ± 651 |
| `learning_pf` | 0 ± 0 | 1,567 ± 254 | 1,410 ± 185 | 0 ± 0 | 1,084 ± 122 | 1,165 ± 120 |
| `learning_no_owner_pf` | 7,776 ± 357 | 2,140 ± 216 | 1,357 ± 226 | 702 ± 241 | 1,833 ± 533 | 1,208 ± 262 |
| `customers_pf` | 3,431 ± 486 | 293 ± 163 | 215 ± 152 | 81.6 ± 102 | 118 ± 56 | 115 ± 70 |
| `founding_pf` | 4.40 ± 9.8 | 751 ± 121 | 631 ± 288 | 0 ± 0 | 312 ± 287 | 212 ± 133 |

Fields: `credit.hh_write_offs`, `credit.firm_write_offs`. "hh" is household write-offs.

**Household write-offs fall and firm write-offs rise at the first rung, where banks lent.**

- At `_legal` household write-offs fall beyond the spread in 10 of 16 bases and rise in 4
  (`types_pf`, `types_flat_pf`, `learning_pf` and `founding_pf`, which had almost no loan book);
  firm write-offs rise beyond the spread in 13 and fall in none (computed from the per-seed steps).
- Summed over the eight pooled bases, household write-offs fall from 77,988 ± 7,521 to 16,544 ±
  1,728 coins and firm write-offs rise from 6,923 ± 1,915 to 23,949 ± 2,582; the household share
  of all write-offs goes from 91.9 ± 2.0% to 40.9 ± 2.6% (computed). Over the eight `_pf` bases
  the household share goes from 92.5 ± 1.0% to 42.4 ± 1.7% (computed), with 21,693 ± 7,776 to
  18,260 ± 1,219 coins in household write-offs and 1,776 ± 738 to 24,857 ± 1,629 in firm
  write-offs.
- In `books_pf` firm write-offs rise from 811 ± 891 to 10,373 ± 1,946 coins (step 9,562 ± 2,333)
  and household write-offs change by −90.8 ± 6,824, inside the spread (seeds 2 and 3 have a dead
  book for the whole window, with 214 and 177 failures and one and no episode). In `books`
  household write-offs fall by 7,115 ± 5,384 and firm write-offs rise by 8,314 ± 2,811.
- **Where the banks were dead, write-offs rise from nothing** (**mechanical**): `types_pf` has
  almost no loans to write off at rung 0 (mean loans 1.04 coins). Its household write-offs go from
  7.40 ± 17 to 2,250 ± 182 and its firm write-offs from 0 to 1,153 ± 303 once lending restarts.
- **The substitution is the one the spec expects.** The firm's cash now pays the owner's
  household debt before it pays the firm's lenders; the loss moves to the firm's lender.
  **Consistent with** that reading: household losses fall and firm losses rise in the same bases.
  Not isolated: the same rung also adds the closure guarantee.
- **The second rung cuts household write-offs again**, beyond the spread in 5 bases and rising
  in none (computed), for example `books` by 3,596 ± 1,113 and `books_pf` by 3,817 ± 1,615. Firm
  write-offs move beyond the spread in two bases only (`learning_no_owner_pf` down 625 ± 556,
  `learning_pf` up 81.4 ± 46), so no pattern is read from them.

**Mean loans and the money stock:**

| base | loans rung 0 | loans _legal | loans _legal_uw | money rung 0 | money _legal | money _legal_uw |
|---|---|---|---|---|---|---|
| `books` | 4,339 ± 2,282 | 7,153 ± 1,599 | 4,738 ± 1,608 | 105,629 ± 1,723 | 107,032 ± 1,562 | 104,658 ± 1,558 |
| `books_owner` | 6,558 ± 439 | 9,547 ± 68 | 9,229 ± 58 | 107,700 ± 219 | 108,980 ± 88 | 108,689 ± 81 |
| `types` | 7,821 ± 365 | 9,747 ± 131 | 9,623 ± 127 | 108,943 ± 363 | 109,239 ± 120 | 109,054 ± 124 |
| `types_flat` | 5,890 ± 796 | 9,677 ± 140 | 9,440 ± 149 | 107,530 ± 642 | 109,116 ± 125 | 108,913 ± 136 |
| `learning` | 8,082 ± 53 | 8,904 ± 98 | 7,116 ± 87 | 107,808 ± 52 | 108,396 ± 58 | 106,568 ± 85 |
| `learning_no_owner` | 8,807 ± 105 | 9,590 ± 126 | 7,340 ± 323 | 108,588 ± 82 | 109,110 ± 153 | 106,919 ± 349 |
| `customers` | 7,560 ± 199 | 7,564 ± 247 | 3,883 ± 218 | 107,032 ± 210 | 107,055 ± 262 | 103,340 ± 200 |
| `founding` | 6,051 ± 402 | 6,617 ± 305 | 5,046 ± 347 | 105,997 ± 301 | 106,105 ± 313 | 104,518 ± 339 |
| `books_pf` | 1,233 ± 1,189 | 5,571 ± 782 | 3,740 ± 692 | 103,747 ± 731 | 105,570 ± 819 | 103,724 ± 685 |
| `books_owner_pf` | 892 ± 507 | 5,180 ± 81 | 5,095 ± 41 | 103,655 ± 346 | 104,706 ± 108 | 104,617 ± 88 |
| `types_pf` | 1.04 ± 2.3 | 5,269 ± 58 | 5,171 ± 108 | 103,001 ± 2 | 104,678 ± 80 | 104,624 ± 77 |
| `types_flat_pf` | 59.8 ± 121 | 5,315 ± 63 | 5,179 ± 90 | 103,049 ± 96 | 104,858 ± 81 | 104,715 ± 127 |
| `learning_pf` | 0.0242 ± 0.054 | 5,078 ± 72 | 4,490 ± 91 | 103,000 ± 0.054 | 104,511 ± 78 | 103,868 ± 97 |
| `learning_no_owner_pf` | 5,465 ± 143 | 6,553 ± 282 | 3,960 ± 70 | 105,506 ± 146 | 106,170 ± 283 | 103,614 ± 96 |
| `customers_pf` | 4,501 ± 129 | 5,130 ± 66 | 2,917 ± 118 | 104,475 ± 113 | 104,584 ± 69 | 102,324 ± 92 |
| `founding_pf` | 0.258 ± 0.58 | 4,757 ± 168 | 3,559 ± 110 | 103,000 ± 0.57 | 104,255 ± 148 | 102,999 ± 99 |

Fields: `credit.mean_loans`, `credit.mean_money_stock`.

- **The first rung raises mean loans** beyond the spread in 15 of 16 bases (computed), by 4,338 ±
  1,728 coins in `books_pf` and 5,268 ± 56 in `types_pf`: the banks are lending again. In the
  pooled bases and the two `_pf` bases with no dead months the step runs from 4.50 ± 159
  (`customers`, the one base inside the spread) to 3,787 ± 933 coins (`types_flat`).
  **Consistent with** fewer household write-offs, so more bank equity and room to lend.
- **The second rung lowers mean loans** beyond the spread in 14 of 16 bases and in none raises
  them (computed), by up to 3,681 ± 442 coins in `customers`. The money stock falls with them,
  almost one for one (`customers`: loans −3,681 ± 442, money −3,716 ± 443). **Consistent with**
  household loans that heads can no longer take in their first 12 months. The loans-to-money link
  is **mechanical**: bank loans create deposits.
- Over the eight pooled bases mean loans go from 6,889 ± 272 to 8,600 ± 265 and then 7,052 ± 204
  coins; over the `_pf` bases, from 1,519 ± 170 to 5,357 ± 132 and 4,264 ± 75.
- The top rung changes nothing: 0 in every step of every base.

## 4. Firm survival

**Plan B's targets** (`12-survival-b.md`) are 79.6 / 50.6 / 34.7% of new employer firms alive at 1
/ 5 / 10 years and an age-1 hazard of 2.03% a month. **13's** `founding_pf` reaches 63.5 / 42.3 /
32.5% and its `learning_pf` 49.7 / 35.8 / 29.5%, below the targets in both. No arm of the
ladder was set to bring survival to a number (spec, anti-goals).

**Employer firms at 1 / 5 / 10 years, rung 0 and the top rung:**

| base | rung 0, employer 12 / 60 / 120 m % | top rung, 12 / 60 / 120 m % | step 12 m | step 60 m | step 120 m |
|---|---|---|---|---|---|
| `books` | 56.5 ± 4.5 / 3.63 ± 1.5 / 0.252 ± 0.19 (n = 4) | 51.3 ± 4.1 / 4.51 ± 0.75 / 0.625 ± 0.072 | −5.17 ± 3.0 | 0.879 ± 1.2 | 0.352 ± 0.16 (n = 4) |
| `books_owner` | 98.4 ± 0.80 / 96.7 ± 1.1 / 90.9 ± 2.1 | 99.1 ± 0.40 / 96.6 ± 0.83 / 91.3 ± 0.96 | 0.719 ± 1.0 | −0.0591 ± 1.5 | 0.350 ± 2.6 |
| `types` | 98.7 ± 0.99 / 95.7 ± 1.7 / 93.8 ± 2.8 | 99.8 ± 0.46 / 97.9 ± 2.0 / 91.9 ± 2.0 | 1.05 ± 1.2 | 2.25 ± 3.5 | −1.85 ± 1.9 |
| `types_flat` | 99.0 ± 0.43 / 97.8 ± 0.60 / 94.1 ± 1.3 | 99.0 ± 0.74 / 96.1 ± 0.87 / 88.5 ± 3.0 | −0.0184 ± 0.80 | −1.77 ± 0.99 | −5.67 ± 3.2 |
| `learning` | 2.19 ± 0.33 / 0.792 ± 0.13 / 0.498 ± 0.069 | 1.84 ± 0.35 / 0.793 ± 0.13 / 0.508 ± 0.11 | −0.356 ± 0.25 | 0.00108 ± 0.040 | 0.00993 ± 0.054 |
| `learning_no_owner` | 2.77 ± 0.35 / 0.532 ± 0.074 / 0.177 ± 0.061 | 2.70 ± 0.59 / 0.550 ± 0.091 / 0.241 ± 0.096 | −0.0774 ± 0.55 | 0.0185 ± 0.096 | 0.0639 ± 0.12 |
| `customers` | 0.0621 ± 0.063 / 0.0186 ± 0.0095 / 0.0174 ± 0.0084 (n = 4) | 0.0494 ± 0.028 / 0.0225 ± 0.012 / 0.0210 ± 0.012 | −0.0127 ± 0.077 | 0.00385 ± 0.014 | 0.00510 ± 0.016 (n = 4) |
| `founding` | 22.0 ± 6.9 / 7.05 ± 2.6 / 4.93 ± 2.1 | 18.5 ± 6.3 / 6.35 ± 5.3 / 3.55 ± 4.2 | −3.51 ± 9.4 | −0.698 ± 7.4 | −1.38 ± 5.8 |

| base | rung 0, employer 12 / 60 / 120 m % | top rung, 12 / 60 / 120 m % | step 12 m | step 60 m | step 120 m |
|---|---|---|---|---|---|
| `books_pf` | 49.9 ± 2.2 / 5.90 ± 1.5 / 0.183 ± 0.16 (n = 3) | 46.8 ± 1.3 / 6.03 ± 0.66 / 0.657 ± 0.22 | −3.07 ± 2.8 | 0.127 ± 1.0 | 0.493 ± 0.20 (n = 3) |
| `books_owner_pf` | 99.3 ± 1.1 / 97.1 ± 1.8 / 89.3 ± 2.5 | 99.0 ± 0.078 / 97.5 ± 0.96 / 88.3 ± 1.9 | −0.236 ± 1.1 | 0.430 ± 1.5 | −1.02 ± 4.4 |
| `types_pf` | 99.6 ± 0.82 / 97.4 ± 1.9 / 92.1 ± 3.9 | 99.7 ± 0.57 / 97.6 ± 1.4 / 95.7 ± 2.6 | 0.114 ± 1.1 | 0.203 ± 2.1 | 3.58 ± 3.0 |
| `types_flat_pf` | 99.4 ± 0.43 / 98.2 ± 1.4 / 93.6 ± 3.1 | 99.4 ± 0.51 / 97.8 ± 2.6 / 88.9 ± 6.7 | 0.0828 ± 0.75 | −0.464 ± 2.3 | −4.74 ± 6.3 |
| `learning_pf` | 49.7 ± 3.8 / 35.8 ± 3.3 / 29.5 ± 3.1 | 41.0 ± 2.3 / 26.9 ± 2.6 / 19.4 ± 2.8 | −8.63 ± 3.5 | −8.82 ± 3.6 | −10.1 ± 4.1 |
| `learning_no_owner_pf` | 5.31 ± 0.32 / 1.34 ± 0.064 / 0.592 ± 0.062 | 4.52 ± 0.27 / 1.36 ± 0.13 / 0.582 ± 0.059 | −0.786 ± 0.37 | 0.0199 ± 0.13 | −0.00974 ± 0.11 |
| `customers_pf` | 1.30 ± 0.36 / 0.266 ± 0.040 / 0.126 ± 0.044 (n = 4) | 1.01 ± 0.25 / 0.152 ± 0.018 / 0.0907 ± 0.033 (n = 4) | −0.283 ± 0.26 | −0.114 ± 0.026 | −0.0401 ± 0.083 (n = 3) |
| `founding_pf` | 63.5 ± 8.3 / 42.3 ± 8.1 / 32.5 ± 10 | 54.7 ± 17 / 31.3 ± 13 / 18.0 ± 11 | −8.79 ± 15 | −10.9 ± 11 | −14.5 ± 8.1 |

Fields: `survival_employer_firms_12m`, `_60m`, `_120m`. The step is the top rung against rung 0
(= `_legal_uw_recap` − the base). Rung 0 equals 12's (pooled) and 13's (`_pf`) rows.

**Steps by rung, at 1 and 5 years:**

| base | `_legal` 12 m | `_legal` 60 m | `_legal_uw` 12 m | `_legal_uw` 60 m |
|---|---|---|---|---|
| `books` | −5.15 ± 2.7 | 0.325 ± 1.7 | −0.0209 ± 3.4 | 0.554 ± 1.2 |
| `books_owner` | 0.504 ± 1.0 | 0.509 ± 1.2 | 0.215 ± 0.19 | −0.568 ± 1.2 |
| `types` | 1.11 ± 1.1 | 2.41 ± 1.3 | −0.0537 ± 0.63 | −0.162 ± 2.3 |
| `types_flat` | 0.151 ± 1.1 | −0.317 ± 1.0 | −0.170 ± 1.1 | −1.45 ± 1.5 |
| `learning` | −0.298 ± 0.35 | 0.0657 ± 0.13 | −0.0581 ± 0.26 | −0.0646 ± 0.16 |
| `learning_no_owner` | −0.0296 ± 0.41 | 0.0106 ± 0.20 | −0.0478 ± 0.38 | 0.00794 ± 0.22 |
| `customers` | −0.00198 ± 0.028 | 0.00964 ± 0.0061 | −0.0108 ± 0.055 | −0.00580 ± 0.011 |
| `founding` | −2.70 ± 13 | 0.790 ± 6.4 | −0.811 ± 4.8 | −1.49 ± 3.6 |

| base | `_legal` 12 m | `_legal` 60 m | `_legal_uw` 12 m | `_legal_uw` 60 m |
|---|---|---|---|---|
| `books_pf` | −2.59 ± 2.0 | −0.388 ± 1.1 | −0.474 ± 2.0 | 0.515 ± 0.39 |
| `books_owner_pf` | −0.0700 ± 0.85 | 0.291 ± 1.7 | −0.166 ± 0.60 | 0.139 ± 1.6 |
| `types_pf` | −0.185 ± 1.3 | −0.0423 ± 3.3 | 0.299 ± 0.60 | 0.246 ± 3.2 |
| `types_flat_pf` | 0.414 ± 0.63 | −0.0786 ± 1.9 | −0.331 ± 0.90 | −0.386 ± 2.1 |
| `learning_pf` | −9.19 ± 7.4 | −9.99 ± 7.4 | 0.561 ± 4.8 | 1.17 ± 5.0 |
| `learning_no_owner_pf` | −0.431 ± 0.30 | −0.0859 ± 0.15 | −0.355 ± 0.27 | 0.106 ± 0.23 |
| `customers_pf` | 0.226 ± 0.77 | 0.0557 ± 0.12 | −0.510 ± 0.54 | −0.170 ± 0.12 |
| `founding_pf` | −4.80 ± 15 | −9.36 ± 11 | −3.99 ± 22 | −1.58 ± 11 |

**The ladder lowers survival beyond the seed spread in `learning_pf` at 1, 5 and 10 years and in
`founding_pf` at 10 years, and moves it inside the spread in the pooled `founding`.**

- **`founding_pf`**: 63.5 / 42.3 / 32.5% at rung 0, 54.7 / 31.3 / 18.0% at the top. The gap to the
  targets goes from 16.1 / 8.35 / 2.23 points to 24.9 / 19.3 / 16.7 (computed). The steps are
  −8.79 ± 15, −10.9 ± 11 and −14.5 ± 8.1 points, inside the seed spread at 1 and 5 years and
  beyond it at 10. Most of it comes at the first rung: −4.80 ± 15, −9.36 ± 11 and −13.7 ±
  6.5 points, the last beyond the spread; `_legal` is at 58.7 / 32.9 / 18.8%. The second rung
  gives −3.99 ± 22, −1.58 ± 11 and −0.785 ± 6.7, all inside it. The seeds differ widely: at the
  top rung 1-year survival is 72.5, 74.2, 39.5, 43.2 and 43.9% by seed. The first run, which
  counted the equity part of the debt draw as income, had a first-rung drop here; the second and
  third runs had none beyond the spread (note at the top), and this one has one at 10 years. The
  draw is part of `_income_last` at every rung (`_money_save_last_month`, with `owners` =
  `_draws`), and that income feeds household borrowing (smoothing trigger, debt cap, DSTI) with or
  without underwriting. So under the first build the equity part reached ordinary household
  borrowing at the first rung too. The size of that effect on survival is not isolated.
- **`learning_pf`**: 49.7 / 35.8 / 29.5% to 41.0 / 26.9 / 19.4%, gap 29.9 / 14.8 / 5.24 to 38.6 /
  23.7 / 15.3 (computed). The steps, −8.63 ± 3.5, −8.82 ± 3.6 and −10.1 ± 4.1, exceed the spread
  at all three horizons. All of it comes at the first rung (−9.19 ± 7.4, −9.99 ± 7.4 and −10.9 ±
  6.4, each beyond the spread); the second rung's steps are inside it (0.561 ± 4.8, 1.17 ± 5.0
  and 0.792 ± 4.4).
- **Across all 16 bases** the top rung lowers 1-year survival beyond the spread in six (`books`,
  `learning`, `books_pf`, `learning_pf`, `learning_no_owner_pf` and `customers_pf`) and raises it
  in none; at 5 years it lowers it in `types_flat`, `learning_pf` and `customers_pf` and raises it
  in none; at 10 years it lowers it in `types_flat`, `learning_pf` and `founding_pf` and raises it
  in `books` and `books_pf` (both from near zero, over four and three seeds) and in `types_pf`
  (3.58 ± 3.0) (computed from the per-seed steps). Everything else is inside the spread. Outside
  `learning_pf` and `founding_pf` the steps beyond the spread are at most 5.67 points, at 10 years
  in `types_flat` (−5.67 ± 3.2), and at most 5.17 at a year (`books`, −5.17 ± 3.0). The arms with
  near-total survival (`books_owner`, `types`, `types_flat` and their `_pf` versions) move by at
  most that 5.67 points.
- **The pooled `founding` does not rise toward its targets**: 22.0 / 7.05 / 4.93% to 18.5 /
  6.35 / 3.55%, steps of −3.51 ± 9.4, −0.698 ± 7.4 and −1.38 ± 5.8, all inside the spread. The
  first rung gives −2.70 ± 13 and 0.790 ± 6.4 points at 1 and 5 years, the second −0.811 ± 4.8 and
  −1.49 ± 3.6. The first run had risen to 35.5 / 19.6 / 15.0% with nearly all of it at the second
  rung; that rise was gone in the second run and is not in this one (note at the top),
  **consistent with** its having come from the equity part of the draw counting as income for
  underwriting (not isolated). `founding`'s seeds differ widely, and its nominal side is unstable
  (policy rate 25.3 ± 17% a year at rung 0 and 26.8 ± 7.9% at the top, as in 12).
- **Age-1 hazard**: `founding_pf` goes from 4.95 ± 0.68 to 6.56 ± 0.87% a month (step 1.61 ±
  0.24, beyond the spread), from 2.44 ± 0.34 to 3.23 ± 0.43 times the 2.03% target (computed).
  `learning_pf` goes from 1.09 ± 0.23 to 1.25 ± 0.32 (step 0.157 ± 0.32, inside the spread), from
  0.539 ± 0.11 to 0.617 ± 0.16 times the target. `learning_pf`'s hazard in the first year goes from
  6.84 ± 0.79 to 8.92 ± 0.62% a month (step 2.09 ± 0.72, beyond the spread).
- **Why is not isolated.** In the arms where 13's survival was highest and banks were dead
  (`learning_pf`, `founding_pf`), the first rung lets banks lend again. **Consistent with** firm
  credit returning and with it debt service, and with the guarantee making closure costlier; the
  exits by cause are in `exits` and are not traced here, and the ladder does not separate the
  banks' return from legal form and the guarantee. Public finance's survival gain in 13 was
  **tested** as the whole switch against the pooled arm, with banks dead in these arms. The
  top rung is the same arm with banks that lend. Its survival is lower beyond the spread in
  `learning_pf` (at all three horizons) and in `founding_pf` (at 10 years): **consistent with** a
  part of 13's gain in both having been owed to dead banks.
- **Does each rung move survival from the targets?** First rung: away in `learning_pf` at all
  three horizons and in `founding_pf` at 10 years (beyond the spread), and away in `founding_pf` at
  1 and 5 years inside it; away at 1 year in `books` and `books_pf` (beyond the spread). Second
  rung: no step beyond the spread at 1 or 5 years in any base; at 10 years `books_pf` falls by
  0.628 ± 0.36 points, from near zero. Third rung: no step.

## 5. Heads, the solo share and labour-force unemployment

**Firm heads, % of agents:**

| base | rung 0 | `_legal` | `_legal_uw` | step, top − rung 0 |
|---|---|---|---|---|
| `books` | 23.1 ± 2.2 | 24.1 ± 1.6 | 24.3 ± 1.4 | 1.26 ± 1.8 |
| `books_owner` | 57.5 ± 1.7 | 50.4 ± 1.2 | 51.2 ± 0.73 | −6.26 ± 2.3 |
| `types` | 62.8 ± 2.1 | 59.0 ± 1.3 | 59.8 ± 1.3 | −3.03 ± 2.5 |
| `types_flat` | 62.2 ± 1.3 | 48.2 ± 0.73 | 47.8 ± 0.70 | −14.4 ± 1.2 |
| `learning` | 9.71 ± 0.42 | 9.38 ± 0.21 | 9.33 ± 0.38 | −0.379 ± 0.34 |
| `learning_no_owner` | 8.50 ± 0.22 | 8.39 ± 0.22 | 8.56 ± 0.28 | 0.0548 ± 0.19 |
| `customers` | 12.9 ± 0.20 | 12.3 ± 0.87 | 13.0 ± 0.51 | 0.0297 ± 0.67 |
| `founding` | 17.6 ± 1.5 | 17.1 ± 2.6 | 17.6 ± 2.6 | 0.0378 ± 3.4 |
| `books_pf` | 17.6 ± 1.1 | 18.4 ± 0.66 | 18.9 ± 0.48 | 1.32 ± 0.79 |
| `books_owner_pf` | 47.6 ± 3.0 | 41.4 ± 1.0 | 40.8 ± 1.2 | −6.74 ± 3.3 |
| `types_pf` | 55.2 ± 1.6 | 49.7 ± 1.7 | 49.3 ± 1.5 | −5.91 ± 1.2 |
| `types_flat_pf` | 53.1 ± 1.2 | 39.7 ± 0.54 | 38.8 ± 0.66 | −14.3 ± 1.7 |
| `learning_pf` | 43.7 ± 0.60 | 34.6 ± 1.5 | 34.8 ± 0.89 | −8.92 ± 0.58 |
| `learning_no_owner_pf` | 7.51 ± 0.15 | 7.62 ± 0.086 | 7.64 ± 0.20 | 0.135 ± 0.29 |
| `customers_pf` | 9.94 ± 0.89 | 10.4 ± 1.1 | 9.84 ± 0.76 | −0.0999 ± 0.68 |
| `founding_pf` | 33.0 ± 3.8 | 21.5 ± 2.0 | 23.8 ± 3.5 | −9.26 ± 2.6 |

**Solo share of firms %:**

| base | rung 0 | `_legal` | `_legal_uw` | step, top − rung 0 |
|---|---|---|---|---|
| `books` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `books_owner` | 56.5 ± 1.2 | 29.4 ± 3.1 | 30.7 ± 3.1 | −25.8 ± 3.9 |
| `types` | 86.5 ± 1.0 | 81.7 ± 0.85 | 81.8 ± 1.1 | −4.64 ± 1.2 |
| `types_flat` | 66.2 ± 1.4 | 26.3 ± 1.8 | 25.7 ± 1.8 | −40.6 ± 2.5 |
| `learning` | 2.01 ± 0.55 | 1.76 ± 0.58 | 1.90 ± 0.63 | −0.103 ± 0.49 |
| `learning_no_owner` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `customers` | 0.524 ± 0.68 | 0.788 ± 0.91 | 0.716 ± 0.16 | 0.192 ± 0.53 |
| `founding` | 79.4 ± 2.0 | 79.2 ± 3.6 | 79.0 ± 4.9 | −0.375 ± 6.2 |
| `books_pf` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `books_owner_pf` | 61.6 ± 3.4 | 25.1 ± 3.8 | 25.0 ± 2.5 | −36.6 ± 3.4 |
| `types_pf` | 87.7 ± 1.1 | 80.9 ± 1.9 | 80.4 ± 1.3 | −7.34 ± 1.9 |
| `types_flat_pf` | 72.2 ± 1.0 | 23.8 ± 1.7 | 22.5 ± 0.45 | −49.7 ± 1.4 |
| `learning_pf` | 80.7 ± 0.27 | 67.6 ± 2.3 | 66.9 ± 1.1 | −13.8 ± 1.1 |
| `learning_no_owner_pf` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `customers_pf` | 36.9 ± 5.0 | 37.7 ± 5.6 | 31.0 ± 3.6 | −5.93 ± 1.6 |
| `founding_pf` | 87.2 ± 1.2 | 85.5 ± 1.4 | 86.4 ± 0.71 | −0.789 ± 1.1 |

**Labour-force u %:**

| base | rung 0 | `_legal` | `_legal_uw` | step, top − rung 0 |
|---|---|---|---|---|
| `books` | 15.0 ± 0.32 | 15.4 ± 0.53 | 15.5 ± 0.45 | 0.516 ± 0.60 |
| `books_owner` | 10.4 ± 0.47 | 6.61 ± 0.26 | 6.52 ± 0.27 | −3.84 ± 0.67 |
| `types` | 9.45 ± 0.33 | 9.20 ± 0.25 | 9.35 ± 0.40 | −0.0974 ± 0.36 |
| `types_flat` | 10.3 ± 0.32 | 6.90 ± 0.12 | 6.94 ± 0.22 | −3.37 ± 0.34 |
| `learning` | 14.2 ± 0.84 | 13.8 ± 0.44 | 13.9 ± 0.50 | −0.323 ± 1.0 |
| `learning_no_owner` | 17.0 ± 1.2 | 17.0 ± 0.70 | 16.7 ± 0.78 | −0.352 ± 1.6 |
| `customers` | 29.8 ± 1.6 | 29.6 ± 3.2 | 31.6 ± 2.6 | 1.79 ± 4.2 |
| `founding` | 39.3 ± 2.4 | 42.0 ± 2.9 | 39.8 ± 3.0 | 0.548 ± 2.0 |
| `books_pf` | 11.1 ± 0.76 | 12.2 ± 0.61 | 12.7 ± 0.38 | 1.65 ± 0.97 |
| `books_owner_pf` | 8.27 ± 0.18 | 4.29 ± 0.24 | 4.33 ± 0.15 | −3.93 ± 0.16 |
| `types_pf` | 5.77 ± 0.16 | 5.73 ± 0.21 | 5.88 ± 0.19 | 0.110 ± 0.29 |
| `types_flat_pf` | 7.47 ± 0.24 | 4.49 ± 0.21 | 4.58 ± 0.17 | −2.89 ± 0.15 |
| `learning_pf` | 6.82 ± 0.22 | 7.12 ± 0.18 | 7.15 ± 0.24 | 0.326 ± 0.40 |
| `learning_no_owner_pf` | 12.3 ± 0.35 | 12.7 ± 0.55 | 12.2 ± 0.21 | −0.0587 ± 0.53 |
| `customers_pf` | 15.5 ± 1.4 | 17.1 ± 2.3 | 15.6 ± 1.3 | 0.120 ± 1.4 |
| `founding_pf` | 15.6 ± 1.3 | 21.4 ± 2.3 | 24.1 ± 2.6 | 8.51 ± 2.0 |

Fields: `heads_share`, `solo_share`, `labour_force_u`. The step is the top rung against rung 0.

**Heads and the solo share fall where owners work, and u falls with them in four of those arms
and rises in `founding_pf`.**

- **Heads** fall beyond the spread at the first rung in nine bases, all with a working owner:
  `books_owner` by 7.04 ± 2.6, `types` by 3.83 ± 2.3, `types_flat` by 14.0 ± 1.4, `learning` by
  0.326 ± 0.31, `books_owner_pf` by 6.15 ± 2.2, `types_pf` by 5.56 ± 2.5, `types_flat_pf` by
  13.5 ± 1.1, `learning_pf` by 9.14 ± 1.6 and `founding_pf` by 11.5 ± 1.9 points. Over the ladder
  they fall by up to 14.4 points (`types_flat`). At the first rung heads rise beyond the spread in
  `books_pf` (0.808 ± 0.70) and `learning_no_owner_pf` (0.112 ± 0.10), and the other five steps
  are inside it. The second rung adds nothing beyond the spread in the heads share, except +0.509 ±
  0.30 points in `books_pf`.
- **The solo share falls the same way**, by 27.0 to 48.5 points in `books_owner`, `types_flat`,
  `books_owner_pf` and `types_flat_pf`, and by 13.1 in `learning_pf`, at the first rung. In
  `types_pf` and `types` it falls by 6.85 ± 2.2 and 4.74 ± 1.1, and in `founding_pf` by 1.65 ±
  0.49. The second rung moves no solo share beyond the spread.
- **Labour-force u falls** in `books_owner` and `types_flat`, by 3.74 ± 0.56 and 3.41 ± 0.39
  points at the first rung, and in the `_pf` versions by 3.98 ± 0.30 and 2.98 ± 0.28. It rises in
  `founding_pf` by 5.78 ± 3.5 at the first rung (8.51 ± 2.0 over the ladder, from 15.6 to 24.1%,
  beyond the spread), in `books_pf` by 1.14 ± 1.0 (1.65 ± 0.97 over the ladder), in `learning_pf`
  by 0.296 ± 0.18, and in the pooled `founding` by 2.72 ± 2.3, which the second rung undoes
  (0.548 ± 2.0 over the ladder, inside the spread).
- **Mechanism not isolated.** The first rung changes how a head pays its household debt and
  whether the owner's money backs the firm's bank debt at closure. **Consistent with** two
  readings: a head that used to default on its household loan and keep the cash now must pay,
  and some of its firms close; or the guarantee makes closing costlier for solo owners. The JSON
  has neither measure. In `founding_pf` heads fall by 11.5 ± 1.9 points at the first rung while
  survival falls beyond the spread only at 10 years (section 4), and the JSON does not say which
  reading holds.
- **The heads and solo benchmarks**: 13 found `founding_pf` heads at 36.9% of the employed against
  10–15%, and solo at 87.2% against about 80%. At the top rung heads are 23.8 ± 3.5% of agents
  (from 33.0 ± 3.8) and workers 57.7 ± 2.0% (1.28 ± 2.6 points above rung 0), so heads fall as a
  share of the employed too; the trace does not recompute heads ÷ (heads + workers) per seed at
  the top rung, and the benchmark comparison is not restated. The solo share moves by −0.789 ±
  1.1 points, inside the spread, to 86.4 ± 0.71%. Both are by-products of the ladder, not its
  targets.

## 6. The public-finance measures under the top rung

Targets and `rung 0` figures are those of 13. The top rung, in the eight `_pf` bases:

| measure | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|
| UI % of GDP | 5.01 ± 0.22 | 0.938 ± 0.049 | 1.28 ± 0.064 | 1.04 ± 0.042 | 1.68 ± 0.061 | 3.55 ± 0.10 | 2.21 ± 0.11 | 4.45 ± 0.46 |
| assistance % of GDP | 0.215 ± 0.029 | 0.0112 ± 0.0015 | 0.00492 ± 0.00056 | 0.0110 ± 0.0014 | 0.0366 ± 0.0047 | 0.0982 ± 0.0062 | 0.324 ± 0.036 | 0.772 ± 0.13 |
| public wages % of GDP | 13.6 ± 0.100 | 12.3 ± 0.14 | 13.0 ± 0.038 | 13.0 ± 0.080 | 13.1 ± 0.020 | 13.3 ± 0.10 | 13.8 ± 0.17 | 12.5 ± 0.080 |
| purchases % of GDP | 13.5 ± 0.16 | 14.5 ± 0.16 | 13.2 ± 0.039 | 14.1 ± 0.083 | 13.0 ± 0.048 | 12.6 ± 0.054 | 12.7 ± 0.14 | 11.7 ± 0.32 |
| public employment % of jobs | 17.3 ± 0.077 | 28.4 ± 0.45 | 31.4 ± 0.86 | 28.6 ± 0.32 | 26.2 ± 0.36 | 19.2 ± 0.22 | 27.2 ± 0.92 | 28.2 ± 0.94 |
| replacement gross % | 49.4 ± 0.065 | 49.3 ± 0.041 | 49.4 ± 0.034 | 49.4 ± 0.025 | 49.4 ± 0.016 | 49.3 ± 0.012 | 49.1 ± 0.041 | 49.3 ± 0.096 |
| replacement net % | 50.2 ± 0.35 | 50.3 ± 0.14 | 50.1 ± 0.14 | 50.1 ± 0.088 | 50.1 ± 0.084 | 50.0 ± 0.029 | 50.5 ± 0.060 | 50.1 ± 0.097 |
| shortfall months | 0.400 ± 0.89 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0.400 ± 0.55 | 0.600 ± 0.89 | 2.20 ± 1.6 |
| treasury % of money | 5.69 ± 0.29 | 7.03 ± 0.091 | 6.48 ± 0.068 | 6.79 ± 0.045 | 6.21 ± 0.046 | 5.77 ± 0.048 | 6.96 ± 0.11 | 6.68 ± 0.36 |

Steps, top rung against rung 0:

| measure | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|
| UI % of GDP | 0.873 ± 0.47 | −0.708 ± 0.12 | 0.225 ± 0.064 | −0.276 ± 0.055 | 0.314 ± 0.096 | −0.0480 ± 0.23 | 0.0424 ± 0.034 | 2.73 ± 0.33 |
| assistance % of GDP | 0.0587 ± 0.047 | 0.00759 ± 0.0015 | 0.00247 ± 0.00035 | 0.00915 ± 0.0016 | 0.0164 ± 0.0044 | 0.0165 ± 0.0097 | 0.0228 ± 0.040 | 0.336 ± 0.12 |
| public wages % of GDP | 0.102 ± 0.16 | 1.28 ± 0.44 | 0.168 ± 0.14 | 1.54 ± 0.35 | 0.128 ± 0.12 | −0.0311 ± 0.12 | −0.222 ± 0.19 | −0.556 ± 0.069 |
| purchases % of GDP | −0.248 ± 0.30 | −0.112 ± 0.48 | −0.246 ± 0.071 | −0.512 ± 0.33 | −0.0460 ± 0.17 | −0.0154 ± 0.084 | −0.0330 ± 0.14 | −1.44 ± 0.35 |
| public employment % of jobs | −0.198 ± 0.24 | −2.14 ± 1.1 | −5.30 ± 0.76 | −6.65 ± 0.77 | −4.65 ± 0.33 | −0.420 ± 0.31 | −1.90 ± 1.3 | −5.98 ± 1.1 |
| replacement gross % | 0.00112 ± 0.046 | 0.00257 ± 0.020 | 0.0308 ± 0.044 | 0.182 ± 0.069 | 0.00589 ± 0.043 | −0.00226 ± 0.051 | 0.0382 ± 0.031 | −0.0167 ± 0.11 |
| replacement net % | −0.157 ± 0.22 | 0.971 ± 0.23 | 0.601 ± 0.17 | 1.10 ± 0.16 | −0.196 ± 0.10 | 0.0252 ± 0.093 | 0.126 ± 0.065 | −0.258 ± 0.075 |
| shortfall months | 0.400 ± 0.89 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0 ± 0 | 0.200 ± 0.45 | −0.200 ± 0.84 | 2.00 ± 1.6 |
| treasury % of money | −0.231 ± 0.20 | 0.383 ± 0.19 | −0.137 ± 0.079 | 0.222 ± 0.14 | −0.107 ± 0.093 | −0.0157 ± 0.084 | −0.208 ± 0.30 | −0.442 ± 0.50 |

Fields: `public_shares.*`. The pool's narrative form follows from the pool identity, exact every
month of every run at every rung (`pool_exact`); no gap of it is reported (outside review of
2026-12-09).

- **UI's share of GDP** moves by −0.708 ± 0.12 to +2.73 ± 0.33 points. It is inside the 0.5–1%
  reference only in `books_owner_pf` (0.938 ± 0.049, from 1.65 at rung 0). `types_flat_pf` is
  just above it (1.04 ± 0.042, from 1.32) and `types_pf` moves away from it (1.28 ± 0.064, from
  1.05). It is 4.45 ± 0.46% in `founding_pf` and 5.01 ± 0.22% in `books_pf`. The JSON has no
  layoff count, so the rise in `founding_pf` (2.73 ± 0.33, from 1.72) is not explained here; it
  comes with the rise in its labour-force unemployment (section 5).
- **Assistance** stays far below 1% of GDP: at most 0.772 ± 0.13% (`founding_pf`).
- **Public employment** falls beyond the spread in seven arms, by 0.420 to 6.65 points (not in
  `books_pf`, −0.198 ± 0.24). The share is inside 15–20% only in `books_pf` (17.3 ± 0.077) and
  `learning_no_owner_pf` (19.2 ± 0.22), as at rung 0.
- **The replacement rates barely move**: 49.1 to 49.4% gross and 50.0 to 50.5% net, with steps
  of at most 0.182 points gross and 1.10 net (**mechanical**: built in at 0.5 of the lost wage).
- **Government consumption** (public wages plus purchases) is 24.2 ± 0.33 to 27.1 ± 0.18% of GDP
  (computed), from 25.7 to 27.3 at rung 0. In `founding_pf` it falls from 26.2 ± 0.16 to 24.2 ±
  0.33, with purchases down by 1.44 ± 0.35 and public wages down by 0.556 ± 0.069 points.
- **Shortfalls** stay rare: 2.20 ± 1.6 months of 240 in `founding_pf` against 0.200 ± 0.45 at rung
  0 (step 2.00 ± 1.6, beyond the spread), and at most 0.600 elsewhere (`customers_pf` 0.600 ±
  0.89). The treasury stays 5.69 to 7.03% of money and never below 0 (`treasury_nonnegative`).
- **The pool**: profit falls beyond the spread in seven of the eight arms (not in `books_pf`,
  −874 ± 941), most in `learning_pf` (−3,808 ± 190), `founding_pf` (−3,714 ± 638) and
  `types_flat_pf` (−3,711 ± 578), and the margin falls by up to 13.7 points. Non-owners dissave
  less beyond the spread in four arms (`books_owner_pf`, `types_pf`, `types_flat_pf` and
  `learning_pf`, +711 to +1,095 coins a month), and owner spending falls beyond it in six (−559 to
  −2,463, not in `books_pf` or `books_owner_pf`); the cause is not isolated.

| measure | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|
| profit | 9,442 ± 918 | 27,846 ± 394 | 29,256 ± 665 | 27,171 ± 205 | 24,078 ± 380 | 13,706 ± 162 | 22,622 ± 419 | 25,043 ± 398 |
| owner spending | 2,936 ± 344 | 13,804 ± 310 | 15,631 ± 442 | 13,846 ± 171 | 12,129 ± 213 | 5,552 ± 257 | 13,561 ± 267 | 15,115 ± 425 |
| investment | 3,026 ± 300 | 6,547 ± 119 | 5,956 ± 64 | 5,925 ± 57 | 5,562 ± 74 | 3,749 ± 159 | 2,781 ± 200 | 2,949 ± 517 |
| non-owner net saving | 1,875 ± 219 | −383 ± 71 | −1,153 ± 118 | −454 ± 64 | −234 ± 79 | 1,080 ± 67 | −614 ± 269 | −1,826 ± 293 |
| capitalist revenue | 34,177 ± 3,405 | 42,986 ± 159 | 43,072 ± 224 | 42,981 ± 110 | 41,142 ± 165 | 37,665 ± 91 | 38,732 ± 205 | 39,029 ± 539 |
| margin % | 27.6 ± 0.43 | 64.8 ± 0.71 | 67.9 ± 1.2 | 63.2 ± 0.45 | 58.5 ± 0.72 | 36.4 ± 0.47 | 58.4 ± 1.3 | 64.2 ± 1.1 |
| policy rate %/yr | 2.73 ± 1.6 | 1.16 ± 0.11 | 0.938 ± 0.046 | 1.06 ± 0.10 | 1.25 ± 0.18 | 1.97 ± 0.23 | 4.53 ± 0.52 | 5.19 ± 1.4 |
| mean price | 54.9 ± 6.9 | 39.2 ± 0.12 | 38.9 ± 0.17 | 39.2 ± 0.091 | 39.0 ± 0.11 | 52.0 ± 0.68 | 57.9 ± 3.1 | 59.5 ± 4.9 |

| measure | `books_pf` | `books_owner_pf` | `types_pf` | `types_flat_pf` | `learning_pf` | `learning_no_owner_pf` | `customers_pf` | `founding_pf` |
|---|---|---|---|---|---|---|---|---|
| profit | −874 ± 941 | −1,296 ± 916 | −2,845 ± 558 | −3,711 ± 578 | −3,808 ± 190 | −683 ± 226 | −1,698 ± 801 | −3,714 ± 638 |
| owner spending | −99.9 ± 478 | −653 ± 667 | −1,636 ± 389 | −2,463 ± 434 | −2,129 ± 136 | −559 ± 360 | −1,687 ± 757 | −1,610 ± 443 |
| investment | −327 ± 495 | −425 ± 92 | −414 ± 25 | −493 ± 97 | −688 ± 105 | 25.3 ± 292 | 414 ± 265 | −1,044 ± 524 |
| non-owner net saving | 80.0 ± 187 | 711 ± 118 | 737 ± 112 | 1,095 ± 104 | 951 ± 107 | 30.0 ± 64 | 266 ± 307 | 168 ± 233 |
| capitalist revenue | −1,763 ± 3,116 | 2,723 ± 309 | 322 ± 283 | 2,826 ± 199 | −185 ± 247 | −767 ± 154 | −1,003 ± 190 | −1,412 ± 1,112 |
| margin % | −1.07 ± 0.25 | −7.60 ± 2.2 | −7.17 ± 0.84 | −13.7 ± 1.1 | −8.95 ± 0.45 | −1.05 ± 0.69 | −2.80 ± 2.1 | −6.94 ± 1.5 |
| policy rate %/yr | −0.0577 ± 3.6 | 0.185 ± 0.073 | −0.0956 ± 0.19 | 0.155 ± 0.057 | −0.0319 ± 0.25 | 0.183 ± 0.34 | −1.000 ± 1.1 | 1.30 ± 1.4 |
| mean price | 0.420 ± 6.4 | 0.914 ± 0.34 | −0.349 ± 0.36 | 1.77 ± 0.12 | −0.518 ± 0.36 | −1.13 ± 0.71 | −6.68 ± 3.1 | 6.43 ± 4.1 |

Fields: `pool.*`, `policy_rate`, `mean_price`.

## 7. Built in against genuine

**Built in (true by the rules or by definition):**

- **The three rules**: the form follows the staff (sole proprietor with no staff, company with
  staff); a company's draw is bounded by the payroll and debt-service test and the balance-sheet
  test; every owner's closure guarantee covers the firm's bank debt out of its money net of its
  household debt; a head with a firm under 12 months old gets no household loan; the
  recapitalisation amount. No parameter was chosen to bring failures, survival or heads to a
  number (spec, anti-goals).
- **Exact accounting** at every rung: all eight checks true, the pool identity among them (the
  pool's narrative form follows from it).
- **The off switches**: rung 0 equals `public_finance.json` and plan B's rows.
- **Failures at 0 from the first rung on** is a result of the rules, not of tuning, but the
  zero is the model's, not a measure of realism (below).
- **The booking of the debt draw**: the part from undrawn profit is income, the part from equity
  is a return of capital (spec amendment of 2026-12-06). Not a tuned value.
- **The equality of `_legal_uw` and `_legal_uw_recap`** follows from no failure occurring: the
  new bail-in only acts at one.

**Genuine (behaviour, against references):**

- **Failures**: 0 in 240 runs at rungs 1 to 3, against about 24 expected at the calm-time
  reference (computed); 108 ± 89 in `founding_pf` at rung 0 against 0.200 ± 0.45 episodes.
- **Repeat failures**: 94.7 ± 2.9% of public-finance failures at rung 0.
- **Bank credit under public finance**: three `_pf` arms (`learning_pf`, `types_pf`,
  `founding_pf`) were credit-dead for the whole window in at least four seeds, and in 239 of 240
  months in the fifth where there was one.
- **Write-offs**: the household share of write-offs from 91.9% and 92.5% to 40.9% and 42.4%;
  firm write-offs up beyond the spread in 13 of 16 bases.
- **Survival**: `founding_pf` 54.7 / 31.3 / 18.0% against 79.6 / 50.6 / 34.7%, moving away from
  the targets by 8.79 to 14.5 points, beyond the spread at 10 years; `learning_pf` 41.0 / 26.9 /
  19.4%, moving away by 8.63 to 10.1 points, beyond the spread at all three horizons.
- **Heads, solo share and u**: heads down by up to 14.4 points, solo down by up to 49.7, u up by
  8.51 in `founding_pf`.
- **UI, assistance and the public share of jobs**: as in 13, outside their references except
  in the cases named in section 6.
- **The pool's terms**: profit lower in all eight `_pf` arms, beyond the spread in seven.

## 8. Limits

- **No sale to a healthy bank.** The real default for small US banks is purchase and assumption, the
  FDIC's most common and preferred resolution method (FDIC Resolutions Handbook). The several-banks
  design chose it for layer 3 and did not build it (`2026-11-24-several-banks-design.md`, decision 6
  and layers 3–4). It moves deposits, loans and footprints between banks and needs its own plan.
  This ladder completes the bail-in path the model already runs.
- **A step-4 debt draw counts as income only for the part from undrawn profit.** Under `legal_form`
  the draw that meets a household instalment (`_owner_debt_draw`) comes out of the undrawn profit
  first, then out of the owner's equity. Only the profit part enters `_draws` and the "draws" term,
  and so the owner's income for household credit at every rung (`_income_last`), its verified income
  under self-employed underwriting, `SurvivalRecord.draws` and `owner_sacrifice`. The equity part is
  a return of capital, booked as the firm-cash term "equity_returned" (spec section 1, "How the draw
  is booked", and the Amendment of 2026-12-06). Every run since the first uses that rule; the first
  run counted the whole draw as income, and several findings changed (the list at the top). The
  split follows the order profit-then-equity; no other split was tried.
- **Legal form follows the staff.** A firm with staff is a company and one without is a sole
  proprietor, each month. Real firms incorporate once; the model has no incorporation decision
  and a firm can change form as its staff changes. The solo share is the share of sole
  proprietors by construction.
- **Every company's bank debt is guaranteed.** The model's firms are small, owner-managed and
  bank-financed, and the bank has no other collateral it can value. In the Fed's Small Business
  Credit Survey 59% of firms with debt gave a personal guarantee; the 41% without are left out.
  A sweep could draw the guarantee per firm at 0.59. The guarantee is also switched together
  with legal form at the first rung, and the two are not separated.
- **The recapitalising bail-in is untested by events in the ladder.** No bank fails from `_legal`
  on, so the ladder never triggers the switch. The slow test
  `test_organic_failures_recapitalise_keeps_banks_lending` (`tests/test_recap_bail_in.py`) runs
  `books_pf` at rung 0 (no `legal_form`), 120 months at the quick size, under "loss" and
  "recapitalise". Banks fail organically under both. Under recapitalise every failure is a fresh
  episode, there is no credit-dead month, zero-equity bank-months are under a tenth of those under
  "loss", and the identities are exact; it shows the switch keeping banks lending in that run. It
  is one run per rule at the quick size, outside this JSON. A recapitalised bank lends again and can
  fail again, so the switch is not expected to lower failures or episodes; it keeps a failed bank
  lending. A run at full size with the first rung off and the third rung on is not in this ladder.
- **The ladder is cumulative.** Each rung is measured against the previous one, so a switch is
  never tested alone, and the first rung already removes the failures. Whether
  `self_employed_underwriting` or the recapitalising bail-in would remove them without legal
  form is not known.
- **Zero failures is below the reference.** About 24 failures are expected over 240 runs by the
  calm-time reference (computed), and none occur. The banks are not stressed in any run from the
  first rung on. This is reported, not tuned.
- **Dead banks in 13.** The public-finance results of 13 for `types_pf`, `types_flat_pf`,
  `learning_pf` and `founding_pf` were measured with credit-dead banks (section 2). 13's
  section 4 and its summary lines are restated accordingly.
- **Survival falls in `learning_pf` and `founding_pf`, and the heads share is lower in the
  working-owner arms.** Both move away from the plan B targets, `learning_pf` beyond the seed
  spread at every horizon and `founding_pf` beyond it at 10 years (section 4). A fixed operating
  cost, the user's open decision in 13, is still not in the model.
- **Write-offs are sums of a few events.** With five seeds and one or two large defaults a
  run, many write-off steps are inside the spread (for example `books_pf` household write-offs).
- One size, one length, five seeds, 5 banks.

**What the ladder achieves.**

- Every identity stays exact at every rung, and the switches off equal public finance's rows at
  full size.
- Bank failures, episodes, zero-equity months and credit-dead months fall to 0 in all 16 bases.
- Household write-offs fall and firm write-offs rise where banks lend, the substitution the spec
  expects.
- The public-finance arms that had no bank credit now lend.

**What it does not achieve.**

- It does not show that the recapitalising bail-in works: no bank fails.
- Employer survival in `learning_pf` and `founding_pf` falls further below the plan B targets once
  banks lend, and labour-force unemployment in `founding_pf` rises by 8.51 points. The ladder
  cannot say which of its rules does it, since the first rung switches legal form and the
  guarantee together.

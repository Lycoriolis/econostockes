# Capital, plan A: measurement, the exit rule and capital from internal funds

Every measured number below comes from `results/capital_a.json`, written by `uv run python -m
experiments.capital_a --workers 8 --out results` at commit a40b71b, after the audit fixes of 977a0c6
and the fixes of an outside review (the first note below; 1,000 agents, 10 nodes, 360 months with
the first 120 discarded, `size`; seeds 0 to 4, `seeds`; 17 arms of five seeds each plus five runs of
the base with `capital=None`, one per seed, 90 runs in all, `run_seconds`; wall time 900 s,
`wall_time_s`). `results/` is git-ignored, so the command regenerates it; the runs are
deterministic. Where a number is not a field of the JSON but is computed from its fields, the text
says "computed" and gives the method.

**Re-run on 2026-12-09 after fixes 3.1 and 3.3 of the outside review.** An outside review of the
code found two errors in the model's books that this experiment could reach. Fix 3.1: step 1c booked
the whole coins of each month's write-down and dropped the rest, so wear under a coin a month never
became a cost, and an order that bought no unit was never one either. Each head now carries its
unbooked milli-coins from month to month, and the coins of an order that buys no unit become the
next month's wear. Fix 3.3 takes a bail-in cut of a books firm's cash out of its undrawn profit; no
arm here keeps firm books, so only 3.1 applies. Both commands were run again at commit a40b71b, and
every number below and every statement about the seed spread were derived again from the new JSON.
Against the 2026-12-08 run (its figures are quoted only in this note):

- The arms that never order a unit are identical in every field but the new `mean_unit_price`
  (computed by comparing the two JSON files leaf by leaf): the four without capital (`base`,
  `steady`, `exit`, `exit_steady`), with their diagnostics and their two variants, and
  `capital_capital_bonus_0.25`, whose gate never passes. The other 12 arms moved. All four checks
  are still true, and no bank fails in an arm with capital.
- The levels move little. In `capital`, survival at 12 months was 23.1 ± 0.29% and is 22.9 ± 0.50%,
  the employer reading 17.6 ± 0.30% and 17.5 ± 0.59%, and capital 0.143 ± 0.021 months of output and
  0.143 ± 0.015.
- **Findings:** results now outside their previous seed spread (the new mean more than one previous
  sd from the old one). None is isolated, since fix 3.1 changes the books of every firm that holds
  or orders capital at once. Steady production holds about half as much capital again: in
  `capital_steady`, capital rose from 0.0128 ± 0.0014 to 0.0187 ± 0.0067 months of output, installed
  units from 6.46 ± 0.79 to 9.48 ± 3.4, firm-years with capital from 64.8 ± 3.8 to 86.6 ± 27, and
  used units sold from 136 ± 25 to 181 ± 51 (section 4). In `capital`, survival at 60 months rose
  from 0.702 ± 0.037% to 0.743 ± 0.035% (the employer reading from 0.411 ± 0.015% to
  0.473 ± 0.077%), and the hazard of the lowest net-worth decile from 26.6 ± 0.32% to 27.1 ± 0.29%.
  In `capital_last_worker`, firm-years with capital fell from 1,775 ± 27 to 1,724 ± 37 and the firm
  default rate rose from 4.31 ± 0.27% to 4.59 ± 0.45% per loan-month. Among the sweeps, slower wear
  (`depreciation` 0.005) raised survival at 12 months from 22.8 ± 0.33% to 23.2 ± 0.24%, and
  `exit_patience` 3 lowered the median life from 3.80 ± 0.45 to 3.20 ± 0.45 months. The rest are
  moves of one to two previous sds in dormant shares, hazards by net-worth decile and the gate's
  pass share.
- Wording that changed with the spread. `capital` − `exit` raised the employer reading narrowly
  beyond its spread (0.763 ± 0.69 points) and now leaves it inside (0.656 ± 1.1, section 4). Its
  steps in the firm default rate (−0.544 ± 0.69 points before, −0.713 ± 0.47 now) and in price drift
  (0.0143 ± 0.081 before, 0.0514 ± 0.037 now) were inside the spread and are beyond it (section 5).
  Slower wear lowered survival at 12 months narrowly beyond the spread (−0.227 ± 0.22 points) and
  now raises it inside it (0.342 ± 0.46, section 7). Two comparisons change sign inside the spread:
  `dormancy_max` 24's step in the employer reading (−0.0313 ± 0.72 points before, 0.0347 ± 0.84
  now), and the 120+ hazard bin of `capital` against its 60–120 bin (0.759 ± 3.3 points above it
  before, 0.504 ± 3.1 below now; computed, seed-paired from `rows`), so section 4 no longer calls
  the oldest bin no lower. Size by age in `capital` rises to 2.59 staff at 60–120 months (2.33
  before), +84% against the benchmark's +300% (+65% before).
- The diagnostics and variants of the three arms with capital were run again on the same commit. The
  budget is still 0 in 98.3% of the firm-months that want units. Without the reserve, capital
  reaches 3.16 months of output on seed 0 (2.88 before), 21 times the seed's capital (22 before);
  without the growth cap it is 0.109 months against 0.149 (0.128 against 0.133 before), lower rather
  than higher.
- The rows now also carry `mean_unit_price`, the coins paid per unit sold (finding 3.2 of the
  review): 45.3 ± 0.11 in `capital` against a price level (`mean_price`) of 48.1 ± 0.19. This
  document still prices units at the price level, so its unit costs (25 × `mean_price`) are about 6%
  above the coins a unit sells for.

**Re-run on 2026-12-08 after the audit fixes.** Kept as written then: its present-tense figures are
those of the 2026-12-08 run, which the re-run above replaces. The audit fixes of commit 977a0c6
changed the banking and credit code under every arm of this experiment. It was run again and this
document rewritten from the new JSON; every statement about what is inside or beyond the seed spread
was derived again from the new numbers. Against the previous run (before the audit fixes; not kept
in this JSON, its figures are quoted only in this note):

- No arm is row-identical to the previous run (computed by comparing the two JSON files' rows). All
  four checks are still true.
- The levels move little. Survival at 12 months was 3.26 ± 0.22% in `base` and is 3.11 ± 0.066%,
  25.2 ± 0.52% in `exit` and 24.6 ± 0.67%, 23.0 ± 0.17% in `capital` and 23.1 ± 0.29%. Capital in
  `capital` was 0.137 ± 0.024 months of output and is 0.143 ± 0.021.
- One bank now fails, in `steady` at seed 1; before, no bank failed in any arm (section 5). `steady`
  no longer has a firm at risk at 60 months in any seed (it had one seed), and `exit` has a
  120-month survival in three seeds instead of five.
- The two sweep arms that shut the return gate were identical in every field but the gate's own
  readings, and neither bought a unit. With `depreciation` 0.018 a few units are now bought on seeds
  0 and 4, so the two arms differ there (section 7).
- Wording that changed with the spread. Under the exit rule, steady production's step in survival at
  12 months was inside its spread (0.746 ± 0.76 points) and is beyond it (1.55 ± 0.98), as is its
  step in the hazard at age 0–12 (−0.169 ± 0.17 points before, −0.365 ± 0.20 now). `capital` −
  `exit` left the employer reading inside its spread (−0.0480 ± 0.62 points) and now raises it
  narrowly beyond it (0.763 ± 0.69), not isolated. The capital step in the firm default rate was
  beyond its spread (−0.762 ± 0.18 points) and is inside it (−0.544 ± 0.69), as is the `capital` −
  `exit` step in price drift (0.0636 ± 0.052 before, 0.0143 ± 0.081 now). Slower wear
  (`depreciation` 0.005) left survival inside the spread (−0.114 ± 0.63 points) and now lowers it
  narrowly beyond it (−0.227 ± 0.22).
- The diagnostics. The wrapped seed-0 runs and the five one-seed variants were run again on the
  current code, so every figure marked "diagnostic, seed 0" or "variant, seed 0" is new
  ("Diagnostics that are not in the JSON", below). The diagnostics move little: in `exit` 96.2% of
  the bankrupt firms owed no bank and 96.0% do now, and in `capital` the budget was 0 in 98.2% of
  the firm-months that want units and is 0 in 98.3%. Three statements of the previous version are
  corrected with them. It said that only one window-born firm closed in its founding month in the
  step 1 and 2 arms: on the previous code that held for `exit`, while `capital` had 8, `exit_steady`
  129 and `capital_steady` 117 (section 1 gives the new counts). It put the spread of a one-worker
  firm's profit that remains under steady production down to the demand side's spending draws: in
  the wrapped run that firm's revenue has a standard deviation of 15 coins and the wages it pays one
  of 46 (section 3). Its wage of 63 coins a month paid per worker in `capital` is matched by no
  definition tried: the window's wage bill over its worker-months gives 61.3 coins on the previous
  code, and that measure replaces it, 61 coins now (section 4).

"a ± b" is the mean and sample standard deviation (ddof 1) over the five seeds, as stored in
`summary` (`mean`, `sd`, `n`); n is 5 unless a cell says otherwise. **Steps are paired by seed**:
an arm and its baseline share the graph and the generator keys of each seed, the per-seed
difference is taken first, and its mean ± sd is given (`steps`). A step **exceeds the seed
spread** when its mean is larger than its sd. Explanations are labelled **tested** (a run
isolates the cause), **likely** or **consistent with** (not isolated). **Mechanical** marks a
result that follows from the model's rules. Shares, rates and survival are in percent (the
field × 100); money is in coins; "months" of capital are installed units over units sold a month.

**Diagnostics that are not in the JSON.** To find causes, seed 0 of seven arms (`base`, `steady`,
`exit`, `exit_steady`, `capital`, `capital_steady` and `capital_last_worker`) is run again at full
size (1,000 agents, 10 nodes, 360 months, 120 discarded) by `uv run python -m
experiments.capital_a_diagnostics --workers 8 --out results`, which writes
`results/capital_a_diagnostics.json` (14 runs, `run_seconds`; run on 2026-12-09, on the same model
and experiment code as `capital_a.json`). It keeps the month-end records and puts read-only wrappers
around the economy's methods (founding, hiring, production, the investment step, firm default and
closure). The module's docstring defines each measure, and every diagnostic figure below is a field
of that file's `diagnostics.<arm>` or is computed from those fields. Each wrapped run reproduces its
arm's seed-0 row of `capital_a.json` in every field (`checks.rows_match_capital_a` is true), so the
wrappers change nothing. The scripts of the previous version were not kept, so its definitions were
recovered: run on an earlier commit (ecd36e5, before the audit fixes), a scratch version of the same
wrappers and definitions reproduced the seed-0 rows of the previous JSON and the diagnostic figures
the previous version gave, with two exceptions that this version corrects (the note above): the wage
paid per worker in `capital`, which none of the definitions tried reproduces, and the founding-month
closures of the step 1 and 2 arms, where its count holds for `exit` alone. Every such number is
marked "diagnostic, seed 0". It is a count or a mean of one run, so it has no spread, and it belongs
to that run, while the tables give means over five seeds. Five **variants** change one setting of an
arm, seed 0 only, and are not arms of the experiment: `exit` with `wage_slack_beta` 0, `exit` with a
fixed policy rate of 2%, and `capital` with `cash_buffer_months` 0, with `return_gate` off and with
`max_capital_growth` None. The same command runs them (`variants` in its JSON) through the run loop
of the wrapped arms, with the one setting changed and without the wrappers; a variant's `row` has
the fields of an arm's row. On the code before the audit fixes, a scratch harness around the
experiment's own run function reproduced every variant figure of the previous version. A variant is
one seed, so it has no spread; its differences are given against the same seed of the arm it
changes, and its numbers are marked "variant, seed 0". The model and `experiments.capital_a` are
unchanged.

## 1. Setup

**The question.** The capital design (`docs/superpowers/specs/2026-11-25-capital-design.md`)
adds productive capital, a causal exit rule and, later, investment loans, each behind its own
switch. This document measures design steps 0 to 2 against the check table of
`docs/reports/Capital and credit demand for the ABM.md` (the JSON's `targets`):

- **Step 0, measurement only.** Firm spells, survival, hazards by age and net worth, size by
  age, investment and capital measures; the dynamics are today's.
- **Step 1, the exit rule.** Wright's "the firm ends when its last worker goes" is replaced: a
  capitalist firm with no staff stays **dormant** (keeps its type, age, windows and debt) and
  closes at step 10b for the first of: a line default this month (`default`), the owner's net
  worth (money − household debt + book capital − firm debt) below 0 (`bankrupt`), 6 months in a
  row with negative mean profit since founding and a positive liquidation value (`voluntary`),
  more than 6 dormant months (`dormant`). Firing works on trailing revenue
  (`smooth_firing`). Steady monthly production (no Poisson output noise) is a separate arm.
- **Step 2, capital from internal funds.** Installed units of the one good raise output per
  worker up to 1.5 at 25 units per worker; each fails with probability 0.94% a month. A firm
  with staff targets K* = 25 × its mean staff since founding, orders only when below 0.8 K*,
  at most 50% growth a month once it holds capital, only if the return gate passes, and pays
  from its owner's money less household debt less a reserve of 3 months of wages.

Everything runs on the several-banks `layer2_banks5` arm (rung 7 of the causal-credit ladder,
layer 2, five banks, natural regime, monthly payroll, the owner keeps the payroll).

**The arms** (`arms`, `capital`; each step against `baselines`):

| arm | what it adds | baseline |
|---|---|---|
| `base` | step 0: `record_firms` only | – |
| `steady` | steady monthly production | `base` |
| `exit` | step 1: `smooth_firing`, `exit_rule="net_worth"` | `base` |
| `exit_steady` | `exit` + steady production | `exit` |
| `capital` | step 2: `exit` + `capital_enabled` | `exit` |
| `capital_steady` | `capital` + steady production | `capital` |
| `capital_last_worker` | `capital_enabled` alone, Wright's closure, smooth firing off | `base` |
| `capital_<field>_<value>` | one setting of `capital` swept (section 7) | `capital` |

`capital` against `exit` changes only `capital_enabled`, but that switch brings the capital
rules and the 3-month reserve together, so its step is not attributed to capital alone
(section 4 separates them). The sweep arms are named by the code's pattern, hence
`capital_capital_bonus_0.25`.

**The measurement window** (`window`) is months 121 to 360. Survival, hazards and size cover
capitalist firms only (co-ops and state firms are unchanged by this plan); survival is the
Kaplan-Meier curve of the firms born in the window, read two ways (ruling N10):

- **dormancy counted as alive** (`survival_*`, `median_life`): the model's firm;
- **the employer reading** (`survival_employer_*`, `median_life_employer`): the first dormant month
  end counts as the exit. The benchmark (BDS/BED) counts employer firms and a dormant firm employs
  no one, so this is the like-for-like reading. Its biases: a firm that loses its only worker in its
  founding month exits at age 0, and a dormant firm that later rehires has still exited; 29% of
  dormant spells in `exit` end in a rehire (diagnostic, seed 0: 1,504 of the 5,252 runs of month
  ends without staff that reach the window), so the reading understates the model's own survival.

Hazards follow every firm alive at a window month end. A firm founded and closed within one month is
in neither the numerator nor the denominator (ruling N8 is not implemented; such firms appear only
in survival). In `base` this matters: 10.6% of window-born firms end in their founding month
(diagnostic, seed 0: 1,648 of that run's 15,610 entrants, `rows.base[0].entrants`; the 1,648 is
counted from the run's firm spells and is not a field of the JSON), so the `base` 0-12 hazard is
understated. The step 1 and 2 arms are affected little: one window-born firm closed in its founding
month in `exit` and 3 in `capital`, 122 of 7,476 in `exit_steady` and 123 of 7,698 in
`capital_steady`, every one of them as `bankrupt` (diagnostic, seed 0). The aggregate `exit_rate`
divides the window's capitalist exits by its capitalist firm month ends, **dormant firms included**.

Rules the results depend on, settled in the plan:

- **The return gate's "would pass" share** (`gate.pass_share`) is measured over every staffed
  capitalist firm-month evaluated at step 7b, whether or not the firm wants units or can pay;
  it is not the share of firms that invest. The gate's wear term is the physical failure rate
  `depreciation` (0.94%), not 1/book life (ruling N4).
- **The reserve.** Under `capital_enabled` an owner keeps 3 months of the mean wage per staff
  member, replacing the one month of `owner_keeps_payroll`, both in E1's spending cap and in the
  investment budget (ruling S13).
- **A dormant firm's line is called at once** (note N1): step 10 treats it as not alive, so
  dormancy survives only for firms without bank debt.
- **The net-worth test overrides rollovers** (note N2): a firm whose rolled line exceeds the
  owner's money is "bankrupt" at 10b even though the bank rolled it.
- **The used market.** A closing firm's capital is listed at half its book value
  (`fire_sale_haircut` 0.5) at the owner's node; investing firms there or at a neighbour buy it
  before new units, never their own lot and only below their last local price, split pro rata
  to budget-capped demand; proceeds pay the former owner's lenders first; a lot unsold for 12
  months is scrapped. Units on order when a firm ends are listed as the former owner's lot.

**Checks.** All four `checks` are true: the money identity M + E − L = M₀ + E₀ + C and every
bank's books exact every month of every arm (`identity_exact`, `bank_books_exact`;
`max_abs_identity_gap` and `max_abs_book_gap` 0 ± 0); the capital identity (installed + pending
+ listed = start + bought − failed − scrapped) exact every month (`capital_identity_exact`,
`max_abs_capital_gap` 0 ± 0); and `base` equal to the `capital=None` run on every seed in final
money, homes, employers and goods sold every month (`record_only_matches_base`).

## 2. Step 0: today's firms

| measure | target | `base` |
|---|---|---|
| survival at 12 months % | ≈80 | 3.11 ± 0.066 |
| survival at 60 / 120 months % | ≈50 / ≈34 | – (no firm at risk) |
| median life, months | – | 2.80 ± 0.45 |
| monthly hazard at age 0–12 months % | ≈2.0 (age 1 yr) | 25.4 ± 0.22 |
| monthly hazard at age 12–60 months % | ≈0.9 (age 5 yr) | 21.1 ± 0.33 |
| aggregate exit %/month | 0.6–0.9 | 28.2 ± 0.28 |
| size at age 0–12 / 12–60 months (staff) | 6 → 24 (age 0 → 21–25 yr) | 2.10 ± 0.022 / 4.35 ± 0.15 |

Fields: `survival_12m`, `survival_60m`, `survival_120m`, `median_life`, `hazard_age.*`, `exit_rate`,
`size_age.*`; 15,780 ± 269 firms are born in the window (`entrants`).

Today a firm lives about three months: survival at a year is 3.11% against ≈80%, and the monthly
hazard, 25.4% in the first year and 21.1% after it, is ten to twenty times the benchmark and almost
flat in age. What kills it, in order of the evidence:

- **Every firm is born with staff, and with little money.** H1 founds a firm only by hiring its
  first worker, so no firm is born empty (code). The founder needs money above one mean wage; the
  median founder holds 2.25 mean wages net of household debt (diagnostic, seed 0; 41% hold less than
  2). 10.6% of window-born firms end in their founding month, and 64% of the window-born firms'
  exits come by age 3 (diagnostic, seed 0: 1,648 of 15,610 firms; 9,874 of 15,385 exits).
- **The margin is thin and the noise is large.** Capitalist firms pay 88.0% of their revenue as
  wages (diagnostic, seed 0). A one-worker firm earns a mean profit of 1.6 coins a month with a
  standard deviation of 63.4 (diagnostic, seed 0: revenue less wages paid over the 17,109
  firm-months of window-born firms with one worker at the month end, the founding month left out).
  With a near-zero drift, a stake of S coins against a monthly noise σ lasts of the order of (S/σ)²
  months: 3.4 months for the median founding stake of 117 coins (computed from those diagnostics).
  **Consistent with** the median life of 2.80 ± 0.45 months and with a hazard that hardly falls with
  age: an owner who neither learns nor accumulates faces about the same ruin risk every month.
- **Wright's closure** ends the firm the moment F1 fires its last worker, which happens when the
  owner's money plus unused line falls below one mean wage at an activation; wages are paid through
  the month and revenue arrives at clearing. The exit rule of step 1 removes that closure (section
  3), so its share is measured there.

## 3. Step 1: the exit rule and steady production

| arm | survival 12 m % | 60 m % | 120 m % | median life | employer 12 m % | employer 60 m % | employer median |
|---|---|---|---|---|---|---|---|
| `base` | 3.11 ± 0.066 | – | – | 2.80 ± 0.45 | 3.11 ± 0.066 | – | 2.80 ± 0.45 |
| `steady` | 5.38 ± 0.41 | – | – | 3.00 ± 0 | 5.38 ± 0.41 | – | 3.00 ± 0 |
| `exit` | 24.6 ± 0.67 | 0.700 ± 0.11 | 0.0351 ± 0.015 (n = 3) | 6.00 ± 0 | 16.9 ± 0.61 | 0.436 ± 0.071 | 4.00 ± 0 |
| `exit_steady` | 26.1 ± 0.42 | 2.09 ± 0.099 | 0.108 ± 0.020 | 6.00 ± 0 | 20.5 ± 0.44 | 1.49 ± 0.13 | 5.00 ± 0 |

| arm | hazard 0–12 % | 12–60 % | 60–120 % | 120+ % | exit rate %/month | dormant share % |
|---|---|---|---|---|---|---|
| `base` | 25.4 ± 0.22 | 21.1 ± 0.33 | – | – | 28.2 ± 0.28 | 0 ± 0 |
| `steady` | 22.2 ± 0.51 | 18.6 ± 0.70 | – | – | 24.7 ± 0.70 | 0 ± 0 |
| `exit` | 10.3 ± 0.15 | 7.07 ± 0.28 | 5.50 ± 0.30 | 3.92 ± 1.4 | 9.22 ± 0.15 | 20.4 ± 0.54 |
| `exit_steady` | 9.98 ± 0.11 | 4.85 ± 0.11 | 4.38 ± 0.14 | 3.61 ± 0.48 | 7.79 ± 0.075 | 21.2 ± 0.37 |

| step | survival 12 m pts | employer 12 m pts | hazard 0–12 pts | 12–60 pts | exit rate pts | median life | employer median |
|---|---|---|---|---|---|---|---|
| `steady` − `base` | 2.27 ± 0.45 | 2.27 ± 0.45 | −3.13 ± 0.63 | −2.42 ± 0.81 | −3.48 ± 0.86 | 0.200 ± 0.45 | 0.200 ± 0.45 |
| `exit` − `base` | 21.5 ± 0.68 | 13.7 ± 0.66 | −15.0 ± 0.33 | −14.0 ± 0.46 | −19.0 ± 0.41 | 3.20 ± 0.45 | 1.20 ± 0.45 |
| `exit_steady` − `exit` | 1.55 ± 0.98 | 3.69 ± 0.82 | −0.365 ± 0.20 | −2.22 ± 0.23 | −1.44 ± 0.18 | 0 ± 0 | 1.00 ± 0 |

`steady`, like `base`, has no firm at risk at 60 months in any seed, and `exit` has a 120-month
survival in three seeds. The 120+ bin of `exit` rests on few firm-months, hence its spread.

**How much of today's closure rate each removes.** The exit rule removes 67.3 ± 0.80% of the base's
aggregate exit rate, steady production 12.3 ± 3.0% (computed per seed as 1 − arm's `exit_rate` ÷
`base`'s), both beyond the spread. Part of the exit rule's fall is **built in**: a dormant firm is
not an exit, and 20.4 ± 0.54% of capitalist firms are dormant at a month end, all in the
denominator. In the employer reading a staffed firm loses its staff or closes in 12.1% of staffed
firm-months in `exit` against 25.2% in `base` (diagnostic, seed 0, transitions between month ends,
so firms founded and ended within a month are left out): about half of the closures, not two thirds,
are avoided. Survival at a year rises to 24.6 ± 0.67% (16.9 ± 0.61% employer), still under a third
of the ≈80% target, and the median life of 6.00 ± 0 months (4.00 ± 0 employer) is far below the
benchmark's.

**Exits by cause** (`exit_shares.*`, % of window exits; counts in `exits.*`):

| arm | bankrupt % | voluntary % | dormant % | default % |
|---|---|---|---|---|
| `exit` | 46.2 ± 0.29 | 38.5 ± 0.30 | 10.0 ± 0.23 | 5.20 ± 0.14 |
| `exit_steady` | 21.9 ± 0.53 | 64.2 ± 0.45 | 7.94 ± 0.23 | 6.01 ± 0.17 |
| `capital` | 39.1 ± 0.69 | 50.6 ± 0.76 | 7.10 ± 0.51 | 3.13 ± 0.14 |
| `capital_steady` | 19.2 ± 0.34 | 74.4 ± 0.45 | 3.21 ± 0.25 | 3.22 ± 0.11 |

**What closing firms look like** (diagnostic, seed 0, `exit` arm, a snapshot of every window-born
firm at the moment it closes, 7,184 closures):

- **"Bankrupt" is the owner's household overdraft, not firm insolvency.** 96.0% of bankrupt firms
  owe nothing to any bank; their owner holds a median 0.08 mean wages and has a household (consumer
  gap) loan in 98.1% of cases, averaging 23 coins. The median net worth at closure is −10 coins. The
  test reads money − household debt + book − firm debt, so a broke owner's small consumer loan
  closes the firm. The rollover case of note N2 is 4.0% of bankruptcies. 55.9% of bankrupt firms
  were already dormant. **Tested** (the snapshot reads the test's terms).
- **"Voluntary" mostly closes firms that have already gone dormant.** 71.7% of voluntary closures
  have no staff, none owes a bank, and their owners hold a median 0.89 mean wages. 52% of them
  (1,459 of 2,808) close at age 5 exactly: the loss counter counts months from the founding month,
  so these are firms whose mean profit since founding was negative in every month of their life. In
  their founding month they paid 109 coins of wages for 60 of revenue on average; by months 4–5
  their revenue is 20 coins a month, i.e. they are mostly dormant. A dormant month adds zero profit,
  so the founding loss keeps the mean negative and the firm is closed as voluntary at age 5, one
  month before `dormancy_max` would close it. **Tested** as the rule's mechanics (the snapshot and
  the per-age ledger); this is a property of measuring loss by the mean since founding, not of the
  owner judging the future.
- **The young die after losing staff.** By age, closures pile up at 1–5 months (1,365 of the 7,184
  closures before age 5, 1,750 at age 5). Only one window-born firm closed in its founding month;
  14.5% of firms have no staff at their first month end. The firm-month ledger by age (every month
  of a window-born firm's life, the closing month included; profit is revenue less wages paid) shows
  mean monthly profit of +5.6 coins in the founding month, then −9.4, −5.9 and −2.4 coins at ages
  1–3, while owner money at the month end falls from 169 to 125 coins. So the killer is not a firm
  born empty or a one-month accident but a run of small losses that empties an owner who started
  with a median 1.73 mean wages (diagnostic, seed 0).

**Why the margin is gone: wages rise as unemployment falls.** With the exit rule, unemployment falls
by 5.51 ± 0.54 points to 20.1 ± 0.49% (`unemployment`), below the wage rule's and the Taylor rule's
u* of 25% (`MoneyConfig.u_star`). At each reset the wage then grows by a slack term
`wage_slack_beta` × (u* − u). In `exit` the mean wage index <w> climbs from 76 coins in the first 60
months of the window to 91 in the last 60 while the price stays near 52, and the wage bill reaches
99.1% of capitalist revenue against 88.0% in `base` (diagnostic, seed 0; 101% in the last 60
months). **Tested** by the variant with `wage_slack_beta` 0: unemployment falls to 8.2%, survival at
12 months rises to 36.5% (employer 31.5%) from 25.5% (employer 17.2%) on the same seed, and the
median life from 6 to 8 months (variant, seed 0). Wage pressure takes back part of what the exit
rule gives; even without it, survival stays far below ≈80%.

**The policy rate.** The quick run had shown a policy rate of 16–18%/yr under the exit rule; that
**did not hold at full size**: it is 6.14 ± 0.46% in `exit` against 0.670 ± 0.067% in `base`
(`policy_rate`, step 5.47 ± 0.48 points). The Taylor rule's target at the window's mean unemployment
and inflation is 5.41 ± 0.56% for `exit` and 0 for `base` (floored) (computed: 0.02 + 1.1 (π − 0.02)
− 1.1 (u − 0.25), π from `price_drift` over 20 years); the measured window means are near it,
**consistent with** the rate following the unemployment gap. The quick run's small economy had
unemployment near 9%, where the same rule gives about 18%; the no-slack variant above has
unemployment of 8.2% and a mean rate of 18.5% (variant, seed 0). A lower rate does not raise
survival: with the rate fixed at 2%, against a window mean of 5.96% in `exit` on that seed, survival
at 12 months is 24.1% (employer 16.8%) against 25.5% (17.2%), 1.4 and 0.4 points lower (**tested**,
variant, seed 0; one seed, so the differences have no spread, and `exit`'s seed sd is 0.67 and 0.61
points). Firm loans are one-month wage advances, so interest is a small cost.

**Steady production: fewer goods, a higher price and more defaults.**

| arm | goods sold/month | mean price | nominal output | firm default %/loan-month |
|---|---|---|---|---|
| `base` | 731 ± 2.5 | 48.2 ± 0.15 | 33,270 ± 87 | 7.34 ± 0.32 |
| `steady` | 508 ± 4.3 | 67.2 ± 0.79 | 32,130 ± 83 | 28.2 ± 1.0 |
| step `steady` − `base` | −223 ± 5.4 | 19.0 ± 0.87 | −1,138 ± 60 | 20.9 ± 0.90 |

Fields: `goods_sold_month`, `mean_price`, `nominal_output`, `firm_defaults_per_loan_month`.

- **Goods.** In the base, H1 hires an unemployed agent at that agent's own activation, and the same
  activation then runs production: a hired worker always makes one unit at once. 196.0 of the base's
  734 units a month on seed 0 (27%) are made in the activation that hires the producer (**tested**,
  diagnostic, seed 0: hires and the units of hiring activations counted). Steady production makes
  one unit per worker on the staff at month end, so its output equals month-end employment (508
  units, against a worker share of 50.8 ± 0.43%, `worker_share`, of 1,000 agents) and the hire-time
  unit is gone. On seed 0 the gap is 228 units a month (223 ± 5.4 over the five seeds): the 196.0
  hire-time units, 24.5 units made outside hiring activations beyond one per month-end worker
  (computed: the base run's 537.8 other units less its 513.3 month-end workers; an employed agent
  makes a unit at each of its activations, and employment within the month is above its month-end
  level) and 7.6 from `steady`'s lower month-end employment (505.7 against 513.3; diagnostic, seed
  0). The base's extra output is an artefact of the activation order with heavy hiring churn, not of
  noise.
- **Price.** Clearing sells every unit at spending ÷ goods, so the same spending over 30% fewer
  goods gives a 39% higher price, while nominal output falls only 3.4% (computed from the table).
  **Mechanical.**
- **Defaults.** Every one of `steady`'s window defaults is by a firm that had ended before step 10,
  with zero revenue that month and 301 coins of wages paid on average. There are 1,291 write-offs,
  one for each lender, of 1,235 defaulting firms, against 383 of 383 in `base`, where 70.2% are by
  ended firms and a defaulting firm had paid 106 coins of wages on average (**tested**, diagnostic,
  seed 0, every firm default recorded). Under steady production a firm's output depends only on its
  staff at month end, while under monthly payroll every worker who leaves gets a final pay: a firm
  that borrows for wages and loses its staff before month end has paid for output that is never
  made, and its line is called (**likely** for the route; the count is tested).

Steady production lengthens life a little in the base (survival +2.27 ± 0.45 points, beyond the
spread) and under the exit rule (survival +1.55 ± 0.98 points, the employer reading +3.69 ± 0.82,
both beyond the spread). These gains are a few points of a gap of more than 50 to the ≈80% target:
removing output noise is not what the survival gap needs. A one-worker firm's monthly profit still
has a standard deviation of 48.8 coins in `exit_steady` (68.6 in `exit`). Its revenue varies little
there, with a standard deviation of 15 coins against 63 in `exit`; the spread left is that of the
wages it pays, 46 coins against 48, which W1 draws anew every month, uniformly from 10 to 90 coins
times the firm's wage index, or from 0 to the firm's funds when it is short and cannot borrow
(diagnostic, seed 0).

**Class shares** (`capitalist_share`, `worker_share`, `unemployment`):

| arm | capitalists % | workers % | unemployed % | capitalist firms |
|---|---|---|---|---|
| `base` | 23.3 ± 0.20 | 51.1 ± 0.23 | 25.6 ± 0.12 | 233 ± 2.0 |
| `exit` | 27.4 ± 0.36 | 52.6 ± 0.25 | 20.1 ± 0.49 | 344 ± 2.8 |
| `exit_steady` | 31.2 ± 0.35 | 48.1 ± 0.29 | 20.6 ± 0.41 | 397 ± 3.4 |
| `capital` | 27.6 ± 0.21 | 52.7 ± 0.25 | 19.7 ± 0.076 | 338 ± 3.3 |

The exit rule moves 4.07 ± 0.20 points of the population into the capitalist class (dormant heads
count by their own labour status, so this is staffed heads) and 5.51 ± 0.54 points out of
unemployment; the capitalist firms, dormant ones included, rise from 233 to 344
(`capitalist_firms`). As the design expected, Wright's class shares move with the switch.

## 4. Step 2: capital from internal funds

| measure | target | `capital` | `capital_steady` | `capital_last_worker` |
|---|---|---|---|---|
| capital ÷ monthly output, months | 14–24 | 0.143 ± 0.015 | 0.0187 ± 0.0067 | 1.53 ± 0.051 |
| gross investment ÷ output % | 15–22 | 0.955 ± 0.087 | 0.207 ± 0.058 | 27.8 ± 0.98 |
| installed units | – | 96.2 ± 11 | 9.48 ± 3.4 | 1,150 ± 36 |
| zero-investment firm-years % | ≈16 | 90.4 ± 0.44 | 89.6 ± 2.7 | 58.2 ± 1.1 |
| spike firm-years (I/K ≥ 20%) % | ≈16 | 9.29 ± 0.39 | 10.4 ± 2.7 | 38.3 ± 0.82 |
| investment by the top 8% of firm-years % | ≈25 | 89.5 ± 4.8 | 80.4 ± 14 | 33.6 ± 1.9 |
| firm-years with capital | – | 612 ± 35 | 86.6 ± 27 | 1,724 ± 37 |
| investment sd ÷ output sd | ≈4.5 | 56.8 ± 14 | 171 ± 139 | 7.49 ± 2.7 |
| gate would pass % | – | 84.3 ± 1.9 | 74.2 ± 4.9 | 99.99 ± 0.0040 |
| gate threshold share of node sales % | – | 17.9 ± 0.52 | 15.6 ± 1.8 | 39.8 ± 0.29 |
| used units listed / sold (window) | – | 1,198 ± 126 / 1,177 ± 124 | 222 ± 61 / 181 ± 51 | 48,550 ± 1,864 / 48,480 ± 1,706 |

Fields: `capital_output_months`, `investment_share` (units installed, new and used, over units
sold), `installed_units`, `investment.*`, `investment_volatility`, `gate.pass_share`,
`gate.threshold_share`, `used.used_listed`, `used.used_sold`.

Capital is almost absent: 0.143 ± 0.015 months of output against 14–24, gross investment
0.955 ± 0.087% of output against 15–22%, about 96 units in an economy of some 527 workers. The gate
is not what stops it: it would pass in 84.3 ± 1.9% of staffed firm-months. If every worker had its
25 units, capital would be about 19.5 months of output (computed: 25 × `worker_share` × 1,000 ÷
`goods_sold_month`, `capital` means), inside the target; so the target K* is right and the shortfall
is in getting there. What binds instead (diagnostic, seed 0, `capital`, every firm-month that wants
units, that is, a staffed firm at step 7b that is below 0.8 K* and passes the gate: 54,780 in the
window, `gate.ordering_share` × `gate.evaluated` of `rows.capital[0]`):

- **The budget after the 3-month reserve binds, tested.** The median firm wanting capital wants 35
  units costing 1,604 coins; its owner holds a median 120 coins against a reserve of 264. The
  owner's money is below the reserve in 98.1% of these firm-months, so the budget is 0 in 98.3%,
  below one unit's price in 99.5%, and covers the whole order in 0.03%. The order costs a median
  14.0 times the owner's money. The variant with `cash_buffer_months` 0 (the one-month reserve of
  `owner_keeps_payroll` remains) raises capital to 3.16 months of output, investment to 21.4% of
  output and installed units to 2,168 from 100 on the same seed (variant, seed 0).
- **The return gate binds, tested; for the largest firms, likely.** It passes when a firm's share of
  last month's node sales is below 17.9 ± 0.52% (`gate.threshold_share`): one more unit is worth
  bonus × (1 − share) ÷ 25 units of output a month, less wear, against the monthly loan rate, and
  with about 34 firms a node the firms above that share are the biggest, the ones most likely to
  have money. With the gate off, capital rises from 0.149 to 0.493 months (variant, seed 0).
- **The growth cap does not bind, tested.** With `max_capital_growth` None, capital is 0.109 months
  against 0.149 (variant, seed 0). It is lower without the cap, not higher; the first order is
  uncapped and few firms get a second.
- **The band** (order only below 0.8 K*) cannot bind while almost no firm holds capital: 89.2% of
  wanting firm-months have none (diagnostic, seed 0).
- **Firms die before they accumulate, and capital moves between them.** 76.1 ± 1.1% of the units
  installed are used units bought from closed firms (computed: `used.used_sold` ÷
  (`investment_share` × `goods_sold_month` × 240), per seed). The small stock is passed on at half
  book value from firm to firm as owners fail; only about 370 new units are bought in 20 years
  (computed).

Even with no 3-month reserve, internal funds reach a sixth of the target (3.16 months in the
variant, seed 0, against the 19.5 that K* would give): 25 units per worker cost about 1,200 coins
(computed: 25 × `mean_price`), some 20 months of the wage actually paid per worker (61 coins a
month: the window's wage bill over its worker-months, workers counted at the month end; diagnostic,
seed 0), against owners who hold about two months' worth. A capital stock of realistic size cannot
be financed from the owner's money in this economy; it needs loans (section 7).

**`capital_last_worker`**, capital under Wright's closure, holds more capital (1.53 ± 0.051 months,
step +1.53 ± 0.051 against `base`, which has none) because wages are lower there (the base's
unemployment, <w> about 53 coins against 81 in `capital`, diagnostic, seed 0) and the reserve costs
less. Its investment share, 27.8 ± 0.98%, is not capital formation: 96.8 ± 0.38% of the units
installed are used units changing hands between firms that live three months (computed as above).
The measure counts used purchases as investment, which national accounts net out; read as new units
only, it is below 1% (computed: (50,090 − 48,480) ÷ 240 ÷ 750 units a month).

**Capital and survival.** `capital` − `exit` lowers survival at 12 months by 1.73 ± 1.1 points,
beyond the spread, and moves the employer reading by 0.656 ± 1.1, inside it. The fall is not
capital: `capital_capital_bonus_0.25`, which buys no capital at all (its gate never passes, section
7), falls by 2.14 ± 0.81 points against `exit` (employer +0.173 ± 0.70, inside the spread), with a
nominal output lower by 2,081 ± 74 coins (computed, seed-paired from `rows`). Both differ from
`exit` by the 3-month reserve in E1's spending cap: owners spend less, nominal output falls about 6%
(computed, `nominal_output`). **Tested** by the variant with `cash_buffer_months` 0: nominal output
34,221 coins against 30,527, survival at 12 months 30.4% against 22.8%, the employer reading 16.5%
against 17.3% (variant, seed 0). The reserve changes how long dormant firms last; staffed firms
survive no better with 21 times the capital. Against the arm that buys no capital, the employer
reading of `capital` is higher by 0.482 ± 0.88 points, inside the spread too (the step of section 7
with its sign reversed).

**Hazards by age and net worth, size by age** (`hazard_age.*`, `hazard_net_worth.d*`,
`size_age.*`; deciles of net worth among firms alive at a month end, d0 lowest):

| arm | hazard 0–12 % | 12–60 % | 60–120 % | net-worth d0 % | d2 % | d4 % | d6 % | d8 % | d9 % |
|---|---|---|---|---|---|---|---|---|---|
| `capital` | 10.7 ± 0.12 | 6.76 ± 0.11 | 5.89 ± 0.82 | 27.1 ± 0.29 | 12.0 ± 0.48 | 8.21 ± 0.39 | 5.74 ± 0.24 | 3.41 ± 0.29 | 1.43 ± 0.12 |
| `capital_steady` | 11.1 ± 0.11 | 4.63 ± 0.12 | 4.45 ± 0.25 | 19.6 ± 0.20 | 9.20 ± 0.25 | 7.77 ± 0.22 | 6.99 ± 0.30 | 5.26 ± 0.18 | 3.26 ± 0.26 |
| `capital_last_worker` | 23.1 ± 0.14 | 20.1 ± 0.58 | – | 59.2 ± 0.25 | 29.6 ± 0.25 | 18.5 ± 0.20 | 14.0 ± 0.29 | 10.6 ± 0.41 | 8.25 ± 0.42 |

| arm | size 0–12 | 12–60 | 60–120 | 120+ |
|---|---|---|---|---|
| `base` | 2.10 ± 0.022 | 4.35 ± 0.15 | – | – |
| `exit` | 1.31 ± 0.0098 | 1.87 ± 0.043 | 3.30 ± 0.33 | 4.20 ± 2.2 |
| `capital` | 1.41 ± 0.0069 | 1.84 ± 0.042 | 2.59 ± 0.53 | 2.60 ± 0.86 |
| `capital_steady` | 1.25 ± 0.0094 | 1.38 ± 0.037 | 1.55 ± 0.22 | 2.11 ± 0.62 |

- **Hazards fall with age** (10.7% → 6.76% → 5.89% in `capital`) without an age term, but stay five
  to seven and a half times the benchmark's ≈2.0% and ≈0.9% at ages 1 and 5 years. **Consistent
  with** selection: owners who survive have more money (mean owner money in `exit` stays between 122
  and 130 coins from age 3 to age 12, diagnostic, seed 0), and the 120+ bin (5.38 ± 3.0) rests on
  few firms and differs from the 60–120 bin (5.89 ± 0.82) by −0.504 ± 3.1 points, inside the spread
  (computed, seed-paired from `rows`).
- **Hazards fall steeply with net worth**, from 27.1% in the lowest decile to 1.43% in the highest,
  in every arm. Partly **mechanical**: the bankrupt test is net worth below 0, and the lowest decile
  is where it bites.
- **Size rises with age**, from 1.41 to 2.59 staff in `capital`, against 6 → 24 employees. Firms are
  born with one worker and owners who can pay about two; the exit rule makes the young smaller still
  (1.31 against 2.10 in `base`), since it keeps small and dormant firms alive.
- Lumpiness is not measurable at this capital stock: 612 ± 35 firm-years hold capital in `capital`,
  90.4% of them invest nothing and the top 8% make 89.5% of the investment, and the volatility
  ratio, 56.8 ± 14, rests on yearly growth from near-zero bases.

## 5. Credit and banks

| arm | loans ÷ bank assets % (target ≈54) | firm default %/loan-month (target 0.35–0.45) | price drift (window) | bank failures |
|---|---|---|---|---|
| `base` | 8.73 ± 0.089 | 7.34 ± 0.32 | 1.03 ± 0.039 | 0 ± 0 |
| `steady` | 6.10 ± 0.27 | 28.2 ± 1.0 | 1.03 ± 0.035 | 0.200 ± 0.45 |
| `exit` | 10.1 ± 0.063 | 6.53 ± 0.26 | 1.04 ± 0.041 | 0 ± 0 |
| `exit_steady` | 7.82 ± 0.048 | 10.6 ± 0.20 | 1.11 ± 0.023 | 0 ± 0 |
| `capital` | 9.97 ± 0.073 | 5.82 ± 0.26 | 1.09 ± 0.0096 | 0 ± 0 |
| `capital_steady` | 8.11 ± 0.057 | 7.67 ± 0.46 | 1.16 ± 0.024 | 0 ± 0 |
| `capital_last_worker` | 8.32 ± 0.099 | 4.59 ± 0.45 | 1.00 ± 0.029 | 0 ± 0 |

Fields: `loans_share_of_assets`, `firm_defaults_per_loan_month`, `price_drift` (the price index at
month 360 over month 121), `bank_failures_run` (all 360 months).

- **Loans stay about a tenth of bank assets**, 9.97 ± 0.073% in `capital` against ≈54%, still
  without investment loans (plan B). In the natural regime this share is an identity given the
  loans, so it is **built in**; the exit rule adds 1.35 ± 0.095 points, beyond the spread.
- **Firm defaults** are 5.82 ± 0.26% per loan-month in `capital`, 13 to 17 times the target. The
  loans are one-month wage advances to firms that close within months, and a closed or dormant
  firm's line is called at once (N1). The exit rule moves the rate by −0.804 ± 0.48 points and the
  capital step by −0.713 ± 0.47, both beyond the spread. The capital step is **consistent with** the
  reserve, not capital: `capital_capital_bonus_0.25`, which buys no capital, lowers the rate by
  0.857 ± 0.36 points against `exit` (computed, seed-paired from `rows`).
- **One bank fails**, in `steady` at seed 1 and inside the window (`bank_failures` and
  `bank_failures_run` are 1 on that seed, 0.200 ± 0.45 for the arm); no bank fails in any other arm
  over 360 months. `steady` has the highest firm default rate of the arms, 28.2 ± 1.0% per
  loan-month; the failure itself is not isolated.
- **Price drift** is small and noisy: of the six steps between the arms of this table, three exceed
  the spread: steady production under the exit rule, `exit_steady` − `exit` (0.0785 ± 0.061) and
  `capital_steady` − `capital` (0.0771 ± 0.020), and `capital` − `exit` (0.0514 ± 0.037), whose
  counterpart for the arm that buys no capital is inside its spread (0.0369 ± 0.064, computed,
  seed-paired from `rows`). None is isolated.

## 6. Built in against genuine

Following design §6.

**Built in (true by the rules or by definition):**

- The fall in closures once dormancy is allowed: a dormant firm is not an exit, and dormant firms
  (20.4 ± 0.54% in `exit`) stay in the exit rate's denominator. On the employer reading the exit
  rule avoids about half of the closures, not 67.3% (section 3).
- The dormant share itself is partly mechanical: a dormant firm's line is called at once (N1), so
  only debt-free firms stay dormant; no voluntary or dormant closure owes a bank (diagnostic, seed
  0).
- Capital ÷ output and the investment share: set by `capital_per_worker`, `capital_bonus` and
  `depreciation` once firms can pay; here they measure how little firms can pay. Two sweep arms shut
  the gate, one completely and one almost (section 7), which is arithmetic, not behaviour. The
  investment share counts used units changing hands (76.1% of the units in `capital`, 96.8% in
  `capital_last_worker`).
- How often firms do not invest (90.4% of firm-years): the band and the budget.
- The price drift and the steady arm's price rise (clearing at spending ÷ goods), and steady
  production's lower output (output = month-end staff).
- Loans' share of bank assets (an identity given the loans in the natural regime).
- Hazards falling with net worth, in part: the bankrupt test reads net worth.

**Genuine (behaviour, against targets):**

- **The survival curve**: 22.9 ± 0.50% at a year in `capital` (17.5 ± 0.59% employer),
  0.743 ± 0.035% at 5 years, against 80% / 50% / 34%. The shape is wrong at once: most of the loss
  is in the first year.
- **Hazards fall with age** (10.7% → 6.76% → 5.89%) and with net worth, without an age term, but at
  five to seven and a half times the benchmark level.
- **Size rises with age**, 1.41 → 2.59 staff, a little over a quarter of the benchmark's growth
  (+84% against +300%, computed).
- **The spike share and volatility**: 9.29 ± 0.39% spikes against ≈16%, volatility 56.8 ± 14; with
  about 610 capital-holding firm-years they are not measurable.
- Banks stay solvent in every arm but one: no failure, because loans are small and short, except one
  bank in `steady` at seed 1 (section 5).

## 7. Sweeps and limits

**Sweeps at `capital`** (`capital_<field>_<value>`; one setting changed, steps against `capital`):

| arm | survival 12 m % | employer 12 m % | median life | exit rate % | dormant % | K/Y months | I/Y % | gate pass % |
|---|---|---|---|---|---|---|---|---|
| `capital` | 22.9 ± 0.50 | 17.5 ± 0.59 | 6.00 ± 0 | 9.37 ± 0.14 | 18.2 ± 0.45 | 0.143 ± 0.015 | 0.955 ± 0.087 | 84.3 ± 1.9 |
| `dormancy_max_0` | 17.5 ± 0.47 | 17.5 ± 0.47 | 4.00 ± 0 | 13.3 ± 0.20 | 0 ± 0 | 0.105 ± 0.019 | 0.854 ± 0.14 | 79.0 ± 2.0 |
| `dormancy_max_24` | 24.9 ± 0.30 | 17.5 ± 0.35 | 6.00 ± 0 | 8.78 ± 0.065 | 21.9 ± 0.39 | 0.132 ± 0.012 | 0.883 ± 0.080 | 84.0 ± 3.4 |
| `exit_patience_3` | 17.7 ± 0.34 | 15.5 ± 0.35 | 3.20 ± 0.45 | 13.3 ± 0.15 | 8.95 ± 0.18 | 0.242 ± 0.013 | 2.25 ± 0.15 | 94.2 ± 1.9 |
| `exit_patience_12` | 32.7 ± 0.78 | 19.9 ± 0.73 | 10.0 ± 0 | 7.58 ± 0.058 | 25.2 ± 0.044 | 0.105 ± 0.0057 | 0.603 ± 0.022 | 78.2 ± 1.5 |
| `capital_bonus_0.25` | 22.4 ± 0.15 | 17.0 ± 0.59 | 6.00 ± 0 | 9.59 ± 0.081 | 18.1 ± 0.32 | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| `capital_bonus_1.0` | 21.9 ± 0.43 | 16.6 ± 0.53 | 6.00 ± 0 | 9.49 ± 0.087 | 18.7 ± 0.30 | 0.510 ± 0.026 | 2.29 ± 0.14 | 100 ± 0 |
| `depreciation_0.005` | 23.2 ± 0.24 | 17.6 ± 0.46 | 6.00 ± 0 | 9.28 ± 0.048 | 18.3 ± 0.25 | 0.423 ± 0.027 | 2.27 ± 0.15 | 99.8 ± 0.21 |
| `depreciation_0.018` | 22.4 ± 0.055 | 16.9 ± 0.57 | 6.00 ± 0 | 9.59 ± 0.075 | 18.0 ± 0.21 | 0.0000272 ± 0.000048 | 0.000370 ± 0.00055 | 0.579 ± 0.39 |
| `fire_sale_haircut_0.3` | 22.8 ± 0.35 | 17.5 ± 0.30 | 6.00 ± 0 | 9.35 ± 0.070 | 18.1 ± 0.35 | 0.149 ± 0.0098 | 1.05 ± 0.077 | 83.0 ± 1.4 |
| `fire_sale_haircut_0.8` | 23.1 ± 0.59 | 17.6 ± 0.55 | 6.00 ± 0 | 9.41 ± 0.13 | 18.2 ± 0.34 | 0.0891 ± 0.015 | 0.639 ± 0.10 | 83.0 ± 0.86 |

Arm names are shortened: each row is `capital_` + the name shown.

- **Dormancy and patience move the survival reading, not the employer reading.** `dormancy_max` 0
  (no dormancy) lowers survival at 12 months by 5.37 ± 0.61 points and 24 raises it by 2.08 ± 0.48,
  both beyond the spread, while the employer reading moves by −0.0195 ± 0.70 and 0.0347 ± 0.84,
  inside it: how long a dormant firm is kept is **built in** to the first reading. Exit patience
  matters more: 12 months adds 9.81 ± 0.96 points (employer 2.36 ± 0.85, beyond the spread) and 3
  months removes 5.14 ± 0.45 (employer −1.97 ± 0.65). These parameters lack sourced values and are
  reported, never fitted.
- **Two settings shut the gate, one of them almost.** The gate passes when the monthly return of one
  more unit, bonus × (1 − share) ÷ 25 less wear, exceeds the monthly loan rate, the policy rate plus
  `firm_spread` (0.02) over 12, so at least 0.17% a month. With `capital_bonus` 0.25 a unit yields
  1% of a unit a month against 0.94% wear: the 0.06% left is below the loan rate at any policy rate
  and any share, the gate never passes and no capital is bought (**mechanical**). With
  `depreciation` 0.018, wear of 1.8% leaves 0.2% of the 2% yield, which exceeds the loan rate only
  while the policy rate is under 0.4% a year, and then only for a firm with under 1.7% of its node's
  sales (computed from the rule). The gate passes in 0.579 ± 0.39% of staffed firm-months, and on
  seeds 0 and 4 a few units are bought (installed units 0.0183 ± 0.032). The mean threshold shares
  are −63.4 ± 3.0% and −24.8 ± 1.5%. The two arms are identical on seeds 1 to 3 in every field but
  the gate's own readings and differ on seeds 0 and 4 (computed by comparing their `rows`).
- **A higher yield or slower wear opens the gate fully** (pass 100 ± 0% and 99.8 ± 0.21%) and
  multiplies capital by 3.0 to 3.6 (0.510 ± 0.026 and 0.423 ± 0.027 months, steps 0.367 ± 0.037 and
  0.281 ± 0.041), still a thirtieth of the target, and survival does not rise beyond the spread: the
  higher yield lowers it by 0.930 ± 0.43 points, beyond the spread, and slower wear raises it by
  0.342 ± 0.46, inside it. **Consistent with** the budget, not the return, binding.
- **The fire-sale haircut** barely moves survival (inside the spread); a dearer used market (0.8)
  lowers capital by 0.0534 ± 0.026 months, beyond the spread; not isolated.

**Limits.**

- One size, one length, five seeds; diagnostics and variants are one seed (0).
- The quick run is not a guide at this stage: its policy rate (16–18%/yr) and its closed gate did
  not hold at full size (section 3).
- The employer reading treats a recovered dormant firm as exited; the aggregate exit rate keeps
  dormant firms in its denominator. Neither is the BDS definition exactly.
- The investment share counts used units changing hands as investment.
- Co-ops and state firms are unchanged by this plan; every number covers capitalist firms.
- Debt is per head, not per firm (`head_debt` in `capital_a_diagnostics.json`, not in
  `capital_a.json`): a head that refounds can be closed as `default` for its predecessor's called
  line, and lot proceeds can repay the new firm's line. Runs of `capital` on the current code (1,000
  agents, 150 months, seeds 0-1) find 0 of 235 `default` exits within a month of the same head's
  previous exit, so it does not distort these results. Plan B's firm balance sheet retires it.
- Used lots tied on listing month go to the lower seller index, and such ties are common (all lots
  listed in a month tie). Almost every listed unit sells (1,177 of 1,198 in `capital`), so the
  effect is small here; to be fixed with plan B.
- Plan-B checks (loan applications, start-up financing mix, credit ÷ output, loan composition, debt
  service) are not measured: there are no investment loans or credit-financed entry yet.

**What plan B and the model most need, ranked by the evidence above (findings, not code):**

1. **Finance that does not come from the owner's pocket.** The budget binds in 98% of the
   firm-months that want capital, and the order costs a median 14.0 times the owner's money
   (diagnostic, seed 0); K* itself would give about 19.5 months of output. Investment loans against
   the capital bought (collateral, loan-to-value 0.7) and credit-financed entry are the direct
   remedy; without them no setting of the capital parameters approaches 14–24 months.
2. **A positive expected margin.** Under the exit rule the wage bill is 99% of revenue (105% with
   the 3-month reserve's lower demand; diagnostic, seed 0): firms die by ruin from founding stakes
   of about two wages, and capital does not change that (21 times the capital, no higher employer
   survival; variant, seed 0). The wage rule and the Taylor rule read the exit rule's 20%
   unemployment as overheating against a u* of 25% that describes Wright's churn; without the slack
   term survival rises by about 11 points (variant, seed 0). Loans to firms with no margin would add
   defaults, not survivors.
3. **A firm balance sheet apart from the owner's household.** "Bankrupt" closures are owners'
   consumer gap loans (median net worth −10 coins, 96% owing no bank; diagnostic, seed 0), and
   "voluntary" closures are dormant firms carrying a founding-month loss in a mean since founding. A
   firm's own equity, and an exit test on its own cash flow over a trailing window, would make both
   causes mean what their names say; plan B's repossession and collateral need that balance sheet
   too.
4. **Output that follows time worked.** The base's hire-time unit (27% of output) and the steady
   arm's unpaid-for output (wages without goods for staff gone by month end) are both artefacts of
   when output is counted; output proportional to the time a worker is employed would remove both,
   with the steady arm's default rate.
5. **Measurement.** Investment as new units only, the return gate's own-price impact (it blocks the
   largest firms at about 34 firms a node), and an employer exit rate over staffed firms.

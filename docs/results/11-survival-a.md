# Firm survival, plan A: the labour market and the firm's books

Every measured number below comes from `results/survival_a.json`, written by `uv run python -m
experiments.survival_a --workers 8 --out results` at commit a40b71b, after spec Amendment 1, the
audit fixes of 977a0c6 and the fixes of an outside review (the first note below; 1,000 agents, 10
nodes, 360 months with the first 120 discarded, `size`; seeds 0 to 4, `seeds`; 30 arms of five seeds
each plus five runs of capital A's `capital` arm with no survival config, 155 runs in all,
`run_seconds`; wall time 1,831 s, `wall_time_s`). The first run, before the amendment and the audit
fixes, is kept as `results/survival_a_v1.json` (same command, same seeds and arms; wall time 2,400
s); numbers from it are marked "first run". `results/` is git-ignored, so the command regenerates
the current file; the runs are deterministic. Where a number is not a field of the JSON but is
computed from its fields, the text says "computed" and gives the method.

**Re-run on 2026-12-09 after fixes 3.1 and 3.3 of the outside review.** An outside review of the
code found two errors in the model's books that this experiment reaches. Fix 3.1: step 1c booked the
whole coins of each month's write-down and dropped the rest, so wear under a coin a month never
became a cost, and an order that bought no unit was never one either; each head now carries its
unbooked milli-coins from month to month, and the coins of an order that buys no unit become the
next month's wear. Fix 3.3 takes a bail-in cut of a books firm's cash out of its undrawn profit,
which the owner could otherwise still draw. Every arm but `exit` and `wages_exit` holds capital, and
the books arms keep firm books, so both fixes reach this experiment. Both commands were run again at
commit a40b71b, and every number below and every statement about the seed spread were derived again
from the new JSON. Against the 2026-12-08 run (its figures are quoted only in this note):

- `exit` and `wages_exit`, which hold no capital, are identical in every field but the new
  `mean_unit_price` (computed by comparing the two JSON files' rows); the other 28 arms moved. All
  seven checks are still true.
- The headline levels. Survival at 12 months was 53.4 ± 2.9% in `books` and is 56.5 ± 4.5%, the
  employer reading 35.3 ± 2.0% and 37.8 ± 4.0%; in `wages` survival was 56.2 ± 2.2% and is
  54.8 ± 2.7%, in `capital` 23.1 ± 0.29% and 22.9 ± 0.50%.
- **Findings:** results now outside their previous seed spread (the new mean more than one previous
  sd from the old one), none isolated. Banks fail more often in `books`, 18.2 ± 22 a run against
  4.80 ± 5.1, on four seeds instead of three; on seed 2, with 56 failures, the price level falls to
  26.1 coins and capitalist revenue to 19,587 coins a month, a deflation no seed showed before
  (section 5). Its seeds' spread widens most of `books`' readings: survival at 12 months rose by
  more than one previous sd (above), the solvent share of exits from 86.0 ± 1.1% to 87.6 ± 2.9%, and
  recoveries on written-off claims fell from 3,844 ± 442 to 2,998 ± 1,679 coins a run. In `wages`
  the cut share of stayer-years rose from 3.97 ± 0.52% to 5.03 ± 1.5% and the price drift fell from
  1.05 ± 0.13 to 0.883 ± 0.24; in `wages_taylor` vacancy raises fell from 213 ± 14 to 179 ± 19 a
  year; in `books_only` the hazard of firms with 5 or more staff rose from 0.263 ± 0.041% to
  0.382 ± 0.070% a month; in `capital` survival at 60 months rose from 0.702 ± 0.037% to
  0.743 ± 0.035% (as in capital A). The rest are moves of one to three previous sds in wage-change
  shares, hazards, exit counts and sweep readings.
- Wording that changed with the spread. The `search` step now moves unemployment beyond its spread
  (−0.601 ± 0.81 points before, −0.871 ± 0.66 now). No Phillips slope or correlation is beyond its
  spread any more: `wages_taylor`'s (0.104 ± 0.075 and 0.230 ± 0.17 before) and `wages_rent`'s
  correlation (0.134 ± 0.12) are now inside it, as is `wages_vu`'s negative Beveridge correlation
  (−0.130 ± 0.091 before, 0.0400 ± 0.13 now), while `books`' Beveridge correlation, positive, is now
  beyond it (0.235 ± 0.25 before, 0.153 ± 0.069 now; section 4). `wages_vu`'s Taylor gap is zero
  within the spread (−0.157 ± 0.073 before, −0.142 ± 0.40 now). On top of layer 1 the books no
  longer raise owners' spending or profit beyond the spread (2,083 ± 967 and 1,630 ± 974 coins a
  month before, 1,383 ± 1,399 and 1,096 ± 1,750 now), because of seed 2 (section 6). In the sweeps,
  a search sample of 7 no longer moves unemployment, searching unemployment or the no-change share
  beyond the spread, and a sample of 3 now moves the cut share (−0.993 ± 0.89 points);
  `dormancy_max` 12 now lowers the employer reading narrowly beyond the spread (−1.51 ± 1.1 points,
  0.951 ± 2.2 before), and a 62-day buffer no longer moves the solvent share beyond it (5.43 ± 2.1
  points before, 2.56 ± 2.9 now). Several steps change sign inside their spread. `wages_rent`'s
  unemployment, 20.2 ± 1.0%, is now above `capital`'s.
- The seed-0 diagnostics were run again on the same commit. Firing to n\* runs at 15.2 to 16.1% of
  employment a month (15.1 to 15.7% before), and `books`' employment on seed 0 now peaks in the
  first 48-month block rather than the third, with no upward trend (section 5).
- The rows now also carry `mean_unit_price`, the coins paid per unit sold (finding 3.2 of the
  review), beside the price level `mean_price` that this document reads.

**Re-run on 2026-12-08 after the audit fixes.** Kept as written then: its present-tense figures are
those of the 2026-12-08 run, which the re-run above replaces. The audit fixes of commit 977a0c6
(validation, records, banking and survival logic) changed the code under every arm of this
experiment. It was run again and this document rewritten from the new JSON; every statement about
what is inside or beyond the seed spread was derived again from the new numbers. Against the
previous run (commit ecd36e5; not kept in this JSON, its figures are quoted only in this note):

- No arm is row-identical to the previous run, capital A's `capital` and `exit` included (computed
  by comparing the two JSON files' rows). All seven checks are still true.
- The moves are small. Paired by seed, the re-run moves survival at 12 months inside its seed spread
  in 28 of the 30 arms, and the employer reading in all 30. In `books` survival at a year was
  54.6 ± 2.9% and is 53.4 ± 2.9% (change −1.22 ± 1.6 points), the employer reading 36.5 ± 3.1% and
  35.3 ± 2.0% (−1.21 ± 2.2); in `wages` survival was 56.6 ± 0.96% and is 56.2 ± 2.2%, in `capital`
  23.0 ± 0.17% and 23.1 ± 0.29%.
- `books`' policy rate was 5.71 ± 8.1%/yr, because one seed averaged 20.3%; it is 2.26 ± 0.69%. The
  previous version said banks fail on two seeds of `books`; its counts per seed (6, 0, 0, 20, 1)
  were three seeds, as now (11, 0, 0, 9, 4).
- Wording that changed with the spread: the `search` step no longer moves unemployment beyond its
  spread (−0.628 ± 0.41 points before, −0.601 ± 0.81 now); the Taylor gap of `wages_taylor` was zero
  within its spread (−0.229 ± 0.38) and is now beyond it (−0.271 ± 0.096); the arms with a Phillips
  or a Beveridge sign beyond the spread are no longer the same ones (section 4); rent sharing, a
  48-month cut patience and a search sample of 3 no longer move a wage-change share beyond the
  spread (sections 4 and 8).
- The seed-0 diagnostics were measured again on the current code ("Diagnostics that are not in the
  JSON", below).

"a ± b" is the mean and sample standard deviation (ddof 1) over the five seeds, as stored in
`summary` (`mean`, `sd`, `n`); n is 5 unless a cell says otherwise. **Steps are paired by seed**: an
arm and its baseline share the graph and the generator keys of each seed, the per-seed difference
arm − baseline is taken first, and its mean ± sd is given (`steps`, or "computed" from `rows` for
pairs that are not a step of the JSON; a "first run → now" change is the per-seed difference of the
same arm across the two files, computed the same way; the first run predates the audit fixes as well
as the amendment, so the change holds both). A step **exceeds the seed spread** when its mean is
larger than its sd. Explanations are labelled **tested** (a run isolates the cause), **likely** or
**consistent with** (not isolated). **Mechanical** marks a result that follows from the model's
rules. Shares, rates, survival and hazards are in percent (the field × 100); money is in coins; pool
terms are monthly means in coins.

**Diagnostics that are not in the JSON.** Seed 0 of six arms (`search`, `wages`, `wages_taylor`,
`books`, `books_guarantee`, `books_only`) is run again at full size by `uv run python -m
experiments.survival_a_diagnostics --workers 8 --out results`, which writes
`results/survival_a_diagnostics.json` (six runs, `run_seconds`; run on 2026-12-09, on the same model
and experiment code as `survival_a.json`). Read-only wrappers count the separations by cause and the
guarantee's calls; monthly employment, searching, posted wages and prices are read from the records.
The module's docstring defines each measure, and every diagnostic figure below is a field of that
file's `diagnostics.<arm>` or is computed from those fields. Each wrapped run reproduces its arm's
seed-0 row of `survival_a.json` in every field (`checks.rows_match_survival_a` is true), so the
wrappers change nothing. Run on the code of this document's previous version (commit ecd36e5), a
scratch version of the same wrappers reproduced every diagnostic number that version gave. Every
such number is marked "diagnostic, seed 0"; one seed has no spread. The final review's
counterfactual runs (section "What the first run showed") were scratch runs on the first run's code;
they are cited as "tested in scratch, not in this JSON", without their numbers.

## 1. Setup

**The question.** The firm-survival design
(`docs/superpowers/specs/2026-11-29-firm-survival-design.md`) builds survival from causes, in five
layers, each behind switches that default off. Plan A is layers 1 and 2; this document measures
them, as amended (spec "Amendment 1"), against the check table of spec section 7 (the JSON's
`targets`, values and sources from `docs/reports/Firm survival for the ABM.md`):

- **Layer 1, the labour market.** A capitalist firm pays a posted wage, with no draw (arrears when
  it is short). At step 6c it posts vacancies up to n\* = min(n_MR, n_cash). n_MR is the largest
  staff m whose m-th worker adds at least a wage of revenue under the node's own clearing rule
  (price = spending ÷ units), at p̂, the node's revenue per unit over the last 12 months
  (`firing_window`; window spending ÷ window units), the same estimate for every firm at the node,
  young or old, and for founders. n_cash, the affordable staff, counts the revenue the kept staff
  will earn, p̂ × q(n). Job seekers sample 5 vacancies and take the best wage at or above their
  reservation wage, which falls 10% a month unemployed; the employed search with probability 0.1 a
  month; F1 fires at the head's activation down to n\*. A founder (a seeker whose search failed, H1)
  posts the wage its first hire asks, at most the local mean posted wage. Wages rise by up to 1.9%
  after a month of unfilled vacancies with no hire (if the hiring tests still pass), are cut by the
  same step after 24 months with no vacancy or in distress, and reset each year by 0.6 × inflation,
  floored at 0, without the slack term or the catch-up. Rent sharing (b = 0.1) and the Taylor rule's
  u\* (trailing 120-month mean of searching unemployment, or a V/U rule) are separate arms.
- **Layer 2, the firm's books.** A capitalist firm holds its own cash; the founder moves in up to 6
  months of the posted wage as equity; the owner draws profit above a buffer of 27 days of outlays
  (at least one payroll, and never the payroll still owed or committed this month) and may inject
  money if its continuation test passes; liability is limited (a `guarantee` arm makes the owner
  liable). Under the books a layoff decided at step 6c takes effect at once, before the month's
  work, and owes no final pay. The firm closes on its own books, for distress (a wage or loan
  payment it cannot make) or solvent (a trailing loss for 6 months, or more than 6 dormant months),
  and its cash pays its creditors, then its owner.

Everything runs on capital A's `capital` arm (the several-banks `layer2_banks5` base with the exit
rule and capital from internal funds), an all-capitalist economy: there are no co-ops or state firms
(`pool.noncapitalist_revenue` is 0 in every arm).

**The arms** (`arms`, `survival`; each step against `baselines`):

| arm | what it adds | baseline |
|---|---|---|
| `capital` | capital A's arm, rerun with records | – |
| `exit` | capital A's `exit` (no capital) | `capital` |
| `posted` | posted wage paid, no draw | `capital` |
| `search` | + vacancies, search, reservation wages, on-the-job search, firing to n\*, the founding wage | `posted` |
| `wages` | + vacancy raises, rigidity and cuts, the reset without slack or catch-up (layer 1) | `search` |
| `wages_taylor` / `wages_vu` | + adaptive u\* / the V/U rule | `wages` |
| `wages_rent` | + rent sharing | `wages` |
| `wages_exit` | `wages`'s switches on `exit` | `exit` |
| `books_only` | layer 2 on `capital`, without layer 1 | `capital` |
| `books` | layer 2 on `wages_taylor` (plan A's top) | `wages_taylor` |
| `books_guarantee` | + the owner guarantees the firm's debt | `books` |
| `wages_<field>_<value>`, `books_<field>_<value>` | one setting swept (section 8) | `wages`, `books` |

**The measurement window** (`window`) is months 121 to 360; measures cover capitalist firms.
Survival is the Kaplan-Meier curve of the firms born in the window, read two ways as in
`docs/results/10-capital-a.md`: **dormancy counted as alive** (`survival_*`, `median_life`) and
**the employer reading** (`survival_employer_*`, `median_life_employer`: the first dormant month end
is the exit; the BLS comparison). Hazards follow every firm alive at a window month end; hazard by
size counts staffed firms only (staff 1, 2–4, 5+ at month t, exit in t+1). Size by age is the mean
staff of the firms alive, dormant ones (0 staff) included. `exit_rate` divides the window's
capitalist exits by its capitalist firm month ends, dormant firms included.

Rules the reading depends on:

- **Searching unemployment** (`searching_unemployment`) counts job seekers (no employer, no firm of
  their own) over N; `unemployment` is the class share, which also holds dormant heads.
- **Wage changes** (`wage_changes`) are Grigsby's stayers: a worker in the same firm 12 months
  apart, comparing the firm's **posted** wage at both ends. Arrears (a wage paid short) are not
  cuts. `raises_per_year` and `cuts_per_year` count the firms' vacancy raises and cuts (the annual
  reset is neither).
- **Buffer days** (`buffer_days`) are 30 × firm cash ÷ trailing mean monthly outlays, over
  capitalist firm-months with outlays; firm cash exists only under the books, so they are measured
  in the books arms only. Founding stakes (`founding_stake`) are founding equity in months of the
  founder's posted wage (books arms only).
- **Draws and injections** are totals and per capitalist firm-month; injections are not split by
  where they happen (payroll, a loan payment, a called line).
- **Final pay.** Under the books a layoff decided at 6c owes nothing; a worker fired later in the
  month (F1) is owed the month's wage. Without the books (`search`, `wages` and their variants)
  every F1 firing still pays a full month's final pay (Amendment 1's R5 is a books rule).

**Checks.** All seven `checks` are true in both files: the money identity M + E − L = M₀ + E₀ + C
and every bank's books exact every month of every run (`identity_exact`, `bank_books_exact`); the
capital identity (`capital_identity_exact`); the firm-cash identity, firm cash changing only by its
booked flows (`firm_cash_exact`); the profit-pool identity of section 6, against the economy's own
terms (`pool_exact`); no agent money or firm cash below 0 (`nonnegative`); and `capital` equal to
capital A's `capital` arm on every seed in final money, per-agent money, homes, employers and goods
sold every month (`capital_matches_capital_a`). The `capital` row matches
`docs/results/10-capital-a.md` (survival at 12 months 22.9 ± 0.50).

## What the first run showed and what changed

**The first run collapsed.** Its accounting was exact, but layer 1 emptied the firms. Adding search
and firing (`search` − `posted`) raised unemployment by 31.5 ± 1.9 points to 51.8%; with the wage
rules (`wages`) it reached 69.1 ± 2.6%, 53.9 ± 3.4% of agents searching, and the price level drifted
up 2.78 ± 0.65-fold over the window. In `books`, plan A's top, 3.18 ± 0.13% of new firms were alive
at a year (0.670 ± 0.13% in the employer reading, against 79.6%), the monthly hazard at age 1 was
16.3 ± 1.5% (target 2.03%), firms exited at 18.2 ± 0.19% a month, and 38.8 ± 1.1% of exits were a
first short payroll. The Taylor gap, built in to average zero, was 8.08 ± 1.3 points in
`wages_taylor`: searching unemployment trended up through the window. Plan A made survival worse
than `capital` (23.0 ± 0.17% in that file) in every layer-1 arm.

**Five rule defects, found by the final review.** The review instrumented the first run's code and
removed each suspected cause in scratch counterfactual runs, one at a time and together, at a quick
size and at full size (tested in scratch, not in this JSON). It ranked:

- **R1, n_MR all or nothing (tested in scratch).** n_MR used today's market share s for every m, so
  the marginal revenue p(1 − s)Δq did not fall with m and n_MR was 0 or the whole staff: firms with
  a large share fired everyone.
- **R2, a one-month price (tested in scratch).** n_MR, vacancies and founding read one month of the
  firm's own sales (one month at age 1) or of the node's price. Node prices became a cobweb (hire on
  a high price, flood the node, fire on the crash), and founders were selected on price peaks. R1
  and R2 together were the largest cause of the collapse.
- **R3, no channel from unemployment to wages (tested in scratch).** Founders posted the local mean
  wage, cuts needed 24 months without a vacancy (which a hiring firm never reaches), and the annual
  reset, floored at 0, followed a price index the firms' own employment moved. With nominal spending
  fixed by the money stock, posted wages ratcheted up and employment down; this was the trend.
- **R4, affordability ignored the hires' revenue (tested in scratch; small).** A founder that
  qualified with one wage needed two to keep its worker, and was emptied in its founding month.
- **R5, one-strike books closures (tested in scratch; books only).** F1 fired at a random point in
  the month with a full month's final pay, so firing never lowered this month's bill; with one
  payroll of buffer, one loss month meant a short payroll and a distress closure. This is why the
  first run's hazard rose with size in `books`.

Spec Amendment 1 replaced the rules (R1: the exact revenue gain of the m-th worker under the
clearing rule; R2: p̂ the node's trailing price; R3: a founder posts its first hire's ask, at most
the local mean; R4: affordability counts p̂ × q(n); R5: books layoffs at 6c owe nothing), with no
new parameter. Three rulings followed: a unit sold into a node that sold nothing last month earns
p̂; final pay stays at month granularity (a 6c layoff owes nothing, a later leaver the month); and
R3 lives under `wage_search`, so the `search` step includes it and no arm isolates it. The fix
wave's re-review then found p̂, as a plain mean of monthly prices, overweighting thin months, so
most founders sold their first month below their own wage; p̂ became window spending ÷ window units
(tested in scratch, not in this JSON). Minor fixes in the same wave: the remainder coins of a short
payroll go to a drawn order of workers, a vacancy withdrawn by F1 no longer counts as unfilled, and
θ counts seekers as an integer.

**Before and after** (first run → now; the change is computed per seed, new − first run):

| measure | `search` first run | `search` now | `wages` first run | `wages` now | `books` first run | `books` now | `books` change |
|---|---|---|---|---|---|---|---|
| unemployment % | 51.8 ± 1.9 | 19.4 ± 0.57 | 69.1 ± 2.6 | 19.6 ± 0.64 | 62.6 ± 1.3 | 16.6 ± 0.48 | −45.9 ± 1.3 |
| searching unemployment % | 33.6 ± 1.6 | 15.5 ± 0.48 | 53.9 ± 3.4 | 15.6 ± 0.37 | 43.5 ± 1.1 | 11.5 ± 0.45 | −32.0 ± 1.4 |
| survival 12 m % | 7.02 ± 0.60 | 57.5 ± 1.4 | 5.79 ± 0.19 | 54.8 ± 2.7 | 3.18 ± 0.13 | 56.5 ± 4.5 | 53.3 ± 4.4 |
| employer 12 m % | 0.979 ± 0.13 | 23.8 ± 1.9 | 0.920 ± 0.093 | 21.0 ± 2.1 | 0.670 ± 0.13 | 37.8 ± 4.0 | 37.1 ± 3.9 |
| hazard at age 1 %/month | 10.5 ± 0.55 | 5.20 ± 0.28 | 9.80 ± 0.23 | 5.01 ± 0.16 | 16.3 ± 1.5 | 5.88 ± 0.28 | −10.4 ± 1.4 |
| exit rate %/month | 13.8 ± 0.42 | 4.68 ± 0.12 | 15.6 ± 0.23 | 4.74 ± 0.22 | 18.2 ± 0.19 | 4.96 ± 0.40 | −13.2 ± 0.35 |
| dormant share % | 55.1 ± 1.1 | 16.4 ± 0.73 | 59.4 ± 0.93 | 16.4 ± 1.5 | 59.4 ± 1.1 | 21.9 ± 1.6 | −37.5 ± 1.2 |
| price drift (month 360 ÷ 121) | 1.28 ± 0.079 | 0.829 ± 0.18 | 2.78 ± 0.65 | 0.883 ± 0.24 | 1.48 ± 0.62 | 1.03 ± 0.061 | −0.458 ± 0.61 |
| distress-wage share of exits % | – | – | – | – | 38.8 ± 1.1 | 6.83 ± 0.41 | −32.0 ± 0.86 |

Fields: `unemployment`, `searching_unemployment`, `survival_12m`, `survival_employer_12m`,
`hazard_age.12_24`, `exit_rate`, `dormant_share`, `price_drift`, `exit_shares.distress_wage`, in
both files. `capital`, `exit`, `posted` and `books_only` use none of the amended rules: before the
audit fixes they were identical in the two files (every field of every seed), so their first run →
now changes come from the audit fixes and the outside review's fixes alone, not from the amendment.
Those are small: survival at 12 months moves by −0.119 ± 0.42 points in `capital`, −0.595 ± 0.98 in
`exit`, 0.00496 ± 0.32 in `posted` and −0.871 ± 1.7 in `books_only`, each inside its spread
(computed per seed across the two files).

The amendment removes the collapse. Unemployment falls back to about `capital`'s level
(19.7 ± 0.076%) or below in every layer-1 arm, `wages_rent` (20.2 ± 1.0%) the only one above it: by
−49.5 ± 2.2 points in `wages`, beyond the spread. Survival at a year rises in every layer-1 arm, in
both readings, beyond the spread; in `books` the employer reading rises by 37.1 ± 3.9 points to
37.8%, twice `capital`'s 17.5%. The Taylor gap is now a fraction of a point (−0.267 ± 0.44 points in
`books`, zero within the spread; −0.275 ± 0.19 in `wages_taylor`, beyond its spread and negative on
every seed) and the price level no longer drifts beyond its spread (0.883 ± 0.24 in `wages`):
**consistent with** a labour market that no longer trends up (section 5 checks seed 0's paths). The
JSON cannot divide the improvement between R1–R5 and the p̂ fix: they change the same arms at once.

## 2. Posted wages

The amendment does not touch `capital` or `posted`: before the audit fixes both were identical in
the two files, and the re-run moves them little (the note under the table above).

| measure | `capital` | `posted` | step |
|---|---|---|---|
| survival 12 m % | 22.9 ± 0.50 | 16.6 ± 0.42 | −6.22 ± 0.64 |
| employer 12 m % | 17.5 ± 0.59 | 12.9 ± 0.31 | −4.65 ± 0.68 |
| hazard 0–12 m % | 10.7 ± 0.12 | 12.3 ± 0.13 | 1.60 ± 0.17 |
| exit rate %/month | 9.37 ± 0.14 | 11.4 ± 0.098 | 2.07 ± 0.21 |
| wage-bill share of capitalist revenue % | 105 ± 0.24 | 108 ± 0.25 | 2.87 ± 0.30 |
| margin (profit ÷ capitalist revenue) % | −5.20 ± 0.24 | −8.08 ± 0.25 | −2.87 ± 0.30 |
| firm default %/loan-month | 5.82 ± 0.26 | 6.95 ± 0.21 | 1.12 ± 0.32 |
| unemployment % | 19.7 ± 0.076 | 20.3 ± 0.30 | 0.537 ± 0.34 |

Fields: `survival_12m`, `survival_employer_12m`, `hazard_age.0_12`, `exit_rate`, `wage_bill_share`,
`pool.margin`, `firm_defaults_per_loan_month`, `unemployment`.

The spec expected posted wages to remove profit noise. The JSON does not measure profit noise (the
noise ÷ type-spread ratio is plan B's, with types), so this section reports what it does measure.
Paying the posted wage in full every month, with no vacancies or firing rule of its own, raises the
wage bill above the capitalist firms' revenue (108%, a margin of −8.08%), and every survival measure
falls, beyond the spread: survival at 12 months by −6.22 ± 0.64 points, the employer reading by
−4.65 ± 0.68. **Consistent with** a higher wage bill on about the same revenue (capitalist revenue
532 ± 109 coins a month); the JSON does not separate the wage's level from its noise. Class shares
barely move (unemployment 0.537 ± 0.34 points).

## 3. Search and firing

| measure | `posted` | `search` | `wages` | step `search` − `posted` |
|---|---|---|---|---|
| vacancies a month (month-end stock) | 0 ± 0 | 219 ± 8.7 | 205 ± 10 | 219 ± 8.7 |
| unemployment % | 20.3 ± 0.30 | 19.4 ± 0.57 | 19.6 ± 0.64 | −0.871 ± 0.66 |
| searching unemployment % | – | 15.5 ± 0.48 | 15.6 ± 0.37 | – |
| job-to-job moves % per employed month | – | 5.15 ± 0.32 | 5.39 ± 0.22 | – |
| workers % / capitalists % | 53.8 ± 0.31 / 25.9 ± 0.40 | 60.7 ± 0.83 / 19.9 ± 0.88 | 60.1 ± 0.72 / 20.3 ± 1.0 | 6.94 ± 0.89 / −6.07 ± 0.60 |
| capitalist firms | 319 ± 4.2 | 238 ± 10 | 243 ± 9.0 | −81.4 ± 7.4 |
| dormant share of capitalist firms % | 18.7 ± 0.33 | 16.4 ± 0.73 | 16.4 ± 1.5 | −2.30 ± 0.69 |
| survival 12 m % | 16.6 ± 0.42 | 57.5 ± 1.4 | 54.8 ± 2.7 | 40.8 ± 1.6 |
| employer 12 m % | 12.9 ± 0.31 | 23.8 ± 1.9 | 21.0 ± 2.1 | 10.9 ± 2.1 |
| employer median life, months | 4.00 ± 0 | 5.80 ± 0.45 | 5.20 ± 0.45 | 1.80 ± 0.45 |
| exit rate %/month | 11.4 ± 0.098 | 4.68 ± 0.12 | 4.74 ± 0.22 | −6.76 ± 0.16 |
| size at age 0–12 m (staff) | 1.48 ± 0.013 | 2.27 ± 0.17 | 2.10 ± 0.11 | 0.793 ± 0.17 |
| wage-bill share % | 108 ± 0.25 | 78.7 ± 0.90 | 78.0 ± 0.55 | −29.4 ± 1.1 |
| mean price | 47.0 ± 0.12 | 56.7 ± 2.2 | 57.8 ± 2.6 | 9.70 ± 2.2 |

Fields: `vacancies_month`, `unemployment`, `searching_unemployment`, `job_to_job_rate`,
`worker_share`, `capitalist_share`, `capitalist_firms`, `dormant_share`, `survival_*`,
`median_life_employer`, `exit_rate`, `size_age.0_12`, `wage_bill_share`, `mean_price`.

**Search and firing now keep the firms staffed.** Unemployment moves by −0.871 ± 0.66 points (beyond
the spread), to 19.4%, of which 15.5% are searching; the dormant share of capitalist firms moves by
−2.30 ± 0.69 points. There are fewer capitalist firms (−81.4 ± 7.4), and more agents are workers
(6.94 ± 0.89 points). Survival at 12 months rises by 40.8 ± 1.6 points and the employer reading by
10.9 ± 2.1, both beyond the spread; the exit rate moves by −6.76 ± 0.16 points. A new firm starts
larger (2.27 staff in its first year against 1.48). The firms that keep staff earn a margin: the
wage-bill share moves by −29.4 ± 1.1 points to 78.7%. This step contains the founding wage (R3) as
well as the vacancy, search and firing rules, since R3 lives under the same switch; the JSON cannot
separate them.

**Job-to-job moves** are 5.15% of employed months in `search` (first run 1.23%); on-the-job search
drives about three tenths of them (the φ = 0 sweep, section 8).

**Separations are frequent** (diagnostic, seed 0, window months 121–360, as % of employment at the
start of the month):

| arm | F1 fires | 6c layoffs | job-to-job moves | arrears quits | employer changed, all causes |
|---|---|---|---|---|---|
| `search` | 15.2 | 0.0 | 5.0 | 3.3 | 20.7 |
| `wages` | 15.9 | 0.0 | 5.4 | 3.8 | 21.9 |
| `books` | 0.1 | 16.1 | 1.3 | 0.0 | 17.9 |
| `books_only` | 20.5 | 0.0 | 0.0 | 0.0 | 18.0 |

"Employer changed" counts workers employed at the start of a month whose employer at its end differs
(closures included; a worker fired and rehired by the same firm within the month is not counted, so
it can be below the sum). Firing to n\* runs at 15.2 to 16.1% of employment a month in the layer-1
arms (F1 at activations without the books, 6c layoffs with them), far above observed layoff rates;
`books_only` shows that capital A's own F1 rule, without layer 1, already fires at a fifth of
employment a month. Without the books every F1 firing pays a full month's final pay (**mechanical**,
R5 is a books rule); arrears quits (3.8% in `wages`) follow short payrolls, and nearly vanish under
the books (0.03%). The re-review measured the layoffs as cuts of about half the firm on average
(scratch, quick size).

## 4. Wage setting

| measure | target | `wages` | `wages_taylor` | `wages_vu` | `wages_rent` | `wages_exit` | `books` |
|---|---|---|---|---|---|---|---|
| stayers, no change % | ≈33 | 41.8 ± 2.6 | 45.3 ± 4.2 | 47.7 ± 4.7 | 40.9 ± 3.3 | 51.1 ± 0.92 | 59.1 ± 4.6 |
| stayers, cut % | 2.4 | 5.03 ± 1.5 | 5.64 ± 1.2 | 4.87 ± 0.18 | 4.96 ± 0.53 | 2.51 ± 1.4 | 0.758 ± 0.20 |
| stayers, raise % | – | 53.2 ± 3.8 | 49.1 ± 3.6 | 47.4 ± 4.7 | 54.1 ± 3.2 | 46.4 ± 1.5 | 40.2 ± 4.8 |
| stayer worker-years | – | 822 ± 118 | 1,194 ± 101 | 1,138 ± 237 | 759 ± 129 | 470 ± 65 | 1,371 ± 296 |
| vacancy raises a year | – | 198 ± 21 | 179 ± 19 | 186 ± 27 | 201 ± 19 | 132 ± 23 | 96.3 ± 12 |
| cuts a year | – | 242 ± 5.7 | 258 ± 5.9 | 252 ± 12 | 250 ± 5.9 | 156 ± 9.2 | 319 ± 53 |
| Phillips slope | > 0 | −0.0642 ± 0.097 | 0.0324 ± 0.20 | 0.0461 ± 0.087 | 0.0710 ± 0.18 | 0.118 ± 0.27 | 0.101 ± 0.14 |
| Phillips correlation | > 0 | −0.137 ± 0.22 | 0.130 ± 0.32 | 0.0409 ± 0.12 | 0.114 ± 0.34 | 0.216 ± 0.30 | 0.117 ± 0.18 |
| Beveridge correlation | < 0 | −0.0348 ± 0.29 | −0.0304 ± 0.35 | 0.0400 ± 0.13 | 0.0618 ± 0.17 | 0.224 ± 0.21 | 0.153 ± 0.069 |
| wage-bill share % | – | 78.0 ± 0.55 | 77.6 ± 0.53 | 77.6 ± 0.36 | 78.2 ± 0.57 | 80.2 ± 0.50 | 72.0 ± 0.62 |
| margin % | 15–20 | 22.0 ± 0.55 | 22.4 ± 0.53 | 22.4 ± 0.36 | 21.8 ± 0.57 | 19.8 ± 0.50 | 28.0 ± 0.62 |
| price drift (month 360 ÷ 121) | – | 0.883 ± 0.24 | 0.969 ± 0.094 | 0.912 ± 0.087 | 1.03 ± 0.20 | 1.03 ± 0.098 | 1.03 ± 0.061 |

Fields: `wage_changes.*`, `raises_per_year`, `cuts_per_year`, `phillips_beveridge.*` (annual
posted-wage growth, staff-weighted, on the yearly vacancy rate; 19 years a run), `wage_bill_share`,
`pool.margin`, `price_drift`. The margin target is the report's "15–20% of revenue above the owner's
threshold that the survival fit needs".

- **Vacancy raises now happen**: 198 ± 21 a year in `wages` and 96.3 ± 12 in `books`, against none
  in the first run (0 ± 0). Firms also cut, 242 ± 5.7 times a year in `wages`. The first run's note
  that raises were blocked by the hiring test at thin margins, and that dormant firms took most
  distress cuts, came from the first run's code and is not re-measured here.
- **Stayers' wages.** In `wages` 41.8% of 822 stayer-years a run keep their wage, against Grigsby's
  third, and 5.03 ± 1.5% are cut, against 2.4%; 53.2% rise. In `books` 59.1 ± 4.6% keep their wage
  and 0.758 ± 0.20% are cut. The measure compares **posted** wages; a wage paid short is not a cut,
  so arrears are missing from the cut share (**mechanical**). The raises combine vacancy raises and
  the annual reset; the JSON does not split them. The sweeps move the shares as the rules say
  (section 8).
- **Phillips and Beveridge: not found.** The Phillips slope is −0.0642 ± 0.097 in `wages` and
  0.101 ± 0.14 in `books`; the Beveridge correlation −0.0348 ± 0.29 and 0.153 ± 0.069. No arm has a
  Phillips slope or correlation beyond its spread, `search` without the wage rules included
  (`wages_taylor` 0.0324 ± 0.20 and 0.130 ± 0.32; `wages_rent`'s correlation 0.114 ± 0.34). Two
  Beveridge correlations exceed their spread, `books`' and `wages_exit`'s (0.224 ± 0.21), and both
  are positive, the wrong sign; the others are inside it (`search` −0.0768 ± 0.28, `wages_taylor`
  −0.0304 ± 0.35, `wages_vu` 0.0400 ± 0.13). No arm has either curve with the expected sign. With 19
  yearly points a run and a price level that drifts within its spread (0.883 ± 0.24 in `wages`), the
  wage and vacancy series have little variation to correlate. **Consistent with** the stationarity
  of the amended model; not isolated.
- **The wage-bill share and the margin.** The margin is 22.0% in `wages` and 28.0% in `books`, at or
  above the 15–20% the survival fit was thought to need; survival improves, but stays far below the
  targets (section 5).

**The Taylor arms.** The fixed rule reads the share of agents without a job or a firm against a u\*
of 25%; with unemployment near 19.6% the rate in `wages` is 8.40 ± 0.84%/yr. The adaptive u\* moves
it by −5.12 ± 1.4 points to 3.28%, the V/U rule by −3.30 ± 2.6. **The Taylor gap is a fraction of a
point in every arm**, against 8.08 ± 1.3 points in the first run. In `books` it is −0.267 ± 0.44
points, zero within the spread, as it must be if searching unemployment has no trend. In
`wages_taylor` it is −0.275 ± 0.19, beyond its spread and negative on every seed (not isolated;
section 5 has seed 0's path). In `wages_vu` it is −0.142 ± 0.40, zero within the spread; there
`taylor_gap` is searching u − the trailing 120-month mean, not the V/U rule's own gap. The adaptive
u\* moves survival at 12 months by 0.403 ± 3.0 points (inside the spread) and searching unemployment
by −1.18 ± 0.53 (beyond the spread).

**Rent sharing** moves none of these beyond the spread: survival at 12 months by 0.566 ± 1.8 points,
unemployment by 0.638 ± 1.2, the no-change share by −0.907 ± 5.5. **`wages_exit`**, layer 1 on
capital A's `exit` arm, raises survival at 12 months by 26.4 ± 0.76 points against `exit` and the
employer reading by 3.75 ± 1.1, both beyond the spread; unemployment moves by −1.70 ± 0.75. Its pool
has no investment (`exit` has no capital).

## 5. Firm books

| measure | target | `capital` | `books_only` | `wages_taylor` | `books` |
|---|---|---|---|---|---|
| survival 12 m % | 79.6 | 22.9 ± 0.50 | 31.1 ± 1.5 | 55.2 ± 1.1 | 56.5 ± 4.5 |
| survival 60 m % | 50.6 | 0.743 ± 0.035 | 1.54 ± 0.10 | 7.43 ± 0.56 | 3.63 ± 1.5 |
| survival 120 m % | 34.7 | 0.0331 ± 0.021 (n = 3) | 0.304 ± 0.069 | 1.29 ± 0.75 | 0.252 ± 0.19 (n = 4) |
| employer 12 m % | 79.6 | 17.5 ± 0.59 | 17.9 ± 1.3 | 19.9 ± 1.2 | 37.8 ± 4.0 |
| employer 60 m % | 50.6 | 0.473 ± 0.077 | 1.08 ± 0.066 | 1.10 ± 0.22 | 2.58 ± 1.1 |
| employer 120 m % | 34.7 | 0.0259 ± 0.012 (n = 2) | 0.241 ± 0.032 | 0.297 ± 0.26 (n = 4) | 0.214 ± 0.15 (n = 4) |
| median life / employer, months | – | 6.00 / 4.00 | 8.00 / 3.80 | 14.6 / 5.20 | 14.6 / 8.60 |
| hazard 0–12 m %/month | – | 10.7 ± 0.12 | 7.80 ± 0.23 | 4.66 ± 0.12 | 4.31 ± 0.52 |
| hazard 12–24 m (age 1) %/month | 2.03 | 6.73 ± 0.13 | 7.07 ± 0.27 | 4.89 ± 0.27 | 5.88 ± 0.28 |
| hazard 24–60 m % | – | 6.82 ± 0.18 | 6.10 ± 0.17 | 3.98 ± 0.11 | 5.37 ± 0.54 |
| hazard 60–120 m % | – | 5.89 ± 0.82 | 3.56 ± 0.30 | 3.06 ± 0.43 | 5.68 ± 1.4 |
| hazard, staff 1 % | falls with size | 8.49 ± 0.12 | 1.46 ± 0.032 | 3.91 ± 0.094 | 1.43 ± 0.31 |
| hazard, staff 2–4 % | | 3.57 ± 0.090 | 0.850 ± 0.050 | 3.50 ± 0.13 | 0.846 ± 0.17 |
| hazard, staff 5+ % | | 0.573 ± 0.16 | 0.382 ± 0.070 | 2.76 ± 0.11 | 0.744 ± 0.098 |
| exit rate %/month | 0.6–0.9 | 9.37 ± 0.14 | 7.24 ± 0.18 | 4.38 ± 0.14 | 4.96 ± 0.40 |
| entry rate %/firm-month | – | 9.41 ± 0.12 | 7.29 ± 0.17 | 4.41 ± 0.14 | 5.00 ± 0.46 |
| dormant share % | – | 18.2 ± 0.45 | 34.0 ± 1.1 | 14.3 ± 0.83 | 21.9 ± 1.6 |
| size 0–12 / 12–24 / 24–60 / 60–120 m | 6 → 24 | 1.41 / 1.82 / 1.87 / 2.59 | 0.949 / 1.11 / 1.55 / 3.40 | 2.01 / 2.68 / 2.62 / 2.44 | 2.63 / 3.09 / 3.10 / 3.03 |
| unemployment / searching % | – | 19.7 / – | 21.5 / – | 18.1 / 14.4 | 16.6 / 11.5 |

Fields: `survival_*`, `median_life*`, `hazard_age.*`, `hazard_size.*`, `exit_rate`, `entry_rate`,
`dormant_share`, `size_age.*` (means; the sds are in the JSON), `unemployment`,
`searching_unemployment`. Survival at 120 months has few firms at risk: it is finite on three seeds
of `capital` (0.0331 ± 0.021 (n = 3)), and the employer reading on four seeds of `wages_taylor` and
of `books`.

**Survival against the targets.** No arm comes near 79.6 / 50.6 / 34.7%. In `books`, plan A's top,
56.5 ± 4.5% of new firms are alive at a year, 3.63 ± 1.5% at five years and, at ten,
0.252 ± 0.19 (n = 4) percent; in the employer reading 37.8 ± 4.0%, 2.58 ± 1.1% and
0.214 ± 0.15 (n = 4) percent. The monthly hazard at age 1 (12–24 months) is 5.88 ± 0.28%, about
three times 2.03%; the exit rate, 4.96 ± 0.40% a month, is several times the BDS 0.6–0.9%. Survival
is far off in level and in shape: hazards do not fall with age (4.31% in the first year, 5.88% at
age 1, 5.68% at ages 5–10 in `books`), so few firms reach five years. The hazard at age 1 above the
first year's is **consistent with** dormancy closures, which come more than 6 months after a firm
empties (most at ages 12–24 months, below).

**The books on top of layer 1** (`books` − `wages_taylor`) move survival at 12 months by 1.29 ± 5.2
points (inside the spread) and the employer reading by 17.9 ± 4.6 (beyond the spread): under the
books the dormant share is higher (7.66 ± 2.3 points), but a staffed firm keeps its staff longer
(employer median life 8.60 months against 5.20). The hazard at age 1 moves by 0.993 ± 0.47 points
(beyond the spread); the exit rate by 0.580 ± 0.51 (beyond the spread).

**Hazard by size now falls with size** in `books` (1.43% → 0.846% → 0.744% a month for staffed
firms), as expected and as in `books_only`; in the first run it rose (18.5% → 23.6%). **Consistent
with** R5: a layoff at 6c no longer leaves a bigger payroll short. Staffed firms close far less
often than firms in their first year as a whole, since most closures are of dormant firms (below).

**Size by age** barely rises: in `books` from 2.63 staff in the first year to 3.10 at ages 2–5,
1.18 ± 0.070 times (computed per seed), against the benchmark's fourfold rise from 6. New firms
start with more staff than in the first run (0.675) and do not grow.

**Exits by cause** (`exit_shares.*`, % of window exits; counts a run in `exits.*`):

| arm | distress, wage % | distress, loan % | solvent, loss % | solvent, dormant % | solvent share % (target ≈33) |
|---|---|---|---|---|---|
| `books_only` | 0 ± 0 | 2.67 ± 0.41 | 49.8 ± 0.40 | 47.5 ± 0.32 | 97.3 ± 0.41 |
| `books` | 6.83 ± 0.41 | 5.59 ± 3.1 | 40.1 ± 2.4 | 47.4 ± 4.8 | 87.6 ± 2.9 |
| `books`, first run | 38.8 ± 1.1 | 4.83 ± 0.17 | 30.4 ± 0.58 | 26.0 ± 0.52 | 56.4 ± 0.96 |

The solvent share is 87.6% in `books`, further from Headd's ≈⅓ than in the first run (56.4%): the
one-strike distress closures of R5 are gone, and what is left is mostly firms that sit dormant or
lose money for 6 months. In `books_only` there is no distress for wages (W1's draw pays what the
firm holds; **mechanical**).

- **Solvent closures are of empty firms.** Of the 1,117 solvent-loss closures a run in `books`,
  1,045 had no staff the month before and 877 were in their first year. Of the 1,301 dormancy
  closures, 582 come at ages 12–24 months (`exits_age.*`, `exits_size.*`).
- **Distress for wages** (188 exits a run) now falls on bigger firms: 28.2 with one worker, 76.4
  with 2–4 and 81.8 with 5 or more; by age, 118 in the first year, 43.0 at 12–24 months and 24.0 at
  24–60. The first run had 5,427 a run, 3,540 of them at one-worker firms.

**Why new firms still close.** Founding equity is thin: a median 3.08 ± 0.42 months of the posted
wage (quartiles 2.02–4.95), against the 6–8 months of KFS owners; the 6-month cap binds for at most
a quarter of founders (**mechanical**, equity is min(the founder's net money, 6 wages)). Founders
hold more than in the first run (1.77 ± 0.020), **consistent with** the founding wage now set at the
hire's ask (R3), which lowers the wage in which the stake is counted. Lowering the cap to 2 months
lowers survival beyond the spread (section 8), so equity matters (**tested**, one setting). The rest
is **likely**, not isolated: a one-worker firm's revenue is noisy, and with no owner's own unit
(layer 3) or founding choice (layer 5) a new firm that sells little goes dormant and is closed 6
months later.

**Layer 1 against the books: who makes the churn** (computed per seed from `rows`; "L1" is
`wages_taylor` − `capital`, "books alone" `books_only` − `capital`, "books on L1" `books` −
`wages_taylor`, and the interaction books on L1 − books alone):

| | exit rate pts | survival 12 m pts | employer 12 m pts |
|---|---|---|---|
| L1 | −4.99 ± 0.18 | 32.3 ± 1.1 | 2.42 ± 1.3 |
| books alone | −2.13 ± 0.26 | 8.22 ± 1.6 | 0.420 ± 1.3 |
| books on L1 | 0.580 ± 0.51 | 1.29 ± 5.2 | 17.9 ± 4.6 |
| interaction | 2.71 ± 0.54 | −6.93 ± 4.9 | 17.5 ± 4.8 |

Layer 1 now lowers churn: it halves the exit rate and more than doubles survival at a year against
`capital`. The books alone lower the exit rate and raise survival in the dormant-alive reading; on
top of layer 1 they mainly raise the employer reading. In the first run layer 1 made most of the
churn (L1 exit-rate step 6.83 ± 0.31 points, computed the same way).

**Draws, injections, buffers and recoveries:**

| measure | target | `books_only` | `books` | `books`, first run |
|---|---|---|---|---|
| draws, coins per capitalist firm-month | reported | 5.75 ± 0.18 | 9.45 ± 1.1 | 15.2 ± 1.1 |
| injections, coins per capitalist firm-month | reported | 3.24 ± 0.10 | 0.0499 ± 0.027 | 0.949 ± 0.097 |
| buffer days, median | 27 | 31.3 ± 0.19 | 36.5 ± 0.51 | 43.4 ± 1.3 |
| buffer days, quartiles | 13–62 | 15.3–55.1 | 17.9–62.6 | 14.3–83.9 |
| founding stake, months of the posted wage (median) | 6–8 | 1.72 ± 0.019 | 3.08 ± 0.42 | 1.77 ± 0.020 |
| recoveries on written-off claims, coins a run | – | 3,592 ± 662 | 2,998 ± 1,679 | 9,150 ± 2,378 |
| bank failures a run | – | 70.0 ± 38 | 18.2 ± 22 | 0 ± 0 |

Without posted wages (`books_only`) the founding stake divides by one wage <w>.

- **Transfers flow both ways, mostly out**: owners draw 9.45 coins per firm-month in `books` and
  inject 0.0499. Injections are gross and not split by site (payroll, loan payment, called line); an
  injection later drawn back counts in both, so they overstate rescue.
- **Buffers** in `books` have a median of 36.5 ± 0.51 days, quartiles 17.9–62.6, against JPMC's 27
  and 13–62: the quartiles match, the median is above. The buffer is at least one payroll, so below
  about 30 days `buffer_days` cannot lower it (**mechanical**; the 13-day sweep moves the median by
  −1.75 ± 0.68 days, section 8). Buffer days exist for the books arms only.
- **The guarantee never binds.** `books_guarantee` equals `books` in every field of every seed
  (computed: the rows are identical). The reason is measured (diagnostic, seed 0, all 360 months,
  `guarantee.run`): the guarantee is called at 261 closures with debt owed, and at 0 of them does
  the owner hold more money than its household debt (owners' money 763 coins in all, household debt
  4,147), so the owner has no net money to pay with and the guarantee pays 0. The first version of
  this document said owners had injected their money first; that was not the measured reason.
- **Banks fail on four seeds of `books`** (failures per seed 9, 0, 56, 20, 6; first run none). On
  seed 2, with 56 of them, the price level averages 26.1 coins against 37.5 to 49.7 on the other
  seeds, and capitalist revenue 19,587 coins a month against 26,541 to 34,371 (`mean_price`,
  `pool.capitalist_revenue`): a deflation with bank failures that no seed showed in the previous
  run. `books`' policy rate is 1.99 ± 0.11%/yr, between 1.87 and 2.12 on every seed. Not isolated.
  `books_only` has 70.0 ± 38 failures a run against 87.6 ± 40 in the first run; the arm uses none of
  the amended rules, so the change (−17.6 ± 44, inside the spread) is that of the audit fixes and
  the outside review's fixes.

**Is `books` stationary?** The re-review saw `books` employment trend up over 156 months at a quick
size. At full size on seed 0 (diagnostic), employment averages 659, 654, 647, 635 and 642 workers
over the five 48-month blocks of the window; job seekers 114, 112, 113, 108 and 109; the mean posted
wage of the employed 39.6 to 40.1. Employment has no upward trend (the first block is the highest
and the fourth the lowest, 3.5% below it), and job seekers fall by about 5% from the first block to
the last. `wages_taylor` on seed 0 gains employment (594 workers in the first block, 621 in the
last), while its job seekers fall from 146 to 139 and its price from 56.8 to 47.9. Across seeds the
Taylor gaps are a fraction of a point (section 4): `books`' is zero within the spread, so its seeds
share no trend; `wages_taylor`'s is negative on every seed, as a slow fall of searching unemployment
would give (**consistent with** its seed-0 path; not isolated).

## 6. The profit pool

Profit = owners' spending + investment − non-owners' net saving − non-capitalist revenue, exact
every month (`checks.pool_exact`). Non-capitalist revenue is 0 in every arm (no co-ops or state
firms). Monthly means in coins:

| arm | profit | owner spending | investment | non-owner net saving | capitalist revenue | margin % |
|---|---|---|---|---|---|---|
| `capital` | −1,587 ± 67 | 3,009 ± 90 | 87.5 ± 5.4 | 4,683 ± 154 | 30,511 ± 123 | −5.20 ± 0.24 |
| `exit` | 235 ± 95 | 5,452 ± 71 | 0 ± 0 | 5,216 ± 136 | 32,572 ± 87 | 0.722 ± 0.29 |
| `posted` | −2,507 ± 71 | 2,873 ± 38 | 130 ± 4.7 | 5,510 ± 94 | 31,043 ± 136 | −8.08 ± 0.25 |
| `search` | 6,487 ± 363 | 3,754 ± 40 | 1,783 ± 289 | −950 ± 80 | 30,391 ± 430 | 21.3 ± 0.90 |
| `wages_taylor` | 6,884 ± 166 | 3,111 ± 171 | 2,570 ± 167 | −1,204 ± 80 | 30,798 ± 55 | 22.4 ± 0.53 |
| `books_only` | 6,090 ± 98 | 6,468 ± 87 | 3,981 ± 147 | 4,359 ± 95 | 32,905 ± 194 | 18.5 ± 0.20 |
| `books` | 7,981 ± 1,805 | 4,494 ± 1,245 | 2,751 ± 680 | −737 ± 147 | 28,479 ± 6,124 | 28.0 ± 0.62 |

Fields: `pool.*`.

- **Investment in `capital` is not zero**: 87.5 ± 5.4 coins a month, 0.287 ± 0.018% of capitalist
  revenue (computed per seed), so the decomposition can be read, but its investment term is small
  there; profit is negative because owners' spending and investment fall short of non-owners' net
  saving. `exit` has no capital and no investment term.
- **Layer 1 turns the pool positive.** In `search` non-owners dissave on average (−950 coins a month
  against 5,510 in `posted`, a step of −6,460 ± 134), and investment rises by 1,653 ± 290; profit
  moves by 8,994 ± 412 coins a month on about the same capitalist revenue (−652 ± 492).
  **Mechanical** in the identity; why non-owners dissave is not isolated (**consistent with** the
  lower wage-bill share, section 3).
- **Retained cash does not lower demand here.** The spec's risk was that equity and buffers held in
  firm cash are not spent. Against `capital`, `books_only` raises owners' spending by 3,459 ± 101
  coins a month and investment by 3,894 ± 150; capitalist revenue rises by 2,394 ± 219, all beyond
  the spread. Owners spend more because the 3-month reserve that capped their spending in capital A
  is retired under the books: the firm holds the buffer, and the owner's household money is all
  spendable (**mechanical**, `_wage_reserve` is 0 under `firm_books`). Investment rises because it
  is paid from firm cash above the buffer rather than from the owner's money above the reserve
  (**likely**).
- **On top of layer 1** (`books` − `wages_taylor`): owners' spending moves by 1,383 ± 1,399,
  investment by 181 ± 536, profit by 1,096 ± 1,750 and capitalist revenue by −2,318 ± 6,136, all
  inside the spread; only non-owners' net saving moves beyond it (467 ± 191). The spread is seed 2's
  deflation (section 5): there owners' spending falls by 457 coins a month and profit by 1,411,
  while on the other four seeds they rise by 760 to 2,807 and by 476 to 2,780 (computed per seed).
  Where it comes, the profit gain rides on owners' own spending, as the retired reserve would
  predict (**consistent with**; not isolated).

## 7. Built in against genuine

Following spec section 7.

**Built in (true by the rules or by definition):**

- The removal of wage noise by posted wages: the wage is posted, not drawn (its effect on the level,
  section 2, is genuine).
- The raise step δ = 0.019.
- The 27-day buffer and, in part, the buffer median: owners draw only above max(27 days of outlays,
  one payroll), which holds the median near that floor plus the founding equity left in the firm
  (`books` 36.5 days). The spread is genuine.
- The 6-month equity cap (it binds for few: median stake 3.08 months).
- The draws themselves (profit above the buffer, up to undrawn profit).
- The Taylor gap u − u\* averaging zero, for a stationary u: measured −0.267 ± 0.44 points in
  `books`, zero within the spread, and −0.275 ± 0.19 in `wages_taylor`, small but beyond its spread.
- The profit-pool identity (its terms are genuine, section 6).
- Job-to-job moves in part: φ sets the on-the-job search rate (φ = 0 still leaves 3.82% of employed
  months, among them workers in arrears, who search with certainty; the rest is not isolated).
- The fall of the exit rate with dormancy, and the absence of distress for wages without posted
  wages (`books_only` has none).
- Amendment 1's rules are corrections of the rules, not targets; no parameter was added or set to
  move a result.

**Genuine (behaviour, against targets):**

- **Survival**: 56.5 / 3.63 / 0.252% at 1 / 5 / 10 years in `books` (37.8 / 2.58 / 0.214% in the
  employer reading), against 79.6 / 50.6 / 34.7%. Better than `capital` at a year, far off in level
  and in shape.
- **Hazards**: 5.88%/month at age 1 in `books` against 2.03%; they do not fall with age; by size
  they fall, in `books_only` and now in `books`.
- **Size by age**: a 1.18 ± 0.070-fold rise from the first year to ages 2–5 in `books`, far below
  fourfold.
- **The wage-bill share and the margin**: 72.0% and 28.0% in `books`.
- **Unemployment**: 16.6% (11.5% searching) in `books`, 19.6% in `wages`, against 19.7% in
  `capital`.
- **The curves**: neither curve is found in any arm: no Phillips slope or correlation exceeds its
  spread, and the two Beveridge correlations that do, `books`' and `wages_exit`'s, have the wrong
  sign (section 4).
- **Wage-change frequencies**: no-change 41.8% and cut 5.03% of stayer-years in `wages`, against
  about a third and 2.4%.
- **Exit causes**: solvent share 87.6% in `books` against ≈⅓.
- **The entry flow**: 5.00% of capitalist firms a month in `books`, equal to the exit rate within
  0.0356 ± 0.077 points (computed per seed), so the stock is steady and entry is as excessive as
  exit (the BDS exit rate is 0.6–0.9%/month; the JSON's entry target gives no figure).

## 8. Sweeps and limits

**Layer 1 sweeps** (against `wages`; steps in points):

| arm | survival 12 m % | employer 12 m % | unemployment % | searching u % | no change % | cut % | job-to-job % |
|---|---|---|---|---|---|---|---|
| `wages` | 54.8 ± 2.7 | 21.0 ± 2.1 | 19.6 ± 0.64 | 15.6 ± 0.37 | 41.8 ± 2.6 | 5.03 ± 1.5 | 5.39 ± 0.22 |
| `raise_step_0.01` | 56.1 ± 2.1 | 22.1 ± 2.3 | 19.2 ± 0.50 | 15.3 ± 0.29 | 46.4 ± 2.4 | 2.56 ± 0.54 | 5.33 ± 0.18 |
| `raise_step_0.03` | 56.7 ± 2.3 | 22.0 ± 2.0 | 19.9 ± 0.59 | 15.8 ± 0.36 | 40.3 ± 0.90 | 7.01 ± 0.48 | 5.39 ± 0.077 |
| `cut_patience_12` | 55.4 ± 0.67 | 20.2 ± 0.71 | 19.9 ± 0.48 | 15.8 ± 0.34 | 38.2 ± 2.0 | 9.21 ± 0.26 | 5.48 ± 0.061 |
| `cut_patience_48` | 55.6 ± 1.5 | 21.5 ± 1.6 | 19.8 ± 0.55 | 15.7 ± 0.30 | 42.2 ± 3.2 | 3.72 ± 0.67 | 5.31 ± 0.18 |
| `search_sample_3` | 56.9 ± 1.4 | 22.3 ± 2.1 | 19.3 ± 0.68 | 15.4 ± 0.46 | 40.9 ± 1.7 | 4.03 ± 0.72 | 5.30 ± 0.20 |
| `search_sample_7` | 55.6 ± 0.45 | 20.5 ± 1.9 | 19.9 ± 0.99 | 15.8 ± 0.70 | 43.1 ± 3.1 | 4.92 ± 0.96 | 5.41 ± 0.15 |
| `otj_search_0` | 57.6 ± 1.7 | 24.9 ± 1.6 | 19.8 ± 0.40 | 16.0 ± 0.23 | 32.9 ± 1.1 | 3.33 ± 0.46 | 3.82 ± 0.26 |
| `otj_search_0.3` | 52.6 ± 1.3 | 15.7 ± 1.1 | 20.2 ± 0.49 | 15.5 ± 0.30 | 49.4 ± 5.6 | 4.91 ± 1.2 | 7.89 ± 0.14 |
| `reservation_decay_0.05` | 47.0 ± 1.3 | 14.9 ± 0.89 | 24.3 ± 0.93 | 19.2 ± 0.65 | 46.5 ± 2.9 | 5.18 ± 1.5 | 5.12 ± 0.18 |
| `reservation_decay_0.2` | 65.4 ± 1.6 | 34.1 ± 2.0 | 16.6 ± 0.54 | 13.9 ± 0.41 | 34.4 ± 3.9 | 2.78 ± 0.91 | 5.25 ± 0.24 |

Arm names are shortened: each row is `wages_` + the name shown.

- **The reservation decay moves everything.** A decay of 0.2 a month raises survival at 12 months by
  10.6 ± 2.0 points, the employer reading by 13.1 ± 2.3 and moves unemployment by −3.03 ± 0.71; 0.05
  does the opposite (−7.83 ± 3.2, −6.15 ± 2.2 and 4.74 ± 1.2); all beyond the spread (**tested**,
  one setting each). **Likely** through R3: a founder posts its first hire's ask, so a faster decay
  means cheaper founders. The decay is Lengnick's, unsourced for this economy; it is reported, never
  fitted.
- **On-the-job search**: φ = 0 moves job-to-job moves by −1.57 ± 0.18 points and raises the employer
  reading by 3.92 ± 0.82; φ = 0.3 moves job-to-job moves by 2.50 ± 0.26 and moves the employer
  reading by −5.35 ± 1.2; all beyond the spread. **Consistent with** poaching emptying small firms;
  not isolated.
- **Cut patience and the raise step move the cut share**: 12 months of patience by 4.18 ± 1.6
  points, the raise step 0.03 by 1.98 ± 1.8 and 0.01 by −2.46 ± 1.6, each beyond the spread; 48
  months of patience by −1.30 ± 1.3, inside it. None of these moves survival at 12 months beyond the
  spread. A search sample of 3 moves only the cut share beyond the spread (−0.993 ± 0.89 points); a
  sample of 7 moves nothing in the table beyond it (unemployment by 0.280 ± 1.1 points, searching
  unemployment by 0.219 ± 0.77, the no-change share by 1.31 ± 4.9).

**Layer 2 sweeps** (against `books`):

| arm | survival 12 m % | employer 12 m % | exit rate % | dormant % | solvent share % | buffer days median (quartiles) | stake median |
|---|---|---|---|---|---|---|---|
| `books` | 56.5 ± 4.5 | 37.8 ± 4.0 | 4.96 ± 0.40 | 21.9 ± 1.6 | 87.6 ± 2.9 | 36.5 (17.9–62.6) | 3.08 |
| `equity_months_2` | 45.7 ± 1.7 | 31.5 ± 1.3 | 5.48 ± 0.13 | 22.7 ± 0.18 | 86.6 ± 0.95 | 36.3 (18.4–60.1) | 2.00 |
| `equity_months_12` | 55.8 ± 3.7 | 37.3 ± 2.3 | 5.02 ± 0.39 | 22.1 ± 1.3 | 86.8 ± 1.5 | 36.5 (18.0–63.1) | 3.05 |
| `buffer_days_13` | 55.9 ± 2.3 | 37.1 ± 2.6 | 5.32 ± 0.17 | 23.2 ± 0.70 | 86.3 ± 0.42 | 34.7 (13.9–62.3) | 3.10 |
| `buffer_days_62` | 55.8 ± 3.7 | 32.6 ± 4.1 | 4.27 ± 0.38 | 19.1 ± 2.2 | 90.1 ± 0.67 | 57.5 (31.0–77.9) | 3.10 |
| `exit_patience_3` | 50.6 ± 1.9 | 35.6 ± 1.6 | 5.74 ± 0.23 | 16.4 ± 0.62 | 87.4 ± 0.91 | 38.9 (20.5–64.9) | 2.96 |
| `exit_patience_12` | 59.4 ± 5.3 | 37.3 ± 3.5 | 4.73 ± 0.35 | 25.6 ± 1.7 | 86.7 ± 1.5 | 35.2 (16.9–61.9) | 3.01 |
| `dormancy_max_3` | 47.9 ± 2.7 | 36.8 ± 2.2 | 5.59 ± 0.36 | 14.4 ± 0.91 | 86.1 ± 0.64 | 39.7 (21.6–66.0) | 3.25 |
| `dormancy_max_12` | 61.4 ± 5.0 | 36.3 ± 2.9 | 4.58 ± 0.33 | 30.0 ± 2.0 | 88.4 ± 2.8 | 35.0 (17.0–60.5) | 2.82 |

Arm names are shortened: each row is `books_` + the name shown.

- **Founding equity matters.** A 2-month cap moves survival at 12 months by −10.7 ± 4.5 points and
  the employer reading by −6.34 ± 4.9, both beyond the spread (**tested**, one setting); the median
  stake moves by −1.08 ± 0.42 months. A 12-month cap changes nothing beyond the spread: few founders
  hold more than 6 months' wages.
- **Dormancy and exit patience move the first reading far more than the employer reading.**
  `dormancy_max` 12 moves survival at 12 months by 4.96 ± 2.3 points and 3 by −8.61 ± 3.0, both
  beyond the spread; the employer reading moves by −1.51 ± 1.1, narrowly beyond it, and
  −0.977 ± 3.3, inside it. Exit patience 12 moves survival by 2.93 ± 1.3 (beyond) and the employer
  reading by −0.470 ± 1.0 (inside). How long a dormant or loss-making firm is kept is **built in**
  to the first reading.
- **Buffer**: 62 days moves the buffer median by 21.0 ± 1.3 days, the exit rate by −0.689 ± 0.21
  points and the employer reading by −5.17 ± 2.8, all beyond the spread, and the solvent share by
  2.56 ± 2.9 points, inside it: a bigger buffer keeps more cash from owners and its firms close less
  often, but stay staffed less long (**consistent with**; not isolated). 13 days moves the median by
  −1.75 ± 0.68 (the payroll floor binds).

**The risks of spec section 8, as measured:**

- **Owners' income against the outside option.** `working_owner` is plan B's first step and is off
  here; the comparison with the owner's own unit counted awaits `books_owner`.
- **Retained cash lowers demand.** Not seen: owners' spending and capitalist revenue rise under the
  books (section 6), because the E1 reserve is retired at the same time.
- **Few vacancies.** No longer: 205 vacancies a month in `wages` and 139 in `books` (first run 49.3
  and 65.4), and vacancy raises happen (section 4).
- **Learning too fast** (the noise ÷ spread ratio) is plan B's, with types.

**Limits.**

- One size, one length, five seeds; diagnostics are one seed (0). Survival at 120 months has few
  firms at risk.
- The JSON has no monthly paths; stationarity rests on the Taylor gap across seeds and on seed 0's
  paths (section 5).
- Separations by cause are diagnostic only (seed 0, `survival_a_diagnostics.json`);
  `survival_a.json` counts job-to-job moves but not firings or layoffs.
- The wage-change measure compares posted wages; arrears are not cuts. Buffer days and founding
  stakes exist for the books arms only. Injections are not split by site.
- Without the books, F1 firings still owe a full month's final pay (R5 is a books rule).
- R3 lives inside the `search` step; no arm measures it alone, and the JSON cannot divide the change
  from the first run between R1–R5 and the p̂ fix.
- The profit pool is measured in output mode only (`revenue_rule="output"`).
- Under the books, capitalist firm cash is insured like co-op cash and reviews its bank like one
  (ruling N17); the books' founder condition in H1 also gates co-op and state foundings (there are
  none in these runs).
- Under the books a closing firm's final-pay shortfall takes W1's existing fallback draw from the
  economy generator, so a books arm's draws drift from its baseline's after the first such closure;
  steps stay paired by graph and generator keys, not draw by draw.
- The employer reading treats a recovered dormant firm as exited; the aggregate exit rate keeps
  dormant firms in its denominator.

**What plan A achieves.** With Amendment 1, layers 1 and 2 give a labour market that clears without
collapsing: unemployment at `capital`'s level, searching unemployment that no longer trends up, more
vacancies than in the first run (section 8), raises that happen, and wages that respond to
unemployment through the founding wage (**likely**, from the reservation-decay sweep, section 8).
They move survival the right way: in `books` the employer reading at a year is twice `capital`'s,
the hazard falls with size, buffers have JPMC's quartiles, and transfers between owner and firm flow
both ways. The identities are exact throughout.

**What remains for plan B (layers 3–5).** Survival is still far below the targets at every horizon,
and its shape is wrong: hazards do not fall with age, so five-year survival is a few percent against
half. Firms barely grow with age. Most closures are of new firms that go dormant within their first
year, the solvent share is far above a third, founding stakes are about half of what KFS owners put
in, and firms are fired down at about 15 to 16% of employment a month. Without firm types, learning,
customers or a founding decision, every firm at a node faces the same price, so nothing selects
better firms and nothing lets them grow. The next steps are plan B's: the working owner (whose own
unit cuts one-worker noise), layer 3 (firm quality and learning, which gives the hazard its age
profile), layer 4 (customer capital, which lets survivors grow) and layer 5 (founding as an
occupational choice, which sets who founds and with how much). These are **likely** remedies, to be
tested by plan B's arms, not findings of this run.

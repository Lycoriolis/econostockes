# Credit causes: Wright's payroll and the credit ladder

Every measured number below comes from `results/credit_causes.json`, written by `uv run python -m
experiments.credit_causes --workers 8 --out results` at commit e6fb55b (the model code of 72f8c5b),
after the audit fixes of 977a0c6 (full mode: 1,000 agents, 10 nodes, 120 months, `size`; seeds 0 to
4, `seeds`; 29 arms of five seeds each plus one control run; wall time 502 s, `wall_time_s`).
`results/` is git-ignored, so the command regenerates it; the runs are deterministic. Where a number
is not a field of the JSON but is computed from its fields, the text says "computed" and gives the
method.

**Re-run on 2026-12-08 after the audit fixes.** The audit fixes of commit 977a0c6 changed the
banking and credit code under the arms of Experiment B. The experiment was run again and this
document rewritten from the new JSON; every statement about what is inside or beyond the seed spread
was derived again from the new numbers. Against the previous run (before the audit fixes; not kept
in this JSON, its figures are quoted only in this note):

- Five of the 29 arms are row-identical to the previous run: the four arms of Experiment A, which
  have no money layer, and `dial_recapitalise_0` (computed by comparing the two JSON files' rows).
  Section 2 is unchanged. The other 24 arms moved. Both checks are still true.
- The steady rungs move little. At rung 7 firms with a loan were 9.77 ± 0.34% and are 9.65 ± 0.28%,
  households with debt 62.9 ± 1.0% and 62.5 ± 0.73%, unemployment 24.8 ± 0.35% and 24.6 ± 0.19%,
  closures 23.9 ± 0.24% and 24.0 ± 0.39% a month, firm default 6.98 ± 0.83% and 7.59 ± 1.3% per
  loan-month; paired by seed, each change is inside its spread (computed: −0.120 ± 0.36,
  −0.408 ± 1.7, −0.180 ± 0.42, 0.0770 ± 0.57 and 0.604 ± 1.9 points).
- The spiral arms move a lot, as window means of a growing spiral do (section 3): at rung 1
  inflation was 229 ± 68% a year and is 345 ± 120%, the price index at month 120 was 72,400 ± 87,000
  and is 496,000 ± 610,000, the median principal 2,350 ± 2,800 and 16,200 ± 28,000 coins; in
  `alone_hh_reserve_instalments` the price index was 707,000 ± 1,400,000 and is
  10,700,000 ± 23,000,000. In one seed of `no_investors_2` prices now fall back within the window
  (section 5).
- No conclusion changes: the spiral at rungs 1–2 and its end at rung 3, no failures from rung 2 on,
  tiny gap loans at rungs 4–7, firm losses as the floor, no target met at rung 7.
- Wording that changed with the spread. Rung 2's steps in unemployment and closures were beyond
  their spread (−4.35 ± 1.9 and −6.93 ± 1.6 points) and are inside it (−1.43 ± 2.9 and −3.06 ± 3.2).
  Rung 3's price-index step was −29,500 ± 22,000 and is −26,600 ± 27,000, inside its spread by the
  rule though negative on every seed. Rung 4's closure step is now beyond its spread (−0.301 ± 0.52
  before, −1.01 ± 0.33 now) and rung 7's price-index step no longer is (2.67 ± 1.8, now 1.42 ± 3.1).
  The rescue dial at rung 7 moved one table step beyond its spread and now moves four (section 5).
  Removing investors at rung 7 no longer moves firm default or bank equity beyond the spread
  (−0.516 ± 0.41 points and −124 ± 120 coins before, −0.657 ± 1.1 and −50.5 ± 84 now), and at rung 2
  the steps in charge-offs, the median DSR and DSR above 40% are now inside it (section 5). The
  firm-default steps of the 3- and 6-month underwriting windows were beyond their spread
  (2.41 ± 0.43 and 1.92 ± 0.65 points) and are inside it (1.64 ± 1.7 and 0.659 ± 1.3). Write-offs
  over the loan stock at rung 7 were 0.00483 ± 0.0058% a month, about a fiftieth of the target's
  lower bound, and are 0.00227 ± 0.0024%, about a hundredth.
- Seed counts that changed: `alone_smooth_underwriting` now lends nothing in the window in two
  seeds, so its firm-default and loan-origination fields have n = 3 (n = 5 before); the firm-default
  and loan-origination fields of `alone_hh_smoothing_trigger` have n = 2 (n = 1 before).
- A correction: the previous version called the closure step of `alone_owner_keeps_payroll`
  (−4.41 ± 3.9 points) inside its spread; by the rule below it was beyond it, as it is now
  (−4.19 ± 3.8).

"a ± b" is the mean and sample standard deviation (ddof 1) over the seeds whose value is finite, as
stored in `summary` (`mean`, `sd`). The number of finite seeds, `n`, is 5 unless it is shown in
square brackets: "16.1 ± 1.2 [3]" is a mean over three seeds. A cell with one seed has no sd; a cell
marked "–" has no finite seed. **Steps are paired by seed**: an arm and its baseline share the graph
and the generator keys of each seed, the per-seed difference is taken first, and its mean ± sd over
the seeds where both are finite is given (`steps`). A step **exceeds the seed spread** when its mean
is larger than its sd. Explanations are labelled **tested** (an arm in this document isolates the
cause), **likely** or **consistent with** (not isolated). **Mechanical** marks a result that follows
from the model's rules rather than from behaviour.

## 1. Question and setup

**The question.** An earlier investigation of the first bank build (one lending bank with firm
and household credit, built to the money-and-inflation design) found that the bank lent almost
nothing after its first months, and traced this to causes measured one at a time: Wright's wages
arrive only when an employer happens to be drawn, so employed workers go months without pay;
households spend with nothing kept back for their instalments; the bank lends on one lucky
month's income and rolls firm loans on one month's cash flow; owners spend their firm's wage
money as their own; recapitalisation to a share of loans is an absorbing state once loans reach
zero; dividends are paid out of interest that was never received; retained profit has no target;
and borrowing on nominal income with nothing to anchor it feeds a credit and price spiral. Each
cause was given a behavioural remedy behind its own switch. This document asks what each remedy
does, alone and added one at a time, measured against the calibration targets fixed in advance by
the money-and-inflation design. Nothing is tuned between arms.

**The switches** (each off by default):

| Switch | Rule |
|---|---|
| `monthly_payroll` | each employer pays each employee once a month, at one activation slot drawn at the start of the month (a change to Wright's economy) |
| `owner_keeps_payroll` | a capitalist owner's spending is bounded by its money minus staff × mean wage (a change to Wright's economy) |
| `hh_reserve_instalments` | a household with loans keeps next month's instalments back from spending |
| `smooth_underwriting` | household income and a firm's sales and wage bill are trailing 12-month means, months before founding counting as zero; a household with a loan outstanding borrows no more (no top-up) |
| `hh_smoothing_trigger` | a household borrows only when its money and last month's income are both below its trailing-mean income, for the gap to that mean |
| `cash_interest_income` | unpaid interest is held in suspense, outside the bank's equity, and counts as income only when paid |
| `payout_above_target` | the bank retains profit below a capital target (the larger of 18% of loans and its founding capital) and pays out all equity above it |

**Experiment A** runs the two Wright switches with all money off (`MoneyConfig()` defaults), against
today's model (`wright_base`): `monthly_payroll`, `owner_keeps_payroll` and both (`both_wright`).
**Experiment B** is the credit ladder: the bank on, prices responding, both credit channels on, and
the bank-failure rule `"bankrupt"` on every rung (a failed bank's shareholders are wiped out, money
holders are bailed in and take the new shares, and households may buy new shares when the bank's
12-month return beats holding money). `rung0` has no new switch; rung k adds the first k switches of
`ladder`, in this order: `monthly_payroll`, `hh_reserve_instalments`, `smooth_underwriting`,
`hh_smoothing_trigger`, `owner_keeps_payroll`, `cash_interest_income`, `payout_above_target`. Each
step is rung k − rung k−1. Each switch is also run alone on `rung0` (`alone_*`), the treasury rescue
`"recapitalise"` is a dial on rungs 0 and 7 (`dial_recapitalise_0`, `dial_recapitalise_7`), at rung
7 three parameters are swept one at a time (`sweep_*`, the investors' share from 0), and
`no_investors_2` is rung 2 with `invest_share` 0 (no investors), its step taken against `rung2`. The
economy is capitalism with the mixed-economy policy on a random graph. `alone_monthly_payroll` is
the same configuration as `rung1`, and its numbers are identical.

**The measurement window** is the second half of each run, months 61 to 120. Shares, rates,
medians, bank equity (`bank_equity`, the window mean) and inflation (`inflation_year`, the window
mean of the 12-month rate) are taken over it. Money stock (`money_stock`) and price index
(`price_index`) are the values at month 120. Bank failures (`bank_failures`) are counted over all
120 months, and so are the coins investors put into the bank (`invested`) and the coins taken
from money holders in bail-ins (`bail_in`). Shares and rates are shown in percent (the field ×
100).

**The measures and their targets** (the targets are the JSON's `targets`, from the
money-and-inflation design, section 5):

| Measure | Field | Target |
|---|---|---|
| firms with a loan in a month | `credit.firms_with_loan_share` | 15–40% |
| firm default per loan-month | `credit.firm_default_rate` | 0.35–0.45%/month |
| households with debt | `credit.households_with_debt_share` | 28–45% |
| debtors' median debt-service ratio (DSR) | `credit.median_dsr` | 10–15% |
| debtors with DSR above 40% | `credit.share_dsr_above_40` | about 5–7% |
| household write-offs over the household loan stock, per month (primary loss measure) | `credit.hh_write_offs_to_loan_stock` | 0.25–0.4%/month |
| household charge-offs per debtor-month (secondary loss measure) | `credit.hh_chargeoff_rate` | (same target) |
| capitalist closure rate | `capitalist_closure_rate` | reported against 0.7–1.2%/month |

The loan stock in the primary loss measure is the sum over the window's months of household debt,
principal plus suspended interest (`credit.hh_loan_stock_months`). A third loss measure,
write-offs over the principal lent in the window (`credit.hh_write_offs_to_window_lending`), is
shown only beside the loan sizes: loans made before the window are written off inside it, so it
can exceed 1 and is not a rate. Loan size is measured by the median principal at origination
(`credit.hh_median_principal`), the median debt per debtor (`credit.hh_median_debt`) and the
median of debt over the expected monthly income used to lend (`credit.hh_median_debt_to_income`),
each pooled over the window's months.

**Checks.** `checks.identity_exact` is true: the identity M + E − L = M0 + E0 + C holds exactly
in every month of every bank arm (`max_abs_identity_gap` is 0 ± 0 in every ladder, dial and sweep
arm), bail-ins included. `checks.wright_base_matches_no_money` is true: on seed 0, the run with
the default `MoneyConfig()` (every new switch off) ends with the same total money, homes and
employers as a run with no money layer at all. The two seeded-regression tests of the model also
pass unmodified with every new switch off.

## 2. Experiment A: the Wright switches with money off

These are changes to Wright's economy, not findings about credit.

| arm | unemployment % | capitalists % | workers % | capitalist closures %/month | median firm life (months) | zero-wage worker-months % | in a 3-month zero-wage run % |
|---|---|---|---|---|---|---|---|
| `wright_base` | 25.5 ± 0.25 | 19.5 ± 0.53 | 55.0 ± 0.62 | 26.6 ± 0.42 | 3 ± 0 | 54.5 ± 0.48 | 10.9 ± 0.43 |
| `monthly_payroll` | 29.7 ± 0.39 | 22.2 ± 0.38 | 48.1 ± 0.38 | 33.0 ± 0.45 | 2 ± 0 | 6.69 ± 0.28 | 0.120 ± 0.031 |
| `owner_keeps_payroll` | 20.0 ± 0.34 | 20.9 ± 0.86 | 59.0 ± 0.99 | 19.0 ± 0.35 | 4 ± 0 | 48.7 ± 0.49 | 9.01 ± 0.64 |
| `both_wright` | 25.7 ± 0.19 | 24.2 ± 0.44 | 50.1 ± 0.30 | 26.1 ± 0.53 | 3 ± 0 | 1.93 ± 0.13 | 0.0366 ± 0.014 |

| step against `wright_base` | unemployment % | capitalists % | workers % | capitalist closures %/month | median firm life (months) | zero-wage worker-months % | in a 3-month zero-wage run % |
|---|---|---|---|---|---|---|---|
| `monthly_payroll` | 4.16 ± 0.51 | 2.72 ± 0.34 | −6.88 ± 0.62 | 6.46 ± 0.73 | −1 ± 0 | −47.8 ± 0.47 | −10.8 ± 0.44 |
| `owner_keeps_payroll` | −5.48 ± 0.47 | 1.42 ± 0.93 | 4.06 ± 1.2 | −7.62 ± 0.63 | 1 ± 0 | −5.82 ± 0.60 | −1.93 ± 0.70 |
| `both_wright` | 0.213 ± 0.14 | 4.68 ± 0.44 | −4.89 ± 0.57 | −0.462 ± 0.75 | 0 ± 0 | −52.6 ± 0.39 | −10.9 ± 0.42 |


`zero_wage_share` is the share of worker-months, at an unchanged employer, with no wage paid;
`zero_wage_run_share` the share in a run of three or more such months (three missed months is
the household charge-off horizon, `hh_chargeoff_months`). `capitalist_median_life` is the
median spell of a capitalist firm in months.

- **Monthly payroll.** The zero-wage share falls from 54.5 ± 0.48% to 6.69 ± 0.28% (step −47.8 ±
  0.47 points), and runs of three months without pay almost vanish (step −10.8 ± 0.44 points):
  **mechanical**, since every employer now pays every employee once a month. It also raises
  unemployment by 4.16 ± 0.51 points and the capitalist closure rate by 6.46 ± 0.73 points, to
  33.0 ± 0.45% a month, and shortens the median firm life from 3 to 2 months. **Consistent
  with** wages being paid on schedule draining cash from firms that under the old rule would have
  paid only when drawn; not isolated.
- **Owner keeps payroll.** Unemployment falls by 5.48 ± 0.47 points, to 20.0 ± 0.34%, and the
  closure rate by 7.62 ± 0.63 points, from 26.6 ± 0.42% to 19.0 ± 0.35% a month; the median firm
  life rises from 3 to 4 months. **Tested**: the arm differs from `wright_base` only by this rule,
  so firms keeping their wage money is what lowers closures.
- **Both.** The zero-wage share falls further, to 1.93 ± 0.13%, but the two effects on closures
  nearly cancel: 26.1 ± 0.53% a month, a step of −0.462 ± 0.75 points, inside the seed spread.
  Unemployment is 25.7 ± 0.19% (step 0.213 ± 0.14 points). All three arms raise the capitalist
  share (steps 2.72 ± 0.34, 1.42 ± 0.93 and 4.68 ± 0.44 points).

## 3. Experiment B: the credit ladder

**Against the targets.** Ranges in brackets in the headers are the targets.

| arm | firms with a loan % (15–40) | firm default %/loan-month (0.35–0.45) | households with debt % (28–45) | median DSR % (10–15) | DSR above 40% % (5–7) | write-offs / loan stock %/month (0.25–0.4) | charge-offs per debtor-month % |
|---|---|---|---|---|---|---|---|
| `rung0` | 0.569 ± 0.66 | 16.1 ± 1.2 [3] | 13.8 ± 13 | 21.8 ± 9.7 [3] | 30.2 ± 14 [3] | 7.23 ± 5.9 [3] | 4.58 ± 2.5 [3] |
| `rung1` | 1.04 ± 0.19 | 10.9 ± 2.8 | 18.2 ± 1.7 | 33.0 ± 4.3 | 44.0 ± 3.5 | 3.74 ± 1.4 | 2.76 ± 0.68 |
| `rung2` | 1.48 ± 0.54 | 9.53 ± 3.9 | 56.5 ± 8.3 | 78.8 ± 5.6 | 67.0 ± 1.5 | 2.62 ± 0.93 | 1.47 ± 0.42 |
| `rung3` | 16.2 ± 0.66 | 8.54 ± 0.79 | 72.2 ± 0.67 | 7.95 ± 0.053 | 0.645 ± 0.17 | 0.0516 ± 0.015 | 0.0184 ± 0.0054 |
| `rung4` | 16.4 ± 0.31 | 8.96 ± 0.62 | 62.5 ± 0.49 | 3.64 ± 0.047 | 0.00424 ± 0.0055 | 0.0292 ± 0.0088 | 0.0181 ± 0.0034 |
| `rung5` | 9.77 ± 0.27 | 7.05 ± 0.79 | 62.4 ± 0.42 | 3.55 ± 0.034 | 0 ± 0 | 0.00228 ± 0.0034 | 0.00213 ± 0.0022 |
| `rung6` | 9.75 ± 0.32 | 7.14 ± 0.69 | 62.3 ± 0.69 | 3.57 ± 0.045 | 0 ± 0 | 0.00173 ± 0.0023 | 0.00320 ± 0.0035 |
| `rung7` | 9.65 ± 0.28 | 7.59 ± 1.3 | 62.5 ± 0.73 | 3.52 ± 0.028 | 0 ± 0 | 0.00227 ± 0.0024 | 0.00265 ± 0.0027 |

| step (rung k − rung k−1) | firms with a loan % (15–40) | firm default %/loan-month (0.35–0.45) | households with debt % (28–45) | median DSR % (10–15) | DSR above 40% % (5–7) | write-offs / loan stock %/month (0.25–0.4) | charge-offs per debtor-month % |
|---|---|---|---|---|---|---|---|
| `rung1` | 0.471 ± 0.71 | −6.15 ± 3.0 [3] | 4.32 ± 12 | 9.93 ± 10 [3] | 12.8 ± 14 [3] | −3.99 ± 5.9 [3] | −2.07 ± 2.4 [3] |
| `rung2` | 0.444 ± 0.54 | −1.41 ± 4.4 | 38.3 ± 9.2 | 45.8 ± 5.7 | 23.1 ± 4.0 | −1.12 ± 1.8 | −1.29 ± 0.60 |
| `rung3` | 14.7 ± 1.2 | −0.988 ± 3.5 | 15.7 ± 8.2 | −70.9 ± 5.6 | −66.4 ± 1.5 | −2.57 ± 0.94 | −1.46 ± 0.42 |
| `rung4` | 0.265 ± 0.71 | 0.418 ± 0.89 | −9.71 ± 0.58 | −4.31 ± 0.092 | −0.640 ± 0.17 | −0.0224 ± 0.015 | −0.000317 ± 0.0070 |
| `rung5` | −6.68 ± 0.42 | −1.91 ± 0.60 | −0.0723 ± 0.78 | −0.0905 ± 0.036 | −0.00424 ± 0.0055 | −0.0269 ± 0.010 | −0.0160 ± 0.0037 |
| `rung6` | −0.0145 ± 0.059 | 0.0955 ± 0.58 | −0.110 ± 0.53 | 0.0255 ± 0.057 | 0 ± 0 | −0.000549 ± 0.0011 | 0.00107 ± 0.0024 |
| `rung7` | −0.103 ± 0.43 | 0.446 ± 1.4 | 0.138 ± 1.2 | −0.0506 ± 0.053 | 0 ± 0 | 0.000539 ± 0.0044 | −0.000545 ± 0.0058 |


**Loan sizes.**

| arm | median principal (coins) | median debt (coins) | median debt / income | write-offs / window lending |
|---|---|---|---|---|
| `rung0` | 260 ± 87 [3] | 489 ± 230 [3] | 2.48 ± 0.60 [3] | 1.56 ± 1.4 [3] |
| `rung1` | 16,200 ± 28,000 | 17,200 ± 23,000 | 3.49 ± 1.5 | 1.27 ± 0.65 |
| `rung2` | 995 ± 300 | 3,360 ± 1,500 | 10.8 ± 2.5 | 0.625 ± 0.15 |
| `rung3` | 84.4 ± 0.89 | 45.6 ± 0.55 | 0.844 ± 0.0063 | 0.00608 ± 0.0018 |
| `rung4` | 27.4 ± 0.89 | 14.8 ± 0.45 | 0.274 ± 0.0040 | 0.00288 ± 0.00088 |
| `rung5` | 21.8 ± 0.45 | 12.0 ± 0 | 0.252 ± 0.0037 | 0.000211 ± 0.00031 |
| `rung6` | 22.2 ± 0.45 | 12.0 ± 0 | 0.254 ± 0.0023 | 0.000160 ± 0.00021 |
| `rung7` | 22.4 ± 0.55 | 12.4 ± 0.55 | 0.253 ± 0.0027 | 0.000210 ± 0.00023 |

| step (rung k − rung k−1) | median principal (coins) | median debt (coins) | median debt / income | write-offs / window lending |
|---|---|---|---|---|
| `rung1` | 23,600 ± 37,000 [3] | 21,900 ± 31,000 [3] | 1.54 ± 1.4 [3] | −0.524 ± 1.1 [3] |
| `rung2` | −15,200 ± 28,000 | −13,800 ± 24,000 | 7.29 ± 3.7 | −0.640 ± 0.75 |
| `rung3` | −910 ± 300 | −3,310 ± 1,500 | −9.93 ± 2.5 | −0.619 ± 0.15 |
| `rung4` | −57.0 ± 1.6 | −30.8 ± 0.84 | −0.570 ± 0.0092 | −0.00320 ± 0.0017 |
| `rung5` | −5.60 ± 0.55 | −2.80 ± 0.45 | −0.0213 ± 0.0042 | −0.00267 ± 0.00098 |
| `rung6` | 0.400 ± 0.89 | 0 ± 0 | 0.00168 ± 0.0024 | −0.0000505 ± 0.00010 |
| `rung7` | 0.200 ± 0.84 | 0.400 ± 0.55 | −0.00115 ± 0.0043 | 0.0000498 ± 0.00041 |


**Bank, money, prices and Wright's economy.** Bank equity and money stock in coins; the
inflation column is `inflation_year` × 100.

| arm | bank equity | money stock | price index | inflation %/year | unemployment % | capitalist closures %/month | bank failures |
|---|---|---|---|---|---|---|---|
| `rung0` | 53,000 ± 91,000 | 1,320,000 ± 2,300,000 | 539 ± 850 | 42.9 ± 56 | 23.5 ± 3.0 | 23.8 ± 4.0 | 29.4 ± 9.1 |
| `rung1` | 50,310,000 ± 59,000,000 | 1,306,000,000 ± 1,600,000,000 | 496,000 ± 610,000 | 345 ± 120 | 12.4 ± 1.7 | 13.3 ± 1.9 | 9.20 ± 2.6 |
| `rung2` | 2,980,000 ± 2,400,000 | 43,200,000 ± 42,000,000 | 26,700 ± 27,000 | 89.4 ± 37 | 10.9 ± 1.3 | 10.2 ± 1.3 | 0 ± 0 |
| `rung3` | 20,310 ± 500 | 117,400 ± 1,300 | 63.9 ± 3.0 | −1.28 ± 0.77 | 29.9 ± 0.47 | 29.2 ± 0.34 | 0 ± 0 |
| `rung4` | 2,935 ± 320 | 112,400 ± 460 | 60.8 ± 2.3 | 0.332 ± 0.64 | 26.7 ± 0.48 | 28.1 ± 0.24 | 0 ± 0 |
| `rung5` | 5,968 ± 210 | 105,300 ± 420 | 46.6 ± 2.2 | −0.204 ± 0.39 | 25.4 ± 0.41 | 24.9 ± 0.58 | 0 ± 0 |
| `rung6` | 5,979 ± 180 | 105,500 ± 430 | 45.8 ± 2.6 | −0.0900 ± 0.40 | 25.5 ± 0.31 | 24.9 ± 0.58 | 0 ± 0 |
| `rung7` | 3,555 ± 75 | 109,100 ± 280 | 47.2 ± 1.5 | 0.366 ± 0.25 | 24.6 ± 0.19 | 24.0 ± 0.39 | 0 ± 0 |

| step (rung k − rung k−1) | bank equity | money stock | price index | inflation %/year | unemployment % | capitalist closures %/month | bank failures |
|---|---|---|---|---|---|---|---|
| `rung1` | 50,250,000 ± 59,000,000 | 1,304,000,000 ± 1,600,000,000 | 495,000 ± 610,000 | 302 ± 170 | −11.1 ± 3.5 | −10.5 ± 4.3 | −20.2 ± 11 |
| `rung2` | −47,320,000 ± 59,000,000 | −1,262,000,000 ± 1,600,000,000 | −469,000 ± 620,000 | −255 ± 100 | −1.43 ± 2.9 | −3.06 ± 3.2 | −9.20 ± 2.6 |
| `rung3` | −2,962,000 ± 2,400,000 | −43,100,000 ± 42,000,000 | −26,600 ± 27,000 | −90.6 ± 37 | 19.0 ± 1.7 | 18.9 ± 1.6 | 0 ± 0 |
| `rung4` | −17,380 ± 800 | −5,079 ± 1,500 | −3.12 ± 3.4 | 1.61 ± 1.3 | −3.15 ± 0.86 | −1.01 ± 0.33 | 0 ± 0 |
| `rung5` | 3,033 ± 320 | −7,060 ± 570 | −14.2 ± 3.4 | −0.536 ± 0.95 | −1.36 ± 0.70 | −3.23 ± 0.56 | 0 ± 0 |
| `rung6` | 11.14 ± 90 | 180.8 ± 270 | −0.810 ± 1.1 | 0.114 ± 0.16 | 0.0707 ± 0.11 | −0.0507 ± 0.80 | 0 ± 0 |
| `rung7` | −2,425 ± 240 | 3,646 ± 620 | 1.42 ± 3.1 | 0.456 ± 0.56 | −0.886 ± 0.32 | −0.904 ± 0.48 | 0 ± 0 |


**Rung by rung.**

- **Rung 0** (both credit channels and `"bankrupt"`, no new switch) is unstable. The bank fails
  29.4 ± 9.1 times in 120 months. In two seeds (1 and 2) it ends dormant: bank equity is 0 over the
  whole window and there are no debtor-months and no firm loan-months (`rows.rung0[1]`,
  `rows.rung0[2]`), so the credit fields of `rung0` have n = 3 (firms with a loan and households
  with debt are 0 in those seeds and keep n = 5). **Likely** an absorbing state: under `"bankrupt"`
  the bank carries on at equity 0 with no lending room, and households buy new shares only on a
  positive 12-month profit, which a bank with no loans does not make; not isolated. In the other
  three seeds prices inflate: the price index at month 120 is 2,050.8, 345.5 and 189.9
  (`rows.rung0[0, 3, 4].price_index`). Firm default is 16.1 ± 1.2% per loan-month [3] and write-offs
  over the loan stock 7.23 ± 5.9% a month [3].
- **Rung 1, monthly payroll.** Failures fall by 20.2 ± 11 to 9.20 ± 2.6, every seed has debtors, and
  the loss rate falls (−3.99 ± 5.9 points a month [3], inside the spread because of rung 0's
  spread). But credit and prices now inflate in every seed: inflation is 345 ± 120% a year and the
  price index at month 120 is 496,000 ± 610,000, with median loans of 16,200 ± 28,000 coins.
  Unemployment falls by 11.1 ± 3.5 points to 12.4 ± 1.7%.
- **Rung 2, committed outgoings first.** No failures in any seed from here on (9.20 ± 2.6 fewer).
  Households with debt rise by 38.3 ± 9.2 points to 56.5 ± 8.3%, the median DSR to 78.8 ± 5.6% and
  the median debt to 10.8 ± 2.5 times monthly income. The spiral continues: inflation 89.4 ± 37% a
  year, price index 26,700 ± 27,000. Unemployment is 10.9 ± 1.3% and the closure rate 10.2 ± 1.3% a
  month; their steps against rung 1 (−1.43 ± 2.9 and −3.06 ± 3.2 points) are inside the spread.
- **Rung 3, income smoothed over 12 months.** The spiral ends: the price index at month 120 is
  63.9 ± 3.0 and inflation −1.28 ± 0.77% a year (step −90.6 ± 37 points). The price-index step,
  −26,600 ± 27,000, is inside its spread by the rule above only because rung 2's index differs so
  much between seeds (5,100 to 65,600, `rows.rung2[*].price_index`, rounded); it is negative on
  every seed. **Tested** within the ladder that the switch ends it (the step adds only this switch);
  `alone_smooth_underwriting` also keeps prices bounded on rung 0 with debtors in every seed
  (section 4). But the switch bundles several rules: trailing-mean income for households and for
  firms' sales and wage bill, months before founding counting as zero, and no top-up while a loan is
  outstanding. Which of them ends the spiral is not isolated. **Consistent with** the earlier
  investigation's account, a lender that sees a trailing mean of income no longer turning this
  month's spending into next month's larger loan, but the no-top-up rule alone could also stop loans
  from growing. Firms with a loan rise by 14.7 ± 1.2 points to 16.2 ± 0.66%, inside the 15–40%
  target, and write-offs over the loan stock fall to 0.0516 ± 0.015% a month. With the spiral gone,
  unemployment rises by 19.0 ± 1.7 points to 29.9 ± 0.47% and closures by 18.9 ± 1.6 points to
  29.2 ± 0.34% a month: the low unemployment and closures of rungs 1–2 belonged to the spiral
  (**consistent with**: rising nominal credit filling firms' cash gaps, see section 7).
- **Rung 4, borrowing only to smooth a shortfall.** Loans become tiny: the median principal falls by
  57.0 ± 1.6 coins to 27.4 ± 0.89, the median debt to 14.8 ± 0.45 coins and the median
  debt-to-income to 0.274 ± 0.0040. Households with debt fall by 9.71 ± 0.58 points to 62.5 ± 0.49%,
  and the median DSR to 3.64 ± 0.047%. Bank equity falls by 17,380 ± 800 coins to 2,935 ± 320.
  Unemployment falls by 3.15 ± 0.86 points and closures by 1.01 ± 0.33 points.
- **Rung 5, owner keeps payroll.** Firms with a loan fall by 6.68 ± 0.42 points to 9.77 ± 0.27%,
  below the target; firm default by 1.91 ± 0.60 points to 7.05 ± 0.79% per loan-month; closures by
  3.23 ± 0.56 points to 24.9 ± 0.58% a month; unemployment by 1.36 ± 0.70 points. The price index
  falls by 14.2 ± 3.4. **Likely**: firms that keep their wage money need less working-capital
  credit; not isolated beyond the step.
- **Rung 6, interest counted when paid.** Every step is inside its seed spread (bank equity
  11.1 ± 90 coins). At this rung, with losses already tiny, there is little unpaid interest to
  suspend (**likely**).
- **Rung 7, dividends above a target.** Bank equity falls by 2,425 ± 240 coins to 3,555 ± 75 and the
  money stock rises by 3,646 ± 620 coins: **mechanical**, the bank pays out what is above its target
  to its shareholders' money. Of the other steps in the tables two exceed their spread, both small:
  unemployment falls by 0.886 ± 0.32 points and closures by 0.904 ± 0.48 points. The price-index
  step (1.42 ± 3.1) is inside its spread.

**What "households with debt" means at rungs 4–7.** 62.3 to 62.5% of agents hold debt, above the
28–45% target, but the median loan is 21.8 to 27.4 coins at origination and the median debt 12.0 to
14.8 coins, about a quarter of a month's expected income (median debt-to-income 0.252 to 0.274).
These are small gap loans under the smoothing trigger. Losses are far below target — write-offs over
the loan stock are 0.00227 ± 0.0024% a month at rung 7, about a hundredth of the 0.25% lower bound
(computed: 0.25 / 0.00227 = 110) — because the loans are tiny, not because credit is working as the
targets describe: the median DSR (3.52 ± 0.028% at rung 7) is a third of the target's lower bound,
and no debtor has a DSR above 40% (0 ± 0).

**The spiral at rungs 1–2.** At rungs 1 and 2, and in `alone_hh_reserve_instalments` (section 4),
money and prices grow throughout the window in every seed: inflation per seed is 186 to 462% a year
at rung 1 and 53 to 142% at rung 2 (`rows.rung1[*].inflation_year`, `rows.rung2[*].inflation_year`,
rounded). **Consistent with** the earlier investigation's unbounded nominal spiral, in which
borrowing on last month's nominal income, under the reflex trigger, raises spending and so the next
month's income; once monthly payroll and reserved instalments cut losses, nothing damps it. Their
window means are therefore not steady-state values: they would **likely** differ with a different
run length, and only one length (120 months) was run. The money stock, price index, bank equity and
DSR of these arms are reported but should not be read as levels.

**Firm losses stay the floor.** Firm default per loan-month is between 7.05 ± 0.79% (rung 5) and
16.1 ± 1.2% [3] (rung 0) on every rung: at rung 7, 7.59 ± 1.3%, 17 to 22 times the 0.35–0.45% target
(computed: 7.59 / 0.45 and 7.59 / 0.35). The capitalist closure rate is at least 10.2 ± 1.3% a month
(rung 2, inside the spiral) and 24.0 ± 0.39% at rung 7, 20 to 34 times the 0.7–1.2% reference
(computed: 24.0 / 1.2 and 24.0 / 0.7). **Consistent with** Wright's firm churn: the churn level
stays near a quarter of firms a month, and credit moves it by more than about a point only through
the spiral (closures fall to 10.2 ± 1.3% a month inside it and rise by 18.9 ± 1.6 points when rung 3
ends it). Rung 5's −3.23 ± 0.56 points come from keeping payroll apart, a change to Wright's
economy; the steps of rungs 4 and 7 that exceed their spread are about one point (−1.01 ± 0.33 and
−0.904 ± 0.48). The median capitalist firm lives 3 months at rung 7 (`capitalist_median_life`,
3 ± 0), as in `wright_base`.

**Rung 7 against the targets.** Firms with a loan 9.65 ± 0.28% (below 15–40%); firm default
7.59 ± 1.3% per loan-month (far above); households with debt 62.5 ± 0.73% (above 28–45%); median DSR
3.52 ± 0.028% (below 10–15%); DSR above 40% 0 ± 0 (below 5–7%); write-offs over the loan stock
0.00227 ± 0.0024% a month and charge-offs per debtor-month 0.00265 ± 0.0027% (both far below
0.25–0.4%). No target is met at rung 7. Rungs 3 and 4 meet one: firms with a loan, 16.2 ± 0.66% and
16.4 ± 0.31%.

## 4. Each switch alone on rung 0

Steps are against `rung0`, whose own seed spread is large (two dormant seeds, three inflating),
so most steps here are inside their spread; the `n` of each cell counts the seeds where both arms
have the measure.

| arm | firms with a loan % (15–40) | firm default %/loan-month (0.35–0.45) | households with debt % (28–45) | median DSR % (10–15) | DSR above 40% % (5–7) | write-offs / loan stock %/month (0.25–0.4) | charge-offs per debtor-month % |
|---|---|---|---|---|---|---|---|
| `rung0` | 0.569 ± 0.66 | 16.1 ± 1.2 [3] | 13.8 ± 13 | 21.8 ± 9.7 [3] | 30.2 ± 14 [3] | 7.23 ± 5.9 [3] | 4.58 ± 2.5 [3] |
| `alone_monthly_payroll` | 1.04 ± 0.19 | 10.9 ± 2.8 | 18.2 ± 1.7 | 33.0 ± 4.3 | 44.0 ± 3.5 | 3.74 ± 1.4 | 2.76 ± 0.68 |
| `alone_hh_reserve_instalments` | 0.403 ± 0.18 | 8.50 ± 3.2 | 23.1 ± 3.4 | 33.0 ± 5.5 | 44.7 ± 4.2 | 1.65 ± 0.80 | 2.12 ± 0.75 |
| `alone_smooth_underwriting` | 2.97 ± 2.8 | 7.00 ± 0.60 [3] | 23.0 ± 19 | 10.3 ± 2.8 | 3.15 ± 2.8 | 2.97 ± 1.5 | 1.51 ± 0.57 |
| `alone_hh_smoothing_trigger` | 0.735 ± 1.0 | 35.3 ± 3.3 [2] | 3.72 ± 5.1 | 2.92 ± 0.15 [2] | 0.917 ± 0.047 [2] | 1.28 ± 0.32 [2] | 0.983 ± 0.079 [2] |
| `alone_owner_keeps_payroll` | 0.954 ± 0.87 | 18.7 ± 0.82 [3] | 14.1 ± 13 | 22.8 ± 9.4 [3] | 27.9 ± 16 [3] | 7.28 ± 3.3 [3] | 4.07 ± 2.2 [3] |
| `alone_cash_interest_income` | 0.700 ± 0.55 | 17.5 ± 8.2 [4] | 19.2 ± 13 | 19.0 ± 7.3 [4] | 26.1 ± 14 [4] | 7.68 ± 3.4 [4] | 4.11 ± 1.7 [4] |
| `alone_payout_above_target` | 0.562 ± 0.66 | 17.2 ± 5.2 [3] | 13.7 ± 13 | 21.8 ± 9.9 [3] | 30.3 ± 14 [3] | 7.48 ± 4.1 [3] | 4.57 ± 2.4 [3] |

| step against `rung0` | firms with a loan % (15–40) | firm default %/loan-month (0.35–0.45) | households with debt % (28–45) | median DSR % (10–15) | DSR above 40% % (5–7) | write-offs / loan stock %/month (0.25–0.4) | charge-offs per debtor-month % |
|---|---|---|---|---|---|---|---|
| `alone_monthly_payroll` | 0.471 ± 0.71 | −6.15 ± 3.0 [3] | 4.32 ± 12 | 9.93 ± 10 [3] | 12.8 ± 14 [3] | −3.99 ± 5.9 [3] | −2.07 ± 2.4 [3] |
| `alone_hh_reserve_instalments` | −0.166 ± 0.57 | −8.87 ± 2.3 [3] | 9.23 ± 11 | 12.9 ± 15 [3] | 15.6 ± 18 [3] | −5.21 ± 6.6 [3] | −2.13 ± 3.3 [3] |
| `alone_smooth_underwriting` | 2.40 ± 2.4 | −8.31 ± 1.6 [2] | 9.21 ± 21 | −12.4 ± 9.4 [3] | −27.8 ± 13 [3] | −4.37 ± 6.7 [3] | −3.01 ± 2.3 [3] |
| `alone_hh_smoothing_trigger` | 0.166 ± 0.96 | 21.4 [1] | −10.1 ± 14 | −8.12 [1] | −13.6 [1] | −1.16 [1] | −0.711 [1] |
| `alone_owner_keeps_payroll` | 0.385 ± 1.4 | 3.37 [1] | 0.281 ± 24 | −0.540 [1] | −2.39 [1] | −4.42 [1] | −0.733 [1] |
| `alone_cash_interest_income` | 0.132 ± 1.1 | 5.02 ± 7.0 [2] | 5.39 ± 24 | −2.54 ± 1.6 [2] | −6.15 ± 3.8 [2] | −1.72 ± 2.5 [2] | −0.420 ± 0.78 [2] |
| `alone_payout_above_target` | −0.00680 ± 0.020 | 1.07 ± 4.0 [3] | −0.0953 ± 0.43 | 0.0245 ± 0.65 [3] | 0.0490 ± 0.23 [3] | 0.247 ± 4.4 [3] | −0.0121 ± 0.23 [3] |

| arm | median principal (coins) | median debt (coins) | median debt / income | write-offs / window lending |
|---|---|---|---|---|
| `rung0` | 260 ± 87 [3] | 489 ± 230 [3] | 2.48 ± 0.60 [3] | 1.56 ± 1.4 [3] |
| `alone_monthly_payroll` | 16,200 ± 28,000 | 17,200 ± 23,000 | 3.49 ± 1.5 | 1.27 ± 0.65 |
| `alone_hh_reserve_instalments` | 20,500 ± 38,000 | 15,100 ± 21,000 | 3.28 ± 0.75 | 0.640 ± 0.21 |
| `alone_smooth_underwriting` | 84.0 ± 1.0 [3] | 38.0 ± 16 | 0.778 ± 0.31 | 0.201 ± 0.023 [3] |
| `alone_hh_smoothing_trigger` | 22.5 ± 0.71 [2] | 15.0 ± 0 [2] | 0.247 ± 0.0043 [2] | 0.155 ± 0.0083 [2] |
| `alone_owner_keeps_payroll` | 183 ± 6.1 [3] | 345 ± 130 [3] | 2.63 ± 0.64 [3] | 1.14 ± 0.70 [3] |
| `alone_cash_interest_income` | 196 ± 60 [4] | 322 ± 190 [4] | 2.14 ± 0.94 [4] | 0.772 ± 0.29 [4] |
| `alone_payout_above_target` | 253 ± 83 [3] | 484 ± 240 [3] | 2.45 ± 0.59 [3] | 1.43 ± 1.1 [3] |

| arm | bank equity | money stock | price index | inflation %/year | unemployment % | capitalist closures %/month | bank failures |
|---|---|---|---|---|---|---|---|
| `rung0` | 53,000 ± 91,000 | 1,320,000 ± 2,300,000 | 539 ± 850 | 42.9 ± 56 | 23.5 ± 3.0 | 23.8 ± 4.0 | 29.4 ± 9.1 |
| `alone_monthly_payroll` | 50,310,000 ± 59,000,000 | 1,306,000,000 ± 1,600,000,000 | 496,000 ± 610,000 | 345 ± 120 | 12.4 ± 1.7 | 13.3 ± 1.9 | 9.20 ± 2.6 |
| `alone_hh_reserve_instalments` | 1,036,000,000 ± 2,200,000,000 | 48,800,000,000 ± 110,000,000,000 | 10,700,000 ± 23,000,000 | 360 ± 330 | 8.21 ± 3.0 | 7.60 ± 2.4 | 0.800 ± 1.8 |
| `alone_smooth_underwriting` | 2,398 ± 2,200 | 122,700 ± 20,000 | 66.5 ± 11 | 0.532 ± 4.8 | 26.4 ± 1.2 | 26.5 ± 1.6 | 16.2 ± 2.5 |
| `alone_hh_smoothing_trigger` | 85.32 ± 130 | 104,000 ± 1,900 | 55.1 ± 2.0 | 0.0851 ± 0.85 | 25.3 ± 0.43 | 26.5 ± 0.43 | 9.00 ± 12 |
| `alone_owner_keeps_payroll` | 7,954 ± 8,100 | 187,100 ± 130,000 | 77.2 ± 61 | 7.41 ± 9.3 | 21.2 ± 2.2 | 19.6 ± 0.85 | 23.4 ± 5.8 |
| `alone_cash_interest_income` | 21,340 ± 20,000 | 155,100 ± 100,000 | 114 ± 120 | 37.9 ± 39 | 26.0 ± 1.7 | 25.8 ± 1.9 | 33.4 ± 13 |
| `alone_payout_above_target` | 26,550 ± 30,000 | 752,000 ± 710,000 | 304 ± 250 | 35.4 ± 38 | 23.4 ± 2.8 | 23.7 ± 3.8 | 30.6 ± 9.4 |

| step against `rung0` | bank equity | money stock | price index | inflation %/year | unemployment % | capitalist closures %/month | bank failures |
|---|---|---|---|---|---|---|---|
| `alone_monthly_payroll` | 50,250,000 ± 59,000,000 | 1,304,000,000 ± 1,600,000,000 | 495,000 ± 610,000 | 302 ± 170 | −11.1 ± 3.5 | −10.5 ± 4.3 | −20.2 ± 11 |
| `alone_hh_reserve_instalments` | 1,036,000,000 ± 2,200,000,000 | 48,800,000,000 ± 110,000,000,000 | 10,700,000 ± 23,000,000 | 317 ± 360 | −15.3 ± 5.4 | −16.2 ± 6.0 | −28.6 ± 9.3 |
| `alone_smooth_underwriting` | −50,610 ± 92,000 | −1,197,000 ± 2,300,000 | −473 ± 860 | −42.4 ± 58 | 2.97 ± 3.7 | 2.70 ± 5.0 | −13.2 ± 9.7 |
| `alone_hh_smoothing_trigger` | −52,920 ± 91,000 | −1,216,000 ± 2,300,000 | −484 ± 850 | −42.8 ± 56 | 1.80 ± 3.1 | 2.70 ± 4.2 | −20.4 ± 17 |
| `alone_owner_keeps_payroll` | −45,050 ± 95,000 | −1,133,000 ± 2,300,000 | −462 ± 880 | −35.5 ± 62 | −2.26 ± 2.8 | −4.19 ± 3.8 | −6.00 ± 14 |
| `alone_cash_interest_income` | −31,700 ± 100,000 | −1,160,000 ± 2,300,000 | −425 ± 900 | −5.03 ± 86 | 2.58 ± 4.1 | 2.05 ± 5.6 | 4.00 ± 12 |
| `alone_payout_above_target` | −26,450 ± 69,000 | −568,300 ± 1,700,000 | −236 ± 680 | −7.49 ± 22 | −0.0770 ± 0.78 | −0.0440 ± 1.0 | 1.20 ± 3.3 |


- **No switch alone removes bank failures in every seed.** The fewest are under
  `hh_reserve_instalments`, 0.800 ± 1.8 (four in seed 0, none in seeds 1 to 4,
  `rows.alone_hh_reserve_instalments[*].bank_failures`); the others range from 9.00 ± 12
  (`hh_smoothing_trigger`) to 33.4 ± 13 (`cash_interest_income`).
- **Committed outgoings alone feed the spiral** more than any rung: the price index at month 120 is
  10,700,000 ± 23,000,000 and inflation 360 ± 330% a year, with median loans of 20,500 ± 38,000
  coins. Unemployment is 8.21 ± 3.0%.
- **Smoothed underwriting alone** keeps prices bounded (price index 66.5 ± 11, inflation
  0.532 ± 4.8% a year) with debtors in every seed. In two seeds (0 and 2) the bank lends nothing in
  the window: no household lending, no firm loan-months and a bank equity under 5 coins
  (`rows.alone_smooth_underwriting[0]`, `rows.alone_smooth_underwriting[2]`), so firm default and
  the fields that need a loan made in the window have n = 3. Where it lends, the median loan is cut
  to 84.0 ± 1.0 coins [3]. Failures remain, 16.2 ± 2.5, and write-offs over the loan stock are
  2.97 ± 1.5% a month.
- **The smoothing trigger alone** leaves the bank dormant in three of five seeds (no debtor-months
  in seeds 0, 1 and 4, `rows.alone_hh_smoothing_trigger`), after one failure each, so its credit
  fields have n = 2. Its bounded prices (55.1 ± 2.0) partly reflect a bank that stopped lending.
  **Likely** part of the dormancy: without `smooth_underwriting` the caps use last month's income,
  so an agent whose trailing-mean income is above 0 but whose last month's income was 0 is a
  candidate yet gets no loan (its debt cap is 0). A unit test checks this rule
  (`test_trigger_without_smoothing_lends_nothing_at_last_income_zero`); how much of the dormancy it
  explains is not measured.
- **Owner keeps payroll alone** lowers closures to 19.6 ± 0.85% a month (step −4.19 ± 3.8 points,
  narrowly beyond the spread), close to its value in Experiment A; its credit fields have n = 3.
- **Interest counted when paid** and **dividends above a target** alone change little. Their credit
  fields have n = 4 and n = 3; the only steps in the tables that exceed their spread are the two DSR
  measures under interest counted when paid, on two seeds (−2.54 ± 1.6 and −6.15 ± 3.8 points). No
  step does under dividends above a target, and none in failures, prices, unemployment or closures
  does under either.

## 5. The rescue dial

`dial_recapitalise_0` and `dial_recapitalise_7` replace `"bankrupt"` by the treasury rescue,
which tops the bank's equity up to 8% of loans; each rescue counts as a failure.

| arm | firms with a loan % (15–40) | firm default %/loan-month (0.35–0.45) | households with debt % (28–45) | median DSR % (10–15) | DSR above 40% % (5–7) | write-offs / loan stock %/month (0.25–0.4) | charge-offs per debtor-month % |
|---|---|---|---|---|---|---|---|
| `rung0` | 0.569 ± 0.66 | 16.1 ± 1.2 [3] | 13.8 ± 13 | 21.8 ± 9.7 [3] | 30.2 ± 14 [3] | 7.23 ± 5.9 [3] | 4.58 ± 2.5 [3] |
| `dial_recapitalise_0` | 0 ± 0 | – | 1.37 ± 0.26 | 8.64 ± 0.91 | 5.65 ± 2.0 | 2.52 ± 0.73 | 1.67 ± 0.40 |
| `rung7` | 9.65 ± 0.28 | 7.59 ± 1.3 | 62.5 ± 0.73 | 3.52 ± 0.028 | 0 ± 0 | 0.00227 ± 0.0024 | 0.00265 ± 0.0027 |
| `dial_recapitalise_7` | 9.47 ± 0.32 | 7.46 ± 0.60 | 61.8 ± 0.97 | 3.57 ± 0 | 0 ± 0 | 0.00360 ± 0.0039 | 0.00326 ± 0.0036 |

| arm | median principal (coins) | median debt (coins) | median debt / income |
|---|---|---|---|
| `rung0` | 260 ± 87 [3] | 489 ± 230 [3] | 2.48 ± 0.60 [3] |
| `dial_recapitalise_0` | 58.2 ± 8.8 | 64.0 ± 10 | 1.04 ± 0.19 |
| `rung7` | 22.4 ± 0.55 | 12.4 ± 0.55 | 0.253 ± 0.0027 |
| `dial_recapitalise_7` | 23.0 ± 0 | 12.8 ± 0.45 | 0.254 ± 0.0027 |

| arm | bank equity | money stock | price index | inflation %/year | unemployment % | capitalist closures %/month | bank failures |
|---|---|---|---|---|---|---|---|
| `rung0` | 53,000 ± 91,000 | 1,320,000 ± 2,300,000 | 539 ± 850 | 42.9 ± 56 | 23.5 ± 3.0 | 23.8 ± 4.0 | 29.4 ± 9.1 |
| `dial_recapitalise_0` | 76.84 ± 16 | 104,100 ± 430 | 56.2 ± 0.59 | 0.107 ± 0.59 | 26.4 ± 0.60 | 27.1 ± 0.47 | 14.6 ± 1.9 |
| `rung7` | 3,555 ± 75 | 109,100 ± 280 | 47.2 ± 1.5 | 0.366 ± 0.25 | 24.6 ± 0.19 | 24.0 ± 0.39 | 0 ± 0 |
| `dial_recapitalise_7` | 3,264 ± 4.1 | 109,700 ± 350 | 48.1 ± 2.1 | 0.0232 ± 0.47 | 24.9 ± 0.44 | 24.1 ± 0.80 | 0 ± 0 |

| step against its rung | firms with a loan % (15–40) | firm default %/loan-month (0.35–0.45) | households with debt % (28–45) | median DSR % (10–15) | DSR above 40% % (5–7) | write-offs / loan stock %/month (0.25–0.4) | charge-offs per debtor-month % |
|---|---|---|---|---|---|---|---|
| `dial_recapitalise_0` | −0.569 ± 0.66 | – | −12.5 ± 13 | −12.7 ± 8.9 [3] | −23.5 ± 12 [3] | −4.90 ± 5.7 [3] | −2.90 ± 2.5 [3] |
| `dial_recapitalise_7` | −0.185 ± 0.14 | −0.127 ± 1.5 | −0.650 ± 1.1 | 0.0501 ± 0.028 | 0 ± 0 | 0.00133 ± 0.0046 | 0.000608 ± 0.0036 |

| step against its rung | bank equity | money stock | price index | inflation %/year | unemployment % | capitalist closures %/month | bank failures |
|---|---|---|---|---|---|---|---|
| `dial_recapitalise_0` | −52,930 ± 91,000 | −1,216,000 ± 2,300,000 | −483 ± 850 | −42.8 ± 56 | 2.92 ± 3.3 | 3.30 ± 4.2 | −14.8 ± 8.2 |
| `dial_recapitalise_7` | −290.5 ± 76 | 563.4 ± 170 | 0.889 ± 2.9 | −0.343 ± 0.44 | 0.313 ± 0.37 | 0.170 ± 0.74 | 0 ± 0 |


- **At rung 0 the rescue reproduces the recapitalisation trap.** Firms with a loan are 0 ± 0,
  households with debt 1.37 ± 0.26%, bank equity 76.8 ± 16 coins over the window, after 14.6 ± 1.9
  rescues. Prices stay bounded (56.2 ± 0.59) because there is almost no credit. **Consistent with**
  the earlier investigation: with loans near 0, a target of 8% of loans is near 0.
- **At rung 7 the dial changes little**: no failures under either rule, and four steps in the tables
  exceed their spread, all small: bank equity (−290 ± 76 coins), the money stock (563 ± 170 coins),
  firms with a loan (−0.185 ± 0.14 points) and the median DSR (0.0501 ± 0.028 points). With the
  causal switches on, the bank does not fail, so the rescue itself is never used. The dial still
  changes two rules that exist only under `"bankrupt"`: investors (none under `"recapitalise"`; at
  rung 7 they put in 99.6 ± 67 coins over the run, 20 to 191 per seed, `rows.rung7[*].invested`) and
  the payout split by bank shares (under `"recapitalise"` it is split by money held). Removing the
  investors alone at rung 7 (`sweep_invest_share_0.0`) moves bank equity by −50.5 ± 84 coins, inside
  its spread and about a sixth of the dial's step (computed: 50.5 / 290 = 0.17). The rest is
  **consistent with** the different payout split, whose rounding remainders stay in equity; not
  isolated.

**Bank failures across the ladder, and the investors' role.** None, in any seed, from rung 2 on,
under `"bankrupt"`. Under `"bankrupt"` at rung 0 there are 29.4 ± 9.1, at rung 1 9.20 ± 2.6. No
bail-in happens from rung 2 on (`bail_in` 0 ± 0). Investors put coins in on every rung, most inside
the spiral: 61,000 ± 76,000 over the run at rung 2 (23,900 to 196,000 per seed,
`rows.rung2[*].invested`), 3,470 ± 190 at rung 3, 1,850 ± 830 at rung 4 and 99.6 ± 67 at rung 7. Two
arms remove them:

| arm | bank failures | invested (coins) | bail-in (coins) | households with debt % | median DSR % | charge-offs per debtor-month % | unemployment % | price index |
|---|---|---|---|---|---|---|---|---|
| `rung2` | 0 ± 0 | 61,000 ± 76,000 | 0 ± 0 | 56.5 ± 8.3 | 78.8 ± 5.6 | 1.47 ± 0.42 | 10.9 ± 1.3 | 26,700 ± 27,000 |
| `no_investors_2` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 69.5 ± 2.4 | 68.5 ± 11 | 0.777 ± 0.35 | 18.3 ± 14 | 56,000 ± 73,000 |
| step against `rung2` | 0 ± 0 | −61,000 ± 76,000 | 0 ± 0 | 13.0 ± 7.3 | −10.3 ± 14 | −0.696 ± 0.76 | 7.37 ± 13 | 29,300 ± 67,000 |
| `rung7` | 0 ± 0 | 99.6 ± 67 | 0 ± 0 | 62.5 ± 0.73 | 3.52 ± 0.028 | 0.00265 ± 0.0027 | 24.6 ± 0.19 | 47.2 ± 1.5 |
| `sweep_invest_share_0.0` | 0 ± 0 | 0 ± 0 | 0 ± 0 | 62.0 ± 1.0 | 3.53 ± 0.034 | 0.00106 ± 0.0015 | 24.7 ± 0.45 | 49.3 ± 2.0 |
| step against `rung7` | 0 ± 0 | −99.6 ± 67 | 0 ± 0 | −0.468 ± 1.3 | 0.0125 ± 0.052 | −0.00159 ± 0.0030 | 0.115 ± 0.40 | 2.10 ± 2.3 |

**Tested** at rungs 2 and 7: the absence of failures does not depend on investors; with
`invest_share` 0 there are no failures and no bail-ins in any seed. At rung 7 every step in the
table but `invested` (**mechanical**) is inside its spread; of the other measures only inflation
(−0.210 ± 0.054 points a year) exceeds it, and the steps in firm default (−0.657 ± 1.1 points per
loan-month) and bank equity (−50.5 ± 84 coins) do not. At rung 2, inside the spiral, removing
investors raises households with debt by 13.0 ± 7.3 points and lowers the median debt by 1,330 ± 830
coins and the median debt-to-income by 3.24 ± 1.3; the steps in charge-offs per debtor-month
(−0.696 ± 0.76 points), the median DSR (−10.3 ± 14 points) and debtors with DSR above 40%
(−3.50 ± 6.2 points) are inside their spread. These are window means of a growing spiral (section
3), so they are reported, not explained. In one seed of `no_investors_2` (seed 4) prices fall back
within the window: the price index at month 120 is 60.0 and window inflation −26.4% a year, against
4,200 to 149,000 and 55 to 205% in the other four seeds, and unemployment is 43.8% against 11.2 to
13.1% (`rows.no_investors_2[*]`, rounded); that seed makes the arm's spread in unemployment
(18.3 ± 14%), and it is not explained. Rungs 3 to 6 were not run without investors.

## 6. The sweep at rung 7

One parameter at a time, rung 7 being the default (`underwriting_months` 12, `bank_equity_init`
0.03, `invest_share` 0.2).

| arm | unemployment % | closures %/month | firms with a loan % | firm default %/loan-month | households with debt % | median principal | write-offs / loan stock %/month | bank equity | price index | bank failures |
|---|---|---|---|---|---|---|---|---|---|---|
| `rung7` | 24.6 ± 0.19 | 24.0 ± 0.39 | 9.65 ± 0.28 | 7.59 ± 1.3 | 62.5 ± 0.73 | 22.4 ± 0.55 | 0.00227 ± 0.0024 | 3,555 ± 75 | 47.2 ± 1.5 | 0 ± 0 |
| `sweep_underwriting_months_3` | 23.3 ± 0.28 | 23.0 ± 0.36 | 11.4 ± 0.23 | 9.23 ± 0.81 | 56.0 ± 0.53 | 20.8 ± 0.45 | 0.00252 ± 0.0042 | 3,465 ± 140 | 47.1 ± 1.7 | 0 ± 0 |
| `sweep_underwriting_months_6` | 23.8 ± 0.50 | 23.2 ± 0.47 | 11.7 ± 0.31 | 8.25 ± 0.62 | 58.6 ± 1.4 | 21.8 ± 0.45 | 0.00544 ± 0.0061 | 3,575 ± 140 | 48.2 ± 0.96 | 0 ± 0 |
| `sweep_bank_equity_init_0.01` | 24.7 ± 0.39 | 24.0 ± 0.49 | 9.44 ± 0.31 | 7.10 ± 0.77 | 62.5 ± 0.95 | 22.4 ± 0.55 | 0.00798 ± 0.0097 | 1,810 ± 15 | 47.8 ± 0.28 | 0 ± 0 |
| `sweep_bank_equity_init_0.1` | 24.9 ± 0.34 | 24.2 ± 0.28 | 9.98 ± 0.31 | 7.31 ± 0.38 | 62.3 ± 0.87 | 22.3 ± 0.45 | 0.00114 ± 0.0016 | 10,530 ± 44 | 48.9 ± 1.4 | 0 ± 0 |
| `sweep_invest_share_0.0` | 24.7 ± 0.45 | 24.3 ± 0.42 | 9.59 ± 0.42 | 6.93 ± 0.37 | 62.0 ± 1.0 | 22.4 ± 0.55 | 0.000673 ± 0.0011 | 3,500 ± 22 | 49.3 ± 2.0 | 0 ± 0 |
| `sweep_invest_share_0.1` | 24.7 ± 0.18 | 24.1 ± 0.36 | 9.77 ± 0.17 | 7.54 ± 0.86 | 62.5 ± 0.39 | 22.6 ± 0.55 | 0.00489 ± 0.0041 | 3,578 ± 95 | 48.7 ± 1.1 | 0 ± 0 |
| `sweep_invest_share_0.4` | 24.6 ± 0.26 | 23.9 ± 0.32 | 9.66 ± 0.27 | 7.51 ± 1.3 | 62.5 ± 0.71 | 22.6 ± 0.55 | 0.00392 ± 0.0032 | 3,564 ± 66 | 47.7 ± 1.6 | 0 ± 0 |


The sweep changes little. Across the eight arms (computed: minimum and maximum of the means above)
unemployment is 23.3 to 24.9%, the closure rate 23.0 to 24.3% a month, firms with a loan 9.44 to
11.7%, firm default 6.93 to 9.23% per loan-month, households with debt 56.0 to 62.5%, the median
principal 20.8 to 22.6 coins, and the price index 47.1 to 49.3; there are no failures. A shorter
underwriting window (3 or 6 months) gives more firms with a loan (11.4 ± 0.23% and 11.7 ± 0.31%) and
fewer households with debt (56.0 ± 0.53% and 58.6 ± 1.4%). Firm default is higher in the mean
(9.23 ± 0.81% and 8.25 ± 0.62%), but its steps against rung 7 (1.64 ± 1.7 and 0.659 ± 1.3 points)
are inside their spread. With no investors (`invest_share` 0) there are still no failures (section
5). Bank equity follows the founding capital (1,810 ± 15 at 0.01, 10,530 ± 44 at 0.1):
**mechanical**, since the founding capital is the floor of the capital target, above which
everything is paid out. No sweep value brings any target within reach.

## 7. Which results are mechanical

- **Fewer zero-wage months under monthly payroll** (sections 2 and 3): every employer pays every
  employee once a month by rule.
- **The identity through bail-in**: a bail-in moves existing coins from money holders to cover
  negative equity, and investors' coins move from money to equity, so M + E − L is unchanged by
  construction; `max_abs_identity_gap` 0 confirms the code.
- **Credit lowering closures**: in the money-and-inflation design's own words, credit lowers
  closures because it fills the cash gap that defines a closure. The low closure rates of rungs 1
  and 2 (13.3 ± 1.9% and 10.2 ± 1.3% a month) and of `alone_hh_reserve_instalments` (7.60 ± 2.4%)
  come with the spiral's growing credit and are reported, not claimed as a benefit.
- **Prices following money**: the price level is month spending over goods sold, so the spiral's
  money growth appears one-for-one in prices.
- **Dividends at a fixed target**: under `payout_above_target`, equity above the target is paid out
  each month, so bank equity is held near the target (3,555 ± 75 coins at rung 7) and moves with the
  founding capital in the sweep (section 6). Under `"bankrupt"` investors also hold equity up to the
  target from below: when it is under the target and the bank's 12-month return beats holding money,
  they buy new shares until the target is reached.

## 8. Limits

- **One bank, one size, one run length.** 1,000 agents, 10 nodes, 120 months, five seeds. The spiral
  arms' numbers depend on the run length (section 3); the steady arms were not run longer.
- **Order matters.** The ladder adds switches in one order. The alone arms sit on rung 0, which is
  itself unstable (dormant or inflating seeds), so their steps are mostly inside the spread and
  several have n < 5. Interactions are not measured beyond the ladder.
- **Investors are isolated only at rungs 2 and 7.** Without investors there are no failures at
  either rung (`no_investors_2`, `sweep_invest_share_0.0`, section 5); rungs 3 to 6 were not run
  without them. The rung 2 comparison sits inside the spiral, whose window means are not
  steady-state values.
- **Loss rates at rungs 4–7 rest on very few write-offs** of very small loans: 117 to 273 coins a
  seed over the window at rung 4 and 0 to 46 at rungs 5–7 (`credit.hh_write_offs`). At rungs 5–7
  their sds are as large as their means.
- **Wright's firm churn is untouched.** Firm default and closures stay far above their targets on
  every rung, as the causal-credit design expected unless keeping payroll apart changed it enough;
  it lowers closures by 7.62 ± 0.63 points with money off but leaves them near a quarter of firms a
  month.
- **The targets not measured here** (the real-wage response, inflation persistence, households with
  debt rising with income) are outside this experiment.

## 9. Open questions for the owner

1. **Wright's firm churn as the floor.** With every credit switch on, about a quarter of capitalist
   firms close each month and the median firm lives 3 months, so firm default per loan-month stays
   17 to 22 times the target. Is that floor acceptable as a property of the anchor model, or should
   firm survival itself be examined before credit is judged against firm-loss targets?
2. **Are tiny gap loans a realistic credit market?** At rungs 4–7 about 62% of agents owe a median
   12 to 15 coins, and the median DSR is 3.52 ± 0.028% at rung 7, against a target of 10–15%.
   Whether the smoothing trigger describes the borrowing the targets refer to, or only one part of
   it (with larger, longer loans for other purposes missing from the model), is open.
3. **Which rule ends the spiral at rung 3?** `smooth_underwriting` turns on trailing-mean income,
   months before founding counting as zero and the no-top-up rule at once; its effect on the spiral
   is tested, but which rule ends it is not isolated. The sweep shows a 3-month window also holds at
   rung 7, but the spiral arms were not re-run with shorter windows or with each rule alone.
4. **What do investors contribute?** Not the absence of failures at rungs 2 and 7: without investors
   both have no failures in any seed (section 5). Rungs 3 to 6, where investors put in 3,470 ± 190
   (rung 3), 1,850 ± 830 (rung 4), 99.4 ± 67 (rung 5) and 99.6 ± 67 (rung 6) coins over the run,
   were not run without them.
5. **Several banks.** With no failures from rung 2 on, a single bank never exercises the bail-in
   rule at the top rungs. Under `"bankrupt"` a bank can also stay dormant (rung 0 seeds 1 and 2,
   `alone_hh_smoothing_trigger` seeds 0, 1 and 4, where `invested` is 0): by the rules, at equity 0
   it has no lending room, so no loans and no profit, and at equity 0 investors buy only on a
   positive profit, so nothing restarts it. A bank entry rule would bear on this. Whether to proceed
   to several banks, with entry and failure, now, or first to settle questions 1 and 2.

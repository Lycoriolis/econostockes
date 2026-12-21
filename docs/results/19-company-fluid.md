# Company-level fluid test on SEC EDGAR filings, and the single-shot holdout

This stage moved the fluid hypothesis from eight quarterly Z.1 sectors (Stage 18) down to
individual US public companies filing annual 10-K reports with the SEC. Each company is a node,
its excess book return $P_{i,t-1}$ is its pull (**high $P$ = depression**, drawing capital in —
the reverse of Stage 18's low $\phi$), capital inflow $I_{i,t}$ is the primary flow, and the
company's own operating cash flow $S_{i,t-1}$ sits in the base model so $c$ asks whether higher
return attracts capital beyond internally generated cash.

The design is `docs/superpowers/specs/2026-12-18-company-fluid-test-design.md`, cited as
"spec §6" and so on. The plan is `docs/superpowers/plans/2026-12-18-company-fluid-test-plan.md`.
Rulings and owner decisions are recorded in `docs/results/19-company-fluid-decisions.md`.

**Corrected 2026-12-21, after the holdout.** An audit (`results/companies/audit.json`) found that
the calibration overstated the test's power and that two sensitivity checks did not run as
specified. The verdict, the fit and the holdout numbers are unchanged; sections 2, 4, 5 and 6 and the
wording of the summary are corrected. No holdout row was read again.

**Where the numbers come from.** Every measured number below comes from one of these committed
JSON files (`results/` is git-ignored, so each was committed with `git add -f`):

| file | what it holds | written by | committed in |
|---|---|---|---|
| `results/companies/data_counts.json` | fit-sample counts, missingness, identity failures, cut points, own-variable stats (holdout locked) | `uv run python -m experiments.companies.data_counts` | `90ef7e1` |
| `results/companies/frozen_rules.json` | Stage 19 calibration, matched generator settings, power at $c_{\min}$, per-term convergence, test 1 false-alarm rate, checksum `sha256:8fe0501c…` | `uv run python -m experiments.companies.calibrate` | `2c6afc3` |
| `results/companies/fit.json` | fit on fit companies 2012–2022: 6 models, CV ladder, Tests 1 & 2, confound, sensitivities | `uv run python -m experiments.companies.run_fit` | `cca5c64` |
| `results/companies/holdout.json` | single-shot zero-refit holdout on sets A, B (verdict) and C (reported), plus sensitivity variants on A & B | `uv run python -m experiments.companies.run_holdout --confirm-frozen` | `62d8644` |
| `results/companies/audit.json` | audit after the holdout: calibration against the real fit, cost of each required field, identity check redone (holdout locked) | `uv run python -m experiments.companies.audit` | with the 2026-12-21 correction |
| `results/companies/holdout_attempts.jsonl` | append-only log (two lines: `attempt` before load, `complete` after write; sha256 `9a4a82df…`) | same command | `62d8644` |

Commit SHAs here and in the JSON files are from before the 2026-12-19 history cleanup;
`docs/results/commit-sha-map.md` gives the new ones.

The holdout ran **once**, on 2026-12-19, from `10:29:23` to `10:29:46` UTC (`22.5 s` in the run's
timing). All four pins (`git_sha` `c2889c78…`, `frozen_checksum`, `fit_sha256`, `facts_sha256`)
matched before and after scoring with `git_dirty: false` and `zero_refit: true`.

Explanations are labelled **tested** (a run isolates the cause), **consistent with** (not
isolated) or **mechanical** (follows from the rules or accounting). Paragraphs marked
*Interpretation* are readings, not measurements.

**In short.** By the pre-registered rule, the primary verdict is **`not testable`**: calibration
power of Test 1 at $c_{\min} = 0.05348$ fell below $0.8$ at `sp_corr = 0.8` (`0.720`; it was
`0.986` at `0.0` and `0.948` at `0.5`). Those figures are themselves too high: with the standard
error of the real fit, power at $c_{\min}$ is only about `0.20` (section 2). This stage therefore
does not show that the pull is absent; it shows that adding it did not improve forecasts in this
sample. Reported beside it, **`verdict_if_testable` is
`fails test 1, 3, 4`**. On the fit sample (`2,336` rows, `602` companies, `2012–2022`), Darcy's
slope is positive but noisy ($c = 0.03833$, two-way clustered SE $0.06148$, $p = 0.2735$,
95% CI $[-0.09865, +0.17531]$), failing Test 1. Block permutation passes Test 2
($p = 0.000999$), but every fluid term (`darcy`, `drag`, `viscosity`) fails the 1-SE paired CV
keep rule, leaving `last_kept = base`. On the holdout, adding $P_{t-1}$ worsens squared error
relative to both `base` (Test 3) and the corporate-finance rival `cf` (Test 4) on **both**
verdict sets A (`p = 0.8449` and `0.8445`) and B (`p = 0.9929` and `0.9929`), and on Set C
(`p = 0.9947` and `0.9771`).

## 1. Sign convention, sample, and data quality

**Sign convention (reverse of Stage 18).** Excess book return is
$P_{i,t-1} = R_{i,t-1} - \text{median}_t(R)$ where $R_{i,t}$ is operating income over lagged
assets $K_{i,t-1}$. Higher $P$ means a stronger depression that should draw capital in ($c > 0$).
In Stage 18, lower potential $\phi$ drew funds in.

**Sample extraction.** Streaming `companyfacts.zip` (`1,432,481,847` bytes) and
`submissions.zip` (`1,586,836,656` bytes) yielded `112,364` annual rows across `13,755`
companies (`fy 2003–2026`). With the holdout lock on (fit companies, `fy 2012–2022`),
`data_counts.json` records:
- `28,648` in-sample fit rows across `4,823` companies (excluded: `13,922` financial SIC,
  `10,396` small lagged assets $<\$10\text{M}$, `4,380` no lagged assets, `1,597` utility SIC,
  `250` missing SIC).
- **`2,336` common rows across `602` companies** meeting `COMMON_REQUIRES` (`I`, `I_prev`,
  `S_prev`, `P_prev`, `sigma_prev`, `log_K_prev`, `leverage_prev`, `cash_prev`,
  `sales_growth_prev`). **Mechanical:** the dominant bottleneck is missing short-term debt tags
  for leverage (`debt_current` missing on `25,752` of `28,648` rows; `short_term_borrowings`
  missing on `25,943`).
- Cash-flow identity check (`0.1%` of $K_{t-1}$): `25,853` checked, `2,088` failed, `2,795`
  unchecked.

## 2. Calibration before freezing (`frozen_rules.json`)

Before freezing, only counts, cut points, own-variable statistics, and the base model with
$P, R, R_{t-1}, \sigma_{t-1}$ blinded were read from the real panel (spec §7.1). From the
common fit rows, $sd(P_{t-1}) = 0.186991$, giving $c_{\min} = 0.01 / sd(P) = 0.053479$.

Indirect inference matched $\rho = 0.3$, `e_ar = -0.3`, and `t_df = 3.0`. Both `e_ar` and
`t_df` hit the lower boundaries of their declared grids (`on_grid_edge: true` on both).

**Power at $c_{\min}$ (500 synthetic worlds per `sp_corr`; zero failed worlds):**

| `sp_corr` | power (SE) | mean bias in $\hat c$ | 95% CI coverage | failed |
|---|---|---|---|---|
| `0.0` | `0.986` (`0.005`) | `+0.0176` | `0.838` | `0` |
| `0.5` | `0.948` (`0.010`) | `+0.0155` | `0.910` | `0` |
| `0.8` | `0.720` (`0.020`) | `+0.0151` | `0.926` | `0` |

By ruling R13, `power_at_c_min` is the lowest value across `sp_corr` (`0.720 < 0.80`), so
`testable` is `false`. Notice also the upward bias in $\hat c$ (`+0.0151` to `+0.0176`, about
28–33% of $c_{\min}$), which reduces CI coverage to `0.838` at `sp_corr = 0.0`.

**The table overstates the real test's power (found 2026-12-21, `audit.json`).** The synthetic
worlds are much calmer than the real sample. Their residual kurtosis averages `4.55` against `29.34`
in the real data, and the spread of $\hat c$ across worlds is `0.018`, `0.019` and `0.029`, while the
real two-way clustered SE is `0.0615`: `2.1` to `3.4` times wider. With that SE and 10 degrees of
freedom, power at $c_{\min}$ is about **`0.20`**, and 80% power would need $c \approx 0.164$, a pull
worth 3.1% of capital a year per standard deviation of $P$, three times the smallest effect of
interest. This is approximate, since an SE from 11 year clusters is itself noisy. It does not
change the verdict, which was already `not testable`; it makes that verdict much firmer.

The match on persistence is also not unique. Pairs with $\rho = -$`e_ar` from `(0, 0)` to
`(0.3, -0.3)` fit almost equally well (distance `0.00179` to `0.00184`), so the chosen pair says
little about the real persistence.

**Base world — Test 1 false-alarm rate and per-term CV convergence (200 worlds each; zero failed):**

| `sp_corr` | Test 1 size (`count/200`, SE) | `darcy` conv / keep (conv-only) | `drag` conv / keep (conv-only) | `viscosity` conv / keep (conv-only) |
|---|---|---|---|---|
| `0.0` | `0.040` (`8/200`, `0.014`) | `200/200` / `0.025` (`0.025`) | `200/200` / `0.000` (`0.000`) | `184/200` / `0.010` (`0.011`) |
| `0.5` | `0.035` (`7/200`, `0.013`) | `200/200` / `0.040` (`0.040`) | `200/200` / `0.000` (`0.000`) | `183/200` / `0.010` (`0.011`) |
| `0.8` | `0.055` (`11/200`, `0.016`) | `200/200` / `0.020` (`0.020`) | `200/200` / `0.005` (`0.005`) | `185/200` / `0.010` (`0.011`) |

**Tested, in these synthetic worlds:** winsorising does not inflate Test 1 false alarms
(`max_size_test1 = 0.055` at `sp_corr = 0.8`). Their tails are lighter than the real ones, so this
does not settle the rate on real data. Reporting convergence per term exposed the ~8% of `viscosity` CV fits that
did not converge (`183–185/200`), which a pooled rate would have hidden.

**Recovery (100 worlds each, all `100/100` converged, zero failed) and payout (200 worlds each):**
- `drag` (planted $c = 0.2674$, $\beta = 20.0$): median converged $c$ `0.2772–0.3309`, $\beta$ `8.8544–15.0739`.
- `viscosity` (planted $c_0 = 0.6779$, $\theta = 13.3362$): median converged $c_0$ `0.5715–0.5978`, $\theta$ `9.5278–9.5979`.
- `payout` ($-c_{\min} P$): `100%` negative $\hat c$ at every `sp_corr`; $p_{\text{less}} < 0.05$ in `0.975 / 0.960 / 0.775`; Test 1 passed in `0.000`.

## 3. Fit sample results (`2012–2022`, `n = 2,336`, `602` companies)

**Core verdict tests (fit-sample half):**
- **Test 1 (Darcy $c > 0$, two-way clustered, `df = 10`):** $\hat c = 0.03833$, SE $0.06148$,
  $t = 0.6235$, one-sided $p = 0.2735$, 95% CI $[-0.09865, +0.17531]$ (`psd_fixed: false`)
  $\rightarrow$ **fails Test 1**.
- **Test 2 (block permutation, `1,000` draws, `553` permuted companies across `64` strata, `49` alone):**
  `p_greater = 0.000999` (`perm_c_mean = -0.01206`, `perm_c_sd = 0.01938`) $\rightarrow$ **passes Test 2**.
- *Interpretation.* Test 1 and Test 2 diverge sharply because two-way clustering over 11 fiscal
  years gives an SE (`0.0615`) more than three times the permutation SD (`0.0194`). Moreover,
  re-assigning $P$ while leaving $S$ fixed breaks the strong $P$–$S$ correlation (`0.8418`),
  shifting the permutation distribution downward around `-0.012`.

**CV keep ladder (spec §5.3, 10 company folds, paired 1-SE rule, all converged):**

| step | vs | mean MSE gain | SE of gain | kept? |
|---|---|---|---|---|
| `darcy` | `base` | `-5.696e-5` | `4.376e-5` | **no** |
| `drag` | `base` | `+5.258e-5` | `1.166e-4` | **no** |
| `viscosity` | `base` | `+2.011e-5` | `8.161e-5` | **no** |

`last_kept = base`.

**All six fitted models (fit sample, all converged):**

| model | MSE | MAE | $R^2$ | key parameters |
|---|---|---|---|---|
| `base` | `0.022499` | `0.07969` | `0.0128` | $\rho = 0.0305$, $\gamma = 0.0570$ |
| `darcy` | `0.022484` | `0.07987` | `0.0135` | $\rho = 0.0319$, $\gamma = 0.0161$, $c = 0.0383$ |
| `drag` | `0.022384` | `0.07964` | `0.0179` | $\rho = 0.0280$, $\gamma = -0.0228$, $c = 1.2187$, $\beta = 413.1$ |
| `viscosity` | `0.022423` | `0.07966` | `0.0161` | $\rho = 0.0312$, $\gamma = 0.0104$, $c_0 = 0.1425$, $\theta = 12.94$ |
| `cf` | `0.021726` | `0.07841` | `0.0468` | $\rho = 0.0490$, $\gamma = 0.1142$, cash `0.2466`, lev `-0.0127`, logK `-0.0029`, sales `0.0030` |
| `cf_plus_darcy` | `0.021685` | `0.07869` | `0.0486` | `cf` + $c = 0.0653$ (SE `0.0639`, $p = 0.1654$) |

**Confound (spec §5.4):** `corr(P_prev, S_prev) = 0.8418`, $R^2(P\text{ on controls + years}) = 0.7237$,
and `VIF(P) = 3.62` inside `cf_plus_darcy`. Adding $P$ shifts `gamma` sharply (from `0.0570` to
`0.0161` in `darcy`, and from `0.1142` to `0.0489` in `cf_plus_darcy`), **consistent with**
heavy overlap between operating income and operating cash flow. Note also that `drag` fits
$\beta = 413.1$, saturating the Forchheimer inverse strongly even at small pulls.

## 4. Single-shot holdout (`holdout.json`, zero refit)

- **Primary verdict:** **`not testable`** (`power_at_c_min = 0.720 < 0.80`).
- **`verdict_if_testable`:** **`fails test 1, 3, 4`** (CI upper `0.17531` is not below `c_min = 0.05348`, so it would not be `"absent"` either).

| model | Set A MSE (`n=644`, 149 cos) | Set A MAE | Set B MSE (`n=608`, 285 cos) | Set B MAE | Set C MSE (`n=136`, 65 cos) | Set C MAE |
|---|---|---|---|---|---|---|
| `base` | `0.020803` | `0.07857` | **`0.021786`** | `0.08090` | `0.023771` | `0.07691` |
| `darcy` | `0.020842` | `0.07878` | `0.022096` | `0.08194` | `0.023966` | `0.07847` |
| `drag` | **`0.020646`** | `0.07788` | `0.022113` | `0.08245` | `0.024342` | `0.08185` |
| `viscosity` | `0.021005` | `0.07838` | `0.022174` | `0.08261` | `0.023869` | `0.07912` |
| `cf` | `0.020901` | `0.07737` | `0.021789` | `0.07903` | **`0.022992`** | `0.07307` |
| `cf_plus_darcy` | `0.020963` | `0.07779` | `0.022332` | `0.08063` | `0.023225` | `0.07504` |

**Clustered Diebold–Mariano tests (negative `mean_diff` favours the fluid model):**
- **Set A (held-out companies, `2012–2022`, `df = 148`):**
  - Test 3 (`darcy` vs `base`): `+3.93e-5` (SE `3.86e-5`, $t = +1.0184$, $p = 0.8449$) — **fail**.
  - Test 4 (`cf_plus_darcy` vs `cf`): `+6.29e-5` (SE `6.19e-5`, $t = +1.0164$, $p = 0.8445$) — **fail**.
- **Set B (fit companies, `2023–2025`, `df = 284`):**
  - Test 3 (`darcy` vs `base`): `+3.11e-4` (SE `1.26e-4`, $t = +2.4670$, $p = 0.9929$) — **fail**.
  - Test 4 (`cf_plus_darcy` vs `cf`): `+5.44e-4` (SE `2.20e-4`, $t = +2.4682$, $p = 0.9929$) — **fail**.
- **Set C (held-out companies, `2023–2025`, reported only, `df = 64`):**
  - Test 3: `+1.95e-4` ($t = +2.6355$, $p = 0.9947$); Test 4: `+2.33e-4` ($t = +2.0362$, $p = 0.9771$).

*Interpretation.* Although `drag` had the lowest MSE on Set A (`0.020646`), it failed the fit
CV keep rule and performed worse than `base` and `cf` on both future-year sets B and C. Adding
linear $P_{t-1}$ gave a higher squared error on all three holdout sets. On Set A the difference is
within noise (about one SE); in 2023–2025, on Sets B and C, it is about two SE or more. A slope this
imprecise can hurt forecasts even when a true pull exists, so this is evidence against using this
estimate to forecast, not evidence that the pull is absent.

## 5. Sensitivity checks (spec §7.4, reported, no verdict)

| variant | fit `n` | fit $\hat c$ (SE, $p_{\text{gt}}$) | Set A best / Test 3 $p$ / Test 4 $p$ | Set B best / Test 3 $p$ / Test 4 $p$ |
|---|---|---|---|---|
| `no_loss_makers` ($R_{t-1} \ge 0$) | `1,890` | `0.17826` (`0.18114`, `0.1741`) | `base` / `0.816` / `0.742` | `base` / `0.999` / `0.988` |
| `industry_demeaned_P` | `2,336` | `0.04671` (`0.04074`, `0.1392`) | `base` / `0.938` / `0.957` | `base` / `0.950` / `0.963` |
| `identity_ok_only` | `1,968` | `-0.00168` (`0.04136`, `0.5158`) | `cf` / `0.224` / `0.664` | `darcy` / `0.014` / `0.981` |
| `outcome_J` | `2,332` | `0.02039` (`0.05852`, `0.3674`) | `base` / `0.862` / `0.923` | `cf` / `0.998` / `0.993` |
| `outcome_dK` | `2,336` | `0.37053` (`0.12488`, `0.0071`) | `base` / `0.505` / `0.596` | `cf` / `0.950` / `0.948` |

- **Industry-level Darcy (`≥ 200` fit rows):** SIC `28` (`n=260`, `c=0.1920`, `p=0.145`),
  `36` (`n=203`, `c=-0.2777`, `p=0.888`), `38` (`n=219`, `c=0.0745`, `p=0.404`),
  `73` (`n=212`, `c=0.0836`, `p=0.0064`).
- **By size quintile (`log_K_prev`):** monotonically declines from smallest (`q1`: `n=467`,
  `c=0.1079`, `p=0.113`) through `q2` (`0.0271`, `0.350`), `q3` (`0.0791`, `0.104`),
  `q4` (`-0.0142`, `0.561`) to largest (`q5`: `n=468`, `c=-0.1142`, `0.821`).
- **The drain (`outcome_J`):** low-pull companies (`n=673`, $P < 0$) averaged `J = +0.09772`
  (median `-0.00047`); high-pull companies (`n=1,659`, $P \ge 0$) averaged `J = -0.02023`
  (median `-0.04109`; difference `-0.11795`). Conditional on `base`, Darcy on `J` gives
  `c = 0.02039` (`p_less = 0.6326`).
- **Error in `identity_ok_only` (found 2026-12-21):** spec 7.4 drops the rows that *fail* the cash
  identity. The run also dropped rows that could not be checked: `135` of them, beside `233` that
  fail. Done as specified, on `2,103` fit rows, the slope is $c = 0.04941$ (SE `0.06394`,
  `p = 0.2288`), close to the main fit, not `-0.00168`. The holdout rows of this variant had the same
  fault and were not rescored, so its row above, including `darcy` beating `base` on Set B by
  `-1.44e-5` (`p = 0.0145`) and on Set A by `-1.4e-6` (`p = 0.224`), should not be used.
- **Error in `industry_demeaned_P` on Set B (found 2026-12-21):** the industry medians were computed
  for 2012–2022 only, so every 2023–2025 row was measured against one overall median (`0.0794`)
  instead of its industry's. The Set B result does not test industry-relative pull. The fit and Set A
  are not affected.
- **Note on `outcome_J` and `outcome_dK`:** both keep $I_{t-1}$ as the persistence term, as in the
  main models, not the outcome's own lag.
- **Note on `outcome_dK`:** lagged book return strongly predicts next year's book-asset growth
  in-sample (`c = 0.3705`, `p = 0.0071`), **consistent with** retained earnings mechanically
  expanding book assets, yet adding $P_{t-1}$ still failed to beat `base` or `cf` out of sample
  on either Set A (`p = 0.505, 0.596`) or Set B (`p = 0.950, 0.948`).

## 6. Limits

- **Book returns, no market prices.** Operating income over lagged book assets cannot see
  growth expectations, Tobin's $q$, or equity mispricing.
- **Current SIC.** `submissions.zip` supplies each company's current SIC applied back through
  2011; historical SIC reclassifications are absent.
- **As-first-reported filings.** Earliest qualifying 10-K/10-K/A prevents holdout leakage, at the
  cost of keeping values that later filings restated.
- **Low power.** About `0.20` at $c_{\min}$ with the real standard error (section 2). Neither the
  fit nor the holdout can tell a small pull from none.
- **Severe sample narrowing, and a different kind of company.** Requiring both tags of a debt pair
  for leverage is nearly the whole loss: without it the common sample would have `18,911` rows
  (`3,330` companies) instead of `2,336` (`602`). The rows kept are larger (median lagged assets
  \$3.7 billion against \$0.8 billion), less often loss-making the year before (`19%` against `34%`)
  and less spread in pull (sd `0.187` against `0.287`). The result speaks for that narrower group.
  No model was fitted on the larger sample, so a new test on it can still be frozen first.
- **Persistence is not inertia.** $\rho I_{t-1}$ sits in every model and is never claimed as
  fluid inertia.
- **Grid-edge calibration.** Both `e_ar = -0.3` and `t_df = 3.0` hit the lower edge of their
  declared calibration grids, and $\hat c$ showed `+0.015` to `+0.018` upward bias in the
  calibrated worlds.
- **New keep rule.** The paired 1-SE CV rule over 10 company folds was borrowed in spirit from
  Stage 18's penalty rule and disclosed as a new rule for this stage.

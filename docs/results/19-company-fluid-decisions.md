# Stage 19 decisions and rulings

Spec: `docs/superpowers/specs/2026-12-18-company-fluid-test-design.md` (§9 below, copied).

## Decisions and their status

| Decision | Who | Status |
|---|---|---|
| Nodes are companies | owner, 2026-12-18 | decided |
| What capital, from whom; one investor pool | delegated to Claude by the owner, 2026-12-18 | Claude's call, revised after the builder check: capital inflow I primary, own cash S in every model, outside money J secondary |
| Free SEC data, book returns, no market prices | owner (no WRDS), 2026-12-18 | decided |
| Focused test first, simulator next | owner, 2026-12-18 ("proceed") | decided |
| Every choice marked *(Claude's call)* | Claude | proposal, for owner review |

## Rulings

Every task appends its rulings here.

### Task 2 (annual facts, `src/econostockes/companies/facts.py`) *(Claude's call)*
- Stock (instant) tags such as `Assets` use the instant dated at the end of the company's
  annual period for that fiscal year (ruling R7); instants at other dates are not used.
- The continuing-operations tags, which the spec does not spell out, are
  `NetCashProvidedByUsedIn{Investing,Operating,Financing}ActivitiesContinuingOperations`.
  They fill `cfi`/`cfo`/`cff` per fiscal year only when the total tag is missing
  (`continuing_fallback`), and are also kept on their own as `cfi_cont`/`cfo_cont`/`cff_cont`.
- Among qualifying 10-K and 10-K/A facts for one (tag, period), the earliest filed wins; on
  equal filing dates the 10-K, then the smaller accession number (ruling R6 below).
- Fiscal-year collision: decided once per company and label by ruling R7 below; the losing
  periods are counted per row in `FactTable.collisions`, and the row's period is recorded in
  `FactTable.period_start` / `period_end`.
- Only forms `10-K` and `10-K/A` count (`10-KT` transition reports and others are dropped).
- Ruling R6 (controller, 2026-12-18): earliest filed wins between 10-K and 10-K/A; the 10-K is
  preferred only on equal filing dates. Why: spec 4.2's intent, that later filings never
  rewrite earlier years so no holdout-era filing changes fit data, wins over its
  10-K-over-10-K/A preference, which would let a 2023+ 10-K comparative replace a fit-year
  value first filed in a 10-K/A. Cost if wrong: a few early amendments counted where an
  original 10-K came later.
- Ruling R7 (controller, 2026-12-18): for each (company, fiscal-year label) one annual period is
  chosen once, from the qualifying duration facts of all tags in `TAGS`: the period whose
  earliest qualifying filing is earliest wins; only when the competing periods first appear on
  the same filing date does the period ending later win. Every logical name takes its value
  from that period only (flows: that duration; stocks: the instant at its end), so one row never
  mixes period ends. Why: the same principle as R6, as first reported per label; keeping the
  later-ending period regardless of filing date let a 2023+ filing with a recast period rewrite
  a fit-year value. Cost if wrong: after a fiscal-year change the older period can keep the
  label in rare cases.

### Task 3 (panel, holdout lock, data-quality counts)
- Ruling R4 (controller, 2026-12-18): `/data/interim/` is gitignored; the extracted
  `data/interim/sec/facts.npz` is never committed. Cost: none.
- Ruling R5 (controller, 2026-12-18): before any real download, `download_bulk` decodes a
  `Content-Encoding` of gzip (also x-gzip, concatenated members) or deflate (zlib-wrapped or
  raw) while streaming, refuses any other encoding, and checks that the saved file opens as a
  zip (`zipfile.is_zipfile`); otherwise it raises and leaves neither the file nor a manifest
  entry. The manifest records the encoding received. Why: the request sends
  `Accept-Encoding: gzip, deflate`, and a gzipped body saved as `.zip` would corrupt every
  later step silently. Cost: a few lines.
- Ruling R9 (controller, 2026-12-18): an annual period is identified by its end date. A flow
  tag matches any qualifying duration (335-395 days) ending on the period's end date; start
  differences are ignored, and per tag the first-reported such duration counts. The recorded
  `period_start` is the start of the period's first-reported flow fact. Why: 52/53-week filers
  tag starts inconsistently (a day apart between tags of one filing), and keying on
  (start, end) silently dropped those tags for the year and counted false collisions. Cost if
  wrong: two genuinely different durations with one end date (not seen) would be merged.
- Panel choices *(Claude's call, open to the owner; nothing has been fitted)*:
  - Sample: a company-year (target year 2012-2025) leaves the sample for the first of these
    reasons, counted by reason and year: CIK absent from `submissions.zip`; empty or non-numeric
    SIC; SIC 6000-6999; SIC 4900-4949; no `Assets` at the end of t-1 (no row for t-1); K_t-1
    below 10 million USD. SIC is the current one, applied to every year (spec 4.1).
  - Winsorising: each yearly series I, S, J, R, dK, leverage, cash, sales growth, log K and
    sigma is clipped at the 1st/99th percentile (numpy linear interpolation) of its values on
    fit rows (fit companies, in the sample, target years 2012-2022), and the lags take the
    clipped values. P comes from the clipped R and is not clipped again; sigma is computed from
    the clipped R, then clipped with its own cut points. The identity residual is a diagnostic
    and is not clipped.
  - Yearly median of R: over in-sample fit-company rows of that year, from 2011 (P_prev of the
    first target year 2012 needs the 2011 median) to the last year loaded. With the lock on that
    is 2011-2022; the medians of 2023+ exist only after unlocking and use fit companies only.
  - sigma_t-1: sample standard deviation (ddof 1) of R over t-1, t-2, t-3, when at least two of
    them exist.
  - Leverage: a debt pair counts only when both of its tags are reported (spec: a missing value
    is never imputed); otherwise the fallback pair, otherwise missing. `data_counts.json`
    reports how many rows had only one tag of a pair, so the cost of this reading is visible
    before freezing.
  - Cash identity: a missing FX line counts as zero (no exchange-rate effect reported); a
    missing cash-flow total or dCash leaves the row unchecked. A row fails when
    |residual| > 0.1% of K_t-1. Checked, failed and unchecked rows are counted by year and
    2-digit SIC; `identity_ok` is True only for checked rows within tolerance.
  - `continuing_fallback` flags a row when any cash flow it uses (cfi, cfo, cff in t; cfi, cfo
    in t-1 for the lags) came from a continuing-operations tag.
  - Common sample (spec 4.6): the target I and every predictor of 5.2-5.4 (I, S, P, sigma,
    log K, leverage, cash, sales growth, all at t-1) exist.
  - Holdout lock: without `allow_holdout=True` the facts of held-out companies and of fiscal
    years >= 2023 are removed before anything is computed; asking for them through the loader's
    `years` or `ciks` arguments raises `RuntimeError("holdout")`. `fit_statistics` returns the
    cut points and the medians through 2022, identical locked or unlocked (tested).
  - `data_counts.json` (spec 7.1): counts, cut points, and for each variable alone its
    quantiles, mean, sd and within-company lag-1 autocorrelation (pooled Pearson correlation of
    consecutive-year pairs of panel rows of one company), on all panel rows and on the common
    rows. Nothing relates two variables; a test asserts that no key path pairs P or R with a
    flow (I, J, S, dK).

### Task 6 (calibration and the frozen rules, `src/econostockes/companies/calibrate.py`)
- Controller rulings carried here (2026-12-18):
  - R12: every keep-rule run (`cv_keep`) gets fit-company, fit-year common rows only; on the
    real panel nothing but the base model is ever fitted (below).
  - R13: the S-P innovation correlation `sp_corr` cannot be estimated before freezing (it
    relates P to a flow, spec 7.1). Power, false keeps, recovery and the payout world are
    calibrated at sp_corr = 0, 0.5 and 0.8, all three recorded; the power the verdict uses is
    the lowest of the three.
  - R14: rho and the residual autocorrelation `e_ar` are set by indirect inference (below), not
    by plugging the real residual autocorrelation in; the grid, the match and the mean bias of
    c-hat at c_min are recorded in `frozen_rules.json`.
  - Task 4 minors closed here: `frozen_rules.json` records the small-sample convention
    `small_sample: "t(G-1), CGM per-part G/(G-1)(N-1)/(N-K)"`; the calibration refuses a panel
    with fewer common fit companies than the 10 folds and any non-finite keep-rule gain, so
    `cv_keep` never passes NaN silently.
  - Task 3 note: the common mask is read from `panel.common`, never rebuilt, so an owner ruling
    on the leverage pair before the full run changes the calibration with it.
- Choices *(Claude's call, open to the owner; nothing with P has been fitted on real data)*:
  - Real rows: `panel.common & is_fit & fiscal years 2012-2022` of the locked panel
    (`allow_holdout=False`; an unlocked panel is refused).
  - What is read from them (spec 7.1): P_{t-1} and S_{t-1} alone (sd, within-company lag-1
    autocorrelation over consecutive common rows); the base model fitted once on a copy of the
    panel with P, R, R_prev and sigma set to NaN (`blind`), giving rho-hat, gamma-hat, the sd of
    its year effects, and its residuals' sd, kurtosis and lag-1 autocorrelation. gamma-hat and
    the year-effect sd are base-model numbers beyond the residual moments the plan lists; they
    involve no P. A test spies on every `fit_model` call: on real rows only `base`, with P
    blinded.
  - sd_P = sd (ddof 1) of P_{t-1} over those rows; c_min = 0.01 / sd_P.
  - Synthetic layout: one synthetic company per real company, a row at each of its common fit
    company-years, the generator's mask observing each row's year and the two before it (the
    lags and sigma_{t-1}). Synthetic panels are winsorised as the real one is (I, S, R at their
    1st/99th percentiles over the rows, P = clipped R minus its yearly median, sigma from
    clipped R over consecutive observed years, then clipped), since the real statistics come
    from winsorised data.
  - Generator settings: p_ar, s_ar from the real autocorrelations; gamma and year_sd from the
    base fit. (rho, e_ar) on the grid rho 0, 0.05, ..., 0.95 x e_ar -0.3, -0.25, ..., 0.85,
    8 synthetic panels per point (the same seeds at every point), minimising
    (mean rho-hat - real)^2 + (mean residual lag-1 autocorrelation - real)^2; t_df on that grid
    from the residual kurtosis by the AR(1) inversion (`t_df_for`), then at the chosen point
    the t_df in {3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, 12, 15, 20, 30, 50, inf} whose mean synthetic
    residual kurtosis is nearest the real one; e_scale, p_scale and s_scale start at the real
    sds and are rescaled once by real over mean synthetic (winsorised) sd at the chosen point
    (clipping shrinks them). A check at the final settings (50 panels) records every matched
    statistic, real beside synthetic. A choice on a grid edge is flagged.
  - Worlds (seeds `SeedSequence([19003, block, *keys])`): power of test 1 at c = c_min, 500 per
    sp_corr, with the mean bias, relative bias and interval coverage of c-hat; false keeps in the
    base world, 200 per sp_corr, running the ladder as frozen (Darcy vs base, drag vs the last
    kept, viscosity on the last kept, `cv_keep`), with the size of test 1 and which model each
    term was tested against; recovery, 100 per sp_corr, of drag planted at c = 5 c_min and
    beta = 1 / (c sd_P) (beta |y| = 1 at a one-sd pull: the flow cut by 38%), and of viscosity
    with theta = 2 / (q90 - q10 of synthetic sigma_{t-1}) and c0 giving 5 c_min at the median
    sigma; the payout world, 200 per sp_corr, flows falling with P by c_min, with the share of
    negative c-hat, of c < 0 at 5%, and of test 1 passing.
  - Power is of test 1 alone (the plan's wording); test 2 (block permutation) is not part of
    the power figure.
  - `frozen_rules.json` is written once: the CLI refuses to replace it, and `--quick` or
    `--stand-in` runs must write elsewhere. It records the sha256 of facts.npz,
    submissions.zip and data_counts.json.
- Task 6 review fixes (2026-12-19, commit `e60404a`):
  - Replaced pooled `all_cv_fits_converged_share` with per-term `{term}_converged_worlds`,
    `{term}_all_cv_fits_converged_share`, `{term}_keep_rate_converged`, and
    `{term}_keep_mc_se_converged` in `false_keep_block`, plus `converged_worlds` and
    `estimates_converged` in `recovery_block`.
  - Wrapped each synthetic world loop across all four calibration blocks in `try/except`,
    recording `completed_worlds`, `failed_worlds`, and up to 5 `failed_examples` instead of
    aborting.
  - Added explicit `size_test1_count`, `size_test1`, `size_test1_mc_se`, `max_size_test1`, and
    `max_size_test1_at_sp_corr` on `false_keep_block`.
- SEC download & full calibration (2026-12-19, commits `90ef7e1`, `2c6afc3`):
  - Owner provided a contact address for gitignored `data/raw/sec/USER_AGENT` after SEC
    rejected `users.noreply.github.com` with HTTP 403.
  - `frozen_rules.json` (`checksum sha256:8fe0501c…`): `2,336` common fit rows, `602` companies,
    `c_min = 0.053479`, `power_at_c_min = 0.720 < 0.80` (`testable = False`), `0` failed worlds,
    `max_size_test1 = 0.055`, `viscosity` CV convergence `183–185/200`, `e_ar = -0.3` and
    `t_df = 3.0` on lower grid edges.

### Tasks 7–8 (real fit, single-shot holdout, write-up, 2026-12-19)
- Task 7 code (`c0d65db`) and real fit `results/companies/fit.json` (`cca5c64`): `2,336` fit
  rows (`last_fy = 2022`), `last_kept = base`, Test 1 fails (`c = 0.03833`, `p = 0.2735`),
  Test 2 passes (`p_greater = 0.000999`), `corr(P, S) = 0.8418`, `VIF(P) = 3.62`.
- Task 8 code (`c2889c7`) tested on synthetic panels (`155` fast tests passing), then real
  single-shot holdout executed **once** on owner confirmation (`62d8644`, `22.5 s`,
  `holdout_attempts.jsonl` has 2 lines: `attempt` before load, `complete` after write).
  Primary verdict: `not testable`; `verdict_if_testable`: `fails test 1, 3, 4` (`best A = drag`,
  `best B = base`, `best C = cf`).
- Note on `test4`: in zero-refit holdout scoring, `cf_plus_darcy_c_test.estimate > 0` checks the
  fitted `cf_plus_darcy` slope from `fit.json` alongside clustered DM on Sets A and B (both
  failed DM regardless: `p = 0.8445` and `0.9929`).

### Audit after the holdout (2026-12-21)
- `experiments/companies/audit.py` writes `results/companies/audit.json`. Post hoc, holdout lock on,
  no change to the frozen rules, the fit or the verdict.
- Power: the synthetic residuals have kurtosis `4.55` against `29.34` in the real data, and the real
  SE of `c` is `2.1` to `3.4` times the synthetic spread. Power at `c_min` with the real SE is about
  `0.20`, not `0.720`.
- Leverage pair: this question was left open for the owner before the freeze (see Tasks 3 and 6). The
  run used the strict reading and no separate ruling is recorded here. It cost `16,575` of `18,911`
  otherwise usable rows.
- `identity_ok_only` dropped unchecked rows as well as failing ones, and `industry_demeaned_P` had no
  industry medians for 2023-2025. Both are corrected in the text of the report; the stored fit and
  holdout files are left as they ran.
- Ruling R11 (the outcome's own lag as persistence for `J` and `dK`) was not applied: the run kept
  `I_{t-1}`, as spec 5.3 ("the same models") allows. Now stated in the report.
- Not done from ruling R16: the fast test that shuffling P histories leaves the calibration
  unchanged (checked once by hand in the Task 6 review), one shared `sd_P` function, and the reason
  beside a null `t_df`.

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

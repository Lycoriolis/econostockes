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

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
- Stock (instant) tags such as `Assets` use the instant whose date equals the end of a
  qualifying annual duration (any flow tag in `TAGS`) of the same company; with no such
  duration ending on that date, the instant is not used.
- The continuing-operations tags, which the spec does not spell out, are
  `NetCashProvidedByUsedIn{Investing,Operating,Financing}ActivitiesContinuingOperations`.
  They fill `cfi`/`cfo`/`cff` per fiscal year only when the total tag is missing
  (`continuing_fallback`), and are also kept on their own as `cfi_cont`/`cfo_cont`/`cff_cont`.
- A 10-K carrying a period beats any 10-K/A for it, even a 10-K/A filed earlier (for example a
  later 10-K's comparative column). Ties on the filing date go to the smaller accession number.
- Fiscal-year collision: the period ending later wins; with equal ends (two starts), the
  first-reported one. Each collision is counted per row in `FactTable.collisions`.
- Only forms `10-K` and `10-K/A` count (`10-KT` transition reports and others are dropped).
- Known edge of the 10-K-first rule: a fit-year value that only a 10-K/A carried can be replaced
  by a later 10-K's comparative, which may be filed in 2023 or after. This departs from "no
  holdout-era filing changes fit data" (spec 4.2) in that narrow case; open for the owner.

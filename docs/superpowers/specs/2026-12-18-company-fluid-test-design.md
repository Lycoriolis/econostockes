# Stage 19: does capital flow toward the depression? A company-level fluid test

Status: approved by the owner 2026-12-18 ("Approve it"), after a builder check the same day.
Every choice marked *(Claude's call)* was delegated or not yet discussed; the owner can
overturn any of them.

## 1. Intent and why

The owner's hypothesis, in their words: "modeling companies with navier stockes to simulate the
economy was very promising" (2026-12-18), and earlier (2026-12-13): "depression in one node (maybe
equivalent to a well doing company), the capital tends to flow to that point, and actually scale
up this reasoning".

Stage 18 tested a stand-in: eight Z.1 sectors as nodes. All companies sat in one node, so capital
moving from weak to strong companies cancelled inside it. Stage 18 therefore says little about
the hypothesis as the owner holds it. This stage tests its core mechanism where it lives: in
individual companies.

The project exists to test the owner's model and write it up for a blog post. Results are
reported against rules fixed in advance, whatever they are.

## 2. Goals, non-goals, anti-goals

Goals
- Measure, company by company, whether capital flows into companies whose return on capital is
  above the economy's typical return (the depression), beyond what each company's own cash
  explains, and how strongly.
- Add fluid terms one at a time (Darcy, nonlinear drag, viscosity from uncertainty) and keep each
  only if it earns its place on data it was not fitted to.
- Compare with the standard non-fluid explanations, on a fresh holdout nothing in this project
  has touched.

Non-goals (this stage)
- The company-level simulator of the whole economy. It is the next stage, designed once this one
  reports, on whatever law this stage measures.
- Banks, insurers and other financial companies as nodes (4.4).
- Market prices or Tobin's q (no WRDS/Compustat/CRSP access, owner 2026-12-18).

Anti-goals (any of these makes the stage a failure even if it "works")
- Tuning anything, or changing a rule, after seeing a result on the holdout.
- Calling a result "fluid" when a known non-fluid mechanism explains it as well (5.3, 5.4).
- Looking at relations between variables before the rules are frozen (7.1).
- Scraping market data against a site's terms.

## 3. Constraints

- Data: free SEC XBRL data only.
- SEC fair access: at most 10 requests per second; a declared User-Agent with a contact address,
  which is the owner's to give (never filled in from their private details without approval).
- New simulation code (the synthetic-panel generator, 6.1) in Rust (`rust/fluidnet`), per the
  owner's rule; data handling and statistics in Python (numpy/scipy only, as in Stage 18).
- Hot 4-core laptop: heavy jobs alone, in the background. Plain commit messages, no trailer.

## 4. Data

### 4.1 Source
- `companyfacts.zip` (SEC bulk, recompiled nightly): every us-gaap/dei XBRL fact of every filer.
  One download to `data/raw/sec/` (gitignored), date and sha256 recorded.
- `submissions.zip` (SEC bulk): filer SIC code and filing history. It gives only the current SIC,
  applied to every year; this is a disclosed limitation.

### 4.2 Which value counts *(Claude's call)*
companyfacts repeats a fact across filings (later comparatives, restatements, reclassified
discontinued operations), and its `fy`/`fp` fields describe the filing, not the fact.
- A fact's period is taken from its own start and end dates. Annual = duration 335–395 days.
- **As first reported**: for each company, tag and period, the value from the earliest-filed
  10-K (or 10-K/A only if no 10-K carries it). Later filings never rewrite earlier years, so no
  holdout-era filing changes fit data.
- Fiscal year label: the calendar year of the period end, except ends in January–May, which
  belong to the previous year (the Compustat convention).

Controller rulings after approval (2026-12-18): R6, between a 10-K and a 10-K/A carrying the
same tag and period, the earliest filed wins, and the 10-K is preferred only on equal filing
dates. R7, each company and fiscal-year label gets one annual period, the one first filed
earliest (the later-ending one only when both first appear on the same filing date), and every
variable of that year takes its value from that period only. Both keep later filings from
rewriting earlier years; see `docs/results/19-company-fluid-decisions.md`.

### 4.3 Variables (annual, US dollars; a missing value stays missing, never imputed)
For company i and fiscal year t. "Total" cash-flow tags include discontinued operations; the
continuing-operations tags are used only when no total is reported, and such rows are flagged.
- Capital K_i,t = `Assets` at fiscal year end.
- **Capital inflow (primary) I_i,t** = −`NetCashProvidedByUsedInInvestingActivities` / K_i,t−1:
  everything the company puts into its capital in year t, from any source. *(Claude's call, see
  5.3 for why this and not outside money is primary.)*
- Own source S_i,t = `NetCashProvidedByUsedInOperatingActivities` / K_i,t−1: the company's spring.
- Outside money J_i,t = `NetCashProvidedByUsedInFinancingActivities` / K_i,t−1 (secondary).
- Identity, checked and reported, never used to drop rows: S + J − I + FX = ΔCash / K_t−1, with
  FX = `EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents`
  (pre-2018: `EffectOfExchangeRateOnCashAndCashEquivalents`) and ΔCash =
  `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect`
  (pre-2018: `CashAndCashEquivalentsPeriodIncreaseDecrease`). Failure counts by year and industry
  are reported, and the primary verdict is rerun without failing rows as a sensitivity check.
- Return on capital R_i,t = operating income / K_i,t−1. Operating income = `OperatingIncomeLoss`;
  fallback `Revenues` − `CostsAndExpenses`; else missing, with missing counts by industry reported.
- **Pull** P_i,t = R_i,t − median of R_·,t over fit companies in year t (4.5). High pull = the
  depression of the owner's picture: capital should flow in. (Stage 18 called a low potential the
  depression; the sign convention here is reversed and the write-up says so.)
- Controls for the rivals: log K; leverage = (`LongTermDebtNoncurrent` + `DebtCurrent`) / K,
  fallback (`LongTermDebt` + `ShortTermBorrowings`) / K; cash =
  `CashAndCashEquivalentsAtCarryingValue` / K; sales growth from revenue, tags in order
  `Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`,
  `RevenueFromContractWithCustomerIncludingAssessedTax`, `SalesRevenueNet` (pre-2018),
  `SalesRevenueGoodsNet`.

### 4.4 Sample
- Exclude financial companies (SIC 6000–6999) and utilities (SIC 4900–4949): their financing and
  investing flows are their business. Banks and investors are the pipes and the pool, not nodes.
- K_i,t−1 ≥ $10 million. No survival requirement: a company-year enters whenever the lags a
  model needs exist (4.6).
- XBRL phased in by filer size; smaller companies first filed for periods ending after
  15 June 2011. **First target year: 2012** *(Claude's call)*.

### 4.5 Winsorising and the median *(Claude's call)*
- Every ratio, target and predictor alike, is winsorised at the 1st and 99th percentile pooled
  over fit companies and fit years, cut points frozen, and the same cut points applied to all
  rows including holdout.
- The yearly median in P is taken over fit companies only, in every year including holdout
  years (R_t−1 is known before the target year, so this uses no target information).

### 4.6 One common sample *(Claude's call)*
Every model is fitted and scored on the same rows: company-years where every predictor of every
model in 5.2–5.4 exists. Its size and its make-up (by year, industry and size) against the full
sample are reported. Uncertainty σ_i,t−1 (rung 3) uses R over the company's previous years,
at least 2 and at most 3, to keep small companies in.

## 5. The model and its rivals

All predictors are dated t−1 or earlier. Every model is fitted by OLS on the winsorised data;
every out-of-sample comparison is on squared error of the winsorised target (the loss OLS
minimises), with mean absolute error reported beside it. *(Claude's call.)*

### 5.1 The pool
All companies connect through one investor pool. A flux between company i and the pool is
c (φ_i − φ_pool). The pool's level and its net flow in year t are absorbed by a year effect a_t,
so the model explains how capital is divided among companies, not how much there is. Holdout
years use the fit-years mean of a_t.

### 5.2 Persistence is a shared nuisance, not a fluid term
Company flows persist (multi-year investment programmes). Partial adjustment fits that exactly as
fluid inertia would, so the data cannot tell them apart. Every model below therefore includes
ρ I_i,t−1, and no fluid claim is made from ρ. *(Claude's call, after the builder check.)*

### 5.3 The fluid terms
- Base (no fluid): I_i,t = a_t + ρ I_i,t−1 + γ S_i,t−1 + e.
- Darcy: base + c P_i,t−1. The hypothesis predicts c > 0. The sign is free in the fit.
- Nonlinear drag (Forchheimer): base + g(c P_i,t−1), where x = g(y) solves x + β|x|x = y,
  β ≥ 0 (constrained), a_t outside g.
- Viscosity from heat: c_i,t = c0 exp(−θ σ_i,t−1) with σ the standard deviation of R over the
  company's previous 2–3 years. The hypothesis' reading: uncertainty thickens the fluid, θ > 0.
- Each term is tested against the last kept model. It is kept if it lowers the 10-fold
  cross-validated squared error on fit companies (folds by company, fixed seed) by more than one
  standard error of the paired fold differences. This is a new keep rule, borrowed in spirit from
  Stage 18's penalty rule, and is disclosed as such.

**Why capital inflow I, with the company's own cash S in the base model.** Outside money J falls
with profit for accounting reasons: profitable companies pay dividends and buy back shares out of
profit, and need to raise less (the "pecking order"). A test on J would mostly measure payout
policy. The hypothesis is about capital going into well-doing companies. I is all capital going
in, and S in the base model removes the part a company funds from its own cash. So c asks the
owner's question: **does a company's return attract capital beyond the cash it generates
itself?** J is reported as a secondary outcome with the same models.

### 5.4 Rivals
- Base model alone (persistence plus own cash flow: the standard "firms invest what they earn").
- Corporate-finance regression: base + log K + leverage + cash + sales growth.
- Fluid added to the rival: the corporate-finance regression + c P_i,t−1.
- Known confound, disclosed: operating income and operating cash flow overlap heavily, so
  given S, P's extra information is mostly depreciation and accruals. Their correlation and the
  variance-inflation factor of P are reported.

## 6. Calibration before the real data

### 6.1 Synthetic panels
A generator in `rust/fluidnet` makes panels of the common sample's shape (companies per year,
missingness), with P's persistence, the residuals' within-company autocorrelation and their
heavy tails matched to the fit sample (allowed by 7.1), from: the base model; each fluid term
with planted values; and a payout world where flows fall with P.

### 6.2 What it measures and how it is used
- **Smallest effect of interest** *(Claude's call)*: c_min = the c at which a one-standard-
  deviation rise in P raises I by 1% of capital a year.
- Power of test 1 at c_min; false-keep rate of each fluid term under the base world; recovery of
  planted terms.
- Power decides the vocabulary in 7.3. Everything here is frozen with the rules.

## 7. Test design (frozen before any fit)

### 7.1 What may be looked at before freezing
Counts (companies per year, missingness per tag, identity failures), winsorising cut points, and
each variable's own distribution and autocorrelation, including the base model's residual
autocorrelation. Nothing involving P together with a flow is computed before freezing.

### 7.2 Holdout (single shot, as in Stage 18)
- Held-out companies: 20% of companies, chosen by sha256 of the CIK with a fixed salt string.
- Holdout years: fiscal years 2023 to the latest complete year.
- Fit sample: the other 80% of companies, fiscal years 2012–2022.
- **Holdout set A**: held-out companies, 2012–2022. **Holdout set B**: fit companies, 2023 on.
  **Set C**: held-out companies, 2023 on, reported, no verdict.
- The loader refuses holdout rows unless `allow_holdout=True`; one run; frozen-rule checksums
  verified before and after, as in Stage 18.

### 7.3 Pre-registered verdict on the core mechanism
1. c > 0 in the Darcy model on the fit sample, two-way clustered (company, year) with the
   small-cluster correction (t with G − 1 degrees of freedom, G = number of years).
2. Block permutation: whole company histories of P reassigned across companies (1000 draws,
   fixed seed), keeping each company's persistence; one-sided p < 0.05.
3. The Darcy model beats the base model on both holdout sets A and B.
4. The fluid-added rival beats the corporate-finance regression on both A and B, with c > 0
   there too.
Tests 3 and 4 use Diebold–Mariano on squared errors, company-clustered, one-sided at 5%.

Verdict words (Stage 18's vocabulary):
- **present**: tests 1–4 all pass.
- **reversed**: tests 1 and 2 pass with c < 0, and test 3 passes: capital flows away from the
  depression.
- **absent**: the 95% interval for c lies below c_min, with power ≥ 0.8 at c_min.
- **fails test N**: none of the above; every failed test is named.
- **not testable**: power < 0.8 at c_min.

Fluid terms beyond Darcy are reported as kept or not (5.3), with holdout error beside. The best
overall model is the lowest holdout error among all models, on A and on B.

### 7.4 Pre-registered sensitivity checks, reported, no verdict
- Without companies with R < 0 (loss-makers raising money on growth hopes, which book return
  cannot see).
- P demeaned by industry (2-digit SIC) instead of the whole economy.
- Without rows failing the cash identity.
- Outside money J as the outcome; total capital growth ΔK / K_t−1 as the outcome.
- c by industry and by size quintile; the drain (low-pull companies paying out).

## 8. Outputs
- Code: `src/econostockes/companies/` (SEC loader with holdout lock, panel, models, verdicts),
  `experiments/companies/` (thin CLIs), `tests/companies/`, the generator in `rust/fluidnet`.
- Results: `results/companies/`, committed with `git add -f`.
- Write-up: `docs/results/19-company-fluid.md`, every number traced to the JSON, with a decisions
  file beside it from the start.

## 9. Decisions and their status

| Decision | Who | Status |
|---|---|---|
| Nodes are companies | owner, 2026-12-18 | decided |
| What capital, from whom; one investor pool | delegated to Claude by the owner, 2026-12-18 | Claude's call, revised after the builder check: capital inflow I primary, own cash S in every model, outside money J secondary |
| Free SEC data, book returns, no market prices | owner (no WRDS), 2026-12-18 | decided |
| Focused test first, simulator next | owner, 2026-12-18 ("proceed") | decided |
| Every choice marked *(Claude's call)* | Claude | proposal, for owner review |

## 10. Open items for the owner
- The User-Agent contact string for SEC downloads.
- Which branch this stage lives on: a new branch from `main`, or from `fluid-role-discovery`
  (it reuses the holdout-lock pattern and `rust/fluidnet`, which are not on `main` yet).

# Next Empirical Study: Corporate Clocks vs. High-Power External Financing (revised plan, 2026-12-24)

Status: **revised draft after scientific review, waiting for the owner.** Nothing has been run.
Revises the 2026-12-23 draft (`how-long-chances-last`) to resolve four methodological flaws caught before any data was opened:

1. **Mechanical denominator endogeneity in ROA:** measuring a chance via `ROA = OI / Assets` while measuring money's arrival via `Assets` mechanically shrinks ROA whenever capital arrives, shortening the measured chance's clock even when the opportunity is still open.
2. **Post-treatment selection on non-borrowers:** restricting money's clock to firms that chose not to borrow over 3 years selects cash-rich, unconstrained firms rather than measuring waiting time for credit-constrained firms.
3. **False precision from an uncalibrated PDE tipping point:** the simulator's `1–2` clock-ratio range depends on arbitrary uncalibrated parameters (`hype`, `burn`, `E`, `enough`, `drag`, and the `money + credit` fuel rule). Treating `1–2` as an empirical pass/fail threshold tests a toy-parameter choice rather than an economic law.
4. **Quarterly XBRL cumulative-flow hazards & industry confounding:** SEC quarterly flow tags mix standalone quarters with year-to-date (YTD) totals (`6M`, `9M`) and often omit standalone `Q4`; cross-industry comparisons of borrowers vs. non-borrowers are heavily confounded by asset tangibility, collateral, and capital intensity.

---

## Two Clean Empirical Tracks (Owner's Choice)

Rather than forcing a descriptive clock measurement to carry a causal pass/fail test against an uncalibrated PDE, this plan separates the two questions cleanly:

| Track | Question | Epistemic Status | Main Advantage | Main Limit |
|---|---|---|---|---|
| **Track 1 — Descriptive Clocks (revised)** | How long do firm-level operating-profit / demand shocks last compared with corporate capital-adjustment lags? | **Descriptive measurement** (no PDE pass/fail cutoff) | Directly answers the question the blog ends on, using denominator-free shock definitions | Observational; cannot isolate the causal effect of credit speed without an exogenous lending shock |
| **Track 2 — Stage 19b High-Power External Financing Test *(recommended)*** | On the full 3,330-firm SEC panel (without the destructive debt-pair filter), does excess book return pull **external financing** (`net debt + net equity issuance`)? | **Pre-registered hypothesis test** (holdout still untouched on the larger sample) | Fixes both Stage 19 blockers at once: restores power (`18,911` rows vs. `2,336`) and breaks the `corr(P, S) = 0.84` collinearity by separating external funding from internal cash flow | Still uses book returns rather than Tobin's $q$ / market prices |

Both tracks keep the Stage 19 holdout lock (`2023+` and held-out companies) strictly closed until rules are frozen.

---

## Track 1: Revised "How Long Do Real Chances Last?" (Descriptive)

### Why the PDE ratio `1–2` is background motivation, not a falsification bar

In `rust/capitalfluid` (`chances_tested.json`), credit improves output at window `1` (clock ratio `0.65`) and `1.5` (`0.97`), and hurts at `3` (`1.95`). Those numbers come from uncalibrated physics parameters (halving `hype` removes fires at credit `1` entirely, shifting the tipping ratio upward). Track 1 therefore reports **measured empirical half-lives and their ratio with uncertainty across industries**, not a binary pass/fail against `[1, 2]`.

### What is already known (literature baseline)

| Clock | Measured | Value | Source |
|---|---|---|---|
| Chance | Persistence of abnormal profitability across US firms | ~38% mean-reversion/year → ~1.5 yr half-life | [1], abstract |
| Money / Build | Planning a commercial building, US | 17 months (mean) | [2], abstract |
| Money / Build | Planning + building a factory, US (old survey) | 7 + 15 = 22 months | [2], citing Mayer (1960) |
| Money / Build | Announcing to finishing a project, India | 2.5 years (median) | [3] |
| Money / Start | EIN application to first payroll, US (within 8 qtrs) | ~2 quarters (mean, 2012–2019) | [4] |

Two quasi-experimental studies show credit speed is not one-directional: faster loan processing in China reduced cash holdings and cash-flow sensitivity of investment [5], whereas bank credit tightening in India accelerated completion of near-finished projects while cutting new starts [3].

### Revised shock definitions (removing the mechanical `Assets` denominator bias)

| Definition | Chance opens when... | Chance's clock (half-life of...) | Why it avoids ROA denominator bias |
|---|---|---|---|
| **A-fixed** *(primary)* | Trailing-4-quarter operating income scaled by **pre-chance** assets `OI_{t} / K_{t-1}` exceeds industry median by `≥ 1 SD` for 2 consecutive quarters after 4 normal quarters | Excess `OI_{t+h} / K_{t-1}` (**denominator frozen at `t-1`**) relative to the matched control group's `OI_{t+h} / K_{t-1}` | New capital arriving during `t..t+h` changes `K_{t+h}` without touching the frozen denominator `K_{t-1}` |
| **B-demand** *(companion)* | Trailing-4-quarter revenue growth beats industry median by `≥ 1 SD` for 2 consecutive quarters **with operating margin not falling** | Excess quarterly revenue growth above matched industry peers | Uses revenue and margin only; completely independent of `Assets` |

### Revised measurement of "money's clock" (removing post-treatment borrower selection)

Instead of conditioning on post-chance non-borrowing (a post-treatment choice that selects cash-rich firms):

1. **Unconditional capital-adjustment clock:** For all firms with an opening chance (matched to same-industry, same-size-decile peers without a chance), trace cumulative excess net investment `(K_{t+h} - K_{t-1}) / K_{t-1}` (and cumulative capex + acquisitions scaled by `K_{t-1}`) over `h = 1..12` quarters. Define `money's clock` as the quarter when half of the 12-quarter excess capital response has arrived.
2. **Pre-chance financial-slack split (pre-treatment only):** Stratify firms by **pre-chance** cash-to-assets and leverage terciles measured at `t-1` (strictly before the chance opens). Compare capital-adjustment half-lives of low-slack vs. high-slack firms, controlling for 2-digit SIC, pre-chance `log(K)`, and asset tangibility (`PP&E / Assets`). Report these as observational associations, never as causal proof.

### Mandatory Quarterly SEC XBRL Integrity Protocol (before any analysis)

Quarterly SEC `companyfacts.zip` flow items cannot be read raw:
1. **Duration filtering:** Keep only flow observations with period duration `90 ± 15` days for standalone quarters, plus `180 ± 15`, `270 ± 15`, and `365 ± 20` days for YTD/annual frames.
2. **Explicit YTD-to-standalone differencing:** Reconstruct standalone `Q2 = 6M - Q1`, `Q3 = 9M - 6M`, and `Q4 = FY - 9M` whenever standalone quarterly tags are absent, matching on identical `cik`, `fy`, and `end` dates.
3. **Annual reconciliation gate:** For every company-year kept, verify `|Q1 + Q2 + Q3 + Q4 - FY| / max(|FY|, 0.01 * K) < 0.005` on operating income, revenue, and capex. Drop or flag non-reconciling firm-years; record drop rates explicitly in `data_counts_quarterly.json`.
4. **As-first-reported timestamps:** Keep earliest qualifying 10-Q/10-K filing (`filed` date) to preserve holdout discipline; keep `2023+` and Stage 19 held-out companies locked (`allow_holdout=False`).

### Steps for Track 1

1. **Extract and validate the quarterly panel (`2012–2022`, fit companies only)** using the XBRL integrity protocol above; commit `data_counts_quarterly.json` with reconciliation pass rates.
2. **Synthetic recovery test:** Simulate panels with known opportunity and adjustment half-lives (including realistic gestation lags and heavy-tailed noise matching the validated quarterly variance/kurtosis). Require both half-life estimators to recover truth within `±20%` with zero mechanical coupling between `K_{t+h}` and the chance half-life. Freeze all rules before reading cross-variable outcomes.
3. **Estimate clocks under A-fixed and B-demand** overall and by 2-digit SIC (industries with `≥ 50` chance episodes), with company-block bootstrap 95% confidence intervals.
4. **Descriptive cross-industry & pre-chance slack breakdown** controlling for asset tangibility (`PP&E / Assets`), capital intensity, and firm size. Report plainly that this is descriptive and cannot prove credit causality.
5. **Write up results** regardless of where the empirical ratio lands.

---

## Track 2 *(Recommended)*: Stage 19b High-Power External Financing Test

Stage 19's post-hoc audit (`results/companies/audit.json`) revealed why the original test had only `~20%` power:
- Requiring both short-term debt tags for `leverage_prev` threw away **87% of usable rows** (`18,911` rows / `3,330` firms → `2,336` rows / `602` large firms).
- Regressing total investment `I` on lagged excess return `P` while controlling for operating cash flow `S` pitted two nearly identical accounting flows against each other (`corr(P, S) = 0.842`, `VIF = 3.62`).
- Synthetic calibration used much lighter tails (`kurtosis = 4.55`) than real data (`29.34`), understating SE by `2.1–3.4×`.

Stage 19b fixes all three before touching the `3,330`-firm sample (which has never had a model fitted on it, per `results/companies/audit.json` and `docs/results/19-company-fluid.md` §6):

1. **Primary outcome = external financing inflow** `E_{i,t} = (NetDebtIssuance_{i,t} + NetEquityIssuance_{i,t}) / K_{i,t-1}` (with total investment `I_{i,t}` as secondary companion), directly testing whether high book return *attracts outside capital* instead of fighting `OCF` collinearity.
2. **Expanded sample (`~18,900` fit rows, `~3,330` companies):** Drop the broken short-term-debt-pair requirement (use `total_liabilities / K` or `long_term_debt / K` with a missing-indicator if leverage is included in the corporate-finance rival `cf`).
3. **Heavy-tailed / block-residual calibration before freezing:** Match real residual kurtosis (`~29`) and year-cluster correlation via empirical block-residual bootstrap (or student-`t` with matched scale/df) and verify synthetic two-way clustered SE matches the blinded-`P` real residual SE within `±15%` *before* freezing rules. Proceed to holdout only if calibrated power at `c_min` is `≥ 0.80` under realistic SE.
4. **Same strict single-shot zero-refit holdout** on locked companies (Set A), `2023–2025` (Set B), and both (Set C).

---

## Limits Both Tracks Must State Plainly

- **Missed chances are invisible** in financial statements: Track 1 only sees opportunities that generated measurable operating income or revenue, biasing measured chance half-lives upward.
- **Public US corporations only:** Listed firms have cheaper capital-market access than private startups, so their adjustment clocks are lower bounds for the whole economy.
- **Book returns omit market expectations:** Neither track observes Tobin's $q$ or equity prices.
- **Causal credit identification requires an exogenous shock** (e.g., bank-branch deregulation or processing-speed reforms as in [5]), which SEC filings alone do not supply.

## Sources

1. Fama, French, [Forecasting Profitability and Earnings](https://ideas.repec.org/a/ucp/jnlbus/v73y2000i2p161-75.html) (abstract)
2. Millar, Oliner, Sichel, [Time-to-Plan Lags for Commercial Construction Projects](https://www.federalreserve.gov/pubs/feds/2012/201234/201234pap.pdf) (abstract and introduction)
3. Fernandes, Rigato, [K Wasn't Built in a Day](https://www.imf.org/en/publications/wp/issues/2025/04/11/k-wasnt-built-in-a-day-566136) (first third and summary)
4. US Census Bureau, Business Formation Statistics, [average time from application to first payroll, within 8 quarters](https://fred.stlouisfed.org/series/BFDUR8QTOTALNSAUS)
5. Pursiainen, Sun, Wang, Yang, [The Implications of Faster Lending](https://ideas.repec.org/p/chf/rpseri/rp2517.html) (abstract)

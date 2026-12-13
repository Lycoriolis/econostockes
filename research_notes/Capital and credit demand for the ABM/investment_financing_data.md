# Business investment, capital and its financing: empirical values for calibrating econostockes

Scope: values to calibrate productive capital and investment credit in a monthly, closed ABM with about 100–300 small firms, one good, and lending banks. Each item is tagged **[EVIDENCE]** (sourced), **[DERIVED]** (my arithmetic on sourced numbers) or **[MODEL CHOICE]** (a suggestion, not a fact). Monthly conversion of annual rates is δ_m = 1 − (1 − δ_a)^(1/12).

## Capital ratios, investment share and depreciation

### Takeaway
US private fixed capital is about 2.4× GDP at current cost (structures and housing included). Fixed investment is about 21–23% of GDP. BEA geometric depreciation is about 10–19%/yr for typical machinery and vehicles (about 0.9–1.8%/month) and about 2–3%/yr for business buildings (about 0.2–0.27%/month). Service lives are 9–16 years for machinery and 31–40 years for buildings.

### Cited Findings
- [EVIDENCE] US current-cost net stock of private fixed assets: $70.28 trillion at end-2024 ($68.01T in 2023). This includes residential and nonresidential, equipment, structures and intellectual property — [FRED / BEA K1PTOTL1ES000](https://fred.stlouisfed.org/series/K1PTOTL1ES000)
- [DERIVED] Dividing by 2024 US nominal GDP of about $29.2T gives K/Y ≈ 2.4 (annual). The GDP figure is BEA's published 2024 value from my own knowledge and was not fetched this session. The capital stock includes housing, so the business-only (nonresidential) K/Y is lower, roughly half of this. I did not fetch the BEA nonresidential split; see Gaps.
- [EVIDENCE] PWT 11.0 carries a US capital stock series at constant national prices (millions of 2021 USD) that can be paired with real GDP to compute K/Y. A replication note builds K/Y by perpetual inventory with 6% depreciation. The values were not shown in what I retrieved — [FRED PWT capital stock / GDP graph](https://fred.stlouisfed.org/graph/?g=DhPF); [Backus, PWT K/Y ratios note](https://pages.stern.nyu.edu/~dbackus/BCH/inputs/pwt_ky_ratios.pdf)
- [EVIDENCE] US gross fixed capital formation was 21.57% of GDP in 2024 (World Bank) — [Trading Economics / World Bank](https://tradingeconomics.com/united-states/gross-fixed-capital-formation-percent-of-gdp-wb-data.html)
- [EVIDENCE] Euro-area GFCF reached a record 22.70% of GDP in Q4 2022 (Eurostat) — [Trading Economics / Eurostat](https://tradingeconomics.com/euro-area/gross-fixed-capital-formation-investments-eurostat-data.html)
- [EVIDENCE] US ICT investment rose from 3.1% to 4.0% of GDP between 2010 and 2024. Germany stayed around 1.5% — [OECD blog 2026](https://www.oecd.org/en/blogs/2026/09/a-digital-divide-in-investment-an-uneven-shift-towards-digital-capital.html)
- [EVIDENCE] BEA Table C, annual geometric depreciation rate and service life (Fixed Assets 1925–97 methodology) — [BEA Fixed Assets and Consumer Durable Goods 1925–97](https://www.bea.gov/sites/default/files/methodologies/Fixed-Assets-1925-97.pdf):

  | Asset | δ annual | Service life (yrs) | δ monthly [DERIVED] |
  |---|---|---|---|
  | General industrial incl. materials handling | 0.1072 | 16 | 0.0094 |
  | Metalworking machines | 0.1225 | 16 | 0.0108 |
  | Special industrial machinery n.e.c. | 0.1031 | 16 | 0.0090 |
  | Construction machinery (ex. tractors) | 0.1550 | 10 | 0.0139 |
  | Service industry machinery, wholesale/retail trade | 0.1650 | 10 | 0.0149 |
  | Trucks, buses, trailers (other industries) | 0.1917 | 9 | 0.0176 |
  | Other furniture | 0.1179 | 14 | 0.0104 |
  | Office, computing and accounting machinery (1978+) | 0.3119 | 7 | 0.0307 |
  | Prepackaged software | 0.55 | 3 | 0.0644 |
  | Custom / own-account software | 0.33 | 5 | 0.0328 |
  | Industrial buildings | 0.0314 | 31 | 0.0027 |
  | Office buildings | 0.0247 | 36 | 0.0021 |
  | Commercial warehouses | 0.0222 | 40 | 0.0019 |
  | Other commercial buildings | 0.0262 | 34 | 0.0022 |

- [EVIDENCE] BEA computes δ = R/T, where R is the declining-balance rate and T the service life. Hulten–Wykoff average R is 1.65 for equipment and 0.91 for private nonresidential structures, and is used where no asset-specific data exist (same BEA source). Example: 1.65/16 = 0.103.
- [EVIDENCE] BEA and BLS rates rest mainly on Hulten and Wykoff's early-1980s used-asset price studies. Newer work (Bokhari & Geltner 2019) finds faster depreciation for structures — [BLS MLR 2022, alternative depreciation rates](https://www.bls.gov/opub/mlr/2022/article/alternative-capital-asset-depreciation-rates-for-us-capital-and-total-factor-productivity-measures.htm)

### Inferences
- [MODEL CHOICE] A one-good ABM whose firm capital is "machines" should use δ_a ≈ 0.10–0.15 (δ_m ≈ 0.009–0.013), with an implied mean life of about 7–10 years under geometric decay (1/δ). A blended equipment-plus-structures rate of about 6–8%/yr (δ_m ≈ 0.005–0.007) matches the 6% PWT-style convention.
- [DERIVED] Steady state: I/K = δ + g. With δ = 0.10 and g ≈ 0.02, I/K ≈ 0.12/yr. With K/Y = 2 this gives I/Y ≈ 0.24, close to the observed 21–23%. Matching I/Y ≈ 0.2 with δ ≈ 0.1 needs K/Y ≈ 1.7–2 (annual output), which is about 20–24× monthly output.
- [MODEL CHOICE] Capital-labour ratio: K/L = (K/Y)·(Y/L). With K/Y ≈ 2 and annual output per worker as the unit, each worker needs about 2 years of their own output in capital, or about 24 months of monthly output per worker.

### Gaps
- BEA nonresidential versus residential split of the $70T stock, and the corresponding business K/Y: not fetched (BEA Fixed Assets Table 1.1 / 4.1).
- K/Y and K/L specifically for small firms: no source found. Small firms are typically less capital-intensive, but I have no number.
- Direct capital-per-worker figures in dollars (e.g., BLS capital-labour ratio): not retrieved.
- Euro-area 2023/2024 GFCF/GDP values: not retrieved, only the 2022 peak.

## How investment is financed (internal vs bank vs equity; SME loan terms)

### Takeaway
Retained earnings fund most investment in the US, UK and Germany, with debt (mostly bank) second and net new equity small or negative. SMEs mostly do not apply for bank loans in a given quarter: 13% of euro-area SMEs applied, and over half of non-applicants cite sufficient internal funds. Financing is used about equally for fixed investment and working capital. I found no hard loan-level numbers on SME investment-loan maturity, LTV or spreads.

### Cited Findings
- [EVIDENCE] Corbett & Jenkinson (1997), net sources of finance for physical investment, 1970–89/94. Germany, the UK and the US are "internally financed with small or negative contributions from market sources". Japan relied more on banks and markets, but banks' share there fell steadily. There is little evidence that Germany is "bank-financed" or the UK/US "market-financed" — [Oxford Economics page](https://www.economics.ox.ac.uk/node/1471511); [CEPR DP 948](https://econpapers.repec.org/RePEc:cpr:ceprdp:948)
- [EVIDENCE] Survey-level summary: retained earnings are the main source of new investment and debt the next most important. Caveat (Hackethal & Schmidt): net flows show changes in the importance of sources, not their gross importance — [core.ac.uk review](https://core.ac.uk/download/14503634.pdf)
- [EVIDENCE] Fama & French (2002, RFS 15(1)): more profitable firms are less levered, which supports the pecking order. Short-term variation in investment and earnings is mostly absorbed by debt — [RePEc](https://econpapers.repec.org/RePEc:oup:rfinst:v:15:y:2002:i:1:p:1-33)
- [EVIDENCE] ECB SAFE round 32 (Sep–Oct 2024, reference Q3 2024, euro area) — [ECB SAFE Nov 2024](https://www.ecb.europa.eu//stats/ecb_surveys/safe/html/ecb.safe202411~451cceb0f4.en.html):
  - 17% of firms applied for a bank loan in the quarter: 13% of SMEs and 25% of large firms.
  - The most-cited reason for not applying is sufficient internal funds (54% of firms; more large firms than SMEs).
  - 3% of firms were discouraged borrowers (3 months) and 5% over 6 months. Obstacles to getting a bank loan affected 6% of SMEs.
  - A net 14% of firms reported tighter collateral requirements.
- [EVIDENCE] ECB SAFE April 2025: the most common use of financing is fixed investment (46% of firms), followed by inventories and working capital (39%). Large firms increasingly use external finance for fixed investment, while the SME pattern is roughly unchanged — [ECB SAFE Apr 2025](https://www.ecb.europa.eu/stats/ecb_surveys/safe/html/ecb.safe202504~3839a2deca.de.html)
- [EVIDENCE] ECB SAFE 2021: 16% of SMEs also used finance for refinancing or paying off obligations — [ECB SAFE 2021](https://www.ecb.europa.eu/stats/ecb_surveys/safe/html/ecb.safe202106~3746205830.fi.html)
- [EVIDENCE] US Fed Small Business Credit Survey (2024 survey, 7,600+ employer firms): "meet operating expenses" was the top reason for seeking financing (56%). This comes from a secondary summary and should be verified against the Fed report — [Coleman Report](https://colemanreport.com/one-half-of-all-small-businesses-apply-for-financing-one-half-of-requests-get-fully-funded/); [Fed SBCS 2025 report on employer firms](https://www.fedsmallbusiness.org/survey/2025-report-on-employer-firms)
- [EVIDENCE] OECD Financing SMEs 2024 Scoreboard: in 2022, SME financing costs rose by an amount "unprecedented in the history of the exercise". The share of SMEs needing collateral rose by 1.17 pp. Spreads are reported as SME-minus-large-firm rates in pp, but the medians were not retrieved — [OECD Policy Highlights 2024](https://www.oecd.org/cfe/smes/Policy_Highlights_2024%20Financing%20SMEs%20Scoreboard%20FOR%20WEB%20FINAL.pdf)
- [EVIDENCE] Whited (2006, plant/firm data): debt and costly external finance lower the hazard of investment spikes. Lagged debt enters with a large negative coefficient in the spike-hazard regressions — [Whited, External finance constraints and intermittent investment](https://www.bus.umich.edu/pdf/mitsui/workshopdocs/spikes.pdf)

### Inferences
- [MODEL CHOICE] Pecking-order rule for firms: fund investment from cash or retained earnings first and borrow only the gap. Calibrate so that, in aggregate, internal funds cover most gross investment (roughly 60–90% is the commonly cited range in the literature; this is my reading, not a figure retrieved here). In a given quarter only about 10–20% of firms should be applying for a bank loan.
- [MODEL CHOICE] Split loan demand roughly 50/50 between investment and working capital (SAFE 46% vs 39% of firms citing each use). US small-firm surveys tilt toward operating expenses.
- [MODEL CHOICE] Investment loans: maturity 36–84 months (3–7 years, as the brief suggests; I found no sourced distribution), amortizing, collateralized by the capital good. LTV is a free parameter, around 0.7–0.8 (unsourced). Spread over the policy rate for SMEs is about 1.5–3 pp (unsourced in this session; OECD reports the measure but the values were not retrieved).

### Gaps
- No sourced average maturity in years or LTV for SME investment loans. SAFE reports only net balances on maturity. ECB MIR statistics (new loans to NFCs by initial rate fixation and size below or above €1M) are the likely source.
- No sourced share of SME bank lending that is investment versus working-capital by volume, only shares of firms citing each use.
- Exact Corbett–Jenkinson percentage splits (e.g., US retentions as % of investment) were not retrieved; the paper's tables are needed.
- Myers–Majluf (1984) is the theory behind the pecking order; no empirical numbers were fetched.

## Investment lumpiness at the plant/firm level

### Takeaway
At the US plant level (annual), about 16% of plants have exactly zero investment and about 31% have I/K below 2%. About 16% have spikes with I/K ≥ 20%, and those spikes carry a disproportionate share of investment: 8% of plants raising capital by 30% or more account for about 25% of aggregate investment. Capital weighting cuts zeros to about 3%.

### Cited Findings
- [EVIDENCE] Gourio & Kashyap (2007), US Census LRD plants, 1974–1998, distribution of annual I/K in percent of plants (equal-weighted / capital-weighted) — [NBER w13157, Table 1](https://www.nber.org/papers/w13157.pdf):

  | I/K bin | Equal-weighted | Capital-weighted |
  |---|---|---|
  | = 0 | 15.8% | 3.4% |
  | 0–2% | 15.1% | 12.1% |
  | 2–8% | 29.7% | 33.3% |
  | 8–12% | 11.5% | 14.4% |
  | 12–20% | 11.6% | 16% |
  | 20–35% | 8% | 10.8% |
  | ≥ 35% | 8.3% | 10% |

  For comparison, Chilean plants show 41.3% with zero investment (equal-weighted). Emerging markets have two to three times more zeros (same source).
- [EVIDENCE] The standard spike definition is I/K > 20% (Cooper, Haltiwanger & Power 1999; Cooper & Haltiwanger; Becker et al. 2006). Gourio & Kashyap find that variation in the number of plants spiking (the extensive margin) drives aggregate investment (same source).
- [EVIDENCE] Doms & Dunne (1998), 13,700+ manufacturing plants over 17 years. In the average year, 8% of plants raise their real capital stock by 30% or more, and these account for 25% of aggregate investment (as summarized in Gourio & Kashyap, ibid.). Between 25% and 40% of a typical plant's total investment over the sample falls in its single largest episode — [Minneapolis Fed SR302](https://www.minneapolisfed.org:443/research/sr/sr302.pdf); [Census CES-WP-94-11](https://www.census.gov/library/working-papers/1994/adrm/ces-wp-94-11.html)
- [EVIDENCE] Cooper & Haltiwanger (2006, REStud 73(3):611–633), "On the Nature of Capital Adjustment Costs", LRD plants: about 10.4% of plant-years have negative investment, versus 5.51% at the firm level in a 2025 study — [AEA 2025 paper](https://www.aeaweb.org/conference/2025/program/paper/FHdQGiN4); [RePEc](https://econpapers.repec.org/RePEc:oup:restud:v:73:y:2006:i:3:p:611-633). Whited cites a 14% spike frequency from Cooper & Haltiwanger (2002 version), and finds similar spike frequencies for small single-segment firms — [Whited](https://www.bus.umich.edu/pdf/mitsui/workshopdocs/spikes.pdf)
- [EVIDENCE] Caveat: a critique (NBER w12845) argues that the Cooper–Haltiwanger summary overstates the frequency of near-zero (inactive) episodes — [NBER w12845](https://www.nber.org/papers/w12845.pdf)

### Inferences
- [DERIVED] On annual data, a firm spikes about once every 6 years (about 16% per year with I/K ≥ 0.2). With monthly steps, an investment event hazard of about 1.4%/month gives one spike every 6 years or so.
- [MODEL CHOICE] Use a fixed (lumpy) investment cost or an indivisible machine unit, so that firms are inactive most months and replace or expand in discrete chunks. Target: about 15–30% of firm-years with zero or near-zero investment, about 15% with spikes, and about 10% with negative investment (asset sales) if disinvestment is allowed.
- Small firms are lumpier than large ones (aggregation smooths lumps). With 100–300 small firms, the equal-weighted statistics are the relevant targets.

### Gaps
- The full Cooper–Haltiwanger (2006) moments table (average I/K, inaction rate |i| < 1%, positive and negative spike rates, serial correlation) was not retrieved.
- No source here for inaction rates of very small (non-manufacturing) firms.

## Bank balance sheets and aggregate credit

### Takeaway
US commercial banks hold about 54% of assets as loans and 22% as securities. Loans split roughly 21% C&I, 22% commercial real estate, 19% residential real estate and 14% consumer. US nonfinancial corporate credit is about 72–73% of GDP.

### Cited Findings
- [EVIDENCE] Fed H.8, all commercial banks, October 2026, seasonally adjusted, in $bn — [Fed H.8, 20 Nov 2026](https://www.federalreserve.gov/releases/h8/current/default.htm):
  - Total assets 26,103.8
  - Loans and leases 14,207.0
  - Securities 5,795.7
  - C&I loans 2,997.1
  - Commercial real estate 3,155.5
  - Residential real estate 2,700.8
  - Consumer loans 1,930.3
- [DERIVED] From the H.8 figures above:
  - Loans/assets = 54.4% and securities/assets = 22.2%.
  - As shares of loans: C&I 21.1%, CRE 22.2%, residential RE 19.0%, consumer 13.6%.
  - Business-related (C&I + CRE) ≈ 43% of loans; household (residential + consumer) ≈ 33%. The remainder is other loans: to financials, agricultural, leases and so on.
- [EVIDENCE] BIS: total credit to US nonfinancial corporations was 73.3% of GDP in Q4 2024 and 72.2% in Q4 2025 (June 2026 vintage; the December 2025 vintage gave 73.6% for Q4 2024) — [FRED / BIS QUSNAM770A](https://fred.stlouisfed.org/graph/?id=QUSNAM770A)
- [EVIDENCE] BIS publishes credit to the private nonfinancial sector by banks and in total (e.g., euro area series QXMPAM770A, QXMPBM770A). The 2024 values were not retrieved — [FRED/BIS euro area total credit](https://fred.stlouisfed.org/data/QXMPAM770A); [BIS credit statistics](https://www.bis.org/statistics/rppb2504.pdf)

### Inferences
- [MODEL CHOICE] In a closed one-good economy without housing or securities, bank assets would be close to 100% loans plus reserves. To mimic reality, hold about 20–30% of assets in reserves or government-bond equivalents. Business loans are 40–60% of the loan book when there are household loans, or 100% if households do not borrow.
- [MODEL CHOICE] Target business debt/annual GDP ≈ 0.7 (US NFC total credit, including bonds). The bank-loan-only share is smaller: the US relies heavily on bonds, while the euro area relies more on banks.

### Gaps
- Euro-area bank loans/assets and NFC credit/GDP (BIS, ECB) for 2024: not retrieved.
- BIS bank-only credit to the private nonfinancial sector, % of GDP, for the US and euro area: not retrieved.
- Split of bank business loans by firm size (share to SMEs): not retrieved.

## Startup capital and its funding

### Takeaway
US startups (Kauffman Firm Survey, 2004 cohort) begin with about $109k of financial capital on average (mean, heavily skewed). About 44% of it is outside debt, mostly bank loans, and about 29% is owner equity. Outsider equity is about 15% but concentrated in a few firms. Bank financing is about seven times insider (friends and family) debt.

### Cited Findings
- [EVIDENCE] Robb & Robinson (2014, RFS 27(1):153–179), KFS 2004 cohort, startup-year means (analysis sample of 3,972 firms) — [Robb & Robinson PDF](https://leeds-faculty.colorado.edu/bhagat/Robb-Robinson-New-Firm-Financing.pdf); [NBER w16272](https://www.nber.org/papers/w16272):

  | Source | Mean ($) | Share of capital |
  |---|---|---|
  | Owner equity | 31,734 | 29.1% |
  | Owner debt (personal credit cards etc.) | 5,037 | 4.6% |
  | Insider equity | 2,102 | 1.9% |
  | Insider debt (family loans etc.) | 6,362 | 5.8% |
  | Outsider equity (angels, VC, etc.) | 15,935 | 14.6% |
  | Outsider debt | 47,847 | 43.9% |
  | **Total financial capital** | **109,016** | **100%** |

  Trade credit was an additional $21,793 on average.
- [EVIDENCE] Detail inside outsider debt (analysis sample means; same source):
  - Personal bank loan $15,859 (641 firms, mean $92k among those with one).
  - Business bank loan $17,075 (243 firms, mean $261k among those with one).
  - Credit line $5,057.
- [EVIDENCE] Prevalence (same source):
  - 3,093 of 3,972 firms (about 78%) used owner equity, with a mean of $40.5k among them.
  - 1,439 (about 36%) used outsider debt.
  - Only 205 (about 5%) used outsider equity, but with a mean of $355k when present.
- [EVIDENCE] Robb & Robinson's main points (same source):
  - Formal debt (owner-backed bank loans, business bank loans, credit lines) dwarfs friends-and-family funding.
  - Even VC- and angel-backed firms have about 25% outside debt.
  - Owners' personal assets often collateralize business debt.
- [EVIDENCE] Serial entrepreneurs start bigger: $186k of total capital, of which 48.9% is outsider debt and 24% owner equity (same source, Table 7).

### Inferences
- [MODEL CHOICE] At entry, a new firm gets capital worth a few months of output: about 30% from founder or household equity and about 50% from bank debt. Most entrants (roughly 64%) take no outside debt at all and start small on owner equity, while a minority borrow much larger amounts. A two-type entrant (equity-only small vs bank-financed larger) captures this skew.
- [DERIVED] Mean figures are skewed by a few large VC or bank-financed firms. Medians would be much smaller but were not retrieved.

### Gaps
- KFS medians, and startup capital relative to first-year revenue or employment, were not retrieved. Capital per employee at entry is unknown.
- Non-US (euro area) startup financing shares: not retrieved.

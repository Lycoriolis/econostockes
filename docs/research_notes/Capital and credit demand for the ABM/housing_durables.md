# Housing, durable goods and mortgages: whether and how to add household long-term credit to econostockes

Labels used throughout: **[E]** = evidence (data or a published model's documented specification); **[M]** = modelling choice / design proposal for econostockes (inference, not evidence). All amounts nominal unless stated.

## 1. How housing ABMs work (BoE / Baptista et al. 2016, Geanakoplos et al. 2012, Ge 2017, Gilbert et al. 2009)

### Takeaway
All four models share one skeleton: a fixed (or slowly built) stock of indivisible, quality-ranked houses; households who decide buy vs rent from a desired expenditure that is a multiple of income; sellers who list at a markup over recent comparable sales and cut prices while unsold; and a lender that approves mortgages under LTV, LTI/DTI and affordability caps. Price dynamics come mainly from credit limits (leverage) plus extrapolative price expectations. The BoE model is the most fully documented, with a parameter table, and is the best template. Income and consumption are exogenous or partial-equilibrium in every one of these models, so none of them closes the loop the way econostockes must.

### Cited Findings

**Bank of England Staff Working Paper 619 (Baptista, Farmer, Hinterschweiger, Low, Tang, Uluc, Oct 2016)**: [paper page](https://www.bankofengland.co.uk/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market), [PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market.pdf). All items below are [E] from that PDF.
- Agents: households (renters, first-time buyers, owner-occupiers, buy-to-let (BTL) investors), one aggregate bank (the mortgage lender), and a central bank that sets LTV/LTI/ICR/affordability policy. Time step: 1 month. Size: 10,000 households, each standing for about 2,700 of the UK's ~27 million. Burn-in is about 200 simulated years, followed by 45-year sample runs.
- Demographics: birth rate 1.02%. Mortality comes from an ONS age-dependent pdf, rescaled so deaths equal births and the population stays constant. Inheritance is included. When a household dies, its outstanding mortgages are written off and its tenants are evicted.
- Housing stock: houses carry a quality index (a proxy for size, location and condition). Optional construction targets a houses-to-households ratio of 82%. Initial house price distribution: lognormal, scale £195,000, shape 0.555.
- Income: a function of a fixed lifetime income percentile and age (Living Costs and Food Survey). Floor: £5,900, the income-support level for a married couple. Taxes and National Insurance use 2013/14 bands.
- Consumption: essential consumption is 80% of minimum income. Each household has a desired bank balance w as a function of income (Eq. 1: α = −32.00, β = 4.07, ε ~ N(0, 0.1), drawn once per household as a "propensity to save"). Non-essential consumption is C = 0.5 of the gap between the actual and desired bank balance. The paper states that consumption's only role in the model is to determine wealth, so consumption feeds back on nothing else.
- Desired house expenditure (Eq. 3): p_desired = α·y·exp(ε) / (1 − β·g), with α = 4.5, β = 0.08, ε ~ N(0, 0.5). Here y is income (annual) and g is the expected monthly HPI growth. The value is capped by the mortgage the bank will offer.
- Price expectations (Eq. 4): trend extrapolation with α = 0.5 (a value suggested by Muellbauer). With extrapolation switched off, the size of the BTL sector no longer matters for volatility.
- Buy vs rent (Eq. 5): P(buy) = σ(β·[RentingCost − BuyingCost]), with β = 1/3500 and a psychological renting cost τ = 1.1/12. Annual renting cost is r_Q(1 + τ). Annual owning cost is 12(m − p·g), where m is the monthly mortgage payment. Renters bid 33% of income as rent. Households pay cash when financial wealth exceeds 2× the price. Otherwise they make a downpayment drawn from a lognormal (FTB: m = 10.30, s = 0.9093; owner-occupiers: m = 11.155, s = 0.7538; source PSD).
- Moving: owner-occupiers sell on average every 11 years (English Housing Survey). The selling hazard rises with the stock of houses on the market and with the interest rate (α = 4.0, β = 5.0) and converges to 1/11 per year.
- Ask price (Eq. 7, the Axtell et al. form): ln p_s = α + ln p̄_Q − β·ln(ζ(1 + f̄)) + ε, with α = 0.04, β = 0.011, ζ = 1/31, ε ~ N(0, 0.5). Here p̄_Q is the average sold price at that quality and f̄ is average days on market. An unsold listing is cut with monthly probability 6% in the text and 5.5% in the appendix table. The cut is p(1 − exp(ε)) with ε ~ N(1.603, 0.617) in log terms. A listing is withdrawn if its price falls below the outstanding mortgage.
- Market clearing: a multi-round double auction. Each bid is matched to the highest-quality offer it can afford. An offer with several bidders is "bid up" slightly, and the winner is chosen at random, deliberately not the highest bid. Unmatched bids are deleted at month end; unsold offers carry over. The rental market clears the same way. Unlet rents are cut 5% per month. The minimum rent is 4.8% of house price per year. Leases are uniform on 12 to 24 months.
- BTL investors: a "gene" given to 8% of households above median income, which yields about 4% of households as investors in the benchmark (these hold 25% of the stock). Investors buy or sell by a logistic on expected yield, with β = 50 and the capital-gain weight set to 0.5 for trend followers and 0.9 for fundamentalists (split 50/50).
- Underwriting (Eq. 14): owner-occupier mortgages are 25-year fixed-rate repayment loans. Maximum principal q = min( b·χ/(1−χ), y·ψ, y_d·ν·[1 − (1+i_R)^−N]/i_R ), where b is the bank balance used as downpayment and y_d is disposable income. Unregulated caps: χ = LTV 0.9 (BTL 0.8), ψ = LTI 6, ν = affordability 0.5 (the maximum share of income spent on the mortgage). BTL loans are 25-year interest-only, subject to an ICR test at a 5% notional rate.
- Interest rates: mortgage rate = exogenous base rate (initially 0.5%) + spread. The spread follows i_spread(t+1) = i_spread(t) + α(M_t − T), where T is a target credit supply of 380 (£) per household per month. Initial mortgage rate: 2%. Deposits earn 0.2% (the text calls it monthly; the table gives no period, so it is ambiguous).
- Results: a 1% rise in credit growth raises house price growth about 0.13% (the paper cites about 0.2% for US data). Raising BTL from 4% to 16% of households (holding 48% of the stock) raises volatility and price levels and cuts the FTB share by about 25%. A soft LTI limit of 3.5 (with 15% of loans allowed above it) cuts the s.d. of HPI growth from 1.21 to 1.09 and raises advances to BTL by 7.7% (£10,247 → £11,037). Simulated mortgage LTIs cluster between 2 and 4. The policy actually in force since Oct 2014 caps lending at LTI ≥ 4.5 at 15% of new mortgages.
- Successor: Carro, Hinterschweiger, Uluc and Farmer (Banco de España WP 2217, 2022) extend this model and describe the 2016 paper as preliminary. Noted in search results only, not read — [BdE](https://repositorio.bde.es/bitstream/123456789/21082/1/dt2217e.pdf).

**Geanakoplos, Axtell, Farmer, Howitt et al., "Getting at Systemic Risk via an Agent-Based Model of the Housing Market", AER P&P 102(3):53–58, 2012** ([Cowles DP 1852 PDF](https://cowles.yale.edu/sites/default/files/2022-08/d1852.pdf)). All items [E].
- Covers the greater Washington DC area, about 2.2 million households. Every housing unit is ranked by perceived value. Incomes come from IRS data and wealth from PSID. Permanent income follows Carroll (1997). The model is initialised on 1997 data, run to a steady state, then simulated over 1997 to 2009.
- Sellers list a bit under 10% above "fair market" value (from comparable recent sales) and cut the price 3 to 5% every few months while unsold. Markup, markdown and frequency distributions are fitted to MLS records.
- Buyers target housing spending of 1/3 of permanent income per year. That spending equals mortgage coupons plus direct costs (5% of price per year) minus expected appreciation, where expected appreciation is last year's HPA × 0.1. Desired LTV is drawn from a distribution conditioned on income and wealth that matches historical LTVs. A loan is approved if it meets the prevailing LTV and debt/income limits; a rejected buyer re-applies with altered choices. The loan type (fixed, ARM or interest-only) is drawn from DTI. Buyers then bid on the highest-value house they can afford.
- Exits: owners sell randomly at historical moving rates, die, or are foreclosed. They can also default and refinance.
- Result: freezing LTV at constant levels "dramatically attenuated" the boom and eliminated the bust. Freezing interest rates shrank the boom and bust by only 12 to 15%. Conclusion: leverage, not interest rates, drove the 1997–2010 cycle.
- Context: there were about 55 million US first mortgages, typically 30-year, with a monthly prepayment option. Their earlier prepayment ABM gives each borrower a cost c and an alertness a (the probability of paying attention each month) plus a turnover rate. "Burnout" emerges from this heterogeneity without being imposed.
- A later full-scale version covers about 1.6 million households and 1 million houses — [ECB slides](https://ecb.eu/events/pdf/conferences/140623/Geanakoplos_panel.pdf) (snippet only).

**Ge (2017), "Endogenous rise and collapse of housing price: an agent-based model of the housing market", Computers, Environment and Urban Systems 62:182–198** ([record](https://eprints.whiterose.ac.uk/146363); 2013 WP [PDF](https://computationalsocialscience.org/wp-content/uploads/2013/08/Ge2013.pdf)). [E], abstract level only.
- Behavioural rules are built from interviews with local real-estate agents. In the simulations, lenient lending combined with speculation raises volatility. In the 2013 WP, a low downpayment requirement produces bubbles, and a small price drop raises mortgage rates, which suppresses demand and starts a downward spiral.

**Gilbert, Hawksworth & Swinney (2009), "An Agent-Based Model of the English Housing Market", AAAI Spring Symposium SS-09-09, pp. 30–35** ([PDF](https://cdn.aaai.org/Symposia/Spring/2009/SS-09-09/SS09-09-007.pdf); [CRESS page](https://cress.soc.surrey.ac.uk/housingmarket)). [E], abstract level only.
- A stylised model with buyers, sellers and realtors (estate agents), who set prices. Houses differ only by a neighbourhood index derived from nearby sale prices. The aim is to explain variation in house-price-to-earnings ratios and the effects of shocks. Later papers replicate it and add rental and BTL markets.

### Inferences
- [M] The common minimal core is: (i) desired spend = k × income, adjusted by expected appreciation; (ii) loan = min(LTV cap, LTI cap, DSTI-annuity cap); (iii) ask = markup over recent comparable sales, with random markdowns while unsold; (iv) a random or highest-quality-affordable matching rule. Each of the four papers is a variant of this.
- [M] Price-cycle amplitude in these models comes from leverage limits plus extrapolative expectations, and not from interest rates (Geanakoplos; BoE BTL result). A model with fixed caps and no extrapolation will be fairly tame.
- [M] Scale warning. At an 11-year average holding period, the monthly sale hazard is 1/132 ≈ 0.76%. With 1,000 to 2,000 households and about 60% owners, econostockes would see roughly 5 to 9 sales a month. A transaction-based price index would be very noisy, and quality-segmented pricing (as in BoE/Axtell) is not viable. One quality tier, or a few, is the realistic choice.
- [M] Both the BoE and Geanakoplos models treat income as exogenous. The BoE model states that consumption has no effect except on wealth. Feedback from housing to the goods market (wealth effects, debt service crowding out consumption, construction employment) is therefore not modelled in the canonical housing ABMs. In a closed economy it is the new part that econostockes would have to design.

### Gaps
- Full text of Ge (2017) and Gilbert et al. (2009) not read, so no parameter values are recorded for them.
- BoE Eq. 1 functional form (whether in logs) and the period of the 1.02% birth rate were not checked in the extracted text.
- Carro et al. (2022) parameter updates not read.

## 2. Mortgage facts (debt shares, LTV/LTI, maturities, default, ownership, price-to-income)

### Takeaway
In the US, mortgages are about 70% of household debt (about 72% with HELOCs), auto loans about 9%, credit cards about 7%. Homeownership is about 65% (US, 2025–26) and 62% (euro area, 2021). The US median house price is about 5× median income (2024). Typical caps and outcomes: LTV caps of 80–95% with most loans below 80% LTV, UK LTI flow limit at 4.5×, maturities of 25 years (UK) to 30 years (US). Serious-delinquency flows are currently near normal at about 1.4% per year of mortgage balances.

### Cited Findings
- [E] US household debt, Q4 2025: total $18.78T. Mortgages $13.17T; HELOC $433B; auto $1.66T; credit card $1.28T; student $1.66T; other (retail cards, consumer finance) $564B. Mortgage originations were $524B in Q4 2025; new auto loans and leases $181B in the same quarter. The median credit score at mortgage origination was 775 (10th percentile 650); for auto, 716. 4.8% of all debt was in some stage of delinquency. About 58,000 people received new foreclosure notations in the quarter — [NY Fed HHDC 2025Q4](https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/pdf/hhdc_2025q4.pdf?sc_lang=en).
  - Computed from these figures: mortgage share 13.17/18.78 = **70.1%**; with HELOC **72.4%**; auto 8.8%; card 6.8%; student 8.8%; other 3.0%.
- [E] Flow into serious delinquency (90+ days) for mortgages was 1.38% in Q4 2025, up from 1.09% a year earlier, which the NY Fed calls near historically normal — [NY Fed press release Feb 2026](https://www.newyorkfed.org/newsevents/news/research/2026/20260210) (per search summary).
- [E] US homeownership: 65.0% (Q2 2025), 65.3% (Q3 2025), 65.7% (Q4 2025), 65.3% (Q1 2026), 65.0% (Q2 2026). Vacancy: about 1.1–1.2% for owner-occupied housing, about 7.0–7.2% for rental — [Census HVS](https://www.census.gov/housing/hvs/current/index.html), [Q4 2025 release](https://www.census.gov/housing/hvs/files/qtr425/Q425press.pdf).
- [E] US price-to-income: median existing single-family price / median household income = **5.0 in 2024**, tying the 2005 record. It was 4.1 in 2019 and averaged 3.2 in the 1990s; about 3 is conventionally "affordable". The median existing SF price in 2024 was $412,500 — [Harvard JCHS State of the Nation's Housing 2025](https://www.jchs.harvard.edu/sites/default/files/reports/files/Harvard_JCHS_The_State_of_the_Nations_Housing_2025.pdf), via [NAHB summary](https://www.nahb.org/blog/2025/06/harvard-report-shows-the-housing-affordability-crisis-worsening).
- [E] Euro area HFCS 2021 wave: ownership rate 61.7%; 42.9% of households hold some debt. The share with floating-rate main-residence mortgages fell from 46.1% (2017) to 41.8% (2021). The median main-residence value for owners is €191,600. Mortgage debt on the main residence is by far the largest component of household debt (stated qualitatively) — [ECB Statistics Paper 46](https://ecb.europa.eu/pub/pdf/scpsps/ecb.sps46~3563bc9f03.de.pdf); [HFCS page](https://www.ecb.europa.eu/stats/ecb_surveys/hfcs) (via search summary).
- [E] US maturities: US first mortgages are typically 30-year, occasionally 15, with a monthly prepayment option — [Geanakoplos et al. 2012](https://cowles.yale.edu/sites/default/files/2022-08/d1852.pdf). UK owner-occupier mortgages are modelled as 25-year repayment loans — [BoE SWP 619](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market.pdf).
- [E] UK FCA/BoE MLAR, Q4 2025: advances with LTV > 90% were 8.3% of gross advances, the highest since 2008 Q2. Advances with high LTI were 11.9% for single income (LTI ≥ 4) and 34.6% for joint income (LTI ≥ 3). First-time buyers took 28.6% of advances — [FCA commentary Q4 2025](https://www.fca.org.uk/data/commentary-mortgage-lending-statistics-q4-2025/printable/print).
- [E] UK LTI flow limit since Oct 2014: no more than 15% of new mortgage lending at LTI ≥ 4.5 — [BoE SWP 619](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market.pdf).
- [E] US GSE loans: a majority are still originated below 80% LTV, and the share at or above 80% has been rising (Q1 2026 GSE loan-level data) — [Urban Institute chartbook Sep 2026](https://www.urban.org/sites/default/files/2026-09/Housing_Finance_at_a_Glance_A_Monthly_Chartbook_September_2026.pdf) (snippet only).
- [E] Under the ESRB framework, EU borrower-based measures are mainly caps on DSTI, LTV and loan maturity. An example from the ESRB annex: an LTV cap of 90%, with loans at 80–90% LTV limited to 15% of the quarterly flow, and 60% for buy-to-let — [ESRB Review of Macroprudential Policy 2019](https://www.esrb.europa.eu/pub/pdf/reports/esrb~32aae4bd95.report190430_reviewofmacroprudentialpolicy.pdf), [2020 annexes](https://www.esrb.europa.eu/pub/pdf/reports/review_macroprudential_policy/esrb.report200429_reviewofmacroprudentialpolicy_annexes~ca080b1b41.en.pdf) (snippets).

### Inferences
- [M] Calibration targets for an econostockes housing layer: mortgage debt about 70% of household debt; ownership 60–66%; house value about 4–5× annual household income (about 50–60× monthly income); loan size about 3–4.5× annual income; LTV at origination mostly ≤ 0.8–0.9; term 300–360 months; mortgage serious-default flow about 1–1.5% of balances per year in normal times.
- [M] Implied mortgage stock per household in steady state. Assume a fraction f of owners carry a mortgage, average outstanding balance about half of origination (because of amortisation), and origination about 3.5× annual income. Then mortgage debt is about 0.6 × f × 1.75 × annual income per household. With f = 0.6 that is about 0.6–0.7× annual income per household, or about 8× monthly income. That is roughly two orders of magnitude above the current small instalment gap loans and would dominate bank balance sheets.

### Gaps
- US median LTV/DTI at purchase origination and the 30-year-fixed share of originations: not found in fetched sources (the Urban chartbook and FHFA Annual Housing Report hold them; not read).
- Share of US owners with a mortgage (commonly cited around 60%): not sourced here.
- Historical mortgage delinquency peak (about 2010): not sourced here.
- Average UK mortgage term at origination (FCA data has it; not retrieved).
- ECB HFCS: exact share of mortgages in total household debt not extracted.
- Fed SCF 2022 figures (ownership, share with mortgage, median mortgage) not retrieved.

## 3. Durable goods (cars, appliances) as a simpler alternative

### Takeaway
Durables are about 7.4% of US GDP, and motor vehicles and parts were about $759B of PCE in 2025. Auto loans are about 9% of household debt, with average terms near 68–69 months and average amounts of about $43.6k (new) and $27.5k (used). That is roughly 0.4–0.6× median annual household income per loan. Agent-based models with household durables mainly use a replacement-postponement mechanism, which amplifies downturns. A produced durable needs no asset-price formation and generates frequent, medium-size, collateralisable loans, so it is a much easier first step than housing.

### Cited Findings
- [E] PCE durable goods were 7.4% of GDP in 2025 — [FRED DDURRE1A156NBEA](https://fred.stlouisfed.org/data/DDURRE1A156NBEA). Motor vehicles and parts PCE: $758.8B (2025), down from $770.2B (2024) — [FRED DMOTRC1A027NBEA](https://fred.stlouisfed.org/series/DMOTRC1A027NBEA).
- [E] Auto loans: $1.66T outstanding and $181B new auto loans and leases in Q4 2025; median origination score 716 — [NY Fed HHDC 2025Q4](https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/pdf/hhdc_2025q4.pdf?sc_lang=en).
- [E] Experian Q4 2025: average term 68.94 months (new) and 67.68 months (used); average amount financed $43,582 (new) and $27,528 (used) — [Experian, average car loan length](https://www.experian.com/blogs/ask-experian/what-is-the-average-length-of-a-car-loan/), [Q4 2025 summary](https://www.experian.com/content/dam/noindex/na/us/automotive/summary-report/2025/q4-2025-auto-quarterly-trends-report-summary.pdf).
- [E] A two-sector ABM of consumer durables argues that households postpone replacing old durables in downturns, which amplifies crises. It is illustrated with US car sales 2006–2014 — [BME Periodica Polytechnica](https://pp.bme.hu/eecs/article/download/11274/8022) (snippet only).
- [E] Assenza, Delli Gatti & Grazzini, CC-MABM (CESifo WP 4765, 2014), add durable *capital* goods for firms, not households — [CESifo](https://www.cesifo.org/en/publications/2014/working-paper/emergent-dynamics-macroeconomic-agent-based-model-capital-and).
- [E] D'Orazio & Giulioni (JASSS 20(1):9, 2016) build a consumer-credit ABM. More credit availability boosts aggregate demand but can progressively lead to crisis — [JASSS](https://www.jasss.org/20/1/9.html).
- [E] Gavazza & Lanteri (RES 2021), a non-ABM model: credit shocks pass through to new-durable purchases via secondary-market (used-car) prices (per search summary).

### Inferences
- [M] Durables share of consumption. With PCE at about 68% of GDP (not sourced here), 7.4% of GDP implies durables of about 11% of PCE. Treat this as an estimate.
- [M] A durable is *produced* (by firms, using labour), depreciates, and in a minimal version has no resale market. Its price can therefore be set the same way the existing good's price is set, with no new price-discovery mechanism. Housing, by contrast, needs a thin second-hand asset market.
- [M] Credit volume from durables. Suppose a car costs about 0.5× annual income, is replaced every ~8–10 years, and 70–80% of purchases are financed over about 68 months. Average outstanding debt is then about 0.15–0.2× annual income per household. That is several times the current gap-loan stock but about 1/4 of the mortgage stock (Section 2), consistent with the US auto/mortgage ratio of 1.66/13.17 ≈ 0.13 (computed).

### Gaps
- Replacement-cycle length (average vehicle holding period or age) and the share of new car purchases financed: not sourced here.
- Durables share of PCE directly (BEA NIPA Table 2.3.5): not retrieved; only the GDP share was found.
- Full text of the BME durables ABM not read, so its parameters are unknown.

## 4. A minimal credible housing or durables layer for econostockes (monthly, closed, whole coins, one perishable good)

### Takeaway
[M] Recommended order. Add a produced durable with an instalment loan first: cheap, dense in transactions, and it adds real credit demand and a replacement-cycle accelerator. Add housing second, as a fixed stock of identical units with a thin resale market and 300-month annuity mortgages under LTV/LTI/DSTI caps. Only housing delivers mortgage-scale balance sheets, collateral and price-wealth effects, and large nominal redistribution under inflation. Everything in this section is a modelling proposal built on Sections 1–3.

### Cited Findings (anchors used in the design)
- Underwriting rule q = min(b·χ/(1−χ), y·ψ, y_d·ν·annuity(N, i)) with χ = 0.9, ψ = 6, ν = 0.5, N = 300 months — [BoE SWP 619](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market.pdf).
- Ask price at a markup of about 10% over comparable sales, cut 3–5% every few months; buyers target 1/3 of permanent income on housing; leverage drives cycles — [Geanakoplos et al. 2012](https://cowles.yale.edu/sites/default/files/2022-08/d1852.pdf).
- 11-year average holding period; price cut with probability about 6% per month; houses-to-households ratio 0.82 — [BoE SWP 619](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market.pdf).
- Durable loan terms of about 68–69 months; loan about $27.5k–$43.6k — [Experian](https://www.experian.com/blogs/ask-experian/what-is-the-average-length-of-a-car-loan/).

### Inferences: design sketch

**Option D: produced durable plus instalment loan (first step) [M]**
- A second good, D, produced by (some) firms with labour. A unit lasts L months (geometric hazard 1/L, say L ≈ 96–120) or depreciates deterministically. There is no resale market.
- Households without a working D buy one when it breaks, or when wealth exceeds a threshold (a postponable replacement, which gives the procyclical accelerator). The purchase is paid by downpayment plus an instalment loan of term N_D ≈ 60–72 months. Underwriting: DSTI ≤ ~0.15–0.2 of monthly income and downpayment ≥ 10–20%.
- The bank can repossess D on default. Recovery is the depreciated value, or zero for simplicity.
- Price p_D ≈ 6× monthly income (≈ 0.5× annual). D gives a utility flow or a fixed "service". In a one-good model, owning D could instead cut the required perishable consumption, or simply be a mandatory consumption category.
- What it adds: steady credit demand of about 0.15–0.2× annual income per household; a replacement-postponement accelerator in downturns; real collateral; a second price. What it does not add: an asset-price wealth channel, or mortgage-scale balance sheets.

**Option H: housing (second step) [M]**
- Stock: H identical units, H ≈ 0.6–0.82 × number of households, fixed at first. Construction by firms (labour plus the perishable good as material) can follow, driven by the gap to a target ratio as in BoE.
- Tenure: owners and non-owners. In a closed economy, rent must be paid to someone. Either (a) owners of extra units (landlords, as in the BoE BTL rule) receive it, or (b) non-owners live in free "social housing", as in BoE, with a psychological renting cost τ in the buy decision. (b) is simpler but leaves rent out of the circular flow; (a) makes rent a redistribution channel.
- Buy decision: logistic in (renting cost − owning cost), as in BoE Eq. 5. The target price is p_desired = α·y_annual·e^ε/(1 − β·g) with α ≈ 4–4.5 (so the price-to-income target is about 4–5, matching JCHS's 5.0). Expectation g uses a partial-adjustment trend with α_g ≈ 0.5. Without it there is no endogenous boom-bust.
- Sales: owner listing hazard about 1/132 per month, plus forced sales on default or death. Ask = (1 + m)·p̄_recent with m ≈ 0.04–0.10. Monthly cut probability about 0.06, size about 3–5%. Withdraw if the ask falls below the outstanding loan.
- Matching: random-order bids against the cheapest acceptable or random offers, with all units identical. Because only about 5–9 sales happen a month at N = 1,000–2,000, use a smoothed price index (a moving average of recent sales, plus listing prices) as p̄.
- Mortgage: annuity, N = 300 (or 360) months, fixed or bank-rate-linked. Caps: LTV ≤ 0.9, LTI ≤ 4.5 annual (= 54× monthly income), DSTI ≤ 0.3–0.5 of disposable income. The 15%-above-cap soft limit is optional, for policy experiments.
- Default: missed payments for k months (e.g. 3) trigger foreclosure. The bank sells the unit at the market with a haircut and books the loss. This links the bank's capital to the house price.
- Whole coins: the annuity payment is ceil(annuity). Interest each month is computed as an integer (floor or round) on the outstanding balance, and principal = payment − interest. The last payment absorbs the remainder. Interest rounding must be tracked so the money identity holds. Expect a monthly payment of about 0.3× monthly income on a loan of 4× annual income at a few percent, so it is not a sub-coin issue unless incomes are tiny in coins.

**What housing would add [M]**
- Credit demand: mortgage stock of about 0.6–0.7× annual income per household. Banks become maturity-transforming lenders with 25–30-year assets, compared with today's tiny gap loans. Money creation through lending would move to the housing market.
- Wealth effects: a house-price channel into consumption and saving decisions. Collateral constraints (LTV) create the leverage cycle that Geanakoplos and the BoE identify as the main price driver.
- Redistribution under inflation: long nominal fixed-rate mortgages transfer real wealth from lenders and depositors to indebted owners when inflation is unexpected, and back when there is deflation. Short gap loans have almost no such exposure. This would make the existing inflation experiments materially richer. This is the standard Fisher / nominal-position channel, not quantified here.
- Policy levers: LTV, LTI and DSTI caps, and soft flow limits, directly comparable with BoE results (e.g. s.d. of HPI growth 1.21 → 1.09 under an LTI cap).

**Risks / costs [M]**
- A thin market at this population size makes noisy prices. A 25-year loan horizon needs a burn-in of several hundred months (the BoE uses about 200 years) before the mortgage stock reaches its steady age profile. Demographics (birth, death, inheritance, loan write-offs) are needed, or households become infinitely lived and mortgages turn over only through moves. The closed-economy rent and construction flows have to be designed from scratch, because the canonical housing ABMs take income as given.

### Gaps
- No published ABM with ~1,000 agents and an endogenous goods market plus housing was found to validate the small-N viability; the scale inference above is unverified.
- No source quantifying the inflation redistribution via mortgages (e.g. Doepke–Schneider-type estimates) was retrieved in this pass.
- Joint ABMs of housing and the macro goods market (e.g. the EURACE housing extension) were not researched.

# Real deterministic fiscal rules: how they set spending from revenue and handle surpluses / treasury balance

Scope note: fetches of Pew, Norwegian MoF and Swedish gov pages returned 403, so several details rest on search-result summaries. Items marked "unverified" must be checked before being used as calibration facts.

## Swiss debt brake (Schuldenbremse, 2003)

### Takeaway
Ceiling = receipts x k, with k = trend GDP / actual GDP. Deviations are booked on an off-budget compensation account, deficits must be repaid and surpluses reduce debt, so a surplus never accumulates as a cash stock. The 6% / 3-year correction threshold appears in only one secondary source; do not treat it as confirmed.

### Cited Findings
- k factor = trend (potential) GDP / current GDP; k>1 in a slump allows a cyclical deficit, k<1 in a boom forces a cyclical surplus. Ceiling for ordinary expenditure is linked to ordinary receipts adjusted by k. 2027 example: k = 1.007 (0.7% underutilisation) permits a cyclical financing deficit of CHF 653m, of which CHF 185m is unused leeway. — [EFV debt brake](https://www.efv.admin.ch/en/debt-brake-fp), [EFV compliance](https://www.efv.admin.ch/en/compliance-with-the-debt-brake)
- Trend GDP: since the 2021 accounts, SECO's production function supplies trend GDP and output gap; the EFV page does not name an HP filter. A 2006 academic paper (Colombier) describes the earlier method as a modified Hodrick-Prescott filter. — [EFV](https://www.efv.admin.ch/en/debt-brake-fp); [Duncker & Humblot search hit](https://elibrary.duncker-humblot.com/article/69958/download) (snippet only)
- Compensation account (outside the budget): after the financial statements, the ceiling is recomputed with actual receipts; spending above it is debited, below it credited; forecasting errors also hit the account. Any structural deficit in the ordinary budget is debited; deficits must be eliminated in subsequent years; surpluses reduce debt. — [EFV debt brake](https://www.efv.admin.ch/en/debt-brake-fp)
- Account balance at end-2023 was positive CHF 20.1bn, i.e. the brake was overshot (more surplus than required) historically. — [EFV compliance](https://www.efv.admin.ch/en/compliance-with-the-debt-brake)
- Extraordinary expenditure (uncontrollable events) needs a qualified majority in both chambers and is booked on a separate amortisation account, to be offset by ordinary surpluses over the six subsequent accounting years; COVID deficit about CHF 30bn, deadline extended to 2035. Amortisation-account rule in force since 1 Feb 2023. — [EFV](https://www.efv.admin.ch/en/debt-brake-fp), [EFV compliance](https://www.efv.admin.ch/en/compliance-with-the-debt-brake)
- Legal basis: Art. 126 Federal Constitution; Arts 13-18 Financial Budget Act (SR 611.0). — [EFV](https://www.efv.admin.ch/en/debt-brake-fp)
- Single secondary source claims: negative compensation balance above 6% of previous year's expenditure must be cleared within three consecutive years, and positive balances cannot offset. An older Library of Congress report says the Act specified no exact timeline. — [law.asia](https://law.asia/?p=52830) (via search summary); [LOC](https://webharvest.gov/congress115th/20190109065223/http:/www.loc.gov/law/help/debt-brake/debt-brake.pdf) (via search summary)
- The brake "ensures debt does not increase and even makes it possible to reduce debt". — [EFD](https://www.efd.admin.ch/en/the-debt-brake)

### Inferences
- Switzerland can borrow, but the rule's accounting is a useful template: budget = f(smoothed/cyclically adjusted revenue), with a ledger of forecast error. Surpluses leave the spending path by retiring debt; in a no-debt model the analogue is spending the excess via a ledger-driven top-up.
- Abstract rule for ABM: B_t = k_t * R_t with k_t = Y*_t/Y_t, plus account A_t += (B_t - spend_t) with correction when A is outside a band.

### Gaps
- Exact legal text of 6% / 3-year rule not verified (fedlex Art. 16 FHG). EFV pages did not state it.
- Whether the HP filter is still used (vs production function) for the k factor is uncertain; EFV says production function since 2021.
- No source found on how "structural surpluses since 2006" were quantified.

## Norway (handlingsregelen, 2001; revised 2017)

### Takeaway
The structural non-oil deficit is anchored to about 3% of the fund's previous year-end value (expected real return), so spending tracks a slow-moving stock, not volatile oil revenue; the fund is the buffer and the anchor is a guideline, with overshoot to be repaid.

### Cited Findings
- Transfers are set around 3% of the previous year-end fund value, corresponding to the long-run expected real return; lowered from 4% to 3% in Report to the Storting No. 29 (2016-2017). — [IMF Norway 2025](https://meetings.imf.org/-/media/Files/Publications/CR/2025/English/1norea2025002-source-pdf.ashx), [Norwegian MoF 2026 budget ch.3](https://www.regjeringen.no/en/documents/meld.-st.-1-2025-2026/id3126584/?ch=3)
- Structural non-oil deficit = non-oil deficit adjusted for cyclical tax revenue, cycle-dependent expenditure and other volatile items. — [Norwegian MoF](https://www.regjeringen.no/en/documents/meld.-st.-1-2025-2026/id3126584/?ch=3) (search summary)
- Levels: structural deficit NOK 579.4bn in 2026 budget, 2.8% of fund (2.6% in 2024, 2.7% in 2025); 2027 budget proposes NOK 608.4bn = 12.6% of mainland trend GDP. — [MoF 2026](https://www.regjeringen.no/en/documents/meld.-st.-1-2025-2026/id3126584/?ch=3), [MoF 2027](https://www.regjeringen.no/en/documents/meld.-st.-1-20262027/id3177186/?ch=3)
- Spending may exceed 3% temporarily if later offset; use should be below 3% in good times to rebuild the fund's real value. IMF warns rising deficit/mainland GDP risks procyclicality and discusses an operational expenditure rule. — [IMF Norway 2025](https://meetings.imf.org/-/media/Files/Publications/CR/2025/English/1norea2025002-source-pdf.ashx)

### Inferences
- Norway's stock-based rule is the most direct model for "spend a fixed fraction of the treasury balance each period": B_t = phi * S_{t-1} with phi ~ 3%/yr. This automatically bleeds a growing stock and cannot hoard, though it spends only the return, so the stock persists by design.

### Gaps
- Pre-2017 details (4% path, phase-in of oil money) and explicit smoothing formula not retrieved; Norwegian page fetches blocked.

## Chile (structural balance rule, 2001)

### Takeaway
Spending = structural revenue (trend non-mining GDP and long-run copper price from expert committees) minus the target structural deficit; actual surpluses flow into the FEES stabilisation fund, which finances deficits, with IMF advising a 5-7% of GDP buffer.

### Cited Findings
- Structural balance nets out the cycle, copper and molybdenum price effects; the two structural inputs are trend non-mining GDP and the long-term reference copper price, each set by an annual expert committee (25 members each, 2027 cycle). — [IMF WP Chile](https://www.imf.org/en/publications/wp/issues/2016/12/31/strengthening-chile-s-rule-based-fiscal-framework-24595), [Reporte Minero 2026](https://www.reporteminero.cl/noticia/noticias/2026/07/hacienda-dipres-comite-precio-referencia-cobre-presupuesto-2027)
- FEES receives each year the positive remaining effective fiscal surplus after Pension Reserve Fund and Central Bank contributions (Fiscal Responsibility Law); created 6 Mar 2007 with US$2,580m, mostly the former Copper Stabilization Fund; purpose: finance deficits in low growth/low copper. — [Hacienda](https://www.hacienda.cl/index.php/areas-de-trabajo/finanzas-internacionales/fondos-soberanos/fondo-de-estabilizacion-economica-y-social)
- FRL: government announces structural balance targets for the next four years; positive balance after PRF contributions and prior debt payments goes to ESSF; deficits can be funded from ESSF if the structural rule is met. ESSF US$7.5bn (2.4% GDP) end-2022; IMF recommends 5-7% of GDP liquidity buffer, notes opportunity cost of large buffers, advises against dual anchors (debt ceiling plus fund floor); debt ceiling 45% of GDP. — [IMF Chile 2023](https://www.imf.org/-/media/files/publications/cr/2023/english/1chlea2023004.pdf.md)
- Critique: no escape clause (to 2020), over-optimistic revenue projections, breached in 2009, frequent methodology changes. — [UC working paper](https://economia.uc.cl/wp-content/uploads/2022/10/dt-543-2.pdf) (search summary)

### Inferences
- Chilean spending is decoupled from windfalls: surplus above structural-rule spending accumulates in FEES as a deliberate buffer, and is not recycled into spending automatically (hoarding is by design, then used in downturns). Needs an explicit cap or target if modeller wants no growing stock.

### Gaps
- Year-by-year target history (1%, 0.5%, 0, negative) and FEES withdrawal limits not found. Structural revenue formula not retrieved.

## Expenditure rules elsewhere (EU, Sweden)

### Takeaway
EU: net expenditure growth follows a Council-approved multi-year path tracked on a control account. Sweden: nominal expenditure ceiling set three years ahead, with surplus target (1/3% GDP, moving to balance from 2027). Both give a ceiling not tied to current revenue.

### Cited Findings
- EU reference trajectory: multiannual net expenditure path for states with deficit>3% or debt>60% GDP, subject to debt sustainability and deficit resilience safeguards; control account records annual and cumulative deviations (Art. 22, Reg. 2024/1263); no automatic EDP. — [Council](https://www.consilium.europa.eu/en/policies/economic-governance-framework), [ECB](https://www.ecb.europa.eu/press/economic-bulletin/articles/2025/html/ecb.ebart202503_01~1b1a292f83.pt.html)
- Monitoring thresholds 0.3% GDP annual / 0.6% cumulative (single source, unverified). — [CNFP Luxembourg](https://cnfp.public.lu/dam-assets/documents/informations/flyers/nouvelle-gouvernance/flyer-dpn-english.pdf)
- Sweden: ceiling for central government and pension spending proposed for the third year ahead; at least three years always adopted; it is a tool for the surplus target. Target 1/3% of GDP net lending averaged over the cycle (since 2018 budget), balance over the cycle from 2027, debt anchor 35% GDP. — [Swedish Government](https://government.se/government-of-sweden/ministry-of-finance/central-government-budget/the-fiscal-policy-framework/) (search summary), [SKR 2025/26:76](https://www.government.se/contentassets/afd79a1ff8954c78b7681f6a8fa6c8e1/the-fiscal-policy-framework-skr.-20252676.pdf)

### Inferences
- A control-account scheme (EU, Swiss) is a clean ABM mechanism: track cumulative gap between planned and actual, trigger correction beyond threshold.

### Gaps
- EU rule: link of net expenditure growth to medium-term potential growth, 4/7-year adjustment, exact parameters not retrieved. Sweden budgeting margin size not retrieved.

## Balanced-budget rules for governments that cannot borrow (US states, rainy-day funds)

### Takeaway
The closest analogue: caps of 5-15% of general fund spending (10% most common), deposit rules, and when the cap binds excess is either kept in the general fund (spent) or earmarked (infrastructure, pensions, tax relief), so stock cannot grow unboundedly.

### Cited Findings
- Caps between 5% and 15% of general fund spending typical, 10% most common; Louisiana 4% of revenue; Maine 18% of prior-year general fund revenue; 32 states with caps (2022 count, FY2021; 11 at or near cap). — [Pew 2022](https://www.pew.org/en/research-and-analysis/articles/2022/12/06/how-much-should-states-save-to-weather-economic-ups-and-downs) (search summary)
- 2025 Pew: about 40 states plus DC have caps with required deposit rules; at the cap, 20 states keep excess in the general fund (e.g. AZ, GA, TX, VA), 15 states and DC direct to specific purposes (CA infrastructure/deferred maintenance; CT pension and debt paydown; OH sales-tax holidays/tax relief). — [Pew 2025](https://www.pew.org/pl/research-and-analysis/articles/2025/05/06/what-happens-to-reserves-when-states-hit-rainy-day-fund-caps) (search summary)

### Inferences
- A no-debt ABM treasury could use: deposit a share of above-trend revenue until fund = cap x trailing spending; beyond cap, release excess to spending (or rebate/transfer) that same period.

### Gaps
- Deposit formula specifics (e.g. share of revenue above average, % of revenue), withdrawal triggers, NASBO data: pages blocked or not searched.

## Smoothing methods and speed of spending down

### Takeaway
Rules differ: structural estimate (Chile: committee trend GDP and copper price), cyclical factor ratio (Switzerland: trend/actual GDP), stock fraction (Norway: 3% of fund), multi-year ceilings (Sweden, EU). None uses a plain trailing mean of intake. Surplus control is by (a) debt repayment, (b) a capped buffer with release, (c) a fraction-of-stock spending rule, (d) ledger correction of past errors.

### Cited Findings
- Swiss compensation account: deficits must be eliminated in subsequent years (possibly within three years, unverified); amortisation account clears over six years. — [EFV](https://www.efv.admin.ch/en/debt-brake-fp)
- Chile IMF: large buffers have opportunity costs; recommend 5-7% GDP band. — [IMF Chile 2023](https://www.imf.org/-/media/files/publications/cr/2023/english/1chlea2023004.pdf.md)

### Inferences
- Design options for a no-debt ABM: (1) B_t = k_t*R_smooth + lambda*(S_{t-1} - S*) with lambda about 1/3 per year (matches 3-year correction), S* = cap x spending (US 10% analogue); (2) Norway style B_t = r*S_{t-1} + flow; (3) cap with release. Option 1 prevents hoarding explicitly. These parameters are my suggestions, not sourced.

### Gaps
- No source reports a typical speed of drawdown of excess balances in practice; none found for US states.

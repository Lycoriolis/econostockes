# Customer capital and demand stickiness as a cause of firm survival and growth (for a monthly ABM)

Method note: full texts of FHS (2016), Lengnick (2013), Gourio-Rudanko (NBER conf. draft), Einav et al. (2021), Dosi et al. K+S (2014 WP) and Schasfoort et al. (2017) were downloaded and read (pdftotext); other items are from search abstracts only and flagged. No figure below is invented; unverified items are in Gaps.

## 1. Evidence on customer capital (FHS 2016, Gourio-Rudanko 2014, Arkolakis, Drozd-Nosal, Einav et al.)

### Takeaway
Entrants are small because of a demand deficit, not cost: a new plant sells ~41% of what an old plant sells at the same price, and the gap closes over 15+ years. Demand capital depreciates at ~19-20% per year and is built mainly by a firm's own past sales (and price cuts), not by age. In the best-fit models customers explain ~80% of cross-merchant sales variation.

### Cited Findings
- Entrants have equal or slightly higher physical productivity (TFPQ) than old plants, but idiosyncratic demand 59% lower: at the same price a new plant sells 41% of an old (>15 yr) plant's output (e^-0.892 = 0.409); young plants 62%, 10-14 year plants 68%. Sample: US commodity-like manufacturing (e.g., ice, boxes, concrete). — [FHS 2016, Economica 83:91-129](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/Economica_FHS_January_2016.pdf)
- FHS demand-stock law of motion: Z_t = (1-d) Z_{t-1} + (1-d) R_{t-1}, where R is lagged sales (revenue); demand shifts as (stock)^c, with price elasticity g. d=0 is cumulative learning-by-doing; "word of mouth". — same source
- FHS estimates (5-year time step): c (elasticity of demand to stock) = 0.919 (s.e. 0.025); price elasticity g = 1.62 (0.07); depreciation d = 0.646 (0.043) per 5 years = about 19% per year ((1-0.188)^5 = 0.354); persistence of exogenous demand shocks 0.062 (not significant). Cumulative-learning variant (d=0): c=0.603, g=1.50, shock persistence 0.64. — same source (Table 3)
- Subsample: local products c about 0.90, depreciation about 21%/yr; concrete about 12%/yr. A 10% price cut raises current revenue about 6% (full sample) and next year's demand about 3% (local) or 6% (concrete). A 10% bigger demand stock = 9% more units sold at given price. — same source
- Share of growth gap explained: the endogenous accumulation component explains the entire 56 log-point demand gap between young and old plants and the entire 28 log-point gap between medium-aged and old plants; "accumulation by being" (age alone, exogenous) accounts for virtually none. Utilization differences explain only about 10% of the gap. — same source
- Exit/selection: part of the apparent convergence is selection; ~33% exit among single-unit young plants; surviving medium-age single-unit plants still have a 13% demand deficit. — same source
- Published abstract: active accumulation through past production decisions dominates passive age effects. — [NBER w17853](https://www.nber.org/papers/w17853)
- Gourio-Rudanko (RES 2014, 81:1102-1136): search-theoretic firm dynamics; customer base is a slow state variable; relationships persist until an exogenous separation shock; firms pay selling expenses to acquire customers. Calibration (annual period): customer-base depreciation delta_n = 0.20 per year (taken from Hall 2008), productivity persistence 0.72, discount 0.95, matching function curvature gamma=0.14, coefficient xi=1.15, sales-cost scale kappa=107.4, targets: marketing = 4% of GDP, markup 10%, one hour per week of customer search. — [conference draft PDF](https://conference.nber.org/confer/2010/EFGf10/Gourio_Rudanko.pdf); [NBER w17191 abstract](https://www.nber.org/papers/w17191)
- Einav-Klenow-Levin-Murciano-Goroff (NBER w29561; Visa card data US 2016-19): customer counts account for about 80% of sales variation across merchants/stores/time; top 1% growing and shrinking merchants make up about 70% of annual customer/sales reallocation. Their model: elasticity of substitution theta=3, marketing-labor elasticity gamma=1.25 (customer share of sales elasticity = [(theta-1)/(gamma-1)] / [(theta-1)/(gamma-1) + theta-1] = 8/10 = 80%), cost of reaching +1 pp of customers = 0.34% of revenue for average firm, quality step 6%, expanding firms' sales grow ~29% and contracting shrink ~29% per success/failure. — [NBER w29561](https://www.nber.org/system/files/working_papers/w29561/w29561.pdf)
- Arkolakis (JPE 2010): marginal cost of reaching an additional consumer rises with penetration; firm enters if profitable to reach one consumer, so most firms are small with few consumers (abstract only). — [NBER w14214](https://www.nber.org/papers/w14214)
- Drozd-Nosal (AER 2012): producers search for customers, marketing overcomes search friction, long-lasting relations; explains low short-run vs high long-run elasticity of trade flows (abstract only). — [Minneapolis Fed](https://minneapolisfed.org/research/staff-reports/understanding-international-prices-customers-as-capital)

### Inferences
- A monthly law of motion fitting the evidence: S_t = (1-delta) S_{t-1} + (1-delta) * sales_{t-1}-type accumulation with delta approx 0.016-0.02 per month (19-20%/yr => 1-(0.81)^(1/12) = 1.7%/month). Dimensional caution: FHS's "stock" is in logs/elasticity form (demand ~ Z^0.9), so with c near 1 demand is roughly proportional to past discounted sales.
- Because the gap is explained by the firm's own accumulation, a new firm should start with a small customer base and gain only via its own sales and price cuts (not by simply aging).
- Convergence on the order of 10-15+ years with 19%/yr depreciation implies slow growth of a base; at monthly steps in a 1-worker-firm model the base should be treated as the dominant state variable.

### Gaps
- Exact fraction of the young-firm growth gap in FHS beyond "essentially all demand" (the 56 and 28 log points) is model-based; no external replication found.
- Gourio-Rudanko's separation rate on a monthly basis not extracted; only delta_n=20%/yr.
- Arkolakis and Drozd-Nosal parameters not read (abstracts only).

## 2. Customer switching/retention rates

### Takeaway
No reliable primary monthly churn figure for households was found. Reliable anchors are the 12-20%/yr customer-base depreciation (FHS, Hall/Gourio-Rudanko); the household-panel literature finds households spread spending over several stores, with loyalty weak at store level and stronger at category level. B2B relationships are long (decade-scale averages in surveys).

### Cited Findings
- Customer base depreciation 20%/yr (Hall 2008, used by Gourio-Rudanko); 19%/yr FHS full sample; 12%/yr concrete. See section 1.
- St. Louis grocery swipe-card data over 53 weeks: most shoppers used about six grocery stores; loyalty is to product categories more than a single store. — [WashU Olin news](https://olin.wustl.edu/about/news-and-media/news/2018/02/olin-study-shows-most-consumers-visit-multiple-grocers-for-different-products.php)
- Scanner-panel study (1,438 households, 21 stores, Missouri 1986-88): loyalty defined as >50% of purchases in one chain; sociodemographics matter little for switching (orange-juice IRI panel: very few loyal consumers). — [HEC/HAL abstract](https://hal-hec.archives-ouvertes.fr/hal-00457601v1) (abstract-level snippet only)
- Buyer-supplier surveys: average relationship of about 11 years in a sample of 400+ pairs (Cannon & Perreault 1999, cited in NY Fed paper); separation hazard falls with relationship age; a six-year relationship trades 21% more at peak year 3 than year 1. — [NY Fed SR 896](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr896.pdf); [Monarch & Schmidt-Eisenlohr](https://maxwell.syr.edu/research/article/longevity-and-the-value-of-trade-relationships)
- Marketing-blog figures (5-7%/yr supermarket churn, 5.5% consumer goods/retail) are unsourced vendor numbers; treat as low-quality. — [Mind.ua](https://mind.ua/en/publications/20259152-customer-churn-rate-in-retail-chains-strategies-for-achieving-the-optimal-level), [Stripe](https://stripe.com/en-ca/resources/more/what-is-an-average-churn-rate-here-is-how-to-figure-it-out)

### Inferences
- Defensible calibration bracket for a "customer departs" rate: about 1.5-2%/month for sticky relationships (matching 19-20%/yr), with much higher store-level switching for households that split purchases (selected by a price-search rule below).

### Gaps
- No peer-reviewed annual household switching probability for grocery/services found; no B2B monthly churn. Would need Nielsen/IRI Markov analyses (not retrieved).

## 3. Search-and-matching goods-market models

### Takeaway
In these models a firm's sales rate equals capacity times a matching probability f(x) < 1 depending on tightness (visits / capacity); customer base is a slow state (Gourio-Rudanko) or demand shifts propagate through search (Bai et al.). Few ready monthly parameters.

### Cited Findings
- Michaillat-Saez (QJE 2015): household visits v sellers; one unit sold with probability f(x) where x = visits/capacity; not all capacity is sold, not all visits succeed; each visit costs rho in services; fixed prices give idle capacity so demand shocks move employment. — [NBER w18826](https://www.nber.org/papers/w18826); full text [here](https://www.nber.org/system/files/working_papers/w18826/w18826.pdf)
- Bai, Rios-Rull, Storesletten (RES; NBER w32169): search friction between producers and consumers means shopping time raises measured TFP; demand shocks look like technology shocks; identified using shopping time data. Variance shares differ across versions (47% of output variance in one draft, over 95% in the 2011 WP). — [NBER w32169](https://www.nber.org/papers/w32169)
- Gourio-Rudanko: sales cost parameter and matching function (gamma 0.14, xi 1.15; see section 1).

### Inferences
- A simple per-firm matching sale rate f = visits to the firm / capacity, capped at 1, is the natural analogue of the current price = total spending / total goods rule.

### Gaps
- Petrosky-Nadeau-Wasmer parameters and Michaillat-Saez monthly matching parameters not retrieved.

## 4. How ABMs implement stickiness (exact rules and parameters)

### Takeaway
Three rule families: (a) fixed trading-partner links with occasional price/rationing-driven replacement (Lengnick); (b) sample a few firms, stick to previous with probability depending on price gap (Schasfoort et al., Caiani-style); (c) market-share replicator dynamics (Dosi K+S).

### Cited Findings
- Lengnick (2013, JEBO 86:102-120; 1000 households): each household has exactly n = 7 type-A (consumption) trading links; month = 21 days, goods bought daily. Monthly updating, in random order: with probability psi_price = 0.25 a household picks one random existing supplier and one random non-supplier (non-supplier chosen with probability proportional to firm size in employees); if the new firm's price is at least a fraction xi (symbol lost in extraction; Table 1 shows 0.01) lower than the existing, the link is replaced. If demand-constrained: with probability psi_quant = 0.25 the household drops one rationed supplier (chosen proportional to rationing) and replaces it with a new one. Robustness: fewer than 5 links breaks self-organization; 5+ gives quasi-equilibrium; above 15 slightly negative for labor. Resulting firm demand is "negatively correlated with its price and with its failure to satisfy past demand." Table 1 also: alpha=0.9 consumption propensity, phi bounds 1.025/1.15. — [Lengnick 2013 PDF](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf) (Note: Greek symbol-to-value mapping in Table 1 partially garbled in my extraction; psi_price=psi_quant=0.25 and n=7 are explicit in the text.)
- Schasfoort, Godin, Bezemer, Caiani, Kinsella (2017; Caiani et al. 2016 lineage): demand agent observes a random subset of suppliers of size chi (information asymmetry); chi = 5 (consumption goods), 3 (capital goods), 10 (deposit, credit, labour). Picks best price; if it has a previous supplier it sticks with probability (1 - theta), theta = function of intensity of choice epsilon and relative price gap (p_chi - p_k)/p_chi (exponential form; sign convention garbled in extraction); epsilon (consumption and capital goods) = 1.50515; deposit/credit/interbank epsilon = 2.00687. If preferred supplier is out of stock, takes next best price. — [Schasfoort et al. SOM 2017-010](https://www.rug.nl/feb/research/som-research-reports/som-research-reports-2017/17010-GEM-def-versie-3.pdf)
- Dosi et al. K+S (JEDC 2010; Dosi-Napoletano-Roventini-Treibich 2014/17): market share f_j,t = f_j,t-1 * (1 + chi * (E_j - Ebar)/Ebar), competitiveness E_j = -omega1 * p_j - omega2 * l_j (price, and unfilled demand l_j); benchmark chi = 1, omega1 = omega2 = 1; markup coefficient 0.04; experiments chi = 0.95 (weak) vs 1.05 (strong market selection). Entry/exit when market shares near zero and/or net worth negative. — [OFCE WP2014-19](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-19.pdf); [LEM 2014/21](https://www.lem.sssup.it/WPLem/2014-21.html)
- Delli Gatti et al. BAM (Macroeconomics from the Bottom-up, Springer 2011): bottom-up adaptive macro with goods, labor and credit markets (book-level description only). — [Springer](https://www.springer.com/gp/book/9788847019706)

### Inferences
- Rule (a) matches the user's need most directly: a fixed partner list gives a firm a persistent customer base; switch probability 0.25 per month tied to a price gap and rationing.
- Rule (c) is a market-share state with memory: share multiplies by (1 + chi*relative competitiveness). With chi near 1 it adjusts fast; for stickier demand a smaller chi (an assumption, not a sourced value) would be needed.

### Gaps
- Exact visit counts and loyalty parameters for Delli Gatti et al. (2005/2011 BAM) and Assenza et al. (2015) and the Caiani et al. (2016) consumer rule were not retrieved (search snippets only); do not cite numbers for these. Lengnick's xi value should be confirmed in the paper before use.

## 5. What stickiness does to firm revenue variance and survival

### Takeaway
No source found that directly quantifies revenue variance or survival with versus without stickiness in an ABM. Indirect evidence: Lengnick says link rationing/price rules make firm demand depend on past price and rationing; FHS shows demand capital is slow-moving and explains young-firm gaps; Einav shows heavy tails (top 1% make 70% of reallocation).

### Cited Findings
- Lengnick: with fewer than 5 trading links the goods market fails to self-organize (unsatisfied demand large); with 5+ it nears equilibrium — stickiness plus enough information supports stability. — [Lengnick 2013](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)
- FHS: shocks to demand are mostly endogenous accumulation; exogenous demand shock persistence small (0.06 over 5 years), so demand differences are driven by accumulated customers. — FHS PDF above.
- Einav et al.: 80% of sales variation is customer count; reallocation concentrated in tails. — NBER w29561.

### Inferences
- (Pure reasoning, not sourced) With independent monthly redrawing, revenue autocorrelation is ~0; with customers leaving at rate s per month, firm customer count is AR(1) with coefficient (1-s), so revenue innovations accumulate: variance of the customer base grows by up to 1/(1-(1-s)^2), and a firm's revenue shock is a slow-moving, persistent one that raises long-run size dispersion while smoothing month-to-month noise. Recommend running this experiment in the model rather than relying on literature.
- Survival: young firms with a small base face the same fixed costs as old ones, so a base-building period raises early exit; this fits FHS (33% exit among young single-unit plants, demand deficit only slowly erased).

### Gaps
- No ABM paper located that reports revenue variance/survival with versus without links. Would require reading Lengnick's robustness section figures or simulating.

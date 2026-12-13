# Failed-bank resolution and new-bank entry, for a multi-bank econostockes

Scope: how real failed banks are resolved (US FDIC, EU BRRD/SRMR), Lehman versus rescued firms, how new banks enter, merger rates, and how macro ABMs replace failed banks. Each section separates **evidence** (Cited Findings) from **modelling choices** (Inferences). Monetary units are nominal USD/EUR/GBP of the period stated.

## 1. Resolution tools and how often each is used (US 2008–2013, EU BRRD)

### Takeaway
In the US crisis of 2008–2013 almost every failed bank was sold over a weekend to a healthy bank through a purchase and assumption (P&A): 463 of 489 failures. Only 26 were paid off and liquidated, and bridge banks were used 3 times. The FDIC lost about 19% of failed-bank assets excluding WaMu, with a median of about 24% per bank. The EU's BRRD instead requires shareholders and creditors to absorb losses of at least 8% of total liabilities and own funds before the resolution fund may contribute, and caps that contribution at 5%.

### Cited Findings
**US FDIC, 2008–2013 (Crisis and Response: An FDIC History, ch. 6)**
- 489 banks failed in 2008–2013, holding $686 billion of assets. Failures per year were 24 (2008), 139 (2009), 159 (2010, the peak), 92 (2011), 51 (2012) and 24 (2013). WaMu ($307bn, Sept 2008) was the largest failure in FDIC history and IndyMac ($30bn, July 2008) the costliest, at $12.4bn — [FDIC Crisis and Response ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Counts by resolution type over 2008–2013 (Table 6.3) — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf):
  - Loss-share P&A: 304 banks, $312.1bn of assets.
  - Other whole-bank P&A (≥90% of assets passed to the acquirer, no loss share): 78 banks, $12.9bn.
  - Other P&A (basic P&A, loan pools and other combinations): 80 banks, $38.4bn.
  - WaMu, a whole-bank P&A with no loss to the fund: 1 bank, $307bn.
  - Payout or DINB (deposit insurance national bank): 26 banks, $15.9bn.
  - Total P&A: 463 of 489 banks, or 94.7%.
- Excluding WaMu, loss-share deals resolved 62% of failed banks and 82% of failed-bank assets. Loss share went from 2 deals in 2008 to 91 in 2009, and from 2009 to 2011 outnumbered all other methods combined. The FDIC stopped offering loss share as a standard option in 2013 — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Loss to the Deposit Insurance Fund as cost over assets, estimates as of year-end 2016 (Table 6.4). Each line gives the asset-weighted mean, then the simple mean and median per bank — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf):
  - All 489 failures: total cost $72.7bn; 10.6% weighted including WaMu, 19.2% excluding WaMu; mean 24.9%, median 23.6%.
  - Loss-share P&A: 18.2% weighted; mean 22.3%, median 21.6%; cost $56.8bn.
  - Other whole-bank P&A: 16.8% weighted; median 23.4%.
  - Other P&A: 24.3% weighted; mean 33.9%, median 34.1%.
  - Payout or DINB: 27.4% weighted; mean 33.2%, median 34.7%.
  - The FDIC warns of selection bias: the method chosen depends on how bad the bank was.
- Condition at failure: whole-bank P&A banks had a mean equity-to-assets ratio of 1.3% and a noncurrent-loan rate of 12.7% at their last Call Report — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Loss-share mechanics: the FDIC usually reimburses the acquirer 80% of losses on covered assets (mainly commercial and commercial real estate loans) for a fixed period — [FDIC Supervisory Insights, Summer 2010](https://www.fdic.gov/regulations/examinations/supervisory/insights/sisum10/sisummer2010-article01.html). By end-2016 the FDIC had paid $29.5bn in loss-share payments of an expected $31.4bn, 55% of the loss-share cost. The rest of the cost came from acquirers' bid discounts, which totalled $30.1bn. The FDIC estimates loss share saved $42bn, or 13.6% of assets, compared with payouts — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Least-cost test: the FDIC must by law accept the bid that costs the insurance fund least, with a systemic-risk exception — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Bridge banks are temporary national banks run by the FDIC, exempt from capital requirements and normally limited to 2 years. They were used only 3 times in 2008–2013: IndyMac, which suffered a run of almost $3bn after the bridge opened, and two bankers' banks in 2009 — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- From November 2008, non-banks were allowed to bid. 18 private-equity groups bought 60 failed banks (12% of failures), holding $84bn of assets, and brought $5.6bn of capital into the industry — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- The FDIC's three basic methods historically are P&A, deposit payoff and open-bank assistance. Loss share was first used in 1991 — [FDIC Resolutions Handbook](https://fdic.gov/bank-failures/resolutions-handbook.pdf); [FDIC Managing the Crisis](https://fdic.gov/bank/historical/managing/documents/history-consolidated.pdf). Open-bank assistance had zero count among the 489 resolutions of 2008–2013. The largest banks were helped through "systemic risk exceptions" (chapter 3 of the same history), not through ordinary resolutions — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)

**EU BRRD (Directive 2014/59/EU) and the SRM**
- Article 44(5): the resolution financing arrangement may contribute only after shareholders and creditors have absorbed losses or converted claims of "not less than 8% of the total liabilities including own funds", and its contribution may not exceed 5% of total liabilities including own funds — [BRRD Art. 44](https://www.legislation.gov.uk/eudr/2014/59/article/44)
- Article 44(2) excludes from bail-in covered deposits (insured up to the coverage level), secured liabilities, client money, interbank liabilities under 7 days, payment-system liabilities under 7 days, and employee, tax and critical-supplier claims. Deposits above the coverage level can be bailed in — [BRRD Art. 44](https://www.legislation.gov.uk/eudr/2014/59/article/44)
- The resolution tools are sale of business, bridge institution, asset separation and bail-in. They can be combined, but asset separation may only be used together with another tool — [BRRD Title IV ch. IV](https://legislation.gov.uk/eudr/2014/59/title/IV/chapter/IV/adopted)
- MREL for G-SIIs is at least 8% of total liabilities and own funds (or 27% of RWA under a formula). Top-tier banks face the highest of 13.5% of RWA, 5% of leverage exposure and 8% of total liabilities and own funds — [legislation.gov.uk Art. 45b](https://legislation.gov.uk/eudr/2014/59/article/45b/data.pdf); [Norton Rose Fulbright, BRRD II](https://www.nortonrosefulbright.com/en/knowledge/publications/e028894f/banking-reform-updater-bank-recovery-and-resolution-directive-ii). The EU's 2026 crisis-management reform changes MREL and deposit-insurance rules, so check the current text before relying on these figures — [Clifford Chance, Apr 2026](https://www.cliffordchance.com/content/dam/cliffordchance/briefings/2026/04/new-eu-rules-on-bank-crisis-management-and-deposit-insurance-part-1.pdf)
- Banco Popular (7 June 2017) was the first SRB case. The ECB declared it failing or likely to fail on 6 June because of a liquidity run. The SRB wrote down shares and AT1, converted Tier 2 into new shares, and sold those shares to Santander, the only bidder, for €1. Depositors and senior creditors were untouched — [SRB press release](https://www.srb.europa.eu/en/node/315); [EBA](https://www.eba.europa.eu/publications-and-media/press-releases/eba-acknowledges-notification-resolution-action-taken-srb-and). Shareholders lost about €4.2bn, and Santander raised €7bn of new equity in July 2017 — [Yale YPFS](https://newbagehot.yale.edu/node/374)

### Inferences
- Modelling choice: if econostockes aims at "realistic", the default failure path should be a P&A in which a healthy bank takes the deposits and good loans. Payoff and liquidation should be the fallback when no bank can take them. That fallback was about 5% of US cases in 2008–2013.
- Modelling choice: the existing econostockes rule (cancel shares, bail in money holders pro rata, give them new shares) is in substance the BRRD bail-in tool with no deposit-insurance exclusion. It is close to what Caiani et al. (2016) do (section 4). Real bail-in protects insured deposits and wipes out equity and junior debt first. If the model has no bonds, any bail-in falls on deposits, which is closer to Cyprus 2013 than to Popular. That is a known simplification worth stating.
- Parameter candidate: a resolution-cost wedge of 20–35% of assets, from the median FDIC loss rates of 21.6–34.7% by method. It gives "assets the acquirer will not pay for", or "the receivership's recovery shortfall". Exact money accounting needs that wedge to be an explicit transfer or a write-off, not money lost from the books.
- Loss share is how the insurer gets an acquirer to take bad loans. Without an FDIC agent the model may not need it, but it is the real-world mechanism for a treasury dial: "the treasury takes 80% of losses on transferred loans".

### Gaps
- I did not pull open-bank-assistance counts for the 1980–1994 crisis, nor exact BRRD/SRB resolution counts after 2016. Beyond Popular, the main SRB decisions are no-resolution and national-insolvency cases, such as the Veneto banks and ABLV in 2017–2018. These were not fetched.
- Loss rates for 2023 failures (SVB, Signature, First Republic) were not fetched.

## 2. What happens to borrowers and depositors of a failed bank

### Takeaway
In a P&A the acquirer takes over deposits (usually all of them in a whole-bank deal, at least the insured ones), and loans either move with them or stay in the receivership. Loans are not called because the bank fails. The receivership keeps collecting them and sells them later, often at deep discounts. Uninsured depositors in a payoff become receivership creditors who are paid as assets are sold.

### Cited Findings
- In a basic P&A the acquirer takes deposits, cash and low-risk assets. In a whole-bank P&A it takes essentially all assets "as is". In a loss-share P&A it takes more assets and the FDIC shares losses on them — [FDIC ch. 6, Table 6.2](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- If the acquirer takes only insured deposits, the FDIC must determine each depositor's insurance status and pay uninsured depositors "to the extent that funds become available" from the receivership — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- In a payout, all customer relationships are lost. Unless a DINB or paying agent is set up, insured depositors lose access briefly: checks are usually mailed by Monday or Tuesday after a Friday failure, uncleared checks are returned, and scheduled automatic payments are not executed. Loans cannot be originated in a DINB and stay in the receivership — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Retained loans: the FDIC held over $50bn of loans in receiverships in 2008–2013. Bids for performing loans in the crisis were 30–50 cents on the dollar, against near par in good times. Bulk sales of $10.6bn of retained assets had a 49% loss rate. Receiverships stayed open a year or more — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- The FDIC's goal was to market 90% of the book value of a failed bank's marketable assets within 90 days of failure — [FDIC ch. 6](https://www.fdic.gov/bank/historical/crisis/chap6.pdf)
- Under BRRD, deposits above the coverage level are bail-inable and covered deposits are not — [BRRD Art. 44](https://www.legislation.gov.uk/eudr/2014/59/article/44)

### Inferences
- Modelling choice for econostockes: on failure, move the failed bank's loan book to the acquirer at a discount, so borrowers keep their contract terms and schedule. Calling loans has no empirical support as the norm. It would also create an artificial credit crunch that the owner might wrongly read as a causal effect of failure.
- If no acquirer exists, a "receivership" agent (or the treasury) holds the loans and collects repayments. Proceeds go to depositors pro rata over time, which reproduces the FDIC's "paid as funds become available".
- The main real disruption for depositors is a short loss of access plus losses above the insured limit. With monthly steps, access is lost for less than one step, so only the haircut matters.

### Gaps
- I did not fetch the FDIC "Borrower's Guide" for detail on line-of-credit treatment. Acquirers can refuse undrawn commitments; this is unconfirmed.

## 3. Lehman versus Bear Stearns versus the 2008 recapitalisations

### Takeaway
Lehman filed for Chapter 11 on 15 September 2008 without a rescue. Third-party creditors ended up recovering about 21–26% in present value terms, or about 31% nominal by the 16th distribution. Later trust filings put LBHI senior unsecured near 47% nominal. Six months earlier Bear Stearns had been sold to JPMorgan with about $29bn of Fed financing for its illiquid assets. Weeks after Lehman, the US and UK recapitalised banks broadly (TARP CPP: $204.9bn into 707 institutions).

### Cited Findings
- Lehman claims and recoveries — [NY Fed Liberty Street, Jan 2019](https://libertystreeteconomics.newyorkfed.org/?p=299):
  - Allowed third-party claims were $362bn under the 2011 plan, later estimated at $304–312bn.
  - The plan estimated $84bn of recoverable assets, $75bn after expenses, a recovery of about 21%.
  - By the 16th distribution over $126bn had been paid, of which about $94bn went to third parties.
  - The third-party recovery was about 31% nominal, or 21–26% in present value.
  - LBHI general unsecured creditors were first estimated at 6% and reached 45%.
  - LBSF creditors recovered 40%. The broker-dealer LBI's customers under SIPA got 100%, almost $190bn.
  - Bond prices implied a recovery of about 30% on filing day and 9% a month later.
  - The historical senior-unsecured recovery for 1982–1999 was about 56%, or 59% for financials.
- Later Lehman trust filings (March 2025, 30th distribution) estimate end-of-case recovery of about 46.9% for senior unsecured (Class 3) and about 43.9% for general unsecured (Class 7). Cumulative distributions are $129.4bn, of which $96.4bn went to third parties — [LBHI Plan Trust 8-K, 2025](https://www.sec.gov/Archives/edgar/data/806085/000119312525066489/d933023dex991.htm)
- Why no rescue, two contested views:
  - Bernanke said Lehman's available collateral "fell well short" of what a Fed loan of sufficient size would need, and later said the Fed lacked legal authority.
  - Ball (NBER w22410) finds no record that the Fed examined collateral adequacy before the bankruptcy, and argues it had the authority, so the decision was a choice rather than a constraint. Political aversion to bailouts after Bear is one motive he discusses.
  - A Barclays acquisition was tentatively agreed but held up at the last minute by UK regulators.
  - Sources: [NBER w22410](https://www.nber.org/papers/w22410.pdf); [VoxEU/CEPR summary](https://cepr.org/voxeu/columns/fed-and-lehman-brothers-new-narrative)
- Bear Stearns (March 2008): FRBNY created Maiden Lane LLC, which bought about $30bn of Bear's assets with a roughly $29bn FRBNY loan and a $1bn subordinated JPMorgan loan, under Section 13(3), to support JPMorgan's acquisition — [Federal Reserve History](https://federalreservehistory.org/essay/support-for-specific-institutions)
- TARP Capital Purchase Program: 707 institutions in 48 states received $204.9bn. Treasury had recovered $226.8bn as of February 2020 — [Treasury CPP overview](https://home.treasury.gov/data/troubled-assets-relief-program/bank-investment-programs/cap/overview); [Yale YPFS CPP](https://newbagehot.yale.edu/docs/us-capital-purchase-program-cpp)
- UK Recapitalisation Scheme announced 8 October 2008: £50bn in two £25bn tranches. Users were Lloyds TSB, HBOS and RBS, with peak use about £37.8bn. Roughly £37bn was invested in LBG and RBS in 2009 — [Yale YPFS UK scheme](https://newbagehot.yale.edu/docs/uk-bank-recapitalisation-scheme); [ONS interventions 2007–2016](https://www.ons.gov.uk/methodology/methodologicalpublications/specificmethodology/economy/articles/ukgovernmentinterventionsinthefinancialsector2007to2016)

### Inferences
- Modelling choice: the "Lehman" path in econostockes is liquidation with a creditor recovery rate. A recovery of about 20–30% in present value is the Lehman-specific anchor, with 30–47% nominal over about 15 years. Insured bank depositors in FDIC resolutions do far better (100% insured). For a model where money holders are the creditors, the recovery rate is effectively 1 minus the resolution-cost wedge.
- The treasury dial maps onto three real regimes:
  1. Off: the Lehman path.
  2. Assisted sale: Bear or FDIC loss share, where the treasury absorbs part of losses on the transferred loans.
  3. Open-bank recapitalisation: TARP or UK, where the treasury buys new shares and equity survives, diluted.
- The Lehman–Ball debate itself argues for making rescue a policy dial rather than a mechanical rule. In the real case it was discretionary.

### Gaps
- I did not fetch the Valukas examiner's report (2010). Its findings, such as Repo 105 and valuation issues, are not cited here.
- Bear's sale price (initially $2 per share, raised to $10) is from memory and not fetched. Verify before use.
- I did not fetch the post-bankruptcy sale of Lehman's North American broker-dealer to Barclays.

## 4. Bank entry: de novo rates, capital, profitability, drivers; how ABMs replace failed banks

### Takeaway
US de novo entry averaged over 100 banks per year in 2002–2008 and collapsed to about 3 per year after 2010, with zero in 2012. Entry tracks profitability, net interest margin and local mergers. Regulators require an 8% Tier 1 leverage ratio for 3 years, extended to 7 in 2009–2016. De novos are unprofitable for years and reach established-bank ROA around year 11. Macro ABMs differ: Riccetti et al. replace each failed bank one-for-one with capital taken from households, Dosi et al. have the government recapitalise, and Caiani et al. bail in depositors.

### Cited Findings
**Real entry**
- New-bank formation averaged about 100 per year since 1990, and over 100 per year in 2002–2008. It fell to about 3 per year after 2010: 4 in total in 2011–2013, 0 in 2012, and 1 in 2013. The previous low was 28 and 25 in 1993–94. From 2007 to 2013 independent commercial banks fell by 836 (14%), and weak entry explains more than two-thirds of that — [Richmond Fed EB15-03](https://www.richmondfed.org/-/media/RichmondFedOrg/publications/research/economic_brief/2015/pdf/eb_15-03.pdf)
- Drivers of entry — [Richmond Fed EB15-03](https://www.richmondfed.org/-/media/RichmondFedOrg/publications/research/economic_brief/2015/pdf/eb_15-03.pdf); [Adams & Gramlich, FEDS 2014-113](https://www.federalreserve.gov/econresdata/feds/2014/files/2014113r1pap.pdf):
  - Entry is likelier in fast-growing, profitable markets.
  - Adams and Gramlich attribute up to about 80% of the post-crisis entry decline to low rates (a thin net interest margin) and weak demand. Their model would still predict almost no entry at 2006 margins, so other factors matter too.
  - In 2009 the FDIC extended the period of higher capital and more frequent exams for new banks from 3 to 7 years.
- Most of the decline, 75% or more, would have happened without post-crisis regulation — [Adams & Gramlich via search summary of FEDS 2014-113](https://www.federalreserve.gov/econresdata/feds/2014/files/2014113r1pap.pdf). Kansas City Fed work points to technology as the primary driver — [American Banker](https://www.americanbanker.com/news/de-novo-applications-are-up-but-the-tide-isnt-turning-back). These are rival explanations, so treat the weights as uncertain.
- Since 1985 new federally insured institutions were chartered at an average 1.3% of existing institutions per year. Chartering is strongly cyclical, highest in expansions with strong bank profits, with lulls during and after recessions — [FDIC Quarterly 2014 Vol 8 No 2](https://fdic.gov/analysis/quarterly-banking-profile/fdic-quarterly/2014-vol8-2/article1.pdf)
- Exits also feed entry. In an average county the annual de novo entry probability is 1.64%, and with no local mergers it falls by 15.2%. Of 1,042 de novo community banks chartered in 2000–2008, 133 (12.8%) failed. In 2008–2015 de novos were 27% of failures but 14.3% of failure costs — [Lee & Yom, FDIC CFR WP 2016-03](https://www.fdic.gov/analysis/cfr/2016/wp2016/2016-03.pdf)
- DeYoung's life-cycle studies: new banks are unprofitable early but rarely fail then, because of large initial capital. Their capital cushion is high for the first 3 years, and their ROA approaches established banks' only around year 11. Failures cluster after the early years, once capital has been run down by growth — [Lee & Yom 2016, citing DeYoung 1999, 2000, 2003](https://www.fdic.gov/analysis/cfr/2016/wp2016/2016-03.pdf)
- Capital to charter: there is no fixed dollar minimum. The FDIC Statement of Policy expects initial capital to give a Tier 1 leverage ratio of at least 8% throughout the first 3 years, and the Fed requires the same for state member banks — [FedPartnership: capital requirements](https://fedpartnership.gov/bank-life-cycle/topic-index/capital-requirements). The ICBA says the FDIC believes starting a bank takes $15–30m; this is the ICBA's characterisation, not a rule — [ICBA](https://icba.org/denovo). Press reports call it a "$20 million starting line" — [PYMNTS](https://www.pymnts.com/?p=4208444)

**How ABMs handle failure and entry**
- Riccetti, Russo & Gallegati ("An agent based decentralized matching macroeconomic model", MPRA 42211, 2012; JEIC 10(2) 2015) — [MPRA 42211](https://mpra.ub.uni-muenchen.de/42211/1/MPRA_paper_42211.pdf):
  - A bank with net worth ≤ 0 defaults. Linked depositors lose a fraction (A+D)/D of deposits, i.e. a pro rata haircut.
  - A new entrant replaces it one-for-one, with initial net worth a multiple of the average goods price and its interest-rate component set to the mean across banks.
  - The money to fund entrants is subtracted from households' wealth, pro rata to wealth through the dividend term. If private wealth is not enough, the government steps in.
  - The simulated average fraction of banks defaulting per period is 1.2% (range 0–10%).
- Caiani et al. (2016, JEDC 69), "Agent based-stock flow consistent macroeconomics" — [paper PDF](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf):
  - A bank defaults when its net worth turns negative, and depositors bear the loss.
  - Deposits are cut until the capital ratio equals the 6% minimum, "similar to a bail-in process", with losses pro rata to deposits.
- Dosi et al. (2015, JEDC 52), "Fiscal and monetary policies in complex evolving economies" — [OFCE WP 2014-05](https://www.ofce.fr/pdf/dtravail/WP2014-05.pdf):
  - The number of banks is fixed and tied to the number of consumption-good firms.
  - A bank with negative net worth is bailed out by the government with fresh capital. The cost is the change in equity, with post-bailout equity a fraction of the smallest incumbent's equity, drawn from U[φ1, φ2], subject to the capital ratio.
  - Bailouts hit the public budget. The paper cites Laeven and Valencia (2008) for fiscal costs of crises above 50% of GDP in some cases.
- Schasfoort et al. (2017) extend Caiani et al. with an interbank market — [RUG SOM 17010](https://www.rug.nl/feb/research/som-research-reports/som-research-reports-2017/17010-GEM-def-versie-3.pdf)

### Inferences
- Modelling choice, causal entry: real entry responds to expected profitability (net interest margin, recent bank ROE) and to local exits. A rule such as "households fund a new bank when incumbents' 12-month return beats holding money" is the econostockes analogue. It extends the existing invest-in-shares rule to "invest in a new charter". The data say entry should be procyclical and should dry up after crises. Instant one-for-one replacement (Riccetti) does not do that, so it would hide the post-2008 consolidation pattern.
- Parameter candidates:
  - Minimum entry capital: an 8% equity-to-assets ratio on planned size, held for the first 36 months (or 84 months for the 2009–2016 regime).
  - Base entry hazard: about 1.3% of the bank count per year in normal times, near zero after a crisis.
  - Expect new banks to be unprofitable for several years, with ROA converging over about 10 years.
  - With 1,000–2,000 agents and a handful of banks, a per-year hazard means entry is rare. A threshold rule driven by returns may be more legible than a stochastic hazard.
- The three ABM templates map onto the three treasury-dial settings: households fund (Riccetti), bail-in (Caiani, the current econostockes default), and government recapitalises (Dosi). econostockes already does a Caiani-style bail-in that turns depositors into shareholders, which combines bail-in with "new owners".

### Gaps
- I found no authoritative "years to break even" figure beyond DeYoung's ROA convergence around year 11. Industry rules of thumb of about 3 years are unverified.
- The 2023–2026 de novo recovery counts were not retrieved. FDIC leadership mentions "growing interest", but I have no numbers.

## 5. Mergers and acquisitions among healthy banks

### Takeaway
Healthy-bank consolidation is much larger than failure as an exit channel: about 2–4.5% of US institutions per year merge voluntarily. Failures were below 0.1% per year in calm years and peaked at 2% in 2010.

### Cited Findings
- Unassisted mergers averaged 346 per year in 1985–2000 and 182 per year in 2001–2011. The three slowest merger years were 2009–2011 — [FDIC Community Banking Study 2012, ch. 2](https://www.fdic.gov/resources/community-banking/report/2012/2012-cbi-study-2.pdf)
- The unaffiliated merger rate was 2.3% of institutions per year in 1985–2011 and 3.3% per year after 2011. Intra-company consolidation fell from 1.5% to 0.6% per year — [FDIC Community Banking Study 2020, ch. 2](https://www.fdic.gov/resources/community-banking/report/2020/2020-cbi-study-2.pdf)
- Voluntary attrition was 3.4% per year in 1986–1992, above 4.5% every year in 1993–2001 (after interstate-branching liberalisation), and 3.3% per year in 2002–2013. Failure rates were 0.3–3.2% per year in 1986–1993 and never above 0.1% from 1994 to 2007. They were at least 0.3% every year in 2008–2013 and peaked at 2% in 2010. 2,580 insured institutions failed in 1985–2013 — [FDIC Quarterly 2014 Vol 8 No 2](https://fdic.gov/analysis/quarterly-banking-profile/fdic-quarterly/2014-vol8-2/article1.pdf)
- Periods of high exit usually bring high entry, because laid-off bankers start new banks. The exit rate did not change much during the crisis, but its mix shifted from mergers to failures — [Richmond Fed EB15-03](https://www.richmondfed.org/-/media/RichmondFedOrg/publications/research/economic_brief/2015/pdf/eb_15-03.pdf)

### Inferences
- Modelling choice: voluntary mergers are optional for a first multi-bank version. With 3–5 banks, a 3% per year merger hazard is about one merger per 7–10 years per bank. Merger can also be the natural route for an acquirer in a P&A, which is effectively an assisted merger. A healthy-bank merger rule should not be added unless the owner wants concentration dynamics as an outcome.
- Calibration check for the model: in calm periods, failures should be well under 1% of banks per year, and crisis years can reach about 2%. Riccetti's simulated 1.2% average default rate per period is high next to this. Note that a period in his model is not a year.

### Gaps
- No EU merger-rate series was fetched.
- I did not check whether the US merger series counts holding-company-level or charter-level events consistently across the FDIC studies. The 2012 study also gives a 107-per-year figure for a different category.

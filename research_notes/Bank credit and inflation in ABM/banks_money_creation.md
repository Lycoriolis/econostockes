# Banks and endogenous money creation in agent-based and SFC macro models: design and parameters for a Stage-3 bank layer

Scope note: the target model has monthly steps, about 1,000–2,000 agents, whole-coin money that is currently exactly conserved, and a planned bank that creates money on lending and destroys it on repayment. Unless marked otherwise, every rate below is per model period, and the period is stated (Caiani et al. 2016 use quarters). Monthly conversions use (1+r)^(1/12)−1 for annual rates and (1+r_q)^(1/3)−1 for quarterly rates. They are my arithmetic, not values from the sources.

Source-access caveat: I extracted full texts of Caiani et al. (2016, JEDC) and Dosi et al. (2015, JEDC, OFCE WP version) and read their parameter tables directly. I could not retrieve full texts of Eurace (Raberto/Teglio/Cincotti), CATS (Assenza–Delli Gatti–Grazzini 2015), JAMEL code, Keen's Minsky, or Godley & Lavoie in this session. Statements about those come from abstracts and search summaries, or are flagged as background knowledge under Inferences and Gaps.

## 1. How established ABMs and SFC models encode banks, and the rules for granting loans and setting rates

### Takeaway
The two benchmark models I could verify encode credit in two different ways:
- **Caiani et al. 2016 (AB-SFC):** 10 banks; loans amortise over 20 quarters; the loan rate adjusts to the bank's capital ratio relative to the sector average; each application is rationed according to a logistic probability of default.
- **Dosi et al. 2015 (K+S):** 10 banks; total credit supply is capped at equity ÷ (capital requirement × fragility factor); the loan rate is a mark-up on a Taylor-rule policy rate, plus a premium for the borrower's credit-quality quartile.

In both, bank losses are absorbed first by equity, and then by depositors (bail-in) or the government (bail-out).

### Cited Findings

**BoE 2014 mechanism**
- The Bank of England states that most money in the modern economy is created by commercial banks making loans. It rejects two views: banks as intermediaries that lend out deposits, and a "money multiplier" on central-bank reserves. The amount of money depends on central-bank policy, mainly interest rates (and QE). — [BoE Quarterly Bulletin 2014 Q1, "Money creation in the modern economy"](https://www.bankofengland.co.uk/quarterly-bulletin/2014/q1/money-creation-in-the-modern-economy). Only the summary page was readable. The article's detail is in its PDF, which I did not fetch: repayment destroys money, and creation is limited by profitability and risk, by borrowers' demand, by regulation, and by policy rates.

**Caiani, Godin, Caverzasi, Gallegati, Kinsella & Stiglitz (2016), "Agent based-stock flow consistent macroeconomics: Towards a benchmark model", JEDC 69:375–408** ([Columbia preprint PDF](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf); [RePEc](https://econpapers.repec.org/RePEc:eee:dyncon:v:69:y:2016:i:c:p:375-408)). The model is open source in Java (JMAB, github.com/S120/jmab).

Agents and accounts:
- One period is a quarter: workers review their reservation wage "over the year (i.e., four periods)".
- 8,000 households, 10 banks, 1 central bank and 1 government. Firms start with 25 employees each: 1,000 workers in capital firms and 5,000 in consumption firms, i.e. 40 capital firms and 200 consumption firms by implication.
- Bank balance sheet: assets are loans, government bonds and reserves at the CB; liabilities are deposits of households and firms; net worth = assets − deposits.
- Settlement: a deposit transfer between banks moves reserves from the payer's bank to the receiver's bank.
- A loan creates a deposit for the borrower. If the borrower's deposit sits at another bank, reserves move as well.

Loan maturity:
- Loans run for η = 20 periods (20 quarters = 5 years ≈ 60 months) with constant-share amortisation, i.e. 1/20 of the principal is repaid each period.
- The authors criticise other ABMs (Delli Gatti et al. 2010, Riccetti et al. 2013, Dosi et al. 2012) for one-period loans, because those miss the maturity mismatch between deposits and loans.

Loan rate rule (eq. 3.12):
- The bank compares its capital ratio CR = NW/Loans with a common target CRT (last period's sector average).
- If CR < CRT, it sets the rate at the previous market average × (1 + FN). Otherwise it sets it at the previous market average × (1 − FN).
- FN is a folded-normal draw with expected value 0.0075.

Rationing rule (eq. 3.13):
- Debt service on the requested loan is ds = i·L + L/η.
- The single-period probability of default is logistic: PD = 1/(1 + exp((OCF − ς·ds)/ds)), where OCF is the firm's operating cash flow and ς is the bank's risk aversion.
- The bank computes the expected return over a payoff tree that includes collateral recovery: for consumption firms, the share recovered is discounted capital ÷ debt, with fire-sale haircut ι; capital firms have no collateral.
- It lends if the expected return is ≥ 0. Otherwise it offers the largest amount whose expected return is ≥ 0.
- ς was calibrated so that PD = 1% per period at steady state: ςc = 3.92 for consumption firms and ςk = 21.5 for capital firms. Sweeps tested ςc from 1 to 10 and ςk from 5 to 40.

Deposits and liquidity:
- Mandatory liquidity ratio (reserves/deposits) is 8%. Mandatory minimum capital ratio is 6%.
- Banks also aim at sector-average targets: initially CRT0 = 0.180 and LRT0 = 0.258.
- When liquidity is below target, a bank raises its deposit rate by a folded-normal step to compete for deposits. Below the mandatory 8%, it borrows cash advances from the CB.
- Reserves above target are used to buy government bonds.

Rates at steady state (per quarter):

| Rate | Per quarter | ≈ Per year | ≈ Per month |
|---|---|---|---|
| Initial loan rate | 0.0075 | 3.0% | 0.25% |
| Deposit rate | 0.0025 | 1.0% | 0.083% |
| Bond rate | 0.0025 | 1.0% | 0.083% |
| CB advance rate | 0.005 | 2.0% | 0.166% |

- The CB advance rate is the ceiling on deposit rates. Advances are repaid after one period.
- The CB pays no interest on reserves, and its profits go to the government.
- The steady-state inflation target is g_SS = 0.0075 per quarter, about 3%/yr.
- Steady-state bank net worth is set at β = 8% of bank assets.

Profit distribution:
- Banks pay out ρb = 0.6 of after-tax profits as dividends. Firms pay out 0.9.
- The tax rate is 0.18 for all sectors.
- Households own firms and banks in proportion to their wealth.

Bankruptcy:
- A consumption firm that defaults passes to its creditors, who try to recover loans through fire sales of its capital to households. Losses from capital firms fall entirely on banks.
- A bank fails when its net worth turns negative. Depositors are then bailed in: deposits are cut until the bank's capital ratio is back at the 6% minimum, with losses shared in proportion to deposit size.
- The number of firms and banks is held constant.

**Dosi, Fagiolo, Napoletano, Roventini & Treibich (2015), "Fiscal and monetary policies in complex evolving economies", JEDC 52:166–189** ([OFCE WP 2014-05](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)). This is the K+S model with heterogeneous banks.

Model size and lending rules:
- 50 capital-good firms, 200 consumption-good firms and B = 10 banks. Each Monte Carlo run is 600 periods.
- Footnote: empirical credit networks show about 1 bank per 15 firms (De Masi et al. for Italy and Japan).
- Credit supply rule (eq. 2): TC_k = NW_k,t−1 / [τb(1 + β·Lev_k,t−1)], with capital adequacy τb = 0.08 and buffer sensitivity β = 1. Lev is the accumulated bad debt ÷ assets.
  - With no bad debt, a bank can lend 12.5× its equity.
  - The authors note that this rule is procyclical and acts as an "automatic de-stabiliser".
- Firms are ranked by net worth ÷ sales and served in order until the bank's credit supply is used up. Firm–bank links are fixed.
- A loan-to-value ratio also caps each firm's borrowing.

Interest rates:
- Policy rate (Taylor rule, eq. 4): r_t = rT + γπ(π_t − πT) + γU(UT − U_t), with the condition γπ > 1.
  - Benchmark: inflation only, γU = 0.
  - Experiments: γπ = 1.1, γU = 1.1, rT = 0.025, πT = 0.02, and an unemployment target of 5%.
- Loan rate: base r_deb = (1 + µdeb)·r with µdeb = 0.30. A firm in credit quartile q pays r_deb·(1 + (q−1)·0.10).
- Deposit rate rD = 0. Bond rate = (1 + µbonds)·r with µbonds = −0.33.
- Ordering of rates: rD ≤ r_res ≤ r_bonds ≤ r ≤ r_deb.

Bank profit, failure and bail-out:
- Profit = loan interest + reserve interest + bond interest − deposit interest − bad debt. The tax rate is 0.10, and after-tax profit is added to net worth. The text I read mentions no separate bank dividend.
- A bank fails when NW < 0. The government then injects capital so that equity equals a fraction of the smallest incumbent bank's equity while still meeting the capital adequacy ratio. The bail-out cost counts toward the public deficit.

Policy findings:
- Stabilising the economy requires unconstrained counter-cyclical fiscal policy together with a dual-mandate (employment-targeting) Taylor rule.
- Austerity rules combined with an inflation-only Taylor rule are worse.

**Eurace (Cincotti, Raberto, Teglio)**
- The money stock is driven by firms' demand for loans, which supports credit money as endogenous. — [Teglio, Raberto & Cincotti, "The impact of banks' capital adequacy regulation on the economic system: an agent-based approach" (CoMSES listing)](https://catalog.comses.net/publications/577); [Springer chapter](https://link.springer.com/chapter/10.1007/978-3-642-21108-9_4)
- In 40-year simulations, letting banks run higher leverage boosts output in the short run but depresses it in the medium and long run. Stricter capital requirements cost output at first, but the cost fades and long-run GDP ends up higher. — same sources (search summaries; full text not read)
- A later Eurace paper sets differentiated capital requirements, with higher charges on speculative or mortgage lending than on lending for firms' investment. — [Raberto et al., JEEC revised, Univ. Genoa](https://iris.unige.it/bitstream/11567/897443/5/Rabertoetal_JEEC_revised.pdf) (not read in full)

**JAMEL (Seppecher)**
- Seppecher (2012, *Macroeconomic Dynamics*) is a stock-flow consistent ABM with endogenous money: bank credit to finance production creates all the money.
- The 2010 workshop version had a single, perfectly accommodating bank, which it later abandoned. The 2012 version is described as satisfying all credit demands.
- Seppecher & Salle (2018, JEDC) compare leaning-against-the-wind rules. A policy rule that responds to movements in firms' net worth significantly dampens credit cycles.
- Sources: [HAL hal-00661956](https://hal.univ-cotedazur.fr/hal-00661956/document); search summaries of [Macroeconomic Dynamics article](https://www.cambridge.org/core/journals/macroeconomic-dynamics) and [CoMSES "Stabilizing an unstable complex economy"](https://catalog.comses.net/publications/199957). These two summaries are partly inconsistent about whether lending is rationed, and the JAMEL source code would settle it.

**CATS family**
- Assenza, Delli Gatti & Grazzini (2015, JEDC 50:5–28) extend Delli Gatti et al. (2011) with two sectors, a capital-goods sector and a consumption-goods sector, that both borrow from banks. A crisis (a large slump followed by a long recovery) emerges from the interaction of the two sectors' financial conditions. — [EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:50:y:2015:i:c:p:5-28); [CoMSES](https://catalog.comses.net/publications/8631)
- Caiani et al. describe Assenza et al. (2015) as having multiple loans with a single "giant" bank. They describe Delli Gatti et al. (2010a) and Riccetti et al. (2014) as having single one-period loans. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf), p. 386

**arXiv 2208.11003 (Cao & Motsch, exchange model with bank and debt)**
- Random agent pairs exchange one dollar. An agent with zero money may borrow a dollar from a bank, but only "if the bank is not empty"; this is a collective debt limit.
- The bank never loses money: it converts its cash into debt.
- In the mean-field limit, a two-phase ODE dynamics appears. The equilibrium is unique and two-sided geometric, close to an asymmetric Laplace wealth distribution.
- The paper studies how the bank and the debt limit change the Gini index. The model has no interest rate.
- Source: [arXiv 2208.11003](https://arxiv.org/abs/2208.11003). A biased variant is [arXiv 2311.07851](https://arxiv.org/pdf/2311.07851).

**Minimal multi-bank money-creation model (Le Coz, Benzaquen & Challet, arXiv 2410.18145)**
- Constraints: reserves ≥ 1% of deposits, LCR liquid assets ≥ 50% of deposits, and leverage (own funds/assets) ≥ 3%, with banks targeting 4.5%.
- The liquidity coverage ratio (LCR), not the reserve requirement, is what binds. Banks end up holding excess liquidity of about 5–10% of assets. — [arXiv 2410.18145](https://arxiv.org/html/2410.18145v1)

### Inferences
- The model families fall into three groups:
  - Accommodating bank (early JAMEL): every loan request is granted.
  - Equity-capped credit supply (Dosi; Delli Gatti/CATS style): total loans ≤ equity ÷ capital requirement, rationed by a borrower ranking.
  - Case-by-case expected-return test (Caiani): probability of default from cash flow versus debt service.
- For a model where "a firm hires only if cash > average wage", the Caiani-style test translates naturally. A firm's OCF is its revenue minus its wage bill, and ds is interest plus principal on the requested loan. The bank grants the loan if the PD is acceptable.
- Godley & Lavoie (*Monetary Economics*, 2007; background knowledge, not fetched) treat banks in SFC models as accommodating: loans are supplied on demand, the loan rate is a mark-up over the bill/policy rate, and the deposit rate is a mark-down. Their models also check that the transaction-flow and balance-sheet matrices sum to zero. That check is exactly what this model's "money conserved" test becomes once money is created: ΔM = new loans − repayments − written-off defaults, plus or minus bank equity flows.
- Keen's Minsky models (background knowledge, not fetched) are aggregate ODE/Godley-table models. Credit is driven by firms' investment desire, a function of the profit rate, and debt-to-output ratios can explode, giving a Minsky debt-deflation crisis. They are useful as a qualitative pathology reference rather than a source of parameters.

### Gaps
- I could not read the Eurace capital-requirement parameter grid. From background knowledge, which I could not verify, Eurace uses a Basel-II-style maximum leverage, with loans ≤ equity/α and a sweep of α roughly between 5% and 15%.
- I could not access the CATS bank rules or parameters: the CESifo PDF was not retrievable.
- The JAMEL lending rule and parameters: the code is on GitHub (pseppecher/jamel) but I did not read it.
- Dosi et al. do not state the period length in the sections I read. Their rT = 0.025 and πT = 0.02 look like annual rates, but the period could be a quarter. Treat it as unconfirmed.

## 2. Typical parameter values, converted to monthly terms

### Takeaway
Credible defaults for this model are:
- capital ratio: 8% of risk-weighted assets as the Basel floor (10.5% with the conservation buffer), or 6–8% of total assets in ABMs;
- reserve requirement: 0% (US since 2020) to 1% (ECB), or 8% if treated as a liquidity ratio as in Caiani;
- annual rates: policy ≈ 2%, deposit ≈ 0–1%, loan ≈ 3%;
- bank payout: 60%;
- loan maturity: 5 years.

Several of these are modelling conventions, not empirical estimates.

### Cited Findings
- Basel III requirements: CET1 ≥ 4.5% of risk-weighted assets (RWA), plus a 2.5% CET1 capital conservation buffer. Total capital ≥ 8% of RWA, or 10.5% with the buffer. Leverage ratio (Tier 1 ÷ total exposure) ≥ 3%; the US requires 5–6% for its largest banks. — [BIS Basel Framework, RBC chapter](https://www.bis.org/committees/bcbs/basel-framework/81587/chapter.pdf); [edX/Delft summary table](https://courses.edx.org/c4x/DelftX/TW3421x/asset/b3summarytable.pdf)
- US reserve requirements went to 0% effective 26 March 2020, from 10% on net transaction accounts above the low-reserve tranche and 3% on the tranche. The Fed cited its ample-reserves regime. — [Federal Reserve, Reserve Requirements](https://www.federalreserve.gov/monetarypolicy/reservereq.htm); [Federal Register 85 FR 16525](https://www.govinfo.gov/content/pkg/FR-2020-03-24/html/2020-05806.htm)
- ABM capital and liquidity values:
  - Caiani: minimum capital ratio (NW/loans) 6%, minimum liquidity ratio 8%, initial target capital ratio 18%, steady-state bank equity 8% of assets. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
  - Dosi: τb = 0.08. — [Dosi et al. 2015](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)
  - Le Coz et al.: reserves 1%, leverage 3% (target 4.5%). — [arXiv 2410.18145](https://arxiv.org/html/2410.18145v1)
- Loan maturity: Caiani 20 quarters (5 years); many other ABMs use 1-period loans. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Bank dividend payout: Caiani ρb = 0.6. Dosi retains all bank profit as far as the sections I read show. — sources as above

### Conversion table

| Item | Source value (period) | Annual | Monthly | Evidence or choice? |
|---|---|---|---|---|
| Policy / CB rate | 0.005/qtr (Caiani); rT 0.025 (Dosi) | 2.0%; 2.5% | 0.165%; 0.206% | Modelling choice, consistent with a 2% inflation target plus about 0–0.5% real |
| Loan rate | 0.0075/qtr (Caiani); 1.3×r (Dosi) | 3.0%; 3.25% at r = 2.5% | 0.25%; 0.27% | Choice. Spread over policy is about 1%/yr (Caiani) or 30% of r (Dosi), plus a risk premium of 0/10/20/30% by quartile (Dosi) |
| Deposit rate | 0.0025/qtr (Caiani); 0 (Dosi) | 1.0%; 0% | 0.083%; 0 | Choice |
| Inflation target | g_SS 0.0075/qtr (Caiani); πT 0.02 (Dosi) | 3.0%; 2% | 0.247%; 0.165% | 2% is the central-bank norm (see Section 3) |
| Capital requirement | 6% NW/loans (Caiani); 8% (Dosi); Basel 8% RWA, 10.5% with buffer | n/a | n/a | Basel is a regulatory fact; ABMs apply it to total loans (risk weight 100%) |
| Reserve / liquidity ratio | 8% (Caiani); 1% (Le Coz); US 0% | n/a | n/a | US 0% is a fact; ABM values are choices |
| Bank payout ratio | 0.6 (Caiani) | n/a | n/a | Choice |
| Loan maturity | 20 quarters | 5 yr | 60 months, about 1.67% of principal repaid per month | Choice |
| Target PD | 1%/qtr (Caiani calibration) | ≈ 3.9% | ≈ 0.33% | Choice |

Conversion checks: 1.02^(1/12) − 1 = 0.165%. 1.0075^(1/3) − 1 = 0.249%. 1.0075^4 − 1 = 3.03%.

### Inferences
- With whole coins, monthly interest on small balances is fractional. At 0.25% per month, a 200-coin loan accrues 0.5 coin a month. Rounding every period to an integer would bias the interest actually paid. Options:
  - keep loans and interest in integer milli-coins internally;
  - accumulate fractional interest and charge it when it reaches 1 coin;
  - round stochastically, charging 1 coin with probability equal to the fraction (unbiased in expectation).
- Wages of 10–90 coins a month make the scale concrete. A loan of one average wage (50 coins) at 3%/yr costs about 0.125 coins per month in interest. Principal repayment over 60 months is about 0.83 coins per month. Shorter maturities, such as 12–24 months, would make repayment flows visible in whole coins.
- Market spreads, such as the US bank prime rate at about 3 percentage points over the fed funds rate, would be a natural empirical anchor. I did not retrieve that data in this session (see Gaps).

### Gaps
- I retrieved no Fed or ECB data series for actual loan–deposit spreads, so empirical spreads are unverified here. FRED (prime rate, deposit rates) and the ECB MFI interest-rate statistics would be the sources.
- I did not verify the ECB minimum reserve ratio (background knowledge: 1% since January 2012).
- I found no evidence-based value for bank dividend payout. Caiani's 0.6 is a calibration choice.

## 3. Central bank, Taylor rule, and the inflation target as a policy dial

### Takeaway
ABMs implement the central bank in one of two ways:
- a fixed policy rate (Caiani: fixed advance rate, no interest on reserves);
- a Taylor rule: r = r* + γπ(π − π*) + γU(U* − U) or + γy·(output gap), with γπ > 1 (the Taylor principle), and π* = 2%/yr in Dosi.

The inflation target π* is a valid policy dial. It enters the rule directly, and Dosi et al. show the response weights matter.

### Cited Findings
- Dosi's Taylor rule is r_t = rT + γπ(π_t − πT) + γU(UT − U_t), with γπ > 1 and γU ≥ 1 required. Experiments use γπ = 1.1, γU = 1.1, rT = 2.5%, πT = 2% and UT = 5%. The benchmark is inflation-only (γU = 0). The authors use an unemployment gap because potential output is hard to estimate with endogenous technical change. — [Dosi et al. 2015](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)
- A dual-mandate rule (γU > 1) gives better growth, volatility and unemployment outcomes in K+S. Conservative inflation-only rules amplify the harm of austerity. — [Dosi et al. 2015](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf); [Maastricht CRIS](https://cris.maastrichtuniversity.nl/en/publications/fiscal-and-monetary-policies-in-complex-evolving-economies-2)
- Caiani's CB accommodates all cash-advance requests at a fixed rate (0.5%/qtr). It buys bonds the banks do not buy, pays nothing on reserves, and passes its profit to the government. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- A JAMEL rule that responds to firms' net worth (leaning against the wind) significantly dampens credit cycles. — Seppecher & Salle 2018, via [search summary](https://catalog.comses.net/publications/199957)

### Inferences
- Taylor's (1993) original coefficients are 1.5 on inflation and 0.5 on the output gap, with r* = 2% real and π* = 2%, all annual. This is background knowledge; I did not fetch the paper ([Taylor 1993, Carnegie-Rochester](https://web.stanford.edu/~johntayl/Papers/Discretion.PDF)).
- In monthly-step code, set the rule in annualised terms:
  - measure inflation as 12-month CPI change, or annualise a smoothed monthly change;
  - compute the annual rate as i = r* + π + 0.5(π − π*) + 0.5·gap, floored at 0;
  - convert to a monthly rate by (1 + i)^(1/12) − 1.
  - Using raw month-on-month inflation with γπ = 1.5 will make the policy rate very noisy. Add interest-rate smoothing, e.g. i_t = ρ·i_{t−1} + (1−ρ)·rule with ρ ≈ 0.8–0.9 per quarter. This is common practice, but I have no source from this session for the value.
- In this model, "output" is the number of workers employed, so an unemployment-gap rule (as in Dosi) is more natural than an output-gap rule.
- Making π* the dial: the model's prices are spending ÷ goods sold, and spending depends on money. So the policy rate acts on inflation through credit demand (the firm's borrowing decision and the PD test) and through the household deposit/borrowing margin.
  - Without interest-elastic borrowing, the dial has no transmission channel. The bank's loan decision or households' borrowing must depend on the loan rate.
  - Validation: show that raising π* raises average realised inflation.

### Gaps
- I found no ABM-specific evidence on whether the inflation target alone, as opposed to the response weights, controls realised inflation in ABMs. This would need simulation.
- I could not confirm the Taylor 1993 coefficients from a source fetched in this session. They are background knowledge.

## 4. Known pathologies in ABMs with credit, and the stabilising rules used

### Takeaway
The recurring pathologies are:
- procyclical credit from equity-based caps, i.e. credit crunches after loan losses;
- bank failures from accumulated bad debt;
- deflationary spirals when wages are flexible;
- Minsky-style explosive debt;
- maturity mismatch hidden by one-period loans.

The fixes used are:
- capital-ratio-dependent loan pricing and capital buffers;
- probability-of-default rationing;
- multi-period amortising loans;
- bail-in or bail-out rules that keep the number of banks constant;
- counter-cyclical fiscal policy and dual-mandate or net-worth-targeting monetary rules.

### Cited Findings
- **Credit crunch feedback.** Dosi: the equity-based credit cap TC = NW/[τb(1 + β·Lev)] creates "a negative feedback loop from loan losses to changes in banks' equity with a reduction in the amount of credit supplied … in the next period". The authors call capital adequacy an "automatic de-stabiliser" because it is procyclical. — [Dosi et al. 2015](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)
- **Bank failures.** In Dosi, failures arise endogenously from accumulated loan losses. The government recapitalises the bank at a fraction of the smallest incumbent's equity, and the cost is added to the deficit. Bail-out costs are high when firms are credit-constrained. — [Dosi et al. 2015](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)
- **Failure handling in Caiani.**
  - Failed firms and banks are bailed in by their owners (households) and by depositors, keeping the number of agents constant.
  - Depositors' deposits are cut just enough to restore the 6% capital ratio.
  - Banks also steer their capital ratio actively: they raise loan rates when under-capitalised and cut them when over-capitalised.
  - Source: [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **One-period loans.** Caiani argue that one-period loans hide the maturity mismatch that "dramatically emerges during credit crisis". — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **High leverage.** In Eurace, allowing high bank leverage depresses output in the medium and long run. — [CoMSES listing](https://catalog.comses.net/publications/577)
- **Deflationary spiral.** In early JAMEL with an accommodating bank, more flexible wages led to a deflationary spiral. — [HAL hal-00661956](https://hal.univ-cotedazur.fr/hal-00661956/document)
- **Non-stationarity.** In Le Coz et al., heterogeneous money-creation growth means the bank size distribution never becomes stationary. Collateral loops can also stop simulations from converging. — [arXiv 2410.18145](https://arxiv.org/html/2410.18145v1)

### Inferences
- In this model, with "price = spending ÷ goods sold" and perishable goods, credit-financed spending passes straight into prices. An unconstrained, accommodating bank combined with a "hire if cash > average wage" rule could produce runaway credit and inflation. Firms borrow to hire, wages spend into prices, revenue rises, and firms borrow more. Needed guards:
  - an equity cap on total lending (loans ≤ equity/0.08);
  - a debt-service test (the PD logistic, or simply "debt service ≤ x% of trailing revenue");
  - interest that rises with leverage.
- When credit contracts, money is destroyed and spending falls. With perishable goods, the falling price level raises firms' real debt burden: this is Fisher debt deflation, the mechanism JAMEL reports. Monitor money supply, loans ÷ GDP, defaults, and bank capital ratio as diagnostics.
- Writing off a defaulted loan in an endogenous-money model removes a loan asset but leaves the deposits it created in circulation. The loss must hit bank equity, so accounting stays consistent: assets fall and equity falls. If equity goes negative, the rule must say who pays (bail-in of depositors, the owner, or the state), or the books stop balancing.
- An exact conservation test still works once it is generalised to: Σ deposits + cash = Σ loans outstanding + bank equity-related terms + any base money. This is the SFC balance-sheet-matrix check.

### Gaps
- I retrieved no quantitative evidence, beyond the qualitative findings above, on how often banks fail in these ABMs under baseline parameters.
- Keen's Minsky explosive-debt results come from background knowledge only.

## 5. Simplest credible design (one bank), and what it misses

### Takeaway
A single bank works as a credible Stage-3 starting point. The core-version precedents are Seppecher's JAMEL, Assenza et al.'s "giant" bank, and the arXiv 2208.11003 exchange model. Design it with:
- an explicit balance sheet: loans, reserves, deposits, equity;
- money created on lending and destroyed on repayment;
- an equity-based lending cap at 8%;
- a debt-service or PD test for each loan;
- a policy-rate-plus-spread loan rate;
- a dividend payout of about 60% to an owner agent, or to the state.

It misses bank competition, interbank and liquidity dynamics, contagion and failure cascades, and the heterogeneous credit networks that multi-bank models reproduce.

### Cited Findings
- Single-bank precedents:
  - JAMEL's first version had one perfectly accommodating bank. — [HAL hal-00661956](https://hal.univ-cotedazur.fr/hal-00661956/document)
  - Assenza et al. (2015) use multiple loans with a single "giant" bank. — [Caiani et al. 2016, p. 386](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
  - arXiv 2208.11003 has one bank with a collective debt limit. — [arXiv](https://arxiv.org/abs/2208.11003)
- Why several banks matter: Caiani et al. argue multiple banks let firms take loans from different banks through endogenous credit-market interaction, and this lets the model replicate stylised facts about how credit is distributed between firms and banks. Both Caiani and Dosi use 10 banks. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf); [Dosi et al. 2015](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)
- Empirical bank-to-firm ratio: about 1 bank per 15 firms in Italian and Japanese credit networks. — De Masi et al., cited in [Dosi et al. 2015, fn. 8](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2014-05.pdf)
- Ownership:
  - In Caiani, households own banks in proportion to their wealth and receive 60% of after-tax bank profits.
  - In Dosi, the state recapitalises failed banks.
  - In Caiani, the CB's profits go to the government.
  - Sources: as above.

### Inferences
Recommended single-bank design (my synthesis):

- **Balance sheet.**
  - Assets: Loans (by borrower: principal, rate, remaining months) and Reserves.
  - Liabilities: Deposits (every agent's coin holdings become deposits at the bank).
  - Equity = Loans + Reserves − Deposits.
  - With one bank, reserves only matter if there is cash or a CB. A Stage-3 simplification is to drop reserves and the reserve requirement entirely, which is consistent with the US 0% requirement. Keep the capital constraint as the binding one.

- **Money creation and destruction.**
  - A new loan of L adds L to Loans and L to the borrower's deposit, so the money stock rises by L.
  - A repayment of principal P reduces both, so the money stock falls by P.
  - Interest paid reduces deposits and raises bank equity, so money falls until the bank spends or pays dividends. It is not destroyed in net terms if it is paid out as dividends or wages.
  - Defaults: write the loan off against equity. Money is unchanged, equity falls.

- **Constraints.**
  - Capital: lend only if (Equity ÷ (Loans + L)) ≥ 8%. Optionally use 10.5% to include the Basel conservation buffer, or the Dosi form with a fragility factor (β = 1 on the bad-debt ratio).
  - Per-loan affordability: the PD logistic with ς calibrated to about 0.3% default per month, or a simpler rule such as monthly debt service ≤ 30% of trailing 3-month revenue. The 30% is a modelling choice, not sourced.

- **Rates.**
  - Policy rate either fixed at 2%/yr (0.165%/mo) or set by a Taylor rule.
  - Loan rate = policy + 1%/yr (Caiani-like spread), or 1.3 × policy (Dosi), plus an optional risk premium.
  - Deposit rate 0 to policy − 1%/yr.
  - Monthly maturity 12–60 months, with equal principal instalments.

- **Ownership and profit.**
  - Option A: a private owner agent receives about 60% of positive net profit each month or quarter (Caiani ρb = 0.6) and retains the rest as equity.
  - Option B: a state bank remits profit to the government or a citizen dividend.
  - This choice is directly relevant to Wright's class analysis, because a bank owner is a rentier.
  - Initial equity: 8–18% of the initial loan book (Caiani's steady state is 8% of assets; the target capital ratio is 18%).

- **Failure.** If equity < 0, either the state recapitalises it (Dosi) or depositors are bailed in back to the minimum ratio (Caiani). Log every event.

- **Number of banks.** With about 100–300 firms and a 1:15 ratio, the empirically matched count would be about 7–20 banks. Moving from 1 bank to several is an upgrade path, not a Stage-3 requirement.

What one bank misses:
- competition on loan and deposit rates (the Caiani mechanism);
- interbank settlement and liquidity shortfalls (reserves become meaningful only with two or more banks);
- contagion and failure cascades;
- heterogeneous bank fragility, which drives the Dosi credit-cycle results;
- a well-defined bank-failure event: a monopoly bank that fails takes the whole payment system with it, so failure must be prevented by rule rather than allowed as an outcome.

### Gaps
- I found no paper that tests the 1-bank versus N-bank choice directly in an otherwise identical ABM.
- I found no sourced evidence for household-loan rules (consumer credit or mortgages) in these models. Caiani and Dosi lend only to firms. Eurace's mortgage-lending papers were not read.

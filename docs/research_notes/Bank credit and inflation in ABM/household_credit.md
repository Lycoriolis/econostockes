# Household credit: borrowing rules and realistic values for a monthly ABM

Target model: closed Wright-style ABM with about 1,000–2,000 agents, monthly steps, wages of 10–90 coins per month, a local market where price = spending / goods, a treasury (income, wealth and estate taxes, welfare), and in Stage 3 a bank that creates deposits when it lends.

Labels used below. **[E]** means empirical evidence. **[M-lit]** means a modelling choice taken from the literature. **[M-ours]** means a modelling suggestion for this model, which is not evidence.

Conventions:
- Annual percentage rates (APRs) are nominal, so monthly rate = APR/12.
- Annualized hazard and charge-off rates are converted with monthly = 1 − (1 − annual)^(1/12).
- "Quarter" means 3 model months.

---

## 1. How ABMs and HANK-style models set household loan demand and limits

### Takeaway
Heterogeneous-agent models (Aiyagari, HANK) use an exogenous borrowing limit plus a borrowing rate above the deposit rate. Kaplan-Moll-Violante (KMV) set unsecured credit at 1× quarterly average labour income and a 6.5%/yr wedge, and almost nobody sits at the limit. The benchmark agent-based stock-flow-consistent model (Caiani et al. 2016) gives no credit to households at all: only firms borrow, with constant-share amortization and logistic default-probability rationing. That firm-credit machinery is the most reusable template for household loans. The arXiv paper 2208.11003 is a stylised econophysics "dollar exchange" model where broke agents borrow one unit from a bank until a collective debt limit binds.

### Cited Findings
- **[M-lit] KMV HANK, the borrowing mechanism.** Households can borrow liquid assets b down to an exogenous limit b̲ < 0. They pay r_b + κ, where κ > 0 is a wedge between borrowing and lending rates. Short positions in illiquid assets are not allowed. — [Kaplan, Moll, Violante, "Monetary Policy According to HANK" (CEP WP 2016-2)](https://www.cepweb.org/wp-content/uploads/CEP-WP-2016-2-Monetary-Policy-According-to-HANK.pdf)
- **[M-lit] KMV, the limit value.** Borrowing is interpreted as unsecured credit, so b̲ is set at 1× quarterly average labour income. The parameter table lists b̲ = −0.42 (model units), equal to 1× quarterly labour income. Only 0.02% of households are at the limit in the ergodic distribution. — [KMV WP](https://www.cepweb.org/wp-content/uploads/CEP-WP-2016-2-Monetary-Policy-According-to-HANK.pdf)
- **[M-lit] KMV, the rate values.** The calibrated annual borrowing wedge is 6.5%, which implies an annual borrowing rate of about 8.5% (the table says 8.4%). The wedge is identified by the fraction of households with negative net liquid assets. Hand-to-mouth targets are about 10% poor and 20% wealthy hand-to-mouth (SCF 2004). — [KMV WP](https://www.cepweb.org/wp-content/uploads/CEP-WP-2016-2-Monetary-Policy-According-to-HANK.pdf)
  - Monthly: wedge ≈ 0.54%/mo; borrowing rate ≈ 0.70%/mo; limit = 3× monthly labour income.
- **[M-lit] HANK motivation.** About 1/4 to 1/3 of US households hold near-zero liquid wealth while facing high borrowing costs, which is why the wedge matters. — [KMV WP](https://www.cepweb.org/wp-content/uploads/CEP-WP-2016-2-Monetary-Policy-According-to-HANK.pdf)
- **[M-lit] Unsecured credit premia.** Dempsey and Ionescu argue that US unsecured credit carries large borrowing premia and measure them as a "wedge". — [Fed FEDS 2021-039](https://www.federalreserve.gov/econres/feds/files/2021039pap.pdf)
- **[M-lit] Caiani et al. 2016, households.** Households do not borrow. Workers consume with fixed propensities out of expected real disposable income and wealth: α1 = 0.386 (out of income, solved from the steady state) and α2 = 0.25 (out of wealth), per quarterly period. — [Caiani et al. 2016, JEDC 69](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] Caiani et al. 2016, firm loan contract.** Loans last η = 20 periods (5 years, quarterly). Each period the firm repays a constant share 1/η of the original principal plus interest. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] Caiani et al. 2016, credit scoring.**
  - The bank computes the first debt-service tranche ds = (i_l + 1/η)·L_d.
  - It computes a per-period default probability with a logistic function: pr_D = 1 / (1 + exp((OCF − ς·ds)/ds)). OCF is the applicant's operating cash flow and ς is bank risk aversion.
  - It uses this together with expected collateral recovery δ to compute the expected return of the loan and ration case by case.
  - Creditworthiness is based on cash flows, not a stock leverage ratio.
  - Source: [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] Caiani et al. 2016, loan pricing.** Each bank's loan rate moves with its capital ratio. If CR < target, the bank raises the rate by a folded-normal shock relative to last period's market average; otherwise it cuts the rate. — [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] Alternatives the same paper surveys.**
  - Banks cap total credit as a multiple of deposits, so badly ranked borrowers are rationed when better-ranked ones exhaust it.
  - Banks accommodate requests while capital requirements hold (Eurace-family: van der Hoog and Dawid 2015; Raberto et al. 2012).
  - Banks set a maximum admissible loss per loan, which bounds credit given the estimated default probability (Assenza et al. 2015).
  - Source: [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] arXiv 2208.11003** (Cao and Motsch, "Uncovering a two-phase dynamics from a dollar exchange model with bank and debt"). Agents exchange single dollars. An agent with no money can borrow one dollar from a central bank only while the bank still has money, which acts as a "collective debt limit". The model shows two-phase dynamics. The abstract gives no repayment, interest or default rules. — [arXiv:2208.11003](https://arxiv.org/abs/2208.11003)

### Inferences
- **[M-ours] Loan demand.** The KMV/Aiyagari logic says households borrow when liquid money falls below a consumption-smoothing need. An ABM rule consistent with this: if money_i < desired_spend_i (or below a buffer of k months of expected income), request L = desired_spend − money, subject to the limits below. Random-share spending already exists in the model, so the trigger "money below m* × income" (for example m* = 1 month) is simple.
- **[M-ours] Credit limit.**
  - Use the KMV unsecured limit: max debt = 3 × monthly expected income. With wages of 10–90 coins, that is 30–270 coins.
  - Add a DSTI cap (section 2) and an employment or income score in the spirit of Caiani's logistic rule, with OCF replaced by net monthly income (wage or welfare) minus existing instalments.
- **[M-ours] Unemployed agents.** They have welfare income only. Either deny new credit, or score them on welfare income, which gives a small limit.
- The Cao-Motsch "collective debt limit" is equivalent to a bank-level cap such as capital or reserve constraints. It is worth having alongside per-borrower caps so that money creation is bounded.

### Gaps
- Eurace, JAMEL and Keen household-credit rules were not verified with primary sources in this session.
  - From background knowledge only, not checked: JAMEL households borrow little or not at all; Keen's Minsky models treat debt at the aggregate, firm level.
  - Check the primary papers before citing.
- Exact Aiyagari natural or ad-hoc limit values were not retrieved.

---

## 2. Repayment schedules, maturities, rates, default and what happens on default

### Takeaway
Use fixed nominal instalments over 24 months, either annuity-style or a constant principal share as in Caiani. Use roughly 1%/mo for instalment loans and about 1.8%/mo for revolving or card credit. The default (charge-off) hazard is about 0.3%/mo in normal times and about 0.9%/mo at crisis peaks. On default the bank writes off the loss net of recoveries, which destroys the matching deposit money, and the borrower faces exclusion from credit for years.

### Cited Findings
- **[E] US commercial-bank rates, G.19 (APR, %, NSA).** Monthly = APR/12.

  | Loan type | 2021 | 2023 | 2024 | 2025 | 2026 Q3 (p) | 2026 Q3 per month |
  |---|---|---|---|---|---|---|
  | 24-month personal loan | 9.38 | 11.87 | 12.27 | 11.50 | 11.90 | ≈ 0.99%/mo |
  | Credit card, all accounts | 14.60 | 20.90 | 21.58 | 21.22 | 21.19 | ≈ 1.77%/mo |
  | Credit card, accounts assessed interest | 16.45 | 22.15 | 22.89 | 22.32 | 22.36 | ≈ 1.86%/mo |

  - New car loans: 60-month 7.54%, 72-month 7.17% (2026 Q3), about 0.6%/mo.
  - Source: [Fed G.19, current release](https://www.federalreserve.gov/Releases/g19/Current/)
- **[E] US consumer credit outstanding** (G.19, SA, September 2026 p): revolving $1,368.5bn; nonrevolving $3,856.0bn. — [Fed G.19](https://www.federalreserve.gov/Releases/g19/Current/)
- **[E] Typical instalment structure.** "Buy now, pay later" plans split a purchase into typically 4–6 equal instalments. 7% of families had a BNPL balance in 2022, with a median of $300. — [Fed, Changes in US Family Finances 2019–2022 (SCF)](https://www.federalreserve.gov/publications/October-2023-Changes-in-US-Family-Finances-from-2019-to-2022.htm)
- **[E] Credit-card charge-off rate, all US commercial banks** (annualized, SA, net of recoveries).

  | Period | Annual rate | Monthly hazard |
  |---|---|---|
  | 2026 Q2 | 3.82% | ≈ 0.32%/mo |
  | 2024 Q3 local peak | 4.69% | ≈ 0.40%/mo |
  | 2019 Q2 | 3.63% | ≈ 0.31%/mo |
  | 2021 Q4 low (pandemic transfers) | 1.63% | ≈ 0.14%/mo |
  | 2009 Q4 peak | 10.54% | ≈ 0.92%/mo |

  Source: [FRED CORCCACBS](https://fred.stlouisfed.org/data/CORCCACBS)
- **[E] All consumer loans, top-100 banks.** Charge-off rate 2.66% annualized in 2026 Q2, about 0.22%/mo. — [FRED CORCT100S](https://fred.stlouisfed.org/series/CORCT100S) (search snippet)
- **[E] Credit-card delinquency rate** (all banks): 2.85% in 2026 Q2 (search snippet). — [FRED DRCCLACBS](https://fred.stlouisfed.org/series/DRCCLACBS)
- **[E] NY Fed, flow into serious delinquency (90+ days, % of balances, annualized), Q2 2026.**

  | Debt type | Annual rate | Monthly |
  |---|---|---|
  | Credit card | 6.97% | ≈ 0.60%/mo |
  | Auto | 3.00% | |
  | Mortgage | 1.52% | |
  | Student | 7.83% | |
  | Other | 5.19% | |
  | All debt | 2.57% | ≈ 0.22%/mo |

  4.7% of household debt was in some stage of delinquency. — [NY Fed press release, 11 Aug 2026](https://www.newyorkfed.org/newsevents/news/research/2026/20260811)
- **[E] NY Fed balances, Q2 2026.** Total $18.771T: mortgage $13.117T, credit card $1.263T, auto $1.713T, student $1.651T, HELOC $0.459T, other $0.568T. — [NY Fed](https://www.newyorkfed.org/newsevents/news/research/2026/20260811). The Q3 2026 report (10 Nov 2026) puts the total at about $19.1T (per search summary, not fetched).
- **[E] SCF 2022 distress measures.**
  - Families late on any payment in the past year: 12.2%. Late 60+ days: 4.9%.
  - Declared bankruptcy in the past 5 years: 1.3% (3.6% in 2010).
  - Payday loan in the past year: 2.1%.
  - Source: [Fed SCF 2019–2022 bulletin, Table 5](https://www.federalreserve.gov/publications/October-2023-Changes-in-US-Family-Finances-from-2019-to-2022.htm)
- **[M-lit] Caiani et al., what happens on default.**
  - Defaulted firms' loans become non-performing and reduce bank net worth.
  - Creditors recover via fire sales of capital, at a discount ι.
  - Losses are split between households (as owners) and banks.
  - Banks with negative net worth are "bailed in" by depositors: deposits are cut until the minimum capital ratio is restored.
  - Source: [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences
- **[M-ours] Contract.**
  - Fixed nominal instalment P = L·r/(1 − (1+r)^−n), with r ≈ 1%/mo and n = 24 months. For a 100-coin loan that is about 4.71 coins/month.
  - The simpler Caiani-style alternative pays L/n principal plus interest on the outstanding balance.
  - Fixed nominal instalments are exactly the channel through which inflation shifts wealth from bank and deposit holders to debtors. Keep them nominal, not indexed, for the Stage 3 question.
- **[M-ours] Rate rule.** Loan rate = policy or deposit rate + spread. Evidence suggests a spread of about 6.5%/yr (KMV wedge, near personal-loan rates) for instalment credit, and about 15–20%/yr for revolving credit relative to a near-zero to moderate policy rate. A risk premium can scale with the logistic default probability.
- **[M-ours] Default trigger.**
  - Treat an agent as delinquent when money < instalment due. Count months delinquent.
  - At 3 consecutive missed months (90 days, matching the NY Fed "serious delinquency" definition), charge off: the bank writes the remaining principal off its equity.
  - Optional garnishment: take a fraction (for example 10–25%) of future wages for k months. This is a modelling choice; no source was checked here.
- **[M-ours] Calibration target.** An annual charge-off rate of about 3–5% of consumer balances (0.25–0.4%/mo) in normal times, rising toward about 10% (about 0.9%/mo) in a deep recession.
- **[M-ours] Post-default exclusion.** Bar the agent from credit for N months. Bankruptcy flags stay on US credit reports for 7–10 years under US law (background knowledge, not verified here), so N = 60–120 months.

### Gaps
- US Fed funds and ECB policy rates for late 2026 were not retrieved, so the card-to-policy spread was not computed for 2026.
- Garnishment limits (US Title III, 25% of disposable earnings) are from background knowledge and were not verified this session.
- Recovery rates on charged-off unsecured debt were not found.

---

## 3. Empirical: who borrows, debt participation and DSTI

### Takeaway
About 77% of US families and 43% of euro-area households hold some debt; non-mortgage debt alone is about 28% in the euro area. Debt participation rises with income: in the euro area it goes from 25% in the bottom quintile to 61% in the top decile. Debt burdens fall with income: median DSTI is 22% in the bottom quintile versus 9% in the top decile. US credit-card debt is hump-shaped across income, but heaviest relative to income at the bottom.

### Cited Findings
- **[E] SCF 2022, any debt.** 77.4% of families hold debt (conditional median $80,200). — [Fed SCF bulletin](https://www.federalreserve.gov/publications/October-2023-Changes-in-US-Family-Finances-from-2019-to-2022.htm)

  | Debt type | Share holding | Conditional median |
  |---|---|---|
  | Credit card balance | 45.2% | $2,700 (mean $6,100) |
  | Vehicle loans | 34.7% | $15,400 |
  | Other instalment loans | 18.5% | $2,300 |
  | Education loans | 21.8% | $24,500 |
  | Primary-residence mortgage | 42.2% | $155,600 |

  55.7% of families use cards for convenience only and carry no balance.
- **[E] SCF 2022, debt burden for debtors.**
  - Median payment-to-income (PTI, which is DSTI) 13.4%; aggregate 9.9%.
  - Share of debtors with PTI > 40%: 6.5% (10.4% in 2010).
  - Median debt-to-income 95.1%; median leverage 29.2%.
  - Source: [SCF bulletin, Table 5](https://www.federalreserve.gov/publications/October-2023-Changes-in-US-Family-Finances-from-2019-to-2022.htm)
- **[E] SCF 2022, credit constraints.**
  - Turned down for credit in the past year: 10.1%.
  - Did not apply for fear of denial: 12.9%.
  - Either of the two: 18.4%.
  - Source: [SCF bulletin](https://www.federalreserve.gov/publications/October-2023-Changes-in-US-Family-Finances-from-2019-to-2022.htm)
- **[E] SCF 2022, credit-card debt by income decile.** Columns give the share of households with card debt and the balance as a % of monthly income.

  | Decile | Share with card debt | Balance, % of monthly income |
  |---|---|---|
  | D1 (lowest) | 28% | 85% |
  | D2 | 40% | 62% |
  | D3 | 50% | 58% |
  | D4 | 42% | 42% |
  | D5 | 58% | 66% |
  | D6 | 57% | 49% |
  | D7 | 61% | 48% |
  | D8 | 49% | 36% |
  | D9 | 46% | 27% |
  | D10 (highest) | 26% | 8% |

  Overall share: 46%. Source: [St. Louis Fed, "Which U.S. Households Have Credit Card Debt?" (May 2024)](https://www.stlouisfed.org/on-the-economy/2024/may/which-us-households-have-credit-card-debt)
- **[E] HFCS 2021 wave, euro area.** Has debt 42.5%; mortgage 23.3%; non-mortgage debt 27.9%. Owners 48.5% have debt, non-owners 33.2%. — [ECB HFCS Statistical Tables, Wave 2021 (June 2026), Tables A/E1](https://www.ecb.europa.eu/home/pdf/research/hfcn/HFCS_Statistical_Tables_Wave_2021_June_2026.pdf)
- **[E] HFCS 2021, debt participation by income and age.** — [HFCS Table E5](https://www.ecb.europa.eu/home/pdf/research/hfcn/HFCS_Statistical_Tables_Wave_2021_June_2026.pdf)

  | Income group | Has debt |
  |---|---|
  | Bottom 20% | 25.2% |
  | 20–40% | 34.0% |
  | 40–60% | 44.1% |
  | 60–80% | 51.5% |
  | 80–90% | 55.2% |
  | 90–100% | 60.6% |

  | Age of reference person | Has debt |
  |---|---|
  | 16–34 | 53.0% |
  | 35–44 | 62.5% |
  | 45–54 | 56.0% |
  | 55–64 | 44.0% |
  | 65–74 | 26.6% |
  | 75+ | 9.6% |
- **[E] HFCS 2021, burden ratios** (euro area medians, indebted households). — [HFCS Tables F1, F2](https://www.ecb.europa.eu/home/pdf/research/hfcn/HFCS_Statistical_Tables_Wave_2021_June_2026.pdf)

  | Measure | Median | 90th percentile |
  |---|---|---|
  | Debt-to-income | 69.7% | 407% |
  | DSTI, households with debt payments | 12.8% | 34.6% |
  | DSTI, all indebted households | 11.0% | 32.3% |
  | Debt-to-assets | 22.7% | — |

  DSTI here is monthly debt payments over gross monthly income.
- **[E] HFCS 2021, median DSTI by income** (households with payments). — [HFCS Table F5](https://www.ecb.europa.eu/home/pdf/research/hfcn/HFCS_Statistical_Tables_Wave_2021_June_2026.pdf)

  | Income group | Median DSTI |
  |---|---|
  | Bottom 20% | 22.0% |
  | 20–40% | 15.7% |
  | 40–60% | 13.4% |
  | 60–80% | 13.1% |
  | 80–90% | 11.5% |
  | 90–100% | 9.0% |
- **[E] Macroprudential DSTI caps** (mostly for mortgages; some apply to all credit). — [ECB Macroprudential Bulletin, 2023, Focus 2](https://www.ecb.europa.eu/press/financial-stability-publications/macroprudential-bulletin/focus/2023/html/ecb.mpbu202307_focus2.en.html)

  | Country | DSTI cap | Flexibility (share of new lending allowed above the cap) |
  |---|---|---|
  | France | 35% | +20% |
  | Austria | 40% | +10% |
  | Malta | 40% | none (stressed rates) |
  | Estonia | 50% | +15% |
  | Portugal | 50% | +15% (stressed rates) |
  | Slovenia | 50% | +10% |
  | Slovakia | 60% | +5% |
  | Finland | 60% | +15% (stressed rates) |

  DSTI caps are more common in Europe than DTI or LTI caps ([Bank of Finland Bulletin 2022](https://www.bofbulletin.fi/en/2022/1/instruments-to-prevent-risk-of-indebtedness-becoming-more-common-in-europe/)). 18 EEA countries had DSTI limits per the IMF iMaPP database 2025 (via a [2026 policy brief](https://cetex.org/wp-content/uploads/2026/07/Energy-efficiency-and-borrower-based-measures.pdf); secondary).
- **[E] Unemployment as a default trigger.** Gerardi, Herkenhoff, Ohanian and Willen (RFS 2018) find that job loss affects mortgage-default likelihood as much as a 35% fall in home equity. A Minneapolis Fed summary cites 56% for head-of-household unemployment, so the figures conflict and the paper should be checked. Inability to pay accounts for nearly two-thirds of Great Recession defaults. 81% of "can't pay" households with negative equity still kept paying. Strategic default is rare (about 1%). — [NBER w21630](https://www.nber.org/papers/w21630.pdf); [Minneapolis Fed](https://www.minneapolisfed.org/article/2017/who-defaults-on-their-mortgage-and-why-policy-implications-for-reducing-mortgage-default); [Richmond Fed summary](https://www.richmondfed.org/publications/research/econ_focus/2015/q3/around_the_fed)

### Inferences
- **[M-ours] Calibration targets for the ABM** (all unsecured, since the model has no housing):
  - Share of agents with consumer debt: about 28–45%.
  - Debtor median DSTI: about 10–15%.
  - Share of debtors with DSTI > 40%: about 5–7%.
  - Bottom-income debtors should show DSTI about twice that of the top.
  - A hard DSTI cap of 35–40% of gross monthly income for new loans is standard (France 35%, Austria and Malta 40%).
- **[M-ours] Patterns to reproduce.**
  - Participation should rise with income and fall with age, if the model has ages.
  - The burden ratio should fall with income.
- **[M-ours] Default hazard.** Make it depend mainly on cash shortfall, which in this model comes from unemployment. That matches the "can't pay" evidence.
- **[M-ours] Mortgage-heavy US figures are not directly transferable.** The model has no housing. HFCS non-mortgage participation (27.9%) and SCF credit-card participation (45%) are the relevant targets.

### Gaps
- HFCS participation by net-wealth quintile was not extracted (the table exists in E5).
- SCF debt participation by income quintile for all debt types was not retrieved; only the St. Louis Fed decile split for cards is available.
- Default rates specifically by employment status for consumer credit were not found; the evidence above is for mortgages.

---

## 4. Debt at death and inheritance

### Takeaway
In practice, the estate pays creditors before heirs receive anything. Unsecured debt that the estate cannot cover is generally written off. Heirs are not personally liable unless they are co-signers, joint holders or, in some community-property cases, spouses.

### Cited Findings
- **[E] US practice.**
  - The executor pays creditors from estate assets before distribution to heirs.
  - If the estate is insufficient, unsecured debts like credit cards often go unpaid.
  - Liability exceptions: joint account holders and co-signers; surviving spouses in community-property states. Authorised users are not liable.
  - CFPB guidance: people are "generally not responsible for someone else's debt".
  - Sources: [CFPB, "What happens to debts when someone dies"](https://www.consumerfinance.gov/ask-cfpb/what-happens-to-debts-when-someone-dies-en-1463/); [CFPB, when a loved one dies and debt collectors come calling](https://www.consumerfinance.gov/consumer-tools/educator-tool/resources-for-older-adults/financial-security-as-you-age/when-a-loved-one-dies-and-debt-collectors-come-calling/). The CFPB page body was not fully retrieved; the details come via a search summary and secondary sites.

### Inferences
- **[M-ours] Recommended order at death** (mirrors real-world priority):
  1. Gross estate = money held.
  2. Bank claims the outstanding loan principal plus accrued interest, up to the estate.
  3. The estate tax applies to the net estate (estate minus debt). Debts are deductible in practice; this was not verified this session.
  4. The remainder goes to heirs.
  5. Any shortfall is written off as a bank loss, so bank equity falls. The loan and its matching deposit, if spent, leave money supply already in circulation. Write-offs reduce bank equity, not deposits.
- **[M-ours] Alternatives for experiments.** Debt passes to the heir (dynastic debt), or the treasury absorbs the shortfall. Both are unrealistic, but they are useful for testing who bears the losses.
- **[M-ours] Accounting check.** Ensure deaths do not silently delete loan assets without a matching equity loss. Otherwise stock-flow consistency breaks.

### Gaps
- Estate-tax deductibility of debts and the EU treatment of debts at death (many civil-law countries let heirs accept or refuse the inheritance, "beneficium inventarii") were not verified this session.

---

## 5. Known ABM pathologies with household debt and stabilising rules

### Takeaway
None of the sources checked here studies household debt spirals directly. Several standard rules contain debt growth in the models reviewed: limits based on cash flow or DSTI rather than stock measures, constant amortization (which forces deleveraging), bank capital-ratio feedback on rates, and a collective or bank-level lending cap.

### Cited Findings
- **[M-lit] Caiani et al. 2016.**
  - Minskyan classification: a firm is "speculative" when its cash flow covers interest but not principal (hedge, speculative and Ponzi positions).
  - Credit-led crises arise in that model from firm defaults. Defaults cut demand through unpaid wages, reduce household deposits via fire sales, and hit bank balance sheets.
  - Credit-intensive expansions tend to be followed by deeper recessions and slower recoveries.
  - Source: [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] Stabilisers in Caiani et al. 2016.**
  - Bank rates rise when the capital ratio is below target.
  - Rationing is based on default probability.
  - Loans amortize at a constant share 1/η.
  - Bank losses go to depositors via bail-in.
  - Source: [Caiani et al. 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- **[M-lit] Collective debt limit.** In Cao-Motsch, a collective debt limit (the bank's finite money) bounds total debt and produces phase-type dynamics. — [arXiv:2208.11003](https://arxiv.org/abs/2208.11003)
- **[M-lit] Inequality and household debt in an AB-SFC model.** Cardaci and Saraceno use an agent-based household sector to study how rising income inequality raises the likelihood of a household-debt crisis. — [LUISS LEAP WP2.16](https://leap.luiss.it/wp-content/uploads/2022/09/WP2.16-Inequality-financialisatio-and-credit-booms.pdf) (abstract-level only)
- **[M-lit] Credit-limit sensitivity.** In one heterogeneous-agent model (not KMV), tightening the credit limit by enough to cut household debt-to-GDP by 10 pp lowers output by 1% on impact. — via search summary of [Guerrieri-Lorenzoni "Credit Crises"](https://faculty.wcas.northwestern.edu/glo682/Papers/Credit%20Crises%20Jan%202015.pdf) (not fetched)
- **[E] Evidence that macroprudential caps work.**
  - DSTI caps have spread: the number of countries using borrower-based measures nearly tripled between 2015 and 2025 ([ECB Macroprudential Bulletin 2025](https://www.ecb.europa.eu/press/financial-stability-publications/macroprudential-bulletin/html/ecb.mpbu202506_02.cs.html), search snippet).
  - The US share of debtors with PTI > 40% fell from 10.4% (2010) to 6.5% (2022) ([SCF](https://www.federalreserve.gov/publications/October-2023-Changes-in-US-Family-Finances-from-2019-to-2022.htm)).

### Inferences
- **[M-ours] Pathologies to expect in this model.** All are mechanisms, not evidence.
  1. **Debt-financed demand boom.** New loans create deposits that are spent at the local market. Since price = spending / goods, prices rise immediately. Real wages fall, more agents fall below the money threshold, and they borrow more. This is a borrow-to-consume spiral.
  2. **Repayment drag.** Instalments destroy money, which lowers spending and therefore prices and firm revenue. That can cause layoffs, defaults and further contraction (Fisher/Minsky debt deflation).
  3. **Ponzi households.** Borrowers roll over loans to pay instalments.
  4. **Interest drain.** Interest flows to the bank. If bank profits are not spent or redistributed (as dividends, or as bank spending on wages and goods), money drains from circulation and the economy deflates. The bank must spend or distribute its income for stock-flow balance.
  5. **Welfare-financed borrowing.** This can make the treasury an implicit guarantor.
- **[M-ours] Stabilising rules.**
  1. DSTI cap of 35–40% of income, including existing instalments, applied at origination.
  2. Debt limit of at most 3× monthly income (KMV).
  3. No new loan while delinquent; no refinancing of arrears, which prevents Ponzi rollover.
  4. Constant-amortization maturity of 12–24 months.
  5. Bank capital ratio (for example 8–10% equity/loans) gates aggregate lending, and rates rise when the bank is below target (Caiani).
  6. Bank spends or pays out profits so money is not hoarded.
  7. Write-off at 3 months' arrears, with a 60+ month credit ban.
- **[M-ours] Inflation winners and losers (the Stage 3 question).** With fixed nominal instalments, debtors (likely younger and middle-income working agents) gain from unexpected inflation. The bank and money holders lose. Fixed-wage workers lose if wages lag the price level, and welfare recipients lose if benefits are not indexed. Track real net worth by agent class and income quintile before and after credit shocks.

### Gaps
- Keen's Minsky models (Goodwin-Minsky debt dynamics) and specific ABM papers on household debt spirals (for example Eurace household mortgages, or Cardaci-Saraceno parameters) were not fetched. No numeric results on debt-spiral thresholds were found.
- The JAMEL treatment of household credit was not checked.

# Payment settlement, central bank reserves and liquidity rules for a multi-bank ABM

Scope: how a payment from a customer of bank A to a customer of bank B settles in central bank reserves, how banks get reserves, the standing facilities and liquidity rules around that, how stock-flow consistent ABMs model it, typical sizes, and how a monthly whole-coin model (econostockes) should net payments. Notation: "Evidence" means sourced fact; "Modelling choice" means a design decision for econostockes, not a fact about the world. Dates are as published by the source; today is 2026-11-24.

## 1. How reserves work (BoE 2014, Fed, ECB): sources of reserves, requirements, floor vs corridor, interest on reserves

### Takeaway
Reserves are central bank deposits held only by banks. They are the final means of settlement between banks, and the central bank supplies them on demand at its chosen price, so they do not cap lending. Today the Fed (0% requirement since 26 March 2020), the ECB (1% requirement, unremunerated since September 2023) and the BoE (no requirement) all run with ample reserves, and the rate paid on reserves is the policy rate ("floor"). Interbank settlement is therefore rarely a binding limit system-wide. It bites for an individual bank that loses deposits faster than it gains them.

### Cited Findings
**Settlement mechanics (evidence)**
- When a mortgage borrower at one bank pays a house seller at another, the new deposits move to the seller's bank, and "in the first instance, the buyer's bank settles with the seller's bank by transferring reserves". That leaves the buyer's bank with fewer reserves and more loans relative to deposits, which raises its risk of not meeting likely outflows (BoE QB 2014 Q1, pp. 18–19, Figure 2) — [McLeay, Radia & Thomas, BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- To avoid running out of reserves, an individual bank tries to attract or keep deposits, for example by raising deposit rates, or borrows from other banks "at least temporarily". Competition for loans and deposits and the profit motive limit money creation by an individual bank (p. 18) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- When all banks expand lending together, a bank that loses deposits to others "would itself be likely to gain some deposits" from their lending, so the reserve drain nets out in aggregate (p. 20) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- Banks also guard against liquidity risk by holding liquid assets (reserves, currency, government bonds) and by making some deposits fixed-term, which costs them more (p. 18, footnote 2) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- Reserves "can only be lent between banks, since consumers do not have access to reserves accounts" (p. 16) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- Bank deposits are 97% of the money in circulation in the UK (p. 15) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)

**How banks get reserves (evidence)**
- In normal times the BoE supplies reserves "on demand" to commercial banks "in exchange for other assets on their balance sheets"; "In no way does the aggregate quantity of reserves directly constrain the amount of bank lending" (p. 16) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- The central bank sets the price of reserves rather than their quantity. The supply of base money is determined by banks' demand for reserves (for settling payments and meeting currency demand), and the central bank typically accommodates that demand. Reserves are therefore "a consequence rather than a cause" of lending (p. 21–22) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- QE (asset purchases) creates new reserves as a by-product: the central bank buys bonds, mostly from non-banks, crediting both their deposits and their banks' reserves (pp. 14, 24) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- The money multiplier "operates in the reverse way": a reserve requirement is not an important part of most advanced-economy frameworks, and the BoE has no formal reserve requirement. Its cash ratio deposits are non-operational and serve only to give the Bank income (p. 22, footnote 7) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- In Caiani et al. (2016), legal money enters through two channels: central bank cash advances to banks at the policy rate, and government payments, which raise both the receiver's deposit and the reserves of the receiver's bank. Payments to the government destroy reserves. In a closed economy, ignoring advances, reserves plus notes equal central bank holdings of government bonds — [Caiani et al. 2016, JEDC 69, sec. 1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

**Reserve requirements (evidence)**
- US: the Fed cut reserve requirement ratios to 0% effective 26 March 2020, ending requirements for all depository institutions. Before that, net transaction accounts were subject to 3% (low-reserve tranche) and 10% (above the tranche) — [Federal Reserve, Reserve Requirements](https://www.federalreserve.gov/monetarypolicy/reservereq.htm)
- Euro area: the requirement is 1% of reserve-base liabilities (mainly customer deposits). Minimum reserves have been remunerated at 0% since the maintenance period starting 20 September 2023 — [ECB press release, 27 July 2023](https://www.ecb.europa.eu/press/pr/date/2023/html/ecb.pr230727~7206e9aa48.en.html); [Bundesbank, Minimum reserves](https://www.bundesbank.de/en/tasks/monetary-policy/minimum-reserves)
- On 13 March 2024 the ECB kept the ratio at 1% and the remuneration at 0%, and said it would review the framework's key parameters in 2026 — [ECB press release, 13 March 2024](https://www.ecb.europa.eu/press/pr/date/2024/html/ecb.pr240313%7e807e240020.en.html)

**Floor vs corridor, and interest on reserves (evidence)**
- The BoE sets policy "by setting the interest rate paid on central bank reserves". The price of reserves matters because reserves are "the ultimate means of settlement" for banks (pp. 21–22) — [BoE QB 2014 Q1](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf)
- ECB corridor, from the key-rates table:
  - 16 Sep 2026: deposit facility rate (DFR) 2.50%, main refinancing operations rate (MRO) 2.65%, marginal lending facility rate (MLF) 2.90%.
  - Before 18 Sep 2024 the MRO−DFR spread was 50 bp (e.g. 12 Jun 2024: DFR 3.75%, MRO 4.25%). From 18 Sep 2024 it has been 15 bp. MLF−MRO has stayed at 25 bp throughout.
  - The narrowed corridor still has DFR as its floor.
  - [ECB key interest rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html)
- Commentators described the ECB's March 2024 framework as a "demand-driven floor" system. ABN AMRO estimated the optimal level of excess liquidity at roughly EUR 1–1.5 trillion — [ING Think](https://think.ing.com/articles/formalising-the-status-quo-ecb/); [ABN AMRO](https://www.abnamro.com/research/en/our-research/outcome-of-the-ecbs-operational-framework-review)
- Banque de France reports that in December 2025 the ECB Governing Council decided to remunerate excess reserves systematically at the DFR (a summary of the search result; the Banque de France page itself was not opened) — [Banque de France, Minimum reserves and standing facilities](https://www.banque-france.fr/en/monetary-strategy/operational-framework/minimum-reserves-and-standing-facilities)
- US: at its December 2025 meeting the FOMC decided to begin "reserve management purchases" to keep reserves ample on an ongoing basis — [Fed, Balance Sheet Developments, May 2026](https://www.federalreserve.gov/monetarypolicy/May-2026-Federal-Reserve-Balance-Sheet-Developments.htm)
- In Caiani et al., the central bank pays no interest on reserves (a simplification) — [Caiani et al. 2016, sec. 3.5](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences
- Modelling choice: a realistic and simple setup is a floor system. The central bank pays interest on reserves (IOR) equal to the Taylor-rule policy rate, and lends through a standing lending facility at policy rate + spread. This matches today's Fed, ECB and BoE practice.
- A corridor system (IOR below the policy rate, lending above it, few reserves) is the pre-2008 world. In it, settlement shortfalls bite more often and an interbank market carries the load.
- In a floor system the economy-wide quantity of reserves is set by central bank asset holdings (bonds bought, advances made). Which bank holds them is set by payment flows. Causally, a bank's reserves fall when its customers pay out more than they receive, when deposits switch to other banks, and when taxes or bond purchases go to the government.
- Modelling choice for whole coins: the reserve account is an integer number of coins on the central bank's liabilities side. Every interbank payment moves the same integer amount of deposits (customer level) and reserves (bank level), so the M + E − L identity extends cleanly. Adding reserves R as a central bank liability and a bank asset keeps the identity: bank equity = loans + reserves + bonds − deposits − advances, and central bank equity = bonds + advances − reserves − government account.

### Gaps
- I did not find the current Fed interest on reserve balances (IORB) rate or the federal funds target range in a source I fetched. Check federalreserve.gov's latest implementation note.
- I did not open the Banque de France page about the December 2025 change to excess reserve remuneration; it is reported from a search summary.
- Outcome of the ECB's 2026 framework review: not found.
- Intraday credit (Fed daylight overdrafts, Eurosystem intraday credit against collateral) is important for how real-time gross settlement (RTGS) works, but I did not fetch a source on its terms.

## 2. Standing facilities: discount window / marginal lending facility, deposit facility, collateral, stigma

### Takeaway
Every major central bank lets a bank short of reserves borrow overnight, on demand, against collateral, at a penalty rate: ECB MLF = MRO + 25 bp; Fed primary credit = top of the fed funds range since March 2020. Banks with surplus reserves can deposit them at the floor rate (ECB DFR). Real banks avoid the lending facility because of stigma: in 2007–08 they paid about 44 bp more to borrow elsewhere.

### Cited Findings
- ECB: MLF − MRO = 25 bp, and MRO − DFR = 15 bp since 18 Sep 2024 (50 bp before). Latest row in the table (16 Sep 2026): DFR 2.50%, MRO 2.65%, MLF 2.90%. The brief's "+25 bp/+50 bp" is therefore out of date for the DFR side; the MLF side is +25 bp over MRO, or +40 bp over DFR — [ECB key interest rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html)
- Fed primary credit:
  - Rate: since March 2020, set at "the top of the target range" for the federal funds rate.
  - Term: overnight or up to 90 days, prepayable.
  - Collateral: every loan must be collateralized to the Reserve Bank's satisfaction, with a wide range of loans and securities accepted. Collateral must be posted before borrowing, and margins (haircuts) are based on historical volatility and credit risk, usually reviewed annually.
  - Eligibility: banks in "generally sound financial condition". Others get secondary credit at a higher, unspecified rate. Seasonal credit for small banks is priced at an average of market rates.
  - Disclosure: bank-level borrowing is published about two years after the loan; the weekly H.4.1 shows aggregates only.
  - [Fed, The Discount Window](https://www.federalreserve.gov/monetarypolicy/discountrate.htm)
- Stigma (evidence):
  - During 2007–08, banks bidding in the Term Auction Facility paid a premium of about 44 bp to avoid the discount window. Discount window borrowers faced higher borrowing rates the next day — [Armantier, Ghysels, Sarkar & Shrader, NY Fed SR 483](https://www.newyorkfed.org/research/staff_reports/sr483.pdf)
  - Stigma was more common for foreign banks, for banks that were easier to identify, for banks outside the NY district, and in stressed markets — [Liberty Street Economics, 2014](https://libertystreeteconomics.newyorkfed.org/2014/01/why-do-banks-feel-discount-window-stigma/)
  - 2014–2024: the window is still stigmatized despite more use since 2020. Stigma is strongest among smaller banks and in disruptions, and it appeared months before the March 2023 turmoil. It is measured by banks buying fed funds above the discount window rate — [Armantier, Cipriani & Sarkar, NY Fed SR 1137 (Nov 2024)](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1137.pdf)
- Caiani et al. (2016): the central bank "accommodates banks' demand for cash advances at a fixed discount rate" (0.005 per quarter in the calibration table). Advances are repaid after one period, and their rate is the upper bound on deposit rates — [Caiani et al. 2016, secs. 2, 3.5, Table 1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences
- Modelling choice:
  - Standing lending facility (SLF) rate = policy rate + 25 bp per year (ECB-like), converted to a monthly rate. Fed-like alternative: SLF = top of range ≈ policy rate + 12.5 bp.
  - Deposit facility = IOR = policy rate (floor).
  - With whole coins and monthly steps, a 25 bp annual spread is about 0.02% per month. It rounds to zero on small balances unless interest accrues in fractional coins or is charged on a minimum.
- Modelling choice for collateral: lend against eligible assets with a haircut. In econostockes those are government bonds, if any, and performing loans, which the Fed accepts. If a bank's collateral is short of its shortfall, the bank fails. This gives a causal path from credit losses (fewer performing loans) to liquidity failure.
- Stigma can be modelled causally rather than as a fixed parameter. For example, borrowing from the SLF raises the bank's interbank and deposit funding cost next period, or prompts deposit outflows from informed depositors. The SR 483 premium (~44 bp in a crisis) is a calibration anchor. This is a modelling choice; the evidence is the premium.

### Gaps
- I found no source for the secondary credit spread (often said to be +50 bp over primary) or for the pre-2020 primary credit spread (often said to be +50 bp over the top of the range). Both are unverified recollections.
- No fetched source gives BoE standing facility rates; the BoE operating framework (Sterling Monetary Framework) was not fetched.
- I did not fetch ECB collateral haircut schedules.

## 3. Liquidity rules: Basel III LCR and NSFR, and how ABMs simplify them

### Takeaway
The liquidity coverage ratio (LCR) requires high-quality liquid assets (HQLA) ≥ 100% of net cash outflows over a 30-day stress, with retail deposits assumed to run off at 3–5% (stable) or ≥10% (less stable). The net stable funding ratio (NSFR) requires available stable funding (ASF) ≥ 100% of required stable funding (RSF) over a one-year horizon. Stable retail deposits count 95% as stable funding, less stable ones 90%. ABMs usually collapse all this into one reserves-to-deposits ratio: Caiani et al. use a mandatory 8% with a target equal to the previous period's sector average.

### Cited Findings
- LCR: the stock of unencumbered HQLA must at least equal total net cash outflows over a 30-calendar-day stress period, at ≥100% on an ongoing basis — [BCBS Basel Framework, LCR](https://www.bis.org/committees/bcbs/basel-framework/LCR/standard.pdf); [BCBS 238 (2013)](https://www.bis.org/publ/bcbs238.pdf)
- LCR retail deposit run-off rates:
  - Stable deposits (fully insured by an effective deposit insurance scheme): at least 5%.
  - Stable deposits under a pre-funded insurance scheme: 3%, at jurisdictions' discretion.
  - Less stable retail deposits: 10% or higher.
  - These are minimum floors that jurisdictions may raise.
  - [BCBS Basel Framework, LCR](https://www.bis.org/committees/bcbs/basel-framework/standard/lcr?allChapters=true); [SAMA rulebook summary of LCR definition](https://rulebook.sama.gov.sa/en/entiresection/3650)
- NSFR: ASF/RSF ≥ 100% on an ongoing basis over a one-year horizon. ASF factors: 95% for stable retail and small-business non-maturity deposits and term deposits under one year, 90% for less stable ones — [BCBS Basel Framework, NSF](https://www.bis.org/committees/bcbs/basel-framework/NSF/standard.pdf); [BCBS 295/271 text](https://www.fep.up.pt/docentes/calves/Financial%20Institutions/bcbs271.pdf)
- Caiani et al. (2016):
  - "banks have to satisfy mandatory liquidity ratios (8%)".
  - They also have a common liquidity target LRT, set to the sector average of the last period (initial target 0.258 in the calibration).
  - "Whenever the liquidity ratio falls below the mandatory threshold banks apply for cash advances to the Central Bank".
  - If a bank's liquidity ratio is below target, it raises its deposit rate by a stochastic premium (a folded normal draw) over its previous rate, and lowers it otherwise (eq. 3.14).
  - Reserves above target are used to buy government bonds, and the central bank buys the remainder.
  - Mandatory capital ratio: 6%.
  - [Caiani et al. 2016, sec. 3.2.1 and Table 1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Reale (2023) builds an agent-based SFC model with overnight and term interbank segments. Banks have bank-specific maturity targets tied to the NSFR. Maturity mismatch between deficit and surplus banks "increases reliance on the central bank's standing facilities" and weakens rate steering — [Reale, arXiv 2306.05860](https://arxiv.org/abs/2306.05860)

### Inferences
- Caiani's liquidity ratio is evidently reserves (perhaps plus bonds) over deposits. The text does not spell out the formula in the parts extracted, so treat "reserves/deposits" as my reading.
- Modelling choice for econostockes, with no bond market and few asset types:
  - Use LCR-lite: HQLA = reserves (+ government bonds if added); stressed outflow = 5% × household deposits + 10% × firm deposits (proxying "less stable") over one month, which is close to the LCR's 30 days.
  - Require HQLA ≥ outflow, i.e. a reserve ratio of roughly 5–10% of deposits.
  - This is grounded in Basel run-off rates, unlike Caiani's ad hoc 8%, and needs no more state than a ratio.
- NSFR needs maturity buckets. econostockes has none beyond loan terms, so the NSFR can be skipped or reduced to a bound on loans/deposits. With deposits weighted 90–95% as stable funding and loans weighted 65–85% (unverified, see Gaps), it implies roughly loans ≤ ~1.1–1.4 × deposits, as a back-of-envelope calculation.
- Causality: the liquidity rule should act on behaviour (deposit rate, loan supply, purchases or sales of liquid assets), not only trigger a central bank top-up. Otherwise it never binds. Caiani does exactly this through the deposit rate.

### Gaps
- NSFR RSF factors for loans (often quoted as 65% for qualifying residential mortgages, 85% for other loans maturing beyond one year) were not confirmed from a fetched source.
- HQLA level 1 / 2A / 2B haircuts (0%, 15%, 25–50%) and caps were not fetched.

## 4. How SFC ABMs model settlement and reserve flows between banks, and what happens when a bank lacks reserves

### Takeaway
The canonical template (Caiani et al. 2016) settles every payment transaction by transaction. A deposit transfer between agents at different banks is matched by an equal reserve transfer between the banks, and so are deposit switching, taxes, government spending, bond purchases and loan service. At the end of the period, banks below the liquidity requirement get central bank cash advances on demand, repaid after one period. Dosi-group and newer models add an interbank market before the central bank backstop, and use bail-ins or failures when even that is not enough.

### Cited Findings
- Caiani et al. (2016) flow classification:
  - "If agents involved hold their deposits at the same bank, payer's deposit is decreased and receiver's increased. Otherwise, also a reserve transfer for the same amount from the payer's bank to the receiver's bank takes place. The same occurs when an agent decides to move its deposits to a new bank."
  - Public wages and dole: reserves move from the government's central bank account to the receiver's bank.
  - Taxes: reserves move from the payer's bank to the government account.
  - Bank bond purchases: settled in reserves.
  - Loan repayments by a borrower who has switched deposit bank: reserves move from that bank to the lender.
  - Cash advances: a central bank loan matched by a temporary increase in reserves; repayment and interest reduce reserves, and the interest goes to the government.
  - [Caiani et al. 2016, sec. 2](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani event order per period (one period = one quarter):
  1. Production, labour, prices, investment and credit happen first.
  2. Steps 12–15: interest, repayments, wages, taxes, dividends.
  3. Step 16: deposit market (bank switching).
  4. Step 17: bond purchases.
  5. Step 18: "Cash Advances: the Central Bank accommodates cash advances requests by private banks."
  - The central bank backstop is therefore applied once, at the end of the period, after all gross flows. Reserves are effectively allowed to dip within the period.
  - Firms and banks "may go bankrupt when they run out of liquidity or if their net-wealth turns negative". Failed banks are bailed in by households (owners) and depositors so that the number of banks stays constant.
  - [Caiani et al. 2016, secs. 2.1, 3.3](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani set-up: 10 banks, 100 consumption firms, 20 capital firms, 1,360 public servants; 400 quarterly periods = 100 years. In the steady-state initialisation, advances are zero because banks have enough liquidity — [Caiani et al. 2016, Table 1 and Appendix](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani et al. justify multiple banks partly as necessary for credit-network results, and note that Eurace / Eurace-UniBi (Raberto et al. 2012; van der Hoog & Dawid 2015) is the only other model with these joint features — [Caiani et al. 2016, footnote 10](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Popoyan, Napoletano & Roventini extend a Dosi-type K+S model with an interbank market in which banks trade liquidity to cover shortfalls, with the central bank able to supply liquidity. The model generates endogenous interbank freezes that feed a financial accelerator — [OFCE WP 2019-14](https://www.ofce.sciences-po.fr/pdf/dtravail/OFCEWP2019-14.pdf); see also [LEM WP 2023/30](https://www.lem.sssup.it/WPLem/files/2023-30.pdf)
- Pallante, Guerini, Napoletano & Roventini (2024) add a bilateral interbank network to the K+S model to study contagion — [OFCE WP 2024-06](https://www.ofce.sciences-po.fr/pdf/dtravail/OFCEWP2024-06.pdf)
- Reale (2023): an ABM-SFC model with overnight and term interbank markets, rollover refusal, and standing facilities as the backstop — [arXiv 2306.05860](https://arxiv.org/abs/2306.05860)
- An agent-based minimal model of money creation under regulatory constraints represents the ECB's full-allotment procedure, under which banks can request unlimited central bank funding, and defines excess liquidity as the sum of reserves above minimum reserves across banks — [arXiv 2410.18145](https://arxiv.org/html/2410.18145v1)

### Inferences
- Modelling choice, a recommended ladder when bank A's reserves would go negative or below requirement at settlement:
  1. Use own excess reserves.
  2. Borrow overnight from surplus banks in an interbank market, at a rate between the deposit facility rate and the SLF rate.
  3. Use the central bank SLF against collateral with a haircut, at policy + spread, with a stigma cost.
  4. If collateral is exhausted, bank failure is triggered, and resolution follows econostockes' existing bail-in logic.
  - Step 2 can be omitted at first: with few banks, interbank lending at a rate inside the corridor is nearly equivalent to the central bank netting surplus against deficit.
- Causal channels the multi-bank layer creates, which a single bank cannot:
  - Deposit competition: banks losing reserves raise deposit rates (BoE p. 18; Caiani eq. 3.14).
  - Lending restraint by banks that "lose" their created deposits.
  - Liquidity failure distinct from solvency failure.
- Godley-Lavoie: see Gaps; I could not verify their treatment within the call budget.

### Gaps
- Godley & Lavoie (2007, *Monetary Economics*) models with banks (e.g. INSOUT, ch. 10) aggregate banks into one sector, so they have no interbank settlement. From memory they use compulsory reserves plus central bank advances on demand, and a bank liquidity ratio target band that drives deposit rates. This is not verified from a fetched source.
- Eurace bank and central bank rules (for example, reserve requirement and central bank lending at a fixed rate) could not be found in this search round.
- I did not retrieve the Dosi et al. K+S papers' exact rules for a bank short of reserves.

## 5. Typical scale: reserves vs deposits, gross settlement vs deposits, standing facility use

### Takeaway
US reserves are about $2.9–3.1 trillion against about $19.8 trillion of commercial bank deposits (2026), so roughly 15% of deposits. Fedwire settles about $4.6 trillion per business day, about 23% of the deposit stock every day, or roughly 5× deposits per month. TARGET (T2) settles about €2.1 trillion per day. Most of that gross value is financial-market and interbank traffic, not household or firm payments. Use of standing lending facilities is rare in normal times and spikes in stress.

### Cited Findings
- US reserve balances at Federal Reserve Banks: about $2.88 trillion (Wednesday level, week to 30 Sep 2026); weekly averages May–Sep 2026 mostly about $2.9–3.1 trillion — [Fed H.4.1, 1 Oct 2026](https://www.federalreserve.gov/releases/h41/20261001/h41.pdf)
- Fed total assets: $6.7 trillion (25 Mar 2026), 21% of nominal GDP — [Fed Balance Sheet Developments, May 2026](https://www.federalreserve.gov/monetarypolicy/May-2026-Federal-Reserve-Balance-Sheet-Developments.htm)
- US commercial bank deposits: about $19.77 trillion (week ending 21 Oct 2026), up from about $17.9 trillion in early February 2026. Seasonal-adjustment labelling in the parsed tables is uncertain — [Fed H.8, 30 Oct 2026](https://www.federalreserve.gov/releases/h8/20261030/h8.pdf)
- Fedwire Funds Service, 2025: 217.3 million transfers worth $1,148.27 trillion. That is an average of $4.59 trillion per day and 869,187 transfers per day, at $5.28 million per transfer — [Fedwire Funds Service annual statistics](https://frbservices.org/resources/financial-services/wires/volume-value-stats/annual-stats.html)
- T2 (euro RTGS), 2024: €2,111 billion per day on average (−3.7% vs 2023) and 422,124 payments per day. In 2023: €559.3 trillion in total, about €2.2 trillion per day. 99.73% of payments were processed in under 2 minutes — [ECB T2 traffic indicators, Feb 2025](https://ecb.europa.eu/paym/groups/shared/docs/519d2-2025-02-12-t2-cg-item-4.1-b-traffic-indicators.pdf); [TARGET Annual Report 2023](https://www.ecb.europa.eu/pub/targetar/html/ecb.targetar2023.en.html)
- Discount window use has been higher since 2020, but it remains stigmatized — [NY Fed SR 1137](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1137.pdf)
- Caiani's calibrated initial liquidity target is 0.258, about 26% reserves per deposit. The 8% legal minimum is not binding in the steady state, so advances are zero there — [Caiani et al. 2016, Table 1, Appendix](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Pre-2008 corridor systems ran on very few reserves. The Fed's former 10% requirement applied only to net transaction accounts, not all deposits — [Fed, Reserve Requirements](https://www.federalreserve.gov/monetarypolicy/reservereq.htm)

### Inferences
- Ratios derived from the sources above (my arithmetic, not stated by them):
  - US reserves/deposits ≈ 2.9 / 19.8 ≈ 15% (Sep–Oct 2026).
  - Fedwire daily value / deposits ≈ 4.59 / 19.8 ≈ 23% per business day. At about 250 business days a year (1,148 / 4.59), that is about 21 business days a month, so monthly gross ≈ 4.9 × the deposit stock.
- Fedwire gross value is dominated by interbank, securities-settlement and money-market legs that econostockes does not have. Its gross flows (wages, consumption, rents, loan service, taxes) are about one month of nominal spending, plausibly 0.3–1× the deposit stock per month, depending on money velocity in the model. The economy's own transaction-flow matrix is the right yardstick, not Fedwire.
- Net settlement needs are much smaller than gross. With N similar banks and random matching of payers and payees, each bank's net position in a month is roughly the difference between two large, nearly equal flows. It is driven by market share imbalance, deposit switching and lending growth differences, which is the BoE's mechanism.
- Modelling choice: start banks with reserves ≈ 10–15% of deposits (between Basel-style needs and today's ample US level). Note the regime: ample (≥ ~10%, the SLF is rarely used) vs scarce (≈1–3%, the SLF and the interbank market are active). It may be worth running both regimes as experiments.

### Gaps
- Euro area deposits and excess liquidity levels were not fetched, so no euro ratio of reserves to deposits or of T2 turnover to deposits is given. ABN AMRO's €1–1.5 trillion "optimal" excess liquidity estimate is the only euro figure.
- No source found for how often banks use standing facilities, as a share of bank-days or bank-months; the ECB MLF usage series was not fetched.
- No breakdown of RTGS value into customer vs interbank payments was found.

## 6. How a monthly model should net payments: end-of-month netting vs gross

### Takeaway
Real large-value systems settle gross in real time (T2 settles 99.7% of payments in under 2 minutes), backed by free intraday credit, while retail systems often net. Caiani et al. move reserves gross, payment by payment, but check liquidity and grant central bank advances only once, at period end. For a monthly whole-coin model, the realistic and causal equivalent is: post every deposit transfer gross (customer level), accumulate the bank-to-bank reserve obligations, settle them multilaterally net at a fixed point in the month, and only then apply the liquidity rule and the standing facility.

### Cited Findings
- T2 is a real-time gross settlement system that processed 99.73% of payments in under 2 minutes in 2024 — [ECB T2 traffic indicators, Feb 2025](https://ecb.europa.eu/paym/groups/shared/docs/519d2-2025-02-12-t2-cg-item-4.1-b-traffic-indicators.pdf)
- Caiani et al. make a reserve transfer for every cross-bank deposit transfer within the period. Central bank cash advances come only at the last step of the period (step 18), after deposit switching and bond purchases, and are repaid at step 12 of the next period — [Caiani et al. 2016, secs. 2, 2.1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Fed primary credit can be overnight or up to 90 days — [Fed, The Discount Window](https://www.federalreserve.gov/monetarypolicy/discountrate.htm)

### Inferences
- Netting is algebraically harmless for stocks. The sum of gross reserve transfers equals the multilateral net, so balance sheets at end of month are identical either way. Netting only matters if a constraint is checked inside the month (reserves ≥ 0 after each payment). Real banks escape that constraint through intraday credit, which a monthly model would have to represent explicitly.
- Modelling choice, recommended scheme for econostockes (monthly, whole coins):
  1. Gross customer leg: each payment debits the payer's deposit and credits the payee's deposit immediately, so agents' spending constraints stay deposit-based, as now.
  2. A clearing ledger records the obligation (payer bank → payee bank, amount) as an integer. No reserve moves yet. This is the analogue of intraday credit.
  3. End-of-month settlement: compute each bank's multilateral net position (Σ inflows − Σ outflows, integer, summing to zero across banks, plus government and central bank flows), then move reserves by that net.
  4. Liquidity check: if a bank's reserves fall below the requirement (or below zero), apply the ladder from section 4. Excess reserves earn IOR, and SLF borrowings accrue interest at policy + spread, repaid next month.
  5. Behavioural feedback next month: the shortfall or surplus sets the deposit rate (Caiani eq. 3.14 style) and the loan supply.
  - Because transfers are integers and netting is exact, the M + E − L identity holds coin for coin. The test is Σ_banks reserves + government central bank account = central bank assets − central bank equity.
- Alternative (more granular, still monthly): settle in several sub-period batches, e.g. wages, then consumption, then loan service and taxes. Check reserves ≥ 0 after each batch, letting the bank borrow from the SLF in between. This puts timing mismatches (wage outflows before sales inflows) into the model causally. The cost is that results depend on the batch order, which is arbitrary and should be held fixed and documented.
- Deposit switching, the Caiani "deposit market", is a reserve flow in its own right. It should go through the same clearing ledger, settled at the same end-of-month point, so that a bank run shows up as a large net debit.
- Whole-coin interest: monthly IOR and SLF interest at ~2–3% a year is about 0.2% a month. That rounds to zero for banks with small balances. Use an accrual remainder carried in fractional units or in the central bank's books, or pay at a coarser frequency, so that no coins are created or lost.

### Gaps
- No fetched source on deferred net settlement (DNS) designs for retail systems (e.g. ACH or Bacs netting cycles) or on CPMI principles for net settlement; BIS CPMI documents were not fetched within the budget.
- No ABM paper found that compares gross and netted settlement within a period; whether batch order changes macro outcomes in econostockes is something to test in the model.

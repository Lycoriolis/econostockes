# Firm credit in agent-based macro models: rules and realistic values

Scope: how firms borrow (especially working-capital loans to pay wages) in ABMs and in data, for a Wright-style monthly ABM (1,000–2,000 agents, local graph markets, output = workers, price = spending / goods sold, wages 10–90 coins, hire only if cash > average wage, capitalist firm exit about 23%/month), where Stage 3 adds a money-creating bank.

Labels used below: **[EVIDENCE]** = empirical data; **[MODEL]** = what a published ABM assumes (a modelling choice, not evidence); **[RECOMMEND]** = my suggestion for this model.

Conversion rule used throughout: monthly probability p_m = 1 − (1 − p_annual)^(1/12); monthly rate r_m ≈ r_annual / 12 (simple) for small rates.

---

## 1. How ABMs decide firm loan demand and supply (working capital, rationing, leverage, collateral, risk-based rates)

### Takeaway
The ABM literature has three broad families: (a) **financing-gap demand**: borrow wage bill plus investment minus own net worth, capped by a loan-to-sales ratio, with **quantity rationing** by the bank (Dosi K+S); (b) **target-leverage demand**: desired debt = net worth × target leverage, with a **risk-priced interest rate** rising with borrower leverage or distance to default (Delli Gatti / Riccetti–Russo–Gallegati); (c) **case-by-case rationing**: the bank estimates default probability from cash flow and collateral and lends only if the expected return is ≥ 0 (Caiani et al. 2016 benchmark AB-SFC; Assenza et al. 2015 use a maximum admissible loss). The literature has moved from "rate-only discrimination" toward **quantity rationing**, citing evidence that banks ration rather than price.

### Cited Findings

**Dosi, Fagiolo, Napoletano, Roventini (K+S with credit, 2012/2013)** [MODEL]
- Consumption-good firms "advance worker wages". They finance production and investment first from net worth and borrow only the shortfall. Resource constraint: c·Q + EI + RI ≤ NW(t−1) + Deb(t). Here c·Q is the production (wage) cost. — [Dosi et al. 2012, OFCE WP 2012-06](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Borrowing cap: Deb_j(t) ≤ λ·S_j(t−1), a "loan-to-value" cap on past **sales**, with **λ = 2** in the benchmark. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Aggregate credit supply: a credit multiplier on firms' deposits (past net worth), MTC(t) = k·Σ NW_j(t−1), with **k = 2**. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Rationing is a **pecking order**. The bank ranks firms by net worth / sales and fills requests in that order until MTC is exhausted, so firms lower in the ranking are rationed. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Rates are a mark-up and mark-down on the central bank rate: r_L = (1 + ψ_L)·r and r_D = (1 − ψ_D)·r, with **r = 0.025, ψ_L = 0.5, ψ_D = 1**. With ψ_D = 1, the deposit rate is 0. Footnote: the bank adjusts **loan size rather than the rate**, citing loan-officer survey evidence (Lown & Morgan 2006). — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Exit: firms with near-zero market share and/or negative net worth exit. Each is replaced one-for-one by a random copy of an incumbent, so the firm count stays constant. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Results: interest rates have a **threshold/non-linear** effect. With a high mark-up (0.40) they have no effect on growth or bankruptcies. With lower mark-ups (0.20, 0.10), bankruptcy rates rise steadily with r. Higher profit margins make firms "relatively more independent from bank credit". — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)

**Riccetti, Russo, Gallegati (leveraged network-based financial accelerator; JEDC 2013; 2015 stock-market extension)** [MODEL]
- The model is built on dynamic trade-off theory. Each period, target leverage is adjusted by a random amount: Lev_t = Lev_{t−1}(1 ± adj·U). It goes up when the expected price exceeds the expected interest rate and down otherwise, with **adj = 20%** maximum change per period. — [Riccetti, Russo, Gallegati 2015, MPRA 63622](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Target debt B* = A·Lev, where A is net worth. Debt lasts **2 periods**. New borrowing = max(B* − B_{t−1}, 0). A firm whose losses cut its target below its legacy debt does not borrow, but it still carries more debt than its target. — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Loan rate = policy rate + bank-health term + borrower-risk term: r_i = r_CB + f1(A_bank, D_bank) + f2(DD_i, A_i). f1 = γ·[(A_z + D_z)/A_z − 1], so it rises with the **bank's** leverage. f2 is a risk premium that rises with borrower debt relative to its market value, adjusted for volatility, and falls with firm size. Parameters: **r_CB = 2%, γ = 1%**. — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Partner choice: each period a firm observes a fraction **χ = 20%** of banks. It switches with probability ps = 1 − exp(λ(r_new − r_old)/r_new), with **λ = 4**. λ is calibrated to Japanese bank-concentration data for 2000. — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Other parameters: 20% of profits paid out as dividends, by firms with net worth > 1 only. Bank operating cost **c = 0.2**, proportional to net worth. 500 firms, 50 banks, 1,000 periods (200 burn-in). — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- The 2013 JEDC paper extends Delli Gatti et al. (2010) with multi-period debt and treats **loss given default** as key. Higher leverage makes the economy riskier. Before raising rates, a central bank should check that banks are well capitalised. — [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:dyncon:v:37:y:2013:i:8:p:1626-1640); [EconPapers WP](https://econpapers.repec.org/RePEc:anc:wpaper:371)
- According to Caiani et al., Riccetti et al. (2014) set an **upper bound on loans to any single borrower, expressed as a share of total loans**. — [Caiani et al. 2016, JEDC 69](https://doi.org/10.1016/j.jedc.2016.06.001)

**Caiani et al. 2016 (benchmark AB-SFC, JMAB)** [MODEL]
- Loans create matching deposits *ex nihilo*. Banks face a mandatory **liquidity ratio of 8%** and a **capital adequacy requirement of 6%**, and can borrow cash advances from the central bank. — [Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)
- Loans last **η = 20 periods (= 5 years, so a period is a quarter)**, with a constant 1/η principal repaid each period. Firms hold several loans with several banks. — [Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)
- Rate setting: if the bank's capital ratio NW/Loans is below the sector-average target, it raises its rate above the market average by a folded-normal draw. If above target, it lowers the rate. — [Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)
- Rationing: per-period PD = 1/(1 + exp((OCF − ς·ds)/ds)), where ds is the first instalment (interest + 1/η principal) and OCF is operating cash flow. Collateral recovery δ = discounted capital / debt, and δ = 0 for capital-goods firms. The bank lends if the expected return ≥ 0. Otherwise it lends the largest amount that gives a non-negative expected return. Creditworthiness rests on **cash flow, not the leverage stock**. — [Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)
- Survey of the literature: earliest AB models let banks accommodate all requests and discriminate only by price. "In reality banks mainly discriminate through credit rationing rather than interest rates" (citing Jakab & Kumhof 2014). Van der Hoog & Dawid (2015) and Raberto et al. (2012, Eurace) lend as long as capital requirements are met. **Assenza et al. (2015)** give banks a **maximum admissible loss per loan**, which sets an upper bound on credit from the borrower's estimated probability of default. — [Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)

**Assenza, Delli Gatti, Grazzini 2015 (CATS with capital)** [MODEL]
- Two-sector supply chain (capital-goods firms → consumption-goods firms). Both sectors borrow from banks to meet financing needs. Crises (a slump followed by a long recovery) come from the interaction of upstream and downstream firms' financial conditions. — [EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:50:y:2015:i:c:p:5-28); [CoMSES](https://catalog.comses.net/publications/8631)

**Theory behind working-capital (wage-bill) financing** [MODEL / EVIDENCE]
- Barth & Ramey: if working capital is essential to production, monetary tightening works through a **supply (cost) channel** as well as through demand. They share with Christiano, Eichenbaum & Evans (1997) the assumption that firms must borrow to finance the wage bill. — [NBER Macro Annual 2001 chapter](https://www.nber.org/books-and-chapters/nber-macroeconomics-annual-2001-volume-16/cost-channel-monetary-transmission); [NBER WP 7675](https://papers.nber.org/papers/w7675)

### Inferences
- In all of these models the **firm's own net worth is used first** and the bank fills the gap. That matches this model's rule (hire only if cash > average wage), so borrowing should be added as "the gap between the planned wage bill and cash".
- The Dosi cap λ·S(t−1) is the easiest rule to port, because this model already has a sales figure. Converting the timing: K+S is normally described as quarterly (this is an inference: the paper text I read does not state the step length). Debt ≤ 2 × quarterly sales means debt ≤ roughly **6 months of sales**. For a monthly model, λ_monthly ≈ 6 keeps the same economic tightness. A much tighter working-capital cap is **λ_monthly ≈ 1–2** (one or two months of sales), which fits the short maturity of working-capital credit lines (see §3).
- Rate parameters: r = 0.025 per quarter ≈ 0.83%/month. Dosi's loan rate (1.5 × 2.5%) = 3.75%/quarter ≈ 1.25%/month ≈ 15%/year, which is high against today's SME rates (§3). It is a model choice, not a calibration.
- Riccetti's γ = 1% scales a leverage term. With bank leverage (A + D)/A ≈ 10, f1 ≈ γ·9 = 9 percentage points per period. That only makes sense with a short period, or if γ is reinterpreted. Treat Riccetti's numbers as **shape** guidance, not levels.

### Gaps
- I could not read the original Delli Gatti et al. (2010, 2011 *Macroeconomics from the Bottom-up*) or Assenza et al. (2015) equations. Their exact rate formula (rate increasing in the borrower's leverage, the bank lending a multiple of its equity) and the "maximum admissible loss" formula are reported here only through Caiani et al.'s summary. JAMEL (Seppecher) and Eurace credit rules were also not fetched directly. Eurace is described only via Caiani (lending as long as capital requirements are met).
- Stiglitz–Weiss (1981) credit rationing is named in Dosi et al. and Caiani et al., but I did not fetch the original.

---

## 2. Bankruptcy and default: what happens to the debt, recovery, losses to bank equity, exit/entry

### Takeaway
The standard rule is: a firm is **bankrupt when net worth < 0** (or it runs out of liquidity). The bank writes off **bad debt = exposure × LGD**, where LGD = 1 − recovery, and recovery = firm assets / debt, minus a legal cost. The loss hits **bank equity directly** through bank profit. The firm is **replaced one-for-one** by an entrant with small random equity. Banks that go negative are replaced (Riccetti) or **bailed in by depositors** down to the minimum capital ratio (Caiani).

### Cited Findings
- Riccetti et al.: the firm is bankrupt if A_{t+1} < 0, i.e. if the loss ≥ net worth. It is replaced by a new firm with net worth **U(0, 2)**, against an initial endowment of 10 for all agents. A bankrupt bank is replaced by one with net worth **U(0, 10)**. — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Riccetti et al.: bank profit = Σ interest received − r_CB·Deposits − c·A_bank − bad debt. Bad debt = loans to firms defaulted this period × **LGDR**. **RR (recovery) = assets / debt of the bankrupt firm, minus legal expenditure LE = 10% of the debt**. — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Riccetti et al.: a firm's failure brings bad debt that reduces the bank's net worth. The bank may then fail, or raise rates to **all** its borrowers, which spreads distress (the network accelerator). — [Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)
- Caiani et al.: firms and banks fail when they run out of liquidity or net worth turns negative. Failed firms are bailed in by their household owners. For consumption firms, creditors take temporary ownership and sell capital at fire-sale prices with a discount ι. If capital ≥ bad debt, households bear the whole loss; otherwise households and banks split it. Capital-goods firms have no collateral, so banks take the whole loss. A failed bank is recapitalised by cutting deposits pro rata until its capital ratio = **6%**. — [Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)
- Dosi et al.: firms with negative net worth or near-zero market share exit and are replaced by random copies of incumbents. The model reproduces procyclical bankruptcy rates and power-law distributed firm-level "bad debt". — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Recovery evidence: see §3.

### Inferences
- Wright's model has no balance-sheet bankruptcy. Firms close when they can't pay wages, at about 23%/month. Once loans exist, closure must say **who absorbs the unpaid debt**. The cleanest stock-flow-consistent option: the bank writes off (debt − recovered cash), reducing bank equity. Recovered cash = the firm's remaining cash balance (deposits) minus a legal cost. With no physical capital in the model, the only collateral is cash, so **recovery would be near zero** unless the owner's personal wealth is pledged (a modelling choice; see §5).
- Because firm money is mostly bank deposits, writing off a loan whose deposits have already been spent on wages **destroys bank equity but not money**. That is the channel by which defaults make the economy inflationary relative to a no-default world. The bank's equity must be tracked and must be allowed to go negative (or be recapitalised) for the books to balance.

### Gaps
- I did not verify how Delli Gatti et al. (2010) / CATS set the size of new entrants. Riccetti's U(0, 2) suggests entrants with a small fraction of the incumbents' starting equity.

---

## 3. Empirical values (with units, periods, monthly conversions)

### Takeaway
Small firms rely mostly on **bank overdrafts and credit lines** (short-term working capital), not term loans. Only about **13–25%** of firms apply for bank loans in a given 6-month window, mainly because internal funds suffice. Speculative-grade corporate default runs at **~4–5%/yr (≈0.35–0.45%/month)**, French SME 1-year default rates sit within a 0–2% band, bank-loan recovery is **~65–80%** (LGD 20–35%), and US establishment exit is **~9–10%/yr (≈0.8%/month)**. That last figure is **about 28× lower** than Wright's 23%/month.

### Cited Findings

**Bank dependence / use of finance** [EVIDENCE]
- EU firms are said to be "75–80% bank financed, compared to just 25% in the US", especially SMEs. — [EBA 2016 SME report](https://eba.europa.eu/documents/10180/1359456/EBA-Op-2016-04++Report+on+SMEs+and+SME+supporting+factor.pdf/602d5c61-b501-4df9-8c89-71e32ab1bf84)
- EU28, April–September 2015 (6 months): **bank overdrafts** were used by 32.5% of micro, 39.2% of small and 44% of medium firms. **Bank loans** were used by 13.4% of micro, 21.0% of small and 27.7% of medium firms. Leasing: 11.6% / 27.1% / 37%. Trade credit: 21%. Equity: 1.8%. Debt securities: 1.1%. — [EBA 2016 (SAFE data)](https://eba.europa.eu/documents/10180/1359456/EBA-Op-2016-04++Report+on+SMEs+and+SME+supporting+factor.pdf/602d5c61-b501-4df9-8c89-71e32ab1bf84)
- ECB SAFE, Q3 2024: **17%** of euro-area firms applied for bank loans (13% of SMEs, 25% of large firms). **54%** of those not applying cited sufficient internal funds. 3% were discouraged borrowers. **6%** of firms for which bank loans are relevant reported obstacles (6% of SMEs, 5% of large firms). A net 14% reported stricter collateral requirements. — [ECB SAFE Nov 2024](https://www.ecb.europa.eu//stats/ecb_surveys/safe/html/ecb.safe202411~451cceb0f4.en.html)
- ECB SAFE, Q1 2024: applications fell to 17% from 23%, the lowest since the survey began. — [ECB SAFE April 2024](https://ECB.eu/stats/accesstofinancesofenterprises/pdf/ecb.safe202404~580876cfb9.en.pdf)
- US Fed Small Business Credit Survey (2024 data, 2025 report): about **38%** of employer firms applied for financing, and **~52%** of applications were fully approved across products. Loans and lines of credit had lower approval rates. — [Fed SBCS 2025 report](https://www.fedsmallbusiness.org/survey/2025-report-on-employer-firms); [Chicago Fed](https://www.chicagofed.org/publications/chicago-fed-insights/2025/2024-small-business-credit-survey)
- SF Fed District (regional): **62%** of applicants sought financing to cover **operating expenses**, the most common reason. This is the closest figure to "borrowing to pay wages". — [SF Fed 2025](https://www.frbsf.org/research-and-insights/blog/community-development/2025/10/15/small-business-credit-survey-2025/)

**SME loan rates and spreads** [EVIDENCE]
- OECD Scoreboard 2024 (2022 data): the median SME interest rate rose **1.1 percentage points**, the steepest rise in Scoreboard history, but the SME-vs-large spread did not rise similarly. Collateral requirements rose instead. — [OECD Financing SMEs 2024 highlights](https://www.oecd.org/cfe/smes/Policy_Highlights_2024%20Financing%20SMEs%20Scoreboard%20FOR%20WEB%20FINAL.pdf)
- Country spreads SME vs large firms, 2024: Australia **0.76 pp**, Estonia **0.9 pp**, Greece **< 1 pp**. — [OECD Financing SMEs 2026 country profiles](https://www.oecd.org/en/publications/financing-smes-and-entrepreneurs-2026_bb7fc5c4-en/australia_991c2b32-en.html)

**Default rates** [EVIDENCE]
- Moody's global speculative-grade default rate: **4.8%** at end-2023, up from 1.8% two years earlier. US: **5.6%** (end-2023). The long-run average is quoted as **4.1%** or **4.7%** depending on source and period. — [Investment Executive](https://www.investmentexecutive.com/news/research-and-markets/bond-defaults-not-a-driver-of-economic-distress/); [Advisor.ca](https://www.advisor.ca/investments/market-insights/u-s-corporate-defaults-hit-post-pandemic-high-moodys/); [fi-desk](https://www.fi-desk.com/moodys-speculative-grade-credit-default-rate-to-rise-in-2023/)
- France, 2005–2014, Banque de France data: 1-year default rates of SMEs and large firms are plotted on a **0–2%** axis. Default rates are countercyclical, and small firms are riskier than large and medium firms throughout the cycle. — [EBA 2016](https://eba.europa.eu/documents/10180/1359456/EBA-Op-2016-04++Report+on+SMEs+and+SME+supporting+factor.pdf/602d5c61-b501-4df9-8c89-71e32ab1bf84)

**Recovery / LGD** [EVIDENCE]
- Moody's, defaults 1987–2008 (>4,000 instruments): **loans recovered 80.7%**, senior secured bonds 63.7%, senior unsecured bonds 48.9%, subordinated debt 28.7%. This is a secondary report of Moody's work. — [CFO.com](https://www.cfo.com/news/defaulted-bank-loans-face-lower-recovery-rate/671465/)
- S&P LossStats / LCD (2016): bank loans had an average discounted recovery of **78%**, against 45% for bonds. — [S&P Global](https://www.spglobal.com/content/dam/spglobal/mi/en/documents/general/From-Drexel-To-The-Credit-Crunch-Recoveries-Via-LossStats.pdf)
- Global Credit Data, SMEs with turnover < €50m: average recovery **68%** for secured facilities, **78%** with primary collateral and **~63–64%** unsecured/senior. Banks recover about **76%** on defaulted corporates. — [GCD SME report](https://globalcreditdata.org/wp-content/uploads/2026/08/gcd-sme-rr-reports-2026-1.pdf); [Trade Finance Global](https://www.tradefinanceglobal.com/posts/global-credit-data-report-banks-recover-just-76-of-debts-owed-by-corporates-which-default/)

**Firm exit** [EVIDENCE]
- US establishment exit rate in 2022: **9.6%/yr** (secondary, citing Census BDS). Entry rate in 2022: **11.6%**, and the exit rate has been roughly level over time. — [Tulsa Chamber (BDS)](https://d15k2d11r6t6rl.cloudfront.net/pub/wqpu/nqfiz1tc/az4/e5x/m1r/Business%20Dynamics%20statistics%2C%20firm%20startups%20%26%20related%20measures%20_%20Tulsa%20Regional%20Chamber%20of%20Commerce.pdf); [CRS IF12792](https://www.everycrsreport.com/reports/IF12792.html)

### Inferences (monthly conversions)
| Quantity | Annual value | Monthly equivalent | Note |
|---|---|---|---|
| Speculative-grade default | 4.1–4.8 %/yr (5.6% US 2023) | 0.35–0.41 %/month (0.48%) | proxy for risky small borrowers |
| SME 1-yr default (France) | 0–2 %/yr band | ≤ 0.17 %/month | read off chart axis, approximate |
| Establishment exit (US) | 9.6 %/yr | ≈ 0.84 %/month | includes non-default closures |
| Wright capitalist firm exit | 23 %/month | → ≈ 95.7 %/yr (survival 0.77^12 ≈ 4.3%) | ~28× the data exit rate |
| Bank-loan LGD | 1 − (0.63…0.81) | 20–37 % of exposure | secured loans at the low end |
| Policy rate 2% (Riccetti), 3% | 2–3 %/yr | 0.17–0.25 %/month | |
| SME–large spread | ~0.8–1 pp/yr | ~0.07–0.08 pp/month | |

- Since only ~13–25% of firms apply for bank loans in a 6-month window, and most cite internal funds, a realistic monthly model has a **minority of firms borrowing in any given month**. Credit then works mainly as a buffer that lets firms keep paying wages through bad months, not as everyday funding.
- The typical working-capital instrument is an **overdraft or credit line**: revolving, at most 12 months, renewed. This is an inference from the overdraft-usage data. I did not find a sourced average maturity in months.

### Gaps
- **Working-capital loan maturity in months**: no direct source found. Common practice is credit lines of ≤ 12 months, but that is unverified here.
- **Firm leverage ratios** (debt/assets or debt/equity for SMEs): not found within budget. ECB/BACH or Compustat sources would be needed.
- **Median SME interest rate level** (e.g. euro-area new SME loans ~5%/yr in 2023–24): not verified; the OECD full report was blocked (HTTP 403).
- The Fed SBCS national use-of-funds share was not found. Only the SF Fed regional 62% "operating expenses" figure is available.
- Bank-loan default rates specifically for SMEs (as opposed to rated issuers) are not directly sourced. The French chart gives only a bounded range.

---

## 4. Monetary transmission via firm credit: the cost channel and hiring

### Takeaway
When firms must borrow to pay wages, a higher interest rate raises **marginal cost** (the wage times (1 + r)). This lowers hiring and output and can **raise prices** in the short run (the "price puzzle"). Barth & Ramey find industry evidence for this. Gaiotti & Secchi find firm-level price pass-through proportional to working capital. In ABMs, the effect of rates on real activity is **non-linear and depends on margins**: with fat margins firms self-finance and rates barely matter.

### Cited Findings
- Barth & Ramey: after a monetary contraction, many US industries show falling output and **rising price/wage ratios**, consistent with a supply (cost) shock. The effects were stronger before 1979. — [NBER chapter](https://www.nber.org/books-and-chapters/nber-macroeconomics-annual-2001-volume-16/cost-channel-monetary-transmission); [NBER WP 7675](https://papers.nber.org/papers/w7675)
- Evans's comment on Barth & Ramey: the key assumption, shared with Christiano–Eichenbaum–Evans, is that firms must borrow working capital to pay the wage bill. — [NBER chapter c11066](https://www.nber.org/chapters/c11066)
- Gaiotti & Secchi (JMCB 2006): a panel of ~2,000 Italian manufacturing firms over 14 years (1988–2001), with firm-level prices and interest rates paid. They find robust evidence of a cost channel, **proportional to each firm's working capital**. It is large enough to matter for policy and is a possible explanation of the price puzzle. — [EconPapers / Banca d'Italia WP 525](https://econpapers.repec.org/RePEc:bdi:wptemi:td_525_04); [MPRA/EconWPA version](https://econwpa.ub.uni-muenchen.de/econ-wp/mac/papers/0412/0412010.pdf)
- Dosi et al. ABM: interest rates are ineffective below a threshold and above it lower growth and raise volatility, unemployment and crisis likelihood. The threshold falls as firms' mark-up falls. Rates work through a "balance-sheet channel" via firms' costs and profits. The credit multiplier (quantity) has asymmetric, strong effects on volatility. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Riccetti et al.: rate hikes interact with bank capitalisation, so the central bank should check bank capital before tightening. — [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:dyncon:v:37:y:2013:i:8:p:1626-1640)
- SAFE Q3 2024: a net 20% of euro-area firms reported that rising interest expenses were hurting profits (24% of large firms, 18% of SMEs). — [ECB SAFE Nov 2024](https://www.ecb.europa.eu//stats/ecb_surveys/safe/html/ecb.safe202411~451cceb0f4.en.html)

### Inferences
- For the hiring rule here, a natural cost-channel version is: hire a worker only if **expected revenue per worker ≥ wage × (1 + r_m · months_financed)**. With r_m ≈ 0.5–1%/month and one month of financing, the wedge is only 0.5–1% of the wage. A **pure cost channel will be quantitatively small** at realistic rates. Most of the bite will come from **quantity rationing and default/exit** (consistent with Dosi's threshold result and Caiani's literature review). Expect large hiring effects only if rates or spreads are much higher (e.g. ≥ 2%/month) or rationing tightens.
- The price-puzzle mechanism appears automatically here: higher r → fewer hires → fewer goods sold. With price = spending / goods, if spending falls less than output, **prices rise**.

### Gaps
- No sourced elasticity of employment to the lending rate was found. Ravenna & Walsh (2006) and Christiano–Eichenbaum–Evans (2005) estimates were not fetched.

---

## 5. Specific guidance for this model (output = workers; revenue from local market clearing)

### Takeaway
Use **Dosi-style gap financing plus a sales-based cap** for demand, **cash-flow-based quantity rationing** with a mild risk-priced spread for supply, and a **one-month (rolling) working-capital loan**. Write off unpaid debt against bank equity at firm closure. The biggest calibration conflict is Wright's 23%/month exit rate, which is incompatible with any realistic default/recovery parameters.

### Cited Findings
- Precedents for each component: gap financing after own funds, a debt/sales cap λ, pecking-order rationing by net worth/sales, and markup rates ([Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)). Cash-flow PD and collateral-based recovery, plus a capital-ratio-driven rate ([Caiani et al. 2016](https://doi.org/10.1016/j.jedc.2016.06.001)). Bad debt = exposure × (1 − assets/debt + 10% legal cost), with replacement entrants at small equity ([Riccetti et al. 2015](https://mpra.ub.uni-muenchen.de/63622/1/MPRA_paper_63622.pdf)).

### Inferences — [RECOMMEND] concrete rule set (all modelling choices)
1. **Demand (working capital):** at the hiring/payroll step, need = planned wage bill (Σ wages of current + intended hires) − cash. Borrow = min(need, λ·sales_{t−1} − existing debt), with **λ ≈ 1–2 months of sales**. Use λ ≈ 6 to mimic Dosi's quarterly λ = 2. Replace Wright's "hire only if cash > average wage" with "hire only if cash + available credit > average wage".
2. **Maturity:** a one-period (one-month) loan repaid out of next month's sales, rolled over if needed. This is the Dosi/Delli Gatti convention. Or a revolving line with a limit, which is closer to the overdraft evidence. Riccetti's 2-period overlapping debt is an option if rollover risk is wanted.
3. **Supply / rationing:** the bank lends if (a) its capital ratio ≥ a floor (Caiani uses 6%; Basel-like 8% is also common) and (b) the firm's expected cash flow covers debt service: PD_i = logistic((sales_{t−1} − wage bill − ς·ds)/ds). Lend only if (1 − PD)(1 + r) + PD·RR ≥ 1 + cost of funds, and otherwise cut the loan size. A simpler alternative is the Dosi pecking order: total credit ≤ k × bank equity (or × deposits), allocated by cash/sales rank.
4. **Price:** monthly r_i = r_policy/12 + spread, where spread = base (≈ 0.1–0.25%/month, i.e. 1.2–3%/yr) + slope × leverage_i (debt/sales or debt/cash). Calibrate so the SME-to-safe spread is ~1 pp/yr and the average loan rate is roughly 4–8%/yr. Those are typical recent SME levels, but they are unverified here (see Gaps).
5. **Default:** at closure (cannot pay wages, or negative net worth), bad debt = debt − min(cash, debt) + legal cost (≈ 10% of debt, as in Riccetti). This is charged to bank equity. With no physical capital, recovery is about the firm's cash. Data say 65–80% for bank loans, but those are secured by real assets. Getting recovery near the data would require an owner guarantee (seize a share of the owner's deposits), which is an explicit modelling choice for owner-run capitalist firms. Co-op and state firms can have different rules (state firms soft-budget or bailed out).
6. **Exit-rate conflict:** 23%/month closure means ~96% of firms die within a year. With lending, almost every loan to a capitalist firm would face a ~23% monthly default risk, which implies spreads of tens of percent per month at any LGD > 0. Either (a) recalibrate closure toward ~0.8%/month (BDS) or at least an order of magnitude lower, letting credit replace instant closure as a buffer, or (b) keep Wright's dynamics and accept that banks ration capitalist firms almost entirely. That would itself be an interesting result to report. Track monthly default rate and loss rate on loans, and compare them with **0.35–0.45%/month** (spec-grade) and **LGD 20–35%**.
7. **Entry:** replace closed firms with entrants holding small equity (Riccetti uses U(0, 2) against an incumbent's 10; Dosi uses copies of incumbents) so the firm count is stable and new firms are credit-dependent.
8. **Validation targets:** share of firms with a loan in any month (~15–40%, given 13–25% of firms applying per 6 months and ~40% using overdrafts); rejection/obstacle rate (~5–6% of relevant firms, rising in downturns); countercyclical default; heavy-tailed bad debt (Dosi).

### Gaps
- No ABM I read uses **output = workers with local price = spending / goods**. Calibrating the risk spread against endogenous price volatility in local markets will have to be done by simulation.
- I found no source on monthly working-capital turnover (days of payroll financed) for small firms.

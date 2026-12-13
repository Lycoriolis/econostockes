# How macro agent-based models represent productive capital, investment and its financing

Scope note: two primary texts were read in full (model sections, appendices and parameter tables):
(1) Caiani, Godin, Caverzasi, Gallegati, Kinsella & Stiglitz (2016), JEDC 69:375-408, the published version hosted by Columbia Business School; and
(2) Dosi, Fagiolo, Napoletano & Roventini, "Income distribution, credit and fiscal policies in an agent-based Keynesian model" (OFCE WP 2012-06, published JEDC 37(8), 2013), the credit-augmented K+S model, which reproduces the K+S 2010 real side in its Appendix A.
The PDFs of Dosi et al. 2010 (LEM), Assenza et al. 2015 (CESifo WP 4765) and the Kingston copy of Caiani et al. could not be fetched (TLS/DNS errors), and the web budget ran out before Eurace or Lengnick could be checked. Everything about those models is under Gaps, and none of it is presented as fact.

Sources:
- [Caiani et al. 2016, JEDC, Columbia copy](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf), cited below as "Caiani".
- [Dosi et al. 2012/2013, OFCE WP2012-06](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf), cited below as "Dosi13".
- Bibliographic only: [Dosi et al. 2010 JEDC 34(9) 1748-1767, LEM WP 2008/21](https://www.lem.sssup.it/WPLem/2008-21.html); [Assenza et al. 2015 JEDC 50:5-28, CESifo WP 4765](https://econpapers.repec.org/RePEc:eee:dyncon:v:50:y:2015:i:c:p:5-28).

---

## Q1. Dosi et al. K+S: capital sector, vintages, expansion/replacement investment, payback, scrapping, financing, rationing, parameters

### Takeaway
K+S treats capital as discrete machines. Each machine has a vintage-specific labour productivity A and a capacity of 1 unit of output per period. Investment has two parts: expansion investment, which closes the gap between the desired capital stock (desired output divided by desired utilisation) and actual capital; and replacement investment, governed by a payback rule (b = 3 periods) plus a physical scrapping age (η = 20 periods). Firms finance with internal funds (net worth) first and then bank debt. Debt is capped at λ = 2 times past sales, and the bank's total credit is capped at k = 2 times total firm deposits. Firms are served in order of net-worth/sales rank, so the lowest-ranked are rationed first.

### Cited Findings
**Structure and timing**
- Sectors: F1 capital-good firms (i) and F2 consumption-good firms (j), L^S workers, one bank, a Central Bank and a government. Capital-good firms do R&D and produce heterogeneous machines. Consumption firms combine machines and labour. [Dosi13 §3](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Timeline within a period [Dosi13 §3.1](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf):
  1. Policy is set.
  2. K-firms do R&D and send "brochures".
  3. C-firms decide production and investment, choose a supplier, order and **pay for** machines, and borrow up to a ceiling if internal funds are short.
  4. Bank credit is determined.
  5. Hiring and production take place.
  6. The consumption market opens.
  7. Firms compute net cash flow, repay due loans to the extent cash flow allows, and deposit savings.
  8. Exit and entry happen: firms with near-zero market share and/or negative net worth are replaced by random copies of incumbents, so the number of firms is fixed.
  9. **Machines ordered at the start of the period are delivered and enter the capital stock at t+1** (gestation lag).

**Capital-good sector** [Dosi13 App. A.1](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Unit cost: c_i(t) = w(t)/B_i^τ. Price: p_i = (1+μ1)·c_i with μ1 = 0.04. Unit labour cost of using the machine in C-sector: c(A_i^τ,t) = w(t)/A_i^τ.
- R&D: RD_i = ν·S_i(t−1), ν = 0.04, split ξ = 0.5 between innovation and imitation.
- Innovation succeeds with probability 1−exp(−ζ1·IN_i). Productivity jumps (1+x) with x ~ Beta(3,3) on [−0.15, 0.15], and ζ1,2 = 0.30. Imitation works the same way, weighted by technological distance.
- Machine chosen to produce: min_h [p^h + b·c^h(A^h)]. Brochures go to historical clients plus γ·HC_i new ones, γ = 0.5.

**Consumption-good firms: demand, capital and investment** [Dosi13 App. A.2](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Expectations: D^e_j(t) = D_j(t−1) (naive).
- Desired output: Q^d_j = D^e_j + N^d_j − N_j(t−1), with desired inventory N^d_j = ι·D^e_j and ι = 0.10.
- Desired capital: K^d_j = Q^d_j / cu^d, where cu^d is the desired capacity utilisation.
- **Expansion investment: EI^d_j = K^d_j − K_j** (when positive). Footnote 20: "firm capital growth rates cannot exceed a fixed maximum threshold" (Doms & Dunne 1998). The threshold value is not given in this WP.
- Capital stock K_j = Σ g_j(A^τ_i, t), the count of machines, each with production capacity normalised to 1.
- **Replacement (payback) rule:** RS_j(t) = { machines A^τ_i : p*(t) / [c(A_i,τ, t) − c*(t)] ≤ b }. Here p* and c* are the price and unit production cost of the new machine, and b = 3. In addition, **machines older than η = 20 periods are scrapped**. Gross investment I_j = EI + RI.
- The supplier is chosen as the lowest p_i + b·c(A_i), among brochures received.
- Firm productivity is the capacity-weighted average of machine A's. Unit cost c_j = w/π_j and price p_j = (1+μ_j)·c_j.
- The markup adapts to market share: μ_j(t) = μ_j(t−1)·(1 + υ·(f_j(t−1) − f_j(t−2))/f_j(t−2)), with υ = 0.01 and initial μ̄(0) = 0.20.
- Competitiveness: E_j = −ω1·p_j − ω2·l_j, where l is unfilled demand and ω = 1. Market shares follow the replicator f_j(t) = f_j(t−1)·(1 + χ·(E_j − Ē)/Ē), with χ = 1. Demand D_j = f_j·C.
- Profit Π_j = S_j − c_j·Q_j − r·Deb_j. Liquid assets: NW_j(t) = NW_j(t−1) + Π_j − cI_j, where cI_j is the internal funds spent on investment.

**Financing and credit rationing** [Dosi13 §3.4](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Pecking order: firms "finance production and investment using first their net worth". Resource constraint: c_j·Q_j + EI^d_j + RI^d_j ≤ NW_j(t−1) + Deb_j(t) (Eq. 2).
- Borrowing cap: Deb_j(t) ≤ λ·S_j(t−1), with loan-to-value ratio λ = 2 (Eq. 3; parameter table).
- Bank total credit: MTC(t) = k·Σ NW_j(t−1), with credit multiplier k = 2 (Eq. 4). Firm deposits equal their net worth.
- Allocation: the bank ranks firms by NW_j/S_j and satisfies demands in that order until MTC is exhausted. Lower-ranked firms are rationed (Eq. 5). "Only firms that are not credit-rationed can fully satisfy their investment plans." Footnote 11: the bank adjusts loan **quantity**, not the price.
- Rates: r_D = (1−ψ_D)·r and r_L = (1+ψ_L)·r, with r = 0.025, ψ_L = 0.50 (so r_L = 0.0375 per period) and ψ_D = 1 (so r_D = 0).
- Caiani et al. describe this generation of models (Dosi et al. 2012, Delli Gatti et al. 2010a, Riccetti et al.) as assuming that "loans are granted at the beginning of the period and repaid at the end", i.e. one-period loans. [Caiani p.380](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

**Other benchmark parameters** (Appendix B):
- F1 = 50, F2 = 200.
- Tax rate 0.10; unemployment subsidy 0.40 of the wage.
- Wages grow with average productivity: ψ1 = 1, ψ2 = ψ3 = 0.
- Runs are T = 600 periods × 50 Monte Carlo replications.

[Dosi13 App. B, §4](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)

**Reported results** [Dosi13 §4.1, Table 1](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Results are qualitative: "aggregate investment is more volatile than GDP whereas consumption is less volatile". Lumpy firm investment, right-skewed firm sizes and fat-tailed growth rates are all reproduced.
- Credit cycle (correlations with band-pass-filtered GDP at lag 0):
  - total firm debt +0.72, procyclical;
  - bank deposits (= firm NW) +0.016, countercyclical and lagging;
  - net worth/sales −0.56;
  - bankruptcy rate +0.35, procyclical and coincident.
- Bad debt at default is heavy-tailed, and bankruptcies cluster in time.
- Credit multiplier sweep: with markup 0.20, unemployment exceeds 15% at k = 0.25 and falls to about 2-5% for k ≥ 0.5. Effects are threshold-like.

### Inferences
- The K+S payback rule is a **cost-saving** replacement rule. It only has bite when vintages differ in productivity. In a one-good model without technical change (econostockes), it reduces to "scrap at age η", so replacement is driven purely by age or depreciation.
- K+S period length is not stated in the 2013 WP sections read. K+S papers are usually read as quarterly. **If the period is a quarter** (unverified): η = 20 means 60 months, b = 3 means 9 months, and r_L = 0.0375/quarter is about 1.25%/month. Treat these conversions as conditional.
- K+S investment demand goes to the K-sector, which employs labour (and R&D workers). So investment is aggregate demand for labour: Y = C + I + ΔN (Eq. 9). Capital goods are a separate good, priced as a markup on K-firm labour cost.

### Gaps
- Dosi et al. 2010 (original K+S) and Dosi et al. 2015 ("Fiscal and monetary policies in complex evolving economies", JEDC 52) could not be fetched. Their full parameter tables, the value of the expansion cap and cu^d, and the entry rule could not be checked. These include machine "dimK", firm-specific bank links, and Basel-type bank constraints in later versions. Recollections that the later K+S versions set cu^d = 0.75 and a max capital growth of about 0.5/period are **unverified** and should not be used without checking.
- No firm exit rate in percent per period was found in the parts of Dosi13 that were read.

---

## Q2. Caiani et al. 2016 AB-SFC benchmark: capital firms, utilisation target, investment function, durations, loans, parameters

### Takeaway
Caiani has the cleanest blueprint for econostockes-style exact accounting. Capital is batches of a single capital good with fixed capital productivity μ_K = 1 and capital/labour ratio l_K = 6.4. Each batch lasts κ = 20 quarters: it is fully productive until scrapped and amortised linearly in value at 1/κ per quarter. Investment is a desired capacity growth rate that responds to (profit rate − normal) and (utilisation − 0.8 target). Loans last η = 20 quarters with constant-share amortisation (1/20 of principal per quarter). Credit demand is the residual after a precautionary deposit buffer. Banks ration by quantity using a logistic default probability built on the firm's operating cash flow.

### Cited Findings
All from [Caiani 2016](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf).

**Agents and timing**
- Agent counts (Table 3): 8000 households, 100 consumption firms, 20 capital firms, 10 banks, and 1360 public servants. Initial workers: 4000 in C-firms and 1000 in K-firms. One period = one quarter (p.392: "one period corresponds to a quarter, 400 periods correspond to 100 years").
- Capital firms produce capital goods with **labour only**: N_k = y_k / μ_N, with μ_N = 2. Capital firms have no capital and so no collateral. (Eq. 3.3; §3.2)
- Sequence of events (§2.1):
  1. Planning.
  2. Labour demand.
  3. Prices and interest rates.
  4. **Investment decision** (desired capacity growth gives the real demand for K).
  5. Capital-good market (1): choose supplier.
  6. Credit demand.
  7. Credit supply.
  8. Labour market.
  9. Production.
  10. **Capital-goods market (2): C-firms buy capital, which is "employed in the production process starting from the next period"**.
  11. Consumption market.
  12. Interest and loan repayment (constant share of principal).
  13. Wages and dole.
  14. Taxes.
  15. Dividends.
  16. Deposit market.
  17. Bond purchases.
  18. Cash advances.
- Default: firms "may default when they run out of liquidity to pay wages or to honor the debt service, or if their net wealth turns negative" (§2.1, §3.3).

**Production (Leontief in capital and labour)**
- Desired output: y^D = s^e·(1+ν) − inv_{t−1}, with ν = 0.1 the inventory share of expected sales (Eq. 3.2).
- Expectations are adaptive: z^e_t = z^e_{t−1} + λ·(z_{t−1} − z^e_{t−1}), with λ = 0.25 (Eq. 3.1).
- Utilisation: u^D = min(1, y^D / (k·μ_K)) (Eq. 3.5). Labour demand: N^D = u^D·k / l_K (Eq. 3.4). So a firm's capacity is k·μ_K, and it needs 1/l_K workers per unit of capital in use.
- Employee turnover θ = 0.05 per quarter (Table 3).

**Pricing and profit**
- Price: p = (1+mu)·W^e·N^D / y^D, a markup on expected unit labour cost (Eq. 3.6). Note that capital cost is not in the price base.
- The markup adapts by a folded-normal step when inventories/sales is above or below ν (Eq. 3.7), with FN(0, 0.0094).
- C-firm profit (Eq. 3.8) = sales + deposit interest + Δ inventory value − wages − loan interest − **capital amortisation Σ_k (k^k·p^k)/κ**.
- Taxes 0.18. Dividends are ρ = 0.9 of after-tax profit for firms and 0.6 for banks.
- Operating cash flow OCF = after-tax profit + amortisation − Δ inventories − principal repayments. It is used for the Minsky hedge/speculative/Ponzi classification.

**Investment function**
- Desired capacity growth (Eq. 3.9):
  g^D_c = γ1·(r_{t−1} − r̄)/r̄ + γ2·(u^D − ū)/ū, with γ1 = 0.01, γ2 = 0.02, ū = 0.8 and r̄ = 0.04345 (SS-derived).
- Profit rate (Eq. 3.10): r = OCF / Σ_k k^k·p^k·(1 − age_k/κ), i.e. OCF over the depreciated book value of capital.
- Real investment demand: i^D = "the number of capital units required to replace the obsolete capital and to fill the gap between current and desired productive capacity level". Nominal I^D = i^D × the chosen supplier's price.
- Footnote 15: the "financial value of each capital batch is lowered by a constant share (1/κ) of the original purchasing value in each period, while the correspondent real stock of machinery can be used at full potential till it reaches age = κ". This is a one-hoss-shay physical life with linear accounting depreciation.
- Investment is lumpy at the micro level because a whole batch is scrapped at age κ (§5.2.2, Fig. 8).

**Finance**
- Pecking order with a precautionary buffer. Credit demand (Eq. 3.11):
  L^D_c = max{ I^D + Div^e + σ·W^e·N^D − OCF^e − D_{t−1}, 0 }, with σ = 1 (one quarter of wage bill held as deposits). K-firms use the same formula without I^D.
- Loans: "Loans last for η = 20 periods (i.e. 5 years) and are repaid following the same amortization scheme: in each period firms repay a constant share (1/η) of the original amount" (footnote 16). Multiple banks are allowed. In the text, the authors stress this as a key departure from one-period loans.
- Bank loan rate (Eq. 3.12): i^l_b = ī^l·(1±FN). Cut when the capital ratio exceeds target CR^T (the sector average), raised otherwise. Initial i^l = 0.0075/quarter, i^d = 0.0025/quarter, CB advance rate 0.005, bonds 0.0025. Minimum capital ratio 6%; mandatory liquidity ratio 8%.
- Rationing (Eq. 3.13):
  - Debt service on the first tranche: ds = (i^l + 1/η)·L^d.
  - Per-period default probability: pr^D = 1/(1 + exp((OCF − ς·ds)/ds)).
  - Risk aversion ς_c = 3.92 (C-firms) and ς_k = 21.5 (K-firms), calibrated so that the per-period pr^D = 1% in steady state.
  - Expected return is computed over a 20-period payoff tree with recovery share δ_c = capital fire-sale value / debt (δ_k = 0).
  - Banks lend if the expected return is ≥ 0; otherwise they lend the largest L ≤ L^D with non-negative expected return.
- Bankruptcy: C-firm capital is fire-sold to households at haircut ι = 0.5. Defaulted firms are bailed in by households (the owners), so **the number of firms is constant**. Banks bail in depositors to restore the 6% capital ratio. (§3.3)

**Steady-state calibration values (Appendix A.4, Table 3)**
- g_SS = 0.0075/quarter inflation; unemployment 8%; wage W = 5.
- Real capital k = 40,000, with productivity 1 and duration κ = 20; SS utilisation u = 0.8.
- K-firm markup 0.075 and C-firm markup 0.319 on unit labour cost, i.e. about 0.1 over total unit cost including amortisation.
- Initial aggregate balance sheet (Table 1):
  - C-firms: capital 53,864; deposits 25,000; loans 52,194.
  - K-firms: loans 1,298.
  - Households: deposits 80,704.
- Transaction flows (Table 2): consumption 32,971; investment 5,375; capital amortisation 4,974; wages 36,800 (C-firms 25,000; K-firms 5,000; government 6,800).

**Reported results**
- 100 Monte Carlo runs × 400 quarters (§5).
- Relative standard deviation to GDP (HP-filtered): consumption 0.79 (US 0.80); **investment 4.45 (US 4.61)**; unemployment 13.25 (US 8.22) (§5.2.1).
- Investment is pro-cyclical and coincident. The 20th-lag autocorrelation of investment is too high because of the 20-period scrapping echo (footnote 27).
- Bankruptcies: Fig. 2 plots "average firms' bankruptcies" per period. Read off the chart, the quasi-steady state is about 1.5-2 per quarter, peaking near 5 around period 100, out of 120 firms. That is roughly 1.5%/quarter, about 0.5%/month (chart reading, approximate).
- The credit gap (share of unsatisfied credit demand) is about 0.08-0.10 in the transition and about 0.005 in the quasi-steady state. The C-firm loans/deposits ratio is about 1.9-2.2 (Fig. 3).
- Bank leverage is procyclical (correlation 0.25 at lag 0) and about 1.69× as volatile as GDP.
- C-firm credit demand is "mainly driven by investment needs, whereas capital firms possibly demand credit only to fund production" (footnote 32).
- The firm size distribution is right-skewed and fat-tailed (lognormal preferred). Bad debt and bankruptcies are heavy-tailed.

### Inferences
- Monthly conversion of Caiani (quarter = 3 months):

  | Parameter | Quarterly value | Monthly equivalent |
  |---|---|---|
  | Capital life κ | 20 quarters | 60 months |
  | Accounting depreciation | 1/20 per quarter | 1/60 ≈ 1.67% per month |
  | Loan maturity η | 20 quarters | 60 months |
  | Principal repayment | 1/20 per quarter | 1/60 of original principal per month |
  | Loan rate | 0.0075 per quarter | ≈ 0.0025 per month (≈ 3% a year) |
  | Deposit rate | 0.0025 per quarter | ≈ 0.00083 per month |
  | Precautionary deposits σ | 1 quarter of wage bill | 3 months of wage bill |
  | γ1, γ2 | 0.01, 0.02 per quarter | ≈ 0.0033, 0.0067 per month (divide by 3), if capacity growth is to be spread evenly |
  | Utilisation target ū | 0.8 | 0.8 (unit-free) |

- Capital/output ratio in Caiani's steady state: k·p_k / quarterly sales ≈ 53,864 / 32,971 ≈ 1.6 quarters of consumption sales, about 0.4 years. That is far below real-economy K/Y ratios of about 2.5-3 years. It is a modelling choice, not evidence.
- Gross investment / GDP ≈ 5,375 / (32,971 + 5,375 + ...) ≈ 13-14% in the initial matrix.
- Caiani's capital gives firms **sunk, collateralisable assets and multi-period debt service**. That is the mechanism that would make a firm in econostockes survive a bad month instead of closing when the last worker leaves. Debt service on 60-month loans gives a persistent credit demand.

### Gaps
- The exact replacement formula for i^D (how many units are needed to fill the gap to g^D) is described in words only. The full equations are in the SSRN appendix (abstract_id = 2664125), which was not fetched.
- No explicit firm exit rate in percent is reported. The bankruptcy count above is read from a chart.

---

## Q3. Assenza-Delli Gatti-Grazzini 2015 (CATS with capital), Eurace, Lengnick-style models, corn models

### Takeaway
Not verified in this session: the full texts were unreachable or out of budget. The only confirmed facts are bibliographic and abstract-level.

### Cited Findings
- Assenza et al. 2015 (JEDC 50:5-28) is a two-sector macro ABM in which capital-goods producers sell durable capital to consumption-goods producers, and both sectors borrow from banks. Interaction of firms' financial conditions drives "crises" (sizable slumps with long recoveries). [EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:50:y:2015:i:c:p:5-28)
- Caiani reports that Assenza et al. (2015) assume a single "giant" bank. Their banks impose a maximum admissible loss per loan, which sets an upper bound to borrowers' credit based on the estimated probability of default. [Caiani p.380, p.385](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani reports that Eurace (Cincotti, Raberto, Teglio; Dawid et al.) is a large-scale AB-SFC model with daily/weekly timing, geography and many agent types. Van der Hoog & Dawid (2015) and Raberto et al. (2012) have banks accommodate loans as long as outstanding credit is compatible with capital requirements. [Caiani p.379-380, p.385](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani reports that Riccetti et al. (2014) set an upper bound on loans to single borrowers as a share of total loans, and that Dosi et al. (2013) cap credit by a multiple of deposits. [Caiani p.385](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences
- Taking Caiani's descriptions as given, the three families differ mainly in their **credit-supply rule**:
  - quantity cap tied to deposits (K+S);
  - cap tied to bank equity / maximum admissible loss (Assenza, Eurace);
  - expected-return / default-probability rule (Caiani).

### Gaps (unverified recollections, check before use)
- **Assenza et al. 2015.** Recollection: Leontief technology Y = min(α·N, κ·K) with capital depreciation at a constant rate; investment occurs with some probability and targets a desired capacity tied to expected demand; K-firms produce with labour only. The exact parameter values and period unit could not be confirmed.
- **Eurace.** Recollection: capital goods are bought from a single capital-goods producer; capital depreciates at a fixed monthly rate; firms finance by retained earnings, then loans, then equity, following a pecking order. Not verified.
- **Lengnick (2013, JEBO), "Agent-based macroeconomics: a baseline model".** Recollection: labour-only production with no capital, daily/monthly timing and local goods networks, which makes it close to econostockes. Not verified in this session.
- **Corn models** (one good that is both consumption and capital, e.g. "Macroeconomics from the bottom-up" / CATS variants). Not found in this session.

---

## Q4. How investment demand feeds back into goods demand and prices

### Takeaway
In both verified models, investment is spending on output produced by a separate labour-only capital sector. It therefore creates wages and employment in that sector, which raises consumption demand: a multiplier/accelerator loop. The capital good is priced as a markup on labour cost, so its price moves with wages.

### Cited Findings
- K+S national accounts: Σ Q_i + Σ Q_j = Y = C + I + ΔN. K-firms hire workers (including R&D workers) to produce machines. Machine price p_i = (1+μ1)·w/B_i. [Dosi13 Eq. 9-11](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Caiani: K-firms produce capital with labour only (μ_N = 2) and price with a markup over unit labour cost, adjusted by inventories. C-firms choose suppliers by price on a matching market (χ_k = 5 sampled suppliers; switching intensity ε_k = 3.47). Investment rises with capital prices: in the transition, real investment was stable as "lower profit margins offset the increased capacity utilization rates", and consumption-firm returns were "squeezed... by the increased prices of capital goods". [Caiani §3.1, §5.1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani's recovery phase: "the fall of capital prices reduces firms' investment-related outlays exerting a positive impact on the profit rate", which spurs investment. [Caiani §5.1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- In K+S, high profit shares produce a liquidity-trap regime in which firms keep funds idle instead of investing. Monetary policy is then ineffective. [Dosi13 §5](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)

### Inferences
- In a one-good econostockes, the closest analogue is **capital = units of the same good bought on the local goods market**. Investment then competes directly with household consumption for the same stock of the perishable good. That raises that good's price when investment booms and makes the accelerator immediate. Unlike the two-sector models, there is no separate employment effect beyond what output firms already hire.

---

## Q5. What these models report on firm exit, investment volatility, credit-to-GDP and realistic survival

### Takeaway
Exit is not modelled as a demographic process in either verified model. In both, the number of firms is held constant: dead firms are replaced (K+S) or bailed in (Caiani). They match investment volatility (about 4.5× GDP in Caiani, "more volatile than GDP" in K+S) and procyclical debt and bankruptcy rates. Neither reports a realistic firm age/survival curve.

### Cited Findings
- K+S: dead firms are replaced by random copies of incumbents, so the firm count is fixed. The bankruptcy rate is procyclical (+0.35 correlation with GDP). [Dosi13 §3.1, Table 1](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Caiani: defaulted firms are bailed in by owner households "in order to maintain the number of firms and banks constant". Bankruptcies are about 1.5-2 per quarter among 120 firms (chart). The investment relative standard deviation is 4.45, against 4.61 in US data. [Caiani §3.3, Fig. 2, §5.2.1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani explicitly criticises AB models where entrants get a stock of capital and liquidity from nowhere, which is "accounting inconsistency". It argues that entry must be financed by a transfer from someone (here, households). [Caiani §1.1, p.379](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Caiani's initial firm loans of 53,492 are about 1.4 quarters of GDP (GDP ≈ 38,000/quarter), i.e. **credit/annual GDP ≈ 0.35**. This is derived from Table 1 and Table 2. [Caiani Tables 1-2](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences
- About 0.5%/month bankruptcy in Caiani is roughly 6%/year. That is the right order of magnitude for real firm exit rates (empirical benchmarks were not checked in this session). It is about 50× lower than econostockes' 24%/month closures.
- The difference is structural. In Caiani, a firm has a capital stock, a deposit buffer of one quarter's wage bill, and dies only on illiquidity or negative net worth. In econostockes, it dies when the last worker leaves.

### Gaps
- No verified K+S figure for exit rate per period.
- No verified Assenza or Eurace exit, investment volatility or credit/GDP numbers.
- No source in this session for empirical monthly firm-exit hazards.

---

## Q6. Simplest credible design for a one-good monthly model

### Takeaway
This is a modelling choice, not evidence. Combine Caiani's mechanics with econostockes' one good:
- **capital = units of the consumption good bought on the market and stored as a durable stock**;
- **output = min(workers × a, K × μ_K)**, or a labour-plus-capital productivity bonus;
- **one-hoss-shay or geometric monthly depreciation**;
- **investment from a utilisation/profit gap rule**;
- **multi-period amortising loans (60 months)** with bank lending tied to cash flow and collateral.

### Cited Findings (building blocks)
- Leontief capital/labour with utilisation: u = min(1, y^D/(kμ_K)) and N = u·k/l_K. [Caiani Eq. 3.4-3.5](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Investment: g^D = γ1·(r−r̄)/r̄ + γ2·(u−ū)/ū, with ū = 0.8. [Caiani Eq. 3.9](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Alternative accelerator rule: K^d = Q^d/cu^d and EI = K^d − K, capped. [Dosi13 App. A.2](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Financing: L^D = max{I + Div^e + σ·wagebill − OCF^e − Deposits, 0}, with loans amortised at 1/η of principal per period. [Caiani Eq. 3.11, fn. 16](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Alternative financing: Deb ≤ λ·past sales (λ = 2 periods of sales), with net-worth/sales ranking. [Dosi13 Eq. 3](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- Delivery lag: capital bought in t is productive from t+1 in both models. [Caiani §2.1](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf); [Dosi13 §3.1](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)

### Inferences: proposed monthly design for econostockes (modelling choices)
1. **Capital good.** A firm buys whole units of the single good from sellers on its local market at market price. Bought units go into K_f, a firm-held durable stock, instead of being consumed. Money moves exactly, buyer to seller, as in any purchase. Capital is productive from next month (one-month delivery lag, as in both models).
2. **Technology.** Choose one of two forms:
   - (a) Leontief, Caiani style: output = min(a·L, μ_K·K). Each worker needs l_K units of capital (Caiani's l_K = 6.4 capital per worker, μ_K = 1 output per capital per quarter). Recalibrate so that one worker with a full capital complement produces more than today's labour-only output.
   - (b) Simpler and backward-compatible: output = L·(1 + β·min(1, K/(κ_L·L))). Labour alone still yields the current 1 unit per worker, and capital raises output per worker up to 1+β. This keeps existing firms viable, makes capital optional but profitable, and so creates credit demand causally.
3. **Depreciation.** Use one-hoss-shay vintages with life T_K = 60 months (Caiani κ = 20 quarters), or geometric δ = 1/60 ≈ 1.7%/month for integer simplicity. For whole units, apply it stochastically: each unit dies with probability δ per month.
   - Book value amortises at 1/60 per month and enters profit.
   - The scrapping echo at a fixed age gives a spurious 60-month cycle (Caiani fn. 27), which favours geometric or random lifetimes.
4. **Investment rule.** At the monthly frequency, use desired capacity growth g = γ1·(r−r̄)/r̄ + γ2·(u−ū)/ū, with ū = 0.8 and γ ≈ Caiani's quarterly values ÷ 3. Real demand = depreciation replacement + g·K. Alternatively, use the K+S rule K^d = expected output/ū, EI = max(0, K^d − K), capped at a maximum growth per month.
5. **Financing.** Use internal funds first, keeping a precautionary deposit buffer σ = 3 months of wage bill (Caiani's σ = 1 quarter). The remainder becomes a loan request with maturity 60 months and principal repaid at 1/60 per month, plus interest (≈ 0.25%/month at Caiani's rate). Banks grant if an expected-return or default-probability test using OCF passes (Caiani), or cap debt at λ·sales (K+S: λ = 2 periods of sales = 6 months of sales if K+S periods are quarters). Capital serves as collateral at a fire-sale haircut of 0.5.
6. **Exit.** Change the closure rule from "last worker leaves" to Caiani's **illiquidity / negative net worth** rule.
   - A firm with capital but no workers can re-hire, so it does not close.
   - On default, capital is fire-sold at a haircut. Write it off, or sell the units on the goods market, which preserves conservation.
   - Founders still contribute cash. Caiani insists entrants' capital and money come from someone, consistent with econostockes' exact accounting.
7. **Feedback.** Investment purchases draw down the same perishable-good supply as consumption. Expect price spikes in investment booms, which is a one-good-specific accelerator.
   - The perishable good becomes durable once installed as capital. This is a modelling choice that needs an explicit "installed" state so capital units do not perish.

### Gaps
- No verified one-good ("corn") ABM rules were found in this session to benchmark choice 1.
- Calibration targets for monthly exit hazards, investment share of GDP and credit/GDP were not checked against empirical sources here. Caiani's implied figures are about 13% investment/GDP, credit about 0.35 of annual GDP and bankruptcy about 0.5%/month. These are model outputs, not data.

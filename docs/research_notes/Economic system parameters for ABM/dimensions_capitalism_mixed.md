# Firm-level dimensions of economic systems, and how agent-based models encode capitalism and mixed economies

Target model, for reference: agents are people; a firm is an owner (or members) plus employees producing one good; goods sell in local markets on a graph that clear monthly; wages are paid from the firm's money; one treasury taxes and pays transfers.

Note on sourcing: primary texts were read in full for Wright (2005), Lengnick (2013) and Dosi et al. (2012, the K+S variant). The rest comes from abstracts, search summaries or secondary summaries, and is marked as such. Anything I could not verify this session is in the Gaps sections, not in Cited Findings.

---

## Q1. Firm-level dimensions used in comparative-systems and property-rights literature

### Takeaway
Property-rights theory splits "ownership" into two bundled rights: **control** and **residual claim** (Alchian & Demsetz 1972; Hansmann 1996). Switching between capitalism, a worker co-op and state ownership is mostly a matter of *who* holds those two rights. That choice then sets the defaults for profit distribution, wage setting, hiring and firing, entry and exit, and retained earnings. Kornai's "system paradigm" treats the dominant property form, and how it is coordinated, as the defining feature that separates capitalist from socialist systems.

### Cited Findings

**Ownership, control rights and residual claimant**
- Alchian & Demsetz (AER 1972, 62(5): 777–795): team output is hard to split among members, which creates moral hazard. A central monitor who holds the residual claim has an incentive to monitor efficiently. In their definition, the "classical firm" has joint production, several input owners, and one party common to all input contracts. That party holds the residual, can renegotiate or end any input contract (that is, hire and fire), and can sell this central position. — [Adam Brown notes on Alchian & Demsetz](https://adambrown.info/p/notes/alchian_and_demsetz_production_information_costs_and_economic_organization); [Essential Scholars, UCLA School ch.5](https://www.essentialscholars.org/sites/default/files/2023-01/essential-UCLA-school-of-economics-ch5_0.pdf)
- Critique: Fama argued that the theory still contains an entrepreneur-like employer who polices shirking because he keeps the benefits. — [Foss, SMG 2011](https://research-api.cbs.dk/ws/files/58915822/Nicolai_J_Foss_SMG_2011.pdf) (secondary summary)
- Hansmann (*The Ownership of Enterprise*, 1996) defines a firm's owners as the people who hold two formal rights: control of the firm, and the claim on its residual earnings. The two are usually held together, because those with control would otherwise have little reason to maximise residual earnings. Residual earnings means all net returns, including the net rise in the value of the firm's assets. Nonprofits are "ownerless": the people in control are barred from taking the residual. — [Hansmann 2006, "Ownership and Organizational Form"](https://arken.nmbu.no/~sigury/AOS_234/AOS234%20files/Hansmann_2006_Ownership_and_Organizational_Form.pdf); [Hansmann, "Ownership of the Firm" (Yale)](https://openyls.law.yale.edu/server/api/core/bitstreams/534a1c7c-7529-413b-a201-0a0702f2b1ba/content)
- Hansmann explains which group (investors, workers, customers or suppliers) ends up owning a firm by setting the **costs of market contracting** against the **costs of ownership**. Contracting costs include market power, lock-in, asymmetric information and long-term contracting risk. Ownership costs include agency and monitoring costs and the cost of collective decision-making. Worker ownership is predicted where workers face the worst contracting problems (for example firm-specific investment) and are homogeneous enough to govern together cheaply. — [vLex review of The Ownership of Enterprise](https://law-journals-books.vlex.com/vid/the-ownership-of-enterprise-632957573); [antidismal blog summary](https://antidismal.blogspot.com/2018/08/the-ownership-of-firms.html) (secondary; check pages before quoting)

**System level (Kornai)**
- Kornai (JEP 2000, 14(1): 27–42, "What the Change of System from Socialism to Capitalism Does and Does Not Mean") introduced the term "system paradigm". It names the capitalist and the socialist system as the two systems that dominated the 20th century. — [RePEc/EconPapers](https://econpapers.repec.org/RePEc:aea:jecper:v:14:y:2000:i:1:p:27-42); [Harvard WCFIA](https://wcfia.harvard.edu/publications/what-change-system-socialism-capitalism-does-and-does-not-mean-journal-economic)
- Kornai (2016, "The System Paradigm Revisited", *Acta Oeconomica* 66(4): 547–596) compares the main characteristics of the two systems. — [EconPapers](https://econpapers.repec.org/RePEc:aka:aoecon:v:66:y:2016:i:4:p:547-596)

**Wage setting, hiring and firing, entry and exit, investment, taxation as model rules.** These are drawn from the ABMs in Q2 and Q4.
- Wage rules found in ABMs: a fixed exogenous interval with uniform draws ([Wright 2005](https://arxiv.org/abs/cond-mat/0401053)); adaptive adjustment by the firm, depending on whether vacancies were filled ([Lengnick 2013](https://econpapers.repec.org/RePEc:eee:jeborg:v:86:y:2013:i:c:p:102-120)); and an institutional rule indexed to productivity, CPI and unemployment ([Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)).
- Taxation and transfers in K+S: the public sector taxes firm profits and wages (or profits only) and pays unemployed workers a subsidy set as a fraction of the current market wage. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)

### Inferences (mine)
A parameter table that would let the target model switch between systems:

| Dimension | Capitalist | Worker co-op | State ownership | Mixed |
|---|---|---|---|---|
| `control_holder` | single owner agent (Wright, Alchian–Demsetz) | members, one vote each | treasury or planner | private owner, subject to tax and regulation |
| `residual_claimant` | owner | members (equal or hours-weighted split) | treasury | owner after profit tax |
| `wage_rule` | owner sets it: fixed range U[wa,wb] or adaptive to vacancies | no wage in the strict sense; pay = (revenue − costs − retained) / members, or an advance plus a year-end surplus share | state pay scale (fixed range) | capitalist rule with a floor (minimum wage) |
| `hire_rule` | owner hires if money > expected wage (Wright H1) | members admit new members (needs a rule; co-ops may restrict entry) | planner allocates labour | capitalist |
| `fire_rule` | owner fires when the wage bill exceeds cash (Wright F1) | expulsion rare; pay adjusts first | soft; no firing on losses (soft budget constraint) | capitalist with notice or severance |
| `entry_rule` | any non-worker with money can hire (Wright) | a group of agents with pooled capital | treasury founds firms | capitalist |
| `exit_rule` | zero employees or negative net worth | members vote to dissolve, or insolvency | treasury bails out (soft budget) or closes | capitalist, plus unemployment benefit |
| `retained_earnings` | buffer fraction of the wage bill (Lengnick); remainder to owner | collectively owned reserve (indivisible in many co-op laws, unverified) | returned to the treasury | capitalist |
| `tax/transfer` | none (Wright) | none or same as mixed | all residual goes to the treasury | profit, wage and income tax rates; unemployment benefit as a fraction of wage |

- The key mapping problem: in a co-op, "wage" and "profit" merge into one income share. National-accounts wage share is then hard to define (see Q4).
- Kornai's "soft budget constraint" is the standard name for state firms not exiting on losses. In ABM terms it is a treasury bailout rule. I did not verify the citation this session (see Gaps).

### Gaps
- I did not retrieve Kornai's *The Socialist System* (1992) text or the property-form list in the JEP 2000 article. That part of the table rests on general knowledge, not on a fetched source.
- I did not retrieve anything from Gregory & Stuart (*Comparing Economic Systems in the Twenty-First Century*). Their standard criteria (decision-making structure, property rights, information and coordination, incentives, public choice) are from memory and need checking.
- I did not fetch the labour-managed firm literature: Ward 1958, "The Firm in Illyria" (objective = maximise income per member); Vanek; and Bonin, Jones & Putterman (JEL 1993). That literature is the most direct source for a co-op objective rule and should be added.
- I found no source for the claim that co-op reserves are indivisible by law in many countries.

---

## Q2. Wright, "The Social Architecture of Capitalism" (Physica A 346 (2005) 589–622; arXiv cond-mat/0401053)

### Takeaway
Wright encodes capitalism with about six stochastic rules and one key parameter, the wage interval [wa, wb]. Any non-worker who has enough money can hire. The probability of becoming the employer is proportional to wealth. Firms fire when cash cannot cover the expected wage bill. Revenue is drawn at random from a common pool of consumer spending. The model alone produces realistic class sizes, firm-size power laws, and wage and profit shares of about 0.55 and 0.45. Wright gives no rules for other systems in this paper.

### Cited Findings (all from the full text of [arXiv cond-mat/0401053](https://arxiv.org/abs/cond-mat/0401053) unless noted)
- **Agents and classes:** N actors, M coins. An actor is a capitalist (has employees and no employer), a worker (has an employer) or unemployed. "Firm ownership is limited to a single capitalist employer: there are no stocks or joint ownership." There is no self-employment, and only actors inside firms produce.
- **Time:** each step, one actor is drawn uniformly at random (rule S1). The time unit is a month, so each actor acts about once a month. The model is calibrated so that wages are paid on average once a month.
- **Hiring H1:** if the active actor is unemployed, pick a potential employer c from all non-workers (capitalists plus unemployed) with probability m_c / Σ m_x, that is, weighted by wealth. If m_c is greater than the average wage, c hires a. Wright notes that this lets unemployed actors form new firms.
- **Expenditure E1:** draw a random consumer b (anyone except a) and an amount uniform on [0, m_b]. The amount goes into a common pool of market value V, not to any particular firm. Wright reads capitalist spending as non-wage goods (investment or consumption). The rule also acts as an implicit saving rule.
- **Market sample M1 (revenue):** if a is employed or a capitalist, draw m uniform on [0, V], take it out of V and pay it to a's employer (or to a, if a is a capitalist). Each worker therefore brings in random revenue for the firm, which Wright calls a "weak formulation of the law of value". There is no constant capital. The revenue "is the legal property of the capitalist owner". Wright says this rule stands in for a dynamic random graph linking sellers to buyers.
- **Firing F1:** if a is an employer, fire u = max(|W_a| − floor(m_a/⟨w⟩), 0) workers, chosen at random. A firm ends when all its employees are fired and the owner becomes unemployed. Hiring happens one person at a time, but firing can happen in bulk.
- **Wages W1:** for each employee, transfer w drawn uniform on the discrete interval [wa, wb]. If the employer cannot afford it, w is drawn from [0, m_a] instead. Wright says a more concrete model would fix wage contracts for the length of employment. The capitalist owner draws no wage.
- **Parameters:** N = 1000, M = 100,000 (mean wealth 100). ω = [10, 90], chosen "on a posteriori grounds", which gives a mean wage of 50. M and N only scale the model (when M >> N), but the wage interval changes the dynamics. "A full exploration of the consequences of varying the wage parameter … is postponed to a sequel."
- **Outputs:** about 71.2% workers, 12.3% capitalists and 16.6% unemployed. Wage share has a mean of about 0.55 and profit share about 0.45. Wright compares these with empirical profit shares of 0.25–0.4 of GDP, occasionally 0.5 (Foley & Michl for the US, UK and Japan), and a US wage share near 0.54 for 1929–41. GDP in the model is the sum of firm revenues in a year. The model also reproduces Zipf firm sizes, Laplace growth rates, lognormal firm demise, exponential recession durations, and a lognormal–Pareto income distribution.
- **Mixed-economy features missing:** Wright notes that in reality "many people work for governments rather than private enterprises", and that people hold mixed wage and property income, rent, and self-employment. None of these are in the model.
- **Later replications:** Borba, Gonçalves & Anteneodo (Physica A 2025; arXiv 2410.22369) vary N, total wealth and the wage range. They find that with conserved wealth and a fixed average wage, higher wealth per capita brings more inequality. — [arXiv 2410.22369](https://arxiv.org/abs/2410.22369)
- A 2026 arXiv paper (2601.15537, "Can Rising Consumption Deepen Inequality?") revisits the model with different consumption rules, market revenues and employment regulations. — [arXiv 2601.15537](https://arxiv.org/html/2601.15537v1) (search summary only)
- A blog post adds fixed capital to the model and notes its long-standing problem of high unemployment (about 12% or more). The model's results are also reported in the book *Classical Econophysics* (Cottrell, Cockshott, Michaelson, Wright & Yakovenko 2009). — [N. Villarreal, Substack](https://nicolasdvillarreal.substack.com/p/the-social-architecture-model-now) (non-academic)

### Inferences (mine)
- Wright's model matches the target model almost one to one: an owner with employees, wages paid from firm money, and monthly timing. The main difference is that the target uses local graph markets, which replace the global pool V. Wright himself says M1 approximates a random seller–buyer graph.
- Possible system switches inside Wright's framework:
  - (a) Co-op: replace W1 plus owner retention with a split of revenue among members. Each month, give each member (revenue − retained) / n.
  - (b) State firm: the employer becomes the treasury, so M1 revenue goes to the treasury and W1 is paid from it. That pools risk and removes firm-level failure under F1.
  - (c) Mixed: add a tax on M1 revenue or on W1 wages, plus transfers to U.
- Wright's 0.55/0.45 split comes from ⟨w⟩ = 50 against mean wealth 100. In the base model the wage share is a calibration result, not an emergent one.

### Gaps
- I found no paper by Wright, or anyone else, that changes the Social Architecture rules to represent socialism, co-ops or state ownership. Searches turned up only capitalist variants. The "sequel" on wage-interval variation was not located. Wright's later work, such as his law-of-value papers and his "Marx on capital as a real god" essays, was not checked.

---

## Q3. Cockshott & Cottrell: labour-time planning, and computational encodings

### Takeaway
*Towards a New Socialism* (1993) proposes payment in non-circulating labour certificates (one hour's work earns credit for one hour), consumer-goods prices that may drift from labour values to clear markets (the gap is a signal to the planners), and computer-based planning. The closest agent-based version is Dapprich (2023), which simulates their planning scheme with agent-based consumers.

### Cited Findings
- The book's core chapters set out "efficient and democratic methods for planning a complex economy". They cover inequality, systems of payment for labour, a democratic constitution, communes and property relations. The authors argue that planning a 10-million-product economy is computationally feasible. — [Cottrell's book page (WFU)](https://users.wfu.edu/cottrell/socialism_book/)
- Cottrell & Cockshott argue that labour-time calculation is a rational procedure when "supplemented by algorithms which allow consumer choice to guide the allocation of resources". — [Cottrell & Cockshott, "Calculation, Complexity and Planning"](https://users.wfu.edu/cottrell/socialism_book/calculation_debate.pdf) (search summary)
- Dapprich (2023, *Review of Political Economy*), "Optimal Planning with Consumer Feedback: A Simulation of a Socialist Economy", builds on *Towards a New Socialism*. It simulates a socialist economy that uses opportunity-cost valuations, uses an agent-based consumer model, and runs a labour-value version for comparison. — [Westminster Research](https://westminsterresearch.westminster.ac.uk/item/x07q9/optimal-planning-with-consumer-feedback-a-simulation-of-a-socialist-economy); Dapprich's PhD thesis — [Glasgow 2020](https://theses.gla.ac.uk/81793/8/2020DapprichPhD.pdf)
- Cockshott's full text is available as a report — [dcs.gla.ac.uk tns.epub](https://www.dcs.gla.ac.uk/~wpc/reports/tns.epub)

### Inferences (mine)
- A labour-time regime in the target model would need these parameters: income per hour worked = 1 credit (equal pay; any skill multiplier is a parameter); credits cancelled on purchase (they do not circulate); a planner that adjusts each good's output toward the ratio of market-clearing price to labour value; and a treasury deduction (the book's "labour tax", from memory and unverified) to fund public goods and investment. There is no residual claimant, and entry and exit are planner decisions. This does not fit an owner-employee firm. The firm becomes a production unit with an allocated workforce.

### Gaps
- I did not obtain the exact chapter mechanics: the labour-voucher rule, the price-adjustment algorithm, and the labour-tax rate. The book's chapters (on payment and on consumer goods) should be read directly.
- I did not get Dapprich's parameter values or algorithm details, nor the Dapprich & Cockshott (2023, JEBO) input-output paper.
- I found no Cockshott-authored ABM.

---

## Q4. Other ABMs: firm rules for wages, profits, entry and exit, and whether they can be switched

### Takeaway
Mainstream macro ABMs code capitalism through: adaptive or indexed wages; profits paid out to households (often in proportion to wealth, as a stand-in for share ownership) after a retained buffer; firm replacement in place of real entry and exit; and a government that taxes profits or wages and pays unemployment benefits as a fraction of the wage. Each of these is a separate rule that could be swapped out.

### Cited Findings

**Lengnick (2013), "Agent-based macroeconomics: a baseline model", JEBO 86: 102–120** — [EconPapers](https://econpapers.repec.org/RePEc:eee:jeborg:v:86:y:2013:i:c:p:102-120); [full text (TU Wien)](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)
- There are 1000 households and 100 firms, fixed in number and infinitely lived. A month has 21 working days.
- **Goods network:** each household buys from 7 firms ("type A" links) and works for one ("type B" link). Households know only those firms' prices.
- **Wages:** a firm raises w_f if it had a vacancy last month that nobody filled. It cuts w_f if all positions stayed filled for γ months. The change is w_new = w_old·(1 ± μ) with μ ~ U[0, δ], δ = 0.019, γ = 24.
- **Hiring and firing:** driven by inventories. If inventories fall below the lower bound, the firm opens a position. If they rise above the upper bound, it fires one random worker. A firm hires or fires at most one worker per month.
- **Prices:** set with a markup on marginal cost, with bounds φ_low = 1.025 and φ_high = 1.15, adjusted by a random amount ~U[0, ϑ = 0.02].
- **Household job search:** reservation wage ω_h rises to match current pay. It falls 10% after a month of unemployment. Workers paid below ω_h search harder. Unemployed workers search with probability 1.
- **Profit distribution (end of month):** 1) pay wages; 2) keep a buffer m_buffer = χ·w_f·l_f; 3) "all remaining liquidity of the firm is distributed as profit among all households … proportional to his current liquidity". The author says this "can be seen as a proxy for stock ownership".
- **Losses:** the firm skips profit and draws down the buffer. If that is not enough, employees take a wage cut. This "allows to keep the number of firms constant and neglect firm entry and exit."
- **Result:** unemployment between 0 and 4.3%.

**Dosi, Fagiolo, Roventini (2010), "Schumpeter meeting Keynes" (K+S), JEDC 34(9): 1748–1767** — [EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:34:y:2010:i:9:p:1748-1767); rules below are from the variant in Dosi, Fagiolo, Napoletano & Roventini (2012), "Income distribution, credit and fiscal policies in an agent-based Keynesian model" — [OFCE WP 2012-06](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)
- **Markup:** μ_j(t) = μ_j(t−1)·[1 + υ·(f_j(t−1) − f_j(t−2)) / f_j(t−2)], where f is market share. Markups therefore drift around the initial peg μ̄(0). The authors say that "by tuning up and down the level of such initial mark-up rate one can vary the long-term income distribution between wages and profits". They run μ̄(0) at 0.10, 0.20 (benchmark) and 0.40.
- **Market shares** follow replicator dynamics on competitiveness.
- **Wages (economy-wide, institutional):** w(t) = w(t−1)·[1 + ψ1·ΔAB/AB + ψ2·Δcpi/cpi + ψ3·ΔU/U], where AB is average labour productivity. The 2010 paper explores "different institutional regimes" for the weights. The 2012 paper uses productivity indexation only.
- **Finance:** firms pay for production and investment from net worth first, then borrow. Debt is capped at λ times past sales.
- **Entry and exit:** firms with "near-zero market shares and/or negative net worth" exit and are replaced. The number of firms stays fixed, and entrants are random copies of incumbents.
- **Government:** taxes firm profits and wages (or profits only) and pays the unemployed a fraction of the market wage. All wages and subsidies are consumed. Benchmark experiments tax profits at 40%, redistributed as unemployment subsidies.
- **Findings:** higher markups (a lower wage share) bring more volatility, fewer full-employment periods and more crises. Higher tax and subsidy rates cut volatility and crises without much effect on average growth.

**Caiani et al. (2016), "Agent based-stock flow consistent macroeconomics: towards a benchmark model", JEDC 69: 375–408** — [EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:69:y:2016:i:c:p:375-408); [full text (Columbia)](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- A fully decentralised AB-SFC model with households, firms, banks and government, validated against empirical regularities (abstract). I could not retrieve the firm-rule details (see Gaps).

### Inferences (mine)
- **Profit-recipient switch in Lengnick:** change "proportional to household liquidity" to (a) the firm's own workers (co-op), (b) the treasury (state), or (c) after-tax to owners (mixed). This is a one-line change, and it is the cleanest switch point for the target model.
- **Lengnick's local 7-firm buying network** is close to the target's goods sold on a graph.
- **K+S institutional wage rule:** its ψ weights are already a "regime" parameter. Co-ops could be modelled with ψ set so that wages track firm revenue per worker rather than economy-wide productivity.
- **Firm replacement:** both Lengnick and K+S keep the number of firms fixed. Neither suits a model where agents found firms. Wright's endogenous entry (any wealthy non-worker hires) does.

### Gaps
- Not retrieved: Caiani et al. firm rules (wage setting from unemployment, dividend payout share, bankruptcy and recapitalisation). The Kingston eprint was unreachable.
- Not retrieved: Delli Gatti et al. (2011) *Macroeconomics from the Bottom-up* (the CATS model); Gintis (2007) "The Dynamics of General Equilibrium" Walrasian ABM; Sugarscape extensions with ownership or distribution switches. No firm-rule claims about these are made here.
- I found no ABM that explicitly switches between capitalist, co-op and state ownership.

---

## Q5. Empirical stylised facts to check a capitalist model against

### Takeaway
Labour share is roughly 0.55–0.66 depending on the measure. The ILO global share is about 0.53. The OECD median adjusted share fell from 66.1% to 61.7%. Profit share is about 0.25–0.45. About half of new US establishments survive five years and about a third survive ten.

### Cited Findings
- **Labour share:** the OECD median adjusted labour share fell from 66.1% to 61.7% (1990–2009). The G20 average adjusted share fell about 0.3 percentage points a year from 1980 to the late 2000s. — [ILO/OECD, "The Labour Share in G20 Economies" (2015)](https://g20.utoronto.ca/2015/The-Labour-Share-in-G20-Economies.pdf)
- **ILO global labour income share:** 52.9% in 2019, with a downward trend since 2004. — [ILO WESO Sept 2024 update](https://en.amwalalghad.com/wp-content/uploads/2024/09/WESO-September-2024-Updat.pdf); ILO methodology — [ILOSTAT note](https://webapps.ilo.org/ilostat-files/Documents/Labour%20income%20share%20and%20distribution.pdf)
- **Adjusted vs unadjusted:** the unadjusted share is compensation over GDP. The adjusted share adds an imputed labour income for the self-employed ("mixed income"). — [ILOSTAT note](https://webapps.ilo.org/ilostat-files/Documents/Labour%20income%20share%20and%20distribution.pdf)
- **Profit share:** 0.25–0.4 of GDP, occasionally 0.5, for the US, UK and Japan over 100+ years (Foley & Michl, as cited by Wright). The US wage share averaged about 0.54 in 1929–41. — [Wright 2005](https://arxiv.org/abs/cond-mat/0401053)
- **Firm survival (US):** 34.7% of establishments born in 2013 were still operating in 2023, and the largest drop comes in the first year. — [BLS TED 2024](https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-were-still-operating-in-2023.htm)
- About 18% of businesses that opened in March 1994 were still open in March 2017. — [BLS TED 2018](https://www.bls.gov/opub/ted/2018/18-percent-of-businesses-opening-in-march-1994-remained-open-as-of-march-2017.htm)
- An SBA tabulation of BLS data gives average five-year survival of 49.2% and two-year survival of 67.7% for 1994–2022 cohorts. This came through a search summary and was not verified against the BLS tables. — [search result; see BLS BED](https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-were-still-operating-in-2023.htm)
- Older BLS work: year-to-year survival of about 82% in the first four years, rising above 86% in year five. — [Knaup & Piazza, MLR 2007](https://www.bls.gov/opub/mlr/2007/09/art1full.pdf)
- **Firm size and growth stylised facts reproduced by Wright:** Zipf firm sizes (Axtell 2001, Science 293: 1818) and Laplace growth rates (Amaral et al. 1997). — [Wright 2005](https://arxiv.org/abs/cond-mat/0401053)

### Inferences (mine)
- In the target model, compute wage share as wages / (sum of firm revenues). Wright does the same, and his result has no self-employment adjustment. A sensible target band for the capitalist regime is 0.55–0.66.
- Monthly hazard implied by survival figures: 50% five-year survival works out to roughly 1.1% of firms exiting per month on average. Hazard is front-loaded, higher in year one.
- In a co-op regime, wage share as defined here approaches 1 minus retained earnings. Comparing it with capitalist figures is therefore a definitional artefact.

### Gaps
- No verified figures this session for annual firm entry and exit rates (for example Census BDS establishment entry rate of about 8–10%, or OECD DynEmp). No figures for within-firm vs between-firm wage dispersion (for example Song et al. 2019, QJE "Firming Up Inequality"). Both should be sourced before use.

---

## Q6. Operational meaning of "mixed economy": tax, transfer and public-sector ranges

### Takeaway
In OECD practice, a mixed economy has tax revenue of about 18–45% of GDP (average 34.1% in 2024), public social spending of about 15–30% of GDP (average around 21%), and top personal income tax rates of about 15–56% (European OECD average about 43%). In ABM terms that means a treasury with income or profit tax rates and benefits set as a fraction of the wage. That is how K+S does it.

### Cited Findings
- **Tax-to-GDP:** OECD average 34.1% in 2024 (33.7% in 2023), a record high. Denmark 45.2% (highest), France 43.5%, Austria 43.4%, Mexico 18.3% (lowest). Averages are unweighted, and 2024 figures are provisional. — [OECD Revenue Statistics 2025](https://www.oecd.org/en/publications/revenue-statistics-2025_3a264267-en/full-report/tax-revenue-trends-1965-2024_98c75833.html); [OECD Revenue Statistics 2025 landing page](https://www.oecd.org/en/publications/2025/12/revenue-statistics-2025_07ca0a8e.html)
- **Public social spending:** just over 30% of GDP in 2024 in Austria, Finland and France (highest). Several countries, including Mexico, are at or below 15%. The OECD average was about 20.5% in 2022. — [OECD social spending topic page](https://www.oecd.org/en/topics/social-spending.html); [OECD SOCX database](https://www.oecd.org/en/data/datasets/social-expenditure-database-socx.html)
- **Top statutory personal income tax rate (European OECD, 2024):** average about 42.8%. Highest: Denmark 55.9%, France 55.4%, Austria 55%. Lowest: Hungary 15%, Estonia 20%, Czech Republic 23% (low-end figures from the 2023 edition). — [Tax Foundation 2024](https://taxfoundation.org/data/all/eu/top-personal-income-tax-rates-europe-2024/); [Tax Foundation 2023](https://taxfoundation.org/top-personal-income-tax-rates-europe-2023/). The all-OECD table is OECD Table I.7. — [OECD PIT annex](https://www.oecd.org/ctp/tax-policy/personal-income-tax-rates-explanatory-annex.pdf). A third-party claim of a 46% OECD average (range 13–57%) conflicts with these figures and was not used.
- **ABM fiscal encoding:** K+S experiments vary the profit tax rate and the unemployment-subsidy rate together. The benchmark is a 40% profit tax redistributed as subsidies. — [Dosi et al. 2012](https://www.ofce.fr/pdf/dtravail/WP2012-06.pdf)

### Inferences (mine)
- Suggested mixed-economy parameters for the target model:
  - `tax_rate_income`: 0.15–0.45 flat, or progressive with a top rate of 0.15–0.56
  - `tax_rate_profit`
  - `unemployment_benefit`: a fraction of the mean wage
  - `universal_transfer`: per capita
  - All calibrated so that total tax divided by the sum of revenues lands in 0.18–0.45 and transfers in 0.15–0.30.
- A "public sector share" can be represented by state-owned firms (treasury as residual claimant) employing a set fraction of agents. This is the bridge between the "mixed" and "state ownership" regimes.
- The target model's GDP (sum of firm revenues) is a gross-output-like measure, and a single good means no intermediate inputs. Tax-to-GDP comparisons are therefore approximate.

### Gaps
- No OECD figure retrieved for general-government employment as a share of total employment (OECD *Government at a Glance* reports it, at roughly 18% on average from memory, unverified). No exact 2024 OECD-wide public social spending average. No all-OECD top-PIT table, and no corporate tax rates (OECD Corporate Tax Statistics).

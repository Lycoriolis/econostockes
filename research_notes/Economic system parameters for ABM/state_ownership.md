# State ownership of firms and market socialism: theory, empirics, and ABM encoding

Scope note: these notes cover market-socialist designs (Lange–Lerner, Roemer, Yugoslav self-management), Kornai's soft budget constraint (SBC), empirical SOE performance, residual claimancy and pay, computational/planning models, and candidate rules for the target ABM (agents = people; firm = manager or state plus employees producing one good; monthly-clearing local markets; wages paid from firm money; one treasury that taxes and pays transfers). Every factual claim carries a link. "Inferences" are my own reasoning, not claims made by the sources.

## Q1. Market socialism designs: firm-level rules (Lange–Lerner, calculation debate, Roemer, Yugoslav self-management)

### Takeaway
In Lange's model a Central Planning Board (CPB) sets prices by trial and error on excess demand, and managers follow two fixed rules (minimise average cost at given prices; produce where price = marginal cost). Profits from social capital fund investment and a social dividend paid alongside wages. Roemer's coupon socialism keeps market prices and profit-seeking firms run by hired managers, but ownership comes as equal, non-cashable coupons, so dividends work as a dispersed social dividend. Banks monitor managers. Yugoslav self-management let firms set their own prices in markets but handed control (and, in theory, the residual) to an elected workers' council. Ward's formal "Illyrian" firm maximises income per worker.

### Cited Findings
**Lange (1936–37) / Lange–Lerner**
- The planning authority sets "accounting prices" for means of production and tells enterprise managers to (a) treat those prices as parametric, (b) "choose that combination of the factors of production that minimizes average cost of production at the given prices", and (c) "fix output such that marginal cost equals price of output". Industry managers use the same P = MC rule to decide whether to expand or contract the industry. Consumers and workers choose demand and labour supply at parametric prices and wage rates. — [Cottrell & Cockshott, "Calculation, complexity and planning: the socialist calculation debate once again" (summarising Lange 1938 pp. 76–77)](https://users.wfu.edu/cottrell/socialism_book/calculation_debate.pdf)
- Price adjustment is trial and error. The CPB starts from arbitrary prices, lowers a good's price when there is a surplus and raises it when there is a shortage, until supply equals demand. — [Wikipedia, "Lange model"](https://en.wikipedia.org/wiki/Lange_model) (secondary)
- The CPB reinvests the economic profit of state enterprises according to a growth target. Profits from socially owned resources also fund a social dividend. Consumer income = wage + social dividend (each person's share of the return on socially owned capital and natural resources). — [Wikipedia, "Lange model"](https://en.wikipedia.org/wiki/Lange_model)
- Lerner's 1938 articles led Lange to revise his 1936–37 work and shaped his treatment of the social dividend. Dickinson (1933), Lerner (1934) and Durbin (1936) offered variants close to Lange's. — [Wikipedia, "Lange model"](https://en.wikipedia.org/wiki/Lange_model); [Cottrell & Cockshott, fn. 13](https://users.wfu.edu/cottrell/socialism_book/calculation_debate.pdf)
- Cottrell & Cockshott criticise Lange's system on the grounds that plan "balance seems to be left to chance". — [Cottrell & Cockshott](https://users.wfu.edu/cottrell/socialism_book/calculation_debate.pdf)

**Calculation debate (Mises, Hayek) in brief**
- Mises held that meaningful prices for producer goods must come from genuine market exchanges between independent property owners. Without private ownership of the means of production, those goods have no monetary value, so rational calculation is impossible. Mises accepted that consumer-goods markets could exist under socialism. — [Cottrell & Cockshott](https://users.wfu.edu/cottrell/socialism_book/calculation_debate.pdf)
- Mises and Hayek argued that a single body owning the means of production cannot gather the dispersed information needed to compute equilibrium prices. They also argued that trial-and-error adjustment by a bureaucracy is too slow and too politicised. — [Wikipedia, "Lange model"](https://en.wikipedia.org/wiki/Lange_model) (secondary)

**Roemer, *A Future for Socialism* (1994): coupon socialism**
- Every citizen receives an equal stock of coupons on reaching adulthood. Coupons buy shares in firms (voting and dividend rights), cannot be converted into money or transferred to others, and return to the treasury at death. Share prices are quoted in coupons. — [Shalizi, Bactra Review](https://bactra.org/reviews/future-for-socialism/); [Hahnel review, ZNet](https://znetwork.org/znetarticle/a-future-for-socialism-by-robin-hahnel)
- Firms are profit-maximising and "run by hired agents of their owners". Dividends go to coupon holders, who may hold shares directly or through mutual funds. — [Shalizi](https://bactra.org/reviews/future-for-socialism/)
- Firms cannot raise capital on the coupon stock market, so they borrow from banks. Each bank supervises a group of firms, keiretsu-style, and so monitors managers. Banks are owned partly by institutional investors and partly by government. Loan terms are mostly market-set, with state interest-rate interventions to steer investment. Firms can go bankrupt. Private start-ups must go public once they pass a size threshold. — [Shalizi](https://bactra.org/reviews/future-for-socialism/)
- Stated aim: equalise income from ownership as a means to equality of opportunity. — [Hahnel review](https://znetwork.org/znetarticle/a-future-for-socialism-by-robin-hahnel)
- Critique: Hahnel argues that dividend inequality would re-emerge because coupon prices would follow the judgements of a few skilled investors. — [Hahnel review](https://znetwork.org/znetarticle/a-future-for-socialism-by-robin-hahnel). A follow-up debate volume is *Equal Shares* (Verso, 1996, ed. E. O. Wright). — [Havens Wright Center](https://havenswrightcenter.wisc.edu/other-programs-activities/the-real-utopias-project/1994-equal-shares-making-market-socialism-work/)

**Yugoslav self-management (hybrid)**
- Ward (1958), "The Firm in Illyria: Market Syndicalism", models a labour-managed firm that maximises income (net revenue after capital and other charges) per worker. It predicts a "perverse" short-run supply response: a rise in output price lowers optimal employment and output. Ward built his assumptions from the Yugoslav legal reforms of 1952–54. — [Univ. Bologna WP 1170](https://amsacta.unibo.it/id/eprint/6872/1/WP1170.pdf); search summary of [Emerald, "The Illyrian firm and Fellner's union-management model"](https://www.emerald.com/insight/content/doi/10.1108/eb002464/full/html)
- Governance: the workers' council was elected by secret ballot for one year (1950 law). Under that law the director was at first appointed by the management board of the higher economic association, and the council could propose the director's removal. — [1950 Yugoslav text on self-management, marxists.org](https://www.marxists.org/subject/yugoslavia/self-management/1950/06/x01.htm)
- Sources disagree about later practice. One 1962 account says the director was not elected and not a member of the collective, and describes two-year council terms with no consecutive terms allowed. — [International Socialist Review 1962](https://www.marxists.org/history/etol/newspape/isr/vol23/no03/schulze.html). A 1981 report describes ~900 workers voting for a director from candidates vetted by the council. — [Christian Science Monitor, 1981](https://www.csmonitor.com/1981/1215/121553.html)
- Estrin (1984) is the standard survey and includes a chapter on Yugoslav income differentials. — [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/27251)

### Inferences
- Firm-level rule table (my synthesis of the sources above):

| Design | Price setter | Output rule | Residual claimant | Manager selection / reward |
|---|---|---|---|---|
| Lange | CPB, tâtonnement on excess demand | P = MC, min AC | State (CPB): investment fund + social dividend | Appointed; follows rules, not profit |
| Roemer coupon | Market | Profit max | Coupon holders (≈ equal per capita) | Hired by owners; bank (keiretsu) monitoring |
| Yugoslav / Illyrian | Market | Max income per worker | Workers of the firm | Elected council; director appointed or elected (varied) |
| Capitalist baseline | Market | Profit max | Wealth-weighted shareholders | Owner-chosen |

- For a monthly-clearing ABM, the Lange rule fits naturally: a state price-setter updates p ← p·(1 + λ·excess_demand/supply) each month, and state managers choose output where p = MC. This is close to many ABM price heuristics, except that the state, not the firm, moves the price.
- Roemer's scheme can be encoded without coupon markets: profits go into a pool split equally across adults (a social dividend). This is the "profit to treasury, paid out equally" rule in Q6.

### Gaps
- I did not retrieve Lange's original text (Review of Economic Studies 1936–37). The rules above come from Cottrell & Cockshott's summary and a Wikipedia page.
- I did not retrieve Roemer's book or its appendix estimating dividend gains, so I have no per-capita social-dividend figures.
- Yugoslav income-distribution rules (how net income was split between personal incomes and enterprise funds) were not found. Estrin (1984) or the Hashi (1979) thesis would be the source.

## Q2. Kornai's soft budget constraint: definition, mechanisms, effects, and a "softness" parameter

### Takeaway
An SBC exists when a supporting organisation (S-org; for SOEs, a state agency) is ready to cover all or part of a firm's deficit, and the firm expects this. Kornai, Maskin & Roland (2003) give a ready-made softness parameter: σ, the probability that a loss-making (poor-project) firm is refinanced rather than liquidated. Predicted effects: loss-makers survive, cost and innovation effort weakens, price responsiveness falls, input demand and investment run away, and generalised shortage follows.

### Cited Findings
- Definition: a firm faces a hard budget constraint (HBC) if it receives no outside support for its deficit "and is obliged to reduce or cease its activity if the deficit persists". "The SBC phenomenon occurs if one or more supporting organizations (S-organizations) are ready to cover all or part of the deficit". For SOEs, the S-org is one or more state agencies. — [Kornai, Maskin & Roland (2003), JEL 41(4):1095–1136, author PDF](https://eml.berkeley.edu/~groland/pubs/understanding.pdf); [EconPapers record](https://econpapers.repec.org/RePEc:aea:jeclit:v:41:y:2003:i:4:p:1095-1136)
- The concept originated in Kornai's study of shortage in socialist economies (Kornai 1979, 1980 *Economics of Shortage*). — [KMR 2003](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- SBCs also occur for private firms (e.g. post-socialist bailouts, agricultural and rust-belt subsidies), banks, hospitals and universities, local governments, and countries. — [KMR 2003 §2.1](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Means of softening come in three groups. (1) Fiscal: budget subsidies and tax concessions (remission, reduction, postponement), including tolerated tax arrears (Bulgaria, Romania). (2) Credit: loans to firms that would fail conservative lending tests, relaxed repayment terms, tolerated non-payment by state banks (China, Romania), and overdue trade credit (Russia, "non-payment economy"). (3) Indirect: import restrictions and tariffs. — [KMR 2003 §2.4](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Softening is often disguised: cutting recorded subsidies while relaxing tax collection or shifting to soft loans. One or two indicators can therefore mislead. — [KMR 2003 §2.4](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Expectations are essential. An unanticipated bailout is not an SBC. The syndrome works through the "SBC mentality": the more often support is given, the more firms count on it. Announcements of no more bailouts do not work without a credible institutional change. — [KMR 2003 §2.5](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Evidence on expectations: in several hundred Chinese SOEs, 1980–94, dismissing surplus labour would have cut losses by almost 40%, yet no dismissals happened (Li & Liang 1998). — [KMR 2003 fn. 14](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Primary consequence: survival of persistent loss-makers. "A key measure of the SBC syndrome is the degree to which organizations are permitted to fail". It is best measured as the exit rate among firms in serious financial difficulty. — [KMR 2003 §2.6](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Behavioural effects. (1) Weaker managerial effort to maximise profit or cut costs, weaker innovation, and rent-seeking aimed at S-orgs rather than customers. (2) Dulled price responsiveness. (3) Input demand inflated because S-orgs bear costs, which leads to shortages. (4) Over-investment in risky projects, so "runaway demand" and excessive expansion, a core explanation of generalised socialist shortage. — [KMR 2003 §2.7](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Hardening promotes restructuring, raises TFP and sheds surplus labour. Djankov & Murrell (2002) reviewed 31 studies and found hardened constraints benefited restructuring in Eastern Europe and the CIS, especially alongside private-sector growth and competition. — [KMR 2003 §2.7](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Formal softness parameter (Dewatripont–Maskin 1995 as presented in KMR). Projects are good with probability α and poor with probability 1−α. Set-up cost is 1. A poor project returns 0 in period 1. The centre then refinances with probability σ or liquidates with probability 1−σ. σ = 0 is an HBC, σ = 1 is a fully soft BC, and σ ∈ (0,1) "measures the degree to which the budget constraint is soft". A manager submits a poor project iff σB_p + (1−σ)B_L ≥ 0, i.e. σ ≥ σ* = −B_L/(B_p − B_L). The SBC arises because refinancing is ex post optimal for the centre once the set-up cost is sunk (ex ante vs ex post time inconsistency). — [KMR 2003 §3](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- KMR's Table 1 lists measurable indicators: subsidies as % of GDP or % of firms; tax arrears as % of GDP; loan arrears as % of loans; overdue trade credit; surveyed expectation of rescue; and survival of loss-makers (loss-makers as % of all firms). — [KMR 2003 Table 1](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Scale of bank bailouts: costs of up to 30% of GDP (Japan) and 27% (Mexico) (Freixas 1999). — [KMR 2003 §3.5](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- Centrally planned firms limited plan overfulfilment to about 2% (Berliner) because exceeding targets ratcheted up future targets. — [KMR 2003 §3.2](https://eml.berkeley.edu/~groland/pubs/understanding.pdf)
- An alternative, non-time-inconsistency theory treats the SBC as politicians buying excess employment with subsidies (Shleifer & Vishny 1994). — [KMR 2003](https://eml.berkeley.edu/~groland/pubs/understanding.pdf); see Q3.

### Inferences
- Two practical encodings of "softness", both consistent with KMR:
  1. **Probability form (σ):** each month a state firm with negative cash (it cannot pay its wage bill or inputs) is bailed out with probability σ. Otherwise it is liquidated. This matches Dewatripont–Maskin directly.
  2. **Share form (s):** the treasury covers a fraction s ∈ [0,1] of the deficit, and the firm exits only if the uncovered part makes it insolvent. Combine with a cap (e.g. cumulative bailouts ≤ k × monthly wage bill) to keep the fiscal cost bounded.
- To reproduce the "SBC mentality", let a manager's expected rescue probability σ̂ be an exponential moving average of observed bailout frequency. Let cost discipline weaken with σ̂, e.g. the firm stops shedding surplus labour when σ̂ exceeds a threshold, echoing the σ* threshold.
- Kornai's shortage prediction emerges in the ABM if bailed-out firms keep bidding for inputs and labour regardless of losses, while prices are fixed or sticky. With flexible monthly market clearing, the effect shows up as higher prices for inputs and labour rather than queues.

### Gaps
- I did not retrieve Kornai (1979) *Econometrica* or Kornai (1986) *Kyklos* directly. The definitions are from the 2003 survey.
- KMR give no single calibrated "σ" for real economies. Empirical softness must be proxied by indicators (subsidies/GDP, arrears, loss-maker survival), and I did not collect country values.

## Q3. Empirical behaviour of SOEs vs private firms

### Takeaway
Most studies find SOEs less productive and less profitable than comparable private firms. The gap is largest in competitive markets and small or absent in regulated or monopoly sectors. Representative magnitudes: European firms with state stakes have ~32–38% lower labour productivity and 6–8 pp lower profit margins. Chinese SOEs in 1998 had TFP ~55% and capital productivity ~34% of private levels. SOEs also tend to employ more, pay more per worker, and (before reform) exit far less.

### Cited Findings
**Survey evidence**
- Megginson & Netter (2001, JEL 39(2):321–389): "research now supports the proposition that privately owned firms are more efficient and more profitable than otherwise-comparable state-owned firms" (p. 380). Privatised-share investors earn significantly positive excess returns. — [EconPapers](https://econpapers.repec.org/RePEc:aea:jeclit:v:39:y:2001:i:2:p:321-389); quotation as given in [Mühlenkamp 2013, MPRA 47570](https://mpra.ub.uni-muenchen.de/47570/1/MPRA_paper_47570.pdf)
- Mühlenkamp (2013) argues Megginson & Netter were biased towards privatisation and tallies earlier meta-surveys. — [Mühlenkamp 2013](https://mpra.ub.uni-muenchen.de/47570/1/MPRA_paper_47570.pdf):
  - Boardman & Vining (1989), 55 studies, natural or regulated monopolies: 60% private better, 29% no difference, 11% public better.
  - Vining & Boardman (1992), 95 studies including competitive markets: 72% private better, 21% neutral, 7% public better.
  - Pommerehne (1990), 105 studies: 52% private better, 40% no difference, 8% public better.
  - Shirley & Walsh (2000), 52 studies: 62% private better, 29% no difference, 10% public better. In competitive markets, 69% private better and 31% no difference. Without competition, 38% private, 31% neutral, 31% public better.
  - Villalonga (2000), 153 studies: 68% private, 23% neutral, 9% public. Among efficiency-frontier studies only: 45/25/30%.
  - Mühlenkamp's conclusion: market structure and how efficiency is measured explain much of the variation. Profit is a poor performance measure for public firms.

**Politicians and firms (theory with stylised facts)**
- Shleifer & Vishny (1994, QJE 109(4):995–1025) model bargaining between politicians, who value excess employment L and above-market wages, B(L,w), and managers. Treasury subsidies to firms and bribes emerge in equilibrium. Raising managers' cash-flow rights reduces excess employment in profitable manager-controlled firms. Profitable firms restructure after privatisation, but unprofitable ones keep supplying political benefits in exchange for subsidies. — [Working-paper version, IPR/AgEcon](https://ageconsearch.umn.edu/record/294852/files/ipr090.pdf); [EconPapers](https://econpapers.repec.org/RePEc:oup:qjecon:v:109:y:1994:i:4:p:995-1025.)
- Examples SV cite: British Labour governments kept "vastly inefficient" coal mines open. Donahue (1989) found US municipal-service employees less productive and better paid than private counterparts. — [SV working paper](https://ageconsearch.umn.edu/record/294852/files/ipr090.pdf)

**China (Hsieh & Song 2015, BPEA)**
- SOE exit was under 1% a year in 1991–95 and rose to 13% a year in 1998–2007 after "let go of the small". Private exit was 12–13% a year in both periods. Exit exceeded 30% a year for SOEs in the bottom size decile, ~10 pp above comparable private firms. — [Hsieh & Song, BPEA 2015](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf)
- Labour productivity of state and privatised firms rose from ~60% of private levels in 1998 to ~75% in 2007. Capital productivity of SOEs was 34% of private in 1998 and 46% in 2007. TFP of surviving SOEs rose from 55% to 75% of private (privatised firms from 60% to 77%). — [Hsieh & Song](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf)
- SOE share of industrial output fell from 50% (1998) to 30% (2005). State-sector reform accounted for ~20% of aggregate TFP growth in 1998–2007. — [Hsieh & Song](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf); [NBER w21006](https://www.nber.org/papers/w21006)
- Excess employment: employment in surviving SOEs fell by 3.6 million (~40% of initial) in 1998–2007, and SOE labour shares were initially much higher than private and then fell. A 1995 CASS survey found idle "redundant" workers above 10% of employment in about half of SOEs. — [Hsieh & Song](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf)
- Private entry was 7.6% a year vs 2.1% for state firms (1998–2007). — [Hsieh & Song](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf)

**Europe and OECD**
- Across 16 European countries, 2011–2020, firms with ≥10% state participation are ~32% less productive (revenue per worker) than median private firms in the same industry, and ~35% less if fully state-owned. Across specifications they show 32–38% lower productivity, 6.3–7.8 pp lower profit margins and lower returns on assets. Indirectly owned (more arm's-length) state firms do better. In 2020 they grew employment 0.92–1.5 pp faster than private peers (COVID cushioning). — [Sanchez-Navarro, World Bank PRWP 10820 (2024)](https://documents1.worldbank.org/curated/en/099123406252440384/pdf/IDU149dc671915bcb141051b0d4105d073392111.pdf)
- In 11 Emerging European countries (Orbis, 2012–14, 6,282 SOEs), SOEs account for ~1–12% of output and ~0.5–8% of employment. They are generally less profitable (ROE, ROCE) and generally have higher average labour cost per employee than private firms, with exceptions such as Swedish and Estonian mining. — [IMF WP/17/221](https://www.imf.org/-/media/files/publications/wp/2017/wp17221.pdf.md)
- OECD (2026): across six industries, 2013–2024, SOEs were less profitable, more leveraged and invested less than comparable private firms, but were broadly similar in median size, sales and employment. The dataset covers 33,800 SOEs with USD 141 trillion in assets and 43 million employees (2024). — [OECD, Ownership and Governance of SOEs 2026](https://www.oecd.org/en/publications/ownership-and-governance-of-state-owned-enterprises-2026_b72bf04c-en/full-report); [executive summary](https://www.oecd.org/en/publications/ownership-and-governance-of-state-owned-enterprises-2026_b72bf04c-en/full-report/executive-summary_cf1a00d6.html)
- A World Bank study of Romania finds that SOEs (especially majority, direct and local ones) employ more, pay higher wages and are less productive than private firms, and cushioned COVID job and wage losses better. — search summary of [World Bank, openknowledge](https://openknowledge.worldbank.org/server/api/core/bitstreams/a44d3fcf-5af5-4872-b0e7-fca7fdbaddb5/content) (not opened; treat as secondary)

### Inferences
- Plausible ABM calibration targets for a "state" regime vs private: labour productivity at 0.6–0.75× private, through either lower TFP or over-staffing. That points to 10–40% excess employment in the early or unreformed regime, and higher wage per worker. Exit should fall towards ~1%/yr under full softness, vs ~12–13%/yr for private firms (Chinese numbers).
- Because the gap shrinks without competition, the ABM should let the SOE penalty depend on whether the local market has competing firms. That is an emergent test the model can run.

### Gaps
- The Megginson & Netter full text failed to download. I lack their tables, e.g. Megginson, Nash & van Randenborgh (1994) pre/post-privatisation changes in profitability, efficiency and employment.
- The OECD SOE Guidelines and the World Bank *Bureaucrats in Business* (1995) were not retrieved. I have no OECD figure for SOE wage premiums.
- I found no clean cross-country estimate of the SOE wage premium as a %.

## Q4. Residual claimant, use of profits, and wage-setting / pay compression

### Takeaway
In an SOE the state (treasury or ownership agency) is the formal residual claimant. In practice profits are split between dividends to the budget and retained earnings, under explicit payout rules (e.g. Lithuania: dividends ≥7% of equity and ≤80% of profit; Slovenia: ≥1/3 of net profit). Socialist wage-setting was central and compressed relative to skill. I could not retrieve numeric dispersion measures.

### Cited Findings
- Example payout rules: Lithuania requires dividends of at least 7% of equity and at most 80% of profits for limited-liability SOEs, and 50% of profits for statutory corporations. Slovenia requires at least one-third of net profits to be paid out annually. — [IMF WP/17/221](https://www.imf.org/-/media/files/publications/wp/2017/wp17221.pdf.md)
- In Lange, SOE profit goes to the CPB for reinvestment and the social dividend. — [Wikipedia, Lange model](https://en.wikipedia.org/wiki/Lange_model). In Roemer, dividends go to coupon holders. — [Shalizi](https://bactra.org/reviews/future-for-socialism/). In Ward/Illyria, net income per worker is the residual. — [Univ. Bologna WP 1170](https://amsacta.unibo.it/id/eprint/6872/1/WP1170.pdf)
- In Shleifer–Vishny, managers own fraction α of profits and the Treasury/politician the rest. The politician extracts excess employment and wages, partly paid for by subsidies t. — [SV working paper](https://ageconsearch.umn.edu/record/294852/files/ipr090.pdf)
- In China, ownership was frequently layered: e.g. a state group held 75% of a listed subsidiary (BaoSteel), and SAIC Group held 73% of SAIC Motor. — [Hsieh & Song](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf)
- Socialist wage-setting: wage rates were set centrally, and the link between pay and skill or human capital was much more compressed than in market economies. Per Phelps-Brown, compression came mainly from smaller increases above the median. The USSR and Yugoslavia had higher dispersion than Central Europe. Over 1960–89 dispersion was roughly flat in Czechoslovakia and Hungary and fell substantially in Russia and Poland after wage reforms (Atkinson & Micklewright 1992). — [UNU-WIDER RIP1](https://www.wider.unu.edu/sites/default/files/RIP1.pdf)
- Earnings dispersion rose sharply in transition after centralised wage-setting ended. — [Brainerd 1998, AER](https://web.williams.edu/Economics/brainerd/papers/aer98.pdf) (from search listing; not opened)

### Inferences
- A "state pay scale" can be encoded as a fixed grade table w_g = w_base·(1 + β·g) with small β (compressed) applied to state employees, vs a market-bid wage for private firms. The compression parameter β (or a target P90/P10 ratio) is the main lever.
- The profit rule should be explicit: fraction d to treasury (then paid out equally or spent), 1−d retained. The IMF examples suggest d from ~0.33 to 0.8 is realistic.

### Gaps
- I did not retrieve numeric P90/P10 or Gini values for socialist earnings (Atkinson & Micklewright 1992; Flemming & Micklewright 2000, Handbook of Income Distribution ch. 14, [IDEAS](https://ideas.repec.org/h/eee/incchp/1-14.html)). These are needed to calibrate β.
- No numbers on manager-to-worker pay ratios in SOEs.

## Q5. How computational and agent-based models encode state ownership or planning

### Takeaway
Cockshott & Cottrell give the most concrete algorithmic planning design: labour-time accounting, a marketing authority adjusting consumer prices to clear markets, and planners expanding goods whose price/labour-value ratio exceeds the average. I found no ABM that directly compares public and private ownership or encodes Kornai's SBC as an agent rule. Existing SBC "simulations" are analytical or CGE models.

### Cited Findings
- Cockshott & Cottrell, *Towards a New Socialism* (1993): workers are paid in labour certificates and withdraw goods of equal labour content (after tax). Goods are marked with social labour content. If supply ≠ demand, a marketing authority raises prices of goods in short supply and lowers prices of goods in surplus. Planners then expand output of goods with above-average price/value ratios and cut those below. In long-run equilibrium the ratio is 1 (after Strumilin). Each period's plan is balanced in "computer time" by input–output or a "harmony" algorithm. — [Cottrell & Cockshott, calculation debate paper](https://users.wfu.edu/cottrell/socialism_book/calculation_debate.pdf); [Wikipedia, Towards a New Socialism](https://en.wikipedia.org/wiki/Towards_a_New_Socialism); [full text (epub)](https://www.dcs.gla.ac.uk/~wpc/reports/tns.epub)
- Whalley & Zhang (NBER w12780) numerically simulate Chinese SOE responses to trade reform, with politically appointed managers who expect state banks to recapitalise non-performing loans. This is an SBC assumption in a non-agent-based model. — [NBER w12780](https://nber.org/system/files/working_papers/w12780/w12780.pdf) (search summary)
- Macro ABMs with firm entry and exit and bank credit (e.g. a Spain SAM-calibrated ABM, where interest rates rise with default probability) contain no state firms, but provide hooks for adding a soft-credit channel. — [arXiv 2208.13254](https://arxiv.org/pdf/2208.13254); [arXiv 2409.04876](https://arxiv.org/pdf/2409.04876)

### Inferences
- The Lange and Cockshott price rules are both monthly tâtonnement rules on excess demand and map directly onto the target model's monthly local-market clearing. The difference is who moves the price (the state vs the firm) and whether the output response is centrally planned or firm-chosen.
- Dewatripont–Maskin's σ is a natural single parameter for an ABM SBC, given the absence of a canonical ABM.

### Gaps
- No ABM comparing public and private ownership was found in the searches run. This is a genuine search gap: more specific queries ("agent-based zombie firms", "ABM public enterprise", "agent-based market socialism") were not run within the call budget.
- The exact form of the Cockshott–Cottrell harmony function was not retrieved.

## Q6. Candidate rules to encode state ownership in the target ABM

### Takeaway
Each proposed rule has a direct literature anchor. Profit to treasury paid equally is Lange's social dividend or Roemer's equal coupons. Appointed managers is the Lange, SOE and early-Yugoslav practice. Losses covered up to a softness parameter is Dewatripont–Maskin σ. A fixed state wage scale is socialist central wage-setting. Exit only if not bailed out is the KMR "survival" consequence. Below is a concrete rule set. All of it is inference built on the cited findings.

### Cited Findings
- Profit to a central fund plus a social dividend: [Lange model](https://en.wikipedia.org/wiki/Lange_model). Equal per-capita ownership claims: [Shalizi on Roemer](https://bactra.org/reviews/future-for-socialism/).
- Softness as refinancing probability σ ∈ [0,1], with a manager threshold σ*: [KMR 2003](https://eml.berkeley.edu/~groland/pubs/understanding.pdf).
- Central wage-setting with compressed skill differentials: [UNU-WIDER](https://www.wider.unu.edu/sites/default/files/RIP1.pdf).
- Excess employment and wages as political benefits paid for by subsidies: [Shleifer & Vishny](https://ageconsearch.umn.edu/record/294852/files/ipr090.pdf).
- Calibration targets: SOE labour productivity ~60–75% and TFP ~55–75% of private, SOE exit <1%/yr when soft vs 12–13%/yr private ([Hsieh & Song](https://www.brookings.edu/wp-content/uploads/2016/07/2015a_hsieh.pdf)); 32–38% lower productivity and 6–8 pp lower margins ([World Bank PRWP 10820](https://documents1.worldbank.org/curated/en/099123406252440384/pdf/IDU149dc671915bcb141051b0d4105d073392111.pdf)).

### Inferences (proposed rule set, my design)
1. **Ownership flag** `owner ∈ {private, state}`. State firms hold their own cash account, separate from the treasury, so losses are visible.
2. **Residual / profit rule:** at month-end, profit π = revenue − wages − inputs. If π > 0, transfer d·π to the treasury (d ∈ [0.33, 0.8], or d = 1 for pure Lange) and retain (1−d)·π. The treasury pays the transferred profit out as an equal per-capita social dividend (Lange/Roemer), or pools it with tax revenue under existing transfer rules.
3. **Manager selection:** the manager is appointed by the treasury/state from the population, not by wealth. Options: random, by tenure/skill, or by the workers in a Yugoslav variant. Manager pay is on the state scale, with no profit share (α = 0 in SV terms). An optional bonus α > 0 tests the SV prediction that cash-flow rights reduce excess employment.
4. **Pricing and output:** (a) "state-firm-as-market-player": same rules as private firms; or (b) "Lange": the treasury/planner sets p_{t+1} = p_t·(1 + λ·(D−S)/S), and the firm sets output where p = MC (or hires up to the labour implied by planned output).
5. **Wages:** fixed grade scale w_g = w_base·(1 + β·g), with β small (compressed). w_base is indexed to the average private wage or set politically. Optionally add a premium (SOEs pay more per worker: [IMF](https://www.imf.org/-/media/files/publications/wp/2017/wp17221.pdf.md), [SV](https://ageconsearch.umn.edu/record/294852/files/ipr090.pdf)).
6. **Employment:** a political employment floor, L ≥ (1+e)·L*, where L* is the profit-maximising level and e ≈ 0.1–0.4. Alternatively, no layoffs while the firm expects bailouts (σ̂ ≥ σ*), echoing the Li & Liang finding of no dismissals despite ~40% potential loss cuts.
7. **Soft budget:** if the firm's cash < 0 (cannot meet payroll), then with probability σ the treasury covers share s of the deficit (s = 1 for a full bailout), financed by taxes or debt. Otherwise the firm is liquidated: workers are released and assets go to the treasury. A cumulative cap prevents runaway fiscal cost.
8. **Expectations:** σ̂_t = (1−ρ)σ̂_{t−1} + ρ·1[bailout observed], used in rules 6 and for cost effort, e.g. an input-efficiency penalty proportional to σ̂.
9. **Exit:** only via failed bailout or an explicit privatisation/closure policy ("let go of the small").
10. **Validation targets:** exit-rate gap, productivity ratio, excess employment, wage compression, and treasury subsidy as % of output (KMR Table 1 indicators).

### Gaps
- No empirical estimate maps directly to σ or s. These must be swept as free parameters or calibrated indirectly via exit rates and subsidy/GDP.
- The calibration of β (pay compression) awaits Atkinson–Micklewright figures (see Q4).

# Firm demography (entry, exit, survival) and the mechanisms behind it, for econostockes

Conventions: "E" = empirical evidence, "M" = a modelling choice in some model, "D" = derived here by arithmetic (not in the source). Monthly hazards are derived from annual or cumulative figures assuming a constant hazard within the period, using h_month = 1 - S^(1/months). That assumption is a simplification: real hazards fall with age (see Q1).

## Q1. Empirical survival curves, exit by age and size, share of nonemployer firms

### Takeaway
About 20% of new US establishments are gone after 1 year, about 50% after 5 years and about 65% after 10 years. That is a monthly hazard of about 1.8% in the first year, falling to about 0.4% per month for firms aged 21 to 25 (D). The aggregate exit rate of US employer firms is 7.5 to 9.5% per year, about 0.65 to 0.83% per month (D). Median life of a new establishment is about 5 years. econostockes's 3 to 4 months is about 15 times too short, and its about 24% monthly exit rate is about 30 times too high.

### Cited findings
- E, BLS BED: survival of private-sector establishments, as % of the birth cohort still operating (year ended March) — [BLS BED Table 7](https://www.bls.gov/bdm/us_age_naics_00_table7.txt):
  | Cohort | 1 yr | 2 yr | 5 yr | 10 yr | 15 yr |
  |---|---|---|---|---|---|
  | 1994 | 79.6 | 68.1 | 49.6 | 33.6 | 25.5 |
  | 2000 | 78.4 | 66.0 | 48.2 | 32.9 | 26.3 |
  | 2005 | 80.1 | 68.7 | 46.8 | 33.8 | 25.5 |
  | 2010 | 78.6 | 68.6 | 51.1 | 35.3 | 25.5 |
  | 2015 | 79.6 | 69.1 | 50.2 | 34.6 | n/a |
  | 2020 | 80.9 | 72.3 | 51.3 | n/a | n/a |
- E: of establishments born in 2013, 34.7% were still operating in 2023. Mining, quarrying and oil and gas had the lowest 10-year survival (24.5%) — [BLS TED 2024](https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-were-still-operating-in-2023.htm).
- E: survival curves have a similar shape whatever the birth year. 1-year survival was lowest for the 2001 and 2008 cohorts, both recession years. BED dates an establishment's birth from its first quarter of positive employment and measures survival at the establishment level, not the firm level — [BLS BED age FAQ](https://www.bls.gov/bdm/bdagefaq.htm); [BLS entrepreneurship page](https://www.bls.gov/bdm/entrepreneurship/entrepreneurship.htm).
- D: monthly hazards implied by the BED numbers. A 1-year survival of 0.80 gives about 1.84% per month in year 1. A 5-year survival of 0.50 gives an average of about 1.15% per month over years 1 to 5. A 10-year survival of 0.34 gives an average of about 0.90% per month over 10 years. With about 50% survival at 5 years, the median life of a new establishment is about 5 years (about 60 months).
- E, Census BDS, US employer firms 1977 to 2014: the aggregate firm exit rate fell steadily from about 9.5% to about 7.5% per year. Average firm size rose from about 20 to about 24 employees. Within each age group, exit rates have no trend; exit falls with age — [Hopenhayn, Neira & Singhania, NBER w25382](https://www.nber.org/papers/w25382.pdf).
- E, BDS annual exit rate of firms by age, averaged over 1977 to 2014 (Table 2 of the same paper), with the monthly hazard derived here (D):
  | Firm age (yrs) | 1 | 2 | 3 | 4 | 5 | 6–10 | 11–15 | 16–20 | 21–25 |
  |---|---|---|---|---|---|---|---|---|---|
  | Exit %/yr (E) | 21.85 | 15.86 | 13.43 | 11.68 | 10.48 | 8.30 | 6.40 | 5.56 | 4.99 |
  | ≈ %/month (D) | 2.03 | 1.43 | 1.20 | 1.03 | 0.92 | 0.72 | 0.55 | 0.48 | 0.43 |
  | Avg size (employees, E) | 7.73 | 8.46 | 9.14 | 9.77 | 10.36 | 11.98 | 15.08 | 18.81 | 24.03 |
  Age-0 firms average 6.05 employees — [NBER w25382](https://www.nber.org/papers/w25382.pdf).
- E: the aggregate exit rate is the cohort-share-weighted average of age-specific hazards. Because hazards fall with age, an older age distribution lowers aggregate exit — [NBER w25382](https://www.nber.org/papers/w25382.pdf).
- E: "up or out". Young firms that survive grow faster than mature firms, but young firms exit at much higher rates. Once age is controlled for, size has little independent link to growth. Startups are about 3% of employment but almost 20% of gross job creation — [Haltiwanger, Jarmin & Miranda, NBER w16300 / REStat 2013](https://www.nber.org/papers/w16300); [NBER Digest](https://nber.org/digest/feb11/w16300.html).
- E: Axtell's background figures put US firms with employees at 5.7 to 6.0 million, of which about 100,000 exit per month (citing Fairlie 2012), about 1.7% per month — [Axtell, Endogenous Dynamics of Multi-Agent Firms (GMU WP)](https://cmepr.gmu.edu/wp-content/uploads/2017/09/Firms-v3.pdf) (figure from the search snippet; not checked in the full text). Note that this is higher than the BDS annual figure converted to monthly (about 0.7%). Monthly or quarterly measures pick up short-lived and temporary exits that annual snapshots miss.
- E, older figure: for 1989 to 1997, Cook & Ormerod report an average of 5.73 million US firms with about 611,000 deaths per year, about 10.7% per year or about 0.94% per month (D) — as quoted in [Wright 2005, arXiv cond-mat/0401053](https://arxiv.org/abs/cond-mat/0401053).
- E, Eurostat: the EU 5-year survival rate of enterprises born in 2014 and still active in 2019 was 45%. It was 29% in Lithuania and 62% in Belgium and Sweden. That is about 1.3% per month (D) — [Eurostat Key figures on European business 2022](https://ec.europa.eu/eurostat/cache/htmlpub/key-figures-on-european-business-2022/business_dynamics.html). In 2022 the EU enterprise birth rate was 10.5% and the preliminary death rate 8.7% per year (about 0.76% per month, D) — [Eurostat news 2024](https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20241025-2). Eurostat counts a death only if the enterprise is not reactivated within 2 years. Eurostat enterprises include those with no employees.
- E, Portugal: of manufacturing firms created in 1983, one fifth died in their first year and only 50% survived 4 years — [Mata & Portugal 1994, J. Ind. Econ.](https://ideas.repec.org/a/bla/jindec/v42y1994i3p227-45.html).
- E, nonemployers: the US had 29.8 million nonemployer businesses in 2022, about 6.8% of the economy ($1.7 trillion) — [Census 2022 Nonemployer Statistics](https://census.gov/newsroom/press-releases/2024/2022-nonemployer-statistics.html). The employer share of all US businesses fell from 24.6% in 2012 to 21.6% in 2023, so about 78% of US businesses have no employees — [Census 2025 story](https://census.gov/library/stories/2025/07/nonemployer-business-growth.html).

### Inferences
- A realistic target band for econostockes employer firms: aggregate exit of about 0.6 to 0.9% per month, a first-year hazard of about 2% per month, falling to about 0.4 to 0.5% per month for firms 20 or more years old. Survival should be about 80% at 12 months, about 50% at 60 months and about 35% at 120 months. A falling hazard with age matters as much as the level: a constant-hazard model at 0.75% per month would give 41% survival at 10 years, not about 34%, and too many old firms.
- The model's "capitalist firm" corresponds to an employer firm, so use the BDS or BED employer figures, not Eurostat figures that include sole proprietors. In Wright's class scheme, the 78% nonemployer share maps onto self-employment, which Wright's model explicitly lacks.

### Gaps
- I did not retrieve BLS BED quarterly establishment death rates, which would give a direct sub-annual hazard. The BDS monthly figures above are derived.
- No exit-by-size table was retrieved; only the size-by-age figures above. The literature finding that small firms exit more is summarised under Q2 via Mata & Portugal, not as a table.

## Q2. Why firms exit: demand, cash flow, owner choice; sunk capital, startup size and liquidity buffers

### Takeaway
The robust micro evidence is that larger startups, multi-plant firms, entry into growing industries and owners with more capital or credit survive longer. Wealth or liquidity also governs who enters at all. Causality from capital to survival is plausible but confounded with selection on ability.

### Cited findings
- E: failure of new Portuguese firms falls with start-up size, with the number of plants and with the industry growth rate. It rises with the extent of entry in the industry — [Mata & Portugal 1994](https://econpapers.repec.org/RePEc:bla:jindec:v:42:y:1994:i:3:p:227-45).
- E: size is an important determinant of survival, especially for de novo entrants. Current size predicts failure better than initial size, so the firm's post-entry trajectory matters — [Mata, Portugal & Guimarães 1995, IJIO, via search summary](https://ideas.repec.org/a/bla/jindec/v42y1994i3p227-45.html) (abstract-level only).
- E: wealthier people are more likely to become entrepreneurs. Evans & Jovanovic attribute this to capital (liquidity) constraints, not to the wealthy being better entrepreneurs, and estimate the constraint's tightness with NLS young men — [Evans & Jovanovic 1989, JPE 97(4)](https://ideas.repec.org/a/ucp/jpolec/v97y1989i4p808-27.html). Cressy (2000) argued the effect could come from risk aversion, but a later replication found a positive wealth effect holding even with risk aversion controlled — [edegan summary](https://edegan.com/wiki/Evans_Jovanovic_(1989)_-_An_Estimated_Model_Of_Entrepreneurial_Choice_Under_Liquidity_Constraints).
- E: having a bank loan correlates negatively with survival in raw data, but is a positive predictor of startup survival once other factors are controlled for. Non-bank loans correlate positively with survival — [Astebro & Bernhardt 2003, J. Econ. Bus.](https://ideas.repec.org/a/eee/jebusi/v55y2003i4p303-319.html); [Census CES WP 99-4](https://ideas.repec.org/p/cen/wpaper/99-4.html).
- E: access to long-term bank debt at birth raises startup survival, and the effect persists over time — [Banco de Portugal WP 2019-19](https://www.bportugal.pt/sites/default/files/anexos/papers/wp201919.pdf) (search summary; details not checked).
- E, Kauffman Firm Survey, 2004 cohort: 56% survival after 6 years of operation (about 0.8% per month, D). Owners older than 45 were more common among survivors to 2008 — [KFS overview](https://www.kauffman.org/reports/kauffman-firm-survey-series/an-overview-of-the-kauffman-firm-survey-20042008/). On average, pre-revenue firms hold twice as much capital from bank loans as from insiders, so outside debt matters even at founding — [Robb & Robinson, Capital Structure Decisions of New Firms](https://leeds-faculty.colorado.edu/bhagat/Robb-Robinson-New-Firm-Financing.pdf). Racial gaps in startup capital are smaller among surviving firms than in the full sample. This suggests survivors are selected on capital — [Fairlie, Robb & Robinson 2022, Mgmt Sci](https://rfairlie.sites.ucsc.edu/files/2023/08/ms-2022-black-white-financing.pdf).
- E: firms born in recessions (2001, 2008) have lower 1-year survival, consistent with a demand channel — [BLS BED FAQ](https://www.bls.gov/bdm/bdagefaq.htm).
- M, theory: in Hopenhayn-type models, exit happens when continuation value falls below the exit value, with a productivity threshold s*. Selection plus growth produces hazards that fall with age — [NBER w25382](https://www.nber.org/papers/w25382.pdf).

### Inferences
- Three causal channels that econostockes lacks and that the evidence supports:
  1. Sunk or illiquid capital. The owner loses it by closing, which raises the bar for exit.
  2. A cash or net-worth buffer. A temporary revenue shortfall is absorbed rather than immediately firing everyone.
  3. Startup size. Bigger initial firms have more workers to shed before reaching zero, which in a "close when the last worker leaves" model lowers the hazard mechanically.
- The empirical finding that current size predicts failure better than initial size suggests the model should let shocks accumulate in a stock (net worth) rather than act period by period.

### Gaps
- Cabral (sunk costs, firm dynamics and survival) was not retrieved. I cannot cite his specific claims; it should be checked separately.
- I found no clean causal estimate of how much survival rises per dollar of startup capital. The KFS and Astebro evidence is correlational, or causal only with caveats.
- No survey breakdown of exit reasons (demand, cash flow, retirement, sale of the business) was retrieved. Note that some "exits" are voluntary closures of profitable firms, for example retirement or sale.

## Q3. Wright's model (2005) and Axtell's firms model: what they report, and why lives are short

### Takeaway
Wright (2005) himself reports that his model's firms die far too fast. On average 18 of about 123 firms die each month, about 14.6% per month (D), an implied mean life of about 7 months (D). He attributes this to the model having no material goods and no persistent demand. The mechanism is that firms hold only cash, fire deterministically whenever cash is below the wage bill, and close when the last worker is fired. Firms have no buffer and nothing sunk.

### Cited findings
- M: Wright's SR model has N = 1,000 actors and M = 100,000 coins (mean wealth 100). Wages are drawn from [10, 90] (mean 50). One "month" is N activations, so each actor is paid on average once per month — [Wright 2005, arXiv](https://ar5iv.labs.arxiv.org/html/cond-mat/0401053).
- M, hiring rule H1: an unemployed actor picks a potential employer among non-workers, weighted by wealth. The employer hires only if its money exceeds the average wage (50). New firms form when an unemployed actor is hired by another unemployed actor with enough money — [Wright 2005](https://ar5iv.labs.arxiv.org/html/cond-mat/0401053).
- M, firing rule F1, deterministic: fire u = max(|W_a| − ⌊m_a/⟨w⟩⌋, 0) randomly chosen workers. That is, fire whenever current money cannot cover the expected wage bill. "If all employees are fired then the firm ceases trading" and the owner becomes unemployed — [Wright 2005](https://ar5iv.labs.arxiv.org/html/cond-mat/0401053).
- M, revenue: each employed active actor draws a random "market sample" of other actors' spending, so revenue is a game of chance — [Wright 2005](https://ar5iv.labs.arxiv.org/html/cond-mat/0401053).
- E vs M: the model's firm demises per month follow a lognormal distribution, matching the shape Cook & Ormerod found in US data (1989–1997). But "on average 18 firms die each month and therefore on average 216 firms die each year, a figure in excess of the 123 firms that exist on average." Wright attributes the excess to the model's abstraction "from the material nature of the goods … and any persistent demand for them", and says the model must be extended with "the forces of production" — [Wright 2005](https://arxiv.org/abs/cond-mat/0401053).
- M: other reported outputs. The firm-size distribution is a power law with α = 1.038 (Axtell's US 1997 value is 1.059). The class shares are 71.2% workers, 12.3% capitalists and 16.6% unemployed. There is no self-employment. The paper does not report a firm lifetime or age distribution — [Wright 2005](https://ar5iv.labs.arxiv.org/html/cond-mat/0401053).
- M, Axtell: simple agents self-organise into teams with increasing returns, run at full US scale (120 million agents). Stationary distributions of firm sizes, ages, growth rates, wages and job tenure emerge despite constant adaptation by agents — [Axtell, Endogenous Dynamics of Multi-Agent Firms](https://cmepr.gmu.edu/wp-content/uploads/2017/09/Firms-v3.pdf); [LEM version](https://www.lem.sssup.it/WPLem/documents/axtell.pdf).

### Inferences
- D: econostockes's about 24% per month is even worse than Wright's own about 14.6% per month. Both come from the same structure: a firm whose state is only (cash, worker list), with hiring gated on cash > ⟨w⟩ and immediate firing on cash < wage bill. A single bad month of random revenue empties a small firm. A 1-worker firm, by far the most common in a Zipf distribution, closes on its first shortfall.
- What would lengthen lives through causes rather than an imposed rate: (a) firing that responds to a smoothed or expected revenue, or to net worth over a horizon, not current cash; (b) capital the owner loses on closing (sunk), or that has a fire-sale value below book; (c) credit lines that bridge shortfalls; (d) persistent customer demand (Wright's own diagnosis).

### Gaps
- I did not retrieve Wright 2008 or his later "Implicit microfoundations" papers, so I cannot say whether they report lifetimes.
- I could not read Axtell's full text (the PDF exceeded fetch limits), so his model's exit rule (presumably the firm disappears when its last agent leaves) and his firm-age and lifetime results are unconfirmed here.

## Q4. How macro ABMs get realistic exit rates (Dosi K+S, Caiani, Assenza CATS, Axtell)

### Takeaway
Mainstream macro ABMs do not let firms die through gradual worker loss. Firms exit by bankruptcy (negative net worth or illiquidity) or by tiny market share, and are usually replaced one for one, so the number of firms stays fixed. Persistence comes from net-worth buffers, durable capital and credit. The exit rate is endogenous but held in check by the size of those buffers.

### Cited findings
- M, Caiani et al. 2016 (AB-SFC benchmark): "Firms and banks may go bankrupt when they run out of liquidity or if their net-wealth turns negative." Defaulted firms are "bailed in by households … in order to maintain the number of firms and banks constant." When a consumption firm defaults, ownership passes to its creditors, who recover part of their loans through fire sales of its physical capital to households, at a discount share ι. Capital firms have no collateral, so banks bear the whole loss. Banks default when net worth is negative and are restored to the 6% capital ratio by bailing in depositors — [Caiani et al. 2016, JEDC 69:375–408](https://econpapers.repec.org/RePEc:eee:dyncon:v:69:y:2016:i:c:p:375-408).
- M, Caiani: one period is a quarter (400 periods = 100 years). Real capital lasts 20 periods (5 years) before it is scrapped, and loans also last 20 periods. The distribution of firms' bankruptcies across periods is right-skewed (skewness 1.97) and compatible with a power law (p = 0.29) — [Caiani et al. 2016](https://econpapers.repec.org/RePEc:eee:dyncon:v:69:y:2016:i:c:p:375-408).
- M, Dosi, Fagiolo & Roventini 2010 "Schumpeter meeting Keynes" (K+S), JEDC 34(9):1748–1767 — [RePEc](https://econpapers.repec.org/RePEc:eee:dyncon:v:34:y:2010:i:9:p:1748-1767). The full text could not be fetched (certificate error on lem.sssup.it), so the rule below is from my prior knowledge and NOT verified here: firms exit when their market share falls to near zero or their net liquid assets turn negative. They are replaced one for one by entrants whose capital stock and liquid assets are random fractions of incumbents' averages.
- M, background: Delli Gatti, Di Guilmi, Gallegati & Gaffeo 2004, "Bankruptcy as an exit mechanism for systems with a variable number of components", Physica A — cited in [Caiani et al. 2016](https://econpapers.repec.org/RePEc:eee:dyncon:v:69:y:2016:i:c:p:375-408). This is the CATS-lineage origin of net-worth bankruptcy.

### Inferences
- What econostockes can borrow: an exit rule on net worth (owner cash plus the value of capital minus debt) below zero, or a liquidity failure after credit is exhausted, instead of "last worker leaves". If capital is sunk or sold at a discount (Caiani's ι), the owner has a reason to keep going through losses. That reproduces the falling hazard: young firms have thin buffers, while survivors have accumulated retained earnings.
- Keeping the number of firms fixed (Caiani, K+S) is itself a modelling choice and would break Wright-style class emergence. Econostockes should keep endogenous entry, gated by wealth or credit, which is consistent with Evans & Jovanovic.

### Gaps
- Assenza, Delli Gatti & Grazzini 2015 (CATS) could not be checked; the exact bankruptcy and replacement rule and the initial net worth of entrants are unverified.
- No calibrated per-period bankruptcy rate was found for Caiani or K+S. Whether they hit about 0.7 to 1.2% per month (about 2 to 3.5% per quarter) is unknown from these sources.

## Q5. Do firms with more capital survive longer?

### Takeaway
Yes, directionally. Larger startup size, bank credit at birth and long-term debt predict survival, and wealth predicts entry. Much of this is correlational and mixed with selection on ability and project quality. The evidence supports capital as one causal channel, not a clean elasticity.

### Cited findings
- E: Mata & Portugal 1994 and Mata, Portugal & Guimarães 1995: start-up size lowers the failure hazard — [IDEAS](https://ideas.repec.org/a/bla/jindec/v42y1994i3p227-45.html).
- E: Astebro & Bernhardt 2003: a bank loan is a positive ceteris-paribus predictor of survival — [IDEAS](https://ideas.repec.org/a/eee/jebusi/v55y2003i4p303-319.html).
- E: Banco de Portugal 2019: access to long-term bank debt at birth raises survival persistently — [WP 2019-19](https://www.bportugal.pt/sites/default/files/anexos/papers/wp201919.pdf).
- E: KFS: survivors show smaller capital gaps, consistent with capital-based selection into survival — [Fairlie, Robb & Robinson 2022](https://rfairlie.sites.ucsc.edu/files/2023/08/ms-2022-black-white-financing.pdf).
- E: BDS: average size rises with age (about 6 employees at age 0 to about 24 at age 21 to 25) while exit falls (21.85% to 4.99% per year) — [NBER w25382](https://www.nber.org/papers/w25382.pdf).

### Inferences
- For calibration: aim for an endogenous negative relation between a firm's net worth (or capital) and its hazard, and check it against the BDS age profile rather than imposing it. A useful validation set is the triple: about 80% 1-year survival, about 50% 5-year survival, and an aggregate exit of about 0.7% per month.

### Gaps
- No quantitative "survival per unit of startup capital" estimate was found. Cabral's work and the Kauffman regressions on startup capital and survival were not retrieved.

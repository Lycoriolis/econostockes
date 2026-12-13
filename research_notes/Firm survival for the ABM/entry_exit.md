# Firm entry, founder wealth/capital, and business-household separation at exit (for the monthly ABM)

Research budget was ~15 tool calls; several primary PDFs (Hurst-Lusardi, Evans-Jovanovic, Caiani et al.) could not be machine-read, so those items are in Gaps or flagged as recalled-from-memory (unverified).

## 1. Entry: founders' startup capital, wealth, liquidity constraints (Evans-Jovanovic, Hurst-Lusardi, KFS)

### Takeaway
KFS firms start with ~$109k average total financial capital (~$45k for nonemployers); owner equity averages ~$32k (about $40.5k among the 75% who use any), and outside debt (~$48k avg) is the biggest source. Hurst-Lusardi find entry roughly flat across the wealth distribution below the 95th percentile, i.e. wealth is a weak entry gate; Evans-Jovanovic and Fairlie-Krashinsky find liquidity constraints bind. The ABM rule "money > 1 mean monthly wage" is far below real startup capital, so the median founder with ~2.2 months of wages is not obviously realistic for employer startups, but is consistent with a flat wealth-entry relationship for tiny firms.

### Cited Findings
- KFS (Robb-Robinson), ~4,000+ firms started 2004: average new firm has ~$109,000 financial capital, about half from outside sources. Mean owner equity $31,734 including zeros; >75% of firms have some owner equity, mean among them just over $40,500. Mean outside debt $47,847 (<$2,500 from business credit cards); mean inside debt $6,362; family equity ~2% of funding on average — [Robb & Robinson NBER WP 16272](https://nber.org/system/files/working_papers/w16272/w16272.pdf)
- Non-employer KFS firms (2,425 firms): total capital only ~$45,000; outside debt $19,500 (~43% of capital) vs ~$48,000 (~44%) for all firms; mostly business and personal bank loans — [Robb & Robinson](https://nber.org/system/files/working_papers/w16272/w16272.pdf)
- Personal credit card debt used to finance startups averages $5,000 overall; ~75% of owners use none; among users $15,700 (~1/3 of owner equity), ~4-5% of total capitalisation — [Robb & Robinson](https://nber.org/system/files/working_papers/w16272/w16272.pdf)
- KFS sample: ~36% sole proprietors, ~58% have some limited liability, ~28% S/C corporations; half run from home; nearly 60% have no employees besides the founder, <8% have >5 employees; 45% of firms have >$10k first-year revenue, 16.8% >$100k; ~40% of firms legally cannot separate owner and firm assets, and personal guarantees/collateral often blur the line even for the remaining 60% — [Robb & Robinson](https://nber.org/system/files/working_papers/w16272/w16272.pdf)
- Pecking order in KFS: outside debt first, then owner equity, then insider debt; high-credit-score firms start with ~$136k vs ~$50k for low-score firms — [Kauffman summary](https://www.kauffman.org/reports/kauffman-firm-survey-series/the-capital-structure-decisions-of-new-firms/) (via search snippet)
- Hurst-Lusardi (JPE 112(2), 2004): entry rates roughly constant between 1st and 95th percentile of the asset distribution, rising only above the 95th; housing-price appreciation does not predict entry; inheritances (past and future) both predict entry so they are not clean liquidity instruments; authors conclude constraints do not deter most small-business formation — [CESifo WP 3784 (survey of literature)](https://www.cesifo.org/DocDL/cesifo1_wp3784.pdf); [EconPapers record](https://econpapers.repec.org/RePEc:ucp:jpolec:v:112:y:2004:i:2:p:319-347)
- Counter-evidence: Fairlie-Krashinsky (using CPS 1993-2004) estimate a 10% annual rise in housing equity raises mean entrepreneurship probability by 17%, not confined to upper tail; separating job losers from non-job-losers reverses the flat pattern — [Fairlie & Krashinsky, Review of Income and Wealth 2012](https://rfairlie.sites.ucsc.edu/files/2022/08/roiw-2012-liquidity-constraints.pdf) (via search snippet)
- Evans-Jovanovic (JPE 97(4), 1989, NLS young men): liquidity constraints bind, so prospective founders must rely on own wealth — [IDEAS](https://ideas.repec.org/a/ucp/jpolec/v97y1989i4p808-27.html). The specific borrowing multiple (I recall ~1.5x assets) was NOT verified.
- Employer vs nonemployer: Census counted 34.4 million employer+nonemployer businesses in 2021 — [Census](https://www.census.gov/data/datasets/2021/econ/nonemployer-statistics/2021-ns.html); nonemployer growth outpaced employer growth almost every year 2012-2023 — [Census story](https://census.gov/library/stories/2025/07/nonemployer-business-growth.html)
- Fairlie-Miranda: hiring a first employee is rare among nonemployer startups, most hiring happens in the first few years — [NBER w22428](https://www.nber.org/papers/w22428)
- SCF 2022: 14.3% of families report business equity — [CFPB Making Ends Meet](https://www.consumerfinance.gov/data-research/research-reports/the-financial-security-of-small-business-owners-evidence-from-the-making-ends-meet-survey/)
- Fed SBCS: 67% of firms aged 0-2 years that had a financial challenge used owner personal funds vs 39% of 21+ year-olds (secondary summary) — [Fed Communities SBCS startup findings](https://fedcommunities.org/sbcs-findings-startup-funding-challenges-people-of-color/); SBCS 2017: 42% of small businesses rely only on owners' personal credit scores for debt — [Fed Small Business](https://www.fedsmallbusiness.org/survey/2017/report-on-employer-firms)

### Inferences
- In wage units: if the mean monthly wage is ~$4-5k, average KFS owner equity (~$32k) is ~6-8 months of wages and total capital ~$109k is ~22+ months; nonemployer total capital (~$45k) is ~9-10 months. The model's threshold of 1 month wage is a lower bound; a defensible recalibration is a heterogeneous required capital (e.g. lognormal, median several months of wages) with outside debt covering ~44% (the model's household/consumer loans playing that role).
- Because Hurst-Lusardi show entry is flat in wealth below the 95th percentile, a wealth threshold should be soft (low sensitivity) rather than a hard gate; hard gating at 1 month wage is reasonable only as a minimal liquidity requirement.

### Gaps
- Exact median (not mean) startup capital and a founders' wealth-percentile figure from KFS: not found; only means.
- Evans-Jovanovic parameter values and Hurst-Lusardi entry rates by percentile: PDFs not readable here.
- Months-of-expenses held by founders at entry: no direct source found.
- Euro-area founder capital comparisons: not searched successfully.

## 2. Entry decision rules and entry/ownership rates (Lucas, BDS, self-employment)

### Takeaway
Pecuniary returns do not drive entry: Hamilton finds a ~35% median earnings penalty after 10 years in business, so a profit-vs-wage rule needs a non-pecuniary term. Aggregate entry of establishments is ~11.6%/yr (2022, BDS, down from 15.1% in 1978); ~9.4% firm exit in 2020 (secondary). About half of new establishments survive 5 years.

### Cited Findings
- BDS establishment entry rate 11.6% in 2022 vs 15.1% in 1978; exit rate roughly level and nearly equal to entry in 2021 — [CRS IF12792](https://www.everycrsreport.com/reports/IF12792.html)
- Census BDS rate formula: rate_t = 100 x count_t / (0.5 x (stock_t + stock_{t-1})) — [Census BDS FAQ](https://www.census.gov/programs-surveys/bds/about/faq.html)
- National firm exit rate 9.4% in 2020, 8.5% in 2019 (secondary; unverified) — [Austin Chamber](https://www.austinchamber.com/blog/00-08-2022-business-dynamics)
- 49.2% of new employer establishments survive 5 years, 33.9% 10 years, 25.5% 15 years (secondary, unverified) — [Review42](https://resources.review42.com/what-percentage-of-small-businesses-fail/); BLS older cohort: 26.0% of establishments opened March 1994 still open 15 years later — [BLS](https://www.bls.gov/bdm/bdmage.htm); BLS 2013 cohort: 34.7% still operating in 2023 — [BLS TED](https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-were-still-operating-in-2023.htm)
- Hamilton (JPE 2000): median earnings differential of 35% against paid employment after 10 years in business; implies substantial non-pecuniary benefits, not explained by ability selection — [WashU profile](https://profiles.wustl.edu/en/publications/does-entrepreneurship-pay-an-empirical-analysis-of-the-returns-to/)
- Fan-White (J Law & Econ 2003): home-owning families 35% more likely to own a business, 28% more likely to start one, under unlimited vs low homestead exemptions; no significant effect on exit — [NBER Digest](https://www.nber.org/digest/jul03/rules-change-entrepreneurial-activity)
- KFS growth threshold: Fairlie-Miranda note the transition to employer is rare — see section 1.

### Inferences
- A calibrated entry rule: P(enter) = base rate (~8-11%/yr of firm stock, i.e. ~0.7-0.9%/month) x f(liquidity), with f flat above a minimal threshold, plus an idiosyncratic non-pecuniary utility so that expected profit can be below the outside wage (Hamilton). Unemployed-only entry matches the "push" (job loser) channel that Fairlie-Krashinsky find wealth-sensitive.
- Lucas (1978) occupational choice (entrepreneur if ability-scaled profit > wage) is the textbook form; I did not retrieve a source in this session.

### Gaps
- Employer-business owners as a share of adults (5-7%?) and US self-employment rate: not retrieved (SCF 14.3% is business equity for all private businesses, mostly nonemployers).
- BDS firm startup rate (age-0 firms/all firms): exact figures not retrieved.
- Euro-area entry rates (Eurostat): not retrieved.

## 3. Exit: closure with debt vs voluntary closure; bankruptcy; quitting rules

### Takeaway
Many closures are not failures: Headd (2003, CBO data) finds about a third of closed businesses were successful at closure. Gimeno et al. (1997) model exit as hitting a founder-specific performance threshold set by outside options, psychic income and switching costs, not by profit sign alone. Limited liability is blurred in practice because ~40% of KFS firms cannot separate assets and lenders require personal guarantees.

### Cited Findings
- Headd (Small Business Economics 21(1):51-61, 2003): about half of new employer firms survive beyond four years; about a third of closed businesses were successful at closure; closure is a poor proxy for failure — [IDEAS](https://ideas.repec.org/a/kap/sbusec/v21y2003i1d10.1023_a1024433630958.html); [SBA Advocacy PDF](https://webarchive.library.unt.edu/eot2008/20080916020025/http://www.sba.gov/advo/stats/bh_sbe03.pdf)
- Gimeno, Folta, Cooper, Woo (ASQ 42(4):750-783, 1997), 1,547 US entrepreneurs: survival depends on a threshold of performance set by alternative employment opportunities, psychic income and switching costs; low-threshold firms persist despite weak performance — [EconBiz](https://www.econbiz.de/Record/survival-of-the-fittest-entrepreneurial-human-capital-and-the-persistence-of-underperforming-firms-gimeno-javier/10006310037)
- Fan-White: personal bankruptcy exemptions act as wealth insurance for entrepreneurs and raise entry, but do not significantly change exit — [NBER Digest](https://www.nber.org/digest/jul03/rules-change-entrepreneurial-activity)
- Legal form in KFS (36% sole proprietors, 58% some limited liability) and personal guarantees blur personal vs business debt — [Robb & Robinson](https://nber.org/system/files/working_papers/w16272/w16272.pdf)

### Inferences
- Model fix: split exits into (a) voluntary/solvent closure (target ~1/3 of closures, assets returned to owner, no debt default), and (b) distress closure with default. The "owner money - household debt + capital - firm debt < 0" rule should be applied to the firm balance sheet only (plus any explicit personal guarantee on firm debt), not to unrelated consumer loans, if the firm is incorporated; for sole proprietors a combined test is defensible.
- Voluntary exit: replace "6 consecutive months negative mean profit" by profit < owner-specific threshold (outside wage minus non-pecuniary benefit), with a longer persistence window, since Hamilton and Gimeno imply owners tolerate sub-wage returns.

### Gaps
- Share of closures involving formal bankruptcy and business vs personal filings for sole proprietors: the Cato page returned 403; no verified figure. (Memory, unverified: formal bankruptcy is only a small minority of closures.)
- Duration of loss tolerated before exit: no empirical figure found.

## 4. Owner draws, cash buffers, business-household separation

### Takeaway
JPMorgan Chase Institute: the median small business holds 27 cash buffer days (IQR 13-62), median balance $12,100; owner transfers are inflows/outflows in business accounts. A small firm's cash is thin (about one month of outflows), so the ABM should keep a firm cash account separate from owner money with a target buffer ~1 month of outlays.

### Cited Findings
- Median buffer 27 days; 25th pct 13; 75th pct 62; restaurants 16, retail 19, high-tech services 33, real estate 47; labor-intensive 23 vs capital-intensive 38 days — [JPMC Institute](https://www.jpmorganchase.com/institute/all-topics/business-growth-and-entrepreneurship/report-cash-flows-balances-and-buffer-days)
- Median average daily cash balance $12,100; median daily outflows $374, inflows $381 (so inflows ~ outflows); owner transfers to/from personal savings counted among flows; no separate owner-draw figure — [JPMC Institute](https://www.jpmorganchase.com/institute/all-topics/business-growth-and-entrepreneurship/report-cash-flows-balances-and-buffer-days)
- Later metro studies: 50% of firms have <15 buffer days; a 2025 snapshot median 17.6 days (SF 24.1, Orlando 12.8) — [JPMC metro study](https://www.jpmorganchase.com/institute/all-topics/business-growth-and-entrepreneurship/small-business-cash-liquidity-in-25-metro-areas) (via search summary)

### Inferences
- Owner draw rule: draw = max(0, cash - buffer target) up to profit, buffer = ~27 days (~0.9 month) of outlays; owner injects personal money when cash < 0 and household liquidity allows, else exit.

### Gaps
- Owner compensation share of small-firm income and retained earnings ratios: not found.

## 5. How ABMs model entry/exit

### Takeaway
I could not read the model sections of the ABM papers; only the high-level rule (exit on negative net worth, one-for-one replacement) was confirmed.

### Cited Findings
- Delli Gatti et al. BAM: firm net worth evolves with accumulated profits, firm goes bankrupt if net worth < 0 — [Delli Gatti et al. via search (CORE)](https://core.ac.uk/download/489641937.pdf)
- A related ABM (OFCE) uses one-for-one replacement of bankrupt firms — [OFCE WP2016-18](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2016-18.pdf)
- Caiani et al., JEDC 69:375-408 (2016): AB-SFC benchmark model; paper located but entry/exit rule text unreadable — [Columbia PDF](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences
- From memory (unverified): Dosi et al. K+S entry is Poisson/binomial on sector size with entrant capital drawn around incumbent averages; Assenza et al. replace bankrupt firms with entrants of random size; Riccetti et al. tie entry to average incumbent size. Verify before citing.

### Gaps
- Exact rule forms/parameters for Dosi et al., Assenza et al., Riccetti et al., Caiani et al.: not retrieved; recommend extracting the PDFs saved by the fetch tool (e.g. /home/joker/.claude/projects/-home-joker-Projects-econostockes/daf6cc92-6bf6-401e-8e9a-0908d6e14555/tool-results/webfetch-1795893528400-rd7fgy.pdf for Caiani) with pdftotext.

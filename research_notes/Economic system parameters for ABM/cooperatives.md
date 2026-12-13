# Worker cooperatives and labour-managed firms: theory, evidence, and ABM encoding

Scope note: These notes cover the Ward–Vanek–Domar theory of the labour-managed firm (LMF), the empirical evidence on worker cooperatives (US plywood, Uruguay, France, Italy, Mondragon), how income and surplus are distributed, how existing agent-based models represent member-run firms, and rules for encoding a cooperative in the target model. In that model, agents are people. A firm is a set of members producing one good, sold in local markets that clear monthly, with revenue in coins. The current firm type is a capitalist owner who pays wages drawn from a fixed range and keeps the profit.

Several primary sources (Ward 1958, Domar 1966, Vanek 1970, Furubotn & Pejovich 1970, Craig & Pencavel 1992 full text, Dow 2003/2018 full text) are paywalled. Where I could not read them, I rely on abstracts and on Pérotin's 2015 review, which I read in full ([Pérotin 2015, ILO–ICA conference paper](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf)). I also read Burdín's survival paper in full ([Burdín 2013, IZA DP 7412](https://docs.iza.org/dp7412.pdf)). Each bullet marks which kind of source it rests on.

---

## 1. The Ward–Vanek–Domar model: objective, predicted behaviours, and critiques

### Takeaway
The canonical LMF maximises net income per member, (pQ − fixed costs)/L, rather than profit. This yields the "Ward effect": in the short run, a price rise lowers the employment and output the firm wants. The same framework predicts restrictive membership, underinvestment when capital is collectively owned (Furubotn–Pejovich), and degeneration into a capitalist firm. Empirical work has largely failed to confirm the perverse supply response, underinvestment, or degeneration where co-op law guards against them. The literature itself flags a gap between theory and the institutions that actually exist (Bonin, Jones & Putterman 1993).

### Cited Findings
- Ward's 1958 paper "The Firm in Illyria: Market Syndicalism" is regarded as the seminal work. It models a Yugoslav-style firm that maximises income per worker, and it contains the first derivation of the "perverse" supply response, also called the "Ward effect" or "Ward paradox": a negative supply reaction of an income-per-worker-maximising firm to a rise in product price — [CERGE-EI working paper reviewing the Illyrian literature](https://cerge-ei.cz/pdf/gdn/rrc/RRCII_13_paper_01.pdf); [Kyoto University repository paper](https://repository.kulib.kyoto-u.ac.jp/server/api/core/bitstreams/0ba2db76-3474-442b-afc6-129d9300cad0/content) (search-snippet level; not read in full).
- Domar (1966, "The Soviet Collective Farm as a Producer Cooperative") and Vanek (1970, *The General Theory of Labor-Managed Market Economies*) are the main follow-on contributions, along with Meade (1972, 1974). Domar applied Ward's model to cooperatives generally — [CERGE-EI paper](https://cerge-ei.cz/pdf/gdn/rrc/RRCII_13_paper_01.pdf) (snippet level). One source says the firm-level explanation of the Ward effect was completed later by Bonin & Fukuda (1986) — same source.
- **Underinvestment (horizon problem).** Where members collectively own the capital and rely on internal finance, they have truncated property rights. A member who leaves keeps no claim on future profits, unlike a shareholder whose shares carry the present value of future profit. So members prefer to pay out surplus rather than invest, especially when they expect to leave soon (Furubotn & Pejovich 1970; Vanek 1977). Vanek's proposed fix was a mandatory minimum retention of profit — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- **Degeneration.** A cooperative degenerates when the share of members among its employees falls until it is in effect a conventional firm. This can happen if remaining members replace departing members with non-member hired workers, keeping more profit per member (Ben-Ner 1984; Miyazaki 1984). Cases of degeneration and de-mutualisation (sale or flotation) have occurred, particularly in the US (Pencavel 2001, 2013) — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- **Critique and survey.** Bonin, Jones & Putterman, "Theoretical and Empirical Studies of Producer Cooperatives: Will Ever the Twain Meet?", *Journal of Economic Literature* 31(3), 1993, pp. 1290–1320. It covers industrial producer co-ops in developed countries and asks why so few exist, whether their employment, output and pricing decisions differ, whether internal organisation affects productivity, and whether property rights cause underinvestment. It concludes that theoretical and applied studies often make incompatible assumptions about co-op institutions — [IDEAS/RePEc entry](https://ideas.repec.org/a/aea/jeclit/v31y1993i3p1290-320.html); [Hamilton College Digital Commons](https://digitalcommons.hamilton.edu/articles/313).
- **Theory against the evidence.**
  - The empirical studies find co-ops adjust pay, not employment, to price changes; none reports the negative employment response predicted by Ward — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
  - No evidence of underinvestment has been found in French (Estrin & Jones 1998) or Italian (Maietta & Sena 2008) co-ops. Co-ops plough back significantly more profit than the legal minimum (Navarra 2013; Alzola et al. 2010), perhaps as insurance against job loss (Zevi 2005) — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
  - Estrin & Jones (1992) find no degeneration in France, where co-op constitutions include anti-degeneration provisions — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- **Dow (2018).** In *The Labor-Managed Firm: Theoretical Foundations* (Cambridge UP), Dow argues that with complete, competitive markets the two firm types should behave the same. He explains the rarity of LMFs by the fact that capital is alienable (can be sold separately from its owner) and labour is not, combined with market imperfections that make it hard for LMFs to raise capital. Chapter 8 is "The Rarity of Labor-Managed Firms" — [SFU news on the book](https://www.sfu.ca/economics/community/news/2018/03/greg-dow-book.html); [Cambridge Core](https://www.cambridge.org/core/books/labormanaged-firm/A0EEAAFD62C1412C4E7616FB491889A2); [CLEO Rutgers summary](https://cleo.rutgers.edu/articles/the-labor-managed-firm-theoretical-foundations/).
- Dow, in an interview on the book: when worker co-ops exist they often have higher productivity and better survival than conventional firms in the same industry; the main problem is that few are created — [SFU interview link](https://sfu.ca/~gdow/download/interview%20on%20The%20Labor-Managed%20Firm%202018) (search-snippet level).

### Inferences
- The mechanism, worked out by me from the standard textbook formulation rather than quoted from a source: the LMF maximises y = (pQ(L) − F)/L, where F is the fixed cost. The first-order condition is p·Q′(L) = y, so the value of the marginal product equals income per member. A capitalist firm instead sets p·Q′(L) = w, the market wage.
  - When p rises with F > 0, average income per member rises faster than the value of the marginal product. The optimal L falls, giving a backward-bending short-run supply curve.
  - When F rises, L rises, the reverse of the capitalist response.
  - With free entry in the long run, the industry supply curve slopes upward again. This is why the "perversity" is a short-run, single-firm result.
- Restrictive membership follows from the same objective. Members admit a newcomer only if that person's marginal value product exceeds current income per member, so an LMF hires less than a profit-maximiser whenever income per member is above the market wage.
- For the ABM, the WVD objective is the natural decision rule for a "rational" co-op. The evidence suggests real co-ops behave more like income-smoothing, employment-protecting firms that rarely expel members. A good model may offer both rules: (a) WVD admission and exit, (b) "solidarity": never expel, flex pay.

### Gaps
- I did not read Ward (1958), Domar (1966), Vanek (1970) or Furubotn & Pejovich (1970) directly. They are paywalled (JSTOR) or books, so the formal statements above come from secondary sources and standard theory.
- The degeneration thesis is usually traced to Beatrice and Sidney Webb (and Oppenheimer's "law of transformation"). I found no accessible source to cite for the Webbs' original formulation in this round.
- Dow's *Governing the Firm* (2003) was not accessed beyond Pérotin's citation of it as a review of survival evidence.

---

## 2. Empirical evidence: adjustment to shocks, survival, size, Mondragon

### Takeaway
Across the US, Italy and Uruguay, the findings are consistent: worker co-ops absorb shocks by changing pay, while conventional firms change employment. Co-op employment is more stable. In Uruguay, the hazard of closure is about 25–29% lower for worker co-ops than for conventional firms, driven by services, where it is 46% lower. In France, long-run failure rates are about the same for both. Co-ops are on average larger than conventional firms, not smaller. Mondragon caps pay ratios (originally 1:3, later about 1:6, up to about 1:9 in some co-ops), requires an entry capital contribution of roughly €15,000–18,000, and requires at least 75% of workers to be members. Even so, its flagship Fagor Electrodomésticos went bankrupt in 2013 after pay cuts of about 20%, and Mondragon relocated about half of the roughly 2,000 affected workers within the group by mid-2014.

### Cited Findings

**Pay versus employment adjustment**
- Craig & Pencavel (1992), "The Behavior of Worker Cooperatives: The Plywood Companies of the Pacific Northwest", *AER* 82(5): 1083–1105. Abstract: cooperatives "are more inclined to adjust pay than employment"; co-op membership was "extremely profitable" and co-op shares appear to have been underpriced — [IDEAS/RePEc abstract](https://ideas.repec.org/a/aea/aecrev/v82y1992i5p1083-105.html).
- A later summary of the plywood work: co-ops smooth production more than conventional mills when demand changes unexpectedly, and are less likely to cut inputs and output when plywood prices fall — [Hamilton College paper citing Craig & Pencavel](https://hamilton.edu/documents/Xu%20Shichen%20paper.pdf) (snippet level).
- Pérotin's synthesis of four studies: Craig & Pencavel 1992 and 1993 (plywood, 1968–86); Pencavel, Pistaferri & Schivardi 2006 (Italy, 1982–94, about 2,000 co-ops against 150,000 other firms); Burdín & Dean 2009 (all Uruguayan firms, 1996–2005).
  - Conventional firms adjust employment to price changes and demand shocks; in Uruguay they adjust pay too.
  - Worker co-ops adjust pay and not employment in response to product-price changes. In Uruguay only members' pay changes, and by much more than pay changes in conventional firms.
  - In response to demand shocks, co-ops adjust pay more than employment, and their employment adjustment is slower and more limited.
  - Implication: co-ops may hire less in booms but preserve jobs better in downturns.
  - Source: [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Anecdotal evidence from Italy and France: in bad times co-ops first draw on accumulated retained profits to protect both jobs and pay, and cut pay only after that. Relative pay against conventional firms therefore depends on the stage of the business cycle — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Studies of pay levels conflict:
  - Higher pay in co-ops: Bartlett et al. 1992; Burdín 2015.
  - Equal hourly wages: Magne 2014, France.
  - Lower pay in co-ops: Pencavel et al. 2006; Clemente et al. 2012.
  - Co-ops are more egalitarian: Burdín 2015 (Uruguay), Magne 2014 (France), Clemente et al. 2012 (Spain).
  - Source: [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Burdín & Dean (2009, *Journal of Comparative Economics* 37(4): 517–533) use a 1996–2005 panel of all Uruguayan co-ops and capitalist firms. Employment in worker-managed firms responds less elastically to demand shocks — [EconPapers entry](https://econpapers.repec.org/RePEc:eee:jcecon:v:37:y:2009:i:4:p:517-533) (snippet level).
- A survey of the whole population of Uruguayan worker co-ops against matched conventional firms found lower variation in wage and employment levels over time, and lower wage dispersion within firms — [Burdín & Dean working paper, EconPapers](https://econpapers.repec.org/RePEc:ulr:wpaper:dt-14-12) (snippet level).
- Alves, Burdín & Dean (2016, *JCE*) extend the analysis to gross job creation and destruction using monthly administrative data for 1996–2009 — [IZA DP 8539](https://docs.iza.org/dp8539.pdf) (snippet level). Burdín's 2016 *Economic Journal* paper finds that worker-managed firms redistribute in favour of low-wage workers — [Burdín publications page](https://sites.google.com/view/gabrielburdin/research/publications) (snippet level).

**Survival**
- Burdín (2013/2014), Uruguay, firms formed between 1997 and 2009. Source for all points in this bullet: [IZA DP 7412](https://docs.iza.org/dp7412.pdf) (read in full).
  - Excluding microenterprises and controlling for the effective tax burden, the hazard of dissolution is 29% lower for worker-managed firms than for conventional firms.
  - Without the tax control, the baseline Cox estimate is about 25% lower.
  - In high-turnover sectors it is 24% lower (exp(−0.272) − 1).
  - By sector: no significant difference in manufacturing or transport, 46% lower in services (exp(−0.619) − 1). Burdín links this to lower capital requirements in services.
  - The hazard has an inverted-U shape over firm age for both types.
  - A one-percentage-point rise in the tax burden raises the hazard by 3%.
  - The result holds in Weibull–gamma frailty models.
  - Survival is positively associated with the average wage at entry.
  - Burdín links the greater survival to greater employment stability.
- France: 2,740 worker co-ops were created in 1977–1993, and 1,660 of them exited during the period (Pérotin 2006). Aggregate French data show identical long-run failure rates for co-ops and conventional firms, and more volatile creation rates for co-ops — [UK Co-op summary of Pérotin](https://uk.coop/resources/what-do-we-really-know-about-worker-co-operatives); [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Co-ops are created more counter-cyclically than other firms. They have not been found to close in recoveries, contrary to Ben-Ner's (1988) hypothesis. In France the business cycle affects closures the same way for both types (Pérotin 2006) — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- In France in 1997–2001, rescues of failing conventional firms made up only 12% of worker co-op creations — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- In UK manufacturing in the early 1980s, a smaller share of new firms were co-ops in capital-intensive, high-risk industries (Podivinsky & Stewart 2009) — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).

**Size, capital and productivity**
- Co-ops are larger than conventional firms on average. Source for all points in this bullet: [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
  - Italy, 1994: mean employment 284 in co-ops against 228 in other firms; median 153 against 72.
  - US plywood: co-op average 257 workers against an industry average of 233.
  - Spain, 2014: 12.6 against 9.2 employees.
  - France: 0.05% of worker co-ops had 2,000 or more employees, against 0.04% of all firms.
- Capital intensity is often lower in co-ops (Bartlett et al. 1992; Pencavel et al. 2006; Maietta & Sena 2008). However, the Italian *median* capital–labour ratio is higher in co-ops and more dispersed. In France, investment (growth of fixed assets) in co-ops is the same as in conventional firms in three industry groups and faster in four (Fakhfakh et al. 2012). There is no evidence of inefficiently small scale — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Productivity: Craig & Pencavel (1995) and Fakhfakh et al. (2012) both find the co-op production function is different. With current inputs, firms on average would produce more using the co-op technology. In France, co-ops would always produce at least as much with their own technology as with the conventional one — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- In the plywood co-ops, members hold shares that appreciate in value and are partly tradable. In Italy and France much of the capital is collectively owned and individual shares are repaid at nominal value — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).

**Mondragon**
- Membership share and anti-degeneration rule: only 40.3% of Mondragon's employees are members. At the time of writing the group comprised 110 co-ops and 289 non-cooperative subsidiaries, mostly abroad. Its co-op rules require at least 75% of a co-op's workers to be members — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Pay ratios. Sources conflict, so they are listed separately:
  - In 1956 the maximum ratio between highest and lowest pay was set at 1:3 — [Mondragon official history](https://www.mondragon-corporation.com/en/history/page/2/) (snippet).
  - By 1986 the overall wage ratio was 1:4.5, while the structural pay scale had stayed at 1:3 for 30 years — [Mondragon history](https://www.mondragon-corporation.com/en/history/page/2/) (snippet).
  - Later caps: about 1:6, with up to 1:8 for some exceptional top managers — [thenews.coop, "Co-operative approaches to pay"](https://www.thenews.coop/co-operative-approaches-to-pay/) (snippet).
  - A 6:1 cap in 2024 — [Christian Science Monitor 2024](https://csmonitor.com/Business/2024/0513/income-inequality-capitalism-mondragon-corporation).
  - 1:9 — [ICA news on a Mondragon study](https://www.ica.coop/en/media/news/study-mondragon-highlights-valuable-lessons-building-successful-inclusive-economy); [ISA Global Dialogue](https://globaldialogue.isa-sociology.org/the-mondragon-cooperatives-successes-and-challenges).
  - The Wikipedia summary gives a range of 3:1 to 9:1 with an average of about 5:1, and says each co-op sets its ratio in its General Assembly — [Wikipedia: Mondragon Corporation](https://en.wikipedia.org/wiki/Mondragon_Corporation).
- Entry contribution. Figures differ by year and source:
  - €18,000 paid over time, of which 20% (€3,600) is non-recoverable and 80% (€14,400) becomes the member's initial capital — [Social Investment at Mondragon case study](https://files.uniteddiversity.coop/Cooperatives/Mondragon/Case%2011.4%20-%20Social%20Investment%20at%20Mondragon.pdf) (snippet).
  - €15,000, payable within 36 months of acceptance through salary deductions or a bank loan, described as roughly the system's minimum annual salary — [Portside](https://portside.org/node/8953) (snippet).
  - €16,000 — [Mondragon 2022 presentation](https://councils.coop/wp-content/uploads/2022/10/Presentation-MONDRAGON-2022-Eng.pdf) (snippet).
- Admission and probation: a worker is first hired on a six-month temporary contract, a provisional period, and becomes a member with a capital contribution at the end of the trial — [Caribbean Journal article "Mondragon: humanity at work"](https://caribed.scholasticahq.com/api/v1/articles/124007-mondragon-humanity-at-work.pdf) (snippet).
- Capital accounts:
  - Surplus goes to members' individual capital accounts, historically held in Caja Laboral and available for investment in the group — [ISA Global Dialogue](https://globaldialogue.isa-sociology.org/the-mondragon-cooperatives-successes-and-challenges) (snippet).
  - The accounts earn interest set by the General Assembly, paid in cash annually if the co-op is profitable. The balance is recovered when the member leaves or retires. The Assembly can reduce member capital to cover losses — [Social Investment at Mondragon case study](https://files.uniteddiversity.coop/Cooperatives/Mondragon/Case%2011.4%20-%20Social%20Investment%20at%20Mondragon.pdf) (snippet).
  - A later rule change ties interest to financial performance, with a 25% limit — [thenews.coop](https://thenews.coop/mondragon-changes-rules-around-the-distribution-of-dividends) (snippet; meaning of the 25% unclear).
- Pay as the adjustment variable at Mondragon: when a co-op loses money, members cut their *anticipos*, the monthly advances on expected surplus — [thenews.coop / shareable interview](https://www.shareable.net/?p=16592) (snippet).
- Fagor Electrodomésticos, 2013:
  - Before the collapse, Fagor's workers voted several pay cuts totalling about 20%. The group had financed Fagor for years, but its 18 plants in 6 countries became too heavy a burden. Fagor declared bankruptcy in November 2013 — [ISA Global Dialogue](https://globaldialogue.isa-sociology.org/the-mondragon-cooperatives-successes-and-challenges); [Fortune 2013](https://fortune.com/2013/11/27/defiant-spanish-workers-stage-lock-in-resist-layoffs).
  - Eurofound: the restructuring affected 2,093 workers, 1,603 of them co-op members; about 1,200 were projected to be relocated and about 900 dismissed — [Eurofound restructuring event](https://apps.eurofound.europa.eu/restructuring-events/detail/76090).
  - By May 2014, 980 workers from Fagor and its subsidiary Edesa had been relocated, out of about 2,000 affected — [Orain, 16 May 2014](https://orain.eus/es/actualidad/economia/2014/05/16/grupo-mondragon--ha-recolocado-980-socios-fagor-edesa/).
  - Fagor had 1,736 members at the time of bankruptcy — [Noticias de Navarra 2023](https://www.noticiasdenavarra.com/economia/2023/10/11/fagor-crecera-ano-25-decada-7370783.amp.html).
  - Excluding Fagor, Mondragon's average employment rose 0.1% to 74,061 in 2013 — [Tulankide](https://www.tulankide.com/en/internationalisation-and-innovation-keys-to-the-evolution-of-mondragon-cooperatives-in-2013); [Mondragon Annual Report 2013](https://www.mondragon-corporation.com/urtekotxostena/dist/docs/en/informe-anual-2013-en.pdf).

### Inferences
- The robust stylised fact for the model: when a co-op's revenue falls, income per member falls and headcount stays roughly fixed. When a capitalist firm's revenue falls, the wage bill is cut through layoffs. A co-op should therefore show more volatile member income and less volatile employment.
- Survival should not be penalised by default. Empirically it is equal (France) or better (Uruguay, especially in low-capital sectors), so a model in which co-ops die faster would need a specific mechanism such as underinvestment or capital constraints.
- Mondragon shows that employment protection operates at the level of the *group*: workers are relocated across co-ops. It is not unconditional at the level of a single firm. Fagor shows that pay cuts of about 20% did not prevent dissolution.

### Gaps
- I could not obtain numerical elasticities from Craig & Pencavel 1992 or Burdín & Dean 2009 (full texts paywalled or not read). Pérotin gives only qualitative directions.
- I found no reliable source on what *share of revenue* goes to members in typical co-ops. Pay includes profit in co-ops, and Pérotin warns that pay-level comparisons are not meaningful.
- The current Mondragon pay cap is inconsistent across sources (1:6, 1:9, a 3:1–9:1 range). No primary Mondragon document confirming the present cap was read.

---

## 3. How income and surplus are distributed among members

### Takeaway
In practice co-ops pay monthly "advances" (anticipos) on a job-grade scale with a compressed ratio, often 1:3 to 1:6. They then split the annual surplus three ways: a mandatory collective reserve, which is indivisible and asset-locked; individual capital accounts, credited roughly in proportion to pay or hours and repaid on exit; and sometimes a social fund. Pure equal shares are rare in large co-ops, though they are the theoretical default in WVD models and in Axtell's ABM.

### Cited Findings
- Mondragon pays members according to a job-evaluation scale. Pay ratios started at 1:3 (structural scale) and widened over time, as section 2 details — [Mondragon history](https://www.mondragon-corporation.com/en/history/page/2/); [Wikipedia: Mondragon](https://en.wikipedia.org/wiki/Mondragon_Corporation).
- The surplus is credited to members' individual capital accounts, which earn interest and are repaid on exit or retirement. Losses can be charged against them — [Social Investment at Mondragon case study](https://files.uniteddiversity.coop/Cooperatives/Mondragon/Case%2011.4%20-%20Social%20Investment%20at%20Mondragon.pdf) (snippet).
- French, Italian and Mondragon co-ops must retain a minimum percentage of profit annually in collectively owned reserves. In practice they retain more than required (Navarra 2013; Alzola et al. 2010) — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- In France, profit is shared with non-members as well as members. In Italy, tax incentives lead many co-ops to distribute surplus as wage increases, which also benefit non-members, and to retain the resulting profit in the firm. In France, the UK, Italy and Spain, an "asset lock" sends a dissolved co-op's net assets to another co-op, a co-op institution or a charity, not to members — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- In the US plywood co-ops, members own appreciating, partly tradable shares, so the value of membership is capitalised in the share price. In France and Italy, shares are repaid at nominal value — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf); [Craig & Pencavel 1992 abstract](https://ideas.repec.org/a/aea/aecrev/v82y1992i5p1083-105.html).
- Uruguayan co-ops show lower within-firm wage dispersion than conventional firms — [Burdín & Dean WP](https://econpapers.repec.org/RePEc:ulr:wpaper:dt-14-12) (snippet).

### Inferences
- For the model, a parsimonious and realistic distribution rule each month:
  1. revenue − input costs = surplus;
  2. retain a fraction r into a collective reserve (empirically "a minimum, often exceeded"; r ≈ 0.1–0.3 is my assumption, not a sourced figure);
  3. split the remainder among members by weight, where weight is 1 for equal shares, or a grade drawn so that max/min ≤ R, with R = 3 or 6.
- The reserve then funds the "draw on reserves before cutting pay" behaviour Pérotin describes.

### Gaps
- I found no sourced numbers for the typical reserve percentage (the legal minimum varies by country), nor for the split between pay-proportional and hours-proportional allocation to capital accounts.

---

## 4. How agent-based and simulation models represent cooperatives or LMFs

### Takeaway
I found no established ABM dedicated to worker cooperatives. The closest is Axtell's endogenous-firms model, where firms are teams that share output equally, agents freely join or leave, and nobody hires or fires. That is in effect an open-membership, equal-share labour-managed firm, and it reproduces US firm-size, growth and tenure statistics. Wright's "Social Architecture of Capitalism" models only employer–employee firms.

### Cited Findings
- Axtell (1999), "The Emergence of Firms in a Population of Agents", Brookings CSED Working Paper No. 3 — [Brookings](https://www.brookings.edu/articles/the-emergence-of-firms-in-a-population-of-agents-local-increasing-returns-unstable-nash-equilibria-and-power-law-size-distributions/). Axtell (2016), "120 Million Agents Self-Organize into 6 Million Firms: A Model of the U.S. Private Sector", AAMAS 2016 — [PDF](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf). Model specifics, from my reading of the AAMAS text:
  - Team output is O(E) = aE + bE^β with β > 1, where E is total member effort (increasing returns).
  - Each agent picks its effort to maximise Cobb-Douglas utility over income and leisure.
  - Output is sold at unit price and each member receives an equal O/N share. Axtell notes the shares "can be thought of as either uniform wages ... or profit shares in a partnership".
  - Each period (one month), about 4% of agents are activated. Each compares staying, joining one of the firms in its social network, or starting a solo firm, and moves to the best option.
  - Free-riding makes large firms unstable: productive agents leave and large firms decline.
- Neugart & Richiardi (2018, OUP handbook chapter) review agent-based labour-market models, none centred on co-ops — [IRIS Unito PDF](https://iris.unito.it/bitstream/2318/1517756/1/Neugart-Richiardi%20%282018%2c%20OUP%29.pdf) (snippet).
- An arXiv paper, "Artificial Utopia: Simulation and Intelligent Agents for a Democratised Future" (2025), discusses simulation for democratised economic institutions — [arXiv 2503.07364](https://arxiv.org/pdf/2503.07364) (snippet only; content not verified).
- A University of Essex paper formalises an equilibrium concept for a dynamic economy where all production happens in worker co-ops. It is an equilibrium model, not an ABM — [Essex repository](https://repository.essex.ac.uk/39285/2/jvae050.pdf) (snippet; the first PDF link returned 404).
- Wright (2005/2011), "The Social Architecture of Capitalism", is an ABM in which actors are workers, employers or unemployed, and employees transfer value to their employer — [arXiv cond-mat/0401053](https://arxiv.org/abs/cond-mat/0401053). My scan of the text found no cooperative firm type.

### Inferences
- Axtell's rules map almost one-to-one onto the target model and give a tested template for an "open-entry equal-share co-op": monthly activation, joining through the social network, equal shares, and dissolution when the last member leaves. The known emergent pathology is free-riding in large teams, which plays the role of the Ward and degeneration dynamics in this setting.
- A capitalist-versus-co-op comparison in the target model can use Axtell's team production as the co-op and the existing owner-plus-wage firm as the capitalist type, holding the production function fixed.

### Gaps
- I found no published ABM that explicitly compares labour-managed and capitalist firms in a monthly-clearing goods market. This appears to be an open niche, but my search was limited to a few queries.
- I found no explicit proposals by Ian Wright on co-operative alternatives in the paper scanned. Whether his other writings (for example on socialist calculation) address this was not checked.

---

## 5. Rules for encoding a cooperative in the target model

### Takeaway
The proposed rules below are my design inferences. Each is tied to the evidence that motivates it:
- open or probationary admission with a WVD-style test;
- revenue split among members (equal or grade-weighted with a capped ratio) after a reserve retention;
- no firing, with pay absorbing shocks and reserves drawn on first;
- founding by a small group;
- dissolution when income per member stays below the outside option, or membership falls to zero;
- an optional cap on hired non-members to allow or prevent degeneration.

### Cited Findings (the evidence each rule rests on)
- Co-ops adjust pay, not employment, to price and demand shocks — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf); [Craig & Pencavel 1992](https://ideas.repec.org/a/aea/aecrev/v82y1992i5p1083-105.html).
- Reserves are drawn on before pay is cut — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Mondragon admission: a six-month probation, then a capital contribution of about one minimum annual salary (€15–18k), payable over 36 months — [Portside](https://portside.org/node/8953); [Caribbean Journal](https://caribed.scholasticahq.com/api/v1/articles/124007-mondragon-humanity-at-work.pdf).
- At least 75% of workers must be members (Mondragon). French co-ops share profit with non-members — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Degeneration happens when departing members are replaced by hired non-members — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- Pay ratios are capped (1:3 originally, about 1:6 later, up to 1:9) — [Mondragon history](https://www.mondragon-corporation.com/en/history/page/2/); [CSM 2024](https://csmonitor.com/Business/2024/0513/income-inequality-capitalism-mondragon-corporation).
- Survival: the hazard is 29% lower than for conventional firms (Uruguay) or equal (France) — [Burdín IZA DP 7412](https://docs.iza.org/dp7412.pdf).
- Co-ops are created counter-cyclically, but only 12% of French creations are rescues of failing firms — [Pérotin 2015](https://ccr.ica.coop/sites/ccr.ica.coop/files/attachments/5.3Virginie%20Perotin%20What%20Do%20we%20Really%20Know%20ilo%20ica.pdf).
- In Axtell's model, agents compare their current firm, firms in their network and a start-up each month, and output is shared equally — [Axtell AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf).

### Inferences (proposed rules; my design, not from sources)
**State per co-op firm:** `members` (set), `weights` (per member, default 1.0), `reserve` (coins), `capital_accounts` (per member, coins), `hired` (non-member workers, optional), `income_history`.

**Monthly cycle:**
1. Produce and sell in the local market (unchanged).
2. Compute `surplus = revenue − non-labour costs − wages paid to hired non-members`.
3. **Retention:** `reserve += r · max(surplus, 0)`, with r as a parameter (suggest 0.1–0.3).
4. **Smoothing:** compute a target income per member, for example a trailing mean. If the distributable amount is below target, draw `min(reserve, gap)` from the reserve. This implements "draw reserves before cutting pay".
5. **Distribution:** member i receives `(distributable) · w_i / Σw`.
   - Option A, equal shares: all w = 1, as in WVD and Axtell.
   - Option B, grade-weighted: w drawn from [1, R] with R ∈ {3, 6}, the Mondragon-type cap.
   - Option C, hours-weighted, if hours are modelled.
6. **No firing.** Pay floats. Optionally, member income can go to zero or negative, covered by debiting capital accounts, which mirrors the Assembly's power to charge losses to member capital.

**Admission (choose one regime):**
- *Open*: anyone who asks joins. This is Axtell-style, and free-riding limits size.
- *WVD test*: admit an applicant only if expected income per member after admission ≥ current income per member, that is, the applicant's marginal revenue product ≥ current y. This reproduces restrictive membership and the Ward effect.
- *Probation plus buy-in*: the applicant works as a hired worker for k months (k = 6 per Mondragon), then pays an entry fee F_entry ≈ 12 × (minimum monthly income). The fee can be paid from wealth or deducted from income over 36 months and is credited to the new member's capital account.
- *Hard cap* `max_size`, as an extra option.

**Exit:** a member leaves voluntarily if their outside option (best alternative wage or co-op income in their network) beats their current share for m consecutive months, with m = 1 as in Axtell or larger for attachment. The leaver receives their capital account balance. The collective reserve stays with the firm (asset lock).

**Founding:** an agent (or a group of n ≥ 2 agents) starts a co-op if its expected income per member exceeds members' current incomes, as in Axtell's start-up option. Optionally, a co-op can be founded by a buyout when a capitalist firm closes; keep this rare (French data: 12% of creations).

**Dissolution:** the firm dissolves when membership is 0, or when income per member stays below a subsistence floor for T months and the reserve is exhausted. Remaining reserve goes to a co-op fund or the commons, not to members (asset lock), and capital accounts are repaid pro rata from remaining assets.

**Hired non-members (degeneration switch):** the co-op may hire wage workers at the market wage. Enforce `members / (members + hired) ≥ μ`, with μ = 0.75 for the Mondragon rule, or μ = 0 to let degeneration occur. Optionally share a fraction of surplus with hired workers, as in France.

**Calibration targets drawn from the sources:**
- co-op employment volatility below capitalist volatility, and co-op income volatility above it (directional, from Pérotin and Craig & Pencavel);
- hazard of dissolution about 0.71× that of capitalist firms in low-capital sectors, about 1× in capital-intensive ones (Burdín);
- within-firm income ratio ≤ 6 (Mondragon);
- co-ops no smaller on average than capitalist firms (Pérotin).

**Interaction with the existing capitalist rule:** the current owner draws wages from a fixed range and keeps the profit. The co-op replaces both the wage draw and the owner's profit with the surplus split, so in a co-op "wage" becomes an output of the model rather than an input. The key comparative experiment is a demand or price shock: capitalist firms should shed workers, co-ops should cut income per member.

### Gaps
- No source gives a calibrated reserve rate, entry-fee-to-income ratio for non-Mondragon co-ops, or exit threshold. These are free parameters.
- The direction and size of a WVD-rule co-op's response in a monthly-clearing local market with few firms (imperfect competition) is not covered by the sources I read. Whether the Ward effect survives there would need to be tested in the model.

# Firm productivity heterogeneity, learning and selection as the mechanism behind firm survival curves (for a monthly ABM)

Provenance: web searches plus full-text extraction of Foster-Haltiwanger-Syverson (NBER w11555), Syverson (NBER w15712) and Dosi et al. (OFCE WP 2012-06). The simulation numbers in Q5 are my own Monte-Carlo (script in session scratchpad, 20,000 firms, seed 1), not from a paper. Items I could not source are in the Gaps sections.

## Q1. Theories and testable predictions (Jovanovic, Ericson-Pakes, Hopenhayn, Melitz, Luttmer); which reproduces hazard falling with age AND size, and up-or-out

### Takeaway
Jovanovic (1982) passive Bayesian learning is the minimal model that generates hazards and growth falling with age and size, and the up-or-out pattern, from a fixed unknown firm type. The survival data target is met by BLS (2013 cohort: 79.6 / 50.6 / 34.7% at 1/5/10 years). Full-text sources for Ericson-Pakes, Hopenhayn, Melitz and Luttmer parameters were not retrieved, so those are only characterised qualitatively.

### Cited Findings
- Jovanovic 1982 starts from the fact that within an industry smaller firms grow faster and are more likely to fail than large firms, and offers a theory of selection with incomplete information; firms start with uncertain efficiency, learn by operating, efficient ones grow and survive, inefficient ones decline and fail — [Econometric Society](https://econometricsociety.org/publications/econometrica/1982/05/01/selection-and-evolution-industry)
- Selection in Jovanovic (1982) is exit by optimal stopping based on Bayesian updating — [IDEAS record of a later paper](https://ideas.repec.org/a/kap/sbusec/v37y2011i1p59-72.html)
- The textbook prediction that the exit hazard falls with age was NOT confirmed by any fetched text (search could not verify it) — see Gaps.
- Syverson's JEL survey lists Jovanovic (1982) and Hopenhayn among the equilibrium models with heterogeneous-productivity producers; his static model has a large pool of ex-ante identical potential entrants who pay a sunk cost to draw productivity and produce only if the draw gives nonnegative profit — [Syverson 2011, NBER w15712](https://www.nber.org/system/files/working_papers/w15712/w15712.pdf)
- Luttmer (2007, QJE 122(3):1103-1144): idiosyncratic productivity improvements + selection of successful firms + imitation by entrants; small firms with negative growth face an endogenous exit decision; Zipf's law read as evidence that entry costs are high or imitation difficult; calibration to US data attributes about half of output growth to selection but implies a "puzzlingly high" variance of combined shocks — [EconPapers](https://econpapers.repec.org/RePEc:oup:qjecon:v:122:y:2007:i:3:p:1103-1144.)
- Haltiwanger-Jarmin-Miranda (REStat 2013): once age is controlled, no systematic relation between firm size and growth; young firms create jobs regardless of size; after five years many young firms are out, destroying nearly half the jobs created by all new firms, while surviving young firms still grow faster than mature ones — [NBER digest](https://www.nber.org/digest/feb11/who-creates-jobs); [NBER w16300](https://www.nber.org/papers/W16300)
- Decker et al. (EER 2016): most startups fail within five years but a small fraction grow very fast (strongly positively skewed growth among young firms); high-growth young firm propensity fell after 2000 — [NBER w21776 digest](https://www.nber.org/digest/feb16/w21776.html)
- Learning about DEMAND versions: Arkolakis-Papageorgiou-Timoshenko (RED 2018) put Jovanovic learning into a monopolistic-competition model with productivity heterogeneity; a companion paper (Bastos-Dias-Timoshenko) says this framework cannot explain age-dependence of growth conditional on size — [IDEAS](https://ideas.repec.org/a/red/issued/15-260.html); [search summary of related work](https://ideas.repec.org/p/red/sed017/179.html)
- US plants: a 40-year-old plant employs more than 7x the workers of a plant aged 5 or younger (Hsieh-Klenow QJE 2014); Mexico about 2x, India little growth — [NBER w18133 / QJE abstract](https://www.nber.org/papers/w18133)

### Inferences
- For a monthly ABM, passive learning (Jovanovic) is the cheapest route: each firm has a fixed latent type, the owner updates a Gaussian posterior from realised profit and exits when the posterior mean (not a single month's loss) falls below the reservation level. Hazard falls with age because the posterior tightens and low-type firms have been filtered out; size rises with age if size is tied to the posterior mean (or to true type among survivors).
- Hazard falls with size mainly via the age/type correlation, which matches HJM (age matters, size per se does not once age is controlled); do not hard-wire a direct size effect.
- Ericson-Pakes (active learning/investment) and Melitz/Hopenhayn (known productivity, fixed cost, productivity process) are heavier; Hopenhayn with a persistent productivity process gives falling hazard only through selection on a mean-reverting state, and generates less up-or-out unless entrants draw from a worse distribution. (Background knowledge, not verified in this session.)

### Gaps
- No fetched text for Hopenhayn 1992, Ericson-Pakes 1995, Melitz 2003 or Pakes-Ericson 1998; their testable predictions and parameter values are not sourced here.
- Jovanovic's exact functional form (normal signals, hazard-by-age result) not verified from full text.

## Q2. Empirical dispersion and persistence of firm productivity; entrant vs incumbent gap

### Takeaway
Within-industry TFP dispersion is large (90-10 ratio about 1.9, i.e. ~0.65 log points, sd roughly 0.2-0.3 log points for plants of homogeneous products) and persistent (annual autocorrelation about 0.6-0.8, revenue productivity ~0.75-0.80). Entrants are not noticeably less productive in physical terms; they are smaller and lower in demand.

### Cited Findings
- Average 90th-10th percentile log-TFP gap within 4-digit SIC US manufacturing industries is 0.651, a TFP ratio e^0.651 = 1.92; cross-industry sd of that gap is 0.173; labour-productivity 90-10 ratio is over 4:1 (Syverson 2004) — [Syverson 2011 NBER w15712](https://www.nber.org/system/files/working_papers/w15712/w15712.pdf); [Syverson 2004 NBER w10049](https://www.nber.org/papers/w10049.pdf)
- Regressing plant TFP on lagged TFP gives autoregressive coefficients of order 0.6-0.8 (cites Abraham-White 2007 and FHS) — same Syverson 2011 PDF
- FHS 2008 (homogeneous-product industries, 11 products, N=17,699 plant-years, Census of Manufactures): all productivity measures have sd exceeding 20 log points within industry-year; sd of physical TFP 0.26, revenue TFP 0.22, traditional TFP 0.21, price 0.18 (log points, product-year effects removed); correlation of physical TFP with price is -0.54; physical TFP dispersion exceeds revenue TFP dispersion — full-text extraction of [NBER w11555](https://www.nber.org/papers/w11555.pdf) Tables 1
- FHS 2008 Table 3 persistence. Five-year-lag coefficient and implied ONE-YEAR persistence (unweighted / revenue-weighted): traditional TFP 0.249 -> 0.757 / 0.303 -> 0.788; revenue TFP 0.277 -> 0.774 / 0.789; physical TFP 0.312 -> 0.792 / 0.804; price 0.817 / 0.818; demand shock 0.619 -> 0.909 / 0.843 -> 0.966. Larger plants more persistent — [NBER w11555](https://www.nber.org/papers/w11555.pdf)
- FHS 2008 Table 4 (regression of level on entry/exit dummies relative to continuers, unweighted): exiters have physical TFP lower by 0.021 log points (revenue TFP -0.022); entrants' physical TFP higher by +0.017 (revenue TFP +0.012); demand shock of exiters -0.354 and entrants -0.366 (sd units of the demand measure, whose sd ~1.0). Revenue-weighted: entrants' physical TFP +0.100, price -0.055 — [NBER w11555](https://www.nber.org/papers/w11555.pdf)
- FHS 2008: younger producers charge lower prices than incumbents, so revenue-TFP understates entrants' physical productivity advantage — [NBER w11555 abstract](https://www.nber.org/papers/w11555)
- Hsieh-Klenow: TFPR dispersion is the signature of misallocation; the average 90-10 TFP ratios above 5:1 in China and India (3:1 China, 5:1 India in Syverson's slides) — [BFI slides](https://bfi.uchicago.edu/wp-content/uploads/2024/07/1-Chad-Syverson.pdf). The US sd of log TFPR (value sometimes quoted ~0.49) I could not verify.
- Decker et al.: dispersion in plant-level TFP increased post-2000 — [NBER w21776 slides summary](https://www.nber.org/papers/w21776)

### Inferences
- Calibration anchors for a fixed-type draw: log productivity multiplier sd about 0.20-0.26 (FHS TFP sd) or 0.5 (if you include demand/size). A 90-10 gap of 0.65 corresponds to sd = 0.651/(2*1.2816) = 0.254 for a normal. This is a derived number.
- Annual rho 0.75-0.80 means monthly rho = 0.76^(1/12) ~ 0.977 (derived) if productivity is allowed to drift; a pure fixed-type model is rho = 1.
- Entrant gap: the data do not support entrants being drawn from a materially worse TFPQ distribution (FHS: entrants slightly higher physical TFP); exit selection on TFPQ is mild (see Q3).

### Gaps
- Hsieh-Klenow US TFPR sd and entrant-incumbent gaps by Bartelsman-Haltiwanger-Scarpetta (AER 2013; IZA DP 1374) not extracted; only abstract-level hits.
- Bartelsman et al.: a fragment says young establishments have faster productivity growth than incumbents, unconfirmed.

## Q3. Is demand more important than physical productivity for survival?

### Takeaway
Yes in the FHS 2008 data: a one-sd demand shock lowers exit probability 3-4 times as much as a one-sd physical-productivity shock, and demand shocks are far more persistent. Foster-Haltiwanger-Syverson (2016) further find that the slow growth of new plants reflects a demand deficit built up by active customer accumulation, not cost.

### Cited Findings
- Table 6 probit coefficients on exit by the next census (unweighted; weighted): traditional TFP -0.073 (-0.055); revenue TFP -0.063 (-0.062); physical TFP -0.040 (-0.031); price -0.021 (-0.034); demand shock -0.047 (-0.038) alone. Physical TFP with price: -0.062 and price -0.069; physical TFP with demand: -0.034 (physical) and -0.047 (demand) (unweighted) — [NBER w11555](https://www.nber.org/papers/w11555.pdf)
- A one-sd rise in traditional TFP, revenue TFP, physical TFP, price, demand corresponds to declines in 5-year exit probability of 1.5, 1.4, 1.0, 0.4 and 5.0 percentage points; mean five-year exit rate about 20%. Controlling for both TFPQ and price: 1.6 and 1.2 pp. Text states demand is "a predominant determinant of survival" and demand shocks are 3-4 times larger in effect than a sd of physical productivity — same source
- The larger exit response to demand reflects greater volatility and greater marginal effect of demand shocks; demand shocks are more persistent than productivity (one-year 0.91 vs 0.79) — same source
- FHS 2016 (Economica 83:91-129): new plants are about as technically efficient as older ones and small in spite of their costs; they start with a demand deficit erased slowly if they survive; active demand accumulation tied to past production decisions dominates passive accumulation — [UMD publication page](https://econ.umd.edu/publication/slow-growth-new-plants-learning-about-demand); [NBER w17853](https://www.nber.org/papers/w17853)
- Selection based on revenue productivity understates both effects as it mixes demand and technical efficiency — [NBER w11555](https://www.nber.org/papers/w11555)

### Inferences
- For the ABM: let the latent type be a demand/profitability multiplier (applied to realised revenue per worker or a customer-base share), not worker output; it is more persistent (annual 0.9-0.97) and has larger exit impact. A 5-year exit gradient of 5 pp per sd out of a 20% base (25% relative per sd) is a plausible target when validating.
- Entrants should start with a demand deficit that closes with survival (customer accumulation), which gives size rising with age without needing physical productivity gains.

### Gaps
- The estimates cover 11 homogeneous-product manufacturing industries at 5-year census horizons; no monthly or service-sector evidence.
- Demand shock is a residual measure (authors say so), so it may capture many things.

## Q4. How ABMs implement firm heterogeneity (exact rules and parameter values)

### Takeaway
K+S (Dosi et al.) uses stochastic innovation/imitation on capital-good firms' productivity, with a Bernoulli success draw and Beta-distributed proportional jumps; consumption-good firms differ through machine vintages and compete via replicator dynamics, with exit when market share is about zero or net worth negative. CATS-type models get heterogeneity from financial fragility/random price draws rather than from productivity draws; I could not extract their exact rules.

### Cited Findings
- K+S rules (Dosi, Fagiolo, Napoletano, Roventini, Treibich; OFCE WP 2012-06; JEDC 2015): R&D RD_i(t) = nu * S_i(t-1); split IN = xi*RD, IM = (1-xi)*RD; innovation success Bernoulli with theta_in = 1 - exp(-zeta1*IN); new technology A_i(t)(1 + x_A) and B_i(t)(1 + x_B), x ~ Beta(alpha1,beta1) on [x_lo, x_hi], x_lo in [-1,0], x_hi in [0,1]; imitation Bernoulli theta_im = 1 - exp(-zeta2*IM), copies a competitor, with probability weighted by Euclidean technological distance — [OFCE WP 2012-06](https://ife.eco/ofce/pdf/dtravail/WP2012-06.pdf)
- K+S benchmark values: nu = 0.04, xi = 0.5, zeta1,2 = 0.3, (alpha1,beta1) = (3,3), support [-0.15, 0.15], F1 = 50 capital-good firms, F2 = 200 consumption-good firms, initial mark-up 0.20, replicator coefficient chi = 1, competitiveness weights omega = 1, interest 0.025 — same source (Appendix B)
- K+S consumption-good firms: competitiveness E_j = -omega1*p_j - omega2*l_j; market share replicator f_j(t) = f_j(t-1)[1 + chi (E_j - Ebar)/Ebar]; demand D_j = f_j*C — same source
- K+S exit rule: firms with near-zero market share and/or negative net worth exit and are replaced by new firms (fixed number of firms); entrants are random copies of incumbents — same source, step 8 of the timeline
- Metzig-Gordon (arXiv 1211.5575) ABM: heterogeneous enterprises, bankruptcy and new entry; the lifetime of an enterprise shortens with the number of new entries per iteration — [arXiv](https://arxiv.org/pdf/1211.5575) (hit by accident while searching for Napoletano et al.; rules not extracted)
- Napoletano-Delli Gatti-Fagiolo-Gallegati line: persistent firm heterogeneity in technology and financial attributes; above-average productivity gives lower costs, higher cash flow, better ability to bear bankruptcy risk — [LEM WP 2005-03 search result](https://www.lem.sssup.it/WPLem/files/2005-03.pdf)

### Inferences
- K+S innovation gives a multiplicative random walk in productivity with step sd about 0.057 (derived: Beta(3,3) variance is 1/28, sd 0.189 of the unit range, times the 0.30 support width), arriving with probability about 1-exp(-0.3*0.5*0.04*S) per period; this is an innovation process, not a draw-at-entry type. Entrants as copies of incumbents means no entrant productivity gap by construction.
- A simple analogue for the household/firm ABM: x ~ 0.3*Beta(3,3) - 0.15 as a multiplicative step.

### Gaps
- Assenza et al. (2015), Gaffeo and Delli Gatti CATS exact parameters not retrieved (publisher PDFs/ certificate errors); K+S 2010 JEDC original PDF failed to fetch (SSL error), the numbers above come from the 2012 K+S variant.

## Q5. Simple monthly rule candidates and parameters implied by 80/50/34% survival at 1/5/10 years

### Takeaway
BLS targets: 79.6, 50.6, 34.7% at 1, 5, 10 years (2013 cohort). A Jovanovic rule (latent type, Gaussian updating from monthly profit, exit when the posterior mean falls below zero, plus small exogenous hazard) reproduces them with signal-to-noise very low: monthly profit noise about 7-8 times the sd of types.

### Cited Findings
- BLS 2013 private-sector cohort survival (March of each year): 100.0% at age 0, 79.6% at age 1, 50.6% at age 5, 34.7% at age 10; 1-year survival ranges 74.9% (information) to 87.5% (agriculture), 10-year 24.5% (mining) to 50.5% (agriculture); manufacturing 82.6 / 57.7 / 43.6% — [BLS TED 2024](https://www.bls.gov/opub/ted/2024/34-7-percent-of-business-establishments-born-in-2013-were-still-operating-in-2023.htm)
- Establishment 1-year survival roughly 74-78% by census division for 1994-2022 births, lower for 2001 and 2008 births — [BLS TED 1-year survival](https://www.bls.gov/opub/ted/2024/1-year-survival-rates-for-new-business-establishments-by-year-and-location.htm)
- The 0.4%/month hazard at 21-25 years and 2%/month at age 1 quoted in the brief come from the user's own context; I did not find a source for them.
- FHS 2008 persistence values in Q2 supply drift calibration: annual 0.75-0.80 for productivity, 0.91-0.97 for demand.

### Inferences (my own simulation, NOT from literature; calibrated, not estimated)
- Model: type theta_i ~ N(d, 1) in units of prior sd, exit threshold 0. Each month profit y = theta + sigma*e, e ~ N(0,1). Posterior mean m_t = (d + sum(y)/sigma^2)/(1 + t/sigma^2). Exit when m_t < 0, plus exogenous monthly hazard h. Grid search with 20,000 firms and 300 months.
- Best fits (survival at 12/60/120 months vs target 79.6/50.6/34.7; hazards in %/month):
  - d=0.6, sigma=6.5, h=0.0035: 80.6 / 48.7 / 36.0; hazard months 1-12 1.8, year 5-6 0.60, year 10-11 0.44, years 21-25 0.37
  - d=0.5, sigma=8, h=0.0025: 81.1 / 48.5 / 36.9; hazard 1.7, 0.56, 0.36, 0.27
  - d=0.5, sigma=8, h=0.0030: 80.7 / 47.1 / 34.7; hazard 1.8, 0.59, 0.42, 0.33
- Hazard shape (about 1.8%/mo falling to about 0.3%/mo at 21-25 years) matches the user's target pattern of about 2% to about 0.4%. The grid is coarse; the fit is within about 2 pp on each point and not unique (d, sigma, h trade off).
- Reading: the mean type should be about 0.5 type-sd above the exit threshold; noise per month should be about 7-8 times the type sd; i.e. type is about 13% of the monthly noise sd. Exogenous (non-selection) hazard needs only about 0.25-0.35%/month (3-4%/yr). Information after 12 months is weak (sqrt(12)/8 about 0.43 of a prior sd), which is why the hazard falls over decades not months.
- Practical consequence for the current ABM: its 25%/month hazard stems from exiting on raw noisy profit. Replacing that by an owner who exits only on a posterior mean (or a running average of profit net of reservation), with a fixed type, gives the right order of magnitude. Alternatives: a fixed log-normal multiplier with sd about 0.25 (Q2) plus slow AR(1) drift (monthly rho about 0.977 for rho_annual 0.76, derived) works as the true-type process; the learning rule is what turns it into survival curves.
- Size: tie target size/hiring to posterior mean to get size rising with age; add an entrant demand deficit that closes (FHS 2016) as an alternative route.

### Gaps
- The simulation calibrates 3 parameters to 3 points (just identified); the hazard at 21-25 years and the size-age profile are untested out-of-sample. The Hsieh-Klenow US size ratio (7x at 40 years) is a useful extra target but not simulated.
- I did not fit AR(1) drift jointly with learning; with drift the posterior must discount old data, which would raise the hazard at old ages; magnitude unknown.
- Real exit includes acquisition, voluntary closure and financing failures, not only low profitability; BLS data are establishment survival, not firm survival.

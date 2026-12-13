# Wage setting responding to labour-market tightness (replacing fixed-u* wage rule in ABM)

Method note: ~17 tool calls; search snippets plus two full PDFs read via pdftotext (Barnichon-Shapiro WP, Grigsby-Hurst-Yildirmaz, Lengnick). Items marked UNVERIFIED come from my background knowledge, not a fetched source; treat as leads. Several requested sources (K+S, Caiani, Eurace, Davis-Faberman-Haltiwanger wage results, Dickens et al.) could not be read in full: see Gaps.

## 1. Wage/price growth vs V/U, unemployment, quits, job-to-job flows (slopes, units)

### Takeaway
Tightness measures built from vacancies (V/U) and job-to-job/quit rates predict wage and price growth better than the unemployment rate alone, mainly because Beveridge-curve shifts break the u-link. Published slopes are per one standard deviation of z-scored regressors, so they do not transfer directly as per-unit ABM parameters; the structurally useful message is that pressure should key on vacancies/hiring failure, not on a fixed u*.

### Cited Findings
- Barnichon-Shapiro (FRBSF WP 2024-22, "Phillips Meets Beveridge"): V/U outperforms unemployment as the Phillips curve forcing variable; reason is Beveridge-curve shifts (matching efficiency). Vacancy-filling-cost proxies do better still. — [FRBSF WP2024-22](https://www.frbsf.org/wp-content/uploads/wp2024-22.pdf)
- Their Table 1 (1995-2023, dependent variable core PCE inflation, regressors z-scored, so coefficient = effect of +1 s.d. on inflation, percentage points): unemployment rate -0.20 (se 0.09); V/U (theta-hat) 0.36 (0.09); vacancy-filling-cost chi-hat 0.48; generalized V/U 0.47; generalized filling cost 0.71. On "cyclical core" inflation 2005-23: u -0.77, V/U 0.99, chi 1.15. Adjusted R2: 0.03 (u) vs 0.11 (V/U) vs 0.40 (generalized cost). — [same PDF, Table 1]
- Table 2 (1960-2023, controlling long-run expectations): u -0.25 (0.06), V/U 0.33 (0.06); partial R2 0.039 vs 0.080, i.e. V/U explains twice as much. OLS coefficients are likely biased down by endogeneity/supply shocks; IV with monetary shocks gives roughly 4x larger, similar-magnitude coefficients for all variables (u -1.12, V/U 1.00) with large standard errors. — [same PDF, Table 2 and text]
- These are PRICE (core inflation) Phillips curves, not wage curves. Ball-Leigh-Mishra (NBER WP 30613, BPEA Fall 2022) likewise use V/U as tightness; high V/U in 2021-22 explains much of the rise in core inflation. Their exact coefficients were not retrieved. — [NBER w30613](https://www.nber.org/papers/w30613)
- Moscarini-Postel-Vinay (AER P&P 2017): "EE wage Phillips curve": wage inflation co-moves with the employer-to-employer (EE) rate as strongly as with the employment rate; EE transitions interpreted as a labour-demand measure. Mechanism: job ladder, offers accepted or matched by incumbents raise costs. — [AER P&P via EconPapers](https://econpapers.repec.org/RePEc:aea:aecrev:v:107:y:2017:i:5:p:364-68)
- Karahan-Michaels-Pugsley-Sahin-Schuh (AER P&P 2017): cross-state, wage growth tightly linked to the job-to-job transition probability; conditional on it, the unemployed job-finding probability has no extra explanatory power. — [AEA paper page](https://aeaweb.org/conference/2017/preliminary/paper/keGZfFte); [EconPapers](https://econpapers.repec.org/RePEc:aea:aecrev:v:107:y:2017:i:5:p:353-57)
- Contrary evidence: New Zealand admin data find the unemployed job-finding rate does matter for new-hire wages, and JJ rate has no effect on stayers' wages once job-finding and inactivity-to-employment rates are controlled. — [Ball et al. (ANU Crawford WP 15/2020)](https://crawford.anu.edu.au/sites/default/files/2025-01/15_2020_ball_groshenny_karagedikli_ozbilgin_robinson0.pdf)
- France/Italy: JJ flows contribute positively to wage growth but are smaller and much less cyclical than in the US, so aggregate contribution is low; transitions into/out of non-employment remain key. — [Banque de France WP 756](https://banque-france.fr/system/files/2023-01/wp756.pdf)
- Faberman-Justiniano (Chicago Fed Letter 337, 2015): quit rate tracks ECI wage growth, correlation 0.88 contemporaneous, 0.92 with quits leading one quarter; quits lead wages by 1-2 quarters. — [Chicago Fed Letter 337](https://www.chicagofed.org/publications/chicago-fed-letter/2015/337); [EconPapers](https://econpapers.repec.org/RePEc:fip:fedhle:00025)
- Later Chicago Fed Letter 491 (Dec 2023) attributes the gap between stable unemployment and rising/moderating wage growth partly to job switching and vacancies. — [CFL 491](https://www.chicagofed.org/publications/chicago-fed-letter/2023/491)

### Inferences
- Candidate ABM tightness variable: V/U (or filled-vs-posted vacancy ratio) and the model's own quit/job-to-job rate, not u-u*. Because the literature coefficients are standardised, calibrate the ABM slope by matching an elasticity of wage growth to log(V/U) in simulation, using the shape (positive, concave-ish in V/U) rather than raw numbers.
- A V/U pressure term self-limits: when unemployment falls vacancies go unfilled only if firms cannot afford to bid; adding a ceiling from ability to pay (section 2) stops the wage-bill/revenue ratchet.

### Gaps
- Unstandardised slopes (pp of wage growth per unit V/U) not retrieved; Ball-Leigh-Mishra and Moscarini-Postel-Vinay coefficient tables not read. Barnichon-Shapiro results are price, not wage, Phillips curves.

## 2. Firm-level wage response to hiring difficulty and ability to pay

### Takeaway
Rent-sharing elasticity of wages to firm value added per worker is about 0.05-0.15 (survey), i.e. a 10% rise in productivity/value added raises pay 0.5-1.5%. Recruiting intensity (not just posted vacancies) is the margin firms use to fill jobs, and wages are one instrument among several.

### Cited Findings
- Card-Cardoso-Heining-Kline (JOLE 2018; NBER 22850): rent-sharing elasticities in matched worker-firm studies roughly 0.05-0.15; about 20% of wage variance attributed to firm premiums. Their Portuguese estimates are stable across productivity measures. — [NBER w22850](https://www.nber.org/papers/w22850); [Berkeley PDF](https://eml.berkeley.edu/~pkline/papers/CCHK-JOLE.pdf) (range as relayed by search summary; check full text before citing exact figure)
- Davis-Faberman-Haltiwanger (QJE 2013): vacancy yield (hires per vacancy) is countercyclical; recruiting intensity per vacancy drives the hires elasticity of the job-filling rate and explains the breakdown of the standard matching function; employers use instruments beyond vacancies (compensation among them). Recruiting intensity per vacancy fell 22% vs 2007Q4 (follow-up paper). — [DFH QJE 2013](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/Establishment_Level_Behavior_Vacancies_Hiring_QJE_2013.pdf); [NBER w16265](https://www.nber.org/papers/w16265)

### Inferences
- Rule form: dw_i = a * (hiring-failure signal_i) + b * (own revenue-per-worker growth), with total capped so wage bill share of revenue stays below a ceiling; b ~ 0.05-0.15 pass-through of productivity gains, which is orders of magnitude lower than full indexation and directly prevents the 99% wage-bill ratchet.

### Gaps
- No quantitative wage-elasticity to vacancy duration found in the sources read; DFH wage results not retrieved.

## 3. How macro ABMs set wages (exact rules and parameters)

### Takeaway
Lengnick's baseline is the cleanest vacancy-driven rule I could verify: raise if a posted job went unfilled last month, cut if all jobs were filled for gamma months, by a random step up to delta (1.9%/month). Other ABMs' rules (K+S, Caiani, Eurace, Assenza) were not verified.

### Cited Findings
- Lengnick (JEBO 2013): at the start of each month a firm raises wage if a vacancy offered last month went unfilled; lowers it if all positions were filled throughout the last gamma months; adjustment w_new = w_old*(1 ± eps), eps ~ U[0, delta]. Inspired by Gaffeo et al. (2008). Table 1 lists delta = 0.019 (max 1.9% per month step) and a value 24 appearing in the same parameter block (likely gamma, months of full staffing before a cut; the PDF extraction does not label it unambiguously). 1000 households, 100 firms. — [Lengnick 2013 PDF](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)
- Same model: household reservation wage is raised to current labour income if above it; after a month unemployed it is cut by 10%; employed workers earning below reservation search harder; unemployed apply to up to beta = 5 firms (the "5" in Table 1 is beta, "visit until beta firms visited"). Footnote: wage cut of >=5% (>=10%) occurs only with probability 0.01 (0.006). Firms in distress force an immediate wage cut. — same PDF
- Lengnick reproduces a Phillips curve and Beveridge curve endogenously with this rule; unemployment falls with reservation-wage flexibility but wage flexibility alone does not eliminate unemployment. — same PDF
- K+S family (Dosi-Fagiolo-Roventini 2010 JEDC; Dosi et al. 2015 JEDC): wage formation tied to productivity, inflation and unemployment; exact equation and psi parameters NOT retrieved. — [Dosi et al. 2015 EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:52:y:2015:i:c:p:166-189); [labour-augmented K+S](https://www.lem.sssup.it/WPLem/files/2018-24.pdf)
- Eurace@Unibi: multi-round labour search; wage-setting paper Dawid-Harting-Neugart (2021) compares (de)centralised wage setting; rule not retrieved. — [IDEAS](https://ideas.repec.org/p/dar/wpaper/124807.html)
- Caiani et al. (JEDC 2016) benchmark: full text at [Columbia PDF](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf); wage rule not read.
- UNVERIFIED (background recollection): K+S wage change = psi1*inflation-change + psi2*productivity-growth + psi3*(change in employment rate) with psi values around 1, 1, 0 in different papers; Caiani et al. adjust the wage with the lagged unemployment rate and productivity. Verify before use.

### Inferences
- Lengnick-type rule is directly implementable: unfilled-vacancy flag -> raise by U[0, ~2%] per month; sustained full staffing -> cut. For a yearly-reset model, aggregate to an annual step: raise by up to ~(1.019^12-1) ~ 25% if unfilled all year, but realised expected raises are about half the step times fraction of months with unfilled posts. Note the Lengnick rule has no ability-to-pay cap, so combine with section 2 cap.

### Gaps
- Exact K+S, Caiani, Eurace, Assenza-Delli Gatti-Grazzini, Riccetti rules and parameters unretrieved (PDFs binary or unfetchable; one LEM link failed TLS).

## 4. Downward nominal wage rigidity and reset frequency

### Takeaway
In US ADP payroll data about one third of job-stayers get no base-wage change in a year, only ~2.4% get a cut; changes are mostly annual and staggered across firms. Including job-changers, cuts rise to ~9% of changers.

### Cited Findings
- Grigsby-Hurst-Yildirmaz (AER 2021; NBER 25628; ADP, 2008-2016): 33% of hourly and 35% of salaried job-stayers have no nominal base-wage change over 12 months; 2.4% of stayers get a cut; of the ~66% with any change, 3.6% are cuts. — [NBER w25628 PDF](https://www.nber.org/system/files/working_papers/w25628/w25628.pdf)
- Size: conditional on an increase, mean 6.3%, median 3.5%; cuts mean/median ~7%; s.d. of annual change 6.5% (7.0% conditional); only 8.6% of workers get 0.1-2 pp increases vs 27.1% getting 2-4 pp (missing small changes, menu-cost pattern). — same PDF
- Timing: most firms change wages for most workers in one month; most stayers get a change one year after the last; January, April, July, October are peak months; strong staggered-contract evidence. — same PDF
- Aggregate including job-changers: ~71.3% of workers have a nominal wage change, ~9% of those cuts (vs 2% for stayers); 18.5% of workers switch jobs annually in their weighting. — same PDF
- Downward adjustments much more common in Great Recession than recovery (state dependence). — [AER 2021](https://www.aeaweb.org/doi/10.1257/aer.20190318)

### Inferences
- A yearly-reset model matches the data on frequency; add ~35% probability of no raise, ~2-3% cuts (more when firm distress), and floor cuts except when revenue/wage bill is under stress.

### Gaps
- Dickens et al. (IWFP) cross-country rigidity shares not retrieved.

## 5. Natural/frictional rate with would-be owners; avoiding fixed u*

### Takeaway
Nothing in the sources read addresses owner-inclusive unemployment directly. The literature's answer to a moving u* is to replace the gap u-u* with endogenous tightness (V/U, filled-vacancy shortfall, quit/EE rates), which are scale-free and need no natural rate.

### Cited Findings
- Barnichon-Shapiro show V/U-based forcing variables beat u partly because they absorb Beveridge-curve shifts that would move u*. — [FRBSF WP2024-22](https://www.frbsf.org/wp-content/uploads/wp2024-22.pdf)
- Lengnick's rule uses only firm-level failure to fill a vacancy, no u* anywhere, yet generates Phillips and Beveridge curves. — [Lengnick 2013](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)

### Inferences
- Define in-model frictional unemployment as the u at which hires per vacancy (yield) is neutral, or use a slow-moving average of past u (adaptive u*, e.g. EWMA with multi-year half-life) for any residual slack term; exclude would-be owners (voluntary, non-searching) from the tightness denominator by counting only searching job-seekers in V/U.

### Gaps
- No sourced estimate of a natural rate that includes would-be entrepreneurs.

## Suggested candidate rule (inference, to be calibrated)
Annual reset for firm i: dw_i = pi_indexation*inflation + b*(revenue-per-worker growth_i, b in 0.05-0.15) + a*(share of posted vacancy-months unfilled in past year, scaled so max ~ delta*12 hypothetical) + c*(quit rate_i - sector mean) ; hard cap: raise only if wage bill/revenue < ceiling; ~35% chance of freeze; cuts only under distress.

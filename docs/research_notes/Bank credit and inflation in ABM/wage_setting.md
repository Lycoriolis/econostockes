# Nominal wage setting: response to prices and unemployment (evidence, ABM rules, recommended rule)

Context: monthly-step ABM (Wright's "Social Architecture of Capitalism" extension). Wages are drawn U[10, 90] coins per employee per month, the hiring threshold is cash > 50 (the mean wage), and prices = spending / goods. Stage 3 bank credit lets the price level grow, so the wage range needs a rule linking it to prices and unemployment.
Labels used below: **[E]** = empirical evidence; **[M]** = modelling choice or inference.

## 1. How often are nominal wages reset? Downward nominal wage rigidity

### Takeaway
Wages are typically reset about once a year. The firm-level modal frequency is annual: about 60% of European firms in 2007–08 and about 49% in 2010–13. In the US the individual-level hazard is about 21–27% per quarter, peaking at 12 months. Nominal wage cuts are rare: freezes pile up at zero instead.

### Cited Findings
- [E] ECB Wage Dynamics Network (2nd wave, about 17,000 firms): about 60% of firms say they typically change wages once a year. Frequency is mainly linked to national institutions. — [WDN final report, Dec 2009](https://ECB.eu/home/pdf/wdn_finalreport_dec2009.pdf)
- [E] WDN 3rd wave (25 EU countries, 2010–13): about 49% of firms changed base wages once a year and about 40% at other frequencies. — [ECB Occasional Paper 192 (2017)](https://ecb.europa.eu/pub/pdf/scpops/ecb.op192.sl.pdf)
- [E] Wage changes became less frequent after the Great Recession, and fell most where wage growth slowed most. — [Branten, Lamo, Rõõm, ECB WP 2159 (2018)](https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2159.en.pdf)
- [E] Wage changes cluster in January (Belgian WDN survey, other WDN studies). — [ECB WDN materials](https://www.ecb.europa.eu/pub/research-networks/html/researcher_wdn.fr.html)
- [E] US SIPP data corrected for measurement error (Barattieri, Basu, Gottschalk, AEJ: Macro 2014, 6(1):70–101):
  - the average quarterly probability of a nominal wage change is 21.1–26.6%, depending on the assumptions;
  - the hazard rises and then falls, peaking at 12 months;
  - there is no significant seasonality;
  - changes are much more likely on a job switch.
  - The earlier NBER WP (w16130) reported 5–18% per quarter, from a different sample and method.
  — [Boston Fed WP 10-11](https://www.bostonfed.org/publications/research-department-working-paper/2010/some-evidence-on-the-importance-of-sticky-wages.aspx); [RePEc AEJ entry](https://econpapers.repec.org/RePEc:aea:aejmac:v:6:y:2014:i:1:p:70-101)
- [E] International Wage Flexibility Project (Dickens et al., JEP 2007; 31 datasets, 16 countries, 360 wage-change distributions):
  - it finds both downward nominal and downward real wage rigidity, with large cross-country variation;
  - DNWR is identified by a spike of wage freezes and missing nominal cuts;
  - union density is the only robust correlate of downward real rigidity.
  — [IZA DP 2487 / JEP "How Wages Change"](https://econpapers.repec.org/RePEc:iza:izadps:dp2487); [Brookings paper](https://www.brookings.edu/wp-content/uploads/2016/06/02_labormarket_dickens.pdf)

### Inferences
- [M] Converting the BBG quarterly hazard of 0.21–0.27 to a monthly hazard gives 1 − (1 − h)^(1/3) ≈ 0.075–0.10 per month. This is consistent with Calvo resets at 1/12 per month (mean duration 12 months), or with Taylor-style 12-month staggered contracts.
- [M] Two options for the ABM:
  - Calvo: each employer resets with probability λ = 1/12 per month. This gives a smooth aggregate.
  - Taylor: each employer resets every 12 months on a fixed, staggered anniversary. This is closer to the 12-month hazard peak and January clustering.
  - Both give the same mean lag. Taylor is deterministic and easier to test.
- [M] Downward nominal rigidity should be a floor: at a reset, the nominal index cannot fall, except when the firm cannot pay. Lengnick (section 5) also allows cuts only rarely.

### Gaps
- I did not verify a single headline number for the share of wage cuts prevented by DNWR in the IWFP; the commonly cited "28%" was not confirmed.
- I did not retrieve the WDN figures for the share of firms that never cut wages, or the share that froze wages in 2009.

## 2. Formal indexation (COLA, Belgium, Luxembourg, Italy, Brazil): coverage and lags

### Takeaway
Automatic full indexation is now rare: in the euro area only Belgium and Luxembourg have it for all wages. Historical high-inflation regimes indexed every 6 months (Brazil) or quarterly (Italy). The lag runs from a few months (Luxembourg uses a 6-month moving average; Belgium a 4-month smoothed index plus once-a-year or 2% pivot triggers) to a year.

### Cited Findings
- [E] Euro area public wages, 2022: full or partial price indexation exists in only 5 countries, covering 19% of the euro-area public wage bill. Belgium and Luxembourg are fully indexed to a backward-looking cost-of-living index, about 5% of the public wage bill. The ECB judges indexation-driven second-round effects relatively limited. — [ECB Economic Bulletin Box 5/2023](https://www.ecb.europa.eu/press/economic-bulletin/focus/2023/html/ecb.ebbox202305_08~37403a54da.de.html); [Cyprus Mail summary](https://cyprus-mail.com/2022/08/11/wage-indexation-relatively-limited-in-eurozone-says-ecb)
- [E] Luxembourg indexes on a 6-month moving average of the national CPI. — [BNN Bloomberg, Aug 2022](https://www.bnnbloomberg.ca/near-record-inflation-tests-belgium-s-automatic-wage-indexation-1.1803808)
- [E] Belgium:
  - The reference index is the "health index", which is CPI excluding alcohol, tobacco and motor fuel. It is smoothed as a 4-month average.
  - The timing depends on the joint committee. Some adjust once a year (JC 200 on 1 January), some on several fixed dates, and some by +2% each time the smoothed index crosses a "pivot".
  - A 2026 reform ("index in cents") caps indexation for base salaries above €4,000 per month but keeps the mechanism.
  — [FGTB guide (2025)](https://fgtb.be/sites/default/files/2025-05/Index_EN%20final.pdf); [PwC Legal Belgium](https://www.pwclegal.be/en/news/limitation-of-automatic-salary-indexation--what-does-the--index-.html)
- [E] Italy's scala mobile:
  - it dated from 1945;
  - from 1975 a single "punto unico di contingenza" applied across all sectors and grades;
  - adjustments were initially quarterly, later bimonthly;
  - it was abolished by the Protocol of 31 July 1992 and the Agreement of 23 July 1993.
  — [Varesenews (Italian)](https://www.varesenews.it/2006/03/c-era-una-volta-la-scala-mobile/256926/?output=pdf); [Maccarrone, Euromemo 2023](https://euromemo.eu/wp-content/uploads/2023/09/Inflation-and-collective-bargaining-in-Italy_Maccarrone-Euromemo.pdf)
- [E] Brazil:
  - from November 1979, wages were reset every 6 months on the cost of living;
  - moving from 12 to 6 months is credited with raising inflation;
  - later proposals were for 3 months.
  — [PUC-Rio TD 154](https://www.econ.puc-rio.br/uploads/adm/trabalhos/files/td154.pdf); [IPEA study of rules 1979–92](https://repositorio.ipea.gov.br/bitstream/11058/13747/1/regulacoes_e_padroes_de_reajuste_salarial.pdf)
- [E] The lagged-CPI coefficient in wage Phillips curves for 10 advanced economies is generally positive, consistent with partial COLA or informal pass-through. It is unstable across specifications and not always significant. — [Bank of Canada SDP 2019-8](https://www.bankofcanada.ca/wp-content/uploads/2019/08/sdp2019-8.pdf)

### Inferences
- [M] Formal 100% indexation fits only a "Belgium/Luxembourg" or high-inflation scenario. A realistic modern default is partial indexation. Section 3 suggests effective pass-through of about 0.5–0.7 within a year, rising to about 1 over 2–3 years.
- [M] Lag menu for the model, in months:
  - Luxembourg-like: about 3–6 months (moving average plus trigger);
  - Belgium JC 200: up to 12 months on a 4-month smoothed index;
  - Brazil 1979–: 6 months;
  - Italy scala mobile: 3 months (later 2).

### Gaps
- I found no source for the share of US workers covered by COLA clauses (historically in union contracts).
- I found no source on Israel's 1980s indexation.
- I found no source for the share of Belgian private-sector workers by indexation regime.

## 3. Pass-through of the 2021–23 inflation to wages

### Takeaway
Nominal wages lagged prices by roughly 1–2 years:
- euro-area real compensation per employee fell about 5% by Q4 2022 and was back within about 0.5% by Q1 2025;
- US real average hourly earnings fell year-on-year for 25 straight months (Apr 2021–Apr 2023), then turned positive;
- in mid-2024, real wages were back to pre-2020 levels in only 19 of 35 OECD countries.
So pass-through is close to full in the long run, but slow and partial within the first year.

### Cited Findings
- [E] Euro area:
  - HICP-deflated compensation per employee hit its peak loss of about 5% below Q4 2021 in Q4 2022, and was about 0.5% below by Q1 2025;
  - real producer wages are already above pre-surge levels;
  - market services had caught up by Q1 2025, while industry, construction and the public sector still lag.
  — [ECB Economic Bulletin Box 5/2025](https://www.ecb.europa.eu/press/economic-bulletin/focus/2025/html/ecb.ebbox202505_04~a71cdfe394.en.html)
- [E] Catching up with past inflation is an important driver of 2023–24 euro-area wage growth. Negotiated wages were stable and low in 2020–21. — [ECB Economic Bulletin Article 1/2025](https://www.ecb.europa.eu/press/economic-bulletin/articles/2025/html/ecb.ebart202501_02~05fb781826.en.html)
- [E] Euro-area real wages returned to their 2019 level in early 2025 but remain below the 2013–19 trend benchmark, mainly because productivity is weak. — [SUERF Policy Note (Viviano)](https://www.suerf.org/publications/suerf-policy-notes-and-briefs/the-uneven-recovery-of-real-wages-in-the-euro-area/)
- [E] US:
  - BLS real average hourly earnings fell 2.6% (Apr 2021–Apr 2022) and 2.8% (Aug 2021–Aug 2022);
  - the year-on-year change was negative for 25 consecutive months (Apr 2021–Apr 2023) and positive from May 2023, reaching +0.5% y/y by May 2024;
  - CPI inflation peaked at 9.1% in June 2022.
  — [BLS TED](https://www.bls.gov/opub/ted/2022/real-average-hourly-earnings-down-2-8-percent-from-august-2021-to-august-2022.htm); [Atlanta Fed macroblog, Jun 2024](https://www.atlantafed.org/blogs/macroblog/2024/06/27/are-real-wages-catching-up)
- [E] The Atlanta Fed Wage Growth Tracker (3-month moving average, paid-hourly workers) peaked at 7.1% in June–July 2022. — [FRED series](https://fred.stlouisfed.org/data/FRBATLWGT3MMAUMHWGTOPPH)
- [E] OECD Employment Outlook 2024: real wages were back to pre-2020 levels in 19 of 35 countries, roughly at 2019 on average. Recent real gains come mostly from falling inflation rather than faster nominal growth. — [OECD press release, Jul 2024](https://www.oecd.org/en/about/news/press-releases/2024/07/oecd-employment-at-record-high-while-the-climate-transition-expected-to-lead-to-significant-shifts-in-labour-markets.html)
- [E] ILO Global Wage Report 2024–25:
  - global real wages: −0.9% in 2022, +1.8% in 2023, about +2.7% in 2024 (a projection or early-2024 reading);
  - advanced G20 real wages: −2.8% in 2022 and −0.5% in 2023;
  - in most economies, real wages have not yet closed the cost-of-living gap.
  — [ILO news](https://www.ilo.org/resource/news/wage-inequality-decreasing-globally); [UN DESA summary](https://social.desa.un.org/sdn/is-wage-inequality-decreasing-globally)

### Inferences
- [M] Stylised calibration target: after a one-off price-level shock, the real wage falls almost one-for-one on impact, troughs about 12 months later at roughly 50–60% of the shock (euro area: about 5% real loss against about 10–11% cumulative HICP in 2021–22, which is an approximate figure not taken from these sources), and recovers in about 24–36 months.
- [M] Annual Calvo/Taylor resets with partial indexation θ ≈ 0.6 to inflation over the last 12 months reproduce this trough. Full catch-up later requires either θ → 1 over time or a "catch-up" term on the accumulated real-wage gap.

### Gaps
- I found no UK-specific figures; the ONS or Bank of England were not searched.
- I found no formal estimate of the 2021–23 pass-through coefficient or the lag distribution, as an impulse response.

## 4. Wage Phillips curve: response of nominal wage growth to unemployment

### Takeaway
Across 10 advanced economies (1992–2018), a 1 percentage point rise in the unemployment gap lowers annual nominal wage growth by about 0.2–0.4 pp (baseline −0.38). The slope is flatter after 2008, and about 3 times steeper when unemployment is rising. These estimates are similar to Galí (2011) and Galí-Gambetti (2019) for the US.

### Cited Findings
- [E] Bank of Canada, fixed-effects panel of 10 advanced economies, 1992Q1–2018Q2:
  - slack coefficients range from −0.2 to −0.4; the baseline on the HP-filtered unemployment gap is −0.38;
  - a 1 pp tighter prime-age employment ratio raises nominal wage growth by 0.25–0.45%;
  - lagged CPI enters positively;
  - allowing a crisis break gives −0.65 overall and −0.23 in the crisis period;
  - coefficients are about half as large after 2008;
  - gap coefficients are about 3 times larger when unemployment is rising;
  - curvature is small.
  — [Bank of Canada SDP 2019-8](https://www.bankofcanada.ca/wp-content/uploads/2019/08/sdp2019-8.pdf)
- [E] Galí-Gambetti (2019): unconditional US estimates show a declining slope, but conditional (structural) estimates suggest a smaller decline. — [NBER conference paper](https://conference.nber.org/conf_papers/f56567/f56567.pdf)
- [E] Galí, Smets, Wouters (2011) give a structural interpretation of the wage Phillips curve with unemployment as an observable. — [UPF WP 1266](https://econ-papers.upf.edu/papers/1266.pdf)

### Inferences
- [M] Annual-equivalent rule: g_w = θ·π_(−12m) − β·(u − u*) with β ≈ 0.3 (range 0.2–0.4, pp per pp, annual). Applied at an annual reset, the nominal index change is Δln W = θ·π_12m − 0.003·(u − u*) × 100, with u in percent.
- [M] Optional asymmetry: use β = 0.6 when u is rising and 0.2 when falling, following the "3 times steeper" finding. This is complexity the model may not need.

### Gaps
- I did not retrieve the exact Galí (2011) coefficient.
- I have no sourced estimate of regional or local "wage curve" elasticities for this note.

## 5. How agent-based models set wages (exact rules and coefficients)

### Takeaway
ABMs use two families of rule:
- **Institutional indexation:** K+S wage growth = ψ1·productivity growth + ψ2·CPI inflation + ψ3·relative change in unemployment. The baseline is ψ1 = 1 and ψ2 = ψ3 = 0.
- **Adaptive, local labour-market rules:** Lengnick, Caiani and others raise wages by a small random step when vacancies go unfilled or unemployment is low, and cut them (or reservation wages) after unemployment spells.

Adaptive rules give wages that track prices only indirectly, through the labour market.

### Cited Findings
- [E/ABM] Dosi et al. K+S model, quarterly periods.
  - Rule: w(t) = w(t−1)·[1 + ψ1·ΔAB/AB + ψ2·Δcpi/cpi + ψ3·ΔU/U], where AB is average productivity, cpi the consumer price index and U the unemployment rate.
  - Baseline (credit-augmented JEDC 2013 / OFCE WP 2012-06, parameter table): ψ1 = 1, ψ2 = 0, ψ3 = 0, so "wage just grows with average productivity". Dosi et al. (2010) explore other regimes.
  — [OFCE WP 2012-06 (Dosi, Fagiolo, Napoletano, Roventini)](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2012-06.pdf)
- [E/ABM] Labour-augmented K+S (Dosi, Pereira, Roventini, Virgillito, OFCE WP 2018-27):
  - Fordist regime:
    - w_o(j,t) = w_o(j,t−1)·[1 + max(0, WP)], with WP = ψ2·ΔA/A (aggregate) + ψ4·ΔA_j/A_j (firm), ψ2 + ψ4 = 1, so nominal wages never fall;
    - there is a minimum wage w_min(t) = w_min(t−1)·(1 + ψ2·ΔA/A).
  - Competitive regime:
    - the worker's requested wage is max(benefit, satisficing wage = moving average of the last T_s wages) if unemployed, otherwise w(t−1)·(1 + ε);
    - firms offer the lowest wage that fills their vacancies, capped at the break-even wage p·A.
  — [OFCE WP 2018-27](https://www.ofce.fr/pdf/dtravail/OFCEWP2018-27.pdf)
- [E/ABM] Lengnick (2013) baseline ABM (JEBO 86:102–120), monthly steps, 1000 households, 100 firms.
  - Firms:
    - a firm raises its wage if a vacancy went unfilled last month;
    - it cuts its wage if all positions stayed filled for γ = 24 months;
    - the step is w_new = w_old·(1 ± μ), μ ~ U[0, δ], δ = 0.019 (up to 1.9% per adjustment).
  - Households:
    - the reservation wage is raised to the current wage if the wage exceeds it;
    - after a month of unemployment it is cut by 10%.
  - Wage cuts of 5% (10%) or more occur with probability 0.01 (0.006).
  - Following Gaffeo et al. (2008), but without their minimum wage.
  — [Lengnick 2013 PDF](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)
- [E/ABM] Caiani et al. (2016) AB-SFC benchmark (JEDC 69:375–408), quarterly periods, 8000 households.
  - Asked wage: w_d(t) = w_d(t−1)·(1 − FN) if the worker was unemployed for more than 2 of the last 4 quarters. Otherwise w_d(t) = w_d(t−1)·(1 + FN), but only if aggregate unemployment u(t−1) ≤ υ.
  - FN ~ Folded Normal(0, 0.0094), with expected value about 0.0075 per quarter (equal to steady-state inflation g_ss = 0.0075 per quarter, about 3% per year).
  - υ = 0.08 (equal to steady-state unemployment of 8%); the dole is 0.4 of the average wage.
  — [Caiani et al. 2016 PDF](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- [E/ABM] Caiani dynamics: once wage growth stabilises, inflation overtakes it and compresses purchasing power. Markups over expected unit labour costs lag wage acceleration, so wage–price lags themselves generate cycles. — [same](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- [E/ABM] Lengnick's experiment:
  - more willingness of the unemployed to cut reservation wages lowers unemployment up to cuts of about 10%;
  - larger cuts worsen goods-market self-organisation;
  - flexibility alone never removes unemployment.
  — [Lengnick 2013](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)
- [E/ABM] Seppecher (2012, JAMEL) studies wage flexibility and instability with endogenous money; its abstract reports that more flexibility destabilises. — [HAL record](https://halshs.archives-ouvertes.fr/halshs-00727050) (full text was blocked).

### Inferences
- [M] None of the surveyed ABMs uses full CPI indexation as a baseline. K+S sets ψ2 = 0; Caiani builds steady inflation into the mean random step. In a credit-driven Stage 3 economy, wages without any price term would let real wages erode for as long as inflation persists. That is the issue raised here, and it is consistent with Caiani's "inflation overtakes wages" phase.
- [M] Calibrating ψ2 from evidence suggests about 0.5–0.7 within a year (sections 3 and 4). ψ3 in K+S multiplies the relative change in the unemployment rate, so it should be ≤ 0 and is not directly comparable to the Phillips-curve β on the gap.

### Gaps
- I did not retrieve the exact JAMEL wage rule: in Seppecher's papers, firms raise the wage offer when the vacancy rate is above target and lower it when it is below, with a flexibility parameter, and the unemployed lower their reservation wage with spell duration. This description is from memory, so verify it before relying on it.
- I did not retrieve the exact Eurace rule: firms raise the wage offer when vacancies go unfilled, and the base wage is indexed to productivity. This is unverified.
- I did not retrieve the exact Delli Gatti CATS / Gaffeo et al. (2008) rule: random wage increases when vacancies exist, plus a minimum wage revised periodically for inflation. The numbers are unverified.
- I did not retrieve the Dosi et al. (2010) alternative-regime ψ values.

## 6. Recommended rule for the model

### Takeaway
Scale the nominal wage range by an employer-specific index W_j. The wage drawn becomes W_j·U[10, 90], and the hiring threshold becomes W_j·50 (or the average of W across firms ×50).

Each employer resets W_j about once a year:
- staggered Taylor anniversaries, or Calvo with λ = 1/12 per month;
- lagged partial indexation θ ≈ 0.6 to inflation over the last 12 months;
- an unemployment term β ≈ 0.3 per pp of the gap, annual;
- a floor against nominal cuts.

Use aggregate unemployment in the default and local unemployment as an option.

### Cited Findings
- Reset frequency about annual (WDN 49–60%; BBG hazard peaking at 12 months, 21–27% per quarter) — [ECB WDN 2009](https://ECB.eu/home/pdf/wdn_finalreport_dec2009.pdf); [Boston Fed WP](https://www.bostonfed.org/publications/research-department-working-paper/2010/some-evidence-on-the-importance-of-sticky-wages.aspx)
- Partial and lagged pass-through, with a 1–2 year real-wage dip after the 2021–23 shock — [ECB EB 5/2025](https://www.ecb.europa.eu/press/economic-bulletin/focus/2025/html/ecb.ebbox202505_04~a71cdfe394.en.html); [Atlanta Fed](https://www.atlantafed.org/blogs/macroblog/2024/06/27/are-real-wages-catching-up)
- Unemployment slope −0.2 to −0.4 (annual, pp per pp) — [Bank of Canada SDP 2019-8](https://www.bankofcanada.ca/wp-content/uploads/2019/08/sdp2019-8.pdf)
- ABM precedents: monthly random steps of up to 1.9% triggered by vacancies (Lengnick); a quarterly asked-wage step with mean 0.75% gated on u ≤ 8% (Caiani) — [Lengnick](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf); [Caiani](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)

### Inferences (all [M], modelling choices)
Rule, evaluated monthly for each employer j. Only employers whose reset is due update W_j.

```
reset due if: (t - last_reset_j) >= L            # Taylor, L = 12 months, staggered start
         or:  rand() < 1/L                       # Calvo alternative
pi_j  = P_{t-1} / P_{last_reset_j} - 1           # inflation since last reset (lag = time since reset)
gap   = u_{t-1} - u_star                         # aggregate (default) or local-market unemployment
g     = theta * pi_j  -  beta * gap * (L/12)     # beta is annual, scaled to the contract length
g     = max(g, 0)        unless firm cannot pay  # downward nominal rigidity floor
W_j  <- W_j * (1 + g)
wage draw: W_j * U[10, 90];  hiring test: cash_j > W_j * 50
```

Default parameters and ranges:

| Parameter | Default | Range for sensitivity | Basis |
|---|---|---|---|
| L (contract length / mean lag) | 12 months | 3 (scala mobile), 6 (Brazil 1979, Luxembourg-like), 12 | [E] WDN, BBG |
| θ (indexation share at reset) | 0.6 | 0 (K+S ψ2 = 0), 1.0 (Belgium/Luxembourg full) | [M] fitted to the 2021–23 dip; BoC lagged-CPI coefficient is positive but unstable |
| β (unemployment response) | 0.3 pp per pp, annual | 0.2–0.4 (0.6 if u is rising) | [E] BoC panel |
| u* | the model's own long-run unemployment in a no-credit run | — | [M]; Caiani uses 8% |
| Floor | no nominal cuts, except when cash is insufficient | on/off | [E] IWFP DNWR |

Notes:
- **Price index for π:** use the spending-weighted average of local market prices, possibly smoothed over 3–4 months, as Belgium and Luxembourg do.
- **Long-run neutrality:** with θ < 1, real wages erode permanently under steady inflation, unlike the evidence of eventual catch-up. Two fixes are possible:
  - (a) add a catch-up term on the accumulated real-wage shortfall since a base date, with a weight of about 0.3–0.5 per reset;
  - (b) index to π^θ while also letting tight labour markets (u < u*) push wages up.
  Option (a) is simpler and fits the ECB finding that catching up with past inflation drove 2023–24 wages.
- **Local vs aggregate unemployment:** use aggregate unemployment by default. Wright's model has a single labour market with employer–employee matching, and the BoC evidence is national. A local-unemployment variant is defensible if each employer sees a distinct labour pool, but its parameter would be unsourced here.
- **Simpler alternative closer to the ABM literature:** a Lengnick-style rule, where W_j rises by U[0, 1.9%] when the firm wanted to hire but could not, and falls only after 24 months fully staffed. On its own this gives no direct price channel, so it is not recommended as the only mechanism once credit-driven inflation exists.

### Gaps
- θ = 0.6 and the catch-up weight are calibrated by inference, not taken directly from a published estimate. They should be checked by simulating a price-level shock in the model against the target trough (about 50–60% of the shock at about 12 months) and recovery (24–36 months).

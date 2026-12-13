# Flow, diffusion, continuum and graph-PDE models of economic and capital flows, tested against real data

Scope note: research done 2026-12-13. About 20 tool calls. I read the full text of Poledna et al. (2023), Wiese et al. (2024), Apfel et al. (2025) and the GGAE paper (2024). Other items rest on abstracts and search snippets, and each one is marked where that applies. "Fluid" here means a model where something conserved moves on a network or in space, driven by a potential or gradient and slowed by friction or distance. Gravity models, radiation models, dynamic input-output models and graph-ODE models are the closest families that have met real data. I found no paper that applies a literal Navier-Stokes or continuum-PDE "economic fluid" to macro or capital-flow data and scores it out of sample against baselines.

## Q1. Which flow-style models predict bilateral trade, capital or money flows, or regional output better than baselines, and by how much?

### Takeaway
The gravity equation is the flow model with the strongest real-data record. It reads as flow proportional to "mass" times a distance or friction decay, with fixed effects standing in for the potentials. In its 3-way PPML form (exporter-time, importer-time and pair fixed effects) it is very hard to beat out of sample: out-of-sample R² is about 0.91. ML ensembles cut its relative RMSE on individual flows by about a third but add almost nothing to R². GNN and "physics" variants claim gains only against weak gravity baselines (no fixed effects). For human mobility, the parameter-free radiation model beat gravity in its own 2012 paper. Later independent comparisons found a calibrated gravity law (exponential decay) does better overall.

### Cited Findings
**Gravity, trade, out of sample (the strongest evidence)**
- Apfel, Breinlich, Green, Novy, Santos Silva & Zylkin (2025, arXiv:2509.11271) used the Yotov (2025) UN-Comtrade panel of the 100 largest exporters, balanced 1994–2023 with 261,540 observations. All gravity variants were estimated by PPML (ppmlhdfe). Test pairs were held out by logistic selection, over 1,000 repetitions — [Apfel et al. 2025](https://arxiv.org/html/2509.11271v2)
- Out-of-sample results in the "endogenous selection" case, as relative RMSE and R² — [Apfel et al. 2025](https://arxiv.org/html/2509.11271v2):
  - Traditional gravity (GDPs and distance, no fixed effects): RRMSE 2.360, R² 0.718.
  - 2-way fixed effects: RRMSE 2.310, R² 0.781.
  - 1-way (pair fixed effects plus GDPs): RRMSE 1.840, R² 0.890.
  - 3-way fixed effects: RRMSE 1.559, R² 0.914, mean imputation estimate 0.993.
  - Ensemble ML with fixed effects ("E-FE"): RRMSE 1.026 (about 34% below 3-way), R² 0.913.
  - "3-way-ML" hybrid: RRMSE 1.114, R² 0.917, best on the policy-estimation criteria.
- In the exogenous-selection case the 3-way model had RRMSE 2.158 and R² 0.906. E-FE had RRMSE 1.460, about 32% lower. 3-way-ML had R² 0.908 — [Apfel et al. 2025](https://arxiv.org/html/2509.11271v2)
- The authors' conclusion: the 3-way model is hard to beat on average predictive performance, and its strength comes mainly from the bilateral (pair) fixed effects. The traditional and 2-way models can be beaten by ML. On individual flows, ensemble ML beats the 3-way model, but the gains are modest — [Apfel et al. 2025](https://arxiv.org/html/2509.11271v2)

**Graph neural networks on trade**
- The Gravity-informed Graph Auto-encoder (GGAE, 2024 arXiv:2408.01938) used CEPII Gravity data: 186 countries, 13,811 trade edges, node feature log GDP, edge feature log distance, random edge split of about 66/33, 10 runs. Average RMSE in log trade — [GGAE 2024](https://arxiv.org/html/2408.01938v1):
  - Gravity model: 5.137.
  - 1-layer GCN plus gravity decoder: 5.017.
  - 2-layer GCN plus gravity decoder: 4.602.
  - 2-layer GCN plus MLP decoder: 4.122, about 20% lower RMSE than gravity.
  - The gravity baseline has no fixed effects. There were no significance tests and only one dataset — [GGAE 2024](https://arxiv.org/html/2408.01938v1)
- A separate study tests GCN and GAT models on bilateral trade value. The snippets did not show results against a fixed-effects gravity baseline — [arXiv 2509.11271 search context / MDPI BDCC 8(6):65](https://mdpi.com/2504-2289/8/6/65) (abstract only)
- USITC (2018) ran a preliminary, non-graph neural-network analysis of trade with predictions outside the sample period — [USITC working paper](https://www.usitc.gov/publications/332/working_papers/050218_neural.html) (not read in full)

**Radiation vs gravity (mobility flows; the analogy for "flow of money between places")**
- Simini, González, Maritan & Barabási (2012, Nature 484:96–100) proposed the radiation model. It is parameter-free and its only input is the population distribution. On five mobility datasets it was reported as far more accurate than gravity, whose predictions were sometimes off by an order of magnitude. These are the authors' own claims — [Nature](https://www.nature.com/articles/nature10856); [arXiv](https://arxiv.org/abs/1111.0586)
- Masucci et al. (2013, Phys. Rev. E 88:022812) found that the original radiation model significantly underestimates commuting flows for large cities and added a finite-size normalisation. Gravity performed better overall, while radiation stayed competitive at large scales — [ADS](https://ui.adsabs.harvard.edu/abs/2013PhRvE..88b2812M) (abstract)
- Lenormand, Bassolas & Ramasco (2016, J. Transport Geography 51) tested commuting census data from six countries, with each law put under the same constraints. Gravity with exponential distance decay did best on flows, network structure and distance distribution. Radiation and power-law gravity did better only on long-distance flows, which are under 6% of commuters in France and under 5% in the US — [arXiv 1506.04889](https://arxiv.org/abs/1506.04889) (abstract and snippets)
- A 2019 study on US Census 2000 commuting found radiation "significantly worse" than a suitably chosen simple gravity model — [arXiv 1909.07194](https://arxiv.org/pdf/1909.07194v2) (snippet)

**Dynamic input-output and production-network propagation (flows of goods between sectors)**
- Pichler, Pangallo, del Rio-Chanona, Lafond & Farmer (JEDC 2022) built a dynamic input-output model with inventories as buffers and per-industry production functions from an IHS Markit analyst survey. The May 2020 working paper forecast a UK Q2-2020 GDP drop of about 21.5% vs Q4 2019. The ONS estimate was 22.1%. The evaluation is by the authors themselves. Results depend heavily on the production-function choice and on inventory levels — [INET Oxford](https://www.inet.ox.ac.uk/publications/forecasting-the-propagation-of-pandemic-shocks-with-a-dynamic-input-output-model); [arXiv 2102.09608](https://arxiv.org/pdf/2102.09608.pdf) (I did not get the full text; the industry-level error metrics are not extracted)

**Econophysics transport and random-walk money-flow models**
- A nonlinear flow/transport model on networks has a "diffusion phase" that fits interfirm trading-network data. Similar exponents appear for money flow in international trade when GDP is used as the node "charge" — [PMC5882644](https://pmc.ncbi.nlm.nih.gov/articles/PMC5882644) (snippet only; no out-of-sample metrics seen)
- A 2026 preprint models money as random walkers on a temporal network, calibrated to a closed digital-currency community. It reproduces inflow and outflow correlations, and it acknowledges major limits in calibration and validation against real economies — [arXiv 2602.20713](https://arxiv.org/html/2602.20713v1) (snippet)

### Inferences
- Read as a flow model, gravity has already won the "realistic flow" benchmark on trade. What makes it predictive is not the distance-decay "physics" but the fixed effects, which absorb unobserved potentials. Pair fixed effects alone take R² from 0.78 to 0.91.
- Claims that GNN or "physics-informed" trade models beat gravity are weak if the baseline has no fixed effects. Under Apfel et al.'s numbers, traditional gravity has RRMSE 2.36 against 1.56 for 3-way.
- Parameter-free flow laws such as radiation do not reliably beat a calibrated gravity law once the comparison is held to the same constraints.

### Gaps
- I found no study that applies a potential-driven fluid/PDE model to bilateral capital flows (FDI or portfolio) and reports out-of-sample metrics against gravity with fixed effects.
- I did not find out-of-sample metrics for radiation models applied to trade or financial flows.
- The industry-level error numbers for Pichler et al. (2022) were not retrieved; both full-text links were blocked.

## Q2. How are friction or conductance, potential and damping estimated from data?

### Takeaway
In gravity models, "potential" terms (multilateral resistance) are not estimated as structural potentials. They are soaked up by exporter-time and importer-time fixed effects, and the model is estimated by PPML on levels. "Friction" comes from coefficients on distance and policy variables, or from pair fixed effects. In data-driven ABMs and dynamic input-output models, almost all parameters come straight from accounting data (input-output coefficients, tax rates, sector counts). Only a small set of behavioural parameters is fitted, increasingly by simulation-based or approximate Bayesian inference.

### Cited Findings
- Apfel et al. (2025) estimate every gravity variant by PPML with high-dimensional fixed effects (ppmlhdfe). The 3-way model uses exporter-time, importer-time and bilateral fixed effects. Pair fixed effects carry most of the predictive power — [Apfel et al. 2025](https://arxiv.org/html/2509.11271v2)
- GGAE recasts the gravity equation as an edge-weight prediction problem in a GNN, so the "friction" (distance elasticity) becomes a learnable decoder parameter — [GGAE 2024](https://arxiv.org/html/2408.01938v1)
- Poledna et al. (2023) calibrate the Austrian ABM as follows — [Poledna et al. 2023, EER 151:104306](https://irihs.ihs.ac.at/id/eprint/6453/):
  - Parameters come directly from data (Eurostat national and sector accounts, input-output tables, census, business demography) or from national-accounting identities.
  - Production uses Leontief fixed coefficients calibrated directly to input-output tables.
  - Only the exogenous AR processes (imports, exports and similar) and the Taylor rule are estimated, over 1997Q1–2010Q4.
  - The model is recalibrated to each of 39 reference quarters, 2010Q1–2019Q3.
- Wiese et al. (2024) build on the Poledna model and calibrate it for 38 OECD countries using approximate Bayesian inference: neural posterior estimation (NPE) with a normalising flow, and neural ratio estimation (NRE). The targets are moments of aggregates over 1990Q1–2010Q1. Of the seven most influential parameters, five govern firms' production targets and two govern prices — [Wiese et al. 2024, arXiv 2409.18760](https://arxiv.org/abs/2409.18760v1)
- In Pichler et al. (2022), inventory levels come from ONS industry inventory data. Production-function rigidity (which inputs are "critical") comes from an IHS Markit analyst survey, not from fitting — [INET Oxford](https://www.inet.ox.ac.uk/publications/forecasting-the-propagation-of-pandemic-shocks-with-a-dynamic-input-output-model)
- The radiation model needs only population counts and has no fitted parameter — [Nature 2012](https://www.nature.com/articles/nature10856). The gravity laws in Lenormand et al. (2016) have one distance-decay parameter, calibrated per country — [arXiv 1506.04889](https://arxiv.org/abs/1506.04889)
- Adão, Arkolakis & Esposito (NBER w25544, 2019, rev. 2020/2021) estimate "bilateral reduced-form elasticities" from exogenous variation in shock exposure. These elasticities say how a shock in region j moves employment and wages in region i through spatial links, which makes them an empirical "conductance matrix". With these elasticities the China-shock employment losses come out much larger than structural spatial models predict (Caliendo et al. 2019; Galle et al. 2021) — [NBER](https://www.nber.org/papers/w25544) (abstract and snippets)

### Inferences
- From background knowledge, not fetched this session: exporter-time and importer-time fixed effects in structural gravity are the standard stand-in for Anderson & van Wincoop's (2003) multilateral resistance terms. A fluid model's node "potential" plays the same role, so the fair estimation step is to fit node potentials as free fixed effects and then check whether the extra dynamics (damping, conservation) add anything beyond them.
- A closed-economy fluid model that hand-sets conductance and damping would be "calibrated" in the weakest sense. The field's bar now is either direct measurement from accounting data or likelihood-free (simulation-based) Bayesian inference with held-out evaluation.

### Gaps
- I did not retrieve the Anderson & van Wincoop (2003) paper or the Head & Mayer handbook chapter, so the claims about multilateral resistance and fixed effects are not cited from a primary source in these notes.
- I found no papers that infer a "damping" or relaxation-time parameter for economic flows from data.

## Q3. Physics-informed ML, neural ODEs and graph ODEs on macro or financial flow data: results and limitations

### Takeaway
The evidence is thin and mostly preprints. The most direct test (2026) found that PINNs and universal differential equations (structural priors) did *worse* than ARIMA and plain neural ODEs on sparse annual macro data. Mis-specified physics acted as "misregularisation". Other PINN work in economics solves models (equilibrium PDEs) rather than forecasting data.

### Cited Findings
- "SciML in the Wild" (Anand, Joshi, Dandekar, Dandekar & Panat, arXiv 2607.09684, June 2026) compared ARIMA, LSTM, neural ODE, PINN and UDE on sparse annual macro series for 23 countries, with multiple temporal splits and 5 seeds — [arXiv 2607.09684](https://arxiv.org/abs/2607.09684):
  - No model was consistently good.
  - Less-constrained models (ARIMA, neural ODE) consistently beat PINN and UDE.
  - Structural priors often hurt when they did not match the data-generating process. Named failure modes: prior misalignment, regime shifts, structural breaks, and optimisation instability.
  - Numerical metrics were not visible on the abstract page.
- "Agent-based neural ODEs" (arXiv 2512.05764, Dec 2025) report out-of-sample gains over graph-learning baselines and over a GDP-dynamics model for the ten largest economies — [arXiv 2512.05764](https://arxiv.org/pdf/2512.05764v2) (snippet only; magnitudes not retrieved)
- Deep-MacroFin (arXiv 2408.10368) uses physics-informed networks to *solve* continuous-time equilibrium PDEs in macro-finance, benchmarked against numerical solvers. It is a solution method, not a forecast evaluated on data — [arXiv 2408.10368](https://arxiv.org/pdf/2408.10368)
- A JuliaCon 2026 talk proposes comparing PINNs and UDEs on India, Sri Lanka and Argentina with sparse annual data. It is a project description with no published results — [JuliaCon 2026](https://pretalx.com/juliacon-2026/talk/AHVQ3V/)

### Inferences
- A fluid prior on the economy is a structural prior. The 2026 diagnostic result suggests that unless its conservation and gradient structure matches how the data are generated, it may lower forecast accuracy compared with ARIMA. Any blog claim should test "fluid prior on vs off" against the same unconstrained learner.

### Gaps
- I found no graph-neural-ODE study on actual bilateral capital-flow or payment-system data (for example TARGET2 or Fedwire) with out-of-sample metrics against VAR or gravity baselines.
- Numerical results for arXiv 2607.09684 and 2512.05764 were not retrieved.

## Q4. Head-to-head comparisons of ABMs, equation-based models and statistical baselines; how ABMs are validated; ABM vs fluid model

### Takeaway
"Outperforms" for macro ABMs has meant one of two things in practice: RMSE comparable to AR(1)/VAR/DSGE with mostly no statistically significant difference (Poledna 2023), or large median-RMSE gains over AR(1) in a 38-country preprint (Wiese 2024). In that same preprint, the original Poledna model was *worse* than AR(1) on GDP at every horizon. Equation-based applied GE models have a poor ex-post record (NAFTA). I found no head-to-head comparison of a fluid or flow model with an ABM on the same data.

### Cited Findings
**Poledna, Miess, Hommes & Rabitsch (2023, European Economic Review 151:104306), Austria** — all items from the [full text (CC-BY)](https://irihs.ihs.ac.at/id/eprint/6453/):
- Forecast window and method:
  - Forecast period 2010Q2–2019Q4, horizons of 1, 2, 4, 8 and 12 quarters.
  - The ABM is recalibrated to 39 reference quarters, and each forecast averages 500 Monte Carlo runs.
  - VAR, VECM, AR and DSGE are re-estimated each quarter from 1997Q1.
  - Final-revised data, not real-time vintages, a limitation the authors acknowledge.
- Table 3: VAR(1) RMSE for Austrian GDP (log level) was 0.45 at 1q, 1.78 at 4q and 5.83 at 12q.
- ABM change relative to VAR(1), Diebold-Mariano p-value in brackets:

  | Variable | 1q | 2q | 4q | 8q | 12q |
  |---|---|---|---|---|---|
  | GDP | −13% (0.36) | +4.3% (0.82) | +25.6% (0.40) | +46% (0.39) | +49.2% (0.50) |
  | Inflation | +9.8% | +7.0% (0.02) | about 0% | about 0% | about 0% |
  | Exports | +10% | +28.8% (0.04) | +47.4% (0.06) | +60.5% | +62.2% |
  | Euribor | +25.6% | +17.7% | +37.7% (0.00) | +62.5% (0.02) | +64.2% (0.01) |

- The VECM showed similar or larger GDP gains over VAR(1) (+56.6% at 4q, +64.6% at 12q).
- The authors' summary: ABM and VECM forecasts are "not significantly different" in accuracy from VAR(1). RMSEs are lower but not significantly so, for example GDP at long horizons.
- Against the DSGE and AR(1) (Table 4), the forecasts of the ABM, DSGE and AR(1) are "not significantly different" for almost all variables. The only exceptions are DSGE inflation and Euribor. The authors note "AR models are hard benchmarks" and that overparameterised VARs do poorly out of sample.
- Conditional forecasts (given exogenous paths for exports, imports and government consumption, Tables 5–6): every model improves sharply. ABM, VARX, VECMX and ARX perform about the same. The conditional DSGE gets worse for consumption and investment.
- Sector level (Table 7): against VAR(1), the ABM wins in some sectors and loses in others, mostly significantly. It does worse in sectors driven by exogenous policy: agriculture, real estate (imputed rents), and head offices.
- The authors state the aim was not to show the ABM forecasts *better* than AR or DSGE, only that it can compete.

**Wiese, Kaszowska-Mojsa, Dyer, Moran, Pangallo, Lafond, Muellbauer, Calinescu & Farmer (2024, arXiv 2409.18760 / INET WP 2024-06), 38 OECD countries** — all items from the [full text](https://arxiv.org/abs/2409.18760v1):
- The model adds housing, synthetic households and a richer credit market to the Poledna model, and is calibrated by NPE/NRE on 1990Q1–2010Q1 moments.
- Forecasts start from 20 points between 2013Q1 and 2017Q4, with horizons of 1 quarter to 3 years. The metric is median RMSE over 1,000 Monte Carlo trajectories, then the median across countries and start dates. The baseline is an AR(1) iterated on log first differences.
- Table 5: the AR(1) median RMSE for GDP was 0.007 at 1q and 0.011 at 3 years.
- Improvement over AR(1), shown as (RMSE_AR1 − RMSE_ABM)/RMSE_AR1, so a negative number means worse than AR(1):

  | Model | Variable | 1q | 2y | 3y |
  |---|---|---|---|---|
  | Original IIASA/Poledna model | GDP | −3% | −12% | −10% |
  | Original IIASA/Poledna model | Household consumption | −12% | −19% | −22% |
  | Original IIASA/Poledna model | Inflation | about 0% (−2% to +4%) | | |
  | Original IIASA/Poledna model | Investment | +30% | +31% | +31% |
  | New model (NPE) | GDP | +41% | +63% | +62% |
  | New model (NPE) | Inflation | +44% | +59% | +63% |
  | New model (NRE) | GDP | +49% | +50% | +50% |

  The new model also improves on household consumption, government consumption and investment by about 35–75%.
- The new model beats the IIASA model on all aggregates at every start date in 33 of 38 countries. About 65% of the estimated Bayes factors favour it over the IIASA model.
- For Austria 2015Q1–2018Q1, "all models fail to predict investment well".

**Dynamic input-output vs reality (COVID)**
- Pichler et al. (2022) forecast a UK Q2-2020 GDP drop of 21.5% against the ONS figure of 22.1%. Getting the aggregate right depended on trading off shock severity against production-function rigidity — [INET Oxford](https://www.inet.ox.ac.uk/publications/forecasting-the-propagation-of-pandemic-shocks-with-a-dynamic-input-output-model); [Oxford Martin](https://www.oxfordmartin.ox.ac.uk/publications/forecasting-the-propagation-of-pandemic-shocks-with-a-dynamic-input-output-model)
- Wiese et al. cite Poledna (2023), Hommes et al. (2022; the CANVAS Canadian ABM) and Pichler et al. (2022) as cases where data-driven models "performed as well or better than" standard models — [Wiese et al. 2024](https://arxiv.org/abs/2409.18760v1)

**Equation-based GE models, ex post**
- Kehoe (2005; Minneapolis Fed Staff Report 320, 2003) checked the three most prominent multisector applied GE models of NAFTA after the fact. They "drastically underestimated" NAFTA's impact on North American trade and missed most of the relative sectoral effects. Kehoe argues ex-post evaluation is essential for credibility — [Minneapolis Fed](https://www.minneapolisfed.org/research/staff-reports/an-evaluation-of-the-performance-ofapplied-general-equilibrium-models-of-the-impact-of-nafta); [Cambridge UP chapter](https://www.cambridge.org/core/books/frontiers-in-applied-general-equilibrium-modeling/an-evaluation-of-the-performance-of-applied-general-equilibrium-models-on-the-impact-of-nafta/FD122DE57D48F01D51F016A06FFC6B0A)

**How ABMs are validated**
- Fagiolo, Guerini, Lamperti, Moneta & Roventini (2019, in *Computer Simulation Validation*, Springer, pp. 763–787; LEM WP 2017/23) group ABM validation along three lines: comparing artificial with real data (for example reproducing stylised facts), calibrating or estimating parameters, and exploring parameter space. They call for more hypothesis testing focused on stationarity and ergodicity — [LEM WP](https://www.lem.santannapisa.it/WPLem/2017-23.html); [IRIS](https://iris.santannapisa.it/handle/11382/517745) (abstract)
- Wiese et al. report that most macro ABMs (for example Dosi et al. 2010/2015, the K+S family) are validated by reproducing stylised facts such as cross-correlations and firm-size distributions. Only the IIASA model and theirs initialise agents from data and do out-of-sample forecasting — [Wiese et al. 2024](https://arxiv.org/abs/2409.18760v1)

### Inferences
- "Outperforms" covers very different claims. Poledna (2023) means comparable RMSE with no significant difference. Wiese (2024) means a large median-RMSE improvement in a preprint, where the authors' own model is the one tuned and the earlier ABM loses to AR(1) on GDP. The comparison table in a blog post should state which kind of claim is being made.
- AR(1) on log growth rates is the baseline every serious macro-forecast comparison uses. It is hard to beat and is the minimum bar.
- The way ABMs are usually validated (reproducing stylised facts) is weaker than out-of-sample forecasting. A closed-economy fluid simulation that reproduces stylised facts would sit at that weaker tier.

### Gaps
- I found no published head-to-head comparison between a fluid or flow-on-network model and an ABM on the same real data.
- I did not obtain the Hommes et al. (2022) CANVAS numbers.
- The Wiese et al. improvements are large. I did not verify whether exogenous variables are fed in at realised values during its forecasts, which would inflate the gains over a univariate AR(1). This should be checked before quoting the numbers as headline figures.

## Q5. What would a new flow or fluid model need to beat to claim it is realistic or better?

### Takeaway
There are three bars, one per output type:
- **Bilateral flows:** PPML gravity with exporter-time, importer-time and pair fixed effects. Out-of-sample R² is about 0.91, and an ML ensemble cuts RRMSE by about a third.
- **Macro aggregates:** an iterated AR(1) on log growth, plus VAR/DSGE, with Diebold-Mariano tests across horizons of 1–12 quarters.
- **Shock propagation:** the dynamic input-output model, which got the UK Q2-2020 GDP drop within about 0.6 percentage points.

A model that does not take on any of these can claim only to reproduce stylised facts.

### Cited Findings
- For bilateral trade:
  - Fixed-effects gravity (3-way PPML) is the benchmark that is "difficult to beat", while gravity without fixed effects is easily beaten — [Apfel et al. 2025](https://arxiv.org/html/2509.11271v2)
  - A GNN that beats only gravity without fixed effects (RMSE 5.14 → 4.12) does not clear the higher bar — [GGAE 2024](https://arxiv.org/html/2408.01938v1)
- For macro forecasting:
  - The accepted protocol: recursive re-estimation, multiple horizons, RMSE against AR(1)/VAR/DSGE, (modified) Diebold-Mariano tests, ideally real-time data — [Poledna et al. 2023](https://irihs.ihs.ac.at/id/eprint/6453/)
  - Wider protocol: many countries and start dates, Monte Carlo medians, and Bayes factors — [Wiese et al. 2024](https://arxiv.org/abs/2409.18760v1)
- For flow laws on spatial networks: compare against an exponential-decay gravity law under the same constraints, since unconstrained comparisons flatter new laws — [Lenormand et al. 2016](https://arxiv.org/abs/1506.04889)
- For structural or physics priors: show the prior beats an unconstrained learner (ARIMA, neural ODE) on the same splits. Priors often hurt — [SciML in the Wild 2026](https://arxiv.org/abs/2607.09684)
- For policy counterfactuals: ex-post checks matter, and equation-based GE models failed the NAFTA test — [Minneapolis Fed SR 320](https://www.minneapolisfed.org/research/staff-reports/an-evaluation-of-the-performance-ofapplied-general-equilibrium-models-of-the-impact-of-nafta)

### Inferences
- For a fluid-economy experiment written up for a blog, the honest, achievable tests are:
  - Fit node potentials and edge conductances to a real flow matrix, for example the CEPII/BACI trade panel or the Yotov (2025) dataset.
  - Predict held-out pairs or years.
  - Report RRMSE and R² against 3-way PPML gravity and a random-walk or last-value baseline.
  - For aggregates, compare against an iterated AR(1) with Diebold-Mariano tests.
  - Calling the model "realistic" without at least the AR(1) or gravity-with-fixed-effects comparison would not meet the standard in this literature.
- If the fluid model's node potentials are free parameters, it is close to a 2-way fixed-effects gravity model, which has out-of-sample R² of about 0.78 in Apfel et al. That is the natural first rung. Beating 3-way (R² about 0.91) would need something that does the job of pair fixed effects.

### Gaps
- I found no published standard benchmark dataset or leaderboard for capital-flow (rather than trade) network forecasting.
- Random-walk (no-change) baselines for bilateral trade flows were not reported in the sources retrieved.

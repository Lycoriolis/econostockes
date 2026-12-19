# Equation discovery, symbolic regression, physics-informed ML and structure-preserving learning on real economic and financial data (2019–2026)

Scope note: about 26 searches and fetches were run, on 2026-12-13. Some full texts could not be read: the SSRN and ScienceDirect pages returned HTTP 403. Findings that rest only on abstracts or search snippets are marked "(abstract/snippet only)". "Preprint" means arXiv or SSRN with no journal version found. Overall, real-data studies are few, small and mostly preprints. Most "equation discovery in economics" work is a demonstration on simulated data, with one short real series at the end.

## Q1. SINDy or symbolic regression on macro dynamics, financial markets or flow-of-funds data

### Takeaway
A handful of studies apply SINDy to real macro series. All of them use tiny samples (about 70–300 quarterly points) and low-dimensional systems: investment–interest rate, Goodwin employment–wage share, and IS–Phillips–Taylor. The results are fragile. Standard SINDy fits spurious quadratic terms that diverge in finite time on raw data. On US data, the Goodwin interaction term is not recovered. Validation is mostly in-sample free simulation, not out-of-sample forecasting against VAR or AR baselines. In finance, symbolic regression has produced one credible real-data result: a compact implied-volatility smile formula on SPX, 2005–2023, which beat SVI in-sample. No SINDy or SR study on flow-of-funds or sectoral balance-sheet data was found.

### Cited Findings

**Macro: investment–interest rate system (Li, Li & Lin, Physica A 675, 2025, peer-reviewed)**
- Applies SINDy to economic systems. SINDy "successfully reconstructs system dynamics under ideal conditions" but degrades with noisy or limited data. The SINDy-SR3 and ensemble (E-SINDy) variants improve accuracy, and Kalman and Savitzky–Golay filters improve robustness. The method is then applied to an investment–interest-rate system fitted to real data (abstract/snippet only). — [IDEAS/RePEc listing](https://ideas.repec.org/a/eee/phsmap/v675y2025ics0378437125005138.html); [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0378437125005138)
- Reproduction details, from Amaral, Grapiglia & Oishi (arXiv 2606.28584v2, Nov 2026, preprint):
  - Data: US FRED quarterly series, 1990Q1–2008Q1, 73 samples. The two state variables are gross private domestic investment YoY growth and the 3-month T-bill rate, both standardized.
  - Preprocessing in the reference study: three z-score outliers (from the 1991 and 2001 recessions) removed, Savitzky–Golay smoothing applied, then E-SINDy fitted.
  - Mechanism found: interest rates pull investment growth down, and investment growth pushes rates up. This gives a weakly damped endogenous cycle, described as "Lotka–Volterra-type feedback".
  - Source: [arXiv 2606.28584](https://arxiv.org/html/2606.28584v2)
- Robust SINDy (ILTS-SINDy) results, same paper:
  - Clean-data model: ẋ = −0.220 − 0.637y; ẏ = −0.573 + 0.939x + 0.221x² + 0.102xy + 0.168y².
  - Raw-data model: ẋ = 0.220 − 0.694y − 0.142x² + 0.254xy; ẏ = −0.118 + 0.650x.
  - The raw-data model recovers the reference cycle period, 9.68 vs 9.73 years. The clean-data ILTS model has a period of 7.4 years.
  - On raw data, standard SINDy and E-SINDy fit spurious quadratic terms and blow up in finite time (around years 13 and 11). ILTS-SINDy stays bounded.
  - Validation is an 18-year free simulation scored on all 73 in-sample points. Clean data: RMSE 1.116 vs 1.327 for the reference. Raw data: RMSE 1.730 vs 1.339, which the authors say is not like-for-like.
  - There is no out-of-sample test. Structure and cycle period change with preprocessing. The reference study says its goal is "not to perform precise forecasting but to uncover interpretable dynamical structures".
  - Source: [arXiv 2606.28584](https://arxiv.org/html/2606.28584v2)

**Macro: Goodwin growth cycle (Khundadze, SSRN 6491442, preprint, about 2026)**
- Compares direct SINDy with a hybrid UDE (universal differential equation) on the Goodwin predator–prey model of labour vs capital.
- Synthetic data: both methods recover the predator–prey structure.
- Real data (US quarterly, 1948–2025; employment, capacity utilisation and labour share): neither method recovers the key interaction term, and direct SINDy returns dense polynomial models (abstract/snippet only; SSRN returned 403).
- Source: [SSRN 6491442](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6491442)
- Background on why this is hard:
  - Earlier econometric tests of Goodwin found qualitative fit only. Results depend on filtering: Flaschel (2009) found clearer closed cycles after HP filtering of US data than in the raw data. Results are also sensitive to structural breaks.
  - McIsaac (AFD WP, 2017) used US data from 1948Q1 to 2017Q2 with a stochastic-differential simulated-ML method. He found likely breaks in the early 1980s and late 1990s, and Goodwin forecasts "overwhelmingly superior" to a VAR. This is pre-2019 and not ML.
  - Harvie (2000) used 10 OECD countries, 1959–1994, and compared the estimated equilibria with sample means.
  - Sources: [McIsaac AFD WP](https://www.afd.fr/en/resources/testing-goodwin-stochastic-differential-approach-united-states-1948-2017); [MPRA 30444 survey](https://mpra.ub.uni-muenchen.de/30444/1/MPRA_paper_30444.pdf)

**Macro: other (detail unverified)**
- A Computational Economics paper (Springer, 2025) combines transfer entropy, SINDy with control (SINDYc) and phase-plane stability analysis to build a nonlinear macro model. The data and validation were not retrieved. — [Springer s10614-025-11012-0](https://link.springer.com/article/10.1007/s10614-025-11012-0)
- A GitHub project ("piml") applies SINDy to the output gap, inflation and policy rate (IS–Phillips–Taylor). It includes synthetic recovery and noise tests and compares against VAR and persistence forecasts on FRED data. This is a code repository, not peer-reviewed, and no numbers were retrieved. — [GitHub haris-habib/piml](https://github.com/haris-habib/piml)

**Finance: implied volatility (Keller-Ressel & Nikulski, arXiv 2603.21892, Mar 2026, preprint)**
- Data:
  - D1: SPX implied volatility from IVolatility.com, 3 Jan 2005 to 6 Dec 2023. 4,728 days and 61,428 slices, k-means-clustered to 10 or 30 prototype slices.
  - D2: 34 curated slices.
- Method: PySR (symbolic regression) on total implied variance w(k).
- Leading formula: f4 = p4(tanh(p1x)+p2)(p3+x)+p5, complexity 14. Log-loss −4.308, against −3.763 for SVI (complexity 18).
- With a tail-bound penalty, SR rediscovered SVI exactly on SVI-generated slices. Without the penalty, polynomial-like forms dominated.
- Validation: only a 60/40 split with "virtually no loss difference". There is no out-of-time test, and butterfly and calendar no-arbitrage conditions for f4 are left open.
- Source: [arXiv 2603.21892](https://arxiv.org/html/2603.21892)

**Finance: stock and option BSDE via stochastic SINDy (Feng, Lin, Matlia & Serdarevic, arXiv 2511.08606, Nov 2025, workshop preprint)**
- Recovers a BSDE (backward stochastic differential equation) under the risk-neutral measure from one stock path and one option path.
- Real data: AAPL at 1-second frequency, 14 Nov 2024 to 18 Jul 2025. One European call with K = 170, N ≈ 3.9M points, 80/20 train/test split.
- Results are shown in figures only. There are no error metrics and no baselines.
- The only discovered equation reported is on synthetic Black–Scholes data: dY = −[1.018u_t + 0.106Su_s + 0.016S²u_ss]dt + 0.2Su_s dB. The true coefficients are about 0.1 and 0.02; this comparison is my own, not the paper's.
- Source: [arXiv 2511.08606](https://arxiv.org/html/2511.08606v1)

**Order book and volatility**
- No SINDy or symbolic-regression study of limit-order-book dynamics was found. LOB–volatility work remains classical regression or agent-based modelling. — [Lancaster FoFI 2022 paper](http://wp.lancs.ac.uk/fofi2022/files/2022/08/FoFI-2022-109-Manh-Pham.pdf); [Naes & Skjeltorp](https://www.researchgate.net/publication/222690018_Order_Book_Characteristics_and_the_Volume-Volatility_Relation_Empirical_Evidence_from_a_Limit_Order_Market)

### Inferences
- Real-data macro SINDy work has a common pattern: two state variables, about 70–300 quarterly points, a degree-2 polynomial library, and heavy preprocessing (outlier removal, smoothing, HP filtering). Preprocessing choices change the discovered structure and the cycle period (9.7 vs 7.4 years in the same dataset). Any "discovered law" should therefore be treated as conditional on the preprocessing.
- The recurring failure modes are:
  - finite-time blow-up from spurious quadratic terms
  - dense, non-sparse polynomial fits on raw data
  - non-recovery of the theory-motivated interaction term (Goodwin)
- These failures argue for strong library restriction, ensembles or robust losses, and mandatory long-horizon free-simulation stability checks.
- Almost no study does out-of-time forecasting against an AR or VAR baseline. The clearest positive SR result (SPX implied volatility) is cross-sectional curve fitting on abundant data, not dynamics discovery.

### Gaps
- No SINDy or SR study on flow-of-funds, sectoral financial balances, money or credit aggregates was found.
- Coefficients and validation for the Physica A investment–interest rate paper and the Khundadze Goodwin paper could not be read (403); only abstracts and snippets were available.
- No peer-reviewed study was found applying SR to inflation, the Phillips curve or money demand on real data.

## Q2. PINNs, neural ODEs/UDEs on macro data; LLM-based symbolic regression on economic data

### Takeaway
"SciML in the Wild" (arXiv 2607.09684, June 2026) is confirmed. On annual World Bank and IMF data for 23 countries, ARIMA and neural ODEs beat PINNs and UDEs, but almost every model had negative R². Removing the PINN physics penalty, or the UDE neural correction (18 of 23 countries), improved results. The "priors" were ad hoc heuristics, not Solow, Goodwin or DSGE models. The only other real-macro neural-ODE study found, a GLV-style model of the 10 largest economies, reports no error metrics and no baselines. No study applying LLM-guided symbolic regression to economic data was found.

### Cited Findings

**"SciML in the Wild: A Diagnostic Study of When Structural Priors Help and When They Hurt" (Anand, Joshi, R. Dandekar, R. Dandekar & Panat; Vizuara AI Labs; arXiv 2607.09684v1, 15 June 2026, preprint)** — [arXiv HTML](https://arxiv.org/html/2607.09684v1); [PDF](https://arxiv.org/pdf/2607.09684)
- Data:
  - World Bank and IMF, annual, 23 countries.
  - N = 35 (1990–2024) or N = 65 (1960–2024) observations per country.
  - 5-dimensional state: nominal GDP, real GDP growth, inflation, government debt/GDP, and external debt.
  - MinMax-scaled on the training portion.
- Models:
  - ARIMA(1,1,1), one-step-ahead rolling forecasts.
  - LSTM.
  - Neural ODE: 2-layer MLP, RK4 solver, multiple shooting.
  - PINN: data loss plus four heuristic finite-difference residuals (debt–growth interaction, growth mean-reversion, inflation–debt coupling, GDP smoothness).
  - UDE: known term plus a small neural residual.
  - The priors are explicitly heuristic, not DSGE, RBC, Solow or Goodwin models.
- Protocol: 70/15/15 split, plus 65/15/20 and 80/10/10. Five random seeds. Metric is R² averaged over features.
- Results:
  - Most R² values are negative.
  - ARIMA ranks first in 24 of 25 countries; NODE ranks first in India. Note the country-count inconsistency: 23 in the main text, 25 in the appendix figures.
  - Positive R² cases: ARIMA in Turkey (0.231) and Argentina (0.174); NODE in India (0.052) and Nigeria (0.033).
  - Extreme failures: Peru UDE R² = −11,638; Brazil NODE R² = −943.
  - Ablations: removing the PINN physics penalty improves most countries. Removing the UDE neural correction improves 18 of 23.
  - Optimisation instability: UDE 134.2, LSTM 35.4, NODE 23.1, PINN 17.6. This contradicts the text's claim that PINN has the highest variance.
- Authors' conclusion: misaligned heuristic priors act as "misregularizers". They name four failure modes: prior misalignment, regime shifts, structural breaks and optimisation instability. They also acknowledge that one-step ARIMA has a structural advantage over multi-step neural rollouts.
- A related JuliaCon 2026 talk covers "Cross-Country Macroeconomic Forecasting Using PINNs and UDEs in Julia". — [pretalx JuliaCon 2026](https://pretalx.com/juliacon-2026/talk/AHVQ3V/)

**ABM-informed neural networks (Antulov-Fantulin, ETH/Aisot, arXiv 2512.05764v2, Dec 2025, preprint)** — [arXiv](https://arxiv.org/html/2512.05764v2)
- Data: World Bank and FRED, 10 largest economies. Seven indicators: GDP, unemployment, lending rate, government debt, working-age share, CPI and current account, plus the oil price. Gaps are Kalman-filled. Training cutoff is around 1995–2021 (the paper is internally inconsistent), with evaluation through 2024.
- Model: a neural ODE with a shared generalized Lotka–Volterra GDP interaction matrix A. A power exponent β converges to about 0.2–0.4, and FiLM country adapters are used.
- Findings:
  - The learned A is asymmetric: China gains more from US GDP than the reverse, and the US–Japan relationship is "mutualistic".
  - There are no quantitative error metrics and no baselines for the macro case.
  - The author cautions that the GLV is simplified and that real economies adapt.

**LLM-based symbolic regression**
- Recent LLM-SR methods are benchmarked on physics, biology, materials and battery data, not economics. Examples: LLM-SR (ICLR 2025), IGSR (ICML 2026) and LLM-PySR search control.
- No paper applying them to macroeconomic or financial time series was found.
- Sources: [LLM-SR arXiv 2404.18400](https://arxiv.org/pdf/2404.18400); [IGSR arXiv 2605.29184](https://arxiv.org/abs/2605.29184); [LLM-guided SR control arXiv 2607.04156](https://arxiv.org/abs/2607.04156)

### Inferences
- The SciML-in-the-Wild result is strong evidence against bolting hand-made "physics" penalties onto 35–65 annual points. It is weak evidence against theory-derived structure, because no real economic ODE was tested.
- The near-universal negative R² means the comparison is among bad forecasters. Before claiming that structure helps, a fluid-economics test should include naive (random-walk or mean) and AR/VAR baselines evaluated on the same multi-step horizon.
- Cross-country pooling with shared dynamics plus per-country adapters (the ABM-NN design) is the main small-sample device used. Its out-of-sample value is undocumented.

### Gaps
- The exact UDE "known term" in SciML in the Wild is not specified in the text, and RMSE values are not given numerically.
- No PINN or UDE study with a theory-derived macro model (Solow, Goodwin, Keen, stock–flow consistent) on real data, with out-of-sample metrics, was found.
- No peer-reviewed economics application of LLM-guided symbolic regression was found as of Dec 2026.

## Q3. Hamiltonian, Lagrangian, port-Hamiltonian or Onsager learning on economic or financial time series: conservative vs dissipative dynamics

### Takeaway
No study was found that learns a Hamiltonian, Lagrangian, port-Hamiltonian or Onsager/gradient-flow structure from real macro or financial data and tests conservative against dissipative dynamics. The only HNN-for-stocks paper (a 2022 conference paper) imposes energy conservation by assumption. Indirect evidence points to damped or dissipative oscillation, not conservative orbits:
- SINDy on US investment–rates finds a weakly damped cycle.
- Goodwin's conservative centre is not recovered on US data.
- Goodwin cycles look closed only after HP filtering.

"Thermal macroeconomics" has measured temperature and entropy analogues only in simulated economies.

### Cited Findings
- "Energy-Preserving Hamiltonian Neural Networks for Stock Price Forecasting" (CS2022 conference) constrains H(S(t)) to be constant, interpreted as conserved invested capital. It claims to beat ARIMA and neural benchmarks on real stocks, but the snippet gives no figures. Conservation is imposed, not tested. — [CS2022 PDF](https://cs2022.sciencesconf.org/391478/CS2022_gtzag.pdf)
- Searches for port-Hamiltonian, Lagrangian-NN and Onsager learning applied to macro or economic data returned only physical-system papers. — [Structure- and stability-preserving pH learning, arXiv 2604.13297](https://arxiv.org/pdf/2604.13297); [Controlled oscillation pHNN, arXiv 2602.15704](https://arxiv.org/html/2602.15704v1)
- Indirect evidence on conservative vs dissipative behaviour:
  - The investment–interest-rate model identified by SINDy is a "weakly damped endogenous business cycle". — [arXiv 2606.28584](https://arxiv.org/html/2606.28584v2)
  - The Goodwin (conservative Lotka–Volterra) interaction term is not recovered from US 1948–2025 data. — [SSRN 6491442](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6491442)
  - Closed Goodwin cycles appear more clearly after HP filtering than in raw US data (Flaschel 2009, as surveyed). — [MPRA 30444](https://mpra.ub.uni-muenchen.de/30444/1/MPRA_paper_30444.pdf)
- Thermal macroeconomics (arXiv 2412.00886, preprint) argues that macro behaviour is governed by an entropy function. Its authors say the entropy function cannot in general be calculated from micro-foundations, though it "may be possible to measure it".
  - Follow-ups measure "economic temperature" and entropy in simulated exchange economies only: arXiv 2410.20497 and 2603.10155.
  - Source: [Thermal Macroeconomics](https://arxiv.org/pdf/2412.00886); [arXiv 2603.10155](https://arxiv.org/html/2603.10155v1); [arXiv 2410.20497](https://export.arxiv.org/pdf/2410.20497)
- Critiques of physics mapping in economics:
  - Gallegati et al. (2006) warn of "a readiness to believe there may be universal empirical regularities in economics not really there".
  - Rosser (2021) separates ontological from metaphorical entropy in economics.
  - Rashkovskiy notes that economic thermodynamics was not substantiated phenomenologically, as it was in physics.
  - Sources: [Rosser, Entropy (PMC8534577)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8534577/); [Rashkovskiy arXiv 2010.10260](https://pdf.arxiv.org/pdf/2010.10260)

### Inferences
- What went wrong in physics-mapping attempts so far:
  - Conservation was assumed rather than tested (HNN stocks).
  - Physical quantities were defined and validated only inside simulations (thermal macro).
  - Conservative-centre models (Goodwin) fail to emerge from raw data, and become visible only after filtering removes trend and dissipation.
- For a fluid-economy hypothesis, a structure-preserving test could fit a dissipative port-Hamiltonian or GENERIC-style model alongside unconstrained and purely gradient-flow models on the same data. It would then compare out-of-sample error and the size of the learned dissipation. This is an inference; no published example was found.

### Gaps
- No real-data test of Onsager reciprocity or gradient-flow vs inertial (second-order) dynamics in economic time series was found.
- The HNN-stock paper's numbers, data and authors' affiliation could not be verified beyond the snippet.

## Q4. Data-driven discovery of dimensionless numbers or scaling laws in economics

### Takeaway
The most developed real-data case of dimensional analysis in economics is market microstructure invariance (Kyle & Obizhaeva). The Buckingham-Pi logic plus leverage neutrality and invariance predicts liquidity ∝ (dollar volume / return variance)^(1/3), with testable exponents of 1/3 and 2/3. Empirical tests on US stocks give support, but NASDAQ intraday tests find the invariance "fails to be a universal law". No machine-learning discovery of dimensionless groups (for example, BuckiNet- or PySR-style Pi discovery) on economic data was found.

### Cited Findings
- Kyle and Obizhaeva combine dimensional analysis, leverage neutrality and microstructure invariance. Their framework yields market impact G = (1/L) f(Z) and liquidity proportional to the cube root of dollar volume over return variance. The square-root impact law is a special case (Pohl, Ristig, Schachermayer & Tangpi). — [arXiv 1702.05434](https://www.arxiv.org/pdf/1702.05434); [NES WP234](https://www.nes.ru/files/Preprints-resh/WP234.pdf)
- NASDAQ test (Pohl et al.): the intraday trading invariance principle "provides an appropriate fit to empirical data, but fails to be a 'universal law'". — [Schachermayer preprint](https://www.mat.univie.ac.at/~schachermayer/preprnts/prpr0171.pdf)
- Kyle, Obizhaeva & Tuzun, "Microstructure invariance in U.S. stock market trades", Journal of Financial Markets 2020, is the main US empirical test. Details were not retrieved. — [AEA 2018 conference listing](https://aeaweb.org/conference/2018/preliminary/paper/7G3aNhk3)

### Inferences
- Economic units are mainly time, currency and asset quantity, so Pi analysis yields few groups. Extra economic assumptions (leverage neutrality) are needed to pin down functional forms. This is a structural limit on purely data-driven Pi discovery in economics.

### Gaps
- No ML-based Pi-group discovery on economic data was found.
- Firm and city scaling-law literature (Bettencourt et al. and others) was not searched in depth within the tool budget, so there are no data-driven-discovery citations for it here.

## Q5. Small-sample strategies: pooling, weak forms, Bayesian priors, simulation-based inference with ABMs

### Takeaway
The small-sample devices found in real-data studies are:
- cross-country pooling with shared dynamics and country adapters (ABM-NN)
- ensembles, robust trimming and smoothing filters for SINDy (E-SINDy, ILTS, Savitzky–Golay, Kalman)
- k-means prototype compression (implied-volatility SR)
- neural simulation-based inference that uses ABMs as data generators (Dyer, Cannon, Farmer & Schmon, JEDC 2024; macro ABM forecasting, arXiv 2409.18760)

No weak-form SINDy application to economic data was found.

### Cited Findings
- Dyer, Cannon, Farmer & Schmon, "Black-box Bayesian inference for economic agent-based models", JEDC 161 (2024) 104827. Neural posterior estimation (NPE) and neural ratio estimation (NRE) give "state of the art parameter inference for economic simulation models" on multivariate time series. — [arXiv 2202.00625](https://arxiv.org/pdf/2202.00625)
- "Forecasting Macroeconomic Dynamics using a Calibrated Data-Driven Agent-based Model" (arXiv 2409.18760, 2024) calibrates the ABM with NPE and NRE to get a posterior over parameters from observed data. Dataset details were not retrieved. — [arXiv 2409.18760](https://arxiv.org/pdf/2409.18760)
- Labour-market ABM with SBI4ABM (Lopes Alves, arXiv 2602.15572, 2026): NN-based posteriors recover the true parameters, and amortisation removes the need for extra simulations. — [arXiv 2602.15572](https://arxiv.org/html/2602.15572v1)
- Neural density estimators with embedding networks have been used to calibrate market simulators (Stillman et al., Simudyne). — [arXiv 2311.11913](https://arxiv.org/pdf/2311.11913v2.pdf)
- Pooling: the ABM-NN design shares parameters across 10 economies with FiLM adapters because "data are scarce". — [arXiv 2512.05764](https://arxiv.org/html/2512.05764v2)
- SINDy regularisation for noisy macro data: SR3, E-SINDy bootstrapping, Kalman and Savitzky–Golay filtering (Physica A 2025), and least-trimmed-squares SINDy (ILTS). — [IDEAS](https://ideas.repec.org/a/eee/phsmap/v675y2025ics0378437125005138.html); [arXiv 2606.28584](https://arxiv.org/html/2606.28584v2)
- Integral (weak-form) Bayesian SR for scarce, noisy data exists, but was tested only on synthetic logistic and Lotka–Volterra data. — [arXiv 2511.14388](https://arxiv.org/pdf/2511.14388)

### Inferences
- For a project whose own simulator is an ABM, the SBI4ABM route (Dyer et al.) is the best-established bridge to real data. It amounts to inferring the ABM's parameters from real series, not discovering free-form equations.
- Equation discovery could then be run on long ABM simulations, and the discovered reduced equations checked against short real series. This is an inference; no published end-to-end example was found.

### Gaps
- No study combining weak-form SINDy with cross-country panel pooling on macro data was found.
- The real datasets and fit statistics in arXiv 2409.18760 were not verified.

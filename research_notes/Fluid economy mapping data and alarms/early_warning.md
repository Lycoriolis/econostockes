# Early warning, anomaly detection and fragility measurement in economic and financial flow systems ("predictive maintenance" of an economy)

Scope note: these notes cover published early-warning methods for crises, with the out-of-sample evidence available for each. The researcher ran about 20 searches and fetches. Numbers marked "verified from full text" were read directly from the paper PDF (Bluwstein et al.; Beutel et al.). Other numbers come from abstracts, official summaries or secondary sources, and each is labelled as such. A few foundational papers (Scheffer 2009, Battiston 2012, Acemoglu 2012, Adrian et al. 2019) are cited at the level of their well-known abstracts via DOI links. No performance numbers from those papers were fetched in this session.

## 1. Classic early-warning indicators: signals approach, credit-to-GDP gap, debt service ratio, house prices, current account

### Takeaway
The credit-to-GDP gap (Basel III's countercyclical capital buffer guide) and the debt service ratio (DSR) are the benchmark single indicators. The credit gap is best at 2–5 year horizons, the DSR at 1–2 year horizons. With a 3-year signalling window, noise-to-signal ratios run from about 12% to 20% for the best indicators or combinations. Both are judged by AUROC and noise-to-signal ratio over 40-odd mostly advanced economies. Their weaknesses are well documented. The one-sided HP-filtered credit gap is badly revised in real time. Signals often come 5–7 years early. Only about half of breaches are followed by a crisis.

### Cited Findings
- **Signals approach (Kaminsky & Reinhart 1999, AER, "The twin crises").** It tracks about 16 macro-financial variables around currency and banking crises. An indicator "signals" when it crosses a percentile threshold, and indicators are ranked by noise-to-signal ratio (NSR = false-alarm rate / hit rate). Interest rates and the current account (exports, terms of trade) are the best signals, and budget deficit/GDP the worst. Stock prices are poor signals for currency crises but good ones for banking crises. This is from a secondary summary; the original was not fetched. — [Wikipedia summary of Kaminsky & Reinhart 1999](https://en.wikipedia.com/wiki/Twin_Crises)
- An NSR of 1 means an indicator issues as many false alarms as correct signals. The indicators with the lowest NSR are the most informative. — [Goldstein, Kaminsky & Reinhart-related MPRA working paper](https://mpra.ub.uni-muenchen.de/24579/1/MPRA_paper_24579.pdf)
- **Drehmann & Juselius (2014, Int. J. Forecasting 30(3):759–780; BIS WP 421, 2013).** EWIs should be evaluated against the macroprudential policymaker's decision problem: AUC across all thresholds, plus requirements on timing (early enough for buffers to be built, about 1 year lead) and stability (signals should persist). The credit-to-GDP gap and the DSR consistently beat other measures. The credit gap is best at longer horizons and the DSR at shorter ones. Exact AUC values were not retrieved because the full text is paywalled and the BIS page shows only the abstract. — [EconPapers IJF record](https://econpapers.repec.org/RePEc:eee:intfor:v:30:y:2014:i:3:p:759-780); [BIS WP 421](https://bis.org/publ/work421.htm)
- **BIS Quarterly Review, March 2018 ("Early warning indicators of banking crises: expanding the family", Aldasoro, Borio & Drehmann).**
  - Sample: 42 jurisdictions, mostly 1980Q1–2017Q2, and 30 crises for the credit gap. The common sample has only 19 episodes, 12 of them GFC-related. Crisis dates follow Lo Duca et al. (2017) for Europe and Drehmann et al. (2010) otherwise. Post-crisis periods are dropped.
  - Horizon: a signal is "correct" if it fires at least once in the 12 quarters before a crisis.
  - Total DSR and credit gap have the highest AUCs at all horizons, and the difference between them is not significant.
  - The property price gap works about 2 years ahead but becomes uninformative in the pre-crisis year.
  - Household DSR has the lowest NSR of any single indicator, roughly 20%. Combined credit and property indicators reach NSRs below 21%, as low as 11.8%.
  - Cross-border claims are significant but weaker. FX debt is weaker still. Exchange rates and current account underperformed and were dropped.
  - Thresholds: credit gap 9 pp (to catch at least two-thirds of crises), household DSR 1.4 pp above its long-run average, property price gap 11.
  - Limitations stated by the authors:
    - No formal out-of-sample test; one-sided filters only approximate real time.
    - Only about 50% of breaches are followed by a crisis.
    - Credit-gap signals can come 5–7 years early.
    - Thresholds are common across countries.
    - Possible structural breaks from macroprudential policy.
  - The AUC table is an image and was not extracted. — [BIS QR March 2018](https://bis.org/publ/qtrpdf/r_qt1803e.htm)
- **Real-time unreliability of the credit gap (Edge & Meisenzahl 2011, FEDS 2011-37).** For the US, ex-post revisions to the credit-to-GDP gap are about as large as the gap itself. The main cause is the end-of-sample HP trend estimate, not data revisions. Some episodes would have triggered the countercyclical buffer in real time but not on final data. — [Federal Reserve FEDS 2011-37](https://www.federalreserve.gov/pubs/feds/2011/201137/index.html)
- Hamilton argues the HP filter should not be used for credit gaps. The Basel gap has been shown to be almost the same as a naive 16-quarter change in credit/GDP. An ESRB paper argues the filter errors are persistent and can be corrected. A BIS study finds real-time linear-projection (Hamilton-type) gaps perform poorly. These findings come from secondary summaries in search results. — [ESRB WP 114](https://www.esrb.europa.eu/pub/pdf/wp/esrb.wp114~acd3601f48.en.pdf); [BIS WP 744](https://www.bis.org/publ/work744.pdf); [Fed FEDS 2020-045](https://www.federalreserve.gov/econres/feds/files/2020045pap.pdf)

### Inferences
- Any new model of the economy must at least match a credit-gap or DSR signal with a 12-quarter window. The bar is roughly NSR ≈ 0.2 and hit rate ≈ 2/3, on vintage (real-time) data, not revised data.
- The credit gap's real-time problems come from filter end-points. A flow or fluid model that builds "pressure" or "stock imbalance" from levels and flows, rather than from detrending, could avoid this weakness by design. That advantage would still have to be demonstrated on vintage data.

### Gaps
- Exact AUC values per horizon for credit gap vs DSR (Drehmann & Juselius 2014) were not retrieved, because the full text is paywalled. Commonly quoted values in the 0.8 range could not be verified in this session.
- The original Kaminsky–Reinhart NSR table (per-indicator values, e.g. real exchange rate, M2 multiplier) was not retrieved.

## 2. Logit/probit vs machine-learning early-warning systems (AUROC evidence)

### Takeaway
The evidence is split. On 150 years of the 17-country Jordà–Schularick–Taylor data, tree ensembles beat logit (cross-validated AUC 0.87 vs 0.82), but in strict recursive forecasting all models score about 0.79–0.83 AUC and the differences are not significant. On 45 years of European/advanced-economy quarterly data with recursive out-of-sample tests, logit significantly beats ML (AUC 0.85 vs 0.52–0.63 on the full variable set). The ML edge largely disappears under honest pseudo-real-time evaluation.

### Cited Findings
- **Bluwstein, Buckmann, Joseph, Kang, Kapadia & Şimşek** (BoE SWP 848, 2020; ECB WP 2614, 2021; published J. Int. Money & Finance 2023). Verified from full text of the BoE version.
  - Data: Jordà–Schularick–Taylor Macrohistory Database, 17 countries, 1870–2016. Target is 1 for the 1 and 2 years before crisis onset. 95 crises in the baseline.
  - Most important predictors (Shapley values): credit growth and the slope of the yield curve, domestic and global. A flat or inverted curve matters most when rates are low and credit growth is high. — [BoE SWP 848](https://www.bankofengland.co.uk/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning); [ECB WP 2614](https://econpapers.repec.org/RePEc:ecb:ecbwps:20212614)
  - Out-of-sample cross-validation AUCs: extreme trees 0.870, random forest 0.855, SVM 0.832, neural net 0.829, logistic regression 0.822, decision tree 0.759. At an 80% hit rate, extreme trees give 19% false alarms vs 32% for logit. — [BoE SWP 848 PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning.pdf)
  - Recursive forecasting experiment (Table IV): train on all data up to t−2, test on year t, 1946–2016.

    | Model | 1946–2016 | 1946–2003 | 2004–2016 |
    |---|---|---|---|
    | Neural net | 0.833 | 0.770 | 0.872 |
    | Extreme trees | 0.813 | 0.748 | 0.870 |
    | SVM | 0.808 | 0.700 | 0.911 |
    | Random forest | 0.792 | 0.735 | 0.846 |
    | Logit | 0.789 | 0.704 | 0.867 |
    | Decision tree | 0.788 | — | — |

    The authors note: "all performance differences in all three periods are insignificant at the 5% level according to a DeLong test". — [BoE SWP 848 PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning.pdf)
  - Sensitivity to how cross-validation handles leakage (extreme trees): unconstrained CV AUC 0.91; same-year-in-same-fold 0.88; baseline 0.87; year-and-crisis-in-same-fold 0.77. The drop comes mainly from the GFC: 15 of 17 countries had onsets in 2008, so a global credit factor cannot be learned if the GFC is held out. Extreme trees still beat logit by at least 4 AUC points in every CV variant. False alarms are much higher before WW2. — [BoE SWP 848 PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning.pdf)
- **Beutel, List & von Schweinitz** (Bundesbank DP 48/2018; IWH DP 2/2019; later J. Financial Stability 2019). Verified from full text.
  - Setup: advanced economies over about 45 years, quarterly, ESCB/ESRB crisis database (Lo Duca et al.) with Laeven–Valencia as a robustness check. Target is a crisis starting in 5–12 quarters. Recursive out-of-sample estimation from 2005Q3 to 2016Q4 gives about 300 out-of-sample observations, including 60 pre-crisis ones.
  - Metrics: relative usefulness (Alessi–Detken, μ = 0.5), AUC and Brier score. — [Bundesbank/econstor PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf); [IWH record](https://www.iwh-halle.de/publikationen/detail/an-evaluation-of-early-warning-models-for-systemic-banking-crises-does-machine-learning-improve-predictions)
  - Out-of-sample AUC (Table C.2), all-variables dataset: logit 0.852 [90% CI 0.797–0.906]; kNN 0.366; random forest 0.521; decision trees 0.544; SVM 0.629.
  - Out-of-sample AUC, credit/asset-price dataset: logit 0.737; random forest 0.73; kNN 0.704; trees 0.591; SVM 0.492.
  - Relative usefulness on all variables: logit 0.605 vs ML between −0.186 and 0.126.
  - Logit with all variables at its optimal threshold: TP 45, FP 35, TN 206, FN 15, giving FP rate 0.15 and FN rate 0.25.
  - On the macro-only dataset, every model has negative usefulness, i.e. worse than a naive forecast. — [econstor PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)
  - ML methods reach near-perfect in-sample fit but overfit. The result is robust to μ = 0.6, growth rates instead of HP gaps, a shorter sample and the alternative crisis database. Logit "would for instance have been able to predict the 2007/2008 financial crisis out-of-sample for many countries". Key predictors are credit expansion, asset price booms and external imbalances. — [econstor PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)
  - Even with the true data-generating model, crisis prediction leaves about one-third of crises missed. This is the authors' citation of Boissay et al. (2016) simulations, and it implies a ceiling on achievable performance. — [econstor PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)

### Inferences
- The two papers are not strictly in conflict. Bluwstein's ML edge is clearest under cross-validation, which can leak future (global) information. Under recursive forecasting, all methods fall to about 0.79–0.83 and become statistically tied. Beutel's quarterly, short-sample recursive setting punishes flexible models hard.
- A realistic out-of-sample AUC bar for annual or quarterly crisis prediction in advanced economies is therefore about 0.80–0.85. A simple logit on credit growth/gap, yield-curve slope, asset prices and the current account gets there.
- Small samples are the binding constraint. With about 60–95 pre-crisis observations, and many of them the single GFC event, differences of a few AUC points are usually not significant.

### Gaps
- Final published JIMF (2023) and JFS (2019) tables were not checked against the working-paper numbers above.
- Later ML-EWS comparisons, such as Holopainen & Sarlin 2017 (Quantitative Finance), which found ML ensembles beat logit, and Fouliard, Howell & Rey (online learning), were not retrieved in this session.

## 3. Critical slowing down and tipping-point indicators

### Takeaway
Generic early-warning signals (rising lag-1 autocorrelation and variance as a system nears a fold bifurcation; Scheffer et al. 2009) have a weak and mixed record on financial crises. The most direct test found statistical support only before Black Monday 1987. For the 1997 Asian crisis, the 2000 dot-com bust and the 2008 GFC, results were mixed or insignificant. Earlier work found signals in US housing data but not in stock markets.

### Cited Findings
- Scheffer et al. (2009, Nature 461:53–59, "Early-warning signals for critical transitions") propose that systems approaching critical transitions show critical slowing down: rising autocorrelation, variance and flickering. They list financial markets among candidate systems. This is the abstract-level claim and the paper was not fetched. — [Nature DOI 10.1038/nature08227](https://doi.org/10.1038/nature08227)
- **Diks, Hommes & Wang (2019, Empirical Economics 57(4):1201–1228, open access; CeNDEF WP 2015).** They test critical slowing down (CSD) indicators before four crises. Black Monday 1987 shows statistical support. The 1997 Asian crisis, the 2000 dot-com crash and the 2008 crisis show mixed or insignificant results. Their motivation is that financial markets may not fit the bifurcation models in which CSD is documented in natural systems. — [DARE UvA](https://dare.uva.nl/id/46dfea5c-ce3b-4e50-87b0-11a64b173561); [Springer](https://link.springer.com/doi/10.1007/s00181-018-1527-3); [EconPapers WP](https://econpapers.repec.org/RePEc:ams:ndfwpp:15-04)
- The paper notes that earlier work reported CSD-type warning signals in US housing markets, but not in stock markets. — [Springer](https://link.springer.com/doi/10.1007/s00181-018-1527-3)

### Inferences
- CSD indicators are attractive for a fluid model, because "slowing recovery from perturbations" maps naturally onto damping and viscosity of flows. The empirical prior is weak, though. Crises driven by noise or exogenous shocks (no bifurcation approach) give no CSD warning. Variance and autocorrelation of market prices are confounded by volatility regimes.
- If a fluid model claims tipping-point early warning, it should report CSD on its own state variables and on real data, with surrogate-data significance tests (as Diks et al. do). It should also report false positives in non-crisis windows, not only pre-crisis rises.

### Gaps
- No study found reports AUROC or NSR for CSD indicators across a crisis panel comparable to the EWS literature. The CSD literature mostly uses Kendall-tau trend tests on single episodes, which makes direct comparison with credit-gap AUCs impossible without new work.
- Housing-market CSD studies were referenced but not retrieved.

## 4. Network systemic-risk measures: DebtRank, SRISK, CoVaR, Eisenberg–Noe contagion, production-network cascades

### Takeaway
Market-based systemic-risk measures (SRISK, ΔCoVaR, MES) do rank systemically important institutions months ahead of panics. They are weaker as aggregate crisis predictors, though combining them with balance-sheet indicators improves predictive power. Balance-sheet contagion models in the Eisenberg–Noe style tend to find direct default cascades small. Confidence and credit-quality channels matter more. Production-network models have one notable real-time forecasting success: Pichler et al.'s UK COVID forecast.

### Cited Findings
- **Brownlees, Chabot, Ghysels & Kurz (2020, "Back to the future: backtesting systemic risk measures during historical bank runs and the Great Depression", J. Banking & Finance).** They backtest CoVaR and SRISK on eight pre-FDIC US banking panics. Both identify systemically important institutions beyond standard risk measures up to 6 months before panics. At the aggregate level they are only "somewhat effective" at predicting crises. — [BSE](https://bse.eu/research/publications/back-future-backtesting-systemic-risk-measures-during-historical-bank-runs-and); [ACPR PDF](https://acpr.banque-france.fr/sites/default/files/medias/documents/brownlees.pdf)
- **Acharya et al. (NBER WP 33211, 2024), systemic risk measures stocktake for 1927–2023.** It compares ΔCoVaR, ΔCoVaR-exposure, MES and SRISK. The measures show "substantial and robust predictive power" for future stress outcomes. Balance-sheet indicators do well at longer horizons, and market-based measures add value consistently. The combination performs best. These are abstract-level findings; specific numbers were not retrieved. — [NBER w33211](https://nber.org/system/files/working_papers/w33211/w33211.pdf)
- **SRISK (Brownlees & Engle; ESRB WP 37).** SRISK is the expected capital shortfall of a firm conditional on a systemic market decline. Aggregate SRISK's predictive ability is stronger at longer horizons. — [ESRB WP 37](https://www.esrb.europa.eu/pub/pdf/wp/esrbwp37.en.pdf)
- **Glasserman & Young (2015, J. Banking & Finance 50:383–399).** Using node-level data (size, leverage, share of liabilities owed to financial institutions) in an Eisenberg–Noe-type setting, they find direct contagion through payment obligations has limited effect on defaults and losses. Contagion is weak unless the triggering node is large or highly leveraged relative to the nodes it topples. On EBA data, the probability of contagion and the expected extra losses are small under many shock distributions. Loss of confidence and credit-quality declines are the more likely contagion channels. — [EconPapers JBF record](https://econpapers.repec.org/RePEc:eee:jbfina:v:50:y:2015:i:c:p:383-399); [OFR WP 2013](https://financialresearch.gov/working-papers/2013/06/21/how-likely-is-contagion-in-financial-networks)
- **DebtRank (Battiston, Puliga, Kaundal, Caldarelli & Stiglitz 2012, Scientific Reports 2:541).** It is a feedback-centrality measure of the fraction of total economic value that would be lost if a node distressed. It was applied to Fed emergency-loan data for 2008–2010 and found that a small, densely connected core of institutions was systemically important. Cited at abstract level; no out-of-sample predictive evaluation of DebtRank was found in this session. — [Sci Rep DOI 10.1038/srep00541](https://doi.org/10.1038/srep00541)
- **Acemoglu, Carvalho, Ozdaglar & Tahbaz-Salehi (2012, Econometrica 80(5), "The network origins of aggregate fluctuations").** Idiosyncratic sector shocks need not average out when the input-output network is asymmetric (dominant suppliers), so microeconomic shocks can drive aggregate volatility. This is theory plus calibration, not an early-warning evaluation, and is cited at abstract level. — [Econometrica DOI 10.3982/ECTA9623](https://doi.org/10.3982/ECTA9623)
- **Pichler, Pangallo, del Rio-Chanona, Lafond & Farmer (2022, J. Economic Dynamics & Control; arXiv 2005.10585).** Dynamic input-output model with industry-specific production functions from an analyst survey (critical vs non-critical inputs) and ONS inventory data. Built March–April 2020; real-time forecast released May 2020.
  - The central scenario forecast a 21.5% fall in UK Q2-2020 GDP vs Q4-2019. The ONS later estimated 22.1%.
  - For comparison, the median forecast of other institutions was 16.6% and the Bank of England's was 30%.
  - Caveat: this is the authors' own comparison. No independent evaluation was found. — [arXiv 2005.10585](https://arxiv.org/abs/2005.10585); [UCL Discovery PDF](https://discovery.ucl.ac.uk/id/eprint/10218120/1/Forecasting%20the%20propagation%20of%20pandemic%20shocks%20with%20a%20dynamic%20input-output%20model.pdf); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9472492)

### Inferences
- Network measures answer "who is fragile / who transmits?" (cross-sectional ranking) better than "when will the system break?" (timing). For a fluid model, the analogous claim would be that it identifies the critical nodes or pipes. That claim needs its own test, such as rank correlation with realised losses or failures in an episode, separate from crisis-timing AUC.
- The Pichler et al. result is the closest precedent for a flow-of-goods model beating consensus forecasts. Note what it did: it was a conditional scenario forecast given a known shock (the lockdown), not an unconditional early warning. A fluid model can most credibly claim value here, in propagation given a shock, rather than in predicting crisis onset.
- The Glasserman–Young result implies that purely mechanical balance-sheet flow cascades understate systemic risk. A flow model that ignores confidence, fire-sale or price channels is likely to underpredict.

### Gaps
- No out-of-sample, AUROC-style evaluation of DebtRank or of Eisenberg–Noe cascade sizes as crisis predictors was found.
- Specific predictive numbers from Acharya et al. 2024 and Brownlees et al. 2020 (e.g. hit rates, R²) were not extracted.

## 5. Anomaly detection in flow networks and payment systems; nowcasting with payments data; GNN and physics-informed approaches

### Takeaway
Payment-system flow data has a solid record for nowcasting activity: up to about 25% accuracy gains over benchmarks, more in crises. Anomaly detection on payment flows exists mainly at the operational level (autoencoders flagging unusual bank behaviour). Graph-neural-network early-warning work for financial stability is so far mostly preprints and working papers without central-bank-grade out-of-sample crisis evaluation.

### Cited Findings
- **Chapman & Desai (Bank of Canada SWP 2022-10; published Forecasting 5(4), 2023).** They use settlement data from Canada's retail and large-value payment systems to nowcast GDP, retail sales and wholesale sales, with elastic net, neural nets, random forests and gradient boosting.
  - Payments data with a factor model improve accuracy by up to 25%. Nonlinear ML adds up to 20% more.
  - Retail payments data are more useful than wholesale data, and help most during crises and at the nowcasting horizon.
  - Shapley values are used for interpretability.
  - The headline gain differs by version: an earlier draft claimed up to 40%, a 2021 draft 20–25% RMSE reduction relative to dynamic factor models. The journal numbers are the safer citation. — [BoC SWP 2022-10](https://www.bankofcanada.ca/wp-content/uploads/2022/03/swp2022-10.pdf); [Forecasting 2023 (MDPI)](https://mdpi.com/2571-9394/5/4/36); [BoC summary](https://www.bankofcanada.ca/?p=225574)
- **Rubio et al. (Latin American Journal of Central Banking, 2020), "Classifying payment patterns with artificial neural networks: an autoencoder approach".** An autoencoder on Ecuador's Sistema de Pagos Interbancarios (SPI), the largest systemically important payment system, detects anomalies in individual banks' payment patterns and structural network shifts. — [DOAJ record](https://doaj.org/article/03b33e4dfa404da3ac492933bd5fa8b2)
- **GNN early-warning work is mostly unreviewed.**
  - A spatial-temporal graph attention network on US bank exposures reconstructed from FDIC Call Reports (arXiv preprint 2604.14232).
  - Temporal GNN (EvolveGCN/TGN) anomaly scores on the US interbank network that "correlate with" historical stress periods and failures (TAMIU working paper 2025).
  - GNN plus iterative proportional fitting to reconstruct unobserved interbank exposures (master's thesis).
  - None of these is a central bank or peer-reviewed out-of-sample crisis evaluation. — [arXiv 2604.14232](https://arxiv.org/abs/2604.14232); [TAMIU WP 2025-004](https://www.tamiu.edu/cswht/documents/wp-2025-004-owusu-peprah.pdf); [Ca' Foscari thesis](https://unitesi.unive.it/retrieve/2d5d72f2-8f20-452a-a27b-7114d75aced2/Thesis_AliEbadatian%20%281%29.pdf)

### Inferences
- High-frequency payment flows are the most natural real-world data for a fluid model of the economy, and they have proven nowcasting value. The defensible near-term claim is better nowcasts or shock-propagation tracking, not crisis prediction.
- "Correlates with stress periods" is not an early-warning test. GNN papers that do not report lead time, AUROC on held-out crises and false alarms in tranquil periods should not count as evidence.

### Gaps
- No physics-informed (PDE- or fluid-constrained) neural network for macro-financial early warning with real-data out-of-sample results was found. This appears to be an open niche, but the search was not exhaustive.
- No peer-reviewed central-bank GNN early-warning study was found. A targeted search of BIS/ECB/BoE series for GNN plus payments was not done.

## 6. Real-time monitoring frameworks (IMF Growth-at-Risk, ECB Systemic Risk Indicator, OFR Financial Stress Index) and how they are judged

### Takeaway
Official monitoring tools are judged in different ways:
- **Growth-at-Risk:** quantile-forecast accuracy of the lower tail of GDP growth.
- **ECB d-SRI:** early-warning AUROC against crisis dates, and correlation with crisis severity.
- **OFR FSI:** as a coincident stress measure, via logit against intervention dates and Granger-leading of activity.

Their out-of-sample predictive value is contested, especially for Growth-at-Risk.

### Cited Findings
- **Growth-at-Risk.** It builds on Adrian, Boyarchenko & Giannone (2019, AER, "Vulnerable growth"): quantile regressions of future GDP growth on current growth and a financial conditions index. GaR is typically the 5th percentile of predicted growth. — [Plagborg-Møller et al. BPEA draft](https://www.brookings.edu/wp-content/uploads/2020/03/Plagborg-M%C3%B8ller-et-al-Conference-Draft.pdf); [Adrian et al. AER DOI 10.1257/aer.20161923](https://doi.org/10.1257/aer.20161923)
- **Critiques of Growth-at-Risk.** Plagborg-Møller, Reichlin, Ricco & Hasenzagl (BPEA 2020, "When is growth at risk?") question whether financial variables help forecast downside risk to growth. Reichlin et al. (2020) question the stability of the financial-conditions/tail-growth link. An ESM working paper finds that GARCH models using only GDP growth data compete with and often beat quantile-regression GaR. — [ESM WP 49](https://www.esm.europa.eu/system/files/document/esmwp49.pdf); [Princeton record](https://collaborate.princeton.edu/en/publications/when-is-growth-at-risk/)
- **ECB domestic cyclical Systemic Risk Indicator (d-SRI); Lang, Izzo, Fahr & Ruzicka, ECB Occasional Paper 219, Feb 2019.**
  - Construction: optimally weighted average of six early-warning sub-indicators covering credit, real estate, asset prices and external imbalances. Weights come from a regression on a crisis vulnerability indicator and are constrained to sum to 1.
  - Performance: it rises several years before crises, with better early-warning properties for euro-area countries than the total credit-to-GDP gap. It predicts large falls in real GDP growth 3–4 years ahead. The pre-crisis peak correlates −0.67 with the maximum GDP drop.
  - Exact AUROC not retrieved. — [ECB OP 219](https://ecb.europa.eu/pub/pdf/scpops/ecb.op219~7483083881.en.pdf); [EconPapers](https://econpapers.repec.org/RePEc:ecb:ecbops:2019219); [Central Banking coverage](https://www.centralbanking.com/central-banks/economics/4032921/ecb-paper-presents-new-financial-crisis-early-warning-system)
  - The d-SRI is combined with an exposure-based spillover indicator (e-SRI) into a composite cyclical SRI. — [ECB FSR May 2018 special feature](https://www.ecb.europa.eu/pub/financial-stability/fsr/special/html/ecb.fsrart201805_2.en.html)
- **OFR Financial Stress Index (Monin, OFR WP 17-04, 2017; Risks 7(1):25, 2019).**
  - Built from 30+ market variables with a single-factor dynamic factor model; loadings estimated on a rolling 500-trading-day window. The model handles series of different lengths and replacement of obsolete series.
  - Evaluation: logit against dates of government intervention as stress-event proxies (2000s–2018). The FSI Granger-leads the Chicago Fed National Activity Index.
  - A 2023 OFR paper covers the transition away from LIBOR-based inputs. — [OFR WP 17-04](https://www.financialresearch.gov/working-papers/files/OFRwp-17-04_The-OFR-Financial-Stress-Index.pdf); [Risks 2019](https://www.mdpi.com/2227-9091/7/1/25); [OFR WP 23-07](https://www.financialresearch.gov/working-papers/files/OFRwp-23-07-transition-to-alternative-reference-rates-in-ofr-financial-stress-index.pdf)

### Inferences
- Stress indices (OFR FSI, ECB CISS) are coincident thermometers, not early warnings. Comparing a fluid model's "pressure" variable to them tests whether it tracks stress, not whether it anticipates it.
- Growth-at-Risk offers a second evaluation target besides binary crises: density or quantile forecasts of output, scored with quantile or CRPS loss. The critique literature shows that naive baselines (GARCH on GDP alone) are hard to beat, so they must be included.

### Gaps
- Published d-SRI AUROC values and threshold NSRs were not retrieved.
- Out-of-sample quantile-score numbers for GaR (Plagborg-Møller et al.; IMF GFSR) were not extracted.
- The IMF's own evaluations of its GaR framework or its vulnerability exercise were not retrieved.

## 7. Baselines a flow/fluid model must beat, and how an early-warning claim should be tested

### Takeaway
To claim better early warning, a fluid model of the economy should be scored out of sample, in pseudo-real time, against:
1. a credit-gap/DSR signal;
2. a small logit on credit growth, yield slope, asset prices and current account;
3. a tree-ensemble ML EWS;
4. for tail-growth claims, quantile-regression GaR plus a GDP-only GARCH;
5. for propagation claims, the Pichler-style dynamic input-output model.

Metrics should be AUROC with DeLong confidence intervals, relative usefulness or NSR at a policy threshold, lead time, and the false-alarm rate in tranquil periods.

### Cited Findings (benchmark numbers to beat)
- **Single-indicator bar:** credit gap or DSR with a 12-quarter window, NSR of about 0.2 (household DSR) down to 0.118 (best credit-property combination). Credit gap threshold 9 pp. About 50% of breaches are followed by a crisis. — [BIS QR March 2018](https://bis.org/publ/qtrpdf/r_qt1803e.htm)
- **Recursive logit bar (quarterly, advanced economies, 2005Q3–2016Q4):** AUC 0.852, relative usefulness 0.605, FP rate 0.15, FN rate 0.25. — [Beutel et al. PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)
- **Recursive forecasting bar (annual, 17 countries, 1946–2016):** AUC of about 0.79 for logit and 0.83 for the best ML model, with the differences not significant (DeLong). For 2004–2016 alone, AUC is 0.85–0.91 across methods. — [Bluwstein et al. PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning.pdf)
- **Theoretical ceiling:** even the true model misses about one-third of crises in simulated data. — [Beutel et al. PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)
- **Propagation bar:** UK Q2-2020 GDP forecast error 0.6 pp (21.5% forecast vs 22.1% outturn). — [arXiv 2005.10585](https://arxiv.org/abs/2005.10585)
- **Nowcasting bar:** payments-data nowcasts improve on factor models by up to 25%, plus up to 20% from ML. — [Forecasting 2023](https://mdpi.com/2571-9394/5/4/36)

### Cited Findings (testing protocol pitfalls)
- **Crisis labels and windows.** Standard practice uses an established crisis chronology: ESCB/ESRB (Lo Duca et al. 2017), Laeven–Valencia or Jordà–Schularick–Taylor. The forecast window is fixed in advance (5–12 quarters ahead, or 1–2 years ahead). Post-crisis and in-crisis periods are dropped to avoid post-crisis bias. — [Beutel et al. PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf); [BIS QR March 2018](https://bis.org/publ/qtrpdf/r_qt1803e.htm)
- **Recursive, pseudo-real-time evaluation.** Train only on data available up to t, with a gap: Bluwstein trains on data up to t−2 when testing year t, to stop one pre-crisis observation leaking its twin. — [Bluwstein et al. PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning.pdf)
- **Look-ahead bias from cross-validation.** Random-fold CV inflated AUC from 0.77 (year-and-crisis-blocked) to 0.91 (unconstrained) for the same model. The gap comes from leaking the synchronous GFC across folds. — [Bluwstein et al. PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2020/credit-growth-the-yield-curve-and-financial-crisis-prediction-evidence-from-a-machine-learning.pdf)
- **Look-ahead bias from two-sided filters and revised data.** Revisions to the HP-filtered credit gap are as large as the gap itself. Evaluations must use one-sided filters and ideally vintage data. — [Edge & Meisenzahl 2011](https://www.federalreserve.gov/pubs/feds/2011/201137/index.html)
- **Hyperparameter tuning is also look-ahead.** ML tuning must be nested within the recursive scheme. Beutel et al. find overfitting persists even with careful cross-validated tuning. — [Beutel et al. PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)
- **Report preference-free and preference-based metrics.** AUC and Brier score are threshold- and preference-free. Relative usefulness (Alessi–Detken) depends on μ, the policymaker's weight on missed crises vs false alarms. Report results for several values of μ. — [Beutel et al. PDF](https://www.econstor.eu/bitstream/10419/191248/1/104687456X.pdf)
- **Timing requirement.** Drehmann & Juselius require that signals come early enough to act on (buffers need about 1 year to be built) and are stable. A good AUC with a last-minute signal is not policy-useful. — [BIS WP 421](https://bis.org/publ/work421.htm)

### Inferences
- **Recommended protocol for a fluid-model claim.** This synthesises the sources above.
  1. Fix the crisis chronology (e.g. JST for long annual panels, ESCB for European quarterly) and the warning window before looking at results.
  2. Run a recursive expanding-window evaluation starting before 2005, with a one-period gap. Use only data vintages or one-sided transformations available at t, and estimate all model parameters (including calibrated fluid parameters such as "viscosity" or "pressure" thresholds) only on pre-t data.
  3. Report AUROC with DeLong tests against each baseline, relative usefulness at μ = 0.5 and 0.6, NSR at the chosen threshold, median lead time of the first signal, and the false-alarm rate in tranquil periods.
  4. Do leave-one-crisis-wave-out checks (especially excluding the GFC), because a single synchronous event dominates samples.
  5. Report results with and without pre-WW2 data.
- **Expect ties.** With about 60–95 pre-crisis observations, a few AUC points of improvement will rarely be significant. A credible claim is either (a) statistically equal AUC with added interpretability or longer stable lead time, or (b) incremental information, i.e. the fluid-model signal stays significant when added to the logit baseline (nested logit or likelihood-ratio test).
- **Validate the model's simulated alarms the same way.** If the fluid model is an agent-based simulation (as in this project), first check it on simulated data where crises are known. The ceiling argument from Beutel et al. applies there too.
- **Separate the claims.** Keep apart (i) crisis-timing early warning, (ii) cross-sectional identification of fragile nodes or flows (to be scored against realised failures, as in the SRISK/CoVaR backtests), and (iii) conditional shock-propagation forecasts (to be scored against outturns, as in Pichler et al.). The literature shows these have very different baselines and success rates.

### Gaps
- No published study was found that evaluates a fluid-dynamics or hydraulic analogy model of the macroeconomy as an early-warning system with real-data out-of-sample tests. The baseline comparison above is therefore built from adjacent literatures.
- Vintage (real-time) datasets for credit and DSR series across countries were not catalogued here.

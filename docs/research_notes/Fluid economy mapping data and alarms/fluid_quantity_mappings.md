# Fluid-dynamics and continuum-mechanics quantities projected onto measurable economic and financial quantities

Scope note: this catalogue lists, for each fluid quantity, (a) the economic meaning proposed, (b) who proposed it, (c) how it is measured, (d) whether it was tested on data and what happened, and (e) known criticisms. Tags used throughout:
- **[DATA-TESTED]**: confronted with real data in a peer-reviewed or major working paper.
- **[FORMAL-ONLY]**: purely formal analogy, no data test found.
- **[PREPRINT]**: not peer reviewed as far as found.
- **[UNVERIFIED-LINK]**: a standard citation given from background knowledge. The link or bibliographic detail was NOT re-checked in this session, so the report writer should confirm it before relying on it.

Searches covered: turbulence/FX, Navier–Stokes economic models, Smith–Foley, Dragulescu–Yakovenko / Silva–Yakovenko, the square-root impact law, Gabaix–Koijen, Portes–Rey gravity, the Lucas paradox, kinetic wealth models, Gallegati et al., Mirowski, Achdou/Moll, MONIAC, Kleinert–Chen, money holding-time velocity, and the Fama/UIP puzzle.

---

## Q1. Pressure / potential / "depressions" (low-pressure points that attract flow): which proposed potentials predict real flows?

### Takeaway
The economic "potentials" that should pull capital in under textbook theory fail when tested on flows: expected return or marginal product of capital (the Lucas paradox), interest-rate differentials (the UIP/Fama puzzle) and destination returns (Portes–Rey) all fail. What does predict bilateral flows is a gravity structure: size or "mass" times an information/distance friction. For a fluid model this means pressure-gradient terms built from returns should be treated as weak or wrong-signed priors. The terms with empirical support are mass and conductance (friction).

### Cited Findings
**Catalogue entry: PRESSURE / POTENTIAL**

- *Pressure = expected return / marginal product of capital (MPK).* Neoclassical theory says capital should flow from capital-rich to capital-poor countries, where MPK is higher. This is the "Lucas paradox": it does not happen at the predicted scale. Alfaro, Kalemli-Ozcan & Volosovych (REStat 90(2):347–368, 2008) find that low institutional quality is the leading explanation over 1970–2000. **[DATA-TESTED: the naive potential fails; it needs an institutional "conductance" term]** — [Alfaro et al. 2008](https://www.nber.org/papers/W11901); [UMD page](https://econ.umd.edu/publicationprofile/1683)
  - The fix itself is contested. A later study finds that institutional quality does *not* explain the paradox and that initial GDP still matters — [Eastern Economic Journal 2012](https://link.springer.com/article/10.1057/eej.2012.8). Another finds that the institutional explanation holds only when developed countries are in the sample — [MPRA 78126](https://mpra.ub.uni-muenchen.de/78126/1/MPRA_paper_78126.pdf).
- *Pressure = interest-rate differential (uncovered interest parity, UIP).* UIP says a high-yield currency should depreciate by its yield advantage. Fama's (1984) regression finds that depreciation and the forward premium (the interest differential) move in *opposite* directions. High-rate currencies tend to appreciate, which is the source of carry-trade profits. Time-varying risk-premium explanations "found little empirical verification". **[DATA-TESTED: fails, wrong sign]** — [Bussière, Chinn, Ferrara, Heipertz, NBER w24342 "The New Fama Puzzle"](https://www.nber.org/papers/w24342)
  - The sign is unstable over time. After the 2008 crisis the Fama coefficient becomes large and positive (the "New Fama Puzzle") — [NBER w24342](https://www.nber.org/papers/w24342); [IMF Econ Rev 2022 version](https://users.ssc.wisc.edu/~mchinn/BCFH_IMFER_2022.pdf). Engel et al. (2022) find that the evidence for UIP for the US dollar is weak — [Engel reconsideration](https://www.ssc.wisc.edu/~cengel/PublishedPapers/Reconsideration.pdf).
- *Gravity "mass" plus distance/information friction (the gravity model).* Portes & Rey (J. Int. Econ. 65:269–296, 2005) use bilateral gross equity flows among 14 countries over 1989–96. Market size (equity market capitalisation) plays the role of mass, and distance proxies information frictions. Telephone traffic, bank branches and insider-trading measures enter as information channels. The equation explains **about 70% of the variance** of transaction flows. Destination-market **returns did not improve the fit**, and support for a diversification motive is only weak. **[DATA-TESTED: works]** — [NBER w7336](https://www.nber.org/papers/w7336); [CEPR DP2225](https://cepr.org/publications/DP2225)
  - Gravity for goods trade goes back to Tinbergen (1962), with a structural "multilateral resistance" version in Anderson & van Wincoop (AER 2003). **[UNVERIFIED-LINK]** — [Anderson & van Wincoop 2003, AER 93(1)](https://www.aeaweb.org/articles?id=10.1257/000282803321455214)
- *Utility as potential energy.* Mirowski argues that neoclassical utility was taken over from 19th-century physics as the analogue of potential energy (a "core physics metaphor of utility as potential energy"), so that prices act as forces/gradients. **[FORMAL / historical critique]** — [Mirowski, *More Heat than Light*, CUP 1989](https://www.cambridge.org/core/product/identifier/9780511559990/type/book); [Austrian review](https://mises.org/online-book/review-austrian-economics/more-heat-light-economics-social-physics-physics-natures-economics-philip-mirowski-cambridge-cambridge-university-press-1989)
- *Price as pressure, Walrasian equilibrium as force balance.* Smith & Foley (JEDC 32(1):7–65, 2008) show that quasi-linear economies are the most general class in which Walrasian price formation can be read as force balance. Their own slides warn that the formal analogy "does not warrant" looking for exact economic analogues of energy or entropy. **[FORMAL-ONLY]** — [Smith & Foley 2008 PDF](https://wiki.santafe.edu/images/e/ec/Smith_&_Foley_2008.pdf); [RePEc](https://econpapers.repec.org/RePEc:eee:dyncon:v:32:y:2008:i:1:p:7-65); [CSSS slides](https://www.cs.dartmouth.edu/~rockmore/Econ_Thermo_CSSS_08.pdf)
- *Pressure = valuation multiples; density = market capitalisation; viscosity = friction costs (Navier–Stokes for capital).* Choi (SSRN abstract 6484760, Korean market) reportedly cuts RMSE by about 38% relative to a VAR when predicting flow reversals out of sample. **[PREPRINT; claim taken from a search snippet only, because SSRN returned 403. Not replicated.]** — [Choi, SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6484760)
- *Pressure = price gradients; external forces = policy/geopolitical shocks.* Arizmendi (SSRN 5766223) proposes this mapping. **[PREPRINT, FORMAL-ONLY as far as found]** — [Arizmendi, SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5766223)
- *Pressure change = change in interest rate; viscosity = output volatility (money-velocity Navier–Stokes model).* Found on ResearchGate only. **[NOT PEER-REVIEWED as far as found]** — [ResearchGate 376956904](https://www.researchgate.net/publication/376956904_A_dynamic_model_for_money_velocity_based_on_Navier-Stokes_Equations_of_fluid_motion)
- *"Market potential" for asset prices.* A 2014 arXiv paper builds a potential from the asset return distribution, citing Kleinert–Chen market temperature. **[PREPRINT]** — [arXiv 1403.3138](https://arxiv.org/pdf/1403.3138)
- *Historical hydraulic precedent: the Phillips MONIAC (1949).* Bill Phillips (LSE) built a hydraulic machine of the UK economy: tanks for sectors, coloured water for money flow, valves for tax and investment rates. It was a teaching device, not a calibrated forecaster. **[FORMAL / pedagogical]** — [Wikipedia: Phillips Machine](https://en.wikipedia.org/wiki/Phillips_Machine); [RBNZ Bulletin 2007](https://www.rbnz.govt.nz/research-and-publications/reserve-bank-bulletin/2007/rbb2007-70-04-04); [Smithsonian](https://www.smithsonianmag.com/smart-news/computer-1949-runs-water-180953482/)

### Inferences
- For the project's "depressions" (low-pressure nodes that attract flow): if pressure is defined as expected or recent return, or as an interest-rate level, the published evidence predicts weak or wrong-signed flow responses (UIP/Fama, Lucas, Portes–Rey). A defensible design is a gravity-type conductance between nodes: flow ∝ mass_i·mass_j / friction_ij. Pressure-gradient terms should be added only as tested residual effects.
- Large frictions (institutions, information, home bias) dominate small potential differences. In fluid terms, the economic "pipe network" is far from inviscid, and its conductances differ across edges by orders of magnitude.
- The sign instability of the interest-differential effect (Fama before 2008, positive after) suggests that any fixed pressure-to-flow coefficient will not be stable across regimes.

### Gaps
- I did not verify Gourinchas & Jeanne's "allocation puzzle" (capital flows to low-productivity-growth economies), which would be another failed-potential result. The search returned nothing on it.
- The Choi SSRN claims (38% RMSE reduction) could not be read directly. Treat them as unverified.
- I found no peer-reviewed study that tests a full Navier–Stokes pressure field against bilateral flow data.

---

## Q2. Temperature / heat / entropy: definitions, measurement, validation

### Takeaway
"Money temperature" as mean money or income per agent (Dragulescu–Yakovenko) is the only thermal mapping with a clear measurement and a sustained data test. It fits the exponential bulk of US income (about 97–99% of people, IRS data 1983–2018) but not the Pareto upper tail, which is volatile and non-equilibrium. Market temperature as the width of the return distribution (Kleinert–Chen) is a renamed volatility. Thermodynamic macro frameworks (Smith–Foley, Chater–MacKay) are axiomatic or formal and have no data tests.

### Cited Findings
**Catalogue entry: TEMPERATURE**
- *T = average money (or income) per agent, in a conserved random-exchange model, giving a Boltzmann–Gibbs exponential distribution P(m) ∝ exp(−m/T).* Proposed by Dragulescu & Yakovenko (EPJ B 17:723, 2000). **[UNVERIFIED-LINK]** — [arXiv cond-mat/0001432](https://arxiv.org/abs/cond-mat/0001432). Reviewed in Yakovenko & Rosser, Rev. Mod. Phys. 81:1703 (2009) — [arXiv 0905.1518](https://arxiv.org/pdf/0905.1518)
  - *Measurement:* T is fitted as the mean income of the exponential bulk, using binned cumulative distributions from IRS tax returns. The upper-class income share is f = 1 − T/⟨r⟩ — [Silva & Yakovenko, EPL 69:304 (2005)](https://terpconnect.umd.edu/~yakovenk/papers/EPL-69-304-2005.pdf); [arXiv 2307.02470](https://arxiv.org/pdf/2307.02470)
  - *Test:* US income 1983–2001 has two classes. The exponential lower class (about 97–99% of the population) is stable apart from nominal growth. The upper class is Pareto, and its exponent falls from about 1.8 (1983) to about 1.4 (2000) while its share rises from about 4% to 20%. **[DATA-TESTED: bulk fits, tail does not]** — [arXiv cond-mat/0406385](https://arxiv.org/pdf/cond-mat/0406385); [RMP colloquium](https://arxiv.org/pdf/0905.1518). The analysis was extended to 1983–2018 by Ludwig & Yakovenko (2022) — [arXiv 2110.03140](https://ar5iv.labs.arxiv.org/html/2110.03140); earlier census/tax evidence in Dragulescu & Yakovenko 2001 — [arXiv cond-mat/0008305](https://pdf.arxiv.org/pdf/cond-mat/0008305)
  - *Note:* the empirical tests are on **income**, while the model's conservation law is on **money**. These are different quantities.
- *Temperature in saving-propensity kinetic models (Chakraborti & Chakrabarti 2000).* Agents save a fraction λ of their money, which gives Gamma-like distributions, and heterogeneous λ gives Pareto tails. **[Model-level; fits are qualitative]** **[UNVERIFIED-LINK]** — [Chakraborti & Chakrabarti, EPJ B 17:167 (2000), arXiv cond-mat/0004256](https://arxiv.org/abs/cond-mat/0004256). Common features and open problems are reviewed in — [arXiv physics/0611245](https://arxiv.org/pdf/physics/0611245)
- *Market temperature = scale parameter of a Boltzmann-like fit to high-frequency returns.* Kleinert & Chen fit Boltzmann distributions to S&P 500 and NASDAQ-100 returns and define separate temperatures for positive and negative returns. Over 1990–2006 the temperature rose before the 2000 crash, which they propose as a warning signal. **[DATA-TESTED in-sample only. It amounts to a volatility measure. No out-of-sample crash-prediction test found.]** — [arXiv physics/0609209](https://arxiv.org/abs/physics/0609209). The citation differs between sources: arXiv gives Physica A 383, 583, while RePEc gives Physica A 383(2):513–518, DOI 10.1016/j.physa.2007.04.101 — [RePEc](https://ideas.repec.org/a/eee/phsmap/v383y2007i2p513-518.html)

**Catalogue entry: ENTROPY / HEAT**
- *Entropy as a state function of a general-equilibrium economy (Smith & Foley 2008).* Price formation is cast as force balance for quasi-linear economies. **[FORMAL-ONLY]** — [Smith & Foley 2008](https://wiki.santafe.edu/images/e/ec/Smith_&_Foley_2008.pdf). *Criticism:* an MPRA paper argues that their "entropy" cannot be entropy in the statistical-physics or information-theory sense — [MPRA 2159](https://mpra.ub.uni-muenchen.de/2159/1/MPRA_paper_2159.pdf)
- *"Thermal Macroeconomics" (Chater & MacKay, arXiv 2412.00886, v3 June 2025).* This is an axiomatic thermodynamics of aggregates in which economic entropy = "aggregate utility" and economic temperature = "inverse marginal aggregate utility of money". The paper derives money flow and trade between economies "in contact" without microfoundations. **[PREPRINT, FORMAL-ONLY: no data test stated in the abstract]** — [arXiv 2412.00886](https://arxiv.org/abs/2412.00886)
- *Saslow (Am. J. Phys. 67:1239, 1999), "An economic analogy to thermodynamics".* A pedagogical analogy. **[FORMAL-ONLY]** **[UNVERIFIED-LINK]** — [doi 10.1119/1.19180](https://doi.org/10.1119/1.19180)
- *Main critique of energy/heat analogies.* Mirowski (1989) argues that neoclassical economics copied the energy concept without a matching conservation law. D. Wade Hands and D. A. Walker counter that Mirowski overstates both the influence and the "fatal flaw" — [CUP](https://www.cambridge.org/core/product/identifier/9780511559990/type/book); [Walker, EJ 1991](https://econpapers.repec.org/RePEc:ecj:econjl:v:101:y:1991:i:406:p:615-31); [Mirowski 1993 reflection](https://hope.econ.duke.edu/node/1660)
- *Critique of conservation-based kinetic models.* Gallegati, Keen, Lux & Ormerod (Physica A 370:1–6, 2006) argue that the models assume money or income is conserved in exchange, whereas in industrial economies income is created by production. They also criticise weak statistics and claims of "universality". There is a reply literature: Di Matteo's EPJ B editorial, and arXiv physics/0606002 — [RePEc](https://econpapers.repec.org/RePEc:eee:phsmap:v:370:y:2006:i:1:p:1-6); [Response arXiv physics/0606002](https://arxiv.org/abs/physics/0606002v3); [Di Matteo editorial](https://tdm.sites.er.kcl.ac.uk/Articoli_web/My%20articles/2007/editorial_EPJB.pdf)

### Inferences
- If the project wants a "temperature" with economic meaning, the defensible choice is T = mean money or income per agent within a node class, measured from tax or census binned distributions. Its validated domain is the bulk (bottom ~97%) only. Upper-tail dynamics need a separate multiplicative/random-growth mechanism (see Q4).
- "Market temperature" adds nothing beyond realized volatility. Use realized volatility directly and say so.
- Entropy mappings are currently not measurable from data in any agreed way. Treat them as [FORMAL-ONLY].

### Gaps
- I did not find a published, out-of-sample validation of Kleinert–Chen temperature as a crash predictor.
- I did not search for Chakrabarti et al.'s book *Econophysics of Income and Wealth Distributions* (CUP 2013) directly, so its fitted parameter tables are not cited here.
- I found no data-based estimate of "economic entropy production".

---

## Q3. Viscosity, density, velocity, compressibility, inertia, Reynolds number/turbulence, sources and sinks

### Takeaway
The best-measured "transport coefficients" come from market microstructure. Price impact (Kyle λ, or the square-root law Δp ∝ σ·√(Q/V)) is a robust, data-validated resistance/compressibility coefficient. At the aggregate level, Gabaix–Koijen's multiplier M ≈ 5 measures how "compressible" equity prices are to flows. Money velocity has a microscopic definition as the mean inverse holding time, but the kinetic-model version was tested only by simulation. Turbulence (Ghashghaie 1996) was rejected quantitatively within months: price-change spectra are flat rather than f^(-5/3)-like, and the stochastic structure differs. Only "intermittency" survives as a shared qualitative feature.

### Cited Findings
**Catalogue entry: VISCOSITY / FRICTION / RESISTANCE (liquidity, market depth, impact)**
- *Kyle λ (1985)* is the linear price impact per unit of signed order flow. It is measured as the slope of a regression of price change on signed order flow. **[UNVERIFIED-LINK; standard]** — [Kyle, Econometrica 53(6):1315 (1985)](https://doi.org/10.2307/1913210)
- *The square-root impact law:* the average price change over a metaorder of size Q is ≈ Y·σ_daily·√(Q/V_daily), with an exponent typically ≈ 0.5 across studies. Tóth et al. (PRX 1:021006, 2011) explain it through a V-shaped latent supply/demand profile, where liquidity vanishes locally near the price. This makes marginal impact diverge for small volumes, which **Kyle's linear model does not capture**. **[DATA-TESTED: robust, from proprietary metaorder data]** — [arXiv 1105.1694](https://www.arxiv.org/abs/1105.1694v3); [DOAJ/PRX](https://doaj.org/article/aa335a8de8954ff386b6bb094d176225)
  - *A genuinely continuum (reaction–diffusion PDE) model of the latent order book* reproduces square-root impact: Mastromatteo, Tóth & Bouchaud — [arXiv 1403.3571](https://arxiv.org/pdf/1403.3571); Donier, Bonart, Mastromatteo & Bouchaud, "A fully consistent, minimal model for non-linear market impact" — [arXiv 1412.0141](https://ar5iv.arxiv.org/html/1412.0141). This is the closest thing in finance to a validated diffusion-equation transport model with an economically meaningful diffusion coefficient.
  - *Caveat (from the paper):* studies differ in how impact is defined and measured.
- *Amihud illiquidity (|return| / dollar volume)* is a low-frequency viscosity proxy that can be computed from daily data. **[UNVERIFIED-LINK]** — [Amihud, J. Financial Markets 5:31 (2002)](https://doi.org/10.1016/S1386-4181(01)00024-6)
- *Friction in capital flows between countries:* information distance (Portes–Rey) and institutions (Alfaro et al.) act as edge resistances (see Q1) — [NBER w7336](https://www.nber.org/papers/w7336); [NBER W11901](https://www.nber.org/papers/W11901)
- *Viscosity = output volatility* (money-velocity Navier–Stokes model) and *viscosity = market friction costs* (Choi). **[PREPRINT/unreviewed]** — [ResearchGate](https://www.researchgate.net/publication/376956904_A_dynamic_model_for_money_velocity_based_on_Navier-Stokes_Equations_of_fluid_motion); [SSRN Choi](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6484760)

**Catalogue entry: COMPRESSIBILITY (price response to inflows)**
- *The Gabaix–Koijen "Inelastic Markets Hypothesis":* the price-impact multiplier M ≈ 5. Buying $1 of the aggregate equity market raises its value by about $5, whereas the simplest efficient-markets answer is M = 0. An earlier draft gave a range of 3–8, and the impact appears long-lasting. Measurement uses Granular Instrumental Variables on flow data. The authors stress that it remains a "hypothesis" built on new methods and data. **[DATA-TESTED, single main study plus follow-ups]** — [NBER w28967](https://www.nber.org/papers/w28967); [NBER PDF](https://www.nber.org/system/files/working_papers/w28967/w28967.pdf); Bouchaud's discussion — [arXiv 2108.00242](https://www.arxiv.org/abs/2108.00242)
- *Interpretation:* M is a bulk-modulus-like number for price-per-flow at the aggregate level. The square-root law gives the micro-level, nonlinear version.

**Catalogue entry: DENSITY**
- *Market capitalisation as mass/density* (Portes–Rey gravity mass; Choi density). **[gravity version DATA-TESTED]** — [NBER w7336](https://www.nber.org/papers/w7336)
- *Money per agent = temperature* in kinetic models. Here "density" and "temperature" are not separated, because money is the only conserved quantity — [arXiv 0905.1518](https://arxiv.org/pdf/0905.1518)

**Catalogue entry: VELOCITY (flow speed)**
- *Velocity of money = expectation of the reciprocal holding time* between transactions (Wang, Ding & Zhang, Physica A 324:665, 2003). In the basic Dragulescu–Yakovenko exchange, holding times are exponential (Poisson transfer). Heterogeneous saving rates or preferential spending produce power-law holding times. **No empirical test, because of a "lack of money-circulation data". Results are by simulation only.** **[MODEL-ONLY]** — [arXiv physics/0507147](https://arxiv.org/abs/physics/0507147); [IDEAS](https://ideas.repec.org/a/eee/phsmap/v324y2003i3p665-677.html); [arXiv physics/0507162](https://arxiv.org/abs/physics/0507162); [arXiv physics/0507149](https://arxiv.org/pdf/physics/0507149)
- *Macro velocity* V = PY/M (Fisher equation) is measured from GDP and money aggregates. This is the observable to calibrate against. (General background; no specific source fetched.)

**Catalogue entry: INERTIA / MOMENTUM**
- *Cross-sectional momentum:* past 3–12-month winners keep outperforming losers (Jegadeesh & Titman, J. Finance 48:65, 1993). This is an empirical "inertia" of returns, though not of capital mass. **[UNVERIFIED-LINK]** — [doi 10.1111/j.1540-6261.1993.tb04702.x](https://doi.org/10.1111/j.1540-6261.1993.tb04702.x)
- *Persistent flow impact* (Gabaix–Koijen) is another form of inertia: prices do not revert quickly after flows — [NBER w28967](https://www.nber.org/papers/w28967)

**Catalogue entry: REYNOLDS NUMBER / TURBULENCE**
- *Ghashghaie, Breymann, Peinke, Talkner & Dodge, "Turbulent cascades in foreign exchange markets", Nature 381:767 (1996).* They claim that the scale-dependent PDFs of FX price changes across time lags mirror velocity-increment PDFs across spatial scales, and they propose an "information cascade" analogous to the energy cascade. **[DATA-TESTED, then critiqued]** — [Nature 381:767](https://www.nature.com/articles/381767a0)
  - *Critique 1:* Arneodo, Bouchaud, Cont, Muzy, Potters & Sornette (arXiv cond-mat/9607120, 1996). The spectrum of price changes is **flat** (no autocorrelation), whereas turbulent velocity would scale like a power of frequency (their figure contrasts it with ω^{1/3} behaviour for the increments). They reject the analogy on its spectral signature — [arXiv cond-mat/9607120](https://arxiv.org/abs/cond-mat/9607120); [HAL](https://hal.archives-ouvertes.fr/hal-00126631)
  - *Critique 2:* Mantegna & Stanley, "Turbulence and financial markets" (Nature 383:587, 1996), using the S&P 500. Both systems show intermittency and non-Gaussian short-time statistics, but the "stochastic nature of the two processes is quantitatively quite different" — [arXiv cond-mat/9609290](https://arxiv.org/abs/cond-mat/9609290)
  - The Nature volume and page for Mantegna & Stanley (383:587) are **[UNVERIFIED-LINK]**.
- No accepted economic Reynolds number (ratio of inertial to viscous terms) was found in peer-reviewed work.

**Catalogue entry: SOURCES AND SINKS**
- Kinetic money models conserve money and so have no sources. Gallegati et al. (2006) criticise exactly this point: production creates income — [RePEc](https://econpapers.repec.org/RePEc:eee:phsmap:v:370:y:2006:i:1:p:1-6). The Yakovenko–Rosser review discusses debt and credit as a way to relax conservation (negative money balances) — [arXiv 0905.1518](https://arxiv.org/pdf/0905.1518)
- The MONIAC had explicit sources and sinks (taxes, savings and imports as leaks; investment, government spending and exports as injections) set by valves — [Wikipedia: Phillips Machine](https://en.wikipedia.org/wiki/Phillips_Machine)

### Inferences
- For "carrying capacity" or viscosity per node/edge, the best-grounded parameters are market-depth measures: Kyle λ, the square-root prefactor Y (order 1), or Amihud illiquidity. The equivalent aggregate compressibility is Gabaix–Koijen's M. All three can be estimated from data. The square-root law implies the flow–pressure relation is **nonlinear (concave)**, so a Newtonian (linear-viscosity) closure is empirically wrong at the micro level.
- The turbulence analogy should be presented as a cautionary example. Fat tails and intermittency are shared, but the cascade mechanism and spectral scaling are not.
- A model that conserves money is falsified for production economies unless it has explicit credit/production sources and tax/default sinks.

### Gaps
- No empirical estimate of an "economic Reynolds number" was found.
- Empirical money-holding-time or transaction-network velocity data (for example from payment systems) was not found in this session.
- Kyle (1985), Amihud (2002), Jegadeesh–Titman (1993) and Mantegna–Stanley's Nature pagination were not re-verified online.

---

## Q4. Hydrodynamic / kinetic limits for wealth and capital; Navier–Stokes-level economic models

### Takeaway
A rigorous kinetic theory exists: Boltzmann-type binary trades with a grazing/mean-field limit to a Fokker–Planck equation whose steady state is inverse-Gamma with a Pareto tail. The economics mainstream has an equivalent PDE system, the HJB plus Kolmogorov-forward mean-field-game models of Achdou–Han–Lasry–Lions–Moll. The data test that matters is negative for the simplest version. Gabaix–Lasry–Lions–Moll (2016) show that standard random-growth (Fokker–Planck) dynamics move top inequality an **order of magnitude too slowly** compared with US data. Explicit Navier–Stokes-level economic models exist only as recent, mostly unreviewed preprints.

### Cited Findings
- *Kinetic → Fokker–Planck wealth equation:* a Boltzmann-type binary trading model with risk, in a suitable asymptotic limit, gives a Fokker–Planck equation with a Pareto-tailed stationary state (Toscani and coauthors; Cordier–Pareschi–Toscani 2005; Düring–Matthes–Toscani 2008) — [Toscani lecture notes](https://bonetto.math.gatech.edu/teaching/3236-spring20/Toscani.pdf); [Degond, Liu & Ringhofer JSP 2014: inverse-Gamma/Pareto tail via Fokker–Planck](https://sites.math.duke.edu/~jliu/research/pdf/Degond_Liu_Ringhofer_JSP_2014.pdf); local Nash/mean-field-game wealth evolution — [arXiv 1307.1685](https://ar5iv.labs.arxiv.org/html/1307.1685). **[Mostly mathematical; fits to data are qualitative (Pareto exponent)]**
  - The monograph is Pareschi & Toscani, *Interacting Multiagent Systems: Kinetic Equations and Monte Carlo Methods* (OUP 2013). **[UNVERIFIED-LINK]**
- *Mean-field-game / continuous-time heterogeneous-agent macro:* the Aiyagari–Bewley–Huggett model recast as a PDE system (HJB for savings plus Kolmogorov-forward for the wealth density). Results include an analytic description of how the poor save and consume, closed-form two-type distributions, and uniqueness of the stationary equilibrium when the intertemporal elasticity of substitution is ≥ 1. Achdou, Han, Lasry, Lions & Moll, ReStud 89(1):45–86 (2022) — [NBER w23732](https://www.nber.org/papers/w23732); [Princeton](https://collaborate.princeton.edu/en/publications/income-and-wealth-distribution-in-macroeconomics-a-continuous-tim/)
- *Data test of the random-growth (Fokker–Planck) speed:* Gabaix, Lasry, Lions & Moll, Econometrica 84(6):2071–2111 (2016). Standard random-growth models produce transitions **far too slow** (an order of magnitude) to match the rise in US top income inequality. Matching requires scale dependence or high-growth "type dependence" (superstars). **[DATA-TESTED: the simple diffusion model fails on dynamics]** — [NBER w21363](https://www.nber.org/papers/w21363); [Princeton](https://collaborate.princeton.edu/en/publications/the-dynamics-of-inequality/); [Econometrica](https://econometricsociety.org/publications/econometrica/2016/11/01/dynamics-inequality)
- *Wealth condensation via a diffusion/mean-field model (Bouchaud & Mézard, Physica A 282:536, 2000).* Wealth follows multiplicative noise plus exchange; there is a Pareto tail, and condensation occurs when exchange is weak. **[UNVERIFIED-LINK]** — [arXiv cond-mat/0002374](https://arxiv.org/abs/cond-mat/0002374)
- *Explicit Navier–Stokes economic models (recent, unreviewed):*
  - Choi, "Capital as a Viscous Fluid" (Korean sudden stops). Incompressible NS: density = market cap, pressure = valuation multiples, viscosity = friction costs. Reported out-of-sample RMSE about 38% below a VAR. **[PREPRINT; read via snippet only]** — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6484760)
  - "Compressible Navier–Stokes Dynamics of Capital Flows" (Zenodo). Claims a "Capital Convergence Theorem". **[PREPRINT, FORMAL]** — [Zenodo 24559464](https://zenodo.org/records/24559464)
  - Liquidity-flow and systemic-risk NS model with 13 macro-financial parameters. **[PREPRINT]** — [arXiv 2507.05287](https://arxiv.org/abs/2507.05287)
  - Arizmendi's NS adaptation to macroeconomics. **[PREPRINT, FORMAL]** — [SSRN 5766223](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5766223)
- *Validated continuum model in finance:* the reaction–diffusion latent order book (Mastromatteo/Donier/Bouchaud) is the one continuum transport model whose prediction (square-root impact) matches data — [arXiv 1412.0141](https://ar5iv.arxiv.org/html/1412.0141)

### Inferences
- The kinetic → Fokker–Planck route is the rigorous "hydrodynamic limit" for wealth. Its macroscopic fields are a density in wealth space, not in physical or network space, so it does not by itself give a Navier–Stokes equation over firms, banks or regions. A network-transport model would need to combine (i) gravity-type conductances (Q1), (ii) Fokker–Planck within-node distributions, and (iii) nonlinear impact/compressibility laws (Q3).
- The GLLM (2016) result is a direct warning for any diffusion-based capital model. Calibrating diffusion and drift to cross-sectional distributions can give the right steady state but the wrong transition speed. Validation should test dynamics, not just stationary shapes.
- Every explicit Navier–Stokes economy paper found is a recent preprint. None has independent replication.

### Gaps
- I did not find a peer-reviewed paper that derives a full Navier–Stokes (momentum-conserving) equation for capital from agent dynamics and tests it.
- The original Düring–Matthes–Toscani (PRE 2008) and Cordier–Pareschi–Toscani (JSP 2005) papers were not fetched directly.

---

## Q5. Which mappings have been shown to fail against data, and why

### Takeaway
Documented failures:
- return/interest/MPK as a pressure that drives flows (Lucas paradox, UIP/Fama, Portes–Rey returns);
- the turbulence cascade analogy (spectral and stochastic mismatch);
- a single-temperature Boltzmann–Gibbs description of the whole distribution (it fails at the top tail);
- money conservation (contradicted by production and credit);
- Kyle-style linear impact, i.e. Newtonian viscosity (contradicted by the square-root law);
- simple random-growth diffusion for inequality dynamics (an order of magnitude too slow).

The common causes: frictions and institutions dominate potentials; markets are not conservative or closed; and microstructure is nonlinear and critical.

### Cited Findings
- Expected return / MPK potential fails to predict the direction of North→South capital flows (Lucas paradox). The institutional repair is contested — [NBER W11901](https://www.nber.org/papers/W11901); [EEJ 2012](https://link.springer.com/article/10.1057/eej.2012.8)
- The interest-differential potential has the wrong sign before 2008 and flips after it — [NBER w24342](https://www.nber.org/papers/w24342)
- Destination returns add nothing to the gravity fit for equity flows — [NBER w7336](https://www.nber.org/papers/w7336)
- The turbulence analogy fails on spectrum and on the quantitative stochastic structure — [arXiv cond-mat/9607120](https://arxiv.org/abs/cond-mat/9607120); [arXiv cond-mat/9609290](https://arxiv.org/abs/cond-mat/9609290)
- A single Boltzmann–Gibbs temperature fails for the top 1–3%, whose Pareto tail is volatile — [EPL 69:304](https://terpconnect.umd.edu/~yakovenk/papers/EPL-69-304-2005.pdf); [arXiv 0905.1518](https://arxiv.org/pdf/0905.1518)
- Conservation of income/money is unrealistic for industrial economies (Gallegati et al. 2006); a counter-response exists — [RePEc](https://econpapers.repec.org/RePEc:eee:phsmap:v:370:y:2006:i:1:p:1-6); [arXiv physics/0606002](https://arxiv.org/abs/physics/0606002v3)
- Linear (Kyle) impact misses the square-root singularity — [arXiv 1105.1694](https://www.arxiv.org/abs/1105.1694v3)
- Random-growth Fokker–Planck dynamics are too slow — [NBER w21363](https://www.nber.org/papers/w21363)
- Thermodynamic entropy mappings: Smith & Foley's "entropy" is disputed as not being true entropy — [MPRA 2159](https://mpra.ub.uni-muenchen.de/2159/1/MPRA_paper_2159.pdf). Mirowski's general critique of energy analogies is disputed by Hands and Walker — [Walker EJ 1991](https://econpapers.repec.org/RePEc:ecj:econjl:v:101:y:1991:i:406:p:615-31)
- Field-level critique: econophysics models often ignore economics literature and use weak statistics — [Gallegati et al. 2006](https://ideas.repec.org/a/eee/phsmap/v370y2006i1p1-6.html). Ormerod (2016) says econophysics still lacks influence with economists and policymakers — [EPJ ST 2016](https://link.springer.com/article/10.1140/epjst/e2016-60126-7)

### Inferences
- Mappings that survive data share a feature: they are **constitutive laws estimated directly from flow-and-price data** (gravity conductances, square-root impact, the inelastic multiplier, the exponential bulk with T = mean income). Mappings imported whole from physics (turbulent cascade, entropy, conserved energy) do not survive.
- For the project, the cleanest falsification tests are: (1) do bilateral flows follow gravity mass × conductance, with or without a pressure term? (2) does the flow–price response follow √Q or linear? (3) does the simulated wealth distribution move as fast as the observed one (the GLLM test), not just match the steady state?

### Gaps
- I found no systematic meta-review that scores fluid/thermo mappings against data. This catalogue is a synthesis, not a citation of such a review.
- Bouchaud's and Farmer's broader methodological critiques (for example Farmer & Foley 2009, Nature, "The economy needs agent-based modelling"; Bouchaud 2008, Nature, "Economics needs a scientific revolution") were not fetched in this session. **[UNVERIFIED]**

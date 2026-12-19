# Markov-switching fiscal policy rules and Markov-chain models of government spending/budget regimes

Verdict in one line: the literature estimates Markov switching in the *stance* of federal tax/deficit rules (response to debt), on US quarterly data, with regime durations of roughly 4-5 years for fiscal regimes. None of it models a month-to-month spending budget, and every mechanism is about debt stabilisation. Where I report a computed figure (durations = 1/(1-p_ii)) I say so. Primary PDFs for Davig-Leeper (2005 NBER WP 11212), Davig-Leeper (2009 NBER WP 15133), Bianchi-Ilut (NBER WP 20194), Chang-Kwak-Qiu (2021 WP), Chung-Davig-Leeper (JMCB 2007) and Favero-Monacelli (IGIER WP 282) were downloaded and read as text; tables quoted below come from those files.

## 1. What do the Markov-switching fiscal rules look like (regimes, coefficients, transition probabilities, durations)?

### Takeaway
All of these papers estimate two-regime (or three-regime) rules where the switching parameter is the response of taxes/primary surplus to lagged debt. "Active" fiscal = taxes do not respond to debt (or respond negatively); "passive" = taxes rise with debt by more than the interest rate. Estimated fiscal regimes last about 4-5 years each (computed from the transition matrices); regimes are persistent but not permanent.

### Cited Findings

**Davig & Leeper, "Fluctuating Macro Policies and the Fiscal Theory" (NBER WP 11212, 2005; NBER Macro Annual 2006, vol. 21)** — [NBER WP 11212](https://www.nber.org/papers/w11212.pdf)
- Rule (eq. 2): tau_t = g0(S) + gb(S)*b_{t-1} + gx(S)*x_t + gg(S)*g_t + sigma(S)*eps. tau = federal receipts net of transfers / GDP; b = market value of federal debt held by public / GDP (average of previous 4 quarters); x = output gap; g = federal consumption + investment / GDP. Quarterly US data, 1948:2-2004:1, federal government only. Maximum likelihood, Hamilton-filter hidden Markov chain. Two fiscal regimes; all fiscal coefficients and the variance switch together.
- Table 2 (tax rule, standard errors in parentheses in the paper): State 1: g0 = .0497, gb = .0136 (.0012), gx = .4596, gg = .2671, sigma^2 = 4.05e-5. State 2: g0 = .0385, gb = -.0094 (.0013), gx = .2754, gg = .6563, sigma^2 = 5.75e-5. Log-likelihood -765.279.
- Interpretation in the text: state 1 is passive (taxes respond to debt by more than the quarterly real interest rate), state 2 is active (taxes respond negatively to debt, as automatic stabilisers do when output falls). Active policy reacts strongly to government spending (gg .66, "by less than one-to-one"); passive reacts more weakly (gg .27). Taxes rise strongly with the output gap in both regimes.
- Table 3 fiscal transition matrix P^F = [[.9372, .0628], [.0520, .9480]]. Computed expected durations: passive 1/.0628 = 15.9 quarters = 4.0 years; active 1/.0520 = 19.2 quarters = 4.8 years.
- Monetary side (Table 1, 4 states): active alpha_pi = 1.3079 vs passive .5220; the paper states active regimes last about 15 quarters, the docile passive regime over 22, the volatile passive 11.6. Aggregated monetary matrix (eq. 3): [[.9505, .0495], [.0175, .9825]] (computed: active 20 quarters = 5.0 years, passive 57 quarters = 14.3 years).
- Joint 4-state matrix (eq. 4) diagonal entries .8908, .9011, .9208, .9314 (independent switching, P = P^M kron P^F).
- Davig-Leeper themselves say the fiscal rule is estimated outside a full model ("does not estimate the rules as parts of a fully specified model", footnote 8) and the paper itself notes there is "no widely accepted specification for fiscal policy".

**Davig & Leeper, "Monetary-Fiscal Policy Interactions and Fiscal Stimulus" (European Economic Review 55(2), 2011, 211-227; NBER WP 15133, 2009)** — [NBER WP 15133](https://www.nber.org/papers/w15133.pdf)
- Same rule form, re-estimated on 1949:Q1-2008:Q4 (fiscal sample ends one quarter earlier). Table 2: State 1: g0 .029, gb .071, gy .498, gg .409, sigma^2 4.25e-5. State 2: g0 .004, gb -.025, gy .324, gg 1.022, sigma^2 4.98e-5. Log-lik -820.76.
- Eq. (26): P^F = [[.94, .06], [.05, .95]]; aggregated P^M = [[.97, .03], [.01, .99]]. Computed durations: fiscal 16.7 and 20 quarters (4.2 and 5.0 years); monetary 33 and 100 quarters (8.3 and 25 years).
- Government purchases are NOT switching in this paper: log G_t = log G(1-rho) + rho log G_{t-1} + eps, rho = 0.9 estimated by detrending log real total government purchases, 1949:Q1-2009:Q1, one-s.d. shock raises purchases 1.5%. Steady-state purchases set at 20% of output. Only the tax rule switches; purchases are the exogenous driver. (This is the key structural point for the ABM: regimes govern how *taxes respond*, spending is a persistent AR(1).)
- Paper notes "substantial instability in fiscal policy, but greater stability in monetary policy behavior, an outcome also found by Favero and Monacelli (2005)."

**Chung, Davig & Leeper, "Monetary and Fiscal Policy Switching" (JMCB 39(4), 2007, 809-842; NBER WP 10362, 2004)** — [paper PDF](https://uva.theopenscholar.com/files/eric-leeper/files/chungdavigleeper_jmcb2007.pdf); [NBER WP 10362](https://www.nber.org/papers/w10362)
- Theory/calibration paper, not an estimation. Regime 1 = active monetary/passive fiscal (alpha_pi > 1 and 1/beta - gamma_b < 1); regime 2 = passive monetary/active fiscal (alpha_pi < 1, taxes exogenous: 1/beta - gamma_b > 1). Two-state Markov chain.
- Benchmark calibration is assumed, not estimated: p11 = p22 = 0.85. The paper itself says the implied duration is "briefer than seems realistic, but it makes the differences between regimes clear" (the extracted text garbles the number; 1/(1-.85) = 6.7 quarters, about 1.7 years - my computation). Figures 4-5 vary p11 and p22 to show sensitivity; expected duration formula E[d_j] = 1/(1-p_jj).
- Result: because agents put positive probability on the active-fiscal regime, a bond-financed tax cut always has wealth effects even in the Ricardian regime.

**Bianchi & Ilut, "Monetary/Fiscal Policy Mix and Agents' Beliefs" (Review of Economic Dynamics 2017; NBER WP 20194, 2014)** — [NBER WP 20194](https://www.nber.org/papers/w20194.pdf)
- Markov-switching DSGE (Bayesian), seven observables, sample 1954:Q4-2009:Q3. Three policy regimes: PM/AF (passive monetary, active fiscal; Regime 1), AM/AF (both active; Regime 2), AM/PF (active monetary, passive fiscal; Regime 3), plus two independent volatility regimes. PM/PF excluded deliberately. Agents know regime switches are possible.
- Table 2 posterior mode: tax response to debt gamma_b = 0 under PM/AF and AM/AF (restricted), 0.0609 (90% band .0375-.0955) under AM/PF. Taylor response to inflation: 0.4991 (PM) vs 2.7372 (AM). Transition matrix (restricted structure): H11 (stay in PM/AF) = 0.9622; H22 (stay in AM/AF) = 0.3502; H33 (stay in AM/PF) = 0.9945; H12 = 0.6236. Volatility regimes H11 = 0.9265, H22 = 0.7295.
- Computed durations (quarters): PM/AF 26.5 (6.6 years); AM/AF 1.5 (under 2 quarters, a transitory "both active" episode); AM/PF 182 (about 45 years). Paper text: the AM/PF regime is most persistent but ergodic probability of PM/AF is 0.74 versus 0.21 for AM/PF, because from AM/AF the chain moves to PM/AF, not back to AM/PF.
- Policy mix is noted as being determined by "the realized regime sequence, but also by the model dynamics", i.e. the transition matrix is partly pinned down by model structure. Government expenditure has a long-term component with persistence fixed at 0.99 (innovation s.d. 0.1%) and a short-term component (imposed restriction).
- Finding: fiscal authority was the leading authority in the 1960s and 1970s; the Volcker disinflation needed fiscal accommodation about two years later. Two years after Volcker, fiscal accommodation.

**Favero & Monacelli, "Fiscal Policy Rules and Regime (In)Stability: Evidence from the U.S." (IGIER WP 282, 2005)** — [IGIER WP 282](https://repec.unibocconi.it/igier/igi/wp/2005/282.pdf)
- Markov-switching regression of the primary deficit on a "debt-stabilizing deficit" d* (deficit consistent with constant debt/GDP given the interest-growth gap) and the output gap; quarterly data 1961:1-2002:4. Active regime = deficit responds destabilisingly/not to debt-stabilising deficit; passive = deficit moves with the debt-stabilising deficit.
- Dating (summarised in Davig-Leeper 2005 fn. 13 and the IGIER abstract): fiscal policy active 1961:1-1974:3, 1975:3-1995:1 and 2001:3-2002:4, passive otherwise (Davig-Leeper find more passive periods). Find regime instability in fiscal policy, more than in monetary policy. I did not find estimated transition probabilities in the text I searched (gap).

**Bianchi (2012), "Evolving Monetary/Fiscal Policy Mixes and Macroeconomic Performance" (Review of Economic Studies)**: not retrieved; Bianchi-Ilut reference it as the origin of the three-regime specification, with unrestricted regime nature ("see Bianchi (2012)"). No numbers verified (gap).

**Bohn (1998), QJE 113(3), 949-963** — [IDEAS](https://ideas.repec.org/a/oup/qjecon/v113y1998i3p949-963..html): fixed-coefficient benchmark: the primary surplus rises with the debt/GDP ratio after controlling for war spending and the cycle. The working-paper draft reports a debt coefficient of about 0.054 (1916-1995), I could not confirm the exact published figure. Useful as the no-switching reference value (about 5 cents of extra surplus per dollar of debt).

### Inferences
- For the ABM, the usable numbers are durations: fiscal-stance regimes in the US last on the order of 16-20 quarters (4-5 years). A monthly chain matching that would have p_stay of about 1 - 1/(12*4.5) = 0.98 per month.
- The 85% benchmark in Chung-Davig-Leeper is explicitly a pedagogical choice, not an estimate; the estimates (.94-.95 per quarter) are considerably more persistent.

### Gaps
- Bianchi (2012) estimates and Davig (2004, JME "Regime-switching debt and taxation") results not retrieved.
- Favero-Monacelli transition probabilities not found.

## 2. What drives switching, and does it need government debt?

### Takeaway
Yes: in every one of these papers the regime is defined by the tax/surplus response to *debt* (gamma_b, or equivalently the response relative to the interest rate, 1/beta - 1). The mechanism (fiscal theory of the price level, active versus passive) is meaningless without a stock of nominal government debt. The switching variable is a policy-stance parameter, estimated, not a causal driver.

### Cited Findings
- Passive fiscal = gamma_b exceeds the quarterly real interest rate so debt is mean-reverting; active fiscal = gamma_b below that threshold (zero or negative), i.e. the authority is not committed to stabilising debt — [Bianchi & Ilut, Section 2.2](https://www.nber.org/papers/w20194.pdf) (they cite a threshold of 1/beta - 1 = 0.0015 per quarter with their discount factor .9985); [Davig & Leeper 2005, Section 2.3](https://www.nber.org/papers/w11212.pdf) ("passive tax policy responds to debt by a coefficient that exceeds most estimates of the quarterly real interest rate").
- Under active fiscal policy the price level / inflation adjusts to equate the real value of debt to the present value of surpluses; shocks to transfers have wealth effects because agents expect no offsetting tax change — [Bianchi & Ilut](https://www.nber.org/papers/w20194.pdf); [Chang, Kwak & Qiu 2021](https://economics.indiana.edu/documents/papers/us-monetary-and-fiscal-policy-regime-changes-and-their-interactions.pdf).
- Chang-Kwak-Qiu Table 1 (1961:Q1-2014:Q2): fiscal rule coefficient on debt beta_b = 0.083 (dovish) vs 0.124 (hawkish); on output gap 0.342 vs 0.285; on spending -0.312 vs -0.031; fiscal factor threshold psi_f = -2.472; own-persistence of the fiscal regime factor a_ff = 0.719; the monetary factor responds to lagged fiscal factor with a_mf = 1.128, fiscal factor to lagged monetary only a_fm = 0.053. In the dovish regime tax revenue and government spending move in opposite directions and adjustment to the target is fast; in the hawkish regime only about 5% of the adjustment toward the target occurs per quarter.
- The fiscal rules are tax/surplus rules with spending (g) as a regressor, not spending rules: in Davig-Leeper the spending ratio g is exogenous and the coefficient gg says how far taxes follow spending ("some degree of pay-as-you-go spending") — [Davig & Leeper 2005, eq. 2 text](https://www.nber.org/papers/w11212.pdf).
- The underlying output-gap coefficient (gx about .28-.50) is the automatic-stabiliser response, which is not a regime in the political sense.

### Inferences
- Without debt (the ABM: no borrowing, treasury balance as buffer) there is no active/passive distinction in the Leeper sense. The closest analogue in the ABM is the response of the budget to the treasury balance (a stock), i.e. replace "debt" by "treasury balance" and the sign flips (a buffer, not a liability). That is an analogy I am drawing, not something any of these papers estimate.
- gg (taxes follow spending) is the only element resembling "budget arithmetic": a balanced-budget-ish rule (passive-like, gg up to 1.02 in D-L 2011 state 2). Spending being exogenous means these models give no support for a particular rule setting the *spending level*.

### Gaps
- None of these sources state what a fully non-borrowing government would imply; the analogy above is mine.

## 3. Markov-switching government spending processes and estimated persistence of fiscal shocks

### Takeaway
I found no source estimating a Markov-switching process for government spending itself (war/peace). What is estimated is a persistent AR(1) for purchases (rho about 0.9 quarterly, Davig-Leeper) or a two-component process (0.99 plus a short-run part, Bianchi-Ilut). War/peace regime handling in the literature is done with observed dummies/news series, not estimated Markov chains.

### Cited Findings
- Government purchases AR(1): rho = 0.9 (quarterly, 1949:Q1-2009:Q1), s.d. shock raises purchases 1.5% — [Davig & Leeper 2011/WP 15133, eq. 27 and Section 5](https://www.nber.org/papers/w15133.pdf).
- Bianchi-Ilut: long-term spending component persistence fixed at 0.99 with innovation s.d. 0.1% — [NBER WP 20194, Section 3.1](https://www.nber.org/papers/w20194.pdf). This is an imposed restriction, not an estimate.
- War-episode literature: Auray & Eyquem (2017) "Episodes of War and Peace in an Estimated Open Economy Model" use a war dummy with a perfectly observed state, and say it is not strictly a Markov-switching estimation — reported via search snippet; [HAL](https://halshs.archives-ouvertes.fr/halshs-01467219v1/file/1708.pdf), not read in full. A 2013 LSU working paper estimates a Markov-switching version of the Barro-Redlick regression using Ramey's defense news variable and notes Ramey (2011) finds defense spending accounts for almost all spending volatility — [LSU WP 13-08](https://lsuonline.lsu.edu/business/economics/files/workingpapers/pap13_08.pdf), snippet only.
- Sims & Zha (AER 96(1), 2006) "Were There Regime Switches in US Monetary Policy?": regime switching is in the monetary rule (three main regimes) and error variances, not in a spending process — [Atlanta Fed WP 2004-14](https://www.atlantafed.org/research/publications/wp/2004/14). They also report that volatility switching (heteroskedasticity) is essential for fit (per Davig-Leeper's citation, WP 11212 Section 2.1).

### Inferences
- A Markov chain on a spending *level* would be new relative to this literature; the evidence supports persistent AR(1)-type spending with rho around 0.9 per quarter (computed monthly equivalent about 0.9^(1/3) = 0.965 if the shock is a smooth AR(1) and the same half-life applies; my conversion).
- War-peace dummies are observed, exogenous events, which a Markov chain would mimic only as a reduced-form.

### Gaps
- No primary-source numbers for Ramey (2011) / Ramey-Shapiro (1998) persistence or military-buildup regime durations; Sims-Zha do not cover spending. Not verified.

## 4. Criticisms and limits

### Takeaway
The regimes are statistically identified labels on a parameter vector, exogenous to the economy by assumption, estimated in single equations on one country's postwar data, and partly pinned by model structure rather than data. They do not explain why or when the switch occurs.

### Cited Findings
- Exogeneity: Chang, Kwak & Qiu criticise Davig-Leeper for being "silent about a causal mechanism" linking regimes — the abstract states switching is fully driven by an exogenous chain; endogeneity of regime switching is found "strong and ubiquitous" in Chang, Choi & Park (2017, J. Econometrics) — [Chang-Kwak-Qiu](https://economics.indiana.edu/documents/papers/us-monetary-and-fiscal-policy-regime-changes-and-their-interactions.pdf); [Chang, Choi & Park 2017](https://economics.indiana.edu/research/publications/2017-a-new-approach-to-model-regime-switching.html).
- Davig-Leeper estimate the rule separately, not within a full model (fn. 8) and use only the federal government on postwar quarterly data — [WP 11212](https://www.nber.org/papers/w11212.pdf). They also report that the estimated switching in taxes is not just "active regimes identify downturns" — most recessions occur in active periods but two recessions (1990:3-1991:1, 2001:1-2001:4) fall in passive periods (from the text of Section 2.3).
- Bianchi-Ilut: estimated transition probabilities are "determined by the realized regime sequence, but also by the model dynamics"; they excluded PM/PF as a regime and restricted the transition matrix (three of nine entries free), noting a full matrix gave similar results but "involves two extra free parameters" — [NBER WP 20194](https://www.nber.org/papers/w20194.pdf).
- Regime dating differs between authors: Favero-Monacelli find fiscal active 1961:1-1974:3, 1975:3-1995:1, 2001:3-2002:4; Davig-Leeper find more passive periods — [WP 11212 fn. 13](https://www.nber.org/papers/w11212.pdf).
- Sims-Zha (2006) find that regime switching in monetary rules alone cannot explain the rise and fall of 1970s inflation — [Atlanta Fed](https://www.atlantafed.org/research/publications/wp/2004/14).
- Baseline persistence assumptions matter: C-D-L's 0.85 is only an illustrative choice; their own sensitivity figures show inflation responses depend heavily on p11, p22.

### Inferences
- The "evidence base" for a Markov chain is evidence of a few long US fiscal-stance episodes (1960s-70s, 1980s-90s, 2000s). With roughly 56-60 years of data and 4-5 year durations, there are only about a dozen regime spells — thin evidence for any transition probability.

### Gaps
- No systematic out-of-sample forecast evaluation of Markov-switching fiscal rules was found.

## 5. Endogenous regime switching

### Takeaway
Yes, an econometric literature exists. Chang, Choi & Park (2017) let the latent regime factor be correlated with the observed innovation; Chang, Kwak & Qiu apply it to US monetary and fiscal rules; Chang, Maih & Tan extend to DSGE. The trigger is a latent factor crossing a threshold, fed by past policy disturbances, not a stock-based state such as a treasury balance. I found no paper where the regime switches on a treasury balance or a breached budget rule, other than a related literature on threshold/state-dependent fiscal rules that I did not review.

### Cited Findings
- Chang, Choi & Park (2017, J. Econometrics), "A new approach to model regime switching": regime driven by a latent AR factor correlated with the innovation of the observed series; reduces to conventional Markov switching if the correlation is zero; endogeneity found strong in mean and volatility models — [Indiana Univ. listing](https://economics.indiana.edu/research/publications/2017-a-new-approach-to-model-regime-switching.html).
- Chang, Kwak & Qiu (2021 WP, Indiana/IWH): policy regime s_t = 1{w_t >= psi}, with latent w_t = alpha*w_{t-1} + v_t (eq. in Section 2), feedback corr(u_t, v_{t+1}) = rho; sample 1961:Q1-2014:Q2; regime is hawkish if the factor is above the threshold. Estimates: psi_m = .611, psi_f = -2.472 (fiscal), a_ff = 0.719, rho_{vf,uf} = 0.175 (past fiscal disturbance moves the fiscal factor; small), rho_{vm,um} = 0.863, rho_{vf,um} = 0.718 (past monetary disturbance moves both regimes), correlation of regime-factor innovations rho_{vm,vf} = 0.930. Paper says the central bank responds less aggressively to inflation when the fiscal authority pays less attention to debt, and vice versa — [paper](https://economics.indiana.edu/documents/papers/us-monetary-and-fiscal-policy-regime-changes-and-their-interactions.pdf). Table 2 of the paper relates the factors to observables (inflation, interest payments, debt, spending); I read only the headline of that table.
- Chang, Maih & Tan: DSGE version; ignoring endogeneity biases parameter estimates (abstract summarised via search result; not read in full).

### Inferences
- The closest published template to "budget regime depends on state of the treasury" would be to put the treasury balance (or a deficit-rule breach) into the latent factor w_t. That is a modelling choice, not an estimated result from this literature. The estimated persistence of w_f (0.72 quarterly) implies a half-life of about 2 quarters for the factor itself, but regimes last longer because of the threshold; I have not verified durations in that paper.

### Gaps
- Regime durations or transition probabilities implied by Chang-Kwak-Qiu were not found in the pages read.
- No paper found with regime switching triggered by a treasury balance or rule breach (searches on "fiscal rule breached regime switch" were not run separately; limited to ~15 tool calls).
- Related literatures (state-dependent fiscal multipliers, fiscal-rule compliance in EU/Maastricht settings) were not covered.

## Overall assessment for the ABM (inference, not cited)
- Markov switching captures slow political/fiscal-stance changes at multi-year horizons, where durations of 4-5 years per fiscal regime are estimated. It does not capture monthly budget arithmetic; all the papers hold spending a smooth exogenous AR(1) (rho about 0.9 per quarter) and switch the *tax response to debt*.
- A Markov chain on a monthly spending level would be reduced-form without empirical support from these papers. If a chain is used, the defensible parameterisation is: regime persistence about 0.98 per month (4-5 year duration) with a regime-dependent response to the treasury balance, not to debt, and an AR(1) for the spending level.

# Government spending and budget rules in macro ABMs and SFC models

Context: the target model has a government that cannot borrow, and its budget is the trailing 12-month mean of tax intake, so the treasury hoards cash when revenue grows. Below, each model's rule is given with parameters, whether the government can borrow, and what keeps the money balance from drifting. Papers were read as full text (PDF) unless marked "not verified".

## Keynes+Schumpeter (Dosi, Fagiolo, Roventini 2010; Dosi, Fagiolo, Napoletano, Roventini 2013; Dosi, Fagiolo, Napoletano, Roventini, Treibich 2015)

### Takeaway
In K+S there is no discretionary government spending. The public sector only taxes (10% of profits in the benchmark) and pays unemployment benefits equal to 40% of the current wage. Both rates are fixed, so the deficit floats freely. The 2015 paper adds SGP-style and Fiscal Compact-style caps that cut unemployment benefits when the deficit is too large. In every version the government can borrow, via bonds bought by banks and, as a backstop, the central bank.

### Cited Findings
- Benchmark parameters (2013 and 2015 tables): tax rate tr = 0.10, unemployment subsidy rate phi = 0.40. Other policy parameters: target interest rate 0.025, target inflation 0.02, fiscal-rule deficit cap 0.03, fixed LLR bond rate 0.01 — [Dosi et al. 2015 JEDC, working paper version, parameter table](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf); the 2013 paper's table has the same tr = 0.10 and phi = 0.40 — [Dosi et al. 2013 working paper](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2012-06.pdf)
- Benefit rule: w^u_t = phi * w_t, phi in [0,1]. Total benefits are G_t = w^u_t * (L^S - L^D_t), with fixed labour supply L^S. Consumption is C_t = w_t * L^D_t + G_t (eqs. 9-10) — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- Taxes are paid by firms and banks on profits at the fixed rate tr. Public expenditure is debt service (rBonds * Bonds_{t-1}), bank bailouts and unemployment subsidies. Deficit: Def_t = Debtcost_t + Gbailout_t + G_t - Tax_t (eq. 11) — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- Financing: "If Def_t > 0, the Government has to issue new bonds", bought by banks in proportion to their share of credit supply (using only net profits). If banks cannot absorb them the Central Bank buys the rest. If Def_t < 0 the surplus repays debt. So the government borrows, and it is a borrower with a central-bank backstop — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- Benchmark closure: tax and subsidy rates fixed throughout, so they act as automatic stabilisers and the deficit is free to fluctuate — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- 3%-deficit rule (SGP): Def_t <= defrule * GDP_{t-1}, defrule = 0.03. When binding, the government cuts unemployment subsidies (bank bailouts are served first). An SGP-with-escape-clause variant switches the rule off when output growth is negative — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- Debt-reduction rule (Fiscal Compact style): if Debt/GDP > 0.60, the required balance is Def_t = -0.05 * (Debt_{t-1}/GDP_{t-1} - 0.60), i.e. close 1/20 of the excess per year. The binding limit is the minimum of the 3% rule and this surplus requirement, so the debt rule always prevails. Subsidies are cut to comply — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- Lender of last resort variant: central bank holds the sovereign bond rate at r_bonds = 0.01. Bond rate is r_bonds = (1+mu_bonds) r with -1 < mu_bonds < 0 in the base model — [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf)
- Result: rules mimicking SGP and the Fiscal Compact depress the economy without improving public finances, even with escape clauses; unconstrained countercyclical fiscal policy plus employment-targeting monetary policy works best — [Dosi et al. 2015 summary](https://econpapers.repec.org/RePEc:eee:dyncon:v:52:y:2015:i:c:p:166-189)
- 2013 paper fiscal experiments were run "under conditions on average of balanced-budget of government finances", with tax on profits and unemployment-subsidy rates varied between 0.15 and 0.90 across mark-up scenarios 0.10, 0.20, 0.40. Taxes are on profits (or wages and profits), subsidy is a fraction of the market wage — [Dosi et al. 2013](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2012-06.pdf)
- A survey states that in Dosi, Fagiolo, Roventini (2010) raising the replacement rate has a sizable positive effect on productivity and output, and that more generous benefits mitigate volatility — [Assenza et al. 2017](https://www.tse-fr.eu/sites/default/files/TSE/documents/doc/by/assenza_fiscal_policy_matter.pdf)

### Inferences
- K+S has no spending rule to copy. Its only money-balance mechanism is that benefits and taxes are both proportional to activity, with a fixed 10%/40% pair, plus an externally funded deficit.
- The 2015 caps are the only "budget constraint": they cut benefits (the sole discretionary item) when deficit/GDP exceeds 3%. This is a cap on deficit, not a rule for what to do with a surplus.
- The 2013 "balanced on average" claim seems to rest on the benefit/tax closure itself, not on an explicit controller (not verified in the text).

### Gaps
- The 2010 JEDC paper ("Schumpeter meeting Keynes") was not retrievable; its tax and benefit values were not read directly. Only the 2013 and 2015 tables were checked.
- The 2015 paper's appendix may specify how bonds are priced and how banks' bond purchases are bounded beyond the text above; not checked.

## Eurace (Cincotti, Raberto, Teglio; Teglio, Mazzocchetti, Ponta, Raberto, Cincotti 2015/2019)

### Takeaway
Eurace is the only model found with a tax rate that is explicitly adjusted to a deficit target. Every January the government raises or cuts the corporate, VAT and labour tax rates by 5% (of the rate) depending on the deficit/GDP ratio, with a 3% target (SGP scenario) or a debt target of 60% (Fiscal Compact scenario). Spending is not controlled by a rule: public employment is a fixed share of households (0.2), the public wage tracks the private wage, and benefit and transfer rates are fixed. The government borrows by issuing perpetuity bonds bought by households, with optional central bank buying.

### Cited Findings
- SGP scenario: yearly deficit/GDP target 3%. At the start of each year the government sets corporate tax, VAT and labour tax together: (1) deficit/GDP > 3% means all tax rates rise 5%; (2) ratio negative (surplus) means tax rates fall 5%; (3) ratio between 0 and 3% leaves rates unchanged — [Teglio et al. 2015, Universitat Jaume I WP 2015/07](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Fiscal Compact scenario: debt/GDP target 60%, with debt equal to the value of outstanding bonds. If debt/GDP < 60%: deficit > 0 means tax rates +5%, deficit < 0 means tax rates -5%. If debt/GDP > 60%: ET = (Debt/GDP - 0.6)/20. Tax rates rise 5% if deficit/GDP > ET and fall otherwise, and the government repurchases bonds in the secondary market for a value ET if its payment account is positive — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Escape clause (U): if last year's average unemployment or current unemployment exceeds 10%, tax rates are left unchanged. Fiscal accommodation (FA): when unemployment > 10%, monthly tax cuts equal to 1/12 of the 5% yearly change. Quantitative easing (QE): when unemployment > 10% the central bank buys n_G/10/240 bonds per day (10% of the outstanding stock per month) — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Revenue: taxes on corporate earnings, consumption (VAT), capital income (dividends and bond coupons) and labour income (wages and unemployment benefits), collected monthly; rates revised yearly — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Spending: labour cost of public employees, unemployment benefits, transfers and bond coupons. Public wage w_g = average private wage over the last 12 months. Public employees are a fixed fraction of the household population (parameter 0.2). Unemployment benefit = 0.7 of the last salary. Transfer payment = 0.5 of the average firm wage. Bonds pay a fixed nominal yearly rate r_G = 0.02 — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Financing: "On a monthly basis, if in short of liquidity, the government decides to issue new bonds", sold at a discount to market price and bought by households. Bonds are perpetuities with a monthly coupon. Initial public debt is calibrated so that, at 10% unemployment, debt/GDP is about 100% — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Outcomes over 25 years: with SGP+U, FC+U the deficit is about 3% of GDP and debt about 110% in the FC+U case. With the loosest policy (SGP base + U + QE + FA) debt exceeds 160% and deficit is near 7% of GDP; with FC base debt is about 120% and deficit 4.27% — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)
- Headline: budgetary rigour (SGP, Fiscal Compact) performs well only if combined with relief in bad times; strict targeting of deficit or debt irrespective of the cycle hurts — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf)

### Inferences
- The Eurace tax controller is a sign-based, stepwise controller: a fixed 5% proportional step per year in the direction of the deficit error. It stabilises the balance without needing to borrow less, and is directly transplantable to a no-borrowing government (target deficit 0, or an operational target on the cash balance).
- Eurace's spending side is "passive" (fixed headcount, wage indexed to private wage, benefit as share of last wage), so adjustment falls entirely on tax rates. The treasury cannot hoard under the SGP rule because a surplus triggers a 5% tax cut.
- The Eurace government borrows from households, so it is not a model of a government that cannot borrow.

### Gaps
- The Eurace@Unibi handbook chapter (Dawid et al.) and the Eurace documentation (Cincotti, Raberto, Teglio 2012) were not retrieved, so the Unibi variant's own rules are not reported. The rules above are for the Eurace (Genoa/Ponta/Raberto/Cincotti) version in the 2015 working paper.
- The exact figures in the paper's final published JEBO 2019 version may differ from the working-paper version read here.
- The values of the deficit and debt table (Table 6) were only read through the paper's narrative text.

## Caiani et al. (2016) benchmark AB-SFC model (JEDC 69, 375-408)

### Takeaway
There is no spending rule. The government employs a constant number of public servants (1,360), pays a dole of 40% of average wages, taxes at a flat 18%, and issues one-period bonds to cover whatever deficit results. The central bank buys any bonds banks do not take and returns its interest income to the government. Debt is unconstrained.

### Cited Findings
- The government hires a constant share of households, subject to a turnover rate theta; it pays unemployment benefits d_t to the unemployed, taxes income and profits at constant rates tau_i and tau_pi, and issues bonds b_t at fixed price p^b and interest i^b, with one-period maturity — [Caiani et al. 2016, author manuscript](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Joseph_Stiglitz/Agent%20based-stock%20flow.pdf)
- Budget identity (eq. 3.17): p^b * delta b_t = T_t + pi_CB,t - (sum of public wages + U_t * d_t) - i^b * p^b * b_{t-1}, with T_t the sum of household, consumption firm, capital firm and bank taxes — same source
- The Central Bank buys bonds not purchased by commercial banks; banks buy bonds with reserves in excess of target. The central bank's profit is the interest on bonds plus cash-advance interest, and is distributed to the government — same source
- Parameters: number of public servants Ng = 1,360 (constant); dole omega = 0.4 of average wages (tax-exempt); tax rate on households, consumption firms, capital firms and banks tau = 0.18 each; interest on bonds i^b = 0.0025; deposits 0.0025; firm loans 0.0075; 8,000 households, 100 consumption firms, 20 capital firms, 10 banks; initial unemployment 0.08 — same source (parameter table and appendix)
- The variation of government debt equals public wages, benefits and interest on past debt, minus tax revenue and central bank profit (appendix eq. A.37) — same source

### Inferences
- Caiani's government is a pure residual: spending (headcount x wage + benefits) is a function of exogenous counts and private wages, and the bond stock absorbs the difference. Money balance never "drifts" in the sense of cash because the central bank accommodates any deficit.
- Since public wages are paid per head, public spending scales with the private wage level, which is why spending tracks nominal growth without a rule.

### Gaps
- The paper has no deficit or debt target; I found none. A debt-to-GDP path in the steady state is imposed through the calibrated steady-state values in the paper's accounting matrices; the exact steady-state debt ratio was not extracted.
- The sensitivity analysis on fiscal parameters was not read.

## JAMEL, Mark-0, Lengnick 2013, CATS (Delli Gatti et al.), Assenza, Delli Gatti & Grazzini 2015

### Takeaway
Lengnick 2013 and Mark-0 have no government. The CATS model of Assenza, Delli Gatti and Grazzini (2015) has none in its benchmark; the 2017 extension (Assenza, Colzani, Delli Gatti, Grazzini) adds a government whose spending is constant, g times the wage times the number of workers (g from 0.01 to 0.2 in sensitivity), financed by a 6% wage tax, a 50% replacement rate, bonds sold to the bank, and an SGP-type feedback rule that cuts the replacement rate. JAMEL: not verified.

### Cited Findings
- Lengnick: the paper states it is a model "without a government or a central bank to generate only the generic properties of markets lacking any central policy maker", and "no state, central bank or monopolistic labor union is yet present in the model" — [Lengnick 2013 JEBO](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)
- Mark-0 (Gualdi, Tarzia, Zamponi, Bouchaud): the 2015 JEDC paper and the monetary-policy follow-up contain no government sector; the follow-up adds only a central bank deciding the interest rate and the bankruptcy threshold. A full-text search of both for "government", "fiscal" and "tax" found no fiscal block, except the remark that deposits can be "taxed by the banking sector" as a bail-in-style tax when f is not 1 — [Gualdi et al. tipping points](https://arxiv.org/pdf/1307.5319v2); [Gualdi et al. dark corners](https://arxiv.org/pdf/1501.00434)
- CATS 2017 extension, public sector: tax on wage income TA_t = t_w * w_t * N_t; spending G_t = g * w_t * N_W (g = per-worker spending in wage units, constant), allocated to C-firms in proportion to their share of household consumption, with the government visiting each firm first. Transfers are unemployment subsidies US_t = z * w_t * (N_W - N_t) and interest r * B_{t-1}. Deficit DEF_t = US_t + G_t + r*B_{t-1} - TA_t, with new bonds B_t - B_{t-1} = DEF_t sold only to the bank, which is forced by a portfolio constraint to buy them — [Assenza et al. 2017](https://www.tse-fr.eu/sites/default/files/TSE/documents/doc/by/assenza_fiscal_policy_matter.pdf)
- Surpluses are held as deposits at the bank, so net government debt can go negative (public sector accumulates assets). The risk-free rate r = 0.01 is exogenous, so no crowding out — same source
- Parameters: 1,000 workers, 100 C-firms, 20 K-firms, T = 3000 periods, 192 runs; scenario tax rate t_w = 6% and replacement rate z = 50%. Spending parameter sweep g from 0.01 to 0.2 — same source
- Emergent "balanced budget" property: with taxes and transfers only (no G), unemployment settles where average tax revenue equals unemployment subsidy. Toy model: TA = t_w*w*(1-u)*N_W and US = z*w*u*N_W give a balanced-budget unemployment rate u* = t_w/(t_w + z). With constant spending: u*_G = (t_w - g)/(t_w + z). The balance holds only for g < about 0.06; beyond that GDP falls — same source
- SGP-style rule in CATS 2017: if deficit/GDP exceeds ceiling d-hat (swept 0.01 to 0.2, with t=6%, z=50%, g=0) the government cuts the replacement rate to bring the deficit back to the ceiling. With interest payments the balanced-budget property no longer holds: there is a deficit for most thresholds, while the primary balance shows a surplus. SGP is contractionary for thresholds below about 8% — same source
- JAMEL: a search returned only the Seppecher paper abstract ("Jamel, a Java Agent-based MacroEconomic Laboratory") and the Seppecher-Salle deleveraging paper; neither result described a government sector — [Seppecher HAL abstract](https://halshs.archives-ouvertes.fr/halshs-00697225)
- Aside (not JAMEL): a separate monetary-regime ABM (Peters, Neuberger et al.) states the government "has no debt restrictions", can bail out banks "with any amount", and has "no liquidity limit", and says this makes it not stock-flow consistent. Its unemployment benefit is tax-exempt at half the fixed wage — [Peters et al. 2022](https://arxiv.org/pdf/2205.00752)

### Inferences
- CATS 2017 gives the clearest "emergent balance" mechanism usable without borrowing: because tax revenue falls and benefits rise with unemployment, the economy self-selects an unemployment rate at which the budget balances, as long as spending parameters are low. This works as a negative feedback through the labour market, not through a controller.
- The same paper also shows that a feedback rule on the benefit (replacement rate) is a workable cap.

### Gaps
- JAMEL: I did not retrieve its model documentation or source, so I cannot say whether it has a state sector. Do not assume.
- The original Assenza, Delli Gatti, Grazzini (2015, JEDC 50) paper was not read directly. The claim that its benchmark has no public sector rests on the 2017 paper, which calls model 0 "the model without public sector" (t_w = z = g = 0).
- The Delli Gatti et al. (CATS) 2018 chapter returned HTTP 403.
- Mark-0 negative result is based on keyword search of the two papers, not a close reading of every section.

## Godley and Lavoie SFC models (SIM, PC)

### Takeaway
In SIM, government spending G is exogenous and the stock of money changes by G minus taxes until taxes catch up, so the steady state is Y* = G/theta. There is no feedback from the money stock to spending: stability comes from the tax rate being proportional to income, so the money stock converges. In the Godley-Lavoie 2007 Levy paper, spending is either the residual g = y - x that fills the gap to full employment or follows a fiscal reaction function (growth of g tied to inflation). Government debt is allowed, and it converges to a ratio of GDP.

### Cited Findings
- SIM: government spending G_d is a scenario variable (20 in period 0). Tax demand T_d = theta * N_s * W (tax rate times wage bill). Money stock change: delta H_s = G_d - T_d. Steady state: Y* = G/theta, C* = G(1-theta)/theta, target household wealth H_h* = alpha_3 * G(1-theta)/theta. Default run converges in about 40 periods to income of 100. The change in the government's money stock is demand minus tax, so the money stock stops changing when T = G — [MacroStat SIM documentation](https://macrostat.readthedocs.io/en/stable/models/GL06/GL06SIM.html); the same page documents the analytic solution N_d = (alpha_2 H_h(t-1) + G_d)/(W(1 - alpha_1(1-theta)))
- Fiscal-policy SFC model (Godley and Lavoie 2007, Levy WP 494): taxes T = theta*(Y + r*V_{-1}), theta = 25% in the base run; government outlays GT = G + r*DG_{-1}; DEFICIT = GT - T; GD = GD_{-1} + DEFICIT. Pure government spending is the residual g = y - x (spending fills the gap between potential output and private spending), and the base run requires pure government spending at 25.9% of GDP, nominal deficit 1.8%, primary deficit 0.6%, real deficit 1.0% of GDP (gr = 2.5%, inflation 2%, nominal interest 3%) — [Godley and Lavoie 2007, Levy WP 494](https://levyinstitute.org/wp-content/uploads/2024/02/wp_494.pdf)
- With no inflation and g_r = (1-theta)*r_r, the steady state government debt ratio is gd/y = theta (eq. 23') — same source. Steady-state debt/GDP is determined by tax rate, growth and the private sector's saving behaviour, not by a target
- Fiscal reaction function (section 2): g = g_{-1}(1 + gr_G) with gr_G = gr - beta1 * delta pi_{-1} - beta2 * (pi_{-1} - pi_T). Real spending growth is anchored on potential growth gr and reduced when lagged inflation rises or is above target. This is the Godley-Lavoie analogue of a Taylor rule, with a one-period lag — same source
- The authors state that "a particular level of government expenditure relative to tax rates, and also relative to GDP, is essential" for stable growth at full employment, and that deficit targets of the Maastricht type lack a clear rationale — same source

### Inferences
- The mechanism that keeps the money stock stable in SIM is a first-order stock-flow adjustment: taxes are a fixed fraction of income, so if G is fixed, income rises until T = G. The tax-to-spending gap closes by itself. Surplus hoarding cannot continue because rising taxes (from rising income) do not exceed G at the fixed point.
- In growth models (PC, Levy WP), the government's money/debt stock grows with GDP and the ratio is stable. A fixed nominal G with a growing economy would produce a runaway surplus, so G has to grow with potential output: Godley-Lavoie make g follow gr (the natural growth rate) in the reaction function. This is the direct analogue of the user's problem, where a trailing mean of revenue lags growth.
- Without borrowing, the balanced-budget form of SIM (G = theta*Y at the steady state) makes the rule "spend what you tax" the fixed point; the dynamic question is what to do out of steady state.

### Gaps
- Model PC (Chapter 4 of Godley and Lavoie 2007) was not read directly; no source found for its government rule beyond the general SIM and Levy WP 494 framework. In Monetary Economics the government typically runs a deficit financed with bills (not verified here).
- Why SIM's money stock stabilises is stated by me as an inference from the equations; the MacroStat page does not show the derivation.

## Markov chains or regime switching for fiscal policy in macro ABMs

### Takeaway
I found no macro ABM that uses a Markov chain or regime-switching process for fiscal policy. State-dependence in ABMs emerges from the agents' interaction or from rules that switch on thresholds. Markov-switching fiscal rules exist in DSGE models.

### Cited Findings
- A search for agent-based macro models with Markov or regime-switching fiscal policy returned no ABM that does this. Hits were Markov-switching DSGE work (Davig and Leeper on active/passive fiscal and monetary regimes; Morelli, two-agent New Keynesian) and one ABM paper (Amendola and Pereira) estimating state-dependent fiscal multipliers, without confirmation of a Markov component — [search results, e.g. CEIS Tor Vergata RP606](https://ceistorvergata.it/public/files/Research_Papers/RP606.pdf); [Davig and Leeper NBER w11212](https://www.nber.org/papers/w11212.pdf)
- Threshold switches exist in the ABMs above, and are the closest analogue to regime switching: the Eurace escape clause (rule off when unemployment > 10%), the K+S escape clause (rule off when output growth < 0), and the CATS SGP rule (benefit cut only when deficit/GDP > ceiling) — [Teglio et al. 2015](https://www.doctreballeco.uji.es/wpficheros/Teglio_et_al_07_2015.pdf); [Dosi et al. 2015](https://ife.eco/ofce/pdf/dtravail/WP2014-05.pdf); [Assenza et al. 2017](https://www.tse-fr.eu/sites/default/files/TSE/documents/doc/by/assenza_fiscal_policy_matter.pdf)

### Inferences
- If a Markov chain is used for fiscal policy in the target model, it would be novel relative to this literature, and the closest defensible precedent is the threshold escape-clause switch (state set by unemployment or growth, not by exogenous transition probabilities).

### Gaps
- The search was a single query plus the model papers read; a systematic review (e.g. of the Amendola-Pereira paper or other 2020s ABMs) was not done. "None found" does not prove none exists.

## Synthesis for a model whose government cannot borrow (inferences only)

The following is my reading of the above, not a cited finding.
- No surveyed ABM keeps the government on a no-borrowing constraint. Eurace, K+S, Caiani and CATS all let the government issue bonds, with a central bank backstop in K+S and Caiani. Peters et al. let it spend without limit. Only the CATS 2017 SGP variant and the K+S 2015 rules actively restrict spending, and they restrict it by cutting benefits when deficit/GDP exceeds a ceiling.
- Three transplantable mechanisms. (1) Eurace's tax controller: yearly 5% step in the tax rate against a deficit error, which cuts taxes when a surplus appears and so prevents hoarding. (2) Godley-Lavoie's fiscal reaction: spending grows at potential growth rate gr, adjusted for a gap variable. This stops fixed spending lagging a growing economy. (3) CATS's emergent balance: benefits and taxes both proportional to activity so that unemployment self-adjusts to a balance (u* = t_w/(t_w+z)), valid only for low discretionary spending (g below about 0.06 in their units).
- The trailing 12-month mean of tax intake as a budget is a version of Godley-Lavoie's growth-anchored rule without the growth term. Any trailing mean lags revenue growth by roughly half the window, which would leave a persistent surplus when revenue grows. The cited models avoid this either by proportional rules (spending = share of wage bill, as in Caiani and CATS) or by closing the gap with a tax-rate controller (Eurace).

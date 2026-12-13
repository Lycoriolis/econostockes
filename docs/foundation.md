# Econostockes: research foundation

Date: 2026-11-14. Status: draft for approval. Nothing here has been simulated yet.

Throughout, statements are tagged where it matters:

- **[decided]** you said it.
- **[proposal]** my call, open to correction.
- **[literature]** taken from a cited paper. Most were read at abstract level only; see section 11.

## 1. Intent

A personal research project **[decided]** that studies how capital flows in a closed community,
using mathematics inspired by fluid dynamics (Navier–Stokes), and then searches over policy
parameters for an economy that is "dynamic" and "efficient". Research and thesis formulation come
first; simulation and optimisation follow.

Navier–Stokes is the inspiration, not the key element **[decided]**. The project borrows the
fluid way of thinking (flow, potential, capacity, regimes) and is free to use whatever container
and equations fit an economy best.

## 2. Goals, non-goals, anti-goals

**Goals**

1. A model of a closed economy as flow on a graph **[decided]**, described by fluid-like
   quantities: stock, flow, potential, circulation, and carrying capacity.
2. Policy parameters as explicit terms in that model: taxes, social welfare, inheritance, monopoly
   power, inflation, and the choice of economic system **[decided]**.
3. Working, measurable definitions of "dynamic" and "efficient".
4. A search procedure that finds good policy settings under those definitions.
5. An original contribution: flow regimes of an economy. Each market has a carrying capacity
   (*portance*) **[decided]**; the ratio of flow to capacity decides whether money stagnates,
   flows smoothly, or turns volatile, and policy moves the economy between these regimes.
   Deriving a formal viscosity from agent rules is an optional side track, not a requirement.

**Non-goals** **[proposal]**

- Forecasting or calibrating to a specific real country.
- Publication-grade rigour in the first pass. Proofs of convergence are out of scope.
- Financial-market microstructure (order books, asset pricing).

**Anti-goals** (what would make this a failure even if it runs)

- Fluid labels with no operational meaning. Every fluid quantity must have a definition that can
  be measured in the simulation and that could come out differently from what the analogy
  suggests. Carrying capacity qualifies: it is how much net flow a market absorbs per unit of
  price change.
- An optimiser whose answer is baked into the definition of the objective. Results must be
  reported as trade-off curves and tested against changes in the objective.
- A pure-exchange model presented as an economy. Production must be in the model before any
  claim about efficiency or about economic systems.

## 3. What the literature already gives us

### 3.1 Gas-style exchange models

Agents trade like colliding molecules and money is conserved.

- No savings gives an exponential distribution. A Pareto tail needs heterogeneous saving
  propensity ([Patriarca et al.](https://arxiv.org/pdf/physics/0611245),
  [Chakraborti et al.](https://arxiv.org/pdf/0709.1543)).
- Overview of the field: [Greenberg & Gao, 2023](https://arxiv.org/abs/2309.12418).

### 3.2 Spontaneous concentration

- Yard-sale model: fair random trades alone drive wealth to one agent. With redistribution rate χ
  and wealth-attained advantage ζ there is a phase transition at ζ/χ = 1; above it a fraction
  1 − χ/ζ of all wealth is held by an oligarch
  ([Boghosian et al.](https://arxiv.org/abs/1511.00770v2),
  [transition paper](https://econpapers.repec.org/RePEc:eee:phsmap:v:497:y:2018:i:c:p:154-165)).
- [Bouchaud & Mézard](https://arxiv.org/abs/cond-mat/0002374): exchange plus multiplicative luck
  on a network; more exchange and more tax reduce concentration.

### 3.3 Existing fluid limits (both first-order)

- [Düring & Toscani, 2007](https://bduring.warwick.ac.uk/pdf/Economy_macro.pdf): density
  f(x, w, t) with wealth w in the role of velocity and "propensity to invest" x in the role of
  position. Result: Euler-type equations. The authors call the x–w link "largely formal".
- [Degond, Liu & Ringhofer, 2014](https://arxiv.org/abs/1307.1685): x is an "economic
  configuration" (geography, status, education); the local equilibrium is a Nash equilibrium.
  Result: two conservation laws for agent density and wealth density, Euler-like, no viscous
  terms. [Non-conservative extension](https://ar5iv.labs.arxiv.org/html/1403.7800).

Two targeted searches found no Navier–Stokes-level derivation for wealth. This is absence of
evidence, not proof of a gap.

### 3.4 Policy as force or control

- [Düring, Pareschi & Toscani](https://arxiv.org/abs/1803.02171): taxation–redistribution as
  optimal control minimising wealth variance; it changes the Pareto exponent.
- [Frøseth, 2026](https://arxiv.org/abs/2607.06153): flat wealth tax is a uniform drift that
  leaves the Gini unchanged; progressive tax is a confining potential; convergence speed is set
  by a spectral gap.

### 3.5 The economists' side

- Inheritance: [Benhabib, Bisin & Zhu](https://www.nyudri.org/research-index/2009/distributionwealth),
  death, bequests and estate tax, Pareto tail from capital-return risk.
- Coupled-PDE heterogeneous-agent models: [Achdou, Han, Lasry, Lions & Moll](https://benjaminmoll.com/HACT).
- Speed of inequality change: [Gabaix, Lasry, Lions & Moll](https://econpapers.repec.org/RePEc:cpr:ceprdp:11028).
- Reallocation and non-equilibrium: [Berman, Peters & Adamou](https://arxiv.org/abs/1605.05631).
- Inflation redistributes via nominal debt: [Doepke & Schneider](https://www.nber.org/papers/w12319.pdf).
- Optimal taxation: [Diamond & Saez](https://eml.berkeley.edu/~saez/diamond-saezJEP11full.pdf).

### 3.6 Production, classes, firms

- Kinetic model with production and saving: [Quevedo & Quimbay](https://arxiv.org/pdf/1903.00952v1).
- Closed, money-conserving economy where workers and capitalists self-organise:
  Wright's model, analysed in [Borba et al., 2024](https://arxiv.org/abs/2410.22369v2).
- Firms from increasing returns, realistic size distribution:
  [Axtell](https://www.brookings.edu/articles/the-emergence-of-firms-in-a-population-of-agents-local-increasing-returns-unstable-nash-equilibria-and-power-law-size-distributions/).
- Banks and debt in exchange models: [arXiv:2208.11003](https://arxiv.org/pdf/2208.11003).

### 3.7 Potential and circulation

- Flows on a network split into a gradient part (each node has a potential) and a circular part
  with no potential: [Kichikawa, Iyetomi et al.](https://link.springer.com/10.1007/s42001-019-00031-1),
  [bank-transfer data](https://arxiv.org/pdf/2007.14630).
- Gini as a functional the dynamics descend or ascend:
  [Cohen, 2024](https://arxiv.org/abs/2411.05696).
- Historical ancestor: the [Phillips Machine](https://en.wikipedia.org/wiki/Phillips_Machine),
  a hydraulic model of the UK economy, which could not represent prices or inflation.

### 3.8 Policy search

- Reinforcement learning for tax design: [AI Economist](https://arxiv.org/abs/2108.02755).
- Gradients through agent simulations: [differentiable ABMs](https://arxiv.org/pdf/2509.03303).

### 3.9 The critique to answer

[Gallegati, Keen, Lux & Ormerod, 2006](https://ideas.repec.org/a/eee/phsmap/v370y2006i1p1-6.html):
income is produced, not merely exchanged, so conservation-based exchange models misdescribe
industrial economies. This project answers it by including production from the first real model.

### 3.10 Graphs, capacity and volatility

- [Acemoglu, Carvalho, Ozdaglar & Tahbaz-Salehi, 2012](https://www.econometricsociety.org/publications/econometrica/2012/09/01/network-origins-aggregate-fluctuations):
  shocks to single sectors become economy-wide volatility only when some sectors are much more
  central suppliers than others. Sparseness of the network by itself does not matter. This is a
  direct test for the "dense graph" intuition: density may matter less than asymmetry.
- Bouchaud–Mézard (3.2) is the counterpart for inequality: more connections, less concentration.
- Market depth: in Kyle's model the price moves in proportion to net order flow, with a
  coefficient that falls as typical volume rises. Empirically the response is concave, the
  [square-root law](https://bouchaud.substack.com/p/the-square-root-law-of-market-impact).
  Depth is the existing, measurable name for carrying capacity.

## 4. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| T1 | Derive the viscous correction to the Euler-level models | Most original; may fail on infinite moments (section 9) | Kept, second |
| T2 | Agent simulation with production, classes, inheritance, inflation; map policy phase diagram; optimise | Safer, answers the policy questions; fluid quantities are measurements | Kept, first |
| T3 | T2 as ground truth, T1 as theory tested against it | Most work; results arrive even if T1 stalls | Chosen first, then revised |
| B | Postulate fluid equations and assign meanings | Fast but arbitrary | Rejected (anti-goal) |

**Revision, 2026-11-14.** With Navier–Stokes demoted to inspiration **[decided]**, the theory half
of T3 changes. The theory to test against the simulation is now the flow-regime picture on a
graph (sections 6.3 and 6.4). T1 remains as an optional side track.

## 5. Thesis

Revised 2026-11-17 **[decided]**, updated 2026-12-12 **[decided]** after stages 4b and 4c
(`docs/results/15-transport.md`, `docs/results/16-swing-returns-noise.md`) settled transport and
productivity returns, and aligned at Stage 8 (`docs/writeup.md`, `docs/results/17-founders.md`) on
2026-12-12. The original is kept below it. Sources: `docs/results/03-flows.md` section 7,
`docs/results/04-policies.md`, `docs/results/05-regimes.md` section 9, `docs/results/06-systems.md`
section 6, `docs/results/07-policy-search.md` section 7, `docs/results/15-transport.md` section 12,
`docs/results/16-swing-returns-noise.md` section 8, `docs/results/17-founders.md` section 7.

> A closed economy with production is a flow of capital on a graph of markets. Each kind of flow
> runs mostly downhill along its own potential: spending toward some markets, wages back from
> them, the two nearly cancelling edge by edge. In the present model the spending potential is
> set by how shoppers choose among neighbouring markets, so it follows each market's number of
> neighbours. Across markets, money moves as seepage with memory carried by cross-market jobs,
> with no overshoot large enough to detect. When productivity differs across markets, money flows
> into the more productive ones down a dip in the price-weighted spending potential: shoppers
> chase their lower prices, and the money settles into a standing pattern held by spending in and
> wages out. The coin-return gap is opened by that inflow and stays open. Whether capital flows
> down a return potential is untested, because nothing in the model moves capital by return;
> local founders comparing recent market returns see the gap only faintly, not well enough to
> chase it, leaving cross-market ownership as the test still to run.
>
> Each market turns the demand that reaches it partly into output and partly into price. Within a
> month all of it goes into price; over a year about two thirds becomes output, and almost none
> when firms cannot hire from neighbouring markets. A market's capacity is this response curve,
> not a single number, and its load alone does not predict its behaviour: where it sits in the
> graph and where its demand comes from matter too.
>
> Volatility comes from thin trade and from how strongly shoppers chase low prices. Across the
> loads tested there are no distinct stagnant, smooth or volatile ranges; a volatile regime under
> congestion remains a hypothesis, untested because no market in this model reached a binding
> capacity.
>
> Policy redistributes through one treasury: an income tax moves inequality strongly and costs
> employment, a wealth tax weakly, an estate tax undetectably at the rates tested. Across
> ownership systems, returns to scale, and soft-budget bailouts, every change is graded rather than
> separated into distinct phases (mobile, stratified, oligarchic); so far a sharp phase transition
> has been reproduced only in the simpler yard-sale exchange model.

Three research questions follow:

- **Q1.** Which policy combinations place the economy in which phase, if distinct phases exist
  in this model, and where are the boundaries? *(**Answered in stages 6–7:** no distinct phases
  appear across systems or policy dials; every change is graded.)*
- **Q2.** What is a market's response curve (how demand splits between price and output, and
  how fast), what sets it, and how does policy change it? Does a binding capacity, if added,
  produce a volatile regime? *(**First half answered in stage 5:** all price within a month, ~2/3
  output over a year; **binding-capacity half untested** as the model stands.)*
- **Q3.** Under stated definitions of "dynamic" and "efficient", what does the trade-off frontier
  look like, and how sensitive is it to those definitions? Mobility must be measured over one to
  six months (longer horizons are saturated in this model), and inequality at a fixed point of
  the monthly cycle. *(**Answered in stage 7:** real non-co-op output–mobility trade-off via
  income tax; co-op frontier mechanically near ≥ 0.84; invariant to 1–6 month mobility lags, with
  unemployment duration not built.)*

### Original thesis (2026-11-14), superseded

> A closed economy with production is a flow of capital on a graph of markets. The flow separates
> into a downhill part driven by a return potential and a circulating part. Each market has a
> carrying capacity, and the ratio of flow to capacity sets its regime: stagnant, smooth, or
> volatile. Policy acts by reshaping the potential, by pumping against it, by adding sources and
> sinks, and by changing capacities and connections. The balance between spontaneous
> concentration and these interventions produces distinct phases of the whole economy (mobile,
> stratified, oligarchic).

What happened to each part:

- *Downhill flow driven by a return potential, plus a circulating part.* Spending and wages each
  run downhill along a potential, but the potential follows the shopping rule and the graph, not
  returns; total flow barely circulates (stage 4). Tested for productivity returns in stage 4c,
  money follows lower prices via shoppers into a standing pattern while the return gap stays
  open, rather than flowing down a return potential until it closes.
- *A carrying capacity whose ratio to flow sets the regime.* No regimes in load over the loads
  reached; capacity is a response curve; the volatile end was not testable as the model stands
  (stage 5).
- *Policy reshapes the potential and pumps against it.* The treasury evens out money between
  markets but not the spending potential (stage 2b).
- *Distinct phases.* Tested in stages 6 and 7 (`06-systems.md`, `07-policy-search.md`): no distinct
  oligarchic, stratified, or mobile phase appears; every change is graded.

## 6. Mathematical skeleton

All of section 6 is **[proposal]** unless a citation is given. It is a starting formulation to be
checked, not a result.

### 6.1 Kinetic level

Agents carry wealth w ≥ 0 and a position x in economic space. The density f(x, w, t) obeys

    ∂f/∂t + ∂/∂x [ Φ(x, w) f ] = (1/τ) Q(f) + P(f) + S(f)

- Φ: how agents move in economic space (Düring–Toscani, Degond et al.).
- Q: change of wealth through trade and production. τ is the relaxation time; small τ means
  money circulates fast, the regime where a fluid description is justified **[literature]**.
- P: policy terms (section 7). S: sources and sinks (money creation, births, deaths).

Macroscopic fields: agent density ρ(x, t) = ∫ f dw and wealth density m(x, t) = ∫ w f dw.

**Choice of x**: a graph **[decided]**. Nodes are markets or sectors that hold stocks of money and
goods; edges are the channels money can flow along, each with a conductance. Agents and firms
sit on nodes. Monopoly power, barriers to entry and the Hodge decomposition all have a natural
home here. Left open **[proposal to settle in stage 2]**: how dense the graph is, whether it is
fixed or rewires as firms enter and exit, and whether a different container (a hypergraph for
many-party markets, or layered graphs for goods, labour and credit) fits better.

The continuous equation above is kept as the link to the existing literature. The working model
is its graph version: balances at nodes, flows on edges.

### 6.2 Homogeneous baseline

Ignoring x, the Bouchaud–Mézard mean-field model is

    dw = J (w̄ − w) dt + √2 σ w dW

with exchange rate J, luck strength σ and mean wealth w̄. Its stationary distribution has a Pareto
tail with exponent μ = 1 + J/σ² **[literature]**. Consequence **[my derivation, to verify]**: the
variance of wealth is finite only if μ > 2, that is J > σ². This is the concrete form of the
risk in section 9.

### 6.3 Potential and circulation

*Tested in stage 4 (`docs/results/03-flows.md`): the potential exists per flow type but follows the
shopping rule and the graph, not returns. Productivity deepens it through prices (stage 4c). Capital
flowing down a return gradient was not tested: no channel in the model moves capital by return. See
the revised thesis in section 5.*

Write the wealth flux between sectors as j = j_grad + j_circ, where j_grad = −M ∇V for a mobility
M and potential V, and j_circ is divergence-free.

- V is defined from expected return: capital runs downhill toward higher return.
- The share of flow that is circular, |j_circ| / |j|, is a measurable quantity and a candidate
  indicator of how much of the economy is a functioning loop rather than a one-way drain.

### 6.4 Carrying capacity and flow regimes

*Tested in stage 5 (`docs/results/05-regimes.md`): no regimes in load over the loads reached;
capacity is a response curve; the load number alone does not predict behaviour. See section 5.*

The idea is yours **[decided]**; the formalisation is a **[proposal]**.

- Each market i has a carrying capacity κ_i: the net flow it absorbs per unit of price change.
  It is measured in the simulation, not assumed.
- Each market has a load number R_i = |net flow into i| / κ_i, the counterpart of the Reynolds
  number in a pipe.
- Hypothesis to test: low R means money pools and velocity drops (stagnation); high R means
  prices swing (volatility); in between the market carries its flow smoothly. Whether the
  boundaries are sharp, and whether one number is enough, is an open result.
- Policy touches R from both sides: taxes, welfare and money creation change the flows;
  competition rules, entry barriers and the density of the graph change the capacities.
- Economy-wide volatility then depends on where high-load markets sit in the graph, which
  connects to the asymmetry result of Acemoglu et al. (3.10).

### 6.5 Optional: formal hydrodynamic levels

- **Euler level** (exists): close the moment equations with the local equilibrium of Q.
- **Navier–Stokes level** (side track T1): expand f = f_eq + τ f₁ + … and compute the first-order
  flux. If it exists, compare the resulting coefficient with the measured κ.

## 7. Policy parameters and how each enters

| Parameter | Enters as | Notes |
|---|---|---|
| Income / wealth tax | Drift −θ(w) w in wealth; shape of θ sets flat vs progressive | Flat alone does not change Gini (Frøseth) |
| Social welfare | Pump: tax revenue returned as transfers, lump-sum or targeted | Equals the χ of the yard-sale model in the simplest case |
| Inheritance | Death rate δ; estate split between heirs and the state at estate-tax rate b | Acts as a valve between generations |
| Monopoly power | Wealth-attained advantage ζ in exchange; later, increasing returns and entry barriers in the firm layer | Proxy first, mechanism later |
| Inflation | Money-creation rate g and an injection rule (who receives new money); requires prices and debt | Breaks money conservation: source term |
| Economic system | Ownership rule for firms (private, worker-owned, state), wage-setting rule, share of output allocated by market vs plan | Requires production layer |

## 8. Working definitions

**[proposal]**, and deliberately plural. The project reports a frontier, not a single score.

**Dynamic**

- D1, mobility: one minus the rank correlation of agents' wealth across a fixed horizon.
- D2, circulation: money velocity, and the circular share of flow from 6.3.
- D3, responsiveness: rate at which the distribution relaxes after a shock (spectral gap).
- D4, existence of a steady state at all (Berman–Peters–Adamou criterion).
- D5, flow regime: the share of markets, weighted by flow, that sit in the smooth range of the
  load number R (6.4). Price volatility is tracked alongside it.

**Efficient**

- E1, output per person (requires production).
- E2, welfare: an inequality-averse aggregate of consumption, with the aversion parameter
  reported as a free choice.
- E3, waste: output lost to policy frictions (evasion, distortion), once those are modelled.

Inequality (Gini, top shares, Pareto exponent) is tracked as a state variable, not as the
objective.

## 9. Risks

1. **Infinite moments** (side track T1 only). A derived viscosity depends on second-order
   statistics of wealth. With a Pareto tail of exponent μ ≤ 2 these diverge. The measured
   capacity κ does not have this problem.
2. **Capacity may not be one number.** Real price response to flow is concave (3.10), so κ may
   depend on the size of the flow. The load number R then needs a more careful definition.
3. **Model sprawl.** Six policy families plus production, debt and prices is a large model.
   Mitigated by staging (section 12).
4. **Objective bias.** Mitigated by reporting frontiers and sensitivity.
5. **Unverified novelty.** Before investing in T1, do a citation search forward from
   Düring–Toscani and Degond et al.

## 10. Open questions

1. What kind of graph: density, fixed or rewiring, single or layered? (6.1)
2. Is new money created by a bank layer with debt, or by a simple issuance rule?
3. How are prices formed: single good with one price level, or several goods?
4. Do agents optimise (Degond-style Nash equilibrium) or follow fixed rules?
5. Which economic systems are compared, and how is each encoded as rules?

## 11. What has not been reviewed

- Almost all sources were read as abstracts or excerpts. Only Düring–Toscani (pages 1–4) and
  Degond et al. (first two thirds) were read directly.
- Heterogeneous-agent monetary models (the economists' treatment of inflation and distribution).
- Electrical-circuit and stock-flow-consistent formalisms.
- The Cantillon effect in peer-reviewed form.
- Agent-based comparisons of economic systems (searches returned nothing usable).
- Estate-tax results in Benhabib–Bisin–Zhu were not confirmed from the text.

## 12. Stages

**[proposal]** Each stage ends with something checkable.

0. **Reading.** Full reads of the two fluid-limit papers, Bouchaud–Mézard, the yard-sale
   transition paper, Frøseth, Wright's model. Forward-citation search for T1 novelty.
1. **Reproduce baselines.** Exponential and Pareto distributions, yard-sale transition at ζ/χ = 1.
2. **Closed economy with production.** Classes, wages, a single good with a price, then taxes,
   welfare and inheritance.
3. **Money and inflation.** Money creation, debt, injection rule.
4. **Flow measurement.** Stocks, flows, potential, circulation and carrying capacity on the graph.
5. **Flow regimes.** Test the load-number hypothesis (6.4) against stage 4, and vary graph density
   and asymmetry. Side track: the formal viscous correction (6.5).
6. **Firms and systems.** Increasing returns, monopoly, ownership rules.
7. **Search.** Trade-off frontier over policy parameters.

Tools, language and code structure are left to the implementation plan.

# The fluid hypothesis: research audit and plan

Date: 2026-12-08. Status: for your approval. Nothing in the model, the experiments or the tests
was changed for this audit, and nothing will be built until you pick a direction.

You asked five things: why the fluid idea did not work well, whether it converges when scaled
up, what the model is actually close to, how realistic the simulation is (accepting that no
model is perfectly realistic), and for a plan before anything else is built. Section 1 gives
the short answers. Sections 2 to 6 give the evidence. Sections 7 and 8 are the plan, and
section 10 lists what is yours to decide.

What this rests on:

- the results documents `03` to `07` and `10` to `14`, and the code of the spending, hiring
  and migration rules in `src/econostockes/economy.py`;
- two throwaway probes run for this audit on the base model, 54 runs in all (section 9). They
  change nothing in the model and are not part of the test suite;
- 21 outside references (end of this document). Each was checked by search to exist and to
  say what is claimed of it here. None was read in full.

Labels:

- **tested**: measured in a results document (five seeds).
- **pilot**: measured by this audit's probes (three or four seeds, scratch scripts). Enough to
  plan on, not enough to publish.
- **derived**: follows from the model's rules by a few lines of algebra (appendix A).
- **mine**: my reading, not tested.
- **literature**: from a cited source.

## Addendum, later on 2026-12-08: what the design runs changed

You chose approach A. Three sets of throwaway runs were then made to size its experiments
(`docs/superpowers/specs/2026-12-08-money-transport-design.md`, section 2). They are **pilot**
(3 or 6 seeds, ring of 16 markets), and they change one answer below and sharpen another. The
text below is left as written and should be read with this note.

- **The base model does hold a second stock that reacts late.** Sections 3.4 and 4.3 say it
  has none beyond the one-month price swing. Coins still have no inertia, but jobs remember.
  Hiring favours rich employers, so when one market holds more money than its neighbour, the
  jobs that cross the border pile up on the richer side over a few months, and each sends a
  wage across every month it lasts.
- **The coefficient of 4.3 is the first-month value.** A money difference held in place is
  answered by a flow that grows. With shoppers ignoring prices, a pattern 8 markets long went
  from 0.117 ± 0.135 in the first month to 0.308 ± 0.025 in the second year, and a steady pump
  between two markets gave 0.375 ± 0.022 (0.509 ± 0.060 at a sensitivity of 0.5). Over a
  distance, money seeps about twice as fast as a random walk of coins (0.185), not 11% to 16%
  faster as sections 1 (item 2) and 4.3 have it.
- **Why patterns fade faster than the money term gives** (4.3, third bullet): with shoppers
  ignoring prices it can only be this wage flow building up. At other sensitivities the push
  from prices adds to it.
- **Not changed.** Spending follows the shopping rule: with hiring kept inside markets the
  runs returned the rule's coefficient (0.132 ± 0.011 against 0.131). Nothing plays the part
  of momentum. No wave and no regime has been seen. Whether the late stock can carry a pattern
  past zero is open, and the transport stage tests it.
- **The plan.** The design proposes to split block 1 of section 8 in two. The first stage
  settles this question. The price swing, the productivity difference and noise against size
  would follow in a second.

## Addendum, 2026-12-12: what stages 4b to 4d settled (Block 1 complete)

Block 1 of section 8 is now complete in `docs/results/15-transport.md` (stage 4b),
`docs/results/16-swing-returns-noise.md` (stage 4c), and `docs/results/17-founders.md` (stage 4d),
all **tested** on the base model:

1. **Transport (stage 4b, `docs/results/15-transport.md`):** verdict 2, **seepage with memory**.
   Under a held money difference (`s = 0`, ring of 32, length 8), effective diffusivity builds from
   0.195 ± 0.078 (month 1) to 0.295 ± 0.022 (months 13 to 24; 5.91 se) through cross-market wages
   and an accumulating cross-border job imbalance; keeping hiring inside markets removes the
   build-up (−1.50 se) and recovers the shopping rule's 0.131. A released pattern decays faster
   than a fresh one (0.521 vs. 0.645; −3.71 se), confirmed by the age control to be the hold's
   effect rather than economy age (4.37 se). No dip on the verdict curves passes four standard
   errors (−1.50 to −1.77 se: no overshoot large enough to detect; one under about 5% of the pattern
   would not be seen with 20 seeds), and flow is proportional to the push.
2. **Price swing (stage 4c, `docs/results/16-swing-returns-noise.md`, sections 3 and 4):** verdict
   **fails**. `s (1 − μ)` orders graphs by instability (the star breaks down later than the ring
   and complete graph, S3 passes) and serves as a first-order guide below the threshold, but it is
   not an exact law: 98 of 153 classes pass S1 (against 0.9 needed), with stronger swings than the
   rule at small μ and weaker at large μ, and breakdown begins before `1 / (1 − μ_min)` on all four
   graphs (S2 fails).
3. **Returns (stage 4c, Gate B):** verdict 2, **money follows productivity, through shoppers; the
   return gap stays**. On a ring of 32 (`δ = 0.2`, `L = 16`, defaults), money piles up where
   productivity is higher (`x = 0.06012 ± 0.0088`, 21.5 se, proportional to `δ`) via shoppers
   chasing lower prices (`20.6` se with shoppers alone), while movers alone move no money (`−0.0634`
   se). The coin-return gap stays open (`9.97` se) rather than closing, and month-to-month net flow
   does not follow last month's return gap (`−1.33` se). With both routes closed, money (`−1.32` se)
   and residents (`0`) hold; an employers shift (`7.62` se) comes from whole-unit clearing
   (`clear_market` flooring) within markets.
4. **Noise against size (stage 4c, section 6):** verdict **neither**. Neither side carries price
   noise alone (`g = 0.3732` at 500 agents to `0.3625` at 8,000, between 1/3 and 2/3), and both
   sides fall at similar rates (`−0.3247` and `−0.3330`). Granular concentration explains the
   spending-side slope (`√H_S` vs. `sd(log S)`, `1.77` se), not the goods-side slope (`√H_G` vs.
   `sd(log G)`, `6.93` se), dropping "a few large firms" as the single named cause.
5. **Founders chase returns (stage 4d, `docs/results/17-founders.md`):** stopped at the
   pre-registered pilot. Comparing its own market's recent coin return with one neighbour's, the best
   of six signals reached an aim rate of `0.5387` (36-month window sums) against the `0.60` stop
   rule. The steep-edge return gap (`0.01` to `0.02` coins per coin of wages) is drowned `9×` to
   `41×` in market noise (`sd ≈ 0.12` at 36 months), leaving open whether capital moving via
   cross-market ownership (rather than local founders) would close the return gap.

## 1. The short answers

**Why it did not work.** The first thesis borrowed three things from flow in a pipe: a flow
that runs downhill along a potential set by returns, circulation, and regimes set by how
loaded a market is. Stages 4 and 5 found a potential tied to the graph instead of returns,
almost no circulation, and no regimes in load. The causes lie in how the model is built, not
in its settings:

1. *Three of the stage 4 results were fixed by the rules before any run.* When shoppers split
   their spending among nearby markets in proportion to a weight per market, the net spending
   flow on every edge equals a conductance times a difference of potentials. That is Ohm's
   law, and it holds whatever the prices are (**derived**). "Spending is a potential flow"
   could not have come out otherwise. With equal prices the potential is spending power
   divided by the number of markets a shopper can reach, which is why it followed the number
   of neighbours. The wage potential had to be its mirror image, and the total had to cancel,
   by accounting.
2. *Coins have no inertia.* The model conserves one thing, money, and a coin keeps no memory
   of where it was heading. Systems of that kind spread by diffusion: slow seepage, as through
   sand, with flow proportional to a difference in level and no waves or eddies. Pipe flow
   (Navier–Stokes) needs a second conserved thing, momentum, and nothing in the model plays
   that part. The probes agree: money spreads along a ring of markets at close to the rate of a
   random walk of coins, with an added push away from expensive markets (**pilot**).
3. *The load number is not the number that sets a regime.* Nothing in the base model can be
   full: every good is sold, nothing is stored, labour never runs short (**tested**, `05`). So
   no load can jam it. The one real boundary, the monthly price swing, is set by another
   number: how hard shoppers chase low prices, on information one month old. That number can
   be computed from the rules, and up to a sensitivity of 0.75 the computed value matches the
   runs within their spread (**derived**, **pilot**).
4. *All markets are alike.* The loop of income is there: about 40% of all spending goes round
   a loop through at least two markets (**pilot**). But with one good and identical markets,
   every coin that crosses a road is matched by one coming back, so on a map of markets the
   net is zero. A map shows a current only when places do different things.
5. *The maps were too small.* On 10 to 30 markets wired at random, every market is two or
   three steps from every other. There is no room for anything long.

**Does it converge when scaled up?** Yes, onto the picture the rules force. With 16 times more
agents on the same markets, the built-in function of the number of neighbours explains 98.7%
of the spending potential (R²), the circular share falls below 1%, and the total net flow
falls from 1.4% to 0.6% of gross. With twice as many markets on a ring, the same law holds at every
pattern length (**pilot**). Size makes the answer cleaner. It does not change it, and it does
not make the model more realistic: its misses against real data are far larger than its noise.

**What is it actually close to?** A noisy Phillips machine laid out on a network: tanks of
money joined by pipes, with flow proportional to a difference in level. In textbook terms it
is a random walk of coins on a graph (diffusion), a gravity-style shopping rule, a cobweb
price cycle, and under them Wright's 2005 model of workers and capitalists. The later stages
add a small stock-flow-consistent macro model with banks and a government, exact in its
bookkeeping and not fitted to any country.

**How realistic is it?** The rules added since stage 3 are each defended by evidence, and the
books are exact. Against its own scoreboard the model mostly misses (section 6.2): firm
survival is below the data, there are two to four times too many firm owners, capital is
about a hundredth of what it should be, bank credit is 4 to 5% of money, and there is no
Phillips or Beveridge curve. And the flows themselves, which are what the fluid idea is
about, were never compared with anything real.

**What I recommend.** Three moves, cheapest first (sections 7 and 8):

1. *Measure the fluid that is there.* One stage, no change to the economics: the model's
   transport law on rings and grids, with the pilot's numbers redone properly. It turns a
   negative result into a positive one that can be stated in one line and defended.
2. *Then give the economy what a real fluid-like instability needs*: goods that last, delivery
   delays, markets that do different things. That is where waves and regimes are documented
   in real supply chains.
3. *Alongside, run the same measurements on real flow data*, so "realistic" has a target that
   concerns flows.

I would park the open stage 3 decision (inflation experiments or fixed operating cost) until
the first move is done. That is your call (section 10).

## 2. What was claimed and what came back

From `docs/foundation.md` section 5 and the results documents.

| Part of the first thesis | Result | Where |
|---|---|---|
| Flow runs downhill along a potential set by returns, plus a circulating part | Spending and wages each follow a potential, but it follows the shopping rule and the graph: 1 / (neighbours + 1) explains R² 0.964 to 0.974 of it. The two potentials are mirror images (rank correlation −0.9996). The circular share is 0.011 for spending and 0.002 for wages against 0.35 for noise. Returns were never measured | `03` sections 2, 3, 5 |
| Flow over capacity sets a regime: stagnant, smooth or volatile | No regimes in load, at loads up to 4.5 times the mean. Capacity is a response curve: all price within the month, about two thirds output within a year. Nothing binds | `05` sections 2 to 4, 9 |
| Policy moves the economy between regimes; the economy has distinct phases | Every change is graded. No distinct phase found | `06`, `07` |
| The one boundary found | Prices swing from month to month once shoppers chase low prices hard enough: lag-1 autocorrelation of log price −0.273 at sensitivity 0.5, −0.610 at 0.75, −0.743 at 1.0; markets without a price appear only at 1.0 and 1.5 | `03` section 1 |

## 3. Why the fluid hypothesis did not work

### 3.1 Spending was always going to be a potential flow

The shopping rule (`_expenditure_rule` and `_update_destination_weights`): a shopper living at
market i sends each coin to its own market or a neighbouring one, market j being chosen with
probability proportional to a weight w_j = (1 / last month's price at j) ^ `price_sensitivity`.
The weight belongs to the destination alone. Write S_i for what the residents of i spend in a
month and Z_i for the sum of the weights of the markets they can reach. Then the flow from i
to j is S_i w_j / Z_i, and the net flow on the edge is

    S_i w_j / Z_i − S_j w_i / Z_j  =  w_i w_j × ( S_i / (w_i Z_i) − S_j / (w_j Z_j) )

That is a conductance, w_i w_j, times a difference of a potential, S / (w Z), on every edge of
any graph, at any prices (**derived**). Flows of this form have no circulation: divided by its
conductance, the net flow adds up to zero round every closed loop. So the Hodge test of stage
4 had no loops to find in spending. The small circular share it did find (0.011 on 10 markets,
0.147 on 30) is what unequal conductances and sampling noise leave in a test that weighs every
edge alike (**mine**; the 30-market value was not re-examined).

With equal prices every weight is 1 and the potential is S_i / (d_i + 1), where d_i is the
number of neighbours: the "construction potential" of `03` section 5.

Checks, on three random graphs of 10 markets with 2,000 agents (**pilot**):

- The rule, applied month by month to the measured spending and prices, reproduces the
  measured flows between markets to 2.6 ± 0.6% (the rest is sampling).
- The difference in 1 / (d + 1) between the two ends of an edge explains R² 0.962 ± 0.007 of
  the net spending flow across edges. The full rule with measured prices explains
  0.960 ± 0.020: prices add nothing visible.
- The potential S / (w Z) against 1 / (d + 1): R² 0.973 ± 0.009, as in `03`. Spending power
  varies across markets by 16% (sd over mean) and the time-mean weights by 3%.

The hiring rule has the same shape from the worker's side (an unemployed agent picks an
employer in its own or a neighbouring market in proportion to the employer's money, halved
for a neighbour), so wages follow a potential for the same reason (**mine**; the algebra is
the same, the check was not run).

### 3.2 The mirror image and the missing total were accounting

In a closed economy at a steady state, each market receives as much as it sends. A flow with
no net inflow anywhere has no potential at all: whatever net flow it has is pure circulation
(**derived**). So for the total there were only two possible answers, zero or loops, and it
came out zero: 0.0073 ± 0.0022 of gross in `03`, and 0.014 falling to 0.006 as the economy
grows in the pilot (section 4.1). If the total is zero, wages (with the little money that
movers carry) must run exactly against spending on every edge, and the two potentials must be
mirror images. `03` says "largely forced by accounting". It is forced entirely, once the total
is zero.

### 3.3 The loop of income exists, and a map of markets cannot show it

Why is the total zero? Because the loop is folded onto itself. A coin spent by a household of
market A at a firm of market B is paid out to B's workers or kept by B's owner, and B's
households spend part of it back in A. On a map with one dot per market the outward and the
return trip use the same road in opposite directions and cancel. Keep households and firms
apart and the loop appears (**pilot**):

| Measure | Random graph, 10 markets, 2,000 agents (3 seeds) | Ring, 16 markets, 3,200 agents (4 seeds) |
|---|---|---|
| Share of spending that goes to another market | 0.710 ± 0.025 | 0.669 ± 0.002 |
| Share of wages paid to another market | 0.571 ± 0.027 | 0.506 ± 0.002 |
| Wages as a share of spending | 0.542 ± 0.008 | 0.543 ± 0.002 |
| Net flow over gross, one dot per market (as in stage 4) | 0.009 ± 0.003 | 0.003 ± 0.001 |
| Net flow over gross, households and firms apart | 0.394 ± 0.003 | 0.418 ± 0.002 |
| Share of all spending that goes round a loop through two or more markets | 0.401 ± 0.015 | 0.394 ± 0.002 |

The last row is the spending from market A at market B that is not matched by wages coming
straight back from B to A. That money returns by another road.

So the circular flow of income is large. On a map of markets it is invisible because the model
has one good and every market does the same thing: all trade between two markets is two-way
and balanced. A current that goes round a map (A sells to B, B to C, C to A) needs places
that make different things. This is the deepest reason stage 4 came back empty, and it is a
statement about the model's economics, not about fluids (**mine**).

Real data on dealings between firms shows what the model lacks. In the recorded trade links
between about a million Japanese firms, the potential orders industries from upstream to
downstream along supply chains, and the loops run through industries such as transport and
services (**literature**: Kichikawa et al. 2019). In the transfers between the accounts of one
regional bank, the potential again follows a firm's place upstream or downstream
(**literature**: Fujiwara et al. 2021). There the potential is a position in production. Here
it is a count of neighbours.

### 3.4 Coins have no inertia: the model is the slow kind of fluid

There is more than one kind of fluid description, and each rung needs more than the one below.

| Rung | What it needs | What it gives | In this model |
|---|---|---|---|
| 1. Accounts | Something conserved | What leaves one place arrives in another | Exact, by construction |
| 2. Seepage (Darcy, Fick, Ohm) | A rule that sends more where the gap is larger, with no memory | Potentials, conductances, slow spreading. No waves, no eddies | Yes, and measured (section 4.3) |
| 3. Waves | A second stock that reacts late: inventories, orders in the pipeline, expectations | Overshoot, oscillation, travelling waves | Only the one-month price swing (3.5) |
| 4. Pipe flow (Navier–Stokes) | Momentum that is conserved and carried along by the flow itself | Eddies, turbulence, regimes set by a Reynolds number | Nothing plays the part of momentum |

The first thesis took its words (regimes, a load number "like the Reynolds number",
circulation) from rung 4. The model sits on rung 2. On rung 2 everything stages 4 and 5 found
is what one expects: potential flow, no eddies, a graded response with no regimes, relaxation
in a few months.

Two notes from the literature. The fluid limits already derived for wealth models are
first-order too (Düring and Toscani 2007; Degond et al. 2014, both in `docs/foundation.md`
section 3.3), and for particle systems with a single conserved quantity the large-scale
equations that have been proved are diffusion equations (a search of 2026-12-08 found several
and no exception; that momentum is what Navier–Stokes adds is standard physics, applied here
by me). And the best-known "turbulence in markets" claim (Ghashghaie et al. 1996) is a likeness
between two statistical distributions, disputed from the start, not a shared equation.

### 3.5 The load number is not a Reynolds number, and the number that does set a regime is a gain

The load number of `docs/foundation.md` section 6.4 is net flow over capacity. That is a
utilisation ratio. A utilisation ratio changes behaviour only when something can be full: a
road above its critical density, a queue near its service rate. In the base model nothing can
be full (`05` section 9: every good sold, no inventory, no output ceiling, spare labour at
least 0.176). So no regime in load could appear, at any load.

The price swing is different, and it can be worked out from the rules. A market that was dear
last month is avoided this month and turns cheap. Take a pattern of prices across the markets
(dear, cheap, dear, ...). With goods held fixed, the rules multiply it each month by

    −s × (1 − μ)

where s is `price_sensitivity` and μ, between 0 and 1, depends only on the graph and on how
long the pattern is (**derived**, appendix A.4). On a ring μ = a² with a = (1 + 2 cos θ) / 3
for a pattern that turns by the angle θ from one market to the next. The worst pattern is
about three markets long, where μ is 0 and the multiplier is −s. A pattern that is the same
everywhere has μ = 1 and does not swing.

Measured on a ring of 16 markets, for the two patterns nearest three markets long (**pilot**,
4 seeds):

| `price_sensitivity` | Multiplier from the rules | Measured |
|---|---|---|
| 0 | 0 | −0.014 ± 0.035 |
| 0.25 | −0.247 | −0.251 ± 0.023 |
| 0.5 | −0.494 | −0.495 ± 0.033 |
| 0.75 | −0.741 | −0.729 ± 0.018 |
| 1.0 | −0.987 | −0.587 ± 0.014 |

The swing dies out while s (1 − μ) stays below 1 and never dies out above it. For the graphs
this project uses, the smallest μ is 0.000 to 0.006 (rings of 16, 30 and 32, the complete
graph, the three random graphs of the probe) and 0.058 on a star of 10, so the threshold is a
sensitivity of 1.00 to 1.06 (**derived**; computed for those graphs, measured on the ring
only). That is the boundary `03` section 1 found between 0.75 and 1.0. At 1.0 the linear
formula stops holding (last row): prices swing by more than their own size and 20.7 ± 1.2% of
months have a market with no price.

So the model does have a regime number, and it is s (1 − μ): how hard buyers chase price,
times a factor for the layout, acting on information one month old. It is a gain on a delayed
feedback. It contains no flow and no capacity. That is the lesson to carry forward: in an
economy, regimes come from delays and the strength of reactions (the cobweb of Ezekiel 1938;
the supply-chain waves of Helbing 2003, where the same mathematics as stop-and-go traffic
appears), not from load alone (**mine**).

### 3.6 Too few markets, too close together

On a ring, a pattern of money 8 markets long loses half its size in about 3 months, one 16
markets long in about 13 months, one 32 markets long in about 3.5 years (**pilot**, section
4.2). On the 10-market random graphs used in stages 4 and 5 nothing is longer than two or
three steps, so every imbalance is gone in a few months. There was never room for a front, a
wave or a long-lived difference between regions. A fluid description is a statement about
long distances, and the experiments had none.

## 4. Does it converge when scaled up?

### 4.1 More agents on the same markets

Three random graphs of 10 markets, each run at five sizes for 25 years (20 kept), price
sensitivity 0.5 (**pilot**, 3 seeds).

| Agents | 500 | 1,000 | 2,000 | 4,000 | 8,000 |
|---|---|---|---|---|---|
| Price sd over mean | 0.709 ± 0.031 | 0.518 ± 0.045 | 0.409 ± 0.033 | 0.329 ± 0.013 | 0.269 ± 0.027 |
| Total net flow over gross | 0.0140 ± 0.0064 | 0.0119 ± 0.0007 | 0.0087 ± 0.0028 | 0.0073 ± 0.0030 | 0.0064 ± 0.0020 |
| Spending, net over gross | 0.119 ± 0.016 | 0.124 ± 0.003 | 0.115 ± 0.007 | 0.115 ± 0.004 | 0.114 ± 0.005 |
| Wages, net over gross | 0.275 ± 0.031 | 0.282 ± 0.015 | 0.255 ± 0.009 | 0.264 ± 0.009 | 0.253 ± 0.011 |
| Circular share of spending (noise: 0.32) | 0.023 ± 0.019 | 0.018 ± 0.011 | 0.016 ± 0.007 | 0.0065 ± 0.0021 | 0.0078 ± 0.0016 |
| Spending potential against 1 / (d + 1), R² | 0.969 ± 0.023 | 0.983 ± 0.001 | 0.982 ± 0.008 | 0.984 ± 0.008 | 0.987 ± 0.010 |
| Same potential in the two halves of the run, rank correlation | 0.931 ± 0.057 | 0.956 ± 0.014 | 0.960 ± 0.014 | 0.956 ± 0.019 | 0.960 ± 0.014 |
| Share of money crossing an edge each month | 0.398 | 0.401 | 0.402 | 0.402 | 0.400 |
| Unemployed share | 0.247 | 0.250 | 0.250 | 0.248 | 0.250 |
| Gini of money | 0.698 ± 0.037 | 0.719 ± 0.034 | 0.726 ± 0.028 | 0.736 ± 0.015 | 0.740 ± 0.010 |

Reading:

- **The flow picture settles, and it settles on the built-in one.** The function of the number
  of neighbours explains 97% to 99% of the potential at every size. The circular share falls
  below 1%. The per-type net flows (11% of gross for spending, 25% to 28% for wages) do not move:
  they are the steady pattern the rules make, hubs being shopping and employment centres.
- **The total net flow keeps shrinking** (log-log slope −0.28 ± 0.13 per seed). Three seeds
  cannot tell whether it goes to zero or to a small floor.
- **The noise falls more slowly than small numbers alone would give.** Price sd over mean has
  a log-log slope of −0.345 ± 0.030, against −0.5 for pure small numbers and −0.385 ± 0.032 in
  `05` section 5 on other graphs. `05` fitted a floor and put it down to the price swing. The
  formula of 3.5 says a damped swing only passes noise on, so it should not make a floor by
  itself. My candidate is the size of firms: when a few large firms carry much of a market's
  output, their luck does not average out (**literature** for the mechanism: Gabaix 2011;
  **mine** as applied here, untested).

### 4.2 More markets

Rings of 16 and 32 markets, 200 agents a market, 30 years (25 kept), sensitivity 0.5
(**pilot**, 4 seeds). A pattern of money across the markets is followed from one month to the
next. The table gives its lag-1 autocorrelation: how much of it is left a month later.

| Pattern length, markets | Ring of 16 | Ring of 32 |
|---|---|---|
| 32 | – | 0.971 ± 0.013 |
| 16 | 0.928 ± 0.016 | 0.946 ± 0.010 |
| 8 | 0.778 ± 0.043 | 0.785 ± 0.021 |
| 5.3 | 0.625 ± 0.057 | 0.613 ± 0.047 |
| 4 | 0.411 ± 0.019 | 0.401 ± 0.021 |
| 3.2 | 0.268 ± 0.040 | 0.271 ± 0.044 |
| 2.7 | 0.127 ± 0.057 | 0.158 ± 0.061 |
| 2.3 | 0.109 ± 0.027 | 0.028 ± 0.034 |
| 2 | 0.062 ± 0.040 | 0.124 ± 0.058 |

Reading:

- **The two rings agree at every pattern length** but one (2.3 markets, two spreads apart).
  What happens to a pattern depends on its length, not on how large the economy around it is.
  That is what a local law of transport looks like. Everything else is equal too: 37.1% of
  money crosses an edge each month on both rings, total net flow is 0.33% and 0.34% of gross,
  price sd over mean is 0.382 and 0.380.
- **Long patterns last, and their life grows about fourfold for each doubling of length**:
  half-lives of about 3, 13 and 43 months for 8, 16 and 32 markets, after a correction for
  short samples of about 0.012. Fourfold per doubling is the mark of diffusion. A wave would
  give twofold. The longest pattern is barely resolved by a 25-year run, so this is suggestive
  and no more.
- **Short patterns are not a plain decay**: for patterns shorter than about 3.5 markets the
  autocorrelation at two months exceeds the one at one month. That is the price swing of 3.5
  showing in the money.

### 4.3 What it converges to: a law of transport

On a ring of 16 markets the raw monthly flows were kept, at five sensitivities (**pilot**, 4
seeds). Distances are counted in markets, so a diffusion coefficient D is in markets squared a
month.

Numbers the rules give before any run (**derived**), against the runs:

| Quantity | From the rules | Measured |
|---|---|---|
| Share of all money spent in a month | 1 − e^(−1/2) = 0.3935 | 0.393 ± 0.001 |
| Share of spending that leaves the home market (ring, shoppers ignoring price) | 2 / 3 | 0.667 ± 0.001 |
| Share of wages that leave the employer's market (ring, hiring reach 0.5) | 1 / 2 | 0.506 ± 0.002 |
| Spending flows between markets, month by month | S_i w_j / Z_i | within 1.5% to 2.0% |

The transport law. For each edge and month, the net flow of money (spending, wages and the
money carried by people who move) was set against the differences in money and in price
between its two ends a month earlier.

| `price_sensitivity` | Money term | Price term for spending, in the rule's unit (rule: equal to the sensitivity) | D read from how fast patterns 8 and 5.3 markets long fade | D of a plain random walk of coins | Price sd over mean |
|---|---|---|---|---|---|
| 0 | 0.205 ± 0.011 | 0.05 ± 0.02 | 0.252 ± 0.035, 0.223 ± 0.019 | 0.185 | 0.341 ± 0.014 |
| 0.25 | 0.215 ± 0.007 | 0.31 ± 0.01 | 0.300 ± 0.020, 0.276 ± 0.026 | 0.186 | 0.358 ± 0.012 |
| 0.5 | 0.213 ± 0.008 | 0.54 ± 0.02 | 0.361 ± 0.074, 0.296 ± 0.047 | 0.186 | 0.382 ± 0.007 |
| 0.75 | 0.206 ± 0.006 | 0.78 ± 0.01 | 0.330 ± 0.074, 0.294 ± 0.019 | 0.186 | 0.514 ± 0.023 |
| 1.0 | 0.160 ± 0.005 | 0.62 ± 0.02 | 0.135 ± 0.041, 0.164 ± 0.031 | 0.191 | 1.192 ± 0.028 |

The money term is the flow per unit of money difference, which is a diffusion coefficient. The
random-walk value is half the share of money that crosses an edge in a month (0.37).

Reading:

- **The money term is a random walk of coins, near enough.** It is 0.205 to 0.215 at every
  sensitivity up to 0.75, against 0.185 for coins hopping at random: 11% to 16% above, two to
  four spreads. The excess is in wages, which answer to a money difference more strongly than
  their share of crossings would give (appendix A.7).
- **Chasing low prices adds a second term, the one written into the rule.** Spending flows from
  dear markets to cheap ones with a strength equal to the sensitivity: 0.05, 0.31, 0.54 and
  0.78 measured, against 0, 0.25, 0.5 and 0.75. A price difference drives a flow, as in
  Beckmann's 1952 law for trade.
- **How much the price term speeds the spreading is not settled.** Patterns of money fade
  faster than the money term alone would give: by 9% to 23% when shoppers ignore prices and by
  28% to 69% at sensitivities 0.25 to 0.75. That fits a push from prices. But the same flows,
  set against older money differences, show part of the push being taken back a month later
  (appendix B). That is the price swing of 3.5 seen in the flows. The pilot cannot say how the
  two net out over a long distance. Moving money into one market and watching it spread can
  (section 8).
- **At sensitivity 1.0 the law breaks.** The money term drops to 0.160, long patterns fade more
  slowly than a random walk (0.135 and 0.164), the price term falls short of the rule, and
  prices swing by more than their own size.

So the answer to "converging to what" is: to seepage. In words, the flow of money between two
neighbouring markets is proportional to the difference in money between them, plus a term
proportional to the difference in price, with coefficients that follow from the shopping and
hiring rules. In the large that is a diffusion equation with a pressure term. It is a law of
rung 2 (3.4), and nothing in the probes points above rung 2 except the one-month price swing.

### 4.4 What scale does not do

- It does not produce regimes, eddies or waves. Section 3 says why.
- It does not make the model realistic. The misses of section 6.2 are many times the seed
  spread and come from rules, not from small numbers: capital at 0.143 months of output
  against 14 to 24 is not noise.
- Every stage 3 result is at one size (1,000 agents, 10 markets, 5 banks). Whether those
  results move with size is untested. The base-model numbers above (unemployed share, share
  of money crossing an edge) do not move from 500 to 8,000 agents.

## 5. What the model is actually close to

| Part | Closest known thing | Evidence |
|---|---|---|
| The base model as a whole | Wright (2005), "The social architecture of capitalism", put on a graph with a price per market | Same hiring, firing, spending and wage rules; `02` reproduces its class shares |
| How money moves between markets | A random walk of coins on a graph; in the large, the diffusion equation; equally, a network of resistors | Section 4.3 |
| Where shoppers go | A gravity or logit choice rule: custom split in proportion to an attraction. With it, Beckmann's (1952) law that trade flows along the price gradient | Sections 3.1, 4.3 |
| Prices from month to month | The cobweb cycle (Ezekiel 1938) | Section 3.5 |
| A market's answer to a push | A first-order lag: all price within the month, about two thirds output within a year, half of that in 2 to 4 months | `05` sections 2 to 4 |
| Noise against size | An economy of a few large firms, where luck does not average out (Gabaix 2011; Acemoglu et al. 2012) | Section 4.1, untested |
| The physical picture | The Phillips machine (1949): a hydraulic model of the circular flow of income | Section 3.4 |
| Stages 3 and later | A small stock-flow-consistent agent-based macro model, in the manner of the benchmark of Caiani et al. (2016): banks, government, exact identities | `08` to `14` |

What it is not close to:

- **A turbulent or wave-carrying fluid.** Section 3.4.
- **A forecasting model.** The agent-based models that match or beat standard forecasting
  models start from a country's national accounts, input-output tables and census, hold
  millions of agents, and estimate their parameters (Poledna et al. 2023 for Austria; Wiese et
  al. 2024 for 38 OECD countries). This project was not built that way and cannot be turned
  into that by adding rules.
- **A model with tipping points.** Simple macro agent-based models do show sharp transitions
  between a good and a bad state of the economy (Gualdi et al. 2015). They show them along
  behavioural settings, which agrees with 3.5: the place to look for regimes is the strength
  and delay of reactions.

## 6. Realism

### 6.1 Four things "realistic" can mean

| Meaning | What it asks | Where this project stands |
|---|---|---|
| The rules are realistic | Each rule has evidence that real firms, banks and households act that way | Strong since stage 3: survival data, company-law distribution tests, deposit-insurance practice, benefit rules. Weak in the base model, which is Wright's |
| The outputs look right | The model reproduces a fixed list of known regularities without being tuned to them | A scoreboard exists and is honest. Most rows miss (6.2) |
| It is fitted to a country | Parameters estimated on one economy's data, checked on data held back | Not attempted. `docs/foundation.md` lists it as a non-goal, marked as my proposal and never decided by you |
| It forecasts | Out-of-sample forecasts as good as standard models | Not attempted, and out of reach without a rebuild (section 5) |

The validation literature draws the same line between checking a model's assumptions and
checking its outputs, and treats fitting as a third task (Fagiolo et al. 2019).

### 6.2 The scoreboard as it stands

Targets are the ones the results documents use. Model values are the best arms.

| Measure | Target | Model | Where |
|---|---|---|---|
| New employer firms alive at 1, 5, 10 years | 79.6, 50.6, 34.7% | 56.4, 34.3, 23.1% with banks lending; 60.8, 39.6, 29.3% before the credit fix, when four arms had dead banks | `14`, `13` |
| Chance of closing in a month, at age 1 | 2.03% | 5.68% in `founding_pf`, 1.18% in `learning_pf` | `14` |
| Firms closing each month | 0.6 to 0.9% | 5.44% and 0.476% in the same two arms | `13` |
| Firm heads among heads and workers | 10 to 15% | 28.9 to 46.7% | `13` |
| Share of firms with no staff | about 80% | 78.9 to 89.0% | `13` |
| Unemployment, labour force | none set | 17.8 to 21.4% in `founding_pf`, 6.6 to 6.8% in `learning_pf`, 25% in the base model | `13`, `14`, 4.1 |
| Unemployment insurance, share of GDP | 0.5 to 1% | 1.04 to 4.03% | `13` |
| Public employment, share of jobs | 15 to 20% | 17.1 to 37.3%, inside in two arms of eight | `13` |
| Benefit over lost gross wage | 40 to 50% | 49.2%, set by the rule | `13` |
| Capital over monthly output | 14 to 24 months | 0.143 months | `10` |
| Bank loans over money | most money is made by lending (McLeay et al. 2014) | 4 to 5% | `14` |
| Bank failures | about 24 expected in 240 runs | 0: the banks are never stressed | `14` |
| Phillips curve (wages against slack) | positive link | wrong sign in `founding` (−0.443 ± 0.25) | `12` |
| Beveridge curve (vacancies against unemployment) | negative link | wrong sign or within the spread | `11`, `12` |
| Layoffs | "far above observed layoff rates" | 15 to 16% of employment a month | `11` |

In short: one row is close without being set by a rule (the share of firms with no staff),
firm survival is 12 to 23 points below its targets with banks lending, and the rows about
capital, credit, owners and the labour market are far off. The results documents say all of
this. It is collected here because you asked.

### 6.3 What the fluid experiment needs to be realistic about

The hypothesis is about flows, and none of the rows above is a flow. Facts about real flows
that the model could be held to and never was:

| Real flows | Source | In the model |
|---|---|---|
| Flows between firms follow a potential that runs from upstream to downstream along supply chains; the loops run through industries such as transport and services | Kichikawa et al. 2019 (both points, trade links between firms); Fujiwara et al. 2021 (the potential, bank transfers) | The potential counts neighbours. There is no supply chain |
| An industry's distance from final use can be measured from input-output tables | Antràs et al. 2012 | One good, no inputs |
| Trade falls with distance: about 9% less for 10% more distance | Disdier and Head 2008 (the figure is from the working-paper version) | Shoppers reach next-door markets only, all equally |
| Banknotes spread faster than diffusion, by long jumps with long rests | Brockmann et al. 2006 | Diffusion, one market a hop |
| Money turns over about 1.4 times a year against output (US, M2, 2025 to 2026) | FRED series M2V | 39% of all money is spent each month, 4.7 times a year. Money is the model's only asset, so the comparison is loose |
| Supply chains amplify swings in orders upstream, with waves like stop-and-go traffic | Helbing 2003; Helbing et al. 2004 | No inventories, no orders, no delivery time |

### 6.4 A proposed meaning of "realistic enough"

This is my proposal, for you to change.

1. **Rules.** Every rule either has a stated real counterpart or is marked as a
   simplification. This is already the practice since stage 3 and stays.
2. **A fixed scoreboard.** The rows of 6.2, measured at every stage, never tuned. A miss is
   reported as a miss. This also stays.
3. **Flow rows are added to the scoreboard**, because the hypothesis is about flows: whether
   the potential follows position in production, how fast money spreads, how far trade
   reaches, how much swings grow along a chain. Each gets a real reference before the model
   is run against it.
4. **Claims are limited to what the model can carry**: mechanisms and directions ("money in
   this kind of economy seeps, it does not surge"), not sizes for a real country.
5. **No forecasting claim**, and no claim to beat existing models. If you want that, it is a
   different project (section 7, approach D).

## 7. Ways to push the idea further

**A. Measure the fluid that is there.** No change to the economics. Rings and grids of 16 to
64 markets, the transport law of 4.3 measured properly, with the numbers the rules predict as
known answers.

- For: cheap (about the size of stage 4). It replaces "the fluid idea failed" with a positive,
  checkable statement and the reasons for it. It also closes the oldest open question, whether
  flow follows returns (Gate B), with a designed test.
- Against: the answer is largely known from the pilot. It is seepage. The value is in the
  care, the scaling and the write-up, not in surprise.

**B. Give the economy what a faster fluid needs.** New rules behind switches: goods that last
(inventories), delivery time between markets, output that can hit a ceiling, and markets that
do different things (stages of a supply chain). Then look for waves and regimes with the right
number, a gain times a delay, alongside load where something can now be full.

- For: this is where real economies do show fluid-like instabilities, and where the first
  thesis's "volatile regime under congestion" can be tested at last.
- Against: the largest piece of work, at least two stages. It risks rebuilding known
  supply-chain models unless the closed money loop adds something. That is an open question
  and is the interesting one.

**C. Take the hypothesis to data.** The project's own flow tools (`flows.decompose`) applied
to real flow tables: input-output tables between industries, or trade between regions. Is real
money flow a potential flow? What is the potential made of? How large is the circular part?

- For: the only way to make "realistic" bite on the thing the hypothesis is about. It does not
  depend on the model. A blog post has much more weight with real data in it.
- Against: data work of unknown size. It needs your leave to download files, and I have not
  checked what is free to use.

**D. Fit the whole model to a country.** Not recommended. It is years of work for a team
(section 5), and it does not bear on the fluid question.

**Recommendation.** A first, because it is cheap and everything later builds on its tools.
Then B, with C running beside it so that B is designed against real flow facts. No more
stage 3 work (banks, capital, public finance) until A is done: none of it moves the fluid
question.

## 8. The plan, if you agree

Each block follows the project's loop (design, plan, build, report, gate) and its rules:
every new rule behind a switch that leaves earlier stages identical, five seeds, exact
accounts, no tuning.

**Block 1: transport (approach A).** One stage.

1. *The law on edges.* Rings and grids of 16, 32 and 64 markets, 100 to 800 agents a market,
   sensitivities 0 to 0.75. The flow on each edge against differences in money and in price.
   Known answers to pass: the share of money spent in a month (0.3935), the shares that cross
   to another market, the price coefficient equal to the sensitivity.
2. *A bump.* Move money into one market and follow it. Distance spread against time tells
   diffusion from a wave directly, which the pilot could only infer.
3. *The price swing.* The multiplier of 3.5 against the formula, on rings, grids and the
   random graphs of stage 4, and the threshold on each.
4. *A pump and a slope.* A steady transfer from one market to a distant one, and a difference
   in productivity between markets. Does a steady current run, is it proportional to the push,
   and does the flow follow the difference in returns? This is the test Gate B left open.
5. *Noise against size.* Whether the slow fall of volatility with size is the size of firms.

Needs from the code: a grid graph, a way to move money between agents from an experiment, a
productivity difference between markets behind a switch, and a regional transfer behind a
switch. Done when a results document `15` states the transport law with its coefficients and
spreads, and each known answer passes or is reported as failing. Stop and rethink if the bump
does not spread as diffusion: that would be a surprise worth its own stage.

**Block 2: stocks, delays and different markets (approach B).** Two stages or more. It needs
its own design, written after Block 1's gate. In outline: unsold goods are kept, firms order
toward a target stock, goods take time to arrive, markets form a chain from raw goods to
shops, and households close the loop. The questions: does a swing in demand grow as it moves
up the chain, at what gain and delay does it stop dying out, and what does a full market do to
its neighbours.

**Beside both: real flows (approach C).** Starts whenever you allow the downloads. One results
document: the Hodge split of a real flow table, what its potential follows, and how large its
circular part is. Its numbers become the flow rows of the scoreboard (6.4).

**Then the write-up.** The blog can be drafted after Block 1. A first version of its argument,
all of it conditional on Block 1 holding up: an economy built from these rules flows like water
through sand, not like water in a pipe; here is the measured law and why; here is what a pipe
would need; here is what real flows look like.

## 9. The probes and their limits

Two scratch scripts, kept out of the repository in `results/_probe/` of this worktree
(`results/` is git-ignored): `fluid_probe.py` and `fluid_probe2.py`, with their readers
`read_probe.py`, `read_probe2.py` and `read_probe2_lags.py` and their outputs. Copies of the
scripts and of their text outputs are kept with this session's hand-over notes, outside the
repository. Both probes use the base model with default settings (output revenue, no policy,
no bank), a burn-in of 5 years, and seeds fixed in the script. The second reads the
within-market flows from `Economy._flows` after each month, which the monthly record drops.
Neither changes any state of the model.

| Probe | Runs | What |
|---|---|---|
| 1 | 31 | Rings of 16 and 32 markets (200 agents a market, 30 years, sensitivities 0.25, 0.5, 1.0 on 16 and 0.5 on 32, 4 seeds); one random graph of 10 markets a seed at 500 to 8,000 agents (25 years, 3 seeds) |
| 2 | 23 | Ring of 16 at sensitivities 0, 0.25, 0.5, 0.75, 1.0 (4 seeds) and the random graph at 2,000 agents (3 seeds), with every monthly flow kept |

The runs the two probes share give the same numbers.

Limits:

- Three or four seeds, one size of market on the rings (200 agents), and rings only for the
  transport law. No grid. No stage 3 switch is on.
- No tests, no review. The numbers were read once. Treat every **pilot** figure as provisional
  until Block 1 redoes it.
- The slowest patterns are poorly resolved by 25 years of data. The half-lives of 4.2 carry a
  correction for short samples that is itself approximate.
- The money term and the price term of the transport law are each well measured. How they
  combine into one rate of spreading over long distances is open (4.3): three ways of reading
  it give 0.19 to 0.21, 0.21 and 0.22 to 0.36.
- The **derived** results were checked against runs where the text says so. The claim that
  wages follow a potential for the same reason as spending (3.1) and the threshold on graphs
  other than the ring (3.5) were not.
- The literature was checked for existence and gist only.

## 10. What is yours to decide

1. **The direction**: Block 1 first (my recommendation), straight to Block 2, data first, or
   something else.
2. **Stage 3's open decision** (`docs/roadmap.md`: the inflation and money-entry experiments,
   or fixed operating cost and capital plan B first). I suggest parking it until Block 1 is
   reported.
3. **What "realistic" should mean** for this project: the proposal of 6.4, or something
   stronger.
4. **Real data**: whether I may download public flow tables when we reach approach C.
5. **The thesis wording** in `docs/foundation.md`. I suggest leaving it until Block 1 gives
   tested numbers, then rewriting it once.

## Appendix A. The algebra

**A.1 Spending is Ohm's law.** Residents of market i spend S_i in a month. Each coin goes to a
market j among i and its neighbours with probability w_j / Z_i, where w_j =
boost_j × price_j^(−s) uses last month's price and Z_i is the sum of w over those markets. The
expected flow from i to j is F_ij = S_i w_j / Z_i. So

    F_ij − F_ji = w_i w_j ( ψ_i − ψ_j ),   ψ_i = S_i / (w_i Z_i)

The conductance w_i w_j is the same in both directions. With all w equal to 1, ψ_i =
S_i / (d_i + 1). Summing (F_ij − F_ji) / (w_i w_j) round any closed loop gives zero.

**A.2 A steady total has no potential.** Let N_ij be the net flow of all money from i to j,
averaged over a long time. At a steady state the money at each market is constant on average,
so the sum of N_ij over j is zero for every i. The least-squares potential solves Laplacian ×
potential = −divergence = 0, so it is constant and its gradient is zero. All of N is circular.
On a graph with no loops N is zero on every edge.

**A.3 The mirror.** With N = spending + wages + migration close to zero on every edge and
migration small, net wages equal minus net spending, so their potentials are equal and
opposite.

**A.4 The price swing.** Let π_j be the relative deviation of last month's price at j. To first
order the probability that a shopper at i goes to j changes by the factor
1 − s ( π_j − (Pπ)_i ), where P is the matrix of choice probabilities (each row sums to 1).
Revenue at j is R_j = Σ_i S_i P_ij, so its relative change from prices is −s [ (I − QP) π ]_j,
where Q_ji = S_i P_ij / R_j says where the revenue of j comes from (each row sums to 1). QP
equals R^(−1) Pᵀ S P, which is similar to a symmetric matrix of the form XᵀX, so its
eigenvalues μ are real and lie between 0 and 1. With goods fixed, a price pattern that is an
eigenvector is multiplied each month by −s (1 − μ), which lies between −s and 0. It fades if
s (1 − μ) is below 1. On a ring with equal spending, QP = A² with A the three-point average,
whose eigenvalues are a = (1 + 2 cos θ) / 3. Money enters as a driver: the same algebra gives
the relative change of revenue from money as (Qx)_j, x being the relative deviation of money.

**A.5 The share of money spent in a month.** In a month of N activations each agent is drawn
as the spender a Poisson(1) number of times, and each time spends a uniform share of its money.
The expected share left after k draws is 2^(−k), so the expected share spent is
1 − e^(−1) Σ (1/2)^k / k! = 1 − e^(−1/2) = 0.3935, ignoring income received in the month.

**A.6 The random-walk value of D.** If a share h of all money crosses an edge each month, in
steps of one market, either way with equal chance and independently, a pattern that turns by
θ per market is multiplied each month by 1 − h (1 − cos θ). In the units of this document that
is a diffusion coefficient of h / 2. On the ring h = 0.393 × 2/3 + 0.214 × 0.506 = 0.370.

**A.7 The flow law for spending on a ring.** Linearising A.1 around equal money and prices,
the net spending flow from market i to market i + 1, in units of the mean money of a market, is

    (σ / 3) × [ (x_i − x_{i+1}) + s (π_i − π_{i+1}) + (s / 3) (π_{i−1} − π_{i+2}) ]

with σ the share of money spent in a month. The measured coefficients, in units of σ / 3, at
sensitivities 0, 0.25, 0.5, 0.75: money 0.79 ± 0.05, 0.83 ± 0.05, 0.83 ± 0.07, 0.75 ± 0.05
(rule: 1); price 0.05 ± 0.02, 0.31 ± 0.01, 0.54 ± 0.02, 0.78 ± 0.01 (rule: s); outer price
0.05 ± 0.09, 0.25 ± 0.03, 0.47 ± 0.07, 0.80 ± 0.07 (rule: s). The money coefficient is below 1,
likely because agents also spend income received during the month, which the money a month
earlier does not count (**mine**, untested). Wages add a flow of their own from richer to
poorer markets, 0.78 to 0.82 in the same unit, more than their share of crossings (0.41) would
give.

## Appendix B. More pilot tables

Price swing by pattern length, ring of 16 markets, 4 seeds. "Rule" is −s (1 − a²).

| Pattern length, markets | Rule at 0.5 | Measured at 0.5 | Rule at 0.75 | Measured at 0.75 |
|---|---|---|---|---|
| 16 | −0.049 | −0.061 ± 0.055 | −0.074 | −0.061 ± 0.049 |
| 8 | −0.176 | −0.169 ± 0.015 | −0.264 | −0.256 ± 0.050 |
| 5.3 | −0.327 | −0.279 ± 0.040 | −0.490 | −0.485 ± 0.027 |
| 4 | −0.444 | −0.428 ± 0.047 | −0.667 | −0.655 ± 0.027 |
| 3.2 | −0.497 | −0.513 ± 0.053 | −0.745 | −0.746 ± 0.020 |
| 2.7 | −0.490 | −0.477 ± 0.034 | −0.736 | −0.712 ± 0.024 |
| 2.3 | −0.460 | −0.469 ± 0.037 | −0.690 | −0.680 ± 0.009 |
| 2 | −0.444 | −0.449 ± 0.043 | −0.667 | −0.635 ± 0.013 |

The measured value is the coefficient of last month's price pattern when this month's revenue
pattern is regressed on last month's money and price patterns.

How much of a price pattern is left a month later (lag-1 autocorrelation of log price), ring
of 16:

| Pattern length, markets | 0 | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|
| 16 | 0.207 ± 0.066 | 0.177 ± 0.027 | 0.126 ± 0.054 | 0.198 ± 0.064 | 0.384 ± 0.053 |
| 8 | 0.241 ± 0.052 | 0.161 ± 0.055 | 0.026 ± 0.030 | −0.064 ± 0.056 | −0.010 ± 0.046 |
| 4 | 0.203 ± 0.008 | 0.051 ± 0.013 | −0.266 ± 0.084 | −0.564 ± 0.054 | −0.695 ± 0.042 |
| 3.2 | 0.201 ± 0.044 | −0.010 ± 0.035 | −0.408 ± 0.032 | −0.722 ± 0.037 | −0.871 ± 0.032 |
| 2 | 0.144 ± 0.075 | −0.042 ± 0.090 | −0.390 ± 0.046 | −0.730 ± 0.022 | −0.751 ± 0.088 |

The swing is a short-pattern affair: neighbouring markets against each other. Long patterns
of price persist at every sensitivity.

The net flow on an edge against the money difference between its ends one, two and three
months earlier, with no price terms (ring of 16, 4 seeds, markets squared a month):

| `price_sensitivity` | One month earlier | Two months | Three months | Sum |
|---|---|---|---|---|
| 0 | 0.183 ± 0.009 | 0.020 ± 0.004 | 0.010 ± 0.004 | 0.214 ± 0.011 |
| 0.25 | 0.229 ± 0.010 | −0.022 ± 0.004 | 0.006 ± 0.007 | 0.214 ± 0.003 |
| 0.5 | 0.266 ± 0.006 | −0.077 ± 0.006 | 0.012 ± 0.008 | 0.201 ± 0.007 |
| 0.75 | 0.293 ± 0.009 | −0.147 ± 0.004 | 0.040 ± 0.007 | 0.186 ± 0.007 |
| 1.0 | 0.269 ± 0.007 | −0.214 ± 0.003 | 0.075 ± 0.007 | 0.130 ± 0.007 |

With a sensitivity above 0, part of what flows in answer to a money difference comes back a
month later. Flows set off by price noise also reverse and are tied up with the money
differences they leave behind, so these slopes are not clean responses (**mine**).

## References

Checked by search for existence and gist on 2026-12-08. Not read in full.

- Acemoglu, Carvalho, Ozdaglar and Tahbaz-Salehi (2012), "The network origins of aggregate
  fluctuations", *Econometrica* 80(5), 1977–2016.
- Antràs, Chor, Fally and Hillberry (2012), "Measuring the upstreamness of production and
  trade flows", *American Economic Review* 102(3), 412–416.
- Beckmann (1952), "A continuous model of transportation", *Econometrica* 20, 643–660.
- Brockmann, Hufnagel and Geisel (2006), "The scaling laws of human travel", *Nature* 439,
  462–465.
- Caiani, Godin, Caverzasi, Gallegati, Kinsella and Stiglitz (2016), "Agent based-stock flow
  consistent macroeconomics: towards a benchmark model", *Journal of Economic Dynamics and
  Control* 69, 375–408.
- Disdier and Head (2008), "The puzzling persistence of the distance effect on bilateral
  trade", *Review of Economics and Statistics* 90(1), 37–48.
- Düring and Toscani (2007), "Hydrodynamics from kinetic models of conservative economies",
  *Physica A* 384, 493–506.
- Ezekiel (1938), "The cobweb theorem", *Quarterly Journal of Economics* 52(2), 255–280.
- Fagiolo, Guerini, Lamperti, Moneta and Roventini (2019), "Validation of agent-based models
  in economics and finance", in *Computer Simulation Validation*, Springer, 763–787.
- Federal Reserve Bank of St. Louis, "Velocity of M2 money stock" (series M2V).
- Fujiwara, Inoue, Yamaguchi, Aoyama, Tanaka and Kikuchi (2021), "Money flow network among
  firms' accounts in a regional bank of Japan", *EPJ Data Science* 10, 19 (arXiv 2007.14630).
- Gabaix (2011), "The granular origins of aggregate fluctuations", *Econometrica* 79(3).
- Ghashghaie, Breymann, Peinke, Talkner and Dodge (1996), "Turbulent cascades in foreign
  exchange markets", *Nature* 381, 767–770, and the comment by Arneodo and co-authors (arXiv
  cond-mat/9607120).
- Gualdi, Tarzia, Zamponi and Bouchaud (2015), "Tipping points in macroeconomic agent-based
  models", *Journal of Economic Dynamics and Control* 50, 29–61.
- Helbing (2003), "Modeling supply networks and business cycles as unstable transport
  phenomena" (arXiv cond-mat/0307366); Helbing, Lämmer, Seidel, Šeba and Płatkowski (2004),
  "Physics, stability and dynamics of supply networks", *Physical Review E* 70, 066116 (arXiv
  cond-mat/0405230).
- Kichikawa, Iino, Iyetomi and Inoue (2019), "Hierarchical and circular flow structure of the
  interfirm transaction network in Japan", RIETI Discussion Paper 19-E-063. The journal
  version is "Community structure based on circular flow in a large-scale transaction
  network", *Applied Network Science* 4.
- McLeay, Radia and Thomas (2014), "Money creation in the modern economy", *Bank of England
  Quarterly Bulletin* 2014 Q1.
- Phillips's hydraulic machine (MONIAC), 1949; see `docs/foundation.md` section 3.7.
- Poledna, Miess, Hommes and Rabitsch (2023), "Economic forecasting with an agent-based
  model", *European Economic Review* 151, 104306.
- Wiese, Kaszowska-Mojsa, Dyer, Moran, Pangallo, Lafond, Muellbauer, Calinescu and Farmer
  (2024), "Forecasting macroeconomic dynamics using a calibrated data-driven agent-based
  model", arXiv 2409.18760.
- Wright (2005), "The social architecture of capitalism", *Physica A* 346, 589–620.

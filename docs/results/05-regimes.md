# Flow regimes: load, response and carrying capacity

Every measured number below comes from `results/regimes.json`, written by
`uv run python experiments/regimes.py --out results` (seed 0, full mode: `settings.quick` is
false in all six experiments; 249 runs on 8 worker processes, wall time 1243.9 s, stored in
`results/regimes_timing.json`). `results/` is git-ignored, so the command regenerates it; the
figures in `docs/results/figures/` with a `05-` prefix are copies of the PNGs it writes. Where a
number is not a field of the JSON but is computed from its fields, the text says "computed" and
gives the method. The only values stored as `null` are the `target` of control runs (no boost),
which is null by design; no measure is null.

"a ± b" is the mean and sample standard deviation (ddof 1) over seeds, as stored. "[x to y]" is
the range of the per-seed values. A difference **exceeds the seed spread** when it is larger
than the standard deviation over seeds of the quantities compared (stated each time), and
"n of m seeds" counts the seeds whose own value has the sign of the mean.

## 1. Runs and method

**The dial.** Each shopper's coins go to its home market or a neighbour, chosen with probability
proportional to `boost[node] × (1 / last price)^0.5`. The dial sets `boost` for one market and
leaves the others at 1. It creates no money (total money was conserved in all 249 runs,
`money_conserved`). It changes only where shoppers spend, so a **load** here is demand diverted
from the market's neighbours, not new demand: what the target gains, its neighbours lose
(section 3). The dial factor is not the load. When the target's price rises, the price term pulls
shoppers back, and only the target's own and neighbouring residents can shop there, so an
eightfold factor at the hub gave a load of 4.529 ± 0.332, not 8 (section 4).
Loads are reported throughout, with factors only as labels.

**Measures** (fixed in the design before the runs; definitions stored in `settings.measures`),
for one market over the kept months:

- **Load**: spending received per resident over the economy-wide spending per resident.
- **Stagnation indicators**: unemployed share of residents; goods sold per resident per month;
  share of months with no price.
- **Volatility indicators**: sd over mean of the monthly price (months without a price ignored);
  the same for goods sold.
- **Immediate capacity**: how far price moves in proportion to spending within a month.
- **Adaptive capacity**: output's log response over the last 12 months of a 24-month push,
  divided by the push (the **adaptive elasticity**), and the months the seed-mean output path
  takes to reach half of that response (the **output half-time**).
- **Spare labour**: unemployed share over the target market and its neighbours together.

A regime boundary is claimed only where an indicator changes between adjacent loads by more than
the spread across seeds, in every seed's direction (applied in section 4).

**What "months with no price" can detect.** A market has no price in a month only when nothing
at all was spent there or nothing at all was on sale (`market.clear_market`). The indicator
fires on a zero, not on a low level, so a market with very little trade still has a price every
month. That it never moved (section 4) is therefore not evidence that no market stagnates.

**Checks not run separately.** The roadmap's one-market check, that the immediate price response
equals one over the goods on sale, holds by construction under this clearing rule: price is
month spending over goods on sale, so within the month it moves by exactly 1 / goods per coin.
It was not run as a separate experiment. The roadmap's sweeps over graph density and graph
asymmetry were replaced by the four graph kinds of section 7: ring and complete graphs (equal
degrees, sparse and full), the random graph, and the star as the most asymmetric case. Density
itself was not swept.

**Model.** Defaults unless stated: 2,000 agents, 10 markets on a random graph of density 0.3,
reach 0.5, mobility 0.05, price sensitivity 0.5. Every run discards its first 5 years.

**Experiments.**

| | Runs | Seeds | Years kept |
|---|---|---|---|
| Natural variation | 20 markets, 4,000 agents, density 0.2, no dial | 5 | 20 |
| Shock | factor 2 at the hub or the leaf, months 84 to 107, against a control | 8 | 10 |
| Load sweep | factor 1/8, 1/4, 1/2, 1, 2, 4, 8 at the hub or the leaf, held from month 0 | 5 | 15 |
| Thin markets | 500, 1,000, 2,000, 4,000, 8,000 agents (50 to 800 per market), no dial | 5 | 15 |
| Capacity drivers | the hub shock under reach 0, 0.5, 1 × mobility 0, 0.05, 0.5 | 5 | 10 |
| Structure | ring, random, complete, star at sensitivity 0.5; random at 0.25, 0.5, 1, 1.5 | 5 | 15 |

The **hub** is the market with the most neighbours and the **leaf** the one with the fewest
(lowest index on a tie). In the load sweep the hubs of the five seeds have 6, 5, 4, 3 and 4
neighbours and every leaf has 1; in the shock the hubs have 3 to 6 and every leaf has 1.

**Seeds and pairing** (stored in `settings.generators`). The graph of seed index s comes from
`default_rng([0, 0, s])` and is shared by every setting of an experiment, so seed s of every
setting runs on the same graph with the same hub and leaf. The economy draws from
`default_rng([0, experiment + 1, setting, s])`. A treated shock run and its control use the same
economy key in two separately built generators, so they are identical until the push starts at
month 84 (every stored path is exactly 0 before it) and diverge by chance as well as by the push
after it. Shock responses are per-seed log ratios treated / control, averaged over seeds. In the
load sweep, factor 1 is one unboosted run per seed that serves as the factor-1 point of both the
hub and the leaf curves; different factors use different economy keys, so seed s at two factors
shares the graph but not the random stream. "In every seed's direction" therefore compares
seed s with seed s on the same graph.

## 2. Natural variation

Twenty markets, five seeds, no dial.

**Within the month** (pooled least-squares slopes of month-to-month log changes across markets):

| Slope on log spending change | Value |
|---|---|
| Log price change, same month | 1.109 ± 0.004 |
| Log output change, same month | −0.109 ± 0.004 |
| Log output change, next month | 0.086 ± 0.007 |

The first two are one finding, not two. Spending in a market is price × goods sold, so the two
slopes add to exactly 1 by construction (they do in every seed, computed). What they say
together: within the month output does not rise with spending at all, and price takes the whole
change and a little more. That output cannot respond within the month is also seen directly in
the shock (section 3). The next-month slope is not tied by the identity, but it is not a clean
lagged response either: this month's spending change contains this month's output change, so a
noisy output that falls back next month produces a positive slope with no causal lag. The 0.086
is consistent with a small lagged response, with mean reversion of output noise, or with both;
these runs do not separate them.

**Across markets.** Log mean output on log mean spending has a slope of 1.124 ± 0.035 (the
cross-market elasticity, [1.088 to 1.172]): markets that receive more spending sell more than
proportionally more goods, so their price is lower. The natural range is narrow: loads run from
0.637 ± 0.040 to 1.433 ± 0.178, a factor of 2.26 ± 0.31 between a seed's highest and lowest
market (computed per seed from the stored minimum and maximum).

| Correlation across markets, per seed | Mean ± sd | Seeds |
|---|---|---|
| Load and mean price | −0.554 ± 0.173 | −0.71 to −0.29 |
| Load and price sd / mean | −0.432 ± 0.198 | −0.68 to −0.20 |
| Load and unemployed share | −0.635 ± 0.118 | −0.81 to −0.52 |
| Price sd / mean and 1 / √(mean output) | 0.453 ± 0.205 | 0.24 to 0.71 |

All four have the same sign in all five seeds. Within the natural range, the markets that
receive more spending per resident are cheaper, calmer and have less unemployment. Mean price
runs from 43.6 ± 1.0 to 54.7 ± 1.4, and price sd / mean from 0.313 ± 0.007 to 0.586 ± 0.086;
the most volatile market is always far more volatile than the calmest, and volatility goes with
thin trade (last row).

## 3. Response to a push

Demand factor 2 at the hub or at the leaf for 24 months (months 84 to 107), then released;
eight seeds, each against its own control. Log ratios treated / control.

![Spending, price and output of the target and its neighbours, treated over control](figures/05-shock_paths.png)

| | Hub | Leaf |
|---|---|---|
| Push: log spending ratio over the 24 months | 0.389 ± 0.088 | 0.460 ± 0.111 |
| Price, first 3 months | 0.261 ± 0.136 | 0.211 ± 0.139 |
| Price, last 12 months of the push | 0.129 ± 0.087 | 0.270 ± 0.116 |
| Output, last 12 months of the push | 0.275 ± 0.144 | 0.297 ± 0.194 |
| Adaptive elasticity (output / push, per seed) | 0.685 ± 0.284 | 0.646 ± 0.358 |
| Output half-time, months (one number, no spread) | 2 | 4 |
| Price, months 120 to 131 (12 to 24 months after release) | 0.014 ± 0.182 | −0.106 ± 0.171 |

**The push.** A factor 2 on the choice weight did not double spending. Spending rose to
exp(0.389) = 1.48 times the control at the hub and exp(0.460) = 1.58 times at the leaf (computed
from the stored mean log ratios), against a log ratio of 0.693 for a doubling.

**At once.** In the first month of the push the output ratio is exactly 0 in every seed and the
price ratio equals the spending ratio (computed from the stored paths): goods on sale were made
before the push, so the first month is all price. Over the first 3 months price rose by 0.261 ±
0.136 at the hub and 0.211 ± 0.139 at the leaf (positive in 8 of 8 and 7 of 8 seeds).

**How far output follows, and how fast.** By the last year of the push output had risen by 0.275
± 0.144 at the hub (8 of 8 seeds) and 0.297 ± 0.194 at the leaf (7 of 8): about two thirds of
the push, adaptive elasticity 0.685 ± 0.284 and 0.646 ± 0.358. The output half-time is 2 months
at the hub and 4 at the leaf. It is a single number from the seed-mean output path and carries
no spread, so the difference between 2 and 4 cannot be judged against chance. At the hub, price
fell back as output came in (0.261 in the first 3 months, 0.129 in the last 12); the per-seed
difference, 0.132 ± 0.209 (computed), does not exceed its spread. At the leaf price did not fall
back (0.211, then 0.270).

**Hub against leaf.** Paired per seed (computed: hub minus leaf on the same graph and the same
control), no response differs beyond the seed spread: push −0.070 ± 0.102, price over the last
12 months −0.141 ± 0.163 (hub lower in 6 of 8 seeds), adaptive elasticity 0.039 ± 0.529. In a
two-year doubling the hub and the leaf cannot be told apart; the held sweep of section 4 can.

**On release.** Over the first 12 months after release (months 108 to 119, computed as per-seed
means of the stored paths) the hub's spending ratio is 0.025 ± 0.130, its price −0.096 ± 0.113
and its output 0.120 ± 0.217; the leaf's are 0.124 ± 0.164, −0.086 ± 0.179 and 0.209 ± 0.153.
The leaf's output stays above the control in 7 of 8 seeds that first year, while its price is
slightly below: consistent with the extra producers outlasting the extra demand for some months.
By months 120 to 131 the stored price ratios (0.014 ± 0.182 and −0.106 ± 0.171) are within the
seed spread of 0, and over months 132 to 179 the output ratios are 0.043 ± 0.107 and 0.012 ±
0.071 (computed). After release the seed spread of every path stays large, because treated and
control runs have diverged by chance.

**What the neighbours lose** (neighbour paths: log ratio of the mean over the target's
neighbours; computed as per-seed means over months 84 to 107). The hub's neighbours lost
spending, −0.113 ± 0.053, and output, −0.089 ± 0.056, in 8 of 8 seeds. The leaf's single
neighbour lost spending, −0.089 ± 0.066, and output, −0.115 ± 0.100, in 7 of 8. Neighbour prices
did not move beyond the spread (−0.021 ± 0.050 and 0.026 ± 0.128). The push moved demand and
production from the neighbours to the target; it did not add any.

**Labour and residents.** The leaf's unemployed share fell during the push, −0.016 ± 0.013 (8 of
8 seeds, computed from the stored path); the hub's did not move beyond the spread (0.004 ±
0.012). Residents and firm counts did not change beyond the spread at either target.

## 4. Across loads

The dial held at one market from month 0 for 20 years, measured over the last 15; five seeds.

![Mean price, price sd / mean, unemployed share and goods sold per resident against load](figures/05-load_sweep.png)

**Hub**

| Factor | Load | Mean price | Price sd / mean | Output sd / mean | Goods / resident | Unemployed share | Spare labour |
|---|---|---|---|---|---|---|---|
| 1/8 | 0.284 ± 0.066 | 30.9 ± 2.4 | 0.754 ± 0.189 | 0.287 ± 0.042 | 0.397 ± 0.114 | 0.263 ± 0.008 | 0.253 ± 0.006 |
| 1/4 | 0.483 ± 0.099 | 35.5 ± 2.6 | 0.481 ± 0.075 | 0.259 ± 0.064 | 0.575 ± 0.153 | 0.262 ± 0.008 | 0.255 ± 0.003 |
| 1/2 | 0.807 ± 0.160 | 40.7 ± 3.8 | 0.409 ± 0.072 | 0.215 ± 0.025 | 0.833 ± 0.234 | 0.251 ± 0.006 | 0.252 ± 0.005 |
| 1 | 1.400 ± 0.296 | 46.9 ± 3.5 | 0.337 ± 0.044 | 0.227 ± 0.044 | 1.247 ± 0.373 | 0.243 ± 0.006 | 0.249 ± 0.004 |
| 2 | 2.231 ± 0.287 | 49.8 ± 4.9 | 0.327 ± 0.045 | 0.221 ± 0.048 | 1.880 ± 0.484 | 0.229 ± 0.010 | 0.238 ± 0.006 |
| 4 | 3.375 ± 0.371 | 55.5 ± 4.3 | 0.304 ± 0.045 | 0.182 ± 0.024 | 2.503 ± 0.494 | 0.221 ± 0.007 | 0.235 ± 0.010 |
| 8 | 4.529 ± 0.332 | 58.9 ± 4.6 | 0.314 ± 0.054 | 0.186 ± 0.049 | 3.169 ± 0.479 | 0.205 ± 0.007 | 0.224 ± 0.014 |

**Leaf**

| Factor | Load | Mean price | Price sd / mean | Output sd / mean | Goods / resident | Unemployed share | Spare labour |
|---|---|---|---|---|---|---|---|
| 1/8 | 0.150 ± 0.009 | 25.0 ± 2.4 | 0.830 ± 0.219 | 0.310 ± 0.038 | 0.264 ± 0.024 | 0.310 ± 0.007 | 0.280 ± 0.005 |
| 1/4 | 0.251 ± 0.018 | 34.2 ± 7.7 | 1.405 ± 1.345 | 0.309 ± 0.063 | 0.339 ± 0.019 | 0.291 ± 0.014 | 0.271 ± 0.013 |
| 1/2 | 0.422 ± 0.017 | 39.2 ± 2.3 | 0.549 ± 0.103 | 0.245 ± 0.025 | 0.449 ± 0.020 | 0.281 ± 0.005 | 0.266 ± 0.005 |
| 1 | 0.707 ± 0.031 | 48.4 ± 3.1 | 0.414 ± 0.122 | 0.212 ± 0.042 | 0.601 ± 0.021 | 0.256 ± 0.011 | 0.253 ± 0.008 |
| 2 | 1.170 ± 0.047 | 58.7 ± 1.6 | 0.348 ± 0.054 | 0.181 ± 0.018 | 0.809 ± 0.039 | 0.224 ± 0.007 | 0.232 ± 0.004 |
| 4 | 1.853 ± 0.053 | 70.2 ± 4.4 | 0.392 ± 0.076 | 0.224 ± 0.036 | 1.084 ± 0.054 | 0.184 ± 0.006 | 0.202 ± 0.006 |
| 8 | 2.708 ± 0.139 | 84.1 ± 3.0 | 0.371 ± 0.056 | 0.152 ± 0.015 | 1.303 ± 0.029 | 0.160 ± 0.004 | 0.182 ± 0.003 |

No market went without a price in any month of any run of the sweep (share of months without a
price 0 everywhere). The leaf's price sd / mean at factor 1/4 is driven by one seed (3.748; the
other four 0.467 to 1.290).

**Factors against loads.** A 64-fold range of factors gave a 16.4 ± 2.8-fold range of load at
the hub and 18.1 ± 1.3 at the leaf (computed per seed, load at 8 over load at 1/8). Relative to
its own unboosted load, factor 8 raised the hub's load 3.30 ± 0.43 times and the leaf's 3.83 ±
0.15 times; factor 1/8 lowered them to 0.203 ± 0.014 and 0.212 ± 0.013 (computed). The highest
load reached was 4.529 ± 0.332 at the hub and 2.708 ± 0.139 at the leaf. Loads above that were
not reached with this instrument.

**The load ceiling is structural.** The dial only reweights a shopper's choice among its own
market and that market's neighbours. A target's spending therefore comes only from the residents
of the target and of its neighbours, and can never exceed what they spend, however large the
boost. The leaf has a single neighbour, so its ceiling is low; the hub, with 3 to 6 neighbours,
draws on more residents and reaches a higher load. At factor 8 the leaf already takes most of
the choices open to it: computed from stored values, a leaf resident chooses the leaf with
probability 8 · 84.1^−0.5 / (8 · 84.1^−0.5 + p_n^−0.5) = 0.859, taking the leaf's stored mean
price at factor 8 (84.1) and, for the neighbour's price p_n, the leaf's unboosted mean price
(48.4; per seed 0.856 to 0.863, and 0.852 to 0.866 for any p_n across the natural range of mean
prices in section 2, 43.6 to 54.7). A resident of the neighbour, which has k_n options besides
the leaf, chooses the leaf with probability 0.75, 0.67 or 0.60 for k_n = 2, 3 or 4 (computed
from stored values, same method and same stand-in price for every option but the leaf). The
stored values do not include the neighbour's residents or degree, so the leaf's share of its
neighbourhood's spending is not computed. The price term damps the push but is not the only
limit: with the target's price term held equal to its neighbours', the same probabilities
would be 8/9 = 0.889 for a leaf resident and 8 / (8 + k_n) = 0.80, 0.73 or 0.67 for a
neighbour's resident, only a little higher. Holding the price term fixed would barely raise the
leaf's reachable load. Higher loads need new money at the market or an instrument that brings in
shoppers from further away.

**The boundary rule, applied.** For each indicator and each pair of adjacent factors, with Δ the
change of the seed mean: **pass** when |Δ| is larger than the larger of the two seed standard
deviations and all five per-seed changes (seed s to seed s, same graph) have the sign of Δ;
otherwise **fail**. Spare labour and mean price are not regime indicators in the design; they
are shown for reference in italics.

| Hub | 1/8–1/4 | 1/4–1/2 | 1/2–1 | 1–2 | 2–4 | 4–8 |
|---|---|---|---|---|---|---|
| Unemployed share | fail | pass ↓ | pass ↓ | fail | fail | pass ↓ |
| Goods / resident | pass ↑ | pass ↑ | pass ↑ | pass ↑ | pass ↑ | pass ↑ |
| Months without price | fail | fail | fail | fail | fail | fail |
| Price sd / mean | pass ↓ | fail* | pass ↓ | fail | fail | fail |
| Output sd / mean | fail | fail | fail | fail | fail | fail |
| *Spare labour* | fail | fail | fail | pass ↓ | fail | fail* |
| *Mean price* | pass ↑ | pass ↑ | pass ↑ | fail* | pass ↑ | fail* |

| Leaf | 1/8–1/4 | 1/4–1/2 | 1/2–1 | 1–2 | 2–4 | 4–8 |
|---|---|---|---|---|---|---|
| Unemployed share | pass ↓ | fail | pass ↓ | pass ↓ | pass ↓ | pass ↓ |
| Goods / resident | pass ↑ | pass ↑ | pass ↑ | pass ↑ | pass ↑ | pass ↑ |
| Months without price | fail | fail | fail | fail | fail | fail |
| Price sd / mean | fail | fail | fail | fail | fail | fail |
| Output sd / mean | fail | pass ↓ | fail | fail | fail | pass ↓ |
| *Spare labour* | fail | fail | pass ↓ | pass ↓ | pass ↓ | pass ↓ |
| *Mean price* | pass ↑ | fail | pass ↑ | pass ↑ | pass ↑ | pass ↑ |

\* Fails on size only, with all five seeds in the direction of Δ; it passes if the spread is
instead taken as the sd of the five paired per-seed changes. The hub's price sd / mean between
1/4 and 1/2 is the closest case: Δ = −0.073 against a spread of 0.075. With that alternative
reading of "spread" no other cell changes, and none of the conclusions below does.

What the two tables show:

- **No volatility indicator rises with load anywhere.** Every passing volatility cell is a fall.
  Above factor 1 (loads above 1.400 at the hub, 0.707 at the leaf) no volatility indicator
  passes at the hub, and at the leaf only output sd / mean, which falls between factors 4 and 8.
- **Price volatility falls with load at the hub's low end and is flat above its normal load.**
  At the hub it passes downwards at 1/8–1/4 and 1/2–1 (and narrowly fails between them) and
  fails at all three pairs above factor 1. Computed per seed as log-log slopes on load (post
  hoc: the split at factor 1 was chosen after seeing the tables), the hub's price sd / mean
  falls with slope −0.473 ± 0.167 up to factor 1 and −0.089 ± 0.104 from factor 1 up. The leaf
  shows the same shape in its slopes (−0.529 ± 0.279, then −0.030 ± 0.143) but no single pair
  passes, because its seed spread is large. About half of the hub's fall from factor 1/8 to 1,
  and three quarters of its fall from 1/4 to 1, is what thinner trade alone predicts (see
  "Trade size and the hub's low-load volatility" below).
- **Stagnation indicators change gradually, not at a threshold.** Goods per resident passes at
  every adjacent pair at both targets (12 of 12), and the leaf's unemployed share at five of six.
  A monotone effect that is large relative to the seed spread passes at every step under this
  rule, so a pass at every pair marks a gradient, not a boundary; the rule as applied cannot tell
  the two apart. The hub's unemployed share passes at three pairs, scattered across the range.
- **The price-loss indicator never moves.** The third stagnation indicator is 0 everywhere; at a
  load of 0.150 the leaf still has a price every month. Since it fires only when nothing at all
  is spent or on sale (section 1), this says that no market reached zero trade, not that no
  market stagnates.

**Trade size and the hub's low-load volatility** (post hoc: chosen after seeing the tables; all
numbers in this paragraph and table computed from stored values). A market at low load sells
fewer goods, and section 5 shows that price volatility falls with trade size alone. To separate
the two, each target's mean goods sold per month is taken as the stored goods per resident times
the stored mean residents (exact, as both are over the same kept months), and two fits compared:

- Per seed, log price sd / mean of the hub on log mean goods sold, across the seven factors:
  slope −0.412 ± 0.070 ([−0.489 to −0.316]). The thin-markets slope (section 5, five economy
  sizes) is −0.385 ± 0.032; the per-seed difference, −0.027 ± 0.088, is within the spread. The
  leaf's slope is −0.619 ± 0.310, with the spread from its factor-1/4 outlier.
- The thin-markets fit (per seed, then the five intercepts and slopes averaged: intercept 1.112,
  slope −0.385) predicts each target's price sd / mean from its goods sold. The **size-adjusted
  residual** is log observed minus log predicted, per seed.

| Factor | Hub goods / month | Hub observed | Hub predicted | Hub residual | Leaf goods / month | Leaf observed | Leaf predicted | Leaf residual |
|---|---|---|---|---|---|---|---|---|
| 1/8 | 101.2 | 0.754 | 0.534 | +0.332 ± 0.222 | 51.8 | 0.830 | 0.668 | +0.191 ± 0.263 |
| 1/4 | 137.8 | 0.481 | 0.472 | +0.018 ± 0.028 | 66.1 | 1.405 | 0.608 | +0.548 ± 0.787 |
| 1/2 | 197.6 | 0.409 | 0.409 | −0.008 ± 0.073 | 84.5 | 0.549 | 0.553 | −0.021 ± 0.180 |
| 1 | 273.6 | 0.337 | 0.360 | −0.066 ± 0.086 | 114.6 | 0.414 | 0.491 | −0.200 ± 0.251 |
| 2 | 403.8 | 0.327 | 0.309 | +0.055 ± 0.214 | 154.6 | 0.348 | 0.438 | −0.240 ± 0.162 |
| 4 | 514.5 | 0.304 | 0.278 | +0.082 ± 0.101 | 209.4 | 0.392 | 0.390 | −0.008 ± 0.199 |
| 8 | 639.2 | 0.314 | 0.255 | +0.196 ± 0.146 | 252.8 | 0.371 | 0.362 | +0.015 ± 0.154 |

Goods, observed and predicted are seed means (observed as stored); residuals are mean ± sd of
the per-seed log residuals.

What this shows:

- **Across the whole sweep, load adds nothing once size is allowed for.** Per seed, the hub's
  size-adjusted residual on log load has slope −0.025 ± 0.051 (negative in 4 of 5 seeds); the
  leaf's is −0.139 ± 0.173.
- **The hub's low-load fall is partly, not wholly, thin trade.** From factor 1/4 to 1 the size
  law predicts 0.76 of the observed fall in log price sd / mean (0.269 of 0.353, seed means);
  from 1/8 to 1 it predicts 0.50 (0.391 of 0.789). The rest is an excess at the single lowest
  factor: at 1/8 the hub is +0.33 ± 0.22 above the size prediction in log, about 1.4 times,
  positive in 5 of 5 seeds but ranging from 0.06 to 0.59. At the leaf the 1/8 excess is +0.19 ±
  0.26 (4 of 5).
- **Above normal load, size-adjusted volatility rises a little.** Per seed, over factors 1 to 8,
  the residual's slope on log load is +0.19 ± 0.13 at the hub (4 of 5 seeds) and +0.20 ± 0.14 at
  the leaf (5 of 5): raw price volatility stays flat while the extra trade predicts a further
  fall. This points the hypothesis's way, towards a market under heavy load being less calm than
  its trade size alone predicts. It is small, it does not show as a rise in raw volatility, and
  it rests on four factors per seed.

Limits: the analysis is post hoc; it applies an economy-average size law (the mean over markets
of price sd / mean against mean goods per market, across economies of different size) to one
market inside one economy; and it uses goods sold as the only measure of size, not the number of
buyers or of firms.

**Spare labour does not run out.** The lowest spare labour reached is 0.182 ± 0.003 (leaf, factor
8; the lowest single seed 0.176, computed from stored values), with 0.160 ± 0.004 of the leaf's
own residents still unemployed. At the hub the lowest is 0.224 ± 0.014 (factor 8). The
economy-wide unemployed share stays between 0.247 and 0.258 at every factor and target; the one shift beyond the seed
spread is the leaf at factor 8, 0.2575 ± 0.0032 against 0.2503 ± 0.0026 at factor 1 (higher in
5 of 5 seeds, computed difference 0.0072 ± 0.0046). What happens once labour runs out was not
reached. Output follows load less than proportionally while a fifth of the labour around the
target is idle, so in these runs output is not limited by the number of unemployed. A likely
limit is the hiring rule itself: an unemployed agent is hired only by someone holding more than
the mean wage, so output can grow only as fast as employers with that much money appear. This is
not tested here.

**Why high-load volatility could hardly appear in these runs.** Three features of the model as
run work against it:

- *Nothing binds.* Each month every good on sale is sold, at month spending over goods on sale;
  there is no inventory, no rationing and no output ceiling other than the number of workers
  employed, and labour never ran short (spare labour at least 0.176 in every seed, above). A
  market under heavy load does not hit any limit that could make it lurch.
- *More load means more averaging.* Heavier load brings more shoppers and, as output follows,
  more goods, so both sides of the price ratio are sums over more agents and average out. This is
  the size effect above, and it acts against volatility exactly where load is high.
- *The price feedback weakens as the target's share rises.* A shopper chooses a market with
  probability s proportional to boost × price^−θ (θ = 0.5), and the elasticity of s with respect
  to that market's own price is −θ (1 − s). As the dial raises the target's share of choices, its
  price feedback fades: for a leaf resident, s goes from 0.5 unboosted (with the stand-in
  neighbour price above, which equals the leaf's own price at factor 1) to 0.859 at factor 8
  (computed from stored values, above), and the elasticity from −0.25 to −0.071. That
  feedback drives the price oscillation that section 7 shows is the model's main source of
  volatility, so the instrument weakens it precisely where the hypothesis expects volatility.

So "no volatile regime at high load" is not a finding of these runs: the high-load arm of the
hypothesis was not tested.

**Residents.** The hub's residents fall as its load rises (log-log slope on load −0.073 ± 0.044,
negative in every seed, computed, post hoc), though no adjacent pair passes the rule; the
leaf's do not change (−0.002 ± 0.006). This is consistent with the migration rule, under which unemployed
agents move towards markets with more employment per resident and a lower last price, so a hub
whose price is pushed up loses some residents; it is not tested separately.

## 5. Thin markets

No dial; the same ten-market economy at five sizes.

![Price sd / mean against market size](figures/05-thin_markets.png)

| Agents | Per market | Goods sold per market per month | Price sd / mean, mean over markets | Output sd / mean | Economy price sd / mean |
|---|---|---|---|---|---|
| 500 | 50 | 42.2 ± 0.3 | 0.741 ± 0.034 | 0.364 ± 0.024 | 0.109 ± 0.005 |
| 1,000 | 100 | 84.9 ± 0.3 | 0.546 ± 0.043 | 0.287 ± 0.017 | 0.088 ± 0.004 |
| 2,000 | 200 | 170.8 ± 0.7 | 0.409 ± 0.027 | 0.231 ± 0.018 | 0.074 ± 0.004 |
| 4,000 | 400 | 342.5 ± 1.3 | 0.319 ± 0.013 | 0.189 ± 0.010 | 0.064 ± 0.003 |
| 8,000 | 800 | 687.3 ± 2.1 | 0.254 ± 0.021 | 0.152 ± 0.014 | 0.050 ± 0.004 |

Volatility falls with size at every step. If it were purely a small-numbers effect, price sd /
mean would scale as one over the square root of trade, a slope of −0.5 on log axes. The measured
slope of log price sd / mean on log goods sold per market is **−0.385 ± 0.032** (per seed,
[−0.419 to −0.346]). All five seeds are above −0.5; the difference, 0.115, is 3.6 times the
seed sd (computed; one-sample t = 8.05 on 4 degrees of freedom, p = 0.0013). Volatility falls
more slowly than a small-numbers effect alone predicts.

This means part of the volatility does not shrink with size. That is likely a component of
volatility set by the price rule rather than by the number of traders: the cobweb swing of the
shopping rule (section 7) is a feedback that does not average out with more agents. Two computed
checks are consistent with this. The per-seed slopes between adjacent sizes flatten from −0.44
(500 to 1,000 agents) to −0.33 (4,000 to 8,000), means of noisy local slopes. A fit per seed of
(price sd / mean)² = a / output + b gives a floor b with a square root of 0.14 to 0.23, near the
values at the largest size. Output sd / mean falls with slope −0.310 ± 0.011 and the economy-wide
price sd / mean with −0.267 ± 0.030 (computed the same way), both further from −0.5.

Thin trade remains a large part of volatility within the default economy: in the natural runs
price sd / mean correlates with 1 / √(mean output) across markets at 0.453 ± 0.205 (section 2).
Applied to a single market across loads, the same size law accounts for much of the hub's
low-load volatility (section 4, "Trade size and the hub's low-load volatility").

## 6. What sets capacity

The hub shock (factor 2, 24 months) under three hiring reaches and three mobilities; five seeds.
Reach is the weight of a candidate employer in a neighbouring market relative to one in the
same market; mobility is the monthly chance that an unemployed agent considers moving.

![Adaptive elasticity and output half-time under reach and mobility](figures/05-capacity_drivers.png)

| Reach | Mobility | Push | Adaptive elasticity | Half-time (months, no spread) | Price, last 12 months | Residents, last 12 months |
|---|---|---|---|---|---|---|
| 0 | 0 | 0.377 ± 0.091 | 0.103 ± 0.054 | 3 | 0.354 ± 0.109 | 0 ± 0 |
| 0 | 0.05 | 0.331 ± 0.053 | 0.040 ± 0.127 | 1 | 0.322 ± 0.100 | −0.006 ± 0.007 |
| 0 | 0.5 | 0.370 ± 0.040 | 0.044 ± 0.218 | 1 | 0.355 ± 0.083 | 0.007 ± 0.066 |
| 0.5 | 0 | 0.399 ± 0.068 | 0.767 ± 0.321 | 3 | 0.126 ± 0.085 | 0 ± 0 |
| 0.5 | 0.05 | 0.442 ± 0.129 | 0.830 ± 0.168 | 2 | 0.093 ± 0.054 | −0.004 ± 0.008 |
| 0.5 | 0.5 | 0.384 ± 0.072 | 0.748 ± 0.223 | 1 | 0.121 ± 0.061 | −0.031 ± 0.041 |
| 1 | 0 | 0.381 ± 0.121 | 0.635 ± 0.317 | 1 | 0.101 ± 0.097 | 0 ± 0 |
| 1 | 0.05 | 0.389 ± 0.111 | 0.888 ± 0.283 | 1 | 0.085 ± 0.073 | 0.003 ± 0.011 |
| 1 | 0.5 | 0.418 ± 0.114 | 0.815 ± 0.371 | 6 | 0.065 ± 0.145 | −0.066 ± 0.019 |

**Reach is what sets adaptive capacity.** With reach 0 (firms hire only in their own market)
output barely follows the push, and price carries it: pooled over the three mobilities, adaptive
elasticity 0.062 ± 0.141 and price over the last 12 months 0.344 ± 0.092 (computed, 15 runs).
With reach 0.5 these are 0.782 ± 0.230 and 0.113 ± 0.065, and with reach 1, 0.779 ± 0.321 and
0.084 ± 0.102. From reach 0 to 0.5 the adaptive elasticity rises by 0.664 ± 0.337, 0.790 ±
0.190 and 0.704 ± 0.288 at mobility 0, 0.05 and 0.5 (computed, per seed on the same graph), in 5
of 5 seeds each time. From 0.5 to 1 nothing changes beyond the spread. So adaptive capacity is
whether a market can hire from its neighbours at all, and saturates once it can.

**Mobility does not change adaptive capacity measurably.** No mobility step changes the adaptive
elasticity beyond the seed spread at any reach (computed per seed, largest mean change 0.253 ±
0.537). Mobility does change residents: with mobility 0 they cannot move (exactly 0), and at
reach 1 and mobility 0.5 the pushed hub loses residents, −0.066 ± 0.019 (5 of 5 seeds),
consistent with the migration rule's dislike of a high price (section 4).

The half-times run from 1 to 6 months. Each is one number from the seed-mean path, with no
spread, and no pattern across the grid is visible in them.

## 7. Graph shape and price sensitivity

No dial; five seeds. Ring and complete graphs have equal degrees; the star is one hub with nine
leaves.

![Market, economy and total-output volatility by graph kind and by price sensitivity](figures/05-structure.png)

| Graph | Price sd / mean, mean over markets | Economy price sd / mean | Total output sd / mean | Unemployed share | Months with a price-less market |
|---|---|---|---|---|---|
| Ring | 0.390 ± 0.036 | 0.075 ± 0.003 | 0.020 ± 0.002 | 0.249 ± 0.003 | 0 |
| Random | 0.409 ± 0.053 | 0.072 ± 0.010 | 0.020 ± 0.002 | 0.249 ± 0.002 | 0 |
| Complete | 0.445 ± 0.029 | 0.075 ± 0.005 | 0.021 ± 0.004 | 0.249 ± 0.003 | 0 |
| Star | 0.603 ± 0.098 | 0.093 ± 0.008 | 0.023 ± 0.002 | 0.266 ± 0.004 | 0 |

**Shape mostly does not matter; the star does.** Among ring, random and complete graphs the only
difference beyond the seed spread is market price volatility between the ring and the complete
graph (0.390 against 0.445; the per-seed ranges overlap); the economy-wide measures and
unemployment do not differ. The star differs from all three: market price volatility 0.603 ±
0.098 (every star seed, 0.555 to 0.778, above every seed of the other three), economy-wide price
volatility 0.093 ± 0.008 against 0.072 to 0.075 (a difference of about twice the larger sd), and
unemployment 0.266 ± 0.004 against 0.249 (every star seed above every other seed). Total output
volatility is 0.020 to 0.023 for every shape; the star's is above the ring's and the random
graph's by slightly more than the larger sd (0.0027 and 0.0025 against 0.0023), a marginal
difference. Likely reason: nine of the star's
ten markets are leaves, and section 4 shows leaves are the more volatile, higher-priced markets
at a given load. Not tested separately. A second, independent run of the random graph at the
same sensitivity (the price-sensitivity family below) gave 0.382 ± 0.029 against 0.409 ± 0.053,
a measure of run-to-run noise.

| Price sensitivity | Price sd / mean, mean over markets | Economy price sd / mean | Total output sd / mean | Unemployed share | Months with a price-less market |
|---|---|---|---|---|---|
| 0.25 | 0.363 ± 0.017 | 0.068 ± 0.005 | 0.018 ± 0.002 | 0.249 ± 0.004 | 0 |
| 0.5 | 0.382 ± 0.029 | 0.070 ± 0.006 | 0.019 ± 0.002 | 0.250 ± 0.004 | 0 |
| 1 | 1.334 ± 0.159 | 0.132 ± 0.020 | 0.067 ± 0.017 | 0.272 ± 0.005 | 0.204 ± 0.068 |
| 1.5 | 1.477 ± 0.289 | 0.201 ± 0.060 | 0.133 ± 0.040 | 0.273 ± 0.006 | 0.581 ± 0.127 |

**Where the stage 2a oscillation sits.** The cobweb swing found in stage 2a (spending chases last
month's cheap markets) appears between sensitivity 0.5 and 1: market price volatility rises by
0.953 ± 0.164 (computed, 5 of 5 seeds), some market is without a price in a fifth of months, and
total output volatility rises from 0.019 to 0.067. Under the boundary rule of section 4 (each
seed against itself, the four sensitivities sharing a graph per seed; computed from stored
values),
the step from 0.5 to 1 passes for every measure in the table (market price sd / mean: Δ 0.953
against a larger sd of 0.159, 5 of 5 seeds), the step from 0.25 to 0.5 passes for none, and the
step from 1 to 1.5 passes for economy price sd / mean, total output sd / mean and months with a
price-less market only. This is the one clean regime boundary in these runs, and it lies in
price sensitivity, not in load. On the same measure, no load in section 4
comes near it: the highest seed-mean price volatility in the sweep, outside the one-seed outlier
at the leaf's factor 1/4, is 0.830 ± 0.219 (the leaf at load 0.150), and no market there ever
lost its price. The largest volatility in this model comes from the price rule, not from load.

## 8. Verdict

**No regime structure in load over the loads reached (0.28 to 4.5 times the economy mean at the
hub, 0.15 to 2.7 at the leaf), with the high-load arm of the hypothesis untested.**

The reasons, from section 4 unless stated:

1. **Every indicator moves smoothly with load.** Goods per resident rises and unemployment falls
   at every factor at both targets; price and output volatility fall or stay flat. Every step
   that exceeds the seed spread has the same direction as the overall trend; the few steps
   against it (for example the leaf's price sd / mean at factor 1/4) are within the spread.
2. **The boundary rule, as applied, cannot tell a gradient from a boundary.** It passes wherever
   a monotone effect is large relative to the seed spread: goods per resident passes at all 12
   adjacent pairs, and the leaf's unemployed share at five of six. Reading passes at every pair
   as a "graded response" rather than as boundaries means that the rule finds no regime.
3. **The one boundary-shaped feature is largely thin trade.** The hub's price volatility falls
   beyond the spread at the lowest loads and is flat above its normal load. Allowing for trade
   size (post hoc), size accounts for three quarters of the fall from factor 1/4 to 1 and half
   of the fall from 1/8 to 1, and the size-adjusted residual has no trend in load across the
   sweep (−0.025 ± 0.051). What remains is an excess at the single lowest factor (+0.33 ± 0.22
   in log, 5 of 5 seeds), one point rather than a range.
4. **The leaf's price volatility never passes the rule** at any pair.
5. **Defining regimes after the fact is excluded.** The design's anti-goal forbids redefining
   "stagnant", "smooth" and "volatile" after seeing the results; calling the low-load end a
   regime because it is where volatility is highest would do exactly that.
6. **High-load volatility could hardly appear in this model as run.** Nothing binds (every good
   is sold, no inventory or output ceiling, spare labour at least 0.176 in every seed), more load
   means more averaging on both sides of the price ratio, and the dial weakens the target's price
   feedback as its share of choices rises, which is the feedback behind the model's main source
   of volatility (section 7). The ceiling on load is set by the target's neighbourhood, not
   reached by running out of capacity. "No volatile regime at high load" is therefore an untested
   arm of the hypothesis, not a finding. Up to the loads reached, 3.30 ± 0.43 (hub) and 3.83 ±
   0.15 (leaf) times the market's own normal load, no volatility indicator rises beyond the seed
   spread.

**The close alternative** is the reading "regimes exist but differently": low load as a stagnant
and volatile end, and a calm range above normal load. It would be favoured if the hub's excess
over the size law at the lowest load held up with more seeds and finer factors below 1/4, if the
leaf showed the same, or if some indicator changed sharply at one load and not at its
neighbours.

**Where a clean boundary does appear** is in price sensitivity, not in load: between sensitivity
0.5 and 1 every measure of section 7 passes the boundary rule, with the price oscillation and
months in which some market has no price appearing there (section 7).

**Does a single load number predict a market's behaviour? No.** At similar loads the hub and
the leaf behave differently, and natural variation and the dial give opposite signs for price.

- *Hub against leaf at similar loads* (computed, each hub factor against the next-higher leaf
  factor, per seed on the same graph). From the hub at factor 1 against the leaf at factor 2
  upward, the leaf's load is lower than the hub's in 5 of 5 seeds, yet its price is higher by
  11.8 ± 3.8, 20.3 ± 5.6 and 28.6 ± 4.7 and its unemployed share lower by 0.019 ± 0.010, 0.045 ±
  0.011 and 0.061 ± 0.008, all in 5 of 5 seeds. Price rises and unemployment falls with load on
  both curves, so at equal load these gaps would be at least as large. The leaf converts load
  into output with a log-log slope of 0.562 ± 0.022 against the hub's 0.756 ± 0.047 (goods per
  resident on load, per seed over the seven factors, computed, post hoc), and into price with
  0.404 ± 0.040 against 0.230 ± 0.049. Price volatility at similar loads does not differ beyond
  the seed spread below the hub's normal load; at the two highest pairs the leaf's is higher by 0.065 ±
  0.077 and 0.067 ± 0.046 (5 of 5 seeds each), the second beyond the spread.
- *Natural variation against the dial.* Across markets in the natural runs, higher load goes
  with a *lower* price (correlation −0.554 ± 0.173, negative in 5 of 5 seeds); under the dial,
  higher load gives a *higher* price at both targets (the slopes above, positive in every seed).
  Natural differences in load come with differences in output (cross-market elasticity 1.124 ±
  0.035, above 1), diverted load does not (0.756 and 0.562, below 1). Unemployment and price
  volatility fall with load in both. So load predicts the direction of unemployment and of
  volatility, but not the price, and not the levels: those depend on where the market sits in
  the graph and on where the load comes from.

**What "carrying capacity" turned out to be.** Not a ceiling but a response curve: the share of
added demand that a market turns into output rather than price, at each time scale.

| Time scale | Output share of a spending change | Source |
|---|---|---|
| Within the month | none (price takes 1.109 ± 0.004) | natural, section 2 |
| Last year of a 24-month doubling | 0.685 ± 0.284 (hub), 0.646 ± 0.358 (leaf) | shock, section 3 |
| Held for 15 years, across loads | 0.756 ± 0.047 (hub), 0.562 ± 0.022 (leaf) | sweep slopes, computed, post hoc, section 4 |
| Last year of a doubling, reach 0 | 0.062 ± 0.141 | capacity drivers, computed, section 6 |

The rest goes into price. The curve is set mainly by whether firms can hire from neighbouring
markets (section 6) and differs between a hub and a dead end in the held sweep (section 4). It
does not run into a labour limit in the loads reached: spare labour is lowest at 0.182 ± 0.003.
No ceiling of capacity was found because none was reached; the ceiling that was found is the
dial's, set by how many residents can shop at the target (section 4).

## 9. What this means for the thesis

`docs/foundation.md`, section 5, currently says:

> Each market has a carrying capacity, and the ratio of flow to capacity sets its regime:
> stagnant, smooth, or volatile.

A proposal for the project owner, limited to what sections 2 to 8 support:

> Each market turns the demand that reaches it partly into output and partly into price: within
> a month all of it goes into price; over a year or more, at the markets tested, about two thirds
> goes into output, and almost none when firms cannot hire from neighbouring markets. Price
> volatility falls as trade thickens, somewhat more slowly than small numbers alone predict.
> Across the loads reached (up to about 4.5 times the economy mean at a hub, 2.7 at a dead end)
> no distinct stagnant, smooth or volatile range appears, and no market reached a binding
> capacity, so the volatile end of the hypothesis was not tested. The largest volatility found
> comes from how strongly shoppers chase low prices, not from load. Load alone does not predict
> a market's price: where it sits in the graph and where its demand comes from change it.

The numbers behind it: within the month price takes 1.109 ± 0.004 of a spending change (section
2); output takes 0.685 ± 0.284 (hub) and 0.646 ± 0.358 (leaf) of a two-year doubling by its last
year, and 0.756 ± 0.047 (hub) and 0.562 ± 0.022 (leaf) across loads held for 15 years (sections
3 and 4), against 0.062 ± 0.141 with hiring reach 0 (tested at the hub, section 6); price sd /
mean falls with trade size at a log-log slope of −0.385 ± 0.032 against −0.5 for small numbers
alone (section 5); the highest loads reached are 4.529 ± 0.332 and 2.708 ± 0.139, and spare
labour never fell below 0.176 in any seed (section 4); and the largest volatility, market price sd /
mean 1.334 ± 0.159 at sensitivity 1 against at most 0.830 ± 0.219 in the load sweep outside one
outlier seed, comes from price sensitivity (section 7).

This is a proposal about the wording only, and remains the project owner's decision. The
volatile end of the original sentence is neither confirmed nor refuted: it was not tested above
loads of 4.5 at the hub and 2.7 at the leaf, and in this model as run high-load volatility could
hardly appear (section 4).

## 10. Open questions

1. **Higher loads.** The dial did not push a market past a load of 4.5 at the hub or 2.7 at the
   leaf. The main limit is structural: only the target's own and neighbouring residents can shop
   there, and at factor 8 the leaf already takes most of their choices (section 4). Its own
   price pulls shoppers back too, but holding the price term fixed for the target would barely
   raise the leaf's reachable load. Only new money at a market (stage 3) or an instrument that
   brings shoppers from further away would reach higher loads. Testing the volatile end would
   also need something that can bind at high load, such as an output or labour limit, since in
   the model as run nothing does.
2. **What limits output growth while labour is idle?** The hiring rule (only an agent holding
   more than the mean wage can hire) is the likely limit (section 4). Recording hires refused
   for want of money at the target would test it.
3. **The size-independent part of volatility.** Repeating the thin-market sweep at price
   sensitivity 0.25 would show whether the shortfall from −0.5 (section 5) shrinks as the cobweb
   swing weakens.
4. **The next-month output slope.** Separating a genuine lag from mean reversion of output noise
   (section 2) needs a measure that does not share a term between its two sides, for example
   output change on the previous month's price change.
5. **Hub against leaf in a short push.** The two-year doubling could not tell the hub and the
   leaf apart (section 3); the held sweep could. Whether that is a matter of time or of seeds is
   open; more seeds of the shock would settle it.
6. **The lowest loads.** The hub's price volatility at factor 1/8 is about 1.4 times what its
   trade size predicts (5 of 5 seeds, wide spread), and the leaf's price volatility has too much
   seed spread to pass the rule, mainly from one seed at factor 1/4. More seeds and finer factors
   below 1/4 would show whether this excess is real and shared by the leaf, which is what would
   favour the reading "regimes exist but differently" (section 8).
7. **A boundary rule that separates gradients from boundaries.** The rule as applied passes at
   every step of any strong monotone trend. A test for a change of slope, or for a step larger
   than the trend predicts from its neighbours, would be needed before a boundary in load could
   be claimed.

# Flows between markets: what is net, what is circular, and what the spending potential follows

Every measured number below comes from `results/flow_measurement.json`, written by
`uv run python experiments/flow_measurement.py --out results` (seed 0, full mode, wall time
2,236.5 s: sweep 728.9 s, flow structure 179.2 s, 30-market runs 964.4 s, regular graphs
361.2 s). `results/` is git-ignored, so the command regenerates it; the figures in
`docs/results/figures/` with a `03-` prefix are copies of the PNGs it writes. (The graph
figure's title was split onto two lines after the run started; that one figure was redrawn
from the JSON and the same graph with the committed plotting code, nothing else changed.) Where a number is
not a field of the JSON but is computed from its fields (for example from the per-market
`rows`), the text says so.

Common settings: the model defaults (100 coins per agent, wages 10 to 90, output revenue,
reach 0.5, mobility 0.05, price sensitivity 0.5) unless a section says otherwise. Every run
draws its graph and then its economy from `default_rng([0, experiment, run_index])`, so each
seed is a fresh graph as well as a fresh economy. The first 5 years of every run are discarded;
flows and potentials are summed over the remaining months. "a ± b" is the mean and the sample
standard deviation (ddof 1) over seeds, with the number of seeds stated. Money was conserved in
every run (`final_total_money` equals the initial total in all 90 runs).

Definitions (from `src/econostockes/flows.py`): for one flow type, the net flow on an edge is
money moved i to j minus money moved j to i. **Net over gross** (`counterflow_balance`) is the
sum over pairs of |net| divided by the total flow. **Divergence over gross** is the sum over
markets of |inflow - outflow|, halved, over the total flow. The **potential** is the
least-squares fit net(i to j) ≈ φ_i - φ_j over edges; money runs from high to low potential,
so a market that draws net spending has a *low* spending potential. The **circular share** is
the squared size of what the potential leaves unexplained over the squared size of the net flow.

Background, not a result: a single diagnostic run made before this stage (one seed, default
graph, not stored anywhere) suggested that total flow is balanced edge by edge, that net
spending points at the best-connected market and that net wages point back. The experiments
below test that across seeds and ask what drives it.

## 1. Is 0.5 calm?

`sensitivity_sweep`: N = 2,000, 10 markets, random graph (density 0.3), 20 years, 5 seeds per
sensitivity, each seed a fresh graph (9 to 18 edges).

| `price_sensitivity` | Price dispersion | Share of months with a price-less market | Lag-1 autocorrelation of log price | Unemployed share |
|---|---|---|---|---|
| 0.0 | 0.342 ± 0.022 | 0.000 ± 0.000 | +0.214 ± 0.035 | 0.248 ± 0.002 |
| 0.25 | 0.340 ± 0.010 | 0.000 ± 0.000 | -0.052 ± 0.026 | 0.250 ± 0.002 |
| 0.5 | 0.356 ± 0.021 | 0.000 ± 0.000 | -0.273 ± 0.045 | 0.248 ± 0.003 |
| 0.75 | 0.502 ± 0.021 | 0.000 ± 0.000 | -0.610 ± 0.018 | 0.250 ± 0.003 |
| 1.0 | 1.195 ± 0.082 | 0.224 ± 0.104 | -0.743 ± 0.018 | 0.270 ± 0.002 |
| 1.5 | 1.233 ± 0.095 | 0.563 ± 0.062 | -0.671 ± 0.022 | 0.275 ± 0.004 |

Price-less months occur only at sensitivity 1.0 and 1.5, in every seed there (0.150 to 0.400 at
1.0, 0.506 to 0.656 at 1.5), and in no seed at 0.75 or below. At 0.5 the price dispersion
(0.356) is within the seed spread of 0 and 0.25, and no month in any of the five seeds has a
market without a price. In that sense, for price-less months and for dispersion, 0.5 is calm.
It is not calm in the sense of oscillation: the lag-1 autocorrelation of log price is already
clearly negative at 0.5 (-0.273 ± 0.045, seeds -0.34 to -0.22) against 0.25 (-0.052 ± 0.026,
seeds -0.08 to -0.01), with no overlap between the seeds, so prices already swing from month to
month at the default.

The stage 2a single-seed picture holds. Its values at 0.5 (0.381, 0.000, -0.279) and 1.0
(1.241, 0.261, -0.725) lie within or close to these five-seed ranges, and the jump in
dispersion and droughts between 0.5 and 1 is there in every seed. The new 0.75 setting places
the change more precisely: at 0.75 there are still no droughts but dispersion has risen to
0.502 and the autocorrelation to -0.610, so the swing is already well developed below 1. The
margin between the default and the first droughts is therefore one sweep step (0.25), not the
factor of two the stage 2a table suggested. The autocorrelation becomes steadily more negative
from 0 to 1 and is again less negative at 1.5 (-0.671) than at 1.0 (-0.743); with five seeds
the difference (about 0.07, sd about 0.02 each) is consistent with being real, but I did not
test why. The unemployed share rises from about 0.25 to 0.27 once droughts appear. Where
between 0.75 and 1.0 droughts begin is not settled; a sweep at 0.8, 0.85, 0.9, 0.95 would
settle it.

![Price statistics against price sensitivity](figures/03-price_sensitivity_sweep.png)

## 2. The shape of the flow

`flow_structure`: defaults, 10 markets, random graph, 30 years (25 measured), 5 seeds.

| Flow type | Share of cross-market flow | Net over gross | Divergence over gross | Circular share |
|---|---|---|---|---|
| Spending | 0.6945 ± 0.0049 | 0.0949 ± 0.0184 | 0.0765 ± 0.0189 | 0.0112 ± 0.0098 |
| Wages | 0.3051 ± 0.0049 | 0.2144 ± 0.0437 | 0.1745 ± 0.0428 | 0.0021 ± 0.0025 |
| Migration | 0.0004 ± 0.0001 | 0.5119 ± 0.0345 | 0.3836 ± 0.0221 | 0.1903 ± 0.1586 |
| All three summed | 1 | 0.0073 ± 0.0022 | not stored | not stored |

**Total flow is balanced edge by edge, and this is close to forced.** Net over gross for the
sum of all three types is 0.0073 ± 0.0022 (0.0040 to 0.0101 over the five seeds): on each edge
the money going one way almost equals the money coming back. This confirms the diagnostic
across seeds, but it is largely an accounting consequence, not a separate finding. Over the
window, inflow minus outflow of the total flow at a market equals the change in that market's
money (tested in `tests/test_snapshots.py`), which should be small against 25 years of gross
flow once the economy is stationary. A flow with no sources or sinks is purely circular; and
since each flow type on its own is almost a pure gradient (next paragraph), their sum is almost
a gradient too. A gradient with almost no divergence on a connected graph is almost zero, so the
two potentials must nearly cancel and the summed net flow must be small on every edge. The node
divergence of the summed flow, which would show how small the change in market money actually
is, is not a stored field (a gap listed in section 8).

**Each type alone is directional, and almost entirely a slope; this is the real finding.**
About 9.5% of spending and 21.4% of wages is net. The net part of each is nearly all potential:
the circular share is 0.011 ± 0.010 for spending and 0.002 ± 0.002 for wages. Accounting does
not force this. For random net flows on a graph with E edges and V nodes (connected), the expected
circular share is (E - V + 1) / E, the share of the edge space taken by loops (a standard
property of random flows on a graph, derived from the graph sizes, not measured). For the five
graphs here (12 to 17 edges, all connected) that pure-noise level is 0.35 on average, 0.25 to
0.47 by seed (computed from the stored `n_edges` and from the graphs rebuilt from the stored
random streams, not a stored field). So each type has far less circulation than random flows
would: per type, the flow is a downhill flow with almost no loop around the graph, and the two
downhill flows run in opposite directions. Section 3 shows that spending runs down toward
well-connected markets and wages run back. Because net wages are about the same absolute
amount as net spending but come from a gross flow less than half as large, the wage flow is the
more directional of the two in relative terms.

Migration is tiny (0.04% of cross-market flow), half of it net, and its circular share varies
from 0.03 to 0.46 across seeds; with so few coins I do not interpret it.

The diagnostic quoted about 17% of spending and 39% of wages as net. Its definition of "net"
was not recorded, so I cannot say whether the difference from 9.5% and 21.4% is a definition
or a seed; the direction and the ratio of roughly two between wages and spending agree.

On 30 markets (`potential_random`, section 3, 10 seeds) the same measures are: spending net
over gross 0.1025 ± 0.0120, wages 0.1891 ± 0.0237; circular share 0.147 ± 0.045 for spending and
0.022 ± 0.009 for wages. With more markets and more loops in the graph, a larger part of the net
spending circulates, but still most of it is potential: the pure-noise level for these graphs
(124 to 154 edges, 30 nodes, all connected) is 0.78 on average, 0.77 to 0.81 by seed (computed
from the stored `n_edges` with (E - V + 1) / E, connectivity checked on the graphs rebuilt
from the stored random streams, not a stored field), five times the measured
spending share and 35 times the wage share. Total edge balance was not stored for these runs; it
was measured only on the 10-market random graphs above.

## 3. What the spending potential follows

`potential_random`: 30 markets, N = 6,000, random graph (124 to 154 edges), 20 years, 10 seeds.
Per market: spending and wage potentials, number of neighbours, mean log price and mean number
of firms over the measured months. Each variable is standardised within seed, then the 300
rows are pooled (`explain_spending`); the same fit made within each seed separately gives the
spread over seeds (`explain_spending_by_seed`, 30 rows per fit).

| Explains the spending potential | R², pooled (300 rows) | R² within seed, mean ± sd (10 seeds) | Spearman, pooled | Joint coefficient (standardised) |
|---|---|---|---|---|
| Number of neighbours alone | 0.873 | 0.875 ± 0.068 | -0.971 | -1.260 |
| Mean log price alone | 0.440 | 0.487 ± 0.204 | +0.757 | -0.090 |
| Mean number of firms alone | 0.655 | 0.661 ± 0.118 | -0.851 | +0.278 |
| All three together | 0.894 | 0.908 ± 0.034 | | |

The number of neighbours alone explains 87% of the spending potential, and the sign is
negative in every seed (Spearman -0.959 to -0.987 within seed): the more neighbours a market
has, the lower its potential, so the more net spending it draws. Price and firms explain less
alone, with the signs one would expect of a market that draws spending (lower price and more
firms where the potential is low). But both are strongly tied to the number of neighbours
(computed from the rows: within-seed Spearman between neighbours and price -0.78 ± 0.07,
between neighbours and firms +0.92 ± 0.03), and adding them to the number of neighbours raises
the pooled R² only from 0.873 to 0.894. In the joint fit the price coefficient is small and the
firms coefficient changes sign, which is what collinearity with the number of neighbours does;
I do not read those two joint coefficients as effects. The tested result is that the spending
potential follows each market's number of neighbours; price and firms add at most about two
points of R² beyond it. Returns were not measured: no return or profit-rate covariate exists in
these runs (the covariates are number of neighbours, mean log price and mean number of firms).

**Spending and wage potentials are mirror images.** The pooled Spearman correlation between
them is -0.9996 (by seed -0.999 ± 0.001), and the wage potential's fit is the spending fit
with signs reversed (number of neighbours alone R² 0.872, all three 0.892). This is consistent with
accounting rather than behaviour: inflow minus outflow of all flow types at a market equals the
change in that market's money, which is likely small over a stationary window (not stored), and
migration is negligible; so whatever net spending a market draws it likely sends back, almost
all of it as wages. The edge-by-edge balance of section 2 is a consequence of the same
accounting, not an independent reason for the mirror image. The spending potential
is also strongly tied to where money sits: within-seed Spearman with the market's mean money is
-0.933 ± 0.021, so the markets that draw spending hold more money.

**The potential is persistent on random graphs.** The spending potential of the first half of
the measured window and that of the second half have Spearman correlation 0.942 ± 0.019 (10
seeds). It is a fixed feature of each seed's graph and economy, not a fluctuation.

![One 30-market graph coloured by spending potential](figures/03-potential_graph.png)

![Spending potential against neighbours, price and firms](figures/03-potential_vs_properties.png)

## 4. Without connectivity differences: the evidence is mixed

`potential_regular`: 10 markets, N = 2,000, defaults, 20 years, 5 seeds per graph kind; ring
(10 edges, every market 2 neighbours), complete (45 edges, every market 9 neighbours) and, for
comparison, random graphs of the same size (11 to 18 edges). `potential_spread` is the
population standard deviation of the spending potential over markets divided by the mean gross
spending flow per edge (both directions), per seed. On regular graphs the number of neighbours
is constant, so `explain` lists it as unusable.

| Graph | Spending net over gross | Wages net over gross | Potential spread | Split-half Spearman of the potential | R², price and firms together (pooled, 50 rows) |
|---|---|---|---|---|---|
| Ring | 0.0170 ± 0.0034 | 0.0374 ± 0.0086 | 0.0134 ± 0.0035 | -0.215 ± 0.469 | 0.240 |
| Complete | 0.0375 ± 0.0050 | 0.0358 ± 0.0017 | 0.0103 ± 0.0016 | -0.008 ± 0.194 | 0.107 |
| Random | 0.0991 ± 0.0301 | 0.2095 ± 0.0671 | 0.1030 ± 0.0373 | 0.915 ± 0.027 | (all three with neighbours: 0.959) |

**Outcome: the evidence is mixed.** Some of the result is solid, some is not, and with 10
markets and 5 seeds per graph kind the regular-graph figures are suggestive only.

What is solid. Removing differences in the number of neighbours cuts the spread of the
spending potential by roughly an order of magnitude, a factor of about 8 (ring) to 10
(complete) relative to random graphs of the same size, with no overlap between the seeds (ring
0.009 to 0.016, complete 0.009 to 0.013, random 0.073 to 0.165). Net over gross falls likewise,
again with no overlap between seeds: spending from 9.9% of gross on random graphs (0.063 to
0.138) to 1.7% on the ring (0.012 to 0.020) and 3.8% on the complete graph (0.029 to 0.041);
wages from 21% (0.134 to 0.284) to 3.7% (0.030 to 0.052) and 3.6% (0.034 to 0.038). One caveat
on the spread: it divides by the mean gross spending flow per edge, which depends on the number
of edges (45 on the complete graph, 10 on the ring, 11 to 18 on the 10-market random graphs), so
the complete graph against the others is not like for like; the ring against the 10-market
random graphs nearly is.

The small net spending that remains has no more slope than random flows would have. For random
net flows on a connected graph with E edges and V nodes the expected circular share is
(E - V + 1) / E, a standard property of random flows on a graph derived from the graph sizes,
not measured: 1/10 = 0.10 on the ring, 36/45 = 0.80 on the complete graph on 10 nodes, and
0.36 on average (0.18 to 0.50) on the five 10-market random graphs (computed from the stored
`n_edges`, not a stored field).

| Graph | Spending circular share | Wages circular share | Pure-noise level (E - V + 1) / E |
|---|---|---|---|
| Ring | 0.188 ± 0.183 (0.001 to 0.445) | 0.013 ± 0.016 (0.003 to 0.041) | 0.10 |
| Complete | 0.887 ± 0.039 (0.834 to 0.934) | 0.509 ± 0.044 (0.438 to 0.550) | 0.80 |
| Random, 10 markets | 0.057 ± 0.039 (0.019 to 0.105) | 0.004 ± 0.004 (0.001 to 0.012) | 0.36 (0.18 to 0.50) |

On the ring the spending circular share (0.188 ± 0.183) is at, or by its mean above, the noise
level of 0.10, with a very wide spread; on the complete graph 0.887 against 0.80. On random
graphs it is far below the noise level.

What is not solid.

(a) On the ring, price is related to the potential with the same sign in every seed. The
within-seed Spearman correlation between mean log price and the spending potential is +0.50,
+0.46, +0.19, +0.15, +0.60 (computed from the stored rows, not a stored field). Pooled, price
and firms together explain R² 0.240 (price alone 0.166, Spearman +0.41; firms alone 0.080). A
within-seed permutation test (computed from the stored rows, not a stored field: the spending
potential permuted among the markets of each seed, then the same within-seed standardisation and
`explain` fit; 10,000 permutations, generator `default_rng(20261115)`) gives p = 0.0029 against
a null mean R² of 0.045 (95th percentile 0.132). So the ring's price link is unlikely to be
chance. Its sign (a cheaper market has a lower potential, so draws net spending) is consistent
with the price rule acting on price differences within the window; I did not test the
mechanism. On the complete graph the same test gives R² 0.107 against a null mean of 0.045,
p = 0.091 (same method, same 10,000 permutations continuing from that generator), not
distinguishable from chance. On the ring the firms relationship has the opposite sign to the
random graphs: pooled Spearman +0.29 between firms and potential (4 of 5 seeds positive,
computed from the stored rows), against -0.85 on 30 markets and -0.68 on 10-market random
graphs. I do not interpret it.

(b) Whether what remains persists cannot be settled with 10 markets and 5 seeds. The
split-half Spearman of the potential on the ring is -0.491, +0.067, -0.164, -0.842, +0.358 by
seed (-0.215 ± 0.469); a one-sample t-test against zero gives t = -1.02, p = 0.36 (4 degrees of
freedom; computed from the stored values, not a stored field). On the complete graph it is
-0.008 ± 0.194, p = 0.93 by the same test. Against 0.915 ± 0.027 on random graphs the regular
graphs clearly lack the persistent potential of the random ones, but these tests cannot tell a
weak persistent potential from a short-lived one or from none. The ring's negative mean is not
distinguishable from zero.

Wages keep a slope on regular graphs: their circular share is below the noise level in every
seed (ring 0.013 ± 0.016 against 0.10; complete 0.509 ± 0.044 against 0.80), and the wage
potential is still the near mirror of the spending potential (within-seed Spearman -0.918 ±
0.084 on the ring, -0.964 ± 0.030 on the complete graph). That slope is likely the mirror of the
change in each market's money over the window, since inflow minus outflow of all flows equals
that change; the change in market money is not stored, so this is not tested.

The random graphs of 10 markets confirm the 30-market result with fewer covariates confounded:
the number of neighbours alone explains R² 0.917, price alone 0.004.

What further run would settle the remainder: more seeds on the ring, to pin down whether the
price link (R² 0.24 with firms, 0.17 for price alone) is robust; a split of the window into
shorter blocks, to measure how long a price-driven potential lasts; and storing each market's
change in money over the window, to test where the wage slope comes from.

![Spread of the spending potential by graph kind](figures/03-potential_spread_by_graph.png)

## 5. How much is built in

Shoppers choose among their own market and its neighbours, with weight
`last_price ** (-price_sensitivity)`. At equal prices a shopper at market i picks each of its
d_i neighbours with probability 1/(d_i + 1), so a market with more neighbours is offered to more
shoppers, each of whom sends it a share that does not shrink with its own number of neighbours.
That alone produces net spending toward well-connected markets, without any price or firm
difference. To measure how much of the result this accounts for, the experiment computes two
**construction potentials** per seed (rows `construction_potential_*`, fits
`explain_spending_construction`):

- *graph only*: every market's residents spend the same amount, split uniformly among the
  market and its neighbours: `flow[i, j] = 1 / (d_i + 1)` to each neighbour j. The net flow on
  an edge is then a_i - a_j with a_i = 1 / (d_i + 1), an exact gradient, so this potential is
  simply 1 / (d + 1), centred. It depends on each market's number of neighbours alone. The stored
  rows confirm it: in every seed of the 30-market and 10-market random runs the stored
  graph-only construction potential equals centred 1 / (d + 1) to within 3.9e-16 (largest
  absolute deviation, on potentials up to 0.38; computed from the stored rows with each seed's
  graph rebuilt from its stored random stream, not a stored field).
- *outflow*: each market's observed cross-market spending split equally among its neighbours,
  i.e. the shopping rule at equal prices given who spends how much.

| Spending potential explained by | 30 markets, R² pooled | 10-market random, R² pooled |
|---|---|---|
| Graph-only construction potential | 0.964 | 0.974 |
| Outflow construction potential | 0.964 | 0.982 |
| Graph-only construction + price + firms | 0.969 | 0.978 |
| Outflow construction + price + firms | 0.974 | 0.984 |
| (for comparison) number of neighbours + price + firms | 0.894 | 0.959 |

**What follows by construction (tested).** The graph-only construction potential, which knows
nothing about the economy but each market's number of neighbours, explains 96.4% of the
30-market spending potential, more than the number of neighbours with price and firms together
(89.4%). Both use the number of neighbours only; the gain is from the functional form
1 / (d + 1) against the number of neighbours entered linearly (0.873 alone). Adding price and
firms to the graph-only construction potential moves R² only from 0.964 to 0.969 (recomputed
with `explain` on the stored rows, same within-seed standardisation: 0.9685, equal to the stored
`graph_with_price_firms`). This graph-only version is the clean evidence. The outflow
construction agrees as well, and regressing each seed's potential in coins on it gives a slope of
1.09 ± 0.05 (30 markets, 10 seeds) and 1.02 ± 0.06 (10-market random, 5 seeds), computed from the
rows; but both the observed potential and the outflow construction contain the same observed
outflow of each market, so their agreement and that slope are partly forced and are weaker
evidence than they look. So the shape of the spending potential on random graphs, and likely
its size, are what the shopping rule gives at equal prices. The mirror-image wage potential is
consistent with accounting (section 3). Net spending toward hubs, and the net wages back, are
built into the model's choice rule.

**What does not follow by construction.** Price and firms add 0.5 to 1 point of R² beyond the
construction potentials (graph-only 0.964 to 0.969, outflow 0.964 to 0.974 on 30 markets). The slope of 1.09 on 30
markets is somewhat above 1 in every seed (1.01 to 1.15), which is consistent with cheaper hub
markets drawing a little more than equal prices would give (hubs are cheaper: Spearman -0.78
between neighbours and price), but I did not test that. On regular graphs, where the graph-only
construction is zero, the small potential of section 4 is not construction;
the outflow construction explains R² 0.261 (ring) and 0.201 (complete) of it, which is
consistent with part of it being simply markets whose residents spend more sending more money
out, not markets attracting it (with the same partly forced caveat: both sides contain each
market's observed outflow). On random graphs, nothing measured here is an economic potential
that the shopping rule does not already put in; on the ring, the seed-consistent price link of
section 4 is the one candidate, and it is not settled.

## 6. Inequality and mobility over time

`flow_structure` (defaults, 10 markets, 30 years, 5 seeds). Last-month Gini of agent money
0.745 ± 0.024 (0.706 to 0.768), top-1% share 0.285 ± 0.038. Rank mobility (one minus the
Spearman correlation of agents' money between month t - lag and month t, averaged over the
measured months): 0.938 ± 0.002 at a lag of one year and 0.9995 ± 0.0032 at five years. So the
rank correlation of an agent's money is about 0.06 after one year and indistinguishable from
zero after five: positions in the distribution reshuffle almost completely within a few years
while the shape of the distribution stays fixed.

The monthly Gini for seed 0 (`gini_series_seed0`, all 360 months) rises from 0.416 in the first
month (everyone starts with 100 coins) to 0.721 at month 12 and stays between 0.656 and 0.812
over the measured months (computed from the series), ending at 0.749. There is no trend after the
first year that the eye can see in that one series; I did not test for one.

## 7. Proposed revision of the thesis

This is a proposal for the project owner about wording only; `docs/foundation.md` is unchanged.

Current wording (`docs/foundation.md`, section 5):

> A closed economy with production is a flow of capital on a graph of markets. The flow
> separates into a downhill part driven by a return potential and a circulating part.

Proposed wording, limited to what sections 2 to 5 support:

> A closed economy with production is a flow of capital on a graph of markets. On random
> graphs of markets, each kind of flow (spending, wages) runs mostly downhill along a
> potential, and the two run in opposite directions and nearly cancel. In the present model, at
> the default price sensitivity, the spending potential is what the shopping rule gives from
> each market's number of neighbours, with price and number of firms adding very little.
> Whether a potential driven by returns or by prices exists is open.

Why each limit. Returns were not measured: no return or profit-rate covariate exists in these
runs (the covariates are number of neighbours, mean log price and mean number of firms), so the
phrase "return potential" is neither supported nor refuted here and moves into the open
question. "Price adds very little" holds at the default price sensitivity of 0.5 on random
graphs; on the ring, price is related to the potential with the same sign in every seed
(section 4), and other sensitivities were not tested for this. "Mostly downhill" rather than
"almost no circulating part": the circular share is about 1% for spending on 10-market random
graphs but 0.147 ± 0.045 on 30 markets (still far below the pure-noise level of about 0.78).
"Nearly cancel" is measured edge by edge only on 10-market random graphs, and is largely forced
by accounting (section 2), so it is a consequence rather than part of the claim. On graphs
without differences in the number of neighbours the evidence is mixed (section 4): the
potential is about 8 to 10 times smaller and shows no persistence that 5 seeds can detect, but on
the ring price is related to it beyond chance. The rest of the thesis (capacities, regimes,
policy, phases) is not tested here and I propose no change to it.

## 8. Open questions for stage 5

1. Where between price sensitivity 0.75 and 1.0 do price droughts begin, and is 0.5 far enough
   from it under other graph densities and market counts? A finer sweep (0.8 to 0.95) and the
   same sweep on 30 markets would settle it.
2. Is there an economic potential that the shopping rule hides, driven by returns or by prices?
   Returns were not measured: a per-market return or profit-rate covariate is needed. On regular
   graphs the evidence is mixed: on the ring price is related to the potential with the same
   sign in every seed (R² 0.17 for price alone, permutation p = 0.003, 5 seeds), but whether that
   potential persists is not settled. More seeds and shorter measurement blocks would show
   whether it is robust and how long it lasts.
3. Carrying capacity: since total flow cancels edge by edge, the natural "flow" for a market's
   flow-to-capacity ratio is the gross flow through it, or the per-type net flow, not total net
   flow. Which one predicts stagnation or volatility is a stage 5 question.
4. Agents' money ranks reshuffle almost completely within five years (mobility 0.9995) at a Gini
   near 0.75. Whether markets' money ranks are equally mobile, or whether hub markets keep their
   money, needs the per-market money series, which the records already hold.
5. Why the lag-1 autocorrelation of log price is less negative at sensitivity 1.5 than at 1.0
   (section 1).
6. A measurement gap: the node divergence of the summed flow (equivalently, each market's
   change in money over the window) is not stored. It would show how close to zero it is, how
   much of the edge balance of section 2 it forces, and whether it accounts for the wage slope on
   regular graphs (section 4).

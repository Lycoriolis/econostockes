# Closed economy: Wright's model, then goods and prices, then a graph

Every measured number below comes from `results/closed_economy.json`, written by
`uv run python experiments/closed_economy.py --out results` (seed 0, full mode, wall time
244.5 s including the price-sensitivity sweep of section 3). `results/` is git-ignored, so the command regenerates it; the figures in
`docs/results/figures/` are copies of the PNGs it writes. Where a number is not a field of the
JSON but a ratio of two fields, the text says so.

Common settings for all runs: 100 coins per agent, wages drawn from 10 to 90 (average 50), one
month = N activations, first 5 years (60 months) discarded, class shares are the mean over the
remaining months of agents per class divided by N. Wealth measures (Gini, top-1% share, Hill
exponent of the richest 10%) use each agent's money in the final month, one state per run. The
random streams are `default_rng([seed, run_index])` with run index 1, 2, 3 for the three runs
and 4 to 7 for the four runs of the price-sensitivity sweep (section 3).

| Run | N | Nodes | Revenue rule | Years (months) | Burn-in | Seeds |
|---|---|---|---|---|---|---|
| `wright_anchor` | 1,000 | 1 | wright | 100 (1,200) | 5 years | 0 (main), 1, 2 |
| `single_market_goods` | 1,000 | 1 | output | 100 (1,200) | 5 years | 0 (main), 1, 2 |
| `graph_default` | 2,000 | 10 (14 edges, density 0.3, reach 0.5, mobility 0.05, price sensitivity 1.0) | output | 50 (600) | 5 years | 0 (main), 1, 2 |

Seeds 1 and 2 are used only for the class shares (`class_shares_by_seed`); for the graph run the
random graph is redrawn from each seed. "Spread" below is the lowest to the highest value over
the three seeds. Three seeds give a rough range, not a confidence interval. Money was conserved
in every main run (final total 100,000, 100,000 and 200,000 coins, equal to the initial total).

## 1. Wright anchor

`wright_anchor`: N = 1,000, one node, Wright's revenue rule, 100 years, seeds 0, 1, 2.

| Quantity | Wright's published value | Measured (seed 0) | Spread over seeds 0-2 |
|---|---|---|---|
| Workers | 0.712 | 0.7082 | 0.7060 to 0.7101 |
| Capitalists | 0.123 | 0.1209 | 0.1209 to 0.1242 |
| Unemployed | 0.166 | 0.1709 | 0.1682 to 0.1709 |
| Wage share, `wage_bill / revenue` (Wright's X_w = W / X) | 0.55 | 0.5434 | one seed only |
| Upper wealth tail exponent (Hill, top 10%) | 1.3 | 1.680 | one seed only |
| Gini | not obtained | 0.7076 | one seed only |
| Top-1% share | not obtained | 0.3171 | one seed only |

Caption: the class shares (71.2%, 12.3%, 16.6%) were read verbatim from the Figure 1 caption of
the arXiv source (Task 2, section 4). The wage share definition and value (0.55) and the
exponent 1.3 were read verbatim from the same LaTeX source in the final-review fix (below).
The comparison is still not like for like: the measured wage share is a ratio of sums over
the 95 post-burn years, Wright's a mean of yearly values; the measured exponent is a Hill
estimate on all agents' money in the final month, Wright's a straight-line fit to the
capitalists' money ccdf pooled over the run (see "What the source says").

What the source says (Wright, arXiv:cond-mat/0401053, LaTeX source `sac.tex` from the arXiv
e-print, read as text in the final-review fix):

- **Wage share, read verbatim.** GDP X is "the sum of revenues received by firms during a
  single year"; firms pay the wage bill W from it; the wage share is X_w = W / X and the profit
  share X_p = 1 - X_w. The simulation measure ("Income shares measure") counts as W the income
  received under rule W1 during the year. The Figure 7 caption says the model's wage share
  fluctuates around a mean of 0.55 and the profit share around 0.45; the text says the model
  "generates an average profit share of 0.45".
- **Exponents, read verbatim.** Both are written as P(x) proportional to x^-(alpha+1) with
  alpha = 1.3: one for the upper ("property-income") regime of the yearly income distribution
  (Figure 8(d)), one for "a section of the capitalists' money ccdf" (Figure 9(d)), money being
  measured at the end of each year and pooled over the run. Each is described as a straight
  line fitted to a ccdf in log-log scale; the fitting method for these two figures is not
  stated (the firm-size figure elsewhere says ordinary least squares).
- **Inferred, not confirmed.** x^-(alpha+1) is the form of a density, while the fit is drawn
  on a ccdf, whose slope for that density would be -alpha. I read alpha = 1.3 as the ccdf
  exponent, the quantity the Hill estimator estimates, but the source does not settle whether
  1.3 is the ccdf slope or the density slope.

What the numbers say:

- **Class shares reproduce to within about half a percentage point.** The capitalist value
  0.123 lies inside the three-seed spread. The worker value 0.712 is 0.001 above the highest
  seed (0.7101). The unemployed value 0.166 is 0.002 below the lowest seed (0.1682). All
  three seeds sit slightly toward more unemployed and fewer workers than the published figures.
  I did not test whether that gap is real or whether Wright's figure carries its own sampling
  noise, so I do not explain it.
- **The wage share reproduces closely under Wright's definition.** `wage_bill / revenue` over
  the post-burn months is 0.543 against Wright's 0.55 (one seed; a ratio of sums, not a mean of
  yearly ratios). An earlier version of this report used `wage_bill / (wage_bill + revenue)`,
  which is not Wright's definition; that was a defect of the plan, now corrected.
- **The tail exponent does not reproduce.** The Hill estimate for the top 10% of all agents
  is 1.680 against 1.3. The two are different measurements: Wright fits a straight line to a
  section of the capitalists' money ccdf pooled over yearly snapshots; I measured one tail
  fraction of all agents in one final-month snapshot and one seed. I cannot say how much of the
  gap is the estimator.

Verdict: the class structure and the wage share of Wright's model reproduce closely; the tail
exponent does not, under a different estimator.

![Class shares over time, wealth distribution](figures/class_shares.png)

![Final wealth distribution](figures/wealth_distribution.png)

## 2. What goods and prices change

`single_market_goods`: same N = 1,000, one node, 100 years, 5-year burn-in, seeds 0, 1, 2; the
only change is `revenue_rule="output"`. Each worker activation adds one unit of goods to its
employer's stock, spending goes to the node's market and the month-end price is
spent / goods.

| Quantity | `wright_anchor` | `single_market_goods` | Spread of the goods run over seeds |
|---|---|---|---|
| Workers | 0.7082 | 0.6229 | 0.6229 to 0.6242 |
| Capitalists | 0.1209 | 0.1324 | 0.1296 to 0.1324 |
| Unemployed | 0.1709 | 0.2447 | 0.2447 to 0.2473 |
| Wage share, `wage_bill / revenue` | 0.5434 | 0.5575 | one seed only |
| Gini | 0.7076 | 0.7816 | one seed only |
| Top-1% share | 0.3171 | 0.4328 | one seed only |
| Hill exponent, top 10% | 1.680 | 1.263 | one seed only |
| Rank mobility, last 5 years | 1.007 | 1.033 | one seed only |

Monthly price after burn-in: mean 46.26, standard deviation 5.56 coins (pooled over 1,140
months, one node; no month without a price).

Whether the classes survive the new revenue rule: the three classes exist and are stable, but
they shift. Workers fall from 0.708 to 0.623 and unemployed rise from 0.171 to 0.245. The
two three-seed ranges (0.7060 to 0.7101 against 0.6229 to 0.6242) do not overlap, so the shift
is larger than the seed-to-seed spread. Capitalists move less (0.121 to 0.132), and their ranges
(0.1209 to 0.1242 against 0.1296 to 0.1324) do not overlap either, though they are close. This
is a difference from Wright's anchor, which the design (section 9) said could happen, and I
report it without tuning it away. A likely reason, not tested: revenue proportional to output
is less random than Wright's draw from the pool, so capitalists with few workers earn less
relative to wages.

Whether the wealth tail survives: the Hill exponent of the top 10% is 1.263, lower than the
anchor's 1.680 (heavier tail) and close to Wright's published 1.3 (measured differently, see section 1). The Gini
(0.78 against 0.71) and top-1% share (0.43 against 0.32) are also higher, so wealth is more
concentrated under output revenue in this run. That is one seed and one tail fraction; I did
not vary either, so I do not call the match to 1.3 more than a single number.

The wage share barely changes (0.543 to 0.557). In output mode this ratio can in principle
exceed 1: wages are paid during the month from the employers' money (their stock of coins),
not out of that month's revenue, which arrives only at the month-end clearing.

Rank mobility above 1 appears in both runs (1.007 and 1.033). The metric is one minus the
Spearman correlation between the money held five years before the end and at the end, so a value
above 1 means a slightly negative rank correlation. I did not investigate why.

## 3. The graph

`graph_default`: N = 2,000 agents, 10 nodes of 200 agents each at the start, a random graph of
14 edges, output revenue, 50 years (600 months), 5-year burn-in, seeds 0, 1, 2 (rank mobility
over the last 5 years). Class shares overall:

| Class | Seed 0 | Spread over seeds 0-2 |
|---|---|---|
| Workers | 0.6114 | 0.6114 to 0.6156 |
| Capitalists | 0.1118 | 0.1103 to 0.1136 |
| Unemployed | 0.2768 | 0.2723 to 0.2768 |

Other overall values (seed 0): wage share 0.4935, Gini 0.7826, top-1% share 0.3954, Hill
exponent 1.199, rank mobility 0.970. These sit close to the single-market goods run in
wealth measures; class shares move further (unemployed 0.277 against 0.245, capitalists 0.112
against 0.132, N and years also differ). N, years and the graph all differ from the single-market
run, so I cannot say which of them causes the difference.

**Per node (seed 0).** Class shares are means over the post-burn months; Gini, top-1% and Hill
use the agents living at the node in the final month. A node holds about 120 to 310 agents, so
its top 10% is 12 to 31 agents and the per-node Hill exponent is noisy; I quote it only for scale.
Per-node wage share is not recorded (wage and revenue are monthly totals for the whole economy).

| Node | Mean residents | Workers | Capitalists | Unemployed | Mean price | Gini | Top-1% | Final residents | Final money |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 182.6 | 0.626 | 0.095 | 0.279 | 81.5 | 0.589 | 0.061 | 167 | 7,213 |
| 1 | 188.7 | 0.603 | 0.109 | 0.288 | 62.0 | 0.675 | 0.163 | 187 | 9,489 |
| 2 | 184.6 | 0.605 | 0.106 | 0.290 | 64.2 | 0.658 | 0.207 | 168 | 11,013 |
| 3 | 206.5 | 0.627 | 0.100 | 0.274 | 72.5 | 0.797 | 0.319 | 209 | 17,705 |
| 4 | 171.0 | 0.619 | 0.102 | 0.279 | 64.6 | 0.765 | 0.470 | 164 | 17,392 |
| 5 | 204.4 | 0.613 | 0.121 | 0.266 | 63.6 | 0.884 | 0.576 | 212 | 63,006 |
| 6 | 239.1 | 0.604 | 0.133 | 0.263 | 51.5 | 0.637 | 0.185 | 266 | 14,671 |
| 7 | 199.1 | 0.622 | 0.106 | 0.273 | 61.7 | 0.609 | 0.054 | 193 | 7,648 |
| 8 | 151.9 | 0.599 | 0.101 | 0.300 | 59.8 | 0.681 | 0.272 | 121 | 9,056 |
| 9 | 272.1 | 0.600 | 0.129 | 0.270 | 45.3 | 0.763 | 0.314 | 313 | 42,807 |

Money is very unevenly spread across nodes: node 5 holds 63,006 of the 200,000 coins (31.5%)
with 212 residents, node 9 holds 42,807 (21.4%), and node 7 holds 7,648 (3.8%) with 193
residents. Final-month node money is one state, so I do not say whether the ranking persists.

**Price dispersion across nodes.** Per month, the population standard deviation divided by
the mean of the node prices, computed only over the nodes that had a price that month (months
with fewer than two priced nodes are skipped), averaged over the 540 post-burn months: 1.243.
Within a month the spread of prices across nodes is larger than the mean price. In 170 of the
540 months (share 0.315, `share_months_with_priceless_node`) at least one node had no price.
The mean price of a single node, the table above, runs from 45.3 (node 9) to 81.5 (node 0);
pooled over nodes and months the monthly price has mean 62.4 and standard deviation 99.4.
Each node's log price swings from month to month: the lag-1 autocorrelation of log price
(per node, log price minus that node's mean log price, over consecutive months that both have
a price, then averaged over the 10 nodes; `log_price_lag1_autocorrelation`) is -0.728. A high
price tends to be followed by a low one and the reverse.

A diagnostic run during the final review, not stored in the JSON, found that every price-less
node-month was a node that had goods on sale but received no spending, and that refunds were
zero. So the missing prices are spending droughts, not empty markets.

The explanation the data are consistent with, not proven, is a cobweb cycle: a node's share of
its neighbours' spending is proportional to `last_price ** (-price_sensitivity)` and its price
is spending / goods, so a high price this month draws less spending next month and gives a
lower price, and the reverse. The mechanism proposed in the final review: with goods roughly
fixed by employment, price swings would be damped below sensitivity 1, neutral at 1 and
growing above 1. To test it, the graph economy was rerun at four sensitivities (`price_sensitivity_sweep`: N = 2,000, 10 nodes,
the same random graph as `graph_default`, rebuilt from its random stream; 20 years, first 5
discarded; one seed each, run indices 4 to 7):

| `price_sensitivity` | Price dispersion | Share of months with a price-less node | Lag-1 autocorrelation of log price | Unemployed share |
|---|---|---|---|---|
| 0.0 | 0.369 | 0.000 | +0.213 | 0.250 |
| 0.5 | 0.381 | 0.000 | -0.279 | 0.247 |
| 1.0 | 1.241 | 0.261 | -0.725 | 0.264 |
| 2.0 | 1.265 | 0.911 | -0.664 | 0.273 |

What the sweep shows: dispersion stays near 0.37 to 0.38 at sensitivity 0 and 0.5 and jumps
to about 1.24 at 1 and 1.26 at 2; months with a price-less node go from none at 0 and 0.5 to
0.26 at 1 and 0.91 at 2; the autocorrelation turns from positive at 0 to negative at 0.5 and
strongly negative at 1. That matches the cobweb explanation in direction. Two things do not
follow it simply: the autocorrelation is slightly less negative at 2 (-0.664) than at 1
(-0.725), and the change from 0.5 to 1 is a jump rather than a gradual growth. With four
sensitivities and one seed each I cannot say whether the jump sits exactly at 1 or anywhere
between 0.5 and 1, nor whether the 1-versus-2 autocorrelation difference is beyond seed noise.
The sweep at sensitivity 1 (1.241, 0.261, -0.725) is close to `graph_default` (1.243, 0.315,
-0.728), with a different random stream for the economy and 20 instead of 50 years. The
unemployed share rises a little with sensitivity (0.250 to 0.273); I did not test why.

**Which flow dominates.** Whole-run total of cross-node flows over the 540 post-burn months,
as a share of total spending (price times goods sold, summed over nodes; 42,530,776 coins):

| Flow type | Cross-node total (coins) | Share of total spending |
|---|---|---|
| Spending that crossed an edge | 32,275,092 | 0.759 |
| Wages paid across an edge | 13,101,177 | 0.308 |
| Migration (money carried by migrants) | 20,261 | 0.0005 |

Spending across edges dominates, by a factor of about 2.5 over wages and by more than three
orders of magnitude over migration. 75.9% of all spending was done outside the spender's own
node. The destination rule picks among the node itself and its neighbours with weight
(1 / last price)^1, and a node has on average 2.8 neighbours (14 edges, 10 nodes), so that
share is not surprising from the rule alone; I did not run a case with price sensitivity 0 to
separate the price effect.

**Where people moved.** Net change in residents over the whole run (final minus the initial
200; the starting count is fixed by node index, so this includes the burn-in): node 9 +113,
node 6 +66, node 5 +12, node 3 +9, node 7 -7, node 1 -13, node 2 -32, node 4 -36, node 0 -33,
node 8 -79. Nodes 9 and 6, which have the two lowest mean prices (45.3 and 51.5) and the
highest capitalist shares (0.129, 0.133), grew most; node 8, the node with the fewest mean
residents (151.9) and the highest unemployed share (0.300), lost most. Migration is only to
a neighbour with higher "employed share / price", so these two facts match the rule's
direction. I did not test the connection beyond this single run. Node degree is an untested
confound: a mover picks one neighbour at random, so a better-connected node is offered to more
movers, and it also receives spending from more neighbours. The degrees (`node_degree`) next
to the net changes: node 9 degree 4, +113; node 6 degree 5, +66; node 5 degree 4, +12; node 3
degree 3, +9; node 7 degree 3, -7; node 1 degree 2, -13; node 2 degree 2, -32; node 0 degree 2,
-33; node 4 degree 2, -36; node 8 degree 1, -79. The two largest gains are at nodes of degree 4
and 5 and the largest loss at the only node of degree 1, so degree alone would order the nodes
much as the observed changes do; this run cannot separate it from price and employment. Net money carried by
migrants: node 9 gained 5,202 coins, node 8 lost 3,093 (the other nodes between -1,455 and
+1,218). Over the whole run migrants carried 22,836 coins in total.

![Graph: node size by money, edge width by total flow](figures/graph_flows.png)

## 4. What Task 2's reading step found

The Task 2 figures quoted in this section (the five-seed check at 180 months and the 1/300
estimate) are from Task 2's own runs and report, not from `results/closed_economy.json`.

**How the paper was read.** The arXiv e-print of Wright's paper (cond-mat/0401053) was
downloaded with curl into an empty directory outside the repository. It is a gzip tar from
2011 holding `sac.tex`, `sac.bbl` and figure `.eps` files. Section 2 ("A dynamic model of the
social relations of production", tex lines 160 to 539) and the start of section 3 up to "Class
distribution" (lines 541 to 637) were read verbatim as text. No summarising reader was
involved for these rules.

- **Read verbatim:** rules S1, H1, E1, M1, F1, W1, SR1, 1M and 1Y; N = 1000, M = 100000, wage
  interval [10, 90], 100 simulated years; the Figure 1 caption with about 71.2% workers, 12.3%
  capitalists and 16.6% unemployed. Class sizes are measured after each year (rule 1Y).
- **Inferred:** the brackets in F1 are the integer part (floor); "if employee a has
  insufficient funds" in W1 is a typo for the employer a; intervals include both ends (the
  paper writes closed intervals over real-valued money).
- **Could not confirm:** the source has no journal reference; the paper does not say what
  happens if H1 picks the active agent itself.
- **Not read in Task 2:** the wage share and tail exponent. Task 2 quoted them from a
  summarised reading. They were read verbatim from the same source in the final-review fix
  (section 1, "What the source says").

**Differences from the brief and design, each from Task 2.**

1. H1 candidate set: the paper's H = C union U includes the active unemployed agent a; a
   self-draw hires nobody. The brief said "all other non-workers". The effect is about
   m_a / sum of money in H, roughly 1/300 per hiring attempt in steady state (Task 2's estimate).
2. Validation details the brief left open: bounds `n_agents >= 2`, `wage_max >= 1`, integer
   fields must be ints (not bools), `reach` and `mobility` in [0, 1], `price_sensitivity`
   finite and non-negative; validated in `EconomyConfig.__post_init__`.
3. Extra public state: `Economy.pool`, `Economy.month`, `.config`, `.graph`, `.rng`; `run()`
   rejects negative `n_months`.

Task 2 also checked these points and found that they agree with the brief, so they are not
differences: the E1 spender b is drawn from all agents except a; intervals are inclusive
whole-number ranges; W1 has no "if a is a capitalist" condition in the paper but loops over
a's (possibly empty) employee set, which gives the same result; the order H1, E1, M1, F1, W1
follows SR1 steps 2 to 6. (The code as it is now puts migration after H1 and, in output
mode, production in place of M1; see the `economy.py` module docstring.)

Task 2's check at N = 1000 over 180 months, mean of months 61 to 180, gave workers 0.7131,
0.7136, 0.6929, 0.7103, 0.7202 over five seeds (capitalists 0.1169 to 0.1273, unemployed
0.1628 to 0.1798), against 0.712, 0.123 and 0.166. Section 1 above repeats it over 1,200 months.

**Rulings made during the work, deviating from the design document
`docs/superpowers/specs/2026-11-14-closed-economy-graph-design.md`:**

- (a) The spender on each activation is a uniformly random agent other than the active one,
  as in Wright's paper, in both revenue modes. Design section 5.3 said the active agent
  spends.
- (b) The hiring candidate set includes the active agent; a self-draw hires nobody (item 1
  above).
- (c) An agent with goods on sale this month does not migrate.
- (d) A spending flow keeps the origin node the spender had when the money was spent, even if
  the spender migrates later in the month.

## 5. Open questions for stage 4

Limited to what these numbers raise.

1. The unemployed share rises from 0.171 (Wright revenue) to 0.245 (output revenue) in the
   single market, and to 0.277 on the graph. Is it the revenue rule alone, or does N or the
   run length matter for the graph step? Separating them needs the graph run repeated at
   N = 1,000 on one node, and for the graph, a run with `reach` and `mobility` at 0.
2. Under Wright's definition (W / X) the wage share is 0.543, 0.557 and 0.494 for the three
   runs, against Wright's 0.55. Only the anchor is like for like; whether the graph run's lower
   value (0.494) is the graph or N and run length is untested, and the measure here is a ratio
   of sums, not Wright's mean of yearly values. Wright's profit share is 1 - X_w by definition.
3. Price dispersion across nodes is 1.243, 31.5% of months had a node without a price, and log
   price has lag-1 autocorrelation -0.728. The sweep is consistent with a cobweb cycle of the
   spending-destination rule: dispersion about 0.37 at sensitivity 0 and 0.5, about 1.24 at 1
   and 2; price-less months 0, 0, 0.26, 0.91; autocorrelation +0.21, -0.28, -0.73, -0.66. Open:
   where between 0.5 and 1 the jump happens, why the autocorrelation is less negative at 2 than
   at 1, and how much of this is seed noise (one seed per sensitivity). See section 6.
4. Money piles up unevenly across nodes (node 5: 31.5%). Whether this is persistent needs node
   money per month, which the records have (`node_money`) but this experiment keeps only for
   the final month.
5. The tail exponent of the anchor is 1.680 against Wright's 1.3. Wright's 1.3 is a
   straight-line fit to a section of the capitalists' money ccdf pooled over yearly snapshots
   (fit method not stated); mine is a Hill estimate on the top 10% of all agents at the final
   month. Measuring it Wright's way, and a Hill estimate at several tail fractions, would
   settle whether the gap is a model difference or a measurement one.
6. Migration is tiny in coins (0.05% of spending) but moves up to 113 residents (node 9). The
   record stores migrants' money, not counts per month, so a migrant count needs
   `class_counts` differences per month, not the flow field.

## 6. Design question raised

This is a question for the project owner; no fix is proposed or made here.

A node's share of its neighbours' spending is proportional to `last_price ** (-price_sensitivity)`,
and its price is its month spending divided by its goods. At a `price_sensitivity`
of 1, the default when these runs were made, this rule sits at the boundary between damped and growing month-to-month price swings:
a high price this month sends spending elsewhere next month, which lowers the price, and the
reverse. Keeping a node's old price when it gets no spending (no price is formed, so
`last_price` is unchanged) prolongs a drought: the node keeps the price that left it with no
spending, so its own weight in the destination rule stays where it was; only changes in the
other destinations' prices, or a spender's draw landing on it despite the low weight, can end
the drought.

Two options were named in the final review, listed here as options only:

1. Agents react to a smoothed price (for example a moving average of past prices) rather than
   last month's price.
2. A default `price_sensitivity` below 1.

**Decision, 2026-11-15.** The project owner chose option 2: the model default is now
`price_sensitivity = 0.5`. Every run in this report was made at 1.0 and the experiment script
pins that value, so the numbers above are unchanged and reproducible. The evidence for 0.5 is
the single-seed sweep in section 3; a sweep across several seeds has not been run.

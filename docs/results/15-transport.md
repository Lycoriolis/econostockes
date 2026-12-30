# Money transport: how money moves between markets

Every measured number below comes from `results/transport.json`, written by `uv run python -m
experiments.transport.transport --out results --workers 8` at commit aa84994 on 2026-12-30 (seed 0,
`settings.seed`; full size, `settings.quick` false in all four experiments; 400 runs on 8 worker
processes; wall time of the runs 4,952.2 s, `wall_seconds` in `results/transport_timing.json`).
The first run was on 2026-12-09, at a commit that a later cleanup of the history removed; the
second run gave the same numbers and the same figures.
`results/` is git-ignored, so the command regenerates the files; the runs are deterministic. The
figures in `docs/results/figures/` with a `15-` prefix are copies of the PNGs the run writes.
`uv run python -m experiments.transport.trace_transport` prints every number in this document from the JSON,
under this document's headings and in its order, and runs no model. It recomputes from the seeds'
values every mean and standard deviation over seeds that it quotes, every stored gap in standard
errors between two sets of stored values, and the verdict from its three stored inputs, and it
asserts the two identities of the run (K4 and K8, section 2). A curve by month is stored only as
its mean and sd over seeds, not seed by seed, so the monthly means quoted in sections 3, 6 and 7
are printed as stored. They are checked where they meet a recomputed value: a held curve's first
month and its mean over months 13 to 24 equal its recomputed first and steady values, and a curve's
third month after a last placing equals its recomputed decay ratio; the other months are not
checked against the seeds. The build-up months, and each dip's and rebound's months and mean, are
recomputed from the stored monthly means, and the standard errors of the dips are taken as stored
(section 13). Where a number is not a field of the JSON but is computed from its fields, the text
says "computed" and gives the method; the few numbers quoted from the design are marked as the
design's.

"a ± b" is the mean and the sample standard deviation (ddof 1) over seeds, taken over the seeds
where the value is defined; where it is undefined in some seeds, "(n = k of N)" gives how many of
the row's N seeds it rests on. A standard error is always named as one, and "in se" is a gap in
standard errors of that gap. s is the price sensitivity. Two means **differ** when the gap between
them is more than three standard errors of the gap, and otherwise **agree** (design section 6): the
standard error is that of the paired difference, seed by seed, when both come from the same runs,
and that of two independent means otherwise. A dip counts as an **overshoot** beyond four standard
errors. Explanations are labelled **tested** (a run isolates the cause), **likely** or **consistent
with** (not isolated); **mechanical** marks what follows from the rules.

The file holds 98 `null`s, a seed's value, a mean and a standard deviation counting one each. 64
are numbers that are undefined: the slope of K3 when shoppers are blind to price (21: the rule's
shares never vary); `decay_d` in 4 released runs at length 4 whose pattern was below zero three
months after release (section 4); and, with hiring kept inside markets, coins per net job (36)
and the paired gap of the wage part (3), since no job and no wage crosses there. The other 34 mean
there was nothing to store: no rule's value for a setting (8), no fresh twin for the small size (2,
and 2 paired differences), no dip (6) or rebound (10), no build-up of a part that is zero
throughout (6).

**In short.** With shoppers blind to price on a ring of 32 markets, the stored verdict is **2,
seepage with memory** (section 11). A money difference held in place is answered by a flow that
builds: at a pattern 8 markets long, D is 0.195 ± 0.078 in the first held month and 0.295 ± 0.022
over held months 13 to 24 (5.91 standard errors). The build-up is in the wage part, from 0.0589 ±
0.029 to 0.178 ± 0.010, and the job imbalance builds with it, from 29.8 ± 12 to 92.5 ± 8.2 net jobs
per unit of money difference (**consistent with** jobs carrying the wages). A pattern released
after a two-year hold keeps less of itself three months later than a fresh one (0.521 ± 0.10
against 0.645 ± 0.078; −3.71 standard errors). It is also read 24 months later in the run, but a
fresh pattern placed as late keeps as much as an early one (0.653 ± 0.096; 0.336 standard errors)
and more than the released one (4.37): that the faster decay is the hold's and not the economy's
age is **tested** by this age control (section 4). No dip of the four curves the verdict
reads passes the design's test of four standard errors (−1.50 to −1.77); an overshoot smaller than
about 5% of the pattern's size would not be seen with 20 seeds, by the design's estimate (design
section 11). With hiring kept inside markets the flow does not build (−1.50 standard errors) and the
rule's coefficient returns (0.134 ± 0.015 against 0.131). That the build-up needs hiring across
markets is **tested** by this control; for the faster decay after a hold its 10 seeds are too few to
tell (section 7). Of all 26 curves after a last placing, one dip passes four standard errors: a
fresh pattern in the control with hiring reaching as far next door as at home (−5.19), found in a
search wider than the four curves that threshold was set for (sections 4 and 7). Regression on
ordinary runs gives 0.200 ± 0.0056, which agrees with the first-month value and not with the steady
one (section 9). Two known answers fail in part: K1 in one setting of eight, and K9 at length 4 by
this report's own test (section 2).

## 1. Runs and method

**What was moved, and how.** No money is created or destroyed. Money that exists is moved between
markets before a month starts (`shocks.shift_money`). A market that loses coins takes them from its
residents in proportion to what each holds, and one that gains gives them in proportion, in whole
coins by largest remainders. Total money is unchanged, each market keeps the shape of its
distribution of money, and nothing is drawn at random. Two ways of moving it:

- **Placing a pattern** (`shocks.place_pattern`) sets every market's money to m̄ (1 + a c_i) in
  whole coins, where m̄ is the mean money of a market, c_i = cos(2π i / L) round a ring (along one
  axis of the grid) for a pattern L markets long, and a = 0.3 (0.15 for the small size). A
  **fresh** pattern is placed once, before month 1. A **held** pattern is placed before each of
  months 1 to 25: months 1 to 24 are the held months, and after the 25th placing, the last, the
  pattern is **released**. Both are followed for 48 months from the last placing.
- **A pump** moves T coins a month from market 0 to the opposite market, before every month from
  the sixth year on.

**The model. Every number in this document describes the base model**: the rules of stage 2a, with
banks, capital, public finance and firm survival switched off (section 13). Each run is
`Economy(EconomyConfig(...), graph, rng)` with the defaults except the number of agents (200 a
market, `agents_per_market`), s and `reach` (0.5 unless said). Every run discards its first 60
months (`burn_in_months`) before anything is measured or moved.

**The four experiments** (fields `n_seeds` and the rows of each experiment):

| | experiment | graph | settings | seeds | runs |
|---|---|---|---|---|---|
| A | ordinary runs, no intervention, 300 months kept | ring of 16, ring of 32, grid of 6 × 6 (`torus` of 36) | the ring of 16 at s 0, 0.25, 0.5 and 0.75; the ring of 32 and the grid at s 0 and 0.5 | 5 | 40 |
| B | patterns, fresh and held | ring of 32, grid of 6 × 6 | length 4 at s 0 (20 seeds) and 0.5 (10); length 8 at s 0 and 0.5 (20 each); length 16 at s 0 and 0.5 (10 each); length 8 at size 0.15, held only, at s 0 and 0.5 (10 each); the grid at length 6, s 0 and 0.5 (10 each) | 10 or 20 | 240 |
| C | pump | ring of 16, ring of 32 | the ring of 16 at 400, 800 and 1,200 coins a month, s 0 and 0.5, 360 months with the first 120 discarded; the ring of 32 at 400 coins, s 0 and 0.5, 480 months with the first 240 discarded | 5 | 40 |
| D | patterns with hiring kept inside markets (`reach` 0) or reaching as far next door as at home (`reach` 1) | ring of 32 | `reach` 0 at length 4 and s 0, at length 8 and s 0, and at length 8 and s 0.5; `reach` 1 at length 8 and s 0; size 0.3, fresh and held | 10 | 80 |

**Seeds and twins.** Each run has its own generator, keyed by the seed, the experiment, the
setting and the seed index, so runs of different settings are independent and are compared as
independent means. A held run and its fresh twin use the same key in two separately built
generators: they are one run up to the second placing, and their first held month is identical
(the trace asserts it in every row). Fresh against released is therefore compared seed by seed, as
a paired difference, and so are D in the first held month and D over months 13 to 24, which come
from the same held runs.

**The measures, fixed in the design before the runs** (design section 6; the known answers are its
section 5 and the verdict its section 8):

- x_i is market i's money over m̄, minus 1. The **size** of a quantity along the pattern is its
  least-squares coefficient on c, after its mean over markets is taken off. λ = 2 − 2 cos(2π / L)
  is the factor by which a seepage with D = 1 would shrink the pattern in a month. D is in markets
  squared a month.
- **D in a month that starts with the pattern in place** is (size of x at the start − size at the
  end) / (a λ), with a the size at the start. Its **parts** are the same computed from each kind of
  net flow alone: spending, wages, and the money carried by people who move. By K8 the parts add up
  to D. **D first** is D in held month 1, **D steady** its mean over held months 13 to 24, and the
  same for each part. The **build-up month** of a part is the first held month in which its mean
  over seeds reaches half its steady value.
- The **job imbalance**: on each edge, the workers living at one end whose firm's head lives at the
  other, minus the reverse, at month end; its size along the pattern per unit of money difference.
  **Coins per net job** is the wage part of D times m̄, over the job imbalance, over held months 13
  to 24, seed by seed.
- **After the last placing**: the size of x at each month's end, over the size placed. The **decay
  ratio** is that ratio three months after the last placing. `decay_d` = (1 − ratio^(1/3)) / λ is
  the D a seepage with no memory would need to leave that ratio; it is undefined where the ratio is
  0 or below. The **dip** is the most negative six-month running mean of the curve's mean over
  seeds, in standard errors taken across the seeds' own six-month means; the **rebound** is the
  most positive one after the dip.
- **The pump**: over the kept months, the mean of x at each step from the fed market (the two ways
  round averaged), its fall per edge fitted on the markets strictly between the two ends, how
  straight it is (R²), the net flow per edge by kind, and D_pump = (T / 2) / (m̄ × fall). Each part
  of D_pump takes its kind's net flow per edge in place of T / 2.
- **Ordinary runs**: K1 to K3, and the audit's law fitted by least squares over months and edges:
  the net flow on an edge against the money difference a month earlier, for spending, for wages and
  for all flows, and spending against the money and log price differences together; and the jobs
  that cross an edge each way, with their mean wage.

The rule's D with no memory (`known.d_no_memory`, K5) is 0.131 on the ring and 0.0787 on the grid.

## 2. Known answers

A known answer **holds** when the measured value agrees with the rule's value by the design's test:
a gap of at most three standard errors of the measured mean (computed: (mean − rule) / (sd / √n),
which is `transport.gap_in_se` with the rule's value as a fixed number on the other side). K4 and
K8 must be met exactly. K9 is approximate; its test is below.

| | quantity | the rules' value | measured | result |
|---|---|---|---|---|
| K1 | share of all money spent in a month | 0.3935 | 0.392 to 0.394 in the eight ordinary settings | **fails** in one setting of eight: the ring of 16 at s 0, 0.392 ± 0.00063, −4.09 standard errors. Holds in the other seven |
| K2 | share of spending that leaves the home market, s 0 | 2/3 on a ring, 4/5 on the grid | 0.667 ± 0.0015 and 0.667 ± 0.00071 on the rings, 0.800 ± 0.00063 on the grid | holds in all three (0.912 to 1.22 standard errors) |
| K3 | share of what leaves a market that goes to each neighbour | that neighbour's weight over the sum of the neighbours' weights | slope against the rule 0.924 ± 0.12 to 1.00 ± 0.024, against 1, in the five settings with s above 0 | holds in all five (−1.72 to 0.363 standard errors) |
| K4 | wages and jobs between markets with `reach` 0 | none | 0 coins and 0 jobs in all 60 runs | holds |
| K5 | D under a hold, `reach` 0, s 0, every month; checked here on D first and D steady, not month by month | 0.131 | D steady 0.134 ± 0.014 at length 4 and 0.134 ± 0.015 at length 8; D first 0.122 ± 0.044 and 0.193 ± 0.12 | holds (−0.685 to 1.56 standard errors) |
| K6 | D in the first held month, `reach` 0, any s | 0.131 | 0.122 ± 0.044 and 0.193 ± 0.12 at s 0, 0.0954 ± 0.086 at s 0.5 | holds (−1.32 to 1.56 standard errors) |
| K7 | net flow through each edge under a steady pump | half the pump | eight pump rows | holds in all eight (−1.50 to 0.478 standard errors) |
| K8 | a market's money at the start, plus coins received, minus coins sent, against its money at the end | identity | 0 coins unexplained in every market and month of all 400 runs | holds |
| K9 | spending part of D in a held month | the shopping rule on the month's starting money and the prices shoppers saw, σ M_i w_j / Z_i | measured ÷ rule (computed) 0.7996 to 1.025 over held months 13 to 24 | **fails** at length 4 over held months 13 to 24, at s 0 and at s 0.5. Holds in the other twelve held rows, and in every first month |

**K1 to K3, ordinary runs.** In se: computed, as above.

| graph | s | K1 rule | K1 measured | in se | K2 measured | K2 rule | in se | K3 slope | in se | K3 largest gap |
|---|---|---|---|---|---|---|---|---|---|---|
| ring of 16 | 0 | 0.3935 | 0.392 ± 0.00063 | −4.09 | 0.667 ± 0.0015 | 0.667 | 0.920 | undefined | | 0.0197 ± 0.0064 |
| ring of 16 | 0.25 | 0.3935 | 0.394 ± 0.0015 | 0.830 | | | | 0.924 ± 0.12 | −1.43 | 0.0188 ± 0.0042 |
| ring of 16 | 0.5 | 0.3935 | 0.394 ± 0.0010 | 0.128 | | | | 1.00 ± 0.024 | 0.363 | 0.0196 ± 0.0026 |
| ring of 16 | 0.75 | 0.3935 | 0.393 ± 0.00093 | −0.884 | | | | 0.982 ± 0.024 | −1.66 | 0.0200 ± 0.0051 |
| ring of 32 | 0 | 0.3935 | 0.393 ± 0.0011 | 0.0327 | 0.667 ± 0.00071 | 0.667 | 0.912 | undefined | | 0.0229 ± 0.0033 |
| ring of 32 | 0.5 | 0.3935 | 0.394 ± 0.00089 | 0.0929 | | | | 0.977 ± 0.030 | −1.72 | 0.0220 ± 0.0044 |
| grid of 36 | 0 | 0.3935 | 0.394 ± 0.0010 | 1.00 | 0.800 ± 0.00063 | 0.800 | 1.22 | undefined | | 0.0224 ± 0.0030 |
| grid of 36 | 0.5 | 0.3935 | 0.393 ± 0.00075 | −0.245 | | | | 0.992 ± 0.012 | −1.52 | 0.0220 ± 0.0027 |

Fields: `spent_share`, `leaving_share`, `share_slope`, `share_gap`, each against `known`.

- **K1 fails on the ring of 16 at s 0.** All five seeds are below the rule's value there (0.3919,
  0.3919, 0.3931, 0.3929, 0.3918), by −0.0029 of it (computed: the mean over the rule's value,
  minus 1). The same quantity agrees with the rule in the other seven settings, the ring of 32 at
  s 0 among them (0.0327 standard errors). With 5 seeds the test fails a true answer with a chance
  of 0.0399, and over the 29 checks of K1, K2, K3, K5, K6 and K7 against a rule's value (the ones
  K5 and K6 share counted once; on 5 seeds or, in the `reach` 0 rows, 10) 1.03 failures are
  expected if every answer held (computed: the chance is P(|t| > 3) for Student's t with n − 1
  degrees of freedom, n the seeds behind the check, from `scipy.stats.t`, which takes the seeds'
  values to spread normally; the count is the sum of the 29 chances). K9 is not among them, since
  its test also asks for the ratio outside a range. Not explained. It changes no measure.
- **K3 is checked by two numbers** (`transport.share_check`). The **slope** says how the month's
  share of what left a market that reached a neighbour follows the rule's share, over months and
  pairs, weighted by what left: 1 if shoppers follow the weights, 0 if they ignore them. When
  shoppers are blind to price the rule's shares never leave an even split, so the slope is
  undefined there (stored as `null`). The **largest gap**, over pairs, between the share that
  reached a neighbour over the run and the rule's share is 0.0188 to 0.0229 in every setting. It
  has no rule's value of its own, since any finite run makes it positive; it is reported, not
  tested.

**K4, K5 and K6: the `reach` 0 rows.** The rule is `known.d_no_memory`; in se computed, as above.

| row | wages between markets (coins) | jobs between markets | rule | D first | in se | D steady | in se | wage part, first | wage part, steady |
|---|---|---|---|---|---|---|---|---|---|
| ring, length 4, s 0 | 0 | 0 | 0.131 | 0.122 ± 0.044 | −0.685 | 0.134 ± 0.014 | 0.551 | 0 ± 0 | 0 ± 0 |
| ring, length 8, s 0 | 0 | 0 | 0.131 | 0.193 ± 0.12 | 1.56 | 0.134 ± 0.015 | 0.662 | 0 ± 0 | 0 ± 0 |
| ring, length 8, s 0.5 | 0 | 0 | 0.131 | 0.0954 ± 0.086 | −1.32 | 0.205 ± 0.026 | 9.11 | 0 ± 0 | 0 ± 0 |

Fields: `cross_market_wages` and `cross_market_jobs` (summed over the 20 runs of a row and every
month after the first 60), `held.d`. K4 is an identity: only the unemployed move house, so a job
spans two markets only if hiring reached across (design section 5). K5 is checked on D in the
first held month and on D steady, the mean of months 13 to 24, not on each month. It is read at
s 0 only; at s 0.5 D steady (0.205 ± 0.026) is not K5's case, since the prices shoppers see change
during the hold (section 10).

**K7: the pump.** The rule is `known.edge_flow`; in se computed, as above.

| graph | coins a month | s | half the pump | net flow per edge | in se |
|---|---|---|---|---|---|
| ring of 16 | 400 | 0 | 200 | 202 ± 9.0 | 0.478 |
| ring of 16 | 400 | 0.5 | 200 | 195 ± 12 | −0.940 |
| ring of 16 | 800 | 0 | 400 | 401 ± 7.3 | 0.182 |
| ring of 16 | 800 | 0.5 | 400 | 399 ± 3.2 | −0.544 |
| ring of 16 | 1,200 | 0 | 600 | 597 ± 8.3 | −0.742 |
| ring of 16 | 1,200 | 0.5 | 600 | 597 ± 8.4 | −0.886 |
| ring of 32 | 400 | 0 | 200 | 191 ± 13 | −1.50 |
| ring of 32 | 400 | 0.5 | 200 | 199 ± 4.5 | −0.663 |

That the current is half the pump is forced by conservation once the profile is steady (design
anti-goals): K7 checks the runs, and is not a finding about the economy.

**K8.** In every market and month of every run, the 60 discarded months included, the run checks
that the money at the start plus the coins received minus the coins sent equals the money at the
end. Each run's largest miss is kept; `unexplained_coins`, the largest of them over a row's runs
(their sum for the patterns), is 0 in all 30 rows. The design's form of K8, that the change of a
pattern's size is what the month's flows carried along it and so that the parts of D add up to D,
follows from it (**mechanical**).

**K9: the spending part of D against the rule.** The rule's value (`held.rule_spending`) is
computed in each held month of each run from the month's starting money and the prices shoppers
saw. "÷" is computed: the mean of the spending part over seeds divided by the mean of the rule's
value. "in se" is computed: the paired difference, spending part − rule, seed by seed.

| row | first month: spending part | rule | ÷ | in se | months 13 to 24: spending part | rule | ÷ | in se |
|---|---|---|---|---|---|---|---|---|
| ring, length 4, s 0 | 0.129 ± 0.042 | 0.131 ± 0 | 0.9823 | −0.244 | 0.113 ± 0.012 | 0.131 ± 0 | 0.8615 | −6.94 |
| ring, length 4, s 0.5 | 0.112 ± 0.072 | 0.130 ± 0.022 | 0.8585 | −0.875 | 0.0759 ± 0.018 | 0.0949 ± 0.0089 | 0.7996 | −4.16 |
| ring, length 8, s 0 | 0.136 ± 0.078 | 0.131 ± 0 | 1.039 | 0.292 | 0.117 ± 0.020 | 0.131 ± 0 | 0.8935 | −3.09 |
| ring, length 8, s 0.5 | 0.0954 ± 0.14 | 0.129 ± 0.026 | 0.7409 | −1.05 | 0.148 ± 0.029 | 0.164 ± 0.0070 | 0.9060 | −2.61 |
| ring, length 16, s 0 | 0.160 ± 0.24 | 0.131 ± 0 | 1.219 | 0.373 | 0.130 ± 0.069 | 0.131 ± 0 | 0.9923 | −0.0460 |
| ring, length 16, s 0.5 | 0.164 ± 0.28 | 0.140 ± 0.032 | 1.167 | 0.279 | 0.204 ± 0.056 | 0.222 ± 0.012 | 0.9212 | −0.995 |
| ring, length 8, s 0, size 0.15 | 0.187 ± 0.12 | 0.131 ± 0 | 1.423 | 1.46 | 0.123 ± 0.039 | 0.131 ± 0 | 0.9403 | −0.638 |
| ring, length 8, s 0.5, size 0.15 | 0.0306 ± 0.16 | 0.142 ± 0.053 | 0.2150 | −2.46 | 0.154 ± 0.059 | 0.154 ± 0.011 | 0.9986 | −0.0110 |
| grid, length 6, s 0 | 0.0742 ± 0.059 | 0.0787 ± 0 | 0.9424 | −0.243 | 0.0708 ± 0.0096 | 0.0787 ± 0 | 0.9002 | −2.59 |
| grid, length 6, s 0.5 | 0.0623 ± 0.046 | 0.0691 ± 0.012 | 0.9004 | −0.497 | 0.0955 ± 0.017 | 0.0942 ± 0.0042 | 1.014 | 0.253 |
| ring, length 4, s 0, reach 0 | 0.122 ± 0.044 | 0.131 ± 0 | 0.9273 | −0.685 | 0.134 ± 0.014 | 0.131 ± 0 | 1.019 | 0.569 |
| ring, length 8, s 0, reach 0 | 0.193 ± 0.12 | 0.131 ± 0 | 1.470 | 1.56 | 0.134 ± 0.015 | 0.131 ± 0 | 1.025 | 0.682 |
| ring, length 8, s 0.5, reach 0 | 0.0958 ± 0.086 | 0.131 ± 0.022 | 0.7283 | −1.30 | 0.205 ± 0.026 | 0.203 ± 0.0087 | 1.007 | 0.181 |
| ring, length 8, s 0, reach 1 | 0.132 ± 0.076 | 0.131 ± 0 | 1.006 | 0.0318 | 0.129 ± 0.027 | 0.131 ± 0 | 0.9821 | −0.271 |

The design set no test for K9, which is approximate: it expected the rule's value to sit a few
percent above the measured one, because wages move money during the month before it is spent, and
its diagnostics had found the measured value between 1% above the rule's and 13% below it (measured
÷ rule from 0.87 to 1.01). This report counts K9 as failing where the measured spending part is both
outside that range and more than three standard errors from the rule's value. That happens in two
rows, both at length 4 over held months 13 to 24: 0.8615 at s 0 (−6.94 standard errors) and 0.7996
at s 0.5 (−4.16). Either test alone would mark more. Three standard errors alone would also fail
length 8 at s 0 over months 13 to 24 (0.8935, −3.09). The range alone would also fail three rows
over months 13 to 24 in which the measured value is above the rule's (1.014 to 1.025), each within
one standard error of it, and nine first months, where the spread is large. Measured from the
range rather than from the rule's value, the two failing ratios are 0.424 (s 0) and 1.42 (s 0.5)
of their own standard errors below 0.87, within three (computed: the standard errors are 0.020 and
0.050, by the delta method for a ratio of two means from the same runs, the sd over seeds of
spending part − ratio × rule, over √n times the mean of the rule). In the first held month no row
differs from the rule (all within 2.46 standard errors). With hiring kept inside markets the
measured value is at or above the rule's over months 13 to 24 (1.007 to 1.025): **consistent with**
the design's reason for the shortfall, which is not tested here.

## 3. The flow that answers a held difference

Ring of 32, shoppers blind to price (s 0), size 0.3. "steady − first" is the paired difference,
seed by seed: stored (`held.steady_minus_first`) for all flows and wages, computed here the same
way for spending and movers, with its in se from `transport.gap_in_se` (paired).

| length | part | D first | D steady | steady − first | in se | build-up month |
|---|---|---|---|---|---|---|
| 4 | all | 0.178 ± 0.048 | 0.217 ± 0.010 | 0.0388 ± 0.052 | 3.36 | |
| 4 | spending | 0.129 ± 0.042 | 0.113 ± 0.012 | −0.0158 ± 0.044 (computed) | −1.62 (computed) | |
| 4 | wages | 0.0496 ± 0.028 | 0.104 ± 0.0077 | 0.0546 ± 0.029 | 8.53 | 2 |
| 4 | movers | −0.000114 ± 0.00056 | −0.000155 ± 0.00015 | −0.0000409 ± 0.00060 (computed) | −0.302 (computed) | |
| 8 | all | 0.195 ± 0.078 | 0.295 ± 0.022 | 0.100 ± 0.076 | 5.91 | |
| 8 | spending | 0.136 ± 0.078 | 0.117 ± 0.020 | −0.0191 ± 0.077 (computed) | −1.11 (computed) | |
| 8 | wages | 0.0589 ± 0.029 | 0.178 ± 0.010 | 0.119 ± 0.030 | 18.0 | 3 |
| 8 | movers | −0.000191 ± 0.0013 | 0.000121 ± 0.00034 | 0.000312 ± 0.0013 (computed) | 1.10 (computed) | |
| 16 | all | 0.210 ± 0.25 | 0.340 ± 0.075 | 0.131 ± 0.26 | 1.57 | |
| 16 | spending | 0.160 ± 0.24 | 0.130 ± 0.069 | −0.0297 ± 0.26 (computed) | −0.356 (computed) | |
| 16 | wages | 0.0505 ± 0.078 | 0.210 ± 0.027 | 0.160 ± 0.093 | 5.43 | 2 |
| 16 | movers | −0.000688 ± 0.0011 | −0.000260 ± 0.00069 | 0.000428 ± 0.0012 (computed) | 1.15 (computed) | |

**The flow builds, and the build-up is wages.** At length 8, D is 0.195 ± 0.078 in the first held
month and 0.295 ± 0.022 over held months 13 to 24. Their paired difference, 0.100 ± 0.076, is 5.91
standard errors: they differ, which is the first sign of memory (section 11). The wage part goes
from 0.0589 ± 0.029 to 0.178 ± 0.010 (18.0 standard errors). Its mean over seeds is 0.0589, 0.0866,
0.125, 0.151, 0.149 and 0.151 in held months 1 to 6, so it passes half its steady value in month 3,
its build-up month, and is at 0.151 by month 4. D in all rises with it: 0.195, 0.217, 0.267, 0.272,
0.265 and 0.273 in the same months. The spending part does not build (0.136 ± 0.078 to 0.117 ±
0.020; −1.11 standard errors, computed), and the part carried by people who move is at most
0.000688 in size in every mean of the table.

At length 4 the same happens on a smaller scale: D from 0.178 ± 0.048 to 0.217 ± 0.010 (3.36
standard errors), the wage part from 0.0496 ± 0.028 to 0.104 ± 0.0077 (8.53), build-up month 2. At
length 16 the steady D is the largest, 0.340 ± 0.075, and the wage part builds (0.0505 ± 0.078 to
0.210 ± 0.027; 5.43 standard errors; build-up month 2), but D in all does not differ from its first
month (1.57 standard errors): with 10 seeds the first month at length 16 is too noisy to read, as
the design's limits expected (section 13).

Part of D is wages from the first held month on (0.0496 to 0.0589 at the three lengths), and the
job imbalance at the end of that month is already 25.4 to 39.4 net jobs per unit of money
difference (section 6).

![D and its parts by held month, shoppers blind to price, ring of 32: lengths 4, 8 and 16, and length 8 with hiring kept inside markets](figures/15-build_up.png)

*D in all and its three parts by held month (mean ± sd over seeds), and the spending the shopping
rule gives (dashed). In the panel with hiring kept inside markets (`reach` 0) the wage part is 0,
so the line of all flows lies under the spending line.*

## 4. Fresh against released

Three months after the last placing (`after.decay_ratio`), and the D a seepage with no memory would
need to leave that much (`after.decay_d`). "released − fresh" is the paired difference, seed by
seed (`decay_held_minus_fresh`).

| row | decay ratio, fresh | released | released − fresh | in se | `decay_d`, fresh | `decay_d`, released |
|---|---|---|---|---|---|---|
| ring, length 4, s 0 | 0.205 ± 0.10 | 0.0896 ± 0.093 | −0.115 ± 0.13 | −4.04 | 0.220 ± 0.070 | 0.268 ± 0.058 (n = 17 of 20) |
| ring, length 4, s 0.5 | 0.269 ± 0.11 | 0.268 ± 0.12 | −0.000644 ± 0.16 | −0.0124 | 0.183 ± 0.046 | 0.168 ± 0.028 (n = 9 of 10) |
| ring, length 8, s 0 | 0.645 ± 0.078 | 0.521 ± 0.10 | −0.124 ± 0.15 | −3.71 | 0.235 ± 0.062 | 0.339 ± 0.093 |
| ring, length 8, s 0.5 | 0.626 ± 0.084 | 0.506 ± 0.072 | −0.120 ± 0.10 | −5.37 | 0.249 ± 0.067 | 0.350 ± 0.067 |
| ring, length 16, s 0 | 0.877 ± 0.053 | 0.829 ± 0.040 | −0.0486 ± 0.061 | −2.52 | 0.283 ± 0.13 | 0.400 ± 0.097 |
| ring, length 16, s 0.5 | 0.862 ± 0.055 | 0.828 ± 0.035 | −0.0339 ± 0.061 | −1.77 | 0.320 ± 0.13 | 0.401 ± 0.086 |
| grid, length 6, s 0 | 0.635 ± 0.068 | 0.477 ± 0.12 | −0.157 ± 0.15 | −3.22 | 0.142 ± 0.031 | 0.224 ± 0.071 |
| grid, length 6, s 0.5 | 0.584 ± 0.074 | 0.434 ± 0.091 | −0.151 ± 0.13 | −3.66 | 0.165 ± 0.036 | 0.246 ± 0.053 |

**A released pattern decays faster than a fresh one.** At length 8 and s 0, a fresh pattern keeps
0.645 ± 0.078 of its size three months after it was placed, and a pattern released after the hold
keeps 0.521 ± 0.10. The paired difference, −0.124 ± 0.15, is −3.71 standard errors: they differ,
which is the second sign of memory (section 11). At the moment of release both hold the same money
on the same markets, placed to the same targets. What differs is the rest of the economy, the job
imbalance built during the hold among it (section 6), and its age. Months are counted after the 60
months of burn-in (section 1): the fresh pattern is placed before month 1, month 61 of the run, and
the released one is placed last before month 25, month 85 of the run. So the released pattern's
three months (25 to 27) come 24 months after the fresh one's (1 to 3). The age control below
separates the two.

In terms of D, a seepage with no memory would need D = 0.235 ± 0.062 to leave the fresh ratio and
0.339 ± 0.093 to leave the released one. The first lies between D first (0.195 ± 0.078) and D
steady (0.295 ± 0.022) of section 3, and the second is above D steady: **consistent with** a fresh
pattern met by a flow that builds while it decays, and a released one met at once by the flow the
hold had built.

**The age control.** A fresh pattern placed as late in the run as the released one decays like an
early fresh one, so the faster decay after a hold is the hold's (**tested**). This control was
added after the 400 runs, at the owner's request, when the whole-branch review found the age
difference (`experiments/transport/transport_age.py`, committed before it first ran, at a commit
the same cleanup removed; its measure, mark and reading were fixed in its docstring first;
`results/transport_age.json`, written by `uv run python -m experiments.transport.transport_age
--out results --workers 8`, 40 runs in 370 s). On the verdict's row (ring of 32, length 8, s 0, 20 seeds, the same seed keys), the pattern
is placed once, before month 25, on an economy that has held no pattern, and its decay ratio is
read at the end of month 27, when the released one's is. To check the keys, every fresh run was
run again and reproduced the stored values exactly.

| decay ratio | value |
|---|---|
| fresh, placed before month 1 (stored) | 0.645 ± 0.078 |
| late fresh, placed before month 25 | 0.653 ± 0.096 |
| released, last placed before month 25 (stored) | 0.521 ± 0.10 |

Late − released is 0.132 ± 0.13, 4.37 standard errors (paired): they differ, with the same age and
only the hold between them. Late − fresh is 0.00794 ± 0.11, 0.336 standard errors (paired): within
the test, two years apart in age and no hold in either. The control's reading, fixed before it
ran, is **hold**.

The released pattern keeps less than the fresh one in all eight rows, and differs from it beyond
three standard errors in five: at length 8 at both sensitivities (−3.71 and −5.37), at length 4 and
s 0 (−4.04), and on the grid (−3.22 and −3.66). At length 16 the gaps stay within the test (−2.52
and −1.77), and at length 4 and s 0.5 there is almost none (−0.0124 standard errors).

**`decay_d` at length 4 rests on fewer seeds and leans slow.** At length 4 three months take most
of a pattern away: the released ratio is 0.0896 ± 0.093 at s 0. In 3 of its 20 released runs, and
1 of 10 at s 0.5, the pattern was below zero three months after release (ratios −0.0623, −0.0341
and −0.101; −0.00425), so `decay_d` is undefined there. Those are the fastest decays, so the means
over the other seeds, 0.268 ± 0.058 (n = 17 of 20) and 0.168 ± 0.028 (n = 9 of 10), lean slow
(**mechanical**). The decay ratios themselves are defined in every seed.

![The size left, over the size placed, after the last placing: fresh and released, by length, grid and sensitivity](figures/15-decay.png)

*The size left over the size placed, by month after the last placing (mean ± sd over seeds), fresh
(blue) and released after the hold (red), for the eight rows of the table. Pale bars mark each
curve's dip; none of these passes four standard errors. The `reach` rows of section 7 are not
drawn.*

**The dips and rebounds** of every curve (`after.dip`, `after.rebound`; months counted from the
last placing; the standard error is that of the six-month mean across seeds, as stored):

| row | run | dip: months | mean | se | in se | rebound: months | mean | se | in se |
|---|---|---|---|---|---|---|---|---|---|
| ring, length 4, s 0 | fresh | 25 to 30 | −0.0318 | 0.019 | −1.67 | 31 to 36 | 0.0297 | 0.019 | 1.60 |
| ring, length 4, s 0 | released | 4 to 9 | −0.0385 | 0.022 | −1.77 | 22 to 27 | 0.0353 | 0.018 | 2.01 |
| ring, length 4, s 0.5 | fresh | 33 to 38 | −0.0439 | 0.026 | −1.71 | none | | | |
| ring, length 4, s 0.5 | released | 18 to 23 | −0.0181 | 0.024 | −0.764 | 25 to 30 | 0.0636 | 0.016 | 3.92 |
| ring, length 8, s 0 | fresh | 19 to 24 | −0.0316 | 0.019 | −1.63 | 29 to 34 | 0.00956 | 0.020 | 0.478 |
| ring, length 8, s 0 | released | 29 to 34 | −0.0325 | 0.022 | −1.50 | 43 to 48 | 0.0107 | 0.020 | 0.537 |
| ring, length 8, s 0.5 | fresh | 27 to 32 | −0.0207 | 0.019 | −1.07 | 36 to 41 | 0.0267 | 0.021 | 1.26 |
| ring, length 8, s 0.5 | released | 38 to 43 | −0.0138 | 0.020 | −0.705 | none | | | |
| ring, length 16, s 0 | fresh | none | | | | none | | | |
| ring, length 16, s 0 | released | none | | | | none | | | |
| ring, length 16, s 0.5 | fresh | none | | | | none | | | |
| ring, length 16, s 0.5 | released | none | | | | none | | | |
| ring, length 8, s 0, size 0.15 | released | 25 to 30 | −0.0502 | 0.044 | −1.13 | 35 to 40 | 0.0939 | 0.062 | 1.52 |
| ring, length 8, s 0.5, size 0.15 | released | 18 to 23 | −0.0708 | 0.030 | −2.39 | 32 to 37 | 0.0772 | 0.061 | 1.26 |
| grid, length 6, s 0 | fresh | 17 to 22 | −0.0346 | 0.040 | −0.864 | 32 to 37 | 0.0382 | 0.032 | 1.20 |
| grid, length 6, s 0 | released | 12 to 17 | −0.0374 | 0.023 | −1.60 | 36 to 41 | 0.0497 | 0.031 | 1.59 |
| grid, length 6, s 0.5 | fresh | 28 to 33 | −0.00966 | 0.019 | −0.498 | 34 to 39 | 0.0135 | 0.023 | 0.597 |
| grid, length 6, s 0.5 | released | 23 to 28 | −0.0131 | 0.019 | −0.701 | 41 to 46 | 0.0290 | 0.017 | 1.72 |
| ring, length 4, s 0, reach 0 | fresh | 23 to 28 | −0.0211 | 0.040 | −0.525 | 36 to 41 | 0.0140 | 0.053 | 0.266 |
| ring, length 4, s 0, reach 0 | released | 34 to 39 | −0.0299 | 0.032 | −0.934 | 43 to 48 | 0.0713 | 0.037 | 1.91 |
| ring, length 8, s 0, reach 0 | fresh | none | | | | none | | | |
| ring, length 8, s 0, reach 0 | released | none | | | | none | | | |
| ring, length 8, s 0.5, reach 0 | fresh | 32 to 37 | −0.0433 | 0.018 | −2.46 | none | | | |
| ring, length 8, s 0.5, reach 0 | released | 35 to 40 | −0.0383 | 0.046 | −0.840 | 41 to 46 | 0.0115 | 0.036 | 0.323 |
| ring, length 8, s 0, reach 1 | fresh | 19 to 24 | −0.0606 | 0.012 | −5.19 | 38 to 43 | 0.0197 | 0.020 | 0.960 |
| ring, length 8, s 0, reach 1 | released | 43 to 48 | −0.0172 | 0.029 | −0.601 | none | | | |

"none": no six-month mean below zero (a dip), or none above zero after the dip (a rebound). The
trace checks each dip's and rebound's months and mean against the stored monthly means; the
standard errors are as stored.

**Does any pass four?** None of the four curves the verdict reads (lengths 4 and 8, s 0, fresh and
released): their dips are −1.67, −1.77, −1.63 and −1.50 standard errors. Their six-month means,
−0.0316 to −0.0385 of the placed size, are below zero but within the test, and smaller than about
5% of the pattern's size, below which the design expected an overshoot not to be seen with 20
seeds (design section 11). The threshold is four, not three, because a dip is the deepest of many
overlapping windows: the design set it for "the deepest of some forty overlapping windows on each
of four curves" (design section 6), the four the verdict reads. Searched over all 26 curves, one
dip passes: the fresh pattern at length 8 in the control with hiring reach 1, at −5.19 standard
errors (months 19 to 24, mean −0.0606, standard error 0.012; section 7). That search is wider than
the threshold allows for, and this dip's standard error is the smallest of the 20 dips: the spread
across seeds it implies is 0.037, against 0.056 to 0.14 for the other 19 (computed: the stored
standard error × √n, with n the row's seeds). No rebound passes four; the largest is 3.92 standard
errors (length 4, s 0.5, released, months 25 to 30), after a dip of −0.764.

## 5. Proportion

The design's test (design section 8) compares D steady at the two placed sizes and D_pump at the
three pump strengths, with shoppers blind to price; the flow is not proportional to the push if
any of these gaps passes three standard errors (independent means).

**Two sizes**, length 8:

- At s 0, D steady is 0.295 ± 0.022 at size 0.3 (20 seeds) and 0.303 ± 0.036 at size 0.15 (10
  seeds): −0.594 standard errors (`verdict.proportion.sizes_in_se`). D first is 0.195 ± 0.078 and
  0.219 ± 0.14; the wage part over months 13 to 24 is 0.178 ± 0.010 and 0.180 ± 0.022.
- At s 0.5, outside the test: D steady 0.322 ± 0.027 and 0.333 ± 0.052, −0.630 standard errors
  (computed the same way). D first is 0.146 ± 0.13 and 0.0842 ± 0.16; the wage part 0.174 ± 0.011
  and 0.180 ± 0.019.

**Three strengths**, ring of 16:

| s | coins a month | fall per edge | R² | D_pump |
|---|---|---|---|---|
| 0 | 400 | 0.0237 ± 0.0066 | 0.909 ± 0.092 | 0.460 ± 0.17 |
| 0 | 800 | 0.0564 ± 0.0030 | 0.985 ± 0.011 | 0.355 ± 0.019 |
| 0 | 1,200 | 0.0799 ± 0.0041 | 0.994 ± 0.0033 | 0.376 ± 0.019 |
| 0.5 | 400 | 0.0211 ± 0.0055 | 0.804 ± 0.21 | 0.506 ± 0.16 |
| 0.5 | 800 | 0.0410 ± 0.0030 | 0.980 ± 0.014 | 0.490 ± 0.034 |
| 0.5 | 1,200 | 0.0625 ± 0.0035 | 0.980 ± 0.017 | 0.482 ± 0.026 |

At s 0 the pairwise gaps of D_pump are 1.38 standard errors (400 against 800 coins), 1.10 (400
against 1,200) and −1.75 (800 against 1,200) (`verdict.proportion.pump_in_se`). At s 0.5, outside
the test, they are 0.219, 0.343 and 0.458 (computed the same way). The fall of money per edge
grows with the pump. At 400 coins it is small beside the noise (R² 0.909 ± 0.092 at s 0, 0.804 ±
0.21 at s 0.5), and D_pump has its largest spread there (0.460 ± 0.17).

**The flow is proportional to the push** by the design's test (`proportional` true): no gap passes
three standard errors. So the verdict is not limited to the standard size, within these two sizes
and three strengths (section 13).

![A steady pump: money along the ring by distance from the fed market, and the net flow through each edge by kind](figures/15-pump.png)

*Left (s 0) and middle (s 0.5): the mean of x at each step from the fed market towards the drained
one, for the four pumps (mean ± sd over seeds), with the line fitted on the markets strictly
between the two ends. Right: the net flow per edge away from the fed market, by kind (bars), in
all (crosses), and half the pump (dashed), for the eight pump rows.*

## 6. The carrier

**The job imbalance builds with the wage part.** Rows with hiring across markets; coins per net
job over held months 13 to 24, beside the mean wage of a job between two markets in the ordinary
runs of the same graph and sensitivity (`cross_wage`). In se: computed, two independent means
(`transport.gap_in_se`).

| row | job imbalance, first | steady | build-up month: jobs | wage part | coins per net job | wage of a job between markets, ordinary runs | in se |
|---|---|---|---|---|---|---|---|
| ring, length 4, s 0 | 25.4 ± 10 | 58.5 ± 3.1 | 2 | 2 | 35.7 ± 2.6 | 34.3 ± 0.20 | 2.35 |
| ring, length 4, s 0.5 | 27.1 ± 12 | 60.1 ± 5.6 | 2 | 1 | 36.5 ± 3.1 | 34.4 ± 0.15 | 2.16 |
| ring, length 8, s 0 | 29.8 ± 12 | 92.5 ± 8.2 | 2 | 3 | 38.6 ± 2.4 | 34.3 ± 0.20 | 7.96 |
| ring, length 8, s 0.5 | 30.4 ± 13 | 93.9 ± 6.6 | 2 | 3 | 37.1 ± 1.4 | 34.4 ± 0.15 | 8.48 |
| ring, length 16, s 0 | 39.4 ± 20 | 109 ± 16 | 2 | 2 | 38.8 ± 2.7 | 34.3 ± 0.20 | 5.30 |
| ring, length 16, s 0.5 | 41.0 ± 16 | 104 ± 19 | 2 | 2 | 38.3 ± 3.2 | 34.4 ± 0.15 | 3.82 |
| ring, length 8, s 0, size 0.15 | 23.5 ± 25 | 93.8 ± 15 | 2 | 3 | 38.7 ± 3.1 | 34.3 ± 0.20 | 4.42 |
| ring, length 8, s 0.5, size 0.15 | 14.2 ± 26 | 98.3 ± 14 | 3 | 3 | 36.9 ± 3.9 | 34.4 ± 0.15 | 2.00 |
| grid, length 6, s 0 | 21.6 ± 8.3 | 62.0 ± 2.8 | 2 | 2 | 37.5 ± 1.5 | 34.1 ± 0.32 | 6.69 |
| grid, length 6, s 0.5 | 18.6 ± 11 | 60.7 ± 7.7 | 2 | 2 | 37.4 ± 2.4 | 34.3 ± 0.20 | 4.16 |
| ring, length 8, s 0, reach 1 | 25.6 ± 19 | 110 ± 7.5 | 2 | 3 | 38.6 ± 2.0 | 34.3 ± 0.20 | 6.57 |

At length 8 and s 0 the job imbalance is 29.8 ± 12 net jobs per unit of money difference at the end
of the first held month and 92.5 ± 8.2 over months 13 to 24. Its mean over seeds is 29.8, 54.0,
70.5, 77.9, 81.3 and 89.6 in held months 1 to 6, and its build-up month is 2, one month before the
wage part's (3). In 6 of the 11 rows the two share a build-up month; in 4 the wage part's comes one
month after the jobs', and in one (length 4, s 0.5) one month before. So in 10 of the 11 rows the
jobs build up no later than the wages. A build-up month is read from the means over seeds a month
at a time. This is **consistent with** jobs carrying the wages, each job sending a wage across
every month it lasts; it is not tested.

**Coins per net job against the wage of a job between markets.** At length 8 and s 0 coins per net
job is 38.6 ± 2.4 coins of net wages a month, against 34.3 ± 0.20 paid on average by a job between
two markets in the ordinary runs on the same ring at the same sensitivity (34.0 to 34.6 over all
eight ordinary settings). The two differ, by 7.96 standard errors. Coins per net job is above the
mean wage beyond three standard errors in 8 of the 11 rows, agrees with it in the other three (both
rows at length 4, and the small size at s 0.5), and is below it in none. It is the net wage flow
over the net jobs, so jobs that pay more than the average job between markets would raise it, and
so would a difference between the wages paid in the two directions, spread over all the jobs that
cross; which of these it is, is not measured here.

**Under the pump** the same is found. Coins per net job is computed per seed: the wage flow per
edge over the net jobs per edge (`edge_flow.wages` / `net_jobs_per_edge`). It is compared with the
mean wage of a job between markets in the same runs (`cross_wage`), so the gap is a paired
difference, seed by seed (in se: computed).

| graph | coins a month | s | net jobs per edge | wage flow per edge | coins per net job (computed) | wage of a job between markets, same runs | in se |
|---|---|---|---|---|---|---|---|
| ring of 16 | 400 | 0 | 2.77 ± 0.66 | 105 ± 30 | 37.5 ± 4.6 | 34.3 ± 0.13 | 1.57 |
| ring of 16 | 400 | 0.5 | 2.72 ± 0.50 | 112 ± 14 | 41.8 ± 6.2 | 34.2 ± 0.27 | 2.79 |
| ring of 16 | 800 | 0 | 6.19 ± 0.46 | 221 ± 17 | 35.7 ± 0.81 | 34.0 ± 0.55 | 4.43 |
| ring of 16 | 800 | 0.5 | 5.21 ± 0.38 | 189 ± 12 | 36.4 ± 0.33 | 34.2 ± 0.23 | 10.3 |
| ring of 16 | 1,200 | 0 | 8.87 ± 0.55 | 330 ± 15 | 37.3 ± 1.5 | 34.2 ± 0.18 | 4.41 |
| ring of 16 | 1,200 | 0.5 | 7.63 ± 0.62 | 289 ± 14 | 37.9 ± 1.5 | 34.2 ± 0.18 | 6.22 |
| ring of 32 | 400 | 0 | 2.77 ± 0.27 | 107 ± 6.3 | 38.6 ± 2.3 | 34.3 ± 0.23 | 4.34 |
| ring of 32 | 400 | 0.5 | 2.32 ± 0.21 | 91.1 ± 8.7 | 39.3 ± 0.80 | 34.3 ± 0.30 | 14.8 |

Coins per net job is above the mean wage of a job between markets beyond three standard errors in
6 of the 8 pump rows, and agrees with it in the two at 400 coins a month on the ring of 16, where
the spread is largest; it is below it in none.

**Other stocks under a hold**, as sizes along the pattern over held months 13 to 24 (`held.stocks`),
beside the size of the money pattern itself, 0.3: the number of employers and the number of
residents, each over its mean across markets; the unemployed share; the share of a market's money
held by employers; the log of the price.

| row | employers | residents | unemployed share | employers' share of money | log price |
|---|---|---|---|---|---|
| ring, length 4, s 0 | 0.220 ± 0.036 | 0.00570 ± 0.0048 | −0.0129 ± 0.0045 | 0.0109 ± 0.0053 | −0.172 ± 0.019 |
| ring, length 4, s 0.5 | 0.213 ± 0.037 | 0.00512 ± 0.0049 | −0.0136 ± 0.0038 | 0.0220 ± 0.0066 | −0.129 ± 0.024 |
| ring, length 8, s 0 | 0.0447 ± 0.036 | 0.00102 ± 0.0017 | −0.0302 ± 0.0093 | 0.0212 ± 0.0071 | 0.0968 ± 0.019 |
| ring, length 8, s 0.5 | 0.0447 ± 0.033 | 0.000572 ± 0.0025 | −0.0336 ± 0.0057 | 0.0223 ± 0.0054 | 0.0822 ± 0.015 |
| ring, length 16, s 0 | −0.0488 ± 0.049 | 0.0000919 ± 0.00091 | −0.0457 ± 0.0086 | 0.0182 ± 0.0077 | 0.214 ± 0.017 |
| ring, length 16, s 0.5 | −0.0169 ± 0.051 | 0.000412 ± 0.0010 | −0.0418 ± 0.011 | 0.0164 ± 0.0065 | 0.214 ± 0.027 |
| grid, length 6, s 0 | 0.0579 ± 0.025 | 0.000725 ± 0.0014 | −0.0310 ± 0.0068 | 0.0242 ± 0.0062 | 0.0797 ± 0.019 |
| grid, length 6, s 0.5 | 0.0664 ± 0.039 | 0.000362 ± 0.0016 | −0.0284 ± 0.0063 | 0.0197 ± 0.0081 | 0.0665 ± 0.018 |

Where money is held high, residents barely follow it (at most 0.00570), the unemployed share is
lower in every row (−0.0129 to −0.0457) and employers hold a larger share of the money (0.0109 to
0.0242). The number of employers and the price change with the length: at length 4 the richest
markets have more employers (0.220 ± 0.036) and a lower price (−0.172 ± 0.019); at length 16 the
size of the number of employers is −0.0488 ± 0.049 and the price is higher (0.214 ± 0.017).
Reported, not explained.

![The job imbalance and the wage part of D by held month, length 8, at s 0 and 0.5, with their build-up months](figures/15-jobs.png)

*The job imbalance (left) and the wage part of D (right) by held month, pattern 8 markets long,
at s 0 (top) and 0.5 (bottom), mean ± sd over seeds, with the build-up month of each (dotted).*

## 7. The controls

**Hiring kept inside markets (`reach` 0).** No wage and no job crosses a market's border in any of
its 60 runs (K4, section 2), so D is spending alone. With shoppers blind to price D steady is 0.134
± 0.014 at length 4 and 0.134 ± 0.015 at length 8, against K5's 0.131 (0.551 and 0.662 standard
errors; table in section 2).

Read as the stored verdict reads the main row, the `reach` 0 row at length 8 and s 0 gives: D
steady − D first at −1.50 standard errors (paired), released − fresh at 0.885, and no dip beyond
four standard errors at length 4 or 8 (−0.525 fresh and −0.934 released at length 4; none below
zero at length 8). Neither sign and no overshoot: `transport.verdict` of these three inputs returns
**1, plain seepage** (computed), as the design expects.

The control differs from the main row only in `reach`, but it has 10 seeds against the main row's
20, and that decides what it can show. "10 seeds at the main row's strength" below is computed: the
main row's mean paired difference over its sd / √10. The gaps between the two rows are computed as
two independent means.

- **The flow builds only with hiring across markets: tested.** At the main row's strength, 10 seeds
  would show the build-up at 4.18 standard errors. The control shows −1.50, and the two rows'
  steady − first differ by 3.73 standard errors.
- **That the faster decay after a hold needs it too: consistent with the control, not tested.**
  At the main row's strength, 10 seeds would show the faster decay at only −2.62 standard errors,
  inside the mark of three, so its absence from the control (0.885) says little. The two rows'
  released − fresh differ by −2.97 standard errors, also inside three.

Which consequence of hiring across markets carries the build-up is not tested.

**Hiring reaching as far next door as at home (`reach` 1)**, length 8, s 0, beside the main row
(`reach` 0.5). In se: computed, two independent means.

| length 8, s 0 | `reach` 1 | `reach` 0.5 | in se |
|---|---|---|---|
| D first | 0.189 ± 0.068 | 0.195 ± 0.078 | −0.219 |
| D steady | 0.341 ± 0.028 | 0.295 ± 0.022 | 4.50 |
| wage part, first | 0.0569 ± 0.021 | 0.0589 ± 0.029 | −0.209 |
| wage part, steady | 0.212 ± 0.012 | 0.178 ± 0.010 | 7.66 |
| spending part, steady | 0.129 ± 0.027 | 0.117 ± 0.020 | 1.19 |
| job imbalance, steady | 110 ± 7.5 | 92.5 ± 8.2 | 5.83 |
| coins per net job | 38.6 ± 2.0 | 38.6 ± 2.4 | −0.104 |
| decay ratio, released | 0.453 ± 0.11 | 0.521 ± 0.10 | −1.63 |
| decay ratio, fresh | 0.626 ± 0.067 | 0.645 ± 0.078 | −0.684 |

With `reach` 1, D steady rises from 0.295 ± 0.022 to 0.341 ± 0.028 (4.50 standard errors), with the
wage part (0.178 ± 0.010 to 0.212 ± 0.012; 7.66) and a larger job imbalance (5.83), at the same
coins per net job; the spending part does not differ (1.19), nor D first (−0.219). The build-up
months are the same as at `reach` 0.5: 2 for the jobs and 3 for the wage part. Both signs show in
this row too: the flow builds by 7.62 standard errors (the wage part by 22.9), and released − fresh
is −5.53 standard errors (5.91, 18.0 and −3.71 in the main row, from 20 seeds).

**A dip beyond four standard errors in the control, left open.** The fresh pattern with `reach` 1
has its mean over seeds below zero in months 15 and 16, 18 to 27, 32 to 37 and 45 to 48 after the
placing, and above it in between; its lowest month is 21, at −0.089 (computed from the stored
monthly means). Its dip, months 19 to 24, is −0.0606 of the placed size with a standard error of
0.012: −5.19 standard errors, beyond the design's four. The threshold of four was set for the four
curves the verdict reads, and this dip was found by searching all 26 curves (section 4); and its
standard error is the smallest of the 20 dips: the spread across seeds it implies is 0.037, against
0.056 to 0.14 for the other 19 (computed: the stored standard error × √n). So the test it passes
was not set for it, and it passes with the narrowest spread of any dip; whether it is an overshoot
is not settled by these runs. The rebound after it is 0.960 standard errors, and the released
pattern of the same row dips to −0.601. It is an observation from one control of 10 seeds, not a
verdict.

## 8. D by distance

Distance is the number of markets from the richest to the poorest: half a pattern's length, or
half the ring under the pump, where the drained market is 8 (ring of 16) or 16 (ring of 32) markets
from the fed one. For a pattern, D steady and its parts over held months 13 to 24; for the pump,
D_pump and its parts.

Shoppers blind to price (s 0):

| distance | source | D first | D steady or D_pump | spending | wages | movers |
|---|---|---|---|---|---|---|
| 2 | pattern, length 4 | 0.178 ± 0.048 | 0.217 ± 0.010 | 0.113 ± 0.012 | 0.104 ± 0.0077 | −0.000155 ± 0.00015 |
| 3 | grid, length 6 | 0.110 ± 0.067 | 0.187 ± 0.013 | 0.0708 ± 0.0096 | 0.116 ± 0.0069 | 0.000222 ± 0.00060 |
| 4 | pattern, length 8 | 0.195 ± 0.078 | 0.295 ± 0.022 | 0.117 ± 0.020 | 0.178 ± 0.010 | 0.000121 ± 0.00034 |
| 8 | pattern, length 16 | 0.210 ± 0.25 | 0.340 ± 0.075 | 0.130 ± 0.069 | 0.210 ± 0.027 | −0.000260 ± 0.00069 |
| 8 | pump, ring of 16, 400 coins | | 0.460 ± 0.17 | 0.239 ± 0.16 | 0.222 ± 0.013 | −0.0000849 ± 0.00049 |
| 8 | pump, ring of 16, 800 coins | | 0.355 ± 0.019 | 0.160 ± 0.020 | 0.196 ± 0.019 | −0.000426 ± 0.00056 |
| 8 | pump, ring of 16, 1,200 coins | | 0.376 ± 0.019 | 0.168 ± 0.015 | 0.207 ± 0.012 | 0.0000996 ± 0.00018 |
| 16 | pump, ring of 32, 400 coins | | 0.371 ± 0.044 | 0.157 ± 0.026 | 0.197 ± 0.019 | −0.0000756 ± 0.00031 |

At the default sensitivity (s 0.5):

| distance | source | D first | D steady or D_pump | spending | wages | movers |
|---|---|---|---|---|---|---|
| 2 | pattern, length 4 | 0.173 ± 0.062 | 0.185 ± 0.015 | 0.0759 ± 0.018 | 0.109 ± 0.0061 | −0.000148 ± 0.00019 |
| 3 | grid, length 6 | 0.101 ± 0.056 | 0.208 ± 0.011 | 0.0955 ± 0.017 | 0.113 ± 0.013 | −0.000116 ± 0.00014 |
| 4 | pattern, length 8 | 0.146 ± 0.13 | 0.322 ± 0.027 | 0.148 ± 0.029 | 0.174 ± 0.011 | 0.0000111 ± 0.00041 |
| 8 | pattern, length 16 | 0.223 ± 0.28 | 0.402 ± 0.050 | 0.204 ± 0.056 | 0.198 ± 0.028 | 0.0000194 ± 0.00098 |
| 8 | pump, ring of 16, 400 coins | | 0.506 ± 0.16 | 0.217 ± 0.10 | 0.276 ± 0.056 | 0.000620 ± 0.0011 |
| 8 | pump, ring of 16, 800 coins | | 0.490 ± 0.034 | 0.258 ± 0.027 | 0.232 ± 0.018 | −0.000442 ± 0.00027 |
| 8 | pump, ring of 16, 1,200 coins | | 0.482 ± 0.026 | 0.247 ± 0.019 | 0.232 ± 0.016 | −0.000113 ± 0.00022 |
| 16 | pump, ring of 32, 400 coins | | 0.476 ± 0.038 | 0.256 ± 0.039 | 0.216 ± 0.016 | 0.000347 ± 0.00054 |

**With shoppers blind to price, the wage part grows with distance and the spending part does not.**
On the ring of 32, D steady is 0.217 ± 0.010, 0.295 ± 0.022 and 0.340 ± 0.075 at distances 2, 4 and
8: it differs between distances 2 and 4 (14.3 standard errors) and not between 4 and 8 (1.87). The
wage part differs at both steps (0.104 ± 0.0077, 0.178 ± 0.010, 0.210 ± 0.027; 25.5 and 3.69
standard errors), the spending part at neither (0.113 ± 0.012, 0.117 ± 0.020, 0.130 ± 0.069; 0.801
and 0.579). In se: computed, the longer length minus the shorter, two independent means. D first
is 0.178 ± 0.048, 0.195 ± 0.078 and 0.210 ± 0.25.

**The pump against the hold.** On the ring of 16, D_pump at s 0 is 0.460 ± 0.17, 0.355 ± 0.019 and
0.376 ± 0.019 at 400, 800 and 1,200 coins a month, and it agrees with D steady at length 16 at every
strength: 1.51, 0.596 and 1.43 standard errors (computed, two independent means). On the ring of 32,
16 markets from source to drain, D_pump is 0.371 ± 0.044. The pump's wage part is 0.196 ± 0.019 to
0.222 ± 0.013, against 0.210 ± 0.027 under the hold at length 16. Its spending part is above the
rule's 0.131 in mean in every pump row at s 0 (0.157 ± 0.026 to 0.239 ± 0.16), while under the
hold at length 16 it is at the rule (0.130 ± 0.069); this is not explained here. At s 0.5 the two
stronger pumps do not agree with the hold at length 16 (0.402 ± 0.050): 3.98 and 4.04 standard
errors (1.42 at 400 coins; computed the same way).

**The grid** (6 × 6, length 6, distance 3), with shoppers blind to price: D first 0.110 ± 0.067 and
D steady 0.187 ± 0.013, the wage part 0.116 ± 0.0069 over months 13 to 24. K2 holds on the grid
(0.800 ± 0.00063 against 0.800). K5's value on the grid is 0.0787, but the grid has no run with
`reach` 0, so K5 itself is not checked there. The spending part, whose rule's value at s 0 is K5's
number (0.0787 ± 0), is 0.0742 ± 0.059 in the first held month and 0.0708 ± 0.0096 over months 13
to 24 (K9 holds).

![D and its parts by distance, first held month and held months 13 to 24, at s 0 and 0.5, with the grid and the pump](figures/15-distance.png)

*D and its parts by distance (mean ± sd over seeds), in the first held month (left) and over held
months 13 to 24 (right), at s 0 (top) and 0.5 (bottom): circles, the patterns on the ring of 32;
open squares, the grid; stars, the pump (right-hand panels only). The three stars near distance 8
are the ring of 16 at 400, 800 and 1,200 coins a month, left to right, the middle one over the
circle of length 16; the one at 16 is the ring of 32. Dashed: the spending the shopping rule
gives.*

## 9. What regression sees

The audit's law fitted on the ordinary runs (section 1): the net flow on an edge, in units of m̄,
against the difference a month earlier, by least squares over months and edges.

| graph | s | spending on money | wages on money | all flows on money | spending on money, with price | spending on log price |
|---|---|---|---|---|---|---|
| ring of 16 | 0 | 0.114 ± 0.010 | 0.0871 ± 0.0027 | 0.202 ± 0.0077 | 0.109 ± 0.011 | 0.00710 ± 0.0031 |
| ring of 16 | 0.25 | 0.137 ± 0.010 | 0.0888 ± 0.0078 | 0.225 ± 0.0082 | 0.111 ± 0.0076 | 0.0362 ± 0.0014 |
| ring of 16 | 0.5 | 0.152 ± 0.013 | 0.0918 ± 0.0059 | 0.244 ± 0.0072 | 0.101 ± 0.011 | 0.0665 ± 0.0026 |
| ring of 16 | 0.75 | 0.223 ± 0.0087 | 0.0844 ± 0.0036 | 0.308 ± 0.011 | 0.0900 ± 0.0073 | 0.0906 ± 0.0025 |
| ring of 32 | 0 | 0.116 ± 0.0074 | 0.0837 ± 0.0027 | 0.200 ± 0.0056 | 0.112 ± 0.0080 | 0.00579 ± 0.0014 |
| ring of 32 | 0.5 | 0.157 ± 0.0073 | 0.0898 ± 0.0036 | 0.247 ± 0.0057 | 0.104 ± 0.0057 | 0.0660 ± 0.0021 |
| grid of 36 | 0 | 0.0692 ± 0.0027 | 0.0543 ± 0.0041 | 0.124 ± 0.0015 | 0.0668 ± 0.0030 | 0.00335 ± 0.00075 |
| grid of 36 | 0.5 | 0.0911 ± 0.0038 | 0.0581 ± 0.0015 | 0.149 ± 0.0032 | 0.0607 ± 0.0023 | 0.0410 ± 0.00081 |

Beside it, the patterns of section 3 and section 10, first and steady:

| row | s | D first | D steady | wage part, first | wage part, steady |
|---|---|---|---|---|---|
| ring, length 4 | 0 | 0.178 ± 0.048 | 0.217 ± 0.010 | 0.0496 ± 0.028 | 0.104 ± 0.0077 |
| ring, length 8 | 0 | 0.195 ± 0.078 | 0.295 ± 0.022 | 0.0589 ± 0.029 | 0.178 ± 0.010 |
| ring, length 16 | 0 | 0.210 ± 0.25 | 0.340 ± 0.075 | 0.0505 ± 0.078 | 0.210 ± 0.027 |
| grid, length 6 | 0 | 0.110 ± 0.067 | 0.187 ± 0.013 | 0.0357 ± 0.015 | 0.116 ± 0.0069 |
| ring, length 4 | 0.5 | 0.173 ± 0.062 | 0.185 ± 0.015 | 0.0608 ± 0.022 | 0.109 ± 0.0061 |
| ring, length 8 | 0.5 | 0.146 ± 0.13 | 0.322 ± 0.027 | 0.0505 ± 0.027 | 0.174 ± 0.011 |
| ring, length 16 | 0.5 | 0.223 ± 0.28 | 0.402 ± 0.050 | 0.0601 ± 0.047 | 0.198 ± 0.028 |
| grid, length 6 | 0.5 | 0.101 ± 0.056 | 0.208 ± 0.011 | 0.0384 ± 0.020 | 0.113 ± 0.013 |

**Regression sees the first month, not the steady flow.** With shoppers blind to price, all flows
on the money difference give 0.200 ± 0.0056 on the ring of 32 (0.202 ± 0.0077 on the ring of 16).
That agrees with D first at each of the three lengths (0.178 ± 0.048, 0.195 ± 0.078, 0.210 ± 0.25:
1.98, 0.291 and −0.120 standard errors) and differs from D steady at each, lying below it (0.217 ±
0.010, 0.295 ± 0.022, 0.340 ± 0.075: −5.00, −17.2 and −5.92). In se: computed, the regression's
coefficient minus D, two independent means. On the grid the same: 0.124 ± 0.0015 agrees with D
first, 0.110 ± 0.067 (0.652), and is below D steady, 0.187 ± 0.013 (−15.6). The wage coefficient,
0.0837 ± 0.0027 on the ring of 32, lies between the wage part's first month (0.0496 to 0.0589) and
its steady value (0.104 to 0.210). **Consistent with**, not tested: in ordinary runs the money
differences between neighbours come and go with the noise, so a regression on last month's
difference measures mostly the answer to fresh differences, and little of the answer to a
difference that lasts.

At s 0.5 the regression's 0.247 ± 0.0057 on the ring of 32 is below D steady at lengths 8 and 16
(−11.5 and −9.72 standard errors) but above it at length 4 (11.5), and above D first at lengths 4
and 8 (3.75 and 3.44; 0.281 at length 16). On the grid, 0.149 ± 0.0032 agrees with D first (2.74)
and is below D steady (−15.9). At this sensitivity the price acts on spending as well (section 10).

With the log price difference in the fit, the spending coefficient on money is 0.0900 to 0.112 on
the rings at every sensitivity, and the coefficient on price rises with s: 0.00710 ± 0.0031, 0.0362
± 0.0014, 0.0665 ± 0.0026 and 0.0906 ± 0.0025 at s 0, 0.25, 0.5 and 0.75 on the ring of 16 (in
units of m̄ a month per unit of log price difference).

## 10. At the default sensitivity

At s 0.5 prices register a month late, which would pass for memory and can hide it (design section
8), so the first sign is read there from the wage part alone: wages do not look at prices.

**The wage part builds at s 0.5 too.** At length 8 it is 0.0505 ± 0.027 in the first held month
and 0.174 ± 0.011 over months 13 to 24; the paired difference, 0.124 ± 0.030, is 18.5 standard
errors, and its build-up month is 3, as at s 0. D in all goes from 0.146 ± 0.13 to 0.322 ± 0.027
(5.88 standard errors), but that total holds the price's part too.

**The decay ratios, beside those of the control** (`reach` 0, same length and sensitivity):

| row | decay ratio, fresh | released | released − fresh | in se |
|---|---|---|---|---|
| ring, length 8, s 0.5 | 0.626 ± 0.084 | 0.506 ± 0.072 | −0.120 ± 0.10 | −5.37 |
| ring, length 8, s 0.5, reach 0 | 0.730 ± 0.096 | 0.655 ± 0.067 | −0.0745 ± 0.11 | −2.10 |

At s 0.5 the released pattern keeps 0.506 ± 0.072 against 0.626 ± 0.084 fresh, −5.37 standard
errors. With hiring kept inside markets the gap is within the test (0.655 ± 0.067 against 0.730 ±
0.096; −2.10), but it also agrees with the main row's gap (−1.09 standard errors, computed: two
independent means of released − fresh), so the control does not show that the faster decay needs
hiring across markets.

**What the price does with no wages across.** In the control at s 0.5, D goes from 0.0954 ± 0.086
in the first held month to 0.205 ± 0.026 over months 13 to 24 (paired difference 0.109 ± 0.094,
3.69 standard errors), with no wage part at all (0 ± 0): the total builds through spending alone.
The shopping rule, fed each month's money and the prices shoppers saw, does the same: 0.131 ±
0.022 in the first month and 0.203 ± 0.0087 over months 13 to 24 (K9 holds there), with the log
price 0.186 ± 0.019 higher along the pattern. So at s 0.5 the total flow builds even without the
carrier, through the prices that settle along the pattern during the hold (**consistent with** the
design's warning; the price pattern is measured, its cause is not isolated). This is why the verdict
is read at s 0, and the default sensitivity from the wage part.

The same price term sets the rule's spending part with hiring across markets (**mechanical**:
shoppers favour cheap markets). Over months 13 to 24 the log price is lower where money is high at
length 4 (−0.129 ± 0.024) and higher at lengths 8 and 16 (0.0822 ± 0.015, 0.214 ± 0.027), and the
rule's spending part is 0.0949 ± 0.0089, 0.164 ± 0.0070 and 0.222 ± 0.012, against 0.131 with
shoppers blind to price.

## 11. Verdict

**2: seepage with memory** (`verdict.number` 2, `verdict.name`), read on the ring of 32 with
shoppers blind to price, as the design fixes (design section 8). The trace recomputes it:
`transport.verdict(5.91, −3.71, False)` returns 2, from the three stored inputs.

- **The flow builds.** At length 8, D steady − D first is 0.100 ± 0.076 (D from 0.195 ± 0.078 to
  0.295 ± 0.022): 5.91 standard errors of the paired difference, beyond three
  (`verdict.flow_builds`). A sign.
- **The state matters.** The decay ratio, released − fresh, is −0.124 ± 0.15 (0.521 ± 0.10 against
  0.645 ± 0.078): −3.71 standard errors, beyond three (`verdict.state_matters`). A sign.
- **They point the same way**, as verdict 2 requires: a larger steady flow, and a faster decay
  after a hold.
- **No overshoot** (`verdict.overshoot`): the dips at lengths 4 and 8, fresh and released, are
  −1.67, −1.77, −1.63 and −1.50 standard errors (means −0.0318, −0.0385, −0.0316 and −0.0325 of the
  placed size), none beyond four.
- **Proportion** (`verdict.proportion`): the two sizes differ by −0.594 standard errors and the
  three pump strengths by 1.38, 1.10 and −1.75; none beyond three, so the flow is proportional to
  the push by the design's test and the verdict is not limited to the standard size.

The second sign is the weaker one: −3.71 standard errors against a mark of three, from 20 paired
seeds. It also compares two ages of the economy: the released pattern's three months are months 25
to 27, the fresh one's months 1 to 3, 24 months earlier (section 4). The age control of section 4,
added after the runs, separates them: a fresh pattern placed as late decays like an early one
(0.336 standard errors) and differs from the released one (4.37), so the second sign is the
hold's (**tested**). With hiring kept inside markets, released − fresh at s 0 is 0.0381 ± 0.14 at
length 8 (0.885 standard errors, paired; section 7) and −0.0846 ± 0.17 at length 4 (−1.60): within
the test at both lengths, so where D is spending alone the hold and the age together give no decay
that differs from a fresh pattern's. That control cannot show an effect of the age that works
through hiring across markets, since it has none, and with 10 seeds it would show even a gap of the
main row's strength at only −2.62 standard errors at length 8 and −2.85 at length 4 (computed as in
section 7). The verdict is the design's rule applied to the three stored inputs, and it stays 2.

## 12. What this means for the audit and the thesis

Offered to the project owner, and limited to sections 2 to 11. The audit's claim
(`docs/fluid-audit.md`, section 4.3) was that "the flow of money between two neighbouring markets
is proportional to the difference in money between them, plus a term proportional to the
difference in price, with coefficients that follow from the shopping and hiring rules": seepage,
the rung of its section 3.4 that needs "a rule that sends more where the gap is larger, with no
memory". For the base model with shoppers blind to price, these runs say that one coefficient is
not enough. The audit's coefficient is what regression on ordinary runs returns (0.200 ± 0.0056
here, section 9), and it agrees with the answer to a fresh difference (0.195 ± 0.078 in the first
held month at length 8); a difference in the second year of a hold is answered by 0.295 ± 0.022.
The extra is wages, and it builds with the jobs whose employer is on the richer side of a border
(29.8 ± 12 to 92.5 ± 8.2 net jobs per unit of money difference); a pattern released after a hold
decays faster than a fresh one, and a fresh pattern as old as the released one does not, so the
faster decay is the hold's (section 4). In the audit's terms the model holds a second stock that reacts
late, the ingredient of its rung 3, as the audit's addendum had already reported from the design's
pilot runs. The addendum left open whether that stock can carry a pattern past zero. At the default
hiring reach no dip passes the design's test (−1.50 to −1.77 standard errors on the four curves the
verdict reads, with six-month means of −0.0316 to −0.0385 of the placed size), and an overshoot
smaller than about 5% of the pattern's size would not be seen with 20 seeds, by the design's
estimate (design section 11): overshoot and waves, what rung 3 shows, were not found here. One dip,
in the control with hiring reach 1, passes the test in a search of all 26 curves, wider than the
threshold allows for; it is left open (section 7). With hiring kept inside markets spending follows
the shopping rule (K5: 0.134 ± 0.015 against 0.131 at length 8), as the audit's addendum said. With
hiring across markets the spending part is 0.8615 to 0.9923 of the rule's value at s 0 over months
13 to 24 (computed, as in section 2), and −3.09 standard errors from it in the row the verdict
reads. Whether and how the thesis is reworded is the owner's decision.

## 13. Limits and open questions

**From the design** (its section 11):

- **Base model only.** Every number in this document describes the base model: the rules of stage
  2a, with banks, capital, public finance and firm survival switched off (the design's non-goals
  and its section 11). Nothing here tests whether the memory found survives with any of them
  switched on. One size of market (200 agents), two rings and one grid.
- **The verdict is read with shoppers blind to price**, which is not the default. What is said at
  s 0.5 rests on the wage part and on the controls (section 10).
- **The pushes are large next to the noise**: a pattern of size 0.3 (0.15 for the small size), a
  pump of 400 to 1,200 coins a month (2% to 6% of a market's money, by the design). Proportion is
  checked at two sizes and three strengths, no further.
- **Money is moved in proportion to holdings**, so a push keeps the shape of each market's
  distribution of money. A push that gave every resident the same amount is another experiment.
- **A hold fixes each market's money at the start of the month**, not during it.
- **At length 16 the first month is too noisy to read with 10 seeds** (D first 0.210 ± 0.25). That
  length gives the steady value and the decay.
- **A small overshoot is not seen.** The design put the limit at about 0.05 of the pattern's size
  with 20 seeds. Here 20 of the 26 curves have a dip below zero, 0.0097 to 0.071 of the placed size
  deep, and one passes four standard errors, in a search wider than the four curves the threshold
  was set for (section 4).
- **Patterns shorter than 4 markets are not studied**; that is where the one-month price swing
  lives.
- **Whole coins and a single good.**

**What the runs added:**

- **A released pattern is read 24 months later in the run than a fresh one.** The fresh pattern is
  placed before month 1, month 61 of the run, and the released one last before month 25, month 85;
  their decay ratios are read at the ends of months 3 and 27. The age control, added after the 400
  runs (section 4), separates the two on the verdict's row only: at length 4, at s 0.5 and on the
  grid the age is not separated from the hold.
- **K1 fails in one setting and K9 at length 4** (section 2); neither changes a measure. The test
  of K9 is this report's reading of an approximate answer for which the design set none; both
  tests it combines are shown beside it, and so is how far the two failing ratios lie below the
  design's range in their own standard errors, which is within three.
- **`decay_d` at length 4 rests on 17 of 20 and 9 of 10 seeds** and leans slow, because the seeds
  left out are the fastest decays (section 4). Three months take most of the pattern away at that
  length: the released ratio is 0.0896 ± 0.093 at s 0 (0.268 ± 0.12 at s 0.5).
- **The standard error of a dip is as stored.** The file keeps the monthly mean and sd over seeds,
  not each seed's curve, so the trace checks each dip's and rebound's months and mean, not its
  standard error.
- **Build-up months are read a month at a time** from the means over seeds; the one-month lead of
  the jobs over the wages (section 6) is at that resolution.
- **Open: coins per net job is above the mean wage of a job between markets** (38.6 ± 2.4 against
  34.3 ± 0.20 coins a month at length 8, s 0; section 6). Whether jobs that pay more, or a
  difference between the wages paid in the two directions, raises it is not measured.
- **Open: the dip of the `reach` 1 control.** One fresh curve of the 26 searched passes four
  standard errors (−5.19), against a threshold set for the verdict's four curves, and with the
  smallest spread across seeds of any dip (section 7). One control of 10 seeds; whether it is an
  overshoot is not settled.
- **Open: the pump's spending part** is above the rule's value in mean in every pump row at s 0,
  and at s 0.5 the two stronger pumps do not agree with the hold at length 16 (section 8).
- **Open: the number of employers and the price along the pattern** change with the length
  (section 6); not explained.
- **The grid has no `reach` 0 run**, so K5 is not checked on the grid, and **K3 at s 0** is
  checked only by its largest gap, which has no rule's value.

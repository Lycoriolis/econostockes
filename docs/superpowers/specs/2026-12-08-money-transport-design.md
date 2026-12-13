# Stage 4b design: how money moves between markets

Date: 2026-12-08. Status: approved in conversation. Parent documents: `docs/fluid-audit.md` (sections 3.4,
4.3, 7, 8 and its addendum), `docs/foundation.md` (sections 5, 6.3), `docs/roadmap.md` (stage
4, Gate B).

Tags: **[decided]** you said it. **[proposal]** my call. **[diagnostic]** from three sets of
throwaway runs made for this design (section 2).

## 1. Intent

**[decided]** You chose "transport laws first": measure how money moves between markets in the
model as it stands, before any new economics is added.

The audit claimed, from algebra and a pilot, that money in this model seeps: the flow between
two neighbouring markets is proportional to the difference in money between them, with one
coefficient D of about 0.21 (markets squared a month), plus a push from price differences. It
also said to stop and rethink if money turned out not to spread as plain diffusion.

**[proposal]** This stage tests the claim by intervening. It moves money, holds a difference
in place, and measures what the economy sends back. The diagnostics already disagree with the
audit on one point, so the stage is narrower than the audit's block 1 and asks one question:

> Is one coefficient enough, or does the flow between two markets depend on how long the
> difference between them has lasted?

With no memory, one coefficient is enough. A flow that builds up over months means the model
holds a second stock that reacts late. The audit said that this is what a faster kind of fluid
needs, and that this model has none beyond the one-month price swing (audit 3.4).

## 2. What the diagnostics showed

**[diagnostic]** Ring of 16 markets, 200 agents each, base model, 3 or 6 seeds. Money was
moved between months by scaling what the residents of a market hold. Total money never
changed. "a ± b" is the mean and the sample standard deviation over seeds, and a standard
error is named as one. This is enough to design on and not enough to publish. The scripts are
not in the repository (`results/` is ignored). Copies are kept with the hand-over notes.

A pattern here is a wave of money along the ring, high and low by turns. To hold it is to put
it back before every month (section 6).

1. **The method returns the rule's number where the rules give one.** With hiring kept inside
   markets (`reach` 0) and shoppers blind to price, spending is the only flow and the rules
   give D = 0.131 (section 5). A pattern held in place for two years returned 0.132 ± 0.011
   at 4 markets long and 0.142 ± 0.053 at 8 (6 seeds). The wage flow between markets was zero
   in every month.
2. **A steady pump gives nearly twice the audit's coefficient.** 800 coins a month (4% of a
   market's money) were taken from one market and given to the opposite one. After 10 years
   money fell from the fed market to the drained one by 5.3% a market with shoppers blind to
   price and by 4.0% at a price sensitivity of 0.5. Each edge carried half the pump, as it
   must (398 ± 10 and 407 ± 5 coins against 400). Current over slope gives D = 0.375 ± 0.022
   and 0.509 ± 0.060 (3 seeds). The audit's value was 0.21.
3. **The extra is wages, through jobs.** Under the pump with shoppers blind to price, spending
   carried 0.164 ± 0.027 (the rule: 0.131), wages 0.211 ± 0.006, people who move 0.000.
   Employers on the richer side of an edge employed 6.2 ± 0.5 more workers from across it than
   the other way round, out of 31 such jobs each way. That number times the mean wage of such
   a job (34.5 coins a month) is 215 coins, which is the wage current (224 ± 18).
4. **The wage flow takes months to build.** A pattern 8 markets long was held for two years,
   shoppers blind to price (6 seeds). The wage part of D was 0.038 ± 0.030 in the first month,
   then 0.085, 0.116, 0.142, and 0.176 ± 0.009 over the second year. The spending part over
   the second year was 0.132 ± 0.026, the rule's number. In all, D rose from 0.117 ± 0.135 to
   0.308 ± 0.025. The job imbalance rose in step (27, 51, 70, 77 net jobs for each unit of
   money difference, then 90). Each net job went with 39.5 ± 2.2 coins of net wages a month,
   against the 34.5 that a job across markets pays on average.
5. **A pattern that has been held decays faster than a fresh one.** Of a pattern 8 markets
   long, the share left three months after it was last put in place was 0.755 ± 0.108 when
   fresh and 0.542 ± 0.112 after a two-year hold (0.627 ± 0.055 and 0.501 ± 0.066 at a
   sensitivity of 0.5). Same money on the same markets: the rest of the economy differs.
6. **The steady coefficient grows with distance.** With shoppers blind to price: 0.227 ± 0.016
   at 4 markets long, 0.308 ± 0.025 at 8, 0.375 ± 0.022 under the pump (8 edges from source to
   drain). The spending part stays near the rule's 0.131 (0.121, 0.132, 0.164). The wage part
   grows: 0.106, 0.176, 0.211.
7. **When shoppers chase price, the total hides the build-up.** At a sensitivity of 0.5 and 4
   markets long, D went from 0.213 ± 0.061 to 0.188 ± 0.021 while its wage part doubled (0.056
   to 0.112). Its spending part halved (0.157 to 0.076): prices settled about 14% below
   average in the richest markets, and shoppers followed them. The shopping rule, fed those
   prices, gives 0.07 to 0.09. My reading of the prices: firms there employ the neighbours'
   workers and so have more to sell.
8. **An overshoot is possible and not settled.** A fresh pattern 4 markets long went past
   zero: its mean over months 5 to 10 was −0.162 of its starting size, standard error 0.030.
   After a hold it did not. But the runs of item 1, which cannot overshoot, showed six-month
   means as low as −0.068 with a standard error of 0.025. With 6 seeds that is what chance
   gives when the deepest of many windows is picked.
9. **Regression on ordinary runs misses all of this.** An equation for the job imbalance
   fitted on ordinary runs predicts 3.8 net jobs under the pump (measured 6.2) and a wage D of
   0.05 (measured 0.21). A point bump of money was lost in the noise after four months and is
   dropped.

Reading **[proposal]**: the flow has a fast part and a slow part. Spending answers at once and
follows the shopping rule. Hiring favours rich employers, so the jobs that cross a border pile
up on the richer side over a few months, and each one sends a wage across every month it
lasts. Whether that account holds on larger maps, how the slow part depends on distance, and
whether it can carry a pattern past zero are what this stage settles.

## 3. Goals, non-goals, anti-goals

**Goals**

1. A way to move money between markets without creating any: once, every month, or so as to
   hold a pattern in place.
2. The flow that answers a money difference held in place, month by month, split into
   spending, wages and money carried by people who move: its first-month value, its steady
   value, and the time the wage part takes to build.
3. Those values at pattern lengths 4, 8 and 16 on a ring and at one length on a grid, and the
   long-distance value from a steady pump: a table of D by distance.
4. Whether a pattern decays the same way when fresh and after being held. With no memory it
   must.
5. Whether any pattern overshoots.
6. Whether the flow is proportional to the push.
7. Whether the job imbalance accounts for the wage part.
8. A control: with hiring across markets switched off, the memory must vanish and the rule's
   number come back. With it turned up, the memory should grow.
9. The audit's month-to-month law on five seeds, to set what regression sees beside what
   intervention finds.
10. A verdict, exactly one of the four in section 8.

**Non-goals**

- The price swing across graphs, a standing difference in productivity with the returns
  question of Gate B, and noise against size. They were items 3 to 5 of the audit's block 1
  and do not depend on this stage's answer. They become a second, smaller stage (section 10).
- A fitted equation of motion. The report may propose one, labelled as an explanation.
- Stocks of goods, delivery delays, markets that differ (audit, block 2). Real data.
- Any stage 3 switch. Banks, capital, public finance and firm survival stay off.
- Any new rule. Spending, hiring, firing, wages and migration are untouched.
- Rewording the thesis. That follows the report.

**Anti-goals**

- Reading a law off ordinary runs by regression and calling it the law (section 2, item 9).
- Reading the memory off the total flow when shoppers chase price (item 7).
- Reporting as a finding what conservation forces, such as the current under a steady pump.
- Redefining "memory" or "overshoot" after the runs. Sections 6 and 8 fix them.
- Claiming an overshoot from the deepest of many windows without allowing for the picking.

## 4. Approach

**[proposal]** Four layers, as in stage 5:

1. **Two additions around the model, none to its rules**: a grid graph that wraps round, and a
   helper that moves money between markets. With neither used, every earlier result is
   bit-identical.
2. **Pure measures**, tested on hand-made series with known answers.
3. **One experiment script** with four experiments, run in parallel across seeds.
4. **A report** with the verdict.

Ways of measuring that were weighed:

- *Watch ordinary runs and regress flows on money differences* (the audit's pilot). Cheap, and
  it sees the first-month coefficient only. Kept as experiment A, for comparison.
- *A point bump.* The intuitive picture, but too noisy to measure.
- *Push with the demand dial of stage 5.* The dial changes the shopping rule's own weights. It
  tests the rule, not how the economy answers a difference in money.
- *Inject new money.* That is stage 3's subject and breaks conservation.
- **Chosen: move money that exists.** Put a pattern in place once, hold a pattern in place,
  and pump between two markets. The three have to agree with each other.

## 5. Known answers

Numbers and identities the rules give before any run. Each is checked, and a failure is
reported as a failure. σ is the share of all money spent in a month (K1), d the number of
neighbours of every market, s the `price_sensitivity`, and w = (1 / last price)^s the weight a
shopper gives a market.

| | Quantity | From the rules | Kind |
|---|---|---|---|
| K1 | Share of all money spent in a month | 1 − (1 − 1/(2N))^N, 0.3935 for large N | exact on average |
| K2 | Share of spending that leaves the home market, s = 0 | d / (d + 1): 2/3 on a ring, 4/5 on the grid | exact on average |
| K3 | Of the spending that leaves market i, the share going to neighbour j | w_j over the sum of w over i's neighbours | exact on average |
| K4 | Wages and jobs across markets with `reach` 0 | none | exact |
| K5 | D under a hold with `reach` 0 and s = 0, every month | σ / (d + 1): 0.131 on a ring, 0.079 on the grid | exact on average |
| K6 | D in the first month of a hold with `reach` 0, any s | the same | exact on average |
| K7 | Net flow through each edge under a steady pump on a ring | half the pump | exact on average, once steady |
| K8 | Change in a pattern's size over any month | what the month's flows carried along it (section 6) | identity, every run |
| K9 | Spending part of D in any month of a hold | the shopping rule applied to the month's starting money and to the prices shoppers saw, σ M_i w_j / Z_i, with Z_i the sum of w over market i and its neighbours | approximate |

K4 holds because only the unemployed move house, so a job spans two markets only if the
hiring reached across. K6 holds because the prices shoppers look at in that month were set
before the hold. The rule's value in K9 should sit a few percent above the measured one,
because wages move money during the month before it is spent. In the diagnostics the measured
value was between 1% above it and 13% below it.

## 6. Measures, fixed in advance

**Quantities.** m̄ is the mean money of a market. x_i is market i's money over m̄, minus 1.
Flows are counted per edge and month in units of m̄. A flow per unit of money difference is
then a diffusion coefficient D, in markets squared a month.

**A pattern** is a cosine across the markets: on a ring of K markets c_i = cos(2π i / L), for
a length L that divides K. On the grid it runs along one axis. The **size** of any quantity
along the pattern is its least-squares coefficient on c, after its mean over markets is taken
off. λ = 2 − 2 cos(2π / L) is the factor by which a diffusion with D = 1 would shrink the
pattern in a month.

**Placing** a pattern, before a month starts, sets every market's money to m̄ × (1 + a × c_i)
in whole coins (largest remainders, so that the total is unchanged), with a = 0.3. A **fresh**
pattern is placed once, before month 1. A **held** pattern is placed before each of months 1
to 25. Months 1 to 24 are the held months. The 25th placing is the last, and what follows it
is the release. Both kinds of run are followed for 48 months from the last placing.

**D in a month that starts with the pattern in place** is the share of it the economy removed
that month, over λ: (size of x at the start − size at the end) / (a × λ), with a the size at
the start.

**Its parts.** For each kind of flow (spending, wages, money carried by movers), with F_ij the
net flow of that kind from i to j over the month:

    D of that kind = Σ over edges of (c_i − c_j) F_ij / (m̄ × a × λ × Σ c_i²)

By K8 the three add up to D.

**Under a hold.** D_first is D in held month 1. D_steady is the mean of D over held months 13
to 24. The same for each part. The **build-up month** of the wage part is the first held
month in which its seed mean reaches half its steady value.

**The job imbalance.** n_ij is the number of workers living at j whose firm's head lives at i,
minus the reverse, at month end. Its size per unit of money difference is
Σ (c_i − c_j) n_ij / (a × Σ (c_i − c_j)²), over edges. **Coins per net job** is the wage part
of D times m̄, over that. The build-up month of the job imbalance is defined as for the wage
part.

**Other stocks under a hold**, as sizes over held months 13 to 24: the number of employers
and the number of residents, each over its mean across markets; the unemployed share; the
share of a market's money held by employers; the log of the price.

**After the last placing.** The size of x at each month end, over a. The **decay ratio** is
that after 3 months. The **dip** is the most negative six-month running mean of it, in units
of its standard error. The **rebound** is the most positive one after the dip.

**The pump.** On a ring, T coins a month go from one market to the opposite one. Over the kept
months: the mean of x along each arc, its slope per edge fitted on the markets strictly
between the two, how straight it is (R² of the line), the net flow per edge by kind, and
D_pump = (T / 2) / (m̄ × slope), in all and by kind.

**Ordinary runs.** K1 to K3. The audit's law: the net flow on an edge against the money
difference a month earlier, for spending, for wages and for all flows, and against the price
differences for spending. The number of jobs that cross an edge each way and the mean wage
they pay.

**Seeds and comparing.** D_first, D_steady, their parts, the decay ratio and D_pump are
computed for each seed and reported as mean ± sample standard deviation. Build-up months, the
dip and the rebound are read from the mean over seeds, and the standard error of a six-month
mean is taken across the seeds' own six-month means. Two means **differ** when the gap is more
than three standard errors of the gap: of the paired difference when both come from the same
runs, as D_first and D_steady do, and of two independent means otherwise. Otherwise they
**agree**. A dip counts as an **overshoot** beyond four standard errors.
**[proposal]** Four, because the dip is the deepest of some forty overlapping windows on each
of four curves.

## 7. Experiments

Base model throughout, 200 agents a market, defaults except where said. Every run discards 5
years before anything is measured or moved.

**A. Ordinary runs.** No intervention, 30 years of which the first 5 are discarded. A ring of
16 at price sensitivity 0, 0.25, 0.5 and 0.75. A ring of 32 and a grid of 6 × 6 at 0 and 0.5.
5 seeds. 40 runs.

**B. Patterns, fresh and held.** Ring of 32.

| Length, markets | Price sensitivity | Seeds | Fresh | Held, then released |
|---|---|---|---|---|
| 4 | 0 | 20 | yes | yes |
| 4 | 0.5 | 10 | yes | yes |
| 8 | 0 and 0.5 | 20 each | yes | yes |
| 16 | 0 and 0.5 | 10 each | yes | yes |
| 8, placed at size 0.15 | 0 and 0.5 | 10 each | no | yes |

On the grid of 6 × 6: length 6 along one axis, sensitivity 0 and 0.5, 10 seeds each, fresh and
held. 240 runs.

**C. Pump.** One market to the opposite one, every month from year 6 on. Ring of 16: 400, 800
and 1,200 coins a month (2%, 4% and 6% of a market's money), sensitivity 0 and 0.5, 5 seeds,
30 years of which the first 10 are discarded. Ring of 32: 400 coins a month, sensitivity 0 and
0.5, 5 seeds, 40 years of which the first 20 are discarded. 40 runs.

**D. Hiring across markets switched off, and turned up.** As B, 10 seeds, fresh and held.
`reach` 0 at length 4 and sensitivity 0, at length 8 and sensitivity 0, and at length 8 and
sensitivity 0.5. `reach` 1 (an employer next door weighs as much as one at home) at length 8
and sensitivity 0. 80 runs.

**Cost.** 400 runs, about 7 hours of processor time by the measured 67 microseconds an agent a
month: about an hour and a half on this laptop with nothing else running. B is half of it.
Each experiment can be run on its own.

## 8. The verdict

The verdict is read with shoppers blind to price (sensitivity 0), on the ring of 32. There
the price cannot act on spending, so nothing but the question is tested. At 0.5 prices
register a month late, which would pass for memory, and can hide it (section 2, item 7).

First, **proportion**. If D_steady differs between the two placed sizes, or D_pump between the
three pump strengths, the report says the flow is not proportional to the push, and the
verdict stands for the standard size only.

Two signs of memory, both at length 8:

- **the flow builds**: D_steady differs from D_first;
- **the state matters**: the decay ratio after a hold differs from the fresh one.

And an **overshoot** (section 6) at length 4 or 8, fresh or released.

Exactly one of:

1. **Plain seepage.** Neither sign. One coefficient describes the model at a given distance.
   This is the audit's claim.
2. **Seepage with memory.** Both signs, pointing the same way (a larger steady flow with a
   faster decay after a hold, or the reverse), and no overshoot.
3. **Seepage with memory and overshoot.** Both signs and an overshoot. The report gives the
   depth of the dip, and whether the rebound is itself beyond four standard errors, which
   would be a damped swing.
4. **Undecided.** One sign without the other, or an overshoot without both signs.

Reported with the verdict and not part of it:

- **At the default sensitivity, 0.5.** Whether the wage part of D differs between the first
  held month and the second year, at length 8. Wages do not look at prices, so this is the
  form of the first sign that survives there. The decay ratios beside those of the control.
- **The controls.** Whether `reach` 0 returns "plain seepage" and K5's number, and what
  `reach` 1 does to D_steady and to the build-up.
- **The carrier.** Whether coins per net job over held months 13 to 24 agrees with the mean
  wage of a job that crosses markets in ordinary runs, and whether the wage part and the job
  imbalance share a build-up month.
- **D by distance.** D_first and D_steady with their parts at lengths 4, 8 and 16, D_pump on
  the two rings, and whether D_pump on the ring of 16 agrees with D_steady at length 16.
- **What regression sees.** The coefficients of experiment A beside D_first and D_steady.
- **The grid.** The same measures at its one length, with K2 and K5.

## 9. What gets built

For the builder. Names are proposals. The tests are not.

- `src/econostockes/graph.py`: a new kind, a square grid whose edges wrap round, so that every
  market has four distinct neighbours. The number of markets must be a square of side 3 or
  more, and anything else raises. Tests: four distinct neighbours each, a symmetric neighbour
  relation, 2K edges.
- `src/econostockes/shocks.py`: `shift_money(economy, coins_by_node)`. Whole coins, one number
  per market, summing to zero. It moves only money held by people. A market that loses takes
  from its residents in proportion to what each holds, and one that gains gives in proportion
  (equal shares if its residents hold nothing), by largest remainders with ties to the lowest
  index. It draws no random number and leaves total money unchanged. It raises if the numbers
  do not sum to zero, if a market would lose more than it holds, if a market without residents
  is given coins, or if the economy keeps bank books. A run in which every shift is zero is
  bit-identical to a plain run. With it, a function that gives the whole-coin targets of a
  pattern.
- A new module of pure measures, `src/econostockes/transport.py`: sizes along a pattern, the
  measures of section 6, the rule values of section 5. Each is tested on series built by
  hand: a made-up diffusion gives back its D from a hold and from a decay; a made-up system
  with a slow second stock gives back D_first, D_steady and its build-up month; a straight
  profile gives back its slope; made-up flows satisfy K8 to rounding.
- `experiments/transport.py`: the four experiments, with `--quick`, `--only`, `--out`, `--seed`
  and `--workers` as in `experiments/regimes.py`. It writes `results/transport.json`, a timing
  file and the figures. Workers keep monthly series per market and per edge only, never data
  per agent. Tests: the structure of a quick run, the same results with one worker and with
  several, and K4 and K8 holding in the quick run.
- `docs/results/15-transport.md` with its figures, and the roadmap and README rows.

The job imbalance comes from the monthly record as it is: a worker's `agent_firm` is the head
of its firm, and `agent_home` gives where each lives. No field is added to the record.

Left to the builder: the layout of the JSON, the figures, how seeds are keyed (following the
note in `experiments/regimes.py`), and whether a held run and its fresh twin share their first
5 years.

## 10. What follows

- **A second stage** for the rest of the audit's block 1: the price swing by pattern across
  graphs and its boundary near a sensitivity of 1; a standing difference in productivity
  between markets, which needs a small dial in the production rule, with the returns question
  of Gate B; and noise against size. On that last one the audit named the size of firms. The
  sharper candidate is the small number of rich spenders in a market, which can be measured
  directly.
- **The audit's block 2**, designed after this stage's gate. If the verdict is 2 or 3, block 2
  starts from a model that already has one late-reacting stock, and its first question becomes
  what it takes to make that stock matter more.

## 11. Known limits

- Base model only, one size of market, two rings and one grid.
- The verdict is read with shoppers blind to price, which is not the default. What is said at
  0.5 rests on the wage part and on the controls.
- The pushes are large next to the noise (30% of a market's money, a pump of 2% to 6% a
  month). Proportion is checked at two sizes and three strengths, no further.
- Money is moved in proportion to holdings, so a push keeps the shape of a market's money
  distribution. A push that gave every resident the same amount is another experiment.
- A hold fixes each market's money at the start of the month, not during it.
- At length 16 the first month is too noisy to read with 10 seeds. That length gives the
  steady value and the decay.
- An overshoot smaller than about 5% of the pattern's size will not be seen with 20 seeds.
- Patterns shorter than 4 markets are not studied. That is where the one-month price swing
  lives.
- Whole coins and a single good remain.

## 12. Yours to decide

1. **The split.** Block 1 becomes two stages, and this is the first. My reason: the
   diagnostics turned up a question that deserves a clean answer before anything is stacked
   on it.
2. **Where the verdict is read.** With shoppers blind to price, and the default sensitivity
   reported beside it (section 8).
3. **The name.** "Stage 4b", since it continues stage 4 and needs only the stage 2a model.
4. **The cost.** About an hour and a half of the laptop, run alone.

# Stage 4c design: the price swing, returns, and noise against size

Date: 2026-12-10. Status: draft for the owner, amended after an outside review on 2026-12-11. Parent documents: `docs/fluid-audit.md` (sections
3.5, 4.1, 8 block 1 items 3 to 5, appendix A.4), `docs/results/15-transport.md` (sections 12 and
13), `docs/superpowers/specs/2026-12-08-money-transport-design.md` (section 10), `docs/roadmap.md`
(Gate B).

Tags: **[decided]** you said it. **[proposal]** my call, open to correction. **[derived]** follows
from the rules by algebra. No throwaway runs were made for this design.

## 1. Intent

**[decided]** You chose to finish block 1 of the audit before the write-up, and a smooth wave of
productivity for the returns test.

Stage 4b settled how money moves between markets (seepage with memory). Three items of the
audit's block 1 were left for a second stage, and this is it:

1. **The price swing.** The audit derived that a pattern of prices is multiplied each month by
   −s (1 − μ), μ set by the graph and the pattern, and that the swing stops dying out when
   s (1 − μ) reaches 1. It was measured on one ring only. This stage measures it on every graph
   the project uses and finds the threshold on each.
2. **Returns.** The thesis says money runs downhill along a potential set by returns. Gate B
   left open whether returns drive flow, because they were never measured as a driver. This
   stage gives the markets different productivity, holds that difference in place, and asks
   whether money follows it, and whether the difference in returns it creates closes.
3. **Noise against size.** Price noise falls with the number of agents more slowly than small
   numbers alone would give (slope −0.345 against −0.5, audit 4.1). Two candidates were named:
   a few large firms (the audit), or a few rich spenders (the 4b design). This stage measures
   both and splits the noise between them.

The three questions share the base model and the stage 4b code, and none depends on another's
answer. They go in one experiment script and one results document, `16`.

## 2. What the rules already say about returns

**[derived]** In the base model a market's revenue is what is spent there, whatever the number
of goods (price = spending / goods, `market.clear_market`). Hiring uses the `cash` rule, which
looks at the employer's money and not at output. A more productive market sells more goods for
the same spending, so its price is lower. Productivity reaches money only through rules that
read that price, and the base model has two:

- **Shoppers** choose a market with weight (1 / last price)^s. With s above 0 a cheaper market
  draws more spending from next door. To first order the productivity wave acts on spending as
  a price pattern of size −δ would (audit A.4, A.7).
- **Movers.** An unemployed agent may move, with probability `mobility` (0.05) at an
  activation, to a neighbour with a higher employed share over last price
  (`Economy.attractiveness`, a real wage), and carries its money. A cheaper market draws movers.

With s 0 and `mobility` 0 neither route is open, and **a difference in productivity moves no
money on average.** It is not exact seed by seed: owners at a market are paid in proportion to
their goods, and the dial changes how whole units fall between firms, so the split of a
market's revenue between its owners changes and the runs drift apart. A market's revenue still
equals its spending exactly.

In a closed economy money cannot run toward the productive markets forever. What a returns
gradient can make is a **standing pattern of money**: more money where productivity is higher,
held there by the backflow of spending and wages that any money difference sets off (stage 4b).
So the returns question becomes: does money pile up where productivity is higher, in proportion
to the difference, and does the gap in coin returns between markets then close or stay?

## 3. Goals, non-goals, anti-goals

**Goals**

1. A per-market productivity dial, off by default, that leaves every earlier run bit-identical.
2. The swing multiplier for each pattern of prices on eight graphs at three sensitivities,
   against −s (1 − μ).
3. The threshold sensitivity on four graphs, against 1 / (1 − μ_min).
4. Under a productivity wave: the standing pattern of money, residents, jobs, prices and coin
   returns, at three lengths and four sensitivities, with each route closed in turn.
5. Whether that pattern of money is proportional to the size of the wave.
6. How the pattern builds after the wave is switched on, and whether the month's net flow
   follows the gap in returns.
7. Price noise split into its spending part and its goods part, at five sizes, beside the
   concentration of spenders and of firms in each market.
8. Three verdicts, fixed in section 7.

**Non-goals**

- Any new economic rule. The dial changes how many goods a producer makes, nothing else.
- Firms that choose where to locate, owners who move capital, or prices set by firms. Those
  would be new rules that give returns another route to money; this stage tests the routes the
  model has.
- Any stage 3 switch. Banks, capital, public finance and firm survival stay off.
- Inventories, delays, supply chains (block 2). Real data (approach C).
- Rewording the thesis. That follows the report and is yours.

**Anti-goals**

- Calling the closed control (s 0, `mobility` 0) a finding. It is a check, as section 2 says.
- Calling money "following returns" without naming the route. The report says how much is
  shoppers and how much movers, from the controls that close each.
- Reading the noise split from one size, or choosing the candidate after seeing which fits.
  The readouts are fixed in section 6.
- Moving the threshold readout after the runs.

## 4. Approaches

**For the returns test [decided]:** a smooth wave of productivity round a ring of 32,
A_i = 1 + δ cos(2π i / L). It plugs into stage 4b's pattern measures (`transport.cosine_pattern`,
`transport.pattern_size`), each length is one clean pattern with its own answer, and longer
lengths are what a fluid description is about. Weighed and not chosen: a step (half the ring
more productive), which mixes every length and so gives no clean coefficient; and one
productive market, which mostly measures its neighbours.

**For the price swing [proposal]:** compute μ for each pattern from the graph and the measured
mean money and prices of each run (section 6), and read the multiplier as the pilot did, by
regressing this month's revenue pattern on last month's money and price patterns. Weighed:
the lag-1 autocorrelation of prices, which mixes the swing with the noise it passes on.

**For noise against size [proposal]:** split each market's monthly change in log price into
log spending minus log goods. The split says which side carries the noise without any model of
it. Then compare the fall with size of each side with the fall of the matching concentration
(the Herfindahl index of spenders and of firms), as the granular argument predicts
(Gabaix 2011: the noise of a sum of shares goes as the square root of their Herfindahl index).
Weighed: switching firm size off, which no rule of the base model allows without changing what
it is.

## 5. Known answers

Each is checked, and a failure is reported as a failure.

| | Quantity | From the rules | Kind |
|---|---|---|---|
| S1 | Swing multiplier of a price pattern with s (1 − μ) ≤ 0.75 | −s (1 − μ) | first order |
| S2 | Threshold sensitivity | 1 / (1 − μ_min): about 1.006 on the ring of 16, 1.00 on the complete graph of 10, about 1.06 on the star of 10 | first order |
| S3 | Ordering of thresholds | the star's above the ring's and the complete graph's | first order |
| R1 | At s 0 and `mobility` 0: money, residents and employers patterns | 0 | exact on average |
| R2 | Any setting: a market's revenue | its spending | exact, every month |
| R3 | At s 0 and `mobility` 0: goods pattern | δ (relative) | exact on average |
| R4 | At s 0 and `mobility` 0: log price pattern | −δ to first order (spending unchanged, goods up by A) | first order |
| R5 | Units made per producer-activation at market i | A_i | exact in a unit test; in runs, below A_i by the fractional output dropped when a firm ends |

S1 and S2 come from audit A.4; the numbers in S2 are the audit's, for equal spending, and the
report recomputes them from each run's measured spending. R1 holds because with both routes
closed nothing that decides where a coin goes reads goods or prices (section 2). A market with
no goods in some month refunds its spenders, which reads goods; the report counts such months.
R5 is exact only without endings: an ending firm drops its fractional output (`firm_carry` is
set to 0, `Economy` near the end-of-firm code), so in a run units made fall short of A_i times
activations by what was dropped. The unit test checks R5 with no endings; the runs report the
ratio and the units dropped.

## 6. Experiments and measures, fixed in advance

Every run: the base model, `Economy(EconomyConfig(...), graph, rng)` with the defaults except
the number of agents, s and the dial; 200 agents a market unless said; the first 60 months
discarded (as stage 4b). Seeds keyed as in `experiments/transport.py`. Five seeds unless said.

### 6.1 The swing (experiment S)

Graphs: rings of 16 and 32, the 6 × 6 grid, three random graphs of 10 markets (density 0.3, the
graphs of audit 4.1), the star of 10 and the complete graph of 10. Sensitivities 0.25, 0.5 and
0.75. 20 years kept. 10 seeds, so that the agreement test has some power: 8 × 3 × 10 = 240
runs.

**The patterns are fixed once per graph and sensitivity, not per seed [proposal, amended
after review].** From the kept months of all its seeds: S_i, the mean money of market i, and
p̄_j its mean price, each averaged over seeds. P_ij, the share of i's shoppers who go to j at
those prices, ∝ p̄_j^(−s) over i and its neighbours. Q_ji = S_i P_ij / R_j with
R_j = Σ_i S_i P_ij. The eigenvalues μ_k of QP, real and in [0, 1] (A.4), and its left
eigenvectors as the patterns. Patterns whose μ differ by less than 0.01 in this one
decomposition form one class (the paired patterns of rings and grids, the 9 equal ones of the
complete graph). Every seed is then projected on the same patterns and classes, so the classes
are the same in every seed. Computing them per seed, from noisy means, could merge two close
eigenvalues in one seed and split them in another (on the ring of 32 two are 0.0047 apart),
and the classes would not match across seeds. The pattern with μ above 0.99 (the same
everywhere) is left out.

Each month's log price, log revenue and money deviations (from their means over the kept
months) are projected on each pattern; for each class, the revenue coordinates are regressed on
last month's price and money coordinates, stacked over the class's patterns, per seed; the
multiplier is the price coefficient. Reported: measured against −s (1 − μ), class by class. **S1's test**:
a class passes if its mean over seeds is within three standard errors of −s (1 − μ), μ the mean
over seeds; the 90% of section 7 counts every class with s (1 − μ) ≤ 0.75, pooled over all
graphs and sensitivities. Beside it, the mean and sd over classes of measured minus rule, so a
pass on wide errors can be seen as such.

### 6.2 The threshold (experiment T)

Graphs: the ring of 16, one random graph of 10 (the first of 6.1), the star of 10, the complete
graph of 10. Sensitivities 0.85 to 1.20 in steps of 0.025 (15 values). 10 years kept. 4 × 15 ×
5 = 300 runs.

Readouts per run: (a) the share of kept months in which some market has goods but no spending
(a market with no price); (b) the lag-1 autocorrelation of the log-price coordinate of the class
with the smallest μ (patterns fixed as in 6.1, from the runs at 0.85); (c) price sd over mean.

**Which readout defines the onset is chosen by a pilot [amended after review].** Readout (a)
depends on how many shoppers a market has: a leaf of the star, with one neighbour, can see a
month with no spending well before its threshold, and a market of the complete graph, open to
every shopper, may swing past its threshold without ever seeing one. Either could make S2 or
S3 fail because of the readout, not the swing. So before the main runs, one pilot seed (seed
index 99, outside the main set) is run at every s on the four graphs, and the readout is chosen
by one rule: (a) if it crosses 1% of months inside the grid on all four graphs; otherwise (b)
crossing −0.9, if it does so on all four; otherwise (c) crossing twice its value at 0.85. The
choice and the pilot's three readouts are written into this design and committed before the
main runs; the pilot's runs are not used after that. **The onset** of a graph is the smallest
s at which the chosen readout crosses its mark in at least three of five seeds, whatever
happens above it. The other two readouts are reported beside it. For (b) the prediction is
read at the mark: a multiplier of −0.9 is reached at 0.9 / (1 − μ_min), so S2 compares the
onset with that, not with 1 / (1 − μ_min). S2
passes if the onset is within 0.05 of 1 / (1 − μ_min), μ_min computed as in 6.1 from the runs
at 0.85; S3 passes if the star's onset is above the ring's and the complete graph's. An onset
already at 0.85 is reported as "0.85 or below", one not reached by 1.20 as "above 1.20"; S2 is
then judged on that bound (it fails if the bound excludes the prediction's ±0.05), and S3 is
judged if the bounds still order the graphs and is "not decided" otherwise.

**The pilot's choice (2026-12-11): readout (a), months with no price.** Pilot: seed index 99,
one seed at each of the 15 sensitivities on the four graphs (`results/pilot_4c`, 315 s). The
s at which each readout first crosses its mark (one seed, so the onset rule needs one):

| graph | 1/(1−μ_min) | (a) no price ≥ 1% | (b) autocorrelation ≤ −0.9 | (c) sd/mean ≥ 2× its 0.85 value |
|---|---|---|---|---|
| ring 16 | 1.006 | 0.900 | 0.875 | 1.150 (mark 1.40) |
| random 10 (graph 0) | 1.000 | 0.925 | 0.85 or below (−0.96 at 0.85) | above 1.20 (mark 1.57) |
| star 10 | 1.215 | 0.975 | 0.950 | above 1.20 (mark 1.67) |
| complete 10 | 1.000 | 0.85 or below (74% of months at 0.85) | above 1.20 (−0.33 at 0.85; was −0.32, see the note) | above 1.20 (mark 3.92) |

"Crosses inside the grid" is read as crossing at some s of the grid, 0.85 included, because
this section reports "0.85 or below" as an onset. On that reading (a) crosses on all four graphs
and is chosen. The other reading, that an onset already at 0.85 does not count, was the script's
first draft; under it no readout crosses on all four and the rule falls to (c), which never
crosses on three of the four. This reading was settled after the pilot was seen, so both are
recorded here. Every threshold run stores all three readouts and their onsets, so the report can
show the others beside (a). The pilot already shows the complete graph swinging hard at 0.85:
it has a market with no spending in 74% of months, well below its predicted 1.00.

*Note (2026-12-12).* The complete graph's (b) cell was −0.32 at 0.85 when the pilot was read. It
was computed on patterns from a general eigensolver, which for the complete graph's repeated
eigenvalue returned only 6 or 7 independent patterns of the 9. Recomputed on a full basis (commit
7494678, rerun in `results/rerun_4c`) it is −0.33 at 0.85, still above 1.20. No crossing changes,
and readout (a), which does not use the patterns, is chosen as before (doc 16, erratum).

### 6.3 Returns (experiment R)

Ring of 32. In each run the dial A_i = 1 + δ cos(2π i / L) is switched on in the same
economy before month 61, after the 60 discarded months of the symmetric economy (all markets
alike, as in every stage 4b run), and stays on for 300 months; the last 240 are the steady
window. Experiments S, T and N discard the same 60 months. Settings:

- δ 0.2 at L 8, 16 and 32, each at s 0, 0.25, 0.5 and 0.75, `mobility` 0.05 (12 settings);
- δ 0.1 and 0.4 at L 16, s 0.5 (2 settings), for proportion;
- δ 0.2 at L 16 with `mobility` 0, at s 0 (both routes closed, R1) and at s 0.5 (shoppers
  only) (2 settings).

At s 0 and `mobility` 0.05 only movers are open. 10 seeds each: 160 runs.

Per run, sizes along c (stage 4b's `pattern_size`), as means over the steady window:

- x: money, relative to the mean money of a market; and money per resident, relative to its
  mean, since movers raise a market's money by raising its residents, and the two must be
  told apart;
- residents, employers, unemployed share;
- goods sold (relative), log price, revenue (relative);
- **the coin return** of market i: Σ over capitalists living there of revenue minus wages
  paid, over Σ of wages paid, both summed over the window; its pattern size (absolute). A
  firm's goods are sold at its owner's home and an owner never moves while it has a firm (only
  the unemployed move), so the owner's home is the firm's market and the market whose dial
  applies;
- profit per capitalist (relative);
- the net flow per edge by kind (spending, wages, movers), as in stage 4b.

And as series by month from the switch-on (mean and sd over seeds, and each seed's): x, the
return pattern, and the net flow pattern by kind, to see the build-up. **The flow-follows-
returns readout**: over months 1 to 60 after switch-on, per seed, the regression of the month's
net flow along the pattern (the change in x) on last month's return pattern and last month's
x. A positive return coefficient beyond three standard errors over seeds means flow follows
the return gap; the x coefficient is the seepage back.

### 6.4 Noise against size (experiment N)

The three random graphs of 6.1, at 500, 1,000, 2,000, 4,000 and 8,000 agents (as audit 4.1),
s 0.5, 20 years kept, 5 seeds: 75 runs.

Per market and month: spending S (coins spent there) and goods G (units sold). Deviations of
log S and log G from the market's mean over the window give var(log p) = var(log S) +
var(log G) − 2 cov(log S, log G); reported are the three parts' shares and, per size, the sd of
each side. Concentrations per market and month: H_G = Σ_f (goods sold by firm f / G)², from
`firm_sold`; H_S = Σ_b (coins spent there by b / S)², which needs a new record (section 8).
Slopes, per seed, of log sd(log S), log sd(log G), log √H_S and log √H_G against log agents.

## 7. The verdicts

**The swing** — "holds" if S1 passes for at least 90% of the patterns tested and S2 and S3
pass; "holds where linear" if S1 passes and S2 or S3 fails; "fails" otherwise.

**Returns**, read at L 16, δ 0.2 — one of:

0. *The control fails*: x with both routes closed (s 0, `mobility` 0) beyond three standard
   errors of 0. Money has a route section 2 does not know; stop and find it before reading on.
1. *Money does not follow productivity*: R1 holds and x at the default (s 0.5, `mobility` 0.05)
   is within three standard errors of 0.
2. *Money follows productivity*: R1 holds and x at the default is above 0 beyond three
   standard errors.
3. *Money moves away from productivity*: R1 holds and x at the default is below 0 beyond three
   standard errors.

For 2 and 3 the routes are named from the two half-open settings, a route counting when its x
is beyond three standard errors of 0 with the default's sign: **shoppers** (s 0.5,
`mobility` 0), **movers** (s 0, `mobility` 0.05), **both**, or **only together** if neither
alone counts. And a sub-answer, from the return pattern at the default: **the return gap
closes** (within three standard errors of 0) or **stays** (beyond).

Proportion, beside the verdict: x / δ at δ 0.1, 0.2 and 0.4 agree pairwise within three
standard errors. The flow-follows-returns readout (6.3) is reported beside it.

**Noise against size** — firms belong to the goods side (H_G), spenders to the spending side
(H_S). Since var(log p) = var(log S) + var(log G) − 2 cov, both shares var(log S) / var(log p)
and var(log G) / var(log p) can pass one half when the covariance is positive, so the shares
are taken against each other instead [amended after review]: g = var(log G) / (var(log S) +
var(log G)). The **goods side carries** if g is above 2/3 at every size, the **spending side**
if g is below 1/3 at every size; the covariance's share of var(log p) is reported beside
them. A candidate **explains the slope** if its √H slope
agrees with the sd slope of its own side within three standard errors. The verdict:

- **firms**: the goods side carries and H_G explains its slope;
- **spenders**: the spending side carries and H_S explains its slope;
- **both**: g stays between 1/3 and 2/3 at every size, and each candidate explains its own
  side's slope;
- **neither**: every other case, including a side that carries with a candidate that does not
  explain it. The report then says which side carries and how far each slope is from its
  candidate's.

## 8. What gets built

- **The dial**: `EconomyConfig.market_productivity: tuple[float, ...] | None = None`. When set,
  of length the number of markets, each above 0; a producer's output is multiplied by the
  factor of its firm's home market, in both the per-activation path and `_monthly_production`.
  The integer path stays for a firm whose product of productivities is exactly 1. A way to set
  it mid-run (the switch-on at month 61). Off, nothing changes and nothing is drawn.
- **The spender record**: per market and month, H_S, computed from the coins each agent spent
  at each market, behind a flag that is off by default. It draws nothing and changes no state.
- **Pure measures** in `src/econostockes/transport.py` or a sibling module: QP and its
  eigen-patterns from money, prices and the graph; projections and the multiplier regression;
  the onset rule; the coin return per market; the variance split; Herfindahl indices. Each
  tested on hand-made inputs with known answers (on a ring with equal spending QP is A², A the
  three-point average).
- **One script**, `experiments/transport_c.py`, with experiments S, T, R and N, `--quick`,
  `--only`, `--workers`, writing `results/transport_c.json` and figures; a trace script
  `experiments/trace_transport_c.py` that prints every number of the report from the JSON.
- **The report**, `docs/results/16-swing-returns-noise.md`, with the three verdicts, and the
  roadmap and audit updated after you merge.

## 9. Known limits

- Base model only, 200 agents a market except in experiment N.
- Productivity is the only return that differs, and its only routes to money are shoppers and
  movers, both through price. A model where owners move capital or firms relocate could answer
  differently.
- The coin return counts revenue minus wages over wages; owners' own spending and wealth are not
  in it.
- Threshold steps of 0.025 cannot separate thresholds closer than that.
- The granular test is a comparison of slopes, not a switch: it cannot rule out a third source
  that falls with size at the same rate.

## 10. Left to the builder

The layout of the JSON and the figures; how seeds are keyed (following `experiments/transport.py`);
how the spender record is gathered, as long as it draws nothing; the regression method details
(ordinary least squares on each seed's months, then mean and sd over seeds).

## 11. Yours to decide

1. **The cost.** About 775 runs, my estimate two to three hours on 8 workers, run alone,
   plus the threshold pilot (60 short runs). A one-seed `--quick` pass is timed first and the
   estimate corrected before the full launch.
2. **The returns verdict's row**: L 16, δ 0.2, at the defaults (s 0.5, `mobility` 0.05).
3. **The name**: "stage 4c", results `16`.

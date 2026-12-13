# The price swing, returns, and noise against size

**Erratum (2026-12-12).** The swing, threshold and pilot numbers here come from a rerun after a
fix to how the price patterns are computed (`swing.pattern_classes`, commit 7494678). The first
version took real parts of a general eigensolver's left eigenvectors; for a repeated eigenvalue it
returns complex pairs, so one pattern was stored twice and another lost. That hit only the class
at μ ≈ 0 of the 6 × 6 grid (3 independent patterns of 4) and of the complete graph of 10 (6 or 7
of 9); every other class was already full rank and is unchanged. The patterns now come from the
symmetric form of QP, a full real basis for every class. What changed: S1 is 98 of 153 classes,
not 100 (the grid at s 0.75 and the complete graph at s 0.5 now fail; the complete graph's class
at s 0.75 failed already, now by more), and readout (b): on the complete graph it changed, in the
threshold and the pilot, and on the other graphs it moved in the fourth digit, with no quoted
number or crossing changed. No verdict changed, and the pilot's choice, readout (a), does not use the patterns
and is the same. Returns and noise do not use the patterns and were not rerun.

Every measured number below comes from `results/transport_c.json`. The first full run wrote it:
`uv run python experiments/transport_c.py --out results --workers 6` at commit cdadecf on
2026-12-11 (seed 0; full size, `quick` false; 835 runs on 6 worker processes, started at 19:25;
wall time of the runs 10,829.5 s and 10,834.1 s in all, from the run's log). Its pilot, swing and
threshold sections were then replaced by those of the rerun, `uv run python
experiments/transport_c.py --only pilot swing threshold --out results/rerun_4c --workers 6` at
commit 7494678 (600 runs; wall time of the runs 4,766.6 s and 4,769.5 s in all), by `uv run python
experiments/splice_transport_c.py`, which copies the returns and noise sections and their
verdicts from the first run unchanged and recomputes the three verdicts (the splice's own check
cannot fail, since it compares the copied sections with themselves; the returns and noise
sections were compared with the first run's file separately and match). `results/` is
git-ignored, so the commands regenerate the files; the runs are deterministic. The figures in
`docs/results/figures/` with a `16-` prefix are copies of the PNGs the runs write (the swing,
threshold and pilot figures from the rerun).
`PYTHONPATH=. uv run python experiments/trace_transport_c.py results/transport_c.json` (or `uv run
python -m experiments.trace_transport_c results/transport_c.json`) prints every number in this
document from the JSON and runs no model. It recomputes from the seeds' values every mean, standard
deviation and gap in standard errors that it prints, re-derives each pattern class's μ from the
stored mean money and prices and checks that each class's patterns have full rank and are left
eigenvectors of QP (built without `swing.pattern_classes`), recomputes the onsets, S1 to S3, the
proportion test, the noise shares and slopes, and each of the three verdicts from its stored
inputs, and compares each with the stored value: it checked 3,714 values and found 0 mismatches. The design is
`docs/superpowers/specs/2026-12-10-swing-returns-noise-design.md`; its section numbers are given as
"design 6.2" and so on. The few numbers quoted from the design or the audit are marked as theirs.

"a ± b" is the mean and the sample standard deviation over seeds (over runs in section 6). Every
value quoted is defined in every seed of its row, so no row needs an "(n = k of N)". A standard
error is always named as one, and "in se" or a number in parentheses after "a ± b" is a gap in
standard errors: from the rule's value, from 0, or between two means, as the text says. Two means
**agree** when the gap is at most three standard errors (design 6 and 7). s is the price
sensitivity, δ the size of the productivity wave and L its length in markets. Explanations are
labelled **tested** (a run isolates the cause), **consistent with** (not isolated) or
**mechanical** (follows from the rules).

The log reports 212 undefined values stored as `null`. The examples it lists are months of the
return pattern series (section 5): a month in which a market paid no wages has no coin return.
The flow-follows-returns readout skips those months; it rests on 56 to 60 of its 60 months in each
seed.

**In short.** All three verdicts are read as the verdict code reads them (design 7); on
2026-12-12, after the run, the owner narrowed R1 to the money-transport control (money and
residents) and kept the employers effect documented separately; under the original wording R1
fails on employers (see R1 below and section 7).

- **The swing: fails.** The rule −s (1 − μ) gets the rough size of the swing right for most
  classes of price pattern on eight graphs, and its sign in 147 of the 153. The 6 with the wrong
  sign are on the rings at μ 0.9011 and 0.9745, where the rule's value is small; the largest is
  0.1237 ± 0.025 against −0.01909. S1 needs 90% of the 153 classes to pass its test and 98 pass
  (0.641). The misses are not scattered: where μ is small the measured swing
  is stronger than the rule, where μ is large it is weaker. S2 fails on all four graphs: by the
  chosen readout (months with no price) the swing breaks down before the predicted sensitivity on
  every graph, at 0.9 on the ring of 16 against 1.006, at 0.975 on the star against 1.222, and on
  the complete graph already at 0.85 or below against 1.000. S3 passes: the star's onset is above
  the ring's and the complete graph's.
- **Returns: 2, money follows productivity, through shoppers; the return gap stays.** On the ring
  of 32 with a productivity wave of δ 0.2 and length 16, at the defaults (s 0.5, `mobility` 0.05),
  money piles up where productivity is higher: x is 0.06012 ± 0.0088 (21.5 standard errors from
  0). With shoppers alone it is 0.05708 ± 0.0088 (20.6); with movers alone −0.0001634 ± 0.0082
  (−0.0634). x / δ agrees at δ 0.1, 0.2 and 0.4 (0.3033, 0.3006 and 0.3127). The coin return is
  higher where productivity is higher, 0.03774 ± 0.012 (9.97), and stays so. Month to month the
  net flow does not follow last month's return gap (−1.33 standard errors at the defaults). Under
  the original R1 wording, employers fail with both routes closed (0.02344 ± 0.0097, 7.62), while
  money (−0.004680 ± 0.011, −1.32) and residents (0 ± 0) hold. The cause is the model's whole
  units of goods: clearing splits a market's spending among its owners by the whole units each has
  on sale, so where productivity is lower small and new firms more often sell nothing and end, and
  their share goes to larger firms of the same market (flooring as the cause is **tested**, the
  steps between are **consistent with**; section 2). With both routes closed it moves owners, not
  money between markets. With the flooring removed x at the defaults stays 23.91 standard errors
  above 0, so verdict 2 does not depend on this channel. **Decision (2026-12-12, after the run):** R1 is
  narrowed to a money-transport control—money and residents must be 0 with both routes closed, which holds—and
  the employers effect is recorded separately as a whole-unit clearing channel (`clear_market`
  flooring). Under the narrowed R1 verdict 2 applies; under the original wording it did not (section
  7).
- **Noise against size: neither.** Neither side carries the price noise by the design's rule: g,
  the goods side's share, is 0.3732 at 500 agents and 0.3625 at 8,000, between 1/3 and 2/3 at
  every size. The spenders' concentration falls with size as fast as the spending noise (slopes
  −0.3156 ± 0.011 and −0.3247 ± 0.029; 1.77 standard errors), the firms' concentration does not
  fall as fast as the goods noise (−0.2845 ± 0.015 and −0.3330 ± 0.039; 6.93).

## 1. Runs and method

**The model.** Every number in this document describes the base model: the rules of stage 2a,
with banks, capital, public finance and firm survival switched off (design 3). Each run is
`Economy(EconomyConfig(...), graph, rng)` with the defaults except the number of agents (200 a
market unless said), s, `mobility` and the productivity dial. Every run discards its first 60
months before anything is measured.

**The five experiments** (the pilot is repeated in the full run, so the 835 runs include it):

| | experiment | graphs | settings | seeds | months kept | runs |
|---|---|---|---|---|---|---|
| P | pilot (design 6.2) | ring of 16, random graph of 10 (the first), star of 10, complete graph of 10 | s 0.85 to 1.20 in steps of 0.025 | 1 (seed index 99) | 120 | 60 |
| S | the swing (design 6.1) | rings of 16 and 32, grid of 6 × 6 (wrapped round, `torus 36` in the trace), three random graphs of 10, star of 10, complete graph of 10 | s 0.25, 0.5 and 0.75 | 10 | 240 | 240 |
| T | the threshold (design 6.2) | as the pilot | s 0.85 to 1.20 in steps of 0.025 | 5 | 120 | 300 |
| R | returns (design 6.3) | ring of 32 | δ 0.2 at L 8, 16 and 32, each at s 0, 0.25, 0.5 and 0.75 with `mobility` 0.05; δ 0.1 and 0.4 at L 16, s 0.5; δ 0.2 at L 16 with `mobility` 0, at s 0 and 0.5 | 10 | 300 after the switch-on, the last 240 the steady window | 160 |
| N | noise against size (design 6.4) | the three random graphs of S | 500, 1,000, 2,000, 4,000 and 8,000 agents; s 0.5 | 5 | 240 | 75 |

**The swing (S).** For each graph and s, the patterns are fixed once from the mean money and prices
of all ten seeds: the eigenvectors of QP, where P is the share of a market's shoppers going to
each market it can reach and Q the share of a market's revenue coming from each. Each pattern has
its μ, between 0 and 1; patterns whose μ differ by less than 0.01 form a class, and the pattern
with μ above 0.99 (the same everywhere) is left out. In each seed, each month's log revenue is
regressed on last month's log price and money along the class's patterns; the **multiplier** is
the price coefficient. **S1** passes for a class when its mean over seeds is within three standard
errors of −s (1 − μ); the swing needs 90% of the classes with s (1 − μ) ≤ 0.75 to pass, and every
class here qualifies.

**The threshold (T).** Three readouts per run: (a) the share of kept months in which some market
has goods but no spending (a market with no price); (b) the lag-1 autocorrelation of the price
along the class with the smallest μ; (c) price sd over mean. The **onset** of a graph is the
smallest s at which the chosen readout crosses its mark in at least three of five seeds. The pilot
chose readout (a), with the mark 1% of months, before the main runs (design 6.2); the script fixes
that choice and does not choose again. **S2** passes if the onset is within 0.05 of 1 / (1 −
μ_min), μ_min computed from the runs at 0.85; **S3** if the star's onset is above the ring's and
the complete graph's.

**Returns (R).** The dial A_i = 1 + δ cos(2π i / L) multiplies the output of every producer whose
firm's home is market i. It is switched on after the 60 discarded months and stays on for 300.
Each quantity's **size** along the wave is its least-squares coefficient on cos(2π i / L) after
its mean over markets is taken off, averaged over the steady window (the last 240 months). **x** is
the size of money relative to the mean money of a market. Money per resident, residents, employers
(owners of a firm), goods sold, revenue and profit per capitalist are relative to their mean over
markets; the unemployed share and log price are absolute. The **coin return** of a market is, over
the window, the revenue of the firms whose owner lives there minus the wages they paid, over the
wages they paid; it counts every earner of that revenue, an owner whose firm ended during a month
included (`coin_return_month_end_class`, which counts only owners still of that class at month
end, is kept as a check). The **net flows** are the size of each month's net inflow by kind
(spending, wages, the money of movers), over the mean money of a market, averaged over the window;
positive means into the more productive markets. **Flow follows returns**: over months 1 to 60
after the switch-on, in each seed, the month's net flow along the wave (the change in x) is
regressed on last month's return pattern and last month's x.

**Noise against size (N).** A market's price in a month is the coins spent there, S, over the units
sold, G, so log p = log S − log G. With each taken as its deviation from the market's mean over the
window, var(log p) = var(log S) + var(log G) − 2 cov(log S, log G), pooled over markets. g =
var(log G) / (var(log S) + var(log G)) is the goods side's share. The **covariance share** is −2
cov / var(log p). H_S and H_G are the Herfindahl indices of spenders and of firms in a market and
month. Slopes of log sd(log S), log sd(log G), log √H_S and log √H_G against log agents are fitted
run by run (15 runs: three graphs, five seeds).

## 2. Known answers

A known answer **holds** when the measured value is within three standard errors of the rule's
value; R2 must hold exactly.

| | quantity | the rules' value | measured | result |
|---|---|---|---|---|
| S1 | swing multiplier of a class with s (1 − μ) ≤ 0.75 | −s (1 − μ) | 98 of 153 classes within three standard errors (0.641); measured − rule over the classes 0.009198 ± 0.043 | **fails**: 0.9 needed |
| S2 | threshold sensitivity, readout (a) | 1 / (1 − μ_min): 1.006 (ring of 16), 1.000 (random graph), 1.222 (star), 1.000 (complete graph) | onsets 0.9, 0.875, 0.975, and 0.85 or below | **fails** on all four graphs |
| S3 | order of the thresholds | the star's above the ring's and the complete graph's | star 0.975, ring 0.9, complete 0.85 or below | **holds** |
| R1 | with both routes closed (s 0, `mobility` 0): money, residents, employers | 0 | money −0.004680 ± 0.011 (−1.32); residents 0 ± 0; employers 0.02344 ± 0.0097 (7.62) | **fails** on employers; holds on money and residents |
| R2 | a market's revenue against its spending, every month | equal | 0 months off in every row and seed; largest gap 0 | **holds** |
| R3 | goods pattern, routes closed | δ = 0.2 | 0.2018 ± 0.0034 (1.68) | **holds** |
| R4 | log-price pattern, routes closed | −δ = −0.2 to first order | −0.2090 ± 0.013 (−2.23) | **holds** |
| R5 | units made over the dial's expected units | 1 without endings; in runs below 1 by the output dropped at endings | 0.9810 ± 0.00063 over the 160 runs (0.9796 to 0.9827); dropped 0.01875 ± 0.00062; units plus dropped 0.9998 ± 1.9e−05 | **holds** as the design states it |

**S2's predictions are recomputed from the runs.** The design's table gives "about 1.06" for the
star of 10, from the audit's μ for equal spending (design 5). The star's μ_min from the runs at
0.85 is 0.1820, so the prediction is 1.222. On the ring of 16 μ_min is 0.006025, on the random
graph 0.0003162, on the complete graph 2.467e−17 (zero to rounding).

**R1 fails on employers.** With both routes closed, more productive markets hold more owners of a
firm: the employers pattern is 0.02344 ± 0.0097, 7.62 standard errors from 0. It is positive in
every row of experiment R and beyond three standard errors in 13 of the 16 (section 5). With more
owners sharing the same revenue, profit per capitalist is lower there (−0.02597 ± 0.024, −3.49;
**consistent with**). Money (−1.32) and residents (exactly 0, since no one moves) hold.

**Why: whole units of goods.** Design 5 says R1 holds because with both routes closed "nothing
that decides where a coin goes reads goods or prices (section 2)". Design 2 did name the split
within a market: owners are paid in proportion to their goods, and "the dial changes how whole
units fall between firms, so the split of a market's revenue between its owners changes and the
runs drift apart". It expected that drift to be noise that averages to 0. What it missed is that
the drift is systematic along the wave, so R1's "exact on average" fails for employers. The
argument holds for which market a coin goes to, not for which owner within the market gets it:

- `clear_market` gives each owner of a market `spent * units // total` coins, in proportion to the
  whole units it has on sale (src/econostockes/market.py:24).
- Production turns A_i times an activation's output into whole units by flooring and carries the
  fraction in `firm_carry` (src/econostockes/economy.py:1778); when a firm ends its carry is
  dropped (economy.py:1381). At A exactly 1 the integer path makes one unit an activation and
  nothing is floored (economy.py:1764).
- With real-valued units A_i would cancel in the split within a market. With whole units it does
  not: where A_i is below 1 an activation can make no unit, and more owner-months end with no
  sale (measured below). That flooring is the cause is **tested**: removing it (the dial times
  100) removes most of the part of the employers pattern that follows the dial (below).
- The likely path from there to fewer owners is **consistent with** the rules but not measured
  step by step: the firms with no sale are small or new ones; such a firm earns nothing while it
  still pays wages (`_pay_staff`, src/econostockes/_economy_survival.py:880); its owner's money
  runs down; firing F1 (economy.py:2279) empties the firm and it ends; its share of the market's
  spending goes to the larger firms of the same market. The one measure of the ending step, the
  pattern of firm endings by market, was too noisy to read on 3 seeds (−0.01011 ± 0.01138 as
  run, 0.008333 ± 0.02029 with the wave reversed) and is not used.
- Low-productivity markets keep the same money with fewer owners, high-productivity ones more.
  With both routes closed no coin changes market, so money and residents still hold.

This is a channel the design's R1 argument expected to average out, not a fault in the code: the
dial does what its docstring and R5 say. The evidence is from `uv run python
experiments/check_r1_employers.py --workers 3`, which reruns the closed and default rows through
`experiments/transport_c.py`'s own code and seeds with only the dial changed; its runs of the dial
as stored reproduce the stored per-seed sizes exactly (largest difference 0). "a ± b" is again mean
and sd over seeds.

- **The sign flips with the dial.** On seeds 0 to 2 of the closed row the employers pattern is
  0.01812 ± 0.007434 as run and −0.02452 ± 0.01656 with the wave reversed (A_i = 1 − 0.2 cos); the
  dial-driven part, (as run minus reversed) / 2 seed by seed, is 0.02132 ± 0.005369. The share of
  capitalist-months with no unit sold follows the dial directly: its pattern is −0.08972 ± 0.001868
  as run and 0.08837 ± 0.0008758 reversed, around a mean share of 0.1515 ± 0.0008907.
- **Multiplying the dial by 100 removes the flooring** (every activation makes about 100 units; the
  shares within a market are unchanged). The output dropped at endings falls from 0.01849 ±
  0.0001819 of expected output to 0.0001548 ± 0.000001481, the no-sale pattern to 0.0001517 ±
  0.0006610, and the dial-driven part of the employers pattern to 0.003496 ± 0.002510.
- **The default row with flooring removed.** At s 0.5 and `mobility` 0.05, on seeds 0 to 5, x is
  0.05415 ± 0.005547 with the dial times 100 against 0.06258 ± 0.008442 as run, still 23.91
  standard errors above 0. The paired difference is 0.008429 ± 0.01022 (standard error 0.004170,
  2.021 standard errors from 0): a point estimate of 0.1347 of x as run, with two standard errors
  either side spanning about 0 to about 0.27 of x (computed: (0.008429 − 2 × 0.004170) / 0.06258
  and (0.008429 + 2 × 0.004170) / 0.06258). Verdict 2 stands either way, since x stays 23.91
  standard errors above 0 with the flooring removed; how much of x goes through this channel is not
  settled by six seeds.
- **A caution on the noise.** With the dial times 100 the closed row's employers pattern does not
  return to 0: over both signs it is 0.009924 ± 0.005661 (9 runs, 5.259 standard errors from 0;
  seeds 0 to 2 appear in both signs with the same draws, so the 9 are not independent and the 5.259
  is optimistic), while a flat dial of ones gives −0.0006319 ± 0.008335 (6 runs, −0.1857). This
  part does not change sign with the dial (as run plus reversed, halved: 0.01157 ± 0.003805 at
  scale 100), so it is not driven by A_i; it is either chance, with a null of only six flat-dial
  runs, or a difference between the integer path at A exactly 1 and the floored path that is not
  found here. Either way the spread of the employers size from run to run is wider than the stored
  ten-seed standard error suggests.

**R4 is a first-order answer**, and it holds at −2.23 standard errors. **R5**: by the identity of
`Economy.dial_accounts`, units made plus the fractional output dropped at endings plus the
fractional output still carried by living firms equal the expected units; the rest (computed:
1 − 0.9998, about 0.0002) is that carried output (**mechanical**). No month in any run of
experiment R had a market without goods.

## 3. The swing multiplier

![Swing multiplier by class against the rule −s (1 − μ), eight graphs, three sensitivities, ± three standard errors](figures/16-swing_multipliers.png)

**Classes that pass S1**, by graph and sensitivity (counted from the trace's class lines):

| graph | s 0.25 | s 0.5 | s 0.75 | all three |
|---|---|---|---|---|
| ring of 16 | 4 of 7 | 5 of 7 | 4 of 7 | 13 of 21 |
| ring of 32 | 8 of 12 | 8 of 12 | 3 of 12 | 19 of 36 |
| grid of 6 × 6 | 3 of 5 | 4 of 5 | 1 of 5 | 8 of 15 |
| random graph of 10, #0 | 6 of 8 | 7 of 8 | 4 of 9 | 17 of 25 |
| random graph of 10, #1 | 5 of 7 | 7 of 7 | 4 of 7 | 16 of 21 |
| random graph of 10, #2 | 9 of 9 | 7 of 9 | 7 of 9 | 23 of 27 |
| star of 10 | 0 of 2 | 1 of 2 | 0 of 1 | 1 of 5 |
| complete graph of 10 | 1 of 1 | 0 of 1 | 0 of 1 | 1 of 3 |

Over sensitivities, 36 of 51 classes pass at s 0.25, 39 of 51 at 0.5 and 23 of 51 at 0.75.

**The misses lean one way at each end of μ** (counted from the trace's class lines). Of the 76
classes with μ below 0.15, 55 pass, and all 21 that fail have a measured multiplier more negative
than the rule: the swing is stronger than −s (1 − μ). Of the 39 classes with μ of 0.5 or more, 19
pass, and all 20 that fail are less negative than the rule: the swing is weaker. Between, 24 of 38
pass; 6 fail on the strong side and 8 on the weak side. Over all 153 classes measured − rule
averages 0.009198 ± 0.043, so the rule is not off on average; it is off in a pattern. The largest
gaps are on the ring of 32 at s 0.75, where 3 of 12 classes pass: at μ 0.1078 the multiplier is
−0.7111 ± 0.015 against −0.6692 (−9.02 standard errors), and at μ 0.9745 it is 0.1237 ± 0.025
against −0.01909 (18.0), of the opposite sign. On the 6 × 6 grid at s 0.75 the class at μ 0.04000
(14 patterns) gives −0.7459 ± 0.0077 against −0.7200 (−10.6). The star fails in 4 of its 5 classes,
at −7.10 and 5.08 standard errors at s 0.25. No cause of the pattern is isolated here.

The pilot's table in the audit (section 3.5, 4 seeds, ring of 16) quoted only the two patterns
nearest three markets long; here those are the class at μ 0.006117 (0.006116 at s 0.75), which
passes at all three sensitivities on the ring of 16 (0.779, −0.410 and −1.56 standard errors at s
0.25, 0.5 and 0.75).

No month without revenue occurred in experiment S except one, in one seed of the star at s 0.5,
which dropped 2 lag pairs from that seed's regression.

## 4. The threshold

![The three readouts against s, mean over five seeds, four graphs; dashed: marks; dotted: predicted onsets](figures/16-threshold_readouts.png)

**Onsets** (onset rule: at least three of five seeds cross the mark). The prediction for readout
(b) is read at its mark, 0.9 / (1 − μ_min) (design 6.2).

| graph | 1 / (1 − μ_min) | (a) no price ≥ 1%, chosen | S2 by (a) | (b) autocorrelation ≤ −0.9 (prediction) | (c) sd/mean ≥ 2× its 0.85 value (mark) |
|---|---|---|---|---|---|
| ring of 16 | 1.006 | 0.9 | fails | 0.85 or below (0.9055): fails | above 1.2 (1.56): fails |
| random graph of 10 | 1.000 | 0.875 | fails | 0.85 or below (0.9003): fails | above 1.2 (1.55): fails |
| star of 10 | 1.222 | 0.975 | fails | above 1.2 (1.100): fails | 1.2 (1.61): passes |
| complete graph of 10 | 1.000 | 0.85 or below | fails | above 1.2 (0.9000): fails | above 1.2 (4.16): fails |

**By the chosen readout every onset comes before its prediction.** On the ring of 16 the share of
months with no price is 0.01000 ± 0.014 at 0.875 (one seed of five crosses) and 0.07167 ± 0.025 at
0.9 (all five). On the random graph it is 0.01500 ± 0.0070 at 0.875 (three of five). On the star it
is 0.01333 ± 0.0095 at 0.975 (three of five), against a prediction of 1.222. On the complete graph
it is already 0.7300 ± 0.074 at 0.85, while in experiment S at s 0.75 the same graph had no such
month (0 ± 0 in all ten seeds): its breakdown lies between 0.75 and 0.85, below its predicted 1.000.
At 1.20 the shares are 0.3900 ± 0.041 (ring), 0.4100 ± 0.069 (random), 0.1250 ± 0.016 (star) and
0.8967 ± 0.028 (complete).

**The other two readouts do not rescue S2.** Readout (b) crosses −0.9 at 0.85 or below on the ring
and the random graph, and never on the star (it stays between −0.7034 ± 0.034 and −0.5688 ± 0.021)
or the complete graph, whose autocorrelation rises from −0.3576 ± 0.051 at 0.85 to near 0. Readout
(c) crosses only on the star, at 1.2, the one pass of S2 in the table. On the complete graph the
price sd over mean falls as s rises, from 2.078 ± 0.15 at 0.85 to 1.567 ± 0.055 at 1.20.

**The pilot** (one seed, seed index 99) repeats the table of design 6.2 exactly: by
readout (a) 0.9 on the ring, 0.925 on the random graph, 0.975 on the star, 0.85 or below on the
complete graph, with 0.7417 of months without a price on the complete graph at 0.85. Its readouts
are in `figures/16-pilot_readouts.png`.

![The pilot's three readouts against s, one seed](figures/16-pilot_readouts.png)

## 5. Returns

![x and the return pattern by month after the switch-on, at δ 0.2 and L 16: both routes closed, the defaults, shoppers alone, movers alone](figures/16-returns_build_up.png)

**Money, people and firms**, sizes along the wave over the steady window (in parentheses: standard
errors from 0; numbers such as 1.596e−05 are written as the trace prints them):

| δ | L | s | mobility | x (money) | money per resident | residents | employers | unemployed share |
|---|---|---|---|---|---|---|---|---|
| 0.2 | 8 | 0 | 0.05 | 0.003617 ± 0.0050 (2.27) | −0.009163 ± 0.0061 (−4.71) | 0.01282 ± 0.0036 (11.3) | 0.03362 ± 0.012 (9.12) | 0.0005107 ± 0.0013 (1.24) |
| 0.2 | 8 | 0.25 | 0.05 | 0.03919 ± 0.0047 (26.4) | 0.02472 ± 0.0025 (31.1) | 0.01450 ± 0.0035 (13.1) | 0.02945 ± 0.019 (5.02) | −0.003414 ± 0.0016 (−6.59) |
| 0.2 | 8 | 0.5 | 0.05 | 0.06691 ± 0.0067 (31.4) | 0.05478 ± 0.0056 (30.7) | 0.01197 ± 0.0050 (7.64) | 0.02933 ± 0.0089 (10.4) | −0.006962 ± 0.0015 (−14.5) |
| 0.2 | 8 | 0.75 | 0.05 | 0.08141 ± 0.0036 (72.1) | 0.07133 ± 0.0047 (48.3) | 0.01013 ± 0.0049 (6.56) | 0.03454 ± 0.017 (6.59) | −0.008229 ± 0.0013 (−20.3) |
| 0.2 | 16 | 0 | 0.05 | −0.0001634 ± 0.0082 (−0.0634) | −0.003411 ± 0.0092 (−1.17) | 0.003455 ± 0.0021 (5.32) | 0.02616 ± 0.012 (6.88) | −0.0004766 ± 0.0016 (−0.914) |
| 0.2 | 16 | 0.25 | 0.05 | 0.02738 ± 0.0081 (10.7) | 0.02421 ± 0.0078 (9.84) | 0.003103 ± 0.0016 (6.12) | 0.01915 ± 0.019 (3.18) | −0.004787 ± 0.0019 (−8.11) |
| 0.2 | 16 | 0.5 | 0.05 | 0.06012 ± 0.0088 (21.5) | 0.05732 ± 0.0086 (21.1) | 0.002818 ± 0.0015 (5.84) | 0.009437 ± 0.0088 (3.39) | −0.009121 ± 0.0017 (−17.4) |
| 0.2 | 16 | 0.75 | 0.05 | 0.07898 ± 0.0099 (25.1) | 0.07639 ± 0.010 (24.0) | 0.002475 ± 0.0020 (3.97) | 0.01549 ± 0.0098 (5.02) | −0.01183 ± 0.0016 (−23.4) |
| 0.2 | 32 | 0 | 0.05 | −0.002387 ± 0.014 (−0.529) | −0.002959 ± 0.015 (−0.642) | 0.0006718 ± 0.00055 (3.88) | 0.02167 ± 0.019 (3.52) | −0.0009416 ± 0.0037 (−0.812) |
| 0.2 | 32 | 0.25 | 0.05 | 0.02802 ± 0.016 (5.40) | 0.02654 ± 0.016 (5.17) | 0.001496 ± 0.0012 (3.86) | 0.01748 ± 0.019 (2.91) | −0.005143 ± 0.0040 (−4.10) |
| 0.2 | 32 | 0.5 | 0.05 | 0.05270 ± 0.015 (10.8) | 0.05235 ± 0.016 (10.5) | 0.0003289 ± 0.00070 (1.50) | 0.01436 ± 0.011 (4.28) | −0.008319 ± 0.0027 (−9.65) |
| 0.2 | 32 | 0.75 | 0.05 | 0.06405 ± 0.017 (12.2) | 0.06370 ± 0.017 (12.2) | 0.0002085 ± 0.00096 (0.684) | 0.009493 ± 0.020 (1.54) | −0.01011 ± 0.0026 (−12.2) |
| 0.1 | 16 | 0.5 | 0.05 | 0.03033 ± 0.0082 (11.8) | 0.02943 ± 0.0080 (11.7) | 0.0009511 ± 0.0015 (1.97) | 0.02558 ± 0.013 (6.41) | −0.005468 ± 0.0012 (−14.5) |
| 0.4 | 16 | 0.5 | 0.05 | 0.1251 ± 0.012 (33.3) | 0.1179 ± 0.012 (30.2) | 0.007352 ± 0.0018 (13.1) | 0.001676 ± 0.015 (0.353) | −0.01779 ± 0.0024 (−23.9) |
| 0.2 | 16 | 0 | 0 | −0.004680 ± 0.011 (−1.32) | −0.004680 ± 0.011 (−1.32) | 0 ± 0 (undefined) | 0.02344 ± 0.0097 (7.62) | 2.340e−05 ± 0.0020 (0.0370) |
| 0.2 | 16 | 0.5 | 0 | 0.05708 ± 0.0088 (20.6) | 0.05708 ± 0.0088 (20.6) | 0 ± 0 (undefined) | 0.008917 ± 0.0087 (3.23) | −0.007988 ± 0.0023 (−11.2) |

**Goods, prices and returns:**

| δ | L | s | mobility | goods sold | log price | coin return | profit per capitalist |
|---|---|---|---|---|---|---|---|
| 0.2 | 8 | 0 | 0.05 | 0.2112 ± 0.0039 (171) | −0.2114 ± 0.0054 (−123) | 0.003033 ± 0.0098 (0.976) | −0.02836 ± 0.016 (−5.50) |
| 0.2 | 8 | 0.25 | 0.05 | 0.2309 ± 0.0084 (86.9) | −0.1879 ± 0.0057 (−104) | 0.01474 ± 0.011 (4.40) | 0.02688 ± 0.025 (3.45) |
| 0.2 | 8 | 0.5 | 0.05 | 0.2429 ± 0.0072 (106) | −0.1664 ± 0.0053 (−99.1) | 0.02082 ± 0.0097 (6.78) | 0.06315 ± 0.014 (14.2) |
| 0.2 | 8 | 0.75 | 0.05 | 0.2476 ± 0.0047 (165) | −0.1488 ± 0.0064 (−73.9) | 0.02433 ± 0.014 (5.31) | 0.07817 ± 0.022 (11.0) |
| 0.2 | 16 | 0 | 0.05 | 0.2061 ± 0.0021 (317) | −0.2089 ± 0.0078 (−85.0) | 0.005196 ± 0.015 (1.11) | −0.02285 ± 0.024 (−3.06) |
| 0.2 | 16 | 0.25 | 0.05 | 0.2119 ± 0.0043 (157) | −0.1852 ± 0.0091 (−64.1) | 0.01764 ± 0.011 (5.09) | 0.02232 ± 0.020 (3.47) |
| 0.2 | 16 | 0.5 | 0.05 | 0.2199 ± 0.0041 (168) | −0.1619 ± 0.0081 (−63.3) | 0.03774 ± 0.012 (9.97) | 0.07870 ± 0.016 (15.3) |
| 0.2 | 16 | 0.75 | 0.05 | 0.2214 ± 0.0044 (158) | −0.1377 ± 0.0073 (−59.5) | 0.04102 ± 0.020 (6.62) | 0.09833 ± 0.025 (12.4) |
| 0.2 | 32 | 0 | 0.05 | 0.2039 ± 0.0037 (176) | −0.2080 ± 0.013 (−52.5) | 0.009398 ± 0.0087 (3.41) | −0.01749 ± 0.034 (−1.64) |
| 0.2 | 32 | 0.25 | 0.05 | 0.2080 ± 0.0047 (141) | −0.1804 ± 0.015 (−39.2) | 0.02275 ± 0.013 (5.33) | 0.02847 ± 0.036 (2.48) |
| 0.2 | 32 | 0.5 | 0.05 | 0.2094 ± 0.0025 (269) | −0.1590 ± 0.015 (−33.7) | 0.03221 ± 0.022 (4.60) | 0.06078 ± 0.031 (6.13) |
| 0.2 | 32 | 0.75 | 0.05 | 0.2112 ± 0.0039 (173) | −0.1479 ± 0.013 (−36.2) | 0.03634 ± 0.016 (7.21) | 0.07767 ± 0.039 (6.26) |
| 0.1 | 16 | 0.5 | 0.05 | 0.1129 ± 0.0039 (90.6) | −0.08094 ± 0.0082 (−31.4) | 0.02540 ± 0.0089 (9.07) | 0.02436 ± 0.022 (3.50) |
| 0.4 | 16 | 0.5 | 0.05 | 0.4366 ± 0.0038 (361) | −0.3277 ± 0.012 (−88.3) | 0.06603 ± 0.014 (15.4) | 0.1765 ± 0.023 (24.7) |
| 0.2 | 16 | 0 | 0 | 0.2018 ± 0.0034 (187) | −0.2090 ± 0.013 (−51.9) | 0.004517 ± 0.013 (1.13) | −0.02597 ± 0.024 (−3.49) |
| 0.2 | 16 | 0.5 | 0 | 0.2156 ± 0.0026 (267) | −0.1576 ± 0.0080 (−62.7) | 0.03810 ± 0.011 (11.2) | 0.07938 ± 0.020 (12.6) |

**Net flows** (over the mean money of a market, a month) and the **flow-follows-returns** readout:

| δ | L | s | mobility | net flow, spending | net flow, wages | net flow, movers | flow follows: return coefficient | flow follows: x coefficient |
|---|---|---|---|---|---|---|---|---|
| 0.2 | 8 | 0 | 0.05 | −0.0006377 ± 0.00067 (−2.99) | 0.0006859 ± 0.00066 (3.31) | 1.596e−05 ± 1.4e−05 (3.70) | 0.001744 ± 0.0022 (2.45) | −0.1864 ± 0.092 (−6.40) |
| 0.2 | 8 | 0.25 | 0.05 | 0.003511 ± 0.00071 (15.6) | −0.003409 ± 0.00068 (−15.8) | 2.930e−05 ± 7.8e−06 (11.9) | −0.0001324 ± 0.0033 (−0.127) | −0.2584 ± 0.062 (−13.1) |
| 0.2 | 8 | 0.5 | 0.05 | 0.006753 ± 0.0011 (19.1) | −0.006755 ± 0.0011 (−19.2) | 1.797e−05 ± 1.3e−05 (4.22) | −0.001141 ± 0.0015 (−2.35) | −0.3028 ± 0.061 (−15.8) |
| 0.2 | 8 | 0.75 | 0.05 | 0.008267 ± 0.00077 (34.0) | −0.008314 ± 0.00060 (−43.9) | 1.647e−05 ± 1.3e−05 (4.15) | −0.002281 ± 0.0056 (−1.29) | −0.2166 ± 0.097 (−7.06) |
| 0.2 | 16 | 0 | 0.05 | 2.073e−06 ± 0.00027 (0.0239) | 7.320e−05 ± 0.00024 (0.955) | 8.793e−06 ± 5.6e−06 (4.97) | 0.0001884 ± 0.0022 (0.265) | −0.1601 ± 0.11 (−4.48) |
| 0.2 | 16 | 0.25 | 0.05 | 0.0009255 ± 0.00030 (9.79) | −0.0009091 ± 0.00029 (−9.76) | 3.257e−06 ± 8.2e−06 (1.25) | 0.0003116 ± 0.0016 (0.621) | −0.1824 ± 0.074 (−7.82) |
| 0.2 | 16 | 0.5 | 0.05 | 0.001928 ± 0.00040 (15.4) | −0.001969 ± 0.00041 (−15.1) | 6.588e−06 ± 7.0e−06 (2.98) | −0.0008985 ± 0.0021 (−1.33) | −0.07591 ± 0.026 (−9.37) |
| 0.2 | 16 | 0.75 | 0.05 | 0.002428 ± 0.00029 (26.6) | −0.002550 ± 0.00031 (−25.7) | 4.885e−06 ± 9.8e−06 (1.57) | −0.0003541 ± 0.0019 (−0.597) | −0.08619 ± 0.076 (−3.58) |
| 0.2 | 32 | 0 | 0.05 | −2.550e−05 ± 0.00016 (−0.496) | 1.607e−05 ± 0.00011 (0.459) | 4.615e−07 ± 3.8e−06 (0.385) | −0.0007211 ± 0.00083 (−2.74) | −0.09125 ± 0.053 (−5.47) |
| 0.2 | 32 | 0.25 | 0.05 | 0.0002841 ± 0.00030 (3.03) | −0.0002480 ± 0.00019 (−4.04) | 2.414e−06 ± 4.3e−06 (1.77) | 0.0004898 ± 0.0012 (1.34) | −0.08945 ± 0.055 (−5.17) |
| 0.2 | 32 | 0.5 | 0.05 | 0.0005538 ± 0.00023 (7.71) | −0.0004318 ± 0.00015 (−8.92) | 2.895e−06 ± 1.9e−06 (4.75) | −0.0002162 ± 0.00055 (−1.25) | −0.07662 ± 0.055 (−4.42) |
| 0.2 | 32 | 0.75 | 0.05 | 0.0005967 ± 0.00023 (8.22) | −0.0005379 ± 0.00015 (−11.4) | 1.071e−06 ± 3.0e−06 (1.15) | −0.0001020 ± 0.00069 (−0.470) | −0.05696 ± 0.065 (−2.76) |
| 0.1 | 16 | 0.5 | 0.05 | 0.0009456 ± 0.00030 (9.96) | −0.001051 ± 0.00027 (−12.3) | 2.840e−06 ± 7.4e−06 (1.22) | −0.001209 ± 0.0017 (−2.26) | −0.1234 ± 0.050 (−7.85) |
| 0.4 | 16 | 0.5 | 0.05 | 0.003990 ± 0.00053 (23.7) | −0.003946 ± 0.00036 (−34.4) | 1.597e−05 ± 1.0e−05 (4.99) | −0.0005234 ± 0.0017 (−0.979) | −0.09324 ± 0.037 (−7.98) |
| 0.2 | 16 | 0 | 0 | −5.364e−05 ± 0.00040 (−0.427) | 6.826e−05 ± 0.00033 (0.664) | 0 ± 0 (undefined) | −0.0008586 ± 0.0019 (−1.44) | −0.1263 ± 0.042 (−9.49) |
| 0.2 | 16 | 0.5 | 0 | 0.001848 ± 0.00040 (14.6) | −0.001808 ± 0.00031 (−18.5) | 0 ± 0 (undefined) | −0.0008439 ± 0.0011 (−2.45) | −0.1528 ± 0.056 (−8.55) |

**Money piles up where productivity is higher, and the route is the shoppers.** At L 16 x rises
with s: −0.0001634 ± 0.0082 at s 0, 0.02738 ± 0.0081 at 0.25, 0.06012 ± 0.0088 at 0.5 and 0.07898 ±
0.0099 at 0.75. The other lengths show the same rise. With movers closed (s 0.5, `mobility` 0) x is
0.05708 ± 0.0088, close to the default's; with shoppers blind to price (s 0) x is within three
standard errors of 0 at every length (2.27, −0.0634 and −0.529). That shoppers carry the money is
**tested** by these controls. Movers do go toward the more productive markets (residents 0.01282 ±
0.0036 at L 8, s 0; 11.3 standard errors), but they carry little: money per resident falls there
(−0.009163 ± 0.0061, −4.71), and money does not move beyond three standard errors.

**The pile is more money per resident, not more residents.** At the defaults money per resident is
0.05732 ± 0.0086 and residents 0.002818 ± 0.0015. The unemployed share is lower where productivity
is higher (−0.009121 ± 0.0017), and the price is higher than with routes closed: log price
−0.1619 ± 0.0081 against −0.2090 ± 0.013, since more spending meets the larger output.

**A standing pattern held by a backflow of wages.** At the defaults the net inflow of spending is
0.001928 ± 0.00040 and that of wages −0.001969 ± 0.00041 a month: spending flows toward the
productive markets and wages flow back, and the two nearly cancel over the window. The movers'
part is 6.588e−06 ± 7.0e−06. This is the shape design 2 expected: a standing pattern of money,
held in place by the backflow that any money difference sets off (stage 4b).

**Proportion.** x / δ is 0.3033 ± 0.082 at δ 0.1, 0.3006 ± 0.044 at 0.2 and 0.3127 ± 0.030 at 0.4;
the pairs differ by 0.0922, −0.343 and −0.720 standard errors, all within three. The pattern of
money is proportional to the wave over this range.

**The return gap stays.** At the defaults the coin return is 0.03774 ± 0.012, 9.97 standard errors
from 0. With both routes closed it is 0.004517 ± 0.013 (1.13): a market whose spending does not
change earns the same coins whatever its productivity, as design 2 says. The gap in coin returns
appears where money moves, and it is largest where most money moves (0.06603 ± 0.014 at δ 0.4).
The check measure, `coin_return_month_end_class`, gives 0.03569 ± 0.015 at the defaults (7.62); it
departs from the headline where money does not move: 0.01583 ± 0.012 with routes closed (4.05),
and 0.01459 ± 0.0095 (4.85) and 0.01961 ± 0.0100 (6.23) with movers alone at L 8 and L 32. With
movers alone at L 32 the headline also departs from 0 (0.009398 ± 0.0087, 3.41).

**Flow does not follow the return gap.** In no row is the return coefficient positive beyond three
standard errors: at the defaults it is −0.0008985 ± 0.0021 (−1.33), and over the rows it ranges
from −2.74 to 2.45 standard errors. The coefficient on last month's x is negative and beyond three
standard errors in 15 of 16 rows (−0.07591 ± 0.026 at the defaults, −9.37): money that has piled up
seeps back. The right panel of the figure shows that the return pattern is a noisy signal month by
month: single months jump far from 0, as they must when a market's wages paid are small, since the
return divides by them (**mechanical**).

**Build-up.** The left panel shows x at the defaults and with shoppers alone rising after the
switch-on and levelling off before the steady window starts at month 61; with routes closed and
with movers alone it stays near 0 (read from the figure; the trace does not print a build-up
month).

## 6. Noise against size

![sd of log spending and of log goods, with √H_S and √H_G, against the number of agents, mean over 15 runs](figures/16-noise_against_size.png)

By size, over 15 runs each (three graphs, five seeds), every market and month of the window
(2,400 market-months a run):

| agents | g | var(log S) | var(log G) | cov | var(log p) | covariance share | sd(log S) | sd(log G) | √H_S | √H_G |
|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 0.3732 ± 0.018 | 0.2683 ± 0.032 | 0.1597 ± 0.020 | 0.01996 ± 0.0068 | 0.3880 ± 0.040 | −0.1020 ± 0.029 | 0.5171 ± 0.031 | 0.3989 ± 0.025 | 0.3483 ± 0.0080 | 0.5553 ± 0.0096 |
| 1,000 | 0.3682 ± 0.025 | 0.1530 ± 0.014 | 0.08920 ± 0.0095 | 0.01332 ± 0.0036 | 0.2156 ± 0.015 | −0.1233 ± 0.030 | 0.3909 ± 0.017 | 0.2983 ± 0.015 | 0.2733 ± 0.0059 | 0.4518 ± 0.0077 |
| 2,000 | 0.3662 ± 0.019 | 0.09725 ± 0.011 | 0.05623 ± 0.0073 | 0.008547 ± 0.0033 | 0.1364 ± 0.012 | −0.1232 ± 0.040 | 0.3114 ± 0.018 | 0.2367 ± 0.015 | 0.2190 ± 0.0057 | 0.3693 ± 0.0081 |
| 4,000 | 0.3632 ± 0.022 | 0.06090 ± 0.0088 | 0.03471 ± 0.0048 | 0.005044 ± 0.0014 | 0.08552 ± 0.011 | −0.1172 ± 0.025 | 0.2462 ± 0.017 | 0.1859 ± 0.013 | 0.1762 ± 0.0060 | 0.3026 ± 0.0094 |
| 8,000 | 0.3625 ± 0.029 | 0.04511 ± 0.0070 | 0.02575 ± 0.0048 | 0.004422 ± 0.0016 | 0.06202 ± 0.0086 | −0.1407 ± 0.044 | 0.2118 ± 0.016 | 0.1598 ± 0.015 | 0.1454 ± 0.0056 | 0.2533 ± 0.010 |

**Slopes against log agents**, over the 15 runs:

| | sd(log S) | sd(log G) | √H_S | √H_G |
|---|---|---|---|---|
| slope | −0.3247 ± 0.029 | −0.3330 ± 0.039 | −0.3156 ± 0.011 | −0.2845 ± 0.015 |

**Neither side carries.** g stays between 1/3 and 2/3 at every size and drifts only from 0.3732 to
0.3625: the spending side is the larger at every size, but not by the design's margin. Spending
and goods move together in a market (cov above 0 at every size), so the covariance term lowers
var(log p): its share is −0.1020 ± 0.029 at 500 agents and lies between that and −0.1407 ± 0.044
(8,000 agents) at every size.

**Both sides fall at about the same rate**, −0.3247 and −0.3330, slower than the −0.5 expected if
the noise came only from having few agents (1/√N), as the audit found for prices (section 4.1:
−0.345 ± 0.030, the audit's). **The spenders' concentration matches its side; the firms' does
not.** √H_S falls at −0.3156 ± 0.011, within 1.77 standard errors of sd(log S) (paired, run by
run). √H_G falls at −0.2845 ± 0.015, 6.93 standard errors slower than sd(log G). So the
concentration of spenders falls with size as the spending noise does (**consistent with** the
granular argument on that side), and the goods noise falls faster than the concentration of firms
would give.

## 7. The verdicts

**The swing: fails** (stored `fails`, recomputed `fails`). The design's rule: "holds" if S1 passes
for at least 90% of the patterns tested and S2 and S3 pass; "holds where linear" if S1 passes and
S2 or S3 fails; "fails" otherwise.

- **S1 fails**: 98 of 153 classes pass, a share of 0.641 against 0.9 (section 3).
- **S2 fails** on all four graphs by the chosen readout (section 4).
- **S3 passes**: the star's onset, 0.975, is above the ring's, 0.9, and the complete graph's, 0.85
  or below.

Since S1 fails, the verdict is "fails" whatever S2 and S3 give. The rule −s (1 − μ) describes the
swing to first order on average (measured − rule 0.009198 ± 0.043 over the classes), but not
class by class within three standard errors, and it does not place the threshold within 0.05.

**Returns: 2, money follows productivity** (stored 2, recomputed 2), read at δ 0.2, L 16.

- **The control**: x with both routes closed is −0.004680 ± 0.011, −1.32 standard errors from 0:
  within three, so verdict 0 does not apply.
- **The default** (s 0.5, `mobility` 0.05): x is 0.06012 ± 0.0088, 21.5 standard errors above 0:
  verdict 2.
- **Routes**: shoppers (s 0.5, `mobility` 0) 20.6 standard errors, beyond three with the default's
  sign; movers (s 0, `mobility` 0.05) −0.0634, within three. The route is **shoppers**.
- **The return gap stays**: the return pattern at the default is 9.97 standard errors from 0.
- **Beside it**: x / δ agrees pairwise at δ 0.1, 0.2 and 0.4 (0.0922, −0.343 and −0.720 standard
  errors); flow does not follow returns at the default (−1.33).

**How R1 enters.**

- **As stored.** The control is defined on x (answer 0: "x with both routes closed beyond three
  standard errors of 0"), and x passes (−1.32). The verdict code (`transport.read_returns_verdict`)
  reads it so, and the verdict is 2.
- **Original strict reading (superseded 2026-12-12).** Answers 1 to 3 each begin "R1 holds", and R1
  (design 5) originally covered money, residents and employers. R1 failed on employers (7.62
  standard errors), which left answers 1 to 3 strictly inapplicable even though x passed.
- **Decision (2026-12-12, after the run).** R1 is narrowed to a money-transport control—money and residents must be 0
  when both routes are closed, which holds (−1.32 standard errors and 0)—and the employers effect is
  kept documented separately as a whole-unit clearing channel (`clear_market` flooring).

The cause of the employers effect is a channel within markets that moves no money between them with
both routes closed (section 2). At the defaults, with the flooring removed, x stays 23.91 standard
errors above 0, so the money result does not depend on the channel. Under the narrowed R1, verdict **2** applies;
the narrowing was made after the employers result was known.

**Noise against size: neither** (stored `neither`, recomputed `neither`; carries: neither).

- **Which side carries**: g is 0.3732, 0.3682, 0.3662, 0.3632 and 0.3625 at the five sizes, never
  above 2/3 (goods) nor below 1/3 (spending). Neither side carries.
- **How far each slope is from its candidate's**: √H_S against sd(log S), 1.77 standard errors
  (agrees); √H_G against sd(log G), 6.93 (does not).
- "Both" would need g between 1/3 and 2/3 at every size, which holds, and both candidates to
  explain their side's slope; H_G does not. So the verdict is "neither".

## 8. What this means for the audit and Gate B

Offered to the project owner, who decides the wording; limited to sections 2 to 7.

**The swing (audit 3.5).** The audit called s (1 − μ) the model's regime number, "a gain on a
delayed feedback", derived for every graph but measured on one ring. On eight graphs at s 0.25 to
0.75 the rule gets the rough size of most classes right and the sign of 147 of 153 (the 6 with the
wrong sign are at μ 0.9011 and 0.9745 on the rings), but by the design's test it fails in 55 of
153 classes, in a pattern: the swing is stronger than the rule for patterns with
small μ and weaker for patterns with large μ. The threshold comes before 1 / (1 − μ_min) on all four
graphs, by 0.85 or below on the complete graph against 1.000, and the audit's threshold for the
star (about 1.06) is replaced by 1.222 once the measured spending is used. What survives is the
order: the star breaks down later than the ring and the complete graph, as μ_min predicts. A
reading the owner may want: s (1 − μ) orders graphs by how readily their prices swing, and is a
first-order description below the threshold, but it is not, by these tests, an exact law, and the
breakdown starts before the gain reaches 1.

**Returns (Gate B, "Should returns be measured and tested directly as a driver of flow? They never
were.").** They now are, for one kind of return: productivity that differs between markets. Money
does pile up where productivity is higher, in proportion to the difference (x / δ is 0.3006 at
δ 0.2 and L 16), and only through shoppers who see the lower price; movers alone move no money.
With both routes closed the coin return does not differ between markets (1.13 standard errors);
at the defaults it is higher where productivity is higher, and the gap stays (9.97). Month to
month, net flow does not follow last month's return gap in any row; it follows the money already
piled up, back the other way. A reading the owner may want: in this model money follows price,
which productivity sets, and the return gap comes with the money that arrived rather than being a
gradient that money runs down until it closes. The original thesis's "downhill part driven by a
return potential" (`docs/foundation.md`, superseded there) is not what these runs show for
productivity returns; a standing pattern held by spending in and wages out is. Whether to reword
the thesis, and whether R1's failure on employers changes how the verdict is stated (section 7),
is the owner's decision.

**Noise against size (audit 4.1).** The audit's candidate was a few large firms. By the design's
test it is not supported: the goods side does not carry the noise, and the concentration of firms
falls more slowly than the goods noise (6.93 standard errors). The other candidate, a few rich
spenders, fits its own side's slope (1.77) but its side does not carry by the design's rule either.
Both sides of the price fall with size at about the same rate (−0.3247 and −0.3330); the granular
reading accounts for the spending side's rate and not for the goods side's. The verdict is
"neither", and the slow fall of price noise stays without a single named cause.

## 9. Limits and open questions

**From the design** (design 9):

- **Base model only**, 200 agents a market except in experiment N.
- **Productivity is the only return that differs**, and its only routes to money are shoppers and
  movers, both through price. A model where owners move capital or firms relocate could answer
  differently.
- **The coin return** counts revenue minus wages over wages; owners' own spending and wealth are
  not in it.
- **Threshold steps of 0.025** cannot separate thresholds closer than that.
- **The granular test is a comparison of slopes**, not a switch: it cannot rule out a third source
  that falls with size at the same rate.

**What the runs added:**

- **The s 0.75 classes at μ ≈ 0 sit on the S1 limit** s (1 − μ) ≤ 0.75. Their μ are of order
  ten to the −17 (1.492e−17 on the grid), so 1 − μ rounds to exactly 1 and they count; a
  slightly larger negative μ from the solver would drop them.
  A tolerance belongs in the next stage's verdict code, set before its first run.

- **R1 fails on employers** (section 2), and the employers pattern is positive in every setting of
  experiment R. The cause is the whole units of goods in clearing (`clear_market`,
  src/econostockes/market.py:24), shown by `experiments/check_r1_employers.py`; how R1 is restated
  is open (section 7).
- **Part of x at the defaults may come through the same channel**, on weak evidence: with the
  flooring removed x falls by a point estimate of 0.1347 of its value on six seeds, a paired gap
  of only 2.021 standard errors; two standard errors either side span about 0 to about 0.27 of x
  (section 2). Verdict 2 does not depend on it. The investigation estimated that about ten more
  seeds of that row would settle it (an estimate, not measured).
- **The run-to-run spread of the employers size is wider than its stored standard error**: with
  the flooring removed a part that does not follow the dial remains (5.259 standard errors over 9
  runs, not all independent, against a flat-dial null of 6 runs), not explained (section 2).
- **The readout of the onset was settled after the pilot was seen**: design 6.2 records that
  "inside the grid" was read to include 0.85 after the pilot. Under the other reading the rule
  falls to readout (c), which in these runs gives an onset on the star only.
- **S2's predictions are recomputed from measured spending**, and the star's moves from the
  design's 1.06 to 1.222 (section 2).
- **The complete graph breaks down between s 0.75 and 0.85**; the sensitivities of experiment T
  start at 0.85, so its onset is known only as a bound.
- **S1's misses follow μ** (section 3); no cause is isolated.
- **The return pattern is undefined in months when a market pays no wages** (the 212 nulls of the
  log), and jumps in months when it pays little; the flow-follows readout rests on 56 to 60 months
  per seed.
- **The month-end-class check of the coin return departs from 0** where money does not move
  (section 5), so the coin return depends on how owners whose firm ended during a month are
  counted.
- **Five seeds per threshold setting.** The onset rule needs three of five; a seed more or less can
  move an onset by one step.

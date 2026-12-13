# Founders chase returns: the pilot, and why the stage stopped

Every measured number below comes from `results/founders.json`. The pilot wrote it: `uv run
python experiments/founders.py --only pilot --out results --workers 6` at commit 0ae660b on
2026-12-12 (seed 0; full size, `quick` false; 10 runs on 6 worker processes; wall time 325.0 s,
5 min 27 s by the shell's clock, from the run's log; 1,661 s summed over the runs, 133.4 s to
194.5 s each). The pilot's outcome, that the stage stops, was recorded at commit fff1f97, in the
code (`STAGE_STOPPED`) and in a dated paragraph of the design, before anything else was built.
`results/` is git-ignored, so the command regenerates the file; the runs are deterministic.
`PYTHONPATH=. uv run python -m experiments.trace_founders --require-4c results/founders.json
results/transport_c.json` (trace script at commit 7c3c1e1) prints every number in this document
from the JSON and runs no model. It recomputes each pooled rate from the seeds' rates, the
pilot's choice from the pooled rates, and the means of the gaps, and compares the pilot's money
and coin-return patterns seed by seed with stage 4c's stored values: it checked 59 values and
found 0 mismatches.
The design is `docs/superpowers/specs/2026-12-12-founders-chase-returns-design.md`; its section
numbers are given as "design 7.0" and so on. No figures were made: the pilot writes none.

"a ± b" is the mean and the sample standard deviation over the 10 seeds; every value is defined
in every seed. A standard error is always named as one. Explanations are labelled **tested** (a
run isolates the cause), **consistent with** (not isolated) or **mechanical** (follows from the
rules). Paragraphs marked *Interpretation* are readings, not measurements.

**In short.** The pilot asked whether a would-be founder, comparing its own market's recent owner
return with one neighbour's, would point toward the more productive market often enough to be worth
building a rule on. The rule, fixed before the run, was an aim rate of at least 0.60. The best of
six signals reached 0.5387 (a 36-month window of sums). None reached 0.60, so **the stage stopped
at the pilot**: no founder rule was built and no main rows were run. The return gap across a steep
edge (window sums) is one to two hundredths of a coin per coin of wages; the spread of what a
founder sees over time is about 9 to 41 times larger, depending on the window. The pilot's
economies are stage 4c's default row, reproduced exactly in all 10 seeds.

## 1. Why this stage existed

Stage 4c (`docs/results/16-swing-returns-noise.md`, section 5) found that money piles up where
productivity is higher, through shoppers who chase lower prices, and that **the return gap stays**:
at the defaults the coin return is higher in the more productive markets, with a pattern of
0.03774 ± 0.012 (standard error 0.0038) that does not close. The textbook story says capital flows
toward higher returns until they even out, so that is the finding a reader will care about most.

But in the base model no owner can move capital anywhere. A firm sits in its owner's home market,
founding never reads returns, and the only people who move are unemployed agents without goods on
sale, who judge markets by employment and price (design 1). So "the gap stays" was close to built
in: nothing in the model could have closed it. This stage set out to give capital one route
toward returns and ask the question again.

## 2. What was planned

**Founders who move** (design 1 and 5): an agent with enough money to found a firm, and no firm,
may move to a neighbouring market whose recent owner return is higher, carrying its money, and
then found there under the existing rules. Capital moves only with the person who owns it; nothing
moves money because returns differ unless an agent decides to move by comparing what it can see.

The owner chose this route over **ownership across markets** (a firm in one market, its owner in
another, profits flowing home), which would touch hiring, clearing, records and flow accounting,
and which fits better with a later stage where regions compete on benefits and taxes (design 4).

The main runs would have added founders to settings stage 4c had measured and asked whether money
follows productivity further, and whether the return gap closes. Before any of that, the design
asked whether a founder could see the gap at all.

## 3. The pilot and the rule fixed in advance

**Why a pilot** (design 7.0). A check of stage 4c's stored series found that a single market's
monthly coin return swings far more than the gap between neighbours on the productivity wave. A
founder comparing home with one neighbour might be guessing.

**Runs.** Stage 4c's default row, unchanged: a ring of 32 markets, 200 agents a market, the
productivity dial A_i = 1 + δ cos(2π i / L) with δ 0.2 and L 16, s 0.5, `mobility` 0.05;
60 discarded months, then 300 months with the dial on, the months from 61 on (240 months) the
steady window; 10 seeds, the same seeds and draws as stage 4c. No rule was changed; a read-only
wrapper kept each market's monthly owner revenue and wages paid, drawing nothing.

**What a founder would see**, the published return R̂ of a market at the end of each month, for
windows W of 3, 12 and 36 months and two estimators:

- **window sums**: (Σ revenue − Σ wages) / Σ wages over the last W months;
- **mean of monthly ratios**: the mean of (revenue − wages) / wages over the months in the window
  with wages paid.

**The aim rate.** For each edge, each month of the steady window and each seed: does R̂ point to
the end with the higher A_i? Ties and missing values count as misses. The rate is read over the
half of the edges with the largest |A_i − A_j| (edges by a peak or a trough of the wave are nearly
flat), pooled as the mean of the seeds' rates; the rate over all edges is given beside it. A coin
toss scores 0.5.

**The rule** (design 7.0, fixed before the run): use the shortest W, and at that W the estimator
with the higher aim rate, whose aim rate is at least 0.60. If none reaches 0.60, the stage stops at
the pilot, no rule is built, and the report says the return signal is too weak for founders to
chase.

## 4. Results

### 4.1 Aim rates

Pooled aim rate, steepest half of the edges, with the sd over seeds and the standard error (all
edges in the last column of each estimator):

| W | window sums | standard error | all edges | mean of monthly ratios | standard error | all edges |
|---|---|---|---|---|---|---|
| 3 | 0.5092 ± 0.0078 | 0.0025 | 0.5067 | 0.5052 ± 0.0059 | 0.0019 | 0.5043 |
| 12 | 0.5177 ± 0.0091 | 0.0029 | 0.5128 | 0.5128 ± 0.013 | 0.0041 | 0.5106 |
| 36 | 0.5387 ± 0.017 | 0.0055 | 0.5277 | 0.5133 ± 0.023 | 0.0073 | 0.5134 |

**No rate reaches 0.60, so by the rule the stage stops** (**mechanical**: the trace recomputes the
choice from the pooled rates and finds none). The highest is window sums at W 36, 0.5387, about
11.1 standard errors short of 0.60 (computed from the printed rate and standard error). The miss
is not noise: every rate is far below the mark.

The signal is not absent either. Window sums at W 36 sit about 7.0 standard errors above a coin
toss (computed from the printed rate and standard error), and window sums beat the mean of monthly
ratios at every W. The rate rises clearly with W for window sums only; for the mean of monthly
ratios it levels off after W 12 (0.5128 to 0.5133). In plain words: a founder looking back three
years guesses right about 54 times in 100 on the steepest edges; one looking back three months,
about 51 times in 100.

### 4.2 The signal against the noise

What a founder must detect is the difference in R̂ between two neighbours. Two numbers set how
hard that is. The **gap** is the difference across an edge in R̂ averaged over the steady window,
signed toward the higher A_i: the steady difference a founder could hope to see. The **spread** is
the sd of R̂ over the months of the window, per market, averaged over markets: how far a single
reading wanders around that average.

| W | estimator | gap, steepest half | gap, all edges | spread (sd of R̂) | gap / spread (computed) |
|---|---|---|---|---|---|
| 3 | window sums | 0.02214 | 0.01415 | 0.9072 | 0.0244 |
| 12 | window sums | 0.01493 | 0.01088 | 0.2481 | 0.0602 |
| 36 | window sums | 0.01387 | 0.01023 | 0.1231 | 0.1127 |
| 3 | mean of monthly ratios | 0.08310 | 0.02393 | 2.127 | 0.0391 |
| 12 | mean of monthly ratios | 0.08410 | 0.02368 | 1.186 | 0.0709 |
| 36 | mean of monthly ratios | 0.08095 | 0.02247 | 0.6847 | 0.1182 |

A single market's monthly coin return has an sd of 3.552 on average over markets. Over the steady
window 9 market-months paid no wages at all, out of 76,800 (computed: 10 seeds × 240 months × 32
markets), so missing values play almost no part in the misses.

**In plain words.** Across a steep edge the more productive side earns, on average over twenty
years, about one or two hundredths of a coin more per coin of wages. What a founder reads in any
one month wanders by about 0.9 of a coin per coin of wages at W 3, 0.25 at W 12 and 0.12 at W 36.
Even at W 36 the steady gap is about a ninth (computed: 0.1127) of the wander of one market's
reading, and the founder compares two such readings. A longer window narrows the wander much faster
than it shrinks the gap, which is why the aim rate of window sums rises with W.

**The mean of monthly ratios is the noisier estimator.** Its spread is larger at every W, because a
month in which a market pays little in wages gives a huge ratio. Its larger mean gap is not a
stronger signal: one seed carries much of it (seed 3, 0.593 on the steepest half at every W, where
the other nine seeds lie between −0.0522 and 0.121), and its aim rate is the lower one.

**A rough check** (**consistent with**; not part of the measure fixed in advance). If a founder's
two readings were independent and normal, each with the spread above around its market's average,
the share of right guesses would be Φ(gap / (spread × √2)). For window sums that gives 0.5069,
0.5170 and 0.5318 at W 3, 12 and 36 (computed), against 0.5092, 0.5177 and 0.5387 measured. The
aim rates are about what the signal against the noise predicts. On the same rough footing, 0.60
would need a gap against the spread about 3.18 times larger than at W 36 (computed).

### 4.3 The reproduction check

The pilot's economies must be stage 4c's default row exactly, or the pilot would be measuring a
different model. The trace compares both the money pattern x and the coin-return pattern of each
seed with the values stage 4c stored in `results/transport_c.json`, requiring exact equality: all
20 values are equal (a count from the trace's checks, computed: 10 seeds × 2 patterns, with 0
mismatches; it prints the money values; seed 0's is 0.054286138904781775 in both). The pilot's
pattern sizes are stage 4c's headline: money 0.06012 ± 0.0088 (standard error 0.0028) and coin
return 0.03774 ± 0.012 (standard error 0.0038). So the gap founders saw only faintly is the very
gap stage 4c reported (**tested**, by exact equality).

## 5. What it shows

- **What was measured.** On stage 4c's default economies, a founder comparing its market's recent
  owner return with one neighbour's points toward the more productive market only slightly more
  often than chance: at best 0.5387 of the time on the steepest edges, with windows up to 36 months
  and either estimator. By the rule fixed in advance this is too weak to build a founder rule on.
  That founders of this kind aim right only slightly more often than chance, and below the 0.60
  the rule fixed in advance needed, is measured directly by the pilot (the aim rates); it is not a
  cause isolated by a run.
- **Consistent with.** The reason is the size of the gap against the noise: the gap across a steep
  edge is one to two hundredths of a coin per coin of wages, and the reading a founder sees wanders
  by about 9 to 41 times that (window sums, W 36 to W 3; computed from section 4.2); the rough
  check of section 4.2 matches the measured rates.

*Interpretation.* In this model the return differences that productivity creates are small
against the month-to-month noise, so a founder comparing past returns with one neighbour would
point the right way only slightly more often than chance. Founders of this kind could not see the
gap well enough to chase it by the rule fixed in advance, so the pilot gives no evidence either way
on whether capital chasing returns would close stage 4c's return gap: no founder moved, and a weak
lean repeated by many founders could still move some money. What the founders' weak aim means for
"the return gap stays" remains open.

## 6. What it does not show

From design 10, and from the runs:

- **Not that no signal could work.** What failed is one signal: past owners' realised coin return
  over a window, compared between two markets. A founder's own expected profit, or a different
  measure of return, was not tried.
- **Not that a longer memory would fail.** The aim rate of window sums rises with W, so a window
  longer than 36 months might cross 0.60 (the mean of monthly ratios levels off after W 12). The
  windows were fixed in advance at 3, 12 and 36, and none longer was tried; on the rough footing of
  section 4.2 the needed gain is large, but that is an estimate, not a measurement.
- **Not what other information would do.** Prices, employment, or a founder comparing more than one
  neighbour (or every market) could carry more signal. None was tried.
- **Not what founders would do if they moved anyway.** No founder rule was built, so nothing here
  measures what moving founders would do to money, the return gap or stability; the main rows
  (design 7.1) and the verdicts (design 8) were not run.

## 7. What this means for the audit, the thesis and the 4c reading

Offered to the project owner, who decides the wording.

**The 4c reading (Gate B, closed 2026-12-12).** Stage 4c's "the return gap stays" stands as
measured. This stage does not settle whether it is merely built in: the route planned to test
that, founders who move toward a higher published return, could barely see the gap, so it was not
built and nothing was measured about closing it. A reading the owner may want: *the
return gap stays; it is too small against the noise for founders comparing neighbours' past returns
to see, so whether capital chasing returns would close it, by this route or by capital owned across
markets, is untested.*

**The audit** (`docs/fluid-audit.md`, the addendum on stages 4b and 4c). A line could record that
stage 4d stopped at its pilot, with the aim rates and the signal against the noise, so that the
returns finding is not read as "capital was free to chase returns and did not".

**The thesis** (`docs/foundation.md` section 5). Nothing here changes what the thesis can claim
about flow. It adds a caution about returns: in this model the productivity return, as owners
realise it, is a weak, noisy signal for a founder comparing neighbours; the shoppers' route through
price, measured in stage 4c, is how money follows productivity here. Whether that belongs in the
thesis is the owner's decision.

## 8. Limits and the next step

- **Base model only**, one ring of 32, one wave (δ 0.2, L 16), stage 4c's default row; 10 seeds.
- **One kind of founder**: past owners' coin return, home against one neighbour, windows of 3, 12
  and 36 months, two estimators. Founding itself was not changed.
- **The aim rate is a proxy.** It measures how often a founder would point the right way, not what
  money would do if founders moved; a rate below 0.60 could still move some money if many founders
  acted. The 0.60 mark is a choice fixed in advance, not a derived threshold.
- **Whole units of goods** shape who owns firms in this model (doc 16, section 2); the owner return
  a founder sees carries that channel too, and the pilot does not separate it.

**The next step: ownership across markets**, where an owner can run a firm in another market and
profits flow home, and regions compete on benefits and taxes. It was the route set aside in design 4
and named in design 10 as the main limit of this stage; it is now the open route by which capital
could chase returns in this model.

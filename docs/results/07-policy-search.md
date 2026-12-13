# Policy search: which dial settings make the economy dynamic and efficient, and at what cost

Every measured number below comes from `results/policy_search.json`, written by
`uv run python -m experiments.policy_search --out results` (seed 0, full mode: `quick` is false;
1,880 economy runs and 40 yard-sale runs on 8 worker processes, wall time 4,349 s, stored in
`results/policy_search_timing.json`). `results/` is git-ignored, so the command regenerates it.
The figures in `docs/results/figures/` with a `07-` prefix are copies of the PNGs
`experiments/policy_search.py` writes; they can be redrawn from the saved JSON without
re-running the search (`_plot` takes the loaded result). Where a number is not a field of the
JSON but is computed from its fields, the text says "computed" and gives the method.

"a ± b" is the mean and sample standard deviation (ddof 1) over a point's seeds, as stored:
three seeds in the search, five on fresh seeds. An sd printed as 0.0000 is below 0.00005.
**No comparison in this document is paired by seed.** Every setting draws its graph and its
economy from its own key (`[0, search, phase, point]` followed by the stream, 0 for the graph and 1 for the economy, and then the seed), so two settings
with the same seed number share nothing; differences are judged against the seed sds, as the
domination rule does. Explanations are labelled **tested** (a run in this document isolates the
cause), **likely** or **consistent with** (not isolated). **Mechanical** marks a result that
follows from the model's rules rather than from the policy being searched.

## 1. Question and method

**The question.** Which settings make the economy dynamic and efficient, and what do they cost
each other? The answer sought is a trade-off frontier, not one winning setting.

**Three objectives, all maximised**, each the mean over the kept months of a run:

- **Output per head** (efficient): goods sold per agent per month.
- **Employment** (dynamic): 1 − the unemployed share.
- **Mobility over three months** (dynamic): 1 − the Spearman rank correlation of agents' money
  three months apart.

**Reported for every point, not optimised:** Gini and top-1% share of money just before the
welfare payout; median local Herfindahl index (HHI) and share of market-months above 1,800;
price volatility (per market, sd over mean of the monthly price, averaged over markets); tax
take (taxes over revenue); co-op and state shares of employment; money held by firms and the
treasury. Inequality is kept out of the objectives because the model treats it as a state
variable that policy acts on, not as a goal with an agreed direction; putting it in would hide
a value choice inside the search.

**The dials** (everything else at the stage 6 defaults; deaths always on at 1/480 a month;
returns to scale fixed at 1, since technology is not a policy):

| Dial | Range | Notes |
|---|---|---|
| Income tax rate | 0 to 0.5 | flat part |
| Progressivity | 0 to 0.4 | top rate minus flat rate, above 500 coins a month |
| Wealth tax rate | 0 to 0.02 a month | no exemption |
| Welfare target | all / unemployed | categorical; alternates by point index |
| Estate tax rate | 0 to 1 | |
| Co-op share of new firms | 0 to 1 | only in the search with co-ops |
| State share of new firms | 0 to 0.2 | |
| Bailout chance | 0 to 1 | acts only when state firms exist |

When the co-op and state shares sum to more than 1 both are scaled to sum to 1, and no
capitalist firm is founded (`weights_scaled`). **Two searches** were run side by side, one with
the co-op dial and one without, because co-ops' advantages in this model are largely built into
their rules (stage 6).

**Steps.**

1. **Known answer** (section 2): the same sampling code applied to the stage 1 yard-sale model,
   to see whether it locates the oligarchy threshold ζ/χ = 1.
2. **Sample**: 200 Latin-hypercube points per search over the continuous dials, 3 seeds each
   (seeds 1, 2, 3), 1,000 agents, 10 markets on a random graph of density 0.3, 15 years with
   the first 5 discarded.
3. **Sensitivity** (section 3): for each objective and continuous dial, the Spearman correlation
   with the seed-mean objective over the 200 sample points, and the standardised regression
   coefficient (SRC) of a joint linear fit. The seed spread is the sd of the Spearman correlation
   over three fits, one per seed's values. The welfare target is reported as group means.
4. **Frontier**: the points of the sample that no other point dominates; then 100 refinement
   points per search, each started from a frontier point (cycling through them) with every
   continuous dial moved by a normal step of sd 10% of its range, clipped, welfare target kept;
   then the frontier of sample and refinement together.
5. **Fresh seeds**: every frontier point re-run at 2,000 agents for 25 years (5 discarded) on
   five new seeds (100 to 104); the frontier of those runs alone decides which points keep their
   place.
6. **Changed definitions** (section 6): the fresh-seed frontier recomputed with mobility over
   one and over six months.

**Domination with noise.** A setting dominates another if, on every objective, it is no worse
than the other by more than the larger of the two seed sds, and on at least one objective it
is better by more than that. The frontier is the set of points **not dominated beyond seed
noise**. It is not a strict Pareto set: a point can sit on it although another point is slightly
better on everything, if the gaps are inside the noise. The relation is also not transitive (a
can dominate b, and b c, without a dominating c), so the frontier depends on which points are
compared, not only on how good each is. It can also close into rings (a dominates b, b c, and c
a): the sampled and the refined candidates of each search below hold 3 to 8 such rings, the
fresh-seed points none. A point that only its own ring dominates stays off the frontier; if the
rule left no point at all, the rings that no point outside them dominates would be the frontier
(a guard in `search.frontier`, added after the outside review of 2026-12-09, that none of the
frontiers below reaches). Trust in this code rests on the unit tests of the
sampling, domination and frontier functions (`tests/test_search.py`), not on the known-answer
check, which failed (section 2).

## 2. Known answer: the check failed under both methods

![Largest agent's share against ζ/χ for the 40 yard-sale samples, with the pass range, the 0.05 threshold and the two-piece fit](figures/07-known_answer.png)

**Setup.** 40 Latin-hypercube samples of ζ/χ in (0.25, 4), χ = 0.05, 200 agents, simulated time
400 per run, stage 1's time-step rule, one run per sample. The measured quantity is the largest
agent's share of total wealth (the oligarch's share). The literature has it at 0 up to ζ/χ = 1
and 1 − χ/ζ above. The check passes if the method places the transition in [1.0, 1.25].

| Method | Rule | Estimate | Passed |
|---|---|---|---|
| Threshold (fixed before the run) | first sampled ratio with share above 0.05 | 0.310 (the lowest sample already exceeds 0.05: `found_between` [none, 0.310]) | **no** |
| Change point (chosen after the first failed) | continuous two-piece least-squares fit, flat then linear, breakpoint on a grid of 0.01 | breakpoint 0.540 (level 0.081, slope 0.227) | **no** |

**Why the threshold method failed: a finite-size floor.** At 200 agents the richest agent holds
far more than the average share of 0.005 from fluctuations alone. The 9 samples at ratios 0.310
to 1.051 hold 0.072 to 0.105 of all wealth, above the 0.05 threshold at every ratio, so "first
ratio above 0.05" returns the lowest sample. Stage 1 saw the same floor at 200 agents (0.05 to
0.11 at ζ/χ ≤ 1, `01-baselines.md`). The threshold was set without allowing for it.

**Why the change-point method failed: the curve saturates.** The change-point fit was added
after the threshold method failed, having seen the floor; it is therefore a weaker check than
one fixed in advance. It failed too. Above the transition the share does not rise along a
straight line: it climbs steeply from about 0.10 near ratio 1 and flattens near 0.75 by ratio 4
(0.746 at 3.940). One straight piece over (0.25, 4) fits that concave curve badly, and the
least-squares breakpoint moves down to 0.540, before the transition.

**What the samples show, read after the fact.** The share stays between 0.072 and 0.105 up to
ratio 1.051 and is 0.157 at 1.181, the next sample; from 1.25 up the 30 samples lie within 0.012
of the literature value 1 − χ/ζ on average (computed: mean absolute difference), the largest
gap being one sample at 1.455 (0.185 against 0.313). This reading is consistent with a
transition near ratio 1 and with the stage 1 curve, but it is a description, not a check: no
third detection method was tried, because choosing a method after two failures would be tuning
the check until it passes.

**Consequence.** The search machinery has no passed known-answer test. Its correctness rests on
the exact unit tests of the sampling, domination and frontier code. The known-answer problem was
in the detection rules, not in the sampling: the Latin-hypercube sample covered (0.25, 4) as
intended (Spearman correlation of share with ratio 0.998).

The `method_note` stored in the results JSON says the share "saturates near 0.75 by ratio 3";
its wording was corrected in the code after the run. The share rises toward 0.75 by ratio 4
(at ratios 2.9 to 3.2 it is 0.65 to 0.68).

## 3. Which dials matter

![Spearman correlation of each objective with each dial, both searches, with sd over seeds](figures/07-sensitivity.png)

Cells: Spearman correlation ± its sd over the three single-seed fits (SRC in brackets). The
last row gives the spread of the 200 point means and the mean seed sd of a point, to show how
much there is to explain. The two welfare targets are pooled in these correlations; they are
split out in the second table of each search. All dials were usable (none constant).

### With co-ops

| Dial | Output per head | Employment | Mobility (3 months) |
|---|---|---|---|
| income tax | −0.23 ± 0.01 (−0.24) | +0.18 ± 0.00 (+0.17) | −0.10 ± 0.01 (−0.35) |
| progressivity | +0.01 ± 0.01 (+0.00) | −0.12 ± 0.01 (−0.01) | +0.04 ± 0.03 (+0.02) |
| wealth tax | −0.06 ± 0.01 (+0.01) | +0.07 ± 0.01 (+0.11) | +0.22 ± 0.01 (+0.15) |
| estate tax | −0.09 ± 0.01 (+0.05) | −0.04 ± 0.02 (+0.03) | +0.04 ± 0.02 (−0.01) |
| state share | +0.00 ± 0.01 (−0.00) | +0.06 ± 0.01 (+0.03) | +0.00 ± 0.02 (+0.02) |
| bailout chance | −0.20 ± 0.01 (−0.21) | +0.08 ± 0.01 (+0.05) | −0.07 ± 0.01 (−0.07) |
| co-op share | +0.71 ± 0.00 (+0.51) | +0.88 ± 0.00 (+0.85) | −0.31 ± 0.02 (−0.23) |
| sd of point means; mean seed sd | 0.0059; 0.0004 | 0.0077; 0.0011 | 0.0260; 0.0037 |

| Welfare target | Points | Output per head | Employment | Mobility (3 months) |
|---|---|---|---|---|
| all | 100 | 0.9972 ± 0.0029 | 0.9414 ± 0.0050 | 0.8674 ± 0.0075 |
| unemployed | 100 | 0.9930 ± 0.0072 | 0.9480 ± 0.0086 | 0.8295 ± 0.0239 |
| unemployed − all (computed; ± standard error) | | −0.0042 ± 0.0008 | +0.0066 ± 0.0010 | −0.0379 ± 0.0025 |

In the welfare-target table "±" is the sd of the point means within the group; the last row is
the difference of group means with its standard error (computed: √(sd₁²/n₁ + sd₂²/n₂)).

The co-op share dominates output and employment. The spread it acts on is small: across the 200
points output per head varies with an sd of only 0.0059 and employment 0.0077, because almost
every sampled economy is a co-op economy (section 5). Mobility varies more (sd 0.0260), and the
welfare target is its largest single lever: paying welfare to the unemployed only lowers
three-month mobility by 0.0379 ± 0.0025, more than one sd of the point means. The wealth tax
raises mobility (+0.22); the income tax and the bailout chance lower output (−0.23, −0.20). For
mobility the income tax's Spearman correlation (−0.10) and SRC (−0.35) disagree; likely the
joint fit separates it from the co-op share and the welfare target, which the marginal rank
correlation does not, but this was not isolated. Progressivity, estate tax and state share stay
within ±0.12 on every objective.

### Without co-ops

| Dial | Output per head | Employment | Mobility (3 months) |
|---|---|---|---|
| income tax | −0.74 ± 0.00 (−0.69) | −0.32 ± 0.02 (−0.16) | +0.77 ± 0.01 (+0.51) |
| progressivity | +0.05 ± 0.01 (−0.02) | −0.09 ± 0.02 (−0.03) | −0.23 ± 0.01 (−0.11) |
| wealth tax | −0.18 ± 0.01 (−0.13) | +0.12 ± 0.00 (+0.07) | +0.15 ± 0.02 (+0.09) |
| estate tax | −0.01 ± 0.01 (+0.04) | +0.03 ± 0.02 (−0.05) | +0.06 ± 0.02 (+0.03) |
| state share | −0.21 ± 0.00 (−0.23) | −0.13 ± 0.01 (−0.01) | +0.22 ± 0.02 (+0.22) |
| bailout chance | −0.49 ± 0.00 (−0.46) | +0.42 ± 0.03 (+0.47) | +0.24 ± 0.02 (+0.30) |
| sd of point means; mean seed sd | 0.0376; 0.0033 | 0.0244; 0.0032 | 0.0255; 0.0041 |

| Welfare target | Points | Output per head | Employment | Mobility (3 months) |
|---|---|---|---|---|
| all | 100 | 0.7794 ± 0.0358 | 0.7231 ± 0.0204 | 0.6912 ± 0.0136 |
| unemployed | 100 | 0.7602 ± 0.0370 | 0.7378 ± 0.0260 | 0.7099 ± 0.0307 |
| unemployed − all (computed; ± standard error) | | −0.0192 ± 0.0052 | +0.0147 ± 0.0033 | +0.0187 ± 0.0034 |

Two dials do most of the work. **The income tax** trades output against mobility: Spearman
−0.74 with output and +0.77 with mobility. **The bailout chance** lowers output (−0.49) and
raises employment (+0.42) and mobility (+0.24); section 5 shows that the employment gain comes
with state firms taking over employment when the chance is near 1. The state share acts in the
same direction as the bailout chance but more weakly; the wealth tax mildly lowers output; the
estate tax does nothing visible (|Spearman| below 0.07). Paying welfare to the unemployed only
lowers output and raises employment and mobility, each by less than the sd of all 200 point means
(last row of the dial table). The
welfare target moves mobility in opposite directions in the two searches (−0.0379 with co-ops,
+0.0187 without); why was not examined.

The sd of the Spearman correlations over seeds is at most 0.033 in both searches, so the rank
order of the dials does not depend on the seed. Because the two welfare targets are pooled in
the correlations, a dial whose effect differs by target would show its average effect only;
with the target alternating by index and independent of the Latin hypercube, the pooling likely
adds scatter rather than bias, but per-target fits were not run.

## 4. The frontiers

![Sampled and refinement points with the frontier, on each pair of objectives, both searches](figures/07-frontier_pairs.png)

Search sizes: with co-ops, 11 points of the 200-point sample were not dominated; after 100
refinement points, 9 points of the 300 remained, **all 9 from refinement**. Without co-ops, 14
sample points were not dominated initially; 7 of the 300 remained, **6 from refinement and 1
from the sample**. Refinement therefore changed the frontier substantially in both searches.

Below, the search columns are the 3-seed runs at 1,000 agents for 15 years; the fresh columns
are the 5-seed runs at 2,000 agents for 25 years. The fresh runs differ in seeds **and** in size
and length, so a shift between the two mixes noise with a size effect. In both searches the
fresh means lie close to the search means: the largest absolute shift is 0.0018 in output,
0.0020 in employment and 0.0037 in mobility with co-ops, and 0.0051, 0.0081 and 0.0045 without
(computed).

![Frontier points on fresh seeds against their search runs, per objective](figures/07-fresh_stability.png)

### With co-ops: 7 of 9 points kept their place on fresh seeds

| Point | Source | Kept | Welfare | Income tax | Progressivity | Wealth tax | Estate tax | State share | Bailout chance | Co-op share |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | refinement 11 (from sample 5) | yes | unemployed | 0.038 | 0.101 | 0.0200 | 0.559 | 0.194 | 0.068 | 0.843 |
| 1 | refinement 15 (from sample 41) | yes | unemployed | 0.380 | 0.128 | 0.0143 | 0.439 | 0.063 | 0.969 | 0.944 |
| 2 | refinement 21 (from sample 190) | **no** | all | 0.433 | 0.301 | 0.0192 | 0.732 | 0.190 | 0.437 | 0.936 |
| 3 | refinement 72 (from sample 51) | yes | unemployed | 0.078 | 0.322 | 0.0187 | 0.909 | 0.076 | 0.290 | 0.977 |
| 4 | refinement 75 (from sample 141) | yes | unemployed | 0.327 | 0.250 | 0.0098 | 1.000 | 0.023 | 0.812 | 1.000 |
| 5 | refinement 76 (from sample 190) | **no** | all | 0.461 | 0.286 | 0.0192 | 0.562 | 0.200 | 0.491 | 0.813 |
| 6 | refinement 87 (from sample 190) | yes | all | 0.500 | 0.246 | 0.0194 | 0.493 | 0.178 | 0.105 | 0.949 |
| 7 | refinement 93 (from sample 49) | yes | unemployed | 0.215 | 0.158 | 0.0178 | 0.203 | 0.094 | 0.009 | 0.884 |
| 8 | refinement 98 (from sample 190) | yes | all | 0.500 | 0.273 | 0.0199 | 0.577 | 0.143 | 0.370 | 0.957 |

| Point | Output per head, search | fresh | Employment, search | fresh | Mobility (3 m), search | fresh |
|---|---|---|---|---|---|---|
| 0 | 0.9993 ± 0.0001 | 0.9995 ± 0.0000 | 0.9519 ± 0.0014 | 0.9512 ± 0.0006 | 0.8576 ± 0.0042 | 0.8576 ± 0.0022 |
| 1 | 0.9942 ± 0.0002 | 0.9960 ± 0.0004 | 0.9632 ± 0.0007 | 0.9628 ± 0.0014 | 0.8067 ± 0.0071 | 0.8067 ± 0.0018 |
| 2 | 0.9993 ± 0.0001 | 0.9992 ± 0.0000 | 0.9493 ± 0.0006 | 0.9475 ± 0.0005 | 0.8749 ± 0.0060 | 0.8757 ± 0.0015 |
| 3 | 0.9996 ± 0.0001 | 0.9996 ± 0.0000 | 0.9546 ± 0.0011 | 0.9543 ± 0.0014 | 0.8466 ± 0.0032 | 0.8479 ± 0.0017 |
| 4 | 0.9991 ± 0.0003 | 0.9995 ± 0.0000 | 0.9611 ± 0.0011 | 0.9599 ± 0.0013 | 0.8151 ± 0.0016 | 0.8128 ± 0.0025 |
| 5 | 0.9992 ± 0.0002 | 0.9993 ± 0.0001 | 0.9486 ± 0.0023 | 0.9474 ± 0.0008 | 0.8797 ± 0.0073 | 0.8760 ± 0.0019 |
| 6 | 0.9993 ± 0.0001 | 0.9994 ± 0.0000 | 0.9498 ± 0.0010 | 0.9478 ± 0.0007 | 0.8768 ± 0.0025 | 0.8782 ± 0.0021 |
| 7 | 0.9991 ± 0.0001 | 0.9994 ± 0.0001 | 0.9588 ± 0.0008 | 0.9591 ± 0.0008 | 0.8285 ± 0.0092 | 0.8258 ± 0.0026 |
| 8 | 0.9994 ± 0.0001 | 0.9994 ± 0.0000 | 0.9493 ± 0.0009 | 0.9480 ± 0.0006 | 0.8740 ± 0.0039 | 0.8766 ± 0.0018 |

Costs on fresh seeds (Gini and top-1% before the payout; HHI share is the share of market-months
above 1,800; tax take is taxes over revenue):

| Point | Gini | Top 1% | Median HHI | HHI > 1,800 | Price volatility | Tax take | Co-op share of employment |
|---|---|---|---|---|---|---|---|
| 0 | 0.311 ± 0.001 | 0.033 ± 0.000 | 451 ± 67 | 0.026 ± 0.025 | 0.142 ± 0.003 | 0.062 ± 0.000 | 0.999 ± 0.000 |
| 1 | 0.455 ± 0.003 | 0.091 ± 0.002 | 234 ± 18 | 0.003 ± 0.005 | 0.186 ± 0.003 | 0.391 ± 0.001 | 0.983 ± 0.002 |
| 2 | 0.350 ± 0.001 | 0.036 ± 0.000 | 590 ± 64 | 0.093 ± 0.053 | 0.140 ± 0.005 | 0.442 ± 0.000 | 0.999 ± 0.000 |
| 3 | 0.324 ± 0.001 | 0.036 ± 0.000 | 367 ± 34 | 0.010 ± 0.011 | 0.142 ± 0.001 | 0.098 ± 0.000 | 1.000 ± 0.000 |
| 4 | 0.431 ± 0.002 | 0.078 ± 0.001 | 260 ± 21 | 0.003 ± 0.002 | 0.175 ± 0.004 | 0.331 ± 0.000 | 0.999 ± 0.000 |
| 5 | 0.354 ± 0.001 | 0.037 ± 0.000 | 655 ± 116 | 0.095 ± 0.033 | 0.140 ± 0.003 | 0.474 ± 0.000 | 0.999 ± 0.000 |
| 6 | 0.361 ± 0.000 | 0.037 ± 0.000 | 650 ± 60 | 0.095 ± 0.050 | 0.136 ± 0.002 | 0.517 ± 0.000 | 1.000 ± 0.000 |
| 7 | 0.379 ± 0.002 | 0.057 ± 0.001 | 272 ± 21 | 0.001 ± 0.001 | 0.155 ± 0.005 | 0.234 ± 0.000 | 0.999 ± 0.000 |
| 8 | 0.360 ± 0.001 | 0.037 ± 0.000 | 611 ± 52 | 0.094 ± 0.044 | 0.139 ± 0.001 | 0.518 ± 0.000 | 1.000 ± 0.000 |

**What moves along it.** The co-op share is 0.84 to 1 at every kept point, and in 8 of the 9
points the co-op and state shares together exceed 1, so no capitalist firm is founded; co-ops
hold 0.983 to 0.9997 of employment. Output per head is 0.996 to 0.9996 everywhere, so this
frontier is in practice a trade-off between **employment and mobility** only. At one end, points
1 and 4 (welfare to the unemployed, income tax 0.33 to 0.38, bailout chance 0.81 to 0.97) give
the highest employment, 0.9628 ± 0.0014 and 0.9599 ± 0.0013, with the lowest mobility,
0.8067 ± 0.0018 and 0.8128 ± 0.0025, and the highest inequality on this frontier (Gini 0.455 and
0.431, top 1% 0.091 and 0.078). At the other end, points 6 and 8 (welfare to all, income tax
0.5, wealth tax near its 0.02 cap) give mobility 0.8782 ± 0.0021 and 0.8766 ± 0.0018 with
employment 0.9478 and 0.9480, Gini 0.36, and the highest concentration among the kept points
(median HHI 650 and 611,
about 0.09 of market-months above 1,800). Points 0, 3 and 7 (welfare to the unemployed, low or
moderate income tax) lie between; points 0 and 3 have the two lowest Gini values, 0.311 and
0.324, and point 7 has 0.379. The ordering by
welfare target matches the sensitivity result (paying the unemployed only lowers mobility), but
along the frontier several dials change at once, so which dial moves which objective along it
was not isolated.

**Points lost on fresh seeds.** Points 2 and 5 are no longer on the fresh-seed frontier; on
fresh seeds both are dominated by points 6 and 8 (checked with the domination function on the
stored fresh means and sds). All four come from refinement around the same sample point (190),
all have welfare to all and income tax 0.43 to 0.5, and their objectives differ by little:
point 2 against point 8, for example, is 0.00013 lower in output per head, where the larger seed
sd is 0.00005, and inside the seed sd on employment and mobility (computed). Output per head has
fresh-seed sds near 0.00003 to 0.0004 in this search, so output gaps of about a ten-thousandth
count as "beyond noise" here; the loss of points 2 and 5 is a decision among near-duplicates on
differences that small, not a sign that the high-mobility end of the frontier is unstable.

### Without co-ops: 7 of 7 points kept their place on fresh seeds

| Point | Source | Kept | Welfare | Income tax | Progressivity | Wealth tax | Estate tax | State share | Bailout chance |
|---|---|---|---|---|---|---|---|---|---|
| 0 | sample 159 | yes | unemployed | 0.109 | 0.169 | 0.0018 | 0.663 | 0.022 | 0.921 |
| 1 | refinement 0 (from sample 0) | yes | all | 0.500 | 0.094 | 0.0086 | 0.922 | 0.000 | 0.427 |
| 2 | refinement 22 (from sample 106) | yes | all | 0.425 | 0.002 | 0.0168 | 1.000 | 0.095 | 0.000 |
| 3 | refinement 39 (from sample 160) | yes | all | 0.000 | 0.283 | 0.0054 | 0.000 | 0.059 | 0.986 |
| 4 | refinement 58 (from sample 37) | yes | unemployed | 0.386 | 0.286 | 0.0018 | 0.491 | 0.169 | 1.000 |
| 5 | refinement 67 (from sample 160) | yes | all | 0.019 | 0.202 | 0.0032 | 0.180 | 0.055 | 0.946 |
| 6 | refinement 93 (from sample 155) | yes | unemployed | 0.000 | 0.132 | 0.0159 | 0.022 | 0.200 | 0.213 |

| Point | Output per head, search | fresh | Employment, search | fresh | Mobility (3 m), search | fresh |
|---|---|---|---|---|---|---|
| 0 | 0.7926 ± 0.0050 | 0.7931 ± 0.0020 | 0.7448 ± 0.0094 | 0.7367 ± 0.0016 | 0.6926 ± 0.0034 | 0.6923 ± 0.0018 |
| 1 | 0.7704 ± 0.0028 | 0.7680 ± 0.0027 | 0.7203 ± 0.0025 | 0.7192 ± 0.0014 | 0.7149 ± 0.0028 | 0.7141 ± 0.0009 |
| 2 | 0.7763 ± 0.0027 | 0.7742 ± 0.0017 | 0.7081 ± 0.0065 | 0.7072 ± 0.0009 | 0.7162 ± 0.0053 | 0.7120 ± 0.0022 |
| 3 | 0.8071 ± 0.0102 | 0.8028 ± 0.0036 | 0.7485 ± 0.0051 | 0.7469 ± 0.0032 | 0.6583 ± 0.0044 | 0.6538 ± 0.0026 |
| 4 | 0.7461 ± 0.0014 | 0.7410 ± 0.0018 | 0.9242 ± 0.0016 | 0.9184 ± 0.0029 | 0.8293 ± 0.0062 | 0.8329 ± 0.0038 |
| 5 | 0.7874 ± 0.0089 | 0.7915 ± 0.0051 | 0.7681 ± 0.0087 | 0.7613 ± 0.0006 | 0.6626 ± 0.0088 | 0.6614 ± 0.0047 |
| 6 | 0.8279 ± 0.0046 | 0.8290 ± 0.0031 | 0.7325 ± 0.0034 | 0.7303 ± 0.0029 | 0.6928 ± 0.0078 | 0.6930 ± 0.0036 |

| Point | Gini | Top 1% | Median HHI | HHI > 1,800 | Price volatility | Tax take | State share of employment |
|---|---|---|---|---|---|---|---|
| 0 | 0.668 ± 0.002 | 0.189 ± 0.005 | 828 ± 45 | 0.111 ± 0.015 | 0.289 ± 0.011 | 0.145 ± 0.001 | 0.176 ± 0.010 |
| 1 | 0.564 ± 0.003 | 0.113 ± 0.004 | 503 ± 19 | 0.012 ± 0.008 | 0.204 ± 0.010 | 0.572 ± 0.001 | 0.000 ± 0.000 |
| 2 | 0.589 ± 0.002 | 0.137 ± 0.005 | 571 ± 33 | 0.027 ± 0.008 | 0.230 ± 0.012 | 0.494 ± 0.000 | 0.020 ± 0.000 |
| 3 | 0.698 ± 0.003 | 0.205 ± 0.008 | 918 ± 87 | 0.141 ± 0.048 | 0.309 ± 0.019 | 0.043 ± 0.002 | 0.231 ± 0.010 |
| 4 | 0.495 ± 0.001 | 0.051 ± 0.000 | 489 ± 12 | 0.000 ± 0.000 | 0.159 ± 0.004 | 0.569 ± 0.001 | 0.980 ± 0.001 |
| 5 | 0.686 ± 0.002 | 0.201 ± 0.005 | 965 ± 80 | 0.173 ± 0.048 | 0.302 ± 0.013 | 0.042 ± 0.001 | 0.345 ± 0.011 |
| 6 | 0.706 ± 0.003 | 0.235 ± 0.008 | 976 ± 51 | 0.175 ± 0.028 | 0.343 ± 0.022 | 0.052 ± 0.001 | 0.046 ± 0.001 |

**What moves along it.** The frontier spans every dial's whole range (income tax 0 to 0.5,
estate tax 0 to 1, state share 0 to 0.2, bailout chance 0 to 1, both welfare targets) and three
kinds of setting:

- **Low income tax** (points 3, 5, 6: income tax 0 to 0.019) gives the highest output,
  0.7915 to 0.8290, with the lowest mobility, 0.6538 to 0.6930. It costs the most inequality,
  concentration and price volatility on this frontier: Gini 0.686 to 0.706, top 1% 0.201 to
  0.235, median HHI 918 to 976 with 0.14 to 0.18 of market-months above 1,800, price
  volatility 0.30 to 0.34. Point 0 (income tax 0.109) is close to this group.
- **High income tax** (points 1 and 2: 0.425 and 0.5, welfare to all) gives mobility 0.7141 and
  0.7120 at output 0.7680 and 0.7742, the lowest employment on the frontier (0.7192, 0.7072),
  and lower costs: Gini 0.564 and 0.589, median HHI 503 and 571, price volatility 0.20 and 0.23.
- **A state economy with full bailouts** (point 4: bailout chance 1.0, state share 0.169,
  welfare to the unemployed) gives by far the highest employment, 0.9184 ± 0.0029, and the
  highest mobility, 0.8329 ± 0.0038, at the lowest output, 0.7410 ± 0.0018, with the lowest
  Gini (0.495), top 1% (0.051) and price volatility (0.159) and no market-month above HHI
  1,800. State firms hold 0.980 of employment there. Section 5 labels this end.

Across the low- and high-tax groups the income tax does what the sensitivity predicts: output
against mobility, with inequality and concentration falling as mobility rises. All 7 points
kept their place on fresh seeds; the largest fresh-minus-search shift is 0.0081 in employment
(point 0), above that point's fresh sd but inside its search sd of 0.0094.

![Gini and median HHI of the frontier points against each objective, fresh seeds, both searches](figures/07-frontier_costs.png)

## 5. With against without co-ops

**The co-op dial is close to a switch, and mechanical.** In the 300 points with co-ops (sample
and refinement), the single point with a co-op share of exactly 0 (a refinement step clipped at
the bound) has co-ops at 0 of employment and output 0.7650 ± 0.0018, employment 0.7111 ±
0.0021, mobility 0.7143 ± 0.0027, values of the no-co-op search. Every point with any positive
co-op share has co-ops at 0.825 or more of employment, even at a share of 0.0043 of new firms
(co-ops 0.914 of employment); output per head is then 0.953 or more (computed from the stored
means). Stage 6 (`06-systems.md`, co-op preset) measured co-ops ending at 0.0065 a month against
0.2281 for capitalist firms:
co-ops almost never close, while capitalist firms churn, so co-ops accumulate the workforce
whatever share of new firms they are given. That a small founding share becomes a co-op economy
is therefore **likely** a consequence of the survival rules (consistent with stage 6), not of
the policy dials.

![Co-op share of employment against the co-op founding share; state share of employment against the bailout chance without co-ops; colour shows employment](figures/07-takeover.png)

**Output per head saturates near 1 with co-ops (mechanical).** Every co-op member produces, and
nearly every agent works in a co-op, so output per head sits at 0.996 to 0.9996 on the co-op
frontier and differences in it are of a few ten-thousandths. This is rule-driven. The fresh-seed
co-op frontier (co-op share 0.84 or more) is a consequence of the same rules: the dial values on it
show where the co-op rules saturate, not a policy finding.

**Against the no-co-op search.** Every one of the 7 no-co-op frontier points is dominated beyond
seed noise by at least 6 of the 9 co-op frontier points on fresh seeds, and the frontier of the
16 fresh points pooled is exactly the 7 kept co-op points (computed with the domination
function). The co-op frontier has output per head 0.996 to 0.9996 against 0.741 to 0.829
without, employment 0.948 to 0.963 against 0.707 to 0.918, and mobility 0.807 to 0.878 against
0.654 to 0.833 (fresh-seed frontier ranges as stored). It also has lower Gini (0.311 to 0.455
against 0.495 to 0.706), lower top-1% shares (0.033 to 0.091 against 0.051 to 0.235), lower
median HHI (234 to 650 against 489 to 976) and lower price volatility (0.136 to 0.186 against
0.159 to 0.343). None of this is a policy finding: it restates stage 6's result that co-ops in
this model employ more and spread income more evenly, largely through their rules (no firing,
equal shares, near-zero exit). What the co-op search adds as a policy finding is narrower:
**within a co-op economy, the welfare target, the income tax and the wealth tax still move the
employment–mobility trade-off and inequality** (sections 3 and 4).

**The state economy at the no-co-op frontier's high-employment end is likely mechanical too.**
Without co-ops, all 10 sample and refinement points with employment above 0.85 have a bailout
chance of 0.99 or more and state firms at 0.897 to 0.982 of employment (computed). With a
bailout chance between 0.9 and 0.99 (and a state share above 0.02) state firms hold 0.627 of
employment on average and employment reaches at most 0.828; with a bailout chance below 0.5
(same state-share condition), employment is at most 0.736. This is
consistent with stage 6: bailed-out state firms rarely close, capitalist firms churn, and state
firms absorb the workforce once bailouts are close to certain. The employment of point 4 is
therefore likely a property of the soft-budget and exit rules rather than of the tax settings
around it. Stage 6 also found that unpaid state staff count as employed in a pure state economy;
whether that inflates point 4's employment was not checked here.

## 6. Robustness to definitions

**Mobility over one and six months did not change the frontier.** With mobility over one month
or over six months in place of three months, the fresh-seed frontier of each search is the same
set of points as with three months: the 7 kept points with co-ops and all 7 without; nothing
added, nothing dropped. The mobility values differ in level (with co-ops 0.436 to 0.519 over one
month and 0.944 to 0.979 over six; without co-ops 0.333 to 0.467 and 0.827 to 0.957) but rank
the points almost the same way: the Spearman correlation of the one-month and three-month
means over all fresh-seed runs (9 points with co-ops, 7 without) is 0.98 with co-ops and 0.96 without, and of
the six-month and three-month means 0.95 and 1.00 (computed). The changed lag is close to a
monotone relabelling of the same quantity here, so this does not count as evidence that the
frontier is robust to the definition of dynamism; it shows only that the choice of lag between
one and six months does not matter for these points.

**Not done.** The design also asked for the frontier with employment replaced by unemployment
duration. That variant was not built, so how the frontier depends on the definition of
employment is untested.

## 7. What this answers

The original question was which settings make the economy dynamic and efficient, and what they
cost each other. As far as these runs go:

- **There is no single setting to report.** Both searches end in a set of settings none of which
  is beaten by another beyond seed noise, and each favours a different objective.
- **Without co-ops, the efficiency–dynamism trade-off is real and runs mainly through the income
  tax.** Low income tax gives the highest output per head (up to 0.829) with the lowest
  three-month mobility (down to 0.654), and costs the most inequality (Gini up to 0.706),
  concentration (median HHI up to 976) and price volatility (up to 0.343). High income tax with
  welfare to all gives more mobility (about 0.71) and less inequality and concentration at
  2 to 6 hundredths less output. On the frontier, employment above 0.77 appears only at point 4
  (bailout 1.0, state firms 0.980 of employment), at the lowest output on the frontier; across
  all points of the no-co-op search, employment above 0.85 needs a bailout chance of 0.99 or
  more. That end is likely mechanical (section 5).
- **Along the no-co-op frontier, higher mobility comes with less inequality.** Along the no-co-op
  frontier, Gini, top-1% share and concentration fall as mobility rises; output is what is given
  up. With co-ops, inequality rises toward the high-employment end (Gini 0.455 at point 1)
  rather than toward either extreme of mobility. This describes the frontier points only; it is
  not a causal claim about any one dial.
- **With co-ops, all three objectives are higher and the costs lower, but mechanically.** The
  co-op economy reaches near-full output per head and employment because of co-op rules; within
  it a smaller trade-off remains between employment (up to 0.963) and mobility (up to 0.878),
  consistent with the sensitivity study (section 3): the welfare target, income
  tax and wealth tax.
- **Some dials barely matter for the objectives.** The estate tax shows no effect in either
  search (|Spearman| at most 0.094), and progressivity little (at most 0.23 in absolute value).

## 8. Limits and open questions

**Limits.**

- **The known-answer check failed** under both of its methods (section 2), and the second method
  was chosen after the first had failed. The machinery's correctness rests on unit tests of its
  parts, not on a recovered known answer.
- **The frontier is noise-aware, not strict**, and domination with a noise tolerance is not
  transitive. With 3 seeds per point in the search, the sds that set the tolerance are
  themselves uncertain. Where an objective is nearly constant (co-op output per head, sds of a
  few hundred-thousandths), gaps of a ten-thousandth decide domination (section 4).
- **No comparison is paired by seed**: every setting has its own random streams.
- **The fresh-seed check changes size and length as well as seeds** (2,000 agents for 25 years
  against 1,000 for 15). Kept points survived both changes together; the two were not separated.
- **Sampling can miss narrow regions.** 300 points per search in 6 or 7 continuous dials;
  15 of the 16 final frontier points came from refinement rather than the sample, which suggests
  the sample alone was too sparse to settle the frontier. Refinement was itself uneven: with
  co-ops the first of the 11 base points served 10 times and the others 9; without co-ops the
  first 2 of the 14 served 8 times and the others 7.
- **The sensitivity correlations pool the two welfare targets** and are marginal (Spearman) or
  linear (SRC); interactions, such as between the co-op share and the welfare target, are not
  measured.
- **The model's rules carry several results**: co-op survival and output (section 5), state firm
  survival under bailouts (section 5), Wright's capitalist firm churn of 0.2281 a month inherited
  from stage 6, one good, no inflation, static settings only.
- **Changed definitions were thin**: only the mobility lag, which turned out to rank the points
  almost identically; the unemployment-duration variant was not built.

**Open questions.**

1. **A known-answer check fixed before running**, with a floor correction for 200 agents or a
   fit to the shape 1 − χ/ζ, run on a fresh sample; or a larger yard-sale population where the
   floor falls below the threshold.
2. **The search without the mechanical regimes**: the co-op dial capped well below the takeover
   point, and the bailout chance capped below 0.9, to see the trade-off among tax settings
   alone.
3. **Unemployment duration as the employment objective**, and mobility measured on income as well
   as money, as changed definitions that are not near relabellings.
4. **Per-target sensitivity and interactions**: why paying welfare only to the unemployed lowers
   mobility with co-ops and raises it without.
5. **More seeds on near-duplicate frontier points** (points 2, 5, 6 and 8 with co-ops), to see
   whether their order is stable.
6. **Whether unpaid state wages inflate employment** at the state-economy end of the no-co-op
   frontier.

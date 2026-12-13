# Stage 4d design: founders chase returns

Date: 2026-12-12. Status: draft for the owner. Parent documents: `docs/results/16-swing-returns-noise.md`
(sections 5, 7, 9), `docs/superpowers/specs/2026-12-10-swing-returns-noise-design.md` (sections 2,
6.3, 7), `docs/fluid-audit.md` (section 8), `docs/roadmap.md` (stage 4c, Gate B).

Amended 2026-12-12 after a builder check: a pilot fixes what founders see before the main runs
(section 7.0), a rule-off partner for the rounding check (row 10), and a readout of what movers
do next.

Tags: **[decided]** you said it. **[proposal]** my call, open to correction. **[derived]** follows
from the rules by algebra. **[measured]** a number already in a results document. No throwaway runs
were made for this design.

## 1. Intent

Stage 4c found that money follows productivity, through shoppers who chase lower prices, and that
the gap in coin returns between markets stays open (x 0.06012 ± 0.0088 at the defaults; return
pattern 0.03774 ± 0.012, 9.97 standard errors) **[measured]**. That last claim is the one a reader
will care about most, since the textbook story is that capital flows toward higher returns until
they even out. But in the base model no owner can move capital anywhere: a firm sits in its
owner's home market, founding never reads returns, and only unemployed agents without goods on
sale move, judging markets by employment and price. So "the gap stays" is close to built in.

This stage gives capital one causal route toward returns and asks the stage 4c questions again:
does money follow productivity further through it, and does the return gap now close?

**[decided]** The route is **founders who move**: an agent with enough money to found a firm, and
no firm, may move to a neighbouring market whose recent owner return is higher, carrying its
money, and then found there under the existing rules. Capital moves only with the person who owns
it. **[decided]** Ownership across markets (a firm in one market, its owner in another, profits
flowing home) is left for a later stage, where regions compete on benefits and taxes; the report
names it as the main limit and the next step.

## 2. What the rules already say

**[derived]** (stage 4c design, section 2) A market's revenue is what is spent there. With
shoppers blind to price (s 0) the spending a market draws does not depend on its price, so a
productive market sells more goods for the same revenue at a lower price, and its owners' revenue
over wages is not raised by productivity on average. **[measured]** At s 0 and `mobility` 0 the
coin-return pattern is 0.004517 ± 0.013 (1.13 standard errors, stage 4c trace): there is no return
gap for founders to chase. The gap appears with shoppers: 0.03774 at the defaults.

So founders chasing returns can only act where shoppers have opened a gap. The founders-only
setting (s 0, `mobility` 0) is a check, expected to show nothing; the question is read where
shoppers are on, by adding founders to a setting stage 4c already measured.

What founders change, as the rules stand: a founder who moves adds its money to the new market
(the money pattern), raises its residents and, once it founds, its firms (the employers pattern).
More firms in a market split the same revenue among more owners and pay more wages, which lowers
the market's coin return. Whether that closes the gap, and how much money it moves, is what the
runs measure.

## 3. Goals, non-goals, anti-goals

**Goals.** One switchable rule for founders who move; the stage 4c returns readouts on a small set
of settings with and without it; four verdicts fixed in advance; a results document, `17`.

**Non-goals.**
- Ownership across markets, regional benefits and taxes (the next stage).
- Moves by owners of running or dormant firms: an owner stays with its firm, as now.
- New graphs, new dial shapes, the proportion check at other δ, the swing and noise experiments.
- Founding rules themselves: who founds, and when, is unchanged.

**Anti-goals.**
- A rule that moves money because returns differ. Money moves only when an agent decides to move,
  by comparing what it can see.
- Any cap, quota or forced balance on moves.
- Reading the verdicts on settings or thresholds chosen after the runs.

## 4. Approaches

- **A. Founders move toward returns** **[decided]**. Reuses the migration step's shape; fully
  causal; capital moves only with its owner.
- **B. Ownership across markets.** An owner opens a firm next door and stays home; wages and
  equity are spent there, profits flow home. Truer to "investment abroad", but a firm's market
  would no longer be its owner's home, which touches hiring, clearing, records and flow
  accounting. **[decided]** Left for the next stage, with regional benefits and taxes.
- **C. Founding weighted by returns, no move.** Changes entry within each market only; no money
  crosses between markets. Dropped.

## 5. The rule

**Founder move** (step 2b, after migration in the activation of actor a), behind
`EconomyConfig.founder_mobility: float = 0.0`:

- **Who may move** **[proposal]**: a has no employer, heads no firm (running or dormant), is not
  the public manager, has no goods on sale this month, did not move by migration in this
  activation, and passes H1's founding cash condition as the config in use defines it (money above
  the mean wage `<w>` in the base model; under `firm_books`, its own money net of household debt
  above one wage). That is: a could found a firm now if drawn.
- **What it sees** **[proposal]**: the **published return** R̂_i of each market, fixed once a
  month at month end: the stage 4c coin return of market i (Σ over owners living there of revenue
  minus wages paid, over Σ of wages paid) over the **last W months**, with W and the estimator
  fixed by the pilot (section 7.0) before the main runs. A market with no wages paid in those
  months has no published return.
- **The decision**: with probability `founder_mobility`, a picks one neighbour of its home
  uniformly and moves there if R̂ there is strictly higher than at home (no move if either is
  missing). It carries its money. Same shape as migration, with the return in place of
  attractiveness.
- **After the move** nothing else is new: a founds in its new market only if H1 later draws it,
  as any wealthy non-worker would.
- **Draws** **[proposal]**: the founder move draws from its own generator, seeded from the run's
  seed, so turning it on does not shift the economy's other draws until the economies differ.
- **Off** (`founder_mobility` 0, the default): no draw, no state, no record changes. Every earlier
  result is unchanged; a test checks this against base on three configurations, as stage 4c did.
- **Records**: the founder move's money is counted as its own flow kind, so the net flow by kind
  (spending, wages, movers, founders) tells routes apart. How a new kind is added without changing
  any record when the rule is off is left to the builder (section 11).

## 6. Known answers

| | Setting | Expected | Kind |
|---|---|---|---|
| K1 | The rule off: rows 1, 3 and 5 below | each seed's readouts equal stage 4c's stored values | exact |
| K2 | Any month, rule on | total money unchanged by founder moves; every move carries its mover's whole money | exact, every month |
| K3 | Any month, rule on | no agent heading a running or dormant firm ever moves by this rule | exact |
| R1 | Row 1 (s 0, `mobility` 0, rule off) | money and residents patterns 0 | exact on average (narrowed R1, stage 4c, 2026-12-12) |
| R1e | Row 1 | employers pattern positive, of the size stage 4c measured (0.02344 ± 0.0097) | the whole-unit channel, stage 4c section 2 |
| K4 | Row 8: δ 0, rule on at 0.25 | x, residents, employers and return patterns 0 | exact on average |
| K5 | Row 2: s 0, `mobility` 0, rule on | x and residents patterns within three standard errors of 0 | no return gap to chase (section 2); a check, not exact |

K1 also proves the runs are deterministic and that nothing in the returns path changed since
stage 4c.

## 7. Experiment F: settings and readouts, fixed in advance

### 7.0 The pilot: can founders see the gap?

**[decided]** A builder check found, from stage 4c's stored series, that a single market's monthly
coin return has a standard deviation of about 2, while the gap between neighbours on the wave is at
most about 0.015. A founder comparing home with one neighbour may then be guessing. The pilot
measures this before any founder moves, with the rule off.

- **Runs**: stage 4c's default row (s 0.5, `mobility` 0.05, δ 0.2, L 16, ring of 32), 10 seeds,
  the same protocol; per market and month, revenue and wages paid by owners living there.
- **What a founder would see**, for W of 3, 12 and 36 months, with two estimators
  **[decided]**: the ratio of window sums, (Σ revenue − Σ wages) / Σ wages, and the mean of the
  monthly ratios over the months with wages paid.
- **Aim**: for each edge, month in the steady window and seed, whether R̂ is higher on the side
  with the higher A_i. The **aim rate** is the share of comparisons that point toward higher
  productivity, ties and missing values counted as misses, over the half of the ring's edges with
  the largest |A_i − A_j| **[decided]** (on this ring no edge is flat, but edges by a peak or a
  trough are nearly so). The rate over all edges is reported beside it.
- **The rule, fixed now**: the main runs use the shortest W, and at that W the estimator with the
  higher aim rate, whose aim rate is at least 0.60. If none reaches 0.60, **the stage stops at the
  pilot**: no rule is built into the main runs, and the report says the return signal is too weak
  for founders to chase, with the aim rates and the signal-to-noise behind them. Ownership across
  markets is the next step either way.

**The pilot's result (2026-12-12).** Run with `uv run python experiments/founders.py --only pilot
--out results --workers 6` at commit 0ae660b (10 runs, 5 min 27 s). Its economies are stage 4c's
default row (seed 0's money pattern 0.054286, as stored in `results/transport_c.json`). Aim rates
over the steady window, steepest half of the edges (all edges in brackets):

| W | window sums | mean of monthly ratios |
|---|---|---|
| 3 | 0.5092 (0.5067) | 0.5052 (0.5043) |
| 12 | 0.5177 (0.5128) | 0.5128 (0.5106) |
| 36 | 0.5387 (0.5277) | 0.5133 (0.5134) |

No rate reaches 0.60, so by the rule above **the stage stops at the pilot**: no founder rule is
built into the main runs. The signal behind it, for window sums: the mean gap of R̂ across a
steep edge, toward the higher A, is 0.02214, 0.01493 and 0.01387 at W 3, 12 and 36, against an sd
of R̂ over the window of 0.9072, 0.2481 and 0.1231; a market's monthly coin return has an sd of
3.552 on average. The aim rate rises with W, so a longer memory might cross 0.60; the windows were
fixed in advance and none longer was tried.

The pilot needs only a record of each market's monthly owner revenue and wages, which draws nothing
and changes no state; the rule itself is not needed for it.

### 7.1 The main runs

Stage 4c's experiment R protocol, unchanged: ring of 32, dial A_i = 1 + δ cos(2π i / L) switched
on before month 61 after 60 discarded months, 300 months on, the last 240 the steady window;
10 seeds per row, the same seeds as stage 4c. δ 0.2, L 16 unless stated.

| Row | s | `mobility` | `founder_mobility` | Note |
|---|---|---|---|---|
| 1 | 0 | 0 | 0 | closed, stage 4c's control (K1, R1) |
| 2 | 0 | 0 | 0.05 | founders only (K5) |
| 3 | 0.5 | 0 | 0 | shoppers, stage 4c (K1) |
| 4 | 0.5 | 0 | 0.05 | shoppers and founders |
| 5 | 0.5 | 0.05 | 0 | the defaults, stage 4c (K1) |
| 6 | 0.5 | 0.05 | 0.05 | the defaults with founders: **the verdict row** |
| 7 | 0.5 | 0.05 | 0.25 | dose |
| 8 | 0.5 | 0.05 | 0.25 | δ 0: symmetric control (K4) |
| 9 | 0.5 | 0.05 | 0.05 | row 6 with whole-unit rounding removed (stage 4c's ×100 units check, `experiments/check_r1_employers.py`) |
| 10 | 0.5 | 0.05 | 0 | row 5 with whole-unit rounding removed: row 9's partner |

100 runs. **[proposal]** 0.05 matches the movers' `mobility`, so founders get the same chance to act
as movers; 0.25 shows whether more of the route moves more money.

Per run, the stage 4c readouts (pattern sizes over the steady window): x; money per resident;
residents; employers; unemployed share; goods sold; log price; revenue; the coin return pattern;
profit per capitalist; the net flow per edge by kind, now with founders. New: the number of
founder moves per month; **what movers do next** **[proposal]**: of the founder moves in the
window, the share whose mover founds a firm, is hired, or is still unemployed 12 months later (and
the share that moves again); the aim rate of the moves made (toward the higher-A neighbour); and the published-return pattern (the pattern size of R̂ over the
window). Series by month from the switch-on, as in stage 4c: x, the return pattern, the net flow
pattern by kind, founder moves. The flow-follows-returns readout of stage 4c, beside the verdicts.

**Stability readouts** **[proposal]**, on rows 5, 6 and 7, per seed over the steady window:
the lag-1 autocorrelation of the monthly change in x; and the share of market-months with no
price (stage 4c's readout (a)).

## 8. The verdicts

Each comparison between two rows is paired by seed (same seeds), in standard errors over the 10
seeds.

**Before 0.** The pilot (7.0) either fixes W and the estimator or stops the stage.

**0. The route is inactive**: fewer than one founder move a month on average over the window in
row 6. Then the stage reports that the rule as written does not act, and verdicts 1 to 4 are not
read.

**1. Do founders move money toward productivity?** From x in row 6 minus x in row 5:
**more** (above 0 beyond three standard errors), **no more** (within three), **less** (below).
Beside it, the same for row 4 minus row 3 (founders with shoppers only) and row 7 minus row 5
(dose).

**2. Does the return gap close?** From the coin return pattern in row 6, against row 5:
- **closes**: row 6 within three standard errors of 0;
- **narrows**: not closed, but below row 5 beyond three standard errors;
- **stays**: neither;
- **widens**: above row 5 beyond three standard errors.
Read again on row 7 beside it.

**3. Does the founders' flow follow returns?** The net founder flow pattern in row 6 beyond three
standard errors of 0 with the sign of row 5's return pattern: **follows**; with the opposite sign:
**against**; else **no net flow**.

**4. Does chasing returns stay smooth?** On rows 6 and 7 against row 5: **oscillates** if the
lag-1 autocorrelation of the monthly change in x is lower than row 5's beyond three standard
errors and below −0.5 in the mean, or if the no-price share is at least 1% (stage 4c's onset
mark); **smooth** otherwise.

**The rounding check, beside the verdicts**: the founder effect with rounding removed (row 9 minus
row 10) against the founder effect as run (row 6 minus row 5), on x, the return pattern and the
employers pattern. If the two effects differ beyond three standard errors, the report says the
whole-unit channel shapes this result and by how much; row 10 against row 5 gives rounding's own
effect on the defaults, as in stage 4c.

**R1 and K1 to K5** are reported pass or fail with their numbers, as in stage 4c, before the
verdicts. A K1 failure (rule off, not equal to stage 4c) stops the reading until it is explained.

## 9. What gets built

- **The rule**: `founder_mobility` on `EconomyConfig`, the published return R̂ (month end, last 3
  months, per market), the founder move at step 2b, its own generator, its flow kind. Off,
  nothing changes. Tests: the off path equals base on three configurations; K2 and K3 on short
  runs; a hand-made case where a founder moves only toward a higher R̂, never with R̂ missing.
- **The pilot**: a per-market record of owners' monthly revenue and wages paid (no draw, no state),
  and the aim-rate measure, tested on hand-made inputs; the pilot rows run from the same script
  (`--only pilot`), and the pilot's choice is committed before the main runs.
- **Pure measures**: reuse `transport.coin_return`, `pattern_size` and the stage 4c verdict
  helpers where they fit; new verdict functions for verdicts 0 to 4 in `transport.py`, tested on
  hand-made inputs.
- **One script**, `experiments/founders.py`, rows 1 to 9 with `--quick`, `--only`, `--workers`,
  writing `results/founders.json` and figures; a trace script `experiments/trace_founders.py` that
  prints every number of the report from the JSON, recomputes the verdicts, and exits 1 on a
  mismatch. K1 is checked in the trace against `results/transport_c.json`.
- **The report**, `docs/results/17-founders.md`, in the style of doc 16, with every number
  checked against the trace by a script; the roadmap, audit and thesis updated after you merge.

## 10. Known limits

- **Capital moves only with its owner.** No firm is owned from another market; no profit flows
  home. The next stage (ownership across markets, regions competing on benefits and taxes) is
  where that is tested.
- One step at a time, to a neighbour; founders see returns at home and one neighbour only.
- The published return is past owners' realised coin return over the pilot's window, not a
  founder's own expected profit. If the pilot stops the stage, what is shown is that this signal
  is too weak, not that no signal could work.
- Founding itself is unchanged: a founder who moves still waits for H1 to draw it.
- Base model only, one ring, one wave, two dial levels for the rule.
- Whole units of goods shape who owns firms (stage 4c); row 9 measures it here.

## 11. Left to the builder

The JSON layout and figures; how seeds are keyed (as in `experiments/transport_c.py`); how the
founder flow kind is recorded without changing any record when the rule is off; the exact place of
R̂'s computation at month end, as long as it reads only that month's books and draws nothing.

## 12. Yours to decide

Nothing blocks the build. Open for later: the wording the report offers on the audit and the
thesis, after the runs.

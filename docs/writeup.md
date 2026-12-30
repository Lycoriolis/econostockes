# Econostockes: thesis, model, results, and what is left

Date: 2026-12-12. This is the Stage 8 synthesis report ([roadmap](roadmap.md)). It assembles
what was built, what was measured, what failed, and what remains open across the seventeen results
documents ([01-baselines.md](results/01-baselines.md) through [17-founders.md](results/17-founders.md))
and the research audit ([fluid-audit.md](fluid-audit.md)). No new model runs were made for this
document; every number quoted here is taken from its named results document, and every claim keeps
its evidentiary label (**tested**, **derived**, **consistent with**, **mechanical**) alongside its
stated limits.

**In short.** *Econostockes* asked whether a closed agent-based economy with production behaves
like a fluid on a graph of markets—with a downhill potential driven by economic returns,
circulation loops, carrying-capacity regimes (stagnant, smooth, volatile), and distinct policy
phases—and what policy settings trade efficiency against dynamism. Across seventeen stages of
experiments, the original pipe-flow picture was refuted and replaced by a simpler, exact transport
law: on a single-good spatial graph, money moves between markets as **seepage with memory** carried
by cross-market jobs, with no overshoot large enough to detect. Markets do not jam at a load
ceiling; instead, capacity is a multi-month response curve, and instability is governed by delayed
price-chasing feedback. Money does flow toward more productive markets, but the dip it flows into is
made of prices, not returns: cheaper goods draw shoppers, money builds up there and settles into a
standing pattern held by wages flowing back, and the coin-return gap that the inflow itself opens
stays open. Whether capital would flow toward higher returns was not tested, because nothing in
the model moves capital by return. Local founders comparing recent market returns see the gap only
faintly, not well enough to chase it. Across economic systems and policy
dials, changes are graded rather than separated into distinct phases. Finally, the macro-realism
work of Stage 3 (documents 08–14) replaced Wright's random-coin firm dynamics with exact firm
books, banks, capital vintages, Bayesian exit learning, and public finance, while honestly
documenting where the model still falls short of empirical benchmarks.

---

## 1. The question and the original thesis

The project began in [foundation.md](foundation.md) with two aims:

1. Test a fluid-dynamics analogy for a closed economy on a spatial graph of markets—not by forcing
   equations onto the simulation, but by defining measurable quantities that could come out
   differently from what the analogy predicted.
2. Build a policy sandbox around that economy to locate trade-off frontiers between efficiency
   (output per head) and dynamism (employment and short-horizon rank mobility).

Three standing rules governed every stage:

- **Whole coins and exact books.** All balances are whole coins; accounting identities are verified
  month by month across every run, and any coin creation is explicit and recorded.
- **No tuning until it looks right.** Disagreements with the literature or with a stage's own
  expectations are reported as findings rather than tuned away.
- **Multi-seed spreads and determinism.** Experiments run across multiple seeds (typically 5 to 20),
  reporting means and sample standard deviations (`a ± b`), with paired seed differences wherever
  arms share graphs and generators.

The original thesis ([foundation.md](foundation.md), section 5, 2026-11-14) posed four claims and
three research questions (**Q1**–**Q3**): that flow separates into a downhill part driven by a return
potential and a circulating part; that each market has a carrying capacity whose ratio to flow
sets stagnant, smooth, or volatile regimes; that policy reshapes the potential and pumps against
it; and that policy versus spontaneous concentration creates distinct economy-wide phases (mobile,
stratified, oligarchic).

---

## 2. The model and baselines (`01`, `02`)

Before testing the thesis, Stages 1 and 2a anchored the simulation against four published models.

### 2.1 Exchange and wealth-concentration baselines ([01-baselines.md](results/01-baselines.md))

- **Random exchange (`simulate_exchange`, N = 20,000, seed 0):** With no saving, wealth settles at
  Gini `0.4971` against the theoretical `0.5` exponential law; with uniform saving (`λ = 0.5`),
  Gini `0.2745` against the gamma fit `0.273`; with heterogeneous saving (`λ_i ~ U[0, 1)`), top-5%
  Hill exponent `0.981` against ~`1`.
- **Bouchaud–Mézard network exchange:** Hill estimates `2.643` (`J = 2`, `μ = 3`) and `1.436`
  (`J = 0.5`, `μ = 1.5`), lying below `μ` due to finite-tail curvature on the top 5%.
- **Yard-sale model with redistribution and wealth-attained advantage (`simulate_yardsale`,
  N = 200):** Above the critical ratio `ζ/χ = 1`, the richest agent's share follows `1 − χ/ζ`
  within `0.03` (`0.1967` vs `0.200` at `1.25`, `0.4775` vs `0.500` at `2.0`, `0.7552` vs `0.750`
  at `4.0`, with zero clipped trades).

### 2.2 Wright's class economy on a spatial graph ([02-closed-economy.md](results/02-closed-economy.md))

Putting Wright's (2005) social-architecture model onto a graph with explicit goods and market
clearing (`price = spent / goods`) gave two structural findings:

- **Class reproduction:** With Wright's random revenue rule (`N = 1,000`, 100 years), simulated
  class shares matched Wright's published `71.2%` workers, `12.3%` capitalists, and `16.6%`
  unemployed within ~0.5 percentage points (`0.7082`, `0.1209`, `0.1709` on seed 0), with wage
  share `0.5434` against `0.55`. Switching to output-proportional revenue raised unemployment from
  `0.1709` to `0.2447` (`0.6229` workers, `0.1324` capitalists on seed 0).
- **The cobweb oscillation (Gate A):** On a 10-market graph at `price_sensitivity = 1.0`, prices
  swung violently between months (lag-1 log-price autocorrelation `−0.728`; `31.5%` of months had
  a price-less market). Gate A lowered default `price_sensitivity` from `1.0` to `0.5`, where a
  5-seed sweep in Stage 4 ([03-flows.md](results/03-flows.md)) confirmed zero price-less months and
  calm price dispersion (`0.356 ± 0.021`), though negative autocorrelation (`−0.273 ± 0.045`) was
  already present.

---

## 3. Testing the fluid hypothesis (`03`, `05`, `15`, `16`, `17`)

Stages 4, 5, 4b, 4c, and 4d systematically tested every part of the pipe-flow hypothesis on the
base Stage 2a economy.

### 3.1 Graph potential and hidden circulation ([03-flows.md](results/03-flows.md), [fluid-audit.md](fluid-audit.md))

Applying discrete Hodge decomposition (`flows.decompose`) to cross-market money flows showed that
in the base model net flows follow the graph rather than economic returns, and do not loop visibly
across markets. Nothing in the base model reads returns, so this says nothing yet about capital
chasing them (see 3.4 and section 7):

- **The spending potential is topological (**derived** + **tested**):** On 30-market random graphs
  (`10` seeds), the number of neighbours alone explains `R² = 0.873` pooled (`0.875 ± 0.068` within
  seed), and the shopping rule's exact equal-price construction potential `1 / (deg + 1)` explains
  `R² = 0.964` (`0.974` on 10-market random graphs). Adding price and firm counts raises `R²` by
  only `0.005` (`0.964 → 0.969` on 30 markets). On regular graphs (rings and complete graphs), where
  degree differences vanish, potential spread shrinks roughly `8×` to `10×`.
- **Hidden loop of income:** On a map of markets, net total flow over gross is near zero
  (`0.0073 ± 0.0022` on 10-market random graphs), because net spending (`9.5%` of gross, circular
  share `0.0112 ± 0.0098`) and net wages (`21.4%` of gross, circular share `0.0021 ± 0.0025`) are
  mirror images (Spearman `−0.9996`, **mechanical** from stationarity). Keeping households and firms
  separate in the audit probes revealed that `~40%` of spending (`0.401 ± 0.015` on 10-market random
  graphs, `0.394 ± 0.002` on a 16-ring) genuinely circulates through multi-market loops—the map
  cancelled it only because all markets produce one identical good.

![Spending potential against neighbours, price and firms](results/figures/03-potential_vs_properties.png)

### 3.2 Carrying capacity is a response curve, not a regime boundary ([05-regimes.md](results/05-regimes.md))

Diverting shopper demand toward or away from a hub or leaf (`boost` from `1/8` to `8`, reaching loads
of `0.28` to `4.529 ± 0.332` at the hub and `0.15` to `2.708 ± 0.139` at the leaf) produced **no
regime boundaries in load**:

- Every indicator moves smoothly with load; starved markets look more volatile mostly because of
  thin-trade small-number variance.
- The high-load volatile regime could not appear because nothing binds in the base model: every good
  clears each month (`no` inventories, `no` rationing, `no` output ceiling), and spare labour never
  fell below `0.176`.
- **What capacity actually is:** A multi-month response curve. Within one month, `1.109 ± 0.004` of a
  spending change goes into price (none into output); over the second year of a 24-month doubling,
  output absorbs `0.685 ± 0.284` (hub) and `0.646 ± 0.358` (leaf), dropping to `0.062 ± 0.141` when
  firms cannot hire across borders (`reach = 0`).

![Demand shock paths at hub and leaf](results/figures/05-shock_paths.png)

### 3.3 Transport law: seepage with memory ([15-transport.md](results/15-transport.md))

Stage 4b placed controlled money patterns (`cos(2π i / L)`) and steady coin pumps on rings of 16 and
32 markets and a `6 × 6` torus grid (`400` runs in `transport.py`, plus `40` age-control runs in
`transport_age.py`), testing the model with shoppers blind to price (`s = 0`) on the ring of 32:

- **Verdict 2 — Seepage with memory (**tested**):** At `L = 8`, effective diffusivity `D` builds
  from `0.195 ± 0.078` in the first held month to `0.295 ± 0.022` in held months 13–24 (`5.91` se
  paired). The entire build-up sits in the wage channel (`0.0589 ± 0.029 → 0.178 ± 0.010`, `18.0` se)
  as cross-border jobs accumulate on the richer side (`29.8 ± 12 → 92.5 ± 8.2` net jobs per unit of
  money difference). Setting `reach = 0` eliminates the build-up (`−1.50` se) and recovers the
  shopping rule's memoryless value (`0.134 ± 0.015` vs `0.131`, **tested**).
- **Hold memory confirmed against run age (**tested**):** A pattern released after a 24-month hold
  decays faster in three months than a fresh one (`0.521 ± 0.10` vs `0.645 ± 0.078`, `−3.71` se).
  The post-run age control placed a fresh pattern late (at month 25, matching the released pattern's
  age) and found it decayed like an early fresh one (`0.653 ± 0.096`, `0.336` se) and slower than
  the released pattern (`4.37` se), isolating the hold as the cause.
- **No overshoot large enough to detect:** Across the four verdict curves (`L = 4, 8`, fresh and
  released at `s = 0`), dips reach `−1.50` to `−1.77` se against the 4-se threshold (an overshoot
  below `~5%` of the placed pattern would not be seen at `20` seeds). Flow is proportional to the
  push across placed sizes and pump strengths.

![Build-up of D and its parts](results/figures/15-build_up.png)

![Decay of fresh against released patterns](results/figures/15-decay.png)

### 3.4 Delayed-feedback instability, returns, and granular noise ([16-swing-returns-noise.md](results/16-swing-returns-noise.md), [17-founders.md](results/17-founders.md))

Stages 4c (`835` runs, plus rerun of `600` swing/threshold/pilot runs after fixing repeated-eigenvalue
bases) and 4d completed Block 1 of the audit:

- **The price swing fails as an exact law (`16`):** The derived linear multiplier `−s(1 − μ)` gets
  the sign right in `147` of `153` classes across eight graphs and the rough size right on average
  (`measured − rule = 0.009198 ± 0.043`), but passes **S1** in only `98` of `153` classes (`0.641`
  against `0.9` needed): swings are stronger than predicted at small `μ` and weaker at large `μ`.
  Threshold onsets (**S2**, readout (a)) arrive earlier than `1 / (1 − μ_min)` on all four tested
  graphs (`0.9` vs `1.006` ring-16, `0.875` vs `1.000` random-10, `0.975` vs `1.222` star-10, `≤ 0.85`
  vs `1.000` complete-10), though graph ordering (**S3**) holds.
- **Money follows productivity via shoppers, while the return gap stays (`16`):** Holding a cosine
  productivity wave `A_i = 1 + δ cos(2π i / L)` (`L = 16, δ = 0.2`) on a 32-ring, money piles up in
  productive markets (`x = 0.06012 ± 0.0088`, `21.5` se, proportional to `δ` across `0.1, 0.2, 0.4`).
  Route isolation shows **shoppers** carry it (`0.05708 ± 0.0088`, `20.6` se with `mobility = 0`),
  whereas **movers** alone move no money (`−0.0001634 ± 0.0082`, `−0.0634` se at `s = 0`). The
  coin-return gap stays open (`0.03774 ± 0.012`, `9.97` se), and month-to-month net flow does not
  follow last month's return gap (`−1.33` se).
  - *Post-run R1 narrowing (2026-12-12):* With both routes closed (`s = 0, mobility = 0`), money
    (`−1.32` se) and residents (`0`) held, while **employers** shifted (`0.02344 ± 0.0097`, `7.62`
    se). Removing integer goods flooring (`×100` dial) confirmed whole-unit clearing (`clear_market`)
    drives that within-market owner shift (**tested**), while default `x` stayed `23.91` se above `0`.
    R1 was narrowed to money and residents with the employers channel documented separately, so
    Verdict **2** applies.
  - *Reading (2026-12-13, after an external audit):* this is a flow into a dip, not its absence.
    Higher productivity lowers the price, which lowers the price-weighted spending potential
    `S / (w Z)` of [fluid-audit.md](fluid-audit.md) A.1 at that market; money flows in, levels off
    before the steady window starts at month 61, and is held there by wages flowing back. The dip
    is in prices, not returns: with both routes closed the coin-return gap is `0.004517 ± 0.013`
    (`1.13` se; the month-end check measure gives `4.05` se), so productivity alone gives little or
    no return advantage and most of the `9.97` se gap is opened by the inflow. Since nothing in the model moves capital by return, "money does not follow the
    return gap" is close to built in, not a test of capital chasing returns (`17` says the same).
- **Founders see the return gap only faintly, not well enough to chase it (`17`):** Stage 4d tested
  whether local founders could chase the open return gap by comparing home's recent owner return
  with a neighbour's. A pre-registered 10-seed pilot (`325.0` s) checked six signals (`3`, `12`,
  `36` months; window sums vs mean of monthly ratios) against a `0.60` minimum aim rate on steep
  edges. The best signal reached **`0.5387`** (36-month window sums): about `7.0` se above a coin
  toss, but short of `0.60` by `11.1` se (both computed in `17`), so **the stage stopped at the
  pilot**: the steep-edge gap (`0.01387` to `0.02214`) is drowned `9×` to `41×` in market-level
  noise (`sd = 0.1231` at 36 months, `0.9072` at 3 months). Whether cross-market ownership would
  close the gap remains open.
- **Price noise against size (`16`):** Verdict **neither**. Across `500` to `8,000` agents on three
  random graphs, the goods share `g = var(log G) / (var(log S) + var(log G))` stays between
  `0.3732` and `0.3625` (neither side carries by the `1/3`–`2/3` test), and both sides fall at
  similar sub-`1/√N` slopes (`−0.3247 ± 0.029` spending, `−0.3330 ± 0.039` goods). Granular
  concentration matches the spending slope (`√H_S` slope `−0.3156 ± 0.011`, `1.77` se) but misses
  the goods slope (`√H_G` slope `−0.2845 ± 0.015`, `6.93` se), so "a few large firms" is not
  supported and the slow fall of price noise has no single named cause.

![Swing multipliers against rule across eight graphs](results/figures/16-swing_multipliers.png)

![Build-up of money and return patterns under productivity wave](results/figures/16-returns_build_up.png)

![Price noise decomposition and concentration slopes against size](results/figures/16-noise_against_size.png)

---

## 4. Policy, economic systems, and trade-off frontiers (`04`, `06`, `07`)

Stages 2b, 6, and 7 evaluated tax/transfer levers, ownership regimes, and multi-objective frontiers on
the Stage 2a closed economy.

- **Taxes, welfare, and short-horizon mobility ([04-policies.md](results/04-policies.md)):** Income
  tax is the dominant lever: at `40%`, window Gini drops from `0.734 ± 0.003` to `0.504 ± 0.001`
  after payout (`0.605 ± 0.001` before payout), at a cost of ~7 percentage points in employment and
  output. Monthly wealth taxes act weakly (`−0.026 ± 0.002` after payout, `−0.014 ± 0.002` before
  at `2%`/month), collecting only `34.1%` to `81.4%` of their nominal rate due to whole-coin
  rounding. Estate taxes up to `100%` collect at most `0.2%` of total money a month and move no
  measure cleanly against the baseline. Five-year rank mobility is saturated (`0.9991 ± 0.0026`),
  forcing policy mobility checks onto 1-to-6-month horizons.
- **Economic systems and Q1 — no distinct phases ([06-systems.md](results/06-systems.md)):**
  Comparing calibrated presets (`115` runs): worker co-ops give `5.25%` unemployment and Gini
  `0.3118` (vs capitalism's `24.94%` and `0.7330`), largely **mechanical** from open admission, no
  firing, and `37.02%` of money held in co-op reserves outside agent Gini. State firms cannot cover a
  fixed `55`-coin wage out of `0.8` productivity (`42.23%` unemployment, ~half of state wages
  unpaid). Sweeping returns to scale (`ρ = 1.0 → 1.3`) and soft-budget bailout probability (`0 → 1`)
  produces **graded change** everywhere—refuting the Q1 hypothesis of distinct oligarchic,
  stratified, or mobile phases.
- **Policy frontiers ([07-policy-search.md](results/07-policy-search.md)):** Searching over output
  per head, employment, and 3-month mobility (`1,880` economy runs, plus fresh-seed confirmation at
  `N = 2,000`, 25 years): `7` of `9` co-op frontier points and `7` of `7` non-co-op points held on
  fresh seeds. Without co-ops, the trade-off runs primarily through income tax (low tax gives output
  up to `0.829` and lower mobility `0.654`; high tax with flat welfare raises mobility to `~0.71` for
  `0.02`–`0.06` less output per head), while estate tax has near-zero effect (`|Spearman| ≤ 0.094`)
  and progressivity little (`≤ 0.23`). With co-ops, mechanical co-op rules push the frontier to
  co-op shares `≥ 0.84`. *Methodological caveat:* the known-answer check (locating the yard-sale
  threshold `ζ/χ = 1`) **failed** under both threshold (`0.310`) and change-point (`0.540`) methods
  due to a finite-size floor at `N = 200` and curve concavity; confidence in the search relies on
  unit tests rather than that check.

![No-co-op policy trade-off frontier](results/figures/07-frontier_pairs.png)

---

## 5. The realism arc: credit, banks, capital, survival, and public finance (`08`–`14`)

To move beyond Wright's `22.8%/month` firm-closure churn and pure outside-coin money, Stage 3
(documents 08–14) built an exact stock-flow-consistent macro layer behind default-off switches
(so all Stage 4/5/4b/4c base results remain bit-identical):

- **Credit causes ([08-credit-causes.md](results/08-credit-causes.md)):** A naive lending bank
  collapsed into credit dormancy or hyperinflation (`345 ± 120%/yr` at rung 1). Adding monthly
  payroll, household instalment reserves, 12-month smoothed underwriting (stopping the spiral at rung
  3), household smoothing triggers, cash-basis interest, and target equity payouts stabilized banking
  with zero failures at rung 7—leaving tiny gap loans (`62.5%` of households in debt, median `22.4`
  coins) and Wright's churn untouched (`24.0%/month` closures, `7.59%` firm loan default).
- **Several banks, layers 0–2 ([09-several-banks-a.md](results/09-several-banks-a.md)):** Ten
  banks with per-bank books, central-bank reserve settlement, standing facility, deposit insurance
  (`462`-coin cover), bank choice (`2.96` switching cost), credit register, and `25%` exposure caps.
  Because `~94%` of deposits sit in reserves, settlement and the facility are inert; genuine
  behavioural effects appear in household switching (`4.94 ± 0.65%/yr`), rising concentration (`CR5`
  `+8.67` pp to `64.0%`), and main-bank lending (`91.2%`). Layers 3–6 (P&A, entry, bills, runs,
  interbank) were deferred until credit demand becomes material.
- **Capital plan A ([10-capital-a.md](results/10-capital-a.md)):** Replaced last-worker firm death
  with insolvency/dormancy exits (`12`-month survival `3.11% → 22.9 ± 0.50%`), added wearing capital
  vintages and a used-capital market. Capital stayed tiny (`0.143 ± 0.015` months of output vs
  `14`–`24` months target) because a 3-month wage reserve left `98.3%` of investment requests with
  zero budget.
- **Firm survival, plans A and B ([11-survival-a.md](results/11-survival-a.md),
  [12-survival-b.md](results/12-survival-b.md)):** Posted wages, marginal-revenue hiring,
  firm-level books with Kalecki profit-pool exactness, working owners, hidden firm types with Kalman
  filtering, customer capital, and occupational founding (`h_i`). Hazards now fall with age and size,
  and the solo firm share in `founding` hits Census targets (`79.4 ± 2.0%` vs `~80%`). Yet under
  pooled welfare (paying `2.33` to `14.6` net wages per recipient), `founding` employer survival sat
  at `22.0 / 7.05 / 4.93%` (`1 / 5 / 10` years) and labour-force unemployment at `39.3%`.
- **Public finance ([13-public-finance.md](results/13-public-finance.md)) and owner credit
  ([14-owner-credit.md](results/14-owner-credit.md)):** Replacing pooled welfare with `50%` UI for 6
  months, `30%` means-tested assistance, a public employer, and trailing-budget purchases raised
  `founding_pf` employer survival toward targets (`63.5 / 42.3 / 32.5%`, `u = 15.6%`)—but exposed
  three bugs: heads defaulting on household debt while their firm held cash, borrowing on pre-founding
  wages, and failed banks trapped at zero equity (`94.7%` repeat failures, leaving `types_pf`,
  `learning_pf`, and `founding_pf` credit-dead). Adding `legal_form` + closure guarantee, 12-month
  `self_employed_underwriting`, and recapitalising bail-in (`0` failures across all `240` runs from
  `_legal` on) restarted lending, moving `founding_pf` to `54.7 / 31.3 / 18.0%` and `u = 24.1%`.
- **Codebase review and re-runs:** An outside review ([docs/reviews/codebase_and_logic_review.md](reviews/codebase_and_logic_review.md))
  listed ten findings (including uncarried milli-coin capital wear and bail-in cash cuts missing
  `_undrawn`). Nine led to a fix or a guard on `main`, with documents `10`–`14` re-run and merged before
  Stage 4c. The tenth, the price level (3.2), was kept by the owner's decision: it is still the
  spending-weighted mean of node prices, and coins per unit sold is reported beside it. For the
  policy-search frontier (3.8) the rule was also kept, with a guard so that it is never empty.

### Empirical scoreboard (post-review re-runs in `10`–`14`)

| Measure | Empirical reference | Model (`10`–`14` best / focal arms) | Source |
|---|---|---|---|
| New employer survival (1 / 5 / 10 yr) | `79.6 / 50.6 / 34.7%` | `54.7 / 31.3 / 18.0%` (`founding_pf` top rung); `41.0 / 26.9 / 19.4%` (`learning_pf` top rung) | `14` |
| Age-1 exit hazard | `2.03%/month` | `6.56 ± 0.87%` (`founding_pf` top), `1.25 ± 0.32%` (`learning_pf` top) | `14` |
| Monthly firm exit rate | `0.6–0.9%` | `5.49 ± 1.4%` (`founding_pf` rung 0), `0.555 ± 0.057%` (`learning_pf` rung 0) | `13` |
| Share of firms with no staff | `≈80%` | `79.4 ± 2.0%` (`founding` top/rung 0), `86.4 ± 0.71%` (`founding_pf` top) | `12`, `14` |
| Firm heads ÷ (heads + workers) | `10–15%` | `26.0%` (`founding`), `36.9%` (`founding_pf` rung 0); `23.8%` heads of all agents (`founding_pf` top) | `13`, `14` |
| Capital ÷ monthly output | `14–24` months | `0.143 ± 0.015` months (`capital`) | `10` |
| UI share of GDP | `0.5–1%` | `4.45 ± 0.46%` (`founding_pf` top), `0.938 ± 0.049%` (`books_owner_pf` top) | `14` |
| Public employment share of jobs | `15–20%` | `17.3%` (`books_pf` top), `19.2%` (`learning_no_owner_pf` top); `30.9–34.1%` in `learning_pf` / `founding_pf` rung 0 | `13`, `14` |
| Bank loans ÷ money stock | Dominant share of money | `~4.1–6.6%` (`4,264` vs `103,811` coins `_pf` mean top; `7,052` vs `106,582` pooled top) | `14` |
| Bank failures (240 runs, rungs 1–3) | `~24` expected | `0` (banks unstressed from `_legal` on; recap bail-in tested only in slow unit test) | `14` |
| Phillips & Beveridge curves | `+` Phillips / `−` Beveridge | No consistent sign in `11` (`wages`/`books`); negative Beveridge (`−0.180`) in `12` `founding` only | `11`, `12` |

---

## 6. Scorecard of claims

| Hypothesis / Question | Outcome | Verdict & Evidence | Source |
|---|---|---|---|
| Money flows toward more productive markets | **Supported, through prices** | Higher productivity lowers prices, a dip in the price-weighted spending potential (audit A.1). Shoppers carry money into it (`21.5` se; shoppers alone `20.6` se, movers alone `−0.0634` se), and it settles into a standing pattern held by wages flowing back. | `16`, `fluid-audit` |
| Flow potential follows economic returns | **Not supported in the base model / Untested for capital** | Base-model spending potential is topological (`1 / (deg + 1)`, `R² = 0.964–0.974`). The coin-return gap is opened by the inflow (`1.13` se with routes closed, `9.97` se open) and month-to-month flow does not follow it (`−1.33` se), but nothing in the model moves capital by return, so capital flowing down a return gradient was never tested (track 1). | `03`, `16`, `17` |
| Circular flow of income | **Revised** | Near zero on a one-good market map (`0.0073` net/gross) because spending and wages cancel edge by edge; `~40%` circulates once households and firms are separated (`audit 3.3`). | `03`, `fluid-audit` |
| Carrying-capacity regimes in load | **Refuted (low/mid) / Untested (high)** | No load regimes up to `4.5×` mean; capacity is a response curve (`1.109` price month 1, `~2/3` output year 2). High-load congestion cannot occur without inventories or output ceilings. | `05` |
| Pipe flow vs seepage | **Revised** | Model converges to **seepage with memory** (Verdict 2): `D` builds via cross-border jobs (`5.91` se), hold speeds later decay (`4.37` se vs age control), no overshoot `> ~5%`. | `15` |
| Cobweb / feedback regime (`s(1 − μ)`) | **Revised** | Orders graphs (`star > ring, complete`, S3), acts as first-order guide below threshold, fails S1 (`98/153` classes) and breaks down early (S2). | `02`, `03`, `16` |
| Local founders close the return gap | **Stopped at pilot** | Best 36-month window-sum aim rate `0.5387 < 0.60`; return gap drowned `9×–41×` in noise. | `17` |
| Granular noise from large firms | **Not supported** (verdict neither) | Neither side carries alone (`g ≈ 0.36–0.37`); `√H_S` fits spending (`1.77` se), `√H_G` fails goods (`6.93` se). | `16` |
| Distinct economy-wide phases (**Q1**) | **Refuted** | Every change across co-op/state presets, returns to scale, and soft budgets is graded. | `06`, `07` |
| Trade-off frontier (**Q3**) | **Confirmed (with caveats)** | Real non-co-op output–mobility trade-off via income tax (`7/7` fresh-seed points); co-op frontier mechanically near `≥ 0.84`; yard-sale known-answer check failed. | `07` |

---

## 7. What is left: open tracks for future work

1. **Cross-market ownership and regional competition (from `17`):** Allow owners in one market to
   own firms and receive profits from another, separating capital allocation from physical founder
   migration—and testing how regions competing on taxes and benefits reshape flows. This is the
   untested half of the return potential: whether capital flows down a return gradient at all.
   First measure how a market's return responds to capital arriving, since in `16` the return gap
   rises with inflow, which would make return-chasing pile capital up rather than even it out.
2. **Real-world flow benchmarks — Approach C (from `fluid-audit.md`):** Run `flows.decompose` on
   empirical input-output or regional trade tables to measure real upstream→downstream potentials and
   circular shares as direct targets before changing production structure.
3. **Stocks, delays, and multi-good supply chains — Block 2 (from `fluid-audit.md`):** Add unsold
   inventories, order/delivery lags, binding output ceilings, and upstream–downstream goods so
   congestion regimes and supply-chain waves can be tested cleanly.
4. **Stage 3 completion (`08`–`14`):** Fixed operating costs (to test solo bloat and survival),
   Capital Plan B (investment loans and collateral so credit becomes a material share of bank
   assets), several-banks layers 3–6 (P&A resolution, entry, bills regime, runs, interbank), and the
   original Stage 3 inflation and money-entry experiments (B–F).

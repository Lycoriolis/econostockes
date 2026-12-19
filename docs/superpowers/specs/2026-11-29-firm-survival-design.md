# Stage 3 design: firm survival (labour market, firm books, learning, customers, founding)

Date: 2026-11-29. Status: draft for approval. Parent documents: the capital design
(`2026-11-25-capital-design.md`) and its results `docs/results/10-capital-a.md`. Evidence:
`docs/reports/Firm survival for the ABM.md` (four strands in `docs/research_notes/Firm survival for the ABM/`).
Its rule forms and values are binding for every default and range; this document names the
mechanisms and choices. Capital plan B (investment loans, credit-financed entry) comes after this.

Tags: **[decided]** the owner said it; **[call]** the designer's call, with its reason (§5b).

## 1. Intent

Firms die young because an average one-worker firm earns 2.6 coins a month with noise of about 63,
from a founding stake of about 2.2 months of wages: ruin is near certain whatever the exit rule
(`10-capital-a` §3). Fix the artefacts that cause this and add what makes real firms last, as
causes, in layers, each measured on its own **[decided: approach B]**. Find the real culprit; no
outcome is forced. Two Wright departures are made **[decided]**: posted wages with wage-directed
search replace the per-payment U[10, 90] draw and wage-blind H1 matching; separate firm books
replace "a capitalist firm's money is the owner's money".

## 2. Goals, non-goals, anti-goals

**Goals**

1. Five layers, each behind its own switches, all off by default; with every switch off the model
   is bit-identical to today (pins in `tests/test_snapshots.py`, `tests/test_causal_checks.py`,
   `tests/test_capital_checks.py`).
2. Each layer measured against the targets of §7 with seed-paired arms; results reported, never
   tuned to the targets; built-in and genuine results labelled.
3. Money, bank-book and capital identities exact every month of every arm.

**Non-goals:** investment loans, collateral, credit-financed entry and founders' outside debt
(capital plan B); firm price setting and unsold inventory (every unit on sale still sells);
output proportional to time worked (the hire-time unit, 26% of output, stays an open artefact);
co-ops and state firms beyond reading the mean posted wage where they read <w>.

**Anti-goals (the report's refused forcings):** a wage-bill-share ceiling; a drawn "no raise"
frequency; a fixed u*; a background exit hazard without a cause; an entry rate as a share of the
stock; one-for-one replacement or bail-in; top-ups made by the model rather than chosen by an
owner; fitting any unsourced parameter (γ, on-the-job search, non-pecuniary dispersion) to survival.

## 3. Constraints

- Whole coins; every new flow posted through the bank books (`_post`), so M + E − L = M₀ + E₀ + C
  stays exact; firm cash uses the existing `firm_cash` / `cash_bank` accounts.
- New draws only from generators spawned when their switch is on, after the existing ones (as
  `_capital_rng`); off, nothing is drawn or run. Heads in index order. Firm state stays keyed by
  head and is cleared at closure.
- Requires `revenue_rule="output"`, `bank_enabled`, `monthly_payroll`, `price_response_enabled`.
  Runs as capital A: 1,000 agents, 10 nodes, 360 months, first 120 discarded, seeds 0–4.

## 4. Approaches considered

- **A. Fix the artefacts only** (no slack term, a firm-book exit test): cheapest; about 35%
  12-month survival at best (no-slack variant) and no falling-hazard shape.
- **B. Fix the artefacts and add the causes of long life, in layers** **[decided]**: the ruin
  arithmetic ranks margin, exit test, types and learning, stakes and customers; each layer is
  read on its own.
- **C. Fit a learning rule with a background hazard to the BLS curve:** rejected, h is an imposed
  rate and the fit would hide the margin problem.

## 5. Decisions, by layer

Plan A = layers 1–2; plan B = layers 3–5 **[decided]**.

### Layer 1: labour market **[decided in outline]**

- **Posted wage.** Each capitalist firm has a posted wage w_i = round(index_i × `average_wage`),
  fixed between changes; W1 pays every worker w_i each month, no draw. A short firm borrows on its
  line; if still short it pays what it holds, and the unpaid wage is lost to the worker **[call:
  replaces W1's U[0, m] draw with the realistic arrears; under layer 2 it is a distress event]**.
  A worker not paid in full in a month searches with certainty at its next activation (on-the-job
  search probability 1 while in arrears), with its posted wage as reservation wage, and quits for
  any offer at or above it **[call: unpaid workers look for another job at once, at the wage they
  were promised]**.
- **Vacancy, from the firm's own expected revenue.** Desired staff n* = min(n_MR, n_cash).
  n_MR is the largest n with p̂_i (1 − s_i) Δq(n) ≥ w_i: p̂_i the firm's own revenue per unit last
  month (node price if it sold nothing), s_i its share of last month's node goods, Δq the expected
  extra units of the n-th worker (one unit a month plus the capital bonus); with node spending
  fixed, p(1 − s) is the firm's marginal revenue per unit. n_cash = floor((R̄ + credit money) / w_i),
  `smooth_firing`'s rule with the posted wage. Vacancies v = max(n* − n, 0). "A hire pays" is the
  n_MR test for n + 1 at the wage offered.
- **Search.** At its activation a job seeker (unemployed, not heading a dormant firm) samples
  β = 5 vacancies at its node and neighbours (H1's node weights q and p, one ticket per vacancy,
  uniform) and takes the highest posted wage at or above its reservation wage. Reservation wage =
  last wage while employed, −10% per month unemployed (Lengnick), floor 0; a never-employed agent
  starts at the mean posted wage at its node **[call]**. An employed worker searches with
  probability φ a month and moves only for a strictly higher wage (job-to-job move); φ = 0.1
  default, swept 0 / 0.3 **[call: no sourced rate; the job ladder needs some on-the-job search]**.
- **Founding under layers 1–4.** If no acceptable vacancy is found, H1's draw runs as today among
  agents with no employer and no firm (weights m_c), and c founds if its own money net of household
  debt passes the cash condition and a one-worker n_MR test at the node price; it posts the
  staff-weighted mean posted wage of its node and neighbours **[call: keeps Wright's endogenous entry
  until layer 5 replaces it; posting the local mean is what a founder can observe]**.
- **Raises.** At month start a firm that had v > 0 all last month and hired no one raises
  w ← w(1 + ε), ε ~ U[0, 0.019], only if the n_MR and n_cash tests for n + 1 still pass at the new
  wage (Lengnick; the ability-to-pay condition is the firm's own choice, not a cap).
- **Rigidity.** A nominal floor for stayers; a cut of the same step only after γ = 24 months with
  no vacancy (Lengnick, value unverified, swept 12 / 48) or in distress (firm cash below the buffer
  and trailing profit negative) **[call: Grigsby et al. find 2.4% of stayers cut a year; both
  triggers are the firm's own conditions]**. Freezes are not drawn: they emerge.
- **Annual reset.** Keep 0.6 × inflation since reset (floor at 0 as `wage_floor`); drop the 0.4
  catch-up **[call: it ratchets toward the founding-time real wage, an imposed anchor]**; remove
  the slack term and its u* **[decided]**.
- **Firing.** F1 fires at once down to n* = min(n_MR, n_cash), n_MR computed from trailing
  revenue per unit **[call: the trailing revenue already smooths the decision; a speed limit on
  layoffs would be imposed]**.
- **Taylor rule.** Both u and u* use searching unemployment (job seekers ÷ agents; dormant and
  working owners excluded); u* is the central bank's estimate, the trailing 120-month mean of u;
  coefficient 1.1 kept **[call: the report accepts it; a V/U rule has no unstandardised slope in the
  evidence, so it is a comparison arm with its slope stated, not the default]**. The gap u − u*
  averages zero by construction (as with an adaptive NAIRU estimate): built in.
- **Rent sharing** b × growth of own revenue per worker at the reset, b = 0.1, own switch, off in
  the layer default **[call: the 0.05–0.15 range was not checked in full text]**.

### Layer 2: firm books **[decided in outline]**

- **Firm cash for capitalist firms.** Revenue (less profit tax), wages, line borrowing and
  repayment, interest, capital purchases and used-lot proceeds go through the firm's `firm_cash`.
  Credit money for H1, F1 and n_cash is firm cash + unused line; household debt no longer enters.
- **Equity at founding.** The founder moves min(own money net of household debt, 6 × planned
  payroll) into firm cash, where planned payroll is one posted wage **[call: KFS owner equity is
  about 6–8 months of a wage; the lower end because model founders are poor and outside debt is
  plan B]**. Founding still needs one month's payroll of own money (today's cash condition).
- **Owner draws.** At 10b, after repayments: draw = max(0, min(firm cash − buffer − retention,
  undrawn after-tax profit since founding)). Buffer = 27/30 × trailing mean monthly outlays
  (wages + interest + instalments, at least this month's payroll) (JPMC median 27 days).
  Retention = the cost of the firm's wanted capital at last price when the return gate passes.
  **[call: draws come out of earnings, not equity, so the stake stays in the firm; retention makes
  investment a decision from firm funds.]** Draws are household income, untaxed (profit tax is paid
  by the firm), spent by E1 like any household money.
- **Injection.** When firm cash plus unused line cannot meet payroll or a payment due, the owner
  may inject household money, only if its continuation test passes (layer 2: the trailing test
  below; layer 3: the posterior). Never by the model.
- **Liability.** Limited by default: at closure the firm's cash and capital (used-market lot) pay
  its creditors pari passu; what is still owed after the lot is sold or scrapped is the bank's loss
  (written off through the existing default path); the owner's household money is untouched
  **[decided default]**. A `guarantee` arm makes the owner liable up to its net household money
  **[call: about 40% of KFS firms cannot separate assets and guarantees are common; the arm
  measures the sensitivity]**.
- **Exits** (`exit_rule="books"`), judged at 10b before any closes:
  - *distress*: a wage or loan payment unpaid after cash, line and any injection, or a line
    default; the firm cannot pay **[call: liquidity, not negative book equity, closes a firm]**;
  - *solvent*: assets cover debt and either the trailing 12-month mean profit (founding month
    excluded) has been negative for `exit_patience` (6, swept) months, or dormancy exceeds
    `dormancy_max` (6, swept); remaining assets go to the owner's household **[call: a trailing
    window, not the mean since founding, so the founding month stops counting as failure]**.
  - Household consumer loans close no firm **[decided]**. Exit causes are recorded as distress or
    solvent with the sub-cause.
- **Interactions with capital A.** The `net_worth` test and its "bankrupt" cause are not used
  under books. Dormancy stays until layer 3 (a dormant firm keeps its cash; its called line is paid
  from it, else distress). Capital, wear and book value sit on the firm's books. The investment
  budget is firm cash − buffer − next instalment. The 3-month reserve (`cash_buffer_months`,
  `owner_keeps_payroll`'s E1 reserve) is retired for capitalist heads: the firm holds its buffer.
  Used lots are bought from firm cash; a closed firm's lot proceeds go to its creditors, then to
  the former owner. Firm cash and capital are outside the wealth and estate tax bases, and the
  heir inherits the firm and its books untaxed **[call: business-asset relief, as most systems
  give business property (UK Business Relief, French IFI) and as capital A's 4b-k does for
  capital; no new tax path and no death-triggered distress]**.
- **Ending a capitalist firm.** Under books, `_end_firm` pays the firm's remaining cash to its
  creditors pari passu, and the rest to the owner's household, not to the treasury (the treasury
  path stays for co-ops and state firms) **[call: a capitalist firm's assets belong to its owner
  after its creditors; Wright's asset lock is a co-op rule]**.

### Working owner (first step of plan B) **[decided: `working_owner`]**

- Under `working_owner` (off in layers 1–2) the owner of a capitalist firm works in it and
  produces like a worker. A firm with no employees is a solo (nonemployer) firm that keeps
  producing and selling; most startups have no employees (KFS about 60%). The owner counts as
  employed (self-employed), never as searching. A firm may be founded solo, with no hire, so
  `last_worker` exits and dormancy by loss of staff do not occur. Size classes become
  0 employees / 1–4 / 5+; survival is reported for all firms and for employer firms (≥ 1
  employee), the BLS comparison being employer firms.
- The owner's unit in the firm rules **[call: the owner's own unit is inframarginal to hiring but
  uses capital and earns profit like any producer]**: n_MR counts hired workers only;
  K* = `capital_per_worker` × (expected staff + 1); the Kalman observation (layer 3) is real
  profit per producing person (staff + 1); expected firm profit = posterior × (n + 1).

### Layer 3: firm quality and learning **[decided in outline]**

- **Type.** log θ_i ~ N(0, 0.25²) at founding from the stationary distribution, drifting as
  AR(1) with monthly ρ = 0.995 (annual ≈ 0.94, inside the report's 0.91–0.97) and the matching
  innovation variance **[call: midpoint; entrants draw the prior, so any entrant–incumbent gap is
  selection, measured]**. The type acts on demand: clearing gives firm i the share
  g_i a_i ÷ Σ g_j a_j of its node's spending, a_i = θ_i here (and layer 4's term); largest
  remainder keeps revenue summing to spending. The recorded node price stays spending ÷ units;
  a firm's own price is R_i / g_i.
- **Belief.** The owner runs a Kalman filter (local level, drift variance from ρ) on its real
  profit per producing person (staff + 1) each month, observation variance ÷ (n + 1) (larger
  firms learn faster); prior mean the mean real profit per producing person of firms aged 0–12
  months at its node and neighbours at founding, prior sd from the type sd; observation variance
  from its own residuals, starting at the economy's cross-firm value; the founding month gives no
  observation
  **[call: drift requires discounting old data; profit, not price, is what an owner sees]**.
- **Exit.** Solvent closure when expected monthly profit (posterior mean × (n + 1)) plus the
  return on liquidation value at the deposit rate falls below the outside option
  o = (1 − h) × mean posted wage at its node × (1 − searching unemployment), h = 0.35 (Hamilton),
  swept 0.2 / 0.5 (under layer 5 the owner's own h_i). Myopic, as in the report's fits **[call]**.
  This replaces the trailing test and `dormancy_max`; distress closure stays. No background hazard: old-age exits come from drift,
  owner deaths (heirs apply the same rule) and outside-option moves.

### Layer 4: customer capital **[decided in outline]**

- Z_i,t = (1 − 0.0174)(Z_i,t−1 + g_i,t−1) in units sold (FHS, 19%/yr), and
  a_i = θ_i ((Z_i + b ḡ) ÷ (Z̄ + b ḡ))^0.92, Z̄ and ḡ the node's mean stock and monthly units per
  selling firm. One market per node stays; spending is shared as in layer 3.
  **[call: at monthly steps FHS's 5-year law, applied literally, leaves an entrant 2.5% of an old
  firm's demand; b (walk-in demand, about 33 months of mean sales) is set so a new firm's appeal
  is 41% of a stationary old firm's at equal type, FHS's entrant estimate. Built in at entry;
  ages 1–5 (62%) and 10–14 (68%) stay genuine checks.]** Z starts at 0; it is the firm's, lost at
  closure, inherited by an heir.

### Layer 5: founding as occupational choice **[decided in outline]**

- Any agent without a firm, employed or not, considers founding at its activation: founds if
  prior expected profit (layer 3's prior × 1 worker) + h_i × mean posted wage exceeds its outside
  income (own wage if employed, else layer 3's o without h) and its own net money covers one
  month's payroll; the stake is layer 2's equity rule. An employed founder quits. H1's founding
  draw is retired. h_i is drawn once per agent, lognormal with median 0.35 and log sd 0.5
  (swept 0.25 / 1) **[call: Gimeno's owner-specific thresholds; without dispersion everyone
  eligible decides alike; the dispersion has no source and is reported, not fitted]**. The
  layer-3 exit test then uses the owner's own h_i, the one it founded on, in place of the common
  0.35 **[call: the same benefit that drew an owner in keeps it in]**.

### 5b. Settled calls (designer)

| # | Question | Call |
|---|---|---|
| a | Base arm | capital A's `capital` arm (exit rule + capital): the end state has capital, investment is a term of the profit pool, and layer 2 must settle the investment budget; a layer-1 arm on `exit` checks the result does not hinge on capital |
| b | Shortfall wage | pay what is held; arrears lost; distress under layer 2 |
| c | Who searches | unemployed agents not heading a dormant firm; employed with probability φ, or 1 while in arrears |
| d | Searching unemployment | job seekers ÷ agents; dormant and working owners excluded, in both u and u* (Taylor, V/U, outside option) |
| e | Equity and draws | 6 months' planned payroll; draws out of undrawn profit above buffer + retention |
| f | Closure trigger | liquidity (unpaid payment), not negative book equity |
| g | Co-ops and state | unchanged; they read the mean posted wage where they read <w> |
| h | Owners' labour | owners produce under `working_owner` (owner decision), off in layers 1–2, on from `books_owner` |
| i | Firing speed | at once down to n*, no speed limit |
| j | Taxes | business-asset relief: firm cash and capital outside wealth and estate taxes |
| k | A closed capitalist firm's cash | creditors pari passu, then the owner, not the treasury |

## 6. Profit pool (Kalecki) **[decided]**

Capitalist profit = owners' spending + investment purchases − workers' net saving, plus the
government, bank-interest, co-op and state terms. Draws feed owners' household money, spent by E1
at the same propensity as any household; retained cash (buffer, equity, retention) is not spent;
investment from firm cash is final spending at clearing. Firm-level rules only share out this
pool. Every arm reports the pool's terms monthly, exact in coins, with the residual terms named.

## 7. Measurement and arms

**Measures** (capitalist firms, window months 121–360): survival at 1 / 5 / 10 years (BLS
79.6 / 50.6 / 34.7%), both readings of capital A, and under `working_owner` all firms and employer
firms (≥ 1 employee, the BLS comparison); hazard by age (2.03%/month at age 1 → 0.43% at
21–25) and by size (0 employees, 1–4, 5+ under `working_owner`; 1, 2–4, 5+ before); size by age (6 → 24, read as a fourfold rise); wage-bill
share of revenue; profit pool and margin; unemployment (all and searching); annual posted-wage
growth against the vacancy rate (Phillips and Beveridge curves); job-to-job moves; share of firms
with no wage change and with a cut in a year (a third / 2.4%, Grigsby); exits by cause and the
solvent share (≈⅓, Headd); owner draws; firm cash buffers in days (median 27, IQR 13–62); founding
stakes; profit-noise ÷ type-spread ratio (fit range 4–8); entrant–incumbent type gap.

**Arms** (5 seeds each, every step seed-paired against its baseline; a step exceeds the spread
when its mean exceeds its sd):

| arm | adds | baseline |
|---|---|---|
| `capital` | capital A's arm, rerun | – |
| `posted` | posted wage paid, no draw | `capital` |
| `search` | + vacancies, search, reservation wages, OTJ search, MR firing | `posted` |
| `wages` | + vacancy raises, rigidity, reset without slack or catch-up (layer 1) | `search` |
| `wages_taylor` / `wages_vu` | + adaptive u* / V/U Taylor rule | `wages` |
| `wages_rent`, `wages_exit` | rent sharing; layer 1 on capital A's `exit` | `wages`; `exit` |
| `books_only` | layer 2 on `capital` without layer 1 | `capital` |
| `books` | layer 2 on `wages_taylor` (plan A top) | `wages_taylor` |
| `books_guarantee` | owner guarantees firm debt | `books` |
| `books_owner` | + `working_owner` (plan B's first step) | `books` |
| `types` | + type and appeal clearing, layer 2's exit kept | `books_owner` |
| `learning` | + posterior exit vs outside option | `types` |
| `customers` | + customer capital | `learning` |
| `learning_no_owner` | `learning` without `working_owner` | `learning` |
| `founding` | + occupational choice (plan B top) | `customers` |

Sweeps (one setting, against its layer's arm): δ 0.01 / 0.03, γ 12 / 48, β 3 / 7, φ 0 / 0.3,
reservation decay 0.05 / 0.2, stake 2 / 12 months, buffer 13 / 62 days, exit patience and dormancy
3 / 12, type sd 0.15 / 0.35, ρ 1 / 0.99, h 0.2 / 0.5, h_i dispersion 0.25 / 1.

**Built in:** removal of wage noise by posted wages; the Lengnick raise step (δ = 0.019); the
27-day buffer and the buffer median it leaves (the spread is genuine); the 6-month equity cap;
the draws themselves; the type spread; the b calibration to FHS's 41% entrant deficit at age 0;
the Taylor gap u − u* averaging zero; the profit-pool identity (its terms are genuine);
job-to-job moves in part (φ).
**Genuine:** survival levels and shape, hazards by age and size, size by age, the wage-bill share
and margin, unemployment, Phillips and Beveridge curves, wage-change frequencies, the solvent
share and causes of exit, the noise ÷ spread ratio, selection of types, the entry flow.

## 8. Risks

- **Owners' income against the outside option:** without `working_owner` a one-worker firm must
  earn over half a wage to pass the Hamilton threshold, so layers 1–2 and `learning_no_owner`
  may close most small firms; with it the owner's own unit counts. Report both.
- **Retained cash lowers demand:** equity and buffers in firm cash are not spent (the 3-month
  reserve cut nominal output about 6%). Watch the pool, not only survival.
- **Few vacancies:** if wages exceed marginal revenue, firms post none and wages fall only by
  slow cuts; prices should rise as output falls and reopen hiring. Report the transient.
- **Learning too fast:** posted wages cut profit noise by about a third, perhaps below the 4–8
  fit range. Measured, not offset. Class shares will move, as with capital A.

## 9. Left to the builder

Builder: where the new configs and state live (a `survival.py` beside `capital.py` is natural);
the exact month steps for raises, draws and belief updates; whole-coin rounding of draws, the
buffer and pro-rata creditor shares; the Kalecki decomposition's residual terms; whether plan B
runs need 480 months for enough 10-year firms at risk; how V/U's slope is stated. Owners
produce under `working_owner` (decided); it is off in layers 1–2.

## Amendment 1 (2026-12-04): rule defects found by the plan A run

The plan A run (docs/results/11-survival-a.md, first version) made survival worse: 1-year
survival 3% in `books`, unemployment 69% in `wages`, and the layer-1 arms never reach a steady
state. Every identity was exact; the final review traced the collapse to five rules that no real
owner, worker or bank would follow. They replace the text above where they differ. No new
parameter is added.

- **R1, Vacancy and Firing (marginal revenue).** n_MR uses the exact revenue gain of the m-th
  worker under the node's own clearing rule (price = spending ÷ units):
  S·[q_m/(Q_o+q_m) − q_{m−1}/(Q_o+q_{m−1})], with S = p̂ × node units and Q_o the other firms'
  units last month. The old p(1−s)Δq held today's share s fixed for every m, so n_MR was 0 or
  everyone.
- **R2, the price estimate.** p̂ is the node's revenue per unit over the last `firing_window`
  months (window spending ÷ window units; the mean price where no unit sold), for every firm, young or old, and for founding (`_may_found` applies the same marginal-revenue
  rule at m = 1). Vacancies use it alone (no min with last month). One month of one firm's sales
  made hiring, firing and founding follow a price cobweb and select founders on price peaks.
- **R3, the founding wage.** A founder posts the wage its first hire asks (the seeker's
  reservation wage, rounded up to a whole coin), at most the local mean posted wage. This is the
  channel by which unemployment lowers wages; the annual reset, removed from slack, had left
  none, and its zero floor ratcheted wages up against fixed nominal spending.
- **R4, affordability.** `_affordable_staff` counts the revenue the n kept workers will earn,
  R(n) = p̂ × q(n), not the old staff's trailing revenue (0 for a new firm).
- **R5, layoffs under the books.** A layoff decided at step 6c takes effect at once, before the
  month's work, and owes no final pay for a month not worked. Final pay is owed for time worked
  only. The distress rule stays: a wage unpaid closes the firm.

Labels: R1–R5 are corrections of the rules, not targets; the results are reported against the
§7 targets as before.

Rulings made while implementing Amendment 1:

- **R1, an empty market.** When a node sold nothing last month, S = p̂ × 0 = 0 would stop every
  founding and hire there for good. A unit sold into an empty market earns p̂ (the limit of the
  clearing rule with no other seller).
- **R5, final pay at month granularity.** Wages are paid by the month. A layoff decided at step 6c
  owes nothing; a worker who leaves later in the month is owed the month's wage. Pay pro rata to
  days worked would clash with the one-wage-per-month rule.
- **R3 lives under `wage_search`.** A founding happens when a seeker's search fails, so every
  founder knows what its first worker asks; the `search` step therefore includes R3.

## Amendment 2 (2026-12-04): plan B pre-flight

- **What the owner learns (layer 3).** Once the owner works in the firm, profit per producing
  person falls mechanically with each hire (roughly p − w·s/(s+1)), by more than the type spread,
  so a firm that lays off staff would look like a worse firm. The owner filters instead real
  value added per producer: (revenue − profit tax − wear − interest paid) ÷ price index ÷
  producers. Expected monthly profit = v̂ × price index × producers − posted wage × staff. The
  prior and its sd are stated on the same quantity (prior sd = type sd × p̂ ÷ price index).
- **The exit test (layer 3).** An owner who could close and keep the firm's net liquidation
  value L (firm cash + haircut book value of capital − debt owed) earns r·L on it, at the monthly
  deposit rate of the firm's bank. It closes as `outside_option` when expected profit < outside
  option + r·L, and only when the firm's assets cover its debt (a solvent closure). The return on
  L belongs with the outside option; the spec's "profit + r·L" had the sign wrong.
- **Continuation under learning.** Under `learning_exit` the owner's injection test is the same
  belief test: it injects only if it would not close.

## Amendment 3 (2026-12-04): one occupational choice at both margins (layer 5)

A diagnosis of the `founding` arm (firm heads 59% of agents, a churning founding/exit sawtooth)
found no code defect; it found the founding and exit tests valuing the same choice differently.
They now share one comparison.

- **One valuation.** An agent's value of owning = expected monthly profit + h_i × w̄ × (1 − u);
  its value of not owning = its outside income. It founds when owning is worth more than not
  owning plus r × the founding stake, and an owner closes (`outside_option`) when owning is
  worth less than not owning plus r × L. With h_i = `outside_h` this is the Amendment 2 exit
  test plus the welfare term below.
- **Outside income.** For an agent without a job: w̄ × (1 − u) + u × b, where b is last month's
  welfare per recipient (the treasury pays non-owners without work; a founder gives it up). For
  an employee: its own posted wage. Wages and welfare enter net of the taxes they bear, as
  profit is net of profit tax.
- **Same statistics.** w̄ (node mean posted wage), u (searching share) and b are published once a
  month at step 6c, and both tests read those values. The exit test at 10b no longer sees the
  u that this month's founding wave just lowered.
- **Search before founding.** An agent without a job searches first. It weighs founding only if
  no acceptable offer came, so the vacancies on offer are part of its choice set. An employee
  weighs founding against its own wage as before.
- **The solo founder's wage (S10) is the going asking wage.** It is recomputed every month at
  step 6c while the firm is solo: min(local mean, median reservation wage of the searching
  seekers nearby), or the local mean when nobody searches nearby. It is not fixed at founding.

Not changed: the h_i calibration (median 0.35, log sd 0.5). The diagnosis found that owners'
realised sacrifice is already about 0.30 of w̄(1 − u), and that a lower median moves heads/N
little. It is reported. Also not changed: production has constant returns and no fixed
operating cost, so one producer alone is as productive as one inside a staffed firm. That is
reported as the main open question for layer 5, not patched.

## Amendment 4 (2026-12-04): final review of plan B

- **The owner learns pre-tax value added.** The profit tax deducts wages, so value added taken
  after that tax carries a wage tax shield that grows with staff × wage, about a fifth of v for
  staffed firms. The owner instead filters v = (revenue − wear − interest paid) ÷ price index ÷
  producers, a measure of productivity and demand. Expected monthly profit = (v̂ × price index ×
  producers − posted wage × staff) less the profit tax on it (the tax applies when that profit
  is positive), so it stays an after-tax figure, as Amendment 3 compares it.
- **The outside option's u counts the labour force only.** The u in w̄(1 − u) + u·b is the
  chance a non-owner is without a job: seekers ÷ (seekers + employees), with owners excluded as
  §5 excludes working owners. It applies only to the outside option. Plan A's searching-share
  measures, which the Taylor rule and the records use, are unchanged.

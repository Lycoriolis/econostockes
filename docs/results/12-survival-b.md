# Firm survival, plan B: the working owner, types, learning, customers and founding

Every measured number below comes from `results/survival_b.json`, written by `uv run python -m
experiments.survival_b --workers 8 --out results` at commit a40b71b, after spec Amendments 2 to 4,
the audit fixes of 977a0c6 and the fixes of an outside review (the note below; 1,000 agents, 10
nodes, 360 months with the first 120 discarded, `size`; seeds 0 to 4, `seeds`; 16 arms of five seeds
each, 80 runs, `run_seconds`; wall time 1,182 s, `wall_time_s`). `results/` is git-ignored, so the
command regenerates the file; the runs are deterministic. `uv run python -m
experiments.trace_survival_b` recomputes every number in this document from the JSON's `rows`, and
first asserts that its means and paired differences equal the JSON's `summary` and `steps`. Where a
number is not a field of the JSON but is computed from its fields, the text says "computed" and
gives the method. A few numbers come from diagnostics made while the code was written, at a quick
size and on earlier code. They are marked "development diagnostic" and are not in this JSON.

**Re-run on 2026-12-09 after fixes 3.1 and 3.3 of the outside review.** An outside review of the
code found two errors in the model's books that every arm here reaches. Fix 3.1: step 1c booked only
the whole coins of each month's write-down, so wear under a coin a month never became a cost, and an
order that bought no unit was never one either; each head now carries its unbooked milli-coins from
month to month, and the coins of an order that buys no unit become the next month's wear. Fix 3.3
takes a bail-in cut of a books firm's cash out of its undrawn profit, which the owner could
otherwise still draw. Every arm here holds capital and keeps firm books. The command was run again
at commit a40b71b, after plan A's (`11-survival-a.md`), and every number below and every statement
about the seed spread were derived again from the new JSON; `uv run python -m
experiments.trace_survival_b` passes on it. The previous version of this document quoted the run at
commit 72f8c5b (wall time 1,579 s), whose `books_matches_survival_a` was null, and a re-run on
2026-12-08 at commit e6fb55b that changed no other field and made that check true. Against that run
(its figures are quoted only in this note):

- Every arm moved. All seven checks are true, `books_matches_survival_a` included.
- The headline levels. In `founding` employer survival at a year was 25.1 ± 9.9% and is 22.0 ± 6.9%,
  at five years 11.8 ± 9.5% and 7.05 ± 2.6%; survival of all new firms at a year 6.04 ± 1.8% and
  5.61 ± 1.6%; the solo share 78.9 ± 3.0% and 79.4 ± 2.0%.
- **Findings:** results now outside their previous seed spread (the new mean more than one previous
  sd from the old one), none isolated. In `founding` labour-force unemployment fell from 43.0 ± 2.8%
  to 39.3 ± 2.4%, and first-year firms are smaller (0.438 ± 0.11 staff before, 0.300 ± 0.070 now):
  fewer entrants ever hire (12.5 ± 2.1% before, 9.72 ± 2.0% now, computed) and size at ages 2–5 is
  11.2 ± 4.8 times the first year's (5.77 ± 2.2 before, computed). In `founding` too, founders
  employed the month before rose from 80.1 ± 1.6% to 83.6 ± 4.5% (computed), the price drift from
  0.923 ± 0.16 to 1.28 ± 0.25, and banks now fail (8 failures on seed 0, none before). In `learning`
  the hazard at 10–20 years fell from 1.10 ± 0.22% to 0.824 ± 0.24% a month, so the rise after age
  10 is gone (section 4); survival at ten years fell from 0.595 ± 0.032% to 0.498 ± 0.069%, and the
  Phillips correlation went from −0.200 ± 0.065 to 0.0317 ± 0.39. In `books_owner` survival at a
  year fell from 99.0 ± 0.33% to 98.4 ± 0.80% and the first-year hazard rose from 0.0799 ± 0.027% to
  0.134 ± 0.067% a month. In `types` capitalist revenue fell from 41,106 ± 218 to 40,122 ± 220 coins
  a month and the mean price from 32.6 ± 0.31 to 31.7 ± 0.20. The `books` column is plan A's `books`
  arm, whose moves document 11 reports; among them, bank failures rose from 4.80 ± 5.1 to 18.2 ± 22
  a run, 56 of them on seed 2. The rest are moves of one to a few previous sds in hazards, sizes,
  exit counts, pool terms and sweep readings.
- Wording that changed with the spread. `books_owner` now has fewer bank failures than `books`, a
  step inside the spread (12.0 ± 3.9 against 4.80 ± 5.1 before, 9.40 ± 7.8 against 18.2 ± 22 now;
  section 2). A wider type spread (sd 0.35) now raises the solo share beyond the spread (1.99 ± 2.4
  points before, 2.02 ± 1.6 now), and faster-moving types (ρ 0.99) now lower it beyond it
  (−1.62 ± 2.2 before, −1.70 ± 0.75 now; section 3). In the h_i dispersion sweeps, log sd 0.25 now
  lowers the solo share beyond the spread (−1.08 ± 2.5 points before, −3.89 ± 3.0 now), and log sd 1
  no longer moves survival at a year, employer survival at a year or the solo share beyond it
  (−3.36 ± 1.7, −10.9 ± 7.9 and −3.42 ± 2.6 before; −2.27 ± 2.4, −3.79 ± 9.3 and −2.22 ± 3.6 now;
  section 6). `founding`'s Beveridge correlation is now negative beyond the spread, the expected
  sign (−0.251 ± 0.30 before, −0.180 ± 0.10 now), and `books`' positive beyond it (0.235 ± 0.25
  before, 0.153 ± 0.069 now; section 9). In the tables, the `founding` step now moves labour-force u
  and noise ÷ spread beyond the spread and the hazard at age 1 inside it, the `learning_no_owner`
  step now moves noise ÷ spread beyond it, the `types_flat` step now moves first-year size inside
  it, and the sd 0.15 sweep now moves heads inside it. At 120 months `books` and `customers` now
  have four seeds and `founding` five (section 1). Several steps change sign inside their spread.
- The rows now also carry `mean_unit_price`, the coins paid per unit sold (finding 3.2 of the
  review), beside the price level `mean_price` that this document reads.

"a ± b" is the mean and sample standard deviation (ddof 1) over the five seeds, as stored in
`summary` (`mean`, `sd`, `n`); n is 5 unless a cell says otherwise. **Steps are paired by seed**: an
arm and its baseline share the graph and the generator keys of each seed. The per-seed difference
arm − baseline is taken first, and its mean ± sd is given (`steps`, or "computed" from `rows` for
pairs that are not a step of the JSON). A step **exceeds the seed spread** when its mean is larger
than its sd. Explanations are labelled **tested** (a run isolates the cause), **likely** or
**consistent with** (not isolated). **Mechanical** marks a result that follows from the model's
rules. Shares, rates, survival and hazards are in percent (the field × 100); money is in coins; pool
terms are monthly means in coins.

## 1. Setup

**The question.** The firm-survival design
(`docs/superpowers/specs/2026-11-29-firm-survival-design.md`) builds survival from causes, in
five layers. Plan A (`docs/results/11-survival-a.md`) measured layers 1 and 2: the labour market
and the firm's books. Plan B adds the working owner and layers 3 to 5, each behind a switch that
defaults off, and measures them against spec section 7 (the JSON's `targets`):

- **The working owner** (`working_owner`). The owner of a capitalist firm produces like a worker
  and counts as employed. A firm with no employee is a solo (nonemployer) firm. It keeps producing
  and selling, so it is never dormant.
- **Layer 3, types and learning** (`firm_types`, `learning_exit`). Each firm draws a type θ at
  founding: log θ ~ N(0, 0.25²) from the stationary law, then AR(1) with monthly ρ = 0.995.
  Spending at a node is shared in proportion to units × appeal, with appeal = θ. Under learning
  the owner runs a Kalman filter on its firm's real value added per producer, and the exit test
  compares owning with not owning (below).
- **Layer 4, customer capital** (`customer_capital`). A firm builds a stock Z of past units sold,
  decaying at 1.74% a month. Appeal is θ × ((Z + b ḡ) ÷ (Z̄ + b ḡ))^0.92. The walk-in term b is set
  so that a new firm's appeal is 41% of a stationary old firm's at equal type (FHS).
- **Layer 5, founding as occupational choice** (`occupational_founding`). Plan A's H1 founding
  draw is retired. Any agent without a firm weighs founding against its outside income, using its
  own threshold h_i: lognormal, median 0.35, log sd 0.5.

**Amendments 2 to 4** changed the spec during plan B. Each fixed a rule that the review or a
diagnosis found inconsistent. None was a target, and none was set to move a result.

- **Amendment 2 (pre-flight).** Once the owner works, profit per producing person falls with each
  hire, by more than the type spread. So the owner filters **real value added per producer**
  instead. Expected profit is v̂ × P × producers − posted wage × staff. The exit test now puts the
  return on the firm's net liquidation value L (firm cash + haircut book − debt), at the monthly
  deposit rate, **with the outside option**: an owner who could cash out more needs more profit to
  stay. The spec's earlier "profit + r·L" had the sign wrong. Under learning the owner injects
  money only if it would not close.
- **Amendment 3 (layer 5).** A diagnosis of the first `founding` arm found heads at 59% of agents
  and a founding/exit sawtooth. It found no code defect: the founding test and the exit test
  valued the same choice differently. Now both use one valuation:
  - **owning** = expected profit + h × w̄(1 − u);
  - **not owning** = outside income: the agent's own posted wage if employed, else
    **w̄(1 − u) + u·b**, with b last month's welfare per recipient;
  - an agent founds when owning > not owning + r × stake, and an owner closes (`outside_option`)
    when owning < not owning + r × L;
  - wages and welfare enter net of their taxes, as profit does;
  - w̄, u and b are published once a month at step 6c, and both tests read them;
  - an agent without a job searches first and weighs founding only if no acceptable offer came;
  - a solo firm's wage is recomputed every month.

  Not changed: the h_i calibration. Also not changed: constant returns with no fixed operating
  cost (section 6).
- **Amendment 4 (final review).** The owner learns **pre-tax** value added. After-tax value added
  carried a wage tax shield that grew with staff. Expected profit is then taxed when positive. The
  outside option's u is now **labour-force unemployment**, seekers ÷ (seekers + employees), with
  owners excluded. This u is used in the outside option only; plan A's searching share, which the
  Taylor rule and the records use, is unchanged. Both changes lowered founding at a quick size;
  they are logic corrections, not tuning.

**Rulings that shape the reading** (the plan's ledger):

- The prior's scale is one real unit.
- v is deflated by this month's price level.
- R₀'s fallback is the Poisson variance of one producer's output.
- â compares like with like: the firm's own-price window against the node's price over the same
  months. Its remaining sampling noise is genuine, so the `types_flat` control (type sd 0)
  separates the type spread from that noise.
- `employer_survival` dates a spell from the firm's first month with an employee (BLS BED birth).
- The outside option's u is economy-wide, not per node.

**The arms** (`arms`, `survival`; each step against `baselines`). Every arm is plan A's `books`
arm with plan B's switches added:

| arm | what it adds | baseline |
|---|---|---|
| `books` | plan A's top, rerun | – |
| `books_owner` | + the working owner | `books` |
| `types` | + types and appeal clearing (layer 2's exit kept) | `books_owner` |
| `types_flat` | `types` with type sd 0 (θ ≡ 1) | `types` |
| `learning` | + the belief exit against the outside option (layer 3) | `types` |
| `learning_no_owner` | `learning` without the working owner | `learning` |
| `customers` | + customer capital (layer 4) | `learning` |
| `founding` | + occupational founding (layer 5; plan B's top) | `customers` |
| `types_type_sd_*`, `types_type_rho_*` | type sd 0.15 / 0.35, ρ 1 / 0.99 | `types` |
| `learning_outside_h_*` | h 0.2 / 0.5 | `learning` |
| `founding_h_dispersion_*` | log sd of h_i 0.25 / 1 | `founding` |

**Measures.** They cover capitalist firms in months 121 to 360, as in plan A, with these changes
under the working owner:

- **Survival is read two ways.**
  - **All firms** (`survival_*`): a solo firm is alive.
  - **Employer firms** (`survival_employer_firms_*`, the BLS comparison): the spell runs from the
    firm's first month-end with at least one employee, and births in the window are counted
    whenever the firm was founded.
  - Plan A's employer reading, which ends a firm at its first dormant month, ends a working-owner
    firm at its first solo month. It is kept in the `books` rows only.
- **Hazard by size** (`hazard_size_b`) counts 0, 1–4 and 5+ employees at month t, with the exit in
  t + 1.
- **Size by age** is the mean staff (employees; the owner is not counted) of the firms alive.
- **Heads and the labour force.** `heads_share` is firm heads ÷ agents. `solo_share` is solo
  firms ÷ live capitalist firms. `labour_force_u` is seekers ÷ (seekers + employees).
- **Noise ÷ spread** (`noise_spread_ratio`) uses the owner's monthly observation of value added
  per producer, unweighted. It is the pooled within-firm sd over the sd of the firm means, taken
  over firms with at least 2 observations. Observations exist only under `learning_exit`.
- **Entrant type gap** (`entrant_type_gap`) is the mean log θ of firm-months aged 12 months or
  less minus the mean over all firm-months.
- **Owners' realised sacrifice** (`owner_sacrifice`) is (w(1 − u) + u·b − draws) ÷ w per firm.
  It is approximate, because w, u and b are economy-wide (u is the searching share, not the
  labour-force u) and draws stand in for the owner's income.

**Checks.** All seven `checks` are true:

- the money identity and every bank's books, exact every month of every run (`identity_exact`,
  `bank_books_exact`);
- the capital identity (`capital_identity_exact`);
- firm cash changing only by its booked flows (`firm_cash_exact`);
- the profit-pool identity (`pool_exact`);
- no agent money or firm cash below 0 (`nonnegative`);
- the `books` rows equal plan A's `books` rows field by field on every seed, over the fields present
  in both (`books_matches_survival_a`). The check reads plan A's `results/survival_a.json` and is
  null when that file is absent; plan A was run first on the same commit (`11-survival-a.md`), and
  the check is true. The `books` column below is plan A's `books` arm (survival at 12 months
  56.5 ± 4.5).

## Results at a glance

| measure | target | `books` | `books_owner` | `types` | `learning` | `customers` | `founding` |
|---|---|---|---|---|---|---|---|
| survival 12 m, all firms % | – | 56.5 ± 4.5 | 98.4 ± 0.80 | 98.7 ± 1.0 | 2.19 ± 0.33 | 0.0621 ± 0.063 | 5.61 ± 1.6 |
| survival 60 m, all firms % | – | 3.63 ± 1.5 | 96.7 ± 1.1 | 95.8 ± 2.0 | 0.792 ± 0.13 | 0.0186 ± 0.0095 | 1.37 ± 0.71 |
| employer firms 12 / 60 / 120 m % | 79.6 / 50.6 / 34.7 | 56.5 / 3.63 / 0.252 (n = 4) | 98.4 / 96.7 / 90.9 | 98.7 / 95.7 / 93.8 | 2.19 / 0.792 / 0.498 | 0.0621 / 0.0186 / 0.0174 (n = 4) | 22.0 ± 6.9 / 7.05 ± 2.6 / 4.93 ± 2.1 |
| hazard at age 1 %/month | 2.03 | 5.88 ± 0.28 | 0.0233 ± 0.013 | 0.0520 ± 0.048 | 3.69 ± 0.43 | 3.24 ± 3.7 | 5.02 ± 2.0 |
| exit rate %/month | 0.6–0.9 | 4.96 ± 0.40 | 0.0760 ± 0.015 | 0.0407 ± 0.0038 | 33.8 ± 1.9 | 84.5 ± 1.9 | 22.5 ± 3.6 |
| firm heads % of agents | – | 23.1 ± 2.2 | 57.5 ± 1.7 | 62.8 ± 2.1 | 9.71 ± 0.42 | 12.9 ± 0.20 | 17.6 ± 1.5 |
| heads ÷ (heads + workers) % (computed) | 10–15 | 26.1 ± 2.4 | 60.1 ± 1.7 | 65.1 ± 2.1 | 11.1 ± 0.54 | 17.4 ± 0.48 | 26.0 ± 2.5 |
| solo share of firms % | ≈80 | 0 ± 0 | 56.5 ± 1.2 | 86.5 ± 1.0 | 2.01 ± 0.55 | 0.524 ± 0.68 | 79.4 ± 2.0 |
| labour-force u % | – | 15.0 ± 0.32 | 10.4 ± 0.47 | 9.45 ± 0.33 | 14.2 ± 0.84 | 29.8 ± 1.6 | 39.3 ± 2.4 |
| solvent share of exits % | ≈33 | 87.6 ± 2.9 | 57.7 ± 6.8 | 47.4 ± 8.2 | 99.3 ± 0.047 | 100.0 ± 0.0053 | 99.3 ± 0.25 |
| noise ÷ spread | 4–8 | – | – | – | 2.05 ± 0.15 | 1.87 ± 0.22 | 3.01 ± 0.45 |
| size 24–60 m ÷ 0–12 m (computed) | ≈4 | 1.18 ± 0.070 | 0.827 ± 0.051 | 0.770 ± 0.25 | 3.56 ± 0.38 | 38.5 ± 5.4 | 11.2 ± 4.8 |

Fields: `survival_12m`, `survival_60m`, `survival_employer_firms_*`, `hazard_age.12_24`,
`exit_rate`, `heads_share`, `worker_share`, `solo_share`, `labour_force_u`, `exit_shares.solvent`,
`noise_spread_ratio`, `size_age.*`. In every arm but `founding`, every entrant hires at founding:
H1's founder takes a worker. So every entrant is an employer firm (computed: `employer_firms` ÷
`entrants` = 100 ± 0), and the two survival readings coincide, except in `types`, where they differ
in the third digit (95.8 against 95.7 at five years). The row above gives the sds once. In
`founding` 9.72 ± 2.0% of entrants ever have an employee. In `books`, plan A's first-dormant
employer reading is 37.8 ± 4.0 / 2.58 ± 1.1 / 0.214 ± 0.15 (n = 4)%. At 120 months the table's
readings for `books` and `customers` also have four seeds (n = 4): on seed 3 neither is defined. The
self-employment benchmark is a share of the employed, so heads are set against heads + workers
(computed per seed; `heads_share` ÷ (`heads_share` + `worker_share`)).

**No arm meets the survival targets, and plan B's arms miss them on opposite sides.**

- Without a voluntary exit (`books_owner`, `types`) almost no firm closes. In `books_owner` 98.4% of
  new firms are alive at a year and 90.9% at ten.
- With the learning exit (`learning`, `customers`) almost every new firm closes at its first test.
- Plan B's top (`founding`) keeps 22.0 ± 6.9% of new employer firms at a year against 79.6%, and
  5.61 ± 1.6% of all new firms.

Two results move toward the data:

- **The hazard now falls with age** in every arm with the learning exit, at least to age 10 (section
  4). The level stays above the target: at age 1 it is 5.02 ± 2.0% a month in `founding` against
  2.03%.
- **The solo share is at the Census figure in `founding`**: 79.4 ± 2.0% of firms have no employee,
  against about four in five.

Firm heads are 26.0 ± 2.5% of the employed in `founding`, about twice the 10–15% self-employment
rate. Labour-force unemployment there is 39.3 ± 2.4%.

## 2. The working owner

| measure | `books` | `books_owner` | step |
|---|---|---|---|
| survival 12 m % | 56.5 ± 4.5 | 98.4 ± 0.80 | 41.9 ± 4.2 |
| survival 60 m % | 3.63 ± 1.5 | 96.7 ± 1.1 | 93.0 ± 2.4 |
| survival 120 m % | 0.252 ± 0.19 (n = 4) | 90.9 ± 2.1 | – |
| hazard 0–12 m %/month | 4.31 ± 0.52 | 0.134 ± 0.067 | −4.18 ± 0.50 |
| hazard at age 1 %/month | 5.88 ± 0.28 | 0.0233 ± 0.013 | −5.86 ± 0.29 |
| exit rate %/month | 4.96 ± 0.40 | 0.0760 ± 0.015 | −4.89 ± 0.41 |
| entrants a run | 2,786 ± 510 | 293 ± 22 | – |
| firm heads % of agents | 23.1 ± 2.2 | 57.5 ± 1.7 | 34.4 ± 1.4 |
| solo share % | 0 ± 0 | 56.5 ± 1.2 | 56.5 ± 1.2 |
| labour-force u % | 15.0 ± 0.32 | 10.4 ± 0.47 | −4.66 ± 0.50 |
| searching unemployment % of agents | 11.5 ± 0.45 | 4.43 ± 0.26 | −7.11 ± 0.48 |
| size 0–12 / 12–24 / 24–60 m | 2.63 / 3.09 / 3.10 | 1.09 / 0.897 / 0.901 | −1.54 ± 0.27 (0–12) |
| wage-bill share % | 72.0 ± 0.62 | 27.2 ± 1.2 | −44.8 ± 1.4 |
| founding stake, months (median) | 3.08 ± 0.42 | 6.00 ± 0 | – |

Fields: `survival_*`, `hazard_age.*`, `exit_rate`, `entrants`, `heads_share`, `solo_share`,
`labour_force_u`, `searching_unemployment`, `size_age.*`, `wage_bill_share`,
`founding_stake.median`.

**Once the owner works, firms almost never close.** Survival at 12 months rises by 41.9 ± 4.2
points, to 98.4%, and at 60 months by 93.0 ± 2.4, to 96.7%. Both readings are far above the targets.
The exit rate is 0.0760% a month, against the BDS 0.6–0.9%. This is **mechanical**:

- A solo firm produces, so it is never dormant, and `solvent_dormant` cannot fire.
- Plan B's switches up to `types` keep layer 2's trailing loss test: 6 loss months in a row. An
  owner whose own unit brings in revenue and who pays no wage rarely makes 6 losses in a row.
- What exits remain are few: 61.2 ± 18 `solvent_loss` closures a run, 47.0 ± 14 of them with no
  staff, and 37.8 ± 16 at ages 120–240 months. There are also 33.4 ± 5.4 `distress_loan` closures a
  run.
- The solvent share, 57.7 ± 6.8%, rests on about 104 exits a run (computed from `exits.*`).

**The solo sector and the heads.** 56.5 ± 1.2% of firms have no employee, and heads are 57.5 ± 1.7%
of agents (60.1 ± 1.7% of the employed, against 10–15%).

- Firms do not grow: mean staff falls with age, 1.09 in the first year against 0.901 at ages 2–5
  (0.827 ± 0.051 times, computed per seed).
- Entry falls to 293 ± 22 firms a run, since almost no firm leaves.
- The founding stake reaches the 6-month cap for the median founder, 6.00 ± 0 (**mechanical**: the
  cap binds).
- **Consistent with** absorbing solo firms: without a voluntary exit, an owner who lays off its
  staff stays solo. The ledger's Task 2 review measured this on seed 0 at a quick size, and ruled it
  a result of an arm without a voluntary exit.

**Banks fail less often than in `books`, inside the spread.** There are 9.40 ± 7.8 bank failures a
run (per seed 6, 7, 3, 23, 8), against 18.2 ± 22 in `books` (per seed 9, 0, 56, 20, 6): the step,
−8.80 ± 25 (computed per seed), is carried by `books`' seed 2 (`11-survival-a.md`). Not isolated.

## 3. Types

| measure | `books_owner` | `types` | `types_flat` | step `types` − `books_owner` | step `types_flat` − `types` |
|---|---|---|---|---|---|
| survival 12 m % | 98.4 ± 0.80 | 98.7 ± 1.0 | 99.0 ± 0.43 | 0.353 ± 1.3 | 0.306 ± 1.2 |
| exit rate %/month | 0.0760 ± 0.015 | 0.0407 ± 0.0038 | 0.0526 ± 0.015 | −0.0353 ± 0.013 | 0.0119 ± 0.015 |
| solo share % | 56.5 ± 1.2 | 86.5 ± 1.0 | 66.2 ± 1.4 | 30.0 ± 1.4 | −20.2 ± 1.8 |
| firm heads % of agents | 57.5 ± 1.7 | 62.8 ± 2.1 | 62.2 ± 1.3 | 5.37 ± 2.2 | −0.622 ± 2.5 |
| labour-force u % | 10.4 ± 0.47 | 9.45 ± 0.33 | 10.3 ± 0.32 | −0.903 ± 0.54 | 0.859 ± 0.16 |
| size 0–12 m | 1.09 ± 0.081 | 0.802 ± 0.10 | 0.924 ± 0.064 | −0.290 ± 0.16 | 0.122 ± 0.14 |
| entrant type gap (log θ) | – | 0.0173 ± 0.024 | 0 ± 0 | – | −0.0173 ± 0.024 |
| wage-bill share % | 27.2 ± 1.2 | 28.1 ± 1.4 | 24.0 ± 0.87 | 0.822 ± 1.5 | −4.09 ± 1.6 |
| capitalist revenue, coins a month | 38,195 ± 320 | 40,122 ± 220 | 38,226 ± 238 | 1,928 ± 418 | −1,896 ± 421 |

Fields: `survival_12m`, `exit_rate`, `solo_share`, `heads_share`, `labour_force_u`,
`size_age.0_12`, `entrant_type_gap`, `wage_bill_share`, `pool.capitalist_revenue`.

**Types raise the solo share; their spread accounts for about two thirds of the rise.**

- Types raise the solo share by 30.0 ± 1.4 points, to 86.5%.
- `types_flat` keeps everything `types` adds except the type spread (θ ≡ 1). It lowers the share by
  20.2 ± 1.8 points. So **the type spread is tested**: it adds 20.2 points.
- The other 9.77 ± 1.5 points (computed, `types_flat` − `books_owner`) is **consistent with** the
  owner's â noise. The noise comes from a firm's own price read over few months. With θ ≡ 1, a firm
  whose â reads low lays off staff on noise alone.
- That residual also contains N10: the `types` step switches clearing to largest remainder, a
  rounding change of up to n − 1 coins a month at the top firm. The JSON cannot split it from the
  noise.

**Survival does not change.** Survival at 12 months is 98.7 ± 1.0% in `types`, a step of 0.353 ± 1.3
points, inside the spread; the exit rate moves by −0.0353 ± 0.013 points. Layer 2's exit is kept, so
a firm with a low type stays open (**mechanical**: no exit reads the type).

**No selection without a type-dependent exit.** The entrant type gap is 0.0173 ± 0.024, inside the
spread. Entrants draw θ from the stationary law (built in), and nothing removes low types. In
`types_flat` the gap is 0 (**mechanical**, θ ≡ 1).

**Noise ÷ spread is not measured here.** The owner's observation exists only under
`learning_exit`, so the ratio is null in `books_owner`, `types` and `types_flat`; section 4 gives
it.

**Type sweeps** (against `types`; steps in points):

| arm | survival 12 m % | solo % | heads % | labour-force u % | entrant type gap |
|---|---|---|---|---|---|
| `types` | 98.7 ± 1.0 | 86.5 ± 1.0 | 62.8 ± 2.1 | 9.45 ± 0.33 | 0.0173 ± 0.024 |
| type sd 0.15 | 99.0 ± 1.2 | 81.9 ± 1.7 (step −4.56 ± 2.5) | 64.6 ± 2.1 (step 1.81 ± 3.4) | 9.47 ± 0.24 | 0.00318 ± 0.0099 |
| type sd 0.35 | 98.5 ± 0.91 | 88.5 ± 1.2 (step 2.02 ± 1.6) | 61.7 ± 2.1 (step −1.09 ± 3.2) | 9.64 ± 0.14 | 0.0216 ± 0.034 |
| ρ 1 | 99.5 ± 1.1 | 89.1 ± 1.2 (step 2.62 ± 1.2) | 68.2 ± 1.7 (step 5.39 ± 2.7) | 10.1 ± 0.63 | 0.0161 ± 0.010 |
| ρ 0.99 | 99.5 ± 0.49 | 84.8 ± 1.2 (step −1.70 ± 0.75) | 59.5 ± 1.6 (step −3.38 ± 2.5) | 9.48 ± 0.46 | 0.00704 ± 0.031 |

Arm names are shortened: `types_type_sd_0.15`, `types_type_sd_0.35`, `types_type_rho_1`,
`types_type_rho_0.99`.

- **The type spread moves the solo share both ways**: a narrower spread lowers it by 4.56 ± 2.5
  points at sd 0.15, and a wider one raises it by 2.02 ± 1.6 at 0.35, both beyond the spread
  (**tested**, one setting each).
- **Fixed types (ρ 1)** raise the solo share by 2.62 ± 1.2 points and heads by 5.39 ± 2.7, both
  beyond the spread, and faster-moving types (ρ 0.99) lower them by 1.70 ± 0.75 and 3.38 ± 2.5, also
  beyond it. Both are **consistent with** how long low types persist.
- Survival at a year moves inside the spread in every sweep.

## 4. Learning

| measure | target | `types` | `learning` | `learning_no_owner` | step `learning` − `types` | step `learning_no_owner` − `learning` |
|---|---|---|---|---|---|---|
| survival 12 m % | 79.6 | 98.7 ± 1.0 | 2.19 ± 0.33 | 2.77 ± 0.35 | −96.5 ± 0.86 | 0.581 ± 0.44 |
| survival 60 m % | 50.6 | 95.8 ± 2.0 | 0.792 ± 0.13 | 0.532 ± 0.074 | −95.0 ± 2.0 | −0.260 ± 0.13 |
| survival 120 m % | 34.7 | 93.8 ± 3.0 | 0.498 ± 0.069 | 0.177 ± 0.061 | – | – |
| median life, months | – | – | 1.00 ± 0 | 1.00 ± 0 | – | – |
| hazard 0–12 m %/month | – | 0.104 ± 0.081 | 67.9 ± 2.7 | 61.4 ± 3.2 | 67.8 ± 2.7 | −6.51 ± 4.3 |
| hazard 12–24 m (age 1) | 2.03 | 0.0520 ± 0.048 | 3.69 ± 0.43 | 4.50 ± 0.30 | 3.64 ± 0.44 | 0.810 ± 0.69 |
| hazard 24–60 m | falling | 0.0670 ± 0.055 | 1.75 ± 0.32 | 3.33 ± 0.30 | – | – |
| hazard 60–120 m | falling | 0.0436 ± 0.025 | 0.899 ± 0.19 | 2.24 ± 0.63 | – | – |
| hazard 120–240 m | 0.43 at 21–25 yrs | 0.0412 ± 0.0039 | 0.824 ± 0.24 | 2.04 ± 0.50 | – | – |
| hazard, 0 / 1–4 / 5+ employees | falls with size | 0.0151 / 0.173 / 0.274 | 34.3 / 72.4 / 2.38 | – / 80.8 / 4.96 | – | – |
| exit rate %/month | 0.6–0.9 | 0.0407 ± 0.0038 | 33.8 ± 1.9 | 41.3 ± 2.1 | 33.8 ± 1.9 | 7.47 ± 3.0 |
| solvent share of exits % | ≈33 | 47.4 ± 8.2 | 99.3 ± 0.047 | 98.8 ± 0.083 | 51.9 ± 8.2 | −0.594 ± 0.12 |
| firm heads % of agents | – | 62.8 ± 2.1 | 9.71 ± 0.42 | 8.50 ± 0.22 | −53.1 ± 2.1 | −1.20 ± 0.35 |
| solo share % | ≈80 | 86.5 ± 1.0 | 2.01 ± 0.55 | 0 ± 0 | −84.5 ± 0.82 | −2.01 ± 0.55 |
| labour-force u % | – | 9.45 ± 0.33 | 14.2 ± 0.84 | 17.0 ± 1.2 | 4.75 ± 0.97 | 2.84 ± 1.4 |
| size 0–12 / 12–24 / 24–60 m | 6 → 24 | 0.802 / 0.721 / 0.631 | 4.03 / 17.2 / 14.3 | 4.71 / 18.3 / 17.8 | 3.23 ± 0.25 (0–12) | 0.676 ± 0.23 (0–12) |
| noise ÷ spread | 4–8 | – | 2.05 ± 0.15 | 2.24 ± 0.16 | – | 0.191 ± 0.18 |
| entrant type gap (log θ) | – | 0.0173 ± 0.024 | −0.163 ± 0.013 | −0.114 ± 0.012 | −0.180 ± 0.025 | 0.0485 ± 0.015 |

Fields: `survival_*`, `median_life`, `hazard_age.*`, `hazard_size_b.*` (sds in the JSON: in
`learning` 4.5, 2.1 and 0.30; in `learning_no_owner` a firm always has staff, so bin 0 is null),
`exit_rate`, `exit_shares.solvent`, `heads_share`, `solo_share`, `labour_force_u`, `size_age.*`,
`noise_spread_ratio`, `entrant_type_gap`.

**The learning exit closes almost every new firm at its first test.** Survival at 12 months falls by
96.5 ± 0.86 points, to 2.19%. The median life is one month. The hazard in the first year is
67.9 ± 2.7% a month. The closures are `outside_option` exits, 7,833 ± 586 a run:

- 7,210 ± 549 of them had exactly one employee the month before, that is, an H1 founder with its
  first hire;
- 7,658 ± 596 came in the firm's first year.

The hazard by size shows the same thing: 72.4 ± 2.1% a month at 1–4 employees, against 2.38 ± 0.30%
at 5 or more.

**Why they close is not isolated.** The test is: expected after-tax profit + h × w̄(1 − u) against
w̄(1 − u) + u·b + r·L.

- **h is not the margin.** Moving h from 0.35 to 0.2 or 0.5 moves survival at 12 months by
  −0.109 ± 0.099 and 0.0816 ± 0.33 points (**tested**, one setting each, section 9). The first is
  just beyond the spread, the second inside it; both are small beside the learning step's −96.5.
- **The bar is high.** Computed from the window means, a jobless agent's outside income is
  1.53 ± 0.0095 times the net mean posted wage, and welfare is 43.9 ± 0.34% of it. Welfare per
  recipient is 89.2 ± 5.0 coins against a net mean wage of 18.8 ± 0.18 (ratio 4.74 ± 0.30,
  `welfare_vs_wage`).
- An owner with one employee needs its expected profit to beat about one and a half net wages. The
  first-test closures are **consistent with** that bar; no arm removes welfare from the outside
  option.
- **Entry is still a draw here.** `learning` and `customers` still found firms by plan A's H1 draw,
  which does not look at the exit test the founder will face a month later (Amendment 3 mirrored the
  two tests only under `occupational_founding`). This is **likely** part of the churn.

**The hazard now falls with age, to age 10, and no longer rises after it.** In `learning` it goes
67.9 → 3.69 → 1.75 → 0.899 → 0.824% a month over ages 0–1, 1–2, 2–5, 5–10 and 10–20 years; the last
step, 0.899 ± 0.19 to 0.824 ± 0.24, is inside the spread of either. The first year is 18.6 ± 2.9
times age 1 (computed per seed). Plan A's `books` had no fall: 4.31, 5.88, 5.37, 5.68, 7.60.

- At age 1 the hazard is 3.69 ± 0.43%, 1.82 ± 0.21 times the 2.03% target (computed). It is
  2.18 ± 0.33 points below `books` (computed, `learning` − `books`).
- At 10–20 years it is 0.824%, against 0.43% at 21–25 years (the run's ages stop at 20).
- The fall is **consistent with** selection: the firms that pass the first tests are large (17.2
  staff at age 1) and of higher type.

**Selection of types is tested.** The learning step moves the entrant type gap by −0.180 ± 0.025, to
−0.163, beyond the spread. The step adds only the learning exit, so the exit selects higher types.

- Firm-months aged 12 months or less include every entrant's founding month. So entrants ÷
  firm-months (33.8 ± 1.9%, computed) is a lower bound on the young share.
- On that bound, young firms' mean log θ lies at least 0.246 ± 0.022 below older firms' (computed:
  gap ÷ (1 − the bound)).

**Size by age rises fourfold, by selection.** Mean staff goes from 4.03 in the first year to 17.2 at
age 1 and 14.3 at ages 2–5, 3.56 ± 0.38 times (computed per seed), near the benchmark's fourfold
rise. The levels differ from the benchmark's 6 → 24 employees. The measure averages over the firms
alive, and 72% a month of the small ones close. So the rise is **consistent with** selection on
size, not growth within firms; the JSON does not follow firms' growth.

**Solvent share: 99.3 ± 0.047%, against Headd's ≈⅓.** The `outside_option` exit is solvent by
construction: it fires only while the firm's assets cover its debt (**mechanical**). Distress is
rare: 0.628 ± 0.037% of exits are for wages and 0.0221 ± 0.014% for loans.

**Noise ÷ spread: 2.05 ± 0.15, against 4–8.** The measure is the data analogue (ruling): an owner's
monthly books per producer, unweighted, so for large firms it understates the noise. It is computed
over firms with at least two observations. Most firms in `learning` close after one, so the ratio
describes the survivors (**mechanical**, by the measure's definition). The spec expected posted
wages to push the ratio below the fit range (risk "learning too fast"); it is below.

**The belief stays above the observation.** These numbers come from development diagnostics, not
this JSON:

- Task 4's re-review measured beliefs 1.16 times observations at month 23 (quick size, seed 0),
  and traced it to the prior's pull (prior weight about 0.31) plus selection (about 0.06).
- The own-σ² estimator is biased up by producers × the predictive variance (pre-flight S5,
  mandated).
- The prior reads young firms alive last month (N19, survivorship as real founders face). The
  Task 6 diagnosis measured it about 22% optimistic: 18.3 coins against 15.0 realised at age 1,
  on code before Amendments 3 and 4.

None of the three is corrected.

**`learning_no_owner` and the spec's risk.** Section 8 of the spec warned that without the working
owner a one-worker firm must earn over half a wage to pass the test, so most small firms might
close, and asked for both arms.

- **Both close most small firms.** Survival at 12 months is 2.77 ± 0.35% without the owner and
  2.19 ± 0.33% with it. The step is 0.581 ± 0.44 points, just beyond the spread, and in the
  owner-less arm's favour.
- The hazard at 1–4 employees is 80.8 ± 3.0% a month without the owner, against 72.4 ± 2.1% with it.
- So the owner's own unit does not save the small firm under this outside option.
- **The arm's dormancy rule** (pre-flight S4): without the owner, a firm with no staff is tested
  with 0 producers and closes at its first test. No exit in this arm comes from a firm with no staff
  the month before (`exits_size.outside_option.0` = 0). **Consistent with** a firm closing in the
  month it empties.

## 5. Customers

| measure | target | `learning` | `customers` | step |
|---|---|---|---|---|
| survival 12 m % | 79.6 | 2.19 ± 0.33 | 0.0621 ± 0.063 | −2.13 ± 0.35 |
| survival 60 m % | 50.6 | 0.792 ± 0.13 | 0.0186 ± 0.0095 | −0.773 ± 0.13 |
| hazard 0–12 m %/month | – | 67.9 ± 2.7 | 98.6 ± 1.1 | 30.7 ± 3.4 |
| hazard at age 1 %/month | 2.03 | 3.69 ± 0.43 | 3.24 ± 3.7 | −0.456 ± 3.9 |
| hazard 24–60 / 60–120 / 120–240 m | falling | 1.75 / 0.899 / 0.824 | 0.751 / 0.481 / 0.409 | – |
| exit rate %/month | 0.6–0.9 | 33.8 ± 1.9 | 84.5 ± 1.9 | 50.7 ± 2.0 |
| entrants a run | – | 7,882 ± 605 | 26,270 ± 834 | – |
| size 0–12 m (staff) | 6 | 4.03 ± 0.20 | 1.13 ± 0.033 | −2.90 ± 0.20 |
| size 12–24 m | – | 17.2 ± 0.62 | 37.6 ± 17 | – |
| size 24–60 m | 24 | 14.3 ± 1.2 | 43.4 ± 6.5 | 29.1 ± 7.2 |
| size 60–120 / 120–240 m | – | 10.9 / 8.18 | 34.2 / 25.6 | – |
| size 24–60 ÷ 0–12 m (computed) | ≈4 | 3.56 ± 0.38 | 38.5 ± 5.4 | – |
| firm heads % of agents | – | 9.71 ± 0.42 | 12.9 ± 0.20 | 3.22 ± 0.48 |
| labour-force u % | – | 14.2 ± 0.84 | 29.8 ± 1.6 | 15.6 ± 1.5 |
| entrant type gap (log θ) | – | −0.163 ± 0.013 | −0.0328 ± 0.0060 | 0.130 ± 0.016 |
| noise ÷ spread | 4–8 | 2.05 ± 0.15 | 1.87 ± 0.22 | −0.186 ± 0.23 |
| mean price | – | 34.0 ± 0.59 | 50.1 ± 4.3 | 16.1 ± 4.2 |
| policy rate %/yr | – | 2.05 ± 0.19 | 7.06 ± 1.5 | 5.01 ± 1.5 |

Fields: `survival_*`, `hazard_age.*`, `exit_rate`, `entrants`, `size_age.*`, `heads_share`,
`labour_force_u`, `entrant_type_gap`, `noise_spread_ratio`, `mean_price`, `policy_rate`.

**Customer capital makes entry nearly hopeless and incumbents large.**

- 0.0621 ± 0.063% of new firms reach a year. The first-year hazard is 98.6 ± 1.1% a month.
- 26,270 ± 834 firms enter a run and almost all close at once: of 26,205 `outside_option` exits a
  run, 25,983 had one employee the month before, and 26,088 were in the first year.
- The few that pass grow very large: 37.6 staff at age 1 and 43.4 at ages 2–5, 38.5 ± 5.4 times the
  first-year mean (computed per seed), against fourfold.

**Consistent with** the entrant's appeal deficit: a new firm starts with Z = 0, so its appeal is
41% of a stationary incumbent's at equal type (built in through b). It sells its units at a lower
price per unit, its value added per producer starts low, and the owner closes at the first test
(section 4's bar). Not isolated: no arm varies b.

**The hazard at age 1** is 3.24 ± 3.7%, a step of −0.456 ± 3.9 from `learning`, inside the spread:
few firms reach age 1.

**Selection looks weaker than it is.** The entrant type gap is −0.0328 ± 0.0060, a step of
0.130 ± 0.016 toward zero.

- At least 84.7 ± 1.9% of firm-months are an entrant's founding month (computed, entrants ÷
  firm-months), so the "all firms" mean is mostly entrants.
- On that bound, young firms' mean log θ lies at least 0.215 ± 0.038 below older firms' (computed).
- **Mechanical**: the measure dilutes the gap when young firm-months dominate.

**Not measured: appeal by age.** The spec's genuine checks, appeal at ages 1–5 and 10–14 at 62%
and 68% of an old firm's (FHS), are not fields of this JSON, so they remain open. The 41% at entry
is built in.

**The horizon.** The stock decays at 1.74% a month, a time constant of about 57 months. The 120
discarded months are about 2.1 of them. So a firm alive from month 0 holds about 88% of its
stationary stock when the window opens (computed from the law, (1 − 0.0174)^120 ≈ 0.12; not
measured). Task 5's appeal of 0.57 at a quick 36-month run was before the stock built up. This run
does not have that problem, but it does not report appeal either.

**The nominal side.** Prices rise (mean price 16.1 ± 4.2) and the policy rate with them (5.01 ± 1.5
points), while searching unemployment rises by 13.1 ± 1.3 points. Not isolated.

## 6. Founding

| measure | target | `customers` | `founding` | step |
|---|---|---|---|---|
| survival 12 m, all firms % | – | 0.0621 ± 0.063 | 5.61 ± 1.6 | 5.55 ± 1.7 |
| survival 60 / 120 m, all firms % | – | 0.0186 / 0.0174 (n = 4) | 1.37 ± 0.71 / 0.688 ± 0.23 | 1.36 ± 0.72 (60 m) |
| employer firms 12 m % | 79.6 | 0.0621 ± 0.063 | 22.0 ± 6.9 | 21.9 ± 6.8 |
| employer firms 60 m % | 50.6 | 0.0186 ± 0.0095 | 7.05 ± 2.6 | 7.03 ± 2.6 |
| employer firms 120 m % | 34.7 | 0.0174 ± 0.0084 (n = 4) | 4.93 ± 2.1 | – |
| hazard 0–12 m %/month | – | 98.6 ± 1.1 | 41.9 ± 4.5 | −56.6 ± 5.3 |
| hazard 12–24 m (age 1) | 2.03 | 3.24 ± 3.7 | 5.02 ± 2.0 | 1.78 ± 3.8 |
| hazard 24–60 / 60–120 / 120–240 m | falling to 0.43 | 0.751 / 0.481 / 0.409 | 2.32 / 0.856 / 0.585 | – |
| hazard, 0 / 1–4 / 5+ employees | falls with size | 41.5 / 98.8 / 1.34 | 25.9 ± 4.4 / 16.8 ± 3.3 / 2.30 ± 0.56 | – |
| exit rate %/month | 0.6–0.9 | 84.5 ± 1.9 | 22.5 ± 3.6 | −62.0 ± 3.0 |
| entry rate %/firm-month | – | 84.7 ± 1.9 | 22.6 ± 3.6 | – |
| occupational foundings a month | – | 0 ± 0 | 39.4 ± 3.6 | 39.4 ± 3.6 |
| firm heads % of agents | – | 12.9 ± 0.20 | 17.6 ± 1.5 | 4.66 ± 1.4 |
| heads ÷ (heads + workers) % (computed) | 10–15 | 17.4 ± 0.48 | 26.0 ± 2.5 | – |
| solo share % | ≈80 | 0.524 ± 0.68 | 79.4 ± 2.0 | 78.9 ± 2.0 |
| labour-force u % | – | 29.8 ± 1.6 | 39.3 ± 2.4 | 9.44 ± 2.7 |
| searching unemployment % of agents | – | 25.9 ± 1.4 | 32.4 ± 1.8 | 6.54 ± 2.0 |
| size 0–12 / 12–24 / 24–60 m | 6 → 24 | 1.13 / 37.6 / 43.4 | 0.300 / 1.72 / 3.16 | −40.3 ± 6.0 (24–60) |
| noise ÷ spread | 4–8 | 1.87 ± 0.22 | 3.01 ± 0.45 | 1.15 ± 0.52 |
| entrant type gap (log θ) | – | −0.0328 ± 0.0060 | −0.0170 ± 0.010 | 0.0158 ± 0.012 |
| founding stake, months (median) | 6–8 | 5.12 ± 0.15 | 2.72 ± 0.037 | – |

Fields: `survival_*`, `survival_employer_firms_*`, `hazard_age.*`, `hazard_size_b.*`,
`exit_rate`, `entry_rate`, `occupational_foundings.per_month`, `heads_share`, `worker_share`,
`solo_share`, `labour_force_u`, `searching_unemployment`, `size_age.*`, `noise_spread_ratio`,
`entrant_type_gap`, `founding_stake.median`.

**Founding as a choice brings the solo share to the Census figure, and survival stays far below
the targets.**

- **The solo share is at the Census figure.** 79.4 ± 2.0% of firms have no employee, against
  nonemployers' four in five (Census Nonemployer Statistics). Most entrants never hire: 9.72 ± 2.0%
  of entrants ever have an employee (computed). The share emerges from the founding choice; no rule
  sets it.
- **Employer survival is far below the targets.** 22.0 ± 6.9% of new employer firms are alive at a
  year, 7.05 ± 2.6% at five years and 4.93 ± 2.1% at ten, against 79.6 / 50.6 / 34.7%. Against
  `books`, employer survival at a year is 34.5 ± 8.0 points lower (computed, `founding` − `books`).
- **The hazard falls with age and with size.** By age it goes 41.9 → 5.02 → 2.32 → 0.856 → 0.585% a
  month. At age 1 that is 2.47 ± 0.99 times the target (computed). By size it goes 25.9 → 16.8 →
  2.30% a month for 0, 1–4 and 5+ employees, the expected order.
- **The exit and entry rates are about a fifth a month**, 22.5 ± 3.6 and 22.6 ± 3.6%, against the
  BDS 0.6–0.9%. Of 9,317 ± 898 `outside_option` exits a run, 8,786 ± 886 had no employee the month
  before and 8,860 ± 858 came in the first year: solo founders who close within months.

**Who founds.** 39.4 ± 3.6 agents found a firm each month. 83.6 ± 4.5% of founders were employed the
month before (computed from `foundings_by_status`: 7,906 ± 947 employed against 1,543 ± 408
unemployed a run), and none headed a firm. In the H1 arms the share is 17.2 ± 0.86% (`learning`).
This is **consistent with** the valuation:

- an employee compares owning with its own net wage;
- a jobless agent searches first, and then compares owning with w̄(1 − u) + u·b;
- the jobless figure is 1.52 ± 0.10 times the net mean wage, and welfare is 59.9 ± 1.2% of it
  (computed from the window means; approximate).

The JSON's targets give no figure for founders' prior status.

**Heads against self-employment.** Heads are 17.6 ± 1.5% of agents and 26.0 ± 2.5% of the employed
(computed), against a self-employment rate of about 10–15%: about twice the benchmark. They are
5.47 ± 3.0 points fewer than in `books` (computed), where H1 founding is a draw.

**Labour-force unemployment is 39.3 ± 2.4%.** Searching unemployment is 32.4 ± 1.8% of agents,
20.9 ± 1.4 points above `books` (computed). The model has no target for it; it is high by any
standard.

- **Welfare raises the bar as unemployment rises.** Welfare per recipient, 38.0 ± 3.1 coins, is
  above the net mean posted wage, 16.5 ± 1.3 (ratio 2.33 ± 0.34). The jobless outside option w̄(1 −
  u) + u·b therefore **rises** with u: its derivative is b − w̄ > 0 (reasoning from the rule). More
  unemployment makes not owning worth more, which raises the bar for founding and for staying open.
- This feedback is **consistent with** the high u. It is not isolated: no arm removes welfare from
  the outside option.
- Welfare above the net wage comes from plan A's policy calibration (`MIXED_ECONOMY_POLICY` pays the
  whole welfare budget to non-owners without work). It is a policy setting, reported, not changed.
  Across arms the ratio runs from 2.33 (`founding`) to 14.6 (`types_flat`); it is highest where few
  agents are unemployed.

**The nominal side is unstable across seeds.**

| seed | policy rate %/yr | mean price | price drift | heads % |
|---|---|---|---|---|
| 0 | 24.3 | 79.2 | 1.44 | 16.3 |
| 1 | 18.2 | 76.0 | 1.14 | 16.1 |
| 2 | 55.0 | 118 | 1.08 | 18.0 |
| 3 | 17.4 | 70.7 | 1.65 | 17.6 |
| 4 | 11.8 | 67.1 | 1.10 | 19.9 |

The policy rate averages 25.3 ± 17%/yr and the mean price 82.2 ± 21, against 7.06 ± 1.5% and
50.1 ± 4.3 in `customers`. The Taylor gap is −0.967 ± 1.2 points, zero within the spread. The JSON
has no monthly paths, so whether this is a trend or a cycle is not known. Not isolated.

**Selection of types is weak.** The entrant type gap is −0.0170 ± 0.010, beyond the spread but
small; on the lower bound for the young share, at least 0.0223 ± 0.013 (computed). Most exits are of
solo founders within months, whatever their type. Noise ÷ spread is 3.01 ± 0.45, still below 4–8.

**h_i: selection and the sweeps.** The JSON does not record the owners' h_i, so selection on h is
not measured directly. The dispersion sweeps (against `founding`):

| arm | survival 12 m % | employer 12 m % | exit rate % | heads % | solo % | labour-force u % |
|---|---|---|---|---|---|---|
| `founding` (log sd 0.5) | 5.61 ± 1.6 | 22.0 ± 6.9 | 22.5 ± 3.6 | 17.6 ± 1.5 | 79.4 ± 2.0 | 39.3 ± 2.4 |
| log sd 0.25 | 5.30 ± 1.8 | 17.0 ± 3.2 | 25.1 ± 6.5 | 18.1 ± 4.4 | 75.5 ± 4.5 | 42.9 ± 4.4 |
| step | −0.306 ± 2.3 | −5.00 ± 5.7 | 2.65 ± 4.9 | 0.562 ± 3.8 | −3.89 ± 3.0 | 3.58 ± 3.9 |
| log sd 1 | 3.34 ± 0.93 | 18.2 ± 4.5 | 28.8 ± 3.0 | 13.5 ± 0.90 | 77.2 ± 1.9 | 41.3 ± 1.3 |
| step | −2.27 ± 2.4 | −3.79 ± 9.3 | 6.31 ± 5.0 | −4.04 ± 2.2 | −2.22 ± 3.6 | 1.97 ± 2.1 |

Arm names are shortened: `founding_h_dispersion_0.25`, `founding_h_dispersion_1`.

- A narrower dispersion (0.25) moves only the solo share beyond the spread, by −3.89 ± 3.0 points.
- A wider one (1) lowers heads by 4.04 ± 2.2 points and raises the exit rate by 6.31 ± 5.0, both
  beyond the spread (**tested**, one setting); survival at 12 months (−2.27 ± 2.4), employer
  survival (−3.79 ± 9.3) and the solo share (−2.22 ± 3.6) move inside it. It also raises the share
  of agents with h > 1: 1.8% at log sd 0.5 and 15% at log sd 1 (computed from the lognormal; not
  measured).
- **N3 under Amendment 3.** The pre-flight noted that an owner with h > 1 never closes voluntarily.
  That held for the earlier outside option (1 − h) × w̄ × (1 − u), which is negative for h > 1.
  Under Amendment 3 such an owner closes when profit + (h − 1) × w̄(1 − u) < u·b + r·L (reasoning
  from the rule). With welfare above the wage this can happen, so "never" no longer holds. How often
  h > 1 owners close is not in the JSON.

**Owners' realised sacrifice** has a median of 1.20 ± 0.082 (quartiles 0.791 ± 0.078 to
1.43 ± 0.098), as a share of the net mean wage. That is above h's median of 0.35: by this measure
the typical owner draws less than its outside income minus a third of a wage. The measure is
approximate: w̄, u (the searching share) and b are economy-wide, and draws stand in for the owner's
income. Draws are skewed: 87.4 ± 6.2 coins per firm-month on average against a net wage of 16.5. Not
isolated.

**Founding stakes** have a median of 2.72 ± 0.037 months of the posted wage, against the 6–8 months
of KFS owners. They are bound by the founder's money (**mechanical**: min(net money, 6 wages)).

**Constant returns and no fixed operating cost.** Production has constant returns and no fixed
cost, so one producer alone is as productive as one inside a staffed firm (**mechanical**). A solo
firm loses nothing by being small. The JSON cannot say how much of the solo sector and its churn
this explains; no arm adds a fixed cost or increasing returns. This is the main open question for
layer 5. It was reported to the user, not patched: a new mechanism needs the user's decision.

## 7. The profit pool

Profit = owners' spending + investment − non-owners' net saving − non-capitalist revenue, exact
every month (`checks.pool_exact`). Non-capitalist revenue is 0 in every arm. Monthly means in
coins:

| arm | profit | owner spending | investment | non-owner net saving | capitalist revenue | margin % | wage-bill share % |
|---|---|---|---|---|---|---|---|
| `books` | 7,981 ± 1,805 | 4,494 ± 1,245 | 2,751 ± 680 | −737 ± 147 | 28,479 ± 6,124 | 28.0 ± 0.62 | 72.0 ± 0.62 |
| `books_owner` | 27,792 ± 347 | 14,102 ± 397 | 6,743 ± 158 | −6,947 ± 57 | 38,195 ± 320 | 72.8 ± 1.2 | 27.2 ± 1.2 |
| `types` | 28,866 ± 524 | 15,765 ± 406 | 5,659 ± 64 | −7,442 ± 110 | 40,122 ± 220 | 71.9 ± 1.4 | 28.1 ± 1.4 |
| `types_flat` | 29,066 ± 238 | 15,674 ± 200 | 6,019 ± 32 | −7,374 ± 56 | 38,226 ± 238 | 76.0 ± 0.87 | 24.0 ± 0.87 |
| `learning` | 16,239 ± 187 | 8,417 ± 249 | 4,093 ± 149 | −3,729 ± 131 | 37,281 ± 219 | 43.6 ± 0.40 | 56.4 ± 0.40 |
| `learning_no_owner` | 13,231 ± 171 | 6,133 ± 132 | 2,964 ± 175 | −4,134 ± 251 | 35,377 ± 113 | 37.4 ± 0.54 | 62.6 ± 0.54 |
| `customers` | 23,616 ± 1,108 | 16,710 ± 836 | 2,316 ± 341 | −4,590 ± 563 | 36,514 ± 93 | 64.7 ± 3.0 | 35.3 ± 3.0 |
| `founding` | 24,630 ± 476 | 15,334 ± 267 | 2,002 ± 500 | −7,293 ± 102 | 36,575 ± 820 | 67.3 ± 0.96 | 32.7 ± 0.96 |

Fields: `pool.*`, `wage_bill_share`.

- **The working owner moves most of revenue into profit.** The `books_owner` step moves profit by
  19,811 ± 1,607 coins a month, owners' spending by 9,608 ± 1,127, investment by 3,992 ± 678 and
  non-owners' net saving by −6,211 ± 189, all beyond the spread. The wage-bill share falls by
  44.8 ± 1.4 points. An owner's own unit is paid no wage, so its revenue is all profit
  (**mechanical**). With heads at 58% of agents, much of output is owners' own.
- **Learning returns part of it.** The `learning` step moves profit by −12,627 ± 658 and the
  wage-bill share by 28.4 ± 1.8 points, as owners become 9.71% of agents and most agents employees.
- **Customers and founding raise the margin again**: by 21.1 ± 2.7 points in the `customers` step
  (few, large incumbents), and to 67.3% in `founding` (a large solo sector). The `founding` step
  moves profit by 1,014 ± 1,464, inside the spread.
- **Investment falls along the chain**, from 6,743 in `books_owner` to 2,002 in `founding`; the
  `customers` step is −1,777 ± 313. **Consistent with** fewer firms with staff to equip; not
  isolated.
- **Non-owners dissave in every arm**, from −737 in `books` to −7,293 in `founding`. **Mechanical**
  in the identity; why they dissave is not isolated. In `founding` the jobless live on welfare above
  the net wage (section 6).
- The spec's 15–20% margin target is for revenue above the owner's threshold. Every plan B arm's
  margin (37.4 to 76.0%) is above it. Under the working owner, the margin counts the owner's own pay
  as profit, so the two are not comparable (**mechanical**).

## 8. Built in against genuine

Following spec section 7.

**Built in (true by the rules or by definition):**

- **The owner produces and is never dormant.** Hence `books_owner`'s near-total survival under layer
  2's exit (section 2), and the founding stake at the 6-month cap there.
- **The type spread** (type sd 0.25) and its persistence (ρ = 0.995), and entrants drawing θ from
  the stationary law. Any entrant–incumbent gap is selection.
- **The entrant's appeal of 41%** at age 0, through b (FHS's estimate).
- **The h_i law** (median 0.35, log sd 0.5; no source for the dispersion), and the outside option's
  form: Amendment 3's one valuation and Amendment 4's labour-force u.
- **The welfare level** in the outside option: plan A's policy setting.
- **The prior from young survivors** (N19) and R₀'s Poisson fallback.
- **The `outside_option` exit's solvency**: it fires only when assets cover debt, so the solvent
  share in the learning arms is near 100% by construction.
- **Plan A's built-in items, unchanged**: the 27-day buffer floor, the 6-month equity cap, the
  draws, the Taylor gap averaging zero (−0.967 ± 1.2 points in `founding`), the pool identity.
- **None of Amendments 2–4 was a target.** No parameter was set to move a result.

**Genuine (behaviour, against targets):**

- **Survival**: 22.0 / 7.05 / 4.93% of employer firms at 1 / 5 / 10 years in `founding`, against
  79.6 / 50.6 / 34.7%. Without a voluntary exit, 98.4 / 96.7 / 90.9% (`books_owner`).
- **The hazard's shape**:
  - it falls with age to age 10 in every arm with learning, and in `founding` all the way (41.9 →
    5.02 → 2.32 → 0.856 → 0.585% a month), unlike plan A;
  - its level at age 1 (5.02%) is 2.47 times the target;
  - by size it falls in `founding`, 25.9 → 16.8 → 2.30%.
- **The solo share**: 79.4% in `founding`, at the Census four in five.
- **Heads**: 26.0% of the employed in `founding`, about twice the 10–15% benchmark.
- **Unemployment**: 39.3% of the labour force in `founding`.
- **Selection of types**: a gap of −0.163 under `learning` (tested by its step); weak in `founding`.
- **Noise ÷ spread**: 1.87 to 3.01 in the learning arms, below 4–8.
- **Size by age**: about fourfold in `learning` (3.56), by selection on size; 38.5-fold in
  `customers`; 11.2 ± 4.8 in `founding`, from 0.300 staff in the first year.
- **Exit causes**: the solvent share is 99.3% in `founding`, against ≈⅓.
- **The entry flow**: 22.6% of firms a month in `founding`.
- **The founders' prior status**: 83.6% employed in `founding`.
- **The profit pool's terms and the margin.**
- **The nominal instability of `founding`** across seeds.

## 9. Sweeps and limits

**Learning sweeps** (h against `learning`; steps in points):

| arm | survival 12 m % | hazard at age 1 % | exit rate % | heads % | solo % | labour-force u % |
|---|---|---|---|---|---|---|
| `learning` (h 0.35) | 2.19 ± 0.33 | 3.69 ± 0.43 | 33.8 ± 1.9 | 9.71 ± 0.42 | 2.01 ± 0.55 | 14.2 ± 0.84 |
| h 0.2 | 2.08 ± 0.31 | 3.78 ± 0.60 | 36.6 ± 2.3 | 9.38 ± 0.16 | 1.28 ± 0.30 | 14.8 ± 0.65 |
| step | −0.109 ± 0.099 | 0.0825 ± 0.80 | 2.72 ± 1.4 | −0.328 ± 0.46 | −0.725 ± 0.42 | 0.553 ± 0.90 |
| h 0.5 | 2.27 ± 0.44 | 4.14 ± 0.61 | 33.5 ± 1.4 | 10.1 ± 0.079 | 3.27 ± 0.79 | 14.2 ± 0.21 |
| step | 0.0816 ± 0.33 | 0.442 ± 0.85 | −0.305 ± 1.3 | 0.388 ± 0.38 | 1.26 ± 0.80 | −0.00143 ± 0.76 |

Arm names are shortened: `learning_outside_h_0.2`, `learning_outside_h_0.5`.

h moves a few measures a little (**tested**, one setting each). At 0.2 the exit rate rises by
2.72 ± 1.4 points, and survival at 12 months falls by 0.109 ± 0.099 and the solo share by
0.725 ± 0.42, all just beyond the spread. At 0.5 heads rise by 0.388 ± 0.38, just beyond the spread,
and the solo share by 1.26 ± 0.80, beyond it. The hazard at age 1 and labour-force u move inside the
spread in both. The type sweeps are in section 3 and the h_i dispersion sweeps in section 6.

**Other measures** (plan A's, for the record):

| measure | target | `books` | `learning` | `customers` | `founding` |
|---|---|---|---|---|---|
| stayers, no change % | ≈33 | 59.1 ± 4.6 | 66.3 ± 2.4 | 56.6 ± 4.3 | 59.1 ± 4.7 |
| stayers, cut % | 2.4 | 0.758 ± 0.20 | 1.47 ± 0.32 | 0.104 ± 0.085 | 0.700 ± 0.25 |
| Phillips correlation | > 0 | 0.117 ± 0.18 | 0.0317 ± 0.39 | −0.137 ± 0.28 | −0.429 ± 0.15 |
| Beveridge correlation | < 0 | 0.153 ± 0.069 | 0.358 ± 0.19 | 0.681 ± 0.26 | −0.180 ± 0.10 |
| buffer days, employer firms, median (quartiles) | 27 (13–62) | 44.9 (27.4–69.3) | 50.4 (28.5–133) | 129 (61.0–169) | 38.4 (27.0–81.3) |
| buffer days, solo firms, median | – | 9.89 | 97.2 | 99.0 | 178 |
| draws / injections, coins per firm-month | both ways | 9.45 / 0.0499 | 75.9 / 0.0923 | 117 / 0.0120 | 87.4 / 0.114 |
| job-to-job moves % per employed month | – | 1.32 ± 0.069 | 1.16 ± 0.025 | 0.648 ± 0.065 | 0.896 ± 0.11 |
| bank failures a run | – | 18.2 ± 22 | 0 ± 0 | 0 ± 0 | 1.60 ± 3.6 |

Fields: `wage_changes.*`, `phillips_beveridge.*`, `buffer_days_employer.*`,
`buffer_days_solo.median`, `draws.per_firm_month`, `injections.per_firm_month`,
`job_to_job_rate`, `bank_failures` (sds in the JSON).

- **The curves are not found together.** In `founding` the Beveridge correlation is negative beyond
  the spread (−0.180 ± 0.10), the expected sign, but so is the Phillips correlation (−0.429 ± 0.15),
  the wrong sign. The Beveridge correlation has the wrong sign beyond the spread in `books`,
  `learning` and `customers`.
- **Buffers** of employer firms have a median above 27 days in every arm. In `founding` the lower
  quartile matches JPMC's and the upper is wider. A solo firm's outlays are only interest and
  principal, so its buffer in days is large (**mechanical**).
- **Transfers** flow both ways and mostly out, as in plan A.

**Limits.**

- One size, one length, five seeds. Survival at 120 months has few firms at risk in the learning
  arms; on seed 3 the 120-month reading of `books` and of `customers` is not defined, so those
  readings have four seeds.
- The JSON has no monthly paths: `founding`'s price and rate levels cannot be read as a trend or a
  cycle. It has no appeal by age (the 62% / 68% checks are open), no owners' h_i, and no within-firm
  growth.
- The belief-above-observation gap, the S5 estimator bias and the prior's 22% optimism are
  development diagnostics on earlier code at a quick size (section 4).
- **N3**: an h_i > 1 owner can close under Amendment 3 (section 6); how often is not measured.
- **N6**: the death rate is 0 in `MIXED_ECONOMY_POLICY`, so no heir appears in any arm. The heir
  paths (an heir applies the same exit rule with its own h_i and inherits Z) are unit-tested only.
- **N10**: the `types` step includes the switch to largest-remainder rounding (up to n − 1 coins a
  month at the top firm); no arm separates it.
- **N17**: retiring H1's founding under `occupational_founding` also retires co-op and state
  foundings in a mixed economy. All arms here are capitalist; the switch requires that.
- `owner_sacrifice` is approximate (economy-wide w̄, searching-share u and b; draws as the owner's
  income). The outside option's u is economy-wide, not per node (ruling), so founders do not see
  local slack.
- `noise_spread_ratio` is unweighted per producer and computed on firms with at least two
  observations. In the learning arms those are survivors.
- Size by age averages over the firms alive: under heavy early exit it measures selection on size.
- Welfare above the net wage is plan A's policy calibration. It enters every plan B outside option
  through Amendment 3 and makes the jobless option rise with u (section 6).
- Production has constant returns and no fixed operating cost (section 6), the main open question
  for layer 5.
- Plan A's first-dormant employer reading is kept in the `books` rows only.

**What plan B achieves.**

- The working owner, types, learning, customers and founding all run with every identity exact.
- The `books` arm reproduces plan A field for field, before the audit fixes, after them and after
  the outside review's fixes (`books_matches_survival_a`).
- Hazards now fall with age, at least to age 10, wherever the owner learns, and with size in
  `founding`.
- The learning exit selects better types (tested).
- Plan B's top reproduces the Census nonemployer share without a rule that sets it.

**What it does not achieve.**

- Survival is far from the targets in every arm. It is too high without a voluntary exit, and too
  low with one: in `founding`, 22.0% of employer firms at a year against 79.6%.
- New firms close at their first tests, because the outside option they are tested against is high.
  With welfare above the net wage, that option rises with unemployment, and labour-force
  unemployment reaches 39.3% in `founding`.
- Firm heads are about twice the self-employment rate, and the noise ÷ spread ratio is below its fit
  range.
- `founding`'s price level and policy rate differ widely between seeds.

Two settings are the user's call, reported and not changed here:

- welfare above the net wage, which is plan A's policy calibration;
- production without a fixed operating cost, under which a solo producer is as productive as an
  employee.

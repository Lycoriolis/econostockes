# Firm Survival Plan B (working owner, layers 3–5) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the causes of long firm life on top of plan A: owners who work in their firms, a hidden firm type the owner learns about and exits on against an outside option, customer capital, and founding as an occupational choice — each behind its own switch and measured as its own arm.

**Architecture:** New pure rules (type drift, Kalman update, outside option, appeal, walk-in demand, founding test) live in a new module `src/econostockes/firm_learning.py`; new switches extend `SurvivalConfig`; stateful parts go into `economy.py` next to the plan A code they modify (production, clearing, exits, founding). A new `experiments/survival_b.py` reuses `experiments/survival_a.py`'s machinery for the six new arms and four sweeps, and `docs/results/12-survival-b.md` reports them.

**Tech Stack:** Python 3.14, uv, numpy, pytest (`@pytest.mark.slow` ≤ 30 s each).

**Spec:** `docs/superpowers/specs/2026-11-29-firm-survival-design.md` — "Working owner", "Layer 3", "Layer 4", "Layer 5", §5b, §6, §7 (arms `books_owner` … `founding`), §8, and **Amendment 1** (binding: n_MR at the share of m workers, p̂ = node revenue per unit over `firing_window`, founder's wage from its first hire, R(n) = p̂·q(n), immediate layoffs under the books). Results of plan A: `docs/results/11-survival-a.md`.

## Global Constraints

- Every new switch off by default; with every plan B switch off the model is bit-identical to `main` at 970eba1: the six pins (`tests/test_snapshots.py`, `tests/test_causal_checks.py`, `tests/test_capital_checks.py`), and every plan A arm's results (the `books` arm with plan B switches off must reproduce its plan A records exactly).
- Whole coins (int64); every new flow posted through `_post`; M + E − L = M₀ + E₀ + C, per-bank books, the capital identity, `firm_cash_gap()` and the profit-pool identity exact every month of every arm.
- New draws only from one generator `_firm_rng`, spawned when `firm_types` or `occupational_founding` is on, **after** every existing generator (`_capital_rng`, `_survival_rng`). Off, nothing is drawn. Heads in index order only where no firm reads another's same-month result.
- No forcing: no background exit hazard, no entry rate, no caps, top-ups or quotas, no parameter fitted to survival. Report against §7 targets, never tune.
- No attribution trailer on any commit.
- Spec values: log θ ~ N(0, 0.25²) stationary, monthly ρ = 0.995; h = 0.35 (sweep 0.2 / 0.5); customer-capital decay 0.0174 a month, elasticity 0.92, entrant appeal 0.41 of a stationary old firm at equal type; h_i lognormal, median 0.35, log sd 0.5 (sweep 0.25 / 1); type sd sweep 0.15 / 0.35; ρ sweep 1 / 0.99.
- Labels (spec §7): built in — the type spread, the b calibration to 41% at age 0; genuine — survival levels and shape, hazards by age and size, size by age, solvent share, noise ÷ spread ratio, selection of types, entry flow.

## Review Focus

1. **A solo firm (owner only) at every rule that divides by staff or tests "no staff"** — dormancy, `last_worker`, F1 firing to 0, buffer floor, payroll, n_MR, affordability, profit per person: a solo firm keeps producing and selling and is never "dormant". Pinned in Task 2.
2. **A node where every firm has the same appeal** — appeal clearing must give exactly today's revenue (Σ revenue = spending, same split); pinned in Task 3.
3. **A firm with one or two observations** — the Kalman filter's observation variance before own residuals exist (economy cross-firm value), and no exit on the founding month; pinned in Task 4.
4. **An owner who dies** — the heir keeps θ, the belief, Z and (under layer 5) applies its own h_i; pinned in Tasks 4 and 6.
5. **Founding when no seeker is searching** (layer 5: solo founding, no first hire) — the posted wage of the first vacancy still falls with slack; pinned in Task 6.

---

### Task 1: Config, pure rules, record fields

**Files:** Modify `src/econostockes/survival.py` (SurvivalConfig), `src/econostockes/record.py` (SurvivalRecord). Create `src/econostockes/firm_learning.py`. Test: `tests/test_firm_learning.py`, extend `tests/test_survival_config.py`.

**Interfaces — Produces:**
- `SurvivalConfig` new fields: `working_owner: bool = False`; `firm_types: bool = False`, `type_sd: float = 0.25`, `type_rho: float = 0.995`; `learning_exit: bool = False`, `outside_h: float = 0.35`; `customer_capital: bool = False`, `customer_decay: float = 0.0174`, `appeal_elasticity: float = 0.92`, `entrant_appeal: float = 0.41`; `occupational_founding: bool = False`, `h_dispersion: float = 0.5`. Needs: `working_owner` → `firm_books`; `firm_types` → `wage_search`; `learning_exit` → `firm_types` and `firm_books`; `customer_capital` → `firm_types`; `occupational_founding` → `learning_exit` and `working_owner`. `draws` also true under `firm_types`. Add them to `_SWITCHES` so `is_default` covers them.
- `firm_learning.type_step(log_theta: float, rho: float, sd: float, shock: float) -> float` = ρ·x + sd·√(1−ρ²)·shock.
- `firm_learning.kalman_step(mean: float, var: float, obs: float, obs_var: float, drift_var: float) -> tuple[float, float]` (predict var + drift_var, then the standard update).
- `firm_learning.drift_var(prior_sd: float, rho: float) -> float` = (1 − ρ²)·prior_sd².
- `firm_learning.outside_option(h: float, mean_wage: float, searching_u: float) -> float` = (1 − h)·mean_wage·(1 − searching_u).
- `firm_learning.walk_in_months(decay: float, elasticity: float, entrant: float) -> float` = b solving (b ÷ (K + b))^elasticity = entrant with K = (1 − decay) ÷ decay.
- `firm_learning.appeal(theta: float, z: float, z_mean: float, g_mean: float, b: float, elasticity: float) -> float` = θ·((z + b·g_mean) ÷ (z_mean + b·g_mean))^elasticity; θ when g_mean is 0.
- `firm_learning.weighted_shares(spent: int, weights: dict[int, float]) -> dict[int, int]` — largest-remainder split of `spent` by weight; ties in remainder to the larger weight, then lower key (no draw); Σ = spent.
- `SurvivalRecord` new fields, per head (N,): `log_theta` float (NaN off), `belief_mean`, `belief_var` float, `customer_stock` float, `owner_h` float (per agent); scalars: `solo_firms`, `occupational_foundings`, `learning_exits` int.

- [ ] **Step 1: Write the failing tests** — `test_type_step_stationary` (ρ 0.995, sd 0.25: 200 000 steps from 0 with a seeded normal → sample sd 0.25 ± 0.01); `test_kalman_step` (mean 0, var 1, obs 2, obs_var 1, drift 0 → (1.0, 0.5)); `test_drift_var` (0.25, 0.995 → 0.000623…); `test_outside_option` (0.35, 50, 0.1 → 29.25); `test_walk_in_months` (0.0174, 0.92, 0.41 → 34.5 ± 0.05, and the formula reproduces 0.41); `test_appeal_equal_firms` (z = z_mean → θ); `test_weighted_shares_equal_weights_match_clear_market` (equal weights ∝ units equal `market.clear_market`'s revenue for 3 firms, 1000 coins, units 3, 3, 1); `test_weighted_shares_sum`; config tests that each Needs pair raises and `is_default` is false when any new switch is on.
- [ ] **Step 2: Run** `uv run pytest tests/test_firm_learning.py tests/test_survival_config.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.** Records filled with NaN / 0 until the task that fills them.
- [ ] **Step 4: Run** the two files and the pin files. Expected: PASS, pins unchanged.
- [ ] **Step 5: Commit** `git commit -m "feat: plan B config, learning rules and record fields"`

### Task 2: Working owner (arm `books_owner`)

**Files:** Modify `economy.py` (`_production_rule`, `_monthly_production`, `_staff_wanted_at`, `_affordable_staff`, `_wanted_units`, F1 / `_fire` dormancy paths, `_exit_cause`, `_set_buffers`). Test: `tests/test_survival_owner.py`.

**Interfaces:**
- Consumes: `SurvivalConfig.working_owner`; plan A's `wanted_staff`, `affordable_staff`, `_price_estimate`.
- Produces: `Economy._producers(head) -> int` = len(staff) + 1 for a capitalist head under `working_owner` (co-op and state unchanged); `Economy._solo(head) -> bool` (capitalist head, no staff, `working_owner`).

Rules (spec "Working owner" and its call):
- The head of a capitalist firm produces at its own activation like a worker; output_units(n, …) uses n = `_producers(head)` in both production modes; the capital bonus coverage uses `_producers`.
- n_MR counts hires only, with the owner's unit inframarginal: q(m) = output_units(m + 1, …) in R1's S[q(m)/(Q_o+q(m)) − q(m−1)/(Q_o+q(m−1))]; R(n) = p̂·q(n) with q(n) = output_units(n + 1); K* = `capital_per_worker` × (staff + 1).
- A firm without staff is solo, not dormant: `_dormant_months` does not grow, `last_worker` and `solvent_dormant` never fire, F1 may take staff to 0 and the firm keeps producing; the buffer floor is posted wage × staff (0 for a solo firm; the outlay-window term remains).
- The owner is employed (self-employed): never a seeker, outside u and searching u (already true: heads are excluded).
- Founding stays plan A's (with the first hire); a firm becomes solo when its staff leave.

- [ ] **Step 1: Failing tests** — `test_owner_produces` (a solo firm sells one unit a month under rho 1); `test_owner_unit_in_output` (2 staff, rho 0.8: output_units(3)); `test_nmr_counts_hires_only` (a solo firm at a node with Q_o = 0, p̂ 60, w 50: the first hire's gain S[q(1)/q(1) − q(0)/q(0)] is 0 → n_MR 0; with Q_o = 10 and S = 600 → gain 600·(2/12 − 1/11) = 45.45 < 50 → 0; S = 1000 → 75.8 ≥ 50 → 1); `test_solo_not_dormant` (staff leave → no dormancy count, no exit over 13 months under books with positive profit); `test_affordability_counts_owner_unit`; `test_k_star_counts_owner`; `test_owner_not_searching`; **[Review Focus 1]** `test_solo_firm_survives_every_rule` (a solo firm through 6c, F1, payroll, buffers, draws, exits for 24 months: identities exact, no division by zero, firm alive); `test_books_owner_off_matches_books` (slow: plan A `books` arm 36 months, `working_owner` off, records identical to before).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, the pin files and `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: owners work in their firms; solo firms"`

### Task 3: Firm types and appeal clearing (arm `types`)

**Files:** Modify `economy.py` (`_init_survival`, `_firm_founded`, `_end_firm`, `_die` heir path, `_clear_markets`, `_staff_wanted_at`, `_affordable_staff`), `market.py` only if a helper is shared. Test: `tests/test_survival_types.py`.

**Interfaces:**
- Consumes: `firm_learning.type_step`, `weighted_shares`.
- Produces: `Economy._log_theta` (float64 per head, NaN without a firm); `Economy._appeal(head) -> float` (θ under `firm_types`; Task 5 multiplies the customer term); `Economy._own_price(head) -> float` = own revenue per unit over `firing_window` (window revenue ÷ window units; NaN without sales).

Rules:
- `_firm_rng` spawned when `firm_types` or `occupational_founding` is on, after `_survival_rng`. At founding log θ = type_sd × a normal draw (the stationary distribution). Every month at 10b, after exits, each live capitalist firm in index order: log θ ← `type_step(log θ, type_rho, type_sd, normal draw)`. Cleared at closure; an heir keeps it.
- Clearing under `firm_types`: capitalist firms at a node get `weighted_shares(spent, {i: g_i × a_i})` of the spending left after the co-op and state goods' share, which keeps today's unit-proportional split between capitalist and non-capitalist goods (non-capitalist goods have appeal 1). The node price recorded stays spending ÷ units; `_month_spent`, the pool terms and revenue by type stay exact.
- Firm decisions under `firm_types`: the owner does not see θ. n_MR and R(n) use the firm's own relative price â = `_own_price(head)` ÷ p̂ where both exist (1 otherwise): the firm's units count as â·q in R1 (S[â q(m)/(Q_o + â q(m)) − …]) and R(n) = â·p̂·q(n). Founding uses â = 1.

- [ ] **Step 1: Failing tests** — `test_theta_drawn_at_founding_from_firm_rng` (economy and survival generator states unchanged by founding under types); `test_theta_drifts_monthly`; **[Review Focus 2]** `test_equal_appeal_matches_unit_split` (θ all 1 at one node: revenue per firm equal to `clear_market`'s, identities exact); `test_high_type_sells_more` (two firms, equal units, θ 2 and 1, 900 coins → 600 and 300); `test_coop_goods_keep_unit_share` (a co-op with 1 of 4 units gets 1/4 of spending); `test_own_price_relative` (â from the window); `test_heir_keeps_theta`; `test_types_off_bit_identical` (slow: `books_owner` 36 months with `firm_types` off, records identical).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, pins, `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: hidden firm types sell through appeal"`

### Task 4: Learning and the outside-option exit (arms `learning`, `learning_no_owner`)

**Files:** Modify `economy.py` (`_exit_cause`, `_firm_founded`, a new `_update_beliefs` at 10b before exits, `_die` heir path). Test: `tests/test_survival_learning.py`.

**Interfaces:**
- Consumes: `kalman_step`, `drift_var`, `outside_option`; plan A's `_undrawn` monthly profit terms, `_liquidation_value`, `_deposit_rates`, `_mean_posted`, `_searching_share`, the price index.
- Produces: `Economy._belief_mean`, `_belief_var`, `_resid_sq_sum`, `_resid_n` (per head); `Economy._real_profit_per_person(head) -> float | None`; `Economy._learning_exit(head) -> bool`; new book exit cause `"outside_option"` appended to `capital.BOOK_EXIT_CAUSES` (B1: `EXIT_CAUSES` untouched).

Rules (spec Layer 3 "Belief" and "Exit"; calls marked):
- Observation y = this month's profit (revenue − profit tax − wages − wear − interest paid, as `_undrawn`'s increment) ÷ price index ÷ producing persons (`_producers`; without `working_owner` the staff, and no observation in a month with 0 staff). The founding month gives no observation.
- Prior at founding: mean = mean y of capitalist firms aged 0–12 months at the founder's node and neighbours last month (0 if none); prior sd = `type_sd` × the mean real revenue per producing person of those firms (**call:** the type scales demand, so revenue sets the scale); drift variance `drift_var(prior_sd, type_rho)`.
- Observation variance: per-person σ² = R₀ until the firm has 3 observations, R₀ = cross-firm variance of y over all capitalist firms last month; after, the mean over own months of (producers × one-step residual²); the update uses σ² ÷ producers.
- Exit (replaces `solvent_loss` and `solvent_dormant` under `learning_exit`; `distress_*` stay first): from the first observed month, close as `"outside_option"` when belief mean × price index × producers + monthly deposit rate × `_liquidation_value(head)` < `outside_option(h, mean posted wage at the node, searching u)`, h = `outside_h` (Task 6 swaps in the owner's h_i). Closure as any books exit (creditors pari passu, rest to the owner).
- An heir keeps the belief and continues the filter.

- [ ] **Step 1: Failing tests** — `test_observation_per_person`; `test_no_observation_in_founding_month`; `test_prior_from_young_firms_nearby`; **[Review Focus 3]** `test_obs_var_starts_cross_firm` (two observations use R₀, the third own residuals); `test_exit_below_outside_option` (belief 10 per person, 1 staff + owner, price index 1, liquidation 0, mean wage 50, u 0.1, h 0.35 → 20 < 29.25 → exit); `test_stays_above_outside_option` (belief 20 → 40 ≥ 29.25); `test_trailing_tests_replaced` (6 loss months, belief high → no exit); `test_distress_still_first`; **[Review Focus 4]** `test_heir_keeps_belief`; `test_learning_identities` (slow: `learning` 36 months, every identity exact, some `outside_option` exits).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, pins, `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: owners learn their type and exit on the outside option"`

### Task 5: Customer capital (arm `customers`)

**Files:** Modify `economy.py` (`_clear_markets` weights, a `_customer_step` at 10b, closure and heir paths). Test: `tests/test_survival_customers.py`.

**Interfaces:**
- Consumes: `appeal`, `walk_in_months`; Task 3's `_appeal`.
- Produces: `Economy._customer_stock` (float64 per head); `_appeal(head)` = θ × the customer term under `customer_capital`.

Rules (spec Layer 4): b = `walk_in_months(customer_decay, appeal_elasticity, entrant_appeal)` computed once at init. At 10b, Z ← (1 − decay)(Z + units sold this month), for every live capitalist firm. Appeal at clearing uses last month's node means: Z̄ the mean Z and ḡ the mean units sold per selling capitalist firm at the node. Z starts at 0, is lost at closure, kept by an heir.

- [ ] **Step 1: Failing tests** — `test_stock_accumulates` (10 units a month for 3 months from 0 → (1−d)·(10 + (1−d)(10 + (1−d)·10))); `test_entrant_appeal_041` (an old firm at the stationary Z* = (1−d)ḡ/d and an entrant at Z 0, equal θ: entrant appeal ÷ old = 0.41 ± 0.001); `test_stock_lost_at_closure`; `test_heir_keeps_stock`; `test_customers_identities` (slow: `customers` 36 months, identities exact).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, pins, `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: customer capital"`

### Task 6: Founding as occupational choice (arm `founding`)

**Files:** Modify `economy.py` (`_init_survival`, `_activate` or `_search_rule` entry, `_search_fallback`, `_founding_wage`, `_die`, `_learning_exit`). Test: `tests/test_survival_founding.py`.

**Interfaces:**
- Consumes: Task 4's prior, `outside_option`, `founding_equity`, `_owner_net_money`.
- Produces: `Economy._owner_h` (float64 per agent); `Economy._considers_founding(a) -> bool`; `Economy._occupational_found(a) -> None`.

Rules (spec Layer 5):
- h_i drawn at init for every agent from `_firm_rng`: exp(ln 0.35 + `h_dispersion` × normal). An agent whose slot is reset at death draws a new h_i at that reset.
- At each agent's first activation of the month, an agent heading no firm (employed or not, any employer type) founds a capitalist firm when prior expected profit (Task 4's prior mean × price index × 1, the owner's unit) + h_i × mean posted wage at its node > its outside income (its posted wage if employed by a capitalist firm, its last wage if a co-op or state worker, else `outside_option(0, mean posted wage, searching u)`), and its net money > one month's payroll at the firm's posted wage. Stake: plan A's `founding_equity`. An employed founder quits first (final pay as a move). The firm starts solo (`occupational_founding` needs `working_owner`, Task 1).
- H1's founding draw is retired under `occupational_founding`: `_search_fallback` hires into an existing co-op/state head only; it never founds.
- **Call (Review Focus 5):** a solo founder posts, for its first vacancy, min(the local mean posted wage, ⌈median reservation wage of the searching seekers at its node and neighbours⌉), at least 1 — the going asking wage, which falls with slack (amendment R3's channel without a first hire); the local mean when nobody searches there.
- The learning exit uses the owner's own h_i in place of `outside_h`; an heir uses its own h_i.

- [ ] **Step 1: Failing tests** — `test_h_lognormal` (10 000 agents: median 0.35 ± 0.01, log sd 0.5 ± 0.01); `test_unemployed_founds_when_prior_beats_outside`; `test_employed_founds_and_quits`; `test_no_founding_without_payroll_money`; `test_h1_founding_retired` (a seeker with no vacancy stays unemployed); **[Review Focus 5]** `test_solo_founder_wage_from_seekers` (seekers asking 40, 42, 44, local mean 50 → 42; no seekers → 50); `test_exit_uses_own_h`; **[Review Focus 4]** `test_heir_uses_own_h`; `test_founding_identities` (slow: `founding` 36 months, identities exact, some occupational foundings).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file, pins, `tests/test_survival_*.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: founding as occupational choice"`

### Task 7: Measures and acceptance

**Files:** Modify `src/econostockes/survival_measures.py`; extend `tests/test_survival_checks.py`. Test: `tests/test_survival_measures.py`.

**Interfaces — Produces:** `hazard_by_size(records, start, edges)` accepts `edges=(0, 1, 5)` for 0 / 1–4 / 5+ employees; `employer_survival(spells, records, horizons) -> dict` (spells of firms that ever had ≥ 1 employee, BLS reading); `noise_spread_ratio(records, start) -> float` (sd of monthly real profit per person within firms ÷ sd of firm means across firms); `entrant_type_gap(records, start) -> float` (mean log θ of firms aged ≤ 12 months minus all live firms).

- [ ] **Step 1: Failing tests** — one synthetic test each (exact values), `test_measures_nan_on_empty` extended; `test_identities_everything_on_b` (slow: `founding` arm, seeds 0 and 1, 120 months, one test per seed: every identity and the pool identity exact, money and firm cash ≥ 0, some solo firms, `outside_option` exits and occupational foundings); `test_plan_b_switches_inert_off` (slow: plan B parameters changed with switches off → six pins).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q --durations=15`. Expected: PASS, every slow test ≤ 30 s.
- [ ] **Step 5: Commit** `git commit -m "feat: plan B measures and acceptance checks"`

### Task 8: Experiment script

**Files:** Create `experiments/survival_b.py`. Test: `tests/test_survival_b_experiment.py`.

**Interfaces:** `arm_config(arm)` for `books` (plan A's, rerun), `books_owner`, `types`, `learning`, `customers`, `learning_no_owner`, `founding`; `baseline_of` per spec §7; sweeps against their layer's arm: `type_sd` 0.15 / 0.35 and `type_rho` 1 / 0.99 against `types`; `outside_h` 0.2 / 0.5 against `learning`; `h_dispersion` 0.25 / 1 against `founding`. `run_experiment(out_dir, *, quick, seeds=(0,…,4), workers, arms)` reusing `survival_a`'s row, step, check and target machinery; extra row fields: survival at 1 / 5 / 10 years for all firms and employer firms, hazard by size 0 / 1–4 / 5+, solo share, noise ÷ spread, entrant type gap, exits by cause including `outside_option`, occupational foundings and foundings by prior employment status. Checks as plan A plus `books_matches_survival_a` (final money, homes, employers and per-agent money of `books` equal `survival_a`'s `books` on every seed). Writes `results/survival_b.json`. CLI as plan A.

- [ ] **Step 1: Failing tests** — `test_arm_configs_b` (each arm differs from its baseline in exactly its switch or sweep); `test_quick_experiment_b_writes_json` (slow: arms `books`, `books_owner`, `founding`, seeds 0–1, quick: JSON equals the return, every check true, ≤ 30 s).
- [ ] **Step 2–4:** run, implement, run `uv run pytest -q`.
- [ ] **Step 5: Commit** `git commit -m "feat: firm survival experiment, plan B"`

### Task 9: Run and write `docs/results/12-survival-b.md`

- [ ] **Step 1: Run** `uv run python -m experiments.survival_b --workers 8 --out results` (background). Every check true, else stop and report.
- [ ] **Step 2: Write** eight sections as `11-survival-a.md`: setup; working owner (solo share, employer vs all survival); types (noise ÷ spread against 4–8, selection, entrant gap); learning (hazard by age shape, `outside_option` exits, solvent share against ≈⅓, `learning_no_owner` against §8's risk); customers (size by age against fourfold, appeal at ages 1–5 and 10–14 against 62% / 68%); founding (entry flow, founders' prior status, h_i selection); the profit pool; built in against genuine; sweeps and limits.
- [ ] **Step 3–4:** writing rules and number trace as plan A (every number traced to the JSON with a script; mean ± sd ddof 1, n = 5; paired steps; tested / likely / consistent with).
- [ ] **Step 5: Commit** `git commit -m "docs: firm survival plan B results"`

## Done when

`uv run pytest -q` passes with slow tests; every check in `results/survival_b.json` is true; the results document traces every number to that file.

# Firm Survival, Plan A (Layers 1–2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The first two layers of the firm-survival design, each behind switches that default off, measured in `docs/results/11-survival-a.md`:

- **Layer 1, labour market:** posted wages paid without a draw (arrears when short), vacancies from the firm's own expected revenue, wage-directed search with reservation wages and on-the-job search, firing at once down to the wanted staff, vacancy raises, rigidity, an annual reset without slack or catch-up, optional rent sharing, and a Taylor rule on searching unemployment (adaptive u*, or a V/U arm).
- **Layer 2, firm books:** firm cash for capitalist firms, founding equity, owner draws, injections, limited liability (a `guarantee` arm), exits on the firm's books (distress or solvent), and closures that pay creditors and then the owner.

`working_owner` is plan B's first step (spec §5, "off in layers 1–2"); types, learning, customer capital and occupational founding (layers 3–5) are plan B.

**Architecture:** `SurvivalConfig` (new `survival.py`) goes to `Economy(..., survival=...)`. Firm identity stays the head's index; firm cash uses the existing `firm_cash` / `cash_bank` accounts, so `total_money()` and `deposits_by_bank()` already count it. Pure rules (posted wage, marginal units, wanted staff, buffer, draw, equity, reset growth, Taylor gap) live in `survival.py`; pure measures in new `survival_measures.py`; records in `record.SurvivalRecord`. `capital.EXIT_RULES` gains `"books"`.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-29-firm-survival-design.md` (binding, §5b included); values and ranges from `docs/reports/Firm survival for the ABM.md` (binding).

## Global Constraints

- **Tooling:** Python ≥ 3.14; only numpy, scipy, matplotlib and pytest; run everything through `uv run`.
- **No forced behaviour (spec §2 anti-goals):** no wage-bill ceiling, drawn "no raise" frequency, fixed u*, background exit hazard, entry quota, replacement or bail-in of firms, or model-made top-up; injections are the owner's choice under its own test. Unsourced parameters (γ, φ, reservation decay) are swept, never fitted to survival.
- **No index-order bias:** where order would matter, use a draw or a pro-rata split (`bank.pro_rata_cuts`); loops over heads in index order only where heads share no resource (each firm's own cash, last month's prices), and every exit test is judged before any firm closes.
- **Bit-identity:** every switch defaults off. `survival=None` and `SurvivalConfig()` are bit-identical to the plan's base commit: the five pins of `tests/test_capital_checks.py` (`PINS`), the new pin `FINGERPRINT_CAPITAL_ARM` (Task 1) and every existing test pass unmodified. `record_survival=True` changes the records only.
- **Draws:** new draws (OTJ search, vacancy samples, raise and cut steps) come only from `_survival_rng = rng.spawn(1)[0]`, spawned after `_capital_rng` and only when `wage_search` or `vacancy_wages` is on. H1's fallback draw and F1's choice of who goes keep the economy generator, as today. Posted wages remove W1's draws and add none; firm books draw nothing.
- **Coins and identities, exact every month with every switch on:** whole coins; no agent's money and no firm cash below 0; M + E − L = M₀ + E₀ + C; R_b + L_b = D_b + A_b + E_b per bank; the capital identity; and the new firm-cash identity (Task 8): Σ capitalist firm cash changes only by its booked flows. Every new flow posts through `_post`.
- **Requirements (spec §3):** a non-default `SurvivalConfig` needs `revenue_rule="output"`, `bank_enabled`, `monthly_payroll` and `price_response_enabled`.
- **Defaults (spec §5, report tables):** `search_sample` β 5, `otj_search` φ 0.1, `reservation_decay` 0.1, `raise_step` δ 0.019, `cut_patience` γ 24, `rent_share` b 0.1, `u_star_months` 120, `equity_months` 6, `buffer_days` 27; Taylor coefficient 1.1 kept; `exit_patience` 6 and `dormancy_max` 6 stay in `CapitalConfig`.
- **Scope (§5b-g):** co-ops and state firms are unchanged except that they read the mean posted wage where they read <w>.
- **Runs:** 360 months, first 120 discarded, seeds 0–4, 1,000 agents on 10 nodes; quick: 300 agents, 4 nodes, 48 months, 12 discarded.
- **Test time:** slow tests ≤ 30 s; others < 1 s.
- **Unmodified:** existing tests, earlier experiments (imported only), earlier results, the specs, `policy.py`, `system.py`.
- **Commits:** plain, with no trailer, staging only the task's files.

## Review Focus

1. **The first months, before any node has cleared** (`_price_known` False, `last_price` 1): an n_MR test with no price must not block founding, or no firm is ever founded. Expected: the test is skipped where no price is known. Tested in Task 5.
2. **An owner dies while its books firm holds cash, owes on its line or has workers in arrears.** The heir keeps firm cash (no estate tax on it), debt, posted wage, undrawn profit and windows; nothing is recorded as an exit. Tested in Task 8.
3. **A worker in arrears whose firm closes the same month.** It is paid only what the firm still holds (pro rata), becomes a seeker with its posted wage as reservation wage, and is not paid twice. Tested in Task 10.
4. **A never-employed seeker at a node with no firm.** Its reservation wage falls back to the mean posted wage, then to <w>; it never stays NaN. Tested in Task 5.
5. **A dormant books firm whose line is called.** Step 10 pays it from firm cash (and an injection if the owner's test passes); an unpaid rest is a distress exit at 10b. Tested in Task 10.

## Month order (spec §9 leaves the exact steps to the builder)

Steps follow the `economy.py` docstring; † marks a new or changed step.

| # | Step | Change | Task |
|---|---|---|---|
| 1 † | Save last month | also units sold per head (`_sold_last`); under books an owner's expected income counts its draws, not max(revenue − wages, 0) | 4, 8 |
| 1d † | Survival month start | reservation decay of unemployed seekers; one `_survival_rng.random(N)` for on-the-job search; last month's unfilled flags; hire counters reset | 5, 6 |
| 6 † | Wage resets | under `vacancy_wages` the reset formula of Task 6; then raises and cuts; then the mean posted wage | 3, 6 |
| 6c † | Vacancies | each capitalist head (staffed or dormant) fixes n*_v and v for the month | 4 |
| 7b † | Investment | budget from firm cash under books | 9 |
| 8 † | Activations | H1 → search, then the fallback draw; F1 → down to n*; W1 → posted wage, injection, pro-rata shortfall | 3–5, 8, 9 |
| 9 † | Clearing | revenue net of tax into firm cash; profit-pool terms | 8, 11 |
| 10 † | Firm repayment | from firm cash, injection first; an unpaid rest is a default (no guarantee here, ruling S3) | 8, 9 |
| 10b † | Firm month end | push windows (units sold, outlays); exit tests (books); closures (creditors from firm cash, then under `guarantee` the owner's net money); then draws | 4, 9, 10 |
| 17 † | Policy rate | Taylor on searching u per `u_star_rule` | 7 |
| 18 † | Record | `MonthRecord.survival: SurvivalRecord \| None` | 1 |

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/survival.py` (new) | `SurvivalConfig`, validation; pure rules of Task 2 |
| `src/econostockes/survival_measures.py` (new) | Hazard by size, wage-change shares, buffer days, job-to-job rate, wage-bill share, Phillips and Beveridge slopes, exit-cause shares |
| `src/econostockes/economy.py` | Wiring, posted wages, vacancies, search, wage changes, Taylor gap, firm books, exits, closures, pool terms |
| `src/econostockes/capital.py` | `EXIT_RULES` + `"books"`; `EXIT_CAUSES` + the four book causes |
| `src/econostockes/bank.py` | `Bank.recover(coins)`: a recovery on a written-off claim |
| `src/econostockes/record.py` | `SurvivalRecord`; `MonthRecord.survival` (last field, default None) |
| `experiments/survival_a.py` (new) | Experiment → `results/survival_a.json` |
| `docs/results/11-survival-a.md` (new) | Results |

Tests build economies with `tests/test_survival_helpers.py` (new): `survival_economy(seed, n_agents=300, n_nodes=4, capital=CAPITAL_ARM, **survival)` builds `capital_a.arm_config("capital")`'s base with `SurvivalConfig(**survival)`; `run_hash_survival(money, econ, banking, capital, survival=None)` is `test_capital_helpers.run_hash_capital` with `survival` passed through. Unit tests set state directly (staff, windows, prices, cash) as the capital tests do.

---

### Task 1: `SurvivalConfig`, wiring, record, pins

**Files:** create `src/econostockes/survival.py`, `tests/test_survival_helpers.py`; change `economy.py` (signature, `_init_survival`), `record.py`, `capital.py`. Tests: `tests/test_survival_config.py`, `tests/test_survival_checks.py`.

**Interfaces:**

- `SurvivalConfig` frozen dataclass, `name = default (valid) [task]`: `record_survival = False` [1]; `posted_wage = False` [3]; `wage_search = False` [4, 5]; `search_sample = 5` (whole ≥ 1); `otj_search = 0.1` ([0, 1]); `reservation_decay = 0.1` ([0, 1)) [5]; `vacancy_wages = False`; `raise_step = 0.019` ([0, 1)); `cut_patience = 24` (whole ≥ 1); `rent_sharing = False`; `rent_share = 0.1` ([0, 1]) [6]; `u_star_rule = "fixed"` (`"fixed"`, `"adaptive"`, `"vu"`); `u_star_months = 120` (whole ≥ 2) [7]; `firm_books = False`; `equity_months = 6` (whole ≥ 0); `buffer_days = 27` (whole ≥ 0); `guarantee = False` [8–10].
- Dependencies, each raising `ValueError` naming the field: `wage_search` needs `posted_wage`; `vacancy_wages` needs `wage_search`; `rent_sharing` needs `vacancy_wages`; `u_star_rule="vu"` needs `wage_search`; `guarantee` needs `firm_books`.
- `is_default`: every switch off and `u_star_rule == "fixed"`. `records`: `record_survival` or not `is_default`. `draws`: `wage_search or vacancy_wages`.
- `capital.EXIT_RULES = ("last_worker", "net_worth", "books")`; `EXIT_CAUSES` gains `"distress_wage", "distress_loan", "solvent_loss", "solvent_dormant"`.
- `Economy.__init__(..., survival: SurvivalConfig | None = None)`, last keyword. Raises naming `survival` for a non-`SurvivalConfig`; for a non-default one without the four requirements; for `wage_search` without `capital.smooth_firing` (it reads the firm windows); for `firm_books` without `capital.exit_rule == "books"` and for `exit_rule == "books"` without `firm_books`. `_init_survival()` runs after `_init_capital()` and spawns `_survival_rng` only when `draws`.
- Under `exit_rule="books"` the exit rule's dormancy and windows apply as under `"net_worth"` (`_exit_rule_on`, `_firm_windows_on`); its tests are Task 10's.
- `record.SurvivalRecord` (all copies), zeros until their task: per head int64 `posted_wage`, `vacancies`, `hires`, `draws`, `injected`, `equity`, `buffer`, `undrawn`; per agent float64 `reservation` (NaN unset), bool `arrears`; scalars `searching_unemployed`, `vacancies_total`, `job_to_job`, `arrears_quits`, `foundings`, `raises`, `cuts`, `recoveries`, `firm_cash_gap` (int), `u_star`, `vu` (float, NaN when undefined), and the pool terms `profit`, `owner_spending`, `investment`, `nonowner_net_saving`, `noncapitalist_revenue` (int; Task 11). `MonthRecord.survival: SurvivalRecord | None = None`, last field.
- `tests/test_survival_checks.py::FINGERPRINT_CAPITAL_ARM`: `run_hash_capital` of the `layer2_banks5` money, banking and economy keywords with `CapitalConfig(smooth_firing=True, exit_rule="net_worth", capital_enabled=True)`, computed on the unmodified code **before** Step 3.

- [ ] **Step 1: Compute the pin** on the base commit with a one-off script in the scratchpad (not committed) and paste the hex into the test file with the commit it was taken at.
- [ ] **Step 2: Write the failing tests.**
  - `test_bad_value_raises_naming_the_field`: each whole number below its minimum, 2.0 and True; NaN for every float; `otj_search` 1.5; `reservation_decay` 1.0; `raise_step` 1.0; `u_star_rule` `"nairu"`; each bool set to 0, `"on"` or None; each of the five dependencies.
  - `test_defaults_pinned_to_the_report`: every default above.
  - `test_economy_rejects_bad_survival`: wrong type; `posted_wage` with each requirement missing in turn; `wage_search` without `smooth_firing`; `firm_books` with `exit_rule="net_worth"`; `exit_rule="books"` without `firm_books`.
  - **[bit-identity]** `test_default_survival_matches_every_pin` (slow): `SurvivalConfig()` gives `PINS` and `FINGERPRINT_CAPITAL_ARM`; so does `survival=None`.
  - **[bit-identity]** `test_record_survival_changes_records_only` (slow): `SurvivalConfig(record_survival=True)` gives the same six pins.
  - `test_no_survival_generator_unless_drawing`: `posted_wage` alone or `firm_books` alone spawn none (`_survival_rng is None`); `wage_search` spawns one, and the economy generator's state after construction equals the default construction's.
- [ ] **Step 3: Run** `uv run pytest tests/test_survival_config.py tests/test_survival_checks.py -v`. Expected: FAIL.
- [ ] **Step 4: Implement.**
- [ ] **Step 5: Run** `uv run pytest -q -m "not slow"` and the two files. Expected: PASS.
- [ ] **Step 6: Commit** `git commit -m "feat: survival config and record, all off by default"`

---

### Task 2: Pure rules

**Files:** change `src/econostockes/survival.py`. Test: `tests/test_survival_rules.py`.

**Interfaces** (pure, no draw; floats only where noted):

- `posted_wage(index: float, average_wage: float) -> int` = round(index × average_wage), at least 1.
- `marginal_units(n: int, capital_units: int, per_worker: int, bonus: float, rho: float) -> float`: expected extra units a month of the n-th worker (n ≥ 1): `output_units(n, rho, 1) − output_units(n − 1, rho, 1)` + bonus × (min(n, K / per_worker) − min(n − 1, K / per_worker)); no capital term when K = 0.
- `wanted_staff(unit_revenue: float | None, share: float, wage: int, n_cash: int, capital_units: int, per_worker: int, bonus: float, rho: float) -> int` = min(n_MR, n_cash), n_MR the largest n with unit_revenue × (1 − share) × marginal_units(m) ≥ wage for every m ≤ n (scan m = 1 … n_cash, stop at the first failure); `unit_revenue` None (no price known) skips the test (n_MR unbounded).
- `cash_staff(revenue_sum: int, k: int, credit_money: int, wage: int) -> int` = max((revenue_sum + credit_money × k) // (k × wage), 0) for k > 0, else max(credit_money // wage, 0) (`smooth_firing`'s rule with the posted wage, exact).
- `buffer_coins(outlay_sum: int, k: int, payroll: int, days: int) -> int` = max(days × outlay_sum // (30 × k), payroll); `payroll` alone when k = 0.
- `owner_draw(cash: int, buffer: int, retention: int, undrawn: int) -> int` = max(0, min(cash − buffer − retention, undrawn)).
- `founding_equity(net_money: int, wage: int, months: int) -> int` = max(0, min(net_money, months × wage)).
- `reset_growth(inflation: float, rent_growth: float, indexation: float, rent_share: float) -> float` = max(indexation × inflation + rent_share × rent_growth, 0) (a NaN input counts as 0).
- `taylor_unemployment(rule: str, u_hist: Sequence[float], theta_hist: Sequence[float], u_star: float) -> float`: the unemployment argument passed to `money.taylor_rate` (so the coefficient 1.1 is kept). `"adaptive"`: u_star + (u_hist[−1] − mean(u_hist)); `"vu"`: u_star − (sd(u_hist) / sd(theta_hist)) × (theta_hist[−1] − mean(theta_hist)), sd with ddof 0, i.e. the V/U gap at the u rule's slope per standard deviation; u_star itself (gap 0) with fewer than 2 entries or a zero sd.

- [ ] **Step 1: Write the failing tests.**
  - `test_posted_wage`: 1.0 → 50; 1.3 → 65; 1.16 → 58; 0.001 → 1.
  - `test_marginal_units_capital_bonus`: K 50, per worker 25, bonus 0.5: n 1 → 1.5, n 2 → 1.5, n 3 → 1.0; K 60: n 3 → 1.2; K 0: n 1 → 1.0.
  - `test_wanted_staff`: wage 50, no capital, n_cash 4: unit revenue 60, share 0.2 → 0; 70, 0.2 → 4; 50, 0 → 4 (equality pays); None → 4. K 50: unit revenue 40, share 0, n_cash 5 → 2; K 65 → 3.
  - `test_cash_staff`: sum 450, k 3, credit 0, wage 50 → 3; credit 20 → 3; wage 45 → 3; k 0, credit 100 → 2; k 0, credit −30 → 0; credit 200, wage 51, k 0 → 3.
  - `test_buffer_coins`: outlays 300 over k 3, 27 days, payroll 50 → 90; payroll 120 → 120; k 0, payroll 70 → 70.
  - `test_owner_draw`: (300, 90, 0, 150) → 150; (300, 90, 0, 500) → 210; (300, 90, 250, 150) → 0; (300, 90, 0, −20) → 0.
  - `test_founding_equity`: (400, 50, 6) → 300; (120, 50, 6) → 120; (−5, 50, 6) → 0.
  - `test_reset_growth`: (0.05, 0, 0.6, 0.1) ≈ 0.03; (−0.02, 0, 0.6, 0.1) → 0; (0.05, 0.2, 0.6, 0.1) ≈ 0.05; NaN inflation → 0.
  - `test_taylor_unemployment`: adaptive, u [0.1, 0.2, 0.3] → ≈ 0.35; vu, u [0.1, 0.3], θ [1.0, 3.0] → ≈ 0.15; vu with θ [2.0, 2.0] → 0.25; one entry → 0.25.
- [ ] **Step 2: Run** the file. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: survival rules"`

---

### Task 3: Posted wage and arrears (arm `posted`)

**Files:** change `economy.py`. Test: `tests/test_survival_posted.py`.

**Interfaces:**

- `_posted(head) -> int` = `posted_wage(wage_index[head], config.average_wage)`.
- Under `posted_wage`, W1 at a capitalist payroll slot: bill = Σ posted wage over unpaid staff; if the firm's funds (`_firm_funds(head)`: the owner's money; firm cash under books, Task 8) fall short, it borrows bill − funds by `_borrow_for_wage` (whole or nothing); still short (and after an injection, Task 9), it pays `pro_rata_cuts(funds, wages)`. Every worker paid less than its posted wage gets `_arrears[worker] = True` (the rest is lost) and the head `_wage_unpaid[head] = True` (this month). `_final_pay` pays one posted wage, or what the firm holds. No draw anywhere in W1.
- `_set_mean_wage` under `posted_wage`: <w> is the staff-weighted mean posted wage of capitalist firms (`_mean_posted()`, float; `round(<w>)` from the mean index with none), `_two_avg_wage = max(round(2 <w>), 1)`; the state wage and the co-op floor follow it.

- [ ] **Step 1: Write the failing tests.**
  - `test_pays_posted_wage_without_draw`: index 1.3, 2 staff, money 500: `_agent_wages_paid[head]` 130 and the economy generator's state unchanged by `_pay_staff`.
  - `test_shortfall_paid_pro_rata`: money 80, no line, two workers at 50 → 40 and 40, money 0; both in arrears; `_wage_unpaid[head]`; money 81 → 41 and 40 (`pro_rata_cuts`' remainder).
  - `test_shortfall_borrowed_first`: money 30, unused line 100, bill 100: 70 borrowed, both paid 50, no arrears.
  - `test_final_pay_posted`: firing an unpaid worker pays 50.
  - `test_coops_read_mean_posted_wage`: firms with 1 and 4 staff at indexes 1.0 and 1.2 → <w> 58.0, `_two_avg_wage` 116.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: posted wages paid without a draw"`

---

### Task 4: Vacancies and firing down to n* (spec "Vacancy", "Firing")

**Files:** change `economy.py`. Test: `tests/test_survival_vacancies.py`.

**Interfaces:**

- Under `wage_search`: units-sold window `_firm_units_window` (`firing_window` months, `_firm_sold`, 0 for non-capitalist heads) pushed at 10b with the others; `_sold_last` saved at step 1.
- Unit revenues: last month p̂ = `_revenue_last / _sold_last`, the home node's `last_price` if 0 sold; trailing p̂ = revenue-window sum ÷ units-window sum over the months the firm has existed (the month-start sums of `smooth_firing`), node price if 0 units; `None` where the node has no known price (`_price_known` False) and the firm sold nothing.
- Step 6c `_vacancy_step()`: each capitalist head (staffed or dormant) fixes n*_v = min(`wanted_staff` at last-month p̂, `wanted_staff` at trailing p̂), with n_cash = `cash_staff(R̄ sums, k, _credit_money(head), _posted(head))` and K, `capital_per_worker`, `capital_bonus` (K = 0 without capital); `_vacancy_target[head]`, `_vacancies_start[head] = max(n*_v − n, 0)`. A live vacancy is `max(_vacancy_target − n, 0)` with n the current staff; a firm founded this month has none.
- F1 under `wage_search` for a capitalist: keeps `wanted_staff(trailing p̂, share, posted, cash_staff(R̄, k, live credit money, posted), …)`; who goes is chosen as today (economy generator).

- [ ] **Step 1: Write the failing tests.**
  - `test_vacancies_from_expected_revenue`: 1 worker, posted 50, last month 140 coins on 2 units, share 0.2; trailing 450 coins on 6 units over 3 months; credit money 0 → n*_v 3, v 2.
  - `test_no_vacancy_when_a_hire_does_not_pay`: last month 120 on 2 units, share 0.2 (48 < 50) → v 0.
  - `test_firm_posts_no_vacancy_it_would_fire`: last month p̂ 70 but trailing p̂ 60, share 0.2 → v 0.
  - `test_fire_down_to_wanted_staff`: the first test's firm with 5 staff fires 2 at its activation.
  - `test_dormant_firm_posts_vacancies`: the same firm with 0 staff (dormant) → v 3.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: vacancies and firing from expected revenue"`

---

### Task 5: Search, reservation wages, founding (arm `search`)

**Files:** change `economy.py`. Test: `tests/test_survival_search.py`.

**Interfaces:**

- Seekers at an activation of a: **unemployed** (employer < 0 and `firm_type[a] == NO_FIRM`; a dormant head never searches, §5b-c); **on the job**, a worker of a capitalist firm whose month-start draw `_survival_rng.random(N)[a] < otj_search` was below φ, at its first activation of the month, or one in arrears (certain, and the flag clears at that search). Co-op and state workers do not search on the job.
- Sampling: tickets are the live vacancies of capitalist firms at a's node (weight q) and neighbours (weight p), never a's own employer; `search_sample` tickets are drawn without replacement, each by one `_survival_rng.integers(total)` on the integer cumulative weights; with at most β tickets all are taken without a draw. The best is the highest posted wage, ties to the first drawn.
- Acceptance: unemployed, best ≥ r_a; on the job, best > current posted wage (≥ when in arrears). A move pays `_final_pay` first (monthly payroll), then leaves as `_fire` would (a firm left without staff goes dormant); a first hire into a dormant or new firm gets `_assign_founding_slot`. `_hires[head]` += 1.
- Reservation `_reservation[a]` (float): set to the employer's posted wage at every separation; × (1 − `reservation_decay`) at step 1d for each unemployed seeker; NaN when never employed, replaced at its first search by the staff-weighted mean posted wage at its node, else the economy's (`_mean_posted`), else `_two_avg_wage / 2`.
- Fallback (unemployed seeker, no acceptance): H1's draw as today (economy generator, weights m_c × node weight) over agents with no employer, capitalist heads (staffed or dormant) excluded; a drawn co-op or state head keeps today's rule. A drawn c with no firm founds (`_firm_founded`, a type draw as today) when today's cash condition passes, `last_price[node] × marginal_units(1, 0, …) ≥ w_f` holds (skipped with no known price), and w_f ≥ r_a; w_f is the staff-weighted mean posted wage at c's node and neighbours (else `_mean_posted`, else `_two_avg_wage / 2`), and c's index is w_f / `average_wage`.
- `_job_to_job` and `_arrears_quits` count moves this month.

- [ ] **Step 1: Write the failing tests.**
  - `test_takes_best_wage_above_reservation`: firm A at node 0 posts 55 (v 1), firm B at a neighbour 60 (v 1): r 58 → hired by B; r 61 → no vacancy hire; B absent, r 55 → A; no `_survival_rng` draw consumed (2 tickets ≤ 5).
  - `test_reservation_decays`: r 50 → 45.0 after one month start unemployed, 40.5 after two.
  - `test_never_employed_reservation_falls_back` (Review Focus 4): no firm at the node → `_mean_posted`; no firm anywhere → 50.0.
  - `test_job_to_job_only_for_higher_wage`: φ 1, worker at 50: an offer of 50 keeps it, 51 moves it; in arrears, 50 moves it; its own firm's vacancy is never sampled.
  - `test_fallback_founds_at_local_mean`: no vacancy, drawn c with money 200, node price 60, local firms with 1 and 4 staff at 50 and 60 → c founds at 58 and hires a; node price 50 → no founding.
  - `test_first_months_found_without_price` (Review Focus 1): a fresh economy founds firms in month 0.
  - `test_unemployed_dormant_head_does_not_search`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: wage-directed search and reservation wages"`

---

### Task 6: Raises, rigidity, reset, rent sharing (arm `wages`)

**Files:** change `economy.py`. Test: `tests/test_survival_wages.py`.

**Interfaces:**

- Step 1d: `_unfilled[head] = _vacancies_start[head] > 0 and _hires[head] == 0` for last month; `_full_months[head]` += 1 when last month's `_vacancies_start` was 0, else 0.
- Step 6, after the resets, capitalist heads in index order (each its own wage): **raise** when `_unfilled`: ε = `_survival_rng.random() × raise_step`, W' = W(1 + ε), kept only if n + 1 ≤ min(both `wanted_staff`, `cash_staff`) at `posted_wage(W')`; **cut** by W(1 − ε) (same draw rule) when `_full_months ≥ cut_patience` (then reset to 0) or in distress: funds below the buffer (`buffer_coins`, Task 9's outlay window; funds are owner money net of household debt without books, firm cash with) and a negative trailing mean profit. Otherwise the wage holds. Counted in `_raises`, `_cuts`.
- Reset under `vacancy_wages`: g = `reset_growth(inflation since reset, rent growth, wage_indexation, rent_share if rent_sharing else 0)`; rent growth = revenue per worker now ÷ at the last reset − 1, revenue per worker = revenue-window sum ÷ staff-window sum (exact; NaN when either is 0), stored at each reset. No slack term, no catch-up, no `u_star`.
- The outlay window (`_firm_outlay_window`, `firing_window` months: wages + interest and suspense + principal paid this month) is kept under `vacancy_wages` or `firm_books`, pushed at 10b.

- [ ] **Step 1: Write the failing tests** (a stub `_survival_rng` whose `random()` returns a set value).
  - `test_raise_when_vacancy_unfilled`: n 1, index 1.0, last month and trailing 65 coins a unit, share 0.2 (52), credit 200, R̄ none (k 0), stub 0.8 → ε 0.0152, index ≈ 1.0152, posted 51.
  - `test_raise_blocked_when_hire_stops_paying`: last month 63 on 1 unit (50.4 < 51) → index stays 1.0.
  - `test_cut_after_patience`: `cut_patience` 24, 24 months without a vacancy, stub 0.5 → index ≈ 0.9905, counter 0; 23 months → no cut.
  - `test_cut_in_distress`: funds 10, buffer 90, trailing mean profit −5 → cut.
  - `test_reset_without_slack_or_catchup`: inflation 0.05 since reset, u 0.05 → index ≈ 1.03; inflation −0.02 → 1.0.
  - `test_rent_sharing`: revenue per worker 100 at reset, 120 now, inflation 0.05 → ≈ 1.05.
  - `test_raises_draw_only_from_survival_rng`: the economy generator's state after step 6 equals a run without the raise.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: vacancy raises, rigidity and reset without slack"`

---

### Task 7: Taylor rule on searching unemployment (arms `wages_taylor`, `wages_vu`)

**Files:** change `economy.py`. Test: `tests/test_survival_taylor.py`.

**Interfaces:**

- `_searching_share() -> float` = job seekers (employer < 0 and `firm_type == NO_FIRM`) ÷ N (§5b-d).
- Step 17, `u_star_rule != "fixed"`: append `_searching_share()` to `_u_hist` (deque, `u_star_months`); under `"vu"` append θ = live vacancies ÷ seekers (skipped when there is no seeker) to `_theta_hist`; the rate is `taylor_rate(last, inflation, taylor_unemployment(rule, …, cfg.u_star), cfg)`. Recorded `u_star` = mean(`_u_hist`), `vu` = θ.

- [ ] **Step 1: Write the failing tests.**
  - `test_searching_share`: 10 agents: 3 unemployed with no firm, 1 dormant head, a firm of 5 → 0.3.
  - `test_adaptive_gap_zero_in_first_month`: rate equals `taylor_rate(last, inflation, cfg.u_star, cfg)`.
  - `test_adaptive_uses_trailing_mean`: history 0.1, 0.2, then u 0.3 → argument ≈ 0.35.
  - `test_fixed_rule_unchanged`: `"fixed"` reads `_unemployed_share()` as today.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: Taylor rule on searching unemployment"`

---

### Task 8: Firm cash and founding equity (layer 2, part 1)

**Files:** change `economy.py`. Test: `tests/test_survival_books.py`.

**Interfaces** (all under `firm_books`, capitalist heads only):

- `_firm_funds(head)` = firm cash. Revenue less profit tax → firm cash (CB → `cash_bank`); wages from it (`cash_bank` → worker); `_lend_firm` into it; `_repay_head` and `_repay_firm` pay from it; capital orders and used lots are paid from it and refunds return to it.
- `_credit_money(head)` = firm cash + unused line (no household debt). H1's candidate weight is money + firm cash, as for co-op heads.
- Founding (H1 or Task 5's fallback): the cash condition is on own money net of household debt against one wage (w_f, or `_two_avg_wage / 2` without posted wages; today's strict inequality); then `founding_equity(net, w_f, equity_months)` moves money → firm cash (`_equity[head]`). A dormant firm keeps its cash.
- `_wage_reserve` is 0 for capitalist heads (spend cap and budget). `_main_bank` of a books firm is its `cash_bank`; its cash reviews as a co-op's cash does, its head's money at `hh_review_hazard`.
- Step 1: a books owner's expected income counts `_draws` last month in place of max(revenue − wages, 0).
- `firm_cash_gap() -> int`: Σ firm cash of capitalist heads − (last month end + revenue net + borrowed + equity + injected + refunds + deposit interest + bank payouts − wages − repaid − invested − draws − creditors paid − paid to owner at closure − bail-in cuts); 0 every month. Wealth and estate taxes never touch firm cash (§5b-j).

- [ ] **Step 1: Write the failing tests.**
  - `test_revenue_goes_to_firm_cash`: a books firm selling 100 coins: firm cash + treasury rise by 100, owner money unchanged.
  - `test_founding_moves_equity`: net money 400, w_f 50 → firm cash 300, money 100; household debt 150 → 250 moved, money 150.
  - `test_wages_and_line_from_firm_cash`: cash 200, two at 50 → cash 100, owner money unchanged; cash 30, bill 100, line 100 → 70 borrowed, cash 0, debt 70.
  - `test_credit_money_is_firm_cash_plus_line`: money 500, household debt 400, cash 60, unused line 40 → 100.
  - `test_owner_spends_without_reserve`: owner with 2 staff and money 300 has spend cap 300.
  - `test_heir_keeps_books_firm` (Review Focus 2): death of an owner with cash 250, debt 40, a worker in arrears: cash 250 after the estate tax, debt, posted wage, `_undrawn` and windows kept; no exit.
  - `test_firm_cash_gap_zero` (slow): books on the capital arm, 36 months: `firm_cash_gap() == 0` and money and bank identities exact every month.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: firm cash and founding equity"`

---

### Task 9: Buffer, draws, injections, investment budget (layer 2, part 2)

**Files:** change `economy.py`. Test: `tests/test_survival_draws.py`.

**Interfaces:**

- Buffer at 10b: `buffer_coins(outlay-window sum, k, wages paid this month, buffer_days)`, k the months the firm has existed in the window.
- `_undrawn[head]` += revenue − profit tax − wages − wear − interest paid each month from founding (it may go negative); cleared at closure, kept by an heir.
- Draws at 10b, after closures, surviving books firms in index order (own cash only): `owner_draw(cash, buffer, retention, _undrawn)`, retention = ceil(`_wanted_units` × last price at home) when capital is on and it is > 0, else 0; firm cash → owner money (`cash_bank` → `deposit_bank`), untaxed; `_undrawn` −= draw.
- Injection: when funds plus unused line cannot meet a payroll bill (Task 3) or step 10's due, the owner injects min(shortfall, max(money − household debt, 0)) from its money, only if its continuation test passes: `_loss_months < exit_patience` and `_dormant_months ≤ dormancy_max`. Counted in `_injected`.
- Investment budget under books: max(firm cash − buffer − ceil(`_firm_owed` / `firm_loan_term`), 0).

- [ ] **Step 1: Write the failing tests.**
  - `test_buffer_from_outlays`: outlays 100, 100, 100 → 90; wages paid 120 → 120.
  - `test_draw_out_of_undrawn_profit`: cash 300, buffer 90, undrawn 150 → draw 150, cash 150, owner +150; undrawn 500 → 210.
  - `test_retention_for_wanted_capital`: 10 units wanted at price 25 → draw 0.
  - `test_injection_meets_payroll`: bill 100, cash 40, no line, money 200 → injects 60, both paid 50, money 140, no arrears; household debt 180 → injects 20, paid 30 and 30, distress flag.
  - `test_no_injection_when_test_fails`: `_loss_months` 6 → no injection.
  - `test_injection_at_step_10`: due 80, cash 30, money 200 → injects 50, paid in full, money 150.
  - `test_investment_budget_from_firm_cash`: cash 400, buffer 90, owed 60, term 1 → 250.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the file and `tests/test_survival_checks.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: owner draws, injections and the firm buffer"`

---

### Task 10: Exits on the books, closure, liability (arms `books_only`, `books`, `books_guarantee`)

**Files:** change `economy.py`, `bank.py`. Test: `tests/test_survival_exit.py`.

**Interfaces:**

- `_exit_cause` under `exit_rule="books"`, first that applies: `"distress_loan"` (`_defaulted`), `"distress_wage"` (`_wage_unpaid`); if assets cover debt (firm cash + floor(`fire_sale_haircut` × book) ≥ `_firm_owed`): `"solvent_loss"` (`_loss_months ≥ exit_patience`, the loss judged on the profit window's mean over the months since founding, the founding month excluded: available = `_firm_months() − 1`) or `"solvent_dormant"` (`_dormant_months > dormancy_max`). `net_worth` and household debt close no firm.
- `_end_firm` of a books firm (after `_close_firm` paid final pay pro rata from what it holds): firm cash pays each lender's claim (debt + suspense) pari passu (`pro_rata_cuts`), suspense first; under `guarantee` the owner's net household money then pays the rest the same way; what is left is written off (`_firm_default`, banned only for a distress cause). Written-off principal this month (step 10's default too) becomes `_lot_claims[head][b]` when the firm lists a lot; the remaining cash goes to the owner's money, not the treasury.
- `Bank.recover(coins)`: equity += coins, `coins_out` −= coins, `recovered` += coins (a counter outside `BankMonth`, reset at `start_month`, added to `cash_profit()` and `profit()`; 0 by default). Under books `_pay_lot` pays the seller's `_lot_claims` pari passu first (buyer's bank → lender, `recover`), the rest to the seller; claims of a seller with no lot left are dropped.

- [ ] **Step 1: Write the failing tests.**
  - `test_unpaid_wage_is_distress`: a pro-rata payroll → `"distress_wage"` at 10b.
  - `test_default_is_distress`: `"distress_loan"`.
  - `test_solvent_loss_pays_creditors_then_owner`: 6 loss months, cash 120, owed 50 → bank paid 50, owner +70, treasury unchanged.
  - `test_insolvent_firm_keeps_running`: cash 20, book 0, owed 50, 6 loss months → no exit.
  - `test_founding_month_excluded_from_loss`: profits −100 (founding), 10, 10 → not losing.
  - `test_solvent_dormant`: 7 dormant months → `"solvent_dormant"`.
  - `test_limited_liability_pro_rata`: cash 30, owed 40 and 20 at two banks → paid 20 and 10, 20 and 10 written off, owner money unchanged.
  - `test_guarantee_owner_pays`: the same with owner net money 25 → owner pays 17 and 8, 3 and 2 written off.
  - `test_lot_proceeds_recover_claims`: claims 20 and 10; a 15-coin sale → recovered 10 and 5, seller nothing; a later 30-coin sale → 10 and 5, seller 15; bank identities exact.
  - `test_household_debt_closes_no_firm`: money 10, household debt 400, cash 300 → no exit.
  - `test_arrears_worker_at_closure` (Review Focus 3): a distress closure pays unpaid staff pro rata from what is held, once; each becomes a seeker with reservation = its posted wage.
  - `test_dormant_line_called` (Review Focus 5): cash 30, called debt 50, owner test passing, money 100 → injects 20, paid; money 0 → `"distress_loan"`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q -m "not slow"`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: exits on the firm's books and limited liability"`

---

### Task 11: Profit pool, measures, acceptance

**Files:** change `economy.py`; create `src/econostockes/survival_measures.py`; extend `tests/test_survival_checks.py`. Test: `tests/test_survival_measures.py`.

**Interfaces:**

- Pool terms, coins this month (spec §6): `profit` = capitalist revenue (pre-tax) − capitalist wages paid; `owner_spending` = E1 spending by capitalist heads (dormant included, at spend time) at markets with goods; `investment` = capital orders at markets with goods; `nonowner_net_saving` = capitalist wages − E1 spending of everyone else at markets with goods; `noncapitalist_revenue` = revenue booked to co-op, state or treasury. Identity: profit = owner_spending + investment − nonowner_net_saving − noncapitalist_revenue, exact.
- Measures (pure, `records`, `start`): `hazard_by_size(records, start, edges=(1, 2, 5)) -> np.ndarray` (exits at t+1 over firm-months by staff at t); `wage_change_shares(records, start) -> dict` (worker-years with the same employer at both ends of a 12-month block: `no_change`, `cut`); `buffer_days(records, start) -> dict` (30 × cash ÷ buffer-implied outlays, `median`, `q25`, `q75`, numpy linear percentiles); `job_to_job_rate`; `wage_bill_share`; `phillips_beveridge(records, start) -> dict` (yearly mean posted-wage growth against the vacancy rate V ÷ (V + employed): `slope`, `corr`; searching u against it: `beveridge_corr`); `exit_cause_shares(spells) -> dict` with `solvent`.

- [ ] **Step 1: Write the failing tests.**
  - `test_pool_identity_every_month` (slow): the capital arm with `record_survival`, then everything on, 36 months each: the identity holds each month.
  - `test_hazard_by_size`: 10 one-worker firms with 3 exits → 0.3; 4 firms of 2–4 with 1 exit → 0.25.
  - `test_wage_change_shares`: stayer-years 50→50, 50→50, 50→52, 50→48 → no change 0.5, cut 0.25.
  - `test_buffer_days`: cash 45, 90, 180 against outlays 100 each → median 27, q25 20.25, q75 40.5.
  - `test_exit_cause_shares`: one of each book cause → solvent 0.5.
  - `test_job_to_job_rate`: 6 moves over 300 employed months → 0.02.
  - `test_measures_nan_on_empty`.
  - **[bit-identity]** `test_each_switch_alone_off_matches_pins` (slow): each switch off with its parameters changed (`search_sample` 3, `otj_search` 0.3, `reservation_decay` 0.2, `raise_step` 0.03, `cut_patience` 12, `rent_share` 0.15, `u_star_months` 60, `equity_months` 2, `buffer_days` 62) gives the six pins.
  - `test_identities_everything_on` (slow): capital arm, books + guarantee + adaptive, all layer-1 switches, 120 months, seeds 0 and 1; and `"vu"` seed 0: money, per-bank, capital and firm-cash gaps 0, pool identity, no money or firm cash below 0, some draws, job-to-job moves and raises.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: profit pool, survival measures and acceptance checks"`

---

### Task 12: Experiment script

**Files:** create `experiments/survival_a.py`. Test: `tests/test_survival_a_experiment.py`.

**Interfaces:**

- `arm_config(arm) -> (dict, MoneyConfig, BankingConfig, CapitalConfig, SurvivalConfig)`, raising naming `arm` for an unknown one; every arm on `capital_a.arm_config`'s base with `record_firms` and `record_survival`:
  - `capital`, `exit` (capital A's arms, rerun); `posted` (+ `posted_wage`); `search` (+ `wage_search`); `wages` (+ `vacancy_wages`); `wages_taylor` (+ adaptive); `wages_vu` (+ `"vu"`); `wages_rent` (+ `rent_sharing`); `wages_exit` (`wages`'s switches on `exit`); `books_only` (`capital` with `exit_rule="books"`, `firm_books`); `books` (`wages_taylor` + books); `books_guarantee`.
  - Sweeps against `wages`: `raise_step` 0.01, 0.03; `cut_patience` 12, 48; `search_sample` 3, 7; `otj_search` 0, 0.3; `reservation_decay` 0.05, 0.2. Against `books`: `equity_months` 2, 12; `buffer_days` 13, 62; `exit_patience` 3, 12; `dormancy_max` 3, 12.
  - `baseline_of` per spec §7 (`posted`, `books_only` against `capital`; `search` against `posted`; `wages` against `search`; `wages_taylor`, `wages_vu`, `wages_rent` against `wages`; `wages_exit` against `exit`; `books` against `wages_taylor`; `books_guarantee` against `books`; `exit` against `capital`).
- `run_experiment(out_dir, *, quick=False, seeds=(0, …, 4), workers=1, arms=None)`, built as `capital_a._build` with `survival=`. Per run: survival at 12/60/120 months, both of capital A's readings; hazard by age (bins 0–12, 12–24, 24–60, 60–120, 120–240 months) and by size; size by age; wage-bill share; profit pool terms and margin (profit ÷ revenue); unemployment, all and searching; Phillips and Beveridge; job-to-job rate; no-change and cut shares; exits by cause, solvent share; mean draw per firm-month; buffer days; founding stakes in months of posted wage (median); recoveries; class shares; policy rate; price drift. `summary`, `steps` seed-paired; `checks`: `identity_exact`, `bank_books_exact`, `capital_identity_exact`, `firm_cash_exact`, `pool_exact`, `capital_matches_capital_a` (final money, homes, employers of `capital` equal `capital_a`'s `capital` arm on every seed); `targets` (spec §7 with sources, built-in / genuine labels). Writes `results/survival_a.json`, NaN as null.
- CLI: `uv run python -m experiments.survival_a [--quick] [--workers 8] [--out results]`.

- [ ] **Step 1: Write the failing tests:** `test_arm_configs` (every arm builds; each step's arm differs from its baseline in exactly its named switches or sweep); `test_quick_experiment_writes_json` (slow: arms `capital` and `books`, seeds 0 and 1, quick; JSON equals the return value; every check true).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: firm survival experiment, layers 1-2"`

---

### Task 13: Run and write `docs/results/11-survival-a.md`

**Files:** create `docs/results/11-survival-a.md`.

- [ ] **Step 1: Run** `uv run python -m experiments.survival_a --workers 8 --out results` (in the background; it is long). Every check must be true; otherwise stop and report.
- [ ] **Step 2: Write** the document in eight sections:
  1. Setup: base, seeds, window, arms, labels (as `10-capital-a.md`).
  2. Posted wages: profit noise and survival against `capital`.
  3. Search and firing: vacancies, unemployment (all and searching), job-to-job moves, survival.
  4. Wage setting: raises, cuts, no-change and cut shares against Grigsby (a third, 2.4%), Phillips and Beveridge curves, wage-bill share and margin; the Taylor arms and rent sharing; `wages_exit`.
  5. Firm books: draws, buffers in days (median 27, IQR 13–62), stakes, exits by cause and solvent share (≈⅓, Headd), survival at 1/5/10 years (79.6/50.6/34.7%), hazard by age (2.03%/month at age 1) and size, size by age; `books_guarantee`.
  6. The profit pool: its terms by arm, and how retained cash moves owners' spending (spec §8).
  7. Built in against genuine, per spec §7: built in are the removal of wage noise, δ, the 27-day buffer median, the 6-month equity cap, the draws, the Taylor gap averaging zero, the pool identity, job-to-job moves in part; genuine are survival, hazards, size by age, wage-bill share and margin, unemployment, the curves, wage-change frequencies, exit causes, the entry flow.
  8. Sweeps and limits (the risks of spec §8 as measured).
- [ ] **Step 3: Check the writing rules:** each number traces to the JSON; "a ± b (n = 5)" is mean ± sd, ddof 1; steps are paired by seed and say whether they exceed the spread; explanations are labelled tested, likely or consistent with; results are reported against targets, never tuned to them.
- [ ] **Step 4: Trace** every number against the JSON with `uv run python -c "import json; …"`.
- [ ] **Step 5: Commit** `git add docs/results/11-survival-a.md && git commit -m "docs: firm survival layers 1-2 results"`

---

## Done when

- `uv run pytest -q` passes, slow tests included, with existing tests unmodified and the six pins unchanged.
- Every check in `results/survival_a.json` is true.
- The results document traces every number to that file.

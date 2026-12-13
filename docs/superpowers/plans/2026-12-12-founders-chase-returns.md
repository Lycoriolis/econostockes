# Founders Chase Returns (stage 4d) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure whether founders can see the return gap (pilot), and if they can, give them a rule to move toward higher returns and read the five pre-registered verdicts on ten rows.

**Architecture:** The pilot comes first and needs no model change: it reads each market's monthly owner revenue and wages from the existing `MonthRecord` and measures the aim rate. Only if the pilot fixes a window and an estimator are the founder rule (economy.py, off by default and bit-identical when off), the main rows, the trace and the full run built. One experiment script, `experiments/founders.py`, reuses `experiments/transport_c.py`'s `Task`, `_Run` and `_returns_run`.

**Tech Stack:** Python 3, numpy, pytest, uv, matplotlib (figures as in transport_c).

**Spec:** `docs/superpowers/specs/2026-12-12-founders-chase-returns-design.md`

## Global Constraints

- No forcing: money moves only when an agent decides to move by comparing what it can see; no caps, quotas, top-ups or imposed balances.
- Report against targets, never tune: the pilot rule, the rows, the readouts and the verdicts are fixed by the spec before any run; nothing is changed after a run is seen.
- `founder_mobility` 0 (the default): no draw, no state change, no record change; every earlier result is unchanged.
- The founder move draws only from its own generator, `self.rng.spawn(1)[0]`, spawned after every other spawned generator and only when `founder_mobility > 0`.
- Pilot rule (spec 7.0): W in (3, 12, 36); estimators "sums" ((Σ revenue − Σ wages) / Σ wages) and "mean" (mean of monthly ratios over months with wages paid); aim rate over the half of the ring's edges with the largest |A_i − A_j|, ties and missing values counted as misses; the main runs use the shortest W, and at that W the estimator with the higher aim rate, whose aim rate is ≥ 0.60; if none, the stage stops at the pilot.
- Main rows (spec 7.1): ring of 32, δ 0.2, L 16, 10 seeds, stage 4c's protocol (60 discarded months, dial on before month 61, 300 months on, last 240 the steady window).
- Rows 1, 3, 5 must equal stage 4c's stored per-seed sizes in `results/transport_c.json` exactly (K1).
- Every comparison between rows is paired by seed, in standard errors over the 10 seeds; "beyond three standard errors" throughout.
- The laptop has 4 cores and runs hot: experiments with `--workers 6` at most; the full test suite (about 14 minutes) runs alone, in the background.
- Commits carry no `Co-Authored-By` or other trailer; nothing is pushed.

## Review Focus

1. A market with no wages paid in some of the W months (or in all): R̂ is missing there and no founder moves into or out of it on that comparison; the aim rate counts it as a miss, never as nan → Task 1 test `test_aim_rate_counts_missing_as_miss`.
2. The founder move with `founder_mobility` 0 must not touch `self.rng` or spawn a generator, or every later draw shifts → Task 4 test `test_founder_off_spawns_nothing_and_matches_base`.
3. An agent who moved by migration in the same activation must not also make a founder move; a dormant firm's head never moves → Task 4 tests `test_no_founder_move_after_migration`, `test_heads_never_move`.
4. Founder moves are added to both the `MIGRATION` flows (the per-node flow identity holds) and the founder flows (so movers = migration − founder) → Task 4 test `test_founder_flow_in_migration_and_own_record`.
5. Moves in the last 12 months of the window have no 12-month outcome: they are left out of the outcome shares, not counted as unemployed → Task 5 test `test_outcomes_skip_moves_without_12_months`.

---

### Task 1: Pilot measures

**Files:**
- Modify: `src/econostockes/transport.py` (append)
- Test: `tests/test_founder_measures.py`

**Interfaces:**
- Produces: `published_return(revenue: np.ndarray, wages: np.ndarray, window: int, estimator: str) -> np.ndarray` — inputs (T, K) per-market monthly owner revenue and wages paid; returns (T, K), row t the R̂ seen at the end of month t from months t − window + 1 .. t, nan for t < window − 1 and where no wages were paid in those months; estimator "sums" or "mean" (any other: ValueError).
- Produces: `aim_rate(r_hat: np.ndarray, dial: np.ndarray, edges: np.ndarray, months: slice, steepest_half: bool = True) -> float` — over the given months and the edges (E, 2), the share of (month, edge) comparisons where R̂ is strictly higher at the end with the higher A; missing or tied R̂ is a miss; with `steepest_half` only the ⌈E/2⌉ edges with the largest |A_i − A_j| (ties in |ΔA| broken by edge order).
- Produces: `pilot_choice(rates: dict[tuple[int, str], float], threshold: float = 0.6) -> tuple[int, str] | None` — keys (W, estimator); the shortest W having an estimator ≥ threshold, at that W the estimator with the higher rate ("sums" on a tie); None if no rate reaches threshold.

- [ ] **Step 1: Write the failing tests**

```python
def test_published_return_sums_and_mean():
    rev = np.array([[3.0, 0.0], [5.0, 4.0], [4.0, 4.0]])
    wag = np.array([[2.0, 0.0], [2.0, 2.0], [4.0, 2.0]])
    s = published_return(rev, wag, 2, "sums")
    assert np.isnan(s[0]).all()
    assert s[1] == pytest.approx([(8 - 4) / 4, (4 - 2) / 2])
    m = published_return(rev, wag, 2, "mean")
    assert m[1] == pytest.approx([(0.5 + 1.5) / 2, 1.0])   # market 1: only the month with wages
    assert m[2] == pytest.approx([(1.5 + 0.0) / 2, (1.0 + 1.0) / 2])

def test_published_return_rejects_unknown_estimator():
    with pytest.raises(ValueError):
        published_return(np.ones((3, 2)), np.ones((3, 2)), 2, "median")

def test_aim_rate_counts_missing_as_miss():
    r_hat = np.array([[1.0, 2.0, np.nan]])          # one month, three markets
    dial = np.array([1.0, 1.2, 1.4])
    edges = np.array([[0, 1], [1, 2]])
    assert aim_rate(r_hat, dial, edges, slice(0, 1), steepest_half=False) == 0.5

def test_aim_rate_steepest_half_and_ties():
    r_hat = np.array([[1.0, 1.0, 3.0, 0.0]])
    dial = np.array([1.0, 1.1, 1.5, 1.0])
    edges = np.array([[0, 1], [1, 2], [2, 3], [3, 0]])   # |dA| .1 .4 .5 0
    assert aim_rate(r_hat, dial, edges, slice(0, 1)) == 1.0          # edges (1,2), (2,3)
    assert aim_rate(r_hat, dial, edges, slice(0, 1), steepest_half=False) == 0.5  # tie (0,1) and flat (3,0) miss

def test_pilot_choice_rule():
    assert pilot_choice({(3, "sums"): .55, (3, "mean"): .52, (12, "sums"): .61,
                         (12, "mean"): .64, (36, "sums"): .9, (36, "mean"): .9}) == (12, "mean")
    assert pilot_choice({(3, "sums"): .6, (3, "mean"): .6}) == (3, "sums")
    assert pilot_choice({(3, "sums"): .5, (36, "mean"): .59}) is None
```

- [ ] **Step 2: Run** `uv run pytest tests/test_founder_measures.py -q` — expected: FAIL, names not defined.
- [ ] **Step 3: Implement** the three functions in `src/econostockes/transport.py`, numpy only, no state.
- [ ] **Step 4: Run** `uv run pytest tests/test_founder_measures.py -q` — expected: 5 passed.
- [ ] **Step 5: Commit** `git commit -m "feat: what founders would see, the aim rate and the pilot rule"`.

---

### Task 2: The pilot in `experiments/founders.py`

**Files:**
- Modify: `experiments/transport_c.py` (`Task`: two fields; `_Run`: pass one to the config; `_returns_run`: scale the dial)
- Create: `experiments/founders.py`
- Test: `tests/test_founders_experiment.py`

**Interfaces:**
- Consumes: Task 1's `published_return`, `aim_rate`, `pilot_choice`; `transport_c.Task`, `_Run`, `_returns_run`, `_dial`, `RETURNS_SETTINGS`.
- Produces: `transport_c.Task` gains `founder_mobility: float = 0.0`, `founder_window: int = 3`, `founder_estimator: str = "sums"` and `dial_scale: float = 1.0` (after `record_spenders`); `_Run` passes the three founder fields to `EconomyConfig` (as `founder_mobility`, `founder_return_window`, `founder_return_estimator`) only when `founder_mobility` is not 0 (until Task 4 the config has no such fields: setting them raises); `_returns_run` switches on `task.dial_scale * _dial(...)`. Stage 4c's behaviour and rng keys are unchanged.
- Produces: `founders.FOUNDER_SIGNAL: tuple[int, str] | None = None` (set by Task 3); `founders.STAGE_STOPPED: bool | None = None` (set by Task 3); `founders.run_founders(out_dir, *, quick=False, seed=0, workers=None, only=None) -> dict` writing `results/founders.json`; CLI `uv run python experiments/founders.py [--quick] [--only pilot|main ...] [--out results] [--workers N]`.
- Pilot tasks: experiment key `"returns"`, `setting_index` = `RETURNS_SETTINGS.index((0.2, 16, 0.5, 0.05))` (6), seed indices 0–9, seed 0: the same economies as stage 4c's default row. Per run the step is wrapped (as in `experiments/check_r1_employers.py`) to keep each month's per-market owner revenue and wages (`transport_c._owner_sums`), months 1 to 300; the pilot result holds, per (W, estimator), the aim rate over the steady window on the steepest half (pooled over seeds, and per seed) and over all edges, plus the per-market mean and sd of the monthly coin return and the neighbour gap of the window-mean R̂ (signal to noise, for the report), and `pilot_choice(...)`.

- [ ] **Step 1: Write the failing tests**

```python
def test_task_defaults_leave_stage_4c_unchanged():
    t = tc.Task("returns", 6, 0, 0, "ring", 32, 0, 200, 0.5, 60, 300, delta=0.2, length=16)
    assert t.founder_mobility == 0.0 and t.dial_scale == 1.0 and t.key == ("returns", 6, 0)

def test_quick_pilot_writes_rates_for_every_window_and_estimator(tmp_path):
    out = fo.run_founders(tmp_path, quick=True, only=["pilot"], workers=1)
    rates = out["pilot"]["aim_rate"]
    assert set(rates) == {f"{w} {e}" for w in (3, 12, 36) for e in ("sums", "mean")}
    assert all(0.0 <= v["steepest_half"] <= 1.0 for v in rates.values())
    assert "choice" in out["pilot"] and (tmp_path / "founders.json").exists()

def test_quick_pilot_economies_match_stage_4c_default(tmp_path):
    # the pilot's first seed is stage 4c's default-row economy: same x series
    out = fo.run_founders(tmp_path, quick=True, only=["pilot"], workers=1)
    ref = tc.run_transport_c(tmp_path / "c", quick=True, only=["returns"], workers=1)
    assert out["pilot"]["x_seed0"] == pytest.approx(fo.default_x_seed0(ref))
```

`default_x_seed0(result)` is a small helper in founders.py reading the stage 4c default row's first seed's `x` series from a transport_c result (quick mode stores it the same way).

- [ ] **Step 2: Run** `uv run pytest tests/test_founders_experiment.py -q` — expected: FAIL.
- [ ] **Step 3: Implement** the Task fields, `_Run`/`_returns_run` changes, and the pilot part of `experiments/founders.py` (docstring with usage; `--only` default: the pilot alone while `FOUNDER_SIGNAL` is None, as transport_c skipped threshold).
- [ ] **Step 4: Run** `uv run pytest tests/test_founders_experiment.py tests/test_transport_c_experiment.py -q` — expected: all pass (stage 4c's tests unchanged).
- [ ] **Step 5: Commit** `git commit -m "feat: the stage 4d pilot, what founders would see on stage 4c's default row"`.

---

### Task 3: Run the pilot and record its choice (controller)

**Files:**
- Modify: `experiments/founders.py` (`FOUNDER_SIGNAL`, `STAGE_STOPPED`, with a dated comment)
- Modify: `docs/superpowers/specs/2026-12-12-founders-chase-returns-design.md` (a dated paragraph in 7.0 with the pilot's table)

- [ ] **Step 1:** Run in the background, alone: `uv run python experiments/founders.py --only pilot --out results --workers 6 > results/founders_pilot.log 2>&1`. Expected: 10 runs, about 6 minutes; `results/founders.json` with `pilot.choice`.
- [ ] **Step 2:** Set `FOUNDER_SIGNAL` to the stored `choice` exactly as the rule gave it, and `STAGE_STOPPED = FOUNDER_SIGNAL is None`. Add to spec 7.0 a paragraph dated the day of the run with the aim rates (steepest half and all edges) for the six (W, estimator) pairs and the signal-to-noise numbers.
- [ ] **Step 3: Commit** `git commit -m "docs: stage 4d pilot, founders see <choice or: not enough>"`.
- [ ] **Step 4:** If `STAGE_STOPPED`, skip Tasks 4 to 7 and go to Task 8 in its pilot-only form.

---

### Task 4: The founder move in the economy

**Files:**
- Modify: `src/econostockes/economy.py` (config fields, init, `_activate`, a new `_founder_move_rule`, month-end update of R̂, the move log)
- Modify: `src/econostockes/record.py` (`MonthRecord.founder_flows: np.ndarray | None = None`, last field)
- Modify: `src/econostockes/_economy_record.py` (fill `founder_flows` when the rule is on)
- Test: `tests/test_founder_move.py`

**Interfaces:**
- Consumes: Task 1's `published_return` semantics (the economy keeps its own rolling per-market owner revenue and wages; it does not import the pure function, but the slow test compares them).
- Produces: `EconomyConfig.founder_mobility: float = 0.0`, `founder_return_window: int = 3`, `founder_return_estimator: str = "sums"` (validated: mobility in [0, 1], window ≥ 1, estimator "sums" or "mean"); `Economy.published_return` (np.ndarray of K, nan where missing; all nan before the first month end); `Economy.founder_moves: list[tuple[int, int, int, int]]` of (month, agent, from_node, to_node), appended only when the rule is on; `MonthRecord.founder_flows` (K, K) int64 money moved by founder moves that month, None when off.
- The rule (spec 5): at step 2b of `_activate`, after `_migration_rule(a)`; eligible: `employer[a] < 0`, not `_firm_owner[a]`, `firm_type[a] == NO_FIRM`, not `PUBLIC`, `a not in self.goods`, did not move by migration in this activation, and passes H1's cash condition for the config in use (base: `2 * self._credit_money(a) > self._two_avg_wage`; under `firm_books`: `self._h1_may_found(a)[0]`); then with probability `founder_mobility` (from `_founder_rng`) pick one neighbour uniformly (`_founder_rng`) and move if `published_return[there] > published_return[here]` (both finite). A move sets `home[a]`, adds `money[a]` to `_flows[MIGRATION, here, there]` and to the founder flows, appends to `founder_moves`, and sets the same trigger as migration.
- R̂ at month end: after the month's revenue and wages are booked, push the month's per-market sums (by owner's home, every agent counted, as `transport_c._owner_sums`) into a rolling buffer of `founder_return_window` months and recompute `published_return`. Draws nothing.

- [ ] **Step 1: Write the failing tests**

```python
def test_founder_off_spawns_nothing_and_matches_base():
    # three configs (base; s 0.5 mobility 0.05 with the dial; record_spenders on): 24 months
    # with founder_mobility 0 give records equal field by field to a run built without the field
    for cfg in CONFIGS:
        a, b = run(cfg), run(replace(cfg, founder_mobility=0.0))
        assert records_equal(a, b) and b[-1].founder_flows is None

def test_founder_moves_only_toward_higher_published_return():
    eco = small_ring_economy(founder_mobility=1.0)
    eco.published_return = np.array([0.1, 0.5, np.nan, 0.2])   # hand-set before a step
    moves = step_and_collect_moves(eco)
    for _, a, here, there in moves:
        assert np.isfinite(eco_r_before[here]) and eco_r_before[there] > eco_r_before[here]

def test_no_founder_move_after_migration():
    ...  # an agent that migrates in an activation makes no founder move in it (spy on both rules)

def test_heads_never_move():
    # 60 months at founder_mobility 1.0, s 0.5: no agent heading a running or dormant firm,
    # and no public manager, ever appears in founder_moves at the month of its move
    ...

def test_founder_flow_in_migration_and_own_record():
    recs = run(cfg_on, months=36)
    for r in recs:
        assert (r.founder_flows <= r.flows[MIGRATION]).all()
        assert r.total_money == recs[0].total_money                       # K2
    assert sum(r.founder_flows.sum() for r in recs) == sum(money moved per logged move)

def test_published_return_matches_pure_function():
    # 30 months on, the economy's published_return each month equals
    # transport.published_return over the recorded per-market owner sums, both estimators
    ...
```

- [ ] **Step 2: Run** `uv run pytest tests/test_founder_move.py -q` — expected: FAIL.
- [ ] **Step 3: Implement** as in Interfaces. Spawn `_founder_rng` at the end of `__init__`, only when `founder_mobility > 0`.
- [ ] **Step 4: Run** `uv run pytest tests/test_founder_move.py tests/test_market_productivity.py tests/test_spender_record.py -q` — expected: all pass.
- [ ] **Step 5: Commit** `git commit -m "feat: founders who move toward higher published returns, off by default"`.

---

### Task 5: The main rows, readouts and verdicts

**Files:**
- Modify: `src/econostockes/transport.py` (verdict functions)
- Modify: `experiments/founders.py` (rows 1–10, readouts, K checks, verdicts, figures)
- Test: `tests/test_founder_measures.py`, `tests/test_founders_experiment.py`

**Interfaces:**
- Consumes: Task 4's config fields, `Economy.founder_moves`, `MonthRecord.founder_flows`; Task 3's `FOUNDER_SIGNAL`.
- Produces in `transport.py`: `read_founders_verdict(rows: dict, moves_per_month: float) -> dict` with keys `"active"` (bool; False if `moves_per_month < 1.0`), `"money"` ("more" | "no more" | "less" | None), `"gap"` ("closes" | "narrows" | "stays" | "widens" | None), `"flow"` ("follows" | "against" | "no net flow" | None), `"stability"` ({"row 6": "smooth" | "oscillates", "row 7": ...} or None), `"beside"` (verdict 1's reading on row 4 − row 3 and row 7 − row 5, verdict 2's on row 7, each by the same rule), and `"inputs"` (every gap in se). `rows` maps row number (3 to 7) to per-seed lists: `x`, `coin_return`, `net_flow_founders`, `lag1_dx`, `no_price_share`. Rules exactly as spec 8: verdict 1 on row 6 − row 5 paired; 2 on row 6's return pattern (closes: within 3 se of 0; narrows: else row 6 − row 5 below 0 beyond 3 se; widens: above 0 beyond 3 se; stays otherwise); 3 on row 6's founder net-flow pattern against the sign of row 5's return pattern; 4 oscillates if (lag1 of row k − row 5 below 0 beyond 3 se and the mean lag1 of row k < −0.5) or the mean no-price share ≥ 0.01. Inactive: verdicts 1–4 None.
- Rows in `founders.py` (spec 7.1 table), each a `Task("returns", setting_index, j, seed, ...)` with the stage 4c setting index of its (δ, L, s, mobility): rows 1 → 14, 2 → 14, 3 → 15, 4 → 15, 5 → 6, 6 → 6, 7 → 6, 8 → 6 with `delta=0.0`, 9 → 6 with `dial_scale=100.0`, 10 → 6 with `dial_scale=100.0`; `founder_mobility` 0 / 0.05 / 0 / 0.05 / 0 / 0.05 / 0.25 / 0.25 / 0.05 / 0; the window and estimator from `FOUNDER_SIGNAL`. Seeds 0–9, seed 0.
- Per run: `tc._returns_run`'s result, plus (from a wrapped step) the founder net-flow pattern series and window size, founder moves per month, the aim rate of moves made (share toward the higher-A neighbour), the no-price share (readout (a): months × markets with nothing on sale, from `_Run.on_sale`), the lag-1 autocorrelation of the monthly change in x over the window (`tc._lag1`), and mover outcomes: for each logged move with at least 12 months left in the run, "founded" if the mover headed a firm at any month end in the 12 after, else "hired" if employed at the 12th month end, else "unemployed"; plus the share that moved again within 12 months.
- K checks stored with the result: K1 (rows 1, 3, 5 sizes equal `results/transport_c.json` per seed, read when the file exists, else marked "not checked"), K2 and K3 from the runs, R1/R1e on row 1, K4 on row 8, K5 on row 2.

- [ ] **Step 1: Write the failing tests**

```python
def test_founders_verdict_rules():
    base = {5: dict(x=[.06]*5 + [.07]*5, coin_return=[.04]*10, net_flow_founders=[0]*10,
                    lag1_dx=[-.1]*10, no_price_share=[0]*10)}
    rows = {**base, 6: dict(x=[.08]*5 + [.09]*5, coin_return=[.0, .01, -.01]*3 + [.0],
                            net_flow_founders=[.01]*5 + [.02]*5, lag1_dx=[-.1]*10,
                            no_price_share=[0]*10), 7: base[5]}
    v = read_founders_verdict(rows, moves_per_month=12.0)
    assert (v["money"], v["gap"], v["flow"]) == ("more", "closes", "follows")
    assert v["stability"]["row 6"] == "smooth"
    assert read_founders_verdict(rows, moves_per_month=0.5)["money"] is None

def test_outcomes_skip_moves_without_12_months():
    # a move logged at month 295 of 300 is not in the outcome shares
    ...

def test_quick_main_rows_and_k1(tmp_path):
    out = fo.run_founders(tmp_path, quick=True, only=["main"], workers=1)
    assert set(out["main"]["rows"]) == {str(i) for i in range(1, 11)}
    assert set(out["verdicts"]) >= {"active", "money", "gap", "flow", "stability"}
```

- [ ] **Step 2: Run** `uv run pytest tests/test_founder_measures.py tests/test_founders_experiment.py -q` — expected: the new tests FAIL.
- [ ] **Step 3: Implement**; figures `17-founders_build_up.png` (x and return pattern by month, rows 5–7) and `17-founder_moves.png` (moves per month and outcome shares).
- [ ] **Step 4: Run** the same command — expected: all pass.
- [ ] **Step 5: Commit** `git commit -m "feat: stage 4d main rows, readouts and verdicts"`.

---

### Task 6: Trace script

**Files:**
- Create: `experiments/trace_founders.py`
- Test: `tests/test_trace_founders.py`

**Interfaces:**
- Consumes: `results/founders.json` (Tasks 2 and 5), `results/transport_c.json` for K1.
- Produces: `uv run python -m experiments.trace_founders [founders.json]` printing every number the report will quote: the pilot table and choice; per row the sizes (mean ± sd, n, se from 0) and per-seed values; K1–K5, R1, R1e pass/fail with numbers; the verdict inputs and paired gaps; the mover outcomes; the rounding check. It recomputes the pilot choice and every verdict from stored per-seed values, compares with the stored ones, prints "checked N stored values against recomputation: M mismatches", and exits 1 if M > 0. With only a pilot in the file it traces the pilot alone.

- [ ] **Step 1: Write the failing test**: on a quick JSON (pilot and main), exit 0 and "0 mismatches"; after altering one stored verdict input in a copy, exit 1.
- [ ] **Step 2: Run** `uv run pytest tests/test_trace_founders.py -q` — expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** it — expected: pass.
- [ ] **Step 5: Commit** `git commit -m "feat: trace for stage 4d"`.

---

### Task 7: Full run (controller)

- [ ] **Step 1:** Run the full test suite alone, in the background: `uv run pytest -q`. Expected: all pass.
- [ ] **Step 2:** Run in the background, alone: `uv run python experiments/founders.py --only main --out results --workers 6 > results/founders_full.log 2>&1`. Expected: 100 runs, about an hour.
- [ ] **Step 3:** `PYTHONPATH=. uv run python experiments/trace_founders.py results/founders.json > results/trace_4d.txt`. Expected: exit 0, 0 mismatches; K1 passes.

---

### Task 8: Results document 17

**Files:**
- Create: `docs/results/17-founders.md`; copy figures to `docs/results/figures/17-*`.

- [ ] **Step 1:** Write the report in the style of doc 16: header with commands, commits and wall times; the pilot (aim rates, signal to noise, the choice or the stop); if the main rows ran: known answers K1–K5, R1, R1e each pass/fail; the five verdicts with their inputs; the mover outcomes; the rounding check; what it means for the audit and the thesis (offered; the owner decides wording); limits, with ownership across markets as the next step. In the pilot-only form: the pilot, why the stage stopped, what that does and does not show (spec 10), and the next step. Every number from the trace.
- [ ] **Step 2:** Check every number in the body against the trace output with a script kept in the plan's workspace; fix mismatches until 0.
- [ ] **Step 3: Commit** `git commit -m "docs: results 17, founders chase returns"`.

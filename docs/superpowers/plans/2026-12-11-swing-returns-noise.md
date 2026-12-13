# Stage 4c: price swing, returns and noise against size — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and run the three measurements of stage 4c (the price swing and its threshold, a
productivity wave with the returns verdict, noise against size) and write results document `16`.

**Architecture:** Two additions to the model that change nothing when unused (a per-market
productivity dial, a spender-concentration record), pure measures in two new modules
(`swing.py`, `granular.py`) plus returns helpers in `transport.py`, one experiment script
`experiments/transport_c.py` modelled on `experiments/transport.py`, a trace script, and the report.

**Tech Stack:** Python 3.14, numpy, scipy (eigen-decomposition), matplotlib, pytest, uv.

**Spec:** `docs/superpowers/specs/2026-12-10-swing-returns-noise-design.md` (read it; section
numbers below are its).

## Global Constraints

- Base model only: banks, capital, public finance and firm survival stay off.
- Every earlier run is bit-identical with the dial unset and the spender record off.
- No forcing, no tuning to targets: readouts and verdict rules are exactly those of spec sections 6 and 7.
- 200 agents a market except experiment N; the first 60 months of every run are discarded.
- Seeds keyed as in `experiments/transport.py` (`GENERATORS_NOTE`), except that a graph is keyed by its graph index, not the seed index, so all seeds of a setting share one graph.
- "Beyond three standard errors" uses `transport.gap_in_se` (paired when same runs, else independent); against 0, mean / (sd / √n).
- Commit messages plain, no attribution or `Co-Authored-By` trailer.
- Run the full test suite alone (the laptop is hot); slow statistical tests carry `@pytest.mark.slow`.
- Work on branch `alpha/stage-4c` in a worktree; merge to main only when the owner says.

## Review Focus

1. A dial factor of exactly 1.0 at some markets: those firms must keep the integer path (no carry), so a dial of all ones is bit-identical to no dial. Test in Task 1.
2. Setting the dial mid-run, between months: output changes from the next activation, nothing is drawn, money unchanged at the moment of setting. Test in Task 1.
3. A market with goods but no spending, or spending but no goods, in a month: H_S and the variance split must skip that month for that market (nan), not divide by zero. Tests in Tasks 2 and 4.
4. Near-degenerate eigenvalues (ring pairs 0.0047 apart, the complete graph's nine equal ones): classes come from one decomposition and every seed uses them. Test in Task 3.
5. An onset outside the grid: reported as "≤ 0.85" or "> 1.20", and S2/S3 judged on the bound as spec 6.2 says. Test in Task 3.

---

### Task 1: The per-market productivity dial

**Files:**
- Modify: `src/econostockes/economy.py` (`EconomyConfig`, `Economy.__init__`, `_production_rule` near line 1700, `_monthly_production` near line 1725, firm ending near line 1329)
- Test: `tests/test_market_productivity.py`

**Interfaces:**
- Produces: `EconomyConfig.market_productivity: tuple[float, ...] | None = None`; `Economy.set_market_productivity(factors) -> None` (one finite value > 0 per node, a copy stored, used from the next activation, draws nothing); `Economy.dial_accounts() -> dict[str, np.ndarray]` with keys `"expected"` (float, Σ over activations of the producer's share `output_units(n, rho, A·f)/n`), `"units"` (int, whole units added by production) and `"dropped"` (float, `firm_carry` dropped at endings), each `(K,)` by the firm's home node, cumulative since the dial was set; zeros while unset.

- [ ] **Step 1: Write the failing tests**

```python
def test_unset_and_all_ones_are_bit_identical():   # fingerprint of 36 months, ring of 8, 400 agents
    assert fingerprints(dial=None) == fingerprints(dial=(1.0,) * 8)

def test_factor_scales_output_per_activation():    # Review Focus 1, R5 exact without endings
    # one firm at node 0 with factor 1.5, a second at node 1 with 1.0, no endings forced:
    # after the month, dial_accounts()["units"] + carry == expected, exactly (to 1e-9)
    # and node 1's firm_carry stays 0.0

def test_dropped_carry_is_counted():               # carry at an ending goes to "dropped"

def test_set_mid_run_draws_nothing():              # Review Focus 2
    # rng state and total_money identical immediately before and after set_market_productivity

def test_rejects_bad_factors():                    # wrong length, 0, negative, nan, inf -> ValueError

def test_s0_mobility0_market_money_stats_unchanged():  # slow: 5 seeds, ring 8, δ 0.2: mean |x pattern| within 3 se of dial-off
```

- [ ] **Step 2: Run them to see them fail** — `uv run pytest tests/test_market_productivity.py -v`: FAIL (no attribute `set_market_productivity`).
- [ ] **Step 3: Implement.** The factor multiplies `prod` where output is computed (`_production_rule`, `_monthly_production`), keyed by `self.home[owner]`. Keep `if rho == 1.0 and prod == 1.0` as the integer-path test on the product, so factor 1.0 stays integer. Config value, when set, is passed to the setter in `__init__` (length checked against `graph.n_nodes`). Accounts accumulate only while the dial is set.
- [ ] **Step 4: Run** `uv run pytest tests/test_market_productivity.py -v`: PASS; then `uv run pytest tests/test_economy_goods.py tests/test_demand_boost.py tests/test_transport.py -q`: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: per-market productivity dial, off by default"`

### Task 2: The spender-concentration record

**Files:**
- Modify: `src/econostockes/economy.py` (`EconomyConfig`, `_clear_markets` before `self._spenders` is reset), `src/econostockes/record.py` (`MonthRecord`), `src/econostockes/_economy_record.py` (`_record`)
- Test: `tests/test_spender_record.py`

**Interfaces:**
- Produces: `EconomyConfig.record_spenders: bool = False`; `MonthRecord.spent: np.ndarray | None = None` (int64 `(K,)`, coins that cleared at each node, 0 where no goods) and `MonthRecord.spender_hhi: np.ndarray | None = None` (float `(K,)`, Σ_b (coins b spent there / spent)², nan where nothing cleared). Both None when the flag is off; new fields go last, with defaults.

- [ ] **Step 1: Failing tests**

```python
def test_off_by_default_and_fields_none(): ...
def test_flag_changes_nothing_else():        # fingerprints with and without the flag equal
def test_hhi_hand_case():                    # two spenders 30 and 10 coins at a node with goods -> 0.625
def test_no_goods_node_is_nan_and_spent_zero():   # Review Focus 3
def test_spent_matches_price_times_goods():  # spent == round(price * goods_sold) where cleared
```

- [ ] **Step 2: Run** `uv run pytest tests/test_spender_record.py -v`: FAIL.
- [ ] **Step 3: Implement**: computed from `self._spenders[node]` in `_clear_markets` for nodes with goods, only when the flag is on.
- [ ] **Step 4: Run** the new tests and `uv run pytest tests/test_economy_goods.py tests/test_clearing.py -q`: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: optional record of spending and spender concentration by market"`

### Task 3: Swing measures

**Files:**
- Create: `src/econostockes/swing.py`
- Test: `tests/test_swing.py`

**Interfaces:**
- Produces:
  - `choice_matrix(neighbors: list[np.ndarray], mean_price: np.ndarray, s: float) -> np.ndarray` — P, rows sum to 1, P_ij ∝ p̄_j^(−s) over i and its neighbours.
  - `qp_matrix(P: np.ndarray, money: np.ndarray) -> np.ndarray` — QP with Q_ji = S_i P_ij / R_j.
  - `pattern_classes(qp: np.ndarray, tol: float = 0.01, drop_above: float = 0.99) -> list[dict]` — sorted by μ; each `{"mu": float, "patterns": np.ndarray (m, K)}` (left eigenvectors, unit norm); eigenvalues within `tol` of the class's first form one class.
  - `class_multiplier(log_price: np.ndarray, log_revenue: np.ndarray, money_dev: np.ndarray, patterns: np.ndarray) -> float` — inputs `(T, K)` deviations; OLS of revenue coordinate at t on price and money coordinates at t−1, stacked over the class's patterns; returns the price coefficient (nan if singular).
  - `onset(values_by_s: dict[float, list[float]], mark: float, above: bool, min_seeds: int = 3) -> tuple[float | None, str]` — smallest s where at least `min_seeds` seeds cross `mark` (`above` True: value > mark; False: value < mark); returns `(s, "")`, `(lowest_s, "at or below")` if crossed at the lowest s, `(None, "above")` if never.
  - `s2_passes(onset_result, predicted: float, grid: tuple[float, float], tol: float = 0.05) -> bool` and `s3_order(onsets: dict[str, tuple]) -> str` ("passes", "fails", "not decided"), judging bounds as spec 6.2.
  - `read_swing_verdict(class_rows: list[dict], s2: dict[str, bool], s3: str) -> str` — "holds", "holds where linear", "fails" (spec 7; 90% over classes with s(1−μ) ≤ 0.75).

- [ ] **Step 1: Failing tests**

```python
def test_ring_equal_spending_qp_is_a_squared():
    # ring of 16, equal money and prices, s 0.5: eigenvalues of QP == ((1 + 2 cos θ)/3)**2, θ = 2πk/16
def test_complete_graph_one_class_of_nine():        # complete 10: classes [μ≈0 with 9 patterns], uniform dropped
def test_classes_stable_under_noise():              # Review Focus 4: ring of 32, equal spending:
    # classes from the exact QP, and from QP with money perturbed by 1% noise, have the same
    # number of classes and the same pattern count in each
def test_multiplier_recovers_known_ar():            # synthetic r_t = −0.4 π_{t−1} + 0.3 x_{t−1} + noise -> −0.4 ± 0.02
def test_onset_cases():                             # Review Focus 5: inside, at-or-below, above
def test_s2_s3_on_bounds(): ...
def test_verdict_rules(): ...
```

- [ ] **Step 2: Run** `uv run pytest tests/test_swing.py -v`: FAIL.
- [ ] **Step 3: Implement.** QP is similar to a symmetric matrix; take left eigenvectors via `scipy.linalg.eig(qp, left=True)`, real parts, sort by μ.
- [ ] **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: price-swing measures: choice matrix, QP patterns, multiplier, onset"`

### Task 4: Returns and noise measures

**Files:**
- Modify: `src/econostockes/transport.py` (returns helpers)
- Create: `src/econostockes/granular.py`
- Test: `tests/test_transport.py` (append), `tests/test_granular.py`

**Interfaces:**
- Produces in `transport.py`:
  - `coin_return(agent_home, agent_class, revenue, wages_paid, n_nodes: int) -> np.ndarray` — per node Σ(revenue − wages)/Σ wages over capitalists living there (inputs summed over the window; nan where no wages).
  - `read_returns_verdict(rows: dict[str, dict]) -> dict` — rows keyed `"closed"`, `"default"`, `"shoppers"`, `"movers"`, each with per-seed `x` and the default's `return_pattern`; returns `{"number": 0|1|2|3, "name": str, "routes": str | None, "gap": "closes"|"stays"|None, "gaps_se": dict}` per spec 7 (routes "shoppers", "movers", "both", "only together").
- Produces in `granular.py`:
  - `herfindahl(shares_by_market: list[np.ndarray]) -> np.ndarray` (nan for an empty market).
  - `variance_split(log_s: np.ndarray, log_g: np.ndarray) -> dict` — `(T, K)` inputs, deviations from each market's mean, nan months skipped; returns `{"var_s", "var_g", "cov", "var_p", "g_share"}` with g_share = var_g / (var_s + var_g), pooled over markets.
  - `log_slope(sizes, values) -> float` — OLS slope of log value on log size.
  - `read_noise_verdict(g_shares: list[float], slope_sd_s, slope_sd_g, slope_hs, slope_hg) -> dict` — slopes as per-seed lists; carries rule g > 2/3 / < 1/3 at every size; "explains" by `gap_in_se(..., paired=True)` within 3; verdict "firms" / "spenders" / "both" / "neither" per spec 7.

- [ ] **Step 1: Failing tests** — hand cases: `coin_return` two markets with known sums; each returns verdict outcome 0–3 and each route label from hand-made per-seed lists; `herfindahl([[0.5,0.5],[1.0],[]])` == `[0.5, 1.0, nan]`; `variance_split` on synthetic log S, log G with known variances and a positive covariance (both raw shares > ½, g_share computed correctly); a month with no goods skipped (Review Focus 3); each noise verdict.
- [ ] **Step 2: Run** `uv run pytest tests/test_granular.py tests/test_transport.py -v`: new tests FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: coin returns, returns verdict, variance split and Herfindahl measures"`

### Task 5: Experiment script, swing and threshold (S, T, pilot)

**Files:**
- Create: `experiments/transport_c.py`
- Test: `tests/test_transport_c_experiment.py`

**Interfaces:**
- Consumes: Task 3's functions; `build_graph`; `Economy`, `EconomyConfig`.
- Produces: `EXPERIMENTS = ("pilot", "swing", "threshold", "returns", "noise")`; `run_transport_c(out_dir, *, quick=False, seed=0, workers=None, only=EXPERIMENTS) -> dict` writing `transport_c.json`, `transport_c_timing.json` and figures with prefix `16-`; CLI `uv run python experiments/transport_c.py [--quick] [--only ...] [--out results] [--seed 0] [--workers N]`; constant `ONSET_READOUT: str | None = None` ("no_price", "autocorr", "cv"), set by Task 7, and `threshold` refuses to run while it is None (pilot does not).

Values (spec 6.1, 6.2): swing graphs ring 16, ring 32, torus 36, random 10 × graph indices 0–2 (density 0.3), star 10, complete 10; s 0.25, 0.5, 0.75; 10 seeds; 240 months kept. Threshold graphs ring 16, random 10 (graph index 0), star 10, complete 10; s = 0.85 to 1.20 step 0.025 (15 values); 5 seeds; 120 months kept. Pilot: the threshold grid, seed index 99, one seed. Burn-in 60 everywhere. Rows store per-seed values: each class's μ and multiplier (patterns fixed per graph and s from the seeds' mean money and mean prices, spec 6.1; threshold patterns from the runs at 0.85), and the three readouts (a) share of months with goods but no spending, (b) lag-1 autocorrelation of the smallest-μ class's log-price coordinate, (c) price sd over mean. Quick mode: 20 agents a market, 2 seeds, 24 months, 6 burn-in.

- [ ] **Step 1: Failing tests** — quick pilot and swing run end to end in a temp dir; JSON has per-seed lists of equal length; same seed twice gives the same JSON; `workers=1` and `workers=2` give the same JSON; `threshold` with `ONSET_READOUT=None` raises.
- [ ] **Step 2: Run** `uv run pytest tests/test_transport_c_experiment.py -v`: FAIL.
- [ ] **Step 3: Implement**, following `experiments/transport.py`'s Task/_Run/_plan/ROWS layout; total money checked every month.
- [ ] **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: stage 4c script, swing, threshold and pilot"`

### Task 6: Experiment script, returns and noise (R, N) and verdicts

**Files:**
- Modify: `experiments/transport_c.py`
- Test: `tests/test_transport_c_experiment.py`

Values (spec 6.3, 6.4): returns on ring of 32; dial `1 + δ cos(2π i / L)` set before month 1 (after the 60-month burn-in); 300 months, steady window months 61–300; settings δ 0.2 × L {8, 16, 32} × s {0, 0.25, 0.5, 0.75} at mobility 0.05; δ 0.1 and 0.4 at L 16, s 0.5; δ 0.2, L 16, mobility 0 at s 0 and 0.5; 10 seeds. Stored per seed: pattern sizes (`transport.pattern_size`) over the window of money, money per resident, residents, employers, unemployed share, goods sold, log price, revenue, coin return (absolute), profit per capitalist; net edge flow by kind; `dial_accounts()` ratio units/expected and dropped; months with a market without goods; series by month of x, return pattern and net flow pattern by kind; the flow-follows-returns regression over months 1–60 (change in x on last month's return pattern and x). Noise: random 10 graph indices 0–2, agents 500, 1,000, 2,000, 4,000, 8,000, s 0.5, `record_spenders=True`, 240 months kept, 5 seeds; stored per seed: `variance_split` parts, sd(log S), sd(log G), mean √H_S, mean √H_G (H_G from `firm_sold` by owner's home). Verdicts: `result["verdicts"] = {"swing": ..., "returns": ..., "noise": ...}` from Tasks 3 and 4, each read only when its experiments ran.

- [ ] **Step 1: Failing tests** — quick returns and noise run; the closed-control row exists with mobility 0; stored lengths; determinism; verdict keys present when all experiments ran in quick mode (values may be any legal label).
- [ ] **Step 2: Run**: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the experiment tests, then the full suite alone: `uv run pytest -q`: all PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: stage 4c script, returns and noise, verdicts"`

### Task 7: Threshold pilot and the readout choice

- [ ] **Step 1:** `uv run python experiments/transport_c.py --only pilot --out results/pilot_4c --workers 8`.
- [ ] **Step 2:** Apply spec 6.2's rule in order: (a) at 1% if it crosses inside the grid on all four graphs, else (b) at −0.9, else (c) at twice its 0.85 value. Set `ONSET_READOUT` accordingly.
- [ ] **Step 3:** Add to spec section 6.2 a dated paragraph with the pilot's three readouts per graph (at each s or summarised as the s where each crosses) and the choice; commit spec and script together: `git commit -m "docs: stage 4c threshold readout chosen by the pilot"`.

### Task 8: Timing, full run, trace

**Files:** Create `experiments/trace_transport_c.py`; test `tests/test_trace_transport_c.py`.

- [ ] **Step 1:** Time a one-seed quick pass of every experiment; correct the cost estimate for the owner.
- [ ] **Step 2:** Full run alone, in the background: `uv run python experiments/transport_c.py --out results --workers 8`.
- [ ] **Step 3:** Trace script (as `experiments/trace_transport.py`): prints every number the report quotes from `results/transport_c.json`, recomputes means and sds from per-seed values and each verdict from its stored inputs, runs no model. Test: on a quick-mode JSON it runs and the recomputed verdicts equal the stored ones.
- [ ] **Step 4:** Commit `git commit -m "feat: stage 4c trace script"`.

### Task 9: Results document 16

**Files:** Create `docs/results/16-swing-returns-noise.md`; copy figures to `docs/results/figures/16-*`.

- [ ] **Step 1:** Write the report in the style of doc 15: header with command, commit, wall time; method; known answers S1–S3, R1–R5 each pass/fail; the three verdicts with their inputs; what it means for the audit and Gate B (offered, the owner decides wording); limits. Every number from the trace.
- [ ] **Step 2:** Check every number in the body against the trace output with a script; fix mismatches.
- [ ] **Step 3:** Commit `git commit -m "docs: results 16, price swing, returns and noise against size"`.

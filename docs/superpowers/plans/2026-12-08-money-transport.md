# Money Transport (Stage 4b) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure how money moves between markets in the base model by moving money that already exists (a pattern placed once, a pattern held in place, a steady pump), and decide whether one coefficient is enough or the flow depends on how long a difference has lasted.

**Architecture:** Two additions around the model and none to its rules: a square grid that wraps round (`graph.py`) and helpers that move people's money between markets (`shocks.py`). With neither used, every earlier result is bit-identical. Pure measures go in a new `transport.py` and are tested on hand-made series. One parallel experiment script runs four experiments and reads the verdict mechanically; one report states it, and a trace script recomputes the report's numbers from the stored file.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-08-money-transport-design.md`. Its sections 5 (known answers K1 to K9), 6 (measures), 7 (experiments) and 8 (verdict) are binding and are not restated in full here. Read them with this plan.

**Settled here.** The design left these to the builder:

- The grid kind is named `"torus"`.
- A held run and its fresh twin use the same seed key, so their first five years and their first placed month are identical. Fresh against held is therefore compared seed by seed (the paired difference). Different settings never share a key and are compared as independent means.
- K8 is checked in whole coins: in every market and month, money at the start plus coins received minus coins sent equals money at the end. The design's form (the parts of D add up to D) follows from it and is tested on made-up flows.
- K3 is checked by two numbers, defined in Task 2 (`share_check`).
- The layout of the JSON, the figures and the quick sizes are in Task 3.
- The report's numbers are recomputed by a committed trace script, `experiments/trace_transport.py`, as documents 12 to 14 have one. The design named none. The script runs no model and changes none.

Every test in this plan was run against a throwaway prototype outside the repository, and the asserted values are the ones that came out. If a value disagrees with your implementation, suspect the implementation first.

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. Run Python and pytest through `uv run`. `ruff check` passes (ruff is not a dependency of the project: run it as it is, as the README does).
- **Unused means unchanged.** No rule of the model changes. Not modified: `economy.py` and every `_economy_*.py`, `record.py` (no field is added), every other module in `src/` except the two named below, earlier experiments, earlier tests except additions to `tests/test_graph.py`, earlier results documents, `docs/foundation.md`, `docs/fluid-audit.md`. `graph.py` gains one kind. `shocks.py` gains three functions. `tests/test_snapshots.py` passes unmodified.
- Money is whole coins, `np.int64`, and total money is the same in every month of every run. Moving money draws no random number.
- All randomness comes from a `numpy.random.Generator` passed in.
- Base model throughout: `Economy(config, graph, rng)` with no policy, system, money, banking, capital or survival config. Defaults except `n_agents`, `price_sensitivity` and `reach`.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- No numpy warning escapes a measure or the experiment. An undefined value is `nan`, stored as `null`.
- Workers keep monthly series per market and per edge only, never data per agent.
- Tests marked `@pytest.mark.slow` may take up to 30 seconds each; all others under 1 second, with margin (mark anything above about 0.6 s).
- The test suite and the full experiment are each run alone on this machine (4 cores, and it runs hot): nothing else running, and never the two at once.
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer. Commit on the current branch and do not push.
- Spec values: pattern `c_i = cos(2π i / L)`; `λ = 2 − 2 cos(2π / L)`; size placed 0.3 (0.15 for the small one); 200 agents a market; 5 years discarded before anything is measured or moved; 25 placings, held months 1 to 24, 48 months followed from the last placing; steady means held months 13 to 24; decay ratio after 3 months; running means of six months; two means differ beyond three standard errors; a dip is an overshoot beyond four.
- Report rules: every measured number traces to `results/transport.json`; a number computed from stored values is labelled so, with the method; "a ± b" is the mean and the sample standard deviation (ddof 1) over seeds, and a standard error is named as one; explanations are labelled likely, consistent with, or tested; a known answer that fails is reported as a failure; no measure and no threshold is redefined after the runs; no recommendation to change the model.

## Review Focus

1. **A market-month without a price** (a market that sold nothing). Its log price is `nan` for that month and is left out of means over months; a regression leaves the row out. Nothing warns or divides by zero. Pinned in Task 2 (`test_pattern_size`, `test_lagged_coefficients_recover_a_known_law`).
2. **One seed, or seeds that all agree.** A standard error that cannot be formed is `nan`, a gap in standard errors is `nan`, and a verdict read from a `nan` gap is "undecided". Pinned in Task 2 (`test_gap_in_se`, `test_dip_and_rebound`, `test_verdict`).
3. **Flows that are not along an edge, or stay inside a market.** The measures take the whole `(K, K)` matrix, so the identity between a pattern's change and its flows holds for any flow. Pinned in Task 2 (`test_made_up_flows_satisfy_the_identity`, whose flows fill the whole matrix).
4. **A shift that is refused.** Every check runs before any coin moves, so a refused shift leaves the economy as it was. Pinned in Task 1 (`test_bad_shifts_raise_and_move_nothing`, `test_a_market_without_residents_cannot_be_given_coins`).
5. **A held run and its fresh twin.** They are built from two separately constructed generators with one key, never one generator used twice, and their first placed month is identical. Pinned in Task 3 (the quick-run test compares the two).

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/graph.py` (modify) | One new kind, `"torus"` |
| `src/econostockes/shocks.py` (modify) | Whole-coin targets of a pattern; moving money between markets |
| `src/econostockes/transport.py` (create) | Pure measures of section 6 and rule values of section 5 |
| `experiments/transport.py` (create) | Four experiments in parallel, the verdict, the figures |
| `tests/test_graph.py` (add), `tests/test_money_shift.py`, `tests/test_transport.py`, `tests/test_transport_experiment.py` (create) | Tests of the above |
| `docs/results/15-transport.md` (create), `README.md`, `docs/roadmap.md` (modify) | The report and its rows |
| `experiments/trace_transport.py` (create) | Every number the report quotes, recomputed from the JSON |

---

### Task 1: The wrapping grid and moving money

**Files:**
- Modify: `src/econostockes/graph.py`, `src/econostockes/shocks.py`
- Test: additions to `tests/test_graph.py`; create `tests/test_money_shift.py`

**Interfaces (produces):**
- `build_graph(n, "torus", rng)`: `n` must be a square of side 3 or more. Market `i` sits at row `i // side`, column `i % side`, and is joined to the markets one step away along its row and along its column, wrapping round. `KINDS` gains `"torus"` at the end. It draws nothing. Any other `n` raises `ValueError` naming `n_nodes`.
- `pattern_targets(total_money: int, pattern: np.ndarray, size: float) -> np.ndarray`, `int64` of shape `(K,)`: `total_money / K * (1 + size * pattern)` in whole coins. Take the floor, then give the coins left over one each to the markets with the largest fractions, ties to the lowest index, so the targets sum to `total_money`. Raises naming `total_money` (not a non-negative integer; a float is refused), `pattern` (not one-dimensional, not finite, or not summing to zero within `1e-9 * K`), or `size` (not finite, or a target below zero).
- `shift_money(economy: Economy, coins_by_node) -> None`: market k's residents gain `coins_by_node[k]` coins in all (lose, if negative). Only `economy.money` changes.
  - Raises `ValueError` naming `coins_by_node` when it is not `K` whole numbers (an integer dtype of shape `(K,)`), does not sum to zero, takes more from a market than its residents hold, or gives coins to a market without residents. Raises `ValueError` whose message says "bank" when `economy.money_config.bank_enabled`. Every check runs before any coin moves.
  - The split, in `int64` with no floats: for a market whose residents (in agent order) hold `m_i`, `M` in all, and that gains or loses `n` coins, each resident's part is `m_i * n // M`; the coins still to place go one each to the residents with the largest remainders `m_i * n % M`, ties to the lowest agent index. When `M` is 0 (gaining only): `n // residents` each and the rest to the lowest indices.
- `place_pattern(economy: Economy, pattern: np.ndarray, size: float) -> np.ndarray`: shifts money so that each market's residents hold `pattern_targets(all the money people hold, pattern, size)`; returns the targets.

- [ ] **Step 1: Write the failing tests**

```python
# additions to tests/test_graph.py
def test_torus():
    g = build_graph(36, "torus", RNG())
    assert len(g.edges) == 72 and all(len(set(n.tolist())) == 4 for n in g.neighbors)
    assert g.neighbors[0].tolist() == [1, 5, 6, 30] and g.neighbors[7].tolist() == [1, 6, 8, 13]
    assert all(i in g.neighbors[j] for i in range(36) for j in g.neighbors[i])
    assert is_connected(g)
    assert build_graph(9, "torus", RNG()).neighbors[0].tolist() == [1, 2, 3, 6]

@pytest.mark.parametrize("n_nodes", [1, 4, 12, 35])
def test_torus_needs_a_square_of_side_three_or_more(n_nodes):
    with pytest.raises(ValueError, match="n_nodes"):
        build_graph(n_nodes, "torus", RNG())
```

```python
# tests/test_money_shift.py
import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.shocks import pattern_targets, place_pattern, shift_money

WAVE = np.array([1.0, 0.0, -1.0, 0.0])

def economy(kind="ring", k=4, n=400, seed=0, money=None, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, kind, rng), rng,
                   money_config=money)

def by_hand(money, home):
    e = economy(kind="complete", k=2, n=len(money))
    e.money[:] = money; e.home[:] = home
    return e

def held(e):
    return np.bincount(e.home, weights=e.money, minlength=e.graph.n_nodes).astype(np.int64)

def history(recs, e):
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_targets_in_whole_coins():
    assert pattern_targets(4000, WAVE, 0.3).tolist() == [1300, 1000, 700, 1000]
    assert pattern_targets(1001, WAVE, 0.3).tolist() == [326, 250, 175, 250]
    assert pattern_targets(1003, np.array([1.0, -1.0, 1.0, -1.0]), 0.0).tolist() == [251, 251, 251, 250]
    cosine = np.cos(2 * np.pi * np.arange(16) / 8)
    t = pattern_targets(320_001, cosine, 0.3)
    assert t.dtype == np.int64 and t.sum() == 320_001
    assert np.abs(t - 320_001 / 16 * (1 + 0.3 * cosine)).max() < 1

@pytest.mark.parametrize("args,name", [
    ((-1, WAVE, 0.3), "total_money"),
    ((4000.0, WAVE, 0.3), "total_money"),
    ((4000, np.array([1.0, 0.0, 0.0, 0.0]), 0.3), "pattern"),
    ((4000, np.array([1.0, np.nan, -1.0, 0.0]), 0.3), "pattern"),
    ((4000, WAVE, 1.5), "size"),
    ((4000, WAVE, float("nan")), "size"),
])
def test_bad_targets_raise(args, name):
    with pytest.raises(ValueError, match=name):
        pattern_targets(*args)

def test_shift_takes_and_gives_in_proportion():
    e = by_hand([10, 0, 5, 3, 2, 0], [0, 1, 0, 1, 0, 1])
    shift_money(e, np.array([-6, 6]))
    # market 0 holds 10, 5, 2: six seventeenths of each is 3.53, 1.76, 0.71, so 3, 2, 1
    assert e.money.tolist() == [7, 0, 3, 9, 1, 0]

def test_a_market_holding_nothing_shares_equally():
    e = by_hand([7, 0, 0, 0], [0, 1, 1, 1])
    shift_money(e, np.array([-7, 7]))
    assert e.money.tolist() == [0, 3, 2, 2]

def test_ties_go_to_the_lowest_index():
    e = by_hand([5, 5, 5, 0], [0, 0, 0, 1])
    shift_money(e, np.array([-2, 2]))
    assert e.money.tolist() == [4, 4, 5, 2]

def test_a_running_economy_keeps_its_total_and_draws_nothing():
    e = economy(seed=3)
    run(e, 6)
    before, state = held(e), e.rng.bit_generator.state
    shift_money(e, np.array([-500, 200, 300, 0]))
    assert (held(e) - before).tolist() == [-500, 200, 300, 0]
    assert e.total_money() == 40_000 and (e.money >= 0).all()
    assert e.rng.bit_generator.state == state

def test_zero_shifts_change_nothing():
    a, b = economy(seed=5), economy(seed=5)
    ra = run(a, 12)
    rb = []
    for _ in range(12):
        shift_money(b, np.zeros(4, dtype=np.int64))
        rb.append(b.step_month())
    assert history(ra, a) == history(rb, b)

def test_placing_sets_every_market_and_placing_again_moves_nothing():
    e = economy(seed=1)
    run(e, 6)
    targets = place_pattern(e, WAVE, 0.3)
    assert targets.tolist() == [13_000, 10_000, 7_000, 10_000] and held(e).tolist() == targets.tolist()
    money = e.money.copy()
    place_pattern(e, WAVE, 0.3)
    assert e.money.tolist() == money.tolist()

def test_money_is_conserved_under_a_hold():
    e = economy(k=8, n=800, seed=2)
    wave = np.cos(2 * np.pi * np.arange(8) / 4)
    for _ in range(12):
        place_pattern(e, wave, 0.3)
        assert e.step_month().total_money == 80_000
    assert (e.money >= 0).all()

@pytest.mark.parametrize("coins", [
    np.array([-5, 5, 1, 0]),                 # does not sum to zero
    np.array([-5, 5, 0]),                    # one number per market
    np.array([-5.0, 5.0, 0.0, 0.0]),         # whole coins
    np.array([-10_001, 10_001, 0, 0]),       # more than market 0 holds
])
def test_bad_shifts_raise_and_move_nothing(coins):
    e = economy()
    with pytest.raises(ValueError, match="coins_by_node"):
        shift_money(e, coins)
    assert e.money.tolist() == [100] * 400

def test_a_market_without_residents_cannot_be_given_coins():
    e = by_hand([10, 5, 5, 0], [0, 0, 0, 0])
    with pytest.raises(ValueError, match="coins_by_node"):
        shift_money(e, np.array([-5, 5]))
    assert e.money.tolist() == [10, 5, 5, 0]

def test_bank_books_refuse():
    e = economy(money=MoneyConfig(bank_enabled=True))
    with pytest.raises(ValueError, match="bank"):
        shift_money(e, np.array([-5, 5, 0, 0]))
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_graph.py tests/test_money_shift.py -q`
Expected: FAIL (`ImportError` for `pattern_targets`; `ValueError: kind must be one of` for `"torus"`).

- [ ] **Step 3: Implement the torus kind, `pattern_targets`, `shift_money` and `place_pattern`**

Update the docstrings of `build_graph` and of the `shocks` module to name the additions.

- [ ] **Step 4: Run the new tests, the lint and the whole suite**

Run: `uv run pytest tests/test_graph.py tests/test_money_shift.py -q --durations=5` then `ruff check`
Expected: PASS, nothing above 0.6 s.
Run, alone and in the background (it is long): `uv run pytest -q`
Expected: all PASS, `tests/test_snapshots.py` unmodified.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/graph.py src/econostockes/shocks.py tests/test_graph.py tests/test_money_shift.py
git commit -m "feat: a grid that wraps round, and moving money between markets"
```

---

### Task 2: Transport measures

**Files:**
- Create: `src/econostockes/transport.py`
- Test: `tests/test_transport.py`

**Interfaces (produces).** All pure. `K` markets, `E` edges (`graph.edges`, shape `(E, 2)`), a pattern is `(K,)`, a flow is `(K, K)` coins from the row market to the column market, months are counted from 1. Where a leading `...` is shown the function also takes stacked arrays.

- `spent_share(n_agents: int) -> float`: K1, `1 - (1 - 1/(2N))**N`.
- `cosine_pattern(positions, length: int) -> np.ndarray`: `cos(2π positions / length)`. On a ring the positions are the market indices; on the torus the column, `i % side`.
- `shrink_factor(length: int) -> float`: λ.
- `pattern_size(values, pattern)`: the least-squares coefficient of `values` `(..., K)` on the pattern, each with its mean over markets taken off. `nan` in, `nan` out.
- `diffusion_from_sizes(start: float, end: float, shrink: float) -> float`: `(start - end) / (start * shrink)`; `nan` when `start` is 0.
- `diffusion_from_flow(flow, pattern, mean_money: float, size: float, shrink: float)`: the part of D a flow `(..., K, K)` carried, `Σ c_i (sent_i − received_i) / (mean_money × size × shrink × Σ c_i²)`, with the pattern's mean taken off and each market's coins sent and received summed over the whole matrix; `nan` when `size` is 0.
- `decay_coefficient(ratio: float, months: int, shrink: float) -> float`: the D of a plain diffusion that leaves `ratio` of a pattern after `months` months, `(1 - ratio ** (1 / months)) / shrink`; `nan` unless `ratio > 0`.
- `first_and_steady(by_month, steady_from: int) -> tuple[float, float]`: the value in month 1, and the mean from month `steady_from` to the last.
- `build_up_month(by_month, steady: float) -> int | None`: the first month in which `by_month` reaches half of `steady`, same sign; `None` if never, or if `steady` is 0 or `nan`.
- `jobs_between(agent_home, agent_class, agent_firm, n_nodes: int) -> np.ndarray`, `int64` `(K, K)`: `[i, j]` is the number of workers (class `WORKERS`) living at `j` whose firm's head lives at `i`.
- `edge_gap(values, edges)`: `values` `(..., K)` at each edge's first market minus at its second, `(..., E)`.
- `edge_net(flow, edges)`: net flow `(..., K, K)` from each edge's first market to its second, `(..., E)`.
- `imbalance_size(jobs, pattern, edges, size: float)`: the job imbalance per unit of money difference, `Σ (c_i − c_j) n_ij / (size × Σ (c_i − c_j)²)` over edges, with `n_ij = jobs[i, j] − jobs[j, i]`.
- `rule_spending(money, weights, neighbors, spent: float) -> np.ndarray` `(K, K)`: K9, the spending the shopping rule expects. `[i, j] = spent * money[i] * weights[j] / Z_i` for `j` a neighbour of `i`, with `Z_i` the sum of `weights` over `i` and its neighbours; 0 elsewhere, the diagonal included.
- `share_check(flows, shares) -> tuple[float, float]`: K3 over a run. `flows` `(T, K, K)` is the spending between markets, `shares` `(T, K, K)` the rule's share of what leaves `i` that goes to `j` (0 where `j` is no neighbour). With `out[t, i]` what left `i` in month `t`:
  - `gap`: the largest difference, over pairs, between `Σ_t flows / Σ_t out` and `Σ_t out × shares / Σ_t out`.
  - `slope`: how the month's share answers the rule's. With `even = 1 / (number of i's neighbours)`: `Σ out (flows/out − even)(shares − even) / Σ out (shares − even)²` over months and neighbouring pairs. 1 if shoppers follow the weights, 0 if they ignore them, `nan` when the rule's shares never leave `even`.
- `dip_and_rebound(paths, window: int = 6) -> tuple[dict | None, dict | None]`: `paths` is `(n_seeds, T)`. For each run of `window` months take every seed's mean over it; the mean of those over seeds, and their standard error (sample sd over √n). The dip is the window with the lowest mean, if below zero. The rebound is the window with the highest mean among those starting after the dip's last month, if above zero. Each is `None` or `{"start", "mean", "se", "in_se"}`, with `start` the window's first month and `in_se = mean / se` (`nan` when `se` is not positive, or with one seed). Both are `None` when there are fewer months than the window.
- `arc_profile(values, fed: int) -> np.ndarray`, length `K/2 + 1`: on a ring whose markets are numbered round it, the mean over the two ways round of `values` at 0, 1, … `K/2` steps from market `fed`. An odd `K`, or `K < 4`, raises naming `values`.
- `fall_per_edge(profile) -> tuple[float, float]`: the fall per step and the R² of the straight line through the profile without its two ends; `nan` with fewer than two points left.
- `arc_flow(flow, fed: int)`: the mean over a ring's `K` edges of the net flow `(..., K, K)` in the direction away from `fed`, towards the market opposite. An odd `K`, or `K < 4`, raises naming `flow`.
- `pump_coefficient(edge_flow: float, mean_money: float, fall: float) -> float`: `edge_flow / (mean_money * fall)`; `nan` when `fall` is 0.
- `lagged_coefficients(flow, pushes) -> np.ndarray`: least-squares slopes, with an intercept, of a month's `flow` `(T, E)` on each of `pushes` (a sequence of `(T, E)` arrays) a month earlier, pooled over months and edges. Rows holding a `nan` are left out. All `nan` when there are too few rows or a push never varies.
- `gap_in_se(a, b, *, paired: bool) -> float`: mean of `a` minus mean of `b`, in standard errors of that gap. Paired: the standard error of the differences, same seeds in the same order (a different length raises `ValueError` whose message says "pair"). Otherwise that of two independent means, `sqrt(var_a / n_a + var_b / n_b)`, sample variances. `nan` with fewer than two values on a side, or no spread.
- `verdict(flow_gap: float, state_gap: float, overshoot: bool) -> int`: section 8. `flow_gap` is D_steady minus D_first in standard errors, `state_gap` the decay ratio after a hold minus the fresh one in standard errors. A sign is a gap of more than 3 either way. 3 with both signs and an overshoot; 2 with both signs pointing the same way, which is two gaps of opposite sign (a larger steady flow with a faster decay after a hold, or the reverse), and no overshoot; 1 with neither sign and no overshoot; 4 otherwise, and whenever a gap is `nan`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_transport.py
import numpy as np
import pytest
from econostockes import transport as tr
from econostockes.graph import build_graph
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS

RING = build_graph(16, "ring", np.random.default_rng(0))
WAVE = tr.cosine_pattern(np.arange(16), 8)
LAM = tr.shrink_factor(8)
MEAN = 20_000.0
RING4 = build_graph(4, "ring", np.random.default_rng(0))
WAVE4 = tr.cosine_pattern(np.arange(4), 4)

def seep(money, d):
    """One month of a made-up diffusion: every market sends `d` of its money to each neighbour."""
    flow = np.zeros((16, 16))
    for i, near in enumerate(RING.neighbors):
        flow[i, near] = d * money[i]
    return flow, money - flow.sum(axis=1) + flow.sum(axis=0)

def test_spent_share():
    assert tr.spent_share(1) == 0.5
    assert tr.spent_share(3200) == pytest.approx(0.39350, abs=1e-5)
    assert tr.spent_share(3200) / 3 == pytest.approx(0.131, abs=5e-4)      # K5 on a ring
    assert tr.spent_share(7200) / 5 == pytest.approx(0.079, abs=5e-4)      # K5 on the grid

def test_pattern_and_shrink_factor():
    assert tr.cosine_pattern(np.arange(4), 4) == pytest.approx([1, 0, -1, 0], abs=1e-12)
    assert tr.shrink_factor(4) == pytest.approx(2.0) and LAM == pytest.approx(2 - 2 ** 0.5)
    grid = tr.cosine_pattern(np.arange(36) % 6, 6)          # along one axis of the 6 x 6 grid
    assert grid[:6] == pytest.approx(grid[30:]) and abs(grid.sum()) < 1e-12

def test_pattern_size():
    x = 0.3 * WAVE + 0.1 * tr.cosine_pattern(np.arange(16), 4) + 5.0
    assert tr.pattern_size(x, WAVE) == pytest.approx(0.3)
    assert tr.pattern_size(np.stack([x, 2 * x]), WAVE) == pytest.approx([0.3, 0.6])
    x[3] = np.nan
    assert np.isnan(tr.pattern_size(x, WAVE))

def test_a_made_up_diffusion_gives_back_its_coefficient():
    money = MEAN * (1 + 0.3 * WAVE)
    flow, after = seep(money, 0.2)
    end = tr.pattern_size(after / MEAN - 1, WAVE)
    assert tr.diffusion_from_sizes(0.3, end, LAM) == pytest.approx(0.2)                 # from a hold
    assert tr.diffusion_from_flow(flow, WAVE, MEAN, 0.3, LAM) == pytest.approx(0.2)     # from its flows
    assert tr.edge_net(flow, RING.edges) == pytest.approx(0.2 * MEAN * 0.3 * tr.edge_gap(WAVE, RING.edges))
    for _ in range(2):
        _, after = seep(after, 0.2)
    ratio = tr.pattern_size(after / MEAN - 1, WAVE) / 0.3
    assert ratio == pytest.approx((1 - 0.2 * LAM) ** 3)
    assert tr.decay_coefficient(ratio, 3, LAM) == pytest.approx(0.2)                    # from a decay
    assert np.isnan(tr.decay_coefficient(-0.1, 3, LAM)) and np.isnan(tr.diffusion_from_sizes(0.0, 0.1, LAM))

def test_made_up_flows_satisfy_the_identity():
    # K8: the change in a pattern's size is what the month's flows carried along it
    rng = np.random.default_rng(0)
    money = np.rint(MEAN * (1 + 0.3 * WAVE))
    kinds = rng.integers(0, 500, (3, 16, 16)).astype(float)
    after = money - kinds.sum(axis=(0, 2)) + kinds.sum(axis=(0, 1))
    start, end = (tr.pattern_size(m / MEAN - 1, WAVE) for m in (money, after))
    parts = [tr.diffusion_from_flow(f, WAVE, MEAN, start, LAM) for f in kinds]
    assert sum(parts) == pytest.approx(tr.diffusion_from_sizes(start, end, LAM), abs=1e-12)

def test_a_slow_second_stock_gives_back_first_steady_and_build_up():
    money = MEAN * (1 + 0.3 * WAVE)
    spending = [tr.diffusion_from_flow(seep(money, 0.13)[0], WAVE, MEAN, 0.3, LAM)] * 24
    wages = [tr.diffusion_from_flow(seep(money, 0.2 * (1 - 0.6 ** t))[0], WAVE, MEAN, 0.3, LAM)
             for t in range(1, 25)]                       # the wage flow builds month by month
    first, steady = tr.first_and_steady(np.add(spending, wages), 13)
    assert first == pytest.approx(0.13 + 0.08)
    assert steady == pytest.approx(0.33 - 0.2 * np.mean(0.6 ** np.arange(13, 25)))
    assert tr.build_up_month(wages, tr.first_and_steady(wages, 13)[1]) == 2
    assert tr.build_up_month(spending, 0.13) == 1
    assert tr.build_up_month([-0.1, -0.6], -1.0) == 2
    assert tr.build_up_month([0.0, 0.01], 1.0) is None
    assert tr.build_up_month([1.0], 0.0) is None and tr.build_up_month([1.0], np.nan) is None

def test_jobs_between_and_their_imbalance():
    c, w, u = CAPITALISTS, WORKERS, UNEMPLOYED
    home = np.array([0, 0, 1, 1, 2, 2])
    cls = np.array([c, w, w, w, u, c])
    firm = np.array([0, 0, 0, 5, -1, 5])                 # agents 1 and 2 work for 0, agent 3 for 5
    assert tr.jobs_between(home, cls, firm, 3).tolist() == [[1, 1, 0], [0, 0, 0], [0, 1, 0]]
    jobs = np.zeros((4, 4), dtype=np.int64)
    jobs[0, 1] = jobs[0, 3] = jobs[1, 2] = jobs[3, 2] = 5    # heads on the richer side of each edge
    jobs[1, 0] = jobs[3, 0] = jobs[2, 1] = jobs[2, 3] = 2
    # 3 net jobs on each of 4 edges, each across a money difference of 0.3
    assert tr.imbalance_size(jobs, WAVE4, RING4.edges, 0.3) == pytest.approx(10.0)

def test_rule_spending():
    money = np.array([1300.0, 1000.0, 700.0, 1000.0])
    flat = tr.rule_spending(money, np.ones(4), RING4.neighbors, 0.3)
    assert flat[0] == pytest.approx([0, 130, 0, 130]) and flat[2, 1] == pytest.approx(70)
    # K5: with shoppers blind to price the rule is a diffusion of the spent share over d + 1
    assert tr.diffusion_from_flow(flat, WAVE4, 1000.0, 0.3, tr.shrink_factor(4)) == pytest.approx(0.1)
    priced = tr.rule_spending(money, np.array([1.0, 2.0, 1.0, 2.0]), RING4.neighbors, 0.3)
    assert priced[0, 1] == pytest.approx(0.3 * 1300 * 2 / 5)
    assert priced[1, 0] == pytest.approx(0.3 * 1000 * 1 / 4)

def test_share_check():
    # K3: of the spending that leaves a market, the share each neighbour gets
    rng = np.random.default_rng(1)
    tri = build_graph(3, "complete", rng)
    out = rng.uniform(500, 1500, (40, 3))
    shares = np.stack([tr.rule_spending(np.ones(3), w, tri.neighbors, 1.0)
                       for w in rng.uniform(0.5, 2.0, (40, 3))])
    shares /= shares.sum(axis=2, keepdims=True)
    gap, slope = tr.share_check(out[:, :, None] * shares, shares)
    assert gap == pytest.approx(0.0, abs=1e-12) and slope == pytest.approx(1.0)
    evenly = out[:, :, None] * (shares > 0) / 2          # shoppers who ignore the weights
    gap, slope = tr.share_check(evenly, shares)
    assert gap > 0.001 and slope == pytest.approx(0.0, abs=1e-12)
    gap, slope = tr.share_check(evenly, (shares > 0) / 2)
    assert gap == pytest.approx(0.0, abs=1e-12) and np.isnan(slope)

def test_dip_and_rebound():
    curve = np.array([0.6, 0.3, 0.0, -0.2, -0.3, -0.2, 0.0, 0.1, 0.2, 0.1, 0.0, 0.0])
    paths = curve + np.array([[-0.03], [0.0], [0.03]])       # three seeds, the same curve shifted
    dip, rebound = tr.dip_and_rebound(paths, window=3)
    se = 0.03 / 3 ** 0.5
    assert dip["start"] == 4 and dip["mean"] == pytest.approx(-0.7 / 3)
    assert dip["se"] == pytest.approx(se) and dip["in_se"] == pytest.approx(-0.7 / 3 / se)
    assert rebound["start"] == 8 and rebound["mean"] == pytest.approx(0.4 / 3)
    assert rebound["in_se"] == pytest.approx(0.4 / 3 / se)
    assert tr.dip_and_rebound(np.abs(paths), window=3) == (None, None)
    dip, rebound = tr.dip_and_rebound(paths[:, :7], window=3)    # nothing left after the dip
    assert dip["start"] == 4 and rebound is None
    dip, _ = tr.dip_and_rebound(paths[:1], window=3)             # one seed has no spread
    assert dip["start"] == 4 and np.isnan(dip["se"]) and np.isnan(dip["in_se"])
    assert tr.dip_and_rebound(paths[:, :2], window=3) == (None, None)

def test_a_straight_profile_gives_back_its_slope():
    steps = np.abs(np.arange(16) - 8)                       # steps round the ring from market 8
    x = 0.2 - 0.05 * steps
    x[8] += 0.3; x[0] -= 0.3                                # the fed and the drained market stand off the line
    profile = tr.arc_profile(x, 8)
    assert profile[0] == pytest.approx(0.5) and profile[1:8] == pytest.approx(0.2 - 0.05 * np.arange(1, 8))
    fall, r2 = tr.fall_per_edge(profile)
    assert fall == pytest.approx(0.05) and r2 == pytest.approx(1.0)
    assert tr.pump_coefficient(400, 20_000, fall) == pytest.approx(0.4)
    assert np.isnan(tr.pump_coefficient(400, 20_000, 0.0))
    flow = np.zeros((16, 16))
    for i in range(1, 9):                                   # 700 coins a month towards market 0, 300 back
        flow[i, i - 1], flow[i - 1, i] = 700, 300
        flow[16 - i, (17 - i) % 16], flow[(17 - i) % 16, 16 - i] = 700, 300
    assert tr.arc_flow(flow, 8) == pytest.approx(400)
    assert tr.arc_flow(np.stack([flow, 2 * flow]), 8) == pytest.approx([400, 800])
    for bad in (np.zeros(5), np.zeros(2)):
        with pytest.raises(ValueError, match="values"):
            tr.arc_profile(bad, 0)

def test_lagged_coefficients_recover_a_known_law():
    rng = np.random.default_rng(2)
    x = tr.edge_gap(rng.normal(0, 0.1, (200, 16)), RING.edges)
    p = tr.edge_gap(rng.normal(0, 0.2, (200, 16)), RING.edges)
    flow = np.zeros_like(x)
    flow[1:] = 0.2 * x[:-1] + 0.05 * p[:-1] + 0.001         # this month's flow, last month's differences
    assert tr.lagged_coefficients(flow, [x, p]) == pytest.approx([0.2, 0.05])
    assert tr.lagged_coefficients(flow, [x]) == pytest.approx([0.2], abs=0.02)
    flow[5, 3] = np.nan
    assert tr.lagged_coefficients(flow, [x, p]) == pytest.approx([0.2, 0.05])
    assert np.isnan(tr.lagged_coefficients(flow, [0 * x, p])).all()      # a push that never varies
    assert np.isnan(tr.lagged_coefficients(flow[:1], [x[:1]])).all()     # no month to pair

def test_gap_in_se():
    assert tr.gap_in_se([1.0, 2.0, 4.0], [0.5, 1.0, 2.0], paired=True) == pytest.approx(7 ** 0.5)
    assert tr.gap_in_se([1.0, 3.0], [0.0, 0.0, 0.0], paired=False) == pytest.approx(2.0)
    assert np.isnan(tr.gap_in_se([0.0, 0.0], [0.0, 0.0], paired=True))      # no spread at all
    assert np.isnan(tr.gap_in_se([1.0], [0.0], paired=True))
    assert np.isnan(tr.gap_in_se([1.0], [0.0, 1.0], paired=False))
    with pytest.raises(ValueError, match="pair"):
        tr.gap_in_se([1.0, 2.0], [1.0, 2.0, 3.0], paired=True)

@pytest.mark.parametrize("flow_gap,state_gap,overshoot,expected", [
    (0.5, -1.0, False, 1),        # neither sign
    (5.0, -4.0, False, 2),        # a larger steady flow and a faster decay after a hold
    (-5.0, 4.0, False, 2),        # the reverse
    (5.0, -4.0, True, 3),
    (5.0, 4.0, True, 3),
    (5.0, 4.0, False, 4),         # both signs, pointing apart
    (5.0, -1.0, False, 4),        # one sign without the other
    (0.5, -4.0, False, 4),
    (0.5, -1.0, True, 4),         # an overshoot without both signs
    (float("nan"), -4.0, False, 4),
    (3.0, -3.0, False, 1),        # three standard errors exactly is not "more than three"
])
def test_verdict(flow_gap, state_gap, overshoot, expected):
    assert tr.verdict(flow_gap, state_gap, overshoot) == expected
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_transport.py -q`
Expected: FAIL with `ImportError` (no module `transport`).

- [ ] **Step 3: Implement `transport.py`**

Follow `response.py` for the style of a measures module (a module docstring saying the functions are pure, explicit `nan` handling).

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_transport.py -q -W error` then `ruff check`
Expected: all PASS with warnings turned into errors.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/transport.py tests/test_transport.py
git commit -m "feat: measures of how money moves between markets"
```

---

### Task 3: The experiments

**Files:**
- Create: `experiments/transport.py`
- Test: `tests/test_transport_experiment.py`

**Interfaces:**
- Consumes: Task 1 (`build_graph(..., "torus", ...)`, `place_pattern`, `shift_money`), Task 2 (every function of `transport`), `Economy`, `EconomyConfig`, the record constants.
- Produces: `run_transport(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0, workers: int | None = None, only=EXPERIMENTS) -> dict`, also `uv run python experiments/transport.py [--quick] [--only NAME ...] [--out results] [--seed 0] [--workers N]`. It writes `transport.json`, `transport_timing.json` and the figures, and returns what it wrote to `transport.json`. `EXPERIMENTS = ("ordinary", "patterns", "pump", "reach")`. `read_verdict(patterns: dict, pump: dict) -> dict`, from the two experiments' rows.

Follow `experiments/regimes.py` for the parallel pattern (read it; do not modify or import from it): a frozen `Task` per run carrying its own seed key, the longest runs first, `ProcessPoolExecutor.map`, results that do not depend on the number of workers, `nan` written as `null`, wall-clock timings in the separate timing file, `{"mean", "sd", "values"}` for a quantity over seeds.

**Sizes and settings** (spec section 7):

```python
AGENTS_PER_MARKET, QUICK_AGENTS_PER_MARKET = 200, 20
BURN_IN_MONTHS, QUICK_BURN_IN_MONTHS = 60, 6          # discarded before anything is measured or moved
HELD_MONTHS, STEADY_FROM, AFTER_MONTHS = 24, 13, 48
QUICK_HELD_MONTHS, QUICK_STEADY_FROM, QUICK_AFTER_MONTHS = 8, 5, 8
DECAY_MONTH, WINDOW, SIZE, SMALL_SIZE = 3, 6, 0.3, 0.15
QUICK_SEEDS, QUICK_MONTHS, QUICK_PUMP_DISCARD = 2, 24, 18   # an ordinary or pump run in quick mode

# (graph, markets, price sensitivity); 5 seeds; 30 years, the first 5 discarded
ORDINARY = [("ring", 16, 0.0), ("ring", 16, 0.25), ("ring", 16, 0.5), ("ring", 16, 0.75),
            ("ring", 32, 0.0), ("ring", 32, 0.5), ("torus", 36, 0.0), ("torus", 36, 0.5)]
# (graph, markets, length, price sensitivity, size, seeds, fresh twin too); reach 0.5
PATTERNS = [("ring", 32, 4, 0.0, SIZE, 20, True), ("ring", 32, 4, 0.5, SIZE, 10, True),
            ("ring", 32, 8, 0.0, SIZE, 20, True), ("ring", 32, 8, 0.5, SIZE, 20, True),
            ("ring", 32, 16, 0.0, SIZE, 10, True), ("ring", 32, 16, 0.5, SIZE, 10, True),
            ("ring", 32, 8, 0.0, SMALL_SIZE, 10, False), ("ring", 32, 8, 0.5, SMALL_SIZE, 10, False),
            ("torus", 36, 6, 0.0, SIZE, 10, True), ("torus", 36, 6, 0.5, SIZE, 10, True)]
# (markets, coins a month, price sensitivity, years, years discarded); ring; 5 seeds
PUMP = [(16, 400, 0.0, 30, 10), (16, 400, 0.5, 30, 10), (16, 800, 0.0, 30, 10),
        (16, 800, 0.5, 30, 10), (16, 1200, 0.0, 30, 10), (16, 1200, 0.5, 30, 10),
        (32, 400, 0.0, 40, 20), (32, 400, 0.5, 40, 20)]
# (length, price sensitivity, reach); ring of 32, size 0.3, 10 seeds, fresh and held
REACH = [(4, 0.0, 0.0), (8, 0.0, 0.0), (8, 0.5, 0.0), (8, 0.0, 1.0)]
```

That is 40 + 240 + 40 + 80 = 400 runs. In quick mode: 20 agents a market, 2 seeds, the quick months above, and a pump's coins divided by 10.

**Every run.** The graph is `build_graph(K, graph, default_rng([seed, 0, seed_index]))`. The economy is `Economy(EconomyConfig(n_agents=K * agents_per_market, price_sensitivity=s, reach=r), graph, default_rng([seed, EXPERIMENTS.index(experiment) + 1, setting_index, seed_index]))`. The fresh and the held run of one setting and seed use that same key in two separately built generators. `m̄ = economy.total_money() / K`. Each month, in this order:

1. intervene, if the month calls for it;
2. read each market's money (its residents' `money` summed by `home`) and the weights shoppers are about to use, `economy.last_price ** -s` (ones when `s` is 0);
3. `step_month()`;
4. raise if `record.total_money` changed; keep the largest absolute value, over markets, of start + received − sent − `record.node_money` over the three kinds of flow together (`unexplained_coins`, K8);
5. measure, unless the month is a discarded one. Months are counted from 1 after the burn-in.

**A pattern run** (`patterns` and `reach`). The pattern is `cosine_pattern(positions, L)`, the positions being the market index on a ring and the column `i % side` on the torus. A placing is `place_pattern(economy, pattern, size)`. With `H` held months and `A` months followed (24 and 48; 8 and 8 in quick mode): a fresh run is placed before month 1 and runs `A` months; a held run is placed before each of months 1 to `H + 1` and runs `H + A` months.

- In a month that starts with a placing, with `a = pattern_size(start / m̄ − 1, pattern)` the size actually placed and `λ = shrink_factor(L)`: D is `diffusion_from_sizes(a, the size at the month's end, λ)`; its parts are `diffusion_from_flow(record.flows[kind], pattern, m̄, a, λ)` for spending, wages and movers (`MIGRATION`); the rule's spending part (K9) is the same of `rule_spending(start, weights, graph.neighbors, spent_share(N))`; the job imbalance is `imbalance_size(jobs_between(...), pattern, graph.edges, a)` at the month's end.
- From the last placing on (months 1 to `A` of a fresh run, `H + 1` to `H + A` of a held one): the size at each month's end over the last `a`.
- Stocks, in the held months of a held run, per market: employers (`CAPITALISTS`) over their mean across markets; residents over theirs; the unemployed share of residents; the share of the market's money held by employers; `log(record.price)`. Each stock's number for the run is the size along the pattern of its mean over the steady held months. A market without residents, money or a price gives `nan` for that month, which the mean over months leaves out.
- K4: over the measured months, the coins of `flows[WAGES]` (the record leaves out wages paid inside a market) and the jobs between different markets at month ends.

**A pump run.** A ring. From month 1 on, before each month, `shift_money` takes `coins` from market 0 and gives them to market `K // 2`, the fed one. Over the kept months (after the discarded ones, which include the burn-in): the means of `x = node_money / m̄ − 1`, of each kind of flow, and of `jobs_between`. From those: `arc_profile(x, K // 2)`, `fall_per_edge`, `arc_flow` of each kind and of the three together, `pump_coefficient(coins / 2, m̄, fall)` in all and `pump_coefficient(that kind's edge flow, m̄, fall)` by kind, the net jobs per edge `arc_flow(mean jobs, K // 2)`, and the mean wage of a job between markets (coins of wages between markets over jobs between markets).

**An ordinary run.** Over the kept months: the month's `record.revenue / record.total_money`, averaged (K1); the sum of `flows[SPENDING]` over the sum of `revenue` (K2); `share_check` of the spending flows against the month's shares, which are `rule_spending(ones, weights, graph.neighbors, 1.0)` with each row divided by its sum (K3); `x` and `log(economy.last_price)` at each month's end. With `lagged_coefficients` on `edge_net(flow, edges) / m̄`: spending on `edge_gap(x)`; spending on `edge_gap(x)` and `edge_gap(log price)` together; wages on `edge_gap(x)`; the three kinds together on `edge_gap(x)`. The jobs between markets each way per edge (jobs between markets over `2E`, averaged over months) and their mean wage.

**What is stored.** `S` is `{"mean", "sd", "values"}` over seeds. `M` is `{"mean": [...], "sd": [...]}`, one entry a month (or a step), over seeds.

```
{"ordinary": {"settings": {...}, "rows": [8 x ORDINARY ROW]},
 "patterns": {"settings": {...}, "rows": [10 x PATTERN ROW]},
 "pump":     {"settings": {...}, "rows": [8 x PUMP ROW]},
 "reach":    {"settings": {...}, "rows": [4 x PATTERN ROW]},
 "verdict":  {...}}                       # only when patterns and pump were both run

ORDINARY ROW  graph, n_markets, price_sensitivity, n_seeds, months (kept),
              known {spent_share, leaving_share (d/(d+1); null unless s is 0),
                     share_slope (1.0; null when s is 0)},
              spent_share S, leaving_share S, share_gap S, share_slope S,
              spending_on_money S, spending_on_money_and_price {money S, price S},
              wages_on_money S, all_on_money S, cross_jobs_each_way S, cross_wage S,
              unexplained_coins (largest over the runs)

PATTERN ROW   graph, n_markets, length, price_sensitivity, reach, size, n_seeds,
              known {d_no_memory: spent_share(N) / (d + 1)},
              held {d {all, spending, wages, movers: {by_month M, first S, steady S}},
                    steady_minus_first {all, wages: S of steady - first, plus in_se (paired)},
                    rule_spending {by_month M, first S, steady S},
                    jobs {by_month M, first S, steady S},
                    build_up_month {wages, jobs},
                    coins_per_net_job S,      # per seed: steady wage part x m̄ / steady jobs
                    stocks {employers, residents, unemployed_share, employer_money_share,
                            log_price: S},
                    after {by_month M, decay_ratio S, decay_d S, dip, rebound}},
              fresh null, or {d_first {all, spending, wages, movers: S},
                              after {the same five}},
              decay_held_minus_fresh null, or S of held - fresh plus in_se (paired),
              unexplained_coins, cross_market_wages, cross_market_jobs (sums over the runs)

PUMP ROW      n_markets, coins, price_sensitivity, n_seeds, months, discarded_months,
              known {edge_flow: coins / 2},
              profile M (K/2 + 1 steps from the fed market), fall_per_edge S, r2 S,
              edge_flow {all, spending, wages, movers: S}, d_pump {the same four: S},
              net_jobs_per_edge S, cross_wage S, unexplained_coins
```

`by_month` under `held` covers the held months only; first and steady come from `first_and_steady(a seed's held months, steady_from)`. A build-up month is `build_up_month` of the seed-mean `by_month` against the mean of the seeds' steady values. `after.by_month` covers the months followed from the last placing; `decay_ratio` is its month 3, and `decay_d` is `decay_coefficient(a seed's decay ratio, 3, λ)`, the D a plain diffusion would need for that decay; the dip and rebound are `dip_and_rebound(the seeds' paths, 6)`. Every `in_se` beside an `S` is `gap_in_se` of the two sets of seed values, paired. `settings` of `patterns` and `reach` holds `agents_per_market`, `burn_in_months`, `held_months`, `steady_from`, `after_months`, `decay_month`, `window`; of `ordinary` and `pump`, the first two; all four add `seed`, `quick` and a `generators` note stating the seed keys.

**The verdict**, `read_verdict(patterns, pump)`, reads the ring rows at sensitivity 0 (section 8):

```
{"proportion": {"sizes_in_se":   gap_in_se of the seeds' steady D ("all") at length 8, size 0.3 against 0.15, independent,
                "pump_in_se":    the same for d_pump "all" on the ring of 16: 400 against 800, 400 against 1200, 800 against 1200,
                "proportional":  no gap above is more than 3 either way},
 "flow_builds":   {"in_se": held.steady_minus_first.all.in_se at length 8, size 0.3, "sign": more than 3 either way},
 "state_matters": {"in_se": decay_held_minus_fresh.in_se of the same row, "sign": likewise},
 "overshoot":     {"dips": [{"length", "run", "dip"}] for (4, fresh), (4, held), (8, fresh), (8, held) at size 0.3,
                   "found": some dip's in_se is below -4},
 "number": transport.verdict(flow_builds.in_se, state_matters.in_se, overshoot.found),
 "name": "plain seepage" | "seepage with memory" | "seepage with memory and overshoot" | "undecided"}
```

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_transport_experiment.py
import json
import pytest
from econostockes.transport import verdict
from experiments.transport import EXPERIMENTS, run_transport

KINDS = ("all", "spending", "wages", "movers")
STAT = {"mean", "sd", "values"}

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_transport(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "transport.json").read_text()) == result
    assert (tmp_path / "transport_timing.json").exists()
    assert EXPERIMENTS == ("ordinary", "patterns", "pump", "reach")
    assert set(result) == set(EXPERIMENTS) | {"verdict"}
    assert [len(result[e]["rows"]) for e in EXPERIMENTS] == [8, 10, 8, 4]
    assert all(row["unexplained_coins"] == 0 for e in EXPERIMENTS for row in result[e]["rows"])   # K8

    ordinary = result["ordinary"]["rows"]
    for row in ordinary:
        assert {"spent_share", "leaving_share", "share_gap", "share_slope", "spending_on_money",
                "wages_on_money", "all_on_money", "cross_jobs_each_way", "cross_wage"} <= set(row)
        assert set(row["spending_on_money_and_price"]) == {"money", "price"}
        assert row["spent_share"]["mean"] == pytest.approx(row["known"]["spent_share"], abs=0.04)  # K1
    assert [(r["graph"], r["n_markets"], r["price_sensitivity"]) for r in ordinary] == [
        ("ring", 16, 0.0), ("ring", 16, 0.25), ("ring", 16, 0.5), ("ring", 16, 0.75),
        ("ring", 32, 0.0), ("ring", 32, 0.5), ("torus", 36, 0.0), ("torus", 36, 0.5)]
    for row, share in ((ordinary[0], 2 / 3), (ordinary[4], 2 / 3), (ordinary[6], 4 / 5)):         # K2
        assert row["known"]["leaving_share"] == pytest.approx(share)
        assert row["leaving_share"]["mean"] == pytest.approx(share, abs=0.04)
        assert row["share_slope"]["mean"] is None          # blind shoppers: the rule's shares never vary
    assert ordinary[2]["known"]["leaving_share"] is None
    assert ordinary[2]["share_slope"]["mean"] == pytest.approx(1.0, abs=0.3)                       # K3

    for name in ("patterns", "reach"):
        s = result[name]["settings"]
        assert (s["agents_per_market"], s["burn_in_months"], s["held_months"], s["steady_from"],
                s["after_months"]) == (20, 6, 8, 5, 8)
        for row in result[name]["rows"]:
            held = row["held"]
            assert set(held["d"]) == set(KINDS)
            for kind in KINDS:
                assert len(held["d"][kind]["by_month"]["mean"]) == 8
                assert set(held["d"][kind]["first"]) == STAT == set(held["d"][kind]["steady"])
            for month in range(8):                         # K8 as the design states it
                parts = sum(held["d"][kind]["by_month"]["mean"][month] for kind in KINDS[1:])
                assert parts == pytest.approx(held["d"]["all"]["by_month"]["mean"][month], abs=1e-9)
            assert set(held["steady_minus_first"]) == {"all", "wages"}
            assert set(held["steady_minus_first"]["all"]) == STAT | {"in_se"}
            assert set(held["build_up_month"]) == {"wages", "jobs"}
            assert set(held["stocks"]) == {"employers", "residents", "unemployed_share",
                                           "employer_money_share", "log_price"}
            assert {"rule_spending", "jobs", "coins_per_net_job"} <= set(held)
            assert len(held["after"]["by_month"]["mean"]) == 8
            assert set(held["after"]) == {"by_month", "decay_ratio", "decay_d", "dip", "rebound"}
            assert set(held["after"]["decay_d"]) == STAT
            if row["price_sensitivity"] == 0:              # K5, through the rule: sigma / (d + 1)
                assert held["rule_spending"]["first"]["mean"] == pytest.approx(
                    row["known"]["d_no_memory"], rel=1e-3)
            if row["fresh"] is None:
                assert row["size"] == 0.15 and row["decay_held_minus_fresh"] is None
            else:                                          # twins share their first placed month
                assert row["fresh"]["d_first"]["all"]["values"] == held["d"]["all"]["first"]["values"]
                assert len(row["fresh"]["after"]["by_month"]["mean"]) == 8
                assert set(row["decay_held_minus_fresh"]) == STAT | {"in_se"}
    patterns = result["patterns"]["rows"]
    assert [(r["graph"], r["length"], r["price_sensitivity"], r["size"]) for r in patterns] == [
        ("ring", 4, 0.0, 0.3), ("ring", 4, 0.5, 0.3), ("ring", 8, 0.0, 0.3), ("ring", 8, 0.5, 0.3),
        ("ring", 16, 0.0, 0.3), ("ring", 16, 0.5, 0.3), ("ring", 8, 0.0, 0.15),
        ("ring", 8, 0.5, 0.15), ("torus", 6, 0.0, 0.3), ("torus", 6, 0.5, 0.3)]
    assert patterns[0]["known"]["d_no_memory"] == pytest.approx(0.1312, abs=1e-4)
    assert patterns[8]["known"]["d_no_memory"] == pytest.approx(0.0787, abs=1e-4)
    reach = result["reach"]["rows"]
    assert [(r["length"], r["price_sensitivity"], r["reach"]) for r in reach] == [
        (4, 0.0, 0.0), (8, 0.0, 0.0), (8, 0.5, 0.0), (8, 0.0, 1.0)]
    for row in reach:                                      # K4
        assert (row["cross_market_wages"] + row["cross_market_jobs"] == 0) == (row["reach"] == 0)
        if row["reach"] == 0:
            assert row["held"]["d"]["wages"]["steady"]["values"] == [0.0, 0.0]
            assert row["held"]["jobs"]["steady"]["values"] == [0.0, 0.0]

    pump = result["pump"]["rows"]
    assert [(r["n_markets"], r["coins"], r["price_sensitivity"]) for r in pump] == [
        (16, 40, 0.0), (16, 40, 0.5), (16, 80, 0.0), (16, 80, 0.5), (16, 120, 0.0), (16, 120, 0.5),
        (32, 40, 0.0), (32, 40, 0.5)]
    for row in pump:
        assert len(row["profile"]["mean"]) == row["n_markets"] // 2 + 1
        assert set(row["d_pump"]) == set(KINDS) == set(row["edge_flow"])
        assert row["known"]["edge_flow"] == row["coins"] / 2                                       # K7
        assert {"fall_per_edge", "r2", "net_jobs_per_edge", "cross_wage"} <= set(row)

    v = result["verdict"]
    assert set(v) == {"proportion", "flow_builds", "state_matters", "overshoot", "number", "name"}
    assert v["flow_builds"]["in_se"] == patterns[2]["held"]["steady_minus_first"]["all"]["in_se"]
    assert v["state_matters"]["in_se"] == patterns[2]["decay_held_minus_fresh"]["in_se"]
    assert [(d["length"], d["run"]) for d in v["overshoot"]["dips"]] == [
        (4, "fresh"), (4, "held"), (8, "fresh"), (8, "held")]
    assert len(v["proportion"]["pump_in_se"]) == 3
    assert v["number"] == verdict(v["flow_builds"]["in_se"], v["state_matters"]["in_se"],
                                  v["overshoot"]["found"])
    assert len(list(tmp_path.glob("*.png"))) >= 4

@pytest.mark.slow
def test_results_do_not_depend_on_worker_count(tmp_path):
    # Only the reach experiment: the whole quick run on one worker exceeds the slow-test limit.
    a = run_transport(tmp_path / "a", quick=True, seed=1, workers=1, only=("reach",))
    b = run_transport(tmp_path / "b", quick=True, seed=1, workers=2, only=("reach",))
    assert a == b and set(a) == {"reach"}

def test_unknown_experiment_raises(tmp_path):
    with pytest.raises(ValueError, match="only"):
        run_transport(tmp_path, quick=True, only=("patterns", "tides"))
```

On the prototype the first test took 14 to 16 seconds with 8 workers and the second 12 to 17, depending on how warm the machine was. If either passes 22 seconds here, cut the quick sizes the tests do not assert (`QUICK_MONTHS` and `QUICK_PUMP_DISCARD`, together) and say so. If that is not enough, stop and report the timings.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_transport_experiment.py -q`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement the experiments**

Figures (Matplotlib `Agg`), each drawn only when its experiment ran:

1. `transport_build_up.png`: D by held month split into spending, wages and movers, with the seed spread and the rule's number as a line. Lengths 4, 8 and 16 with shoppers blind to price, and the `reach` 0 control beside length 8.
2. `transport_jobs.png`: the job imbalance by held month beside the wage part of D, length 8, at sensitivity 0 and 0.5.
3. `transport_decay.png`: the size after the last placing, fresh against released, at each length and sensitivity, with the seed spread, the zero line and the dip's window marked.
4. `transport_pump.png`: the money profile from the fed market to the drained one with its fitted line, for each strength, and the net flow per edge by kind.
5. `transport_distance.png`: D_first and D_steady with their parts against distance (lengths 4, 8, 16 and the pump's half ring), the rule's number, and the grid's point.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_transport_experiment.py -q -W error --durations=5` then `ruff check`
Expected: PASS within the slow limit.

- [ ] **Step 5: Run the quick experiment from the command line, then the whole suite**

Run: `uv run python experiments/transport.py --quick --out results/_quick`
Expected: `transport.json`, `transport_timing.json` and five figures in `results/_quick` (ignored by git). Look at each figure once: axes labelled, nothing empty.
Run, alone and in the background: `uv run pytest -q`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add experiments/transport.py tests/test_transport_experiment.py
git commit -m "feat: money transport experiments"
```

---

### Task 4: The run and the report

**Files:**
- Create: `docs/results/15-transport.md`, figures under `docs/results/figures/` with a `15-` prefix, `experiments/trace_transport.py`
- Modify: `README.md`, `docs/roadmap.md`

**Interfaces:**
- Consumes: `results/transport.json` and the figures written by Task 3.

- [ ] **Step 1: Run the full experiment, alone**

Check first that nothing else is using the machine: `pgrep -af "[p]ytest|[e]xperiments/"` must list nothing (the brackets keep the check from finding itself). If it lists something, wait for it.
Run in the background: `uv run python experiments/transport.py --out results --workers 8`
400 runs, about 7 hours of processor time: about an hour and a half here. If the first 20 runs project more than 3 hours, stop and report the timings rather than cutting settings. Note the commit the run was made at and its wall time.

- [ ] **Step 2: Check the data are complete**

`results/transport.json` holds all four experiments and the verdict at full size (`quick` false in each `settings`). Every `unexplained_coins` is 0. In the `reach` rows with `reach` 0, `cross_market_wages` and `cross_market_jobs` are 0. Note anything stored as `null`. These two are identities: if either fails, stop and find the cause before writing anything, and report it whatever it turns out to be.

- [ ] **Step 3: Write `docs/results/15-transport.md`**

Sections:

1. **Runs and method.** What was moved and how (money that exists, in proportion to holdings, total unchanged); the measures as fixed in the design before the runs; seeds and how twins are paired; the command, the commit and the wall time.
2. **Known answers.** A table of K1 to K9: the rule's value, the measured value with its spread, and "holds" or "fails". K5 and K6 come from the `reach` 0 rows, K7 from the pump, K9 from `rule_spending` beside the spending part of D. A failure of K1 to K3, K5 to K7 or K9 is a finding and changes no measure.
3. **The flow that answers a held difference.** D_first, D_steady and the build-up at lengths 4, 8 and 16, split into spending, wages and movers, with shoppers blind to price.
4. **Fresh against released.** The decay ratios, each beside the D it would take with no memory (`decay_d`), and the curves; the dips and rebounds with their standard errors, and whether any passes four.
5. **Proportion.** The two placed sizes and the three pump strengths.
6. **The carrier.** The job imbalance; coins per net job beside the mean wage of a job between markets in ordinary runs; the build-up months of the two.
7. **The controls.** `reach` 0: K5's number beside the measured one, and which of the four `transport.verdict` returns for its row at length 8 and sensitivity 0, read as the stored verdict reads the main row (the design expects plain seepage). `reach` 1: what it does to D_steady and to the build-up.
8. **D by distance.** Lengths 4, 8 and 16, the pump on both rings, whether D_pump on the ring of 16 agrees with D_steady at length 16, and the grid with K2 and K5.
9. **What regression sees.** The coefficients of the ordinary runs beside D_first and D_steady.
10. **At the default sensitivity.** The wage part of D first against steady at length 8, and the decay ratios beside those of the control.
11. **Verdict.** Exactly one of the four, as stored under `verdict`, with the numbers behind it. If the flow is not proportional to the push, say that the verdict stands for the standard size only.
12. **What this means for the audit and the thesis.** A short paragraph offered to the project owner, limited to what sections 2 to 11 support, quoting the audit's claim beside it. Do not edit `docs/fluid-audit.md` or `docs/foundation.md`.
13. **Limits and open questions.** Section 11 of the design, and what the runs added.

Copy the figures to `docs/results/figures/` with the `15-` prefix and link them.

- [ ] **Step 4: Trace every number**

Create `experiments/trace_transport.py` in the pattern of `experiments/trace_public_finance.py` (read it; `_num` and `_ms` of `experiments.trace_survival_b` may be imported for the formatting; no earlier trace script is modified). `uv run python -m experiments.trace_transport [transport.json]` reads `results/transport.json` unless given another file, runs no model, and prints every number the document quotes, under the document's section headings and in its order:

- a stored value as stored; for an `S`, the mean and the sample standard deviation recomputed from its `values` (ddof 1) and asserted equal to the stored `mean` and `sd` where those are not `null`;
- a number computed from stored values, computed there by the method the document states;
- it asserts the two identities of Step 2, and that `verdict.number` is `transport.verdict` of the three stored inputs.

Run it, then `ruff check`. Check the document against its output number by number and correct the document where they differ. List in the task report every number computed from stored values, with its method.

- [ ] **Step 5: Add the rows**

`README.md`: in "Where to start", "`01` to `14`" becomes "`01` to `15`". In "Layout", and in the sentence on trace scripts below the table of experiments, "documents 12 to 14" becomes "documents 12 to 15". In "Experiments and results", after the row of 14:

```markdown
| [15 transport](docs/results/15-transport.md) | `experiments/transport.py --workers 8` | `transport.json` |
```

`docs/roadmap.md`: in "Where things stand", after the row of stage 4:

```markdown
| 4b | How money moves between markets | **Done.** `docs/results/15-transport.md` |
```

In "What has been learned so far", after the stage 4 paragraph, add a paragraph headed **Stage 4b.** that gives the verdict and at most four findings, each with its number.

- [ ] **Step 6: Commit**

```bash
git add docs/results/15-transport.md docs/results/figures experiments/trace_transport.py README.md docs/roadmap.md
git commit -m "docs: money transport report"
```

---

## Done when

- `uv run pytest -q` passes, slow tests included, with `tests/test_snapshots.py` unmodified, and `ruff check` passes.
- `results/transport.json` holds the 400 runs at full size with every `unexplained_coins` at 0.
- `docs/results/15-transport.md` exists, every number in it is printed by `uv run python -m experiments.trace_transport` from `results/transport.json`, each of K1 to K9 is marked as holding or failing, and section 11 states exactly one of the four verdicts.

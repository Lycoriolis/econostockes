# Flow Regimes (Stage 5) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure how a market in the closed economy responds to sustained pushes of spending across a wide range of loads, and decide whether the flow-regime hypothesis holds.

**Architecture:** A demand dial on the economy (a per-market multiplier in shoppers' choice, all ones by default, so behaviour is bit-identical when unused), a small schedule runner, pure response measures tested on hand-made series, one parallel experiment script, one report.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-17-flow-regimes-design.md`

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. Run everything through `uv run`.
- **Dial off means nothing changes.** With the demand boost at all ones, every seeded result is bit-identical to today, including the random stream. The seeded-regression test in `tests/test_snapshots.py` passes unmodified.
- Money is whole coins, `np.int64`, and total money is constant. The dial creates no money.
- All randomness comes from a `numpy.random.Generator` passed in.
- Not modified: stage 1 modules, `market.py`, `flows.py`, `explain.py`, `policy.py`, `timeseries.py`, earlier experiments and their tests, earlier result documents, `docs/foundation.md`, `docs/roadmap.md`. `graph.py` gains one graph kind and nothing else changes in it. `economy.py` changes only for the dial.
- Model defaults unchanged: `n_agents` 2000, 10 nodes, `density` 0.3, `reach` 0.5, `mobility` 0.05, `price_sensitivity` 0.5.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- Tests marked `@pytest.mark.slow` may take up to 30 seconds each; all others under 1 second, with margin (mark anything above about 0.6 s).
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer.
- Report rules: every measured number traces to `results/regimes.json`; numbers computed from stored values are labelled so with the method; pooled numbers carry their spread across seeds; comparisons say whether they exceed the seed spread; explanations are labelled likely, consistent with, or tested; no recommendation to change the model.

## Review Focus

1. **A boost of zero, negative, infinite or NaN, or of the wrong length.** `ValueError`; a market cannot be switched off entirely by the dial.
2. **A boost changed mid-run.** It takes effect from the next month's shopping, never half-way through a month, and the change itself consumes no random draw.
3. **A market that receives no spending in a window** (possible at one eighth of normal demand). Its price statistics are `nan` over months without a price, counted in the share of price-less months, and nothing divides by zero.
4. **A market that empties through migration under a low boost.** Per-resident measures are `nan` for months with no residents and are skipped in averages.
5. **Treated and control runs that share a seed.** They must be built from separate generators with the same key, never one generator used twice.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/graph.py` (modify) | One new kind, `"star"` |
| `src/econostockes/economy.py` (modify) | The demand dial |
| `src/econostockes/shocks.py` | Boost schedules and a runner that applies them |
| `src/econostockes/response.py` | Per-market series and response measures |
| `experiments/regimes.py` | Six experiments, parallel across runs |
| `docs/results/05-regimes.md` | Report with the verdict |

---

### Task 1: The demand dial, schedules and the star graph

**Files:**
- Modify: `src/econostockes/economy.py`, `src/econostockes/graph.py`
- Create: `src/econostockes/shocks.py`
- Test: `tests/test_demand_boost.py`, additions to `tests/test_graph.py`

**Interfaces:**
- `build_graph(n, "star", rng)`: node 0 joined to every other node and no other edge; for `n == 1` no edges.
- `Economy.demand_boost: np.ndarray` of shape `(K,)`, float, all ones at start (read-only view to callers; change it only through the method below).
- `Economy.set_demand_boost(self, boost) -> None`: validates (length K, finite, strictly positive), stores a copy. A shopper's chance of choosing a market among its options is proportional to `boost[node] * (1 / last_price[node]) ** price_sensitivity`. The new values are used from the next call to `step_month`.
- In `shocks.py`:
  - `constant_boost(n_nodes: int, node: int, factor: float) -> np.ndarray`: ones with `factor` at `node`
  - `step_schedule(n_nodes: int, node: int, factor: float, start: int, end: int | None) -> Callable[[int], np.ndarray]`: for month index `t` (0-based, the month about to run) returns the boosted array when `start <= t < end` (or `t >= start` if `end is None`), ones otherwise
  - `run_with_schedule(economy: Economy, n_months: int, schedule: Callable[[int], np.ndarray]) -> list[MonthRecord]`: before each month sets the boost from the schedule, then steps

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_demand_boost.py
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import SPENDING
from econostockes.shocks import constant_boost, step_schedule, run_with_schedule

def economy(kind="complete", k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, kind, rng), rng)

def history(recs, e):
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_boost_starts_at_one():
    assert economy().demand_boost.tolist() == [1.0] * 4

def test_all_ones_changes_nothing():
    a = economy(kind="random", k=6, n=600, seed=3)
    b = economy(kind="random", k=6, n=600, seed=3)
    b.set_demand_boost(np.ones(6))
    ra = run(a, 24)
    rb = run_with_schedule(b, 24, lambda t: np.ones(6))
    assert history(ra, a) == history(rb, b)

def test_boost_pulls_spending_toward_the_market():
    plain, pushed = economy(seed=1), economy(seed=1)
    pushed.set_demand_boost(constant_boost(4, 2, 8.0))
    into = lambda recs: sum(int(r.flows[SPENDING][:, 2].sum()) for r in recs)
    assert into(run(pushed, 24)) > 2 * into(run(plain, 24))

def test_boost_below_one_pushes_spending_away():
    plain, starved = economy(seed=1), economy(seed=1)
    starved.set_demand_boost(constant_boost(4, 2, 0.125))
    into = lambda recs: sum(int(r.flows[SPENDING][:, 2].sum()) for r in recs)
    assert into(run(starved, 24)) < 0.5 * into(run(plain, 24))

def test_money_is_conserved_under_a_boost():
    e = economy(kind="random", k=6, n=600, mobility=0.3)
    e.set_demand_boost(constant_boost(6, 0, 8.0))
    assert all(r.total_money == 60_000 for r in run(e, 36))
    assert (e.money >= 0).all()

def test_boost_takes_effect_from_the_next_month():
    a, b = economy(seed=5), economy(seed=5)
    run(a, 6); run(b, 6)
    first_a = a.step_month()
    b.set_demand_boost(constant_boost(4, 1, 8.0))
    first_b = b.step_month()
    assert first_a.flows.tolist() != first_b.flows.tolist()

def test_setting_the_boost_draws_nothing():
    a, b = economy(seed=7), economy(seed=7)
    b.set_demand_boost(np.full(4, 3.0))     # the same factor everywhere changes no choice
    assert history(run(a, 12), a) == history(run(b, 12), b)

def test_the_caller_cannot_mutate_the_boost_in_place():
    e = economy()
    with pytest.raises(ValueError):
        e.demand_boost[0] = 5.0
    given = np.array([1.0, 2.0, 1.0, 1.0])
    e.set_demand_boost(given)
    given[1] = 9.0
    assert e.demand_boost[1] == 2.0

@pytest.mark.parametrize("bad", [np.ones(3), np.array([1, 0, 1, 1.0]), np.array([1, -2, 1, 1.0]),
                                 np.array([1, np.nan, 1, 1.0]), np.array([1, np.inf, 1, 1.0])])
def test_bad_boost_raises(bad):
    with pytest.raises(ValueError, match="boost"):
        economy().set_demand_boost(bad)

def test_step_schedule():
    s = step_schedule(4, 2, 3.0, start=5, end=8)
    assert [s(t)[2] for t in (0, 4, 5, 7, 8, 20)] == [1, 1, 3, 3, 1, 1]
    assert s(6).tolist() == [1, 1, 3, 1]
    forever = step_schedule(4, 0, 0.5, start=2, end=None)
    assert forever(1)[0] == 1 and forever(2)[0] == 0.5 and forever(999)[0] == 0.5

@pytest.mark.parametrize("kwargs,name", [
    (dict(node=4, factor=2.0, start=0, end=1), "node"),
    (dict(node=0, factor=0.0, start=0, end=1), "factor"),
    (dict(node=0, factor=2.0, start=3, end=3), "end"),
    (dict(node=0, factor=2.0, start=-1, end=1), "start"),
])
def test_bad_schedule_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        step_schedule(4, **kwargs)

def test_run_with_schedule_applies_the_boost_month_by_month():
    e = economy(seed=2)
    seen = []
    def schedule(t):
        seen.append(t)
        return constant_boost(4, 0, 2.0) if t >= 3 else np.ones(4)
    recs = run_with_schedule(e, 6, schedule)
    assert seen == [0, 1, 2, 3, 4, 5] and len(recs) == 6 and e.demand_boost[0] == 2.0
```

```python
# additions to tests/test_graph.py
def test_star():
    g = build_graph(6, "star", RNG())
    assert len(g.edges) == 5 and len(g.neighbors[0]) == 5
    assert all(g.neighbors[i].tolist() == [0] for i in range(1, 6))
    assert is_connected(g) and len(build_graph(1, "star", RNG()).edges) == 0
```

`test_boost_takes_effect_from_the_next_month` relies on shoppers' choice weights being fixed at the start of each month, as they are today.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_demand_boost.py tests/test_graph.py -v`
Expected: FAIL (`ModuleNotFoundError` for `shocks`, `AttributeError`, `ValueError` for kind `star`).

- [ ] **Step 3: Implement the dial, `shocks.py` and the star graph**

Add the boost in log space where the monthly choice weights are built. When the boost is all ones the arithmetic must give the same floats as today; if adding `log(1.0)` could change a single bit, skip the term when the boost is all ones.

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS, seeded-regression test unmodified.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py src/econostockes/graph.py src/econostockes/shocks.py tests/test_demand_boost.py tests/test_graph.py
git commit -m "feat: demand dial, boost schedules and star graph"
```

---

### Task 2: Response measures

**Files:**
- Create: `src/econostockes/response.py`
- Test: `tests/test_response.py`

**Interfaces** (all pure; `records` is a list of `MonthRecord`, `T` months, `K` markets):
- `market_series(records) -> dict[str, np.ndarray]`, each `(T, K)` float: `"spending"` (price × goods sold, 0 where there is no price), `"output"` (goods sold), `"price"` (`nan` where none), `"residents"`, `"unemployed_share"` (`nan` where no residents), `"firms"` (capitalists living there)
- `coefficient_of_variation(series: np.ndarray) -> np.ndarray` `(K,)`: population standard deviation over mean down the months, ignoring `nan`; `nan` where fewer than two values or the mean is 0
- `load(records) -> np.ndarray` `(K,)`: mean spending per resident of each market divided by total spending over total residents
- `short_run_response(records) -> dict[str, float]`: least-squares slopes, pooled over markets, of month-to-month changes in logs: `"price_on_spending"`, `"output_on_spending"` (same month), `"output_on_spending_next_month"`; month pairs with a missing or zero value are skipped
- `cross_market_elasticity(records) -> float`: slope of log mean output on log mean spending across markets with positive means
- `log_ratio(treated: np.ndarray, control: np.ndarray) -> np.ndarray`: `log(treated / control)` elementwise, `nan` where either is not positive
- `half_time(path: np.ndarray, target: float) -> float`: first index at which `path` reaches half of `target` (same sign), as a float number of steps; `nan` if never or if `target` is 0 or `nan`
- `elasticity(response: float, push: float) -> float`: `response / push`, `nan` if `push` is 0 or `nan`

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.record import MonthRecord, CAPITALISTS, WORKERS, UNEMPLOYED
from econostockes.response import (market_series, coefficient_of_variation, load,
                                   short_run_response, cross_market_elasticity, log_ratio,
                                   half_time, elasticity)

def record(month, price, goods, classes):
    """A hand-built record for K markets; `classes` is a (K, 3) list in the order of the constants."""
    k = len(price)
    cc = np.zeros((k, 3), dtype=np.int64)
    for i, (c, w, u) in enumerate(classes):
        cc[i, CAPITALISTS], cc[i, WORKERS], cc[i, UNEMPLOYED] = c, w, u
    return MonthRecord(
        month=month, total_money=0, class_counts=cc, node_money=np.zeros(k, dtype=np.int64),
        price=np.array(price, dtype=float), goods_sold=np.array(goods, dtype=np.int64),
        flows=np.zeros((3, k, k), dtype=np.int64), wage_bill=0, revenue=0,
        agent_money=np.zeros(1, dtype=np.int64), agent_home=np.zeros(1, dtype=np.int64),
        agent_class=np.zeros(1, dtype=np.int64), treasury=0,
        taxes=np.zeros((4, k), dtype=np.int64), welfare=np.zeros(k, dtype=np.int64), deaths=0,
        agent_revenue=np.zeros(1, dtype=np.int64), agent_wages_paid=np.zeros(1, dtype=np.int64),
        agent_wage_income=np.zeros(1, dtype=np.int64), agent_welfare=np.zeros(1, dtype=np.int64))

RECS = [record(0, [2.0, np.nan], [10, 5], [(1, 6, 3), (0, 0, 0)]),
        record(1, [4.0, 1.0], [10, 8], [(2, 6, 2), (1, 2, 1)])]

def test_market_series():
    s = market_series(RECS)
    assert s["spending"].tolist() == [[20.0, 0.0], [40.0, 8.0]]
    assert s["output"].tolist() == [[10.0, 5.0], [10.0, 8.0]]
    assert np.isnan(s["price"][0, 1]) and s["price"][1].tolist() == [4.0, 1.0]
    assert s["residents"].tolist() == [[10.0, 0.0], [10.0, 4.0]]
    assert s["unemployed_share"][0, 0] == pytest.approx(0.3) and np.isnan(s["unemployed_share"][0, 1])
    assert s["firms"].tolist() == [[1.0, 0.0], [2.0, 1.0]]

def test_coefficient_of_variation():
    cv = coefficient_of_variation(np.array([[2.0, np.nan, 0.0], [4.0, 1.0, 0.0], [6.0, np.nan, 0.0]]))
    assert cv[0] == pytest.approx(np.std([2, 4, 6]) / 4) and np.isnan(cv[1]) and np.isnan(cv[2])

def test_load():
    # market 0: mean spending 30 over mean residents 10 = 3; market 1: 4 over 2 = 2; overall 68/24
    assert load(RECS) == pytest.approx([3 / (68 / 24), 2 / (68 / 24)])

def series_records(spending, output):
    """T months, one market, built so that price * goods reproduces `spending` exactly."""
    return [record(t, [s / q], [q], [(1, 1, 1)]) for t, (s, q) in enumerate(zip(spending, output))]

def test_short_run_response_recovers_known_slopes():
    rng = np.random.default_rng(0)
    q = rng.integers(50, 150, 200)
    s = q * rng.uniform(1.0, 3.0, 200)            # spending moves independently of output
    r = short_run_response(series_records(s, q))
    # price = s / q, so d log p = d log s - d log q, and d log q is independent of d log s
    assert r["price_on_spending"] == pytest.approx(1.0, abs=0.1)
    assert r["output_on_spending"] == pytest.approx(0.0, abs=0.1)
    assert set(r) == {"price_on_spending", "output_on_spending", "output_on_spending_next_month"}

def test_short_run_response_sees_a_lagged_output_reaction():
    rng = np.random.default_rng(1)
    s = np.exp(np.cumsum(rng.normal(0, 0.1, 300))) * 1000
    q = np.empty(300); q[0] = 100
    for t in range(1, 300):
        q[t] = q[t - 1] * (s[t - 1] / s[t - 2]) ** 0.5 if t > 1 else 100
    r = short_run_response(series_records(s, np.round(q).astype(int)))
    assert r["output_on_spending_next_month"] == pytest.approx(0.5, abs=0.1)

def test_cross_market_elasticity():
    recs = [record(0, [1.0, 1.0, 1.0], [10, 40, 160], [(1, 1, 1)] * 3)]   # spending 10, 40, 160
    assert cross_market_elasticity(recs) == pytest.approx(1.0)
    recs = [record(0, [10.0, 20.0, 40.0], [10, 20, 40], [(1, 1, 1)] * 3)]  # spending 100, 400, 1600
    assert cross_market_elasticity(recs) == pytest.approx(0.5)

def test_log_ratio():
    out = log_ratio(np.array([2.0, 0.0, 4.0, np.nan]), np.array([1.0, 1.0, 0.0, 1.0]))
    assert out[0] == pytest.approx(np.log(2)) and np.isnan(out[1:]).all()

def test_half_time():
    assert half_time(np.array([0.0, 0.1, 0.3, 0.6, 0.9]), 1.0) == 3.0
    assert half_time(np.array([0.0, -0.2, -0.6]), -1.0) == 2.0
    assert np.isnan(half_time(np.array([0.0, 0.1, 0.2]), 1.0))
    assert np.isnan(half_time(np.array([0.0, 0.5]), 0.0))

def test_elasticity():
    assert elasticity(0.3, 0.6) == pytest.approx(0.5)
    assert np.isnan(elasticity(0.3, 0.0)) and np.isnan(elasticity(np.nan, 1.0))

def test_empty_records_raise():
    for fn in (market_series, load, short_run_response, cross_market_elasticity):
        with pytest.raises(ValueError, match="records"):
            fn([])
```

If `MonthRecord` has gained or renamed a field since this plan was written, adjust the `record` helper only.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_response.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `response.py`**

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_response.py -v`
Expected: all PASS, output pristine (no numpy warnings from `nan` handling).

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/response.py tests/test_response.py
git commit -m "feat: market response measures"
```

---

### Task 3: The experiments

**Files:**
- Create: `experiments/regimes.py`
- Test: `tests/test_regimes_experiment.py`

**Interfaces:**
- Consumes: Tasks 1 and 2, `Economy`, `EconomyConfig`, `build_graph`, `gini` from `metrics.py`.
- Produces: `run_regimes(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0, workers: int | None = None) -> dict`, also `uv run python experiments/regimes.py [--quick] [--out results]`. Writes `regimes.json` and figures; returns what it wrote. Constant `EXPERIMENTS`, the tuple of the six keys below in order.

Follow `experiments/policies.py` for the parallel pattern (read it; do not modify or import from it): each run is a task carrying its own seed key; a run's graph comes from `default_rng([seed, 0, seed_index])` and its economy from `default_rng([seed, experiment_index, setting_index, seed_index])`, except that **a treated run and its control use the same economy key in two separately constructed generators**. Results must not depend on the number of workers. Every run discards its first 5 years. "Hub" is the market with the most neighbours and "leaf" the one with the fewest (lowest index on a tie). Each stored quantity over seeds is `{"mean", "sd", "values"}`. `quick=True`: agents divided by 10 (never fewer than 20 per market), years divided by 5 (at least 3, with 1 discarded), 2 seeds, and shock windows scaled to fit.

| Key | Runs | Stored |
|---|---|---|
| `natural` | 20 markets, `n_agents` 4000, random graph `density` 0.2, 5 seeds, 25 years | `short_run_response` (three slopes); `cross_market_elasticity`; correlations across markets (computed per seed) of load with mean price, with price coefficient of variation, with unemployed share; correlation of price coefficient of variation with `1 / sqrt(mean output)`; ranges over markets of load, mean price, price coefficient of variation |
| `shock` | defaults, 8 seeds, 15 years; control, and treated with demand × 2 from month 84 to 108, at hub and at leaf | for each target, per month from 72 to 179, the mean over seeds of the log ratio treated / control of the target's `spending`, `price`, `output`, `firms`, `residents`, and the difference in `unemployed_share`; the same for the mean over the target's neighbours of `spending`, `price`, `output`; summaries over seeds: `push` (mean spending log ratio during the shock), `price_first_3_months`, `price_last_12_months`, `output_last_12_months`, `adaptive_elasticity` (`output_last_12_months` / `push`), `output_half_time` (months, on the seed-mean path, target = the last-12-month mean), `price_after_release_12_months` (months 120 to 131) |
| `load_sweep` | defaults, factors [0.125, 0.25, 0.5, 1, 2, 4, 8] held from month 0, at hub and at leaf, 5 seeds, 20 years | for the target: `load`, mean price, price coefficient of variation, output per resident, output coefficient of variation, `unemployed_share`, mean residents, mean firms, share of months without a price, spare labour (unemployed share over the target and its neighbours); for the whole economy: unemployed share, output per head, last-month Gini |
| `thin_markets` | 10 markets, `n_agents` in [500, 1000, 2000, 4000, 8000], random graph, 5 seeds, 20 years | mean over markets of price coefficient of variation and of output coefficient of variation; coefficient of variation of the economy-wide spending-weighted price; mean output per market; and across the five sizes, the slope of log mean price coefficient of variation on log mean output per market |
| `capacity_drivers` | the hub shock (factor 2, same windows) under `reach` in [0, 0.5, 1] × `mobility` in [0, 0.05, 0.5], 5 seeds | per setting: `push`, `adaptive_elasticity`, `output_half_time`, `price_last_12_months`, and the residents log ratio over the last 12 months |
| `structure` | (i) graph kind in [`ring`, `random`, `complete`, `star`], defaults, 5 seeds, 20 years; (ii) `price_sensitivity` in [0.25, 0.5, 1.0, 1.5] on the random graph, 5 seeds, 20 years | per setting: mean over markets of price coefficient of variation; coefficient of variation of the economy-wide spending-weighted price; coefficient of variation of total output; unemployed share; share of months with a price-less market; coefficient of variation of the number of neighbours across markets |

- [ ] **Step 1: Write the failing test**

```python
import json
import pytest
from experiments.regimes import run_regimes, EXPERIMENTS

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_regimes(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "regimes.json").read_text()) == result
    assert EXPERIMENTS == ("natural", "shock", "load_sweep", "thin_markets",
                           "capacity_drivers", "structure")
    assert set(result) == set(EXPERIMENTS)
    nat = result["natural"]
    assert {"short_run_response", "cross_market_elasticity", "settings"} <= set(nat)
    assert set(nat["short_run_response"]) == {"price_on_spending", "output_on_spending",
                                              "output_on_spending_next_month"}
    assert set(nat["cross_market_elasticity"]) == {"mean", "sd", "values"}
    for target in ("hub", "leaf"):
        sh = result["shock"][target]
        assert {"push", "price_first_3_months", "price_last_12_months", "output_last_12_months",
                "adaptive_elasticity", "output_half_time", "price_after_release_12_months",
                "paths", "neighbour_paths"} <= set(sh)
        assert {"spending", "price", "output", "firms", "residents",
                "unemployed_share"} <= set(sh["paths"])
        assert sh["push"]["mean"] > 0
    sweep = result["load_sweep"]
    assert [row["factor"] for row in sweep["hub"]] == [0.125, 0.25, 0.5, 1, 2, 4, 8]
    assert len(sweep["leaf"]) == 7
    loads = [row["load"]["mean"] for row in sweep["hub"]]
    assert loads[0] < loads[3] < loads[6]
    assert [row["n_agents"] for row in result["thin_markets"]["sizes"]] == [500, 1000, 2000, 4000, 8000]
    assert "volatility_size_slope" in result["thin_markets"]
    assert len(result["capacity_drivers"]["settings_grid"]) == 9
    assert [row["kind"] for row in result["structure"]["graph_kind"]] == ["ring", "random", "complete", "star"]
    assert [row["price_sensitivity"] for row in result["structure"]["price_sensitivity"]] == [0.25, 0.5, 1.0, 1.5]
    assert len(list(tmp_path.glob("*.png"))) >= 4

@pytest.mark.slow
def test_results_do_not_depend_on_worker_count(tmp_path):
    a = run_regimes(tmp_path / "a", quick=True, seed=1, workers=1)
    b = run_regimes(tmp_path / "b", quick=True, seed=1, workers=2)
    strip = lambda d: json.loads(json.dumps(d).replace("NaN", "null"))
    drop_time = lambda d: {k: v for k, v in d.items() if k != "timing"}
    assert strip(drop_time(a)) == strip(drop_time(b))
```

Wall-clock timings, if stored, go under a top-level `"timing"` key inside one of the experiments or are left out; the second test compares everything else. If the quick run cannot fit two such tests inside the slow limit, make the worker-count test use only the `shock` and `load_sweep` experiments through an `only=` argument and say so.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_regimes_experiment.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement the experiments**

Figures (Matplotlib `Agg`): (1) shock paths for hub and leaf: spending, price and output log ratios over time with seed spread, the shock window shaded; (2) load sweep: price level, price coefficient of variation, unemployed share and output per resident against load, hub and leaf, with seed spread; (3) thin markets: price coefficient of variation against mean output per market on log axes with the fitted slope; (4) capacity drivers: adaptive elasticity and half-time over the reach × mobility grid; (5) structure: the three volatility measures by graph kind and by price sensitivity.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_regimes_experiment.py -v --durations=5`
Expected: PASS within the slow limit.

- [ ] **Step 5: Run the full experiment and the whole suite**

Run in the background (about 250 runs; the 8,000-agent runs are the slowest): `uv run python experiments/regimes.py --out results`
Run: `uv run pytest -q`
Report the wall time. If the projected time exceeds 60 minutes, stop and report with timings rather than cutting settings.

- [ ] **Step 6: Commit**

```bash
git add experiments/regimes.py tests/test_regimes_experiment.py
git commit -m "feat: flow regime experiments"
```

---

### Task 4: The report

**Files:**
- Create: `docs/results/05-regimes.md`, figures under `docs/results/figures/` with a `05-` prefix
- Modify: nothing else

**Interfaces:**
- Consumes: `results/regimes.json` and the figures written by Task 3.

- [ ] **Step 1: Check the data are complete**

Confirm `results/regimes.json` exists, has all six experiments at full size (not quick mode, per its stored settings), and note anything stored as `null`.

- [ ] **Step 2: Write `docs/results/05-regimes.md`**

Sections:

1. **Runs and method.** The dial and what a "load" is here (demand diverted from neighbours, not new demand); the measures, as fixed in the design before the runs; seeds, windows, how treated and control runs are paired.
2. **Natural variation.** The three short-run slopes, the cross-market elasticity, and how price level, price volatility and unemployment go with load.
3. **Response to a push.** Immediate price response, how far output follows, how long it takes, what happens on release, what the neighbours lose. Hub against leaf.
4. **Across loads.** The curves from one eighth to eight times normal demand. For each indicator, between which adjacent loads it changes by more than the seed spread, if anywhere. Whether spare labour runs out and what happens then.
5. **Thin markets.** Whether volatility falls with market size as a small-numbers effect would predict (a slope of −0.5 on log axes), with the measured slope and its spread.
6. **What sets capacity.** Adaptive elasticity and half-time across hiring reach and mobility.
7. **Graph shape and price sensitivity.** Whether the shape of the graph changes economy-wide volatility; where the stage 2a oscillation sits on the same measures.
8. **Verdict.** Exactly one of: **three regimes as hypothesised** (stagnation at low load, volatility at high load, a smooth range between); **regimes exist but differently** (say how); **no regime structure**. Then, separately: whether a single load number predicts a market's behaviour, and what "carrying capacity" turned out to be in this model, as a response curve.
9. **What this means for the thesis.** A short paragraph offered to the project owner, quoting the current wording of `docs/foundation.md` section 5 beside it, limited to what sections 2 to 8 support. Do not edit `docs/foundation.md`.
10. **Open questions.**

Copy the figures to `docs/results/figures/` and link them.

- [ ] **Step 3: Check every number**

With a throwaway script outside the repository, re-read each number in the document from `results/regimes.json` and confirm it. List in the task report any number computed from stored values and its method.

- [ ] **Step 4: Commit**

```bash
git add docs/results/05-regimes.md docs/results/figures
git commit -m "docs: flow regimes report"
```

---

## Done when

- `uv run pytest -q` passes, slow tests included, with the seeded-regression test unmodified.
- `docs/results/05-regimes.md` exists, every number in it traces to `results/regimes.json`, and section 8 states exactly one of the three outcomes.

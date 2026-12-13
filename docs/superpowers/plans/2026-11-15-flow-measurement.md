# Flow Measurement (Stage 4) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure how money flows between markets in the stage 2a economy, decompose each flow type into a potential part and a circular part, and determine whether the spending potential follows connectivity, price or number of firms.

**Architecture:** Pure analysis functions in two new modules, tested on hand-made data with known answers. The month record gains per-agent snapshots without changing the economy's behaviour. One experiment script runs four experiments and writes a JSON file; one report reads from it.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-15-flow-measurement-design.md`

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. No graph library.
- Run everything through `uv run`.
- The economy's behaviour does not change. For a given seed, class histories, flows and final money are bit-identical before and after this plan. `economy.py` may change only where it builds the month record.
- Stage 1 modules, `graph.py`, `market.py`, `experiments/baselines.py`, `experiments/closed_economy.py`, their tests, and `docs/results/01-baselines.md`, `02-closed-economy.md` are not modified.
- Money is whole coins, `np.int64`. Analysis results may be floats.
- All randomness comes from a `numpy.random.Generator` passed in. Same seed, same output.
- Model defaults: `n_agents` 2000, 10 nodes, `density` 0.3, `reach` 0.5, `mobility` 0.05, `price_sensitivity` 0.5.
- Sign convention: `net[i, j]` is money moved from `i` to `j` minus money moved from `j` to `i`. Money runs from high potential to low: the potential part of the net flow is `potential[i] - potential[j]`.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- Tests marked `@pytest.mark.slow` may take up to 30 seconds each; all others under 1 second.
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer.
- Report rules: every measured number traces to `results/flow_measurement.json`; explanations are labelled as likely, consistent with, or tested; the spread across seeds accompanies every pooled number.

## Review Focus

1. **A flow type with no net flow at all** (every edge perfectly balanced, or no flow). Potential is all zeros and the circular share is `nan`, not a division error.
2. **A graph with several components, or no edges.** Potentials are centred to mean zero within each component; an edgeless graph gives zeros.
3. **Flow recorded between markets not joined by an edge.** `ValueError`, because the decomposition would silently drop it.
4. **A market property that is constant across markets** (for example the number of neighbours on a ring). The explanation step reports it as not usable, with `nan`, and does not crash or divide by zero.
5. **A month where a market has no price.** Averages of log price skip it; a market with no priced month in the window gets `nan` and is left out of the explanation step.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/flows.py` | Net flow, divergence, potential/circular decomposition, counter-flow balance |
| `src/econostockes/record.py` (modify) | `MonthRecord` gains per-agent snapshot fields |
| `src/econostockes/economy.py` (modify, record-building only) | Fill the snapshot fields |
| `src/econostockes/timeseries.py` | Inequality and mobility over months; price statistics; per-market averages |
| `src/econostockes/explain.py` | How much of a potential each market property explains |
| `experiments/flow_measurement.py` | Experiments A to D |
| `docs/results/03-flows.md` | Report |

---

### Task 1: Flow decomposition

**Files:**
- Create: `src/econostockes/flows.py`
- Test: `tests/test_flows.py`

**Interfaces:**
- Consumes: `Graph`, `build_graph` from `graph.py`
- Produces:
  - `net_flow(flow: np.ndarray) -> np.ndarray`: `flow - flow.T`, shape `(K, K)`
  - `divergence(flow: np.ndarray) -> np.ndarray`: inflow minus outflow per node, `flow.sum(axis=0) - flow.sum(axis=1)`
  - `counterflow_balance(flow: np.ndarray) -> float`: sum over node pairs `i < j` of `|net[i, j]|`, divided by `flow.sum()`; `nan` when `flow.sum() == 0`
  - `@dataclass(frozen=True) class Decomposition` with `potential: np.ndarray` `(K,)`, `gradient: np.ndarray` `(K, K)` antisymmetric, `circular: np.ndarray` `(K, K)` antisymmetric, `circular_share: float`
  - `decompose(flow: np.ndarray, graph: Graph) -> Decomposition`

`decompose` finds the potential minimising, over the graph's edges, the sum of `(net[i, j] - (potential[i] - potential[j])) ** 2`. This is the least-squares solution of `L @ potential = -divergence(flow)` with `L` the graph Laplacian; use the pseudo-inverse or `lstsq`, then subtract the mean within each connected component. `gradient[i, j] = potential[i] - potential[j]` on edges and 0 elsewhere; `circular = net - gradient`; `circular_share` is the sum of `circular[i, j] ** 2` over edges `i < j` divided by the same sum for `net`, and `nan` when the net flow is zero everywhere.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import Graph, build_graph
from econostockes.flows import net_flow, divergence, counterflow_balance, decompose

RNG = lambda: np.random.default_rng(0)

def graph_from_edges(k, edges):
    nb = [[] for _ in range(k)]
    for a, b in edges:
        nb[a].append(b); nb[b].append(a)
    return Graph(k, tuple(np.array(sorted(n), dtype=np.int64) for n in nb),
                 np.array(sorted(edges), dtype=np.int64).reshape(-1, 2))

def flow_matrix(k, entries):
    f = np.zeros((k, k))
    for (i, j), v in entries.items():
        f[i, j] = v
    return f

CHAIN = graph_from_edges(3, [(0, 1), (1, 2)])
TRIANGLE = graph_from_edges(3, [(0, 1), (0, 2), (1, 2)])

def test_net_flow_and_divergence():
    f = flow_matrix(3, {(0, 1): 5, (1, 0): 2, (1, 2): 4})
    assert net_flow(f)[0, 1] == 3 and net_flow(f)[1, 0] == -3
    assert divergence(f).tolist() == [-3, -1, 4]

def test_one_way_chain_is_all_potential():
    d = decompose(flow_matrix(3, {(0, 1): 5, (1, 2): 5}), CHAIN)
    assert d.potential == pytest.approx([5, 0, -5])
    assert d.circular_share == pytest.approx(0.0, abs=1e-12)
    assert np.allclose(d.circular, 0)

def test_loop_is_all_circulation():
    d = decompose(flow_matrix(3, {(0, 1): 4, (1, 2): 4, (2, 0): 4}), TRIANGLE)
    assert d.potential == pytest.approx([0, 0, 0], abs=1e-12)
    assert d.circular_share == pytest.approx(1.0)

def test_mixture_is_split_correctly():
    # potential [2, 0, -2] plus a loop of 3 around 0 -> 1 -> 2 -> 0
    d = decompose(flow_matrix(3, {(0, 1): 5, (1, 2): 5, (0, 2): 1}), TRIANGLE)
    assert d.potential == pytest.approx([2, 0, -2])
    assert d.circular[0, 1] == pytest.approx(3) and d.circular[2, 0] == pytest.approx(3)
    assert d.circular_share == pytest.approx(27 / 51)

def test_parts_are_orthogonal_and_circular_has_no_sources():
    g = build_graph(8, "random", RNG(), density=0.5)
    f = np.zeros((8, 8))
    for a, b in g.edges:
        f[a, b], f[b, a] = RNG().integers(0, 50, 2) + a + b
    d = decompose(f, g)
    assert np.allclose(d.gradient + d.circular, net_flow(f))
    assert np.allclose(d.circular.sum(axis=1), 0, atol=1e-9)
    assert np.triu(d.gradient * d.circular).sum() == pytest.approx(0, abs=1e-6)
    assert d.potential.sum() == pytest.approx(0, abs=1e-9)

def test_perfectly_balanced_flow():
    f = flow_matrix(3, {(0, 1): 7, (1, 0): 7, (1, 2): 3, (2, 1): 3})
    d = decompose(f, CHAIN)
    assert np.allclose(d.potential, 0) and np.isnan(d.circular_share)
    assert counterflow_balance(f) == 0.0

def test_counterflow_balance():
    assert counterflow_balance(flow_matrix(2, {(0, 1): 6, (1, 0): 2})) == pytest.approx(0.5)
    assert np.isnan(counterflow_balance(np.zeros((3, 3))))

def test_two_components_are_centred_separately():
    g = graph_from_edges(4, [(0, 1), (2, 3)])
    d = decompose(flow_matrix(4, {(0, 1): 4, (2, 3): 10}), g)
    assert d.potential == pytest.approx([2, -2, 5, -5])

def test_graph_without_edges():
    d = decompose(np.zeros((3, 3)), build_graph(3, "empty", RNG()))
    assert np.allclose(d.potential, 0) and np.isnan(d.circular_share)

def test_flow_off_the_graph_raises():
    with pytest.raises(ValueError, match="flow"):
        decompose(flow_matrix(3, {(0, 2): 1}), CHAIN)

@pytest.mark.parametrize("bad", [np.zeros((2, 3)), np.full((3, 3), np.nan), -np.ones((3, 3))])
def test_bad_flow_raises(bad):
    with pytest.raises(ValueError, match="flow"):
        decompose(bad, TRIANGLE if bad.shape == (3, 3) else CHAIN)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_flows.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `flows.py`**

Flow matrices must be square with the graph's size, finite and non-negative, with a zero diagonal ignored. Find components with a simple traversal over `graph.neighbors`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_flows.py -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/flows.py tests/test_flows.py
git commit -m "feat: potential and circular decomposition of flows"
```

---

### Task 2: Monthly snapshots, accounting identity, time series

**Files:**
- Modify: `src/econostockes/record.py`, `src/econostockes/economy.py` (the method that builds the month record only)
- Create: `src/econostockes/timeseries.py`
- Test: `tests/test_snapshots.py`, `tests/test_timeseries.py`

**Interfaces:**
- Modifies `MonthRecord`: three new fields, each a fresh copy of shape `(N,)`: `agent_money: np.ndarray` (int64), `agent_home: np.ndarray`, `agent_class: np.ndarray` (the class constants).
- Produces in `timeseries.py`:
  - `inequality_series(records: list[MonthRecord]) -> dict[str, np.ndarray]` with keys `"gini"` and `"top1_share"`, one value per month
  - `mobility(records: list[MonthRecord], lag_months: int) -> float`: mean of `rank_mobility(money[t - lag], money[t])` over every month `t >= lag`
  - `total_flows(records: list[MonthRecord]) -> np.ndarray`: sum of `flows`, shape `(3, K, K)`
  - `price_statistics(records: list[MonthRecord]) -> dict[str, float]` with keys `"price_dispersion"` (per month, population standard deviation over mean across nodes that have a price; averaged over months with at least two priced nodes), `"share_months_with_priceless_node"`, `"log_price_lag1_autocorrelation"` (per node over consecutive months where both have a price, on log price minus that node's mean log price; averaged over nodes; `nan` if undefined)
  - `node_averages(records: list[MonthRecord]) -> dict[str, np.ndarray]`, each of shape `(K,)`: `"mean_log_price"` (over priced months, `nan` if none), `"mean_firms"` (capitalists living there), `"mean_residents"`, `"mean_money"`, `"mean_unemployed_share"` (`nan` for months with no residents are skipped)

- [ ] **Step 1: Record the fingerprint before changing anything**

Write a throwaway script outside the repository that, for seed 7, builds `build_graph(6, "random", rng)` and `Economy(EconomyConfig(n_agents=600), graph, rng)` from the same generator, runs 36 months and prints a SHA-256 of the class counts, flows, node money and final `money`, `home` and `employer`. Run it and keep the hash for Step 5.

- [ ] **Step 2: Write the failing tests**

```python
# tests/test_snapshots.py
import numpy as np
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import CAPITALISTS, WORKERS, UNEMPLOYED

def economy(k=5, n=500, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng)

def test_snapshots_match_the_record_totals():
    e = economy(mobility=0.3)
    for rec in run(e, 24):
        assert rec.agent_money.dtype == np.int64 and rec.agent_money.shape == (500,)
        assert rec.agent_money.sum() == rec.total_money
        assert np.bincount(rec.agent_home, weights=rec.agent_money, minlength=5).astype(int).tolist() \
            == rec.node_money.tolist()
        for cls in (CAPITALISTS, WORKERS, UNEMPLOYED):
            counts = np.bincount(rec.agent_home[rec.agent_class == cls], minlength=5)
            assert counts.tolist() == rec.class_counts[:, cls].tolist()

def test_snapshots_are_copies():
    e = economy()
    first = e.step_month()
    kept = first.agent_money.copy()
    run(e, 6)
    assert np.array_equal(first.agent_money, kept)

def test_wright_mode_has_snapshots_too():
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=100, revenue_rule="wright"), build_graph(1, "empty", rng), rng)
    rec = e.step_month()
    assert rec.agent_money.sum() == 10_000 and (rec.agent_home == 0).all()

def test_inflow_minus_outflow_is_the_change_in_node_money():
    e = economy(k=6, n=600, mobility=0.3)
    before = np.bincount(e.home, weights=e.money, minlength=6).astype(np.int64)
    for rec in run(e, 36):
        total = rec.flows.sum(axis=0)
        assert (total.sum(axis=0) - total.sum(axis=1)).tolist() == (rec.node_money - before).tolist()
        before = rec.node_money
```

```python
# tests/test_timeseries.py
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.timeseries import (inequality_series, mobility, total_flows,
                                     price_statistics, node_averages)

@pytest.fixture(scope="module")
def records():
    rng = np.random.default_rng(1)
    e = Economy(EconomyConfig(n_agents=400), build_graph(4, "complete", rng), rng)
    return run(e, 30)

def test_inequality_series(records):
    s = inequality_series(records)
    assert s["gini"].shape == (30,) and s["top1_share"].shape == (30,)
    assert ((0 <= s["gini"]) & (s["gini"] < 1)).all()
    assert s["gini"][-1] > s["gini"][0]

def test_mobility(records):
    assert mobility(records, 1) < mobility(records, 12)
    assert 0 <= mobility(records, 1) <= 2
    with pytest.raises(ValueError, match="lag_months"):
        mobility(records, 30)

def test_total_flows(records):
    t = total_flows(records)
    assert t.shape == (3, 4, 4) and t.sum() == sum(int(r.flows.sum()) for r in records)

def test_price_statistics_keys_and_ranges(records):
    p = price_statistics(records)
    assert set(p) == {"price_dispersion", "share_months_with_priceless_node",
                      "log_price_lag1_autocorrelation"}
    assert p["price_dispersion"] >= 0 and 0 <= p["share_months_with_priceless_node"] <= 1

def test_node_averages(records):
    a = node_averages(records)
    assert set(a) == {"mean_log_price", "mean_firms", "mean_residents", "mean_money",
                      "mean_unemployed_share"}
    assert all(v.shape == (4,) for v in a.values())
    assert a["mean_residents"].sum() == pytest.approx(400)
    assert a["mean_money"].sum() == pytest.approx(40_000)

def test_empty_records_raise():
    with pytest.raises(ValueError, match="records"):
        inequality_series([])
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_snapshots.py tests/test_timeseries.py -v`
Expected: FAIL (`AttributeError` on `agent_money`, `ModuleNotFoundError` for `timeseries`).

- [ ] **Step 4: Implement the snapshot fields, then `timeseries.py`**

`price_dispersion` and the two price statistics must use the same definitions as `experiments/closed_economy.py` (read it; do not import from it or modify it).

The accounting identity held exactly in a 300-month diagnostic at `mobility` 0.05. One case could break it: a spender whose spending is refunded after it has migrated, so the coins leave one market and return to another with no flow recorded. If `test_inflow_minus_outflow_is_the_change_in_node_money` fails, find out whether that is the only cause and report DONE_WITH_CONCERNS with the number of months and coins involved. Do not change how flows are recorded and do not weaken the test to hide it.

- [ ] **Step 5: Verify behaviour is unchanged and run the whole suite**

Re-run the Step 1 script: the hash must be identical. Put both hashes in the report.
Run: `uv run pytest -q`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add src/econostockes/record.py src/econostockes/economy.py src/econostockes/timeseries.py tests/test_snapshots.py tests/test_timeseries.py
git commit -m "feat: monthly agent snapshots and time-series measures"
```

---

### Task 3: Explaining a potential

**Files:**
- Create: `src/econostockes/explain.py`
- Test: `tests/test_explain.py`

**Interfaces:**
- Produces:
  - `standardise_within(values: np.ndarray, groups: np.ndarray) -> np.ndarray`: subtract the group mean and divide by the group's population standard deviation; a group whose values are all equal becomes all `nan`
  - `explain(target: np.ndarray, covariates: dict[str, np.ndarray]) -> dict` returning
    `{"n": int, "spearman": {name: float}, "r2_each": {name: float}, "r2_all": float, "coefficients": {name: float}, "unusable": [names]}`

`explain` first drops every row where the target or any usable covariate is `nan`. A covariate that is entirely `nan`, or constant over the remaining rows, is listed in `unusable`, gets `nan` in `spearman`, `r2_each` and `coefficients`, and is left out of the joint fit. `r2_each[name]` is the R² of an ordinary least-squares line of the target on that covariate alone; `r2_all` and `coefficients` come from one least-squares fit on all usable covariates, each standardised to mean 0 and standard deviation 1, with an intercept. Fewer than `number of usable covariates + 2` rows raises `ValueError` naming `target`.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.explain import standardise_within, explain

def data(n=400, seed=0):
    rng = np.random.default_rng(seed)
    a, b = rng.normal(size=n), rng.normal(size=n)
    return a, b, 2 * a + 0.1 * rng.normal(size=n)

def test_standardise_within():
    v = np.array([1.0, 3.0, 10.0, 20.0, 5.0, 5.0])
    g = np.array([0, 0, 1, 1, 2, 2])
    out = standardise_within(v, g)
    assert out[:4] == pytest.approx([-1, 1, -1, 1]) and np.isnan(out[4:]).all()

def test_finds_the_covariate_that_matters():
    a, b, y = data()
    r = explain(y, {"a": a, "b": b})
    assert r["n"] == 400 and r["unusable"] == []
    assert r["r2_each"]["a"] > 0.95 and r["r2_each"]["b"] < 0.05
    assert r["spearman"]["a"] > 0.95 and abs(r["spearman"]["b"]) < 0.15
    assert r["r2_all"] >= r["r2_each"]["a"]
    assert r["coefficients"]["a"] > 10 * abs(r["coefficients"]["b"])

def test_sign_of_the_relationship():
    a, b, y = data()
    r = explain(-y, {"a": a})
    assert r["spearman"]["a"] < -0.95 and r["coefficients"]["a"] < 0

def test_constant_covariate_is_unusable_not_fatal():
    a, b, y = data()
    r = explain(y, {"a": a, "degree": np.full(400, 2.0)})
    assert r["unusable"] == ["degree"] and np.isnan(r["r2_each"]["degree"])
    assert r["r2_all"] == pytest.approx(r["r2_each"]["a"])

def test_rows_with_nan_are_dropped():
    a, b, y = data()
    a = a.copy(); a[:50] = np.nan
    assert explain(y, {"a": a, "b": b})["n"] == 350

def test_all_nan_covariate_does_not_drop_every_row():
    a, b, y = data()
    r = explain(y, {"a": a, "price": np.full(400, np.nan)})
    assert r["n"] == 400 and r["unusable"] == ["price"]

def test_too_few_rows_raises():
    with pytest.raises(ValueError, match="target"):
        explain(np.array([1.0, 2.0]), {"a": np.array([1.0, 2.0]), "b": np.array([0.0, 1.0])})

def test_length_mismatch_raises():
    with pytest.raises(ValueError, match="a"):
        explain(np.zeros(5), {"a": np.zeros(4)})
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_explain.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `explain.py`**

Spearman via `scipy.stats.spearmanr`; fits via `numpy.linalg.lstsq`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_explain.py -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/explain.py tests/test_explain.py
git commit -m "feat: explain a potential by market properties"
```

---

### Task 4: Experiments and report

**Files:**
- Create: `experiments/flow_measurement.py`, `docs/results/03-flows.md`, figures under `docs/results/figures/`
- Test: `tests/test_flow_measurement_experiment.py`

**Interfaces:**
- Consumes: `Economy`, `EconomyConfig`, `run`, `build_graph`, record constants, everything from Tasks 1 to 3.
- Produces: `run_flow_measurement(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0) -> dict`, also `uv run python experiments/flow_measurement.py [--quick] [--out results]`. Writes `flow_measurement.json` and figures; returns what it wrote.

Every run's generator is `default_rng([seed, experiment_index, run_index])`, with the graph built from the same generator before the economy. Every run discards its first 5 years. `quick=True` divides agents by 10, years by 5 (never below 2, with 1 year discarded) and seeds per setting to 2.

| Key | Runs | Stored |
|---|---|---|
| `sensitivity_sweep` | `price_sensitivity` in [0.0, 0.25, 0.5, 0.75, 1.0, 1.5] × 5 seeds; defaults otherwise; random graph; 20 years | per setting: each `price_statistics` value as `{"mean", "sd", "values"}`, plus `unemployed_share` likewise |
| `flow_structure` | defaults, random graph, 5 seeds, 30 years | per flow type (`spending`, `wages`, `migration`): `gross_share`, `net_over_gross`, `divergence_over_gross`, `circular_share`, each as `{"mean", "sd", "values"}`; `counterflow_balance` of the total likewise; `gini` and `top1_share` at the last month; `mobility_1y` and `mobility_5y`; and for seed 0 only the monthly `gini` series |
| `potential_random` | 30 nodes, `n_agents` 6000, random graph, 10 seeds, 20 years | pooled rows (one per node per seed) of `spending_potential`, `wage_potential`, `degree`, `mean_log_price`, `mean_firms`, `mean_money`, `mean_unemployed_share`, `seed`; `explain_spending` and `explain_wages` (output of `explain` on potentials and covariates each standardised within seed, covariates `degree`, `mean_log_price`, `mean_firms`); `spending_wage_potential_spearman`; `potential_spread` |
| `potential_regular` | for `ring` and `complete`: 10 nodes, defaults, 5 seeds, 20 years; and for comparison `random` with the same sizes | per graph kind: `net_over_gross` of spending and wages, `potential_spread`, `explain_spending` (same covariates; `degree` will be unusable on regular graphs) |

`net_over_gross` for a flow type is `counterflow_balance` of that type's flow; `divergence_over_gross` is `abs(divergence).sum() / 2 / flow.sum()`. `potential_spread` is the population standard deviation of the spending potential across nodes divided by the mean gross spending flow per edge (both directions summed), so it is comparable across graphs. Potentials are computed on flows summed over the measurement window.

- [ ] **Step 1: Write the failing test**

```python
import json
import pytest
from experiments.flow_measurement import run_flow_measurement

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_flow_measurement(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "flow_measurement.json").read_text()) == result
    assert set(result) == {"sensitivity_sweep", "flow_structure", "potential_random",
                           "potential_regular"}
    sweep = result["sensitivity_sweep"]
    assert [row["price_sensitivity"] for row in sweep] == [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
    for row in sweep:
        assert {"price_dispersion", "share_months_with_priceless_node",
                "log_price_lag1_autocorrelation", "unemployed_share", "settings"} <= set(row)
        assert set(row["price_dispersion"]) == {"mean", "sd", "values"}
    fs = result["flow_structure"]
    assert {"spending", "wages", "migration", "counterflow_balance", "mobility_1y",
            "mobility_5y", "gini_series_seed0", "settings"} <= set(fs)
    assert {"gross_share", "net_over_gross", "divergence_over_gross",
            "circular_share"} <= set(fs["spending"])
    pr = result["potential_random"]
    assert {"rows", "explain_spending", "explain_wages",
            "spending_wage_potential_spearman", "potential_spread", "settings"} <= set(pr)
    assert {"spending_potential", "wage_potential", "degree", "mean_log_price",
            "mean_firms", "seed"} <= set(pr["rows"][0])
    assert set(result["potential_regular"]) == {"ring", "complete", "random"}
    assert "degree" in result["potential_regular"]["ring"]["explain_spending"]["unusable"]
    assert len(list(tmp_path.glob("*.png"))) >= 3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_flow_measurement_experiment.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement the experiment**

Follow the patterns of `experiments/closed_economy.py` (Agg backend, settings recorded per run, `nan` written to JSON as `null`, a warning on stderr when a value is undefined). Figures: (1) the three price statistics against price sensitivity with seed spread; (2) for one seed of `potential_random`, the graph drawn with node colour by spending potential and node size by number of neighbours; (3) spending potential against number of neighbours, against mean log price and against mean firms, pooled and standardised within seed; (4) `potential_spread` for ring, complete and random side by side.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_flow_measurement_experiment.py -v`
Expected: PASS within the slow limit. If the quick run cannot fit in 30 seconds, reduce quick-mode sizes further and say so; do not remove settings.

- [ ] **Step 5: Run the full experiment and the whole suite**

Run in the background, since it takes several minutes: `uv run python experiments/flow_measurement.py --out results`
Run: `uv run pytest -q`
Report the experiment's wall time.

- [ ] **Step 6: Write `docs/results/03-flows.md`**

Sections:

1. **Is 0.5 calm?** The sweep table with seed spread. State plainly at which sensitivities price-less months occur and whether the stage 2a single-seed picture holds.
2. **The shape of the flow.** Gross shares, net over gross, circular shares, counter-flow balance. Say whether total flow is balanced edge by edge and whether each type alone is directional.
3. **What the spending potential follows.** The `explain` results for random graphs: how much the number of neighbours, price and number of firms each explain, alone and together, and the signs. The relationship between spending and wage potentials.
4. **Without connectivity differences.** Ring and complete against random. State the result as one of: the potential shrinks to noise; it survives and follows price or firms; or the evidence is mixed, with the numbers.
5. **How much is built in.** Shoppers choose among their own market and its neighbours, so a market with more neighbours is offered to more shoppers. Say what part of the result this accounts for by construction and what, if anything, it does not.
6. **Inequality and mobility over time.**
7. **Proposed revision of the thesis.** A short paragraph offered as a proposal for the project owner, limited to what sections 2 to 5 support, quoting the current wording from `docs/foundation.md` section 5 beside it. Do not edit `docs/foundation.md`.
8. **Open questions for stage 5.**

Copy the figures to `docs/results/figures/` with a `03-` prefix and link them.

- [ ] **Step 7: Commit**

```bash
git add experiments/flow_measurement.py tests/test_flow_measurement_experiment.py docs/results/03-flows.md docs/results/figures
git commit -m "feat: flow measurement experiments and report"
```

---

## Done when

- `uv run pytest -q` passes, slow tests included.
- The seeded fingerprint from Task 2 is unchanged.
- `docs/results/03-flows.md` exists, every number in it traces to `results/flow_measurement.json`, and section 4 states one of the three outcomes.

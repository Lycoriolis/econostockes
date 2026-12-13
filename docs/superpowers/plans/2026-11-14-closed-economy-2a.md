# Closed Economy on a Graph (Plan 2a) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A tested simulation of a closed economy where agents hire each other, produce one good and sell it in local markets on a graph, with spending, hiring and migration crossing edges.

**Architecture:** One `Economy` class holds integer-coin agent state as NumPy arrays and advances one month at a time. Market clearing is a pure function. Every month yields an immutable `MonthRecord`, including money moved across each edge by type. The model is built in layers, each checked before the next: Wright's original model on one market, then goods and prices, then the graph, then migration.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-14-closed-economy-graph-design.md` (sections 5, 7, 8, 9). Policies, section 6, are plan 2b and out of scope here.

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. No graph library.
- Run everything through `uv run`. Existing stage 1 modules (`metrics.py`, `pairing.py`, `exchange.py`, `bouchaud_mezard.py`, `yardsale.py`) are not modified.
- Money is whole coins, stored as `np.int64`. No float money anywhere.
- Total money (agents + money spent this month and not yet cleared + Wright-mode pool) is constant. Tests check it after every month.
- All randomness comes from the `rng: numpy.random.Generator` given to `Economy`. Same seed, same output.
- Wright's values: wage range 10 to 90 coins, average wage `(wage_min + wage_max) / 2` = 50, 100 coins per agent, everyone starts unemployed with equal money. One month is N activations, each choosing an agent uniformly at random.
- New defaults: `n_agents` 2000, 10 nodes, `density` 0.3, `reach` 0.5, `mobility` 0.05, `price_sensitivity` 1.0.
- No employer is its own employee; only unemployed agents can be hired; only unemployed agents migrate.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- Tests marked `@pytest.mark.slow` may take up to 30 seconds each; all others under 1 second.
- The source paper wins over this plan wherever Task 2's reading step finds a difference in Wright's rules. Differences are recorded in the module docstring and the task report.

## Review Focus

1. **A market empties through migration.** A node with no residents has employment rate 0, sells nothing, and does not crash the month.
2. **Nobody can afford to hire.** If every non-worker holds no more than the average wage, hiring simply does not happen; the month still completes.
3. **An agent with zero coins is chosen to spend.** It spends 0; no error.
4. **Money spent where there are no goods.** It is refunded to the buyers at month end, coin for coin.
5. **Revenue shares that do not divide evenly.** Remainder coins go to the largest seller (lowest agent index on a tie); nothing is lost or created.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/graph.py` | `Graph` and `build_graph`: nodes, neighbour lists, connectivity |
| `src/econostockes/market.py` | `clear_market`: price, revenue shares, rounding. Pure function |
| `src/econostockes/record.py` | `MonthRecord` and flow-type constants |
| `src/econostockes/economy.py` | `EconomyConfig`, `Economy`: state, the six activation rules, month loop |
| `experiments/closed_economy.py` | Wright anchor run, single-market goods run, default graph run |
| `docs/results/02-closed-economy.md` | Report |

---

### Task 1: Graph

**Files:**
- Create: `src/econostockes/graph.py`
- Test: `tests/test_graph.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Graph` with `n_nodes: int`, `neighbors: tuple[np.ndarray, ...]` (sorted neighbour indices per node), `edges: np.ndarray` of shape `(E, 2)` with `edges[:, 0] < edges[:, 1]`
  - `build_graph(n_nodes: int, kind: str, rng: np.random.Generator, *, density: float = 0.3) -> Graph`; `kind` is one of `"empty"`, `"ring"`, `"complete"`, `"random"`
  - `is_connected(graph: Graph) -> bool`

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph, is_connected

RNG = lambda: np.random.default_rng(0)

def test_empty_has_no_edges():
    g = build_graph(5, "empty", RNG())
    assert g.edges.shape == (0, 2) and all(len(n) == 0 for n in g.neighbors)

def test_ring():
    g = build_graph(5, "ring", RNG())
    assert len(g.edges) == 5 and all(len(n) == 2 for n in g.neighbors)

def test_complete():
    g = build_graph(6, "complete", RNG())
    assert len(g.edges) == 15 and all(len(n) == 5 for n in g.neighbors)

@pytest.mark.parametrize("density", [0.0, 0.05, 0.3, 1.0])
def test_random_is_always_connected(density):
    for seed in range(20):
        g = build_graph(10, "random", np.random.default_rng(seed), density=density)
        assert is_connected(g)

def test_neighbors_are_symmetric_and_match_edges():
    g = build_graph(10, "random", RNG())
    for a, b in g.edges:
        assert a < b and b in g.neighbors[a] and a in g.neighbors[b]
    assert sum(len(n) for n in g.neighbors) == 2 * len(g.edges)

def test_same_seed_same_graph():
    a, b = build_graph(10, "random", RNG()), build_graph(10, "random", RNG())
    assert np.array_equal(a.edges, b.edges)

def test_single_node_graph():
    for kind in ["empty", "ring", "complete", "random"]:
        g = build_graph(1, kind, RNG())
        assert g.n_nodes == 1 and len(g.edges) == 0

@pytest.mark.parametrize("kwargs,name", [
    (dict(n_nodes=0, kind="ring"), "n_nodes"),
    (dict(n_nodes=5, kind="star"), "kind"),
    (dict(n_nodes=5, kind="random", density=1.5), "density"),
    (dict(n_nodes=5, kind="random", density=float("nan")), "density"),
])
def test_bad_parameters_raise(kwargs, name):
    with pytest.raises(ValueError, match=name):
        build_graph(rng=RNG(), **kwargs)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_graph.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `graph.py`**

`"random"` draws each possible edge with probability `density`, then, while the graph is disconnected, adds one edge between a random node of the first component and a random node of another. A two-node ring has one edge.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_graph.py -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: graph of local markets"
```

---

### Task 2: Wright's model on one market

The anchor. Implements Wright's original rules exactly, with no goods and no prices, so the hiring machinery can be checked against published numbers before anything new is added.

**Files:**
- Create: `src/econostockes/record.py`, `src/econostockes/economy.py`
- Test: `tests/test_economy_wright.py`

**Interfaces:**
- Consumes: `Graph`, `build_graph` from Task 1
- Produces:
  - In `record.py`: constants `SPENDING = 0`, `WAGES = 1`, `MIGRATION = 2`; class-column constants `CAPITALISTS = 0`, `WORKERS = 1`, `UNEMPLOYED = 2`;
    `@dataclass(frozen=True) class MonthRecord` with `month: int`, `total_money: int`, `class_counts: np.ndarray` shape `(K, 3)`, `node_money: np.ndarray` shape `(K,)`, `price: np.ndarray` shape `(K,)` float, `goods_sold: np.ndarray` shape `(K,)`, `flows: np.ndarray` shape `(3, K, K)` int (money moved from row node to column node, indexed by flow type), `wage_bill: int`, `revenue: int`
  - In `economy.py`:
    `@dataclass(frozen=True) class EconomyConfig` with fields and defaults `n_agents: int = 2000`, `money_per_agent: int = 100`, `wage_min: int = 10`, `wage_max: int = 90`, `revenue_rule: str = "output"`, `reach: float = 0.5`, `mobility: float = 0.05`, `price_sensitivity: float = 1.0`; property `average_wage -> float`
    `class Economy` with `__init__(self, config: EconomyConfig, graph: Graph, rng: np.random.Generator)`, attributes `money: np.ndarray` (int64), `home: np.ndarray` (node index per agent), `employer: np.ndarray` (agent index, `-1` for none), methods `step_month(self) -> MonthRecord`, `total_money(self) -> int`, `class_of(self) -> np.ndarray` (per-agent class constant), `employees_of(self, agent: int) -> list[int]`
    `run(economy: Economy, n_months: int) -> list[MonthRecord]`

In this task only `revenue_rule="wright"` works; `"output"` raises `NotImplementedError` until Task 3. All config validation runs before that check, so a bad parameter raises `ValueError` whatever the revenue rule. Wright mode requires a one-node graph and raises `ValueError` naming `revenue_rule` otherwise. Agents are placed evenly across nodes (agent `i` at node `i % K`).

Wright's rules, as understood before the reading step, for one activation of a uniformly chosen agent `a`:

1. **Hiring.** If `a` is unemployed: choose `c` from all other non-workers with probability proportional to money. If `money[c] > average_wage`, `a` becomes `c`'s employee.
2. **Expenditure.** Choose another agent `b` uniformly; draw `m` uniformly from the whole numbers 0 to `money[b]`; move `m` from `b` to the shared pool `V`.
3. **Market sample.** If `a` is a worker or a capitalist: draw `m` uniformly from 0 to `V`; move `m` from `V` to the firm owner (`a` itself if a capitalist, else `a`'s employer).
4. **Firing.** If `a` is a capitalist: fire `max(n_employees − floor(money[a] / average_wage), 0)` employees chosen uniformly.
5. **Wages.** If `a` is a capitalist: for each employee, draw a wage uniformly from `wage_min` to `wage_max`; if `a` holds less than that, draw from 0 to `money[a]` instead; move it to the employee.

- [ ] **Step 1: Read the source and fix the rules**

Read sections 2 and 3 of Wright, "The social architecture of capitalism", arXiv:cond-mat/0401053 (HTML: https://ar5iv.labs.arxiv.org/html/cond-mat/0401053; prefer the LaTeX source from arXiv if a summarising reader paraphrases equations). Confirm or correct each of the five rules above, in particular: who the spender is in the expenditure rule, whether the hiring candidate set excludes `a`, and whether intervals include their end points. Record the rules actually implemented, with the paper's rule labels, in the `economy.py` module docstring, and list every difference from this plan in the task report. State plainly how the paper was read.

- [ ] **Step 2: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import CAPITALISTS, WORKERS, UNEMPLOYED

def wright(n=1000, seed=0):
    rng = np.random.default_rng(seed)
    cfg = EconomyConfig(n_agents=n, revenue_rule="wright")
    return Economy(cfg, build_graph(1, "empty", rng), rng)

def test_initial_state():
    e = wright()
    assert (e.money == 100).all() and (e.employer == -1).all()
    assert e.total_money() == 100_000

def test_money_conserved_every_month():
    e = wright(n=200)
    for rec in run(e, 24):
        assert rec.total_money == 20_000
    assert (e.money >= 0).all()

def test_class_structure_is_consistent():
    e = wright(n=200)
    run(e, 12)
    cls = e.class_of()
    for a in range(200):
        staff = e.employees_of(a)
        assert a not in staff
        if staff:
            assert cls[a] == CAPITALISTS and e.employer[a] == -1
        for w in staff:
            assert e.employer[w] == a and cls[w] == WORKERS and not e.employees_of(w)

def test_same_seed_same_history():
    a = [r.class_counts.tolist() for r in run(wright(n=200, seed=3), 6)]
    b = [r.class_counts.tolist() for r in run(wright(n=200, seed=3), 6)]
    assert a == b

def test_nobody_can_hire_when_everyone_is_poor():
    rng = np.random.default_rng(0)
    cfg = EconomyConfig(n_agents=50, money_per_agent=40, revenue_rule="wright")
    e = Economy(cfg, build_graph(1, "empty", rng), rng)
    recs = run(e, 3)
    assert recs[-1].class_counts[0, WORKERS] == 0 and recs[-1].total_money == 2000

def test_wright_mode_needs_one_node():
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="revenue_rule"):
        Economy(EconomyConfig(revenue_rule="wright"), build_graph(3, "ring", rng), rng)

@pytest.mark.parametrize("kwargs,name", [
    (dict(n_agents=1), "n_agents"), (dict(money_per_agent=-1), "money_per_agent"),
    (dict(wage_min=50, wage_max=40), "wage"), (dict(revenue_rule="x"), "revenue_rule"),
    (dict(reach=1.5), "reach"), (dict(mobility=float("nan")), "mobility"),
    (dict(price_sensitivity=-1.0), "price_sensitivity"),
])
def test_bad_config_raises(kwargs, name):
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match=name):
        Economy(EconomyConfig(**kwargs), build_graph(1, "empty", rng), rng)

@pytest.mark.slow
def test_class_shares_match_wright():
    # Wright reports averages of about 71.2% workers, 12.3% capitalists, 16.6% unemployed
    # over 100 years. Here: 5 years of burn-in, then 10 years averaged.
    e = wright()
    recs = run(e, 180)[60:]
    shares = np.mean([r.class_counts[0] for r in recs], axis=0) / 1000
    assert shares[WORKERS] == pytest.approx(0.712, abs=0.05)
    assert shares[CAPITALISTS] == pytest.approx(0.123, abs=0.03)
    assert shares[UNEMPLOYED] == pytest.approx(0.166, abs=0.05)
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_wright.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 4: Implement `record.py` and `economy.py` (Wright mode)**

Keep the employee lists as a per-employer Python list alongside the `employer` array, updated together in one hire function and one fire function. In Wright mode `price` is all `nan`, `goods_sold` all 0, and `flows` all 0. `wage_bill` and `revenue` are the month's totals. A 15-year run at N = 1000 must finish inside the 30-second slow-test limit; if it does not, profile before restructuring and report the timing.

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_economy_wright.py -v --durations=5`
Expected: all PASS. If `test_class_shares_match_wright` fails, do not widen the tolerances: re-check the rules against the paper, and if they are right, report DONE_WITH_CONCERNS with the measured shares.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "feat: Wright's social architecture model on one market"
```

---

### Task 3: Goods, prices and market clearing

Spec sections 5.3 (production), 5.4 and 9. Still one market.

**Files:**
- Create: `src/econostockes/market.py`
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_market.py`, `tests/test_economy_goods.py`

**Interfaces:**
- Produces: `clear_market(spent: int, goods_by_firm: dict[int, int]) -> tuple[float | None, dict[int, int]]`, returning `(price, revenue_by_firm)`. `price` is `spent / total_goods`, or `None` when `spent == 0` or there are no goods. Revenue is `floor(spent * goods / total_goods)` per firm, with the remainder coins added to the firm with the most goods (lowest index on a tie). When there are no goods, revenue is empty and the caller refunds.
- Modifies `Economy`: `revenue_rule="output"` now works. New attributes `goods: dict[int, int]` (units on sale per firm owner this month) and `last_price: np.ndarray` shape `(K,)`, starting at 1.0.

Changes to an activation in output mode, relative to Task 2:

- **Expenditure:** the spender's coins go into the node's month spending (`spent[node]`), remembered per spender so they can be refunded, instead of the pool `V`.
- **Market sample:** removed.
- **Production (new, after expenditure):** if `a` is a worker, its employer's goods increase by 1.
- **Month end:** for each node call `clear_market`; pay revenue to firm owners; if there were no goods, refund every spender exactly; if nothing was spent, goods perish. `last_price` updates only when a price exists. Goods reset to empty.

Whether the spender is the active agent or a random other agent follows what Task 2 found in the paper, so that Wright mode and output mode differ only in how revenue is decided.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_market.py
import pytest
from econostockes.market import clear_market

def test_price_and_proportional_revenue():
    price, rev = clear_market(100, {7: 30, 9: 10})
    assert price == pytest.approx(2.5) and rev == {7: 75, 9: 25}

def test_remainder_goes_to_largest_seller():
    price, rev = clear_market(10, {1: 1, 2: 1, 3: 1})
    assert sum(rev.values()) == 10 and rev == {1: 4, 2: 3, 3: 3}

def test_no_spending():
    assert clear_market(0, {1: 5}) == (None, {1: 0})

def test_no_goods():
    assert clear_market(50, {}) == (None, {})

@pytest.mark.parametrize("spent,goods", [(-1, {1: 1}), (5, {1: -2})])
def test_negative_inputs_raise(spent, goods):
    with pytest.raises(ValueError):
        clear_market(spent, goods)
```

```python
# tests/test_economy_goods.py
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import CAPITALISTS, WORKERS

def goods_economy(n=300, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(1, "empty", rng), rng)

def test_money_conserved_every_month():
    e = goods_economy()
    for rec in run(e, 36):
        assert rec.total_money == 30_000
    assert (e.money >= 0).all()

def test_price_is_spending_over_goods():
    e = goods_economy()
    for rec in run(e, 36):
        if rec.goods_sold[0] > 0 and not np.isnan(rec.price[0]):
            assert rec.price[0] == pytest.approx(rec.revenue / rec.goods_sold[0])

def test_goods_sold_bounded_by_worker_activations():
    # At most one unit per activation, and N activations per month.
    e = goods_economy()
    for rec in run(e, 12):
        assert 0 <= rec.goods_sold[0] <= 300

def test_first_month_refunds_when_nothing_is_produced():
    # Month 1 starts with everyone unemployed. Whatever is spent before any goods exist is
    # either matched by goods produced later in the month or refunded: money is never stuck.
    e = goods_economy(n=50)
    rec = e.step_month()
    assert rec.total_money == 5000 and int(e.money.sum()) == 5000

def test_classes_emerge():
    e = goods_economy(n=1000)
    rec = run(e, 60)[-1]
    assert rec.class_counts[0, WORKERS] > 300 and rec.class_counts[0, CAPITALISTS] > 10

def test_zero_money_spender_is_harmless():
    e = goods_economy(n=50, money_per_agent=0)
    rec = e.step_month()
    assert rec.total_money == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_market.py tests/test_economy_goods.py -v`
Expected: `test_market.py` FAIL with `ModuleNotFoundError`; goods tests FAIL with `NotImplementedError`.

- [ ] **Step 3: Implement `clear_market`, then output mode in `Economy`**

After `step_month` returns, all month spending has been paid out or refunded, so `total_money()` equals `money.sum()`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_market.py tests/test_economy_goods.py tests/test_economy_wright.py -v`
Expected: all PASS, Wright tests included. If `test_classes_emerge` fails, report the measured class counts as DONE_WITH_CONCERNS: the spec (section 9) says Wright's results may not survive the new revenue rule, and that would be a finding.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: goods, prices and market clearing"
```

---

### Task 4: The graph, with spending and hiring across edges

Spec sections 5.1, 5.3 (rules 1 and 3), 7, and check 3 of section 8.

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_graph.py`

**Interfaces:**
- Consumes: everything from Tasks 1 to 3.
- Modifies `Economy` in output mode on graphs with more than one node:
  - **Hiring:** candidates are non-workers (other than `a`) in `a`'s node and its neighbours; weight = money × 1 for the same node, money × `reach` for a neighbour.
  - **Spending destination:** chosen among the spender's node and its neighbours with probability proportional to `(1 / last_price[node]) ** price_sensitivity`.
  - **Goods** are on sale at the employer's node. Revenue is paid to the owner there.
  - **Flows:** `flows[SPENDING, i, j]` is money spent at node `j` by residents of node `i` and not refunded (`i ≠ j` only; the diagonal stays 0). `flows[WAGES, i, j]` is wages paid by employers living in `i` to workers living in `j`, `i ≠ j`.
  - `class_counts[k]` and `node_money[k]` count residents of node `k`.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import SPENDING, WAGES, MIGRATION

def economy(kind, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    cfg = EconomyConfig(n_agents=n, mobility=0.0, **kw)
    return Economy(cfg, build_graph(k, kind, rng), rng)

def test_agents_are_spread_evenly():
    e = economy("ring")
    assert np.bincount(e.home, minlength=4).tolist() == [100, 100, 100, 100]

def test_money_conserved_on_a_graph():
    e = economy("complete")
    for rec in run(e, 24):
        assert rec.total_money == 40_000
        assert rec.node_money.sum() == 40_000

def test_no_edges_means_isolated_markets():
    e = economy("empty")
    for rec in run(e, 24):
        assert rec.flows.sum() == 0
        assert rec.node_money.tolist() == [10_000] * 4
    for a in range(400):
        if e.employer[a] >= 0:
            assert e.home[e.employer[a]] == e.home[a]

def test_reach_zero_keeps_jobs_local():
    e = economy("complete", reach=0.0)
    recs = run(e, 24)
    assert sum(r.flows[WAGES].sum() for r in recs) == 0
    assert all(e.home[e.employer[a]] == e.home[a] for a in range(400) if e.employer[a] >= 0)

def test_edges_carry_spending_and_wages():
    e = economy("complete")
    recs = run(e, 24)
    assert sum(r.flows[SPENDING].sum() for r in recs) > 0
    assert sum(r.flows[WAGES].sum() for r in recs) > 0
    assert all(r.flows[MIGRATION].sum() == 0 for r in recs)
    assert all(np.trace(r.flows[t]) == 0 for r in recs for t in (SPENDING, WAGES))

def test_flows_only_along_edges():
    e = economy("ring", k=6, n=600)
    adj = np.zeros((6, 6), dtype=bool)
    for a, b in e.graph.edges:
        adj[a, b] = adj[b, a] = True
    for rec in run(e, 12):
        assert rec.flows[:, ~adj].sum() == 0

def test_price_sensitivity_steers_spending_to_the_cheap_market():
    e = economy("complete", k=2, n=200, price_sensitivity=8.0)
    e.last_price[:] = [1.0, 100.0]
    rec = e.step_month()
    assert rec.flows[SPENDING, 1, 0] > 5 * max(rec.flows[SPENDING, 0, 1], 1)
```

`Economy` gains a public `graph` attribute.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_graph.py -v`
Expected: FAIL (assertion errors or `AttributeError`).

- [ ] **Step 3: Implement the graph-aware rules and flow recording**

Record a spending flow only when the market it went to actually cleared; refunded spending is not a flow.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_economy_graph.py tests/test_economy_goods.py tests/test_economy_wright.py -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: spending and hiring across graph edges"
```

---

### Task 5: Migration

Spec section 5.3, rule 2.

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_migration.py`

**Interfaces:**
- Modifies `Economy`: after the hiring rule, if `a` is still unemployed, then with probability `mobility` it picks one neighbour node uniformly and moves there if that node's attractiveness is strictly higher than its own. Attractiveness of node `k` = (workers + capitalists living in `k`) ÷ (residents of `k`) ÷ `last_price[k]`, and 0 for a node with no residents. `flows[MIGRATION, i, j]` adds the mover's money.
- New public method `attractiveness(self) -> np.ndarray` of shape `(K,)`.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.record import MIGRATION, UNEMPLOYED

def economy(kind="complete", k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, kind, rng), rng)

def test_mobility_zero_means_nobody_moves():
    e = economy(mobility=0.0)
    home = e.home.copy()
    recs = run(e, 12)
    assert np.array_equal(e.home, home) and all(r.flows[MIGRATION].sum() == 0 for r in recs)

def test_people_move_and_money_is_conserved():
    e = economy(mobility=0.5)
    home = e.home.copy()
    recs = run(e, 24)
    assert (e.home != home).any()
    assert all(r.total_money == 40_000 and r.node_money.sum() == 40_000 for r in recs)
    assert all(r.class_counts.sum() == 400 for r in recs)

def test_workers_stay_within_reach_of_their_employer():
    # Only the unemployed move, so a worker always lives in its employer's node or a neighbour.
    e = economy(kind="ring", k=6, n=600, mobility=1.0)
    run(e, 12)
    for a in range(600):
        if e.employer[a] >= 0:
            boss = e.employer[a]
            assert e.home[boss] == e.home[a] or e.home[a] in e.graph.neighbors[e.home[boss]]

def test_attractiveness_of_empty_node_is_zero():
    e = economy(k=3, n=30, mobility=0.0)
    e.home[:] = 0
    assert e.attractiveness()[1] == 0 and e.attractiveness()[2] == 0

def test_emptied_market_does_not_crash():
    e = economy(k=3, n=30, mobility=0.5)
    e.home[:] = 0
    recs = run(e, 12)
    assert all(r.total_money == 3000 for r in recs)

def test_no_migration_without_edges():
    e = economy(kind="empty", mobility=1.0)
    home = e.home.copy()
    run(e, 6)
    assert np.array_equal(e.home, home)

def test_movers_go_toward_the_cheaper_market():
    e = economy(k=2, n=200, mobility=1.0, reach=0.0, price_sensitivity=0.0)
    e.last_price[:] = [1.0, 50.0]
    rec = e.step_month()
    assert rec.flows[MIGRATION, 1, 0] >= rec.flows[MIGRATION, 0, 1]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_migration.py -v`
Expected: FAIL (`AttributeError` on `attractiveness`, assertion errors).

- [ ] **Step 3: Implement migration and `attractiveness`**

A worker hired across an edge always lives in its employer's node or a neighbour of it, because only the unemployed move. Keep per-node resident and class counts incrementally if recomputing them per activation is too slow; report the timing of a 60-month default run (N = 2000, K = 10).

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q --durations=8`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: migration of the unemployed between markets"
```

---

### Task 6: Experiment and report

**Files:**
- Create: `experiments/closed_economy.py`, `docs/results/02-closed-economy.md`
- Test: `tests/test_closed_economy_experiment.py`

**Interfaces:**
- Consumes: `Economy`, `EconomyConfig`, `run`, `build_graph`, record constants, and `gini`, `top_share`, `hill_exponent`, `rank_mobility` from `metrics.py`.
- Produces: `run_closed_economy(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0) -> dict`, also `uv run python experiments/closed_economy.py [--quick] [--out results]`. Writes `closed_economy.json` and figures into `out_dir`; returns what it wrote.

Three runs, each with its settings recorded in the JSON:

| Key | Settings | Reported |
|---|---|---|
| `wright_anchor` | N = 1000, one node, `revenue_rule="wright"`, 100 years, first 5 discarded | mean class shares, wage share of income (`wage_bill / (wage_bill + revenue)`), Gini, top-1% share, Hill exponent of the top 10% |
| `single_market_goods` | same but `revenue_rule="output"` | the same, plus mean and standard deviation of monthly price |
| `graph_default` | plan defaults (N = 2000, K = 10, random graph), 50 years, first 5 discarded | the same per node and overall; price dispersion across nodes (standard deviation ÷ mean, averaged over months); total flow by type as a share of total spending; net migration per node; rank mobility over the last 5 years |

Each run also repeats with seeds `seed+1` and `seed+2` for the class shares only, stored as `class_shares_by_seed`, so the report can state a spread. `quick=True` divides agents and years by 10.

- [ ] **Step 1: Write the failing test**

```python
import json
import pytest
from experiments.closed_economy import run_closed_economy

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_closed_economy(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "closed_economy.json").read_text()) == result
    assert set(result) == {"wright_anchor", "single_market_goods", "graph_default"}
    for run_ in result.values():
        assert {"settings", "class_shares", "class_shares_by_seed", "gini", "wage_share"} <= set(run_)
        assert len(run_["class_shares_by_seed"]) == 3
    assert {"price_dispersion", "flow_shares", "net_migration"} <= set(result["graph_default"])
    assert len(list(tmp_path.glob("*.png"))) >= 3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_closed_economy_experiment.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `run_closed_economy` and the command-line entry point**

Figures (Matplotlib `Agg`): class shares over time for the three runs; wealth distribution on log–log axes for the three runs; for the graph run, a node-link drawing with node size by money and edge width by total flow. Undefined metrics are stored as `null` with a warning to stderr naming the metric and the run.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_closed_economy_experiment.py -v`
Expected: PASS.

- [ ] **Step 5: Run the full experiment and the whole suite**

Run: `uv run python experiments/closed_economy.py --out results` (report the wall time)
Run: `uv run pytest -q`
Expected: `results/closed_economy.json` and figures exist; all tests PASS.

- [ ] **Step 6: Write `docs/results/02-closed-economy.md`**

Same rules as `docs/results/01-baselines.md`: every number traces to `results/closed_economy.json`; reasons are labelled as likely reasons; N, months and seeds stated for every run. Sections:

1. **Wright anchor.** Table: quantity, Wright's published value, measured, spread over three seeds. Published values: workers 71.2%, capitalists 12.3%, unemployed 16.6%, wage share about 0.55, upper wealth tail exponent 1.3.
2. **What goods and prices change.** The single-market goods run against the anchor, quantity by quantity. Say plainly whether the classes and the wealth tail survive the new revenue rule (spec section 9).
3. **The graph.** Per-node outcomes, price dispersion, which flow type dominates, where people moved.
4. **What Task 2's reading step found**, including how the paper was read and every difference from this plan.
5. **Open questions for stage 4**, limited to what these numbers raise.

Copy the figures to `docs/results/figures/` and link them.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "feat: closed-economy experiment and results report"
```

---

## Done when

- `uv run pytest -q` passes, slow tests included.
- `docs/results/02-closed-economy.md` exists and every number in it traces to `results/closed_economy.json`.
- The report states whether the Wright anchor reproduced, with measured numbers either way.

Next: plan 2b, taxes, welfare and inheritance with one treasury.

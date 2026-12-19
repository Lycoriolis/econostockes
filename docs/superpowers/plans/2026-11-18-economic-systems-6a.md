# Economic Systems (Plan 6a): Firm Types and Presets — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One tunable `SystemConfig` with fourteen core parameters, under which a firm can be capitalist, a worker cooperative or state-owned, with presets for capitalism, cooperatives, state ownership and a mixed economy, plus firm-level measures for the stage 6 experiments.

**Architecture:** A firm stays identified by its head agent (the founder of a capitalist firm or co-op, the manager of a state firm), so staff lists, goods and clearing keep their shape. New per-agent arrays hold each head's firm type and, for co-ops and state firms, the firm's own cash. Each rule (hiring, production, firing, wages, month end) branches on the firm type. With the default `SystemConfig`, every branch takes today's path and every seeded result is bit-identical.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-18-economic-systems-design.md`. Evidence for every value: `docs/reports/Economic system parameters for ABM.md`. The experiments (spec section 5) are plan 6b, written after this one has run.

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. Run everything through `uv run`.
- **Default system means nothing changes.** With `system=None` or `SystemConfig()`, every seeded result is bit-identical to today, including the random stream. The seeded-regression test in `tests/test_snapshots.py` passes unmodified. A rule for a firm type that does not exist consumes no random draw.
- Money is whole coins, `np.int64`. Total money (agents + firm cash + month spending not yet cleared + Wright's pool + treasury) is constant. Firm cash never goes negative; no agent's money goes negative.
- All randomness comes from the economy's `rng`.
- Firm types and policy work together: every stage 2b lever applies to every firm type.
- Not modified: stage 1 modules, `graph.py`, `market.py`, `flows.py`, `explain.py`, `response.py`, `shocks.py`, `timeseries.py`, all experiments and their tests, all result documents, `docs/foundation.md`, `docs/roadmap.md`. `policy.py` may gain only the mixed-economy preset constant. Existing tests change only where they hand-build a `MonthRecord`.
- Model defaults unchanged: `n_agents` 2000, 10 nodes, `density` 0.3, `reach` 0.5, `mobility` 0.05, `price_sensitivity` 0.5.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- Tests marked `@pytest.mark.slow` may take up to 30 seconds each; all others under 1 second, with margin (mark anything above about 0.6 s).
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer.

## Review Focus

1. **A co-op or state firm whose cash cannot cover what it owes.** Pay falls to what there is (co-op) or a bailout is drawn (state); cash never goes negative and no coin is created.
2. **A firm that ends while holding cash.** A co-op's reserve and a state firm's cash go to the treasury; the total is unchanged.
3. **A head who dies** (stage 2b inheritance). The heir keeps the slot, the firm type and the firm cash; nothing else changes.
4. **An empty treasury asked for a bailout.** The bailout covers what the treasury holds, possibly nothing; no coin is created.
5. **Rounding of output under returns to scale.** Fractional output carries over inside the firm from month to month; it is never lost or created, and at `scale_exponent = 1` with productivity 1 the integer path is used unchanged.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/system.py` | `SystemConfig`, firm-type constants, the four presets, pure helper functions |
| `src/econostockes/policy.py` (modify) | `MIXED_ECONOMY_POLICY` constant only |
| `src/econostockes/record.py` (modify) | New per-agent and per-firm record fields |
| `src/econostockes/economy.py` (modify) | Firm types, firm cash, the rules for each type |
| `src/econostockes/firms.py` | Firm-level measures from records |

---

### Task 1: SystemConfig, presets and firm-type bookkeeping

**Files:**
- Create: `src/econostockes/system.py`
- Modify: `src/econostockes/policy.py`, `src/econostockes/record.py`, `src/econostockes/economy.py`, the `MonthRecord` helpers in existing tests
- Test: `tests/test_system.py`, `tests/test_economy_firm_types.py`

**Interfaces:**
- In `system.py`:
  - Constants `NO_FIRM = -1`, `CAPITALIST = 0`, `COOPERATIVE = 1`, `STATE = 2`
  - `@dataclass(frozen=True) class SystemConfig` with fields and defaults: `firm_type_weights: tuple[float, float, float] = (1.0, 0.0, 0.0)`, `state_payout_rate: float = 0.8`, `coop_retention_rate: float = 0.2`, `hire_rule: str = "cash"` (or `"marginal_revenue"`), `coop_admission: str = "open"` (or `"ward"`), `state_wage_premium: float = 0.10`, `excess_employment: float = 0.2`, `bailout_prob: float = 0.95`, `coop_exit_patience: int = 6`, `coop_income_floor: float = 0.5`, `scale_exponent: float = 1.0`, `state_productivity: float = 0.8`, `coop_productivity: float = 1.0`. Property `is_default -> bool`: true when weights are `(1, 0, 0)`, `hire_rule == "cash"` and `scale_exponent == 1.0` (the other fields only act on co-ops and state firms).
  - Validation: weights non-negative, finite, summing to 1 within 1e-9; rates in [0, 1]; premium in [0, 1]; excess employment in [0, 1]; patience a whole number ≥ 1; floor in [0, 1]; scale exponent in [0.5, 2]; productivities in (0, 2]; the two string fields from their sets.
  - `SYSTEMS: dict[str, SystemConfig]` with keys `"capitalism"` (`SystemConfig()`), `"cooperative"` (weights `(0, 1, 0)`), `"state"` (weights `(0, 0, 1)`), `"mixed"` (weights `(0.95, 0, 0.05)`).
  - `output_units(n: int, scale_exponent: float, productivity: float) -> float`: `productivity * n ** scale_exponent` for `n ≥ 1`, 0 for `n == 0`.
- In `policy.py`: `MIXED_ECONOMY_POLICY = PolicyConfig(income_tax_rate=0.3, welfare_target="unemployed")`.
- `Economy.__init__(self, config, graph, rng, policy=None, system: SystemConfig | None = None)`; attributes `system` (a default one when `None`), `firm_type: np.ndarray` `(N,)` int64 (all `NO_FIRM`), `firm_cash: np.ndarray` `(N,)` int64 (all 0). `total_money()` adds `firm_cash.sum()`. A non-default system with `revenue_rule="wright"` raises `ValueError` naming `system`.
- Founding: in the hiring rule, when the drawn employer `c` would hire `a` and `c` has no staff yet, `c` founds a firm. Its type is drawn from `firm_type_weights` with one `rng.random()` call, **only if the weights are not `(1, 0, 0)`**; otherwise it is `CAPITALIST` with no draw. `_hire` keeps `firm_type[c]`; `_fire` sets `firm_type[c] = NO_FIRM` when the last staff member goes. (Tasks 3 and 4 add what co-ops and state firms do differently; in this task every type behaves like a capitalist firm.)
- `MonthRecord` gains: `agent_firm: np.ndarray` `(N,)` (the head of the firm the agent works in or heads, `-1` otherwise), `firm_type: np.ndarray` `(N,)` (per head; `NO_FIRM` for non-heads), `firm_cash: np.ndarray` `(N,)`, `firm_sold: np.ndarray` `(N,)` (goods each head sold this month), `agent_member_income: np.ndarray` `(N,)` (co-op distributions received this month; zeros until Task 3), `bailouts: int` (coins the treasury paid to state firms this month; 0 until Task 4).

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_system.py
import pytest
from econostockes.system import (SystemConfig, SYSTEMS, CAPITALIST, COOPERATIVE, STATE, NO_FIRM,
                                 output_units)
from econostockes.policy import MIXED_ECONOMY_POLICY

def test_default_is_today():
    s = SystemConfig()
    assert s.is_default and s.firm_type_weights == (1.0, 0.0, 0.0)
    assert not SystemConfig(hire_rule="marginal_revenue").is_default
    assert not SystemConfig(scale_exponent=1.1).is_default
    assert SystemConfig(bailout_prob=0.1).is_default     # acts only on state firms

def test_presets():
    assert set(SYSTEMS) == {"capitalism", "cooperative", "state", "mixed"}
    assert SYSTEMS["capitalism"] == SystemConfig()
    assert SYSTEMS["cooperative"].firm_type_weights == (0.0, 1.0, 0.0)
    assert SYSTEMS["state"].firm_type_weights == (0.0, 0.0, 1.0)
    assert SYSTEMS["mixed"].firm_type_weights == (0.95, 0.0, 0.05)
    assert MIXED_ECONOMY_POLICY.income_tax_rate == 0.3
    assert MIXED_ECONOMY_POLICY.welfare_target == "unemployed"
    assert (NO_FIRM, CAPITALIST, COOPERATIVE, STATE) == (-1, 0, 1, 2)

def test_output_units():
    assert output_units(0, 1.2, 1.0) == 0
    assert output_units(1, 1.2, 1.0) == pytest.approx(1.0)
    assert output_units(10, 1.0, 0.8) == pytest.approx(8.0)
    assert output_units(4, 1.5, 1.0) == pytest.approx(8.0)

@pytest.mark.parametrize("kwargs,name", [
    (dict(firm_type_weights=(0.5, 0.4, 0.0)), "firm_type_weights"),
    (dict(firm_type_weights=(1.2, -0.2, 0.0)), "firm_type_weights"),
    (dict(firm_type_weights=(float("nan"), 0.5, 0.5)), "firm_type_weights"),
    (dict(state_payout_rate=1.5), "state_payout_rate"),
    (dict(coop_retention_rate=-0.1), "coop_retention_rate"),
    (dict(hire_rule="greedy"), "hire_rule"),
    (dict(coop_admission="vote"), "coop_admission"),
    (dict(state_wage_premium=float("nan")), "state_wage_premium"),
    (dict(excess_employment=2.0), "excess_employment"),
    (dict(bailout_prob=-0.5), "bailout_prob"),
    (dict(coop_exit_patience=0), "coop_exit_patience"),
    (dict(coop_income_floor=1.5), "coop_income_floor"),
    (dict(scale_exponent=3.0), "scale_exponent"),
    (dict(state_productivity=0.0), "state_productivity"),
    (dict(coop_productivity=float("nan")), "coop_productivity"),
])
def test_bad_system_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        SystemConfig(**kwargs)
```

```python
# tests/test_economy_firm_types.py
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.system import SystemConfig, SYSTEMS, CAPITALIST, COOPERATIVE, STATE, NO_FIRM

def economy(system=None, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng,
                   system=system)

def history(e, months=24):
    recs = run(e, months)
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_default_system_equals_no_system():
    assert history(economy()) == history(economy(SystemConfig()))

def test_capitalist_firms_are_marked():
    e = economy()
    rec = run(e, 12)[-1]
    heads = [a for a in range(400) if e.employees_of(a)]
    assert heads and all(e.firm_type[h] == CAPITALIST for h in heads)
    assert all(e.firm_type[a] == NO_FIRM for a in range(400) if not e.employees_of(a))
    for a in range(400):
        expected = a if e.employees_of(a) else int(e.employer[a])
        assert rec.agent_firm[a] == expected
    assert rec.firm_cash.sum() == 0 and rec.agent_member_income.sum() == 0 and rec.bailouts == 0

def test_firm_sold_matches_goods_sold():
    e = economy()
    for rec in run(e, 12):
        assert rec.firm_sold.sum() == rec.goods_sold.sum()
        assert (rec.firm_sold[rec.firm_type == NO_FIRM] == 0).all()

@pytest.mark.parametrize("weights,expected", [((0, 1, 0), COOPERATIVE), ((0, 0, 1), STATE)])
def test_new_firms_take_the_drawn_type(weights, expected):
    e = economy(SystemConfig(firm_type_weights=weights))
    run(e, 6)
    heads = [a for a in range(400) if e.employees_of(a)]
    assert heads and all(e.firm_type[h] == expected for h in heads)

def test_mixed_weights_give_a_mix():
    e = economy(SYSTEMS["mixed"], n=2000, k=10)
    run(e, 24)
    types = [int(e.firm_type[a]) for a in range(2000) if e.employees_of(a)]
    assert types.count(CAPITALIST) > types.count(STATE) > 0

def test_total_money_includes_firm_cash():
    e = economy()
    e.firm_cash[3] = 50
    assert e.total_money() == 40_000 + 50

def test_non_default_system_rejected_in_wright_mode():
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="system"):
        Economy(EconomyConfig(n_agents=100, revenue_rule="wright"), build_graph(1, "empty", rng),
                rng, system=SYSTEMS["cooperative"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_system.py tests/test_economy_firm_types.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `system.py`, the policy constant, the record fields and the bookkeeping**

`firm_sold` is filled at clearing from the units each head sold. Update every hand-built `MonthRecord` in existing tests for the new fields only.

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS, seeded-regression test unmodified.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/system.py src/econostockes/policy.py src/econostockes/record.py src/econostockes/economy.py tests/test_system.py tests/test_economy_firm_types.py tests
git commit -m "feat: system configuration, presets and firm types"
```

---

### Task 2: Returns to scale, productivity and the marginal-revenue hiring rule

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_technology.py`

**Interfaces:**
- **Production.** When a worker of firm `h` is activated, the firm's output accumulator gains `output_units(n, ρ, A) / n`, where `n` is the firm's staff (plus the head for a co-op, from Task 3), `ρ` the scale exponent and `A` the type's productivity (1 for capitalist, `coop_productivity`, `state_productivity`). Whole units move to `goods[h]`; the fraction stays in a per-firm carry `firm_carry: np.ndarray` (float, `(N,)`), which is reset when the firm ends. **When `ρ == 1` and `A == 1`, the existing integer path (one unit per activation) runs unchanged and the carry is untouched.**
- **Marginal-revenue hiring** (`hire_rule="marginal_revenue"`, capitalist firms only). In addition to today's cash condition, a firm with `n` staff hires only if `last_price[home] * (1 - s) * (output_units(n + 1, ρ, A) - output_units(n, ρ, A)) > average_wage`, where `s` is the firm's share of goods sold at its home market last month (0 if it sold nothing or the market had no sales). A founding hire (n = 0) is always allowed if the cash condition holds.
- New attribute `firm_share_last: np.ndarray` `(N,)` float, updated at clearing.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.system import SystemConfig

def economy(system=None, k=1, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "empty", rng), rng,
                   system=system)

def test_constant_returns_unchanged():
    a, b = economy(seed=3), economy(SystemConfig(scale_exponent=1.0), seed=3)
    ra, rb = run(a, 12), run(b, 12)
    assert [r.goods_sold.tolist() for r in ra] == [r.goods_sold.tolist() for r in rb]
    assert (b.firm_carry == 0).all()

def test_increasing_returns_raise_output_per_worker():
    flat, rising = economy(seed=1), economy(SystemConfig(scale_exponent=1.2), seed=1)
    per_worker = lambda recs: (sum(int(r.goods_sold.sum()) for r in recs)
                               / sum(int(r.class_counts[:, 1].sum()) for r in recs))
    assert per_worker(run(rising, 24)) > 1.05 * per_worker(run(flat, 24))

def test_output_carry_is_conserved():
    e = economy(SystemConfig(scale_exponent=0.9), seed=2)
    recs = run(e, 24)
    assert all(r.total_money == 40_000 for r in recs)
    assert ((e.firm_carry >= 0) & (e.firm_carry < 1)).all()

def test_marginal_revenue_rule_caps_firm_share():
    cash = economy(SystemConfig(scale_exponent=1.3), n=600, seed=4)
    mr = economy(SystemConfig(scale_exponent=1.3, hire_rule="marginal_revenue"), n=600, seed=4)
    top = lambda e: max(len(e.employees_of(a)) for a in range(600))
    run(cash, 60); run(mr, 60)
    assert top(mr) < top(cash)

def test_marginal_revenue_never_exceeds_cash_rule_hiring():
    # The rule only adds a condition; with constant returns firms are never larger than under cash.
    cash = economy(n=600, seed=5)
    mr = economy(SystemConfig(hire_rule="marginal_revenue"), n=600, seed=5)
    run(cash, 1); run(mr, 1)
    assert sum(len(mr.employees_of(a)) for a in range(600)) <= \
        sum(len(cash.employees_of(a)) for a in range(600))
```

`test_marginal_revenue_never_exceeds_cash_rule_hiring` compares one month only, while both runs still share their random stream up to the first hire the rule refuses.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_technology.py -v`
Expected: FAIL (`AttributeError` on `firm_carry`, assertion errors).

- [ ] **Step 3: Implement production with carry, `firm_share_last` and the hiring rule**

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS, seeded-regression test unmodified.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_technology.py
git commit -m "feat: returns to scale and marginal-revenue hiring"
```

---

### Task 3: Worker cooperatives

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_coop.py`

**Interfaces** (all for firms with `firm_type == COOPERATIVE`; the head is a member):
- **Admission.** An unemployed `a` that draws a co-op head `c` joins under `coop_admission="open"` with no cash condition. Under `"ward"`, `a` joins only if `last_price[home] * (1 - s) * (output_units(n + 1) - output_units(n))` exceeds last month's income per member (with `n` members including the head; a founding join is always allowed).
- **Production.** The head also produces when activated, so a co-op of `n` members has `n` producers; members are the staff plus the head.
- **Revenue** at clearing goes to `firm_cash[c]`, not to the head's money. Profit tax (stage 2b) is not applied to co-op revenue; members' distributions are taxed instead, at the income-tax rate, booked as wage tax at the co-op's market.
- **No firing and no wage payment** during the month.
- **Month-end distribution** (after clearing, before wealth tax): with `R` this month's revenue, retain `floor(coop_retention_rate * max(R, 0))` in `firm_cash`; the rest is distributable. If distributable per member falls below `coop_income_floor * average_wage`, draw from the remaining `firm_cash` up to that floor. Split the distributable amount equally among members in whole coins; the remainder stays in `firm_cash`. Each member's share is recorded in `agent_member_income`.
- **Dissolution.** A co-op whose per-member distribution is below the floor while its `firm_cash` is 0 for `coop_exit_patience` consecutive months dissolves: every member becomes unemployed, `firm_type` becomes `NO_FIRM`, any `firm_cash` and carry go to the treasury (asset lock).
- **Migration and classes:** members have an employer, so they never migrate; class counts are unchanged (head counts as capitalist, members as workers) and the record's `firm_type` tells them apart.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig
from econostockes.system import SystemConfig, SYSTEMS, COOPERATIVE, NO_FIRM

COOP = SYSTEMS["cooperative"]

def economy(system=COOP, k=4, n=400, seed=0, policy=None, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng,
                   policy, system=system)

def test_money_is_conserved_and_never_negative():
    e = economy(mobility=0.3)
    for rec in run(e, 36):
        assert rec.total_money == 40_000
    assert (e.money >= 0).all() and (e.firm_cash >= 0).all()

def test_coops_form_and_members_are_paid_by_distribution():
    e = economy(n=1000, k=4)
    recs = run(e, 36)
    assert any(r.agent_member_income.sum() > 0 for r in recs)
    assert all(r.wage_bill == 0 for r in recs)
    heads = [a for a in range(1000) if e.firm_type[a] == COOPERATIVE]
    assert len(heads) > 5

def test_distribution_is_equal_within_a_coop():
    e = economy(n=1000, k=1)
    rec = run(e, 24)[-1]
    for h in np.flatnonzero(rec.firm_type == COOPERATIVE):
        members = np.flatnonzero(rec.agent_firm == h)
        shares = rec.agent_member_income[members]
        assert shares.max() - shares.min() == 0

def test_reserve_is_kept():
    e = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_retention_rate=0.5), n=1000, k=1)
    run(e, 24)
    assert e.firm_cash.sum() > 0

def test_coops_never_fire():
    e = economy(n=1000, k=1)
    run(e, 12)
    members = {a: int(e.employer[a]) for a in range(1000) if e.employer[a] >= 0}
    e.step_month()
    still = [a for a, h in members.items() if e.firm_type[h] == COOPERATIVE]
    assert all(e.employer[a] == members[a] for a in still)

def test_dissolution_returns_the_reserve_to_the_treasury():
    e = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_exit_patience=1,
                             coop_income_floor=1.0), n=300, k=1)
    run(e, 12)
    before = e.total_money()
    recs = run(e, 12)
    assert all(r.total_money == before for r in recs)
    assert any(r.treasury > 0 for r in recs) or (e.firm_type == NO_FIRM).all()

def test_ward_admission_keeps_coops_smaller_than_open():
    open_ = economy(n=1000, k=1, seed=2)
    ward = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_admission="ward"), n=1000, k=1, seed=2)
    run(open_, 36); run(ward, 36)
    size = lambda e: np.mean([len(e.employees_of(a)) + 1 for a in range(1000)
                              if e.firm_type[a] == COOPERATIVE] or [0])
    assert size(ward) < size(open_)

def test_distributions_are_taxed():
    from econostockes.policy import WAGE_TAX, PROFIT_TAX
    e = economy(policy=PolicyConfig(income_tax_rate=0.2), k=6, n=600, mobility=0.3)
    recs = run(e, 36)
    assert all(r.total_money == 60_000 for r in recs)
    assert sum(int(r.taxes[WAGE_TAX].sum()) for r in recs) > 0
    assert all(r.taxes[PROFIT_TAX].sum() == 0 for r in recs)    # co-op revenue is not profit-taxed
```

Firm cash belongs to no person, so the per-market identity of stage 2b (which counts only agents' money) does not hold once co-ops or state firms exist; money conservation is the invariant here. Say so in the docstring of `MonthRecord.node_money`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_coop.py -v`
Expected: FAIL (assertion errors).

- [ ] **Step 3: Implement the co-op rules**

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS, seeded-regression test unmodified.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_coop.py
git commit -m "feat: worker cooperatives"
```

---

### Task 4: State firms

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_state.py`

**Interfaces** (all for firms with `firm_type == STATE`):
- **Founding.** When the drawn type is `STATE`, the manager is drawn uniformly (one `rng.integers` call) among agents with no employer and no staff, instead of the wealth-weighted candidate; the founding hire happens with no cash condition.
- **Revenue** at clearing goes to `firm_cash[c]`.
- **Wages.** Each employee is paid the fixed state wage `round((1 + state_wage_premium) * average_wage)` from `firm_cash`, with no random draw. If `firm_cash` is short, a bailout is drawn once per short month per firm (one `rng.random()`): with probability `bailout_prob` the treasury tops up the shortfall, up to what it holds, recorded in `bailouts`. Any wage still unpaid is paid at what cash remains (possibly 0).
- **Hiring and firing.** A state firm with `n` employees hires while `n + 1 <= (1 + excess_employment) * floor(firm_cash / state_wage)`, except the founding hire. If, after the wage payment, `n > (1 + excess_employment) * floor(firm_cash / state_wage)` and the month's bailout draw failed, it fires uniformly chosen staff down to that number.
- **Payout.** At month end, after clearing, a state firm with positive surplus this month (revenue minus wages paid) sends `floor(state_payout_rate * surplus)` from `firm_cash` to the treasury.
- **Treasury.** The stage 2b welfare step now also runs when the treasury holds money (not only when a policy is active), paying to the policy's welfare target (default: everyone). With a default system and no policy the treasury is always 0, so the default path is unchanged.
- **End of a firm.** When its last employee goes, `firm_cash` and carry go to the treasury.
- Profit tax does not apply to state firms (their surplus already goes to the treasury); wage tax applies as usual.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.system import SystemConfig, SYSTEMS, STATE, NO_FIRM

STATE_SYS = SYSTEMS["state"]

def economy(system=STATE_SYS, k=4, n=400, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng,
                   system=system)

def test_money_is_conserved_and_never_negative():
    e = economy(mobility=0.3)
    for rec in run(e, 36):
        assert rec.total_money == 40_000
    assert (e.money >= 0).all() and (e.firm_cash >= 0).all() and e.treasury >= 0

def test_state_firms_form_and_pay_a_fixed_wage():
    e = economy(n=1000)
    recs = run(e, 24)
    heads = [a for a in range(1000) if e.firm_type[a] == STATE]
    assert len(heads) > 5
    wage = round(1.1 * 50)
    paid = recs[-1].agent_wage_income[recs[-1].agent_wage_income > 0]
    assert (paid <= wage).all() and np.median(paid) % wage == 0

def test_profits_reach_the_treasury_and_are_paid_out():
    e = economy(n=1000)
    recs = run(e, 24)
    assert sum(int(r.welfare.sum()) for r in recs) > 0

def test_bailouts_happen_and_keep_firms_alive():
    soft = economy(SystemConfig(firm_type_weights=(0, 0, 1), bailout_prob=1.0), n=1000, seed=3)
    hard = economy(SystemConfig(firm_type_weights=(0, 0, 1), bailout_prob=0.0), n=1000, seed=3)
    rs, rh = run(soft, 48), run(hard, 48)
    assert sum(r.bailouts for r in rs) > 0 and sum(r.bailouts for r in rh) == 0
    firms = lambda e: sum(1 for a in range(1000) if e.firm_type[a] == STATE)
    assert firms(soft) >= firms(hard)

def test_overstaffing():
    lean = economy(SystemConfig(firm_type_weights=(0, 0, 1), excess_employment=0.0), n=1000, seed=4)
    fat = economy(SystemConfig(firm_type_weights=(0, 0, 1), excess_employment=0.4), n=1000, seed=4)
    run(lean, 36); run(fat, 36)
    staff = lambda e: sum(len(e.employees_of(a)) for a in range(1000) if e.firm_type[a] == STATE)
    assert staff(fat) > staff(lean)

def test_managers_are_not_chosen_by_wealth():
    e = economy(n=1000, seed=5)
    run(e, 24)
    heads = [a for a in range(1000) if e.firm_type[a] == STATE]
    assert np.mean(e.money[heads]) < 3 * np.mean(e.money)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_state.py -v`
Expected: FAIL (assertion errors).

- [ ] **Step 3: Implement the state-firm rules**

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS, seeded-regression test unmodified.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_state.py
git commit -m "feat: state firms with soft budget constraint"
```

---

### Task 4b: The project owner's four decisions

Added 2026-11-18 after Tasks 3 and 4 (spec section 3, "Decisions after the first build").

**Files:**
- Modify: `src/econostockes/system.py`, `src/econostockes/economy.py`
- Test: additions to `tests/test_system.py`, `tests/test_economy_state.py`, `tests/test_economy_coop.py`

**Interfaces:**
- `SystemConfig` gains `state_reserve_months: float = 3.0` (range 0 to 24) and `coop_quit_rate: float = 0.04` (range 0 to 1), validated like the other fields; both act only when state firms or co-ops exist, so `is_default` and `all_capitalist` are unchanged by them.
- **Treasury reserve.** Each month the reserve target is `state_reserve_months` × the state wage bill paid that month (0 when no state firm exists). The welfare step pays out only `max(treasury − target, 0)`; the rest stays for next month's bailouts. With no state firms the target is 0 and welfare behaves exactly as before.
- **Managers work.** A state firm's manager produces when activated, like a co-op head (so state output uses `output_units(staff + 1)` with state productivity), and is paid the state wage from the firm's cash alongside the staff, with the same bailout and shortfall rules. The hiring and firing thresholds count the manager's wage.
- **Co-op members may quit.** In the co-op month-end step, after distribution, each member other than the head leaves with probability `coop_quit_rate` (one `rng.random()` per member, drawn only when co-ops exist), becoming unemployed. A co-op left with no members other than the head continues as a one-person co-op.
- **Co-op reserves are taxable.** The wealth tax (stage 2b) also applies to each co-op's `firm_cash`, at the same rate and exemption, booked as wealth tax at the co-op's market. State-firm cash is public and is not taxed.

- [ ] **Step 1: Write failing tests** for each of the four: welfare leaves exactly the reserve target in the treasury in a state economy; a state manager produces and is paid; co-op members quit at about the rate over many member-months; a co-op reserve pays wealth tax. If `test_overstaffing` (marked strict xfail in Task 4) now passes, remove the xfail; if not, report the numbers.

- [ ] **Step 2: Run them to verify they fail.**

- [ ] **Step 3: Implement.**

- [ ] **Step 4: Run the whole suite**, with the seeded-regression test unmodified, and report the state run and the co-op run again (same settings as in Tasks 3 and 4).

- [ ] **Step 5: Commit** with message `feat: treasury reserve, working managers, co-op quits and taxable reserves`.

---

### Task 5: Firm measures and a preset smoke run

**Files:**
- Create: `src/econostockes/firms.py`
- Test: `tests/test_firms.py`, `tests/test_presets_smoke.py`

**Interfaces** (pure, from `MonthRecord` lists):
- `firm_sizes(record) -> np.ndarray`: one value per firm head, the number of people in the firm (staff, plus the head for a co-op)
- `firm_exit_hazard(records) -> float`: firms present in a month and absent the next, over firm-months, pooled over consecutive pairs
- `local_hhi(record) -> np.ndarray` `(K,)`: per market, `10_000 * sum of squared shares` of goods sold by firms whose head lives there; `nan` where nothing was sold
- `labour_income_share(records) -> float`: (wages + co-op member income) over revenue, summed over the records
- `size_tail_exponent(sizes, tail_fraction=0.1) -> float`: Hill estimate on firm sizes
- `type_shares(record) -> dict[str, float]`: share of employed people (staff and heads) in each firm type

- [ ] **Step 1: Write the failing tests**

Hand-build `MonthRecord`s (as in `tests/test_response.py`) with known firm layouts and assert each measure exactly: two firms of sizes 3 and 1 in one market selling 30 and 10 goods give HHI `10_000 * (0.75² + 0.25²) = 6250`; a firm present in month 0 and gone in month 1 among four gives exit hazard 0.25; wages 60, member income 20 and revenue 100 give labour income share 0.8; empty input raises `ValueError` naming `records`.

Then a slow smoke test:

```python
# tests/test_presets_smoke.py
import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import SYSTEMS
from econostockes.firms import type_shares, labour_income_share

@pytest.mark.slow
@pytest.mark.parametrize("name", ["capitalism", "cooperative", "state", "mixed"])
def test_every_preset_runs_and_conserves_money(name):
    rng = np.random.default_rng(0)
    policy = MIXED_ECONOMY_POLICY if name == "mixed" else None
    e = Economy(EconomyConfig(n_agents=1000), build_graph(10, "random", rng), rng, policy,
                system=SYSTEMS[name])
    recs = run(e, 60)
    assert all(r.total_money == 100_000 for r in recs)
    shares = type_shares(recs[-1])
    assert sum(shares.values()) == pytest.approx(1.0)
    assert 0 < labour_income_share(recs[24:]) <= 1.5
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_firms.py tests/test_presets_smoke.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `firms.py`**

- [ ] **Step 4: Run the whole suite and report the presets' first numbers**

Run: `uv run pytest -q`
Then, with a throwaway script outside the repository, run each preset for 25 years (first 5 discarded) on the default graph with seed 0 and report, without judging them: class shares, type shares, labour income share, firm exit hazard per month, mean firm size, firm-size tail exponent, median local HHI, unemployment, Gini at month end. These are the inputs for plan 6b.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/firms.py tests/test_firms.py tests/test_presets_smoke.py
git commit -m "feat: firm measures and preset smoke tests"
```

---

## Done when

- `uv run pytest -q` passes, slow tests included, with the seeded-regression test unmodified.
- Each preset runs for 60 months with money conserved.
- The preset numbers from Task 5 Step 4 are reported, ready for plan 6b.

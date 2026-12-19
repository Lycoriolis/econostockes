# Economic Systems (Plan 6b): Calibration, Experiments and Report — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Apply the owner's calibration decisions, then run the five stage 6 experiments (presets against their scorecards, shock response by system, monopoly, soft budget, phases) and report them.

**Architecture:** Two small model changes in `economy.py` and `system.py`, a calibration function that sets the mixed preset's state founding weight, one parallel experiment script in the pattern of `experiments/regimes.py`, and one report.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-18-economic-systems-design.md`, sections 3 (including both decision tables), 4 and 5. Evidence for targets: `docs/reports/Economic system parameters for ABM.md`.

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. Run everything through `uv run`.
- **Capitalism and policy-only runs stay bit-identical.** Both seeded-regression tests in `tests/test_snapshots.py` pass unmodified. The model changes in Task 1 touch state firms only.
- Money is whole coins and conserved; firm cash, treasury and agents' money never go negative.
- All randomness from a `numpy.random.Generator` passed in; results do not depend on the number of worker processes.
- Not modified: everything outside `system.py`, `economy.py` (state-firm code only), new files of this plan, and tests that reference the removed `state_reserve_months`. Earlier experiments, earlier result documents, `docs/foundation.md` and `docs/roadmap.md` are not modified.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- Tests marked `@pytest.mark.slow` up to 30 seconds each; all others under 1 second with margin.
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer.
- Report rules: every measured number traces to `results/systems.json`; numbers computed from stored values are labelled with their method; pooled numbers carry seed spread; comparisons between systems are paired by seed and say whether they exceed the seed spread; mechanical results (labour income share near 1 without private owners) are labelled as accounting; explanations are labelled likely / consistent with / tested; no best system named; no recommendation to change the model.

## Review Focus

1. **A state firm with no sales last month.** Its hiring limit is 0 except for the founding hire; nothing divides by zero.
2. **Total money tiny or the reserve share 0.** The reserve target is `floor(share × total money)`; at share 0 welfare pays the whole treasury as before Task 4b.
3. **A calibration that cannot reach its target** (state share stays below or above 5% at every weight tried). The function returns the closest weight and the achieved share, and says so; it never loops forever.
4. **An experiment arm whose system has no firm of a type** (e.g. co-op shock run where no co-op exists at the target market). Stored as `null` with a warning, not a crash.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/system.py` (modify) | `state_reserve_share` replaces `state_reserve_months`; mixed preset weight |
| `src/econostockes/economy.py` (modify) | State hiring limit from last month's revenue; reserve target from the money stock |
| `experiments/calibrate_mixed.py` | Finds the state founding weight for a target state employment share |
| `experiments/systems.py` | Experiments A to E |
| `docs/results/06-systems.md` | Report |

---

### Task 1: State-firm calibration in the model

**Files:**
- Modify: `src/econostockes/system.py`, `src/econostockes/economy.py`
- Test: `tests/test_economy_state.py`, `tests/test_system.py` (update references to the removed field; add tests below)

**Interfaces:**
- `SystemConfig`: remove `state_reserve_months`; add `state_reserve_share: float = 0.05`, range [0, 1].
- Reserve target: `floor(state_reserve_share × total_money())` when any state firm can exist (state weight above 0), else 0. Welfare pays `max(treasury − target, 0)`.
- State hiring limit: a state firm with `n` workers including its manager may add one if `n + 1 <= floor((1 + excess_employment) × last_month_revenue / state_wage)`, where `last_month_revenue` is the firm's revenue at last month's clearing (0 if none). The founding hire is unconditional as before. Firing on a refused bailout uses the same limit with this month's cash, as today.
- New attribute `state_revenue_last: np.ndarray` `(N,)` int64, set at clearing for state heads, reset when a firm ends.

- [ ] **Step 1: Write the failing tests**

```python
# additions to tests/test_economy_state.py
def test_reserve_target_is_a_share_of_money():
    e = economy(SystemConfig(firm_type_weights=(0, 0, 1), state_reserve_share=0.05))
    assert e._reserve_target() == 2_000          # 5% of 40,000
    e2 = economy(SystemConfig(firm_type_weights=(0, 0, 1), state_reserve_share=0.0))
    assert e2._reserve_target() == 0

def test_welfare_is_paid_in_a_state_economy():
    e = economy(n=1000)
    recs = run(e, 48)[24:]
    assert sum(int(r.welfare.sum()) for r in recs) > 0
    assert all(r.treasury <= 0.05 * r.total_money + 1000 for r in recs)

def test_state_hiring_follows_last_months_revenue():
    e = economy(n=200, k=1)
    run(e, 3)
    head = next(a for a in range(200) if e.firm_type[a] == STATE and e.employees_of(a))
    e.state_revenue_last[head] = 0
    assert not e._state_may_hire(head)
    e.state_revenue_last[head] = 10 * round(1.1 * 50) * 100
    assert e._state_may_hire(head)

@pytest.mark.slow
def test_overstaffing_now_acts():
    staff = {}
    for x in (0.0, 0.4):
        total = 0
        for seed in range(4):
            e = economy(SystemConfig(firm_type_weights=(0, 0, 1), excess_employment=x), n=1000, seed=seed)
            run(e, 36)
            total += sum(len(e.employees_of(a)) + 1 for a in range(1000) if e.firm_type[a] == STATE)
        staff[x] = total
    assert staff[0.4] > 1.1 * staff[0.0]
```

`Economy._state_may_hire(self, head: int) -> bool` is the hiring condition above, exposed for testing.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_state.py -v -k "reserve or welfare_is_paid or last_months or overstaffing_now"`
Expected: FAIL.

- [ ] **Step 3: Implement**, updating every test and docstring that referred to `state_reserve_months`.

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS; both seeded-regression tests unmodified. Report the state preset run (1000 agents, 4 markets, seed 0, 60 months, means over months 13–60): firms and mean size, unemployment, bailouts per month, welfare per month, treasury.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/system.py src/econostockes/economy.py tests/test_economy_state.py tests/test_system.py
git commit -m "feat: state hiring on last month's revenue and reserve as a share of money"
```

---

### Task 2: Calibrating the mixed preset

**Files:**
- Create: `experiments/calibrate_mixed.py`
- Modify: `src/econostockes/system.py` (the mixed preset's weights only)
- Test: `tests/test_calibrate_mixed.py`

**Interfaces:**
- `state_employment_share(weight: float, *, seeds: Sequence[int], n_agents: int = 2000, n_nodes: int = 10, years: int = 20, burn_in_years: int = 5) -> tuple[float, float]`: mean and sd over seeds of the state firms' share of employed people (from `firms.type_shares`), averaged over months after burn-in, for the mixed preset with that state weight (capitalist weight `1 − weight`), with `MIXED_ECONOMY_POLICY`.
- `calibrate_state_weight(target: float, *, seeds, lo: float = 0.0005, hi: float = 0.05, iters: int = 8, **kw) -> dict`: bisection on log weight; returns `{"weight", "achieved_mean", "achieved_sd", "target", "evaluations": [[weight, mean, sd], ...], "reached": bool}` (`reached` if within 1 percentage point).
- Command line: `uv run python experiments/calibrate_mixed.py [--target 0.05] [--quick]` prints and writes `results/calibrate_mixed.json`.
- After running it at full size (target 0.05, seeds 0–4), set `SYSTEMS["mixed"]` to the calibrated weight rounded to 4 decimals, with a comment citing the JSON and the date.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from experiments.calibrate_mixed import state_employment_share, calibrate_state_weight
from econostockes.system import SYSTEMS

@pytest.mark.slow
def test_share_rises_with_weight():
    lo, _ = state_employment_share(0.001, seeds=[0], n_agents=500, years=6, burn_in_years=2)
    hi, _ = state_employment_share(0.05, seeds=[0], n_agents=500, years=6, burn_in_years=2)
    assert 0 <= lo < hi <= 1

@pytest.mark.slow
def test_calibration_reports_its_search():
    out = calibrate_state_weight(0.05, seeds=[0], iters=3, n_agents=500, years=6, burn_in_years=2)
    assert {"weight", "achieved_mean", "achieved_sd", "target", "evaluations", "reached"} <= set(out)
    assert len(out["evaluations"]) >= 3 and 0.0005 <= out["weight"] <= 0.05

def test_mixed_preset_weight_is_small():
    w = SYSTEMS["mixed"].firm_type_weights
    assert w[1] == 0 and 0 < w[2] < 0.05 and w[0] == pytest.approx(1 - w[2])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_calibrate_mixed.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement, run the full calibration in the background, set the preset weight**

If the target is not reached, keep the closest weight, set `reached` false, and report it.

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: all PASS (the mixed smoke test still conserves money).

- [ ] **Step 5: Commit**

```bash
git add experiments/calibrate_mixed.py tests/test_calibrate_mixed.py src/econostockes/system.py
git commit -m "feat: calibrate the mixed economy's state share"
```

---

### Task 3: The experiments

**Files:**
- Create: `experiments/systems.py`
- Test: `tests/test_systems_experiment.py`

**Interfaces:**
- `run_systems(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0, workers: int | None = None, only: tuple[str, ...] | None = None) -> dict`, also a command line; writes `systems.json`, figures, and timing in a separate `systems_timing.json`. Constant `EXPERIMENTS = ("presets", "shock", "monopoly", "soft_budget", "phases")`.
- Follow `experiments/regimes.py` for the parallel pattern, seed keys (graph key shared by all settings of an experiment; economy key with `experiment_index + 1`), paired treated/control runs, quick mode, `null` with warnings. Defaults otherwise: 2000 agents, 10 markets, random graph, 25 years with the first 5 discarded, 5 seeds.

Experiments:

| Key | Settings | Stored per setting, each as `{"mean", "sd", "values"}` |
|---|---|---|
| `presets` | `capitalism`, `cooperative`, `cooperative_wealth_tax` (co-op preset with a 2% monthly wealth tax), `state`, `mixed` (with `MIXED_ECONOMY_POLICY`) | class shares; type shares; unemployment; output per head; labour income share; wage share (`wage_bill / revenue`, where defined); firm exit hazard per month; mean and median firm size; firm-size tail exponent; median local HHI and share of markets above 1,800; Gini and top-1% share before payout (window mean); mobility at 1, 3, 6 months; treasury and total firm cash as shares of money; tax take; bailouts per month and bailout coverage (coins paid ÷ shortfall); the report's scorecard targets copied in under `targets` with their source |
| `shock` | `capitalism` and `cooperative`; demand doubled at the hub market from month 120 to 143, paired with a control | for the target market's firms: log ratio treated/control of output, headcount and income per worker (wage income per worker for capitalism, member income per member for co-ops) over months 108–179; summaries: headcount response and pay response over the last 12 shock months, and their ratio |
| `monopoly` | `scale_exponent` in [1.0, 1.1, 1.2, 1.3] × `hire_rule` in [`cash`, `marginal_revenue`], capitalism | median local HHI; share of markets above 1,800; largest firm's share of employment; firm-size tail exponent; unemployment; output per head |
| `soft_budget` | `bailout_prob` in [0, 0.25, 0.5, 0.75, 0.95, 1.0], state preset | state firm exit hazard; unemployment; output per head; bailouts per month; bailout coverage; mean firm size; state labour productivity (goods per worker) relative to the capitalist preset of the same seed |
| `phases` | every preset and every setting above | the three phase indicators of thesis Q1, as defined below; and for each family of settings (monopoly by `scale_exponent` within each hire rule; soft budget by `bailout_prob`), the stage 5 boundary rule applied between adjacent settings |

Phase indicators, fixed here before any run: **oligarchy** = top-1% share of money before payout (window mean); **stratification** = 1 − mobility at 6 months; **concentration** = share of markets with local HHI above 1,800. The boundary rule (stage 5 design, section 5): a change between adjacent settings exceeds the larger of the two settings' seed sds, in the same direction in every seed.

- [ ] **Step 1: Write the failing test**

```python
import json
import pytest
from experiments.systems import run_systems, EXPERIMENTS

@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_systems(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "systems.json").read_text()) == result
    assert EXPERIMENTS == ("presets", "shock", "monopoly", "soft_budget", "phases")
    assert set(result) == set(EXPERIMENTS)
    assert set(result["presets"]) >= {"capitalism", "cooperative", "cooperative_wealth_tax",
                                      "state", "mixed"}
    for row in result["presets"].values():
        assert {"unemployment", "labour_income_share", "firm_exit_hazard", "median_hhi",
                "gini_before_payout", "mobility_6m", "targets"} <= set(row)
        assert set(row["unemployment"]) == {"mean", "sd", "values"}
    assert set(result["shock"]) == {"capitalism", "cooperative"}
    assert len(result["monopoly"]) == 8 and len(result["soft_budget"]) == 6
    assert {"indicators", "boundaries"} <= set(result["phases"])
    assert len(list(tmp_path.glob("*.png"))) >= 4

@pytest.mark.slow
def test_results_do_not_depend_on_worker_count(tmp_path):
    a = run_systems(tmp_path / "a", quick=True, seed=1, workers=1, only=("shock", "soft_budget"))
    b = run_systems(tmp_path / "b", quick=True, seed=1, workers=2, only=("shock", "soft_budget"))
    assert a == b
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_systems_experiment.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement**

Figures: (1) the presets side by side on unemployment, Gini, labour income share, exit hazard, HHI, with seed spread and the scorecard targets marked; (2) shock paths of headcount and pay for capitalism and co-ops; (3) monopoly: median HHI and largest firm's share against `scale_exponent`, one line per hire rule; (4) soft budget: exit hazard, unemployment and productivity against `bailout_prob`; (5) phases: the three indicators for every setting.

- [ ] **Step 4: Run tests to verify they pass**, then run the full experiment in the background and the whole suite. Report the wall time; stop and report if it is projected to exceed 60 minutes.

- [ ] **Step 5: Commit**

```bash
git add experiments/systems.py tests/test_systems_experiment.py
git commit -m "feat: economic systems experiments"
```

---

### Task 4: The report

**Files:**
- Create: `docs/results/06-systems.md`, figures under `docs/results/figures/` with a `06-` prefix

Sections:

1. **Runs and method.** The system class, the presets and their evidence (cite the research report), the calibration decisions (spec section 3), seeds, windows, pairing.
2. **The four systems against their scorecards.** One table per preset: target, source, measured, inside or outside. Capitalism absolute; co-op and state relative to capitalism, paired by seed. Label accounting results as such.
3. **Shock response.** Does a co-op adjust pay where a capitalist firm adjusts headcount, as the evidence says?
4. **Monopoly.** When does a local market tip, and does the hiring brake stop it?
5. **The soft budget.** What bailouts buy and cost.
6. **Phases (thesis Q1).** The indicators and the boundary rule's result for each family, stated as exactly one of: distinct phases exist (say which settings separate them); graded change with no boundary; no clear change.
7. **Known artefacts and limits.** Wright's firm churn; one good; imposed productivity differences; co-op reserves without a wealth tax; anything else the runs reveal.
8. **Open questions.**

Every number traces to `results/systems.json` or `results/calibrate_mixed.json`; check them all with a throwaway script outside the repository before committing.

- [ ] **Step 1: Write the report and copy the figures.**
- [ ] **Step 2: Check every number with a script.**
- [ ] **Step 3: Commit** with message `docs: economic systems report`.

---

## Done when

- `uv run pytest -q` passes, slow tests included, both seeded-regression tests unmodified.
- `docs/results/06-systems.md` exists, every number traces to stored results, and section 6 states exactly one outcome per family.

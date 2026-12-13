# Policy Search (Stage 7) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Find the trade-off frontier between output per head, employment and three-month mobility over the policy and system dials, with and without co-ops, tested first on a known answer, then re-run on fresh seeds and under changed definitions.

**Architecture:** Pure search tools in `src/econostockes/search.py` (sampling, domination with noise, frontier, sensitivity), tested on made-up data. One experiment script turns a dial setting into an economy, runs seeds in parallel, and drives the six steps of the design. One report.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-19-policy-search-design.md`

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. Run everything through `uv run`.
- No model change: `src/econostockes/` gains only `search.py`; no other module there is modified. Both seeded-regression tests pass unmodified.
- All randomness from `numpy.random.Generator`s built from explicit seed keys; results do not depend on the number of worker processes.
- Earlier experiments, results documents, `docs/foundation.md` and `docs/roadmap.md` are not modified.
- Invalid parameters raise `ValueError` naming the parameter, NaN included.
- Tests marked `@pytest.mark.slow` up to 30 seconds each; all others under 1 second with margin.
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer.
- Report rules: every measured number traces to `results/policy_search.json`; computed numbers labelled with method; seed spread with every pooled number; mechanical results labelled; explanations labelled likely / consistent with / tested; no single "best" setting; no recommendation to change the model.

## Review Focus

1. **Two settings equal within noise on every objective.** Neither dominates the other; both stay on the frontier.
2. **A dial that never varies within a search** (co-op share in the search without co-ops). Its sensitivity is `nan` and marked unusable, not a crash.
3. **A setting whose run produces an undefined measure** (no employment, no sales). Stored as `null` with a warning; that setting is excluded from domination checks and listed.
4. **Categorical dial** (welfare target). Sampled as a stratified 50/50 split, reported per category in the sensitivity study.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/search.py` | `latin_hypercube`, `dominates`, `frontier`, `sensitivity` |
| `experiments/policy_search.py` | Dial space, setting → economy, evaluation, the six steps |
| `docs/results/07-policy-search.md` | Report |

---

### Task 1: Search tools

**Files:**
- Create: `src/econostockes/search.py`
- Test: `tests/test_search.py`

**Interfaces:**
- `latin_hypercube(n: int, bounds: dict[str, tuple[float, float]], rng: np.random.Generator) -> dict[str, np.ndarray]`: `n` samples, each dial's values a random permutation of one draw per equal-width stratum of its range.
- `dominates(a_mean: np.ndarray, a_sd: np.ndarray, b_mean: np.ndarray, b_sd: np.ndarray) -> bool`: objectives are to be maximised; `a` dominates `b` if `a_mean >= b_mean - tol` on every objective and `a_mean > b_mean + tol` on at least one, where `tol = np.maximum(a_sd, b_sd)` elementwise. Any `nan` in either → `False`.
- `frontier(means: np.ndarray, sds: np.ndarray) -> np.ndarray`: indices (sorted) of rows of `means` (shape `(n, m)`) not dominated by any other row.
- `sensitivity(dials: dict[str, np.ndarray], objective: np.ndarray) -> dict[str, dict[str, float]]`: per dial, `{"spearman", "src"}`; `src` is the standardised regression coefficient from one least-squares fit of the standardised objective on all standardised usable dials; a constant or all-`nan` dial gets `nan` for both and the key `"usable": False`.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.search import latin_hypercube, dominates, frontier, sensitivity

def test_latin_hypercube_covers_every_stratum():
    s = latin_hypercube(10, {"a": (0.0, 1.0), "b": (2.0, 4.0)}, np.random.default_rng(0))
    assert set(s) == {"a", "b"} and s["a"].shape == (10,)
    assert sorted(np.floor(s["a"] * 10).astype(int)) == list(range(10))
    assert sorted(np.floor((s["b"] - 2) / 0.2).astype(int)) == list(range(10))

def test_latin_hypercube_is_reproducible():
    a = latin_hypercube(5, {"x": (0, 1)}, np.random.default_rng(3))
    b = latin_hypercube(5, {"x": (0, 1)}, np.random.default_rng(3))
    assert np.array_equal(a["x"], b["x"])

def test_dominates_with_noise():
    z = np.zeros(2)
    assert dominates(np.array([1.0, 1.0]), z, np.array([0.0, 1.0]), z)
    assert not dominates(np.array([1.0, 1.0]), z, np.array([1.0, 1.0]), z)
    assert not dominates(np.array([1.1, 1.0]), np.array([0.2, 0.0]),
                         np.array([1.0, 1.0]), np.array([0.2, 0.0]))     # within noise
    assert not dominates(np.array([2.0, 0.0]), z, np.array([0.0, 2.0]), z)
    assert not dominates(np.array([np.nan, 5.0]), z, np.array([0.0, 0.0]), z)

def test_frontier():
    means = np.array([[3, 1], [1, 3], [2, 2], [1, 1], [0.5, 0.5]], dtype=float)
    assert frontier(means, np.zeros_like(means)).tolist() == [0, 1, 2]

def test_frontier_keeps_ties_within_noise():
    means = np.array([[1.0, 1.0], [1.05, 1.0]])
    sds = np.full_like(means, 0.1)
    assert frontier(means, sds).tolist() == [0, 1]

def test_sensitivity_finds_the_dial_that_matters():
    rng = np.random.default_rng(0)
    a, b = rng.uniform(size=300), rng.uniform(size=300)
    y = 3 * a + 0.05 * rng.normal(size=300)
    out = sensitivity({"a": a, "b": b, "c": np.full(300, 0.5)}, y)
    assert out["a"]["spearman"] > 0.95 and abs(out["b"]["spearman"]) < 0.15
    assert abs(out["a"]["src"]) > 10 * abs(out["b"]["src"])
    assert out["c"]["usable"] is False and np.isnan(out["c"]["src"])

@pytest.mark.parametrize("kwargs,name", [
    (dict(n=0, bounds={"a": (0, 1)}), "n"),
    (dict(n=5, bounds={"a": (1, 0)}), "bounds"),
    (dict(n=5, bounds={"a": (0, float("nan"))}), "bounds"),
])
def test_bad_latin_hypercube_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        latin_hypercube(rng=np.random.default_rng(0), **kwargs)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_search.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `search.py`**

- [ ] **Step 4: Run tests to verify they pass**, then the whole suite.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/search.py tests/test_search.py
git commit -m "feat: search tools for the policy frontier"
```

---

### Task 2: Settings, evaluation and the known-answer check

**Files:**
- Create: `experiments/policy_search.py`
- Test: `tests/test_policy_search.py`

**Interfaces:**
- `DIALS_WITH_COOPS`, `DIALS_WITHOUT_COOPS`: dict of continuous dial bounds, as in design section 4 (`income_tax_rate` (0, 0.5), `progressivity` (0, 0.4), `wealth_tax_rate` (0, 0.02), `estate_tax_rate` (0, 1), `coop_share` (0, 1) [with co-ops only], `state_share` (0, 0.2), `bailout_prob` (0, 1)); the welfare target is categorical.
- `setting_to_configs(setting: dict) -> tuple[SystemConfig, PolicyConfig]`: firm-type weights `(1 − coop − state, coop, state)` (if `coop + state > 1`, scale both so they sum to 1 and record it); policy with income tax, top band `income_tax_rate + progressivity` above threshold 500 (no top band when progressivity is 0), wealth tax, welfare target, `death_rate = 1/480`, estate tax. Everything else at defaults.
- `evaluate(setting: dict, *, seeds: Sequence[int], key: Sequence[int], n_agents: int, n_nodes: int, years: int, burn_in_years: int, workers: int | None) -> dict`: per measure in design section 5, `{"mean", "sd", "values"}`; generators `default_rng([*key, 0, s])` for the graph and `default_rng([*key, 1, s])` for the economy.
- `OBJECTIVES = ("output_per_head", "employment", "mobility_3m")`.
- `known_answer(*, seed: int, quick: bool) -> dict`: runs the stage 1 yard-sale model (`econostockes.yardsale.simulate_yardsale`) on a Latin-hypercube sample of `ζ/χ` in (0.25, 4) with χ = 0.05, 200 agents, and, using `search.sensitivity` and a step search on the sampled points, returns the estimated ratio at which the oligarch share first exceeds 0.05, with `"found_between": [lo, hi]` and `"passed"` (true if the estimate lies in [1.0, 1.25]).

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from experiments.policy_search import (setting_to_configs, evaluate, known_answer, OBJECTIVES,
                                       DIALS_WITH_COOPS, DIALS_WITHOUT_COOPS)

BASE = dict(income_tax_rate=0.2, progressivity=0.0, wealth_tax_rate=0.0, estate_tax_rate=0.0,
            coop_share=0.0, state_share=0.0, bailout_prob=0.95, welfare_target="all")

def test_dial_spaces():
    assert "coop_share" in DIALS_WITH_COOPS and "coop_share" not in DIALS_WITHOUT_COOPS
    assert DIALS_WITH_COOPS["income_tax_rate"] == (0.0, 0.5)
    assert OBJECTIVES == ("output_per_head", "employment", "mobility_3m")

def test_setting_to_configs():
    system, policy = setting_to_configs(dict(BASE, coop_share=0.3, state_share=0.1, progressivity=0.2))
    assert system.firm_type_weights == pytest.approx((0.6, 0.3, 0.1))
    assert policy.income_tax_high_rate == pytest.approx(0.4) and policy.income_tax_threshold == 500
    assert policy.death_rate == pytest.approx(1 / 480)
    system, _ = setting_to_configs(dict(BASE, coop_share=0.9, state_share=0.2))
    assert sum(system.firm_type_weights) == pytest.approx(1.0) and system.firm_type_weights[0] == 0

@pytest.mark.slow
def test_evaluate_is_reproducible_and_complete():
    kw = dict(seeds=[0, 1], key=[9], n_agents=200, n_nodes=4, years=3, burn_in_years=1, workers=1)
    a, b = evaluate(BASE, **kw), evaluate(BASE, **kw)
    assert a == b
    for name in OBJECTIVES:
        assert set(a[name]) == {"mean", "sd", "values"} and len(a[name]["values"]) == 2

@pytest.mark.slow
def test_known_answer_quick():
    out = known_answer(seed=0, quick=True)
    assert {"estimate", "found_between", "passed"} <= set(out)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_policy_search.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement**, reusing the measures of `experiments/systems.py` by reading it (do not import from it or modify it); the welfare-payout point of measurement as in stage 2b.

- [ ] **Step 4: Run tests to verify they pass**, then run `known_answer(seed=0, quick=False)` and report its estimate.

- [ ] **Step 5: Commit**

```bash
git add experiments/policy_search.py tests/test_policy_search.py
git commit -m "feat: policy search settings, evaluation and known-answer check"
```

---

### Task 3: The searches

**Files:**
- Modify: `experiments/policy_search.py`
- Test: additions to `tests/test_policy_search.py`

**Interfaces:**
- `run_policy_search(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0, workers: int | None = None) -> dict`, also the command line; writes `policy_search.json`, figures, and timing in a separate file. Keys: `known_answer`, `with_coops`, `without_coops`, `notes`.
- For each search: `sample` (200 Latin-hypercube points, welfare target alternating, 3 seeds, 1,000 agents, 10 markets, 15 years with 5 discarded) with every measure per point; `sensitivity` per objective; `frontier_initial`; `refinement` (100 points: each a frontier point with each continuous dial perturbed by a normal step of 10% of its range, clipped, 3 seeds); `frontier` over sample plus refinement; `fresh_seeds` (every frontier point re-run with 2,000 agents, 25 years, 5 discarded, seeds 100–104) and `frontier_fresh` (the frontier recomputed on those runs, with which original points kept their place); `changed_definitions` (the frontier on the fresh runs with `mobility_3m` replaced by `mobility_1m` and by `mobility_6m`).
- `quick=True`: 20 sample points, 10 refinement points, 2 seeds, 200 agents, 4 markets, 4 years with 1 discarded; fresh seeds 2 at 400 agents, 4 years.

- [ ] **Step 1: Write the failing test**

```python
@pytest.mark.slow
def test_quick_search_structure(tmp_path):
    from experiments.policy_search import run_policy_search
    r = run_policy_search(tmp_path, quick=True, seed=0)
    assert {"known_answer", "with_coops", "without_coops", "notes"} <= set(r)
    for name in ("with_coops", "without_coops"):
        s = r[name]
        assert {"sample", "sensitivity", "frontier_initial", "refinement", "frontier",
                "fresh_seeds", "frontier_fresh", "changed_definitions"} <= set(s)
        assert len(s["sample"]) == 20 and len(s["refinement"]) == 10
        assert set(s["sensitivity"]) == set(OBJECTIVES)
    assert "coop_share" not in r["without_coops"]["sample"][0]["setting"]
```

If the quick run cannot fit in 30 seconds, reduce quick sizes further and say so.

- [ ] **Step 2: Run it to verify it fails.**

- [ ] **Step 3: Implement**, with figures: (1) sensitivity bars per objective and search; (2) the sampled points and frontier projected on each pair of objectives, both searches; (3) frontier points' Gini and HHI against their objectives; (4) fresh-seed stability (original against fresh objective values).

- [ ] **Step 4: Run the test, then the full search in the background, then the whole suite.** Report wall time; stop and report if the projection exceeds 90 minutes.

- [ ] **Step 5: Commit**

```bash
git add experiments/policy_search.py tests/test_policy_search.py
git commit -m "feat: policy search runs"
```

---

### Task 4: The report

**Files:**
- Create: `docs/results/07-policy-search.md`, figures under `docs/results/figures/` with a `07-` prefix

Sections:

1. **Question and method.** The three objectives and why inequality is reported, not optimised; the dials and ranges; sampling, noise-aware domination, refinement, fresh seeds, changed definitions.
2. **Known answer.** Whether the machinery found the yard-sale threshold.
3. **Which dials matter.** Sensitivity per objective, both searches.
4. **The frontiers.** For each search: the frontier settings and what moves along them; which points survived fresh seeds; what each costs in inequality, concentration and price volatility.
5. **With against without co-ops.** What the co-op dial adds, labelled where it is mechanical.
6. **Robustness to definitions.** What changes with one- and six-month mobility.
7. **What this answers.** The project's original question, as far as these runs support it, with no single "best" setting.
8. **Limits and open questions.**

Check every number against the JSON with a throwaway script outside the repository before committing (`docs: policy search report`).

---

## Done when

- `uv run pytest -q` passes, both seeded-regression tests unmodified.
- `docs/results/07-policy-search.md` exists and every number traces to `results/policy_search.json`.

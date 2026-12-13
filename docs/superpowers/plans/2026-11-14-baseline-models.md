# Baseline Models Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reproduce the three canonical wealth-distribution baselines from the literature (kinetic exchange, Bouchaud–Mézard, yard-sale) with tested code and a short results report.

**Architecture:** A small Python package, `econostockes`, with one module per model and one for inequality and mobility metrics. Every model is a pure function: wealth array in, wealth array out, with the random generator passed in. One experiment script runs all baselines and writes numbers and figures.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest.

**Spec:** `docs/foundation.md`. This plan implements stage 1 of section 12 only.

## Scope

The spec has eight stages that are separate pieces of work. Each gets its own plan, written when the previous one has produced results:

| Stage | Plan |
|---|---|
| 0, reading | Not code. Runs alongside; two of its reads are steps in this plan (Tasks 4 and 5). |
| 1, baselines | **This plan.** |
| 2–7 | Later plans. The graph, production, prices, carrying capacity and the search are all out of scope here. |

Stage 1 comes first because every later stage needs trusted building blocks and trusted metrics, and because the literature gives exact numbers to check against.

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`.
- Package layout `src/econostockes/`, tests in `tests/`, managed with `uv`. Run everything through `uv run`.
- Every simulation function takes `rng: numpy.random.Generator` as an argument. No global random state. Same seed gives identical output.
- Simulation functions do not modify the wealth array they are given; they return a new one.
- Mean wealth is 1.0 in every baseline (total wealth equals the number of agents).
- Invalid parameters raise `ValueError` with a message naming the parameter.
- Tests marked `@pytest.mark.slow` may take up to 30 seconds each; all others under 1 second.
- Spec anti-goal that applies here: no claim goes in the report unless a number in `results/baselines.json` backs it.

## Review Focus

1. **Odd number of agents.** One agent sits out each sweep; total wealth is still conserved. (Task 2)
2. **Fewer than two agents, or an empty array.** `ValueError`, not a crash or a silent no-op. (Task 2)
3. **Negative or all-zero wealth passed in.** `ValueError` from the simulation functions; metrics on all-zero wealth raise `ValueError` rather than dividing by zero. (Tasks 1, 3)
4. **Saving propensity outside [0, 1], or an array whose length differs from the number of agents.** `ValueError`. (Task 3)
5. **Bias probability outside [0, 1] in the yard-sale model.** Clipped to [0, 1], and the number of clipped trades is reported, so a run that silently leaves the model's valid range is visible. (Task 5)

## File Structure

| File | Responsibility |
|---|---|
| `pyproject.toml` | Package metadata, dependencies, pytest config with the `slow` marker |
| `src/econostockes/__init__.py` | Empty |
| `src/econostockes/metrics.py` | Gini, top share, Hill tail exponent, rank mobility |
| `src/econostockes/pairing.py` | Random pairing of agents for one sweep; input validation shared by models |
| `src/econostockes/exchange.py` | Kinetic exchange with saving propensity |
| `src/econostockes/bouchaud_mezard.py` | Mean-field Bouchaud–Mézard model |
| `src/econostockes/yardsale.py` | Yard-sale with redistribution and wealth-attained advantage |
| `experiments/baselines.py` | Runs all baselines, writes `results/baselines.json` and figures |
| `docs/results/01-baselines.md` | Report: measured numbers against literature values |

---

### Task 1: Project setup and metrics

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `src/econostockes/__init__.py`, `src/econostockes/metrics.py`
- Test: `tests/test_metrics.py`

**Interfaces:**
- Produces:
  - `gini(wealth: np.ndarray) -> float`
  - `top_share(wealth: np.ndarray, fraction: float) -> float`: share of total wealth held by the richest `fraction` of agents
  - `hill_exponent(wealth: np.ndarray, tail_fraction: float = 0.05) -> float`: Hill estimate of the Pareto exponent α, where P(W > w) ∝ w^(−α)
  - `rank_mobility(before: np.ndarray, after: np.ndarray) -> float`: `1 − Spearman rank correlation`

- [ ] **Step 1: Initialise the project**

Run: `git init && uv init --lib --name econostockes --python 3.14 && uv add numpy scipy matplotlib && uv add --dev pytest`

In `pyproject.toml` add:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
markers = ["slow: statistical tests that take several seconds"]
```

`.gitignore`: `.venv/`, `__pycache__/`, `results/`, `*.egg-info/`.

- [ ] **Step 2: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.metrics import gini, top_share, hill_exponent, rank_mobility

def test_gini_equal_is_zero():
    assert gini(np.ones(4)) == pytest.approx(0.0)

def test_gini_one_owner():
    assert gini(np.array([0.0, 0.0, 0.0, 1.0])) == pytest.approx(0.75)

def test_gini_exponential_is_half():
    w = np.random.default_rng(0).exponential(1.0, 200_000)
    assert gini(w) == pytest.approx(0.5, abs=0.01)

def test_top_share():
    assert top_share(np.array([1.0, 1.0, 1.0, 5.0]), 0.25) == pytest.approx(5 / 8)

def test_hill_recovers_pareto_exponent():
    w = np.random.default_rng(0).pareto(2.0, 100_000) + 1.0
    assert hill_exponent(w, tail_fraction=0.1) == pytest.approx(2.0, abs=0.1)

def test_rank_mobility_extremes():
    a = np.array([1.0, 2.0, 3.0, 4.0])
    assert rank_mobility(a, a) == pytest.approx(0.0)
    assert rank_mobility(a, a[::-1]) == pytest.approx(2.0)

@pytest.mark.parametrize("fn", [gini, lambda w: top_share(w, 0.1), hill_exponent])
def test_all_zero_wealth_raises(fn):
    with pytest.raises(ValueError, match="wealth"):
        fn(np.zeros(10))

def test_bad_fraction_raises():
    with pytest.raises(ValueError, match="fraction"):
        top_share(np.ones(10), 1.5)
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_metrics.py -v`
Expected: FAIL with `ModuleNotFoundError` or `ImportError`.

- [ ] **Step 4: Implement the four functions in `src/econostockes/metrics.py`**

Gini by the sorted-array formula. `top_share` takes the richest `ceil(fraction * n)` agents. Hill estimator on the top `k = ceil(tail_fraction * n)` values: α = k / Σ ln(w_i / w_threshold), threshold the (k+1)-th largest value. Spearman via `scipy.stats.spearmanr`. Negative values, empty arrays and all-zero wealth raise `ValueError`.

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_metrics.py -v`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "feat: project setup and inequality metrics"
```

---

### Task 2: Random pairing

**Files:**
- Create: `src/econostockes/pairing.py`
- Test: `tests/test_pairing.py`

**Interfaces:**
- Produces:
  - `random_pairs(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]`: two index arrays `(i, j)` of length `n // 2`; every agent appears at most once across both
  - `validate_wealth(wealth: np.ndarray) -> None`: raises `ValueError` if fewer than 2 agents, any negative value, or total wealth is zero

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.pairing import random_pairs, validate_wealth

def test_pairs_are_disjoint_and_cover_even_n():
    i, j = random_pairs(10, np.random.default_rng(0))
    assert len(i) == len(j) == 5
    assert sorted(np.concatenate([i, j])) == list(range(10))

def test_odd_n_leaves_one_out():
    i, j = random_pairs(7, np.random.default_rng(0))
    assert len(i) == len(j) == 3
    assert len(set(np.concatenate([i, j]))) == 6

def test_same_seed_same_pairs():
    a = random_pairs(100, np.random.default_rng(42))
    b = random_pairs(100, np.random.default_rng(42))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])

@pytest.mark.parametrize("bad", [np.array([]), np.array([1.0]), np.array([1.0, -0.1]), np.zeros(5)])
def test_validate_wealth_rejects(bad):
    with pytest.raises(ValueError, match="wealth"):
        validate_wealth(bad)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_pairing.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement both functions in `src/econostockes/pairing.py`**

`random_pairs` permutes `range(n)` and splits the first `2 * (n // 2)` entries in half.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_pairing.py -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: random pairing and wealth validation"
```

---

### Task 3: Kinetic exchange with saving propensity

Covers three literature models with one function: no saving (Drăgulescu–Yakovenko), uniform saving (Chakraborti–Chakrabarti), heterogeneous saving (Chatterjee–Chakrabarti–Manna). Spec section 3.1.

**Files:**
- Create: `src/econostockes/exchange.py`
- Test: `tests/test_exchange.py`

**Interfaces:**
- Consumes: `random_pairs`, `validate_wealth` from Task 2; `gini`, `top_share` from Task 1
- Produces: `simulate_exchange(wealth: np.ndarray, saving: float | np.ndarray, n_sweeps: int, rng: np.random.Generator) -> np.ndarray`

Trade rule for a pair (i, j), with saving propensities λ_i, λ_j and ε drawn uniformly from [0, 1):

    pool  = (1 − λ_i) w_i + (1 − λ_j) w_j
    w_i' = λ_i w_i + ε · pool
    w_j' = λ_j w_j + (1 − ε) · pool

One sweep is one call to `random_pairs` with every pair trading once.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from scipy import stats
from econostockes.exchange import simulate_exchange
from econostockes.metrics import gini, top_share

N = 20_000

def test_total_wealth_conserved_odd_n():
    w0 = np.ones(1001)
    w = simulate_exchange(w0, 0.3, 50, np.random.default_rng(0))
    assert w.sum() == pytest.approx(1001.0)
    assert (w >= 0).all()

def test_input_not_modified_and_seed_reproducible():
    w0 = np.ones(100)
    a = simulate_exchange(w0, 0.0, 20, np.random.default_rng(1))
    b = simulate_exchange(w0, 0.0, 20, np.random.default_rng(1))
    assert np.array_equal(w0, np.ones(100))
    assert np.array_equal(a, b)

def test_full_saving_means_no_change():
    w0 = np.random.default_rng(0).exponential(1.0, 100)
    assert np.allclose(simulate_exchange(w0, 1.0, 10, np.random.default_rng(0)), w0)

@pytest.mark.slow
def test_no_saving_gives_exponential():
    w = simulate_exchange(np.ones(N), 0.0, 400, np.random.default_rng(0))
    assert stats.kstest(w, "expon").statistic < 0.02
    assert gini(w) == pytest.approx(0.5, abs=0.01)

@pytest.mark.slow
def test_uniform_saving_half_gives_gamma_like():
    # Patriarca et al. fit: gamma with shape 1 + 3λ/(1−λ) = 4 at λ = 0.5, whose Gini is 6.5625/24.
    w = simulate_exchange(np.ones(N), 0.5, 400, np.random.default_rng(0))
    assert gini(w) == pytest.approx(6.5625 / 24, abs=0.015)

@pytest.mark.slow
def test_heterogeneous_saving_gives_heavier_tail():
    rng = np.random.default_rng(0)
    w = simulate_exchange(np.ones(N), rng.uniform(0, 1, N), 2000, rng)
    exponential_top1 = 0.01 * (1 + np.log(100))   # ≈ 0.056
    assert top_share(w, 0.01) > 2 * exponential_top1

@pytest.mark.parametrize("saving", [-0.1, 1.1, np.full(7, 0.5)])
def test_bad_saving_raises(saving):
    with pytest.raises(ValueError, match="saving"):
        simulate_exchange(np.ones(10), saving, 1, np.random.default_rng(0))

def test_negative_sweeps_raises():
    with pytest.raises(ValueError, match="n_sweeps"):
        simulate_exchange(np.ones(10), 0.0, -1, np.random.default_rng(0))
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_exchange.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `simulate_exchange` in `src/econostockes/exchange.py`**

Vectorise over the pairs of each sweep; loop over sweeps. A scalar `saving` is broadcast to all agents.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_exchange.py -v`
Expected: all PASS. If `test_heterogeneous_saving_gives_heavier_tail` fails, raise `n_sweeps` before changing the threshold: this model is known to converge slowly.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: kinetic exchange model with saving propensity"
```

---

### Task 4: Bouchaud–Mézard mean-field model

Spec sections 3.2 and 6.2. This task also checks the spec's own derivation that the tail exponent is μ = 1 + J/σ².

**Files:**
- Create: `src/econostockes/bouchaud_mezard.py`
- Test: `tests/test_bouchaud_mezard.py`

**Interfaces:**
- Consumes: `validate_wealth` from Task 2
- Produces: `simulate_bouchaud_mezard(wealth: np.ndarray, exchange_rate: float, sigma: float, dt: float, n_steps: int, rng: np.random.Generator) -> np.ndarray`

Update rule, Itô form, Euler–Maruyama, with w̄ the current mean and ξ standard normal per agent:

    w ← w + J (w̄ − w) dt + sqrt(2 dt) · σ · w · ξ

After each step rescale so the mean is exactly 1.0. The stationary distribution of this equation is inverse-gamma with shape μ = 1 + J/σ² and scale μ − 1.

- [ ] **Step 1: Read the source and confirm the convention**

Read section 2 of Bouchaud & Mézard, arXiv:cond-mat/0002374. Confirm that their mean-field equation, once converted from Stratonovich to Itô, matches the update rule above and that their exponent is μ = 1 + J/σ². If their convention differs, the paper wins: adjust the rule, record the difference in a comment at the top of the module, and note it for `docs/foundation.md` section 6.2.

- [ ] **Step 2: Write the failing tests**

```python
import numpy as np
import pytest
from scipy import stats
from econostockes.bouchaud_mezard import simulate_bouchaud_mezard

def test_mean_stays_one_and_positive():
    w = simulate_bouchaud_mezard(np.ones(1000), 2.0, 1.0, 1e-3, 500, np.random.default_rng(0))
    assert w.mean() == pytest.approx(1.0)
    assert (w > 0).all()

@pytest.mark.slow
def test_stationary_distribution_is_inverse_gamma():
    J, sigma = 2.0, 1.0
    mu = 1 + J / sigma**2            # 3.0
    w = simulate_bouchaud_mezard(np.ones(20_000), J, sigma, 1e-3, 10_000, np.random.default_rng(0))
    ks = stats.kstest(w, stats.invgamma(a=mu, scale=mu - 1).cdf).statistic
    assert ks < 0.03

@pytest.mark.parametrize("kwargs", [dict(exchange_rate=-1.0), dict(sigma=-1.0), dict(dt=0.0)])
def test_bad_parameters_raise(kwargs):
    args = dict(exchange_rate=1.0, sigma=1.0, dt=1e-3)
    args.update(kwargs)
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        simulate_bouchaud_mezard(np.ones(10), n_steps=1, rng=np.random.default_rng(0), **args)
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_bouchaud_mezard.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 4: Implement `simulate_bouchaud_mezard`**

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_bouchaud_mezard.py -v`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "feat: Bouchaud-Mezard mean-field model"
```

---

### Task 5: Yard-sale model with redistribution and wealth-attained advantage

Spec section 3.2. The update rule below is written from memory of the Boghosian papers and has **not** been checked against them. Step 1 exists to check it.

**Files:**
- Create: `src/econostockes/yardsale.py`
- Test: `tests/test_yardsale.py`

**Interfaces:**
- Consumes: `random_pairs`, `validate_wealth` from Task 2; `gini`, `top_share` from Task 1
- Produces:
  - `@dataclass(frozen=True) class YardSaleResult` with fields `wealth: np.ndarray` and `clipped_trades: int`
  - `simulate_yardsale(wealth: np.ndarray, n_sweeps: int, rng: np.random.Generator, *, dt: float = 0.01, gamma: float = 1.0, chi: float = 0.0, zeta: float = 0.0) -> YardSaleResult`

Provisional rule for one sweep, representing time `dt`, with w̄ the mean wealth:

    stake            = sqrt(gamma · dt) · min(w_i, w_j)
    P(i wins)        = 1/2 · (1 + zeta · sqrt(dt / gamma) · (w_i − w_j) / w̄)   clipped to [0, 1]
    winner gains stake, loser loses it
    then every agent:  w ← w + chi · dt · (w̄ − w)

`clipped_trades` counts trades where the probability had to be clipped.

- [ ] **Step 1: Read the sources and fix the rule**

Read the model-definition sections of arXiv:1511.00770 and of Boghosian et al., *Physica A* 476 (2017) 15–37. Confirm or correct three things: the stake formula, the normalisation of the bias term (whether the wealth difference is divided by mean wealth or by total wealth), and the redistribution term. The papers win over this plan. Record the rule actually implemented, with equation numbers, in the module docstring.

- [ ] **Step 2: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.yardsale import simulate_yardsale
from econostockes.metrics import gini, top_share

N, SWEEPS = 500, 20_000

def test_conserves_wealth_and_stays_non_negative():
    r = simulate_yardsale(np.ones(501), 200, np.random.default_rng(0), chi=0.1, zeta=0.05)
    assert r.wealth.sum() == pytest.approx(501.0)
    assert (r.wealth >= 0).all()

@pytest.mark.slow
def test_no_policy_condenses():
    r = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0))
    assert gini(r.wealth) > 0.9

@pytest.mark.slow
def test_redistribution_alone_prevents_condensation():
    free = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0))
    taxed = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0), chi=0.1)
    assert gini(taxed.wealth) < gini(free.wealth) - 0.05
    assert top_share(taxed.wealth, 1 / N) < top_share(free.wealth, 1 / N) / 2

@pytest.mark.slow
def test_supercritical_has_oligarch_and_subcritical_does_not():
    sub = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0), chi=0.1, zeta=0.05)
    sup = simulate_yardsale(np.ones(N), SWEEPS, np.random.default_rng(0), chi=0.05, zeta=0.1)
    assert top_share(sup.wealth, 1 / N) > 0.2
    assert top_share(sub.wealth, 1 / N) < top_share(sup.wealth, 1 / N) / 2

def test_clipping_is_counted():
    w0 = np.ones(100); w0[0] = 10_000.0
    r = simulate_yardsale(w0, 5, np.random.default_rng(0), zeta=1.0)
    assert r.clipped_trades > 0

@pytest.mark.parametrize("kwargs", [dict(dt=0.0), dict(gamma=-1.0), dict(chi=-0.1), dict(zeta=-0.1)])
def test_bad_parameters_raise(kwargs):
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        simulate_yardsale(np.ones(10), 1, np.random.default_rng(0), **kwargs)
```

The literature's quantitative prediction, that the oligarch holds a fraction 1 − χ/ζ of all wealth (0.5 for the supercritical test), is deliberately **not** a pass/fail assertion. It holds in a limit of small `dt` and many agents that a quick test does not reach. Task 6 measures it and reports the gap.

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_yardsale.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 4: Implement `simulate_yardsale` and `YardSaleResult`**

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_yardsale.py -v`
Expected: all PASS. If a threshold test fails after Step 1 changed the rule, re-derive the threshold from the corrected rule; do not tune it until it passes.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "feat: yard-sale model with redistribution and wealth-attained advantage"
```

---

### Task 6: Baseline experiment and report

**Files:**
- Create: `experiments/baselines.py`, `docs/results/01-baselines.md`
- Test: `tests/test_baselines_experiment.py`

**Interfaces:**
- Consumes: all `simulate_*` functions and all metrics.
- Produces: `run_baselines(out_dir: pathlib.Path, *, quick: bool = False, seed: int = 0) -> dict`, also callable as `uv run python experiments/baselines.py [--quick] [--out results]`. Writes `baselines.json` and one PNG per model into `out_dir` and returns the same dictionary it wrote.

Dictionary layout:

```
{
  "exchange":        {"no_saving": {...}, "uniform_saving_0.5": {...}, "heterogeneous_saving": {...}},
  "bouchaud_mezard": {"J=2,sigma=1": {...}, "J=0.5,sigma=1": {...}},
  "yardsale":        {"sweep": [{"chi": .., "zeta": .., "ratio": .., "oligarch_share": .., "predicted_share": .., "clipped_trades": ..}, ...]}
}
```

Each `{...}` holds `gini`, `top1_share`, `hill_exponent`, and `rank_mobility` (between the state at 90% of the run and the end). `predicted_share` is `max(0, 1 − chi/zeta)`. The simulation functions return only the final state, so each run is done in two calls (90% of the steps, then the remaining 10%) to get the two snapshots.

Runs:

- Exchange: the three cases of Task 3, 20,000 agents.
- Bouchaud–Mézard: J=2, σ=1 (μ = 3, finite variance) and J=0.5, σ=1 (μ = 1.5, infinite variance). The second is the regime the spec's risk section talks about.
- Yard-sale: χ = 0.05 fixed, ζ/χ ∈ {0, 0.5, 0.8, 1.0, 1.25, 2.0, 4.0}, 1,000 agents.

`quick=True` cuts agents and steps by a factor of 20 so the test finishes in seconds.

- [ ] **Step 1: Write the failing test**

```python
import json
from experiments.baselines import run_baselines

def test_quick_run_writes_expected_structure(tmp_path):
    result = run_baselines(tmp_path, quick=True, seed=0)
    on_disk = json.loads((tmp_path / "baselines.json").read_text())
    assert on_disk == result
    assert set(result) == {"exchange", "bouchaud_mezard", "yardsale"}
    assert set(result["exchange"]) == {"no_saving", "uniform_saving_0.5", "heterogeneous_saving"}
    assert len(result["yardsale"]["sweep"]) == 7
    for row in result["yardsale"]["sweep"]:
        assert {"chi", "zeta", "ratio", "oligarch_share", "predicted_share", "clipped_trades"} <= set(row)
    assert len(list(tmp_path.glob("*.png"))) == 3
```

Add `pythonpath = ["."]` to `[tool.pytest.ini_options]` so `experiments` is importable, and create `experiments/__init__.py`.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_baselines_experiment.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `run_baselines` and the command-line entry point**

Use the Matplotlib `Agg` backend. Figures: wealth histograms on log–log axes for exchange and Bouchaud–Mézard with the literature curve overlaid; oligarch share against ζ/χ for yard-sale with the 1 − χ/ζ line overlaid.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_baselines_experiment.py -v`
Expected: PASS.

- [ ] **Step 5: Run the full experiment and the whole test suite**

Run: `uv run python experiments/baselines.py --out results`
Run: `uv run pytest -v`
Expected: `results/baselines.json` and three PNGs exist; all tests PASS.

- [ ] **Step 6: Write `docs/results/01-baselines.md`**

One table per model with three columns: quantity, literature value with citation, measured value from `results/baselines.json`. Literature values: Gini 0.5 for no saving; Gini 0.273 for uniform saving 0.5; tail exponent ≈ 1 for heterogeneous saving; μ = 3 and μ = 1.5 for the two Bouchaud–Mézard runs; oligarch share `max(0, 1 − χ/ζ)` for yard-sale. Then three short sections:

1. Where measurement and literature disagree, and the most likely reason for each.
2. What Step 1 of Tasks 4 and 5 found in the papers, including any correction to this plan or to `docs/foundation.md`.
3. What the J=0.5 run shows about estimating second-order statistics when the variance is infinite.

Copy the three PNGs to `docs/results/figures/` and link them.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "feat: baseline experiment and results report"
```

---

## Done when

- `uv run pytest -v` passes, slow tests included.
- `docs/results/01-baselines.md` exists and every number in it traces to `results/baselines.json`.
- Any correction to `docs/foundation.md` found while reading the papers is written down in the report, ready to apply.

Next plan after this one: stage 2, the closed economy with production on a graph.

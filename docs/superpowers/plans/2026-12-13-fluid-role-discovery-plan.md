# Fluid Role Discovery Implementation Plan

> **For agentic workers:** Execute phases sequentially respecting the go/no-go gates below. Strictly do not inspect, plot, tune against, or evaluate on holdout quarters (`2015 Q1 – 2026 Q3`) until Phase 6, after all model weights, thresholds, and configurations are frozen in `results/discovery/frozen_config.json`.

**Goal:** Build and execute the empirical test of which economic variables play the fluid roles ($\rho$, $\phi$, $c_{ij}$, $S$, $T$), whether multi-quarter fluid transport with inertial/viscoelastic or nonlinear drag structure improves on standard macroeconomic baselines, and how it compares out-of-sample against Darcy (`M2`), `VARX` (`M3`), surrogate/random-walk nulls, and the existing Python ABM (`M4`) on Federal Reserve Z.1 data (`1953 Q2 – 2026 Q3`).

**Design Spec:** [docs/superpowers/specs/2026-12-13-fluid-role-discovery-design.md](file:///home/joker/Projects/econostockes/docs/superpowers/specs/2026-12-13-fluid-role-discovery-design.md)

**Architecture Overview:**
1. **Rust Simulator (`rust/fluidnet/`):** Fast batched continuous-time graph PDE integrator (Euler-Maruyama / sub-stepped RK4/Heun) built with PyO3 + `maturin`. Simulates `(batch, T, 8)` end-of-quarter stocks and boxcar quarterly flows across the 8 Z.1 sectors, supporting the full flux ladder (`Darcy`, `Onsager W` / viscoelastic strain memory, scalar exponential inertia $\tau$, Forchheimer / Carreau drag) and conservative antisymmetric edge thermal noise $\sqrt{2 c_{ij} \bar{T}_{ij}}\,\eta_{ij}$.
2. **Python Data, Identification & Nulls (`src/econostockes/discovery/`):** Pure NumPy/SciPy panel extraction from `data/raw/z1/csv/` and `data/raw/fred/BAA10Y.csv`, universal lagged contender construction, joint reduced-rank bilinear fit (`Var(phi) = 1`), exact discrete exponential $\tau$ + Hendry/Sargan common-factor test, VARX(p) with $O(\log N / N)$ edge BIC/ridge selection, block-permutation/Laplacian-spectral/Dirichlet-energy surrogates, and InputDSA structural distance.
3. **Experiments & Artifacts (`experiments/discovery/`, `results/discovery/`):** Staged scripts for Phase 4 Stage 0 calibration (`frozen_config.json`), Phase 5 fit-window role discovery + ABM prior-predictive bank generation (`abm_bank.npz`) + ABC-SMC model comparison (`M1`–`M4`), and Phase 6 single-shot holdout evaluation + report (`docs/18-fluid-role-discovery.md`, `docs/roadmap.md`).

**Dependency & Phase Order:**
```text
Phase 0 (Toolchain, Z.1/FWTW Preflight & Section 12 Sign-off)
   │
   ├──► Phase 1 (rust/fluidnet/ Batched Simulator & Parity Tests)
   │
   └──► Phase 2 (src/econostockes/discovery/ Panel & Contenders)
           │
           ▼
        Phase 3 (Bilinear Fit, τ/Hendry Test, VARX, Nulls & InputDSA)
           │
           ▼
        Phase 4 (Stage 0 Calibration on 247 Fit Qtrs & Frozen Thresholds)
           │  [GO/NO-GO: Frozen config & thresholds committed before holdout]
           ▼
        Phase 5 (1953 Q2–2014 Q4 Fit, ABM Bank & Stage 4 ABC-SMC Comparison)
           │  [GO/NO-GO: Posterior & model weights frozen prior to 2015 Q1+]
           ▼
        Phase 6 (Single-Shot 2015 Q1–2026 Q3 Holdout & Docs Update)
```

---

## Phase 0: Toolchain, Z.1/FWTW Preflight & Section 12 Sign-off

**Objective:** Verify PyO3/`maturin` build compatibility under Python `3.14.0`, check optional `sbi`/`torch` wheel availability (locking in NumPy/SciPy ABC-SMC as the guaranteed engine), inventory Z.1/FWTW raw inputs, and settle remaining Section 12 design toggles before writing production code.

### Files
- Inspect: `pyproject.toml`, `experiments/realdata/ns_checks.py`, `data/raw/z1/csv/`, `data/raw/fred/BAA10Y.csv`
- Create (temporary check or config): `results/discovery/preflight_report.json`

### Tasks
1. **Python 3.14 Toolchain Check:**
   - Test installing `maturin` in `.venv` (`uv add --dev maturin` or `uv pip install maturin`) and check `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1` support for Rust `rustc 1.100.1`.
   - Probe whether `torch` / `sbi` install cleanly on Python 3.14 (`uv pip install --dry-run sbi torch`). Regardless of result, implement Stage 4 ABC-SMC directly in NumPy/SciPy (with `sbi` treated only as an optional cross-check if compatible).
2. **Z.1 / FRED / FWTW Raw Data Preflight:**
   - Verify exact series coverage across `1953 Q2 – 2026 Q3` (`294` quarters: `247` fit `1953 Q2 – 2014 Q4`, `47` holdout `2015 Q1 – 2026 Q3`) for all 8 sectors:
     - `15` (households), `10` (nonfin corporate), `11` (nonfin noncorporate), `31` (federal government), `21` (state & local), `70` (banks), `79` or residual `other financial`, `26` (rest of world), plus `89`/`90` discrepancy checks (`-FA905000005/Y`, `4.49%` mean).
   - Check whether pre-sample/early Fed EFA FWTW bilateral weights $w_{ij}$ exist in `data/raw/` or must be represented cleanly as symmetric prior connectivity vs $w_{ij}=1$.
   - Confirm `data/raw/fred/BAA10Y.csv` alignment on `1953 Q2 – 2026 Q3` (note exact start date and missing-value policy pre-sample).
3. **Section 12 Sign-off Toggles (Document in `preflight_report.json`):**
   - Explicitly record owner/preflight decisions on:
     - Disaggregated Fed (`71`) vs `79-70` vs merged `70+79` for `FR`/`FV` decomposition.
     - Whether auxiliary 2-sector corporate sub-panel (`profit share` `FA106060005` and `capex financing gap` `xx5050005`, nonfinancial sectors only) runs as an exploratory appendix only (never mixed into the frozen 8-sector verdict).

### Verification
```bash
uv run python --version
rustc --version && cargo --version
uv run python -c "import numpy, scipy, matplotlib, pytest; print('core ok')"
uv run python -c "from pathlib import Path; print(len(list(Path('data/raw/z1/csv').glob('*.csv'))), Path('data/raw/fred/BAA10Y.csv').exists())"
```

### Go/No-Go Gate
- `maturin` builds a minimal PyO3 module against `.venv` Python `3.14.0` without ABI failures.
- All 294 quarters of Z.1 stocks (`FL`), NSA flows (`FU`), nominal GDP (`Y`), and `BAA10Y` are accounted for without examining `2015 Q1 – 2026 Q3` summary statistics or distributions.

---

## Phase 1: `rust/fluidnet/` Batched Forward Simulator & Parity Tests

**Objective:** Implement the high-throughput Rust simulation crate exposing batched `(batch, T, 8)` NumPy rollouts to Python via PyO3, releasing the GIL during integration (`py.allow_threads`).

### Files
- Create: `rust/fluidnet/Cargo.toml`
- Create: `rust/fluidnet/pyproject.toml` (or workspace `maturin` hook in root `pyproject.toml`)
- Create: `rust/fluidnet/src/lib.rs`
- Create: `rust/fluidnet/src/sim.rs`
- Create: `rust/fluidnet/src/rng.rs`
- Create: `tests/discovery/test_rust_simulator.py`

### Interfaces & Requirements
1. **`SimConfig` / `SimParams` in `sim.rs`:**
   - Supports $N = 8$ (or general $N \in \{8, 9\}$) sectors, `substeps` per quarter (default $\ge 16$ sub-steps per quarter so continuous PDE integrates accurately and boxcar flows average over sub-steps).
   - **Rung 1 (Darcy + Potential):** Asymmetric/symmetric conductance $c_{ij}(t) \ge 0$, scalar potential $\phi_{i,t} = \alpha_i + \kappa \rho_{i,t} + \beta_\phi^\top X^{(\phi)}_{i,t}$ ($\sum_i \alpha_i = 0$; $\kappa$'s sign is left free — fit data shows $-0.0051$/qtr, $t = -3.39$, rich-get-richer feedback, with stability coming from GDP dilution $-g_{Y,t}\rho$).
   - **Rung 2 (Circulation & Viscoelasticity):** Optional antisymmetric Onsager curl matrix $W_{ij} = -W_{ji}$ plus viscoelastic strain memory state $M_{ij,t}$ driven by `3-year credit growth` / strain relaxation.
   - **Rung 3 (Scalar Inertia $\tau$):** Exact discrete exponential integration or sub-stepped first-order lag:
     $$\tau \frac{dQ_{ij}}{dt} + Q_{ij} = Q^{\text{eq}}_{ij}$$
     with $\tau \ge 0$ (`tau == 0.0` falls back cleanly to instantaneous $Q_{ij} = Q^{\text{eq}}_{ij}$).
   - **Rung 4 (Nonlinear Drag):** Switchable constitutive law controlled by `1 / Baa spread`:
     - *Forchheimer:* $q + \beta |q| q$ solved accurately per edge/sub-step.
     - *Bounded Carreau shear-thinning:* $c_{\min} \le c(|q|) \le c_{\max}$.
   - **Conservative Edge Thermal Noise:**
     $$\sigma_{ij} = \sqrt{2 c_{ij} \bar{T}_{ij}}\,\eta_{ij}, \quad \eta_{ij} = -\eta_{ji}$$
     guaranteeing $\sum_i J_{i,\text{noise}} = 0$ machine-exact at every sub-step.
   - **Continuity with GDP Dilution:**
     $$\Delta \rho_{i,t} = -J_{i,t} + S_{i,t} - g_{Y,t}\,\rho_{i,t-1}, \qquad g_{Y,t} = \frac{Y_t - Y_{t-1}}{Y_t}$$
     (`FU` flows are quarterly amounts, not annual rates.)
2. **PyO3 Entrypoint (`src/lib.rs`):**
   - `simulate_batch(...) -> (stocks_end_of_qtr, inflows_boxcar, edge_fluxes_opt)` returning contiguous `float64` `numpy` arrays of shape `(batch, T, N)`.
   - Uses deterministic seeded PRNG (`rng.rs`, e.g., Xoshiro256++ / SplitMix64 per `(seed, batch_idx)`).
   - Releases Python GIL (`py.allow_threads`) across the entire batch loop.

### Verification
- **Rust unit tests:**
  ```bash
  cargo test --manifest-path rust/fluidnet/Cargo.toml
  ```
  Verify:
  1. Zero-sum edge noise conservation ($\max_t |\sum_i J_{i,t}| < 10^{-12}$).
  2. $\tau \to 0$ limit matches algebraic Darcy to $< 10^{-10}$.
  3. Continuity equation mass balance ($\rho_t - \rho_{t-1} = -J_t + S_t - g_{Y,t}\rho_{t-1}$ with $g_{Y,t} = (Y_t - Y_{t-1}) / Y_t$).
- **Python parity & benchmark tests:**
  ```bash
  uv run maturin develop --manifest-path rust/fluidnet/Cargo.toml --release
  uv run pytest tests/discovery/test_rust_simulator.py -v
  ```
  Verify deterministic reproducibility across seeds and Python vs Rust parity to `< 1e-10` on synthetic test graphs.

### Go/No-Go Gate
- All `cargo test` and `test_rust_simulator.py` assertions pass (`1e-10` parity and conservation invariants).
- Batch of `256` simulations $\times 247$ quarters runs in well under `1s` on laptop CPU.

---

## Phase 2: `src/econostockes/discovery/` Z.1 Panel & Universal Contenders

**Objective:** Build the data ingestion and feature engineering layer extracting observed stocks, flows, source forcing, GDP dilution, and lagged contender panels from Z.1 and FRED, strictly respecting the `1953 Q2 – 2014 Q4` fit/holdout boundary.

### Files
- Create: `src/econostockes/discovery/__init__.py`
- Create: `src/econostockes/discovery/panel.py`
- Create: `src/econostockes/discovery/contenders.py`
- Create: `tests/discovery/test_panel.py`
- Create: `tests/discovery/test_contenders.py`

### Interfaces & Requirements
1. **`panel.py`:**
   - `load_discovery_panel(max_quarter: str = "2014Q4", allow_holdout: bool = False) -> DiscoveryPanel`:
     - Guardrail parameter `allow_holdout: bool = False` — raises `RuntimeError` if `max_quarter > "2014Q4"` and `allow_holdout` is `False`.
     - Extracts:
       - `rho`: $(FL_{xx4090005} - FL_{xx4190005}) / Y_t$ (`8` sectors).
       - `J_obs`: financial-account net funds inflow $J_{i,t} = -(FU^A_{i,t} - FU^L_{i,t}) / Y_t$ (`4090005 - 4190005`, `i = 1..8`; quarterly amounts, not annual rates) and 9th slack node $J_{9,t} = -\sum_{i=1}^8 J_{i,t}$ taking no part in the fluid law (instead of subtracting cross-sector mean).
       - `S_obs`: fixed Source forcing $[\Delta(FL^A_i - FL^L_i) - (FU^A_i - FU^L_i)] / Y_t$ (explicitly excluding `new credit`).
       - `g_Y`: nominal GDP growth rate $(Y_t - Y_{t-1}) / Y_t$ entering GDP dilution.
       - `continuity_residual`: verifies exact empirical stock-flow continuity balance $\Delta \rho_{i,t} - (-J_{i,t} + S_{i,t} - g_{Y,t}\rho_{i,t-1})$ and asserts the identity closes to rounding for every sector and quarter.
     - Pre-defines era slices: `("1953Q2", "1973Q4")` (83 qtrs), `("1974Q1", "1994Q4")` (84 qtrs), `("1995Q1", "2014Q4")` (80 qtrs).
2. **`contenders.py`:**
   - `build_contender_tensors(panel: DiscoveryPanel, fit_stats: FitStandardization | None = None) -> ContenderSet`:
     - Fits standardization `(mean, std)` **exclusively** on `1953 Q2 – 2014 Q4` (`fit_stats is None` raises if holdout rows are present).
     - Constructs universal 8-sector lagged (`t-1`) features:
       - **Potential $\phi$ contenders (4 universal `1953 Q2+` contenders):** `gross_saving_gdp` (`xx6000105`, available for all 8 sectors from 1946), `net_fin_worth_gdp` ($\kappa\rho$, sign free), `leverage_ratio` ($L_i / A_i$), `val_return_4q_lag` (`capex financing gap` `xx5050005` is excluded here and moved to the optional §12 corporate sub-panel).
       - **Conductance $c_{ij} \ge 0$ contenders:** Gravity kernel $w_{ij} \cdot \psi(\text{size}_i, \text{size}_j) \cdot \gamma(\text{macro})$ combining `1 / Baa spread_{t-1}` and pairwise mass $\sqrt{((A_i+L_i)/Y)_i ((A_j+L_j)/Y)_j}$, paired with both static/FWTW weights $w_{ij}$ and uniform $w_{ij}=1$.
       - **Heat $T_i \ge 0$ contenders:** Lagged `t-5:t-1` `gross_turnover_vol` and `val_return_4q_vol`.
       - **Viscoelastic memory contender:** Lagged `3-year credit growth`.
     - Zero look-ahead guarantee tested by mutating future quarters `t+k` and asserting features at `t` remain bit-identical.

### Verification
```bash
uv run pytest tests/discovery/test_panel.py tests/discovery/test_contenders.py -v
```
- Assert 8-sector + 9th slack node sum $\sum_{i=1}^9 J_{i,t} = 0$ to $10^{-14}$ and the continuity identity $\Delta \rho_{i,t} = -J_{i,t} + S_{i,t} - g_{Y,t}\rho_{i,t-1}$ closes to rounding for every sector and quarter.
- Assert no NaN/Inf across all 247 fit quarters (`1953 Q2 – 2014 Q4`).
- Assert causal lag invariance (perturbing `t+1..T` leaves contender slice at `t` unchanged).
- Assert holdout guard raises `RuntimeError` unless explicitly unlocked.

### Go/No-Go Gate
- All panel accounting identities hold within known Z.1 rounding/discrepancy tolerance; holdout lock passes; causal invariance tests pass.

---

## Phase 3: Bilinear Discovery, Exponential $\tau$ / Hendry Test, `VARX`, Block Surrogates & InputDSA

**Objective:** Implement every statistical estimator, baseline competitor, null generator, and structural trajectory distance defined in Sections 5, 7, 9, and 10 of the design spec.

### Files
- Create: `src/econostockes/discovery/fit.py`
- Create: `src/econostockes/discovery/nulls.py`
- Create: `src/econostockes/discovery/varx.py`
- Create: `src/econostockes/discovery/spectral.py`
- Create: `src/econostockes/discovery/compare.py`
- Create: `tests/discovery/test_fit_and_nulls.py`
- Create: `tests/discovery/test_varx_and_dsa.py`

### Interfaces & Requirements
1. **`fit.py` (Flux Ladder Rungs 1–4 & One-Role-Per-Variable Exclusion):**
   - **Rung 1 (Joint Reduced-Rank Bilinear Darcy):** Fits $(\alpha_i, \kappa, \beta_\phi, \theta_c)$ under $\sum_i \alpha_i = 0$, $\text{Var}(\phi) = 1$, $c_{ij,t}(\theta_c) \ge 0$ using alternating/L-BFGS-B optimization with sparse regularization and stability across the 3 balanced fit eras (`1953–73`, `1974–94`, `1995–2014`). Enforces the **one-variable-one-role exclusivity rule** (candidate appearing dominant in multiple roles without consistent winner across eras is flagged `"not identified"`).
   - **Rung 2 (Circulation & Viscoelasticity):** Adds antisymmetric Onsager curl $W_{ij} = -W_{ji}$ (via Hodge/edge projection test against zero curl) and `3-year credit growth` strain relaxation.
   - **Rung 3 (Exponential $\tau$ & Hendry/Sargan Test):** Fits homogeneous scalar inertia $\tau$ via exact discrete exponential integration and executes the Hendry/Sargan common-factor ($\text{COMFAC}$) Wald/LR test against unrestricted AR(1) residuals to distinguish genuine physical flow inertia from omitted dynamics.
   - **Rung 4 (Nonlinear Drag Split):** Evaluates Forchheimer ($q + \beta |q| q$) vs bounded Carreau ($c_{\min} \le c(|q|) \le c_{\max}$) conditioning on `1 / Baa spread_{t-1}`.
2. **`varx.py` (`M3` Baseline):**
   - Vector autoregression with exogenous `S_{i,t}` and `1 / Baa spread_{t-1}` (`VARX(p)`, $p \in \{1, 2, 4\}$).
   - Edge/lag selection via $O(\log N / N)$ sparsity-consistent BIC (and ridge fallback), evaluated with identical rolling/multi-step forecast horizons as the fluid PDE.
3. **`nulls.py` (Random-Walk / Diffusion & Phase Surrogates):**
   - **Null baselines:** Random walk + single-sector / graph-blind diffusion benchmark + block-bootstrapped Z.1 inflow permutations (circular block bootstrap matching quarterly autocorrelation scale).
   - **Laplacian-spectral & Dirichlet-energy surrogates:** Computes normalized graph Dirichlet energy $E_D(\phi_t) = \frac{\phi_t^\top L_t \phi_t}{\|\phi_t\|^2}$ and compares against eigenspectrum-matched random potentials and sector-label permutations.
4. **`spectral.py` & `compare.py` (InputDSA & ABC-SMC):**
   - **`spectral.py`:** Implements **InputDSA** (Dynamic Similarity Analysis over DMD/HAVOK Koopman embeddings or HAVOK singular vector Procrustes + Wasserstein/cosine spectral distance) comparing observed Z.1 joint `(rho, J)` trajectories against `M1` (discovered network Navier–Stokes ladder), `M2` (Darcy with $\kappa\rho$ feedback + sources), `M3` (`VARX`), and `M4` (ABM).
   - **`compare.py`:** Pure NumPy/SciPy Sequential Monte Carlo ABC (**ABC-SMC**) with adaptive tolerance schedule ($\epsilon_1 > \dots > \epsilon_K$), weighted importance sampling, and posterior model probabilities $P(M_k \mid y_{1953\text{--}2014})$ + Bayes factors across `M1`, `M2`, `M3`, `M4`.

### Verification
```bash
uv run pytest tests/discovery/test_fit_and_nulls.py tests/discovery/test_varx_and_dsa.py -v
```
- **Synthetic Recovery Tests:**
  - Generate synthetic data from `rust/fluidnet` with known ground-truth $(\beta_\phi, \theta_c, \tau, W, \beta_{\text{drag}})$; assert Rung 1–4 recovers the true active role variables ($> 90\%$ rank accuracy), rejects synthetic null covariates, passes $\text{COMFAC}$ when true $\tau > 0$ and fails $\text{COMFAC}$ on pure AR(1) measurement error.
  - Assert ABC-SMC assigns $> 0.80$ posterior weight to `M1` on synthetic `M1` data and $> 0.80$ to `M3` on synthetic `VARX` data.
  - Assert `InputDSA(X, X) == 0` and detects permutation/topology scrambling cleanly.

### Go/No-Go Gate
- 100% pass on synthetic recovery, Hendry/Sargan $\text{COMFAC}$ discrimination, and ABC-SMC model-recovery confusion matrix checks.

---

## Phase 4: Stage 0 Calibration (`247` Fit Qtrs) & Frozen Thresholds

**Objective:** Run pre-specified Stage 0 calibration strictly on `1953 Q2 – 2014 Q4` (`247` quarters) to fix shrinkage/regularization hyperparameters, block sizes, role-identification thresholds, ABM summary statistics, and ABC-SMC tolerance schedules before any full fit comparison or holdout touch.

### Files
- Create: `experiments/discovery/stage0_calibrate.py`
- Create (generated artifact): `results/discovery/frozen_config.json`
- Create: `tests/discovery/test_stage0_gate.py`

### Tasks
1. Implement `experiments/discovery/stage0_calibrate.py`:
   - Reads **only** `1953 Q2 – 2014 Q4` (`allow_holdout=False`).
   - Calibrates and locks via rolling-origin / era-blocked CV inside `1953–2014`:
     - Bilinear regularization penalties $(\lambda_\phi, \lambda_c)$ and minimum cross-era sign-stability score required to label a variable as identified.
     - Block-bootstrap block length $b$ (Politis–White / autocorrelation decay on fit residuals).
     - `VARX` lag order $p$ and BIC penalty weight.
     - `InputDSA` delay-embedding / rank truncation $(d, r)$ and ABC-SMC summary statistic weights & $\epsilon$ schedule.
     - Stage 0 **go/no-go SNR floor** (verifying that true signal variance exceeds Z.1 discrepancy residual variance at pre-specified effect size).
   - Writes cryptographic/versioned `results/discovery/frozen_config.json` including git SHA, feature means/SDs (`1953–2014`), and exact decision thresholds.
2. Add `tests/discovery/test_stage0_gate.py` validating `frozen_config.json` schema, checksum, absence of any holdout metadata, and non-degenerate parameter bounds.

### Verification
```bash
uv run python -m experiments.discovery.stage0_calibrate
uv run pytest tests/discovery/test_stage0_gate.py -v
```

### Go/No-Go Gate
- `frozen_config.json` exists, passes `test_stage0_gate.py`, and confirms SNR floor on `1953–2014` passes without tuning on holdout.

---

## Phase 5: `1953 Q2–2014 Q4` Fit, ABM Bank Generation & Stage 4 ABC-SMC Comparison

**Objective:** Execute full role discovery on the fit sample (`1953 Q2 – 2014 Q4`), build the Python ABM (`M4`) prior-predictive trajectory bank, and compute full in-sample + ABC-SMC posterior comparisons across `M1`–`M4`.

### Files
- Create: `experiments/discovery/run_fit.py`
- Create: `experiments/discovery/build_abm_bank.py`
- Create: `experiments/discovery/stage4_compare.py`
- Generated outputs:
  - `results/discovery/fit_roles.json` (verdicts per term: $\rho$, $\phi$, $c_{ij}$, $S$, $T$, plus Rung 1–4 diagnostics and era breakdown)
  - `results/discovery/abm_bank.npz` (200–500 LHS ABM rollouts mapped onto 8-sector observable summaries)
  - `results/discovery/stage4_abc_fit.json` (posterior model probabilities $P(M_1..M_4 \mid y_{\text{fit}})$, InputDSA distances, Dirichlet/null $p$-values)

### Tasks
1. **`run_fit.py`:**
   - Loads `frozen_config.json` and runs Rungs 1–4 on `1953 Q2 – 2014 Q4` and per-era (`1953–73`, `1974–94`, `1995–2014`). Reports the era-sign gate as specified (no significant opposite sign in `1953–73`) and, beside it, strict same-sign consistency across all three eras (disclosed sensitivity check).
   - Runs conservative noise / heat $T_i$ fit checking edge thermal variance vs transaction turnover & valuation volatility.
   - Runs Dirichlet-energy and block-permutation nulls to assign graded evidence + pass/fail verdict per fluid role.
2. **`build_abm_bank.py`:**
   - Uses existing `experiments/common.py` `run_pool` across Python LHS parameter draws (`200–500` runs, multi-core, reproducible seeds).
   - Maps ABM market/sector aggregates into comparable dimensionless stock/inflow/dispersion trajectories matching Z.1 observability (`results/discovery/abm_bank.npz`).
3. **`stage4_compare.py`:**
   - Compares `M1` (discovered network Navier–Stokes ladder), `M2` (Darcy with $\kappa\rho$ feedback + sources), `M3` (`VARX`), and `M4` (ABM bank) (plus random-walk / single-sector null checks) on `1953–2014` using Rust batched rollouts (`rust/fluidnet`), `InputDSA` trajectory distances and ABC-SMC posterior weights for all four (Criterion A), and multi-horizon RMSE/CRPS for the Z.1-native models `M1`–`M3` and the random walk only (Criterion B; `M4` has no conditioned forecast from Z.1 states).
   - Locks final frozen model checkpoints prior to Phase 6.

### Verification
```bash
uv run python -m experiments.discovery.run_fit
uv run python -m experiments.discovery.build_abm_bank --n-runs 300
uv run python -m experiments.discovery.stage4_compare
```
Confirm outputs exist, contain zero NaNs, and satisfy conservation + holdout-exclusion assertions (`last_quarter == "2014Q4"` in all artifacts).

### Go/No-Go Gate
- All `fit_roles.json`, `abm_bank.npz`, and `stage4_abc_fit.json` artifacts are generated and inspected; every threshold and model parameter is frozen before touching `2015 Q1 – 2026 Q3`.

---

## Phase 6: Single-Shot `2015 Q1–2026 Q3` Holdout, `docs/18-fluid-role-discovery.md` & `docs/roadmap.md`

**Objective:** Execute the strictly single-shot holdout test on `2015 Q1 – 2026 Q3` (`47` quarters), separating overall, ex-COVID (`2015–2019`, `2022–2026 Q3`), and pandemic (`2020–2021`) regimes, then write the final stage report and update the project roadmap.

### Files
- Create: `experiments/discovery/run_holdout.py`
- Generated output: `results/discovery/holdout_results.json`
- Create: `docs/18-fluid-role-discovery.md`
- Edit: `docs/roadmap.md`

### Tasks
1. **`run_holdout.py`:**
   - Explicitly requires CLI flag `--confirm-frozen` and verifies `frozen_config.json` + Phase 5 checkpoints exist untouched before setting `allow_holdout=True`.
   - Evaluates **zero-refit** out-of-sample predictions across `2015 Q1 – 2026 Q3` (`47` quarters), plus explicit sub-period breakdowns:
     - Full holdout (`2015 Q1 – 2026 Q3`)
     - Ex-COVID normal regimes (`2015–2019` and `2022–2026 Q3`)
     - Pandemic shock (`2020–2021`)
   - Reports role stability out-of-sample, out-of-sample predictive log-score / RMSE / CRPS, `InputDSA` distance, and Diebold–Mariano checks for `M1` vs `M2` (Darcy), `M3` (`VARX`) and the random walk (Criterion B), and ABC posterior predictive checks plus MMD against `M4` (`ABM`) on the holdout summary vector (Criterion A only).
2. **Documentation & Synthesis:**
   - Author [docs/18-fluid-role-discovery.md](file:///home/joker/Projects/econostockes/docs/18-fluid-role-discovery.md) documenting exact observed results per fluid term ($\rho$, $\phi$, $c_{ij}$, $S$, $T$, inertia $\tau$, curl $W$, nonlinear drag), honest failures / `"not identified"` outcomes, `M1`–`M4` comparison, and holdout ex-COVID vs pandemic behavior.
   - Update [docs/roadmap.md](file:///home/joker/Projects/econostockes/docs/roadmap.md) with Stage 18 / Fluid Role Discovery entry and status.

### Verification
```bash
uv run python -m experiments.discovery.run_holdout --confirm-frozen
uv run pytest tests/discovery/ -v
```

### Final Acceptance Criteria
- Complete test suite under `tests/discovery/` passes after final code edits (`100%` pass, no skipped or relaxed assertions).
- Holdout evaluation ran **once** with `frozen_config.json` checksum verified unchanged before and after execution.
- `docs/18-fluid-role-discovery.md` and `docs/roadmap.md` accurately reflect every observed table, negative result, and holdout split in `results/discovery/`.

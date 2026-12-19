# Fluid role discovery: design

Date: 2026-12-13. Status: revised after 3-seat council review (2026-12-13); ready for owner sign-off.

Sources: `docs/reports/Equation discovery for fluid economics.md` (architecture, section "A five-stage pipeline"), `docs/fluid-definitions.md` (adapted definitions and initial tests), `experiments/realdata/ns_checks.py` and `ns_definitions.py` (US data checks so far).

Marking: **[owner]** is what the owner said or chose. **[proposal]** is my call (including consensus council fixes), open to correction.

## 1. Intent

The owner's hypothesis **[owner]**: capital behaves like a fluid. Economic actors are nodes whose parameters have Navier–Stokes analogues ("depression, heat, etcetera"); a well-doing sector or firm is a depression that capital flows into; the reasoning scales up. The goal is a fluid model that is realistic or beats the agent model at simulating economic and capital flows, judged against real data, and that can later find anomalies and do "predictive maintenance" on an economy at large scale.

The owner asked for a method that defines the terms accurately from data instead of by guesswork, recent and research grade, or a new architecture; and chose the **new architecture** **[owner]**.

What this builds: a pipeline that takes the observed Z.1 accounting balance as fixed, treats the behavioral fluid roles (potential, conductance, temperature) and flux laws as **slots**, tests a short list of universally measured economic **contenders** for each slot, and decides from US data which contender fills each slot, how strongly, and which slots stay empty. "No economic variable behaves like this term" is an allowed, pre-registered answer.

## 2. What is known already

- US data on disk in `data/raw/` (gitignored): Fed Z.1 (`z1/`) and `BAA10Y.csv` (`fred/`, starting `1953 Q2`) give **294 quarters** total (`1953 Q2 – 2026 Q3`), split into **247 fit quarters** (`1953 Q2 – 2014 Q4`) and **47 holdout quarters** (`2015 Q1 – 2026 Q3`). (`~225` quarters in prior exploratory checks came from `--start 1970`.)
- **Z.1 data constraints verified on disk **[proposal]**:**
  - `FA` net-lending flows are seasonally adjusted annual rates (`SAAR`), while `FL`/`FR`/`FV` are not seasonally adjusted (`NSA`; `mean |FA/4 - FU| = $33B/qtr` for Households, `$51B/qtr` for Domestic Financial).
  - Net lending across the 8 `SECTORS` does not sum to zero: the Z.1 instrument discrepancy (`-FA905000005/Y`) has `mean |.| = 4.49%` of GDP (`max = 34.7%`).
  - `banks (70)` and `other financial (79 - 70)` lack separate `FR` (revaluation), `FV` (other volume), and Net Worth (`FL70209...`) series; corporate profits (`FA106060005`) exists only for nonfinancial corporations (`10`).
- At quarterly resolution, flows show no inertia: deviations relax in `0.5–2.4` quarters (`AR(2)` roots are real). Darcy-type flow (potential difference × conductance) fits gross corporate debt incurred since `1970`, whereas corporate net borrowing flips sign in `1953–1969` under Bretton Woods / Regulation Q (`-0.51`, `t = -1.61` vs `+0.26`, `t = +2.09` in `1970–2007` and `+1.57`, `t = +2.28` in `2008–2014`). Holding gains are ~7× household net lending.
- The research found no published study of equation discovery on flow-of-funds data, and no economic study that passed an out-of-sample test. A clean answer either way would be new.
- "No inertia" at this resolution is the low-Reynolds (Stokes/Darcy) limit of Navier–Stokes, a regime rather than a refutation. Inertia faster than ~2 quarters cannot be seen in Z.1.

## 3. Goals, non-goals, anti-goals

Goals:
- For each behavioral slot (potential, conductance, temperature) and flux rung, a pass/fail verdict (which contender fills it, with inclusion probability, or empty) plus graded evidence.
- For inertia, a 2D detection floor: the smallest relaxation time $\tau$ the pipeline could have detected as a function of empirical Darcy SNR.
- A quantitative comparison of whole models on US data (`M1` network Navier–Stokes, `M2` Darcy with state feedback, `M3` matched `VARX`, `M4` prior-predictive agent model bank) across dynamical realism and rolling-origin forecasting.
- Fast network simulators in Rust **[owner]** (`rust/fluidnet`) shared consistently across Stages 0, 3, and 4.

Non-goals (this design):
- Porting the Python agent model (`~10.9k` LOC core across `30` files, `134` test files) to Rust **[proposal]**.
- The anomaly / early-warning system (comes after roles settle).
- Monthly data, other countries, firms or banks as nodes.
- Rewriting the blog post (follows the result).

Anti-goals (would make it a failure even if it runs):
- "Discovering" a Z.1 bookkeeping identity (`ΔNet Worth = Net Lending + Reval + Ovol`) and mistaking it for a physical law **[proposal]**.
- A Navier–Stokes form forced by the library or by failing to separate AR(1) residual autocorrelation from physical inertia $\tau$ **[proposal]**.
- Any choice tuned on `2015 Q1 – 2026 Q3`, or any forward simulation that leaks realized future contenders/sources **[proposal]**.
- Calling a term absent when Stage 0 shows no power to detect it.
- Language-model or neural priors that already bake in the fluid hypothesis.

## 4. Approaches

Considered (report, section "Neural fields and LLM priors fail"):

1. **Existing sparse discovery alone** (ensemble SINDy on the sector graph). Fast and published, but treats fields as observed directly rather than discovering which contenders form potential vs conductance.
2. **The revised five-stage architecture.** Stage 0 calibration on synthetic data (`247` quarters, colored noise, boxcar flows) $\rightarrow$ joint Stage 1+2 sparse role + flux recovery $\rightarrow$ Stage 3 four-test gate & DMDc spectral check $\rightarrow$ Stage 4 whole-model comparison.
3. Neural latent-coordinate methods (SINDy autoencoders, PINNs, LLM-guided symbolic regression). Dropped: sample-starved at `N = 247` and carry strong priors.

Chosen: **2** **[owner]**.

## 5. The model being tested **[proposal — revised after council]**

### Nodes, Edges & Exact Z.1 Continuity (Fixed Up Front)

Nodes: the 8 sectors of `ns_checks.SECTORS` (`15` Households, `10` Nonfin Corp, `11` Nonfin Noncorp, `31` Federal Gov, `21` State/Local Gov, `70` Banks, `79-70` Other Financial, `26` Rest of World). Edges: the complete graph $K_8$ (`28` pairs) weighted by $w_{ij}$ (`w_ij = 1` vs static/pre-sample Fed EFA from-whom-to-whom weights tested directly from the start).

- **Cycle-space identifiability note:** On $K_8$, the incidence operator $B \in \mathbb{R}^{8 \times 28}$ has $\operatorname{rank}(B) = 7$, leaving **$21$ divergence-free cycle (intermediation loop) modes unobserved** in sector net lending. Individual bilateral edge flows $q_{ij}$ cannot be inferred uniquely from node sums alone.
- **Sign & Discrepancy Correction (revised 2026-12-13 after data check):** Net lending is positive when a sector acquires net claims (sends funds out) and negative when it borrows (draws funds in). Net funds inflow is built from the **financial account** (`FUxx4090005 − FUxx4190005`), not from capital-account net lending (`FUxx5000005`): the two differ per sector by up to `0.0062` of GDP a quarter (other financial, against a mean |flow| of `0.0068`), and only the financial account closes exactly with $S$ below. `FU` flows are **quarterly amounts, not annual rates** (`FA / FU = 4.0`), so no division by 4 is applied:
  $$J_{i,t} \equiv -\frac{FU^{A}_{i,t} - FU^{L}_{i,t}}{Y_t} = \sum_{j \neq i} Q_{ij,t} \quad (i = 1..8), \qquad J_{9,t} \equiv -\sum_{i=1}^{8} J_{i,t}$$
  so low potential $\phi_i$ ("depression", $\phi_j > \phi_i$) produces positive inflow $J_{i,t} > 0$. The 8-sector sum (the Z.1 instrument discrepancy) is carried by a **9th slack node** that takes no part in the fluid law; subtracting the cross-sector mean is not used, because it breaks each sector's identity. **Owner decision [2026-12-15], made after seeing the Stage 0 no-go:** the slack is a real but unmeasured counterpart (flows to and from something Z.1 does not record), not measurement error inside each sector's $J_i$. Its exchange is carried along the all-ones direction (an equal share per sector), so it does not enter the $\mathbf{1}^\perp$ subspace where the Darcy law lives. Under the first reading (independent sector errors summing to the slack) the pre-declared gate failed: margin 0.246, largest feasible SNR 0.23. That result is reported beside the rerun.
- **Fixed State ($\rho$) and Source ($S$), plus GDP Dilution:** To prevent rediscovering Z.1's stock-flow bookkeeping identity, **density $\rho$ and source $S$ are fixed directly from Z.1 accounting** across all 8 sectors (`1953 Q2+`):
  - **Density $\rho_{i,t}$:** Net financial position / 4-quarter GDP, `(FLxx4090005 - FLxx4190005) / Y_t`.
  - **Source $S_{i,t}$:** Net valuation + other volume residual, $[\Delta(FL^A_i - FL^L_i) - (FU^A_i - FU^L_i)] / Y_t$ (computable for all 8 sectors even where `FR`/`FV` are missing; **`new credit` is removed from Source** because across closed sectors it nets inside $J_i$ and double-counts debt creation).
  - **Exact continuity with nominal-GDP dilution:**
    $$\Delta \rho_{i,t} = -J_{i,t} + S_{i,t} - g_{Y,t}\,\rho_{i,t-1}, \qquad g_{Y,t} = \frac{Y_t - Y_{t-1}}{Y_t}$$
    (exact by construction: $S$ is the residual of the same financial-account flows that define $J$).
    Including $-g_{Y,t}\rho_i$ is mandatory: on `1953–2014` Household data ($\bar{\rho}_{15} = 2.96$), nominal GDP dilution averages **`-17.8%` of GDP/yr** (`3.2×` Household net lending).

### Closed-Loop Equation of State & Behavioral Slots (All Strictly Lagged `t-1`)

Every contender entering the discovered fields $(\phi, c, T)$ is **strictly lagged (`t-1`)**, **defined for all 8 sectors from `1953 Q2`** (no zero-padded missing sectors), and standardized using **`1953 Q2 – 2014 Q4`** means/SDs only. **Node fixed baseline potentials $\alpha_i$** ($\sum_i \alpha_i = 0$) absorb permanent institutional savers/borrowers/conduits so static sector roles do not bias dynamic slopes.

Potential includes an endogenous equation-of-state feedback $\kappa\rho_{i,t-1}$, so free rollouts need no realized future macro series. **The sign of $\kappa$ is left free.** On `1953 Q2 – 2014 Q4` with sector intercepts, inflow $J$ falls as lagged net worth rises (`−0.0051` per quarter, `t = −3.39`): $\kappa > 0$, a destabilizing (rich-get-richer) feedback, matching the first checks (indebted sectors keep borrowing). Rollouts stay bounded because GDP dilution ($-g_Y\rho$, about `−0.016 ρ` a quarter) outweighs it; stability is attributed to dilution, not to $\kappa\rho$.
$$\phi_{i,t-1} = \alpha_i + \kappa\,\rho_{i,t-1} + \beta_\phi^\top X^{(\phi)}_{i,t-1}, \qquad \sum_i \alpha_i = 0$$

| Slot | Role | Status | Contenders (universal 8-sector `1953 Q2+`, strictly lagged `t-1`) |
|---|---|---|---|
| **Density $\rho$** | Stored stock / GDP | **Fixed Z.1 state** | Net financial worth / GDP (`(FLxx4090005 - FLxx4190005)/Y`); feeds $\phi$ via $\kappa\rho$ and mass in $c_{ij}$ |
| **Source $S$** | Non-flow valuation forcing | **Fixed Z.1 residual** | Measured net revaluation + other volume change (`Δ(FL^A - FL^L) - (FU^A - FU^L)`)/`Y` (`new credit` dropped) |
| **Potential $\phi$** | Cross-sector pull (`low = depression`) | **Discovered** | (1) `gross saving / GDP` (universal surplus proxy replacing corporate-only profits; `xx6000105` exists for all 8 sectors from 1946); (2) `net financial worth / GDP` ($\kappa\rho$ feedback, sign free); (3) `leverage ratio` (`L_i / A_i`); (4) `lagged 4-qtr valuation return` (`Σ_{1..4} S / A`, replacing missing `ROA` and macro-invariant `yield`). `capex financing gap` is not universal (`xx5050005` is missing for banks, other financial and rest of world) and moves to the corporate sub-panel (§12) |
| **Conductance $c_{ij} \ge 0$** | Pairwise coupling / ease of flow | **Discovered (gravity kernel)** | $c_{ij,t-1} = w_{ij}\,\psi(\text{size}_{i,t-1},\text{size}_{j,t-1})\,\gamma(\text{macro}_{t-1})$ over: `1 / Baa spread_{t-1}`; pairwise mass $\sqrt{((A_i+L_i)/Y)_i((A_j+L_j)/Y)_j}$; static/pre-sample Fed EFA FWTW weights $w_{ij}$ (vs $w_{ij}=1$) |
| **Temperature $T_i \ge 0$** | Edge fluctuation scale | **Discovered (non-circular)** | Strictly lagged (`t-5:t-1`): `gross transaction turnover volatility` and `4-qtr valuation-return volatility`, entering as conservative antisymmetric edge noise $\sqrt{2 c_{ij}\bar{T}_{ij}}\,\eta_{ij}$ ($\eta_{ij} = -\eta_{ji}$) |

### Nested Flux Ladder (Restructured for Identifiability)

1. **Rung 1 — Reduced-rank bilinear Darcy:** $Q_{ij} = c_{ij,t-1}(\phi_{j,t-1} - \phi_{i,t-1})$ with $c_{ij} \ge 0$ and $\operatorname{Var}(\phi) = 1$ (resolving sign and scale ambiguity), fitted **jointly** across contenders and edge law rather than running Stage 1 in isolation.
2. **Rung 2 — Non-gradient circulation / Viscoelastic memory:** Adds either **antisymmetric Onsager circulation** ($W_{ij} = -W_{ji}$, capturing cyclical intermediation while conserving node balances) and/or **viscoelastic strain memory** (moving `3-year credit growth` $\Delta_{12}(L_i/Y)_{t-1}$ here), replacing scalar advection which was collinear with `sector size`.
3. **Rung 3 — Homogeneous inertia ($\tau$):** $\tau\,\dot{q}_{ij} + q_{ij} = Q^{\text{Darcy}}_{ij}$ (`scalar τ ≥ 0`, commuting with $B$ so node balances close cleanly: $\tau\,\dot{J}_i + J_i = \sum_j Q^{\text{Darcy}}_{ij}$), tested with an explicit **Hendry/Sargan common-factor check** (absence of $+\tau\dot{U}^{\text{Darcy}}$) so Z.1 residual autocorrelation isn't mislabeled as inertia.
4. **Rung 4 — Nonlinear rheology (diagnostic upper rung):** Splits opposing signs cleanly into **Forchheimer drag** ($q + \beta |q|q$) vs bounded **Carreau shear-thinning** ($c_{\min} \le c(|q|) \le c_{\max}$), tested *after* controlling for exogenous `1 / Baa spread`, with explicit caveat that hidden 21-DOF cycle flows $q_{\text{curl}} \in \ker(B)$ shift edge operating points.

Total fitted parameters remain well under `50`.

## 6. The five stages **[proposal — revised after council]**

**Stage 0: calibration on synthetic data.** Rust simulators generate **247-quarter** panels matching real Z.1 temporal structure (end-of-quarter stocks `FL` and boxcar quarter-averaged flows `FA/FU` + GDP dilution $-g_Y \rho_i$) from: Darcy (`Rung 1`) with **AR(1)-colored residuals + Z.1 discrepancy noise**, (after the 2026-12-15 owner decision: the discrepancy enters along the all-ones direction only, and the residual noise is coloured to match the real fit-window residual persistence), the inertial model (`Rung 3`) with planted $\tau$, and the agent model bank. Pipeline calibration outputs contender recovery rates and a **2D detection floor** $\tau_{\min}(\text{SNR}_{\text{Darcy}})$. Stage 0 thresholds, `1953–2014` standardization constants, and holdout definitions are frozen before fitting US data. **Owner decision [2026-12-15], made after seeing the Stage 0a-2 result:** the penalty one-SE rule uses a *paired* standard error (the spread of each setting's fold-by-fold loss difference from the best setting), because the unpaired SE, inflated by the 1953–63 fold, put all 63 grid settings inside the band and selected an empty Darcy fit. The unpaired selection is reported beside the rerun. A second owner decision the same day: when several in-band settings give the identical real fit (a plateau), the smallest penalty in the plateau is taken, because the 'simplest' tie-break otherwise set the conductance penalty to the top of the grid and left conductance untestable. This was decided after the Stage 0 output had recorded which real terms the rung-1 fit selects, and is disclosed as such.

**Stages 1 + 2: joint role encoder & flux estimation.** Because latent $\phi$ and $c$ have no standalone target outside the flux equation, Stages 1 and 2 fit the **rank-1 bilinear outer product** $\beta_c \beta_\phi^\top$ jointly with sparse penalties and block-bootstrap bagging over quarters ($c_{ij} \ge 0$). Fitting uses exact quarterly balances directly for algebraic **Rungs 1–2** (avoiding multi-quarter WSINDy test functions that smooth out DOF on already-integrated Z.1 flows), **exact discrete exponential integration** for **Rung 3** ($\tau \sim 0.5\text{–}2$ qtrs), and short-window weak-form integrals reserved for nonlinear **Rung 4**.

**Stage 3: four-test gate, graded evidence & spectral check.** Every slot contender and flux rung receives both a pass/fail gate and full graded evidence. Passing requires all four:
1. Block-bootstrap inclusion probability $\ge$ frozen Stage 0 threshold ($\approx 0.8$), with no contender role-swapping across slots (else `"not identified"`).
2. Beats the `95th` percentile of **detrended block phase-randomized surrogates** (holding $J(t)$ fixed while jointly randomizing contender blocks $X(t)$ for Rungs 1–3; multivariate Prichard–Theiler IAAFT across $(J, X)$ for Rung 4) and sector-shuffled surrogates.
3. Beats a matched-complexity **`VARX` and random walk** in rolling multi-quarter **free simulation** (e.g., $h \in \{1, 2, 4, 8\}$ quarters), with **symmetric conditioning on $t_0$-available information only** (using autonomous $\rho$-updates and a shared exogenous AR/VARX process for spreads/sources—never oracle future values).
4. **Era sign consistency across balanced ~80-quarter eras (`1953 Q2–1973 Q4`, `1974 Q1–1994 Q4`, `1995 Q1–2014 Q4`):** Same sign across the two post-deregulation eras (`1974–94`, `1995–2014`) and no statistically significant opposite sign ($|t| > 1.96$) under Bretton Woods / Regulation Q (`1953–73`), replacing the underpowered 28-quarter `2008–2014` window. **Disclosure [owner, 2026-12-13]:** the `|t| ≤ 1.96` allowance for `1953–73` was set after seeing `t = −1.61` for corporate net borrowing in `1953–69`. Strict same-sign consistency across all three eras is reported beside it as a sensitivity check.

Plus a spectral check using **input-conditioned DMDc / InputDSA** on the 7D $\mathbf{1}^\perp$ subspace (checking continuous-time embeddability and comparing against macro-conditioned surrogates, noting that under small quarterly flow-to-stock feedback $\lambda_k$, Rung 3 yields strictly real roots unless $\tau \gg 10$ qtrs or non-reciprocal $W_{ij}$ is present).

**Stage 4: whole-model comparison ("beats the agent model" **[owner-resolved]**).** Compare `M1` (discovered network Navier–Stokes ladder), `M2` (Darcy with $\kappa\rho$ feedback + sources), `M3` (matched `VARX`), and `M4` (the Python agent model entered as a **fixed pre-computed bank** of `200–500` multi-seed LHS runs via `ProcessPoolExecutor`, zero free micro-parameters fitted to Z.1). Calibration uses **ABC-SMC / rejection-ABC** as the primary engine (`sbi` used optionally only if Python `3.14` + NumPy `2.5` wheels verify clean) on a **Stage-0-frozen vector of model-neutral, scale-free summaries** (sector relaxation times, AR(2) root distributions, InputDSA eigenvalue distances, cross-sector autocovariance ratios—avoiding Darcy-specific bias). Model superiority requires **both**:
- **Criterion A (Dynamical realism):** Lower MMD misspecification distance (clearing a pre-registered predictive envelope) and higher predictive log score than `M3` and `M4`.
- **Criterion B (Holdout rolling forecasting):** Lower $h \in \{1, 2, 4, 8\}$-quarter CRPS and RMSE on `2015 Q1 – 2026 Q3` than `M3` `VARX` and the random walk (evaluated conditionally from $t_0$ only). **Criterion B covers Z.1-native models only (`M1`, `M2`, `M3`, random walk) [owner, 2026-12-13].** `M4` has no mapping from the eight Z.1 balance sheets at $t_0$, so it cannot make a conditioned forecast; scoring it would only score an unconditioned prior. Against `M4`, "beats the agent model" is decided by **Criterion A alone** (on the fit window and on the `2015–2026` holdout summary vector).

## 7. Data and windows **[proposal]**

- Fit window: **`1953 Q2 – 2014 Q4` (`247` quarters)**; balanced refit eras `1953 Q2 – 1973 Q4` (`83`), `1974 Q1 – 1994 Q4` (`84`), `1995 Q1 – 2014 Q4` (`80`).
- Final holdout: **`2015 Q1 – 2026 Q3` (`47` quarters)**, untouched until all gates, parameters, and thresholds are frozen; scored **both** full-holdout (with Huber/CRPS + RMSE) **and** split into ex-COVID (`2015–2019`, `2022–2026 Q3`) vs pandemic (`2020–2021`).
- Prior exposure disclosure: exploratory checks in `ns_checks.py` / `ns_definitions.py` viewed Z.1 data through `2026 Q3`; thus `2015–2026` is a strict **parameter, threshold, and model-selection holdout**, though variable intuition saw full-sample diagnostics (and the `2026 Q3` release contains full-sample X-13 seasonal factors).
- All series scaled by 4-quarter nominal GDP (`Y_t`) and standardized exclusively on `1953 Q2 – 2014 Q4`.
- From-whom-to-whom (FWTW) bilateral weights $w_{ij}$ are downloaded upfront as static/pre-sample network priors.

## 8. What gets built

Preflight Step 0 **[proposal]**: verify `maturin`/PyO3 build against `.venv` (Python `3.14.0`, `uv_build`, `numpy 2.5.4`) and check whether `sbi`/`torch` exist for Python `3.14`; fall back cleanly to ABC-SMC in NumPy/SciPy if not.

Rust **[owner]**, bound to Python with PyO3 and maturin (`rust/fluidnet/`):
- Single batched, GIL-released (`py.allow_threads`) forward integrator simulating `M1` (ladder with $\tau$, Onsager/memory, drag/Carreau, conservative edge noise $T$, GDP dilution $-g_Y \rho_i$) and `M2` (Darcy with $\kappa\rho$ + sources), returning `(batch, T, 8)` numpy arrays of **end-of-quarter stocks** and **boxcar quarter-averaged flows**. Shared identically across Stages 0, 3, and 4.
- Unit tests: zero-sum net lending without slack discrepancy; $\tau \rightarrow 0$ reproduces Darcy; exact steady state when potentials equalize; identical stocks/flows with fixed seed; $-g_Y\rho_i$ dilution exact against discrete identity.

Python (exact `VARX` and analysis stay in Python **[owner]**):
- `src/econostockes/discovery/`: Z.1 panel assembly (financial-account `FU`/`FL`/`GDP` + 9th slack node + lagged contenders; test: the continuity identity closes to rounding for every sector and quarter), joint bilinear sparse encoder, exact exponential $\tau$ fitter + Hendry common-factor test, `VARX` baseline in NumPy/SciPy, detrended block phase surrogates, InputDSA/DMDc spectral check, ABC-SMC / SBI Stage 4 comparator, and pre-computed `M4` agent bank generator via `ProcessPoolExecutor`.
- `experiments/discovery/`: Stage 0 calibration (writing frozen thresholds JSON), real-data `1953 Q2–2014 Q4` run, and single-shot `2015 Q1–2026 Q3` holdout evaluation.
- Tests: recovery of planted Darcy and $\tau$; rejection of pure AR(1)-colored Darcy residual nulls under Hendry's test; frozen-threshold file immutability.

## 9. Known limits

- `247` fit quarters ($\approx 100\text{–}120$ effective independent points): supports pooled cross-sector laws (`<50` parameters), not unrestricted per-sector PDEs.
- Bilateral $q_{ij}$ ($21$ cycle DOFs) cannot be identified from node sums alone without EFA bilateral data.
- `M4` (the Python agent model, `10,869` LOC core) models 1 good across spatial markets without Z.1 institutional sectors, Rest of World, or equity valuation gains, so it enters Stage 4 solely as a zero-fitted prior-predictive benchmark rather than being ported to Rust.
- Several equation-discovery and InputDSA/SBI methods rely on `2025–2026` preprints or Python `3.14` wheel checks.
- Inertia faster than ~2 quarters cannot be separated from simultaneous quarterly flow responses in Z.1.

## 10. Left to the builder

Crate internals and sub-stepping scheme, exact weak-form test-function basis for Rung 4, surrogate implementation details, plotting, and `uv`/`maturin` workspace wiring.

## 11. Settled after council & builder check **[proposal]**

- **Gate and graded evidence:** Stage 3 four-test gate decides pass/fail; every slot and rung also reports graded evidence. All four rungs are built (`Rung 3` establishes $\tau_{\min}$; `VARX` shares identical exogenous inputs in Test 3).
- **Holdout hygiene:** `2015 Q1 – 2026 Q3` (`47` qtrs) is locked until after `1953 Q2 – 2014 Q4` fitting freezes; standardization stays within `1953 Q2 – 2014 Q4`; holdout reports full and ex-COVID (`2020–21`) slices.
- **Identifiability & intercepts:** One contender belongs to at most one slot (with an algebraic-collinearity guard across slots plus sector intercepts $\alpha_i$). Unstable winners across bags report `"not identified"`.
- **Series coverage:** Primary Stage 1 contenders must span all 8 sectors from `1953 Q2` without zero-padding. Late-starting series (such as EFA FWTW weights) enter only as secondary topology checks.
- **Rust vs Python scope:** `M1`/`M2` batched forward simulators live in Rust (`rust/fluidnet`); exact `VARX`, statistics, and pre-computed `M4` agent bank (`ProcessPoolExecutor`) stay in Python (`M4` is not ported to Rust).

## 12. Remaining minor owner calls (optional)

1. **Financial sector granularity:** Keep the 8-sector split (`banks 70` vs `other financial 79 - 70`, where only `Δ(FL^A - FL^L) - (FU^A - FU^L)` gives total Source $S$), or also break out Federal Reserve (`71`) / merge `70+79` for a secondary valuation-gain vs volume check?
2. **Optional corporate sub-panel:** Run an auxiliary 2-node/corporate check using business-only `profit share` (`FA106060005`) and `capex financing gap` (`xx5050005`, nonfinancial sectors only), or stick strictly to universal 8-sector contenders?

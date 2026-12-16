# Fluid role discovery on the Z.1 sector panel, and the single-shot 2015–2026 holdout

This stage asked whether the US sector flows in the Fed's Z.1 accounts behave like a fluid on a
network of eight sectors. It looked for a potential φ that pulls money between sectors, a
conductance c_ij that sets how easily it moves, a temperature T for the noise, inertia τ,
circulation W, strain memory and nonlinear drag. Each term had to earn its place under a gate
that was fixed before the real data were fitted. Then four whole models were compared on the
fit window 1953Q3–2014Q4 and, once, on the 47 holdout quarters 2015Q1–2026Q3.

The design is `docs/superpowers/specs/2026-12-13-fluid-role-discovery-design.md`, cited as
"spec §6" and so on. The plan is `docs/superpowers/plans/2026-12-13-fluid-role-discovery-plan.md`.
The controller rulings R1–R48 and the owner decisions, cited below and in the code by number
and date, are copied word for word from the work ledger into the tracked file
`docs/results/18-fluid-role-discovery-decisions.md`. The ledger itself is not in the repository.

**Where the numbers come from.** Every measured number below is read from one of these committed
JSON files. `results/` is git-ignored, so each file was committed with `git add -f`.

| file | what it holds | written by | at commit | committed in |
|---|---|---|---|---|
| `results/discovery/frozen_config.json` | Stage 0a calibration: thresholds, power, false selection | `uv run python -m experiments.discovery.stage0_calibrate --workers 4` | 0258ac0 | 3cb35e2 |
| same file, `stage0b` section | Stage 0b: model choice on synthetic worlds and bank adequacy | `experiments/discovery/stage4_compare.py --stage0b --enlarged` | a2f78b7 | 0358624 |
| `results/discovery/fit_roles.json` | Stages 1–3 on the fit window: roles, the four-test gate, verdicts | `experiments/discovery/run_fit.py`, fix round 1 | 200af42 | deb8f1e |
| `results/discovery/stage4_abc_fit.json` | Stage 4 on the fit window: ABC, Criterion A, Criterion B | `experiments/discovery/stage4_compare.py --compare` | 0358624 | f902723 |
| `results/discovery/holdout_rehearsal.json` | the in-sample rehearsal on 2003Q2–2014Q4 (not a holdout result) | `uv run python -m experiments.discovery.run_holdout --rehearsal` | c2e41c8 | df7af2e |
| `results/discovery/holdout_results.json` | the holdout, 2015Q1–2026Q3 | `uv run python -m experiments.discovery.run_holdout --confirm-frozen` | 7cae059 | 9ee6a46 |

The holdout ran once, on 2026-12-16, from 11:18:03 to 11:19:49 UTC: 106 s in the run's own
timing, 1 min 47 s by the shell's clock. Its file has sha256 7881396e…, recorded in
`results/discovery/holdout_attempts.jsonl` at the moment of writing. That log has two lines: the
holdout panel was loaded once, then written once. There was no second run. No script yet
re-prints these numbers from the JSON in the way `trace_founders` does for document 17. The
JSON keys are named where a number could be ambiguous.

Explanations are labelled **tested** (a run isolates the cause), **consistent with** (not
isolated) or **mechanical** (follows from the rules). Paragraphs marked *Interpretation* are
readings, not measurements. CRPS and RMSE of the sector inflows J are given in units of 10⁻³ of
GDP a quarter.

**In short.** No fluid term passed the four-test gate on 1953–2014. φ, c and T are empty, so
the "discovered" model M1 is nearly trivial: sector intercepts, one uniform conductance and a
constant temperature. Circulation could not be separated from the sector intercepts. Inertia
passed only the first test. Of the nonlinear drag laws, Forchheimer passed no test and Carreau
passed only test 4. Rung 1 (Darcy flow) is
the nearest miss: it passes tests 1, 2 and 4 and fails test 3, the forecast test. In the
whole-model comparison, the Darcy model with κρ feedback (M2) did not beat the matched VARX (M3)
on the fit window under either criterion. On the 47 holdout quarters, both fluid models beat the
random walk at every horizon, but M3 has lower J CRPS than both at every horizon. So **M1 and M2
fail Criterion B on the holdout**. On the holdout summary vector, **M2 passes Criterion A**: it
is inside its envelope, with lower MMD and a higher log score than both M3 and the agent model
M4. By the spec's own rule, Criterion A alone decides "beats the agent model", so **M2 beats the
agent model on the holdout summary vector**. It did not on the fit window, where M2 failed
Criterion A. M1 fails Criterion A. Superiority needs both criteria, so **neither fluid model is
superior**.

**What M2's pass does and does not support.** M2 is not the discovered Darcy model:
- **M2 is sector intercepts plus κρ.** Its only potential term is net financial worth / GDP
  (`stage4_checkpoint.json` `models.M2.spec.phi_names`), and that contender failed all four
  gate tests. The term that nearly passed, gross saving / GDP, is not in M2. M2's in-sample R²
  on the 1⊥ projection is 0.030, against rung 1's 0.188.
- **The test behind the pass was never calibrated at this length.** The power of Criterion A
  (MMD and model confusion) was measured only on 246-quarter synthetic worlds, never at 47
  quarters. Even at 246 quarters it was low: the wrong model fell outside its envelope in 42/95
  pairs.
- **The cross-check on the same window disagrees.** InputDSA ranks M2 below M1, M3 and the
  single-sector null.
- **The machinery was weak.** Both banks failed their Stage 0b adequacy check, and the ABC ran
  only one generation.

## 1. What was asked

The hypothesis (owner's): capital moves between sectors like a fluid between nodes. It flows
down a potential, at a rate set by a conductance, with noise set by a temperature, perhaps with
inertia, circulation, memory and nonlinear drag. The spec turned this into terms that can be
measured and that could come out absent (spec §5).

| term | role | candidates on the panel |
|---|---|---|
| density ρ | stored stock / GDP | net financial worth / GDP; a fixed Z.1 state, entering φ through κρ |
| source S | non-flow valuation forcing | measured revaluation + other volume change; a fixed Z.1 input |
| potential φ | cross-sector pull | gross saving / GDP, net financial worth / GDP, leverage, lagged 4-quarter valuation return |
| conductance c_ij ≥ 0 | ease of flow | 1 / Baa spread, pairwise mass, gravity (pair mass / spread) |
| temperature T ≥ 0 | edge noise | lagged turnover volatility, lagged valuation-return volatility |
| inertia τ | relaxation lag (rung 3) | one scalar τ |
| circulation W | antisymmetric non-gradient flow (rung 2) | W_ij = −W_ji |
| strain memory | viscoelastic memory (rung 2) | 3-year credit growth |
| nonlinear drag | rung 4 | Forchheimer q + β\|q\|q, Carreau shear-thinning |

Inflows J are built from the financial account for 8 sectors. A ninth, unmeasured slack node
closes the balance (owner decision, 2026-12-15, "Slack is a node"). Fitting uses 1953Q3–2014Q4:
246 quarters, plus 1953Q2 for lags. Standardisation constants come from that window only.

Two departures from the spec affect every verdict:
- **The fit window has 246 target quarters, not the spec's 247** (R4). The Baa spread starts in
  1953Q2, so spread at t − 1 does not exist for a 1953Q2 target.
- **Some terms were fitted on shorter samples** (R16), because their series start later:
  temperature from 1954Q1, strain memory from 1956Q1, inertia from 1953Q4.

**Every conductance verdict holds under w_ij = 1 only.** The spec tests uniform edge weights
w_ij = 1 against static Fed financial-accounts from-whom-to-whom (FWTW) weights. Ruling R17
deferred that topology check to "a secondary check after the main fit", and it was never run.
The third conductance candidate, "gravity", is pair mass × 1 / spread (contenders.py), not an
FWTW weight.

## 2. Stage 0: what the pipeline can see (calibration on synthetic data)

Stage 0a ran planted worlds that copy the real panel's structure (frozen_config.json `stage0a`).
The real effect size, an SNR of 0.25, is the first cell of every sweep except the temperature
one, which ran at SNR 1.0 only. All five SNR levels were feasible.

**Rung 1 (Darcy roles).** The inclusion threshold is 0.8. Selection counts at SNR 0.25, out of
40 worlds: inv_spread 40, leverage_ratio 38, gross_saving_gdp 37. The null contenders
(net_fin_worth_gdp, val_return_4q_lag, pair_mass, gravity) were selected 1, 0, 0 and 0 times.
Pooled over contenders, worlds and SNRs: active terms recovered 594/600, null terms falsely
selected 2/800. The pooled interval treats dependent trials as independent (`pooled_note`).

**Rung 2 (circulation and memory).** The minimum gain is 0.01664, the q95 of 90 null worlds.
- Planted circulation is found in 2/20, 3/20 and 14/20 worlds at SNR 0.25, 1 and 4. So
  circulation has almost no power at the real effect size.
- Planted memory is selected in 18/20, 20/20 and 20/20 worlds, and its strain term in 15/20
  (power 0.75), 20/20 and 20/20.
- Circulation is falsely selected in 2–4 of 20 memory worlds, and in 0/20 null worlds at every
  SNR.

**Rung 3 (inertia floor).** At SNR 0.25 the detection floor is τ_min = 0.5 quarter. There,
planted τ 0.5 is detected in 19/20 worlds and τ 0.25 in 14/20. With no inertia planted, it is
falsely detected in 4/20 worlds at SNR 0.25 and in 3/20 at SNR 0.5. At the higher SNRs τ_min
is at the grid floor, 0.25.

**Temperature (at SNR 1.0, not the real 0.25).** A planted hot turnover term is selected in
20/20 worlds. With nothing planted, it is selected in 0/20.

**Whole-model choice (Stage 0a, three models).** These labels name Stage 0a's own models, which
are not Stage 4's (`stage0a.model_choice.models`):
- Stage 0a M1 = Darcy + κρ + edge noise + inertia τ;
- Stage 0a M2 = Darcy + κρ + edge noise;
- Stage 0a M3 = VARX(1).

Argmax recovery out of 12 worlds: M1 7, M2 12, M3 11. 4 of the 12 M1 worlds went to M2. MMD power is low: the wrong model falls outside its
envelope in 6/54 pairs, the true one in 1/36. The log score ranks the true model above the
wrong one in 49/54 pairs.

**Stage 0b (four models, 500-row banks; `stage0b`).** These are the frozen settings used in
Stage 4: MMD bandwidth 9.604, 200 predictive draws, envelope quantile 0.95, shrinkage 0.1.
These labels are Stage 4's models (section 4), and the worlds are 246 quarters long, as are
Stage 0a's; neither stage measured power at the holdout's 47 quarters. Argmax recovery out of 8
worlds: M1 1.0, M2 0.375, M3 0.75, M4 0.625. MMD puts the wrong model
outside its envelope in 42/95 pairs and the true one in 3/32. The log score ranks true above
wrong in 92/94. **Neither bank passed the declared adequacy rule** (argmax ≥ 0.8, and not
mostly stopped on bank hits): M3 had argmax 0.75 and M4 0.625, and 28/32 runs (87.5%) stopped on
`min_bank_hits`. That was after the one declared enlargement from 300 to 500 rows. With 300 rows
the same rule had failed too (M3 argmax 1.0 but 30/32 runs stopped on bank hits; M4 argmax 0.5).

*Interpretation.* The pipeline sees Darcy roles very well at the real effect size, memory well,
inertia above half a quarter, and circulation hardly at all. Between whole models, MMD is a weak
test, and the M2 truth is often taken for M3. Any Criterion A verdict below carries that
weakness.

## 3. Stages 1–3 on 1953–2014: the verdict per fluid term

Each term needed all four tests (spec §6 Stage 3):
1. block-bootstrap inclusion of at least 0.8;
2. beats phase-randomised and sector-shuffled surrogates;
3. beats a matched-size VARX and the random walk in rolling free simulation, on CRPS and RMSE
   at every h ∈ {1, 2, 4, 8} (the owner's strict rule);
4. era sign consistency.

The verdicts below are copied exactly as `fit_roles.json` `verdicts` records them, in the Task 7
vocabulary.

| term (slot) | verdict |
|---|---|
| φ: gross_saving_gdp | fails gate: test 3 (power unmeasured); passes tests 1, 2, 4 |
| φ and ρ (κρ): net_fin_worth_gdp | fails gate: tests 1, 2, 3, 4 (power unmeasured) |
| φ: leverage_ratio | absent (tested: test 1 failed; Stage 0 power 0.95 at SNR 0.25, inclusion threshold 0.8; also fails tests 2, 3, 4 (power unmeasured)) |
| φ: val_return_4q_lag | fails gate: tests 1, 2, 3, 4 (power unmeasured) |
| c: inv_spread | absent (tested: test 1 failed; Stage 0 power 1 at SNR 0.25, inclusion threshold 0.8; also fails tests 2, 3, 4 (power unmeasured)) |
| c: pair_mass | fails gate: tests 1, 2, 3, 4 (power unmeasured) |
| c: gravity | fails gate: tests 1, 2, 3, 4 (power unmeasured) |
| T: gross_turnover_vol | fails gate: test 3 (power unmeasured); passes tests 1, 4; test 2 uninformative (zero power by construction) |
| T: val_return_4q_vol | fails gate: tests 1, 3, 4 (power unmeasured); test 2 uninformative (zero power by construction) |
| rung 1 (Darcy as a whole) | fails gate: test 3 (power unmeasured); passes tests 1, 2, 4 |
| circulation W (rung 2) | not identified (collinear with the sector intercepts on this support) |
| strain memory (rung 2) | not testable (test 1 failed; Stage 0 power 0.75 < 0.8 at SNR 0.25, planted memory 0.5, inclusion threshold 0.8; tests 2, 3 failed, power unmeasured; passes test 4) |
| inertia τ (rung 3) | fails gate: tests 2, 3, 4 (power unmeasured); passes test 1 |
| nonlinear drag, Forchheimer (rung 4) | fails gate: tests 1, 2, 3, 4 (power unmeasured) |
| nonlinear drag, Carreau (rung 4) | fails gate: tests 1, 2, 3 (power unmeasured); passes test 4 |
| source S | no verdict: S is a fixed Z.1 input, not a discovered term |

The strict three-era reading (`verdicts_strict_era`) changes one line. Memory also fails test 4
("tests 2, 3, 4 failed"). **The slots φ, c and T are empty, and no rung is gated in.**

- **Test 3 decides rung 1** (**mechanical**: the rule needs every h on both measures). Against
  the matched VARX (lags 1-2-4-8, EBIC γ 2, 24 mean parameters), rung 1's CRPS skill is −0.131,
  −0.091, −0.124 and −0.058 at h = 1, 2, 4, 8. Against the random walk it is +0.113 to +0.376 on
  CRPS. But its RMSE skill is −0.030 at h = 2 and −0.064 at h = 4, so it loses there to the
  random walk as well. The VARX grid's smallest model has 24 parameters against rung 1's 12
  (ruling R43), so test 3 is decided by the random walk alone.
- **Inertia** (fix round 1): τ = 0.554 ≥ τ_min 0.5, and the common-factor test rejects at
  p 2.3e-7. But that same common-factor LR statistic, 25.4, is below the phase-surrogate q95 of
77.0.
  The bagged τ median is 0.23, and the three eras give 0.23, 0.00 and 0.54. This is
  **consistent with** J's own persistence rather than relaxation toward Darcy.
- **Forchheimer** fits β = 0 (`rung_diagnostics.rung4.forchheimer_beta`). Carreau's LR p is
  0.27.

*Interpretation.* The data carry a Darcy-like signal that clears inclusion, the surrogates and
the eras. Within the gate, the signal does not forecast better than the random walk at every
horizon. Nothing beyond Darcy shows up at the power the pipeline has.

## 4. Stage 4 on the fit window (1953Q3–2014Q4)

The four models (spec §6 Stage 4):
- **M1**: the gated ladder with no rung passed. Sector intercepts, θ0 on w_ij = 1, constant T0.
  Nearly trivial (owner decision, 2026-12-15).
- **M2**: Darcy with κρ feedback plus sources, κ = 1.074.
- **M3**: the matched VARX, entered as a bank of 500 residual-bootstrap refits.
- **M4**: the agent model on 8 spatial nodes, a bank of 500 rows with no parameter fitted to Z.1.

There are two references: the random walk and a single-sector AR null with no coupling. M1, M2
and M3 are driven by a shared exogenous AR(1) for S, g and the spread. M4, the agent bank, has
no Z.1 inputs and is not.

**Criterion A** (`stage4_abc_fit.json`, ABC seed 94000, 200 predictive draws):
- The ABC stopped on `min_bank_hits` after one generation, at ε 13.25.
- P(M1, M2, M3, M4 | y_fit) = 0.169, 0.217, 0.544, 0.069.

| model | MMD | envelope | p | verdict | log score |
|---|---|---|---|---|---|
| M1 | 1.077 | 0.295 | 0.005 | outside | −1026.8 |
| M2 | 0.748 | 0.876 | 0.075 | inside | −15.3 |
| M3 | 0.579 | 0.357 | 0.005 | outside | 35.7 |
| M4 | 1.111 | 0.884 | 0.030 | outside | −17.5 |
| random walk (ref) | 1.816 | 0.545 | 0.005 | outside | −18 220 |
| single-sector (ref) | 0.240 | 0.272 | 0.104 | inside | 53.5 |

Rule: the model must be inside its envelope, with lower MMD and a higher log score than both M3
and M4.
- **M1 fails.**
- **M2 fails**: it is inside, and beats M4 on both measures, but it loses to M3 on both. M2's
  envelope, 0.876, is about 3 times M1's (0.295) and M3's (0.357). The ABC posterior is close to
  its prior, so the predictive is diffuse, and that makes "inside" easier. The envelope is about
  the same as M4's (0.884).
- The single-sector null beats every model on both measures.

**A disclosure about the Task 9 pilot.** The pilot (at d66df83) ran Criterion B once on the
real fit-window panel (3 origins, 12 paths), before Stage 0b was filled, to time it. Its scores
were discarded and never shown: `stage4_pilot.json` holds timings only.

**Criterion B** (in-sample reference only): 39 rolling origins, 1974Q1–2012Q1, 500 paths, seed
96000. At each origin the models were refitted by point estimators. J CRPS:

| model | h=1 | h=2 | h=4 | h=8 |
|---|---|---|---|---|
| M1 | 4.25 | 4.05 | 4.07 | 4.10 |
| M2 | 4.42 | 4.14 | 3.95 | 3.96 |
| M3 | **3.08** | **3.14** | **3.21** | **3.58** |
| random walk | 4.27 | 3.83 | 4.60 | 6.04 |

M3 also has the lowest J RMSE at every h: 6.09, 6.27, 5.79 and 6.69, against M2's 8.38, 7.57,
7.14 and 7.19. **M1 and M2 fail Criterion B on the fit window.**

## 5. The holdout (2015Q1–2026Q3, scored once)

### 5.1 How it was run (R48, committed before the rehearsal at c2e41c8)

- **Zero refit.** Every parameter, particle, bank draw, standardisation constant, summary
  weight, bandwidth and seed comes from `stage4_checkpoint.json` or `frozen_config.json`. The
  holdout data are used only as observations: the state at each origin, and the targets.
- **Checks before and after the run.** The run checked these before it loaded any 2015+ quarter
  and again after writing: the config checksum fd02730a…, the Stage 0a checksum 02be94e6…, the
  checkpoint file 2c6938f6…, every input checksum the checkpoint records (fit_roles.json,
  abm_bank_500/abm_bank.npz, stage4_m3_bank.npz, the config file), and a clean git tree at
  7cae059. Both checks passed (`checks.before`, `checks.after`).
- **No frozen parameter changed** (**tested**). The frozen-parameter fingerprint is the same
  before and after scoring (`frozen_parameters_sha256_before_and_after_scoring`). The one
  exception to "nothing refitted" is declared: the seven rung models used only for role
  stability (section 5.4) are refitted on the fit window inside the run.
- **Stored models rebuilt exactly.** M1, M2, M3, the exogenous model and the random-walk
  covariance were rebuilt from the stored values with a difference of 0.0
  (`frozen_reconstruction`). All 500 M3 bank draws were regenerated from their seeds, and each
  reproduced its stored fit-window row bit for bit.
- **No undefined values.** `non_finite_values` is empty. No predictive draw was dropped, and no
  summary had zero variance, so the declared summary rule never fired.
- **Criterion B.** Origins run from 2014Q4 to 2026Q3 − h, so there are 47, 46, 44 and 40
  forecasts at h = 1, 2, 4, 8. A forecast belongs to the slice of its **target** quarter:
  - ex-COVID: 39, 38, 36 and 32 forecasts;
  - pandemic (2020Q1–2021Q4): 8 at every h.
- **Criterion A.** The observed vector is the frozen summary function on the 47 observed
  quarters. M1–M3 simulate 47 quarters from the observed 2014Q4 state. M4 takes the last 47
  quarters of its bank rows, unconditioned. The envelope is recomputed at length 47.
- **No new ABC.** P(M | y) is not recomputed on the holdout.

The rehearsal ran the same path on the last 47 fit quarters (2003Q2–2014Q4, allow_holdout
false). It is in-sample and not a result, and it was used only to find bugs. It led to two
changes before the real run (commit 7cae059):
- a summary key was renamed;
- a finding about InputDSA was written into the design (section 5.5), with no setting changed.

### 5.2 Criterion B on the holdout (M1, M2, M3, random walk; never M4)

J CRPS, full holdout (`criterion_b.full.crps.J`):

| model | h=1 | h=2 | h=4 | h=8 |
|---|---|---|---|---|
| M1 | 4.474 | 4.530 | 4.564 | 4.721 |
| M2 | 4.542 | 4.606 | 4.637 | 4.721 |
| M3 | **3.955** | **3.963** | **4.116** | **4.326** |
| random walk | 4.717 | 5.265 | 5.486 | 6.878 |

J RMSE, full holdout:

| model | h=1 | h=2 | h=4 | h=8 |
|---|---|---|---|---|
| M1 | 8.711 | 8.795 | 8.890 | 9.201 |
| M2 | 8.664 | 8.735 | 8.801 | **9.022** |
| M3 | **8.347** | **8.335** | **8.645** | 9.536 |
| random walk | 9.602 | 10.302 | 9.629 | 11.358 |

**Verdict (spec rule: lower J CRPS and lower J RMSE than M3 and the random walk at every h, on
the full holdout): M1 fails and M2 fails** (**mechanical**).
- Both beat the random walk on both measures at every h (`beats.*.rw.both` true).
- Both lose to M3 on CRPS at every h.
- On RMSE they beat M3 only at h = 8.

**Diebold–Mariano tests**, J, full holdout. HAC with h − 1 lags and the HLN correction.
Positive statistics mean the first model has the larger loss. Each cell gives the statistic,
then the p-value.

| pair | CRPS h=1 | h=2 | h=4 | h=8 | squared error h=1 | h=2 | h=4 | h=8 |
|---|---|---|---|---|---|---|---|---|
| M1 vs M2 | −0.42, 0.68 | −0.36, 0.72 | −0.31, 0.76 | −0.00, 1.00 | +0.14, 0.89 | +0.13, 0.90 | +0.16, 0.88 | +0.33, 0.75 |
| M1 vs M3 | +2.23, 0.031 | +2.37, 0.022 | +1.44, 0.16 | +1.50, 0.14 | +0.71, 0.48 | +1.13, 0.26 | +0.55, 0.58 | −0.82, 0.42 |
| M1 vs rw | −0.82, 0.42 | −3.14, 0.003 | −2.47, 0.018 | −6.54, <0.001 | −1.11, 0.27 | −2.87, 0.006 | −0.96, 0.34 | −2.24, 0.031 |
| M2 vs M3 | +2.73, 0.009 | +3.22, 0.002 | +2.05, 0.046 | +1.42, 0.16 | +0.63, 0.53 | +1.10, 0.28 | +0.37, 0.71 | −0.82, 0.42 |
| M2 vs rw | −0.67, 0.51 | −3.49, 0.001 | −3.62, <0.001 | −8.42, <0.001 | −1.30, 0.20 | −3.43, 0.001 | −1.17, 0.25 | −2.21, 0.033 |

- M3's CRPS advantage over M2 is significant at h = 1, 2 and 4, and over M1 at h = 1 and 2.
  None of the squared-error differences against M3 is significant.
- M1 and M2 cannot be told apart.
- Both are significantly better than the random walk on CRPS at h = 2, 4 and 8.

**ρ, the secondary target.** All four forecasters are close. For example, ρ CRPS at h = 1 is
0.0262, 0.0260, 0.0260 and 0.0259 for M1, M2, M3 and the random walk. M2 has significantly lower
ρ squared error than M3 at h = 4 (p 0.001) and h = 8 (p 0.038), and than the random walk at
h = 8 (p 0.001).

**Ex-COVID slice** (targets in 2015Q1–2019Q4 and 2022Q1–2026Q3; 39 / 38 / 36 / 32 forecasts):

| J CRPS | h=1 | h=2 | h=4 | h=8 | J RMSE | h=1 | h=2 | h=4 | h=8 |
|---|---|---|---|---|---|---|---|---|---|
| M1 | 3.809 | 3.824 | 3.841 | 3.945 | | 6.794 | 6.806 | 6.866 | **7.068** |
| M2 | 4.049 | 4.101 | 4.105 | 4.128 | | 7.348 | 7.428 | 7.428 | 7.522 |
| M3 | **3.238** | **3.364** | **3.404** | **3.562** | | **6.222** | **6.532** | **6.635** | 7.713 |
| random walk | 4.161 | 4.755 | 4.942 | 6.499 | | 8.029 | 9.002 | 7.659 | 10.022 |

- The pattern is the same as on the full holdout.
- M2's CRPS loss to M3 is significant at every h (p 3.0e-5, 0.002, 0.005, 0.030).
- M1's CRPS loss to M3 is significant at h = 1 (p 0.003).

**Pandemic slice** (targets in 2020Q1–2021Q4; 8 forecasts at every h):

| J CRPS | h=1 | h=2 | h=4 | h=8 | J RMSE | h=1 | h=2 | h=4 | h=8 |
|---|---|---|---|---|---|---|---|---|---|
| M1 | 7.720 | 7.882 | 7.819 | 7.824 | | 14.859 | 14.990 | 14.918 | 14.949 |
| M2 | **6.946** | 7.004 | **7.033** | **7.094** | | **13.336** | **13.291** | **13.332** | **13.442** |
| M3 | 7.447 | **6.809** | 7.319 | 7.381 | | 14.853 | 14.029 | 14.594 | 14.722 |
| random walk | 7.427 | 7.688 | 7.935 | 8.394 | | 15.079 | 15.011 | 15.683 | 15.595 |

- In the pandemic quarters M2 has the lowest J CRPS at h = 1, 4 and 8 and the lowest J RMSE at
  every h. M3 is lower on CRPS at h = 2 only.
- With 8 forecasts, none of M2's differences from M3 or the random walk is significant (p ≥ 0.109
  at h ≤ 4). M1 is significantly worse than M2 at h = 2 (CRPS p 0.032, squared error p 0.018).
- At h = 8 every pandemic DM test is null, because the HLN factor n + 1 − 2h + h(h − 1)/n is
  0 for n = h = 8 (**mechanical**; the reason is written beside each null).
- On ρ in the pandemic slice the random walk has the lowest CRPS at every h.

The verdict is given on the full holdout only (R48.3). The slices do not change it.

*Interpretation.* The two fluid models do what a damped mean-reverting forecaster does. They
beat a random walk clearly at longer horizons and lose to a VARX that uses each sector's own
lags. M2's edge in the pandemic quarters is **consistent with** its frozen structure (sector
intercepts plus κρ, whose contender failed the gate) holding up better than the VARX's lag
dynamics when the flows jump. It rests on 8
forecasts and no significant test, and it was not the pre-registered question.

### 5.3 Criterion A on the holdout summary vector (full window only)

200 draws per model (seed 95000), envelope at length 47 (`criterion_a.scores`, `references`):

| model | MMD | envelope | p | verdict | log score |
|---|---|---|---|---|---|
| M1 | 0.842 | 0.771 | 0.030 | outside | 13.40 |
| M2 | **0.788** | 0.830 | 0.080 | **inside** | **38.29** |
| M3 | 0.922 | 0.954 | 0.085 | inside | 31.54 |
| M4 | 1.005 | 0.944 | 0.020 | outside | 27.94 |
| random walk (ref) | 1.440 | 0.818 | 0.005 | outside | −550.01 |
| single-sector (ref) | 1.077 | 1.012 | 0.035 | outside | 22.24 |

**Verdicts (rule unchanged: inside the envelope, lower MMD and higher log score than both M3
and M4).**
- **M2 passes.** It is inside its envelope, with lower MMD than M3 (0.922) and M4 (1.005) and a
  higher log score than M3 (31.54) and M4 (27.94).
- **M1 fails.** It is outside its envelope, and although its MMD is lower than M3's and M4's,
  its log score (13.40) is below both.

The null checks: every model beats the random walk on both measures. Every model has lower MMD
than the single-sector null. M2, M3 and M4 also have a higher log score than it, and M1 does not.
On the fit window the single-sector null was best of all, and on the holdout it is outside its
own envelope.

**"Beats the agent model."** Against M4, the spec decides this by Criterion A alone (spec §6
Stage 4). By that rule **M2 beats the agent model on the 2015–2026 summary vector**, and M1 does
not. On the fit window neither did, because M2 lost to M3 there.

**Overall (spec: superiority requires both Criterion A and Criterion B): neither M1 nor M2 is
superior** (`summary.overall` false for both).

Why the M2 pass is weak evidence:
- **What M2 is.** M2 is sector intercepts plus κρ. Its only potential term, net financial worth
  / GDP, failed all four gate tests (section 3). The near-passing gross saving / GDP is not in
  M2. M2's in-sample 1⊥ R² is 0.030, against rung 1's 0.188 (section 5.4). So the pass is not
  support for the discovered Darcy roles.
- **No power at 47 quarters.** The power of Criterion A (MMD and model confusion) was measured
  only on 246-quarter worlds. At 47 quarters it was never measured. At 246 quarters it was
  already low: in Stage 0b the wrong model fell outside its envelope in 42/95 pairs, and the M2
  truth was recovered 3/8 times.
- **The envelope widths do not explain this pass.** On the holdout M2's envelope (0.830) is
  close to the others' (0.771 to 0.954). On the fit window it was about 3 times M1's and M3's.
- **InputDSA disagrees.** On the same window, InputDSA ranks M2 below M1, M3 and the
  single-sector null:
  - input-blind Procrustes: 2.534, against 1.902, 0.933 and 1.678;
  - input-blind spectral: 0.644, against 0.453, 0.324 and 0.517.
- Both banks failed Stage 0b adequacy.
- The ABC ran one generation, so M2's particles are close to its prior.
- M1–M3 start from the observed 2014Q4 state, while M4 is unconditioned: its rows are
  positional, with no Z.1 state to start from.
- M1 to M3 had their parameters fitted on 1953–2014, and M4 had none fitted to Z.1.
- The verdict comes from one draw of 200 trajectories per model at one frozen seed.

*Interpretation.* On the fit window M3 had the best summaries among M1–M4. That was in-sample:
its bank was fitted to y_fit. On the holdout, M3's MMD rose from 0.579 to 0.922, while M2's moved
from 0.748 to 0.788. That is **consistent with** M3's in-sample advantage on the summary vector
not carrying over, and with M2's smaller structure (intercepts plus κρ) carrying over better
on the summary vector. It is not tested here.
The holdout is a parameter, threshold and model-selection holdout, not a blind one (spec §7):
exploratory checks had seen Z.1 through 2026Q3.

### 5.4 Role stability out of sample (descriptive; no verdict rides on it)

**What is measured.** The one-step R² of J on the 1⊥ projection, against the frozen
intercept-only model (the fit-window mean). Slices are by target quarter
(`role_stability.models`).

**How the models were obtained.** M1 and M2 come from the checkpoint. The seven rung models are
refitted on the fit window inside the run by the Task 7 code, a declared deviation. That code is
deterministic, but Task 7 stored no rung parameters, so the refit could not be checked against a
stored value. No model is refitted on holdout data.

**What the "fit window" column is.** It is the refit's own 1⊥ r2_perp. It is not the rung-1 R²
of 0.512 that `fit_roles.json` records (`terms.rung1.evidence.r2`).

| model | fit window | holdout full | ex-COVID | pandemic |
|---|---|---|---|---|
| M1 | 0.000 | 0.000 | 0.000 | 0.000 |
| M2 | 0.030 | 0.012 | −0.193 | 0.203 |
| rung 1 | 0.188 | 0.111 | 0.121 | 0.102 |
| rung 1 + heat | 0.189 | 0.111 | 0.121 | 0.102 |
| rung 2 circulation | 0.196 | 0.019 | 0.043 | −0.002 |
| rung 2 memory | 0.197 | 0.014 | 0.025 | 0.004 |
| rung 3 inertia | 0.202 | **0.142** | 0.131 | 0.153 |
| rung 4 Forchheimer | 0.196 | 0.019 | 0.043 | −0.002 |
| rung 4 Carreau | 0.196 | −0.015 | 0.045 | −0.072 |

- **M1 is exactly the intercept-only model** (**mechanical**: its deterministic flux differs
  from the fit-window mean by at most 2.4e-17).
- **Forchheimer equals rung-2 circulation** (**mechanical**: its β is 0).
- **Rung 1 keeps about 60% of its in-sample R²** (0.188 to 0.111). Rung 3 keeps 70% (0.202 to
  0.142).
- **The rung-2 and rung-4 extensions lose almost all of their in-sample gain over rung 1.**
  That is **consistent with** overfitting. It agrees with the gate, which let none of them in.
- **M2's in-sample R² is 0.030.** Out of sample it is 0.012 on the full holdout, −0.193 on
  ex-COVID and 0.203 in the pandemic quarters.

### 5.5 InputDSA (descriptive, R47)

`spectral.operator_distance` was computed between the DMDc fit of the observed 47 quarters and
the fit of each model's 200 pooled trajectories. Settings: 5 delays, rank 10, inputs S and
1/spread (`input_dsa.models`).

| model | with input: Procrustes (InputDSA) | with input: spectral | input-blind: Procrustes | input-blind: spectral |
|---|---|---|---|---|
| M1 | 14.609 | 0.396 | 1.902 | 0.453 |
| M2 | 14.650 | 0.578 | 2.534 | 0.644 |
| M3 | 14.561 | 0.275 | **0.933** | **0.324** |
| M4 | null (no Z.1 inputs) | null | 3.857 | 1.068 |
| random walk | null (no Z.1 inputs) | null | 3.259 | 0.897 |
| single-sector | null (no Z.1 inputs) | null | 1.678 | 0.517 |

**The with-input Procrustes distance is not informative at this length.** The rehearsal on
in-sample data found that a 47-quarter DMDc fit has an ill-conditioned input operator:
Frobenius norm 88.8, against 0.93 on 246 quarters (`uv run python -m
experiments.discovery.rehearsal_input_norm`, which reads the fit window only; committed after
the run, in the final-review fixes). So that distance is dominated by the observed
input operator and comes out nearly equal for every model. This was disclosed in the design
before the real run, and the settings were left unchanged. The holdout values (14.56 to 14.65)
are **consistent with** the same effect. It was not re-checked on holdout data after the run.

On the informative distances, M3's dynamics are closest to the observed ones, then the
single-sector null and M1, then M2. M4 and the random walk are farthest. This order does not
agree with Criterion A's, where M2 comes first.

## 6. Honest failures

- **No fluid term passed its gate.** The φ, c and T slots are empty. Circulation is not
  identified, and memory is not testable at the power the pipeline has.
- **The discovered model M1 is nearly trivial.** Out of sample it is exactly the intercept-only
  model.
- **M1 and M2 fail Criterion B** on both the fit window and the holdout. The matched VARX
  forecasts J better at every horizon on CRPS.
- **On the fit window the single-sector null beat every model** on Criterion A.
- **The Stage 0b bank-adequacy rule failed for both banks**, even after the declared
  enlargement.
- **The real ABC ran one generation**, so the model probabilities are coarse and the M1 and M2
  posteriors are close to their priors.
- **M1's fit-window log score of −1027 was never investigated**, to avoid post-result analysis.
- **The with-input InputDSA distance does not discriminate at 47 quarters.**
- **The FWTW topology check was never run** (R17). Every conductance verdict holds under
  w_ij = 1 only.

## 7. Limits and decisions made along the way

**OWNER NOTEs** (carried in `holdout_results.json` `owner_notes`):

- R33: M1 and M2 get ABC posteriors, while M3 and M4 enter as fixed banks.
- R34: the Criterion A log score is a Gaussian synthetic likelihood on the summary vector, not a
  forecast density.
- In-sample double use on the fit window:
  - M1 and M2's priors are centred on the fit, and the ABC conditions on y_fit again.
  - M3's bank is fitted to y_fit once.
  - M4 is not fitted to it.
- Stage 0a: 4/12 M1 worlds went to M2, and MMD power was low (6/54). These are Stage 0a's own
  models: there, M1 is Darcy + κρ + inertia and M2 is Darcy + κρ. Stage 0b uses Stage 4's
  models, and there the confusion runs the other way: the M1 truth was recovered 8/8 times, and
  the M2 truth only 3/8.
- Bank ε cap: the real ABC's final ε was 13.25, with bank hits M3 496 and M4 63.
- Task 8: the agent bank's 30-year burn-in was chosen post hoc (erratum below), and about 9/300
  rows drift.
- Hygiene: nothing after 2014Q4 was read before Task 10, and the holdout was read once.
- M1 is nearly trivial.
- Simulations are driven by the shared exogenous model, not by realised S, g and spread.
- Task 9's fit-window Criterion B refitted at each origin. The holdout used frozen parameters.
- The EBIC penalty in varx.py:146 is not monotone in k. This is disclosed, and the code was
  left unchanged.
- Both banks failed Stage 0b adequacy after the one declared enlargement (M3 argmax 0.75, M4
  0.625; 87.5% of runs stopped on min_bank_hits).
- The ABC ran one generation (ε 13.25), so P(M1..M4 | y_fit) = 0.169 / 0.217 / 0.544 / 0.069 is
  coarse.
- The single-sector reference beat every model on the fit window.
- M1's fit-window log score of −1027 is an uninvestigated outlier.
- Drift check on the 500-row agent bank (e417332): 5/200 new rows were above 1.5 sd, against
  9/300 in the first 300 rows. The worst new row moved −2.4%.
- Rules decided after results:
  - R39 and R40 (paired one-SE, smallest tied penalty) were decided after real selections were
    seen.
  - R43: the VARX grid cannot match the fluid models' size, so test 3 is decided by the random
    walk.
  - The gate_v1 no-go is kept beside the gate that replaced it.
- R47: InputDSA and the Dirichlet and null p-values are not in the fit-window Stage 4 output.
  InputDSA appears on the holdout as descriptive only.
- Prior exposure: exploratory checks saw Z.1 through 2026Q3, so 2015–2026 is not a blind holdout.
- The blog's links to the private repository will return 404. That is the owner's call.

Other OWNER NOTEs from the ledger:
- Cross-slot winners compare φ flux shares with c flux shares, which are not on a common scale.
- The summary vector was redefined after its first failed run, then frozen at Stage 0.
- The fresh-seed ABC gate passed with a thin margin (P(M3) 0.806).

**Owner decisions**, with their dates and whether a result had been seen. "Before" or "after"
refers to results of this stage. The ledger's own wording for each, and every ruling R1–R48, is
in `docs/results/18-fluid-role-discovery-decisions.md`.

| date | decision | when |
|---|---|---|
| 2026-12-13 | Criterion B covers the Z.1-native models only; against M4, Criterion A alone decides | before any fit |
| 2026-12-13 | the era test allows \|t\| ≤ 1.96 of opposite sign in 1953–73 | **after** seeing t = −1.61 in an exploratory check; strict reading kept beside it |
| 2026-12-15 | "Slack is a node": the discrepancy is an unmeasured ninth node, not noise in each sector | **after** the Stage 0 no-go; the old gate kept beside it |
| 2026-12-15 | "Paired one-SE" penalty rule | **after** the Stage 0a-2 result (empty Darcy fit) |
| 2026-12-15 | "Smallest tied penalty" on a plateau | **after** the Stage 0 output had recorded which real terms rung 1 selects |
| 2026-12-15 | test 3: "Matched size" VARX, and "Keep the strict rule" | **after** Task 7's first verdicts |
| 2026-12-15 | continue to Stage 4 with the near-trivial gated M1 | **after** Task 7's verdicts |
| 2026-12-15 | the agent model enters as "8 spatial nodes" | before the agent bank was built |
| 2026-12-15 | "30-year burn-in" for the agent bank | **after** the pilot failed its settling check. Erratum: the round-1 re-cut had shown that 30 years passes the failing rows, and the owner chose with that table in view |
| 2026-12-16 | "Run holdout as is" (500-row banks, frozen settings, limits disclosed) | **after** the fit-window Stage 4 results; before any holdout data |
| 2026-12-16 | drift check on the 200 new bank rows: "Yes, run it" | before the holdout; reported as is, nothing dropped |

**Deviations in the holdout design** (`holdout_results.json` `deviations`):
- The Criterion B forecasters keep the frozen parameters and the frozen exogenous model at
  every origin. Task 9 refitted them in-sample.
- The origins differ by h, and one 8-quarter simulation per origin is scored at every h that
  fits.
- Criterion A starts from the 2014Q4 state with no burn-in, and the random walk from J at
  2014Q4.
- M3's draws are regenerated from their seeds and checked bit for bit against the stored rows.
- Criterion A and InputDSA are scored on the full window only. The pandemic slice has 8
  quarters and ex-COVID is two disjoint spans.
- The role-stability rung fits are reproduced by the Task 7 code on the fit window.

**What this does not show.**
- It does not show that capital is not a fluid. It shows that at this sector resolution, at
  quarterly frequency, with these contenders, no fluid term beyond a Darcy-like signal clears a
  gate fixed in advance, and that Darcy does not out-forecast a matched VARX.
- The 8-sector split and the corporate sub-panel were not run.
- The FWTW-versus-w_ij = 1 topology check (spec §5, §7 and §11; deferred by R17) was not run,
  so no conductance verdict says anything about the Fed's from-whom-to-whom network.

**Further disclosures.**
- **Not every stage used the Rust simulator.** Test 3 and Criterion B forecast with the Python
  integrator `fit_models.simulate`, not the Rust `fluidnet` that Stage 0 and Criterion A use.
  The spec (§8) asks for one simulator shared across Stages 0, 3 and 4. A round-trip test
  covers only the M1/M2 parameter mapping between the two.
- **The ns_checks GDP note.** The exploratory script `experiments/realdata/ns_checks.py` folds
  the annual 1951 GDP total into Y for its earliest quarters. This affects only its 1952-start
  exploratory output. The discovery panel (`discovery/panel.py`) builds Y_t from four genuine
  quarterly GDP values and keeps no annual row, so no number in this document is affected.

*Interpretation.* The honest headline is negative for the specific network-fluid terms and mixed
for the Darcy model as a whole. M2 loses as a forecaster. M2 wins on the 2015–2026 summary
vector against the VARX and the agent model, but with a test whose power at 47 quarters was
never measured, and InputDSA does not agree. M2 is sector intercepts plus a κρ term whose
contender failed the gate, so the win is not evidence for the discovered Darcy roles. A stronger test of
the same question would need:
- banks that pass adequacy;
- an ABC that runs past one generation;
- a summary vector with real power to separate the models.

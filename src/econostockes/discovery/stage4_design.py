"""Task 9 pre-registration: the Stage 4 whole-model comparison on the fit window (design §6
Stage 4; rulings R33, R34, R35, R42, R46).

Written and committed with the code, before Stage 0b ran and before any real-data comparison
(order R35: declarations -> Stage 0b, synthetic and bank only -> real comparison). Nothing here
may change after a result is seen; a change that has to be made anyway stops the task.

The four models (the M1-M4 of the spec), all simulating the 246 fit quarters 1953Q3-2014Q4 as
eight sector inflows J (T, 8), slack excluded:
- M1, the discovered ladder at its gated rung (Task 7 checkpoint). No rung passed the gate, so
  M1 is the sector intercepts alpha, a baseline conductance theta0 on w_ij = 1 and a constant
  temperature T0: a nearly trivial model, entered as it is (owner decision of 15 Dec 2026).
- M2, Darcy with kappa rho feedback plus sources (Task 7 checkpoint, kappa 1.07): alpha, kappa,
  theta0, T0.
  M1 and M2 are simulator models (rust/fluidnet) with an ABC prior around their fitted
  parameters (PRIOR below).
- M3, the matched-complexity VARX of R42 (the frozen-grid VARX whose mean-parameter count is
  closest to the fluid models', fit_gate.match_varx over fit_roles.json's candidates): entered
  as a bank (R33): each row is one simulation at one residual-bootstrap parameter draw of the
  fitted VARX; as many rows as the M4 bank, held-out runs as many as M4's, on their own seeds.
- M4, the agent-model bank (results/discovery/abm_bank.npz, 300 rows; its 8 held-out runs are
  Stage 0b's M4 truth worlds, never bank rows).

How the simulations are driven (builder choices, declared here):
- Exogenous inputs (sources S, dilution g, the Baa spread) come from the shared exogenous model
  of forecast.py (the frozen exog_model "ar" and exog_p, fitted on the fit window, Gaussian
  shocks with the full residual covariance), one fresh path per simulated member, started at
  its mean and run BURN_IN quarters before the kept window. Realised S is not used: S_t =
  Delta(FL^A - FL^L)_t / Y_t + J_t contains the realised J_t by construction, so a simulation
  driven by realised S would carry real J into "simulated" J (and into Stage 0b, which must
  never see real J), and M4 has no such input.
- M1 / M2: fluidnet from the real density rho at 1953Q2 (panel.rho_prev[0], the Z.1 state);
  conductance w_ij (1 off the diagonal), the scale theta0 absorbed into alpha, kappa and the
  temperature (theta0 w (phi_j - phi_i) = w (theta0 phi_j - theta0 phi_i); edge noise
  sqrt(2 theta0 w T0) = sqrt(2 w (theta0 T0)); exact, tested against the direct form); SUBSTEPS
  1, exact in distribution for this law (no tau, no memory: the Darcy target is held for the
  quarter and the sub-step edge noise adds to one Gaussian of the same variance). The slack
  node follows the checkpoint's fitted AR (fit_checkpoint.SLACK_RULE: J_i = J_fluidnet_i -
  J_9 / 8, source S + J_9 / 8), started at its mean, BURN_IN quarters, its parameters fixed (not
  in the ABC).
- M3: the VARX J_t = c + sum_l A_l J_t-l + b S_t-1 + d / spread_t-1 + e, e ~ N(0, Sigma), from
  zero lags, BURN_IN quarters with the exogenous path before the kept 246. Residual bootstrap
  of one draw: resample the centred fit-window residual rows with replacement (whole quarters,
  all eight sectors together), rebuild J* recursively from the first max-lag real quarters with
  the realised lagged S and spread (the fixed-regressor residual bootstrap), refit with the
  same fit_varx settings (EBIC selection included), then simulate at the refit. Bank rows are
  the first n finite simulations in draw-index order (draw r seeded by [seed, r]), so 300 rows
  are the first 300 of 500; failed draws are recorded.

ABC priors of M1 and M2 (PRIOR): independent, centred at the full-sample fit; width = PRIOR
["width_se"] times the parameter's moving-block bootstrap standard error over PRIOR["n_boot"]
bags of quarters (all eight sectors of a quarter together; block length = the frozen
block_len), each bag refitted unpenalised exactly as fit_models.fit_ladder fits the model;
normal where the sign is free (alpha, kappa: kappa's sign is never constrained), normal
truncated at 0 where the sign is fixed (theta0 >= 0, T0 >= 0). Parameter vectors: M1 (alpha_1
.. alpha_7, theta0, T0), M2 (alpha_1 .. alpha_7, kappa, theta0, T0); alpha_8 = -sum.

Stage 0b: stage0b.run_stage0b, unchanged, on (M1, M2, M3, M4) with the M3 and M4 held-out runs
as the bank truths; its filled section goes into frozen_config.json (stage0_config.fill_stage0b,
the Stage 0a part byte-identical). Bank adequacy as the procedure declares it; when a bank is
not adequate the banks are enlarged once to stage0_design.STAGE0B_BANK_ENLARGED rows (M4:
build_abm_bank --n-runs 500 into ABM_BANK_ENLARGED, rows by index so rows 0-299 are unchanged;
M3: the first 500 draws) and Stage 0b is rerun unchanged, both runs reported. Both banks are
enlarged together, even when only one is not adequate, so that M3's bank keeps M4's size
(R46). The first run is written to STAGE0B_RUN1 and kept inside the filled section.

Real comparison on the fit window (allow_holdout=False):
- Criterion A: one ABC-SMC run over M1-M4 on the observed J with the Stage 0b settings, summary
  weights and MMD bandwidth (max_simulations and min_bank_hits as frozen), seed
  SEEDS["compare_abc"]; P(M | y_fit), Bayes factors, per-generation epsilon and bank hits; every
  model's posterior predictive (PREDICTIVE_DRAWS of Stage 0b) scored by the MMD check (frozen
  envelope quantile) and the Gaussian synthetic log score (R34; AR(2) angles left out, as in
  Stage 0b), seed SEEDS["compare_predictive"]. Reference rows (not in the model probabilities):
  the random walk (Delta J ~ N(0, cov of Delta J on the fit window), from J at 1953Q3, every one
  of the 246 rows simulated) and the single-sector null (each sector its own AR(p) with
  intercept, p by BIC over SINGLE_SECTOR_LAGS on common rows, independent Gaussian innovations,
  no cross-sector coupling, burn-in from its mean), each PREDICTIVE_DRAWS paths at their
  fit-window estimates, seed SEEDS["references"].
- Criterion B (M1, M2, M3 and the random walk; M4 has no conditioned forecast): forecast.
  rolling_forecasts over the frozen VARX CV origins (run_fit.plan), forecast_paths paths, the
  shared exogenous model (frozen exog_model, exog_p), horizons 1, 2, 4, 8, seed
  SEEDS["forecast"]. M1 / M2: fit_models.ladder_forecaster with the checkpoint specs (refitted
  on the panel cut at each origin; every contender the law needs beyond t0 forecast by the
  shared AR); M3: varx_forecaster with the matched lags and EBIC gamma; random walk:
  nulls.random_walk_forecaster. J primary, rho secondary (R24). Diebold-Mariano for every pair.
  This is the in-sample reference; the holdout belongs to Task 10.
- Lock: stage4_checkpoint.json with what Task 10 needs to score the holdout without refitting.
"""

DESIGN_VERSION = "stage4-1"

FIT_ROLES = "results/discovery/fit_roles.json"
ABM_BANK = "results/discovery/abm_bank.npz"
ABM_BANK_ENLARGED = "results/discovery/abm_bank_500/abm_bank.npz"
OUTPUT = "results/discovery/stage4_abc_fit.json"
CHECKPOINT = "results/discovery/stage4_checkpoint.json"
PILOT = "results/discovery/stage4_pilot.json"
M3_BANK_FILE = "results/discovery/stage4_m3_bank.npz"
STAGE0B_RUN1 = "results/discovery/stage4_stage0b_run1.json"
LAST_QUARTER = "2014Q4"
N_QUARTERS = 246

MODELS = ("M1", "M2", "M3", "M4")
SIMULATORS = ("M1", "M2")
BANKS = ("M3", "M4")
CRITERION_B_MODELS = ("M1", "M2", "M3", "rw")
REFERENCES = ("rw", "single_sector")

BURN_IN = 200                  # quarters: VARX spectral radius 0.97 -> 0.97^200 < 0.003
SUBSTEPS = 1
SINGLE_SECTOR_LAGS = (1, 2, 4, 8)
PRIOR = dict(n_boot=200, width_se=2.0, positive=("theta0", "T0"),
             block_len="frozen thresholds.block_len")

# Fresh base seeds (none used by Tasks 1-8: Stage 0 61000-74000, Task 7 81000-85000, Task 8
# 20261215).
SEEDS = dict(prior_bootstrap=91000, m3_bank=92000, m3_heldout=93000, compare_abc=94000,
             compare_predictive=95000, forecast=96000, references=97000, pilot=98000)

# Quick mode (tests only; never written to results/discovery): tiny banks and budgets.
QUICK = dict(n_boot=4, bank_rows=24, heldout=2, n_origins=3, n_paths=12, predictive_draws=30)

ATTRIBUTE_ALPHA = ("alpha enters the summaries only through M2's rho feedback: the summaries "
                   "are unchanged by constant inflows, so alpha's ABC posterior stays close to "
                   "its prior")

EBIC_FLAG = ("the EBIC penalty 2 gamma log C(K, k) in varx.py (_stepwise_ebic, line 146) is not "
             "monotone in the number of selected terms k: log C(K, k) falls once k > K/2, so "
             "the penalty per added term turns negative past half the candidates (Task 7 "
             "review flag). Disclosed; varx.py is unchanged. The full-window matched VARX "
             "keeps at most 4 of its 66 candidates per equation (k far below K/2); bootstrap "
             "refits report their own counts")

OWNER_NOTES = [
    {"id": "R33", "note": "asymmetry: M1 and M2 get ABC posteriors over their parameters; M3 (the "
                          "matched VARX) and M4 (the agent model) enter as fixed banks"},
    {"id": "R34", "note": "the Criterion A log score is a Gaussian synthetic likelihood on the "
                          "J summary vector (the only form M4 can take), not a forecast "
                          "density"},
    {"id": "in_sample", "note": "in-sample double use: M1 and M2 posteriors and posterior "
                                "predictives use y_fit twice (the priors are centred on the "
                                "fit, the ABC conditions on y_fit again), M4's bank does not, "
                                "and M3's bank is fitted to y_fit once: fit-window Criterion A "
                                "favours the fitted models (realism.py, lines 26-27)"},
    {"id": "stage0a", "note": "Stage 0a: 4 of 12 M1 worlds went to M2 in the synthetic "
                              "model-choice study; MMD power was low (6/54)"},
    {"id": "bank_eps_cap", "note": "bank tolerance cap (Task 5): a 300-row bank cannot be "
                                   "resolved at the tolerance where simulators separate; the "
                                   "final epsilon and the bank hits per generation are "
                                   "reported"},
    {"id": "T8_burn_in", "note": "Task 8: the 30-year burn-in was chosen post hoc (erratum in "
                                 "the ledger: the 120-month pilot's re-cut had shown 30 years "
                                 "passing the failing rows); about 9 of 300 bank rows drift in "
                                 "spending/money over the kept window"},
    {"id": "hygiene", "note": "nothing after 2014Q4 is read; last_quarter 2014Q4 in every "
                              "artifact; no NaN (null with a reason where a value cannot "
                              "exist)"},
    {"id": "M1_trivial", "note": "M1 is the gated ladder with no rung passed: intercepts, a "
                                 "uniform baseline conductance and a constant temperature "
                                 "(owner decision of 15 Dec 2026 to continue on that basis)"},
    {"id": "exogenous", "note": "Criterion A simulations of M1-M3 are driven by the shared "
                                "exogenous model, not realised S, g and spread (realised S "
                                "contains realised J); Criterion B uses the same exogenous "
                                "model from each origin"},
    {"id": "criterion_b_point_fits", "note": "Criterion B forecasts refit M1, M2 and M3 by "
                                             "their point estimators at each origin (no ABC "
                                             "posterior); it is the in-sample reference only"},
    {"id": "ebic", "note": EBIC_FLAG},
]

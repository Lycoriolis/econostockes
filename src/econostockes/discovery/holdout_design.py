"""Task 10 pre-registration: the single-shot holdout 2015Q1-2026Q3 (design §6 Stage 4, §7, §11;
controller ruling R48, owner approval of 16 Dec 2026, "Run holdout as is").

Written and committed with the code, before the rehearsal and before the real run. Nothing here
may change after a holdout score is seen. Order (binding): code + this design + synthetic tests
-> commit; rehearsal (`--rehearsal`, allow_holdout=False, the last 47 fit quarters) -> commit;
fixes found by the rehearsal -> code commit; the real run once (`--confirm-frozen`) -> commit;
docs.

Zero refit (R48.1). Every parameter, particle, bank draw, standardisation constant, summary
weight, MMD bandwidth, forecaster setting and seed comes from stage4_checkpoint.json or
frozen_config.json (pinned below by sha256). The holdout data enter only as observations: the
state at each forecast origin and the targets.
- M1, M2: the checkpoint's fit-window parameters (`models.Mx.fit_window_parameters`) for
  Criterion B, the checkpoint's ABC particles and weights for Criterion A. The LadderFit used by
  `fit_models.simulate` is built from the stored parameters (alpha, beta, theta0, kappa, T0,
  resid_cov_perp, slack AR, weights); it is checked equal to the deterministic fit-window fit.
- M3: the stored full-window matched VARX (`models.M3.full_window_fit`) for Criterion B; for
  Criterion A its 500 bank draws. The bank file stores J, summaries and the draw index only, so
  draw r is regenerated from its stored seed [SEEDS["m3_bank"], r] by the Task 9 procedure
  (stage4_models.bootstrap_refit on the fit window) and accepted only if continuing the same
  generator through Task 9's varx_simulate reproduces the stored fit-window bank row J[r] bit
  for bit (every row is checked). The holdout trajectory then continues that generator.
- M4: the 500-row agent bank (checkpoint path and sha256), unconditioned: the last 47 quarters
  of each row (rows are positional, not dated).
- Random walk: Delta J ~ N(0, the stored fit-window covariance of Delta J). Single-sector null:
  the stored per-sector AR fits.
- Exogenous inputs: the stored shared exogenous model (`exogenous`: AR(1), c, A, cov, fitted on
  the fit window; identical to what forecast.forecast_exogenous fits at origin 2014Q4) stepped
  forward from the observed z_t0 = (S_t0, g_t0, log spread_t0). It is not refitted at later
  origins (deviation from Task 9's in-sample Criterion B, which refitted the exogenous model
  and every forecaster at each origin; R48.1 rules zero refit for the holdout).
- Contenders: rebuilt on the holdout panel with the frozen fit-window standardisation
  (contenders.build_contender_tensors(fit_stats=...)); their fit-window rows must equal the
  fit-window contenders exactly.

Criterion B (R48.2; M1, M2, M3, random walk; never M4). Rolling origins t0 at every quarter
from the window origin (2014Q4) to the last quarter - h, for h in HORIZONS: 47, 46, 44, 40
forecasts. At each origin one simulation of max(HORIZONS) quarters per model (the checkpoint's
n_paths, seed SEEDS["forecast"], the generator streams of forecast.rolling_forecasts:
exogenous default_rng([seed, t0]), model forecast._model_rng(seed, t0, name), t0 the panel
index of the origin) is scored at every h whose target t0 + h lies in the window. The scoring
code is forecast.py's: squared error of the ensemble mean and crps_ensemble, each averaged over
the eight sectors per origin; RMSE = sqrt(mean SE), CRPS = mean; J primary, rho secondary
(forecast.density_paths). Diebold-Mariano with forecast.diebold_mariano (HAC, h - 1 lags,
HLN) for DM_PAIRS on both losses. Verdict rule (spec, unchanged): a model passes only with
lower J CRPS and lower J RMSE than M3 and than the random walk at every h, on the full holdout.

Slices (R48.3). A forecast belongs to the slice of its target quarter. SLICES are given by
position in the 47-quarter window (0 = 2015Q1): ex-COVID = positions 0-19 (2015Q1-2019Q4) and
28-46 (2022Q1-2026Q3); pandemic = positions 20-27 (2020Q1-2021Q4). The rehearsal uses the same
positions on its own window (labelled pseudo slices). The verdict is given on the full holdout;
slices are reported beside it with their number of forecasts per h. DM_NULL_RULE says when a DM
test does not exist.

Criterion A (R48.4; M1-M4, random walk and single-sector references). Observed vector:
summaries.flow_summaries (the frozen function) of observed J over the 47 window quarters.
Draws: the Stage 0b predictive_draws (200) per model, as Task 9:
- one generator default_rng(SEEDS["compare_predictive"]) used in model order M1, M2, M3, M4
  exactly as compare.posterior_predictive uses it (simulators: rng.choice of particles by
  weight, then the simulation; banks: rng.integers over the 500 rows);
- M1 / M2 simulate the 47 window quarters from the observed state at the window origin with
  the drawn particles: rho_t0 observed, exogenous AR from z_t0, slack AR from J_9,t0, no
  burn-in (Task 9 started from stationary means with a burn-in and rho at 1953Q2: the
  holdout question is conditional on the 2014Q4 state);
- M3 simulates from the origin state at each of its 500 bank draws (J lags up to t0, S_t0 and
  spread_t0 for the first step, then the exogenous path), and 200 of the 500 holdout rows are
  drawn as Task 9 drew bank rows;
- M4: the last 47 quarters of each of the 500 rows, 200 drawn as Task 9 drew them;
- references (seed SEEDS["references"], 200 paths each): the random walk from the observed J_t0
  (every one of the 47 rows simulated; Task 9 started it at the first observed quarter), the
  single-sector ARs from each sector's observed lags at t0, no burn-in.
MMD with the frozen bandwidth, weights and envelope quantile; the envelope is the leave-one-out
envelope of realism.mmd_check on the 47-quarter draws (Task 9's procedure at this length). The
Gaussian synthetic log score as in Task 9 (AR(2) angles at weight 0, frozen shrinkage). Verdict
rule unchanged: inside the envelope, lower MMD and higher log score than both M3 and M4. No new
ABC: P(M | y) is not recomputed on the holdout. SUMMARY_RULE handles summaries undefined or
constant at 47 quarters (decided before the rehearsal, confirmed by it; applied to every model
alike). Criterion A and InputDSA are scored on the full window only (SLICE_NULL_REASON).

Role stability (R48.5, descriptive). ROLE_MODELS: the checkpoint's M1 and M2 (built from the
stored parameters) and the Task 7 rung models (run_fit.forecast_specs(rung4=True) without the
drop-one models), each fitted on the fit window by fit_models.fit_ladder exactly as Task 7
fitted them (deterministic, fit-window data only; these fits are not stored in a checkpoint).
One-step prediction of J_t: the deterministic part of fit_models.simulate's first step at
origin t - 1 (observed contenders of quarter t, the state of the inertia filter / strain memory
carried through the observed quarters from its fit-window end), no noise. R^2 on the 1-perp
projection (the slack-free part, as fit_ladder's r2_perp) against the frozen intercept-only
model (the fit-window mean of P_perp J, which is M1's deterministic flux): R^2 = 1 - SSE_model /
SSE_intercept, per slice by target quarter, beside the fit-window r2_perp.

InputDSA (R48.6, R47, descriptive). spectral.fit_dmdc with the frozen dmdc_delays and
dmdc_rank (Task 7's spectral check) of observed window J with inputs u_t = (S_t, 1 / spread_t)
(Task 7's alignment), and of each model's 200 Criterion A trajectories pooled with their own
simulated inputs. Distances (spectral.operator_distance): "procrustes" with include_input
(InputDSA) and "spectral" for M1-M3; M4 and the references have no Z.1 inputs, so for every
model an input-blind fit (inputs None) gives "procrustes" and "spectral" distances too.
"""

DESIGN_VERSION = "holdout-1 (R48)"

CHECKPOINT = "results/discovery/stage4_checkpoint.json"
FROZEN_CONFIG = "results/discovery/frozen_config.json"
OUTPUT = "results/discovery/holdout_results.json"
REHEARSAL_OUTPUT = "results/discovery/holdout_rehearsal.json"
ATTEMPTS_LOG = "results/discovery/holdout_attempts.jsonl"

# Pins (the brief): the filled config's checksum, its Stage 0a checksum, and the checkpoint file.
FROZEN_CONFIG_CHECKSUM = "sha256:fd02730aa0cc16e5bafcf42069bfe9749dadf236df7825025a392d8514021c6f"
STAGE0A_CHECKSUM = "sha256:02be94e6d909ff1d0c137c3d132b0d2da34693d3e6767baec6b88cba4cbd218c"
CHECKPOINT_SHA256 = "sha256:2c6938f6abdcf882a79ab9d77e29cf91928fd7ec8a703e9140f93b25a40749fe"
CHECKPOINT_GIT_SHA = "03586249cf50b3ae900f312387bf925ac1df077e"
# Inputs whose sha256 the checkpoint records (key in checkpoint["inputs"] -> sha field).
CHECKPOINT_INPUTS = {"fit_roles": "sha256", "abm_bank": "sha256", "m3_bank": "sha256",
                     "frozen_config": "file_sha256"}
# The tree must be clean: no tracked file modified anywhere, no untracked file under these.
UNTRACKED_GUARD = ("src/econostockes/discovery", "experiments/discovery", "tests/discovery",
                   "rust/fluidnet")

WINDOW = dict(origin="2014Q4", first="2015Q1", last="2026Q3", n_quarters=47,
              label="holdout 2015Q1-2026Q3 (out of sample, scored once)")
REHEARSAL = dict(origin="2003Q1", first="2003Q2", last="2014Q4", n_quarters=47,
                 label="in-sample rehearsal on the last 47 fit quarters 2003Q2-2014Q4 "
                       "(allow_holdout=False; not a holdout result)")

# Slices by position in the window (0 = first quarter); a forecast goes by its target quarter.
SLICES = {"full": tuple(range(47)),
          "ex_covid": tuple(range(0, 20)) + tuple(range(28, 47)),
          "pandemic": tuple(range(20, 28))}
SLICE_DATES = {"full": "2015Q1-2026Q3", "ex_covid": "2015Q1-2019Q4 and 2022Q1-2026Q3",
               "pandemic": "2020Q1-2021Q4"}
SLICE_NULL_REASON = ("Criterion A and InputDSA need one contiguous series longer than 18 "
                     "quarters (flow_summaries; the DMDc with 5 delays): the pandemic slice "
                     "has 8 quarters and the ex-COVID slice is two disjoint spans, so they are "
                     "scored on the full window only")

CRITERION_B_MODELS = ("M1", "M2", "M3", "rw")
DM_PAIRS = (("M1", "M2"), ("M1", "M3"), ("M1", "rw"), ("M2", "M3"), ("M2", "rw"))
DM_NULL_RULE = ("a DM test is null when it does not exist: fewer than 3 paired forecasts, or the "
                "Harvey-Leybourne-Newbold factor n + 1 - 2h + h(h - 1)/n not positive (the "
                "statistic would be identically 0), or a HAC variance that is not positive "
                "after forecast.py's Bartlett fallback (the statistic would be infinite); "
                "the reason and n are written beside it")

SUMMARY_RULE = ("summaries at 47 quarters: a predictive draw with a non-finite summary is "
                "dropped (as Task 9's _scores did) and counted; a score needs at least 10 "
                "finite draws. A summary with positive log-score weight whose variance is 0 in "
                "any model's or reference's predictive sample is given weight 0 in the log "
                "score of every model and reference alike (realism.gaussian_log_score's own "
                "rule), and listed. The MMD weights are never changed. The rehearsal records "
                "which (if any) summaries trigger the rule")

ROLE_MODELS = ("M1", "M2", "rung1", "rung1_heat", "rung2_circulation", "rung2_memory",
               "rung3_inertia", "rung4_forchheimer", "rung4_carreau")

INPUT_DSA = dict(kinds_with_input=("procrustes", "spectral"),
                 kinds_input_blind=("procrustes", "spectral"), n_starts=8, seed=0,
                 inputs="u_t = (S_t (8), 1 / spread_t)",
                 rehearsal_finding=(
                     "found by the rehearsal (in-sample window 2003Q2-2014Q4) and disclosed, "
                     "not acted on: at 47 quarters the observed DMDc input operator B is "
                     "ill-conditioned (Frobenius norm 88.8, against 0.93 on the 246 fit "
                     "quarters, frozen delays 5 and rank 10), so the with-input Procrustes "
                     "distance is dominated by |B_observed| and nearly equal across models "
                     "(rehearsal 88.72 / 88.74 / 88.76 for M1 / M2 / M3); the input-blind and "
                     "spectral distances are the informative ones. Settings unchanged (R48.6)"))

# Quick mode (synthetic tests only; never written to results/discovery).
QUICK = dict(n_paths=16, predictive_draws=40, m3_rows=12, m4_rows=12)

OWNER_NOTES = [
    {"id": "R33", "note": "asymmetry: M1 and M2 get ABC posteriors over their parameters; M3 "
                          "and M4 enter as fixed banks"},
    {"id": "R34", "note": "the Criterion A log score is a Gaussian synthetic likelihood on the J "
                          "summary vector, not a forecast density"},
    {"id": "in_sample", "note": "fit-window Criterion A uses y_fit twice for M1 and M2 (priors "
                                "centred on the fit, ABC conditioned on y_fit); M3's bank is "
                                "fitted to y_fit once, M4's is not fitted (realism.py 26-27)"},
    {"id": "stage0a", "note": "Stage 0a: 4 of 12 M1 worlds went to M2; MMD power low (6/54). "
                              "Stage 0b repeats it: the M2 truth is recovered 3 of 8 times"},
    {"id": "bank_eps_cap", "note": "bank tolerance cap: the real ABC's final epsilon is 13.25 "
                                   "(bank hits M3 496, M4 63)"},
    {"id": "T8_burn_in", "note": "Task 8: the 30-year burn-in was chosen post hoc (erratum in "
                                 "the ledger); about 9 of 300 bank rows drift"},
    {"id": "hygiene", "note": "nothing after 2014Q4 was read before this task; the holdout is "
                              "read once, by the real run"},
    {"id": "M1_trivial", "note": "M1 is the gated ladder with no rung passed: intercepts, a "
                                 "uniform baseline conductance and a constant temperature "
                                 "(owner decision of 15 Dec 2026)"},
    {"id": "exogenous", "note": "simulations are driven by the shared exogenous model, not "
                                "realised S, g and spread"},
    {"id": "criterion_b_point_fits", "note": "Task 9's fit-window Criterion B refitted M1-M3 "
                                             "by point estimators at each origin; the holdout "
                                             "Criterion B uses the frozen fit-window "
                                             "parameters (zero refit, R48)"},
    {"id": "ebic", "note": "the EBIC penalty in varx.py:146 is not monotone in k (disclosed, "
                           "varx.py unchanged)"},
    {"id": "banks_inadequate", "note": "both banks failed Stage 0b adequacy after the one "
                                       "declared enlargement (M3 argmax 0.75, M4 0.625; 87.5% "
                                       "of runs stopped on min_bank_hits); the owner chose to "
                                       "run the holdout as is (16 Dec 2026)"},
    {"id": "one_generation", "note": "the real ABC ran one generation (epsilon 13.25), so "
                                     "P(M1..M4 | y_fit) = 0.169 / 0.217 / 0.544 / 0.069 is "
                                     "coarse and the M1 / M2 posteriors are near their priors"},
    {"id": "single_sector_best", "note": "the single-sector reference beat every model on the "
                                         "fit window (MMD and log score)"},
    {"id": "m1_log_score", "note": "M1's fit-window log score -1027 is an uninvestigated "
                                   "outlier"},
    {"id": "drift_500", "note": "drift check on the 500-row bank (commit e417332): new rows "
                                "5/200 above 1.5 sd, first 300 9/300; worst new row -2.4%"},
    {"id": "post_hoc_rules", "note": "R39 / R40 (paired one-SE, smallest tied penalty) were "
                                     "decided after real selections were seen; R43: the VARX "
                                     "grid cannot match the fluid models' size, test 3 is "
                                     "decided by the random walk; the gate_v1 no-go is kept; "
                                     "the 30-year burn-in is post hoc with an erratum; EBIC "
                                     "non-monotonicity in varx.py:146"},
    {"id": "R47", "note": "InputDSA and Dirichlet / null p-values are not in "
                          "stage4_abc_fit.json; InputDSA appears on the holdout as descriptive "
                          "only"},
    {"id": "prior_exposure", "note": "exploratory checks saw Z.1 through 2026Q3, so 2015-2026 is "
                                     "a parameter / threshold / model-selection holdout, not a "
                                     "blind one (spec §7)"},
    {"id": "blog_links", "note": "the blog links to the private repository will 404 (owner to "
                                 "decide)"},
]

DEVIATIONS = [
    "Criterion B forecasters use the frozen fit-window parameters at every origin (zero refit, "
    "R48.1); Task 9's in-sample Criterion B refitted M1-M3, the exogenous model and the random "
    "walk's covariance at each origin",
    "Criterion B origins differ by h (2014Q4 .. 2026Q3 - h); one max(h)-quarter simulation per "
    "origin is scored at every h that fits in the window (Task 9 used one origin set for all h)",
    "Criterion A trajectories start from the observed 2014Q4 state with no burn-in (rho, the "
    "exogenous z, the slack, the VARX and single-sector lags); the random walk starts at J_2014Q4 "
    "(Task 9 started it at the first observed quarter, one quarter early, review minor 9)",
    "M3's 500 bootstrap draws are regenerated from their stored seeds (the bank file holds no "
    "parameters) and accepted only when they reproduce every stored fit-window row bit for bit",
    "Criterion A and InputDSA are scored on the full window only (SLICE_NULL_REASON)",
    "Role stability includes the Task 7 rung models refitted on the fit window by the Task 7 "
    "code (deterministic; their parameters are not stored in a checkpoint)",
]

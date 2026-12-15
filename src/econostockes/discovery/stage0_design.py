"""Stage 0 pre-registration: every grid, seed, replicate count, rule and fixed value of Stage 0.

Written and committed before any Stage 0 result was computed (design §6 Stage 0; rulings R8,
R35). Nothing here may change after a result is seen; a change that has to be made anyway is
listed in `POST_HOC_CHANGES` with its reason and is copied into frozen_config.json.

Stage 0a (run before the real-data fit) has two parts:
(A) synthetic power analysis with the Rust simulator on panels with the real structure (the
    246 fit quarters, 8 sectors, real S and g, real contenders as the planted law's inputs,
    boxcar quarterly flows, AR(1)-coloured residuals plus Z.1 discrepancy noise of the real
    size), and a model-choice study on the Task 5 synthetic M1/M2/M3 worlds;
(B) cross-validation on the real fit window only (1953Q3-2014Q4, allow_holdout=False).
Stage 0b (settings that need the agent bank M4) is a procedure (`stage0b.run_stage0b`) whose
settings and seeds are declared here and which runs unchanged after Task 8 builds the bank.
"""

CONFIG_VERSION = "stage0a-1"

# --- the planted law of the synthetic real-structure worlds ------------------------------------
PHI_NAMES = ("gross_saving_gdp", "net_fin_worth_gdp", "leverage_ratio", "val_return_4q_lag")
C_NAMES = ("inv_spread", "pair_mass", "gravity")
T_NAMES = ("gross_turnover_vol", "val_return_4q_vol")
STRAIN_NAME = "credit_growth_3y"
ACTIVE = {"gross_saving_gdp": 0.5, "leverage_ratio": 0.4}     # planted potential slopes
ACTIVE_C = "inv_spread"                                        # planted conductance contender
BASELINE_SHARE = 0.5          # c = cbar (share w + (1 - share) inv_spread / mean inv_spread)
NULLS = ("net_fin_worth_gdp", "val_return_4q_lag", "pair_mass", "gravity")   # kappa = 0
ALPHA_SD = 0.5                # sd of the planted node baselines alpha (sum 0), units of phi
# Signal-to-noise ratio of the Darcy part: Var(signal) / Var(noise), all variances within
# sector (around each sector's mean) and pooled over the 8 sectors. The total variance of the
# synthetic J equals the real one: Var(signal) = V_J SNR / (1 + SNR), Var(noise) = V_J / (1 + SNR),
# of which the discrepancy noise is Var(J_9) / 8 per sector (its sum over sectors has the real
# variance and lag-1 autocorrelation of the slack J_9) and the rest an AR(1) residual projected
# on the sector-sum-zero subspace, with the lag-1 autocorrelation of the real rung-1 residuals.
# An SNR whose noise budget is below the discrepancy alone is infeasible on Z.1 and is skipped.
SNR_GRID = (0.25, 0.5, 1.0, 2.0, 4.0)

# --- go / no-go (plan Phase 4) ------------------------------------------------------------------
# Pre-specified effect size: the smallest Darcy signal the study is built to detect, SNR 0.25
# (the lowest grid point), i.e. a signal carrying 20 % of the real within-sector variance of J.
# Gate: that signal variance exceeds the Z.1 discrepancy residual variance each sector carries,
# Var(J_9) / 8 (the discrepancy spread evenly over the eight sectors, as in the synthetic
# panels). Margin = ratio of the two. Reported beside it, not gating: the ratio against the
# whole Var(J_9), as if the discrepancy sat in one sector.
EFFECT_SIZE_SNR = 0.25

# --- Stage 0a (B): real fit-window cross-validation -------------------------------------------
CV_FOLDS = 6                  # contiguous blocks of quarters, two per era
LAMBDA_GRID = (0.01, 0.02, 0.05, 0.1, 0.2)     # l1_phi and l1_c, normalised penalty units
# Rule: one-standard-error rule. Among the cells whose CV mean squared error is within one
# standard error (sd of the fold MSEs / sqrt(folds)) of the best cell, take the largest
# l1_phi + l1_c; ties go to the larger l1_phi, then the larger l1_c.
# Block length b: Politis-White (2004) automatic block length with the Patton-Politis-White
# (2009) correction, circular/moving block version, on each sector's residuals of the
# full-sample rung-1 fit at the chosen penalties; b = the median over sectors, rounded, >= 1.
# The pooled lag-1 autocorrelation of the same residuals colours the synthetic residuals.
VARX_LAG_SETS = ((1,), (1, 2), (1, 2, 4))
VARX_GAMMAS = (0.25, 0.5, 1.0)
EXOG_P_GRID = (1, 2, 4)       # exogenous AR order: min of the summed per-series BIC, fit window
EXOG_MODEL = "ar"
FORECAST_HORIZONS = (1, 2, 4, 8)
VARX_CV_ORIGIN_START = "1974Q1"   # rolling origins every 4 quarters, last one leaves room for h=8
VARX_CV_ORIGIN_STEP = 4
VARX_CV_PATHS = 200
# VARX rule: the (lag set, gamma) with the lowest mean J CRPS over the origins and horizons;
# ties go to the smaller lag set, then the larger gamma.
DMDC_DELAYS = (1, 2, 3, 4)
DMDC_RANKS = (None, 4, 7, 10, 14)  # None = full delay state; a rank must be < 7 d
DMDC_CV_ORIGIN_START = "1974Q1"    # one-step-ahead rolling origins, every quarter
# DMDc inputs u_t (driving J_t -> J_t+1): S_t (8 sectors) and 1/spread_t, the VARX's
# exogenous terms. Rule: lowest mean squared one-step error of the 1-perp projection of J;
# ties go to fewer delays, then full rank, then the smaller rank.

# --- thresholds frozen by declaration -----------------------------------------------------------
INCLUSION_GRID = (0.6, 0.7, 0.8, 0.9, 0.95)
# Inclusion threshold rule: the smallest of (0.8, 0.9, 0.95) whose pooled null false-selection
# rate (null contenders x seeds x feasible SNRs, inclusion >= threshold) is <= 0.05; if none,
# 0.95, flagged. The spec's value is 0.8; rates at every grid value are reported.
INCLUSION_CANDIDATES = (0.8, 0.9, 0.95)
MAX_NULL_FALSE_SELECTION = 0.05
WINNER_SHARE = 0.8
N_BAGS = 50
N_SURROGATES = 199            # rank test exact at 5 %: (1 + k) / 200
SURROGATE_QUANTILE = 0.95
DETREND = "linear"
ERA_T_THRESHOLD = 1.96
ERA_T_DISCLOSURE = ("The |t| <= 1.96 allowance for 1953-73 was set by the owner after seeing "
                    "t = -1.61 for corporate net borrowing in 1953-69 (spec section 6, Stage 3, "
                    "test 4); strict same-sign consistency across all three eras is reported "
                    "beside it as a sensitivity check.")
RUNG2_FOLDS = 5
RUNG3_ALPHA = 0.05
RUNG4_ALPHA = 0.05
TAU_MAX = 8.0
# l1_T (temperature lasso) is the chosen l1_phi: the same correlation-scale threshold in the
# normalised units of fit_core; its power is measured on the temperature worlds below.
IAAFT_MAX_ITER = 1000
FORECAST_PATHS = 500

# --- rung-2 min_gain calibration ----------------------------------------------------------------
# Null worlds (no circulation, no memory) at RUNG2_SNRS: each fitted with min_gain = 0 and one
# bag; min_gain = max(0, q95 of the null circulation gains, q95 of the null memory gains),
# pooled over SNRs and seeds. Then, on fresh seeds, the false-selection and recovery rates at
# that min_gain: planted circulation (W node inflows with sd 0.5 sd(signal)) and planted
# memory (gain giving an inflow sd 0.5 sd(signal), mem_tau 1).
RUNG2_SNRS = (0.25, 1.0, 4.0)
MIN_GAIN_QUANTILE = 0.95
RUNG2_EVAL_BAGS = 20
PLANTED_CURL = 0.5
PLANTED_MEMORY = 0.5
PLANTED_MEM_TAU = 1.0

# --- rung-3 detection floor tau_min(SNR) --------------------------------------------------------
TAU_GRID = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
# tau_min(SNR): the smallest tau > 0 of the grid from which the detection rate
# (inertia_identified at RUNG3_ALPHA, fitted on the planted support) is >= TARGET_POWER at it
# and at every larger grid tau; None if no such tau ("> 4 quarters"). tau = 0 gives the false
# inertia rate (size).
TARGET_POWER = 0.8

# --- temperature slot ---------------------------------------------------------------------------
# Edge-noise worlds at SNR 1: temperature proportional to (1 - hot) + hot * gross_turnover_vol
# with hot in TEMPERATURE_HOT; inclusion of both T contenders over seeds.
TEMPERATURE_SNR = 1.0
TEMPERATURE_HOT = (0.0, 0.8)

# --- model choice (Task 5 synthetic worlds) and MMD power ---------------------------------------
# M1 = Darcy with kappa rho feedback, edge noise and inertia tau, theta (kappa, log10 T, tau);
# M2 = the same without inertia (Task 5's "M1"), theta (kappa, log10 T); M3 = Task 5's VARX(1),
# theta (a, d). The world's theta is drawn from the true model's prior. Weights 1/MAD^2 and the
# MMD bandwidth (median heuristic) from a pooled prior-predictive pilot of PILOT_PER_MODEL runs
# per model. ABC with the candidate settings below; P(m) per run, the confusion matrix (mean
# posterior probability and argmax frequency), the rate of P(true) > 0.8, the MMD check (q95
# envelope) of every model's posterior predictive against the observed summaries (power = the
# wrong model outside its envelope; size = the true model outside), and the log-score ranking.
ABC_CANDIDATE = dict(n_particles=400, n_generations=16, quantile=0.5, kernel_scale=2.0,
                     min_acceptance=0.005, max_simulations=400_000)
PILOT_PER_MODEL = 300
PREDICTIVE_DRAWS = 200
MMD_QUANTILE = 0.95
LOG_SCORE_SHRINKAGE = 0.1
TAU_PRIOR = (0.0, 4.0)        # uniform prior of M1's tau, quarters

# --- seeds (fresh: none used by Tasks 1-5) ------------------------------------------------------
# Replicate k of a design cell uses numpy default_rng([base, cell..., k]).
SEEDS = dict(rung1=61000, rung2_calibration=62000, rung2_evaluation=63000, rung3=64000,
             temperature=65000, confusion_world=66000, confusion_abc=67000,
             confusion_pilot=68000, confusion_predictive=69000, varx_cv=70000,
             stage0b_world=71000, stage0b_abc=72000, stage0b_pilot=73000,
             stage0b_predictive=74000)

# --- replicate counts ---------------------------------------------------------------------------
# FULL is the run that freezes the config. The pilot times one unit of each sweep and
# extrapolates FULL; if that exceeds about 3 hours the counts are reduced here BEFORE the full
# run, and the reduction is recorded in REPLICATE_REDUCTIONS (it is not a post-hoc change: no
# result is seen by then).
FULL = dict(rung1_seeds=40, rung2_calibration_seeds=30, rung2_evaluation_seeds=20,
            rung3_seeds=20, temperature_seeds=20, confusion_seeds=12)
QUICK = dict(rung1_seeds=2, rung2_calibration_seeds=2, rung2_evaluation_seeds=1,
             rung3_seeds=1, temperature_seeds=1, confusion_seeds=1)
REPLICATE_REDUCTIONS: list[dict] = []

# Quick mode (tests only): tiny grids and budgets, never written to results/discovery.
QUICK_GRIDS = dict(snr=(1.0,), tau=(0.0, 1.5), rung2_snrs=(1.0,), lambda_grid=(0.02, 0.1),
                   varx_lag_sets=((1,), (1, 2)), varx_gammas=(0.5,), varx_origin_step=40,
                   varx_paths=20, dmdc_delays=(1, 2), dmdc_ranks=(None, 4), n_bags=4,
                   rung2_eval_bags=2, pilot_per_model=40, predictive_draws=30,
                   abc=dict(n_particles=40, n_generations=2, quantile=0.5, kernel_scale=2.0,
                            min_acceptance=0.005, max_simulations=4000))

# --- Stage 0b (pending: needs the Task 8 agent bank) --------------------------------------------
# run_stage0b(models, bank_heldout, ...) on synthetic data and the bank only, never real J:
# - pilot: PILOT_PER_MODEL prior-predictive runs of every simulator model plus every bank row;
#   summary weights = scale_weights(pilot) (1/MAD^2, sd where the MAD is 0); MMD bandwidth =
#   median_bandwidth(pilot, weights); MMD envelope quantile MMD_QUANTILE;
# - ABC settings STAGE0B_ABC (always with max_simulations; min_bank_hits refuses a generation
#   in which a bank has fewer rows within eps);
# - model-choice study: STAGE0B_SEEDS_PER_TRUTH worlds per model (simulator truth: theta from
#   its prior; bank truth: a held-out run of that bank, never one of its rows), confusion
#   matrix, P(true) > 0.8 rate, MMD power and size, stop reasons, final eps, bank hits;
# - bank adequacy: adequate when, for every bank truth, the argmax is the true model in
#   >= TARGET_POWER of its worlds and fewer than half of all runs stop on min_bank_hits;
#   otherwise the pre-declared response is to enlarge the bank once to 500 rows (the spec's
#   upper bound) and rerun this procedure unchanged, reporting both runs.
STAGE0B_ABC = dict(n_particles=400, n_generations=16, quantile=0.5, kernel_scale=2.0,
                   min_acceptance=0.005, max_simulations=400_000, min_bank_hits=20)
STAGE0B_SEEDS_PER_TRUTH = 8
STAGE0B_BANK_ENLARGED = 500

# Changes made after a Stage 0 result was seen. No grid, seed, rule, threshold or effect size
# has changed since the declaration above.
POST_HOC_CHANGES: list[dict] = [
    {"what": "run_stage0 stops after the real fit-window part when the go/no-go gate fails "
             "(synthetic sweeps and model-choice study only with continue_after_no_go); "
             "sweeps with no feasible SNR leave inclusion_threshold, min_gain and "
             "tau_min_by_snr null and list them under thresholds.not_calibrated",
     "why": "the first --quick run (the code test) showed the gate fails on the real fit "
            "window (margin 0.246), so no SNR of the grid is feasible; ruling R8 says record "
            "no-go and stop. Procedure only: no value was changed.",
     "seen_before_change": "go/no-go verdict and margin of the quick run (the gate uses no "
                           "grid or replicate, so quick and full give the same verdict)"},
]

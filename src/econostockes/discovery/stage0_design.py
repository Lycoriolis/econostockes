"""Stage 0 pre-registration: every grid, seed, replicate count, rule and fixed value of Stage 0.

Written and committed before any Stage 0 result was computed (design §6 Stage 0; rulings R8,
R35). Nothing here may change after a result is seen; a change that has to be made anyway is
listed in `POST_HOC_CHANGES` with its reason and is copied into frozen_config.json.

Version stage0a-2 (rulings R36-R38, after the owner's 2026-12-15 decision "the slack is a
node"): the noise model, the gate and the edge grids below were re-declared and committed
before the rerun's pilot and full run; every change from stage0a-1 is in `POST_HOC_CHANGES`.
Version stage0a-3 (ruling R39, after the owner's decision "paired one-SE", taken on seeing the
stage0a-2 band hold all 63 cells): the rung-1 penalty rule below is re-declared and committed
before the round-3 pilot and full run; nothing else in the design changes.
Version stage0a-4 (ruling R40, after the owner's decision "smallest tied penalty", taken on
seeing the stage0a-3 choice sit on a real-data plateau): the plateau tie-break below is
declared and committed before the round-4 pilot and full run; nothing else changes.

Stage 0a (run before the real-data fit) has two parts:
(A) synthetic power analysis with the Rust simulator on panels with the real structure (the
    246 fit quarters, 8 sectors, real S and g, real contenders as the planted law's inputs,
    boxcar quarterly flows, residuals with the real residual persistence plus the slack's
    exchange along the all-ones direction), and a model-choice study on the Task 5 synthetic
    M1/M2/M3 worlds;
(B) cross-validation on the real fit window only (1953Q3-2014Q4, allow_holdout=False).
Stage 0b (settings that need the agent bank M4) is a procedure (`stage0b.run_stage0b`) whose
settings and seeds are declared here and which runs unchanged after Task 8 builds the bank.
"""

CONFIG_VERSION = "stage0a-4"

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
# Signal-to-noise ratio of the Darcy part, on the 1-perp subspace (sector sum zero) where the
# Darcy law lives: Var(signal) / Var(residual), all variances within sector (around each
# sector's mean) and pooled over the 8 sectors. V_perp = the real within-sector variance of
# P J (P = I - 11'/8), which equals V_J - Var(J_9) / 64 exactly. Var(signal) = V_perp SNR /
# (1 + SNR), Var(residual) = V_perp / (1 + SNR), so the synthetic 1-perp part has the real
# variance. Noise model (rulings R36, R37):
# - slack exchange: the slack J_9 is a node (owner decision of 15 Dec 2026), not error inside the
#   sector J's. A synthetic slack with the real Var(J_9) and lag-1 autocorrelation (stationary
#   AR(1), `ar1_series`) is exchanged along the all-ones direction: every sector gets -J_9 / 8,
#   so the 1-perp subspace is uncontaminated and the world's J has the real V_J in total. It
#   is a flow the sector accounts book against their source term (Z.1: S = dFL - FU), so S gets
#   the same -J_9 / 8 and the density rho is unaffected by it.
# - residual: a circular block bootstrap (whole quarters, all 8 sectors together, blocks of
#   the real block length b below) of the real rung-1 fit-window residuals at the chosen
#   penalties, projected on 1-perp and rescaled by one constant factor so its pooled
#   within-sector variance in expectation is Var(residual). Chosen over an AR fit because it
#   keeps the real persistence (Politis-White b about 23, not the b about 4 of AR(0.21)), the
#   cross-sector correlation and the non-normality at once. Not in the spec's "AR(1)-colored
#   residuals": a disclosed deviation (ruling R37).
# Every SNR of the grid is feasible under this reading (the discrepancy has no 1-perp part).
RESIDUAL_NOISE = "circular block bootstrap of the real 1-perp rung-1 residuals"
SNR_GRID = (0.25, 0.5, 1.0, 2.0, 4.0)

# --- go / no-go (plan Phase 4) ------------------------------------------------------------------
# Pre-specified effect size: the smallest Darcy signal the study is built to detect, SNR 0.25
# (the lowest grid point), i.e. a signal carrying 20 % of the real within-sector variance.
# gate_v1 (stage0a-1, the "independent sector errors" reading, kept and reported): the slack
# J_9 is the sum of independent measurement errors inside the sector J's; whatever their split
# over sectors, the mean per-sector error variance is Var(J_9) / 8. Gate: the effect-size
# signal V_J SNR / (1 + SNR) exceeds Var(J_9) / 8. Margin = ratio of the two. Result
# (stage0a-1): no-go, margin 0.246, largest feasible SNR 0.23.
# gate (v2, deciding; the slack-node reading, ruling R36): the effect-size signal against the
# discrepancy's 1-perp variance, which is 0 by construction (the slack is exchanged along the
# all-ones direction), so the gate passes by construction; the margin is unbounded and
# recorded as null. Detectability is decided by the power sweeps, reported as they come out.
EFFECT_SIZE_SNR = 0.25

# --- Stage 0a (B): real fit-window cross-validation -------------------------------------------
CV_FOLDS = 6                  # contiguous blocks of quarters, two per era
# Penalty grids (ruling R38: stage0a-1 chose (0.2, 0.2), the l1_phi corner, and l1_c was inert,
# every conductance contender exactly 0 in every fold at 0.01-0.2; l1_phi extended up, l1_c
# extended down to where conductance contenders can enter).
L1_PHI_GRID = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0)
L1_C_GRID = (0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2)
# Rule (stage0a-3, ruling R39): paired one-standard-error rule on the CV loss. Loss
# (stage0a-2): the mean squared error of the
# 1-perp projection of the held-out J / scale. The fitted flows lie in 1-perp, so the slack's
# equal share adds a per-fold constant to every cell's loss: it never moves the best cell, only
# widens the one-SE band; under the slack-node reading it is not Darcy error. The fit itself is
# unchanged (fit_core on the panel J, as Task 7 fits it); the raw-J loss and its choice are
# reported beside it. best = the cell with the lowest mean fold loss. For every cell c, the
# fold-wise differences d_k = L_k(c) - L_k(best), k = 1..K, and SE_c = sd(d, ddof=1) / sqrt(K);
# c is in the band when mean(d) <= SE_c (best itself always is). Among the cells in the band
# take the largest l1_phi + l1_c; ties go to the larger l1_phi, then the larger l1_c. This is the
# only one-SE rule of Stage 0 (VARX, DMDc and the exogenous order take the lowest loss / BIC).
# selection_v1 (stage0a-1/2, unpaired: the band was best + sd(best's fold losses) / sqrt(K),
# which the 1953-63 fold's loss inflated) is computed on the same table and reported beside
# it, with its band size and whether its fit is empty.
# Plateau tie-break (stage0a-4, ruling R40), after the paired rule picks the simplest in-band
# cell c*. Two cells give the identical real CV fit when, in every fold, their fits have the
# same set of active contender terms (potential and conductance) and their fold losses agree
# within rtol PLATEAU_RTOL (atol 0). The l1_c plateau of c*: the in-band cells with c*'s l1_phi
# whose fits are identical to c*'s; take its member with the smallest l1_c (c1). Then the l1_phi
# plateau: the in-band cells with c1's l1_c whose fits are identical to c*'s; take its member
# with the smallest l1_phi. The axes on which the plateau had more than one member are
# reported. selection_v2 (stage0a-3: paired one-SE, simplest tie-break, i.e. c*) is reported
# beside the choice, with selection_v1.
# The chosen full-sample fit is recorded as empty when it has no potential and no conductance
# contender term (every phi slope and every theta beyond the baseline exactly 0): its residual
# is then the 1-perp J itself, so the synthetic residual bootstrap resamples real P J. Only the
# emptiness and the numbers of active terms of real fits are recorded, never which contenders
# are active (those belong to the Task 7 fit; stage0a-3 recorded them, see POST_HOC_CHANGES).
# Plateau (reported in at_grid_edge): a chosen l1 on its grid's edge whose real CV fit is
# identical (as above) to that of the next value inward, the other penalty fixed.
PLATEAU_RTOL = 1e-9
# Block length b: Politis-White (2004) automatic block length with the Patton-Politis-White
# (2009) correction, circular/moving block version, on each sector's 1-perp residuals of the
# full-sample rung-1 fit at the chosen penalties (stage0a-1: raw residuals, which carry the
# slack's share; both are reported); b = the median over sectors, rounded, >= 1.
# The same 1-perp residuals feed the synthetic residual bootstrap.
# Checked and reported (ruling R36): the full-sample fit at the chosen penalties on J and on
# its 1-perp projection at the same scale (identical up to round-off), and the ratio of the
# two rms scales (the fit's normalisation includes the slack's share, so a fit on the 1-perp
# projection with its own scale would put the penalties at a different effective level).
# R38: stage0a-1 chose lags (1, 2, 4), gamma 1.0, exog p 4 and DMDc d 4, each on its grid's edge.
VARX_LAG_SETS = ((1,), (1, 2), (1, 2, 4), (1, 2, 4, 8))
VARX_GAMMAS = (0.25, 0.5, 1.0, 2.0)
EXOG_P_GRID = (1, 2, 4, 8)    # exogenous AR order: min of the summed per-series BIC, fit window
EXOG_MODEL = "ar"
FORECAST_HORIZONS = (1, 2, 4, 8)
VARX_CV_ORIGIN_START = "1974Q1"   # rolling origins every 4 quarters, last one leaves room for h=8
VARX_CV_ORIGIN_STEP = 4
VARX_CV_PATHS = 200
# VARX rule: the (lag set, gamma) with the lowest mean J CRPS over the origins and horizons;
# ties go to the smaller lag set, then the larger gamma.
DMDC_DELAYS = (1, 2, 3, 4, 5, 6)
DMDC_RANKS = (None, 4, 7, 10, 14)  # None = full delay state; a rank must be < 7 d
DMDC_CV_ORIGIN_START = "1974Q1"    # one-step-ahead rolling origins, every quarter
# DMDc inputs u_t (driving J_t -> J_t+1): S_t (8 sectors) and 1/spread_t, the VARX's
# exogenous terms. Rule: lowest mean squared one-step error of the 1-perp projection of J;
# ties go to fewer delays, then full rank, then the smaller rank.
# at_grid_edge (cv): every chosen value that sits on the first or last value of its grid
# (l1_phi, l1_c, VARX lag set and gamma, exog p, DMDc delays; the DMDc rank against the
# numeric ranks allowed at the chosen d). Reported, not acted on in this run.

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
# Common random numbers: replicate k of a sweep draws its world from seed_of(base, k), with no
# SNR or tau index, so the same world draw (alpha, slack path, bootstrap blocks, edge noise)
# recurs in every SNR and tau cell of that sweep, and cells differ only by the planted effect
# (paired comparisons across SNR and tau; rates of different cells are not independent). Fits
# use default_rng([base, k, 1]). (Declared as "default_rng([base, cell..., k])" up to
# stage0a-2, which the code never did; corrected wording, the code is unchanged.) Every rate is
# reported with its count, n and Clopper-Pearson 95 % interval (`stage0_rates`). Seeds unchanged
# in stage0a-2 and stage0a-3: stage0a-1 stopped at no-go before any synthetic world or
# model-choice run; stage0a-3 reuses stage0a-2's worlds, which keeps the rounds paired.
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
QUICK_GRIDS = dict(snr=(1.0,), tau=(0.0, 1.5), rung2_snrs=(1.0,), l1_phi_grid=(0.02, 0.1),
                   l1_c_grid=(0.001, 0.1),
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

# Changes made after a Stage 0 result was seen. Up to stage0a-1 no grid, seed, rule, threshold
# or effect size changed after the declaration; stage0a-2 (below) changes them after the
# stage0a-1 no-go was seen, every change listed with its reason.
_SEEN_V1 = ("stage0a-1 frozen config: gate no-go (margin 0.246, max feasible SNR 0.23) and its "
            "real fit-window CV (l1 (0.2, 0.2) at the l1_phi corner, l1_c inert, b = 23, "
            "residual lag-1 0.21, VARX lags (1, 2, 4) gamma 1.0, exog p 4, DMDc d 4 r 10); "
            "no synthetic sweep or model-choice run had been made")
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
    {"what": "slack-node reading (stage0a-2): the synthetic discrepancy is the slack J_9 "
             "exchanged along the all-ones direction (-J_9 / 8 per sector, offset in S so rho "
             "is unaffected) instead of independent AR(1) errors of variance Var(J_9) / 8 in "
             "each sector; the SNR is defined on the 1-perp subspace; the deciding gate is the "
             "effect-size signal against the discrepancy's 1-perp variance (0 by "
             "construction), the stage0a-1 gate is kept as gate_v1",
     "why": "owner decision of 15 Dec 2026, made after seeing the stage0a-1 no-go: the slack is a "
            "real but unmeasured counterpart, not measurement error inside each sector's J "
            "(spec section 5, slack-node paragraph; ruling R36)",
     "seen_before_change": _SEEN_V1},
    {"what": "synthetic residuals: circular block bootstrap of the real 1-perp rung-1 "
             "residuals (block length b) instead of an AR(1) with the residuals' lag-1 "
             "autocorrelation; b and the residual statistics are computed on the 1-perp "
             "residuals (raw ones reported)",
     "why": "reviewer: the real residuals have Politis-White b about 23 (up to 27 per sector) "
            "while AR(0.21) gives b about 4, so synthetic power was optimistic (ruling R37; "
            "deviation from the spec's AR(1)-coloured residuals)",
     "seen_before_change": _SEEN_V1},
    {"what": "grids extended one step past the edge where stage0a-1's optimum sat: l1_phi up "
             "to 0.5, 1.0; l1_c down to 0.005, 0.002, 0.001, 0.0005 (separate l1_phi and l1_c "
             "grids); VARX lag set (1, 2, 4, 8); EBIC gamma 2.0; exog p 8; DMDc d 5, 6. The "
             "rung-1 CV loss is the 1-perp MSE (raw-J loss reported)",
     "why": "ruling R38: an optimum on its grid's edge is not located; l1_c was inert at "
            "0.01-0.2 (conductance contenders exactly 0 in every fold). CV stays on the fit "
            "window only",
     "seen_before_change": _SEEN_V1},
    {"what": "rung-1 penalty rule: paired one-SE (SE of each cell's fold-wise loss difference "
             "to the best cell) instead of the unpaired one-SE (sd of the best cell's fold "
             "losses); selection_v1 (unpaired one-SE): (l1_phi 1.0, l1_c 0.2), empty rung-1 "
             "fit; 63/63 cells in band, kept and reported beside the paired choice",
     "why": "owner decision of 15 Dec 2026 (ruling R39), made after seeing the stage0a-2 "
            "result: the unpaired band held every cell of the grid (the 1953-63 fold's MSE "
            "1.15 against 0.14-0.52 inflated the between-fold sd), so the choice was set by "
            "the grid's extent and gave the empty rung-1 fit; the chosen cell was 4.3 paired "
            "SEs worse than the best",
     "seen_before_change": "stage0a-2 frozen config and its review: selection (1.0, 0.2) with "
                           "63/63 cells in band, best cell (0.02, 0.01), the l1_phi 0.5 and "
                           "1.0 rows identical, the empty fit, every sweep rate"},
    {"what": "rung-1 plateau tie-break: among the in-band cells whose real CV fit is identical "
             "to the paired rule's simplest cell (same active terms in every fold, fold losses "
             "equal within rtol 1e-9), the smallest l1_c, then the smallest l1_phi; "
             "selection_v2 (paired one-SE, simplest tie-break): (l1_phi 0.05, l1_c 0.2), kept "
             "and reported beside it. Real fits' active contenders are no longer recorded "
             "(emptiness and term counts only)",
     "why": "owner decision of 15 Dec 2026 (ruling R40), made after seeing the stage0a-3 "
            "result: at l1_phi 0.05 the cells l1_c 0.01-0.2 give the same real CV fit (fold "
            "losses equal to 1e-15, no conductance term in any fold), so the simplest "
            "tie-break took the grid's top, where the planted conductance has no power "
            "(inv_spread 0/40 at every SNR). Disclosed (review I-2): R39 was decided knowing "
            "the stage0a-2 real fit was empty, and R40 after the committed stage0a-3 config "
            "had recorded which contenders the real full-sample rung-1 fit selects; both rule "
            "changes are therefore post hoc with respect to the real selections. That record "
            "stays in git history (commit 6ce245c)",
     "seen_before_change": "stage0a-3 frozen config and its review: selection (0.05, 0.2), "
                           "band 21/63, the real fit's active contenders, the l1_c plateau, "
                           "every sweep rate"},
]

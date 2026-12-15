"""Task 7 pre-registration: how the real-data role discovery (design §6 Stages 1-3) on the fit
window 1953Q3-2014Q4 is run, tested and labelled.

Written and committed with the code, before the full run and before any real result of this
task was computed. Every threshold, penalty, count and setting comes from the frozen Stage 0
config (results/discovery/frozen_config.json, checksum pinned below) and is read from it at run
time; nothing here may change after a real result is seen. What this module adds are the
choices Stage 0 left to Task 7: the statistics of the four tests, the forecasters of test 3,
the era-gate reading for sign-constrained parameters, the verdict rule, the seeds, and the
checkpoint definitions for Task 9.

Stages 1+2 (the fits, graded evidence)
- Rung 1: `fit_rung1` offered every potential (4) and conductance (3) contender, frozen l1_phi,
  l1_c, n_bags, block_len. Temperature: `fit_temperature` on that fit, both T contenders, frozen
  l1_T. Support of the higher rungs (the rung-1 contenders Stages 1+2 identify): rung-1
  contenders with inclusion >= the frozen threshold and verdict "identified" by
  `identify_roles` over (rung 1, temperature). Rung 2: `fit_rung2` on that support (frozen
  rung2_folds, min_gain, mem_taus, n_bags, block_len). Rung 3: `fit_rung3` (frozen alpha,
  tau_max). Rung 4: `fit_rung4` (frozen alpha; 1/spread always added). Final roles:
  `identify_roles` over (rung 1, temperature, rung 2) with the frozen threshold and
  winner_share and VARIABLES below.
- Per-era fits: every rung refitted on each era of ERAS alone, with the same settings.

Stage 3: the four tests, for every slot contender and every flux-rung term
(terms: the 4 potential, 3 conductance and 2 temperature contenders; rung 1 itself; rung-2
circulation; rung-2 strain memory (credit_growth_3y); rung-3 inertia; rung-4 Forchheimer and
rung-4 Carreau). A test that cannot be run is recorded as null with its reason.
1. Inclusion: block-bootstrap inclusion >= threshold and no role-swapping (identify_roles not
   "not identified"; "excluded" by the one-role rule also fails). Inclusion per term:
   potential / conductance / temperature / strain contenders: their bagged inclusion; rung 1:
   share of rung-1 bags with at least one non-zero contender term; circulation: share of
   n_bags moving-block bags in which the circulation variant beats rung 1 on the quarters the
   bag left out by more than min_gain (as fit_rung2 bags the strain); inertia: share of bags in
   which fit_rung3 on the bag's quarters gives inertia_identified; Forchheimer / Carreau: share
   of bags in which fit_rung4's verdict is that law. Bags of the dynamic rungs (3, 4) treat
   the joins between blocks as consecutive quarters (one join per block_len quarters).
2. Surrogates (n_surrogates each, frozen quantile and detrend): the term beats the null when
   its statistic exceeds the null quantile of BOTH surrogate families.
   - potential / conductance contenders: statistic = the contender's flux share (`effect`) in
     the full-sample penalised rung-1 fit; families: phase surrogates (J fixed) of the 7
     rung-1 contenders in one block, and sector shuffles of the same 7. Rung 1: statistic =
     the fit's R^2, same surrogates.
   - temperature contenders: statistic = variance share (`effect`) in `fit_temperature` on the
     real rung-1 fit; families: phase surrogates of the 2 T contenders in one block (common
     span from 1954Q1), and sector shuffles of them.
   - circulation and memory: statistics = the circulation and memory variants' held-out gains
     in `fit_rung2`; families: phase surrogates of the support plus credit_growth_3y in one
     block (common span from 1956Q1), and sector shuffles of the same names.
   - inertia: statistic = the common-factor LR of `fit_rung3`; families: phase surrogates of
     the support in one block, and sector shuffles. No support: test 2 null (not runnable).
   - Forchheimer / Carreau: statistic = forchheimer_lr / carreau_lr of `fit_rung4`; families:
     multivariate IAAFT over (J, support + inv_spread), and sector shuffles of those names.
   Same sample (Task 4 note): every statistic, on the data and on each surrogate, is computed
   on the panel trimmed to the common valid span of the surrogated block (`same_sample`), and
   the run refuses a surrogate fit whose sample differs from the data fit's.
3. Forecast: rolling free simulation from the Stage 0 VARX origins (cfg cv.varx: 1974Q1 every
   4 quarters while h = 8 fits in the window), forecast_paths paths, the shared exogenous AR(p)
   of forecast.py with the frozen exog p, t0 information only (every model refitted on the
   panel cut at the origin). Baselines: the frozen VARX (lags, EBIC gamma) and the random walk.
   Fluid forecasters (`fit_models`): "rung1" (penalised rung 1, all 7 offered, frozen l1);
   "rung1_heat" (rung1 plus edge noise of the fitted temperature, both T offered, frozen l1_T);
   "rung2_circulation", "rung2_memory", "rung3_inertia", "rung4_forchheimer", "rung4_carreau"
   (the support the penalised rung-1 fit selects at the origin, refitted unpenalised with the
   component); "rung1_without_<k>" for each of the 7 (graded evidence only: the drop-one
   forecast contribution of contender k). Term -> model: potential / conductance contenders
   and rung 1 -> rung1; temperature contenders -> rung1_heat; circulation, memory, inertia,
   Forchheimer, Carreau -> their own. Contenders the law needs beyond the origin are forecast
   from t0 information: rho_{t-1} from the model's own density path (exact continuity with the
   shared S and g paths), 1/spread from the shared spread paths, node mass (pair_mass,
   gravity) by an AR(p) on log mass, every other node contender by an AR(p) with intercept on
   its own standardised series (p = the frozen exog p; Gaussian shocks with the residual
   covariance across the 8 sectors). Noise: the 1-perp in-sample residual covariance (or, for
   rung1_heat, the conservative edge noise sqrt(2 c Tbar) eta), and the slack node's equal
   share -J_9 / 8 per sector with J_9 forecast by an AR(p) on its own history.
   Rule: a model passes against a baseline when its J CRPS AND its J RMSE are lower than the
   baseline's at every horizon in {1, 2, 4, 8}; the term passes test 3 when its model passes
   against both the VARX and the random walk. J is primary (R24); rho and the 1-perp
   projection of J are reported, with Diebold-Mariano on CRPS and squared error per horizon.
4. Era signs (frozen |t| threshold). Signed parameters (potential slopes incl. kappa, the
   memory gain, the circulation's projection on its full-sample inflow vector): gate = same
   non-zero sign in 1974-94 and 1995-2014, and no 1953-73 coefficient of the opposite sign
   with |t| > threshold (an opposite non-zero coefficient with no t, bootstrap sd 0, counts as
   significant); strict (sensitivity, reported beside) = the same non-zero sign in all three
   eras. Sign-constrained parameters (conductance theta >= 0, temperature gamma >= 0, tau >= 0,
   Forchheimer beta >= 0, Carreau ratio >= 1) cannot take the opposite sign: gate = the term
   is present (> 0, ratio > 1) in 1974-94 and 1995-2014; strict = in all three. Rung 1 as a
   term: gate = the per-era penalised rung-1 fit has at least one contender with inclusion >=
   threshold in 1974-94 and 1995-2014; strict = in all three. Era coefficients: rung-1 and
   temperature contenders from their fits' unpenalised era refits (era_coefficients, era_t);
   memory from fit_rung2's strain evidence; circulation from per-era circulation fits with
   block-bootstrap t; tau and the rung-4 laws from the per-era fits.

Verdicts (spec anti-goal: never call a term absent without power). "present": all four tests
pass. "not identified": test 1 fails by role-swapping. Otherwise, if every test that failed
was run and the term's Stage 0 power at the frozen setting is >= 0.8: "absent (tested: Stage 0
power P at the frozen setting)"; if the power is < 0.8 or was not measured, or a test could not
be run and none failed: "not testable (...)". Stage 0 power (frozen_config stage0a), at the
effect-size SNR (thresholds.snr_floor_effect_size) and the inclusion threshold: rung-1
contenders planted in Stage 0 (gross_saving_gdp, leverage_ratio, inv_spread): their
selection rate; rung 1: the largest of those (a lower bound of finding at least one); T
contenders: the selection rate with planted turnover temperature (the only setting measured,
SNR 1); memory: the strain selection rate in memory worlds; circulation: the circulation
selection rate in circulation worlds; inertia: the detection rate at tau_min(SNR) (absence
then means no tau >= tau_min); contenders that were Stage 0 nulls and the rung-4 laws: not
measured. The verdict with the strict era reading is reported beside (verdict_strict).

Graded evidence beside the gate (not one of the four tests):
- Dirichlet-energy null (plan phase 3): E_D = mean over quarters of phi_t' L_t phi_t /
  ||phi_t||^2 (phi_t centred, L_t the Laplacian of the fitted conductance) of the full-sample
  rung-1 potential, against (a) sector-label permutations of phi and (b) potentials matched in
  the eigenbasis of the time-average Laplacian (phi rotated within each eigenspace of mean L by
  one random orthogonal map per draw). Two-sided rank p. If both nulls have no spread (every
  1-perp potential has the same energy, as on K8 with an edge-uniform conductance), it is
  reported as degenerate, not as evidence.
- Spectral check: input-conditioned DMDc on the 1-perp projection of J with the frozen delays,
  rank and inputs (S_t, 1/spread_t). Macro-conditioned surrogates: the full-sample rung-1
  Darcy inflow on the real contenders plus a circular block bootstrap (frozen block_len) of
  the real 1-perp residuals, n_surrogates of them. Reported: `spectral_reference` (complex
  pairs, negative real roots, embeddability against the surrogates) and
  `surrogate_operator_test` with the eigenvalue (spectral) distance at the frozen quantile.

Checkpoint for Task 9 (parameters for forward simulation without refitting):
- M1, the discovered ladder at its gated rung: the full-sample unpenalised fit on the potential
  and conductance contenders whose verdict is "present", plus every higher-rung term that is
  "present" and the present temperature contenders (temperature constant T_0 when none).
- M2, Darcy with kappa rho feedback plus sources: the full-sample unpenalised fit on
  net_fin_worth_gdp plus the present potential and conductance contenders, constant
  temperature T_0.
Both in J units with the frozen standardisation, in the parametrisation of fluidnet.
"""

FROZEN_CONFIG = "results/discovery/frozen_config.json"
FROZEN_CHECKSUM = "sha256:02be94e6d909ff1d0c137c3d132b0d2da34693d3e6767baec6b88cba4cbd218c"
FROZEN_CONFIG_VERSION = "stage0a-4"
LAST_QUARTER = "2014Q4"

PHI_NAMES = ("gross_saving_gdp", "net_fin_worth_gdp", "leverage_ratio", "val_return_4q_lag")
C_NAMES = ("inv_spread", "pair_mass", "gravity")
T_NAMES = ("gross_turnover_vol", "val_return_4q_vol")
STRAIN_NAME = "credit_growth_3y"
SPREAD_NAME = "inv_spread"
# One variable, one role: the valuation return r_s enters the potential slot (its 4-quarter sum)
# and the temperature slot (its 5-quarter volatility). Every other contender is its own variable.
VARIABLES = {"val_return_4q_lag": "valuation_return", "val_return_4q_vol": "valuation_return"}

# Stage 0 actives (planted in the power sweeps); the other contenders were nulls there.
STAGE0_PLANTED = ("gross_saving_gdp", "leverage_ratio", "inv_spread")
STAGE0_PLANTED_T = "gross_turnover_vol"
POWER_TARGET = 0.8

RUNG_TERMS = ("rung1", "circulation", "memory", "inertia", "forchheimer", "carreau")
FORECAST_MODELS = ("rung1", "rung1_heat", "rung2_circulation", "rung2_memory", "rung3_inertia",
                   "rung4_forchheimer", "rung4_carreau")
BASELINES = ("varx", "rw")
TERM_MODEL = {"rung1": "rung1", "circulation": "rung2_circulation", "memory": "rung2_memory",
              "inertia": "rung3_inertia", "forchheimer": "rung4_forchheimer",
              "carreau": "rung4_carreau"}

# Fresh seeds (Stage 0 used 61000-74000; earlier tasks used none of these).
SEEDS = dict(rung1=81000, temperature=81100, rung2=81200, circulation_bags=81300,
             rung3_bags=81400, rung4_bags=81500, eras=81600,
             phase_rung1=82000, shuffle_rung1=82100, phase_heat=82200, shuffle_heat=82300,
             phase_rung2=82400, shuffle_rung2=82500, phase_rung3=82600, shuffle_rung3=82700,
             iaaft_rung4=82800, shuffle_rung4=82900, forecast=83000, spectral=84000,
             dirichlet=85000)

# Quick mode (tests only): tiny counts; never writes results/discovery.
QUICK = dict(n_bags=2, n_surrogates=3, n_origins=2, n_paths=12, rung4_surrogates=1,
             rung4_bags=1, rung4_eras=False, rung4_forecast=False)


# --- Fix round 1 (post hoc; owner decisions and rulings R41, R42 of 2026-12-15) -----------------

FIX_ROUND_1 = """Fix round 1: declared and committed BEFORE test 3 is rerun. Everything above stays as
the record of what the first run (6715b78, fit_roles.json at 3fb9561) pre-registered. The
changes below were decided AFTER that run's results were seen (post hoc) and are disclosed as
such in fit_roles.json ("revision").

1. Verdict vocabulary (R41; spec section 3 anti-goal: never "absent" without power for the test
   that rejects). Stage 0 measured the power of test 1 only (selection / detection rates,
   `stage0_power`); tests 2, 3 and 4 have no measured power. A term is
   - "present" when all four tests pass;
   - "not identified (...)" when test 1 fails by role-swapping, or when the term is not
     identifiable on the support (item 3);
   - "absent (tested: test 1 failed; Stage 0 power P at S)" when test 1 failed and its Stage 0
     power is measured and >= 0.8 (the failing test's own power);
   - "not testable (test 1 failed; Stage 0 power P < 0.8 at S ...)" when test 1 failed with a
     measured power below 0.8 and no failing test has power >= 0.8;
   - "fails gate: test k[, j] (power unmeasured); passes tests ..." when every failing test has
     unmeasured power (the tests passed are shown beside it);
   - "not testable (...)" when no test failed but one could not be run or is uninformative.
   Tests that are uninformative or not runnable never feed a verdict.
2. Temperature test 2 (review I4): the variance share among selected temperature contenders is
   bounded at 1 and ties at the bound on data and surrogates, so it cannot pass: recorded as
   "uninformative (zero power by construction)", passed null; the surrogate values are kept.
3. Circulation (review I3): with no time-varying conductance in the rung-2 support the
   conductance is constant, and a constant 1-perp circulation inflow lies in the span of the
   sector intercepts alpha (L_w has rank 7 on 1-perp). Detected structurally (no conductance
   contender in the support) and confirmed numerically (every held-out, fold and bag gain below
   1e-10 in absolute value). Then tests 1, 2 and 4 are null ("not identifiable: constant
   circulation inflow collinear with the sector intercepts under time-invariant conductance")
   and the verdict is "not identified (collinear with the sector intercepts on this support)",
   flagged like the degenerate Dirichlet null.
4. One inertia reading (review M1): tau is the inertia model's tau (white errors, `Rung3Fit.tau`)
   throughout: full sample, per-era fits (test 4) and the bag tau quantiles (rung-3 bags are
   recomputed with the same seeds to record it; their inertia_identified decisions, test 1, are
   unchanged). The detector's decision stays inertia_identified (common-factor test at the
   frozen alpha with tau_encompassing > 0), the decision Stage 0's detection power refers to;
   tau_encompassing is reported beside it as part of that detector.
5. Matched-complexity VARX for test 3 (R42; owner decision "Matched size"). For each fluid
   model under test, k_fluid = its number of estimated mean parameters on the full fit window:
   sector intercepts alpha (7), non-zero potential slopes (kappa included), theta0, non-zero
   conductance slopes, the higher-rung parameters (circulation 7, memory gain and memory tau 2,
   inertia tau 1, Forchheimer beta 1, Carreau ratio and scale 2) and the slack AR mean
   (intercept and p coefficients); noise parameters (residual covariance, T0, gamma) are not
   mean parameters. Among the frozen Stage 0 VARX grid settings (cv.varx lag_sets x gammas),
   each fitted on the fit window, the matched VARX is the one whose non-zero mean-parameter
   count (`VARXFit.n_params`: intercepts and non-zero slopes) is closest to k_fluid; ties:
   fewer parameters, then shorter maximum lag, then the grid order (lag sets, then gammas, as
   listed in the config). Test 3 is then the strict rule unchanged (owner: "Keep the strict
   rule"): J CRPS and J RMSE below the matched VARX's and the random walk's at every h. The
   CV-best frozen VARX result is reported beside as "test3_varx_cvbest" (the first run's test 3,
   recomputed), disclosed as post hoc. Margins and Diebold-Mariano p-values (CRPS and squared
   error) are reported beside every comparison.
6. Rerun scope: Stages 1+2 are recomputed (deterministic; checked equal to the first run),
   then only the 39 forecast origins (every fluid model, the random walk, the CV-best VARX and
   every matched VARX setting; seeds per model name, so the first run's fluid losses are
   reproduced and checked) and the rung-3 bags (item 4). Surrogate, era and other bag results
   are taken from the first run's fit_roles.json unchanged.
"""

FIRST_RUN = {"git_sha": "6715b783e7dfc5bdae2f2f64073d3ece284781d3", "commit": "3fb9561",
             "path": "results/discovery/fit_roles.json"}
UNIDENTIFIABLE_GAIN = 1e-10
CIRCULATION_COLLINEAR = ("not identifiable: constant circulation inflow collinear with the "
                         "sector intercepts under time-invariant conductance")
T_TEST2_UNINFORMATIVE = ("uninformative (zero power by construction): the variance share among "
                         "selected temperature contenders is bounded at 1 and ties at the bound "
                         "on data and surrogates")

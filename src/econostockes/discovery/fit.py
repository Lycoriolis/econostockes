"""The flux ladder fitted on observed quarterly inflows (design §5 ladder, §6 Stages 1+2, §11).

Every fit takes a `DiscoveryPanel` and its `ContenderSet` (row t of a contender is what the law
uses in quarter t; the contenders are already lagged) and refuses a panel that reaches into the
holdout. Thresholds and penalties are arguments; results are plain dataclasses of floats, lists
and dicts (`dataclasses.asdict` gives JSON).

Rung 1, the joint reduced-rank bilinear Darcy law, on the n = 8 sector nodes:

    J_i,t = sum_j c_ij,t (phi_j,t - phi_i,t),
    phi_i,t = alpha_i + sum_k beta_k X_k,i,t                (sum_i alpha_i = 0, Var(phi) = 1)
    c_ij,t = theta_0 w_ij + sum_m theta_m C_m,ij,t >= 0     (theta >= 0, C_m >= 0 scale-only)

with X the potential contenders (net_fin_worth_gdp is rho_{t-1}: its beta is kappa times the
contender's sd, sign free) and C the conductance contenders. w is the contender set's own
`weights` (the w_ij its edge contenders already carry; 1 off the diagonal if None), so the
baseline and the contenders share one source of w. Var(phi) = 1 pooled over the
sample's sector-quarters fixes the scale, c >= 0 fixes the sign, and sum alpha = 0 the level.
J is divided by its root mean square over the sample before fitting (`flux_scale`); theta is
reported back in J units per unit of phi gap.

Estimator: the flux is linear in the rank-1 outer product theta beta^T, and the sparse penalty
is a weighted group lasso on its rows and columns, which does not depend on the gauge:

    1/(2R) ||y - yhat||^2 + l1_phi (u'theta) sum_k s_k |beta_k|
                          + l1_c s_hat sd(phi) sum_{m>=1} v_m theta_m

(R observations). alpha carries no penalty; theta_0 has no term of its own but counts in the
conductance level u'theta that scales the potential penalty. The fixed weights make l1 read as a
correlation-scale threshold on the part of each contender that the unpenalised terms cannot
carry: s_k is the rms inflow of contender k at c = w beyond what alpha absorbs, u_m the rms
level of conductance m, v_m the rms of conductance m beyond the baseline w, and s_hat the rms
inflow at c = w of a unit-variance potential iid across nodes, sqrt(mean_i [sum_j w_ij^2 +
(sum_j w_ij)^2]) (sqrt(56) on K_8 with w = 1); s_k and s_hat are divided by u_0, the rms of w,
so a change of conductance units leaves the penalty unchanged. It is minimised by
block coordinate descent: given theta, the potential block is a lasso (unpenalised alpha
solved exactly, beta by coordinate descent finished by active-set steps) with sd(phi)
majorised by a quadratic (MM); phi is then rescaled to Var = 1 and theta by the inverse (the
objective is unchanged); given phi, theta >= 0 solves a non-negative lasso. No step raises the
objective. Two starts (theta = baseline only; theta all equal); the lower objective wins.

Graded evidence per contender: inclusion frequency over `n_bags` moving-block bootstrap
resamples of quarters (all eight sectors of a quarter move together); the full-sample
coefficient; its `effect`, the norm of the flux it carries over the norm of the fitted flux;
and unpenalised refits on each era of `ERAS` (intersected with the sample) with t-like
statistics, the era coefficient over the sd of its coefficient across `n_bags` block bootstrap
resamples of that era. Era `effect`s, which `identify_roles` compares, come from era fits with
the same penalties as the bags.

Temperature (`fit_temperature`): the rung-1 residuals e_i,t have E[e_i,t^2] =
sum_j c_ij,t (T_i,t + T_j,t) under the conservative edge noise sqrt(2 c Tbar) of the simulator;
T_i,t = T_0 + sum_k gamma_k Z_k,i,t >= 0 over the temperature contenders, fitted as a
non-negative lasso on the squared residuals (scaled to rms 1; each contender weighed by the
rms of its column beyond the T_0 column), on the quarters where the contenders exist.

Rung 2 (`fit_rung2`): adds to rung 1 an antisymmetric circulation W (constant edge flux,
W_ij = -W_ji) and/or strain memory from an edge strain E_ij = x_j - x_i of a node contender x
(credit_growth_3y): mem_tau dM/dt + M = E, flux mem_gain * M, integrated exactly over each
quarter as the simulator does. Node balances see W only through its node inflows
r_i = sum_j W_ij (sum r = 0); its 21 divergence-free cycle modes on K_8 leave no trace in J,
so the minimum-norm W_ij = (r_i - r_j)/n is reported. r is told apart from alpha only through
the time variation of the conductance. Rungs 2-4 are unpenalised refits on a given support
(normally the one rung 1 identified). Each rung-2 variant is compared with rung 1 on the same
sample by blocked K-fold cross-validation over contiguous runs of quarters (the verdict). The
strain contender also gets bagged evidence like rung 1's: in each moving-block bootstrap bag,
rung 1 and the memory variant are fitted on the bag and compared on the quarters left out.

Rung 3 (`fit_rung3`): homogeneous inertia tau dq/dt + q = Q^Darcy with Q held over the quarter
gives, exactly, J_t = (1 - b) D_t + (b - a) D_{t-1} + a J_{t-1} for the Darcy inflow D (a =
exp(-1/tau), b = tau (1 - a); started in equilibrium), the same law as `fluidnet`. The
encompassing model J = H_tau(D) + u, u_t = rho u_{t-1} + e is fitted by conditional least
squares (profile over tau and rho; alpha, beta, theta refitted unpenalised at each). Two
likelihood-ratio tests against it: the common-factor (COMFAC) restriction tau = 0, where all
dynamics sit in AR(1) errors (rejecting it means inertia is needed beyond residual
autocorrelation; boundary at tau = 0, so p = chi2_1 tail / 2), and the inertia reading rho = 0,
where all dynamics is inertia (rejecting it means residual autocorrelation is left, e.g. the
inertia reading of an AR(1)-error world fails).

Rung 4 (`fit_rung4`): Forchheimer drag (q + beta |q| q = d) against bounded Carreau thinning
(q mu(|q|) = d, mu from 1 down to 1/r, index 0) on the edge drives d = c (phi_j - phi_i), with
1/Baa spread (inv_spread, required) always in the conductance. Fitted by non-linear least
squares on the exact quarterly balances (no weak form needed). Each law is tested against linear Darcy by a
likelihood ratio (boundary chi2 mixture; Carreau Bonferroni over its grid of flux scales).

`identify_roles` applies one variable, one role (§11) to the evidence of any set of fits, with
separate thresholds for bagged inclusion and for the share of bags a winning slot must win.

Modules: `fit_core` (design, penalty scales, solver, bootstrap), `fit_rungs` (rungs 1-4 and
temperature), `fit_roles` (identify_roles); the public names are re-exported here.
"""

from econostockes.discovery.fit_roles import identify_roles
from econostockes.discovery.fit_rungs import (
    MEM_TAUS,
    ContenderEvidence,
    Rung2Fit,
    Rung3Fit,
    Rung4Fit,
    RungFit,
    VariantFit,
    darcy_inertia_filter,
    fit_rung1,
    fit_rung2,
    fit_rung3,
    fit_rung4,
    fit_temperature,
)

__all__ = ["ContenderEvidence", "MEM_TAUS", "Rung2Fit", "Rung3Fit", "Rung4Fit", "RungFit",
           "VariantFit", "darcy_inertia_filter", "fit_rung1", "fit_rung2", "fit_rung3",
           "fit_rung4", "fit_temperature", "identify_roles"]

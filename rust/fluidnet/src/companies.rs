//! Synthetic company panels for the Stage 19 calibration (design spec
//! `docs/superpowers/specs/2026-12-18-company-fluid-test-design.md`, sections 5.1-5.3 and 6.1).
//!
//! Company `i` in year `t` (rows of the panel are companies, columns years):
//!
//! ```text
//! I_t = a_t + rho I_{t-1} + gamma S_{t-1} + g(k_t P_{t-1}; beta) - payout P_{t-1} + e_t
//! k_t = c + c0 exp(-theta sigma_{t-1})
//! P_t = p_ar P_{t-1} + p_scale sqrt(1 - p_ar^2) u_P
//! S_t = s_ar S_{t-1} + s_scale sqrt(1 - s_ar^2) u_S,   u_S = sp_corr u_P + sqrt(1 - sp_corr^2) z
//! e_t = e_ar e_{t-1} + e_scale sqrt(1 - e_ar^2) u
//! R_t = P_t + R_LEVEL
//! ```
//!
//! - `a_t ~ N(0, year_sd)`, one draw per year shared by every company (the pool, spec 5.1).
//! - `g(y; beta)` is the `x` solving `x + beta |x| x = y` (the Forchheimer inverse, identity at
//!   `beta = 0`), as in `econostockes.companies.models.forchheimer_inverse`.
//! - Darcy and drag use `c` (`c0 = 0`); viscosity uses `c0` and `theta` (`c = 0`), and with
//!   `theta = 0` it is Darcy with `c0` in place of `c`. Both nonzero is refused.
//! - `payout` is the pecking-order world of spec 6.1: flows fall with `P_{t-1}` outside `g`, at
//!   the same lag as every model term.
//! - Every `u` is an independent unit-variance shock: Student-t with `t_df` degrees of freedom
//!   scaled by `sqrt((t_df - 2) / t_df)`, or standard normal when `t_df` is infinite. The scales
//!   are therefore the stationary standard deviations of `P`, `S` and `e`; `p_ar`, `s_ar` and
//!   `e_ar` their lag-1 autocorrelations.
//! - `sp_corr` (ruling R13) is the correlation of the same-year innovations of `S` and `P`: the
//!   operating cash flow and operating income overlap of spec 5.4. `u_S` mixes `u_P` with an
//!   independent shock `z` (a 2x2 Cholesky factor), so it keeps unit variance; with Student-t
//!   shocks its marginal is a mix of two t draws, not itself a t. At `sp_corr = 0` `u_S = z`
//!   exactly: the draws are unchanged and the panel is bit-identical to leaving `sp_corr` out. The stationary starts of `P` and `S` are drawn independently; the burn-in brings in
//!   the stationary cross-correlation `sp_corr sqrt((1 - p_ar^2)(1 - s_ar^2)) / (1 - p_ar s_ar)`.
//! - `sigma_{t-1}` is what the panel calls `sigma_prev` (`panel._sigma` lagged): the sample
//!   standard deviation (ddof 1) of the *observed* `R` of year `t-1` and the years before it
//!   reached through consecutive observed years only (at most `t-1, t-2, t-3`), when that gives
//!   at least two values; a masked year ends the walk, as a missing row breaks the panel's lag
//!   chain (fix round 1). Otherwise (the first years, or after a gap) the fluid term uses the same
//!   statistic over the latent, always-simulated `R`. Rows the models fit always have an observed
//!   `sigma_prev`, so on them the planted term is exactly the term the fit sees.
//!
//! Every company is simulated in every year, latently, after `BURN_IN` years without a year level
//! that start from stationary draws of `P`, `S` and `e` and `I = 0`. The mask only hides years:
//! without viscosity a company's path does not depend on it. Company `i` draws from the stream
//! `(seed, i + 1)` and the year levels from `(seed, 0)`, so a company's path depends on the seed,
//! its index, the year levels and its own mask row only.

use ndarray::{Array2, ArrayView2, Axis};
use rayon::prelude::*;

use crate::rng::Rng;

/// Latent years simulated before the first column.
pub const BURN_IN: usize = 50;
/// Yearly level of the return on capital: `R = P + R_LEVEL` (roughly the median operating return
/// on lagged assets of the sample; it moves no result, as `sigma` of `R` is `sigma` of `P`).
pub const R_LEVEL: f64 = 0.08;
/// The exponent of the viscosity factor is clipped to +-700 (as in `companies.models`).
const EXP_CAP: f64 = 700.0;
/// The largest allowed `|sp_corr|` (ruling R13).
pub const MAX_SP_CORR: f64 = 0.99;

/// The generator's parameters (keys of the Python `params` dict).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PanelParams {
    pub rho: f64,
    pub gamma: f64,
    pub c: f64,
    pub beta: f64,
    pub c0: f64,
    pub theta: f64,
    pub p_ar: f64,
    pub s_ar: f64,
    pub e_ar: f64,
    pub t_df: f64,
    pub e_scale: f64,
    pub p_scale: f64,
    pub s_scale: f64,
    pub year_sd: f64,
    pub payout: f64,
    pub sp_corr: f64,
}

/// Keys that may be left out, 0 by default: the world terms (the base world) and the
/// S-P innovation correlation.
pub const OPTIONAL_KEYS: [&str; 6] = ["c", "beta", "c0", "theta", "payout", "sp_corr"];
/// Keys that must be given.
pub const REQUIRED_KEYS: [&str; 10] = [
    "rho", "gamma", "p_ar", "s_ar", "e_ar", "t_df", "e_scale", "p_scale", "s_scale", "year_sd",
];

impl PanelParams {
    /// From `(key, value)` pairs: unknown keys and missing required keys are refused.
    pub fn from_pairs<'a, I>(pairs: I) -> Result<Self, String>
    where
        I: IntoIterator<Item = (&'a str, f64)>,
    {
        let mut p = PanelParams {
            rho: f64::NAN,
            gamma: f64::NAN,
            c: 0.0,
            beta: 0.0,
            c0: 0.0,
            theta: 0.0,
            p_ar: f64::NAN,
            s_ar: f64::NAN,
            e_ar: f64::NAN,
            t_df: f64::NAN,
            e_scale: f64::NAN,
            p_scale: f64::NAN,
            s_scale: f64::NAN,
            year_sd: f64::NAN,
            payout: 0.0,
            sp_corr: 0.0,
        };
        let mut seen: Vec<&str> = Vec::new();
        for (key, value) in pairs {
            let slot = match key {
                "rho" => &mut p.rho,
                "gamma" => &mut p.gamma,
                "c" => &mut p.c,
                "beta" => &mut p.beta,
                "c0" => &mut p.c0,
                "theta" => &mut p.theta,
                "p_ar" => &mut p.p_ar,
                "s_ar" => &mut p.s_ar,
                "e_ar" => &mut p.e_ar,
                "t_df" => &mut p.t_df,
                "e_scale" => &mut p.e_scale,
                "p_scale" => &mut p.p_scale,
                "s_scale" => &mut p.s_scale,
                "year_sd" => &mut p.year_sd,
                "payout" => &mut p.payout,
                "sp_corr" => &mut p.sp_corr,
                _ => {
                    return Err(format!(
                        "unknown parameter {key:?}; expected {REQUIRED_KEYS:?}, optionally {OPTIONAL_KEYS:?}"
                    ));
                }
            };
            *slot = value;
            seen.push(key);
        }
        let missing: Vec<&str> = REQUIRED_KEYS
            .iter()
            .copied()
            .filter(|k| !seen.contains(k))
            .collect();
        if !missing.is_empty() {
            return Err(format!("missing parameters {missing:?}"));
        }
        p.validate()?;
        Ok(p)
    }

    pub fn validate(&self) -> Result<(), String> {
        let finite = [
            ("rho", self.rho),
            ("gamma", self.gamma),
            ("c", self.c),
            ("beta", self.beta),
            ("c0", self.c0),
            ("theta", self.theta),
            ("p_ar", self.p_ar),
            ("s_ar", self.s_ar),
            ("e_ar", self.e_ar),
            ("e_scale", self.e_scale),
            ("p_scale", self.p_scale),
            ("s_scale", self.s_scale),
            ("year_sd", self.year_sd),
            ("payout", self.payout),
            ("sp_corr", self.sp_corr),
        ];
        for (name, v) in finite {
            if !v.is_finite() {
                return Err(format!("{name} must be finite, got {v}"));
            }
        }
        for (name, v) in [
            ("rho", self.rho),
            ("p_ar", self.p_ar),
            ("s_ar", self.s_ar),
            ("e_ar", self.e_ar),
        ] {
            if v.abs() >= 1.0 {
                return Err(format!("{name} must lie in (-1, 1) (stationary), got {v}"));
            }
        }
        for (name, v) in [
            ("beta", self.beta),
            ("e_scale", self.e_scale),
            ("p_scale", self.p_scale),
            ("s_scale", self.s_scale),
            ("year_sd", self.year_sd),
            ("payout", self.payout),
        ] {
            if v < 0.0 {
                return Err(format!("{name} must be >= 0, got {v}"));
            }
        }
        if self.sp_corr.abs() > MAX_SP_CORR {
            return Err(format!(
                "sp_corr must lie in [-{MAX_SP_CORR}, {MAX_SP_CORR}], got {}",
                self.sp_corr
            ));
        }
        if self.t_df.is_nan() || self.t_df < 3.0 {
            return Err(format!(
                "t_df must be >= 3 (inf for normal shocks), got {}",
                self.t_df
            ));
        }
        if self.c != 0.0 && self.c0 != 0.0 {
            return Err(
                "give c (Darcy, drag) or c0 (viscosity), not both: the fluid coefficient is \
                 c + c0 exp(-theta sigma)"
                    .into(),
            );
        }
        Ok(())
    }
}

/// The generated panel, `(companies, years)`, NaN where the mask is false.
pub struct Panel {
    pub inflow: Array2<f64>,
    pub own_cash: Array2<f64>,
    pub pull: Array2<f64>,
    pub ret: Array2<f64>,
    /// `sigma_t` (`observed_sigma`): sd (ddof 1) of `R` over `t` and the consecutive observed
    /// years before it (at most `t-2`), NaN with fewer than two or where year `t` is masked; the
    /// column before a row is that row's `sigma_prev`.
    pub sigma: Array2<f64>,
}

/// `x` solving `x + beta |x| x = y`, written without cancellation at small `beta |y|`.
pub fn forchheimer_inverse(y: f64, beta: f64) -> f64 {
    let a = y.abs();
    y.signum() * (2.0 * a / (1.0 + (1.0 + 4.0 * beta * a).sqrt()))
}

/// A Gamma(shape, 1) draw, shape >= 1 (Marsaglia and Tsang 2000).
fn gamma(rng: &mut Rng, shape: f64) -> f64 {
    debug_assert!(shape >= 1.0);
    let d = shape - 1.0 / 3.0;
    let c = 1.0 / (9.0 * d).sqrt();
    loop {
        let x = rng.normal();
        let v = (1.0 + c * x).powi(3);
        if v <= 0.0 {
            continue;
        }
        let u = rng.uniform_open0();
        if u.ln() < 0.5 * x * x + d - d * v + d * v.ln() {
            return d * v;
        }
    }
}

/// A unit-variance shock: Student-t with `df` degrees of freedom scaled by `sqrt((df - 2) / df)`,
/// or a standard normal for infinite `df`.
pub fn unit_shock(rng: &mut Rng, df: f64) -> f64 {
    if df.is_infinite() {
        return rng.normal();
    }
    let z = rng.normal();
    let chi2 = 2.0 * gamma(rng, 0.5 * df);
    z / (chi2 / df).sqrt() * ((df - 2.0) / df).sqrt()
}

/// Sample standard deviation (ddof 1) of the finite values, when there are at least two.
fn sd_ddof1(values: &[f64]) -> Option<f64> {
    let finite: Vec<f64> = values.iter().copied().filter(|v| v.is_finite()).collect();
    if finite.len() < 2 {
        return None;
    }
    let n = finite.len() as f64;
    let mean = finite.iter().sum::<f64>() / n;
    let ss = finite.iter().map(|v| (v - mean).powi(2)).sum::<f64>();
    Some((ss / (n - 1.0)).sqrt())
}

struct Company {
    inflow: Vec<f64>,
    own_cash: Vec<f64>,
    pull: Vec<f64>,
    ret: Vec<f64>,
    sigma: Vec<f64>,
}

fn simulate_company(
    index: usize,
    mask: &[bool],
    levels: &[f64],
    p: &PanelParams,
    seed: u64,
) -> Company {
    let years = mask.len();
    let mut rng = Rng::for_member(seed, index as u64 + 1);
    let df = p.t_df;
    let (p_inn, s_inn, e_inn) = (
        p.p_scale * (1.0 - p.p_ar * p.p_ar).sqrt(),
        p.s_scale * (1.0 - p.s_ar * p.s_ar).sqrt(),
        p.e_scale * (1.0 - p.e_ar * p.e_ar).sqrt(),
    );
    let mut pull = p.p_scale * unit_shock(&mut rng, df);
    let mut own = p.s_scale * unit_shock(&mut rng, df);
    let mut e = p.e_scale * unit_shock(&mut rng, df);
    let mut inflow = 0.0;
    let mut latent_r: Vec<f64> = vec![pull + R_LEVEL];
    let nan = vec![f64::NAN; years];
    let mut out = Company {
        inflow: nan.clone(),
        own_cash: nan.clone(),
        pull: nan.clone(),
        ret: nan.clone(),
        sigma: nan,
    };
    for step in 0..BURN_IN + years {
        let year = step.checked_sub(BURN_IN);
        // sigma_{t-1}: the observed sigma of year t-1 (the row's sigma_prev), else the same
        // statistic over the latent R of t-1, t-2, t-3
        let observed = year
            .and_then(|t| t.checked_sub(1))
            .map(|prev| out.sigma[prev])
            .filter(|v| v.is_finite());
        let latent = &latent_r[latent_r.len().saturating_sub(3)..];
        let sigma_prev = observed.or_else(|| sd_ddof1(latent)).unwrap_or(0.0);
        let k = p.c + p.c0 * (-p.theta * sigma_prev).clamp(-EXP_CAP, EXP_CAP).exp();
        let fluid = forchheimer_inverse(k * pull, p.beta) - p.payout * pull;
        let level = year.map_or(0.0, |t| levels[t]);

        e = p.e_ar * e + e_inn * unit_shock(&mut rng, df);
        inflow = level + p.rho * inflow + p.gamma * own + fluid + e;
        let u_pull = unit_shock(&mut rng, df);
        let z = unit_shock(&mut rng, df);
        let u_own = if p.sp_corr == 0.0 {
            z
        } else {
            p.sp_corr * u_pull + (1.0 - p.sp_corr * p.sp_corr).sqrt() * z
        };
        pull = p.p_ar * pull + p_inn * u_pull;
        own = p.s_ar * own + s_inn * u_own;
        latent_r.push(pull + R_LEVEL);

        if let Some(t) = year.filter(|&t| mask[t]) {
            out.inflow[t] = inflow;
            out.own_cash[t] = own;
            out.pull[t] = pull;
            out.ret[t] = pull + R_LEVEL;
            out.sigma[t] = observed_sigma(&out.ret, mask, t).unwrap_or(f64::NAN);
        }
    }
    out
}

/// `sigma_t` as `panel._sigma` forms it: sd (ddof 1) of `R` over year `t` and the years before
/// it reached through consecutive observed years only (at most `t, t-1, t-2`), when that gives
/// at least two values. A masked year ends the walk: after a gap at `t-1`, `sigma_t` is `None`.
fn observed_sigma(ret: &[f64], mask: &[bool], t: usize) -> Option<f64> {
    let window: Vec<f64> = (t.saturating_sub(2)..=t)
        .rev()
        .take_while(|&s| mask[s])
        .map(|s| ret[s])
        .collect();
    sd_ddof1(&window)
}

/// Simulates a panel of the mask's shape (companies in parallel; see the module comment).
pub fn company_panel(
    mask: ArrayView2<bool>,
    params: &PanelParams,
    seed: u64,
) -> Result<Panel, String> {
    params.validate()?;
    let (companies, years) = mask.dim();
    let mut year_rng = Rng::for_member(seed, 0);
    let levels: Vec<f64> = (0..years)
        .map(|_| params.year_sd * year_rng.normal())
        .collect();
    let rows: Vec<Vec<bool>> = mask.axis_iter(Axis(0)).map(|r| r.to_vec()).collect();
    let simulated: Vec<Company> = rows
        .par_iter()
        .enumerate()
        .map(|(i, row)| simulate_company(i, row, &levels, params, seed))
        .collect();
    let mut panel = Panel {
        inflow: Array2::zeros((companies, years)),
        own_cash: Array2::zeros((companies, years)),
        pull: Array2::zeros((companies, years)),
        ret: Array2::zeros((companies, years)),
        sigma: Array2::zeros((companies, years)),
    };
    for (i, company) in simulated.into_iter().enumerate() {
        for (target, source) in [
            (&mut panel.inflow, company.inflow),
            (&mut panel.own_cash, company.own_cash),
            (&mut panel.pull, company.pull),
            (&mut panel.ret, company.ret),
            (&mut panel.sigma, company.sigma),
        ] {
            target
                .index_axis_mut(Axis(0), i)
                .assign(&ndarray::ArrayView1::from(&source));
        }
    }
    Ok(panel)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn forchheimer_inverse_solves_the_law() {
        for &(y, beta) in &[
            (0.3, 2.0),
            (-0.7, 0.5),
            (0.0, 3.0),
            (1e-9, 1e-6),
            (0.2, 0.0),
        ] {
            let x = forchheimer_inverse(y, beta);
            assert!(
                (x + beta * x.abs() * x - y).abs() < 1e-14,
                "y {y} beta {beta}"
            );
        }
    }

    #[test]
    fn unit_shocks_have_unit_variance() {
        let mut rng = Rng::for_member(4, 0);
        for df in [3.5, 6.0, f64::INFINITY] {
            let n = 400_000;
            let draws: Vec<f64> = (0..n).map(|_| unit_shock(&mut rng, df)).collect();
            let mean = draws.iter().sum::<f64>() / n as f64;
            let var = draws.iter().map(|z| (z - mean).powi(2)).sum::<f64>() / n as f64;
            assert!(mean.abs() < 0.01, "df {df} mean {mean}");
            assert!((var - 1.0).abs() < 0.05, "df {df} variance {var}");
        }
    }

    #[test]
    fn gamma_draws_have_the_right_mean_and_variance() {
        let mut rng = Rng::for_member(9, 0);
        let (shape, n) = (2.5, 200_000);
        let draws: Vec<f64> = (0..n).map(|_| gamma(&mut rng, shape)).collect();
        let mean = draws.iter().sum::<f64>() / n as f64;
        let var = draws.iter().map(|z| (z - mean).powi(2)).sum::<f64>() / n as f64;
        assert!((mean - shape).abs() < 0.02, "mean {mean}");
        assert!((var - shape).abs() < 0.05, "variance {var}");
    }

    #[test]
    fn observed_sigma_walks_back_through_consecutive_years_only() {
        let mask = [true, true, false, true, true, true];
        let ret = [0.1, 0.3, f64::NAN, 0.2, 0.5, 0.9];
        let want = [
            None,
            sd_ddof1(&[0.1, 0.3]),
            None,
            None,
            sd_ddof1(&[0.2, 0.5]),
            sd_ddof1(&[0.2, 0.5, 0.9]),
        ];
        for (t, w) in want.iter().enumerate() {
            if mask[t] {
                assert_eq!(observed_sigma(&ret, &mask, t), *w, "t {t}");
            }
        }
    }

    #[test]
    fn sd_needs_two_finite_values() {
        assert_eq!(sd_ddof1(&[1.0, f64::NAN]), None);
        assert!((sd_ddof1(&[1.0, 3.0]).unwrap() - 2f64.sqrt()).abs() < 1e-15);
    }
}

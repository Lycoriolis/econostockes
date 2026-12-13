//! The batched network fluid integrator (design spec section 5, plan Phase 1).
//!
//! Units: time is counted in quarters. Densities `rho` are stocks over GDP, flows are quarterly
//! amounts over GDP (like Z.1 `FU / Y`). Row `t` of every time-indexed input holds the values the
//! law uses while simulating quarter `t`; lagging them (`t - 1`) is the caller's job.
//!
//! The Darcy target of quarter `t` is fixed from start-of-quarter values (spec section 5):
//! potential `phi_i = alpha_i + kappa * rho_{i,t-1} + beta . X_i` and conductance `c_ij` (row `t`),
//! held for the whole quarter. Edge `(i, j)` drives `d_ij = c_ij (phi_j - phi_i)` into `i`; the
//! drag law turns it into a flux (linear: `d`; Forchheimer: `q + beta_F |q| q = d`; Carreau:
//! `q mu(|q|) = d`, which keeps the effective conductance between `c` and `ratio * c`).
//!
//! Sub-steps (`h = 1 / substeps`) only resolve inertia, memory and noise within the quarter. On a
//! sub-step:
//!
//! - the memory follows `mem_tau dM/dt + M = E_t` exactly (`E_t` the edge strain of row `t`), and
//!   `Mbar`, its exact average over the sub-step, enters the flux: `mem_tau = 0` gives
//!   `Mbar = E_t` from the first sub-step of quarter `t`;
//! - the equilibrium flux adds the Onsager circulation `W_ij` and the memory term:
//!   `Q_eq = drag(d) + W + mem_gain * Mbar`;
//! - the edge flux `q` follows `tau dq/dt + q = Q_eq` exactly over the sub-step (`Q_eq` held), and
//!   the amount moved is its integral; `tau = 0` gives `q = Q_eq`, so the amount is then the exact
//!   integral of `drag(d) + W + mem_gain * M` and does not depend on `substeps`;
//! - edge noise `sqrt(2 c_ij Tbar_ij h) xi_ij`, `Tbar_ij = (T_i + T_j) / 2`, is added to the amount
//!   moved, with one draw per unordered edge so `xi_ji = -xi_ij`; it uses the base conductance
//!   `c_ij`, not the drag-adjusted one.
//!
//! Every edge term is antisymmetric by construction (only `i < j` is integrated), so the node
//! inflows sum to zero up to rounding. At the end of the quarter `J_t` is the total amount that
//! flowed in, and the stock is set by the exact discrete identity
//! `rho_t = rho_{t-1} - J_t + S_t - g_t rho_{t-1}` (dilution once per quarter, on `rho_{t-1}`).
//! Without inertia or noise the result does not depend on `substeps` (up to rounding); without
//! memory either it is the strictly lagged discrete model of the spec.
//!
//! The edge flux `q` starts at the first sub-step's `Q_eq` and the memory at the first quarter's
//! strain, so a rollout starts without a transient.

use ndarray::{Array2, Array3, Array4, ArrayView2, ArrayView3, ArrayView4, Axis};
use rayon::prelude::*;

use crate::rng::Rng;

/// The constitutive law that turns the Darcy drive `d = c (phi_j - phi_i)` into an edge flux.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Drag {
    Linear,
    Forchheimer,
    Carreau,
}

impl Drag {
    pub fn parse(name: &str) -> Result<Self, String> {
        match name {
            "linear" => Ok(Drag::Linear),
            "forchheimer" => Ok(Drag::Forchheimer),
            "carreau" => Ok(Drag::Carreau),
            other => Err(format!(
                "drag must be 'linear', 'forchheimer' or 'carreau', not {other:?}"
            )),
        }
    }
}

/// Settings shared by the whole batch.
#[derive(Clone, Copy, Debug)]
pub struct SimConfig {
    pub substeps: usize,
    pub drag: Drag,
    pub seed: u64,
    pub record_edges: bool,
}

/// Exogenous inputs; batch axis first (a shared input is a stride-0 broadcast view).
pub struct Inputs<'a> {
    /// `(B, N)` density at the end of the quarter before the first simulated one.
    pub rho0: ArrayView2<'a, f64>,
    /// `(B, T, N)` source `S`, a quarterly amount over GDP.
    pub source: ArrayView3<'a, f64>,
    /// `(B, T)` GDP dilution `g_t = (Y_t - Y_{t-1}) / Y_t`.
    pub dilution: ArrayView2<'a, f64>,
    /// `(B, T, N, N)` conductance `c_ij >= 0`, symmetric; the diagonal is ignored.
    pub conductance: ArrayView4<'a, f64>,
    /// `(B, T, N, K)` exogenous potential contenders `X`, with `Params::beta`.
    pub x_phi: Option<ArrayView4<'a, f64>>,
    /// `(B, T, N, N)` edge strain driving the memory, antisymmetric.
    pub strain: Option<ArrayView4<'a, f64>>,
    /// `(B, T, N)` node temperature `T_i >= 0`; `None` turns the noise off.
    pub temperature: Option<ArrayView3<'a, f64>>,
}

/// The scalar parameters of one batch member.
#[derive(Clone, Copy, Debug)]
pub struct Scalars {
    pub kappa: f64,
    pub tau: f64,
    pub mem_gain: f64,
    pub mem_tau: f64,
    pub drag_beta: f64,
    pub carreau_ratio: f64,
    pub carreau_scale: f64,
    pub carreau_index: f64,
}

impl Default for Scalars {
    fn default() -> Self {
        Scalars {
            kappa: 0.0,
            tau: 0.0,
            mem_gain: 0.0,
            mem_tau: 0.0,
            drag_beta: 0.0,
            carreau_ratio: 1.0,
            carreau_scale: 1.0,
            carreau_index: 1.0,
        }
    }
}

/// Parameters; batch axis first.
pub struct Params<'a> {
    /// `(B, N)` node baseline potentials `alpha_i` (only differences matter).
    pub alpha: ArrayView2<'a, f64>,
    /// `(B, K)` weights of the contenders in `Inputs::x_phi`.
    pub beta: Option<ArrayView2<'a, f64>>,
    /// `(B, N, N)` Onsager circulation `W_ij = -W_ji`, a flux per quarter.
    pub curl: Option<ArrayView3<'a, f64>>,
    /// One entry per batch member.
    pub scalars: Vec<Scalars>,
}

/// Rollouts: end-of-quarter stocks and quarterly inflows, `(B, T, N)`, and on request the
/// quarterly edge amounts `(B, T, N, N)`, entry `[b, t, i, j]` flowing into `i` from `j`.
pub struct Output {
    pub stocks: Array3<f64>,
    pub inflows: Array3<f64>,
    pub edge_flows: Option<Array4<f64>>,
}

/// Simulates every batch member (in parallel; each member's result depends only on its own
/// inputs, parameters, `seed` and its index).
pub fn simulate_batch(inputs: &Inputs, params: &Params, cfg: &SimConfig) -> Result<Output, String> {
    let dims = validate(inputs, params, cfg)?;
    let members: Vec<MemberOutput> = (0..dims.batch)
        .into_par_iter()
        .map(|b| simulate_member(b, inputs, params, cfg, &dims))
        .collect();

    let Dims {
        batch,
        quarters,
        nodes,
    } = dims;
    let mut stocks = Array3::zeros((batch, quarters, nodes));
    let mut inflows = Array3::zeros((batch, quarters, nodes));
    let mut edge_flows = cfg
        .record_edges
        .then(|| Array4::zeros((batch, quarters, nodes, nodes)));
    for (b, member) in members.into_iter().enumerate() {
        stocks.index_axis_mut(Axis(0), b).assign(&member.stocks);
        inflows.index_axis_mut(Axis(0), b).assign(&member.inflows);
        if let (Some(all), Some(own)) = (edge_flows.as_mut(), member.edge_flows) {
            all.index_axis_mut(Axis(0), b).assign(&own);
        }
    }
    Ok(Output {
        stocks,
        inflows,
        edge_flows,
    })
}

/// The edge flux for a Darcy drive `d = c dphi` under the drag law.
pub fn drag_flux(drag: Drag, d: f64, s: &Scalars) -> f64 {
    match drag {
        Drag::Linear => d,
        // q + beta |q| q = d, the root with the sign of d, in a form stable for small beta.
        Drag::Forchheimer => 2.0 * d / (1.0 + (1.0 + 4.0 * s.drag_beta * d.abs()).sqrt()),
        Drag::Carreau => d.signum() * carreau_speed(d.abs(), s),
    }
}

/// Relative viscosity `mu(x) = 1/r + (1 - 1/r) (1 + (x / x_c)^2)^((n - 1) / 2)`, from 1 at rest
/// down to `1/r` at high flux (shear thinning for `n < 1`).
fn carreau_viscosity(speed: f64, s: &Scalars) -> f64 {
    let mu_inf = 1.0 / s.carreau_ratio;
    let x = speed / s.carreau_scale;
    mu_inf + (1.0 - mu_inf) * (1.0 + x * x).powf(0.5 * (s.carreau_index - 1.0))
}

/// Solves `x mu(x) = drive` for `x >= 0`. `x mu(x)` is strictly increasing for `n >= 0` and
/// `mu` lies in `[1/r, 1]`, so the root lies in `[drive, r * drive]`: Newton, kept inside the
/// shrinking bracket by bisection.
fn carreau_speed(drive: f64, s: &Scalars) -> f64 {
    if drive == 0.0 || s.carreau_ratio == 1.0 {
        return drive;
    }
    let (mut lo, mut hi) = (drive, drive * s.carreau_ratio);
    let mut x = drive;
    for _ in 0..200 {
        let residual = x * carreau_viscosity(x, s) - drive;
        if residual == 0.0 {
            return x;
        }
        if residual > 0.0 {
            hi = x;
        } else {
            lo = x;
        }
        // d(x mu)/dx = mu_inf + (1 - mu_inf) (1 + u^2)^((n - 3) / 2) (1 + n u^2), u = x / x_c.
        let mu_inf = 1.0 / s.carreau_ratio;
        let u2 = (x / s.carreau_scale).powi(2);
        let slope = mu_inf
            + (1.0 - mu_inf)
                * (1.0 + u2).powf(0.5 * (s.carreau_index - 3.0))
                * (1.0 + s.carreau_index * u2);
        let newton = x - residual / slope;
        x = if newton > lo && newton < hi {
            newton
        } else {
            0.5 * (lo + hi)
        };
        if hi - lo <= 4.0 * f64::EPSILON * hi || (residual / slope).abs() <= f64::EPSILON * x {
            break;
        }
    }
    x
}

#[derive(Clone, Copy, Debug)]
struct Dims {
    batch: usize,
    quarters: usize,
    nodes: usize,
}

struct MemberOutput {
    stocks: Array2<f64>,
    inflows: Array2<f64>,
    edge_flows: Option<Array3<f64>>,
}

/// Fraction of a gap (`q - Q_eq`, or `M - E`) left after relaxing for `h` with time constant `tc`,
/// and the integral of that relaxation per unit gap: `(exp(-h/tc), tc (1 - exp(-h/tc)))`.
fn relaxation(h: f64, tc: f64) -> (f64, f64) {
    if tc > 0.0 {
        let x = -h / tc;
        (x.exp(), -tc * x.exp_m1())
    } else {
        (0.0, 0.0)
    }
}

fn simulate_member(
    b: usize,
    inputs: &Inputs,
    params: &Params,
    cfg: &SimConfig,
    dims: &Dims,
) -> MemberOutput {
    let Dims {
        quarters, nodes: n, ..
    } = *dims;
    let s = params.scalars[b];
    let edges: Vec<(usize, usize)> = (0..n)
        .flat_map(|i| (i + 1..n).map(move |j| (i, j)))
        .collect();
    let h = 1.0 / cfg.substeps as f64;
    let (q_decay, q_gain) = relaxation(h, s.tau);
    let (m_decay, m_gain) = relaxation(h, s.mem_tau);
    let mut rng = Rng::for_member(cfg.seed, b as u64);

    let conductance = inputs.conductance.index_axis(Axis(0), b);
    let source = inputs.source.index_axis(Axis(0), b);
    let dilution = inputs.dilution.index_axis(Axis(0), b);
    let x_phi = inputs.x_phi.as_ref().map(|x| x.index_axis(Axis(0), b));
    let beta = params.beta.as_ref().map(|x| x.index_axis(Axis(0), b));
    let strain = inputs.strain.as_ref().map(|x| x.index_axis(Axis(0), b));
    let temperature = inputs
        .temperature
        .as_ref()
        .map(|x| x.index_axis(Axis(0), b));
    let alpha = params.alpha.index_axis(Axis(0), b);
    let curl: Vec<f64> = match &params.curl {
        Some(w) => edges.iter().map(|&(i, j)| w[[b, i, j]]).collect(),
        None => vec![0.0; edges.len()],
    };

    let mut stocks = Array2::zeros((quarters, n));
    let mut inflows = Array2::zeros((quarters, n));
    let mut edge_flows = cfg.record_edges.then(|| Array3::zeros((quarters, n, n)));

    let mut rho_prev: Vec<f64> = inputs.rho0.index_axis(Axis(0), b).to_vec();
    let mut q = vec![0.0; edges.len()];
    let mut memory: Vec<f64> = match &strain {
        Some(e) => edges.iter().map(|&(i, j)| e[[0, i, j]]).collect(),
        None => vec![0.0; edges.len()],
    };
    let mut started = false;

    let mut c = vec![0.0; edges.len()];
    let mut target = vec![0.0; edges.len()];
    let mut sigma = vec![0.0; edges.len()];
    let mut moved = vec![0.0; edges.len()];
    let mut phi = vec![0.0; n];
    // Drag flux plus circulation: fixed for the quarter.
    let mut q_fixed = vec![0.0; edges.len()];
    let mut inflow = vec![0.0; n];
    let mut step_inflow = vec![0.0; n];

    for t in 0..quarters {
        for (e, &(i, j)) in edges.iter().enumerate() {
            c[e] = conductance[[t, i, j]];
            if let Some(e_in) = &strain {
                target[e] = e_in[[t, i, j]];
            }
            if let Some(temp) = &temperature {
                sigma[e] = (c[e] * (temp[[t, i]] + temp[[t, j]]) * h).sqrt();
            }
        }
        for i in 0..n {
            phi[i] = alpha[i] + s.kappa * rho_prev[i];
            if let (Some(x), Some(beta)) = (&x_phi, &beta) {
                for k in 0..beta.len() {
                    phi[i] += beta[k] * x[[t, i, k]];
                }
            }
        }
        for (e, &(i, j)) in edges.iter().enumerate() {
            q_fixed[e] = drag_flux(cfg.drag, c[e] * (phi[j] - phi[i]), &s) + curl[e];
        }
        inflow.fill(0.0);
        moved.fill(0.0);

        for _ in 0..cfg.substeps {
            step_inflow.fill(0.0);
            for (e, &(i, j)) in edges.iter().enumerate() {
                let memory_mean = target[e] + (memory[e] - target[e]) * m_gain / h;
                let q_eq = q_fixed[e] + s.mem_gain * memory_mean;
                if !started {
                    q[e] = q_eq;
                }
                let gap = q[e] - q_eq;
                let mut amount = q_eq * h + gap * q_gain;
                q[e] = q_eq + gap * q_decay;
                if temperature.is_some() {
                    amount += sigma[e] * rng.normal();
                }
                memory[e] = target[e] + (memory[e] - target[e]) * m_decay;
                moved[e] += amount;
                step_inflow[i] += amount;
                step_inflow[j] -= amount;
            }
            started = true;
            for i in 0..n {
                inflow[i] += step_inflow[i];
            }
        }

        let g = dilution[t];
        for i in 0..n {
            let rho_t = rho_prev[i] - inflow[i] + source[[t, i]] - g * rho_prev[i];
            stocks[[t, i]] = rho_t;
            inflows[[t, i]] = inflow[i];
            rho_prev[i] = rho_t;
        }
        if let Some(out) = edge_flows.as_mut() {
            for (e, &(i, j)) in edges.iter().enumerate() {
                out[[t, i, j]] = moved[e];
                out[[t, j, i]] = -moved[e];
            }
        }
    }
    MemberOutput {
        stocks,
        inflows,
        edge_flows,
    }
}

fn check_shape(name: &str, got: &[usize], want: &[usize]) -> Result<(), String> {
    if got == want {
        Ok(())
    } else {
        Err(format!("{name} has shape {got:?}, expected {want:?}"))
    }
}

fn check_all(
    name: &str,
    values: impl IntoIterator<Item = f64>,
    ok: impl Fn(f64) -> bool,
    rule: &str,
) -> Result<(), String> {
    match values.into_iter().find(|&v| !ok(v)) {
        None => Ok(()),
        Some(v) => Err(format!("{name} must be {rule}; found {v}")),
    }
}

/// `x_ij` against `sign * x_ji` over every off-diagonal pair, to a relative 1e-12.
fn check_pairs(name: &str, x: ArrayView4<f64>, sign: f64, rule: &str) -> Result<(), String> {
    let (batch, quarters, n, _) = x.dim();
    for b in 0..batch {
        for t in 0..quarters {
            for i in 0..n {
                for j in i + 1..n {
                    let (a, mirror) = (x[[b, t, i, j]], x[[b, t, j, i]]);
                    if (a - sign * mirror).abs() > 1e-12 * (a.abs() + mirror.abs()) {
                        return Err(format!(
                            "{name} must be {rule}; entry ({i}, {j}) is {a}, ({j}, {i}) is {mirror}"
                        ));
                    }
                }
            }
        }
    }
    Ok(())
}

/// The off-diagonal entries of a `(B, T, N, N)` edge array (the diagonal is never used).
fn off_diagonal<'a>(x: ArrayView4<'a, f64>) -> impl Iterator<Item = f64> + 'a {
    x.into_indexed_iter()
        .filter(|((_, _, i, j), _)| i != j)
        .map(|(_, &v)| v)
}

fn validate(inputs: &Inputs, params: &Params, cfg: &SimConfig) -> Result<Dims, String> {
    let (batch, n) = inputs.rho0.dim();
    let quarters = inputs.source.shape()[1];
    if n < 2 {
        return Err(format!("need at least 2 nodes, got {n}"));
    }
    if cfg.substeps < 1 {
        return Err("substeps must be at least 1".into());
    }
    check_shape("source", inputs.source.shape(), &[batch, quarters, n])?;
    check_shape("dilution", inputs.dilution.shape(), &[batch, quarters])?;
    check_shape(
        "conductance",
        inputs.conductance.shape(),
        &[batch, quarters, n, n],
    )?;
    check_shape("alpha", params.alpha.shape(), &[batch, n])?;
    match (&inputs.x_phi, &params.beta) {
        (None, None) => {}
        (Some(x), Some(beta)) => {
            let k = beta.shape()[1];
            check_shape("beta", beta.shape(), &[batch, k])?;
            check_shape("x_phi", x.shape(), &[batch, quarters, n, k])?;
            check_all("x_phi", x.iter().copied(), f64::is_finite, "finite")?;
            check_all("beta", beta.iter().copied(), f64::is_finite, "finite")?;
        }
        _ => return Err("x_phi and beta go together: give both or neither".into()),
    }
    if let Some(e) = &inputs.strain {
        check_shape("strain", e.shape(), &[batch, quarters, n, n])?;
        check_all("strain", off_diagonal(e.view()), f64::is_finite, "finite")?;
        check_pairs("strain", e.view(), -1.0, "antisymmetric")?;
    }
    if let Some(temp) = &inputs.temperature {
        check_shape("temperature", temp.shape(), &[batch, quarters, n])?;
        check_all(
            "temperature",
            temp.iter().copied(),
            |v| v >= 0.0 && v.is_finite(),
            "finite and >= 0",
        )?;
    }
    if let Some(w) = &params.curl {
        check_shape("curl", w.shape(), &[batch, n, n])?;
        check_all(
            "curl",
            off_diagonal(w.view().insert_axis(Axis(1))),
            f64::is_finite,
            "finite",
        )?;
        check_pairs("curl", w.view().insert_axis(Axis(1)), -1.0, "antisymmetric")?;
    }
    if params.scalars.len() != batch {
        return Err(format!(
            "{} parameter sets for a batch of {batch}",
            params.scalars.len()
        ));
    }
    check_all(
        "rho0",
        inputs.rho0.iter().copied(),
        f64::is_finite,
        "finite",
    )?;
    check_all(
        "alpha",
        params.alpha.iter().copied(),
        f64::is_finite,
        "finite",
    )?;
    check_all(
        "source",
        inputs.source.iter().copied(),
        f64::is_finite,
        "finite",
    )?;
    check_all(
        "dilution",
        inputs.dilution.iter().copied(),
        f64::is_finite,
        "finite",
    )?;
    check_all(
        "conductance",
        off_diagonal(inputs.conductance.view()),
        |v| v >= 0.0 && v.is_finite(),
        "finite and >= 0",
    )?;
    check_pairs("conductance", inputs.conductance.view(), 1.0, "symmetric")?;

    let s = &params.scalars;
    let nonneg = |v: f64| v >= 0.0 && v.is_finite();
    check_all("kappa", s.iter().map(|p| p.kappa), f64::is_finite, "finite")?;
    check_all(
        "mem_gain",
        s.iter().map(|p| p.mem_gain),
        f64::is_finite,
        "finite",
    )?;
    check_all("tau", s.iter().map(|p| p.tau), nonneg, "finite and >= 0")?;
    check_all(
        "mem_tau",
        s.iter().map(|p| p.mem_tau),
        nonneg,
        "finite and >= 0",
    )?;
    check_all(
        "drag_beta",
        s.iter().map(|p| p.drag_beta),
        nonneg,
        "finite and >= 0",
    )?;
    check_all(
        "carreau_ratio",
        s.iter().map(|p| p.carreau_ratio),
        |v| v >= 1.0 && v.is_finite(),
        "finite and >= 1",
    )?;
    check_all(
        "carreau_scale",
        s.iter().map(|p| p.carreau_scale),
        |v| v > 0.0 && v.is_finite(),
        "finite and > 0",
    )?;
    check_all(
        "carreau_index",
        s.iter().map(|p| p.carreau_index),
        |v| (0.0..=1.0).contains(&v),
        "in [0, 1]",
    )?;
    Ok(Dims {
        batch,
        quarters,
        nodes: n,
    })
}

//! Invariants of the batched fluid integrator (plan Phase 1 verification, spec section 8).

use fluidnet::rng::Rng;
use fluidnet::sim::{Drag, Inputs, Output, Params, Scalars, SimConfig, drag_flux, simulate_batch};
use ndarray::{Array1, Array2, Array3, Array4, Axis, s};

const N: usize = 8;
const T: usize = 24;
const B: usize = 3;
const K: usize = 2;

/// A batch of owned inputs with every rung switched on; tests switch parts off.
struct Case {
    rho0: Array2<f64>,
    source: Array3<f64>,
    dilution: Array2<f64>,
    conductance: Array4<f64>,
    x_phi: Array4<f64>,
    strain: Array4<f64>,
    temperature: Array3<f64>,
    alpha: Array2<f64>,
    beta: Array2<f64>,
    curl: Array3<f64>,
    scalars: Vec<Scalars>,
    use_x: bool,
    use_strain: bool,
    use_temperature: bool,
    use_curl: bool,
}

impl Case {
    fn new() -> Self {
        let mut rng = Rng::for_member(12345, 0);
        let mut normal = move |scale: f64| scale * rng.normal();
        let rho0 = Array2::from_shape_fn((B, N), |_| normal(1.0));
        let source = Array3::from_shape_fn((B, T, N), |_| normal(0.01));
        let dilution = Array2::from_shape_fn((B, T), |_| 0.015 + normal(0.005));
        let mut conductance = Array4::zeros((B, T, N, N));
        let mut strain = Array4::zeros((B, T, N, N));
        for b in 0..B {
            for t in 0..T {
                for i in 0..N {
                    for j in i + 1..N {
                        let c = 0.02 * (1.0 + 0.5 * normal(1.0).tanh());
                        conductance[[b, t, i, j]] = c;
                        conductance[[b, t, j, i]] = c;
                        let e = normal(0.01);
                        strain[[b, t, i, j]] = e;
                        strain[[b, t, j, i]] = -e;
                    }
                }
            }
        }
        let x_phi = Array4::from_shape_fn((B, T, N, K), |_| normal(1.0));
        let temperature = Array3::from_shape_fn((B, T, N), |_| 0.01 * normal(1.0).abs());
        let alpha = Array2::from_shape_fn((B, N), |_| normal(0.5));
        let beta = Array2::from_shape_fn((B, K), |_| normal(0.3));
        let mut curl = Array3::zeros((B, N, N));
        for b in 0..B {
            for i in 0..N {
                for j in i + 1..N {
                    let w = normal(0.002);
                    curl[[b, i, j]] = w;
                    curl[[b, j, i]] = -w;
                }
            }
        }
        let scalars = (0..B)
            .map(|b| Scalars {
                kappa: 0.3 + 0.1 * b as f64,
                tau: 0.7,
                mem_gain: 0.5,
                mem_tau: 2.0,
                drag_beta: 3.0,
                carreau_ratio: 4.0,
                carreau_scale: 0.01,
                carreau_index: 0.4,
            })
            .collect();
        Case {
            rho0,
            source,
            dilution,
            conductance,
            x_phi,
            strain,
            temperature,
            alpha,
            beta,
            curl,
            scalars,
            use_x: true,
            use_strain: true,
            use_temperature: true,
            use_curl: true,
        }
    }

    /// Noise-free Darcy with potential feedback, contenders, sources and dilution only.
    fn darcy() -> Self {
        let mut case = Case::new();
        case.use_strain = false;
        case.use_temperature = false;
        case.use_curl = false;
        for s in case.scalars.iter_mut() {
            s.tau = 0.0;
            s.mem_gain = 0.0;
        }
        case
    }

    fn run(&self, drag: Drag, substeps: usize, seed: u64) -> Output {
        let inputs = Inputs {
            rho0: self.rho0.view(),
            source: self.source.view(),
            dilution: self.dilution.view(),
            conductance: self.conductance.view(),
            x_phi: self.use_x.then(|| self.x_phi.view()),
            strain: self.use_strain.then(|| self.strain.view()),
            temperature: self.use_temperature.then(|| self.temperature.view()),
        };
        let params = Params {
            alpha: self.alpha.view(),
            beta: self.use_x.then(|| self.beta.view()),
            curl: self.use_curl.then(|| self.curl.view()),
            scalars: self.scalars.clone(),
        };
        let cfg = SimConfig {
            substeps,
            drag,
            seed,
            record_edges: true,
        };
        simulate_batch(&inputs, &params, &cfg).expect("valid case")
    }
}

fn max_abs_diff<D: ndarray::Dimension>(
    a: &ndarray::Array<f64, D>,
    b: &ndarray::Array<f64, D>,
) -> f64 {
    a.iter()
        .zip(b.iter())
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max)
}

#[test]
fn edge_noise_and_every_rung_conserve_mass() {
    for drag in [Drag::Linear, Drag::Forchheimer, Drag::Carreau] {
        let out = Case::new().run(drag, 16, 1);
        let worst = out
            .inflows
            .sum_axis(Axis(2))
            .iter()
            .map(|x| x.abs())
            .fold(0.0, f64::max);
        assert!(worst < 1e-12, "{drag:?}: max_t |sum_i J_i,t| = {worst:e}");
        let edges = out.edge_flows.unwrap();
        let mirror = edges.view().permuted_axes([0, 1, 3, 2]).to_owned();
        assert_eq!(edges, -mirror, "edge amounts must be antisymmetric");
    }
}

#[test]
fn noise_is_switched_on_by_temperature() {
    let mut case = Case::new();
    let noisy = case.run(Drag::Linear, 16, 1);
    case.use_temperature = false;
    let quiet = case.run(Drag::Linear, 16, 1);
    assert!(max_abs_diff(&noisy.inflows, &quiet.inflows) > 1e-4);
}

#[test]
fn continuity_with_dilution_is_exact() {
    let case = Case::new();
    let out = case.run(Drag::Carreau, 16, 3);
    let mut worst: f64 = 0.0;
    for b in 0..B {
        for t in 0..T {
            for i in 0..N {
                let prev = if t == 0 {
                    case.rho0[[b, i]]
                } else {
                    out.stocks[[b, t - 1, i]]
                };
                let rhs =
                    -out.inflows[[b, t, i]] + case.source[[b, t, i]] - case.dilution[[b, t]] * prev;
                worst = worst.max((out.stocks[[b, t, i]] - prev - rhs).abs());
            }
        }
    }
    assert!(worst < 1e-13, "continuity residual {worst:e}");
}

#[test]
fn inflows_are_the_quarter_total_of_edge_amounts() {
    let out = Case::new().run(Drag::Forchheimer, 16, 2);
    let from_edges = out.edge_flows.unwrap().sum_axis(Axis(3));
    assert!(max_abs_diff(&from_edges, &out.inflows) < 1e-14);
}

#[test]
fn vanishing_tau_reproduces_darcy() {
    let mut case = Case::darcy();
    let darcy = case.run(Drag::Linear, 16, 0);
    for s in case.scalars.iter_mut() {
        s.tau = 1e-12;
    }
    let near = case.run(Drag::Linear, 16, 0);
    assert!(max_abs_diff(&darcy.stocks, &near.stocks) < 1e-10);
    assert!(max_abs_diff(&darcy.inflows, &near.inflows) < 1e-10);
    for s in case.scalars.iter_mut() {
        s.tau = 0.5;
    }
    let slow = case.run(Drag::Linear, 16, 0);
    assert!(
        max_abs_diff(&darcy.inflows, &slow.inflows) > 1e-6,
        "tau must matter"
    );
}

/// Largest gap between the simulated inflows and algebraic Darcy from start-of-quarter values,
/// `J_i = sum_j c_ij (phi_j - phi_i) + extra(b, t, i)`.
fn algebraic_darcy_gap(
    case: &Case,
    out: &Output,
    extra: impl Fn(usize, usize, usize) -> f64,
) -> f64 {
    let mut worst: f64 = 0.0;
    for b in 0..B {
        let s = case.scalars[b];
        for t in 0..T {
            let rho_prev = if t == 0 {
                case.rho0.row(b).to_owned()
            } else {
                out.stocks.slice(s![b, t - 1, ..]).to_owned()
            };
            let phi: Array1<f64> = (0..N)
                .map(|i| {
                    case.alpha[[b, i]]
                        + s.kappa * rho_prev[i]
                        + (0..K)
                            .map(|k| case.beta[[b, k]] * case.x_phi[[b, t, i, k]])
                            .sum::<f64>()
                })
                .collect();
            for i in 0..N {
                let j_darcy: f64 = (0..N)
                    .map(|j| case.conductance[[b, t, i, j]] * (phi[j] - phi[i]))
                    .sum();
                worst = worst.max((out.inflows[[b, t, i]] - j_darcy - extra(b, t, i)).abs());
            }
        }
    }
    worst
}

#[test]
fn darcy_rung_is_algebraic_darcy_from_start_of_quarter_values() {
    let case = Case::darcy();
    for substeps in [1, 16] {
        let out = case.run(Drag::Linear, substeps, 0);
        let worst = algebraic_darcy_gap(&case, &out, |_, _, _| 0.0);
        assert!(
            worst < 1e-12,
            "substeps {substeps}: algebraic Darcy gap {worst:e}"
        );
    }
}

#[test]
fn darcy_rung_does_not_depend_on_substeps() {
    // tau = 0, linear drag, no noise or memory: the quarter's target is fixed from rho_{t-1},
    // so sub-steps only split the same amount (equal up to rounding).
    let case = Case::darcy();
    let one = case.run(Drag::Linear, 1, 0);
    let many = case.run(Drag::Linear, 16, 0);
    assert!(max_abs_diff(&one.stocks, &many.stocks) < 1e-14);
    assert!(max_abs_diff(&one.inflows, &many.inflows) < 1e-15);
}

#[test]
fn equal_potentials_are_a_steady_state() {
    let mut case = Case::darcy();
    case.use_x = false;
    case.alpha.fill(0.0);
    case.source.fill(0.0);
    case.dilution.fill(0.0);
    case.rho0 = Array2::from_elem((B, N), 1.7);
    for s in case.scalars.iter_mut() {
        s.tau = 0.9;
    }
    let out = case.run(Drag::Carreau, 16, 0);
    assert!(out.inflows.iter().all(|&j| j == 0.0));
    assert!(out.stocks.iter().all(|&r| r == 1.7));
}

#[test]
fn fixed_seed_reproduces_and_members_do_not_depend_on_batch() {
    let case = Case::new();
    let a = case.run(Drag::Linear, 16, 42);
    let b = case.run(Drag::Linear, 16, 42);
    assert_eq!(a.stocks, b.stocks);
    assert_eq!(a.inflows, b.inflows);
    let other = case.run(Drag::Linear, 16, 43);
    assert!(max_abs_diff(&a.inflows, &other.inflows) > 1e-6);

    let mut first_two = Case::new();
    first_two.rho0 = head(&case.rho0, 2);
    first_two.source = head(&case.source, 2);
    first_two.dilution = head(&case.dilution, 2);
    first_two.conductance = head(&case.conductance, 2);
    first_two.x_phi = head(&case.x_phi, 2);
    first_two.strain = head(&case.strain, 2);
    first_two.temperature = head(&case.temperature, 2);
    first_two.alpha = head(&case.alpha, 2);
    first_two.beta = head(&case.beta, 2);
    first_two.curl = head(&case.curl, 2);
    first_two.scalars.truncate(2);
    let small = first_two.run(Drag::Linear, 16, 42);
    assert_eq!(small.inflows, a.inflows.slice(s![..2, .., ..]));
}

#[test]
fn memory_with_zero_relaxation_time_uses_the_quarters_strain() {
    // mem_tau = 0: quarter t sees strain row t from its first sub-step, so with time-varying
    // strain J_i = Darcy + mu sum_j E_t,ij exactly, whatever the number of sub-steps.
    let mut case = Case::darcy();
    case.use_strain = true;
    let mu = 0.5;
    for s in case.scalars.iter_mut() {
        s.mem_gain = mu;
        s.mem_tau = 0.0;
    }
    for substeps in [1, 16] {
        let out = case.run(Drag::Linear, substeps, 0);
        let memory_term = |b, t, i| mu * (0..N).map(|j| case.strain[[b, t, i, j]]).sum::<f64>();
        let worst = algebraic_darcy_gap(&case, &out, memory_term);
        assert!(worst < 1e-12, "substeps {substeps}: gap {worst:e}");
    }
}

#[test]
fn relaxing_memory_without_inertia_does_not_depend_on_substeps() {
    // tau = 0: each sub-step moves the exact integral of the relaxing memory term, so one
    // sub-step and sixteen give the same quarter totals.
    let mut case = Case::darcy();
    case.use_strain = true;
    for mem_tau in [0.3, 2.0] {
        for s in case.scalars.iter_mut() {
            s.mem_gain = 0.5;
            s.mem_tau = mem_tau;
        }
        let one = case.run(Drag::Linear, 1, 0);
        let many = case.run(Drag::Linear, 16, 0);
        assert!(
            max_abs_diff(&one.stocks, &many.stocks) < 1e-14,
            "mem_tau {mem_tau}"
        );
        assert!(
            max_abs_diff(&one.inflows, &many.inflows) < 1e-15,
            "mem_tau {mem_tau}"
        );
    }
}

#[test]
fn edge_array_diagonals_are_ignored() {
    let mut case = Case::new();
    let clean = case.run(Drag::Carreau, 4, 9);
    for b in 0..B {
        for i in 0..N {
            case.curl[[b, i, i]] = f64::NAN;
            for t in 0..T {
                case.conductance[[b, t, i, i]] = -1.0;
                case.strain[[b, t, i, i]] = f64::NAN;
            }
        }
    }
    let dirty = case.run(Drag::Carreau, 4, 9);
    assert_eq!(clean.inflows, dirty.inflows);
    assert_eq!(clean.stocks, dirty.stocks);
}

#[test]
fn forchheimer_solves_its_quadratic_law() {
    let s = Scalars {
        drag_beta: 7.0,
        ..Scalars::default()
    };
    for d in [-3.0, -0.2, -1e-9, 0.0, 1e-9, 0.05, 2.5] {
        let q = drag_flux(Drag::Forchheimer, d, &s);
        assert!(
            (q + s.drag_beta * q.abs() * q - d).abs() <= 1e-14 * (1.0 + d.abs()),
            "d={d} q={q}"
        );
    }
    assert_eq!(drag_flux(Drag::Forchheimer, 0.3, &Scalars::default()), 0.3);
}

#[test]
fn carreau_keeps_conductance_in_bounds_and_solves_its_law() {
    let s = Scalars {
        carreau_ratio: 5.0,
        carreau_scale: 0.02,
        carreau_index: 0.3,
        ..Scalars::default()
    };
    let mut last_gain = 1.0;
    for d in [1e-8, 1e-4, 0.003, 0.02, 0.1, 1.0, 50.0] {
        let q = drag_flux(Drag::Carreau, d, &s);
        let gain = q / d; // effective conductance over the base c
        assert!((1.0..=s.carreau_ratio).contains(&gain), "d={d} gain={gain}");
        assert!(gain >= last_gain, "shear thinning: gain grows with flux");
        last_gain = gain;
        let mu_inf = 1.0 / s.carreau_ratio;
        let mu = mu_inf
            + (1.0 - mu_inf)
                * (1.0 + (q / s.carreau_scale).powi(2)).powf(0.5 * (s.carreau_index - 1.0));
        assert!((q * mu - d).abs() <= 1e-14 * d, "d={d}");
        assert_eq!(drag_flux(Drag::Carreau, -d, &s), -q);
    }
}

#[test]
fn invalid_inputs_are_refused() {
    let case = Case::darcy();
    let mut bad = case.conductance.clone();
    bad[[0, 3, 1, 2]] += 0.01;
    let inputs = Inputs {
        rho0: case.rho0.view(),
        source: case.source.view(),
        dilution: case.dilution.view(),
        conductance: bad.view(),
        x_phi: None,
        strain: None,
        temperature: None,
    };
    let params = Params {
        alpha: case.alpha.view(),
        beta: None,
        curl: None,
        scalars: case.scalars.clone(),
    };
    let cfg = SimConfig {
        substeps: 4,
        drag: Drag::Linear,
        seed: 0,
        record_edges: false,
    };
    let err = simulate_batch(&inputs, &params, &cfg)
        .err()
        .expect("asymmetric conductance");
    assert!(err.contains("symmetric"), "{err}");

    let mut negative_tau = case.scalars.clone();
    negative_tau[1].tau = -0.1;
    let inputs = Inputs {
        conductance: case.conductance.view(),
        ..inputs
    };
    let params = Params {
        scalars: negative_tau,
        ..params
    };
    let err = simulate_batch(&inputs, &params, &cfg)
        .err()
        .expect("negative tau");
    assert!(err.contains("tau"), "{err}");
}

/// The first `n` batch members.
fn head<D: ndarray::RemoveAxis>(a: &ndarray::Array<f64, D>, n: usize) -> ndarray::Array<f64, D> {
    a.slice_axis(Axis(0), ndarray::Slice::from(..n)).to_owned()
}

/// Overwrites every batch member with member 0.
fn repeat_first<D: ndarray::RemoveAxis>(a: &mut ndarray::Array<f64, D>) {
    let first = a.index_axis(Axis(0), 0).to_owned();
    for mut member in a.axis_iter_mut(Axis(0)).skip(1) {
        member.assign(&first);
    }
}

#[test]
fn identical_members_draw_different_noise() {
    let mut case = Case::new();
    repeat_first(&mut case.rho0);
    repeat_first(&mut case.source);
    repeat_first(&mut case.dilution);
    repeat_first(&mut case.conductance);
    repeat_first(&mut case.x_phi);
    repeat_first(&mut case.strain);
    repeat_first(&mut case.temperature);
    repeat_first(&mut case.alpha);
    repeat_first(&mut case.beta);
    repeat_first(&mut case.curl);
    case.scalars = vec![case.scalars[0]; B];

    let noisy = case.run(Drag::Linear, 16, 5);
    let (m0, m1) = (
        noisy.inflows.index_axis(Axis(0), 0),
        noisy.inflows.index_axis(Axis(0), 1),
    );
    let gap = m0
        .iter()
        .zip(m1.iter())
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max);
    assert!(gap > 1e-4, "members share a noise stream");
    case.use_temperature = false;
    let quiet = case.run(Drag::Linear, 16, 5);
    assert_eq!(
        quiet.inflows.index_axis(Axis(0), 0),
        quiet.inflows.index_axis(Axis(0), 1)
    );
}

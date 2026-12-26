//! The checks listed in docs/capital-fluid-model.md.
use capitalfluid::{Company, Fluid, Params, Rng};
use std::f64::consts::PI;

fn dip(depth: f64) -> Company {
    Company { x: 4.0, y: 5.5, depth, heat: 0.0, size: 0.7 }
}

#[test]
fn capital_is_conserved() {
    let mut f = Fluid::new(Params { credit: 20.0, n: 64, ..Params::default() });
    f.set_companies(&[dip(1.5), Company { x: 7.0, y: 3.0, depth: 0.5, heat: 0.8, size: 0.7 }]);
    let before = f.total();
    f.run_to(10.0);
    assert!((f.total() / before - 1.0).abs() < 1e-12, "{} {}", before, f.total());
}

#[test]
fn the_resting_state_is_exact_and_stays_put() {
    let mut f = Fluid::new(Params { credit: 50.0, n: 64, ..Params::default() });
    f.set_companies(&[dip(1.5)]);
    f.rho = f.resting();
    f.run_to(5.0);
    assert!(f.agitation() < 1e-12, "{}", f.agitation());
    assert!(f.misplaced() < 1e-12, "{}", f.misplaced());
}

#[test]
fn capital_settles_where_theory_says() {
    let mut f = Fluid::new(Params { credit: 2.0, n: 64, ..Params::default() });
    f.set_companies(&[dip(1.5)]);
    assert!(f.misplaced() > 0.05);
    f.run_to(80.0);
    assert!(f.misplaced() < 1e-4, "{}", f.misplaced());
}

/// No friction, no viscosity: the lowest sound mode returns after one period 2 L / c, with c = 1.
#[test]
fn sound_travels_at_the_right_speed() {
    let mut f =
        Fluid::new(Params { gamma0: 0.0, nu0: 0.0, kappa: 0.0, n: 64, ..Params::default() });
    let amp = |f: &Fluid| {
        let mut s = 0.0;
        for i in 0..64 {
            s += (f.rho[f.at(i, 10)] - 1.0) * (PI * f.pos(i) / 10.0).cos() * 2.0 / 64.0;
        }
        s
    };
    for j in 0..64 {
        for i in 0..64 {
            let k = f.at(i, j);
            f.rho[k] = 1.0 + 1e-4 * (PI * f.pos(i) / 10.0).cos();
        }
    }
    let a0 = amp(&f);
    f.run_to(5.0);
    assert!((amp(&f) / a0).abs() < 0.02, "quarter period {}", amp(&f) / a0);
    f.run_to(20.0);
    assert!((amp(&f) / a0 - 1.0).abs() < 0.02, "full period {}", amp(&f) / a0);
}

/// A shear flow between free-slip walls decays as exp(-(nu k^2 + gamma) t).
#[test]
fn shear_decays_at_the_right_rate() {
    let p = Params { gamma0: 0.05, nu0: 0.5, n: 64, ..Params::default() };
    let k0 = 2.0 * PI / 10.0;
    let mut f = Fluid::new(p);
    for j in 0..64 {
        for i in 0..64 {
            // Divergence-free cells: u = sin(kx) cos(ky), v = -cos(kx) sin(ky).
            let k = f.at(i, j);
            f.mx[k] = 1e-4 * (k0 * f.pos(i)).sin() * (k0 * f.pos(j)).cos();
            f.my[k] = -1e-4 * (k0 * f.pos(i)).cos() * (k0 * f.pos(j)).sin();
        }
    }
    let a0 = f.agitation();
    f.run_to(2.0);
    let rate = -(f.agitation() / a0).ln() / 2.0;
    let want = 0.5 * 2.0 * k0 * k0 + 0.05;
    assert!((rate / want - 1.0).abs() < 0.02, "{rate} {want}");
}

/// Credit is a lubricant: it adds no capital and does not move the resting state.
#[test]
fn credit_adds_no_capital() {
    let run = |credit| {
        let mut f = Fluid::new(Params { credit, n: 48, ..Params::default() });
        f.set_companies(&[dip(1.5)]);
        f.run_to(150.0);
        (f.total(), f.capital_near(4.0, 5.5, 1.4))
    };
    let (none, some) = (run(0.0), run(4.0));
    assert!((none.0 - some.0).abs() < 1e-9);
    assert!((none.1 / some.1 - 1.0).abs() < 1e-3, "{none:?} {some:?}");
}

/// With no potential and no cooling/conduction, a stationary hot spot at uniform pressure rho*T = 1
/// must stay put (HLLC preserves stationary contacts; plain HLL diffuses them away).
#[test]
fn non_isothermal_pressure_balance_stays_put() {
    let mut f = Fluid::new(Params { gamma0: 0.0, nu0: 0.0, kappa: 0.0, tau: 1e12, n: 48,
        ..Params::default() });
    // Activate non-isothermal path with zero depression.
    f.set_companies(&[Company { x: 5.0, y: 5.0, depth: 0.0, heat: 2.0, size: 0.8 }]);
    for j in 0..48 {
        for i in 0..48 {
            let k = f.at(i, j);
            let r2 = (f.pos(i) - 5.0).powi(2) + (f.pos(j) - 5.0).powi(2);
            let t = 1.0 + 2.0 * (-r2 / (2.0 * 0.8 * 0.8)).exp();
            f.temp[k] = t;
            f.rho[k] = 1.0 / t;
        }
    }
    let before = f.rho.clone();
    f.run_to(2.0);
    let max_drho = (0..48)
        .flat_map(|j| (0..48).map(move |i| (i, j)))
        .map(|(i, j)| (f.rho[f.at(i, j)] - before[f.at(i, j)]).abs())
        .fold(0.0, f64::max);
    assert!(f.agitation() < 1e-11, "agitation {}", f.agitation());
    assert!(max_drho < 1e-11, "max_drho {max_drho}");
}

/// Combined depression + temperature gradient: refining the grid reduces hydrostatic error at O(dx^2).
#[test]
fn non_isothermal_hydrostatic_error_is_second_order() {
    let drift = |n: usize| {
        let mut f = Fluid::new(Params { gamma0: 0.0, nu0: 0.0, kappa: 0.0, tau: 1e12, n,
            ..Params::default() });
        f.set_companies(&[Company { x: 5.0, y: 5.0, depth: 1.0, heat: 1.5, size: 1.0 }]);
        // Exact solution of grad(p) = -(p/T) grad(phi) when T(phi) = 1 - a*phi:
        // d(ln p)/dphi = -1 / (1 - a*phi)  =>  p(phi) = (1 - a*phi)^(1/a), rho = p / T.
        let a = 1.5;
        for j in 0..n {
            for i in 0..n {
                let k = f.at(i, j);
                let phi = f.phi[k];
                let t = 1.0 - a * phi;
                let p = t.powf(1.0 / a);
                f.temp[k] = t;
                f.rho[k] = p / t;
            }
        }
        f.run_to(0.2);
        f.agitation()
    };
    let (e1, e2) = (drift(32), drift(64));
    assert!(e2 < 0.30 * e1, "expected ~4x error drop from 32->64, got e32={e1} e64={e2}");
}

/// With little momentum a pile of money spreads like heat. A wave of wavenumber k and friction g
/// fades at the slow root of m s^2 - g s + k^2 = 0, which tends to k^2 / g.
#[test]
fn without_momentum_money_only_spreads() {
    // With less momentum the grid smears more, so the lightest fluid gets a finer one.
    for (m, n) in [(1.0, 48), (0.1, 48), (0.01, 96)] {
        let (g, k0) = (2.0, 2.0 * PI / 10.0);
        let p = Params { gamma0: g, nu0: 0.0, n, ..Params::default() };
        let (p, clock) = p.with_inertia(m);
        let mut f = Fluid::new(p);
        for j in 0..n {
            for i in 0..n {
                let k = f.at(i, j);
                f.rho[k] = 1.0 + 1e-3 * (k0 * f.pos(i)).cos();
            }
        }
        let amp = |f: &Fluid| {
            (0..n).map(|i| (f.rho[f.at(i, 10)] - 1.0) * (k0 * f.pos(i)).cos()).sum::<f64>()
        };
        f.run_to(2.0 * clock);
        let a = amp(&f);
        f.run_to(6.0 * clock);
        let rate = -(amp(&f) / a).ln() / 4.0;
        let want = (g - (g * g - 4.0 * m * k0 * k0).sqrt()) / (2.0 * m);
        assert!((rate / want - 1.0).abs() < 0.03, "m {m}: {rate} against {want}");
    }
}

/// A very poor place next to a very rich one, changing again and again: no cell may go below empty,
/// and the clock must keep running.
#[test]
fn a_poor_place_next_to_a_rich_one_never_goes_below_empty() {
    for seed in 0..4 {
        let mut rng = Rng(seed * 7 + 3);
        let mut f = Fluid::new(Params { n: 15, len: 6.0, ..Params::default() });
        let before = f.total();
        for month in 1..=60 {
            let at = |x: f64, depth: f64| Company { x, y: 3.0, depth, heat: 0.0, size: 0.6 };
            f.set_companies(&[at(2.0, -4.3 * rng.uniform()), at(3.5, 4.5 * rng.uniform())]);
            let (end, mut steps) = (5.0 * month as f64, 0);
            while f.t < end - 1e-12 {
                f.step(end - f.t);
                steps += 1;
                assert!(steps < 2000, "stuck: seed {seed}, month {month}");
            }
            for j in 0..15 {
                assert!((0..15).all(|i| f.rho[f.at(i, j)] > 0.0));
            }
        }
        assert!((f.total() / before - 1.0).abs() < 1e-10);
    }
}

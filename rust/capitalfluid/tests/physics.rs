//! The checks listed in docs/capital-fluid-model.md.
use capitalfluid::{Company, Fluid, Params};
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

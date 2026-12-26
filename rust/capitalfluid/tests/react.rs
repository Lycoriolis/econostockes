//! Checks for money and credit as two fluids (docs/company-reactions-design.md).
use capitalfluid::react::{Rules, TwoFluids};
use capitalfluid::{Company, Fluid, Params};

const SMALL: Params =
    Params { n: 48, len: 10.0, gamma0: 2.0, nu0: 0.3, kappa: 0.1, tau: 1.0, credit: 0.0 };

fn dip(depth: f64) -> Company {
    Company { x: 4.0, y: 5.5, depth, heat: 0.0, size: 0.7 }
}

#[test]
fn real_money_is_conserved_through_fire_and_failure() {
    let r = Rules { credit: 8.0, hype: 4.0, ..Rules::default() };
    let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
    let before = s.money.total();
    s.companies[0].depth = 1.8;
    s.apply();
    s.run_to(20.0);
    assert!(!s.fires.is_empty());
    assert!((s.money.total() / before - 1.0).abs() < 1e-12);
}

/// Fire was dropped (docs/real-life-booms.md): even a rush with lots of credit heats nothing.
#[test]
fn the_standard_model_has_no_fire() {
    let hottest = |r: Rules| {
        let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
        s.companies[0].depth = 1.8;
        s.apply();
        let mut hot: f64 = 0.0;
        for k in 1..=100 {
            s.run_to(k as f64 * 0.1);
            hot = hot.max(s.firms[0].temp);
        }
        (hot, s.fires.len())
    };
    let r = Rules { credit: 8.0, ..Rules::default() };
    let (hot, fires) = hottest(r);
    assert!(hot < 1.05 && fires == 0, "{hot} {fires}");
    assert!(hottest(Rules { hype: 4.0, ..r }).1 > 0);
}

#[test]
fn without_credit_or_hype_it_is_the_old_simulator() {
    let mut old = Fluid::new(SMALL);
    old.set_companies(&[dip(1.0)]);
    old.rho = old.resting();
    let r = Rules { hype: 0.0, fail_below: 0.0, ..Rules::default() };
    let mut new = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
    old.set_companies(&[dip(1.5)]);
    new.companies[0].depth = 1.5;
    new.apply();
    old.run_to(8.0);
    new.run_to(8.0);
    let gap = old.rho.iter().zip(&new.money.rho).map(|(a, b)| (a - b).abs()).fold(0.0, f64::max);
    assert!(gap < 1e-3, "{gap}");
}

/// Nothing changes, so nothing should move or heat, and lending keeps credit at its level.
#[test]
fn a_settled_economy_stays_calm() {
    let r = Rules { credit: 4.0, hype: 1.0, ..Rules::default() };
    let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
    s.run_to(60.0);
    assert!(s.fires.is_empty() && s.failures.is_empty());
    assert!(s.firms[0].temp < 1.05, "{}", s.firms[0].temp);
    let level = s.credit.as_ref().unwrap().total() / 100.0;
    // Fear is a smooth curve, so 0.05% of lending is missing even at temperature 1.
    assert!((level / 4.0 - 1.0).abs() < 1e-3, "{level}");
}

/// The push between the fluids moves speed from one to the other and creates none.
#[test]
fn credit_and_money_push_each_other_equally() {
    let r = Rules { credit: 3.0, hype: 0.0, freeze: false, repay_time: 1e12, credit_gamma: 0.0,
        ..Rules::default() };
    let still = Params { gamma0: 0.0, nu0: 0.0, ..SMALL };
    let mut s = TwoFluids::new(still, Rules { credit_nu: 0.0, ..r }, vec![]);
    let middle = s.money.at(24, 24);
    s.money.mx.iter_mut().for_each(|m| *m = 1e-3);
    s.run_to(1.0);
    let (m, c) = (s.money.mx[middle], s.credit.as_ref().unwrap().mx[middle]);
    // The speed difference decays as exp(-(money + credit) t); the sum stays.
    let want = 1e-3 * (0.25 + 0.75 * (-4.0f64).exp());
    assert!((m + c - 1e-3).abs() < 1e-8, "{m} {c}");
    assert!((m / want - 1.0).abs() < 0.01, "{m} {want}");
}

/// With credit, money reaches a company that gets good news sooner.
#[test]
fn credit_helps_money_move() {
    let arrived = |credit| {
        let r = Rules { credit, hype: 0.0, ..Rules::default() };
        let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
        s.companies[0].depth = 1.5;
        s.apply();
        s.run_to(1.5);
        s.firms[0].money
    };
    let (none, some) = (arrived(0.0), arrived(4.0));
    assert!(some > 1.05 * none, "{none} {some}");
}

/// Prevention keeps lending normal until hype builds, then drains credit around the company.
#[test]
fn prevention_only_acts_when_hype_builds() {
    let least = |warn_hype, news| {
        let r = Rules { credit: 4.0, hype: 1.0, warn_hype, warn_time: 0.25, burn: 0.0,
            ..Rules::default() };
        let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
        s.companies[0].depth += news;
        s.apply();
        let mut low = f64::INFINITY;
        for k in 1..=30 {
            s.run_to(k as f64 * 0.1);
            low = low.min(s.firms[0].credit);
        }
        low
    };
    assert_eq!(least(0.2, 0.0), least(0.0, 0.0));
    assert!(least(0.2, 0.8) < 0.7 * least(0.0, 0.8));
}

/// Good news lasts only if money comes in time.
#[test]
fn a_chance_closes_without_money() {
    let end = |window, enough| {
        let r = Rules { window, enough, ..Rules::default() };
        let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
        s.news(&[(0, 1.5)]);
        assert_eq!(s.solid(0), if window > 0.0 { 1.0 } else { 1.5 });
        s.run_to(8.0);
        (s.companies[0].depth, s.chances.iter().map(|c| (c.seized, c.end)).collect::<Vec<_>>())
    };
    assert_eq!(end(0.0, 0.5), (1.5, vec![]));
    let (depth, how) = end(0.5, 0.9);
    assert_eq!((depth, how.len(), how[0].0), (1.0, 1, false));
    assert!((how[0].1 - 0.5).abs() < 0.05, "{}", how[0].1);
    let (depth, how) = end(6.0, 0.5);
    assert_eq!((depth, how.len(), how[0].0), (1.5, 1, true));
    assert!(how[0].1 < 6.0);
}

/// New news replaces an open offer, and the company falls back to the last depth it really had.
#[test]
fn news_replaces_an_open_offer() {
    let r = Rules { window: 1.0, enough: 0.95, ..Rules::default() };
    let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
    s.news(&[(0, 1.5)]);
    s.run_to(0.3);
    s.news(&[(0, 1.8)]);
    assert_eq!(s.solid(0), 1.0);
    s.run_to(3.0);
    assert_eq!(s.companies[0].depth, 1.0);
    assert_eq!(s.chances.len(), 1);
    // Bad news is never an offer.
    s.news(&[(0, 0.4)]);
    assert_eq!(s.solid(0), 0.4);
}

/// Equilibrium-aligned lending eliminates the steady-state interphase-drag money pump.
#[test]
fn equilibrium_lending_does_not_pump_calm_money() {
    let calm_money = |credit, eq| {
        let r = Rules { credit, equilibrium_lending: eq, ..Rules::default() };
        let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
        s.run_to(40.0);
        s.firms[0].money
    };
    let none = calm_money(0.0, true);
    let pumped = calm_money(8.0, false);
    let clean = calm_money(8.0, true);
    assert!(pumped > 1.25 * none, "expected flat-lending pump, got {pumped} vs {none}");
    assert!((clean / none - 1.0).abs() < 1e-3, "expected no pump, got {clean} vs {none}");
}

/// With money_only_hype enabled, credit flowing in creates zero hype when real money does not rise.
#[test]
fn money_only_hype_ignores_credit_volume() {
    let run = |money_only| {
        let r = Rules {
            credit: 4.0,
            hype: 1.0,
            equilibrium_lending: true,
            money_only_hype: money_only,
            burn: 0.0,
            ..Rules::default()
        };
        let mut s = TwoFluids::new(SMALL, r, vec![dip(1.0)]);
        s.companies[0].depth = 1.5;
        s.apply();
        s.run_to(1.5);
        s.firms[0].hype
    };
    let both = run(false);
    let money_only = run(true);
    assert!(money_only > 0.0 && money_only < 0.4 * both, "{money_only} vs {both}");
}

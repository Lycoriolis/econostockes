//! Money and credit as two fluids sharing one map (docs/company-reactions-design.md, "Built version").
//!
//! Credit has volume: it flows, pushes and is pushed. It thins money where it is, and it is never
//! counted as real money.
//!
//! "Fire" (volume rushing in makes hype, and hype burns when hot) is off unless `hype` is set. It was
//! dropped on 2026-12-24 because it does not copy real booms (docs/real-life-booms.md). The code stays
//! so that the recorded runs can be repeated.

use super::{Company, Fluid, Params, mirror};

/// Temperature at which a company counts as on fire, and at which lenders stop.
pub const HOT: f64 = 1.5;

#[derive(Clone, Copy, Debug)]
pub struct Rules {
    /// Average level of credit when lending never stops.
    pub credit: f64,
    pub repay_time: f64,
    pub credit_gamma: f64,
    pub credit_nu: f64,
    pub drag: f64,
    pub freeze: bool,
    pub call_time: f64,
    /// Prevention: above this hype, lending stops around the company and credit is called. 0 = off.
    pub warn_hype: f64,
    pub warn_time: f64,
    /// Hype made by each unit of volume rushing in. 0 = no fire, the standard model.
    pub hype: f64,
    pub fade_time: f64,
    pub burn: f64,
    pub heat: f64,
    pub e: f64,
    /// A company fails below this share of its own recent average money. 0 = never.
    pub fail_below: f64,
    pub memory: f64,
    /// How long good news stays open; without enough money by then it is lost. 0 = it never closes.
    pub window: f64,
    /// Enough money: this share of what was missing when the news came.
    pub enough: f64,
    /// When true, steady-state lending targets the Boltzmann profile exp(-phi) (same global
    /// average `credit`) so calm depressions do not pump real money via interphase drag.
    pub equilibrium_lending: bool,
    /// When true, only real money rushing in creates hype (credit acts strictly as lubricant/drag,
    /// never as hype fuel).
    pub money_only_hype: bool,
    /// Share of the momentum both fluids keep. The runs apply it with `on_clock`.
    pub inertia: f64,
}

impl Default for Rules {
    fn default() -> Self {
        Rules {
            credit: 0.0,
            repay_time: 10.0,
            credit_gamma: 0.2,
            credit_nu: 0.03,
            drag: 1.0,
            freeze: true,
            call_time: 1.0,
            warn_hype: 0.0,
            warn_time: 1.0,
            hype: 0.0,
            fade_time: 2.0,
            burn: 0.05,
            heat: 4.0,
            e: 12.0,
            fail_below: 0.5,
            memory: 10.0,
            window: 0.0,
            enough: 0.5,
            equilibrium_lending: false,
            money_only_hype: false,
            inertia: 1.0,
        }
    }
}

impl Rules {
    /// The same rules on a clock that runs `c` times faster (see `Params::with_inertia`).
    pub fn on_clock(self, c: f64) -> Self {
        Rules {
            repay_time: self.repay_time * c,
            credit_gamma: self.credit_gamma * c,
            credit_nu: self.credit_nu * c,
            drag: self.drag * c,
            call_time: self.call_time * c,
            warn_time: self.warn_time * c,
            fade_time: self.fade_time * c,
            burn: self.burn / c,
            memory: self.memory * c,
            window: self.window * c,
            ..self
        }
    }
}

/// What a company feels and remembers.
#[derive(Clone, Debug, Default)]
pub struct Firm {
    pub alive: bool,
    pub hype: f64,
    pub temp: f64,
    pub money: f64,
    pub credit: f64,
    /// Average money over the last `memory`.
    pub usual: f64,
    pub on_fire: bool,
    pub last_fire: f64,
    volume: f64,
    cells: Vec<(usize, f64)>,
    weight: f64,
    square: f64,
}

#[derive(Clone, Copy, Debug)]
pub struct Event {
    pub t: f64,
    pub firm: usize,
    pub x: f64,
    pub y: f64,
}

/// Good news waiting for money.
#[derive(Clone, Copy, Debug)]
struct Offer {
    start: f64,
    need: f64,
    /// Depth to go back to if the money does not come.
    fallback: f64,
}

/// How an offer ended. `rise` is the depth it promised.
#[derive(Clone, Copy, Debug)]
pub struct Chance {
    pub start: f64,
    pub end: f64,
    pub firm: usize,
    pub rise: f64,
    pub seized: bool,
}

pub struct TwoFluids {
    pub r: Rules,
    pub money: Fluid,
    pub credit: Option<Fluid>,
    pub companies: Vec<Company>,
    pub firms: Vec<Firm>,
    pub fires: Vec<Event>,
    pub failures: Vec<Event>,
    pub chances: Vec<Chance>,
    offers: Vec<Option<Offer>>,
    /// How strongly lenders hold back at each place, from 0 to 1.
    caution: Vec<f64>,
    /// Equilibrium target density for credit when `equilibrium_lending` is enabled.
    credit_eq: Vec<f64>,
}

impl TwoFluids {
    /// Money and credit start at rest around the given companies.
    pub fn new(p: Params, r: Rules, companies: Vec<Company>) -> Self {
        let mut money = Fluid::new(p);
        let mut credit = (r.credit > 0.0).then(|| {
            let mut c =
                Fluid::new(Params { gamma0: r.credit_gamma, nu0: r.credit_nu, credit: 0.0, ..p });
            c.rho.fill(r.credit);
            c
        });
        for f in std::iter::once(&mut money).chain(credit.as_mut()) {
            // Without fire nothing heats, and the solver can skip the temperature.
            f.cold = r.hype == 0.0;
            f.set_companies(&companies);
            f.rho = f.resting();
        }
        let firms = vec![Firm::default(); companies.len()];
        let caution = vec![0.0; money.rho.len()];
        let credit_eq = vec![r.credit; money.rho.len()];
        let offers = vec![None; companies.len()];
        let mut s = TwoFluids {
            r,
            money,
            credit,
            companies,
            firms,
            fires: vec![],
            failures: vec![],
            chances: vec![],
            offers,
            caution,
            credit_eq,
        };
        s.refresh_credit_eq();
        for i in 0..s.firms.len() {
            s.settle_in(i);
        }
        s
    }

    fn refresh_credit_eq(&mut self) {
        if let Some(c) = &self.credit {
            let z = c.sum(|s, k| (-s.phi[k]).exp());
            let scale = self.r.credit * c.p.len * c.p.len / z;
            for (dst, &phi) in self.credit_eq.iter_mut().zip(&c.phi) {
                *dst = scale * (-phi).exp();
            }
            mirror(&mut self.credit_eq, c.p.n, c.w, 1.0, 1.0);
        }
    }

    /// (Re)start company `i` where `companies[i]` now is.
    pub fn settle_in(&mut self, i: usize) {
        let (c, m) = (self.companies[i], &self.money);
        let mut cells = vec![];
        for b in 0..m.p.n {
            for a in 0..m.p.n {
                let d2 = (m.pos(a) - c.x).powi(2) + (m.pos(b) - c.y).powi(2);
                if d2 <= (3.0 * c.size).powi(2) {
                    cells.push((m.at(a, b), (-d2 / (2.0 * c.size * c.size)).exp()));
                }
            }
        }
        let weight = cells.iter().map(|c| c.1).sum();
        let square = cells.iter().map(|c| c.1 * c.1).sum();
        self.firms[i] = Firm {
            alive: true,
            last_fire: f64::NEG_INFINITY,
            cells,
            weight,
            square,
            ..Firm::default()
        };
        self.look(i);
        self.firms[i].volume = if self.r.money_only_hype {
            self.firms[i].money
        } else {
            self.firms[i].money + self.firms[i].credit
        };
        self.firms[i].usual = self.firms[i].money;
    }

    /// Depressions follow the companies' present depths; a failed company pulls nothing.
    pub fn apply(&mut self) {
        let alive: Vec<Company> = (self.companies.iter().zip(&self.firms))
            .filter(|(_, f)| f.alive)
            .map(|(c, _)| *c)
            .collect();
        self.money.set_companies(&alive);
        if let Some(c) = &mut self.credit {
            c.set_companies(&alive);
        }
        self.refresh_credit_eq();
    }

    /// Depth company `i` has for sure: an open offer does not count yet.
    pub fn solid(&self, i: usize) -> f64 {
        self.offers[i].map_or(self.companies[i].depth, |o| o.fallback)
    }

    /// New depths for some companies. With a window, a rise is only an offer.
    pub fn news(&mut self, all: &[(usize, f64)]) {
        let solid: Vec<f64> = all.iter().map(|&(i, _)| self.solid(i)).collect();
        for &(i, depth) in all {
            self.companies[i].depth = depth;
            self.offers[i] = None;
        }
        self.apply();
        if self.r.window <= 0.0 {
            return;
        }
        let rest = self.money.resting();
        for (&(i, depth), fallback) in all.iter().zip(solid) {
            if depth > fallback {
                self.look(i);
                let money = self.firms[i].money;
                let need = money + self.r.enough * (self.around(i, &rest) - money);
                self.offers[i] = Some(Offer { start: self.money.t, need, fallback });
            }
        }
        self.settle_offers();
    }

    /// Close the offers that got their money, ran out of time, or lost their company.
    fn settle_offers(&mut self) {
        let (t, mut lost) = (self.money.t, false);
        for i in 0..self.offers.len() {
            let Some(o) = self.offers[i] else { continue };
            let (f, c) = (&self.firms[i], &mut self.companies[i]);
            let seized = f.alive && f.money >= o.need;
            if seized || !f.alive || t >= o.start + self.r.window - 1e-9 {
                let rise = c.depth - o.fallback;
                self.chances.push(Chance { start: o.start, end: t, firm: i, rise, seized });
                self.offers[i] = None;
                if !seized && f.alive {
                    c.depth = o.fallback;
                    lost = true;
                }
            }
        }
        if lost {
            self.apply();
        }
    }

    fn look(&mut self, i: usize) {
        let (m, t) = (self.around(i, &self.money.rho), self.around(i, &self.money.temp));
        let c = self.credit.as_ref().map_or(0.0, |c| self.around(i, &c.rho));
        let f = &mut self.firms[i];
        (f.money, f.temp, f.credit) = (m, t, c);
    }

    /// Average of a map around company `i`.
    pub fn around(&self, i: usize, map: &[f64]) -> f64 {
        let f = &self.firms[i];
        f.cells.iter().map(|&(k, g)| g * map[k]).sum::<f64>() / f.weight
    }

    fn sync_fields(&mut self) {
        mirror(&mut self.money.temp, self.money.p.n, self.money.w, 1.0, 1.0);
        if let Some(c) = &mut self.credit {
            mirror(&mut c.rho, c.p.n, c.w, 1.0, 1.0);
            c.temp.copy_from_slice(&self.money.temp);
            self.money.oil = Some(c.rho.clone());
        }
    }

    fn push_and_lend(&mut self, dt: f64) {
        if let Some(c) = &mut self.credit {
            push(&mut self.money, c, self.r.drag, dt);
            self.caution.fill(0.0);
            for f in self.firms.iter().filter(|f| {
                f.alive && self.r.warn_hype > 0.0 && f.hype > self.r.warn_hype
            }) {
                for &(k, g) in &f.cells {
                    self.caution[k] = self.caution[k].max(g);
                }
            }
            lend(c, &self.money.temp, &self.caution, &self.credit_eq, &self.r, dt);
        }
        self.sync_fields();
    }

    pub fn step(&mut self, limit: f64) -> f64 {
        self.sync_fields();
        let mut dt = limit.min(self.money.longest());
        if let Some(c) = &mut self.credit {
            dt = dt.min(c.longest());
        }
        // Second-order Strang splitting for interphase drag & lending around fluid transport.
        // Reaction runs once per balanced step so (volume - f.volume).max(0) does not rectify
        // mid-step transport/lending split offsets into spurious hype.
        self.push_and_lend(0.5 * dt);
        self.money.step_with_dt(dt);
        if let Some(c) = &mut self.credit {
            c.step_with_dt(dt);
        }
        self.sync_fields();
        self.push_and_lend(0.5 * dt);
        for i in 0..self.firms.len() {
            if self.firms[i].alive {
                self.react(i, dt);
            }
        }
        self.sync_fields();
        self.settle_offers();
        if self.firms.iter().zip(&self.companies).any(|(f, c)| !f.alive && c.depth != 0.0) {
            for (f, c) in self.firms.iter().zip(&mut self.companies) {
                if !f.alive {
                    c.depth = 0.0;
                }
            }
            self.apply();
        }
        dt
    }

    /// Put all money and credit at rest where the present depressions want them: no fluid at all.
    pub fn settle_at_once(&mut self, dt: f64) {
        for f in std::iter::once(&mut self.money).chain(self.credit.as_mut()) {
            f.rho = f.resting();
            f.mx.fill(0.0);
            f.my.fill(0.0);
            f.t += dt;
        }
        self.sync_fields();
        for i in 0..self.firms.len() {
            if self.firms[i].alive {
                self.react(i, dt);
            }
        }
    }

    pub fn run_to(&mut self, t: f64) {
        while self.money.t < t - 1e-12 {
            self.step(t - self.money.t);
        }
    }

    /// Volume rushing in makes hype, hype burns, the company heats, and may fail.
    fn react(&mut self, i: usize, dt: f64) {
        self.look(i);
        let (r, t, c) = (self.r, self.money.t, self.companies[i]);
        let f = &mut self.firms[i];
        let volume = if r.money_only_hype { f.money } else { f.money + f.credit };
        f.hype = f.hype * (-dt / r.fade_time).exp() + r.hype * (volume - f.volume).max(0.0);
        f.volume = volume;
        let (mut left, mut hot, before) = (dt, f.temp.max(1e-6), f.hype);
        while left > 0.0 && f.hype > 1e-12 {
            let rate = r.burn * (r.e * (1.0 - 1.0 / hot.max(1e-6))).min(12.0).exp();
            let d = left.min(0.05 / rate).min(0.02 / (r.heat * f.hype * rate));
            let burnt = f.hype * (1.0 - (-rate * d).exp());
            f.hype -= burnt;
            hot += r.heat * burnt;
            left -= d;
        }
        let rise = r.heat * (before - f.hype) * f.weight / f.square;
        for &(k, g) in &f.cells {
            self.money.temp[k] += rise * g;
        }
        f.temp = hot;
        if hot > HOT && !f.on_fire {
            f.on_fire = true;
            f.last_fire = t;
            self.fires.push(Event { t, firm: i, x: c.x, y: c.y });
        } else if hot < 1.3 {
            f.on_fire = false;
        }
        f.usual += (f.money - f.usual) * (1.0 - (-dt / r.memory).exp());
        if f.money < r.fail_below * f.usual {
            f.alive = false;
            self.failures.push(Event { t, firm: i, x: c.x, y: c.y });
        }
    }
}

/// Equal and opposite push between the two fluids, solved exactly over the step on interior cells.
fn push(a: &mut Fluid, b: &mut Fluid, drag: f64, dt: f64) {
    let n = a.p.n;
    for j in 0..n {
        for i in 0..n {
            let k = a.at(i, j);
            let (p, q) = (a.rho[k], b.rho[k]);
            let keep = (-drag * (p + q) * dt).exp();
            for (m, n_mom) in [(&mut a.mx[k], &mut b.mx[k]), (&mut a.my[k], &mut b.my[k])] {
                let both = *m + *n_mom;
                let mean = both / (p + q);
                *m = p * (mean + (*m / p - mean) * keep);
                *n_mom = both - *m;
            }
        }
    }
}

/// Lending pours credit in, repayment drains it. Where it is hot, lending stops and credit is called.
fn lend(c: &mut Fluid, temp: &[f64], caution: &[f64], eq: &[f64], r: &Rules, dt: f64) {
    let n = c.p.n;
    for j in 0..n {
        for i in 0..n {
            let k = c.at(i, j);
            let fear = if r.freeze { 1.0 / (1.0 + ((HOT - temp[k]) / 0.05).exp()) } else { 0.0 };
            let rate = 1.0 / r.repay_time + fear / r.call_time + caution[k] / r.warn_time;
            let keep = (-rate * dt).exp();
            let tgt = if r.equilibrium_lending { eq[k] } else { r.credit };
            c.rho[k] = c.rho[k] * keep
                + tgt * (1.0 - fear) * (1.0 - caution[k]) / r.repay_time * (1.0 - keep) / rate;
            c.mx[k] *= keep;
            c.my[k] *= keep;
        }
    }
}

//! Runs the experiments of docs/capital-fluid-model.md and writes one JSON file each.
//! Usage: capitalfluid <one|sweep|momentum|grid|economy|crunch|failure|release> <out.json>
use capitalfluid::{Company, Fluid, Params, Rng, disc};
use rayon::prelude::*;

fn arr<T: std::fmt::Display>(v: impl IntoIterator<Item = T>) -> String {
    format!("[{}]", v.into_iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))
}
fn sig(x: f64) -> String {
    if x == 0.0 { "0".into() } else { format!("{x:.6e}") }
}
fn sigs(v: &[f64]) -> String {
    arr(v.iter().map(|x| sig(*x)))
}
/// Capital maps are stored in thousandths.
fn map(f: &Fluid, m: usize) -> String {
    arr(f.coarse(&f.rho, m).iter().map(|x| (x * 1000.0).round() as i64))
}

const WATCH: f64 = 1.4;
const HERE: (f64, f64) = (4.0, 5.5);

fn single(depth: f64, heat: f64) -> [Company; 1] {
    [Company { x: HERE.0, y: HERE.1, depth, heat, size: 0.7 }]
}

/// One company, watched for `end` time units.
fn watch_one(p: Params, depth: f64, heat: f64, end: f64, frames: bool) -> String {
    let mut f = Fluid::new(p);
    f.set_companies(&single(depth, heat));
    let start = f.total();
    let base = f.capital_near(HERE.0, HERE.1, WATCH);
    let goal = disc(&f, &f.resting(), HERE.0, HERE.1, WATCH);
    let (mut near, mut wild, mut maps) = (vec![], vec![], vec![]);
    let steps = (end / 0.25).round() as usize;
    for s in 0..=steps {
        f.run_to(s as f64 * 0.25);
        near.push(f.capital_near(HERE.0, HERE.1, WATCH));
        wild.push(f.agitation());
        if frames && s % 2 == 0 {
            maps.push(map(&f, 32));
        }
    }
    format!(
        "{{\"credit\":{},\"depth\":{depth},\"heat\":{heat},\"gamma0\":{},\"n\":{},\"dt\":0.25,\"base\":{},\"goal\":{},\"total_start\":{},\"total_end\":{},\"near\":{},\"agitation\":{},\"frame_dt\":0.5,\"frames\":{}}}",
        p.credit, p.gamma0, p.n, sig(base), sig(goal), start, f.total(), sigs(&near), sigs(&wild), arr(maps)
    )
}

/// Time after which the company's capital stays within 5% of the change it had to make, for a fluid
/// that keeps a share `m` of its momentum.
fn settle_with(p: Params, end: f64, m: f64) -> String {
    let (p, c) = p.with_inertia(m);
    let mut f = Fluid::new(p);
    f.set_companies(&single(1.5, 0.0));
    let base = f.capital_near(HERE.0, HERE.1, WATCH);
    let goal = disc(&f, &f.resting(), HERE.0, HERE.1, WATCH);
    let (mut last, mut peak, mut s) = (0.0, 0.0f64, 0);
    while f.t < end * c {
        s += 1;
        f.run_to(s as f64 * 0.1 * c);
        let r = (f.capital_near(HERE.0, HERE.1, WATCH) - base) / (goal - base);
        peak = peak.max(r);
        if (r - 1.0).abs() > 0.05 {
            last = f.t / c;
        }
    }
    let settled = last < end - 5.0;
    format!(
        "{{\"inertia\":{m},\"credit\":{},\"gamma0\":{},\"n\":{},\"settle\":{},\"settled\":{settled},\"peak\":{}}}",
        p.credit, p.gamma0 / c, p.n, sig(last), sig(peak)
    )
}

const FIRMS: usize = 120;
const LEN: f64 = 24.0;
const CELLS: usize = 144;
/// Fortunes: mean depth, spread, and how long a run of luck lasts.
const FORTUNE: (f64, f64, f64) = (0.8, 0.4, 10.0);
const EVERY: f64 = 0.1;

struct Economy {
    f: Fluid,
    firms: Vec<Company>,
    luck: Vec<f64>,
    rng: Rng,
}

impl Economy {
    fn new(seed: u64, credit: f64) -> Self {
        let mut rng = Rng(seed.wrapping_mul(1_000_003) + 17);
        let mut firms: Vec<Company> = vec![];
        while firms.len() < FIRMS {
            let (x, y) = (1.0 + rng.uniform() * (LEN - 2.0), 1.0 + rng.uniform() * (LEN - 2.0));
            if firms.iter().all(|c| (c.x - x).hypot(c.y - y) > 1.4) {
                firms.push(Company { x, y, depth: 0.0, heat: 0.0, size: 0.6 });
            }
        }
        let luck = (0..FIRMS).map(|_| rng.normal()).collect();
        let f = Fluid::new(Params { n: CELLS, len: LEN, credit, ..Params::default() });
        let mut e = Economy { f, firms, luck, rng };
        e.apply();
        e.f.rho = e.f.resting();
        e
    }
    fn apply(&mut self) {
        for (c, l) in self.firms.iter_mut().zip(&self.luck) {
            c.depth = (FORTUNE.0 + FORTUNE.1 * l).max(0.0);
        }
        self.f.set_companies(&self.firms);
    }
    /// Fortunes drift, then capital reacts.
    fn advance(&mut self) {
        let keep = (-EVERY / FORTUNE.2).exp();
        let kick = (1.0 - keep * keep).sqrt();
        for l in self.luck.iter_mut() {
            *l = keep * *l + kick * self.rng.normal();
        }
        self.apply();
        let t = self.f.t;
        self.f.run_to(t + EVERY);
    }
}

fn economy(seed: u64, credit: f64) -> String {
    let mut e = Economy::new(seed, credit);
    let start = e.f.total();
    let (mut gap, mut wild, mut count) = (0.0, 0.0, 0.0);
    let mut picture = String::from("null");
    for s in 1..=800 {
        e.advance();
        if s > 200 {
            gap += e.f.misplaced();
            wild += e.f.agitation();
            count += 1.0;
        }
        if s == 400 && seed == 0 {
            picture = format!(
                "{{\"map\":{},\"x\":{},\"y\":{},\"depth\":{}}}",
                map(&e.f, 48),
                sigs(&e.firms.iter().map(|c| c.x).collect::<Vec<_>>()),
                sigs(&e.firms.iter().map(|c| c.y).collect::<Vec<_>>()),
                sigs(&e.firms.iter().map(|c| c.depth).collect::<Vec<_>>())
            );
        }
    }
    format!(
        "{{\"seed\":{seed},\"credit\":{credit},\"misplaced\":{},\"agitation\":{},\"drift\":{},\"picture\":{picture}}}",
        sig(gap / count), sig(wild / count), sig(e.f.total() / start - 1.0)
    )
}

/// The same economy and the same fortunes, with credit kept or withdrawn at t = 40.
fn crunch(seed: u64, before: f64, after: f64) -> String {
    let mut e = Economy::new(seed, before);
    let (mut gap, mut wild) = (vec![], vec![]);
    for s in 1..=800 {
        if s == 401 {
            e.f.p.credit = after;
        }
        e.advance();
        if s % 5 == 0 {
            gap.push(e.f.misplaced());
            wild.push(e.f.agitation());
        }
    }
    format!(
        "{{\"seed\":{seed},\"before\":{before},\"after\":{after},\"dt\":0.5,\"misplaced\":{},\"agitation\":{}}}",
        sigs(&gap), sigs(&wild)
    )
}

/// A big company with four neighbours, all at rest; the big one fails at t = 0.
fn failure(credit: f64) -> String {
    let near = [(7.6, 5.2), (5.3, 7.5), (2.5, 4.6), (4.9, 2.3)];
    let firm = |x, y, depth| Company { x, y, depth, heat: 0.0, size: 0.7 };
    let mut cs = vec![firm(5.0, 5.0, 2.0)];
    cs.extend(near.iter().map(|&(x, y)| firm(x, y, 0.8)));
    let mut f = Fluid::new(Params { credit, ..Params::default() });
    f.set_companies(&cs);
    f.rho = f.resting();
    cs[0].depth = 0.0;
    f.set_companies(&cs);
    let goal: Vec<f64> =
        near.iter().map(|&(x, y)| disc(&f, &f.resting(), x, y, WATCH)).collect();
    let (mut rows, mut big, mut maps) = (vec![vec![]; 4], vec![], vec![]);
    for s in 0..=160 {
        f.run_to(s as f64 * 0.25);
        big.push(f.capital_near(5.0, 5.0, WATCH));
        for (r, &(x, y)) in rows.iter_mut().zip(&near) {
            r.push(f.capital_near(x, y, WATCH));
        }
        if s % 2 == 0 {
            maps.push(map(&f, 32));
        }
    }
    format!(
        "{{\"credit\":{credit},\"dt\":0.25,\"goal\":{},\"big\":{},\"near\":{},\"frame_dt\":0.5,\"frames\":{}}}",
        sigs(&goal), sigs(&big), arr(rows.iter().map(|r| sigs(r))), arr(maps)
    )
}

/// No companies: 30% more capital on one side, let go. Amplitude of that slope over time.
fn release(credit: f64) -> String {
    let mut f = Fluid::new(Params { credit, n: 48, ..Params::default() });
    let k = std::f64::consts::PI / f.p.len;
    for j in 0..48 {
        for i in 0..48 {
            let c = f.at(i, j);
            f.rho[c] = 1.0 + 0.3 * (k * f.pos(i)).cos();
        }
    }
    let slope = |f: &Fluid| {
        let mut s = 0.0;
        for j in 0..48 {
            for i in 0..48 {
                s += f.rho[f.at(i, j)] * (k * f.pos(i)).cos();
            }
        }
        s
    };
    let start = slope(&f);
    let left: Vec<f64> = (0..=1200)
        .map(|s| {
            f.run_to(s as f64 * 0.1);
            slope(&f) / start
        })
        .collect();
    format!("{{\"credit\":{credit},\"dt\":0.1,\"left\":{}}}", sigs(&left))
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    assert!(a.len() == 3, "usage: capitalfluid <experiment> <out.json>");
    let d = Params::default();
    let credit = |c: f64| Params { credit: c, ..d };
    let coarse = |c: f64, g: f64, n: usize| Params { credit: c, gamma0: g, n, ..d };
    let rows: Vec<String> = match a[1].as_str() {
        "one" => {
            let mut jobs: Vec<(Params, f64, f64, bool)> =
                [0.0, 3.0, 30.0].iter().map(|&c| (credit(c), 1.5, 0.0, true)).collect();
            jobs.extend([(credit(3.0), 0.0, 1.5, false), (credit(3.0), 1.5, 1.5, false)]);
            jobs.into_par_iter().map(|(p, q, h, fr)| watch_one(p, q, h, 60.0, fr)).collect()
        }
        "sweep" => {
            let mut jobs = vec![];
            for g in [1.0, 2.0, 4.0] {
                for c in [0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 35.0, 60.0, 100.0] {
                    jobs.push(coarse(c, g, 48));
                }
            }
            jobs.into_par_iter().map(|p| settle_with(p, 250.0, 1.0)).collect()
        }
        // The same sweep with all, a tenth and a hundredth of the momentum.
        "momentum" => {
            let mut jobs = vec![];
            for (m, end) in [(0.01, 60.0), (0.1, 60.0), (1.0, 250.0)] {
                for c in [0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 35.0, 60.0, 100.0] {
                    jobs.push((coarse(c, 2.0, 48), end, m));
                }
            }
            jobs.into_par_iter().map(|(p, end, m)| settle_with(p, end, m)).collect()
        }
        "grid" => {
            let mut jobs = vec![];
            for n in [48, 72, 96] {
                for c in [0.0, 3.0, 30.0] {
                    jobs.push(coarse(c, 2.0, n));
                }
            }
            jobs.into_par_iter().map(|p| settle_with(p, 120.0, 1.0)).collect()
        }
        "economy" => {
            let mut jobs = vec![];
            for s in 0..5 {
                for c in [0.0, 1.0, 3.0, 10.0, 30.0, 100.0] {
                    jobs.push((s, c));
                }
            }
            jobs.into_par_iter().map(|(s, c)| economy(s, c)).collect()
        }
        "crunch" => {
            let mut jobs = vec![];
            for s in 100..108 {
                jobs.extend([(s, 10.0, 10.0), (s, 10.0, 0.0)]);
            }
            jobs.into_par_iter().map(|(s, b, z)| crunch(s, b, z)).collect()
        }
        "release" => [0.0, 3.0, 30.0].into_par_iter().map(release).collect(),
        "failure" => [0.0, 3.0, 10.0, 30.0, 100.0].into_par_iter().map(failure).collect(),
        other => panic!("unknown experiment {other}"),
    };
    std::fs::write(&a[2], format!("[{}]\n", rows.join(",\n"))).unwrap();
}

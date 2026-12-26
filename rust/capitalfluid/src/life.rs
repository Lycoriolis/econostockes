//! Companies whose fortunes grow and shrink for good (docs/growing-companies.md).
//!
//! One company stands for one industry. News changes what a company
//! deserves, and the change lasts. The fluid then brings the money, or fails to. News gets bigger when a
//! company is far from its usual money, above or below. Neighbours can share part of their news, and
//! everybody's news can get bigger in stormy times.
//! Money here is a share of the whole market: the market's own rise and fall is added afterwards. Some
//! companies follow the market more than others, so it also moves the shares.

use super::react::{Rules, TwoFluids};
use super::{Company, Params, Rng};

#[derive(Clone, Copy, Debug)]
pub struct Life {
    /// Usual size of a month's news, as a change in the log of the money deserved.
    pub news: f64,
    /// How much a big month makes the next months big too.
    pub burst: f64,
    /// How long that lasts: the share kept from one month to the next.
    pub lasting: f64,
    /// How much the size of news differs between companies (spread of its log).
    pub spread: f64,
    /// How fast news grows with the distance from usual money, and the most it can grow.
    pub nerves: f64,
    pub most: f64,
    /// How much companies differ in following the market (spread around 1).
    pub sway: f64,
    /// Share of the way back to an average company, each month.
    pub back: f64,
    /// Months that make up "usual".
    pub memory: f64,
    pub credit: f64,
    /// How long a month is on the fluid's own clock.
    pub pace: f64,
    /// Money goes where it is deserved at once: the twin without a fluid.
    pub instant: bool,
    /// Share of a company's news that it has in common with its neighbours, and how far that reaches.
    pub kin: f64,
    pub reach: f64,
    /// How much everybody's news grows in months when the whole market swings, or has just swung.
    pub storm: f64,
    /// Share of that which comes from the present month; the rest comes from the last year.
    pub now: f64,
    /// Storms the market does not show: their size, as the spread of the log of everybody's news.
    pub gust: f64,
    /// How rare very big news is: 6 gives fat tails, a large number a plain bell curve.
    pub thin: usize,
    /// Companies that share news are scattered over the map instead of being neighbours in the fluid.
    pub scattered: bool,
    /// Money draws a crowd: a company above its usual money pulls this much harder than it deserves, and one
    /// below pulls less. The crowd takes `fill` months to come, and leaves as the new level becomes usual.
    pub crowd: f64,
    pub fill: f64,
    /// Months a company keeps its way of following the market. 0: for ever.
    pub fickle: f64,
    /// After a boom. A company counts as risen (or fallen) by what its money's log changed over the last
    /// `YEARS_2` months, beyond `limit`. Each month it then loses `fade` of a rise beyond the limit, and `fear`
    /// of it for each whole log the market falls; and its news grows by `fright`, after a rise or a fall.
    pub limit: f64,
    pub fade: f64,
    pub fear: f64,
    pub fright: f64,
    /// Waves from outside, a price or a new technology: now and then one lifts a whole family of companies,
    /// then goes back. `wave` is their size, `swell` the months they take to build up.
    pub wave: f64,
    pub swell: f64,
    /// Part of the market's own rise that counts in a company's rise. 0: only its share. 1: all its money.
    /// A rise is then never counted for more than the rise of the share.
    pub seen: f64,
}

/// One slow, smooth, random movement per family: a random walk pulled back, then smoothed. Its spread is 1.
struct Waves {
    dice: Rng,
    keep: f64,
    rough: Vec<f64>,
    smooth: Vec<f64>,
}

impl Waves {
    fn new(seed: u64, swell: f64) -> Self {
        let zero = vec![0.0; FIRMS];
        Waves { dice: Rng(seed), keep: 1.0 - 1.0 / swell, rough: zero.clone(), smooth: zero }
    }

    /// How far each company is lifted this month, before `wave`. Only tall waves count: the square of what is
    /// above the usual level, nothing below it.
    fn next(&mut self, ties: &[Vec<f64>]) -> Vec<f64> {
        let e: Vec<f64> = (0..FIRMS).map(|_| self.dice.normal()).collect();
        let k = self.keep;
        let spread = (1.0 - k) * (1.0 + k * k).sqrt() / (1.0 - k * k);
        (0..FIRMS)
            .map(|i| {
                let push: f64 = ties[i].iter().zip(&e).map(|(w, e)| w * e).sum();
                self.rough[i] = k * self.rough[i] + (1.0 - k * k).sqrt() * push;
                self.smooth[i] = k * self.smooth[i] + (1.0 - k) * self.rough[i];
                (self.smooth[i] / spread).max(0.0).powi(2)
            })
            .collect()
    }
}

const YEARS_2: usize = 24;

pub const FIRMS: usize = 120;
pub const LEN: f64 = 24.0;
const SIZE: f64 = 0.6;
const APART: f64 = 1.4;
/// Months run before anything is recorded.
pub const WARM_UP: usize = 60;

/// Depths at which a lone company holds `exp(x)` times the money it holds with no dip.
struct Depths(Vec<f64>);

const STEP: f64 = 0.02;
const LOW: f64 = -4.0;

impl Depths {
    fn new() -> Self {
        // Log of the average of exp(depth g) around a company, weighted by g as in `TwoFluids::around`.
        let log_money = |depth: f64| {
            let (mut top, mut bottom) = (0.0, 0.0);
            for k in 0..600 {
                let r = (k as f64 + 0.5) * 0.005;
                let g = (-0.5 * r * r).exp();
                top += r * g * (depth * g).exp();
                bottom += r * g;
            }
            f64::ln(top / bottom)
        };
        let count = (-2.0 * LOW / STEP) as usize + 1;
        let find = |k: usize| {
            let (x, mut a, mut b) = (LOW + k as f64 * STEP, -400.0, 20.0);
            for _ in 0..50 {
                let m = 0.5 * (a + b);
                if log_money(m) < x { a = m } else { b = m }
            }
            0.5 * (a + b)
        };
        Depths((0..count).map(find).collect())
    }

    fn at(&self, x: f64) -> f64 {
        let k = ((x - LOW) / STEP).clamp(0.0, (self.0.len() - 1) as f64 - 1e-9);
        let (i, f) = (k as usize, k.fract());
        self.0[i] * (1.0 - f) + self.0[i + 1] * f
    }
}

/// Fortunes stay within these logs, so that a hill never empties a place completely.
pub const RANGE: (f64, f64) = (-1.5, 3.5);

/// Weights that turn one independent number per company into news shared by neighbours. The part common to
/// all companies is taken out, because it would move no share of the market. Each row has length 1.
fn neighbours(cs: &[Company], reach: f64) -> Vec<Vec<f64>> {
    let n = cs.len();
    let near = |a: &Company, b: &Company| (-0.5 * ((a.x - b.x).hypot(a.y - b.y) / reach).powi(2)).exp();
    let mut w: Vec<Vec<f64>> = cs.iter().map(|a| cs.iter().map(|b| near(a, b)).collect()).collect();
    let mean: Vec<f64> = (0..n).map(|j| w.iter().map(|r| r[j]).sum::<f64>() / n as f64).collect();
    for r in &mut w {
        r.iter_mut().zip(&mean).for_each(|(x, m)| *x -= m);
        let long = r.iter().map(|x| x * x).sum::<f64>().sqrt();
        r.iter_mut().for_each(|x| *x /= long);
    }
    w
}

/// Share of a storm of its own (`gust`) that is left the next month.
const LINGERS: f64 = 0.95;

/// How much bigger or smaller everybody's news is each month. The average square is 1.
fn weather(market: &[f64], l: &Life, dice: &mut Rng) -> Vec<f64> {
    let count = market.len().max(1) as f64;
    let mut past = market.iter().map(|x| x.abs()).sum::<f64>() / count;
    let mut gust = if l.gust > 0.0 { dice.normal() } else { 0.0 };
    let mut w: Vec<f64> = (market.iter())
        .map(|x| {
            let swing = l.now * x.abs() + (1.0 - l.now) * past;
            past += (x.abs() - past) / 12.0;
            let own = (l.gust * gust).exp();
            if l.gust > 0.0 {
                gust = LINGERS * gust + (1.0 - LINGERS * LINGERS).sqrt() * dice.normal();
            }
            if l.storm > 0.0 { swing.powf(l.storm) * own } else { own }
        })
        .collect();
    let size = (w.iter().map(|x| x * x).sum::<f64>() / count).sqrt();
    if size > 0.0 {
        w.iter_mut().for_each(|x| *x /= size);
    }
    w
}

/// Money around every company, for each month of `market`, the changes in the log of the whole market.
pub fn live(seed: u64, market: &[f64], n: usize, l: Life) -> Vec<Vec<f64>> {
    let months = market.len();
    let mut rng = Rng(seed.wrapping_mul(1_000_003) + 37);
    let depths = Depths::new();
    let mut fortune: Vec<f64> = vec![];
    let mut cs: Vec<Company> = vec![];
    while cs.len() < FIRMS {
        let (x, y) = (1.0 + rng.uniform() * (LEN - 2.0), 1.0 + rng.uniform() * (LEN - 2.0));
        if cs.iter().all(|c| (c.x - x).hypot(c.y - y) > APART) {
            fortune.push(0.3 * rng.normal());
            let depth = depths.at(fortune[cs.len()]);
            cs.push(Company { x, y, depth, heat: 0.0, size: SIZE });
        }
    }
    let r = Rules { credit: l.credit, equilibrium_lending: true, fail_below: 0.0, ..Rules::default() };
    let mut s = TwoFluids::new(Params { n, len: LEN, ..Params::default() }, r, cs);
    let mut usual: Vec<f64> = s.firms.iter().map(|f| f.money.ln()).collect();
    let mut wild = vec![1.0f64; FIRMS];
    let own: Vec<f64> = (0..FIRMS).map(|_| (l.spread * rng.normal()).exp()).collect();
    let mut follow: Vec<f64> = (0..FIRMS).map(|_| l.sway * rng.normal()).collect();
    let mut crowd = vec![0.0f64; FIRMS];
    let mut taste = Rng(seed.wrapping_mul(11_000_027) + 17);
    let mut out = vec![Vec::with_capacity(months); FIRMS];
    let after = l.fade > 0.0 || l.fear > 0.0 || l.fright > 0.0;
    let mut past: Vec<[f64; YEARS_2]> = usual.iter().map(|&m| [m; YEARS_2]).collect();
    let keep = l.lasting - l.burst;
    // Shared news has its own dice, so that without it nothing changes.
    let mut dice = Rng(seed.wrapping_mul(7_000_003) + 91);
    let ties = if l.kin > 0.0 || l.wave > 0.0 {
        // Places were drawn at random, so lending each company the next one's place scatters families.
        let mut family = s.companies.clone();
        family.rotate_left(l.scattered as usize);
        neighbours(&family, l.reach)
    } else {
        vec![]
    };
    // Change of the log of the market over the two years before each month.
    let two_years: Vec<f64> = (0..months).map(|t| market[t.saturating_sub(YEARS_2)..t].iter().sum()).collect();
    let weather = weather(market, &l, &mut Rng(seed.wrapping_mul(9_000_011) + 53));
    let mut waves = Waves::new(seed.wrapping_mul(13_000_027) + 29, l.swell.max(1.0));
    let mut lift = vec![0.0f64; FIRMS];
    if l.wave > 0.0 {
        (0..10 * l.swell as usize).for_each(|_| lift = waves.next(&ties));
    }
    for month in 1..=WARM_UP + months {
        if l.wave > 0.0 {
            lift = waves.next(&ties);
        }
        let shared: Vec<f64> = if l.kin > 0.0 {
            let e: Vec<f64> = (0..FIRMS).map(|_| dice.normal()).collect();
            ties.iter().map(|r| r.iter().zip(&e).map(|(w, e)| w * e).sum()).collect()
        } else {
            vec![]
        };
        let storm = if month > WARM_UP { weather[month - WARM_UP - 1] } else { 1.0 };
        for i in 0..FIRMS {
            let grown = (l.nerves * (s.firms[i].money.ln() - usual[i]).abs()).exp().min(l.most);
            // News with fat tails: a normal over the root of an average of a few squares (Student).
            let mut z = rng.normal();
            if l.kin > 0.0 {
                z = (1.0 - l.kin).sqrt() * z + l.kin.sqrt() * shared[i];
            }
            let few = l.thin as f64;
            let squares: f64 = (0..l.thin).map(|_| rng.normal().powi(2)).sum::<f64>() / few;
            let z = z / squares.sqrt() * ((few - 2.0) / few).sqrt();
            let mut size = l.news * own[i] * wild[i].sqrt().min(6.0) * grown * storm;
            let mut lost = 0.0;
            if after {
                let (now, slot) = (s.firms[i].money.ln(), month % YEARS_2);
                let change = now - past[i][slot];
                past[i][slot] = now;
                let falling = if month > WARM_UP { (-market[month - WARM_UP - 1]).max(0.0) } else { 0.0 };
                let tide = if month > WARM_UP { two_years[month - WARM_UP - 1] } else { 0.0 };
                let risen = (change + l.seen * tide - l.limit).min(change).max(0.0);
                lost = risen * (l.fade + l.fear * falling);
                size *= (l.fright * risen.max(-change - l.limit)).exp().min(l.most);
            }
            let tide = if month > WARM_UP { follow[i] * market[month - WARM_UP - 1] } else { 0.0 };
            wild[i] = 1.0 - l.burst - keep + l.burst * wild[i] * z * z + keep * wild[i];
            let next = fortune[i] * (1.0 - l.back) + size * z - 0.5 * size * size + tide - lost;
            fortune[i] = next.clamp(RANGE.0, RANGE.1);
            if l.crowd > 0.0 {
                crowd[i] += (l.crowd * (s.firms[i].money.ln() - usual[i]) - crowd[i]) / l.fill;
            }
            if l.fickle > 0.0 {
                let kept = 1.0 - 1.0 / l.fickle;
                follow[i] = kept * follow[i] + (1.0 - kept * kept).sqrt() * l.sway * taste.normal();
            }
            s.companies[i].depth = depths.at((fortune[i] + crowd[i] + l.wave * lift[i]).clamp(RANGE.0, RANGE.1));
        }
        s.apply();
        if l.instant { s.settle_at_once(l.pace) } else { s.run_to(month as f64 * l.pace) }
        for (i, f) in s.firms.iter().enumerate() {
            usual[i] += (f.money.ln() - usual[i]) / l.memory;
            if month > WARM_UP {
                out[i].push(f.money);
            }
        }
    }
    out
}

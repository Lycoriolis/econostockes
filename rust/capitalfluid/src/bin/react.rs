//! The runs of docs/company-reactions-design.md and docs/real-life-booms.md. They were made with fire
//! (hype 1) unless they say otherwise; the standard model no longer has it.
//! Usage: react <one|grid|control|refine|economy|warn|freeze|hype|less|prevent|prevent_one|film|chance|oil|light|light_fine|light_calm|light_long|booms> <out.json> [seed]
use capitalfluid::react::{Event, Rules, TwoFluids};
use capitalfluid::{Company, Params, Rng};
use rayon::prelude::*;

fn arr<T: std::fmt::Display>(v: impl IntoIterator<Item = T>) -> String {
    format!("[{}]", v.into_iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))
}
fn num(x: f64) -> String {
    if x == 0.0 { "0".into() } else { format!("{x:.4e}") }
}
fn nums(v: impl IntoIterator<Item = f64>) -> String {
    arr(v.into_iter().map(num))
}
fn events(v: &[Event]) -> String {
    arr(v.iter().map(|e| format!("[{:.3},{},{:.3},{:.3}]", e.t, e.firm, e.x, e.y)))
}

/// Prevention settings: hype level, call time.
const SETTINGS: [(f64, f64); 6] =
    [(0.1, 1.0), (0.2, 1.0), (0.4, 1.0), (0.1, 0.25), (0.2, 0.25), (0.4, 0.25)];
const CREDIT: [f64; 7] = [0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0];

/// One company, left alone for `calm` time units, then given `news`, then watched for 40 more.
fn one(credit: f64, hype: f64, n: usize, news: f64, calm: usize, repay_time: f64) -> String {
    one_with(Rules { credit, hype, repay_time, ..Rules::default() }, n, news, calm)
}

fn one_with(r: Rules, n: usize, news: f64, calm: usize) -> String {
    let r = Rules { fail_below: 0.0, ..r };
    let (credit, hype, repay_time) = (r.credit, r.hype, r.repay_time);
    let firm = Company { x: 5.0, y: 5.0, depth: 1.0, heat: 0.0, size: 0.6 };
    let mut s = TwoFluids::new(Params { n, ..Params::default() }, r, vec![firm]);
    let mut rows = vec![vec![]; 4];
    for k in 0..=(calm + 40) * 10 {
        s.run_to(k as f64 * 0.1);
        if k == calm * 10 {
            s.companies[0].depth += news;
            s.apply();
        }
        let f = &s.firms[0];
        for (row, x) in rows.iter_mut().zip([f.money, f.temp, f.credit, f.hype]) {
            row.push(x);
        }
    }
    let warn = (r.warn_hype, r.warn_time);
    let flags = (r.equilibrium_lending, r.money_only_hype);
    let r = rows.into_iter().map(nums).collect::<Vec<_>>();
    format!(
        "{{\"warn_hype\":{},\"warn_time\":{},\"credit\":{credit},\"hype_per_volume\":{hype},\"eq_lending\":{},\"money_only_hype\":{},\"n\":{n},\"news\":{news},\"calm\":{calm},\"repay_time\":{repay_time},\"dt\":0.1,\"fires\":{},\"money\":{},\"temp\":{},\"credit_near\":{},\"hype\":{}}}",
        warn.0, warn.1, flags.0, flags.1, nums(s.fires.iter().map(|e| e.t)), r[0], r[1], r[2], r[3]
    )
}

const FIRMS: usize = 120;
const LEN: f64 = 24.0;
/// Cells a side: the same cell size as 48 on the one-company map.
const CELLS: usize = 115;
const APART: f64 = 1.4;
const TICK: f64 = 0.1;
/// News: mean depth, spread, average time between news.
const FORTUNE: (f64, f64, f64) = (0.8, 0.4, 10.0);
const REBIRTH: f64 = 10.0;
const END: f64 = 120.0;

/// 120 companies whose fortunes change by sudden news. The news is the same for a given seed.
fn economy(seed: u64, r: Rules, n: usize, detail: bool) -> String {
    economy_geom(seed, r, n, LEN, 0.6, APART, detail, END, |_, _| {})
}

/// The same, showing the state to `see` every tick.
fn economy_seen(
    seed: u64,
    r: Rules,
    n: usize,
    detail: bool,
    see: impl FnMut(usize, &TwoFluids),
) -> String {
    economy_geom(seed, r, n, LEN, 0.6, APART, detail, END, see)
}

fn economy_geom(
    seed: u64,
    r: Rules,
    n: usize,
    len: f64,
    size: f64,
    apart: f64,
    detail: bool,
    end: f64,
    mut see: impl FnMut(usize, &TwoFluids),
) -> String {
    let mut rng = Rng(seed.wrapping_mul(1_000_003) + 29);
    let mut births = Rng(seed.wrapping_mul(7_000_003) + 31);
    let depth = |z: f64| (FORTUNE.0 + FORTUNE.1 * z).max(0.0);
    let spot = |g: &mut Rng| (1.0 + g.uniform() * (len - 2.0), 1.0 + g.uniform() * (len - 2.0));
    let mut cs: Vec<Company> = vec![];
    while cs.len() < FIRMS {
        let (x, y) = spot(&mut rng);
        if cs.iter().all(|c| (c.x - x).hypot(c.y - y) > apart) {
            cs.push(Company { x, y, depth: depth(rng.normal()), heat: 0.0, size });
        }
    }
    // `c` is how much faster the solver's clock runs than the economy's.
    let (p, c) = Params { n, len, ..Params::default() }.with_inertia(r.inertia);
    let mut s = TwoFluids::new(p, r.on_clock(c), cs);
    let start = s.money.total();
    let news = 1.0 - (-TICK / FORTUNE.2).exp();
    let mut died = vec![f64::NAN; FIRMS];
    let (mut gap, mut wild, mut alive, mut hot) = (vec![], vec![], vec![], vec![]);
    let (mut level, mut output) = (vec![], vec![]);
    let mut table = vec![vec![]; 8];
    for k in 1..=(end / TICK).round() as usize {
        let (mut moved, mut told) = (false, vec![]);
        for i in 0..FIRMS {
            let (u, z) = (rng.uniform(), rng.normal());
            if s.firms[i].alive && u < news {
                told.push((i, depth(z)));
            } else if !s.firms[i].alive {
                if died[i].is_nan() {
                    died[i] = s.money.t / c;
                }
                if s.money.t / c - died[i] >= REBIRTH {
                    let (x, y) = spot(&mut births);
                    let free = (0..FIRMS).all(|j| {
                        !s.firms[j].alive
                            || (s.companies[j].x - x).hypot(s.companies[j].y - y) > apart
                    });
                    let h = s.money.dx();
                    let calm = s.money.temp[s.money.at((x / h) as usize, (y / h) as usize)] < 1.1;
                    if free && calm {
                        s.companies[i] = Company { x, y, depth: 0.0, ..s.companies[i] };
                        s.settle_in(i);
                        died[i] = f64::NAN;
                        moved = true;
                    }
                }
            }
        }
        if moved {
            s.apply();
        }
        if !told.is_empty() {
            s.news(&told);
        }
        s.run_to(k as f64 * TICK * c);
        see(k, &s);
        if k % 5 == 0 {
            gap.push(s.money.misplaced());
            wild.push(s.money.agitation() * c);
            level.push(s.credit.as_ref().map_or(0.0, |c| c.total() / (len * len)));
            let up = s.firms.iter().filter(|f| f.alive);
            alive.push(up.clone().count() as f64);
            hot.push(up.filter(|f| f.on_fire).count() as f64);
            let rest = s.money.resting();
            output.push(
                (0..FIRMS)
                    .filter(|&i| s.firms[i].alive)
                    .map(|i| s.solid(i) * s.firms[i].money.min(s.around(i, &rest)))
                    .sum::<f64>()
                    / FIRMS as f64,
            );
            if detail {
                for (i, f) in s.firms.iter().enumerate() {
                    let c = s.companies[i];
                    let by = (s.companies.iter().zip(&s.firms).enumerate())
                        .filter(|&(j, (o, g))| {
                            j != i && g.alive && (o.x - c.x).hypot(o.y - c.y) < 2.5
                        })
                        .fold((0.0, 0.0), |a, (_, (_, g))| (a.0 + g.temp, a.1 + 1.0));
                    let nearby = if by.1 > 0.0 { by.0 / by.1 } else { 1.0 };
                    let live = f64::from(f.alive);
                    let gap = s.around(i, &rest) - f.money;
                    for (row, x) in table
                        .iter_mut()
                        .zip([live, f.money, f.temp, f.credit, f.hype, c.depth, nearby, gap])
                    {
                        row.push(x);
                    }
                }
            }
        }
    }
    let t = table.into_iter().map(nums).collect::<Vec<_>>();
    let chances = arr(s.chances.iter().map(|o| {
        let (start, end) = (o.start / c, o.end / c);
        format!("[{start:.3},{end:.3},{},{:.4},{}]", o.firm, o.rise, u8::from(o.seized))
    }));
    for e in s.fires.iter_mut().chain(&mut s.failures) {
        e.t /= c;
    }
    format!(
        "{{\"inertia\":{},\"window\":{},\"output\":{},\"chances\":{chances},\"warn_hype\":{},\"warn_time\":{},\"credit_present\":{},\"seed\":{seed},\"credit\":{},\"hype_per_volume\":{},\"eq_lending\":{},\"money_only_hype\":{},\"size\":{size},\"apart\":{apart},\"len\":{len},\"freeze\":{},\"n\":{n},\"firms\":{FIRMS},\"end\":{end},\"dt\":0.5,\"drift\":{},\"fires\":{},\"failures\":{},\"misplaced\":{},\"agitation\":{},\"alive\":{},\"on_fire\":{},\"table\":{{\"alive\":{},\"money\":{},\"temp\":{},\"credit\":{},\"hype\":{},\"depth\":{},\"nearby\":{},\"gap\":{}}}}}",
        r.inertia, r.window, nums(output), r.warn_hype, r.warn_time, nums(level), r.credit, r.hype, r.equilibrium_lending, r.money_only_hype, r.freeze, num(s.money.total() / start - 1.0), events(&s.fires),
        events(&s.failures), nums(gap), nums(wild), nums(alive), nums(hot), t[0], t[1], t[2], t[3],
        t[4], t[5], t[6], t[7]
    )
}

/// One economy as a picture: money on a coarser map (1000 = average), and which companies burn.
fn film(seed: u64, r: Rules, m: usize, from: f64, to: f64) -> String {
    let (mut maps, mut burning, mut people) = (vec![], vec![], vec![]);
    economy_seen(seed, r, CELLS, false, |k, s| {
        let t = k as f64 * TICK;
        if k % 5 != 0 || t < from - 1e-9 || t > to + 1e-9 {
            return;
        }
        // Money in each coarse cell, sharing out the fine cells that straddle two of them.
        let part = |i: usize, a: usize| -> f64 {
            let (lo, hi) = (i as f64 / CELLS as f64, (i + 1) as f64 / CELLS as f64);
            let (b, c) = (a as f64 / m as f64, (a + 1) as f64 / m as f64);
            (hi.min(c) - lo.max(b)).max(0.0) * m as f64
        };
        let mean = s.money.total() / (LEN * LEN);
        let map = (0..m * m).map(|q| {
            let near = |a: usize| (a * CELLS / m)..((a + 1) * CELLS).div_ceil(m).min(CELLS);
            let (y, x) = (q / m, q % m);
            let sum: f64 = near(y)
                .flat_map(|b| near(x).map(move |c| (b, c)))
                .map(|(b, c)| part(b, y) * part(c, x) * s.money.rho[s.money.at(c, b)])
                .sum();
            (1000.0 * sum / mean).round()
        });
        maps.push(arr(map));
        let firms = || s.firms.iter().zip(&s.companies).filter(|(f, _)| f.alive);
        let spots = || {
            arr(firms()
                .filter(|(f, _)| f.on_fire)
                .map(|(_, c)| format!("[{:.3},{:.3}]", c.x / LEN, c.y / LEN)))
        };
        burning.push(spots());
        people.push(firms().count());
    });
    format!(
        "{{\"seed\":{seed},\"credit\":{},\"warn_hype\":{},\"cells\":{m},\"from\":{from},\"dt\":0.5,\"alive\":{},\"burning\":{},\"maps\":{}}}",
        r.credit, r.warn_hype, arr(people), arr(burning), arr(maps)
    )
}

/// How long the runs for `booms` last.
const LONG: f64 = 220.0;

/// Money around every company at each tick, in thousandths (0 = no company there).
fn history(seed: u64, r: Rules) -> String {
    let mut money: Vec<Vec<i64>> = vec![vec![]; FIRMS];
    economy_geom(seed, r, CELLS, LEN, 0.6, APART, false, LONG, |_, s| {
        for (row, f) in money.iter_mut().zip(&s.firms) {
            row.push(if f.alive { (f.money * 1000.0).round().max(1.0) as i64 } else { 0 });
        }
    });
    format!(
        "{{\"seed\":{seed},\"credit\":{},\"hype\":{},\"dt\":{TICK},\"money\":{}}}",
        r.credit, r.hype, arr(money.into_iter().map(arr))
    )
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    assert!(a.len() >= 3, "usage: react <experiment> <out.json> [seed]");
    let seed: u64 = a.get(3).map_or(0, |s| s.parse().unwrap());
    let base = Rules { hype: 1.0, ..Rules::default() };
    let cross = |xs: &[f64], ys: &[f64]| -> Vec<(f64, f64)> {
        xs.iter().flat_map(|&x| ys.iter().map(move |&y| (x, y))).collect()
    };
    let started = std::time::Instant::now();
    let rows: Vec<String> = match a[1].as_str() {
        "one" => CREDIT.into_par_iter().map(|c| one(c, 1.0, 96, 0.5, 40, 10.0)).collect(),
        "grid" => cross(&CREDIT, &[0.25, 0.5, 1.0, 2.0, 4.0, 8.0])
            .into_par_iter().map(|(c, h)| one(c, h, 48, 0.5, 40, 10.0)).collect(),
        "refine" => cross(&[1.0, 4.0], &[48.0, 72.0, 96.0])
            .into_par_iter().map(|(c, n)| one(c, 1.0, n as usize, 0.5, 40, 10.0)).collect(),
        "control" => cross(&[0.0, 0.5, 1e9], &[0.0, 2.0, 4.0, 8.0, 16.0])
            .into_par_iter()
            .map(|(kind, c)| {
                let (news, repay) = if kind > 1.0 { (0.5, 1e9) } else { (kind, 10.0) };
                one(c, 1.0, 48, news, 40, repay)
            })
            .collect(),
        // One seed per file, so an interrupted batch keeps what it finished.
        "economy" => CREDIT
            .into_par_iter()
            .map(|credit| economy(seed, Rules { credit, ..base }, CELLS, true))
            .collect(),
        "warn" => [1.0, 2.0, 4.0, 8.0]
            .into_par_iter()
            .map(|credit| economy(seed, Rules { credit, ..base }, CELLS, true))
            .collect(),
        "prevent_one" => cross(&[2.0, 4.0, 8.0], &[0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
            .into_par_iter()
            .map(|(credit, v)| {
                let (warn_hype, warn_time) =
                    if v == 0.0 { (0.0, 1.0) } else { SETTINGS[v as usize - 1] };
                one_with(Rules { credit, warn_hype, warn_time, ..base }, 48, 0.5, 40)
            })
            .collect(),
        // For the blog: the same companies and news without credit and with it.
        "film" => [0.0, 2.0]
            .into_par_iter()
            .map(|credit| film(seed, Rules { credit, ..base }, 40, 20.0, 60.0))
            .collect(),
        "less" => [0.0, 0.5, 1.0, 2.0, 4.0]
            .into_par_iter()
            .map(|credit| economy(seed, Rules { credit, ..base }, CELLS, true))
            .collect(),
        "prevent" => {
            // All settings, or only the one named after the seed.
            let one: Option<usize> = a.get(4).map(|s| s.parse().unwrap());
            let jobs: Vec<_> = [2.0, 4.0]
                .iter()
                .flat_map(|&c| (0..6).filter(move |&k| one.is_none_or(|o| o == k)).map(move |k| (c, k)))
                .collect();
            jobs.into_par_iter()
                .map(|(credit, k)| {
                    let (warn_hype, warn_time) = SETTINGS[k];
                    economy(seed, Rules { credit, warn_hype, warn_time, ..base }, CELLS, true)
                })
                .collect()
        }
        // Chances that close: credit without prevention, then with it.
        "chance" => cross(&[1.5, 1.0, 3.0], &[0.0, 0.5, 1.0, 2.0, 4.0, -2.0, -4.0])
            .into_par_iter()
            .map(|(window, c)| {
                let warn_hype = if c < 0.0 { 0.2 } else { 0.0 };
                let r = Rules { credit: c.abs(), window, warn_hype, ..base };
                economy(seed, r, CELLS, false)
            })
            .collect(),
        // Credit as pure oil: only real money makes hype. (window, credit, hype, even lending)
        "oil" => {
            let mut jobs: Vec<(f64, f64, f64, bool)> = vec![];
            for (window, credit) in cross(&[1.5, 1.0, 3.0], &[16.0, 8.0, 4.0, 2.0, 1.0, 0.5, 0.0]) {
                jobs.push((window, credit, 1.0, false));
            }
            jobs.extend(cross(&[1.5, 1.0], &[1.0, 4.0]).into_iter().map(|(w, c)| (w, c, 1.0, true)));
            jobs.extend([0.0, 1.0, 4.0, 16.0].map(|c| (1.0, c, 4.0, false)));
            jobs.into_par_iter()
                .map(|(window, credit, hype, even)| {
                    let r = Rules {
                        window,
                        credit,
                        hype,
                        equilibrium_lending: !even,
                        money_only_hype: true,
                        ..base
                    };
                    economy(seed, r, CELLS, false)
                })
                .collect()
        }
        // Pure oil again, with a tenth of the momentum. (credit, hype)
        "light" => [(0.0, 1.0), (1.0, 1.0), (4.0, 1.0), (16.0, 1.0), (0.0, 4.0), (1.0, 4.0), (4.0, 4.0)]
            .into_par_iter()
            .map(|(credit, hype)| {
                let r = Rules {
                    window: 1.0,
                    credit,
                    hype,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    inertia: 0.1,
                    ..base
                };
                economy(seed, r, CELLS, false)
            })
            .collect(),
        // Follow-ups to `light`: a finer grid, no hype at all, and chances that last.
        "light_fine" | "light_calm" | "light_long" => {
            let (window, hype, n, credits, inertias): (f64, f64, usize, &[f64], &[f64]) =
                match a[1].as_str() {
                    "light_fine" => (1.0, 1.0, CELLS * 3 / 2, &[0.0, 1.0, 4.0], &[0.1, 1.0]),
                    "light_calm" => (1.0, 0.0, CELLS, &[1.0, 4.0, 16.0], &[0.1, 1.0]),
                    _ => (3.0, 1.0, CELLS, &[0.0, 2.0], &[0.1]),
                };
            cross(inertias, credits)
                .into_par_iter()
                .map(|(inertia, credit)| {
                    let r = Rules {
                        window,
                        credit,
                        hype,
                        equilibrium_lending: true,
                        money_only_hype: true,
                        inertia,
                        ..base
                    };
                    economy(seed, r, n, false)
                })
                .collect()
        }
        // Do booms and crashes look like real ones? docs/real-life-booms.md
        "booms" => cross(&[0.0, 1.0, 2.0, 4.0], &[0.0, 1.0, 2.0, 4.0])
            .into_par_iter()
            .map(|(credit, hype)| {
                let r = Rules {
                    credit,
                    hype,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    ..base
                };
                history(seed, r)
            })
            .collect(),
        "freeze" => [2.0, 4.0, 8.0]
            .into_par_iter()
            .map(|credit| economy(seed, Rules { credit, freeze: false, ..base }, CELLS, false))
            .collect(),
        "hype" => cross(&[0.5, 2.0], &[0.0, 1.0, 4.0])
            .into_par_iter()
            .map(|(hype, credit)| economy(seed, Rules { credit, hype, ..base }, CELLS, false))
            .collect(),
        // Post-review ablations: equilibrium lending, money-only hype, non-overlapping firms, refinement.
        "audit_one" => {
            let mut jobs = vec![];
            for &credit in &[0.0, 1.0, 2.0, 4.0, 8.0, 16.0] {
                for &news in &[0.0, 0.5] {
                    jobs.push((Rules { credit, ..base }, news));
                    jobs.push((Rules { credit, equilibrium_lending: true, ..base }, news));
                }
                for &hype in &[1.0, 2.0, 4.0, 8.0] {
                    jobs.push((
                        Rules {
                            credit,
                            hype,
                            equilibrium_lending: true,
                            money_only_hype: true,
                            ..base
                        },
                        0.5,
                    ));
                }
            }
            jobs.into_par_iter().map(|(r, news)| one_with(r, 48, news, 40)).collect()
        }
        "audit_economy" => {
            let jobs = vec![
                Rules { credit: 0.0, ..base },
                Rules { credit: 1.0, ..base },
                Rules { credit: 2.0, ..base },
                Rules { credit: 4.0, ..base },
                Rules { credit: 1.0, equilibrium_lending: true, ..base },
                Rules { credit: 2.0, equilibrium_lending: true, ..base },
                Rules { credit: 4.0, equilibrium_lending: true, ..base },
                Rules {
                    credit: 2.0,
                    hype: 1.0,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    ..base
                },
                Rules {
                    credit: 4.0,
                    hype: 1.0,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    ..base
                },
                Rules {
                    credit: 0.0,
                    hype: 4.0,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    ..base
                },
                Rules {
                    credit: 2.0,
                    hype: 4.0,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    ..base
                },
                Rules {
                    credit: 4.0,
                    hype: 4.0,
                    equilibrium_lending: true,
                    money_only_hype: true,
                    ..base
                },
            ];
            jobs.into_par_iter().map(|r| economy(seed, r, CELLS, false)).collect()
        }
        "audit_refine" => [CELLS, 172]
            .into_par_iter()
            .map(|n| economy(seed, Rules { credit: 2.0, ..base }, n, false))
            .collect(),
        // Zero kernel overlap: 2 * (3 * 0.32) = 1.92 < 2.0 spacing; neighbors in [2.0, 2.5] still tested.
        "audit_no_overlap" => [(1.0, false), (2.0, false), (4.0, false), (2.0, true), (4.0, true)]
            .into_par_iter()
            .map(|(credit, eq)| {
                let r = Rules { credit, equilibrium_lending: eq, ..base };
                economy_geom(seed, r, 192, 32.0, 0.32, 2.0, false, END, |_, _| {})
            })
            .collect(),
        // Extra high-credit points for prevention.py so credit = 4 fair opponent is interpolated, not clamped.
        "audit_less_high" => [6.0, 8.0]
            .into_par_iter()
            .map(|credit| economy(seed, Rules { credit, ..base }, CELLS, true))
            .collect(),
        other => panic!("unknown experiment {other}"),
    };
    std::fs::write(&a[2], format!("[{}]\n", rows.join(",\n"))).unwrap();
    println!("{} {} runs in {:.0?}", a[1], rows.len(), started.elapsed());
}

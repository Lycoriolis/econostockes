//! Checks for growing companies (docs/growing-companies.md).
use capitalfluid::life::{FIRMS, Life, live};

const PLAIN: Life = Life {
    news: 0.03, burst: 0.1, lasting: 0.95, spread: 0.2, nerves: 2.0, most: 3.0, sway: 0.0, back: 0.01,
    memory: 48.0, credit: 2.0, pace: 1.0, instant: true, kin: 0.0, reach: 3.0, storm: 0.0,
    now: 0.5, gust: 0.0, thin: 6, scattered: false, crowd: 0.0, fill: 12.0, fickle: 0.0,
    limit: 0.0, fade: 0.0, fear: 0.0, fright: 0.0, wave: 0.0, swell: 12.0, seen: 0.0,
};

/// Size of the monthly changes in the log of money.
fn swing(money: &[Vec<f64>]) -> f64 {
    let all: Vec<f64> =
        money.iter().flat_map(|m| m.windows(2).map(|w| (w[1] / w[0]).ln().powi(2))).collect();
    (all.iter().sum::<f64>() / all.len() as f64).sqrt()
}

#[test]
fn the_same_seed_gives_the_same_economy() {
    let run = |seed| live(seed, &[0.0; 12], 48, PLAIN);
    let (a, b, c) = (run(1), run(1), run(2));
    assert!(a == b && a != c && a.len() == FIRMS && a[0].len() == 12);
}

/// With steady news and no fluid, money moves by about the size of the news.
#[test]
fn money_moves_as_much_as_the_news_says() {
    let quiet = Life { nerves: 0.0, burst: 0.0, lasting: 0.0, spread: 0.0, back: 0.0, ..PLAIN };
    let got = swing(&live(3, &[0.0; 120], 80, quiet));
    assert!((got / 0.03 - 1.0).abs() < 0.1, "{got}");
}

#[test]
fn being_far_from_usual_makes_bigger_swings() {
    let run = |nerves| swing(&live(4, &[0.0; 120], 48, Life { nerves, ..PLAIN }));
    assert!(run(3.0) > 1.1 * run(0.0));
}

/// The fluid makes money late, and credit makes it less late.
#[test]
fn credit_lets_money_follow_the_news() {
    let run = |instant, credit| swing(&live(5, &[0.0; 24], 48, Life { instant, credit, nerves: 0.0, ..PLAIN }));
    let (none, some, at_once) = (run(false, 0.0), run(false, 2.0), run(true, 0.0));
    assert!(none < 0.8 * some && some < at_once, "{none} {some} {at_once}");
}

/// A rising market draws money to the companies that follow it most, and the total stays the same.
#[test]
fn the_market_moves_shares_not_the_total() {
    let still = Life { news: 0.0, back: 0.0, sway: 0.3, ..PLAIN };
    let money = live(6, &[0.05; 6], 48, still);
    let moved: Vec<f64> = money.iter().map(|m| (m[5] / m[0]).ln()).collect();
    assert!(moved.iter().any(|x| *x > 0.02) && moved.iter().any(|x| *x < -0.02), "{moved:?}");
}

fn together(a: &[f64], b: &[f64]) -> f64 {
    let n = a.len() as f64;
    let (ma, mb) = (a.iter().sum::<f64>() / n, b.iter().sum::<f64>() / n);
    let c = |x: &[f64], mx: f64, y: &[f64], my: f64| x.iter().zip(y).map(|(x, y)| (x - mx) * (y - my)).sum::<f64>();
    c(a, ma, b, mb) / (c(a, ma, a, ma) * c(b, mb, b, mb)).sqrt()
}

fn changes(money: &[Vec<f64>]) -> Vec<Vec<f64>> {
    money.iter().map(|m| m.windows(2).map(|w| (w[1] / w[0]).ln()).collect()).collect()
}

/// Shared news makes some companies move together and others apart, without making news bigger.
#[test]
fn neighbours_share_their_news() {
    let run = |kin| changes(&live(6, &[0.0; 240], 48, Life { kin, nerves: 0.0, ..PLAIN }));
    let apart = |x: &[Vec<f64>]| {
        let all: Vec<f64> = (0..60).flat_map(|i| (0..i).map(move |j| (i, j))).map(|(i, j)| together(&x[i], &x[j])).collect();
        (all.iter().map(|r| r * r).sum::<f64>() / all.len() as f64).sqrt()
    };
    let size = |x: &[Vec<f64>]| (x.iter().flatten().map(|v| v * v).sum::<f64>()).sqrt();
    let (alone, tied) = (run(0.0), run(0.5));
    let far = changes(&live(6, &[0.0; 240], 48, Life { kin: 0.5, scattered: true, nerves: 0.0, ..PLAIN }));
    println!("alone {:.3} neighbours {:.3} scattered {:.3}", apart(&alone), apart(&tied), apart(&far));
    assert!(apart(&far) > 1.8 * apart(&alone) && far != tied, "{}", apart(&far));
    assert!(apart(&alone) < 0.1 && apart(&tied) > 0.15, "{} {}", apart(&alone), apart(&tied));
    assert!((size(&tied) / size(&alone) - 1.0).abs() < 0.15, "{} {}", size(&tied), size(&alone));
}

/// When the market swings, everybody's news gets bigger.
#[test]
fn storms_hit_everybody() {
    let market: Vec<f64> = (0..240).map(|t| if t % 120 < 60 { 0.01 } else { 0.1 } * if t % 2 == 0 { 1.0 } else { -1.0 }).collect();
    let ratio = |storm| {
        let x = changes(&live(7, &market, 48, Life { storm, nerves: 0.0, ..PLAIN }));
        let size = |calm: bool| x.iter().map(|r| r.iter().enumerate().filter(|(t, _)| ((t + 1) % 120 < 60) == calm).map(|(_, v)| v * v).sum::<f64>()).sum::<f64>();
        (size(false) / size(true)).sqrt()
    };
    assert!((ratio(0.0) - 1.0).abs() < 0.2 && ratio(0.7) > 2.0, "{} {}", ratio(0.0), ratio(0.7));
}

/// With a crowd, a rise goes on for a while and is then partly undone.
#[test]
fn a_crowd_overshoots_and_leaves() {
    let quiet = Life { nerves: 0.0, back: 0.0, ..PLAIN };
    let link = |crowd: f64, h: usize| {
        let x = live(8, &[0.0; 960], 48, Life { crowd, fill: 12.0, ..quiet });
        let (mut a, mut b) = (vec![], vec![]);
        for m in &x {
            for t in (h..m.len() - h).step_by(6) {
                a.push((m[t] / m[t - h]).ln());
                b.push((m[t + h] / m[t]).ln());
            }
        }
        together(&a, &b)
    };
    let (none, soon, late) = (link(0.0, 60), link(0.6, 9) - link(0.0, 9), link(0.6, 60));
    assert!(soon > 0.03 && late < none - 0.08, "{none} {soon} {late}");
}

/// After a rise, a company gives some back, loses more when the market falls, and gets wilder.
#[test]
fn a_boom_has_a_price() {
    let base = Life { nerves: 0.0, burst: 0.0, lasting: 0.0, spread: 0.0, back: 0.0, limit: 0.2, most: 9.0, ..PLAIN };
    // Average change over the next months of the companies that had risen by 0.3 or more in two years.
    let next = |l: Life, market: f64| {
        let (mut sum, mut n) = (0.0, 0.0f64);
        for m in live(9, &[market; 200], 48, l) {
            for t in 24..m.len() - 6 {
                if (m[t] / m[t - 24]).ln() > 0.3 {
                    sum += (m[t + 6] / m[t]).ln();
                    n += 1.0;
                }
            }
        }
        assert!(n > 100.0, "{n}");
        sum / n
    };
    let (plain, fade) = (next(base, 0.0), next(Life { fade: 0.1, ..base }, 0.0));
    assert!(fade < plain - 0.03, "{plain} {fade}");
    let scared = Life { fear: 2.0, ..base };
    let (falling, rising) = (next(scared, -0.05), next(scared, 0.05));
    assert!(falling < rising - 0.03, "{falling} {rising}");
    // When the whole gain counts, fewer companies get far above the others in a rising market.
    let whole = Life { fade: 0.1, seen: 1.0, limit: 0.4, ..base };
    let high = |market: f64| {
        let money = live(9, &[market; 200], 48, whole);
        money.iter().flat_map(|m| (24..200).filter(|&t| (m[t] / m[t - 24]).ln() > 0.3)).count()
    };
    let (up, down) = (high(0.02), high(-0.02));
    assert!(up * 4 < down && down > 100, "{up} {down}");
    let size = |fright| swing(&live(9, &[0.0; 200], 48, Life { fright, ..base }));
    assert!(size(3.0) > 1.05 * size(0.0));
}

/// A wave lifts related companies together, and what it lifted comes down again.
#[test]
fn a_wave_lifts_a_family_then_leaves() {
    let still = Life { news: 0.0, back: 0.0, nerves: 0.0, burst: 0.0, lasting: 0.0, spread: 0.0, wave: 0.2, ..PLAIN };
    let money = live(10, &[0.0; 400], 48, still);
    let (mut sum, mut n) = (0.0, 0.0f64);
    for m in &money {
        for t in 24..m.len() - 36 {
            if (m[t] / m[t - 24]).ln() > 0.4 {
                sum += (m[t + 36] / m[t]).ln();
                n += 1.0;
            }
        }
    }
    assert!(n > 100.0 && sum / n < -0.2, "{n} {}", sum / n);
    let steps: Vec<Vec<f64>> = money.iter().map(|m| m.windows(2).map(|w| (w[1] / w[0]).ln()).collect()).collect();
    let close = (0..FIRMS).filter(|&i| (0..i).any(|j| together(&steps[i], &steps[j]) > 0.8)).count();
    assert!(close > FIRMS / 4, "{close}");
}

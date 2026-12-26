//! Growing companies: docs/growing-companies.md.
//! Usage: life <out.json> <market.txt> <cells> <first seed> <seeds>, with one setting a line on standard input:
//! news burst lasting spread nerves most sway back memory credit pace instant [kin reach storm now gust thin scattered crowd fill fickle
//! limit fade fear fright wave swell seen]
//! `market.txt` holds the monthly changes in the log of the market, one a line.
use capitalfluid::life::{Life, live};
use rayon::prelude::*;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    assert!(a.len() == 6, "usage: life <out.json> <market.txt> <cells> <first seed> <seeds> < settings");
    let num = |i: usize| -> usize { a[i].parse().unwrap() };
    let (cells, first, seeds) = (num(3), num(4), num(5));
    let market: Vec<f64> =
        std::fs::read_to_string(&a[2]).unwrap().lines().map(|x| x.parse().unwrap()).collect();
    let settings: Vec<Vec<f64>> = std::io::stdin()
        .lines()
        .map(|l| l.unwrap().split_whitespace().map(|x| x.parse().unwrap()).collect())
        .collect();
    let jobs: Vec<(usize, usize)> =
        (0..settings.len()).flat_map(|k| (first..first + seeds).map(move |s| (k, s))).collect();
    let rows: Vec<String> = jobs
        .into_par_iter()
        .with_max_len(1)
        .map(|(k, seed)| {
            let v = &settings[k];
            let l = Life {
                news: v[0], burst: v[1], lasting: v[2], spread: v[3], nerves: v[4], most: v[5],
                sway: v[6], back: v[7], memory: v[8], credit: v[9], pace: v[10],
                instant: v[11] > 0.0,
                kin: v.get(12).copied().unwrap_or(0.0),
                reach: v.get(13).copied().unwrap_or(1.0),
                storm: v.get(14).copied().unwrap_or(0.0),
                now: v.get(15).copied().unwrap_or(0.5),
                gust: v.get(16).copied().unwrap_or(0.0),
                thin: v.get(17).map_or(6, |&x| x as usize),
                scattered: v.get(18).is_some_and(|&x| x > 0.0),
                crowd: v.get(19).copied().unwrap_or(0.0),
                fill: v.get(20).copied().unwrap_or(12.0),
                fickle: v.get(21).copied().unwrap_or(0.0),
                limit: v.get(22).copied().unwrap_or(0.0),
                fade: v.get(23).copied().unwrap_or(0.0),
                fear: v.get(24).copied().unwrap_or(0.0),
                fright: v.get(25).copied().unwrap_or(0.0),
                wave: v.get(26).copied().unwrap_or(0.0),
                swell: v.get(27).copied().unwrap_or(12.0),
                seen: v.get(28).copied().unwrap_or(0.0),
            };
            let money: Vec<String> = live(seed as u64, &market, cells, l)
                .iter()
                .map(|r| r.iter().map(|x| format!("{x:.4}")).collect::<Vec<_>>().join(","))
                .collect();
            format!("{{\"setting\":{v:?},\"seed\":{seed},\"money\":[[{}]]}}", money.join("],["))
        })
        .collect();
    std::fs::write(&a[1], format!("[{}]\n", rows.join(",\n"))).unwrap();
}

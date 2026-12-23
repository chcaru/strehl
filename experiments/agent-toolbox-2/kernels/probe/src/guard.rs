//! Can a small readable guard part the places where the contrast floor helps from
//! those where it harms?  `guard measure <dump> <region> <w> <h> <out>` writes one line
//! a block; `guard fit <train,train> <test> ...` fits on some animals and judges others.
//! Written before the first run: the idea stands if, on an animal the fit never saw, the
//! guard keeps at least 70 % of the help and takes away at least 70 % of the harm.
use crate::data::Dump;
use crate::fold::{RuleOf, hull, plane, rule_weights, sum_f32};
use rayon::prelude::*;
use strehl_core::pyramid::{BandMerge, MergeConfig, Workspace};

const B: usize = 16;
/// Blocks this near the region's edge are left out: a replay is wrong there.
const EDGE: usize = 128;
const NAMES: [&str; 5] = ["light of the winner / mean light of all planes", "contrast of the winner", "mean light, DN", "winner's distance from the plane of most detail, planes", "contrast of the plane of most detail"];

#[derive(Clone)]
struct Block { score: Vec<f32>, weight: Vec<f32>, light: Vec<f32>, detail: Vec<f32>, sharp: Vec<f32>, best: f32 }

pub fn main(a: &[String]) {
    if a[0] == "measure" { measure(&a[1..]) } else { fit(&a[1..]) }
}
fn measure(a: &[String]) {
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let d = Dump::open(&a[0], a[1].parse().unwrap(), w, h);
    let cfg = MergeConfig { bands: 7, ..Default::default() };
    let sizes = d.sizes();
    let nl = sizes.len();
    let powers: Vec<f32> = (0..nl - 1).map(|k| cfg.exponent_at(k, nl - 1)).collect();
    let floor = |k: usize| RuleOf { power: powers[k], floor: Some((0.04, 0.08)), gate: 2.0 };
    let (mut now, mut then) = (BandMerge::new(w, h, 1, cfg), BandMerge::new(w, h, 1, cfg));
    let (bw, bh) = (w / B, h / B);
    let mut blocks = vec![Block { score: vec![], weight: vec![], light: vec![], detail: vec![], sharp: vec![0.0; B * B], best: -1.0 }; bw * bh];
    for j in 0..d.planes() {
        let (p, _) = plane(&d, j, &sizes, &powers);
        sum_f32(&mut now, &p, None);
        hull(&mut now, &p);
        let nw: Vec<Vec<f32>> = (0..4).map(|k| rule_weights(&floor(k), k, &p)).collect();
        sum_f32(&mut then, &p, Some(&nw));
        hull(&mut then, &p);
        blocks.par_iter_mut().enumerate().for_each(|(b, o)| {
            let (x0, y0) = (b % bw * B, b / bw * B);
            let mut s = [0.0f64; 4];
            for y in y0..y0 + B { for x in x0..x0 + B {
                let i = y * w + x;
                let unit = (p.beta[0] * p.var[0][i].max(0.0)).max(1e-6);
                s[0] += f64::from(p.e[0][i] - unit);
                s[1] += f64::from(p.w[0][i]);
                s[2] += f64::from(p.luma[i]);
                s[3] += f64::from(p.l[0][i] * p.l[0][i]) - f64::from(unit);
            } }
            let n = (B * B) as f64;
            let score = (s[0] / n) as f32;
            o.score.push(score);
            o.weight.push((s[1] / n) as f32);
            o.light.push((s[2] / n) as f32);
            o.detail.push((s[3] / n).max(0.0).sqrt() as f32);
            if score > o.best {
                o.best = score;
                for y in 0..B { o.sharp[y * B..(y + 1) * B].copy_from_slice(&p.luma[(y0 + y) * w + x0..(y0 + y) * w + x0 + B]) }
            }
        });
    }
    let mut ws = Workspace::new(&sizes);
    let (now, then) = (now.finish(&mut ws).remove(0), then.finish(&mut ws).remove(0));
    let top = |v: &[f32]| v.iter().enumerate().max_by(|a, b| a.1.total_cmp(b.1)).unwrap().0;
    let mut out = String::new();
    let (mut firm, mut all) = (0, 0);
    for (b, o) in blocks.iter().enumerate() {
        let (x0, y0) = (b % bw * B, b / bw * B);
        if x0 < EDGE || y0 < EDGE || x0 + B + EDGE > w || y0 + B + EDGE > h { continue }
        all += 1;
        let s = top(&o.score);
        let far = o.score.iter().enumerate().filter(|(j, _)| j.abs_diff(s) > 6).map(|(_, v)| *v).fold(0.0, f32::max);
        if o.best < 1.5 * far || o.best <= 0.0 { continue }
        firm += 1;
        let rms = |m: &[f32]| { let mut e = 0.0f64; for y in 0..B { for x in 0..B { e += f64::from(m[(y0 + y) * w + x0 + x] - o.sharp[y * B + x]).powi(2) } } (e / (B * B) as f64).sqrt() };
        let (e0, e1) = (rms(&now), rms(&then));
        let q = top(&o.weight);
        let mean = o.light.iter().sum::<f32>() / o.light.len() as f32;
        out += &format!("{x0} {y0} {e0:.3} {e1:.3} {:.4} {:.5} {mean:.2} {} {:.5}\n", o.light[q] / mean.max(1.0), o.detail[q] / o.light[q].max(1.0), q.abs_diff(s), o.detail[s] / o.light[s].max(1.0));
    }
    std::fs::write(&a[4], out).unwrap();
    println!("{} region {}: {} planes, {firm} of {all} blocks have a firm sharp plane", d.dir, d.region, d.planes());
}

type Row = [f64; 7];
fn load(p: &str) -> Vec<Row> {
    std::fs::read_to_string(p).unwrap().lines().map(|l| { let v: Vec<f64> = l.split(' ').map(|x| x.parse().unwrap()).collect(); [v[2], v[3], v[4], v[5], v[6], v[7], v[8]] }).collect()
}
/// Error taken away and error added by the floor where the guard lets it act.
fn sums(r: &[Row], on: impl Fn(&Row) -> bool) -> (f64, f64) {
    r.iter().filter(|r| on(r)).fold((0.0, 0.0), |a, r| { let d = r[0] - r[1]; if d > 0.0 { (a.0 + d, a.1) } else { (a.0, a.1 - d) } })
}
fn fit(a: &[String]) {
    let train: Vec<Vec<Row>> = a[0].split(',').map(load).collect();
    let mut cuts: Vec<(usize, bool, f64)> = Vec::new();
    for f in 0..5 {
        let mut v: Vec<f64> = train.iter().flatten().map(|r| r[f + 2]).collect();
        v.sort_by(f64::total_cmp);
        for q in 1..24 { for up in [false, true] { cuts.push((f, up, v[v.len() * q / 24])) } }
    }
    let pass = |c: &(usize, bool, f64), r: &Row| (r[c.0 + 2] > c.2) == c.1;
    // each training animal counts the same: shares of its own help and harm
    let worth = |on: &(dyn Fn(&Row) -> bool + Sync)| train.iter().map(|t| { let (g, b) = sums(t, |_| true); let (x, y) = sums(t, |r| on(r)); x / g.max(1e-9) - y / b.max(1e-9) }).sum::<f64>();
    let one = cuts.iter().max_by(|a, b| worth(&|r| pass(a, r)).total_cmp(&worth(&|r| pass(b, r)))).unwrap();
    let two = (0..cuts.len()).into_par_iter().map(|i| (0..i).map(|j| (worth(&|r| pass(&cuts[i], r) && pass(&cuts[j], r)), i, j)).fold((f64::MIN, 0, 0), |a, b| if b.0 > a.0 { b } else { a })).reduce(|| (f64::MIN, 0, 0), |a, b| if b.0 > a.0 { b } else { a });
    let show = |c: &(usize, bool, f64)| format!("{} {} {:.4}", NAMES[c.0], if c.1 { "over" } else { "at most" }, c.2);
    println!("fitted on {}: one number: {}; two numbers: {} AND {}", a[0], show(one), show(&cuts[two.1]), show(&cuts[two.2]));
    for (what, list) in [("seen", a[0].split(',').map(String::from).collect::<Vec<_>>()), ("UNSEEN", a[1..].to_vec())] {
        for p in list {
            let r = load(&p);
            let (g, b) = sums(&r, |_| true);
            let changed = r.iter().filter(|r| (r[0] - r[1]).abs() > 1.0).count();
            println!("{what} {p}: {} firm blocks, {changed} moved by over 1 DN; error taken away {g:.0}, added {b:.0} DN x blocks", r.len());
            for (n, on) in [("one number", Box::new(|r: &Row| pass(one, r)) as Box<dyn Fn(&Row) -> bool>), ("two numbers", Box::new(|r: &Row| pass(&cuts[two.1], r) && pass(&cuts[two.2], r)))] {
                let (x, y) = sums(&r, |r| on(r));
                println!("    guard of {n}: keeps {:.0} % of the help, takes away {:.0} % of the harm; net {:.0}", 100.0 * x / g.max(1e-9), 100.0 - 100.0 * y / b.max(1e-9), x - y);
            }
        }
    }
}

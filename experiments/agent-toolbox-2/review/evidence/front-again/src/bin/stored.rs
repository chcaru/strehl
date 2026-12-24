//! The kept planes as the FILE would hold them, on the synthesis' five crops. Its table (section 3.1) is from
//! numbers as computed; its size (2 to 4 GB) is from numbers as stored: evidence 2 bytes, contrast and fine
//! evidence 1 byte each, coefficients in steps of an eighth of their noise. The substrate note tried that on one
//! beetle. Here the same, and the cure that note names but did not try: 2 bytes for contrast and fine evidence.
//!
//!     stored <dump> <rect> <w> <h> <folder and name> today,floor,haze
//!
//! Line before the run: the proposal's own, under 0.5 % off for each of the three rules on every crop.
#![allow(dead_code, unused_imports)]
use std::fs;
include!("../shared-more.rs");
/// A byte: an eighth of an octave. Two bytes: a thousandth.
fn held(v: f32, byte: bool) -> f32 {
    let c = code(v);
    if c == 0 {
        return 0.0;
    }
    if byte { ((f32::from(c >> 7 << 7) + 63.5) / 1024.0 - 20.0).exp2() } else { back(c) }
}

const COARSE: usize = 4;
const NAMES: [&str; 13] = [
    "today", "floor", "haze", "halved", "hazefloor", "own", "low", "even", "beside", "around", "contrast", "floor03", "floorpool",
];

fn code(v: f32) -> u16 {
    if v <= 0.0 { 0 } else { ((v.log2() + 20.0) * 1024.0).clamp(1.0, 65535.0) as u16 }
}
fn back(c: u16) -> f32 {
    if c == 0 { 0.0 } else { ((f32::from(c) + 0.5) / 1024.0 - 20.0).exp2() }
}
fn haze(e: f32, most: f32) -> f32 {
    let t = ((most / 2.0 - 0.7) / 0.7).clamp(0.0, 1.0);
    ((e / most.max(1e-20) / 0.5).clamp(1e-4, 1.0).ln() * 16.0 * t).exp()
}
fn floor4(c: f32) -> f32 {
    ((c - 0.04) / 0.04).clamp(0.0, 1.0)
}

fn main() {
    rayon::ThreadPoolBuilder::new().num_threads(8).build_global().unwrap();
    let a: Vec<String> = std::env::args().skip(1).collect();
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let dir = Path::new(&a[0]).to_path_buf();
    let tried: Vec<&str> = a[5].split(',').collect();
    assert!(tried.iter().all(|t| NAMES.contains(t)));
    let betas: Vec<Vec<f32>> = fs::read_to_string(dir.join("notes.txt"))
        .unwrap()
        .lines()
        .filter(|l| l.starts_with("frame pass 2 "))
        .map(|l| {
            let s = &l[l.find("beta [").unwrap() + 6..];
            s[..s.find(']').unwrap()].split(',').map(|v| v.trim().parse().unwrap()).collect()
        })
        .collect();
    let cfg = MergeConfig::default();
    let mut sizes = level_sizes(w, h, 0);
    for _ in 0..cfg.bands {
        sizes.push(sizes[sizes.len() - 1].reduced());
    }
    if std::env::var("LOST").is_ok() {
        sizes = level_sizes(w, h, cfg.bands); // the fault of the first run, on purpose: a level less on 896 px
    }
    let ctx = Ctx { sizes: sizes.clone(), cfg, betas, dir: dir.clone(), rect: a[1].clone(), pass: "2".into() };
    let (n, nb, count) = (w * h, sizes.len() - 1, ctx.betas.len());
    let mut ws = Workspace::new(&sizes);
    let mut most: [Vec<Vec<f32>>; 2] = std::array::from_fn(|_| sizes[..nb].iter().map(|s| vec![0f32; s.pixels()]).collect());
    // Evidence and contrast of every plane at every level, as 16-bit logarithms: who is kept, and the neighbours.
    let mut at: Vec<Vec<[u16; 2]>> = sizes[..nb].iter().map(|s| vec![[0; 2]; s.pixels() * count]).collect();
    for j in 0..count {
        let f = ctx.frame(j, &mut ws);
        for (k, at) in at.iter_mut().enumerate() {
            at.par_chunks_mut(count).enumerate().for_each(|(i, e)| e[j] = [code(f.r[k][i]), code(f.c[k][i])]);
            most[0][k].par_iter_mut().zip(&f.e0[k]).for_each(|(m, e)| *m = m.max(*e));
            most[1][k].par_iter_mut().enumerate().for_each(|(i, m)| *m = m.max(f.e0[k][i] * floor4(f.c[k][i])));
        }
    }
    let kept: Vec<[Vec<[u64; 4]>; 2]> = at[..COARSE]
        .iter()
        .map(|at| {
            let of = |front: bool| -> Vec<[u64; 4]> {
                at.par_chunks(count)
                    .map(|e| {
                        let mut b = [0u64; 4];
                        let mut on: Vec<usize> = (0..count).filter(|j| e[*j][0] > 0).collect();
                        if front {
                            let step = (3f32.log2() * 1024.0) as u16;
                            on.retain(|j| !e.iter().any(|y| y[0] >= e[*j][0].saturating_add(step) && y[1] >= e[*j][1]));
                        } else {
                            on.sort_by_key(|j| std::cmp::Reverse(e[*j][0]));
                            on.truncate(16);
                        }
                        on.iter().for_each(|j| b[j / 64] |= 1 << (j % 64));
                        b
                    })
                    .collect()
            };
            [of(false), of(true)]
        })
        .collect();
    let zeros = |m: usize| sizes.iter().map(|s| vec![0f32; m * s.pixels()]).collect::<Vec<_>>();
    let mut sums: Vec<Vec<Totals>> =
        (0..4).map(|_| tried.iter().map(|_| Totals { num: zeros(4), den: zeros(1) }).collect()).collect();
    let mut usum = zeros(4);
    let (mut lo, mut hi) = (vec![vec![f32::MAX; n]; 4], vec![vec![f32::MIN; n]; 4]);
    for j in 0..count {
        let f = ctx.frame(j, &mut ws);
        for c in 0..4 {
            lo[c].par_iter_mut().zip(&f.sites[c]).for_each(|(b, v)| *b = b.min(*v));
            hi[c].par_iter_mut().zip(&f.sites[c]).for_each(|(b, v)| *b = b.max(*v));
        }
        let mut coarse: Vec<Vec<f32>> = vec![];
        for k in 0..=nb {
            let l: Vec<&[f32]> = f.lift.iter().map(|p| p.level(k)).collect();
            usum[k].par_chunks_mut(4).enumerate().for_each(|(i, u)| (0..4).for_each(|c| u[c] += l[c][i]));
            let p = ctx.cfg.exponent_at(k.min(nb - 1), nb);
            for (qi, q) in tried.iter().enumerate() {
                let wt: Vec<f32> = if k < nb {
                    let px = sizes[k].pixels();
                    let around = (*q == "around").then(|| {
                        let (mut o, mut t) = (vec![0f32; px], vec![0f32; px]);
                        smooth5(&f.r[k], sizes[k], &mut o, &mut t);
                        o
                    });
                    (0..px)
                        .into_par_iter()
                        .map(|i| {
                            let (r, c) = (f.r[k][i], f.c[k][i]);
                            match *q {
                                "floor03" if k < 4 => power(r * floor4(c), p), // as the kernels probe: not at the coarse levels
                                "floorpool" if k < 4 => power(f.pool[k][i], p), // the kernels probe's own floor
                                "floor" => power(r * floor4(c), p),
                                "haze" if k >= 2 => power(r, p) * haze(f.e0[k][i], most[0][k][i]),
                                "halved" => power(r, 0.5 * p),
                                "hazefloor" if k >= 2 => power(r, p) * haze(f.e0[k][i] * floor4(c), most[1][k][i]),
                                "own" => power(f.own[k][i], p),
                                "low" => power(f.low[k][i], p),
                                "even" => power(f.even[k][i], p),
                                "beside" => {
                                    let e = &at[k][i * count..(i + 1) * count];
                                    let (x, y) = (e[j.saturating_sub(1)][0], e[(j + 1).min(count - 1)][0]);
                                    power((back(x) + r + back(y)) / 3.0, p)
                                }
                                "around" => power(around.as_ref().unwrap()[i], p),
                                "contrast" => power(if r > 0.0 { 10.0 * c } else { 0.0 }, p),
                                _ => power(r, p),
                            }
                        })
                        .collect()
                } else {
                    let (mut o, mut tmp) = (vec![0f32; sizes[nb].pixels()], vec![0f32; sizes[nb - 1].pixels() + w]);
                    reduce(&coarse[qi], sizes[nb - 1], &mut o, &mut tmp);
                    o
                };
                for (v, sum) in sums.iter_mut().enumerate() {
                    if v > 0 && k >= COARSE {
                        continue;
                    }
                    let bits = (v > 0).then(|| &kept[k][1]);
                    let sd = &f.sd[k.min(nb - 1)];
                    let Totals { num, den } = &mut sum[qi];
                    num[k].par_chunks_mut(4).zip(den[k].par_iter_mut()).enumerate().for_each(|(i, (o, d))| {
                        if wt[i] > 0.0 && bits.is_none_or(|b| b[i][j / 64] >> (j % 64) & 1 == 1) {
                            // v 1: as computed; 2: contrast and fine evidence in a byte; 3: in two
                            let (mut wi, mut step) = (wt[i], 0.0);
                            if v > 1 {
                                let (r, c, e) = (back(code(f.r[k][i])), held(f.c[k][i], v == 2), held(f.e0[k][i], v == 2));
                                wi = match *q {
                                    "floor" => power(r * floor4(c), p),
                                    "haze" if k >= 2 => power(r, p) * haze(e, most[0][k][i]),
                                    _ => power(r, p),
                                };
                                step = 0.125 * sd[i];
                            }
                            *d += wi;
                            (0..4).for_each(|c| {
                                let x = if step > 0.0 { (l[c][i] / step).round() * step } else { l[c][i] };
                                o[c] += wi * (x * SCALE)
                            });
                        }
                    });
                }
                if k + 1 == nb {
                    coarse.push(wt);
                }
            }
        }
    }
    let mean: Vec<Vec<f32>> = usum.iter().map(|u| u.iter().map(|v| v / count as f32).collect()).collect();
    let blend: Vec<Option<Vec<f32>>> = (0..=nb)
        .map(|k| {
            let p = dir.join(format!("finish3-blend{k}-r{}.f32", a[1]));
            p.exists().then(|| read(&p))
        })
        .collect();
    for (qi, q) in tried.iter().enumerate() {
        for (v, way) in ["all", "front", "byte", "two"].iter().enumerate() {
            let coef: Vec<Vec<f32>> = (0..=nb)
                .map(|k| {
                    let t = if k < COARSE { &sums[v][qi] } else { &sums[0][qi] };
                    resolve(&t.num[k], &t.den[k], &mean[k], blend[k].as_ref())
                })
                .collect();
            write(Path::new(&format!("{}-{q}-{way}.f32", a[4])), &finish(&ctx, &coef, &lo, &hi, &mut ws).concat());
        }
    }
    println!("{} rect {}: {count} planes, wrote {}", dir.display(), a[1], a[5]);
}

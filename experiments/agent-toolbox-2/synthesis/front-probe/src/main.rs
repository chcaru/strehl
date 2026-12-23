//! Conflict 1 of the synthesis: which planes must be kept so that another rule can be answered after the
//! fold? The substrate note keeps planes by a ratio (the "front") and tried one beetle; the kernels note kept
//! the strongest 8 or 16 and found that wrong, worst on the dragonfly. Here both are run by ONE fold (the
//! substrate note's own, cut out of its source by `make-main.py`) on the same places of several animals.
//!
//!     front-probe <dump> <rect> <w> <h>
//!
//! Written before the first run. The front (ratio 3) stands as the general way if on every animal, for
//! today's rule, the contrast floor and the haze rule, it is off (over 1 DN and over 1 %) at under 0.5 % of
//! values. The strongest 16 stand if they do the same. Controls: all planes kept must give 0; the default must
//! equal the device's own planes, and must not when those are moved by one place.
#![allow(dead_code, unused_imports)]
use std::fs;

include!("shared.rs");

const COARSE: usize = 4; // from here up every plane is kept, in every way of keeping
const TRIED: [usize; 5] = [0, 3, 1, 7, 5];
#[derive(Clone, Copy)]
enum Way {
    All,
    Best(usize),
    Front(f32),
}
const WAYS: [(&str, Way); 5] = [
    ("all planes", Way::All),
    ("8 strongest", Way::Best(8)),
    ("16 strongest", Way::Best(16)),
    ("front, ratio 3", Way::Front(3.0)),
    ("front, ratio 4", Way::Front(4.0)),
];

/// A 16-bit logarithm, a thousandth of an octave a step; 0 for nothing.
fn code(v: f32) -> u16 {
    if v <= 0.0 {
        0
    } else {
        ((v.log2() + 20.0) * 1024.0).clamp(1.0, 65535.0) as u16
    }
}

/// What the haze rule of another lane multiplies a weight by (from the substrate note's `skyline.rs`).
fn haze(e: f32, most: f32) -> f32 {
    let t = ((most / 2.0 - 0.7) / 0.7).clamp(0.0, 1.0);
    ((e / most.max(1e-20) / 0.5).clamp(1e-4, 1.0).ln() * 16.0 * t).exp()
}

fn off(a: &[Vec<f32>], b: &[Vec<f32>], s: LevelSize) -> String {
    let e = error(a, b, s);
    let (mut one, mut n) = (0u64, 0u64);
    for (a, b) in a.iter().zip(b) {
        for y in 192..s.height - 192 {
            for x in 192..s.width - 192 {
                n += 1;
                one += u64::from((a[y * s.width + x] - b[y * s.width + x]).abs() > 1.0);
            }
        }
    }
    format!(
        "over 1 DN and 1 % {:8.4} %, over 1 DN {:8.4} %, 99 % within {:9.3} DN, most {:7.0}",
        e.share,
        100.0 * one as f64 / n as f64,
        e.p99,
        e.max
    )
}

fn main() {
    rayon::ThreadPoolBuilder::new()
        .num_threads(8)
        .build_global()
        .unwrap();
    let a: Vec<String> = std::env::args().skip(1).collect();
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let dir = Path::new(&a[0]).to_path_buf();
    let betas: Vec<Vec<f32>> = fs::read_to_string(dir.join("notes.txt"))
        .unwrap()
        .lines()
        .filter(|l| l.starts_with("frame pass 2 "))
        .map(|l| {
            let s = &l[l.find("beta [").unwrap() + 6..];
            s[..s.find(']').unwrap()]
                .split(',')
                .map(|v| v.trim().parse().unwrap())
                .collect()
        })
        .collect();
    let cfg = MergeConfig::default();
    // Not `level_sizes`: it stops at 8 places, so a crop of 896 would lose the level that the whole picture has.
    let mut sizes = level_sizes(w, h, 0);
    for _ in 0..cfg.bands {
        sizes.push(sizes[sizes.len() - 1].reduced());
    }
    let ctx = Ctx {
        sizes: sizes.clone(),
        cfg,
        betas,
        dir: dir.clone(),
        rect: a[1].clone(),
        pass: "2".into(),
    };
    let (n, nb, count) = (w * h, sizes.len() - 1, ctx.betas.len());
    let mut ws = Workspace::new(&sizes);
    println!("{} rect {} of {w} x {h}, {count} planes", dir.file_name().unwrap().to_string_lossy(), a[1]);

    // Pass one: who is kept, one bit a plane.
    let mut kept: Vec<Vec<Vec<[u64; 4]>>> = WAYS.iter().map(|_| vec![]).collect();
    let mut size = [0f64; WAYS.len()];
    let mut most: Vec<Vec<f32>> = sizes[..nb].iter().map(|s| vec![0f32; s.pixels()]).collect();
    let mut ats: Vec<Vec<[u16; 2]>> = sizes[..COARSE].iter().map(|s| vec![[0; 2]; s.pixels() * count]).collect();
    for j in 0..count {
        let f = ctx.frame(j, &mut ws);
        for (k, at) in ats.iter_mut().enumerate() {
            at.par_chunks_mut(count)
                .enumerate()
                .for_each(|(i, e)| e[j] = [code(f.r[k][i]), code(f.c[k][i])]);
        }
        most.iter_mut()
            .zip(&f.e0)
            .for_each(|(m, e)| m.par_iter_mut().zip(e).for_each(|(m, e)| *m = m.max(*e)));
    }
    for at in ats {
        for (v, (_, way)) in WAYS.iter().enumerate() {
            let bits: Vec<[u64; 4]> = at
                .par_chunks(count)
                .map(|e| {
                    let mut b = [0u64; 4];
                    let mut set = |j: usize| b[j / 64] |= 1 << (j % 64);
                    match way {
                        Way::All => (0..count).filter(|j| e[*j][0] > 0).for_each(set),
                        Way::Best(m) => {
                            let mut o: Vec<usize> = (0..count).filter(|j| e[*j][0] > 0).collect();
                            o.sort_by_key(|j| std::cmp::Reverse(e[*j][0]));
                            o.into_iter().take(*m).for_each(set)
                        }
                        Way::Front(t) => {
                            let step = (t.log2() * 1024.0) as u16;
                            for (j, x) in e.iter().enumerate().filter(|(_, x)| x[0] > 0) {
                                if !e.iter().any(|y| y[0] >= x[0].saturating_add(step) && y[1] >= x[1]) {
                                    set(j)
                                }
                            }
                        }
                    }
                    b
                })
                .collect();
            size[v] += bits.iter().flatten().map(|b| f64::from(b.count_ones())).sum::<f64>() / n as f64;
            kept[v].push(bits);
        }
    }
    let rest: f64 = (COARSE..=nb).map(|k| (sizes[k].pixels() * count) as f64 / n as f64).sum();

    // Pass two: every rule from all planes, and from each way's planes alone.
    let zeros = |m: usize| sizes.iter().map(|s| vec![0f32; m * s.pixels()]).collect::<Vec<_>>();
    let mut sums: Vec<Vec<Totals>> = (0..=WAYS.len())
        .map(|_| TRIED.iter().map(|_| Totals { num: zeros(4), den: zeros(1) }).collect())
        .collect();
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
            usum[k]
                .par_chunks_mut(4)
                .enumerate()
                .for_each(|(i, u)| (0..4).for_each(|c| u[c] += l[c][i]));
            let p = ctx.cfg.exponent_at(k.min(nb - 1), nb);
            for (qi, q) in TRIED.iter().enumerate() {
                let wt: Vec<f32> = if k < nb {
                    (0..sizes[k].pixels())
                        .into_par_iter()
                        .map(|i| {
                            let (r, g, c) = (f.r[k][i], f.g[k][i], f.c[k][i]);
                            match q {
                                7 if k >= 2 => power(r, p) * haze(f.e0[k][i], most[k][i]),
                                7 => power(r, p),
                                _ => rule(*q, r, p, g, c, j),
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
                    let bits = (v > 0).then(|| &kept[v - 1][k]);
                    let Totals { num, den } = &mut sum[qi];
                    num[k].par_chunks_mut(4).zip(den[k].par_iter_mut()).enumerate().for_each(|(i, (o, d))| {
                        if wt[i] > 0.0 && bits.is_none_or(|b| b[i][j / 64] >> (j % 64) & 1 == 1) {
                            *d += wt[i];
                            (0..4).for_each(|c| o[c] += wt[i] * (l[c][i] * SCALE));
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
    let mut picture = |v: usize, qi: usize| {
        let coef: Vec<Vec<f32>> = (0..=nb)
            .map(|k| {
                let t = if k < COARSE { &sums[v][qi] } else { &sums[0][qi] };
                resolve(&t.num[k], &t.den[k], &mean[k], blend[k].as_ref())
            })
            .collect();
        finish(&ctx, &coef, &lo, &hi, &mut ws)
    };
    let truth: Vec<Vec<Vec<f32>>> = (0..TRIED.len()).map(|q| picture(0, q)).collect();
    let mut dev = planes_of(&dir.join(format!("finish3-r{}.f32", a[1])), n, &SITE_LIFT_SLOTS[1]);
    println!("  default against the device's planes:      {}", off(&truth[0], &dev, sizes[0]));
    if let Some(to) = a.get(4) {
        write(Path::new(to), &truth[0].concat());
        write(Path::new(&format!("{to}.dev")), &dev.concat());
        return;
    }
    dev.iter_mut().for_each(|p| p.rotate_right(1));
    println!("  the same, moved by one place (must fail): {}", off(&truth[0], &dev, sizes[0]));
    for (qi, q) in TRIED.iter().enumerate().skip(1) {
        println!("  rule '{}' moves the picture:  {}", RULES[*q], off(&truth[qi], &truth[0], sizes[0]));
    }
    for (v, (name, _)) in WAYS.iter().enumerate() {
        println!("  {name}: {:.2} entries a merge px at levels 0 to 3, {:.2} with every plane above", size[v], size[v] + rest);
        for (qi, q) in TRIED.iter().enumerate() {
            println!("     {:<30} {}", RULES[*q], off(&picture(v + 1, qi), &truth[qi], sizes[0]));
        }
    }
}

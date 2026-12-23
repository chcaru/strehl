//! The second form of the kept stack: at every coefficient the planes that some monotone rule could elect.
//!
//! A rule is monotone when more evidence `r` and more contrast `c` never make a plane count for less. Plane
//! `j` is dropped when another plane has at least `t` times its evidence and at least its contrast (and, in
//! the three-way form, no more light `g`). Under every monotone rule of the shape `(r f)^p` its weight is
//! then at most `t^-p` of that plane's. So the kept set holds the answer of rules nobody has written yet.
//! (The database literature calls the set a skyline; here it carries a margin.)
use super::*;

const COARSE: usize = 4; // from here up every plane is kept
/// `t`, and whether light is the third axis. `t = 0` keeps every plane over the gate.
const FORMS: [(f32, bool); 5] = [
    (0.0, false),
    (2.0, false),
    (3.0, false),
    (4.0, false),
    (3.0, true),
];
const TRIED: [usize; 6] = [0, 1, 2, 3, 4, 5];
/// The second run: two forms, the rule another lane built last week (`HAZE`), and the entries as a file
/// would hold them. The haze rule reads the finest level's evidence, on which no plane was chosen.
const HAZE: usize = 7;
const STORED: [(f32, bool); 2] = [(3.0, false), (4.0, false)];
const TRIED2: [usize; 6] = [0, 1, 3, 4, 5, HAZE];
/// How an entry is held: as computed, or in two bytes for the evidence, a byte for contrast, light and the
/// finest level's evidence (an eighth of an octave), and coefficients in steps of this part of their noise.
/// A byte for the evidence was tried and refused: its error is multiplied by the exponent.
const HELD: [&str; 4] = [
    "as computed",
    "stored, steps of 1/2 noise",
    "stored, steps of 1/8",
    "stored, steps of 1/32",
];
const PART: [f32; 4] = [0.0, 0.5, 0.125, 0.03125];

fn back(v: f32, bits: u32) -> f32 {
    let c = code(v);
    if c == 0 {
        0.0
    } else {
        (((c >> bits << bits) as f32 + 0.5 * ((1u32 << bits) - 1) as f32) / 1024.0 - 20.0).exp2()
    }
}

/// What the haze rule multiplies a weight by: a plane without the fine detail that another plane shows at the
/// same place loses weight at levels 2 and up.
fn haze(e: f32, most: f32) -> f32 {
    let t = ((most / 2.0 - 0.7) / 0.7).clamp(0.0, 1.0);
    ((e / most.max(1e-20) / 0.5).clamp(1e-4, 1.0).ln() * 16.0 * t).exp()
}

fn code(v: f32) -> u16 {
    if v <= 0.0 {
        0
    } else {
        ((v.log2() + 20.0) * 1024.0).clamp(1.0, 65535.0) as u16
    }
}

pub fn run(ctx: &Ctx, a: &[String], out: &Path) {
    let second = a[7] == "stored";
    let (forms, tried): (&[(f32, bool)], &[usize]) = if second {
        (&STORED, &TRIED2)
    } else {
        (&FORMS, &TRIED)
    };
    // Which form, and how its entries are held.
    let ways: Vec<(usize, usize)> = if second {
        vec![(0, 0), (1, 0), (0, 1), (0, 2), (0, 3)]
    } else {
        (0..forms.len()).map(|v| (v, 0)).collect()
    };
    let sizes = &ctx.sizes;
    let (w, h) = (sizes[0].width, sizes[0].height);
    let (n, nb, count) = (w * h, sizes.len() - 1, ctx.betas.len());
    let mut ws = Workspace::new(sizes);
    let dir = Path::new(&a[0]);
    let blend: Vec<Option<Vec<f32>>> = (0..=nb)
        .map(|k| {
            let p = dir.join(format!("finish3-blend{k}-r{}.f32", a[1]));
            p.exists().then(|| read(&p))
        })
        .collect();
    // Which planes each form keeps: one bit a plane.
    let mut kept: Vec<Vec<Vec<[u64; 4]>>> = forms.iter().map(|_| vec![]).collect();
    let mut lines: Vec<String> = forms
        .iter()
        .map(|(t, l)| format!("  t {t} {}:", if *l { "with light" } else { "" }))
        .collect();
    let mut all = [0f64; FORMS.len()];
    println!(
        "entries a merge px, by level 0 to 3, then all levels with every plane from level {COARSE}"
    );
    for k in 0..COARSE {
        // One level at a time, to hold few of the 16-bit logarithms of evidence, contrast and light.
        let mut at = vec![[0u16; 3]; sizes[k].pixels() * count];
        for j in 0..count {
            let f = ctx.frame(j, &mut ws);
            at.par_chunks_mut(count).enumerate().for_each(|(i, e)| {
                e[j] = [code(f.r[k][i]), code(f.c[k][i]), code(f.g[k][i])];
            });
        }
        for (v, (t, light)) in forms.iter().copied().enumerate() {
            let step = if t > 0.0 {
                (t.log2() * 1024.0) as u16
            } else {
                0
            };
            let bits: Vec<[u64; 4]> = at
                .par_chunks(count)
                .map(|e| {
                    let mut b = [0u64; 4];
                    for (j, x) in e.iter().enumerate().filter(|(_, x)| x[0] > 0) {
                        let beaten = t > 0.0
                            && e.iter().any(|y| {
                                y[0] >= x[0].saturating_add(step)
                                    && y[1] >= x[1]
                                    && (!light || y[2] <= x[2])
                            });
                        if !beaten {
                            b[j / 64] |= 1 << (j % 64);
                        }
                    }
                    b
                })
                .collect();
            let mut c: Vec<u32> = bits
                .iter()
                .map(|b| b.iter().map(|v| v.count_ones()).sum())
                .collect();
            let sum: f64 = c.iter().map(|v| f64::from(*v)).sum();
            c.sort_unstable();
            lines[v] += &format!(
                " {:.1} (99 % {})",
                sum / c.len() as f64,
                c[c.len() * 99 / 100]
            );
            all[v] += sum / n as f64;
            kept[v].push(bits);
        }
    }
    let rest = (COARSE..=nb)
        .map(|k| (sizes[k].pixels() * count) as f64 / n as f64)
        .sum::<f64>();
    lines
        .iter()
        .zip(all)
        .for_each(|(l, a)| println!("{l}; all {:.2}", a + rest));
    // The greatest finest-level evidence of any plane: one number a place, which a fold can keep as it goes.
    let mut most: Vec<Vec<f32>> = sizes[..nb].iter().map(|s| vec![0f32; s.pixels()]).collect();
    if second {
        for j in 0..count {
            let f = ctx.frame(j, &mut ws);
            most.iter_mut()
                .zip(&f.e0)
                .for_each(|(m, e)| m.par_iter_mut().zip(e).for_each(|(m, e)| *m = m.max(*e)));
        }
    }
    // Pass two: every rule from all planes, and from each form's planes alone.
    let zeros = |m: usize| {
        sizes
            .iter()
            .map(|s| vec![0f32; m * s.pixels()])
            .collect::<Vec<_>>()
    };
    let mut sums: Vec<Vec<Totals>> = (0..=ways.len())
        .map(|_| {
            tried
                .iter()
                .map(|_| Totals {
                    num: zeros(4),
                    den: zeros(1),
                })
                .collect()
        })
        .collect();
    let mut usum = zeros(4);
    let (mut lo, mut hi) = (vec![vec![f32::MAX; n]; 4], vec![vec![f32::MIN; n]; 4]);
    let mut pay: Vec<_> = ["2", "8", "32"]
        .iter()
        .filter(|_| second)
        .map(|s| {
            std::io::BufWriter::new(
                std::fs::File::create(out.join(format!("kept{s}.bin"))).unwrap(),
            )
        })
        .collect();
    let mut entries = 0u64;
    for j in 0..count {
        let f = ctx.frame(j, &mut ws);
        for c in 0..4 {
            lo[c]
                .par_iter_mut()
                .zip(&f.sites[c])
                .for_each(|(b, v)| *b = b.min(*v));
            hi[c]
                .par_iter_mut()
                .zip(&f.sites[c])
                .for_each(|(b, v)| *b = b.max(*v));
        }
        let mut coarse: Vec<Vec<f32>> = vec![];
        for k in 0..=nb {
            let px = sizes[k].pixels();
            let l: Vec<&[f32]> = f.lift.iter().map(|p| p.level(k)).collect();
            usum[k]
                .par_chunks_mut(4)
                .enumerate()
                .for_each(|(i, u)| (0..4).for_each(|c| u[c] += l[c][i]));
            let p = ctx.cfg.exponent_at(k.min(nb - 1), nb);
            for (qi, q) in tried.iter().enumerate() {
                let wt: Vec<f32> = if k < nb {
                    (0..px)
                        .into_par_iter()
                        .map(|i| weight(*q, k, i, j, p, &f, &most, 0))
                        .collect()
                } else {
                    let (mut o, mut tmp) = (vec![0f32; px], vec![0f32; sizes[nb - 1].pixels() + w]);
                    reduce(&coarse[qi], sizes[nb - 1], &mut o, &mut tmp);
                    o
                };
                for (v, sum) in sums.iter_mut().enumerate() {
                    if v > 0 && k >= COARSE {
                        continue;
                    }
                    let bits = (v > 0).then(|| &kept[ways[v - 1].0][k]);
                    let held = if v > 0 { ways[v - 1].1 } else { 0 };
                    let Totals { num, den } = &mut sum[qi];
                    num[k]
                        .par_chunks_mut(4)
                        .zip(den[k].par_iter_mut())
                        .enumerate()
                        .for_each(|(i, (o, d))| {
                            if wt[i] > 0.0 && bits.is_none_or(|b| b[i][j / 64] >> (j % 64) & 1 == 1)
                            {
                                let w = if held > 0 {
                                    weight(*q, k, i, j, p, &f, &most, held)
                                } else {
                                    wt[i]
                                };
                                let step = PART[held] * f.sd[k.min(nb - 1)][i];
                                *d += w;
                                (0..4).for_each(|c| {
                                    let v = if held > 0 {
                                        (l[c][i] / step).round() * step
                                    } else {
                                        l[c][i]
                                    };
                                    o[c] += w * (v * SCALE);
                                });
                            }
                        });
                }
                if k + 1 == nb {
                    coarse.push(wt);
                }
            }
            // The form with t = 3 as a file: one bit a place for who is kept, then the numbers, byte planes apart.
            if k < COARSE && second {
                let b = &kept[0][k];
                let on: Vec<usize> = (0..px)
                    .filter(|i| b[*i][j / 64] >> (j % 64) & 1 == 1)
                    .collect();
                entries += on.len() as u64;
                let mut m = vec![0u8; px.div_ceil(8)];
                on.iter().for_each(|i| m[i / 8] |= 1 << (i % 8));
                let mut o = m;
                let r: Vec<u16> = on.iter().map(|i| code(f.r[k][*i])).collect();
                o.extend(r.iter().map(|v| (v >> 8) as u8));
                o.extend(r.iter().map(|v| *v as u8));
                for part in [&f.c, &f.g, &f.e0] {
                    o.extend(on.iter().map(|i| (code(part[k][*i]) >> 7) as u8));
                }
                for (pay, step) in pay.iter_mut().zip(&PART[1..]) {
                    pay.write_all(&o).unwrap();
                    for c in 0..4 {
                        let q: Vec<i16> = on
                            .iter()
                            .map(|i| {
                                (l[c][*i] / (step * f.sd[k][*i]))
                                    .round()
                                    .clamp(-32768.0, 32767.0) as i16
                            })
                            .collect();
                        pay.write_all(&q.iter().map(|v| *v as u8).collect::<Vec<_>>())
                            .unwrap();
                        pay.write_all(
                            &q.iter().map(|v| (*v as u16 >> 8) as u8).collect::<Vec<_>>(),
                        )
                        .unwrap();
                    }
                }
            }
        }
    }
    pay.iter_mut().for_each(|p| p.flush().unwrap());
    println!("files: {entries} entries at levels 0 to 3 for {n} merge px");
    let mean: Vec<Vec<f32>> = usum
        .iter()
        .map(|u| u.iter().map(|v| v / count as f32).collect())
        .collect();
    let mut truth: Vec<Vec<Vec<f32>>> = vec![];
    for (v, sum) in sums.iter().enumerate() {
        for (qi, q) in tried.iter().enumerate() {
            let coef: Vec<Vec<f32>> = (0..=nb)
                .map(|k| {
                    let t = if k < COARSE { &sum[qi] } else { &sums[0][qi] };
                    resolve(&t.num[k], &t.den[k], &mean[k], blend[k].as_ref())
                })
                .collect();
            let p = finish(ctx, &coef, &lo, &hi, &mut ws);
            if v == 0 {
                truth.push(p);
                if qi > 0 {
                    show(
                        &format!("rule '{}' moves the picture by", RULES[*q]),
                        error(&truth[qi], &truth[0], sizes[0]),
                    );
                }
            } else {
                let (t, light) = forms[ways[v - 1].0];
                show(
                    &format!(
                        "t {t}{} ({}) '{}'",
                        if light { " with light" } else { "" },
                        HELD[ways[v - 1].1],
                        RULES[*q]
                    ),
                    error(&p, &truth[qi], sizes[0]),
                );
                if (v == 3 && !second && (*q == 0 || *q == 3)) || (v == 1 && *q == HAZE) {
                    for pl in a[8..].iter().map(|p| p.split_once(',').unwrap()) {
                        let o = |s: &str, i: usize| {
                            s.parse::<usize>().unwrap() / 2 - a[i].parse::<usize>().unwrap()
                        };
                        let at = [o(pl.0, 4), o(pl.1, 5)];
                        println!(
                            "   {},{}: {:.2} for {:.2}",
                            pl.0,
                            pl.1,
                            box9(&p, at, w),
                            box9(&truth[qi], at, w)
                        );
                    }
                }
            }
        }
    }
}

/// The weight of plane `j` at a place under rule `q`, from the numbers as computed or as held.
#[allow(clippy::too_many_arguments)]
fn weight(
    q: usize,
    k: usize,
    i: usize,
    j: usize,
    p: f32,
    f: &Frame,
    most: &[Vec<f32>],
    held: usize,
) -> f32 {
    let (mut r, mut g, mut c) = (f.r[k][i], f.g[k][i], f.c[k][i]);
    let mut e = f.e0[k][i];
    if held > 0 {
        r = back(r, 0);
        (g, c, e) = (back(g, 7), back(c, 7), back(e, 7));
    }
    if q == HAZE {
        let w = power(r, p);
        return if k >= 2 { w * haze(e, most[k][i]) } else { w };
    }
    rule(q, r, p, g, c, j)
}

fn show(name: &str, e: Err) {
    println!(
        "{name}: 99 % {:.3} DN, 99.9 % {:.2} DN, most {:.0} DN, over 1 DN and 1 %: {:.4} %",
        e.p99, e.p999, e.max, e.share
    );
}

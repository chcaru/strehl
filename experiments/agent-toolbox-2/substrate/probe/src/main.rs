//! Probe: can the pyramid fold keep its candidates instead of its decision, and how small is that?
//!
//!     undecided-probe <dump> <rect> <w> <h> <x0> <y0> <out folder> [place ...]
//!
//! `dump` is a folder of placed planes written by the haze lane's dump hook (13 planes a frame: twelve
//! site planes and the luma variance, raw f32). Places are picture px. The program
//!   1. folds the rectangle's four green sites with the engine's own operators (`strehl_core::pyramid`)
//!      under several rules at once and holds the default against the device's own finished planes;
//!   2. keeps, at every coefficient, a short list of candidates in two forms: the K planes of greatest
//!      evidence, and the K greatest runs of planes along focus ("modes");
//!   3. decides again from the lists alone under every rule and reports the error against the full fold;
//!   4. writes, for each place, a receipt: how many DN every plane and level put into it.
//! No product file is touched. Times are printed for orientation only; the PC is shared.
use rayon::prelude::*;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::Path;
use std::time::Instant;
use strehl_core::portable_math as pm;
use strehl_core::pyramid::{
    LevelSize, MergeConfig, Pyramid, SITE_LIFT_SLOTS, Workspace, level_sizes, reduce,
    site_lift_forward, site_lift_inverse,
};

mod fan;
mod skyline;

const K5: [f32; 5] = [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0];
/// Weights reach e^80, so the weighted sums are kept this much smaller, as the engine's are.
const SCALE: f32 = 1.0 / 1048576.0;
const KMAX: usize = 8;
const MMAX: usize = 6;
const RULES: [&str; 8] = [
    "today",
    "exponent halved",
    "exponent 10",
    "contrast floor 4-8 %",
    "planes 0-62 at nothing",
    "prefer dark (a bad rule)",
    "planes 0-62 left out",
    "the haze rule of another lane",
];
const SIMPLE: usize = 7; // those that read one plane at a time
const LEFT_OUT: usize = 62;

/// One plane, or one run of planes, at one coefficient.
#[derive(Clone, Copy, Default)]
struct Cand {
    r: f32,      // evidence at the peak, the fold's own `r`
    g: f32,      // the plane's own light at this level
    c: f32,      // its finest detail over its own light
    w: f32,      // today's weight, summed over the run
    v: f32,      // runs only: the lowest evidence since the peak
    j: u16,      // the plane, or the run's peak plane
    n: u16,      // planes in it
    l: [f32; 4], // sum of today's weight times the four lifted coefficients
}

#[derive(Clone, Copy, Default)]
struct Keep {
    top: [Cand; KMAX],
    run: Cand,
    modes: [Cand; MMAX],
    admitted: u16,
}

struct Totals {
    num: Vec<Vec<f32>>, // per level, 4 interleaved
    den: Vec<Vec<f32>>,
}

fn smooth5(d: &[f32], s: LevelSize, out: &mut [f32], tmp: &mut [f32]) {
    let (w, h) = (s.width, s.height);
    let at = |c: usize, t: usize, n: usize| {
        (c as isize + t as isize - 2).clamp(0, n as isize - 1) as usize
    };
    tmp[..w * h]
        .par_chunks_mut(w)
        .enumerate()
        .for_each(|(y, o)| {
            let row = &d[y * w..y * w + w];
            for x in 0..w {
                o[x] = (0..5).map(|t| K5[t] * row[at(x, t, w)]).sum();
            }
        });
    let t = &tmp[..w * h];
    out[..w * h]
        .par_chunks_mut(w)
        .enumerate()
        .for_each(|(y, o)| {
            o.fill(0.0);
            for (i, k) in K5.iter().enumerate() {
                let r = &t[at(y, i, h) * w..][..w];
                for x in 0..w {
                    o[x] += k * r[x];
                }
            }
        });
}

fn power(r: f32, p: f32) -> f32 {
    if r <= 0.0 {
        0.0
    } else {
        pm::exp((p * pm::ln(r)).clamp(-60.0, 80.0))
    }
}

/// The weight of a candidate under rule `q`: a function of what is kept, never of the plane's pixels.
fn rule(q: usize, r: f32, p: f32, g: f32, c: f32, j: usize) -> f32 {
    match q {
        0 => power(r, p),
        1 => power(r, 0.5 * p),
        2 => power(r, 10.0), // 12 overflows the sums
        3 => power(r * ((c - 0.04) / 0.04).clamp(0.0, 1.0), p),
        4 | 6 => {
            if j <= LEFT_OUT {
                0.0
            } else {
                power(r, p)
            }
        }
        _ => power(r * 10.0 / g.max(1.0), p),
    }
}

fn insert<const N: usize>(list: &mut [Cand; N], c: Cand) {
    if c.r <= list[N - 1].r {
        return;
    }
    let at = list.iter().position(|e| c.r > e.r).unwrap();
    list[at..].rotate_right(1);
    list[at] = c;
}

fn planes_of(path: &Path, n: usize, pick: &[usize]) -> Vec<Vec<f32>> {
    let mut f = std::fs::File::open(path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
    pick.iter()
        .map(|p| {
            f.seek(SeekFrom::Start((p * n * 4) as u64)).unwrap();
            let mut b = vec![0u8; n * 4];
            f.read_exact(&mut b).unwrap();
            b.chunks_exact(4)
                .map(|c| f32::from_le_bytes(c.try_into().unwrap()))
                .collect()
        })
        .collect()
}

fn read(p: &Path) -> Vec<f32> {
    std::fs::read(p)
        .unwrap()
        .chunks_exact(4)
        .map(|c| f32::from_le_bytes(c.try_into().unwrap()))
        .collect()
}

fn write(p: &Path, v: &[f32]) {
    let mut f = std::io::BufWriter::new(std::fs::File::create(p).unwrap());
    for x in v {
        f.write_all(&x.to_le_bytes()).unwrap();
    }
}

struct Frame {
    sites: Vec<Vec<f32>>,
    lift: Vec<Pyramid>,
    r: Vec<Vec<f32>>,
    g: Vec<Vec<f32>>,
    c: Vec<Vec<f32>>,
    e0: Vec<Vec<f32>>, // the finest level's evidence in units of noise, brought to each level's grid
    sd: Vec<Vec<f32>>, // the noise of the luma coefficient, by the injected model
}

struct Ctx {
    sizes: Vec<LevelSize>,
    cfg: MergeConfig,
    betas: Vec<Vec<f32>>,
    dir: std::path::PathBuf,
    rect: String,
    pass: String,
}

impl Ctx {
    /// Everything the fold's rule reads of plane `j`, with the engine's operators in its order.
    fn frame(&self, j: usize, ws: &mut Workspace) -> Frame {
        let (w, h) = (self.sizes[0].width, self.sizes[0].height);
        let n = w * h;
        let nb = self.sizes.len() - 1;
        let mut v = planes_of(
            &self
                .dir
                .join(format!("p{}-f{j:03}-r{}.f32", self.pass, self.rect)),
            n,
            &[SITE_LIFT_SLOTS[1][0], 1, 2, SITE_LIFT_SLOTS[1][3], 12],
        );
        let var = v.pop().unwrap();
        let luma: Vec<f32> = v[1].iter().zip(&v[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        let (mut lp, mut gp, mut vp) = (
            Pyramid::zeros(&self.sizes),
            Pyramid::zeros(&self.sizes),
            Pyramid::zeros(&self.sizes),
        );
        lp.build(&luma, ws);
        gp.build_gaussian(&luma, ws);
        vp.build_gaussian(&var, ws);
        let mut lift: Vec<Pyramid> = (0..4).map(|_| Pyramid::zeros(&self.sizes)).collect();
        {
            let [a, b, c, d] = lift.get_disjoint_mut([0, 1, 2, 3]).unwrap();
            site_lift_forward(
                [&v[0], &v[1], &v[2], &v[3]],
                [
                    a.level_mut(0),
                    b.level_mut(0),
                    c.level_mut(0),
                    d.level_mut(0),
                ],
                w,
                h,
            );
        }
        for p in &mut lift {
            p.build_in_place(ws);
        }
        let mut tmp = vec![0f32; n + w];
        let (mut r, mut g, mut c, mut sd) = (vec![], vec![], vec![], vec![]);
        let mut e0: Vec<Vec<f32>> = vec![];
        let (mut ev, mut fine): (Vec<f32>, Vec<f32>) = (vec![], vec![]);
        for k in 0..nb {
            let s = self.sizes[k];
            let px = s.pixels();
            let sq: Vec<f32> = lp.level(k).iter().map(|l| l * l).collect();
            let mut e = vec![0f32; px];
            smooth5(&sq, s, &mut e, &mut tmp);
            let beta = self.betas[j][k];
            let vv = vp.level(k);
            let unit = |v: f32| (beta * v.max(0.0)).max(1.0);
            if k == 0 {
                ev = e.iter().zip(vv).map(|(e, v)| e / unit(*v)).collect();
                fine = e
                    .iter()
                    .zip(vv)
                    .map(|(e, v)| (e - beta * v.max(0.0)).max(0.0))
                    .collect();
            } else {
                let prev = self.sizes[k - 1];
                let (mut a, mut b) = (vec![0f32; px], vec![0f32; px]);
                reduce(&ev, prev, &mut a, &mut tmp);
                reduce(&fine, prev, &mut b, &mut tmp);
                ev = (0..px)
                    .map(|i| self.cfg.pooled_evidence_ratio * a[i] + e[i] / unit(vv[i]))
                    .collect();
                fine = b;
            }
            if k == 0 {
                e0.push(ev.clone());
            } else {
                let mut a = vec![0f32; px];
                reduce(&e0[k - 1], self.sizes[k - 1], &mut a, &mut tmp);
                e0.push(a);
            }
            let levels = (1u32 << (k + 1)) as f32 - 1.0;
            let gate = self.cfg.gate;
            r.push(
                (0..px)
                    .map(|i| {
                        let floor = gate * beta * vv[i].max(0.0);
                        (unit(vv[i]) * ev[i] / levels - floor).max(0.0) / floor.max(1.0) / 64.0
                    })
                    .collect::<Vec<f32>>(),
            );
            let gl = gp.level(k).to_vec();
            c.push(
                fine.iter()
                    .zip(&gl)
                    .map(|(f, g)| f.sqrt() / g.max(1.0))
                    .collect(),
            );
            g.push(gl);
            sd.push(vv.iter().map(|v| unit(*v).sqrt()).collect());
        }
        Frame {
            sites: v,
            lift,
            r,
            g,
            c,
            e0,
            sd,
        }
    }
}

/// Collapse the four lifted planes, undo the lift, clamp to what was captured.
fn finish(
    ctx: &Ctx,
    coef: &[Vec<f32>],
    lo: &[Vec<f32>],
    hi: &[Vec<f32>],
    ws: &mut Workspace,
) -> Vec<Vec<f32>> {
    let s = ctx.sizes[0];
    let mut p: Vec<Vec<f32>> = (0..4)
        .map(|c| {
            let mut pyr = Pyramid::zeros(&ctx.sizes);
            for (k, co) in coef.iter().enumerate() {
                pyr.level_mut(k)
                    .par_iter_mut()
                    .enumerate()
                    .for_each(|(i, o)| *o = co[4 * i + c]);
            }
            pyr.collapse(ws)
        })
        .collect();
    let [a, b, c, d] = p.get_disjoint_mut([0, 1, 2, 3]).unwrap();
    site_lift_inverse([a, b, c, d], s.width, s.height);
    for (c, p) in p.iter_mut().enumerate() {
        p.par_iter_mut()
            .enumerate()
            .for_each(|(i, v)| *v = v.clamp(lo[c][i], hi[c][i]));
    }
    p
}

/// The resolved coefficients of level `k` from totals, blended with the plain mean as the engine does.
fn resolve(num: &[f32], den: &[f32], mean: &[f32], blend: Option<&Vec<f32>>) -> Vec<f32> {
    let mut o = vec![0f32; num.len()];
    o.par_chunks_mut(4).enumerate().for_each(|(i, o)| {
        for c in 0..4 {
            let m = mean[4 * i + c];
            o[c] = if den[i] > 0.0 {
                let b = blend.map_or(1.0, |b| b[i]);
                m + b * (num[4 * i + c] / den[i] / SCALE - m)
            } else {
                m
            };
        }
    });
    o
}

struct Err {
    p99: f32,
    p999: f32,
    max: f32,
    share: f64,
}

/// Error over the inner part, all four green sites: DN at 99 and 99.9 %, the greatest, and the share of
/// values off by over 1 DN and over 1 %.
fn error(a: &[Vec<f32>], b: &[Vec<f32>], s: LevelSize) -> Err {
    const M: usize = 192;
    let mut d = vec![];
    let (mut bad, mut n) = (0u64, 0u64);
    for c in 0..4 {
        for y in M..s.height - M {
            for x in M..s.width - M {
                let i = y * s.width + x;
                let e = (a[c][i] - b[c][i]).abs();
                n += 1;
                bad += u64::from(e > 1.0 && e > 0.01 * b[c][i].abs());
                d.push(e);
            }
        }
    }
    let mut q = |f: f64| {
        let i = ((d.len() - 1) as f64 * f) as usize;
        *d.select_nth_unstable_by(i, f32::total_cmp).1
    };
    Err {
        p99: q(0.99),
        p999: q(0.999),
        max: q(1.0),
        share: 100.0 * bad as f64 / n as f64,
    }
}

fn main() {
    rayon::ThreadPoolBuilder::new()
        .num_threads(8)
        .build_global()
        .unwrap();
    let a: Vec<String> = std::env::args().skip(1).collect();
    let num_of = |i: usize| a[i].parse::<usize>().unwrap();
    let (w, h, x0, y0) = (num_of(2), num_of(3), num_of(4), num_of(5));
    let out = Path::new(&a[6]).to_path_buf();
    std::fs::create_dir_all(&out).unwrap();
    let places: Vec<[usize; 2]> = a[7..]
        .iter()
        .filter(|p| p.contains(','))
        .map(|p| {
            let (x, y) = p.split_once(',').unwrap();
            [
                x.parse::<usize>().unwrap() / 2 - x0,
                y.parse::<usize>().unwrap() / 2 - y0,
            ]
        })
        .collect();
    let dir = Path::new(&a[0]).to_path_buf();
    let notes = std::fs::read_to_string(dir.join("notes.txt")).unwrap();
    let betas: Vec<Vec<f32>> = notes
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
    let sizes = level_sizes(w, h, cfg.bands);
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
    if a.get(7).is_some_and(|v| v == "skyline" || v == "stored") {
        return skyline::run(&ctx, &a, &out);
    }
    if a.get(7).is_some_and(|v| v == "fan") {
        return fan::run(&ctx, &a);
    }
    println!(
        "rect {} of {w} x {h}, {count} planes, {} levels",
        a[1],
        sizes.len()
    );
    let blend: Vec<Option<Vec<f32>>> = (0..=nb)
        .map(|k| {
            let p = dir.join(format!("finish3-blend{k}-r{}.f32", a[1]));
            p.exists().then(|| read(&p))
        })
        .collect();

    // 1 and 2. One pass over the planes.
    let zeros = |m: usize| {
        sizes
            .iter()
            .map(|s| vec![0f32; m * s.pixels()])
            .collect::<Vec<_>>()
    };
    let mut tot: Vec<Totals> = RULES[..SIMPLE]
        .iter()
        .map(|_| Totals {
            num: zeros(4),
            den: zeros(1),
        })
        .collect();
    let (mut usum, mut usum_out) = (zeros(4), zeros(4));
    let mut keep: Vec<Vec<Keep>> = sizes[..nb]
        .iter()
        .map(|s| vec![Keep::default(); s.pixels()])
        .collect();
    let mut bounds = [
        vec![vec![f32::MAX; n]; 4],
        vec![vec![f32::MIN; n]; 4],
        vec![vec![f32::MAX; n]; 4],
        vec![vec![f32::MIN; n]; 4],
    ];
    let (mut admitted, mut writes) = (vec![0u64; nb], vec![0u64; nb]);
    let mut spent = [0f64; 3];
    for j in 0..count {
        let t = Instant::now();
        let f = ctx.frame(j, &mut ws);
        spent[0] += t.elapsed().as_secs_f64();
        let t = Instant::now();
        let mut coarse: Vec<Vec<f32>> = vec![];
        for k in 0..=nb {
            let px = sizes[k].pixels();
            let p = if k < nb {
                ctx.cfg.exponent_at(k, nb)
            } else {
                0.0
            };
            let l: Vec<&[f32]> = f.lift.iter().map(|p| p.level(k)).collect();
            for (us, on) in [(&mut usum[k], true), (&mut usum_out[k], j > LEFT_OUT)] {
                if on {
                    us.par_chunks_mut(4)
                        .enumerate()
                        .for_each(|(i, u)| (0..4).for_each(|c| u[c] += l[c][i]));
                }
            }
            for (q, t) in tot.iter_mut().enumerate() {
                let wt: Vec<f32> = if k < nb {
                    (0..px)
                        .into_par_iter()
                        .map(|i| rule(q, f.r[k][i], p, f.g[k][i], f.c[k][i], j))
                        .collect()
                } else {
                    let mut o = vec![0f32; px];
                    let mut tmp = vec![0f32; sizes[nb - 1].pixels() + w];
                    reduce(&coarse[q], sizes[nb - 1], &mut o, &mut tmp);
                    o
                };
                t.num[k]
                    .par_chunks_mut(4)
                    .zip(t.den[k].par_iter_mut())
                    .enumerate()
                    .for_each(|(i, (o, d))| {
                        *d += wt[i];
                        (0..4).for_each(|c| o[c] += wt[i] * (l[c][i] * SCALE));
                    });
                if k + 1 == nb {
                    coarse.push(wt);
                }
            }
        }
        for (c, s) in f.sites.iter().enumerate() {
            let [lo, hi, lo2, hi2] = &mut bounds;
            for (b, up, on) in [
                (lo, false, true),
                (hi, true, true),
                (lo2, false, j > LEFT_OUT),
                (hi2, true, j > LEFT_OUT),
            ] {
                if on {
                    b[c].par_iter_mut()
                        .zip(s)
                        .for_each(|(b, v)| *b = if up { b.max(*v) } else { b.min(*v) });
                }
            }
        }
        spent[1] += t.elapsed().as_secs_f64();
        let t = Instant::now();
        for k in 0..nb {
            let p = ctx.cfg.exponent_at(k, nb);
            let l: Vec<&[f32]> = f.lift.iter().map(|p| p.level(k)).collect();
            let (ad, wr) = keep[k]
                .par_iter_mut()
                .enumerate()
                .map(|(i, e)| {
                    let r = f.r[k][i];
                    if r <= 0.0 {
                        e.run.v = 0.0;
                        return (0u64, 0u64);
                    }
                    e.admitted += 1;
                    let wt = power(r, p);
                    let c = Cand {
                        r,
                        g: f.g[k][i],
                        c: f.c[k][i],
                        w: wt,
                        v: r,
                        j: j as u16,
                        n: 1,
                        l: [0, 1, 2, 3].map(|q| wt * (l[q][i] * SCALE)),
                    };
                    let mut wr = u64::from(r > e.top[KMAX - 1].r);
                    insert(&mut e.top, c);
                    // A run ends where the evidence has fallen to half its peak and risen to twice the valley.
                    let run = &mut e.run;
                    if run.n > 0 && run.v < 0.5 * run.r && r > 2.0 * run.v {
                        let done = *run;
                        *run = c;
                        insert(&mut e.modes, done);
                        wr += 1;
                    } else if run.n == 0 {
                        *run = c;
                    } else {
                        run.w += wt;
                        run.n += 1;
                        (0..4).for_each(|q| run.l[q] += c.l[q]);
                        if r > run.r {
                            (run.r, run.g, run.c, run.j, run.v) = (r, c.g, c.c, c.j, r);
                        } else {
                            run.v = run.v.min(r);
                        }
                    }
                    (1, wr)
                })
                .reduce(|| (0, 0), |a, b| (a.0 + b.0, a.1 + b.1));
            admitted[k] += ad;
            writes[k] += wr;
        }
        spent[2] += t.elapsed().as_secs_f64();
    }
    keep.iter_mut().for_each(|l| {
        l.par_iter_mut().for_each(|e| {
            let run = e.run;
            if run.n > 0 {
                insert(&mut e.modes, run);
            }
        });
    });
    println!(
        "seconds over {count} planes: read and analyse {:.1}, seven folds {:.1}, both lists {:.1}",
        spent[0], spent[1], spent[2]
    );
    for k in 0..nb {
        let px = sizes[k].pixels() as f64;
        let mut full: Vec<u16> = keep[k].iter().map(|e| e.admitted).collect();
        full.sort_unstable();
        let modes: f64 = keep[k]
            .iter()
            .map(|e| e.modes.iter().filter(|m| m.n > 0).count() as f64)
            .sum::<f64>()
            / px;
        println!(
            "level {k}: planes over the gate at a place, mean {:.1}, median {}, 99 % {}; runs kept {:.2}; list writes a plane and place {:.4}",
            admitted[k] as f64 / px,
            full[full.len() / 2],
            full[full.len() * 99 / 100],
            modes,
            writes[k] as f64 / px / count as f64
        );
    }

    // 3. The truths, the default held against the device, then every list under every rule.
    let mean: Vec<Vec<f32>> = usum
        .iter()
        .map(|u| u.iter().map(|v| v / count as f32).collect())
        .collect();
    let mean_out: Vec<Vec<f32>> = usum_out
        .iter()
        .map(|u| {
            u.iter()
                .map(|v| v / (count - 1 - LEFT_OUT) as f32)
                .collect()
        })
        .collect();
    let coef_true: Vec<Vec<Vec<f32>>> = (0..SIMPLE)
        .map(|q| {
            let m = if q == 6 { &mean_out } else { &mean };
            (0..=nb)
                .map(|k| resolve(&tot[q].num[k], &tot[q].den[k], &m[k], blend[k].as_ref()))
                .collect()
        })
        .collect();
    let [lo, hi, lo2, hi2] = &bounds;
    let truth: Vec<Vec<Vec<f32>>> = (0..SIMPLE)
        .map(|q| {
            if q == 6 {
                finish(&ctx, &coef_true[q], lo2, hi2, &mut ws)
            } else {
                finish(&ctx, &coef_true[q], lo, hi, &mut ws)
            }
        })
        .collect();
    let dev = planes_of(
        &dir.join(format!("finish3-r{}.f32", a[1])),
        n,
        &SITE_LIFT_SLOTS[1],
    );
    let say = |name: &str, e: Err| {
        println!(
            "{name}: 99 % {:.3} DN, 99.9 % {:.2} DN, most {:.0} DN, over 1 DN and 1 %: {:.4} %",
            e.p99, e.p999, e.max, e.share
        )
    };
    say(
        "the default here against the device's own planes",
        error(&truth[0], &dev, sizes[0]),
    );
    let mut moved = dev.clone();
    moved.iter_mut().for_each(|p| p.rotate_right(1));
    say(
        "the same with the device's planes moved by one (must fail)",
        error(&truth[0], &moved, sizes[0]),
    );
    for q in 1..SIMPLE {
        say(
            &format!("rule '{}' moves the picture by", RULES[q]),
            error(&truth[q], &truth[0], sizes[0]),
        );
    }
    let decide = |q: usize, kk: usize, runs: bool, whole_from: usize| -> Vec<Vec<f32>> {
        (0..=nb)
            .map(|k| {
                if k >= whole_from || k == nb {
                    return coef_true[q][k].clone(); // every plane is kept at these levels
                }
                let p = ctx.cfg.exponent_at(k, nb);
                let px = sizes[k].pixels();
                let (mut num, mut den) = (vec![0f32; 4 * px], vec![0f32; px]);
                num.par_chunks_mut(4)
                    .zip(den.par_iter_mut())
                    .enumerate()
                    .for_each(|(i, (o, d))| {
                        let e = &keep[k][i];
                        let list: &[Cand] = if runs { &e.modes[..kk] } else { &e.top[..kk] };
                        // What the list does not hold is known as one sum under today's rule.
                        let (mut rw, mut rl, mut last) = (tot[0].den[k][i], [0f32; 4], 1f32);
                        (0..4).for_each(|c| rl[c] = tot[0].num[k][4 * i + c]);
                        for m in list.iter().filter(|m| m.n > 0) {
                            let was = rule(0, m.r, p, m.g, m.c, m.j as usize);
                            let s = if was > 0.0 {
                                rule(q, m.r, p, m.g, m.c, m.j as usize) / was
                            } else {
                                0.0
                            };
                            *d += s * m.w;
                            rw -= m.w;
                            for c in 0..4 {
                                o[c] += s * m.l[c];
                                rl[c] -= m.l[c];
                            }
                            last = s;
                        }
                        if rw > 1e-6 * tot[0].den[k][i] {
                            *d += last * rw;
                            (0..4).for_each(|c| o[c] += last * rl[c]);
                        }
                    });
                let m = if q == 6 { &mean_out[k] } else { &mean[k] };
                resolve(&num, &den, m, blend[k].as_ref())
            })
            .collect()
    };
    for whole_from in [8, 4, 3] {
        for runs in [false, true] {
            for kk in [1, 2, 3, 4, 6, 8] {
                if kk > if runs { MMAX } else { KMAX } {
                    continue;
                }
                for q in 0..SIMPLE {
                    let (l, u) = if q == 6 { (lo2, hi2) } else { (lo, hi) };
                    let p = finish(&ctx, &decide(q, kk, runs, whole_from), l, u, &mut ws);
                    let mut line = format!(
                        "lists: {} {kk}, every plane from level {whole_from}, '{}'",
                        if runs { "runs" } else { "planes" },
                        RULES[q]
                    );
                    if whole_from == 4 && kk == 4 && q == 3 {
                        for pl in &places {
                            let at = |v: &[Vec<f32>]| box9(v, *pl, w);
                            line += &format!(
                                " [{},{}: {:.1} for {:.1}]",
                                2 * (pl[0] + x0),
                                2 * (pl[1] + y0),
                                at(&p),
                                at(&truth[q])
                            );
                        }
                    }
                    say(&line, error(&p, &truth[q], sizes[0]));
                }
            }
        }
    }
    // How much of the answer a rule that only takes evidence away can certify: the weight outside the list
    // can only shrink, so its share of today's weight bounds the error.
    for k in 0..nb {
        let p = ctx.cfg.exponent_at(k, nb);
        let mut line = format!(
            "level {k}: places where what the list misses is certainly under 1 % of the weight"
        );
        for q in [0, 3] {
            for kk in [2, 4, 8] {
                let ok = (0..sizes[k].pixels())
                    .into_par_iter()
                    .filter(|i| {
                        let e = &keep[k][*i];
                        let (mut held, mut new) = (0f32, 0f32);
                        for m in e.top[..kk].iter().filter(|m| m.n > 0) {
                            held += m.w;
                            new += rule(q, m.r, p, m.g, m.c, m.j as usize);
                        }
                        let rest = (tot[0].den[k][*i] - held).max(0.0);
                        tot[0].den[k][*i] == 0.0 || rest <= 0.01 * (new + rest)
                    })
                    .count();
                line += &format!(
                    "; '{}' {kk} planes {:.1} %",
                    RULES[q],
                    100.0 * ok as f64 / sizes[k].pixels() as f64
                );
            }
        }
        println!("{line}");
    }

    // 4. Receipts: the transpose of the collapse, then one more pass over the planes.
    let t = Instant::now();
    let adj: Vec<Vec<Vec<f32>>> = places.iter().map(|p| adjoint(&sizes, *p)).collect();
    println!(
        "adjoints of {} places in {:.3} s",
        places.len(),
        t.elapsed().as_secs_f64()
    );
    let mut paid = vec![vec![vec![0f64; nb + 1]; count]; places.len()];
    for j in 0..count {
        let f = ctx.frame(j, &mut ws);
        let mut base = vec![];
        for k in 0..=nb {
            let wt: Vec<f32> = if k < nb {
                let p = ctx.cfg.exponent_at(k, nb);
                f.r[k].par_iter().map(|r| power(*r, p)).collect()
            } else {
                let mut o = vec![0f32; sizes[k].pixels()];
                let mut tmp = vec![0f32; sizes[nb - 1].pixels() + w];
                reduce(&base, sizes[nb - 1], &mut o, &mut tmp);
                o
            };
            let l = f.lift[0].level(k);
            for (q, ad) in adj.iter().enumerate() {
                let mut s = 0f64;
                for (i, a) in ad[k].iter().enumerate().filter(|(_, a)| **a != 0.0) {
                    let (d, b) = (tot[0].den[k][i], blend[k].as_ref().map_or(1.0, |b| b[i]));
                    let m = 1.0 / count as f32;
                    let share = if d > 0.0 {
                        b * wt[i] / d + (1.0 - b) * m
                    } else {
                        m
                    };
                    s += f64::from(*a) * f64::from(share) * f64::from(l[i]);
                }
                paid[q][j][k] = s;
            }
            base = wt;
        }
    }
    // The collapse of the lifted mean, before the lift is undone and before the clamp.
    let mut pyr = Pyramid::zeros(&sizes);
    for k in 0..=nb {
        pyr.level_mut(k)
            .iter_mut()
            .enumerate()
            .for_each(|(i, o)| *o = coef_true[0][k][4 * i]);
    }
    let raw = pyr.collapse(&mut ws);
    for (q, p) in places.iter().enumerate() {
        let total: f64 = paid[q].iter().flatten().sum();
        println!(
            "receipt {},{}: the planes' shares add to {total:.3} DN; the fold before its clamp {:.3}; after it {:.3}; least and greatest captured {:.1}, {:.1}",
            2 * (p[0] + x0),
            2 * (p[1] + y0),
            box9(std::slice::from_ref(&raw), *p, w),
            box9(&truth[0], *p, w),
            box9(lo, *p, w),
            box9(hi, *p, w)
        );
        let by: Vec<f64> = (0..=nb)
            .map(|k| paid[q].iter().map(|l| l[k]).sum())
            .collect();
        println!(
            "   by level {:?}",
            by.iter()
                .map(|v| (v * 10.0).round() / 10.0)
                .collect::<Vec<_>>()
        );
        let mut order: Vec<(usize, f64)> =
            paid[q].iter().map(|l| l.iter().sum()).enumerate().collect();
        order.sort_by(|a, b| b.1.abs().total_cmp(&a.1.abs()));
        println!(
            "   by plane {}",
            order[..10]
                .iter()
                .map(|(j, v)| format!("{j}: {v:+.1}"))
                .collect::<Vec<_>>()
                .join(", ")
        );
        let blocks: Vec<String> = (0..count)
            .step_by(10)
            .map(|b| {
                format!(
                    "{b}: {:+.1}",
                    paid[q][b..(b + 10).min(count)]
                        .iter()
                        .flatten()
                        .sum::<f64>()
                )
            })
            .collect();
        println!("   by ten planes {}", blocks.join(", "));
    }

    // What the later probes read: runs, totals, mean, blend, bounds, truths.
    for k in 0..nb {
        let v: Vec<f32> = keep[k]
            .iter()
            .flat_map(|e| {
                let mut held = [0f32; 5];
                for m in &e.modes[..4] {
                    held[0] += m.w;
                    (0..4).for_each(|c| held[c + 1] += m.l[c]);
                }
                e.modes[..4]
                    .iter()
                    .flat_map(|m| {
                        let d = m.w.max(1e-38);
                        [
                            m.r,
                            m.g,
                            m.c,
                            m.w,
                            f32::from(m.j),
                            f32::from(m.n),
                            m.l[0] / d / SCALE,
                            m.l[1] / d / SCALE,
                            m.l[2] / d / SCALE,
                            m.l[3] / d / SCALE,
                        ]
                    })
                    .collect::<Vec<f32>>()
            })
            .collect();
        write(&out.join(format!("runs{k}.f32")), &v);
    }
    for k in 0..=nb {
        write(&out.join(format!("num{k}.f32")), &tot[0].num[k]);
        write(&out.join(format!("den{k}.f32")), &tot[0].den[k]);
        write(&out.join(format!("mean{k}.f32")), &mean[k]);
    }
    for (name, v) in [
        ("lo", lo),
        ("hi", hi),
        ("truth0", &truth[0]),
        ("truth3", &truth[3]),
    ] {
        write(&out.join(format!("{name}.f32")), &v.concat());
    }
}

/// Mean of a 9 x 9 box over the given planes.
fn box9(v: &[Vec<f32>], p: [usize; 2], w: usize) -> f32 {
    let mut s = 0f64;
    for pl in v {
        for y in p[1] - 4..=p[1] + 4 {
            for x in p[0] - 4..=p[0] + 4 {
                s += f64::from(pl[y * w + x]);
            }
        }
    }
    (s / (81 * v.len()) as f64) as f32
}

/// The weight of every coefficient of every level in the mean of the 9 x 9 box at `p`.
fn adjoint(sizes: &[LevelSize], p: [usize; 2]) -> Vec<Vec<f32>> {
    let s = sizes[0];
    let mut v = vec![vec![0f32; s.pixels()]];
    for y in p[1] - 4..=p[1] + 4 {
        for x in p[0] - 4..=p[0] + 4 {
            v[0][y * s.width + x] = 1.0 / 81.0;
        }
    }
    // The taps of `expand`: 1 6 1 over 8 on even samples, the mean of two on odd ones, edges repeated.
    let taps = |x: usize, n: usize| -> [(usize, f32); 3] {
        let m = x / 2;
        let up = (m + 1).min(n - 1);
        if x % 2 == 0 {
            [(m.saturating_sub(1), 0.125), (m, 0.75), (up, 0.125)]
        } else {
            [(m, 0.5), (up, 0.5), (m, 0.0)]
        }
    };
    for k in 1..sizes.len() {
        let (f, c) = (sizes[k - 1], sizes[k]);
        let mut o = vec![0f32; c.pixels()];
        for (i, a) in v[k - 1].iter().enumerate().filter(|(_, a)| **a != 0.0) {
            for (y, wy) in taps(i / f.width, c.height) {
                for (x, wx) in taps(i % f.width, c.width) {
                    o[y * c.width + x] += a * wy * wx;
                }
            }
        }
        v.push(o);
    }
    v
}

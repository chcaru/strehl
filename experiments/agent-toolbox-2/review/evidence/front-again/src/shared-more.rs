// The synthesis probe's shared.rs with three more kinds of evidence a plane (marked REVIEW), for bin/more.rs.
use rayon::prelude::*;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::Path;
use std::time::Instant;
use strehl_core::portable_math as pm;
use strehl_core::pyramid::{
    LevelSize, MergeConfig, Pyramid, SITE_LIFT_SLOTS, Workspace, level_sizes, reduce,
    site_lift_forward, site_lift_inverse,
};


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
    own: Vec<Vec<f32>>,  // REVIEW: today's `r` from this level's evidence alone
    low: Vec<Vec<f32>>,  // REVIEW: today's `r` over a gate of half the height
    pool: Vec<Vec<f32>>, // REVIEW: today's `r` after the kernels probe's floor (contrast of the pooled evidence)
    even: Vec<Vec<f32>>, // REVIEW: today's `r` with every finer level counted alike (ratio 1 for 2)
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
        let (mut own, mut low, mut even, mut ev1) = (vec![], vec![], vec![], Vec::<f32>::new());
        let mut pool = vec![];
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
            let one: Vec<f32> = (0..px).map(|i| e[i] / unit(vv[i])).collect();
            if k == 0 {
                ev1 = one.clone();
            } else {
                let mut a = vec![0f32; px];
                reduce(&ev1, self.sizes[k - 1], &mut a, &mut tmp);
                ev1 = a.iter().zip(&one).map(|(a, b)| a + b).collect();
            }
            let over = |v: &[f32], levels: f32, gate: f32| -> Vec<f32> {
                (0..px)
                    .map(|i| {
                        let floor = gate * beta * vv[i].max(0.0);
                        (unit(vv[i]) * v[i] / levels - floor).max(0.0) / floor.max(1.0) / 64.0
                    })
                    .collect()
            };
            own.push(over(&one, 1.0, gate));
            let light = gp.level(k);
            let cut: Vec<f32> = (0..px)
                .map(|i| {
                    let (e, l) = (ev[i] / levels, light[i].max(1.0));
                    if light[i] <= 0.0 || e <= 1.0 {
                        return 0.0;
                    }
                    let detail = ((e - 1.0) * unit(vv[i])).sqrt();
                    ev[i] * ((detail / l - 0.04) / 0.04).clamp(0.0, 1.0)
                })
                .collect();
            pool.push(over(&cut, levels, gate));
            low.push(over(&ev, levels, 0.5 * gate));
            even.push(over(&ev1, (k + 1) as f32, gate));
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
            own,
            low,
            pool,
            even,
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


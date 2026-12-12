//! Review of lane matched-fusion's criterion-0 plant (not the lane's code).
//! The same plant as `pyramid-lifted-arm-plant.rs` (functions copied so the
//! lane's file stays as committed), with: a flat-depth variant (for a
//! known-right arm, the per-frequency matched filter with the true transfer),
//! the butterfly's measured width law as an alternative, a dense variant for
//! criterion 0b on planted sub-stacks, and every output dumped as raw f32 for
//! scoring outside (per ring, per tile and ring, as fold.md asks).
//!
//! Kept here as a record, not compiled. To run: copy it to
//! `crates/strehl-core/src/`, add `#[cfg(test)] #[path = "pyramid-lifted-arm-review.rs"]
//! mod lifted_arm_review;` beside `lifted_arm_plant` in `pyramid.rs`, then
//!
//! ```text
//! REVIEW_PLANT_DUMP=<dir> cargo test --release --locked -p strehl-core --lib review_plant_dump -- --ignored --nocapture
//! ```

use super::lifted_arm_tests::site_of;
use super::*;
use std::io::Write as _;

const MEAN: f32 = 229.0;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    }
    fn gauss(&mut self) -> f64 {
        let (u, v) = (self.next(), self.next());
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }
}

/// The lane's width law (`lane`) or the butterfly's measured diffraction law
/// (fusion.md 3.3: `EW = 1.003 / (nu (1 - nu))`, `f_c = 0.670`, `s = EW / sqrt(pi)`).
fn width_planes(f: f64, measured: bool) -> f64 {
    if measured {
        let nu = f / 0.670;
        1.003 / (nu * (1.0 - nu)) / std::f64::consts::PI.sqrt()
    } else {
        1.47 + 0.336 / f
    }
}

fn texture(fw: usize, fh: usize, seed: u64, measured: bool) -> Vec<(f64, Vec<f32>)> {
    let mut rng = Rng(seed | 1);
    let bins = 16usize;
    let (f0, f1) = (0.03f64, 0.48f64);
    let mut out: Vec<(f64, Vec<f64>)> = (0..bins)
        .map(|b| {
            let fc = f0 * (f1 / f0).powf((b as f64 + 0.5) / bins as f64);
            (width_planes(fc, measured), vec![0.0; fw * fh])
        })
        .collect();
    for _ in 0..360 {
        let t = rng.next();
        let f = f0 * (f1 / f0).powf(t);
        let b = ((t * bins as f64) as usize).min(bins - 1);
        let th = std::f64::consts::PI * rng.next();
        let ph = std::f64::consts::TAU * rng.next();
        let amp = f.powf(-1.5) * (1.0 - f / 0.67).max(0.0);
        let (kx, ky) = (
            std::f64::consts::TAU * f * th.cos(),
            std::f64::consts::TAU * f * th.sin(),
        );
        let img = &mut out[b].1;
        for y in 0..fh {
            for x in 0..fw {
                img[y * fw + x] += amp * (kx * x as f64 + ky * y as f64 + ph).sin();
            }
        }
    }
    let total: Vec<f64> = (0..fw * fh)
        .map(|i| out.iter().map(|(_, v)| v[i]).sum())
        .collect();
    let rms = (total.iter().map(|v| v * v).sum::<f64>() / total.len() as f64).sqrt();
    let scale = 0.3 * f64::from(MEAN) / rms;
    out.into_iter()
        .map(|(s, v)| (s, v.into_iter().map(|x| (x * scale) as f32).collect()))
        .collect()
}

/// Depth: `None` the lane's rough surface, `Some(d)` flat at plane `d`.
fn depth(fw: usize, fh: usize, flat: Option<f32>, seed: u64) -> Vec<f32> {
    if let Some(d) = flat {
        return vec![d; fw * fh];
    }
    let mut rng = Rng(seed | 1);
    let mut d = vec![0f64; fw * fh];
    for _ in 0..24 {
        let f = (1.0 / 160.0) + rng.next() * (1.0 / 48.0);
        let th = std::f64::consts::PI * rng.next();
        let ph = std::f64::consts::TAU * rng.next();
        let (kx, ky) = (
            std::f64::consts::TAU * f * th.cos(),
            std::f64::consts::TAU * f * th.sin(),
        );
        for y in 0..fh {
            for x in 0..fw {
                d[y * fw + x] += (kx * x as f64 + ky * y as f64 + ph).sin();
            }
        }
    }
    let rms = (d.iter().map(|v| v * v).sum::<f64>() / d.len() as f64).sqrt();
    d.iter().map(|v| (20.0 + 2.5 * v / rms) as f32).collect()
}

/// Plane at focus position `k` (in planes, may be fractional).
fn plane(
    tex: &[(f64, Vec<f32>)],
    dep: &[f32],
    w: usize,
    h: usize,
    k: f64,
    nm: f64,
    rng: &mut Rng,
) -> Vec<Vec<f32>> {
    let fw = 2 * w;
    let full: Vec<f32> = (0..fw * 2 * h)
        .map(|i| {
            let dz = k - f64::from(dep[i]);
            let v: f64 = tex
                .iter()
                .map(|(s, t)| (-dz * dz / (2.0 * s * s)).exp() * f64::from(t[i]))
                .sum();
            MEAN + v as f32
        })
        .collect();
    (0..12)
        .map(|slot| {
            let (dx, dy) = site_of(slot);
            (0..w * h)
                .map(|q| {
                    let s = full[(2 * (q / w) + dy) * fw + 2 * (q % w) + dx];
                    let sd = (nm * (0.404 * f64::from(s.max(0.0)) + 1.78)).sqrt();
                    s + (sd * rng.gauss()) as f32
                })
                .collect()
        })
        .collect()
}

fn green_full(planes: &[Vec<f32>], w: usize, h: usize) -> Vec<f32> {
    let fw = 2 * w;
    let mut img = vec![0f32; fw * 2 * h];
    for slot in [4usize, 1, 2, 11] {
        let (dx, dy) = site_of(slot);
        for q in 0..w * h {
            img[(2 * (q / w) + dy) * fw + 2 * (q % w) + dx] = planes[slot][q];
        }
    }
    img
}

fn write(dir: &std::path::Path, name: &str, v: &[f32]) {
    let mut f = std::io::BufWriter::new(std::fs::File::create(dir.join(name)).unwrap());
    for x in v {
        f.write_all(&x.to_le_bytes()).unwrap();
    }
}

fn fold(frames: &[Vec<Vec<f32>>], w: usize, h: usize, nm: f64, arm: Option<LiftedExponent>) -> Vec<f32> {
    let cfg = MergeConfig::default();
    let mut m = BandMerge::new(w, h, 12, cfg)
        .with_site_lift(true)
        .with_lifted_arm(arm);
    let sizes = m.sizes().to_vec();
    let n = sizes[0].pixels();
    let var = vec![(0.5 * nm * (0.404 * f64::from(MEAN) + 1.78)) as f32; n];
    let mut fws = FrameWorkspace::new(&sizes, 12);
    for f in frames {
        let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
        let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        fws.next_frame();
        m.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
    }
    let out = m.finish(&mut Workspace::new(m.sizes()));
    green_full(&out, w, h)
}

#[test]
#[ignore = "a review measurement: dumps planted stacks and fold outputs"]
fn review_plant_dump() {
    let dir = std::path::PathBuf::from(std::env::var("REVIEW_PLANT_DUMP").expect("REVIEW_PLANT_DUMP"));
    std::fs::create_dir_all(&dir).unwrap();
    let (w, h) = (256usize, 256usize);
    let (fw, fh) = (2 * w, 2 * h);
    let arms: [(&str, Option<LiftedExponent>); 5] = [
        ("a0", None),
        ("p1g", Some(LiftedExponent { p: 1.0, levels: 2, gain: true })),
        ("p1n", Some(LiftedExponent { p: 1.0, levels: 2, gain: false })),
        ("p2g", Some(LiftedExponent { p: 2.0, levels: 2, gain: true })),
        ("mean", Some(LiftedExponent { p: 0.05, levels: 2, gain: true })),
    ];
    // (name, noise multiplier, flat depth or rough, measured width law,
    //  plane spacing, number of sub-stacks (1, or 4 interleaved), dump planes)
    let variants: [(&str, f64, Option<f32>, bool, f64, usize, bool); 8] = [
        ("rough-n", 0.1, None, false, 1.0, 1, false),
        ("rough-b", 0.001, None, false, 1.0, 1, false),
        ("flat-n", 0.1, Some(20.37), false, 1.0, 1, true),
        ("flat-b", 0.001, Some(20.37), false, 1.0, 1, true),
        ("mrough-n", 0.1, None, true, 1.0, 1, false),
        ("mrough-b", 0.001, None, true, 1.0, 1, false),
        ("dflat-n", 0.1, Some(20.37), false, 0.25, 4, true),
        ("drough-n", 0.1, None, false, 0.25, 4, false),
    ];
    let mut meta = String::new();
    for (name, nm, flat, measured, spacing, subs, dump_planes) in variants {
        let tex = texture(fw, fh, 7, measured);
        let dep = depth(fw, fh, flat, 11);
        let truth: Vec<f32> = (0..fw * fh)
            .map(|i| MEAN + tex.iter().map(|(_, t)| t[i]).sum::<f32>())
            .collect();
        write(&dir, &format!("{name}-truth.f32"), &truth);
        let mut rng = Rng(1234567);
        let total = ((40.0 / spacing).round() as usize) + 1;
        let all: Vec<(f64, Vec<Vec<f32>>)> = (0..total)
            .map(|i| {
                let k = i as f64 * spacing;
                (k, plane(&tex, &dep, w, h, k, nm, &mut rng))
            })
            .collect();
        for r in 0..subs {
            let frames: Vec<Vec<Vec<f32>>> = all
                .iter()
                .enumerate()
                .filter(|(i, _)| i % subs == r)
                .map(|(_, (_, f))| f.clone())
                .collect();
            let ks: Vec<f64> = all
                .iter()
                .enumerate()
                .filter(|(i, _)| i % subs == r)
                .map(|(_, (k, _))| *k)
                .collect();
            meta.push_str(&format!(
                "{name} sub {r} nm {nm} flat {flat:?} measured {measured} planes {} k {:?}\n",
                ks.len(),
                ks
            ));
            for (an, a) in arms {
                let out = fold(&frames, w, h, nm, a);
                write(&dir, &format!("{name}-s{r}-{an}.f32"), &out);
                println!("{name} sub {r} {an} done");
            }
            if dump_planes {
                for (j, f) in frames.iter().enumerate() {
                    write(&dir, &format!("{name}-s{r}-plane{j:03}.f32"), &green_full(f, w, h));
                }
            }
        }
        // the bins' widths, for the oracle
        let widths: Vec<f64> = tex.iter().map(|(s, _)| *s).collect();
        meta.push_str(&format!("{name} widths {widths:?}\n"));
    }
    std::fs::write(dir.join("meta.txt"), meta).unwrap();
}

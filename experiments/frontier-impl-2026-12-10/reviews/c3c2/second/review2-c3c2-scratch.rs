//! Reviewer of lane c3c2, second review (scratch; not a product path).
//! Planted controls on the reworked probe with an independent scene model
//! (diffraction MTF, geometric defocus disc) and noise-model errors.
//!
//!   synth            the planted controls
use std::path::PathBuf;
use strehl_cli::aperture_check_cmd::{C64, fft2_any, freq};
use strehl_cli::stillness::{self, FramePowers, Probe};
use strehl_core::noise::{Levels, NoiseModel, PlaneNoise, Provenance};

struct Rng(u64);
impl Rng {
    fn u(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    }
    fn g(&mut self) -> f64 {
        let (a, b) = (self.u(), self.u());
        (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos()
    }
}

fn j1(x: f64) -> f64 {
    let (mut term, mut sum) = (x / 2.0, 0.0);
    for k in 0..60 {
        sum += term;
        term *= -(x / 2.0) * (x / 2.0) / ((k + 1) as f64 * (k + 2) as f64);
    }
    sum
}

#[derive(Clone, Copy)]
enum Blur {
    None,
    Gauss(f64),
    Disc(f64),
}

const N: usize = 2048;
const GAIN_E_PER_DN: f64 = 3.15;

fn base(seed: u64) -> Vec<C64> {
    let mut r = Rng(seed | 1);
    let mut x: Vec<C64> = (0..N * N).map(|_| C64 { re: r.g(), im: 0.0 }).collect();
    fft2_any(&mut x, N, false);
    x
}

/// 1/f scene through a diffraction MTF of cutoff `fc` (cycles/px), blurred.
fn field(b: &[C64], fc: f64, blur: Blur) -> Vec<f64> {
    let mut x = b.to_vec();
    for y in 0..N {
        for xx in 0..N {
            let (fy, fx) = (freq(y, N), freq(xx, N));
            let f = fy.hypot(fx);
            let mut h = if f == 0.0 { 0.0 } else { 1.0 / (1.0 + f / 0.03) };
            let v = (f / fc).min(1.0);
            h *= (2.0 / std::f64::consts::PI) * (v.acos() - v * (1.0 - v * v).sqrt());
            h *= match blur {
                Blur::None => 1.0,
                Blur::Gauss(s) => (-2.0 * std::f64::consts::PI.powi(2) * s * s * f * f).exp(),
                Blur::Disc(r) => {
                    let a = 2.0 * std::f64::consts::PI * f * r;
                    if a < 1e-9 { 1.0 } else { 2.0 * j1(a) / a }
                }
            };
            let c = &mut x[y * N + xx];
            c.re *= h;
            c.im *= h;
        }
    }
    fft2_any(&mut x, N, true);
    x.iter().map(|v| v.re).collect()
}

fn sd(v: &[f64]) -> f64 {
    let m = v.iter().sum::<f64>() / v.len() as f64;
    (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / v.len() as f64).sqrt()
}

/// `ramp`: illumination from 0.1 to 1 across x (levels span 10 x).
fn frame(field: &[f64], norm: f64, level: f64, ramp: bool, offset: f64, seed: u64) -> strehl_raw::Frame {
    let mut r = Rng(seed | 1);
    let data: Vec<u16> = field
        .iter()
        .enumerate()
        .map(|(i, v)| {
            let ill = if ramp { 0.1 + 0.9 * (i % N) as f64 / N as f64 } else { 1.0 };
            let s = (level * ill * (1.0 + 0.3 * v / norm)).max(0.0);
            let n = (s / GAIN_E_PER_DN + 1.0).sqrt() * r.g();
            (512.0 + s + offset + n).round().clamp(0.0, 16383.0) as u16
        })
        .collect();
    strehl_raw::Frame {
        data,
        stride: N,
        buffer_height: N,
        active: strehl_raw::Region { x: 0, y: 0, width: N, height: N },
        levels: Levels { black: 512.0, white: 16383.0 },
        iso: Some(100.0),
        wb_coeffs: [1.0; 4],
        xyz_to_cam_rgbe: [[0.0; 3]; 4],
        color_matrices: Vec::new(),
        camera: "synthetic".into(),
        path: PathBuf::from("synthetic"),
    }
}

/// The generator's noise model with its variance scaled by `k` (k = 1 exact;
/// None: no profile, the annulus).
fn model(k: Option<f64>) -> Option<NoiseModel> {
    let k = k?;
    let levels = Levels { black: 512.0, white: 16383.0 };
    // variance = s / 3.15 + 1: scale both terms by k.
    let p = PlaneNoise {
        gain_dn_per_e: (k / GAIN_E_PER_DN) as f32,
        read_noise_e: (GAIN_E_PER_DN / k.sqrt()) as f32,
        levels,
    };
    Some(NoiseModel::new([p; 4], 100.0, Provenance::Profile))
}

#[allow(clippy::too_many_arguments)]
fn powers(f: &[f64], norm: f64, level: f64, ramp: bool, offset: f64, seed: u64, m: &Option<NoiseModel>) -> Vec<FramePowers> {
    (0..4)
        .map(|k| stillness::frame_powers_with_noise(&frame(f, norm, level, ramp, offset, seed + k), 0.0, m.as_ref()))
        .collect()
}

fn line(tag: &str, p: &anyhow::Result<Probe>) {
    match p {
        Ok(p) => println!(
            "{tag}: kept {:.4} {:.4} err {:.4} {:.4} (se {:.4} {:.4}) | blur {:.3} [{:.3}..{:.3}] no-folds {:.3} | flat {:+.4}+-{:.4} spread {:.3} x{:.1} | {}{} | offset used {} {:+.2} | tiles {}",
            p.kept[0], p.kept[1], p.kept_err[0], p.kept_err[1], p.kept_se[0], p.kept_se[1],
            p.blur_px, p.blur_px_lo, p.blur_px_hi, p.blur_px_no_folds,
            p.flat, p.flat_err, p.tile_spread, p.tile_spread_ratio,
            if p.inconclusive { "INCONCLUSIVE" } else { "conclusive" },
            if p.blur_s2 - 2.0 * p.blur_s2_err > 0.0 { " (blur resolved)" } else { " (no blur resolved)" },
            p.levels.iter().filter(|l| l.used).count(),
            p.levels.first().map_or(f64::NAN, |l| l.offset_dn),
            p.tiles
        ),
        Err(e) => println!("{tag}: refused: {e}"),
    }
}

fn synth() {
    let b = base(23);
    // Pure noise.
    for m in [Some(1.0), None] {
        let flat = vec![0.0; N * N];
        for level in [1000.0, 60.0] {
            let p = powers(&flat, 1.0, level, false, 0.0, 900, &model(m));
            let (mut c, mut cs) = ([0.0; 2], [Vec::new(), Vec::new()]);
            let mut al = [0.0; 2];
            for fp in &p {
                for t in &fp.tiles {
                    for k in 0..2 {
                        c[k] += t.cross[k];
                        cs[k].push(t.cross[k]);
                        al[k] += t.alias[k][0];
                    }
                }
            }
            let nt = cs[0].len() as f64;
            println!(
                "noise only, level {level}, model {m:?}: z(cross) B1 {:+.2} B2 {:+.2}; mean fold estimate B1 {:+.3e} B2 {:+.3e} (cross mean {:+.3e} {:+.3e})",
                (c[0] / nt) / (sd(&cs[0]) / nt.sqrt()), (c[1] / nt) / (sd(&cs[1]) / nt.sqrt()),
                al[0] / nt, al[1] / nt, c[0] / nt, c[1] / nt
            );
            line(&format!("noise only, level {level}, model {m:?}, probe"), &stillness::probe(&p, &powers(&flat, 1.0, level, false, 0.0, 950, &model(m)), 40.0));
        }
    }
    for fc in [0.55, 0.75] {
        let f0 = field(&b, fc, Blur::None);
        let norm = sd(&f0);
        // Motion sweep under noise-model errors.
        for m in [Some(1.0), Some(0.93), Some(1.07), None] {
            for short_level in [250.0, 60.0] {
                let short = powers(&f0, norm, short_level, false, 0.0, 100, &model(m));
                for s in [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0] {
                    let fl = if s > 0.0 { field(&b, fc, Blur::Gauss(s)) } else { f0.clone() };
                    let long = powers(&fl, norm, 8.0 * short_level, false, 0.0, 200, &model(m));
                    line(&format!("fc {fc} model {m:?} short {short_level} motion {s}"), &stillness::probe(&long, &short, 40.0));
                }
            }
        }
        // Offsets, flat-lit and ramp-lit, still and 0.3 px.
        let f3 = field(&b, fc, Blur::Gauss(0.3));
        for ramp in [false, true] {
            for short_level in [250.0, 60.0] {
                for off in [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0] {
                    for (mn, fl) in [("still", &f0), ("motion 0.3", &f3)] {
                        let long = powers(fl, norm, 8.0 * short_level, ramp, 0.0, 400, &model(Some(1.0)));
                        let sh = powers(&f0, norm, short_level, ramp, off, 500, &model(Some(1.0)));
                        line(&format!("fc {fc} {} short {short_level} offset {off:+} {mn}", if ramp { "ramp" } else { "flat-lit" }), &stillness::probe(&long, &sh, 40.0));
                    }
                }
            }
        }
        // Focus change between the exposures on a flat subject (no depth).
        let short = powers(&f0, norm, 250.0, false, 0.0, 100, &model(Some(1.0)));
        for r in [0.3, 0.6, 1.0] {
            let fd = field(&b, fc, Blur::Disc(r));
            let long = powers(&fd, norm, 2000.0, false, 0.0, 700, &model(Some(1.0)));
            line(&format!("fc {fc} defocus disc r {r} (rms {:.2} px), flat subject", r / 2.0), &stillness::probe(&long, &short, 40.0));
        }
    }
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    match a.first().map(String::as_str) {
        Some("synth") => synth(),
        _ => panic!("synth"),
    }
}

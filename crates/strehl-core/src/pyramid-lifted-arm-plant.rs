//! Criterion 0 of the frontier plan's F2 (`fold.md`, "Acceptance") in the
//! engine's geometry, for arm A8: a planted through-focus stack cut into the
//! twelve site planes and folded by [`BandMerge`] itself, scored against the
//! planted in-focus scene. Run by hand (it prints a table):
//!
//! ```text
//! cargo test --release --locked -p strehl-core --lib planted_truth -- --ignored --nocapture
//! ```
//!
//! The plant, after the reviewer's (described in fold.md; its scripts are
//! gone): a grey scene of 360 sinusoids, frequencies log-uniform over
//! 0.03..0.48 cycles/photosite in random directions, amplitude `f^-1.5`
//! times a lens roll-off `(1 - f / 0.67)`, texture rms 0.3 of a 229 DN mean.
//! 41 planes; plane `k` attenuates a component of frequency `f` by
//! `exp(-(k - D(x))^2 / 2 s(f)^2)`, `s(f) = 1.47 + 0.336 / f` planes (a fit
//! to the butterfly's measured amplitude widths 4.83 / 2.85 / 2.31 in B1 /
//! B2 / B3), `D(x)` a smooth random surface about plane 20 (2.5 planes rms,
//! correlation about 24 px) or a tilt of 2 planes. Per-photosite noise
//! Gaussian, variance `0.404 S + 1.78` DN^2 (ISO 100) times a multiplier,
//! independent per slot and plane. Local attenuation is not a physical blur
//! where the depth changes; the plant is kind to averaging (one surface, no
//! occlusion, no haze), as the reviewer's was.
//!
//! Score: green at every photosite from the four green slots, the error
//! against the scene in three band-pass images of the full-resolution grid
//! (`1 - B`, `B (1 - B^3)`, `B^4 (1 - B^9)` with `B` the 5-tap binomial,
//! responses peaking near 0.4, 0.17 and 0.08 cycles/photosite: stand-ins
//! for B3, B2, B1, overlapping), after the best gain per band, inside a
//! 24-photosite margin; and the delivered signal per band (projection on
//! the scene). Arms over A0's error.

use super::lifted_arm_tests::site_of;
use super::*;

const PLANES: usize = 41;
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

fn width_planes(f: f64) -> f64 {
    1.47 + 0.336 / f
}

/// The scene's texture in frequency bins: `(bin width s, texture image)` at
/// every photosite of a `fw x fh` grid, the bins' sum being the scene less
/// its mean.
fn texture(fw: usize, fh: usize, seed: u64) -> Vec<(f64, Vec<f32>)> {
    let mut rng = Rng(seed | 1);
    let bins = 16usize;
    let (f0, f1) = (0.03f64, 0.48f64);
    let mut out: Vec<(f64, Vec<f64>)> = (0..bins)
        .map(|b| {
            let fc = f0 * (f1 / f0).powf((b as f64 + 0.5) / bins as f64);
            (width_planes(fc), vec![0.0; fw * fh])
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

/// The depth surface in planes at every photosite: about plane 20.
fn depth(fw: usize, fh: usize, rough: bool, seed: u64) -> Vec<f32> {
    let mut rng = Rng(seed | 1);
    if !rough {
        return (0..fw * fh)
            .map(|i| 19.0 + 2.0 * (i % fw) as f32 / fw as f32)
            .collect();
    }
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

/// Plane `k`'s twelve site planes (`w x h` quads), noise multiplier `nm`.
fn plane(
    tex: &[(f64, Vec<f32>)],
    dep: &[f32],
    w: usize,
    h: usize,
    k: usize,
    nm: f64,
    rng: &mut Rng,
) -> Vec<Vec<f32>> {
    let fw = 2 * w;
    let full: Vec<f32> = (0..fw * 2 * h)
        .map(|i| {
            let dz = k as f64 - f64::from(dep[i]);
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

fn green_full(planes: &[Vec<f32>], w: usize, h: usize) -> Vec<f64> {
    let fw = 2 * w;
    let mut img = vec![0f64; fw * 2 * h];
    for slot in [4usize, 1, 2, 11] {
        let (dx, dy) = site_of(slot);
        for q in 0..w * h {
            img[(2 * (q / w) + dy) * fw + 2 * (q % w) + dx] = f64::from(planes[slot][q]);
        }
    }
    img
}

fn blur5(a: &[f64], w: usize, h: usize) -> Vec<f64> {
    const K: [f64; 5] = [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0];
    let cl = |i: isize, n: usize| i.clamp(0, n as isize - 1) as usize;
    let mut t = vec![0f64; w * h];
    for y in 0..h {
        for x in 0..w {
            t[y * w + x] = (0..5)
                .map(|j| K[j] * a[y * w + cl(x as isize + j as isize - 2, w)])
                .sum();
        }
    }
    let mut o = vec![0f64; w * h];
    for y in 0..h {
        for x in 0..w {
            o[y * w + x] = (0..5)
                .map(|j| K[j] * t[cl(y as isize + j as isize - 2, h) * w + x])
                .sum();
        }
    }
    o
}

/// Three band images (level 0, 1, 2 of an undecimated Laplacian stack).
fn bands3(img: &[f64], w: usize, h: usize) -> [Vec<f64>; 3] {
    // Undecimated: blur at growing scales by repeated blurs (a trous-like):
    // g1 = B g0, g2 = B^4 g0, g3 = B^16 g0 ... approximated by 1, 3, 9 passes.
    let mut g = img.to_vec();
    let mut levels = Vec::new();
    for passes in [1usize, 3, 9] {
        let mut n = g.clone();
        for _ in 0..passes {
            n = blur5(&n, w, h);
        }
        levels.push(g.iter().zip(&n).map(|(a, b)| a - b).collect::<Vec<f64>>());
        g = n;
    }
    [levels[0].clone(), levels[1].clone(), levels[2].clone()]
}

/// Per band: error power after the best gain, the delivered signal
/// (projection on the scene over the scene's power) and the scene's power.
fn score(est: &[f64], truth: &[f64], w: usize, h: usize) -> [(f64, f64, f64); 3] {
    let (e, t) = (bands3(est, w, h), bands3(truth, w, h));
    let m = 24;
    let mut out = [(0.0, 0.0, 0.0); 3];
    for b in 0..3 {
        let (mut tt, mut te, mut ee) = (0f64, 0f64, 0f64);
        for y in m..h - m {
            for x in m..w - m {
                let i = y * w + x;
                tt += t[b][i] * t[b][i];
                te += t[b][i] * e[b][i];
                ee += e[b][i] * e[b][i];
            }
        }
        out[b] = (tt - te * te / ee, te / tt, tt);
    }
    out
}

type Arm<'a> = (&'a str, Option<LiftedExponent>, Option<MatchedFine>);
type Variant<'a> = (&'a str, f64, bool, usize, bool);

/// Criterion 0's table for `arms` (the first must be the election) over `variants`
/// (name, noise multiplier, rough surface, plane step, flat field).
fn plant_tables(arms: &[Arm<'_>], variants: &[Variant<'_>]) {
    let (w, h) = (256usize, 256usize);
    let (fw, fh) = (2 * w, 2 * h);
    let tex = texture(fw, fh, 7);
    let truth_planes: Vec<Vec<f32>> = {
        let full: Vec<f32> = (0..fw * fh)
            .map(|i| MEAN + tex.iter().map(|(_, t)| t[i]).sum::<f32>())
            .collect();
        (0..12)
            .map(|slot| {
                let (dx, dy) = site_of(slot);
                (0..w * h)
                    .map(|q| full[(2 * (q / w) + dy) * fw + 2 * (q % w) + dx])
                    .collect()
            })
            .collect()
    };
    let truth = green_full(&truth_planes, w, h);
    let cfg = MergeConfig::default();
    let nb = level_sizes(w, h, cfg.bands).len() - 1;
    println!(
        "plant: {w} x {h} quads, {PLANES} planes, exponents at levels 0 / 1: {} / {}",
        cfg.exponent_at(0, nb),
        cfg.exponent_at(1, nb)
    );
    for &(variant, nm, rough, step, flat) in variants {
        let tex: &[(f64, Vec<f32>)] = if flat { &[] } else { &tex };
        let dep = depth(fw, fh, rough, 11);
        let mut rng = Rng(1234567);
        let frames: Vec<Vec<Vec<f32>>> = (0..PLANES)
            .step_by(step)
            .map(|k| plane(tex, &dep, w, h, k, nm, &mut rng))
            .collect();
        // One plane's noise over signal per band, at its own best focus
        // (plane 20 against the scene, noise only from a second draw).
        let one = {
            let mut r2 = Rng(99);
            let a = plane(tex, &dep, w, h, 20, nm, &mut r2);
            let s = plane(tex, &dep, w, h, 20, 0.0, &mut r2);
            let (ga, gs) = (green_full(&a, w, h), green_full(&s, w, h));
            let noise: Vec<f64> = ga.iter().zip(&gs).map(|(x, y)| x - y).collect();
            let (nb3, tb3) = (bands3(&noise, fw, fh), bands3(&truth, fw, fh));
            let p = |v: &[f64]| v.iter().map(|x| x * x).sum::<f64>();
            [0, 1, 2].map(|b| p(&nb3[b]) / p(&tb3[b]))
        };
        println!(
            "\n{variant}: one plane's noise / signal, level 2 / 1 / 0 (B1 / B2 / B3): {:.2e} / {:.2e} / {:.2e}",
            one[2], one[1], one[0]
        );
        println!(
            "| arm | error over A0's, B1 / B2 / B3 | delivered signal B1 / B2 / B3 | error over signal (A0), B1 / B2 / B3 |"
        );
        println!("| --- | --- | --- | --- |");
        let mut base = [0f64; 3];
        for &(name, a, mf) in arms {
            let mut m = BandMerge::new(w, h, 12, cfg)
                .with_site_lift(true)
                .with_lifted_arm(a)
                .with_matched_fine(mf);
            let sizes = m.sizes().to_vec();
            let n = sizes[0].pixels();
            let var = vec![(0.5 * nm * (0.404 * f64::from(MEAN) + 1.78)) as f32; n];
            let mut fws = FrameWorkspace::new(&sizes, 12);
            for f in &frames {
                let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
                let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
                fws.next_frame();
                m.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
            }
            let out = m.finish(&mut Workspace::new(m.sizes()));
            let s = if flat {
                flat_score(&green_full(&out, w, h), fw, fh)
            } else {
                score(&green_full(&out, w, h), &truth, fw, fh)
            };
            if a.is_none() && mf.is_none() {
                for b in 0..3 {
                    base[b] = s[b].0;
                }
            }
            let tt = [s[0].2, s[1].2, s[2].2];
            println!(
                "| {name} | {:.3} / {:.3} / {:.3} | {:.3} / {:.3} / {:.3} | {:.2e} / {:.2e} / {:.2e} |",
                s[2].0 / base[2],
                s[1].0 / base[1],
                s[0].0 / base[0],
                s[2].1,
                s[1].1,
                s[0].1,
                base[2] / tt[2],
                base[1] / tt[1],
                base[0] / tt[0],
            );
        }
    }
}

/// On a flat field: the noise power per band inside the margin, as (power, 1, 1).
fn flat_score(est: &[f64], w: usize, h: usize) -> [(f64, f64, f64); 3] {
    let mean = est.iter().sum::<f64>() / est.len() as f64;
    let d: Vec<f64> = est.iter().map(|v| v - mean).collect();
    let b = bands3(&d, w, h);
    let m = 24;
    let mut out = [(0.0, 1.0, 1.0); 3];
    for k in 0..3 {
        let mut s = 0.0;
        for y in m..h - m {
            for x in m..w - m {
                s += b[k][y * w + x] * b[k][y * w + x];
            }
        }
        out[k].0 = s;
    }
    out
}

const A8_VARIANTS: [Variant<'static>; 8] = [
    ("butterfly-like noise, rough surface", 0.1, true, 1, false),
    ("butterfly-like noise, 2-plane tilt", 0.1, false, 1, false),
    (
        "bias alone (noise a hundredth of that), rough surface",
        0.001,
        true,
        1,
        false,
    ),
    (
        "ten times the noise (a dimmer subject), rough surface",
        1.0,
        true,
        1,
        false,
    ),
    (
        "two hundred times the noise (a dark subject), rough surface",
        20.0,
        true,
        1,
        false,
    ),
    (
        "butterfly-like noise, rough surface, twice the step",
        0.1,
        true,
        2,
        false,
    ),
    (
        "bias alone, rough surface, twice the step",
        0.001,
        true,
        2,
        false,
    ),
    (
        "butterfly-like noise, rough surface, four times the step",
        0.1,
        true,
        4,
        false,
    ),
];

#[test]
#[ignore = "a measurement: prints criterion 0's table for arm A8"]
fn planted_truth() {
    let a8 = |p: f32, gain: bool| Some(LiftedExponent { p, levels: 2, gain });
    plant_tables(
        &[
            ("A0 election", None, None),
            ("A8 p=2, no gain", a8(2.0, false), None),
            ("A8 p=4, no gain", a8(4.0, false), None),
            ("A8 p=1, gain", a8(1.0, true), None),
            ("A8 p=1, no gain", a8(1.0, false), None),
            ("A8 p=2, gain", a8(2.0, true), None),
            ("p=0.05 (a mean: must fail)", a8(0.05, true), None),
        ],
        &A8_VARIANTS,
    );
}

#[test]
#[ignore = "a measurement: prints criterion 0's table for F-A"]
fn planted_truth_fa() {
    let fa = |f: &dyn Fn(&mut MatchedFine)| {
        let mut c = MatchedFine::default();
        f(&mut c);
        Some(c)
    };
    let mut variants = A8_VARIANTS.to_vec();
    variants.push((
        "flat field, noise only (the noise unit's control; columns: noise power over A0's)",
        0.1,
        true,
        1,
        true,
    ));
    plant_tables(
        &[
            ("A0 election", None, None),
            ("F-A (gate 30..120, check, gain)", None, fa(&|_| {})),
            ("F-A, gain off", None, fa(&|c| c.gain = false)),
            ("F-A, check off", None, fa(&|c| c.check = false)),
            ("F-A, gate 10..40", None, fa(&|c| c.gate_p = (10.0, 40.0))),
            (
                "F-A, pool 0 (smooth5: the control)",
                None,
                fa(&|c| c.pool = 0),
            ),
            (
                "F-A, gate off (must fail on bright texture)",
                None,
                fa(&|c| c.gate = false),
            ),
        ],
        &variants,
    );
}

/// The repaired harness's fold (`experiments/frontier-impl-2026-12-10/matched-fusion/plant2.py`): reads each
/// variant's planted green photosite images (`planes-s<r>.f32`, `PLANT2_DIR/<variant>`), cuts every plane
/// into the twelve site planes (one grey scene for every colour), folds it with each arm and writes the green
/// at every photosite (`out-s<r>-<arm>.f32`). The fold is given the variant's nominal luma variance.
#[test]
#[ignore = "a measurement: folds the repaired plant's stacks for plant2.py to score"]
fn plant_fold() {
    let dir = std::path::PathBuf::from(std::env::var("PLANT2_DIR").expect("PLANT2_DIR"));
    let variants = std::env::var("PLANT2_VARIANTS").expect("PLANT2_VARIANTS");
    let fa = |f: &dyn Fn(&mut MatchedFine)| {
        let mut c = MatchedFine::default();
        f(&mut c);
        Some(c)
    };
    let a8 = |p: f32| {
        Some(LiftedExponent {
            p,
            levels: 2,
            gain: true,
        })
    };
    // `-v`: the true plane variances; `-z`: the true depth (gate, check and gain off: the analytic
    // source with the true transfer's centre). Selected by `PLANT2_ARMS` (default: the first six).
    let truth_arm = fa(&|c| {
        c.gate = false;
        c.check = false;
        c.gain = false;
    });
    let truth_all = fa(&|c| {
        c.gate = false;
        c.check = false;
        c.gain = false;
        c.all_slots = true;
    });
    let all_arms: [Arm<'_>; 11] = [
        ("fa-zall", None, truth_all),
        (
            "fa-all",
            None,
            fa(&|c| {
                c.gate = false;
                c.all_slots = true;
            }),
        ),
        ("a0", None, None),
        ("mean", a8(0.05), None),
        ("a8", a8(1.0), None),
        ("fa", None, fa(&|_| {})),
        ("fa-gateoff", None, fa(&|c| c.gate = false)),
        ("fa-nocheck", None, fa(&|c| c.check = false)),
        ("fa-v", None, fa(&|_| {})),
        ("fa-z", None, truth_arm),
        ("fa-vz", None, truth_arm),
    ];
    let wanted = std::env::var("PLANT2_ARMS")
        .unwrap_or_else(|_| "a0,mean,a8,fa,fa-gateoff,fa-nocheck".to_string());
    let arms: Vec<Arm<'_>> = all_arms
        .iter()
        .copied()
        .filter(|a| wanted.split(',').any(|w| w == a.0))
        .collect();
    let n = 512usize;
    let (w, h) = (n / 2, n / 2);
    for v in variants.split(',') {
        let vd = dir.join(v);
        let meta = std::fs::read_to_string(vd.join("meta.json")).unwrap();
        let key = "\"var_luma\": ";
        let at = meta.find(key).unwrap() + key.len();
        let var_luma: f32 = meta[at..]
            .split([',', '}'])
            .next()
            .unwrap()
            .trim()
            .parse()
            .unwrap();
        for r in 0..4 {
            let path = vd.join(format!("planes-s{r}.f32"));
            let Ok(bytes) = std::fs::read(&path) else {
                break;
            };
            let all: Vec<f32> = bytes
                .as_chunks::<4>()
                .0
                .iter()
                .map(|b| f32::from_le_bytes(*b))
                .collect();
            let count = all.len() / (n * n);
            let read_list = |name: String| -> Vec<f32> {
                std::fs::read_to_string(vd.join(name))
                    .map(|t| t.lines().map(|l| l.trim().parse().unwrap()).collect())
                    .unwrap_or_else(|_| vec![1.0; count])
            };
            let ks = read_list(format!("ks-s{r}.txt"));
            let mix = read_list(format!("mix-s{r}.txt"));
            let depth_map: Vec<f32> = std::fs::read(vd.join("depth.f32"))
                .map(|b| {
                    b.as_chunks::<4>()
                        .0
                        .iter()
                        .map(|c| f32::from_le_bytes(*c))
                        .collect()
                })
                .unwrap_or_default();
            let frames: Vec<Vec<Vec<f32>>> = (0..count)
                .map(|j| {
                    let img = &all[j * n * n..(j + 1) * n * n];
                    (0..12)
                        .map(|slot| {
                            let (dx, dy) = site_of(slot);
                            (0..w * h)
                                .map(|q| img[(2 * (q / w) + dy) * n + 2 * (q % w) + dx])
                                .collect()
                        })
                        .collect()
                })
                .collect();
            for &(name, a, mf) in &arms {
                let mut m = BandMerge::new(w, h, 12, MergeConfig::default())
                    .with_site_lift(true)
                    .with_lifted_arm(a)
                    .with_matched_fine(mf);
                let sizes = m.sizes().to_vec();
                let var = vec![var_luma; sizes[0].pixels()];
                let mut fws = FrameWorkspace::new(&sizes, 12);
                let (tv, tz) = (
                    name.ends_with('v') && name.contains("-v"),
                    name.ends_with('z') || name.ends_with("zall"),
                );
                if tz {
                    assert_eq!(depth_map.len(), n * n, "{v}: no depth.f32");
                    m.matched.as_mut().unwrap().set_truth_depth(Some(
                        super::matched_fine::TruthDepth {
                            map: depth_map.clone(),
                            n,
                            focus: 0.0,
                            // The lifted levels' coherent widths: the plant's law at 0.31 and 0.41 cycles/px.
                            widths: vec![2.28, 2.38, 2.6],
                        },
                    ));
                }
                for (j, f) in frames.iter().enumerate() {
                    if let Some(mf) = m.matched.as_mut() {
                        if tv || name == "fa-vz" {
                            mf.set_truth_variance(mix[j]);
                        }
                        mf.set_truth_focus(ks[j]);
                    }
                    let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
                    let luma: Vec<f32> =
                        f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
                    fws.next_frame();
                    m.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
                }
                let out = m.finish(&mut Workspace::new(m.sizes()));
                let g = green_full(&out, w, h);
                let bytes: Vec<u8> = g.iter().flat_map(|x| (*x as f32).to_le_bytes()).collect();
                std::fs::write(vd.join(format!("out-s{r}-{name}.f32")), bytes).unwrap();
                println!("{v} sub {r} {name}: {count} planes folded");
            }
        }
    }
}

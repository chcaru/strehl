use super::*;

fn dft(x: &[C64]) -> Vec<C64> {
    let n = x.len();
    (0..n)
        .map(|k| {
            x.iter().enumerate().fold(C64::default(), |acc, (j, v)| {
                let ang = -2.0 * std::f64::consts::PI * (k * j) as f64 / n as f64;
                let w = C64 {
                    re: ang.cos(),
                    im: ang.sin(),
                };
                let p = v.mul(w);
                C64 {
                    re: acc.re + p.re,
                    im: acc.im + p.im,
                }
            })
        })
        .collect()
}

/// A repeatable pseudo-random value in [-1, 1).
fn noise(i: u64) -> f64 {
    let mut x = i.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ 0xD1B5_4A32_D192_ED03;
    x ^= x >> 31;
    x = x.wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x ^= x >> 29;
    (x % 2_000_001) as f64 / 1_000_000.0 - 1.0
}

#[test]
fn the_fft_is_the_dft() {
    for n in [8usize, 64] {
        let x: Vec<C64> = (0..n)
            .map(|i| C64 {
                re: noise(i as u64),
                im: noise(1000 + i as u64),
            })
            .collect();
        let mut y = x.clone();
        fft(&mut y);
        for (a, b) in y.iter().zip(dft(&x)) {
            assert!((a.re - b.re).abs() < 1e-9 && (a.im - b.im).abs() < 1e-9);
        }
    }
}

/// A sensor-resolution texture (`w` px square): white noise smoothed by a
/// Gaussian of `sigma` px, and its two green lattices as the camera samples
/// them (a at x 1 y 0, b at x 0 y 1 of each 2 x 2 cell).
fn texture(w: usize, sigma: f64, seed: u64, gain: f64) -> (Vec<f32>, Vec<f32>) {
    let raw: Vec<f64> = (0..w * w).map(|i| noise(seed + i as u64)).collect();
    let r = (4.0 * sigma).ceil() as isize;
    let k: Vec<f64> = (-r..=r)
        .map(|d| (-(d * d) as f64 / (2.0 * sigma * sigma)).exp())
        .collect();
    let ks: f64 = k.iter().sum();
    let blur = |src: &[f64], horizontal: bool| -> Vec<f64> {
        let mut out = vec![0.0; w * w];
        for y in 0..w {
            for x in 0..w {
                let mut acc = 0.0;
                for (j, kv) in k.iter().enumerate() {
                    let d = j as isize - r;
                    let (sx, sy) = if horizontal {
                        ((x as isize + d).rem_euclid(w as isize) as usize, y)
                    } else {
                        (x, (y as isize + d).rem_euclid(w as isize) as usize)
                    };
                    acc += kv * src[sy * w + sx];
                }
                out[y * w + x] = acc / ks;
            }
        }
        out
    };
    let img = blur(&blur(&raw, true), false);
    let n = w / 2;
    let mut a = vec![0f32; n * n];
    let mut b = vec![0f32; n * n];
    for j in 0..n {
        for i in 0..n {
            a[j * n + i] = (gain * (1000.0 + 400.0 * img[2 * j * w + 2 * i + 1])) as f32;
            b[j * n + i] = (gain * (1000.0 + 400.0 * img[(2 * j + 1) * w + 2 * i])) as f32;
        }
    }
    (a, b)
}

#[test]
fn contrast_is_cross_power_over_the_level_and_noise_does_not_enter() {
    let spec = Spectrum::new((0.5, -0.5));
    let (a, b) = texture(2 * TILE, 1.0, 7, 1.0);
    let (c1, m1) = spec.tile(&a, &b);
    // The same scene twice as bright: the same contrast.
    let (a2, b2) = texture(2 * TILE, 1.0, 7, 2.0);
    let (c2, m2) = spec.tile(&a2, &b2);
    assert!((m2 / m1 - 2.0).abs() < 1e-6);
    for r in 0..RINGS {
        assert!(
            (c1[r] - c2[r]).abs() <= 1e-9 * c1[r].abs().max(1e-12),
            "ring {r}"
        );
    }
    // Independent noise in the two lattices: the cross power stays near 0
    // where the auto power of that noise is large.
    let (mut cn, mut auto) = ([0.0; RINGS], [0.0; RINGS]);
    for k in 0..16u64 {
        let na: Vec<f32> = (0..TILE * TILE)
            .map(|i| (1000.0 + 50.0 * noise(k * 1_000_000 + i as u64)) as f32)
            .collect();
        let nb: Vec<f32> = (0..TILE * TILE)
            .map(|i| (1000.0 + 50.0 * noise(k * 1_000_000 + 500_000 + i as u64)) as f32)
            .collect();
        let (c, _) = spec.tile(&na, &nb);
        let (au, _) = spec.tile(&na, &na);
        for r in 0..RINGS {
            cn[r] += c[r];
            auto[r] += au[r];
        }
    }
    for r in 0..RINGS {
        assert!(
            cn[r].abs() < 0.2 * auto[r],
            "ring {r}: {} against {}",
            cn[r],
            auto[r]
        );
    }
}

#[test]
fn a_planted_blur_loses_its_transfer() {
    // The control of survey 2 (section 3.4): a Gaussian blur of sigma px
    // multiplies the power at f cycles/px by exp(-4 pi^2 sigma^2 f^2).
    let spec = Spectrum::new((0.5, -0.5));
    let (mut sharp, mut soft) = ([0.0; RINGS], [0.0; RINGS]);
    for seed in 0..6u64 {
        let (a, b) = texture(2 * TILE, 0.8, 100_000 * seed, 1.0);
        let (a2, b2) = texture(2 * TILE, 0.8f64.hypot(1.2), 100_000 * seed, 1.0);
        let (c, _) = spec.tile(&a, &b);
        let (c2, _) = spec.tile(&a2, &b2);
        for r in 0..RINGS {
            sharp[r] += c[r];
            soft[r] += c2[r];
        }
    }
    for r in 0..3 {
        let f = 0.25 * (EDGES[r] + EDGES[r + 1]);
        let expected = (-4.0 * std::f64::consts::PI.powi(2) * 1.2f64.powi(2) * f * f).exp();
        let read = soft[r] / sharp[r];
        assert!(
            (read / expected - 1.0).abs() < 0.25,
            "ring {r}: read {read:.3}, expected {expected:.3}"
        );
    }
    assert!(
        soft[4] < 0.3 * sharp[4],
        "the fine rings lose most of their power"
    );
}

#[test]
fn the_fit_finds_a_planted_peak() {
    let z: Vec<f64> = (0..13).map(|i| 1000.0 + 16.0 * f64::from(i)).collect();
    let c: Vec<f64> = z
        .iter()
        .map(|v| 3.0 * (-(v - 1090.0).powi(2) / (2.0 * 30.0 * 30.0)).exp())
        .collect();
    let (a, z0, s, r2) = gauss_fit(&c, &z, None);
    assert!((a - 3.0).abs() < 1e-6 && (z0 - 1090.0).abs() < 1e-9 && (s - 30.0).abs() < 1e-9);
    assert!(r2 > 0.999_999);
    let (a, _, s, _) = gauss_fit(&c, &z, Some(1090.0));
    assert!((a - 3.0).abs() < 1e-6 && (s - 30.0).abs() < 1e-9);
}

/// A synthetic arm: tiles whose fine detail at best focus is `fine` times
/// the reference's, best focus `shift` units over, the width `width` times;
/// odd frames of the arm scaled by `odd` in every ring (a broken sweep).
/// The sweep is `frames` positions `spacing` apart around `centre`.
fn arm(
    f_number: u64,
    (centre, spacing, frames): (f64, f64, usize),
    (fine, shift, width, odd): (f64, f64, f64, f64),
) -> Arm {
    let tiles = 60;
    let frames = (0..frames)
        .map(|k| {
            let z = centre + spacing * (k as f64 - (frames - 1) as f64 / 2.0);
            let scale = if k % 2 == 1 { odd } else { 1.0 };
            let mut cross = Vec::new();
            let mut level = Vec::new();
            let mut clipped = Vec::new();
            for t in 0..tiles {
                let z0 = 1000.0 + 4.0 * (t % 7) as f64 - 12.0 + shift;
                let s = 28.0 * width;
                let g = (-(z - z0).powi(2) / (2.0 * s * s)).exp();
                let mut c = [0.0; RINGS];
                for (r, v) in c.iter_mut().enumerate() {
                    let h = 1.0 / (1.0 + r as f64);
                    let gain = if r >= 3 { fine * fine } else { 1.0 };
                    *v = scale * h * gain * g * (1.0 + 0.01 * noise((t * 100 + k * 7 + r) as u64));
                }
                cross.push(c);
                level.push(500.0 + 10.0 * t as f64);
                // Tile 59 clips in one frame: never used.
                clipped.push(t == 59 && k == 2);
            }
            FramePowers {
                focus: z,
                cross,
                level,
                clipped,
            }
        })
        .collect();
    Arm {
        f_number,
        frames,
        shutter: None,
        dir: None,
    }
}

#[test]
fn the_sharper_aperture_is_chosen_and_a_tie_goes_wide() {
    let reference = arm(800, (1000.0, 9.0, 25), (1.0, 0.0, 1.0, 1.0));
    // Wide open: three quarters of f/8's fine detail, best focus 11 over.
    let wide = arm(560, (1011.0, 16.0, 9), (0.75, 11.0, 0.9, 1.0));
    // f/11: no better, a wider peak.
    let narrow = arm(1100, (998.0, 16.0, 9), (0.98, -2.0, 1.4, 1.0));
    let c = analyse(800, &[reference.clone(), wide, narrow.clone()]).unwrap();
    assert!(c.control.passed, "{:?}", c.control);
    assert_eq!(c.verdict, "measured");
    assert_eq!(c.choice, 800, "{}", c.reason);
    let w = &c.compared[0];
    assert_eq!(w.f_number, 560);
    assert!((w.fine - 0.75).abs() < 0.02, "{}", w.fine);
    assert!((w.mid - 1.0).abs() < 0.02, "{}", w.mid);
    assert!((w.focus_shift - 11.0).abs() <= 1.0, "{}", w.focus_shift);
    assert!(
        c.reason.starts_with("f/8: finest detail \u{d7}1.3"),
        "{}",
        c.reason
    );
    assert!(
        c.reason.contains("f/11 no better and twice the exposure"),
        "{}",
        c.reason
    );
    // The clipped tile is never used.
    assert!(c.clean < c.lit);
    // Wide open as good within the tie margin: the wider (faster) aperture.
    let tie = arm(560, (1011.0, 16.0, 9), (0.97, 11.0, 0.9, 1.0));
    let c = analyse(800, &[reference.clone(), tie]).unwrap();
    assert_eq!(c.choice, 560, "{}", c.reason);
    assert!(c.reason.starts_with("f/5.6: f/8 \u{d7}1.0"), "{}", c.reason);
    // A narrower aperture clearly sharper wins.
    let better = arm(1100, (998.0, 16.0, 9), (1.25, -2.0, 1.4, 1.0));
    let c = analyse(800, &[reference, better]).unwrap();
    assert_eq!(c.choice, 1100, "{}", c.reason);
}

#[test]
fn a_failed_control_or_too_few_tiles_keeps_the_reference() {
    // The reference's odd frames carry 30 % less of everything: two sweeps
    // of one aperture disagree, so nothing is judged.
    let broken = arm(800, (1000.0, 9.0, 25), (1.0, 0.0, 1.0, 0.7));
    let wide = arm(560, (1011.0, 16.0, 9), (1.4, 11.0, 0.9, 1.0));
    let c = analyse(800, &[broken, wide]).unwrap();
    assert!(!c.control.passed);
    assert_eq!((c.verdict, c.choice), ("could_not_tell", 800));
    assert!(c.reason.starts_with("could not tell"), "{}", c.reason);
    // Every tile clips somewhere: nothing to judge.
    let mut reference = arm(800, (1000.0, 9.0, 25), (1.0, 0.0, 1.0, 1.0));
    for f in &mut reference.frames {
        f.clipped.iter_mut().for_each(|c| *c = true);
    }
    let c = analyse(
        800,
        &[
            reference,
            arm(560, (1011.0, 16.0, 9), (1.4, 11.0, 0.9, 1.0)),
        ],
    )
    .unwrap();
    assert_eq!((c.verdict, c.choice, c.clean), ("could_not_tell", 800, 0));
}

#[test]
fn the_tie_rule_prefers_the_widest_within_the_margin() {
    let c = |f, fine, err| Compared {
        f_number: f,
        fine,
        fine_error: err,
        measured: true,
        ..Default::default()
    };
    // f/5.6 0.77 (+-0.02), f/11 0.99: f/8 and f/11 tie, f/8 is wider.
    assert_eq!(choose(800, &[c(560, 0.77, 0.02), c(1100, 0.99, 0.02)]), 800);
    // f/11 clearly over: f/11.
    assert_eq!(choose(800, &[c(560, 0.77, 0.02), c(1100, 1.2, 0.02)]), 1100);
    // A large error widens the margin: f/5.6 at 0.9 +- 0.06 ties f/8.
    assert_eq!(choose(800, &[c(560, 0.9, 0.06)]), 560);
    // An arm that could not be judged is not a candidate.
    let unmeasured = Compared {
        measured: false,
        ..c(560, 2.0, 0.0)
    };
    assert_eq!(choose(800, &[unmeasured]), 800);
}

/// Review 2026-12-07 section 4: both known biases favour the narrower
/// aperture (lattice aliasing about 2 %, 128 px tiles about 5 %) and the
/// bootstrap error understates the spread between regions, so a narrower
/// aperture must beat a wider one by about 10 %, not 5 %. A wider aperture
/// that reads a few per cent lower is chosen (the same detail within the
/// biases, half the exposure).
#[test]
fn a_narrower_aperture_must_beat_the_wider_by_ten_percent() {
    let c = |f, fine, err| Compared {
        f_number: f,
        fine,
        fine_error: err,
        measured: true,
        ..Default::default()
    };
    // f/11 8 % over f/8 on a tight error: inside the biases, f/8 kept.
    assert_eq!(choose(800, &[c(1100, 1.08, 0.005)]), 800);
    // 13 % over: f/11.
    assert_eq!(choose(800, &[c(1100, 1.13, 0.005)]), 1100);
    // f/8 7 % over f/5.6 (f/5.6 at 0.935): f/5.6, the wider.
    assert_eq!(choose(800, &[c(560, 0.935, 0.005)]), 560);
    // The reason says no better rather than finer for an 8 % reading.
    let control = Control {
        tiles: 40,
        fine: 1.0,
        fine_error: 0.01,
        passed: true,
    };
    let eight = Compared {
        tiles: 30,
        ..c(1100, 1.08, 0.005)
    };
    assert_eq!(
        reason(800, 800, &[eight], &control),
        "f/8: f/11 \u{d7}1.08, within the error and twice the exposure"
    );
}

/// The planted control's blur (`--plant-blur`): the discrete Gaussian of
/// sigma s passes a sinusoid of f cycles a sample at exactly
/// exp(-s^2 (1 - cos 2 pi f)), small sigmas included (a sampled Gaussian
/// of sigma 0.15 passed everything: the first planted runs read 1.000),
/// and a flat plane unchanged (the edges mirrored).
#[test]
fn the_planted_blur_has_its_gaussian_transfer() {
    let (w, h) = (256usize, 64usize);
    for (s, f) in [(0.15f64, 0.35f64), (0.5, 0.35), (0.5, 0.1), (1.5, 0.1)] {
        let wave = |x: usize| (2.0 * std::f64::consts::PI * f * x as f64).sin();
        let mut p: Vec<f32> = (0..w * h)
            .map(|i| (100.0 + 10.0 * wave(i % w)) as f32)
            .collect();
        gaussian_blur(&mut p, w, h, s);
        // The amplitude in the middle rows and columns, against the sinusoid.
        let (mut num, mut den) = (0.0, 0.0);
        for y in 16..48 {
            for x in 32..224 {
                num += (f64::from(p[y * w + x]) - 100.0) * wave(x);
                den += 10.0 * wave(x) * wave(x);
            }
        }
        let expected = (-s * s * (1.0 - (2.0 * std::f64::consts::PI * f).cos())).exp();
        assert!(
            (num / den - expected).abs() < 2e-3,
            "sigma {s}, f {f}: {} against {expected}",
            num / den
        );
    }
    let mut flat = vec![7.0f32; w * h];
    gaussian_blur(&mut flat, w, h, 2.0);
    assert!(flat.iter().all(|v| (v - 7.0).abs() < 1e-4));
}

/// The readings recorded on 2026-12-07 keep f/8 under the wider margin
/// (experiments/decisions-2026-12-07/aperture.md): the whole butterfly
/// stacks (f/8 over f/5.6 x1.281 +- 0.009), the rig's dense sweeps and the
/// calibration pass's compare.
#[test]
fn the_recorded_readings_keep_f8() {
    let c = |f, fine, err| Compared {
        f_number: f,
        fine,
        fine_error: err,
        measured: true,
        ..Default::default()
    };
    assert_eq!(choose(560, &[c(800, 1.281, 0.009)]), 800);
    assert_eq!(
        choose(800, &[c(560, 0.728, 0.011), c(1100, 1.008, 0.012)]),
        800
    );
    assert_eq!(
        choose(800, &[c(560, 0.747, 0.016), c(1100, 1.012, 0.010)]),
        800
    );
    assert_eq!(
        choose(800, &[c(560, 0.826, 0.011), c(1100, 0.940, 0.004)]),
        800
    );
}

#[test]
fn arms_take_one_shutter_and_the_last_shot_per_position() {
    let shot = |focus, shutter, order| Shot {
        plane: 0,
        focus,
        shutter,
        iso: None,
        tier: "base".into(),
        path: PathBuf::from(format!("{focus}-{order}")),
        order,
    };
    let long = (1 << 16) | 1;
    let short = (1 << 16) | 30;
    let all = vec![
        shot(100, long, 0),
        shot(100, short, 1),
        shot(110, long, 2),
        shot(110, long, 3),
        shot(120, long, 4),
        shot(300, long, 5),
    ];
    let chosen = arm_shots(&all, Some((90.0, 130.0)));
    assert_eq!(
        chosen
            .iter()
            .map(|s| (s.focus, s.order))
            .collect::<Vec<_>>(),
        [(100, 0), (110, 3), (120, 4)]
    );
    assert_eq!(arm_shots(&all, None).len(), 4);
}

#[test]
fn the_reason_says_what_was_not_judged() {
    let control = Control {
        tiles: 40,
        fine: 1.0,
        fine_error: 0.01,
        passed: true,
    };
    let few = Compared {
        f_number: 560,
        tiles: 7,
        fine: 0.75,
        measured: false,
        ..Default::default()
    };
    assert_eq!(
        reason(800, 800, std::slice::from_ref(&few), &control),
        "could not tell: 7 tiles in focus in both sweeps, 12 needed; f/8 kept"
    );
    let wide = Compared {
        f_number: 560,
        tiles: 30,
        fine: 0.77,
        fine_error: 0.01,
        measured: true,
        ..Default::default()
    };
    let narrow = Compared {
        f_number: 1100,
        tiles: 9,
        measured: false,
        ..Default::default()
    };
    assert_eq!(
        reason(800, 800, &[wide.clone(), narrow], &control),
        "f/8: finest detail \u{d7}1.30 over f/5.6; f/11 not judged (9 tiles)"
    );
    // A wider aperture chosen within the error of a narrower one says so.
    let close = Compared {
        f_number: 1100,
        tiles: 30,
        fine: 1.06,
        fine_error: 0.04,
        measured: true,
        ..Default::default()
    };
    assert_eq!(choose(800, std::slice::from_ref(&close)), 800);
    assert_eq!(
        reason(800, 800, &[close], &control),
        "f/8: f/11 \u{d7}1.06, within the error and twice the exposure"
    );
}

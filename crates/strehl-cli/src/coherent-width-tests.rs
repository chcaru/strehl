use super::*;

#[test]
fn fft_any_matches_a_direct_transform() {
    for n in [8usize, 12, 48, 192] {
        let x: Vec<C64> = (0..n)
            .map(|k| C64 {
                re: ((k * 7 + 3) % 11) as f64 - 5.0,
                im: ((k * 5 + 1) % 7) as f64 - 3.0,
            })
            .collect();
        let mut y = x.clone();
        fft_any(&mut y);
        for (k, v) in y.iter().enumerate() {
            let (mut re, mut im) = (0.0, 0.0);
            for (j, u) in x.iter().enumerate() {
                let a = -2.0 * std::f64::consts::PI * (j * k) as f64 / n as f64;
                re += u.re * a.cos() - u.im * a.sin();
                im += u.re * a.sin() + u.im * a.cos();
            }
            assert!(
                (v.re - re).abs() < 1e-8 && (v.im - im).abs() < 1e-8,
                "n {n} k {k}"
            );
        }
    }
}

#[test]
fn gauss_peak_reads_a_planted_curve() {
    let z: Vec<f64> = (0..40).map(|k| 1000.0 + 6.0 * k as f64).collect();
    let e: Vec<f64> = z
        .iter()
        .map(|v| 3.0 * (-(v - 1110.0).powi(2) / (2.0 * 20.0f64.powi(2))).exp())
        .collect();
    let (d, w, a) = gauss_peak(&z, &e).unwrap();
    assert!((d - 1110.0).abs() < 0.01 && (w - 20.0).abs() < 0.01 && (a - 3.0).abs() < 1e-6);
}

/// A plane-wave scene: (fy, fx cycles per photosite, phase, amplitude).
fn waves(seed: u64, n: usize) -> Vec<(f64, f64, f64, f64)> {
    let mut s = seed | 1;
    let mut rnd = || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        (s >> 11) as f64 / (1u64 << 53) as f64
    };
    (0..n)
        .map(|_| {
            // 0.04 to 0.26 cycles/px: the rings read.
            let f = 0.04 + 0.22 * rnd();
            let a = 2.0 * std::f64::consts::PI * rnd();
            (
                f * a.sin(),
                f * a.cos(),
                2.0 * std::f64::consts::PI * rnd(),
                1.0 / (1.0 + 10.0 * f),
            )
        })
        .collect()
}

/// One plane's crop at focus `z`: every wave's amplitude times the
/// through-focus transfer `exp(-(z - z0(x))^2 / 2 s^2)` at the local depth
/// `z0(x) = depth + slope (x - centre)` (lens units per photosite), the
/// picture moved `drift` photosites in x, plus noise.
#[allow(clippy::too_many_arguments)]
fn plane(
    w: &[(f64, f64, f64, f64)],
    z: f64,
    depth: f64,
    slope: f64,
    s: f64,
    drift: f64,
    noise: f64,
    seed: u64,
) -> Vec<f32> {
    let mut st = seed | 1;
    let mut gauss = move || {
        let mut u = || {
            st ^= st << 13;
            st ^= st >> 7;
            st ^= st << 17;
            ((st >> 11) as f64 + 0.5) / (1u64 << 53) as f64
        };
        let (a, b) = (u(), u());
        (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos()
    };
    let c = CROP as f64 / 2.0;
    let mut out = vec![0f32; CROP * CROP];
    for y in 0..CROP {
        for x in 0..CROP {
            let z0 = depth + slope * (x as f64 - c);
            let h = (-(z - z0).powi(2) / (2.0 * s * s)).exp();
            let xs = x as f64 + drift;
            let v: f64 = w
                .iter()
                .map(|(fy, fx, ph, amp)| {
                    amp * (2.0 * std::f64::consts::PI * (fy * y as f64 + fx * xs) + ph).cos()
                })
                .sum();
            out[y * CROP + x] = (1000.0 * (1.0 + 0.05 * h * v) + noise * gauss()) as f32;
        }
    }
    out
}

/// A tile's series and its fit: `planes` positions `step` apart around
/// `depth`, the energy per plane from the crops themselves.
fn series_fit(slope: f64, drift_per_plane: f64, register: bool) -> (TileFit, f64) {
    let w = waves(17, 40);
    let (step, s, depth) = (6.0, 30.0, 300.0);
    let z: Vec<f64> = (0..51).map(|k| depth - 150.0 + step * k as f64).collect();
    let crops: Vec<Vec<f32>> = z
        .iter()
        .enumerate()
        .map(|(k, zz)| {
            plane(
                &w,
                *zz,
                depth,
                slope,
                s,
                drift_per_plane * k as f64,
                3.0,
                1000 + k as u64,
            )
        })
        .collect();
    // The energy curve: each plane's windowed power in the middle bands.
    let e: Vec<f64> = crops
        .iter()
        .map(|c| {
            let sp = window_spectrum(c, 1000.0);
            tables()
                .ring_bins
                .iter()
                .map(|(b, _)| sp[*b].re * sp[*b].re + sp[*b].im * sp[*b].im)
                .sum()
        })
        .collect();
    let fit = tile_fit(0, &z, &crops, &e, register).expect("tile fit");
    let width = fit_width(
        std::slice::from_ref(&fit),
        &(0..RINGS).collect::<Vec<_>>(),
        step,
    )
    .expect("width");
    (fit, width)
}

#[test]
fn the_lag_fit_reads_a_planted_width_on_a_flat_tile() {
    let (fit, width) = series_fit(0.0, 0.0, true);
    assert!(
        (width / 30.0 - 1.0).abs() < 0.05,
        "flat tile: width {width}"
    );
    // A flat tile's energy curve is |h|^2: its sigma is s / sqrt 2.
    let energy_width = std::f64::consts::SQRT_2 * fit.energy_sigma;
    assert!(
        (energy_width / 30.0 - 1.0).abs() < 0.1,
        "flat energy width {energy_width}"
    );
}

#[test]
fn a_sloped_tile_inflates_the_energy_width_and_not_the_lag_fit() {
    // The record's head: 1.3 lens units a photosite; 333 units of depth
    // across the tile, eleven coherent widths.
    let (fit, width) = series_fit(1.3, 0.0, true);
    let energy_width = std::f64::consts::SQRT_2 * fit.energy_sigma;
    assert!(
        energy_width > 1.8 * 30.0,
        "the energy width must fail on the slope: {energy_width}"
    );
    assert!(
        (width / 30.0 - 1.0).abs() < 0.08,
        "sloped tile: lag-fit width {width}"
    );
}

#[test]
fn registration_restores_the_width_under_focus_breathing() {
    // 0.2 px a plane, the record's breathing.
    let (_, unregistered) = series_fit(0.0, 0.2, false);
    let (fit, registered) = series_fit(0.0, 0.2, true);
    assert!(
        unregistered < 0.9 * 30.0,
        "unregistered planes must read narrower: {unregistered}"
    );
    assert!(
        (registered / 30.0 - 1.0).abs() < 0.06,
        "registered: {registered}"
    );
    // The measured breathing: 0.2 px a plane over 6 units, in x.
    assert!(
        (fit.shift_slope[1].abs() - 0.2 / 6.0).abs() < 0.005,
        "{:?}",
        fit.shift_slope
    );
}

#[test]
fn the_green_crop_keeps_greens_and_fills_red_and_blue_from_them() {
    // RGGB: red 5000, blue 7000, greens rising along x (100 + x).
    let (w, h) = (512usize, 512usize);
    let mut data = vec![0u16; w * h];
    for y in 0..h {
        for x in 0..w {
            data[y * w + x] = match (x % 2, y % 2) {
                (0, 0) => 5000,
                (1, 1) => 7000,
                _ => 100 + x as u16,
            };
        }
    }
    let f = strehl_raw::Frame {
        data,
        stride: w,
        buffer_height: h,
        active: strehl_raw::Region {
            x: 0,
            y: 0,
            width: w,
            height: h,
        },
        levels: strehl_core::noise::Levels {
            black: 0.0,
            white: 16383.0,
        },
        iso: None,
        wb_coeffs: [1.0; 4],
        xyz_to_cam_rgbe: [[0.0; 3]; 4],
        color_matrices: Vec::new(),
        camera: "synthetic".into(),
        path: std::path::PathBuf::from("synthetic"),
    };
    let c = green_crop(&f, 64, 64);
    for j in 0..CROP {
        for i in 1..CROP - 1 {
            assert_eq!(c[j * CROP + i], 100 + (64 + i) as u16, "({i}, {j})");
        }
    }
}

#[test]
fn no_step_is_offered_from_too_few_tiles() {
    // Review of lane c3c2, finding 6: three tiles still offered a step.
    let (step, note) = offered_step(Some(44.6), 3);
    assert_eq!(step, None);
    assert!(note.unwrap().contains("only 3 tiles"));
    let (step, note) = offered_step(Some(43.1), MIN_TILES);
    assert_eq!(step, Some(19));
    assert!(note.is_none());
    assert_eq!(offered_step(None, 24), (None, None));
}

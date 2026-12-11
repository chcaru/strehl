use super::*;

/// A deterministic smooth random field: a sum of cosines with a falling
/// spectrum, sampled at photosite `(x, y)`.
struct Scene {
    waves: Vec<(f64, f64, f64, f64)>,
}

impl Scene {
    fn new(seed: u64, count: usize) -> Self {
        let mut s = seed | 1;
        let mut rnd = || {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            (s >> 11) as f64 / (1u64 << 53) as f64
        };
        let waves = (0..count)
            .map(|_| {
                // Below the lattices' Nyquist frequency (0.25 cycles/px): a
                // RAW's two lattices alias above it.
                let f = 0.03 + 0.21 * rnd();
                let a = 2.0 * std::f64::consts::PI * rnd();
                let amp = 1.0 / (1.0 + 20.0 * f);
                (
                    f * a.cos(),
                    f * a.sin(),
                    2.0 * std::f64::consts::PI * rnd(),
                    amp,
                )
            })
            .collect();
        Self { waves }
    }

    /// The scene at a point, blurred by a Gaussian of `blur` photosites.
    fn at(&self, x: f64, y: f64, blur: f64) -> f64 {
        self.waves
            .iter()
            .map(|(fx, fy, ph, amp)| {
                let f2 = fx * fx + fy * fy;
                let h = (-2.0 * std::f64::consts::PI.powi(2) * blur * blur * f2).exp();
                amp * h * (2.0 * std::f64::consts::PI * (fx * x + fy * y) + ph).cos()
            })
            .sum()
    }
}

/// A synthetic frame of `w` x `h` photosites: the scene at a level of 1000
/// DN with 30 % contrast, shifted by `shift` (x, y) photosites, blurred,
/// with Gaussian noise of `noise` DN, black 512, white 16383.
fn frame(
    scene: &Scene,
    w: usize,
    h: usize,
    shift: (f64, f64),
    blur: f64,
    noise: f64,
    seed: u64,
) -> strehl_raw::Frame {
    let mut s = seed | 1;
    let mut gauss = move || {
        let mut u = || {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            ((s >> 11) as f64 + 0.5) / (1u64 << 53) as f64
        };
        let (a, b) = (u(), u());
        (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos()
    };
    let mut data = vec![0u16; w * h];
    for y in 0..h {
        for x in 0..w {
            let v = 512.0
                + 1000.0 * (1.0 + 0.3 * scene.at(x as f64 + shift.0, y as f64 + shift.1, blur))
                + noise * gauss();
            data[y * w + x] = v.clamp(0.0, 16383.0) as u16;
        }
    }
    strehl_raw::Frame {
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
            black: 512.0,
            white: 16383.0,
        },
        iso: Some(100.0),
        wb_coeffs: [1.0; 4],
        xyz_to_cam_rgbe: [[0.0; 3]; 4],
        color_matrices: Vec::new(),
        camera: "synthetic".into(),
        path: PathBuf::from("synthetic"),
    }
}

#[test]
fn lattice_cross_is_free_of_noise_bias_and_dephased() {
    // Noise-free: the de-phased cross equals the auto power in B1 and B2.
    let scene = Scene::new(7, 60);
    let f = frame(&scene, 512, 512, (0.0, 0.0), 0.0, 0.0, 1);
    let p = frame_powers(&f, 0.0);
    assert_eq!((p.cols, p.rows), (2, 2));
    for t in &p.tiles {
        for b in 0..2 {
            let r = t.cross[b] / t.auto[b];
            assert!((r - 1.0).abs() < 0.03, "band {b}: cross / auto {r}");
        }
    }
    // With noise: the auto power rises, the cross power does not.
    let g = frame(&scene, 512, 512, (0.0, 0.0), 0.0, 40.0, 2);
    let q = frame_powers(&g, 0.0);
    for (a, b) in p.tiles.iter().zip(&q.tiles) {
        assert!(
            b.auto[1] - b.cross[1] > 10.0 * (a.auto[1] - a.cross[1]).abs().max(1e-12),
            "noise must show in the auto power, not the cross"
        );
        let r = b.cross[1] / a.cross[1];
        assert!(
            (r - 1.0).abs() < 0.15,
            "B2 cross with noise over without: {r}"
        );
    }
}

#[test]
fn the_probe_reads_one_against_itself_and_follows_a_planted_blur() {
    let scene = Scene::new(11, 80);
    let (w, h) = (1024, 768);
    // Two exposures of a still scene, independent noise.
    let long: Vec<FramePowers> = (0..2)
        .map(|k| frame_powers(&frame(&scene, w, h, (0.0, 0.0), 0.0, 6.0, 10 + k), 0.0))
        .collect();
    let short: Vec<FramePowers> = (0..2)
        .map(|k| frame_powers(&frame(&scene, w, h, (0.0, 0.0), 0.0, 6.0, 20 + k), 0.0))
        .collect();
    let p = probe(&long, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(
        (p.kept[1] - 1.0).abs() < 0.02,
        "same against same: B2 {}",
        p.kept[1]
    );
    assert!(p.blur_px < 0.1, "same against same: blur {}", p.blur_px);
    // A blur of 0.3 px inside the long exposure (the scene itself blurred).
    let blurred: Vec<FramePowers> = (0..2)
        .map(|k| frame_powers(&frame(&scene, w, h, (0.0, 0.0), 0.3, 6.0, 30 + k), 0.0))
        .collect();
    let q = probe(&blurred, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(
        (q.blur_px - 0.3).abs() < 0.045,
        "planted 0.3 px read {}",
        q.blur_px
    );
    // The same plant through the measure's own planting path (the green
    // quincunx blurred at the scene's frequency).
    let planted: Vec<FramePowers> = (0..2)
        .map(|k| frame_powers(&frame(&scene, w, h, (0.0, 0.0), 0.0, 6.0, 40 + k), 0.3))
        .collect();
    let r = probe(&planted, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(
        (r.blur_px - 0.3).abs() < 0.045,
        "planted (quincunx path) 0.3 px read {}",
        r.blur_px
    );
    // The blur's errors: `blur_px_se` the tile bootstrap alone (as
    // `kept_se`), `blur_px_err` one probe's (as `kept_err`, with the floor).
    assert!(
        q.blur_px_se < q.blur_px_err
            && (q.blur_px_err - 0.25 * (q.blur_px_hi - q.blur_px_lo)).abs() < 1e-12,
        "se {} err {}",
        q.blur_px_se,
        q.blur_px_err
    );
    // The short group blurred (0.6 px) and the long one sharp: no reference.
    let smeared: Vec<FramePowers> = (0..2)
        .map(|k| frame_powers(&frame(&scene, w, h, (0.0, 0.0), 0.6, 6.0, 50 + k), 0.0))
        .collect();
    let s = probe(&long, &smeared, PROBE_LEVEL_MIN).unwrap();
    assert!(
        s.kept[1] > 1.1 && s.inconclusive,
        "{:?} {:?}",
        s.kept,
        s.reasons
    );
    assert!(
        s.reasons
            .iter()
            .any(|r| r.contains("the short group was blurred")),
        "{:?}",
        s.reasons
    );
}

#[test]
fn a_probe_without_detail_refuses() {
    let flat = Scene { waves: Vec::new() };
    let long = vec![frame_powers(
        &frame(&flat, 512, 512, (0.0, 0.0), 0.0, 6.0, 1),
        0.0,
    )];
    let short = vec![frame_powers(
        &frame(&flat, 512, 512, (0.0, 0.0), 0.0, 6.0, 2),
        0.0,
    )];
    assert!(probe(&long, &short, PROBE_LEVEL_MIN).is_err());
}

/// A four-shot group of a synthetic scene: members at the A7CR's nominal
/// places (x, y) (0, 0), (0, 1), (-1, 1), (-1, 0) plus `extra`.
fn group(scene: &Scene, extra: [(f64, f64); 4]) -> Vec<strehl_raw::Frame> {
    let places = [(0.0, 0.0), (0.0, 1.0), (-1.0, 1.0), (-1.0, 0.0)];
    (0..4)
        .map(|k| {
            // Member k's photosite p + o sees member 1's p: its scene is
            // sampled at p - o.
            let o = (places[k].0 + extra[k].0, places[k].1 + extra[k].1);
            frame(scene, 1536, 1536, (-o.0, -o.1), 0.0, 4.0, 100 + k as u64)
        })
        .collect()
}

#[test]
fn member_offsets_follow_the_planted_places_and_report_a_slip() {
    let scene = Scene::new(3, 120);
    let extra = [(0.0, 0.0), (0.1, -0.2), (-0.15, 0.25), (0.05, 0.0)];
    let g = group(&scene, extra);
    let refs: Vec<&strehl_raw::Frame> = g.iter().collect();
    let p = group_placement(&refs);
    assert!(!p.unmeasured);
    assert!(p.parities_covered, "{p:?}");
    let places = [(0.0, 0.0), (0.0, 1.0), (-1.0, 1.0), (-1.0, 0.0)];
    for k in 1..4 {
        let m = &p.members[k];
        let want = (places[k].0 + extra[k].0, places[k].1 + extra[k].1);
        assert!(
            (m.offset[0] - want.0).abs() < 0.05 && (m.offset[1] - want.1).abs() < 0.05,
            "member {}: {:?} against {want:?}",
            k + 1,
            m.offset
        );
    }
    // A whole-photosite slip: member 3 landed on member 2's place.
    let slipped = [&g[0], &g[1], &g[1], &g[3]];
    let q = group_placement(&slipped);
    assert!(!q.parities_covered);
    assert_eq!(q.shared_parity, vec![[2, 3]]);
    // The covering places put one of the two a whole photosite from its own.
    assert_eq!(q.past_half.len(), 1, "{q:?}");
    let k = q.past_half[0];
    assert!(k == 2 || k == 3);
    let d = q.members[k - 1].displacement;
    // Member 2's own offset carried (0.1, -0.2) beyond its place.
    assert!(
        (d[0].abs() - 1.0).abs() < 0.15 && d[1].abs() < 0.25,
        "{d:?}"
    );
    assert!(p.past_half.is_empty() && p.shared_parity.is_empty());
}

#[test]
fn a_window_on_dark_ground_reads_zero_shift_and_the_guard_keeps_it_out() {
    // Left half: the subject. Right half: dark ground (5 DN) carrying a
    // fixed pattern common to every member (same seed), plus fresh noise.
    let scene = Scene::new(5, 120);
    let mut g = group(&scene, [(0.0, 0.0); 4]);
    let (w, h) = (1536usize, 1536usize);
    let mut s = 99u64;
    let pattern: Vec<f64> = (0..w * h)
        .map(|_| {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            ((s >> 11) as f64 / (1u64 << 53) as f64 - 0.5) * 24.0
        })
        .collect();
    for f in &mut g {
        for y in 0..h {
            for x in w / 2..w {
                f.data[y * w + x] = (512.0 + 5.0 + pattern[y * w + x]).round() as u16;
            }
        }
    }
    let refs: Vec<&strehl_raw::Frame> = g.iter().collect();
    // Unguarded: a window on the ground reads the fixed pattern, at zero
    // shift, for every member.
    let ground = group_placement_in(&refs, &[[w / 2 + 256, 512]]);
    for m in &ground.members[1..] {
        assert!(
            m.offset[0].abs() < 0.2 && m.offset[1].abs() < 0.2,
            "the ground window should read zero shift, read {:?}",
            m.offset
        );
    }
    assert!(!ground.parities_covered);
    // Guarded: no chosen window lies on the ground, and the offsets are
    // the members' places.
    let windows = placement_windows(&refs);
    assert!(!windows.is_empty());
    assert!(
        windows.iter().all(|w0| w0[0] + WINDOW / 2 <= w / 2),
        "{windows:?}"
    );
    let p = group_placement(&refs);
    assert!(p.parities_covered, "{p:?}");
}

// ------------------------------------------------------------------ the rework

const FN: usize = 1024;

/// What a scene's detail looks like through the lens: a 1/f scene, band
/// limited below 0.24 cycles/px (no folds) or through a diffraction-limited
/// lens of cutoff 0.55 cycles/px (the f/8 with converter case of the
/// review: detail up to 0.5 on an axis, above the lattices' limit).
#[derive(Clone, Copy)]
enum Lens {
    Band,
    Sharp,
}

/// A `FN` x `FN` contrast field of white noise shaped by `lens` and by
/// `transfer(f)` (amplitude), by FFT; normalised to unit rms before the
/// transfer.
fn field(seed: u64, lens: Lens, transfer: &dyn Fn(f64) -> f64) -> Vec<f64> {
    let n = FN;
    let mut s = seed | 1;
    let mut u = move || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        ((s >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    };
    let mut x: Vec<C64> = (0..n * n)
        .map(|_| {
            let (a, b) = (u(), u());
            C64 {
                re: (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos(),
                im: 0.0,
            }
        })
        .collect();
    fft2_any(&mut x, n, false);
    let mut shaped = x.clone();
    for y in 0..n {
        for xx in 0..n {
            let f = freq(y, n).hypot(freq(xx, n));
            let mut h = if f == 0.0 {
                0.0
            } else {
                1.0 / (1.0 + f / 0.03)
            };
            h *= match lens {
                Lens::Band => f64::from(u8::from(f < 0.24)),
                Lens::Sharp => {
                    let v = (f / 0.55).min(1.0);
                    (2.0 / std::f64::consts::PI) * (v.acos() - v * (1.0 - v * v).sqrt())
                }
            };
            let i = y * n + xx;
            x[i].re *= h;
            x[i].im *= h;
            let t = h * transfer(f);
            shaped[i].re *= t;
            shaped[i].im *= t;
        }
    }
    fft2_any(&mut x, n, true);
    fft2_any(&mut shaped, n, true);
    let rms = (x.iter().map(|v| v.re * v.re).sum::<f64>() / (n * n) as f64).sqrt();
    shaped.iter().map(|v| v.re / rms).collect()
}

/// A frame of a field: `level` DN times `light(x)`, 30 % contrast, Gaussian
/// noise of 2 DN, plus `offset` DN that black subtraction leaves.
fn field_frame(
    field: &[f64],
    level: f64,
    light: &dyn Fn(usize) -> f64,
    offset: f64,
    seed: u64,
) -> strehl_raw::Frame {
    let mut f = frame(
        &Scene { waves: Vec::new() },
        FN,
        FN,
        (0.0, 0.0),
        0.0,
        0.0,
        1,
    );
    let mut s = seed | 1;
    let mut u = move || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        ((s >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    };
    for (i, d) in f.data.iter_mut().enumerate() {
        let (a, b) = (u(), u());
        let g = (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos();
        let v = 512.0 + level * light(i % FN) * (1.0 + 0.3 * field[i]) + offset + 2.0 * g;
        *d = v.round().clamp(0.0, 16383.0) as u16;
    }
    f
}

/// The noise model of [`field_frame`]: a constant 2 DN.
fn two_dn() -> NoiseModel {
    let levels = strehl_core::noise::Levels {
        black: 512.0,
        white: 16383.0,
    };
    let g = 1e-6f32;
    let p = strehl_core::noise::PlaneNoise {
        gain_dn_per_e: g,
        read_noise_e: 2.0 / g,
        levels,
    };
    NoiseModel::new([p; 4], 100.0, strehl_core::noise::Provenance::Profile)
}

/// Four members of a field (independent noise), plant `plant` px.
fn members(
    field: &[f64],
    level: f64,
    light: &dyn Fn(usize) -> f64,
    offset: f64,
    seed: u64,
    plant: f64,
) -> Vec<FramePowers> {
    let model = two_dn();
    (0..4)
        .map(|k| {
            frame_powers_with_noise(
                &field_frame(field, level, light, offset, seed + k),
                plant,
                Some(&model),
            )
        })
        .collect()
}

fn gauss(s: f64) -> impl Fn(f64) -> f64 {
    move |f: f64| (-2.0 * std::f64::consts::PI.powi(2) * s * s * f * f).exp()
}

fn even(_: usize) -> f64 {
    1.0
}

#[test]
fn aliasing_reads_stiller_unless_modelled() {
    // Review of lane c3c2, finding 4: with detail above the lattices'
    // limit a blur reads about 10 % low. The band-limited model shows the
    // bias (control); the probe's fold model removes most of it.
    let short = members(
        &field(21, Lens::Sharp, &|_| 1.0),
        1000.0,
        &even,
        0.0,
        10,
        0.0,
    );
    let long = members(
        &field(21, Lens::Sharp, &gauss(0.3)),
        1000.0,
        &even,
        0.0,
        20,
        0.0,
    );
    let p = probe(&long, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(
        p.folded_share[1] > 0.05,
        "the scene must fold: {:?}",
        p.folded_share
    );
    assert!(
        p.blur_px_no_folds < 0.3 * 0.96,
        "control: without the fold model the blur must read low, read {}",
        p.blur_px_no_folds
    );
    // 16 tiles here read 0.290 (no folds 0.269); the 2048 px sweep of the
    // lane's record reads 0.299 to 0.300 at 0.3 px.
    assert!(
        (p.blur_px - 0.3).abs() < 0.3 * 0.05,
        "with the fold model: {} against 0.3 (no folds {})",
        p.blur_px,
        p.blur_px_no_folds
    );
    assert!(!p.inconclusive, "{:?}", p.reasons);
}

#[test]
fn the_planted_blur_blurs_the_folds_where_they_sit() {
    // The plant blurs the green quincunx at the scene's frequency: on a
    // scene with folds it must read what the same blur in the scene reads.
    let still = field(23, Lens::Sharp, &|_| 1.0);
    let short = members(&still, 1000.0, &even, 0.0, 30, 0.0);
    let planted = members(&still, 1000.0, &even, 0.0, 40, 0.3);
    let in_scene = members(
        &field(23, Lens::Sharp, &gauss(0.3)),
        1000.0,
        &even,
        0.0,
        50,
        0.0,
    );
    let p = probe(&planted, &short, PROBE_LEVEL_MIN).unwrap();
    let q = probe(&in_scene, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(
        (p.kept[1] - q.kept[1]).abs() < 0.01,
        "B2 kept: planted {} against in the scene {}",
        p.kept[1],
        q.kept[1]
    );
    assert!(
        (p.blur_px - 0.3).abs() < 0.3 * 0.05,
        "planted 0.3 read {}",
        p.blur_px
    );
}

#[test]
fn a_level_offset_is_removed_when_the_levels_span_and_flagged_when_they_do_not() {
    // Review of lane c3c2, finding 1: a DN of offset at a short level of 60
    // DN read as 0.17 px of blur.
    let still = field(31, Lens::Band, &|_| 1.0);
    let ramp = |x: usize| 0.1 + 0.9 * x as f64 / FN as f64;
    let short = members(&still, 150.0, &ramp, 1.0, 60, 0.0);
    let long = members(&still, 1200.0, &ramp, 0.0, 70, 0.0);
    let p = probe(&long, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(p.levels.iter().all(|l| l.used), "{:?}", p.levels);
    for l in &p.levels {
        // One DN too high in the short: one DN is taken off its levels.
        assert!(
            (l.offset_dn + 1.0).abs() < 0.3,
            "offset read {}",
            l.offset_dn
        );
    }
    assert!(
        (p.kept_uncorrected[1] - 1.0).abs() > 0.01,
        "control: uncorrected the offset must show, read {:?}",
        p.kept_uncorrected
    );
    assert!(
        (p.kept[0] - 1.0).abs() < 0.004 && (p.kept[1] - 1.0).abs() < 0.006,
        "corrected: {:?}",
        p.kept
    );
    assert!(!p.inconclusive, "{:?}", p.reasons);
    // Evenly lit: the levels do not span, the offset stays and is flagged.
    let short = members(&still, 60.0, &even, -1.0, 80, 0.0);
    let long = members(&still, 480.0, &even, 0.0, 90, 0.0);
    let q = probe(&long, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(q.levels.iter().all(|l| !l.used));
    assert!(q.kept[1] < 0.985, "the offset reads as loss: {:?}", q.kept);
    assert!(q.inconclusive, "a flat loss must be flagged: {q:?}");
}

#[test]
fn a_focus_change_is_inconclusive_and_motion_is_not() {
    // Review of lane c3c2, finding 4: a focus change between the exposures
    // read as motion. On this lens a focus change loses power about in
    // proportion to f (the through-focus width falls as f^-0.5: 67 lens
    // units at 0.09 cycles/px, 43 at 0.22, the frontier fusion lane's), where
    // motion loses it as f^2.
    let still = field(37, Lens::Band, &|_| 1.0);
    let short = members(&still, 1000.0, &even, 0.0, 100, 0.0);
    // Power kept exp(-0.13 f / 0.22): 12 % lost at 0.22 cycles/px.
    let defocus = field(37, Lens::Band, &|f: f64| (-0.5 * 0.13 * f / 0.22).exp());
    let p = probe(
        &members(&defocus, 1000.0, &even, 0.0, 110, 0.0),
        &short,
        PROBE_LEVEL_MIN,
    )
    .unwrap();
    assert!(
        p.inconclusive,
        "focus change: flat {} +- {}",
        p.flat, p.flat_err
    );
    let motion = field(37, Lens::Band, &gauss(0.3));
    let q = probe(
        &members(&motion, 1000.0, &even, 0.0, 120, 0.0),
        &short,
        PROBE_LEVEL_MIN,
    )
    .unwrap();
    assert!(!q.inconclusive, "motion: {:?}", q.reasons);
    assert!((q.blur_px - 0.3).abs() < 0.03, "motion read {}", q.blur_px);
}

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
fn band_limited_gaussian_transfer_is_the_continuous_one() {
    for sigma in [0.15, 0.3, 0.6] {
        let k = band_limited_gaussian(sigma);
        let r = (k.len() / 2) as f64;
        for i in 0..=40 {
            let f = i as f64 * 0.01;
            let h: f64 = k
                .iter()
                .enumerate()
                .map(|(j, v)| v * (2.0 * std::f64::consts::PI * f * (j as f64 - r)).cos())
                .sum();
            let want = (-2.0 * std::f64::consts::PI.powi(2) * sigma * sigma * f * f).exp();
            assert!(
                (h - want).abs() < 0.01,
                "sigma {sigma} f {f}: {h} against {want}"
            );
        }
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
    // The same plant through the measure's own planting path.
    let planted: Vec<FramePowers> = (0..2)
        .map(|k| frame_powers(&frame(&scene, w, h, (0.0, 0.0), 0.0, 6.0, 40 + k), 0.3))
        .collect();
    let r = probe(&planted, &short, PROBE_LEVEL_MIN).unwrap();
    assert!(
        (r.blur_px - 0.3).abs() < 0.045,
        "planted (lattice path) 0.3 px read {}",
        r.blur_px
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

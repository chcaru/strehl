use super::*;

/// A deterministic textured scene: Gaussian blobs of many sizes.
fn scene(w: usize, h: usize, seed: u64, blobs: usize, amp: f32) -> Img {
    let mut s = seed;
    let mut rnd = || {
        s = s
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((s >> 33) as f64) / (1u64 << 31) as f64
    };
    let mut out = Img::new(w, h);
    let mut list = Vec::new();
    for _ in 0..blobs {
        let cx = rnd() * w as f64;
        let cy = rnd() * h as f64;
        let r = 1.5 + 30.0 * rnd() * rnd();
        let a = amp as f64 * (0.2 + rnd());
        list.push((cx, cy, r, a));
    }
    out.v.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            let mut v = 0.0f64;
            for &(cx, cy, r, a) in &list {
                let d2 = ((x as f64 - cx).powi(2) + (y as f64 - cy).powi(2)) / (r * r);
                if d2 < 16.0 {
                    v += a * (-0.5 * d2).exp();
                }
            }
            *o = v as f32;
        }
    });
    out
}

fn blur(img: &Img, sigma: f64) -> Img {
    let r = (3.0 * sigma).ceil() as isize;
    let k: Vec<f32> = (-r..=r)
        .map(|i| (-0.5 * (i as f64 / sigma).powi(2)).exp() as f32)
        .collect();
    let s: f32 = k.iter().sum();
    let k: Vec<f32> = k.iter().map(|v| v / s).collect();
    let (w, h) = (img.w as isize, img.h as isize);
    let mut tmp = Img::new(img.w, img.h);
    for y in 0..h {
        for x in 0..w {
            let mut a = 0.0;
            for (i, kv) in k.iter().enumerate() {
                let xx = (x + i as isize - r).clamp(0, w - 1);
                a += kv * img.v[(y * w + xx) as usize];
            }
            tmp.v[(y * w + x) as usize] = a;
        }
    }
    let mut out = Img::new(img.w, img.h);
    for y in 0..h {
        for x in 0..w {
            let mut a = 0.0;
            for (i, kv) in k.iter().enumerate() {
                let yy = (y + i as isize - r).clamp(0, h - 1);
                a += kv * tmp.v[(yy * w + x) as usize];
            }
            out.v[(y * w + x) as usize] = a;
        }
    }
    out
}

#[test]
fn the_switch_parses_and_refuses_a_typo() {
    assert_eq!(parse(None).unwrap(), Mode::Off);
    for v in ["", "off", "0", " off "] {
        assert_eq!(parse(Some(v)).unwrap(), Mode::Off, "{v:?}");
    }
    assert_eq!(
        parse(Some("on")).unwrap(),
        Mode::On {
            when: When::All,
            placebo: Placebo::None
        }
    );
    assert_eq!(
        parse(Some("after")).unwrap(),
        Mode::On {
            when: When::After,
            placebo: Placebo::None
        }
    );
    assert_eq!(
        parse(Some("shift:3,-2.5")).unwrap(),
        Mode::On {
            when: When::All,
            placebo: Placebo::Shift(3.0, -2.5)
        }
    );
    assert_eq!(
        parse(Some("far")).unwrap(),
        Mode::On {
            when: When::All,
            placebo: Placebo::Far
        }
    );
    // Failing inputs.
    for v in ["yes", "shift:3", "shift:a,b", "shift:inf,0", "onn"] {
        assert!(parse(Some(v)).is_err(), "{v:?} must be refused");
    }
    assert_eq!(level_from(None).unwrap(), DEFAULT_LEVEL);
    assert_eq!(level_from(Some("3")).unwrap(), 3);
    for v in ["0", "8", "x", "-1"] {
        assert!(level_from(Some(v)).is_err(), "{v:?}");
    }
}

#[test]
fn the_diffraction_factor_matches_the_simulated_pyramid() {
    // diffraction.py (1/f field through the engine's pyramid, Airy MTFs at
    // N_eff 13.1 and 51.5): green bands 3..6 1.108 / 1.050 / 1.025 / 1.012.
    for (b, want) in [(3, 1.108), (4, 1.050), (5, 1.025), (6, 1.012)] {
        let got = diffraction_factor(1, b, 5.6, 22.0);
        assert!(
            (got - want).abs() < 0.01 * want,
            "band {b}: {got} vs {want}"
        );
    }
    // Red loses more to diffraction than blue.
    assert!(diffraction_factor(0, 4, 5.6, 22.0) > diffraction_factor(2, 4, 5.6, 22.0));
    // Failing input: equal apertures need no compensation.
    assert!((diffraction_factor(1, 4, 22.0, 22.0) - 1.0).abs() < 1e-12);
}

#[test]
fn the_index_reads_relative_and_absolute_files() {
    let dir = std::env::temp_dir().join(format!("strehl-guide-index-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let abs = dir.join("elsewhere.ARW");
    let text = serde_json::json!({
        "schema": "strehl-guide-v1",
        "frames": [
            {"file": "before-1.ARW.straw", "position": 56900, "when": "before"},
            {"file": abs, "position": 59850.0, "when": "after"}
        ]
    });
    let idx = dir.join("guide.json");
    std::fs::write(&idx, text.to_string()).unwrap();
    let frames = read_index(&idx).unwrap();
    assert_eq!(frames.len(), 2);
    assert_eq!(frames[0].path, dir.join("before-1.ARW.straw"));
    assert_eq!(frames[0].position, Some(56900.0));
    assert_eq!(frames[1].path, abs);
    assert_eq!(select(frames.clone(), When::Before).len(), 1);
    assert_eq!(select(frames.clone(), When::After)[0].path, abs);
    // The folder form and discovery from a stack.
    let (p, f) = discover(Path::new("unused"), Some(&dir)).unwrap().unwrap();
    assert_eq!((p, f.len()), (idx.clone(), 2));
    assert!(
        discover(&dir, None).unwrap().is_none(),
        "no guide/ under it"
    );
    // Failing input: another schema.
    std::fs::write(&idx, r#"{"schema":"strehl-capture-v2","frames":[]}"#).unwrap();
    assert!(read_index(&idx).is_err());
    std::fs::remove_dir_all(&dir).ok();
}

#[test]
fn the_replacement_is_the_coarse_collapse_of_the_reference() {
    let (w, h) = (300, 200);
    let m = scene(w, h, 1, 400, 100.0);
    let g = scene(w, h, 2, 400, 100.0);
    let ones = {
        let mut o = Img::new(w, h);
        o.v.fill(1.0);
        o
    };
    for k in [2usize, 4] {
        let den = ones.down(k);
        let c = coarse_correction(&m, &g, &ones, &den, k);
        let sizes = chain(w, h, k);
        // m's bands finer than K, and g's level-K Gaussian, collapsed.
        let lo_m = up(&m.down(k), &sizes);
        let lo_g = up(&g.down(k), &sizes);
        let mut worst = 0.0f32;
        for i in 0..w * h {
            let out = m.v[i] + c.v[i];
            let want = (m.v[i] - lo_m.v[i]) + lo_g.v[i];
            worst = worst.max((out - want).abs());
        }
        assert!(worst < 1e-3, "K={k}: {worst}");
    }
    // When the reference differs from the stack only at coarse scales (the
    // use: contamination), the output's finest band is the stack's.
    let field = blur(&scene(w, h, 5, 60, 400.0), 24.0);
    let g = Img {
        w,
        h,
        v: m.v.iter().zip(&field.v).map(|(a, b)| a + b).collect(),
    };
    for k in [3usize, 4] {
        let c = coarse_correction(&m, &g, &ones, &ones.down(k), k);
        let out = Img {
            w,
            h,
            v: m.v.iter().zip(&c.v).map(|(a, b)| a + b).collect(),
        };
        let go = gauss_chain(&out, k);
        let gm = gauss_chain(&m, k);
        let b0o = band(&go, 0);
        let b0m = band(&gm, 0);
        let (num, den2) = b0o
            .v
            .iter()
            .zip(&b0m.v)
            .fold((0.0f64, 0.0f64), |a, (o, m)| {
                (a.0 + ((o - m) as f64).powi(2), a.1 + (*m as f64).powi(2))
            });
        // MEASURED: 0.0018 (K=3) of the band's power.
        assert!(num / den2 < 1e-2, "K={k}: band 0 moved by {}", num / den2);
    }
}

#[test]
fn a_masked_hole_takes_the_surrounding_correction() {
    let (w, h) = (256, 192);
    let m = scene(w, h, 3, 200, 50.0);
    let mut g = m.clone();
    g.v.iter_mut().for_each(|v| *v += 10.0);
    let mut wgt = Img::new(w, h);
    wgt.v.fill(1.0);
    // A hole smaller than a level-4 footprint.
    for y in 90..102 {
        for x in 120..132 {
            wgt.v[y * w + x] = 0.0;
            g.v[y * w + x] = 1.0e6; // what the guide says there must not leak
        }
    }
    let den = wgt.down(4);
    let c = coarse_correction(&m, &g, &wgt, &den, 4);
    for y in 85..107 {
        for x in 115..137 {
            let v = c.v[y * w + x];
            assert!((v - 10.0).abs() < 0.05, "({x},{y}) {v}");
        }
    }
    // Failing control: without the mask the hole's value leaks.
    let ones = {
        let mut o = Img::new(w, h);
        o.v.fill(1.0);
        o
    };
    let c2 = coarse_correction(&m, &g, &ones, &ones.down(4), 4);
    assert!(c2.v[96 * w + 126] > 1000.0);
}

#[test]
fn registration_recovers_a_planted_affine() {
    let (gw, gh) = (900, 640);
    let guide = scene(gw, gh, 7, 3000, 400.0);
    // Output grid: smaller, at an origin, under a planted transform.
    let (w, h) = (820, 560);
    let origin = (30usize, 25usize);
    let s = 1.0 + 2000e-6;
    let th = 1.0e-3f64;
    let truth = Affine {
        a: [s * th.cos(), -s * th.sin(), s * th.sin(), s * th.cos()],
        t: [2.0 * origin.0 as f64 + 3.3, 2.0 * origin.1 as f64 - 2.1],
    };
    let mut out = Img::new(w, h);
    for y in 0..h {
        for x in 0..w {
            let (u, v) = truth.apply(2.0 * x as f64 + 0.5, 2.0 * y as f64 + 0.5);
            out.v[y * w + x] = 1.7 * guide.bilinear((u - 0.5) / 2.0, (v - 0.5) / 2.0) + 5.0;
        }
    }
    let merged = Channels {
        w,
        h,
        c: [out.clone(), out.clone(), out],
        pos: [(0.5, 0.5); 3],
    };
    let target = RegTarget::new(&merged, 1.0e9);
    let init = Affine::shift([2.0 * origin.0 as f64, 2.0 * origin.1 as f64]);
    let (got, rms) = register(&target, 1, (0.5, 0.5), &guide, (0.5, 0.5), init, 4, 0);
    assert!(rms.is_finite());
    let mut worst = 0.0f64;
    for (x, y) in [
        (0.0, 0.0),
        (1640.0, 0.0),
        (0.0, 1120.0),
        (1640.0, 1120.0),
        (820.0, 560.0),
    ] {
        let a = truth.apply(x, y);
        let b = got.apply(x, y);
        worst = worst.max(((a.0 - b.0).powi(2) + (a.1 - b.1).powi(2)).sqrt());
    }
    assert!(
        worst < 0.1,
        "registration off by {worst} px: {got:?} vs {truth:?}"
    );
    // Failing control: the identity start is off by the planted transform.
    let mut start_err = 0.0f64;
    for (x, y) in [(0.0, 0.0), (1640.0, 1120.0)] {
        let a = truth.apply(x, y);
        let b = init.apply(x, y);
        start_err = start_err.max(((a.0 - b.0).powi(2) + (a.1 - b.1).powi(2)).sqrt());
    }
    assert!(start_err > 2.0, "{start_err}");
}

/// A subject on black ground; the stack carries a glow of its own light
/// over the ground, the guide does not.
fn glow_case(w: usize, h: usize) -> (Img, Img) {
    let mut truth = scene(w, h, 11, 2500, 600.0);
    // Ground: the outer band of the frame is black (10 DN).
    for y in 0..h {
        for x in 0..w {
            let dx = (x as f64 - w as f64 / 2.0) / (w as f64 * 0.3);
            let dy = (y as f64 - h as f64 / 2.0) / (h as f64 * 0.3);
            if dx * dx + dy * dy > 1.0 {
                truth.v[y * w + x] = 10.0;
            } else {
                truth.v[y * w + x] += 200.0;
            }
        }
    }
    let glow = blur(&truth, 48.0);
    let mut stack = truth.clone();
    stack
        .v
        .iter_mut()
        .zip(&glow.v)
        .for_each(|(s, g)| *s += 0.15 * (g - 10.0).max(0.0));
    (truth, stack)
}

fn ring_excess(img: &Img, truth: &Img, lo: f64, hi: f64) -> f64 {
    let (w, h) = (img.w, img.h);
    let mut s = 0.0;
    let mut n = 0.0;
    for y in 0..h {
        for x in 0..w {
            let dx = (x as f64 - w as f64 / 2.0) / (w as f64 * 0.3);
            let dy = (y as f64 - h as f64 / 2.0) / (h as f64 * 0.3);
            let r = (dx * dx + dy * dy).sqrt();
            if r > lo && r < hi {
                s += (img.v[y * w + x] - truth.v[y * w + x]) as f64;
                n += 1.0;
            }
        }
    }
    s / n
}

fn run(stack: &Img, guide: &Img, pin: f32, k: usize) -> Outcome {
    let (w, h) = (stack.w, stack.h);
    let merged = Channels {
        w,
        h,
        c: [stack.clone(), stack.clone(), stack.clone()],
        pos: [(0.5, 0.5); 3],
    };
    let reference = Reference {
        g: [guide.clone(), guide.clone(), guide.clone()],
        valid: vec![1; w * h],
        clipped: vec![0; w * h],
        frames: Vec::new(),
    };
    correct(&merged, reference, pin, k, None).unwrap()
}

#[test]
fn the_glow_on_the_ground_goes_and_the_far_ground_stays() {
    let (w, h) = (1024, 768);
    let (truth, stack) = glow_case(w, h);
    let out = run(&stack, &truth, 16000.0, DEFAULT_LEVEL);
    let fixed = Img {
        w,
        h,
        v: stack
            .v
            .iter()
            .zip(&out.correction[1].v)
            .map(|(a, b)| a + b)
            .collect(),
    };
    let before = ring_excess(&stack, &truth, 1.05, 1.3);
    let after = ring_excess(&fixed, &truth, 1.05, 1.3);
    assert!(before > 5.0, "the case has no glow: {before}");
    assert!(after.abs() < 0.2 * before, "glow {before} -> {after}");
    // The far ground (the frame's corners) stays where the stack had it.
    let far_before = ring_excess(&stack, &truth, 1.62, 9.0);
    let far_after = ring_excess(&fixed, &truth, 1.62, 9.0);
    assert!(
        (far_after - far_before).abs() < 0.5,
        "{far_before} -> {far_after}"
    );
    // Fine bands unchanged.
    let go = gauss_chain(&fixed, 1);
    let gs = gauss_chain(&stack, 1);
    let (b0o, b0s) = (band(&go, 0), band(&gs, 0));
    let (num, den) = b0o
        .v
        .iter()
        .zip(&b0s.v)
        .fold((0.0f64, 0.0f64), |a, (o, s)| {
            (a.0 + ((o - s) as f64).powi(2), a.1 + (*s as f64).powi(2))
        });
    assert!(num / den < 1e-3, "band 0 moved by {}", num / den);
    // Failing control: a reference displaced by 6 px agrees worse with
    // the truth than the stack's own coarse bands near the subject.
    let mut shifted = Img::new(w, h);
    for y in 0..h {
        for x in 0..w {
            shifted.v[y * w + x] = truth.bilinear(x as f64 - 6.0, y as f64);
        }
    }
    let out_s = run(&stack, &shifted, 16000.0, DEFAULT_LEVEL);
    let err = |c: &Img| -> f64 {
        let fixed: Vec<f32> = stack.v.iter().zip(&c.v).map(|(a, b)| a + b).collect();
        let d = Img {
            w,
            h,
            v: fixed.iter().zip(&truth.v).map(|(a, b)| a - b).collect(),
        };
        // Level 3, on the band straddling the subject's outline, after the
        // best gain and offset (a veil over the whole subject reads as gain).
        let _ = d;
        let lo_o = Img { w, h, v: fixed }.down(3);
        let lo_t = truth.down(3);
        let mut pts = Vec::new();
        for y in 0..lo_o.h {
            for x in 0..lo_o.w {
                let dx = (8.0 * x as f64 - w as f64 / 2.0) / (w as f64 * 0.3);
                let dy = (8.0 * y as f64 - h as f64 / 2.0) / (h as f64 * 0.3);
                let r = (dx * dx + dy * dy).sqrt();
                if (0.85..1.25).contains(&r) {
                    let i = y * lo_o.w + x;
                    pts.push((lo_t.v[i] as f64, lo_o.v[i] as f64));
                }
            }
        }
        let n = pts.len() as f64;
        let (mx, my) = pts
            .iter()
            .fold((0.0, 0.0), |a, p| (a.0 + p.0 / n, a.1 + p.1 / n));
        let (sxy, sxx) = pts.iter().fold((0.0, 0.0), |a, p| {
            (a.0 + (p.0 - mx) * (p.1 - my), a.1 + (p.0 - mx).powi(2))
        });
        let slope = sxy / sxx;
        (pts.iter()
            .map(|p| (p.1 - my - slope * (p.0 - mx)).powi(2))
            .sum::<f64>()
            / n)
            .sqrt()
    };
    let e_good = err(&out.correction[1]);
    let e_shift = err(&out_s.correction[1]);
    assert!(e_shift > 1.5 * e_good, "placebo {e_shift} vs {e_good}");
}

#[test]
fn a_glint_keeps_its_own_light() {
    let (w, h) = (1024, 768);
    let (truth, mut stack) = glow_case(w, h);
    let pin = 16000.0f32;
    let mut guide = truth.clone();
    // A glint the stopped-down frame sees at half its wide-open level.
    for y in 380..388 {
        for x in 500..508 {
            stack.v[y * w + x] = 0.8 * pin;
            guide.v[y * w + x] = 0.4 * pin;
        }
    }
    let glint_sum = |img: &Img| -> f64 {
        let mut s = 0.0;
        for y in 376..392 {
            for x in 496..512 {
                s += img.v[y * w + x] as f64;
            }
        }
        s
    };
    let out = run(&stack, &guide, pin, DEFAULT_LEVEL);
    let fixed = Img {
        w,
        h,
        v: stack
            .v
            .iter()
            .zip(&out.correction[1].v)
            .map(|(a, b)| a + b)
            .collect(),
    };
    let kept = glint_sum(&fixed) / glint_sum(&stack);
    assert!((kept - 1.0).abs() < 0.05, "glint kept {kept}");
    assert!(out.specular_share > 0.0);
    // Failing control: unmasked replacement takes the guide's dimmer glint.
    let ones = {
        let mut o = Img::new(w, h);
        o.v.fill(1.0);
        o
    };
    let c = coarse_correction(
        &stack,
        &guide,
        &ones,
        &ones.down(DEFAULT_LEVEL),
        DEFAULT_LEVEL,
    );
    let naive = Img {
        w,
        h,
        v: stack.v.iter().zip(&c.v).map(|(a, b)| a + b).collect(),
    };
    // The unmasked control prints a dark ring around the glint (its guide
    // glint is dimmer): the ring 10 to 30 px out loses light. Masked, the
    // ring keeps the reference's level.
    let ring = |img: &Img| -> f64 {
        let (mut s, mut n) = (0.0, 0.0);
        for y in 344..424 {
            for x in 464..544 {
                let r = ((x as f64 - 503.5).powi(2) + (y as f64 - 383.5).powi(2)).sqrt();
                if (10.0..30.0).contains(&r) {
                    s += (img.v[y * w + x] - truth.v[y * w + x]) as f64;
                    n += 1.0;
                }
            }
        }
        s / n
    };
    let dark_naive = ring(&naive);
    let dark_masked = ring(&fixed);
    assert!(
        dark_naive < -50.0,
        "the unmasked control left the ring at {dark_naive}"
    );
    assert!(
        dark_masked > 0.2 * dark_naive,
        "masked ring {dark_masked} vs {dark_naive}"
    );
}

#[test]
fn the_correction_reaches_every_plane_at_its_site() {
    let (w, h) = (64, 48);
    let mut corr = [Img::new(w, h), Img::new(w, h), Img::new(w, h)];
    for (c, img) in corr.iter_mut().enumerate() {
        for y in 0..h {
            for x in 0..w {
                img.v[y * w + x] = (c as f32 + 1.0) * (x as f32 + 0.5 * y as f32);
            }
        }
    }
    let sites = vec![(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 2)];
    let pos = [(0.0, 0.0), (0.5, 0.5), (1.0, 1.0)];
    let mut planes = vec![vec![0.0f32; w * h]; 4];
    add_to_planes(&mut planes, &sites, &pos, &corr);
    // Red at its own position: the field itself.
    assert_eq!(planes[0][10 * w + 10], corr[0].v[10 * w + 10]);
    // G1 sits half a full-res px right and up of green's mean: +0.25 quad px
    // in x, -0.25 in y on a ramp of slope 2 (x) and 1 (y).
    let want = 2.0 * ((10.0 + 0.25) + 0.5 * (10.0 - 0.25));
    assert!(
        (planes[1][10 * w + 10] - want).abs() < 1e-4,
        "{}",
        planes[1][10 * w + 10]
    );
}

/// Replay on a debug dump of a render (`STREHL_GUIDE_TONE_DEBUG`):
/// `N4_REPLAY=<dir>` with `STREHL_GUIDE_TONE_SOURCE` and
/// optional `N4_REPLAY_ARMS` (semicolon-separated switch values,
/// default `on`) and `N4_REPLAY_EVAL` (`after`, `before` or
/// a guide source for an independent reference). Prints one JSON line per
/// arm.
#[test]
#[ignore = "needs a render's debug dump and its guide frames"]
fn replay() {
    let dir = PathBuf::from(std::env::var("N4_REPLAY").expect("N4_REPLAY"));
    let meta: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(dir.join("meta.json")).unwrap()).unwrap();
    let (w, h) = (
        meta["width"].as_u64().unwrap() as usize,
        meta["height"].as_u64().unwrap() as usize,
    );
    let pin = meta["pin"].as_f64().unwrap() as f32;
    let read = |name: &str| -> Img {
        let b = std::fs::read(dir.join(name)).unwrap();
        Img {
            w,
            h,
            v: b.as_chunks::<4>()
                .0
                .iter()
                .map(|c| f32::from_le_bytes(*c))
                .collect(),
        }
    };
    let pos: Vec<(f64, f64)> = meta["pos"]
        .as_array()
        .unwrap()
        .iter()
        .map(|p| (p[0].as_f64().unwrap(), p[1].as_f64().unwrap()))
        .collect();
    let merged = Channels {
        w,
        h,
        c: [
            read("merged-0.f32"),
            read("merged-1.f32"),
            read("merged-2.f32"),
        ],
        pos: [pos[0], pos[1], pos[2]],
    };
    let origin = (
        meta["origin"][0].as_u64().unwrap() as usize,
        meta["origin"][1].as_u64().unwrap() as usize,
    );
    let stack = PathBuf::from(meta["stack"].as_str().unwrap());
    let source = std::env::var_os(SOURCE_ENV).map(PathBuf::from);
    let (_, all) = discover(&stack, source.as_deref())
        .unwrap()
        .expect("guide frames");
    let k = level().unwrap();
    // The independent reference.
    let eval = std::env::var("N4_REPLAY_EVAL").ok();
    let independent = eval.as_deref().map(|e| {
        let frames = match e {
            "after" => select(all.clone(), When::After),
            "before" => select(all.clone(), When::Before),
            other => discover(&stack, Some(Path::new(other))).unwrap().unwrap().1,
        };
        let r = build_reference(&merged, &frames, origin, Placebo::None, pin).unwrap();
        correct(&merged, r, pin, k, apertures(&stack, &frames)).unwrap()
    });
    // The independent reference's own profile, as if it were the output:
    // how much light the stopped-down frames put around the subject.
    if let Some(ind) = independent.as_ref() {
        let as_out = Outcome {
            correction: [0, 1, 2].map(|c| Img {
                w,
                h,
                v: ind.matched[c]
                    .v
                    .iter()
                    .zip(&merged.c[c].v)
                    .map(|(g, m)| g - m)
                    .collect(),
            }),
            flux: ind.flux,
            bands: ind.bands.clone(),
            bands_raw: ind.bands_raw.clone(),
            equal: ind.equal.clone(),
            matched: [
                ind.matched[0].clone(),
                ind.matched[1].clone(),
                ind.matched[2].clone(),
            ],
            weight: ind.weight.clone(),
            trust_cells: ind.trust_cells.clone(),
            specular_share: ind.specular_share,
            trusted_share: ind.trusted_share,
            ground_level: ind.ground_level,
            glint_ratio: ind.glint_ratio,
            frames: Vec::new(),
            level: k,
        };
        println!(
            "{}",
            metrics("eval-reference", &merged, Some(&as_out), None, k)
        );
        if let Ok(p) = std::env::var("N4_REPLAY_OUT") {
            std::fs::write(
                format!("{p}.reference"),
                metrics("eval-reference", &merged, Some(&as_out), None, k) + "\n",
            )
            .unwrap();
        }
    }
    let arms = std::env::var("N4_REPLAY_ARMS").unwrap_or_else(|_| "on".into());
    let mut results = Vec::new();
    for arm in std::iter::once("off").chain(arms.split(';')) {
        let corr = if arm == "off" {
            None
        } else {
            let Mode::On { when, placebo } = parse(Some(arm)).unwrap() else {
                panic!("{arm}")
            };
            let frames = select(all.clone(), when);
            let r = build_reference(&merged, &frames, origin, placebo, pin).unwrap();
            match correct(&merged, r, pin, k, apertures(&stack, &frames)) {
                Ok(out) => {
                    report(&out, pin);
                    Some(out)
                }
                Err(e) => {
                    let line =
                        serde_json::json!({"arm": arm, "error": format!("{e:#}")}).to_string();
                    println!("{line}");
                    results.push(line);
                    if let Ok(p) = std::env::var("N4_REPLAY_OUT") {
                        std::fs::write(p, results.join("\n") + "\n").unwrap();
                    }
                    continue;
                }
            }
        };
        let line = metrics(arm, &merged, corr.as_ref(), independent.as_ref(), k);
        println!("{line}");
        results.push(line);
        if let Ok(p) = std::env::var("N4_REPLAY_OUT") {
            std::fs::write(p, results.join("\n") + "\n").unwrap();
        }
    }
}

/// The replay's measurements of one arm (green, quad grid).
///
/// * `glow`: mean excess of the output over the far ground, by distance
///   from the subject (quad px rings), on ground samples. The subject is
///   where the stack's level-2 green exceeds 8 times the far ground's
///   level (dark-ground excess; a lower excess near the subject is less
///   glow). Fooled by: anything that darkens the near ground (a wrong
///   offset, a misregistered reference with the subject displaced away),
///   and by real light there (out-of-focus debris, the guide's own
///   diffraction glow); compare with the independent reference's own
///   profile.
/// * `agree`: rms of the level-`K` Gaussian of (output - independent
///   reference) over samples the independent reference trusts, split into
///   edge samples (top fifth of the stack's level-`K-1` band energy) and
///   the rest. Fooled by shared aperture effects (both references are
///   f/22).
fn metrics(
    arm: &str,
    merged: &Channels,
    out: Option<&Outcome>,
    ind: Option<&Outcome>,
    k: usize,
) -> String {
    let (w, h) = (merged.w, merged.h);
    let m = &merged.c[1];
    let o = match out {
        Some(out) => Img {
            w,
            h,
            v: m.v
                .iter()
                .zip(&out.correction[1].v)
                .map(|(a, b)| a + b)
                .collect(),
        },
        None => m.clone(),
    };
    // Subject and ground at level 2.
    let m2 = m.down(2);
    let o2 = o.down(2);
    let mut sorted: Vec<f32> = m2.v.clone();
    let p5 = percentile(&mut sorted, 0.05).max(1e-3);
    let subj: Vec<u8> = m2.v.iter().map(|&v| u8::from(v > 8.0 * p5)).collect();
    // Ring distance by repeated dilation (one level-2 px = 4 quad px).
    let (w2, h2) = (m2.w, m2.h);
    let mut dist = vec![u16::MAX; w2 * h2];
    let mut cur = subj.clone();
    for (i, d) in dist.iter_mut().enumerate() {
        if cur[i] != 0 {
            *d = 0;
        }
    }
    for step in 1..=96u16 {
        cur = dilate(&cur, w2, h2, 1);
        for (i, d) in dist.iter_mut().enumerate() {
            if cur[i] != 0 && *d == u16::MAX {
                *d = step;
            }
        }
    }
    let far: Vec<f64> = (0..w2 * h2)
        .filter(|&i| dist[i] == u16::MAX)
        .map(|i| o2.v[i] as f64)
        .collect();
    let far_m: Vec<f64> = (0..w2 * h2)
        .filter(|&i| dist[i] == u16::MAX)
        .map(|i| m2.v[i] as f64)
        .collect();
    let mean = |v: &[f64]| v.iter().sum::<f64>() / v.len().max(1) as f64;
    let far_level = mean(&far);
    // Rings in quad px.
    let rings = [
        (1u16, 2u16),
        (2, 4),
        (4, 8),
        (8, 16),
        (16, 32),
        (32, 64),
        (64, 96),
    ];
    let glow: Vec<serde_json::Value> = rings
        .iter()
        .map(|&(a, b)| {
            let v: Vec<f64> = (0..w2 * h2)
                .filter(|&i| dist[i] >= a && dist[i] < b)
                .map(|i| o2.v[i] as f64 - far_level)
                .collect();
            serde_json::json!({"quad_px": [4 * a, 4 * b], "excess_dn": mean(&v), "n": v.len()})
        })
        .collect();
    let agree = ind.map(|ind| {
        let r = &ind.matched[1];
        let d = Img {
            w,
            h,
            v: o.v.iter().zip(&r.v).map(|(a, b)| a - b).collect(),
        };
        let dk = d.down(k);
        let wk = ind.weight.down(k);
        let e = band_energy(m, k - 1, k);
        let mut es: Vec<f32> = e.v.clone();
        let cut = percentile(&mut es, 0.8);
        let (mut se, mut ne, mut sr, mut nr) = (0.0f64, 0.0f64, 0.0f64, 0.0f64);
        for i in 0..dk.v.len() {
            if wk.v[i] < 0.99 {
                continue;
            }
            let v = (dk.v[i] as f64).powi(2);
            if e.v[i] >= cut {
                se += v;
                ne += 1.0;
            } else {
                sr += v;
                nr += 1.0;
            }
        }
        serde_json::json!({"edge_rms_dn": (se / ne.max(1.0)).sqrt(), "rest_rms_dn": (sr / nr.max(1.0)).sqrt(), "n_edge": ne, "n_rest": nr})
    });
    let corr_stats = out.map(|out| {
        let mut a: Vec<f32> = out.correction[1].v.iter().map(|v| v.abs()).collect();
        let far_corr: Vec<f64> = (0..w2 * h2)
            .filter(|&i| dist[i] == u16::MAX)
            .map(|i| (o2.v[i] - m2.v[i]) as f64)
            .collect();
        let mut fc: Vec<f32> = far_corr.iter().map(|v| *v as f32).collect();
        serde_json::json!({
            "abs_median": percentile(&mut a, 0.5), "abs_p99": percentile(&mut a, 0.99),
            "far_ground_mean": mean(&far_corr), "far_ground_p1": percentile(&mut fc, 0.01), "far_ground_p99": percentile(&mut fc, 0.99),
            "flux": out.flux.iter().map(|f| serde_json::json!({"centre": f.centre, "field_range": [f.field_range.0, f.field_range.1], "offset": f.offset})).collect::<Vec<_>>(),
            "specular_share": out.specular_share, "trusted_share": out.trusted_share, "glint_ratio": [out.glint_ratio.0, out.glint_ratio.1],
            "bands": out.bands.iter().map(|b| serde_json::json!([b.level, b.power_ratio, b.coherence, b.ground_ratio, b.ground_rms])).collect::<Vec<_>>(),
            "bands_raw": out.bands_raw.iter().map(|b| serde_json::json!([b.level, b.power_ratio, b.coherence, b.ground_ratio, b.ground_rms])).collect::<Vec<_>>(),
            "equal": out.equal,
            "frames": out.frames.iter().map(|f| serde_json::json!({"file": f.path.file_name().map(|s| s.to_string_lossy().into_owned()), "position": f.position, "rms": f.rms, "tile_affine": [f.tile_affine.0, f.tile_affine.1, f.tile_affine.2], "tile_residual": [f.tile_residual.0, f.tile_residual.1, f.tile_residual.2], "share": f.weight_share, "scale_ppm": f.green.describe().0, "t": f.green.t})).collect::<Vec<_>>(),
        })
    });
    serde_json::json!({
        "arm": arm, "level": k, "far_ground_dn": far_level, "far_ground_stack_dn": mean(&far_m),
        "glow": glow, "agree_independent": agree, "correction": corr_stats,
    })
    .to_string()
}

// Known-truth tests for the fold of colour-carry site planes (the zipper spec,
// docs/proposals/2026-12-site-lift-fold-spec.md). Paste into the `tests`
// module of crates/strehl-core/src/pyramid.rs.
//
// MEASURED 2026-12-06 on main f0f6f8eca (off) and with the CPU prototype
// (analysis/site-lift-prototype.py).
//
// 1. site_planes_fold_without_a_period_two_pattern: period-2 amplitude of
//    level, hull Unclamped / InputRange:
//      octaves 1: off 0.00523 / 0.00516   on 0.00011 / 0.00059   on-hh the same
//      octaves 4: off 0.00879 / 0.00863   on 0.00029 / 0.00036   on-hh the same
//    The limit 0.001 sits five to nine times under the defect and over every
//    fixed reading. Both input frames read 0.00001. Fails on main, passes
//    with the prototype `on-hh`, fails with the placebo `haar`.
//
// 2. site_planes_keep_fine_detail: a focus hand-over with no glow. The rms
//    error against the sharper frame, as a fraction of the texture's rms, in
//    the hand-over: period 2.9 photosites off 0.0010, on-hh 0.0013-0.0015;
//    period 6 photosites off 0.0054, on-hh 0.0043-0.0045. Detail gain in the
//    hand-over 0.8492 off, 0.8491 on-hh. Passes on main and with the
//    prototype: it guards against a "fix" that smooths.

    /// Largest period-2 amplitude along x of a full-resolution image, over
    /// 16-photosite column blocks (all rows), as a fraction of the block's
    /// level: the demodulated second difference
    /// `(-1)^x (v[x] / 2 - (v[x-1] + v[x+1]) / 4)`, which reads `a` for an
    /// alternation `a (-1)^x` and zero for any straight ramp.
    fn period_two_x(img: &[f32], w: usize, h: usize, x0: usize, x1: usize) -> f32 {
        let mut worst = 0f32;
        for bx in (x0..x1 - 16).step_by(16) {
            let (mut amp, mut level) = (0f64, 0f64);
            for y in 0..h {
                for x in bx..bx + 16 {
                    let v = |x: usize| f64::from(img[y * w + x]);
                    let s = if x % 2 == 0 { 1.0 } else { -1.0 };
                    amp += s * (0.5 * v(x) - 0.25 * (v(x - 1) + v(x + 1)));
                    level += v(x);
                }
            }
            worst = worst.max((amp / level).abs() as f32);
        }
        worst
    }

    /// Known truth for the fold of colour-carry site planes. Two frames of
    /// one grey scene, each plane sampled at its own photosite: a dark frame
    /// with texture everywhere, and a frame without texture carrying a
    /// bright smooth glow that falls away along x. The fold hands over from
    /// the glow frame to the textured one across the glow's ramp. Both
    /// frames are free of any period-2 pattern (checked first: the control),
    /// so the merge must be: a pattern there is made by the fold.
    #[test]
    fn site_planes_fold_without_a_period_two_pattern() {
        let (w, h) = (192usize, 64usize); // quads
        let (fw, fh) = (2 * w, 2 * h); // photosites
        // Site of each of the twelve planes: the four CFA sites, then the
        // carried ones (`align_cmd::CARRIED_SITES`); every colour sees the
        // same grey scene.
        let sites: [(usize, usize); 12] = [
            (0, 0),
            (1, 0),
            (0, 1),
            (1, 1),
            (0, 0),
            (0, 0),
            (1, 0),
            (1, 0),
            (0, 1),
            (0, 1),
            (1, 1),
            (1, 1),
        ];
        let sample = |scene: &dyn Fn(f32, f32) -> f32| -> Vec<Vec<f32>> {
            sites
                .iter()
                .map(|&(dx, dy)| {
                    (0..w * h)
                        .map(|i| scene((2 * (i % w) + dx) as f32, (2 * (i / w) + dy) as f32))
                        .collect()
                })
                .collect()
        };
        // Green at every photosite: planes 4 (0,0), 1 (1,0), 2 (0,1), 11 (1,1).
        let green = |planes: &[Vec<f32>]| -> Vec<f32> {
            let mut img = vec![0f32; fw * fh];
            for (slot, (dx, dy)) in [
                (4usize, (0usize, 0usize)),
                (1, (1, 0)),
                (2, (0, 1)),
                (11, (1, 1)),
            ] {
                for i in 0..w * h {
                    img[(2 * (i / w) + dy) * fw + 2 * (i % w) + dx] = planes[slot][i];
                }
            }
            img
        };
        for octaves in [1u32, 4] {
            let texture = move |px: f32, py: f32| {
                (0..octaves)
                    .map(|o| {
                        let s = 1.1 / (1u32 << o) as f32;
                        6.0 * (px * s + o as f32).sin() * (py * s * 0.8 + 2.0 * o as f32).cos()
                    })
                    .sum::<f32>()
            };
            let dark = move |px: f32, py: f32| 40.0 + texture(px, py);
            let glow = |px: f32, _py: f32| 40.0 + 6000.0 * (-px / 28.0).exp();
            let frames = [sample(&dark), sample(&glow)];
            for f in &frames {
                let p = period_two_x(&green(f), fw, fh, 16, fw - 16);
                assert!(p < 0.0002, "an input frame reads a period-2 pattern of {p}");
            }
            for hull in [Hull::Unclamped, MergeConfig::default().hull] {
                let cfg = MergeConfig {
                    hull,
                    ..Default::default()
                };
                let mut merge = BandMerge::new(w, h, 12, cfg);
                let sizes = merge.sizes().to_vec();
                let mut fws = FrameWorkspace::new(&sizes, 12);
                for f in &frames {
                    let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
                    let luma: Vec<f32> =
                        f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
                    let var = vec![4.0f32; w * h];
                    fws.next_frame();
                    merge.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
                }
                let out = merge.finish(&mut Workspace::new(&sizes));
                let p = period_two_x(&green(&out), fw, fh, 16, fw - 16);
                assert!(
                    p < 0.001,
                    "octaves {octaves}, hull {hull:?}: the merge reads a period-2 pattern of {p}"
                );
            }
        }
    }

    /// Known truth for fine detail across a focus hand-over with no glow:
    /// frame 1 is sharp on the left and soft on the right, frame 2 the
    /// reverse, at one brightness. The first texture's period (2.9
    /// photosites) is above the quad Nyquist, so it lives in the differences
    /// between a colour's four sites. The merge must stay within a fraction
    /// of a percent of the sharper frame at every photosite, in the sharp
    /// halves and across the hand-over.
    #[test]
    fn site_planes_keep_fine_detail() {
        let (w, h) = (192usize, 64usize); // quads
        let (fw, fh) = (2 * w, 2 * h); // photosites
        let sites: [(usize, usize); 12] = [
            (0, 0),
            (1, 0),
            (0, 1),
            (1, 1),
            (0, 0),
            (0, 0),
            (1, 0),
            (1, 0),
            (0, 1),
            (0, 1),
            (1, 1),
            (1, 1),
        ];
        // (angular frequency per photosite, limit on the hand-over's error)
        for (freq, limit) in [(2.2f32, 0.003f64), (1.05, 0.008)] {
            let texture =
                move |px: f32, py: f32| 20.0 * (px * freq).sin() * (py * freq * 0.87).cos();
            let centre = fw as f32 / 2.0;
            let sharp1 = move |px: f32| 0.1 + 0.9 / (1.0 + ((px - centre) / 6.0).exp());
            let sharp2 = move |px: f32| 0.1 + 0.9 / (1.0 + ((centre - px) / 6.0).exp());
            let frame1 = move |px: f32, py: f32| 400.0 + sharp1(px) * texture(px, py);
            let frame2 = move |px: f32, py: f32| 400.0 + sharp2(px) * texture(px, py);
            let sample = |scene: &dyn Fn(f32, f32) -> f32| -> Vec<Vec<f32>> {
                sites
                    .iter()
                    .map(|&(dx, dy)| {
                        (0..w * h)
                            .map(|i| scene((2 * (i % w) + dx) as f32, (2 * (i / w) + dy) as f32))
                            .collect()
                    })
                    .collect()
            };
            let frames = [sample(&frame1), sample(&frame2)];
            for hull in [Hull::Unclamped, MergeConfig::default().hull] {
                let cfg = MergeConfig {
                    hull,
                    ..Default::default()
                };
                let mut merge = BandMerge::new(w, h, 12, cfg);
                let sizes = merge.sizes().to_vec();
                let mut fws = FrameWorkspace::new(&sizes, 12);
                for f in &frames {
                    let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
                    let luma: Vec<f32> =
                        f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
                    let var = vec![4.0f32; w * h];
                    fws.next_frame();
                    merge.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
                }
                let out = merge.finish(&mut Workspace::new(&sizes));
                // Green at every photosite: planes 4 (0,0), 1 (1,0), 2 (0,1), 11 (1,1).
                let green = |x: usize, y: usize| -> f64 {
                    let slot = [[4usize, 1], [2, 11]][y % 2][x % 2];
                    f64::from(out[slot][(y / 2) * w + x / 2])
                };
                for (region, x0, x1, limit) in [
                    ("left", 40usize, 150usize, 0.001f64),
                    ("hand-over", 168, 216, limit),
                    ("right", 234, 344, 0.001),
                ] {
                    let (mut err, mut tex) = (0f64, 0f64);
                    for y in 8..fh - 8 {
                        for x in x0..x1 {
                            let (px, py) = (x as f32, y as f32);
                            let t = f64::from(texture(px, py));
                            let best = 400.0 + f64::from(sharp1(px).max(sharp2(px))) * t;
                            err += (green(x, y) - best).powi(2);
                            tex += t * t;
                        }
                    }
                    let e = (err / tex).sqrt();
                    assert!(
                        e < limit,
                        "frequency {freq}, hull {hull:?}, {region}: the merge is {e} of the                          texture's rms away from the sharper frame"
                    );
                }
            }
        }
    }

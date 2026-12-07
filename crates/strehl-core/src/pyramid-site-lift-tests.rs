//! The site lift (`docs/proposals/2026-12-site-lift-fold-spec.md`, tests
//! T1-T5, T8, T10): the change of basis and its inverse, the in-place
//! pyramid build it feeds, and the fold of twelve site planes against known
//! truths.

use super::*;

/// Deterministic values in `[-scale/2, scale/2)`.
fn noise(seed: u64, n: usize, scale: f32) -> Vec<f32> {
    let mut s = seed | 1;
    (0..n)
        .map(|_| {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            ((s >> 40) as f32 / (1u64 << 24) as f32 - 0.5) * scale
        })
        .collect()
}

fn bits(v: &[f32]) -> Vec<u32> {
    v.iter().map(|x| x.to_bits()).collect()
}

/// T1: `build_in_place` gives the bits `build` gives, odd and even sizes,
/// one level and many.
#[test]
fn build_in_place_is_build() {
    for (w, h, bands) in [(64, 48, 6), (37, 23, 6), (5, 3, 6), (16, 16, 0)] {
        let sizes = level_sizes(w, h, bands);
        let src = noise(w as u64 * 31 + h as u64, w * h, 2000.0);
        let mut ws = Workspace::new(&sizes);
        let mut built = Pyramid::zeros(&sizes);
        built.build(&src, &mut ws);
        let mut ws = Workspace::new(&sizes);
        let mut in_place = Pyramid::zeros(&sizes);
        in_place.level_mut(0).copy_from_slice(&src);
        in_place.build_in_place(&mut ws);
        for k in 0..sizes.len() {
            assert_eq!(
                bits(built.level(k)),
                bits(in_place.level(k)),
                "{w} x {h}, level {k}"
            );
        }
    }
}

/// The largest spacing between neighbouring `f32`s at or below `v`.
fn ulp(v: f32) -> f32 {
    let v = v.abs();
    f32::from_bits(v.to_bits() + 1) - v
}

/// Forward then inverse, the four planes of one colour; the largest error
/// in units of the spacing of `f32`s at the largest input.
fn round_trip_error(src: &[Vec<f32>; 4], w: usize, h: usize, predict: bool) -> f32 {
    let mut out: [Vec<f32>; 4] = std::array::from_fn(|_| vec![0.0; w * h]);
    {
        let [a, b, c, d] = &mut out;
        site_lift_forward_with(
            [&src[0], &src[1], &src[2], &src[3]],
            [a, b, c, d],
            w,
            h,
            predict,
        );
    }
    {
        let [a, b, c, d] = &mut out;
        site_lift_inverse_with([a, b, c, d], w, h, predict);
    }
    let largest = src.iter().flatten().fold(0f32, |m, v| m.max(v.abs()));
    let worst = src
        .iter()
        .flatten()
        .zip(out.iter().flatten())
        .fold(0f32, |m, (a, b)| m.max((a - b).abs()));
    worst / ulp(largest)
}

/// T2: the inverse undoes the forward step to within 3 ulp of the largest
/// input, on random planes and on planes holding one quad's spike at each
/// edge and corner. MEASURED: 3 ulp on random 40 x 30 planes, the change of
/// basis alone too (four-term sums each way); the prediction's subtract and
/// add back can cost a further rounding on smaller planes (17 x 9: 1.5 ulp
/// without it, 2 with). The spec's estimate was 2 ulp.
#[test]
fn site_lift_round_trips() {
    for (w, h) in [(40, 30), (17, 9), (1, 1), (2, 3)] {
        let src: [Vec<f32>; 4] =
            std::array::from_fn(|i| noise(17 + i as u64 * 1013 + w as u64, w * h, 8000.0));
        let e = round_trip_error(&src, w, h, true);
        assert!(e <= 3.0, "{w} x {h}, random: {e} ulp");
        for plane in 0..4 {
            for (x, y) in [
                (0, 0),
                (w - 1, 0),
                (0, h - 1),
                (w - 1, h - 1),
                (w / 2, 0),
                (0, h / 2),
                (w - 1, h / 2),
                (w / 2, h - 1),
            ] {
                let mut src: [Vec<f32>; 4] = std::array::from_fn(|_| vec![3.0; w * h]);
                src[plane][y * w + x] = 6000.0;
                let e = round_trip_error(&src, w, h, true);
                assert!(
                    e <= 3.0,
                    "{w} x {h}, spike in plane {plane} at ({x}, {y}): {e} ulp"
                );
            }
        }
    }
}

/// The forward step takes the prediction out in the same pass as the change
/// of basis, from neighbouring rows' `ll` recomputed from the sources. It must
/// give the bits of the change of basis followed by [`site_predict`] over the
/// finished `ll` (the form the GPU kernels keep), edges included.
#[test]
fn one_pass_forward_is_the_two_pass_forward() {
    for (w, h) in [(40, 30), (17, 9), (1, 1), (2, 3), (5, 1), (1, 4)] {
        let src: [Vec<f32>; 4] =
            std::array::from_fn(|i| noise(91 + i as u64 * 7 + h as u64, w * h, 8000.0));
        let refs = || [&src[0][..], &src[1][..], &src[2][..], &src[3][..]];
        let mut one: [Vec<f32>; 4] = std::array::from_fn(|_| vec![0.0; w * h]);
        let mut two = one.clone();
        {
            let [a, b, c, d] = &mut one;
            site_lift_forward(refs(), [a, b, c, d], w, h);
        }
        {
            let [a, b, c, d] = &mut two;
            site_lift_forward_with(refs(), [&mut *a, b, c, d], w, h, false);
            let [ll, lh, hl, hh] = &mut two;
            site_predict(ll, lh, hl, hh, w, h, false);
        }
        for k in 0..4 {
            assert_eq!(bits(&one[k]), bits(&two[k]), "{w} x {h}, plane {k}");
        }
    }
}

/// T3: a bilinear field `p + q x + r y + s x y` sampled at each colour's four
/// sites has no detail the mean does not predict: after the forward step
/// `LH`, `HL` and `HH` are zero to rounding, away from the edges (where the
/// replicated gradient is one-sided).
#[test]
fn site_lift_predicts_a_bilinear_field() {
    let (w, h) = (32usize, 24usize);
    let (p, q, r, s) = (100.0f64, 0.37f64, -0.21f64, 0.013f64);
    let field = |x: f64, y: f64| (p + q * x + r * y + s * x * y) as f32;
    let site = |dx: usize, dy: usize| -> Vec<f32> {
        (0..w * h)
            .map(|i| field((2 * (i % w) + dx) as f64, (2 * (i / w) + dy) as f64))
            .collect()
    };
    let src = [site(0, 0), site(1, 0), site(0, 1), site(1, 1)];
    let mut out: [Vec<f32>; 4] = std::array::from_fn(|_| vec![0.0; w * h]);
    {
        let [a, b, c, d] = &mut out;
        site_lift_forward([&src[0], &src[1], &src[2], &src[3]], [a, b, c, d], w, h);
    }
    // The control: without the prediction the details are what the field's
    // slope makes them, far from zero.
    let i = 10 * w + 10;
    let (lh0, hh0) = (
        0.25 * ((src[1][i] + src[3][i]) - src[0][i] - src[2][i]),
        0.25 * ((src[0][i] + src[3][i]) - src[1][i] - src[2][i]),
    );
    assert!(lh0.abs() > 0.1 && hh0.abs() > 0.002, "{lh0} {hh0}");
    let mut worst = 0f32;
    for y in 1..h - 1 {
        for x in 1..w - 1 {
            for d in &out[1..] {
                worst = worst.max(d[y * w + x].abs());
            }
        }
    }
    assert!(worst < 1e-4, "a bilinear field leaves detail {worst}");
}

/// Site of each of the twelve planes: the four CFA sites, then the carried
/// ones (`align_cmd::CARRIED_SITES`).
const SITES: [(usize, usize); 12] = [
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

/// One grey scene sampled at each plane's photosites, `w x h` quads.
fn sample(scene: &dyn Fn(f32, f32) -> f32, w: usize, h: usize) -> Vec<Vec<f32>> {
    SITES
        .iter()
        .map(|&(dx, dy)| {
            (0..w * h)
                .map(|i| scene((2 * (i % w) + dx) as f32, (2 * (i / w) + dy) as f32))
                .collect()
        })
        .collect()
}

/// Fold `frames` (twelve planes each) with luma from the two CFA greens.
fn fold(merge: &mut BandMerge, frames: &[Vec<Vec<f32>>]) {
    let sizes = merge.sizes().to_vec();
    let n = sizes[0].pixels();
    let mut fws = FrameWorkspace::new(&sizes, 12);
    for f in frames {
        let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
        let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        let var = vec![4.0f32; n];
        fws.next_frame();
        merge.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
    }
}

/// Green at every photosite: slots 4 (0,0), 1 (1,0), 2 (0,1), 11 (1,1).
fn green(planes: &[Vec<f32>], w: usize, h: usize) -> Vec<f32> {
    let fw = 2 * w;
    let mut img = vec![0f32; fw * 2 * h];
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
}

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

/// T4, known truth for the fold of site planes. Two frames of one grey
/// scene, each plane sampled at its own photosite: a dark frame with
/// texture everywhere, and a frame without texture carrying a bright smooth
/// glow that falls away along x. The fold hands over from the glow frame to
/// the textured one across the glow's ramp. Both frames are free of any
/// period-2 pattern (checked first), so the merge must be: without the lift
/// the fold makes one (the control: the defect is there to be found), with
/// it the merge stays clean.
///
/// MEASURED on the CPU prototype (2026-12-06), hull unclamped / input range:
/// one octave off 0.00523 / 0.00516, on 0.00011 / 0.00059; four octaves off
/// 0.00879 / 0.00863, on 0.00029 / 0.00036.
#[test]
fn site_planes_fold_without_a_period_two_pattern() {
    let (w, h) = (192usize, 64usize); // quads
    let (fw, fh) = (2 * w, 2 * h); // photosites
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
        let frames = [sample(&dark, w, h), sample(&glow, w, h)];
        for f in &frames {
            let p = period_two_x(&green(f, w, h), fw, fh, 16, fw - 16);
            assert!(p < 0.0002, "an input frame reads a period-2 pattern of {p}");
        }
        for hull in [Hull::Unclamped, MergeConfig::default().hull] {
            for lift in [false, true] {
                let cfg = MergeConfig {
                    hull,
                    ..Default::default()
                };
                let mut merge = BandMerge::new(w, h, 12, cfg).with_site_lift(lift);
                fold(&mut merge, &frames);
                let out = merge.finish(&mut Workspace::new(merge.sizes()));
                let p = period_two_x(&green(&out, w, h), fw, fh, 16, fw - 16);
                let what = format!("octaves {octaves}, hull {hull:?}, lift {lift}");
                if lift {
                    assert!(
                        p < 0.001,
                        "{what}: the merge reads a period-2 pattern of {p}"
                    );
                } else {
                    assert!(p > 0.003, "{what}: the control reads only {p}");
                }
            }
        }
    }
}

/// T10, known truth for fine detail across a focus hand-over with no glow:
/// frame 1 is sharp on the left and soft on the right, frame 2 the reverse,
/// at one brightness. The first texture's period (2.9 photosites) is above
/// the quad Nyquist, so it lives in the differences between a colour's four
/// sites. The merge must stay within a fraction of a percent of the sharper
/// frame at every photosite, with and without the lift: the guard against a
/// fix that smooths.
///
/// MEASURED on the CPU prototype: hand-over error, period 2.9 photosites,
/// off 0.0010, on 0.0013-0.0015; period 6, off 0.0054, on 0.0043-0.0045.
#[test]
fn site_planes_keep_fine_detail() {
    let (w, h) = (192usize, 64usize); // quads
    let (fw, fh) = (2 * w, 2 * h); // photosites
    // (angular frequency per photosite, limit on the hand-over's error)
    for (freq, limit) in [(2.2f32, 0.003f64), (1.05, 0.008)] {
        let texture = move |px: f32, py: f32| 20.0 * (px * freq).sin() * (py * freq * 0.87).cos();
        let centre = fw as f32 / 2.0;
        let sharp1 = move |px: f32| 0.1 + 0.9 / (1.0 + ((px - centre) / 6.0).exp());
        let sharp2 = move |px: f32| 0.1 + 0.9 / (1.0 + ((centre - px) / 6.0).exp());
        let frame1 = move |px: f32, py: f32| 400.0 + sharp1(px) * texture(px, py);
        let frame2 = move |px: f32, py: f32| 400.0 + sharp2(px) * texture(px, py);
        let frames = [sample(&frame1, w, h), sample(&frame2, w, h)];
        for hull in [Hull::Unclamped, MergeConfig::default().hull] {
            for lift in [false, true] {
                let cfg = MergeConfig {
                    hull,
                    ..Default::default()
                };
                let mut merge = BandMerge::new(w, h, 12, cfg).with_site_lift(lift);
                fold(&mut merge, &frames);
                let out = merge.finish(&mut Workspace::new(merge.sizes()));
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
                        "frequency {freq}, hull {hull:?}, lift {lift}, {region}: the merge \
                         is {e} of the texture's rms away from the sharper frame"
                    );
                }
            }
        }
    }
}

/// Random twelve-plane frames: a smooth scene each, different per frame,
/// with noise, so the weights hand over between them.
fn random_frames(w: usize, h: usize, count: usize) -> Vec<Vec<Vec<f32>>> {
    (0..count)
        .map(|f| {
            let phase = f as f32 * 1.7;
            let scene = move |px: f32, py: f32| {
                500.0 + 300.0 * (px * 0.05 * (f + 1) as f32 + phase).sin() * (py * 0.07).cos()
            };
            let mut planes = sample(&scene, w, h);
            for (i, p) in planes.iter_mut().enumerate() {
                let n = noise((f * 12 + i) as u64 * 7919 + 3, w * h, 40.0);
                p.iter_mut().zip(n).for_each(|(v, n)| *v += n);
            }
            planes
        })
        .collect()
}

/// T5: the placebo. The change of basis without the prediction must give
/// the lift-off merge back, to rounding, with and without the hull: the fold
/// is linear in the planes for given weights, so any effect of the lift
/// belongs to the prediction. And the prediction does change the merge (the
/// placebo is not vacuous).
#[test]
fn site_lift_without_prediction_is_no_lift() {
    let (w, h) = (90usize, 70usize);
    let frames = random_frames(w, h, 3);
    for hull in [Hull::Unclamped, MergeConfig::default().hull] {
        let cfg = MergeConfig {
            hull,
            ..Default::default()
        };
        let finish = |merge: BandMerge| {
            let mut merge = merge;
            fold(&mut merge, &frames);
            merge.finish(&mut Workspace::new(merge.sizes()))
        };
        let off = finish(BandMerge::new(w, h, 12, cfg).with_site_lift(false));
        let placebo = finish(BandMerge::new(w, h, 12, cfg).with_site_basis_only());
        let on = finish(BandMerge::new(w, h, 12, cfg).with_site_lift(true));
        let worst = |a: &[Vec<f32>], b: &[Vec<f32>]| {
            a.iter()
                .flatten()
                .zip(b.iter().flatten())
                .fold(0f32, |m, (x, y)| m.max((x - y).abs()))
        };
        let placebo_gap = worst(&off, &placebo);
        assert!(
            placebo_gap < 2e-3,
            "hull {hull:?}: placebo differs by {placebo_gap}"
        );
        let lift_gap = worst(&off, &on);
        assert!(
            lift_gap > 0.1,
            "hull {hull:?}: the lift changed only {lift_gap}"
        );
    }
}

/// T5, second half: only a twelve-plane merge on the default route lifts,
/// whatever the switch says; a four-plane merge never does.
#[test]
fn only_twelve_planes_on_the_default_route_lift() {
    let cfg = MergeConfig::default();
    for planes in [1, 3, 4, 8, 13] {
        assert_eq!(BandMerge::site_lift_decision(planes, cfg, true), Lift::Off);
        assert!(!BandMerge::new(16, 16, planes, cfg).site_lift());
    }
    assert_eq!(BandMerge::site_lift_decision(12, cfg, true), Lift::On);
    assert_eq!(BandMerge::site_lift_decision(12, cfg, false), Lift::Off);
    let per_level = MergeConfig {
        hull: Hull::PerLevel,
        ..cfg
    };
    assert_eq!(
        BandMerge::site_lift_decision(12, per_level, true),
        Lift::Off
    );
    // Absorbing across lift states is refused.
    let lifted = BandMerge::new(16, 16, 12, cfg).with_site_lift(true);
    let plain = BandMerge::new(16, 16, 12, cfg).with_site_lift(false);
    let absorbed = std::panic::catch_unwind(move || {
        let mut plain = plain;
        plain.absorb(&lifted);
    });
    assert!(
        absorbed.is_err(),
        "a lifted merge was absorbed into a plain one"
    );
}

/// T8: the accumulator view of green reads green's `LL` (slot 4) from a
/// lifted merge, and the two CFA greens from any other.
#[test]
fn green_view_of_a_lifted_merge_is_its_mean() {
    let cfg = MergeConfig::default();
    let new = |planes| BandMerge::new(24, 16, planes, cfg);
    assert_eq!(new(12).with_site_lift(true).green_view_planes(), 4..5);
    assert_eq!(new(12).with_site_lift(false).green_view_planes(), 1..3);
    assert_eq!(new(4).green_view_planes(), 1..3);
    assert_eq!(new(1).green_view_planes(), 0..1);

    let (w, h) = (40usize, 30usize);
    let frames = random_frames(w, h, 2);
    for lift in [false, true] {
        let mut merge = BandMerge::new(w, h, 12, cfg).with_site_lift(lift);
        fold(&mut merge, &frames);
        let inv_n = 1.0 / merge.frames() as f32;
        let resolve = |slot: usize, k: usize, j: usize| {
            let i = k * 12 + slot;
            if merge.den[k][j] > 0.0 {
                resolve_soft_numerator(merge.num[i][j], merge.den[k][j])
            } else {
                merge.usum[i][j] * inv_n
            }
        };
        let mut checked = 0;
        merge.observe_accumulator(|obs| {
            for j in (0..obs.size.pixels()).step_by(7) {
                let want = if lift {
                    resolve(4, obs.level, j)
                } else {
                    0.5 * (resolve(1, obs.level, j) + resolve(2, obs.level, j))
                };
                assert_eq!(obs.coefficient(j).to_bits(), want.to_bits());
                checked += 1;
            }
        });
        assert!(checked > 100);
    }
}

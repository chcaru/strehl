//! The site lift (`docs/proposals/2026-12-site-lift-fold-spec.md`, tests
//! T1-T5, T8, T10): the change of basis and its inverse, the in-place
//! pyramid build it feeds, and the fold of twelve site planes against known
//! truths; then the same for the four-plane merge's green pair
//! ([`GREEN_PAIR_ENV`]).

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

/// Fold `frames` (twelve or four planes each) with luma from the two CFA
/// greens.
fn fold(merge: &mut BandMerge, frames: &[Vec<Vec<f32>>]) {
    let sizes = merge.sizes().to_vec();
    let n = sizes[0].pixels();
    let mut fws = FrameWorkspace::new(&sizes, frames[0].len());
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

/// T5, second half: only a twelve-plane or four-plane merge on the default
/// route lifts, and only with its switch on; no other shape does, whatever
/// the switch says.
#[test]
fn only_twelve_and_four_planes_on_the_default_route_lift() {
    let cfg = MergeConfig::default();
    for planes in [1, 3, 8, 13] {
        assert_eq!(BandMerge::site_lift_decision(planes, cfg, true), Lift::Off);
        assert!(!BandMerge::new(16, 16, planes, cfg).site_lift());
    }
    let per_level = MergeConfig {
        hull: Hull::PerLevel,
        ..cfg
    };
    for planes in [12, 4] {
        assert_eq!(BandMerge::site_lift_decision(planes, cfg, true), Lift::On);
        assert_eq!(BandMerge::site_lift_decision(planes, cfg, false), Lift::Off);
        assert_eq!(
            BandMerge::site_lift_decision(planes, per_level, true),
            Lift::Off
        );
    }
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
    assert_eq!(new(4).with_site_lift(false).green_view_planes(), 1..3);
    assert_eq!(new(4).with_site_lift(true).green_view_planes(), 1..2);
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

// ---- the green pair: a four-plane merge's two green sites ----

/// Forward then inverse of one green pair; the largest error in units of
/// the spacing of `f32`s at the largest input.
fn pair_round_trip_error(src: &[Vec<f32>; 2], w: usize, h: usize, predict: bool) -> f32 {
    let mut out: [Vec<f32>; 2] = std::array::from_fn(|_| vec![0.0; w * h]);
    {
        let [m, d] = &mut out;
        pair_lift_forward_with([&src[0], &src[1]], [m, d], w, h, predict);
    }
    {
        let [m, d] = &mut out;
        pair_lift_inverse_with([m, d], w, h, predict);
    }
    let largest = src.iter().flatten().fold(0f32, |m, v| m.max(v.abs()));
    let worst = src
        .iter()
        .flatten()
        .zip(out.iter().flatten())
        .fold(0f32, |m, (a, b)| m.max((a - b).abs()));
    worst / ulp(largest)
}

/// The pair's inverse undoes its forward step, random planes and one spike
/// at each edge and corner.
#[test]
fn green_pair_round_trips() {
    let mut most = 0f32;
    for (w, h) in [(40, 30), (17, 9), (1, 1), (2, 3)] {
        let src: [Vec<f32>; 2] =
            std::array::from_fn(|i| noise(23 + i as u64 * 977 + w as u64, w * h, 8000.0));
        let e = pair_round_trip_error(&src, w, h, true);
        most = most.max(e);
        assert!(e <= 2.0, "{w} x {h}, random: {e} ulp");
        for plane in 0..2 {
            for (x, y) in [
                (0, 0),
                (w - 1, 0),
                (0, h - 1),
                (w - 1, h - 1),
                (w / 2, h / 2),
            ] {
                let mut src: [Vec<f32>; 2] = std::array::from_fn(|_| vec![3.0; w * h]);
                src[plane][y * w + x] = 6000.0;
                let e = pair_round_trip_error(&src, w, h, true);
                most = most.max(e);
                assert!(
                    e <= 2.0,
                    "{w} x {h}, spike in {plane} at ({x}, {y}): {e} ulp"
                );
            }
        }
    }
    eprintln!("green pair round trip: at most {most} ulp");
}

/// The pair's one-pass forward step gives the bits of its change of basis
/// followed by the prediction over the finished mean (the GPU kernels' form).
#[test]
fn green_pair_one_pass_forward_is_the_two_pass_forward() {
    for (w, h) in [(40, 30), (17, 9), (1, 1), (2, 3), (5, 1), (1, 4)] {
        let src: [Vec<f32>; 2] =
            std::array::from_fn(|i| noise(57 + i as u64 * 5 + h as u64, w * h, 8000.0));
        let mut one: [Vec<f32>; 2] = std::array::from_fn(|_| vec![0.0; w * h]);
        let mut two = one.clone();
        {
            let [m, d] = &mut one;
            pair_lift_forward_with([&src[0], &src[1]], [m, d], w, h, true);
        }
        {
            let [m, d] = &mut two;
            pair_lift_forward_with([&src[0], &src[1]], [m, d], w, h, false);
            for y in 0..h {
                let row = |r: usize| &m[r * w..][..w];
                let rows = [row(y.saturating_sub(1)), row(y), row((y + 1).min(h - 1))];
                pair_predict_row(rows, &mut d[y * w..][..w], false);
            }
        }
        for k in 0..2 {
            assert_eq!(bits(&one[k]), bits(&two[k]), "{w} x {h}, plane {k}");
        }
    }
}

/// A quadratic field sampled at the two green sites has no difference its
/// mean does not predict: after the forward step the half difference is
/// zero to rounding away from the edges. Without the prediction it is what
/// the slope makes it (the control).
#[test]
fn green_pair_predicts_a_quadratic_field() {
    let (w, h) = (32usize, 24usize);
    let field = |x: f64, y: f64| {
        (100.0 + 0.37 * x - 0.21 * y + 0.013 * x * y + 0.004 * x * x - 0.003 * y * y) as f32
    };
    let site = |dx: usize, dy: usize| -> Vec<f32> {
        (0..w * h)
            .map(|i| field((2 * (i % w) + dx) as f64, (2 * (i / w) + dy) as f64))
            .collect()
    };
    let src = [site(1, 0), site(0, 1)];
    for predict in [false, true] {
        let mut out: [Vec<f32>; 2] = std::array::from_fn(|_| vec![0.0; w * h]);
        {
            let [m, d] = &mut out;
            pair_lift_forward_with([&src[0], &src[1]], [m, d], w, h, predict);
        }
        let mut worst = 0f32;
        for y in 1..h - 1 {
            for x in 1..w - 1 {
                worst = worst.max(out[1][y * w + x].abs());
            }
        }
        if predict {
            assert!(
                worst < 1e-4,
                "a quadratic field leaves a difference {worst}"
            );
        } else {
            assert!(worst > 0.1, "the control's difference is only {worst}");
        }
    }
}

/// Largest green-pair offset of four planes over 8-quad column blocks (all
/// rows), as a fraction of the block's green level: at each green site its
/// value less the mean of its four diagonal green neighbours, `+` at `(1,0)`
/// and `-` at `(0,1)`, halved. Reads `a` where the `(1,0)` site carries `a`
/// more than the field; zero for any quadratic field.
fn pair_offset(planes: &[Vec<f32>], w: usize, h: usize, x0: usize, x1: usize) -> f32 {
    let g1 = |i: usize, j: usize| f64::from(planes[1][j * w + i]);
    let g2 = |i: usize, j: usize| f64::from(planes[2][j * w + i]);
    let mut worst = 0f32;
    for bx in (x0.max(1)..x1.min(w - 1) - 8).step_by(8) {
        let (mut amp, mut level) = (0f64, 0f64);
        for j in 1..h - 1 {
            for i in bx..bx + 8 {
                let e1 =
                    g1(i, j) - 0.25 * (g2(i, j - 1) + g2(i + 1, j - 1) + g2(i, j) + g2(i + 1, j));
                let e2 =
                    g2(i, j) - 0.25 * (g1(i - 1, j) + g1(i, j) + g1(i - 1, j + 1) + g1(i, j + 1));
                amp += 0.5 * (e1 - e2);
                level += 0.5 * (g1(i, j) + g2(i, j));
            }
        }
        worst = worst.max((amp / level).abs() as f32);
    }
    worst
}

/// The four planes `(0,0), (1,0), (0,1), (1,1)` of one grey scene.
fn sample4(scene: &dyn Fn(f32, f32) -> f32, w: usize, h: usize) -> Vec<Vec<f32>> {
    let mut planes = sample(scene, w, h);
    planes.truncate(4);
    planes
}

/// Known truth for the green pair, as T4 for the site planes: a dark
/// textured frame and a smooth glow falling away along x, four planes each,
/// both free of a pair offset (checked first). Without the lift the fold
/// makes one (the control), with it the merge stays clean.
///
/// MEASURED (2026-12-06), hull unclamped / input range: one octave off
/// 0.0104 / 0.0103, on 0.00007 / 0.0011; four octaves off 0.0173 / 0.0170,
/// on 0.00065 / 0.00068. The input-range clamp, applied to each site after
/// the lift is undone, leaves the most (as for the site planes, 0.00059).
#[test]
fn green_pair_folds_without_an_offset() {
    let (w, h) = (192usize, 64usize);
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
        let frames = [sample4(&dark, w, h), sample4(&glow, w, h)];
        for f in &frames {
            let p = pair_offset(f, w, h, 8, w - 8);
            assert!(p < 0.0002, "an input frame reads a pair offset of {p}");
        }
        for hull in [Hull::Unclamped, MergeConfig::default().hull] {
            for lift in [false, true] {
                let cfg = MergeConfig {
                    hull,
                    ..Default::default()
                };
                let mut merge = BandMerge::new(w, h, 4, cfg).with_site_lift(lift);
                fold(&mut merge, &frames);
                let out = merge.finish(&mut Workspace::new(merge.sizes()));
                let p = pair_offset(&out, w, h, 8, w - 8);
                let what = format!("octaves {octaves}, hull {hull:?}, lift {lift}");
                eprintln!("{what}: pair offset {p}");
                if lift {
                    assert!(p < 0.0015, "{what}: the merge reads a pair offset of {p}");
                } else {
                    assert!(p > 0.003, "{what}: the control reads only {p}");
                }
            }
        }
    }
}

/// Known truth for fine detail across a focus hand-over, as T10, on the
/// four planes' green: the merge stays near the sharper frame at every green
/// site, with and without the lift.
#[test]
fn green_pair_keeps_fine_detail() {
    let (w, h) = (192usize, 64usize);
    let (fw, fh) = (2 * w, 2 * h);
    for (freq, limit) in [(2.2f32, 0.003f64), (1.05, 0.008)] {
        let texture = move |px: f32, py: f32| 20.0 * (px * freq).sin() * (py * freq * 0.87).cos();
        let centre = fw as f32 / 2.0;
        let sharp1 = move |px: f32| 0.1 + 0.9 / (1.0 + ((px - centre) / 6.0).exp());
        let sharp2 = move |px: f32| 0.1 + 0.9 / (1.0 + ((centre - px) / 6.0).exp());
        let frame1 = move |px: f32, py: f32| 400.0 + sharp1(px) * texture(px, py);
        let frame2 = move |px: f32, py: f32| 400.0 + sharp2(px) * texture(px, py);
        let frames = [sample4(&frame1, w, h), sample4(&frame2, w, h)];
        for hull in [Hull::Unclamped, MergeConfig::default().hull] {
            for lift in [false, true] {
                let cfg = MergeConfig {
                    hull,
                    ..Default::default()
                };
                let mut merge = BandMerge::new(w, h, 4, cfg).with_site_lift(lift);
                fold(&mut merge, &frames);
                let out = merge.finish(&mut Workspace::new(merge.sizes()));
                for (region, x0, x1, limit) in [
                    ("left", 40usize, 150usize, 0.001f64),
                    ("hand-over", 168, 216, limit),
                    ("right", 234, 344, 0.001),
                ] {
                    let (mut err, mut tex) = (0f64, 0f64);
                    for y in 8..fh - 8 {
                        for x in x0..x1 {
                            let slot = match (x % 2, y % 2) {
                                (1, 0) => 1,
                                (0, 1) => 2,
                                _ => continue,
                            };
                            let (px, py) = (x as f32, y as f32);
                            let t = f64::from(texture(px, py));
                            let best = 400.0 + f64::from(sharp1(px).max(sharp2(px))) * t;
                            err += (f64::from(out[slot][(y / 2) * w + x / 2]) - best).powi(2);
                            tex += t * t;
                        }
                    }
                    let e = (err / tex).sqrt();
                    eprintln!("frequency {freq}, hull {hull:?}, lift {lift}, {region}: {e}");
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

/// The placebo for the green pair: the change of basis without the
/// prediction gives the lift-off merge back to rounding, both hulls; the
/// prediction changes it. Red and blue never change.
#[test]
fn green_pair_without_prediction_is_no_lift() {
    let (w, h) = (90usize, 70usize);
    let frames: Vec<Vec<Vec<f32>>> = random_frames(w, h, 3)
        .into_iter()
        .map(|mut f| {
            f.truncate(4);
            f
        })
        .collect();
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
        let off = finish(BandMerge::new(w, h, 4, cfg).with_site_lift(false));
        let placebo = finish(BandMerge::new(w, h, 4, cfg).with_site_basis_only());
        let on = finish(BandMerge::new(w, h, 4, cfg).with_site_lift(true));
        let worst =
            |a: &[f32], b: &[f32]| a.iter().zip(b).fold(0f32, |m, (x, y)| m.max((x - y).abs()));
        for c in 0..4 {
            let gap = worst(&off[c], &placebo[c]);
            assert!(
                gap < 2e-3,
                "hull {hull:?}, plane {c}: placebo differs by {gap}"
            );
        }
        for c in [0, 3] {
            assert_eq!(
                bits(&off[c]),
                bits(&on[c]),
                "hull {hull:?}: plane {c} changed"
            );
        }
        let lift_gap = worst(&off[1], &on[1]).max(worst(&off[2], &on[2]));
        assert!(
            lift_gap > 0.1,
            "hull {hull:?}: the lift changed only {lift_gap}"
        );
    }
}

/// The accumulator view of a lifted four-plane merge reads the pair's mean
/// (slot 1), which is the mean of the two greens an unlifted merge reads.
#[test]
fn green_view_of_a_lifted_pair_is_its_mean() {
    let cfg = MergeConfig::default();
    let (w, h) = (40usize, 30usize);
    let frames: Vec<Vec<Vec<f32>>> = random_frames(w, h, 2)
        .into_iter()
        .map(|mut f| {
            f.truncate(4);
            f
        })
        .collect();
    for lift in [false, true] {
        let mut merge = BandMerge::new(w, h, 4, cfg).with_site_lift(lift);
        fold(&mut merge, &frames);
        let inv_n = 1.0 / merge.frames() as f32;
        let resolve = |slot: usize, k: usize, j: usize| {
            let i = k * 4 + slot;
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
                    resolve(1, obs.level, j)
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

/// What a difference holds beside its own mean's slope: `LH`, `HL`, `HH` of
/// green, the prediction taken out, as the fold takes it in.
fn green_differences(planes: &[Vec<f32>], w: usize, h: usize) -> [Vec<f32>; 3] {
    let n = w * h;
    let [mut ll, mut lh, mut hl, mut hh] = [0; 4].map(|_| vec![0f32; n]);
    site_lift_forward(
        SITE_LIFT_SLOTS[1].map(|s| planes[s].as_slice()),
        [&mut ll, &mut lh, &mut hl, &mut hh],
        w,
        h,
    );
    [lh, hl, hh]
}

/// Known truth for the net beside a glint. One frame holds a glint many times
/// brighter than its skin, on plain skin; the other holds the same skin with
/// texture and the glint further out of focus. The glint's light is noisy, as
/// a shorter exposure's is, so the frame that has it loses the finest size's
/// vote round it and wins coarser ones.
///
/// A merged difference that is a weighted mean of the frames' lies between
/// them. Split into sizes (today) it does not: beside the glint it leaves
/// their range over many quads together, which is the net (the control: the
/// defect is there to be found). Kept whole it never does.
#[test]
fn a_difference_kept_whole_stays_between_the_frames() {
    let (w, h) = (128usize, 128usize);
    let (cx, cy) = (127.3f32, 126.8f32);
    let glint = move |px: f32, py: f32, soft: f32, top: f32| {
        let r = ((px - cx).powi(2) + (py - cy).powi(2)).sqrt();
        top / (1.0 + ((r - 9.0) / soft).exp())
    };
    let skin = |px: f32, py: f32| 60.0 + 30.0 * (px * 0.9).sin() * (py * 0.7).cos();
    let frames = [
        sample(&|x, y| 60.0 + glint(x, y, 3.0, 200_000.0), w, h),
        sample(&|x, y| skin(x, y) + glint(x, y, 12.0, 20_000.0), w, h),
    ];
    let held = frames.each_ref().map(|f| green_differences(f, w, h));
    let run = |whole: bool| {
        let cfg = MergeConfig {
            hull: Hull::Unclamped,
            ..Default::default()
        };
        let mut merge = BandMerge::new(w, h, 12, cfg)
            .with_site_lift(true)
            .with_site_detail_whole(whole);
        let sizes = merge.sizes().to_vec();
        let mut fws = FrameWorkspace::new(&sizes, 12);
        for f in &frames {
            let refs: Vec<&[f32]> = f.iter().map(Vec::as_slice).collect();
            let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
            // Over the long exposure's white, the shorter one's noise.
            let var: Vec<f32> = luma
                .iter()
                .map(|l| 2.0 + 0.2 * l * if *l > 15_000.0 { 64.0 } else { 1.0 })
                .collect();
            fws.next_frame();
            merge.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
        }
        merge.finish(&mut Workspace::new(&sizes))
    };
    let [sizes, whole] = [run(false), run(true)];
    // Quads out of the frames' range by over 1 DN, 10 to 60 px from the glint's middle.
    let out_of_range = |planes: &[Vec<f32>]| {
        let merged = green_differences(planes, w, h);
        let mut n = 0;
        for (d, m) in merged.iter().enumerate() {
            for (i, v) in m.iter().enumerate() {
                let (x, y) = ((2 * (i % w)) as f32 - cx, (2 * (i / w)) as f32 - cy);
                let r = (x * x + y * y).sqrt();
                let [a, b] = [held[0][d][i], held[1][d][i]];
                n += usize::from(
                    (10.0..60.0).contains(&r) && (*v < a.min(b) - 1.0 || *v > a.max(b) + 1.0),
                );
            }
        }
        n
    };
    let [split, kept] = [out_of_range(&sizes), out_of_range(&whole)];
    println!("quads out of the frames' range: by sizes {split}, whole {kept}");
    assert!(split > 100, "the control finds only {split} quads");
    assert_eq!(kept, 0, "a whole difference left the frames' range");
    // The mean of a colour's four sites does not move.
    for slots in SITE_LIFT_SLOTS {
        for i in 0..w * h {
            let mean = |p: &[Vec<f32>]| slots.iter().map(|&s| p[s][i]).sum::<f32>() / 4.0;
            let (a, b) = (mean(&sizes), mean(&whole));
            assert!((a - b).abs() <= 0.05 + 1e-5 * a.abs(), "{a} {b} at {i}");
        }
    }
}

/// The switch off is today's fold, bit for bit; one frame alone is itself,
/// kept whole or not; and a workspace that has held split differences gives a
/// whole fold the bits a fresh one gives.
#[test]
fn whole_differences_are_off_by_default_and_leave_one_frame_alone() {
    let (w, h) = (90usize, 70usize);
    let frames = random_frames(w, h, 3);
    let cfg = MergeConfig::default();
    let run = |merge: BandMerge, frames: &[Vec<Vec<f32>>]| {
        let mut merge = merge;
        fold(&mut merge, frames);
        let out = merge.finish(&mut Workspace::new(merge.sizes()));
        out.iter().map(|p| bits(p)).collect::<Vec<_>>()
    };
    let new = || BandMerge::new(w, h, 12, cfg).with_site_lift(true);
    let plain = run(new(), &frames);
    assert_eq!(plain, run(new().with_site_detail_whole(false), &frames));
    assert_ne!(plain, run(new().with_site_detail_whole(true), &frames));
    let mut one = new().with_site_detail_whole(true);
    fold(&mut one, &frames[..1]);
    for (a, b) in one
        .finish(&mut Workspace::new(one.sizes()))
        .iter()
        .flatten()
        .zip(frames[0].iter().flatten())
    {
        assert!((a - b).abs() < 2e-3, "{a} {b}");
    }
    let sizes = new().sizes().to_vec();
    let mut used = FrameWorkspace::new(&sizes, 12);
    let mut add = |merge: &mut BandMerge, f: &[Vec<f32>]| {
        let refs: Vec<&[f32]> = f.iter().map(Vec::as_slice).collect();
        let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        used.next_frame();
        merge.add_frame_with_gain(&refs, &luma, &vec![4.0; w * h], None, &mut used);
    };
    add(&mut new(), &frames[2]);
    let mut merge = new().with_site_detail_whole(true);
    frames.iter().for_each(|f| add(&mut merge, f));
    let out = merge.finish(&mut Workspace::new(&sizes));
    assert_eq!(
        out.iter().map(|p| bits(p)).collect::<Vec<_>>(),
        run(new().with_site_detail_whole(true), &frames)
    );
}

/// Only a lifted merge of twelve planes keeps its differences whole, and only
/// the three differences of each colour are.
#[test]
fn nine_of_twelve_slots_are_differences() {
    let details: Vec<usize> = (0..12).filter(|&c| is_site_detail(c)).collect();
    assert_eq!(details, [1, 2, 3, 6, 7, 8, 9, 10, 11]);
    let whole = |planes, lift| {
        std::panic::catch_unwind(|| {
            BandMerge::new(40, 40, planes, MergeConfig::default())
                .with_site_lift(lift)
                .with_site_detail_whole(true)
        })
        .is_ok()
    };
    assert!(whole(12, true));
    assert!(!whole(12, false));
    assert!(!whole(4, true));
}

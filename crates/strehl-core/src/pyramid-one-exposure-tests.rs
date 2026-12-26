//! The fold with one exposure's noise ([`OneExposure`]): off, the same bytes; on,
//! a glint's core keeps the sharp plane's top and flat bright light is averaged.
use super::*;
use one_exposure::Form;

const W: usize = 96;
const H: usize = 80;
/// One photosite's noise model of the made stacks, and the exposures' ratio.
const NOISE: SiteNoise = SiteNoise([[1.78, 0.404]; 3]);
const K: f32 = 80.0;
/// Light over this is clipped in the long exposure and comes from the short one.
const CLIP: f32 = 15_000.0;

fn gauss(seed: &mut u64) -> f32 {
    let mut u = || {
        *seed = seed
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        (*seed >> 40) as f32 / (1u64 << 24) as f32
    };
    (0..12).map(|_| u()).sum::<f32>() - 6.0
}

/// Fold `planes` made planes of `light(plane, x, y)`; where `short(plane, light)`
/// a sample comes from the shorter exposure, with its noise.
fn fold(
    planes: usize,
    rule: Option<OneExposure>,
    light: impl Fn(usize, usize, usize) -> f32,
    short: impl Fn(usize, f32) -> bool,
) -> Vec<f32> {
    fold_rebuilt(planes, rule, light, short, |_| 1.0)
}

/// [`fold`], with `over(plane)` times the model's noise: planes rebuilt from shots
/// that moved.
fn fold_rebuilt(
    planes: usize,
    rule: Option<OneExposure>,
    light: impl Fn(usize, usize, usize) -> f32,
    short: impl Fn(usize, f32) -> bool,
    over: impl Fn(usize) -> f32,
) -> Vec<f32> {
    let order: Vec<usize> = (0..planes).collect();
    fold_ordered(&order, rule, light, short, over)
}

/// [`fold_rebuilt`], with the same planes folded in another order.
fn fold_ordered(
    order: &[usize],
    rule: Option<OneExposure>,
    light: impl Fn(usize, usize, usize) -> f32,
    short: impl Fn(usize, f32) -> bool,
    over: impl Fn(usize) -> f32,
) -> Vec<f32> {
    let cfg = MergeConfig {
        one_exposure: rule,
        ..MergeConfig::default()
    };
    let mut merge = BandMerge::new(W, H, 4, cfg);
    let mut ws = FrameWorkspace::new(merge.sizes(), 4);
    let mut seed = 77;
    let mut made = Vec::new();
    for q in 0..order.len() {
        let mut sites = vec![vec![0f32; W * H]; 4];
        let mut var = vec![0f32; W * H];
        for i in 0..W * H {
            let l = light(q, i % W, i / W);
            let [dark, gain] = NOISE.0[1];
            let k = if short(q, l) { K } else { 1.0 };
            let power = |l: f32| over(q) * k * k * (dark + gain * l.max(0.0) / k);
            for s in &mut sites {
                s[i] = l + power(l).sqrt() * gauss(&mut seed);
            }
            // As the engine: the model at the light that was measured.
            var[i] = 0.5 * power(0.5 * (sites[1][i] + sites[2][i]));
        }
        made.push((sites, var));
    }
    for &q in order {
        let (sites, var) = &made[q];
        let refs: Vec<&[f32]> = sites.iter().map(Vec::as_slice).collect();
        let luma: Vec<f32> = sites[1]
            .iter()
            .zip(&sites[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        ws.next_frame();
        merge.add_frame_with_gain(&refs, &luma, var, None, &mut ws);
    }
    let out = merge.finish(&mut Workspace::new(merge.sizes()));
    out[1]
        .iter()
        .zip(&out[2])
        .map(|(a, b)| 0.5 * (a + b))
        .collect()
}

/// A glint that grows wider and lower with the distance from its own plane.
fn glint(q: usize, x: usize, y: usize) -> f32 {
    let r2 = (x as f32 - 48.0).powi(2) + (y as f32 - 40.0).powi(2);
    let s2 = 2.0 + 1.5 * (q as f32 - 4.0).powi(2);
    200.0 + 160_000.0 / s2 * (-r2 / (2.0 * s2)).exp()
}

fn rule() -> Option<OneExposure> {
    with(Form::On)
}

fn with(form: Form) -> Option<OneExposure> {
    Some(OneExposure::of(&NOISE).with(form))
}

/// The sharp plane is clipped in its core and has the shorter exposure's noise; a
/// blurred plane is not. Without the rule the core comes from a blurred plane:
/// that is the input that must fail.
#[test]
fn a_glint_s_core_comes_from_its_sharp_plane() {
    let at = 40 * W + 48;
    let sharp = glint(4, 48, 40);
    let top = |rule| fold(9, rule, glint, |_, l| l > CLIP)[at];
    let without = top(None);
    assert!(
        without < 0.7 * sharp,
        "without the rule {without} of {sharp}"
    );
    for form in [Form::On, Form::Untied] {
        let top = top(with(form));
        assert!(top > 0.9 * sharp, "with the rule {form:?} {top} of {sharp}");
    }
}

/// Bright light without detail is averaged, as without the rule: the extra noise
/// is not taken for detail.
#[test]
fn flat_bright_light_is_still_averaged() {
    let spread = |rule| {
        // A dark rim: every plane holds some light of the long exposure.
        let light = |_, x, _| if x < 4 { 100.0 } else { 60_000.0 };
        let v = fold(24, rule, light, |_, l| l > CLIP);
        let mut s = 0f64;
        let mut n = 0f64;
        for y in 16..H - 16 {
            for x in 16..W - 16 {
                s += (f64::from(v[y * W + x]) - 60_000.0).powi(2);
                n += 1.0;
            }
        }
        (s / n).sqrt()
    };
    let without = spread(None);
    for form in [Form::On, Form::Untied] {
        let with = spread(with(form));
        assert!(
            with < 1.1 * without,
            "{with} DN with the rule {form:?}, {without} without"
        );
    }
}

/// What the number [`one_exposure::TIMES`] is for: light without detail that every
/// plane holds from the shorter exposure comes out as an even mean of the planes,
/// not as the noisiest of them. At 0 times, and at 2, each of
/// these cases fails.
#[test]
fn light_without_detail_is_a_mean_of_the_planes() {
    const PLANES: usize = 40;
    for (light, form) in [60_000.0f32, 13_000.0, 100.0]
        .into_iter()
        .flat_map(|l| [(l, Form::On), (l, Form::Untied)])
    {
        // The rim keeps the long exposure; a dark place beside a clip is filled too.
        let at = |_, x, _| if x < 30 { 300.0 } else { light };
        let v = fold(PLANES, with(form), at, |_, l| l == light);
        let one = (0.5 * K * K * (1.78 + 0.404 * light / K)).sqrt();
        let (mut s, mut n) = (0f64, 0f64);
        for y in 16..H - 16 {
            for x in 44..W - 14 {
                s += f64::from(v[y * W + x] - light).powi(2);
                n += 1.0;
            }
        }
        let spread = (s / n).sqrt() / f64::from(one);
        let even = (PLANES as f64).sqrt().recip();
        assert!(
            spread < 1.5 * even,
            "at {light} DN {form:?} {spread:.2} of one plane's noise; an even mean has {even:.2}"
        );
    }
}

/// Most of every plane comes from the shorter exposure: a blown ground, or a small
/// window on one large glint. The rule still acts beside it, and the noise that is
/// a plane's own does not depend on how much of it is filled.
#[test]
fn a_blown_ground_does_not_put_the_rule_out() {
    for edge in [96, 60, 50, 44, 40] {
        let light = |q, x, y| {
            if x >= edge {
                60_000.0
            } else {
                glint(q, x + 30, y)
            }
        };
        let sharp = glint(4, 48, 40);
        let top = |rule| fold(9, rule, light, |_, l| l > CLIP)[40 * W + 18] / sharp;
        let (without, with) = (top(None), top(rule()));
        assert!(without < 0.7, "{edge}: without the rule {without}");
        assert!(with > 0.9, "{edge}: with the rule {with}");
    }
    let one = OneExposure::of(&NOISE);
    for over in [0.5, 1.0, 1.27, 2.0] {
        for filled in [0, 48, 52, 90, 99] {
            let light = |i: usize| if i % 100 < filled { 60_000.0 } else { 200.0 };
            let var: Vec<f32> = (0..9_900)
                .map(|i| match i % 100 < filled {
                    true => K * K * one.own(light(i) / K),
                    false => over * one.own(light(i)),
                })
                .collect();
            assert_eq!(
                one.of_plane(light, &var),
                one.times_over(over),
                "{filled} %"
            );
        }
    }
    // Nothing but the shorter exposure: the model's own.
    let var = vec![K * K * one.own(60_000.0 / K); 999];
    assert_eq!(one.of_plane(|_| 60_000.0, &var), one);
}

/// A stack without a shorter exposure folds to the same bytes with `on`. With `untied`
/// it does not: the room moves its weights too. The most that it changes stays under
/// a third of one plane's noise.
#[test]
fn without_a_shorter_exposure_only_the_room_changes_a_little() {
    let of = |rule| fold(9, rule, |q, x, y| 0.05 * glint(q, x, y), |_, _| false);
    let none = of(None);
    assert_eq!(none, of(rule()));
    let most = |a: &[f32], b: &[f32]| {
        let noise = |v: f32| (0.5 * (1.78 + 0.404 * v.max(0.0))).sqrt();
        a.iter()
            .zip(b)
            .map(|(&a, &b)| (a - b).abs() / noise(b))
            .fold(0.0f32, f32::max)
    };
    let room = most(&of(with(Form::Untied)), &none);
    assert!(room > 0.0 && room < 0.33, "{room} of one plane's noise");
}

/// The order of the planes changes no more with `untied` than rounding does.
#[test]
fn untied_the_order_of_the_planes_changes_nothing() {
    const PLANES: usize = 12;
    let of = |order: fn(usize) -> usize| {
        let order: Vec<usize> = (0..PLANES).map(order).collect();
        let rule = with(Form::Untied);
        fold_ordered(&order, rule, glint, |_, l| l > CLIP, |_| 1.0)
    };
    let first = of(|q| q);
    // Backwards, from the middle, and every fifth.
    let orders: [fn(usize) -> usize; 3] =
        [|q| PLANES - 1 - q, |q| (q + 6) % PLANES, |q| 5 * q % PLANES];
    for order in orders {
        for (a, b) in of(order).iter().zip(&first) {
            assert!((a - b).abs() < 0.1, "{a} and {b} DN");
        }
    }
}

/// One place of one size: the evidence and the weight of a plane there, with what its
/// finer sizes show, its detail's energy, its noise and what a shorter exposure adds.
fn place(form: Form, k: usize, finer: f32, energy: f32, noise: f32, more: Option<f32>) -> [f32; 2] {
    let one = OneExposure::of(&NOISE).with(form);
    let (mut ev, mut w) = ([0f32], [0f32]);
    let more = more.map(|more| [more]);
    fused_pooled_level(
        FusedLevel {
            first: k == 0,
            beta: 1.0,
            gate: 2.0,
            p: 8.0,
            r_floor: 0.0,
            ratio: 2.0,
            levels: pooled_levels(2.0, k),
            admission: AdmissionMode::HardFloor,
            reference: SNR_REF * one.room(k),
        },
        &[energy],
        &[noise],
        more.as_ref().map(|more| &more[..]),
        &[0.0],
        &[finer],
        &mut ev,
        &mut w,
        None,
    );
    [ev[0], w[0]]
}

/// Three real planes' evidence at a veil of the dragonfly, ten million and more: with
/// the rule alone their weights are one and the same, and a blurred plane counts as
/// much as the sharp one. That is the input that must fail. With room they differ as
/// their evidence does, to the eighth power.
#[test]
fn strong_planes_do_not_tie_with_room() {
    let weights =
        |form, k| [1.0e7f32, 2.0e7, 2.7e7].map(|e| place(form, k, 0.0, 7.0 * e, 1.0, None)[1]);
    let [a, b, c] = weights(Form::On, 2);
    assert!(a == b && b == c, "{a} {b} {c}");
    let [a, b, c] = weights(Form::Untied, 2);
    assert!((b / a / 256.0 - 1.0).abs() < 0.01, "{a} {b}");
    assert!((c / b / 1.35f32.powi(8) - 1.0).abs() < 0.01, "{b} {c}");
    // The two finest sizes keep the reference that they had.
    assert_eq!(weights(Form::Untied, 1), weights(Form::On, 1));
}

/// A plane rebuilt from shots that moved has more noise everywhere. That is its
/// own and stays with it: without a shorter exposure the same bytes, and beside
/// one the glint's core comes from the sharp plane all the same.
#[test]
fn a_rebuilt_plane_keeps_its_own_noise() {
    let over = |q| if q % 2 == 0 { 1.27 } else { 1.0 };
    let of = |rule| {
        let light = |q, x, y| 0.05 * glint(q, x, y);
        fold_rebuilt(9, rule, light, |_, _| false, over)
    };
    assert_eq!(of(None), of(rule()));
    let top = fold_rebuilt(9, rule(), glint, |_, l| l > CLIP, over)[40 * W + 48];
    assert!(top > 0.9 * glint(4, 48, 40), "{top}");
    // Told and measured, the noise is the same to the bit.
    let one = OneExposure::of(&NOISE);
    let var: Vec<f32> = (0..999).map(|i| 1.27 * one.own(i as f32)).collect();
    assert_eq!(one.of_plane(|i| i as f32, &var), one.times_over(1.27));
    // A blend of two exposures has less noise than the plane's own, a filled core
    // more: neither is the plane's.
    let var: Vec<f32> = (0..999)
        .map(|i| [0.76, 1.0, 1.0, 1.0, 80.0][i % 5] * one.own(i as f32))
        .collect();
    assert_eq!(one.of_plane(|i| i as f32, &var), one);
}

#[test]
fn the_switch_is_off_unless_on_and_refuses_anything_else() {
    use std::env::VarError::NotPresent;
    let of = |v: &str| one_exposure::one_exposure_from(Ok(v.into()));
    assert_eq!(one_exposure::one_exposure_from(Err(NotPresent)), Ok(None));
    assert_eq!((of("off"), of(" on ")), (Ok(None), Ok(Some(Form::On))));
    assert_eq!(of("untied"), Ok(Some(Form::Untied)));
    // Two values of round 4 that went again.
    assert!(of("bounded").is_err() && of("room").is_err());
    assert!(of("yes").is_err());
}

//! Relief (lane relief): the operator's controls, the ground, the hold, the
//! seam into every renderer, and the saved file.
use super::*;
use crate::{
    Backdrop, BackdropKey, DisplayBaseline, DisplayRegionRequest, ExportFormat, ExportSettings,
    ImageOrigin, export_image,
};

/// A deterministic texture: fine sinusoids, rms `amp` stops.
fn texture(w: usize, h: usize, amp: f32) -> Vec<f32> {
    let mut t: Vec<f32> = (0..w * h)
        .map(|i| {
            let (x, y) = ((i % w) as f32, (i / w) as f32);
            (x * 1.9 + y * 0.7).sin() + (x * 0.6 - y * 2.3).sin() + (x * 1.1 + y * 1.3 + 0.4).sin()
        })
        .collect();
    let mean = t.iter().sum::<f32>() / t.len() as f32;
    let rms = (t.iter().map(|v| (v - mean).powi(2)).sum::<f32>() / t.len() as f32).sqrt();
    for v in &mut t {
        *v = (*v - mean) / rms * amp;
    }
    t
}

fn report() -> ReliefReport {
    empty_report(0.0, 1.0)
}

/// The step scene of the research round's `llf_test.py`: a body at -4 stops
/// with a 0.1 stop texture, a 5-stop step to a slab with the same texture.
fn step_scene(n: usize) -> (Plane, Vec<f32>) {
    let tex = texture(n, n, 0.1);
    let data = (0..n * n)
        .map(|i| if i % n >= n / 2 { 1.0 } else { -4.0 } + tex[i])
        .collect();
    (Plane::new(n, n, data), tex)
}

fn median(mut v: Vec<f32>) -> f32 {
    let k = v.len() / 2;
    *v.select_nth_unstable_by(k, f32::total_cmp).1
}

#[test]
fn beta_one_is_the_identity() {
    let (l, _) = step_scene(256);
    let all = vec![true; 256 * 256];
    let o = llf(&l, &all, 1.0, -4.0, &|| false, &mut report())
        .unwrap()
        .0;
    let worst = o
        .data
        .iter()
        .zip(&l.data)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0f32, f32::max);
    assert!(worst < 1e-4, "identity off by {worst} stops");
}

/// The specification's synthetic step control: the texture kept on both
/// sides, the step compressed by the law (5 -> 1 + 0.5 x 4 = 3 stops), and
/// the profile beside the step flat to 0.1 stop (no halo). A control: a
/// global gamma 0.5 halves the texture, which this measure reads.
#[test]
fn a_step_is_compressed_and_its_texture_kept_without_a_halo() {
    let n = 512;
    let (l, tex) = step_scene(n);
    let all = vec![true; n * n];
    let o = llf(&l, &all, 0.5, -4.0, &|| false, &mut report())
        .unwrap()
        .0;
    let gain = |out: &[f32], x0: usize, x1: usize| {
        let (mut ab, mut aa) = (0.0f64, 0.0f64);
        let sel: Vec<usize> = (40..n - 40)
            .flat_map(|y| (x0..x1).map(move |x| y * n + x))
            .collect();
        let m = median(sel.iter().map(|&i| out[i]).collect());
        for &i in &sel {
            ab += f64::from(tex[i]) * f64::from(out[i] - m);
            aa += f64::from(tex[i]) * f64::from(tex[i]);
        }
        ab / aa
    };
    let dark = gain(&o.data, 40, n / 2 - 60);
    let bright = gain(&o.data, n / 2 + 60, n - 40);
    assert!(dark > 0.97 && bright > 0.97, "texture {dark} {bright}");
    let side = |x0: usize, x1: usize| {
        median(
            (40..n - 40)
                .flat_map(|y| (x0..x1).map(move |x| y * n + x))
                .map(|i| o.data[i])
                .collect(),
        )
    };
    let step = side(n / 2 + 60, n) - side(0, n / 2 - 60);
    assert!((step - 3.0).abs() < 0.05, "step {step}");
    // The profile beside the step, the texture taken out, flat to 0.1 stop
    // 2 to 60 px either side (the research round's window and measure: the
    // reference reads 0.008 and 0.070 stops on this scene).
    let profile: Vec<f32> = (0..n)
        .map(|x| median((0..n).map(|y| o.data[y * n + x] - tex[y * n + x]).collect()))
        .collect();
    for window in [
        &profile[n / 2 - 60..n / 2 - 2],
        &profile[n / 2 + 2..n / 2 + 60],
    ] {
        let lo = window.iter().copied().fold(f32::INFINITY, f32::min);
        let hi = window.iter().copied().fold(f32::NEG_INFINITY, f32::max);
        assert!(hi - lo <= 0.1, "profile spans {lo} to {hi}");
    }
    // Control: a global gamma 0.5 reads half the texture here.
    let gamma: Vec<f32> = l.data.iter().map(|v| -4.0 + 0.5 * (v + 4.0)).collect();
    let g = gain(&gamma, 40, n / 2 - 60);
    assert!((g - 0.5).abs() < 0.01, "control read {g}");
}

/// A photograph on a black ground: a textured body disc with a brighter
/// band and a few glints; the ground at 0 with faint noise beside the disc.
fn beetle(size: u32) -> LinearImage {
    beetle_on(size, 0.0)
}

/// [`beetle`] on an unkeyed ground of light about `ground` (a texture of
/// +-80 %), some of it over what is shown and some under.
fn beetle_on(size: u32, ground: f32) -> LinearImage {
    let n = size as usize;
    let tex = texture(n, n, 0.3);
    let mut pixels = Vec::with_capacity(n * n * 3);
    for y in 0..n {
        for x in 0..n {
            let (dx, dy) = (x as f32 - n as f32 * 0.5, y as f32 - n as f32 * 0.5);
            let r = (dx * dx + dy * dy).sqrt() / (n as f32 * 0.35);
            let v = if r < 1.0 {
                let body = if dx > 0.0 { 0.02 } else { 0.004 };
                let glint = if (x % 37 == 5) && (y % 41 == 7) {
                    40.0
                } else {
                    1.0
                };
                body * glint * tex[y * n + x].exp2()
            } else if r < 1.05 {
                // Faint light at the silhouette, under what is shown.
                1e-6 * (1.05 - r)
            } else {
                ground * (1.0 + 0.8 * tex[y * n + x] / 0.3).max(0.0)
            };
            pixels.extend([v * 1.1, v, v * 0.7]);
        }
    }
    LinearImage {
        width: size,
        height: size,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(DisplayBaseline {
            black: 0.0002,
            white: 0.5,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: Some(0.85),
        }),
        baked_recipe: None,
    }
}

fn shown(image: &LinearImage, recipe: &DevelopmentRecipe) -> Vec<u16> {
    image.render_sdr16(recipe).unwrap()
}

/// Pixels whose shown light today is at or under the matte's light and
/// whose 16-bit codes differ between two renditions.
fn moved_ground(today: &[u16], other: &[u16], lights: &[f32]) -> usize {
    lights
        .iter()
        .enumerate()
        .filter(|(i, l)| **l <= MATTE_LIGHT && today[i * 3..i * 3 + 3] != other[i * 3..i * 3 + 3])
        .count()
}

/// The ground keeps every bit: a pixel today's picture shows at or under the
/// matte's light is untouched at every strength, in the SDR view, the HDR
/// rendering and with the measured ground key, also where the field's own
/// matte (the placement's light) holds it, as under a darker look on an
/// unkeyed ground; and the subject does change. The measure is shown to fail
/// on a planted lift of one ground pixel by one code.
#[test]
fn the_ground_is_never_lifted() {
    let keyed = DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 1e-5,
            softness: 0.5,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.0,
        }),
        ..Default::default()
    };
    let mut darker = DevelopmentRecipe::default();
    darker.global.exposure = -1.5;
    let cases = [
        (beetle(256), DevelopmentRecipe::default()),
        (beetle(256), keyed),
        (beetle_on(256, 0.0006), DevelopmentRecipe::default()),
        (beetle_on(256, 0.0006), darker),
    ];
    let mut planted = false;
    let mut field_only = 0usize;
    for (image, base) in cases {
        let today = shown(&image, &base);
        let staged_today = image.with_neighbourhood(&base);
        let src_today = staged_today.as_ref().unwrap_or(&image);
        let prepared = base.without_neighbourhood();
        let knee = image.srgb_knee();
        let placement = DevelopmentRecipe::default();
        let lights: Vec<f32> = (0..(image.width * image.height) as usize)
            .map(|i| {
                let (raw, uv) = src_today.raw_uv(i);
                shown_light(&image, raw, uv, &prepared.prepare(), &knee)
            })
            .collect();
        // Ground today that the field's matte holds: the look, not the
        // field, must keep it.
        field_only += lights
            .iter()
            .enumerate()
            .filter(|(i, l)| {
                let (raw, uv) = src_today.raw_uv(*i);
                **l <= MATTE_LIGHT
                    && norm(raw) > 0.0
                    && shown_light(&image, raw, uv, &placement.prepare(), &knee) > MATTE_LIGHT
            })
            .count();
        if !planted {
            // The control: one ground pixel lifted by one code is found.
            let i = lights.iter().position(|l| *l <= MATTE_LIGHT).unwrap();
            let mut lifted = today.clone();
            lifted[i * 3] += 1;
            assert_eq!(moved_ground(&today, &lifted, &lights), 1);
            planted = true;
        }
        for strength in [RELIEF_REFERENCE, RELIEF_MAX] {
            let recipe = DevelopmentRecipe {
                relief: strength,
                ..base.clone()
            };
            let relief = shown(&image, &recipe);
            let staged = image
                .staged_for_finish(&recipe, &AtomicBool::new(false))
                .unwrap()
                .unwrap();
            assert_eq!(moved_ground(&today, &relief, &lights), 0);
            let mut changed = 0;
            for (i, light) in lights.iter().enumerate() {
                if *light <= MATTE_LIGHT {
                    // HDR: the same samples.
                    let (raw, _) = src_today.raw_uv(i);
                    let (r2, _) = staged.raw_uv(i);
                    assert_eq!(raw.map(f32::to_bits), r2.map(f32::to_bits), "pixel {i}");
                } else if today[i * 3..i * 3 + 3] != relief[i * 3..i * 3 + 3] {
                    changed += 1;
                }
            }
            assert!(
                changed > 1000,
                "Relief changed only {changed} subject pixels"
            );
            let zeros = |v: &[u16]| v.chunks(3).filter(|p| p.iter().all(|c| *c == 0)).count();
            assert_eq!(zeros(&today), zeros(&relief));
        }
    }
    assert!(
        field_only > 100,
        "the cases must hold ground the field's matte counts as subject ({field_only})"
    );
}

/// Fields tests keep remembered while they hold a [`Pin`]. This binary's
/// tests share Relief's process-wide cache and run in parallel: a test that
/// asserts a field was kept, not rebuilt, would otherwise see it forgotten
/// whenever the tests beside it made [`REMEMBERED`] others between its two
/// calls (hunt log Q58: 27 of 200 parallel runs failed so).
static PINNED: Mutex<Vec<(u64, Arc<Slot>)>> = Mutex::new(Vec::new());

/// Keeps the slot of one field key remembered until dropped.
struct Pin(u64);

fn pin(image: &LinearImage, recipe: &DevelopmentRecipe) -> Pin {
    let key = field_key(image, recipe).1;
    let kept = slot(key);
    PINNED
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .push((key, kept));
    Pin(key)
}

impl Drop for Pin {
    fn drop(&mut self) {
        PINNED
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .retain(|(k, _)| *k != self.0);
    }
}

/// Called by [`slot`] (tests only) before it looks for `key`: a pinned slot
/// the cache has forgotten is put back, so every caller for `key` meets the
/// same slot and the same field.
pub(super) fn keep_pinned(fields: &mut Fields, key: u64) {
    if fields.iter().any(|(k, _)| *k == key) {
        return;
    }
    if let Some((_, kept)) = PINNED
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .find(|(k, _)| *k == key)
    {
        fields.push((key, kept.clone()));
    }
}

/// The field reads no part of the look: an edit of exposure, contrast or a
/// colour keeps the same field (no rebuild); the strength or the
/// neighbourhood stage makes another. The hold follows the look. The first
/// field is pinned: the parallel tests beside this one must not make the
/// cache forget it between the calls (the cache's bound is not under test).
#[test]
fn a_look_edit_keeps_the_field() {
    let image = beetle(128);
    let cancel = AtomicBool::new(false);
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    let _kept = pin(&image, &recipe);
    let first = relief(&image, &recipe, None, &cancel).unwrap().unwrap();
    let mut edited = recipe.clone();
    edited.global.exposure = 0.7;
    edited.global.contrast = 30.0;
    edited.global.saturation = 20.0;
    let second = relief(&image, &edited, None, &cancel).unwrap().unwrap();
    assert!(
        Arc::ptr_eq(&first.field, &second.field),
        "a look edit rebuilt the field"
    );
    assert_ne!(first.exposure, second.exposure, "the hold follows the look");
    let stronger = DevelopmentRecipe {
        relief: RELIEF_MAX,
        ..edited.clone()
    };
    let third = relief(&image, &stronger, None, &cancel).unwrap().unwrap();
    assert!(!Arc::ptr_eq(&first.field, &third.field));
    let keyed = DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 1e-5,
            softness: 0.5,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.0,
        }),
        ..edited
    };
    let fourth = relief(&image, &keyed, None, &cancel).unwrap().unwrap();
    assert!(!Arc::ptr_eq(&first.field, &fourth.field));
}

/// Key areas (lane qf-keyarea) with Relief and Adaptive on: not one pixel
/// outside an area changes, in the staged samples and in the finished
/// picture, whichever recipe builds the field first; the picture inside
/// does; and switching a region between Key, Keep and Black builds no field.
#[test]
fn a_key_area_moves_nothing_outside_it_with_relief_and_adaptive_on() {
    use crate::{KeyChoice, RegionAdjustment, RegionShape, analyze_adaptive};
    let shape = RegionShape::Polygon {
        points: vec![[0.2, 0.3], [0.42, 0.22], [0.47, 0.6], [0.3, 0.74]],
    };
    let cancel = AtomicBool::new(false);
    for (n, key) in [BackdropKey::Ground, BackdropKey::Dark]
        .into_iter()
        .enumerate()
    {
        // Another size for each key: fields of their own.
        let image = beetle(256 + 16 * n as u32);
        let base = analyze_adaptive(&image, &DevelopmentRecipe::default())
            .unwrap()
            .suggested;
        assert!(!base.spatial.is_empty(), "the Adaptive field is on");
        let plain = DevelopmentRecipe {
            relief: RELIEF_REFERENCE,
            backdrop: Some(Backdrop {
                // Over most of the body's dark half.
                threshold: if key == BackdropKey::Ground {
                    0.0045
                } else {
                    0.007
                },
                softness: 0.5,
                key,
                enabled: true,
                pedestal: 0.0,
            }),
            regions: vec![RegionAdjustment {
                id: "skin".into(),
                name: "skin".into(),
                note: String::new(),
                shape: shape.clone(),
                feather: 0.4,
                enabled: true,
                adjustments: Default::default(),
                source_range: None,
            }],
            ..base
        };
        let with = |choice| {
            let mut recipe = plain.clone();
            recipe.set_key_choice("skin", Some(choice));
            recipe
        };
        let (keep, black) = (with(KeyChoice::Keep), with(KeyChoice::Black));
        let _kept = pin(&image, &plain);
        // The area's recipe builds the field, its samples at hand: they are
        // not the field's.
        let samples = image.with_neighbourhood(&keep).unwrap();
        let first = field(&image, &keep, Some(&samples), &cancel)
            .unwrap()
            .unwrap();
        let mut alone = build(&image, &plain, None, &|| false).unwrap();
        assert!(first.gain == alone.gain, "the field read the area");
        // Failing input: the same samples taken as the plain recipe's move it.
        alone = build(&image, &plain, Some(&samples), &|| false).unwrap();
        assert!(first.gain != alone.gain);
        for recipe in [&plain, &black, &keep] {
            let again = field(&image, recipe, None, &cancel).unwrap().unwrap();
            assert!(Arc::ptr_eq(&first, &again), "a choice built a field");
        }
        let stage = |r: &DevelopmentRecipe| image.staged_for_finish(r, &cancel).unwrap().unwrap();
        let (today, today_shown) = (stage(&plain), shown(&image, &plain));
        for (recipe, lit) in [(&keep, true), (&black, false)] {
            let (now, now_shown) = (stage(recipe), shown(&image, recipe));
            let mut changed = 0usize;
            for i in 0..(image.width * image.height) as usize {
                let (a, uv) = today.raw_uv(i);
                let (b, _) = now.raw_uv(i);
                if !shape.contains(uv) {
                    assert_eq!(a.map(f32::to_bits), b.map(f32::to_bits), "{key:?} {uv:?}");
                    assert_eq!(today_shown[i * 3..][..3], now_shown[i * 3..][..3]);
                } else if today_shown[i * 3..][..3] != now_shown[i * 3..][..3] {
                    changed += 1;
                    // What the key left whole takes the unkeyed picture's
                    // gain, which may be the smaller one.
                    if !lit || luma(a) <= 0.0 {
                        assert_eq!(lit, luma(b) > luma(a), "{key:?} {uv:?}");
                    }
                }
            }
            assert!(changed > 1000, "{key:?} {lit}: {changed}");
        }
    }
}

/// Relief with its numbers of the subject alone (`relief_bare`), at one strength.
fn bare(image: u32) -> (LinearImage, DevelopmentRecipe) {
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        relief_bare: true,
        backdrop: Some(Backdrop {
            threshold: 1e-5,
            softness: 0.5,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.0,
        }),
        ..Default::default()
    };
    (beetle(image), recipe)
}

fn a_heal(center: [f32; 2], radius: f32) -> crate::Heal {
    crate::Heal {
        center,
        radius: [radius; 2],
        source_offset: [0.1, 0.02],
        enabled: true,
    }
}

/// The pass line of step P2's part f: with Relief on, one covered crumb moves only
/// the pixels round it, and so does a region. In the whole picture, in a tile and in
/// what an export develops. The control is Relief as it was before.
#[test]
fn a_cover_and_a_region_move_only_what_lies_under_them() {
    use crate::{RegionAdjustment, RegionShape};
    let (image, recipe) = bare(320);
    let (centre, radius) = ([0.62, 0.45], 0.05);
    let mut covered = recipe.clone();
    covered.heals.push(a_heal(centre, radius));
    let mut lit = recipe.clone();
    lit.regions.push(RegionAdjustment {
        id: "eye".into(),
        name: "eye".into(),
        note: String::new(),
        shape: RegionShape::Ellipse {
            center: centre,
            radius: [radius; 2],
        },
        feather: 0.4,
        enabled: true,
        adjustments: crate::Adjustments {
            exposure: 1.5,
            ..Default::default()
        },
        source_range: None,
    });
    let cancel = AtomicBool::new(false);
    let numbers = |r: &DevelopmentRecipe| {
        let report = relief(&image, r, None, &cancel).unwrap().unwrap().report;
        (report.pivot_log2.to_bits(), report.exposure.to_bits())
    };
    let away = |i: usize, more: f32| {
        let (_, uv) = image.raw_uv(i);
        (uv[0] - centre[0]).hypot(uv[1] - centre[1]) > radius + more / image.width as f32
    };
    let moved = |a: &[u16], b: &[u16], far: bool| {
        // The black key reads a covered sample a few pixels round it.
        (0..a.len() / 3)
            .filter(|&i| away(i, 4.0) == far && a[i * 3..][..3] != b[i * 3..][..3])
            .count()
    };
    let old = |r: &DevelopmentRecipe| DevelopmentRecipe {
        relief_bare: false,
        ..r.clone()
    };
    let tile = |r: &DevelopmentRecipe| -> Vec<u16> {
        let staged = image.staged_for_finish(r, &cancel).unwrap().unwrap();
        let plain = r.without_neighbourhood();
        staged.render_sdr16(&plain).unwrap()
    };
    for other in [&covered, &lit] {
        assert_eq!(numbers(&recipe), numbers(other));
        assert_ne!(numbers(&old(&recipe)), numbers(&old(other)), "the control");
        for render in [
            &(|r: &_| shown(&image, r)) as &dyn Fn(&_) -> Vec<u16>,
            &tile,
        ] {
            let (plain, with) = (render(&recipe), render(other));
            assert_eq!(moved(&plain, &with, true), 0);
            assert!(moved(&plain, &with, false) > 300);
            let before = moved(&render(&old(&recipe)), &render(&old(other)), true);
            assert!(before > 1000, "the control moved only {before} pixels");
        }
    }
    // Both ways are Relief, and one setting apart.
    let (plain, was) = (shown(&image, &recipe), shown(&image, &old(&recipe)));
    assert!(
        plain == was,
        "without a cover and a region they are the same picture"
    );
}

/// What is not the subject's own light is not in what Relief measures: a dust dot, a key
/// area, and the finer controls of a region that are there without it. The control is
/// Relief as it was before; a control of the whole picture is in it both ways.
#[test]
fn dust_key_areas_and_a_regions_finer_controls_are_not_measured() {
    let (_, recipe) = bare(64);
    let mut other = recipe.clone();
    other.ground_spots.push(crate::GroundSpot {
        frame: [64, 64],
        origin: [0, 0],
        lit: vec![[12, 12, 14]],
        edge: Vec::new(),
        enabled: true,
    });
    other.key_areas.push(crate::KeyArea {
        region: "eye".into(),
        choice: crate::KeyChoice::Keep,
        outline: None,
        extra: Default::default(),
    });
    let treatment = |region: Option<&str>| crate::SpatialTreatment {
        version: 1,
        target_region: region.map(Into::into),
        parameters: Default::default(),
        amount: 0.7,
        bounds: [[0.0, 0.0], [1.0, 1.0]],
        width: 2,
        height: 2,
        levels: 3,
        log_min: -8.0,
        log_max: 2.0,
        tone_ev: vec![
            -0.1, 0.05, 0.2, 0.2, 0.1, -0.1, 0.3, 0.0, -0.1, 0.2, 0.2, 0.1,
        ],
        color_gain: vec![1.0, 1.1, 1.02, 1.15],
        delivery_ceiling: 2.0,
        centering_ev: 0.0,
    };
    other.spatial.push(treatment(Some("eye")));
    assert_eq!(*measured(&other), recipe);
    let whole = |mut r: DevelopmentRecipe| {
        r.spatial.insert(0, treatment(None));
        r
    };
    assert_eq!(*measured(&whole(other.clone())), whole(recipe));
    other.relief_bare = false;
    assert_eq!(*measured(&other), other, "the control");
}

/// Under a heal the gain comes from where its light comes from. A bright crumb on
/// smooth skin: what the gain of the crumb itself would leave is seen as its shape.
#[test]
fn under_a_cover_the_gain_is_covered_too() {
    let (mut image, mut recipe) = bare(256);
    let (centre, radius) = ([0.4f32, 0.5f32], 0.06f32);
    for i in 0..256 * 256 {
        let (_, uv) = image.raw_uv(i);
        let v = match (uv[0] - centre[0]).hypot(uv[1] - centre[1]) {
            d if d < radius * 0.6 => 0.3,
            _ => 0.01 + 0.002 * uv[1],
        };
        image.pixels[i * 3..][..3].fill(v);
    }
    recipe.heals.push(a_heal(centre, radius));
    let cancel = AtomicBool::new(false);
    let relief = relief(&image, &recipe, None, &cancel).unwrap().unwrap();
    let mut buffer = Vec::new();
    let row = 128u32;
    let gains = relief.row(0, row, 256, &mut buffer).to_vec();
    let at = |x: f32| (x * 256.0) as usize;
    let (inside, beside) = (gains[at(0.4)], gains[at(0.4 + 1.5 * radius)]);
    assert!((inside / beside - 1.0).abs() < 0.05, "{inside} {beside}");
    let own = relief.field.at(at(0.4) as i64, i64::from(row));
    assert!(
        (own / beside - 1.0).abs() > 0.3,
        "the control: {own} {beside}"
    );
    // A part of the row gives the same as the whole of it.
    let part = relief.row(90, row, 40, &mut Vec::new()).to_vec();
    assert_eq!(part, gains[90..130]);
}

/// A layer after the curve lies over what the field is of: laying one builds no
/// field. One before the curve is in it.
#[test]
fn a_layer_after_the_curve_is_no_part_of_the_field() {
    let image = beetle(64);
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    let with = |curve: &str| {
        let mut recipe = recipe.clone();
        recipe.layers = vec![
            serde_json::from_value(serde_json::json!({
                "id": "1", "sha256": "0".repeat(64), "curve": curve, "strength": 1.0,
                "marks": ["drawn"]
            }))
            .unwrap(),
        ];
        field_key(&image, &recipe)
    };
    assert_eq!(with("after"), field_key(&image, &recipe));
    assert_ne!(with("before"), field_key(&image, &recipe));
}

/// The dark key over the lit body of [`beetle`], a `Keep` area across its
/// middle and a `Black` one over the area's end.
fn kept_beetle() -> DevelopmentRecipe {
    use crate::{KeyChoice, RegionAdjustment, RegionShape};
    let region = |id: &str, min, max| RegionAdjustment {
        id: id.into(),
        name: id.into(),
        note: String::new(),
        shape: RegionShape::Rectangle { min, max },
        feather: 0.4,
        enabled: true,
        adjustments: Default::default(),
        source_range: None,
    };
    let mut recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        backdrop: Some(Backdrop {
            threshold: 0.02,
            softness: 0.5,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        }),
        regions: vec![
            region("skin", [0.25, 0.3], [0.7, 0.7]),
            region("ground", [0.6, 0.25], [0.8, 0.5]),
        ],
        ..Default::default()
    };
    recipe.set_key_choice("skin", Some(KeyChoice::Keep));
    recipe.set_key_choice("ground", Some(KeyChoice::Black));
    recipe
}

/// Inside a `Keep` area Relief is that of the picture without the key; on
/// its edge the gain lies between the two pictures'; and neither a choice,
/// nor a moved or a redrawn area, builds a field.
#[test]
fn inside_a_keep_area_relief_is_the_unkeyed_pictures() {
    use crate::{KeyChoice, RegionShape};
    let image = beetle(232);
    let cancel = AtomicBool::new(false);
    let keep = kept_beetle();
    let off = key_off(&keep);
    let mut keyed = keep.clone();
    keyed.key_areas.clear();
    let _pins = (pin(&image, &keep), pin(&image, &off));
    let held = |r: &DevelopmentRecipe| {
        let relief = relief(&image, r, None, &cancel).unwrap().unwrap();
        (relief.field.clone(), relief.kept.map(|k| k.field))
    };
    let first = held(&keep);
    let inside = first.1.clone().expect("a field with the key off");
    assert!(!Arc::ptr_eq(&first.0, &inside));
    // Every way to change the areas.
    let mut black = keep.clone();
    black.set_key_choice("skin", Some(KeyChoice::Black));
    for recipe in [&keyed, &black] {
        let (field, second) = held(recipe);
        assert!(Arc::ptr_eq(&field, &first.0) && second.is_none());
    }
    let mut moved = keep.clone();
    moved.regions[0].shape = RegionShape::Ellipse {
        center: [0.4, 0.5],
        radius: [0.2, 0.15],
    };
    let mut redrawn = moved.clone();
    redrawn.remove_region("skin").unwrap();
    redrawn.set_key_choice("ground", Some(KeyChoice::Keep));
    for recipe in [&moved, &redrawn, &keep] {
        let (field, second) = held(recipe);
        assert!(Arc::ptr_eq(&field, &first.0));
        assert!(Arc::ptr_eq(&second.unwrap(), &inside));
    }
    // The gains by the area's share.
    let gains = |r: &DevelopmentRecipe| {
        let relief = relief(&image, r, None, &cancel).unwrap().unwrap();
        let mut buffer = Vec::new();
        (0..232)
            .flat_map(|y| relief.row(0, y, 232, &mut buffer).to_vec())
            .map(|g| (g * relief.exposure).log2())
            .collect::<Vec<f32>>()
    };
    let (now, today, unkeyed) = (gains(&keep), gains(&keyed), gains(&off));
    let mut only = keep.clone();
    only.set_key_choice("ground", None);
    let shares = crate::key_area_shares(&only, [232, 232]).unwrap();
    let (mut whole, mut edge, mut apart) = (0, 0, 0.0f32);
    for (i, share) in shares.iter().enumerate() {
        let (g, a, b) = (now[i], today[i], unkeyed[i]);
        if *share >= 1.0 {
            assert_eq!(g.to_bits(), a.to_bits(), "outside: {i}");
        } else if *share <= 0.0 {
            assert!((g - b).abs() < 1e-4, "inside: {g} against {b}");
            whole += 1;
            apart = apart.max((a - b).abs());
        } else {
            let want = a * share + b * (1.0 - share);
            assert!((g - want).abs() < 1e-3, "edge: {g} against {want}");
            edge += 1;
        }
    }
    assert!(whole > 5000 && edge > 300, "{whole} {edge}");
    // The measure would see the keyed field in the area.
    assert!(apart > 0.2, "the two fields differ by {apart} stops");
    // And the picture there is the unkeyed one's.
    let stage = |r: &DevelopmentRecipe| image.staged_for_finish(r, &cancel).unwrap().unwrap();
    let (now, unkeyed) = (stage(&only), stage(&off));
    for (i, share) in shares.iter().enumerate().filter(|(_, s)| **s <= 0.0) {
        for c in 0..3 {
            let (a, b) = (now.pixels[i * 3 + c], unkeyed.pixels[i * 3 + c]);
            assert!((a - b).abs() <= 1e-4 * b.abs().max(1e-6), "{share} {a} {b}");
        }
    }
}

/// The zoomed-out view: a `Keep` area shows the picture without the key
/// where its share is whole, and the picture without the area outside it,
/// at every stride and from a corner that is not the photograph's.
#[test]
fn a_zoomed_out_view_takes_the_second_field_in_a_keep_area() {
    let image = beetle(240);
    let cancel = AtomicBool::new(false);
    let mut keep = kept_beetle();
    keep.set_key_choice("ground", None);
    let mut keyed = keep.clone();
    keyed.key_areas.clear();
    let off = key_off(&keep);
    let shares = crate::key_area_shares(&keep, [240, 240]).unwrap();
    for stride in [1u32, 2, 4, 8] {
        let view = |r: &DevelopmentRecipe| {
            let request = DisplayRegionRequest {
                min: [16, 24],
                max: [240, 240],
                stride,
            };
            image.render_display_region(r, request, &cancel).unwrap()
        };
        let (now, today, unkeyed) = (view(&keep), view(&keyed), view(&off));
        let columns = 224 / stride;
        let (mut whole, mut outside, mut apart) = (0, 0, 0);
        for (i, p) in now.rgb.as_chunks::<3>().0.iter().enumerate() {
            let (x, y) = (i as u32 % columns, i as u32 / columns);
            let mut under = (0..stride * stride).map(|k| {
                let (sx, sy) = (x * stride + k % stride, y * stride + k / stride);
                shares[((24 + sy) * 240 + 16 + sx) as usize]
            });
            let (a, b) = (&today.rgb[i * 3..i * 3 + 3], &unkeyed.rgb[i * 3..i * 3 + 3]);
            if under.clone().all(|s| s >= 1.0) {
                assert_eq!(p, a, "outside, stride {stride}, {x} {y}");
                outside += 1;
            } else if under.all(|s| s <= 0.0) {
                for c in 0..3 {
                    assert!(p[c].abs_diff(b[c]) <= 1, "stride {stride}, {x} {y}");
                }
                whole += 1;
                apart += usize::from(a != b);
            }
        }
        assert!(
            whole > 100 && outside > 100 && apart > 50,
            "{whole} {outside} {apart}"
        );
    }
}

/// The zoomed-out view against an average made here from the source rows:
/// every row under a pixel brings its own gain (a glint in one of them has a
/// gain far from its neighbours').
#[test]
fn a_zoomed_out_view_averages_the_gains_of_every_source_row() {
    let image = beetle(240);
    let cancel = AtomicBool::new(false);
    let recipe = kept_beetle();
    let relief = relief(&image, &recipe, None, &cancel).unwrap().unwrap();
    let staged = image.with_neighbourhood(&recipe).unwrap();
    let pixel_recipe = recipe.without_neighbourhood();
    let prepared = pixel_recipe.prepare();
    let knee = image.srgb_knee();
    let mut buffer = Vec::new();
    let gains: Vec<f32> = (0..240)
        .flat_map(|y| relief.row(0, y, 240, &mut buffer).to_vec())
        .collect();
    for stride in [2u32, 4, 8] {
        let request = DisplayRegionRequest {
            min: [0, 0],
            max: [240, 240],
            stride,
        };
        let view = image
            .render_display_region(&recipe, request, &cancel)
            .unwrap();
        let columns = 240 / stride;
        for (i, p) in view.rgb.as_chunks::<3>().0.iter().enumerate() {
            let (x, y) = (i as u32 % columns * stride, i as u32 / columns * stride);
            let (mut raw, mut n, mut ng, mut g) = ([0.0f32; 3], 0.0f32, 0.0f32, 0.0f32);
            for k in 0..stride * stride {
                let at = ((y + k / stride) * 240 + x + k % stride) as usize;
                let (light, _) = staged.raw_uv(at);
                for c in 0..3 {
                    raw[c] += light[c] / (stride * stride) as f32;
                }
                n += norm(light).max(0.0);
                ng += norm(light).max(0.0) * gains[at];
                g += gains[at] / (stride * stride) as f32;
            }
            let g = if n > 0.0 { ng / n } else { g };
            let half = stride as f32 * 0.5;
            let uv = [(x as f32 + half) / 240.0, (y as f32 + half) / 240.0];
            let g = relief.gain(g, shown_light(&image, raw, uv, &prepared, &knee));
            let want = image.display_sample(raw.map(|v| v * g), uv, &prepared, &knee);
            for c in 0..3 {
                let off = (want[c] * 255.0 - f32::from(p[c])).abs();
                assert!(off <= 1.6, "stride {stride}, {x} {y}: off by {off}");
            }
        }
    }
}

/// The field with the key off is built for a `Keep` area in effect with
/// Relief on, and for nothing else (rule 51: off costs nothing).
#[test]
fn without_a_kept_area_or_relief_no_second_field_is_built() {
    let image = beetle(136);
    let second = |recipe: &DevelopmentRecipe| {
        let mut on = key_off(recipe);
        on.relief = RELIEF_REFERENCE;
        let key = field_key(&image, &on).1;
        FIELDS
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .iter()
            .any(|(k, _)| *k == key)
    };
    let keep = kept_beetle();
    let mut plain = keep.clone();
    plain.key_areas.clear();
    let mut black = keep.clone();
    black.set_key_choice("skin", None);
    let mut hidden = keep.clone();
    hidden.regions[0].enabled = false;
    let mut light = keep.clone();
    light.backdrop.as_mut().unwrap().key = BackdropKey::Light;
    let mut relief_off = keep.clone();
    relief_off.relief = 0.0;
    let mut key_hidden = keep.clone();
    key_hidden.backdrop.as_mut().unwrap().enabled = false;
    for recipe in [&plain, &black, &hidden, &light, &relief_off, &key_hidden] {
        relief_want(&image, recipe);
        shown(&image, recipe);
        assert!(!second(recipe), "{recipe:?}");
    }
    // The control: it is found once an area keeps something.
    let _pin = pin(&image, &keep);
    relief_want(&image, &keep);
    let go = AtomicBool::new(false);
    let built = || relief(&image, &keep, None, &go).unwrap().unwrap();
    assert!(keep.keeps_from_key() && built().kept.is_some());
    // Tests beside this one build fields too, and the cache is small: one that they
    // pushed out is built again.
    let found = || built().kept.is_some() && second(&keep);
    assert!((0..20).any(|_| found()));
    // The editor wants both fields: neither stops the other.
    let (id, first) = field_key(&image, &keep);
    assert!(!superseded(id, first) && !superseded(id, field_key(&image, &key_off(&keep)).1));
    assert!(superseded(id, 1));
    // With the area gone, a build of the second one may stop.
    relief_want(&image, &plain);
    let key = field_key(&image, &key_off(&keep)).1;
    assert!(!superseded(id, first) && superseded(id, key));
}

/// A build the editor no longer wants stops once its caller has stopped
/// waiting; one it still wants finishes for the caller that stopped waiting
/// (a pan at 100 %), and an export's build is never stopped.
#[test]
fn a_superseded_build_stops_and_a_wanted_one_finishes() {
    let image = beetle(96);
    let recipe = DevelopmentRecipe {
        relief: 0.5,
        ..Default::default()
    };
    // Wanted and its caller gone: it finishes.
    relief_want(&image, &recipe);
    let gone = AtomicBool::new(true);
    assert!(field(&image, &recipe, None, &gone).unwrap().is_some());
    // Superseded and its caller gone: it stops.
    let other = DevelopmentRecipe {
        relief: 0.75,
        ..recipe.clone()
    };
    relief_want(&image, &recipe);
    let error = field(&image, &other, None, &gone).err().unwrap();
    assert!(format!("{error}").contains("superseded"), "{error}");
    // Superseded, but its caller (an export) still waits: it finishes.
    assert!(
        field(&image, &other, None, &AtomicBool::new(false))
            .unwrap()
            .is_some()
    );
}

/// The hold: the subject's mean shown light is today's to the tolerance;
/// unmatched, Relief would have changed it (the control).
#[test]
fn the_subject_keeps_its_mean_light() {
    let image = beetle(256);
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    let (report, gain) = relief_gain(&image, &recipe).unwrap().unwrap();
    let ratio = report.held_light_relief / report.held_light_today;
    assert!((ratio.ln()).abs() < HOLD_TOLERANCE, "{report:?}");
    assert!(
        (report.exposure - 1.0).abs() > 0.02,
        "the control: an unmatched Relief keeps the light by itself ({report:?})"
    );
    assert!(gain.iter().all(|g| g.is_finite() && *g > 0.0));
    assert_eq!(report.beta, 0.6);
}

/// Off is no work: no field, and every renderer's bytes are those of a
/// recipe that never knew Relief.
#[test]
fn off_enters_nothing() {
    let image = beetle(128);
    let recipe = DevelopmentRecipe::default();
    assert!(
        field(&image, &recipe, None, &AtomicBool::new(false))
            .unwrap()
            .is_none()
    );
    let staged = image
        .staged_for_finish(&recipe, &AtomicBool::new(false))
        .unwrap();
    assert!(staged.is_none());
}

/// The Develop view at native stride, the thumbnail raster and the export
/// give the same pixels with Relief on, with and without the ground key.
#[test]
fn the_view_and_the_export_agree() {
    let dir = std::env::temp_dir().join(format!("strehl-relief-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let mut darker = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    darker.global.exposure = -1.5;
    for (n, (image, recipe)) in [
        (
            beetle(192),
            DevelopmentRecipe {
                relief: RELIEF_REFERENCE,
                ..Default::default()
            },
        ),
        (
            beetle(192),
            DevelopmentRecipe {
                relief: RELIEF_REFERENCE,
                backdrop: Some(Backdrop {
                    threshold: 1e-5,
                    softness: 0.5,
                    key: BackdropKey::Ground,
                    enabled: true,
                    pedestal: 0.0,
                }),
                ..Default::default()
            },
        ),
        // The ease on an unkeyed ground under a darker look.
        (beetle_on(192, 0.0006), darker),
        // Key areas: two fields.
        (beetle(192), kept_beetle()),
    ]
    .into_iter()
    .enumerate()
    {
        let path = dir.join(format!("view-{n}.png"));
        let _ = std::fs::remove_file(&path);
        export_image(
            &path,
            &image,
            &recipe,
            &ExportSettings {
                format: ExportFormat::Png,
                hdr: false,
                color_space: crate::OutputColorSpace::Srgb,
                ..Default::default()
            },
            &AtomicBool::new(false),
        )
        .unwrap();
        let exported = ::image::open(&path).unwrap().to_rgb16();
        let region = image
            .render_display_region(
                &recipe,
                DisplayRegionRequest {
                    min: [0, 0],
                    max: [192, 192],
                    stride: 1,
                },
                &AtomicBool::new(false),
            )
            .unwrap();
        let (_, _, thumb) = image
            .render_region_sdr8(&recipe, [0.0, 0.0], [1.0, 1.0], 192)
            .unwrap();
        let mut worst = 0i32;
        for (i, p) in exported.pixels().enumerate() {
            for c in 0..3 {
                let e = ((u32::from(p[c]) + 128) / 257) as i32;
                worst = worst.max((e - i32::from(region.rgb[i * 3 + c])).abs());
                worst = worst.max((e - i32::from(thumb[i * 3 + c])).abs());
            }
        }
        assert!(worst <= 1, "view against export: {worst} codes");
        let _ = std::fs::remove_file(&path);
    }
    let _ = std::fs::remove_dir(&dir);
}

/// The file: written and read back, unknown fields ignored, a later format
/// refused, the recipe file never holding Relief, and the names beside the
/// edits, a version and a recovery record.
#[test]
fn the_relief_file_round_trips_and_the_recipe_never_holds_it() {
    let file = ReliefFile::new(1.0);
    let bytes = serde_json::to_vec(&file).unwrap();
    let back: ReliefFile = serde_json::from_slice(&bytes).unwrap();
    assert_eq!(back, file);
    back.validate().unwrap();
    let later: ReliefFile =
        serde_json::from_str(r#"{"format":1,"relief":0.5,"later_field":[1,2]}"#).unwrap();
    later.validate().unwrap();
    // A later build's field is kept and written back as it was.
    let written = serde_json::to_string(&later).unwrap();
    assert_eq!(written, r#"{"format":1,"relief":0.5,"later_field":[1,2]}"#);
    // A file without one is written as before.
    assert_eq!(
        serde_json::to_string(&ReliefFile::new(1.0)).unwrap(),
        r#"{"format":1,"relief":1.0}"#
    );
    // A file from before Relief's numbers were the subject's own gives the old way;
    // with Relief off nothing says how it was measured.
    let mut read = DevelopmentRecipe {
        relief_bare: true,
        ..Default::default()
    };
    file.give(&mut read);
    assert_eq!((read.relief, read.relief_bare), (1.0, false));
    assert_eq!(ReliefFile::of(&read), file);
    read.relief_bare = true;
    let text = serde_json::to_string(&ReliefFile::of(&read)).unwrap();
    assert_eq!(text, r#"{"format":1,"relief":1.0,"bare":true}"#);
    let mut again = DevelopmentRecipe::default();
    serde_json::from_str::<ReliefFile>(&text)
        .unwrap()
        .give(&mut again);
    assert_eq!(again, read);
    read.relief = 0.0;
    assert!(!ReliefFile::of(&read).bare);
    let newer: ReliefFile = serde_json::from_str(r#"{"format":2,"relief":0.5}"#).unwrap();
    assert!(newer.validate().is_err());
    assert!(ReliefFile::new(RELIEF_MAX + 0.1).validate().is_err());
    let recipe = DevelopmentRecipe {
        relief: 0.8,
        ..Default::default()
    };
    let json = serde_json::to_string(&recipe).unwrap();
    assert!(!json.contains("relief"), "{json}");
    assert_eq!(
        json,
        serde_json::to_string(&DevelopmentRecipe::default()).unwrap()
    );
    let read: DevelopmentRecipe = serde_json::from_str(&json).unwrap();
    assert_eq!(read.relief, 0.0);
    assert!(serde_json::from_str::<DevelopmentRecipe>(r#"{"relief":0.5}"#).is_err());
    let p = std::path::Path::new("C:/x/result.strehl-edits.json");
    assert_eq!(
        relief_path(p),
        std::path::Path::new("C:/x/result.strehl-relief.json")
    );
    assert_eq!(
        relief_path(std::path::Path::new("C:/v/abc.json")),
        std::path::Path::new("C:/v/abc.relief")
    );
}

/// A TIFF that embeds the recipe says Relief beside it when it is on, so
/// the recipe there is not taken for the whole; off, the text is as before.
#[test]
fn an_embedded_recipe_is_followed_by_relief_when_it_is_on() {
    let image = beetle(64);
    let dir = std::env::temp_dir().join(format!("strehl-relief-tiff-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let describe = |relief: f32, relief_bare: bool, name: &str| {
        let path = dir.join(name);
        let _ = std::fs::remove_file(&path);
        let recipe = DevelopmentRecipe {
            relief,
            relief_bare,
            ..Default::default()
        };
        export_image(
            &path,
            &image,
            &recipe,
            &ExportSettings {
                format: ExportFormat::Tiff,
                hdr: false,
                color_space: crate::OutputColorSpace::Srgb,
                embed_recipe: true,
                ..Default::default()
            },
            &AtomicBool::new(false),
        )
        .unwrap();
        let mut decoder = tiff::decoder::Decoder::new(std::io::BufReader::new(
            std::fs::File::open(&path).unwrap(),
        ))
        .unwrap();
        let text = decoder
            .get_tag_ascii_string(tiff::tags::Tag::ImageDescription)
            .unwrap();
        let _ = std::fs::remove_file(&path);
        text
    };
    let off = describe(0.0, false, "off.tiff");
    let on = describe(1.0, false, "on.tiff");
    let bare = describe(1.0, true, "bare.tiff");
    assert!(!off.contains("Relief"), "{off}");
    assert_eq!(on, format!("{off}\nStrehl Relief: 1.00"));
    let said = ", measured on the subject without its covers and regions";
    assert_eq!(bare, format!("{on}{said}"));
    let _ = std::fs::remove_dir(&dir);
}

/// The field's cache knows a photograph by its content, not its buffer: a
/// master changed below its top rows in the same buffer (as a re-stack or a
/// repair could leave it, at the same address) is not served the old field.
/// The control: the old key (address, size, baseline, 64 samples of the top
/// rows) cannot tell the two apart.
#[test]
fn a_master_changed_below_its_top_rows_is_not_served_the_old_field() {
    // Large enough that the old key's 64 samples (the first 1.5 million
    // values) all lie above the change, as on a 9 504 px master.
    let mut image = beetle(832);
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    let cancel = AtomicBool::new(false);
    let old_key = crate::gamut::image_key(&image);
    let before = field(&image, &recipe, None, &cancel).unwrap().unwrap();
    let address = image.pixels.as_ptr();
    // Brighten a band of the body's lower part, in place.
    let w = image.width as usize;
    assert!(64 * 7919 * 3 < 620 * w * 3);
    for y in 620..700 {
        for x in 0..w {
            for c in 0..3 {
                image.pixels[(y * w + x) * 3 + c] *= 3.0;
            }
        }
    }
    assert_eq!(image.pixels.as_ptr(), address);
    assert_eq!(
        crate::gamut::image_key(&image),
        old_key,
        "the control: the old key does not see the change"
    );
    let after = field(&image, &recipe, None, &cancel).unwrap().unwrap();
    assert!(!Arc::ptr_eq(&before, &after), "served the old field");
    assert_ne!(before.gain, after.gain);
}

/// Two masters loaded from files, equal in their top rows and different
/// below, have different identities and fields, also when the second is
/// loaded after the first is gone.
#[test]
fn two_loaded_masters_equal_in_their_top_rows_do_not_share_a_field() {
    let dir = std::env::temp_dir().join(format!("strehl-relief-id-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let a = beetle(160);
    let mut b = a.clone();
    let w = b.width as usize;
    for v in &mut b.pixels[120 * w * 3..140 * w * 3] {
        *v *= 2.0;
    }
    let (pa, pb) = (dir.join("a.tiff"), dir.join("b.tiff"));
    crate::save_linear_tiff(&pa, &a).unwrap();
    crate::save_linear_tiff(&pb, &b).unwrap();
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    let cancel = AtomicBool::new(false);
    let la = crate::load_tiff(&pa).unwrap();
    let (ia, fa) = (
        identity(&la),
        field(&la, &recipe, None, &cancel).unwrap().unwrap(),
    );
    drop(la);
    let lb = crate::load_tiff(&pb).unwrap();
    let (ib, fb) = (
        identity(&lb),
        field(&lb, &recipe, None, &cancel).unwrap().unwrap(),
    );
    assert_ne!(ia, ib);
    assert!(!Arc::ptr_eq(&fa, &fb));
    assert_ne!(fa.gain, fb.gain);
    // A loaded master is known by its load, not by a hash of its content, and
    // a preview inherits its photograph's identity.
    assert_ne!(ib, relief_content_hash(&lb));
    let p1 = lb.preview(64);
    let p2 = lb.preview(64);
    assert_eq!(identity(&p1), identity(&p2));
    drop(lb);
    let _ = std::fs::remove_file(&pa);
    let _ = std::fs::remove_file(&pb);
    let _ = std::fs::remove_dir(&dir);
}

/// A buffer replaced at a loaded master's address without the loader (a
/// render made in memory, the path a repair render might take) is not taken
/// for the loaded master: the registration's samples no longer match, and the
/// image is known by its content.
#[test]
fn a_buffer_replaced_in_memory_at_a_loaded_masters_address_gets_its_own_field() {
    let dir = std::env::temp_dir().join(format!("strehl-relief-mem-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join("a.tiff");
    // Large enough that the old key's 64 samples lie above the change.
    crate::save_linear_tiff(&path, &beetle(832)).unwrap();
    let recipe = DevelopmentRecipe {
        relief: RELIEF_REFERENCE,
        ..Default::default()
    };
    let cancel = AtomicBool::new(false);
    let mut loaded = crate::load_tiff(&path).unwrap();
    let registered = identity(&loaded);
    assert_ne!(
        registered,
        relief_content_hash(&loaded),
        "known by its load"
    );
    let before = field(&loaded, &recipe, None, &cancel).unwrap().unwrap();
    // Another render of the same size, written into the same buffer: the
    // same above row 620, brighter in a band of the body below it.
    let mut other = loaded.pixels.clone();
    let w = loaded.width as usize;
    for v in &mut other[620 * w * 3..700 * w * 3] {
        *v *= 3.0;
    }
    let old_key = crate::gamut::image_key(&loaded);
    let address = loaded.pixels.as_ptr();
    loaded.pixels.copy_from_slice(&other);
    assert_eq!(loaded.pixels.as_ptr(), address);
    assert_eq!(
        crate::gamut::image_key(&loaded),
        old_key,
        "the control: the old key does not see the change"
    );
    assert_ne!(identity(&loaded), registered);
    assert_eq!(identity(&loaded), relief_content_hash(&loaded));
    let after = field(&loaded, &recipe, None, &cancel).unwrap().unwrap();
    assert!(
        !Arc::ptr_eq(&before, &after),
        "served the loaded master's field"
    );
    let _ = std::fs::remove_file(&path);
    let _ = std::fs::remove_dir(&dir);
}

/// Hunt log Q65: a slot a caller holds, still empty (between [`slot`] and its
/// mark as building), is never forgotten, so a second caller for the same key
/// meets the same slot and waits instead of building the field again. Slots
/// nobody holds are forgotten as before. Keys of this test only.
#[test]
fn a_held_empty_slot_is_never_forgotten() {
    const BASE: u64 = 0x5165_e3b1_0000_0000;
    let held = slot(BASE);
    assert!(matches!(
        *held.state.lock().unwrap_or_else(|e| e.into_inner()),
        SlotState::Empty
    ));
    // More new keys than the cache remembers, none held.
    for i in 1..=(3 * REMEMBERED as u64) {
        drop(slot(BASE + i));
    }
    let again = slot(BASE);
    assert!(
        Arc::ptr_eq(&held, &again),
        "the held empty slot was forgotten: a second caller would build the same field"
    );
    // The control: an empty slot nobody holds is forgotten.
    let fields = FIELDS.lock().unwrap_or_else(|e| e.into_inner());
    assert!(
        !fields.iter().any(|(k, _)| *k == BASE + 1),
        "an unheld empty slot must still be forgotten"
    );
}

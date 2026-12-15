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
    ReliefReport {
        strength: 0.0,
        beta: 1.0,
        pivot_log2: 0.0,
        exposure: 1.0,
        subject_pixels: 0,
        levels: 0,
        samples: 0,
        held_light_today: 0.0,
        held_light_relief: 0.0,
        hold_iterations: 0,
    }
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
    let o = llf(&l, &all, 1.0, -4.0, &AtomicBool::new(false), &mut report()).unwrap();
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
    let o = llf(&l, &all, 0.5, -4.0, &AtomicBool::new(false), &mut report()).unwrap();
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
                0.0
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

/// The ground keeps every bit: a pixel today's picture shows at or under the
/// matte's light is untouched at every strength, in the SDR view, the HDR
/// rendering and with the measured ground key; and the subject does change.
#[test]
fn the_ground_is_never_lifted() {
    let image = beetle(256);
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
    for base in [DevelopmentRecipe::default(), keyed] {
        let today = shown(&image, &base);
        let staged_today = image.with_neighbourhood(&base);
        let src_today = staged_today.as_ref().unwrap_or(&image);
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
            let prepared = base.without_neighbourhood();
            let knee = image.srgb_knee();
            let mut changed = 0;
            for i in 0..(image.width * image.height) as usize {
                let (raw, uv) = src_today.raw_uv(i);
                let light = shown_light(src_today, raw, uv, &prepared.prepare(), &knee);
                let a = &today[i * 3..i * 3 + 3];
                let b = &relief[i * 3..i * 3 + 3];
                if light <= MATTE_LIGHT {
                    assert_eq!(a, b, "pixel {i} at light {light} moved");
                    // HDR: the same samples.
                    let (r2, _) = staged.raw_uv(i);
                    assert_eq!(raw.map(f32::to_bits), r2.map(f32::to_bits));
                } else if a != b {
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
    let image = beetle(192);
    let dir = std::env::temp_dir().join(format!("strehl-relief-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    for (n, backdrop) in [
        None,
        Some(Backdrop {
            threshold: 1e-5,
            softness: 0.5,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.0,
        }),
    ]
    .into_iter()
    .enumerate()
    {
        let recipe = DevelopmentRecipe {
            relief: RELIEF_REFERENCE,
            backdrop,
            ..Default::default()
        };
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
    let describe = |relief: f32, name: &str| {
        let path = dir.join(name);
        let _ = std::fs::remove_file(&path);
        let recipe = DevelopmentRecipe {
            relief,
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
    let off = describe(0.0, "off.tiff");
    let on = describe(1.0, "on.tiff");
    assert!(!off.contains("Relief"), "{off}");
    assert_eq!(on, format!("{off}\nStrehl Relief: 1.00"));
    let _ = std::fs::remove_dir(&dir);
}

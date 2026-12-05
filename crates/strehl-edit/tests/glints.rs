//! Glints (specular-subject plan GT2): the engine's GR1 split at develop
//! time. The part of each channel above the root of four times the local
//! body level is scaled by the dial; the body itself never moves.
use std::sync::atomic::AtomicBool;
use strehl_edit::*;

fn scene(width: u32, height: u32, f: impl Fn(u32, u32) -> [f32; 3]) -> LinearImage {
    let mut pixels = Vec::with_capacity((width * height * 3) as usize);
    for y in 0..height {
        for x in 0..width {
            pixels.extend(f(x, y));
        }
    }
    LinearImage {
        width,
        height,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn noise(i: u32) -> f32 {
    let mut z = u64::from(i).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    z ^= z >> 29;
    z = z.wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z ^= z >> 32;
    (z >> 40) as f32 / (1u64 << 24) as f32
}

fn with_glints(g: f32) -> DevelopmentRecipe {
    DevelopmentRecipe {
        glints: Some(g),
        ..Default::default()
    }
}

fn staged(image: &LinearImage, recipe: &DevelopmentRecipe) -> Vec<f32> {
    Neighbourhood::new(image, recipe).region([0, 0, image.width, image.height])
}

/// A green body at 0.05 with texture, carrying a few small glints at 2.0
/// (40 times the body: the root is about 6.3 times the body's).
/// 2000 px long edge, so a block is 7 px.
fn beetle() -> LinearImage {
    let (w, h) = (2000u32, 300u32);
    scene(w, h, |x, y| {
        let body = 0.05 * (1.0 + 0.2 * noise(y * w + x));
        let base = [0.4 * body, body, 0.2 * body];
        let glint = (x % 97 < 2) && (y % 53 < 2);
        if glint { [2.0, 2.0, 1.8] } else { base }
    })
}

#[test]
fn the_body_never_moves_and_glints_scale_with_the_dial() {
    let image = beetle();
    let w = image.width as usize;
    let original = staged(&image, &DevelopmentRecipe::default());
    assert_eq!(original, image.pixels, "glints at 1 is the capture");
    for g in [0.0f32, 0.5, 1.5] {
        let out = staged(&image, &with_glints(g));
        let (mut body_same, mut glint_seen) = (0usize, 0usize);
        for y in 0..image.height as usize {
            for x in 0..w {
                let i = (y * w + x) * 3;
                let glint = (x % 97 < 2) && (y % 53 < 2);
                if glint {
                    glint_seen += 1;
                    let (before, after) = (image.pixels[i + 1], out[i + 1]);
                    // The body cap for green is about sqrt(4 * 0.06) = 0.49.
                    let cap = (4.0f32 * 0.06).sqrt();
                    let r = before.sqrt();
                    let want = (cap + g * (r - cap)).powi(2);
                    assert!(
                        (after - want).abs() < 0.08 * want.max(0.25),
                        "g {g}: glint {before} -> {after}, about {want} wanted"
                    );
                    if g < 1.0 {
                        assert!(after < before);
                    } else {
                        assert!(after > before);
                    }
                } else {
                    assert_eq!(&out[i..i + 3], &image.pixels[i..i + 3], "body at {x},{y}");
                    body_same += 1;
                }
            }
        }
        assert!(glint_seen > 100 && body_same > 500_000);
    }
}

#[test]
fn glints_at_zero_leave_the_glint_at_the_body_cap_not_below() {
    let image = beetle();
    let out = staged(&image, &with_glints(0.0));
    let w = image.width as usize;
    let i = (53 * w + 97) * 3;
    // The root of the result is the cap: four times the local body level,
    // whose 3 x 3 block maximum sits between the body's 0.05 and 0.06.
    let level = out[i + 1] / 4.0;
    assert!((0.05..=0.061).contains(&level), "green {}", out[i + 1]);
}

#[test]
fn a_region_equals_the_same_pixels_of_the_whole_pass() {
    let image = beetle();
    let recipe = with_glints(0.4);
    let stage = Neighbourhood::new(&image, &recipe);
    let whole = stage.region([0, 0, image.width, image.height]);
    let w = image.width as usize;
    for rect in [
        [0u32, 0, 31, 17],
        [95, 50, 260, 140],
        [1700, 200, 2000, 300],
        [3, 290, 4, 300],
    ] {
        let part = stage.region(rect);
        let rw = (rect[2] - rect[0]) as usize;
        for y in rect[1]..rect[3] {
            for x in rect[0]..rect[2] {
                let i = ((y - rect[1]) as usize * rw + (x - rect[0]) as usize) * 3;
                let j = (y as usize * w + x as usize) * 3;
                assert_eq!(part[i..i + 3], whole[j..j + 3], "{rect:?} at {x},{y}");
            }
        }
    }
    // With heals and a key as well.
    let mut both = recipe.clone();
    both.backdrop = Some(Backdrop {
        threshold: 0.012,
        softness: 1.0,
        key: BackdropKey::Dark,
        enabled: true,
        pedestal: 0.0,
    });
    let stage = Neighbourhood::new(&image, &both);
    let whole = stage.region([0, 0, image.width, image.height]);
    let part = stage.region([400, 37, 640, 211]);
    for y in 37..211usize {
        for x in 400..640usize {
            let i = ((y - 37) * 240 + (x - 400)) * 3;
            let j = (y * w + x) * 3;
            assert_eq!(part[i..i + 3], whole[j..j + 3]);
        }
    }
}

#[test]
fn every_renderer_shows_the_dial() {
    let image = beetle();
    let recipe = with_glints(0.3);
    assert!(recipe.has_neighbourhood());
    assert!(!DevelopmentRecipe::default().has_neighbourhood());
    let plain = image.render_sdr8(&DevelopmentRecipe::default()).unwrap();
    let dimmed = image.render_sdr8(&recipe).unwrap();
    assert_ne!(plain, dimmed);
    let staged = LinearImage {
        pixels: staged(&image, &recipe),
        ..image.clone()
    };
    assert_eq!(
        dimmed,
        staged.render_sdr8(&recipe.without_neighbourhood()).unwrap()
    );
    let region = DisplayRegionRequest {
        min: [0, 0],
        max: [image.width, image.height],
        stride: 1,
    };
    let viewed = image
        .render_display_region(&recipe, region, &AtomicBool::new(false))
        .unwrap();
    assert_eq!(viewed.rgb, dimmed);
}

#[test]
fn the_dial_is_absent_at_one_and_bounded() {
    let plain = serde_json::to_string(&DevelopmentRecipe::default()).unwrap();
    assert!(!plain.contains("glints"), "{plain}");
    let recipe = with_glints(0.5);
    let text = serde_json::to_string(&recipe).unwrap();
    assert!(text.contains("\"glints\":0.5"), "{text}");
    let back: DevelopmentRecipe = serde_json::from_str(&text).unwrap();
    assert_eq!(back.glints, Some(0.5));
    assert_eq!(back.glints(), 0.5);
    assert_eq!(DevelopmentRecipe::default().glints(), 1.0);
    for bad in [-0.1f32, 1.6, f32::NAN] {
        assert!(with_glints(bad).validate().is_err(), "{bad}");
    }
    for good in [*GLINTS_RANGE.start(), 1.0, *GLINTS_RANGE.end()] {
        with_glints(good).validate().unwrap();
    }
    assert_eq!(recipe.without_neighbourhood().glints, None);
}

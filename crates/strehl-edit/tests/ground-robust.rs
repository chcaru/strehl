//! The robust ground region (`STREHL_GROUND_REGION=robust`,
//! fix-finish-2026-12-09), in a test binary of its own: the switch is read
//! once per process, and every test here sets it the same way first.
//!
//! The planted check the review lane asked for (review.md, row 7): a ground
//! of real light 0.0005 of the range over black, blue twice green, codes 1
//! and 2 in the view without a key, and exactly 0 once the measured key is
//! seeded, while a faint seta beside the subject survives. The frame also
//! carries the under-black rim beside the subject that defeated the first
//! rule's floor on the striped scarab and the life-size weevil.
use std::sync::atomic::AtomicBool;
use strehl_edit::*;

fn robust() {
    // SAFETY: every test in this binary sets the same value before any
    // switch is read, and nothing else reads or writes the environment.
    unsafe { std::env::set_var(finish_switches::GROUND_REGION, "robust") };
    assert!(finish_switches::ground_region_robust());
}

/// Uniform in [0, 1), from the pixel index.
fn noise(i: u32) -> f32 {
    let mut z = u64::from(i).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    z ^= z >> 29;
    z = z.wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z ^= z >> 32;
    (z >> 40) as f32 / (1u64 << 24) as f32
}

const W: u32 = 2048;
const H: u32 = 1536;
const SETA_Y: u32 = 300;

fn planted() -> LinearImage {
    let mut pixels = Vec::with_capacity((W * H * 3) as usize);
    for y in 0..H {
        for x in 0..W {
            let (fx, fy) = (x as f32 - 1024.0, y as f32 - 768.0);
            let r = (fx * fx + fy * fy).sqrt();
            let n = 1.0 + 0.4 * (noise(y * W + x) - 0.5);
            let v = if r < 420.0 {
                // The subject: textured, well lit.
                let t = 0.25 + 0.1 * ((x as f32 * 0.7).sin() * (y as f32 * 0.9).cos());
                [t, t, t]
            } else if r < 520.0 {
                // The under-black rim beside it.
                [-2e-4 * n, -2e-4 * n, -3e-4 * n]
            } else if y == SETA_Y && (300..700).contains(&x) {
                // A faint seta over the ground, one pixel wide.
                [0.01, 0.01, 0.01]
            } else {
                // The ground: 0.0005 of the range, blue twice green.
                [4e-4 * n, 5e-4 * n, 1e-3 * n]
            };
            pixels.extend(v);
        }
    }
    LinearImage {
        width: W,
        height: H,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(DisplayBaseline {
            black: -1e-5,
            white: 1.0,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: None,
        }),
        baked_recipe: None,
    }
}

fn view(image: &LinearImage, recipe: &DevelopmentRecipe) -> Vec<u8> {
    let region = DisplayRegionRequest {
        min: [0, 0],
        max: [W, H],
        stride: 1,
    };
    image
        .render_display_region_mode(recipe, region, &AtomicBool::new(false), false)
        .unwrap()
        .rgb
}

#[test]
fn a_lit_blue_ground_codes_1_or_2_without_a_key_and_exactly_0_with_the_seeded_key() {
    robust();
    let image = planted();
    let key = measure_ground_key(&image).expect("the robust region measures a key");
    assert!(key.background_share > 0.5, "{}", key.background_share);
    let keyed = DevelopmentRecipe {
        backdrop: Some(key.backdrop),
        ..DevelopmentRecipe::default()
    };
    let before = view(&image, &DevelopmentRecipe::default());
    let after = view(&image, &keyed);
    let ground = |x: u32, y: u32| {
        let (fx, fy) = (x as f32 - 1024.0, y as f32 - 768.0);
        (fx * fx + fy * fy).sqrt() > 640.0 && y.abs_diff(SETA_Y) > 40
    };
    let (mut n, mut lifted, mut black) = (0usize, 0usize, 0usize);
    for y in (0..H).step_by(3) {
        for x in (0..W).step_by(3) {
            if !ground(x, y) {
                continue;
            }
            let i = ((y * W + x) * 3) as usize;
            n += 1;
            let b = before[i..i + 3].iter().copied().max().unwrap();
            lifted += usize::from((1..=2).contains(&b));
            black += usize::from(after[i..i + 3].iter().all(|&c| c == 0));
        }
    }
    assert!(
        lifted * 10 > n * 9,
        "without a key the ground codes 1-2: {lifted} of {n}"
    );
    assert_eq!(black, n, "with the seeded key the ground is exactly 0");
    // The seta survives whole and the subject is untouched.
    for x in (320..680).step_by(20) {
        let i = ((SETA_Y * W + x) * 3) as usize;
        assert!(after[i] > 10, "seta at {x}: {}", after[i]);
        assert_eq!(after[i], before[i]);
    }
    let i = ((768 * W + 1024) * 3) as usize;
    assert_eq!(after[i..i + 3], before[i..i + 3]);
}

//! `STREHL_GROUND_KEY_DISC=off` (lane qf-clidevelop, hunt log Q21), in a test
//! binary of its own: the switch is read once per process. Off, the ground
//! key keys each pixel on its blurred light alone, so the ground 10 to 14 px
//! outside an outline, which the disc of 8 px keeps whole when on (the grey
//! collar), goes to black; the subject and a seta one pixel wide are kept.
use strehl_edit::*;

/// Uniform in [0, 1), from the pixel index (tests/ground-key.rs's).
fn noise(i: u32) -> f32 {
    let mut z = u64::from(i).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    z ^= z >> 29;
    z = z.wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z ^= z >> 32;
    (z >> 40) as f32 / (1u64 << 24) as f32
}

/// tests/ground-key.rs's velvet: at the A7CR master's long edge (sigma 3 px,
/// a disc of 8 px), a dark noisy ground, a seta one pixel wide and a dim leg
/// of radius 60 px at (7000, 380).
fn velvet() -> LinearImage {
    let (w, h) = (9504u32, 640u32);
    let mut pixels = Vec::with_capacity((w * h * 3) as usize);
    for y in 0..h {
        for x in 0..w {
            let (fx, fy) = (x as f32, y as f32);
            let ground = 1e-4 * (1.0 + 0.3 * noise(y * w + x));
            let leg = if (fx - 7000.0).powi(2) + (fy - 380.0).powi(2) < 60.0f32.powi(2) {
                3e-3
            } else {
                0.0
            };
            let seta = if y == 120 && (80..240).contains(&x) {
                2e-3
            } else {
                0.0
            };
            pixels.extend([ground + leg + seta; 3]);
        }
    }
    LinearImage {
        width: w,
        height: h,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

#[test]
fn off_takes_the_collar_and_keeps_the_subject() {
    // SAFETY: the only test in this binary; it sets the switch before any
    // switch is read, and nothing else reads or writes the environment.
    unsafe { std::env::set_var(finish_switches::GROUND_KEY_DISC, "off") };
    assert!(!finish_switches::ground_key_disc());
    let image = velvet();
    let key = measure_ground_key(&image).expect("a key");
    let recipe = DevelopmentRecipe {
        backdrop: Some(key.backdrop),
        ..Default::default()
    };
    let out = Neighbourhood::new(&image, &recipe).region([0, 0, image.width, image.height]);
    let w = image.width as usize;
    let at = |v: &[f32], x: usize, y: usize| v[(y * w + x) * 3];
    // The ring 10 to 14 px outside the leg: whole when the disc is on (its
    // maximum reaches the leg's blurred edge), black or nearly when off.
    let (mut kept, mut was, mut n) = (0.0f64, 0.0f64, 0usize);
    for y in 300..460usize {
        for x in 6900..7100usize {
            let d = (x as f32 - 7000.0).hypot(y as f32 - 380.0) - 60.0;
            if (10.0..14.0).contains(&d) {
                kept += f64::from(at(&out, x, y));
                was += f64::from(at(&image.pixels, x, y));
                n += 1;
            }
        }
    }
    println!(
        "ring 10-14 px: {n} px, mean {:.3e} of {:.3e}",
        kept / n as f64,
        was / n as f64
    );
    assert!(n > 1000);
    assert!(kept < 0.5 * was, "the collar is keyed without the disc");
    // The subject's light is whole: inside the leg and on the seta's line.
    assert_eq!(at(&out, 7000, 380), at(&image.pixels, 7000, 380), "leg");
    assert_eq!(
        at(&out, 7055, 380),
        at(&image.pixels, 7055, 380),
        "leg edge"
    );
    for x in [80, 160, 239] {
        assert_eq!(at(&out, x, 120), at(&image.pixels, x, 120), "seta at {x}");
    }
}

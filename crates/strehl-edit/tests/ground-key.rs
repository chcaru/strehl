//! The measured ground key (the engine's GT1 in Develop): measured from the
//! master, applied by the neighbourhood stage, the same in every renderer.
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

/// Uniform in [0, 1), from the pixel index.
fn noise(i: u32) -> f32 {
    let mut z = u64::from(i).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    z ^= z >> 29;
    z = z.wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z ^= z >> 32;
    (z >> 40) as f32 / (1u64 << 24) as f32
}

fn staged(image: &LinearImage, recipe: &DevelopmentRecipe) -> Vec<f32> {
    Neighbourhood::new(image, recipe).region([0, 0, image.width, image.height])
}

/// GT1's synthetic frame at the A7CR master's long edge (9504 px, so the
/// key's supports are GT1's: sigma 3 px, a disc of 8 px): a dark noisy
/// ground, a seta one pixel wide and a dim leg.
fn velvet() -> LinearImage {
    let (w, h) = (9504u32, 640u32);
    scene(w, h, |x, y| {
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
        [ground + leg + seta; 3]
    })
}

#[test]
fn a_noisy_dark_ground_goes_to_exactly_zero_and_a_thin_seta_and_a_dim_leg_stay() {
    let image = velvet();
    let measured = measure_ground_key(&image).expect("a key");
    let b = measured.backdrop;
    println!("{measured:?}");
    assert_eq!(b.key, BackdropKey::Ground);
    assert!(b.enabled && b.softness == GROUND_SOFT_STOPS);
    assert!(
        (measured.median / 1.15e-4 - 1.0).abs() < 0.02,
        "pedestal {}",
        measured.median
    );
    assert!(measured.background_share > 0.9, "{measured:?}");
    let recipe = DevelopmentRecipe {
        backdrop: Some(b),
        ..Default::default()
    };
    recipe.validate().unwrap();
    let out = staged(&image, &recipe);
    let w = image.width as usize;
    let at = |v: &[f32], x: usize, y: usize| v[(y * w + x) * 3];
    // The ground, far from the subject, is exactly black...
    let mut ground = 0usize;
    let mut black = 0usize;
    for y in 0..image.height as usize {
        for x in (0..w).step_by(7) {
            let far_leg = (x as f32 - 7000.0).hypot(y as f32 - 380.0) > 90.0;
            let far_seta = !(50..270).contains(&x) || y.abs_diff(120) > 30;
            if far_leg && far_seta {
                ground += 1;
                black += usize::from(out[(y * w + x) * 3..][..3] == [0.0; 3]);
            }
        }
    }
    println!("ground exactly black: {black} of {ground}");
    assert_eq!(black, ground, "every ground pixel far from the subject");
    // ...the seta, one pixel wide, and the dim leg are kept to the bit.
    for x in [80, 160, 239] {
        assert_eq!(at(&out, x, 120), at(&image.pixels, x, 120), "seta at {x}");
    }
    assert_eq!(at(&out, 7000, 380), at(&image.pixels, 7000, 380), "leg");
    assert_eq!(
        at(&out, 7055, 380),
        at(&image.pixels, 7055, 380),
        "leg edge"
    );
    // Negative control: a key set over the seta's blurred light (about
    // 2.7e-4) deletes it, so the checks above can fail.
    let mut high = recipe.clone();
    high.backdrop.as_mut().unwrap().threshold = 1e-3;
    let seta = Neighbourhood::new(&image, &high).region([60, 110, 260, 130]);
    assert_eq!(seta[(10 * 200 + 100) * 3], 0.0, "a high key takes the seta");
    // The key reads the master before development: exposure does not move it.
    let brighter = DevelopmentRecipe {
        global: Adjustments {
            exposure: 2.0,
            ..Default::default()
        },
        ..recipe.clone()
    };
    assert_eq!(staged(&image, &brighter), out);
    // Hidden, it does nothing.
    let mut hidden = recipe.clone();
    hidden.backdrop.as_mut().unwrap().enabled = false;
    assert!(!hidden.has_neighbourhood());
}

/// Failing input for the guards: a grey card, whose darkest flat region is
/// the ground but not dark, and a dark flat patch inside a subject that
/// fills the frame.
#[test]
fn a_grey_card_or_a_small_dark_patch_is_not_keyed() {
    let (w, h) = (1024u32, 1024u32);
    let grey = scene(w, h, |x, y| {
        let (fx, fy) = (x as f32, y as f32);
        let v = if (fx - 512.0).powi(2) + (fy - 512.0).powi(2) < 200.0f32.powi(2) {
            0.6
        } else {
            0.18 * (1.0 + 0.01 * ((fx * 0.35).sin() + (fy * 0.65).cos()))
        };
        [v; 3]
    });
    let why = measure_ground_key(&grey).expect_err("a grey card is not keyed");
    assert!(why.contains("not a dark ground"), "{why}");
    let filled = scene(w, h, |x, y| {
        let (fx, fy) = (x as f32, y as f32);
        let v = if (400.0..592.0).contains(&fx) && (400.0..592.0).contains(&fy) {
            1e-4 * (1.0 + 0.01 * (fx * 0.45).sin())
        } else {
            0.05 * (1.2 + (fx * 0.4).sin() * (fy * 0.3).cos())
        };
        [v; 3]
    });
    let why = measure_ground_key(&filled).expect_err("a small dark patch is not keyed");
    println!("{why}");
    // A display-referred photograph has no master to measure.
    let display = LinearImage {
        origin: ImageOrigin::DisplayReferred,
        ..grey
    };
    assert!(measure_ground_key(&display).is_err());
}

fn ground_recipe() -> DevelopmentRecipe {
    DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 2e-5,
            softness: 1.0,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 1.15e-4,
        }),
        heals: vec![Heal {
            enabled: true,
            center: [0.3, 0.4],
            radius: [0.004, 0.05],
            source_offset: [0.05, 0.0],
        }],
        ..Default::default()
    }
}

/// A frame whose long edge gives the key a blur of 4 taps each side and a
/// disc of 3 px, with subject near every edge and two of the stage's bands.
fn edged() -> LinearImage {
    let w = 4000u32;
    scene(w, 300, |x, y| {
        let ground = 1e-4 * (1.0 + 0.3 * noise(y * w + x));
        let subject = (x % 97 < 2 && y % 13 == 0) || x < 3 || y > 296 || x.abs_diff(y * 13) < 2;
        [ground + if subject { 2e-3 } else { 0.0 }; 3]
    })
}

#[test]
fn any_rect_with_the_ground_key_equals_the_whole_photograph_pass() {
    let image = edged();
    let recipe = ground_recipe();
    recipe.validate().unwrap();
    let stage = Neighbourhood::new(&image, &recipe);
    assert_eq!(
        stage.halo(),
        4 + 3,
        "blur reach 4 + disc 3 at a 4000 px long edge"
    );
    let full = stage.region([0, 0, 4000, 300]);
    // Negative control: the key changes pixels, both to black and not.
    assert_ne!(full, image.pixels);
    assert!(full.chunks(3).any(|p| p == [0.0; 3]));
    for rect in [
        [0, 0, 37, 29],
        [1990, 10, 2410, 290],
        [3990, 290, 4000, 300],
        [400, 0, 401, 300],
        [1200, 250, 1300, 262],
    ] {
        let part = stage.region(rect);
        let width = (rect[2] - rect[0]) as usize;
        for y in rect[1]..rect[3] {
            for x in rect[0]..rect[2] {
                let i = (((y - rect[1]) as usize * width) + (x - rect[0]) as usize) * 3;
                let j = ((y * 4000 + x) * 3) as usize;
                assert_eq!(part[i..i + 3], full[j..j + 3], "{rect:?} at ({x},{y})");
            }
        }
    }
}

#[test]
fn the_preview_patch_and_the_export_carry_the_ground_key() {
    let image = edged();
    let recipe = ground_recipe();
    let reference = LinearImage {
        pixels: staged(&image, &recipe),
        ..image.clone()
    };
    let plain = recipe.without_neighbourhood();
    for stride in [1, 2, 4] {
        let request = DisplayRegionRequest {
            min: [37, 3],
            max: [2600, 297],
            stride,
        };
        let patch = image
            .render_display_region(&recipe, request, &AtomicBool::new(false))
            .unwrap();
        let want = reference
            .render_display_region(&plain, request, &AtomicBool::new(false))
            .unwrap();
        assert_eq!(patch.rgb, want.rgb, "stride {stride}");
        assert_eq!(patch.rgba_linear, want.rgba_linear, "stride {stride}");
    }
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("e.tiff");
    let settings = ExportSettings {
        format: ExportFormat::Tiff,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        ..Default::default()
    };
    export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false)).unwrap();
    let mut decoder = tiff::decoder::Decoder::new(std::fs::File::open(&path).unwrap()).unwrap();
    let tiff::decoder::DecodingResult::U16(exported) = decoder.read_image().unwrap() else {
        panic!()
    };
    assert_eq!(exported, reference.render_sdr16(&plain).unwrap());
    // The keyed ground is exactly 0 in the exported file.
    let zero = exported.chunks(3).filter(|p| *p == [0, 0, 0]).count();
    assert!(zero * 2 > exported.len() / 3, "{zero} black pixels");
}

#[test]
fn without_the_ground_key_a_recipe_renders_as_before() {
    // The same frame with no backdrop and with the light and dark keys: the
    // ground key's code path is not entered, so the stage equals the old
    // one (the dark key's own tests pin its pixels).
    let image = edged();
    let none = DevelopmentRecipe::default();
    assert!(Neighbourhood::new(&image, &none).is_identity());
    let dark = DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 0.012,
            softness: 1.0,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        }),
        ..Default::default()
    };
    assert_eq!(Neighbourhood::new(&image, &dark).halo(), 1 + 5);
    // A pedestal is the ground key's alone.
    let mut wrong = dark.clone();
    wrong.backdrop.as_mut().unwrap().pedestal = 1e-4;
    assert!(wrong.validate().is_err());
}

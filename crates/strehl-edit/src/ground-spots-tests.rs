//! Ground spots: what a click clears, what it refuses, and that every
//! renderer clears the same place.
use super::*;
use crate::{
    Backdrop, DisplayRegionRequest, ExportExtras, ExportFormat, ExportSettings, GROUND_SOFT_STOPS,
    ImageOrigin, Neighbourhood, Resize, export_image_with,
};
use std::sync::atomic::AtomicBool;

/// A quarter of the A7CR master's long edge: sigma 0.75 px, blur reach 3,
/// disc 2, size limit 12 px.
const W: u32 = 2376;
const H: u32 = 300;
const PEDESTAL: f32 = 1e-4;

fn noise(i: u32) -> f32 {
    let mut z = u64::from(i).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    z ^= z >> 29;
    z = z.wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z ^= z >> 32;
    (z >> 40) as f32 / (1u64 << 24) as f32
}

/// Dust A sits beside the bristle's tip; dust B is alone on the ground.
const DUST_A: [f32; 2] = [609.5, 153.5];
const DUST_B: [f32; 2] = [1800.5, 80.5];

#[derive(Clone, Copy)]
struct Plant {
    dust: bool,
    noisy: bool,
}

fn scene(plant: Plant) -> LinearImage {
    let mut pixels = Vec::with_capacity((W * H * 3) as usize);
    for y in 0..H {
        for x in 0..W {
            let (fx, fy) = (x as f32 + 0.5, y as f32 + 0.5);
            let mut v = if plant.noisy {
                PEDESTAL * (1.0 + 0.3 * (noise(y * W + x) - 0.5))
            } else {
                PEDESTAL
            };
            // The subject, and a bristle one pixel wide from its edge.
            if (fx - 500.0).hypot(fy - 150.0) < 60.0 {
                v += 3e-3;
            }
            if y == 150 && (559..600).contains(&x) {
                v += 2e-3;
            }
            // Two small squares, inside and just outside the size limit.
            if (1200..1206).contains(&x) && (60..66).contains(&y) {
                v += 3e-3;
            }
            if (1400..1416).contains(&x) && (60..76).contains(&y) {
                v += 3e-3;
            }
            // A detached dim leg segment.
            if (1600..1660).contains(&x) && (240..245).contains(&y) {
                v += 3e-4;
            }
            if plant.dust
                && [DUST_A, DUST_B]
                    .iter()
                    .any(|d| (fx - d[0]).hypot(fy - d[1]) < 1.6)
            {
                v += 4e-3;
            }
            pixels.extend([v; 3]);
        }
    }
    LinearImage {
        width: W,
        height: H,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn keyed() -> DevelopmentRecipe {
    DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 5e-5,
            softness: GROUND_SOFT_STOPS,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: PEDESTAL,
        }),
        ..Default::default()
    }
}

fn uv(p: [f32; 2]) -> [f32; 2] {
    [p[0] / W as f32, p[1] / H as f32]
}

fn found(image: &LinearImage, recipe: &DevelopmentRecipe, at: [f32; 2]) -> GroundSpot {
    match find_ground_spot(image, recipe, uv(at), 4) {
        SpotFinding::Found(spot) => spot,
        other => panic!("expected a dot at {at:?}, found {other:?}"),
    }
}

fn with(recipe: &DevelopmentRecipe, spots: &[GroundSpot]) -> DevelopmentRecipe {
    DevelopmentRecipe {
        ground_spots: spots.to_vec(),
        ..recipe.clone()
    }
}

/// The spot's lit pixels on the full frame, as (x, y).
fn mask_pixels(spot: &GroundSpot) -> Vec<(u32, u32)> {
    spot.lit
        .iter()
        .flat_map(|&[row, first, end]| {
            (first..end).map(move |x| (spot.origin[0] + x, spot.origin[1] + row))
        })
        .collect()
}

const RECT: [u32; 4] = [380, 40, 720, 260];

fn stage(image: &LinearImage, recipe: &DevelopmentRecipe, rect: [u32; 4]) -> Vec<f32> {
    Neighbourhood::new(image, recipe).region(rect)
}

fn at(v: &[f32], rect: [u32; 4], x: u32, y: u32) -> [f32; 3] {
    let i = (((y - rect[1]) * (rect[2] - rect[0]) + (x - rect[0])) * 3) as usize;
    [v[i], v[i + 1], v[i + 2]]
}

#[test]
fn a_dot_beside_a_bristle_goes_and_the_picture_equals_one_without_it() {
    let recipe = keyed();
    let dusty = scene(Plant {
        dust: true,
        noisy: false,
    });
    let clean = scene(Plant {
        dust: false,
        noisy: false,
    });
    let spot = found(&dusty, &recipe, DUST_A);
    spot.validate().unwrap();
    let mask = mask_pixels(&spot);
    let before = stage(&dusty, &recipe, RECT);
    let after = stage(&dusty, &with(&recipe, std::slice::from_ref(&spot)), RECT);
    let reference = stage(&clean, &recipe, RECT);
    // Control: the dot shows before.
    assert!(
        at(&before, RECT, 609, 153)[1] > 0.0,
        "the dot is visible before"
    );
    assert_ne!(before, reference, "the dot changes the picture");
    // No lit pixel of the bristle or the subject is in the mask.
    for &(x, y) in &mask {
        assert!(
            !(y == 150 && (559..600).contains(&x)),
            "bristle pixel ({x}, {y}) in the mask"
        );
        assert!((x as f32 + 0.5 - 500.0).hypot(y as f32 + 0.5 - 150.0) >= 60.0);
    }
    // The mask is black; every other pixel equals the picture without the dot.
    let mut differing = 0;
    for y in RECT[1]..RECT[3] {
        for x in RECT[0]..RECT[2] {
            let a = at(&after, RECT, x, y);
            if mask.contains(&(x, y)) {
                assert_eq!(a, [0.0; 3], "mask pixel ({x}, {y}) is black");
                assert_eq!(
                    at(&reference, RECT, x, y),
                    [0.0; 3],
                    "and black without the dot"
                );
            } else if a != at(&reference, RECT, x, y) {
                differing += 1;
            }
        }
    }
    assert_eq!(
        differing, 0,
        "pixels outside the mask equal the clean picture"
    );
    // The bristle's tip and the subject are kept to the bit.
    for x in [560, 580, 599] {
        assert_eq!(at(&after, RECT, x, 150), at(&before, RECT, x, 150));
    }
    assert_eq!(at(&after, RECT, 500, 150), at(&before, RECT, 500, 150));
}

#[test]
fn on_a_noisy_ground_the_lone_dot_goes_and_every_lit_pixel_of_the_bristle_stays() {
    let recipe = keyed();
    let dusty = scene(Plant {
        dust: true,
        noisy: true,
    });
    let a = found(&dusty, &recipe, DUST_A);
    let b = found(&dusty, &recipe, DUST_B);
    let cleared = with(&recipe, &[a.clone(), b.clone()]);
    let before = stage(&dusty, &recipe, RECT);
    let after = stage(&dusty, &cleared, RECT);
    let mask = mask_pixels(&a);
    // Every pixel the key kept before and the mask does not hold is unchanged
    // (the subject, the bristle and their kept edge).
    let mut kept = 0;
    for y in RECT[1]..RECT[3] {
        for x in RECT[0]..RECT[2] {
            let p = at(&before, RECT, x, y);
            let far = (x as f32 + 0.5 - DUST_A[0]).hypot(y as f32 + 0.5 - DUST_A[1]) > 12.0;
            if p != [0.0; 3] && far {
                kept += 1;
                assert_eq!(at(&after, RECT, x, y), p, "kept pixel ({x}, {y})");
            }
            if mask.contains(&(x, y)) {
                assert_eq!(at(&after, RECT, x, y), [0.0; 3]);
            }
        }
    }
    assert!(kept > 10_000, "the subject is in the rectangle: {kept}");
    // The lone dot's whole neighbourhood is black after, and was not before.
    let around = [1780, 60, 1822, 102];
    let lone_before = stage(&dusty, &recipe, around);
    let lone_after = stage(&dusty, &cleared, around);
    assert!(
        lone_before.iter().any(|v| *v > 0.0),
        "control: visible before"
    );
    assert!(lone_after.iter().all(|v| *v == 0.0), "pure black after");
}

#[test]
fn a_click_on_the_subject_a_bristle_a_large_patch_or_bare_ground_clears_nothing() {
    let recipe = keyed();
    let dusty = scene(Plant {
        dust: true,
        noisy: true,
    });
    let limit = ground_spot_limit_px(W);
    assert_eq!(limit, 12);
    for (name, p) in [
        ("subject", [500.0, 150.0]),
        ("bristle", [590.0, 150.5]),
        ("square over the limit", [1408.0, 68.0]),
        ("detached leg segment", [1630.0, 242.0]),
    ] {
        assert_eq!(
            find_ground_spot(&dusty, &recipe, uv(p), 4),
            SpotFinding::Subject { limit_px: limit },
            "{name}"
        );
    }
    assert_eq!(
        find_ground_spot(&dusty, &recipe, uv([1000.0, 200.0]), 4),
        SpotFinding::Ground
    );
    // The square inside the limit is cleared, and its lit area is within it.
    let small = found(&dusty, &recipe, [1203.0, 63.0]);
    let [x0, y0, x1, y1] = small.bounds();
    let ring = 3;
    assert!(x1 - x0 <= limit + 2 * ring && y1 - y0 <= limit + 2 * ring);
    // Without the ground key there is no ground to clear to.
    let mut off = recipe.clone();
    off.backdrop.as_mut().unwrap().enabled = false;
    assert_eq!(
        find_ground_spot(&dusty, &off, uv(DUST_B), 4),
        SpotFinding::NoKey
    );
    assert_eq!(
        find_ground_spot(&dusty, &DevelopmentRecipe::default(), uv(DUST_B), 4),
        SpotFinding::NoKey
    );
}

#[test]
fn a_spot_is_removed_one_by_one_or_all_at_once_and_does_nothing_without_the_key() {
    let recipe = keyed();
    let dusty = scene(Plant {
        dust: true,
        noisy: true,
    });
    let a = found(&dusty, &recipe, DUST_A);
    let b = found(&dusty, &recipe, DUST_B);
    let both = with(&recipe, &[a.clone(), b.clone()]);
    both.validate().unwrap();
    // The dots alone do not make the recipe one an older build refuses.
    assert_eq!(both.uses_finishing(), recipe.uses_finishing());
    // Clicking a cleared dot again finds it.
    assert_eq!(both.ground_spot_at(uv(DUST_B), 2.0), Some(1));
    assert_eq!(both.ground_spot_at(uv(DUST_A), 2.0), Some(0));
    assert_eq!(both.ground_spot_at(uv([1000.0, 200.0]), 2.0), None);
    let mut one = both.clone();
    one.ground_spots.remove(1);
    let around_b = [1780, 60, 1822, 102];
    let around_a = [592, 140, 628, 170];
    assert_eq!(
        stage(&dusty, &one, around_b),
        stage(&dusty, &recipe, around_b),
        "removing B restores its pixels"
    );
    assert_eq!(
        stage(&dusty, &one, around_a),
        stage(&dusty, &both, around_a),
        "and leaves A cleared"
    );
    let mut none = both.clone();
    none.ground_spots.clear();
    assert_eq!(none, recipe);
    // A disabled spot, or spots with the key off, change nothing.
    let mut hidden = both.clone();
    hidden.ground_spots[1].enabled = false;
    assert_eq!(
        stage(&dusty, &hidden, around_b),
        stage(&dusty, &recipe, around_b)
    );
    let mut dark = both.clone();
    dark.backdrop.as_mut().unwrap().key = BackdropKey::Dark;
    dark.backdrop.as_mut().unwrap().pedestal = 0.0;
    let mut dark_plain = dark.clone();
    dark_plain.ground_spots.clear();
    assert_eq!(
        stage(&dusty, &dark, around_b),
        stage(&dusty, &dark_plain, around_b)
    );
    // The recipe is written without the dots, byte for byte as without them;
    // the dots go to their own file and come back from it.
    let json = serde_json::to_vec_pretty(&both).unwrap();
    assert_eq!(json, serde_json::to_vec_pretty(&recipe).unwrap());
    let file = GroundSpotsFile::new(both.ground_spots.clone());
    let back: GroundSpotsFile =
        serde_json::from_slice(&serde_json::to_vec_pretty(&file).unwrap()).unwrap();
    back.validate().unwrap();
    assert_eq!(back.ground_spots, both.ground_spots);
    // A later field in the dots' file is read past and kept, so it is written
    // back as it was (rule 56); a later format is refused.
    let mut later = serde_json::to_value(&file).unwrap();
    later["colour"] = serde_json::json!("later");
    let read: GroundSpotsFile = serde_json::from_value(later.clone()).unwrap();
    assert_eq!(read.ground_spots, file.ground_spots);
    assert_eq!(serde_json::to_value(&read).unwrap(), later);
    later["format"] = serde_json::json!(2);
    let newer: GroundSpotsFile = serde_json::from_value(later).unwrap();
    assert!(newer.validate().is_err());
    // A recipe saved by the lane's first build, dots inline, still reads.
    let mut inline = serde_json::to_value(&recipe).unwrap();
    inline["ground_spots"] = serde_json::to_value(&both.ground_spots).unwrap();
    let legacy: DevelopmentRecipe = serde_json::from_value(inline).unwrap();
    assert_eq!(legacy, both);
    // Where the file lies beside each kind of recipe file.
    let p = |s: &str| ground_spots_path(std::path::Path::new(s));
    assert_eq!(
        p("C:/run/result.strehl-edits.json"),
        std::path::Path::new("C:/run/result.strehl-ground-spots.json")
    );
    assert_eq!(
        p("C:/history/0123abcd.json"),
        std::path::Path::new("C:/history/0123abcd.ground-spots")
    );
    // Malformed spots are refused.
    let mut bad = a.clone();
    bad.lit[0] = [0, 5, 5];
    assert!(bad.validate().is_err());
    let mut outside = a.clone();
    outside.origin = [W - 1, 0];
    assert!(outside.validate().is_err());
}

#[test]
fn bands_preview_rasters_display_regions_and_exports_clear_the_same_place() {
    let recipe = keyed();
    let dusty = scene(Plant {
        dust: true,
        noisy: true,
    });
    let spots = [
        found(&dusty, &recipe, DUST_A),
        found(&dusty, &recipe, DUST_B),
    ];
    let cleared = with(&recipe, &spots);
    // A band that starts inside the dot equals the same pixels of a larger pass.
    let whole = stage(&dusty, &cleared, [1700, 0, 1900, H]);
    let part = stage(&dusty, &cleared, [1790, 78, 1810, 90]);
    for y in 78..90 {
        for x in 1790..1810 {
            assert_eq!(
                at(&part, [1790, 78, 1810, 90], x, y),
                at(&whole, [1700, 0, 1900, H], x, y)
            );
        }
    }
    // The full-resolution display region (Develop at 100 %) and the export
    // give the same 8-bit pixels, and the dot is black in both.
    let region = |recipe: &DevelopmentRecipe, stride: u32| {
        dusty
            .render_display_region(
                recipe,
                DisplayRegionRequest {
                    min: [0, 0],
                    max: [W, H],
                    stride,
                },
                &AtomicBool::new(false),
            )
            .unwrap()
    };
    let export = |recipe: &DevelopmentRecipe, resize: Option<Resize>| {
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("export.png");
        let settings = ExportSettings {
            format: ExportFormat::Png,
            color_space: crate::OutputColorSpace::Srgb,
            hdr: false,
            resize,
            ..Default::default()
        };
        export_image_with(
            &path,
            &dusty,
            recipe,
            &settings,
            &ExportExtras::default(),
            &AtomicBool::new(false),
        )
        .unwrap();
        let decoded = ::image::open(&path).unwrap().to_rgb16();
        let size = [decoded.width(), decoded.height()];
        let rgb: Vec<u8> = decoded
            .into_raw()
            .into_iter()
            .map(|v| ((u32::from(v) + 128) / 257) as u8)
            .collect();
        (size, rgb)
    };
    let view = region(&cleared, 1);
    let (size, exported) = export(&cleared, None);
    assert_eq!(size, [W, H]);
    let rgb8 = |rgb: &[u8], width: u32, x: u32, y: u32| {
        let i = ((y * width + x) * 3) as usize;
        [rgb[i], rgb[i + 1], rgb[i + 2]]
    };
    for (cx, cy) in [(609u32, 153u32), (1800, 80)] {
        for y in cy - 6..cy + 6 {
            for x in cx - 6..cx + 6 {
                assert_eq!(rgb8(&view.rgb, W, x, y), rgb8(&exported, W, x, y));
            }
        }
        assert_eq!(rgb8(&exported, W, cx, cy), [0; 3], "the dot is black");
    }
    let (_, exported_before) = export(&recipe, None);
    assert_ne!(rgb8(&exported_before, W, 1800, 80), [0; 3], "control");
    // Reduced: a 4x coarser display region, a 4x smaller preview raster and
    // a 4x smaller export all hold black where the lone dot was.
    let lone = |rgb: &[u8], width: u32| {
        (18..23)
            .flat_map(|y| (448..453).map(move |x| (x, y)))
            .map(|(x, y)| rgb8(rgb, width, x, y))
            .collect::<Vec<_>>()
    };
    let coarse = region(&cleared, 4);
    let coarse_before = region(&recipe, 4);
    assert!(
        lone(&coarse.rgb, coarse.size[0])
            .iter()
            .all(|p| *p == [0; 3])
    );
    assert!(
        lone(&coarse_before.rgb, coarse_before.size[0])
            .iter()
            .any(|p| *p != [0; 3])
    );
    let (small, reduced) = export(
        &cleared,
        Some(Resize {
            long_edge: W / 4,
            filter: Default::default(),
        }),
    );
    let (_, reduced_before) = export(
        &recipe,
        Some(Resize {
            long_edge: W / 4,
            filter: Default::default(),
        }),
    );
    assert_eq!(small, [W / 4, H / 4]);
    assert!(lone(&reduced, small[0]).iter().all(|p| *p == [0; 3]));
    assert!(lone(&reduced_before, small[0]).iter().any(|p| *p != [0; 3]));
    // A preview raster (the overview Develop shows first): the master
    // averaged 4 x 4, staged on its own.
    let (pw, ph) = (W / 4, H / 4);
    let mut pixels = vec![0.0f32; (pw * ph * 3) as usize];
    for y in 0..ph {
        for x in 0..pw {
            for c in 0..3 {
                let mut sum = 0.0;
                for dy in 0..4 {
                    for dx in 0..4 {
                        sum += dusty.pixels[(((y * 4 + dy) * W + x * 4 + dx) * 3 + c) as usize];
                    }
                }
                pixels[((y * pw + x) * 3 + c) as usize] = sum / 16.0;
            }
        }
    }
    let preview = LinearImage {
        width: pw,
        height: ph,
        pixels,
        ..dusty.clone()
    };
    let raster = Neighbourhood::new(&preview, &cleared).region([0, 0, pw, ph]);
    let raster_before = Neighbourhood::new(&preview, &recipe).region([0, 0, pw, ph]);
    let on_raster = |v: &[f32]| {
        (18..23)
            .flat_map(|y| (448..453).map(move |x| (x, y)))
            .map(|(x, y)| v[((y * pw + x) * 3 + 1) as usize])
            .collect::<Vec<_>>()
    };
    assert!(on_raster(&raster).iter().all(|v| *v == 0.0));
    assert!(
        on_raster(&raster_before).iter().any(|v| *v > 0.0),
        "control"
    );
}

#[test]
fn a_mask_maps_onto_smaller_and_larger_rasters() {
    let spot = GroundSpot {
        frame: [100, 80],
        origin: [40, 30],
        lit: vec![[0, 1, 3], [1, 0, 4], [2, 1, 3]],
        edge: Vec::new(),
        enabled: true,
    };
    spot.validate().unwrap();
    assert_eq!(spot.bounds(), [40, 30, 44, 33]);
    assert_eq!(spot.area(), 8);
    let same = PreparedSpots::new(std::slice::from_ref(&spot), 100, 80).unwrap();
    let window = same.window([38, 28], [8, 7], false).unwrap();
    let count = window.iter().filter(|b| **b).count();
    assert_eq!(count, 8);
    assert!(window[(1 + 2) * 8 + 2] && !window[2 * 8 + 2]);
    // Half size: frame pixels 40..44 x 30..33 fall on raster 20..22 x 15..17.
    let half = PreparedSpots::new(std::slice::from_ref(&spot), 50, 40).unwrap();
    let w = half.window([18, 13], [6, 6], true).unwrap();
    let lit: Vec<(usize, usize)> = (0..36)
        .filter(|i| w[*i])
        .map(|i| (18 + i % 6, 13 + i / 6))
        .collect();
    assert_eq!(lit, vec![(20, 15), (21, 15), (20, 16), (21, 16)]);
    // Double size: every raster pixel whose centre lies on a mask pixel.
    let double = PreparedSpots::new(std::slice::from_ref(&spot), 200, 160).unwrap();
    let w = double.window([78, 58], [12, 10], true).unwrap();
    assert_eq!(w.iter().filter(|b| **b).count(), 32);
    // Far away: nothing.
    assert!(same.window([0, 0], [10, 10], false).is_none());
    // Disabled: not prepared.
    let off = GroundSpot {
        enabled: false,
        ..spot
    };
    assert!(PreparedSpots::new(&[off], 100, 80).is_none());
}

#[test]
fn a_dot_the_key_still_keeps_is_written_black() {
    // Control for the write of 0 over `lit`: a hand-made spot over pixels the
    // key keeps whatever their own light (the subject's disc), so leaving
    // their light out of the key alone would not black them. Its edge, also
    // inside the subject, is left to the key and keeps its pixels.
    let recipe = keyed();
    let image = scene(Plant {
        dust: false,
        noisy: true,
    });
    let spot = GroundSpot {
        frame: [W, H],
        origin: [495, 145],
        lit: (0..6).map(|row| [row, 0, 6]).collect(),
        edge: (6..8).map(|row| [row, 0, 6]).collect(),
        enabled: true,
    };
    spot.validate().unwrap();
    let rect = [480, 130, 520, 170];
    let before = stage(&image, &recipe, rect);
    let after = stage(&image, &with(&recipe, std::slice::from_ref(&spot)), rect);
    for y in 145..153 {
        for x in 495..501 {
            assert!(
                at(&before, rect, x, y)[1] > 0.0,
                "control: kept before at ({x}, {y})"
            );
            if y < 151 {
                assert_eq!(at(&after, rect, x, y), [0.0; 3], "lit ({x}, {y}) is black");
            } else {
                assert_eq!(
                    at(&after, rect, x, y),
                    at(&before, rect, x, y),
                    "edge ({x}, {y})"
                );
            }
        }
    }
}

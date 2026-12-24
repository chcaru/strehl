//! Key areas (lane qf-keyarea): the areas' own shares, the two keys under
//! them, what stays untouched, and the saved file.
use super::*;
use crate::{
    Adjustments, Backdrop, DisplayRegionRequest, ExportFormat, ExportSettings, ImageOrigin,
    LinearImage, Neighbourhood, RegionAdjustment, SourceRange, export_image, measure_ground_key,
    seed_ground_key,
};
use std::sync::atomic::AtomicBool;

fn lasso() -> RegionShape {
    RegionShape::Polygon {
        points: vec![
            [0.21, 0.17],
            [0.52, 0.11],
            [0.83, 0.33],
            [0.61, 0.52],
            [0.74, 0.86],
            [0.33, 0.77],
            [0.12, 0.48],
        ],
    }
}

fn shapes() -> [RegionShape; 5] {
    [
        lasso(),
        RegionShape::Rectangle {
            min: [0.3, 0.2],
            max: [1.0, 0.7],
        },
        RegionShape::Ellipse {
            center: [0.45, 0.5],
            radius: [0.3, 0.2],
        },
        RegionShape::Stroke {
            points: vec![[0.2, 0.3], [0.7, 0.4], [0.6, 0.8]],
            radius: [0.05, 0.075],
        },
        // Along the photograph's left border and round its corner.
        RegionShape::Polygon {
            points: vec![[0.0, 0.2], [0.4, 0.3], [0.5, 0.8], [0.3, 1.0], [0.0, 1.0]],
        },
    ]
}

fn region(id: &str, shape: RegionShape) -> RegionAdjustment {
    RegionAdjustment {
        id: id.into(),
        name: id.into(),
        note: String::new(),
        shape,
        feather: 0.4,
        enabled: true,
        adjustments: Adjustments::default(),
        source_range: None,
    }
}

fn key(key: BackdropKey) -> Backdrop {
    Backdrop {
        threshold: if key == BackdropKey::Ground {
            0.002
        } else {
            0.004
        },
        softness: 1.0,
        key,
        enabled: true,
        pedestal: 0.0,
    }
}

fn recipe(backdrop: BackdropKey, areas: &[(&str, RegionShape, KeyChoice)]) -> DevelopmentRecipe {
    let mut recipe = DevelopmentRecipe {
        backdrop: Some(key(backdrop)),
        ..Default::default()
    };
    for (id, shape, choice) in areas {
        recipe.regions.push(region(id, shape.clone()));
        recipe.set_key_choice(id, Some(*choice));
    }
    recipe.validate().unwrap();
    recipe
}

/// A dark photograph the key takes nearly whole, with specks over its level
/// and a bright band.
fn dark(width: u32, height: u32) -> LinearImage {
    let mut pixels = Vec::with_capacity((width * height * 3) as usize);
    for y in 0..height {
        for x in 0..width {
            let v = if y > height * 9 / 10 {
                0.3
            } else if x % 97 == 13 && y % 89 == 41 {
                0.05
            } else {
                1e-4 * (1.0 + 0.5 * ((x * 7 + y * 13) % 11) as f32 / 11.0)
            };
            pixels.extend([v, v * 0.9, v * 1.2]);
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

fn staged(image: &LinearImage, recipe: &DevelopmentRecipe) -> Vec<f32> {
    Neighbourhood::new(image, recipe).region([0, 0, image.width, image.height])
}

fn bits(v: &[f32]) -> Vec<u32> {
    v.iter().map(|v| v.to_bits()).collect()
}

/// The share is 0 exactly outside the outline and more inside it, 1 in the
/// middle, and the same whether a run of pixels is decided at once or each
/// by itself, from any column.
#[test]
fn an_areas_share_ends_at_its_outline_and_is_whole_inside() {
    let size = [1903u32, 1271u32];
    for shape in shapes() {
        let area = Prepared::new(&shape, KeyChoice::Black, size);
        let areas = KeyAreas {
            areas: vec![Prepared::new(&shape, KeyChoice::Black, size)],
        };
        assert!((area.edge - 1903.0 * 64.0 / 9504.0).abs() < 1e-3);
        let (mut whole, mut partial) = (0usize, 0usize);
        for y in (0..size[1]).step_by(7) {
            for x0 in [0i64, 5, 321] {
                let mut row = vec![0.0f32; size[0] as usize - x0 as usize];
                areas.row(x0, i64::from(y), &mut row);
                for (i, m) in row.iter().enumerate() {
                    let x = x0 + i as i64;
                    let p = [x as f32 + 0.5, y as f32 + 0.5];
                    let alone = if area.bounds[0] <= x && x < area.bounds[2] {
                        area.share(p)
                    } else {
                        0.0
                    };
                    assert_eq!(m.to_bits(), alone.to_bits(), "{shape:?} at {p:?}");
                    let uv = [p[0] / size[0] as f32, p[1] / size[1] as f32];
                    // A pixel a rounding error from the line may go either way.
                    let sure = [-1e-6f32, 1e-6].map(|d| {
                        shape.contains([uv[0] + d, uv[1]]) == shape.contains([uv[0], uv[1] + d])
                    }) == [true; 2];
                    if sure {
                        assert_eq!(*m > 0.0, shape.contains(uv), "{shape:?} at {p:?}: {m}");
                    }
                    whole += usize::from(*m == 1.0);
                    partial += usize::from(*m > 0.0 && *m < 1.0);
                }
            }
        }
        assert!(whole > 3 * partial && partial > 100, "{whole} {partial}");
    }
}

/// An area drawn to the photograph's own border does not fade there, and
/// does at its other sides.
#[test]
fn an_area_does_not_fade_along_the_photographs_border() {
    let size = [1903u32, 1271u32];
    let at = |shape: &RegionShape, x: i64, y: i64| {
        let mut m = [0.0f32];
        KeyAreas {
            areas: vec![Prepared::new(shape, KeyChoice::Black, size)],
        }
        .row(x, y, &mut m);
        m[0]
    };
    let corner = &shapes()[4];
    for (x, y) in [(0, 700), (1, 700), (300, 1270), (0, 1270)] {
        assert_eq!(at(corner, x, y), 1.0, "{x} {y}");
    }
    let right = &shapes()[1];
    assert_eq!(at(right, 1902, 600), 1.0);
    assert!(at(right, 1700, 256) < 0.1 && at(right, 1700, 256) > 0.0);
    // The same outline a hair inside the border fades.
    let inset = RegionShape::Rectangle {
        min: [0.3, 0.2],
        max: [0.9999, 0.7],
    };
    assert!(at(&inset, 1902, 600) < 0.1);
    let all = RegionShape::Rectangle {
        min: [0.0; 2],
        max: [1.0; 2],
    };
    assert_eq!(at(&all, 0, 0), 1.0);
}

/// A small area is still whole in its middle: its edge narrows with it.
#[test]
fn a_small_areas_middle_is_whole() {
    let size = [9504u32, 6336u32];
    for (w, h) in [(40.0f32, 40.0f32), (100.0, 30.0), (24.0, 200.0)] {
        for ellipse in [false, true] {
            let r = [w * 0.5 / 9504.0, h * 0.5 / 6336.0];
            let shape = if ellipse {
                RegionShape::Ellipse {
                    center: [0.5; 2],
                    radius: r,
                }
            } else {
                RegionShape::Rectangle {
                    min: [0.5 - r[0], 0.5 - r[1]],
                    max: [0.5 + r[0], 0.5 + r[1]],
                }
            };
            let area = Prepared::new(&shape, KeyChoice::Keep, size);
            assert!(area.edge >= 4.0 && area.edge < 64.0, "{}", area.edge);
            assert_eq!(area.share([4752.0, 3168.0]), 1.0, "{w} x {h} {ellipse}");
        }
    }
}

/// The edge belongs to the photograph, not to the raster: the half-size
/// preview's share is the mean of the full size's four pixels within 0.01
/// and never off by more than the slope over one pixel. An edge fixed in
/// pixels fails by far.
#[test]
fn a_half_size_preview_has_the_exports_share() {
    let shares = |shape: &RegionShape, w: u32, h: u32| -> Vec<f32> {
        let areas = KeyAreas {
            areas: vec![Prepared::new(shape, KeyChoice::Black, [w, h])],
        };
        let mut all = vec![0.0f32; (w * h) as usize];
        for (y, row) in all.chunks_mut(w as usize).enumerate() {
            areas.row(0, y as i64, row);
        }
        all
    };
    let (w, h) = (2376u32, 1584u32);
    for shape in shapes() {
        let full = shares(&shape, w, h);
        let half = shares(&shape, w / 2, h / 2);
        let mut worst = 0.0f32;
        let mut sum = 0.0f64;
        let mut edge = 0usize;
        for (i, m) in half.iter().enumerate() {
            let (x, y) = (i % (w as usize / 2) * 2, i / (w as usize / 2) * 2);
            let mean = [(0, 0), (1, 0), (0, 1), (1, 1)]
                .iter()
                .map(|(dx, dy)| full[(y + dy) * w as usize + x + dx])
                .sum::<f32>()
                * 0.25;
            let off = (m - mean).abs();
            worst = worst.max(off);
            if *m > 0.0 && *m < 1.0 {
                sum += f64::from(off);
                edge += 1;
            }
        }
        // One full-size pixel is 1/16 of the edge here, slope 1.5.
        assert!(worst < 0.1, "{shape:?}: {worst}");
        assert!(
            sum / (edge as f64) < 0.01,
            "{shape:?}: {}",
            sum / edge as f64
        );
    }
}

/// Keep gives the photograph's own samples back, Black is exact black, and
/// not one pixel outside changes, under both black keys; where they overlap
/// Black wins. On this ground every pixel of an area changes, so an area
/// ignored or drawn a pixel aside fails.
#[test]
fn keep_and_black_act_inside_their_outline_alone() {
    let image = dark(960, 640);
    let hole = RegionShape::Ellipse {
        center: [0.4, 0.45],
        radius: [0.08, 0.1],
    };
    for backdrop in [BackdropKey::Ground, BackdropKey::Dark] {
        let today = staged(&image, &recipe(backdrop, &[]));
        let none = recipe(backdrop, &[]);
        assert!(!today.iter().all(|v| *v == 0.0));
        // Keep, and Black drawn before it in the list.
        let kept = staged(
            &image,
            &recipe(backdrop, &[("a", lasso(), KeyChoice::Keep)]),
        );
        let both = recipe(
            backdrop,
            &[
                ("hole", hole.clone(), KeyChoice::Black),
                ("a", lasso(), KeyChoice::Keep),
            ],
        );
        let holed = staged(&image, &both);
        let (mut inside, mut whole, mut black) = (0usize, 0usize, 0usize);
        for i in 0..(image.width * image.height) as usize {
            let (_, uv) = image.raw_uv(i);
            let at = |v: &[f32]| [v[i * 3], v[i * 3 + 1], v[i * 3 + 2]].map(f32::to_bits);
            if !lasso().contains(uv) {
                assert_eq!(at(&kept), at(&today), "{backdrop:?}: outside at {uv:?}");
                if !hole.contains(uv) {
                    assert_eq!(at(&holed), at(&today));
                }
                continue;
            }
            inside += 1;
            if at(&today) == [0; 3] {
                assert_ne!(at(&kept), at(&today), "{backdrop:?}: kept at {uv:?}");
            }
            whole += usize::from(at(&kept) == at(&image.pixels));
            if hole.weight(uv, 0.5) >= 1.0 {
                black += 1;
                assert_eq!(at(&holed), [0; 3], "{backdrop:?}: Black wins at {uv:?}");
            }
        }
        assert!(
            whole * 10 > inside * 8 && black > 3000,
            "{whole} of {inside}, {black}"
        );
        // A region that is hidden, gone, or without a choice does nothing.
        let mut hidden = recipe(backdrop, &[("a", lasso(), KeyChoice::Keep)]);
        hidden.regions[0].enabled = false;
        let mut gone = none.clone();
        gone.set_key_choice("a", Some(KeyChoice::Keep));
        let mut plain = none.clone();
        plain.regions.push(region("a", lasso()));
        for quiet in [hidden, gone, plain] {
            assert_eq!(bits(&staged(&image, &quiet)), bits(&today));
        }
    }
    // The light key has no areas: the choice is not offered there.
    let light = |areas: &[(&str, RegionShape, KeyChoice)]| {
        let mut r = recipe(BackdropKey::Light, areas);
        r.backdrop.as_mut().unwrap().threshold = 0.05;
        bits(&staged(&image, &r))
    };
    assert_eq!(light(&[("a", lasso(), KeyChoice::Black)]), light(&[]));
}

/// A rectangle of the stage equals the same pixels of the whole, so every
/// renderer shows the area where the export has it.
#[test]
fn the_views_and_the_export_show_the_same_area() {
    let image = dark(700, 460);
    for backdrop in [BackdropKey::Ground, BackdropKey::Dark] {
        let recipe = recipe(
            backdrop,
            &[
                ("a", lasso(), KeyChoice::Keep),
                (
                    "b",
                    RegionShape::Rectangle {
                        min: [0.0, 0.85],
                        max: [0.5, 1.0],
                    },
                    KeyChoice::Black,
                ),
            ],
        );
        let whole = staged(&image, &recipe);
        let [x0, y0, x1, y1] = [131u32, 77, 467, 411];
        let part = Neighbourhood::new(&image, &recipe).region([x0, y0, x1, y1]);
        for y in y0..y1 {
            let w = ((x1 - x0) * 3) as usize;
            let a = &part[(y - y0) as usize * w..][..w];
            let b = &whole[((y * 700 + x0) * 3) as usize..][..w];
            assert_eq!(bits(a), bits(b), "row {y}");
        }
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("a.png");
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
                    max: [700, 460],
                    stride: 1,
                },
                &AtomicBool::new(false),
            )
            .unwrap();
        let sampled = image
            .render_region_sdr8(&recipe, [0.0; 2], [1.0; 2], 700)
            .unwrap()
            .2;
        for (i, p) in exported.pixels().enumerate() {
            for c in 0..3 {
                let e = ((u32::from(p[c]) + 128) / 257) as i32;
                assert!((e - i32::from(region.rgb[i * 3 + c])).abs() <= 1);
                assert!((e - i32::from(sampled[i * 3 + c])).abs() <= 1);
            }
        }
    }
}

/// The key is measured from the master alone: neither the opening's seed nor
/// a new measurement reads an area.
#[test]
fn measuring_the_ground_key_reads_no_area() {
    let image = dark(1200, 800);
    let mut with = recipe(BackdropKey::Ground, &[("a", lasso(), KeyChoice::Keep)]);
    let measured = measure_ground_key(&image).expect("a key").backdrop;
    with.backdrop = None;
    let seeded = seed_ground_key(&image, with.clone(), true);
    assert_eq!(seeded.backdrop, Some(measured));
    assert_eq!(seeded.key_areas, with.key_areas, "and it leaves them");
    // The measurement would fail to see it: under the area the stage's
    // picture is another one.
    let mut none = seeded.clone();
    none.key_areas.clear();
    assert_ne!(bits(&staged(&image, &seeded)), bits(&staged(&image, &none)));
}

/// The recipe file never names an area (every older build refuses a field it
/// does not know), and a region's removal takes its choice with it.
#[test]
fn the_recipe_file_never_holds_an_area() {
    let mut with = recipe(BackdropKey::Ground, &[("a", lasso(), KeyChoice::Keep)]);
    let mut plain = with.clone();
    plain.key_areas.clear();
    assert_eq!(
        serde_json::to_vec(&with).unwrap(),
        serde_json::to_vec(&plain).unwrap()
    );
    assert!(with.without_neighbourhood().key_areas.is_empty());
    with.set_key_choice("a", Some(KeyChoice::Black));
    assert_eq!(with.key_choice("a"), Some(KeyChoice::Black));
    assert_eq!(with.key_areas.len(), 1);
    with.remove_region("a").unwrap();
    assert!(with.key_areas.is_empty());
    // A hidden repair the master holds is exported for its pixels alone.
    let mut baked = plain.clone();
    baked.regions[0].source_range = Some(SourceRange { first: 0, last: 1 });
    let mut hidden = baked.clone();
    hidden.set_key_choice("a", Some(KeyChoice::Black));
    let shown = hidden.with_baked_repairs(Some(&baked));
    assert_eq!(shown.key_choice("a"), Some(KeyChoice::Black));
    hidden.regions[0].enabled = false;
    let export = hidden.with_baked_repairs(Some(&baked));
    assert!(export.regions[0].enabled && export.key_areas.is_empty());
}

#[test]
fn the_file_keeps_a_later_builds_fields_and_refuses_its_format() {
    let edits = std::path::Path::new("c/result.strehl-edits.json");
    assert_eq!(
        key_areas_path(edits).file_name().unwrap(),
        "result.strehl-key-areas.json"
    );
    assert_eq!(
        key_areas_path(std::path::Path::new("c/0a.json"))
            .file_name()
            .unwrap(),
        "0a.key-areas"
    );
    let text =
        r#"{"format":1,"areas":[{"region":"a","choice":"keep","later":[1]}],"more":{"x":2}}"#;
    let file: KeyAreasFile = serde_json::from_str(text).unwrap();
    file.validate().unwrap();
    assert_eq!(file.areas[0].choice, KeyChoice::Keep);
    assert_eq!(
        serde_json::to_value(&file).unwrap(),
        serde_json::from_str::<serde_json::Value>(text).unwrap()
    );
    let mut later = file.clone();
    later.format = 2;
    assert!(later.validate().is_err());
    let twice = KeyAreasFile::new(vec![KeyArea::new("a", KeyChoice::Keep); 2]);
    assert!(twice.validate().is_err());
}

/// A TIFF that embeds its recipe says the areas beside it.
#[test]
fn an_embedded_recipe_is_followed_by_the_areas() {
    let image = dark(96, 64);
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("a.tif");
    let recipe = recipe(BackdropKey::Dark, &[("a", lasso(), KeyChoice::Keep)]);
    export_image(
        &path,
        &image,
        &recipe,
        &ExportSettings {
            format: ExportFormat::Tiff,
            hdr: false,
            embed_recipe: true,
            color_space: crate::OutputColorSpace::Srgb,
            ..Default::default()
        },
        &AtomicBool::new(false),
    )
    .unwrap();
    let bytes = std::fs::read(&path).unwrap();
    let want = br#"Strehl Key areas: [{"region":"a","choice":"keep"}]"#;
    assert!(bytes.windows(want.len()).any(|w| w == want));
}

/// A long ellipse's edge is as wide at its flat side as at its end.
#[test]
fn a_long_ellipses_edge_is_measured_square_to_its_outline() {
    let size = [9504u32, 6336u32];
    let shape = RegionShape::Ellipse {
        center: [0.5, 0.5],
        radius: [0.4, 0.05],
    };
    let area = Prepared::new(&shape, KeyChoice::Keep, size);
    assert_eq!(area.edge, 64.0);
    for deep in [8.0f32, 24.0, 40.0, 56.0] {
        let wanted = crate::recipe::feathered_weight(deep, 64.0);
        let side = area.share([4752.0, 3168.0 - 316.8 + deep]);
        let end = area.share([4752.0 - 3801.6 + deep, 3168.0]);
        assert!((side - wanted).abs() < 1e-3, "{deep}: {side} {wanted}");
        assert!((end - wanted).abs() < 1e-3, "{deep}: {end} {wanted}");
    }
}

/// A choice belongs to the outline it was given to. A region that has its
/// name and not its outline gets nothing, and it is said which one; edits to
/// the region that leave its outline alone do not matter.
#[test]
fn a_choice_does_not_pass_to_another_region_of_the_same_name() {
    let mut whole = DevelopmentRecipe::default();
    for (i, shape) in shapes().into_iter().enumerate() {
        whole.regions.push(region(&format!("r{i}"), shape));
        whole.set_key_choice(&format!("r{i}"), Some(KeyChoice::Keep));
    }
    whole.set_key_choice("gone", Some(KeyChoice::Black));
    let text = serde_json::to_string(&KeyAreasFile::of(&whole)).unwrap();
    let read = || serde_json::from_str::<KeyAreasFile>(&text).unwrap();
    assert_eq!(
        read().areas.len(),
        5,
        "a choice without its region stays out"
    );
    whole.prune_key_areas();
    let bare = DevelopmentRecipe {
        key_areas: Vec::new(),
        ..whole.clone()
    };
    // Through the edits file's own text, with everything else changed.
    let mut same: DevelopmentRecipe =
        serde_json::from_str(&serde_json::to_string(&bare).unwrap()).unwrap();
    same.regions.reverse();
    for region in &mut same.regions {
        region.name.push('!');
        region.feather = 0.9;
        region.adjustments.exposure = 1.0;
    }
    assert_eq!(read().give(&mut same), []);
    assert_eq!(same.key_areas, whole.key_areas);
    // Each kind of outline, changed by its smallest step in any one number.
    for i in 0..5 {
        let numbers = |shape: &RegionShape| match shape {
            RegionShape::Polygon { points } => points.len() * 2,
            RegionShape::Stroke { points, .. } => points.len() * 2 + 2,
            _ => 4,
        };
        for n in 0..numbers(&bare.regions[i].shape) {
            let mut other = bare.clone();
            let shape = &mut other.regions[i].shape;
            let mut values: Vec<&mut f32> = match shape {
                RegionShape::Ellipse { center, radius } => {
                    center.iter_mut().chain(radius).collect()
                }
                RegionShape::Rectangle { min, max } => min.iter_mut().chain(max).collect(),
                RegionShape::Polygon { points } => points.iter_mut().flatten().collect(),
                RegionShape::Stroke { points, radius } => {
                    points.iter_mut().flatten().chain(radius).collect()
                }
            };
            *values[n] = values[n].next_up();
            assert_eq!(
                read().give(&mut other),
                [(KeyChoice::Keep, format!("r{i}"))],
                "{i} {n}"
            );
            assert_eq!(other.key_choice(&format!("r{i}")), None);
            assert_eq!(other.key_areas.len(), 4, "the others stay");
        }
    }
    // Written by hand, without an outline: by its name.
    let mut by_hand = bare.clone();
    let file = KeyAreasFile::new(vec![KeyArea::new("r0", KeyChoice::Black)]);
    assert_eq!(file.give(&mut by_hand), []);
    assert_eq!(by_hand.key_choice("r0"), Some(KeyChoice::Black));
}

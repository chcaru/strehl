//! Plates: frames past the photograph and quarter turns, through the export.
use std::{path::Path, sync::atomic::AtomicBool};
use strehl_edit::*;
use tiff::decoder::Decoder;

fn textured(width: u32, height: u32) -> LinearImage {
    let mut pixels = Vec::with_capacity((width * height * 3) as usize);
    for y in 0..height {
        for x in 0..width {
            let (x, y) = (x as f32, y as f32);
            pixels.extend([
                0.05 + 0.4 * ((x * 0.37).sin() * (y * 0.21).cos()).abs(),
                0.02 + 0.3 * ((x + 2.0 * y) * 0.11).sin().abs(),
                0.04 + 0.001 * x,
            ]);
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

fn tiff_settings() -> ExportSettings {
    ExportSettings {
        format: ExportFormat::Tiff,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        ..Default::default()
    }
}

struct Picture {
    size: [u32; 2],
    rgb: Vec<u16>,
}

impl Picture {
    fn at(&self, x: u32, y: u32) -> [u16; 3] {
        let i = ((y * self.size[0] + x) * 3) as usize;
        [self.rgb[i], self.rgb[i + 1], self.rgb[i + 2]]
    }
}

fn export(
    dir: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
) -> anyhow::Result<(ExportReport, Picture)> {
    let path = dir.join("out.tiff");
    let _ = std::fs::remove_file(&path);
    let report = export_image(&path, image, recipe, settings, &AtomicBool::new(false))?;
    let mut decoder = Decoder::new(std::fs::File::open(&path)?)?;
    let (w, h) = decoder.dimensions()?;
    let tiff::decoder::DecodingResult::U16(rgb) = decoder.read_image()? else {
        panic!("16-bit TIFF expected")
    };
    Ok((report, Picture { size: [w, h], rgb }))
}

/// A look with everything that acts after the frame: exposure, a feathered
/// region and Adaptive.
fn look(image: &LinearImage) -> DevelopmentRecipe {
    let mut recipe = DevelopmentRecipe::default();
    recipe.global.exposure = 0.8;
    recipe.global.contrast = 0.2;
    recipe.regions.push(RegionAdjustment {
        id: "r".into(),
        name: "Region".into(),
        note: String::new(),
        enabled: true,
        shape: RegionShape::Ellipse {
            center: [0.9, 0.5],
            radius: [0.3, 0.4],
        },
        feather: 0.5,
        adjustments: Adjustments {
            exposure: 1.0,
            ..Default::default()
        },
        source_range: None,
    });
    let suggestion = analyze_adaptive(image, &recipe).unwrap();
    assert!(!suggestion.changes.is_empty(), "Adaptive must act here");
    suggestion.suggested
}

fn placed(x0: f64, y0: f64, x1: f64, y1: f64, photo: [u32; 2]) -> Plate {
    Plate::from_view(
        photo,
        [(x0 + x1) * 0.5, (y0 + y1) * 0.5],
        [x1 - x0, y1 - y0],
        0.0,
    )
}

#[test]
fn quarter_turns_move_samples_and_change_none() {
    let dir = tempfile::tempdir().unwrap();
    let image = textured(97, 61);
    let base = look(&image);
    let (_, plain) = export(dir.path(), &image, &base, &tiff_settings()).unwrap();
    for turns in 1..4u8 {
        let recipe = DevelopmentRecipe {
            plate: Some(Plate {
                turns,
                ..Plate::whole()
            }),
            ..base.clone()
        };
        let (report, turned) = export(dir.path(), &image, &recipe, &tiff_settings()).unwrap();
        assert_eq!(report.plate, recipe.plate);
        let [w, h] = turned.size;
        assert_eq!([w, h], if turns == 2 { [97, 61] } else { [61, 97] });
        for y in 0..h {
            for x in 0..w {
                let from = match turns {
                    1 => plain.at(y, 60 - x),
                    2 => plain.at(96 - x, 60 - y),
                    _ => plain.at(96 - y, x),
                };
                assert_eq!(turned.at(x, y), from, "{turns} turns at ({x},{y})");
            }
        }
    }
}

/// The owner's rule: what a frame adds in black never changes the animal.
/// One frame ends on the photograph's right and lower edges, the other goes
/// on past all four; both at full size, both halved, both sharpened, with a
/// look that acts everywhere. The photograph's pixels must be the same.
#[test]
fn black_added_past_the_edge_never_changes_a_pixel_of_the_photograph() {
    let dir = tempfile::tempdir().unwrap();
    let photo = [240, 160];
    let image = textured(240, 160);
    let base = look(&image);
    let framed = |plate| DevelopmentRecipe {
        plate: Some(plate),
        ..base.clone()
    };
    // The whole photograph as a plate, and the photograph in a wide black
    // surround. Halved, their pixel grids agree.
    let ends = placed(0.0, 0.0, 240.0, 160.0, photo);
    let wide = placed(-40.0, -60.0, 360.0, 260.0, photo);
    for filter in [
        None,
        Some(ResizeFilter::Lanczos3),
        Some(ResizeFilter::Mitchell),
    ] {
        for sharpen in [None, Some(OutputSharpening::default())] {
            let settings = |long: u32| ExportSettings {
                resize: filter.map(|filter| Resize {
                    long_edge: long / 2,
                    filter,
                }),
                sharpen,
                ..tiff_settings()
            };
            let (_, a) = export(dir.path(), &image, &framed(ends), &settings(240)).unwrap();
            let (_, b) = export(dir.path(), &image, &framed(wide), &settings(400)).unwrap();
            let k = if filter.is_some() { 2 } else { 1 };
            assert_eq!((a.size, b.size), ([240 / k, 160 / k], [400 / k, 320 / k]));
            let mut dark = 0;
            for y in 0..b.size[1] {
                for x in 0..b.size[0] {
                    let (px, py) = (x.wrapping_sub(40 / k), y.wrapping_sub(60 / k));
                    if px < a.size[0] && py < a.size[1] {
                        assert_eq!(
                            b.at(x, y),
                            a.at(px, py),
                            "{filter:?} {sharpen:?} at ({px},{py})"
                        );
                    } else {
                        assert_eq!(b.at(x, y), [0; 3], "added black at ({x},{y})");
                        dark += 1;
                    }
                }
            }
            assert_eq!(dark, b.size[0] * b.size[1] - a.size[0] * a.size[1]);
        }
    }
}

/// The same for a tilted frame at full size: every pixel both frames show is
/// the same, whichever of them passes the edge.
#[test]
fn a_tilted_frame_past_the_edge_keeps_every_pixel_it_shares() {
    let dir = tempfile::tempdir().unwrap();
    let photo = [240, 160];
    let image = textured(240, 160);
    let base = look(&image);
    let framed = |size: [f64; 2]| DevelopmentRecipe {
        plate: Some(Plate::from_view(photo, [120.0, 80.0], size, 97.0)),
        ..base.clone()
    };
    let small = framed([130.0, 210.0]);
    assert!(small.plate.unwrap().inside(240, 160));
    let (_, a) = export(dir.path(), &image, &small, &tiff_settings()).unwrap();
    let wide = framed([250.0, 330.0]);
    let (_, b) = export(dir.path(), &image, &wide, &tiff_settings()).unwrap();
    for y in 0..210 {
        for x in 0..130 {
            assert_eq!(a.at(x, y), b.at(x + 60, y + 60), "at ({x},{y})");
        }
    }
    assert_eq!(b.at(0, 0), [0; 3]);
}

/// The added black is the ground key's black, at a look that lifts blacks as
/// far as they go.
#[test]
fn the_added_black_is_the_ground_keys_black() {
    let dir = tempfile::tempdir().unwrap();
    let mut image = textured(240, 160);
    for (i, p) in image.pixels.chunks_mut(3).enumerate() {
        if i % 240 < 80 {
            p.fill(1e-5);
        }
    }
    let mut recipe = DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 1e-3,
            softness: 1.0,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.0,
        }),
        plate: Some(placed(-60.0, 0.0, 240.0, 160.0, [240, 160])),
        ..Default::default()
    };
    recipe.global.exposure = 3.0;
    recipe.global.shadows = 1.0;
    recipe.global.blacks = 1.0;
    recipe.validate().unwrap();
    let (_, out) = export(dir.path(), &image, &recipe, &tiff_settings()).unwrap();
    // Added, then keyed ground: one value.
    assert_eq!(out.at(10, 80), out.at(100, 80));
    assert_eq!(out.at(59, 80), out.at(60, 80));
    assert!(out.at(250, 80)[0] > 1000, "the subject is lit");
}

#[test]
fn coverage_calls_the_added_black_opaque_and_an_absurd_frame_is_refused() {
    let dir = tempfile::tempdir().unwrap();
    let image = textured(60, 40);
    let mask = vec![0u8; 60 * 40];
    let mut recipe = DevelopmentRecipe {
        plate: Some(placed(-10.0, 0.0, 60.0, 40.0, [60, 40])),
        ..Default::default()
    };
    let path = dir.path().join("a.png");
    export_image_with(
        &path,
        &image,
        &recipe,
        &ExportSettings {
            format: ExportFormat::Png,
            ..tiff_settings()
        },
        &ExportExtras {
            coverage: Some(&mask),
            ..Default::default()
        },
        &AtomicBool::new(false),
    )
    .unwrap();
    let out = image::open(&path).unwrap().to_rgba16();
    assert_eq!(out.dimensions(), (70, 40));
    assert_eq!(out.get_pixel(9, 20).0, [0, 0, 0, u16::MAX]);
    assert_eq!(out.get_pixel(10, 20).0[3], 0);
    recipe.plate = Some(placed(-100.0, 0.0, 600.0, 400.0, [60, 40]));
    assert!(export(dir.path(), &image, &recipe, &tiff_settings()).is_err());
}

/// A plate that a crop could express gives the crop's pixels.
#[test]
fn a_plate_equals_the_crop_of_the_same_frame() {
    let dir = tempfile::tempdir().unwrap();
    let image = textured(240, 160);
    for angle_deg in [0.0, 6.5] {
        let crop = Crop {
            min: [0.25, 0.25],
            max: [0.75, 0.75],
            angle_deg,
        };
        let mut recipe = look(&image);
        recipe.crop = Some(crop);
        let (_, a) = export(dir.path(), &image, &recipe, &tiff_settings()).unwrap();
        recipe.plate = Some(Plate::from_crop(&crop));
        recipe.crop = None;
        let (_, b) = export(dir.path(), &image, &recipe, &tiff_settings()).unwrap();
        assert_eq!((a.size, a.rgb == b.rgb), (b.size, true), "{angle_deg}");
    }
}

/// A tilted edge is not a staircase: across its last pixel the photograph
/// fades into the added black by the share of the pixel it covers.
#[test]
fn a_tilted_edge_fades_into_the_added_black_across_one_pixel() {
    let dir = tempfile::tempdir().unwrap();
    let photo = [240, 160];
    let mut image = textured(240, 160);
    image.pixels.fill(0.25);
    let plate = Plate::from_view(photo, [120.0, 80.0], [300.0, 240.0], 10.0);
    let recipe = DevelopmentRecipe {
        plate: Some(plate),
        ..Default::default()
    };
    let (_, out) = export(dir.path(), &image, &recipe, &tiff_settings()).unwrap();
    let linear = |code: u16| {
        let v = f64::from(code) / 65535.0;
        if v <= 0.04045 {
            v / 12.92
        } else {
            ((v + 0.055) / 1.055).powf(2.4)
        }
    };
    let full = linear(out.at(150, 120)[1]);
    assert!(full > 0.05);
    let mut seen = 0;
    for y in 0..out.size[1] {
        for x in 0..out.size[0] {
            let d = [
                f64::from(x) + 0.5 - f64::from(out.size[0]) * 0.5,
                f64::from(y) + 0.5 - f64::from(out.size[1]) * 0.5,
            ];
            let d = plate.to_photo(d);
            let p = [120.0 + d[0], 80.0 + d[1]];
            let covered = (0..2)
                .map(|i| p[i].min(f64::from(photo[i]) - p[i]) + 0.5)
                .fold(1.0f64, f64::min);
            let share = linear(out.at(x, y)[1]) / full;
            assert!(
                (share - covered.max(0.0)).abs() < 0.01,
                "at ({x},{y}): {share:.3}, covered {covered:.3}"
            );
            seen += usize::from(covered > 0.1 && covered < 0.9);
        }
    }
    assert!(seen > 300, "{seen} pixels lie on the edge");
}

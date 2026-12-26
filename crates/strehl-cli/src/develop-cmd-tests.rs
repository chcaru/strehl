//! `develop`'s export steps (hunt log Q53): without them the bytes of before;
//! with them the export the desktop's batch makes from the same inputs.
use super::*;
use clap::Parser;
use strehl_edit::{DisplayBaseline, ImageOrigin, LinearImage, export_image, save_linear_tiff};

#[derive(Parser)]
struct Cli {
    #[command(flatten)]
    args: DevelopArgs,
}

fn parse(words: &[&str]) -> std::result::Result<DevelopArgs, clap::Error> {
    Cli::try_parse_from(std::iter::once("develop").chain(words.iter().copied())).map(|c| c.args)
}

struct Dir(PathBuf);
impl Dir {
    fn new(name: &str) -> Self {
        let dir = std::env::temp_dir().join(format!(
            "strehl-develop-{name}-{}-{:?}",
            std::process::id(),
            std::thread::current().id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        Self(dir)
    }
    fn path(&self, name: &str) -> PathBuf {
        self.0.join(name)
    }
    fn text(&self, name: &str) -> String {
        self.path(name).to_string_lossy().into_owned()
    }
}
impl Drop for Dir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

/// A dark, slightly noisy ground with a lit, textured subject in the middle
/// and a few glints: enough ground for the key to be measured.
fn master(width: u32, height: u32) -> LinearImage {
    let (w, h) = (width as usize, height as usize);
    let mut pixels = vec![0.0f32; w * h * 3];
    for y in 0..h {
        for x in 0..w {
            let i = (y * w + x) * 3;
            let n = ((x * 7919 + y * 104_729) % 97) as f32 / 97.0;
            let ground = 0.0004 + 0.0002 * n;
            let inside = (w / 3..2 * w / 3).contains(&x) && (h / 3..2 * h / 3).contains(&y);
            let t = (x as f32 * 0.37).sin().abs() * (y as f32 * 0.21).cos().abs();
            let v = if inside {
                [0.05 + 0.5 * t, 0.08 + 0.4 * t, 0.02 + 0.2 * t]
            } else {
                [ground; 3]
            };
            pixels[i..i + 3].copy_from_slice(&v);
            if inside && (x + 3 * y) % 23 == 0 {
                pixels[i..i + 3].copy_from_slice(&[4.0, 3.5, 2.0]);
            }
        }
    }
    LinearImage {
        width,
        height,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(DisplayBaseline {
            black: 0.0,
            white: 1.0,
            contrast: 0.3,
            exposure_gain: 1.0,
            shoulder: Some(0.8),
        }),
        baked_recipe: None,
    }
}

const PRESETS: &str = r#"{
  "version": 1,
  "presets": [
    {"id": "00000000000000000000000000000001", "name": "Web", "enabled": true,
     "output": {"kind": "image", "settings": {"format": "png", "color_space": "srgb", "hdr": false,
       "quality": 100, "speed": 6, "resize": {"long_edge": 200, "filter": "mitchell"},
       "sharpen": {"amount": 0.5, "radius_px": 0.8, "threshold": 0.016}},
       "copyright": true, "description": false}},
    {"id": "00000000000000000000000000000004", "name": "Archive", "enabled": false,
     "output": {"kind": "archive"}}
  ],
  "template": "{subject}-{view}-{preset}",
  "destinations": {}
}"#;

fn setup(name: &str) -> (Dir, LinearImage) {
    let dir = Dir::new(name);
    let image = master(384, 288);
    save_linear_tiff(&dir.path("master.tiff"), &image).unwrap();
    std::fs::write(dir.path("export-presets.json"), PRESETS).unwrap();
    (dir, image)
}

fn develop(dir: &Dir, out: &str, extra: &[&str]) -> Vec<u8> {
    let (input, out_path) = (dir.text("master.tiff"), dir.text(out));
    let mut words = vec![input.as_str(), "--out", out_path.as_str()];
    words.extend_from_slice(extra);
    run(&parse(&words).unwrap()).unwrap();
    std::fs::read(dir.path(out)).unwrap()
}

/// The command as it was before Q53: these settings, `export_image`.
fn before(dir: &Dir, out: &str, image: &LinearImage, format: ExportFormat) -> Vec<u8> {
    let recipe = DevelopmentRecipe::default();
    let settings = ExportSettings {
        format,
        hdr: false,
        gain_map: false,
        color_space: OutputColorSpace::Srgb,
        quality: recipe.hdr.quality,
        speed: recipe.hdr.speed,
        embed_recipe: format == ExportFormat::Tiff,
        ..Default::default()
    };
    export_image(
        &dir.path(out),
        image,
        &recipe,
        &settings,
        &AtomicBool::new(false),
    )
    .unwrap();
    std::fs::read(dir.path(out)).unwrap()
}

#[test]
fn without_the_new_options_the_bytes_are_those_of_before() {
    let (dir, _) = setup("same");
    let image = load_tiff(&dir.path("master.tiff")).unwrap();
    for (ext, format) in [("png", ExportFormat::Png), ("tiff", ExportFormat::Tiff)] {
        let now = develop(&dir, &format!("now.{ext}"), &[]);
        let then = before(&dir, &format!("then.{ext}"), &image, format);
        assert_eq!(now, then, "{ext}");
    }
}

#[test]
fn a_preset_gives_the_desktops_resolved_settings() {
    let (dir, image) = setup("preset");
    let presets = dir.text("export-presets.json");
    let got = develop(
        &dir,
        "web.png",
        &[
            "--export-presets",
            &presets,
            "--preset",
            "Web",
            "--artist",
            " A. Artist ",
            "--copyright",
            "(c) A. Artist",
            "--description",
            "not written: the preset's description switch is off",
            "--date-time",
            "2026-12-20T04:00:27",
            "--utc-offset-minutes",
            "-480",
        ],
    );
    // The desktop's batch: the preset resolved with the batch's text, then
    // `export_image_with` with the date (development-job.rs export_with).
    let preset: ImagePreset = serde_json::from_value(
        serde_json::from_str::<serde_json::Value>(PRESETS).unwrap()["presets"][0]["output"]
            .as_object()
            .map(|o| {
                let mut o = o.clone();
                o.remove("kind");
                serde_json::Value::Object(o)
            })
            .unwrap(),
    )
    .unwrap();
    let settings = preset
        .resolve(" A. Artist ", "(c) A. Artist", "anything")
        .unwrap();
    assert_eq!(settings.metadata.artist, "A. Artist");
    assert!(settings.metadata.description.is_empty());
    let extras = ExportExtras {
        date_time: Some(ExportDateTime {
            year: 2026,
            month: 12,
            day: 20,
            hour: 4,
            minute: 0,
            second: 27,
            utc_offset_minutes: -480,
        }),
        ..Default::default()
    };
    export_image_with(
        &dir.path("desktop.png"),
        &image,
        &DevelopmentRecipe::default(),
        &settings,
        &extras,
        &AtomicBool::new(false),
    )
    .unwrap();
    assert_eq!(got, std::fs::read(dir.path("desktop.png")).unwrap());
    // The PNG's IHDR: width and height, big-endian, at bytes 16 and 20.
    let be = |at: usize| u32::from_be_bytes(got[at..at + 4].try_into().unwrap());
    assert_eq!((be(16), be(20)), (200, 150));

    // The failing input: another sharpening amount is another file.
    let other = develop(
        &dir,
        "web-sharper.png",
        &[
            "--export-presets",
            &presets,
            "--preset",
            "Web",
            "--artist",
            " A. Artist ",
            "--copyright",
            "(c) A. Artist",
            "--date-time",
            "2026-12-20T04:00:27",
            "--utc-offset-minutes",
            "-480",
            "--sharpen-amount",
            "1.0",
        ],
    );
    assert_ne!(got, other);
}

#[test]
fn a_preset_refuses_another_format_and_an_archive() {
    let (dir, _) = setup("refuse");
    let presets = dir.text("export-presets.json");
    let (input, out) = (dir.text("master.tiff"), dir.text("web.avif"));
    let args = parse(&[
        &input,
        "--out",
        &out,
        "--export-presets",
        &presets,
        "--preset",
        "Web",
    ])
    .unwrap();
    assert!(run(&args).is_err());
    let out = dir.text("archive.tiff");
    let args = parse(&[
        &input,
        "--out",
        &out,
        "--export-presets",
        &presets,
        "--preset",
        "Archive",
    ])
    .unwrap();
    assert!(run(&args).is_err());
    // A preset fixes the codec settings.
    assert!(
        parse(&[
            &input,
            "--out",
            &out,
            "--export-presets",
            &presets,
            "--preset",
            "Web",
            "--hdr"
        ])
        .is_err()
    );
}

#[test]
fn resize_and_sharpening_options_change_only_what_they_name() {
    let (dir, image) = setup("steps");
    let got = develop(
        &dir,
        "small.png",
        &["--long-edge", "120", "--sharpen-amount", "0.7"],
    );
    let settings = ExportSettings {
        format: ExportFormat::Png,
        hdr: false,
        color_space: OutputColorSpace::Srgb,
        quality: DevelopmentRecipe::default().hdr.quality,
        speed: DevelopmentRecipe::default().hdr.speed,
        resize: Some(Resize {
            long_edge: 120,
            filter: ResizeFilter::Mitchell,
        }),
        sharpen: Some(OutputSharpening {
            amount: 0.7,
            ..OutputSharpening::default()
        }),
        ..Default::default()
    };
    export_image_with(
        &dir.path("want.png"),
        &image,
        &DevelopmentRecipe::default(),
        &settings,
        &ExportExtras::default(),
        &AtomicBool::new(false),
    )
    .unwrap();
    assert_eq!(got, std::fs::read(dir.path("want.png")).unwrap());
    let (input, out) = (dir.text("master.tiff"), dir.text("x.png"));
    let args = parse(&[&input, "--out", &out, "--resize-filter", "lanczos3"]).unwrap();
    assert!(run(&args).is_err(), "a filter without a resize is refused");
}

#[test]
fn the_ground_key_is_seeded_as_the_desktop_seeds_it() {
    let (dir, image) = setup("seed");
    let seeded = seed_ground_key(&image, DevelopmentRecipe::default(), true);
    assert!(
        seeded.backdrop.is_some() && seeded.ground_key_seeded,
        "the plant has a ground to key"
    );
    let got = develop(&dir, "seeded.png", &["--seed-ground-key"]);
    export_image_with(
        &dir.path("want.png"),
        &image,
        &seeded,
        &ExportSettings {
            format: ExportFormat::Png,
            hdr: false,
            color_space: OutputColorSpace::Srgb,
            quality: seeded.hdr.quality,
            speed: seeded.hdr.speed,
            ..Default::default()
        },
        &ExportExtras::default(),
        &AtomicBool::new(false),
    )
    .unwrap();
    assert_eq!(got, std::fs::read(dir.path("want.png")).unwrap());
    // Control: the key changes the picture.
    assert_ne!(got, develop(&dir, "plain.png", &[]));
    // A recipe whose seeded key was removed is not seeded again.
    let removed = DevelopmentRecipe {
        ground_key_seeded: true,
        ..DevelopmentRecipe::default()
    };
    std::fs::write(
        dir.path("removed.json"),
        serde_json::to_vec(&removed).unwrap(),
    )
    .unwrap();
    let recipe = dir.text("removed.json");
    assert_eq!(
        develop(
            &dir,
            "removed.png",
            &["--seed-ground-key", "--recipe", &recipe]
        ),
        develop(&dir, "removed-plain.png", &["--recipe", &recipe])
    );
}

#[test]
fn side_files_apply_relief_beside_the_recipe() {
    let (dir, _) = setup("side");
    let recipe = dir.path("result.strehl-edits.json");
    std::fs::write(
        &recipe,
        serde_json::to_vec(&DevelopmentRecipe::default()).unwrap(),
    )
    .unwrap();
    let file = strehl_edit::ReliefFile::new(1.0);
    std::fs::write(
        strehl_edit::relief_path(&recipe),
        serde_json::to_vec(&file).unwrap(),
    )
    .unwrap();
    let recipe = recipe.to_string_lossy().into_owned();
    let with = develop(&dir, "side.png", &["--recipe", &recipe, "--side-files"]);
    let explicit = develop(
        &dir,
        "explicit.png",
        &["--recipe", &recipe, "--relief", "1"],
    );
    assert_eq!(with, explicit);
    assert_ne!(
        with,
        develop(
            &dir,
            "none.png",
            &["--recipe", &recipe, "--without-side-files"]
        )
    );
    let (input, out) = (dir.text("master.tiff"), dir.text("y.png"));
    assert!(
        parse(&[
            &input,
            "--out",
            &out,
            "--recipe",
            &recipe,
            "--side-files",
            "--relief",
            "1"
        ])
        .is_err()
    );
}

/// A plate beside the recipe (lane qf-plate): refused without a choice, applied
/// with `--side-files` as the library applies it, left out on purpose.
#[test]
fn side_files_apply_the_plate_beside_the_recipe() {
    let (dir, image) = setup("plate");
    let recipe = dir.path("result.strehl-edits.json");
    std::fs::write(
        &recipe,
        serde_json::to_vec(&DevelopmentRecipe::default()).unwrap(),
    )
    .unwrap();
    let photo = [image.width, image.height];
    let plate = strehl_edit::Plate::from_view(
        photo,
        photo.map(|n| f64::from(n) * 0.5),
        [f64::from(photo[1]), f64::from(photo[0]) + 10.0],
        91.0,
    );
    let file = strehl_edit::plate_path(&recipe);
    std::fs::write(
        &file,
        serde_json::to_vec(&strehl_edit::PlateFile::new(plate)).unwrap(),
    )
    .unwrap();
    let recipe = recipe.to_string_lossy().into_owned();
    let (input, out) = (dir.text("master.tiff"), dir.text("silent.png"));
    let refused = run(&parse(&[&input, "--out", &out, "--recipe", &recipe]).unwrap())
        .expect_err("a plate left out without a word");
    assert!(format!("{refused:#}").contains("the plate"), "{refused:#}");
    let with = develop(&dir, "with.png", &["--recipe", &recipe, "--side-files"]);
    let direct = dir.path("direct.png");
    strehl_edit::export_image(
        &direct,
        &image,
        &DevelopmentRecipe {
            plate: Some(plate),
            ..Default::default()
        },
        &ExportSettings {
            format: ExportFormat::Png,
            hdr: false,
            color_space: OutputColorSpace::Srgb,
            ..Default::default()
        },
        &AtomicBool::new(false),
    )
    .unwrap();
    assert_eq!(with, std::fs::read(&direct).unwrap());
    let without = develop(
        &dir,
        "without.png",
        &["--recipe", &recipe, "--without-side-files"],
    );
    assert_eq!(without, before(&dir, "then.png", &image, ExportFormat::Png));
    std::fs::write(&file, b"{\"format\":2}").unwrap();
    let out = dir.text("newer.png");
    assert!(
        run(&parse(&[&input, "--out", &out, "--recipe", &recipe, "--side-files"]).unwrap())
            .is_err()
    );
}

/// Key areas beside the recipe (lane qf-keyarea): refused without a choice,
/// applied with `--side-files` as the library applies them, left out on
/// purpose; a later build's format stops the command.
#[test]
fn side_files_apply_the_key_areas_beside_the_recipe() {
    use strehl_edit::{
        Backdrop, BackdropKey, KeyArea, KeyAreasFile, KeyChoice, RegionAdjustment, RegionShape,
    };
    let (dir, image) = setup("key-areas");
    let recipe = dir.path("result.strehl-edits.json");
    let plain = DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 0.5,
            softness: 1.0,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        }),
        regions: vec![RegionAdjustment {
            id: "skin".into(),
            name: "Skin".into(),
            note: String::new(),
            shape: RegionShape::Rectangle {
                min: [0.2, 0.2],
                max: [0.7, 0.8],
            },
            feather: 0.4,
            enabled: true,
            adjustments: Default::default(),
            source_range: None,
        }],
        ..Default::default()
    };
    std::fs::write(&recipe, serde_json::to_vec(&plain).unwrap()).unwrap();
    let file = strehl_edit::key_areas_path(&recipe);
    assert_eq!(file.file_name().unwrap(), "result.strehl-key-areas.json");
    // The second names a region that is gone: it does nothing.
    let areas = vec![
        KeyArea::new("skin", KeyChoice::Keep),
        KeyArea::new("gone", KeyChoice::Black),
    ];
    std::fs::write(
        &file,
        serde_json::to_vec(&KeyAreasFile::new(areas.clone())).unwrap(),
    )
    .unwrap();
    let recipe = recipe.to_string_lossy().into_owned();
    let (input, out) = (dir.text("master.tiff"), dir.text("silent.png"));
    let refused = run(&parse(&[&input, "--out", &out, "--recipe", &recipe]).unwrap())
        .expect_err("key areas left out without a word");
    assert!(
        format!("{refused:#}").contains("the key areas"),
        "{refused:#}"
    );
    let direct = |name: &str, key_areas: Vec<KeyArea>| {
        strehl_edit::export_image(
            &dir.path(name),
            &image,
            &DevelopmentRecipe {
                key_areas,
                ..plain.clone()
            },
            &ExportSettings {
                format: ExportFormat::Png,
                hdr: false,
                color_space: OutputColorSpace::Srgb,
                ..Default::default()
            },
            &AtomicBool::new(false),
        )
        .unwrap();
        std::fs::read(dir.path(name)).unwrap()
    };
    let with = develop(&dir, "with.png", &["--recipe", &recipe, "--side-files"]);
    assert_eq!(with, direct("direct.png", areas));
    let without = develop(
        &dir,
        "without.png",
        &["--recipe", &recipe, "--without-side-files"],
    );
    assert_eq!(without, direct("plain.png", Vec::new()));
    assert_ne!(with, without, "the area is seen");
    // Given to another outline under the same name: left out, and said.
    std::fs::write(
        &file,
        br#"{"format":1,"areas":[{"region":"skin","choice":"keep","outline":"00"}]}"#,
    )
    .unwrap();
    let another = develop(&dir, "another.png", &["--recipe", &recipe, "--side-files"]);
    assert_eq!(another, without);
    std::fs::write(&file, b"{\"format\":2,\"areas\":[]}").unwrap();
    let out = dir.text("newer.png");
    assert!(
        run(&parse(&[&input, "--out", &out, "--recipe", &recipe, "--side-files"]).unwrap())
            .is_err()
    );
}

/// The review of 2026-12-20: a dots' or Relief's file beside `--recipe` that
/// the options would leave out stops the command, unless it is left out on
/// purpose; nothing is written.
#[test]
fn side_files_left_out_silently_are_refused() {
    let (dir, image) = setup("left-out");
    let recipe = dir.path("result.strehl-edits.json");
    std::fs::write(
        &recipe,
        serde_json::to_vec(&DevelopmentRecipe::default()).unwrap(),
    )
    .unwrap();
    // Only the file's presence counts: the refusal comes before it is read.
    std::fs::write(strehl_edit::ground_spots_path(&recipe), b"not read").unwrap();
    let recipe = recipe.to_string_lossy().into_owned();
    let input = dir.text("master.tiff");
    let attempt = |out: &str, extra: &[&str]| {
        let out = dir.text(out);
        let mut words = vec![input.as_str(), "--out", out.as_str(), "--recipe", &recipe];
        words.extend_from_slice(extra);
        run(&parse(&words).unwrap())
    };
    let refused = attempt("dots.png", &[]).expect_err("dots left out without a word");
    assert!(
        format!("{refused:#}").contains("--side-files"),
        "the message names the way out: {refused:#}"
    );
    assert!(!dir.path("dots.png").exists());
    // Relief's value given by hand does not leave the dots out on purpose.
    assert!(attempt("dots-relief.png", &["--relief", "1"]).is_err());
    // Left out on purpose: the bytes of before.
    let kept = develop(
        &dir,
        "without.png",
        &["--recipe", &recipe, "--without-side-files"],
    );
    assert_eq!(
        kept,
        before(&dir, "then.png", &image, ExportFormat::Png),
        "leaving them out on purpose is the command of before"
    );
    // The two choices exclude each other.
    let out = dir.text("z.png");
    assert!(
        parse(&[
            &input,
            "--out",
            &out,
            "--recipe",
            &recipe,
            "--side-files",
            "--without-side-files"
        ])
        .is_err()
    );
    // Relief's file alone: `--relief` is a choice about it.
    std::fs::remove_file(strehl_edit::ground_spots_path(
        &dir.path("result.strehl-edits.json"),
    ))
    .unwrap();
    std::fs::write(
        strehl_edit::relief_path(&dir.path("result.strehl-edits.json")),
        serde_json::to_vec(&strehl_edit::ReliefFile::new(1.0)).unwrap(),
    )
    .unwrap();
    assert!(attempt("relief.png", &[]).is_err());
    attempt("relief-hand.png", &["--relief", "0.5"]).unwrap();
    // No side file: nothing to refuse.
    std::fs::remove_file(strehl_edit::relief_path(
        &dir.path("result.strehl-edits.json"),
    ))
    .unwrap();
    attempt("none.png", &[]).unwrap();
}

/// The desktop takes a preset's one-file gain map from its marks file only
/// (`gain-map-marks.rs` `apply_to_presets`); the presets file's own field is
/// never written and never decides. The command line reads no marks, so a
/// hand-written `"gain_map": true` gives the preset's plain HDR file.
#[test]
fn a_presets_own_gain_map_field_is_not_followed() {
    let (dir, _) = setup("gain-map");
    let preset = |gain_map: &str| {
        format!(
            r#"{{"version": 1, "presets": [{{"id": "00000000000000000000000000000002",
              "name": "HDR", "enabled": true, "output": {{"kind": "image", "settings": {{
              "format": "avif", "color_space": "rec2020", "hdr": true, "quality": 90,
              "speed": 10{gain_map}}}, "copyright": false, "description": false}}}}],
              "template": "{{subject}}", "destinations": {{}}}}"#
        )
    };
    std::fs::write(dir.path("plain.json"), preset("")).unwrap();
    std::fs::write(dir.path("marked.json"), preset(r#", "gain_map": true"#)).unwrap();
    let (plain, marked) = (dir.text("plain.json"), dir.text("marked.json"));
    let a = develop(
        &dir,
        "plain.avif",
        &["--export-presets", &plain, "--preset", "HDR"],
    );
    let b = develop(
        &dir,
        "marked.avif",
        &["--export-presets", &marked, "--preset", "HDR"],
    );
    assert_eq!(
        a, b,
        "the field in the presets file does not make a gain map"
    );
}

#[test]
fn dates_parse_and_refuse() {
    assert_eq!(
        parse_date_time("2026-12-20T04:00:27"),
        Ok([2026, 12, 20, 4, 0, 27])
    );
    assert_eq!(
        parse_date_time("2026:12:20 04:00:27"),
        Ok([2026, 12, 20, 4, 0, 27])
    );
    assert!(parse_date_time("2026-12-20").is_err());
    assert!(parse_date_time("2026-12-20T04:00").is_err());
}

/// The marks of a master made by recipe stand beside the picture made from it.
#[test]
fn a_masters_marks_are_written_beside_the_picture() {
    let (dir, _) = setup("marks");
    let beside = |name: &str| dir.path(&format!("{name}.made.toml"));
    develop(&dir, "plain.png", &[]);
    assert!(!beside("plain.png").exists());
    let made = "marks = [\"NOT CLEARED\"]\nowed = [\"glint_ring = layer: NOT CLEARED: a check\"]\n";
    std::fs::write(beside("master.tiff"), made).unwrap();
    develop(&dir, "marked.png", &[]);
    let text = std::fs::read_to_string(beside("marked.png")).unwrap();
    for words in [
        "marks = [\"NOT CLEARED\"]",
        "glint_ring = layer",
        "picture = \"marked.png\"",
        "developed_from = \"master.tiff\"",
    ] {
        assert!(text.contains(words), "{words} in {text}");
    }
}

/// The settings of the desktop with a layer in them (number 2), and its pixels
/// where the photograph keeps them.
fn with_a_layer(dir: &Dir, strength: f32) -> PathBuf {
    use sha2::{Digest, Sha256};
    let after = strehl_edit::LayerPlace::After;
    let light = |x: u32, y: u32| ([0.9, 0.1, 0.5], f32::from(x < 40 && y < 40));
    let bytes = strehl_edit::LayerPixels::encode([384, 288], after, light).unwrap();
    let sha: String = Sha256::digest(&bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect();
    let folder = dir.path("master.strehl-history");
    std::fs::create_dir_all(&folder).unwrap();
    std::fs::write(folder.join(&sha), &bytes).unwrap();
    let mut settings = serde_json::to_value(DevelopmentRecipe::default()).unwrap();
    settings["version"] = 2.into();
    settings["layers"] = serde_json::json!([{"id": "1", "name": "a leg", "sha256": sha,
        "curve": "after", "strength": strength, "marks": ["drawn"]}]);
    std::fs::write(dir.path("master.strehl-edits.json"), settings.to_string()).unwrap();
    folder.join(sha)
}

/// `develop` draws the layers of the settings and says their marks in the picture and
/// beside it; without their pixels it stops; a marked picture keeps the marks when it
/// is developed again.
#[test]
fn layers_are_drawn_and_their_marks_go_on() {
    let (dir, _) = setup("layers");
    let kept = with_a_layer(&dir, 1.0);
    let settings = dir.text("master.strehl-edits.json");
    let plain = develop(&dir, "plain.png", &[]);
    let marked = |bytes: &[u8]| {
        let words = b"Marked by Strehl: drawn";
        bytes.windows(words.len()).any(|w| w == words)
    };
    let record = |name: &str| std::fs::read_to_string(dir.path(&format!("{name}.made.toml")));
    assert!(!marked(&plain) && record("plain.png").is_err());
    for name in ["a.png", "a.jpg", "a.tiff", "a.avif"] {
        let bytes = develop(&dir, name, &["--recipe", &settings]);
        assert!(marked(&bytes), "{name}");
        let said = record(name).unwrap();
        assert!(said.contains("layers = [\"drawn\"]"), "{name}: {said}");
    }
    // With debts of a render whose light it brought, the picture says those as well,
    // and in HDR, which has no such layer, neither.
    let mut owes: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&settings).unwrap()).unwrap();
    owes["layers"][0]["owed"] = serde_json::json!(["NOT TIMED", "the pass b: X = 1: NOT TIMED: no"]);
    owes["version"] = 3.into();
    let debts = dir.path("debts.json");
    std::fs::write(&debts, owes.to_string()).unwrap();
    let folder = dir.text("master.strehl-history");
    let ask = ["--recipe", &dir.text("debts.json"), "--layers", &folder];
    let bytes = develop(&dir, "owes.png", &ask);
    let words = b"Marked by Strehl: drawn, NOT TIMED";
    assert!(bytes.windows(words.len()).any(|w| w == words));
    let said = record("owes.png").unwrap();
    assert!(said.contains("marks = [\"NOT TIMED\"]"), "{said}");
    assert!(said.contains("owed = [\"the pass b: X = 1: NOT TIMED: no\"]"), "{said}");
    let why = crate::recipe_run::refuse_picture_without_marks(&dir.path("owes.png"));
    assert!(why.unwrap_err().to_string().contains("NOT TIMED"));
    develop(&dir, "owes.avif", &[&ask[..], &["--hdr"]].concat());
    let said = record("owes.avif").unwrap();
    assert!(!said.contains("NOT TIMED") && said.contains("layers_left_out"), "{said}");
    // Its corner, as light: the display values 0.9, 0.1 and 0.5.
    let corner = &load_tiff(&dir.path("a.tiff")).unwrap().pixels[..3];
    let off = corner
        .iter()
        .zip([0.787, 0.01, 0.214])
        .map(|(a, b)| (a - b).abs());
    assert!(off.fold(0.0, f32::max) < 2e-3, "{corner:?}");
    // A picture was deleted and its record was not: it says nothing of the next one.
    std::fs::remove_file(dir.path("a.png")).unwrap();
    assert_eq!(develop(&dir, "a.png", &[]), plain);
    assert!(record("a.png").is_err());
    // Developed again, by its own record.
    let (input, out) = (dir.text("a.tiff"), dir.text("again.png"));
    run(&parse(&[&input, "--out", &out]).unwrap()).unwrap();
    assert!(marked(&std::fs::read(&out).unwrap()));
    assert!(
        record("again.png")
            .unwrap()
            .contains("layers = [\"drawn\"]")
    );
    let why = crate::recipe_run::refuse_picture_without_marks(&dir.path("a.tiff"));
    assert!(why.unwrap_err().to_string().contains("drawn"));
    // The pixels are elsewhere: they are named, or nothing is written.
    let aside = dir.path("aside");
    std::fs::create_dir_all(&aside).unwrap();
    std::fs::rename(&kept, aside.join(kept.file_name().unwrap())).unwrap();
    let (input, out) = (dir.text("master.tiff"), dir.text("b.png"));
    let words = [input.as_str(), "--out", &out, "--recipe", &settings];
    let why = format!("{:#}", run(&parse(&words).unwrap()).unwrap_err());
    assert!(
        why.contains("a leg") && !dir.path("b.png").exists(),
        "{why}"
    );
    let aside = dir.text("aside");
    develop(&dir, "b.png", &["--recipe", &settings, "--layers", &aside]);
    assert!(record("b.png").is_ok());
}

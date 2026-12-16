//! Exports of one master in every format and range, through `export_image`
//! (the path the desktop uses), for byte comparisons between builds (lane
//! relief). Built at the base with the one line marked `RELIEF` removed,
//! it uses only interfaces older builds have.
//!
//! usage: relief-exports <master.tiff> <recipe.json | -> <output directory> <relief>
//!
//! Formats: JPEG, PNG, 16-bit TIFF (sRGB), SDR AVIF, HDR AVIF (Rec.2020),
//! the owner's Web preset (HDR AVIF, Rec.2020, 2546 px long edge, sharpening
//! 0.5 / 0.8 / 0.016), the same as a 16-bit SDR TIFF, and with
//! `STREHL_GAIN_MAP=on` the gain-map AVIF at full size and at the Web size.
//! AVIF at speed 10. The recipe used is written beside them.
use anyhow::Result;
use std::{path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::*;

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master.tiff"));
    let recipe_path = PathBuf::from(args.next().expect("recipe.json or -"));
    let out = PathBuf::from(args.next().expect("output directory"));
    let relief: f32 = args
        .next()
        .and_then(|a| a.to_str().and_then(|s| s.parse().ok()))
        .unwrap_or(0.0);
    std::fs::create_dir_all(&out)?;
    let image = load_tiff(&master)?;
    #[allow(unused_mut)]
    let mut recipe: DevelopmentRecipe = if recipe_path.as_os_str() == "-" {
        DevelopmentRecipe::default()
    } else {
        serde_json::from_slice(&std::fs::read(&recipe_path)?)?
    };
    recipe.relief = relief; // RELIEF
    let _ = relief;
    recipe.validate()?;
    std::fs::write(
        out.join("recipe-used.json"),
        serde_json::to_vec_pretty(&recipe)?,
    )?;
    let sdr = |format| ExportSettings {
        format,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        speed: 10,
        ..Default::default()
    };
    let hdr = ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Rec2020,
        hdr: true,
        speed: 10,
        ..Default::default()
    };
    let web = |settings: ExportSettings| ExportSettings {
        resize: Some(Resize {
            long_edge: 2546,
            filter: ResizeFilter::default(),
        }),
        sharpen: Some(OutputSharpening {
            amount: 0.5,
            radius_px: 0.8,
            threshold: 0.016,
        }),
        ..settings
    };
    let mut exports = vec![
        ("export.jpg", sdr(ExportFormat::Jpeg)),
        ("export.png", sdr(ExportFormat::Png)),
        ("export.tiff", sdr(ExportFormat::Tiff)),
        ("export-sdr.avif", sdr(ExportFormat::Avif)),
        ("export-hdr.avif", hdr.clone()),
        ("web-hdr.avif", web(hdr.clone())),
        ("web-sdr.tiff", web(sdr(ExportFormat::Tiff))),
    ];
    if finish_switches::gain_map_offered() {
        let gain = ExportSettings {
            gain_map: true,
            ..hdr.clone()
        };
        exports.push(("export-gainmap.avif", gain.clone()));
        exports.push(("web-gainmap.avif", web(gain)));
    }
    // `RELIEF_ONLY=a,b` limits the run to those exports (timing cells).
    let only = std::env::var("RELIEF_ONLY").ok();
    for (name, settings) in exports {
        if only
            .as_ref()
            .is_some_and(|o| !o.split(',').any(|n| n == name))
        {
            continue;
        }
        let path = out.join(name);
        let t = Instant::now();
        export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false))?;
        println!(
            "{name}\t{:.1} s\t{} bytes",
            t.elapsed().as_secs_f64(),
            std::fs::metadata(&path)?.len()
        );
    }
    // What the Develop view shows: the overview (1600 px, developed whole)
    // and the photograph's own pixels at native stride and at stride 4, the
    // 8-bit view codes, raw.
    let overview = image.preview(1600);
    let views = [
        (
            "view-overview.u8",
            &overview,
            DisplayRegionRequest {
                min: [0, 0],
                max: [overview.width, overview.height],
                stride: 1,
            },
        ),
        (
            "view-native.u8",
            &image,
            DisplayRegionRequest {
                min: [image.width / 2 - 1024, image.height / 2 - 1024],
                max: [image.width / 2 + 1024, image.height / 2 + 1024],
                stride: 1,
            },
        ),
        (
            "view-stride4.u8",
            &image,
            DisplayRegionRequest {
                min: [0, 0],
                max: [image.width, image.height],
                stride: 4,
            },
        ),
    ];
    if only.is_some() {
        return Ok(());
    }
    for (name, source, request) in views {
        let region = source.render_display_region(&recipe, request, &AtomicBool::new(false))?;
        std::fs::write(out.join(name), &region.rgb)?;
        println!("{name}\t{:?}", region.size);
    }
    Ok(())
}

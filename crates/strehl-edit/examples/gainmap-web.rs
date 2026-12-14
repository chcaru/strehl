//! Lane d6-gainmap: one photograph through the owner's Web preset three ways
//! (today's HDR AVIF, the plain SDR AVIF, the gain-map AVIF) and the two
//! uncoded renditions the gain-map export starts from, for the experiment's
//! independent decoders (experiments/frontier-impl-2026-12-10/d6-gainmap).
//!
//!   cargo run --release -p strehl-edit --example gainmap-web -- \
//!       <master.tiff> <recipe.json> <out-dir> [speed] [gm-only <offset> <ground_gain> <ground_gamma>]
//!
//! The Web preset (the owner's, 2026-12-14): AVIF, Rec.2020, HDR, quality
//! 100, speed 0, Mitchell to 2546 px, sharpening 0.5 / 0.8 / 0.016. `speed`
//! overrides the speed for quick runs. Writes web-hdr.avif, web-sdr.avif,
//! web-gm.avif, sdr.f32 and hdr.f32 (row-major RGB little-endian), and
//! report.json with the export reports and rough wall times. With `gm-only`,
//! only the gain-map file, made with the given design (offset in linear light
//! where 1 is SDR white; ground gain in stops; ground gamma), as web-gm.avif.
use std::{path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::{
    DevelopmentRecipe, ExportFormat, ExportSettings, GainMapDesign, OutputColorSpace,
    OutputSharpening, Resize, ResizeFilter, export_image, export_image_with_gain_map_design,
    gain_map_renditions, load_tiff,
};

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    anyhow::ensure!(
        args.len() >= 4,
        "usage: gainmap-web <master.tiff> <recipe.json> <out-dir> [speed]"
    );
    let (master, recipe_path, out) = (
        PathBuf::from(&args[1]),
        PathBuf::from(&args[2]),
        PathBuf::from(&args[3]),
    );
    let speed: u8 = args.get(4).map_or(Ok(0), |s| s.parse())?;
    let design = if args.get(5).map(String::as_str) == Some("gm-only") {
        anyhow::ensure!(
            args.len() >= 9,
            "gm-only needs <offset> <ground_gain> <ground_gamma>"
        );
        Some(GainMapDesign {
            offset: args[6].parse()?,
            ground_gain: args[7].parse()?,
            ground_gamma: args[8].parse()?,
        })
    } else {
        None
    };
    let recipe: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&recipe_path)?)?;
    std::fs::create_dir_all(&out)?;
    let t = Instant::now();
    let image = load_tiff(&master)?;
    let load_s = t.elapsed().as_secs_f64();
    let web = ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Rec2020,
        hdr: true,
        quality: 100,
        speed,
        resize: Some(Resize {
            long_edge: 2546,
            filter: ResizeFilter::Mitchell,
        }),
        sharpen: Some(OutputSharpening {
            amount: 0.5,
            radius_px: 0.8,
            threshold: 0.016,
        }),
        ..Default::default()
    };
    let variants = [
        ("web-hdr.avif", web.clone()),
        (
            "web-sdr.avif",
            ExportSettings {
                hdr: false,
                color_space: OutputColorSpace::Srgb,
                ..web.clone()
            },
        ),
        (
            "web-gm.avif",
            ExportSettings {
                gain_map: true,
                ..web.clone()
            },
        ),
    ];
    let mut reports = serde_json::Map::new();
    for (name, settings) in variants {
        if design.is_some() && name != "web-gm.avif" {
            continue;
        }
        let path = out.join(name);
        let t = Instant::now();
        let report = match design {
            Some(d) => export_image_with_gain_map_design(&path, &image, &recipe, &settings, d)?,
            None => export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false))?,
        };
        let wall = t.elapsed().as_secs_f64();
        eprintln!("{name}: {} bytes, {wall:.1} s", report.bytes);
        reports.insert(
            name.into(),
            serde_json::json!({"wall_s": wall, "report": report}),
        );
    }
    let t = Instant::now();
    let ([w, h], sdr, hdr) = gain_map_renditions(&image, &recipe, &web)?;
    let renditions_s = t.elapsed().as_secs_f64();
    for (name, values) in [("sdr.f32", &sdr), ("hdr.f32", &hdr)] {
        let bytes: Vec<u8> = values.iter().flat_map(|v| v.to_le_bytes()).collect();
        std::fs::write(out.join(name), bytes)?;
    }
    reports.insert(
        "renditions".into(),
        serde_json::json!({"width": w, "height": h, "wall_s": renditions_s,
            "sdr": "sRGB-coded display values", "hdr": "nits, Rec.2020"}),
    );
    reports.insert("load_s".into(), serde_json::json!(load_s));
    reports.insert("speed".into(), serde_json::json!(speed));
    if let Some(d) = design {
        reports.insert(
            "design".into(),
            serde_json::json!({"offset": d.offset, "ground_gain": d.ground_gain, "ground_gamma": d.ground_gamma}),
        );
    }
    std::fs::write(
        out.join("report.json"),
        serde_json::to_vec_pretty(&serde_json::Value::Object(reports))?,
    )?;
    Ok(())
}

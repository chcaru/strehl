//! Lane site-sdr: the exports the site needs from one photograph, through `export_image` (the path the
//! desktop's Export takes), from its saved edits.
//!
//! usage: site-sdr-export <master.tiff> <recipe.json> <output directory> [web-only]
//!
//! The recipe is seeded with the measured ground key when it has no backdrop, as the desktop does when
//! the photograph opens (`edit-workspace.rs`, `seed_ground_key`, region rule `robust`); the recipe used
//! is written beside the exports. Files:
//! - `hdr.avif`: the owner's HDR preset (AVIF, Rec.2020 PQ, quality 100, speed 2, full size);
//! - `sdr.avif`: its SDR twin (AVIF, sRGB, quality 100, speed 2, full size);
//! - `web1600-sharp.tiff`: the owner's Web preset's processing (Mitchell to the long edge in linear light,
//!   output sharpening 0.5 / 0.8 px / 0.016) at the site's medium size, 1600 px, as a 16-bit sRGB TIFF;
//! - `web1600-plain.tiff`: the same without the sharpening.
//!
//! With `web-only` only the two TIFFs are written; with `sdr-only` only `sdr.avif`.
use anyhow::Result;
use std::{path::PathBuf, sync::atomic::AtomicBool};
use strehl_edit::*;

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master.tiff"));
    let recipe_path = PathBuf::from(args.next().expect("recipe.json"));
    let out = PathBuf::from(args.next().expect("output directory"));
    let mode = args
        .next()
        .map(|a| a.to_string_lossy().into_owned())
        .unwrap_or_default();
    let web_only = mode == "web-only";
    let sdr_only = mode == "sdr-only";
    std::fs::create_dir_all(&out)?;
    let image = load_tiff(&master)?;
    let mut recipe: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&recipe_path)?)?;
    if recipe.backdrop.is_none() && !recipe.ground_key_seeded {
        // As the desktop: a photograph without a measurable ground keeps its recipe.
        match measure_ground_key_with(&image, true) {
            Ok(key) => {
                eprintln!(
                    "ground key seeded: background {:.1} % of the frame",
                    100.0 * key.background_share
                );
                recipe.backdrop = Some(key.backdrop);
                recipe.ground_key_seeded = true;
            }
            Err(why) => eprintln!("ground key not seeded: {why}"),
        }
    }
    recipe.validate()?;
    std::fs::write(
        out.join("recipe-used.json"),
        serde_json::to_vec_pretty(&recipe)?,
    )?;
    let web = |sharpen: bool| ExportSettings {
        format: ExportFormat::Tiff,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        quality: 100,
        resize: Some(Resize {
            long_edge: 1600,
            filter: ResizeFilter::Mitchell,
        }),
        sharpen: sharpen.then(|| OutputSharpening {
            amount: 0.5,
            radius_px: 0.8,
            threshold: 0.016,
        }),
        ..Default::default()
    };
    let mut exports = if sdr_only {
        Vec::new()
    } else {
        vec![
            ("web1600-sharp.tiff", web(true)),
            ("web1600-plain.tiff", web(false)),
        ]
    };
    if !web_only && !sdr_only {
        exports.push((
            "hdr.avif",
            ExportSettings {
                format: ExportFormat::Avif,
                color_space: OutputColorSpace::Rec2020,
                hdr: true,
                quality: 100,
                speed: 2,
                ..Default::default()
            },
        ));
    }
    if !web_only {
        exports.push((
            "sdr.avif",
            ExportSettings {
                format: ExportFormat::Avif,
                color_space: OutputColorSpace::Srgb,
                hdr: false,
                quality: 100,
                speed: 2,
                ..Default::default()
            },
        ));
    }
    for (name, settings) in exports {
        let path = out.join(name);
        if path.exists() {
            println!("{name}: exists, kept");
            continue;
        }
        let report = export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false))?;
        println!("{name}: {}", serde_json::to_string(&report)?);
    }
    Ok(())
}

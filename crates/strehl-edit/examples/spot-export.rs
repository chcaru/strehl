//! Exports of one master in every format, through `export_image` (the path
//! the desktop uses), for byte comparisons between builds (lane spot-tool).
//! It uses only interfaces older builds have, so the same file builds there.
//!
//! usage: spot-export <master.tiff> <recipe.json | -> <output directory> [seed]
//!
//! The recipe is the photograph's sidecar (`-` for the default). With `seed`,
//! a recipe without a backdrop gets the measured ground key, as the desktop
//! seeds it when the photograph opens. The recipe used is written beside the
//! exports. Formats: JPEG, PNG, 16-bit TIFF (sRGB), SDR AVIF, HDR AVIF
//! (Rec.2020), and a TIFF reduced to a 2400 px long edge. AVIF at speed 10.
use anyhow::Result;
use std::{path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::*;

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master.tiff"));
    let recipe_path = PathBuf::from(args.next().expect("recipe.json or -"));
    let out = PathBuf::from(args.next().expect("output directory"));
    let seed = args.next().is_some_and(|a| a == "seed");
    std::fs::create_dir_all(&out)?;
    let image = load_tiff(&master)?;
    let mut recipe: DevelopmentRecipe = if recipe_path.as_os_str() == "-" {
        DevelopmentRecipe::default()
    } else {
        serde_json::from_slice(&std::fs::read(&recipe_path)?)?
    };
    if seed && recipe.backdrop.is_none() {
        let key = measure_ground_key_with(&image, true).map_err(anyhow::Error::msg)?;
        recipe.backdrop = Some(key.backdrop);
        recipe.ground_key_seeded = true;
    }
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
    let exports = [
        ("export.jpg", sdr(ExportFormat::Jpeg)),
        ("export.png", sdr(ExportFormat::Png)),
        ("export.tiff", sdr(ExportFormat::Tiff)),
        ("export-sdr.avif", sdr(ExportFormat::Avif)),
        (
            "export-hdr.avif",
            ExportSettings {
                format: ExportFormat::Avif,
                color_space: OutputColorSpace::Rec2020,
                hdr: true,
                speed: 10,
                ..Default::default()
            },
        ),
        (
            "export-reduced.tiff",
            ExportSettings {
                resize: Some(Resize {
                    long_edge: 2400,
                    filter: ResizeFilter::default(),
                }),
                ..sdr(ExportFormat::Tiff)
            },
        ),
    ];
    for (name, settings) in exports {
        let path = out.join(name);
        let t = Instant::now();
        export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false))?;
        println!(
            "{name}\t{:.1} s\t{} bytes",
            t.elapsed().as_secs_f64(),
            std::fs::metadata(&path)?.len()
        );
    }
    Ok(())
}

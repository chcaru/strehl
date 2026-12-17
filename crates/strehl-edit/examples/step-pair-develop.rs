//! Lane step-pair (2026-12-16): develop the step pair's masters with the
//! owner's look for the weevil, through the product's own export path.
//!
//! usage:
//!   step-pair-develop fit <recipe.json> <master.tiff> <recipe-out.json>
//!   step-pair-develop export <recipe.json> <out dir> <tag> <master.tiff> [baseline json]
//!   step-pair-develop baseline <master.tiff>          (added by lane c4-pair)
//!
//! `fit`: the look's portable parts kept (global controls, the backdrop key,
//! the spatial look's parameters), its heals and scale bar dropped (they
//! belong to another stack's framing), and the spatial look measured afresh
//! on `master` with the look's own parameters, as a preset is applied
//! (`analyze_adaptive_with_parameters`, strength 1). The result is written
//! and then used unchanged for every arm, so every arm gets one display
//! transform.
//!
//! `export`: two SDR exports by `export_image`, sRGB, 16-bit TIFF: full size
//! (`<tag>-full.tiff`) and the owner's Web size (`<tag>-web.tiff`: long edge
//! 2546 px, Mitchell, output sharpening 0.5 / 0.8 px / 0.016, the owner's Web
//! preset's numbers), no scale bar. Interfaces used are public ones only.
use anyhow::{Context, Result};
use std::{path::PathBuf, sync::atomic::AtomicBool};
use strehl_edit::*;

fn main() -> Result<()> {
    let args: Vec<PathBuf> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    let mode = args.first().context("mode")?.to_string_lossy().to_string();
    // Lane c4-pair (2026-12-16): `baseline <master.tiff>` prints the master's
    // own display placement as the JSON that `export` takes as its sixth
    // argument, so one arm's placement can be given to every arm.
    if mode == "baseline" {
        let master = args.get(1).context("master")?;
        let image = load_tiff(master)?;
        println!("{}", serde_json::to_string(&image.baseline)?);
        return Ok(());
    }
    let recipe: DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(args.get(1).context("recipe")?)?)?;
    match mode.as_str() {
        "fit" => {
            let master = args.get(2).context("master")?;
            let out = args.get(3).context("recipe out")?;
            let image = load_tiff(master)?;
            let mut base = recipe.clone();
            base.heals.clear();
            base.scale_bar = None;
            let parameters = recipe
                .spatial
                .first()
                .map(|s| s.parameters)
                .context("the look has no spatial treatment")?;
            let suggestion = analyze_adaptive_with_parameters(
                &image,
                &base,
                None,
                AdaptiveIntent::Balance,
                parameters,
            )?;
            let fitted = suggestion.recipe_at(1.0)?;
            fitted.validate()?;
            std::fs::write(out, serde_json::to_vec_pretty(&fitted)?)?;
            println!(
                "fitted on {} ({} x {}): {} spatial treatment(s), backdrop {:?}",
                master.display(),
                image.width,
                image.height,
                fitted.spatial.len(),
                fitted.backdrop
            );
        }
        "export" => {
            let dir = args.get(2).context("out dir")?;
            let tag = args.get(3).context("tag")?.to_string_lossy().to_string();
            let master = args.get(4).context("master")?;
            std::fs::create_dir_all(dir)?;
            let mut image = load_tiff(master)?;
            // Optional: one display placement for every arm. The engine writes
            // each master's own DisplayBaseline (its white on the subject); a
            // sixth argument replaces it with the given one (JSON), so every
            // arm is developed by the same function of its samples.
            if let Some(json) = args.get(5) {
                let fixed = serde_json::from_str(&json.to_string_lossy())?;
                println!(
                    "{tag}: baseline {:?} replaced by {:?}",
                    image.baseline, fixed
                );
                image.baseline = Some(fixed);
            }
            let full = ExportSettings {
                format: ExportFormat::Tiff,
                color_space: OutputColorSpace::Srgb,
                hdr: false,
                ..Default::default()
            };
            let web = ExportSettings {
                resize: Some(Resize {
                    long_edge: 2546,
                    filter: ResizeFilter::Mitchell,
                }),
                sharpen: Some(OutputSharpening {
                    amount: 0.5,
                    radius_px: 0.8,
                    threshold: 0.016,
                }),
                ..full.clone()
            };
            let cancel = AtomicBool::new(false);
            for (name, settings) in [("full", &full), ("web", &web)] {
                let path = dir.join(format!("{tag}-{name}.tiff"));
                let report = export_image(&path, &image, &recipe, settings, &cancel)?;
                println!(
                    "{tag} {name}: {} x {}, {} bytes, sharpened {}",
                    report.width, report.height, report.bytes, report.sharpened
                );
            }
        }
        other => anyhow::bail!("unknown mode {other}"),
    }
    Ok(())
}

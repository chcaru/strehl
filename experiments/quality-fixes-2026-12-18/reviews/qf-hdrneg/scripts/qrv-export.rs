//! Reviewer qf-review-hdrneg: one export through `export_image` with an
//! `ExportSettings` JSON file, or (mode `renditions`) the uncoded HDR light
//! of `gain_map_renditions` written as raw little-endian f32 (RGB, nits,
//! output primaries). Public interfaces only, so it builds at main and at the
//! lane's head.
//!
//!   qrv-export export <master> <recipe> <settings> <out>
//!   qrv-export renditions <master> <recipe> <settings> <out.f32>
use anyhow::{Context, Result, ensure};
use std::{io::Write, path::PathBuf, sync::atomic::AtomicBool};
use strehl_edit::{DevelopmentRecipe, ExportSettings, export_image, gain_map_renditions, load_tiff};

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().collect();
    ensure!(a.len() == 6, "usage: qrv-export export|renditions master recipe settings out");
    let out = PathBuf::from(&a[5]);
    ensure!(!out.exists(), "output exists");
    let recipe: DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&a[3])?).context("recipe")?;
    recipe.validate()?;
    let settings: ExportSettings =
        serde_json::from_slice(&std::fs::read(&a[4])?).context("settings")?;
    settings.validate()?;
    let image = load_tiff(std::path::Path::new(&a[2]))?;
    match a[1].as_str() {
        "export" => {
            let report = export_image(&out, &image, &recipe, &settings, &AtomicBool::new(false))?;
            println!("{}", serde_json::to_string(&report)?);
        }
        "renditions" => {
            let ([w, h], _sdr, hdr) = gain_map_renditions(&image, &recipe, &settings)?;
            let mut f = std::io::BufWriter::new(std::fs::File::create(&out)?);
            for v in &hdr {
                f.write_all(&v.to_le_bytes())?;
            }
            f.flush()?;
            println!("{w} {h}");
        }
        other => anyhow::bail!("unknown mode {other}"),
    }
    Ok(())
}

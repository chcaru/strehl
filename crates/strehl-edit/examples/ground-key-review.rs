//! The measured ground key on a real master: measurement time, the seeded
//! backdrop, and 16-bit sRGB TIFF exports with the key on and off.
//!
//! usage: ground-key-review <master.tiff> <output directory> [recipe.json ...]
//!
//! Each recipe file given is parsed and written back with this build's
//! serializer; the report says whether the bytes are identical.
use anyhow::Result;
use std::{path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::*;

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master.tiff"));
    let out = PathBuf::from(args.next().expect("output directory"));
    std::fs::create_dir_all(&out)?;
    for path in args.map(PathBuf::from) {
        let bytes = std::fs::read(&path)?;
        let recipe: DevelopmentRecipe = serde_json::from_slice(&bytes)?;
        recipe.validate()?;
        let again = serde_json::to_vec_pretty(&recipe)?;
        println!(
            "recipe {}: {} bytes, rewritten byte-identical: {}",
            path.display(),
            bytes.len(),
            again == bytes
        );
    }
    let started = Instant::now();
    let image = load_tiff(&master)?;
    println!(
        "master {} x {} loaded in {:.2} s",
        image.width,
        image.height,
        started.elapsed().as_secs_f64()
    );
    let mut measured = None;
    for run in 0..3 {
        let t = Instant::now();
        let key = measure_ground_key(&image);
        println!("measure run {run}: {:.3} s", t.elapsed().as_secs_f64());
        measured = Some(key);
    }
    let key = measured
        .unwrap()
        .map_err(|why| anyhow::anyhow!("no ground key: {why}"))?;
    println!("{key:?}");
    println!(
        "seeded backdrop json: {}",
        serde_json::to_string(&key.backdrop)?
    );
    let base = image.baked_recipe.clone().unwrap_or_default();
    let keyed = DevelopmentRecipe {
        backdrop: Some(key.backdrop),
        ..base.clone()
    };
    let settings = ExportSettings {
        format: ExportFormat::Tiff,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        ..Default::default()
    };
    for (name, recipe) in [("key-off", &base), ("key-on", &keyed)] {
        let path = out.join(format!("{name}.tiff"));
        let t = Instant::now();
        export_image(&path, &image, recipe, &settings, &AtomicBool::new(false))?;
        println!(
            "export {name}: {:.2} s -> {}",
            t.elapsed().as_secs_f64(),
            path.display()
        );
    }
    // The stage alone on the master, as Develop's full-resolution patches
    // and the export run it.
    for _ in 0..2 {
        let t = Instant::now();
        let staged = Neighbourhood::new(&image, &keyed).region([0, 0, image.width, image.height]);
        println!(
            "stage, whole master: {:.3} s ({} samples)",
            t.elapsed().as_secs_f64(),
            staged.len()
        );
    }
    let preview = image.preview(1600);
    for _ in 0..3 {
        let t = Instant::now();
        let staged =
            Neighbourhood::new(&preview, &keyed).region([0, 0, preview.width, preview.height]);
        println!(
            "stage, 1600 px preview raster: {:.4} s ({} samples)",
            t.elapsed().as_secs_f64(),
            staged.len()
        );
    }
    Ok(())
}

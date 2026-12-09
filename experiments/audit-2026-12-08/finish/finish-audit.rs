//! Finish-lane audit tool (audit-finish-2026-12-08). Public strehl-edit API only.
//!
//! Register locally (not committed) in crates/strehl-edit/Cargo.toml:
//!   [[example]] name = "finish-audit"
//!   path = "../../experiments/audit-2026-12-08/finish/finish-audit.rs"
//!
//! dump <master.tiff> <recipe.json> <outdir> [x0 y0 x1 y1]
//!   rec.f32   recipe(place(x)) after the neighbourhood stage: baseline contrast set to 0,
//!             so developed_sample's styling is the identity (linear BT.709, unclipped)
//!   dev.f32   developed_sample: the HDR export's value before nits/PQ (linear BT.709)
//!   disp.f32  display_sample: the SDR view's coded value before quantisation
//!   disp8.u8  the desktop's 8-bit codes, (v*255+0.5) as u8, as render_region_sdr8 does
//!   meta.json size, rect, knee limit, baseline
//! export <master.tiff> <recipe.json> <settings.json> <out-file>
//!   the product export (export_image_with) with the given ExportSettings
use anyhow::{Context, Result};
use std::{io::Write, path::PathBuf, sync::atomic::AtomicBool};
use strehl_edit::*;

fn write_f32(path: PathBuf, v: &[f32]) -> Result<()> {
    let mut f = std::io::BufWriter::new(std::fs::File::create(path)?);
    for x in v {
        f.write_all(&x.to_le_bytes())?;
    }
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mode = args[0].as_str();
    let image = load_tiff(&PathBuf::from(&args[1])).context("master")?;
    let recipe: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&args[2])?)?;
    recipe.validate()?;
    if mode == "export" {
        let settings: ExportSettings = serde_json::from_slice(&std::fs::read(&args[3])?)?;
        let report = export_image_with(
            &PathBuf::from(&args[4]),
            &image,
            &recipe,
            &settings,
            &ExportExtras::default(),
            &AtomicBool::new(false),
        )?;
        println!("{}", serde_json::to_string(&report)?);
        return Ok(());
    }
    let out = PathBuf::from(&args[3]);
    std::fs::create_dir_all(&out)?;
    let (w, h) = (image.width as usize, image.height as usize);
    let rect: [usize; 4] = if args.len() >= 8 {
        std::array::from_fn(|i| args[4 + i].parse().unwrap())
    } else {
        [0, 0, w, h]
    };
    let knee = image.srgb_knee();
    let hood = Neighbourhood::new(&image, &recipe);
    let staged = if hood.is_identity() {
        image.clone()
    } else {
        let mut s = image.clone();
        s.pixels = hood.region([0, 0, image.width, image.height]);
        s
    };
    let bare = recipe.without_neighbourhood();
    let prepared = bare.prepare();
    let mut flat = staged.clone();
    if let Some(b) = flat.baseline.as_mut() {
        b.contrast = 0.0;
    }
    let (rw, rh) = (rect[2] - rect[0], rect[3] - rect[1]);
    let mut rec = Vec::with_capacity(rw * rh * 3);
    let mut dev = Vec::with_capacity(rw * rh * 3);
    let mut disp = Vec::with_capacity(rw * rh * 3);
    for y in rect[1]..rect[3] {
        for x in rect[0]..rect[2] {
            let i = y * w + x;
            rec.extend(flat.developed_pixel_prepared(i, &prepared));
            dev.extend(staged.developed_pixel_prepared(i, &prepared));
            disp.extend(staged.display_pixel_prepared(i, &prepared, &knee));
        }
    }
    let disp8: Vec<u8> = disp.iter().map(|v| (v * 255.0 + 0.5) as u8).collect();
    write_f32(out.join("rec.f32"), &rec)?;
    write_f32(out.join("dev.f32"), &dev)?;
    write_f32(out.join("disp.f32"), &disp)?;
    std::fs::write(out.join("disp8.u8"), &disp8)?;
    let meta = serde_json::json!({
        "width": w, "height": h, "rect": rect, "knee_limit": knee.limit,
        "baseline": image.baseline, "neighbourhood_identity": hood.is_identity(),
    });
    std::fs::write(out.join("meta.json"), serde_json::to_vec_pretty(&meta)?)?;
    Ok(())
}

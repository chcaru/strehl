//! Lane qh-export (quality hunt of 2026-12-18): one photograph, or a synthetic
//! test chart, through the real export path (`export_image`) with an export
//! preset's settings, plus the uncoded renditions that path codes
//! (`gain_map_renditions`: sRGB-coded SDR display values and HDR nits in the
//! preset's primaries, after the preset's resize and sharpening).
//!
//!   qh-export-probe <master.tiff | synth> <recipe.json | - | seed:recipe.json | seed:->
//!       <settings.json> <out-dir> <what>...
//!
//! `what`: `renditions` (writes sdr.f32, hdr.f32 and meta.json, row-major
//! RGB little-endian) or `export:<file name>` (the encoded file, through
//! `export_image`). `seed:` adds the measured ground key to a recipe without a
//! backdrop, as the desktop does when the photograph opens. `synth` is a
//! 9504 x 6336 scene-linear chart on black: a zone plate, slanted squares,
//! glints, thin hairs and dark ramps (see `synth()`; the analysis scripts in
//! experiments/quality-hunt-2026-12-18/qh-export/ rebuild the same geometry).
//! Research only; not part of the product.
use anyhow::{Context, Result};
use rayon::prelude::*;
use std::{path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::*;

const W: u32 = 9504;
const H: u32 = 6336;

fn coverage(d: f64) -> f64 {
    // Signed distance in pixels (negative inside) to a 1 px linear ramp.
    (0.5 - d).clamp(0.0, 1.0)
}

fn synth_value(x: f64, y: f64) -> f64 {
    // 1. Zone plate centred (2000, 2000), radius 1700: 0 cy/px at the centre,
    //    0.5 cy/px at r = 1700. Linear 0.02..0.32.
    let (dx, dy) = (x - 2000.0, y - 2000.0);
    let r2 = dx * dx + dy * dy;
    let rz = 1700.0;
    if r2 < rz * rz {
        let phase = std::f64::consts::PI * r2 / (2.0 * rz);
        return 0.02 + 0.30 * (0.5 + 0.5 * phase.cos());
    }
    // 2. Slanted squares (5 degrees), 1200 px wide: a bright one (0.8) at
    //    (5000, 1600) and a mid one (0.18) at (7400, 1600).
    for (cx, cy, v) in [(5000.0, 1600.0, 0.8), (7400.0, 1600.0, 0.18)] {
        let (s, c) = 5f64.to_radians().sin_cos();
        let (u, w) = ((x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c);
        let d = u.abs().max(w.abs()) - 600.0;
        if d < 1.0 {
            return v * coverage(d);
        }
    }
    // 3. Hairs: lines 1.0, 1.5, 2.5 px wide at 0.5 linear, slanted 3 and 40
    //    degrees, in the band y 3300..4000, x 4200..9200.
    if (4200.0..9200.0).contains(&x) && (3300.0..4000.0).contains(&y) {
        let mut v: f64 = 0.0;
        for (i, (width, angle)) in [
            (1.0, 3.0),
            (1.5, 3.0),
            (2.5, 3.0),
            (1.0, 40.0),
            (1.5, 40.0),
            (2.5, 40.0),
        ]
        .into_iter()
        .enumerate()
        {
            let x0 = 4400.0 + 800.0 * i as f64;
            let (s, c) = f64::to_radians(angle).sin_cos();
            // Line through (x0, 3650) along direction (s, c) (near vertical).
            let d = ((x - x0) * c - (y - 3650.0) * s).abs() - width / 2.0;
            v = v.max(0.5 * coverage(d));
        }
        return v;
    }
    // 4. Glints: single-pixel points of 8.0 (eight times SDR white) every
    //    64 px in the band y 4200..4400, x 600..3800, on a 0.05 body.
    if (600.0..3800.0).contains(&x) && (4200.0..4400.0).contains(&y) {
        let (ix, iy) = (x as i64, y as i64);
        if (ix - 600) % 64 == 32 && (iy - 4200) % 64 == 32 {
            return 8.0;
        }
        return 0.05;
    }
    // 5. Dark ramps on black: a horizontal ramp 0 -> 0.02 linear (x 600..9000,
    //    y 4700..5300), and a Gaussian falloff (sigma 500 px, peak 0.06) at
    //    (2000, 5700), the defocused surround of a subject.
    if (600.0..9000.0).contains(&x) && (4700.0..5300.0).contains(&y) {
        return 0.02 * (x - 600.0) / 8400.0;
    }
    let (gx, gy) = (x - 5000.0, y - 5750.0);
    let g = 0.06 * (-(gx * gx + gy * gy) / (2.0 * 500.0 * 500.0)).exp();
    if g > 1e-6 {
        return g;
    }
    0.0
}

fn synth() -> LinearImage {
    let mut pixels = vec![0.0f32; W as usize * H as usize * 3];
    pixels
        .par_chunks_mut(W as usize * 3)
        .enumerate()
        .for_each(|(y, row)| {
            for x in 0..W as usize {
                let v = synth_value(x as f64 + 0.5, y as f64 + 0.5) as f32;
                row[x * 3..x * 3 + 3].copy_from_slice(&[v, v, v]);
            }
        });
    LinearImage {
        width: W,
        height: H,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();
    anyhow::ensure!(
        args.len() >= 6,
        "usage: qh-export-probe <master|synth> <recipe> <settings.json> <out-dir> <what>..."
    );
    let out = PathBuf::from(&args[4]);
    std::fs::create_dir_all(&out)?;
    let t = Instant::now();
    let image = if args[1] == "synth" {
        synth()
    } else {
        load_tiff(&PathBuf::from(&args[1])).context("master")?
    };
    eprintln!("loaded {}x{} in {:.1} s", image.width, image.height, t.elapsed().as_secs_f64());
    let (seed, recipe_arg) = match args[2].strip_prefix("seed:") {
        Some(rest) => (true, rest),
        None => (false, args[2].as_str()),
    };
    let mut recipe: DevelopmentRecipe = if recipe_arg == "-" {
        DevelopmentRecipe::default()
    } else {
        serde_json::from_slice(&std::fs::read(recipe_arg)?)?
    };
    if seed && recipe.backdrop.is_none() {
        let key = measure_ground_key_with(&image, true).map_err(anyhow::Error::msg)?;
        recipe.backdrop = Some(key.backdrop);
        recipe.ground_key_seeded = true;
    }
    recipe.validate()?;
    std::fs::write(out.join("recipe-used.json"), serde_json::to_vec_pretty(&recipe)?)?;
    let settings: ExportSettings = serde_json::from_slice(&std::fs::read(&args[3])?)?;
    for what in &args[5..] {
        let t = Instant::now();
        if what == "renditions" {
            let ([w, h], sdr, hdr) = gain_map_renditions(&image, &recipe, &settings)?;
            for (name, values) in [("sdr.f32", &sdr), ("hdr.f32", &hdr)] {
                let bytes: Vec<u8> = values.iter().flat_map(|v| v.to_le_bytes()).collect();
                std::fs::write(out.join(name), bytes)?;
            }
            std::fs::write(
                out.join("meta.json"),
                serde_json::to_vec_pretty(&serde_json::json!({
                    "width": w, "height": h,
                    "sdr": "sRGB-coded display values, sRGB primaries",
                    "hdr": format!("nits, {:?} primaries", settings.color_space),
                    "reference_white_nits": recipe.hdr.reference_white_nits,
                    "peak_nits": recipe.hdr.peak_nits,
                    "settings": settings,
                }))?,
            )?;
            eprintln!("renditions {w}x{h} in {:.1} s", t.elapsed().as_secs_f64());
        } else if let Some(name) = what.strip_prefix("export:") {
            let path = out.join(name);
            let report = export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false))?;
            eprintln!(
                "{name}: {} bytes in {:.1} s",
                std::fs::metadata(&path)?.len(),
                t.elapsed().as_secs_f64()
            );
            std::fs::write(
                out.join(format!("{name}.report.json")),
                serde_json::to_vec_pretty(&report)?,
            )?;
        } else {
            anyhow::bail!("unknown step {what}");
        }
    }
    Ok(())
}

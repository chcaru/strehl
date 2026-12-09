//! Finish-lane fix instrument (fix-finish-2026-12-09). Public strehl-edit API only.
//!
//! Register locally (not committed) in crates/strehl-edit/Cargo.toml:
//!   [[example]] name = "finish-fix"
//!   path = "../../experiments/fixes-2026-12-09/finish/finish-fix.rs"
//!
//! The switches under test are environment variables read once per process
//! (strehl_edit::finish_switches), so each arm is its own run.
//!
//! gk <master.tiff>
//!   measure_ground_key: the seeded backdrop or why there is none (JSON line)
//! dump <master.tiff> <recipe.json|-> <outdir> [seed] [x0 y0 x1 y1]
//!   disp8.u8  the desktop's 8-bit view through render_display_region_mode at stride 1
//!             (honours STREHL_DITHER), bands of 768 rows
//!   disp.f32  display_sample before quantisation (the neighbourhood-staged view)
//!   dev.f32   developed_sample: the HDR export's value before nits/PQ (linear BT.709)
//!   meta.json size, rect, seeded backdrop, switches
//!   `seed`: a recipe without a backdrop (and not marked seeded) gets the measured ground
//!   key, as the desktop's seed_ground_key does on opening.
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

fn switches() -> serde_json::Value {
    serde_json::json!({
        "ground_region_robust": finish_switches::ground_region_robust(),
        "dither": finish_switches::dither_on(),
        "hdr_gamut_blend": finish_switches::hdr_gamut_blend(),
        "lanczos_clamp": finish_switches::lanczos_clamp(),
    })
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mode = args[0].as_str();
    let image = load_tiff(&PathBuf::from(&args[1])).context("master")?;
    if mode == "gk" {
        let t = std::time::Instant::now();
        let r = measure_ground_key(&image);
        let line = match r {
            Ok(k) => {
                serde_json::json!({"ok": true, "share": k.background_share, "median": k.median,
                "percentile": k.percentile, "threshold": k.backdrop.threshold, "s": t.elapsed().as_secs_f64(),
                "switches": switches()})
            }
            Err(why) => serde_json::json!({"ok": false, "why": why, "s": t.elapsed().as_secs_f64(),
                "switches": switches()}),
        };
        println!("{line}");
        return Ok(());
    }
    let mut recipe: DevelopmentRecipe = if args[2] == "-" {
        DevelopmentRecipe::default()
    } else {
        serde_json::from_slice(&std::fs::read(&args[2])?)?
    };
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
    anyhow::ensure!(mode == "dump", "unknown mode {mode}");
    let out = PathBuf::from(&args[3]);
    std::fs::create_dir_all(&out)?;
    let mut rest = &args[4..];
    let mut seeded = serde_json::Value::Null;
    if rest.first().map(String::as_str) == Some("seed") {
        rest = &rest[1..];
        if recipe.backdrop.is_none() && !recipe.ground_key_seeded {
            match measure_ground_key(&image) {
                Ok(k) => {
                    recipe.backdrop = Some(k.backdrop);
                    recipe.ground_key_seeded = true;
                    seeded = serde_json::json!({"share": k.background_share, "median": k.median,
                        "threshold": k.backdrop.threshold});
                }
                Err(why) => seeded = serde_json::json!({"not_seeded": why}),
            }
        } else {
            seeded = serde_json::json!({"kept": recipe.backdrop});
        }
    }
    let (w, h) = (image.width as usize, image.height as usize);
    let rect: [usize; 4] = if rest.len() >= 4 {
        std::array::from_fn(|i| rest[i].parse().unwrap())
    } else {
        [0, 0, w, h]
    };
    let (rw, rh) = (rect[2] - rect[0], rect[3] - rect[1]);
    // The desktop's 8-bit view, product path.
    let cancel = AtomicBool::new(false);
    let mut d8 = Vec::with_capacity(rw * rh * 3);
    let mut y = rect[1];
    while y < rect[3] {
        let y1 = (y + 768).min(rect[3]);
        let region = DisplayRegionRequest {
            min: [rect[0] as u32, y as u32],
            max: [rect[2] as u32, y1 as u32],
            stride: 1,
        };
        let r = image.render_display_region_mode(&recipe, region, &cancel, false)?;
        d8.extend_from_slice(&r.rgb);
        y = y1;
    }
    std::fs::write(out.join("disp8.u8"), &d8)?;
    drop(d8);
    // Floats: display and developed samples on the neighbourhood-staged image.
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
    let mut disp = Vec::with_capacity(rw * rh * 3);
    let mut dev = Vec::with_capacity(rw * rh * 3);
    for y in rect[1]..rect[3] {
        for x in rect[0]..rect[2] {
            let i = y * w + x;
            disp.extend(staged.display_pixel_prepared(i, &prepared, &knee));
            dev.extend(staged.developed_pixel_prepared(i, &prepared));
        }
    }
    write_f32(out.join("disp.f32"), &disp)?;
    write_f32(out.join("dev.f32"), &dev)?;
    let meta = serde_json::json!({
        "width": rw, "height": rh, "rect": rect, "master": &args[1], "recipe": &args[2],
        "seeded": seeded, "backdrop": recipe.backdrop, "baseline": image.baseline,
        "switches": switches(),
    });
    std::fs::write(out.join("meta.json"), serde_json::to_vec_pretty(&meta)?)?;
    println!("{meta}");
    Ok(())
}

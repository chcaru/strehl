//! Lane relief, a diagnostic: the full-size HDR pixels that are exactly 0
//! today and not with Relief, with their samples, the SDR view's light and
//! the gain.
//!
//! usage: relief-diag <master.tiff> <recipe.json> <strength>
use anyhow::Result;
use std::path::PathBuf;
use strehl_edit::*;

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master"));
    let recipe_path = PathBuf::from(args.next().expect("recipe"));
    let s: f32 = args.next().unwrap().to_string_lossy().parse()?;
    let image = load_tiff(&master)?;
    let base: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&recipe_path)?)?;
    let on = DevelopmentRecipe {
        relief: s,
        ..base.clone()
    };
    let full = ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Rec2020,
        hdr: true,
        gain_map: true,
        ..Default::default()
    };
    let (_, sdr0, hdr0) = gain_map_renditions(&image, &base, &full)?;
    let (_, sdr1, hdr1) = gain_map_renditions(&image, &on, &full)?;
    let (_, gain) = relief_gain(&image, &on)?.unwrap();
    let mut shown = 0;
    let mut both = [0usize; 2];
    for i in 0..gain.len() {
        let z0 = hdr0[i * 3..i * 3 + 3].iter().all(|v| *v == 0.0);
        let z1 = hdr1[i * 3..i * 3 + 3].iter().all(|v| *v == 0.0);
        if z0 != z1 {
            both[usize::from(z1)] += 1;
            if shown < 12 {
                shown += 1;
                println!(
                    "px {} ({}, {}): raw {:?} gain {} sdr off {:?} on {:?} hdr off {:?} on {:?}",
                    i,
                    i % image.width as usize,
                    i / image.width as usize,
                    &image.pixels[i * 3..i * 3 + 3],
                    gain[i],
                    &sdr0[i * 3..i * 3 + 3],
                    &sdr1[i * 3..i * 3 + 3],
                    &hdr0[i * 3..i * 3 + 3],
                    &hdr1[i * 3..i * 3 + 3]
                );
            }
        }
    }
    println!(
        "zero today, lit with Relief: {}; lit today, zero with Relief: {}",
        both[0], both[1]
    );
    Ok(())
}

//! Lane relief, round 2: dump the renditions a reader needs (the review's
//! `review-relief-dump`, taken as it was, with the hold switch below).
//!
//! usage: relief-dump <master.tiff> <recipe.json> <out dir> <what> <strength>...
//!
//! `RELIEF_EVIDENCE_HOLD_FROM=0.5` holds the brighter half, as round 1 did,
//! for a comparison only; unset, the product's brightest quarter.
//!
//! `what` is a comma list of:
//! - `sdr`: full-size SDR rendition, sRGB 16-bit codes (`sdr-full-S.u16`);
//! - `hdr`: full-size HDR rendition, nits, Rec.2020 (`hdr-full-S.f32`);
//! - `gain`: Relief's field over the photograph (`gain-S.f32`, absent at 0);
//! - `web`: the owner's Web size, SDR codes and HDR nits (`sdr-web-S.u16`, `hdr-web-S.f32`);
//! - `fit`: the Develop overview developed as the view does (`view-fit-S.u8`) and the
//!   export reduced to the same size (`export-fit-S.u8`);
//! - `view`: the 100 % Develop view over `REVIEW_REGION=x0,y0,x1,y1` (`view-native-S.u8`).
//!
//! A `sizes.json` gives every size. Interfaces used are public ones only.
use anyhow::Result;
use std::{io::Write, path::PathBuf, sync::atomic::AtomicBool};
use strehl_edit::*;

fn raw<T: Copy>(path: &std::path::Path, data: &[T]) -> Result<()> {
    let bytes = unsafe {
        std::slice::from_raw_parts(data.as_ptr().cast::<u8>(), std::mem::size_of_val(data))
    };
    let mut f = std::io::BufWriter::new(std::fs::File::create(path)?);
    f.write_all(bytes)?;
    Ok(())
}

fn c16(v: f32) -> u16 {
    (v.clamp(0.0, 1.0) * 65535.0 + 0.5) as u16
}

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master"));
    let recipe_path = PathBuf::from(args.next().expect("recipe"));
    let out = PathBuf::from(args.next().expect("out"));
    let what: Vec<String> = args
        .next()
        .expect("what")
        .to_string_lossy()
        .split(',')
        .map(str::to_owned)
        .collect();
    let strengths: Vec<f32> = args
        .map(|a| a.to_string_lossy().parse().expect("strength"))
        .collect();
    std::fs::create_dir_all(&out)?;
    if let Ok(v) = std::env::var("RELIEF_EVIDENCE_HOLD_FROM") {
        relief_set_hold_from_for_evidence(v.parse()?);
    }
    let image = load_tiff(&master)?;
    let overview = image.preview(1600);
    let base: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&recipe_path)?)?;
    let full = ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Rec2020,
        hdr: true,
        gain_map: true,
        ..Default::default()
    };
    let web = ExportSettings {
        resize: Some(Resize {
            long_edge: 2546,
            filter: ResizeFilter::default(),
        }),
        sharpen: Some(OutputSharpening {
            amount: 0.5,
            radius_px: 0.8,
            threshold: 0.016,
        }),
        ..full.clone()
    };
    let fit = ExportSettings {
        resize: Some(Resize {
            long_edge: overview.width.max(overview.height),
            filter: ResizeFilter::default(),
        }),
        ..full.clone()
    };
    let mut sizes = serde_json::Map::new();
    sizes.insert(
        "full".into(),
        serde_json::json!([image.width, image.height]),
    );
    sizes.insert(
        "overview".into(),
        serde_json::json!([overview.width, overview.height]),
    );
    let has = |w: &str| what.iter().any(|x| x == w);
    for s in strengths {
        let recipe = DevelopmentRecipe {
            relief: s,
            ..base.clone()
        };
        recipe.validate()?;
        let tag = format!("{s:.2}");
        if has("gain")
            && let Some((report, gain)) = relief_gain(&image, &recipe)?
        {
            raw(&out.join(format!("gain-{tag}.f32")), &gain)?;
            std::fs::write(
                out.join(format!("report-{tag}.json")),
                serde_json::to_vec_pretty(&report)?,
            )?;
        }
        if has("sdr") || has("hdr") {
            let (size, sdr, hdr) = gain_map_renditions(&image, &recipe, &full)?;
            sizes.insert("export_full".into(), serde_json::json!(size));
            if has("sdr") {
                let codes: Vec<u16> = sdr.iter().map(|v| c16(*v)).collect();
                raw(&out.join(format!("sdr-full-{tag}.u16")), &codes)?;
            }
            drop(sdr);
            if has("hdr") {
                raw(&out.join(format!("hdr-full-{tag}.f32")), &hdr)?;
            }
        }
        if has("web") {
            let (size, sdr, hdr) = gain_map_renditions(&image, &recipe, &web)?;
            sizes.insert("web".into(), serde_json::json!(size));
            let codes: Vec<u16> = sdr.iter().map(|v| c16(*v)).collect();
            raw(&out.join(format!("sdr-web-{tag}.u16")), &codes)?;
            raw(&out.join(format!("hdr-web-{tag}.f32")), &hdr)?;
        }
        if has("fit") {
            let view = overview.render_display_region(
                &recipe,
                DisplayRegionRequest {
                    min: [0, 0],
                    max: [overview.width, overview.height],
                    stride: 1,
                },
                &AtomicBool::new(false),
            )?;
            sizes.insert("view_fit".into(), serde_json::json!(view.size));
            raw(&out.join(format!("view-fit-{tag}.u8")), &view.rgb)?;
            let (size, sdr, _) = gain_map_renditions(&image, &recipe, &fit)?;
            sizes.insert("export_fit".into(), serde_json::json!(size));
            let codes: Vec<u8> = sdr
                .iter()
                .map(|v| ((u32::from(c16(*v)) + 128) / 257) as u8)
                .collect();
            raw(&out.join(format!("export-fit-{tag}.u8")), &codes)?;
        }
        if has("view") {
            let r: Vec<u32> = std::env::var("REVIEW_REGION")?
                .split(',')
                .map(|v| v.parse().unwrap())
                .collect();
            let view = image.render_display_region(
                &recipe,
                DisplayRegionRequest {
                    min: [r[0], r[1]],
                    max: [r[2], r[3]],
                    stride: 1,
                },
                &AtomicBool::new(false),
            )?;
            sizes.insert("view_native".into(), serde_json::json!(view.size));
            sizes.insert("view_region".into(), serde_json::json!(r));
            raw(&out.join(format!("view-native-{tag}.u8")), &view.rgb)?;
        }
        println!("{tag} done");
    }
    std::fs::write(
        out.join("sizes.json"),
        serde_json::to_vec_pretty(&serde_json::Value::Object(sizes))?,
    )?;
    Ok(())
}

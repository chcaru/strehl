//! Lane relief's measurements on one photograph: for each strength, the SDR
//! and HDR renditions the exports start from (before any codec), at full size
//! and at the owner's Web size, and what the Develop view shows at fit.
//!
//! usage: relief-measure <master.tiff> <recipe.json | -> <output directory> <strength>...
//!
//! Writes, per strength `s` (formatted `{s:.2}`):
//! - `sdr-full-s.u16` (RGB, sRGB 16-bit codes of the SDR rendition),
//!   `sdr-web-s.u16`, `hdr-web-s.f32` (HDR light in nits, Rec.2020);
//! - `view-fit-s.u8`: the Develop view's overview (the photograph reduced to
//!   1600 px, developed there, Relief built on it), and `export-fit-s.u8`:
//!   the export reduced to the same size (no sharpening), 8-bit codes;
//! - `report-s.json`: Relief's report, sizes and the HDR ground counts.
//!
//! Raw files are row-major interleaved RGB, little-endian, sizes in the report.
use anyhow::Result;
use serde_json::json;
use std::{io::Write, path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::*;

fn write_raw<T: Copy>(path: &std::path::Path, data: &[T]) -> Result<()> {
    let bytes = unsafe {
        std::slice::from_raw_parts(data.as_ptr().cast::<u8>(), std::mem::size_of_val(data))
    };
    let mut f = std::io::BufWriter::new(std::fs::File::create(path)?);
    f.write_all(bytes)?;
    Ok(())
}

fn code16(v: f32) -> u16 {
    (v.clamp(0.0, 1.0) * 65535.0 + 0.5) as u16
}

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let master = PathBuf::from(args.next().expect("master.tiff"));
    let recipe_path = PathBuf::from(args.next().expect("recipe.json or -"));
    let out = PathBuf::from(args.next().expect("output directory"));
    let strengths: Vec<f32> = args
        .map(|a| a.to_string_lossy().parse().expect("strength"))
        .collect();
    std::fs::create_dir_all(&out)?;
    let t = Instant::now();
    if let Ok(v) = std::env::var("RELIEF_EVIDENCE_HOLD_FROM") {
        relief_set_hold_from_for_evidence(v.parse()?);
    }
    let image = load_tiff(&master)?;
    let overview = image.preview(1600);
    println!("loaded in {:.1} s", t.elapsed().as_secs_f64());
    let base: DevelopmentRecipe = if recipe_path.as_os_str() == "-" {
        DevelopmentRecipe::default()
    } else {
        serde_json::from_slice(&std::fs::read(&recipe_path)?)?
    };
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
    for s in strengths {
        let recipe = DevelopmentRecipe {
            relief: s,
            ..base.clone()
        };
        recipe.validate()?;
        let tag = format!("{s:.2}");
        let t = Instant::now();
        let report = relief_gain(&image, &recipe)?.map(|(r, _)| r);
        let field_s = t.elapsed().as_secs_f64();
        let (size_full, sdr_full, _hdr_full_unused) = {
            let (size, sdr, hdr) = gain_map_renditions(&image, &recipe, &full)?;
            // HDR ground at full size: exact zeros and PQ 10-bit code 0.
            (size, sdr, hdr)
        };
        let hdr_full_zero = _hdr_full_unused
            .chunks(3)
            .filter(|p| p.iter().all(|v| *v == 0.0))
            .count();
        let hdr_full_pq0 = _hdr_full_unused
            .chunks(3)
            .filter(|p| p.iter().all(|v| avif_pq_code10(*v) == 0))
            .count();
        drop(_hdr_full_unused);
        let codes: Vec<u16> = sdr_full.iter().map(|v| code16(*v)).collect();
        drop(sdr_full);
        write_raw(&out.join(format!("sdr-full-{tag}.u16")), &codes)?;
        drop(codes);
        let (size_web, sdr_web, hdr_web) = gain_map_renditions(&image, &recipe, &web)?;
        let hdr_web_zero = hdr_web
            .chunks(3)
            .filter(|p| p.iter().all(|v| *v == 0.0))
            .count();
        let hdr_web_pq0 = hdr_web
            .chunks(3)
            .filter(|p| p.iter().all(|v| avif_pq_code10(*v) == 0))
            .count();
        let codes: Vec<u16> = sdr_web.iter().map(|v| code16(*v)).collect();
        write_raw(&out.join(format!("sdr-web-{tag}.u16")), &codes)?;
        write_raw(&out.join(format!("hdr-web-{tag}.f32")), &hdr_web)?;
        // The view at fit: the overview developed as the Develop view does.
        let view = overview.render_display_region(
            &recipe,
            DisplayRegionRequest {
                min: [0, 0],
                max: [overview.width, overview.height],
                stride: 1,
            },
            &AtomicBool::new(false),
        )?;
        write_raw(&out.join(format!("view-fit-{tag}.u8")), &view.rgb)?;
        let (size_fit, sdr_fit, _) = gain_map_renditions(&image, &recipe, &fit)?;
        let fit8: Vec<u8> = sdr_fit
            .iter()
            .map(|v| ((u32::from(code16(*v)) + 128) / 257) as u8)
            .collect();
        write_raw(&out.join(format!("export-fit-{tag}.u8")), &fit8)?;
        let overview_report = relief_gain(&overview, &recipe)?.map(|(r, _)| r);
        let summary = json!({
            "strength": s,
            "report": report,
            "overview_report": overview_report,
            "field_seconds_indicative": field_s,
            "size_full": size_full, "size_web": size_web, "size_fit": size_fit,
            "size_view": view.size,
            "hdr_full_zero_px": hdr_full_zero, "hdr_full_pq0_px": hdr_full_pq0,
            "hdr_web_zero_px": hdr_web_zero, "hdr_web_pq0_px": hdr_web_pq0,
        });
        std::fs::write(
            out.join(format!("report-{tag}.json")),
            serde_json::to_vec_pretty(&summary)?,
        )?;
        println!("{tag}: {}", serde_json::to_string(&summary)?);
    }
    Ok(())
}

/// The 10-bit full-range PQ code of light in nits: SMPTE ST 2084 as the AVIF
/// writer's `pq_encode` has it, then rounding.
fn avif_pq_code10(nits: f32) -> u16 {
    let l = (nits.clamp(0.0, 10_000.0) / 10_000.0).powf(2610.0 / 16384.0);
    let pq = ((3424.0 / 4096.0 + (2413.0 / 128.0) * l) / (1.0 + (2392.0 / 128.0) * l))
        .powf(2523.0 / 32.0);
    (pq.clamp(0.0, 1.0) * 1023.0 + 0.5) as u16
}

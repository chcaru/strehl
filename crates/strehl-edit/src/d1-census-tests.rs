//! D1's whole-picture harness (frontier implementation, 2026-12-10). Ignored:
//! it runs only by hand, on a master named by `STREHL_D1_MASTER`, and writes
//! into the directory `STREHL_D1_OUT`:
//!
//! - `hdr-keyon.f32`: the desktop's default HDR export (Rec.2020, the seeded
//!   ground key when one is measured) before the PQ coding, light in nits,
//!   little-endian f32, row-major RGB. The pixels are the ones
//!   `export_avif_job` codes at full size with no resize, sharpening or scale
//!   bar: the neighbourhood stage, `develop_value` in the HDR domain, then
//!   `hdr_gamut` when the blend switch is on.
//! - `sdr-identity-keyoff.f32`: the desktop's SDR view (sRGB) of the master
//!   with no ground key and the gamut knee forced to the identity, sRGB-coded
//!   values before quantisation, f32 as above.
//! - `keyed.u8`: 1 where the staged sample is exactly zero in all three
//!   channels (membership 1 of the ground key), else 0; absent without a key.
//! - `harness.json`: size, the knee limits the SDR export draws, the key.
//!
//! cargo test --release --locked -p strehl-edit --lib d1_census -- --ignored --nocapture
use crate::{DevelopmentRecipe, OutputColorSpace, load_tiff, measure_ground_key};
use rayon::prelude::*;
use std::io::Write;

#[test]
#[ignore = "by hand: a whole master named by STREHL_D1_MASTER"]
fn d1_census() {
    let master = std::env::var("STREHL_D1_MASTER").expect("STREHL_D1_MASTER");
    let out = std::path::PathBuf::from(std::env::var("STREHL_D1_OUT").expect("STREHL_D1_OUT"));
    std::fs::create_dir_all(&out).unwrap();
    let image = load_tiff(std::path::Path::new(&master)).unwrap();
    let (w, h) = (image.width as usize, image.height as usize);
    let knee = |space| crate::GamutKnee::for_picture(&image, space).limit;
    let limits = [
        knee(OutputColorSpace::Srgb),
        knee(OutputColorSpace::DisplayP3),
        knee(OutputColorSpace::Rec2020),
    ];
    let base = image.baked_recipe.clone().unwrap_or_default();
    let key = measure_ground_key(&image).ok();
    let recipe = match &key {
        Some(k) => DevelopmentRecipe {
            backdrop: Some(k.backdrop),
            ..base
        },
        None => base,
    };
    let staged = image.with_neighbourhood(&recipe);
    let source = staged.as_ref().unwrap_or(&image);
    if staged.is_some() {
        let keyed: Vec<u8> = source
            .pixels
            .par_chunks_exact(3)
            .map(|p| u8::from(p.iter().all(|v| *v == 0.0)))
            .collect();
        std::fs::write(out.join("keyed.u8"), &keyed).unwrap();
    }
    let prepared = recipe.prepare();
    let space = OutputColorSpace::Rec2020;
    let domain = crate::export_pipeline::Domain::Hdr(space, recipe.hdr.reference_white_nits);
    let blend = crate::finish_switches::hdr_gamut_blend();
    let peak = recipe.hdr.peak_nits;
    let mut light = vec![0.0f32; w * h * 3];
    light
        .par_chunks_exact_mut(3)
        .enumerate()
        .for_each(|(i, dst)| {
            let (raw, uv) = source.raw_uv(i);
            let lin = crate::export_pipeline::develop_value(source, &prepared, domain, raw, uv);
            let v = if blend {
                crate::avif::hdr_gamut(lin, peak, space)
            } else {
                lin.map(|v| v.clamp(0.0, peak))
            };
            dst.copy_from_slice(&v);
        });
    write_f32(&out.join("hdr-keyon.f32"), &light);
    // The SDR view with the knee forced to the identity (acceptance step 2 on
    // the desktop's side), no ground key: sRGB-coded values before the 16-bit
    // quantisation, as `display_sample` gives them to the export.
    let plain_recipe = image.baked_recipe.clone().unwrap_or_default();
    let plain = plain_recipe.prepare();
    light
        .par_chunks_exact_mut(3)
        .enumerate()
        .for_each(|(i, dst)| {
            let (raw, uv) = image.raw_uv(i);
            dst.copy_from_slice(&image.display_sample(
                raw,
                uv,
                &plain,
                &crate::GamutKnee::IDENTITY,
            ));
        });
    write_f32(&out.join("sdr-identity-keyoff.f32"), &light);
    let report = serde_json::json!({
        "master": master,
        "width": w,
        "height": h,
        "knee_limit_srgb": limits[0],
        "knee_limit_srgb_bits": format!("{:08x}", limits[0].to_bits()),
        "knee_limit_p3": limits[1],
        "knee_limit_rec2020": limits[2],
        "ground_key": key.is_some(),
        "hdr_blend": blend,
        "peak_nits": peak,
        "reference_white_nits": recipe.hdr.reference_white_nits,
    });
    std::fs::write(
        out.join("harness.json"),
        serde_json::to_vec_pretty(&report).unwrap(),
    )
    .unwrap();
    println!("{report}");
}

fn write_f32(path: &std::path::Path, values: &[f32]) {
    let mut file = std::io::BufWriter::new(std::fs::File::create(path).unwrap());
    for v in values {
        file.write_all(&v.to_le_bytes()).unwrap();
    }
    file.flush().unwrap();
}

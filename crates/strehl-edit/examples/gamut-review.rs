//! GT2/GT3 review on a real master: the gamut knee's census (whole picture
//! and a crop, sRGB and Display P3), before/after crops, the wide-gamut and
//! linear exports, and Glints crops and stage cost.
//!
//! `gamut-review <master.tiff> <recipe.json> <out-dir> <x0> <y0> <w> <h>`
use std::{path::PathBuf, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::*;

fn png(path: &std::path::Path, width: usize, rgb: &[u8]) -> anyhow::Result<()> {
    let height = rgb.len() / 3 / width;
    image::save_buffer(
        path,
        rgb,
        width as u32,
        height as u32,
        image::ExtendedColorType::Rgb8,
    )?;
    Ok(())
}

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    anyhow::ensure!(
        args.len() == 8,
        "gamut-review <master> <recipe> <out> <x0> <y0> <w> <h>"
    );
    let out = PathBuf::from(&args[3]);
    std::fs::create_dir_all(&out)?;
    let n = |i: usize| args[i].parse::<u32>();
    let (x0, y0, w, h) = (n(4)?, n(5)?, n(6)?, n(7)?);
    let crop = [x0, y0, x0 + w, y0 + h];
    let t = Instant::now();
    let image = load_tiff(&PathBuf::from(&args[1]))?;
    println!(
        "load {:.2} s, {} x {}, baseline {:?}",
        t.elapsed().as_secs_f64(),
        image.width,
        image.height,
        image.baseline
    );
    let owner: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&args[2])?)?;
    owner.validate()?;
    for space in [
        OutputColorSpace::Srgb,
        OutputColorSpace::DisplayP3,
        OutputColorSpace::Rec2020,
    ] {
        let t = Instant::now();
        let knee = GamutKnee::for_picture(&image, space);
        let first = t.elapsed().as_secs_f64();
        let t = Instant::now();
        GamutKnee::for_picture(&image, space);
        println!(
            "limit {space:?}: {:.4} (measured {:.3} s, cached {:.6} s)",
            knee.limit,
            first,
            t.elapsed().as_secs_f64()
        );
    }
    for (name, recipe) in [
        ("neutral", DevelopmentRecipe::default()),
        ("owner", owner.clone()),
    ] {
        for space in [OutputColorSpace::Srgb, OutputColorSpace::DisplayP3] {
            let t = Instant::now();
            let whole = gamut_census(&image, &recipe, space, None, 4)?;
            let tw = t.elapsed().as_secs_f64();
            let part = gamut_census(&image, &recipe, space, Some(crop), 1)?;
            println!("{name} {space:?} whole (every 4th) {tw:.2} s: {whole:?}");
            println!("{name} {space:?} crop: {part:?}");
        }
        let (width, before, after) = gamut_crops(&image, &recipe, OutputColorSpace::Srgb, crop)?;
        png(&out.join(format!("{name}-srgb-clip.png")), width, &before)?;
        png(&out.join(format!("{name}-srgb-knee.png")), width, &after)?;
    }
    // Exports with the owner's recipe.
    let cancel = AtomicBool::new(false);
    for (file, space, linear) in [
        ("owner-srgb.tiff", OutputColorSpace::Srgb, false),
        ("owner-p3.tiff", OutputColorSpace::DisplayP3, false),
        ("owner-rec2020-linear.tiff", OutputColorSpace::Rec2020, true),
    ] {
        let path = out.join(file);
        let _ = std::fs::remove_file(&path);
        let settings = ExportSettings {
            format: ExportFormat::Tiff,
            color_space: space,
            hdr: false,
            linear,
            ..Default::default()
        };
        let t = Instant::now();
        export_image(&path, &image, &owner, &settings, &cancel)?;
        println!("export {file}: {:.2} s", t.elapsed().as_secs_f64());
    }
    // The knee's per-pixel cost on a preview-sized picture (every 4th
    // pixel): the same loop with the knee and with the identity.
    {
        use rayon::prelude::*;
        let (pw, ph) = (image.width / 4, image.height / 4);
        let mut pixels = Vec::with_capacity((pw * ph * 3) as usize);
        for y in 0..ph {
            for x in 0..pw {
                let i = ((y * 4 * image.width + x * 4) * 3) as usize;
                pixels.extend_from_slice(&image.pixels[i..i + 3]);
            }
        }
        let preview = LinearImage {
            width: pw,
            height: ph,
            pixels,
            ..image.clone()
        };
        let recipe = owner.without_neighbourhood();
        let prepared = recipe.prepare();
        let knee = GamutKnee::for_picture(&preview, OutputColorSpace::Srgb);
        let run = |k: &GamutKnee| {
            let t = Instant::now();
            let sum: f32 = (0..(pw * ph) as usize)
                .into_par_iter()
                .map(|i| preview.display_pixel_prepared(i, &prepared, k)[2])
                .sum();
            (t.elapsed().as_secs_f64() * 1000.0, sum)
        };
        for round in 0..3 {
            let (a, _) = run(&GamutKnee::IDENTITY);
            let (b, _) = run(&knee);
            println!(
                "preview {pw} x {ph} round {round}: identity {a:.2} ms, knee {b:.2} ms (limit {:.3})",
                knee.limit
            );
        }
        let glints = DevelopmentRecipe {
            glints: Some(0.5),
            ..Default::default()
        };
        for round in 0..3 {
            let t = Instant::now();
            let stage = Neighbourhood::new(&preview, &glints);
            stage.region([0, 0, pw, ph]);
            println!(
                "preview glints stage round {round}: {:.2} ms",
                t.elapsed().as_secs_f64() * 1000.0
            );
        }
    }
    // Glints: crops and the stage's cost.
    for g in [0.0f32, 0.5, 1.0, 1.5] {
        let recipe = DevelopmentRecipe {
            glints: (g != 1.0).then_some(g),
            ..owner.clone()
        };
        let (width, _, after) = gamut_crops(&image, &recipe, OutputColorSpace::Srgb, crop)?;
        png(&out.join(format!("glints-{g:.1}.png")), width, &after)?;
        if g != 1.0 {
            let only = DevelopmentRecipe {
                glints: Some(g),
                ..Default::default()
            };
            let stage = Neighbourhood::new(&image, &only);
            let t = Instant::now();
            let staged = stage.region([0, 0, image.width, image.height]);
            let whole = t.elapsed().as_secs_f64();
            let t = Instant::now();
            stage.region(crop);
            let part = t.elapsed().as_secs_f64();
            let luma = |p: &[f32]| 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2];
            let (mut moved, mut before, mut after) = (0usize, 0.0f64, 0.0f64);
            for (a, b) in staged.chunks(3).zip(image.pixels.chunks(3)) {
                if a != b {
                    moved += 1;
                    before += f64::from(luma(b));
                    after += f64::from(luma(a));
                }
            }
            println!(
                "glints {g}: stage whole {whole:.2} s, crop {part:.3} s, pixels changed {:.3} %, \
                 their mean linear luminance {:.4} -> {:.4}",
                100.0 * moved as f64 / (image.pixels.len() / 3) as f64,
                before / moved.max(1) as f64,
                after / moved.max(1) as f64
            );
        }
    }
    Ok(())
}

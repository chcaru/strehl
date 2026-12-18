//! Review of lane qh-code (quality hunt of 2026-12-18): harnesses that run
//! the export's own staged path on the owner's full masters with the owner's
//! saved recipes (`experiments/quality-hunt-2026-12-18/reviews/qh-code.md`).
//! Research only: nothing here changes a product path. Every test is
//! `#[ignore]` and reads its inputs from the environment:
//!
//! - `QHR_MASTER`: a scene-linear master (read only).
//! - `QHR_RECIPE`: the photograph's `result.strehl-edits.json` (read only);
//!   absent means the default recipe.
//! - `QHR_OUT`: a scratch folder for raw f32 buffers.
//!
//! `cargo test --locked -p strehl-edit --release qhr_ -- --ignored --nocapture --test-threads=1`
use crate::{
    DevelopmentRecipe, ExportFormat, ExportSettings, OutputColorSpace, OutputSharpening, Resize,
    ResizeFilter, load_tiff, recipe::PixelRecipe,
};
use std::sync::atomic::AtomicBool;

/// The owner's Web preset's sharpening (export-presets.json, read 2026-12-18).
const WEB: OutputSharpening = OutputSharpening {
    amount: 0.5,
    radius_px: 0.8,
    threshold: 0.016,
};

fn inputs() -> Option<(crate::LinearImage, DevelopmentRecipe, String)> {
    let master = std::env::var("QHR_MASTER").ok()?;
    let out = std::env::var("QHR_OUT").ok()?;
    let image = load_tiff(std::path::Path::new(&master)).expect("master");
    let recipe = match std::env::var("QHR_RECIPE") {
        Ok(path) => {
            let r: DevelopmentRecipe =
                serde_json::from_slice(&std::fs::read(&path).expect("recipe")).expect("parse");
            r.validate().expect("valid recipe");
            r
        }
        Err(_) => DevelopmentRecipe::default(),
    };
    eprintln!(
        "master {master} {}x{}, baseline {:?}",
        image.width, image.height, image.baseline
    );
    Some((image, recipe, out))
}

fn put(dir: &str, name: &str, size: [u32; 2], v: &[f32]) {
    let bytes: Vec<u8> = v.iter().flat_map(|x| x.to_le_bytes()).collect();
    std::fs::write(format!("{dir}/{name}-{}x{}.f32", size[0], size[1]), bytes).expect("write");
}

/// sRGB transfer continued above 1 (no clamp): the reviewer's own version of
/// the lane's prototype coding, `Y / white`.
fn ext_encode(v: f32) -> f32 {
    let v = v.max(0.0);
    if v <= 0.003_130_8 {
        12.92 * v
    } else {
        1.055 * v.powf(1.0 / 2.4) - 0.055
    }
}

fn ext_decode(c: f32) -> f32 {
    let c = c.max(0.0);
    if c <= 0.040_45 {
        c / 12.92
    } else {
        ((c + 0.055) / 1.055).powf(2.4)
    }
}

fn gaussian(sigma: f32) -> Vec<f32> {
    let r = (3.0 * sigma).ceil().max(1.0) as i32;
    let raw: Vec<f32> = (-r..=r)
        .map(|i| (-((i * i) as f32) / (2.0 * sigma * sigma)).exp())
        .collect();
    let s: f32 = raw.iter().sum();
    raw.into_iter().map(|v| v / s).collect()
}

/// `sharpen.rs` with the detail measured on `ext_encode(Y / white)`.
fn sharpen_sdr_coding(pixels: &mut [f32], size: [u32; 2], s: &OutputSharpening, white: f32) {
    let [w, h] = size.map(|v| v as usize);
    let lum = |p: &[f32]| OutputColorSpace::Rec2020.luminance([p[0], p[1], p[2]]);
    let coded: Vec<f32> = pixels
        .chunks(3)
        .map(|p| ext_encode(lum(p).max(0.0) / white))
        .collect();
    let k = gaussian(s.radius_px);
    let r = (k.len() / 2) as i64;
    let mut rows = vec![0.0f32; w * h];
    for y in 0..h {
        for x in 0..w {
            rows[y * w + x] = k
                .iter()
                .enumerate()
                .map(|(t, kv)| {
                    kv * coded[y * w + (x as i64 + t as i64 - r).clamp(0, w as i64 - 1) as usize]
                })
                .sum();
        }
    }
    let mut blurred = vec![0.0f32; w * h];
    for y in 0..h {
        for (t, kv) in k.iter().enumerate() {
            let sy = (y as i64 + t as i64 - r).clamp(0, h as i64 - 1) as usize;
            for x in 0..w {
                blurred[y * w + x] += kv * rows[sy * w + x];
            }
        }
    }
    for (i, p) in pixels.chunks_mut(3).enumerate() {
        let detail = coded[i] - blurred[i];
        let cored = detail.signum() * (detail.abs() - s.threshold).max(0.0);
        if cored == 0.0 {
            continue;
        }
        let y = lum(p);
        if y.is_nan() || y <= 1e-6 {
            continue;
        }
        let target = ext_decode(coded[i] + s.amount * cored) * white;
        let gain = (target / y).clamp(0.5, 2.0);
        for v in p.iter_mut() {
            *v *= gain;
        }
    }
}

fn web(sharpen: Option<OutputSharpening>, long_edge: u32) -> ExportSettings {
    ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Rec2020,
        hdr: true,
        quality: 100,
        speed: 0,
        resize: Some(Resize {
            long_edge,
            filter: ResizeFilter::Mitchell,
        }),
        sharpen,
        ..Default::default()
    }
}

/// Entry qh-code-01 on a whole master with the owner's recipe: the Web
/// preset's two renditions (SDR sRGB base, HDR Rec.2020 nits) with and
/// without the preset's sharpening, the reviewer's SDR-coded prototype on the
/// HDR rendition, and the preset with sharpening off. Buffers to `QHR_OUT`.
#[test]
#[ignore = "qh-review-code: reads a master, run by hand"]
fn qhr_web_renditions() {
    let Some((image, recipe, out)) = inputs() else {
        eprintln!("QHR_MASTER / QHR_OUT not set; skipped");
        return;
    };
    let long = std::env::var("QHR_LONG_EDGE").map_or(2546, |v| v.parse().expect("long edge"));
    let white = recipe.hdr.reference_white_nits;
    let t = std::time::Instant::now();
    let (size, sdr_plain, hdr_plain) =
        crate::export::gain_map_renditions(&image, &recipe, &web(None, long)).expect("plain");
    let (_, sdr_sharp, hdr_sharp) =
        crate::export::gain_map_renditions(&image, &recipe, &web(Some(WEB), long)).expect("sharp");
    let mut proto = hdr_plain.clone();
    sharpen_sdr_coding(&mut proto, size, &WEB, white);
    eprintln!(
        "renditions {size:?} in {:.1} s, white {white}",
        t.elapsed().as_secs_f32()
    );
    put(&out, "sdr-plain", size, &sdr_plain);
    put(&out, "sdr-sharp", size, &sdr_sharp);
    put(&out, "hdr-plain", size, &hdr_plain);
    put(&out, "hdr-sharp", size, &hdr_sharp);
    put(&out, "hdr-proto", size, &proto);
    // The owner's preset with only its threshold changed (`QHR_THRESHOLD`):
    // the product's own PQ sharpening, no code change.
    if let Ok(t) = std::env::var("QHR_THRESHOLD") {
        let threshold: f32 = t.parse().expect("threshold");
        let s = OutputSharpening { threshold, ..WEB };
        let (_, _, hdr_t) =
            crate::export::gain_map_renditions(&image, &recipe, &web(Some(s), long)).expect("t");
        put(&out, &format!("hdr-pq{t}"), size, &hdr_t);
    }
}

/// Entry qh-code-05 on a whole master with the owner's recipe, native scale:
/// the HDR rendition today (`developed_sample`), with the lane's odd
/// extension, and with the same per-channel curve applied in the output
/// primaries (Rec.2020, the SDR Rec.2020 rendition's own space), against the
/// SDR Rec.2020 rendition and the SDR sRGB view. Writes 5 buffers of a window
/// (`QHR_WINDOW` = x,y,w,h) as linear sRGB (1.0 = reference white) and prints
/// whole-picture statistics over every 3rd pixel.
#[test]
#[ignore = "qh-review-code: reads a master, run by hand"]
fn qhr_hdr_negative_channels() {
    let Some((image, recipe, out)) = inputs() else {
        eprintln!("QHR_MASTER / QHR_OUT not set; skipped");
        return;
    };
    let prepared = recipe.prepare();
    let b = image.baseline.expect("a placed master");
    let c = b.contrast;
    let curve = |linear: f32| -> f32 {
        let x = if linear <= 0.003_130_8 {
            linear * 12.92
        } else {
            1.055 * linear.powf(1.0 / 2.4) - 0.055
        };
        let styled = if x <= 1.0 {
            x + (x * x * (3.0 - 2.0 * x) - x) * c
        } else {
            1.0 + (x - 1.0) * (1.0 - c).max(0.01)
        };
        crate::image::srgb_decode(styled)
    };
    let k2020 = crate::GamutKnee::for_picture(&image, OutputColorSpace::Rec2020);
    let k709 = crate::GamutKnee::for_picture(&image, OutputColorSpace::Srgb);
    let variants = |i: usize| -> [[f32; 3]; 5] {
        let (raw, uv) = image.raw_uv(i);
        let today = image.developed_sample(raw, uv, &prepared);
        let pre = prepared.pixel(b.place(raw), uv);
        let odd = pre.map(|v| if v < 0.0 { -curve(-v) } else { curve(v) });
        let in2020 = OutputColorSpace::Rec2020.to_linear_srgb(
            OutputColorSpace::Rec2020
                .convert_from_linear_srgb(pre)
                .map(|v| if v < 0.0 { v } else { curve(v) }),
        );
        let sdr2020 = OutputColorSpace::Rec2020.to_linear_srgb(
            crate::export_pipeline::develop_value(
                &image,
                &prepared,
                crate::export_pipeline::Domain::Sdr(OutputColorSpace::Rec2020, k2020),
                raw,
                uv,
            )
            .map(crate::color::decode_srgb),
        );
        let sdr709 = image
            .display_sample(raw, uv, &prepared, &k709)
            .map(crate::color::decode_srgb);
        [today, odd, in2020, sdr2020, sdr709]
    };
    // A consistency check of the reimplementation: today's developed value
    // equals `pre` curved per channel with negatives passed.
    let names = ["today", "odd", "in2020", "sdr2020", "sdr709"];
    let n = (image.width * image.height) as usize;
    let (mut vis, mut neg, mut mism) = (0usize, 0usize, 0usize);
    // Per variant: chroma ratio against sdr2020, dE against sdr2020.
    let mut ratio: Vec<Vec<f32>> = vec![Vec::new(); 5];
    let mut de: Vec<Vec<f32>> = vec![Vec::new(); 5];
    let mut ctrl: Vec<Vec<f32>> = vec![Vec::new(); 5];
    for i in (0..n).step_by(3) {
        let v = variants(i);
        let (raw, uv) = image.raw_uv(i);
        let pre = prepared.pixel(b.place(raw), uv);
        let rebuilt = pre.map(|x| if x < 0.0 { x } else { curve(x) });
        if rebuilt
            .iter()
            .zip(&v[0])
            .any(|(a, b)| (a - b).abs() > 1e-6 * (1.0 + b.abs()))
        {
            mism += 1;
        }
        let y = OutputColorSpace::Srgb.luminance(v[0]);
        if !(1.0 / 256.0..=0.6).contains(&y) {
            continue;
        }
        vis += 1;
        let r = oklab(v[3]);
        let cr = (r[1] * r[1] + r[2] * r[2]).sqrt();
        let negative = v[0].iter().any(|x| *x < 0.0);
        neg += usize::from(negative);
        for k in 0..5 {
            let o = oklab(v[k]);
            let co = (o[1] * o[1] + o[2] * o[2]).sqrt();
            let d = 100.0
                * ((o[0] - r[0]).powi(2) + (o[1] - r[1]).powi(2) + (o[2] - r[2]).powi(2)).sqrt();
            if negative {
                ratio[k].push(co / cr.max(1e-6));
                de[k].push(d);
            } else if i % 7 == 0 {
                ctrl[k].push(d);
            }
        }
    }
    let pct = |v: &mut Vec<f32>, p: f64| {
        if v.is_empty() {
            return f32::NAN;
        }
        v.sort_by(f32::total_cmp);
        v[((v.len() - 1) as f64 * p).round() as usize]
    };
    eprintln!("reimplementation mismatches against developed_sample: {mism}");
    eprintln!(
        "sampled every 3rd pixel: {vis} visible under 0.6 of white, {neg} with a negative sRGB channel ({:.2} %)",
        100.0 * neg as f64 / vis.max(1) as f64
    );
    eprintln!(
        "variant | negative px: chroma / sdr2020 p5 p50 p95 | dE x100 vs sdr2020 p50 p95 | control dE p50 p95"
    );
    for k in 0..5 {
        eprintln!(
            "{:8} | {:.3} {:.3} {:.3} | {:.2} {:.2} | {:.2} {:.2}",
            names[k],
            pct(&mut ratio[k], 0.05),
            pct(&mut ratio[k], 0.5),
            pct(&mut ratio[k], 0.95),
            pct(&mut de[k], 0.5),
            pct(&mut de[k], 0.95),
            pct(&mut ctrl[k], 0.5),
            pct(&mut ctrl[k], 0.95),
        );
    }
    if let Ok(win) = std::env::var("QHR_WINDOW") {
        let w: Vec<u32> = win.split(',').map(|v| v.parse().expect("window")).collect();
        let (x0, y0, ww, wh) = (w[0], w[1], w[2], w[3]);
        let mut bufs = vec![Vec::with_capacity((ww * wh * 3) as usize); 5];
        for y in y0..y0 + wh {
            for x in x0..x0 + ww {
                let v = variants((y * image.width + x) as usize);
                for k in 0..5 {
                    bufs[k].extend_from_slice(&v[k]);
                }
            }
        }
        for k in 0..5 {
            put(
                &out,
                &format!("neg-{}-x{x0}-y{y0}", names[k]),
                [ww, wh],
                &bufs[k],
            );
        }
    }
}

/// Entry qh-code-03 on a whole master with the owner's recipe: the desktop's
/// view at `QHR_STRIDE` (SDR codes and its HDR linear texture) against the
/// export resized to the same size (SDR sRGB base and HDR Rec.2020 nits, no
/// sharpening). Buffers to `QHR_OUT`.
#[test]
#[ignore = "qh-review-code: reads a master, run by hand"]
fn qhr_view_against_export() {
    let Some((image, recipe, out)) = inputs() else {
        eprintln!("QHR_MASTER / QHR_OUT not set; skipped");
        return;
    };
    let stride = std::env::var("QHR_STRIDE").map_or(4, |v| v.parse().expect("stride"));
    let view = image
        .render_display_region_mode(
            &recipe,
            crate::DisplayRegionRequest {
                min: [0, 0],
                max: [image.width, image.height],
                stride,
            },
            &AtomicBool::new(false),
            true,
        )
        .expect("view");
    let [vw, vh] = view.size;
    let (size, sdr, hdr) =
        crate::export::gain_map_renditions(&image, &recipe, &web(None, vw.max(vh)))
            .expect("export");
    assert_eq!(size, [vw, vh], "the two are not the same size");
    std::fs::write(format!("{out}/view-sdr-{vw}x{vh}.u8"), &view.rgb).expect("write");
    let lin: Vec<f32> = view
        .rgba_linear
        .chunks(4)
        .flat_map(|p| [p[0], p[1], p[2]])
        .collect();
    put(&out, "view-hdr", size, &lin);
    put(&out, "export-sdr", size, &sdr);
    put(&out, "export-hdr", size, &hdr);
    eprintln!("view stride {stride}: {vw}x{vh}; buffers written");
}

/// The placebo for entry qh-code-03: the export's renditions at full size
/// (no resize, no sharpening), so the export's order (develop, then reduce)
/// can be run with the view's own filter (a box over each display pixel's
/// footprint) and the order's effect separated from the filter's.
#[test]
#[ignore = "qh-review-code: reads a master, run by hand"]
fn qhr_full_renditions() {
    let Some((image, recipe, out)) = inputs() else {
        eprintln!("QHR_MASTER / QHR_OUT not set; skipped");
        return;
    };
    let settings = ExportSettings {
        resize: None,
        ..web(None, 2546)
    };
    let (size, sdr, hdr) =
        crate::export::gain_map_renditions(&image, &recipe, &settings).expect("full");
    put(&out, "full-sdr", size, &sdr);
    put(&out, "full-hdr", size, &hdr);
    eprintln!("full renditions {size:?} written");
}

/// Second look, entry qh-code-06: the ground key's collar on a master with
/// the owner's own recipe and its saved ground key (`QHR_RECIPE` must carry
/// `backdrop.key = ground`). Over `QHR_REGION` (x,y,w,h) writes, per arm,
/// the developed SDR sRGB codes and the HDR luminance in nits (Rec.2020,
/// reference white from the recipe), both from the export's own
/// `develop_value`, and the unkeyed linear luma. Arms: `unkeyed`; `today`
/// (the neighbourhood stage); `p1` the pedestal subtracted before `(1 - m)`;
/// `p2` the membership from the pixel's own blurred light (no disc), the
/// pedestal subtracted; `p2b` the same membership on the sample with its
/// pedestal (the disc's part alone).
#[test]
#[ignore = "qh-review-code: reads a master, run by hand"]
fn qhr_ground_collar() {
    let Some((image, recipe, out)) = inputs() else {
        eprintln!("QHR_MASTER / QHR_OUT not set; skipped");
        return;
    };
    let b = recipe.backdrop.expect("a recipe with a backdrop");
    assert_eq!(b.key, crate::BackdropKey::Ground, "the ground key");
    let r: Vec<u32> = std::env::var("QHR_REGION")
        .expect("QHR_REGION")
        .split(',')
        .map(|v| v.trim().parse().expect("x,y,w,h"))
        .collect();
    let (x0, y0, rw, rh) = (r[0], r[1], r[2] as usize, r[3] as usize);
    eprintln!(
        "backdrop: pedestal {:.8} threshold {:.8} softness {}",
        b.pedestal, b.threshold, b.softness
    );
    let stage = crate::Neighbourhood::new(&image, &recipe);
    let keyed = stage.region([x0, y0, x0 + rw as u32, y0 + rh as u32]);
    let kernel = crate::neighbourhood::GroundKernel::new(image.width.max(image.height));
    let at = [i64::from(x0), i64::from(y0)];
    let own = stage.ground_blurred(at, [rw, rh], b.pedestal, &kernel);
    let disc = stage.ground_key(at, [rw, rh], b.pedestal, &kernel);
    let prepared = recipe.prepare();
    let k709 = crate::GamutKnee::for_picture(&image, OutputColorSpace::Srgb);
    let sdr = crate::export_pipeline::Domain::Sdr(OutputColorSpace::Srgb, k709);
    let hdr = crate::export_pipeline::Domain::Hdr(
        OutputColorSpace::Rec2020,
        recipe.hdr.reference_white_nits,
    );
    let n = rw * rh;
    let names = ["unkeyed", "today", "p1", "p2", "p2b"];
    let mut codes: Vec<Vec<f32>> = vec![Vec::with_capacity(3 * n); names.len()];
    let mut nits: Vec<Vec<f32>> = vec![Vec::with_capacity(n); names.len()];
    let mut luma = Vec::with_capacity(n);
    let mut check = 0usize;
    for y in 0..rh {
        for x in 0..rw {
            let i = y * rw + x;
            let (sx, sy) = (x0 as usize + x, y0 as usize + y);
            let (v, uv) = image.raw_uv(sy * image.width as usize + sx);
            luma.push(crate::recipe::luma(v));
            let k = [keyed[3 * i], keyed[3 * i + 1], keyed[3 * i + 2]];
            let md = b.membership(disc[i]);
            let mo = b.membership(own[i]);
            // Control: today rebuilt from the disc key equals the stage.
            let rebuilt = if md <= 0.0 {
                v
            } else {
                v.map(|c| c * (1.0 - md))
            };
            if rebuilt != k {
                check += 1;
            }
            let arms = [
                v,
                k,
                v.map(|c| (c - b.pedestal) * (1.0 - md)),
                v.map(|c| (c - b.pedestal) * (1.0 - mo)),
                v.map(|c| c * (1.0 - mo)),
            ];
            for (a, s) in arms.iter().enumerate() {
                let c = crate::export_pipeline::develop_value(&image, &prepared, sdr, *s, uv);
                codes[a].extend_from_slice(&c);
                let h = crate::export_pipeline::develop_value(&image, &prepared, hdr, *s, uv);
                nits[a].push(OutputColorSpace::Rec2020.luminance(h));
            }
        }
    }
    eprintln!("control: today rebuilt from the disc key differs from the stage in {check} samples");
    let size = [rw as u32, rh as u32];
    for (a, name) in names.iter().enumerate() {
        put(&out, &format!("collar-sdr-{name}"), size, &codes[a]);
        let bytes: Vec<u8> = nits[a].iter().flat_map(|x| x.to_le_bytes()).collect();
        std::fs::write(format!("{out}/collar-nits-{name}-{rw}x{rh}.f32"), bytes).expect("write");
    }
    let bytes: Vec<u8> = luma.iter().flat_map(|x| x.to_le_bytes()).collect();
    std::fs::write(format!("{out}/collar-luma-{rw}x{rh}.f32"), bytes).expect("write");
    eprintln!("region ({x0}, {y0}) {rw}x{rh} written");
}

/// Second look, entry qh-code-07: a straight and a turned crop of the same
/// rectangle exported through the Web preset's staged path at the Web size
/// (Mitchell to `QHR_LONG_EDGE`, default 2546; no sharpening), and at full
/// size, SDR sRGB codes. `QHR_ANGLE` in degrees (default 0.5).
#[test]
#[ignore = "qh-review-code: reads a master, run by hand"]
fn qhr_turned_crop() {
    let Some((image, recipe, out)) = inputs() else {
        eprintln!("QHR_MASTER / QHR_OUT not set; skipped");
        return;
    };
    let angle: f32 = std::env::var("QHR_ANGLE").map_or(0.5, |v| v.parse().expect("angle"));
    let long = std::env::var("QHR_LONG_EDGE").map_or(2546, |v| v.parse().expect("long edge"));
    for (name, a) in [("straight", 0.0f32), ("turned", angle)] {
        let mut r = recipe.clone();
        r.crop = Some(crate::Crop {
            min: [0.1, 0.1],
            max: [0.9, 0.9],
            angle_deg: a,
        });
        for (scale, resize) in [("web", Some(long)), ("full", None)] {
            let settings = ExportSettings {
                resize: resize.map(|l| Resize {
                    long_edge: l,
                    filter: ResizeFilter::Mitchell,
                }),
                ..web(None, long)
            };
            let (size, s, _) =
                crate::export::gain_map_renditions(&image, &r, &settings).expect("crop");
            put(&out, &format!("crop-{name}-{scale}"), size, &s);
            eprintln!("{name} {scale}: {size:?}");
        }
    }
}

/// OKLab of linear sRGB (Ottosson), sign-preserving cube root.
fn oklab(c: [f32; 3]) -> [f32; 3] {
    let [r, g, b] = c;
    let l = 0.412_221_5 * r + 0.536_332_5 * g + 0.051_445_99 * b;
    let m = 0.211_903_5 * r + 0.680_699_5 * g + 0.107_396_96 * b;
    let s = 0.088_302_46 * r + 0.281_718_85 * g + 0.629_978_7 * b;
    let [l, m, s] = [l, m, s].map(f32::cbrt);
    [
        0.210_454_26 * l + 0.793_617_8 * m - 0.004_072_047 * s,
        1.977_998_5 * l - 2.428_592_2 * m + 0.450_593_7 * s,
        0.025_904_037 * l + 0.782_771_77 * m - 0.808_675_77 * s,
    ]
}

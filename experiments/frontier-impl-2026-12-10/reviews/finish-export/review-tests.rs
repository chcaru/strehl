//! Review of lane finish-export (D5): independent references and checks.
//!
//! Not part of the product. Included for one run by a local, uncommitted
//! line at the end of `crates/strehl-edit/src/export-pipeline.rs`:
//!
//! ```text
//! #[cfg(test)]
//! #[path = "../../../experiments/frontier-impl-2026-12-10/reviews/finish-export/review-tests.rs"]
//! mod review_finish;
//! ```
//!
//! Every test here is `#[ignore]`; run with
//! `cargo test --release --locked -p strehl-edit --lib review_finish -- --ignored --nocapture`.
//! `review_reference` needs `REVIEW_MASTER`, `REVIEW_RECIPE`, `REVIEW_OUT`
//! and `REVIEW_LONG` (long edge).
use super::*;
use crate::{
    DevelopmentRecipe, DisplayBaseline, ExportFormat, ExportSettings, ImageOrigin,
    OutputSharpening, ResizeFilter,
};
use std::io::Write;

/// Exact-footprint box reduction of interleaved RGB: output pixel `o` covers
/// source `[o * s, (o + 1) * s)` on each axis, every source pixel weighted by
/// its overlap. This is the "average over each reduced pixel's footprint".
fn box_reduce(src: &[f32], from: [u32; 2], to: [u32; 2]) -> Vec<f32> {
    fn weights(n_src: usize, n_dst: usize) -> Vec<(usize, Vec<f64>)> {
        let s = n_src as f64 / n_dst as f64;
        (0..n_dst)
            .map(|o| {
                let a = o as f64 * s;
                let b = ((o + 1) as f64 * s).min(n_src as f64);
                let first = a.floor() as usize;
                let last = (b.ceil() as usize).min(n_src);
                let w: Vec<f64> = (first..last)
                    .map(|i| (b.min(i as f64 + 1.0) - a.max(i as f64)).max(0.0))
                    .collect();
                let sum: f64 = w.iter().sum();
                (first, w.into_iter().map(|v| v / sum).collect())
            })
            .collect()
    }
    let [sw, sh] = from.map(|v| v as usize);
    let [dw, dh] = to.map(|v| v as usize);
    let wx = weights(sw, dw);
    let wy = weights(sh, dh);
    // Horizontal pass.
    let mut rows = vec![0.0f32; dw * sh * 3];
    rows.par_chunks_mut(dw * 3).enumerate().for_each(|(y, out)| {
        let line = &src[y * sw * 3..(y + 1) * sw * 3];
        for (o, (first, w)) in wx.iter().enumerate() {
            let mut acc = [0.0f64; 3];
            for (k, &wk) in w.iter().enumerate() {
                let i = (first + k) * 3;
                for c in 0..3 {
                    acc[c] += wk * f64::from(line[i + c]);
                }
            }
            for c in 0..3 {
                out[o * 3 + c] = acc[c] as f32;
            }
        }
    });
    // Vertical pass.
    let mut out = vec![0.0f32; dw * dh * 3];
    out.par_chunks_mut(dw * 3).enumerate().for_each(|(o, line)| {
        let (first, w) = &wy[o];
        let mut acc = vec![0.0f64; dw * 3];
        for (k, &wk) in w.iter().enumerate() {
            let r = &rows[(first + k) * dw * 3..(first + k + 1) * dw * 3];
            for (a, &v) in acc.iter_mut().zip(r) {
                *a += wk * f64::from(v);
            }
        }
        for (d, a) in line.iter_mut().zip(acc) {
            *d = a as f32;
        }
    });
    out
}

/// Per reduced pixel, over the source pixels whose centre lies in its
/// footprint: the largest and smallest display-linear luminance, and the
/// standard deviation of sRGB-coded luminance (texture).
fn footprint_stats(lin: &[f32], from: [u32; 2], to: [u32; 2]) -> (Vec<f32>, Vec<f32>, Vec<f32>) {
    let [sw, sh] = from.map(|v| v as usize);
    let [dw, dh] = to.map(|v| v as usize);
    let sx = sw as f64 / dw as f64;
    let sy = sh as f64 / dh as f64;
    let cols: Vec<usize> = (0..sw)
        .map(|x| (((x as f64 + 0.5) / sx) as usize).min(dw - 1))
        .collect();
    let mut max = vec![0.0f32; dw * dh];
    let mut min = vec![0.0f32; dw * dh];
    let mut std = vec![0.0f32; dw * dh];
    max.par_chunks_mut(dw)
        .zip(min.par_chunks_mut(dw))
        .zip(std.par_chunks_mut(dw))
        .enumerate()
        .for_each(|(o, ((mx, mn), sd))| {
            let y0 = ((o as f64 * sy - 0.5).ceil().max(0.0)) as usize;
            let y1 = ((((o + 1) as f64) * sy - 0.5).ceil() as usize).min(sh);
            let mut hi = vec![f32::NEG_INFINITY; dw];
            let mut lo = vec![f32::INFINITY; dw];
            let mut s1 = vec![0.0f64; dw];
            let mut s2 = vec![0.0f64; dw];
            let mut n = vec![0.0f64; dw];
            for y in y0..y1 {
                for x in 0..sw {
                    let p = &lin[(y * sw + x) * 3..(y * sw + x) * 3 + 3];
                    let l = 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2];
                    let c = cols[x];
                    hi[c] = hi[c].max(l);
                    lo[c] = lo[c].min(l);
                    let e = f64::from(crate::image::srgb_encode(l));
                    s1[c] += e;
                    s2[c] += e * e;
                    n[c] += 1.0;
                }
            }
            for c in 0..dw {
                mx[c] = hi[c];
                mn[c] = lo[c];
                let m = s1[c] / n[c].max(1.0);
                sd[c] = ((s2[c] / n[c].max(1.0) - m * m).max(0.0)).sqrt() as f32;
            }
        });
    (max, min, std)
}

fn write_f32(path: &std::path::Path, v: &[f32]) {
    let mut f = std::io::BufWriter::new(std::fs::File::create(path).unwrap());
    for x in v {
        f.write_all(&x.to_le_bytes()).unwrap();
    }
}

/// The references for one master at one reduced size, SDR (sRGB) and HDR
/// (Rec.2020 nits, after the encoder's own gamut step):
/// - `*-scene.f32`: the post-neighbourhood scene-linear master averaged over
///   each reduced pixel's exact footprint, then developed at its centre
///   (the root's reference).
/// - `*-display.f32`: the full-size developed picture averaged over the same
///   footprint in display light (what the full picture looks like viewed
///   smaller), SDR re-coded with the sRGB curve.
/// - `*-tent.f32`: the lane's `develop_reduced` alone (tent, developed; no
///   compensation, no hold, no sharpening).
/// - `fp-max.f32`, `fp-min.f32`: footprint max and min of the full-size SDR
///   display-linear luminance; `fp-std.f32`: footprint std of its coded luma.
#[test]
#[ignore]
fn review_reference() {
    let var = |k: &str| std::env::var(k).unwrap_or_else(|_| panic!("{k} unset"));
    let master = std::path::PathBuf::from(var("REVIEW_MASTER"));
    let recipe: DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(var("REVIEW_RECIPE")).unwrap()).unwrap();
    let out = std::path::PathBuf::from(var("REVIEW_OUT"));
    let long: u32 = var("REVIEW_LONG").parse().unwrap();
    std::fs::create_dir_all(&out).unwrap();
    let t = std::time::Instant::now();
    let image = crate::load_tiff(&master).unwrap();
    let resize = crate::Resize {
        long_edge: long,
        filter: ResizeFilter::Mitchell,
    };
    let layout = Layout::new(&image, recipe.crop.as_ref(), Some(&resize)).unwrap();
    assert!(
        matches!(layout.geometry, Geometry::Full),
        "reference written for uncropped recipes only"
    );
    let [ow, oh] = layout.output;
    let from = [image.width, image.height];
    let knee_srgb = crate::gamut::GamutKnee::for_picture(&image, OutputColorSpace::Srgb);
    let neighbour = image.with_neighbourhood(&recipe);
    let source: &LinearImage = neighbour.as_ref().unwrap_or(&image);
    let prepared = recipe.prepare();
    let cancel = AtomicBool::new(false);
    let sdr = Domain::Sdr(OutputColorSpace::Srgb, knee_srgb);
    let hdr = Domain::Hdr(OutputColorSpace::Rec2020, recipe.hdr.reference_white_nits);
    let peak = recipe.hdr.peak_nits;
    let blend = crate::finish_switches::hdr_gamut_blend();
    let gamut = |p: [f32; 3]| {
        if blend {
            crate::avif::hdr_gamut(p, peak, OutputColorSpace::Rec2020)
        } else {
            p.map(|v| v.clamp(0.0, peak))
        }
    };
    eprintln!("loaded and staged in {:.1} s", t.elapsed().as_secs_f64());

    // Scene reference: box in scene-linear light, then develop at the centre.
    let scene = box_reduce(&source.pixels, from, [ow, oh]);
    let develop_at = |domain: Domain| -> Vec<f32> {
        let mut v = scene.clone();
        v.par_chunks_mut(ow as usize * 3)
            .enumerate()
            .for_each(|(y, row)| {
                for (x, p) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                    let uv = layout.uv_at(
                        source,
                        (x as f64 + 0.5) * f64::from(from[0]) / f64::from(ow),
                        (y as f64 + 0.5) * f64::from(from[1]) / f64::from(oh),
                    );
                    let d = develop_value(source, &prepared, domain, *p, uv);
                    *p = if matches!(domain, Domain::Hdr(..)) {
                        gamut(d)
                    } else {
                        d
                    };
                }
            });
        v
    };
    write_f32(&out.join("sdr-scene.f32"), &develop_at(sdr));
    write_f32(&out.join("hdr-scene.f32"), &develop_at(hdr));
    drop(scene);

    // Display reference: develop at full size, box in display light.
    let full = Layout::new(source, None, None).unwrap();
    let mut b = develop_buffer(source, &prepared, sdr, &full, None, &cancel).unwrap();
    b.make_linear();
    let (mx, mn, sd) = footprint_stats(&b.pixels, from, [ow, oh]);
    write_f32(&out.join("fp-max.f32"), &mx);
    write_f32(&out.join("fp-min.f32"), &mn);
    write_f32(&out.join("fp-std.f32"), &sd);
    let reduced = box_reduce(&b.pixels, from, [ow, oh]);
    let coded: Vec<f32> = reduced
        .iter()
        .map(|&v| crate::image::srgb_encode(v))
        .collect();
    write_f32(&out.join("sdr-display.f32"), &coded);
    drop(b);
    let h = develop_buffer(source, &prepared, hdr, &full, None, &cancel).unwrap();
    let mut reduced = box_reduce(&h.pixels, from, [ow, oh]);
    drop(h);
    reduced
        .as_chunks_mut::<3>()
        .0
        .iter_mut()
        .for_each(|p| *p = gamut(*p));
    write_f32(&out.join("hdr-display.f32"), &reduced);

    // The lane's develop_reduced alone.
    let t1 = develop_reduced(source, &prepared, sdr, &layout, &cancel).unwrap();
    write_f32(&out.join("sdr-tent.f32"), &t1.pixels);
    let mut t2 = develop_reduced(source, &prepared, hdr, &layout, &cancel).unwrap();
    t2.pixels
        .as_chunks_mut::<3>()
        .0
        .iter_mut()
        .for_each(|p| *p = gamut(*p));
    write_f32(&out.join("hdr-tent.f32"), &t2.pixels);
    std::fs::write(
        out.join("meta.json"),
        format!(
            "{{\"width\": {ow}, \"height\": {oh}, \"source\": [{}, {}], \"hdr_blend\": {blend}, \"peak\": {peak}, \"white\": {}}}",
            from[0], from[1], recipe.hdr.reference_white_nits
        ),
    )
    .unwrap();
    eprintln!("done in {:.1} s", t.elapsed().as_secs_f64());
}

fn test_image(width: u32, height: u32, pixel: impl Fn(u32, u32) -> [f32; 3]) -> LinearImage {
    let mut pixels = Vec::with_capacity(width as usize * height as usize * 3);
    for y in 0..height {
        for x in 0..width {
            pixels.extend(pixel(x, y));
        }
    }
    LinearImage {
        width,
        height,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(DisplayBaseline {
            black: 0.0,
            white: 1.0,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: Some(0.8),
        }),
        baked_recipe: None,
    }
}

/// The staged SDR buffer of one order, coded sRGB, through the product's own
/// functions (as the lane's tests do).
fn staged(img: &LinearImage, long: u32, linear_first: bool, sharpen: Option<OutputSharpening>) -> Buffer {
    let recipe = DevelopmentRecipe::default();
    let prepared = recipe.prepare();
    let domain = Domain::Sdr(OutputColorSpace::Srgb, img.srgb_knee());
    let resize = crate::Resize {
        long_edge: long,
        filter: ResizeFilter::Mitchell,
    };
    let layout = Layout::new(img, None, Some(&resize)).unwrap();
    let stages = Stages {
        filter: ResizeFilter::Mitchell,
        sharpen,
        scale_bar: None,
        linear_first,
    };
    let cancel = AtomicBool::new(false);
    let mut b = if linear_first {
        develop_reduced(img, &prepared, domain, &layout, &cancel).unwrap()
    } else {
        develop_buffer(img, &prepared, domain, &layout, None, &cancel).unwrap()
    };
    run_stages(&mut b, &layout, &stages, domain, &cancel).unwrap();
    b
}

/// Amplitude of the fundamental at `f` cycles per pixel along x, fitted by
/// least squares over rows and columns away from the borders (green channel,
/// coded).
fn fundamental(b: &Buffer, f: f64, margin: usize) -> f64 {
    let [w, h] = b.size.map(|v| v as usize);
    let (mut ss, mut sc, mut n) = (0.0f64, 0.0f64, 0.0f64);
    let mut mean = 0.0f64;
    let mut cnt = 0.0;
    for y in margin.min(h / 2)..h - margin.min(h / 2) {
        for x in margin..w - margin {
            mean += f64::from(b.coded(y * w + x)[1]);
            cnt += 1.0;
        }
    }
    mean /= cnt;
    for y in margin.min(h / 2)..h - margin.min(h / 2) {
        for x in margin..w - margin {
            let v = f64::from(b.coded(y * w + x)[1]) - mean;
            let phase = 2.0 * std::f64::consts::PI * f * (x as f64 + 0.5);
            ss += v * phase.sin();
            sc += v * phase.cos();
            n += 1.0;
        }
    }
    2.0 * (ss * ss + sc * sc).sqrt() / n
}

/// Transfer through the whole chain at reduction 3.7 (the spec's acceptance:
/// within 0.05 of Mitchell with default sharpening to 0.375 cycles per output
/// px). Truth: the same sinusoid rendered directly at the output size
/// (developed from a scene-linear sinusoid sampled at output pixel centres,
/// with the footprint box removed so a transfer of 1 is "no loss"). Reported
/// as output amplitude over the direct rendering's amplitude.
#[test]
#[ignore]
fn review_transfer() {
    let (sw, sh, dw) = (2368u32, 64u32, 640u32); // 3.7 to 1
    let ratio = f64::from(sw) / f64::from(dw);
    let base = 0.09f32; // about mid-grey after development
    eprintln!("amplitude | f | Mitchell | Mitchell+sharp | linear-first | linear-first+sharp | no hold +sharp");
    for &m in &[0.2f32, 0.6] {
        for &f in &[0.125f64, 0.25, 0.375] {
            let img = test_image(sw, sh, |x, _| {
                let phase = 2.0 * std::f64::consts::PI * f * (f64::from(x) + 0.5) / ratio;
                [base * (1.0 + m * phase.sin() as f32); 3]
            });
            // Direct rendering at output size: develop the scene sinusoid at
            // each output centre (no averaging), the "transfer 1" reference.
            let direct = {
                let small = test_image(dw, 17, |x, _| {
                    let phase = 2.0 * std::f64::consts::PI * f * (f64::from(x) + 0.5);
                    [base * (1.0 + m * phase.sin() as f32); 3]
                });
                let recipe = DevelopmentRecipe::default();
                let domain = Domain::Sdr(OutputColorSpace::Srgb, small.srgb_knee());
                let layout = Layout::new(&small, None, None).unwrap();
                develop_buffer(&small, &recipe.prepare(), domain, &layout, None, &AtomicBool::new(false)).unwrap()
            };
            let a0 = fundamental(&direct, f, 16);
            let sharp = Some(OutputSharpening::default());
            // Linear-first with sharpening but without the hold: the lane's
            // chain minus hold_local_range, rebuilt here.
            let no_hold = {
                let recipe = DevelopmentRecipe::default();
                let prepared = recipe.prepare();
                let domain = Domain::Sdr(OutputColorSpace::Srgb, img.srgb_knee());
                let resize = crate::Resize { long_edge: dw, filter: ResizeFilter::Mitchell };
                let layout = Layout::new(&img, None, Some(&resize)).unwrap();
                let cancel = AtomicBool::new(false);
                let mut b = develop_reduced(&img, &prepared, domain, &layout, &cancel).unwrap();
                b.make_linear();
                let space = OutputColorSpace::Srgb;
                crate::sharpen::sharpen(&mut b.pixels, b.size, &TENT_COMPENSATION, crate::sharpen::Coding::Srgb, |p| space.luminance(p), &cancel).unwrap();
                crate::sharpen::sharpen(&mut b.pixels, b.size, &OutputSharpening::default(), crate::sharpen::Coding::Srgb, |p| space.luminance(p), &cancel).unwrap();
                fundamental(&b, f, 16) / a0
            };
            let st = |lf: bool, s: Option<OutputSharpening>| {
                fundamental(&staged(&img, dw, lf, s), f, 16) / a0
            };
            eprintln!(
                "m {m} | f {f} | {:.3} | {:.3} | {:.3} | {:.3} | {:.3}   (direct coded amplitude {a0:.4})",
                st(false, None),
                st(false, sharp),
                st(true, None),
                st(true, sharp),
                no_hold
            );
        }
    }
}

/// Saturation through the hold: a saturated cyan texture (constant hue,
/// varying light), reduced and sharpened by the owner's preset. The
/// sharpening applies one gain per pixel (hue and saturation kept); the hold
/// then clamps each channel on its own. Counts pixels whose chroma ratio
/// (max - min) / max moves by more than 1 % against the unsharpened copy.
#[test]
#[ignore]
fn review_hold_and_saturation() {
    // Blocks of 7 source px (about two output px) at random levels from
    // 0.005 to 0.3: texture well above the sharpening's coring.
    let img = test_image(1480, 400, |x, y| {
        let (bx, by) = (x / 7, y / 7);
        let hash = (bx.wrapping_mul(2_654_435_761) ^ by.wrapping_mul(40_503)).wrapping_mul(2_246_822_519) >> 20;
        let t = 0.005 + 0.3 * ((hash % 1000) as f32 / 999.0).powi(2);
        [t * 0.15, t * 0.9, t * 1.0]
    });
    let sharp = Some(OutputSharpening::default());
    let chroma = |p: [f32; 3]| {
        let mx = p[0].max(p[1]).max(p[2]);
        let mn = p[0].min(p[1]).min(p[2]);
        if mx > 1e-4 { (mx - mn) / mx } else { 0.0 }
    };
    for lf in [false, true] {
        let mut plain = staged(&img, 400, lf, None);
        let mut sharpened = staged(&img, 400, lf, sharp);
        plain.make_linear();
        sharpened.make_linear();
        let n = plain.pixels.len() / 3;
        let (mut moved, mut lower, mut sum) = (0usize, 0usize, 0.0f64);
        for i in 0..n {
            let a = chroma([plain.pixels[i * 3], plain.pixels[i * 3 + 1], plain.pixels[i * 3 + 2]]);
            let b = chroma([sharpened.pixels[i * 3], sharpened.pixels[i * 3 + 1], sharpened.pixels[i * 3 + 2]]);
            if (a - b).abs() > 0.01 * a.max(1e-6) {
                moved += 1;
            }
            if b < a - 0.01 * a {
                lower += 1;
            }
            sum += f64::from(b - a);
        }
        eprintln!(
            "linear_first {lf}: chroma moved >1 % on {moved} of {n} pixels ({lower} lower); mean change {:.5}",
            sum / n as f64
        );
    }
}

/// The shared boundary between the desktop and the CLI example: the desktop
/// calls `export_image_with` with its extras (scale calibration, date; no
/// coverage for a reduced copy), the example calls `export_image`; the
/// Export station's canvas calls `render_export_preview`. Run with the
/// switch set in the process environment. Writes two PNGs and compares
/// their decoded pixels, and the preview against the PNG's codes reduced to
/// 8 bits as the preview reduces them.
#[test]
#[ignore]
fn review_boundary() {
    let on = crate::finish_switches::resize_linear_first();
    eprintln!("STREHL_RESIZE_ORDER read as linear-first: {on}");
    let img = test_image(900, 600, |x, y| {
        let t = 0.02 + 0.2 * ((((x * 37 + y * 101) % 23) as f32 / 22.0).powi(3));
        if (x * 13 + y * 7) % 97 == 0 { [3.0, 2.5, 0.6] } else { [t, t * 0.8, t * 0.5] }
    });
    let recipe = DevelopmentRecipe::default();
    let settings = ExportSettings {
        format: ExportFormat::Png,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        resize: Some(crate::Resize { long_edge: 256, filter: ResizeFilter::Mitchell }),
        sharpen: Some(OutputSharpening::default()),
        ..Default::default()
    };
    let dir = std::env::temp_dir().join(format!("strehl-review-boundary-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let a = dir.join("example.png");
    let b = dir.join("desktop.png");
    let cancel = AtomicBool::new(false);
    let ra = crate::export_image(&a, &img, &recipe, &settings, &cancel).unwrap();
    let extras = crate::ExportExtras {
        um_per_px: Some(2.5),
        ..Default::default()
    };
    let rb = crate::export_image_with(&b, &img, &recipe, &settings, &extras, &cancel).unwrap();
    assert_eq!(ra.resized_linear_first, on);
    assert_eq!(rb.resized_linear_first, on);
    let da = ::image::open(&a).unwrap().into_rgb16();
    let db = ::image::open(&b).unwrap().into_rgb16();
    assert_eq!(da.as_raw(), db.as_raw(), "desktop and example pixels differ");
    let preview = crate::render_export_preview(&img, &recipe, &settings, &extras, &cancel)
        .unwrap()
        .unwrap();
    let want: Vec<u8> = da
        .as_raw()
        .iter()
        .map(|&v| crate::dither::code8_from16(v, 0, 0, false))
        .collect();
    assert!(!crate::finish_switches::dither_on());
    assert_eq!(preview.rgb, want, "the canvas differs from the file");
    eprintln!(
        "example and desktop calls: {} pixels equal; canvas equals the file; report flag {}",
        da.as_raw().len() / 3,
        rb.resized_linear_first
    );
    std::fs::remove_dir_all(&dir).unwrap();
}

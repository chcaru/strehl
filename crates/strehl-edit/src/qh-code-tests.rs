//! Quality hunt of 2026-12-18, lane qh-code: failing inputs for the export's
//! output sharpening on the HDR path (`experiments/quality-hunt-2026-12-18/qh-code.md`,
//! entry qh-code-01). Research only: nothing here changes a product path.
//!
//! Run with `cargo test --locked -p strehl-edit qh_code -- --ignored --nocapture`.
//! The real-crop test reads `QH_MASTER_CROP` (a crop of a scene-linear master
//! written by `experiments/quality-hunt-2026-12-18/qh-code/crop.py`) and is
//! skipped without it.
use crate::{
    DevelopmentRecipe, ExportFormat, ExportSettings, OutputColorSpace, OutputSharpening, Resize,
    ResizeFilter, load_tiff,
    sharpen::{Coding, sharpen},
};
use std::sync::atomic::AtomicBool;

/// The owner's Web preset's sharpening (export-presets.json, 2026-12-18).
const WEB: OutputSharpening = OutputSharpening {
    amount: 0.5,
    radius_px: 0.8,
    threshold: 0.016,
};
/// `HdrSettings::default().reference_white_nits`: where SDR's 1.0 lands.
const WHITE: f32 = 203.0;

/// A grey texture: luminance `m * exp(a * sin(2 pi x / period))` along x,
/// `w x h`, as interleaved RGB.
fn texture(m: f32, a: f32, period: f32, w: usize, h: usize) -> Vec<f32> {
    let mut v = vec![0.0f32; w * h * 3];
    for y in 0..h {
        for x in 0..w {
            let l = m * (a * (std::f32::consts::TAU * x as f32 / period).sin()).exp();
            v[(y * w + x) * 3..(y * w + x) * 3 + 3].copy_from_slice(&[l; 3]);
        }
    }
    v
}

/// The texture's log-amplitude after sharpening over before, on the middle
/// row away from the borders.
fn ln_gain(before: &[f32], after: &[f32], w: usize, h: usize) -> f32 {
    let row = h / 2;
    let span = |v: &[f32]| {
        let (mut lo, mut hi) = (f32::MAX, f32::MIN);
        for x in 8..w - 8 {
            let l = v[(row * w + x) * 3 + 1].ln();
            lo = lo.min(l);
            hi = hi.max(l);
        }
        hi - lo
    };
    span(after) / span(before)
}

fn run(pixels: &mut [f32], w: usize, h: usize, coding: Coding, space: OutputColorSpace) {
    sharpen(
        pixels,
        [w as u32, h as u32],
        &WEB,
        coding,
        |p| space.luminance(p),
        &AtomicBool::new(false),
    )
    .expect("sharpen");
}

/// Extended sRGB coding of `y / white` (the SDR curve continued above 1):
/// the prototype's detail measure for HDR, so the threshold and amount mean
/// on an HDR export what they mean on the SDR export of the same picture.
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

/// The prototype: `sharpen` with its detail measured on `ext_encode(Y / white)`
/// in place of PQ. Same blur, coring, amount and gain clamp.
fn sharpen_srgb_equivalent(pixels: &mut [f32], w: usize, h: usize, space: OutputColorSpace) {
    let sigma = WEB.radius_px;
    let radius = (3.0 * sigma).ceil().max(1.0) as i64;
    let raw: Vec<f32> = (-radius..=radius)
        .map(|i| (-((i * i) as f32) / (2.0 * sigma * sigma)).exp())
        .collect();
    let sum: f32 = raw.iter().sum();
    let k: Vec<f32> = raw.into_iter().map(|v| v / sum).collect();
    let coded: Vec<f32> = pixels
        .chunks(3)
        .map(|p| ext_encode(space.luminance([p[0], p[1], p[2]]).max(0.0) / WHITE))
        .collect();
    let mut rows = vec![0.0f32; w * h];
    for y in 0..h {
        for x in 0..w {
            rows[y * w + x] = k
                .iter()
                .enumerate()
                .map(|(t, kv)| {
                    kv * coded[y * w + (x as i64 + t as i64 - radius).clamp(0, w as i64 - 1) as usize]
                })
                .sum();
        }
    }
    let mut blurred = vec![0.0f32; w * h];
    for y in 0..h {
        for (t, kv) in k.iter().enumerate() {
            let sy = (y as i64 + t as i64 - radius).clamp(0, h as i64 - 1) as usize;
            for x in 0..w {
                blurred[y * w + x] += kv * rows[sy * w + x];
            }
        }
    }
    for (i, p) in pixels.chunks_mut(3).enumerate() {
        let (l, b) = (coded[i], blurred[i]);
        let detail = l - b;
        let cored = detail.signum() * (detail.abs() - WEB.threshold).max(0.0);
        if cored == 0.0 {
            continue;
        }
        let y = space.luminance([p[0], p[1], p[2]]);
        if y.is_nan() || y <= 1e-6 {
            continue;
        }
        let target = ext_decode(l + WEB.amount * cored) * WHITE;
        let gain = (target / y).clamp(0.5, 2.0);
        for v in p.iter_mut() {
            *v *= gain;
        }
    }
}

/// qh-code-01, the smallest failing input: the same grey texture, sharpened
/// as the SDR export does (display-linear, sRGB-coded detail) and as the HDR
/// export does (the same picture in nits, `x WHITE`, PQ-coded detail). The
/// owner's Web preset is HDR. Fails today: the HDR export sharpens less, and
/// not at all below a contrast the SDR export does sharpen.
#[test]
#[ignore = "qh-code: a failing input, run by hand"]
fn qh_code_hdr_sharpening_matches_sdr_on_the_same_texture() {
    let (w, h) = (96usize, 16usize);
    let mut worst = 0.0f32;
    eprintln!("level  ln-amp  period | SDR gain | HDR gain (today) | HDR gain (prototype)");
    for m in [0.02f32, 0.05, 0.18, 0.5] {
        for a in [0.03f32, 0.06, 0.12, 0.25] {
            for period in [4.0f32, 8.0] {
                let sdr0 = texture(m, a, period, w, h);
                let mut sdr = sdr0.clone();
                run(&mut sdr, w, h, Coding::Srgb, OutputColorSpace::Srgb);
                let hdr0: Vec<f32> = sdr0.iter().map(|v| v * WHITE).collect();
                let mut hdr = hdr0.clone();
                run(&mut hdr, w, h, Coding::Pq, OutputColorSpace::Rec2020);
                let mut proto = hdr0.clone();
                sharpen_srgb_equivalent(&mut proto, w, h, OutputColorSpace::Rec2020);
                let (gs, gh, gp) = (
                    ln_gain(&sdr0, &sdr, w, h),
                    ln_gain(&hdr0, &hdr, w, h),
                    ln_gain(&hdr0, &proto, w, h),
                );
                eprintln!(
                    "{m:5.2}  {a:5.2}  {period:4.0}   | {gs:8.4} | {gh:16.4} | {gp:8.4}"
                );
                worst = worst.max((gs - gh).abs());
            }
        }
    }
    assert!(
        worst <= 0.02,
        "the HDR export's sharpening differs from the SDR export's on the same texture by up to \
         {worst:.3} in log-amplitude gain"
    );
}

/// qh-code-01 on a real crop: the owner's Web preset (resize by 2546 / 9504,
/// Mitchell, sharpen 0.5 / 0.8 px / 0.016) on a crop of a master, both
/// renditions (SDR sRGB base, HDR Rec.2020 nits), with and without the
/// sharpening; and the prototype on the HDR rendition. Prints what each
/// sharpening moved. Skipped without `QH_MASTER_CROP`.
#[test]
#[ignore = "qh-code: reads a crop of a master, run by hand"]
fn qh_code_web_preset_sharpening_on_a_master_crop() {
    let Ok(path) = std::env::var("QH_MASTER_CROP") else {
        eprintln!("QH_MASTER_CROP not set; skipped");
        return;
    };
    let image = load_tiff(std::path::Path::new(&path)).expect("crop");
    let long = image.width.max(image.height);
    let edge = ((f64::from(long) * 2546.0 / 9504.0).round() as u32).max(16);
    let recipe = DevelopmentRecipe::default();
    let settings = |sharpen: Option<OutputSharpening>| ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Rec2020,
        hdr: true,
        quality: 100,
        speed: 0,
        resize: Some(Resize {
            long_edge: edge,
            filter: ResizeFilter::Mitchell,
        }),
        sharpen,
        ..Default::default()
    };
    let (size, sdr_plain, hdr_plain) =
        crate::export::gain_map_renditions(&image, &recipe, &settings(None)).expect("plain");
    let (_, sdr_sharp, hdr_sharp) =
        crate::export::gain_map_renditions(&image, &recipe, &settings(Some(WEB))).expect("sharp");
    let (w, h) = (size[0] as usize, size[1] as usize);
    let mut proto = hdr_plain.clone();
    sharpen_srgb_equivalent(&mut proto, w, h, OutputColorSpace::Rec2020);
    // Luminance of SDR coded values (sRGB primaries) and of HDR nits
    // (Rec.2020 primaries).
    let y_sdr = |v: &[f32], i: usize| {
        let d = |c: f32| crate::color::decode_srgb(c);
        OutputColorSpace::Srgb.luminance([d(v[3 * i]), d(v[3 * i + 1]), d(v[3 * i + 2])])
    };
    let y_hdr = |v: &[f32], i: usize| {
        OutputColorSpace::Rec2020.luminance([v[3 * i], v[3 * i + 1], v[3 * i + 2]]) / WHITE
    };
    let stats = |a: &dyn Fn(usize) -> f32, b: &dyn Fn(usize) -> f32| {
        let (mut n, mut moved, mut ss) = (0usize, 0usize, 0.0f64);
        for i in 0..w * h {
            let (p, q) = (a(i), b(i));
            // Visible picture only: over 1/256 of reference white.
            if p <= 1.0 / 256.0 || q <= 0.0 {
                continue;
            }
            let d = (q / p).ln();
            n += 1;
            if d.abs() > 0.005 {
                moved += 1;
            }
            ss += f64::from(d) * f64::from(d);
        }
        (n, moved as f64 / n.max(1) as f64, (ss / n.max(1) as f64).sqrt())
    };
    let sdr = stats(&|i| y_sdr(&sdr_plain, i), &|i| y_sdr(&sdr_sharp, i));
    let hdr = stats(&|i| y_hdr(&hdr_plain, i), &|i| y_hdr(&hdr_sharp, i));
    let pro = stats(&|i| y_hdr(&hdr_plain, i), &|i| y_hdr(&proto, i));
    eprintln!("crop {path}: {}x{} -> {w}x{h}", image.width, image.height);
    eprintln!("rendition            | pixels | moved > 0.5 % | rms d ln Y");
    for (name, (n, f, r)) in [
        ("SDR (sRGB coding)", sdr),
        ("HDR today (PQ)", hdr),
        ("HDR prototype", pro),
    ] {
        eprintln!("{name:20} | {n:6} | {:12.1} % | {r:.4}", 100.0 * f);
    }
    if let Ok(dir) = std::env::var("QH_OUT") {
        // Raw f32 buffers for the crops (little-endian, row-major RGB).
        let put = |name: &str, v: &[f32]| {
            let bytes: Vec<u8> = v.iter().flat_map(|x| x.to_le_bytes()).collect();
            std::fs::write(format!("{dir}/{name}-{w}x{h}.f32"), bytes).expect("write");
        };
        put("sdr-plain", &sdr_plain);
        put("sdr-sharp", &sdr_sharp);
        put("hdr-plain", &hdr_plain);
        put("hdr-sharp", &hdr_sharp);
        put("hdr-proto", &proto);
    }
}

/// qh-code-03: the desktop's zoomed-out view against the export at the same
/// size. The view develops a box mean of the scene-linear master
/// (`display-region.rs:163-194`); the export develops every source pixel and
/// then resizes in display-linear light (`export-pipeline.rs:340-353`). On a
/// crop of a master, stride 4 against a resize to the same size (Mitchell,
/// no sharpening, sRGB SDR): mean display luminance and pixels over display
/// 0.8 (finish.md D5's measures). Skipped without `QH_MASTER_CROP`.
#[test]
#[ignore = "qh-code: reads a crop of a master, run by hand"]
fn qh_code_preview_matches_the_export_at_the_same_size() {
    let Ok(path) = std::env::var("QH_MASTER_CROP") else {
        eprintln!("QH_MASTER_CROP not set; skipped");
        return;
    };
    let image = load_tiff(std::path::Path::new(&path)).expect("crop");
    let recipe = DevelopmentRecipe::default();
    let stride = 4u32;
    let view = image
        .render_display_region_mode(
            &recipe,
            crate::DisplayRegionRequest {
                min: [0, 0],
                max: [image.width, image.height],
                stride,
            },
            &AtomicBool::new(false),
            false,
        )
        .expect("view");
    let [vw, vh] = view.size;
    let settings = ExportSettings {
        format: ExportFormat::Avif,
        color_space: OutputColorSpace::Srgb,
        hdr: true,
        resize: Some(Resize {
            long_edge: vw.max(vh),
            filter: ResizeFilter::Mitchell,
        }),
        ..Default::default()
    };
    let (size, sdr, _) =
        crate::export::gain_map_renditions(&image, &recipe, &settings).expect("export");
    assert_eq!(size, [vw, vh], "the two are not the same size");
    let n = (vw * vh) as usize;
    let d = |c: f32| crate::color::decode_srgb(c);
    let lum = |p: [f32; 3]| OutputColorSpace::Srgb.luminance(p.map(d));
    let (mut sv, mut se, mut bv, mut be, mut diff) = (0.0f64, 0.0f64, 0usize, 0usize, 0.0f64);
    for i in 0..n {
        let v = [0, 1, 2].map(|c| f32::from(view.rgb[3 * i + c]) / 255.0);
        let e = [0, 1, 2].map(|c| sdr[3 * i + c]);
        let (lv, le) = (lum(v), lum(e));
        sv += f64::from(lv);
        se += f64::from(le);
        bv += usize::from(lv > 0.8);
        be += usize::from(le > 0.8);
        for c in 0..3 {
            diff += f64::from((v[c] - e[c]) * 255.0).powi(2);
        }
    }
    eprintln!("crop {path}: view stride {stride} ({vw}x{vh}) against the export resized to it");
    eprintln!(
        "mean display luminance: view {:.4}, export {:.4} (view / export {:.3})",
        sv / n as f64,
        se / n as f64,
        sv / se
    );
    eprintln!(
        "pixels over display 0.8: view {:.2} %, export {:.2} %",
        100.0 * bv as f64 / n as f64,
        100.0 * be as f64 / n as f64
    );
    eprintln!("rms difference: {:.2} 8-bit codes", (diff / (3 * n) as f64).sqrt());
    if let Ok(dir) = std::env::var("QH_OUT") {
        std::fs::write(format!("{dir}/view-{vw}x{vh}.u8"), &view.rgb).expect("write");
        let bytes: Vec<u8> = sdr.iter().flat_map(|x| x.to_le_bytes()).collect();
        std::fs::write(format!("{dir}/export-sdr-{vw}x{vh}.f32"), bytes).expect("write");
    }
}

/// OKLab of linear sRGB (Ottosson's matrices; sign-preserving cube root so a
/// negative channel still maps).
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

fn de(a: [f32; 3], b: [f32; 3]) -> f32 {
    let (p, q) = (oklab(a), oklab(b));
    100.0 * ((p[0] - q[0]).powi(2) + (p[1] - q[1]).powi(2) + (p[2] - q[2]).powi(2)).sqrt()
}

/// The baseline's display curve on one channel, as `developed_sample` writes
/// it for a non-negative linear value below white.
fn styled(linear: f32, contrast: f32) -> f32 {
    let x = crate::image::srgb_encode(linear);
    crate::image::srgb_decode(x + (x * x * (3.0 - 2.0 * x) - x) * contrast)
}

/// qh-code-05: the HDR rendition's display curve passes a negative channel
/// through untouched (`image.rs:446-448`) while it darkens every small
/// positive one (slope 0.45 at zero against 1.0 below it), so a colour outside
/// the sRGB gamut keeps its negative channel at full strength while its
/// other channels are darkened. Smallest input first, then a crop.
#[test]
#[ignore = "qh-code: a failing input, run by hand"]
fn qh_code_hdr_curve_treats_a_negative_channel_like_a_positive_one() {
    let c = 0.55f32; // the masters' baseline contrast
    for v in [0.001f32, 0.005, 0.02] {
        let up = styled(v, c);
        eprintln!(
            "channel {v:+.3} -> {up:+.5} (x{:.3}); channel {:+.3} -> {:+.5} (x1.000)",
            up / v,
            -v,
            -v
        );
    }
    // A saturated green outside sRGB, as the scarab's elytra hold: today, and
    // with the curve applied to the magnitude (odd extension).
    let green = [-0.02f32, 0.15, 0.03];
    let today = green.map(|v| if v < 0.0 { v } else { styled(v, c) });
    let odd = green.map(|v| v.signum() * styled(v.abs(), c));
    eprintln!(
        "green {green:?}: today {today:?}, odd extension {odd:?}, dE(OKLab x100) {:.2}",
        de(today, odd)
    );
    let Ok(path) = std::env::var("QH_MASTER_CROP") else {
        eprintln!("QH_MASTER_CROP not set; the crop part is skipped");
        panic!("today's curve moves a negative channel by x1.000 and a positive one by x0.45");
    };
    let image = load_tiff(std::path::Path::new(&path)).expect("crop");
    let recipe = DevelopmentRecipe::default();
    let prepared = recipe.prepare();
    let contrast = image.baseline.expect("a master with a baseline").contrast;
    let knee = crate::GamutKnee::for_picture(&image, OutputColorSpace::Rec2020);
    let n = (image.width * image.height) as usize;
    let (mut neg, mut vis) = (0usize, 0usize);
    let mut d_today = Vec::new();
    let mut d_odd = Vec::new();
    let mut d_ctrl = Vec::new();
    let mut d_change = Vec::new();
    for i in 0..n {
        let (raw, uv) = image.raw_uv(i);
        let hdr = image.developed_sample(raw, uv, &prepared); // linear sRGB, 1.0 = white
        let y = OutputColorSpace::Srgb.luminance(hdr);
        // Visible, and under the shoulder and white, where SDR and HDR are
        // meant to be one rendition.
        if !(1.0 / 256.0..=0.6).contains(&y) {
            continue;
        }
        vis += 1;
        let sdr2020 = crate::export_pipeline::develop_value(
            &image,
            &prepared,
            crate::export_pipeline::Domain::Sdr(OutputColorSpace::Rec2020, knee),
            raw,
            uv,
        )
        .map(crate::color::decode_srgb);
        let sdr = OutputColorSpace::Rec2020.to_linear_srgb(sdr2020);
        if hdr.iter().all(|v| *v >= 0.0) {
            if i % 7 == 0 {
                d_ctrl.push(de(hdr, sdr));
            }
            continue;
        }
        neg += 1;
        // Undo the bypass: the developed value of a negative channel is what
        // today wrote; the odd extension curves its magnitude.
        let odd = hdr.map(|v| if v < 0.0 { -styled(-v, contrast) } else { v });
        d_today.push(de(hdr, sdr));
        d_odd.push(de(odd, sdr));
        d_change.push(de(hdr, odd));
    }
    let pct = |v: &mut Vec<f32>, p: f64| {
        if v.is_empty() {
            return f32::NAN;
        }
        v.sort_by(f32::total_cmp);
        v[((v.len() - 1) as f64 * p).round() as usize]
    };
    eprintln!("crop {path}: {vis} visible pixels under 0.6 of white, {neg} with a negative sRGB channel");
    eprintln!("dE OKLab x100, median / p95:");
    eprintln!(
        "  control (no negative channel), HDR vs SDR Rec.2020: {:.2} / {:.2}",
        pct(&mut d_ctrl, 0.5),
        pct(&mut d_ctrl, 0.95)
    );
    eprintln!(
        "  negative channel, HDR today vs SDR Rec.2020:          {:.2} / {:.2}",
        pct(&mut d_today, 0.5),
        pct(&mut d_today, 0.95)
    );
    eprintln!(
        "  negative channel, HDR odd extension vs SDR Rec.2020:  {:.2} / {:.2}",
        pct(&mut d_odd, 0.5),
        pct(&mut d_odd, 0.95)
    );
    eprintln!(
        "  negative channel, HDR today vs odd extension:         {:.2} / {:.2}",
        pct(&mut d_change, 0.5),
        pct(&mut d_change, 0.95)
    );
}

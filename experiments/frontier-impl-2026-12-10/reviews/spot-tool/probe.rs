//! Review of lane spot-tool: attacks on "a click never takes more than the
//! dot under the pointer". Not part of the product. To run, copy this file to
//! `crates/strehl-edit/examples/review-spot-probe.rs` and build that example.
//!
//! usage:
//!   review-spot-probe synthetic <out dir>
//!   review-spot-probe real <master.tiff> <sidecar.json> <spots.json> <out dir>
//!
//! `synthetic` builds a 9504 px wide scene (the A7CR's long edge, so the key's
//! blur, disc and size limit are the real ones) with a subject, bristles,
//! dust dots, a bristle with a dim middle and a rim glint, and reports what a
//! click finds and how the developed 8-bit picture changes outside the dot.
//!
//! `real` takes a master, its sidecar and a file holding `backdrop` and
//! `ground_spots`. For each spot, on a window round it, it develops three
//! pictures: C (no spots), A (all spots) and R (no spots, the master with the
//! dot's lit pixels set to the pedestal: the photograph without the dot). It
//! reports what changed outside the dot's lit pixels and writes crops.
use anyhow::Result;
use std::{path::PathBuf, sync::atomic::AtomicBool};
use strehl_edit::*;

const W: u32 = 9504;
const H: u32 = 420;
const PED: f32 = 6.891875e-5;
const THR: f32 = 1.830497e-4;

fn noise(i: u32) -> f32 {
    let mut z = u64::from(i).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    z ^= z >> 29;
    z = z.wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z ^= z >> 32;
    (z >> 40) as f32 / (1u64 << 24) as f32
}

fn keyed() -> DevelopmentRecipe {
    let mut recipe = DevelopmentRecipe::default();
    // Bright enough that the ground's faint light shows in 8 bits.
    recipe.global.exposure = 4.0;
    DevelopmentRecipe {
        global: recipe.global,
        backdrop: Some(Backdrop {
            threshold: THR,
            softness: GROUND_SOFT_STOPS,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: PED,
        }),
        ..Default::default()
    }
}

/// One test bay: a subject disc at `cx`, a bristle to its right, a dust dot
/// at `gap` px above the bristle's axis, `along` px from the disc's edge.
#[derive(Clone, Copy, Debug)]
struct Bay {
    cx: f32,
    bristle_sigma: f32,
    bristle_peak: f32,
    gap: f32,
    dust_peak: f32,
    along: f32,
    /// The bristle dims to this share between 60 and 150 px out (0 = no dip).
    dip: f32,
    /// A glint on the disc's rim.
    glint: bool,
}

const CY: f32 = 210.0;
const R: f32 = 110.0;
const LEN: f32 = 180.0;

fn value(b: &Bay, x: f32, y: f32, dust: bool) -> f32 {
    let mut v = 0.0;
    let d = (x - b.cx).hypot(y - CY);
    // Soft-edged disc.
    v += 3e-3 * 0.5 * (1.0 - ((d - R) / 2.0).tanh());
    // The bristle from the disc's edge, Gaussian across, along +x.
    let t = x - (b.cx + R - 5.0);
    if (0.0..LEN).contains(&t) {
        let mut along = 1.0;
        if b.dip > 0.0 && (60.0..150.0).contains(&t) {
            along = b.dip;
        }
        let s = b.bristle_sigma;
        v += b.bristle_peak * along * (-(y - CY).powi(2) / (2.0 * s * s)).exp();
    }
    if b.glint {
        let gx = b.cx + R * 0.7071;
        let gy = CY - R * 0.7071;
        v += 2e-2 * (-((x - gx).powi(2) + (y - gy).powi(2)) / (2.0 * 1.2 * 1.2)).exp();
    }
    if dust {
        let dx = b.cx + R + b.along;
        let dy = CY - b.gap;
        v += b.dust_peak * (-((x - dx).powi(2) + (y - dy).powi(2)) / (2.0 * 1.5 * 1.5)).exp();
    }
    v
}

fn scene(bays: &[Bay], dust: bool) -> LinearImage {
    let mut pixels = Vec::with_capacity((W * H * 3) as usize);
    for y in 0..H {
        for x in 0..W {
            let (fx, fy) = (x as f32 + 0.5, y as f32 + 0.5);
            let mut v = PED * (1.0 + 0.4 * (noise(y * W + x) - 0.5));
            for b in bays {
                if (fx - b.cx).abs() < 420.0 {
                    v += value(b, fx, fy, dust);
                }
            }
            pixels.extend([v; 3]);
        }
    }
    LinearImage {
        width: W,
        height: H,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn develop(image: &LinearImage, recipe: &DevelopmentRecipe, rect: [u32; 4]) -> Vec<u8> {
    image
        .render_display_region(
            recipe,
            DisplayRegionRequest {
                min: [rect[0], rect[1]],
                max: [rect[2], rect[3]],
                stride: 1,
            },
            &AtomicBool::new(false),
        )
        .unwrap()
        .rgb
}

fn lum8(rgb: &[u8], i: usize) -> i32 {
    i32::from(rgb[3 * i].max(rgb[3 * i + 1]).max(rgb[3 * i + 2]))
}

fn masks(spot: &GroundSpot, rect: [u32; 4]) -> (Vec<bool>, Vec<bool>) {
    let w = (rect[2] - rect[0]) as usize;
    let h = (rect[3] - rect[1]) as usize;
    let mut lit = vec![false; w * h];
    let mut any = vec![false; w * h];
    for (runs, is_lit) in [(&spot.lit, true), (&spot.edge, false)] {
        for &[row, first, end] in runs.iter() {
            let y = spot.origin[1] + row;
            if y < rect[1] || y >= rect[3] {
                continue;
            }
            for x in first..end {
                let x = spot.origin[0] + x;
                if x < rect[0] || x >= rect[2] {
                    continue;
                }
                let i = (y - rect[1]) as usize * w + (x - rect[0]) as usize;
                any[i] = true;
                if is_lit {
                    lit[i] = true;
                }
            }
        }
    }
    (lit, any)
}

fn save_strip(path: &PathBuf, parts: &[&[u8]], w: u32, h: u32, scale: u32) {
    let n = parts.len() as u32;
    let gap = 4;
    let ow = n * w * scale + (n - 1) * gap;
    let oh = h * scale;
    let mut out = ::image::RgbImage::from_pixel(ow, oh, ::image::Rgb([128, 128, 128]));
    for (k, rgb) in parts.iter().enumerate() {
        for y in 0..h * scale {
            for x in 0..w * scale {
                let i = ((y / scale) * w + x / scale) as usize * 3;
                out.put_pixel(
                    k as u32 * (w * scale + gap) + x,
                    y,
                    ::image::Rgb([rgb[i], rgb[i + 1], rgb[i + 2]]),
                );
            }
        }
    }
    out.save(path).unwrap();
}

fn synthetic(out: PathBuf) -> Result<()> {
    std::fs::create_dir_all(&out)?;
    let base = Bay {
        cx: 0.0,
        bristle_sigma: 1.0,
        bristle_peak: 1.5e-3,
        gap: 12.0,
        dust_peak: 1.5e-3,
        along: 80.0,
        dip: 0.0,
        glint: false,
    };
    let mut bays = Vec::new();
    let mut names = Vec::new();
    let mut cx = 450.0;
    for (sigma, peak) in [(1.0, 1.5e-3), (2.5, 8e-4)] {
        for gap in [8.0, 10.0, 12.0, 15.0, 20.0] {
            bays.push(Bay {
                cx,
                bristle_sigma: sigma,
                bristle_peak: peak,
                gap,
                ..base
            });
            names.push(format!("bristle sigma {sigma} peak {peak:e}, dot {gap} px off axis"));
            cx += 860.0;
        }
    }
    // A bristle whose middle falls below the key: its tip is its own island.
    bays.push(Bay {
        cx,
        bristle_sigma: 1.0,
        bristle_peak: 1.0e-3,
        gap: 60.0,
        dip: 0.15,
        glint: true,
        ..base
    });
    names.push("dim-middle bristle and rim glint; dot far off".into());
    let dusty = scene(&bays, true);
    let clean = scene(&bays, false);
    let recipe = keyed();
    println!("limit {} px", ground_spot_limit_px(W));
    let mut report = String::new();
    for (k, (b, name)) in bays.iter().zip(&names).enumerate() {
        let dot = [b.cx + R + b.along, CY - b.gap];
        let uv = |p: [f32; 2]| [p[0] / W as f32, p[1] / H as f32];
        let finding = find_ground_spot(&dusty, &recipe, uv(dot), 8);
        let rect = [
            (dot[0] - 70.0) as u32,
            (CY - 70.0).max(0.0) as u32,
            (dot[0] + 70.0) as u32,
            (CY + 50.0) as u32,
        ];
        let w = (rect[2] - rect[0]) as usize;
        let h = (rect[3] - rect[1]) as usize;
        let line = match &finding {
            SpotFinding::Found(spot) => {
                let with = DevelopmentRecipe {
                    ground_spots: vec![spot.clone()],
                    ..recipe.clone()
                };
                let before = develop(&dusty, &recipe, rect);
                let after = develop(&dusty, &with, rect);
                let reference = develop(&clean, &recipe, rect);
                let (lit, any) = masks(spot, rect);
                // Pixels on the bristle (within 2 px of its axis).
                let mut worst_ref = 0;
                let mut worst_before = 0;
                let mut dimmed_vs_ref = 0;
                let mut bristle_dimmed = 0;
                let mut bristle_worst = 0;
                let mut lit_nonzero = 0;
                for i in 0..w * h {
                    let (a, r, c) = (lum8(&after, i), lum8(&reference, i), lum8(&before, i));
                    if lit[i] {
                        if a != 0 {
                            lit_nonzero += 1;
                        }
                        continue;
                    }
                    let y = rect[1] as f32 + (i / w) as f32 + 0.5;
                    worst_ref = worst_ref.max((a - r).abs());
                    worst_before = worst_before.max(c - a);
                    if r - a >= 2 {
                        dimmed_vs_ref += 1;
                    }
                    if (y - CY).abs() <= 2.0 && c - a >= 2 {
                        bristle_dimmed += 1;
                        bristle_worst = bristle_worst.max(c - a);
                    }
                }
                let _ = any;
                save_strip(
                    &out.join(format!("bay-{k:02}.png")),
                    &[&before, &after, &reference],
                    w as u32,
                    h as u32,
                    3,
                );
                format!(
                    "cleared lit {} px; lit not black {}; outside lit: max |after-clean| {} codes, \
                     {} px dimmer than clean by >=2; max drop from before {} codes; \
                     bristle px dimmed >=2: {} (worst {})",
                    spot.area(),
                    lit_nonzero,
                    worst_ref,
                    dimmed_vs_ref,
                    worst_before,
                    bristle_dimmed,
                    bristle_worst
                )
            }
            other => format!("{other:?}"),
        };
        println!("bay {k:02} {name}: dot click -> {line}");
        report.push_str(&format!("bay {k:02} {name}: dot click -> {line}\n"));
        // The other clicks: the bristle, the disc rim, the bristle's tip.
        let tip = [b.cx + R - 5.0 + LEN - 3.0, CY];
        let rim = [b.cx + R - 1.0, CY + 40.0];
        let glint = [b.cx + R * 0.7071, CY - R * 0.7071];
        for (what, p, reach) in [
            ("bristle tip", tip, 8),
            ("disc rim", rim, 1),
            ("disc rim, fitted view reach 50", rim, 50),
            ("ground 12 px outside rim, reach 50", [b.cx - R - 12.0, CY], 50),
            ("rim glint", glint, 8),
            ("bristle tip, very large zoom reach 1", tip, 1),
            ("ground 30 px past the tip, fitted view reach 50", [tip[0] + 30.0, CY], 50),
        ] {
            let f = find_ground_spot(&dusty, &recipe, uv(p), reach);
            let text = match f {
                SpotFinding::Found(s) => format!("FOUND {} px at {:?}", s.area(), s.lit_bounds()),
                other => format!("{other:?}"),
            };
            if what != "rim glint" || b.glint {
                println!("    {what}: {text}");
                report.push_str(&format!("    {what}: {text}\n"));
            }
        }
    }
    std::fs::write(out.join("synthetic.txt"), report)?;
    Ok(())
}

fn real(master: PathBuf, sidecar: PathBuf, spots: PathBuf, out: PathBuf) -> Result<()> {
    std::fs::create_dir_all(&out)?;
    let image = load_tiff(&master)?;
    let mut recipe: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&sidecar)?)?;
    let extra: serde_json::Value = serde_json::from_slice(&std::fs::read(&spots)?)?;
    recipe.backdrop = Some(serde_json::from_value(extra["backdrop"].clone())?);
    recipe.ground_key_seeded = true;
    let list: Vec<GroundSpot> = serde_json::from_value(extra["ground_spots"].clone())?;
    let with = DevelopmentRecipe {
        ground_spots: list.clone(),
        ..recipe.clone()
    };
    let ped = recipe.backdrop.unwrap().pedestal;
    let mut filled = image.clone();
    for s in &list {
        for &[row, first, end] in &s.lit {
            let y = (s.origin[1] + row) as usize;
            for x in first..end {
                let x = (s.origin[0] + x) as usize;
                let i = (y * image.width as usize + x) * 3;
                filled.pixels[i..i + 3].copy_from_slice(&[ped; 3]);
            }
        }
    }
    let mut report = String::new();
    for (k, s) in list.iter().enumerate() {
        let [x0, y0, x1, y1] = s.lit_bounds();
        let rect = [
            x0.saturating_sub(40),
            y0.saturating_sub(40),
            (x1 + 40).min(image.width),
            (y1 + 40).min(image.height),
        ];
        let w = (rect[2] - rect[0]) as usize;
        let h = (rect[3] - rect[1]) as usize;
        let c = develop(&image, &recipe, rect);
        let a = develop(&image, &with, rect);
        let r = develop(&filled, &recipe, rect);
        let (lit, any) = masks(s, rect);
        let mut lit_max_before = 0;
        let mut lit_nonzero = 0;
        let (mut out_changed, mut out_drop, mut out_drop_visible) = (0, 0, 0);
        let (mut edge_drop, mut beyond_drop) = (0, 0);
        let mut worst_vs_r = 0;
        let mut visible_dimmed = 0;
        for i in 0..w * h {
            let (ci, ai, ri) = (lum8(&c, i), lum8(&a, i), lum8(&r, i));
            if lit[i] {
                lit_max_before = lit_max_before.max(ci);
                if ai != 0 {
                    lit_nonzero += 1;
                }
                continue;
            }
            if ci != ai {
                out_changed += 1;
            }
            out_drop = out_drop.max(ci - ai);
            if any[i] {
                edge_drop = edge_drop.max(ci - ai);
            } else {
                beyond_drop = beyond_drop.max(ci - ai);
            }
            worst_vs_r = worst_vs_r.max(ri - ai);
            if ri >= 8 && ri - ai >= 3 {
                visible_dimmed += 1;
                out_drop_visible = out_drop_visible.max(ri - ai);
            }
        }
        save_strip(
            &out.join(format!("real-{k:02}.png")),
            &[&c, &a, &r],
            w as u32,
            h as u32,
            2,
        );
        let line = format!(
            "spot {k:02} lit {} px at {:?}: brightest before {}, lit not black {}; outside lit: \
             {} px changed, max drop {} (edge {} / beyond {}); after dimmer than no-dot master by \
             up to {}; {} px visible (>=8) in the no-dot master and >=3 dimmer after (worst {})",
            s.area(),
            [x0, y0],
            lit_max_before,
            lit_nonzero,
            out_changed,
            out_drop,
            edge_drop,
            beyond_drop,
            worst_vs_r,
            visible_dimmed,
            out_drop_visible
        );
        println!("{line}");
        report.push_str(&line);
        report.push('\n');
    }
    std::fs::write(out.join("real.txt"), report)?;
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("synthetic") => synthetic(PathBuf::from(&args[1])),
        Some("real") => real(
            PathBuf::from(&args[1]),
            PathBuf::from(&args[2]),
            PathBuf::from(&args[3]),
            PathBuf::from(&args[4]),
        ),
        _ => anyhow::bail!("usage: synthetic <out> | real <master> <sidecar> <spots> <out>"),
    }
}

//! Lane gate-windows: the lateral-colour refinement's measurement on a dumped
//! preview mosaic (`STREHL_CA_PREVIEW_DUMP`).
//!
//!   cargo run --release -p strehl-cli --example gw-ca-probe -- report <mosaic.f32> <out.json>
//!   cargo run --release -p strehl-cli --example gw-ca-probe -- plant <mosaic.f32> <tx> <ty> <scale ppm>
//!
//! `report`: the gate's threshold, every tile (`ca_refine::measure_mosaic_report`)
//! and the fit (`ca_refine::measure_mosaic`) as JSON.
//!
//! `plant`: the independent reference. Red's content is displaced by a known
//! amount (`d(p) = t + s (p - centre)`, image pixels, the measurement's own
//! convention: a channel displaced by d against green reads +d) by resampling
//! red's own sites (Lanczos-3 on the half-resolution red plane), green and blue
//! untouched; the fit runs on the base and on the planted mosaic, and the
//! difference is what the measurement recovered of the plant. A measurement
//! that reads the scene recovers the plant; one anchored by something fixed to
//! the site lattice (noise texture, the interpolation pattern) does not.
use std::path::Path;

use rayon::prelude::*;
use serde_json::json;
use strehl_core::ca_refine;

fn load(p: &Path) -> (usize, usize, Vec<f32>) {
    let size: serde_json::Value =
        serde_json::from_slice(&std::fs::read(p.with_extension("json")).expect("size json"))
            .expect("size");
    let (w, h) = (
        size["width"].as_u64().unwrap() as usize,
        size["height"].as_u64().unwrap() as usize,
    );
    let bytes = std::fs::read(p).expect("mosaic");
    assert_eq!(bytes.len(), w * h * 4);
    let v = bytes
        .chunks_exact(4)
        .map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]]))
        .collect();
    (w, h, v)
}

fn fit_json(f: &Option<ca_refine::Residual>) -> serde_json::Value {
    match f {
        None => json!(null),
        Some(r) => {
            let c = |c: &ca_refine::ChannelFit| {
                json!({"t": [c.translation.0, c.translation.1], "scale_ppm": c.scale * 1e6,
                       "kept": c.kept, "measured": c.measured, "rms": c.rms})
            };
            json!({"red": c(&r.red), "blue": c(&r.blue)})
        }
    }
}

fn lanczos3(x: f64) -> f64 {
    if x.abs() < 1e-12 {
        1.0
    } else if x.abs() >= 3.0 {
        0.0
    } else {
        let px = std::f64::consts::PI * x;
        3.0 * px.sin() * (px / 3.0).sin() / (px * px)
    }
}

/// Red's sites (even row, even column) resampled at `p - d(p)`.
fn plant(w: usize, h: usize, m: &[f32], t: (f64, f64), s: f64) -> Vec<f32> {
    let (rw, rh) = (w / 2, h / 2);
    let red: Vec<f64> = (0..rh)
        .flat_map(|j| (0..rw).map(move |i| (i, j)))
        .map(|(i, j)| f64::from(m[2 * j * w + 2 * i]))
        .collect();
    let (cx, cy) = (w as f64 * 0.5, h as f64 * 0.5);
    let mut out = m.to_vec();
    let rows: Vec<(usize, Vec<f32>)> = (0..rh)
        .into_par_iter()
        .map(|j| {
            let row = (0..rw)
                .map(|i| {
                    let (px, py) = (2.0 * i as f64, 2.0 * j as f64);
                    let (dx, dy) = (t.0 + s * (px - cx), t.1 + s * (py - cy));
                    // The red plane's own coordinates: half the image's.
                    let (sx, sy) = (i as f64 - dx / 2.0, j as f64 - dy / 2.0);
                    let (fx, fy) = (sx.floor(), sy.floor());
                    let (mut acc, mut wsum) = (0.0, 0.0);
                    for b in -2..=3 {
                        let yy = (fy as isize + b).clamp(0, rh as isize - 1) as usize;
                        let wy = lanczos3(sy - (fy + b as f64));
                        for a in -2..=3 {
                            let xx = (fx as isize + a).clamp(0, rw as isize - 1) as usize;
                            let wgt = wy * lanczos3(sx - (fx + a as f64));
                            acc += wgt * red[yy * rw + xx];
                            wsum += wgt;
                        }
                    }
                    (acc / wsum) as f32
                })
                .collect();
            (j, row)
        })
        .collect();
    for (j, row) in rows {
        for (i, v) in row.into_iter().enumerate() {
            out[2 * j * w + 2 * i] = v;
        }
    }
    out
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let (w, h, m) = load(Path::new(&a[1]));
    match a[0].as_str() {
        "report" => {
            let r = ca_refine::measure_mosaic_report(w, h, &m);
            let fit = ca_refine::measure_mosaic(w, h, &m);
            let doc = json!({
                "width": w, "height": h, "threshold": r.threshold, "fit": fit_json(&fit),
                "tiles": r.tiles.iter().map(|t| json!({"x": t.x, "y": t.y, "green_mean": t.green_mean,
                    "passed": t.passed, "red": t.red.map(|d| [d.0, d.1]), "blue": t.blue.map(|d| [d.0, d.1])}))
                    .collect::<Vec<_>>(),
            });
            std::fs::write(&a[2], serde_json::to_string(&doc).unwrap()).unwrap();
            println!("{}", serde_json::to_string(&doc["fit"]).unwrap());
        }
        "plant" => {
            let t = (a[2].parse::<f64>().unwrap(), a[3].parse::<f64>().unwrap());
            let s = a[4].parse::<f64>().unwrap() * 1e-6;
            let base = ca_refine::measure_mosaic(w, h, &m);
            let planted = ca_refine::measure_mosaic(w, h, &plant(w, h, &m, t, s));
            // A zero plant through the same resampler: the resampler's own
            // reading, subtracted from the planted one.
            let zero = ca_refine::measure_mosaic(w, h, &plant(w, h, &m, (0.0, 0.0), 0.0));
            let rec = match (&zero, &planted) {
                (Some(z), Some(p)) => json!({
                    "t": [p.red.translation.0 - z.red.translation.0, p.red.translation.1 - z.red.translation.1],
                    "scale_ppm": (p.red.scale - z.red.scale) * 1e6,
                }),
                _ => json!(null),
            };
            println!(
                "{}",
                serde_json::to_string(&json!({"planted": {"t": [t.0, t.1], "scale_ppm": s * 1e6},
                    "base": fit_json(&base), "zero_plant": fit_json(&zero), "planted_fit": fit_json(&planted),
                    "recovered_red": rec}))
                .unwrap()
            );
        }
        other => panic!("unknown mode {other}"),
    }
}

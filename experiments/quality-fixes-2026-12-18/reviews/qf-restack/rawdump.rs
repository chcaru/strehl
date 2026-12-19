//! Review qf-restack: per-channel RAW facts in one region of many frames, read only.
//!
//! `cargo run --release --locked -p strehl-raw --example qfr-rawdump -- X Y W H OUT_DIR RAW...`
//!
//! For each frame: the region (x, y, w, h in active-area photosites, x and y rounded down to even) is read
//! after `strehl_raw::decode`. Per CFA position (R, G1, G2, B) it reports the black and white levels, the
//! largest value above black, the count of photosites at the container pin (>= 16381, the highlight fusion's
//! "pinned") and at 0.98 of white, and a focus figure: the mean squared difference of neighbouring G1
//! samples (two photosites apart), and the frame's white balance gains and XYZ -> camera matrix as the
//! decoder reports them. One JSON line per frame on stdout. With OUT_DIR not `-`, the region is
//! also written as `<stem>.u16` (little-endian, h rows of w samples, the CFA as recorded).
use anyhow::{Context, Result};
use rayon::prelude::*;
use serde_json::json;
use std::io::Write;
use std::path::PathBuf;

const PIN: u16 = 16381;

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    anyhow::ensure!(args.len() >= 6, "usage: X Y W H OUT_DIR RAW...");
    let n: Vec<usize> = args[..4]
        .iter()
        .map(|s| s.parse::<usize>().context("a number"))
        .collect::<Result<_>>()?;
    let (x0, y0, w, h) = (n[0] & !1, n[1] & !1, n[2] & !1, n[3] & !1);
    let out = (args[4] != "-").then(|| PathBuf::from(&args[4]));
    if let Some(o) = &out {
        std::fs::create_dir_all(o)?;
    }
    let paths: Vec<PathBuf> = args[5..].iter().map(PathBuf::from).collect();
    let lines: Vec<Result<String>> = paths
        .par_iter()
        .map(|p| -> Result<String> {
            let f = strehl_raw::decode(p).with_context(|| p.display().to_string())?;
            let a = f.active;
            anyhow::ensure!(x0 + w <= a.width && y0 + h <= a.height, "region outside the active area");
            let black = f.levels.black;
            let white = f.levels.white;
            let near = (black + 0.98 * (white - black)) as u16;
            let mut maxv = [0u16; 4];
            let mut pinned = [0usize; 4];
            let mut nearw = [0usize; 4];
            let mut buf = Vec::with_capacity(w * h * 2);
            let mut focus = 0.0f64;
            let mut nf = 0usize;
            for y in 0..h {
                let row = f.active_row(y0 + y);
                for x in 0..w {
                    let v = row[x0 + x];
                    let c = 2 * (y % 2) + x % 2;
                    maxv[c] = maxv[c].max(v);
                    if v >= PIN {
                        pinned[c] += 1;
                    }
                    if v >= near {
                        nearw[c] += 1;
                    }
                    buf.extend_from_slice(&v.to_le_bytes());
                    if c == 1 && x + 2 < w {
                        let d = f64::from(row[x0 + x + 2]) - f64::from(v);
                        focus += d * d;
                        nf += 1;
                    }
                }
            }
            if let Some(o) = &out {
                let stem = p.file_name().unwrap_or_default().to_string_lossy().replace(".ARW.straw", "");
                let mut file = std::fs::File::create(o.join(format!("{stem}.u16")))?;
                file.write_all(&buf)?;
            }
            let sub = |m: u16| f64::from(m) - f64::from(black);
            Ok(json!({
                "frame": p.file_name().map(|s| s.to_string_lossy().into_owned()),
                "black": black, "white": white,
                "max_above_black": {"R": sub(maxv[0]), "G1": sub(maxv[1]), "G2": sub(maxv[2]), "B": sub(maxv[3])},
                "pinned": {"R": pinned[0], "G1": pinned[1], "G2": pinned[2], "B": pinned[3]},
                "near_white": {"R": nearw[0], "G1": nearw[1], "G2": nearw[2], "B": nearw[3]},
                "focus_g1": focus / nf.max(1) as f64,
                "region": [x0, y0, w, h],
                "wb_gains": f.wb_gains(),
                "xyz_to_cam_rgb": f.xyz_to_cam_rgb(),
            })
            .to_string())
        })
        .collect();
    for l in lines {
        println!("{}", l?);
    }
    Ok(())
}

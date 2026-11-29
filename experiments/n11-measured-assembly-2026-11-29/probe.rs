//! N11 probe: one pixel-shift group from loose RAW files (no capture journal),
//! assembled from measured positions, beside the default assembly and member 1
//! demosaiced, written as native crops for `crops.py`.
//!
//!   cargo run --release -p strehl-cli --example n11-probe -- \
//!       OUT CROPS SUBSET FILE1 FILE2 ...
//!
//! CROPS: `x,y,w,h;x,y,w,h` in active coordinates, or `-` for none.
//! SUBSET: `all`, or comma-separated member indices (0 = FILE1, the reference)
//! for a second N11 arm on those members only (`all` skips it).
//!
//! Writes `fits.json` (each member's whole-frame fit and a 4 x 3 tile field of
//! fits, the placement the measurement supports), `outcome-*.txt`, a binned
//! green preview `preview.f32` (`preview.json` gives its size), and per crop
//! and arm `ARM-CROP.f32`: black-subtracted, white-balanced R, G, B
//! interleaved, row-major, `crops.json` gives the sizes.
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::path::PathBuf;
use strehl_cli::measured_assembly as n11;
use strehl_core::pixel_shift::{self, MemberView};

fn view(f: &strehl_raw::Frame) -> MemberView<'_> {
    MemberView {
        data: &f.data,
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    }
}

fn wb(f: &strehl_raw::Frame) -> [f32; 3] {
    f.wb_gains().unwrap_or([1.0; 3])
}

/// Write `planes`' crop `c` as interleaved RGB f32.
fn write_crop(
    out: &std::path::Path,
    name: &str,
    planes: &[Vec<f32>; 3],
    w: usize,
    c: [usize; 4],
) -> Result<()> {
    let mut v: Vec<u8> = Vec::with_capacity(c[2] * c[3] * 12);
    for y in c[1]..c[1] + c[3] {
        for x in c[0]..c[0] + c[2] {
            for p in planes {
                v.extend_from_slice(&p[y * w + x].to_le_bytes());
            }
        }
    }
    std::fs::write(out.join(format!("{name}.f32")), v)?;
    Ok(())
}

/// The virtual group's colours, white-balanced, black-subtracted.
fn read_virtual(first: &strehl_raw::Frame, three: &[strehl_raw::Frame; 3]) -> [Vec<f32>; 3] {
    let m = [
        view(first),
        view(&three[0]),
        view(&three[1]),
        view(&three[2]),
    ];
    pixel_shift::assemble(&m, &n11::OUTPUT_OFFSETS, &[1.0; 4], wb(first))
}

#[allow(clippy::type_complexity)]
fn run_n11(
    frames: &[strehl_raw::Frame],
    fits: &[n11::MemberFit],
    sign: f64,
    noise: &strehl_core::noise::NoiseModel,
) -> Result<([Vec<f32>; 3], n11::Outcome)> {
    let mut first = frames[0].clone();
    let members = frames[1..].to_vec();
    let fields = n11::measure_fields(&first, &members, fits);
    println!("fields: {fields:?}");
    let (o, three, _) = n11::assemble_group(
        &mut first,
        members,
        fits,
        &fields,
        sign,
        noise,
        &n11::PARAMS,
    )
    .map_err(|_| anyhow::anyhow!("nothing placed"))?;
    Ok((read_virtual(&first, &three), o))
}

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    ensure!(a.len() >= 5, "usage: OUT CROPS SUBSET FILE1 FILE2 ...");
    let out = PathBuf::from(&a[0]);
    std::fs::create_dir_all(&out)?;
    let crops: Vec<[usize; 4]> = if a[1] == "-" {
        Vec::new()
    } else {
        a[1].split(';')
            .map(|c| {
                let v: Vec<usize> = c.split(',').map(|s| s.trim().parse().unwrap()).collect();
                [v[0], v[1], v[2], v[3]]
            })
            .collect()
    };
    let subset: Option<Vec<usize>> =
        (a[2] != "all").then(|| a[2].split(',').map(|s| s.trim().parse().unwrap()).collect());
    let files: Vec<PathBuf> = a[3..].iter().map(PathBuf::from).collect();
    let frames: Vec<strehl_raw::Frame> = files
        .iter()
        .map(|p| strehl_raw::decode(p).with_context(|| p.display().to_string()))
        .collect::<Result<_>>()?;
    let f0 = &frames[0];
    let noise = strehl_core::profile::noise_model_for(
        &f0.camera,
        f0.iso,
        strehl_core::noise::Levels {
            black: f0.levels.black,
            white: f0.levels.white,
        },
    );
    let (w, h) = (f0.active.width, f0.active.height);
    let fits = n11::measure_members(f0, &frames[1..]);
    // The tile field: each member registered on 4 x 3 tiles of the frame.
    let v0 = view(f0);
    let (tw, th) = ((w - 256) / 4, (h - 256) / 3);
    let mut field = Vec::new();
    for ty in 0..3 {
        for tx in 0..4 {
            let roi = [
                (128 + tx * tw) as isize,
                (128 + ty * th) as isize,
                tw as isize,
                th as isize,
            ];
            let r = pixel_shift::Reference::new_in(&v0, 2, roi);
            let tile: Vec<_> = frames[1..]
                .iter()
                .map(|m| {
                    let f = r.register(&view(m), 2);
                    json!({"offset": [f.offset.0, f.offset.1], "residual": f.residual, "structure": f.structure})
                })
                .collect();
            field.push(json!({"roi": roi, "members": tile}));
        }
    }
    let fits_json: Vec<_> = fits
        .iter()
        .map(|f| json!({"offset": [f.offset.0, f.offset.1], "residual": f.residual, "structure": f.structure, "gain": f.gain}))
        .collect();
    std::fs::write(
        out.join("fits.json"),
        serde_json::to_string_pretty(&json!({"files": files, "fits": fits_json, "field": field}))?,
    )?;
    println!("fits: {}", serde_json::to_string(&fits_json)?);

    // Binned green preview of member 1 (8 x 8).
    let (pw, ph) = (w / 8, h / 8);
    let mut prev = Vec::with_capacity(pw * ph * 4);
    for by in 0..ph {
        for bx in 0..pw {
            let mut s = 0f32;
            for y in by * 8..by * 8 + 8 {
                for x in bx * 8..bx * 8 + 8 {
                    if pixel_shift::cfa_colour(x as isize, y as isize) == 1 {
                        s += f32::from(f0.data[(f0.active.y + y) * f0.stride + f0.active.x + x])
                            - f0.levels.black;
                    }
                }
            }
            prev.extend_from_slice(&(s / 32.0).to_le_bytes());
        }
    }
    std::fs::write(out.join("preview.f32"), prev)?;
    std::fs::write(
        out.join("preview.json"),
        json!({"width": pw, "height": ph, "bin": 8}).to_string(),
    )?;

    let mut arms: Vec<(String, [Vec<f32>; 3])> = Vec::new();
    let (rgb, o) = run_n11(&frames, &fits, 1.0, &noise)?;
    let line = o.report(0, "probe");
    println!("{line}");
    std::fs::write(out.join("outcome-n11.txt"), &line)?;
    arms.push(("n11".into(), rgb));
    let (rgb, o) = run_n11(&frames, &fits, -1.0, &noise)?;
    std::fs::write(out.join("outcome-negate.txt"), o.report(0, "probe, negate"))?;
    arms.push(("negate".into(), rgb));
    if let Some(sub) = &subset {
        let fr: Vec<strehl_raw::Frame> = sub.iter().map(|&i| frames[i].clone()).collect();
        let sf = n11::measure_members(&fr[0], &fr[1..]);
        let (rgb, o) = run_n11(&fr, &sf, 1.0, &noise)?;
        let line = o.report(0, "probe, subset");
        println!("{line}");
        std::fs::write(out.join("outcome-subset.txt"), &line)?;
        arms.push(("subset".into(), rgb));
        // The default on the subset, when it is a covering four-shot group.
        if fr.len() == 4 {
            let offs: [(isize, isize); 4] =
                std::array::from_fn(|k| if k == 0 { (0, 0) } else { sf[k - 1].offset });
            if pixel_shift::covers_all_parities(&offs) {
                arms.push(("default-subset".into(), default_assembly(&fr, &sf, offs)?));
            }
        }
    }
    if frames.len() == 4 {
        let offs: [(isize, isize); 4] =
            std::array::from_fn(|k| if k == 0 { (0, 0) } else { fits[k - 1].offset });
        if pixel_shift::covers_all_parities(&offs) {
            arms.push(("default".into(), default_assembly(&frames, &fits, offs)?));
        }
    }
    arms.push(("member1".into(), member1(f0)));
    let mut sizes = Vec::new();
    for (i, c) in crops.iter().enumerate() {
        for (name, planes) in &arms {
            write_crop(&out, &format!("{name}-{i}"), planes, w, *c)?;
        }
        sizes.push(json!({"crop": c}));
    }
    std::fs::write(
        out.join("crops.json"),
        json!({"crops": sizes, "arms": arms.iter().map(|a| a.0.clone()).collect::<Vec<_>>(), "wb": wb(f0)}).to_string(),
    )?;
    Ok(())
}

/// The default assembly with first-order residual compensation, as the
/// gather does it (`measured_rows`, `compensate_rows`), white-balanced.
fn default_assembly(
    frames: &[strehl_raw::Frame],
    fits: &[n11::MemberFit],
    offs: [(isize, isize); 4],
) -> Result<[Vec<f32>; 3]> {
    let f0 = &frames[0];
    let m = [
        view(&frames[0]),
        view(&frames[1]),
        view(&frames[2]),
        view(&frames[3]),
    ];
    let gains: [f64; 4] = std::array::from_fn(|k| if k == 0 { 1.0 } else { fits[k - 1].gain });
    let residuals: [[f64; 2]; 4] = std::array::from_fn(|k| {
        if k == 0 {
            [0.0; 2]
        } else {
            fits[k - 1].residual
        }
    });
    let raw = pixel_shift::assemble(&m, &offs, &gains, wb(f0));
    let (w, h) = (f0.active.width, f0.active.height);
    let mut out = [vec![0f32; w * h], vec![0f32; w * h], vec![0f32; w * h]];
    let [ro, go, bo] = &mut out;
    ro.par_chunks_mut(w)
        .zip(go.par_chunks_mut(w))
        .zip(bo.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, ((r, g), b))| {
            let rows: Vec<[f32; 3]> = (0..3)
                .flat_map(|e| {
                    let yy = (y as isize - 1 + e as isize).clamp(0, h as isize - 1) as usize;
                    let raw = &raw;
                    (0..w)
                        .map(move |x| [raw[0][yy * w + x], raw[1][yy * w + x], raw[2][yy * w + x]])
                })
                .collect();
            pixel_shift::compensate_rows(
                &rows,
                w,
                1,
                y as isize,
                &offs,
                &residuals,
                1.0,
                [r, g, b],
            );
        });
    Ok(out)
}

use rayon::prelude::*;

/// Member 1 demosaiced (Malvar), white-balanced, black-subtracted.
fn member1(f: &strehl_raw::Frame) -> [Vec<f32>; 3] {
    use strehl_core::demosaic::{MosaicRows, demosaic_malvar_rows_planar};
    let (w, h) = (f.active.width, f.active.height);
    let g = wb(f);
    let mut mosaic = vec![0f32; w * h];
    mosaic.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, v) in row.iter_mut().enumerate() {
            *v = (f32::from(f.data[(f.active.y + y) * f.stride + f.active.x + x]) - f.levels.black)
                * g[pixel_shift::cfa_colour(x as isize, y as isize)];
        }
    });
    let m = MosaicRows {
        data: &mosaic,
        width: w,
        height: h,
        first: 0,
    };
    let mut out = [vec![0f32; w * h], vec![0f32; w * h], vec![0f32; w * h]];
    let [r, gg, b] = &mut out;
    r.par_chunks_mut(w)
        .zip(gg.par_chunks_mut(w))
        .zip(b.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, ((r, g), b))| demosaic_malvar_rows_planar(&m, y, r, g, b));
    out
}

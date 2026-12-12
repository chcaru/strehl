//! Lane gate-windows, round 3: does a four-shot plane carry a different red
//! magnification from a single shot of the same group, before any profile or
//! fold? One group's four RAWs, three images of member 1's active area, no
//! lateral-colour correction applied:
//!
//! - `assembled`: the four shots assembled at their windows-measured integer
//!   offsets (`pixel_shift::assemble`, white-balanced): every site's red,
//!   green and blue measured;
//! - `malvar`: member 1 alone, white-balanced, demosaiced by the engine's
//!   Malvar (`demosaic::demosaic_row`), the single-shot path's demosaic;
//! - `bilinear`: member 1 alone, each colour interpolated from its own sites
//!   (`demosaic::demosaic_bilinear_row`): no borrowing between colours.
//!
//! Each is written as interleaved RGB f32 (`<out>/<name>.f32`, size in
//! `<out>/size.json`) for an independent estimator (the reviewer's
//! `lateral_master.py`), and measured here by `ca_refine::measure` too.
//!
//!   cargo run --release -p strehl-cli --example gw-assembly-ca-probe -- <out dir> <m1> <m2> <m3> <m4>
use std::path::Path;

use strehl_core::ca_refine;
use strehl_core::demosaic::{Mosaic, demosaic_bilinear_row, demosaic_row};
use strehl_core::pixel_shift::{self, MemberView};
use strehl_core::pixel_shift_windows as windows;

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

fn line(name: &str, r: &Option<ca_refine::Residual>) -> String {
    match r {
        None => format!("{name}: no fit"),
        Some(r) => format!(
            "{name}: red t ({:+.3}, {:+.3}) px scale {:+.1} ppm ({} of {} tiles, rms {:.3}) | blue t ({:+.3}, {:+.3}) scale {:+.1} ppm ({} of {}, rms {:.3})",
            r.red.translation.0,
            r.red.translation.1,
            r.red.scale * 1e6,
            r.red.kept,
            r.red.measured,
            r.red.rms,
            r.blue.translation.0,
            r.blue.translation.1,
            r.blue.scale * 1e6,
            r.blue.kept,
            r.blue.measured,
            r.blue.rms
        ),
    }
}

fn write(out: &Path, name: &str, rgb: &[f32]) {
    let bytes: Vec<u8> = rgb.iter().flat_map(|v| v.to_le_bytes()).collect();
    std::fs::write(out.join(format!("{name}.f32")), bytes).expect("write");
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let out = Path::new(&a[0]);
    std::fs::create_dir_all(out).unwrap();
    let frames: Vec<strehl_raw::Frame> = a[1..5]
        .iter()
        .map(|p| strehl_raw::decode(Path::new(p)).expect("decode"))
        .collect();
    let f = &frames[0];
    let (w, h) = (f.active.width, f.active.height);
    std::fs::write(
        out.join("size.json"),
        format!("{{\"width\": {w}, \"height\": {h}}}\n"),
    )
    .unwrap();
    let noise = strehl_core::profile::noise_model_for(
        &f.camera,
        f.iso,
        strehl_core::noise::Levels {
            black: f.levels.black,
            white: f.levels.white,
        },
    );
    let wb = {
        let c = f.wb_coeffs;
        if c[0] > 0.0 && c[1] > 0.0 && c[2] > 0.0 {
            [c[0] / c[1], 1.0, c[2] / c[1]]
        } else {
            [1.0; 3]
        }
    };
    let views = [
        view(&frames[0]),
        view(&frames[1]),
        view(&frames[2]),
        view(&frames[3]),
    ];
    let g = noise.plane(strehl_core::CfaPlane::G1);
    let placement = windows::measure(
        &views,
        &windows::settings(windows::level_floor_dn(g.read_floor_dn(), g.gain_dn_per_e)),
    );
    let mut offsets = [(0isize, 0isize); 4];
    let mut gains = [1.0f64; 4];
    for (k, p) in placement.members.iter().enumerate() {
        offsets[k + 1] = (
            p.position[0].round() as isize,
            p.position[1].round() as isize,
        );
        gains[k + 1] = p.gain;
    }
    println!(
        "group: positions {:?} accepted {} offsets {:?}",
        placement
            .members
            .iter()
            .map(|p| p.position)
            .collect::<Vec<_>>(),
        placement.accepted(),
        offsets
    );
    let mut results = Vec::new();
    if pixel_shift::covers_all_parities(&offsets) {
        let planes = pixel_shift::assemble(&views, &offsets, &gains, wb);
        let mut rgb = vec![0f32; w * h * 3];
        for i in 0..w * h {
            for c in 0..3 {
                let v = planes[c][i];
                rgb[i * 3 + c] = if v.is_finite() { v } else { 0.0 };
            }
        }
        results.push(line("assembled", &ca_refine::measure(w, h, &rgb)));
        write(out, "assembled", &rgb);
    } else {
        results.push("assembled: offsets do not cover the parities".into());
    }
    // Member 1's white-balanced mosaic (RGGB at the active origin).
    let mosaic: Vec<f32> = (0..h)
        .flat_map(|y| (0..w).map(move |x| (x, y)))
        .map(|(x, y)| {
            let v =
                f32::from(f.data[(f.active.y + y) * f.stride + f.active.x + x]) - f.levels.black;
            let c = pixel_shift::cfa_colour(x as isize, y as isize);
            v * wb[c]
        })
        .collect();
    let m = Mosaic {
        data: &mosaic,
        width: w,
        height: h,
    };
    let mut malvar = vec![0f32; w * h * 3];
    let mut bilinear = vec![0f32; w * h * 3];
    {
        use rayon::prelude::*;
        malvar
            .par_chunks_mut(w * 3)
            .enumerate()
            .for_each(|(y, row)| demosaic_row(&m, y, row));
        bilinear
            .par_chunks_mut(w * 3)
            .enumerate()
            .for_each(|(y, row)| demosaic_bilinear_row(&m, y, row));
    }
    results.push(line("malvar", &ca_refine::measure(w, h, &malvar)));
    write(out, "malvar", &malvar);
    results.push(line("bilinear", &ca_refine::measure(w, h, &bilinear)));
    write(out, "bilinear", &bilinear);
    results.push(line(
        "own-site mosaic (the refinement's)",
        &ca_refine::measure_mosaic(w, h, &mosaic),
    ));
    for r in results {
        println!("{r}");
    }
}

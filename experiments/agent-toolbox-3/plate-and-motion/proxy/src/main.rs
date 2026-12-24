//! A stack at film size: every plane's four shots, binned 4 x 4 sensor pixels
//! to one RGB value, black taken off, sensor light in DN, half floats.
//! `proxy <list> <out.f16> <meta.txt>`; a list line holds one plane's RAWs.
use half::f16;
use rayon::prelude::*;
use std::{io::Write, path::Path};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let list = std::fs::read_to_string(&a[1]).expect("list");
    let planes: Vec<Vec<&str>> = list.lines().map(|l| l.split('|').collect()).collect();
    let mut out = std::io::BufWriter::new(std::fs::File::create(&a[2]).expect("out"));
    let mut meta = String::new();
    // A batch of three planes at a time bounds memory: about 12 decoded RAWs.
    for batch in planes.chunks(3) {
        let done: Vec<(Vec<f16>, String)> = batch
            .par_iter()
            .map(|files| {
                let binned: Vec<(Vec<f32>, usize, usize, String)> = files
                    .par_iter()
                    .map(|f| {
                        let frame = strehl_raw::decode_serial(Path::new(f), None).expect("decode");
                        let (w, h) = (frame.active.width / 4, frame.active.height / 4);
                        let black = frame.levels.black;
                        let mut rgb = vec![0f32; w * h * 3];
                        for y in 0..h * 4 {
                            let row = frame.active_row(y);
                            for (x, &v) in row[..w * 4].iter().enumerate() {
                                let c = (y & 1) + (x & 1);
                                let share = if c == 1 { 0.125 } else { 0.25 };
                                rgb[((y / 4) * w + x / 4) * 3 + c] += share * (f32::from(v) - black);
                            }
                        }
                        let note = format!(
                            "{w} {h} black {black} white {} wb {:?} matrix {:?}",
                            frame.levels.white,
                            frame.wb_gains(),
                            frame.xyz_to_cam_rgb()
                        );
                        (rgb, w, h, note)
                    })
                    .collect();
                let n = binned.len() as f32;
                let mut sum = vec![0f32; binned[0].0.len()];
                for b in &binned {
                    for (s, v) in sum.iter_mut().zip(&b.0) {
                        *s += v / n;
                    }
                }
                (sum.iter().map(|v| f16::from_f32(*v)).collect(), binned[0].3.clone())
            })
            .collect();
        for (values, note) in done {
            let bytes: Vec<u8> = values.iter().flat_map(|v| v.to_le_bytes()).collect();
            out.write_all(&bytes).expect("write");
            if meta.is_empty() {
                meta = note;
            }
        }
    }
    out.flush().expect("flush");
    std::fs::write(&a[3], format!("planes {} {meta}\n", planes.len())).expect("meta");
}

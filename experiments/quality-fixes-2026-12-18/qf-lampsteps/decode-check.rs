//! qf-lampsteps: the engine's decode of one RAW (or .straw), summarised so that an independent
//! Python decode (rawpy, `raw_image_visible`) can be compared with it.
//!
//! Prints the active region, the levels, the per-CFA-site sums over the whole active area and over
//! one fixed 512 x 512 block, and the first eight samples of the active area's first two rows.
//!
//! ```text
//! cargo run --locked --release --jobs 6 -p strehl-raw --example qf-lampsteps-decode-check -- FILE
//! ```

use std::path::PathBuf;

fn main() {
    let path = PathBuf::from(std::env::args_os().nth(1).expect("usage: decode-check FILE"));
    let f = strehl_raw::decode(&path).expect("decode");
    let a = f.active;
    println!(
        "active x={} y={} w={} h={} stride={} buffer_height={}",
        a.x, a.y, a.width, a.height, f.stride, f.buffer_height
    );
    println!("levels black={} white={}", f.levels.black, f.levels.white);
    let mut whole = [0u64; 4];
    for y in 0..a.height {
        let row = f.active_row(y);
        for (x, v) in row.iter().enumerate() {
            whole[(y % 2) * 2 + (x % 2)] += *v as u64;
        }
    }
    println!("whole_site_sums {} {} {} {}", whole[0], whole[1], whole[2], whole[3]);
    let (by, bx) = (2048usize, 3072usize);
    let mut block = [0u64; 4];
    for y in by..by + 512 {
        let row = f.active_row(y);
        for x in bx..bx + 512 {
            block[(y % 2) * 2 + (x % 2)] += row[x] as u64;
        }
    }
    println!("block_2048_3072_site_sums {} {} {} {}", block[0], block[1], block[2], block[3]);
    for y in 0..2 {
        let row = f.active_row(y);
        println!("row{} {:?}", y, &row[..8]);
    }
}

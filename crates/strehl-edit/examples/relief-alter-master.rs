//! Lane relief, round 3: a different render of a master under the same size, for the staleness check
//! (the nearest thing to a re-stack without the rig). Rows `y0..y1` are multiplied by `factor`; every
//! other sample, the size and the description (baseline, baked recipe) are kept.
//!
//! usage: relief-alter-master <in master.tiff> <out master.tiff> <y0> <y1> <factor>
use anyhow::Result;
use std::path::PathBuf;

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let mut image = strehl_edit::load_tiff(&PathBuf::from(&a[0]))?;
    let (y0, y1, k): (usize, usize, f32) = (a[2].parse()?, a[3].parse()?, a[4].parse()?);
    let w = image.width as usize;
    for v in &mut image.pixels[y0 * w * 3..y1 * w * 3] {
        *v *= k;
    }
    strehl_edit::save_linear_tiff(&PathBuf::from(&a[1]), &image)?;
    println!("altered rows {y0}..{y1} by {k}");
    Ok(())
}

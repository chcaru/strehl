//! Lane relief, round 3: what the field's identity costs when a master is opened. Loads the master
//! `n` times (`load_tiff`, which now hashes every sample once) and times the hash alone on the loaded
//! image, `n` times, in seconds.
//!
//! usage: relief-open-time <master.tiff> <n>
use anyhow::Result;
use std::{path::PathBuf, time::Instant};

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let path = PathBuf::from(&a[0]);
    let n: usize = a[1].parse()?;
    for i in 0..n {
        let t = Instant::now();
        let image = strehl_edit::load_tiff(&path)?;
        let load = t.elapsed().as_secs_f64();
        let t = Instant::now();
        let h = strehl_edit::relief_content_hash(&image);
        let hash = t.elapsed().as_secs_f64();
        println!("{i}\tload_s {load:.3}\thash_s {hash:.4}\t{h:016x}");
    }
    Ok(())
}

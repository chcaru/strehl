//! Works the fold's shader for a while: the self-test again and again on empty folders. `loop.py` samples where the CPU time goes.
//!     warm <folder> <seconds>
use std::{path::PathBuf, time::Instant};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let dir = PathBuf::from(&a[1]);
    let secs: u64 = a[2].parse().unwrap();
    let t = Instant::now();
    strehl_gpu::set_pipeline_cache_dir(dir.clone());
    println!("device {} after {:.2} s", strehl_gpu::memory_room().is_some(), t.elapsed().as_secs_f64());
    let mut n = 0;
    while t.elapsed().as_secs() < secs {
        let fresh = dir.join(format!("st-{}-{n}", std::process::id()));
        std::fs::create_dir_all(&fresh).unwrap();
        strehl_gpu::self_test(Some(&fresh)).unwrap();
        let _ = std::fs::remove_dir_all(&fresh);
        n += 1;
    }
    println!("{n} self-tests in {:.1} s", t.elapsed().as_secs_f64());
}

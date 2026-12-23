// What a PC pays once: the device with its pipelines, then the self-tests. The argument is the folder the files are kept in.
use std::{path::PathBuf, time::Instant};
fn main() {
    let dir = PathBuf::from(std::env::args().nth(1).unwrap());
    strehl_gpu::set_pipeline_cache_dir(dir.clone());
    let t = Instant::now();
    let room = strehl_gpu::memory_room(); // builds the shared device or reads it
    let a = t.elapsed();
    let t = Instant::now();
    let s = strehl_gpu::self_test(Some(&dir));
    let b = t.elapsed();
    println!("room {:?} {:.3} s; self_test {} {:.3} s", room.is_some(), a.as_secs_f64(), s.is_ok(), b.as_secs_f64());
    let t = Instant::now();
    let s = strehl_gpu::self_test_relative(Some(&dir));
    println!("self_test_relative {} {:.3} s", s.is_ok(), t.elapsed().as_secs_f64());
}

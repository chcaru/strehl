//! N11 speed bench: one pixel-shift group's measured assembly, stage by stage,
//! on loose RAW files, with a checksum of everything it writes so a faster
//! build can be shown to write the same bytes.
//!
//!   cargo run --release -p strehl-cli --example n11-bench -- REPS FILE1 FILE2 ...
//!
//! Prints the wall time of the members' fits, the field measurement and each
//! repetition of the assembly (on the whole machine's pool, or the pool
//! `RAYON_NUM_THREADS` sets), then the FNV-1a hash of the reference's buffer
//! and the three virtual members after the assembly, and the outcome line.
use anyhow::{Context, Result, ensure};
use std::path::PathBuf;
use std::time::Instant;
use strehl_cli::measured_assembly as n11;

fn fnv(h: &mut u64, data: &[u16]) {
    for v in data {
        for b in v.to_le_bytes() {
            *h ^= u64::from(b);
            *h = h.wrapping_mul(0x100_0000_01b3);
        }
    }
}

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    ensure!(a.len() >= 3, "usage: REPS FILE1 FILE2 ...");
    let reps: usize = a[0].parse()?;
    let files: Vec<PathBuf> = a[1..].iter().map(PathBuf::from).collect();
    let t = Instant::now();
    let frames: Vec<strehl_raw::Frame> = files
        .iter()
        .map(|p| strehl_raw::decode(p).with_context(|| p.display().to_string()))
        .collect::<Result<_>>()?;
    println!(
        "decode   {:8.1} ms ({} files)",
        t.elapsed().as_secs_f64() * 1e3,
        frames.len()
    );
    let f0 = &frames[0];
    let noise = strehl_core::profile::noise_model_for(
        &f0.camera,
        f0.iso,
        strehl_core::noise::Levels {
            black: f0.levels.black,
            white: f0.levels.white,
        },
    );
    let t = Instant::now();
    let fits = n11::measure_members(f0, &frames[1..]);
    println!("fits     {:8.1} ms", t.elapsed().as_secs_f64() * 1e3);
    let t = Instant::now();
    let fields = n11::measure_fields(f0, &frames[1..], &fits);
    println!("fields   {:8.1} ms", t.elapsed().as_secs_f64() * 1e3);
    let mut times = Vec::new();
    let mut last = None;
    for _ in 0..reps {
        let mut first = frames[0].clone();
        let members = frames[1..].to_vec();
        let t = Instant::now();
        let (o, three, _) = n11::assemble_group(
            &mut first,
            members,
            &fits,
            &fields,
            1.0,
            &noise,
            &n11::PARAMS,
        )
        .map_err(|_| anyhow::anyhow!("nothing placed"))?;
        times.push(t.elapsed().as_secs_f64() * 1e3);
        let mut h = 0xcbf2_9ce4_8422_2325u64;
        fnv(&mut h, &first.data);
        for m in &three {
            fnv(&mut h, &m.data);
        }
        last = Some((h, o));
    }
    times.sort_by(f64::total_cmp);
    println!(
        "assemble {:8.1} ms median of {} (min {:.1}, max {:.1})",
        times[times.len() / 2],
        times.len(),
        times[0],
        times[times.len() - 1]
    );
    let (h, o) = last.expect("one repetition");
    println!("checksum {h:016x}");
    println!("{}", o.report(0, "bench"));
    Ok(())
}

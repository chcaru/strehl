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
    if std::env::var("N11_PARTIAL").is_ok_and(|v| v == "1") {
        partial(&frames, &fits, &fields, &noise)?;
    }
    Ok(())
}

/// Partial assemblies over row windows (the restoration's reference tiles)
/// against the whole one: every row a partial one calls exact must hold
/// the whole one's samples in all four virtual members, with every row its
/// plan does not read overwritten first.
fn partial(
    frames: &[strehl_raw::Frame],
    fits: &[n11::MemberFit],
    fields: &[Option<n11::Field>],
    noise: &strehl_core::noise::NoiseModel,
) -> Result<()> {
    let mut whole = frames[0].clone();
    let (_, whole3, _) = n11::assemble_group(
        &mut whole,
        frames[1..].to_vec(),
        fits,
        fields,
        1.0,
        noise,
        &n11::PARAMS,
    )
    .map_err(|_| anyhow::anyhow!("nothing placed"))?;
    let bh = frames[0].buffer_height;
    let ay = frames[0].active.y;
    let ah = frames[0].active.height;
    let windows = [
        (ay, ay + 40),
        (ay + 1270, ay + 1290),
        (ay + 3000, ay + 3300),
        (ay + ah - 50, ay + ah + 1),
        (ay + 500, ay + 520),
    ];
    for (lo, hi) in windows {
        let mut want = vec![false; bh];
        want[lo..hi.min(bh)].fill(true);
        // Two windows at once, as a frame with in-focus tiles in two places.
        want[(lo + 2000).min(bh - 1)..(hi + 2000).min(bh)].fill(true);
        let (plan, input) = n11::row_plan(&frames[0], fits, fields, 1.0, &want);
        let mut inputs = frames.to_vec();
        for f in &mut inputs {
            for (b, keep) in input.iter().enumerate() {
                if !keep {
                    f.data[b * f.stride..(b + 1) * f.stride].fill(65535);
                }
            }
        }
        let mut first = inputs.remove(0);
        let t = Instant::now();
        let (three, valid) = n11::assemble_group_rows(
            &mut first,
            inputs,
            fits,
            fields,
            1.0,
            noise,
            &n11::PARAMS,
            &plan,
            &input,
        )
        .map_err(|_| anyhow::anyhow!("partial refused"))?;
        let ms = t.elapsed().as_secs_f64() * 1e3;
        let missed = (0..bh).filter(|&b| want[b] && !valid[b]).count();
        let mut wrong = 0usize;
        for (b, ok) in valid.iter().enumerate() {
            if !ok {
                continue;
            }
            let row = b * first.stride..(b + 1) * first.stride;
            let same = first.data[row.clone()] == whole.data[row.clone()]
                && three
                    .iter()
                    .zip(&whole3)
                    .all(|(m, w)| m.data[row.clone()] == w.data[row.clone()]);
            wrong += usize::from(!same);
        }
        println!(
            "partial  rows {lo}..{hi} (+2000): read {} rows, exact {} rows, wanted-not-exact {missed}, differing {wrong}, {ms:.1} ms",
            input.iter().filter(|v| **v).count(),
            valid.iter().filter(|v| **v).count()
        );
        ensure!(missed == 0 && wrong == 0, "partial assembly differs");
    }
    Ok(())
}

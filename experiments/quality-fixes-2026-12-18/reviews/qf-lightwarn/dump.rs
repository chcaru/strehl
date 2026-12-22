//! Review of qf-lightwarn: the block sums of every complete group of a capture (superseded tries and highlight
//! rungs included), kept so that any estimator can be tried on them without decoding again.
//!
//!     review-lightwarn-dump <capture> <out prefix> <threads> [all-members] [planes A B]
//!
//! `<prefix>.jsonl`: one line a frame (plane, group, tier, shutter, member, used, cols, rows, near-clip count,
//! light_seconds). `<prefix>.f32`: per line, cols * rows * 5 little-endian f32 (the four CFA sums over black per
//! block, then 1.0 for a near-clip block). `<prefix>.reading.jsonl`: the lane's own journal lines, from the lane's own
//! `Tracker`, over the groups the stack uses. Read only: nothing is written into the capture.
use std::io::Write;

use rayon::prelude::*;
use serde_json::{Value, json};
use strehl_cli::{light_check, pixel_shift_cmd as ps};

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let run = std::path::PathBuf::from(&args[1]);
    let threads: usize = args[3].parse()?;
    let all_members = args.iter().any(|a| a == "all-members");
    let range = args.iter().position(|a| a == "planes").map(|i| {
        (
            args[i + 1].parse::<u64>().unwrap(),
            args[i + 2].parse::<u64>().unwrap(),
        )
    });
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()?;
    let all = ps::all_groups(&run)?;
    let used: std::collections::BTreeMap<u64, String> = ps::plane_groups(all.clone())
        .into_iter()
        .filter(|g| g.complete)
        .map(|g| (g.plane, g.key()))
        .collect();
    let mut jobs = Vec::new();
    for g in all.iter().filter(|g| g.complete) {
        if range.is_some_and(|(a, b)| g.plane < a || g.plane > b) {
            continue;
        }
        for m in 0..g.files.len() {
            if m == 0 || all_members {
                jobs.push((g, m));
            }
        }
    }
    let mut index = std::fs::File::create(format!("{}.jsonl", args[2]))?;
    let mut sums = std::io::BufWriter::new(std::fs::File::create(format!("{}.f32", args[2]))?);
    let mut held: Vec<(u64, light_check::Held)> = Vec::new();
    for chunk in jobs.chunks(threads) {
        let part: Vec<anyhow::Result<(light_check::Held, f64)>> = pool.install(|| {
            chunk
                .par_iter()
                .map(|(g, m)| {
                    let f = strehl_raw::decode(&g.files[*m].path)?;
                    let t = std::time::Instant::now();
                    let h = light_check::Held::of(g, &f);
                    Ok((h, t.elapsed().as_secs_f64()))
                })
                .collect()
        });
        for ((g, m), r) in chunk.iter().zip(part) {
            let (h, secs) = r?;
            let s = &h.signature;
            let base = g.tier == ps::Tier::Base;
            let is_used = base && used.get(&g.plane) == Some(&g.key());
            writeln!(
                index,
                "{}",
                json!({"plane": g.plane, "group": g.key(), "tier": g.tier.name(), "shutter": g.shutter,
                    "member": m + 1, "members": g.files.len(), "used": is_used, "name": g.files[*m].name,
                    "target": g.target, "iso": h.iso, "cols": s.cols, "rows": s.rows, "samples": s.samples,
                    "near_clip": s.near_clip.iter().filter(|c| **c).count(), "light_seconds": secs})
            )?;
            for (b, c) in s.sums.iter().zip(&s.near_clip) {
                for v in b {
                    sums.write_all(&v.to_le_bytes())?;
                }
                sums.write_all(&f32::from(u8::from(*c)).to_le_bytes())?;
            }
            if is_used && *m == 0 {
                held.push((g.plane, h));
            }
        }
    }
    sums.flush()?;
    held.sort_by_key(|(p, _)| *p);
    let mut tracker = light_check::Tracker::default();
    let mut lines: Vec<Value> = Vec::new();
    for (p, h) in held {
        let group = h.group.clone();
        let light = tracker.push(p, h, |_| None);
        lines.push(json!({"plane": p, "group_id": group, "verdict": "decoded", "light": light}));
    }
    let mut f = std::fs::File::create(format!("{}.reading.jsonl", args[2]))?;
    for l in &lines {
        writeln!(f, "{l}")?;
    }
    let r = light_check::reading_of(lines.iter(), None);
    println!(
        "{}",
        json!({"capture": run.file_name().and_then(|n| n.to_str()), "frames": jobs.len(), "used": used.len(),
            "words": r.words(), "live": r.live_words(), "summary": light_check::summary_line(&r),
            "steady_words": light_check::steady_words(&r, Some(used.len())), "reading": format!("{r:?}")})
    );
    Ok(())
}

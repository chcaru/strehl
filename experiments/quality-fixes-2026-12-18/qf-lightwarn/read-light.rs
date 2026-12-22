//! qf-lightwarn: the light measure of `strehl follow`, run over a finished capture with member 1 only.
//!
//!     cargo run --locked --release -p strehl-cli --example lightwarn-read -- <capture> <out.jsonl> [threads]
//!
//! For each base plane's group as the stack uses it (`pixel_shift_cmd::plane_groups`), in plane order, member 1
//! is decoded by the engine's decoder and pushed through the checker's own `light_check::Tracker`, exactly as
//! `strehl follow` does for a capture as it arrives; the planes' lines (plane, group, links, and the seconds the
//! signature took) are written to `out.jsonl`, and the reading and its words are printed. The four-shot gate is
//! not run, so the lines carry no gains (the reading inside a group is the checker's, not this tool's). Read only:
//! nothing is written into the capture.
use std::io::Write;
use std::time::Instant;

use rayon::prelude::*;
use serde_json::{Value, json};
use strehl_cli::light_check;
use strehl_core::light_steps::{percent_of, step_percent};

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    anyhow::ensure!(
        args.len() >= 3,
        "usage: lightwarn-read <capture> <out.jsonl> [threads]"
    );
    let run = std::path::PathBuf::from(&args[1]);
    let threads: usize = args.get(3).map_or(Ok(3), |t| t.parse())?;
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()?;
    let groups =
        strehl_cli::pixel_shift_cmd::plane_groups(strehl_cli::pixel_shift_cmd::all_groups(&run)?);
    let groups: Vec<_> = groups.into_iter().filter(|g| g.complete).collect();
    let started = Instant::now();
    // Decode in batches of `threads` (the memory of one decoded frame each), keep only the signatures.
    let mut held = Vec::with_capacity(groups.len());
    for chunk in groups.chunks(threads) {
        let part: Vec<anyhow::Result<(light_check::Held, f64)>> = pool.install(|| {
            chunk
                .par_iter()
                .map(|g| {
                    let f = strehl_raw::decode(&g.files[0].path)?;
                    let t = Instant::now();
                    let h = light_check::Held::of(g, &f);
                    Ok((h, t.elapsed().as_secs_f64()))
                })
                .collect()
        });
        for p in part {
            held.push(p?);
        }
    }
    let decoded = started.elapsed().as_secs_f64();
    let mut tracker = light_check::Tracker::default();
    let mut out = std::fs::File::create(&args[2])?;
    let mut lines: Vec<Value> = Vec::new();
    for (g, (h, secs)) in groups.iter().zip(held) {
        // The frame's mean light over black per colour, every block counted
        // (near-clip ones too): a second, independent reading of a change of
        // the light (defocus moves light about but keeps its total; only light
        // leaving the frame or clipping changes it).
        let n = h.signature.sums.len() as f64 * f64::from(h.signature.samples);
        let mean: Vec<f64> = (0..4)
            .map(|s| {
                h.signature
                    .sums
                    .iter()
                    .map(|b| f64::from(b[s]))
                    .sum::<f64>()
                    / n
            })
            .collect();
        let near_clip = h.signature.near_clip.iter().filter(|c| **c).count();
        let t = Instant::now();
        let light = tracker.push(g.plane, h, |_| None);
        let v = json!({"plane": g.plane, "group_id": g.key(), "verdict": "decoded", "light": light,
            "mean_dn": mean, "near_clip_blocks": near_clip,
            "signature_seconds": secs, "link_seconds": t.elapsed().as_secs_f64()});
        writeln!(out, "{v}")?;
        lines.push(v);
    }
    let r = light_check::reading_of(lines.iter(), None);
    let site_max = r.largest_step.map(|s| {
        s.step
            .sites
            .iter()
            .flatten()
            .map(|v| step_percent(*v))
            .fold(0.0, f64::max)
    });
    let summary = json!({
        "capture": run.file_name().and_then(|n| n.to_str()),
        "planes": r.planes,
        "neighbours": r.neighbours,
        "largest_step_pct": r.largest_step.map(|s| step_percent(s.step.joint)),
        "largest_step_planes": r.largest_step.map(|s| [s.from, s.to]),
        "largest_step_site_max_pct": site_max,
        "window16_pct": r.window.map(|w| percent_of(w.log)),
        "window16_planes": r.window.map(|w| [w.from, w.to]),
        "range_pct": r.range.map(|w| percent_of(w.log)),
        "range_planes": r.range.map(|w| [w.from, w.to]),
        "step_warns": r.step_warns(),
        "window_warns": r.window_warns(),
        "words": r.words(),
        "live_words": r.live_words(),
        "summary_line": light_check::summary_line(&r),
        "decode_and_signature_seconds": decoded,
        "threads": threads,
    });
    println!("{summary}");
    Ok(())
}

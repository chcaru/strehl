//! Survey 2026-12-05 C16: `strehl run-report <capture>`, one row per group.
//!
//! Every investigation of a capture so far rebuilt the same join by hand:
//! the journal's focus, exposure, buffered-group and retake events, which
//! group the render keeps for each plane and tier, and how the members sat.
//! This reads `events.jsonl` (and, with `--groups`, a group journal written
//! by a render or `strehl follow` under `STREHL_GROUP_JOURNAL`) and prints
//! that table, then a summary. It reads; it writes nothing into the capture.
//!
//! A group is **kept** when it is the last complete group of its plane and
//! tier, which is the group the render folds (`pixel_shift_cmd`); an earlier
//! one is **superseded** (a retake replaced it). The retake column gives
//! the retake number and reason the journal recorded before the group.

use anyhow::{Context, Result};
use serde_json::{Value, json};
use std::collections::{BTreeMap, HashMap};
use std::path::{Path, PathBuf};

#[derive(clap::Args, Debug)]
pub struct RunReportArgs {
    /// Capture folder (its `events.jsonl`).
    pub dir: PathBuf,
    /// A group journal (`STREHL_GROUP_JOURNAL`, written by a render or
    /// `strehl follow`): adds each group's member placement against its
    /// tier's mean (the stillness of `stillness` in a render's log).
    #[arg(long)]
    pub groups: Option<PathBuf>,
    /// Write the rows as JSON lines to this file as well.
    #[arg(long)]
    pub json: Option<PathBuf>,
}

/// One buffered group, as the journal recorded it.
#[derive(Clone, Debug, PartialEq)]
pub struct Row {
    pub ordinal: Option<u64>,
    pub plane: Option<u64>,
    pub tier: String,
    pub group: String,
    pub shutter: Option<u64>,
    pub iso: Option<u64>,
    pub target: Option<u64>,
    /// Seconds from the journal's first event to the group's buffering.
    pub at_s: f64,
    /// The focus move's own time before this group, when it had one.
    pub focus_s: Option<f64>,
    /// The camera's time for the group (`camera_reply.seconds`).
    pub group_s: Option<f64>,
    pub members: usize,
    pub complete: bool,
    /// `(retake number, reason)` when the journal announced this group as
    /// a retake.
    pub retake: Option<(u64, String)>,
    pub kept: bool,
    /// Member 1's SHA-256, the group journal's key.
    pub sha256: Option<String>,
    /// Largest distance of members 2-4 from their tier's mean placement, px.
    pub placement_px: Option<f64>,
}

/// What the journal says about the run besides its groups.
#[derive(Debug, Default)]
pub struct Run {
    pub rows: Vec<Row>,
    pub duration_s: f64,
    pub error_correction: Option<Value>,
    pub camera_power: Option<Value>,
    pub finished: Option<Value>,
    pub highlight_reactions: usize,
}

/// Read a capture's journal into rows (in journal order).
pub fn read(events: &str) -> Result<Run> {
    let mut run = Run::default();
    let (mut t0, mut last) = (None::<u64>, 0u64);
    let mut focus: HashMap<u64, f64> = HashMap::new();
    let mut retake: HashMap<u64, (u64, String)> = HashMap::new();
    for (n, line) in events.lines().enumerate() {
        if line.trim().is_empty() {
            continue;
        }
        let e: Value =
            serde_json::from_str(line).with_context(|| format!("events.jsonl line {}", n + 1))?;
        let unix = e["unix_ms"].as_u64();
        if let Some(u) = unix {
            t0.get_or_insert(u);
            last = last.max(u);
        }
        let d = &e["data"];
        match e["event"].as_str().unwrap_or_default() {
            "focus_complete" => {
                if let (Some(o), Some(s)) =
                    (d["ordinal"].as_u64(), d["response"]["seconds"].as_f64())
                {
                    focus.insert(o, s);
                }
            }
            "retake_intent" => {
                if let Some(o) = d["ordinal"].as_u64() {
                    let reason = d["reason"].as_str().unwrap_or("").to_string();
                    retake.insert(o, (d["retake"].as_u64().unwrap_or(1), reason));
                }
            }
            "capture_buffered" => {
                let files = d["response"]["files"]
                    .as_array()
                    .cloned()
                    .unwrap_or_default();
                let first = files.first().cloned().unwrap_or(Value::Null);
                let ordinal = d["ordinal"].as_u64();
                let members = first["members"].as_u64().unwrap_or(files.len() as u64) as usize;
                let tier = d["tier"]
                    .as_str()
                    .or_else(|| first["tier"].as_str())
                    .unwrap_or("base")
                    .to_string();
                run.rows.push(Row {
                    ordinal,
                    plane: first["plane"].as_u64(),
                    tier: tier.clone(),
                    group: first["group_id"]
                        .as_str()
                        .or_else(|| d["response"]["camera_reply"]["group_id"].as_str())
                        .unwrap_or("")
                        .to_string(),
                    shutter: d["exposure"]["shutter"].as_u64(),
                    iso: d["exposure"]["iso"].as_u64(),
                    target: d["target"].as_u64(),
                    at_s: unix.zip(t0).map_or(0.0, |(u, t)| (u - t) as f64 / 1000.0),
                    // A focus move belongs to the first group after it.
                    focus_s: ordinal.and_then(|o| focus.remove(&o)),
                    group_s: d["response"]["camera_reply"]["seconds"]
                        .as_f64()
                        .or_else(|| d["response"]["camera_seconds"].as_f64()),
                    members,
                    complete: members > 0 && files.len() == members,
                    retake: ordinal.and_then(|o| retake.remove(&o)),
                    kept: false,
                    sha256: first["sha256"].as_str().map(String::from),
                    placement_px: None,
                });
            }
            "error_correction" => run.error_correction = Some(d.clone()),
            "camera_power" => run.camera_power = Some(d.clone()),
            "finished" => run.finished = Some(d.clone()),
            "highlight_reaction" => run.highlight_reactions += 1,
            _ => {}
        }
    }
    run.duration_s = t0.map_or(0.0, |t| (last - t) as f64 / 1000.0);
    // The render folds the last complete group of each plane and tier.
    let mut last_of: HashMap<(Option<u64>, String), usize> = HashMap::new();
    for (i, r) in run.rows.iter().enumerate() {
        if r.complete {
            last_of.insert((r.plane, r.tier.clone()), i);
        }
    }
    for i in last_of.into_values() {
        run.rows[i].kept = true;
    }
    Ok(run)
}

/// Add each group's member placement from a group journal: the largest
/// distance of members 2-4 from their tier's mean placement over the kept
/// and superseded groups the journal holds.
pub fn add_placements(run: &mut Run, placements: &HashMap<String, [[f64; 2]; 4]>) {
    let mut by_tier: BTreeMap<String, Vec<[[f64; 2]; 4]>> = BTreeMap::new();
    for r in &run.rows {
        if let Some(p) = r.sha256.as_ref().and_then(|s| placements.get(s)) {
            by_tier.entry(r.tier.clone()).or_default().push(*p);
        }
    }
    let means: BTreeMap<String, [[f64; 2]; 4]> = by_tier
        .into_iter()
        .map(|(tier, v)| {
            let n = v.len() as f64;
            let mean = std::array::from_fn(|k| {
                std::array::from_fn(|a| v.iter().map(|g| g[k][a]).sum::<f64>() / n)
            });
            (tier, mean)
        })
        .collect();
    for r in &mut run.rows {
        let (Some(p), Some(mean)) = (
            r.sha256.as_ref().and_then(|s| placements.get(s)),
            means.get(&r.tier),
        ) else {
            continue;
        };
        r.placement_px = Some(
            (1..4)
                .map(|k| (p[k][0] - mean[k][0]).hypot(p[k][1] - mean[k][1]))
                .fold(0.0, f64::max),
        );
    }
}

fn shutter_text(code: Option<u64>) -> String {
    code.and_then(crate::pixel_shift_cmd::shutter_seconds)
        .map_or("-".into(), |s| {
            // A fraction only where the camera's value is one (1/15, not
            // 0.4 s as "1/2").
            let inv = 1.0 / s;
            if s < 1.0 && (inv - inv.round()).abs() < 0.01 {
                format!("1/{inv:.0}")
            } else {
                format!("{s} s")
            }
        })
}

fn opt<T: std::fmt::Display>(v: Option<T>) -> String {
    v.map_or("-".into(), |v| v.to_string())
}

/// The table and the summary, as printed.
pub fn render(run: &Run) -> String {
    let mut out = String::new();
    out.push_str(
        "  #  plane  tier       shutter   target     at s  focus s  group s  members  retake            fate        placement px\n",
    );
    for (i, r) in run.rows.iter().enumerate() {
        let retake = r
            .retake
            .as_ref()
            .map_or("-".into(), |(n, why)| format!("{n}: {why}"));
        let fate = if !r.complete {
            "incomplete"
        } else if r.kept {
            "kept"
        } else {
            "superseded"
        };
        out.push_str(&format!(
            "{:>3}  {:>5}  {:<9}  {:>7}  {:>7}  {:>7.1}  {:>7}  {:>7}  {:>4}/{:<2}  {:<16.16}  {:<10}  {}\n",
            i + 1,
            opt(r.plane),
            r.tier,
            shutter_text(r.shutter),
            opt(r.target),
            r.at_s,
            r.focus_s.map_or("-".into(), |s| format!("{s:.2}")),
            r.group_s.map_or("-".into(), |s| format!("{s:.2}")),
            r.members,
            r.members,
            retake,
            fate,
            r.placement_px.map_or("-".into(), |p| format!("{p:.3}")),
        ));
    }
    let mut tiers: BTreeMap<&str, (usize, usize, usize, Vec<f64>)> = BTreeMap::new();
    for r in &run.rows {
        let t = tiers.entry(&r.tier).or_default();
        t.0 += 1;
        t.1 += usize::from(r.kept);
        t.2 += usize::from(r.retake.is_some());
        if let Some(s) = r.group_s {
            t.3.push(s);
        }
    }
    out.push_str(&format!(
        "\nrun             : {} groups over {:.1} min",
        run.rows.len(),
        run.duration_s / 60.0
    ));
    if let Some(f) = &run.finished {
        out.push_str(&format!(
            "; finished {} ({} planes)",
            f["outcome"].as_str().unwrap_or("?"),
            opt(f["completed"].as_u64())
        ));
    }
    out.push('\n');
    for (tier, (n, kept, retakes, mut secs)) in tiers {
        secs.sort_by(f64::total_cmp);
        let median = secs.get(secs.len() / 2).copied();
        out.push_str(&format!(
            "{tier:<16}: {n} groups, {kept} kept, {} superseded or incomplete, {retakes} announced as retakes; camera time median {}\n",
            n - kept,
            median.map_or("-".into(), |s| format!("{s:.2} s")),
        ));
    }
    // Reasons carry their measurement ("by 0.210 photosite"): count them by
    // their words up to the first number or bracket.
    let mut reasons: BTreeMap<&str, usize> = BTreeMap::new();
    for r in &run.rows {
        if let Some((_, why)) = &r.retake {
            let cut = why
                .find(|c: char| c.is_ascii_digit() || c == '(')
                .unwrap_or(why.len());
            let kind = why[..cut].trim_end_matches([' ', ':', ',']);
            *reasons
                .entry(if kind.is_empty() { why.as_str() } else { kind })
                .or_default() += 1;
        }
    }
    for (why, n) in reasons {
        out.push_str(&format!("retake reason   : {n} x {why}\n"));
    }
    if let Some(ec) = &run.error_correction {
        out.push_str(&format!("error correction: {ec}\n"));
    }
    if let Some(p) = &run.camera_power {
        out.push_str(&format!(
            "camera power    : on {} s at the start{}\n",
            opt(p["on_for_s"].as_u64()),
            if p["known"] == json!(false) {
                " (at least: the controller started with it on)"
            } else {
                ""
            }
        ));
    }
    if run.highlight_reactions > 0 {
        out.push_str(&format!(
            "highlight      : {} reactions journalled\n",
            run.highlight_reactions
        ));
    }
    out
}

pub fn run(args: &RunReportArgs) -> Result<()> {
    let path = args.dir.join("events.jsonl");
    let text = std::fs::read_to_string(&path).with_context(|| format!("{}", path.display()))?;
    let mut report = read(&text)?;
    if let Some(groups) = &args.groups {
        let placements = crate::pixel_shift_cmd::journal_placements(groups)?;
        add_placements(&mut report, &placements);
    }
    print!("{}", render(&report));
    if let Some(out) = &args.json {
        write_json(out, &report)?;
    }
    Ok(())
}

fn write_json(out: &Path, run: &Run) -> Result<()> {
    let mut text = String::new();
    for r in &run.rows {
        text.push_str(
            &json!({
                "ordinal": r.ordinal, "plane": r.plane, "tier": r.tier, "group": r.group,
                "shutter": r.shutter, "iso": r.iso, "target": r.target, "at_s": r.at_s,
                "focus_s": r.focus_s, "group_s": r.group_s, "members": r.members,
                "complete": r.complete, "kept": r.kept,
                "retake": r.retake.as_ref().map(|(n, why)| json!({"n": n, "reason": why})),
                "sha256": r.sha256, "placement_px": r.placement_px,
            })
            .to_string(),
        );
        text.push('\n');
    }
    std::fs::write(out, text).with_context(|| format!("{}", out.display()))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn buffered(
        ordinal: u64,
        plane: u64,
        tier: Option<&str>,
        group: &str,
        files: usize,
        at: u64,
    ) -> String {
        let files: Vec<Value> = (1..=files)
            .map(|k| {
                json!({"plane": plane, "group_id": group, "member_index": k, "members": 4,
                       "sha256": format!("{group}-{k}"), "tier": tier.unwrap_or("base")})
            })
            .collect();
        let mut data = json!({"ordinal": ordinal, "target": 100 + plane,
                              "exposure": {"iso": 100, "shutter": 262154},
                              "response": {"files": files, "camera_reply": {"seconds": 4.5}}});
        if let Some(t) = tier {
            data["tier"] = json!(t);
        }
        json!({"event": "capture_buffered", "unix_ms": at, "data": data}).to_string()
    }

    #[test]
    fn a_retaken_plane_keeps_its_last_complete_group_and_names_the_retake() {
        let lines = [
            json!({"event": "created", "unix_ms": 1000}).to_string(),
            json!({"event": "focus_complete", "unix_ms": 2000,
                   "data": {"ordinal": 0, "response": {"seconds": 1.25}}})
            .to_string(),
            buffered(0, 1, None, "g1", 4, 7000),
            buffered(0, 1, Some("highlight"), "h1", 4, 9000),
            json!({"event": "retake_intent", "unix_ms": 9500,
                   "data": {"ordinal": 0, "retake": 1, "reason": "member slipped by 0.3 px"}})
            .to_string(),
            buffered(0, 1, None, "g1b", 4, 15000),
            buffered(1, 2, None, "g2", 3, 21000),
            json!({"event": "finished", "unix_ms": 61000,
                   "data": {"outcome": "complete", "completed": 2}})
            .to_string(),
        ];
        let run = read(&lines.join("\n")).unwrap();
        let fate: Vec<(&str, bool, bool)> = run
            .rows
            .iter()
            .map(|r| (r.group.as_str(), r.kept, r.complete))
            .collect();
        assert_eq!(
            fate,
            [
                ("g1", false, true),
                ("h1", true, true),
                ("g1b", true, true),
                ("g2", false, false)
            ]
        );
        assert_eq!(run.rows[0].focus_s, Some(1.25));
        assert_eq!(run.rows[2].focus_s, None);
        assert_eq!(
            run.rows[2].retake,
            Some((1, "member slipped by 0.3 px".into()))
        );
        assert_eq!(run.rows[0].retake, None);
        assert_eq!(run.rows[1].tier, "highlight");
        assert_eq!(run.rows[2].at_s, 14.0);
        assert_eq!(run.duration_s, 60.0);
        let text = render(&run);
        assert!(text.contains("superseded"), "{text}");
        assert!(text.contains("0.4 s"), "0.4 s is not a fraction: {text}");
        assert_eq!(shutter_text(Some(65551)), "1/15");
        assert!(
            text.contains("retake reason   : 1 x member slipped by"),
            "{text}"
        );
        assert!(text.contains("finished complete (2 planes)"), "{text}");
    }

    #[test]
    fn a_placement_is_the_members_largest_distance_from_their_tier_mean() {
        let lines = [
            buffered(0, 1, None, "a", 4, 1000),
            buffered(1, 2, None, "b", 4, 2000),
        ];
        let mut run = read(&lines.join("\n")).unwrap();
        let base = [[0.0, 0.0], [0.0, -1.0], [1.0, -1.0], [1.0, 0.0]];
        let mut moved = base;
        moved[2][0] += 0.2;
        let placements = HashMap::from([("a-1".to_string(), base), ("b-1".to_string(), moved)]);
        add_placements(&mut run, &placements);
        let p: Vec<f64> = run.rows.iter().map(|r| r.placement_px.unwrap()).collect();
        assert!(
            (p[0] - 0.1).abs() < 1e-12 && (p[1] - 0.1).abs() < 1e-12,
            "{p:?}"
        );
    }
}

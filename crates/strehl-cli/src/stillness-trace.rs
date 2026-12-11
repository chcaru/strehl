//! The stillness trace of a stack (the image-quality frontier plan, capture
//! item C8 step 7, `docs/proposals/2026-12-image-quality-frontier/capture.md`):
//! where the shots of each four-shot group landed, along the stack and with
//! the time, the spans a hold covered and the planes that were less still.
//! A user with no holds learns that something disturbed the stand and when;
//! a user with holds sees whether they worked.
//!
//! **Input.** The per-group record a render writes beside its output
//! (`<out>` with its extension replaced by [`FILE_SUFFIX`], lane p4a's
//! `pixel-shift-report.rs`; parsed here as JSON, versions 1 and 2), and
//! optionally the capture's journal (`events.jsonl`) for the holds' events
//! (lane c8a's `strehl-capture/src/hold.rs`).
//!
//! **Score.** Per group: for each of members 2-4 whose residual was measured,
//! its `position` (photosites; member k's photosite p + position sees member
//! 1's p, x across, y down) less that member's median position over the
//! stack, per axis. The median removes what the pixel-shift mechanism puts
//! in every group (its constant bias against the nominal sequence), so what
//! is left is how far the shots landed from their usual places. The group's
//! score is the rms over its measured members of that distance. A member
//! whose residual is null, or whose position is not finite, is unmeasured;
//! from version 2 on, so is a member whose `sigma` is null (the record's
//! word for a fit the gate calls unmeasurable: on lane p4b's dense-stack
//! records those members sit 5 to 10 photosites off and would otherwise
//! read as a shaking stand). A group with no measured member has no score
//! and is skipped. `sigma` (version 2) is the measured members' stated
//! sigmas combined the same way.
//!
//! **Less still** (design choices inside the item, lane c8b). The
//! baseline is the median score over the stack and `s` its robust spread,
//! 1.4826 times the median absolute deviation. Two tests flag groups:
//!
//! 1. *One group:* its score exceeds `baseline + max(3 s, 2 sigma, FLOOR)`
//!    (`sigma` when the record states one). [`Trace::limit`] is this limit
//!    without the sigma term.
//! 2. *A window of [`WINDOW`] consecutive measured groups:* their mean
//!    score exceeds the window limit `baseline + max(3 s / sqrt(W),
//!    2 rms(sigma) / sqrt(W), FLOOR)`. Its groups whose own score exceeds
//!    that limit are flagged. (Flagging every group of the window above the
//!    baseline was tried first and failed its control: one shaken group in
//!    eight was named as spans, and a step's span spilled four groups into
//!    the quiet neighbours.)
//!
//! The second test is there because a disturbance does not move every group:
//! on the round's 1 s furnace series (`rig/results-memberstack-stillE.json`)
//! the running furnace alternates groups at 0.4-0.7 photosite with groups as
//! still as before it started, and no run of three groups clears the
//! single-group limit, while windows of five do (lane c8b's record). The
//! window length was chosen after looking at that series, so that series is
//! not an independent test of it; the 3.2 s furnace series and the planted
//! tests are.
//!
//! Flagged groups with at most one unflagged measured group between them
//! form a run; a run of at least [`MIN_RUN`] flagged groups is a
//! [`LessStill`] span. [`FLOOR`] (0.05 photosite) is the smallest excess
//! worth naming: a blur of 0.05 photosite rms keeps 0.99 of the power at
//! 0.35 cycles/px, and the windows' own spread is 0.02-0.04 photosite
//! (exposure.md section 5). With fewer than [`MIN_GROUPS`] measured groups
//! nothing is judged (the spread is not known). A stack disturbed
//! throughout is its own baseline: the trace names changes along a stack,
//! not a constant state.
//!
//! **Times** are printed as local HH:MM; [`trace`] uses this machine's
//! offset from UTC, [`trace_at_offset`] a given one.

use std::path::{Path, PathBuf};

use anyhow::{Context, Result, bail};
use serde::{Deserialize, Serialize};

pub const FILE_SUFFIX: &str = "four-shot-groups.json";
/// The smallest excess over the baseline that is named (photosites).
pub const FLOOR: f64 = 0.05;
/// The window test's length (measured groups).
pub const WINDOW: usize = 5;
/// The fewest flagged groups that make a span.
pub const MIN_RUN: usize = 3;
/// The fewest measured groups the trace judges.
pub const MIN_GROUPS: usize = 6;
/// The robust spread's factor on the median absolute deviation.
pub const MAD_SIGMA: f64 = 1.4826;

/// `<out>` with its extension replaced by [`FILE_SUFFIX`]
/// (`result.tiff` gives `result.four-shot-groups.json`).
pub fn record_path(output: &Path) -> PathBuf {
    output.with_extension(FILE_SUFFIX)
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct TraceGroup {
    pub frame: usize,
    pub plane: Option<u64>,
    /// Member 1's time (version 2), else the binding event's.
    pub at_unix_ms: Option<u64>,
    /// How far the group's shots landed from their usual places, photosites
    /// rms over members 2-4; `None` when no member was measured.
    pub score: Option<f64>,
    /// The members' stated sigma, combined as the score (version 2).
    pub sigma: Option<f64>,
    pub verdict: Option<String>,
    /// Inside a [`LessStill`] span and flagged by a test.
    #[serde(default)]
    pub less_still: bool,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct HoldSpan {
    pub name: String,
    pub from_unix_ms: u64,
    pub to_unix_ms: Option<u64>,
    /// How it ended: `capture_end`, `cap`, `watchdog`, `by_hand`;
    /// `release_failed` when its release failed and no word was journalled.
    pub ended: Option<String>,
    /// When the settle wait was over.
    #[serde(default)]
    pub settled_unix_ms: Option<u64>,
    /// `hold_applied`'s outcome (`held`, `unknown`, `reminder`).
    #[serde(default)]
    pub outcome: Option<String>,
    /// The release failed (`hold_release_failed`).
    #[serde(default)]
    pub release_failed: bool,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct TraceMark {
    pub name: String,
    pub from_plane: Option<u64>,
    pub reason: String,
    pub at_unix_ms: Option<u64>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct LessStill {
    pub first_plane: u64,
    pub last_plane: u64,
    pub from_unix_ms: Option<u64>,
    pub to_unix_ms: Option<u64>,
    /// Measured groups from the first flagged one to the last.
    pub groups: usize,
    /// Their rms score (photosites).
    #[serde(default)]
    pub score_rms: Option<f64>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Trace {
    pub record_version: u32,
    pub groups: Vec<TraceGroup>,
    /// Median score (photosites).
    pub baseline: Option<f64>,
    /// The single-group limit without its sigma term.
    pub limit: Option<f64>,
    pub spans: Vec<HoldSpan>,
    pub marks: Vec<TraceMark>,
    pub less_still: Vec<LessStill>,
    pub lines: Vec<String>,
    /// The robust spread of the scores (1.4826 MAD).
    #[serde(default)]
    pub spread: Option<f64>,
    /// The rms score of the measured groups outside every span.
    #[serde(default)]
    pub elsewhere_rms: Option<f64>,
    /// The UTC offset the lines' times are in (minutes).
    #[serde(default)]
    pub utc_offset_minutes: i32,
}

fn median(v: &mut [f64]) -> Option<f64> {
    if v.is_empty() {
        return None;
    }
    v.sort_by(f64::total_cmp);
    let n = v.len();
    Some(if n % 2 == 1 {
        v[n / 2]
    } else {
        0.5 * (v[n / 2 - 1] + v[n / 2])
    })
}

fn rms(v: impl Iterator<Item = f64>) -> Option<f64> {
    let (mut s, mut n) = (0.0, 0usize);
    for x in v {
        s += x * x;
        n += 1;
    }
    (n > 0).then(|| (s / n as f64).sqrt())
}

fn pair(v: Option<&serde_json::Value>) -> Option<[f64; 2]> {
    let a = v?.as_array()?;
    if a.len() != 2 {
        return None;
    }
    let p = [a[0].as_f64()?, a[1].as_f64()?];
    p.iter().all(|x| x.is_finite()).then_some(p)
}

struct Member {
    member: u64,
    position: [f64; 2],
    sigma: Option<[f64; 2]>,
}

/// Members 2-4 whose residual and position were measured.
/// From version 2 a member also needs its `sigma`.
fn measured_members(g: &serde_json::Value, version: u64) -> Vec<Member> {
    let Some(ms) = g.get("members").and_then(|m| m.as_array()) else {
        return Vec::new();
    };
    ms.iter()
        .enumerate()
        .filter_map(|(i, m)| {
            pair(m.get("residual"))?;
            let sigma = pair(m.get("sigma"));
            if version >= 2 && sigma.is_none() {
                return None;
            }
            Some(Member {
                member: m
                    .get("member")
                    .and_then(|v| v.as_u64())
                    .unwrap_or(i as u64 + 2),
                position: pair(m.get("position"))?,
                sigma,
            })
        })
        .collect()
}

/// The local time of `ms` at `offset` minutes from UTC, `HH:MM`.
pub fn clock(ms: u64, utc_offset_minutes: i32) -> String {
    let s = (ms / 1000) as i64 + i64::from(utc_offset_minutes) * 60;
    let day = s.rem_euclid(86_400);
    format!("{:02}:{:02}", day / 3600, (day % 3600) / 60)
}

/// This machine's offset from UTC at `ms` (minutes); 0 where it cannot be
/// read (the lines then read UTC).
pub fn local_offset_minutes(ms: u64) -> i32 {
    #[cfg(windows)]
    {
        use windows_sys::Win32::Foundation::FILETIME;
        use windows_sys::Win32::Storage::FileSystem::FileTimeToLocalFileTime;
        // 100 ns ticks since 1601-01-01.
        let ticks = ms.saturating_mul(10_000) + 116_444_736_000_000_000;
        let utc = FILETIME {
            dwLowDateTime: ticks as u32,
            dwHighDateTime: (ticks >> 32) as u32,
        };
        let mut local = FILETIME {
            dwLowDateTime: 0,
            dwHighDateTime: 0,
        };
        // SAFETY: both pointers are to live FILETIMEs on this stack.
        let ok = unsafe { FileTimeToLocalFileTime(&utc, &mut local) };
        if ok == 0 {
            return 0;
        }
        let l = (u64::from(local.dwHighDateTime) << 32) | u64::from(local.dwLowDateTime);
        ((l as i64 - ticks as i64) / 600_000_000) as i32
    }
    #[cfg(not(windows))]
    {
        let _ = ms;
        0
    }
}

/// The trace, its times in this machine's local time.
pub fn trace(record: &serde_json::Value, journal: Option<&str>) -> Result<Trace> {
    let first = record
        .get("groups")
        .and_then(|g| g.as_array())
        .and_then(|g| {
            g.iter().find_map(|g| {
                g.get("member1_captured_unix_ms")
                    .and_then(|v| v.as_u64())
                    .or_else(|| g.get("captured_unix_ms").and_then(|v| v.as_u64()))
            })
        });
    let offset = first.map_or(0, local_offset_minutes);
    trace_at_offset(record, journal, offset)
}

/// Hold spans and marks from a capture journal's text.
fn holds(journal: &str) -> (Vec<HoldSpan>, Vec<TraceMark>) {
    let mut spans: Vec<HoldSpan> = Vec::new();
    let mut marks = Vec::new();
    for line in journal.lines() {
        let Ok(e) = serde_json::from_str::<serde_json::Value>(line.trim()) else {
            continue;
        };
        let (Some(event), d) = (e.get("event").and_then(|v| v.as_str()), &e["data"]) else {
            continue;
        };
        let name = || d.get("name").and_then(|v| v.as_str()).map(str::to_string);
        let ms = |k: &str| d.get(k).and_then(|v| v.as_u64());
        // The latest span of a hold that has not ended.
        let open = |spans: &[HoldSpan], n: &str| -> Option<usize> {
            spans
                .iter()
                .rposition(|s| s.name == n && s.to_unix_ms.is_none() && s.ended.is_none())
        };
        match event {
            "hold_applied" => {
                let (Some(n), Some(at)) = (name(), ms("held_at_unix_ms")) else {
                    continue;
                };
                let outcome = d
                    .get("outcome")
                    .and_then(|v| v.as_str())
                    .map(str::to_string);
                if outcome.as_deref() == Some("failed") {
                    // Nothing was held; its mark (reason `failed`) says so.
                    continue;
                }
                spans.push(HoldSpan {
                    name: n,
                    from_unix_ms: at,
                    to_unix_ms: None,
                    ended: None,
                    settled_unix_ms: None,
                    outcome,
                    release_failed: false,
                });
            }
            "holds_settled" => {
                let at = ms("settled_at_unix_ms");
                let names: Vec<String> = d
                    .get("holds")
                    .and_then(|h| h.as_array())
                    .map(|h| {
                        h.iter()
                            .filter_map(|v| v.as_str().map(str::to_string))
                            .collect()
                    })
                    .unwrap_or_default();
                for n in names {
                    if let Some(i) = open(&spans, &n) {
                        spans[i].settled_unix_ms = at;
                    }
                }
            }
            "hold_released" | "hold_release_failed" => {
                let Some(n) = name() else { continue };
                let failed = event == "hold_release_failed";
                let ended = d
                    .get("ended")
                    .and_then(|v| v.as_str())
                    .map(str::to_string)
                    .or_else(|| failed.then(|| "release_failed".to_string()));
                let i = match open(&spans, &n) {
                    Some(i) => i,
                    None => {
                        // A release without its applied event (a journal
                        // that begins late): the span from its own record.
                        if d.get("outcome").and_then(|v| v.as_str()) == Some("failed") {
                            continue;
                        }
                        let Some(at) = ms("held_at_unix_ms") else {
                            continue;
                        };
                        spans.push(HoldSpan {
                            name: n.clone(),
                            from_unix_ms: at,
                            to_unix_ms: None,
                            ended: None,
                            settled_unix_ms: ms("settled_at_unix_ms"),
                            outcome: d
                                .get("outcome")
                                .and_then(|v| v.as_str())
                                .map(str::to_string),
                            release_failed: false,
                        });
                        spans.len() - 1
                    }
                };
                let s = &mut spans[i];
                s.to_unix_ms = ms("released_at_unix_ms");
                s.ended = ended.or_else(|| Some("capture_end".into()));
                s.release_failed = failed;
                if s.settled_unix_ms.is_none() {
                    s.settled_unix_ms = ms("settled_at_unix_ms");
                }
            }
            "hold_marked" => {
                let Some(n) = name() else { continue };
                marks.push(TraceMark {
                    name: n,
                    from_plane: d.get("from_plane").and_then(|v| v.as_u64()),
                    reason: d
                        .get("reason")
                        .and_then(|v| v.as_str())
                        .unwrap_or("")
                        .to_string(),
                    at_unix_ms: e.get("unix_ms").and_then(|v| v.as_u64()),
                });
            }
            _ => {}
        }
    }
    (spans, marks)
}

fn plane_of(g: &TraceGroup) -> u64 {
    g.plane.unwrap_or(g.frame as u64 + 1)
}

/// The trace, its times at `utc_offset_minutes` from UTC.
pub fn trace_at_offset(
    record: &serde_json::Value,
    journal: Option<&str>,
    utc_offset_minutes: i32,
) -> Result<Trace> {
    let version = record
        .get("version")
        .and_then(|v| v.as_u64())
        .context("not a four-shot group record: no version")?;
    let Some(raw) = record.get("groups").and_then(|g| g.as_array()) else {
        bail!("not a four-shot group record: no groups");
    };
    // Members' positions and the stack's median position per member.
    let members: Vec<Vec<Member>> = raw.iter().map(|g| measured_members(g, version)).collect();
    let mut medians: std::collections::BTreeMap<u64, [f64; 2]> = Default::default();
    let ids: std::collections::BTreeSet<u64> = members.iter().flatten().map(|m| m.member).collect();
    for k in ids {
        let axis = |a: usize| {
            let mut v: Vec<f64> = members
                .iter()
                .flatten()
                .filter(|m| m.member == k)
                .map(|m| m.position[a])
                .collect();
            median(&mut v).unwrap_or(0.0)
        };
        medians.insert(k, [axis(0), axis(1)]);
    }
    let mut groups: Vec<TraceGroup> = raw
        .iter()
        .zip(&members)
        .enumerate()
        .map(|(i, (g, ms))| {
            let score = rms(ms.iter().map(|m| {
                let c = medians[&m.member];
                (m.position[0] - c[0]).hypot(m.position[1] - c[1])
            }));
            let sigma = rms(ms.iter().filter_map(|m| m.sigma.map(|s| s[0].hypot(s[1]))));
            TraceGroup {
                frame: g
                    .get("frame")
                    .and_then(|v| v.as_u64())
                    .map_or(i, |v| v as usize),
                plane: g.get("plane").and_then(|v| v.as_u64()),
                at_unix_ms: g
                    .get("member1_captured_unix_ms")
                    .and_then(|v| v.as_u64())
                    .or_else(|| g.get("captured_unix_ms").and_then(|v| v.as_u64())),
                score,
                sigma,
                verdict: g
                    .get("verdict")
                    .and_then(|v| v.as_str())
                    .map(str::to_string),
                less_still: false,
            }
        })
        .collect();
    let (spans, marks) = journal.map(holds).unwrap_or_default();

    // The measured groups, in record (frame) order.
    let measured: Vec<usize> = (0..groups.len())
        .filter(|&i| groups[i].score.is_some())
        .collect();
    let scores: Vec<f64> = measured.iter().map(|&i| groups[i].score.unwrap()).collect();
    let baseline = median(&mut scores.clone());
    let spread = baseline.map(|b| {
        let mut dev: Vec<f64> = scores.iter().map(|s| (s - b).abs()).collect();
        MAD_SIGMA * median(&mut dev).unwrap_or(0.0)
    });
    let judged = measured.len() >= MIN_GROUPS;
    let limit = match (baseline, spread) {
        (Some(b), Some(s)) if judged => Some(b + (3.0 * s).max(FLOOR)),
        _ => None,
    };
    let mut flagged = vec![false; measured.len()];
    if let (Some(b), Some(s), true) = (baseline, spread, judged) {
        for (j, &i) in measured.iter().enumerate() {
            let sig = groups[i].sigma.map_or(0.0, |x| 2.0 * x);
            if scores[j] > b + (3.0 * s).max(sig).max(FLOOR) {
                flagged[j] = true;
            }
        }
        let w = WINDOW;
        let root = (w as f64).sqrt();
        for start in 0..=measured.len().saturating_sub(w) {
            if measured.len() < w {
                break;
            }
            let win = start..start + w;
            let mean = scores[win.clone()].iter().sum::<f64>() / w as f64;
            let sig = rms(measured[win.clone()]
                .iter()
                .filter_map(|&i| groups[i].sigma))
            .map_or(0.0, |x| 2.0 * x / root);
            let wl = b + (3.0 * s / root).max(sig).max(FLOOR);
            if mean > wl {
                for j in win {
                    if scores[j] > wl {
                        flagged[j] = true;
                    }
                }
            }
        }
    }
    // Runs of flagged groups, a gap of one allowed.
    let mut runs: Vec<(usize, usize, usize)> = Vec::new(); // first, last (in `measured`), flagged count
    let mut j = 0;
    while j < measured.len() {
        if !flagged[j] {
            j += 1;
            continue;
        }
        let (first, mut last, mut count) = (j, j, 1);
        let mut k = j + 1;
        while k < measured.len() {
            if flagged[k] {
                last = k;
                count += 1;
                k += 1;
            } else if k + 1 < measured.len() && flagged[k + 1] {
                k += 1;
            } else {
                break;
            }
        }
        if count >= MIN_RUN {
            runs.push((first, last, count));
        }
        j = last + 1;
    }
    let mut less_still = Vec::new();
    let mut inside = vec![false; measured.len()];
    for &(first, last, _) in &runs {
        for (j, inside) in inside.iter_mut().enumerate().take(last + 1).skip(first) {
            *inside = true;
            if flagged[j] {
                groups[measured[j]].less_still = true;
            }
        }
        let (gf, gl) = (&groups[measured[first]], &groups[measured[last]]);
        less_still.push(LessStill {
            first_plane: plane_of(gf),
            last_plane: plane_of(gl),
            from_unix_ms: gf.at_unix_ms,
            to_unix_ms: gl.at_unix_ms,
            groups: last - first + 1,
            score_rms: rms(scores[first..=last].iter().copied()),
        });
    }
    let elsewhere_rms = rms((0..measured.len())
        .filter(|&j| !inside[j])
        .map(|j| scores[j]));

    // The lines.
    let hm = |ms: u64| clock(ms, utc_offset_minutes);
    let mut lines = Vec::new();
    if measured.is_empty() {
        lines.push(format!(
            "Stillness trace: no group's shots could be measured ({} groups)",
            groups.len()
        ));
    } else if !judged {
        lines.push(format!(
            "Stillness trace: {} measured group{}, too few to say which were less still; the shots landed {:.2} photosite rms from their usual places",
            measured.len(),
            if measured.len() == 1 { "" } else { "s" },
            rms(scores.iter().copied()).unwrap_or(0.0)
        ));
    } else if less_still.is_empty() {
        lines.push(format!(
            "Stillness trace: nothing disturbed the stand that the groups could see; the shots of a group landed {:.2} photosite rms from their usual places over {} groups",
            rms(scores.iter().copied()).unwrap_or(0.0),
            measured.len()
        ));
    } else {
        for s in &less_still {
            let when = match (s.from_unix_ms, s.to_unix_ms) {
                (Some(a), Some(b)) if hm(a) == hm(b) => format!(" ({})", hm(a)),
                (Some(a), Some(b)) => format!(" ({} to {})", hm(a), hm(b)),
                _ => String::new(),
            };
            let planes = if s.first_plane == s.last_plane {
                format!("Plane {}", s.first_plane)
            } else {
                format!("Planes {} to {}", s.first_plane, s.last_plane)
            };
            let during: Vec<&str> = spans
                .iter()
                .filter(|h| match (s.from_unix_ms, s.to_unix_ms) {
                    (Some(a), Some(b)) => {
                        h.from_unix_ms <= b && h.to_unix_ms.is_none_or(|t| t >= a)
                    }
                    _ => false,
                })
                .map(|h| h.name.as_str())
                .collect();
            lines.push(format!(
                "{planes}{when} {} less still: the shots of a group landed {:.2} photosite rms from their usual places against {:.2} elsewhere{}",
                if s.first_plane == s.last_plane { "was" } else { "were" },
                s.score_rms.unwrap_or(0.0),
                elsewhere_rms.unwrap_or(0.0),
                if during.is_empty() {
                    String::new()
                } else {
                    format!(", with {} held", during.join(" and "))
                }
            ));
        }
    }
    // Holds.
    let first_plane_from = |at: u64| -> Option<u64> {
        groups
            .iter()
            .find(|g| g.at_unix_ms.is_some_and(|t| t >= at))
            .map(plane_of)
    };
    for h in &spans {
        let mut l = match first_plane_from(h.from_unix_ms) {
            Some(p) => format!("Held by {} from plane {p}", h.name),
            None => format!("Held by {} from {}", h.name, hm(h.from_unix_ms)),
        };
        for m in marks.iter().filter(|m| m.name == h.name) {
            match m.from_plane {
                Some(p) => l.push_str(&format!("; marked from plane {p} ({})", m.reason)),
                None => l.push_str(&format!("; marked after the last shot ({})", m.reason)),
            }
        }
        if h.release_failed {
            l.push_str("; its release failed");
        } else {
            match (&h.to_unix_ms, &h.ended) {
                (Some(t), Some(e)) => l.push_str(&format!("; released at {} ({e})", hm(*t))),
                (None, Some(e)) => l.push_str(&format!("; ended ({e})")),
                _ => l.push_str("; no release journalled"),
            }
        }
        lines.push(l);
    }
    for m in marks
        .iter()
        .filter(|m| !spans.iter().any(|h| h.name == m.name))
    {
        lines.push(match m.from_plane {
            Some(p) => format!(
                "Not held by {}: marked from plane {p} ({})",
                m.name, m.reason
            ),
            None => format!("{}: marked after the last shot ({})", m.name, m.reason),
        });
    }
    // Lane c8b rework (review of c8b): what the trace can and cannot see,
    // and which record it read.
    lines.push(
        "The trace shows how far the shots of a group moved between exposures, not blur within one exposure: a fast disturbance (vibration, moving air) blurs every shot alike and does not show here at any shutter; \"Measure this hold\" measures that.".into(),
    );
    lines.push(if version >= 2 {
        format!(
            "Read from the per-group record, version {version}: members whose position the group check could not measure (no stated uncertainty) are left out."
        )
    } else {
        format!(
            "Read from the per-group record, version {version}: every member with a position is used (version 1 states no uncertainty)."
        )
    });

    Ok(Trace {
        record_version: u32::try_from(version).unwrap_or(u32::MAX),
        groups,
        baseline,
        limit,
        spans,
        marks,
        less_still,
        lines,
        spread,
        elsewhere_rms,
        utc_offset_minutes,
    })
}

// ------------------------------------------------------------------ CLI

#[derive(clap::Args, Debug)]
pub struct TraceArgs {
    /// The render's four-shot group record (`<out>.four-shot-groups.json`).
    pub record: PathBuf,
    /// The capture folder whose `events.jsonl` carries the holds; default
    /// the record's `capture` when it holds one.
    #[arg(long)]
    pub capture: Option<PathBuf>,
    /// Times in this offset from UTC (minutes) instead of this machine's.
    #[arg(long, allow_hyphen_values = true)]
    pub utc_offset_minutes: Option<i32>,
    /// Write the JSON here.
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
}

pub fn run_trace(args: &TraceArgs) -> Result<Trace> {
    let text = std::fs::read_to_string(&args.record)
        .with_context(|| format!("read {}", args.record.display()))?;
    let record: serde_json::Value =
        serde_json::from_str(&text).with_context(|| format!("parse {}", args.record.display()))?;
    let capture = args.capture.clone().or_else(|| {
        record
            .get("capture")
            .and_then(|v| v.as_str())
            .map(PathBuf::from)
    });
    let journal = match &capture {
        Some(dir) => {
            let p = dir.join("events.jsonl");
            match std::fs::read_to_string(&p) {
                Ok(t) => Some(t),
                // Given by hand it must be there; the record's own may be gone.
                Err(e) if args.capture.is_some() => {
                    return Err(e).with_context(|| format!("read {}", p.display()));
                }
                Err(_) => None,
            }
        }
        None => None,
    };
    match args.utc_offset_minutes {
        Some(o) => trace_at_offset(&record, journal.as_deref(), o),
        None => trace(&record, journal.as_deref()),
    }
}

#[cfg(test)]
#[path = "stillness-trace-tests.rs"]
mod tests;

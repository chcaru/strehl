//! The capture's events, kept with the stack (X8 of survey 2, section 11.2).
//!
//! A capture's journal (`events.jsonl` in its folder, written by the camera
//! host) said what happened while it ran: retakes and why, a check that
//! never came, a stop, the camera's power age. The Capture station showed
//! those as they happened and the Stack station never did. This reads the
//! journal once per stack, on a worker, into one list weighed by
//! importance:
//!
//! - **Look**: something the stack may carry (a plane whose retakes ran out,
//!   error correction switched off mid-capture, retakes dropped, a capture
//!   that did not finish, a focus move that did not read back).
//! - **Note**: worth knowing (each retake and its reason, a pause, the
//!   camera's power age, error correction's setting).
//! - Routine events (focus moves, exposures, groups) are counted, not
//!   listed.
//!
//! The groups themselves are joined by `strehl run-report`'s reader
//! (`strehl_cli::run_report_cmd::read`, survey C16), so "kept" and
//! "superseded" mean what they mean there: the last complete group of a
//! plane and tier is the one the render folds. Nothing is written.
use anyhow::{Context, Result};
use serde_json::Value;
use std::collections::BTreeMap;
use std::path::Path;

/// The journal's file name in a capture folder.
pub(crate) const FILE_NAME: &str = "events.jsonl";
/// A journal larger than this is not read (a 1,444-plane capture's is about
/// 15 MB).
const MAX_BYTES: u64 = 256 << 20;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) enum Weight {
    Look,
    Note,
}

/// One event as the Stack station lists it.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct CaptureEvent {
    /// Seconds from the journal's first event.
    pub at_s: f64,
    /// The plane it concerns, numbered from 1 as the rail numbers them.
    pub plane: Option<usize>,
    pub weight: Weight,
    pub text: String,
}

/// A tier's groups: base or highlight, with its shutter.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Tier {
    pub name: String,
    pub shutter: Option<String>,
    pub groups: usize,
    pub kept: usize,
    pub median_group_s: Option<f64>,
}

/// A capture's journal, read.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct CaptureRecord {
    /// Unix milliseconds of the first event.
    pub started_ms: Option<u64>,
    pub duration_s: f64,
    /// `finished`'s outcome and message.
    pub outcome: Option<String>,
    pub message: Option<String>,
    /// Planes the host completed (`finished.completed`), else the base
    /// planes kept.
    pub planes: usize,
    pub tiers: Vec<Tier>,
    pub retakes: usize,
    /// Retakes by kind (the reason's words before its first number).
    pub retake_kinds: Vec<(String, usize)>,
    pub error_correction: Option<bool>,
    /// The camera's time on at the capture's start, when known (B1).
    pub camera_on_s: Option<f64>,
    /// Base planes per minute over the capture.
    pub planes_per_minute: Option<f64>,
    /// Retakes per plane, by plane (from 1).
    pub retaken: BTreeMap<usize, Vec<String>>,
    /// Look and Note events in journal order.
    pub events: Vec<CaptureEvent>,
    /// Routine events, not listed.
    pub routine: usize,
    /// Lines that were not JSON (a journal still being written).
    pub unreadable: usize,
    /// The camera's model, lens and aperture (f-number) as its first
    /// capture's status reported them, and the shots a plane takes (4 for
    /// pixel shift). For the rig log's setups (X17).
    pub camera: Option<String>,
    pub lens: Option<String>,
    pub aperture: Option<f32>,
    pub shots: usize,
    /// C8, lane c8b: the line in the stack's report for its holds (which
    /// were applied, the settle, the releases, the marks), one per run of
    /// holds (the capture, then retakes or a pass after it). Empty with no
    /// hold (step 10).
    pub holds: Vec<String>,
    /// Whether every shot was held by every hold, when holds were applied:
    /// `Some(false)` when any run of holds says it was not.
    pub shot_held: Option<bool>,
}

impl CaptureRecord {
    pub(crate) fn looks(&self) -> usize {
        self.events
            .iter()
            .filter(|e| e.weight == Weight::Look)
            .count()
    }

    /// The events of one plane (from 1), for the held plane's note.
    pub(crate) fn of_plane(&self, plane: usize) -> impl Iterator<Item = &CaptureEvent> {
        self.events.iter().filter(move |e| e.plane == Some(plane))
    }

    /// One line: "135 planes in 16 min 34 s · 0 retakes · error correction on".
    pub(crate) fn headline(&self) -> String {
        let mut parts = vec![format!(
            "{} in {}",
            plural(self.planes, "plane", "planes"),
            clock(self.duration_s)
        )];
        parts.push(plural(self.retakes, "retake", "retakes"));
        match self.error_correction {
            Some(true) => parts.push("error correction on".into()),
            Some(false) => parts.push("error correction off".into()),
            None => {}
        }
        if let Some(outcome) = self.outcome.as_deref().filter(|o| *o != "complete") {
            parts.push(format!("ended {outcome}"));
        }
        parts.join(" \u{b7} ")
    }
}

pub(crate) fn plural(n: usize, one: &str, many: &str) -> String {
    format!("{n} {}", if n == 1 { one } else { many })
}

/// "16 min 34 s", "42 s", "1 h 05 min".
pub(crate) fn clock(seconds: f64) -> String {
    let s = seconds.max(0.0).round() as u64;
    if s < 60 {
        format!("{s} s")
    } else if s < 3600 {
        format!("{} min {:02} s", s / 60, s % 60)
    } else {
        format!("{} h {:02} min", s / 3600, (s % 3600) / 60)
    }
}

/// A Sony shutter code (numerator in the high 16 bits, denominator in the
/// low) as photographers write it: "0.4 s", "1/125 s".
pub(crate) fn shutter_text(code: u64) -> String {
    let (n, d) = ((code >> 16) as f64, (code & 0xffff) as f64);
    if n <= 0.0 || d <= 0.0 {
        return format!("code {code}");
    }
    if n < d && (d / n).fract() == 0.0 {
        format!("1/{} s", (d / n) as u64)
    } else {
        let v = n / d;
        if v.fract() == 0.0 {
            format!("{v:.0} s")
        } else {
            format!("{v} s")
        }
    }
}

/// The reason's words before its first number or bracket, as `strehl
/// run-report` groups them.
fn kind_of(reason: &str) -> String {
    let cut = reason
        .find(|c: char| c.is_ascii_digit() || c == '(')
        .unwrap_or(reason.len());
    reason[..cut]
        .trim()
        .trim_end_matches([':', ','])
        .trim()
        .to_owned()
}

fn median(values: &mut [f64]) -> Option<f64> {
    if values.is_empty() {
        return None;
    }
    values.sort_by(f64::total_cmp);
    Some(values[values.len() / 2])
}

/// C8, lane c8b: one run of holds as its journal events tell it (the
/// capture's, or retakes' after it), for the report's line.
#[derive(Default)]
struct HoldsRun {
    /// Names in the order applied, with their route word.
    applied: Vec<(String, String)>,
    held_at: Option<u64>,
    settled_at: Option<u64>,
    /// (name, plane or none, reason).
    marks: Vec<(String, Option<u64>, String)>,
    /// Lane session-hold: the settle left of holds kept from the stack
    /// before (their hold-on time is that stack's, not this run's).
    kept_left_s: Option<u64>,
}

/// Words for a hold's route.
fn route_word(route: &str) -> &'static str {
    match route {
        "command" => "command",
        "outlet" => "outlet",
        "ask" => "by hand",
        _ => "hold",
    }
}
/// Words for why a stack was marked from a plane (`hold_marked`'s reason).
fn mark_why(reason: &str) -> &'static str {
    match reason {
        "cap" => "released at its time limit",
        "by_hand" => "released by hand",
        "failed" => "not applied",
        "desktop_lost" => "its desktop was lost",
        // Hold state (rig night 3): put on over an earlier hold whose desktop
        // was lost; that desktop's helper could put the appliance back under
        // it.
        "over_unsettled" => "put on over an earlier hold not confirmed put back",
        _ => "released",
    }
}
/// The report line's part for a mark. Lane cap-words (`plain`): a cap's
/// mark gives its reason in the same words as the event's line ("released
/// at its time limit"); off, the reason's own word, as before.
fn mark_part(name: &str, plane: Option<u64>, reason: &str, plain: bool) -> String {
    match plane {
        Some(p) if plain && reason == "cap" => {
            format!("{name} marked from plane {p} ({})", mark_why(reason))
        }
        Some(p) => format!(
            "{name} marked from plane {p} ({})",
            reason.replace('_', " ")
        ),
        None => format!("{name} marked after the last shot"),
    }
}
/// Words for how a hold ended.
fn ended_words(ended: &str) -> &'static str {
    match ended {
        "capture_end" => "at the capture's end",
        "cap" => "at its time limit",
        "watchdog" => "by the watchdog",
        "by_hand" => "by hand",
        _ => "",
    }
}

impl HoldsRun {
    /// Takes a hold event: what it adds to the listed events, if anything
    /// (`None` also for events that are not the holds').
    fn read(&mut self, event: &str, d: &Value) -> Option<(Weight, Option<usize>, String)> {
        let name = d["name"].as_str().unwrap_or("A hold").to_owned();
        match event {
            "hold_applied" => {
                let route = d["route"].as_str().unwrap_or_default();
                self.applied
                    .push((name.clone(), route_word(route).to_owned()));
                let kept = d["kept_from_stack"] == true;
                if kept {
                    let left = d["settle_left_s"].as_u64().unwrap_or(0);
                    self.kept_left_s = Some(self.kept_left_s.map_or(left, |k| k.max(left)));
                } else if let Some(t) = d["held_at_unix_ms"].as_u64() {
                    self.held_at = Some(self.held_at.map_or(t, |h| h.max(t)));
                }
                match d["outcome"].as_str() {
                    Some("failed") => Some((
                        Weight::Look,
                        None,
                        format!(
                            "{name} could not be applied: {}",
                            d["failure"].as_str().unwrap_or("no reason given")
                        ),
                    )),
                    // Sixteenth reading: to look at, not a note.
                    Some("unknown") => Some((
                        Weight::Look,
                        None,
                        format!("{name}: its check could not say whether it held"),
                    )),
                    Some("reminder") => Some((
                        Weight::Note,
                        None,
                        format!("{name} is by hand: the scheduled stack listed the reminder"),
                    )),
                    _ => Some((
                        Weight::Note,
                        None,
                        format!(
                            "{name} held ({}){}",
                            route_word(route),
                            if kept {
                                ", kept from the stack before"
                            } else if d["adopted"] == true {
                                ", kept from the calibration"
                            } else {
                                ""
                            }
                        ),
                    )),
                }
            }
            "holds_settled" => {
                self.settled_at = d["settled_at_unix_ms"].as_u64();
                Some((
                    Weight::Note,
                    None,
                    match self.settle_s() {
                        Some(s) if s > 0 => format!("First exposure {s} s after the holds"),
                        _ => "First exposure straight after the holds".to_owned(),
                    },
                ))
            }
            "hold_marked" => {
                let plane = d["from_plane"].as_u64();
                let reason = d["reason"].as_str().unwrap_or_default().to_owned();
                let why = mark_why(&reason);
                self.marks.push((name.clone(), plane, reason));
                Some((
                    Weight::Look,
                    plane.map(|p| p as usize),
                    match plane {
                        Some(p) => format!("{name} {why}: the stack is not held from plane {p}"),
                        None => format!("{name} {why} after the last shot"),
                    },
                ))
            }
            "hold_released" => match d["ended"].as_str() {
                Some("watchdog") => Some((
                    Weight::Look,
                    None,
                    format!(
                        "{name} was released by the watchdog, at a time the capture does not know"
                    ),
                )),
                Some(e) => Some((
                    Weight::Note,
                    None,
                    format!("{name} released {}", ended_words(e)),
                )),
                None => Some((Weight::Note, None, format!("{name} released"))),
            },
            // Lane session-hold: not released at the end; kept for the next
            // Start, and released by the host at its time if none comes.
            "hold_kept" => Some((
                Weight::Note,
                None,
                format!("{name} kept for the next stack, not released at the capture's end"),
            )),
            "hold_release_failed" => Some((
                Weight::Look,
                None,
                format!(
                    "{name} could not be released: {}",
                    d["release_failure"].as_str().unwrap_or("no reason given")
                ),
            )),
            "holds_unreadable" => Some((
                Weight::Look,
                None,
                format!(
                    "The holds settings could not be read: {}",
                    d["error"].as_str().unwrap_or("no reason given")
                ),
            )),
            _ => None,
        }
    }
    fn settle_s(&self) -> Option<u64> {
        let settled = self.settled_at?;
        let waited = self
            .held_at
            .map(|h| settled.saturating_sub(h).div_ceil(1000));
        match (waited, self.kept_left_s) {
            (Some(w), Some(k)) => Some(w.max(k)),
            (w, k) => w.or(k),
        }
    }
    /// The run's line and whether it was shot held (its `holds` event).
    fn summary(&self, d: &Value) -> (String, bool) {
        let held = d["held"].as_bool().unwrap_or(false);
        let list = d["holds"].as_array().cloned().unwrap_or_default();
        let names: Vec<String> = if self.applied.is_empty() {
            list.iter()
                .filter_map(|h| {
                    Some(format!(
                        "{} ({})",
                        h["name"].as_str()?,
                        route_word(h["route"].as_str().unwrap_or_default())
                    ))
                })
                .collect()
        } else {
            self.applied
                .iter()
                .map(|(n, r)| format!("{n} ({r})"))
                .collect()
        };
        let mut parts = vec![format!(
            "{}{}",
            if d["followup"] == true {
                "Retakes after the capture: "
            } else {
                ""
            },
            names.join(", ")
        )];
        if let Some(s) = self.settle_s().filter(|s| *s > 0) {
            parts.push(format!("settle {s} s"));
        }
        let mut ended: Vec<String> = list
            .iter()
            .filter_map(|h| {
                let name = h["name"].as_str()?;
                if h.get("release_failure").is_some_and(|f| !f.is_null()) {
                    return Some(format!("{name} not released"));
                }
                if h["kept"] == true {
                    return Some(format!("{name} kept for the next stack"));
                }
                let e = h["ended"].as_str()?;
                Some(format!("{name} released {}", ended_words(e)))
            })
            .collect();
        ended.dedup();
        parts.extend(ended);
        let plain = crate::capture_workspace::holds::cap::cap_words_on();
        for (name, plane, reason) in &self.marks {
            parts.push(mark_part(name, *plane, reason, plain));
        }
        parts.push(if held {
            "shot held".to_owned()
        } else {
            "not shot held".to_owned()
        });
        (parts.join(" \u{b7} "), held)
    }
}

/// Read a capture folder's journal. `Ok(None)` when it has none.
pub(crate) fn read_folder(folder: &Path) -> Result<Option<CaptureRecord>> {
    let path = folder.join(FILE_NAME);
    if !path.is_file() {
        return Ok(None);
    }
    let bytes = std::fs::metadata(&path)?.len();
    anyhow::ensure!(
        bytes <= MAX_BYTES,
        "the capture's journal is {bytes} bytes, above the {MAX_BYTES}-byte limit"
    );
    let text = std::fs::read_to_string(&path).context("reading the capture's journal")?;
    Ok(Some(read(&text)))
}

/// Read a journal's text.
pub(crate) fn read(text: &str) -> CaptureRecord {
    let mut record = CaptureRecord::default();
    let mut valid = String::with_capacity(text.len());
    let mut t0: Option<u64> = None;
    let mut parsed: Vec<(f64, Value)> = Vec::new();
    for line in text.lines() {
        if line.trim().is_empty() {
            continue;
        }
        match serde_json::from_str::<Value>(line) {
            Ok(e) => {
                let unix = e["unix_ms"].as_u64();
                if let Some(u) = unix {
                    t0.get_or_insert(u);
                }
                let at = unix
                    .zip(t0)
                    .map_or(0.0, |(u, t)| u.saturating_sub(t) as f64 / 1000.0);
                valid.push_str(line);
                valid.push('\n');
                parsed.push((at, e));
            }
            Err(_) => record.unreadable += 1,
        }
    }
    record.started_ms = t0;
    // The groups, joined as `strehl run-report` joins them.
    let run = strehl_cli::run_report_cmd::read(&valid).unwrap_or_default();
    record.duration_s = run.duration_s;
    let mut tiers: BTreeMap<String, (Tier, Vec<f64>)> = BTreeMap::new();
    for row in &run.rows {
        let (tier, times) = tiers.entry(row.tier.clone()).or_insert_with(|| {
            (
                Tier {
                    name: row.tier.clone(),
                    ..Tier::default()
                },
                Vec::new(),
            )
        });
        tier.groups += 1;
        tier.kept += usize::from(row.kept);
        if tier.shutter.is_none() {
            tier.shutter = row.shutter.map(shutter_text);
        }
        if let Some(s) = row.group_s {
            times.push(s);
        }
    }
    record.tiers = tiers
        .into_values()
        .map(|(mut tier, mut times)| {
            tier.median_group_s = median(&mut times);
            tier
        })
        .collect();
    // Base first.
    record
        .tiers
        .sort_by_key(|t| (t.name != "base", t.name.clone()));
    let base_kept = record
        .tiers
        .iter()
        .find(|t| t.name == "base")
        .map_or(0, |t| t.kept);
    record.planes = run
        .finished
        .as_ref()
        .and_then(|f| f["completed"].as_u64())
        .map_or(base_kept, |n| n as usize);
    if let Some(f) = &run.finished {
        record.outcome = f["outcome"].as_str().map(String::from);
        record.message = f["message"].as_str().map(String::from);
    }
    if record.duration_s > 0.0 && record.planes > 0 {
        record.planes_per_minute = Some(record.planes as f64 * 60.0 / record.duration_s);
    }
    record.camera_on_s = run
        .camera_power
        .as_ref()
        .filter(|p| p["known"].as_bool() != Some(false) || p["on_for_s"].is_number())
        .and_then(|p| p["on_for_s"].as_f64());

    // Ordinal -> plane, from the groups (a retake names its ordinal).
    let mut plane_of: BTreeMap<u64, usize> = BTreeMap::new();
    for row in &run.rows {
        if let (Some(o), Some(p)) = (row.ordinal, row.plane) {
            plane_of.entry(o).or_insert(p as usize);
        }
    }
    let plane_by = |d: &Value| {
        d["ordinal"]
            .as_u64()
            .and_then(|o| plane_of.get(&o).copied().or(Some(o as usize + 1)))
    };
    let mut kinds: BTreeMap<String, usize> = BTreeMap::new();
    let mut base_times: Vec<(f64, Option<usize>)> = Vec::new();
    let mut events: Vec<CaptureEvent> = Vec::new();
    let mut holds = HoldsRun::default();
    for (at, e) in &parsed {
        let d = &e["data"];
        let event = e["event"].as_str().unwrap_or_default();
        // C8, lane c8b: the holds' events make the report's line.
        if let Some((weight, plane, text)) = holds.read(event, d) {
            events.push(CaptureEvent {
                at_s: *at,
                plane,
                weight,
                text,
            });
            continue;
        }
        if event == "holds" {
            let (line, held) = holds.summary(d);
            record.holds.push(line);
            record.shot_held = Some(record.shot_held.unwrap_or(true) && held);
            holds = HoldsRun::default();
            continue;
        }
        let mut push = |weight: Weight, plane: Option<usize>, text: String| {
            events.push(CaptureEvent {
                at_s: *at,
                plane,
                weight,
                text,
            });
        };
        match event {
            "capture_intent" if record.camera.is_none() => {
                record.routine += 1;
                let status = &d["camera_status"];
                let properties = &status["properties"];
                record.camera = status["model"].as_str().map(String::from);
                record.lens = properties["LensName"]["value"].as_str().map(String::from);
                // Sony's FNumber is the f-number times 100.
                record.aperture = properties["FNumber"]["value"]
                    .as_u64()
                    .filter(|&v| v > 0)
                    .map(|v| v as f32 / 100.0);
                if let Some(shots) = status["pixel_shift_shots"].as_u64() {
                    record.shots = shots as usize;
                }
            }
            "retake_intent" => {
                let plane = plane_by(d);
                let reason = d["reason"].as_str().unwrap_or("no reason given").to_owned();
                let n = d["retake"].as_u64().unwrap_or(1);
                record.retakes += 1;
                *kinds.entry(kind_of(&reason)).or_default() += 1;
                if let Some(p) = plane {
                    record.retaken.entry(p).or_default().push(reason.clone());
                }
                push(Weight::Note, plane, format!("Retake {n}: {reason}"));
            }
            "retake_exhausted" => {
                let plane = plane_by(d);
                let reason = d["reason"].as_str().unwrap_or("no reason given");
                let n = d["retakes"].as_u64().unwrap_or(0);
                push(
                    Weight::Look,
                    plane,
                    format!(
                        "Still failing after {}: {reason}; the stack keeps the last group",
                        plural(n as usize, "retake", "retakes")
                    ),
                );
            }
            "error_correction" => {
                let on = d["enabled"].as_bool();
                record.error_correction = on;
                if on == Some(true) {
                    push(
                        Weight::Note,
                        None,
                        format!(
                            "Error correction on, up to {} a plane",
                            plural(
                                d["max_retakes"].as_u64().unwrap_or(0) as usize,
                                "retake",
                                "retakes"
                            )
                        ),
                    );
                }
            }
            "error_correction_off" => {
                record.error_correction = Some(false);
                push(
                    Weight::Look,
                    plane_by(d),
                    format!(
                        "Error correction switched off for the rest of the capture: {}",
                        d["reason"].as_str().unwrap_or("no reason given")
                    ),
                );
            }
            // Lane capture-fixes: a plane whose check did not come in time
            // at the end of the capture keeps its group, unchecked then.
            "check_unanswered" => {
                push(
                    Weight::Look,
                    plane_by(d),
                    format!(
                        "Not checked in time: {}",
                        d["reason"].as_str().unwrap_or("no reason given")
                    ),
                );
            }
            // Fix round 2 of 2026-12-09: the host leaves out a subject
            // outline drawn for another framing (it stays on the host until
            // a new plan); the render finds the subject itself instead.
            "subject_left_out" => {
                let at = d["reference_focus"]
                    .as_u64()
                    .map_or_else(String::new, |f| format!(" (drawn at focus {f})"));
                push(
                    Weight::Note,
                    None,
                    format!(
                        "The subject outline{at} belongs to another framing and was left out; the stack finds the subject itself"
                    ),
                );
            }
            "manual_retakes_dropped" => {
                let planes: Vec<String> = d["planes"]
                    .as_array()
                    .map(|a| {
                        a.iter()
                            .filter_map(Value::as_u64)
                            .map(|p| p.to_string())
                            .collect()
                    })
                    .unwrap_or_default();
                push(
                    Weight::Look,
                    None,
                    format!(
                        "Retakes asked for planes {} were not taken: {}",
                        planes.join(", "),
                        d["reason"].as_str().unwrap_or("no reason given")
                    ),
                );
            }
            "camera_power" => {
                let text = match d["on_for_s"].as_f64() {
                    Some(s) if d["known"].as_bool() != Some(false) => {
                        format!("The camera had been on for {} at the start", clock(s))
                    }
                    Some(s) => format!(
                        "The camera's power age is not known (the host has seen it for {})",
                        clock(s)
                    ),
                    None => "The camera's power age is not known".into(),
                };
                push(Weight::Note, None, text);
            }
            "finished" => {
                let outcome = d["outcome"].as_str().unwrap_or("unknown");
                let message = d["message"].as_str().unwrap_or("");
                let weight = if outcome == "complete" {
                    Weight::Note
                } else {
                    Weight::Look
                };
                push(
                    weight,
                    None,
                    format!("Finished: {outcome}. {message}").trim().to_owned(),
                );
            }
            "focus_complete" | "approach_complete" | "retake_focus" => {
                let response = if event == "approach_complete" {
                    d
                } else {
                    &d["response"]
                };
                if response["ok"].as_bool() == Some(false) {
                    push(
                        Weight::Look,
                        plane_by(d),
                        format!(
                            "The focus move did not complete (asked {}, read {})",
                            response["requested"]
                                .as_u64()
                                .map_or("-".into(), |v| v.to_string()),
                            response["readback"]
                                .as_u64()
                                .map_or("-".into(), |v| v.to_string()),
                        ),
                    );
                } else {
                    record.routine += 1;
                }
            }
            "capture_buffered" => {
                record.routine += 1;
                let files = d["response"]["files"].as_array();
                let first = files.and_then(|f| f.first());
                let tier = d["tier"]
                    .as_str()
                    .or_else(|| first.and_then(|f| f["tier"].as_str()))
                    .unwrap_or("base");
                if record.shots == 0
                    && let Some(m) = first.and_then(|f| f["members"].as_u64())
                {
                    record.shots = m as usize;
                }
                if tier == "base" {
                    base_times.push((
                        *at,
                        first.and_then(|f| f["plane"].as_u64()).map(|p| p as usize),
                    ));
                }
            }
            _ => record.routine += 1,
        }
    }
    // Pauses: a gap between base groups far above the capture's usual one.
    let mut gaps: Vec<f64> = base_times.windows(2).map(|w| w[1].0 - w[0].0).collect();
    if let Some(usual) = median(&mut gaps) {
        let limit = (usual * 3.0).max(usual + 30.0);
        for w in base_times.windows(2) {
            let gap = w[1].0 - w[0].0;
            if gap > limit {
                events.push(CaptureEvent {
                    at_s: w[1].0,
                    plane: w[1].1,
                    weight: Weight::Note,
                    text: format!(
                        "A pause of {} before this plane (the usual step took {})",
                        clock(gap),
                        clock(usual)
                    ),
                });
            }
        }
    }
    events.sort_by(|a, b| a.at_s.total_cmp(&b.at_s));
    record.events = events;
    let mut kinds: Vec<(String, usize)> = kinds.into_iter().collect();
    kinds.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    record.retake_kinds = kinds;
    record
}

#[cfg(test)]
#[path = "run-events-tests.rs"]
mod tests;

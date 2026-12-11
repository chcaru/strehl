//! A run this desktop starts for its own use (the proof picture, guide
//! frames, the lamp check, a calibration's survey or aperture arm, the
//! proof plane, a test shot) is read, marked or removed only when it is the
//! run that was asked for (lane g1, 2026-12-10).
//!
//! The callers used to predict their run's sequence (`sequence_id + 1`) and
//! take whatever folder the host showed at that number. A capture that fails
//! on the host before the host counts it leaves the number free; the next
//! run anyone starts (the owner's stack, another desktop's) takes it, and
//! the caller then read, hid and deleted that run (review of lane c5,
//! follow-up 1). Here a run is the caller's only when its manifest matches
//! what was asked: a kind the caller asked for (never a stack), the same
//! focus positions and RAWs a plane, written after the request.
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant, SystemTime};

use serde_json::Value;

use crate::capture_client::{Snapshot, host::HostPhase};

/// A test shot or a proof (`capture_kind` "test").
pub(crate) const TEST: &[&str] = &["test"];
/// A survey (`capture_kind` "survey").
pub(crate) const SURVEY: &[&str] = &["survey"];
/// A positions run (a host without the test or survey kind).
pub(crate) const POSITIONS: &[&str] = &["positions"];
/// A stack (`capture_kind` "plan"): adopted (guide frames go into it),
/// never removed.
pub(crate) const STACK: &[&str] = &["plan"];

/// The receiver writes a run's manifest on this PC after the request was
/// sent from it; this much earlier still counts (file-time granularity).
const STARTED_SLACK: Duration = Duration::from_secs(2);

/// What a caller asked the host for.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Asked {
    /// The manifest `capture_kind`s the run may have.
    pub kinds: &'static [&'static str],
    /// The focus positions asked for (the manifest's `focus_positions`);
    /// `None` for a stack, whose positions the host plans.
    pub positions: Option<Vec<u16>>,
    /// RAWs a plane (the manifest's `pixel_shift_shots`), when the caller
    /// set or knows it.
    pub shots: Option<u64>,
    /// When the capture was sent, by this PC's clock.
    pub sent: SystemTime,
}

/// Whether a folder is the run a caller asked for.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Judgement {
    Mine,
    /// Another run; why, in words.
    NotMine(String),
    /// Its manifest or journal is not on this PC yet.
    Unknown,
}

fn manifest(run: &Path) -> Option<Value> {
    let bytes = std::fs::read(run.join("manifest.json")).ok()?;
    serde_json::from_slice(&bytes).ok()
}

impl Asked {
    /// Asked now.
    pub fn new(
        kinds: &'static [&'static str],
        positions: Option<Vec<u16>>,
        shots: Option<u64>,
    ) -> Self {
        Self {
            kinds,
            positions,
            shots,
            sent: SystemTime::now(),
        }
    }

    /// Whether `run` is this request's run, by its manifest.
    pub fn judge(&self, run: &Path) -> Judgement {
        let Some(m) = manifest(run) else {
            return Judgement::Unknown;
        };
        if !run.join("events.jsonl").is_file() {
            return Judgement::Unknown;
        }
        let kind = m["capture_kind"].as_str().unwrap_or("");
        if !self.kinds.contains(&kind) {
            return Judgement::NotMine(match kind {
                "plan" => "it is a stack".into(),
                "" => "its manifest names no kind".into(),
                k => format!("it is a {k} run"),
            });
        }
        if let Some(positions) = &self.positions {
            let theirs: Option<Vec<u64>> = m["focus_positions"]
                .as_array()
                .map(|a| a.iter().filter_map(Value::as_u64).collect());
            let ours: Vec<u64> = positions.iter().map(|&p| u64::from(p)).collect();
            if theirs.as_ref() != Some(&ours) {
                return Judgement::NotMine("its focus positions are not those asked for".into());
            }
        }
        if let Some(shots) = self.shots
            && m["pixel_shift_shots"].as_u64().unwrap_or(1) != shots
        {
            return Judgement::NotMine(format!("it is not {shots} RAW(s) a plane"));
        }
        let written = std::fs::metadata(run.join("manifest.json"))
            .and_then(|m| m.modified())
            .ok();
        let earliest = self.sent.checked_sub(STARTED_SLACK).unwrap_or(self.sent);
        if !written.is_some_and(|t| t >= earliest) {
            return Judgement::NotMine("it started before this desktop asked".into());
        }
        Judgement::Mine
    }
}

/// The folder's manifest names it a stack (`capture_kind` "plan").
pub(crate) fn is_stack(run: &Path) -> bool {
    manifest(run).is_some_and(|m| m["capture_kind"] == "plan")
}

/// Removes `run` only when it is a capture's folder (manifest and journal)
/// that is not a stack and, given `asked`, the run asked for. Returns
/// whether it was removed. Every removal of a caller's own run goes here.
pub(crate) fn remove(run: &Path, asked: Option<&Asked>) -> bool {
    let Some(m) = manifest(run) else {
        return false;
    };
    let kind = m["capture_kind"].as_str().unwrap_or("");
    let ok = run.join("events.jsonl").is_file()
        && !kind.is_empty()
        && kind != "plan"
        && asked.is_none_or(|a| a.judge(run) == Judgement::Mine);
    ok && std::fs::remove_dir_all(run).is_ok()
}

/// Where a caller's run stands.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Sight {
    /// Not started yet, or not known to have.
    Waiting,
    /// Being taken.
    Running,
    /// Ended complete.
    Complete,
    /// Ended without completing (stopped, a fault, the camera gone).
    Ended(String),
    /// The host took another run at its place, or started none: nothing of
    /// it will arrive, and nothing found there is read or removed.
    Lost(String),
}

/// A run a caller started: what it asked and how it finds the run.
#[derive(Clone, Debug)]
pub(crate) struct OwnRun {
    pub asked: Asked,
    /// The host's sequence when it was sent, plus one: a guess, used only
    /// together with the manifest check.
    predicted: u64,
    /// The run's folder on this PC, once seen and judged the caller's.
    folder: Option<PathBuf>,
}

impl OwnRun {
    /// A capture just sent from state `s`.
    pub fn sent(s: &Snapshot, asked: Asked, _now: Instant) -> Self {
        Self {
            asked,
            predicted: s.host.sequence_id.unwrap_or(0) + 1,
            folder: None,
        }
    }

    /// A run sent now and taken as `sequence` (for tests).
    #[cfg(test)]
    pub fn at(sequence: u64, asked: Asked) -> Self {
        Self {
            asked,
            predicted: sequence,
            folder: None,
        }
    }

    /// The run's folder on this PC, once known to be the caller's.
    pub fn folder(&self) -> Option<&Path> {
        self.folder.as_deref()
    }

    /// The sequence the host is taking (or took) it as, when that is known.
    pub fn sequence(&self) -> Option<u64> {
        Some(self.predicted)
    }

    /// Reads the host's state; a folder found and judged the caller's is
    /// kept ([`Self::folder`]).
    pub fn observe(&mut self, s: &Snapshot) -> Sight {
        let host = &s.host;
        let q = self.predicted;
        match host.sequence_id {
            Some(id) if id == q => {}
            Some(id) if id > q => {
                return match self.folder {
                    Some(_) => Sight::Ended("a later run started".into()),
                    None => Sight::Lost("the camera host started another run".into()),
                };
            }
            _ => return Sight::Waiting,
        }
        if self.folder.is_none() {
            let candidate = if host.phase.active() {
                s.in_progress.as_ref().map(|r| r.folder.clone())
            } else {
                host.last_receipt_run()
                    .or_else(|| s.in_progress.as_ref().map(|r| r.folder.clone()))
            };
            if let Some(run) = candidate {
                match self.asked.judge(&run) {
                    Judgement::Mine => self.folder = Some(run),
                    Judgement::NotMine(why) => {
                        return Sight::Lost(format!(
                            "the run the camera host took in its place is not the one asked for ({why}); it was left alone"
                        ));
                    }
                    Judgement::Unknown => {}
                }
            }
        }
        if host.busy || s.pending {
            return Sight::Running;
        }
        match host.phase {
            HostPhase::Complete => Sight::Complete,
            HostPhase::Stopped => Sight::Ended("it was stopped".into()),
            HostPhase::Fault => Sight::Ended("the camera host faulted".into()),
            HostPhase::Disconnected => Sight::Ended("the camera went away".into()),
            _ => Sight::Running,
        }
    }
}

#[cfg(test)]
#[path = "capture-own-run-tests.rs"]
pub(crate) mod tests;

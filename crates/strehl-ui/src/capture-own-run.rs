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
///
/// With a host that names its runs (`capabilities.run_request`, lane g1)
/// the run is the one the state's `capture_requests` lists under the
/// request's id: its sequence and folder name, or why none was started.
/// With an older host, the guessed sequence is believed only together with
/// a manifest that matches what was asked ([`Asked::judge`]); nothing is
/// read or removed on the guess alone.
#[derive(Clone, Debug)]
pub(crate) struct OwnRun {
    pub asked: Asked,
    /// The request's id, by which a host that names its runs lists it.
    request: String,
    /// When it was sent (to tell a request the host refused from one not
    /// yet answered).
    sent_at: Instant,
    /// The host's sequence when it was sent, plus one: a guess, used only
    /// with an older host and only together with the manifest check.
    predicted: u64,
    /// The sequence the host named for it.
    named: Option<u64>,
    /// The run's folder on this PC, once seen and judged the caller's.
    folder: Option<PathBuf>,
}

impl OwnRun {
    /// A capture just sent from state `s` as request `request`.
    pub fn sent(s: &Snapshot, asked: Asked, request: String, now: Instant) -> Self {
        Self {
            asked,
            request,
            sent_at: now,
            predicted: s.host.sequence_id.unwrap_or(0) + 1,
            named: None,
            folder: None,
        }
    }

    /// A run sent now and taken as `sequence` by an older host (for tests).
    #[cfg(test)]
    pub fn at(sequence: u64, asked: Asked) -> Self {
        Self {
            asked,
            request: String::new(),
            sent_at: Instant::now(),
            predicted: sequence,
            named: None,
            folder: None,
        }
    }

    /// The run's folder on this PC, once known to be the caller's.
    pub fn folder(&self) -> Option<&Path> {
        self.folder.as_deref()
    }

    /// The sequence the host took it as: as the host named it, else the
    /// guess (which the callers check against the manifest before use).
    pub fn sequence(&self) -> Option<u64> {
        Some(self.named.unwrap_or(self.predicted))
    }

    /// The sequence the host named for it, if it has (a host that names its
    /// runs); `None` before that, and always with an older host.
    pub fn named(&self) -> Option<u64> {
        self.named
    }

    /// Whether the host is asked by request id (a host that names its runs
    /// can still name this one later).
    pub fn by_request(&self) -> bool {
        !self.request.is_empty()
    }

    /// Reads the host's state; a folder found and judged the caller's is
    /// kept ([`Self::folder`]).
    pub fn observe(&mut self, s: &Snapshot) -> Sight {
        if s.host.capabilities.run_request && !self.request.is_empty() {
            self.observe_named(s)
        } else {
            self.observe_guessed(s)
        }
    }

    /// A host that lists capture requests: the run named for this one.
    fn observe_named(&mut self, s: &Snapshot) -> Sight {
        let host = &s.host;
        let Some(r) = host
            .capture_requests
            .iter()
            .rev()
            .find(|r| r.id == self.request)
        else {
            // Answered (no request in flight, a state read since the send)
            // and not listed: the host refused it.
            let answered = !s.pending && s.observed.is_some_and(|t| t > self.sent_at);
            return if answered {
                Sight::Lost(match &s.command_error {
                    Some(e) => format!("the camera host did not take the capture ({e})"),
                    None => "the camera host did not take the capture".into(),
                })
            } else {
                Sight::Waiting
            };
        };
        if let Some(e) = &r.error {
            return Sight::Lost(format!("the camera host started no run ({e})"));
        }
        let Some(q) = r.sequence_id else {
            return Sight::Waiting;
        };
        self.named = Some(q);
        if self.folder.is_none()
            && let Some(name) = r.run.as_deref()
        {
            let candidates = [
                s.in_progress.as_ref().map(|r| r.folder.clone()),
                host.last_receipt_run(),
            ];
            for run in candidates.into_iter().flatten() {
                if run.file_name().and_then(|n| n.to_str()) != Some(name) {
                    continue;
                }
                match self.asked.judge(&run) {
                    Judgement::Mine => {
                        self.folder = Some(run);
                        break;
                    }
                    Judgement::NotMine(why) => {
                        return Sight::Lost(format!(
                            "its run does not match what was asked ({why}); it was left alone"
                        ));
                    }
                    Judgement::Unknown => {}
                }
            }
        }
        match r.ended.as_deref() {
            None => Sight::Running,
            Some("complete") => Sight::Complete,
            Some(phase) => Sight::Ended(format!("it ended {phase}")),
        }
    }

    /// An older host: the guessed sequence, believed only with a manifest
    /// that matches.
    fn observe_guessed(&mut self, s: &Snapshot) -> Sight {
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
            // C6: the host answered the request with an error (409: the PC
            // disk cannot hold the run, say) and has not moved to it: it
            // never starts, so the caller fails at once with the reason.
            _ => {
                return match s.run_refused(q) {
                    Some(why) => {
                        Sight::Lost(format!("the camera host did not take the capture ({why})"))
                    }
                    None => Sight::Waiting,
                };
            }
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

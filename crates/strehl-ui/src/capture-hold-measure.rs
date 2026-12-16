//! C8 step 6, lane c8b: "Measure this hold".
//!
//! Rework after the review of c8b (the root's ruling): the measure compares
//! **phases at the same shutter**, not the probe's long exposure against
//! its short one. A disturbance that blurs both exposures alike (the
//! furnace on the rig: fast vibration, moving warm air) cancels in that
//! ratio, so it read "no measurable difference" where the hold was worth a
//! tenth of the detail. The probes still run (they take a long and a short
//! four-shot group at the plan's shutter); each also writes its groups'
//! detail per tile (`strehl stillness probe --powers`), and the comparison
//! (`strehl_cli::stillness_phases::compare`) reads the long groups against
//! each other and the short ones against each other.
//!
//! Phases alternate, held first (root's ruling, so that the first phase is
//! the baseline): held (after the hold's settle wait, which is not
//! measured), released, held again, five minutes each, as often as a probe
//! allows (each takes about half a minute). The released phase is judged
//! against the settled held frames (`stillness_phases`: a held phase after
//! a release that has not come back is left out); the error comes from the
//! scatter between blocks of one kind. A first held phase still changing
//! is reported (the stand was not settled when the measurement began). The
//! probe's own long-against-short reading is a second line, never the
//! verdict.
//!
//! An `ask` hold is applied and put back by hand: the measure asks and
//! waits for Done. A `command` or `outlet` hold is applied by the host as a
//! standing hold (`hold_stand`) for each held phase and released
//! (`hold_release_standing`) for the released phase, at the end, at a stop,
//! and when Capture is left.
//!
//! The stage machine is pure ([`HoldMeasure::step`]); the workspace feeds it
//! what it sees and carries out what it asks.
use std::path::PathBuf;
use std::time::{Duration, Instant};

use serde_json::Value;
use strehl_cli::stillness_hold::{self, HoldProbe, Phase};
use strehl_cli::stillness_phases::{self, Comparison, PhaseGroups, Source};

use super::holds::{Active, Entry, MeasureView};

/// Each phase's length.
pub(crate) const PHASE: Duration = Duration::from_secs(300);
/// Probes failing in a row before the measure gives up.
pub(crate) const MAX_FAILURES: u32 = 3;
/// The longest the host may take to apply or release the hold.
pub(crate) const APPLY_LIMIT: Duration = Duration::from_secs(180);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Stage {
    /// The explanation, waiting for Start.
    Explain,
    /// A phase being measured (its kind is the last phase's).
    Measuring,
    /// The host applies the hold.
    Applying,
    /// The host releases it for the last phase.
    Releasing,
    /// An `ask` hold: the user puts it in its quiet state, or back.
    ByHand,
    Done,
    Failed,
}

/// Lane ctl: the buttons of "Measure this hold", pressed through the
/// control interface (`hold_measure_open`, `_start`, `_done`, `_stop`,
/// `_close`).
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum MeasureButton {
    /// The hold row's "Measure": its explanation, waiting for Start.
    Open(String),
    /// The explanation's Start.
    Start,
    /// Done, once an `ask` hold was set (or put back) by hand.
    Done,
    /// Stop, while it runs: whatever it applied is released.
    Stop,
    /// Cancel on the explanation, or Close on the result.
    Close,
}

/// What the workspace must do for the measure.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum Do {
    /// Ask for one stillness probe that also writes its groups' detail here.
    Probe(PathBuf),
    /// Apply the hold as a standing hold.
    Stand,
    /// Release the standing holds.
    Release,
    /// Lane ctl: cancel the probe it asked for (stopped before reading it).
    CancelProbe,
}

/// The measured hold as the host's state shows it.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct HoldSeen {
    pub held: bool,
    pub held_at_ms: Option<u64>,
    /// It could not be applied, or was released (its cap): why.
    pub lost: Option<String>,
}
impl HoldSeen {
    /// The standing hold `name` in the host's active list.
    pub fn of(active: &[Active], name: &str) -> Option<Self> {
        let a = active.iter().rev().find(|a| a.name == name && a.standing)?;
        let failed = a.outcome.as_deref() == Some("failed");
        Some(Self {
            held: a.state == "held" && !failed,
            held_at_ms: a.held_at_unix_ms,
            lost: if failed {
                Some(format!(
                    "{} could not be applied: {}",
                    a.name,
                    a.failure.as_deref().unwrap_or("no reason given")
                ))
            } else if a.state == "unknown" {
                Some(format!("{}: its desktop was lost, state unknown", a.name))
            } else if a.state != "held" {
                Some(format!("{} was released", a.name))
            } else {
                None
            },
        })
    }
}

/// What the workspace saw this poll.
#[derive(Clone, Debug)]
pub(crate) struct Seen<'a> {
    pub now: Instant,
    pub now_ms: u64,
    /// No probe is running or asked for.
    pub probe_free: bool,
    /// The last probe's JSON (a newer one than asked is this measure's).
    pub probe: Option<&'a Value>,
    /// The last probe failed, why.
    pub probe_failed: Option<&'a str>,
    pub hold: Option<HoldSeen>,
}

/// One phase of the measure.
#[derive(Debug)]
struct PhaseRec {
    kind: Phase,
    since: Instant,
    start_ms: u64,
    /// Each probe's long-against-short reading and its detail file.
    probes: Vec<(HoldProbe, PathBuf)>,
}

#[derive(Debug)]
pub(crate) struct HoldMeasure {
    pub name: String,
    pub route: String,
    pub line: Option<String>,
    settle_s: u32,
    pub stage: Stage,
    phases: Vec<PhaseRec>,
    waiting_since: Option<Instant>,
    /// A probe asked for: when (Unix ms) and its detail file.
    asked: Option<(u64, PathBuf)>,
    asked_count: usize,
    /// The first phase's kind (root's ruling: held, so that the first phase
    /// is the baseline, taken after the hold's settle wait; the phases then
    /// alternate). Released only in the test that shows why.
    first: Phase,
    /// The hold is to be applied at the next step (the first phase, or a
    /// held phase after a released one).
    stand_pending: bool,
    failures: u32,
    /// The host holds the hold for the measure: released when done.
    applied: bool,
    /// The probes' detail files live here until the measure is closed.
    dir: PathBuf,
    pub comparison: Option<Comparison>,
    /// The probe's own long-against-short reading (a second line).
    pub ratio: Option<stillness_hold::HoldMeasure>,
    pub error: Option<String>,
}

impl Drop for HoldMeasure {
    fn drop(&mut self) {
        if self.dir.starts_with(std::env::temp_dir()) {
            let _ = std::fs::remove_dir_all(&self.dir);
        }
    }
}

fn clock(d: Duration) -> String {
    let s = d.as_secs();
    format!("{}:{:02}", s / 60, s % 60)
}

impl HoldMeasure {
    pub fn new(e: &Entry) -> Self {
        Self::in_dir(
            e,
            std::env::temp_dir().join(format!(
                "strehl-hold-measure-{}-{}",
                std::process::id(),
                unix_ms()
            )),
        )
    }
    pub(crate) fn in_dir(e: &Entry, dir: PathBuf) -> Self {
        Self {
            name: e.name.clone(),
            route: e.route.clone(),
            line: e.line.clone(),
            settle_s: e.settle_s as u32,
            stage: Stage::Explain,
            phases: Vec::new(),
            waiting_since: None,
            asked: None,
            asked_count: 0,
            first: Phase::Held,
            stand_pending: false,
            failures: 0,
            applied: false,
            dir,
            comparison: None,
            ratio: None,
            error: None,
        }
    }
    /// A finished measure for the fixtures: the series C readings.
    pub fn fixture(name: &str) -> Self {
        let mut m = Self::in_dir(
            &Entry {
                name: name.into(),
                route: "command".into(),
                ..Entry::default()
            },
            PathBuf::from("fixture"),
        );
        m.stage = Stage::Done;
        m.comparison = Some(Comparison {
            verdict: stillness_hold::Verdict::Helps,
            speed: Some("fast".into()),
            arms: Vec::new(),
            settle_s: Some(90),
            lines: vec![
                "The hold helps: at 3.2 s, 0.92 +- 0.02 of the held detail kept with it released (a loss of 8 %).".into(),
                "The short exposure loses as much (0.90 kept at 0.4 s): the disturbance is fast; a shorter shutter will not escape it.".into(),
                "The stand settles in about 90 s after the hold; offered as its settle time.".into(),
            ],
        });
        m.ratio = Some(stillness_hold::HoldMeasure {
            verdict: stillness_hold::Verdict::NoDifference,
            released: None,
            held: None,
            difference: None,
            difference_err: None,
            settle_s: None,
            lines: vec!["Mid-band signal kept: 1.01 +- 0.02 released, 0.98 +- 0.01 held (6 and 6 probes): no measurable difference: within +-0.05".into()],
            reasons: Vec::new(),
        });
        m
    }
    pub fn running(&self) -> bool {
        !matches!(self.stage, Stage::Explain | Stage::Done | Stage::Failed)
    }
    fn begin_phase(&mut self, kind: Phase, now: Instant, now_ms: u64) {
        self.phases.push(PhaseRec {
            kind,
            since: now,
            start_ms: now_ms,
            probes: Vec::new(),
        });
        self.stage = Stage::Measuring;
        self.waiting_since = None;
    }
    /// The order released, held, released, as built first (tests only: it
    /// shows why the order is held first).
    #[cfg(test)]
    pub(crate) fn released_first(mut self) -> Self {
        self.first = Phase::Released;
        self
    }
    /// The kind of the next phase.
    fn next_kind(&self) -> Phase {
        match self.phases.last() {
            None => self.first,
            Some(p) if p.kind == Phase::Held => Phase::Released,
            Some(_) => Phase::Held,
        }
    }
    /// The way into the next phase: a held one applies the hold (by hand
    /// for `ask`), a released one releases it.
    fn enter_next(&mut self, now: Instant, now_ms: u64) -> Vec<Do> {
        let next = self.next_kind();
        if self.route == "ask" {
            self.stage = Stage::ByHand;
            return Vec::new();
        }
        match next {
            Phase::Held => {
                self.stage = Stage::Applying;
                self.waiting_since = Some(now);
                self.applied = true;
                vec![Do::Stand]
            }
            Phase::Released if self.phases.is_empty() => {
                self.begin_phase(Phase::Released, now, now_ms);
                Vec::new()
            }
            Phase::Released => {
                self.stage = Stage::Releasing;
                self.waiting_since = Some(now);
                self.applied = false;
                vec![Do::Release]
            }
        }
    }
    /// Start: the hold is applied for the first phase (held first; its
    /// settle wait is not measured).
    pub fn start(&mut self, now: Instant, now_ms: u64) {
        if self.stage == Stage::Explain {
            let _ = std::fs::create_dir_all(&self.dir);
            let _ = now_ms;
            self.stage = Stage::Applying;
            self.waiting_since = Some(now);
            self.stand_pending = true;
        }
    }
    /// The `ask` hold was put in its quiet state, or back, by hand.
    pub fn done_by_hand(&mut self, now: Instant, now_ms: u64) {
        if self.stage == Stage::ByHand {
            let next = self.next_kind();
            self.begin_phase(next, now, now_ms);
        }
    }
    /// A held phase lasts its settle wait (left out of the comparison) and
    /// five minutes more.
    fn phase_length(&self, kind: Phase) -> Duration {
        match kind {
            Phase::Held => PHASE + Duration::from_secs(u64::from(self.settle_s)),
            Phase::Released => PHASE,
        }
    }
    /// Stopped by the user or by leaving Capture: what it applied goes back.
    pub fn stop(&mut self) -> Vec<Do> {
        let mut todo = Vec::new();
        // Lane ctl: a probe it asked for and has not read goes too, so Start
        // is not held for frames nobody will read.
        if self.asked.take().is_some() {
            todo.push(Do::CancelProbe);
        }
        if self.applied {
            todo.push(Do::Release);
            self.applied = false;
        }
        if self.running() {
            self.stage = Stage::Failed;
            self.error = Some("Measure stopped".into());
        }
        todo
    }
    fn fail(&mut self, why: String) -> Vec<Do> {
        let todo = self.stop();
        self.error = Some(why);
        todo
    }
    /// The comparison of the phases measured, and the probe's own reading.
    fn finish(&mut self) -> Vec<Do> {
        let mut todo = Vec::new();
        if self.applied {
            todo.push(Do::Release);
            self.applied = false;
        }
        let mut phases = Vec::new();
        let mut unread = 0usize;
        for p in &self.phases {
            let mut groups = Vec::new();
            for (_, path) in &p.probes {
                match stillness_phases::read_source(&Source {
                    run: None,
                    groups: None,
                    powers: Some(path.clone()),
                }) {
                    Ok(g) => groups.extend(g),
                    Err(_) => unread += 1,
                }
            }
            phases.push(PhaseGroups {
                kind: p.kind,
                start_unix_ms: Some(p.start_ms),
                groups,
            });
        }
        let mut c = stillness_phases::compare(&phases, self.settle_s, 0.0);
        if unread > 0 {
            c.lines
                .push(format!("{unread} probes' detail could not be read."));
        }
        self.comparison = Some(c);
        let held_at = self
            .phases
            .iter()
            .find(|p| p.kind == Phase::Held)
            .map(|p| p.start_ms);
        let probes: Vec<HoldProbe> = self
            .phases
            .iter()
            .flat_map(|p| p.probes.iter().map(|(h, _)| h.clone()))
            .collect();
        self.ratio = Some(stillness_hold::measure(&probes, held_at));
        self.stage = Stage::Done;
        todo
    }
    /// One poll: takes a probe that came in, and says what to do next.
    pub fn step(&mut self, seen: &Seen<'_>) -> Vec<Do> {
        if !self.running() {
            return Vec::new();
        }
        // A probe asked for has come in, or failed.
        if let Some((asked_ms, path)) = self.asked.clone() {
            let fresh = seen.probe.filter(|v| {
                v["measured_unix_ms"]
                    .as_u64()
                    .is_some_and(|t| t >= asked_ms)
            });
            let phase = self.phases.last().map_or(Phase::Released, |p| p.kind);
            if let Some(v) = fresh {
                self.asked = None;
                match HoldProbe::from_report(phase, v).filter(|_| path.is_file()) {
                    Some(p) => {
                        if let Some(rec) = self.phases.last_mut() {
                            rec.probes.push((p, path));
                        }
                        self.failures = 0;
                    }
                    None => self.failures += 1,
                }
            } else if seen.probe_free {
                // Ended without a new reading: a failed probe.
                self.asked = None;
                self.failures += 1;
            }
            if self.failures >= MAX_FAILURES {
                return self.fail(format!(
                    "{MAX_FAILURES} probes in a row failed: {}",
                    seen.probe_failed.unwrap_or("no reason given")
                ));
            }
        }
        let waited = |w: Option<Instant>| {
            w.is_some_and(|t| seen.now.saturating_duration_since(t) > APPLY_LIMIT)
        };
        match self.stage {
            Stage::Measuring => {
                let rec = self.phases.last().expect("a phase");
                let (kind, since) = (rec.kind, seen.now.saturating_duration_since(rec.since));
                // The hold released under the measure (its cap): what was
                // measured is read.
                if kind == Phase::Held
                    && self.route != "ask"
                    && let Some(HoldSeen {
                        lost: Some(why), ..
                    }) = &seen.hold
                {
                    let why = format!("{why} before the held phase ended");
                    self.applied = false;
                    let todo = self.finish();
                    self.error = Some(why);
                    return todo;
                }
                if self.asked.is_some() || !seen.probe_free {
                    return Vec::new();
                }
                if since < self.phase_length(kind) {
                    self.asked_count += 1;
                    let path = self.dir.join(format!("probe-{:03}.json", self.asked_count));
                    self.asked = Some((seen.now_ms, path.clone()));
                    return vec![Do::Probe(path)];
                }
                if self.phases.len() >= 3 {
                    self.finish()
                } else {
                    self.enter_next(seen.now, seen.now_ms)
                }
            }
            // Started: the first phase's way in (held first: the hold).
            Stage::Applying if self.stand_pending => {
                self.stand_pending = false;
                self.enter_next(seen.now, seen.now_ms)
            }
            Stage::Applying => match &seen.hold {
                Some(h) if h.held => {
                    let at = h.held_at_ms.unwrap_or(seen.now_ms);
                    self.begin_phase(Phase::Held, seen.now, at);
                    Vec::new()
                }
                Some(HoldSeen {
                    lost: Some(why), ..
                }) => self.fail(why.clone()),
                _ if waited(self.waiting_since) => self.fail(format!(
                    "{} was not applied within three minutes",
                    self.name
                )),
                _ => Vec::new(),
            },
            Stage::Releasing => match &seen.hold {
                Some(h) if h.held => {
                    if waited(self.waiting_since) {
                        self.fail(format!(
                            "{} was not released within three minutes",
                            self.name
                        ))
                    } else {
                        Vec::new()
                    }
                }
                _ => {
                    self.begin_phase(Phase::Released, seen.now, seen.now_ms);
                    Vec::new()
                }
            },
            _ => Vec::new(),
        }
    }
    /// What the rig rows show.
    pub fn view(&self, now: Instant) -> MeasureView {
        let probes = |kind: Phase| -> usize {
            self.phases
                .iter()
                .filter(|p| p.kind == kind)
                .map(|p| p.probes.len())
                .sum()
        };
        let status = match self.stage {
            Stage::Explain => String::new(),
            Stage::Measuring => {
                let rec = self.phases.last().expect("a phase");
                format!(
                    "Measuring {} {} (phase {} of 3): {} of 5:00, {} probes read",
                    self.name,
                    if rec.kind == Phase::Held {
                        "held"
                    } else {
                        "released"
                    },
                    self.phases.len(),
                    clock(
                        now.saturating_duration_since(rec.since)
                            .min(self.phase_length(rec.kind))
                    ),
                    rec.probes.len()
                )
            }
            Stage::Applying => format!("Applying {}\u{2026}", self.name),
            Stage::Releasing => format!("Releasing {} for the last phase\u{2026}", self.name),
            Stage::ByHand => format!("Phase {} of 3 done", self.phases.len()),
            Stage::Done if self.phases.is_empty() => format!("Measured {}", self.name),
            Stage::Done => format!(
                "Measured {}: {} probes released, {} held",
                self.name,
                probes(Phase::Released),
                probes(Phase::Held)
            ),
            Stage::Failed => format!("The measure of {} did not finish", self.name),
        };
        let fix = |l: &String| l.replace("+-", "+/-");
        let mut lines: Vec<String> = self
            .comparison
            .as_ref()
            .map(|c| c.lines.iter().map(fix).collect())
            .unwrap_or_default();
        if let Some(r) = self.ratio.as_ref().and_then(|r| r.lines.first()) {
            lines.push(format!(
                "The probe's own long-against-short reading, which sees only blur inside one exposure and not a disturbance both share: {}",
                fix(r)
            ));
        }
        if let Some(e) = &self.error {
            lines.push(e.clone());
        }
        // Finished, or stopped, with an `ask` hold still set by hand.
        if matches!(self.stage, Stage::Done | Stage::Failed)
            && self.route == "ask"
            && self.phases.last().is_some_and(|p| p.kind == Phase::Held)
        {
            lines.push(format!("You can put {} back now.", self.name));
        }
        let quiet = self
            .line
            .clone()
            .unwrap_or_else(|| format!("{} off?", self.name));
        MeasureView {
            name: self.name.clone(),
            explain: self.stage == Stage::Explain,
            running: self.running(),
            by_hand: (self.stage == Stage::ByHand).then(|| {
                if self.next_kind() == Phase::Held {
                    format!(
                        "Put {} in its quiet state now (\u{201c}{quiet}\u{201d}), then press Done.",
                        self.name
                    )
                } else {
                    format!("Put {} back now, then press Done.", self.name)
                }
            }),
            status,
            failed: self.stage == Stage::Failed,
            offered_settle: self.comparison.as_ref().and_then(|c| c.settle_s),
            lines,
        }
    }
    /// The control interface's account (lane ctl,
    /// `capture.tools.hold_measure`): where it is, what it has read, and the
    /// result and errors the rig rows show.
    pub fn public(&self, now: Instant) -> Value {
        let phase = self.phases.last().map(|p| {
            // A held phase runs its settle wait and five minutes.
            let length = self.phase_length(p.kind);
            let elapsed = now.saturating_duration_since(p.since).min(length);
            serde_json::json!({
                "index": self.phases.len(),
                "of": 3,
                "kind": if p.kind == Phase::Held { "held" } else { "released" },
                "elapsed_seconds": elapsed.as_secs_f64(),
                "left_seconds": (length - elapsed).as_secs_f64(),
                "probes_read": p.probes.len(),
            })
        });
        let read = |kind: Phase| -> usize {
            self.phases
                .iter()
                .filter(|p| p.kind == kind)
                .map(|p| p.probes.len())
                .sum()
        };
        // What is left of the phase being measured, and the phases not yet
        // begun at their full length (the host's apply and release waits,
        // a by-hand wait and the last probe's reading not counted).
        // The phases alternate from `first`; each at its own length.
        let not_begun = |begun: usize| -> u64 {
            (begun.min(3)..3)
                .map(|i| {
                    let kind = match (i % 2 == 0, self.first) {
                        (true, k) => k,
                        (false, Phase::Held) => Phase::Released,
                        (false, Phase::Released) => Phase::Held,
                    };
                    self.phase_length(kind).as_secs()
                })
                .sum()
        };
        let left_seconds = match self.stage {
            Stage::Explain => Some(not_begun(0)),
            Stage::Done | Stage::Failed => Some(0),
            _ => {
                let current = phase.as_ref().and_then(|p| p["left_seconds"].as_f64());
                let in_phase = if self.stage == Stage::Measuring {
                    current.unwrap_or(0.0) as u64
                } else {
                    0
                };
                Some(in_phase + not_begun(self.phases.len()))
            }
        };
        let view = self.view(now);
        serde_json::json!({
            "name": self.name,
            "route": self.route,
            "stage": match self.stage {
                Stage::Explain => "explain",
                Stage::Measuring => "measuring",
                Stage::Applying => "applying",
                Stage::Releasing => "releasing",
                Stage::ByHand => "by_hand",
                Stage::Done => "done",
                Stage::Failed => "failed",
            },
            "running": self.running(),
            "phase": phase,
            "probes_asked": self.asked_count,
            "probes_read": {"released": read(Phase::Released), "held": read(Phase::Held)},
            "probe_waiting": self.asked.is_some(),
            "failures_in_a_row": self.failures,
            "left_seconds": left_seconds,
            "verdict": self.comparison.as_ref().map(|c| c.verdict),
            "speed": self.comparison.as_ref().and_then(|c| c.speed.clone()),
            "comparison": self.comparison,
            "probe_reading": self.ratio,
            "error": self.error,
            "status": view.status,
            "by_hand": view.by_hand,
            "lines": view.lines,
            "failed": view.failed,
            "offered_settle_s": view.offered_settle,
        })
    }
    /// The detail files' folder (tests).
    #[cfg(test)]
    pub(crate) fn dir(&self) -> &std::path::Path {
        &self.dir
    }
}

fn unix_ms() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64)
}

impl super::CaptureWorkspace {
    /// Why "Measure this hold" cannot start now; `None` when it can.
    pub(crate) fn hold_measure_blocked(
        &self,
        s: &crate::capture_client::Snapshot,
    ) -> Option<String> {
        if self.engine.is_none() {
            return Some("The Strehl engine was not found".into());
        }
        if self.pass.facts.busiest.is_none() {
            return Some("Calibrate first: the probe is taken at the busiest position".into());
        }
        if s.host.shots_per_plane != Some(4) {
            return Some("The probe needs the camera's four-shot pixel shift".into());
        }
        if self.calibrating() || self.still_probe.running() {
            return Some("Wait for the calibration and its probe to finish".into());
        }
        if let Some(v) = super::holds::View::read(s) {
            if v.stood().next().is_some() {
                return Some("Release the holds kept for the calibration first".into());
            }
            // Lane session-hold.
            if v.kept().next().is_some() {
                return Some("Release the holds kept for the next stack first".into());
            }
        }
        None
    }
    /// The desktop's own holds view for the rig rows.
    pub(crate) fn holds_local(&self, s: &crate::capture_client::Snapshot) -> super::holds::Local {
        super::holds::Local {
            measure_blocked: self.hold_measure_blocked(s),
            measure: self.hold_measure.as_ref().map(|m| m.view(Instant::now())),
            form_fixture: self.hold_form_fixture.clone(),
        }
    }
    /// "Measure this hold"'s own intents; `false` for the others.
    pub(crate) fn hold_measure_intent(
        &mut self,
        s: &crate::capture_client::Snapshot,
        intent: &super::holds::HoldIntent,
    ) -> bool {
        use super::holds::HoldIntent as I;
        let now = Instant::now();
        let todo = match intent {
            I::Measure(name) => {
                if self.hold_measure.as_ref().is_some_and(HoldMeasure::running) {
                    return true;
                }
                if let Some(why) = self.hold_measure_blocked(s) {
                    self.error = Some(why);
                    return true;
                }
                let entry = super::holds::View::read(s)
                    .and_then(|v| v.entries.into_iter().find(|e| e.name == *name));
                self.hold_measure = entry.as_ref().map(HoldMeasure::new);
                Vec::new()
            }
            I::MeasureStart => {
                if let Some(m) = &mut self.hold_measure {
                    m.start(now, unix_ms());
                }
                Vec::new()
            }
            I::MeasureHeld => {
                if let Some(m) = &mut self.hold_measure {
                    m.done_by_hand(now, unix_ms());
                }
                Vec::new()
            }
            I::MeasureStop => self
                .hold_measure
                .as_mut()
                .map(HoldMeasure::stop)
                .unwrap_or_default(),
            I::MeasureClose => {
                let todo = self
                    .hold_measure
                    .as_mut()
                    .map(HoldMeasure::stop)
                    .unwrap_or_default();
                self.hold_measure = None;
                todo
            }
            _ => return false,
        };
        self.hold_measure_do(s, todo);
        true
    }
    /// Lane ctl: why no hold's "Measure" button is offered now, or `None`
    /// when it is (`capture.tools.hold_measure_refused`).
    pub(crate) fn hold_measure_refused(&self) -> Option<String> {
        let Some(s) = self
            .connection
            .as_ref()
            .map(crate::capture_client::Connection::snapshot)
        else {
            return Some("Open Capture first".into());
        };
        match super::holds::View::read(&s) {
            None => Some("This camera host has no holds".into()),
            Some(v) if !v.can_stand => Some(
                "This camera host cannot keep a hold standing; update it to measure holds".into(),
            ),
            Some(_) => super::holds::measure_refusal(&s, &self.holds_local(&s)),
        }
    }
    /// Lane ctl: a button of "Measure this hold" pressed through the control
    /// interface. Refused, with the reason, where the rig rows do not offer
    /// that button now; otherwise sent as the rows send it (`apply_plan`
    /// with `PlanIntent::Hold`), so nothing here measures anything itself.
    pub(crate) fn press_hold_measure(&mut self, button: MeasureButton) -> anyhow::Result<()> {
        use super::holds::HoldIntent as I;
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        let view = super::holds::View::read(&s)
            .ok_or_else(|| anyhow::anyhow!("This camera host has no holds"))?;
        let local = self.holds_local(&s);
        let m = local.measure.as_ref();
        let intent = match button {
            MeasureButton::Open(name) => {
                if let Some(why) = self.hold_measure_refused() {
                    anyhow::bail!(why);
                }
                anyhow::ensure!(
                    view.entries.iter().any(|e| e.name == name),
                    "The camera host has no hold named {name:?}"
                );
                I::Measure(name)
            }
            MeasureButton::Start => {
                anyhow::ensure!(
                    m.is_some_and(|m| m.explain),
                    "No measure is waiting for Start; open one with hold_measure_open"
                );
                I::MeasureStart
            }
            MeasureButton::Done => {
                anyhow::ensure!(
                    m.is_some_and(|m| m.running && m.by_hand.is_some()),
                    "The measure is not waiting for a hold to be set by hand"
                );
                I::MeasureHeld
            }
            MeasureButton::Stop => {
                anyhow::ensure!(m.is_some_and(|m| m.running), "No measure is running");
                I::MeasureStop
            }
            MeasureButton::Close => {
                let m = m.ok_or_else(|| anyhow::anyhow!("No measure is open"))?;
                anyhow::ensure!(!m.running, "The measure is running; stop it first");
                I::MeasureClose
            }
        };
        self.apply_plan(&s, super::plan::PlanIntent::Hold(intent));
        Ok(())
    }
    fn hold_measure_do(&mut self, s: &crate::capture_client::Snapshot, todo: Vec<Do>) {
        for d in todo {
            match d {
                Do::Probe(powers) => {
                    // The probe writes its groups' detail for the comparison.
                    self.still_probe_powers = Some(powers);
                    // A probe that cannot be asked for ends the measure, and
                    // what it applied goes back.
                    if let Err(e) = self.measure_stillness()
                        && let Some(m) = &mut self.hold_measure
                    {
                        let release = m.stop().contains(&Do::Release);
                        m.error = Some(format!("{e:#}"));
                        if release {
                            self.command(
                                s,
                                strehl_capture::session::Command::HoldReleaseStanding {},
                            );
                        }
                    }
                }
                Do::Stand => {
                    let name = self.hold_measure.as_ref().map(|m| m.name.clone());
                    if let Some(name) = name {
                        self.command(
                            s,
                            strehl_capture::session::Command::HoldStand { names: vec![name] },
                        );
                    }
                }
                Do::Release => {
                    self.command(s, strehl_capture::session::Command::HoldReleaseStanding {})
                }
                // The probe's own Cancel while it runs; one only asked for
                // is not started.
                Do::CancelProbe => {
                    self.still_probe_powers = None;
                    if self.still_probe.running() {
                        if let Err(e) = self.cancel_still_probe() {
                            self.error = Some(format!("{e:#}"));
                        }
                    } else {
                        self.pass.facts.stillness_wanted = false;
                    }
                }
            }
        }
    }
    /// Every poll: the measure's next step; and leaving Capture releases
    /// what was kept standing (step 8) and stops a measure.
    pub(crate) fn poll_hold_measure(&mut self, s: &crate::capture_client::Snapshot, now: Instant) {
        if !s.fresh() || s.pending {
            return;
        }
        if std::mem::take(&mut self.leaving_capture) {
            let mut todo = self
                .hold_measure
                .as_mut()
                .map(HoldMeasure::stop)
                .unwrap_or_default();
            // Lane session-hold: not a hold kept after a stack for the next
            // Start (the host releases it at its time; Release now is on its
            // row).
            let standing = super::holds::View::read(s).is_some_and(|v| v.stood().next().is_some());
            if standing && !todo.contains(&Do::Release) {
                todo.push(Do::Release);
            }
            self.hold_measure_do(s, todo);
            return;
        }
        let Some(m) = &mut self.hold_measure else {
            return;
        };
        if !m.running() {
            return;
        }
        let view = super::holds::View::read(s);
        let failed = match &self.still_probe {
            super::measure::StillProbe::Failed(why) => Some(why.clone()),
            _ => None,
        };
        let seen = Seen {
            now,
            now_ms: unix_ms(),
            probe_free: !self.still_probe.running() && !self.pass.facts.stillness_wanted,
            probe: self.pass.facts.stillness.as_ref(),
            probe_failed: failed.as_deref(),
            hold: view.as_ref().and_then(|v| HoldSeen::of(&v.active, &m.name)),
        };
        let todo = m.step(&seen);
        self.hold_measure_do(s, todo);
    }
    /// Step 8: a calibration applies the holds and keeps them through its
    /// review; the capture takes them over.
    pub(crate) fn stand_for_calibration(&mut self, s: &crate::capture_client::Snapshot) {
        let Some(view) = super::holds::View::read(s) else {
            return;
        };
        if view.can_stand && view.entries.iter().any(|e| e.enabled) {
            self.command(
                s,
                strehl_capture::session::Command::HoldStand { names: Vec::new() },
            );
        }
    }
}

#[cfg(test)]
#[path = "capture-hold-measure-tests.rs"]
mod tests;

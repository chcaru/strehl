//! C8 step 6, lane c8b: "Measure this hold". C3's stillness probe with the
//! hold released, as often as the probe allows for five minutes, then with
//! it applied for five minutes, then the hold released; what the hold is
//! worth on this rig at the plan's shutter, in plain words, from the
//! probe's own stated error (`strehl_cli::stillness_hold`).
//!
//! The specification asks for a probe every 30 s; one probe took 33 s on
//! the rig (the `rig` lane's series C), so the probes run back to back,
//! each as soon as the last is read. The first five minutes must see the
//! disturbance: the measure waits for the user to start it and says why.
//! An `ask` hold is applied by hand: the measure asks for it and waits for
//! Done. A `command` or `outlet` hold is applied by the host as a standing
//! hold (`hold_stand`) and released at the end (`hold_release_standing`),
//! also when the measure is stopped or the Capture step is left.
//!
//! The stage machine is pure ([`HoldMeasure::step`]); the workspace feeds it
//! what it sees and carries out what it asks.
use std::time::{Duration, Instant};

use serde_json::Value;
use strehl_cli::stillness_hold::{self, HoldProbe, Phase};

use super::holds::{Active, Entry, MeasureView};

/// Each phase's length.
pub(crate) const PHASE: Duration = Duration::from_secs(300);
/// Probes failing in a row before the measure gives up.
pub(crate) const MAX_FAILURES: u32 = 3;
/// The longest the host may take to apply the hold.
pub(crate) const APPLY_LIMIT: Duration = Duration::from_secs(180);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Stage {
    /// The explanation, waiting for Start.
    Explain,
    Released,
    /// The host applies the hold.
    Applying,
    /// An `ask` hold: the user puts it in its quiet state.
    ByHand,
    Held,
    Done,
    Failed,
}

/// What the workspace must do for the measure.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum Do {
    /// Ask for one stillness probe.
    Probe,
    /// Apply the hold as a standing hold.
    Stand,
    /// Release the standing holds.
    Release,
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
            } else if a.state != "held" {
                Some(format!("{} was released before the measure ended", a.name))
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

#[derive(Clone, Debug)]
pub(crate) struct HoldMeasure {
    pub name: String,
    pub route: String,
    pub line: Option<String>,
    pub stage: Stage,
    phase_since: Option<Instant>,
    applying_since: Option<Instant>,
    held_at_ms: Option<u64>,
    pub probes: Vec<HoldProbe>,
    /// A probe asked for: in which phase, and when (Unix ms).
    asked: Option<(Phase, u64)>,
    failures: u32,
    /// The host holds the hold for the measure: released at the end.
    applied: bool,
    pub result: Option<stillness_hold::HoldMeasure>,
    pub error: Option<String>,
}

fn clock(d: Duration) -> String {
    let s = d.as_secs();
    format!("{}:{:02}", s / 60, s % 60)
}

impl HoldMeasure {
    pub fn new(e: &Entry) -> Self {
        Self {
            name: e.name.clone(),
            route: e.route.clone(),
            line: e.line.clone(),
            stage: Stage::Explain,
            phase_since: None,
            applying_since: None,
            held_at_ms: None,
            probes: Vec::new(),
            asked: None,
            failures: 0,
            applied: false,
            result: None,
            error: None,
        }
    }
    /// A finished measure for the fixtures: twelve probes, the hold helps.
    pub fn fixture(name: &str) -> Self {
        let mut m = Self {
            name: name.into(),
            route: "command".into(),
            line: None,
            stage: Stage::Done,
            phase_since: None,
            applying_since: None,
            held_at_ms: Some(1_000_000),
            probes: Vec::new(),
            asked: None,
            failures: 0,
            applied: false,
            result: None,
            error: None,
        };
        for i in 0..12u64 {
            let held = i >= 6;
            let b2 = if held {
                [0.95, 0.975, 0.98, 0.985, 0.978, 0.982][(i - 6) as usize]
            } else {
                [0.89, 0.9, 0.88, 0.895, 0.885, 0.9][i as usize]
            };
            m.probes.push(HoldProbe {
                phase: if held { Phase::Held } else { Phase::Released },
                at_unix_ms: Some(
                    (1_000_000 + (i as i64 - 6) * 33_000 + if held { 20_000 } else { 0 }) as u64,
                ),
                kept: [0.99, b2],
                kept_err: [0.007, 0.024],
                inconclusive: false,
                blur_px: None,
            });
        }
        m.result = Some(stillness_hold::measure(&m.probes, m.held_at_ms));
        m
    }
    pub fn running(&self) -> bool {
        !matches!(self.stage, Stage::Explain | Stage::Done | Stage::Failed)
    }
    /// Start: the first phase, with the hold released.
    pub fn start(&mut self, now: Instant) {
        if self.stage == Stage::Explain {
            self.stage = Stage::Released;
            self.phase_since = Some(now);
        }
    }
    /// The `ask` hold was put in its quiet state by hand.
    pub fn held_by_hand(&mut self, now: Instant, now_ms: u64) {
        if self.stage == Stage::ByHand {
            self.stage = Stage::Held;
            self.phase_since = Some(now);
            self.held_at_ms = Some(now_ms);
        }
    }
    /// Stopped by the user or by leaving Capture: what it applied goes back.
    pub fn stop(&mut self) -> Vec<Do> {
        let mut todo = Vec::new();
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
    fn finish(&mut self) -> Vec<Do> {
        let mut todo = Vec::new();
        if self.applied {
            todo.push(Do::Release);
            self.applied = false;
        }
        self.result = Some(stillness_hold::measure(&self.probes, self.held_at_ms));
        self.stage = Stage::Done;
        todo
    }
    /// One poll: takes a probe that came in, and says what to do next.
    pub fn step(&mut self, seen: &Seen<'_>) -> Vec<Do> {
        if !self.running() {
            return Vec::new();
        }
        // A probe asked for has come in, or failed.
        if let Some((phase, asked_ms)) = self.asked {
            let fresh = seen.probe.filter(|v| {
                v["measured_unix_ms"]
                    .as_u64()
                    .is_some_and(|t| t >= asked_ms)
            });
            if let Some(v) = fresh {
                self.asked = None;
                match HoldProbe::from_report(phase, v) {
                    Some(p) => {
                        self.probes.push(p);
                        self.failures = 0;
                    }
                    None => self.failures += 1,
                }
            } else if seen.probe_free {
                // Ended without a new reading: a failed probe.
                self.asked = None;
                self.failures += 1;
                if self.failures >= MAX_FAILURES {
                    return self.fail(format!(
                        "{MAX_FAILURES} probes in a row failed: {}",
                        seen.probe_failed.unwrap_or("no reason given")
                    ));
                }
            }
        }
        let since = self
            .phase_since
            .map_or(Duration::ZERO, |t| seen.now.saturating_duration_since(t));
        match self.stage {
            Stage::Released if self.asked.is_none() && seen.probe_free => {
                if since < PHASE {
                    self.asked = Some((Phase::Released, seen.now_ms));
                    vec![Do::Probe]
                } else if self.route == "ask" {
                    self.stage = Stage::ByHand;
                    Vec::new()
                } else {
                    self.stage = Stage::Applying;
                    self.applying_since = Some(seen.now);
                    self.applied = true;
                    vec![Do::Stand]
                }
            }
            Stage::Applying => match &seen.hold {
                Some(h) if h.held => {
                    self.stage = Stage::Held;
                    self.phase_since = Some(seen.now);
                    self.held_at_ms = h.held_at_ms.or(Some(seen.now_ms));
                    Vec::new()
                }
                Some(HoldSeen {
                    lost: Some(why), ..
                }) => self.fail(why.clone()),
                _ if self
                    .applying_since
                    .is_some_and(|t| seen.now.saturating_duration_since(t) > APPLY_LIMIT) =>
                {
                    self.fail(format!(
                        "{} was not applied within three minutes",
                        self.name
                    ))
                }
                _ => Vec::new(),
            },
            Stage::Held => {
                if self.route != "ask"
                    && let Some(HoldSeen {
                        lost: Some(why), ..
                    }) = &seen.hold
                {
                    let why = why.clone();
                    self.applied = false;
                    let todo = self.finish();
                    self.error = Some(why);
                    return todo;
                }
                if self.asked.is_some() || !seen.probe_free {
                    return Vec::new();
                }
                if since < PHASE {
                    self.asked = Some((Phase::Held, seen.now_ms));
                    vec![Do::Probe]
                } else {
                    self.finish()
                }
            }
            _ => Vec::new(),
        }
    }
    /// What the rig rows show.
    pub fn view(&self, now: Instant) -> MeasureView {
        let since = self
            .phase_since
            .map_or(Duration::ZERO, |t| now.saturating_duration_since(t));
        let count = |phase: Phase| self.probes.iter().filter(|p| p.phase == phase).count();
        let status = match self.stage {
            Stage::Explain => String::new(),
            Stage::Released => format!(
                "Measuring {} released: {} of 5:00, {} probes read",
                self.name,
                clock(since.min(PHASE)),
                count(Phase::Released)
            ),
            Stage::Applying => format!("Applying {}\u{2026}", self.name),
            Stage::ByHand => format!("Released phase done ({} probes)", count(Phase::Released)),
            Stage::Held => format!(
                "Measuring {} held: {} of 5:00, {} probes read",
                self.name,
                clock(since.min(PHASE)),
                count(Phase::Held)
            ),
            Stage::Done => format!(
                "Measured {}: {} probes released, {} held",
                self.name,
                count(Phase::Released),
                count(Phase::Held)
            ),
            Stage::Failed => format!("The measure of {} did not finish", self.name),
        };
        let mut lines: Vec<String> = self
            .result
            .as_ref()
            .map(|r| r.lines.iter().map(|l| l.replace("+-", "+/-")).collect())
            .unwrap_or_default();
        if let Some(e) = &self.error {
            lines.push(e.clone());
        }
        if self.stage == Stage::Done && self.route == "ask" {
            lines.push(format!("You can put {} back now.", self.name));
        }
        MeasureView {
            name: self.name.clone(),
            explain: self.stage == Stage::Explain,
            running: self.running(),
            by_hand: (self.stage == Stage::ByHand).then(|| {
                self.line
                    .clone()
                    .unwrap_or_else(|| format!("{} off?", self.name))
            }),
            status,
            failed: self.stage == Stage::Failed,
            offered_settle: self.result.as_ref().and_then(|r| r.settle_s),
            lines,
        }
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
        if super::holds::View::read(s).is_some_and(|v| v.standing().next().is_some()) {
            return Some("Release the holds kept for the calibration first".into());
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
                    m.start(now);
                }
                Vec::new()
            }
            I::MeasureHeld => {
                if let Some(m) = &mut self.hold_measure {
                    m.held_by_hand(now, unix_ms());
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
    fn hold_measure_do(&mut self, s: &crate::capture_client::Snapshot, todo: Vec<Do>) {
        for d in todo {
            match d {
                Do::Probe => {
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
            let standing =
                super::holds::View::read(s).is_some_and(|v| v.standing().next().is_some());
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

//! Frontier C5 (2026-12-10, `docs/proposals/2026-12-image-quality-frontier/capture.md`):
//! the lamp's steadiness, its history beside the plan, and its settings.
//!
//! "Check lamp" takes [`FRAMES`] identical single RAWs where the lens stands
//! (the camera set to one shot and put back after, as the proof picture
//! does), reads each one's whole-frame level on a worker
//! (`strehl_cli::lamp_check_cmd`), deletes the RAWs and keeps the result:
//! "Lamp steady to 0.04 %", or that it is not steady, with the offer to
//! wait and measure again. No warm-up time is assumed. A result stops
//! counting once the desktop sees the lamp switched since (step 2): the
//! pre-flight strip then asks for the check again. A calibration ends with
//! the check when the owner turns that on in the rig settings (off by
//! default). Rigs with no switched lamp and no plug get the same check:
//! the frames say what the lamp did, whatever powers it.
//!
//! The settings (`capture-lamp.json` beside `capture.json`, this desktop's
//! own) also hold the C5 rung rule for the survey's highlight ladder (off by
//! default) and the lamp's ripple frequency (120 Hz: twice 60 Hz mains).
use std::collections::VecDeque;
use std::ffi::OsString;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant, SystemTime};

use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use strehl_capture::session::{Command, PositionsKind};
use strehl_cli::lamp_check_cmd::{self, LampReport, Steadiness};

use super::own_run::{self, Asked, Judgement, OwnRun, Sight};
use super::preflight::{Fix, StripChip};
use super::style::Mark;
use crate::capture_client::Snapshot;

/// The settings file beside `capture.json`.
const FILE: &str = "capture-lamp.json";
/// Frames a check takes (C5: twenty, about 40 s at 0.4 s).
pub(crate) const FRAMES: usize = lamp_check_cmd::FRAMES;
/// A command shown done, or the frames taken, within this.
const STEP_TIMEOUT: Duration = Duration::from_secs(180);
/// The frames reach this PC within this once the run has ended.
const ARRIVAL_WAIT: Duration = Duration::from_secs(120);
/// The ripple frequencies offered: twice 50 Hz and twice 60 Hz mains.
pub(crate) const RIPPLES_HZ: [f64; 2] = [100.0, 120.0];

/// What the owner tells the lamp check and the rung rule (this desktop's).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct LampSetting {
    /// A calibration ends with the lamp check (about 40 s more).
    pub check_in_calibration: bool,
    /// C5 rung rule: the survey's highlight rungs prefer whole ripple
    /// periods (`strehl survey --ripple-hz`).
    pub rung_rule: bool,
    /// The lamp's ripple, Hz: twice the mains frequency.
    pub ripple_hz: f64,
}

impl Default for LampSetting {
    fn default() -> Self {
        Self {
            check_in_calibration: false,
            rung_rule: false,
            ripple_hz: 120.0,
        }
    }
}

impl LampSetting {
    pub fn path(capture_json: &Path) -> PathBuf {
        capture_json.with_file_name(FILE)
    }
    /// The setting at `path`: the default when there is no file; an error
    /// names a file that cannot be read (and the default is used).
    pub fn load(path: &Path) -> (Self, Option<String>) {
        match std::fs::read(path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (Self::default(), None),
            Err(e) => (Self::default(), Some(format!("{}: {e}", path.display()))),
            Ok(bytes) => match serde_json::from_slice::<Self>(&bytes) {
                Ok(s) if s.ripple_hz.is_finite() && (1.0..=1000.0).contains(&s.ripple_hz) => {
                    (s, None)
                }
                Ok(_) => (
                    Self::default(),
                    Some(format!(
                        "{}: the ripple frequency is not 1 to 1000 Hz; the defaults are used",
                        path.display()
                    )),
                ),
                Err(e) => (
                    Self::default(),
                    Some(format!("{}: {e}; the defaults are used", path.display())),
                ),
            },
        }
    }
    pub fn save(&self, path: &Path) -> anyhow::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(path, serde_json::to_vec_pretty(self)?)?;
        Ok(())
    }
    /// What `strehl survey` is given for the rung rule (nothing when off).
    pub fn survey_args(&self) -> Vec<OsString> {
        if self.rung_rule {
            vec!["--ripple-hz".into(), format!("{}", self.ripple_hz).into()]
        } else {
            Vec::new()
        }
    }
    /// The rig settings' line for the rung rule.
    pub fn rung_help(&self) -> String {
        format!(
            "The calibration's highlight groups prefer shutters that hold whole periods of the lamp's {:.0} Hz ripple (twice the mains frequency), so short groups carry no faint bands; a banded time only when a glint needs it",
            self.ripple_hz
        )
    }
}

/// A finished check.
#[derive(Clone, Debug)]
pub(crate) struct LampResult {
    pub steadiness: Steadiness,
    pub at: Instant,
    pub unix: u64,
    /// When the desktop saw the light switched on, as the frames were taken
    /// (`None`: off or not known).
    pub light_since: Option<Instant>,
}

/// One command of the check and what shows it done.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Step {
    Shots(u8),
    Capture(u16),
    /// An outlet switched (C1 second rework, point 7: the light found off
    /// goes off again when the host managed it on for the frames).
    Power(strehl_capture::power::Outlet, bool),
}

impl Step {
    fn command(&self, s: &Snapshot) -> Command {
        match *self {
            Self::Shots(shots) => Command::PixelShift { shots },
            Self::Power(device, on) => Command::Power { device, on },
            Self::Capture(at) => Command::CapturePositions {
                positions: vec![at; FRAMES],
                // Managed power would switch the rig off after the frames.
                keep_power_on: true,
                // Single RAWs measured here and deleted: never a stack.
                kind: if s.host.capabilities.survey_kind {
                    PositionsKind::Survey
                } else {
                    PositionsKind::Positions
                },
                shutters: None,
            },
        }
    }
    fn done(&self, s: &Snapshot, sight: Option<&Sight>) -> bool {
        let host = &s.host;
        let idle = !host.busy && !s.pending && host.editable;
        idle && match *self {
            Self::Shots(n) => host.shots() == u64::from(n),
            Self::Capture(_) => sight == Some(&Sight::Complete),
            Self::Power(device, on) => host.power.as_ref().is_none_or(|p| {
                let outlet = match device {
                    strehl_capture::power::Outlet::Light => &p.light,
                    strehl_capture::power::Outlet::Camera => &p.camera,
                };
                outlet.on != Some(!on)
            }),
        }
    }
    /// What the capture asks for: [`FRAMES`] single RAWs at `at`, of the
    /// kind [`Self::command`] sends.
    fn asked(&self, s: &Snapshot) -> Option<Asked> {
        match *self {
            Self::Capture(at) => Some(Asked::new(
                if s.host.capabilities.survey_kind {
                    own_run::SURVEY
                } else {
                    own_run::POSITIONS
                },
                Some(vec![at; FRAMES]),
                Some(1),
            )),
            Self::Shots(_) | Self::Power(..) => None,
        }
    }
}

/// The check's stages, advanced once a frame by the workspace.
#[derive(Default)]
pub(crate) enum Stage {
    #[default]
    Idle,
    Running {
        steps: VecDeque<Step>,
        /// The steps that put the camera back; run even after a failure.
        restore: VecDeque<Step>,
        sent: Option<Instant>,
        /// The frames' run, once sent (its folder once known to be it).
        run: Option<OwnRun>,
        failure: Option<String>,
        light_since: Option<Instant>,
    },
    Measuring {
        folder: PathBuf,
        asked: Asked,
        task: crate::jobs::Task<LampReport>,
        light_since: Option<Instant>,
        /// The reading's time limit (C1 second rework, point 6).
        deadline: Instant,
    },
    Failed(String),
}

/// The check, its last result and the settings.
#[derive(Default)]
pub(crate) struct LampCheck {
    pub setting: LampSetting,
    pub stage: Stage,
    pub last: Option<LampResult>,
    /// A finished calibration asked for a check (the setting is on).
    pub wanted: bool,
    /// The calibration finish last seen (one check a calibration).
    pub pass_seen: Option<SystemTime>,
}

/// The lamp as the last check left it, for the strip and the agent.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum State {
    Unchecked,
    Steady,
    NotSteady,
    /// The desktop saw the lamp switched since the check (C5 step 2).
    Switched,
}

/// What the plan column shows of the lamp.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct LampView {
    pub running: bool,
    /// The check's line (running, its result, or why it failed).
    pub line: Option<String>,
    /// "Lamp on for 12 min" (C5 step 3).
    pub history: Option<String>,
    /// The last result says measure again.
    pub again: bool,
    /// The rig settings' lamp rows (`None` hides them).
    pub setting: Option<LampSetting>,
}

/// The lamp's time on in words, beside the plan: the host's count when it
/// switched the lamp on itself, else this desktop's from when it saw it
/// switched on; `None` without studio outlets or with the light off.
pub(crate) fn history(s: &Snapshot, seen_on_for: Option<Duration>) -> Option<String> {
    let power = s.host.power.as_ref().filter(|p| p.available)?;
    if power.light.on == Some(false) {
        return Some("Lamp off".into());
    }
    let minutes = |secs: u64| match secs / 60 {
        0 => "under a minute".to_owned(),
        m if m < 120 => format!("{m} min"),
        m => format!("{} h {} min", m / 60, m % 60),
    };
    match (power.light.on_for_s, seen_on_for) {
        (Some(secs), _) => Some(format!("Lamp on for {}", minutes(secs))),
        (None, Some(d)) => Some(format!(
            "Lamp on for {} (as this desktop saw it)",
            minutes(d.as_secs())
        )),
        (None, None) => None,
    }
}

impl LampCheck {
    pub fn running(&self) -> bool {
        matches!(self.stage, Stage::Running { .. } | Stage::Measuring { .. })
    }
    pub fn stage_name(&self) -> &'static str {
        match self.stage {
            Stage::Idle => "idle",
            Stage::Running { .. } => "running",
            Stage::Measuring { .. } => "measuring",
            Stage::Failed(_) => "failed",
        }
    }
    /// The last result against the lamp now: `light_since` is when the
    /// desktop saw it switched on (`None`: off or not known), `light_on`
    /// the outlet's state (`None`: no outlets).
    pub fn state(&self, light_since: Option<Instant>, light_on: Option<bool>) -> State {
        let Some(r) = &self.last else {
            return State::Unchecked;
        };
        // Switched off, or switched on again, since the frames: the check
        // no longer speaks for the lamp (C5 step 2: a re-light cost
        // minutes at 1.7 %). With outlets, any change of the switch-on
        // time counts, also from none (frames taken with the lamp off or
        // not yet read) to one; without outlets nothing is seen.
        let switched =
            light_on == Some(false) || (light_on.is_some() && light_since != r.light_since);
        if switched {
            State::Switched
        } else if r.steadiness.steady {
            State::Steady
        } else {
            State::NotSteady
        }
    }

    /// Starts the check where the lens stands.
    pub fn start(&mut self, s: &Snapshot, light_since: Option<Instant>) -> anyhow::Result<()> {
        anyhow::ensure!(!self.running(), "The lamp is being checked");
        anyhow::ensure!(
            s.fresh() && s.host.editable && !s.pending && !s.host.busy,
            "The camera is not ready"
        );
        let at = s
            .host
            .position
            .ok_or_else(|| anyhow::anyhow!("The focus position is unknown"))?;
        let shots = s.host.shots();
        anyhow::ensure!(matches!(shots, 1 | 4), "Set one or four RAWs a plane first");
        let mut steps = VecDeque::new();
        let mut restore = VecDeque::new();
        if shots != 1 {
            steps.push_back(Step::Shots(1));
            restore.push_back(Step::Shots(shots as u8));
        }
        steps.push_back(Step::Capture(at));
        // Point 7: with "manage power" on the host lights the lamp for the
        // frames and, asked to keep the power on, leaves it on: a lamp found
        // off goes off again (after the shots, as any restore step).
        if s.host
            .power
            .as_ref()
            .is_some_and(|p| p.available && p.manage_stack && p.light.on == Some(false))
        {
            restore.push_back(Step::Power(strehl_capture::power::Outlet::Light, false));
        }
        self.wanted = false;
        self.stage = Stage::Running {
            steps,
            restore,
            sent: None,
            run: None,
            failure: None,
            light_since,
        };
        Ok(())
    }

    /// Advances on a fresh state: sends the next command when the last
    /// shows done (`send`'s error ends the check; the camera is still put
    /// back). Returns a run folder the caller marks as a test run.
    pub fn poll(
        &mut self,
        s: &Snapshot,
        now: Instant,
        send: &mut dyn FnMut(Command) -> anyhow::Result<String>,
    ) -> Option<PathBuf> {
        let mut mark = None;
        let stage = std::mem::take(&mut self.stage);
        self.stage = match stage {
            Stage::Running {
                mut steps,
                mut restore,
                mut sent,
                mut run,
                mut failure,
                light_since,
            } => {
                // The frames' run: its folder once known to be the check's
                // (lane g1: never another run).
                let sight = run.as_mut().map(|r| {
                    let known = r.folder().is_some();
                    let sight = r.observe(s);
                    if !known {
                        mark = r.folder().map(Path::to_owned);
                    }
                    sight
                });
                let current = if failure.is_none() {
                    steps.front().cloned()
                } else {
                    None
                }
                .or_else(|| restore.front().cloned());
                let folder = run.as_ref().and_then(|r| r.folder().map(Path::to_owned));
                match current {
                    None => match (failure, folder, run) {
                        (Some(f), folder, run) => {
                            if let (Some(folder), Some(r)) = (folder, run) {
                                own_run::remove(&folder, Some(&r.asked));
                            }
                            Stage::Failed(f)
                        }
                        (None, Some(folder), Some(r)) => {
                            let worker = folder.clone();
                            let check = r.asked.clone();
                            Stage::Measuring {
                                folder,
                                asked: r.asked,
                                task: crate::jobs::spawn_task("strehl-lamp-check", move |stop| {
                                    measure(&worker, &check, &stop)
                                }),
                                light_since,
                                deadline: now + super::measure::reading_limit(FRAMES),
                            }
                        }
                        (None, _, _) => {
                            Stage::Failed("The lamp check's frames did not reach this PC".into())
                        }
                    },
                    Some(step) => {
                        let in_restore = failure.is_some() || steps.is_empty();
                        if let Some(at) = sent {
                            let capture = matches!(step, Step::Capture(_)) && !in_restore;
                            let ended = match &sight {
                                Some(Sight::Lost(why) | Sight::Ended(why)) if capture => {
                                    Some(why.clone())
                                }
                                _ => None,
                            };
                            if step.done(s, sight.as_ref().filter(|_| capture)) {
                                if in_restore {
                                    restore.pop_front();
                                } else {
                                    steps.pop_front();
                                }
                                sent = None;
                            } else if ended.is_some() || now.duration_since(at) > STEP_TIMEOUT {
                                if in_restore {
                                    self.stage = Stage::Failed(format!(
                                        "One RAW a plane may still be set: the camera did not take {step:?} in time; set the shots before a stack"
                                    ));
                                    return mark;
                                }
                                failure.get_or_insert_with(|| match &ended {
                                    Some(why) => {
                                        format!("The lamp check's frames did not finish: {why}")
                                    }
                                    None => format!("The camera did not take {step:?} in time"),
                                });
                                sent = None;
                            }
                        } else if !s.host.busy && !s.pending && s.host.editable && s.fresh() {
                            let asked = step.asked(s).filter(|_| !in_restore);
                            match send(step.command(s)) {
                                Ok(request) => {
                                    sent = Some(now);
                                    if let Some(asked) = asked {
                                        run = Some(OwnRun::sent(s, asked, request, now));
                                    }
                                }
                                Err(e) if in_restore => {
                                    self.stage = Stage::Failed(format!(
                                        "One RAW a plane may still be set ({e:#}); set the shots before a stack"
                                    ));
                                    return mark;
                                }
                                Err(e) => {
                                    failure.get_or_insert(format!("{e:#}"));
                                }
                            }
                        }
                        Stage::Running {
                            steps,
                            restore,
                            sent,
                            run,
                            failure,
                            light_since,
                        }
                    }
                }
            }
            Stage::Measuring {
                folder,
                asked,
                task,
                deadline,
                ..
            } if now > deadline => {
                task.cancel();
                own_run::remove(&folder, Some(&asked));
                Stage::Failed(format!(
                    "The lamp check's reading took longer than {} s and was stopped",
                    super::measure::reading_limit(FRAMES).as_secs()
                ))
            }
            Stage::Measuring {
                folder,
                asked,
                task,
                light_since,
                deadline,
            } => match task.receiver.try_recv() {
                Ok(result) => {
                    own_run::remove(&folder, Some(&asked));
                    match result {
                        Ok(report) => {
                            self.last = Some(LampResult {
                                steadiness: report.steadiness,
                                at: now,
                                unix: SystemTime::now()
                                    .duration_since(SystemTime::UNIX_EPOCH)
                                    .map_or(0, |d| d.as_secs()),
                                light_since,
                            });
                            Stage::Idle
                        }
                        Err(e) => Stage::Failed(format!("The lamp check could not be read: {e}")),
                    }
                }
                Err(std::sync::mpsc::TryRecvError::Empty) => Stage::Measuring {
                    folder,
                    asked,
                    task,
                    light_since,
                    deadline,
                },
                Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                    own_run::remove(&folder, Some(&asked));
                    Stage::Failed("The lamp check stopped".into())
                }
            },
            other => other,
        };
        mark
    }

    /// Cancel (C1 second rework, point 6). While the frames are taken the
    /// host is told to stop and the camera's shots are put back (the steps
    /// that do so run as after any failure); while they are read, the
    /// reading stops and the check ends at once.
    pub fn cancel(
        &mut self,
        s: &Snapshot,
        send: &mut dyn FnMut(Command) -> anyhow::Result<String>,
    ) -> anyhow::Result<()> {
        match &mut self.stage {
            Stage::Running {
                steps,
                sent,
                failure,
                ..
            } => {
                let capturing = sent.is_some()
                    && failure.is_none()
                    && matches!(steps.front(), Some(Step::Capture(_)));
                if capturing && s.host.phase.active() {
                    send(Command::Stop {})?;
                }
                failure.get_or_insert_with(|| "The lamp check was cancelled".into());
                *sent = None;
                Ok(())
            }
            Stage::Measuring { .. } => {
                if let Stage::Measuring {
                    folder,
                    asked,
                    task,
                    ..
                } = std::mem::take(&mut self.stage)
                {
                    task.cancel();
                    own_run::remove(&folder, Some(&asked));
                }
                self.stage = Stage::Failed("The lamp check was cancelled".into());
                Ok(())
            }
            _ => anyhow::bail!("The lamp is not being checked"),
        }
    }

    /// The plan column's line.
    pub fn line(&self, now: Instant, state: State) -> Option<String> {
        match &self.stage {
            Stage::Running {
                failure: Some(f), ..
            } => {
                return Some(format!("Putting the camera back after: {f}"));
            }
            Stage::Running { steps, .. } if steps.is_empty() => {
                return Some("Putting one RAW a plane back…".into());
            }
            Stage::Running { .. } => {
                return Some(format!(
                    "Checking the lamp: {FRAMES} identical frames where the lens stands…"
                ));
            }
            Stage::Measuring { .. } => return Some("Reading the lamp's frames…".into()),
            Stage::Failed(why) => return Some(why.clone()),
            Stage::Idle => {}
        }
        let r = self.last.as_ref()?;
        let minutes = now.duration_since(r.at).as_secs() / 60;
        let ago = match minutes {
            0 => "just now".to_owned(),
            m => format!("{m} min ago"),
        };
        let pct = |x: f64| format!("{:.2} %", 100.0 * x);
        Some(match state {
            State::Steady => format!(
                "Lamp steady to {} rms over {} frames, largest step {} (checked {ago})",
                pct(r.steadiness.rms),
                r.steadiness.frames,
                pct(r.steadiness.largest_step)
            ),
            State::NotSteady => format!(
                "The lamp is not steady: {} rms over {} frames, largest step {} (checked {ago}). Wait a few minutes and measure again",
                pct(r.steadiness.rms),
                r.steadiness.frames,
                pct(r.steadiness.largest_step)
            ),
            State::Switched => format!(
                "The lamp was switched after its check ({ago}): check it again before a stack whose level matters. {DARK_FRAMES_BY_HAND}"
            ),
            State::Unchecked => return None,
        })
    }

    /// The pre-flight strip's lamp chip, once a check has been made: a
    /// warning when the lamp is not steady or was switched since, its line
    /// on hover (the label is one word: the strip is full); it never blocks
    /// Start.
    pub fn chip(&self, now: Instant, state: State) -> Option<StripChip> {
        let line = self.line(now, state);
        let (label, mark) = match state {
            State::Unchecked => return None,
            State::Steady => ("Lamp", Mark::Ok),
            State::NotSteady => ("Lamp", Mark::Warn),
            State::Switched => ("Lamp", Mark::Warn),
        };
        Some(StripChip {
            label,
            mark,
            sentence: line,
            fix: (state != State::Steady && !self.running()).then_some(Fix::CheckLamp),
        })
    }

    /// `capture.tools.lamp_check` for the control interface.
    pub fn public(&self, now: Instant, state: State) -> Value {
        json!({
            "stage": self.stage_name(),
            "state": match state {
                State::Unchecked => "unchecked",
                State::Steady => "steady",
                State::NotSteady => "not_steady",
                State::Switched => "switched",
            },
            "line": self.line(now, state),
            "result": self.last.as_ref().map(|r| json!({"steadiness": r.steadiness, "unix": r.unix})),
            "setting": self.setting,
        })
    }
}

/// A check's result for the station's fixtures (`plan+lamp`): twenty
/// frames alternating `rms` either side of their level.
pub(crate) fn fixture_result(rms: f64) -> LampResult {
    let levels: Vec<f64> = (0..FRAMES)
        .map(|i| 1000.0 * (1.0 + if i % 2 == 0 { rms } else { -rms }))
        .collect();
    LampResult {
        steadiness: lamp_check_cmd::steadiness(&levels).expect("twenty positive levels"),
        at: Instant::now(),
        unix: 0,
        light_since: None,
    }
}

/// For dark frames taken by hand (C5 step 2).
pub(crate) const DARK_FRAMES_BY_HAND: &str =
    "For dark frames by hand, a lens cap leaves the lamp as it is.";

/// Waits for the run's frames to be on this PC (durable), then reads them;
/// only the check's own run (lane g1: what was asked, by its manifest).
fn measure(
    run: &Path,
    asked: &Asked,
    stop: &std::sync::atomic::AtomicBool,
) -> anyhow::Result<LampReport> {
    let started = Instant::now();
    loop {
        let durable = strehl_cli::pixel_shift_cmd::all_groups(run)
            .map(|g| g.iter().filter(|g| g.complete).count())
            .unwrap_or(0);
        if durable >= FRAMES {
            break;
        }
        anyhow::ensure!(
            started.elapsed() < ARRIVAL_WAIT,
            "{durable} of the lamp check's {FRAMES} frames reached this PC"
        );
        anyhow::ensure!(!stop.load(std::sync::atomic::Ordering::Relaxed), "stopped");
        std::thread::sleep(Duration::from_millis(500));
    }
    anyhow::ensure!(
        asked.judge(run) == Judgement::Mine,
        "{} is not the lamp check's run; nothing was read or deleted",
        run.display()
    );
    lamp_check_cmd::measure_folder(run, Some(FRAMES), 4)
}

#[cfg(test)]
#[path = "capture-lamp-tests.rs"]
mod tests;

//! Guide frames (N3, N4): single stopped-down frames across the stack's
//! range, taken just before the stack and again just after it, kept in the
//! stack's folder as `guide/` with `guide.json` (schema `strehl-guide-v1`).
//! A frame at f/22 is in focus over many planes, so a few of them show the
//! whole subject sharp at coarse scales: the engine can register every plane
//! against them (an anchor with no chain) and take the picture's coarse
//! tone from them. The two sweeps also measure how far the subject walked
//! during the capture.
//!
//! The owner's Start runs the "before" sweep (one shot, f/22, the shutter
//! that keeps the exposure, a survey-kind run so no desktop lists or follows
//! it), puts the camera's shots, aperture and shutter back, then starts the
//! stack. With "power the rig down" on, the stack is started with the power
//! kept on; the "after" sweep follows the stack and the rig is powered down
//! after it. A failure before the stack starts it not at all; a failure after
//! keeps what the first sweep took.
use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

use serde_json::json;
use strehl_capture::power::Outlet;
use strehl_capture::session::{Command, PositionsKind};

use super::focus_offsets::FocusOffsetSetting;
use super::own_run::{self, Asked, OwnRun, Sight};
use super::proof_picture::{self, Settings};
use crate::capture_client::{Snapshot, host::HostPhase};

/// The folder inside a stack, and its index.
pub(crate) const GUIDE_DIR: &str = "guide";
pub(crate) const GUIDE_INDEX: &str = "guide.json";
/// A guide frame every this many plan steps: at f/22 the 2026-11-28 trial
/// found a frame sharp about 600 focus units either side on the owner's
/// lens; at its step of 14 this spacing is 504 units (DERIVED there; other
/// lenses and steps scale with the step).
const SPACING_STEPS: u32 = 36;
const MAX_FRAMES: usize = 12;
/// Each step's limit; a sweep's capture gets this per frame on top.
const STEP_TIMEOUT: Duration = Duration::from_secs(120);

/// Before or after the stack.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum When {
    Before,
    After,
}
impl When {
    fn name(self) -> &'static str {
        match self {
            Self::Before => "before",
            Self::After => "after",
        }
    }
}

/// Where the guide frames are taken: evenly across the marked range, no
/// further apart than [`SPACING_STEPS`] steps, ends included.
pub(crate) fn positions(start: u16, end: u16, step: u16) -> Vec<u16> {
    let (lo, hi) = (start.min(end), start.max(end));
    let spacing = (u32::from(step.max(1)) * SPACING_STEPS).max(1);
    let span = u32::from(hi - lo);
    let gaps = span.div_ceil(spacing).max(1) as usize;
    let n = (gaps + 1).min(MAX_FRAMES);
    if span == 0 {
        return vec![lo];
    }
    (0..n)
        .map(|i| lo + ((span as u64 * i as u64 + (n as u64 - 1) / 2) / (n as u64 - 1)) as u16)
        .collect()
}

/// One step of a sweep: a command and what the host shows once it took.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Step {
    Shots(u64),
    Aperture(u64),
    Exposure { iso: u64, shutter: u64 },
    Sweep(Vec<u16>),
    Power(Outlet, bool),
}

impl Step {
    pub(crate) fn command(&self) -> Command {
        match self {
            Self::Shots(shots) => Command::PixelShift {
                shots: *shots as u8,
            },
            Self::Aperture(f_number) => Command::Aperture {
                f_number: *f_number,
            },
            Self::Exposure { iso, shutter } => Command::Exposure {
                iso: *iso,
                shutter: *shutter,
            },
            Self::Sweep(positions) => Command::CapturePositions {
                positions: positions.clone(),
                keep_power_on: true,
                kind: PositionsKind::Survey,
                shutters: None,
            },
            Self::Power(device, on) => Command::Power {
                device: *device,
                on: *on,
            },
        }
    }
    fn done(&self, s: &Snapshot, sight: Option<&Sight>) -> bool {
        let host = &s.host;
        let e = host.exposure.as_ref();
        let idle = !host.busy && !s.pending;
        match self {
            Self::Shots(n) => idle && host.editable && host.shots() == *n,
            Self::Aperture(f) => idle && host.editable && e.and_then(|e| e.f_number) == Some(*f),
            Self::Exposure { iso, shutter } => {
                idle && host.editable
                    && e.and_then(|e| e.iso) == Some(*iso)
                    && e.and_then(|e| e.shutter) == Some(*shutter)
            }
            Self::Sweep(_) => idle && sight == Some(&Sight::Complete),
            Self::Power(device, on) => {
                let power = host.power.as_ref();
                let outlet = power.map(|p| match device {
                    Outlet::Camera => &p.camera,
                    Outlet::Light => &p.light,
                });
                idle && outlet.and_then(|o| o.on) == Some(*on)
            }
        }
    }
}

/// What a sweep sets, what it puts back, and where it takes its frames.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct GuidePlan {
    pub guide: Settings,
    pub restore: Settings,
    pub under_stops: f64,
    /// The stack's planes the frames match (the plan's focus units).
    pub positions: Vec<u16>,
    /// The rig is powered down after the stack ("power the rig down" on):
    /// the stack keeps it on and the after sweep powers it down.
    pub power_down: bool,
    /// V5: lens units from a plane's position at the stack's aperture to
    /// the same plane at the guide frames' (0 when off or unknown).
    pub focus_offset: f64,
}

impl GuidePlan {
    /// With V5's offset from the stack's aperture to the frames'.
    pub fn with_focus_offset(self, offsets: &FocusOffsetSetting, lens: Option<&str>) -> Self {
        let units = offsets.between(lens, Some(self.restore.f_number), Some(self.guide.f_number));
        Self {
            focus_offset: units,
            ..self
        }
    }
    /// Where the lens is sent for each frame: the plane moved by the offset.
    pub fn lens_positions(&self) -> Vec<u16> {
        self.positions
            .iter()
            .map(|&p| super::focus_offsets::shift(p, self.focus_offset))
            .collect()
    }
}

/// The guide plan from the camera's state, its lists and the marked plan.
pub(crate) fn plan(s: &Snapshot) -> anyhow::Result<GuidePlan> {
    let host = &s.host;
    anyhow::ensure!(
        host.capabilities.aperture && host.capabilities.survey_kind,
        "The camera host cannot take guide frames: update it"
    );
    anyhow::ensure!(host.bounds_set(), "Mark both focus bounds first");
    let proof = proof_picture::plan(s)?;
    let (start, end) = host.plan_bounds();
    let step = host.plan.as_ref().map_or(1, |p| p.step);
    let power_down = host.power.as_ref().is_some_and(|p| p.manage_stack);
    anyhow::ensure!(
        !power_down || host.capabilities.start_keep_power,
        "Guide frames after the stack need the rig left on: update the camera host or turn \"power the rig down\" off"
    );
    Ok(GuidePlan {
        guide: proof.proof,
        restore: proof.restore,
        under_stops: proof.under_stops,
        positions: positions(start, end, step),
        power_down,
        focus_offset: 0.0,
    })
}

/// A sweep's camera sequence: the settings, the frames, the settings back.
#[derive(Debug)]
pub(crate) struct Sweep {
    steps: VecDeque<Step>,
    restore: VecDeque<Step>,
    sent: Option<Instant>,
    /// The sweep's run, once sent (its folder once known to be it).
    run: Option<OwnRun>,
    failure: Option<String>,
    frames: usize,
    /// RAWs a plane the sweep sets (one).
    shots: u64,
}

enum SweepPoll {
    Running,
    /// The run's folder (none for a sequence that takes no frames).
    Done(Option<PathBuf>),
    Failed(String),
    /// The settings may not be back.
    Stuck(String),
}

impl Sweep {
    /// Only the rig's power down: a stack kept on for a second sweep that
    /// will not be taken.
    fn power_down() -> Self {
        Self {
            steps: VecDeque::new(),
            restore: VecDeque::from([
                Step::Power(Outlet::Light, false),
                Step::Power(Outlet::Camera, false),
            ]),
            sent: None,
            run: None,
            failure: None,
            frames: 0,
            shots: 1,
        }
    }

    fn new(plan: &GuidePlan, power_down: bool) -> Self {
        let (g, r) = (plan.guide, plan.restore);
        let mut steps = VecDeque::new();
        let mut restore = VecDeque::new();
        if r.shots != g.shots {
            steps.push_back(Step::Shots(g.shots));
        }
        if r.f_number != g.f_number {
            steps.push_back(Step::Aperture(g.f_number));
        }
        if r.shutter != g.shutter || r.iso != g.iso {
            steps.push_back(Step::Exposure {
                iso: g.iso,
                shutter: g.shutter,
            });
        }
        steps.push_back(Step::Sweep(plan.lens_positions()));
        // Back in reverse: the shutter before the aperture keeps the
        // camera's own checks satisfied at every step.
        if r.shutter != g.shutter || r.iso != g.iso {
            restore.push_back(Step::Exposure {
                iso: r.iso,
                shutter: r.shutter,
            });
        }
        if r.f_number != g.f_number {
            restore.push_back(Step::Aperture(r.f_number));
        }
        if r.shots != g.shots {
            restore.push_back(Step::Shots(r.shots));
        }
        if power_down {
            restore.push_back(Step::Power(Outlet::Light, false));
            restore.push_back(Step::Power(Outlet::Camera, false));
        }
        Self {
            steps,
            restore,
            sent: None,
            run: None,
            failure: None,
            frames: plan.positions.len(),
            shots: g.shots,
        }
    }

    fn poll(
        &mut self,
        s: &Snapshot,
        now: Instant,
        send: &mut dyn FnMut(Command) -> anyhow::Result<String>,
        mark: &mut Option<PathBuf>,
    ) -> SweepPoll {
        // The run's folder, as soon as it is written and known to be the
        // sweep's (lane g1: never another run).
        let sight = self.run.as_mut().map(|r| {
            let known = r.folder().is_some();
            let sight = r.observe(s);
            if !known && let Some(f) = r.folder() {
                *mark = Some(f.to_owned());
            }
            sight
        });
        let folder = self
            .run
            .as_ref()
            .and_then(|r| r.folder().map(Path::to_owned));
        let current = if self.failure.is_none() {
            self.steps.front().cloned()
        } else {
            None
        }
        .or_else(|| self.restore.front().cloned());
        let Some(step) = current else {
            return match (self.failure.take(), folder) {
                (Some(f), folder) => {
                    if let (Some(run), Some(r)) = (folder, &self.run) {
                        own_run::remove(&run, Some(&r.asked));
                    }
                    SweepPoll::Failed(f)
                }
                (None, Some(run)) => SweepPoll::Done(Some(run)),
                (None, None) if self.frames == 0 => SweepPoll::Done(None),
                (None, None) => SweepPoll::Failed("the guide frames did not reach this PC".into()),
            };
        };
        let in_restore = self.failure.is_some() || self.steps.is_empty();
        let sweep = matches!(step, Step::Sweep(_)) && !in_restore;
        let lost = match &sight {
            Some(Sight::Lost(why) | Sight::Ended(why)) if sweep => Some(why.clone()),
            _ => None,
        };
        let limit = if matches!(step, Step::Sweep(_)) {
            STEP_TIMEOUT + Duration::from_secs(60) * self.frames as u32
        } else {
            STEP_TIMEOUT
        };
        if let Some(at) = self.sent {
            if step.done(s, sight.as_ref().filter(|_| sweep)) {
                if in_restore {
                    self.restore.pop_front();
                } else {
                    self.steps.pop_front();
                }
                self.sent = None;
            } else if now.duration_since(at) > limit || lost.is_some() {
                let why = match (&step, lost) {
                    (Step::Sweep(_), _) if s.host.phase == HostPhase::Stopped => {
                        "the guide frames were stopped".to_string()
                    }
                    (_, Some(why)) => format!("the guide frames did not arrive: {why}"),
                    _ => format!("the camera did not take {:?} in time", step.command()),
                };
                if in_restore {
                    return SweepPoll::Stuck(format!(
                        "The camera's settings may not be back: {why}"
                    ));
                }
                self.failure.get_or_insert(why);
                self.sent = None;
            }
        } else if !s.host.busy
            && !s.pending
            && s.fresh()
            && (s.host.editable || matches!(step, Step::Power(..)))
        {
            match send(step.command()) {
                Ok(request) => {
                    self.sent = Some(now);
                    if let (true, Step::Sweep(positions)) = (sweep, &step) {
                        let asked =
                            Asked::new(own_run::SURVEY, Some(positions.clone()), Some(self.shots));
                        self.run = Some(OwnRun::sent(s, asked, request, now));
                    }
                }
                Err(e) if in_restore => {
                    return SweepPoll::Stuck(format!(
                        "The camera's settings may not be back: {e:#}"
                    ));
                }
                Err(e) => {
                    self.failure.get_or_insert(format!("{e:#}"));
                }
            }
        }
        SweepPoll::Running
    }
}

/// The guide frames' stages around one stack, advanced once a frame.
#[derive(Default)]
pub(crate) enum GuideFrames {
    #[default]
    Idle,
    /// The sweep before the stack; the stack starts after it.
    Before {
        plan: GuidePlan,
        sweep: Sweep,
    },
    /// The stack: started (its sequence) once the host is ready; the first
    /// sweep moved into its folder as soon as that is known.
    Stack {
        plan: GuidePlan,
        before: PathBuf,
        /// The stack's run, once Start was sent (its folder once known to be
        /// the stack this Start began).
        run: Option<OwnRun>,
        moved: bool,
        move_error: Option<String>,
        sent: Option<Instant>,
    },
    /// The sweep after the stack (or only the rig's power down, when the
    /// stack did not complete); `line` is said when it ends.
    After {
        plan: GuidePlan,
        sweep: Sweep,
        folder: Option<PathBuf>,
        move_error: Option<String>,
    },
    Done(String),
    Failed(String),
}

impl GuideFrames {
    pub fn running(&self) -> bool {
        matches!(
            self,
            Self::Before { .. } | Self::Stack { .. } | Self::After { .. }
        )
    }
    pub fn stage(&self) -> &'static str {
        match self {
            Self::Idle => "idle",
            Self::Before { .. } => "before",
            Self::Stack { .. } => "stack",
            Self::After { .. } => "after",
            Self::Done(_) => "done",
            Self::Failed(_) => "failed",
        }
    }
    /// The plan column's line.
    pub fn line(&self) -> Option<String> {
        match self {
            Self::Idle => None,
            Self::Before { plan, .. } => Some(format!(
                "Guide frames before the stack · {} at f/{}{}",
                plan.positions.len(),
                plan.guide.f_number as f64 / 100.0,
                under(plan)
            )),
            Self::Stack { .. } => Some("Guide frames taken; the stack follows".into()),
            Self::After { folder: None, .. } => Some("Powering the rig down…".into()),
            Self::After { plan, .. } => Some(format!(
                "Guide frames after the stack · {} at f/{}",
                plan.positions.len(),
                plan.guide.f_number as f64 / 100.0
            )),
            Self::Done(line) | Self::Failed(line) => Some(line.clone()),
        }
    }

    /// Starts the first sweep; the stack follows it.
    pub fn start(plan: GuidePlan) -> Self {
        let sweep = Sweep::new(&plan, false);
        Self::Before { plan, sweep }
    }

    /// Advances on a fresh state, sending at most one command. Returns a run
    /// folder the caller must keep out of the lists (a sweep's survey run).
    pub fn poll(
        &mut self,
        s: &Snapshot,
        now: Instant,
        send: &mut dyn FnMut(Command) -> anyhow::Result<String>,
    ) -> Option<PathBuf> {
        let mut mark = None;
        let state = std::mem::take(self);
        *self = match state {
            Self::Before { plan, mut sweep } => match sweep.poll(s, now, send, &mut mark) {
                SweepPoll::Running => Self::Before { plan, sweep },
                SweepPoll::Done(Some(before)) => Self::Stack {
                    plan,
                    before,
                    run: None,
                    moved: false,
                    move_error: None,
                    sent: None,
                },
                SweepPoll::Done(None) => Self::Failed(
                    "Guide frames failed (no frames); the stack was not started".into(),
                ),
                SweepPoll::Failed(why) => Self::Failed(format!(
                    "Guide frames failed ({why}); the stack was not started"
                )),
                SweepPoll::Stuck(why) => Self::Failed(format!("{why}; the stack was not started")),
            },
            Self::Stack {
                plan,
                before,
                run,
                moved,
                move_error,
                sent,
            } => Self::poll_stack(s, now, send, plan, before, run, moved, move_error, sent),
            Self::After {
                plan,
                mut sweep,
                folder,
                move_error,
            } => match sweep.poll(s, now, send, &mut mark) {
                SweepPoll::Running => Self::After {
                    plan,
                    sweep,
                    folder,
                    move_error,
                },
                SweepPoll::Done(after) => {
                    let kept = match (&after, &folder) {
                        (Some(run), Some(stack)) => collect(run, stack, When::After, &plan)
                            .map(|()| true)
                            .map_err(|e| format!("{e:#}")),
                        _ => Ok(false),
                    };
                    match (kept, move_error, &folder) {
                        (Ok(true), None, Some(stack)) => Self::Done(format!(
                            "Guide frames before and after the stack · {} each, in {}",
                            plan.positions.len(),
                            crate::display_path::display_path(&stack.join(GUIDE_DIR))
                        )),
                        (Ok(_), None, _) => Self::Done(
                            "Guide frames before the stack only (the stack did not complete)"
                                .into(),
                        ),
                        (Ok(_), Some(e), _) => Self::Failed(format!(
                            "Guide frames before the stack were not kept: {e}"
                        )),
                        (Err(e), _, _) => {
                            Self::Failed(format!("Guide frames after the stack were not kept: {e}"))
                        }
                    }
                }
                SweepPoll::Failed(why) => Self::Failed(format!(
                    "Guide frames after the stack failed ({why}); those before are kept"
                )),
                SweepPoll::Stuck(why) => Self::Failed(why),
            },
            other => other,
        };
        mark
    }

    #[allow(clippy::too_many_arguments)]
    fn poll_stack(
        s: &Snapshot,
        now: Instant,
        send: &mut dyn FnMut(Command) -> anyhow::Result<String>,
        plan: GuidePlan,
        before: PathBuf,
        mut run: Option<OwnRun>,
        mut moved: bool,
        mut move_error: Option<String>,
        mut sent: Option<Instant>,
    ) -> Self {
        let mut sight = None;
        match &mut run {
            None => {
                if s.fresh() && !s.pending && !s.host.busy && s.host.editable {
                    match send(Command::Start {
                        keep_power_on: plan.power_down,
                    }) {
                        Ok(request) => {
                            // Lane g1: the guide frames go only into the
                            // stack this Start began.
                            let asked = Asked::new(own_run::STACK, None, None);
                            run = Some(OwnRun::sent(s, asked, request, now));
                            sent = Some(now);
                        }
                        Err(e) => {
                            return Self::Failed(format!(
                                "The stack did not start after the guide frames: {e:#}"
                            ));
                        }
                    }
                }
            }
            Some(r) => match r.observe(s) {
                Sight::Lost(why) => {
                    return Self::Failed(format!(
                        "The stack did not start after the guide frames: {why}"
                    ));
                }
                Sight::Waiting if sent.is_some_and(|t| now.duration_since(t) > STEP_TIMEOUT) => {
                    return Self::Failed("The stack did not start after the guide frames".into());
                }
                other => sight = Some(other),
            },
        }
        let folder = run.as_ref().and_then(|r| r.folder().map(Path::to_owned));
        if let (false, Some(stack)) = (moved, &folder) {
            // Once, whatever the outcome: the stack matters more, and a
            // failure is said when the stack ends.
            moved = true;
            if let Err(e) = collect(&before, stack, When::Before, &plan) {
                move_error = Some(format!("{e:#}"));
            }
        }
        let ended = matches!(sight, Some(Sight::Complete | Sight::Ended(_)));
        if !ended {
            return Self::Stack {
                plan,
                before,
                run,
                moved,
                move_error,
                sent,
            };
        }
        if sight == Some(Sight::Complete) && s.host.connected && folder.is_some() {
            let sweep = Sweep::new(&plan, plan.power_down);
            return Self::After {
                plan,
                sweep,
                folder,
                move_error,
            };
        }
        // Stopped or faulted, or the camera went: no second sweep. A stack
        // that kept the rig on for it still powers it down.
        if plan.power_down && s.host.connected {
            return Self::After {
                plan,
                sweep: Sweep::power_down(),
                folder: None,
                move_error,
            };
        }
        match move_error {
            Some(e) => Self::Failed(format!("Guide frames before the stack were not kept: {e}")),
            None => {
                Self::Done("Guide frames before the stack only (the stack did not complete)".into())
            }
        }
    }
}

fn under(plan: &GuidePlan) -> String {
    let mut text = if plan.under_stops >= 0.3 {
        format!(" · {:.1} stops darker than the stack", plan.under_stops)
    } else {
        String::new()
    };
    if plan.focus_offset.abs() >= 0.5 {
        text += &format!(" · focus {:+.0} units for the aperture", plan.focus_offset);
    }
    text
}

/// Moves a sweep's frames from its survey run into `stack/guide/`, named by
/// sweep and position, lists them in `guide.json`, keeps the run's journal
/// beside them and deletes the run's folder.
pub(crate) fn collect(
    run: &Path,
    stack: &Path,
    when: When,
    plan: &GuidePlan,
) -> anyhow::Result<()> {
    anyhow::ensure!(
        !own_run::is_stack(run),
        "{} is a stack, not the guide frames' run: nothing was moved",
        run.display()
    );
    let mut files: Vec<PathBuf> = std::fs::read_dir(run)?
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| {
            p.file_name()
                .and_then(|n| n.to_str())
                .is_some_and(|n| n.starts_with("frame-"))
        })
        .collect();
    files.sort();
    // A survey is never retaken: one file per position, in capture order.
    anyhow::ensure!(
        files.len() == plan.positions.len(),
        "{} guide frames for {} positions",
        files.len(),
        plan.positions.len()
    );
    let guide = stack.join(GUIDE_DIR);
    std::fs::create_dir_all(&guide)?;
    let index_path = guide.join(GUIDE_INDEX);
    let mut index: serde_json::Value = match std::fs::read(&index_path) {
        Ok(bytes) => serde_json::from_slice(&bytes)?,
        Err(_) => json!({
            "schema": "strehl-guide-v1",
            "what": "Guide frames: single stopped-down RAWs of the same staging, taken just before and just after the stack, for alignment anchors (N3) and coarse-band tone (N4). `position` is the stack's plane each frame matches, in the stack's lens focus units; `lens_position` is where the lens was sent, the plane moved by `focus_offset_units` because best focus moves as the lens stops down (V5).",
            "frames": [],
        }),
    };
    let shutter = strehl_capture::timing::shutter_seconds(plan.guide.shutter);
    let lens_positions = plan.lens_positions();
    for ((src, position), lens_position) in files.iter().zip(&plan.positions).zip(&lens_positions) {
        let name = src.file_name().and_then(|n| n.to_str()).unwrap_or_default();
        let suffix = name.find('.').map_or("", |i| &name[i..]);
        let target = guide.join(format!("{}-{position}{suffix}", when.name()));
        let saved_unix_ms = std::fs::metadata(src)
            .and_then(|m| m.modified())
            .ok()
            .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
            .map(|d| d.as_millis() as u64);
        std::fs::rename(src, &target)?;
        index["frames"]
            .as_array_mut()
            .ok_or_else(|| anyhow::anyhow!("guide.json has no frame list"))?
            .push(json!({
                "file": target.file_name().and_then(|n| n.to_str()),
                "position": position,
                "lens_position": lens_position,
                "focus_offset_units": plan.focus_offset,
                "stack_f_number": plan.restore.f_number as f64 / 100.0,
                "when": when.name(),
                "f_number": plan.guide.f_number as f64 / 100.0,
                "iso": plan.guide.iso,
                "shutter_s": shutter,
                "source": name,
                "saved_unix_ms": saved_unix_ms,
            }));
    }
    std::fs::write(&index_path, serde_json::to_vec_pretty(&index)?)?;
    for extra in ["events.jsonl", "manifest.json", "transfer-receipts.jsonl"] {
        let from = run.join(extra);
        if from.exists() {
            std::fs::copy(&from, guide.join(format!("{}-{extra}", when.name())))?;
        }
    }
    // Lane g1: never a stack, whatever was handed in.
    anyhow::ensure!(
        own_run::remove(run, None),
        "the sweep's folder {} was not removed: it is not a survey's run",
        run.display()
    );
    Ok(())
}

#[cfg(test)]
#[path = "capture-guide-frames-tests.rs"]
mod tests;

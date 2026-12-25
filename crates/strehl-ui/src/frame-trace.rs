//! U63 smoothness harness: per-frame input-to-frame-out records for a
//! scripted scrub, zoom and pan, written as JSON for `scripts/check-smoothness.py`.
//!
//! Nothing here runs unless the launch names `--frame-trace` (with
//! `--input-script` and a screenshot destination). Unused, the app holds a
//! `None`; the target marks below cost one relaxed atomic load per call site;
//! the painter observer is not installed, so egui-wgpu takes no extra clock reads.
//!
//! The script's pointer and wheel events are made by this process and put into
//! egui's raw input (no operating-system pointer is touched). Each event has a
//! scheduled time on a fixed grid; the frame that consumes it may begin later
//! (the event waited for the frame, as an OS event waits for the next frame).
//!
//! "Frame out" is where a record's frame leaves this process: in a native window
//! the swapchain's `present()` returned; offscreen, the GPU finished the frame's
//! submission (there is no surface). In a native DX12 window the DXGI frame
//! statistics add `scanout_ms`, the vblank at which DXGI reports the present was
//! shown. Neither covers the OS input path before the event exists, the monitor's
//! own processing and pixel response, or detail tiles that arrive in later frames.
use eframe::{egui, egui_wgpu};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    path::PathBuf,
    sync::{
        Mutex, OnceLock,
        atomic::{AtomicBool, AtomicU64, Ordering},
    },
    time::{Duration, Instant},
};

/// Test-only per-frame delay (ms, 0 to 200) added inside `update` while a
/// trace runs, so the gate can be shown to fail. Read only under `--frame-trace`.
pub(crate) const DELAY_ENV: &str = "STREHL_FRAME_TRACE_DELAY_MS";
const MAX_RECORDS: usize = 100_000;
/// Frames recorded after the last phase so late paint and scanout reports land.
const DRAIN_FRAMES: u32 = 12;

static ACTIVE: AtomicBool = AtomicBool::new(false);
static FRAME: AtomicU64 = AtomicU64::new(0);
static EPOCH: OnceLock<Instant> = OnceLock::new();
static PAINTS: Mutex<Vec<Observation>> = Mutex::new(Vec::new());

pub(crate) fn active() -> bool {
    ACTIVE.load(Ordering::Relaxed)
}

fn epoch() -> Instant {
    *EPOCH.get_or_init(Instant::now)
}

/// Milliseconds since the trace's epoch.
pub(crate) fn ms(at: Instant) -> f64 {
    at.saturating_duration_since(epoch()).as_secs_f64() * 1000.0
}

#[derive(Clone, Copy, Debug, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Kind {
    Scrub,
    Zoom,
    Pan,
    /// Ctrl+Z, `steps` times: for a check of what the key takes back.
    Undo,
}

#[derive(Clone, Copy, Debug, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Target {
    /// The photograph or plane picture: wheel zoom and drag pan.
    Photo,
    /// The strip that scrubs planes under a moving pointer.
    Scrub,
}

impl Target {
    fn index(self) -> usize {
        self as usize
    }
    fn name(self) -> &'static str {
        match self {
            Self::Photo => "photo",
            Self::Scrub => "scrub",
        }
    }
}

fn targets_id() -> egui::Id {
    egui::Id::new("frame-trace-targets")
}

/// Report where a script target is drawn this frame (the largest wins).
/// Kept in the context's memory, so each workspace has its own.
pub(crate) fn mark_target(ctx: &egui::Context, target: Target, rect: egui::Rect) {
    if !active() || !rect.is_positive() {
        return;
    }
    ctx.data_mut(|data| {
        let targets = data.get_temp_mut_or_default::<[Option<egui::Rect>; 2]>(targets_id());
        let slot = &mut targets[target.index()];
        if slot.is_none_or(|old| old.area() < rect.area()) {
            *slot = Some(rect);
        }
    });
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct PhaseSpec {
    pub name: String,
    pub kind: Kind,
    #[serde(default)]
    pub target: Option<Target>,
    /// Events in the phase: pointer moves (scrub, pan) or wheel notches (zoom).
    pub steps: u32,
    #[serde(default)]
    pub interval_ms: Option<f64>,
    /// Scrub: sweeps across the strip (alternating direction). Default 2.
    #[serde(default)]
    pub passes: Option<u32>,
    /// Scrub: hold the button down along the way (a strip that scrubs by
    /// dragging) instead of hovering. Default false.
    #[serde(default)]
    pub press: bool,
    /// Zoom: points per wheel event; positive zooms in. Default 50.
    #[serde(default)]
    pub notch: Option<f32>,
    /// Zoom: how many of `steps` zoom back out at the end. Default steps / 2.
    #[serde(default)]
    pub out_steps: Option<u32>,
    /// Pan: path radius as a fraction of the target. Default 0.2.
    #[serde(default)]
    pub radius: Option<f32>,
    /// Zoom: the pointer's place in the target (0 to 1). Default the centre.
    #[serde(default)]
    pub at: Option<[f32; 2]>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Script {
    pub schema: u32,
    /// Quiet time after each phase's last event, still counted in that phase.
    #[serde(default = "default_settle")]
    pub settle_ms: f64,
    pub phases: Vec<PhaseSpec>,
}

fn default_settle() -> f64 {
    500.0
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Action {
    Move([f32; 2]),
    Press([f32; 2]),
    Release([f32; 2]),
    Wheel([f32; 2], f32),
    /// Ctrl+Z; the target only says that the photograph is there.
    Undo,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Step {
    pub at_ms: f64,
    pub phase: usize,
    pub target: Target,
    pub action: Action,
}

#[derive(Clone, Debug)]
pub(crate) struct Plan {
    pub steps: Vec<Step>,
    /// Each phase's `[start, end)` in ms after the script starts.
    pub windows: Vec<[f64; 2]>,
}

impl Plan {
    pub fn end_ms(&self) -> f64 {
        self.windows.last().map_or(0.0, |w| w[1])
    }
}

/// The script as a fixed schedule of events (pure; the tests read it).
pub(crate) fn expand(script: &Script) -> Result<Plan, String> {
    if script.schema != 1 {
        return Err("input script schema must be 1".into());
    }
    if script.phases.is_empty() || script.phases.len() > 32 {
        return Err("input script needs 1 to 32 phases".into());
    }
    if !(0.0..=10_000.0).contains(&script.settle_ms) {
        return Err("settle_ms must be 0 to 10000".into());
    }
    let mut steps = Vec::new();
    let mut windows = Vec::new();
    let mut start = 0.0;
    for (phase, spec) in script.phases.iter().enumerate() {
        if !(2..=5000).contains(&spec.steps) {
            return Err(format!("phase {}: steps must be 2 to 5000", spec.name));
        }
        let interval = spec.interval_ms.unwrap_or(match spec.kind {
            Kind::Zoom => 40.0,
            _ => 8.0,
        });
        if !(1.0..=1000.0).contains(&interval) {
            return Err(format!(
                "phase {}: interval_ms must be 1 to 1000",
                spec.name
            ));
        }
        let target = spec.target.unwrap_or(match spec.kind {
            Kind::Scrub => Target::Scrub,
            _ => Target::Photo,
        });
        let n = spec.steps as usize;
        let mut actions = Vec::with_capacity(n + 2);
        match spec.kind {
            Kind::Scrub => {
                let passes = spec.passes.unwrap_or(2).clamp(1, 64) as usize;
                for i in 0..n {
                    // Position along the whole scrub, folded into passes.
                    let t = i as f32 * passes as f32 / (n - 1).max(1) as f32;
                    let pass = (t.floor() as usize).min(passes - 1);
                    let f = (t - pass as f32).clamp(0.0, 1.0);
                    let f = if pass.is_multiple_of(2) { f } else { 1.0 - f };
                    actions.push(Action::Move([0.02 + 0.96 * f, 0.5]));
                    if spec.press && i == 0 {
                        actions.push(Action::Press([0.02, 0.5]));
                    }
                }
                if spec.press {
                    let end = if passes.is_multiple_of(2) { 0.02 } else { 0.98 };
                    actions.push(Action::Release([end, 0.5]));
                }
            }
            Kind::Zoom => {
                let at = spec.at.unwrap_or([0.5, 0.5]);
                if at.iter().any(|v| !(0.0..=1.0).contains(v)) {
                    return Err(format!("phase {}: at must be within 0..1", spec.name));
                }
                let notch = spec.notch.unwrap_or(50.0);
                if !notch.is_finite() || notch == 0.0 || notch.abs() > 2000.0 {
                    return Err(format!(
                        "phase {}: notch must be nonzero, within 2000",
                        spec.name
                    ));
                }
                let out = spec.out_steps.unwrap_or(spec.steps / 2) as usize;
                if out >= n {
                    return Err(format!(
                        "phase {}: out_steps must be below steps",
                        spec.name
                    ));
                }
                actions.push(Action::Move(at));
                for i in 0..n {
                    let sign = if i < n - out { 1.0 } else { -1.0 };
                    actions.push(Action::Wheel(at, sign * notch));
                }
            }
            Kind::Undo => actions.resize(n, Action::Undo),
            Kind::Pan => {
                let radius = spec.radius.unwrap_or(0.2);
                if !(0.0..=0.45).contains(&radius) {
                    return Err(format!("phase {}: radius must be 0 to 0.45", spec.name));
                }
                let centre = [0.5, 0.5];
                actions.push(Action::Move(centre));
                actions.push(Action::Press(centre));
                let mut last = centre;
                for i in 1..=n {
                    // A Lissajous loop that starts and ends at the centre.
                    let a = std::f32::consts::TAU * i as f32 / n as f32;
                    last = [
                        centre[0] + radius * a.sin(),
                        centre[1] + radius * 0.6 * (2.0 * a).sin(),
                    ];
                    actions.push(Action::Move(last));
                }
                actions.push(Action::Release(last));
            }
        }
        let count = actions.len();
        for (i, action) in actions.into_iter().enumerate() {
            steps.push(Step {
                at_ms: start + i as f64 * interval,
                phase,
                target,
                action,
            });
        }
        let end = start + (count - 1) as f64 * interval + script.settle_ms.max(interval);
        windows.push([start, end]);
        start = end;
    }
    Ok(Plan { steps, windows })
}

/// What the painter reports for one frame, in trace milliseconds.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct PaintTimes {
    pub start: f64,
    /// egui's texture deltas and vertex buffers written to the queue.
    pub uploaded: f64,
    /// Swapchain image acquired (window only; the vsync/back-pressure wait).
    pub acquired: Option<f64>,
    pub submitted: f64,
    /// `present()` returned (window only).
    pub presented: Option<f64>,
    /// The GPU finished this submission (offscreen only).
    pub gpu_done: Option<f64>,
    pub textures: u32,
    pub texture_bytes: u64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Observation {
    pub frame: u64,
    pub paint: PaintTimes,
    /// DXGI's present count right after this frame's present.
    pub present_count: Option<u32>,
    /// The newest DXGI frame statistics: (present count, vblank ms).
    pub shown: Option<(u32, f64)>,
}

/// Called by the painter (window) or the offscreen loop after a frame's paint.
pub(crate) fn observe(observation: Observation) {
    if active() {
        PAINTS
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .push(observation);
    }
}

#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Record {
    pub frame: u64,
    pub phase: Option<usize>,
    pub events: u32,
    /// Scheduled time of the oldest and newest scripted events this frame consumed.
    pub input_ms: Option<f64>,
    pub last_input_ms: Option<f64>,
    pub begin_ms: f64,
    /// Time inside `update` spent taking worker results (decodes, textures).
    pub poll_ms: f64,
    pub update_end_ms: Option<f64>,
    pub paint: Option<PaintTimes>,
    pub present_count: Option<u32>,
    pub scanout_ms: Option<f64>,
    pub photo: Option<PhotoState>,
}

/// What the photograph shows when a frame's layout ends. Its detail tiles are
/// uploaded on a worker, so `texture_bytes` does not tell when they arrive.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct PhotoState {
    /// Developed with the current edits, and sharp at the view's level.
    pub settled: bool,
    /// The part of the photograph in view: left, top, right, bottom, 0 to 1.
    pub view: Option<[f32; 4]>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum State {
    Waiting,
    Running,
    Draining(u32),
    Done,
}

pub(crate) struct FrameTrace {
    out: PathBuf,
    script: Value,
    plan: Plan,
    mode: &'static str,
    state: State,
    started_ms: f64,
    next: usize,
    missing: Vec<u32>,
    injected: Vec<u32>,
    records: Vec<Record>,
    by_present: BTreeMap<u32, usize>,
    delay: Duration,
    error: Option<String>,
}

impl FrameTrace {
    /// Read and check the script; arm the global sinks.
    pub fn open(
        script: &std::path::Path,
        out: PathBuf,
        mode: &'static str,
    ) -> Result<Self, String> {
        if out.try_exists().unwrap_or(true) {
            return Err(format!(
                "Frame trace {} already exists; choose a fresh path",
                out.display()
            ));
        }
        let text = std::fs::read_to_string(script)
            .map_err(|e| format!("Read input script {}: {e}", script.display()))?;
        let parsed: Script =
            serde_json::from_str(&text).map_err(|e| format!("Input script: {e}"))?;
        let plan = expand(&parsed)?;
        let delay = delay_from(std::env::var(DELAY_ENV).ok().as_deref())?;
        let value: Value = serde_json::from_str(&text).map_err(|e| e.to_string())?;
        Ok(Self::new(value, plan, out, mode, delay))
    }

    fn new(script: Value, plan: Plan, out: PathBuf, mode: &'static str, delay: Duration) -> Self {
        let _ = epoch();
        ACTIVE.store(true, Ordering::Relaxed);
        let phases = plan.windows.len();
        Self {
            out,
            script,
            plan,
            mode,
            state: State::Waiting,
            started_ms: 0.0,
            next: 0,
            missing: vec![0; phases],
            injected: vec![0; phases],
            records: Vec::new(),
            by_present: BTreeMap::new(),
            delay,
            error: None,
        }
    }

    pub fn mode(&self) -> &'static str {
        self.mode
    }

    pub fn done(&self) -> bool {
        self.state == State::Done
    }

    pub fn running(&self) -> bool {
        matches!(self.state, State::Running | State::Draining(_))
    }

    pub fn error(&self) -> Option<&str> {
        self.error.as_deref()
    }

    /// The workspace is ready: start the schedule now.
    pub fn arm(&mut self) {
        if self.state == State::Waiting {
            self.state = State::Running;
            self.started_ms = ms(Instant::now());
        }
    }

    /// Frame start (raw input hook): join earlier paints, then inject due events.
    pub fn begin_frame(&mut self, ctx: &egui::Context, raw: &mut egui::RawInput) {
        let now = Instant::now();
        let frame = ctx.cumulative_frame_nr();
        let targets = ctx
            .data_mut(|data| data.remove_temp::<[Option<egui::Rect>; 2]>(targets_id()))
            .unwrap_or_default();
        let observations = std::mem::take(&mut *PAINTS.lock().unwrap_or_else(|e| e.into_inner()));
        for observation in observations {
            self.join(observation);
        }
        if !self.running() {
            return;
        }
        let now_ms = ms(now);
        let mut record = Record {
            frame,
            begin_ms: now_ms,
            ..Default::default()
        };
        if self.state == State::Running {
            let elapsed = now_ms - self.started_ms;
            record.phase = self
                .plan
                .windows
                .iter()
                .position(|w| (w[0]..w[1]).contains(&elapsed));
            while let Some(step) = self.plan.steps.get(self.next).copied() {
                if step.at_ms > elapsed {
                    break;
                }
                self.next += 1;
                let Some(rect) = targets[step.target.index()] else {
                    self.missing[step.phase] += 1;
                    continue;
                };
                let at = |p: [f32; 2]| rect.min + rect.size() * egui::vec2(p[0], p[1]);
                raw.events.push(match step.action {
                    Action::Move(p) => egui::Event::PointerMoved(at(p)),
                    Action::Press(p) | Action::Release(p) => egui::Event::PointerButton {
                        pos: at(p),
                        button: egui::PointerButton::Primary,
                        pressed: matches!(step.action, Action::Press(_)),
                        modifiers: egui::Modifiers::NONE,
                    },
                    Action::Undo => {
                        raw.modifiers = egui::Modifiers::COMMAND;
                        egui::Event::Key {
                            key: egui::Key::Z,
                            physical_key: None,
                            pressed: true,
                            repeat: false,
                            modifiers: egui::Modifiers::COMMAND,
                        }
                    }
                    Action::Wheel(_, delta) => egui::Event::MouseWheel {
                        unit: egui::MouseWheelUnit::Point,
                        delta: egui::vec2(0.0, delta),
                        modifiers: egui::Modifiers::NONE,
                    },
                });
                self.injected[step.phase] += 1;
                let scheduled = self.started_ms + step.at_ms;
                record.events += 1;
                record.input_ms =
                    Some(record.input_ms.map_or(scheduled, |v: f64| v.min(scheduled)));
                record.last_input_ms = Some(scheduled);
            }
            if record.events > 0 {
                // The script's pointer is this renderer's own input, like
                // `--screenshot-hover`; gestures require a focused viewport.
                raw.focused = true;
                if let Some(viewport) = raw.viewports.get_mut(&raw.viewport_id) {
                    viewport.focused = Some(true);
                    viewport.minimized = Some(false);
                }
            }
            if self.next >= self.plan.steps.len() && elapsed >= self.plan.end_ms() {
                self.state = State::Draining(DRAIN_FRAMES);
            }
        } else if let State::Draining(left) = self.state {
            self.state = if left == 0 {
                State::Done
            } else {
                State::Draining(left - 1)
            };
        }
        if self.records.len() < MAX_RECORDS {
            self.records.push(record);
        }
        match self.state {
            State::Done => self.finish(),
            // Wake for the next scheduled event, as an OS event would; the
            // app's own repaints (animations, loads) happen as they would.
            State::Running => match self.plan.steps.get(self.next) {
                Some(step) => {
                    let wait = (self.started_ms + step.at_ms - ms(Instant::now())).max(0.0);
                    ctx.request_repaint_after(Duration::from_secs_f64(wait / 1000.0));
                }
                None => ctx.request_repaint_after(Duration::from_millis(16)),
            },
            _ => ctx.request_repaint(),
        }
    }

    /// Time spent taking worker results this frame (added to the open record).
    pub fn add_poll(&mut self, frame: u64, seconds: f64) {
        if let Some(record) = self.records.last_mut().filter(|r| r.frame == frame) {
            record.poll_ms += seconds * 1000.0;
        }
    }

    /// The photograph as this frame leaves it (the last layout pass wins).
    pub fn note_photo(&mut self, frame: u64, photo: PhotoState) {
        if let Some(record) = self.records.last_mut().filter(|r| r.frame == frame) {
            record.photo = Some(photo);
        }
    }

    /// End of `App::update` (all layout passes): the painter's next report
    /// belongs to this frame. Applies the test-only delay while running.
    pub fn end_update(&mut self, frame: u64) {
        if self.running() && !self.delay.is_zero() {
            std::thread::sleep(self.delay);
        }
        FRAME.store(frame, Ordering::Relaxed);
        let now = ms(Instant::now());
        if let Some(record) = self.records.last_mut().filter(|r| r.frame == frame) {
            record.update_end_ms = Some(now);
        }
    }

    fn join(&mut self, observation: Observation) {
        if let Some(index) = self
            .records
            .iter()
            .rposition(|r| r.frame == observation.frame)
        {
            let record = &mut self.records[index];
            if record.paint.is_none() {
                record.paint = Some(observation.paint);
                record.present_count = observation.present_count;
                if let Some(count) = observation.present_count {
                    self.by_present.insert(count, index);
                }
            }
        }
        if let Some((count, shown)) = observation.shown
            && let Some(&index) = self.by_present.get(&count)
        {
            let record = &mut self.records[index];
            if record.scanout_ms.is_none() {
                record.scanout_ms = Some(shown);
            }
        }
    }

    pub fn to_json(&self) -> Value {
        let phases: Vec<Value> = self
            .plan
            .windows
            .iter()
            .enumerate()
            .map(|(i, w)| {
                let spec = &self.script["phases"][i];
                let target = self
                    .plan
                    .steps
                    .iter()
                    .find(|s| s.phase == i)
                    .map(|s| s.target.name());
                json!({
                    "name": spec["name"], "kind": spec["kind"], "target": target,
                    "start_ms": w[0], "end_ms": w[1],
                    "scheduled": self.plan.steps.iter().filter(|s| s.phase == i).count(),
                    "injected": self.injected[i], "missing_target": self.missing[i],
                })
            })
            .collect();
        let records: Vec<Value> = self
            .records
            .iter()
            .map(|r| {
                let p = r.paint.unwrap_or_default();
                let painted = r.paint.is_some();
                json!({
                    "frame": r.frame, "phase": r.phase, "events": r.events,
                    "input_ms": r.input_ms, "last_input_ms": r.last_input_ms,
                    "begin_ms": r.begin_ms, "poll_ms": r.poll_ms, "update_end_ms": r.update_end_ms,
                    "paint_start_ms": painted.then_some(p.start),
                    "uploaded_ms": painted.then_some(p.uploaded),
                    "acquired_ms": p.acquired, "submitted_ms": painted.then_some(p.submitted),
                    "presented_ms": p.presented, "gpu_done_ms": p.gpu_done,
                    "textures": painted.then_some(p.textures),
                    "texture_bytes": painted.then_some(p.texture_bytes),
                    "present_count": r.present_count, "scanout_ms": r.scanout_ms,
                    "photo_settled": r.photo.map(|p| p.settled),
                    "photo_view": r.photo.and_then(|p| p.view),
                })
            })
            .collect();
        json!({
            "schema": 1,
            "mode": self.mode,
            "build": option_env!("STREHL_BUILD_ID").unwrap_or("development"),
            "frame_out": if self.mode == "window" { "presented_ms" } else { "gpu_done_ms" },
            "meaning": "Times are ms from one process clock. input_ms is the scheduled time of the oldest scripted event a frame consumed; begin_ms the frame's raw-input hook; poll_ms the part of update taking worker results; update_end_ms the end of App::update (layout and paint); paint_start..submitted the renderer (texture/buffer upload, swapchain acquire, submit). Frame out: presented_ms (window: present() returned) or gpu_done_ms (offscreen: GPU finished the submission). scanout_ms: DXGI frame statistics' vblank for the present (window, DX12, when reported). photo_settled: the photograph is developed with the current edits and sharp at the view's level (its tiles are uploaded on a worker and are not in texture_bytes); photo_view: the part of it in view, left, top, right, bottom, 0 to 1. Not covered: the OS input path, compositor/monitor latency and pixel response, detail that arrives in later frames.",
            "delay_ms": self.delay.as_secs_f64() * 1000.0,
            "settle_ms": self.script["settle_ms"],
            "started_ms": self.started_ms,
            "script": self.script,
            "phases": phases,
            "truncated": self.records.len() >= MAX_RECORDS,
            "records": records,
        })
    }

    fn finish(&mut self) {
        ACTIVE.store(false, Ordering::Relaxed);
        let bytes = match serde_json::to_vec_pretty(&self.to_json()) {
            Ok(bytes) => bytes,
            Err(error) => {
                self.error = Some(format!("Serialize frame trace: {error}"));
                return;
            }
        };
        let written = std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&self.out)
            .and_then(|mut file| std::io::Write::write_all(&mut file, &bytes));
        if let Err(error) = written {
            self.error = Some(format!("Write frame trace {}: {error}", self.out.display()));
        } else {
            eprintln!("Frame trace saved: {}", self.out.display());
        }
    }
}

fn delay_from(value: Option<&str>) -> Result<Duration, String> {
    match value.map(str::trim) {
        None | Some("") | Some("0") => Ok(Duration::ZERO),
        Some(text) => match text.parse::<u64>() {
            Ok(ms) if ms <= 200 => Ok(Duration::from_millis(ms)),
            _ => Err(format!(
                "{DELAY_ENV} must be a whole number of ms, 0 to 200"
            )),
        },
    }
}

/// The frame number the painter's next report belongs to.
pub(crate) fn painting_frame() -> u64 {
    FRAME.load(Ordering::Relaxed)
}

/// The painter observer for a native window: frame stages from the patched
/// egui-wgpu, and on DX12 the swapchain's present count and frame statistics.
pub(crate) fn painter_observer() -> egui_wgpu::PaintObserver {
    std::sync::Arc::new(|report: &egui_wgpu::PaintReport<'_>| {
        if !active() || report.viewport_id != egui::ViewportId::ROOT {
            return;
        }
        #[cfg(windows)]
        let (present_count, shown) = dxgi::statistics(report.surface);
        #[cfg(not(windows))]
        let (present_count, shown) = (None, None);
        observe(Observation {
            frame: painting_frame(),
            paint: PaintTimes {
                start: ms(report.started),
                uploaded: ms(report.uploaded),
                acquired: Some(ms(report.acquired)),
                submitted: ms(report.submitted),
                presented: Some(ms(report.presented)),
                gpu_done: None,
                textures: report.textures_set as u32,
                texture_bytes: report.texture_bytes,
            },
            present_count,
            shown,
        });
    })
}

#[cfg(windows)]
mod dxgi {
    use windows::Win32::Graphics::Dxgi::DXGI_FRAME_STATISTICS;
    use windows_sys::Win32::System::Performance::{
        QueryPerformanceCounter, QueryPerformanceFrequency,
    };

    /// (this present's count, the newest statistics as (count, vblank ms)).
    pub(super) fn statistics(surface: &wgpu::Surface<'_>) -> (Option<u32>, Option<(u32, f64)>) {
        // SAFETY: the hal surface is read on the thread that just presented it;
        // the swapchain handle is cloned (AddRef) and only queried.
        let Some(chain) =
            (unsafe { surface.as_hal::<wgpu::hal::api::Dx12>() }).and_then(|hal| hal.swap_chain())
        else {
            return (None, None);
        };
        let count = unsafe { chain.GetLastPresentCount() }.ok();
        let mut stats = DXGI_FRAME_STATISTICS::default();
        let shown = unsafe { chain.GetFrameStatistics(&mut stats) }
            .ok()
            .and_then(|()| qpc_to_ms(stats.SyncQPCTime).map(|at| (stats.PresentCount, at)));
        (count, shown)
    }

    fn qpc_to_ms(sync: i64) -> Option<f64> {
        let (mut now, mut frequency) = (0i64, 0i64);
        // SAFETY: plain out-parameters.
        let ok = unsafe {
            QueryPerformanceCounter(&mut now) != 0 && QueryPerformanceFrequency(&mut frequency) != 0
        };
        let here = super::ms(std::time::Instant::now());
        (ok && frequency > 0 && sync > 0)
            .then(|| here - (now - sync) as f64 * 1000.0 / frequency as f64)
    }
}

#[cfg(test)]
#[path = "frame-trace-tests.rs"]
mod tests;

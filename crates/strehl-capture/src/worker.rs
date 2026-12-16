use crate::{
    backend::{Camera, Demo, LensStopped, Native, Preview, property},
    bounds::{self, Sample, Suggestion},
    journal::{self, Journal},
    model::{LensTravel, Phase, Plan, Roi},
    power::{Outlet, RigPower},
    program::{AgeSource, Entry, Program, ProgramSettings, Visit, WarmUpRule, Warmth},
    schedule::{Recipe, StackPower},
    session::PositionsKind,
    timing::{self, RunTiming},
};
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::{
    path::PathBuf,
    sync::{
        Arc, Mutex,
        atomic::{AtomicU8, Ordering},
        mpsc,
    },
    thread,
    time::{Duration, Instant},
};

pub const RUN: u8 = 0;
pub const PAUSE: u8 = 1;
pub const STOP: u8 = 2;
#[derive(Clone)]
pub struct Snapshot {
    pub revision: u64,
    pub phase: Phase,
    pub position: Option<u16>,
    pub status: Value,
    pub identity: Value,
    pub message: String,
    pub preview: Option<Arc<Preview>>,
    pub preview_generation: u64,
    pub preview_at: Option<Instant>,
    pub preview_error: Option<String>,
    pub completed: usize,
    pub capture_run: bool,
    pub total: usize,
    pub journal: Option<PathBuf>,
    pub samples: Vec<Sample>,
    pub suggestion: Option<Suggestion>,
    pub connected: bool,
    pub timing: Option<RunTiming>,
    /// The camera plug's age at the run's start, and whether it is known
    /// (survey 2026-12-05 B1); journalled as `camera_power`.
    pub camera_on: Option<(Duration, bool)>,
    /// When this controller last connected the camera: the lower bound of
    /// its time on where no plug says more (survey 2, V2).
    pub connected_at: Option<Instant>,
    /// C1: the warm-up rule and the sentinel planes every stack's program
    /// takes (the host's settings, kept with the schedule).
    pub program: ProgramSettings,
    /// The owner asked to start without waiting out the warm-up.
    pub skip_warm_up: bool,
    /// The owner asked the next stack to wait out the warm-up although the
    /// camera's time on is only a lower bound (review 2026-12-07 section 5:
    /// such an age offers the wait, it does not impose it). Used up by the
    /// stack that starts next.
    pub wait_warm_up: bool,
    pub command_pending: bool,
    /// The revision [`Worker::send`] gave the queued command. The worker
    /// carries out the command whose envelope still matches it, not the one
    /// whose envelope matches the shared `revision`: any `update` between the
    /// send (which the client already has a 200 for) and the worker taking
    /// it would otherwise drop it with only a message. Hardening for H22b; on
    /// the rig (2026-11-28) nothing in the idle loop moved the revision in
    /// between (0 of 40 sequential commands dropped on either build) and two
    /// clients at once got one 200 and one 409 in 20 of 20 trials, so the
    /// drops seen on 2026-11-27 and 2026-11-28 are not explained by this.
    pub pending_revision: Option<u64>,
    pub sequence_id: u64,
    pub connection_generation: u64,
    pub failure: Option<String>,
    pub exposure_uncertain: bool,
    pub manage_power: bool,
    pub power_error: Option<String>,
    pub standby_at: Option<Instant>,
    /// Camera-safe: the camera stopped answering, and what was done about
    /// its power; cleared by the next connect.
    pub not_answering: Option<NotAnswering>,
    /// Hold focus after each group until the PC's check arrives, and take a
    /// group that failed for a fault of its exposures again in place.
    pub error_correction: bool,
    /// Error correction's retakes of one plane before it keeps what it has
    /// (h-retake: the owner's setting, [`MAX_RETAKES_LIMIT`] at most).
    pub max_retakes: usize,
    /// The current (or last) capture takes manual retakes: a stack stored on
    /// the PC, not a test shot. Kept after it ends, for retakes afterwards.
    pub retakes_accepted: bool,
    /// Planes (the numbers their files carry) the user asked to take again
    /// during the capture, not yet taken.
    pub retake_queue: Vec<u64>,
    /// Manual retakes taken after the capture ended, while they run.
    pub followup: Option<Followup>,
    /// Lane capture-fixes: error correction went off during the current (or
    /// last) capture, at which plane and why; cleared when the next starts.
    /// In the state as `retakes.off`.
    pub error_correction_off: Option<CorrectionOff>,
    /// What a capture does before its first exposure (owner feedback,
    /// 2026-11-23: the start "just sits there").
    pub starting: Option<Starting>,
    /// The lens's ends as found (owner, 2026-11-24: the rail offered focus
    /// past the lens's end, and going there faulted the controller), and
    /// the file they are kept in.
    pub lens_travel: LensTravel,
    pub lens_file: Option<PathBuf>,
    /// Camera-safe (the root's addition): where "manage power" is kept
    /// across restarts ([`Worker::keep_managed_power`]).
    pub managed_power_file: Option<PathBuf>,
    /// The root's ruling (second review): this host powered or connected the
    /// camera and has not powered it off since; mirrored in its
    /// managed-power record ([`crate::hold::Holds::set_power_engaged`]).
    pub camera_engaged: bool,
    /// The start found the camera's plug on by hand ([`PLUG_ON_BY_HAND`]);
    /// the line goes when the plug reads off, when this host powers the
    /// camera and when managed power is switched off (the rig, 2026-12-11).
    pub plug_on_by_hand: bool,
    /// H29: the lens the kept travel ends and position belong to (the
    /// camera's `LensName`); `None` for files written before it was kept.
    pub travel_lens: Option<String>,
    /// H10: the lens was sent back to where it stood when the camera last
    /// went off (`from` where it woke, `to` where it was put), at the last
    /// connect. The A7CR wakes its lens at 51,048 whatever it was before
    /// (MEASURED 2026-11-28 from 58,000 and from 40,000).
    pub lens_restored: Option<(u16, u16)>,
    /// C8: the host's holds, when it has them ([`Worker::attach_holds`]).
    pub holds: Option<Arc<crate::hold::Holds>>,
    /// Lane g1: the last captures clients asked for (`start`,
    /// `capture_positions`), oldest first, at most [`CAPTURE_REQUESTS_KEPT`],
    /// each with the run it started or why it started none.
    pub capture_requests: std::collections::VecDeque<CaptureRequest>,
}
/// How many [`CaptureRequest`]s the state keeps.
pub const CAPTURE_REQUESTS_KEPT: usize = 16;
/// Lane capture-fixes: error correction went off during a capture. `plane`
/// is the plane (from 1) whose check it gave up on; `reason` says why.
#[derive(Clone, Debug, PartialEq, Eq, serde::Serialize)]
pub struct CorrectionOff {
    pub plane: u64,
    pub reason: String,
}
/// Camera-safe (2026-12-11): the camera stopped answering (a connect failed,
/// or it gave no status after a fault), and what the host did about its
/// power. In the state as `failure.not_answering`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub enum NotAnswering {
    /// Managed power: the host switched the camera's plug off; the next
    /// connect switches it on.
    PowerCut,
    /// Managed power: the host could not switch the plug off.
    CutFailed,
    /// No managed plug (none configured, or managed power off): the camera
    /// must be switched off and on by hand.
    ByHand,
    /// The camera's plug read off while the host held a faulted camera (cut
    /// by hand, say): the host let go of it; the next connect switches it on.
    PlugOff,
    /// "Shut down camera" on a camera that did not answer: its plug was cut
    /// without standby (the root's ruling, 2026-12-11).
    CutWithoutStandby,
}
impl NotAnswering {
    /// The failure in plain words, before the error itself (words an earlier
    /// failure already put before it are not repeated).
    pub fn words(self, error: &str, cut_error: Option<&str>) -> String {
        let error = Self::bare(error);
        match self {
            Self::CutWithoutStandby => format!(
                "The camera did not answer, so Strehl cut its power without standby. \
                 Reconnect to switch it on and connect afresh. {error}"
            ),
            Self::PlugOff => format!(
                "The camera's plug reads off, so Strehl let go of the camera. \
                 Reconnect to switch it on and connect afresh. {error}"
            ),
            Self::PowerCut => format!(
                "The camera is not answering, so Strehl switched its power off. \
                 Reconnect to switch it on and connect afresh. {error}"
            ),
            Self::CutFailed => format!(
                "The camera is not answering, and Strehl could not switch its power off ({}). \
                 Switch the camera off and on by hand, then reconnect. {error}",
                cut_error.unwrap_or("no reason given")
            ),
            Self::ByHand => format!(
                "The camera is not answering. Switch it off and on by hand, then reconnect. {error}"
            ),
        }
    }
    /// The error without the words [`NotAnswering::words`] put before it.
    fn bare(text: &str) -> &str {
        const AFTER: [&str; 3] = [
            "Reconnect to switch it on and connect afresh. ",
            "Switch the camera off and on by hand, then reconnect. ",
            "Switch it off and on by hand, then reconnect. ",
        ];
        if !(text.starts_with("The camera is not answering")
            || text.starts_with("The camera's plug reads off")
            || text.starts_with("The camera did not answer"))
        {
            return text;
        }
        AFTER
            .iter()
            .find_map(|m| text.split_once(m).map(|(_, rest)| rest))
            .unwrap_or(text)
    }
}
/// The ruling: the camera is known not to answer (a fault, or words that say
/// so, or a failure left with no connection).
pub(crate) fn silent_state(v: &Snapshot) -> bool {
    v.phase == Phase::Fault || v.not_answering.is_some() || (!v.connected && v.failure.is_some())
}
/// "Shut down camera" (the root's ruling, 2026-12-11: never leave the camera
/// on like that). A camera that answers is put in standby and its plug cut,
/// as before. One that does not (asked once when the state says it faulted,
/// or after its standby failed; or no connection left after a failure) has
/// its plug cut without standby, and the state says so. `Ok(true)`: cut
/// without standby.
fn shut_down_camera(
    rig: &RigPower,
    camera: &mut Option<Box<dyn Camera>>,
    s: &Shared,
) -> Result<bool> {
    let suspect = silent_state(&s.lock().unwrap());
    let silent = match camera.as_mut() {
        Some(c) if suspect => c.status().is_err(),
        Some(_) => false,
        None => suspect,
    };
    if !silent {
        match switch_camera_off(rig, camera, s) {
            Ok(()) => return Ok(false),
            // Its standby failed: cut only if it does not answer either.
            Err(e) if camera.as_mut().is_none_or(|c| c.status().is_ok()) => return Err(e),
            Err(_) => {}
        }
    }
    rig.set(Outlet::Camera, false)?;
    set_engaged(s, false);
    if let Some(c) = camera.as_mut() {
        c.release_after_cut(BRIDGE_AFTER_CUT);
    }
    *camera = None;
    update(s, |v| {
        let kind = NotAnswering::CutWithoutStandby;
        let words = match v.failure.clone() {
            Some(error) => kind.words(&error, None),
            None => kind.words("", None).trim_end().to_owned(),
        };
        v.not_answering = Some(kind);
        v.connected = false;
        v.phase = Phase::Disconnected;
        v.preview = None;
        v.preview_at = None;
        v.preview_error = None;
        v.position = None;
        v.status = Value::Null;
        v.connection_generation += 1;
        v.failure = Some(words.clone());
        v.message = words;
    });
    Ok(true)
}
/// The ruling (second review): what a start says of a camera plug found on
/// that this host was not answerable for.
/// What the state says with nothing connected and nothing to report.
pub const IDLE_MESSAGE: &str = "Connect the camera by USB in Remote Shoot mode.";
/// The plug-on-by-hand line goes; the message too while it is still that line.
fn clear_by_hand(v: &mut Snapshot) {
    if v.plug_on_by_hand {
        v.plug_on_by_hand = false;
        if v.message == PLUG_ON_BY_HAND {
            v.message = IDLE_MESSAGE.into();
        }
        v.revision += 1;
    }
}
pub const PLUG_ON_BY_HAND: &str =
    "The camera's plug is on and was not switched on by Strehl: it is left on.";
/// Marks whether this host is answerable for the camera, in the state and in
/// its managed-power record.
fn set_engaged(s: &Shared, engaged: bool) {
    let holds = {
        let mut v = s.lock().unwrap();
        v.camera_engaged = engaged;
        if engaged {
            clear_by_hand(&mut v);
        }
        v.holds.clone()
    };
    if let Some(h) = holds {
        h.set_power_engaged(engaged);
    }
}
/// [`Worker::clean_stop`], on the worker's thread.
fn clean_stop(rig: Option<&RigPower>, camera: &mut Option<Box<dyn Camera>>, s: &Shared) -> String {
    let (managed, engaged, holds) = {
        let v = s.lock().unwrap();
        (v.manage_power, v.camera_engaged, v.holds.clone())
    };
    let Some(rig) = rig.filter(|_| managed) else {
        return "managed power off: nothing switched".into();
    };
    let mut words = "the camera was not powered by this host: left as it is".to_owned();
    if engaged {
        let off = if camera.is_some() {
            switch_camera_off(rig, camera, s)
        } else {
            rig.set(Outlet::Camera, false)
                .map(|_| set_engaged(s, false))
        };
        if let Err(e) = off {
            return format!(
                "the camera could not be powered off ({e:#}): its record is left for the watchdog"
            );
        }
        words = "the camera was powered off".into();
    }
    if let Some(h) = holds {
        h.release_power_record();
    }
    format!("{words}; the managed-power record released")
}
/// Camera-safe: how long a bridge whose camera lost power is waited for
/// before it is ended.
pub const BRIDGE_AFTER_CUT: Duration = Duration::from_secs(10);
/// Camera-safe: lets go of a faulted camera whose plug reads off (cut by
/// hand, or by the host before it lost managed power at a restart). Rig day
/// 2, case d2: the host kept such a connection, refused Connect and Power on
/// ("Camera is already connected") and needed a restart. Nothing is
/// switched: the plug's reading is the one the status thread keeps.
fn let_go_unpowered(camera: &mut Option<Box<dyn Camera>>, s: &Shared) {
    // Not this host's doing: no longer answerable for it.
    set_engaged(s, false);
    if let Some(c) = camera.as_mut() {
        c.release_after_cut(BRIDGE_AFTER_CUT);
    }
    *camera = None;
    update(s, |v| {
        let error = v.failure.clone().unwrap_or_else(|| v.message.clone());
        let words = NotAnswering::PlugOff.words(&error, None);
        v.not_answering = Some(NotAnswering::PlugOff);
        v.connected = false;
        v.phase = Phase::Disconnected;
        v.preview = None;
        v.preview_at = None;
        v.preview_error = None;
        v.position = None;
        v.status = Value::Null;
        v.connection_generation += 1;
        v.failure = Some(words.clone());
        v.message = words;
    });
}
/// Camera-safe: how a command failed, for [`camera_safe`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Failed {
    /// While connecting or reconnecting: the camera never answered.
    Connect,
    /// The idle status read failed.
    Status,
    /// Any other command or capture ended in a fault with the camera held.
    Fault,
}
/// A capture a client asked for and what became of it (lane g1). A client
/// finds its own run by its request's `id` instead of guessing the next
/// sequence: a capture that fails before the host counts it leaves that
/// number to the next run anyone starts. In the state as
/// `capture_requests`.
#[derive(Clone, Debug, Default, PartialEq, serde::Serialize)]
pub struct CaptureRequest {
    /// The command request's `id`.
    pub id: String,
    /// The sequence the host gave the run it started, once counted.
    pub sequence_id: Option<u64>,
    /// That run's folder name (`stack-<ms>-<pid>`), as the PC's receiver
    /// names it too.
    pub run: Option<String>,
    /// Why no run was started (the request ended before one was counted).
    pub error: Option<String>,
    /// The phase the run ended in (`complete`, `stopped`, `fault`, ...);
    /// `None` while it runs.
    pub ended: Option<String>,
}
impl CaptureRequest {
    /// Neither started nor ended yet.
    pub fn open(&self) -> bool {
        self.sequence_id.is_none() && self.error.is_none()
    }
}
/// Ends the newest capture request once the worker has finished with its
/// command: the phase its run ended in, or why it started none.
fn finish_request(v: &mut Snapshot, error: Option<String>) {
    let phase = serde_json::to_value(&v.phase)
        .ok()
        .and_then(|p| p.as_str().map(str::to_owned));
    if let Some(r) = v.capture_requests.back_mut() {
        if r.open() {
            r.error = Some(error.unwrap_or_else(|| "No capture was started".into()));
        } else if r.sequence_id.is_some() && r.ended.is_none() {
            r.ended = phase;
        }
    }
}
/// A capture's start: the camera and the light warming, then the approach
/// move.
#[derive(Clone, Debug, PartialEq)]
pub struct Starting {
    /// `"camera"`, `"light"` or `"approach"`.
    pub stage: &'static str,
    pub since: Instant,
    /// How long the stage takes, when known (the warm-up left).
    pub seconds: Option<f64>,
    /// The camera's warm-up: what it waits for and how warm it is
    /// (`target`, `age_s`, `known`, `source`, `rate_px_min`, `wait_s`).
    pub detail: Option<Value>,
}
impl Starting {
    pub fn json(&self) -> Value {
        let mut v = json!({"stage":self.stage,"elapsed":self.since.elapsed().as_secs_f64(),"seconds":self.seconds});
        if let Some(detail) = &self.detail {
            v["camera"] = detail.clone();
        }
        v
    }
}
/// Manual retakes of an ended capture, taken into the same run (h-retake).
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Followup {
    /// The planes asked for, in the order they are taken.
    pub planes: Vec<u64>,
    /// Taken so far, and skipped (their last try passed).
    pub taken: usize,
    pub skipped: usize,
}
impl Default for Snapshot {
    fn default() -> Self {
        Self {
            revision: 0,
            phase: Phase::Disconnected,
            position: None,
            status: Value::Null,
            identity: Value::Null,
            message: IDLE_MESSAGE.into(),
            preview: None,
            preview_generation: 0,
            preview_at: None,
            preview_error: None,
            completed: 0,
            capture_run: false,
            total: 0,
            journal: None,
            samples: vec![],
            suggestion: None,
            connected: false,
            timing: None,
            camera_on: None,
            connected_at: None,
            // The session gives it the Pi's stored settings at start.
            program: ProgramSettings::off(),
            skip_warm_up: false,
            wait_warm_up: false,
            command_pending: false,
            pending_revision: None,
            sequence_id: 0,
            connection_generation: 0,
            failure: None,
            exposure_uncertain: false,
            manage_power: false,
            power_error: None,
            standby_at: None,
            not_answering: None,
            error_correction: false,
            max_retakes: MAX_RETAKES,
            retakes_accepted: false,
            retake_queue: Vec::new(),
            followup: None,
            error_correction_off: None,
            starting: None,
            lens_travel: LensTravel::default(),
            lens_file: None,
            managed_power_file: None,
            camera_engaged: false,
            plug_on_by_hand: false,
            travel_lens: None,
            lens_restored: None,
            holds: None,
            capture_requests: std::collections::VecDeque::new(),
        }
    }
}
pub enum Action {
    Connect,
    ReadMark(mpsc::SyncSender<Result<u16, String>>),
    Scheduled {
        recipe: Box<Recipe>,
        root: PathBuf,
        reply: mpsc::Sender<Result<Phase, String>>,
    },
    Power {
        device: Outlet,
        on: bool,
    },
    PowerPlan(bool),
    /// A clean stop of the host ([`Worker::clean_stop`]); the reply says
    /// what was done.
    CleanStop(mpsc::SyncSender<String>),
    ErrorCorrection {
        enabled: bool,
        max_retakes: usize,
    },
    /// Take these planes of the last capture again, into the same run, now
    /// that it has ended (h-retake: manual retakes after a capture).
    Followup {
        planes: Vec<u64>,
        /// A pass of another exposure (plan X3/R3: `queue_pass`) instead of
        /// retakes: every plane asked for is taken at this tier and shutter.
        pass: Option<Pass>,
    },
    PixelShift {
        shots: usize,
    },
    Disconnect,
    Recover {
        acknowledge_uncertain: bool,
    },
    Move {
        target: u16,
        settle_ms: u32,
    },
    Inspect {
        target: u16,
        approach_from: u16,
        settle_ms: u32,
    },
    Magnify {
        ratio: u32,
        x: u16,
        y: u16,
    },
    Capture {
        plan: Plan,
        root: PathBuf,
        /// Explicit focus positions (burst or retake), approached in the plan's
        /// direction. `None` captures the plan's own positions.
        positions: Option<Vec<u16>>,
        /// Managed power wakes the camera and light but leaves them on.
        keep_power_on: bool,
        /// What a positions run is for (H2, W8b): a test shot or a survey's
        /// manifest says so (`capture_kind` "test" or "survey"), so the PC
        /// neither follows nor lists it as a stack, and error correction does
        /// not hold it for a check nobody makes.
        kind: PositionsKind,
        /// A shutter per explicit position (plan X1's two-shutter survey);
        /// `None`: the camera's own throughout.
        shutters: Option<Vec<u64>>,
    },
    Exposure {
        iso: u64,
        shutter: u64,
    },
    /// The aperture as the camera's FNumber value (f/5.6 is 560), H24.
    Aperture {
        f_number: u64,
    },
    /// The pixel-shift interval as the camera's 0xd23b value (H26).
    PixelShiftInterval {
        interval: u64,
    },
    /// Every property the camera reports (H31), for diagnostics.
    CameraProperties(mpsc::SyncSender<Result<Value, String>>),
    Scan {
        plan: Plan,
        roi: Roi,
    },
    Export {
        folder: PathBuf,
    },
}
struct Envelope {
    revision: u64,
    action: Action,
}
type Shared = Arc<Mutex<Snapshot>>;
pub struct Worker {
    state: Shared,
    tx: mpsc::SyncSender<Envelope>,
    pub control: Arc<AtomicU8>,
    pub power: Option<Arc<RigPower>>,
    join: Option<thread::JoinHandle<()>>,
}
type Factory = Box<dyn Fn() -> Result<Box<dyn Camera>> + Send>;
impl Worker {
    pub fn new(bridge: PathBuf, demo: bool) -> Self {
        Self::with_factory(Box::new(move || {
            if demo {
                Ok(Box::new(Demo::default()))
            } else {
                Ok(Box::new(Native::connect(&bridge)?))
            }
        }))
    }
    pub fn with_factory(factory: Factory) -> Self {
        Self::with_power(factory, None)
    }
    pub fn with_power(factory: Factory, power: Option<Arc<RigPower>>) -> Self {
        let (tx, rx) = mpsc::sync_channel::<Envelope>(16);
        let state = Arc::new(Mutex::new(Snapshot::default()));
        let control = Arc::new(AtomicU8::new(RUN));
        let s = state.clone();
        let c = control.clone();
        let rig = power.clone();
        let join = thread::spawn(move || run(factory, rx, s, c, rig));
        Self {
            state,
            tx,
            control,
            power,
            join: Some(join),
        }
    }
    pub fn snapshot(&self) -> Snapshot {
        self.state.lock().unwrap().clone()
    }
    pub fn mark_position(&self, revision: u64, start: bool) -> Result<u16> {
        let (tx, rx) = mpsc::sync_channel(1);
        self.send(revision, Action::ReadMark(tx))?;
        let position = rx
            .recv_timeout(Duration::from_secs(2))
            .context("Could not read the current lens position in time; the mark was kept")?
            .map_err(anyhow::Error::msg)?;
        let bound = if start { "Start" } else { "End" };
        self.state.lock().unwrap().message = format!("{bound} marked at {position}");
        Ok(position)
    }
    /// Every property the camera reports (H31), read by the worker while
    /// the camera is ready; refused while a sequence runs.
    pub fn camera_properties(&self) -> Result<Value> {
        let revision = {
            let state = self.state.lock().unwrap();
            ensure!(state.connected, "Connect the camera first");
            ensure!(
                state.phase.can_edit(),
                "The camera's properties are read when it is ready, not while a sequence runs"
            );
            state.revision
        };
        let (tx, rx) = mpsc::sync_channel(1);
        self.send(revision, Action::CameraProperties(tx))?;
        rx.recv_timeout(Duration::from_secs(30))
            .context("The camera's properties did not arrive in time")?
            .map_err(anyhow::Error::msg)
    }
    pub fn send(&self, revision: u64, action: Action) -> Result<()> {
        self.send_request(revision, action, None)
    }
    /// [`Self::send`], for a capture a client asked for by `request` (its
    /// command's id): the state's `capture_requests` say which run it
    /// started (lane g1).
    pub fn send_request(
        &self,
        revision: u64,
        action: Action,
        request: Option<String>,
    ) -> Result<()> {
        let mut state = self.state.lock().unwrap();
        ensure!(
            state.revision == revision,
            "Camera state changed; refresh before trying again"
        );
        ensure!(
            !state.command_pending,
            "A camera command is already pending"
        );
        let shut_down = matches!(
            action,
            Action::Power {
                device: Outlet::Camera,
                on: false
            }
        );
        if matches!(action, Action::Power { .. } | Action::PowerPlan(_)) {
            ensure!(
                self.power.is_some() || !shut_down,
                "No camera plug is configured: switch the camera off by hand"
            );
            ensure!(self.power.is_some(), "Studio outlets are not configured");
            // The ruling: a camera that does not answer is shut down even
            // with its last exposure uncertain (there is nothing to finish).
            ensure!(
                !state.phase.active()
                    && (!state.exposure_uncertain || shut_down && silent_state(&state)),
                "Finish or recover the current exposure before switching power"
            );
        }
        if let Action::Recover {
            acknowledge_uncertain,
        } = &action
        {
            ensure!(
                matches!(state.phase, Phase::Fault | Phase::Disconnected)
                    && state.failure.is_some(),
                "Recovery is available after a camera failure"
            );
            ensure!(
                !state.exposure_uncertain || *acknowledge_uncertain,
                "Check the camera is idle and look for the last frame (on the PC or the card) before acknowledging the uncertain exposure"
            );
        }
        if matches!(&action, Action::Connect) {
            ensure!(
                !state.exposure_uncertain,
                "Use Reconnect camera and acknowledge the uncertain exposure first"
            );
        }
        if matches!(&action, Action::Capture { .. } | Action::Scan { .. }) {
            ensure!(
                state.connected && state.phase.can_edit(),
                "Connect a ready camera first"
            );
            self.control.store(RUN, Ordering::SeqCst);
        }
        if matches!(&action, Action::Followup { .. }) {
            ensure!(
                matches!(state.phase, Phase::Complete | Phase::Stopped)
                    && state.capture_run
                    && state.retakes_accepted
                    && !state.exposure_uncertain
                    && state.failure.is_none(),
                "Retakes after a capture need it to have ended cleanly, stored on the PC"
            );
            ensure!(
                state.connected || (self.power.is_some() && state.manage_power),
                "Connect the camera first"
            );
            self.control.store(RUN, Ordering::SeqCst);
        }
        if matches!(&action, Action::Scheduled { .. }) {
            ensure!(
                !state.phase.active() && !state.exposure_uncertain && state.failure.is_none(),
                "Camera requires attention before scheduled capture"
            );
            self.control.store(RUN, Ordering::SeqCst);
        }
        let next = state.revision + 1;
        self.tx
            .try_send(Envelope {
                revision: next,
                action,
            })
            .context("Camera command queue unavailable; read the current state before retrying")?;
        state.revision = next;
        state.command_pending = true;
        state.pending_revision = Some(next);
        // Under the same lock as the send: the worker cannot count the run
        // before its request is listed.
        if let Some(id) = request {
            state.capture_requests.push_back(CaptureRequest {
                id,
                ..Default::default()
            });
            while state.capture_requests.len() > CAPTURE_REQUESTS_KEPT {
                state.capture_requests.pop_front();
            }
        }
        Ok(())
    }
    pub fn request_pause(&self) {
        let _ = self
            .control
            .compare_exchange(RUN, PAUSE, Ordering::SeqCst, Ordering::SeqCst);
    }
    /// Keeps the lens's ends in `path` (`lens-travel.json` in the
    /// controller's state directory), reading the ends found before.
    pub fn keep_lens_travel(&self, path: PathBuf) {
        let travel = LensTravel::load(&path);
        let lens = std::fs::read(&path)
            .ok()
            .and_then(|b| serde_json::from_slice::<Value>(&b).ok())
            .and_then(|v| v["lens"].as_str().map(str::to_owned));
        let mut v = self.state.lock().unwrap();
        v.lens_travel = travel;
        v.lens_file = Some(path);
        v.travel_lens = lens;
    }
    /// Camera-safe (the root's addition): keeps "manage power" in `path`
    /// (`managed-power.json` in the host's state folder) and restores it now:
    /// on, with its record, when the file says so and the plugs are
    /// configured. Call after [`Worker::attach_holds`]. A restore is not a
    /// request: a dead run's unpaid cut stays owed.
    pub fn keep_managed_power(&self, path: PathBuf) {
        let on = std::fs::read(&path)
            .ok()
            .and_then(|b| serde_json::from_slice::<Value>(&b).ok())
            .and_then(|v| v["manage_power"].as_bool())
            .unwrap_or(false);
        let holds = {
            let mut v = self.state.lock().unwrap();
            v.managed_power_file = Some(path);
            v.holds.clone()
        };
        if !on || self.power.is_none() {
            return;
        }
        let guarded = holds.as_ref().map_or(Ok(()), |h| h.guard_power(true));
        // The ruling: a plug found on that no dead run of this host was
        // answerable for was switched on by hand, and is left on.
        let unanswered = guarded.is_ok()
            && holds
                .as_ref()
                .is_some_and(|h| h.power_at_start().is_none() && !h.power_debt())
            && self
                .power
                .as_deref()
                .is_some_and(|rig| rig.read(Outlet::Camera).is_ok_and(|r| r["on"] == true));
        let mut v = self.state.lock().unwrap();
        if unanswered {
            v.message = PLUG_ON_BY_HAND.into();
            v.plug_on_by_hand = true;
        }
        match guarded {
            Ok(()) => v.manage_power = true,
            Err(e) => {
                v.power_error = Some(format!(
                    "Managed power was not restored: its record could not be kept ({e:#})"
                ))
            }
        }
        v.revision += 1;
    }
    /// A clean stop of the host (Ctrl-C, or the service stopped): with
    /// managed power on, no capture or command running and the camera
    /// powered or connected by this host, the camera is powered off (in
    /// standby first when connected); then this run's managed-power record
    /// goes, so the next start does not cut a camera switched on by hand
    /// meanwhile. A capture or command running: nothing is done, the record
    /// stays and the watchdog cuts after the host has gone, as after a death
    /// (the ruling, second review). Waits up to 90 s.
    pub fn clean_stop(&self) -> String {
        let s = self.snapshot();
        if s.phase.active() || s.command_pending {
            return "a capture or command was running: the camera and its record are left; the watchdog cuts after the host has gone".into();
        }
        let (tx, rx) = mpsc::sync_channel(1);
        if let Err(e) = self.send(s.revision, Action::CleanStop(tx)) {
            return format!("not done ({e:#}): the record is left for the watchdog");
        }
        rx.recv_timeout(Duration::from_secs(90))
            .unwrap_or_else(|_| "no answer in 90 s: the record is left for the watchdog".into())
    }
    /// C8: the holds every stack applies before its first exposure and
    /// releases at its end.
    pub fn attach_holds(&self, holds: Arc<crate::hold::Holds>) {
        let mut v = self.state.lock().unwrap();
        // Camera-safe: a previous run that died while it managed the
        // camera's power left a record; this start's sweep switched the
        // plugs off. Said once, until the first command's message.
        if let Some(words) = holds.power_at_start() {
            v.message = words;
        }
        // Thirteenth reading: what a start's holds are doing is said in the
        // capture's message (a standing hold whose check did not answer is
        // held again, with its settle).
        // Weak: the holds must not keep this state (which holds them) alive
        // (MEASURED: a dead host's worker never ended).
        let shared = Arc::downgrade(&self.state);
        holds.set_progress(Box::new(move |words| {
            if let Some(shared) = shared.upgrade() {
                let words = words.to_owned();
                update(&shared, |v| v.message = words);
            }
        }));
        v.holds = Some(holds);
        v.revision += 1;
    }
    /// C8: the holds, if attached.
    pub fn holds(&self) -> Option<Arc<crate::hold::Holds>> {
        self.state.lock().unwrap().holds.clone()
    }
    /// C1: the warm-up rule and sentinel planes the next stacks take.
    pub fn set_program(&self, program: ProgramSettings) {
        let mut v = self.state.lock().unwrap();
        v.program = program;
        v.revision += 1;
    }
    /// Start the capture `sequence` without waiting out the camera's
    /// warm-up (the owner's by-hand override).
    pub fn skip_warm_up(&self, sequence: u64) -> Result<()> {
        let mut v = self.state.lock().unwrap();
        ensure!(
            v.sequence_id == sequence && v.phase.active(),
            "That capture is no longer starting"
        );
        ensure!(
            v.starting.as_ref().is_some_and(|st| st.stage == "camera"),
            "The capture is not waiting for the camera to warm"
        );
        v.skip_warm_up = true;
        v.revision += 1;
        Ok(())
    }
    /// Ask the next stack to wait out the warm-up offered for a camera whose
    /// time on is only a lower bound (`wait`), or withdraw the ask. Not
    /// while a capture runs: it has already passed its warm-up.
    pub fn wait_warm_up(&self, wait: bool) -> Result<()> {
        let mut v = self.state.lock().unwrap();
        ensure!(
            !v.phase.active(),
            "A capture is running; ask again for the next one"
        );
        v.wait_warm_up = wait;
        v.revision += 1;
        Ok(())
    }
    /// The camera's warmth by `rule` now: its time on from its plug (this
    /// controller's readings), else since it was connected; `None` while it
    /// is not connected and no plug reads it on.
    pub fn warmth(&self, rule: &WarmUpRule) -> Option<Warmth> {
        let v = self.state.lock().unwrap();
        warmth_now(rule, self.power.as_deref(), &v)
    }
    /// Forgets the focus survey and its suggested bounds (`new_plan`).
    pub fn clear_survey(&self) {
        let mut state = self.state.lock().unwrap();
        state.samples.clear();
        state.suggestion = None;
    }
    #[cfg(test)]
    pub(crate) fn set_suggestion(&self, suggestion: Option<crate::bounds::Suggestion>) {
        self.state.lock().unwrap().suggestion = suggestion;
    }
    pub fn request_resume(&self) {
        let _ = self
            .control
            .compare_exchange(PAUSE, RUN, Ordering::SeqCst, Ordering::SeqCst);
    }
    pub fn request_stop(&self) {
        self.control.store(STOP, Ordering::SeqCst);
    }
    /// Queues manual retakes of planes already taken in the capture that is
    /// running (`sequence`): taken between planes like error correction's
    /// own (h-retake), or, while retakes after the capture run, added to
    /// them. Planes already queued are not queued twice.
    pub fn queue_retakes(&self, sequence: u64, planes: &[u64]) -> Result<()> {
        let mut state = self.state.lock().unwrap();
        ensure!(
            state.sequence_id == sequence
                && matches!(state.phase, Phase::Capturing | Phase::Paused),
            "That capture is no longer running"
        );
        ensure!(
            state.capture_run && state.retakes_accepted,
            "This capture does not take manual retakes (a test shot, or RAWs kept on the card)"
        );
        ensure!(self.pending() != STOP, "Stop is already pending");
        let total = state.total as u64;
        ensure!(
            planes.iter().all(|p| (1..=total).contains(p)),
            "Choose planes 1-{total}"
        );
        for &p in planes {
            if !state.retake_queue.contains(&p) {
                state.retake_queue.push(p);
            }
        }
        state.revision += 1;
        Ok(())
    }
    pub fn pending(&self) -> u8 {
        self.control.load(Ordering::SeqCst)
    }
}
impl Drop for Worker {
    fn drop(&mut self) {
        self.request_stop();
        let (tx, _) = mpsc::sync_channel(1);
        let old = std::mem::replace(&mut self.tx, tx);
        drop(old);
        // Retire cooperatively in the owned worker. The GUI closes only after idle.
        if let Some(join) = self.join.take() {
            thread::spawn(move || {
                let _ = join.join();
            });
        }
    }
}
fn update(s: &Shared, f: impl FnOnce(&mut Snapshot)) {
    let mut state = s.lock().unwrap();
    f(&mut state);
    state.revision += 1;
}
fn phase(s: &Shared, p: Phase, message: impl Into<String>) {
    let message = message.into();
    update(s, |v| {
        if let Some(timing) = &mut v.timing {
            match p {
                Phase::Paused => timing.pause(Instant::now()),
                Phase::Capturing => timing.resume(Instant::now()),
                Phase::Complete | Phase::Stopped | Phase::Fault => timing.finish(Instant::now()),
                _ => {}
            }
        }
        if p == Phase::Fault {
            v.failure = Some(message.clone());
        }
        v.phase = p;
        v.message = message;
    });
}
fn preview(camera: &mut dyn Camera, s: &Shared) -> Result<u64> {
    let frame = camera.preview()?;
    let number = frame.frame;
    let mut state = s.lock().unwrap();
    if state
        .preview
        .as_ref()
        .is_some_and(|old| old.frame == number)
    {
        return Ok(number); // Re-reading the SDK cache cannot refresh its age.
    }
    state.preview = Some(Arc::new(frame));
    state.preview_at = Some(Instant::now());
    state.preview_generation += 1;
    state.preview_error = None;
    Ok(number)
}
fn refresh(camera: &mut dyn Camera, s: &Shared) -> Result<Value> {
    let status = camera.status()?;
    let position =
        property(&status, "FocusPositionCurrentValue").and_then(|v| u16::try_from(v).ok());
    let mut st = s.lock().unwrap();
    st.position = position;
    st.status = status.clone();
    drop(st);
    position.context("Camera did not return focus information; check the lens connection and MF mode, then reconnect")?;
    Ok(status)
}
fn connect_camera(
    factory: &Factory,
    camera: &mut Option<Box<dyn Camera>>,
    s: &Shared,
) -> Result<()> {
    ensure!(camera.is_none(), "Camera is already connected");
    phase(
        s,
        Phase::Connecting,
        "Connecting · preparing manual focus and RAW capture…",
    );
    // The ruling of the second review (review note d0878d38d): answerable
    // before the camera is touched, in the state and in the record.
    set_engaged(s, true);
    *camera = Some(factory()?);
    let opened = camera.as_mut().unwrap();
    opened.configure()?;
    refresh(opened.as_mut(), s)?;
    let mut identity = opened.identity();
    // The link the camera negotiated (round-3 performance plan, C1): a body
    // that falls back to USB 2.0 still works, at about half the capture
    // speed, and said nothing for four days.
    let usb = crate::ptp::camera_usb_speed_mbps();
    if let Some(speed) = usb {
        identity["usb_speed_mbps"] = json!(speed);
    }
    update(s, |v| {
        v.connected = true;
        v.connected_at = Some(Instant::now());
        v.capture_run = false;
        v.connection_generation += 1;
        v.standby_at = None;
        v.failure = None;
        v.not_answering = None;
        v.exposure_uncertain = false;
        v.identity = identity;
        v.lens_restored = None;
        v.phase = Phase::Ready;
        v.message = if v.status["capture_destination"] == "host-pc" {
            if v.status["pixel_shift_shots"] == 4 {
                "Connected · A7CR four-shot pixel shift saves to the PC"
            } else {
                "Connected · RAW saves to the PC"
            }
        } else {
            "Connected · RAW captures stay on the SD card"
        }
        .into();
        if let Some(set) = connect_settings_note(&v.identity) {
            v.message = format!("{} · {set}", v.message);
        }
        if let Some(warning) = usb.and_then(usb_link_warning) {
            v.message = format!("{} · {warning}", v.message);
        }
        v.suggestion = None;
        v.timing = None;
    });
    key_lens_stores(s);
    Ok(())
}
/// H30: the capture-mode settings the bridge set on the camera at connect
/// (`identity.connect_settings`), as words, or `None` when it set none.
pub fn connect_settings_note(identity: &Value) -> Option<String> {
    let set: Vec<String> = identity["connect_settings"]
        .as_array()?
        .iter()
        .map(|s| {
            format!(
                "{} {} to {}",
                s["name"].as_str().unwrap_or("setting"),
                s["from"],
                s["to"]
            )
        })
        .collect();
    (!set.is_empty()).then(|| {
        format!(
            "set on the camera: {} (put back at disconnect)",
            set.join(", ")
        )
    })
}
/// An FNumber value as the camera writes it (560 is f/5.6, 4500 f/45).
fn f_label(f_number: u64) -> String {
    let tenths = f_number / 10;
    if tenths.is_multiple_of(10) {
        format!("f/{}", tenths / 10)
    } else {
        format!("f/{}.{}", tenths / 10, tenths % 10)
    }
}
/// A pixel-shift interval (0xd23b) in words: 65535 is the camera's shortest.
fn interval_label(interval: u64) -> String {
    if interval == 65535 {
        "shortest".into()
    } else {
        format!("{interval} s")
    }
}
/// What to tell the user about a camera link slower than USB 3, or `None`.
pub fn usb_link_warning(speed_mbps: u32) -> Option<String> {
    (speed_mbps < crate::ptp::USB3_MBPS).then(|| {
        format!(
            "Slow camera link: USB {speed_mbps} Mbit/s, not USB 3. Each RAW reaches the Pi {} {}",
            "several times slower and a plane takes about twice as long.",
            "Push the cable fully into a blue port and the camera, or use a USB 3 data cable"
        )
    })
}

fn wake_camera(
    rig: &RigPower,
    factory: &Factory,
    camera: &mut Option<Box<dyn Camera>>,
    s: &Shared,
) -> Result<()> {
    ensure!(camera.is_none(), "Camera is already connected");
    supply_on(rig, s)?;
    connect_camera(factory, camera, s)
}
/// Switches the camera's plug on and waits up to 30 s for the camera on USB.
fn supply_on(rig: &RigPower, s: &Shared) -> Result<()> {
    set_engaged(s, true);
    rig.set(Outlet::Camera, true)?;
    phase(
        s,
        Phase::Connecting,
        "Camera supply on · waiting for the A7CR over USB…",
    );
    let end = Instant::now() + Duration::from_secs(30);
    while rig.camera_usb_count()? != 1 {
        ensure!(
            Instant::now() < end,
            "Camera supply is on but the A7CR did not appear over USB. Check its physical switch and USB Remote Shoot mode"
        );
        thread::sleep(Duration::from_millis(200));
    }
    Ok(())
}
/// Camera-safe (2026-12-11; brief `camera-safe`): after a command failed.
/// With managed power (plugs configured and "manage power" on), a camera
/// that is not answering is let go and its plug switched off: a connect that
/// failed, or a fault after which the camera gives no status when asked once.
/// The next connect request switches it on and connects afresh; nothing here
/// switches it on, so a request costs at most one power cycle. Without
/// managed power nothing changes but the words: a failed connect or status
/// read says the camera must be switched off and on by hand. RAWs already
/// in the host's memory are not touched.
fn camera_safe(
    rig: Option<&RigPower>,
    camera: &mut Option<Box<dyn Camera>>,
    s: &Shared,
    failed: Failed,
    error: &anyhow::Error,
) {
    let managed = rig.filter(|_| s.lock().unwrap().manage_power);
    // A RAW left in the host's memory refuses the connect before the camera
    // is touched: that says nothing about the camera.
    let refused_before = error
        .chain()
        .any(|e| e.is::<crate::transfer::UnboundRaw>() || e.is::<crate::transfer::BeforeCamera>());
    let silent = match (failed, managed) {
        (Failed::Connect, _) => !refused_before,
        (Failed::Status, None) => true,
        (Failed::Fault, None) => false,
        // Asked once: a camera that answers is left as the fault left it.
        (Failed::Status | Failed::Fault, Some(_)) => {
            s.lock().unwrap().phase == Phase::Fault
                && camera.as_mut().is_some_and(|c| c.status().is_err())
        }
    };
    if !silent {
        return;
    }
    let Some(rig) = managed else {
        update(s, |v| {
            let error = v.failure.clone().unwrap_or_else(|| v.message.clone());
            let words = NotAnswering::ByHand.words(&error, None);
            v.not_answering = Some(NotAnswering::ByHand);
            v.failure = Some(words.clone());
            v.message = words;
        });
        return;
    };
    // The plug first; then the connection, so the next connect cannot meet
    // the old bridge (rig day 2, case d2: a faulted connection outlived the
    // cut and only a restart cleared it). If the plug could not be switched,
    // the camera may still be busy: the bridge is let go and never ended.
    let cut = rig
        .set(Outlet::Camera, false)
        .err()
        .map(|e| format!("{e:#}"));
    if cut.is_none() {
        set_engaged(s, false);
    }
    if cut.is_none()
        && let Some(c) = camera.as_mut()
    {
        c.release_after_cut(BRIDGE_AFTER_CUT);
    }
    *camera = None;
    update(s, |v| {
        let error = v.failure.clone().unwrap_or_else(|| v.message.clone());
        let kind = if cut.is_none() {
            NotAnswering::PowerCut
        } else {
            NotAnswering::CutFailed
        };
        let words = kind.words(&error, cut.as_deref());
        v.not_answering = Some(kind);
        if cut.is_some() {
            v.power_error = cut.clone();
        }
        v.connected = false;
        v.phase = Phase::Disconnected;
        v.preview = None;
        v.preview_at = None;
        v.preview_error = None;
        v.position = None;
        v.status = Value::Null;
        v.connection_generation += 1;
        v.failure = Some(words.clone());
        v.message = words;
    });
}
fn switch_camera_off(
    rig: &RigPower,
    camera: &mut Option<Box<dyn Camera>>,
    s: &Shared,
) -> Result<()> {
    if let Some(c) = camera.as_mut() {
        ensure!(
            rig.read(Outlet::Camera)?["on"] == true,
            "Camera outlet is already off; check its power source"
        );
        // H10: where the lens stands, for the next connect.
        let _ = refresh(c.as_mut(), s);
        remember_lens(s);
        c.standby()?;
        *camera = None;
        update(s, |v| {
            v.standby_at = Some(Instant::now());
            v.connected = false;
            v.preview = None;
            v.preview_at = None;
            v.preview_error = None;
            v.position = None;
            v.connection_generation += 1;
            if !matches!(v.phase, Phase::Complete | Phase::Stopped) {
                v.phase = Phase::Disconnected;
                v.status = Value::Null;
            }
        });
    }
    ensure!(
        s.lock()
            .unwrap()
            .standby_at
            .is_some_and(|t| t.elapsed() < Duration::from_secs(90))
            && rig.camera_usb_count()? == 0,
        "Connect the camera first so Strehl can confirm standby before cutting power"
    );
    rig.set(Outlet::Camera, false)?;
    set_engaged(s, false);
    Ok(())
}
fn run(
    factory: Factory,
    rx: mpsc::Receiver<Envelope>,
    s: Shared,
    control: Arc<AtomicU8>,
    power: Option<Arc<RigPower>>,
) {
    let mut camera: Option<Box<dyn Camera>> = None;
    let mut last_status = Instant::now();
    loop {
        match rx.recv_timeout(Duration::from_millis(120)) {
            Ok(envelope) => {
                // Only a command no longer the pending one is dropped; a state
                // change after its send does not make it stale.
                if s.lock().unwrap().pending_revision != Some(envelope.revision) {
                    update(&s, |v| {
                        v.command_pending = false;
                        v.pending_revision = None;
                        v.message =
                            "That command used an older state. Check the preview and try again."
                                .into();
                        finish_request(v, Some(v.message.clone()));
                    });
                    continue;
                }
                if let Action::ReadMark(reply) = envelope.action {
                    let position = (|| {
                        let cam = camera.as_mut().context("Connect a camera to mark focus")?;
                        refresh(cam.as_mut(), &s)?;
                        s.lock()
                            .unwrap()
                            .position
                            .context("Focus position unavailable")
                    })();
                    update(&s, |v| {
                        v.command_pending = false;
                        v.pending_revision = None;
                    });
                    let _ = reply.send(position.map_err(|e| format!("{e:#}")));
                    continue;
                }
                if let Action::CleanStop(reply) = envelope.action {
                    let words = clean_stop(power.as_deref(), &mut camera, &s);
                    update(&s, |v| {
                        v.command_pending = false;
                        v.pending_revision = None;
                    });
                    let _ = reply.send(words);
                    continue;
                }
                if let Action::CameraProperties(reply) = envelope.action {
                    let properties = (|| {
                        ensure!(
                            s.lock().unwrap().phase.can_edit(),
                            "The camera's properties are read when it is ready, not while a sequence runs"
                        );
                        camera
                            .as_mut()
                            .context("Connect the camera first")?
                            .camera_properties()
                    })();
                    update(&s, |v| {
                        v.command_pending = false;
                        v.pending_revision = None;
                    });
                    let _ = reply.send(properties.map_err(|e| format!("{e:#}")));
                    continue;
                }
                // Camera-safe (review finding 1): a request that switches the
                // camera on or connects it pauses the cut a dead run is owed,
                // and drops it once the camera is taken back.
                let claims = matches!(
                    envelope.action,
                    Action::Connect
                        | Action::Recover { .. }
                        | Action::Scheduled { .. }
                        | Action::Followup { .. }
                        | Action::Power {
                            device: Outlet::Camera,
                            on: true
                        }
                );
                let claim = claims.then(|| s.lock().unwrap().holds.clone()).flatten();
                if let Some(h) = &claim {
                    h.camera_claim();
                }
                let scheduled_reply = if let Action::Scheduled { reply, .. } = &envelope.action {
                    Some(reply.clone())
                } else {
                    None
                };
                let result = (|| -> Result<()> {
                    match envelope.action {
                        Action::ReadMark(_)
                        | Action::CameraProperties(_)
                        | Action::CleanStop(_) => {
                            unreachable!()
                        }
                        Action::Connect => {
                            connect_camera(&factory, &mut camera, &s)?;
                            if let Some(c) = camera.as_mut() {
                                restore_lens(c.as_mut(), &s);
                            }
                        }
                        Action::PowerPlan(enabled) => {
                            ensure!(power.is_some(), "Studio outlets are not configured");
                            // Camera-safe: while managed power is on, a record
                            // has the plugs switched off if this host dies.
                            let holds = s.lock().unwrap().holds.clone();
                            if let Some(holds) = holds {
                                holds.guard_power(enabled).context(
                                    "Managed power needs its record that switches the plugs off if this host stops",
                                )?;
                                // Review finding 1: switched on by a request, it
                                // replaces a dead run's unpaid cut.
                                if enabled {
                                    holds.drop_power_debt();
                                    holds.set_power_engaged(s.lock().unwrap().camera_engaged);
                                }
                            }
                            update(&s, |v| {
                                v.manage_power = enabled;
                                if !enabled {
                                    clear_by_hand(v);
                                }
                            });
                            // The root's addition: kept across restarts.
                            let file = s.lock().unwrap().managed_power_file.clone();
                            if let Some(file) = file
                                && let Err(e) = crate::receiver::save_json(
                                    &file,
                                    &json!({"manage_power": enabled}),
                                )
                            {
                                update(&s, |v| {
                                    v.power_error = Some(format!(
                                        "Managed power is {} but was not kept for the next start: {e:#}",
                                        if enabled { "on" } else { "off" }
                                    ))
                                });
                            }
                        }
                        Action::ErrorCorrection {
                            enabled,
                            max_retakes,
                        } => {
                            update(&s, |v| {
                                v.error_correction = enabled;
                                v.max_retakes = max_retakes.min(MAX_RETAKES_LIMIT);
                            });
                        }
                        Action::Followup { planes, pass } => {
                            if camera.is_none() {
                                // Managed power switched the camera off after
                                // the capture: wake it, keeping the run's
                                // record (connecting starts a fresh one).
                                let (timing, phase) = {
                                    let v = s.lock().unwrap();
                                    (v.timing.clone(), v.phase.clone())
                                };
                                wake_camera(
                                    power.as_deref().context("Connect the camera first")?,
                                    &factory,
                                    &mut camera,
                                    &s,
                                )?;
                                update(&s, |v| {
                                    v.timing = timing;
                                    v.capture_run = true;
                                    v.phase = phase;
                                });
                            }
                            let options = if s.lock().unwrap().manage_power {
                                StackPower::managed()
                            } else {
                                StackPower::default()
                            };
                            run_stack(
                                &mut camera,
                                &s,
                                &control,
                                power.as_deref(),
                                StackRun {
                                    plan: Plan::default(),
                                    root: PathBuf::new(),
                                    positions: None,
                                    options,
                                    warmup: power.as_ref().map_or(0, |rig| rig.warmup_seconds()),
                                    kind: PositionsKind::Positions,
                                    shutters: None,
                                    followup: Some((planes, pass)),
                                },
                            )?;
                        }
                        Action::Power { device, on } => {
                            let rig = power
                                .as_deref()
                                .context("Studio outlets are not configured")?;
                            // `Ok(true)`: the camera was cut without standby.
                            let result = (|| -> Result<bool> {
                                match device {
                                    Outlet::Light => {
                                        rig.set(device, on)?;
                                    }
                                    Outlet::Camera if on => {
                                        wake_camera(rig, &factory, &mut camera, &s)?;
                                        if let Some(c) = camera.as_mut() {
                                            restore_lens(c.as_mut(), &s);
                                        }
                                    }
                                    Outlet::Camera => {
                                        return shut_down_camera(rig, &mut camera, &s);
                                    }
                                }
                                Ok(false)
                            })();
                            let cut_without_standby = matches!(result, Ok(true));
                            let result = result.map(|_| ());
                            update(&s, |v| {
                                v.power_error = result.as_ref().err().map(|e| format!("{e:#}"));
                                if result.is_ok()
                                    && device == Outlet::Camera
                                    && !on
                                    && !cut_without_standby
                                {
                                    v.message = "Camera shut down · supply off".into();
                                }
                            });
                            // An outlet failure is separate from a camera/RAW failure. A rejected
                            // light request must not put a disconnected camera into recovery.
                            let connecting = s.lock().unwrap().phase == Phase::Connecting;
                            if let Err(error) = result
                                && device == Outlet::Camera
                                && (camera.is_some() || connecting)
                            {
                                phase(
                                    &s,
                                    if camera.is_some() {
                                        Phase::Fault
                                    } else {
                                        Phase::Disconnected
                                    },
                                    format!("{error:#}"),
                                );
                                update(&s, |v| v.connected = camera.is_some());
                                // Camera-safe: switched on, it did not connect.
                                if on && connecting {
                                    camera_safe(
                                        Some(rig),
                                        &mut camera,
                                        &s,
                                        Failed::Connect,
                                        &error,
                                    );
                                }
                            }
                        }
                        Action::Disconnect => {
                            phase(
                                &s,
                                Phase::Disconnecting,
                                "Disconnecting · restoring camera settings…",
                            );
                            if let Some(opened) = camera.as_mut() {
                                let _ = refresh(opened.as_mut(), &s);
                                remember_lens(&s);
                                let result = opened.disconnect()?;
                                // Release is complete even if settings could not
                                // safely be restored. A pending release retains
                                // the owner so another bridge cannot race it.
                                camera = None;
                                ensure!(
                                    result["restored"] == true,
                                    "Camera settings were not fully restored: {result}"
                                );
                            }
                            update(&s, |v| {
                                v.connected = false;
                                v.capture_run = false;
                                v.phase = Phase::Disconnected;
                                v.preview = None;
                                v.preview_at = None;
                                v.position = None;
                                v.status = Value::Null;
                                v.total = 0;
                                v.completed = 0;
                                v.timing = None;
                                v.samples.clear();
                                v.suggestion = None;
                                v.message = "Disconnected".into();
                                if !v.exposure_uncertain {
                                    v.failure = None;
                                    v.not_answering = None;
                                }
                            });
                        }
                        Action::Recover {
                            acknowledge_uncertain,
                        } => {
                            let before = s.lock().unwrap().clone();
                            ensure!(
                                !before.exposure_uncertain || acknowledge_uncertain,
                                "Inspect the uncertain exposure before reconnecting"
                            );
                            phase(
                                &s,
                                Phase::Recovering,
                                "Reconnecting camera · releasing the previous connection…",
                            );
                            if let Some(opened) = camera.as_mut() {
                                opened.disconnect()?;
                                camera = None;
                            }
                            // Camera-safe: managed power switched a camera that
                            // stopped answering off; this request switches it
                            // on again (as Connect does) and connects afresh.
                            if let Some(rig) = power.as_deref().filter(|r| {
                                (before.manage_power || before.not_answering.is_some())
                                    && r.status()["camera"]["on"] == false
                            }) {
                                supply_on(rig, &s)?;
                                phase(
                                    &s,
                                    Phase::Recovering,
                                    "Reconnecting camera · releasing the previous connection…",
                                );
                            }
                            // Review note d0878d38d: answerable before the camera
                            // is touched, in the record too.
                            set_engaged(&s, true);
                            camera = Some(factory()?);
                            let opened = camera.as_mut().unwrap();
                            opened.configure()?;
                            refresh(opened.as_mut(), &s)?;
                            let identity = opened.identity();
                            update(&s, |v| {
                                if identity != before.identity {
                                    v.connection_generation += 1;
                                }
                                v.identity = identity;
                                v.connected = true;
                                v.capture_run = false;
                                v.phase = Phase::Ready;
                                if v.power_error == before.failure
                                    || before.not_answering == Some(NotAnswering::CutFailed)
                                {
                                    v.power_error = None;
                                }
                                v.failure = None;
                                v.not_answering = None;
                                v.exposure_uncertain = false;
                                v.preview = None;
                                v.preview_at = None;
                                v.preview_error = None;
                                v.message = format!(
                                    "Camera reconnected · previous run: {} / {} confirmed. Review A/B marks; Start begins a new stack. RAWs and journal kept.",
                                    v.completed, v.total
                                );
                                if let Some(set) = connect_settings_note(&v.identity) {
                                    v.message = format!("{} · {set}", v.message);
                                }
                            });
                            control.store(RUN, Ordering::SeqCst);
                        }
                        Action::PixelShift { shots } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "Finish the sequence before changing capture mode"
                            );
                            let c = camera.as_mut().context("Connect a camera first")?;
                            c.set_pixel_shift(shots)?;
                            refresh(c.as_mut(), &s)?;
                            update(&s, |v| {
                                v.timing = None;
                                v.message = format!(
                                    "{shots} RAW{} per focal plane",
                                    if shots == 1 { "" } else { "s" }
                                );
                            });
                        }
                        Action::Move { target, settle_ms } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "Focus movement is locked while a sequence is active"
                            );
                            phase(&s, Phase::Moving, format!("Moving to {target}…"));
                            let c = camera.as_mut().context("Connect a camera first")?;
                            s.lock().unwrap().preview_at = None;
                            let end = manual_focus(c.as_mut(), &s, target, settle_ms)?;
                            refresh(c.as_mut(), &s)?;
                            remember_lens(&s);
                            if let Err(error) = preview(c.as_mut(), &s) {
                                s.lock().unwrap().preview_error = Some(error.to_string());
                            }
                            phase(
                                &s,
                                Phase::Ready,
                                end.unwrap_or_else(|| "Focus settled".into()),
                            );
                        }
                        Action::Inspect {
                            target,
                            approach_from,
                            settle_ms,
                        } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "A sequence is already active"
                            );
                            phase(
                                &s,
                                Phase::Moving,
                                "Approaching the focus mark in the capture direction…",
                            );
                            let c = camera.as_mut().context("Connect a camera first")?;
                            s.lock().unwrap().preview_at = None;
                            let short = manual_focus(c.as_mut(), &s, approach_from, settle_ms)?;
                            let end = manual_focus(c.as_mut(), &s, target, settle_ms)?;
                            refresh(c.as_mut(), &s)?;
                            remember_lens(&s);
                            if let Err(error) = preview(c.as_mut(), &s) {
                                s.lock().unwrap().preview_error = Some(error.to_string());
                            }
                            let message = match (short, end) {
                                (_, Some(end)) => end,
                                (Some(short), None) => format!(
                                    "{short}; the mark was approached from there, short of the Approach distance"
                                ),
                                (None, None) => {
                                    "Focus mark approached in the capture direction".into()
                                }
                            };
                            phase(&s, Phase::Ready, message);
                        }
                        Action::Magnify { ratio, x, y } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "Camera magnifier is locked during capture"
                            );
                            let c = camera.as_mut().context("Connect a camera first")?;
                            phase(&s, Phase::Moving, "Changing the camera focus magnifier…");
                            c.magnify(ratio, x, y)?;
                            refresh(c.as_mut(), &s)?;
                            phase(&s, Phase::Ready, "Camera focus magnifier updated");
                        }
                        Action::Capture {
                            plan,
                            root,
                            positions,
                            keep_power_on,
                            kind,
                            shutters,
                        } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "A sequence is already active"
                            );
                            let mut options = if s.lock().unwrap().manage_power {
                                StackPower::managed()
                            } else {
                                StackPower::default()
                            };
                            if keep_power_on {
                                options.light_off = false;
                                options.camera_off = false;
                            }
                            run_stack(
                                &mut camera,
                                &s,
                                &control,
                                power.as_deref(),
                                StackRun {
                                    plan,
                                    root,
                                    positions,
                                    options,
                                    warmup: power.as_ref().map_or(0, |rig| rig.warmup_seconds()),
                                    kind,
                                    shutters,
                                    followup: None,
                                },
                            )?;
                        }
                        Action::Scheduled { recipe, root, .. } => {
                            if control.load(Ordering::SeqCst) == STOP {
                                phase(
                                    &s,
                                    Phase::Stopped,
                                    "Scheduled stack stopped before starting",
                                );
                                return Ok(());
                            }
                            if camera.is_none() {
                                if recipe.power.wake_camera {
                                    wake_camera(
                                        power.as_deref().context("Camera outlet unavailable")?,
                                        &factory,
                                        &mut camera,
                                        &s,
                                    )?;
                                } else {
                                    connect_camera(&factory, &mut camera, &s)?;
                                }
                            }
                            let c = camera.as_mut().context("Camera missing")?.as_mut();
                            let current = refresh(c, &s)?;
                            ensure!(
                                current["model"] == recipe.model
                                    && property(&current, "FNumber") == Some(recipe.aperture),
                                "Camera model or aperture differs from the scheduled stack"
                            );
                            if current["pixel_shift_shots"].as_u64().unwrap_or(1)
                                != recipe.shots as u64
                            {
                                c.set_pixel_shift(recipe.shots)?;
                            }
                            if property(&current, "IsoSensitivity") != Some(recipe.iso)
                                || property(&current, "ShutterSpeed") != Some(recipe.shutter)
                            {
                                c.set_exposure(recipe.iso, recipe.shutter)?;
                            }
                            let current = refresh(c, &s)?;
                            ensure!(
                                current["pixel_shift_shots"].as_u64().unwrap_or(1)
                                    == recipe.shots as u64
                                    && property(&current, "IsoSensitivity") == Some(recipe.iso)
                                    && property(&current, "ShutterSpeed") == Some(recipe.shutter)
                                    && property(&current, "FNumber") == Some(recipe.aperture),
                                "Scheduled exposure or pixel-shift mode was not confirmed"
                            );
                            // C8: a scheduled stack proceeds past `ask` holds
                            // with their reminder.
                            if let Some(h) = s.lock().unwrap().holds.clone() {
                                h.set_next(Vec::new(), true);
                            }
                            run_stack(
                                &mut camera,
                                &s,
                                &control,
                                power.as_deref(),
                                StackRun {
                                    plan: recipe.plan,
                                    root,
                                    positions: None,
                                    options: recipe.power,
                                    warmup: recipe.warmup_seconds,
                                    kind: PositionsKind::Positions,
                                    shutters: None,
                                    followup: None,
                                },
                            )?;
                        }
                        Action::Exposure { iso, shutter } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "Finish the sequence before changing exposure"
                            );
                            let c = camera.as_mut().context("Connect a camera first")?;
                            c.set_exposure(iso, shutter)?;
                            refresh(c.as_mut(), &s)?;
                            update(&s, |v| {
                                v.timing = None;
                                v.message = "Exposure updated".into();
                            });
                        }
                        Action::Aperture { f_number } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "Finish the sequence before changing the aperture"
                            );
                            let c = camera.as_mut().context("Connect a camera first")?;
                            c.set_aperture(f_number)?;
                            refresh(c.as_mut(), &s)?;
                            update(&s, |v| {
                                v.message = format!("Aperture {}", f_label(f_number));
                            });
                        }
                        Action::PixelShiftInterval { interval } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "Finish the sequence before changing the pixel-shift interval"
                            );
                            let c = camera.as_mut().context("Connect a camera first")?;
                            c.set_pixel_shift_interval(interval)?;
                            refresh(c.as_mut(), &s)?;
                            update(&s, |v| {
                                v.message =
                                    format!("Pixel-shift interval {}", interval_label(interval));
                            });
                        }
                        Action::Scan { plan, roi } => {
                            ensure!(
                                s.lock().unwrap().phase.can_edit(),
                                "A sequence is already active"
                            );
                            scan(
                                camera.as_mut().context("Connect a camera first")?.as_mut(),
                                &s,
                                &control,
                                plan,
                                roi,
                            )?;
                        }
                        Action::Export { folder } => {
                            ensure!(
                                !s.lock().unwrap().phase.active(),
                                "Finish the run before exporting metadata"
                            );
                            let source = s
                                .lock()
                                .unwrap()
                                .journal
                                .clone()
                                .context("No run metadata yet")?;
                            let target = journal::export(&source, &folder)?;
                            update(&s, |v| {
                                v.message = format!("Metadata copied to {}", target.display())
                            });
                        }
                    }
                    Ok(())
                })();
                if let Err(ref error) = result {
                    let failed = if matches!(
                        s.lock().unwrap().phase,
                        Phase::Connecting | Phase::Recovering
                    ) {
                        Failed::Connect
                    } else {
                        Failed::Fault
                    };
                    update(&s, |v| {
                        if camera.is_none() {
                            v.phase = Phase::Disconnected;
                            v.preview = None;
                            v.preview_at = None;
                            v.position = None;
                            v.failure = Some(format!("{error:#}"));
                        } else if v.phase.active() {
                            v.phase = Phase::Fault;
                            v.failure = Some(format!("{error:#}"));
                            if let Some(timing) = &mut v.timing {
                                timing.finish(Instant::now());
                            }
                        }
                        v.connected = camera.is_some();
                        v.message = format!("{error:#}");
                    });
                    camera_safe(power.as_deref(), &mut camera, &s, failed, error);
                }
                if let Some(h) = claim {
                    h.camera_claim_end(s.lock().unwrap().connected);
                }
                update(&s, |v| {
                    v.command_pending = false;
                    v.pending_revision = None;
                    finish_request(v, result.as_ref().err().map(|e| format!("{e:#}")));
                });
                if let Some(reply) = scheduled_reply {
                    let _ = reply.send(
                        result
                            .map(|()| s.lock().unwrap().phase.clone())
                            .map_err(|e| format!("{e:#}")),
                    );
                }
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => break,
            Err(mpsc::RecvTimeoutError::Timeout) => {
                // The by-hand line follows the plug (the status thread's
                // reading; no request).
                if s.lock().unwrap().plug_on_by_hand
                    && power
                        .as_deref()
                        .is_some_and(|rig| rig.status()["camera"]["on"] == false)
                {
                    clear_by_hand(&mut s.lock().unwrap());
                }
                if let Some(c) = camera.as_mut() {
                    if s.lock().unwrap().phase == Phase::Fault {
                        // Camera-safe: a faulted camera whose plug now reads
                        // off is let go, so Connect can switch it on afresh.
                        if power
                            .as_deref()
                            .is_some_and(|rig| rig.status()["camera"]["on"] == false)
                        {
                            let_go_unpowered(&mut camera, &s);
                        }
                        continue;
                    }
                    if let Err(e) = preview(c.as_mut(), &s) {
                        s.lock().unwrap().preview_error =
                            Some(format!("Live preview unavailable: {e:#}"));
                    }
                    if last_status.elapsed() > Duration::from_secs(2) {
                        if let Err(e) = refresh(c.as_mut(), &s) {
                            phase(&s, Phase::Fault, format!("Camera status failed: {e}"));
                            camera_safe(power.as_deref(), &mut camera, &s, Failed::Status, &e);
                        }
                        last_status = Instant::now();
                    }
                }
            }
        }
    }
    if let Some(mut c) = camera {
        let _ = c.disconnect();
    }
}

fn checkpoint(c: &mut dyn Camera, s: &Shared, control: &AtomicU8, resume: Phase) -> Result<bool> {
    let mut paused = false;
    while control.load(Ordering::SeqCst) == PAUSE {
        if !paused {
            c.finish_transfers()?;
            phase(
                s,
                Phase::Paused,
                "Paused · current operation completed; no further exposures",
            );
            paused = true;
        }
        if let Err(e) = preview(c, s) {
            s.lock().unwrap().preview_error = Some(e.to_string());
        }
        thread::sleep(Duration::from_millis(100));
    }
    if control.load(Ordering::SeqCst) == STOP {
        return Ok(false);
    }
    if paused {
        phase(s, resume, "Resuming from the next operation…");
    }
    Ok(true)
}

struct StackRun {
    plan: Plan,
    root: PathBuf,
    positions: Option<Vec<u16>>,
    options: StackPower,
    warmup: u32,
    kind: PositionsKind,
    shutters: Option<Vec<u64>>,
    /// Manual retakes of the last capture's planes (`plan`, `root` and
    /// `positions` unused: the run's own manifest says them), or a pass of
    /// another exposure over them.
    followup: Option<(Vec<u64>, Option<Pass>)>,
}
fn run_stack(
    camera: &mut Option<Box<dyn Camera>>,
    s: &Shared,
    control: &AtomicU8,
    rig: Option<&RigPower>,
    run: StackRun,
) -> Result<()> {
    let p = run.options;
    ensure!(
        !p.uses_plugs() || rig.is_some(),
        "Studio outlets are not configured"
    );
    if p.camera_off {
        ensure!(
            s.lock().unwrap().identity["hello"]["power_off_protocol"] == 1,
            "This camera cannot confirm an orderly power-off"
        );
    }
    let lamp = rig.filter(|_| p.light_on).map(|r| (r, run.warmup));
    ensure!(
        !run.kind.not_a_stack() || run.positions.is_some(),
        "A test shot is one focus position"
    );
    if let (Some(positions), Some(shutters)) = (&run.positions, &run.shutters) {
        ensure!(
            positions.len() == shutters.len(),
            "One shutter for each focus position"
        );
    }
    let explicit = run.positions.map(|positions| Explicit {
        positions,
        kind: run.kind,
        shutters: run.shutters,
    });
    let c = camera.as_mut().context("Connect a camera first")?.as_mut();
    let camera_on = rig.and_then(RigPower::camera_on_for);
    update(s, |v| {
        v.starting = None;
        v.camera_on = camera_on;
    });
    match run.followup {
        Some((planes, pass)) => followup(c, s, control, planes, pass, lamp)?,
        None => {
            let settings = s.lock().unwrap().program.clone();
            capture_program(
                c, s, control, run.plan, run.root, explicit, lamp, rig, &settings,
            )?
        }
    }
    remember_lens(s);
    // Both writes follow the final durable journal receipt. Attempt the other
    // requested outlet even if the first reports a fault.
    if let Some(rig) = rig.filter(|_| p.light_off || p.camera_off) {
        let light = if p.light_off {
            rig.set(Outlet::Light, false).map(|_| ())
        } else {
            Ok(())
        };
        let body = if p.camera_off {
            switch_camera_off(rig, camera, s)
        } else {
            Ok(())
        };
        let errors: Vec<_> = [light, body]
            .into_iter()
            .filter_map(|r| r.err().map(|e| format!("{e:#}")))
            .collect();
        update(s, |v| {
            v.power_error = (!errors.is_empty()).then(|| errors.join(". "))
        });
        ensure!(
            errors.is_empty(),
            "Capture saved; studio power needs attention: {}",
            errors.join(". ")
        );
    }
    Ok(())
}
/// Focus positions given with a capture: a burst, retakes or a test shot.
struct Explicit {
    positions: Vec<u16>,
    /// A test shot (H2: one position) or a survey (W8b), journalled with
    /// its `capture_kind`.
    kind: PositionsKind,
    /// A shutter per position (plan X1), else the camera's own.
    shutters: Option<Vec<u64>>,
}

/// The exposure a group is taken at (plan X3): `base` at the run's own
/// shutter, or a named tier at a commanded one. Recorded with the group in
/// the journal (`tier`, `exposure`; see `impl/tiers.md`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Tier {
    pub name: &'static str,
    /// `None`: the run's first shutter.
    pub shutter: Option<u64>,
}

impl Tier {
    pub const BASE: Self = Self {
        name: "base",
        shutter: None,
    };
    /// "base", "highlight" or "shadow".
    pub fn named(name: &str, shutter: u64) -> Result<Self> {
        let name = match name {
            "base" => "base",
            "highlight" => "highlight",
            "shadow" => "shadow",
            _ => anyhow::bail!("A pass is base, highlight or shadow"),
        };
        Ok(Self {
            name,
            shutter: Some(shutter),
        })
    }
}

/// A pass over planes of an ended capture at another exposure (`queue_pass`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Pass {
    pub tier: Tier,
}

/// A plane's base tier: a positions run's own shutter for it (plan X1),
/// else the run's.
fn own_tier(shutters: Option<&[u64]>, ordinal: usize) -> Tier {
    match shutters.and_then(|v| v.get(ordinal)) {
        Some(&shutter) => Tier {
            name: "base",
            shutter: Some(shutter),
        },
        None => Tier::BASE,
    }
}

/// Sets the camera's shutter (ISO as it is), journalled; nothing when it is
/// already there.
fn set_shutter(
    c: &mut dyn Camera,
    s: &Shared,
    log: &mut Journal,
    ordinal: usize,
    shutter: u64,
) -> Result<()> {
    let status = refresh(c, s)?;
    if property(&status, "ShutterSpeed") == Some(shutter) {
        return Ok(());
    }
    let iso = property(&status, "IsoSensitivity").context("The camera reports no ISO")?;
    log.record(
        "exposure_intent",
        json!({"ordinal":ordinal,"iso":iso,"shutter":shutter}),
    )?;
    c.set_exposure(iso, shutter)?;
    let after = refresh(c, s)?;
    ensure!(
        property(&after, "ShutterSpeed") == Some(shutter),
        "The camera did not take the commanded shutter; sequence stopped"
    );
    log.record(
        "exposure_complete",
        json!({"ordinal":ordinal,"iso":iso,"shutter":shutter}),
    )?;
    Ok(())
}

/// The highlight groups of the plane just taken (plan X3; a ladder of up to
/// three, survey N13): for each, its shutter set and the same plane number
/// taken again; then the shutter set back. The lens stays where it is until
/// the last group's last exposure is in the camera, then goes on to `next`
/// as a base group's does (H2: about 1.2 s a highlight plane). The last
/// (shortest) group's record; `None` when the run was stopped.
#[allow(clippy::too_many_arguments)]
fn highlight_group(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    ordinal: usize,
    target: u16,
    base: &Value,
    highlight: &crate::model::Highlight,
    next: Option<(u16, u32)>,
) -> Result<Option<Value>> {
    let back = property(ctx.initial, "ShutterSpeed").context("The run has no shutter")?;
    let shutters: Vec<u64> = highlight.shutters().collect();
    let mut last_taken = None;
    for (i, &shutter) in shutters.iter().enumerate() {
        set_shutter(c, ctx.s, log, ordinal, shutter)?;
        c.retake_plane(plane_of(base));
        let tier = Tier {
            name: "highlight",
            shutter: Some(shutter),
        };
        // Only the last group lets the lens go on.
        let last = i + 1 == shutters.len();
        let taken = take_group(c, ctx, log, ordinal, target, next.filter(|_| last), tier)?;
        if taken.is_none() {
            set_shutter(c, ctx.s, log, ordinal, back)?;
            return Ok(None);
        }
        last_taken = taken;
    }
    set_shutter(c, ctx.s, log, ordinal, back)?;
    Ok(last_taken)
}

/// Survey N16: sites (2 x 2 quads of member 1, in the subject when the run
/// has one) at the pin in a plane's shortest highlight group, from which
/// one shorter group is taken. A few pinned quads are a speck the fusion
/// neutralises; this many are a glint the ladder did not hold.
pub const REACT_MIN_SITES: u64 = 64;

/// Survey N16: a shortest highlight group whose check is awaited.
#[derive(Clone, Debug)]
struct React {
    ordinal: usize,
    target: u16,
    plane: Option<u64>,
    group: String,
    shutter: u64,
    since: Instant,
}

/// The offered shutter about two stops shorter than `shutter` (strictly
/// shorter), from the camera's `ShutterSpeed` list in `status`.
fn react_shutter(status: &Value, shutter: u64) -> Option<u64> {
    let seconds = crate::timing::shutter_seconds(shutter)?;
    let want = seconds / 4.0;
    status["properties"]["ShutterSpeed"]["allowed"]
        .as_array()?
        .iter()
        .filter_map(Value::as_u64)
        .filter_map(|c| crate::timing::shutter_seconds(c).map(|t| (c, t)))
        .filter(|(_, t)| *t < seconds * 0.99)
        .min_by(|a, b| (a.1 / want).ln().abs().total_cmp(&(b.1 / want).ln().abs()))
        .map(|(c, _)| c)
}

/// Survey N16: the PC's checks of the shortest highlight groups awaited;
/// those still pinned ([`REACT_MIN_SITES`]) each get one shorter group,
/// returned with its shutter (once a plane). A check that does not come
/// within [`VERDICT_WAIT`] (or, lane capture-fixes, while the PC is seen
/// checking, [`VERDICT_BEHIND`]), or fails, is let go (nothing else waits
/// on it), with a `highlight_reaction` event that says so (survey
/// 2026-12-05 F2).
fn due_reactions(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    r: &mut Retakes,
) -> Result<Vec<(React, u64)>> {
    let s = ctx.s;
    let mut due = Vec::new();
    let mut i = 0;
    while i < r.reacting.len() {
        let answer = c.verdict(&r.reacting[i].group);
        // Lane capture-fixes: a late check is awaited as error correction's
        // are; the reason given when it is not is the same as before.
        let late = match &answer {
            Ok(None) => {
                let (group, since) = (r.reacting[i].group.clone(), r.reacting[i].since);
                match r.late(c, ctx, &group, since, true) {
                    Late::No => None,
                    Late::Awaited { waited, first } => {
                        if first {
                            log.record(
                                "check_awaited",
                                json!({"ordinal":r.reacting[i].ordinal,"group":group,
                                    "waited_s":waited.as_secs_f64(),
                                    "last_check_s":r.progress.map(|p| p.elapsed().as_secs_f64()),
                                    "for":"highlight reaction"}),
                            )?;
                        }
                        None
                    }
                    Late::Unanswered => Some(format!(
                        "its check did not come within {} s of the group",
                        VERDICT_BEHIND.as_secs()
                    )),
                    Late::Stopped(why) => Some(why),
                }
            }
            _ => None,
        };
        match answer {
            Ok(Some(v)) => {
                let a = r.reacting.remove(i);
                r.checked(&a.group);
                let pinned = v["pinned"].as_u64().unwrap_or(0);
                if pinned < REACT_MIN_SITES || !r.reacted.insert(a.ordinal) {
                    continue;
                }
                let status = refresh(c, s).unwrap_or(Value::Null);
                match react_shutter(&status, a.shutter) {
                    Some(shorter) => {
                        log.record(
                            "highlight_reaction",
                            json!({"ordinal":a.ordinal,"target":a.target,"group":a.group,
                                "pinned":pinned,"shutter":a.shutter,"shorter":shorter}),
                        )?;
                        due.push((a, shorter));
                    }
                    None => log.record(
                        "highlight_reaction",
                        json!({"ordinal":a.ordinal,"group":a.group,"pinned":pinned,
                            "shutter":a.shutter,"shorter":null,
                            "reason":"the camera offers no shorter shutter"}),
                    )?,
                }
                continue;
            }
            Ok(None) if late.is_none() => {}
            other => {
                let a = r.reacting.remove(i);
                let reason = match (other, late) {
                    (Err(e), _) => format!("its check failed: {e:#}"),
                    (_, Some(why)) => why,
                    _ => format!("no check from the PC within {} s", VERDICT_WAIT.as_secs()),
                };
                log.record("highlight_reaction", unanswered_reaction(&a, &reason))?;
                continue;
            }
        }
        i += 1;
    }
    Ok(due)
}

/// The journal's word for a reaction given up without a check.
fn unanswered_reaction(a: &React, reason: &str) -> Value {
    json!({"ordinal":a.ordinal,"target":a.target,"group":a.group,"shutter":a.shutter,
        "shorter":null,"pinned":null,"reason":reason})
}

/// Takes the shorter highlight groups [`due_reactions`] asked for: the
/// shutter set, the plane visited again through the approach as a retake
/// is, the group recorded under the plane's own number at tier
/// `highlight`, the shutter set back. `false` when the run was stopped.
fn react(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    r: &mut Retakes,
    due: Vec<(React, u64)>,
    next: Option<(u16, u32)>,
) -> Result<bool> {
    let back = property(ctx.initial, "ShutterSpeed").context("The run has no shutter")?;
    for (a, shorter) in due {
        set_shutter(c, ctx.s, log, a.ordinal, shorter)?;
        let o = Owed {
            ordinal: a.ordinal,
            target: a.target,
            plane: a.plane,
            group: a.group,
            retakes: 0,
            since: Instant::now(),
            manual: false,
        };
        let tier = Tier {
            name: "highlight",
            shutter: Some(shorter),
        };
        let went_on = retake(
            c,
            ctx,
            log,
            r,
            o,
            "its shortest highlight group still pinned",
            next,
            tier,
        )?;
        set_shutter(c, ctx.s, log, a.ordinal, back)?;
        if !went_on {
            return Ok(false);
        }
    }
    Ok(true)
}
/// A capture with neither warm-up nor sentinels: its program is its plan.
#[cfg(test)]
fn capture(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    plan: Plan,
    root: PathBuf,
    explicit: Option<Explicit>,
    managed: Option<(&RigPower, u32)>,
) -> Result<()> {
    capture_program(
        c,
        s,
        control,
        plan,
        root,
        explicit,
        managed,
        None,
        &ProgramSettings::off(),
    )
}

/// C1: a capture as the program the host runs. The plan's positions (or
/// the explicit ones) become the program's planes; a stack's program also
/// takes `settings`' warm-up and sentinel planes (explicit positions never
/// do). `rig`: the studio outlets, for the camera's time on.
#[allow(clippy::too_many_arguments)]
fn capture_program(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    plan: Plan,
    root: PathBuf,
    explicit: Option<Explicit>,
    managed: Option<(&RigPower, u32)>,
    rig: Option<&RigPower>,
    settings: &ProgramSettings,
) -> Result<()> {
    plan.validate()?;
    let run_kind = explicit.as_ref().map(|e| e.kind);
    // A test shot or a survey: never checked on the PC, nor retaken.
    let test = run_kind.is_some_and(|k| k.not_a_stack());
    // C8: holds go with stacks (a plan, a burst, retakes), not a test shot
    // or a calibration survey.
    let holds = if test {
        None
    } else {
        s.lock().unwrap().holds.clone()
    };
    let mut hold_refused: Option<String> = None;
    ensure!(
        run_kind != Some(PositionsKind::Test)
            || explicit.as_ref().is_some_and(|e| e.positions.len() == 1),
        "A test shot is one focus position"
    );
    let kind = run_kind.map_or("plan", |k| k.manifest_kind());
    let shutters = explicit.as_ref().and_then(|e| e.shutters.clone());
    let positions_run = explicit.is_some();
    let positions = match explicit {
        Some(e) => {
            validate_positions(&plan, &e.positions)?;
            e.positions
        }
        None => plan.positions()?,
    };
    // Fix round 2 of 2026-12-09: an outline drawn for another framing is
    // left out of this run's manifest (the engine would read it as this
    // capture's subject); the events say why.
    let mut plan = plan;
    let outline_left_out = plan.subject.as_ref().and_then(|o| {
        o.fits_positions(&positions)
            .err()
            .map(|why| json!({"reference_focus":o.reference_focus,"reason":why}))
    });
    if outline_left_out.is_some() {
        plan.subject = None;
    }
    let status = refresh(c, s)?;
    validate_exposure(&status)?;
    let host = status["capture_destination"] == "host-pc";
    let shots = status["pixel_shift_shots"].as_u64().unwrap_or(1);
    // H25: the camera takes sixteen over the tether, the engine has no
    // assembly for them yet; refused before any light, lens or shutter.
    ensure!(
        shots != 16,
        "Sixteen-shot groups cannot be stacked yet (the engine has no assembly for them); choose one or four RAWs per plane"
    );
    ensure!(
        matches!(shots, 1 | 4),
        "Unsupported number of RAWs per plane"
    );
    // Highlight groups (plan X3) are taken at the run's shot count.
    let highlight = plan.highlight.filter(|_| !positions_run);
    if let Some(h) = &highlight {
        ensure!(
            u64::from(h.shots) == shots,
            "Highlight groups take {} RAWs, the capture {shots}: set them alike",
            h.shots
        );
    }
    let program = if positions_run {
        Program::positions(&positions)
    } else {
        settings.validate()?;
        // Sentinels are numbered as their planes, which only the PC's
        // records carry: a stack kept on the card takes none.
        let mut settings = settings.clone();
        settings.sentinels.enabled &= host;
        Program::stack(&positions, highlight.as_ref(), &settings)
    };
    let frames = crate::capacity::plan_frames(positions.len(), shots, highlight.as_ref())
        + program.sentinel_groups() * shots as usize;
    ensure!(
        host || property(&status, "MediaSLOT1_RemainingNumber").is_some_and(|n| n >= frames as u64),
        "The card does not report enough remaining captures for this plan"
    );
    c.prepare_stack(frames, crate::capacity::raw_limit(&status))?;
    let initial_exposure = status.clone();
    // C8 (R3): `when` is judged over every shutter the run uses: its own,
    // a positions run's per position, its highlight groups'. Unknown if
    // any is.
    let longest = crate::hold::longest_shutter(
        std::iter::once(property(&initial_exposure, "ShutterSpeed"))
            .chain(shutters.iter().flatten().map(|&v| Some(v)))
            .chain(highlight.iter().flat_map(|h| h.shutters()).map(Some)),
    );
    // Session-hold round 2 (the root's decision 2): a hold kept from the
    // stack before is taken now, as the Start is pressed, so it stays through
    // the warm-ups; given back if this Start ends before its holds go on, and
    // a kept hold is given back after a fault ([`StartHolds`]).
    let mut start_holds = StartHolds::claim(holds.clone(), longest);
    let cycle = property(&status, "ShutterSpeed")
        .and_then(|shutter| timing::initial_plane(shutter, plan.settle_ms, shots))
        .context("Cannot estimate timed shutter speed")?;
    let mut log = Journal::create(&root, &plan, &positions, kind, c.identity(), status)?;
    c.sync_journal(&log.directory)?;
    if let Some(why) = outline_left_out {
        log.record("subject_left_out", why)?;
    }
    // Validate the registered destination too: another client could have changed
    // the default folder between the initial admission and run registration.
    while !c.prepare_capture()? {
        thread::sleep(Duration::from_millis(100));
    }
    update(s, |v| {
        v.phase = Phase::Capturing;
        v.failure = None;
        v.exposure_uncertain = false;
        v.sequence_id += 1;
        // Lane g1: the request that asked for this run names it.
        let sequence = v.sequence_id;
        if let Some(r) = v.capture_requests.back_mut().filter(|r| r.open()) {
            r.sequence_id = Some(sequence);
            r.run = log
                .directory
                .file_name()
                .map(|n| n.to_string_lossy().into_owned());
        }
        v.completed = 0;
        v.capture_run = true;
        v.total = positions.len();
        v.journal = Some(log.directory.clone());
        v.message = "Approaching the start from the capture direction…".into();
        v.skip_warm_up = false;
        // The light's warm-up runs inside the camera's (the longer counts).
        let light = Duration::from_secs(managed.map_or(0, |(_, secs)| u64::from(secs)));
        let camera = program
            .warm_up()
            .and_then(|rule| warmth_now(rule, rig, v))
            .map_or(Duration::ZERO, |w| Duration::from_secs_f64(w.wait_s));
        // C8: the holds' settle comes after the warm-ups.
        let hold_settle = v
            .holds
            .as_ref()
            .filter(|_| !test)
            .map_or(Duration::ZERO, |h| h.settle_for(longest));
        v.timing = Some(
            RunTiming::new(
                positions.len(),
                cycle,
                timing::initial_setup(plan.settle_ms) + light.max(camera) + hold_settle,
                Instant::now(),
            )
            .with_tail(
                crate::program::sentinel_visit(cycle).mul_f64(program.sentinel_groups() as f64),
            ),
        );
    });
    let mut completed = 0;
    let mut light_requested = false;
    // Error correction needs the PC's checker, so only a run stored there.
    // A test shot is never checked there: holding it for a verdict would
    // only add the 15 s wait before error correction gives up.
    let (error_correction, max_retakes) = {
        let v = s.lock().unwrap();
        (v.error_correction, v.max_retakes.min(MAX_RETAKES_LIMIT))
    };
    // Manual retakes (h-retake) bind to the plane numbers the PC records,
    // so only a stack stored there takes them; never a test shot.
    update(s, |v| {
        v.retakes_accepted = host && !test;
        v.retake_queue.clear();
        v.followup = None;
        v.error_correction_off = None;
    });
    let mut r = Retakes {
        verify: host && !test && error_correction,
        max: max_retakes,
        ..Retakes::default()
    };
    if host && !test {
        log.record(
            "error_correction",
            json!({"enabled":r.verify,"max_retakes":max_retakes}),
        )?;
    }
    // Survey 2026-12-05 B1: how warm the camera is (its drift follows the
    // minutes since it was powered); `known` false is a lower bound.
    let camera_on = s.lock().unwrap().camera_on.take();
    if let Some((age, known)) = camera_on {
        log.record(
            "camera_power",
            json!({"on_for_s":age.as_secs(),"known":known}),
        )?;
    }
    if program.extended() {
        log.record("program", program.summary())?;
    }
    let result = (|| -> Result<bool> {
        // C1: the program's warm-up entry, then the light's. The camera waits
        // until its own wait is no longer than the light's, so both end
        // together; anything left after the light is waited out next.
        if let Some(rule) = program.warm_up() {
            let lead = managed.map_or(Duration::ZERO, |(rig, secs)| {
                Duration::from_secs(u64::from(secs))
                    .saturating_sub(rig.light_on_for().unwrap_or_default())
            });
            if !warm_camera(c, s, control, rig, rule, lead, &mut log)? {
                return Ok(false);
            }
        }
        if let Some((rig, warmup)) = managed {
            light_requested = true;
            if !warm_light(c, s, control, rig, warmup)? {
                return Ok(false);
            }
            if let Some(rule) = program.warm_up() {
                let still = {
                    let v = s.lock().unwrap();
                    !v.skip_warm_up
                        && warmth_now(rule, Some(rig), &v).is_some_and(|w| w.wait_s > 0.0)
                };
                if still && !warm_camera(c, s, control, Some(rig), rule, Duration::ZERO, &mut log)?
                {
                    return Ok(false);
                }
            }
        }
        // The owner's ask to wait is used up by this stack.
        if program.warm_up().is_some() {
            s.lock().unwrap().wait_warm_up = false;
        }
        if !checkpoint(c, s, control, Phase::Capturing)? {
            return Ok(false);
        }
        // C8 step 3: hold, settle, stack, release. A stack's holds go on
        // after the warm-ups, so they last no longer than they must.
        if let Some(h) = &holds {
            // Eleventh reading: a standing hold is confirmed with its holder
            // first (its check may take a while); say so meanwhile.
            let standing = h.standing_names();
            if !standing.is_empty() {
                s.lock().unwrap().message =
                    format!("Checking that {} is still held", standing.join(", "));
            }
            // Sixteenth reading (d): Stop ends its wait for a stand.
            let begun = h.begin_cancellable(longest, &mut log, &|| {
                control.load(Ordering::SeqCst) == STOP
            })?;
            if let Some(why) = begun.refused {
                hold_refused = Some(why);
                return Ok(false);
            }
            if !begun.names.is_empty() {
                if !settle_holds(c, s, control, begun.settle, &begun.names)? {
                    return Ok(false);
                }
                h.settled(&mut log)?;
            }
        }
        let prestart =
            u16::try_from(i32::from(positions[0]) - plan.direction() * i32::from(plan.approach))
                .context("Shorten Approach; the first position is too close to the lens limit")?;
        log.record("approach_intent", json!({"target":prestart}))?;
        update(s, |v| {
            v.starting = Some(Starting {
                stage: "approach",
                since: Instant::now(),
                seconds: None,
                detail: None,
            })
        });
        let response = c.focus(prestart, plan.settle_ms);
        update(s, |v| v.starting = None);
        let response = response.map_err(|e| match e.downcast_ref::<LensStopped>() {
            Some(stop) => anyhow::anyhow!(
                "The approach to {prestart} stopped at {}, the lens's end: shorten Approach or move the start mark",
                stop.at
            ),
            None => e,
        })?;
        log.record("approach_complete", response)?;
        if let Some(timing) = &mut s.lock().unwrap().timing {
            timing.approached(Instant::now());
        }
        let ctx = Run {
            s,
            control,
            plan: &plan,
            shots,
            initial: &initial_exposure,
            own_shutters: shutters.is_some(),
            rig: rig.or(managed.map(|(r, _)| r)),
            holds: holds.as_deref(),
            taken: Default::default(),
        };
        // Error correction (2026-11-20): the controller does not hold focus
        // for the PC's check. Groups still being checked are collected
        // between planes; a plane the PC asks to retake is visited again
        // through the approach move, and the run goes on. MEASURED: a plane
        // revisited that way lands within about one step of the first visit,
        // far inside the depth a point stays sharp over, and a hold cost
        // 1.5-2 s a plane. Manual retakes (h-retake) are taken at the same
        // points, the same way.
        //
        // C1: the program's entries in order: its planes, and the sentinel
        // visits between them (V3). A plane after a visit is reached through
        // the approach move again, from the capture side.
        let sentinels_total = program.sentinel_groups();
        let mut sentinels_done = 0;
        let mut reapproach = false;
        for (index, entry) in program.entries.iter().enumerate() {
            let (ordinal, target, highlighted) = match *entry {
                Entry::WarmUp(_) => continue,
                Entry::Sentinel {
                    ordinal,
                    target,
                    visit,
                } => {
                    if !checkpoint(c, s, control, Phase::Capturing)? {
                        return Ok(false);
                    }
                    sentinels_done += 1;
                    if !sentinel(
                        c,
                        &ctx,
                        &mut log,
                        &r,
                        ordinal,
                        target,
                        visit,
                        (sentinels_done, sentinels_total),
                    )? {
                        return Ok(false);
                    }
                    reapproach = true;
                    update(s, |v| {
                        if let Some(timing) = &mut v.timing {
                            timing.interlude(Instant::now(), crate::program::sentinel_visit(cycle));
                        }
                    });
                    continue;
                }
                Entry::Plane {
                    ordinal,
                    target,
                    highlight,
                } => (ordinal, target, highlight),
            };
            if !checkpoint(c, s, control, Phase::Capturing)? {
                return Ok(false);
            }
            let Some(due) = due_retakes(c, &ctx, &mut log, &mut r, completed, false)? else {
                return Ok(false);
            };
            for (o, reason) in due {
                let next = Some((target, plan.settle_ms));
                let tier = own_tier(shutters.as_deref(), o.ordinal);
                if !retake(c, &ctx, &mut log, &mut r, o, &reason, next, tier)? {
                    return Ok(false);
                }
            }
            // Survey N16: a shorter group where the shortest still pinned.
            let reactions = due_reactions(c, &ctx, &mut log, &mut r)?;
            if !reactions.is_empty()
                && !react(
                    c,
                    &ctx,
                    &mut log,
                    &mut r,
                    reactions,
                    Some((target, plan.settle_ms)),
                )?
            {
                return Ok(false);
            }
            // After a sentinel visit the lens stands elsewhere: below this
            // plane by the approach move first.
            let reapproached = std::mem::take(&mut reapproach);
            if reapproached {
                let below =
                    u16::try_from(i32::from(target) - plan.direction() * i32::from(plan.approach))
                        .context("Approach beyond the lens limit")?;
                let response = c.focus(below, plan.settle_ms)?;
                log.record(
                    "reapproach_complete",
                    json!({"ordinal":ordinal,"target":below,"response":response}),
                )?;
            }
            log.record("focus_intent", json!({"ordinal":ordinal,"target":target}))?;
            // The first plane follows the approach move, the run's largest,
            // as does a plane after a sentinel visit.
            let settle = if ordinal == 0 || reapproached {
                after_approach(plan.settle_ms)
            } else {
                plan.settle_ms
            };
            let response = focus_plane(c, &plan, &mut log, ordinal, target, settle)?;
            log.record(
                "focus_complete",
                json!({"ordinal":ordinal,"response":response}),
            )?;
            update(s, |v| {
                v.position = Some(target);
                v.message = format!("Plane {} of {} · focus {target}", ordinal + 1, v.total);
            });
            if !checkpoint(c, s, control, Phase::Capturing)? {
                return Ok(false);
            }
            // The lens goes on to the next plane as soon as this group's last
            // exposure is in the camera (MEASURED 2026-11-20: 7.3 s a
            // four-shot plane to 5.65), unless a highlight group follows here.
            let here = highlight.filter(|_| highlighted);
            let after = program.next_plane(index).map(|n| (n, plan.settle_ms));
            let next = after.filter(|_| here.is_none());
            // A positions run's own shutter for this position (plan X1).
            let tier = own_tier(shutters.as_deref(), ordinal);
            if let Some(shutter) = tier.shutter {
                set_shutter(c, s, &mut log, ordinal, shutter)?;
            }
            let Some(response) = take_group(c, &ctx, &mut log, ordinal, target, next, tier)? else {
                return Ok(false);
            };
            if let Some(h) = &here {
                let Some(shortest) =
                    highlight_group(c, &ctx, &mut log, ordinal, target, &response, h, after)?
                else {
                    return Ok(false);
                };
                // Survey N16: its check, when the PC is checking.
                if h.react
                    && r.verify
                    && let Some(group) = group_key(&shortest)
                {
                    r.reacting.push(React {
                        ordinal,
                        target,
                        plane: plane_of(&response),
                        group,
                        shutter: h.shutters().last().unwrap_or(h.shutter),
                        since: Instant::now(),
                    });
                }
            }
            completed += 1;
            update(s, |v| {
                v.completed = completed;
                if let Some(timing) = &mut v.timing {
                    timing.complete_cycle(Instant::now());
                }
            });
            r.taken(ordinal, target, &response, 0, false)?;
        }
        // The last planes' checks: wait for them, retaking as asked, and
        // any manual retakes still queued.
        loop {
            let waiting = r.verify && !r.owed.is_empty();
            let reacting = !r.reacting.is_empty();
            if !waiting && !reacting && s.lock().unwrap().retake_queue.is_empty() {
                break;
            }
            // Survey N16: the last highlight groups' checks.
            let reactions = due_reactions(c, &ctx, &mut log, &mut r)?;
            if !reactions.is_empty() && !react(c, &ctx, &mut log, &mut r, reactions, None)? {
                return Ok(false);
            }
            if reacting && !waiting {
                // Lane capture-fixes: the highlight groups' checks come after
                // the base groups' (the checker's order since 2026-12-11); a
                // wait for them past 15 s is said, with the most it can last.
                let (patience, behind) = verdict_waits();
                if let Some(oldest) = r.reacting.iter().map(|a| a.since.elapsed()).max()
                    && oldest >= patience
                {
                    let left = behind.saturating_sub(oldest).as_secs().max(1);
                    let n = r.reacting.len();
                    update(s, |v| {
                        v.message = format!(
                            "Checking the last highlight groups on the PC… · the PC is checking slowly: \
                             {n} to come, waiting at most {left} s more"
                        )
                    });
                }
                if !checkpoint(c, s, control, Phase::Capturing)? {
                    return Ok(false);
                }
                thread::sleep(Duration::from_millis(150));
            }
            if waiting {
                // Lane capture-fixes: with how many are left (the review: a
                // last plane retaken to its limit waits for each try).
                let n = r.owed.len();
                update(s, |v| {
                    v.message = format!(
                        "Checking the last planes on the PC… · {n} check{} to come",
                        if n == 1 { "" } else { "s" }
                    )
                });
            }
            let Some(due) = due_retakes(c, &ctx, &mut log, &mut r, completed, waiting)? else {
                return Ok(false);
            };
            for (o, reason) in due {
                let tier = own_tier(shutters.as_deref(), o.ordinal);
                if !retake(c, &ctx, &mut log, &mut r, o, &reason, None, tier)? {
                    return Ok(false);
                }
            }
        }
        Ok(true)
    })();
    // C8 step 5: release always happens, the capture complete, stopped or
    // failed, before anything else is tidied. Lane session-hold: a completed
    // stack keeps its eligible holds for the next Start, for a while.
    if let Some(h) = &holds
        && let Err(e) = h.end_complete(&mut log, matches!(result, Ok(true)))
    {
        update(s, |v| {
            v.message = format!("Release the holds by hand: {e:#}")
        });
    }
    // A stack stopped in its warm-up has used the owner's ask to wait too
    // (a run with no warm-up entry, such as a test shot, leaves it).
    if program.warm_up().is_some() {
        s.lock().unwrap().wait_warm_up = false;
    }
    // Every run leaves the camera at the shutter it found, finished or not:
    // a two-shutter survey (owner, 2026-11-24: the exposure was changed
    // after Calibrate step) and a highlight group that failed between its
    // two shutter changes (capture review C5: the next run inherited a
    // five-stop-under exposure). Nothing is sent when it is already there.
    if (shutters.is_some() || highlight.is_some())
        && let Some(back) = property(&initial_exposure, "ShutterSpeed")
        && let Err(e) = set_shutter(c, s, &mut log, 0, back)
    {
        update(s, |v| {
            v.message = format!("Set the shutter back by hand: {e:#}")
        });
    }
    // Retakes asked for once the run could no longer take them (it was
    // stopped, or ended as they arrived): said in the journal, and the
    // queue is empty for the desktop to offer them again.
    let dropped = std::mem::take(&mut s.lock().unwrap().retake_queue);
    if !dropped.is_empty() {
        log.record(
            "manual_retakes_dropped",
            json!({"planes":dropped,"reason":"the capture ended before they were taken"}),
        )?;
    }
    let result = result.and_then(|done| {
        if host {
            update(s, |v| {
                v.message = "Saving remaining RAWs and metadata on the PC…".into()
            });
        }
        c.finish_transfers()?;
        Ok(done)
    });
    match result {
        Ok(done) => {
            let outcome = if done { "complete" } else { "stopped" };
            log.finish(
                outcome,
                completed,
                match &hold_refused {
                    Some(why) => why.as_str(),
                    None if host => {
                        "RAWs saved on PC with matching SHA-256 and durable write acknowledgements"
                    }
                    None => "Camera events acknowledged; RAW files not downloaded or verified",
                },
            )?;
            c.sync_journal(&log.directory)?;
            c.finish_transfers()?;
            // Lane capture-fixes: said where the capture's end is read, the
            // phone page and the desktop alike.
            let correction_off = s
                .lock()
                .unwrap()
                .error_correction_off
                .as_ref()
                .map(|off| {
                    format!(
                        " · error correction went off at plane {}: {}; bad groups after it were not retaken",
                        off.plane, off.reason
                    )
                })
                .unwrap_or_default();
            // Lane capture-fixes: planes whose check came too late at the
            // end (each in the journal as `check_unanswered`).
            let correction_off = match r.unchecked.len() {
                0 => correction_off,
                1 => format!(
                    "{correction_off} · 1 plane was not checked in time (plane {})",
                    r.unchecked[0]
                ),
                n => format!("{correction_off} · {n} planes were not checked in time"),
            };
            phase(
                s,
                if done {
                    Phase::Complete
                } else {
                    Phase::Stopped
                },
                match hold_refused {
                    // C8: a hold with `on_fail: stop` failed.
                    Some(why) => format!("Not started · {why}"),
                    None => format!(
                        "{} · {completed} planes / {} RAWs on {}; metadata saved{}",
                        if done { "Complete" } else { "Stopped" },
                        completed as u64 * shots,
                        if host { "PC" } else { "SD" },
                        correction_off
                    ),
                },
            );
            start_holds.done();
            Ok(())
        }
        Err(e) => {
            // Lane session-hold: a fault after the end (its RAWs could not be
            // saved) keeps nothing for the next Start: `start_holds` gives
            // kept holds back when it goes (session-hold round 2: on every
            // fault path, a `?` after the end included).
            let exposure_known = !s.lock().unwrap().exposure_uncertain;
            if let Some((rig, _)) = managed
                && light_requested
                && exposure_known
                && let Err(power_error) = rig.set(Outlet::Light, false)
            {
                update(s, |v| {
                    v.power_error = Some(format!("Check the light outlet: {power_error:#}"))
                });
            }
            let reason = format!("{e:#}");
            let finish = log.finish("uncertain", completed, &reason);
            if finish.is_ok() {
                let _ = c.sync_journal(&log.directory);
            }
            if let Err(log_error) = finish {
                bail!(
                    "{reason}; also could not finalize the journal: {log_error}. Check the last frame on the PC or the card before restarting."
                );
            }
            Err(e)
        }
    }
}

/// Session-hold round 2: a Start's part in the holds kept from the stack
/// before. Made as the Start is pressed, it takes them
/// ([`crate::hold::Holds::claim_kept`]), so they stay through its warm-ups.
/// When it goes, any it took and its holds did not take over is given back
/// ([`crate::hold::Holds::unclaim`]), and, unless the Start ended without a
/// fault ([`StartHolds::done`]), every kept hold is given back: a fault after
/// a completed stack's end (its RAWs could not be saved) keeps nothing.
struct StartHolds {
    holds: Option<Arc<crate::hold::Holds>>,
    done: bool,
}
impl StartHolds {
    fn claim(holds: Option<Arc<crate::hold::Holds>>, shutter_s: Option<f64>) -> Self {
        if let Some(h) = &holds {
            h.claim_kept(shutter_s);
        }
        Self { holds, done: false }
    }
    /// The Start ended without a fault.
    fn done(&mut self) {
        self.done = true;
    }
}
impl Drop for StartHolds {
    fn drop(&mut self) {
        if let Some(h) = &self.holds {
            h.unclaim();
            if !self.done {
                h.give_back_kept();
            }
        }
    }
}

/// C8: the wait between the holds and the first exposure, as a starting
/// stage (`hold`), stopping or pausing as any wait does. `false`: stopped.
fn settle_holds(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    settle: Duration,
    names: &[String],
) -> Result<bool> {
    let since = Instant::now();
    update(s, |v| {
        v.starting = Some(Starting {
            stage: "hold",
            since,
            seconds: Some(settle.as_secs_f64()),
            detail: None,
        });
        v.message = format!(
            "Holding {} · settling {} s before the first exposure",
            names.join(", "),
            settle.as_secs()
        );
    });
    let mut paused = Duration::ZERO;
    while since.elapsed() < settle + paused {
        let before = Instant::now();
        if !checkpoint(c, s, control, Phase::Capturing)? {
            update(s, |v| v.starting = None);
            return Ok(false);
        }
        // Time spent paused does not count as settled.
        paused += before.elapsed().saturating_sub(Duration::from_millis(5));
        thread::sleep(Duration::from_millis(100));
    }
    update(s, |v| v.starting = None);
    Ok(true)
}

/// The settle before a plane reached straight after the approach move.
/// MEASURED (2026-11-20, empty house, 48 groups each): with 500 ms, 45 groups
/// passed and two of the three misses were the first plane, right after the
/// approach; with 2000 ms all 48 passed. A plane reached by one step has the
/// time the last RAW's fetch takes anyway.
const AFTER_APPROACH_MS: u32 = 2000;
fn after_approach(settle_ms: u32) -> u32 {
    settle_ms.max(AFTER_APPROACH_MS)
}

/// A capture's move to a plane, tried once more through the approach move
/// when the lens did not arrive (nothing is exposed before it has).
/// Owner, 2026-11-24: a stack stopped at "Focus did not reach and hold
/// target 61892", a position the lens had reached three times in that run.
fn focus_plane(
    c: &mut dyn Camera,
    plan: &Plan,
    log: &mut Journal,
    ordinal: usize,
    target: u16,
    settle_ms: u32,
) -> Result<Value> {
    let first = match c.focus(target, settle_ms) {
        Ok(response) => return Ok(response),
        Err(e) => e,
    };
    log.record(
        "focus_retry",
        json!({"ordinal":ordinal,"target":target,"error":format!("{first:#}")}),
    )?;
    let below = u16::try_from(i32::from(target) - plan.direction() * i32::from(plan.approach))
        .context("Retry approach beyond the lens limit")?;
    c.focus(below, plan.settle_ms)
        .and_then(|_| c.focus(target, after_approach(plan.settle_ms)))
        .with_context(|| format!("Focus failed twice at {target} ({first:#}); the second try"))
}

/// A manual move (a jog, a click on the rail, a mark visited): `None` when
/// the lens arrived; when it stopped at an end of its travel, that end is
/// kept and said, and the controller stays ready. Other failures are
/// errors as before.
fn manual_focus(
    c: &mut dyn Camera,
    s: &Shared,
    target: u16,
    settle_ms: u32,
) -> Result<Option<String>> {
    let (stop, landed) = match c.focus(target, settle_ms) {
        Ok(_) => (None, target),
        Err(e) => match e.downcast_ref::<LensStopped>() {
            Some(stop) => (Some(*stop), stop.at),
            None => return Err(e),
        },
    };
    let travel = {
        let mut v = s.lock().unwrap();
        let changed = match stop {
            Some(stop) => v.lens_travel.stopped(stop.towards_far(), stop.at),
            None => v.lens_travel.landed(landed),
        };
        changed.then(|| (v.lens_travel, v.lens_file.clone(), v.travel_lens.clone()))
    };
    if let Some((travel, Some(path), lens)) = travel
        && let Err(e) = save_travel(&travel, lens.as_deref(), &path)
    {
        eprintln!("Lens travel not kept: {e:#}");
    }
    Ok(stop.map(|stop| {
        format!(
            "The lens's {} end is {}: it goes no further (asked for {})",
            if stop.towards_far() { "far" } else { "near" },
            stop.at,
            stop.target
        )
    }))
}

/// `lens-travel.json` with the lens it was found with (H29). The extra key
/// is ignored by builds that do not know it.
fn save_travel(travel: &LensTravel, lens: Option<&str>, path: &std::path::Path) -> Result<()> {
    let mut v = serde_json::to_value(travel)?;
    if let Some(lens) = lens {
        v["lens"] = json!(lens);
    }
    let temp = path.with_extension("json.tmp");
    std::fs::write(&temp, serde_json::to_vec_pretty(&v)?)?;
    std::fs::rename(&temp, path)?;
    Ok(())
}

/// H29: at connect, the kept travel ends and lens position are this lens's
/// or not used. Files from before the lens was kept are taken as this
/// lens's (the rig had one lens); another lens's ends are dropped and found
/// again, and the connect message says so. Best effort.
fn key_lens_stores(s: &Shared) {
    let (lens, kept, path, travel) = {
        let v = s.lock().unwrap();
        (
            crate::backend::property_text(&v.status, "LensName").map(str::to_owned),
            v.travel_lens.clone(),
            v.lens_file.clone(),
            v.lens_travel,
        )
    };
    let Some(lens) = lens else {
        return;
    };
    if kept.as_deref() == Some(lens.as_str()) {
        return;
    }
    let other = kept.filter(|k| *k != lens);
    let travel = if other.is_some() {
        LensTravel::default()
    } else {
        travel
    };
    update(s, |v| {
        v.travel_lens = Some(lens.clone());
        v.lens_travel = travel;
        if let Some(other) = &other {
            v.message = format!(
                "{} · a different lens from the one whose travel ends were kept ({other}): its ends are found again",
                v.message
            );
        }
    });
    if let Some(path) = path
        && let Err(e) = save_travel(&travel, Some(&lens), &path)
    {
        eprintln!("Lens travel not kept: {e:#}");
    }
}

/// Where the lens stood when the camera last went off (H10), kept beside
/// `lens-travel.json` as `lens-position.json`.
fn lens_position_file(s: &Shared) -> Option<PathBuf> {
    s.lock()
        .unwrap()
        .lens_file
        .as_ref()
        .map(|f| f.with_file_name("lens-position.json"))
}

/// Keeps the lens position the state holds (H10): after a manual move, a
/// capture, and before the camera goes off. Best effort.
fn remember_lens(s: &Shared) {
    let Some(path) = lens_position_file(s) else {
        return;
    };
    let (Some(position), lens) = ({
        let v = s.lock().unwrap();
        (v.position, v.travel_lens.clone())
    }) else {
        return;
    };
    let unix = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_secs());
    if std::fs::read(&path)
        .ok()
        .and_then(|b| serde_json::from_slice::<Value>(&b).ok())
        .is_some_and(|v| v["position"] == position && v["lens"].as_str() == lens.as_deref())
    {
        return;
    }
    let temp = path.with_extension("json.tmp");
    let mut kept = json!({"position": position, "unix": unix});
    if let Some(lens) = lens {
        kept["lens"] = json!(lens);
    }
    let written = serde_json::to_vec(&kept)
        .map_err(anyhow::Error::from)
        .and_then(|b| Ok(std::fs::write(&temp, b)?))
        .and_then(|()| Ok(std::fs::rename(&temp, &path)?));
    if let Err(e) = written {
        eprintln!("Lens position not kept: {e:#}");
    }
}

/// Lenses closer than this to where they were are left alone at connect.
const RESTORE_TOLERANCE: u16 = 8;
/// The restore reaches its position from this far below, as the sweep and
/// a capture's approach do.
const RESTORE_APPROACH: u16 = 128;

/// H10: after a connect, the lens goes back to where it was when the camera
/// last went off. The A7CR parks it at 51,048 on every power-up, so a plan
/// made before a power cycle otherwise starts tens of thousands of units from
/// its subject (2026-11-28: lens at 51,048, subject at 56,800 to 59,600).
/// Best effort: a failure is said and the camera stays ready.
fn restore_lens(c: &mut dyn Camera, s: &Shared) {
    let Some(path) = lens_position_file(s) else {
        return;
    };
    let Some(kept) = std::fs::read(&path)
        .ok()
        .and_then(|b| serde_json::from_slice::<Value>(&b).ok())
    else {
        return;
    };
    let Some(target) = kept["position"]
        .as_u64()
        .and_then(|p| u16::try_from(p).ok())
    else {
        return;
    };
    // H29: a position kept for another lens means nothing for this one.
    let lens = s.lock().unwrap().travel_lens.clone();
    if let (Some(was), Some(now)) = (kept["lens"].as_str(), lens.as_deref())
        && was != now
    {
        return;
    }
    let (now, travel) = {
        let v = s.lock().unwrap();
        (v.position, v.lens_travel)
    };
    let Some(from) = now else {
        return;
    };
    if from.abs_diff(target) <= RESTORE_TOLERANCE {
        return;
    }
    let near = travel.near.unwrap_or(0);
    let approach = target
        .saturating_sub(RESTORE_APPROACH)
        .max(near)
        .min(target);
    let result = (|| -> Result<Option<String>> {
        if approach < target {
            manual_focus(c, s, approach, 100)?;
        }
        let end = manual_focus(c, s, target, 500)?;
        refresh(c, s)?;
        Ok(end)
    })();
    update(s, |v| match &result {
        Ok(None) => {
            v.lens_restored = Some((from, target));
            v.message = format!(
                "{} · lens returned to {target} (it woke at {from})",
                v.message
            );
        }
        Ok(Some(end)) => {
            v.lens_restored = v.position.map(|p| (from, p));
            v.message = format!("{} · lens not fully returned: {end}", v.message);
        }
        Err(e) => {
            v.message = format!(
                "{} · the lens could not be returned to {target}: {e:#}",
                v.message
            );
        }
    });
}

/// Error correction: retakes of one plane before keeping what it has, by
/// default and for a desktop that does not set it (public for the desktop,
/// which says how many tries a plane has left on an older host).
pub const MAX_RETAKES: usize = 2;
/// The most retakes of one plane a run may be set to (h-retake). In the
/// owner's run of 2026-11-21 (211 planes, 34 retaken) the second try passed
/// 18 of 34 times and the third 7 of 15 (MEASURED, checker journal): a later
/// try still passes about half the time, so more than two can help; each
/// costs about 10.2 s (MEASURED, 49 retakes), so five is at most about 51 s
/// on one plane, and a plane still failing after six tries is better left
/// to a manual retake. 0 checks every plane and retakes none.
pub const MAX_RETAKES_LIMIT: usize = 5;
/// How long a group's check may take to arrive. It normally arrives about
/// 1.5-2 s after the group (the last RAW reaches the PC in 1.1-1.3 s and the
/// check takes 0.2-0.4 s), during the next plane; without one, error
/// correction stops for the run.
///
/// Lane capture-fixes: a checker on a busy PC checks groups one at a time
/// (rig, 2026-12-11: 2.5-11 s a group, and a base group's check waited
/// behind its plane's highlight groups). So a check not in after this long
/// only makes the host look at whether the PC is still checking
/// ([`Retakes::late`]); lateness alone never turns error correction off
/// (the root's ruling, 2026-12-11).
const VERDICT_WAIT: Duration = Duration::from_secs(15);
/// Lane capture-fixes: the PC has stopped checking when no check not seen
/// before has been seen for this long while checks were pending; error
/// correction then goes off for the run. Under the rig's load a check took
/// at most 11.2 s and the host reads once a plane (15.4 s for a ladder
/// plane), so a working checker shows a new check well within it. Also the
/// longest a bounded wait lasts after its group: a check at the end of the
/// stack (the plane is then recorded as not checked in time) and a
/// highlight reaction's.
const VERDICT_BEHIND: Duration = Duration::from_secs(60);
/// The PC's other checks are read at most this often while a check is
/// overdue (lane capture-fixes); never while every check is in time.
const PROGRESS_EVERY: Duration = Duration::from_secs(1);
/// At most this many of the run's other groups are asked about in one
/// reading, oldest first (lane capture-fixes).
const PROGRESS_ASKS: usize = 8;

/// The waits of error correction: [`VERDICT_WAIT`] and [`VERDICT_BEHIND`],
/// which a test may shorten on its own thread.
fn verdict_waits() -> (Duration, Duration) {
    #[cfg(test)]
    if let Some(waits) = TEST_VERDICT_WAITS.get() {
        return waits;
    }
    (VERDICT_WAIT, VERDICT_BEHIND)
}
#[cfg(test)]
thread_local! {
    /// A test's own [`verdict_waits`] (its thread only).
    static TEST_VERDICT_WAITS: std::cell::Cell<Option<(Duration, Duration)>> =
        const { std::cell::Cell::new(None) };
}

/// A captured group's identity as the PC's checker records it: the camera's
/// group id, or for a single shot without one, its frame name.
fn group_key(response: &Value) -> Option<String> {
    let first = response["files"].as_array()?.first()?;
    first["group_id"]
        .as_str()
        .filter(|g| !g.is_empty())
        .or_else(|| first["name"].as_str())
        .map(str::to_owned)
}

/// What a capture run carries into each group.
struct Run<'a> {
    s: &'a Shared,
    control: &'a AtomicU8,
    plan: &'a Plan,
    shots: u64,
    initial: &'a Value,
    /// A positions run with a shutter of its own per position (plan X1):
    /// its groups at those shutters are its base groups, checked and retaken.
    own_shutters: bool,
    /// The studio outlets, for the lamp's history in each group's event
    /// (frontier C5 step 3); `None` without them.
    rig: Option<&'a RigPower>,
    /// C8: the run's holds, when it took any: a hold released while the run
    /// goes on is marked before the record of the next shot (R3).
    holds: Option<&'a crate::hold::Holds>,
    /// Lane capture-fixes: every group taken (any tier) and when, in order:
    /// the PC checks them all, so a check of any is a sign it is working.
    taken: std::cell::RefCell<Vec<(String, Instant)>>,
}

/// A group the PC is still checking (error correction), or a plane due to
/// be taken again.
struct Owed {
    ordinal: usize,
    target: u16,
    /// The plane number its files carry, when the backend numbers planes.
    plane: Option<u64>,
    group: String,
    retakes: usize,
    since: Instant,
    /// A retake the user asked for (h-retake): its own one try, never
    /// followed by error correction's retakes of it.
    manual: bool,
}

/// What a run knows of each plane taken: where it is, the number its
/// files carry, its newest group, its retakes and its newest check.
#[derive(Clone, Debug, Default)]
struct PlaneRecord {
    target: u16,
    plane: Option<u64>,
    group: String,
    retakes: usize,
    /// The newest group's check: passed or not; `None` while unchecked.
    passed: Option<bool>,
}

/// Error correction's and the user's retakes during one run.
#[derive(Default)]
struct Retakes {
    /// Groups the PC is still checking.
    owed: Vec<Owed>,
    /// The PC's checks are awaited (error correction on and answering).
    verify: bool,
    /// Error correction's retakes of a plane ([`Snapshot::max_retakes`]).
    max: usize,
    /// Every plane taken, by ordinal.
    planes: std::collections::BTreeMap<usize, PlaneRecord>,
    /// Survey N16: shortest highlight groups whose checks are awaited, and
    /// the planes that had their shorter group.
    reacting: Vec<React>,
    reacted: std::collections::BTreeSet<usize>,
    /// Lane capture-fixes: groups whose check has been seen.
    seen: std::collections::HashSet<String>,
    /// When a check not seen before was last seen (the PC is checking).
    progress: Option<Instant>,
    /// When the run's other groups were last asked about.
    progress_read: Option<Instant>,
    /// Groups whose check is awaited past [`VERDICT_WAIT`], said once each.
    awaited: std::collections::HashSet<String>,
    /// Planes whose check did not come in time at the end of the stack
    /// (`check_unanswered`), for the end message.
    unchecked: Vec<u64>,
}

/// Lane capture-fixes: a check that is late, as [`Retakes::late`] judges it.
enum Late {
    /// Within [`VERDICT_WAIT`] of its group.
    No,
    /// Past it, but awaited: the PC is seen checking (`first`: the first
    /// time this group's check is awaited so).
    Awaited { waited: Duration, first: bool },
    /// Awaited [`VERDICT_BEHIND`] where a wait is bounded (the end of the
    /// stack, a highlight reaction): this group goes unchecked in time.
    Unanswered,
    /// The PC has stopped checking, and why.
    Stopped(String),
}

impl Retakes {
    /// Lane capture-fixes: a check arrived (`group`'s): the PC is checking.
    fn checked(&mut self, group: &str) {
        if self.seen.insert(group.to_owned()) {
            self.progress = Some(Instant::now());
        }
    }
    /// Lane capture-fixes: whether the check of `group`, taken at `since`,
    /// is late. Within [`VERDICT_WAIT`] it is not, and nothing else is read.
    /// Past it the run's other groups are asked about, and (the root's
    /// ruling, 2026-12-11) lateness alone never gives up: the check is
    /// awaited unless the PC has stopped checking, that is no check not seen
    /// before has been seen for [`VERDICT_BEHIND`] while checks were
    /// pending (counted from the later of the newest new check and the
    /// oldest pending group). `bounded` (the end of the stack, a highlight
    /// reaction): a check awaited `VERDICT_BEHIND` after its group is too
    /// late for this one.
    fn late(
        &mut self,
        c: &mut dyn Camera,
        ctx: &Run,
        group: &str,
        since: Instant,
        bounded: bool,
    ) -> Late {
        let waits = verdict_waits();
        let waited = since.elapsed();
        if waited < waits.0 {
            return Late::No;
        }
        self.read_progress(c, ctx, waits);
        let oldest = self
            .owed
            .iter()
            .map(|o| o.since)
            .chain(self.reacting.iter().map(|a| a.since))
            .fold(since, Instant::min);
        let quiet = self
            .progress
            .map_or(oldest.elapsed(), |p| p.elapsed().min(oldest.elapsed()));
        if quiet >= waits.1 {
            return Late::Stopped(format!(
                "the PC stopped checking: no check came for {} s",
                VERDICT_BEHIND.as_secs()
            ));
        }
        if bounded && waited >= waits.1 {
            return Late::Unanswered;
        }
        let first = self.awaited.insert(group.to_owned());
        Late::Awaited { waited, first }
    }
    /// Lane capture-fixes: asks about the run's other groups not yet seen
    /// checked (oldest first, at most [`PROGRESS_ASKS`], once in
    /// [`PROGRESS_EVERY`]); a check found is progress. A failed request ends
    /// the reading (nothing is waited on for it).
    fn read_progress(&mut self, c: &mut dyn Camera, ctx: &Run, waits: (Duration, Duration)) {
        let every = PROGRESS_EVERY.min(waits.0 / 15);
        if self.progress_read.is_some_and(|t| t.elapsed() < every) {
            return;
        }
        self.progress_read = Some(Instant::now());
        let ask: Vec<String> = ctx
            .taken
            .borrow()
            .iter()
            // Every group not seen, however old (the review: with base
            // groups first the checks finished between base checks are of
            // highlight groups taken minutes before).
            .filter(|(g, _)| {
                !self.seen.contains(g)
                    && !self.owed.iter().any(|o| &o.group == g)
                    && !self.reacting.iter().any(|a| &a.group == g)
            })
            .take(PROGRESS_ASKS)
            .map(|(g, _)| g.clone())
            .collect();
        for group in ask {
            match c.verdict(&group) {
                Ok(Some(_)) => self.checked(&group),
                Ok(None) => {}
                Err(_) => break,
            }
        }
    }
    /// Records a group just taken of plane `ordinal` (its `retakes`-th
    /// retake) and owes its check when checks are awaited.
    fn taken(
        &mut self,
        ordinal: usize,
        target: u16,
        response: &Value,
        retakes: usize,
        manual: bool,
    ) -> Result<()> {
        // A card's RAWs carry no names here: nothing to check or retake by
        // hand, only a group the PC checks needs its identity.
        let group = match group_key(response) {
            Some(group) => group,
            None if !self.verify => String::new(),
            None => bail!("Captured group has no identity"),
        };
        let record = self.planes.entry(ordinal).or_default();
        record.target = target;
        record.plane = record.plane.or_else(|| plane_of(response));
        record.group = group.clone();
        record.retakes = retakes;
        record.passed = None;
        if self.verify {
            self.owed.push(Owed {
                ordinal,
                target,
                plane: record.plane,
                group,
                retakes,
                since: Instant::now(),
                manual,
            });
        }
        Ok(())
    }
    /// The ordinal of the plane numbered `plane`: by the number its files
    /// carry, else by its place in the run (planes are numbered from 1).
    fn ordinal_of(&self, plane: u64) -> Option<usize> {
        self.planes
            .iter()
            .find(|(_, r)| r.plane == Some(plane))
            .map(|(o, _)| *o)
            .or_else(|| {
                usize::try_from(plane.checked_sub(1)?)
                    .ok()
                    .filter(|o| self.planes.get(o).is_some_and(|r| r.plane.is_none()))
            })
    }
}

/// Whether a check says the stack uses the group as taken: `pass` or
/// `decoded`; a check without a verdict (an older checker) passes unless it
/// asks for a retake.
fn check_passed(v: &Value) -> bool {
    match v["verdict"].as_str() {
        Some(verdict) => matches!(verdict, "pass" | "decoded"),
        None => v["retake"] != true,
    }
}

/// The plane number a captured group's files carry.
fn plane_of(response: &Value) -> Option<u64> {
    response["files"].as_array()?.first()?["plane"].as_u64()
}

/// One group at the lens's current position: the exposure checked against
/// the run's, the intent recorded before the shutter, room for its RAWs, the
/// capture and its record. `next`: where the lens may go once the group's
/// last exposure is in the camera. `None` when the run was stopped.
fn take_group(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    ordinal: usize,
    target: u16,
    next: Option<(u16, u32)>,
    tier: Tier,
) -> Result<Option<Value>> {
    let s = ctx.s;
    let before = refresh(c, s)?;
    validate_exposure(&before)?;
    ensure!(
        before["pixel_shift_shots"].as_u64().unwrap_or(1) == ctx.shots,
        "Capture mode changed during the stack; no next shutter was sent"
    );
    // The exposure the tier commands (plan X3): the run's own, or its
    // shutter for a highlight group or a positions run's own shutter.
    for key in [
        "ExposureProgramMode",
        "IsoSensitivity",
        "ShutterSpeed",
        "FNumber",
    ] {
        let expected = match (key, tier.shutter) {
            ("ShutterSpeed", Some(shutter)) => Some(shutter),
            _ => property(ctx.initial, key),
        };
        ensure!(
            property(&before, key) == expected,
            "{key} changed during the run; sequence stopped before the next shutter"
        );
    }
    let exposure = json!({"iso":property(&before, "IsoSensitivity"),"shutter":property(&before, "ShutterSpeed")});
    log.record(
        "capture_intent",
        json!({"ordinal":ordinal,"target":target,"pixel_shift_shots":ctx.shots,"camera_status":before,
            "tier":tier.name,"exposure":exposure}),
    )?;
    c.sync_journal(&log.directory)?;
    while !c.prepare_capture()? {
        if !checkpoint(c, s, ctx.control, Phase::Capturing)? {
            return Ok(None);
        }
        thread::sleep(Duration::from_millis(100));
    }
    if !checkpoint(c, s, ctx.control, Phase::Capturing)? {
        return Ok(None);
    }
    c.set_next_focus(next);
    s.lock().unwrap().exposure_uncertain = true;
    let response = c.capture(ctx.plan.capture_timeout_s)?;
    ensure!(
        response["pixel_shift_shots"].as_u64().unwrap_or(1) == ctx.shots,
        "Capture mode changed during the stack"
    );
    validate_capture(&response)?;
    s.lock().unwrap().exposure_uncertain = false;
    if let Some(group) = group_key(&response) {
        ctx.taken.borrow_mut().push((group, Instant::now()));
    }
    // C8 (R3): a hold released since the last group's record (a cap, by
    // hand, its desktop lost), this group's exposure included, is marked
    // before this group's record, whatever the group (plane, retake,
    // highlight, pass).
    if let Some(h) = ctx.holds {
        h.journal_marks(ordinal + 1, log)?;
    }
    let mut response = response;
    if let Some(files) = response["files"].as_array_mut() {
        for file in files {
            file["tier"] = json!(tier.name);
        }
    }
    let mut data = json!({"ordinal":ordinal,"target":target,"response":response,"tier":tier.name,"exposure":exposure});
    // Frontier C5 step 3: the lamp's history and its plug's power, from the
    // outlets' last readings (no request is sent); absent without outlets.
    if let Some(rig) = ctx.rig {
        data["lamp"] = rig.lamp_record();
    }
    log.record(
        if response["destination"] == "host-pc-queue" {
            "capture_buffered"
        } else {
            "capture_complete"
        },
        data,
    )?;
    c.sync_journal(&log.directory)?;
    // Preview failure does not repeat or invalidate a completed exposure.
    if let Err(e) = preview(c, s) {
        s.lock().unwrap().preview_error = Some(e.to_string());
    }
    Ok(Some(response))
}

/// Error correction: the PC's verdicts on the groups it is still checking.
/// Returns the groups to retake now (`wait`: until at least one verdict is
/// due or none is owed). A group unanswered for `VERDICT_WAIT` while the PC
/// is not seen checking, or for `VERDICT_BEHIND` however busy it is (lane
/// capture-fixes, [`Retakes::late`]), or a PC that cannot answer, turns
/// error correction off for the run, and the state says so
/// (`error_correction_off`): the capture is never stalled on the PC.
/// `None` when the run was stopped.
fn collect_verdicts(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    r: &mut Retakes,
    wait: bool,
) -> Result<Option<Vec<(Owed, String)>>> {
    let mut due = Vec::new();
    loop {
        let mut i = 0;
        while i < r.owed.len() {
            let unanswered = match c.verdict(&r.owed[i].group) {
                Ok(Some(v)) => {
                    let o = r.owed.remove(i);
                    r.checked(&o.group);
                    if let Some(record) = r.planes.get_mut(&o.ordinal)
                        && record.group == o.group
                    {
                        record.passed = Some(check_passed(&v));
                    }
                    if v["retake"] == true {
                        let reason = v["reason"].as_str().unwrap_or("check failed").to_owned();
                        if !o.manual && o.retakes < r.max {
                            due.push((o, reason));
                        } else {
                            log.record(
                                "retake_exhausted",
                                json!({"ordinal":o.ordinal,"target":o.target,"group":o.group,"retakes":o.retakes,
                                    "max_retakes":r.max,"manual":o.manual,"reason":reason}),
                            )?;
                        }
                    }
                    continue;
                }
                Ok(None) => {
                    let (group, since) = (r.owed[i].group.clone(), r.owed[i].since);
                    // During the planes a late check is awaited as long as
                    // the PC checks: when it comes, a retake it asks for is
                    // taken as any (lane capture-fixes); at the end of the
                    // stack, for at most `VERDICT_BEHIND` after its group.
                    match r.late(c, ctx, &group, since, wait) {
                        Late::No => None,
                        Late::Awaited { waited, first } => {
                            if first {
                                log.record(
                                    "check_awaited",
                                    json!({"ordinal":r.owed[i].ordinal,"group":group,
                                        "waited_s":waited.as_secs_f64(),
                                        "last_check_s":r.progress.map(|p| p.elapsed().as_secs_f64()),
                                        "for":"error correction"}),
                                )?;
                            }
                            None
                        }
                        Late::Unanswered => {
                            // Only this plane: it keeps the group it has.
                            let o = r.owed.remove(i);
                            let plane = o.plane.unwrap_or(o.ordinal as u64 + 1);
                            log.record(
                                "check_unanswered",
                                json!({"ordinal":o.ordinal,"plane":plane,"group":o.group,
                                    "retakes":o.retakes,"waited_s":o.since.elapsed().as_secs_f64(),
                                    "reason":format!("its check did not come within {} s of the group; \
                                        the plane keeps the group it has, and the check, when it comes, \
                                        is in the PC's journal", VERDICT_BEHIND.as_secs())}),
                            )?;
                            r.unchecked.push(plane);
                            continue;
                        }
                        Late::Stopped(why) => Some(why),
                    }
                }
                Err(e) => {
                    // A receiver without the verdict store, or a backend
                    // without a PC, will never answer; a dropped request may.
                    let permanent = e.downcast_ref::<reqwest::Error>().is_none_or(|http| {
                        http.status()
                            .is_some_and(|s| matches!(s.as_u16(), 404 | 405))
                    });
                    permanent.then(|| format!("{e:#}"))
                }
            };
            if let Some(why) = unanswered {
                r.verify = false;
                // Lane capture-fixes: the plane as its files number it, and
                // the wait, for the journal and the owner (`retakes.off`).
                let o = &r.owed[i];
                let plane = o.plane.unwrap_or(o.ordinal as u64 + 1);
                // The highlight reactions read the same checks (survey N16):
                // they stop with error correction, and the journal says so
                // for each one given up (survey 2026-12-05 F2).
                log.record(
                    "error_correction_off",
                    json!({"ordinal":o.ordinal,"group":o.group,"reason":why,
                        "highlight_reactions":"off","plane":plane,
                        "waited_s":o.since.elapsed().as_secs_f64()}),
                )?;
                update(ctx.s, |v| {
                    v.error_correction_off = Some(CorrectionOff { plane, reason: why });
                });
                r.owed.clear();
                for a in std::mem::take(&mut r.reacting) {
                    log.record(
                        "highlight_reaction",
                        unanswered_reaction(
                            &a,
                            "error correction went off: the PC is not checking",
                        ),
                    )?;
                }
                return Ok(Some(due));
            }
            i += 1;
        }
        if !wait || r.owed.is_empty() || !due.is_empty() {
            return Ok(Some(due));
        }
        // Lane capture-fixes: a wait at the end longer than before is said,
        // with the most it can last.
        let (patience, behind) = verdict_waits();
        if let Some(oldest) = r.owed.iter().map(|o| o.since.elapsed()).max()
            && oldest >= patience
        {
            let left = behind.saturating_sub(oldest).as_secs().max(1);
            update(ctx.s, |v| {
                v.message = format!(
                    "Checking the last planes on the PC… · the PC is checking slowly: \
                     {} to come, waiting at most {left} s more",
                    if r.owed.len() == 1 {
                        "1 check".to_owned()
                    } else {
                        format!("{} checks", r.owed.len())
                    }
                )
            });
        }
        if !checkpoint(c, ctx.s, ctx.control, Phase::Capturing)? {
            return Ok(None);
        }
        thread::sleep(Duration::from_millis(150));
    }
}

/// The retakes due now, between planes: error correction's (the PC's
/// checks collected, `wait`ing for one as [`collect_verdicts`] does) and
/// the user's queued ones (h-retake). `captured`: planes taken so far.
/// `None` when the run was stopped.
fn due_retakes(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    r: &mut Retakes,
    captured: usize,
    wait: bool,
) -> Result<Option<Vec<(Owed, String)>>> {
    let mut due = Vec::new();
    if r.verify {
        match collect_verdicts(c, ctx, log, r, wait)? {
            Some(d) => due = d,
            None => return Ok(None),
        }
    }
    let manual = manual_due(ctx, log, r, captured, &due)?;
    due.extend(manual);
    Ok(Some(due))
}

/// The user's queued retakes that can be taken now. A plane whose newest
/// group is still being checked waits for its check; one whose newest try
/// passed, or that error correction is retaking anyway, is not taken again
/// (a later try is the one the stack uses, so a retake could only replace a
/// pass); one not taken yet is refused. Each is said in the journal.
fn manual_due(
    ctx: &Run,
    log: &mut Journal,
    r: &Retakes,
    captured: usize,
    auto: &[(Owed, String)],
) -> Result<Vec<(Owed, String)>> {
    let queue = std::mem::take(&mut ctx.s.lock().unwrap().retake_queue);
    let mut keep = Vec::new();
    let mut out = Vec::new();
    for plane in queue {
        let skip = |log: &mut Journal, why: &str| {
            log.record("manual_retake_skipped", json!({"plane":plane,"reason":why}))
        };
        let Some(ordinal) = r.ordinal_of(plane).filter(|o| *o < captured) else {
            skip(log, "not taken yet")?;
            continue;
        };
        if out
            .iter()
            .any(|(o, _): &(Owed, String)| o.ordinal == ordinal)
        {
            continue;
        }
        if auto.iter().any(|(o, _)| o.ordinal == ordinal) {
            skip(log, "error correction is taking it again")?;
            continue;
        }
        if r.owed.iter().any(|o| o.ordinal == ordinal) {
            keep.push(plane);
            continue;
        }
        let record = &r.planes[&ordinal];
        if record.passed == Some(true) {
            skip(log, "its newest try passed")?;
            continue;
        }
        out.push((
            Owed {
                ordinal,
                target: record.target,
                plane: record.plane,
                group: record.group.clone(),
                retakes: record.retakes,
                since: Instant::now(),
                manual: true,
            },
            "asked for by the user".to_owned(),
        ));
    }
    if !keep.is_empty() {
        let mut v = ctx.s.lock().unwrap();
        keep.append(&mut v.retake_queue);
        v.retake_queue = keep;
    }
    out.sort_by_key(|(o, _)| o.ordinal);
    Ok(out)
}

/// Visits a plane again for a retake: below it by the approach move, so it
/// is reached from the capture side as before, then a group recorded under
/// the plane's own number. Its check is owed like any other group's.
#[allow(clippy::too_many_arguments)]
fn retake(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    r: &mut Retakes,
    o: Owed,
    reason: &str,
    next: Option<(u16, u32)>,
    tier: Tier,
) -> Result<bool> {
    let n = o.retakes + 1;
    let mut intent =
        json!({"ordinal":o.ordinal,"target":o.target,"group":o.group,"retake":n,"reason":reason});
    if o.manual {
        intent["manual"] = json!(true);
        intent["plane"] = json!(o.plane.unwrap_or(o.ordinal as u64 + 1));
    }
    let checked = tier == Tier::BASE || (ctx.own_shutters && tier.name == Tier::BASE.name);
    if !checked {
        intent["tier"] = json!(tier.name);
    }
    if let Some(shutter) = tier.shutter {
        intent["shutter"] = json!(shutter);
    }
    log.record("retake_intent", intent)?;
    update(ctx.s, |v| {
        v.message = if o.manual {
            format!(
                "Plane {} of {} · retaking, as asked",
                o.ordinal + 1,
                v.total
            )
        } else {
            format!(
                "Plane {} of {} · retaking: {reason}",
                o.ordinal + 1,
                v.total
            )
        }
    });
    let below =
        u16::try_from(i32::from(o.target) - ctx.plan.direction() * i32::from(ctx.plan.approach))
            .context("Retake approach beyond the lens limit")?;
    let reached = c.focus(below, ctx.plan.settle_ms).and_then(|first| {
        let at = focus_plane(
            c,
            ctx.plan,
            log,
            o.ordinal,
            o.target,
            after_approach(ctx.plan.settle_ms),
        )?;
        Ok((first, at))
    });
    // Nothing was exposed: the plane keeps the group it has, and the run
    // goes on (owner, 2026-11-24: a retake's focus failure ended the
    // capture half way).
    let (first, at) = match reached {
        Ok(moves) => moves,
        Err(e) => {
            log.record(
                "retake_abandoned",
                json!({"ordinal":o.ordinal,"target":o.target,"group":o.group,"retake":n,"reason":format!("{e:#}")}),
            )?;
            update(ctx.s, |v| {
                v.message = format!(
                    "Plane {} of {} · the retake could not reach focus; its last group is kept",
                    o.ordinal + 1,
                    v.total
                )
            });
            return Ok(true);
        }
    };
    log.record(
        "retake_focus",
        json!({"ordinal":o.ordinal,"target":o.target,"approach":first,"response":at}),
    )?;
    if !checkpoint(c, ctx.s, ctx.control, Phase::Capturing)? {
        return Ok(false);
    }
    // A positions run's own shutter for the plane (survey 2026-12-05 F1: the
    // camera holds the last position's, and the retake stopped the run).
    if let Some(shutter) = tier.shutter {
        set_shutter(c, ctx.s, log, o.ordinal, shutter)?;
    }
    c.retake_plane(o.plane);
    let Some(response) = take_group(c, ctx, log, o.ordinal, o.target, next, tier)? else {
        return Ok(false);
    };
    // A pass of another tier is not checked as a retake (plan X3).
    if checked {
        r.planes.entry(o.ordinal).or_default().plane = o.plane;
        r.taken(o.ordinal, o.target, &response, n, o.manual)?;
    }
    Ok(true)
}

/// Managed power: the light on and warmed before the first exposure, its
/// load confirmed. `false` when the run was stopped meanwhile.
fn warm_light(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    rig: &RigPower,
    warmup: u32,
) -> Result<bool> {
    // Plan Q3: a light this controller switched on long enough ago is warm
    // already (a test shot after a test shot waited the whole warm-up).
    let warm = rig.light_on_for().unwrap_or(Duration::ZERO);
    let left = Duration::from_secs(u64::from(warmup)).saturating_sub(warm);
    update(s, |v| {
        v.power_error = None;
        v.message = if left.is_zero() {
            "Studio light on and warm".into()
        } else {
            format!("Studio light on · warming for {} s", left.as_secs().max(1))
        };
        v.starting = Some(Starting {
            stage: "light",
            since: Instant::now(),
            seconds: Some(left.as_secs_f64()),
            detail: None,
        });
    });
    rig.set(Outlet::Light, true)?;
    let until = Instant::now() + left;
    while Instant::now() < until {
        if !checkpoint(c, s, control, Phase::Capturing)? {
            return Ok(false);
        }
        thread::sleep(Duration::from_millis(100));
    }
    // The meter can still show the previous zero for a moment after the relay closes.
    let meter_deadline = Instant::now() + Duration::from_secs(5);
    loop {
        let reading = rig.read(Outlet::Light)?;
        if reading["on"] == true && reading["watts"].as_f64().is_some_and(|w| w > 0.) {
            return Ok(true);
        }
        ensure!(
            reading["on"] == true && Instant::now() < meter_deadline,
            "Light outlet has no measured load. Switch the KL 1500 LCD on and check its power cord before starting"
        );
        if !checkpoint(c, s, control, Phase::Capturing)? {
            return Ok(false);
        }
        thread::sleep(Duration::from_millis(200));
    }
}

/// The camera's time on, whether it is exact, and where it comes from: its
/// plug as this controller read it, else (no plug, or the plug not read on)
/// the time since this controller connected it, a lower bound.
fn camera_age(rig: Option<&RigPower>, v: &Snapshot) -> Option<(Duration, bool, AgeSource)> {
    if let Some((age, known)) = rig.and_then(RigPower::camera_on_for) {
        return Some((age, known, AgeSource::Plug));
    }
    v.connected_at
        .filter(|_| v.connected)
        .map(|t| (t.elapsed(), false, AgeSource::Connected))
}

/// The camera's warmth by `rule` now, with the owner's ask to wait out a
/// lower-bound age ([`Snapshot::wait_warm_up`]).
fn warmth_now(rule: &WarmUpRule, rig: Option<&RigPower>, v: &Snapshot) -> Option<Warmth> {
    camera_age(rig, v)
        .map(|(age, known, source)| Warmth::new(rule, age, known, source).requested(v.wait_warm_up))
}

/// The program's warm-up entry (survey 2 V2, V15; the owner's 5.3): before
/// the first plane, wait until the camera is warm by `rule`, said in the
/// state's `starting` (stage `camera`, with what it waits for) and in the
/// journal (`camera_warm_up`). `lead`: stop that much early (the light's own
/// warm-up runs in it). The owner can start at once (`skip_warm_up`). Each
/// wait is a checkpoint, so Pause and Stop act within 100 ms. `false` when
/// the run was stopped.
fn warm_camera(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    rig: Option<&RigPower>,
    rule: &WarmUpRule,
    lead: Duration,
    log: &mut Journal,
) -> Result<bool> {
    let started = Instant::now();
    let asked = s.lock().unwrap().wait_warm_up;
    let read = || camera_age(rig, &s.lock().unwrap());
    let warmth = |(a, known, source): (Duration, bool, AgeSource)| {
        Warmth::new(rule, a, known, source).requested(asked)
    };
    // No clock at all (not connected, no plug): nothing to wait for.
    let Some(first) = read() else {
        log.record(
            "camera_warm_up",
            json!({"rule":rule,"target":rule.target(),"outcome":"no_clock","waited_s":0.0}),
        )?;
        return Ok(true);
    };
    let start = warmth(first);
    // A lower-bound age offers the wait and does not impose it (review
    // 2026-12-07 section 5); the journal says so.
    let mut outcome = if start.offered_wait_s > start.wait_s + lead.as_secs_f64() {
        "offered"
    } else {
        "warm"
    };
    // The last reading and when it was made: a clock lost during the wait
    // (the connection gone, no plug) counts on from it rather than freezing
    // the wait (review 2026-12-07 section 5).
    let mut last = (first, Instant::now());
    loop {
        let age = match read() {
            Some(a) => {
                last = (a, Instant::now());
                a
            }
            None => (last.0.0 + last.1.elapsed(), last.0.1, last.0.2),
        };
        let now = warmth(age);
        let left = Duration::from_secs_f64(now.wait_s);
        if left <= lead {
            break;
        }
        if s.lock().unwrap().skip_warm_up {
            outcome = "skipped";
            break;
        }
        outcome = "waited";
        let mut detail = now.json();
        detail["target"] = json!(rule.target());
        detail["max_rate_px_min"] = json!(rule.max_rate_px_min);
        detail["mode"] = json!(rule.mode);
        update(s, |v| {
            v.message = format!(
                "Warming the camera · {} · drift {:.2} px/min now · about {} min",
                rule.target(),
                now.rate_px_min,
                (left.saturating_sub(lead).as_secs_f64() / 60.0)
                    .ceil()
                    .max(1.0)
            );
            v.starting = Some(Starting {
                stage: "camera",
                since: v
                    .starting
                    .as_ref()
                    .filter(|st| st.stage == "camera")
                    .map_or(started, |st| st.since),
                seconds: Some(left.saturating_sub(lead).as_secs_f64()),
                detail: Some(detail),
            });
        });
        if !checkpoint(c, s, control, Phase::Capturing)? {
            log.record(
                "camera_warm_up",
                json!({"rule":rule,"target":rule.target(),"start":start.json(),
                    "outcome":"stopped","waited_s":started.elapsed().as_secs_f64()}),
            )?;
            return Ok(false);
        }
        // Live view keeps running while the camera warms.
        if let Err(e) = preview(c, s) {
            s.lock().unwrap().preview_error = Some(e.to_string());
        }
        thread::sleep(Duration::from_millis(100));
    }
    let end = read().map(warmth);
    update(s, |v| {
        if v.starting.as_ref().is_some_and(|st| st.stage == "camera") {
            v.starting = None;
        }
    });
    log.record(
        "camera_warm_up",
        json!({"rule":rule,"target":rule.target(),"start":start.json(),
            "end":end.map(|w| w.json()),"lead_s":lead.as_secs_f64(),
            "outcome":outcome,"waited_s":started.elapsed().as_secs_f64()}),
    )?;
    Ok(true)
}

/// V3: plane `ordinal` (at `target`) taken again as a sentinel: below it by
/// the approach move and up to it, as a retake is, then a group at the base
/// exposure recorded under the plane's own number with tier `sentinel`, so
/// the stack never uses it as the plane. A focus failure leaves it out and
/// the run goes on. Journalled `sentinel_intent`, `sentinel_focus`,
/// `sentinel_complete` (or `sentinel_abandoned`). `false` when stopped.
#[allow(clippy::too_many_arguments)]
fn sentinel(
    c: &mut dyn Camera,
    ctx: &Run,
    log: &mut Journal,
    r: &Retakes,
    ordinal: usize,
    target: u16,
    visit: Visit,
    count: (usize, usize),
) -> Result<bool> {
    let plane = r.planes.get(&ordinal).and_then(|p| p.plane);
    let number = plane.unwrap_or(ordinal as u64 + 1);
    log.record(
        "sentinel_intent",
        json!({"ordinal":ordinal,"target":target,"plane":number,"visit":visit.name()}),
    )?;
    update(ctx.s, |v| {
        v.message = format!(
            "Sentinel {} of {} ({} of the stack) · plane {number} again · focus {target}",
            count.0,
            count.1,
            visit.name()
        )
    });
    let below =
        u16::try_from(i32::from(target) - ctx.plan.direction() * i32::from(ctx.plan.approach))
            .context("Sentinel approach beyond the lens limit")?;
    let reached = c.focus(below, ctx.plan.settle_ms).and_then(|first| {
        let at = focus_plane(
            c,
            ctx.plan,
            log,
            ordinal,
            target,
            after_approach(ctx.plan.settle_ms),
        )?;
        Ok((first, at))
    });
    let (first, at) = match reached {
        Ok(moves) => moves,
        Err(e) => {
            log.record(
                "sentinel_abandoned",
                json!({"ordinal":ordinal,"target":target,"visit":visit.name(),"reason":format!("{e:#}")}),
            )?;
            return Ok(true);
        }
    };
    log.record(
        "sentinel_focus",
        json!({"ordinal":ordinal,"target":target,"approach":first,"response":at}),
    )?;
    if !checkpoint(c, ctx.s, ctx.control, Phase::Capturing)? {
        return Ok(false);
    }
    c.retake_plane(plane);
    let tier = Tier {
        name: "sentinel",
        shutter: None,
    };
    let Some(response) = take_group(c, ctx, log, ordinal, target, None, tier)? else {
        return Ok(false);
    };
    log.record(
        "sentinel_complete",
        json!({"ordinal":ordinal,"target":target,"plane":plane_of(&response).unwrap_or(number),
            "visit":visit.name(),"group":group_key(&response)}),
    )?;
    Ok(true)
}

/// An ended capture as its journal records it: what a retake afterwards
/// needs to take a plane exactly as the capture did.
struct RunRecord {
    plan: Plan,
    positions: Vec<u16>,
    shots: u64,
    /// The camera's status at the start: the exposure every group must match.
    initial: Value,
    /// RAWs recorded, and planes numbered, so far.
    frames: usize,
    planes: usize,
    /// Each plane's groups so far and its newest group's identity.
    tries: std::collections::BTreeMap<u64, (usize, String)>,
}

impl RunRecord {
    fn read(directory: &std::path::Path) -> Result<Self> {
        let manifest: Value = serde_json::from_slice(
            &std::fs::read(directory.join("manifest.json"))
                .context("Read the capture's manifest")?,
        )?;
        ensure!(
            matches!(
                manifest["capture_kind"].as_str(),
                Some("plan" | "positions")
            ),
            "Only a stack's planes can be retaken"
        );
        ensure!(
            manifest["raw_destination"] == "host-pc",
            "Retakes bind to the PC's plane records; this capture kept its RAWs on the card"
        );
        ensure!(
            directory.join("result.json").is_file(),
            "The capture has not ended yet"
        );
        let plan: Plan = serde_json::from_value(manifest["plan"].clone())?;
        let positions: Vec<u16> = serde_json::from_value(manifest["focus_positions"].clone())?;
        let mut record = Self {
            plan,
            positions,
            shots: manifest["pixel_shift_shots"].as_u64().unwrap_or(1),
            initial: manifest["initial_status"].clone(),
            frames: 0,
            planes: 0,
            tries: Default::default(),
        };
        let events = std::fs::read_to_string(directory.join("events.jsonl"))
            .context("Read the capture's journal")?;
        for line in events.lines() {
            let Ok(v) = serde_json::from_str::<Value>(line) else {
                continue;
            };
            if !matches!(
                v["event"].as_str(),
                Some("capture_buffered" | "capture_complete")
            ) {
                continue;
            }
            let response = &v["data"]["response"];
            let files = response["files"].as_array().map_or(0, Vec::len);
            record.frames += files;
            let plane = plane_of(response)
                .or_else(|| v["data"]["ordinal"].as_u64().map(|o| o + 1))
                .context("A captured group has no plane")?;
            record.planes = record.planes.max(plane as usize);
            // A sentinel group (V3) is not one of the plane's tries.
            if v["data"]["tier"] == "sentinel" {
                continue;
            }
            let entry = record.tries.entry(plane).or_default();
            entry.0 += 1;
            if let Some(group) = group_key(response) {
                entry.1 = group;
            }
        }
        Ok(record)
    }
}

/// Manual retakes after a capture ended (h-retake): each plane asked for is
/// visited again through the approach move, as error correction does, and
/// a group recorded under its own plane number in the same run, so the
/// stack, which uses a plane's last complete group, uses it. The camera must
/// be as the capture was: the same body, RAWs a plane, program, ISO, shutter
/// and aperture. A plane whose newest try passed its check is not taken
/// again. The journal records the start and the end
/// (`followup_started`/`followup_finished`), and each retake as the user's.
fn followup(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    planes: Vec<u64>,
    pass: Option<Pass>,
    managed: Option<(&RigPower, u32)>,
) -> Result<()> {
    let directory = s
        .lock()
        .unwrap()
        .journal
        .clone()
        .context("No capture to retake planes of")?;
    let record = RunRecord::read(&directory)?;
    let mut planes = planes;
    planes.sort_unstable();
    planes.dedup();
    let count = record.positions.len() as u64;
    ensure!(
        !planes.is_empty() && planes.iter().all(|p| (1..=count).contains(p)),
        "Choose planes 1-{count}"
    );
    ensure!(
        planes.iter().all(|p| record.tries.contains_key(p)),
        "Only planes the capture took can be taken again"
    );
    let status = refresh(c, s)?;
    validate_exposure(&status)?;
    ensure!(
        status["capture_destination"] == "host-pc",
        "Retakes go to the PC, as the capture did; the camera is saving to its card"
    );
    ensure!(
        status["model"] == record.initial["model"],
        "This is not the camera the capture was taken with"
    );
    ensure!(
        status["pixel_shift_shots"].as_u64().unwrap_or(1) == record.shots,
        "Set the camera back to {} RAW{} a plane, as the capture was taken",
        record.shots,
        if record.shots == 1 { "" } else { "s" }
    );
    for key in [
        "ExposureProgramMode",
        "IsoSensitivity",
        "ShutterSpeed",
        "FNumber",
    ] {
        ensure!(
            property(&status, key) == property(&record.initial, key),
            "{key} differs from the capture's; set it back before retaking its planes"
        );
    }
    let shots = record.shots;
    c.prepare_stack(
        planes.len() * shots as usize,
        crate::capacity::raw_limit(&status),
    )?;
    let mut log = Journal::reopen(&directory)?;
    c.resume_run(&directory, record.frames, record.planes)?;
    while !c.prepare_capture()? {
        thread::sleep(Duration::from_millis(100));
    }
    let before = s.lock().unwrap().phase.clone();
    let asked = planes.clone();
    update(s, |v| {
        v.phase = Phase::Capturing;
        v.failure = None;
        v.retake_queue.clear();
        v.followup = Some(Followup {
            planes: asked,
            taken: 0,
            skipped: 0,
        });
        v.message = format!(
            "Retaking {} plane{} of the capture…",
            planes.len(),
            if planes.len() == 1 { "" } else { "s" }
        );
    });
    let mut started = json!({"planes":planes,"manual":true});
    if let Some(p) = pass {
        started["tier"] = json!(p.tier.name);
        started["shutter"] = json!(p.tier.shutter);
    }
    log.record("followup_started", started)?;
    c.sync_journal(&directory)?;
    let mut light_requested = false;
    let (mut taken, mut skipped) = (0usize, 0usize);
    // C8 (R3): every frame that ends up in the stack is taken under its
    // holds, these too: hold, settle, frames, release, as a capture does.
    let holds = s.lock().unwrap().holds.clone();
    // Session-hold round 2: as a capture's Start, kept holds are taken now
    // (the light's warm-up comes first) and given back after a fault.
    let mut start_holds = StartHolds::claim(
        holds.clone(),
        crate::hold::longest_shutter([pass
            .and_then(|p| p.tier.shutter)
            .or_else(|| property(&record.initial, "ShutterSpeed"))]),
    );
    let mut hold_refused: Option<String> = None;
    let result = (|| -> Result<bool> {
        if let Some((rig, warmup)) = managed {
            light_requested = true;
            if !warm_light(c, s, control, rig, warmup)? {
                update(s, |v| v.starting = None);
                return Ok(false);
            }
            update(s, |v| v.starting = None);
        }
        if let Some(h) = &holds {
            let shutter = pass
                .and_then(|p| p.tier.shutter)
                .or_else(|| property(&record.initial, "ShutterSpeed"));
            let begun = h.begin_followup(crate::hold::longest_shutter([shutter]), &mut log)?;
            if let Some(why) = begun.refused {
                hold_refused = Some(why);
                return Ok(false);
            }
            if !begun.names.is_empty() {
                if !settle_holds(c, s, control, begun.settle, &begun.names)? {
                    return Ok(false);
                }
                h.settled(&mut log)?;
            }
        }
        let ctx = Run {
            s,
            control,
            plan: &record.plan,
            shots,
            initial: &record.initial,
            own_shutters: false,
            rig: managed.map(|(r, _)| r),
            holds: holds.as_deref(),
            taken: Default::default(),
        };
        let mut r = Retakes::default();
        let mut next = 0;
        loop {
            // Planes asked for meanwhile join the list, in turn.
            let more = std::mem::take(&mut s.lock().unwrap().retake_queue);
            for plane in more {
                if planes.contains(&plane) {
                    continue;
                }
                if !record.tries.contains_key(&plane) {
                    log.record(
                        "manual_retake_skipped",
                        json!({"plane":plane,"reason":"not taken by the capture"}),
                    )?;
                    continue;
                }
                planes.push(plane);
                update(s, |v| {
                    if let Some(f) = &mut v.followup {
                        f.planes.push(plane);
                    }
                });
            }
            let Some(&plane) = planes.get(next) else {
                break;
            };
            next += 1;
            if !checkpoint(c, s, control, Phase::Capturing)? {
                return Ok(false);
            }
            let ordinal = (plane - 1) as usize;
            let (tries, group) = record.tries[&plane].clone();
            // Its newest try passed (a retake during the capture): a later
            // try would replace it in the stack. A pass of another tier
            // replaces nothing: it is always taken.
            if pass.is_none()
                && !group.is_empty()
                && let Ok(Some(v)) = c.verdict(&group)
                && check_passed(&v)
            {
                skipped += 1;
                log.record(
                    "manual_retake_skipped",
                    json!({"plane":plane,"reason":"its newest try passed"}),
                )?;
                update(s, |v| {
                    if let Some(f) = &mut v.followup {
                        f.skipped = skipped;
                    }
                });
                continue;
            }
            let o = Owed {
                ordinal,
                target: record.positions[ordinal],
                plane: Some(plane),
                group,
                retakes: tries.saturating_sub(1),
                since: Instant::now(),
                manual: true,
            };
            // A pass sets its shutter before each group (a retake in between
            // may have needed the base one) and puts it back at the end.
            if let Some(shutter) = pass.and_then(|p| p.tier.shutter) {
                set_shutter(c, s, &mut log, ordinal, shutter)?;
            }
            if !retake(
                c,
                &ctx,
                &mut log,
                &mut r,
                o,
                if pass.is_some() {
                    "a pass of another exposure, asked for after the capture"
                } else {
                    "asked for by the user after the capture"
                },
                None,
                pass.map_or(Tier::BASE, |p| p.tier),
            )? {
                return Ok(false);
            }
            taken += 1;
            update(s, |v| {
                if let Some(f) = &mut v.followup {
                    f.taken = taken;
                }
            });
        }
        Ok(true)
    })();
    // C8 step 5: release always happens, before anything else is tidied.
    // Lane session-hold: retakes that completed keep the holds, as a stack.
    if let Some(h) = &holds
        && let Err(e) = h.end_complete(&mut log, matches!(result, Ok(true)))
    {
        update(s, |v| {
            v.message = format!("Release the holds by hand: {e:#}")
        });
    }
    // A pass leaves the camera at the capture's own shutter.
    if pass.is_some()
        && let Some(back) = property(&record.initial, "ShutterSpeed")
        && let Err(e) = set_shutter(c, s, &mut log, 0, back)
    {
        update(s, |v| {
            v.message = format!("Set the shutter back by hand: {e:#}")
        });
    }
    let dropped = std::mem::take(&mut s.lock().unwrap().retake_queue);
    if !dropped.is_empty() {
        log.record(
            "manual_retakes_dropped",
            json!({"planes":dropped,"reason":"the retakes ended before they were taken"}),
        )?;
    }
    let result = result.and_then(|done| {
        update(s, |v| {
            v.message = "Saving the retaken RAWs on the PC…".into()
        });
        c.finish_transfers()?;
        Ok(done)
    });
    match result {
        Ok(done) => {
            let mut finished = json!({"outcome":if done {"complete"} else {"stopped"},"taken":taken,"skipped":skipped});
            if let Some(why) = &hold_refused {
                finished["message"] = json!(why);
            }
            log.record("followup_finished", finished)?;
            c.sync_journal(&directory)?;
            c.finish_transfers()?;
            update(s, |v| {
                v.followup = None;
                v.phase = if matches!(before, Phase::Complete | Phase::Stopped) {
                    before
                } else {
                    Phase::Complete
                };
                v.message = match &hold_refused {
                    // C8: a hold with `on_fail: stop` failed.
                    Some(why) => format!("Retakes not started · {why}"),
                    None => format!(
                        "{} · {taken} plane{} retaken{}; RAWs saved on the PC",
                        if done {
                            "Retakes done"
                        } else {
                            "Retakes stopped"
                        },
                        if taken == 1 { "" } else { "s" },
                        if skipped > 0 {
                            format!(", {skipped} skipped (their newest try passed)")
                        } else {
                            String::new()
                        }
                    ),
                };
            });
            start_holds.done();
            Ok(())
        }
        Err(e) => {
            // Lane session-hold: a fault after the end keeps nothing
            // (`start_holds` gives kept holds back when it goes).
            if let Some((rig, _)) = managed
                && light_requested
                && !s.lock().unwrap().exposure_uncertain
                && let Err(power_error) = rig.set(Outlet::Light, false)
            {
                update(s, |v| {
                    v.power_error = Some(format!("Check the light outlet: {power_error:#}"))
                });
            }
            if log
                .record(
                    "followup_finished",
                    json!({"outcome":"uncertain","taken":taken,"skipped":skipped,"message":format!("{e:#}")}),
                )
                .is_ok()
            {
                let _ = c.sync_journal(&directory);
            }
            update(s, |v| v.followup = None);
            Err(e)
        }
    }
}

/// Explicit positions must keep the plan's approach direction so that every
/// plane is reached from the same side (repeats are allowed: a burst).
pub fn validate_positions(plan: &Plan, positions: &[u16]) -> Result<()> {
    ensure!(
        (1..=4096).contains(&positions.len()),
        "Choose 1-4096 focus positions"
    );
    let direction = plan.direction();
    ensure!(
        positions
            .windows(2)
            .all(|w| (i32::from(w[1]) - i32::from(w[0])) * direction >= 0),
        "Positions must follow the capture direction so each plane is approached from the same side"
    );
    u16::try_from(i32::from(positions[0]) - direction * i32::from(plan.approach))
        .ok()
        .context("Shorten Approach; the first position is too close to the lens limit")?;
    Ok(())
}

/// Why the camera's exposure settings cannot start a stack, or `None`: M
/// mode, a fixed ISO and a timed shutter. The one rule behind both the check
/// before every capture and survey ([`validate_exposure`]) and the state's
/// `exposure.problem` (H1, Studio 2), so a controller can show it before Start.
pub fn exposure_problem(status: &Value) -> Option<&'static str> {
    if property(status, "ExposureProgramMode") != Some(1) {
        return Some("Set the camera to M (manual exposure) before starting a stack");
    }
    if !property(status, "IsoSensitivity").is_some_and(|v| v & 0x00ff_ffff != 0x00ff_ffff) {
        return Some("Choose fixed ISO before starting a stack");
    }
    if !property(status, "ShutterSpeed").is_some_and(|v| v != 0) {
        return Some("Choose a timed shutter exposure; Bulb is not supported");
    }
    None
}
/// The camera's exposure program as a letter (`M`, `P`, `A`, `S`), `other`
/// for any other program, or `None` when the camera does not report one.
pub fn exposure_mode(status: &Value) -> Option<&'static str> {
    property(status, "ExposureProgramMode").map(|mode| match mode {
        1 => "M",
        2 => "P",
        3 => "A",
        4 => "S",
        _ => "other",
    })
}
fn validate_exposure(status: &Value) -> Result<()> {
    if let Some(problem) = exposure_problem(status) {
        bail!(problem);
    }
    Ok(())
}
fn validate_capture(reply: &Value) -> Result<()> {
    if reply["destination"] == "host-pc-queue" {
        let shots = reply["pixel_shift_shots"].as_u64().unwrap_or(1);
        ensure!(matches!(shots, 1 | 4), "Unsupported group size");
        let group = reply["camera_reply"]["completion"] == "ptp-group-complete";
        if shots == 4 || group {
            ensure!(
                reply["group_complete"] == true
                    && reply["camera_reply"]["completion"] == "ptp-group-complete"
                    && reply["camera_reply"]["group_idle"] == true
                    && reply["camera_reply"]["buffer_empty"] == true,
                "Incomplete pixel-shift group"
            );
        }
        ensure!(
            reply["completion"] == "ram-queued-sha256"
                && reply["file_verification"] == "ram-sha256"
                && reply["raw_compression"] == if group { "uncompressed" } else { "lossless-l" },
            "RAM capture acknowledgement is incomplete"
        );
        let files = reply["files"]
            .as_array()
            .context("Missing queued RAW binding")?;
        ensure!(files.len() == shots as usize, "Incomplete RAW group");
        let mut names = std::collections::HashSet::new();
        for (index, file) in files.iter().enumerate() {
            ensure!(
                names.insert(file["name"].as_str()),
                "Duplicate RAW group member"
            );
            if shots == 4 {
                ensure!(
                    file["member_index"] == index + 1
                        && file["members"] == 4
                        && file["group_id"].as_str().is_some_and(|v| !v.is_empty())
                        && file["group_id"] == files[0]["group_id"],
                    "Mixed or unordered pixel-shift group"
                );
            }
            ensure!(
                file["durable"] == false
                    && file["bytes"]
                        .as_u64()
                        .is_some_and(|n| (1024..=crate::receiver::MAX_RAW).contains(&n))
                    && file["sha256"]
                        .as_str()
                        .is_some_and(|s| s.len() == 64 && s.bytes().all(|c| c.is_ascii_hexdigit()))
                    && file["name"]
                        .as_str()
                        .is_some_and(crate::receiver::safe_name),
                "Queued RAW binding is invalid"
            );
        }
        return Ok(());
    }
    if reply["destination"] == "host-pc" {
        ensure!(
            reply["completion"] == "pc-durable-sha256"
                && reply["file_verification"] == "sha256"
                && reply["raw_compression"] == "lossless-l",
            "PC capture acknowledgement is incomplete"
        );
        let files = reply["files"]
            .as_array()
            .context("Missing PC file receipt")?;
        ensure!(files.len() == 1, "Expected exactly one RAW per focus plane");
        let file = &files[0];
        ensure!(
            file["durable"] == true
                && file["bytes"].as_u64().is_some_and(|n| n >= 1024)
                && file["sha256"]
                    .as_str()
                    .is_some_and(|s| s.len() == 64 && s.bytes().all(|c| c.is_ascii_hexdigit()))
                && file["path"].as_str().is_some_and(|s| !s.is_empty()),
            "PC file receipt failed durability/checksum checks"
        );
        return Ok(());
    }
    for (key, expected) in [
        ("captured_events", json!(1)),
        ("destination", json!("memory-card")),
        ("card_state", json!("not-writing")),
        ("bracket_idle", json!(true)),
        ("completion", json!("camera-events-and-card-idle")),
        ("file_verification", json!("not-performed")),
        ("files", json!([])),
    ] {
        ensure!(
            reply[key] == expected,
            "Capture acknowledgement mismatch for {key}; no retry or further focus move"
        );
    }
    Ok(())
}

fn scan(
    c: &mut dyn Camera,
    s: &Shared,
    control: &AtomicU8,
    mut plan: Plan,
    roi: Roi,
) -> Result<()> {
    ensure!(roi.valid(), "Select a subject region first");
    ensure!(
        plan.start.abs_diff(plan.end) >= 8,
        "Choose rough start and end marks at least eight units apart"
    );
    let distance = plan.start.abs_diff(plan.end);
    plan.step = (u32::from(distance).div_ceil(32) as u16).max(1);
    let positions = plan.positions()?;
    // Auto survey requires full-frame live view; camera magnification changes the ROI.
    let status = refresh(c, s)?;
    if property(&status, "Focus_Magnifier_Setting").is_some_and(|v| v >> 32 > 10) {
        bail!("Turn camera magnification off before a focus survey");
    }
    validate_exposure(&status)?;
    update(s, |v| {
        v.phase = Phase::Scanning;
        v.capture_run = false;
        v.sequence_id += 1;
        v.samples.clear();
        v.suggestion = None;
        v.completed = 0;
        v.total = positions.len();
        v.message = "Preview survey · no RAW exposures".into();
        v.timing = None;
    });
    if !checkpoint(c, s, control, Phase::Scanning)? {
        phase(s, Phase::Stopped, "Survey stopped · no captures taken");
        return Ok(());
    }
    c.focus(plan.prestart()?, plan.settle_ms)?;
    let mut samples = Vec::new();
    for (i, position) in positions.iter().copied().enumerate() {
        if !checkpoint(c, s, control, Phase::Scanning)? {
            phase(s, Phase::Stopped, "Survey stopped · no captures taken");
            return Ok(());
        }
        let before = c.preview()?.frame;
        c.focus(position, plan.settle_ms)?;
        let mut curves = Vec::new();
        let mut deadline = Instant::now() + Duration::from_secs(5);
        let mut last = before;
        // Discard the first changed frame, then median three distinct previews.
        let mut discard = true;
        while curves.len() < 3 {
            let was_paused = control.load(Ordering::SeqCst) == PAUSE;
            if !checkpoint(c, s, control, Phase::Scanning)? {
                phase(s, Phase::Stopped, "Survey stopped · no captures taken");
                return Ok(());
            }
            if was_paused {
                deadline = Instant::now() + Duration::from_secs(5);
            }
            ensure!(
                Instant::now() < deadline,
                "Live view did not supply distinct fresh frames; use manual focus marks"
            );
            let frame = c.preview()?;
            if frame.frame != last && frame.frame != before {
                last = frame.frame;
                if discard {
                    discard = false;
                } else {
                    curves.push(bounds::scores(&frame.rgb, roi)?);
                }
                let mut v = s.lock().unwrap();
                v.preview = Some(Arc::new(frame));
                v.preview_at = Some(Instant::now());
                v.preview_generation += 1;
            }
            thread::sleep(Duration::from_millis(100));
        }
        let scores = (0..bounds::TILES)
            .map(|tile| {
                let mut values = [curves[0][tile], curves[1][tile], curves[2][tile]];
                values.sort_by(f32::total_cmp);
                values[1]
            })
            .collect();
        samples.push(Sample { position, scores });
        update(s, |v| {
            v.position = Some(position);
            v.completed = i + 1;
            v.samples = samples.clone();
            v.message = format!("Survey {} / {} · no RAW exposures", i + 1, positions.len());
        });
    }
    match bounds::suggest(&samples) {
        Ok(suggestion) => {
            let explanation = suggestion.explanation.clone();
            update(s, |v| {
                v.phase = Phase::Ready;
                v.suggestion = Some(suggestion);
                v.message = explanation;
            });
        }
        Err(e) => phase(s, Phase::Ready, e.to_string()),
    }
    Ok(())
}

#[cfg(test)]
#[path = "worker-camera-safe-tests.rs"]
mod camera_safe_tests;
#[cfg(test)]
#[path = "worker-checker-tests.rs"]
mod checker_tests;
#[cfg(test)]
#[path = "worker-focus-tests.rs"]
mod focus_tests;
#[cfg(test)]
#[path = "worker-hold-tests.rs"]
mod hold_tests;
#[cfg(test)]
#[path = "worker-program-tests.rs"]
mod program_tests;
#[cfg(test)]
#[path = "worker-retake-tests.rs"]
mod retake_tests;

#[cfg(test)]
mod tests {
    #[test]
    fn marking_reads_the_lens_even_if_the_idle_cache_is_stale() {
        let w = Worker::new(PathBuf::new(), true);
        w.send(0, Action::Connect).unwrap();
        let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        w.state.lock().unwrap().position = Some(1);
        assert_ne!(ready.position, Some(1));
        assert_eq!(
            w.mark_position(ready.revision, true).unwrap(),
            ready.position.unwrap()
        );
        assert_eq!(w.snapshot().position, ready.position);
    }
    #[test]
    fn four_shot_receipts_require_a_complete_ordered_single_group() {
        let files:Vec<_>=(1..=4).map(|n|json!({"name":format!("frame-{n:06}.ARW"),"bytes":122_968_064,
            "sha256":"a".repeat(64),"durable":false,"group_id":"ptp-test-1","member_index":n,"members":4})).collect();
        let good = json!({"destination":"host-pc-queue","completion":"ram-queued-sha256","file_verification":"ram-sha256",
            "raw_compression":"uncompressed","pixel_shift_shots":4,"group_complete":true,"files":files,
            "camera_reply":{"completion":"ptp-group-complete","group_idle":true,"buffer_empty":true}});
        validate_capture(&good).unwrap();
        for n in 0..4 {
            let mut bad = good.clone();
            bad["files"] = json!(files[..n]);
            assert!(validate_capture(&bad).is_err());
        }
        let mut bad = good.clone();
        bad["files"][3]["name"] = bad["files"][0]["name"].clone();
        assert!(validate_capture(&bad).is_err());
        let mut bad = good.clone();
        bad["files"][3]["group_id"] = json!("other-group");
        assert!(validate_capture(&bad).is_err());
        let mut bad = good.clone();
        bad["files"][0]["member_index"] = json!(2);
        assert!(validate_capture(&bad).is_err());
        for field in ["group_idle", "buffer_empty"] {
            let mut bad = good.clone();
            bad["camera_reply"][field] = json!(false);
            assert!(validate_capture(&bad).is_err());
        }
        let mut bad = good.clone();
        bad["pixel_shift_shots"] = json!(16);
        assert!(validate_capture(&bad).is_err());
        let mut bad = good;
        bad["raw_compression"] = json!("lossless-l");
        assert!(validate_capture(&bad).is_err());
    }
    use super::*;

    /// A four-shot camera storing to the PC whose checker fails the groups
    /// named in `retake` (or never answers, with `answer: false`).
    struct Checked {
        demo: Demo,
        captures: usize,
        focuses: Vec<u16>,
        settles: Vec<u32>,
        repeats: usize,
        asked: Vec<String>,
        retake: Vec<&'static str>,
        answer: bool,
        /// Each group's check is pending for this many asks first.
        late: usize,
        /// Focus moves and verdicts in the order they happened.
        ops: Vec<String>,
        /// Groups whose check reports 500 pinned sites (survey N16).
        pinned: Vec<&'static str>,
    }
    impl Checked {
        fn new(retake: Vec<&'static str>, answer: bool) -> Self {
            Self {
                demo: Demo {
                    shots: 4,
                    ..Demo::default()
                },
                captures: 0,
                focuses: Vec::new(),
                settles: Vec::new(),
                repeats: 0,
                asked: Vec::new(),
                retake,
                answer,
                late: 0,
                ops: Vec::new(),
                pinned: Vec::new(),
            }
        }
    }
    impl Camera for Checked {
        fn identity(&self) -> Value {
            self.demo.identity()
        }
        fn set_exposure(&mut self, iso: u64, shutter: u64) -> Result<()> {
            self.ops.push(format!("shutter {shutter}"));
            self.demo.set_exposure(iso, shutter)
        }
        fn status(&mut self) -> Result<Value> {
            let mut s = self.demo.status()?;
            s["capture_destination"] = json!("host-pc");
            s["raw_max_bytes"] = json!(crate::ptp::MEMBER_LIMIT);
            Ok(s)
        }
        fn configure(&mut self) -> Result<()> {
            Ok(())
        }
        fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
            self.focuses.push(target);
            self.settles.push(settle_ms);
            self.ops.push(format!("focus {target}"));
            self.demo.focus(target, settle_ms)
        }
        fn capture(&mut self, _: u32) -> Result<Value> {
            self.captures += 1;
            self.ops.push(format!("capture ptp-test-{}", self.captures));
            let n = self.captures;
            let files: Vec<_> = (1..=4)
                .map(|k| json!({"name":format!("frame-{:06}.ARW",(n-1)*4+k),"bytes":122_968_064,
                    "sha256":"a".repeat(64),"durable":false,"group_id":format!("ptp-test-{n}"),"member_index":k,"members":4}))
                .collect();
            Ok(
                json!({"destination":"host-pc-queue","completion":"ram-queued-sha256","file_verification":"ram-sha256",
                "raw_compression":"uncompressed","pixel_shift_shots":4,"group_complete":true,"files":files,
                "camera_reply":{"completion":"ptp-group-complete","group_idle":true,"buffer_empty":true}}),
            )
        }
        fn preview(&mut self) -> Result<Preview> {
            self.demo.preview()
        }
        fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
            Ok(())
        }
        fn disconnect(&mut self) -> Result<Value> {
            self.demo.disconnect()
        }
        fn verdict(&mut self, group: &str) -> Result<Option<Value>> {
            self.asked.push(group.to_owned());
            if !self.answer {
                bail!("no verdict store");
            }
            if self.asked.iter().filter(|g| *g == group).count() <= self.late {
                return Ok(None);
            }
            self.ops.push(format!("verdict {group}"));
            let retake = self.retake.contains(&group);
            let pinned = if self.pinned.contains(&group) { 500 } else { 0 };
            Ok(Some(
                json!({"state":"checked","retake":retake,"reason":if retake {"witness tiles disagree locally"} else {""},
                    "pinned":pinned}),
            ))
        }
        fn repeat_plane(&mut self) {
            self.repeats += 1;
        }
    }
    /// Frontier C5: with managed power the plugs get exactly the requests
    /// they got before C5 (the base commit sends the same, recorded in the
    /// lane's record through `STREHL_C5_RPC_LOG`), and without it none;
    /// each group's event carries the lamp's record, read from what the
    /// controller already holds.
    #[test]
    fn plug_requests_are_unchanged_and_groups_carry_the_lamp() {
        for managed in [true, false] {
            let plugs = crate::power::fixture::Plugs::start();
            let mut camera = Checked::new(vec![], true);
            let temp = tempfile::tempdir().unwrap();
            let shared = Arc::new(Mutex::new(Snapshot::default()));
            let plan = Plan {
                start: 60000,
                end: 60002,
                step: 1,
                ..Plan::default()
            };
            capture_program(
                &mut camera,
                &shared,
                &AtomicU8::new(RUN),
                plan,
                temp.path().into(),
                None,
                managed.then_some((&*plugs.rig, 0)),
                Some(&*plugs.rig),
                &ProgramSettings::off(),
            )
            .unwrap();
            let requests = plugs.requests();
            if let Ok(path) = std::env::var("STREHL_C5_RPC_LOG") {
                use std::io::Write;
                let mut f = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(path)
                    .unwrap();
                writeln!(f, "managed {managed}: {}", requests.join(" | ")).unwrap();
            }
            let light = "10.42.17.23";
            let want: Vec<String> = if managed {
                [
                    ("Shelly.GetDeviceInfo", "{}"),
                    ("Switch.GetStatus", "{\"id\":0}"),
                    ("Switch.Set", "{\"id\":0,\"on\":true}"),
                    ("Switch.GetStatus", "{\"id\":0}"),
                    ("Shelly.GetDeviceInfo", "{}"),
                    ("Switch.GetStatus", "{\"id\":0}"),
                ]
                .iter()
                .map(|(m, b)| format!("{m} {light} {b}"))
                .collect()
            } else {
                Vec::new()
            };
            assert_eq!(requests, want);
            // C5-LAMP-BEGIN
            let run = std::fs::read_dir(temp.path())
                .unwrap()
                .next()
                .unwrap()
                .unwrap()
                .path();
            let journal = std::fs::read_to_string(run.join("events.jsonl")).unwrap();
            let groups: Vec<Value> = journal
                .lines()
                .filter_map(|l| serde_json::from_str::<Value>(l).ok())
                .filter(|e| e["event"] == "capture_buffered")
                .collect();
            assert_eq!(groups.len(), 3);
            for g in &groups {
                let lamp = &g["data"]["lamp"];
                if managed {
                    assert_eq!(lamp["watts"], crate::power::fixture::LIGHT_WATTS);
                    assert_eq!(lamp["voltage"], crate::power::fixture::VOLTS);
                    assert!(
                        lamp["on_for_s"].as_f64().is_some_and(|t| t < 60.0),
                        "{lamp}"
                    );
                } else {
                    // Outlets but nothing read or switched: the fields are
                    // there and say they are not known.
                    assert_eq!(lamp["watts"], Value::Null, "{lamp}");
                    assert_eq!(lamp["on_for_s"], Value::Null, "{lamp}");
                }
            }
            // C5-LAMP-END
        }
    }
    fn checked_run(camera: &mut Checked, error_correction: bool) -> (Snapshot, String) {
        checked_positions(camera, error_correction, None, false)
    }
    fn checked_positions(
        camera: &mut Checked,
        error_correction: bool,
        positions: Option<Vec<u16>>,
        test: bool,
    ) -> (Snapshot, String) {
        let temp = tempfile::tempdir().unwrap();
        let shared = Arc::new(Mutex::new(Snapshot {
            error_correction,
            ..Snapshot::default()
        }));
        let plan = Plan {
            start: 60000,
            end: 60002,
            step: 1,
            ..Plan::default()
        };
        capture(
            camera,
            &shared,
            &AtomicU8::new(RUN),
            plan,
            temp.path().into(),
            positions.map(|positions| Explicit {
                positions,
                kind: if test {
                    PositionsKind::Test
                } else {
                    PositionsKind::Positions
                },
                shutters: None,
            }),
            None,
        )
        .unwrap();
        let run = std::fs::read_dir(temp.path())
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path();
        let journal = std::fs::read_to_string(run.join("events.jsonl")).unwrap();
        let s = shared.lock().unwrap().clone();
        (s, journal)
    }
    /// Survey 2026-12-05 F2: when the PC never checks, the highlight
    /// reactions waiting on its checks are given up with a journal event
    /// each, and error correction's going off says they stop too.
    #[test]
    fn a_highlight_reaction_given_up_is_said() {
        let mut camera = Checked::new(vec![], false);
        let temp = tempfile::tempdir().unwrap();
        let shared = Arc::new(Mutex::new(Snapshot {
            error_correction: true,
            ..Snapshot::default()
        }));
        let plan = Plan {
            start: 60000,
            end: 60002,
            step: 1,
            highlight: Some(crate::model::Highlight {
                react: true,
                ..crate::model::Highlight::single(393226, 1, 1, 3, 4)
            }),
            ..Plan::default()
        };
        capture(
            &mut camera,
            &shared,
            &AtomicU8::new(RUN),
            plan,
            temp.path().into(),
            None,
            None,
        )
        .unwrap();
        let dir = std::fs::read_dir(temp.path())
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path();
        let journal = std::fs::read_to_string(dir.join("events.jsonl")).unwrap();
        let off = journal
            .lines()
            .find(|l| l.contains("\"error_correction_off\""))
            .expect("error correction went off");
        assert!(off.contains("\"highlight_reactions\":\"off\""), "{off}");
        let given_up: Vec<&str> = journal
            .lines()
            .filter(|l| l.contains("\"highlight_reaction\""))
            .collect();
        assert_eq!(given_up.len(), 1, "{journal}");
        assert!(given_up[0].contains("\"shorter\":null"), "{}", given_up[0]);
        assert!(
            given_up[0].contains("the PC is not checking"),
            "{}",
            given_up[0]
        );
        // Three planes, each a base and a highlight group; no shorter one.
        assert_eq!(camera.captures, 6, "{:?}", camera.ops);
    }

    /// Survey N16: a plane whose shortest highlight group the PC finds still
    /// pinned gets one more highlight group two stops shorter (the nearest
    /// the camera offers), visited through the approach between planes,
    /// recorded as a highlight group under the plane's number; once a plane,
    /// and the camera ends at its base shutter. Without `react`, nothing.
    #[test]
    fn a_still_pinned_highlight_group_gets_a_shorter_one() {
        let run = |react: bool| {
            let mut camera = Checked::new(vec![], true);
            camera.pinned = vec!["ptp-test-2"];
            let base = camera.demo.status().unwrap()["properties"]["ShutterSpeed"]["value"]
                .as_u64()
                .unwrap();
            let temp = tempfile::tempdir().unwrap();
            let shared = Arc::new(Mutex::new(Snapshot {
                error_correction: true,
                ..Snapshot::default()
            }));
            // A highlight group at 0.6 s; nearest two stops under it the
            // camera offers 1/5 s (of 0.6, 1/5 and 1/10).
            let plan = Plan {
                start: 60000,
                end: 60002,
                step: 1,
                highlight: Some(crate::model::Highlight {
                    react,
                    ..crate::model::Highlight::single(393226, 1, 1, 3, 4)
                }),
                ..Plan::default()
            };
            capture(
                &mut camera,
                &shared,
                &AtomicU8::new(RUN),
                plan,
                temp.path().into(),
                None,
                None,
            )
            .unwrap();
            let dir = std::fs::read_dir(temp.path())
                .unwrap()
                .next()
                .unwrap()
                .unwrap()
                .path();
            let journal = std::fs::read_to_string(dir.join("events.jsonl")).unwrap();
            let last = camera.demo.status().unwrap()["properties"]["ShutterSpeed"]["value"]
                .as_u64()
                .unwrap();
            (camera, journal, base, last)
        };
        let (camera, journal, base, last) = run(true);
        // Three planes, each a base and a highlight group, then plane 1's
        // shorter group.
        assert_eq!(camera.captures, 7, "{:?}", camera.ops);
        assert_eq!(
            journal.matches("\"event\":\"highlight_reaction\"").count(),
            1
        );
        assert!(journal.contains("\"shorter\":65541"), "{journal}");
        // Taken between planes 1 and 2, as plane 1's (ordinal 0).
        let groups: Vec<&str> = journal
            .lines()
            .filter(|l| l.contains("\"capture_buffered\""))
            .collect();
        // (The demo camera's base shutter is 1/5 s too: a highlight group's.)
        let shorter =
            |l: &&&str| l.contains("\"shutter\":65541") && l.contains("\"tier\":\"highlight\"");
        let reaction = groups.iter().find(shorter).expect("a shorter group");
        assert!(reaction.contains("\"ordinal\":0"), "{reaction}");
        assert_eq!(groups.iter().filter(shorter).count(), 1, "once a plane");
        assert!(shorter(&&groups[2]), "between planes 1 and 2");
        assert_eq!(last, base, "the camera ends at the base shutter");
        // The approach before the shorter group, as a retake.
        assert!(
            camera.focuses.contains(&(60000 - 128)),
            "{:?}",
            camera.focuses
        );
        let (camera, journal, _, _) = run(false);
        assert_eq!(camera.captures, 6);
        assert!(!journal.contains("highlight_reaction"));
    }

    #[test]
    fn error_correction_retakes_a_failed_plane_later_through_the_approach() {
        let mut camera = Checked::new(vec!["ptp-test-2"], true);
        let (s, journal) = checked_run(&mut camera, true);
        // Plane 2's first group failed. Its check came back while the lens was
        // on the way to plane 3; plane 2 was visited again from below (the
        // approach of 128), retaken, and the run went on to plane 3.
        assert_eq!(camera.captures, 4);
        assert_eq!(camera.repeats, 1);
        assert_eq!(
            &camera.focuses[1..],
            [60000, 60001, 60001 - 128, 60001, 60002],
            "the retake approaches its plane from the capture side"
        );
        // Planes reached straight after an approach move settle longer.
        assert_eq!(&camera.settles[1..], [2000, 500, 500, 2000, 500]);
        assert_eq!(
            camera.asked,
            ["ptp-test-1", "ptp-test-2", "ptp-test-3", "ptp-test-4"]
        );
        assert_eq!(s.completed, 3, "a retake is not a new plane");
        assert_eq!(s.phase, Phase::Complete);
        assert_eq!(journal.matches("\"event\":\"retake_intent\"").count(), 1);
        assert_eq!(journal.matches("\"event\":\"retake_focus\"").count(), 1);
        assert!(journal.contains("\"group\":\"ptp-test-2\""));
        assert_eq!(journal.matches("\"event\":\"capture_buffered\"").count(), 4);
    }
    /// A test shot (H2) is never held for a check: the PC does not follow
    /// it, so asking would only wait out error correction's 15 s. The same
    /// position as a burst is asked, so the switch is what spares it.
    #[test]
    fn a_test_shot_is_not_held_for_a_check() {
        let mut camera = Checked::new(vec![], true);
        let (s, journal) = checked_positions(&mut camera, true, Some(vec![60001]), true);
        assert_eq!((camera.captures, s.completed), (1, 1));
        assert!(camera.asked.is_empty(), "{:?}", camera.asked);
        assert!(!journal.contains("error_correction_off"));
        let mut camera = Checked::new(vec![], true);
        let (_, _) = checked_positions(&mut camera, true, Some(vec![60001]), false);
        assert_eq!(camera.asked, ["ptp-test-1"], "a burst is checked");
        // A test shot is one position, refused before any focus move.
        let mut camera = Checked::new(vec![], true);
        let shared = Arc::new(Mutex::new(Snapshot::default()));
        let temp = tempfile::tempdir().unwrap();
        let error = capture(
            &mut camera,
            &shared,
            &AtomicU8::new(RUN),
            Plan {
                start: 60000,
                end: 60002,
                ..Plan::default()
            },
            temp.path().into(),
            Some(Explicit {
                positions: vec![60000, 60001],
                kind: PositionsKind::Test,
                shutters: None,
            }),
            None,
        )
        .unwrap_err();
        assert!(error.to_string().contains("one focus position"));
        assert!(camera.focuses.is_empty());
        // W8b: a survey is many positions, journalled as a survey and, like a
        // test shot, never held for a check nor open to retakes.
        let mut camera = Checked::new(vec![], true);
        let shared = Arc::new(Mutex::new(Snapshot {
            error_correction: true,
            ..Snapshot::default()
        }));
        let survey_dir = tempfile::tempdir().unwrap();
        capture(
            &mut camera,
            &shared,
            &AtomicU8::new(RUN),
            Plan {
                start: 60000,
                end: 60002,
                ..Plan::default()
            },
            survey_dir.path().into(),
            Some(Explicit {
                positions: vec![60000, 60001, 60002],
                kind: PositionsKind::Survey,
                shutters: None,
            }),
            None,
        )
        .unwrap();
        assert!(camera.asked.is_empty(), "{:?}", camera.asked);
        assert_eq!(camera.captures, 3);
        assert!(!shared.lock().unwrap().retakes_accepted);
        let run = std::fs::read_dir(survey_dir.path())
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path();
        let manifest: Value =
            serde_json::from_slice(&std::fs::read(run.join("manifest.json")).unwrap()).unwrap();
        assert_eq!(manifest["capture_kind"], "survey");
        assert_eq!(std::fs::read_dir(temp.path()).unwrap().count(), 0);
    }
    /// H1: the state's problem is the check's own message, rule by rule.
    #[test]
    fn exposure_problem_names_the_first_rule_the_check_enforces() {
        let mut demo = Demo::default();
        let status = demo.status().unwrap();
        assert_eq!(exposure_problem(&status), None);
        assert_eq!(exposure_mode(&status), Some("M"));
        for (key, value, mode) in [
            ("ExposureProgramMode", 2, Some("P")),
            ("IsoSensitivity", 0x00ff_ffff, Some("M")),
            ("ShutterSpeed", 0, Some("M")),
        ] {
            let mut bad = status.clone();
            bad["properties"][key]["value"] = json!(value);
            let problem = exposure_problem(&bad).unwrap();
            assert_eq!(
                validate_exposure(&bad).unwrap_err().to_string(),
                problem,
                "{key}"
            );
            assert_eq!(exposure_mode(&bad), mode);
        }
        assert_eq!(exposure_mode(&Value::Null), None);
    }
    #[test]
    fn error_correction_never_holds_the_next_plane_for_a_check() {
        // Every check answers only on its third ask: the planes are taken
        // while their predecessors are still being checked.
        let mut camera = Checked::new(vec![], true);
        camera.late = 2;
        let (s, _) = checked_run(&mut camera, true);
        let at = |op: &str| camera.ops.iter().position(|o| o == op).unwrap();
        assert!(at("capture ptp-test-2") < at("verdict ptp-test-1"));
        assert!(at("capture ptp-test-3") < at("verdict ptp-test-2"));
        assert_eq!((camera.captures, s.completed), (3, 3));
        // The run ends only once every check has come back.
        assert!(at("verdict ptp-test-3") > at("capture ptp-test-3"));
        assert_eq!(s.phase, Phase::Complete);
    }
    #[test]
    fn error_correction_gives_up_on_a_plane_and_on_a_silent_pc() {
        // Plane 1 fails three times: two retakes, then it keeps what it has
        // and the stack goes on.
        let mut camera = Checked::new(vec!["ptp-test-1", "ptp-test-2", "ptp-test-4"], true);
        let (s, journal) = checked_run(&mut camera, true);
        assert_eq!(camera.captures, 3 + 2);
        assert_eq!(journal.matches("\"event\":\"retake_intent\"").count(), 2);
        assert_eq!(journal.matches("\"event\":\"retake_exhausted\"").count(), 1);
        assert_eq!(s.completed, 3);
        // A receiver that cannot answer: asked once, then the run carries on.
        let mut camera = Checked::new(vec![], false);
        let (s, journal) = checked_run(&mut camera, true);
        assert_eq!(
            (camera.captures, camera.asked.len(), s.completed),
            (3, 1, 3)
        );
        assert_eq!(
            journal
                .matches("\"event\":\"error_correction_off\"")
                .count(),
            1
        );
        // Off: never asked.
        let mut camera = Checked::new(vec!["ptp-test-1"], true);
        let (s, _) = checked_run(&mut camera, false);
        assert_eq!(
            (camera.captures, camera.asked.len(), s.completed),
            (3, 0, 3)
        );
    }
    #[test]
    fn whole_stack_admission_refuses_before_focus_shutter_or_journal() {
        struct FullDisk(Demo);
        impl Camera for FullDisk {
            fn identity(&self) -> Value {
                self.0.identity()
            }
            fn status(&mut self) -> Result<Value> {
                let mut s = self.0.status()?;
                s["capture_destination"] = json!("host-pc");
                s["raw_max_bytes"] = json!(crate::ptp::MEMBER_LIMIT);
                Ok(s)
            }
            fn configure(&mut self) -> Result<()> {
                Ok(())
            }
            fn prepare_stack(&mut self, frames: usize, raw: u64) -> Result<()> {
                crate::capacity::check(Some(1024), frames, raw).map(|_| ())
            }
            fn focus(&mut self, _: u16, _: u32) -> Result<Value> {
                panic!("Must not move focus on a full PC disk")
            }
            fn capture(&mut self, _: u32) -> Result<Value> {
                panic!("Must not release shutter on a full PC disk")
            }
            fn preview(&mut self) -> Result<Preview> {
                self.0.preview()
            }
            fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
                Ok(())
            }
            fn disconnect(&mut self) -> Result<Value> {
                self.0.disconnect()
            }
        }
        let temp = tempfile::tempdir().unwrap();
        let shared = Arc::new(Mutex::new(Snapshot::default()));
        let mut camera = FullDisk(Demo {
            shots: 4,
            ..Demo::default()
        });
        let plan = Plan {
            start: 60000,
            end: 60899,
            ..Plan::default()
        };
        let error = capture(
            &mut camera,
            &shared,
            &AtomicU8::new(RUN),
            plan,
            temp.path().into(),
            None,
            None,
        )
        .unwrap_err();
        assert!(error.to_string().contains("Shorten the stack"));
        assert_eq!(std::fs::read_dir(temp.path()).unwrap().count(), 0);
        assert!(!shared.lock().unwrap().exposure_uncertain);
    }
    #[test]
    fn exposure_and_explicit_position_burst_capture() {
        let temp = tempfile::tempdir().unwrap();
        let w = Worker::new(PathBuf::new(), true);
        w.send(0, Action::Connect).unwrap();
        let s = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        w.send(
            s.revision,
            Action::Exposure {
                iso: 800,
                shutter: 65546,
            },
        )
        .unwrap();
        let s = until(&w, |s| !s.command_pending);
        assert_eq!(property(&s.status, "IsoSensitivity"), Some(800));
        assert_eq!(property(&s.status, "ShutterSpeed"), Some(65546));
        let plan = Plan {
            start: 60600,
            end: 60620,
            ..Plan::default()
        };
        assert!(validate_positions(&plan, &[60610, 60600]).is_err());
        assert!(validate_positions(&plan, &[]).is_err());
        validate_positions(&plan, &[60600, 60600, 60605]).unwrap();
        w.send(
            s.revision,
            Action::Capture {
                plan,
                root: temp.path().into(),
                positions: Some(vec![60605; 3]),
                keep_power_on: false,
                kind: PositionsKind::Positions,
                shutters: None,
            },
        )
        .unwrap();
        let done = until(&w, |s| s.phase == Phase::Complete && !s.command_pending);
        assert_eq!(done.completed, 3);
        let journal = done.journal.unwrap();
        let manifest: Value =
            serde_json::from_slice(&std::fs::read(journal.join("manifest.json")).unwrap()).unwrap();
        assert_eq!(manifest["focus_positions"], json!([60605, 60605, 60605]));
        assert_eq!(manifest["capture_kind"], "positions");
        let events = std::fs::read_to_string(journal.join("events.jsonl")).unwrap();
        assert!(events.contains(r#""target":60477"#), "approach from below");
    }
    #[test]
    fn capture_receipt_and_exposure_fail_closed() {
        let mut demo = Demo {
            delay_ms: 0,
            ..Demo::default()
        };
        let good = demo.capture(120).unwrap();
        validate_capture(&good).unwrap();
        for (key, value) in [
            ("captured_events", json!(2)),
            ("destination", json!("host")),
            ("card_state", json!("writing")),
            ("bracket_idle", json!(false)),
            ("files", json!(["downloaded.arw"])),
        ] {
            let mut bad = good.clone();
            bad[key] = value;
            assert!(validate_capture(&bad).is_err(), "{key}");
        }
        let status = demo.status().unwrap();
        validate_exposure(&status).unwrap();
        for (key, value) in [
            ("ExposureProgramMode", 2),
            ("IsoSensitivity", 0x00ff_ffff),
            ("ShutterSpeed", 0),
        ] {
            let mut bad = status.clone();
            bad["properties"][key]["value"] = json!(value);
            assert!(validate_exposure(&bad).is_err(), "{key}");
        }
    }
    fn until(w: &Worker, predicate: impl Fn(&Snapshot) -> bool) -> Snapshot {
        let end = Instant::now() + Duration::from_secs(8);
        loop {
            let s = w.snapshot();
            if predicate(&s) {
                return s;
            }
            assert!(Instant::now() < end, "Timeout: {:?} {}", s.phase, s.message);
            thread::sleep(Duration::from_millis(5));
        }
    }
    struct DelayedRelease {
        demo: Demo,
        refuse_release: bool,
        missing_focus: bool,
    }
    impl Camera for DelayedRelease {
        fn identity(&self) -> Value {
            self.demo.identity()
        }
        fn status(&mut self) -> Result<Value> {
            let mut value = self.demo.status()?;
            if self.missing_focus {
                value["properties"]["FocusPositionCurrentValue"]["value"] = Value::Null;
            }
            Ok(value)
        }
        fn configure(&mut self) -> Result<()> {
            self.demo.configure()
        }
        fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
            self.demo.focus(target, settle_ms)
        }
        fn capture(&mut self, timeout_s: u32) -> Result<Value> {
            self.demo.capture(timeout_s)
        }
        fn preview(&mut self) -> Result<Preview> {
            self.demo.preview()
        }
        fn magnify(&mut self, ratio: u32, x: u16, y: u16) -> Result<()> {
            self.demo.magnify(ratio, x, y)
        }
        fn disconnect(&mut self) -> Result<Value> {
            if self.refuse_release {
                self.refuse_release = false;
                bail!("fixture: connection is still releasing");
            }
            self.demo.disconnect()
        }
    }
    #[test]
    fn failed_release_cannot_open_a_second_camera_and_missing_focus_is_not_reused() {
        let shared = Arc::new(Mutex::new(Snapshot {
            position: Some(12345),
            ..Snapshot::default()
        }));
        let mut missing = DelayedRelease {
            demo: Demo::default(),
            refuse_release: false,
            missing_focus: true,
        };
        assert!(refresh(&mut missing, &shared).is_err());
        assert!(shared.lock().unwrap().position.is_none());
        let calls = Arc::new(std::sync::atomic::AtomicUsize::new(0));
        let count = calls.clone();
        let worker = Worker::with_factory(Box::new(move || {
            let first = count.fetch_add(1, Ordering::SeqCst) == 0;
            Ok(Box::new(DelayedRelease {
                demo: Demo {
                    fail_focus_after: first.then_some(0),
                    ..Default::default()
                },
                refuse_release: first,
                missing_focus: false,
            }))
        }));
        worker.send(0, Action::Connect).unwrap();
        let ready = until(&worker, |s| s.phase == Phase::Ready && !s.command_pending);
        worker
            .send(
                ready.revision,
                Action::Move {
                    target: 60620,
                    settle_ms: 100,
                },
            )
            .unwrap();
        let fault = until(&worker, |s| s.phase == Phase::Fault && !s.command_pending);
        worker
            .send(
                fault.revision,
                Action::Recover {
                    acknowledge_uncertain: false,
                },
            )
            .unwrap();
        let refusal = until(&worker, |s| s.phase == Phase::Fault && !s.command_pending);
        assert!(refusal.failure.unwrap().contains("still releasing"));
        assert_eq!(calls.load(Ordering::SeqCst), 1);
        worker
            .send(
                refusal.revision,
                Action::Recover {
                    acknowledge_uncertain: false,
                },
            )
            .unwrap();
        until(&worker, |s| s.phase == Phase::Ready && !s.command_pending);
        assert_eq!(calls.load(Ordering::SeqCst), 2);
    }
    #[test]
    fn failed_initialization_and_recovery_retain_the_connection_until_released() {
        let calls = Arc::new(std::sync::atomic::AtomicUsize::new(0));
        let count = calls.clone();
        let worker = Worker::with_factory(Box::new(move || {
            let failed = count.fetch_add(1, Ordering::SeqCst) < 2;
            Ok(Box::new(DelayedRelease {
                demo: Demo::default(),
                refuse_release: failed,
                missing_focus: failed,
            }))
        }));
        worker.send(0, Action::Connect).unwrap();
        for expected_openings in 1..=2 {
            let fault = until(&worker, |s| s.phase == Phase::Fault && !s.command_pending);
            assert!(fault.failure.unwrap().contains("focus information"));
            assert!(fault.connected && fault.position.is_none());
            assert_eq!(calls.load(Ordering::SeqCst), expected_openings);
            worker
                .send(
                    fault.revision,
                    Action::Recover {
                        acknowledge_uncertain: false,
                    },
                )
                .unwrap();
            let releasing = until(&worker, |s| s.phase == Phase::Fault && !s.command_pending);
            assert!(releasing.failure.unwrap().contains("still releasing"));
            assert_eq!(calls.load(Ordering::SeqCst), expected_openings);
            worker
                .send(
                    releasing.revision,
                    Action::Recover {
                        acknowledge_uncertain: false,
                    },
                )
                .unwrap();
        }
        let ready = until(&worker, |s| s.phase == Phase::Ready && !s.command_pending);
        assert!(ready.failure.is_none());
        assert_eq!(calls.load(Ordering::SeqCst), 3);
    }
    /// H22b hardening: a state change between the HTTP thread's `send` and
    /// the worker taking the command (simulated here) moves the shared
    /// revision on; the command must still be carried out. Against the old
    /// check this test fails with "That command used an older state".
    #[test]
    fn a_frame_between_send_and_the_worker_does_not_drop_the_command() {
        let (tx, rx) = mpsc::sync_channel(4);
        let s: Shared = Arc::new(Mutex::new(Snapshot::default()));
        let control = Arc::new(AtomicU8::new(RUN));
        let w = Worker {
            tx,
            state: Arc::clone(&s),
            control: Arc::clone(&control),
            join: None,
            power: None,
        };
        w.send(
            0,
            Action::ErrorCorrection {
                enabled: true,
                max_retakes: 1,
            },
        )
        .unwrap();
        // Any update() from another thread in between.
        update(&s, |v| v.preview_generation += 1);
        update(&s, |v| v.preview_generation += 1);
        let factory: Factory = Box::new(|| anyhow::bail!("no camera in this test"));
        let worker = {
            let s = Arc::clone(&s);
            thread::spawn(move || run(factory, rx, s, control, None))
        };
        let deadline = Instant::now() + Duration::from_secs(5);
        while s.lock().unwrap().command_pending {
            assert!(Instant::now() < deadline, "the command never finished");
            thread::sleep(Duration::from_millis(10));
        }
        let v = s.lock().unwrap().clone();
        assert!(v.error_correction, "carried out: {}", v.message);
        assert_eq!(v.max_retakes, 1);
        assert_eq!(v.pending_revision, None);
        drop(w);
        worker.join().unwrap();
    }
    /// H10: a connect puts the lens back where it was kept (through a move
    /// from below), says so, and a manual move keeps the new position; a lens
    /// already there is left alone.
    #[test]
    fn a_connect_returns_the_lens_to_where_it_was() {
        let temp = tempfile::tempdir().unwrap();
        let travel = temp.path().join("lens-travel.json");
        let kept = temp.path().join("lens-position.json");
        std::fs::write(&kept, r#"{"position":58000,"unix":1}"#).unwrap();
        let w = Worker::new(PathBuf::new(), true);
        w.keep_lens_travel(travel);
        w.send(0, Action::Connect).unwrap();
        let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        // The simulator wakes at 60,627.
        assert_eq!(ready.position, Some(58000), "{}", ready.message);
        assert_eq!(ready.lens_restored, Some((60627, 58000)));
        assert!(
            ready.message.contains("lens returned to 58000"),
            "{}",
            ready.message
        );
        w.send(
            ready.revision,
            Action::Move {
                target: 58500,
                settle_ms: 100,
            },
        )
        .unwrap();
        let moved = until(&w, |s| s.position == Some(58500) && !s.command_pending);
        let file: Value = serde_json::from_slice(&std::fs::read(&kept).unwrap()).unwrap();
        assert_eq!(file["position"], 58500);
        w.send(moved.revision, Action::Disconnect).unwrap();
        let off = until(&w, |s| s.phase == Phase::Disconnected && !s.command_pending);
        // Woken again at the simulator's own position: returned to 58,500.
        w.send(off.revision, Action::Connect).unwrap();
        let again = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        assert_eq!(again.position, Some(58500));
        w.send(again.revision, Action::Disconnect).unwrap();
        let off = until(&w, |s| s.phase == Phase::Disconnected && !s.command_pending);
        // Kept within the tolerance of where the simulator wakes.
        std::fs::write(&kept, r#"{"position":60630,"unix":1}"#).unwrap();
        w.send(off.revision, Action::Connect).unwrap();
        let near = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        assert_eq!(near.lens_restored, None, "within the tolerance");
        assert_eq!(near.position, Some(60627));
    }
    /// H29: the kept travel ends and lens position belong to a lens. Files
    /// from before are taken as the connected lens's; another lens's are not
    /// used, and the connect says so.
    #[test]
    fn the_lens_stores_are_the_connected_lens_or_not_used() {
        let temp = tempfile::tempdir().unwrap();
        let travel = temp.path().join("lens-travel.json");
        let kept = temp.path().join("lens-position.json");
        let lens = "Simulated macro lens";
        // Written by an earlier build: no lens.
        std::fs::write(&travel, r#"{"near":1509,"far":63487}"#).unwrap();
        std::fs::write(&kept, r#"{"position":58000,"unix":1}"#).unwrap();
        let w = Worker::new(PathBuf::new(), true);
        w.keep_lens_travel(travel.clone());
        w.send(0, Action::Connect).unwrap();
        let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        assert_eq!(ready.travel_lens.as_deref(), Some(lens));
        assert_eq!(ready.lens_travel.far, Some(63487), "adopted, not dropped");
        assert_eq!(ready.position, Some(58000), "{}", ready.message);
        let file: Value = serde_json::from_slice(&std::fs::read(&travel).unwrap()).unwrap();
        assert_eq!(file["lens"], lens);
        assert_eq!(file["far"], 63487);
        assert_eq!(
            LensTravel::load(&travel).far,
            Some(63487),
            "still reads as before"
        );
        w.send(ready.revision, Action::Disconnect).unwrap();
        until(&w, |s| s.phase == Phase::Disconnected && !s.command_pending);
        let file: Value = serde_json::from_slice(&std::fs::read(&kept).unwrap()).unwrap();
        assert_eq!(file["lens"], lens);
        drop(w);
        // Another lens's ends and position.
        std::fs::write(
            &travel,
            r#"{"near":2000,"far":60000,"lens":"FE 90mm F2.8 Macro G OSS"}"#,
        )
        .unwrap();
        std::fs::write(
            &kept,
            r#"{"position":58000,"unix":1,"lens":"FE 90mm F2.8 Macro G OSS"}"#,
        )
        .unwrap();
        let w = Worker::new(PathBuf::new(), true);
        w.keep_lens_travel(travel.clone());
        w.send(0, Action::Connect).unwrap();
        let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        assert_eq!(ready.lens_travel, LensTravel::default());
        assert_eq!(ready.position, Some(60627), "not returned for another lens");
        assert_eq!(ready.lens_restored, None);
        assert!(
            ready.message.contains("a different lens") && ready.message.contains("FE 90mm"),
            "{}",
            ready.message
        );
        let file: Value = serde_json::from_slice(&std::fs::read(&travel).unwrap()).unwrap();
        assert_eq!(file["lens"], lens);
        assert_eq!(file["far"], Value::Null);
    }
    #[test]
    fn state_machine_pause_resume_stop_and_stale_command() {
        let temp = tempfile::tempdir().unwrap();
        let w = Worker::new(PathBuf::new(), true);
        w.send(0, Action::Connect).unwrap();
        let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        w.send(
            0,
            Action::Move {
                target: 100,
                settle_ms: 500,
            },
        )
        .unwrap_err();
        assert_eq!(ready.position, Some(60627));
        w.send(
            ready.revision,
            Action::Capture {
                plan: Plan {
                    start: 60600,
                    end: 60620,
                    ..Plan::default()
                },
                root: temp.path().to_owned(),
                positions: None,
                keep_power_on: false,
                kind: PositionsKind::Positions,
                shutters: None,
            },
        )
        .unwrap();
        until(&w, |s| s.completed >= 1);
        w.request_pause();
        let paused = until(&w, |s| s.phase == Phase::Paused);
        thread::sleep(Duration::from_millis(250));
        assert_eq!(w.snapshot().completed, paused.completed);
        w.request_resume();
        until(&w, |s| s.completed > paused.completed);
        w.request_stop();
        let stopped = until(&w, |s| s.phase == Phase::Stopped && !s.command_pending);
        assert!(stopped.completed < stopped.total);
        let journal =
            std::fs::read_to_string(stopped.journal.unwrap().join("events.jsonl")).unwrap();
        assert_eq!(
            journal.matches("\"event\":\"capture_complete\"").count(),
            stopped.completed
        );
        w.send(stopped.revision, Action::Disconnect).unwrap();
        until(&w, |s| s.phase == Phase::Disconnected);
    }
    #[test]
    fn uncertain_shutter_never_retries_or_advances() {
        let temp = tempfile::tempdir().unwrap();
        let w = Worker::with_factory(Box::new(|| {
            Ok(Box::new(Demo {
                fail_capture: true,
                delay_ms: 0,
                ..Demo::default()
            }))
        }));
        w.send(0, Action::Connect).unwrap();
        let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
        w.send(
            ready.revision,
            Action::Capture {
                plan: Plan {
                    start: 60600,
                    end: 60602,
                    ..Plan::default()
                },
                root: temp.path().to_owned(),
                positions: None,
                keep_power_on: false,
                kind: PositionsKind::Positions,
                shutters: None,
            },
        )
        .unwrap();
        let fault = until(&w, |s| s.phase == Phase::Fault && !s.command_pending);
        assert_eq!(fault.completed, 0);
        let journal = std::fs::read_to_string(fault.journal.unwrap().join("events.jsonl")).unwrap();
        assert_eq!(journal.matches("\"event\":\"capture_intent\"").count(), 1);
        assert!(!journal.contains("capture_complete"));
        w.send(
            fault.revision,
            Action::Move {
                target: 61000,
                settle_ms: 500,
            },
        )
        .unwrap();
        let rejected = until(&w, |s| s.revision > fault.revision && !s.command_pending);
        assert_eq!(rejected.phase, Phase::Fault);
        assert_eq!(rejected.position, Some(60600));
        assert!(rejected.exposure_uncertain);
        assert!(
            w.send(
                rejected.revision,
                Action::Recover {
                    acknowledge_uncertain: false
                }
            )
            .is_err()
        );
    }
    #[test]
    fn recovery_keeps_partial_journal_and_starts_only_on_explicit_new_capture() {
        for uncertain in [false, true] {
            let temp = tempfile::tempdir().unwrap();
            let openings = Arc::new(std::sync::atomic::AtomicUsize::new(0));
            let count = openings.clone();
            let w = Worker::with_factory(Box::new(move || {
                let first = count.fetch_add(1, Ordering::SeqCst) == 0;
                Ok(Box::new(Demo {
                    delay_ms: 0,
                    fail_capture: first && uncertain,
                    fail_focus_after: (first && !uncertain).then_some(3),
                    ..Default::default()
                }))
            }));
            assert!(
                w.send(
                    0,
                    Action::Recover {
                        acknowledge_uncertain: true
                    }
                )
                .is_err()
            );
            w.send(0, Action::Connect).unwrap();
            let ready = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
            let plan = Plan {
                start: 60600,
                end: 60603,
                ..Plan::default()
            };
            w.send(
                ready.revision,
                Action::Capture {
                    plan: plan.clone(),
                    root: temp.path().into(),
                    positions: None,
                    keep_power_on: false,
                    kind: PositionsKind::Positions,
                    shutters: None,
                },
            )
            .unwrap();
            let fault = until(&w, |s| s.phase == Phase::Fault && !s.command_pending);
            assert_eq!(fault.exposure_uncertain, uncertain);
            assert_eq!(fault.completed, if uncertain { 0 } else { 2 });
            let old_journal = fault.journal.clone().unwrap();
            let old_bytes = std::fs::read(old_journal.join("events.jsonl")).unwrap();
            assert!(
                w.send(
                    fault.revision,
                    Action::Capture {
                        plan: plan.clone(),
                        root: temp.path().into(),
                        positions: None,
                        keep_power_on: false,
                        kind: PositionsKind::Positions,
                        shutters: None,
                    }
                )
                .is_err()
            );
            if uncertain {
                assert!(
                    w.send(
                        fault.revision,
                        Action::Recover {
                            acknowledge_uncertain: false
                        }
                    )
                    .is_err()
                );
            }
            w.send(
                fault.revision,
                Action::Recover {
                    acknowledge_uncertain: uncertain,
                },
            )
            .unwrap();
            let recovered = until(&w, |s| s.phase == Phase::Ready && !s.command_pending);
            assert_eq!(openings.load(Ordering::SeqCst), 2);
            assert_eq!(recovered.completed, fault.completed);
            assert_eq!(recovered.sequence_id, fault.sequence_id);
            assert_eq!(recovered.journal.as_ref(), Some(&old_journal));
            assert_eq!(recovered.connection_generation, fault.connection_generation);
            assert!(recovered.failure.is_none() && !recovered.exposure_uncertain);
            assert_eq!(
                std::fs::read(old_journal.join("events.jsonl")).unwrap(),
                old_bytes
            );
            w.send(
                recovered.revision,
                Action::Capture {
                    plan,
                    root: temp.path().into(),
                    positions: None,
                    keep_power_on: false,
                    kind: PositionsKind::Positions,
                    shutters: None,
                },
            )
            .unwrap();
            let complete = until(&w, |s| s.phase == Phase::Complete && !s.command_pending);
            assert_eq!(complete.completed, 4);
            assert!(complete.sequence_id > fault.sequence_id);
            assert_ne!(complete.journal, fault.journal);
            assert_eq!(
                std::fs::read(old_journal.join("events.jsonl")).unwrap(),
                old_bytes
            );
        }
    }

    /// The link warning: USB 2.0 and slower warn, USB 3 and faster do not.
    #[test]
    fn a_camera_link_below_usb3_is_reported() {
        for slow in [12, 480] {
            let warning = super::usb_link_warning(slow).expect("a slow link warns");
            assert!(warning.contains(&format!("USB {slow} Mbit/s")), "{warning}");
            assert!(!warning.contains("  "), "{warning}");
        }
        for fast in [5000, 10000, 20000] {
            assert_eq!(super::usb_link_warning(fast), None);
        }
    }

    /// H30: what the bridge set at connect is said; nothing set, nothing said.
    #[test]
    fn the_connect_message_names_the_settings_the_bridge_set() {
        let identity = json!({"connect_settings":[
            {"code":"0x5013","name":"DriveMode","from":229380,"to":1},
            {"code":"0xd253","name":"FileType","from":3,"to":1}]});
        assert_eq!(
            super::connect_settings_note(&identity).unwrap(),
            "set on the camera: DriveMode 229380 to 1, FileType 3 to 1 (put back at disconnect)"
        );
        assert_eq!(
            super::connect_settings_note(&json!({"connect_settings":[]})),
            None
        );
        assert_eq!(
            super::connect_settings_note(&json!({"backend":"simulator"})),
            None
        );
        assert_eq!(super::f_label(560), "f/5.6");
        assert_eq!(super::f_label(1100), "f/11");
        assert_eq!(super::f_label(4500), "f/45");
        assert_eq!(super::f_label(630), "f/6.3");
    }

    /// H24 and H31 through the worker: the aperture is set and read back
    /// into the status, a value the camera does not offer is refused, and
    /// the property list is read while the camera is ready.
    #[test]
    fn aperture_and_the_property_list_go_through_the_worker() {
        let worker = Worker::new(PathBuf::new(), true);
        assert!(worker.camera_properties().is_err(), "not connected");
        let ready = |w: &Worker| {
            let end = Instant::now() + Duration::from_secs(10);
            loop {
                let v = w.snapshot();
                if !v.command_pending && v.phase == Phase::Ready {
                    return v;
                }
                assert!(Instant::now() < end, "{}", v.message);
                thread::sleep(Duration::from_millis(5));
            }
        };
        worker
            .send(worker.snapshot().revision, Action::Connect)
            .unwrap();
        ready(&worker);
        worker
            .send(
                worker.snapshot().revision,
                Action::Aperture { f_number: 1100 },
            )
            .unwrap();
        let v = ready(&worker);
        assert_eq!(property(&v.status, "FNumber"), Some(1100));
        assert_eq!(v.message, "Aperture f/11");
        let list = worker.camera_properties().unwrap();
        assert!(
            list["properties"]
                .as_array()
                .unwrap()
                .iter()
                .any(|p| p["name"] == "FNumber" && p["value"] == 1100),
            "{list}"
        );
        assert!(!worker.snapshot().command_pending);
        // A value the camera does not offer is refused and the camera stays ready.
        worker
            .send(
                worker.snapshot().revision,
                Action::Aperture { f_number: 1200 },
            )
            .unwrap();
        let v = ready(&worker);
        assert_eq!(property(&v.status, "FNumber"), Some(1100));
        assert!(
            v.message.contains("Unsupported simulated aperture"),
            "{}",
            v.message
        );
    }

    /// H24: settable between captures, the aperture is still a run
    /// invariant: changed after the first group, no second shutter is sent.
    #[test]
    fn an_aperture_change_mid_run_stops_before_the_next_shutter() {
        struct Drift(Checked);
        impl Camera for Drift {
            fn identity(&self) -> Value {
                self.0.identity()
            }
            fn status(&mut self) -> Result<Value> {
                self.0.status()
            }
            fn configure(&mut self) -> Result<()> {
                Ok(())
            }
            fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
                self.0.focus(target, settle_ms)
            }
            fn capture(&mut self, timeout_s: u32) -> Result<Value> {
                let reply = self.0.capture(timeout_s);
                self.0.demo.f_number = 800;
                reply
            }
            fn preview(&mut self) -> Result<Preview> {
                self.0.preview()
            }
            fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
                Ok(())
            }
            fn disconnect(&mut self) -> Result<Value> {
                self.0.disconnect()
            }
            fn verdict(&mut self, group: &str) -> Result<Option<Value>> {
                self.0.verdict(group)
            }
        }
        let mut camera = Drift(Checked::new(vec![], true));
        let temp = tempfile::tempdir().unwrap();
        let shared = Arc::new(Mutex::new(Snapshot::default()));
        let plan = Plan {
            start: 60000,
            end: 60002,
            step: 1,
            ..Plan::default()
        };
        let result = capture(
            &mut camera,
            &shared,
            &AtomicU8::new(RUN),
            plan,
            temp.path().into(),
            None,
            None,
        );
        let said = match result {
            Err(e) => format!("{e:#}"),
            Ok(_) => shared.lock().unwrap().message.clone(),
        };
        assert!(said.contains("FNumber changed during the run"), "{said}");
        assert_eq!(camera.0.captures, 1);
    }
}

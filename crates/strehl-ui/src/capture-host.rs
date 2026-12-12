//! The camera host's state, typed (Studio 2, section 7.4).
//!
//! The desktop used to read every field of `/api/state` as an untyped
//! `serde_json::Value` (`s.state["editable"]`), so a misspelt key read as
//! `null` and quietly disabled or enabled a control. [`HostState`] names
//! every field the desktop reads, and is parsed once per poll on the client
//! thread. The raw value is kept beside it for pass-through and for the
//! agent snapshot, whose keys do not change.
//!
//! Parsing is strict for the fields that decide what may be sent to the
//! camera (revisions, phase, the editable and busy flags, the marks, the
//! plan, counts, the failure, the exposure values and the capability flags):
//! a host that sends one of them in a form this desktop cannot read gives a
//! [`HostState::default`] (disconnected, nothing editable) and an error the
//! screen shows, rather than a guess. Fields that only inform a display
//! (outlets, storage, schedule, survey samples, option lists) are read
//! leniently: a value of an unexpected shape reads as absent.
//!
//! Every field is `#[serde(default)]`: an older host that lacks a field
//! (`capabilities`, `error_correction`, `exposure.mode`) reads as "not
//! supported", never as an error.
use serde::{Deserialize, Deserializer, de::DeserializeOwned};
use serde_json::Value;
use strehl_capture::model::{Plan, Roi};

/// The host's phase (`strehl_capture::model::Phase`), with an `Unknown`
/// for any phase a newer host adds.
#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(crate) enum HostPhase {
    #[default]
    Disconnected,
    Connecting,
    Ready,
    Moving,
    Scanning,
    Capturing,
    Paused,
    Complete,
    Stopped,
    Fault,
    Recovering,
    Disconnecting,
    #[serde(other)]
    Unknown,
}

impl HostPhase {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Disconnected => "disconnected",
            Self::Connecting => "connecting",
            Self::Ready => "ready",
            Self::Moving => "moving",
            Self::Scanning => "scanning",
            Self::Capturing => "capturing",
            Self::Paused => "paused",
            Self::Complete => "complete",
            Self::Stopped => "stopped",
            Self::Fault => "fault",
            Self::Recovering => "recovering",
            Self::Disconnecting => "disconnecting",
            Self::Unknown => "unknown",
        }
    }
    /// A sequence is running: a capture (also paused) or a bounds survey.
    pub fn active(self) -> bool {
        matches!(self, Self::Capturing | Self::Paused | Self::Scanning)
    }
    /// A capture is running or paused.
    pub fn capturing(self) -> bool {
        matches!(self, Self::Capturing | Self::Paused)
    }
}

/// A studio outlet's last reading (`power.light`, `power.camera`).
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Outlet {
    pub on: Option<bool>,
    pub watts: Option<f64>,
    pub error: Option<String>,
    /// The camera's plug: seconds since the host first read it on (survey
    /// 2026-12-05 B1), and whether that is known or a lower bound from the
    /// host's own start.
    pub on_for_s: Option<u64>,
    pub on_for_known: Option<bool>,
}

/// Minutes after the camera is powered by which the picture has settled.
/// DERIVED from the survey of 2026-12-05 (section 3.1): two warm-ups of
/// this rig's camera fitted an exponential walk of about 7 px with a time
/// constant of about 6 minutes, so about 1 px a minute at switch-on and
/// under 0.1 px a minute from 15 minutes.
pub(crate) const CAMERA_WARM_MINUTES: u64 = 15;

/// The camera's power age in words ("on 4 min", "on at least 2 h 5 min")
/// and whether it is past [`CAMERA_WARM_MINUTES`]; `None` when the host
/// does not know it (no plugs, or the camera is off).
pub(crate) fn camera_age(camera: &Outlet) -> Option<(String, bool)> {
    let seconds = camera.on_for_s.filter(|_| camera.on == Some(true))?;
    let minutes = seconds / 60;
    let age = if minutes < 60 {
        format!("{minutes} min")
    } else {
        format!("{} h {} min", minutes / 60, minutes % 60)
    };
    let bound = if camera.on_for_known == Some(true) {
        ""
    } else {
        "at least "
    };
    Some((format!("on {bound}{age}"), minutes >= CAMERA_WARM_MINUTES))
}

/// The predicted walk under which the camera reads as warm when no warm-up
/// rule is on (the rule's own default, survey 2 section 15.2).
pub(crate) const WARM_DRIFT_PX_MIN: f64 = strehl_capture::program::DEFAULT_MAX_RATE_PX_MIN;

/// The camera's warmth from the host's law (C1) in words, and whether it is
/// warm: the rule met when the host's warm-up rule is on, else a predicted
/// walk under [`WARM_DRIFT_PX_MIN`]. `None` when the host does not know how
/// long the camera has been on.
pub(crate) fn warmth_words(
    w: &CameraWarmth,
    settings: Option<&strehl_capture::program::ProgramSettings>,
) -> Option<(String, bool)> {
    let rule_on = settings.is_some_and(|s| s.warm_up.on());
    let law = settings.map(|s| s.warm_up.law.clone()).unwrap_or_default();
    let age = w.age_s?;
    let rate = w.rate_px_min?;
    let minutes = (age / 60.0).floor() as u64;
    let age_words = if minutes < 60 {
        format!("{minutes} min")
    } else {
        format!("{} h {} min", minutes / 60, minutes % 60)
    };
    let bound = if w.known { "" } else { "at least " };
    let since = match w.source.as_deref() {
        Some("connected") => " (counted from the connect)",
        _ => "",
    };
    let wait = w.wait_s.unwrap_or(0.0);
    let offer = warm_up_offer(w, settings);
    let warm = if rule_on {
        wait <= 0.0 && offer.is_none()
    } else {
        rate < WARM_DRIFT_PX_MIN
    };
    let most = if offer.is_some() { " at most" } else { "" };
    let mut line =
        format!("Camera on {bound}{age_words}{since}: predicted drift {rate:.2} px/min{most}");
    if offer == Some(false) {
        line += &format!(
            "; a lower bound, so a stack starts without the warm-up (click to wait about {}, as if just switched on)",
            minutes_words(w.offered_wait_s.unwrap_or(0.0))
        );
    } else if rule_on && wait > 0.0 {
        line += &format!(
            "; a stack waits about {} more before its first plane{}",
            minutes_words(wait),
            if offer == Some(true) {
                ", as asked (click to start without it)"
            } else {
                ""
            }
        );
    } else if !warm {
        line += &format!(
            "; under {WARM_DRIFT_PX_MIN} px/min after about {} on",
            minutes_words(law.age_for_rate(WARM_DRIFT_PX_MIN).as_secs_f64())
        );
    }
    Some((line, warm))
}

/// Review 2026-12-07 section 5: whether the host offers the warm-up rather
/// than imposing it (the camera's time on is a lower bound and the rule
/// would still wait): `Some(false)` offered, `Some(true)` asked for (the
/// owner's "Wait", which can be withdrawn), `None` nothing to offer (the
/// rule off or met, an exact age, or an older host that sends no offer).
pub(crate) fn warm_up_offer(
    w: &CameraWarmth,
    settings: Option<&strehl_capture::program::ProgramSettings>,
) -> Option<bool> {
    let offered = w.offered_wait_s?;
    (settings.is_some_and(|s| s.warm_up.on()) && !w.known && offered > 0.0)
        .then_some(w.wait_requested)
}

/// Seconds as "4 min" (at least 1) or "1 h 5 min".
pub(crate) fn minutes_words(seconds: f64) -> String {
    let minutes = (seconds / 60.0).ceil().max(1.0) as u64;
    if minutes < 60 {
        format!("{minutes} min")
    } else {
        format!("{} h {} min", minutes / 60, minutes % 60)
    }
}

/// `power`: present only when the Pi has studio outlets configured.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Power {
    #[serde(deserialize_with = "lenient")]
    pub light: Outlet,
    #[serde(deserialize_with = "lenient")]
    pub camera: Outlet,
    pub warmup_seconds: Option<u64>,
    pub available: bool,
    pub can_start_camera: bool,
    pub can_stop_camera: bool,
    pub can_manage: bool,
    /// "Manage power" for stacks: warm the light first, switch both off after.
    pub manage_stack: bool,
    pub error: Option<String>,
}

/// `timer`, while a sequence has timing.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Timer {
    pub label: Option<String>,
    pub elapsed: Option<f64>,
    pub remaining: Option<f64>,
    pub finished: bool,
    pub paused: bool,
}

/// `failure`: what needs recovery.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Failure {
    pub message: Option<String>,
    pub exposure_uncertain: bool,
    pub can_reconnect: bool,
}

/// `preview`: the live view's state on the host.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct PreviewState {
    pub available: bool,
    pub fresh: bool,
    pub generation: Option<u64>,
    pub age_seconds: Option<f64>,
    pub error: Option<String>,
    pub width: Option<u32>,
    pub height: Option<u32>,
}

/// `storage.receipt`: the last RAW the PC acknowledged.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Receipt {
    pub path: Option<String>,
    pub bytes: Option<f64>,
    pub storage_bytes: Option<f64>,
    #[serde(rename = "wire_MB_per_second")]
    pub wire_mb_per_second: Option<f64>,
}

/// `storage`: the transfer report (`mode` "host-pc" or "camera-sd").
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Storage {
    pub mode: Option<String>,
    pub state: Option<String>,
    pub message: Option<String>,
    pub free_bytes: Option<u64>,
    pub pipelined: Option<bool>,
    pub captured_frames: Option<u64>,
    pub saved_frames: Option<u64>,
    /// RAWs on the host not yet acknowledged by the PC.
    pub pending_frames: Option<u64>,
    #[serde(deserialize_with = "lenient")]
    pub receipt: Option<Receipt>,
}

/// One position of the bounds survey: 24 tile scores (6 x 4) of the live
/// JPEG. A focusing aid, not a RAW measurement.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct SurveySample {
    pub position: u16,
    pub scores: Vec<Option<f32>>,
}

/// The survey's suggested bounds.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Suggestion {
    pub start: u16,
    pub end: u16,
    pub supported_tiles: usize,
    pub clipped: bool,
    pub explanation: Option<String>,
}

/// `exposure`: present while the camera reports ISO.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Exposure {
    pub iso: Option<u64>,
    /// Sony's code: `numerator << 16 | denominator`
    /// (`strehl_capture::timing::shutter_seconds`).
    pub shutter: Option<u64>,
    pub f_number: Option<u64>,
    /// H24: the apertures the host can set; empty from older hosts.
    #[serde(default, deserialize_with = "lenient")]
    pub f_number_options: Vec<u64>,
    #[serde(deserialize_with = "lenient")]
    pub iso_options: Vec<u64>,
    #[serde(deserialize_with = "lenient")]
    pub shutter_options: Vec<u64>,
    pub writable: bool,
    /// H1: `M`, `P`, `A`, `S` or `other`; absent from older hosts.
    pub mode: Option<String>,
    /// H1: why these settings cannot start a stack (M mode, fixed ISO, a
    /// timed shutter); absent when they can, and from older hosts.
    pub problem: Option<String>,
}

/// `schedule.job`.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct ScheduleJob {
    pub id: Option<String>,
    pub start_at: Option<i64>,
    pub stage: Option<String>,
    pub message: Option<String>,
}

/// `schedule`: present when the Pi supports scheduled stacks.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Schedule {
    #[serde(deserialize_with = "lenient")]
    pub job: Option<ScheduleJob>,
    pub error: Option<String>,
}

/// `starting`: what a capture does before its first exposure (the light's
/// warm-up, the approach move). Absent from older hosts and once begun.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Starting {
    /// `"camera"`, `"light"` or `"approach"`.
    pub stage: Option<String>,
    pub elapsed: Option<f64>,
    /// How long the stage takes, when known (the camera's: the wait left).
    pub seconds: Option<f64>,
    /// The camera's warm-up (C1): what it waits for and how warm it is.
    #[serde(deserialize_with = "lenient")]
    pub camera: Option<CameraWarmth>,
}

/// `camera_warmth` (survey 2 V2, C1): the camera's time on and the walk the
/// host's warm-up law predicts now; also `starting.camera` while a capture
/// waits for it, with `target` in words.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct CameraWarmth {
    pub age_s: Option<f64>,
    /// The age is exact, else a lower bound.
    pub known: bool,
    /// `"plug"` or `"connected"`.
    pub source: Option<String>,
    pub rate_px_min: Option<f64>,
    /// The warm-up rule's wait from now, seconds: what a stack started now
    /// waits.
    pub wait_s: Option<f64>,
    /// The wait the rule would ask were the age exact: offered, not imposed,
    /// while the age is a lower bound (review 2026-12-07 section 5). Absent
    /// from older hosts, which impose `wait_s` whatever `known` says.
    pub offered_wait_s: Option<f64>,
    /// The owner asked the next stack to wait out the offered warm-up.
    pub wait_requested: bool,
    /// While starting: what the rule waits for ("drift under 0.2 px/min").
    pub target: Option<String>,
}

/// `program` (C1): the host's warm-up and sentinel settings and what they
/// add to the planned stack. Absent from older hosts.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct ProgramState {
    #[serde(deserialize_with = "lenient")]
    pub settings: Option<strehl_capture::program::ProgramSettings>,
    pub sentinel_groups: Option<u64>,
    pub sentinel_seconds: Option<f64>,
    pub warm_up_wait_s: Option<f64>,
}

/// `capabilities`: what the host accepts beyond the original protocol.
/// Absent (older hosts) means none.
#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(default)]
pub(crate) struct Capabilities {
    /// `capture_positions` with `kind: "test"` (H2).
    pub test_shot: bool,
    /// `exposure.mode` and `exposure.problem` (H1).
    pub exposure_check: bool,
    /// `error_correction` takes `max_retakes`; `retakes.max` (h-retake).
    pub max_retakes: bool,
    /// `queue_retakes`; `retakes.queued` and `retakes.followup` (h-retake).
    pub queue_retakes: bool,
    /// `new_plan`: clear the marks, the subject box and the survey.
    pub new_plan: bool,
    /// `subject`: an outline kept in the plan and manifest (plan S1).
    pub subject: bool,
    /// `highlight`, `shutters` per position and `queue_pass` (plan X3).
    pub exposure_tiers: bool,
    /// `lens_travel`; a move past an end stops there (2026-11-24).
    pub lens_travel: bool,
    /// `capture_positions` with `kind: "survey"` (W8b).
    pub survey_kind: bool,
    /// The lens goes back where it was at connect; `lens_restored` (H10).
    pub lens_restore: bool,
    /// `aperture` and `exposure.f_number_options` (H24).
    pub aperture: bool,
    /// `pixel_shift` takes 16 where offered; a capture at 16 is refused (H25).
    pub sixteen_shot: bool,
    /// `start` with `keep_power_on` (guide frames after the stack).
    pub start_keep_power: bool,
    /// `highlight.shorter` and `highlight.shortest`: an exposure ladder of
    /// highlight groups in one visit (survey N13).
    pub highlight_ladder: bool,
    /// `program` and `camera_warmth` in the state (C1).
    pub program: bool,
    /// `camera_warm_up` and `skip_warm_up` (C1, survey V2).
    pub camera_warm_up: bool,
    /// `sentinels` (C1, survey V3).
    pub sentinels: bool,
    /// `warm_up_wait`, and `camera_warmth.offered_wait_s`: a lower-bound age
    /// offers the warm-up rather than imposing it (review 2026-12-07).
    pub warm_up_wait: bool,
    /// `capture_requests`: the run each capture request started (lane g1).
    pub run_request: bool,
}

/// `capture_requests` (lane g1): a capture a client asked for, by its
/// request's `id`, and the run it started or why it started none.
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(default)]
pub(crate) struct CaptureRequest {
    pub id: String,
    pub sequence_id: Option<u64>,
    /// The run's folder name.
    pub run: Option<String>,
    pub error: Option<String>,
    /// The phase it ended in (`complete`, `stopped`, `fault`, ...).
    pub ended: Option<String>,
}

/// `lens_restored` (H10): where the lens woke and where the host put it at
/// the last connect.
#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(default)]
pub(crate) struct LensRestored {
    pub from: u16,
    pub to: u16,
}

/// `lens_travel`: the ends the lens stopped at when sent past them; `None`
/// where an end has not been met (the camera's property admits 0-65535
/// whatever the lens).
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(default)]
pub(crate) struct LensTravel {
    pub near: Option<u16>,
    pub far: Option<u16>,
    /// H29: the lens they were found with, as the camera names it.
    pub lens: Option<String>,
}

impl LensTravel {
    /// The focus range a move can reach: the known ends, else the
    /// property's whole range.
    pub fn range(&self) -> (u16, u16) {
        (self.near.unwrap_or(0), self.far.unwrap_or(u16::MAX))
    }
}

/// `retakes` (h-retake): the setting and the manual retakes in hand.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Retakes {
    /// Error correction's retakes of one plane.
    pub max: Option<u64>,
    /// The most it may be set to.
    pub limit: Option<u64>,
    /// The current (or last) capture takes manual retakes.
    pub accepted: bool,
    /// Planes asked for during the capture and not yet taken.
    #[serde(deserialize_with = "lenient")]
    pub queued: Vec<u64>,
    /// The current (or last) capture's run folder name.
    pub run: Option<String>,
    /// Retakes after the capture, while they run.
    #[serde(deserialize_with = "lenient")]
    pub followup: Option<Followup>,
    /// Lane capture-fixes: error correction went off during the current (or
    /// last) capture; absent from older hosts.
    #[serde(deserialize_with = "lenient")]
    pub off: Option<CorrectionOff>,
}

/// `retakes.off` (lane capture-fixes): the plane (from 1) whose check error
/// correction gave up on, and why.
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Eq)]
#[serde(default)]
pub(crate) struct CorrectionOff {
    pub plane: u64,
    pub reason: String,
}

/// `retakes.followup`.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct Followup {
    pub planes: Vec<u64>,
    pub taken: u64,
    pub skipped: u64,
}

/// Every field of `/api/state` the desktop reads.
#[derive(Clone, Debug, Default, Deserialize, PartialEq)]
#[serde(default)]
pub(crate) struct HostState {
    pub camera_revision: Option<u64>,
    pub plan_revision: Option<u64>,
    pub sequence_id: Option<u64>,
    pub phase: HostPhase,
    pub connected: bool,
    /// A camera command is in flight on the host.
    pub busy: bool,
    pub editable: bool,
    pub message: Option<String>,
    /// The host runs its simulator.
    pub demo: bool,
    #[serde(deserialize_with = "lenient")]
    pub power: Option<Power>,
    pub position: Option<u16>,
    pub plan: Option<Plan>,
    pub start_set: bool,
    pub end_set: bool,
    pub roi: Option<Roi>,
    /// Planes of the marked plan.
    pub planned: Option<u64>,
    pub plan_error: Option<String>,
    pub initial_seconds: Option<f64>,
    /// Planes done in the current sequence.
    pub completed: u64,
    pub saved: Option<u64>,
    pub total: u64,
    pub timer: Option<Timer>,
    /// 0 none, 1 pause pending, 2 stop pending.
    pub pending_control: u8,
    #[serde(deserialize_with = "lenient")]
    pub storage: Storage,
    pub storage_required_bytes: Option<u64>,
    pub storage_error: Option<String>,
    /// C6: what one RAW of the plan is counted at on the PC disk, and from
    /// what (`iso_history`, `any_iso`, `limit`). Absent from older hosts.
    pub storage_frame_bytes: Option<u64>,
    pub storage_frame_basis: Option<String>,
    pub raw_max_bytes: Option<u64>,
    pub shots_per_plane: Option<u64>,
    #[serde(deserialize_with = "lenient")]
    pub pixel_shift_options: Vec<u64>,
    pub camera_model: Option<String>,
    pub failure: Option<Failure>,
    pub battery: Option<u64>,
    pub card_remaining: Option<u64>,
    pub preview: PreviewState,
    #[serde(deserialize_with = "lenient")]
    pub magnifier_ratios: Vec<u32>,
    pub magnifier_current: Option<u64>,
    #[serde(deserialize_with = "lenient")]
    pub suggestion: Option<Suggestion>,
    #[serde(deserialize_with = "lenient")]
    pub samples: Vec<SurveySample>,
    pub exposure: Option<Exposure>,
    pub usb_speed_mbps: Option<u64>,
    #[serde(deserialize_with = "lenient")]
    pub schedule: Option<Schedule>,
    /// `None` from a host without error correction.
    pub error_correction: Option<bool>,
    pub capabilities: Capabilities,
    #[serde(deserialize_with = "lenient")]
    pub starting: Option<Starting>,
    /// Absent from an older host (h-retake).
    #[serde(deserialize_with = "lenient")]
    pub retakes: Option<Retakes>,
    /// The lens's ends as found; absent from an older host.
    #[serde(deserialize_with = "lenient")]
    pub lens_travel: LensTravel,
    /// H10: the lens put back at the last connect; absent from older hosts.
    #[serde(deserialize_with = "lenient")]
    pub lens_restored: Option<LensRestored>,
    /// C1: the warm-up and sentinel settings; absent from older hosts.
    #[serde(deserialize_with = "lenient")]
    pub program: Option<ProgramState>,
    /// The camera's warmth by the host's law; `None` while nothing says it
    /// is on, and from older hosts.
    #[serde(deserialize_with = "lenient")]
    pub camera_warmth: Option<CameraWarmth>,
    /// Lane g1: the last capture requests and their runs; empty from older
    /// hosts.
    #[serde(deserialize_with = "lenient")]
    pub capture_requests: Vec<CaptureRequest>,
}

/// The top-level keys [`HostState`] reads. A test holds this against the
/// host's own state, so a field the host adds or renames is noticed.
#[cfg(test)]
pub(crate) const KNOWN_KEYS: &[&str] = &[
    "camera_revision",
    "plan_revision",
    "sequence_id",
    "phase",
    "connected",
    "busy",
    "editable",
    "message",
    "demo",
    "power",
    "position",
    "plan",
    "start_set",
    "end_set",
    "roi",
    "planned",
    "plan_error",
    "initial_seconds",
    "completed",
    "saved",
    "total",
    "timer",
    "pending_control",
    "storage",
    "storage_required_bytes",
    "storage_error",
    "storage_frame_bytes",
    "storage_frame_basis",
    "raw_max_bytes",
    "shots_per_plane",
    "pixel_shift_options",
    "camera_model",
    "failure",
    "battery",
    "card_remaining",
    "preview",
    "magnifier_ratios",
    "magnifier_current",
    "suggestion",
    "samples",
    "exposure",
    "usb_speed_mbps",
    "schedule",
    "error_correction",
    "capabilities",
    "retakes",
    "starting",
    "lens_travel",
    "lens_restored",
    "program",
    "camera_warmth",
    "capture_requests",
];

impl HostState {
    /// Parses a state reply; `Err` names the field this desktop cannot read.
    pub fn parse(state: &Value) -> Result<Self, String> {
        if state.is_null() {
            return Ok(Self::default());
        }
        Self::deserialize(state).map_err(|e| format!("{e}"))
    }
    /// RAWs a plane: 1, or 4 with pixel shift.
    pub fn shots(&self) -> u64 {
        self.shots_per_plane.unwrap_or(1)
    }
    pub fn bounds_set(&self) -> bool {
        self.start_set && self.end_set
    }
    /// The marked start and end as the host holds them.
    pub fn plan_bounds(&self) -> (u16, u16) {
        self.plan.as_ref().map_or((0, 0), |p| (p.start, p.end))
    }
    pub fn offers_four_shot(&self) -> bool {
        self.pixel_shift_options.contains(&4)
    }
    pub fn schedule_stage(&self) -> Option<&str> {
        self.schedule.as_ref()?.job.as_ref()?.stage.as_deref()
    }
    /// Error correction's retakes of a plane for this host's runs: its
    /// setting, or the fixed two of a host without one (h-retake).
    pub fn max_retakes(&self) -> u32 {
        self.retakes
            .as_ref()
            .and_then(|r| r.max)
            .filter(|_| self.capabilities.max_retakes)
            .map_or(strehl_capture::worker::MAX_RETAKES as u32, |m| m as u32)
    }
    /// The host takes manual retakes of the current (or last) capture.
    pub fn takes_manual_retakes(&self) -> bool {
        self.capabilities.queue_retakes && self.retakes.as_ref().is_some_and(|r| r.accepted)
    }
    /// Planes asked to be taken again and not taken yet: queued during the
    /// capture, or in the retakes after it.
    pub fn retakes_in_hand(&self) -> Vec<u64> {
        let Some(r) = &self.retakes else {
            return Vec::new();
        };
        let mut planes = r.queued.clone();
        if let Some(f) = &r.followup {
            let done = (f.taken + f.skipped) as usize;
            planes.extend(f.planes.iter().skip(done));
        }
        planes
    }
    /// Lane capture-fixes: error correction went off during the current (or
    /// last) capture.
    pub fn correction_off(&self) -> Option<&CorrectionOff> {
        self.retakes.as_ref()?.off.as_ref()
    }
    pub fn exposure_problem(&self) -> Option<&str> {
        self.exposure.as_ref()?.problem.as_deref()
    }
    /// The run folder of the last RAW the PC acknowledged, from its receipt
    /// path (without a `\\?\` prefix).
    pub fn last_receipt_run(&self) -> Option<std::path::PathBuf> {
        let path = self.storage.receipt.as_ref()?.path.as_deref()?;
        let parent = std::path::Path::new(path).parent()?;
        Some(std::path::PathBuf::from(
            parent.to_string_lossy().trim_start_matches(r"\\?\"),
        ))
    }
}

/// A field that only informs a display: a value of another shape reads as
/// absent instead of failing the whole state.
fn lenient<'de, D, T>(deserializer: D) -> Result<T, D::Error>
where
    D: Deserializer<'de>,
    T: DeserializeOwned + Default,
{
    let value = Value::deserialize(deserializer)?;
    Ok(serde_json::from_value(value).unwrap_or_default())
}

#[cfg(test)]
#[path = "capture-host-tests.rs"]
mod tests;

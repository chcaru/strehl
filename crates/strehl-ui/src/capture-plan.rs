//! The Capture plan inspector (Studio 2, 7.4; mockup `capture-plan.html`):
//! the subject and stack name, then four numbered steps, each with a ready
//! mark (Rig, Exposure, Depth, While it runs and after), and a footer with
//! the finishing time, the disk line, Start stack and Schedule.
//!
//! The view takes everything as [`PlanInputs`] and returns [`PlanIntent`]s;
//! it sends nothing itself. The numbers it shows come from the host's own
//! rules: planes from `Plan::positions()`, minutes from
//! `timing::initial_plane` and `initial_setup`, the worst case from
//! `capacity::required`, the expected size from `StoredRaws::expected`.
use std::time::SystemTime;

use eframe::egui::{self, Align2, Rect, Response, Sense, Stroke, Ui};
use serde_json::Value;

use super::guide::{self, DetailKept, GuideTab, Tone};
use super::preflight::{Blocker, Check, Fix};
use super::rig_settings::{self, RigEditor, RigValues};
use super::style::{self, ButtonKind, CapturePalette, Mark};
use super::subject::{self, SubjectChoice};
use crate::capture_client::Snapshot;
use crate::capture_workspace::test_shot::RawLevels;
use crate::workspace_history::NodeId;

/// Steps offered in the table besides the plan's and the calibrated one.
pub(crate) const CANDIDATE_STEPS: [u16; 4] = [5, 7, 10, 16];
/// Overlap below which fine detail measurably drops between planes: the
/// measured knee at about width / 5 (`guide::KNEE`; the step-curve runs of
/// 2026-11-20, which refined `strehl focus-step`'s EDGE of width / 3.6).
/// Rows below it are marked.
pub(crate) const DETAIL_LIMIT: f64 = guide::KNEE;
/// Settle times offered, in milliseconds.
pub(crate) const SETTLE_CHOICES: [u32; 6] = [250, 500, 1000, 1500, 2000, 3000];

/// The step calibration as the plan shows it.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct CalibrationView {
    /// `Calibration::stage()`.
    pub stage: &'static str,
    pub gives_up_in: Option<std::time::Duration>,
    /// The `strehl focus-step` result once done (`width`, `suggested_step`,
    /// `summary`), or `{"error": ...}` when it failed.
    pub result: Value,
    pub finished: Option<SystemTime>,
}

/// The calibration pass as the column shows it (spec 6.4).
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct PassView {
    /// `measure::Pass::stage_name`.
    pub stage: &'static str,
    /// The running stage in words; the failure's reason once failed.
    pub doing: String,
    /// Stages passed of the five (sweep, light, test, survey, return), for
    /// the progress line.
    pub passed: usize,
    pub finished: Option<SystemTime>,
    /// The readout: what, the value, where it came from.
    pub rows: Vec<[String; 3]>,
    /// The camera can run it (it takes a shutter per position).
    pub available: bool,
    /// The proof planes' line (spec 5.8), and whether one is being taken.
    pub proof: Option<String>,
    pub proving: bool,
    /// The values the calibration gives, and which the owner holds (rule 2).
    pub values: super::measure::Calibrated,
    pub held: super::measure::Held,
    /// Why the calibration's facts no longer hold, if they do not (spec 5.5).
    pub stale: Option<String>,
    /// A stopped pass can run its remaining stages.
    pub resumable: bool,
    /// The subject's last calibration, for the idle state.
    pub last: Option<String>,
    /// C1, behind `plan.exposure`: the exposure rule's choice or why none
    /// (absent with the switch off).
    pub exposure_rule: Option<Result<super::exposure_rule::Choice, String>>,
    /// C1 rework 5, behind `plan.exposure`: what the rule adds to a
    /// calibration, said before it starts.
    pub calibration_cost: Option<String>,
    /// The stillness probe while it runs (C1 second rework, point 6): what
    /// it is doing, beside its Cancel.
    pub probe_line: Option<String>,
    /// Lane step-offer: the option, and the measured step's line.
    pub step_offer: super::step_offer::Shown,
    /// Lane closeup-cal: the lens ends the pass's kept range reached
    /// (`Facts::lens_cut`).
    pub lens_cut: (Option<super::sweep::LensEnd>, Option<super::sweep::LensEnd>),
    /// Lane qf-survey: the survey's size and time at the plan's range, said
    /// beside Calibrate before a pass ([`super::measure::survey_price`]).
    pub survey_price: Option<String>,
}

/// The test shot as the plan shows it.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct TestShotView {
    pub stage: &'static str,
    pub levels: Option<RawLevels>,
    /// The ISO and shutter codes it was taken at (the guidance scales its
    /// levels to other settings).
    pub exposure: Option<(u64, u64)>,
    /// The aperture it was taken at and the aperture set now (FNumber
    /// values): its levels are read at the one set now.
    pub apertures: Option<(u64, u64)>,
    pub taken: Option<SystemTime>,
    pub error: Option<String>,
}

/// The switches of step 4.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct Switches {
    pub check: bool,
    /// Error correction; `None` from a host without it.
    pub retake: Option<bool>,
    pub stack_when_done: bool,
    /// "Manage power"; `None` without studio outlets.
    pub power_down: Option<bool>,
    /// Guide frames before and after the stack (N3/N4); `None` from a host
    /// that cannot set the aperture or take a survey run.
    pub guide_frames: Option<bool>,
}

/// Everything the inspector shows.
pub(crate) struct PlanInputs<'a> {
    pub s: &'a Snapshot,
    pub blockers: &'a [Blocker],
    /// The plan's step and settle as edited (the draft).
    pub step: u16,
    pub settle_ms: u32,
    pub calibration: CalibrationView,
    /// The calibration pass (spec 4).
    pub pass: PassView,
    pub test_shot: TestShotView,
    /// Plan Q7: the stillness check's stage and line.
    pub stillness: (&'static str, Option<String>),
    /// Fix round 2026-12-09: "Body first" is on, and the stillness check's
    /// longest still exposure (`None` before the check; `Some(None)` when
    /// even its shortest span blurred).
    pub body_first: (bool, Option<Option<f64>>),
    /// N1: whether a proof picture is being taken, and its line.
    pub proof_picture: (bool, Option<String>),
    /// Guide frames (N3/N4): their line while taken and after.
    pub guide_frames: Option<String>,
    /// Plan S4: the focus range the subject is sharp over (Auto's), offered
    /// as the bounds.
    pub subject_depth: Option<(u16, u16)>,
    pub switches: Switches,
    /// The desktop can run the engine (calibration needs it).
    pub engine: bool,
    /// The catalog's subjects, offered for the subject field.
    pub subjects: &'a [SubjectChoice],
    /// Where a new subject is made ("Bugs").
    pub subject_home: &'a str,
    /// V5: positions follow the aperture, and the setting's line; `None`
    /// hides the setting.
    pub focus_offsets: Option<(bool, String)>,
    /// Frontier C5: the lamp's check, history and settings.
    pub lamp: super::lamp::LampView,
    /// C8, lane c8b: "Measure this hold" and whether it can start.
    pub holds: super::holds::Local,
}

/// What the user asked of the plan.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum PlanIntent {
    SetSubject(String),
    SetStackName(String),
    OpenRig,
    Connect,
    Exposure {
        iso: u64,
        shutter: u64,
    },
    /// The owner's aperture (V1), the camera's FNumber value: set with the
    /// shutters moved to keep the exposure (`capture-aperture.rs`).
    SetAperture(u64),
    TestShot,
    StopTestShot,
    /// N1: one stopped-down frame to see the whole subject before Start.
    ProofPicture,
    MarkStart,
    MarkEnd,
    /// The calibration pass (spec 4).
    Calibrate,
    /// C1, second rework: the stillness probe at the busiest position, when
    /// nothing measured holds for this lens, aperture and focus.
    MeasureStillness,
    /// Cancel the running stillness probe, or the lamp check (point 6).
    CancelStillnessProbe,
    CancelLampCheck,
    StopCalibration,
    /// Take this many proof planes (spec 5.8).
    Prove(usize),
    /// Run a stopped pass's remaining stages.
    ResumeCalibration,
    /// Take the calibration's value for one held field ("bounds", "step",
    /// "exposure"): it is no longer held.
    TakeCalibrated(&'static str),
    /// The review card's Accept all (U11): each value the card names as
    /// differing from the calibration's ([`differing`]); marks that already
    /// fit the in-focus range stay.
    TakeAllCalibrated,
    /// A calibration whose sweep is centred here: past the end the subject
    /// still reached.
    SearchFurther(u16),
    /// A calibration that first searches the lens's whole travel (W13).
    SearchWholeTravel,
    SetStep(u16),
    SetSettle(u32),
    /// The plan's approach, in focus units.
    SetApproach(u16),
    /// The plan's exposure timeout, in seconds.
    SetCaptureTimeout(u32),
    /// The light warm-up before a managed stack, in seconds.
    SetWarmup(u32),
    /// Start and End from the bounds survey.
    UseSurveyBounds,
    /// The comparison panel ("What changes") at a section.
    OpenGuide(GuideTab),
    /// Clear the stages for a new capture.
    NewCapture,
    /// Plan X2: one of the calibration's three exposures: its base shutter
    /// and, for the highlight pass, its short groups' shutter.
    UseAdvice {
        shutter: u64,
        highlight: Option<u64>,
        /// Survey N13: the ladder's shorter highlight groups' shutters, each
        /// shorter than the one before (empty: one highlight shutter).
        ladder: Vec<u64>,
        /// Highlight groups on every `every`-th plane (2 as before; 1 for
        /// "Body first", whose groups carry the body's clipped sites at
        /// their own focus).
        every: u16,
    },
    /// C1: the exposure rule's choice, [`PlanIntent::UseAdvice`] at an ISO
    /// of its own (the camera's ISO code).
    UseExposure {
        iso: u64,
        shutter: u64,
        highlight: Option<u64>,
        ladder: Vec<u64>,
        every: u16,
    },
    /// Plan S4: mark Start and End at the subject's sharp range.
    UseSubjectBounds(u16, u16),
    /// Highlight groups (plan X3): none, or every `every` planes at `shutter`.
    SetHighlight(Option<(u16, u64)>),
    /// Survey N13: the highlight groups' ladder below the first: none, or
    /// one or two shorter shutters.
    SetLadder(Vec<u64>),
    /// Survey N16: a shorter group where the shortest still pins.
    SetReact(bool),
    /// Plan Q7: watch the magnified picture for sway, or stop watching.
    CheckStillness,
    StopStillness,
    SetFourShot(bool),
    SetCheck(bool),
    SetRetake(bool),
    /// Error correction's retakes of one plane (h-retake).
    SetMaxRetakes(u8),
    SetStackWhenDone(bool),
    SetPowerDown(bool),
    /// Guide frames before and after the stack (N3/N4).
    SetGuideFrames(bool),
    /// Fix round 2026-12-09: the calibration fills the exposure body first.
    SetBodyFirst(bool),
    /// Lane step-offer: the option "Offer the measured step after a
    /// calibration" (saved in `capture-step-offer.json`).
    SetStepOffer(bool),
    /// The measured step's line: "Use step N" (its Start, End, step and
    /// groups' spacing, the step then held) or "Keep mine".
    UseStepOffer,
    KeepStepOffer,
    /// The host's highlight groups every `n` planes, the rest as they are
    /// (sent from the fill queue after Use's step).
    SetHighlightEvery(u16),
    /// C1: the camera's warm-up rule before every stack's first plane.
    SetCameraWarmUp(strehl_capture::program::WarmUpRule),
    /// C1, V3: sentinel planes in every stack.
    SetSentinels(bool),
    /// V5: positions follow the aperture by the focus offsets, or not.
    SetFocusOffsets(bool),
    /// Frontier C5: twenty identical frames for the lamp's steadiness.
    CheckLamp,
    /// Frontier C5: the lamp check in each calibration, the rung rule and
    /// the lamp's ripple frequency (this desktop's settings).
    SetLampSetting(super::lamp::LampSetting),
    Start,
    Schedule,
    /// The connection, storage and past captures window.
    OpenSettings,
    Fix(Fix),
    /// X57, "Shoot again with these settings": an earlier stack's plan,
    /// one value at a time once the camera is ready (`capture-reuse.rs`).
    /// Its Start and End, each moved to and marked.
    UseBounds {
        start: u16,
        end: u16,
    },
    /// Its step, settle, approach and exposure timeout, in one command.
    UsePlanSettings {
        step: u16,
        settle_ms: u32,
        approach: u16,
        capture_timeout_s: u32,
    },
    /// Its highlight groups exactly (none clears them); a host without
    /// highlight groups or a ladder is told what it cannot take.
    UseHighlight(Option<strehl_capture::model::Highlight>),
    /// Its aperture, the camera's FNumber value, where the host can set it.
    UseAperture(u64),
    /// C8: a hold's tick, order, test or release (`capture-holds.rs`).
    Hold(super::holds::HoldIntent),
}

/// One row of the step table.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct StepRow {
    pub step: u16,
    /// Sharp width / step, when the width is measured.
    pub overlap: Option<f64>,
    pub planes: usize,
    pub seconds: Option<f64>,
    /// Expected bytes on disk (the last capture's size per RAW), or the
    /// worst case when there is no earlier capture.
    pub bytes: Option<u64>,
    /// The plan's current step.
    pub current: bool,
    /// Beyond the measured detail limit (overlap below [`DETAIL_LIMIT`]).
    pub risk: bool,
    /// Fine detail kept, read between the two measured stacks.
    pub detail: Option<DetailKept>,
}

/// The inspector's own state: the names being typed and open pickers.
#[derive(Default)]
pub(crate) struct PlanView {
    pub subject: String,
    /// The existing subject chosen on purpose (from the field's list or the
    /// Library); None makes a new subject of `subject`.
    pub chosen: Option<NodeId>,
    /// Put the cursor in the subject field (the pre-flight fix).
    pub focus_subject: bool,
    pub stack_name: String,
    /// The Rig step's settings are open.
    pub rig_open: bool,
    rig: RigEditor,
    /// The comparison panel, when open, at its section.
    pub guide: Option<GuideTab>,
    /// A step typed into the table's last row.
    pub custom_step: String,
    /// The calibration's readout rows are open under its review card.
    pub calibration_details: bool,
    /// Offscreen fixtures (`plan+picker-iso|shutter|aperture`): the
    /// exposure picker whose list is opened once, to draw it.
    pub fixture_picker: Option<&'static str>,
}

/// How many planes `Plan::positions()` gives for these bounds and step,
/// without listing them (the table is drawn every frame): the offsets
/// below the distance, then the end.
pub(crate) fn plane_count(start: u16, end: u16, step: u16) -> usize {
    let distance = usize::from(start.abs_diff(end));
    distance.div_ceil(usize::from(step.max(1))) + 1
}

/// Seconds a stack of `planes` takes by the host's own formula (initial
/// plane x planes + setup + warmup), when the shutter is known.
pub(crate) fn stack_seconds(s: &Snapshot, planes: usize, settle_ms: u32) -> Option<f64> {
    let shutter = s.host.exposure.as_ref()?.shutter?;
    stack_seconds_at(s, planes, settle_ms, shutter)
}

/// The light warm-up a stack waits through: the host's, when it manages
/// power.
pub(crate) fn managed_warmup(s: &Snapshot) -> u64 {
    s.host
        .power
        .as_ref()
        .filter(|p| p.manage_stack)
        .and_then(|p| p.warmup_seconds)
        .unwrap_or(0)
}

/// [`stack_seconds`] at another shutter code.
pub(crate) fn stack_seconds_at(
    s: &Snapshot,
    planes: usize,
    settle_ms: u32,
    shutter: u64,
) -> Option<f64> {
    let plane = strehl_capture::timing::initial_plane(shutter, settle_ms, s.host.shots())?;
    // Highlight groups (plan X3): their own time at the planes that take one,
    // every group of a ladder at its own shutter (bug fix, lane step-thin:
    // only the first was counted, as the highlight row already counts all).
    let highlight = s
        .host
        .plan
        .as_ref()
        .and_then(|p| p.highlight)
        .and_then(|h| {
            let group: Option<std::time::Duration> = h
                .shutters()
                .map(|t| strehl_capture::timing::highlight_group(t, u64::from(h.shots)))
                .sum();
            Some(group?.mul_f64(highlight_planes(planes, &h) as f64))
        })
        .unwrap_or_default();
    Some(
        (plane.mul_f64(planes as f64)
            + highlight
            + strehl_capture::timing::initial_setup(settle_ms)
            + std::time::Duration::from_secs(managed_warmup(s)))
        .as_secs_f64(),
    )
}

/// How many of `planes` planes take a highlight group.
pub(crate) fn highlight_planes(planes: usize, h: &strehl_capture::model::Highlight) -> usize {
    (1..=planes as u64).filter(|p| h.applies(*p)).count()
}

/// Expected bytes per RAW of a new capture with this camera, as the
/// receiver now stores them, from the newest earlier capture.
pub(crate) fn expected_per_raw(s: &Snapshot) -> Option<u64> {
    let model = s.host.camera_model.as_deref()?;
    let past = s.stored.iter().find(|p| p.model == model)?;
    if s.receiver["ok"] != true {
        return None;
    }
    let compress = s.receiver["compress_raw"].as_bool().unwrap_or(true);
    let format = s.receiver["archive_format"].as_u64().unwrap_or(1) as u8;
    Some(past.expected(compress, format).0)
}

/// Lane closeup-cal: the RAWs a stack of `planes` planes takes, as the host
/// counts them (`capacity::plan_frames` and the program's sentinel groups):
/// the base groups' RAWs, and each highlight rung's shutter and RAWs.
pub(crate) fn stack_raws(s: &Snapshot, planes: usize) -> (usize, Vec<(u64, usize)>) {
    let shots = s.host.shots() as usize;
    let sentinels = s
        .host
        .program
        .as_ref()
        .and_then(|p| p.sentinel_groups)
        .unwrap_or(0) as usize;
    let rungs = s
        .host
        .plan
        .as_ref()
        .and_then(|p| p.highlight)
        .map(|h| {
            let taking = highlight_planes(planes, &h);
            h.shutters()
                .map(|t| (t, taking * usize::from(h.shots)))
                .collect()
        })
        .unwrap_or_default();
    ((planes + sentinels) * shots, rungs)
}

/// Lane closeup-cal: every RAW of [`stack_raws`].
pub(crate) fn stack_raw_count(s: &Snapshot, planes: usize) -> usize {
    let (base, rungs) = stack_raws(s, planes);
    base + rungs.iter().map(|r| r.1).sum::<usize>()
}

/// Lane closeup-cal: a past run's mean stored bytes per RAW `below` stops
/// under its longest shutter, linear in stops between the shutters it took
/// and held at the first and last beyond them (never extrapolated: a RAW
/// darker than any measured is counted at the darkest measured, which only
/// over-counts, as stored size falls with exposure). `None` without sizes.
pub(crate) fn stored_at_stops(
    by: &[crate::capture_client::ShutterStored],
    below: f64,
) -> Option<f64> {
    use strehl_capture::timing::shutter_seconds;
    let longest = by
        .iter()
        .filter_map(|x| shutter_seconds(x.shutter))
        .fold(None, |m: Option<f64>, t| Some(m.map_or(t, |m| m.max(t))))?;
    let mut points: Vec<(f64, f64)> = by
        .iter()
        .filter_map(|x| {
            Some((
                (longest / shutter_seconds(x.shutter)?).log2(),
                x.stored as f64,
            ))
        })
        .collect();
    points.sort_by(|a, b| a.0.total_cmp(&b.0));
    let (first, last) = (*points.first()?, *points.last()?);
    if below <= first.0 {
        return Some(first.1);
    }
    if below >= last.0 {
        return Some(last.1);
    }
    points.windows(2).find_map(|w| {
        let ((d0, v0), (d1, v1)) = (w[0], w[1]);
        (below >= d0 && below <= d1).then(|| {
            if d1 > d0 {
                v0 + (v1 - v0) * (below - d0) / (d1 - d0)
            } else {
                v0
            }
        })
    })
}

/// Lane closeup-cal: an exposure past a sample's darkest stored one by more
/// than this many stops is not one it stored.
pub(crate) const STOPS_NEAR: f64 = 0.5;

/// Lane closeup-cal (after rig day 10, R3): a RAW at an exposure the size
/// sample never stored is counted at the sample's nearest stored exposure,
/// its darkest (a darker RAW stores smaller, so this reads high), and this
/// much more again.
pub(crate) const UNSTORED_MARGIN: f64 = 1.05;

/// Lane closeup-cal: the sample's stored bytes per RAW `below` stops under
/// its base: [`stored_at_stops`] inside the stops it stored (within
/// [`STOPS_NEAR`] of its darkest), its darkest times [`UNSTORED_MARGIN`]
/// beyond.
pub(crate) fn sample_at_stops(
    by: &[crate::capture_client::ShutterStored],
    below: f64,
) -> Option<f64> {
    use strehl_capture::timing::shutter_seconds;
    let secs: Vec<f64> = by
        .iter()
        .filter_map(|x| shutter_seconds(x.shutter))
        .collect();
    let longest = secs.iter().copied().fold(f64::NAN, f64::max);
    let darkest = secs
        .iter()
        .map(|t| (longest / t).log2())
        .fold(f64::NEG_INFINITY, f64::max);
    let v = stored_at_stops(by, below)?;
    Some(if darkest.is_finite() && below > darkest + STOPS_NEAR {
        v * UNSTORED_MARGIN
    } else {
        v
    })
}

/// Lane closeup-cal (after rig day 10, R5): what the host's admission ("needs
/// up to") counts for `raws` RAWs of this camera: its first group at the
/// camera's limit and every other RAW at the bound it reports
/// (`storage_frame_bytes`), with its headroom (`capacity::required_in_flight`).
/// `None` from a host that reports no bound.
pub(crate) fn host_bound(s: &Snapshot, raws: usize) -> Option<u64> {
    let bound = s.host.storage_frame_bytes?;
    let limit = s
        .host
        .raw_max_bytes
        .unwrap_or(strehl_capture::transport::MAX_RAW);
    strehl_capture::capacity::required_in_flight(raws, s.host.shots() as usize, bound, limit).ok()
}

/// Lane closeup-cal (`STREHL_PLAN_BYTES`; the sample's rule after rig day
/// 10): the expected bytes on disk of a stack of `planes` planes with its
/// base groups at `base` (a shutter code). Every RAW of [`stack_raws`] is
/// priced from one run only: the newest size sample (a finished capture
/// stack, never a test shot, proof plane, survey or aperture arm) of this
/// camera at the plan's ISO (`Snapshot::samples`). Base RAWs at its base
/// frames' mean; each rung at the mean it stored the same stops below its
/// base ([`sample_at_stops`]: linear between the exposures it stored; one it
/// never stored at its darkest stored plus [`UNSTORED_MARGIN`], never from an
/// older run). Scaled as [`StoredRaws::expected`] scales the run's mean, and
/// never above the host's own upper bound for the same RAWs ([`host_bound`]).
/// `None` without a sample at the plan's ISO, or without a ready receiver:
/// then no expected figure is shown (the host's "needs up to" still is),
/// never the camera's worst case.
pub(crate) fn expected_stack_bytes(s: &Snapshot, planes: usize, base: Option<u64>) -> Option<u64> {
    use strehl_capture::timing::shutter_seconds;
    let model = s.host.camera_model.as_deref()?;
    let iso = s.host.exposure.as_ref().and_then(|e| e.iso)?;
    let sample = s
        .samples
        .iter()
        .find(|p| p.model == model && p.iso == Some(iso))?;
    let by = sample.by_shutter.as_deref().filter(|b| !b.is_empty())?;
    if s.receiver["ok"] != true {
        return None;
    }
    let compress = s.receiver["compress_raw"].as_bool().unwrap_or(true);
    let format = s.receiver["archive_format"].as_u64().unwrap_or(1) as u8;
    let per_raw = sample.expected(compress, format).0;
    let (base_raws, rungs) = stack_raws(s, planes);
    let all = base_raws + rungs.iter().map(|r| r.1).sum::<usize>();
    let total = match (compress, base.and_then(shutter_seconds)) {
        (true, Some(base_s)) => {
            let scale = per_raw as f64 / sample.stored.max(1) as f64;
            let at = |below: f64| sample_at_stops(by, below).map_or(per_raw as f64, |b| b * scale);
            let mut total = at(0.0) * base_raws as f64;
            for (code, n) in rungs {
                let size =
                    shutter_seconds(code).map_or(at(0.0), |t| at((base_s / t).log2().max(0.0)));
                total += size * n as f64;
            }
            total.round() as u64
        }
        _ => per_raw * all as u64,
    };
    Some(host_bound(s, all).map_or(total, |b| total.min(b)))
}

/// The worst case a stack of `raws` must find free to start.
pub(crate) fn worst_bytes(s: &Snapshot, raws: usize) -> Option<u64> {
    strehl_capture::capacity::required(
        raws,
        s.host
            .raw_max_bytes
            .unwrap_or(strehl_capture::transport::MAX_RAW),
    )
    .ok()
}

/// The step table: the candidate steps, the calibrated one and the plan's,
/// each with its overlap, planes, minutes and gigabytes.
pub(crate) fn step_rows(
    s: &Snapshot,
    step: u16,
    settle_ms: u32,
    calibration: &Value,
) -> Vec<StepRow> {
    let host = &s.host;
    if host.plan.is_none() || !host.bounds_set() {
        return Vec::new();
    }
    let width = calibration["width"].as_f64();
    let mut steps: Vec<u16> = CANDIDATE_STEPS.to_vec();
    if let Some(suggested) = calibration["suggested_step"].as_u64() {
        steps.push(suggested.clamp(1, 65535) as u16);
    }
    // The coarsest step that keeps the detail, which the line under the
    // table names ("Steps up to 9 keep the detail"): it must be a row.
    if let Some(w) = width {
        steps.push(guide::detail_edge(w));
    }
    steps.push(step.max(1));
    steps.sort_unstable();
    steps.dedup();
    steps
        .into_iter()
        .map(|candidate| step_row(s, candidate, step, settle_ms, width))
        .collect()
}

/// One step's row (the table's, or a typed step's).
pub(crate) fn step_row(
    s: &Snapshot,
    candidate: u16,
    step: u16,
    settle_ms: u32,
    width: Option<f64>,
) -> StepRow {
    let (start, end) = s.host.plan_bounds();
    let shots = s.host.shots() as usize;
    let planes = plane_count(start, end, candidate);
    let overlap = width.map(|w| w / f64::from(candidate.max(1)));
    // Lane closeup-cal: every RAW, each by its kind, from the size sample;
    // with none, no figure (never the camera's worst case, which can read
    // above the host's own bound). Off: the base groups' RAWs at the newest
    // run's mean, else the worst case, as before.
    let bytes = if crate::capture_client::plan_bytes_on() {
        let base = s.host.exposure.as_ref().and_then(|e| e.shutter);
        expected_stack_bytes(s, planes, base)
    } else {
        expected_per_raw(s)
            .map(|b| b * (planes * shots) as u64)
            .or_else(|| worst_bytes(s, planes * shots))
    };
    StepRow {
        step: candidate,
        overlap,
        planes,
        seconds: stack_seconds(s, planes, settle_ms),
        bytes,
        current: candidate == step,
        risk: overlap.is_some_and(|o| o < DETAIL_LIMIT),
        detail: overlap.map(guide::detail_kept),
    }
}

/// A typed step: a whole number of focus units from 1 to 65535.
pub(crate) fn parse_step(text: &str) -> Result<u16, String> {
    let text = text.trim();
    match text.parse::<u32>() {
        Ok(v) if (1..=65535).contains(&v) => Ok(v as u16),
        Ok(_) => Err("A step is 1-65535 focus units".into()),
        Err(_) if text.is_empty() => Err(String::new()),
        Err(_) => Err("Type a whole number of focus units".into()),
    }
}

/// The rig's one line: camera, link, light.
pub(crate) fn rig_summary(s: &Snapshot) -> String {
    let host = &s.host;
    if !s.fresh() {
        return "The camera host is not answering".into();
    }
    let mut parts = Vec::new();
    if host.connected {
        // The short name the top bar uses: ILCE-7CR reads as A7CR.
        let model = host.camera_model.as_deref().unwrap_or("Camera");
        let model = model
            .strip_prefix("ILCE-")
            .map_or_else(|| model.to_owned(), |rest| format!("A{rest}"));
        parts.push(format!("{model} on"));
        if let Some(mbps) = host.usb_speed_mbps {
            parts.push(if mbps >= 1000 {
                format!("USB {} Gbit/s", mbps / 1000)
            } else {
                format!("USB {mbps} Mbit/s")
            });
        }
    } else {
        parts.push("Camera not connected".into());
    }
    if let Some(power) = &host.power {
        parts.push(match (power.light.on, power.light.watts) {
            (Some(true), Some(w)) => format!("light {w:.0} W"),
            (Some(false), _) => "light off".into(),
            _ => "light unknown".into(),
        });
    }
    parts.join(" · ")
}

/// The test shot's line: when, and what the RAW says.
pub(crate) fn test_shot_sentence(view: &TestShotView) -> Option<String> {
    if let Some(levels) = &view.levels {
        let when = view
            .taken
            .map(|t| {
                chrono::DateTime::<chrono::Local>::from(t)
                    .format("%H:%M ")
                    .to_string()
            })
            .unwrap_or_default();
        // Per colour (plan Q4): the brightest colour is named; in the
        // subject's outline when there is one (plan S4).
        let colour = super::test_shot::colour_name(levels.brightest);
        let scope = if levels.in_subject {
            " in the subject"
        } else {
            ""
        };
        let clipped = if levels.clipped_share <= 0.0 {
            format!(
                "nothing clipped, {colour} brightest at {:.0} %",
                100.0 * levels.highlight_level
            )
        } else {
            format!("{colour} {:.2} % clipped", 100.0 * levels.clipped_share)
        };
        return Some(format!(
            "Test shot {when}read from the RAW{scope}: {clipped}, shadows at {:.1} % of full scale",
            100.0 * levels.shadow_level
        ));
    }
    match view.stage {
        "capturing" => Some("Taking a test shot…".into()),
        "reading" => Some("Reading the test RAW…".into()),
        _ => view.error.clone(),
    }
}

/// The line under the overlap diagram.
pub(crate) fn calibration_sentence(view: &CalibrationView, step: u16) -> String {
    match view.stage {
        "done" => {
            let when = view
                .finished
                .map(|t| {
                    chrono::DateTime::<chrono::Local>::from(t)
                        .format("Calibrated %H:%M · ")
                        .to_string()
                })
                .unwrap_or_else(|| "Calibrated · ".into());
            match view.result["width"].as_f64() {
                Some(w) => format!(
                    "{when}any point is sharp in {:.0} planes",
                    (w / f64::from(step.max(1))).floor()
                ),
                None => format!(
                    "{when}{}",
                    view.result["summary"].as_str().unwrap_or("not measurable")
                ),
            }
        }
        "failed" => format!(
            "Calibration stopped: {}",
            view.result["error"].as_str().unwrap_or("")
        ),
        "idle" => "Calibrate step to see how far detail stays sharp".into(),
        _ => {
            let left = view
                .gives_up_in
                .map(|d| format!(" · gives up in {} s", d.as_secs()))
                .unwrap_or_default();
            format!("Calibrating: {}{left}", view.stage)
        }
    }
}

/// "Ends about" and the disk line of the footer.
/// Seconds from now until the marked stack would end: the step table times
/// the planes; the host's program adds the camera's warm-up wait and the
/// sentinel groups.
pub(crate) fn seconds_to_end(s: &Snapshot, rows: &[StepRow]) -> Option<f64> {
    let program = s.host.program.as_ref().map_or(0.0, |p| {
        p.warm_up_wait_s.unwrap_or(0.0).max(0.0) + p.sentinel_seconds.unwrap_or(0.0).max(0.0)
    });
    rows.iter()
        .find(|r| r.current)
        .and_then(|r| r.seconds)
        .map(|t| t + program)
        .or(s.host.initial_seconds)
}

pub(crate) fn footer_lines(s: &Snapshot, rows: &[StepRow]) -> (Option<String>, String) {
    let ends = seconds_to_end(s, rows).map(style::local_time_in);
    let free = s.receiver["free_bytes"]
        .as_u64()
        .map(|b| format!("{:.0} GB free", b as f64 / 1e9));
    let needs = s
        .host
        .storage_required_bytes
        .map(|b| format!("needs up to {}", style::gigabytes(b)));
    // C6: what each RAW is counted at, from the receiver's stored sizes.
    let per_raw = s
        .host
        .storage_frame_bytes
        .filter(|_| s.host.storage_required_bytes.is_some())
        .map(|b| format!("{:.0} MB a RAW", b as f64 / 1e6));
    let disk = [free, needs, per_raw]
        .into_iter()
        .flatten()
        .collect::<Vec<_>>()
        .join(" · ");
    (ends, disk)
}

/// The footer's disk row (C6): its own row, under "Ends about". When the
/// plan fits, [`footer_lines`]' figures; when it does not, the free space,
/// the need and "does not fit", with `refused` the host's reason (the
/// remedies follow on a second row, [`DISK_REMEDIES_ROW`]).
pub(crate) struct FooterDisk {
    pub line: String,
    pub refused: Option<String>,
}
/// The two remedies that exist when a plan does not fit, named on the
/// footer's second disk row; each opens "Captures, storage and connection".
pub(crate) const DISK_REMEDIES_ROW: [&str; 2] = ["Compact older stacks", "choose another disk"];
pub(crate) fn footer_disk(s: &Snapshot, rows: &[StepRow]) -> Option<FooterDisk> {
    let (_, disk) = footer_lines(s, rows);
    match super::preflight::capacity_error(s) {
        Some(why) => {
            let free = s.receiver["free_bytes"]
                .as_u64()
                .map(|b| format!("{:.0} GB free", b as f64 / 1e9));
            let needs = s
                .host
                .storage_required_bytes
                .map(|b| format!("needs up to {}", style::gigabytes(b)));
            let line = [free, needs, Some("does not fit".to_string())]
                .into_iter()
                .flatten()
                .collect::<Vec<_>>()
                .join(" · ");
            Some(FooterDisk {
                line,
                refused: Some(why),
            })
        }
        None => (!disk.is_empty()).then_some(FooterDisk {
            line: disk,
            refused: None,
        }),
    }
}

/// The pre-flight strip's right-hand summary for a ready plan.
pub(crate) fn strip_summary(s: &Snapshot, rows: &[StepRow]) -> String {
    let Some(row) = rows.iter().find(|r| r.current) else {
        return String::new();
    };
    // Lane closeup-cal: the highlight groups' RAWs counted too (off: the
    // base groups' only).
    let raws = if crate::capture_client::plan_bytes_on() {
        stack_raw_count(s, row.planes)
    } else {
        row.planes * s.host.shots() as usize
    };
    let mut parts = vec![format!("{} planes", row.planes), format!("{raws} RAWs")];
    if let Some(sec) = row.seconds {
        parts.push(format!("{:.0} min", (sec / 60.0).round()));
    }
    if let Some(b) = row.bytes {
        parts.push(style::gigabytes(b));
    }
    parts.join(" · ")
}

fn has(blockers: &[Blocker], checks: &[Check]) -> bool {
    blockers.iter().any(|b| checks.contains(&b.check))
}

impl PlanView {
    /// Draws the inspector into `ui` (348 px wide in the shell) and returns
    /// what the user asked.
    pub fn show(
        &mut self,
        ui: &mut Ui,
        inputs: &PlanInputs<'_>,
        palette: &CapturePalette,
    ) -> Vec<PlanIntent> {
        let mut out = Vec::new();
        let full = ui.max_rect();
        ui.painter().rect_filled(full, 0.0, palette.panel);
        style::hairline(
            ui.painter(),
            full.left_top() + egui::vec2(0.5, 0.0),
            full.left_bottom() + egui::vec2(0.5, 0.0),
            palette.line,
        );
        let rows = step_rows(
            inputs.s,
            inputs.step,
            inputs.settle_ms,
            &inputs.calibration.result,
        );
        // C6: the disk row, and the remedies' row when the plan does not fit.
        let foot_h = 86.0
            + match footer_disk(inputs.s, &rows) {
                Some(FooterDisk {
                    refused: Some(_), ..
                }) => 56.0,
                Some(_) => 28.0,
                None => 0.0,
            };
        let body = Rect::from_min_max(full.min, egui::pos2(full.right(), full.bottom() - foot_h));
        let foot = Rect::from_min_max(egui::pos2(full.left(), body.bottom()), full.max);
        ui.scope_builder(
            egui::UiBuilder::new().max_rect(body.shrink2(egui::vec2(16.0, 14.0))),
            |ui| {
                // Lane qf-lightwarn: a run that faulted lands here. Its
                // failure is in the Rig step while the host answers; what
                // else the host says is wrong stays above the steps.
                ui.spacing_mut().item_spacing.y = 0.0;
                let shown = super::standing::rows(
                    ui,
                    super::standing::of(inputs.s)
                        .iter()
                        .filter(|m| m.kind != super::standing::Kind::Camera || !inputs.s.fresh()),
                    body.height() * 0.4,
                    palette,
                );
                if shown {
                    ui.add_space(10.0);
                }
                egui::ScrollArea::vertical()
                    .id_salt("capture-plan-body")
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        ui.spacing_mut().item_spacing.y = 0.0;
                        self.names(ui, inputs, palette, &mut out);
                        ui.add_space(10.0);
                        rig_step(
                            ui,
                            inputs,
                            &mut self.rig_open,
                            &mut self.rig,
                            palette,
                            &mut out,
                        );
                        calibrate_step(
                            ui,
                            inputs,
                            &mut self.calibration_details,
                            palette,
                            &mut out,
                        );
                        depth_step(ui, inputs, &rows, &mut self.custom_step, palette, &mut out);
                        if let Some(id) = self.fixture_picker.take() {
                            egui::Popup::open_id(ui.ctx(), egui::Id::new(id));
                        }
                        exposure_step(ui, inputs, palette, &mut out);
                        after_step(ui, inputs, palette, &mut out);
                        ui.add_space(4.0);
                        if style::link(ui, "Captures, storage and connection…", true, palette)
                            .clicked()
                        {
                            out.push(PlanIntent::OpenSettings);
                        }
                    });
            },
        );
        footer(ui, foot, inputs, &rows, palette, &mut out);
        for intent in &out {
            if let PlanIntent::OpenGuide(tab) = intent {
                self.guide = Some(*tab);
            }
        }
        out
    }

    fn names(
        &mut self,
        ui: &mut Ui,
        inputs: &PlanInputs<'_>,
        palette: &CapturePalette,
        out: &mut Vec<PlanIntent>,
    ) {
        let subjects = inputs.subjects;
        let w = (ui.available_width() - 10.0) / 2.0;
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 10.0;
            for (label, subject) in [("Subject", true), ("Stack name", false)] {
                ui.vertical(|ui| {
                    ui.set_width(w);
                    style::caps(ui, label, palette);
                    ui.add_space(5.0);
                    let value = if subject {
                        &mut self.subject
                    } else {
                        &mut self.stack_name
                    };
                    let edit = egui::TextEdit::singleline(value)
                        .id_salt(("capture-plan-name", subject))
                        .desired_width(w)
                        .min_size(egui::vec2(w, 28.0))
                        .vertical_align(egui::Align::Center)
                        .hint_text(if subject {
                            "Name the new subject"
                        } else {
                            "Name this stack"
                        })
                        .font(egui::FontId::proportional(13.0))
                        .text_color(palette.ink)
                        .background_color(palette.bg)
                        .margin(egui::Margin::symmetric(9, 4));
                    let r = ui.add(edit);
                    if subject && std::mem::take(&mut self.focus_subject) {
                        r.request_focus();
                    }
                    if r.lost_focus() {
                        consume_enter(ui);
                    }
                    ui.painter().rect_stroke(
                        r.rect,
                        0.0,
                        Stroke::new(1.0_f32, palette.line2),
                        egui::StrokeKind::Inside,
                    );
                    if r.changed() {
                        if subject {
                            // Typing names a new subject; choosing is on purpose.
                            self.chosen = None;
                            out.push(PlanIntent::SetSubject(self.subject.clone()));
                        } else {
                            out.push(PlanIntent::SetStackName(self.stack_name.clone()));
                        }
                    }
                    // The catalog's subjects that match what is typed, to
                    // choose one on purpose.
                    let list_id = ui.id().with("capture-subjects");
                    let over_list = ui.data(|d| d.get_temp::<bool>(list_id).unwrap_or(false));
                    if subject
                        && self.chosen.is_none()
                        && (r.has_focus() || over_list)
                        && !subjects.is_empty()
                    {
                        let typed = self.subject.trim().to_lowercase();
                        let matches: Vec<&SubjectChoice> = subjects
                            .iter()
                            .filter(|s| typed.is_empty() || s.name.to_lowercase().contains(&typed))
                            .take(8)
                            .collect();
                        if !matches.is_empty() {
                            let area = egui::Area::new(list_id)
                                .order(egui::Order::Foreground)
                                .fixed_pos(r.rect.left_bottom() + egui::vec2(0.0, 2.0));
                            let wide = (2.0 * w + 10.0).max(w);
                            let shown = area.show(ui.ctx(), |ui| {
                                egui::Frame::new()
                                    .fill(palette.panel)
                                    .stroke(Stroke::new(1.0_f32, palette.line2))
                                    .show(ui, |ui| {
                                        ui.set_width(wide - 2.0);
                                        style::caps(ui, "Add this stack to", palette);
                                        for choice in matches {
                                            if subject_row(ui, choice, wide - 2.0, palette)
                                                .clicked()
                                            {
                                                self.subject = choice.name.clone();
                                                self.chosen = Some(choice.id);
                                                out.push(PlanIntent::SetSubject(
                                                    choice.name.clone(),
                                                ));
                                            }
                                        }
                                    });
                            });
                            let over = shown.response.contains_pointer();
                            ui.data_mut(|d| d.insert_temp(list_id, over));
                        } else {
                            ui.data_mut(|d| d.insert_temp(list_id, false));
                        }
                    }
                });
            }
        });
        // Where the stack goes, said plainly (owner feedback, 2026-11-22).
        let destination = subject::destination(&self.subject, self.chosen, subjects);
        let ready = destination.ready();
        ui.add_space(7.0);
        ui.horizontal_top(|ui| {
            ui.spacing_mut().item_spacing.x = 7.0;
            let (mark_rect, _) = ui.allocate_exact_size(egui::vec2(8.0, 16.0), Sense::hover());
            style::mark(
                ui.painter(),
                mark_rect.center(),
                if ready { Mark::Ok } else { Mark::Warn },
                7.0,
                palette,
            );
            let job = style::job(
                &subject::sentence(&destination, inputs.subject_home),
                12.5,
                if ready { palette.ink2 } else { palette.ink },
                0.0,
            );
            ui.add(egui::Label::new(job).wrap());
        });
        // Anything a new capture would clear (owner feedback, 2026-11-23).
        let host = &inputs.s.host;
        let started = host.start_set
            || host.end_set
            || !host.samples.is_empty()
            || inputs.test_shot.stage != "idle"
            || inputs.calibration.stage != "idle"
            || !self.subject.trim().is_empty()
            || !self.stack_name.trim().is_empty();
        let idle = !host.phase.active()
            && !matches!(inputs.test_shot.stage, "capturing" | "reading")
            && matches!(inputs.calibration.stage, "idle" | "done" | "failed");
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 16.0;
            if self.chosen.is_some()
                && style::link(ui, "A new subject instead", true, palette).clicked()
            {
                self.subject.clear();
                self.chosen = None;
                self.focus_subject = true;
                out.push(PlanIntent::SetSubject(String::new()));
            }
            if started
                && style::link(ui, "New capture", idle, palette)
                    .on_hover_text(
                        "Start over: clears the subject, bounds, survey, test shot and step calibration. The rig's settings stay.",
                    )
                    .clicked()
            {
                out.push(PlanIntent::NewCapture);
            }
        });
    }
}

/// One subject in the subject field's list: its name, and its collection
/// and stacks at the right.
fn subject_row(
    ui: &mut Ui,
    choice: &SubjectChoice,
    width: f32,
    palette: &CapturePalette,
) -> Response {
    let (rect, response) = ui.allocate_exact_size(egui::vec2(width, 26.0), Sense::click());
    if response.hovered() {
        ui.painter().rect_filled(rect, 0.0, palette.raised);
    }
    let name = style::paint_job(
        ui.painter(),
        egui::pos2(rect.left() + 8.0, rect.center().y),
        Align2::LEFT_CENTER,
        style::job(&choice.name, 13.0, palette.ink, 0.0),
    );
    if !choice.detail.is_empty() {
        let mut job = style::job(&choice.detail, 12.0, palette.ink3, 0.0);
        job.wrap.max_width = (rect.right() - 8.0 - name.right() - 12.0).max(0.0);
        job.wrap.max_rows = 1;
        style::paint_job(
            ui.painter(),
            egui::pos2(rect.right() - 8.0, rect.center().y),
            Align2::RIGHT_CENTER,
            job,
        );
    }
    response
}

/// The Calibrate step (spec 6.4): one button; while it runs, the stage in
/// words, a ruled progress line and Stop; then what it measured, a row at a
/// time, with where each came from.
fn calibrate_step(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    details: &mut bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let s = inputs.s;
    let p = &inputs.pass;
    let running = !matches!(p.stage, "idle" | "done" | "failed");
    let editable = s.fresh() && s.host.editable && !s.pending && s.host.connected;
    step(ui, 2, p.stage == "done", palette, |ui| {
        title(ui, "Calibrate", palette, |ui| {
            if running {
                if style::button(ui, "Stop", ButtonKind::Quiet, 22.0, true, palette).clicked() {
                    out.push(PlanIntent::StopCalibration);
                }
            } else if style::button(
                ui,
                if p.stage == "idle" {
                    "Calibrate"
                } else {
                    "Calibrate again"
                },
                if p.stage == "idle" {
                    ButtonKind::Primary
                } else {
                    ButtonKind::Plain
                },
                22.0,
                editable
                    && inputs.engine
                    && p.available
                    && matches!(inputs.calibration.stage, "idle" | "done" | "failed"),
                palette,
            )
            .on_hover_text(
                "Sweeps the lens to find the subject's range, waits for the light, takes a test pair and a survey of single RAWs around the range, and measures them on this PC. The survey is not kept as a stack.",
            )
            .clicked()
            {
                out.push(PlanIntent::Calibrate);
            }
        });
        ui.add_space(3.0);
        match p.stage {
            // A host not reached reports no capabilities: that is not an
            // outdated host (U7).
            "idle" if !p.available && !(s.fresh() && s.host.connected) => {
                note(ui, "Connect the rig to calibrate.", palette)
            }
            "idle" if !p.available => note(
                ui,
                "The camera host cannot take a shutter per position: update it to calibrate.",
                palette,
            ),
            "idle" => {
                note(
                    ui,
                    // Passes on the rig took 457 to 550 s on 2026-11-28
                    // (W4: the button said about 5 minutes).
                    "Measures the range, the sharp depth and the light: about 8 to 10 minutes on a deep subject, single RAWs not kept as a stack.",
                    palette,
                );
                // Lane qf-survey: the survey priced before it starts.
                if let Some(price) = &p.survey_price {
                    note(ui, price, palette);
                }
                // C1 rework 5: what the exposure rule adds, before it is spent.
                if let Some(cost) = &p.calibration_cost {
                    note(ui, cost, palette);
                }
                if let Some(last) = &p.last {
                    style::text(ui, last, 11.5, palette.ink3);
                }
            }
            "failed" => {
                let mut job = style::job(&guide::unbreak(&p.doing), 12.5, palette.warn, 0.0);
                job.wrap.max_width = ui.available_width();
                ui.label(job);
                ui.horizontal_wrapped(|ui| {
                    ui.spacing_mut().item_spacing.x = 12.0;
                    if p.resumable
                        && style::link(ui, "Run the rest", editable && inputs.engine, palette)
                            .on_hover_text("The stages the pass did not finish, from the light's wait on; what it measured stays")
                            .clicked()
                    {
                        out.push(PlanIntent::ResumeCalibration);
                    }
                    search_link(ui, editable && inputs.engine && p.available, palette, out);
                });
            }
            "done" => {
                if let Some(cost) = &p.calibration_cost {
                    note(ui, cost, palette);
                }
                if let Some(line) = &p.probe_line {
                    ui.horizontal_wrapped(|ui| {
                        ui.spacing_mut().item_spacing.x = 12.0;
                        style::text(ui, line, 12.0, palette.ink2);
                        if style::link(ui, "Cancel", true, palette)
                            .on_hover_text("Stops the probe; the plan's shutter goes back and its frames are removed")
                            .clicked()
                        {
                            out.push(PlanIntent::CancelStillnessProbe);
                        }
                    });
                }
                ui.horizontal_wrapped(|ui| {
                    ui.spacing_mut().item_spacing.x = 12.0;
                    search_link(ui, editable && inputs.engine && p.available, palette, out);
                    proof_link(ui, inputs, editable, palette, out);
                });
                if let Some(line) = &inputs.proof_picture.1 {
                    note(ui, line, palette);
                }
            }
            _ => {
                note(ui, &p.doing, palette);
                ui.add_space(4.0);
                progress_line(ui, p.passed, 5, palette);
                stage_names(ui, p.passed, palette);
            }
        }
        lamp_rows(ui, inputs, editable, palette, out);
        if let Some(why) = &p.stale {
            ui.add_space(3.0);
            let mut job = style::job(
                &format!("\u{25cb} {why}: calibrate again"),
                12.0,
                palette.warn,
                0.0,
            );
            job.wrap.max_width = ui.available_width();
            ui.label(job);
        }
        let card = review_card(inputs);
        if let Some(card) = &card {
            ui.add_space(6.0);
            review(ui, card, details, editable, palette, out);
        }
        if !p.rows.is_empty() && (card.is_none() || *details) {
            ui.add_space(6.0);
            readout(ui, &p.rows, palette);
        }
    });
}

/// U11: what a finished calibration gives, as one plan, and each value the
/// plan holds that differs from it (W2: held marks sat 24,000 units from
/// the subject beside a new step and exposure, with nothing on screen
/// saying so).
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct ReviewCard {
    /// "56,791 – 59,903 · step 14: 223 planes, 52.0 min, 61.2 GB · 1/8 ISO 100"
    pub plan: String,
    pub highlight: Option<String>,
    pub differs: Vec<Differs>,
}

/// A value the plan holds against the calibration's.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Differs {
    /// The field `PlanIntent::TakeCalibrated` takes.
    pub field: &'static str,
    pub what: &'static str,
    pub held: String,
    pub calibrated: String,
}

/// The review card, once a calibration is done and gave any value. The
/// plan line is the calibration's values where it gave one, the plan's
/// otherwise; its time and size are counted as the step table counts them.
pub(crate) fn review_card(inputs: &PlanInputs<'_>) -> Option<ReviewCard> {
    let p = &inputs.pass;
    let v = p.values;
    if p.stage != "done" || (v.bounds.is_none() && v.step.is_none() && v.shutter.is_none()) {
        return None;
    }
    let s = inputs.s;
    let host = &s.host;
    let (start, end) = host.plan_bounds();
    let now = (start.min(end), start.max(end));
    let shutter_now = host.exposure.as_ref().and_then(|e| e.shutter);
    let range = |(lo, hi): (u16, u16)| {
        format!(
            "{} \u{2013} {}",
            style::focus_units(lo),
            style::focus_units(hi)
        )
    };
    let fields = differing(s, inputs.step, &inputs.calibration.result, v);
    let mut differs = Vec::new();
    if let Some(b) = v.bounds
        && fields.contains(&"bounds")
    {
        differs.push(Differs {
            field: "bounds",
            what: "Range",
            held: if host.bounds_set() {
                range(now)
            } else {
                "not marked".into()
            },
            calibrated: range(b),
        });
    }
    if let Some(step) = v.step
        && fields.contains(&"step")
    {
        differs.push(Differs {
            field: "step",
            what: "Step",
            held: inputs.step.to_string(),
            calibrated: step.to_string(),
        });
    }
    if let Some(shutter) = v.shutter
        && fields.contains(&"exposure")
    {
        differs.push(Differs {
            field: "exposure",
            what: "Shutter",
            held: shutter_now.map_or_else(|| "\u{2014}".into(), style::shutter_label),
            calibrated: style::shutter_label(shutter),
        });
    }
    // Lane step-offer, review round 2 (R1): while a Use's groups' spacing
    // stands, the card names it; Accept all puts it back. None with the
    // option off, so the card is main's.
    if let Some((plan_every, back)) = inputs.pass.step_offer.spacing {
        let every = |n: u16| {
            if n <= 1 {
                "every plane".to_owned()
            } else {
                format!("every {n} planes")
            }
        };
        differs.push(Differs {
            field: "spacing",
            what: "Highlight groups",
            held: every(plan_every),
            calibrated: every(back),
        });
    }
    // The plan after Accept all: the calibration's value where the card
    // names a difference, the plan's own where it already agrees (marks that
    // fit the in-focus range stay where they are).
    let bounds = match v.bounds {
        Some(b) if fields.contains(&"bounds") || !host.bounds_set() => b,
        _ => now,
    };
    let step = if fields.contains(&"step") {
        v.step.unwrap_or(inputs.step)
    } else {
        inputs.step
    }
    .max(1);
    let shutter = if fields.contains(&"exposure") {
        v.shutter
    } else {
        shutter_now.or(v.shutter)
    };
    let planes = plane_count(bounds.0, bounds.1, step);
    let raws = planes * host.shots() as usize;
    let mut parts = vec![format!(
        "{} \u{b7} step {step}: {planes} planes",
        range(bounds)
    )];
    if let Some(seconds) = shutter.and_then(|sh| stack_seconds_at(s, planes, inputs.settle_ms, sh))
    {
        parts.push(style::minutes(seconds));
    }
    // Lane closeup-cal: every RAW by its kind (off: the base groups' RAWs).
    let bytes = if crate::capture_client::plan_bytes_on() {
        expected_stack_bytes(s, planes, shutter)
    } else {
        expected_per_raw(s)
            .map(|b| b * raws as u64)
            .or_else(|| worst_bytes(s, raws))
    };
    if let Some(bytes) = bytes {
        parts.push(style::gigabytes(bytes));
    }
    let mut plan = parts.join(", ");
    if let Some(shutter) = shutter {
        plan.push_str(&format!(" \u{b7} {}", style::shutter_label(shutter)));
    }
    if let Some(iso) = host.exposure.as_ref().and_then(|e| e.iso) {
        plan.push_str(&format!(" {}", style::iso_label(iso)));
    }
    let highlight = host.plan.as_ref().and_then(|p| p.highlight).map(|h| {
        format!(
            "Highlight groups every {} at {}",
            if h.every <= 1 {
                "plane".to_owned()
            } else {
                format!("{} planes", h.every)
            },
            style::shutter_label(h.shutter)
        )
    });
    Some(ReviewCard {
        plan,
        highlight,
        differs,
    })
}

/// The fields (`"bounds"`, `"step"`, `"exposure"`) where the plan differs
/// from what the calibration gives: the same tests as each value's marker
/// in the steps, and what Accept all takes (U11).
pub(crate) fn differing(
    s: &Snapshot,
    step: u16,
    calibration: &Value,
    v: super::measure::Calibrated,
) -> Vec<&'static str> {
    let host = &s.host;
    let (start, end) = host.plan_bounds();
    let now = (start.min(end), start.max(end));
    let mut fields = Vec::new();
    if let Some(b) = v.bounds
        && !(host.bounds_set() && (now == b || marks_fit_at(calibration, s, step)))
    {
        fields.push("bounds");
    }
    if v.step.is_some_and(|cal| cal != step) {
        fields.push("step");
    }
    let exposure = host.exposure.as_ref();
    if let Some(cal) = v.shutter
        && (exposure.and_then(|e| e.shutter) != Some(cal)
            || v.iso
                .is_some_and(|iso| exposure.and_then(|e| e.iso) != Some(iso)))
    {
        fields.push("exposure");
    }
    fields
}

/// Draw the review card (U11): the plan in one line, the held values that
/// differ with the calibration's beside them, and Accept all. `details`
/// is whether the readout's rows are open (Adjust, or Details once the plan
/// is the calibration's: U8, the six rows overflowed the inspector).
fn review(
    ui: &mut Ui,
    card: &ReviewCard,
    details: &mut bool,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let top = ui.cursor().top();
    let left = ui.max_rect().left();
    let right = ui.max_rect().right();
    let accepted = card.differs.is_empty();
    ui.add_space(8.0);
    ui.horizontal_top(|ui| {
        ui.spacing_mut().item_spacing.x = 7.0;
        let (mark_rect, _) = ui.allocate_exact_size(egui::vec2(8.0, 16.0), Sense::hover());
        style::mark(
            ui.painter(),
            mark_rect.center(),
            if accepted { Mark::Ok } else { Mark::Warn },
            7.0,
            palette,
        );
        ui.vertical(|ui| {
            ui.spacing_mut().item_spacing.y = 3.0;
            style::caps(
                ui,
                if accepted {
                    "The plan is the calibration's"
                } else {
                    "The calibration gives"
                },
                palette,
            );
            let mut job = style::job(&guide::unbreak(&card.plan), 12.5, palette.ink, 0.0);
            job.wrap.max_width = ui.available_width();
            ui.label(job);
            if let Some(h) = &card.highlight {
                style::text(ui, h, 12.0, palette.ink2);
            }
            for d in &card.differs {
                let mut job = style::job(
                    &guide::unbreak(&format!(
                        "{}: the plan holds {}, the calibration gives {}",
                        d.what, d.held, d.calibrated
                    )),
                    12.0,
                    palette.warn,
                    0.0,
                );
                job.wrap.max_width = ui.available_width();
                ui.label(job);
            }
            ui.add_space(3.0);
            ui.horizontal(|ui| {
                ui.spacing_mut().item_spacing.x = 12.0;
                if !accepted
                    && style::button(ui, "Accept all", ButtonKind::Primary, 22.0, editable, palette)
                        .on_hover_text(
                            "Use the calibration's range, step and shutter, then check and Start",
                        )
                        .clicked()
                {
                    out.push(PlanIntent::TakeAllCalibrated);
                }
                let label = if *details {
                    "Hide the measurements"
                } else if accepted {
                    "Details"
                } else {
                    "Adjust"
                };
                if style::link(ui, label, true, palette)
                    .on_hover_text(
                        "What the calibration measured, row by row; each value can still be set by hand in the steps below",
                    )
                    .clicked()
                {
                    *details = !*details;
                }
            });
        });
    });
    ui.add_space(8.0);
    let bottom = ui.cursor().top();
    for y in [top + 0.5, bottom - 0.5] {
        style::hairline(
            ui.painter(),
            egui::pos2(left, y),
            egui::pos2(right, y),
            palette.line2,
        );
    }
}

/// N1's "Proof picture": one frame at f/22 where the lens stands, shown in
/// the canvas, the camera's settings put back after.
fn proof_link(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let s = inputs.s;
    let can = editable
        && s.host.capabilities.aperture
        && !inputs.proof_picture.0
        && !matches!(inputs.test_shot.stage, "capturing" | "reading");
    if style::link(ui, "Proof picture", can, palette)
        .on_hover_text(
            "One frame stopped down to f/22 where the lens stands, so the whole subject is sharp: the composition, the glare and the outline before a long capture. The camera's aperture, shutter and shots are put back after; the RAW is not kept",
        )
        .clicked()
    {
        out.push(PlanIntent::ProofPicture);
    }
}

/// Frontier C5: the lamp beside the plan: its time on, "Check lamp" (or
/// "Measure again"), and the last check's line.
fn lamp_rows(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let lamp = &inputs.lamp;
    let s = inputs.s;
    let can = editable
        && inputs.engine
        && !lamp.running
        && !inputs.proof_picture.0
        && matches!(inputs.pass.stage, "idle" | "done" | "failed")
        && !matches!(inputs.test_shot.stage, "capturing" | "reading")
        && !s.host.phase.active();
    ui.add_space(4.0);
    ui.horizontal_wrapped(|ui| {
        ui.spacing_mut().item_spacing.x = 12.0;
        if let Some(h) = &lamp.history {
            style::text(ui, h, 11.5, palette.ink3);
        }
        if lamp.running
            && style::link(ui, "Cancel", true, palette)
                .on_hover_text("Stops the check; the camera's shots are put back and its frames removed")
                .clicked()
        {
            out.push(PlanIntent::CancelLampCheck);
        }
        let label = if lamp.again { "Measure again" } else { "Check lamp" };
        if style::link(ui, label, can, palette)
            .on_hover_text(format!(
                "{} identical single RAWs where the lens stands, about 40 s: the lamp's level frame to frame. Over 0.5 % rms the lamp is not steady. The camera's shots are put back after; the RAWs are not kept",
                super::lamp::FRAMES
            ))
            .clicked()
        {
            out.push(PlanIntent::CheckLamp);
        }
    });
    if let Some(line) = &lamp.line {
        let colour = if lamp.again {
            palette.warn
        } else {
            palette.ink2
        };
        let mut job = style::job(&guide::unbreak(line), 12.0, colour, 0.0);
        job.wrap.max_width = ui.available_width();
        ui.label(job);
    }
}

/// "Search the whole travel" (W13): a calibration that looks over the lens's
/// whole travel before its sweep, for a subject moved or re-staged since the
/// marks (about a minute more).
fn search_link(ui: &mut Ui, enabled: bool, palette: &CapturePalette, out: &mut Vec<PlanIntent>) {
    if style::link(ui, "Search the whole travel", enabled, palette)
        .on_hover_text(
            "Calibrates again from a search of the lens's whole travel, about a minute more: for a subject re-staged since the marks were set, or a pass that found the wrong thing",
        )
        .clicked()
    {
        out.push(PlanIntent::SearchWholeTravel);
    }
}

/// Rule 2's marker under a value: the lamp when it is the calibration's
/// (a ring when the calibration's facts are stale); for a value the owner
/// set, what the calibration gives and Use.
#[allow(clippy::too_many_arguments)]
fn value_marker(
    ui: &mut Ui,
    matches: bool,
    held: bool,
    stale: bool,
    calibrated: &str,
    field: &'static str,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    if matches && !held {
        let (mark, colour, words) = if stale {
            (
                "\u{25cb}",
                palette.warn,
                "from the calibration, before its facts changed",
            )
        } else {
            ("\u{25cf}", palette.ok, "from the calibration")
        };
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 5.0;
            style::text(ui, mark, 11.0, colour);
            style::text(ui, words, 11.5, palette.ink3);
        });
    } else if !matches {
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 6.0;
            style::text(
                ui,
                &format!("The calibration gives {calibrated}"),
                11.5,
                palette.ink3,
            );
            if style::link(ui, "Use", editable, palette).clicked() {
                out.push(PlanIntent::TakeCalibrated(field));
            }
        });
    }
}

/// A ruled line with a tick at each stage boundary, filled to `passed`.
fn progress_line(ui: &mut Ui, passed: usize, stages: usize, palette: &CapturePalette) {
    let (r, _) = ui.allocate_exact_size(egui::vec2(ui.available_width(), 7.0), Sense::hover());
    let p = ui.painter();
    let y = r.center().y;
    style::hairline(
        p,
        egui::pos2(r.left(), y),
        egui::pos2(r.right(), y),
        palette.line,
    );
    let x = |k: usize| r.left() + r.width() * k as f32 / stages.max(1) as f32;
    p.rect_filled(
        Rect::from_min_max(
            egui::pos2(r.left(), y - 1.0),
            egui::pos2(x(passed.min(stages)), y + 1.0),
        ),
        0.0,
        palette.accent,
    );
    for k in 0..=stages {
        style::hairline(
            p,
            egui::pos2(x(k), r.top()),
            egui::pos2(x(k), r.bottom()),
            palette.ink3,
        );
    }
}

/// The pass's stages by name under its progress line (U12: five unlabelled
/// ticks): done in the second ink, the running one in the first, the rest in
/// the third.
fn stage_names(ui: &mut Ui, passed: usize, palette: &CapturePalette) {
    const NAMES: [&str; 5] = ["Sweep", "Light", "Test", "Survey", "Return"];
    let (r, _) = ui.allocate_exact_size(egui::vec2(ui.available_width(), 14.0), Sense::hover());
    let w = r.width() / NAMES.len() as f32;
    for (k, name) in NAMES.iter().enumerate() {
        let ink = match k.cmp(&passed) {
            std::cmp::Ordering::Less => palette.ink2,
            std::cmp::Ordering::Equal => palette.ink,
            std::cmp::Ordering::Greater => palette.ink3,
        };
        style::paint_job(
            ui.painter(),
            egui::pos2(r.left() + w * k as f32 + 1.0, r.center().y),
            Align2::LEFT_CENTER,
            style::caps_job(name, 9.5, ink),
        );
    }
}

/// The readout's rows: what, its value, and its source under it.
fn readout(ui: &mut Ui, rows: &[[String; 3]], palette: &CapturePalette) {
    const LABEL: f32 = 92.0;
    for [what, value, source] in rows {
        let top = ui.cursor().top();
        style::hairline(
            ui.painter(),
            egui::pos2(ui.max_rect().left(), top + 0.5),
            egui::pos2(ui.max_rect().right(), top + 0.5),
            palette.line,
        );
        ui.add_space(4.0);
        ui.horizontal_top(|ui| {
            ui.spacing_mut().item_spacing.x = 8.0;
            ui.allocate_ui_with_layout(
                egui::vec2(LABEL, 16.0),
                egui::Layout::left_to_right(egui::Align::Min),
                |ui| {
                    ui.set_min_width(LABEL);
                    style::text(ui, what, 12.0, palette.ink2);
                },
            );
            ui.vertical(|ui| {
                ui.spacing_mut().item_spacing.y = 1.0;
                let mut job = style::job(&guide::unbreak(value), 12.5, palette.ink, 0.0);
                job.wrap.max_width = ui.available_width();
                ui.label(job);
                let mut job = style::job(source, 11.0, palette.ink3, 0.0);
                job.wrap.max_width = ui.available_width();
                ui.label(job);
            });
        });
        ui.add_space(3.0);
    }
}

/// A numbered step: its numeral (green when ready) and content; `n` 0 has
/// no numeral (the Run row).
fn step(ui: &mut Ui, n: u8, ready: bool, palette: &CapturePalette, content: impl FnOnce(&mut Ui)) {
    let top = ui.cursor().top();
    let left = ui.max_rect().left();
    let right = ui.max_rect().right();
    style::hairline(
        ui.painter(),
        egui::pos2(left, top + 0.5),
        egui::pos2(right, top + 0.5),
        palette.line,
    );
    ui.add_space(12.0);
    ui.horizontal_top(|ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        let (r, _) = ui.allocate_exact_size(egui::vec2(26.0, 26.0), Sense::hover());
        if n > 0 {
            style::paint_job(
                ui.painter(),
                r.left_top() - egui::vec2(0.0, 3.0),
                Align2::LEFT_TOP,
                style::job(
                    &n.to_string(),
                    26.0,
                    if ready { palette.ok } else { palette.ink3 },
                    0.0,
                ),
            );
        }
        ui.vertical(|ui| {
            ui.spacing_mut().item_spacing.y = 3.0;
            content(ui);
        });
    });
    ui.add_space(13.0);
}

/// A step's title row: the name, and an action at the right.
fn title(ui: &mut Ui, name: &str, palette: &CapturePalette, action: impl FnOnce(&mut Ui)) {
    ui.horizontal(|ui| {
        style::text(ui, name, 13.0, palette.ink).on_hover_text(name);
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), action);
    });
}

fn note(ui: &mut Ui, text: &str, palette: &CapturePalette) {
    let mut job = style::job(&guide::unbreak(text), 12.5, palette.ink2, 0.0);
    job.wrap.max_width = ui.available_width();
    ui.label(job);
}

fn rig_step(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    open: &mut bool,
    editor: &mut RigEditor,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let rig_checks = [
        Check::Offline,
        Check::HostState,
        Check::Camera,
        Check::Failure,
        Check::NotEditable,
    ];
    let ready = !has(inputs.blockers, &rig_checks);
    let s = inputs.s;
    let mut values = RigValues::read(s, inputs.settle_ms, inputs.switches.check);
    values.focus_offsets = inputs.focus_offsets.clone();
    values.lamp = inputs.lamp.setting.clone();
    step(ui, 1, ready, palette, |ui| {
        title(ui, "Rig", palette, |ui| {
            ui.spacing_mut().item_spacing.x = 10.0;
            if disclosure(ui, "Settings", *open, palette)
                .on_hover_text(
                    "Approach, settle, exposure timeout, light warm-up, power and error correction",
                )
                .clicked()
            {
                *open = !*open;
            }
            if !s.host.connected
                && s.fresh()
                && style::button(ui, "Connect", ButtonKind::Plain, 22.0, !s.pending, palette)
                    .clicked()
            {
                out.push(PlanIntent::Connect);
            }
        });
        note(ui, &rig_summary(s), palette);
        let line = rig_settings::summary(&values);
        if !line.is_empty() && !*open {
            let mut job = style::job(&line, 12.0, palette.ink3, 0.0);
            job.wrap.max_width = ui.available_width();
            if ui
                .add(egui::Label::new(job).sense(Sense::click()))
                .on_hover_cursor(egui::CursorIcon::PointingHand)
                .on_hover_text("Change the rig settings")
                .clicked()
            {
                *open = true;
            }
        }
        if let Some(b) = inputs
            .blockers
            .iter()
            .find(|b| rig_checks.contains(&b.check))
        {
            // A fault is red (P0 item 4); anything else waits in amber.
            let color = if matches!(b.check, Check::Failure | Check::HostState) {
                palette.bad
            } else {
                palette.warn
            };
            let mut job = style::job(&b.sentence, 12.5, color, 0.0);
            job.wrap.max_width = ui.available_width();
            let r = ui.add(egui::Label::new(job).sense(Sense::click()));
            if r.clicked()
                && let Some(fix) = b.fix
            {
                out.push(PlanIntent::Fix(fix));
            }
        }
        if *open {
            editor.show(ui, &values, s.host.plan.as_ref(), palette, out);
            // C8: "Hold during capture", where the host has holds.
            let mut holds = Vec::new();
            super::holds::rig_rows(ui, s, &inputs.holds, palette, &mut holds);
            out.extend(holds.into_iter().map(PlanIntent::Hold));
        }
    });
}

/// A tracked-capitals link with a drawn chevron: down when closed, up when
/// open.
fn disclosure(ui: &mut Ui, label: &str, open: bool, palette: &CapturePalette) -> egui::Response {
    let galley = ui
        .painter()
        .layout_job(style::caps_job(label, 10.5, palette.ink2));
    let size = galley.size() + egui::vec2(14.0, 0.0);
    let (rect, response) = ui.allocate_exact_size(size, Sense::click());
    let color = if response.hovered() {
        palette.ink
    } else {
        palette.ink2
    };
    ui.painter().galley(rect.min, galley, color);
    let c = egui::pos2(rect.right() - 4.0, rect.center().y);
    let (a, b) = if open { (2.0, -2.0) } else { (-2.0, 2.0) };
    let stroke = Stroke::new(1.2_f32, color);
    ui.painter()
        .line_segment([c + egui::vec2(-3.5, a), c + egui::vec2(0.0, b)], stroke);
    ui.painter()
        .line_segment([c + egui::vec2(0.0, b), c + egui::vec2(3.5, a)], stroke);
    response.on_hover_cursor(egui::CursorIcon::PointingHand)
}

/// A line of guidance in its tone, and under it the change it offers and
/// the way to the comparison panel.
fn guidance(
    ui: &mut Ui,
    line: Option<&guide::Line>,
    more: Option<GuideTab>,
    enabled: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let action = line.and_then(|l| l.action.clone());
    ui.horizontal_wrapped(|ui| {
        ui.spacing_mut().item_spacing = egui::vec2(10.0, 2.0);
        if let Some(line) = line {
            let color = match line.tone {
                Tone::Note => palette.ink2,
                Tone::Good => palette.ok,
                Tone::Warn => palette.warn,
            };
            ui.add(
                egui::Label::new(
                    egui::RichText::new(guide::unbreak(&line.text))
                        .size(12.0)
                        .color(color),
                )
                .wrap(),
            );
        }
        if let Some((label, intent)) = action
            && style::link(ui, label, enabled, palette).clicked()
        {
            out.push(intent);
        }
        if let Some(tab) = more
            && style::link(ui, "What changes", true, palette)
                .on_hover_text("Compare the choices: noise, detail, time and disk")
                .clicked()
        {
            out.push(PlanIntent::OpenGuide(tab));
        }
    });
}

fn exposure_step(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let s = inputs.s;
    let exposure = s.host.exposure.as_ref();
    let ready = exposure.is_some() && !has(inputs.blockers, &[Check::Exposure]);
    let editable = s.fresh() && s.host.editable && !s.pending;
    step(ui, 4, ready, palette, |ui| {
        let running = matches!(inputs.test_shot.stage, "capturing" | "reading");
        title(ui, "Exposure", palette, |ui| {
            if running {
                if inputs.test_shot.stage == "capturing"
                    && style::button(ui, "Stop waiting", ButtonKind::Quiet, 22.0, true, palette)
                        .clicked()
                {
                    out.push(PlanIntent::StopTestShot);
                }
            } else if style::button(
                ui,
                "Test shot",
                ButtonKind::Plain,
                22.0,
                editable && s.host.position.is_some(),
                palette,
            )
            .on_hover_text(
                "One exposure at the current focus, read on the RAW. It is not kept as a stack.",
            )
            .clicked()
            {
                out.push(PlanIntent::TestShot);
            }
        });
        ui.add_space(5.0);
        // V1: the aperture beside ISO and shutter where the host can set it.
        let apertures = s.host.capabilities.aperture
            && exposure.is_some_and(|e| !e.f_number_options.is_empty());
        let columns = if apertures { 3.0 } else { 2.0 };
        let w = (ui.available_width() - 8.0 * (columns - 1.0)) / columns;
        match exposure {
            Some(e) => {
                let (iso, shutter) = (e.iso.unwrap_or(0), e.shutter.unwrap_or(0));
                ui.horizontal(|ui| {
                    ui.spacing_mut().item_spacing.x = 8.0;
                    let can = editable && e.writable;
                    if let Some(code) = picker(
                        ui,
                        "capture-iso",
                        w,
                        &style::iso_label(iso),
                        &e.iso_options,
                        e.iso,
                        style::iso_label,
                        can,
                        palette,
                    ) {
                        out.push(PlanIntent::Exposure { iso: code, shutter });
                    }
                    if let Some(code) = picker(
                        ui,
                        "capture-shutter",
                        w,
                        &style::shutter_label(shutter),
                        &e.shutter_options,
                        e.shutter,
                        style::shutter_label,
                        can,
                        palette,
                    ) {
                        out.push(PlanIntent::Exposure { iso, shutter: code });
                    }
                    if apertures
                        && let Some(f) = picker_with_hover(
                            ui,
                            "capture-aperture",
                            w,
                            &e.f_number
                                .filter(|f| *f > 0)
                                .map_or_else(|| "f/\u{2013}".to_owned(), super::aperture::f_label),
                            &e.f_number_options,
                            e.f_number,
                            super::aperture::f_label,
                            can,
                            palette,
                            Some(APERTURE_HOVER),
                        )
                        && Some(f) != e.f_number
                    {
                        out.push(PlanIntent::SetAperture(f));
                    }
                });
                if let Some(problem) = &e.problem {
                    let mut job = style::job(problem, 12.5, palette.warn, 0.0);
                    job.wrap.max_width = ui.available_width();
                    ui.label(job);
                }
            }
            None => note(
                ui,
                "The camera reports its exposure once connected",
                palette,
            ),
        }
        ui.add_space(3.0);
        if let Some(line) = test_shot_sentence(&inputs.test_shot) {
            note(ui, &line, palette);
        }
        // Plan X2: the calibration's three exposures, when it surveyed at two
        // shutters.
        if let Some(e) = exposure {
            advice_rows(ui, inputs, e, editable, palette, out);
            if let Some(cal) = inputs.pass.values.shutter {
                value_marker(
                    ui,
                    e.shutter == Some(cal),
                    inputs.pass.held.exposure,
                    inputs.pass.stale.is_some(),
                    &style::shutter_label(cal),
                    "exposure",
                    editable,
                    palette,
                    out,
                );
            }
        }
        // Plan X3: highlight groups, for the glints the base exposure pins.
        if s.host.capabilities.exposure_tiers
            && let Some(e) = exposure
        {
            highlight_row(ui, inputs, e, editable, palette, out);
        }
        // Spec 5.8: the proof plane, as the plan stands. One proof is one
        // sample: five give the retakes the time should allow for.
        if inputs.pass.stage == "done" || inputs.pass.proof.is_some() {
            ui.add_space(4.0);
            ui.horizontal_wrapped(|ui| {
                let text = match (&inputs.pass.proof, inputs.pass.proving) {
                    (_, true) => "Proof: taking a plane at the busiest position\u{2026}".to_owned(),
                    (Some(line), false) => format!("Proof: {line}."),
                    (None, false) => "Proof: not taken.".to_owned(),
                };
                style::text(ui, &text, 12.5, palette.ink2);
                if !inputs.pass.proving
                    && style::link(ui, "Prove five times", editable && inputs.engine, palette)
                        .on_hover_text(
                            "Five planes at the busiest position exactly as the plan stands (about 100 s), each checked as the capture checks its groups",
                        )
                        .clicked()
                {
                    out.push(PlanIntent::Prove(5));
                }
            });
        }
        // Plan Q7: is the picture still enough for the exposure?
        let (stage, line) = &inputs.stillness;
        let checking = matches!(*stage, "magnifying" | "watching" | "measuring");
        ui.horizontal_wrapped(|ui| {
            ui.spacing_mut().item_spacing = egui::vec2(10.0, 2.0);
            if let Some(line) = line {
                let colour = if *stage == "done" && !line.starts_with("Still") {
                    palette.warn
                } else {
                    palette.ink2
                };
                ui.add(
                    egui::Label::new(egui::RichText::new(line).size(12.0).color(colour)).wrap(),
                );
            }
            if checking {
                if *stage != "measuring" && style::link(ui, "Stop", true, palette).clicked() {
                    out.push(PlanIntent::StopStillness);
                }
            } else if style::link(
                ui,
                if line.is_some() {
                    "Check stillness again"
                } else {
                    "Check stillness (20 s)"
                },
                editable && s.host.preview.available,
                palette,
            )
            .on_hover_text(
                "Watches the magnified live view for 20 s and says how far the picture sways, along which axis, and the longest exposure that keeps the blur under a quarter pixel",
            )
            .clicked()
            {
                out.push(PlanIntent::CheckStillness);
            }
        });
        if let Some(e) = exposure {
            let m = guide::metered(&inputs.test_shot);
            let advice = guide::advise(e, m.as_ref());
            let rows = guide::exposure_rows(
                s,
                inputs.settle_ms,
                marked_planes(s, inputs.step),
                m.as_ref(),
                &advice,
            );
            let line = guide::exposure_line(&advice, &rows);
            guidance(
                ui,
                line.as_ref(),
                Some(GuideTab::Exposure),
                editable && e.writable,
                palette,
                out,
            );
        }
    });
}

/// The subject's sharp range as bounds (plan S4): half the calibrated sharp
/// width each side, with the planes and minutes it saves against the marks.
pub(crate) fn subject_bounds(inputs: &PlanInputs<'_>) -> Option<(u16, u16)> {
    let (lo, hi) = inputs.subject_depth?;
    let half = inputs.calibration.result["width"]
        .as_f64()
        .map_or(0, |w| (w / 2.0).round() as u16);
    Some((lo.saturating_sub(half), hi.saturating_add(half)))
}

/// The calibration survey's in-focus range (`strehl survey`'s
/// `depth.in_focus_*`, capture calibration spec 5.2): the first and last
/// focus holding the subject in focus, the suggested start and end (absent
/// on a side the subject reaches), and whether it reaches either end.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct InFocus {
    pub first: f64,
    pub last: f64,
    pub start: Option<u16>,
    pub end: Option<u16>,
    pub reaches_first: bool,
    pub reaches_last: bool,
}

pub(crate) fn in_focus(calibration: &Value) -> Option<InFocus> {
    let d = &calibration["survey"]["depth"];
    let unit = |v: &Value| v.as_f64().map(|f| f.round().clamp(0.0, 65535.0) as u16);
    Some(InFocus {
        first: d["in_focus_first"].as_f64()?,
        last: d["in_focus_last"].as_f64()?,
        start: unit(&d["suggested_start"]),
        end: unit(&d["suggested_end"]),
        reaches_first: d["reaches_first"].as_bool().unwrap_or(false),
        reaches_last: d["reaches_last"].as_bool().unwrap_or(false),
    })
}

/// The marks hold the calibration's in-focus range and spend at most one
/// plane more than its suggestion: the Depth line's "the marks fit it".
fn marks_fit(inputs: &PlanInputs<'_>) -> bool {
    marks_fit_at(&inputs.calibration.result, inputs.s, inputs.step)
}

/// The host's marks cover the calibration's in-focus range without
/// spending more than a plane beyond its suggested bounds.
pub(crate) fn marks_fit_at(calibration: &Value, s: &Snapshot, step: u16) -> bool {
    let Some(r) = in_focus(calibration) else {
        return false;
    };
    let (Some(lo), Some(hi)) = (r.start, r.end) else {
        return false;
    };
    let (start, end) = s.host.plan_bounds();
    let (mlo, mhi) = (start.min(end), start.max(end));
    let step = step.max(1);
    mlo <= r.first.round() as u16
        && mhi >= r.last.round() as u16
        && plane_count(mlo, mhi, step) <= plane_count(lo, hi, step) + 1
}

/// Lane closeup-cal (review F3): marks the host's travel check accepts for
/// the plan's direction. The starting mark is approached from `approach`
/// before it, so it is held that far inside the lens's end on its side
/// (upward plans start at `lo`, downward at `hi`); the other mark may stand
/// at the end itself.
pub(crate) fn startable(lo: u16, hi: u16, s: &Snapshot) -> (u16, u16) {
    let t = &s.host.lens_travel;
    let approach = s
        .host
        .plan
        .as_ref()
        .map_or(super::sweep::APPROACH, |p| p.approach);
    let (start, end) = s.host.plan_bounds();
    if start <= end {
        let lo = t.near.map_or(lo, |n| lo.max(n.saturating_add(approach)));
        (lo.min(hi), hi)
    } else {
        let hi = t.far.map_or(hi, |f| hi.min(f.saturating_sub(approach)));
        (lo, hi.max(lo))
    }
}

/// Lane closeup-cal (`STREHL_SWEEP_EXTEND`): the survey still in focus at a
/// lens end the pass's sweep reached with its kept range (`cut`, the pass's
/// `lens_cut`), on every side it reaches. "Search further" past that end
/// cannot help, so Use sets the marks to it ([`startable`]: a starting mark
/// is held inside by the approach). An end met in this pass is said as
/// certain (the subject is cut off); an end the host only has on record may
/// be a stall short of the real one, so the line keeps the advice to move
/// the lens past it and calibrate again (review F2). `None` when a side it
/// reaches is not such an end (the subject may go on: the line before).
pub(crate) fn lens_end_line(
    r: &InFocus,
    s: &Snapshot,
    range: &str,
    cut: (Option<super::sweep::LensEnd>, Option<super::sweep::LensEnd>),
) -> Option<guide::Line> {
    let reach = super::sweep::end_reach();
    // The survey's first frame stands an approach inside the near end.
    let approach = s
        .host
        .plan
        .as_ref()
        .map_or(super::sweep::APPROACH, |p| p.approach);
    let low = r.reaches_first.then_some(
        cut.0
            .filter(|e| r.first - f64::from(e.at) <= reach + f64::from(approach)),
    );
    let high = r
        .reaches_last
        .then_some(cut.1.filter(|e| f64::from(e.at) - r.last <= reach));
    // Every side it reaches must be such an end.
    if low.is_some_and(|v| v.is_none()) || high.is_some_and(|v| v.is_none()) {
        return None;
    }
    let (low, high) = (low.flatten(), high.flatten());
    let lo = low.map(|e| e.at).or(r.start)?;
    let hi = high.map(|e| e.at).or(r.end)?;
    let (lo, hi) = startable(lo, hi, s);
    let ends: Vec<String> = [low, high]
        .into_iter()
        .flatten()
        .map(|e| style::focus_units(e.at))
        .collect();
    let ends = ends.join(" and ");
    let met = [low, high].into_iter().flatten().all(|e| e.met);
    let held = low.is_some_and(|e| lo != e.at) || high.is_some_and(|e| hi != e.at);
    let (start, end) = s.host.plan_bounds();
    let same = s.host.bounds_set() && start.min(end) == lo && start.max(end) == hi;
    let mut text = if met {
        format!(
            "{range}. Still in focus at the lens's end of travel, {ends}, met in this calibration: the lens cannot focus past it, so the stack ends there and the subject is cut off."
        )
    } else {
        format!(
            "{range}. Still in focus at the lens's recorded end, {ends}: the plan stops there. If the lens can focus further, move it past that end and calibrate again."
        )
    };
    if held {
        text.push_str(&format!(
            " The starting mark is held {approach} units inside it, where the lens can approach from."
        ));
    }
    Some(guide::Line {
        text,
        tone: Tone::Warn,
        action: (!same).then_some(("Use", PlanIntent::UseSubjectBounds(lo, hi))),
    })
}

/// The Depth step's line from the calibration (spec 6.4): whether the marks
/// fit the in-focus range, what they spend outside it, or that the subject
/// goes on past the survey.
fn in_focus_line(inputs: &PlanInputs<'_>) -> Option<guide::Line> {
    let r = in_focus(&inputs.calibration.result)?;
    let s = inputs.s;
    let range = format!(
        "In focus from {} to {}",
        style::focus_units(r.first.round() as u16),
        style::focus_units(r.last.round() as u16)
    );
    if (r.reaches_first || r.reaches_last)
        && super::sweep::extend_on()
        && let Some(line) = lens_end_line(&r, s, &range, inputs.pass.lens_cut)
    {
        return Some(line);
    }
    if r.reaches_first || r.reaches_last {
        let at = if r.reaches_last { r.last } else { r.first };
        let which = if r.reaches_last { "last" } else { "first" };
        return Some(guide::Line {
            text: format!(
                "{range}. Still in focus at the survey's {which} frame, {}: the subject may go on.",
                style::focus_units(at.round() as u16)
            ),
            tone: Tone::Warn,
            // A new pass whose window lies past that end (spec 6.4).
            action: Some((
                "Search further",
                PlanIntent::SearchFurther(if r.reaches_last {
                    (at + 2500.0).min(65535.0) as u16
                } else {
                    (at - 2500.0).max(0.0) as u16
                }),
            )),
        });
    }
    let (lo, hi) = (r.start?, r.end?);
    let (start, end) = s.host.plan_bounds();
    let (mlo, mhi) = (start.min(end), start.max(end));
    let same = s.host.bounds_set() && mlo == lo && mhi == hi;
    let use_it = (!same).then_some(("Use", PlanIntent::UseSubjectBounds(lo, hi)));
    if !s.host.bounds_set() {
        return Some(guide::Line {
            text: format!(
                "{range}: {} to {} with its margin.",
                style::focus_units(lo),
                style::focus_units(hi)
            ),
            tone: Tone::Note,
            action: use_it,
        });
    }
    // The marks must hold the range itself; its margin (half a sharp depth
    // or half the survey's spacing) is offered, not required.
    let (first, last) = (r.first.round() as u16, r.last.round() as u16);
    // Lane step-offer: the measured step in use moved the marks out so the
    // subject's ends are seen in focus at it; that room is not waste.
    if let Some(v) = inputs
        .pass
        .step_offer
        .view
        .as_ref()
        .filter(|v| v.state == super::step_offer::State::InUse && v.ends == (mlo, mhi))
        && mlo <= first
        && mhi >= last
    {
        return Some(guide::Line {
            text: format!(
                "{range} \u{b7} the marks fit it, with room past each end for step {}.",
                v.step
            ),
            tone: Tone::Good,
            action: None,
        });
    }
    if mlo > first || mhi < last {
        return Some(guide::Line {
            text: format!(
                "{range}: the marks leave part of it out ({} to {} holds it, with its margin).",
                style::focus_units(lo),
                style::focus_units(hi)
            ),
            tone: Tone::Warn,
            action: use_it,
        });
    }
    let step = inputs.step.max(1);
    let marked = plane_count(mlo, mhi, step);
    let needed = plane_count(lo, hi, step);
    if marked <= needed + 1 {
        return Some(guide::Line {
            text: format!("{range} \u{b7} the marks fit it."),
            tone: Tone::Good,
            action: None,
        });
    }
    let seconds = stack_seconds(s, marked, inputs.settle_ms)
        .zip(stack_seconds(s, needed, inputs.settle_ms))
        .map(|(a, b)| a - b);
    Some(guide::Line {
        text: format!(
            "{range}: {} planes outside {} to {} hold nothing in focus{}.",
            marked - needed,
            style::focus_units(lo),
            style::focus_units(hi),
            seconds
                .map(|t| format!(", {}", style::minutes(t)))
                .unwrap_or_default()
        ),
        tone: Tone::Note,
        action: use_it,
    })
}

fn subject_bounds_line(inputs: &PlanInputs<'_>) -> Option<guide::Line> {
    let s = inputs.s;
    let (lo, hi) = subject_bounds(inputs)?;
    let planes = plane_count(lo, hi, inputs.step.max(1));
    let marked = marked_planes(s, inputs.step);
    let (start, end) = s.host.plan_bounds();
    let same = s.host.bounds_set() && start.min(end) == lo && start.max(end) == hi;
    let saved = marked.filter(|m| *m > planes).map(|m| {
        let seconds = stack_seconds(s, m, inputs.settle_ms)
            .zip(stack_seconds(s, planes, inputs.settle_ms))
            .map(|(a, b)| a - b)
            .unwrap_or(0.0);
        format!(
            "; {} fewer planes than the marks, {} less",
            m - planes,
            style::minutes(seconds)
        )
    });
    Some(guide::Line {
        text: format!(
            "The subject is sharp from {} to {}: {planes} planes at this step{}.",
            style::focus_units(lo),
            style::focus_units(hi),
            saved.unwrap_or_default()
        ),
        tone: Tone::Note,
        action: (!same).then_some(("Use the subject's", PlanIntent::UseSubjectBounds(lo, hi))),
    })
}

/// The shutter `stops` stops shorter than `shutter`, from the camera's list.
pub(crate) fn shorter_shutter(options: &[u64], shutter: u64, stops: f64) -> Option<u64> {
    let want = strehl_capture::timing::shutter_seconds(shutter)? / 2f64.powf(stops);
    options
        .iter()
        .copied()
        .filter_map(|c| strehl_capture::timing::shutter_seconds(c).map(|t| (c, t)))
        .min_by(|a, b| (a.1 / want).ln().abs().total_cmp(&(b.1 / want).ln().abs()))
        .map(|(c, _)| c)
}

/// Plan X2: the three choices from the calibration's survey (`strehl
/// survey`'s `advice`), each with what it gives; the suggested one first.
fn advice_rows(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    e: &crate::capture_client::host::Exposure,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let survey = &inputs.calibration.result["survey"];
    let advice = &survey["advice"];
    if !advice.is_object() {
        return;
    }
    let label = |code: Option<u64>| code.map(style::shutter_label).unwrap_or_else(|| "—".into());
    let census = survey["census"]["top"].as_f64();
    // Survey N15: a ladder the survey measured to help (two or more
    // highlight shutters) is offered, and suggested in the highlight pass's
    // place.
    let ladder = super::measure::ladder_codes(advice);
    let laddered = ladder.len() >= 2 && s_highlight_ladder(inputs);
    let suggested = match advice["suggested"].as_str().unwrap_or("") {
        "highlight_pass" if laddered => "ladder",
        other => other,
    };
    let mut rows = vec![
        (
            "highlight_pass",
            "Highlight pass",
            format!(
                "{} with groups at {}: the body exposed fully, the glints held{}",
                label(advice["highlight_pass"]["base_code"].as_u64()),
                label(advice["highlight_pass"]["short_code"].as_u64()),
                census
                    .map(|c| format!(" (they reach {c:.1}x the survey's full scale)"))
                    .unwrap_or_default()
            ),
            advice["highlight_pass"]["base_code"].as_u64(),
            advice["highlight_pass"]["short_code"].as_u64(),
            Vec::new(),
            2u16,
        ),
        (
            "protect",
            "Protect highlights",
            format!(
                "{} for everything: no glint pins, the body gets less light",
                label(advice["protect"]["code"].as_u64())
            ),
            advice["protect"]["code"].as_u64(),
            None,
            Vec::new(),
            2,
        ),
        (
            "accept",
            "Accept specks",
            format!(
                "{}: the body exposed fully, about {:.0} sites a plane pin",
                label(advice["accept"]["code"].as_u64()),
                advice["accept"]["pinned_sites_per_plane"]
                    .as_f64()
                    .unwrap_or(0.0)
            ),
            advice["accept"]["code"].as_u64(),
            None,
            Vec::new(),
            2,
        ),
    ];
    if laddered {
        let l = &advice["ladder"];
        let n = |k: &str| l[k].as_f64().unwrap_or(0.0);
        rows.insert(
            0,
            (
                "ladder",
                "Exposure ladder",
                format!(
                    "{} with groups at {}: the highlights just over the clip read from the \
                     longer group, median signal-to-noise {:.0} where one short group gives {:.0} \
                     (about {:.0} sites a plane under {:.0}, against {:.0})",
                    label(advice["highlight_pass"]["base_code"].as_u64()),
                    ladder
                        .iter()
                        .map(|&c| style::shutter_label(c))
                        .collect::<Vec<_>>()
                        .join(", "),
                    n("median_snr"),
                    n("median_snr_one"),
                    n("below_floor"),
                    n("floor"),
                    n("below_floor_one"),
                ),
                advice["highlight_pass"]["base_code"].as_u64(),
                Some(ladder[0]),
                ladder[1..].to_vec(),
                2,
            ),
        );
    }
    // C1: with the rule on, its row is the suggestion.
    let rule = match &inputs.pass.exposure_rule {
        Some(Ok(choice)) => Some(choice),
        _ => None,
    };
    let suggested = if rule.is_some() {
        "by_capture_time"
    } else {
        suggested
    };
    rows.sort_by_key(|r| r.0 != suggested);
    if advice["body_first"].is_object() || inputs.body_first.0 {
        rows.push(body_first_row(advice, e, inputs.body_first.1));
    }
    ui.add_space(4.0);
    style::text(ui, "From the calibration", 12.5, palette.ink2);
    // A ruled list: each choice's button in a column of its own, what it
    // does wrapped beside it (owner, 2026-11-24: the rows were ragged).
    const CHOICE: f32 = 124.0;
    for (key, name, text, shutter, highlight, rungs, every) in rows {
        let held = inputs.s.host.plan.as_ref().and_then(|p| p.highlight);
        let current = e.shutter == shutter
            && held.map(|h| h.shutter) == highlight
            && held.map_or(Vec::new(), |h| h.shutters().skip(1).collect::<Vec<_>>()) == rungs
            && (key != "body_first" || held.map(|h| h.every) == Some(every));
        ui.add_space(4.0);
        ui.with_layout(egui::Layout::left_to_right(egui::Align::Min), |ui| {
            ui.spacing_mut().item_spacing.x = 8.0;
            let r = ui
                .allocate_ui_with_layout(
                    egui::vec2(CHOICE, 22.0),
                    egui::Layout::left_to_right(egui::Align::Min),
                    |ui| {
                        ui.set_min_width(CHOICE);
                        style::button(
                            ui,
                            name,
                            if current {
                                ButtonKind::On
                            } else if key == suggested {
                                ButtonKind::Plain
                            } else {
                                ButtonKind::Quiet
                            },
                            22.0,
                            editable && shutter.is_some() && !current,
                            palette,
                        )
                    },
                )
                .inner;
            if r.clicked()
                && let Some(shutter) = shutter
            {
                out.push(PlanIntent::UseAdvice {
                    shutter,
                    highlight,
                    ladder: rungs.clone(),
                    every,
                });
            }
            let text = match (current, key == suggested) {
                (true, _) => format!("In use. {text}"),
                (false, true) => format!("Suggested. {text}"),
                _ => text,
            };
            ui.vertical(|ui| {
                ui.set_max_width(ui.available_width());
                ui.add(egui::Label::new(style::job(&text, 12.0, palette.ink2, 0.0)).wrap());
                if key == "ladder" {
                    ladder_histogram(ui, &advice["ladder"], palette);
                }
            });
        });
    }
    if let Some(choice) = rule {
        rule_row(
            ui,
            choice,
            e,
            rule_refusal(inputs.s, choice).is_none(),
            editable,
            palette,
            out,
        );
    }
    // Fix round 2026-12-09: the automatic path; the row above is by hand.
    ui.add_space(4.0);
    let on = inputs.body_first.0;
    if style::option(
        ui,
        on,
        "Body first when a calibration fills the exposure",
        Some("held by the stillness check"),
        editable,
        palette,
    ) {
        out.push(PlanIntent::SetBodyFirst(!on));
    }
}

/// C1 spec 8: the exposure rule's choice as one more ruled row: shutter,
/// ISO, the share of capture time collecting light, the stillness and
/// when it was measured, the groups expected to be rebuilt, and the next
/// best with its cost. Its button applies it (and holds it, as any row's).
/// Why the exposure rule's "By capture time" is not offered now, or `None`
/// when it is (lane ctl: the button and `use_exposure_rule` read this).
pub(crate) fn rule_refusal(s: &Snapshot, choice: &super::exposure_rule::Choice) -> Option<String> {
    if !(s.fresh() && s.host.editable && !s.pending) {
        return Some("The camera is not ready for a change".into());
    }
    let c = &choice.chosen;
    s.host
        .exposure
        .as_ref()
        .is_some_and(|e| e.shutter == Some(c.shutter) && e.iso == Some(c.iso))
        .then(|| "The rule's exposure is in use already".into())
}

fn rule_row(
    ui: &mut Ui,
    choice: &super::exposure_rule::Choice,
    e: &crate::capture_client::host::Exposure,
    offered: bool,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    const CHOICE: f32 = 124.0;
    let c = &choice.chosen;
    let current = e.shutter == Some(c.shutter) && e.iso == Some(c.iso);
    let now_ms = SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64);
    ui.add_space(4.0);
    ui.with_layout(egui::Layout::left_to_right(egui::Align::Min), |ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        let r = ui
            .allocate_ui_with_layout(
                egui::vec2(CHOICE, 22.0),
                egui::Layout::left_to_right(egui::Align::Min),
                |ui| {
                    ui.set_min_width(CHOICE);
                    style::button(
                        ui,
                        "By capture time",
                        if current {
                            ButtonKind::On
                        } else {
                            ButtonKind::Plain
                        },
                        22.0,
                        offered,
                        palette,
                    )
                },
            )
            .inner;
        if r.clicked() {
            out.push(choice.intent());
        }
        let text = format!(
            "{} {}",
            if current { "In use." } else { "Suggested." },
            choice.line(now_ms)
        );
        ui.vertical(|ui| {
            ui.set_max_width(ui.available_width());
            ui.add(egui::Label::new(style::job(&text, 12.0, palette.ink2, 0.0)).wrap());
            // Second rework, point 4: nothing measured holds here.
            if choice.measure_offer
                && style::link(ui, "Measure stillness", editable, palette)
                    .on_hover_text("Two four-shot groups at the busiest position, the plan's shutter and an eighth of it, read on this PC and deleted")
                    .clicked()
            {
                out.push(PlanIntent::MeasureStillness);
            }
        });
    });
}

/// One advice row's key, name, words, base, first highlight shutter, the
/// shorter ones and how often the groups are taken.
type AdviceRow = (
    &'static str,
    &'static str,
    String,
    Option<u64>,
    Option<u64>,
    Vec<u64>,
    u16,
);

/// Fix round 2026-12-09: the "Body first" row (by hand), held by the
/// stillness check; without room it says why and offers nothing.
fn body_first_row(
    advice: &serde_json::Value,
    e: &crate::capture_client::host::Exposure,
    longest: Option<Option<f64>>,
) -> AdviceRow {
    let b = &advice["body_first"];
    match super::measure::body_first_choice(advice, &e.shutter_options, longest) {
        Ok(c) => {
            let mut groups = vec![style::shutter_label(c.highlight)];
            groups.extend(c.ladder.iter().map(|&x| style::shutter_label(x)));
            let per = |k: &str| b[k].as_f64().unwrap_or(0.0);
            let mut text = format!(
                "{}, groups at {} on every plane: {:+.1} stops on the body; the {:.1} % it \
                 clips is read from the {} group, as now. {:.2} s a plane a shot, against {:.2} s.",
                style::shutter_label(c.shutter),
                groups.join(" and "),
                c.stops,
                100.0 * per("body_share"),
                style::shutter_label(c.highlight),
                per("seconds_per_plane"),
                per("suggested_seconds_per_plane"),
            );
            if c.stops + 0.05 < c.wanted_stops {
                text.push_str(&format!(
                    " Held by the stillness check to {:+.1} of {:+.1} stops; more light would \
                     give the rest.",
                    c.stops, c.wanted_stops
                ));
            }
            if c.unchecked {
                text.push_str(
                    " Check stillness first: at closest focus a 1 s group kept half the finest \
                     detail of a 1/4 s one.",
                );
            }
            (
                "body_first",
                "Body first",
                text,
                Some(c.shutter),
                Some(c.highlight),
                c.ladder,
                c.every,
            )
        }
        Err(why) => (
            "body_first",
            "Body first",
            format!("Not offered: {why}."),
            None,
            None,
            Vec::new(),
            1,
        ),
    }
}

/// Whether the host takes an exposure ladder (survey N13).
fn s_highlight_ladder(inputs: &PlanInputs<'_>) -> bool {
    inputs.s.host.capabilities.highlight_ladder
}

/// Survey N15: the highlight sites a plane by how far over the base's full
/// scale they lie (quarter stops, a ruled bar chart), and under it the
/// stretch each highlight group reads: the base's hand-over at the left,
/// each group from where the longer one reaches the ramp.
fn ladder_histogram(ui: &mut Ui, l: &serde_json::Value, palette: &CapturePalette) {
    let counts: Vec<f64> = l["histogram"]["counts"]
        .as_array()
        .map(|a| a.iter().filter_map(serde_json::Value::as_f64).collect())
        .unwrap_or_default();
    let (lo, step) = (
        l["histogram"]["lo_stops"].as_f64().unwrap_or(0.0),
        l["histogram"]["step_stops"].as_f64().unwrap_or(0.25),
    );
    let seconds: Vec<f64> = l["seconds"]
        .as_array()
        .map(|a| a.iter().filter_map(serde_json::Value::as_f64).collect())
        .unwrap_or_default();
    if counts.is_empty() || seconds.is_empty() {
        return;
    }
    let width = ui.available_width().clamp(120.0, 420.0);
    let (rect, response) = ui.allocate_exact_size(egui::vec2(width, 46.0), Sense::hover());
    let p = ui.painter_at(rect);
    let chart = egui::Rect::from_min_size(rect.min, egui::vec2(width, 34.0));
    p.rect_stroke(
        chart,
        0.0,
        egui::Stroke::new(1.0f32, palette.line2),
        egui::StrokeKind::Inside,
    );
    let top = counts.iter().copied().fold(1.0, f64::max).ln_1p();
    let bw = chart.width() / counts.len() as f32;
    for (i, &c) in counts.iter().enumerate() {
        if c <= 0.0 {
            continue;
        }
        let h = (c.ln_1p() / top) as f32 * (chart.height() - 2.0);
        let x = chart.left() + i as f32 * bw;
        p.rect_filled(
            egui::Rect::from_min_max(
                egui::pos2(x + 0.5, chart.bottom() - 1.0 - h),
                egui::pos2(x + bw - 0.5, chart.bottom() - 1.0),
            ),
            0.0,
            palette.ink2,
        );
    }
    // Each group reads from where the longer one (the base for the first)
    // reaches the ramp: base reading 0.75 * (base / longer) ... in stops
    // over the base's full scale, from the hand-over of the rung above.
    let base_s = l["base_s"].as_f64().unwrap_or(0.0);
    let span = (counts.len() as f64) * step;
    let x_of =
        |stops: f64| chart.left() + (((stops - lo) / span) as f32).clamp(0.0, 1.0) * chart.width();
    let band_y = chart.bottom() + 3.0;
    let mut from = lo;
    for (i, &t) in seconds.iter().enumerate() {
        // The stretch this group reads up to: where it reaches the ramp.
        let to = if i + 1 < seconds.len() && base_s > 0.0 {
            (0.75 * base_s / t).log2()
        } else {
            lo + span
        };
        let shade = if i % 2 == 0 {
            palette.accent
        } else {
            palette.ink3
        };
        p.rect_filled(
            egui::Rect::from_min_max(
                egui::pos2(x_of(from), band_y),
                egui::pos2(x_of(to).max(x_of(from) + 1.0), band_y + 6.0),
            ),
            0.0,
            shade,
        );
        from = to;
    }
    response.on_hover_text(format!(
        "Highlight sites a plane by how far over the base exposure's full scale they lie, a \
         bar a quarter stop (heights on a log scale). The band under it: the stretch each \
         highlight group reads ({}), longest at the left.",
        seconds
            .iter()
            .map(|s| format!("{s:.4} s"))
            .collect::<Vec<_>>()
            .join(", ")
    ));
}

/// The highlight groups' row (plan X3): off, every plane or every second,
/// their shutter, and what they cost.
fn highlight_row(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    e: &crate::capture_client::host::Exposure,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let s = inputs.s;
    let current = s.host.plan.as_ref().and_then(|p| p.highlight);
    ui.add_space(4.0);
    let base = e.shutter.unwrap_or(0);
    let default = current
        .map(|h| h.shutter)
        .or_else(|| shorter_shutter(&e.shutter_options, base, 4.0));
    // The label with the groups' shutter at its right, then the density on
    // a row of its own that wraps: the row fits the column at any width
    // (owner, 2026-11-24: rows ran past the pane and widened the boxes
    // below them).
    ui.horizontal(|ui| {
        style::text(ui, "Highlight groups", 12.5, palette.ink2);
        if let Some(h) = current {
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if let Some(code) = picker(
                    ui,
                    "capture-highlight-shutter",
                    86.0,
                    &style::shutter_label(h.shutter),
                    &e.shutter_options,
                    Some(h.shutter),
                    style::shutter_label,
                    editable,
                    palette,
                ) {
                    out.push(PlanIntent::SetHighlight(Some((h.every, code))));
                }
            });
        }
    });
    ui.add_space(4.0);
    ui.horizontal_wrapped(|ui| {
        ui.spacing_mut().item_spacing = egui::vec2(4.0, 4.0);
        for (label, every) in [
            ("Off", None),
            ("Every plane", Some(1u16)),
            ("Every 2nd", Some(2)),
        ] {
            let on = current.map(|h| h.every) == every;
            if style::button(
                ui,
                label,
                if on {
                    ButtonKind::On
                } else {
                    ButtonKind::Quiet
                },
                22.0,
                editable && (every.is_none() || default.is_some()),
                palette,
            )
            .clicked()
                && !on
            {
                out.push(PlanIntent::SetHighlight(every.zip(default)));
            }
        }
    });
    if let Some(h) = current
        && s.host.capabilities.highlight_ladder
    {
        ladder_row(ui, &h, e, editable, palette, out);
    }
    if let Some(h) = current {
        let planes = marked_planes(s, inputs.step);
        let shutters: Vec<u64> = h.shutters().collect();
        // Every group of the ladder, each at its own shutter.
        let group: Option<f64> = shutters
            .iter()
            .map(|&t| {
                strehl_capture::timing::highlight_group(t, u64::from(h.shots))
                    .map(|d| d.as_secs_f64())
            })
            .sum();
        let base = e.shutter.and_then(strehl_capture::timing::shutter_seconds);
        let stops = |t: u64| {
            base.zip(strehl_capture::timing::shutter_seconds(t))
                .map(|(b, t)| (b / t).log2())
        };
        let labels: Vec<String> = shutters
            .iter()
            .map(|&t| {
                format!(
                    "{}{}",
                    style::shutter_label(t),
                    stops(t)
                        .map(|x| format!(" ({x:.1} stops shorter)"))
                        .unwrap_or_default()
                )
            })
            .collect();
        let mut parts = vec![if shutters.len() == 1 {
            format!(
                "A {}-shot group at {} after the base group",
                h.shots, labels[0]
            )
        } else {
            format!(
                "{} {}-shot groups after the base group, at {}",
                shutters.len(),
                h.shots,
                labels.join(", ")
            )
        }];
        if let (Some(planes), Some(group)) = (planes, group) {
            let n = highlight_planes(planes, &h);
            parts.push(format!(
                "{n} of {planes} planes, +{}",
                style::minutes(group * n as f64)
            ));
        }
        note(ui, &(parts.join(" · ") + "."), palette);
    }
}

/// Survey N13: the highlight groups' ladder: one shutter, or one or two
/// shorter groups after the first, each with its shutter.
fn ladder_row(
    ui: &mut Ui,
    h: &strehl_capture::model::Highlight,
    e: &crate::capture_client::host::Exposure,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let rungs: Vec<u64> = h.shutters().skip(1).collect();
    // A rung two stops under the one before, from the camera's list.
    let next = |above: u64| shorter_shutter(&e.shutter_options, above, 2.0);
    ui.add_space(4.0);
    ui.horizontal_wrapped(|ui| {
        ui.spacing_mut().item_spacing = egui::vec2(4.0, 4.0);
        style::text(ui, "Ladder", 12.5, palette.ink2);
        for (label, n) in [("One shutter", 0usize), ("Two", 1), ("Three", 2)] {
            let on = rungs.len() == n;
            // The rungs for `n`: those kept, then each two stops shorter.
            let mut want: Vec<u64> = rungs.iter().copied().take(n).collect();
            while want.len() < n {
                let above = want.last().copied().unwrap_or(h.shutter);
                match next(above).filter(|&c| c != above) {
                    Some(c) => want.push(c),
                    None => break,
                }
            }
            let possible = want.len() == n;
            if style::button(
                ui,
                label,
                if on {
                    ButtonKind::On
                } else {
                    ButtonKind::Quiet
                },
                22.0,
                editable && possible,
                palette,
            )
            .on_hover_text(
                "Highlight groups at more than one shutter in the same visit, each shorter \
                 than the one before. The render fuses them shortest into longest, so a glint \
                 just over the base exposure's clip is read from the longer group, with more \
                 light, and only the brightest from the shortest.",
            )
            .clicked()
                && !on
            {
                out.push(PlanIntent::SetLadder(want));
            }
        }
    });
    ui.add_space(4.0);
    ui.horizontal_wrapped(|ui| {
        ui.spacing_mut().item_spacing = egui::vec2(4.0, 4.0);
        style::text(ui, "Still clipped", 12.5, palette.ink2);
        for (label, on) in [("Shorter group", true), ("Leave", false)] {
            let current = h.react == on;
            if style::button(
                ui,
                label,
                if current {
                    ButtonKind::On
                } else {
                    ButtonKind::Quiet
                },
                22.0,
                editable,
                palette,
            )
            .on_hover_text(
                "With error correction on, the PC checks each plane's shortest highlight \
                 group as it arrives. Where it still has a glint at the pin (64 sites or \
                 more), the camera goes back to that plane between the next planes and takes \
                 one more group two stops shorter, as a retake is taken (about 10 s). The \
                 render fuses it as the ladder's shortest group.",
            )
            .clicked()
                && !current
            {
                out.push(PlanIntent::SetReact(on));
            }
        }
    });
    for (i, &code) in rungs.iter().enumerate() {
        let above = if i == 0 { h.shutter } else { rungs[i - 1] };
        let above_s = strehl_capture::timing::shutter_seconds(above);
        // Only shutters shorter than the rung above.
        let options: Vec<u64> = e
            .shutter_options
            .iter()
            .copied()
            .filter(|&c| {
                strehl_capture::timing::shutter_seconds(c)
                    .zip(above_s)
                    .is_some_and(|(t, a)| t < a)
            })
            .collect();
        ui.horizontal(|ui| {
            style::text(
                ui,
                if i == 0 { "Then" } else { "And then" },
                12.0,
                palette.ink2,
            );
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if let Some(pick) = picker(
                    ui,
                    if i == 0 {
                        "capture-highlight-shorter"
                    } else {
                        "capture-highlight-shortest"
                    },
                    86.0,
                    &style::shutter_label(code),
                    &options,
                    Some(code),
                    style::shutter_label,
                    editable,
                    palette,
                ) {
                    let mut want = rungs.clone();
                    want[i] = pick;
                    // A later rung no longer shorter is dropped.
                    let secs = |c: u64| strehl_capture::timing::shutter_seconds(c).unwrap_or(0.0);
                    if want.len() == 2 && secs(want[1]) >= secs(want[0]) {
                        want.truncate(1);
                    }
                    out.push(PlanIntent::SetLadder(want));
                }
            });
        });
    }
}

/// The planes of the marked range at `step`, once both bounds are set.
pub(crate) fn marked_planes(s: &Snapshot, step: u16) -> Option<usize> {
    s.host.bounds_set().then(|| {
        let (start, end) = s.host.plan_bounds();
        plane_count(start, end, step.max(1))
    })
}

/// The aperture picker's hover: what the measurement says and what a change
/// does (V1).
pub(crate) const APERTURE_HOVER: &str = "The aperture. With this lens f/8 gives the finest detail: 6 to 42 % more than f/5.6 on the green scarab and 28 % more on the butterfly; f/11 is no sharper and needs twice the light. Calibrate sets f/8 and compares f/5.6 and f/11 on the subject (17 single RAWs each, deleted after), and keeps f/8 unless another is sharper beyond the error. An aperture chosen here is kept: calibration measures at it. A new aperture moves the shutter and the highlight groups' shutters to keep the exposure; best focus moves too (about two planes from f/5.6 to f/8), so calibrate again after a change.";

/// A picker field: the value with a chevron; a click lists `options`, with
/// `current` marked.
#[allow(clippy::too_many_arguments)]
fn picker(
    ui: &mut Ui,
    id: &str,
    width: f32,
    value: &str,
    options: &[u64],
    current: Option<u64>,
    label: fn(u64) -> String,
    enabled: bool,
    palette: &CapturePalette,
) -> Option<u64> {
    picker_with_hover(
        ui, id, width, value, options, current, label, enabled, palette, None,
    )
}

/// The picker list's row height and its longest list before it scrolls.
const PICKER_ROW: f32 = 24.0;
const PICKER_MAX_HEIGHT: f32 = 264.0;

/// [`picker`] with a hover text.
///
/// The list is at least the field's width and never wraps a value: a list
/// long enough to scroll was laid out in egui's sizing pass at no width, so
/// every value broke after each character ("f/ 5. 6"; owner, 2026-12-07:
/// "the dropdown looked broken though (smooshed width-wise)").
#[allow(clippy::too_many_arguments)]
fn picker_with_hover(
    ui: &mut Ui,
    id: &str,
    width: f32,
    value: &str,
    options: &[u64],
    current: Option<u64>,
    label: fn(u64) -> String,
    enabled: bool,
    palette: &CapturePalette,
    hover: Option<&str>,
) -> Option<u64> {
    let sense = if enabled && !options.is_empty() {
        Sense::click()
    } else {
        Sense::hover()
    };
    let mut r = style::field(ui, width, None, value, true, sense, palette);
    if let Some(text) = hover {
        r = r.on_hover_text(text);
    }
    let popup_id = egui::Id::new(id);
    // The list scrolls to the current value once each time it opens.
    let placed_id = popup_id.with("placed");
    let mut chosen = None;
    let shown = egui::Popup::menu(&r).id(popup_id).width(width).show(|ui| {
        let inner = (width - ui.style().spacing.menu_margin.sum().x).max(0.0);
        ui.set_min_width(inner);
        ui.style_mut().wrap_mode = Some(egui::TextWrapMode::Extend);
        let placed = ui.data(|d| d.get_temp::<bool>(placed_id).unwrap_or(false));
        egui::ScrollArea::vertical()
            .max_height(PICKER_MAX_HEIGHT)
            .auto_shrink([false, true])
            .show(ui, |ui| {
                ui.spacing_mut().item_spacing.y = 0.0;
                for &code in options {
                    let on = current == Some(code);
                    let row = picker_row(ui, &label(code), on, palette);
                    if on && !placed {
                        row.scroll_to_me(Some(egui::Align::Center));
                    }
                    if row.clicked() {
                        chosen = Some(code);
                    }
                }
            });
        if !placed {
            ui.data_mut(|d| d.insert_temp(placed_id, true));
        }
    });
    if shown.is_none() {
        ui.data_mut(|d| d.remove::<bool>(placed_id));
    }
    chosen
}

/// One value of a picker's list: square, the field's type, the current
/// value in the accent with a rule at its left.
fn picker_row(ui: &mut Ui, text: &str, on: bool, palette: &CapturePalette) -> egui::Response {
    let (rect, response) =
        ui.allocate_exact_size(egui::vec2(ui.available_width(), PICKER_ROW), Sense::click());
    let p = ui.painter();
    if response.hovered() {
        p.rect_filled(rect, 0.0, palette.control);
    }
    if on {
        p.rect_filled(
            Rect::from_min_size(rect.min, egui::vec2(2.0, rect.height())),
            0.0,
            palette.accent,
        );
    }
    style::paint_job(
        p,
        rect.left_center() + egui::vec2(9.0, 0.0),
        Align2::LEFT_CENTER,
        style::job(
            text,
            13.0,
            if on { palette.accent } else { palette.ink },
            0.2,
        ),
    );
    response.on_hover_cursor(egui::CursorIcon::PointingHand)
}

fn depth_step(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    rows: &[StepRow],
    custom: &mut String,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let s = inputs.s;
    let host = &s.host;
    let ready = host.bounds_set()
        && !has(
            inputs.blockers,
            &[Check::StartMark, Check::EndMark, Check::Plan, Check::Edits],
        );
    let editable = s.fresh() && host.editable && !s.pending;
    let calibrating = !matches!(inputs.calibration.stage, "idle" | "done" | "failed");
    step(ui, 3, ready, palette, |ui| {
        // The survey-only step calibration is the pass's now (spec 3); one
        // running (from `calibrate_step`) can still be stopped here.
        title(ui, "Depth", palette, |ui| {
            if calibrating
                && inputs.pass.stage == "idle"
                && style::button(ui, "Stop waiting", ButtonKind::Quiet, 22.0, true, palette)
                    .clicked()
            {
                out.push(PlanIntent::StopCalibration);
            }
        });
        ui.add_space(5.0);
        let w = (ui.available_width() - 8.0) / 2.0;
        let (start, end) = host.plan_bounds();
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 8.0;
            let shown = |set: bool, p: u16| {
                if set {
                    style::focus_units(p)
                } else {
                    "—".into()
                }
            };
            style::field(
                ui,
                w,
                Some("Start"),
                &shown(host.start_set, start),
                false,
                Sense::hover(),
                palette,
            );
            style::field(
                ui,
                w,
                Some("End"),
                &shown(host.end_set, end),
                false,
                Sense::hover(),
                palette,
            );
        });
        if let Some((lo, hi)) = inputs.pass.values.bounds {
            let now = (start.min(end), start.max(end));
            value_marker(
                ui,
                host.bounds_set() && (now == (lo, hi) || marks_fit(inputs)),
                inputs.pass.held.bounds,
                inputs.pass.stale.is_some(),
                &format!(
                    "{} \u{2013} {}",
                    style::focus_units(lo),
                    style::focus_units(hi)
                ),
                "bounds",
                editable,
                palette,
                out,
            );
        }
        ui.add_space(4.0);
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 8.0;
            if style::button(
                ui,
                "Mark start here",
                ButtonKind::Plain,
                22.0,
                editable,
                palette,
            )
            .clicked()
            {
                out.push(PlanIntent::MarkStart);
            }
            if style::button(
                ui,
                "Mark end here",
                ButtonKind::Plain,
                22.0,
                editable,
                palette,
            )
            .clicked()
            {
                out.push(PlanIntent::MarkEnd);
            }
            if host.bounds_set() {
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    style::text(
                        ui,
                        &format!("{} units", start.abs_diff(end)),
                        12.5,
                        palette.ink3,
                    );
                });
            }
        });
        // The host's bounds survey (its half-height rule) speaks only when
        // the calibration has not measured the range (spec 5.2).
        if in_focus(&inputs.calibration.result).is_none()
            && let Some(line) = guide::bounds_line(s, inputs.step, inputs.settle_ms)
        {
            ui.add_space(2.0);
            guidance(ui, Some(&line), None, editable, palette, out);
        }
        // The calibration's in-focus range (spec 5.2) when it has one; else
        // plan S4's bounds from the live view's depth, offered, never applied.
        if let Some(line) = in_focus_line(inputs).or_else(|| subject_bounds_line(inputs)) {
            ui.add_space(2.0);
            guidance(ui, Some(&line), None, editable, palette, out);
        }
        ui.add_space(6.0);
        if !rows.is_empty() {
            let width = inputs.calibration.result["width"].as_f64();
            let typed = parse_step(custom);
            let custom_row = typed
                .as_ref()
                .ok()
                .map(|&v| step_row(s, v, inputs.step, inputs.settle_ms, width));
            if let Some(step) = step_table(ui, rows, custom_row.as_ref(), custom, editable, palette)
            {
                out.push(PlanIntent::SetStep(step));
            }
            if let Some(cal) = inputs.pass.values.step {
                value_marker(
                    ui,
                    inputs.step == cal,
                    inputs.pass.held.step,
                    inputs.pass.stale.is_some(),
                    &format!("step {cal}"),
                    "step",
                    editable,
                    palette,
                    out,
                );
            }
            // Lane step-offer: the measured step, offered (option on).
            if let Some(v) = &inputs.pass.step_offer.view {
                step_offer_row(ui, v, editable, palette, out);
            }
            match (&typed, custom_row.as_ref()) {
                (Ok(v), Some(row)) if !row.current => {
                    ui.horizontal(|ui| {
                        if style::link(ui, &format!("Use step {v}"), editable, palette).clicked() {
                            out.push(PlanIntent::SetStep(*v));
                        }
                        style::text(ui, "or press Enter", 11.5, palette.ink3);
                    });
                }
                (Err(e), _) if !e.is_empty() => {
                    style::text(ui, e, 11.5, palette.warn);
                }
                _ => {}
            }
            ui.add_space(4.0);
            overlap_diagram(ui, inputs, palette);
            ui.add_space(4.0);
            let line = guide::Line {
                text: guide::step_line(rows, &inputs.calibration),
                tone: Tone::Note,
                action: None,
            };
            guidance(
                ui,
                Some(&line),
                Some(GuideTab::Step),
                editable,
                palette,
                out,
            );
        }
        ui.add_space(6.0);
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 8.0;
            let four = host.shots_per_plane == Some(4);
            if style::toggle(ui, four, editable && host.offers_four_shot(), palette).clicked() {
                out.push(PlanIntent::SetFourShot(!four));
            }
            style::text(ui, "4-shot pixel shift", 13.0, palette.ink);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.spacing_mut().item_spacing.x = 8.0;
                let r = style::field(
                    ui,
                    74.0,
                    None,
                    &format!("{} ms", inputs.settle_ms),
                    true,
                    if editable {
                        Sense::click()
                    } else {
                        Sense::hover()
                    },
                    palette,
                );
                egui::Popup::menu(&r)
                    .id(egui::Id::new("capture-settle"))
                    .width(300.0)
                    .align(egui::RectAlign::BOTTOM_END)
                    .show(|ui| {
                        if let Some(ms) = settle_menu(ui, inputs, palette) {
                            out.push(PlanIntent::SetSettle(ms));
                        }
                    });
                style::text(ui, "Settle", 13.0, palette.ink3);
            });
        });
        // Lane step-offer: the option, beside the step's other settings.
        let offer = inputs.pass.step_offer.on;
        if style::option(
            ui,
            offer,
            "Offer the measured step after a calibration",
            Some("never applied by itself"),
            true,
            palette,
        ) {
            out.push(PlanIntent::SetStepOffer(!offer));
        }
    });
}

/// Lane step-offer: the measured step, ruled above and below like the
/// review card: a caps heading, the line at the column's width, then Use
/// step N and Keep mine. In use: the heading and one line, no actions.
fn step_offer_row(
    ui: &mut Ui,
    v: &super::step_offer::View,
    editable: bool,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let in_use = v.state == super::step_offer::State::InUse;
    let (left, right) = (ui.max_rect().left(), ui.max_rect().right());
    ui.add_space(6.0);
    let top = ui.cursor().top();
    ui.add_space(6.0);
    style::caps(
        ui,
        if in_use {
            "Measured step · in use"
        } else {
            "Measured step · offered"
        },
        palette,
    );
    ui.add_space(3.0);
    let mut job = style::job(
        &v.line,
        12.0,
        if in_use { palette.ink2 } else { palette.ink },
        0.0,
    );
    job.wrap.max_width = ui.available_width();
    ui.label(job);
    if !in_use {
        ui.add_space(5.0);
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 12.0;
            if style::button(ui, &v.use_label, ButtonKind::Plain, 22.0, editable, palette)
                .on_hover_text(
                    "Set this step, move Start and End out as the line says; the step is then yours",
                )
                .clicked()
            {
                out.push(PlanIntent::UseStepOffer);
            }
            if style::link(ui, &v.keep, true, palette)
                .on_hover_text(
                    "Keep the step, Start and End as they are; the next calibration offers again",
                )
                .clicked()
            {
                out.push(PlanIntent::KeepStepOffer);
            }
        });
    }
    ui.add_space(6.0);
    let bottom = ui.cursor().top();
    for y in [top + 0.5, bottom - 0.5] {
        style::hairline(
            ui.painter(),
            egui::pos2(left, y),
            egui::pos2(right, y),
            palette.line2,
        );
    }
}

/// The settle choices with what each costs and what the rig measured.
fn settle_menu(ui: &mut Ui, inputs: &PlanInputs<'_>, palette: &CapturePalette) -> Option<u32> {
    ui.set_width(300.0);
    let rows = guide::settle_rows(
        inputs.s,
        marked_planes(inputs.s, inputs.step),
        inputs.settle_ms,
    );
    let cols = [
        guide::Col {
            head: "Settle",
            left: true,
        },
        guide::Col {
            head: "A plane",
            left: false,
        },
        guide::Col {
            head: "Stack",
            left: false,
        },
        guide::Col {
            head: "Passed",
            left: false,
        },
    ];
    let table: Vec<guide::Row> = rows
        .iter()
        .map(|r| guide::Row {
            cells: vec![
                format!("{} ms", r.ms),
                r.plane.map_or("—".into(), |p| format!("{p:.1} s")),
                r.stack.map_or("—".into(), style::minutes),
                r.still.unwrap_or("—").into(),
            ],
            current: r.current,
            ..Default::default()
        })
        .collect();
    let chosen = guide::ruled_table(ui, "settle-menu", &cols, &table, true, palette);
    let mut job = style::job(
        "Up to 500 ms is free: the lens moves while the last RAW is fetched. The plane after the approach always settles 2 s. Passed: groups the checker accepted in a still room (measured; † before that rule).",
        11.0,
        palette.ink3,
        0.0,
    );
    job.wrap.max_width = ui.available_width();
    ui.label(job);
    if chosen.is_some() {
        ui.close();
    }
    chosen.map(|i| rows[i].ms)
}

/// The step table; a click on a row chooses its step. Its last row takes a
/// typed step and shows what it would give; Enter there chooses it.
fn step_table(
    ui: &mut Ui,
    rows: &[StepRow],
    custom: Option<&StepRow>,
    custom_text: &mut String,
    editable: bool,
    palette: &CapturePalette,
) -> Option<u16> {
    let width = ui.available_width();
    let cols = [0.0, 0.36, 0.56, 0.78, 1.0];
    let row_h = 25.0;
    let (rect, _) = ui.allocate_exact_size(
        egui::vec2(width, 18.0 + row_h * (rows.len() + 1) as f32),
        Sense::hover(),
    );
    let p = ui.painter();
    let x = |f: f32| rect.left() + f * width;
    for (i, head) in ["Step", "Overlap", "Planes", "Time", "Disk"]
        .into_iter()
        .enumerate()
    {
        let (pos, anchor) = if i == 0 {
            (egui::pos2(x(0.0), rect.top() + 3.0), Align2::LEFT_TOP)
        } else {
            (egui::pos2(x(cols[i]), rect.top() + 3.0), Align2::RIGHT_TOP)
        };
        style::paint_job(p, pos, anchor, style::caps_job(head, 9.5, palette.ink3));
    }
    let mut chosen = None;
    let paint_cells = |p: &egui::Painter, r: Rect, row: &StepRow, step_cell: bool| {
        let color = if row.risk {
            palette.warn
        } else if row.current {
            palette.ink
        } else {
            palette.ink2
        };
        let tracking = if row.current { 0.25 } else { 0.0 };
        let cell = |text: &str, f: f32, left: bool| {
            let inset = if row.current { 6.0 } else { 0.0 };
            let (pos, anchor) = if left {
                (egui::pos2(x(f) + inset, r.center().y), Align2::LEFT_CENTER)
            } else {
                (
                    egui::pos2(x(f) - if f >= 1.0 { inset } else { 0.0 }, r.center().y),
                    Align2::RIGHT_CENTER,
                )
            };
            style::paint_job(p, pos, anchor, style::job(text, 12.0, color, tracking))
        };
        if step_cell {
            cell(&row.step.to_string(), 0.0, true);
        }
        let overlap = row
            .overlap
            .map_or("—".into(), |o| format!("{:.0}×", o.floor().max(0.0)));
        let ov = cell(
            &overlap,
            cols[1] - if row.risk { 0.035 } else { 0.0 },
            false,
        );
        if row.risk {
            style::mark(
                p,
                egui::pos2(ov.right() + 7.0, r.center().y),
                Mark::Warn,
                7.0,
                palette,
            );
        }
        cell(&row.planes.to_string(), cols[2], false);
        cell(
            &row.seconds.map_or("—".into(), style::minutes),
            cols[3],
            false,
        );
        cell(
            &row.bytes.map_or("—".into(), style::gigabytes),
            cols[4],
            false,
        );
    };
    for (i, row) in rows.iter().enumerate() {
        let r = Rect::from_min_size(
            egui::pos2(rect.left(), rect.top() + 18.0 + row_h * i as f32),
            egui::vec2(width, row_h),
        );
        let response = ui.interact(
            r,
            ui.id().with(("capture-step-row", row.step)),
            if editable {
                Sense::click()
            } else {
                Sense::hover()
            },
        );
        let p = ui.painter();
        if row.current {
            p.rect_filled(r, 0.0, palette.accent_soft);
            p.line_segment(
                [r.left_top(), r.right_top()],
                Stroke::new(1.0_f32, palette.accent),
            );
            p.line_segment(
                [r.left_bottom(), r.right_bottom()],
                Stroke::new(1.0_f32, palette.accent),
            );
        } else {
            style::hairline(p, r.left_top(), r.right_top(), palette.line);
            if response.hovered() && editable {
                p.rect_filled(r, 0.0, palette.raised);
            }
        }
        paint_cells(p, r, row, true);
        let response = match &row.detail {
            Some(d) => response.on_hover_text(format!(
                "Step {}: about {} of fine detail kept (estimate from two measured stacks){}",
                row.step,
                guide::detail_label(d),
                if row.risk {
                    "; coarser than width / 5 loses detail between planes"
                } else {
                    ""
                }
            )),
            None => response,
        };
        if response.clicked() && !row.current {
            chosen = Some(row.step);
        }
    }
    // The typed step.
    let r = Rect::from_min_size(
        egui::pos2(rect.left(), rect.top() + 18.0 + row_h * rows.len() as f32),
        egui::vec2(width, row_h),
    );
    style::hairline(ui.painter(), r.left_top(), r.right_top(), palette.line);
    style::hairline(
        ui.painter(),
        r.left_bottom(),
        r.right_bottom(),
        palette.line,
    );
    let field = Rect::from_min_size(
        egui::pos2(r.left(), r.top() + 2.5),
        egui::vec2((width * 0.18).clamp(44.0, 64.0), row_h - 5.0),
    );
    let mut edit_ui = ui.new_child(egui::UiBuilder::new().max_rect(field));
    let edit = egui::TextEdit::singleline(custom_text)
        .id(ui.id().with("capture-step-custom"))
        .desired_width(field.width())
        .hint_text("other")
        .font(egui::FontId::proportional(12.0))
        .text_color(palette.ink)
        .background_color(palette.bg)
        .vertical_align(egui::Align::Center)
        .margin(egui::Margin::symmetric(4, 1))
        .interactive(editable)
        .char_limit(5);
    let response = edit_ui.add_sized(field.size(), edit);
    ui.painter().rect_stroke(
        field,
        0.0,
        Stroke::new(
            1.0_f32,
            if response.has_focus() {
                palette.accent
            } else {
                palette.line2
            },
        ),
        egui::StrokeKind::Inside,
    );
    let response = response.on_hover_text("Type any step in focus units; Enter uses it");
    custom_text.retain(|c| c.is_ascii_digit());
    let entered = response.lost_focus() && consume_enter(ui);
    if let Some(row) = custom {
        paint_cells(ui.painter(), r, row, false);
        if entered && editable && !row.current {
            chosen = Some(row.step);
        }
    }
    chosen
}

/// Takes an Enter that ended typing in a field, so the station's Enter
/// (Start stack) does not see it.
pub(crate) fn consume_enter(ui: &Ui) -> bool {
    ui.input_mut(|i| i.consume_key(egui::Modifiers::NONE, egui::Key::Enter))
}

/// Seven overlapping slices: how many planes keep a point sharp at the
/// plan's step, and the line that says so.
fn overlap_diagram(ui: &mut Ui, inputs: &PlanInputs<'_>, palette: &CapturePalette) {
    let width = ui.available_width();
    let (rect, _) = ui.allocate_exact_size(egui::vec2(width, 48.0), Sense::hover());
    let p = ui.painter();
    let sharp = inputs.calibration.result["width"].as_f64();
    if let Some(w) = sharp {
        let k = (w / f64::from(inputs.step.max(1))).max(1.0) as f32;
        let slice = (width * 0.53).min(150.0);
        let offset = slice / k;
        for i in 0..7 {
            let x = rect.left() + offset * i as f32;
            if x + slice > rect.right() + slice {
                break;
            }
            p.rect_filled(
                Rect::from_min_size(
                    egui::pos2(x, rect.top() + 2.0 + 4.0 * i as f32),
                    egui::vec2(slice, 2.0),
                ),
                0.0,
                palette.ok.gamma_multiply(0.85),
            );
        }
        let index = rect.left() + offset * 6.0 + offset * 0.6;
        p.line_segment(
            [
                egui::pos2(index, rect.top()),
                egui::pos2(index, rect.top() + 30.0),
            ],
            Stroke::new(1.0_f32, palette.ink),
        );
    }
    style::paint_job(
        p,
        egui::pos2(rect.left(), rect.bottom()),
        Align2::LEFT_BOTTOM,
        style::job(
            &calibration_sentence(&inputs.calibration, inputs.step),
            11.5,
            palette.ink2,
            0.0,
        ),
    );
}

fn after_step(
    ui: &mut Ui,
    inputs: &PlanInputs<'_>,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let sw = inputs.switches;
    let s = inputs.s;
    let between = s.fresh() && !s.pending && !s.host.phase.active();
    step(ui, 0, true, palette, |ui| {
        // C8: the holds' ticks and caps before Start; nothing with none.
        let mut holds = Vec::new();
        super::holds::plan_rows(ui, s, palette, &mut holds);
        out.extend(holds.into_iter().map(PlanIntent::Hold));
        style::text(ui, "While it runs, and after", 13.0, palette.ink);
        if let Some(guide) = sw.guide_frames
            && style::option(
                ui,
                guide,
                "Guide frames before and after",
                Some("f/22 across the range, about 3 min each; for guide alignment and tone"),
                between,
                palette,
            )
        {
            out.push(PlanIntent::SetGuideFrames(!guide));
        }
        if let Some(line) = &inputs.guide_frames {
            note(ui, line, palette);
        }
        if style::option(
            ui,
            sw.check,
            "Check each plane as it arrives",
            None,
            true,
            palette,
        ) {
            out.push(PlanIntent::SetCheck(!sw.check));
        }
        if let Some(retake) = sw.retake
            && style::option(
                ui,
                retake,
                "Retake planes that fail",
                Some("adds a few seconds each"),
                between && (sw.check || retake),
                palette,
            )
        {
            out.push(PlanIntent::SetRetake(!retake));
        }
        if style::option(
            ui,
            sw.stack_when_done,
            "Stack it when the capture finishes",
            None,
            sw.check,
            palette,
        ) {
            out.push(PlanIntent::SetStackWhenDone(!sw.stack_when_done));
        }
        if let Some(down) = sw.power_down
            && style::option(
                ui,
                down,
                "Then power the rig down",
                Some("after the last RAW is saved"),
                between,
                palette,
            )
        {
            out.push(PlanIntent::SetPowerDown(!down));
        }
    });
}

fn footer(
    ui: &mut Ui,
    foot: Rect,
    inputs: &PlanInputs<'_>,
    rows: &[StepRow],
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    style::hairline(
        ui.painter(),
        foot.left_top() + egui::vec2(0.0, 0.5),
        foot.right_top() + egui::vec2(0.0, 0.5),
        palette.line,
    );
    let s = inputs.s;
    let (ends, _) = footer_lines(s, rows);
    let armed = super::schedule_ui::armed_label(s);
    ui.scope_builder(
        egui::UiBuilder::new().max_rect(foot.shrink2(egui::vec2(16.0, 12.0))),
        |ui| {
            ui.horizontal(|ui| {
                let job = match (&armed, &ends) {
                    (Some(armed), _) => style::job(armed, 12.5, palette.accent, 0.0),
                    (None, Some(ends)) => {
                        let mut job = style::job("Ends about ", 12.5, palette.ink2, 0.0);
                        job.append(
                            ends,
                            0.0,
                            egui::TextFormat {
                                font_id: egui::FontId::proportional(12.5),
                                color: palette.ink,
                                ..Default::default()
                            },
                        );
                        job
                    }
                    (None, None) => style::job("", 12.5, palette.ink2, 0.0),
                };
                ui.label(job);
            });
            // C6: the disk on its own row. A plan the disk cannot hold says
            // so in the warning colour and names the two remedies on the row
            // below; each opens the window that has it.
            if let Some(d) = footer_disk(s, rows) {
                ui.add_space(6.0);
                match &d.refused {
                    None => {
                        style::text(ui, &d.line, 12.5, palette.ink2);
                    }
                    Some(why) => {
                        style::text(ui, &d.line, 12.5, palette.warn).on_hover_text(why);
                        ui.add_space(4.0);
                        ui.horizontal(|ui| {
                            ui.spacing_mut().item_spacing.x = 0.0;
                            let hover = [
                                "Captures, storage and connection: Compact on each completed stack",
                                "Captures, storage and connection: the folder for new stacks",
                            ];
                            for (i, (label, hint)) in
                                DISK_REMEDIES_ROW.iter().zip(hover).enumerate()
                            {
                                if i > 0 {
                                    style::text(ui, " or ", 12.5, palette.ink2);
                                }
                                let r = ui
                                    .add(
                                        egui::Label::new(style::job(label, 12.5, palette.ink, 0.0))
                                            .sense(Sense::click()),
                                    )
                                    .on_hover_text(hint);
                                if r.hovered() {
                                    ui.painter().line_segment(
                                        [r.rect.left_bottom(), r.rect.right_bottom()],
                                        Stroke::new(1.0_f32, palette.ink3),
                                    );
                                }
                                if r.clicked() {
                                    out.push(PlanIntent::Fix(Fix::ConnectionSettings));
                                }
                            }
                        });
                    }
                }
            }
            ui.add_space(8.0);
            ui.horizontal(|ui| {
                ui.spacing_mut().item_spacing.x = 8.0;
                let start = inputs.blockers.is_empty();
                let label = if s.host.schedule_stage() == Some("armed") {
                    "Start stack now"
                } else {
                    "Start stack"
                };
                let w = ui.available_width() - 106.0 - 8.0;
                let r = style::button_sized(
                    ui,
                    label,
                    ButtonKind::Primary,
                    egui::vec2(w, 36.0),
                    start,
                    palette,
                );
                let r = match inputs.blockers.first() {
                    Some(b) => r.on_disabled_hover_text(&b.sentence),
                    None => r,
                };
                if r.clicked() {
                    out.push(PlanIntent::Start);
                }
                // An armed schedule opens the dialog to see or cancel it.
                let armed_now = s.host.schedule_stage() == Some("armed");
                let can_schedule = s.host.schedule.is_some()
                    && (armed_now
                        || (s.host.schedule_stage() != Some("running")
                            && super::preflight::can_schedule(inputs.blockers)));
                if style::button_sized(
                    ui,
                    if armed_now {
                        "Scheduled…"
                    } else {
                        "Schedule…"
                    },
                    ButtonKind::Plain,
                    egui::vec2(106.0, 36.0),
                    can_schedule,
                    palette,
                )
                .clicked()
                {
                    out.push(PlanIntent::Schedule);
                }
            });
        },
    );
}

#[cfg(test)]
#[path = "capture-plan-tests.rs"]
mod tests;

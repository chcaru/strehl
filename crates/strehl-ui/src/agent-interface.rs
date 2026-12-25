//! Vendor-neutral, local collaboration. The UI owns every operation; this
//! module never opens an arbitrary image, executes a shell, or calls a model.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap;

#[path = "agent-control.rs"]
mod control;
pub(crate) use control::run_control_from_args;

#[path = "agent-bridge.rs"]
mod bridge;
#[path = "agent-mcp.rs"]
mod mcp;
pub(crate) use bridge::{AgentBridge, IncomingRequest, resolve_granted_path};
pub(crate) use mcp::run_mcp_from_args;

/// One request through the bridge, as a client of its own sends it.
#[cfg(test)]
pub(crate) fn ask_as_an_agent(
    session: &std::path::Path,
    request: AgentRequest,
) -> anyhow::Result<AgentReply> {
    bridge::BridgeClient::connect(session)?.call(request)
}

pub(crate) const MAX_RECIPE_BYTES: usize = 2 * 1024 * 1024;
// The recipe sidecar has a fixed 2 MiB budget. Leave a bounded allowance for
// JSON-RPC/request metadata; never grow the mailbox based on caller input.
pub(crate) const MAX_REQUEST_BYTES: usize = MAX_RECIPE_BYTES + 64 * 1024;
pub(crate) const MAX_REPLY_BYTES: usize = 8 * 1024 * 1024;
pub(crate) const MAX_PREVIEW_SIDE: u32 = 1024;
pub(crate) const PROTOCOL_VERSION: &str = "2025-11-25";

pub(crate) use strehl_edit::RegionShape as Region;

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum IssueKind {
    OcclusionHalo,
    BrightSpot,
    Alignment,
    Noise,
    Colour,
    Exposure,
    FocusGap,
    Other,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Annotation {
    pub id: String,
    pub label: String,
    pub kind: IssueKind,
    pub region: Region,
    #[serde(default)]
    pub note: String,
}

/// A crop and straighten frame as a client gives it.
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct PlateFrame {
    /// Its centre in the photograph's pixels.
    pub center: [f64; 2],
    /// The finished picture's width and height in pixels.
    pub size: [f64; 2],
    /// How far the picture is turned clockwise.
    #[serde(default)]
    pub turn_deg: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub(crate) enum PreviewTarget {
    Final,
    Source { frame: usize },
    Diagnostic { name: String, level: usize },
}

/// JSON scalars only. Null restores the engine's default for optional fields.
/// Unknown keys are rejected before the request reaches the UI.
pub(crate) type SettingsPatch = BTreeMap<String, Value>;

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct CatalogSessionPass {
    pub name: String,
    /// Existing catalog stacks, in continuation order; no arbitrary filesystem paths.
    pub stack_ids: Vec<u64>,
}

/// A subject's representative photograph: one saved render of one of its
/// stacks, by the zero-based position in `projects[].revisions`. No paths.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct HeroRun {
    pub stack_id: u64,
    pub run_index: usize,
}

/// Absent leaves a field alone; JSON null clears it.
fn present<'de, D, T>(deserializer: D) -> Result<Option<Option<T>>, D::Error>
where
    D: serde::Deserializer<'de>,
    T: Deserialize<'de>,
{
    Option::<T>::deserialize(deserializer).map(Some)
}

/// `set_key_area`'s choice, as the Adjust panel's Key, Keep and Black.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum KeyAreaChoice {
    Key,
    Keep,
    Black,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum AdaptiveDevelopIntent {
    #[default]
    Balance,
    Highlights,
}

/// Lane step-offer: the answer to the measured step's line.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum StepOfferAnswer {
    Use,
    Keep,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(tag = "operation", rename_all = "snake_case", deny_unknown_fields)]
pub(crate) enum AgentCommand {
    OpenCapture {},
    StartCaptureReceiver {},
    SetCaptureCompression {
        compressed: bool,
    },
    CaptureCommand {
        request: strehl_capture::session::CommandRequest,
    },
    ImportCapture {
        index: usize,
    },
    /// Calibrate the focus step: a short single-shot survey across the middle
    /// of the marked range, measured on this PC, then deleted. Takes RAWs.
    CalibrateStep {},
    /// The calibration pass (capture calibration spec 4): a live sweep, the
    /// light's wait, a test pair and a survey around the range found, all
    /// measured on this PC. Moves the lens and takes RAWs.
    Calibrate {},
    /// The calibration pass from a search of the lens's whole travel (W13),
    /// for a subject moved or re-staged since the marks. Moves the lens.
    SearchWholeTravel {},
    /// The review card's Accept all (U11): each of the range, step and
    /// shutter that differs from the finished calibration's takes its value;
    /// marks that already fit the in-focus range stay.
    AcceptCalibration {},
    /// N1: one frame stopped down to f/22 at one shot where the lens stands,
    /// developed for the canvas; the camera's shots, aperture and shutter are
    /// put back and the RAW is deleted (`capture.tools.proof_picture`).
    ProofPicture {},
    /// Frontier C5: twenty identical single RAWs where the lens stands,
    /// read for the lamp's steadiness; the camera's shots are put back and
    /// the RAWs deleted (`capture.tools.lamp_check`).
    CheckLamp {},
    /// The capture's Start, as the owner's button (its preflight); with
    /// `guide_frames`, single f/22 frames across the range are taken before
    /// the stack and after it, kept in the stack's `guide/` folder
    /// (`capture.tools.guide_frames`). `subject` names the plan's subject as
    /// the owner would type it. Moves the lens and takes RAWs.
    StartCapture {
        #[serde(default)]
        guide_frames: bool,
        #[serde(default)]
        subject: Option<String>,
    },
    /// Stop the calibration pass or the step calibration; what was measured
    /// stays.
    StopCalibration {},
    /// Take `count` proof planes (1 to 10) at the calibration's busiest
    /// position, exactly as the plan stands; each checked by the engine and
    /// deleted. Takes RAWs.
    Prove {
        count: usize,
    },
    /// C3: the stillness probe at the calibration's busiest
    /// position, two four-shot groups (the plan's shutter and an eighth of
    /// it) read by `strehl stillness probe`, the run deleted
    /// (`capture.tools.calibration.stillness`). Takes RAWs.
    MeasureStillness {},
    /// Lane ctl: the stillness probe's Cancel. While a run is taken the host
    /// is told to stop and the plan's shutter goes back once it is idle;
    /// while the frames are read the reading stops. The probe's runs are
    /// removed. Refused when no probe runs.
    CancelStillnessProbe {},
    /// Lane ctl: the lamp check's Cancel. While its frames are taken the
    /// host is told to stop and the camera's shots are put back; while they
    /// are read the reading stops. Refused when no check runs.
    CancelLampCheck {},
    /// Lane ctl, C8 step 6: a hold row's "Measure" for the hold `name`
    /// (`capture.state.holds.entries[].name`): its explanation, waiting for
    /// `hold_measure_start`. Nothing is taken yet. Refused, with the reason,
    /// where the button is not offered (`capture.tools.hold_measure_refused`).
    HoldMeasureOpen {
        name: String,
    },
    /// The measure's Start: probes with the hold held, then released, then
    /// held again, five minutes each, a held phase after its settle wait
    /// (`capture.tools.hold_measure`). Takes RAWs.
    HoldMeasureStart {},
    /// The measure's Done: an `ask` hold was set in its quiet state, or put
    /// back, by hand (`capture.tools.hold_measure.by_hand`).
    HoldMeasureDone {},
    /// The measure's Stop: whatever it applied is released.
    HoldMeasureStop {},
    /// Cancel on the explanation, or Close on a finished or stopped measure.
    HoldMeasureClose {},
    /// Lane ctl, C8: one of a hold's buttons, by the hold's name. Refused,
    /// with the reason, where the holds' rows do not offer it. A `command`
    /// hold, or any hold of a settings file, is never defined, changed or
    /// removed here; no program or argument is ever taken.
    CaptureHold {
        button: HoldButton,
    },
    /// Lane ctl, C1: the exposure rule's "By capture time" (the rule's
    /// exposure and highlight groups, as its button applies them).
    UseExposureRule {},
    /// Lane step-offer: the Depth step's "Offer the measured step after a
    /// calibration" (off by default; `capture-step-offer.json`).
    SetStepOffer {
        enabled: bool,
    },
    /// Lane step-offer: the measured step's line, `use` ("Use step N": its
    /// Start, End, step and groups' spacing, the step then held) or `keep`
    /// ("Keep mine"). Refused where no line is offered.
    StepOffer {
        answer: StepOfferAnswer,
    },
    /// Lane ctl, C5: the rig settings' lamp rows; absent fields stay.
    SetLampSetting {
        #[serde(default)]
        check_in_calibration: Option<bool>,
        #[serde(default)]
        rung_rule: Option<bool>,
        #[serde(default)]
        ripple_hz: Option<f64>,
    },
    /// Pin a tile of the survey's 64 px grid for its core sample (three
    /// survey frames at 100 % and its contrast against focus), read from
    /// the kept survey.
    /// Run a stopped calibration pass's remaining stages.
    ResumeCalibration {},
    PinCoreSample {
        column: usize,
        row: usize,
    },
    /// Measure how far detail stayed sharp across a completed capture's planes.
    MeasureFocusStep {
        index: usize,
    },
    /// Compact a completed capture (not lossless). `apply: false` estimates
    /// the saving and writes nothing; `apply: true` needs that estimate first.
    CompactCapture {
        index: usize,
        apply: bool,
    },
    Snapshot {},
    /// Inspect one imported source without selecting it or opening a report.
    Metadata {
        frame: usize,
    },
    /// Save and close an idle headless workspace; completion is process exit.
    Shutdown {},
    Probe {
        region: Region,
        #[serde(default = "default_sources")]
        max_sources: usize,
    },
    Preview {
        target: PreviewTarget,
        #[serde(default)]
        region: Option<Region>,
        #[serde(default = "default_side")]
        max_side: u32,
    },
    SelectStack {
        id: u64,
    },
    SelectRun {
        stack_id: u64,
        run_index: usize,
    },
    ImportCompletedSession {
        grant_id: String,
        relative_path: String,
        #[serde(default)]
        parent_id: Option<u64>,
    },
    SelectSessionOutput {
        index: usize,
    },
    SelectSource {
        frame: usize,
    },
    SetSettings {
        patch: SettingsPatch,
    },
    /// The application's editing module validates the entire recipe atomically.
    SetDevelop {
        recipe: strehl_edit::DevelopmentRecipe,
    },
    /// Portable manual controls; measured fields and region geometry survive.
    SetAdjustments {
        adjustments: strehl_edit::Adjustments,
        #[serde(default)]
        region_id: Option<String>,
    },
    /// Explicitly remove the measured Adaptive treatment in one scope.
    ClearAdaptive {
        #[serde(default)]
        region_id: Option<String>,
    },
    /// Queue a bounded scene analysis and apply its editable suggested controls.
    AdaptiveDevelop {
        strength: f32,
        #[serde(default)]
        intent: AdaptiveDevelopIntent,
    },
    Annotate {
        annotation: Annotation,
    },
    RemoveAnnotation {
        id: String,
    },
    SetView {
        center: [f32; 2],
        zoom: f32,
    },
    /// Develop's Heal tool, "Clear to ground" (lane spot-tool): clear the
    /// dust dot at `at` (normalized photograph coordinates) to the ground
    /// key's black, or restore the cleared dot there. `reach_px` is how far
    /// from `at`, in the photograph's pixels, the dot may lie (8 when
    /// omitted). One undo step; the reply says what happened.
    ClearGroundSpot {
        at: [f32; 2],
        #[serde(default)]
        reach_px: Option<u32>,
    },
    /// Restore every cleared dust dot. One undo step.
    RestoreGroundSpots {},
    /// Develop's Relief (lane relief): 0 (off) to 1.25 for the whole
    /// photograph; 1 is the look the owner was shown. One undo step.
    SetRelief {
        strength: f32,
    },
    /// What the black key does in one region (lane qf-keyarea): `key` as
    /// everywhere, `keep` takes nothing there, `black` makes it ground. One
    /// undo step.
    SetKeyArea {
        region_id: String,
        choice: KeyAreaChoice,
    },
    /// Develop's crop and straighten frame (lane qf-plate); without `frame`
    /// the whole photograph, unturned. One undo step.
    SetPlate {
        #[serde(default)]
        frame: Option<PlateFrame>,
    },
    /// Place the frame on the subject's outline with one end of its long axis
    /// up: the head's, which only a person can name. One undo step.
    PlacePlate {
        #[serde(default)]
        other_end: bool,
        #[serde(default)]
        fill: Option<f64>,
        #[serde(default)]
        aspect: Option<crate::develop_station::plate::AspectLock>,
    },
    StartStack {},
    /// Put a catalog stack, with its saved recipe, on the serial stack queue
    /// (Studio 2 P5). It starts when the Heavy lane is free.
    QueueStack {
        id: u64,
    },
    /// Take a waiting stack off the queue by its queue id.
    RemoveQueuedStack {
        queue_id: u64,
    },
    /// Move a waiting stack to `position` in the queue (0 starts next).
    MoveQueuedStack {
        queue_id: u64,
        position: usize,
    },
    /// Resume a queue restored paused after a restart.
    ResumeQueue {},
    CancelStack {},
    ExportViewBundle {
        grant_id: String,
        relative_parent: String,
        folder_name: String,
    },
    CancelViewBundleExport {},
    /// The destination is the app's selected export folder; never an arbitrary path.
    SaveEditVersion {
        name: String,
    },
    RestoreEditVersion {
        id: String,
    },
    Export {
        file_name: String,
        format: String,
        #[serde(default)]
        color_space: Option<strehl_edit::OutputColorSpace>,
        #[serde(default)]
        hdr: Option<bool>,
        #[serde(default)]
        quality: Option<u8>,
        #[serde(default)]
        speed: Option<u8>,
        /// One AVIF for SDR and HDR screens (lane d6-gainmap): HDR AVIF only,
        /// and refused when the desktop runs with `STREHL_GAIN_MAP=off`.
        #[serde(default)]
        gain_map: Option<bool>,
    },
    /// The Export station's "Export N files": every ticked preset through one
    /// batch, into the subject's chosen folder (else the photograph's export
    /// folder, which is then remembered for the subject, as choosing it does).
    /// Progress and result: `export_capabilities.station`.
    ExportTickedPresets {},
    Undo {},
    Redo {},
    /// Switch one step of the photograph's history off, or on again, by its
    /// number in `history.steps`; the others stay. Only a step of an agent's.
    /// Needs a desktop that keeps the history (`STREHL_EDIT_HISTORY=on`).
    SwitchStep {
        step: u64,
        on: bool,
    },
    CreateProject {
        name: String,
        #[serde(default)]
        parent_id: Option<u64>,
    },
    RenameNode {
        id: u64,
        name: String,
    },
    /// Catalog format 2: a subject in a project or folder; it holds stacks only.
    CreateSubject {
        name: String,
        parent_id: u64,
    },
    /// Move a folder, subject or stack. Projects stay at the top level.
    MoveNode {
        id: u64,
        parent_id: u64,
    },
    /// Edit a subject's notes, optics, scale or picture. Absent fields are
    /// unchanged; null clears optics, scale or hero_run.
    SetSubjectMeta {
        id: u64,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        notes: Option<String>,
        #[serde(
            default,
            deserialize_with = "present",
            skip_serializing_if = "Option::is_none"
        )]
        optics: Option<Option<crate::workspace_history::Optics>>,
        #[serde(
            default,
            deserialize_with = "present",
            skip_serializing_if = "Option::is_none"
        )]
        scale: Option<Option<crate::workspace_history::ScaleCalibration>>,
        #[serde(
            default,
            deserialize_with = "present",
            skip_serializing_if = "Option::is_none"
        )]
        hero_run: Option<Option<HeroRun>>,
    },
    /// A grant identifies a folder explicitly shared by the human in Strehl.
    ImportStack {
        grant_id: String,
        relative_path: String,
        name: String,
        #[serde(default)]
        parent_id: Option<u64>,
    },
    /// Compose already imported catalog stacks into ordered pass segments.
    CreateSession {
        name: String,
        passes: Vec<CatalogSessionPass>,
        mode: strehl_cli::session_input::SessionMode,
        #[serde(default)]
        primary_pass: Option<usize>,
        memory_limit_gib: f64,
        #[serde(default)]
        precision_weights: bool,
        #[serde(default)]
        contribution_maps: bool,
        #[serde(default)]
        focus_evidence: bool,
        #[serde(default)]
        reproducibility: bool,
        #[serde(default)]
        original_cfa_reconstruction: bool,
        #[serde(default)]
        anchor_lighting_only: bool,
        #[serde(default)]
        parent_id: Option<u64>,
    },
    /// Inspect a saved map from snapshot.saved_diagnostics.available; no caller path.
    InspectSessionDiagnostic {
        #[serde(default)]
        map: Option<String>,
        #[serde(default)]
        opacity: Option<f32>,
        #[serde(default)]
        sample_uv: Option<[f32; 2]>,
    },
    ImportPreset {
        grant_id: String,
        relative_path: String,
    },
    /// A suggestion is visible in-app and does not change the photograph.
    Suggest {
        title: String,
        rationale: String,
        #[serde(default)]
        region: Option<Region>,
    },
}

/// Lane ctl: a hold's button for `capture_hold`.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(tag = "action", rename_all = "snake_case", deny_unknown_fields)]
pub(crate) enum HoldButton {
    /// The hold's switch: applied before each capture, or skipped.
    Enable { name: String, enabled: bool },
    /// Earlier: one place up the list (applied in order, released in reverse).
    Earlier { name: String },
    /// Test: apply it and release it now (not a by-hand hold).
    Test { name: String },
    /// Release now, while a capture holds it.
    ReleaseNow { name: String },
    /// Retry a release that failed through its retries.
    Retry { name: String },
    /// Done on "you can put it back now"; or Dismiss on a hold whose
    /// desktop was lost (nothing run; its real state stays unknown).
    Dismiss { name: String },
    /// Release now on a hold whose desktop was lost: a connected desktop
    /// that runs it runs its release program.
    ReleaseLost { name: String },
    /// A by-hand hold's tick box before Start.
    Tick { name: String, ticked: bool },
    /// Add a hold made here (`previous` absent), or change one made here
    /// (`previous`: its name before): the form's Save.
    Define {
        hold: HoldDraft,
        #[serde(default)]
        previous: Option<String>,
    },
    /// Remove a hold made here.
    Remove { name: String },
    /// "Use N s as its settle", the settle a finished measure offered
    /// (`capture.tools.hold_measure.offered_settle_s`).
    UseSettle { name: String, settle_s: u32 },
    /// Release now, for the holds kept standing through a calibration.
    ReleaseStanding {},
}

/// The hold form's fields (lane c8b): an `ask` or `outlet` hold only.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct HoldDraft {
    pub name: String,
    /// `ask` (by hand) or `outlet`.
    pub route: String,
    /// An `ask` hold's line before Start.
    #[serde(default)]
    pub line: Option<String>,
    /// An `outlet` hold's device id.
    #[serde(default)]
    pub outlet: Option<String>,
    #[serde(default)]
    pub settle_s: u32,
    #[serde(default = "default_hold_minutes")]
    pub max_minutes: u32,
    /// Only for plans whose shutter is at least this long; absent: always.
    #[serde(default)]
    pub shutter_at_least_s: Option<f64>,
    #[serde(default)]
    pub on_fail_continue: bool,
    #[serde(default = "default_true")]
    pub enabled: bool,
}

/// The form's own defaults for a new hold.
fn default_hold_minutes() -> u32 {
    90
}
fn default_true() -> bool {
    true
}

impl HoldButton {
    fn validate(&self) -> Result<(), String> {
        use HoldButton::*;
        match self {
            Enable { name, .. }
            | Earlier { name }
            | Test { name }
            | ReleaseNow { name }
            | Retry { name }
            | Dismiss { name }
            | ReleaseLost { name }
            | Tick { name, .. }
            | Remove { name }
            | UseSettle { name, .. } => text_bound(name, 160, false),
            Define { hold, previous } => {
                text_bound(&hold.name, 160, false)?;
                text_bound(&hold.route, 16, false)?;
                for t in [&hold.line, &hold.outlet, previous].into_iter().flatten() {
                    text_bound(t, 400, true)?;
                }
                Ok(())
            }
            ReleaseStanding {} => Ok(()),
        }
    }
}

fn default_sources() -> usize {
    12
}
fn default_side() -> u32 {
    768
}

impl AgentCommand {
    pub(crate) fn is_read_only(&self) -> bool {
        matches!(
            self,
            Self::Snapshot {} | Self::Metadata { .. } | Self::Probe { .. } | Self::Preview { .. }
        )
    }

    pub(crate) fn validate(&self) -> Result<(), String> {
        match self {
            // The current imported bracket bounds this zero-based index at dispatch.
            // No caller-supplied source or output path is accepted.
            Self::Metadata { .. } => Ok(()),
            Self::Probe {
                region,
                max_sources,
            } => {
                region.validate().map_err(|e| e.to_string())?;
                ensure((1..=32).contains(max_sources), "max_sources must be 1..32")
            }
            Self::Preview {
                target,
                region,
                max_side,
            } => {
                ensure(
                    (64..=MAX_PREVIEW_SIDE).contains(max_side),
                    "max_side must be 64..1024",
                )?;
                if let Some(region) = region {
                    region.validate().map_err(|e| e.to_string())?;
                }
                if let PreviewTarget::Diagnostic { name, level } = target {
                    ensure(
                        [
                            "admission",
                            "fallback",
                            "confidence",
                            "detail",
                            "coverage",
                            "alignment",
                        ]
                        .contains(&name.as_str()),
                        "Unknown diagnostic surface",
                    )?;
                    ensure(*level <= 11, "Diagnostic level must be 0..11")?;
                }
                Ok(())
            }
            Self::SelectSessionOutput { index } => {
                ensure(*index < 64, "Session output index must be0..63")
            }
            Self::SetSettings { patch } => validate_settings(patch),
            Self::SetDevelop { recipe } => {
                recipe.validate().map_err(|e| e.to_string())?;
                // Match the durable sidecar representation, not compact wire
                // JSON: indentation can dominate a large polygon recipe.
                let bytes = serde_json::to_vec_pretty(recipe).map_err(|e| e.to_string())?;
                ensure(
                    bytes.len() <= MAX_RECIPE_BYTES,
                    "Recipe exceeds the 2 MiB limit",
                )
            }
            Self::SetAdjustments {
                adjustments,
                region_id,
            } => {
                adjustments.validate().map_err(|e| e.to_string())?;
                validate_region_id(region_id)
            }
            Self::ClearAdaptive { region_id } => validate_region_id(region_id),
            Self::AdaptiveDevelop { strength, .. } => ensure(
                strength.is_finite() && (0.0..=1.0).contains(strength),
                "Adaptive amount must be between 0 and 1",
            ),
            Self::Annotate { annotation } => {
                identifier(&annotation.id)?;
                text_bound(&annotation.label, 120, false)?;
                text_bound(&annotation.note, 4000, true)?;
                annotation.region.validate().map_err(|e| e.to_string())
            }
            Self::RemoveAnnotation { id } => identifier(id),
            Self::SetRelief { strength } => ensure(
                strength.is_finite() && strehl_edit::RELIEF_RANGE.contains(strength),
                "Relief must be 0..1.25",
            ),
            Self::SetPlate { frame } => ensure(
                frame.as_ref().is_none_or(|f| {
                    f.center.iter().chain(&f.size).all(|v| v.is_finite())
                        && f.size.iter().all(|v| (1.0..=65_535.0).contains(v))
                        && f.turn_deg.is_finite()
                        && f.turn_deg.abs() <= 360.0
                }),
                "center and size are photograph pixels and turn_deg is -360..360",
            ),
            Self::PlacePlate { fill, .. } => ensure(
                fill.is_none_or(|v| strehl_edit::PLATE_FILL_RANGE.contains(&v)),
                "fill must be 0.2..1",
            ),
            Self::ClearGroundSpot { at, reach_px } => ensure(
                at.iter().all(|v| v.is_finite() && (0.0..=1.0).contains(v))
                    && reach_px.is_none_or(|r| (1..=256).contains(&r)),
                "The point must be normalized and reach_px must be 1..256",
            ),
            Self::SetView { center, zoom } => ensure(
                center
                    .iter()
                    .all(|v| v.is_finite() && (0.0..=1.0).contains(v))
                    && zoom.is_finite()
                    && (1.0..=8.0).contains(zoom),
                "View center must be normalized and zoom must be 1..8",
            ),
            Self::InspectSessionDiagnostic {
                map,
                opacity,
                sample_uv,
            } => {
                if let Some(map) = map {
                    text_bound(map, 256, false)?;
                }
                ensure(
                    opacity.is_none_or(|v| v.is_finite() && (0.0..=1.0).contains(&v))
                        && sample_uv.is_none_or(|p| {
                            p.iter().all(|v| v.is_finite() && (0.0..=1.0).contains(v))
                        }),
                    "Diagnostic opacity and sample coordinates must be normalized",
                )
            }
            Self::SaveEditVersion { name } => ensure(
                !name.trim().is_empty()
                    && name.trim().chars().count() <= 120
                    && name.len() <= 384
                    && !name.chars().any(char::is_control),
                "Version name must be 1..120 characters without control characters",
            ),
            Self::RestoreEditVersion { id } => ensure(
                id.len() == 32
                    && id
                        .bytes()
                        .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
                "Use the exact saved version ID from photo_history.versions",
            ),
            Self::ExportViewBundle {
                grant_id,
                relative_parent,
                folder_name,
            } => {
                identifier(grant_id)?;
                safe_relative_path(relative_parent)?;
                safe_file_name(folder_name)
            }
            Self::Export {
                file_name,
                format,
                color_space,
                hdr,
                quality,
                speed,
                gain_map,
            } => {
                safe_file_name(file_name)?;
                let settings =
                    resolve_export_settings(format, *color_space, *hdr, *quality, *speed, None)?;
                with_gain_map(settings, *gain_map).map(|_| ())
            }
            Self::CreateProject { name, .. }
            | Self::RenameNode { name, .. }
            | Self::CreateSubject { name, .. } => text_bound(name, 160, false),
            Self::StartCapture {
                subject: Some(name),
                ..
            }
            | Self::HoldMeasureOpen { name } => text_bound(name, 160, false),
            Self::CaptureHold { button } => button.validate(),
            // The desktop hold runner's own reports to the host, never a
            // request for an action: a caller could make the host believe a
            // hold was applied or released when it was not (root's ruling on
            // lane ctl's audit).
            Self::CaptureCommand { request } => ensure(
                !matches!(
                    request.command,
                    strehl_capture::session::Command::HoldDesktop { .. }
                        | strehl_capture::session::Command::HoldResult { .. }
                ),
                "hold_desktop and hold_result are the desktop hold runner's reports to the host and are not sent through the control interface; press a hold's buttons with capture_hold",
            ),
            Self::SetLampSetting { ripple_hz, .. } => ensure(
                ripple_hz.is_none_or(f64::is_finite),
                "ripple_hz must be a number",
            ),
            Self::SetSubjectMeta {
                notes,
                optics,
                scale,
                ..
            } => {
                if let Some(notes) = notes {
                    text_bound(notes, 16_000, true)?;
                }
                if let Some(Some(optics)) = optics {
                    text_bound(&optics.camera, 640, true)?;
                    text_bound(&optics.lens, 640, true)?;
                }
                if let Some(Some(scale)) = scale {
                    scale.validate().map_err(|e| e.to_string())?;
                }
                Ok(())
            }
            Self::ImportCompletedSession {
                grant_id,
                relative_path,
                ..
            } => {
                identifier(grant_id)?;
                text_bound(relative_path, 4096, true)
            }
            Self::ImportStack {
                grant_id,
                relative_path,
                name,
                ..
            } => {
                identifier(grant_id)?;
                safe_relative_path(relative_path)?;
                text_bound(name, 160, false)
            }
            Self::ImportPreset {
                grant_id,
                relative_path,
            } => {
                identifier(grant_id)?;
                safe_relative_path(relative_path)
            }
            Self::CreateSession {
                name,
                passes,
                primary_pass,
                memory_limit_gib,
                mode,
                precision_weights,
                contribution_maps,
                focus_evidence,
                reproducibility,
                original_cfa_reconstruction,
                ..
            } => {
                text_bound(name, 160, false)?;
                ensure(
                    crate::session_workspace::primary_available(*mode) || primary_pass.is_none(),
                    "Mosaics and independent views do not use a primary pass",
                )?;
                ensure(
                    !*precision_weights
                        || crate::session_workspace::precision_available(*mode, passes.len()),
                    "Precision weighting needs at least two repeated or exposure passes",
                )?;
                ensure(
                    !(*contribution_maps || *focus_evidence)
                        || !crate::session_workspace::managed_evidence(*mode),
                    "Mosaics and independent views manage their own focus evidence",
                )?;
                ensure(
                    !*reproducibility
                        || crate::session_workspace::reproducibility_available(*mode, passes.len()),
                    "Automatic comparison needs two combine, interleaved, repeat or layer passes",
                )?;
                ensure(
                    !*original_cfa_reconstruction
                        || crate::session_workspace::reconstruction_available(*mode),
                    "Original-CFA reconstruction is unavailable for layers and mosaics",
                )?;
                ensure(
                    !passes.is_empty() && passes.len() <= 64,
                    "Use 1..64 explicit passes",
                )?;
                ensure(
                    primary_pass.is_none_or(|index| index < passes.len()),
                    "Primary pass is outside the session",
                )?;
                ensure(
                    memory_limit_gib.is_finite() && (1.0..=4096.0).contains(memory_limit_gib),
                    "RAM budget must be 1..4096 GiB",
                )?;
                for pass in passes {
                    text_bound(&pass.name, 160, false)?;
                    ensure(
                        !pass.stack_ids.is_empty() && pass.stack_ids.len() <= 256,
                        "Each pass needs 1..256 existing source stacks",
                    )?;
                }
                Ok(())
            }
            Self::Suggest {
                title,
                rationale,
                region,
            } => {
                text_bound(title, 160, false)?;
                text_bound(rationale, 8000, false)?;
                if let Some(region) = region {
                    region.validate().map_err(|e| e.to_string())?;
                }
                Ok(())
            }
            _ => Ok(()),
        }
    }
}

fn validate_region_id(id: &Option<String>) -> Result<(), String> {
    if let Some(id) = id {
        ensure(
            !id.is_empty() && id.len() <= 128 && !id.chars().any(char::is_control),
            "region_id must be a nonempty region ID of at most 128 bytes",
        )?;
    }
    Ok(())
}

/// Missing options use the same defaults as the human Export pane. Only an
/// omitted HDR flag adapts to the input; an explicit unsupported HDR request is
/// rejected rather than silently becoming SDR.
pub(crate) fn resolve_export_settings(
    format: &str,
    color_space: Option<strehl_edit::OutputColorSpace>,
    hdr: Option<bool>,
    quality: Option<u8>,
    speed: Option<u8>,
    origin: Option<strehl_edit::ImageOrigin>,
) -> Result<strehl_edit::ExportSettings, String> {
    use strehl_edit::{ExportFormat, ExportSettings, ImageOrigin};
    let format = match format {
        "avif" => ExportFormat::Avif,
        "tiff" => ExportFormat::Tiff,
        "png" => ExportFormat::Png,
        "jpeg" => ExportFormat::Jpeg,
        _ => return Err("Format must be avif, tiff, png or jpeg".into()),
    };
    let defaults = ExportSettings::default();
    let settings = ExportSettings {
        format,
        color_space: color_space.unwrap_or(defaults.color_space),
        hdr: hdr.unwrap_or(
            format == ExportFormat::Avif && origin != Some(ImageOrigin::DisplayReferred),
        ),
        quality: quality.unwrap_or(defaults.quality),
        speed: speed.unwrap_or(defaults.speed),
        ..defaults
    };
    settings.validate().map_err(|e| e.to_string())?;
    ensure(
        !settings.hdr || origin != Some(ImageOrigin::DisplayReferred),
        "HDR export requires a scene-linear master. This photograph is SDR; request hdr:false to preserve its actual range.",
    )?;
    Ok(settings)
}

/// The one-file choice of an agent export: refused unless the desktop offers
/// it (on by default; `STREHL_GAIN_MAP=off` withdraws it), and only for an
/// HDR AVIF.
pub(crate) fn with_gain_map(
    mut settings: strehl_edit::ExportSettings,
    gain_map: Option<bool>,
) -> Result<strehl_edit::ExportSettings, String> {
    if gain_map == Some(true) {
        ensure(
            crate::gain_map_marks::offered(),
            "One file for SDR and HDR is switched off in this desktop (STREHL_GAIN_MAP=off)",
        )?;
        settings.gain_map = true;
        settings.validate().map_err(|e| e.to_string())?;
    }
    Ok(settings)
}

fn ensure(ok: bool, message: &str) -> Result<(), String> {
    ok.then_some(()).ok_or_else(|| message.to_owned())
}
fn text_bound(s: &str, max: usize, empty: bool) -> Result<(), String> {
    ensure(
        (empty || !s.trim().is_empty()) && s.len() <= max && !s.contains('\0'),
        "Text is empty, too long, or contains a NUL",
    )
}
fn identifier(s: &str) -> Result<(), String> {
    ensure(
        !s.is_empty()
            && s.len() <= 80
            && s.bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-_".contains(&b)),
        "Identifier must contain 1..80 ASCII letters, digits, hyphens or underscores",
    )
}
pub(crate) fn safe_relative_path(path: &str) -> Result<(), String> {
    ensure(
        path.len() <= 1024
            && !path.is_empty()
            && !path.starts_with(['/', '\\'])
            && !path.contains([':', '\0'])
            && path
                .split(['/', '\\'])
                .all(|part| part != ".." && !part.is_empty()),
        "Use a relative path within a human-shared folder, without parent traversal or a drive prefix",
    )
}
pub(crate) fn safe_file_name(name: &str) -> Result<(), String> {
    safe_relative_path(name)?;
    ensure(
        name.len() <= 200
            && !name.contains(['/', '\\'])
            && !name.ends_with([' ', '.'])
            && !name
                .chars()
                .any(|c| c.is_control() || "<>\"|?*".contains(c))
            && ![
                "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7",
                "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8",
                "LPT9", "CONIN$", "CONOUT$", "COM¹", "COM²", "COM³", "LPT¹", "LPT²", "LPT³",
            ]
            .contains(
                &name
                    .split('.')
                    .next()
                    .unwrap_or("")
                    .trim_end_matches([' ', '.'])
                    .to_ascii_uppercase()
                    .as_str(),
            ),
        "Export needs an ordinary file name, not a path or device name",
    )
}

pub(crate) fn validate_settings(patch: &SettingsPatch) -> Result<(), String> {
    ensure(
        !patch.is_empty() && patch.len() <= 16,
        "Provide 1..16 settings",
    )?;
    for (name, value) in patch {
        let range = match name.as_str() {
            "exposure_ev" => Some((-12.0, 12.0, false, true)),
            "pyramid_gate" => Some((0.0, 8.0, false, true)),
            "pyramid_bands" => Some((1.0, 12.0, true, true)),
            "pyramid_exponent" => Some((0.5, 8.0, false, true)),
            "pyramid_sharpen" => Some((1.0, 2.0, false, true)),
            "frame_limit" => Some((1.0, 100_000.0, true, true)),
            "workers" => Some((1.0, 1024.0, true, false)),
            "binned"
            | "correct_lateral_ca"
            | "refine_lateral_ca"
            | "crop_to_coverage"
            | "auto_exposure"
            | "confidence_map"
            | "guide_align"
            | "rebuild_refused_groups" => {
                ensure(value.is_boolean(), &format!("{name} must be boolean"))?;
                None
            }
            "resampler" => {
                ensure(
                    value.as_str().is_some_and(|s| {
                        [
                            "nearest",
                            "bilinear",
                            "catmull-rom",
                            "clamped-catmull",
                            "lanczos2",
                            "lanczos3",
                        ]
                        .contains(&s)
                    }),
                    "Unknown resampler",
                )?;
                None
            }
            "detail" => {
                ensure(
                    value
                        .as_str()
                        .is_some_and(|s| ["natural", "safe", "crisp"].contains(&s)),
                    "detail must be natural, safe or crisp",
                )?;
                None
            }
            _ => return Err(format!("Unknown setting: {name}")),
        };
        if let Some((min, max, integer, nullable)) = range {
            ensure(
                (nullable && value.is_null())
                    || value.as_f64().is_some_and(|n| {
                        n.is_finite()
                            && n >= min
                            && n <= max
                            && (!integer || value.as_u64().is_some())
                    }),
                &format!("Invalid value for {name}"),
            )?;
        }
    }
    Ok(())
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct AgentRequest {
    #[serde(default)]
    pub expected_revision: Option<u64>,
    /// Whose command it is, in the photograph's history. A desktop that keeps
    /// one (`STREHL_EDIT_HISTORY=on`) refuses a mutation without it.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub author: Option<String>,
    /// Why, in a sentence: whoever comes next reads it there.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub why: Option<String>,
    pub command: AgentCommand,
}
impl AgentRequest {
    pub(crate) fn validate(&self) -> Result<(), String> {
        self.command.validate()?;
        if let Some(author) = &self.author {
            text_bound(author, 120, false)?;
        }
        if let Some(why) = &self.why {
            text_bound(why, 2000, true)?;
        }
        ensure(
            self.command.is_read_only() || self.expected_revision.is_some(),
            "Mutations require expected_revision from a fresh snapshot",
        )
    }
    pub(crate) fn check_revision(&self, actual: u64) -> Result<(), String> {
        self.validate()?;
        ensure(
            self.command.is_read_only() || self.expected_revision == Some(actual),
            "Workspace changed; read a fresh snapshot and reconsider the command",
        )
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub(crate) struct AgentImage {
    pub mime_type: String,
    pub data: String,
}
impl AgentImage {
    pub(crate) fn png(bytes: &[u8]) -> Result<Self, String> {
        ensure(
            bytes.len() <= 5 * 1024 * 1024
                && bytes.len() >= 24
                && bytes.starts_with(b"\x89PNG\r\n\x1a\n"),
            "Preview must be a bounded PNG",
        )?;
        let width = u32::from_be_bytes(bytes[16..20].try_into().unwrap());
        let height = u32::from_be_bytes(bytes[20..24].try_into().unwrap());
        ensure(
            width > 0 && height > 0 && width.max(height) <= MAX_PREVIEW_SIDE,
            "Preview dimensions exceed 1024 pixels",
        )?;
        Ok(Self {
            mime_type: "image/png".into(),
            data: base64(bytes),
        })
    }
}

fn base64(bytes: &[u8]) -> String {
    const ALPHABET: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut result = String::with_capacity(bytes.len().div_ceil(3) * 4);
    for chunk in bytes.chunks(3) {
        let a = chunk[0] as usize;
        let b = chunk.get(1).copied().unwrap_or(0) as usize;
        let c = chunk.get(2).copied().unwrap_or(0) as usize;
        result.push(ALPHABET[a >> 2] as char);
        result.push(ALPHABET[((a & 3) << 4) | (b >> 4)] as char);
        result.push(if chunk.len() > 1 {
            ALPHABET[((b & 15) << 2) | (c >> 6)] as char
        } else {
            '='
        });
        result.push(if chunk.len() > 2 {
            ALPHABET[c & 63] as char
        } else {
            '='
        });
    }
    result
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub(crate) struct AgentReply {
    pub data: Value,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub image: Option<AgentImage>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
}
impl AgentReply {
    pub(crate) fn success(data: Value) -> Self {
        Self {
            data,
            image: None,
            error: None,
        }
    }
    pub(crate) fn image(data: Value, image: AgentImage) -> Self {
        Self {
            data,
            image: Some(image),
            error: None,
        }
    }
    pub(crate) fn error(message: impl Into<String>) -> Self {
        Self {
            data: json!({}),
            image: None,
            error: Some(message.into()),
        }
    }
    fn into_tool_result(self) -> Value {
        if let Some(error) = self.error {
            return json!({"isError":true,"content":[{"type":"text","text":error}]});
        }
        let mut content = vec![json!({"type":"text","text":self.data.to_string()})];
        if let Some(image) = self.image {
            content.push(json!({"type":"image","mimeType":image.mime_type,"data":image.data}));
        }
        json!({"isError":false,"content":content,"structuredContent":self.data})
    }
}

#[cfg(test)]
#[path = "agent-interface-tests.rs"]
mod tests;

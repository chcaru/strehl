//! Native Capture workspace: camera controls, preview and PC storage in one tab.
//!
//! The model behind the Studio 2 Capture station lives here and in its
//! modules: the typed host state (`capture-host.rs`), the pre-flight list
//! that alone decides Start (`capture-preflight.rs`), the test shot
//! (`capture-test-shot.rs`), calibration and engine jobs with their time
//! limits (`capture-tools.rs`), the checker's per-plane records
//! (`capture-follow.rs`) and the connection cadence (`capture-client.rs`).
//! The calls the shell makes are listed at [`CaptureWorkspace::poll_background`].
use crate::{
    capture_client::{Cadence, Config, Connection, Snapshot, host::HostPhase},
    theme::{AMBER, GREEN, MUTED},
};
use eframe::egui::{self, RichText};
use own_run::Sight;
use serde_json::{Value, json};
use std::{
    path::{Path, PathBuf},
    sync::mpsc,
    time::{Duration, Instant},
};
use strehl_capture::{
    model::Plan,
    session::{Command, CommandRequest, PositionsKind},
};
#[path = "capture-aperture.rs"]
pub(crate) mod aperture;
#[path = "capture-auto-subject.rs"]
pub(crate) mod auto_subject;
#[path = "capture-control.rs"]
mod control;
#[path = "capture-core.rs"]
pub(crate) mod core_sample;
#[path = "capture-exposure-rule.rs"]
pub(crate) mod exposure_rule;
#[path = "capture-fixture.rs"]
pub(crate) mod fixture;
#[path = "capture-flight.rs"]
pub(crate) mod flight;
#[path = "capture-focus-offsets.rs"]
pub(crate) mod focus_offsets;
#[path = "capture-follow.rs"]
pub(crate) mod follow;
#[path = "capture-glance.rs"]
pub(crate) mod glance;
#[path = "capture-guide.rs"]
pub(crate) mod guide;
#[path = "capture-guide-frames.rs"]
pub(crate) mod guide_frames;
#[path = "capture-hold-measure.rs"]
pub(crate) mod hold_measure;
#[path = "capture-holds.rs"]
pub(crate) mod holds;
#[path = "capture-lamp.rs"]
pub(crate) mod lamp;
#[path = "capture-live.rs"]
pub(crate) mod live;
#[path = "capture-measure.rs"]
pub(crate) mod measure;
#[path = "capture-own-run.rs"]
pub(crate) mod own_run;
#[path = "capture-pass-requests.rs"]
pub(crate) mod pass_requests;
use pass_requests::PassRequests;
#[path = "capture-plan.rs"]
pub(crate) mod plan;
#[path = "capture-plan-settings.rs"]
pub(crate) mod plan_settings;
#[path = "capture-plane-view.rs"]
pub(crate) mod plane_view;
#[path = "capture-planes.rs"]
pub(crate) mod planes;
#[path = "capture-preflight.rs"]
pub(crate) mod preflight;
#[path = "capture-proof-picture.rs"]
pub(crate) mod proof_picture;
#[path = "capture-rail.rs"]
pub(crate) mod rail;
#[path = "capture-reuse.rs"]
pub(crate) mod reuse;
#[path = "capture-rig-settings.rs"]
pub(crate) mod rig_settings;
#[path = "capture-schedule.rs"]
mod schedule_ui;
#[path = "capture-stand.rs"]
pub(crate) mod stand;
#[path = "capture-standing.rs"]
pub(crate) mod standing;
#[path = "capture-station.rs"]
pub(crate) mod station;
#[path = "capture-step-offer.rs"]
pub(crate) mod step_offer;
#[path = "capture-step-plan.rs"]
pub(crate) mod step_plan;
#[path = "capture-stillness.rs"]
pub(crate) mod stillness;
#[path = "capture-style.rs"]
pub(crate) mod style;
#[path = "capture-subject.rs"]
pub(crate) mod subject;
#[path = "capture-sweep.rs"]
pub(crate) mod sweep;
#[path = "capture-test-shot.rs"]
pub(crate) mod test_shot;
#[path = "capture-tools.rs"]
pub(crate) mod tools;

/// How long a stopped survey's host Stop waits for the host to report the
/// survey running (it is requested before it starts; H18).
const STOP_SEQUENCE_WAIT: Duration = Duration::from_secs(60);
/// Lane qf-survey: how often the idle Calibrate step's survey price is
/// worked out again (it reads the lens memory's file).
const SURVEY_PRICE_EVERY: Duration = Duration::from_secs(5);

/// A camera action that waits for a second click.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Confirm {
    /// Stop the running sequence.
    Stop,
    /// Disconnect the camera.
    Disconnect,
    /// Shut the camera down and switch its outlet off.
    ShutDown,
}

pub(crate) struct CaptureWorkspace {
    config: Config,
    path: PathBuf,
    connection: Option<Connection>,
    pub error: Option<String>,
    draft: Plan,
    confirmed_plan: Plan,
    draft_revision: u64,
    draft_dirty: bool,
    acknowledge_uncertain: bool,
    folder_picker: Option<mpsc::Receiver<Option<PathBuf>>>,
    folder_draft: String,
    folder_dirty: bool,
    selected_stack: usize,
    painted_ready: bool,
    phone_open: bool,
    phone_texture: Option<(String, egui::TextureHandle)>,
    focus_target: u16,
    focus_pending: Option<u16>,
    focus_flight: Option<(u16, u64, Instant)>,
    schedule_ui: schedule_ui::ScheduleUi,
    /// Stacking during capture: check and align planes as they arrive.
    pub follow_enabled: bool,
    /// Open a finished, checked capture in Projects and stack it.
    pub stack_when_done: bool,
    follower: Option<follow::Follower>,
    /// The run whose checker could not start; not retried until asked.
    follow_refused: Option<(PathBuf, String)>,
    finished_capture: Option<PathBuf>,
    /// What became of the last finished capture, from the workspace.
    pub follow_note: Option<String>,
    /// The engine the desktop runs (from `poll_follow`).
    engine: Option<PathBuf>,
    /// Calibrate step: a short survey measured for the focus step.
    calibration: tools::Calibration,
    /// A completed capture's focus step, its compact estimate and compaction.
    step_report: tools::Slot,
    compact_estimate: tools::Slot,
    compact_apply: tools::Slot,
    compact_confirm: bool,
    /// A test shot at the current focus (Studio 2, 7.4).
    test_shot: test_shot::TestShot,
    /// N1: the stopped-down proof picture.
    pub(crate) proof_picture: proof_picture::ProofPicture,
    /// Guide frames before and after the stack (N3/N4): the owner's choice
    /// for the next Start (off for each new desktop), and their stages.
    pub(crate) guide_frames_on: bool,
    /// Fix round 2026-12-09: a calibration fills the exposure body first
    /// (off by default; the owner's choice for the session).
    pub(crate) body_first_on: bool,
    pub(crate) guide_frames: guide_frames::GuideFrames,
    /// The ISO and shutter codes the test shot was taken at, for the
    /// exposure guidance.
    test_shot_exposure: Option<(u64, u64)>,
    /// The aperture (FNumber value) the test shot was taken at: its levels
    /// are read at the aperture set now.
    test_shot_f_number: Option<u64>,
    /// Waiting for the camera to connect, and what became of the last wait.
    connect_wait: Option<tools::ConnectWait>,
    connect_note: Option<String>,
    /// The camera action waiting for its confirming click.
    pub confirm: Option<Confirm>,
    /// Whether the shell shows the Capture station; `None` until the shell
    /// says, when [`Self::show`] having run since the last poll stands in.
    station_open: Option<bool>,
    shown: bool,
    /// A host sequence never followed: a calibration survey or a test shot
    /// the desktop stopped waiting for, still being written.
    unfollowed_sequence: Option<u64>,
    /// What that sequence's run was asked as: its folder is kept out of the
    /// lists only when its manifest matches (lane g1), and once it does.
    unfollowed_asked: Option<own_run::Asked>,
    unfollowed_run: Option<PathBuf>,
    /// The last success notice read (`Snapshot::notice_id`).
    notice_read: u64,
    selected_stopped: usize,
    /// The Studio 2 station's views (`capture-station.rs`).
    station: station::Station,
    /// Plan Q7: the stillness check before Start.
    stillness: stillness::StillnessCheck,
    /// The camera took four RAWs a plane when the calibration began: a
    /// calibration that fails sets it again (see `poll_tools`).
    restore_four_after_calibration: bool,
    /// A calibration switched a four-shot camera to one RAW a plane and has
    /// not seen four-shot set again (W3: a pass stopped in its survey left
    /// the camera in single-shot mode, and the next pass took that for the
    /// owner's choice). The next pass restores four-shot whatever the camera
    /// says; the owner choosing a shot mode settles it.
    four_owed: bool,
    /// Lane no-drop (`STREHL_REQUEST_QUEUE`): the running pass's number and
    /// the requests it waits on (its hold request, its last lens move).
    pass_requests: PassRequests,
    /// Plan S1: an outline to give the host once it can take one (the
    /// subject's last outline, for a new stack of it).
    pending_subject: Option<strehl_capture::model::Subject>,
    /// Plan X2: a highlight plan to give the host once the exposure it goes
    /// with has been set.
    pending_highlight: Option<Option<strehl_capture::model::Highlight>>,
    /// Plan S2/S3: the bounds survey's live frames and the automatic
    /// selection made from them.
    survey_frames: auto_subject::SurveyFrames,
    auto_subject: auto_subject::AutoSubject,
    /// The calibration pass (capture calibration spec 4): one button runs
    /// the sweep, the light wait, the test pair and the survey.
    pub(crate) pass: measure::Pass,
    /// When the light was first seen on (spec 4: exposure work waits until
    /// it has been on [`measure::LIGHT_SETTLED`]).
    light_on_since: Option<Instant>,
    /// A stopped survey's sequence: its run is deleted once finished, and
    /// only that run (lane g1: its manifest matches what was asked).
    discard_sequence: Option<(u64, own_run::Asked)>,
    /// The stack capture under way, for asking attention when it ends (U17).
    capturing_stack: Option<u64>,
    /// H18: a stopped survey is stopped on the host too, as soon as the host
    /// reports it capturing (it may not have started yet), until this
    /// instant. On 2026-11-28 the desktop said "stopped" while the host shot
    /// the remaining 34 of 47 survey frames (98 s).
    /// Lane g1: only while the run being written is the survey's.
    stop_sequence: Option<(u64, Instant, own_run::Asked)>,
    /// Review of lane qf-survey (the architect's decision 4): a survey given
    /// up on before the host named its run. It is watched until the Stop's
    /// wait runs out; once the host names it, its Stop is asked for as
    /// [`Self::stop_sequence`] asks (the guessed number can be another run's).
    /// Lane qf-survey, check of the follow-up: the third value asks for its
    /// RAWs to be deleted once named and finished (the owner's Stop).
    stop_unnamed: Option<(own_run::OwnRun, Instant, bool)>,
    /// Lane qf-survey: the pass's survey while the host takes it (its line
    /// and its stall timer).
    survey_watch: Option<tools::SurveyWatch>,
    /// Lane qf-survey: the survey's price at the plan's range
    /// ([`measure::survey_price`]), and when it was worked out (every
    /// [`SURVEY_PRICE_EVERY`] while no pass runs).
    survey_price: Option<String>,
    survey_price_at: Option<Instant>,
    /// The kept-survey cleanup of an earlier desktop has run.
    kept_checked: bool,
    /// The light as last seen (on or off), to tell a switch from a start.
    light_seen: Option<bool>,
    /// The lens position when the camera was first seen connected: a pass
    /// seeds its sweep from the marks until the lens has moved.
    connect_position: Option<u16>,
    /// The lens has stood somewhere else since the camera connected, even
    /// if it is back (W1: moved away and back to 58,000 read as not moved).
    lens_moved: bool,
    /// The Depth lens's map, built when the pass's facts change.
    depth_cache: Option<(u64, Option<std::sync::Arc<live::DepthMap>>)>,
    /// What the owner set by hand since "New capture" (rule 2).
    pub(crate) held: measure::Held,
    /// When the owner last marked Start or End by hand: marks set after a
    /// calibration are their judgement, not a stale plan (W2).
    pub(crate) marked_at: Option<std::time::SystemTime>,
    /// A finished pass's values, applied one a frame once the camera is
    /// ready (marks move the lens; settings and exposure wait their turn).
    fill_queue: std::collections::VecDeque<plan::PlanIntent>,
    /// Said once the fill queue's values are sent (a new aperture's note).
    fill_note: Option<String>,
    /// The proof plane (spec 5.8), and the plan's base shutter while it runs.
    pub(crate) proof: measure::Proof,
    proof_base_shutter: Option<u64>,
    /// The last stack's highlight-group line, for the capture it is of:
    /// its folder, the line, and whether every group was used.
    pub(crate) stacked_highlights: Option<(PathBuf, String, bool)>,
    /// The core sample: being read, or read (spec 6.2).
    pub(crate) core: Option<crate::jobs::Task<core_sample::CoreSample>>,
    pub(crate) core_ready: Option<std::sync::Arc<core_sample::CoreSample>>,
    pub(crate) core_error: Option<String>,
    /// A proof that could not be sent waits until then; tries so far.
    proof_retry: Option<Instant>,
    proof_tries: u32,
    /// V5: the owner's focus offsets by aperture (on, the measured table).
    pub(crate) focus_offsets: focus_offsets::FocusOffsetSetting,
    /// Frontier C5: the lamp check, its last result and the lamp settings.
    pub(crate) lamp: lamp::LampCheck,
    /// The planner's switches (`capture-plan.json`, all off), and the
    /// stillness probe (C3).
    pub(crate) plan_settings: plan_settings::PlanSettings,
    /// Lane step-offer: the option (`capture-step-offer.json`, off), the
    /// last calibration's measured step, and why it has none.
    pub(crate) step_offer_setting: step_offer::Setting,
    pub(crate) step_offer: Option<step_offer::Offer>,
    pub(crate) step_offer_why: Option<String>,
    /// What ending the Use in force puts back (review round 2, R1).
    pub(crate) step_offer_restore: Option<step_offer::Restore>,
    pub(crate) still_probe: measure::StillProbe,
    /// C8 step 6, lane c8b: "Measure this hold", while open.
    pub(crate) hold_measure: Option<hold_measure::HoldMeasure>,
    /// Lane c8b rework: the next stillness probe also writes its groups'
    /// detail here (`--powers`), for "Measure this hold".
    pub(crate) still_probe_powers: Option<PathBuf>,
    /// Fixtures only: a hold form shown open (`plan+holds-c8b-form`).
    pub(crate) hold_form_fixture: Option<String>,
    /// C8 step 8, lane c8b: the Capture station was left since the last
    /// poll: the holds kept standing are released.
    leaving_capture: bool,
    /// C1 rework 5: what the exposure rule adds to a calibration (with its
    /// switch on), kept until the stand's record changes.
    calibration_cost: Option<String>,
    /// C1 second rework, point 6: the plan's shutter, owed to the camera by
    /// a probe that ended while the host could not be told (it stopped
    /// answering, or the probe was cancelled mid-run); sent once the host is
    /// idle, dropped by a Start.
    pub(crate) probe_put_back: Option<u64>,
    /// C1 second rework, point 7: the light was off when the probe began
    /// and the host manages power (it switches the light on for the
    /// probe's runs); once the probe is over the light is owed off again.
    probe_found_light_off: bool,
    pub(crate) probe_light_owed: bool,
    /// The folder of a probe run cancelled while it was taken: removed once
    /// the host is idle, not under it while it still sends its RAWs (the
    /// receiver refuses a run whose folder is gone, and a failed upload
    /// stops the host's transfer queue).
    probe_remove_owed: Vec<PathBuf>,
    /// The probe run a Cancel left on the host: its request may not have
    /// reached the host, or the host may not have started it, so no Stop
    /// could be sent. It stays the desktop's own: stopped when the host
    /// starts it, its folder removed once the host is idle, and Start waits
    /// for it (said plainly) until then or its limit.
    probe_cancelled: Option<CancelledProbe>,
}

/// A cancelled probe run still to settle on the host.
#[derive(Debug)]
struct CancelledProbe {
    run: own_run::OwnRun,
    /// A Stop was sent for it.
    stopped: bool,
    /// Past this the run is let go (a host that never answers).
    deadline: Instant,
}
impl CaptureWorkspace {
    pub fn new(path: Option<PathBuf>) -> Self {
        let path = path.unwrap_or_else(crate::capture_client::default_path);
        let loaded = Config::load(&path);
        let (offsets, offsets_error) = focus_offsets::FocusOffsetSetting::load(
            &focus_offsets::FocusOffsetSetting::path(&path),
        );
        let (lamp_setting, lamp_error) = lamp::LampSetting::load(&lamp::LampSetting::path(&path));
        let (plan_settings, plan_settings_error) =
            plan_settings::PlanSettings::load(&plan_settings::PlanSettings::path(&path));
        let (step_offer_setting, step_offer_error) =
            step_offer::Setting::load(&step_offer::Setting::path(&path));
        let error = loaded
            .as_ref()
            .err()
            .map(|e| format!("{e:#}"))
            .or(offsets_error)
            .or(lamp_error)
            .or(plan_settings_error)
            .or(step_offer_error);
        let calibration_cost = plan_settings
            .by_capture_time()
            .then(|| {
                let stand =
                    measure::LensMemory::load(&path.with_file_name("capture-lens-memory.json"))
                        .stand;
                exposure_rule::calibration_cost(
                    stand.longest_s(None),
                    plan_settings.plan.stillness_probe,
                )
            })
            .flatten();
        Self {
            probe_put_back: None,
            probe_found_light_off: false,
            probe_light_owed: false,
            probe_remove_owed: Vec::new(),
            probe_cancelled: None,
            lamp: lamp::LampCheck {
                setting: lamp_setting,
                ..Default::default()
            },
            calibration_cost,
            plan_settings,
            step_offer_setting,
            step_offer: None,
            step_offer_why: None,
            step_offer_restore: None,
            still_probe: measure::StillProbe::Idle,
            hold_measure: None,
            still_probe_powers: None,
            hold_form_fixture: None,
            leaving_capture: false,
            focus_offsets: offsets,
            config: loaded.unwrap_or_default(),
            path,
            connection: None,
            error,
            draft: Plan::default(),
            confirmed_plan: Plan::default(),
            draft_revision: 0,
            draft_dirty: false,
            acknowledge_uncertain: false,
            folder_picker: None,
            folder_draft: String::new(),
            folder_dirty: false,
            selected_stack: 0,
            painted_ready: false,
            phone_open: false,
            phone_texture: None,
            focus_target: 0,
            focus_pending: None,
            focus_flight: None,
            schedule_ui: Default::default(),
            follow_enabled: true,
            stack_when_done: true,
            follower: None,
            follow_refused: None,
            finished_capture: None,
            follow_note: None,
            engine: None,
            calibration: tools::Calibration::Idle,
            step_report: Default::default(),
            compact_estimate: Default::default(),
            compact_apply: Default::default(),
            compact_confirm: false,
            test_shot: test_shot::TestShot::Idle,
            proof_picture: proof_picture::ProofPicture::Idle,
            guide_frames_on: false,
            body_first_on: false,
            guide_frames: guide_frames::GuideFrames::Idle,
            test_shot_exposure: None,
            test_shot_f_number: None,
            connect_wait: None,
            connect_note: None,
            confirm: None,
            station_open: None,
            shown: false,
            unfollowed_sequence: None,
            unfollowed_asked: None,
            unfollowed_run: None,
            notice_read: 0,
            selected_stopped: 0,
            station: station::Station::default(),
            stillness: Default::default(),
            restore_four_after_calibration: false,
            four_owed: false,
            pass_requests: PassRequests::default(),
            pending_subject: None,
            pending_highlight: None,
            survey_frames: Default::default(),
            auto_subject: Default::default(),
            pass: Default::default(),
            light_on_since: None,
            light_seen: None,
            kept_checked: false,
            discard_sequence: None,
            capturing_stack: None,
            stop_sequence: None,
            stop_unnamed: None,
            survey_watch: None,
            survey_price: None,
            survey_price_at: None,
            connect_position: None,
            lens_moved: false,
            depth_cache: None,
            held: Default::default(),
            marked_at: None,
            fill_queue: Default::default(),
            fill_note: None,
            proof: Default::default(),
            proof_base_shutter: None,
            proof_retry: None,
            proof_tries: 0,
            stacked_highlights: None,
            core: None,
            core_ready: None,
            core_error: None,
        }
    }
    fn calibrating(&self) -> bool {
        self.calibration.running() || self.pass.running()
    }
    /// The calibration's depth map for the Depth lens (spec 6.1): from the
    /// survey's RAW tiles once read, else from the live sweep's.
    pub(crate) fn depth_map(&mut self) -> Option<std::sync::Arc<live::DepthMap>> {
        let f = &self.pass.facts;
        let revision = f.revision;
        if let Some((r, m)) = &self.depth_cache
            && *r == revision
        {
            return m.clone();
        }
        let map = self.build_depth_map(revision).map(std::sync::Arc::new);
        self.depth_cache = Some((revision, map.clone()));
        map
    }
    fn build_depth_map(&self, revision: u64) -> Option<live::DepthMap> {
        let mut map = self.build_depth_map_only(revision)?;
        // The Still lens: the last proof plane's check (spec 6.1).
        let active = auto_subject::active_px(None).map(|v| v as f32);
        map.still = self.pass.facts.proofs.last().and_then(|p| {
            let (cols, rows, tile, local) = p.map.clone()?;
            Some(live::StillMap {
                cols,
                rows,
                extent: [
                    cols as f32 * tile / active[0],
                    rows as f32 * tile / active[1],
                ],
                local,
                limit: p.limit_px.unwrap_or(0.51) as f32,
                verdict: measure::proof_line(std::slice::from_ref(p))
                    .and_then(|l| l.split(':').next().map(str::to_owned))
                    .unwrap_or_default(),
            })
        });
        Some(map)
    }
    fn build_depth_map_only(&self, revision: u64) -> Option<live::DepthMap> {
        let f = &self.pass.facts;
        if let Some(v) = &f.survey
            && let Some(m) = v.get("maps")
            && let (Some(cols), Some(rows), Some(focus)) = (
                m["cols"].as_u64(),
                m["rows"].as_u64(),
                m["focus"].as_array(),
            )
        {
            let (cols, rows) = (cols as usize, rows as usize);
            let focus: Vec<Option<f64>> = focus.iter().map(Value::as_f64).collect();
            let d = &v["depth"];
            let active = auto_subject::active_px(None).map(|v| v as f32);
            let tile = m["tile_px"].as_f64().unwrap_or(64.0) as f32;
            if focus.len() == cols * rows
                && let (Some(lo), Some(hi)) =
                    (d["in_focus_first"].as_f64(), d["in_focus_last"].as_f64())
            {
                return Some(live::DepthMap {
                    revision,
                    cols,
                    rows,
                    focus,
                    lo,
                    hi,
                    source: "from RAW",
                    depth: v["step"]["width"]
                        .as_f64()
                        .unwrap_or(measure::DEFAULT_DEPTH),
                    extent: [
                        cols as f32 * tile / active[0],
                        rows as f32 * tile / active[1],
                    ],
                    anchor: f.busiest,
                    light: (|| {
                        let level: Vec<f32> = m["level"]
                            .as_array()?
                            .iter()
                            .map(|v| v.as_f64().unwrap_or(0.0) as f32)
                            .collect();
                        let glint: Vec<f32> = m["glint"]
                            .as_array()?
                            .iter()
                            .map(|v| v.as_f64().unwrap_or(0.0) as f32)
                            .collect();
                        let subject: Vec<bool> = m["subject"]
                            .as_array()?
                            .iter()
                            .map(|v| v.as_bool().unwrap_or(false))
                            .collect();
                        let n = cols * rows;
                        (level.len() == n && glint.len() == n && subject.len() == n).then_some(
                            live::LightMap {
                                level,
                                glint,
                                subject,
                                long_s: m["long_s"].as_f64()?,
                            },
                        )
                    })(),
                    still: None,
                });
            }
        }
        let p = f.peaks.as_ref()?;
        let (lo, hi) = p.range?;
        Some(live::DepthMap {
            revision,
            cols: p.cols,
            rows: p.rows,
            focus: p.focus.clone(),
            lo,
            hi,
            source: "from the live sweep, coarse",
            depth: measure::DEFAULT_DEPTH,
            extent: f.preview_size.map_or([1.0, 1.0], |[w, h]| {
                [
                    (p.cols * sweep::TILE) as f32 / w.max(1) as f32,
                    (p.rows * sweep::TILE) as f32 / h.max(1) as f32,
                ]
            }),
            anchor: f.busiest,
            light: None,
            still: None,
        })
    }
    /// The rail's bars from the calibration (spec 6.3): the survey's tiles
    /// in focus per frame, else the live sweep's kept peaks counted per
    /// sweep position; with the rail's caption.
    pub(crate) fn rail_samples(
        &self,
    ) -> Option<(Vec<crate::capture_client::host::SurveySample>, String)> {
        use crate::capture_client::host::SurveySample;
        let f = &self.pass.facts;
        if let Some(pp) = f
            .survey
            .as_ref()
            .and_then(|v| v["depth"]["per_position"].as_array())
            .filter(|a| !a.is_empty())
        {
            let samples = pp
                .iter()
                .filter_map(|p| {
                    let pos = p.get(0)?.as_f64()?;
                    let n = p.get(1)?.as_f64()?;
                    Some(SurveySample {
                        position: pos.round().clamp(0.0, 65535.0) as u16,
                        scores: vec![Some(n as f32)],
                    })
                })
                .collect();
            return Some((
                samples,
                "calibration: subject tiles in focus, from RAW".into(),
            ));
        }
        let p = f.peaks.as_ref()?;
        let (a, b) = p.window;
        let n = f.sweep_positions.max(2);
        let spacing = (b - a) / (n - 1) as f64;
        let mut counts = vec![0u32; n];
        for v in p.focus.iter().flatten() {
            let i = ((v - p.offset - a) / spacing).round();
            if i >= 0.0 && (i as usize) < n {
                counts[i as usize] += 1;
            }
        }
        let samples = counts
            .iter()
            .enumerate()
            .map(|(i, c)| SurveySample {
                position: (a + spacing * i as f64).round().clamp(0.0, 65535.0) as u16,
                scores: vec![Some(*c as f32)],
            })
            .collect();
        Some((
            samples,
            "calibration: tiles in focus, from the live sweep".into(),
        ))
    }
    /// Deletes a kept survey run (at Start, New capture or the next
    /// calibration): only a run this desktop took as a survey.
    pub(crate) fn drop_survey_run(&mut self) {
        // A run kept by an earlier desktop goes too.
        let path = self.lens_memory_path();
        let mut memory = measure::LensMemory::load(&path);
        let earlier = memory.kept_survey.take();
        if earlier.is_some() {
            let _ = memory.save(&path);
        }
        for run in earlier
            .into_iter()
            .filter(|r| Some(r) != self.pass.facts.survey_run.as_ref())
        {
            own_run::remove(&run, None);
        }
        if let Some(run) = self.pass.facts.survey_run.take() {
            own_run::remove(&run, None);
        }
        self.core = None;
        self.core_ready = None;
    }
    /// Pins a tile of the survey's grid: its core sample is read from the
    /// kept survey on a worker.
    pub(crate) fn pin_tile(&mut self, tile: (usize, usize)) {
        let Some(run) = self.pass.facts.survey_run.clone() else {
            self.core_error =
                Some("The survey's RAWs are not kept: calibrate again to sample a tile".into());
            return;
        };
        let focus = self.pass.facts.survey.as_ref().and_then(|v| {
            let m = &v["maps"];
            let cols = m["cols"].as_u64()? as usize;
            m["focus"].as_array()?.get(tile.1 * cols + tile.0)?.as_f64()
        });
        let Some(focus) = focus else {
            self.core_error = Some("This tile has no focus".into());
            return;
        };
        self.core_error = None;
        self.core_ready = None;
        self.core = Some(crate::jobs::spawn_task("strehl-core-sample", move |_| {
            core_sample::read(&run, tile, focus)
        }));
    }
    fn poll_core(&mut self) {
        if let Some(task) = &self.core {
            match task.receiver.try_recv() {
                Ok(Ok(c)) => {
                    self.core_ready = Some(std::sync::Arc::new(c));
                    self.core = None;
                }
                Ok(Err(e)) => {
                    self.core_error = Some(e);
                    self.core = None;
                }
                Err(std::sync::mpsc::TryRecvError::Empty) => {}
                Err(std::sync::mpsc::TryRecvError::Disconnected) => self.core = None,
            }
        }
    }
    /// Runs a stopped pass's remaining stages, from the light's wait on;
    /// what it measured stays.
    pub fn resume_pass(&mut self) -> anyhow::Result<()> {
        anyhow::ensure!(!self.calibrating(), "A calibration is running");
        anyhow::ensure!(
            self.pass.facts.peaks.is_some() && self.pass.facts.busiest.is_some(),
            "The sweep did not finish: calibrate again"
        );
        self.pass.stage = measure::Stage::Light { sent: false };
        self.pass.stopped_in = None;
        Ok(())
    }
    /// The column's view of the pass, with rule 2's values and staleness.
    /// Lane closeup-cal (review F3): after a pass whose kept range reached a
    /// lens end, the bounds the fill sets are held where the host's travel
    /// check accepts them ([`plan::startable`]). Otherwise as given.
    pub(crate) fn fence_bounds(
        &self,
        s: &Snapshot,
        intents: Vec<plan::PlanIntent>,
    ) -> Vec<plan::PlanIntent> {
        let (low, high) = self.pass.facts.lens_cut;
        if !self.pass.extend || (low.is_none() && high.is_none()) {
            return intents;
        }
        intents
            .into_iter()
            .map(|i| match i {
                plan::PlanIntent::UseSubjectBounds(lo, hi) => {
                    let (lo, hi) = plan::startable(lo, hi, s);
                    plan::PlanIntent::UseSubjectBounds(lo, hi)
                }
                other => other,
            })
            .collect()
    }
    pub(crate) fn pass_view(&self, s: &Snapshot, now: Instant) -> plan::PassView {
        let mut v = self.pass.view(
            now,
            self.light_on_for(now),
            s.host.capabilities.exposure_tiers,
        );
        v.proving = self.proof.running();
        v.held = self.held;
        // Lane qf-survey: the survey's price, beside Calibrate.
        v.survey_price = self.survey_price.clone();
        // C2 under ruling 2: with its switch off the plan does not use the
        // coherent width, so the readout does not show it (a survey run
        // with the switch on may still carry it).
        if !self.plan_settings.coherent_step() {
            v.rows.retain(|r| r[0] != "Coherent width");
        } else if let Some(survey) = &self.pass.facts.survey {
            // On: the row states the planner's step and its share of the
            // width (computed: the planner holds 0.6 to the five-frame
            // bound), not the estimator's own 0.45.
            let marks = s.host.bounds_set().then(|| s.host.plan_bounds());
            if let Some(mut row) = step_plan::planned(survey, marks).and_then(|step| {
                measure::coherent_row(
                    survey,
                    measure::measured_bounds(survey, None),
                    Some((
                        step,
                        f64::from(step)
                            / survey["step"]["coherent"]["width"].as_f64().unwrap_or(1.0),
                    )),
                )
            }) {
                // Today's plan stands (too shallow, too little saved, ends unseen).
                if step_plan::planned(survey, marks) != self.planned_step(s, survey) {
                    row[1].push_str("; today's plan kept");
                }
                for r in v.rows.iter_mut().filter(|r| r[0] == "Coherent width") {
                    *r = row.clone();
                }
            }
        }
        // C1 rework 5: what the rule adds to a calibration (computed when
        // the workspace opens and when the stand's record changes).
        if self.plan_settings.by_capture_time() {
            v.calibration_cost = self.calibration_cost.clone();
        }
        // C1 second rework, point 6: the probe's stage, beside its Cancel.
        v.probe_line = match &self.still_probe {
            measure::StillProbe::Capturing { long_dir: None, .. } => {
                Some("Stillness probe: the long group…".into())
            }
            measure::StillProbe::Capturing { .. } => {
                Some("Stillness probe: the short group…".into())
            }
            measure::StillProbe::Measuring { .. } => {
                Some("Stillness probe: reading its frames…".into())
            }
            _ => None,
        };
        if let Some(survey) = &self.pass.facts.survey {
            v.values =
                measure::calibrated(survey, s.host.bounds_set().then(|| s.host.plan_bounds()));
            // C2, behind its switch: the column's step marker is the step
            // the pass sets (`step_plan`).
            if self.plan_settings.coherent_step()
                && let Some(step) = self.planned_step(s, survey)
                && v.values.step.is_some()
            {
                v.values.step = Some(step);
            }
            // C1, behind its switch: the exposure marker is the rule's
            // choice (not with Body first, the owner's choice for the
            // session).
            if self.plan_settings.by_capture_time()
                && !self.body_first_on
                && let Some(Ok(choice)) = &self.pass.facts.exposure_rule
                && v.values.shutter.is_some()
            {
                v.values.shutter = Some(choice.chosen.shutter);
                v.values.iso = Some(choice.chosen.iso);
            }
            if self.plan_settings.by_capture_time() {
                v.exposure_rule = self.pass.facts.exposure_rule.clone();
            }
            v.stale = self.pass_stale(s);
        }
        // Lane step-offer: the option and the measured step's line (the
        // column's values stay the calibration's: Use is a hand edit).
        v.step_offer = self.step_offer_shown(s);
        v.resumable = matches!(self.pass.stage, measure::Stage::Failed(_))
            && self.pass.facts.busiest.is_some()
            && self.pass.stopped_in.is_some_and(|st| st != "sweep");
        let subject = self.station.plan.subject.trim();
        if !subject.is_empty()
            && let Some(e) = measure::LensMemory::load(&self.lens_memory_path())
                .subjects
                .get(subject)
        {
            let days = (std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(0, |d| d.as_secs())
                .saturating_sub(e.unix))
                / 86_400;
            v.last = Some(format!(
                "Last calibrated {}: in focus {} \u{2013} {}; the sweep starts there",
                match days {
                    0 => "today".to_owned(),
                    1 => "yesterday".to_owned(),
                    d => format!("{d} days ago"),
                },
                style::focus_units(e.in_focus[0].round() as u16),
                style::focus_units(e.in_focus[1].round() as u16)
            ));
        }
        v
    }
    /// Fix round 2026-12-09: what "Body first" needs from the camera and
    /// the stillness check when a calibration fills; `None` while it is off.
    /// The step a finished pass sets with the planner's switches as they are
    /// (C2's saving rule included), for the column's step marker: the fill with
    /// the step not held.
    pub(crate) fn planned_step(&self, s: &Snapshot, survey: &serde_json::Value) -> Option<u16> {
        let held = measure::Held {
            step: false,
            ..self.held
        };
        let (intents, _, _) = measure::plan_fill(
            survey,
            held,
            s.host.bounds_set().then(|| s.host.plan_bounds()),
            self.body_first_fill(s),
            &self.plan_settings,
            self.pass.facts.exposure_rule.as_ref(),
            Some(step_plan_pace(s)),
        );
        intents.iter().find_map(|i| match i {
            plan::PlanIntent::SetStep(x) => Some(*x),
            _ => None,
        })
    }

    /// Why the finished pass's facts no longer hold (spec 5.5), if they do
    /// not: the outline changed, the aperture moved without a known offset,
    /// or the light was settling. `None` without a survey.
    pub(crate) fn pass_stale(&self, s: &Snapshot) -> Option<String> {
        self.pass.facts.survey.as_ref()?;
        let outline = format!(
            "{:?}",
            s.host
                .plan
                .as_ref()
                .and_then(|p| p.subject.as_ref())
                .map(|x| &x.rings)
        );
        let f_now = s.host.exposure.as_ref().and_then(|e| e.f_number);
        match &self.pass.outline_key {
            Some(k) if *k != outline => Some("The outline changed after the survey".into()),
            _ => aperture::stale(
                self.pass.facts.f_number,
                f_now,
                self.calibration_focus_offset(s),
            )
            .or_else(|| {
                self.pass
                    .facts
                    .light_on_seconds
                    .filter(|s| *s < measure::LIGHT_SETTLED.as_secs_f64())
                    .map(|_| "Measured while the light was settling".into())
            }),
        }
    }
    /// The engine's arguments for a calibration's frames: `strehl survey`
    /// (with the width when [`Self::measures_width`], and C5's rung rule when
    /// the owner set it) or `strehl focus-step`.
    pub(crate) fn calibration_args(
        &self,
        survey: bool,
        run: &std::path::Path,
    ) -> Vec<std::ffi::OsString> {
        let mut args = tools::measure_args(survey, run, self.measures_width());
        // Frontier C5: the rung rule, when the owner set it.
        if survey {
            args.extend(self.lamp.setting.survey_args());
        }
        args
    }
    /// The survey measures the coherent width: C2's switch, or the step
    /// offer's option (lane step-offer).
    pub(crate) fn measures_width(&self) -> bool {
        self.plan_settings.coherent_step() || self.step_offer_setting.offer
    }
    /// Lane step-offer: the measured step of the finished pass, worked out
    /// against its fill as the pass made it (the same marks, held values and
    /// switches). Nothing with the option off, or with C2's own switch on.
    pub(crate) fn refresh_step_offer(&mut self, s: &Snapshot) {
        self.step_offer = None;
        self.step_offer_why = None;
        if !self.step_offer_setting.offer || self.plan_settings.coherent_step() {
            return;
        }
        let Some(survey) = &self.pass.facts.survey else {
            return;
        };
        let marks = s.host.bounds_set().then(|| s.host.plan_bounds());
        match step_offer::measured_step(
            survey,
            self.held,
            marks,
            self.body_first_fill(s),
            &self.plan_settings,
            self.pass.facts.exposure_rule.as_ref(),
            Some(step_plan_pace(s)),
        ) {
            Ok(offer) => {
                self.step_offer = Some(step_offer::Offer {
                    pass: self.pass.finished,
                    ..offer
                })
            }
            Err(why) => self.step_offer_why = Some(why),
        }
    }
    /// Lane step-offer: the option, and the line once the finished pass's
    /// own values are on the host (none while they are being sent, and none
    /// from a stale calibration: review D5).
    pub(crate) fn step_offer_shown(&self, s: &Snapshot) -> step_offer::Shown {
        let on = self.step_offer_setting.offer;
        let settled = matches!(self.pass.stage, measure::Stage::Done)
            && self.fill_queue.is_empty()
            && self.station.mark_at.is_none()
            && self.station.mark_queue.is_empty();
        let view = self
            .step_offer
            .as_ref()
            .filter(|_| on && settled && !self.plan_settings.coherent_step())
            .filter(|_| self.pass_stale(s).is_none())
            .filter(|o| o.pass == self.pass.finished)
            .and_then(|o| {
                // The table's own rule ("Steps up to N keep the detail").
                let edge = self.calibration_result()["width"]
                    .as_f64()
                    .map(guide::detail_edge);
                step_offer::view(o, s, self.calibration_focus_offset(s), edge)
            });
        // A Use's groups' spacing, while it stands and is held (the card
        // names it; Accept all puts it back). Never with the option off.
        let spacing = self
            .step_offer_restore
            .filter(|_| on && self.held.exposure)
            .and_then(|r| {
                let every = s.host.plan.as_ref()?.highlight?.every;
                (every != r.every).then_some((every, r.every))
            });
        step_offer::Shown { on, view, spacing }
    }

    pub(crate) fn body_first_fill(&self, s: &Snapshot) -> Option<measure::BodyFirstFill> {
        self.body_first_on.then(|| measure::BodyFirstFill {
            offered: s
                .host
                .exposure
                .as_ref()
                .map(|e| e.shutter_options.clone())
                .unwrap_or_default(),
            longest: self.stillness.longest(),
        })
    }
    /// V5: lens units from the calibration's aperture to the camera's now
    /// (0 when the same, off or unknown).
    pub(crate) fn calibration_focus_offset(&self, s: &Snapshot) -> f64 {
        self.focus_offsets.between(
            s.host.lens_travel.lens.as_deref(),
            self.pass.facts.f_number,
            s.host.exposure.as_ref().and_then(|e| e.f_number),
        )
    }
    /// Where these settings were read from, for a test that it was no real folder.
    #[cfg(test)]
    pub(crate) fn settings_path(&self) -> &std::path::Path {
        &self.path
    }
    /// The lens memory beside `capture.json` (spec 8).
    fn lens_memory_path(&self) -> PathBuf {
        self.path.with_file_name("capture-lens-memory.json")
    }
    /// How long the light has been on, as this desktop saw it.
    pub(crate) fn light_on_for(&self, now: Instant) -> Option<Duration> {
        self.light_on_since.map(|t| now.duration_since(t))
    }
    /// A run the desktop knows is not a stack: a test shot (by its
    /// manifest, or one this desktop took), a survey, or a sequence it
    /// stopped waiting for.
    pub(super) fn not_a_stack(&self, s: &Snapshot) -> bool {
        s.in_progress.as_ref().is_some_and(|r| r.test)
            || self.test_shot.running()
            || self.lamp.running()
            || self.calibrating()
            || (self.unfollowed_sequence.is_some()
                && self.unfollowed_sequence == s.host.sequence_id
                && s.host.phase.capturing()
                && s.in_progress
                    .as_ref()
                    .is_some_and(|r| self.unfollowed_run.as_ref() == Some(&r.folder)))
    }
    /// The light warmup a capture waits through when the host manages power.
    fn warmup(s: &Snapshot) -> Duration {
        Duration::from_secs(
            s.host
                .power
                .as_ref()
                .filter(|p| p.manage_stack)
                .and_then(|p| p.warmup_seconds)
                .unwrap_or(0),
        )
    }
    /// The survey's capture time limit: [`tools::SURVEY_TIMEOUT`] plus the
    /// light warmup.
    fn survey_deadline(s: &Snapshot, now: Instant) -> Instant {
        now + tools::SURVEY_TIMEOUT + Self::warmup(s)
    }
    /// Advances the step calibration, the test shot, the connect wait and the
    /// background engine jobs; gives up any wait past its time limit.
    fn poll_tools(&mut self) {
        self.step_report.poll();
        self.compact_estimate.poll();
        self.compact_apply.poll();
        let Some(connection) = &self.connection else {
            return;
        };
        let s = connection.snapshot();
        let now = Instant::now();
        // A stopped survey, once the host has finished it: its RAWs go.
        if let Some((seq, asked)) = self.discard_sequence.clone()
            && s.host.sequence_id == Some(seq)
            && !s.host.busy
            && !s.host.phase.capturing()
        {
            self.discard_sequence = None;
            if let Some(run) = s.host.last_receipt_run() {
                own_run::remove(&run, Some(&asked));
            }
        }
        // Review of lane qf-survey (decision 4): a survey given up on before
        // the host named its run, watched until the Stop's wait runs out; once
        // named, its Stop is asked for below. Review of the check: after the
        // owner's Stop (`discard`) the watch lasts while the host still lists
        // the request unstarted, past that wait, and a survey named late is
        // given a fresh wait for its Stop: the owner's Stop never lapses into
        // a survey that then runs to its end. The watch ends when the host
        // names the run, refuses it or no longer lists it.
        if let Some((mut run, until, discard)) = self.stop_unnamed.take() {
            let lost = matches!(run.observe(&s), own_run::Sight::Lost(_));
            let now = Instant::now();
            match run.named() {
                Some(q) => {
                    let until = if discard {
                        until.max(now + STOP_SEQUENCE_WAIT)
                    } else {
                        until
                    };
                    self.stop_sequence = Some((q, until, run.asked.clone()));
                    if discard {
                        self.discard_sequence = Some((q, run.asked.clone()));
                    }
                }
                None if !lost && (discard || now <= until) => {
                    self.stop_unnamed = Some((run, until, discard));
                }
                None => {}
            }
        }
        // H18: a stopped survey stops on the host too.
        // Done when the host has moved past it or ended it, the wait is
        // over, or the Stop was sent.
        if let Some((seq, until, asked)) = self.stop_sequence.clone()
            && (Instant::now() > until
                || s.host.sequence_id.is_some_and(|id| id > seq)
                || (s.host.sequence_id == Some(seq) && !s.host.phase.active())
                || (s.fresh()
                    && s.host.sequence_id == Some(seq)
                    && s.host.phase.capturing()
                    // Lane no-drop: a Stop goes ahead of requests waiting.
                    && s.takes_first()
                    // Lane g1: never another run that took the number.
                    && s.in_progress.as_ref().is_some_and(|r| {
                        asked.judge(&r.folder) == own_run::Judgement::Mine
                    })
                    && s.request(Command::Stop {})
                        .and_then(|r| self.submit(r))
                        .is_ok()))
        {
            self.stop_sequence = None;
        }
        // A survey an earlier desktop kept is of no use to this one.
        if !self.kept_checked {
            self.kept_checked = true;
            if self.pass.facts.survey_run.is_none()
                && measure::LensMemory::load(&self.lens_memory_path())
                    .kept_survey
                    .is_some()
            {
                self.drop_survey_run();
            }
        }
        let Some(connection) = &self.connection else {
            return;
        };
        if let Some(run) = self.test_shot.poll(&s, now) {
            connection.mark_test_run(run);
        }
        // Lane g1: the request's id comes back, so a caller finds the run
        // the host started for it.
        let mut send = |command| -> anyhow::Result<String> {
            let request = s.request(command)?;
            let id = request.id.clone();
            connection.command(request)?;
            Ok(id)
        };
        if let Some(run) = self.proof_picture.poll(&s, now, &mut send) {
            connection.mark_test_run(run);
        }
        if let Some(run) = self.guide_frames.poll(&s, now, &mut send) {
            connection.mark_test_run(run);
        }
        // Frontier C5: the lamp check; one at the end of each calibration
        // when the owner asked for it, once the camera is free.
        if let Some(run) = self.lamp.poll(&s, now, &mut send) {
            connection.mark_test_run(run);
        }
        if self.lamp.pass_seen != self.pass.finished {
            self.lamp.pass_seen = self.pass.finished;
            self.lamp.wanted |=
                self.lamp.setting.check_in_calibration && self.pass.finished.is_some();
        }
        // The light's time on, and the lens where the camera connected.
        // A switch seen here is remembered (lens memory), so a desktop
        // opened with the light on knows how long it has been on.
        let unix = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_secs());
        match s.host.power.as_ref().and_then(|p| p.light.on) {
            Some(true) if self.light_on_since.is_none() => {
                let path = self.lens_memory_path();
                let mut memory = measure::LensMemory::load(&path);
                let since = match (self.light_seen, memory.light_on_seconds(unix)) {
                    // Seen off, now on: switched on now.
                    (Some(false), _) | (_, None) => {
                        memory.light_on_unix = Some(unix);
                        let _ = memory.save(&path);
                        now
                    }
                    (_, Some(seconds)) => {
                        now.checked_sub(Duration::from_secs(seconds)).unwrap_or(now)
                    }
                };
                self.light_on_since = Some(since);
                self.light_seen = Some(true);
            }
            Some(false) if self.light_seen != Some(false) => {
                self.light_on_since = None;
                self.light_seen = Some(false);
                let path = self.lens_memory_path();
                let mut memory = measure::LensMemory::load(&path);
                memory.light_off_unix = Some(unix);
                let _ = memory.save(&path);
            }
            _ => {}
        }
        if s.fresh() && s.host.connected {
            if self.connect_position.is_none() {
                self.connect_position = s.host.position;
            } else if s.host.position.is_some() && s.host.position != self.connect_position {
                self.lens_moved = true;
            }
        } else if s.fresh() {
            self.connect_position = None;
            self.lens_moved = false;
        }
        // Four-shot is set again (by a calibration's restore or the owner).
        if self.four_owed && s.fresh() && s.host.shots_per_plane == Some(4) && !self.calibrating() {
            self.four_owed = false;
        }
        if let Some((ratio, x, y)) = self.stillness.poll(&s, now) {
            // The magnifier as it was before the check.
            self.command(&s, Command::Magnify { ratio, x, y });
        }
        // Plan S2/S3: the survey's frames, and a selection found from them.
        self.survey_frames.observe(&s);
        self.auto_subject.poll();
        if let Some(subject) = self.auto_subject.take_unsent() {
            self.apply_live(&s, live::LiveIntent::SetSubject(Some(subject)));
        }
        // Plan X2: the highlight plan of a chosen advice, after its exposure.
        if self.pending_highlight.is_some()
            && s.fresh()
            && !s.pending
            && s.host.editable
            && s.host.capabilities.exposure_tiers
            && !s.host.phase.active()
        {
            let highlight = self.pending_highlight.take().flatten();
            self.command(&s, Command::Highlight { highlight });
        }
        // The subject's last outline, once the camera is ready for it.
        if self.pending_subject.is_some()
            && s.fresh()
            && !s.pending
            && s.host.editable
            && s.host.capabilities.subject
            && !s.host.phase.active()
        {
            let subject = self.pending_subject.take();
            self.command(&s, Command::Subject { subject });
        }
        let Some(connection) = &self.connection else {
            return;
        };
        // A survey or test shot the desktop stopped waiting for is kept out
        // of the lists once its folder is known (it is not deleted).
        if self.unfollowed_sequence.is_some() && self.unfollowed_sequence == s.host.sequence_id {
            let run = if s.host.phase.capturing() {
                s.in_progress.as_ref().map(|r| r.folder.clone())
            } else {
                s.host.last_receipt_run()
            };
            // Lane g1: only the run that was asked for; another run that
            // took the number stays listed and followed.
            if let Some(run) = run
                && self.unfollowed_run.as_ref() != Some(&run)
                && self
                    .unfollowed_asked
                    .as_ref()
                    .is_some_and(|a| a.judge(&run) == own_run::Judgement::Mine)
            {
                connection.mark_test_run(run.clone());
                self.unfollowed_run = Some(run);
            }
        }
        if let Some(wait) = &mut self.connect_wait
            && let Some(outcome) = wait.poll(&s, now)
        {
            self.connect_note = match outcome {
                tools::ConnectOutcome::Connected => None,
                tools::ConnectOutcome::Failed(why) => Some(why),
                tools::ConnectOutcome::TimedOut => Some(format!(
                    "The camera did not connect within {} s. Check its switch, the USB cable and USB Remote Shoot mode, then connect again.",
                    tools::CONNECT_TIMEOUT.as_secs()
                )),
            };
            self.connect_wait = None;
        }
        self.poll_station(&s);
        // A bound being marked (a calibration's measured range, the subject
        // bounds) moves the lens whether or not the station is painted: the
        // move went out only from the station's paint, so a pass finished
        // while the owner was elsewhere, or headless, timed its marks out
        // and kept the old ones (W2, the rig 2026-11-28).
        if self.station.mark_at.is_some() {
            self.flush_focus(&s);
        }
        self.poll_pass(&s, now);
        self.refresh_survey_price(&s, now);
        self.poll_proof(&s, now);
        // Not while guide frames run: they send the stack's Start from their
        // own poll once their sweep is done (review of the integration).
        if self.lamp.wanted
            && !self.lamp.running()
            && !self.still_probe.running()
            && !self.guide_frames.running()
            && !self.calibrating()
            && !self.proof.running()
            && self.pass.facts.proofs.len() >= self.pass.facts.proofs_wanted
            && !self.test_shot.running()
            && !self.proof_picture.running()
            && self.fill_queue.is_empty()
            && self.station.mark_at.is_none()
            && self.station.mark_queue.is_empty()
            && self.pending_highlight.is_none()
            && !s.host.phase.active()
        {
            let since = self.light_on_since;
            if self.lamp.start(&s, since).is_ok() {
                self.lamp.wanted = false;
            }
        }
        self.poll_still_probe(&s, now);
        self.poll_hold_measure(&s, now);
        self.poll_core();
        // One filled value a frame, each once the camera is ready for it,
        // and not in a poll that already sent something (the outline or a
        // highlight plan above): the second request would be refused and
        // its value lost (X57).
        if !self.fill_queue.is_empty()
            && s.fresh()
            && !s.pending
            && !self.connection.as_ref().is_some_and(Connection::pending)
            && s.host.editable
            && !s.host.busy
            && self.station.mark_at.is_none()
            && self.station.mark_queue.is_empty()
            && self.pending_highlight.is_none()
            && let Some(intent) = self.fill_queue.pop_front()
        {
            self.apply_plan(&s, intent);
        }
        // What the queue's values are told with, once they are all sent
        // (each sent command clears the line, so it is said after them).
        if self.fill_queue.is_empty()
            && self.station.mark_at.is_none()
            && self.station.mark_queue.is_empty()
            && self.error.is_none()
            && let Some(note) = self.fill_note.take()
        {
            self.error = Some(note);
        }
        use tools::Calibration as C;
        let stage_before = self.calibration.stage();
        let state = std::mem::replace(&mut self.calibration, C::Idle);
        let host = &s.host;
        let idle = !host.busy && host.editable;
        let shots = host.shots_per_plane;
        // The camera went away while the calibration waited for it (switched
        // off, or an older controller's "manage power" after the survey):
        // waiting for it would never end.
        let gone = !host.connected && !host.busy;
        self.calibration = match state {
            C::Switching { .. } if gone => C::Failed(
                "The camera switched off during the calibration: turn it on and calibrate again"
                    .into(),
            ),
            C::Restoring { result, .. } if gone && result["error"].is_string() => {
                C::Failed(format!(
                    "{}. The camera switched off before four-shot could be set again: set it when the camera is back",
                    result["error"].as_str().unwrap_or_default()
                ))
            }
            C::Restoring { mut result, .. } if gone => {
                let summary = result["summary"].as_str().unwrap_or("").to_owned();
                result["summary"] = json!(format!(
                    "{summary} The camera switched off before four-shot could be set again: set it when the camera is back."
                ));
                C::Done(result)
            }
            C::Switching {
                restore_four,
                positions,
                shutters,
                round,
                arm,
                ..
            } if idle && shots == Some(1) => {
                let survey = shutters.is_some();
                let kind = if host.capabilities.survey_kind {
                    PositionsKind::Survey
                } else {
                    PositionsKind::Positions
                };
                // Lane g1: what the run must be to be read or deleted.
                let asked = own_run::Asked::new(
                    if kind == PositionsKind::Survey {
                        own_run::SURVEY
                    } else {
                        own_run::POSITIONS
                    },
                    Some(positions.clone()),
                    Some(1),
                );
                // The dense cluster's step: the two-shutter survey takes
                // pairs at one position (owner, 2026-11-24: their gap of 0
                // made the second round a survey 1 unit apart).
                let spacing = if survey {
                    tools::SURVEY_SPACING
                } else {
                    positions
                        .windows(2)
                        .map(|w| w[0].abs_diff(w[1]))
                        .find(|d| *d > 0)
                        .unwrap_or(1)
                };
                match s
                    .request(Command::CapturePositions {
                        positions,
                        // "Manage power" would switch the camera off after the
                        // survey, before a second survey or four-shot is set again.
                        keep_power_on: true,
                        // W8b: its manifest says it is not a stack, for any
                        // desktop that reads it later.
                        kind,
                        shutters,
                    })
                    .and_then(|r| self.submit_capture(r))
                {
                    Ok(request) => C::Capturing {
                        restore_four,
                        run: own_run::OwnRun::sent(&s, asked, request, now),
                        round,
                        spacing,
                        survey,
                        arm,
                        // Lane qf-survey: the pass's survey is given its
                        // plan's own time (`SurveyPlanned::deadline_s`, the
                        // light's warm-up in it); every other run as before.
                        deadline: match self.pass.facts.survey_plan.as_ref().filter(|_| {
                            survey && matches!(self.pass.stage, measure::Stage::Survey { .. })
                        }) {
                            Some(p) => now + Duration::from_secs_f64(p.deadline_s),
                            // Twice the RAWs of a step survey and its long ones.
                            None => {
                                Self::survey_deadline(&s, now)
                                    + if survey {
                                        tools::SURVEY_TIMEOUT
                                    } else {
                                        Duration::ZERO
                                    }
                            }
                        },
                    },
                    Err(e) => C::Failed(format!("{e:#}")),
                }
            }
            C::Capturing {
                restore_four,
                mut run,
                round,
                spacing,
                survey,
                arm,
                deadline,
            } => match run.observe(&s) {
                // An aperture arm: its run goes back to the pass unread.
                Sight::Complete if arm => match run.folder().map(Path::to_owned) {
                    None => C::Failed("The sweep's folder was not reported".into()),
                    Some(run) => {
                        if let Some(c) = &self.connection {
                            c.mark_test_run(run.clone());
                        }
                        let result = json!({"run": run});
                        if restore_four {
                            match s
                                .request(Command::PixelShift { shots: 4 })
                                .and_then(|r| self.submit(r))
                            {
                                Ok(()) => C::Restoring {
                                    result,
                                    sent: true,
                                    deadline: now + tools::SWITCH_TIMEOUT,
                                },
                                Err(e) => C::Failed(format!("{e:#}")),
                            }
                        } else {
                            C::Done(result)
                        }
                    }
                },
                Sight::Complete => {
                    let run = run.folder().map(Path::to_owned);
                    match (run, &self.engine) {
                        (Some(run), Some(engine)) => {
                            // C2: the coherent width only behind its switch
                            // or the step offer's option (off: the survey
                            // does the work it did before).
                            let args = self.calibration_args(survey, &run);
                            match tools::EngineJob::start(engine, args) {
                                Ok(job) => C::Measuring {
                                    restore_four,
                                    run,
                                    job,
                                    round,
                                    spacing,
                                    deadline: now + tools::MEASURE_TIMEOUT,
                                    ended: None,
                                },
                                Err(e) => C::Failed(format!("{e:#}")),
                            }
                        }
                        (None, _) => C::Failed("The survey's folder was not reported".into()),
                        (_, None) => C::Failed("The Strehl engine was not found".into()),
                    }
                }
                Sight::Ended(_) => C::Failed("The survey did not finish".into()),
                // Nothing at its place is read or deleted.
                Sight::Lost(why) => C::Failed(format!("The survey's frames did not arrive: {why}")),
                Sight::Waiting | Sight::Running => C::Capturing {
                    restore_four,
                    run,
                    round,
                    spacing,
                    survey,
                    arm,
                    deadline,
                },
            },
            C::Measuring {
                restore_four,
                run,
                mut job,
                round,
                spacing,
                deadline,
                ended,
            } => match job.poll() {
                None => C::Measuring {
                    restore_four,
                    run,
                    job,
                    round,
                    spacing,
                    deadline,
                    ended,
                },
                Some(result) => {
                    // The survey's RAWs served their purpose (or the
                    // measurement was ended): free the disk. The engine has
                    // been reaped by now.
                    // A pass's survey is kept until Start, New capture or the
                    // next calibration (decision 2): the core sample reads it.
                    let keep = matches!(self.pass.stage, measure::Stage::Survey { .. })
                        && ended.is_none()
                        && result.is_ok();
                    if keep {
                        if let Some(c) = &self.connection {
                            c.mark_test_run(run.clone());
                        }
                        self.pass.facts.survey_run = Some(run.clone());
                        let path = self.lens_memory_path();
                        let mut memory = measure::LensMemory::load(&path);
                        memory.kept_survey = Some(run.clone());
                        let _ = memory.save(&path);
                    } else {
                        own_run::remove(&run, None);
                    }
                    match (ended, result) {
                        (Some(why), _) => C::Failed(why),
                        (None, Err(e)) => C::Failed(format!("{e:#}")),
                        (None, Ok(mut v)) => {
                            // Review of lane qf-survey, rig day 12: a pass's
                            // survey whose width came from a fall-back on a
                            // sparse grid is held at the width it was planned
                            // for (never coarser) and not remembered.
                            if let Some(plan) = self.pass.facts.survey_plan.as_ref().filter(|_| {
                                matches!(self.pass.stage, measure::Stage::Survey { .. })
                            }) {
                                let planned = (plan.source != "default").then_some(plan.w0);
                                measure::hold_sparse_fallback(&mut v, planned);
                            }
                            // `strehl survey` (plan X1): its step reads as
                            // `focus-step`'s, the whole survey kept beside it.
                            let v = if v["step"].is_object() && v["census"].is_object() {
                                json!({"width":v["step"]["width"],"suggested_step":v["step"]["suggested_step"],
                                    "summary":v["summary"],"survey":v})
                            } else {
                                v
                            };
                            let width = v["width"].as_f64();
                            let again = match width {
                                None => Some(spacing.saturating_mul(4)),
                                Some(w) if w < 3.0 * f64::from(spacing) && spacing > 2 => {
                                    Some((spacing / 4).max(1))
                                }
                                _ => None,
                            };
                            let (start, end) = host.plan_bounds();
                            match again.filter(|_| round == 0) {
                                Some(spacing) => C::Switching {
                                    restore_four,
                                    positions: tools::survey_positions(
                                        start,
                                        end,
                                        spacing,
                                        tools::SURVEY_PLANES,
                                        host.lens_travel.range(),
                                    ),
                                    shutters: None,
                                    round: 1,
                                    arm: false,
                                    deadline: now + tools::SWITCH_TIMEOUT,
                                },
                                None if restore_four => {
                                    let r = s
                                        .request(Command::PixelShift { shots: 4 })
                                        .and_then(|r| self.submit(r));
                                    match r {
                                        Ok(()) => C::Restoring {
                                            result: v,
                                            sent: true,
                                            deadline: now + tools::SWITCH_TIMEOUT,
                                        },
                                        Err(e) => C::Failed(format!("{e:#}")),
                                    }
                                }
                                None => C::Done(v),
                            }
                        }
                    }
                }
            },
            C::Restoring { result, .. } if idle && shots == Some(4) => {
                match result["error"].as_str() {
                    Some(why) => C::Failed(format!("{why}. Four-shot is set again")),
                    None => C::Done(result),
                }
            }
            C::Restoring {
                result,
                sent: false,
                deadline,
            } if idle => {
                match s
                    .request(Command::PixelShift { shots: 4 })
                    .and_then(|r| self.submit(r))
                {
                    Ok(()) => C::Restoring {
                        result,
                        sent: true,
                        deadline: deadline.max(now + tools::SWITCH_TIMEOUT),
                    },
                    Err(e) => C::Failed(format!(
                        "{}. Four-shot could not be set again ({e:#}): set it before the next stack",
                        result["error"].as_str().unwrap_or_default()
                    )),
                }
            }
            other => other,
        };
        // A calibration that switched the camera to one RAW a plane and then
        // failed or was stopped sets four-shot again before it reports
        // (owner, 2026-11-24). A survey still finishing on the host is waited
        // for; a camera that went away cannot be set.
        if self.restore_four_after_calibration {
            match &mut self.calibration {
                C::Failed(why) if host.connected => {
                    self.restore_four_after_calibration = false;
                    self.calibration = C::Restoring {
                        result: json!({"error": why.clone()}),
                        sent: false,
                        deadline: now + tools::SURVEY_TIMEOUT + tools::SWITCH_TIMEOUT,
                    };
                }
                C::Failed(why) => {
                    self.restore_four_after_calibration = false;
                    why.push_str(
                        ". The camera is off, so four-shot was not set again: set it before the next stack",
                    );
                }
                C::Done(_) | C::Restoring { .. } | C::Idle => {
                    self.restore_four_after_calibration = false;
                }
                _ => {}
            }
        }
        station::note_calibration(&mut self.station, stage_before, &self.calibration);
        // Plan X1/S2: the survey's precise outline (RAW frames) becomes the
        // subject when the plan has none.
        if stage_before != "done"
            && let C::Done(v) = &self.calibration
            && !self.pass.testing()
            && host.plan.as_ref().is_some_and(|p| p.subject.is_none())
            && let Some(subject) = survey_subject(&v["survey"]["subject"])
        {
            self.pending_subject = Some(subject);
        }
        // A survey left running when the calibration gave up is not followed.
        let survey = self
            .calibration
            .survey_run()
            .map(|r| (r.sequence(), r.asked.clone(), r.clone()));
        // Lane qf-survey: the pass's survey, watched (its line, its stall
        // timer and its own deadline's words).
        self.watch_survey(&s, now);
        self.calibration.expire(now);
        if let Some((sequence, asked, run)) = survey
            && self.calibration.survey_sequence().is_none()
            && matches!(self.calibration, C::Failed(_))
        {
            self.unfollowed_sequence = sequence;
            self.unfollowed_asked = Some(asked.clone());
            self.unfollowed_run = None;
            // Lane qf-survey: a run given up on (its deadline, the stall
            // timer) is stopped on the host as the owner's Stop stops it
            // (H18: once the host reports it capturing, for a minute), so
            // the camera does not go on taking RAWs nobody reads. Its RAWs
            // are kept unread, as before.
            // Review (decision 4): not yet named by a host that names its
            // runs: the host may start the survey later; it is watched for
            // its name within the same wait. Check of the follow-up: its
            // guessed number is not used then (another run can take that
            // number: a later calibration's run with the same positions
            // would be judged this one's and stopped). An older host is
            // stopped by the guess, as before.
            if s.host.capabilities.run_request && run.by_request() && run.named().is_none() {
                self.stop_unnamed = Some((run, now + STOP_SEQUENCE_WAIT, false));
            } else if let Some(q) = sequence {
                self.stop_sequence = Some((q, now + STOP_SEQUENCE_WAIT, asked));
            }
        }
    }

    /// Lane qf-survey (d): the survey's price beside the idle Calibrate
    /// step, worked out every [`SURVEY_PRICE_EVERY`] from the plan's range
    /// (the marks, else the plan the host holds), the lens memory's sharp
    /// depth at its middle and the test pair's shutters. None while a pass
    /// runs or without a range.
    fn refresh_survey_price(&mut self, s: &Snapshot, now: Instant) {
        // Only from a fresh state of a connected host (a first state read
        // before the host answered priced nothing for five seconds).
        if self.pass.running()
            || !(s.fresh() && s.host.connected)
            || self
                .survey_price_at
                .is_some_and(|t| now.duration_since(t) < SURVEY_PRICE_EVERY)
        {
            return;
        }
        self.survey_price_at = Some(now);
        let range = s
            .host
            .plan
            .as_ref()
            .map(|p| (p.start, p.end))
            .filter(|(a, b)| a != b);
        let exposure = s.host.exposure.as_ref();
        let pair = exposure.and_then(|e| {
            measure::test_shutters_within(&e.shutter_options, e.shutter?, self.long_max_s(s))
        });
        self.survey_price = match (range, pair) {
            (Some((a, b)), Some(pair)) => {
                let mid = 0.5 * (f64::from(a) + f64::from(b));
                let (remembered, _) = measure::LensMemory::load(&self.lens_memory_path()).seed(mid);
                let approach = s.host.plan.as_ref().map_or(sweep::APPROACH, |p| p.approach);
                measure::survey_price(
                    (f64::from(a), f64::from(b)),
                    remembered,
                    pair,
                    measure::survey_reach(s.host.lens_travel.range(), approach, sweep::extend_on()),
                    exposure.map_or(&[][..], |e| &e.shutter_options),
                    s.host.plan.as_ref().map_or(500, |p| p.settle_ms),
                    self.plan_settings.by_capture_time(),
                )
            }
            _ => None,
        };
    }

    /// Lane qf-survey (the quality hunt's Q7): the pass's survey while the
    /// host takes it. Its line reads the RAWs taken and the time left; the
    /// stall timer ([`tools::SurveyWatch`]) and the plan's own deadline end
    /// it with plain words. Nothing outside a pass's survey is touched.
    fn watch_survey(&mut self, s: &Snapshot, now: Instant) {
        use tools::Calibration as C;
        let in_survey = matches!(self.pass.stage, measure::Stage::Survey { .. });
        let C::Capturing { run, deadline, .. } = &self.calibration else {
            self.survey_watch = None;
            return;
        };
        let Some((raws, seconds, deadline_s)) = self
            .pass
            .facts
            .survey_plan
            .as_ref()
            .filter(|_| in_survey)
            .map(|p| (p.raws as u64, p.seconds, p.deadline_s))
        else {
            self.survey_watch = None;
            return;
        };
        let ours = run.sequence().is_some()
            && run.sequence() == s.host.sequence_id
            && s.host.phase.active();
        let deadline = *deadline;
        let watch = self
            .survey_watch
            .get_or_insert_with(|| tools::SurveyWatch::new(raws, seconds, now));
        let stalled = watch.observe(s, ours, now);
        let (done, total, left) = (watch.done, watch.total, watch.left_s());
        self.pass.facts.survey_progress = Some((done, total, left));
        let why = stalled.or_else(|| {
            (now >= deadline).then(|| {
                format!(
                    "not finished in time: {done} of {total} RAWs taken in {}, against {} planned",
                    measure::about(deadline_s),
                    measure::about(seconds.unwrap_or(deadline_s))
                )
            })
        });
        if let Some(why) = why {
            self.survey_watch = None;
            let words = if s.fresh() {
                format!(
                    "The survey: {why}. The camera host is asked to stop it; its RAWs are not read"
                )
            } else {
                format!(
                    "The survey: {why}. The camera host is asked to stop it if it answers within a minute; its RAWs are not read"
                )
            };
            // The pass ends here too: it reads nothing while the host's
            // state is stale, so a host that stopped answering would leave
            // its line on the last count (found on scratch, the stand-in
            // silent). Four-shot is still set again by the calibration's
            // restore once the host answers.
            self.pass.stop(&words);
            self.pass_ended();
            self.calibration = C::Failed(words);
        }
    }
    /// Starts a step calibration: single RAWs across the middle of the marked
    /// range, measured on this PC, then the camera's pixel shift as it was.
    fn start_calibration(&mut self, s: &Snapshot) {
        let restore_four = s.host.shots_per_plane == Some(4);
        let (start, end) = s.host.plan_bounds();
        // Plan X1: with a host that takes a shutter per position, one
        // survey at two shutters feeds the step, the subject and the
        // exposure advice; else the step survey alone.
        let two = s
            .host
            .exposure
            .as_ref()
            .filter(|_| s.host.capabilities.exposure_tiers)
            .and_then(|e| {
                let base = e.shutter?;
                let short = plan::shorter_shutter(&e.shutter_options, base, 4.0)?;
                (short != base).then_some((base, short))
            });
        let reach = s.host.lens_travel.range();
        let (positions, shutters) = match two {
            Some((base, short)) => {
                let (p, s) = tools::two_shutter_survey(start, end, base, short, reach);
                (p, Some(s))
            }
            None => (
                tools::survey_positions(
                    start,
                    end,
                    tools::SURVEY_SPACING,
                    tools::SURVEY_PLANES,
                    reach,
                ),
                None,
            ),
        };
        if restore_four {
            self.command(s, Command::PixelShift { shots: 1 });
            self.four_owed = true;
        }
        self.restore_four_after_calibration = restore_four;
        self.calibration = tools::Calibration::Switching {
            restore_four,
            positions,
            shutters,
            round: 0,
            arm: false,
            deadline: Instant::now() + tools::SWITCH_TIMEOUT,
        };
    }
    /// Stops waiting for the calibration at whatever stage it is in (see
    /// [`tools::Calibration::stop`]). A survey being captured is left to
    /// finish on the host and is not followed. A pass stops too: what it
    /// measured stays.
    pub fn stop_calibration(&mut self) {
        let names = self
            .connection
            .as_ref()
            .is_some_and(|c| c.snapshot().host.capabilities.run_request);
        if let Some(run) = self.calibration.survey_run()
            && let Some(sequence) = run.sequence()
        {
            let asked = run.asked.clone();
            self.unfollowed_sequence = Some(sequence);
            self.unfollowed_asked = Some(asked.clone());
            self.unfollowed_run = None;
            // Check of lane qf-survey's follow-up: a survey a host that names
            // its runs has not named yet has only a guessed number, which
            // another run can take (the owner's next calibration's run with
            // the same positions would then be stopped and its RAWs
            // deleted). It is watched for its name instead, then stopped and
            // its RAWs deleted as below.
            if names && run.by_request() && run.named().is_none() {
                self.stop_unnamed = Some((run.clone(), Instant::now() + STOP_SEQUENCE_WAIT, true));
            } else {
                // The host stops the survey after the group it is taking; its
                // RAWs are deleted then.
                self.discard_sequence = Some((sequence, asked.clone()));
                self.stop_sequence = Some((sequence, Instant::now() + STOP_SEQUENCE_WAIT, asked));
            }
        }
        self.calibration.stop("Calibration stopped");
        // Stopped while comparing apertures: the camera back at the one the
        // survey measured at.
        if let measure::Stage::Compare(c) = &self.pass.stage {
            self.fill_queue
                .push_back(plan::PlanIntent::UseAperture(c.reference));
        }
        self.pass.stop("Calibration stopped");
        self.pass_ended();
    }
    /// The calibration pass (spec 4), from the column's Calibrate button or
    /// the control interface's `calibrate`.
    pub fn calibrate_pass(&mut self) -> anyhow::Result<()> {
        self.calibrate_pass_at(None)
    }
    /// [`Self::calibrate_pass`] with the sweep centred on `at` when given.
    pub fn calibrate_pass_at(&mut self, at: Option<u16>) -> anyhow::Result<()> {
        self.start_pass(at, false)
    }
    /// The calibration pass from a search of the lens's whole travel (W13:
    /// "Search the whole travel"), then the sweep where the subject is.
    pub fn calibrate_searching(&mut self) -> anyhow::Result<()> {
        self.start_pass(None, true)
    }
    /// The review card's Accept all (U11), for the agent interface: each
    /// value the card names as differing goes to the host.
    pub fn accept_calibration(&mut self) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        anyhow::ensure!(
            self.pass.stage_name() == "done" && self.pass.facts.survey.is_some(),
            "No finished calibration to accept"
        );
        self.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
        Ok(())
    }
    fn start_pass(&mut self, at: Option<u16>, search: bool) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        anyhow::ensure!(!self.calibrating(), "A calibration is running");
        anyhow::ensure!(self.engine.is_some(), "The Strehl engine was not found");
        anyhow::ensure!(!self.test_shot.running(), "A test shot is running");
        anyhow::ensure!(
            s.fresh() && s.host.editable && !s.pending && s.host.connected,
            "The camera is not ready"
        );
        anyhow::ensure!(
            s.host.capabilities.exposure_tiers,
            "The camera host cannot take a shutter per position: update it"
        );
        let position = s
            .host
            .position
            .ok_or_else(|| anyhow::anyhow!("The lens position is not known"))?;
        let moved = self.lens_moved || self.connect_position.is_some_and(|p| p != position);
        // The marks, else the range the host still holds for this subject
        // (spec 4.1: after a power cycle the lens can stand tens of thousands
        // of units from the subject, and "New capture" clears only the marks).
        let marks = if s.host.bounds_set() {
            Some(s.host.plan_bounds())
        } else {
            s.host
                .plan
                .as_ref()
                .map(|p| (p.start, p.end))
                .filter(|(a, b)| a != b)
        };
        // A subject calibrated before: its range, when nothing else says
        // where to look (spec 8).
        let remembered = (!moved && !s.host.bounds_set())
            .then(|| {
                let name = self.station.plan.subject.trim();
                measure::LensMemory::load(&self.lens_memory_path())
                    .subjects
                    .get(name)
                    .map(|e| (0.5 * (e.in_focus[0] + e.in_focus[1])).round() as u16)
            })
            .flatten();
        let seed = at
            .or(remembered)
            .unwrap_or_else(|| measure::seed(position, moved, marks));
        // W1: a sweep seeded from memory (the marks, the plan, the subject's
        // last range) is held against the live frame where the lens stands,
        // when that is outside the window: look, not only remember.
        let reach = s.host.lens_travel.range();
        let window = sweep::window(seed, reach);
        let outside = window
            .first()
            .zip(window.last())
            .is_some_and(|(a, b)| position < *a || position > *b);
        let here = (at.is_none() && !search && outside && !s.host.busy)
            .then_some(s.preview.as_ref())
            .flatten()
            .map(|(_, image)| {
                let (l, w, h) = sweep::luma(image);
                sweep::frame_tiles(&l, w, h, f64::from(position))
            });
        self.drop_survey_run();
        // C8 step 8, lane c8b: the holds go on for the calibration and stay
        // through its review; its stillness probe waits for their settle.
        // Lane no-drop: on, the hold request is followed, and one that cannot
        // be made keeps the pass from starting; off, as before.
        self.stand_for_pass(&s)?;
        let now = Instant::now();
        // Spec 8: what earlier calibrations measured at this lens position.
        let (w0, offset) =
            measure::LensMemory::load(&self.lens_memory_path()).seed(f64::from(seed));
        self.pass = measure::Pass {
            w0: w0.unwrap_or(measure::DEFAULT_DEPTH),
            w0_remembered: w0.is_some(),
            offset,
            stage: if search {
                measure::start_search(reach, now)
            } else {
                measure::start_sweep(seed, reach, now)
            },
            searched: search,
            here,
            // Lane closeup-cal: read once, so a pass keeps one behaviour.
            extend: sweep::extend_on(),
            started: Some(now),
            exposure_before: s
                .host
                .exposure
                .as_ref()
                .and_then(|e| Some((e.iso?, e.shutter?))),
            // A four-shot camera a stopped calibration left at one RAW is
            // still a four-shot camera (W3).
            four_before: s.host.shots_per_plane == Some(4) || self.four_owed,
            ..Default::default()
        };
        // The owner's decision 2 of 2026-12-07: the lens's preferred aperture
        // from the first frame, the neighbours compared after the survey.
        let current = s.host.exposure.as_ref().and_then(|e| e.f_number);
        self.pass.aperture_before = current;
        let first = std::mem::replace(&mut self.pass.stage, measure::Stage::Idle);
        self.pass.stage = match self.pass_apertures(&s) {
            Ok((preferred, compare)) => {
                self.pass.compare = compare;
                if current == Some(preferred) {
                    first
                } else {
                    measure::Stage::Aperture {
                        f_number: preferred,
                        sent: None,
                        since: now,
                        next: Box::new(first),
                    }
                }
            }
            Err(note) => {
                self.pass.facts.aperture_note = Some(note);
                first
            }
        };
        Ok(())
    }
    /// The aperture a pass works at and the ones it compares, or why it
    /// compares none (the owner's decision 2 of 2026-12-07).
    fn pass_apertures(&self, s: &Snapshot) -> Result<(u64, Vec<u64>), String> {
        if self.held.aperture {
            return Err("as you set it; other apertures not compared".into());
        }
        let preference = strehl_capture::focus_offset::AperturePreference::owners_macro();
        if !preference.fits(s.host.lens_travel.lens.as_deref()) {
            return Err("the camera's; no preferred aperture for this lens, none compared".into());
        }
        let preferred = reuse::aperture_for(preference.preferred, &s.host)
            .map_err(|why| format!("the camera's; {why}"))?;
        let compare = preference
            .compare
            .iter()
            .filter_map(|f| reuse::aperture_for(*f, &s.host).ok())
            .filter(|f| *f != preferred)
            .collect();
        Ok((preferred, compare))
    }
    /// The pass's own aperture `to` from `from`: the camera's exposure the
    /// pass puts back and the highlight groups follow the light, and marks
    /// the owner holds move by the focus offset. Nothing the calibration
    /// fills is marked held.
    fn pass_aperture(&mut self, s: &Snapshot, from: Option<u64>, to: u64) {
        match aperture::change_from(
            &s.host,
            from,
            self.pass.exposure_before,
            to,
            &self.focus_offsets,
        ) {
            Ok(change) => {
                for intent in change.intents.into_iter().rev() {
                    let keep = match &intent {
                        // Put back by the pass's Return.
                        plan::PlanIntent::Exposure { iso, shutter } => {
                            self.pass.exposure_before = Some((*iso, *shutter));
                            false
                        }
                        plan::PlanIntent::UseBounds { .. } => self.held.bounds,
                        _ => true,
                    };
                    if keep {
                        self.fill_queue.push_front(intent);
                    }
                }
            }
            Err(why) => self.pass.facts.aperture_note = Some(why),
        }
    }
    /// Advances the calibration pass (spec 4) once a frame. The test pair
    /// and the survey run on [`tools::Calibration`]; this watches it.
    fn poll_pass(&mut self, s: &Snapshot, now: Instant) {
        use measure::Stage as P;
        use tools::Calibration as C;
        if !self.pass.running()
            || !s.fresh()
            || self.connection.as_ref().is_some_and(Connection::is_fixture)
        {
            return;
        }
        if !s.host.connected && !s.host.busy {
            self.pass
                .stop("The camera switched off during the calibration");
            self.pass_ended();
            return;
        }
        // Lane no-drop: a request of the pass's own that was refused or never
        // sent ends it now, with the reason (off: never).
        if let Some(why) = self.pass_answers(s) {
            self.pass.stop(&why);
            self.pass_ended();
            return;
        }
        let reach = s.host.lens_travel.range();
        let idle = !s.host.busy && s.host.editable && !s.pending;
        let stage = std::mem::replace(&mut self.pass.stage, P::Idle);
        let f_now = s.host.exposure.as_ref().and_then(|e| e.f_number);
        self.pass.stage = match stage {
            P::Aperture {
                f_number,
                sent,
                since,
                next,
            } => {
                if f_now == Some(f_number) && idle && self.fill_queue.is_empty() {
                    *next
                } else if now.duration_since(since) > measure::APERTURE_WAIT {
                    // Measured where the camera stands, compared with nothing.
                    self.pass.compare.clear();
                    self.pass.facts.aperture_note = Some(format!(
                        "the camera's; it did not take {} within {} s, none compared",
                        aperture::f_label(f_number),
                        measure::APERTURE_WAIT.as_secs()
                    ));
                    *next
                } else if sent.is_none() && idle && !self.calibration.running() {
                    self.pass_aperture(s, f_now, f_number);
                    P::Aperture {
                        f_number,
                        sent: Some(now),
                        since,
                        next,
                    }
                } else {
                    P::Aperture {
                        f_number,
                        sent,
                        since,
                        next,
                    }
                }
            }
            P::Compare(c) => self.poll_compare(s, now, c),
            P::Search { mut sweep } => match sweep.poll(s, now) {
                sweep::Step::Move(target) => {
                    match self.pass_command(s, Command::Focus { target }) {
                        Ok(()) => P::Search { sweep },
                        Err(e) => Self::pass_not_sent(e),
                    }
                }
                sweep::Step::Wait => P::Search { sweep },
                sweep::Step::Failed(why) => P::Failed(why),
                sweep::Step::Done => {
                    let (a, b) = (
                        sweep.positions.first().copied().unwrap_or(0),
                        sweep.positions.last().copied().unwrap_or(0),
                    );
                    let n = sweep.positions.len();
                    // Lane closeup-cal: an end the search stood at is met.
                    if self.pass.extend {
                        self.pass.met = (
                            sweep.met.0.or(self.pass.met.0),
                            sweep.met.1.or(self.pass.met.1),
                        );
                    }
                    match sweep::search_best(&sweep.frames) {
                        None => P::Failed(format!(
                            "Nothing in focus anywhere on the lens's travel ({n} positions from {} to {}): check the light and the subject, or mark the range by hand",
                            style::focus_units(a),
                            style::focus_units(b)
                        )),
                        Some((at, tiles)) => {
                            self.pass.looked = Some((
                                format!("near {}", style::focus_units(at)),
                                format!(
                                    "search of the whole travel, {n} positions in {:.0} s: {tiles} tiles sharpest there",
                                    now.duration_since(sweep.started).as_secs_f64()
                                ),
                            ));
                            P::Sweep {
                                sweep: Box::new(sweep::Sweep::new(sweep::window(at, reach), now)),
                                moved: false,
                            }
                        }
                    }
                }
            },
            P::Sweep { mut sweep, moved } => match sweep.poll(s, now) {
                sweep::Step::Move(target) => {
                    match self.pass_command(s, Command::Focus { target }) {
                        Ok(()) => P::Sweep { sweep, moved },
                        Err(e) => Self::pass_not_sent(e),
                    }
                }
                sweep::Step::Wait => P::Sweep { sweep, moved },
                sweep::Step::Failed(why) => P::Failed(why),
                sweep::Step::Done => {
                    let w0 = self.pass.w0;
                    // Until this lens's coarse-to-fine offset is known: half a
                    // sharp depth (spec 5.3 point 6).
                    let offset = self.pass.offset.unwrap_or(w0 / 2.0);
                    // W1: the lens's own frame against a window seeded from
                    // memory. On 2026-11-28 the lens stood on the re-staged
                    // wing at 58,000 while the pass swept the last staging's
                    // marks twice and took dust on the backdrop for the
                    // subject (105 and 116 tiles).
                    let (wa, wb) = (
                        sweep.positions.first().copied().unwrap_or(0),
                        sweep.positions.last().copied().unwrap_or(0),
                    );
                    let redirect = self.pass.here.take().and_then(|here| {
                        let (h, t) = sweep::here_against(&sweep.frames, &here);
                        (h > t && h >= sweep::MIN_TILES).then(|| {
                            let at = here.position.round() as u16;
                            self.pass.looked = Some((
                                format!("around the lens, {}", style::focus_units(at)),
                                format!(
                                    "the lens's own frame: {h} tiles sharper there than anywhere in {} \u{2013} {}, {t} the other way",
                                    style::focus_units(wa),
                                    style::focus_units(wb)
                                ),
                            ));
                            at
                        })
                    });
                    // Lane closeup-cal: with the window grown, every sweep of
                    // this place is read together (off: this sweep alone, and
                    // nothing kept).
                    let frames: std::borrow::Cow<[sweep::FrameTiles]> = if self.pass.extend {
                        std::borrow::Cow::Owned(sweep::union(&self.pass.swept, &sweep.frames))
                    } else {
                        std::borrow::Cow::Borrowed(&sweep.frames)
                    };
                    let since = self.pass.swept_since.unwrap_or(sweep.started);
                    match sweep::peaks(&frames, w0, offset) {
                        _ if redirect.is_some() => P::Sweep {
                            sweep: Box::new(sweep::Sweep::new(
                                sweep::window(redirect.unwrap_or_default(), reach),
                                now,
                            )),
                            moved: false,
                        },
                        None => P::Failed("The sweep's frames could not be read".into()),
                        // Nothing near the seed: look over the whole travel
                        // once before giving up (W1, W13).
                        Some(p) if p.nothing() && !self.pass.searched => {
                            self.pass.searched = true;
                            self.pass.looked = Some((
                                "the whole travel".into(),
                                format!(
                                    "nothing in focus between {} and {}",
                                    style::focus_units(wa),
                                    style::focus_units(wb)
                                ),
                            ));
                            measure::start_search(reach, now)
                        }
                        Some(p) if p.nothing() => {
                            let (a, b) = p.window;
                            self.pass.facts.peaks = Some(p);
                            P::Failed(format!(
                                "Nothing in focus between {} and {}: move the lens to the subject, or mark the range by hand",
                                style::focus_units(a as u16),
                                style::focus_units(b as u16)
                            ))
                        }
                        // Lane closeup-cal: the window grows where the
                        // subject runs off an end, and stops at the lens's.
                        Some(p) if self.pass.extend => {
                            // Lane qf-survey: the curve width seeds the
                            // survey where the lens memory has no width.
                            self.pass.facts.sweep_curve = sweep::curve_width(&frames, &p);
                            self.pass.facts.sweep_seconds =
                                Some(now.duration_since(since).as_secs_f64());
                            self.pass.facts.sweep_positions = frames.len();
                            self.pass.facts.busiest = p.busiest.map(|v| v.round() as u16);
                            self.pass.facts.preview_size = sweep.size;
                            let ends = (s.host.lens_travel.near, s.host.lens_travel.far);
                            // The ends a sweep of this pass stood at when
                            // asked past them (review F2).
                            self.pass.met = (
                                sweep.met.0.or(self.pass.met.0),
                                sweep.met.1.or(self.pass.met.1),
                            );
                            let next = sweep::next_extending(
                                &p,
                                ends,
                                self.pass.met,
                                reach,
                                self.pass.extended,
                            );
                            self.pass.facts.peaks = Some(p);
                            self.pass.facts.revision += 1;
                            match next {
                                sweep::Next::Extend(positions) => {
                                    self.pass.extended += 1;
                                    self.pass.swept_since = Some(since);
                                    self.pass.swept = frames.into_owned();
                                    P::Sweep {
                                        sweep: Box::new(sweep::Sweep::new(positions, now)),
                                        moved: true,
                                    }
                                }
                                sweep::Next::Failed(why) => P::Failed(why),
                                sweep::Next::Found { cut } => {
                                    self.pass.facts.lens_cut = cut;
                                    self.pass.swept.clear();
                                    P::Light { sent: false }
                                }
                            }
                        }
                        Some(p) => {
                            self.pass.facts.sweep_curve = sweep::curve_width(&frames, &p);
                            let off = p.off_end();
                            let (a, b) = p.window;
                            self.pass.facts.sweep_seconds =
                                Some(now.duration_since(sweep.started).as_secs_f64());
                            self.pass.facts.sweep_positions = sweep.positions.len();
                            self.pass.facts.busiest = p.busiest.map(|v| v.round() as u16);
                            self.pass.facts.preview_size = sweep.size;
                            self.pass.facts.peaks = Some(p);
                            self.pass.facts.revision += 1;
                            match off {
                                // Moved half its width that way, once (spec 4.1).
                                Some(dir) if !moved => {
                                    let seed = (0.5 * (a + b) + f64::from(dir) * 0.5 * (b - a))
                                        .clamp(0.0, 65535.0)
                                        as u16;
                                    P::Sweep {
                                        sweep: Box::new(sweep::Sweep::new(
                                            sweep::window(seed, reach),
                                            now,
                                        )),
                                        moved: true,
                                    }
                                }
                                Some(dir) => P::Failed(format!(
                                    "The subject is still in focus at the sweep's {} end, {}: move the lens past it and calibrate again",
                                    if dir > 0 { "far" } else { "near" },
                                    style::focus_units(if dir > 0 { b } else { a } as u16)
                                )),
                                None => P::Light { sent: false },
                            }
                        }
                    }
                }
            },
            P::Light { sent } => {
                let power = s.host.power.as_ref().filter(|p| p.available);
                let on = power.and_then(|p| p.light.on);
                if power.is_some() && on == Some(false) && !sent {
                    match self.pass_command(
                        s,
                        Command::Power {
                            device: strehl_capture::power::Outlet::Light,
                            on: true,
                        },
                    ) {
                        Ok(()) => P::Light { sent: true },
                        Err(e) => Self::pass_not_sent(e),
                    }
                } else {
                    // Without studio outlets the light's state is not known.
                    let settled = power.is_none()
                        || self
                            .light_on_for(now)
                            .is_some_and(|d| d >= measure::LIGHT_SETTLED);
                    match (settled && idle, self.pass.facts.busiest) {
                        (true, Some(b)) => self.start_test_pair(s, b, now),
                        (true, None) => P::Failed("The sweep found no busiest position".into()),
                        _ => P::Light { sent },
                    }
                }
            }
            P::Test { position, shutters } => match &self.calibration {
                C::Done(v) => {
                    let survey = &v["survey"];
                    let top = survey["body"]["top"].as_f64();
                    self.pass.facts.test_top = top;
                    let options = s
                        .host
                        .exposure
                        .as_ref()
                        .map(|e| e.shutter_options.clone())
                        .unwrap_or_default();
                    let pair = measure::survey_shutters_within(
                        &options,
                        shutters.0,
                        top,
                        self.long_max_s(s),
                    )
                    .unwrap_or(shutters);
                    self.start_survey(s, position, pair, now)
                }
                C::Failed(why) => P::Failed(format!("The test pair: {why}")),
                _ => P::Test { position, shutters },
            },
            P::Survey {
                shutters,
                positions,
            } => match &self.calibration {
                C::Done(v) => {
                    self.pass.facts.survey = Some(v["survey"].clone());
                    self.pass.outline_key = Some(format!(
                        "{:?}",
                        s.host
                            .plan
                            .as_ref()
                            .and_then(|p| p.subject.as_ref())
                            .map(|x| &x.rings)
                    ));
                    self.pass.facts.revision += 1;
                    // Spec 8: the sharp depth and the offset this pass measured,
                    // remembered at its lens position.
                    let survey = &v["survey"];
                    self.pass.offset_measured =
                        match (&self.pass.facts.peaks, self.pass.facts.preview_size) {
                            (Some(p), Some(size)) => {
                                let a = auto_subject::active_px(None).map(f64::from);
                                measure::measured_offset(p, size, &survey["maps"], a)
                            }
                            _ => None,
                        };
                    if let Some(b) = self.pass.facts.busiest {
                        let path = self.lens_memory_path();
                        let mut memory = measure::LensMemory::load(&path);
                        let unix = std::time::SystemTime::now()
                            .duration_since(std::time::UNIX_EPOCH)
                            .map_or(0, |d| d.as_secs());
                        memory.record(
                            f64::from(b),
                            // Review of lane qf-survey, rig day 12: a held
                            // width is not remembered.
                            measure::width_to_remember(survey),
                            self.pass.offset_measured,
                            unix,
                        );
                        // By catalog subject (spec 8): its in-focus range.
                        let name = self.station.plan.subject.trim().to_owned();
                        if !name.is_empty()
                            && let (Some(a), Some(z)) = (
                                survey["depth"]["in_focus_first"].as_f64(),
                                survey["depth"]["in_focus_last"].as_f64(),
                            )
                        {
                            memory.subjects.insert(
                                name,
                                measure::SubjectEntry {
                                    in_focus: [a, z],
                                    unix,
                                },
                            );
                        }
                        let _ = memory.save(&path);
                    }
                    match self.pass.facts.busiest {
                        Some(b) => self.start_compare(s, b, now).unwrap_or(P::Return {
                            target: b,
                            exposure_sent: false,
                            moved: None,
                        }),
                        None => P::Done,
                    }
                }
                C::Failed(why) => P::Failed(format!("The survey: {why}")),
                _ => P::Survey {
                    shutters,
                    positions,
                },
            },
            P::Return {
                target,
                exposure_sent,
                moved,
            } => {
                let current = s.host.exposure.as_ref().and_then(|e| e.iso.zip(e.shutter));
                let want = self.pass.exposure_before;
                if !exposure_sent && idle {
                    let sent = match want.filter(|w| current != Some(*w)) {
                        Some((iso, shutter)) => {
                            self.pass_command(s, Command::Exposure { iso, shutter })
                        }
                        None => Ok(()),
                    };
                    match sent {
                        Ok(()) => P::Return {
                            target,
                            exposure_sent: true,
                            moved: None,
                        },
                        Err(e) => Self::pass_not_sent(e),
                    }
                } else if exposure_sent
                    && idle
                    && (want.is_none() || current == want)
                    && s.host.position != Some(target)
                    && moved.is_none_or(|t| now.duration_since(t) > Duration::from_secs(5))
                {
                    match self.pass_command(s, Command::Focus { target }) {
                        Ok(()) => P::Return {
                            target,
                            exposure_sent,
                            moved: Some(now),
                        },
                        Err(e) => Self::pass_not_sent(e),
                    }
                } else if exposure_sent && idle && s.host.position == Some(target) {
                    self.pass.finished = Some(std::time::SystemTime::now());
                    // Rule 2: the calibration's values fill what the owner
                    // has not set.
                    self.pass.aperture_left = f_now;
                    // C1, behind its switch: the rule's choice (nothing off).
                    self.refresh_exposure_rule(s);
                    if let Some(survey) = &self.pass.facts.survey {
                        let marks = s.host.bounds_set().then(|| s.host.plan_bounds());
                        let body = self.body_first_fill(s);
                        // With every switch off exactly `fill_with`; C2's step
                        // and C1's exposure behind theirs.
                        let (intents, mut set, mut kept) = measure::plan_fill(
                            survey,
                            self.held,
                            marks,
                            body,
                            &self.plan_settings,
                            self.pass.facts.exposure_rule.as_ref(),
                            Some(step_plan_pace(s)),
                        );
                        // C3, behind its switch: the stillness probe follows
                        // the proof plane.
                        if self.plan_settings.plan.stillness_probe {
                            self.pass.facts.stillness_wanted = true;
                        }
                        let intents = self.fence_bounds(s, intents);
                        self.fill_queue.extend(intents);
                        // Lane step-offer, behind its option: the measured
                        // step, offered (nothing here is applied).
                        self.refresh_step_offer(s);
                        // The aperture the pass left, said with the rest.
                        if self.held.aperture {
                            kept.push("the aperture".to_string());
                        } else if let Some(f) =
                            f_now.filter(|f| Some(*f) != self.pass.aperture_before)
                        {
                            set.insert(0, aperture::f_label(f));
                        }
                        self.pass.applied = Some((set, kept));
                        self.pass.facts.revision += 1;
                        // Spec 4 stage 6: one plane as the plan now stands.
                        self.pass.facts.proofs_wanted = self.pass.facts.proofs.len() + 1;
                    }
                    P::Done
                } else {
                    P::Return {
                        target,
                        exposure_sent,
                        moved,
                    }
                }
            }
            other => other,
        };
        if matches!(self.pass.stage, P::Failed(_)) && self.pass.stopped_in.is_none() {
            self.pass.stopped_in = Some("unknown");
        }
        if !self.pass.running() {
            self.pass_ended();
        }
    }
    /// The compare stage after the survey (the owner's decision 2 of
    /// 2026-12-07), or `None` when there is nothing to compare: the arms at
    /// the neighbouring apertures around the busiest position.
    fn start_compare(
        &mut self,
        s: &Snapshot,
        busiest: u16,
        now: Instant,
    ) -> Option<measure::Stage> {
        if self.pass.compare.is_empty() {
            return None;
        }
        let reference = self.pass.facts.f_number?;
        let fail = |pass: &mut measure::Pass, why: &str| {
            pass.facts.aperture_note = Some(format!(
                "{}; none compared: {why}",
                aperture::f_label(reference)
            ));
            None
        };
        if self.pass.facts.survey_run.is_none() {
            return fail(&mut self.pass, "the survey's RAWs were not kept");
        }
        let Some((long, _)) = self.pass.facts.shutters else {
            return fail(&mut self.pass, "the survey's shutter is not known");
        };
        let options = s
            .host
            .exposure
            .as_ref()
            .map(|e| e.shutter_options.clone())
            .unwrap_or_default();
        let lens = s.host.lens_travel.lens.clone();
        let offsets = self.focus_offsets.clone();
        let arms = measure::arms(
            reference,
            &self.pass.compare,
            // Lane qf-apcompare: spaced for the sharp depth the survey
            // measured (lane qf-survey's planned one when it measured none).
            (
                f64::from(busiest),
                measure::arm_width(
                    self.pass.facts.survey.as_ref(),
                    self.pass.survey_w0.unwrap_or(self.pass.w0),
                ),
            ),
            long,
            &options,
            s.host.lens_travel.range(),
            |f| offsets.between(lens.as_deref(), Some(reference), Some(f)),
            // C1 spec 5: the arms' cap follows the shutter cap (off: 4 s),
            // within what fits the run's limit (second rework, point 1).
            if self.plan_settings.by_capture_time() {
                measure::ARM_LONG_MAX_S
                    .max(self.long_max_s(s))
                    .min(measure::longest_fitting_s(
                        measure::ARM_POSITIONS,
                        s.host.plan.as_ref().map_or(500, |p| p.settle_ms),
                        tools::SURVEY_TIMEOUT.as_secs_f64(),
                    ))
            } else {
                measure::ARM_LONG_MAX_S
            },
        );
        if arms.is_empty() {
            return fail(&mut self.pass, "no shutter for the other apertures");
        }
        // Lane qf-apcompare: what the arms cost, said in the snapshot.
        self.pass.facts.compare_plan = Some(measure::arms_price(
            &arms,
            s.host.plan.as_ref().map_or(500, |p| p.settle_ms),
        ));
        Some(measure::Stage::Compare(Box::new(measure::Compare {
            reference,
            arms,
            next: 0,
            runs: Vec::new(),
            step: measure::CompareStep::Aperture {
                sent: None,
                since: now,
            },
            started: now,
            result: match &self.calibration {
                tools::Calibration::Done(v) => v.clone(),
                _ => Value::Null,
            },
        })))
    }
    /// Advances the compare stage once a frame: each arm's aperture, its
    /// RAWs, then `strehl aperture-check`, then the camera at the aperture
    /// chosen. A failure compares nothing and leaves the survey's aperture.
    fn poll_compare(
        &mut self,
        s: &Snapshot,
        now: Instant,
        mut c: Box<measure::Compare>,
    ) -> measure::Stage {
        use measure::CompareStep as K;
        use tools::Calibration as C;
        let f_now = s.host.exposure.as_ref().and_then(|e| e.f_number);
        // A command only when nothing else may send one this frame.
        let quiet = !s.host.busy
            && s.host.editable
            && !s.pending
            && !self.calibration.running()
            && self.fill_queue.is_empty();
        let leave = |c: &mut measure::Compare, f_number: u64| {
            c.step = K::Leaving {
                f_number,
                sent: None,
                since: now,
            };
        };
        let fail = |pass: &mut measure::Pass, c: &mut measure::Compare, why: String| {
            for (_, run) in c.runs.drain(..) {
                measure::remove_run(&run);
            }
            pass.facts.aperture_note = Some(format!(
                "{}; none compared: {why}",
                aperture::f_label(c.reference)
            ));
            leave(c, c.reference);
        };
        match std::mem::replace(&mut c.step, K::Capturing) {
            K::Aperture { sent, since } => {
                let arm = c.arms[c.next].clone();
                if f_now == Some(arm.f_number) && quiet {
                    if s.host.shots_per_plane == Some(4) {
                        self.command(s, Command::PixelShift { shots: 1 });
                    }
                    if self.pass.four_before {
                        self.four_owed = true;
                    }
                    self.restore_four_after_calibration = self.pass.four_before;
                    let last = c.next + 1 == c.arms.len();
                    self.calibration = C::Switching {
                        restore_four: last && self.pass.four_before,
                        positions: arm.positions,
                        shutters: Some(arm.shutters),
                        round: 1,
                        arm: true,
                        deadline: now + tools::SWITCH_TIMEOUT,
                    };
                } else if now.duration_since(since) > measure::APERTURE_WAIT {
                    fail(
                        &mut self.pass,
                        &mut c,
                        format!(
                            "the camera did not take {} within {} s",
                            aperture::f_label(arm.f_number),
                            measure::APERTURE_WAIT.as_secs()
                        ),
                    );
                } else if sent.is_none() && quiet {
                    self.command(
                        s,
                        Command::Aperture {
                            f_number: arm.f_number,
                        },
                    );
                    c.step = K::Aperture {
                        sent: Some(now),
                        since,
                    };
                } else {
                    c.step = K::Aperture { sent, since };
                }
            }
            K::Capturing => match &self.calibration {
                C::Done(v) => {
                    let f = c.arms[c.next].f_number;
                    match v["run"].as_str() {
                        Some(run) => c.runs.push((f, PathBuf::from(run))),
                        None => {
                            fail(
                                &mut self.pass,
                                &mut c,
                                format!(
                                    "the {} sweep's folder was not reported",
                                    aperture::f_label(f)
                                ),
                            );
                            return measure::Stage::Compare(c);
                        }
                    }
                    // The survey's result again between arms (the plan reads it).
                    self.calibration = C::Done(c.result.clone());
                    c.next += 1;
                    if c.next < c.arms.len() {
                        c.step = K::Aperture {
                            sent: None,
                            since: now,
                        };
                    } else {
                        let Some(engine) = self.engine.clone() else {
                            fail(
                                &mut self.pass,
                                &mut c,
                                "the Strehl engine was not found".into(),
                            );
                            return measure::Stage::Compare(c);
                        };
                        let (Some(run), Some(b)) =
                            (self.pass.facts.survey_run.clone(), self.pass.facts.busiest)
                        else {
                            fail(
                                &mut self.pass,
                                &mut c,
                                "the survey's RAWs were not kept".into(),
                            );
                            return measure::Stage::Compare(c);
                        };
                        let window = measure::cluster_window(
                            f64::from(b),
                            self.pass.survey_w0.unwrap_or(self.pass.w0),
                        );
                        let args = measure::check_args(c.reference, &run, window, &c.runs);
                        match tools::EngineJob::start(&engine, args) {
                            Ok(job) => {
                                c.step = K::Checking {
                                    job: Box::new(job),
                                    deadline: now + tools::MEASURE_TIMEOUT,
                                }
                            }
                            Err(e) => fail(&mut self.pass, &mut c, format!("{e:#}")),
                        }
                    }
                }
                C::Failed(why) => {
                    let why = format!(
                        "the {} sweep: {why}",
                        aperture::f_label(c.arms[c.next].f_number)
                    );
                    fail(&mut self.pass, &mut c, why);
                }
                _ => c.step = K::Capturing,
            },
            K::Checking { mut job, deadline } => match job.poll() {
                None if now > deadline => {
                    // Dropping the job ends its engine.
                    drop(job);
                    fail(
                        &mut self.pass,
                        &mut c,
                        format!(
                            "reading the sweeps took longer than {} s",
                            tools::MEASURE_TIMEOUT.as_secs()
                        ),
                    );
                }
                None => c.step = K::Checking { job, deadline },
                Some(result) => {
                    for (_, run) in c.runs.drain(..) {
                        measure::remove_run(&run);
                    }
                    match result {
                        Err(e) => fail(&mut self.pass, &mut c, format!("{e:#}")),
                        Ok(v) => {
                            let lens = s.host.lens_travel.lens.clone();
                            let reference = c.reference;
                            let offsets = &self.focus_offsets;
                            let table =
                                |f: u64| offsets.between(lens.as_deref(), Some(reference), Some(f));
                            let (choice, units, width) =
                                measure::verdict(&v, table).unwrap_or((reference, 0.0, 1.0));
                            if choice != reference
                                && let Some(survey) = &self.pass.facts.survey
                            {
                                let options = s
                                    .host
                                    .exposure
                                    .as_ref()
                                    .map(|e| e.shutter_options.clone())
                                    .unwrap_or_default();
                                let restated = measure::at_aperture(
                                    survey, reference, choice, units, width, &options,
                                );
                                if c.result.is_object() {
                                    c.result["width"] = restated["step"]["width"].clone();
                                    c.result["suggested_step"] =
                                        restated["step"]["suggested_step"].clone();
                                    // Lane qf-apcompare: the summary agrees
                                    // with the readout (both the chosen
                                    // aperture's, the measured named).
                                    if restated["summary"].is_string() {
                                        c.result["summary"] = restated["summary"].clone();
                                    }
                                    c.result["survey"] = restated.clone();
                                }
                                self.pass.facts.survey = Some(restated);
                                self.pass.facts.f_number = Some(choice);
                            }
                            self.pass.facts.aperture_check = Some(v);
                            self.pass.facts.revision += 1;
                            leave(&mut c, choice);
                        }
                    }
                }
            },
            K::Leaving {
                f_number,
                sent,
                since,
            } => {
                let done = f_now == Some(f_number) && quiet;
                let late = now.duration_since(since) > measure::APERTURE_WAIT;
                if done || late {
                    if !done {
                        self.pass.facts.aperture_note = Some(format!(
                            "the camera did not take {} within {} s: set it before the capture",
                            aperture::f_label(f_number),
                            measure::APERTURE_WAIT.as_secs()
                        ));
                    }
                    if !self.calibration.running() && !c.result.is_null() {
                        self.calibration = C::Done(std::mem::take(&mut c.result));
                    }
                    // The whole stage's time, its RAWs and reading them.
                    if let Some(v) = &mut self.pass.facts.aperture_check {
                        v["compare_seconds"] = json!(now.duration_since(c.started).as_secs_f64());
                    }
                    return match self.pass.facts.busiest {
                        Some(target) => measure::Stage::Return {
                            target,
                            exposure_sent: false,
                            moved: None,
                        },
                        None => measure::Stage::Done,
                    };
                }
                if sent.is_none() && quiet {
                    // The exposure the pass puts back follows the light from
                    // the survey's aperture, and held marks the focus offset.
                    self.pass_aperture(s, Some(c.reference), f_number);
                    c.step = K::Leaving {
                        f_number,
                        sent: Some(now),
                        since,
                    };
                } else {
                    c.step = K::Leaving {
                        f_number,
                        sent,
                        since,
                    };
                }
            }
        }
        measure::Stage::Compare(c)
    }
    /// Asks for `n` proof planes (spec 5.8): taken one after another at the
    /// busiest position once the camera is ready.
    pub fn prove(&mut self, n: usize) -> anyhow::Result<()> {
        anyhow::ensure!(self.engine.is_some(), "The Strehl engine was not found");
        anyhow::ensure!(
            self.pass.facts.busiest.is_some(),
            "Calibrate first: the proof is taken at the busiest position"
        );
        anyhow::ensure!(!self.proof.running(), "A proof is running");
        self.pass.facts.proofs.clear();
        self.pass.facts.proofs_wanted = n.clamp(1, 10);
        Ok(())
    }
    /// Advances the proof plane: a test run of the base group, one of the
    /// highlight group when the plan has them, the base group checked by
    /// `strehl pixel-shift`; the runs deleted once read.
    fn poll_proof(&mut self, s: &Snapshot, now: Instant) {
        use measure::Proof as Q;
        if self.connection.as_ref().is_some_and(Connection::is_fixture) || !s.fresh() {
            return;
        }
        let host = &s.host;
        let idle = !host.busy && host.editable && !s.pending && !host.phase.capturing();
        // Lane g1: a proof's run, one test group of four at `at`.
        let asked = |at: u16| own_run::Asked::new(own_run::TEST, Some(vec![at]), Some(4));
        let test = |shutters: Option<Vec<u64>>, at: u16| Command::CapturePositions {
            positions: vec![at],
            keep_power_on: true,
            kind: PositionsKind::Test,
            shutters,
        };
        let state = std::mem::take(&mut self.proof);
        self.proof = match state {
            Q::Idle | Q::Failed(_)
                if self.pass.facts.proofs.len() < self.pass.facts.proofs_wanted
                    && idle
                    && !self.calibrating()
                    && self.fill_queue.is_empty()
                    && self.station.mark_at.is_none()
                    && self.station.mark_queue.is_empty()
                    && self.pending_highlight.is_none()
                    && host.shots_per_plane == Some(4) =>
            {
                let at = self.pass.facts.busiest.unwrap_or(0);
                if self.proof_retry.is_some_and(|t| now < t) {
                    Q::Idle
                } else {
                    match s
                        .request(test(None, at))
                        .and_then(|r| self.submit_capture(r))
                    {
                        Ok(request) => {
                            self.proof_retry = None;
                            Q::Base {
                                run: own_run::OwnRun::sent(s, asked(at), request, now),
                                since: now,
                            }
                        }
                        // A request still in flight (the fill's last, on the
                        // rig 2026-11-27): try again shortly, a few times.
                        Err(e) => {
                            self.proof_tries += 1;
                            if self.proof_tries >= 10 {
                                self.proof_tries = 0;
                                self.pass.facts.proofs_wanted = self.pass.facts.proofs.len();
                            }
                            self.proof_retry = Some(now + Duration::from_secs(2));
                            Q::Failed(format!("{e:#}"))
                        }
                    }
                }
            }
            Q::Base { mut run, since } => match run.observe(s) {
                Sight::Complete => {
                    let base_seconds = now.duration_since(since).as_secs_f64();
                    match run.folder().map(Path::to_owned) {
                        None => Q::Failed("The proof's folder was not reported".into()),
                        Some(base) => {
                            if let Some(c) = &self.connection {
                                c.mark_test_run(base.clone());
                            }
                            match host
                                .plan
                                .as_ref()
                                .and_then(|p| p.highlight)
                                .map(|h| h.shutter)
                            {
                                Some(h) => {
                                    let at = self.pass.facts.busiest.unwrap_or(0);
                                    match s
                                        .request(test(Some(vec![h]), at))
                                        .and_then(|r| self.submit_capture(r))
                                    {
                                        Ok(request) => Q::Highlight {
                                            run: own_run::OwnRun::sent(s, asked(at), request, now),
                                            base,
                                            since: now,
                                            base_seconds,
                                        },
                                        Err(e) => Q::Failed(format!("{e:#}")),
                                    }
                                }
                                None => self.check_proof(base, Vec::new(), base_seconds),
                            }
                        }
                    }
                }
                Sight::Ended(_) => {
                    self.pass.facts.proofs_wanted = self.pass.facts.proofs.len();
                    Q::Failed("The proof plane did not finish".into())
                }
                // C6: refused (the PC disk cannot hold it, say): at once,
                // with the host's reason.
                Sight::Lost(why) => {
                    self.pass.facts.proofs_wanted = self.pass.facts.proofs.len();
                    Q::Failed(format!("The proof plane did not finish: {why}"))
                }
                Sight::Waiting | Sight::Running => Q::Base { run, since },
            },
            Q::Highlight {
                mut run,
                base,
                since,
                base_seconds,
            } => match run.observe(s) {
                Sight::Complete => {
                    let mut others = Vec::new();
                    if let Some(run) = run.folder().map(Path::to_owned) {
                        if let Some(c) = &self.connection {
                            c.mark_test_run(run.clone());
                        }
                        others.push(run);
                    }
                    // The camera keeps the highlight group's shutter: the plan's
                    // base shutter goes back.
                    if let (Some(iso), Some(shutter)) = (
                        host.exposure.as_ref().and_then(|e| e.iso),
                        self.proof_base_shutter,
                    ) {
                        self.command(s, Command::Exposure { iso, shutter });
                    }
                    self.check_proof(
                        base,
                        others,
                        base_seconds + now.duration_since(since).as_secs_f64(),
                    )
                }
                Sight::Ended(_) => {
                    self.pass.facts.proofs_wanted = self.pass.facts.proofs.len();
                    Q::Failed("The proof plane did not finish".into())
                }
                // C6: refused (the PC disk cannot hold it, say): at once,
                // with the host's reason.
                Sight::Lost(why) => {
                    self.pass.facts.proofs_wanted = self.pass.facts.proofs.len();
                    Q::Failed(format!("The proof plane did not finish: {why}"))
                }
                Sight::Waiting | Sight::Running => Q::Highlight {
                    run,
                    base,
                    since,
                    base_seconds,
                },
            },
            Q::Checking {
                base,
                others,
                mut job,
                seconds,
            } => match job.poll() {
                None => Q::Checking {
                    base,
                    others,
                    job,
                    seconds,
                },
                Some(result) => {
                    for run in std::iter::once(&base).chain(&others) {
                        own_run::remove(run, None);
                    }
                    match result
                        .ok()
                        .and_then(|v| measure::ProofResult::from_report(&v, seconds))
                    {
                        Some(r) => {
                            self.pass.facts.proofs.push(r);
                            self.pass.facts.revision += 1;
                            Q::Idle
                        }
                        None => {
                            self.pass.facts.proofs_wanted = self.pass.facts.proofs.len();
                            Q::Failed("The proof's check could not be read".into())
                        }
                    }
                }
            },
            other => other,
        };
        if matches!(self.proof, Q::Base { .. }) && self.proof_base_shutter.is_none() {
            self.proof_base_shutter = host.exposure.as_ref().and_then(|e| e.shutter);
        }
        if matches!(self.proof, Q::Idle | Q::Failed(_)) {
            self.proof_base_shutter = None;
        }
    }
    /// C1 spec 5: the calibration's long shutter at most: with the rule on,
    /// the longest shutter this rig measured its stand's stillness at (not
    /// under 1.3 s); else, and on a rig that measured none, 1.3 s as before.
    fn long_max_s(&self, s: &Snapshot) -> f64 {
        if !self.plan_settings.by_capture_time() {
            return measure::LONG_MAX_S;
        }
        self.stand()
            .longest_s(Some(&self.plan_conditions(s)))
            .map_or(measure::LONG_MAX_S, |l| l.max(measure::LONG_MAX_S))
    }
    /// The lens, aperture and focus (the busiest position) the plan and its
    /// probe are made in (C1 second rework, point 4).
    pub(crate) fn plan_conditions(&self, s: &Snapshot) -> stand::Conditions {
        stand::Conditions {
            lens: s.host.lens_travel.lens.clone(),
            focus: self.pass.facts.busiest,
            f_number: s.host.exposure.as_ref().and_then(|e| e.f_number),
        }
    }
    /// This rig's record of its stand (the lens memory's `stand`).
    pub(crate) fn stand(&self) -> stand::StandData {
        measure::LensMemory::load(&self.lens_memory_path()).stand
    }
    /// C1: the exposure rule's choice from the pass's survey, the camera's
    /// shutters, ISOs and shots a plane, its data profile, and the
    /// stillness probe measured since the pass began (an older one is
    /// absent: C3 spec 5). Nothing with the switch off.
    pub(crate) fn refresh_exposure_rule(&mut self, s: &Snapshot) {
        if !self.plan_settings.by_capture_time() {
            self.pass.facts.exposure_rule = None;
            return;
        }
        let Some(survey) = &self.pass.facts.survey else {
            self.pass.facts.exposure_rule = None;
            return;
        };
        let (profile, error) =
            exposure_rule::profile_for(s.host.camera_model.as_deref(), &self.path);
        let e = s.host.exposure.as_ref();
        let shutters = e.map(|e| e.shutter_options.clone()).unwrap_or_default();
        let isos = e.map(|e| e.iso_options.clone()).unwrap_or_default();
        let since = self
            .pass
            .started
            .and_then(|i| std::time::SystemTime::now().checked_sub(i.elapsed()));
        let probe = since.and_then(|t| self.pass.facts.stillness_since(t));
        let stand = self.stand();
        // The pass takes single RAWs; the stack takes what the camera took
        // before it.
        let shots = if self.pass.four_before || s.host.shots_per_plane == Some(4) {
            4
        } else {
            s.host.shots()
        };
        let mut result = exposure_rule::decide(&exposure_rule::Inputs {
            survey,
            shutters: &shutters,
            isos: &isos,
            iso_now: e.and_then(|e| e.iso),
            shots,
            profile: &profile,
            probe,
            stand: &stand,
            conditions: self.plan_conditions(s),
            now_unix_ms: std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(0, |d| d.as_millis() as u64),
            depth: exposure_rule::depth_for(
                survey,
                s.host.bounds_set().then(|| s.host.plan_bounds()),
                self.held,
                s.host.plan.as_ref().map(|p| (p.start, p.end, p.step)),
                self.plan_settings.coherent_step(),
            ),
        });
        if let (Ok(choice), Some(error)) = (&mut result, error) {
            choice.notes.push(error);
        }
        self.pass.facts.exposure_rule = Some(result);
        self.pass.facts.revision += 1;
    }
    /// C1: the rule again once the stillness probe is in (the stillness
    /// limit holds it). A changed choice is applied unless the owner holds
    /// the exposure or has "Body first" on.
    fn rule_after_probe(&mut self, s: &Snapshot) {
        if !self.plan_settings.by_capture_time() {
            return;
        }
        let chosen = |r: &Option<Result<exposure_rule::Choice, String>>| match r {
            Some(Ok(c)) => Some((c.chosen.shutter, c.chosen.iso)),
            _ => None,
        };
        let before = chosen(&self.pass.facts.exposure_rule);
        self.refresh_exposure_rule(s);
        let Some(Ok(choice)) = &self.pass.facts.exposure_rule else {
            return;
        };
        if self.held.exposure
            || self.body_first_on
            || self.pass.finished.is_none()
            || before == chosen(&self.pass.facts.exposure_rule)
        {
            return;
        }
        let (intent, words) = (choice.intent(), choice.words());
        self.fill_queue.push_back(intent);
        if let Some((set, _)) = &mut self.pass.applied {
            match set.iter_mut().find(|w| w.starts_with("the exposure")) {
                Some(w) => *w = words,
                None => set.push(words),
            }
        }
    }
    /// Asks for the stillness probe (C3) at the busiest position
    /// once the camera is ready: the next lanes' "Measure this hold" and the
    /// calibration (behind `capture-plan.json`'s `plan.stillness_probe`).
    pub fn measure_stillness(&mut self) -> anyhow::Result<()> {
        anyhow::ensure!(self.engine.is_some(), "The Strehl engine was not found");
        anyhow::ensure!(
            self.pass.facts.busiest.is_some(),
            "Calibrate first: the probe is taken at the busiest position"
        );
        anyhow::ensure!(!self.still_probe.running(), "A stillness probe is running");
        self.pass.facts.stillness_wanted = true;
        Ok(())
    }
    /// Advances the stillness probe (C3 spec 1): after the proof
    /// plane, two test runs of one four-shot group each at the busiest
    /// position (`send_probe_run`), the plan's shutter and then the offered
    /// one nearest an eighth of it (ISO as set), read by `strehl stillness
    /// probe --long --short`; the plan's shutter put back and the runs
    /// deleted once read. "Measure this hold" takes its frames through here
    /// too (`hold_measure_do`, `Do::Probe`).
    fn poll_still_probe(&mut self, s: &Snapshot, now: Instant) {
        use measure::StillProbe as P;
        if self.connection.as_ref().is_some_and(Connection::is_fixture) {
            return;
        }
        if !s.fresh() {
            // C1 second rework, point 6: a host that stops answering does not
            // hold the probe (and with it Start) past the run's limit; the
            // plan's shutter goes back once it answers.
            if let P::Capturing {
                deadline,
                long,
                long_dir,
                ..
            } = &self.still_probe
                && now > *deadline
            {
                if let Some(dir) = long_dir {
                    measure::remove_run(dir);
                }
                self.probe_put_back = Some(*long);
                self.probe_light_owed = self.probe_found_light_off;
                self.still_probe = P::Failed(
                    "The camera host stopped answering during the stillness probe; the plan's shutter goes back when it answers".into(),
                );
            }
            // The reading needs no host.
            if !matches!(self.still_probe, P::Measuring { .. }) {
                return;
            }
        } else {
            self.poll_probe_cancelled(s, now);
            self.poll_probe_put_back(s);
        }
        let host = &s.host;
        let idle = !host.busy && host.editable && !s.pending && !host.phase.capturing();
        // C8 step 8, lane c8b: the probe reads the state the stack is shot
        // in: holds kept for the calibration applied and settled.
        let now_ms = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_millis() as u64);
        let settling = holds::View::read(s).is_some_and(|v| v.settling(now_ms));
        let state = std::mem::take(&mut self.still_probe);
        self.still_probe = match state {
            P::Idle | P::Failed(_)
                if self.pass.facts.stillness_wanted
                    && idle
                    && !self.calibrating()
                    && !self.proof.running()
                    && self.pass.facts.proofs.len() >= self.pass.facts.proofs_wanted
                    && self.fill_queue.is_empty()
                    && self.station.mark_at.is_none()
                    && self.station.mark_queue.is_empty()
                    && self.pending_highlight.is_none()
                    && !self.lamp.running()
                    && !self.guide_frames.running()
                    && !settling
                    && host.shots_per_plane == Some(4) =>
            {
                self.pass.facts.stillness_wanted = false;
                let at = self.pass.facts.busiest.unwrap_or(0);
                // C1, with the rule on: the probe may run past the plan's
                // shutter to measure the stand further (rework 4); the
                // plan's shutter is put back after it.
                let rule = match &self.pass.facts.exposure_rule {
                    Some(Ok(c)) if self.plan_settings.by_capture_time() => Some(c),
                    _ => None,
                };
                let cap = self.long_max_s(s);
                let pair = host.exposure.as_ref().and_then(|e| {
                    let plan = e.shutter?;
                    let long = rule.map_or(plan, |c| {
                        exposure_rule::probe_long(
                            c,
                            &e.shutter_options,
                            e.iso,
                            cap,
                            plan,
                            host.plan.as_ref().map_or(500, |p| p.settle_ms),
                        )
                    });
                    let (long, short) = measure::probe_shutters(&e.shutter_options, long)?;
                    Some((plan, long, short))
                });
                match pair {
                    None => P::Failed(
                        "The camera's shutters do not allow an eighth of the plan's".into(),
                    ),
                    Some((plan, long, short)) => {
                        // C1 second rework, point 7: the power as found. With
                        // "manage power" on the host lights the lamp for each run and,
                        // asked to keep the power on between them, leaves it on; a
                        // lamp found off is switched off again at the end.
                        self.probe_found_light_off = host.power.as_ref().is_some_and(|p| {
                            p.available && p.manage_stack && p.light.on == Some(false)
                        });
                        self.probe_light_owed = false;
                        // C1 second rework, point 5: the long group first,
                        // as a run of its own (a test shot is one focus
                        // position on every host).
                        match self.send_probe_run(s, at, long, now) {
                            Ok(run) => P::Capturing {
                                run,
                                long_dir: None,
                                at,
                                short,
                                long: plan,
                                since: now,
                                deadline: now + self.probe_run_limit(s, long),
                            },
                            Err(e) => P::Failed(format!("{e:#}")),
                        }
                    }
                }
            }
            P::Capturing {
                mut run,
                long_dir,
                at,
                short,
                long,
                since,
                deadline,
            } => {
                let sight = run.observe(s);
                // The camera keeps the short group's shutter: the plan's goes
                // back once the run is over, however it ended.
                let put_back = |ws: &mut Self| {
                    if let Some(iso) = host.exposure.as_ref().and_then(|e| e.iso) {
                        ws.command(s, Command::Exposure { iso, shutter: long });
                    }
                    // And the light, once that is done (point 7).
                    ws.probe_light_owed = ws.probe_found_light_off;
                };
                // The long run's folder goes with a probe that fails.
                let drop_long = |dir: &Option<PathBuf>| {
                    if let Some(d) = dir {
                        measure::remove_run(d);
                    }
                };
                match sight {
                    // The long group's run is in: the short group's next.
                    Sight::Complete if !host.busy && long_dir.is_none() => {
                        match run.folder().map(Path::to_owned) {
                            None => {
                                put_back(self);
                                P::Failed("The probe's folder was not reported".into())
                            }
                            Some(dir) => {
                                if let Some(c) = &self.connection {
                                    c.mark_test_run(dir.clone());
                                }
                                match self.send_probe_run(s, at, short, now) {
                                    Ok(run) => P::Capturing {
                                        run,
                                        long_dir: Some(dir),
                                        at,
                                        short,
                                        long,
                                        since: now,
                                        deadline: now + self.probe_run_limit(s, short),
                                    },
                                    Err(e) => {
                                        put_back(self);
                                        measure::remove_run(&dir);
                                        P::Failed(format!("{e:#}"))
                                    }
                                }
                            }
                        }
                    }
                    Sight::Complete if !host.busy => {
                        put_back(self);
                        match (
                            long_dir.clone(),
                            run.folder().map(Path::to_owned),
                            &self.engine,
                        ) {
                            (_, None, _) => {
                                drop_long(&long_dir);
                                P::Failed("The probe's folder was not reported".into())
                            }
                            (_, Some(short_dir), None) => {
                                drop_long(&long_dir);
                                measure::remove_run(&short_dir);
                                P::Failed("The Strehl engine was not found".into())
                            }
                            (Some(long_dir), Some(short_dir), Some(engine)) => {
                                if let Some(c) = &self.connection {
                                    c.mark_test_run(short_dir.clone());
                                }
                                // The two runs (rr-lanes), and with "Measure
                                // this hold" the groups' detail per tile beside
                                // (c8b's `--powers`).
                                let mut args = measure::probe_pair_args(&long_dir, &short_dir);
                                if let Some(p) = self.still_probe_powers.take() {
                                    args.push("--powers".into());
                                    args.push(p.into_os_string());
                                }
                                match tools::EngineJob::start(engine, args) {
                                    Ok(job) => P::Measuring {
                                        runs: vec![long_dir, short_dir],
                                        job: Box::new(job),
                                        deadline: now + measure::reading_limit(8),
                                    },
                                    Err(e) => {
                                        measure::remove_run(&long_dir);
                                        measure::remove_run(&short_dir);
                                        P::Failed(format!("{e:#}"))
                                    }
                                }
                            }
                            (None, Some(_), Some(_)) => {
                                unreachable!("the long run's folder is kept before the short run")
                            }
                        }
                    }
                    Sight::Ended(_) if !host.busy => {
                        put_back(self);
                        drop_long(&long_dir);
                        P::Failed("The stillness probe did not finish".into())
                    }
                    // Nothing at its place is read or removed.
                    Sight::Lost(why) => {
                        put_back(self);
                        drop_long(&long_dir);
                        P::Failed(format!(
                            "The stillness probe's frames did not arrive: {why}"
                        ))
                    }
                    // Past the run's limit (its group by the host's timing,
                    // the warm-up and a minute): lost.
                    _ if now > deadline => {
                        put_back(self);
                        drop_long(&long_dir);
                        P::Failed("The stillness probe took too long".into())
                    }
                    _ => P::Capturing {
                        run,
                        long_dir,
                        at,
                        short,
                        long,
                        since,
                        deadline,
                    },
                }
            }
            P::Measuring {
                runs,
                job,
                deadline,
            } if now > deadline => {
                job.cancel();
                for run in &runs {
                    measure::remove_run(run);
                }
                P::Failed(format!(
                    "The stillness probe's reading took longer than {} s and was stopped",
                    measure::reading_limit(8).as_secs()
                ))
            }
            P::Measuring {
                runs,
                mut job,
                deadline,
            } => match job.poll() {
                None => P::Measuring {
                    runs,
                    job,
                    deadline,
                },
                Some(result) => {
                    for run in &runs {
                        measure::remove_run(run);
                    }
                    match result {
                        Ok(v) if v["probe"].is_object() => {
                            // The stand's record keeps a conclusive probe
                            // (C1 rework 4: the stand's facts are measured).
                            let path = self.lens_memory_path();
                            let mut memory = measure::LensMemory::load(&path);
                            if memory.stand.record(&v, &self.plan_conditions(s)) {
                                let _ = memory.save(&path);
                                if self.plan_settings.by_capture_time() {
                                    self.calibration_cost = exposure_rule::calibration_cost(
                                        memory.stand.longest_s(None),
                                        self.plan_settings.plan.stillness_probe,
                                    );
                                }
                            }
                            self.pass.facts.stillness = Some(v);
                            self.pass.facts.revision += 1;
                            // C1: the stillness limit holds the rule.
                            self.rule_after_probe(s);
                            P::Idle
                        }
                        Ok(_) => P::Failed("The stillness probe could not be read".into()),
                        Err(e) => P::Failed(format!("{e:#}")),
                    }
                }
            },
            other => other,
        };
    }
    /// One probe run's limit at the camera's `shutter` (point 6).
    fn probe_run_limit(&self, s: &Snapshot, shutter: u64) -> Duration {
        measure::probe_run_limit(
            strehl_capture::timing::shutter_seconds(shutter).unwrap_or(30.0),
            s.host.plan.as_ref().map_or(500, |p| p.settle_ms),
            Self::warmup(s),
        )
    }
    /// The plan's shutter owed by a probe that could not put it back, sent
    /// once the host is idle (point 6).
    /// Then the light, switched off again when the probe found it off and
    /// the host manages power (point 7). One command a poll, each once the
    /// last is answered.
    fn poll_probe_put_back(&mut self, s: &Snapshot) {
        // The plan's shutter and the light go back after a cancelled run
        // has settled, not before the host takes it.
        if self.probe_cancelled.is_some() {
            return;
        }
        if self.probe_put_back.is_none()
            && !self.probe_light_owed
            && self.probe_remove_owed.is_empty()
        {
            return;
        }
        let host = &s.host;
        if host.busy || s.pending || !host.editable || host.phase.active() {
            return;
        }
        for dir in std::mem::take(&mut self.probe_remove_owed) {
            measure::remove_run(&dir);
        }
        if let Some(shutter) = self.probe_put_back {
            match host
                .exposure
                .as_ref()
                .and_then(|e| Some((e.iso?, e.shutter?)))
            {
                Some((_, now)) if now == shutter => self.probe_put_back = None,
                Some((iso, _)) => return self.command(s, Command::Exposure { iso, shutter }),
                None => self.probe_put_back = None,
            }
        }
        if self.probe_light_owed {
            let power = host
                .power
                .as_ref()
                .filter(|p| p.available && p.manage_stack);
            match power.map(|p| p.light.on) {
                Some(Some(true)) => self.command(
                    s,
                    Command::Power {
                        device: strehl_capture::power::Outlet::Light,
                        on: false,
                    },
                ),
                _ => self.probe_light_owed = false,
            }
        }
    }
    /// A run a Cancel left on the host: stopped once the host has started
    /// it, its folder removed once the host is idle (judged the desktop's
    /// own, as any probe run); let go when the host took nothing for it or
    /// past its limit.
    fn poll_probe_cancelled(&mut self, s: &Snapshot, now: Instant) {
        let Some(mut c) = self.probe_cancelled.take() else {
            return;
        };
        let host = &s.host;
        let idle = !host.busy && !s.pending && !host.phase.active();
        match c.run.observe(s) {
            Sight::Lost(_) => {}
            Sight::Complete | Sight::Ended(_) if idle => {
                if let Some(dir) = c.run.folder() {
                    measure::remove_run(dir);
                }
            }
            _ if now > c.deadline => {}
            Sight::Running if !c.stopped && host.phase.active() => {
                self.command(s, Command::Stop {});
                c.stopped = true;
                self.probe_cancelled = Some(c);
            }
            _ => self.probe_cancelled = Some(c),
        }
    }
    /// Cancel the stillness probe (C1 second rework, point 6): while a run
    /// is taken the host is told to stop and the plan's shutter goes back
    /// once it is idle; while the frames are read the reading stops. Either
    /// way the probe's runs are removed and the desktop can start a capture
    /// at once.
    pub fn cancel_still_probe(&mut self) -> anyhow::Result<()> {
        use measure::StillProbe as P;
        match std::mem::take(&mut self.still_probe) {
            P::Capturing {
                run,
                long_dir,
                long,
                deadline,
                ..
            } => {
                let mut stopped = false;
                if let Some(s) = self.connection.as_ref().map(Connection::snapshot)
                    && s.fresh()
                    && s.host.phase.active()
                {
                    self.command(&s, Command::Stop {});
                    stopped = true;
                }
                // The run may not have started yet (its request in flight, or
                // not yet taken by the host): it is followed until it settles.
                self.probe_cancelled = Some(CancelledProbe {
                    run: run.clone(),
                    stopped,
                    deadline,
                });
                // The long group's run is complete: it goes now. The run being
                // taken goes once the host is idle (its RAWs may still be on
                // their way to its folder).
                if let Some(dir) = &long_dir {
                    measure::remove_run(dir);
                }
                self.probe_remove_owed
                    .extend(run.folder().map(Path::to_owned));
                self.probe_put_back = Some(long);
                self.probe_light_owed = self.probe_found_light_off;
            }
            P::Measuring { runs, job, .. } => {
                job.cancel();
                for run in &runs {
                    measure::remove_run(run);
                }
            }
            other => {
                self.still_probe = other;
                anyhow::bail!("No stillness probe is running");
            }
        }
        self.pass.facts.stillness_wanted = false;
        self.still_probe = P::Failed("The stillness probe was cancelled".into());
        Ok(())
    }
    /// Cancel the lamp check (C1 second rework, point 6).
    pub fn cancel_lamp_check(&mut self) -> anyhow::Result<()> {
        let connection = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?;
        let s = connection.snapshot();
        let mut send = |command| -> anyhow::Result<String> {
            let request = s.request(command)?;
            let id = request.id.clone();
            connection.command(request)?;
            Ok(id)
        };
        self.lamp.cancel(&s, &mut send)
    }
    /// One of the probe's runs: one four-shot group at `at` and `shutter`,
    /// a test shot of one focus position (C1 second rework, point 5),
    /// tracked as the desktop's own (lane g1).
    fn send_probe_run(
        &mut self,
        s: &Snapshot,
        at: u16,
        shutter: u64,
        now: Instant,
    ) -> anyhow::Result<own_run::OwnRun> {
        let asked = own_run::Asked::new(own_run::TEST, Some(vec![at]), Some(4));
        let request = s
            .request(Command::CapturePositions {
                positions: vec![at],
                keep_power_on: true,
                kind: PositionsKind::Test,
                shutters: Some(vec![shutter]),
            })
            .and_then(|r| self.submit_capture(r))?;
        Ok(own_run::OwnRun::sent(s, asked, request, now))
    }
    fn check_proof(&mut self, base: PathBuf, others: Vec<PathBuf>, seconds: f64) -> measure::Proof {
        let Some(engine) = &self.engine else {
            return measure::Proof::Failed("The Strehl engine was not found".into());
        };
        match tools::EngineJob::start(
            engine,
            vec!["pixel-shift".into(), base.as_os_str().to_owned()],
        ) {
            Ok(job) => measure::Proof::Checking {
                base,
                others,
                job: Box::new(job),
                seconds,
            },
            Err(e) => measure::Proof::Failed(format!("{e:#}")),
        }
    }
    /// The test pair at the busiest position: the camera's shutter (at most
    /// 1.3 s) and five stops under, one RAW each.
    fn start_test_pair(&mut self, s: &Snapshot, at: u16, now: Instant) -> measure::Stage {
        let Some(e) = s.host.exposure.as_ref() else {
            return measure::Stage::Failed("The camera's exposure is not known".into());
        };
        let Some(pair) = e
            .shutter
            .and_then(|c| measure::test_shutters_within(&e.shutter_options, c, self.long_max_s(s)))
        else {
            return measure::Stage::Failed("The camera's shutters are not known".into());
        };
        self.pass.facts.light_on_seconds = self.light_on_for(now).map(|d| d.as_secs_f64());
        self.pass.facts.f_number = e.f_number;
        if s.host.shots_per_plane == Some(4) {
            self.command(s, Command::PixelShift { shots: 1 });
        }
        if self.pass.four_before {
            self.four_owed = true;
        }
        self.restore_four_after_calibration = self.pass.four_before;
        // No second round: a pair at one position has no step to measure.
        self.calibration = tools::Calibration::Switching {
            restore_four: false,
            positions: vec![at, at],
            shutters: Some(vec![pair.0, pair.1]),
            round: 1,
            arm: false,
            deadline: now + tools::SWITCH_TIMEOUT,
        };
        measure::Stage::Test {
            position: at,
            shutters: pair,
        }
    }
    /// The survey on the grid of spec 4.2 around the sweep's range.
    fn start_survey(
        &mut self,
        s: &Snapshot,
        busiest: u16,
        shutters: (u64, u64),
        now: Instant,
    ) -> measure::Stage {
        let Some((lo, hi)) = self.pass.facts.peaks.as_ref().and_then(|p| p.range) else {
            return measure::Stage::Failed("The sweep found no range".into());
        };
        // Lane closeup-cal: a side the lens cannot focus past is surveyed to
        // the lens's end, so the in-focus range and the marks reach it.
        let (cut_low, cut_high) = self.pass.facts.lens_cut;
        let (lo, hi) = (
            cut_low.map_or(lo, |n| lo.min(f64::from(n.at))),
            cut_high.map_or(hi, |f| hi.max(f64::from(f.at))),
        );
        // Review F3: every survey position the host's travel check accepts
        // (each run is approached from below; off: the reach as before).
        let approach = s.host.plan.as_ref().map_or(sweep::APPROACH, |p| p.approach);
        let reach = measure::survey_reach(s.host.lens_travel.range(), approach, self.pass.extend);
        // Lane qf-survey (Q7): the sharp depth the survey is planned for:
        // the lens memory's, else the sweep's curve width, else 45 as before;
        // the cluster spaced for it (wider where the sweep's is the seed).
        let (w0, cluster, source) = measure::survey_seed(
            self.pass.w0_remembered.then_some(self.pass.w0),
            self.pass.facts.sweep_curve.map(|(w, _)| w),
        );
        self.pass.survey_w0 = Some(w0);
        // C1 second rework, point 1, and lane qf-survey (c): the survey
        // fitted to its real limit whatever the exposure rule's switch; with
        // the rule on its long shutter is held shorter first, as before.
        let options = s
            .host
            .exposure
            .as_ref()
            .map(|e| e.shutter_options.clone())
            .unwrap_or_default();
        let settle_ms = s.host.plan.as_ref().map_or(500, |p| p.settle_ms);
        let (plan, spacing) = measure::fit_survey(
            (lo, hi),
            f64::from(busiest),
            (w0, cluster),
            shutters,
            reach,
            &options,
            settle_ms,
            (
                measure::SURVEY_LIMIT_S,
                self.plan_settings.by_capture_time(),
            ),
        );
        self.pass.facts.survey_left_out = plan.left_out;
        let (positions, codes, shutters) = (plan.positions, plan.codes, plan.shutters);
        self.pass.facts.survey_plan = Some(measure::SurveyPlanned {
            w0,
            source,
            spacing,
            cluster,
            raws: codes.len(),
            seconds: plan.seconds,
            deadline_s: measure::survey_deadline_s(plan.seconds, Self::warmup(s).as_secs_f64()),
        });
        self.pass.facts.survey_progress = None;
        self.pass.facts.shutters = Some(shutters);
        let n = positions.len();
        // The test pair's end cleared the restore (it set four-shot itself
        // only when it stood alone): the survey that follows must set it
        // again if it is stopped or fails (W3, OBSERVED 2026-11-28).
        self.restore_four_after_calibration = self.pass.four_before;
        self.calibration = tools::Calibration::Switching {
            restore_four: self.pass.four_before,
            positions,
            shutters: Some(codes),
            round: 1,
            arm: false,
            deadline: now + tools::SWITCH_TIMEOUT,
        };
        measure::Stage::Survey {
            shutters,
            positions: n,
        }
    }
    /// `calibrate_step` from the control interface.
    pub fn calibrate(&mut self) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        anyhow::ensure!(!self.calibrating(), "A calibration is running");
        anyhow::ensure!(self.engine.is_some(), "The Strehl engine was not found");
        anyhow::ensure!(!self.test_shot.running(), "A test shot is running");
        anyhow::ensure!(
            s.fresh() && s.host.editable && !s.pending,
            "The camera is not ready"
        );
        anyhow::ensure!(s.host.bounds_set(), "Mark the start and end first");
        self.start_calibration(&s);
        match self.error.take() {
            Some(e) => {
                self.calibration = tools::Calibration::Failed(e.clone());
                anyhow::bail!(e)
            }
            None => Ok(()),
        }
    }
    fn completed_folder(&self, index: usize) -> anyhow::Result<PathBuf> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        Ok(s.completed
            .get(index)
            .ok_or_else(|| anyhow::anyhow!("Completed capture unavailable"))?
            .folder
            .clone())
    }
    /// `measure_focus_step` from the control interface.
    pub fn measure_focus_step(&mut self, index: usize) -> anyhow::Result<()> {
        let folder = self.completed_folder(index)?;
        anyhow::ensure!(!self.step_report.running(), "A measurement is running");
        let engine = self.engine.clone();
        self.step_report.start(
            engine.as_deref(),
            &folder,
            vec!["focus-step".into(), folder.clone().into_os_string()],
        );
        Ok(())
    }
    /// `compact_capture` from the control interface: an estimate, or (after
    /// an estimate of the same capture) the compaction itself.
    pub fn compact(&mut self, index: usize, apply: bool) -> anyhow::Result<()> {
        let folder = self.completed_folder(index)?;
        anyhow::ensure!(
            !self.compact_estimate.running() && !self.compact_apply.running(),
            "A compaction is running"
        );
        let engine = self.engine.clone();
        let mut args = vec!["compact".into(), folder.clone().into_os_string()];
        if apply {
            anyhow::ensure!(
                matches!(self.compact_estimate.for_folder(&folder), Some(Ok(_))),
                "Estimate this capture's compaction first"
            );
            args.push("--apply".into());
            self.compact_apply.start(engine.as_deref(), &folder, args);
        } else {
            self.compact_estimate
                .start(engine.as_deref(), &folder, args);
        }
        Ok(())
    }
    /// Calibration, focus-step, compaction and test-shot state for snapshots.
    fn tools_public(&self) -> Value {
        use tools::Calibration as C;
        let now = Instant::now();
        let result = match &self.calibration {
            C::Restoring { result, .. } | C::Done(result) => result.clone(),
            C::Failed(e) => json!({"error":e}),
            _ => Value::Null,
        };
        json!({"calibration":{"stage":self.calibration.stage(),"result":result,
                "gives_up_seconds":self.calibration.gives_up_in(now).map(|d| d.as_secs_f64()),
                "pass":self.pass.public(),
                "survey_kept":self.pass.facts.survey_run.is_some(),
                "core_sample":{"reading":self.core.is_some(),"error":self.core_error,
                    "sample":self.core_ready.as_ref().map(|c| json!({"tile":[c.tile.0,c.tile.1],"focus":c.focus,
                        "sentence":c.sentence,"crops":c.crops.iter().map(|x| x.0).collect::<Vec<_>>(),
                        "curve":c.curve}))},
                "proof":{"running":self.proof.running(),
                    "error":match &self.proof { measure::Proof::Failed(e) => Some(e.clone()), _ => None },
                    "results":self.pass.facts.proofs.iter().map(|p| json!({"verdict":p.verdict,"reason":p.reason,
                        "retake":p.retake,"local_px":p.local_px,"limit_px":p.limit_px,"residual_px":p.residual_px,
                        "seconds":p.seconds})).collect::<Vec<_>>(),
                    "line":measure::proof_line(&self.pass.facts.proofs)},
                // C3: the probe (its JSON) when measured since the
                // pass began (C1 treats an older one as absent).
                "stillness":{"running":self.still_probe.running(),"wanted":self.pass.facts.stillness_wanted,
                    "error":match &self.still_probe { measure::StillProbe::Failed(e) => Some(e.clone()), _ => None },
                    "probe":self.pass.started
                        .and_then(|i| std::time::SystemTime::now().checked_sub(i.elapsed()))
                        .and_then(|t| self.pass.facts.stillness_since(t)).cloned(),
                    "row":self.pass.facts.stillness.as_ref().and_then(measure::stillness_row)},
                // C1: the exposure rule's choice or why none (null with the
                // switch off), and the planner's switches.
                "exposure_rule":match &self.pass.facts.exposure_rule {
                    Some(Ok(c)) => json!({"choice":c,"rows":c.rows()}),
                    Some(Err(e)) => json!({"error":e}),
                    None => Value::Null},
                "plan_settings":self.plan_settings,
                "light_on_seconds":self.light_on_for(now).map(|d| d.as_secs_f64())},
            "focus_step":self.step_report.public(),
            "compact_estimate":self.compact_estimate.public(),
            "compact":self.compact_apply.public(),
            "test_shot":self.test_shot.public(now),"proof_picture":{"stage":self.proof_picture.stage(),"line":self.proof_picture.line()},
            "lamp_check":self.lamp.public(now, self.lamp_state(now)),
            // Lane step-offer: the option, the last calibration's measured
            // step (null with the option off) and why it has none.
            "step_offer":{"on":self.step_offer_setting.offer,
                "offer":self.step_offer.as_ref().map(step_offer::Offer::public),
                "why":self.step_offer_why},
            // Lane ctl: "Measure this hold", and why its button is not
            // offered now (null when it is).
            "hold_measure":self.hold_measure.as_ref().map(|m| m.public(now)),
            "hold_measure_refused":self.hold_measure_refused(),
            "guide_frames":{"on":self.guide_frames_on,"stage":self.guide_frames.stage(),"line":self.guide_frames.line()},
            "connect_wait":self.connect_wait.as_ref().map(|w| json!({"gives_up_seconds":w.gives_up_in(now).as_secs_f64()})),
            "connect_note":self.connect_note})
    }
    /// Starts, watches and ends the engine's checker for the capture being
    /// written (see `capture-follow.rs`). Called every frame, whichever tab
    /// is open, once Capture has connected.
    pub fn poll_follow(&mut self, engine: Option<&std::path::Path>) {
        self.engine = engine.map(std::path::Path::to_path_buf);
        self.poll_tools();
        let Some(connection) = &self.connection else {
            return;
        };
        let s = connection.snapshot();
        // Live while the station is shown or a sequence runs; 1 Hz otherwise.
        let open = self.station_open.unwrap_or(self.shown);
        self.shown = false;
        connection.set_cadence(Cadence::choose(open, s.host.phase.active()));
        let capturing = s.host.phase.capturing();
        let not_a_stack = self.not_a_stack(&s);
        let current = s.in_progress.as_ref().filter(|_| !not_a_stack);
        // Retakes after the capture ended (h-retake) go into its run: its
        // checker, finished with the capture, checks them too.
        let followup_run = s
            .host
            .retakes
            .as_ref()
            .filter(|r| r.followup.is_some() && capturing)
            .and_then(|r| r.run.clone());
        if let Some(name) = followup_run
            && self.follow_enabled
            && let Some(engine) = engine
        {
            let folder = self
                .follower
                .as_ref()
                .map(|f| f.run.clone())
                .into_iter()
                .chain(s.completed.iter().map(|c| c.folder.clone()))
                .chain(s.stopped.iter().map(|c| c.folder.clone()))
                .find(|f| f.file_name().and_then(|n| n.to_str()) == Some(name.as_str()));
            let idle = self.follower.as_ref().is_none_or(|f| !f.running());
            if let Some(folder) = folder
                && idle
                && self
                    .follow_refused
                    .as_ref()
                    .is_none_or(|(r, _)| *r != folder)
            {
                match follow::Follower::start(engine, &folder, Some(self.config.clone())) {
                    Ok(f) => {
                        // Its capture was offered once already.
                        let mut f = f;
                        f.offered = true;
                        self.follower = Some(f);
                    }
                    Err(e) => self.follow_refused = Some((folder, format!("{e:#}"))),
                }
            }
        }
        if let Some(f) = &mut self.follower {
            f.set_max_retakes(s.host.max_retakes() as usize);
            f.poll();
            if f.running() {
                let followed = current.filter(|r| r.folder == f.run);
                if !self.follow_enabled {
                    f.stop("Turned off; the planes checked so far are kept");
                } else if current.is_some()
                    && followed.is_none()
                    && !f.run.join("result.json").exists()
                {
                    f.stop("A newer capture started");
                } else if followed.is_some_and(|r| r.idle > follow::ABANDONED) && !capturing {
                    f.stop("No new RAWs for 10 minutes; the planes checked so far are kept");
                }
            }
            if f.state == follow::State::Finished && !f.offered {
                f.offered = true;
                if self.stack_when_done && crate::capture_client::verify_completed(&f.run).is_ok() {
                    self.finished_capture = Some(f.run.clone());
                }
            }
        }
        let Some(run) = current else { return };
        let fresh = self
            .follower
            .as_ref()
            .is_none_or(|f| !f.running() && (f.run != run.folder || f.observing));
        let refused = self
            .follow_refused
            .as_ref()
            .is_some_and(|(r, _)| *r == run.folder);
        // A calibration survey is measured and deleted, never followed; nor
        // is a test shot (`not_a_stack` above).
        if self.follow_enabled
            && fresh
            && !refused
            && (capturing || run.idle < follow::ABANDONED)
            && let Some(engine) = engine
        {
            match follow::Follower::start(engine, &run.folder, Some(self.config.clone())) {
                Ok(f) => {
                    self.follower = Some(f);
                    self.follow_note = None;
                }
                Err(e) => self.follow_refused = Some((run.folder.clone(), format!("{e:#}"))),
            }
        }
    }
    /// A capture that finished, was checked while it ran, and is to be
    /// opened in Projects and stacked.
    /// Start the next capture from this outline (plan S1: a new stack of a
    /// subject starts from its last outline).
    pub fn set_pending_subject(&mut self, subject: Option<strehl_capture::model::Subject>) {
        self.pending_subject = subject;
    }
    /// X57, "Shoot again with these settings": a new capture (the step
    /// calibration kept) whose plan is `plan`, given to the host one value
    /// at a time once it is ready, the outline first. Returns what it says
    /// it took and what the host cannot take.
    pub(crate) fn shoot_again(&mut self, stack: &str, plan: &reuse::StackPlan) -> String {
        let s = self.station_snapshot_for_reuse();
        if s.host.phase.capturing() {
            return format!(
                "A capture is running: {stack}'s settings were not applied; shoot again once it ends."
            );
        }
        self.new_capture(true);
        self.pending_subject = reuse::outline(plan);
        self.fill_queue.extend(reuse::intents(plan));
        reuse::summary(stack, plan, s.fresh().then_some(&s.host))
    }
    fn station_snapshot_for_reuse(&self) -> crate::capture_client::Snapshot {
        self.connection
            .as_ref()
            .map(crate::capture_client::Connection::snapshot)
            .unwrap_or_default()
    }
    pub fn take_finished_capture(&mut self) -> Option<PathBuf> {
        self.finished_capture.take()
    }
    fn follow_public(&self) -> Value {
        json!({"enabled":self.follow_enabled,"stack_when_done":self.stack_when_done,
            "checker":self.follower.as_ref().map(follow::Follower::public),
            "refused":self.follow_refused.as_ref().map(|(run, e)| json!({"run":run,"error":e})),
            "note":self.follow_note})
    }
    /// Lane hold-close: see [`Connection::begin_close_holds`].
    pub fn begin_close_holds(&self) -> Option<(Vec<String>, Duration)> {
        self.connection.as_ref()?.begin_close_holds()
    }
    /// Lane no-drop: see [`Connection::begin_leaving`].
    pub fn begin_leaving(&self) -> Option<std::sync::Arc<std::sync::atomic::AtomicBool>> {
        self.connection.as_ref()?.begin_leaving()
    }
    /// Lane hold-close: see [`Connection::close_holds_state`].
    pub fn close_holds_state(&self) -> crate::capture_client::HoldCloseState {
        self.connection.as_ref().map_or(
            crate::capture_client::HoldCloseState::Confirmed,
            Connection::close_holds_state,
        )
    }
    pub fn activate(&mut self, ctx: &egui::Context) {
        if self.connection.is_none() {
            match Connection::start(self.config.clone(), self.path.clone(), ctx.clone()) {
                Ok(connection) => self.connection = Some(connection),
                Err(e) => self.error = Some(format!("{e:#}")),
            }
        }
    }

    pub fn snapshot(&self) -> Value {
        let mut value = self
            .connection
            .as_ref()
            .map_or(json!({"online":false,"initialized":false}), |c| {
                c.snapshot().public()
            });
        value["follow"] = self.follow_public();
        value["tools"] = self.tools_public();
        // Lane ctl: the Capture step's words (strip, footer, readout, lamp,
        // holds), so acceptance reads them without a screenshot.
        value["plan_view"] = self.plan_public();
        value
    }
    /// Turns stacking during capture on or off. Turning it on, or retrying,
    /// lets a stopped or failed checker start again.
    pub fn set_follow(&mut self, enabled: bool) {
        self.follow_enabled = enabled;
        if enabled {
            self.follow_refused = None;
            if self.follower.as_ref().is_some_and(|f| !f.running()) {
                self.follower = None;
            }
        }
    }
    pub fn ready_for_screenshot(&self) -> bool {
        // The background thread may publish new status halfway through paint.
        // A screenshot must wait for the state that was actually drawn.
        self.painted_ready
    }
    /// [`Self::submit`] for a capture: the request's id, by which the host
    /// names the run it starts (lane g1).
    fn submit_capture(&mut self, request: CommandRequest) -> anyhow::Result<String> {
        let id = request.id.clone();
        self.submit(request)?;
        Ok(id)
    }
    pub fn submit(&mut self, request: CommandRequest) -> anyhow::Result<()> {
        let owner = pass_requests::owner(self);
        let connection = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?;
        // Lane no-drop (review finding 5): while a calibration runs, every
        // request it (or anything else) makes carries the pass's number, so
        // what still waits when it is stopped or ends is not sent after it.
        // Off, or no calibration running: as before.
        match owner {
            Some(owner) => connection.command_owned(request, owner),
            None => connection.command(request),
        }
    }
    pub fn import_completed(&mut self, index: usize) -> anyhow::Result<()> {
        let c = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?;
        let s = c.snapshot();
        let stack = s
            .completed
            .get(index)
            .ok_or_else(|| anyhow::anyhow!("Completed stack unavailable"))?;
        c.handoff(stack.folder.clone())
    }
    pub fn take_handoff(&self) -> Option<PathBuf> {
        self.connection.as_ref()?.take_handoff()
    }
    pub fn start_receiver(&self) -> anyhow::Result<()> {
        self.connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .start_receiver()
    }
    pub fn set_compression(&self, compressed: bool) -> anyhow::Result<()> {
        let c = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?;
        let s = c.snapshot();
        let folder = s.receiver["folder"]
            .as_str()
            .ok_or_else(|| anyhow::anyhow!("Receiver unavailable"))?;
        c.storage(folder.into(), compressed)
    }
    fn command(&mut self, s: &Snapshot, command: Command) {
        let result = s.request(command).and_then(|r| self.submit(r));
        self.record(result);
    }
    fn record(&mut self, result: anyhow::Result<()>) {
        self.error = result.err().map(|e| format!("{e:#}"));
    }
    fn phone_ui(&mut self, ctx: &egui::Context) {
        if !self.phone_open {
            return;
        }
        let mut config = self.config.clone();
        if let Err(e) = config.normalize() {
            self.error = Some(e.to_string());
            self.phone_open = false;
            return;
        }
        let link = format!("{}/#key={}", config.controller, config.pairing_key);
        if self
            .phone_texture
            .as_ref()
            .is_none_or(|(old, _)| old != &link)
        {
            match crate::capture_aids::phone_qr(&link) {
                Ok(qr) => {
                    self.phone_texture = Some((
                        link.clone(),
                        ctx.load_texture(
                            "private-phone-pairing",
                            qr,
                            egui::TextureOptions::NEAREST,
                        ),
                    ))
                }
                Err(e) => {
                    self.error = Some(e.to_string());
                    self.phone_open = false;
                    return;
                }
            }
        }
        egui::Window::new("Phone remote control")
            .open(&mut self.phone_open)
            .collapsible(false)
            .resizable(false)
            .show(ctx, |ui| {
                ui.label("Scan with your phone camera on the same Wi-Fi.");
                if let Some((_, texture)) = &self.phone_texture {
                    ui.image((texture.id(), texture.size_vec2() * 5.0));
                }
                ui.label(&config.controller);
                if ui.button("Copy pairing link").clicked() {
                    ui.ctx().copy_text(link);
                }
                ui.small("This QR includes your private pairing key.");
                ui.small("Android Chrome may need Nearby devices permission.");
            });
    }
    fn sync_plan(&mut self, plan: Plan, revision: u64) {
        // Only the sequence settings are editable drafts. The Pi owns both marks.
        self.draft.start = plan.start;
        self.draft.end = plan.end;
        self.confirmed_plan.start = plan.start;
        self.confirmed_plan.end = plan.end;
        if !self.draft_dirty {
            self.draft = plan.clone();
            self.confirmed_plan = plan;
            self.draft_revision = revision;
        } else if self.confirmed_plan == plan {
            self.draft_revision = revision;
        }
    }
    fn observe_focus(&mut self, s: &Snapshot) {
        let host = &s.host;
        if !s.fresh()
            || !matches!(
                host.phase,
                HostPhase::Ready | HostPhase::Complete | HostPhase::Stopped | HostPhase::Moving
            )
        {
            self.focus_pending = None;
            self.focus_flight = None;
        }
        if let Some((target, revision, sent)) = self.focus_flight {
            if s.command_error.is_some() || sent.elapsed() > Duration::from_secs(15) {
                self.focus_pending = None;
                self.focus_flight = None;
                self.error = Some(
                    "Focus move was not confirmed. Check the camera before scrubbing again.".into(),
                );
            } else if host.camera_revision.is_some_and(|r| r > revision)
                && host.editable
                && !s.pending
            {
                self.focus_flight = None;
                if host.position != Some(target) {
                    self.focus_pending = None;
                    self.error = Some(
                        "Focus did not reach the slider target; move was not repeated.".into(),
                    );
                }
            }
        }
        if self.focus_pending.is_none()
            && self.focus_flight.is_none()
            && let Some(p) = host.position
        {
            self.focus_target = p;
        }
    }
    fn flush_focus(&mut self, s: &Snapshot) {
        if self.focus_flight.is_some() || s.pending || !s.fresh() || !s.host.editable {
            return;
        }
        if let Some(target) = self.focus_pending.take() {
            if s.host.position == Some(target) {
                return;
            }
            let revision = s.host.camera_revision.unwrap_or(0);
            let result = s
                .request(Command::Focus { target })
                .and_then(|r| self.submit(r));
            if result.is_ok() {
                self.focus_flight = Some((target, revision, Instant::now()));
            }
            self.record(result);
        }
    }
    fn connection_ui(&mut self, ui: &mut egui::Ui, s: &Snapshot) {
        let connected = s.host.connected;
        ui.horizontal(|ui| {
            ui.colored_label(
                if s.fresh() { GREEN } else { AMBER },
                if s.fresh() {
                    "●  Pi online"
                } else {
                    "○  Pi offline"
                },
            );
            if s.host.demo {
                ui.label(RichText::new("SIMULATOR").color(AMBER));
            }
        });
        ui.label(
            RichText::new(s.host.camera_model.as_deref().unwrap_or(if connected {
                "Camera connected"
            } else {
                "Camera not connected"
            }))
            .strong()
            .size(18.0),
        );
        let can_disconnect = s.fresh() && connected && s.host.editable && !s.pending;
        if !can_disconnect && self.confirm == Some(Confirm::Disconnect) {
            self.confirm = None;
        }
        ui.horizontal(|ui| {
            if ui
                .add_enabled(
                    s.fresh() && !connected && !s.pending && self.connect_wait.is_none(),
                    egui::Button::new("Connect camera"),
                )
                .clicked()
            {
                self.connect_camera(s, Command::Connect {});
            }
            if self.confirm == Some(Confirm::Disconnect) {
                if ui
                    .add_enabled(can_disconnect, egui::Button::new("Disconnect now"))
                    .clicked()
                {
                    self.confirm = None;
                    self.command(s, Command::Disconnect {});
                }
                if ui.button("Keep connected").clicked() {
                    self.confirm = None;
                }
            } else if ui
                .add_enabled(can_disconnect, egui::Button::new("Disconnect…"))
                .on_hover_text("Asks before releasing the camera")
                .clicked()
            {
                self.confirm = Some(Confirm::Disconnect);
            }
        });
        if self.confirm == Some(Confirm::Disconnect) {
            ui.small("Release the camera? Marks and the subject region are cleared.");
        }
        self.connect_wait_ui(ui);
        if ui
            .add_enabled(
                !self.config.controller.is_empty(),
                egui::Button::new("Phone control · QR code"),
            )
            .clicked()
        {
            self.phone_open = true;
        }
        egui::CollapsingHeader::new("Connection settings").default_open(self.config.controller.is_empty()).show(ui,|ui| {
            ui.label("Pi address or pairing link");
            ui.add(egui::TextEdit::singleline(&mut self.config.controller).desired_width(f32::INFINITY).hint_text("http://<the Pi's address>:8787"));
            ui.label("Pairing key");
            ui.add(egui::TextEdit::singleline(&mut self.config.pairing_key).password(true).desired_width(f32::INFINITY));
            ui.label("Local subnet");ui.text_edit_singleline(&mut self.config.lan);
            ui.label("Receiver configuration on this PC");
            let mut receiver_path=crate::display_path::display_path(&self.config.receiver_config);
            if ui.add(egui::TextEdit::singleline(&mut receiver_path).desired_width(f32::INFINITY)).changed(){self.config.receiver_config=receiver_path.into();}
            if ui.add_enabled(!s.pending,egui::Button::new("Save connection")).clicked() {
                let result=self.config.normalize().and_then(|()|self.connection.as_ref().unwrap().configure(self.config.clone()));
                self.record(result);
            }
            ui.small("LAN only. Use the same pairing key as your phone. Closing Strehl leaves the Pi's sequence running.");
        });
        if let Some(error) = &s.connection_error {
            ui.colored_label(AMBER, error);
        }
    }
    /// Sends a connect (or power-on and connect) and waits for the camera,
    /// with a time limit and Stop waiting.
    fn connect_camera(&mut self, s: &Snapshot, command: Command) {
        let result = s.request(command).and_then(|r| self.submit(r));
        if result.is_ok() {
            self.connect_wait = Some(tools::ConnectWait::new(Instant::now()));
            self.connect_note = None;
        }
        self.record(result);
    }
    fn connect_wait_ui(&mut self, ui: &mut egui::Ui) {
        if let Some(wait) = &self.connect_wait {
            let left = wait.gives_up_in(Instant::now());
            let mut stop = false;
            ui.horizontal_wrapped(|ui| {
                ui.spinner();
                ui.small(format!(
                    "Waiting for the camera · gives up in {} s",
                    left.as_secs()
                ));
                stop = ui
                    .small_button("Stop waiting")
                    .on_hover_text("Stops waiting here; nothing is sent to the camera")
                    .clicked();
            });
            ui.ctx().request_repaint_after(Duration::from_secs(1));
            if stop {
                self.stop_waiting_for_camera();
            }
        } else if let Some(note) = &self.connect_note {
            ui.colored_label(AMBER, note);
        }
    }
    fn storage_ui(&mut self, ui: &mut egui::Ui, s: &Snapshot) {
        ui.label(RichText::new("Storage on this PC").strong());
        let available = s.receiver["ok"] == true;
        let checking = s.receiver.is_null() && s.receiver_error.is_none();
        ui.colored_label(
            if available {
                GREEN
            } else if checking {
                MUTED
            } else {
                AMBER
            },
            if available {
                "Receiver ready · runs in background"
            } else if checking {
                "Checking receiver…"
            } else {
                "Receiver unavailable"
            },
        );
        if !available
            && !checking
            && ui
                .add_enabled(!s.pending, egui::Button::new("Start receiver"))
                .clicked()
        {
            let result = self.connection.as_ref().unwrap().start_receiver();
            self.record(result);
        }
        if !available && let Some(error) = &s.receiver_error {
            ui.small(error);
        }
        ui.small("RAWs go directly to this PC. Keep this PC awake and connected while capturing.");
        let free = s.receiver["free_bytes"].as_u64().unwrap_or(0);
        if available {
            ui.label(format!("{:.1} GB free", free as f64 / 1e9));
        }
        ui.add_enabled_ui(available && !s.pending, |ui| {
            self.folder_dirty |= ui
                .add(
                    egui::TextEdit::singleline(&mut self.folder_draft).desired_width(f32::INFINITY),
                )
                .changed();
            ui.horizontal(|ui| {
                if ui
                    .add_enabled(
                        self.folder_picker.is_none(),
                        egui::Button::new("Choose folder…"),
                    )
                    .clicked()
                {
                    let (tx, rx) = mpsc::channel();
                    self.folder_picker = Some(rx);
                    std::thread::spawn(move || {
                        let _ = tx.send(
                            rfd::FileDialog::new()
                                .set_title("Save new captures here")
                                .pick_folder(),
                        );
                    });
                }
                if ui
                    .add_enabled(self.folder_dirty, egui::Button::new("Save folder"))
                    .clicked()
                {
                    let result = self.connection.as_ref().unwrap().storage(
                        PathBuf::from(&self.folder_draft),
                        s.receiver["compress_raw"] != false,
                    );
                    if result.is_ok() {
                        self.folder_dirty = false;
                    }
                    self.record(result);
                }
            });
            let mut compressed = s.receiver["compress_raw"] != false;
            if ui
                .checkbox(&mut compressed, "Keep RAWs losslessly compressed")
                .changed()
                && let Some(folder) = s.receiver["folder"].as_str()
            {
                let result = self
                    .connection
                    .as_ref()
                    .unwrap()
                    .storage(folder.into(), compressed);
                self.record(result);
            }
        });
        ui.small("Strehl opens .ARW.straw directly. Changes apply to new stacks.");
        if let Some(receipt) = &s.host.storage.receipt {
            if let Some(rate) = receipt.wire_mb_per_second {
                ui.label(format!("Last transfer  {rate:.1} MB/s on Wi-Fi"));
            }
            if let (Some(raw), Some(stored)) = (receipt.bytes, receipt.storage_bytes)
                && raw > 0.0
            {
                ui.label(format!("Space saved  {:.0}%", 100.0 * (1.0 - stored / raw)));
            }
        }
    }
    /// Captures that ended early, listed as "stopped · N planes" and opened
    /// like any folder (Studio 2, D13).
    fn stopped_ui(&mut self, ui: &mut egui::Ui, s: &Snapshot, can_import: bool) {
        if s.stopped.is_empty() {
            return;
        }
        ui.add_space(8.0);
        ui.label(RichText::new("Stopped captures").strong());
        self.selected_stopped = self.selected_stopped.min(s.stopped.len() - 1);
        let name = |run: &crate::capture_client::StoppedCapture| {
            format!(
                "{} · {}",
                run.folder.file_name().unwrap_or_default().to_string_lossy(),
                run.label()
            )
        };
        crate::theme::Dropdown::from_id_salt("capture-stopped")
            .width(ui.available_width() - 15.0)
            .selected_text(name(&s.stopped[self.selected_stopped]))
            .show_ui(ui, |ui| {
                for (i, run) in s.stopped.iter().enumerate() {
                    ui.selectable_value(&mut self.selected_stopped, i, name(run));
                }
            });
        let run = &s.stopped[self.selected_stopped];
        ui.small(format!(
            "{} RAWs on this PC{}{}",
            run.frames,
            if run.unverified > 0 {
                format!(" · {} without a matching receipt", run.unverified)
            } else {
                String::new()
            },
            if run.outcome == "uncertain" {
                " · ended by a fault"
            } else {
                ""
            }
        ));
        if ui
            .add_enabled(
                can_import && !s.pending,
                egui::Button::new("Open in Projects"),
            )
            .clicked()
        {
            let result = self.import_stopped(self.selected_stopped);
            self.record(result);
        }
    }
    fn completed_ui(&mut self, ui: &mut egui::Ui, s: &Snapshot, can_import: bool) {
        ui.label(RichText::new("Completed captures").strong());
        if s.completed.is_empty() {
            ui.small("Completed, durably saved stacks will appear here.");
            self.stopped_ui(ui, s, can_import);
            return;
        }
        self.selected_stack = self.selected_stack.min(s.completed.len() - 1);
        crate::theme::Dropdown::from_id_salt("capture-completed")
            .width(ui.available_width() - 15.0)
            .selected_text(
                s.completed[self.selected_stack]
                    .folder
                    .file_name()
                    .unwrap_or_default()
                    .to_string_lossy(),
            )
            .show_ui(ui, |ui| {
                for (i, stack) in s.completed.iter().enumerate() {
                    ui.selectable_value(
                        &mut self.selected_stack,
                        i,
                        stack
                            .folder
                            .file_name()
                            .unwrap_or_default()
                            .to_string_lossy(),
                    );
                }
            });
        let stack = &s.completed[self.selected_stack];
        ui.small(format!(
            "{} focal planes · {} RAWs · {} per plane",
            stack.planes, stack.frames, stack.shots_per_plane
        ));
        if ui
            .add_enabled(
                can_import && !s.pending,
                egui::Button::new("Open in Projects"),
            )
            .clicked()
        {
            let result = self.import_completed(self.selected_stack);
            self.record(result);
        }
        ui.small("Open the complete bracket for processing.");
        let folder = stack.folder.clone();
        let engine = self.engine.clone();
        ui.add_space(6.0);
        // How finely the planes sampled the depth of field.
        if ui
            .add_enabled(
                !self.step_report.running() && engine.is_some(),
                egui::Button::new("Measure focus step"),
            )
            .on_hover_text("How far detail stays sharp across this capture's planes, and the step that would have done.")
            .clicked()
        {
            self.step_report.start(
                engine.as_deref(),
                &folder,
                vec!["focus-step".into(), folder.clone().into_os_string()],
            );
        }
        if self.step_report.running() && self.step_report.folder.as_deref() == Some(&folder) {
            let mut cancel = false;
            ui.horizontal(|ui| {
                ui.spinner();
                ui.small(format!(
                    "Measuring… {} s",
                    self.step_report.elapsed().unwrap_or_default().as_secs()
                ));
                cancel = ui.small_button("Cancel").clicked();
            });
            ui.ctx().request_repaint_after(Duration::from_secs(1));
            if cancel {
                self.cancel_focus_step();
            }
        }
        match self.step_report.for_folder(&folder) {
            Some(Ok(v)) => {
                ui.small(v["summary"].as_str().unwrap_or(""));
            }
            Some(Err(e)) => {
                ui.colored_label(AMBER, e);
            }
            None => {}
        }
        // Compact: an estimate first, then an explicit confirmation.
        ui.add_space(6.0);
        let busy = self.compact_estimate.running() || self.compact_apply.running();
        if ui
            .add_enabled(!busy && engine.is_some(), egui::Button::new("Compact…"))
            .on_hover_text("Estimate how small this capture becomes when every sample is kept to within half a step of the camera's own noise. Nothing is changed until you confirm.")
            .clicked()
        {
            self.compact_confirm = false;
            self.compact_estimate.start(
                engine.as_deref(),
                &folder,
                vec!["compact".into(), folder.clone().into_os_string()],
            );
        }
        if busy && self.compact_estimate.folder.as_deref() == Some(&folder) {
            let mut cancel = false;
            ui.horizontal(|ui| {
                ui.spinner();
                ui.small(if self.compact_apply.running() {
                    "Compacting… (the originals are replaced one by one, each after its new file reads back)"
                } else {
                    "Estimating…"
                });
                cancel = self.compact_estimate.running() && ui.small_button("Cancel").clicked();
            });
            if cancel {
                self.cancel_compact_estimate();
            }
        }
        if let Some(Ok(v)) = self.compact_apply.for_folder(&folder) {
            let (before, after) = (
                v["before_bytes"].as_f64().unwrap_or(0.0),
                v["after_bytes"].as_f64().unwrap_or(0.0),
            );
            ui.colored_label(
                GREEN,
                format!(
                    "Compacted: {:.1} GB, {:.1} GB freed",
                    after / 1e9,
                    (before - after) / 1e9
                ),
            );
        } else if let Some(Err(e)) = self.compact_apply.for_folder(&folder) {
            ui.colored_label(
                AMBER,
                format!("Compact stopped: {e}. Files not yet compacted are unchanged."),
            );
        } else {
            match self.compact_estimate.for_folder(&folder) {
                Some(Ok(v)) => {
                    let (before, after) = (
                        v["before_bytes"].as_f64().unwrap_or(0.0),
                        v["estimated_after_bytes"].as_f64().unwrap_or(0.0),
                    );
                    ui.small(format!(
                        "Now {:.1} GB; compacted about {:.1} GB ({:.1} GB freed).",
                        before / 1e9,
                        after / 1e9,
                        (before - after) / 1e9
                    ));
                    ui.checkbox(
                        &mut self.compact_confirm,
                        "I understand this is not lossless: every sample is kept to within half a step of the camera's noise (renders measured the same as with that much extra noise, about +0.5 %), the camera's full-size preview JPEG is removed, and the original RAWs cannot be restored afterwards.",
                    );
                    if ui
                        .add_enabled(
                            self.compact_confirm && !busy,
                            egui::Button::new("Compact now"),
                        )
                        .clicked()
                    {
                        self.compact_confirm = false;
                        self.compact_apply.start(
                            engine.as_deref(),
                            &folder,
                            vec![
                                "compact".into(),
                                folder.clone().into_os_string(),
                                "--apply".into(),
                            ],
                        );
                    }
                }
                Some(Err(e)) => {
                    ui.colored_label(AMBER, e);
                }
                None => {}
            }
        }
        self.stopped_ui(ui, s, can_import);
    }
}
/// Calls for the Studio 2 shell and the Capture station. Until the shell
/// wires them, the current Capture tab does not need them all.
#[allow(dead_code)]
impl CaptureWorkspace {
    // ---- Calls for the shell (Studio 2, P6; P0 items 8 and 9) ----------
    //
    // Every frame, on every station:
    //   capture.set_station_open(route == Capture);
    //   capture.poll_background(ctx, engine);        // instead of poll_follow
    // When the Capture station is shown: capture.show(ctx, can_import).
    // For the status bar and the notice tray:
    //   capture.status_line(), capture.unread_notice(), capture.cadence().

    /// Keeps the Pi connection up whenever capture is configured, not only
    /// while Capture is open (P0 item 8), then runs [`Self::poll_follow`].
    /// Polling is 1 Hz with the station closed and no sequence running, and
    /// 5 Hz otherwise ([`Cadence`]). Tests and headless control should pass
    /// an isolated `--capture-settings` file: with the owner's settings this
    /// connects to the real Pi (reads only; it sends no camera command).
    pub fn poll_background(&mut self, ctx: &egui::Context, engine: Option<&std::path::Path>) {
        if !self.config.controller.trim().is_empty() {
            self.activate(ctx);
        }
        self.poll_follow(engine);
        // U17: a stack's capture that ends (complete, stopped or faulted)
        // while the owner is elsewhere asks for attention; a test shot, a
        // survey or a proof does not.
        if let Some(c) = &self.connection {
            let s = c.snapshot();
            let stack = s.host.phase.capturing() && !self.not_a_stack(&s);
            let ended = self.capturing_stack.is_some()
                && (!s.host.phase.capturing() || s.host.sequence_id != self.capturing_stack);
            if ended {
                self.capturing_stack = None;
                crate::attention::request(ctx);
            }
            if stack {
                self.capturing_stack = s.host.sequence_id;
            }
        }
    }
    /// Whether the shell shows the Capture station. Until it is called the
    /// workspace takes [`Self::show`] having run since the last poll.
    pub fn set_station_open(&mut self, open: bool) {
        // C8 step 8, lane c8b: leaving Capture releases the holds kept
        // through a calibration's review.
        if self.station_open == Some(true) && !open {
            self.leaving_capture = true;
        }
        self.station_open = Some(open);
    }
    /// The connection's polling cadence, once connected.
    pub fn cadence(&self) -> Option<Cadence> {
        self.connection.as_ref().map(Connection::cadence)
    }
    /// The newest success notice ("Request accepted", "Connection saved",
    /// ...), once: `None` after it was read, until a new one (P0 item 9).
    pub fn unread_notice(&mut self) -> Option<String> {
        let s = self.connection.as_ref()?.snapshot();
        if s.notice_id == self.notice_read {
            return None;
        }
        self.notice_read = s.notice_id;
        s.notice
    }
    /// A short line for the status bar while a sequence runs or the
    /// desktop's own camera work does; `None` when idle.
    pub fn status_line(&self) -> Option<String> {
        let s = self.connection.as_ref()?.snapshot();
        let host = &s.host;
        if host.phase.active() {
            let what = if host.phase == HostPhase::Scanning {
                "Surveying".to_owned()
            } else {
                format!(
                    "Capturing {} / {} planes",
                    host.completed,
                    host.total.max(host.completed)
                )
            };
            let left = self
                .time_left(&s)
                .map(|r| format!(" · {} left", duration(Some(r))))
                .unwrap_or_default();
            let paused = if host.phase == HostPhase::Paused {
                " · paused"
            } else {
                ""
            };
            return Some(format!("{what}{left}{paused}"));
        }
        if self.calibrating() {
            return Some(format!("Calibrating step · {}", self.calibration.stage()));
        }
        if self.test_shot.running() {
            return Some("Test shot".into());
        }
        (host.phase == HostPhase::Fault).then(|| "Camera needs attention".into())
    }
    /// Every reason Start is unavailable now ([`preflight::start_blockers`]).
    pub fn start_blockers(&self) -> Vec<preflight::Blocker> {
        let s = self
            .connection
            .as_ref()
            .map(Connection::snapshot)
            .unwrap_or_default();
        preflight::start_blockers(&s, self)
    }
    /// The capture, its checker, the calibration and the engine tools as
    /// activities (Studio 2 P5, plan 6.6). Cheap: no I/O, one snapshot read.
    pub(crate) fn report_activities(&self, activities: &mut crate::activity::Activities) {
        use crate::activity::{
            ActivityKind, ActivityState, ActivityStatus, CancelMode, Lane, calibration_status,
            follow_status, tool_status,
        };
        if let Some(connection) = &self.connection {
            let s = connection.snapshot();
            let host = &s.host;
            if host.phase.active() && !self.calibrating() {
                let key = host
                    .sequence_id
                    .map_or_else(|| "capture".to_owned(), |id| format!("sequence:{id}"));
                let paused = host.phase == HostPhase::Paused;
                let mut status = ActivityStatus::new(
                    ActivityKind::Capture,
                    &key,
                    ActivityKind::Capture.label(),
                    Lane::Camera,
                )
                .with_phase(if host.phase == HostPhase::Scanning {
                    "Surveying the range"
                } else if paused {
                    "Paused"
                } else {
                    "Capturing"
                })
                .with_progress(
                    (host.phase != HostPhase::Scanning).then_some(host.completed),
                    (host.phase != HostPhase::Scanning).then_some(host.total.max(host.completed)),
                )
                .with_cancel(CancelMode::Cooperative);
                status.eta = self
                    .time_left(&s)
                    .map(|r| std::time::Duration::from_secs_f64(r.max(0.0)));
                if paused {
                    status.state = ActivityState::Waiting {
                        for_what: "you to resume the capture".into(),
                        gives_up: None,
                    };
                }
                activities.report(status);
            } else if host.phase == HostPhase::Fault {
                activities.report(
                    ActivityStatus::new(
                        ActivityKind::Capture,
                        "capture-fault",
                        ActivityKind::Capture.label(),
                        Lane::Camera,
                    )
                    .with_state(ActivityState::NeedsYou {
                        message: "The camera needs attention".into(),
                        action: Some(crate::activity::ActionId::OpenCapture),
                    }),
                );
            }
        }
        if let Some(follower) = &self.follower {
            activities.report(follow_status(follower));
        }
        if let Some(status) = calibration_status(&self.calibration, "calibration") {
            activities.report(status);
        }
        for (kind, slot, lane) in [
            (ActivityKind::FocusStep, &self.step_report, Lane::Background),
            (
                ActivityKind::CompactEstimate,
                &self.compact_estimate,
                Lane::Background,
            ),
            (ActivityKind::CompactApply, &self.compact_apply, Lane::Heavy),
        ] {
            if let Some(status) = tool_status(kind, slot, lane) {
                activities.report(status);
            }
        }
    }
    /// The capture checker's records, each plane's journal line among them.
    pub fn follow_progress(&self) -> Option<&follow::Progress> {
        self.follower.as_ref().map(follow::Follower::progress)
    }
    /// Takes a test shot at the current focus: one position, power kept on,
    /// marked `kind: "test"` when the host supports it. Its run is never
    /// followed, listed or handed to the library; its RAW's clipped share and
    /// shadow level are read on a worker (`capture.tools.test_shot`).
    pub fn test_shot(&mut self) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        anyhow::ensure!(!self.calibrating(), "A calibration is running");
        anyhow::ensure!(!self.test_shot.running(), "A test shot is running");
        anyhow::ensure!(
            s.fresh() && s.host.editable && !s.pending,
            "The camera is not ready"
        );
        let position = s
            .host
            .position
            .ok_or_else(|| anyhow::anyhow!("The focus position is unknown"))?;
        let kind = if s.host.capabilities.test_shot {
            PositionsKind::Test
        } else {
            PositionsKind::Positions
        };
        let request = s.request(Command::CapturePositions {
            positions: vec![position],
            // Managed power would switch the rig off after one exposure.
            keep_power_on: true,
            kind,
            shutters: None,
        })?;
        let asked = own_run::Asked::new(
            if kind == PositionsKind::Test {
                own_run::TEST
            } else {
                own_run::POSITIONS
            },
            Some(vec![position]),
            Some(s.host.shots()),
        );
        let request = self.submit_capture(request)?;
        self.test_shot_exposure = s.host.exposure.as_ref().and_then(|e| e.iso.zip(e.shutter));
        self.test_shot_f_number = s.host.exposure.as_ref().and_then(|e| e.f_number);
        let now = Instant::now();
        self.test_shot = test_shot::TestShot::Capturing {
            run: own_run::OwnRun::sent(&s, asked, request, now),
            deadline: now + test_shot::TEST_SHOT_TIMEOUT + Self::warmup(&s),
        };
        Ok(())
    }
    /// Frontier C5: "Check lamp", twenty identical single RAWs where the
    /// lens stands, read here for the lamp's steadiness
    /// (`capture.tools.lamp_check`).
    pub fn check_lamp(&mut self) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        anyhow::ensure!(!self.calibrating(), "A calibration is running");
        anyhow::ensure!(!self.test_shot.running(), "A test shot is running");
        anyhow::ensure!(
            !self.proof_picture.running() && !self.proof.running(),
            "A proof is being taken"
        );
        anyhow::ensure!(!s.host.phase.active(), "A capture is running");
        anyhow::ensure!(
            !self.still_probe.running(),
            "The stillness probe is running"
        );
        anyhow::ensure!(
            !self.guide_frames.running(),
            "Guide frames are being taken; the stack follows them"
        );
        let since = self.light_on_since;
        self.lamp.start(&s, since)
    }
    /// Frontier C5: the last lamp check against the lamp now.
    /// The lamp as this desktop last saw its outlet (`light_seen`).
    pub(crate) fn lamp_state(&self, _now: Instant) -> lamp::State {
        self.lamp.state(self.light_on_since, self.light_seen)
    }
    /// Frontier C5: what the plan column shows of the lamp.
    pub(crate) fn lamp_view(&self, s: &Snapshot, now: Instant) -> lamp::LampView {
        let state = self.lamp_state(now);
        lamp::LampView {
            running: self.lamp.running(),
            line: self.lamp.line(now, state),
            history: lamp::history(s, self.light_on_for(now)),
            again: matches!(state, lamp::State::NotSteady | lamp::State::Switched),
            setting: Some(self.lamp.setting.clone()),
        }
    }
    /// N1: a proof picture where the lens stands, stopped down to f/22 at
    /// one shot, the camera's settings put back after (capture.tools.proof_picture).
    pub fn proof_picture(&mut self) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        anyhow::ensure!(!self.calibrating(), "A calibration is running");
        anyhow::ensure!(!self.test_shot.running(), "A test shot is running");
        anyhow::ensure!(
            !self.proof_picture.running(),
            "A proof picture is being taken"
        );
        anyhow::ensure!(
            s.fresh() && s.host.editable && !s.pending && !s.host.busy,
            "The camera is not ready"
        );
        let plan = proof_picture::plan(&s)?;
        self.proof_picture = proof_picture::ProofPicture::start(&plan);
        Ok(())
    }
    /// The owner's Start (preflight passed): the stack, or with guide
    /// frames on, the sweep before it first; the stack follows that sweep
    /// and the second sweep follows the stack.
    pub(crate) fn start_capture(&mut self, s: &Snapshot) -> anyhow::Result<()> {
        anyhow::ensure!(!self.guide_frames.running(), "Guide frames are being taken");
        anyhow::ensure!(
            !self.proof_picture.running(),
            "A proof picture is being taken"
        );
        // Review of lane g1: the lamp check holds the camera at one RAW a
        // plane until it puts it back, as the proof picture holds f/22.
        anyhow::ensure!(!self.lamp.running(), "The lamp is being checked");
        // Integration (round 2): the stillness probe holds the camera's
        // shutter at its pair until it puts the plan's back.
        anyhow::ensure!(
            !self.still_probe.running(),
            "The stillness probe is running"
        );
        // A cancelled probe's run may still start or end on the host: Start
        // waits for it, and says so.
        anyhow::ensure!(
            self.probe_cancelled.is_none(),
            "Waiting for the cancelled stillness probe's run to stop on the camera host; press Start again in a few seconds"
        );
        // A Start takes the camera as it stands: a shutter a cancelled
        // probe still owed is not put back over it.
        self.probe_put_back = None;
        self.probe_light_owed = false;
        if self.guide_frames_on {
            // V5: the frames at their planes' focus for their aperture.
            let plan = guide_frames::plan(s)?
                .with_focus_offset(&self.focus_offsets, s.host.lens_travel.lens.as_deref());
            self.drop_survey_run();
            self.guide_frames = guide_frames::GuideFrames::start(plan);
        } else {
            self.drop_survey_run();
            self.command(
                s,
                Command::Start {
                    keep_power_on: false,
                },
            );
        }
        Ok(())
    }
    /// The capture's Start for agents (`start_capture`): the owner's Start
    /// with its preflight, guide frames as asked.
    pub fn start_capture_for_agent(
        &mut self,
        guide_frames: bool,
        subject: Option<&str>,
    ) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        if let Some(name) = subject {
            self.type_plan_subject(name);
        }
        let blockers = preflight::start_blockers(&s, self);
        anyhow::ensure!(
            blockers.is_empty(),
            "The capture cannot start: {}",
            blockers
                .iter()
                .map(|b| b.sentence.as_str())
                .collect::<Vec<_>>()
                .join("; ")
        );
        self.guide_frames_on = guide_frames;
        self.start_capture(&s)
    }
    /// Stops waiting for a test shot; a run still being written is not
    /// followed.
    pub fn stop_test_shot(&mut self) {
        if let test_shot::TestShot::Capturing { run, .. } = &self.test_shot {
            self.unfollowed_sequence = self.test_shot.sequence();
            self.unfollowed_asked = Some(run.asked.clone());
            self.unfollowed_run = None;
        }
        self.test_shot.stop();
    }
    /// Stops waiting for the camera to connect. Nothing is sent: the host
    /// keeps its own limit.
    pub fn stop_waiting_for_camera(&mut self) {
        if self.connect_wait.take().is_some() {
            self.connect_note = Some("Stopped waiting for the camera".into());
        }
    }
    /// Ends a running focus-step measurement (P0 item 7).
    pub fn cancel_focus_step(&mut self) {
        self.step_report.cancel();
    }
    /// Ends a running compaction estimate (P0 item 7). The compaction itself
    /// is not offered a cancel: it is safe to interrupt, but it is the
    /// owner's explicit action.
    pub fn cancel_compact_estimate(&mut self) {
        self.compact_estimate.cancel();
    }
    /// Opens a stopped capture from `capture.stopped` in Projects, like any
    /// folder (Studio 2, D13).
    pub fn import_stopped(&mut self, index: usize) -> anyhow::Result<()> {
        let c = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?;
        let s = c.snapshot();
        let run = s
            .stopped
            .get(index)
            .ok_or_else(|| anyhow::anyhow!("Stopped capture unavailable"))?;
        c.handoff(run.folder.clone())
    }
}

/// The host's subject from `strehl survey`'s or `strehl subject`'s outline
/// JSON (rings, reference focus, ppm a focus unit, provenance), when valid.
pub(crate) fn survey_subject(v: &Value) -> Option<strehl_capture::model::Subject> {
    let rings: Vec<Vec<[f32; 2]>> = serde_json::from_value(v["rings"].clone()).ok()?;
    let subject = strehl_capture::model::Subject {
        rings,
        reference_focus: v["reference_focus"]
            .as_f64()
            .map(|f| f.round().clamp(0.0, 65535.0) as u16),
        rate_ppm: v["ppm_per_unit"].as_f64().map(|r| r as f32),
        provenance: json!({"kind":"auto","source":"raw survey","detail":v["provenance"].clone()}),
    };
    subject.validate().ok().map(|()| subject)
}

/// What C2's line estimates the plan's time from: the plan's settle (the
/// default when no plan is loaded), the shots a plane and the shutter now.
pub(crate) fn step_plan_pace(s: &Snapshot) -> step_plan::Pace {
    step_plan::Pace {
        settle_ms: s.host.plan.as_ref().map_or(500, |p| p.settle_ms),
        shots: s.host.shots(),
        shutter_now: s.host.exposure.as_ref().and_then(|e| e.shutter),
    }
}

fn duration(seconds: Option<f64>) -> String {
    let Some(seconds) = seconds.filter(|s| s.is_finite() && *s >= 0.0) else {
        return "—".into();
    };
    let n = seconds.round() as u64;
    format!("{:02}:{:02}:{:02}", n / 3600, n / 60 % 60, n % 60)
}

#[cfg(test)]
#[path = "capture-workspace-tests.rs"]
mod station_tests;

#[cfg(test)]
#[path = "capture-control-harness.rs"]
pub(crate) mod control_harness;

#[cfg(test)]
#[path = "capture-step-offer-tests.rs"]
pub(crate) mod step_offer_tests;

// Review of lane step-offer: the reviewer's tests.
#[cfg(test)]
#[path = "capture-step-offer-review-tests.rs"]
mod step_offer_review_tests;

// Review of lane step-offer, round 2: the reviewer's tests.
#[cfg(test)]
#[path = "capture-step-offer-review2-tests.rs"]
mod step_offer_review2_tests;

// Review of lane step-offer, round 3: the reviewer's tests.
#[cfg(test)]
#[path = "capture-step-offer-review3-tests.rs"]
mod step_offer_review3_tests;

#[cfg(test)]
mod tests {
    #[test]
    fn accepted_marks_update_with_an_unapplied_step_edit() {
        let tmp = tempfile::tempdir().unwrap();
        let mut ui = CaptureWorkspace::new(Some(tmp.path().join("capture.json")));
        let mut plan = Plan {
            start: 39000,
            end: 39001,
            ..Default::default()
        };
        ui.sync_plan(plan.clone(), 1);
        ui.draft.step = 8;
        ui.draft_dirty = true;
        plan.start = 39100;
        plan.end = 39800;
        ui.sync_plan(plan.clone(), 2);
        assert_eq!(
            (
                ui.draft.start,
                ui.draft.end,
                ui.draft.step,
                ui.draft_revision
            ),
            (39100, 39800, 8, 2)
        );
        plan.step = 4;
        ui.sync_plan(plan, 3);
        assert_eq!(
            ui.draft_revision, 2,
            "conflicting settings must still require review"
        );
    }
    use super::*;
    fn ready() -> Snapshot {
        let mut s = Snapshot {
            online: true,
            observed: Some(Instant::now()),
            ..Default::default()
        };
        s.set_state(json!({"phase":"ready","editable":true,"connected":true,"position":30000,"camera_revision":10}));
        s
    }
    /// Changes one field of the host's state, typed reading included.
    fn set(s: &mut Snapshot, key: &str, value: Value) {
        let mut state = s.state.clone();
        state[key] = value;
        s.set_state(state);
    }
    #[test]
    fn scrub_coalesces_intent_and_drops_it_on_failure_or_sequence_start() {
        let temp = tempfile::tempdir().unwrap();
        let mut ui = CaptureWorkspace::new(Some(temp.path().join("config.json")));
        let mut s = ready();
        ui.observe_focus(&s);
        assert_eq!(ui.focus_target, 30000);
        ui.focus_flight = Some((30001, 10, Instant::now()));
        ui.focus_pending = Some(30010); // Newest slider intent replaces intermediate targets.
        set(&mut s, "phase", json!("moving"));
        set(&mut s, "editable", json!(false));
        ui.observe_focus(&s);
        assert_eq!(ui.focus_pending, Some(30010));
        assert!(ui.focus_flight.is_some());
        set(&mut s, "phase", json!("ready"));
        set(&mut s, "editable", json!(true));
        set(&mut s, "camera_revision", json!(11));
        set(&mut s, "position", json!(30001));
        ui.observe_focus(&s);
        assert!(ui.focus_flight.is_none());
        assert_eq!(ui.focus_pending, Some(30010));
        ui.focus_flight = Some((30010, 11, Instant::now()));
        ui.focus_pending = Some(30015);
        s.command_error = Some("Acknowledgement lost".into());
        ui.observe_focus(&s);
        assert!(ui.focus_pending.is_none() && ui.focus_flight.is_none());
        s.command_error = None;
        ui.focus_pending = Some(30020);
        set(&mut s, "phase", json!("capturing"));
        ui.observe_focus(&s);
        assert!(ui.focus_pending.is_none());
    }
}

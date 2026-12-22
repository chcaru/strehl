//! Pre-flight (Studio 2, 7.4): the single source of truth for Start.
//!
//! [`start_blockers`] lists, in the order to resolve them, every reason
//! Start is not available. The Start button is enabled exactly when the list
//! is empty, the first entry is shown beside it, and the pre-flight strip
//! draws all of them as chips. It covers the condition the Start button used
//! before (fresh, editable, both marks, no plan error, no unapplied edits,
//! no focus move, capacity, the receiver or the simulator, no request in
//! flight, no schedule editor open) and adds what the host can now say before
//! Start (H1: the exposure program) and what the desktop itself is doing
//! with the camera (a calibration or a test shot).
use super::CaptureWorkspace;
use super::style::{self, CapturePalette, Mark};
use crate::capture_client::Snapshot;
use eframe::egui;

/// Which condition a [`Blocker`] stands for (stable; tests and the strip
/// key on it).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Check {
    /// The Pi's state is not fresh.
    Offline,
    /// The Pi's state could not be read.
    HostState,
    /// No camera is connected.
    Camera,
    /// The camera needs recovery.
    Failure,
    /// The camera is busy or a sequence runs.
    NotEditable,
    /// The exposure program, ISO or shutter cannot start a stack (H1).
    Exposure,
    StartMark,
    EndMark,
    /// The host rejects the plan.
    Plan,
    /// The marks are not where the subject is: a calibration measured it
    /// elsewhere, or the lens stands far outside them (W2, H9).
    Marks,
    /// Step or settle edits are not applied.
    Edits,
    /// A focus move is pending or in flight.
    Focus,
    /// The PC's disk cannot hold the stack.
    Capacity,
    /// The PC's receiver is not ready.
    Receiver,
    /// A step calibration is using the camera.
    Calibration,
    /// A test shot is using the camera.
    TestShot,
    /// A request is being sent.
    Sending,
    /// The stack's subject is not named or chosen (owner feedback,
    /// 2026-11-22: a capture starts a new subject unless one is chosen).
    Subject,
    /// The schedule editor is open.
    Schedule,
}

/// What resolves a blocker, when one action does.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Fix {
    /// Open the connection settings.
    ConnectionSettings,
    ConnectCamera,
    RecoverCamera,
    MarkStart,
    MarkEnd,
    ApplyEdits,
    StartReceiver,
    /// Stop waiting for the desktop's own camera work.
    StopWaiting,
    /// Put the cursor in the plan's subject field.
    NameSubject,
    /// Mark the range the calibration measured.
    UseMeasuredBounds,
    /// Move the lens to the start mark (through the approach) to look.
    GoToMarks,
    /// Ask the next stack to wait out the warm-up the host offers for a
    /// camera whose time on is a lower bound (`true`), or withdraw the ask.
    WarmUpWait(bool),
    /// Frontier C5: check the lamp (again).
    CheckLamp,
}

/// One reason Start is not available.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Blocker {
    pub check: Check,
    /// A one- or two-word chip label.
    pub chip: &'static str,
    /// What is wrong and what to do, as a sentence.
    pub sentence: String,
    pub fix: Option<Fix>,
}

fn blocker(
    check: Check,
    chip: &'static str,
    sentence: impl Into<String>,
    fix: Option<Fix>,
) -> Blocker {
    Blocker {
        check,
        chip,
        sentence: sentence.into(),
        fix,
    }
}

/// The two ways to make room that exist (C6): both are in the "Captures,
/// storage and connection" window ([`Fix::ConnectionSettings`]).
pub(crate) const DISK_REMEDIES: &str = "Compact older stacks or choose another disk under Captures, storage and connection, or shorten the stack";

/// Why the PC cannot hold the planned stack, if it cannot: the host's own
/// figure for the plan (`storage_required_bytes`: its groups, highlight
/// groups and sentinels at the bound the receiver's size history gives,
/// C6) over the receiver's free space; from an older host, every RAW at the
/// camera's limit. Not judged in the simulator, nor without a ready receiver
/// (that is its own blocker).
pub(crate) fn capacity_error(s: &Snapshot) -> Option<String> {
    let host = &s.host;
    if host.demo || s.receiver["ok"] != true {
        return None;
    }
    let planned = host.planned?;
    let Some(free) = s.receiver["free_bytes"].as_u64() else {
        return Some("Cannot verify free space on the PC capture disk".into());
    };
    let needed = match host.storage_required_bytes {
        Some(needed) => needed,
        None => strehl_capture::capacity::required(
            planned as usize * host.shots() as usize,
            host.raw_max_bytes
                .unwrap_or(strehl_capture::transport::MAX_RAW),
        )
        .ok()?,
    };
    (free < needed).then(|| {
        format!(
            "Stack needs up to {:.2} GB including headroom; only {:.2} GB is free. {DISK_REMEDIES}",
            needed as f64 / 1e9,
            free as f64 / 1e9
        )
    })
}

/// How far outside the marks the lens may stand before Start asks whether
/// the marks are for this staging: the calibration sweep's half-window (W2,
/// H9). On 2026-11-28 the lens stood on the re-staged wing at 58,000 while
/// the host held the previous staging's marks, 32,332 to 33,169; Start was
/// accepted and shot two four-shot planes of blur.
pub(crate) const MARKS_AWAY: u16 = super::sweep::HALF_WINDOW;

/// The marks against where the subject is (W2, H9): a finished calibration
/// that measured the subject in focus somewhere the marks do not reach, or a
/// lens standing far outside them (the plan may be another staging's).
fn marks_blocker(s: &Snapshot, ui: &CaptureWorkspace) -> Option<Blocker> {
    let host = &s.host;
    if !(host.start_set && host.end_set) || host.plan.is_none() {
        return None;
    }
    let (a, b) = host.plan_bounds();
    let (lo, hi) = (a.min(b), a.max(b));
    let units = |v: u16| style::focus_units(v);
    // A finished pass's measured in-focus range, unless the owner marked
    // the range by hand after it (their newer judgement stands).
    if let Some(finished) = ui.pass.finished
        && ui.marked_at.is_none_or(|m| m < finished)
        && let Some(depth) = ui.pass.facts.survey.as_ref().map(|v| &v["depth"])
        && let (Some(f), Some(l)) = (
            depth["in_focus_first"].as_f64(),
            depth["in_focus_last"].as_f64(),
        )
    {
        let (f, l) = (f.min(l), f.max(l));
        let gap = if f64::from(hi) < f {
            f - f64::from(hi)
        } else if f64::from(lo) > l {
            f64::from(lo) - l
        } else {
            0.0
        };
        if gap > 0.0 {
            let (f, l) = (f.round() as u16, l.round() as u16);
            return Some(blocker(
                Check::Marks,
                "Marks",
                format!(
                    "Your marks ({} \u{2013} {}) are {} units from where the calibration found the subject in focus ({} \u{2013} {}): use the measured range",
                    units(lo),
                    units(hi),
                    units(gap.round().min(65535.0) as u16),
                    units(f),
                    units(l)
                ),
                Some(Fix::UseMeasuredBounds),
            ));
        }
    }
    let p = host.position?;
    let away = lo.saturating_sub(p).max(p.saturating_sub(hi));
    (away > MARKS_AWAY).then(|| {
        blocker(
            Check::Marks,
            "Marks",
            format!(
                "The lens is at {}, {} units from your marks ({} \u{2013} {}): they may be for another staging. Go to the marks and look, or calibrate",
                units(p),
                units(away),
                units(lo),
                units(hi)
            ),
            Some(Fix::GoToMarks),
        )
    })
}

/// Every reason Start is not available now, most fundamental first. Empty
/// means Start may be sent.
pub(crate) fn start_blockers(s: &Snapshot, ui: &CaptureWorkspace) -> Vec<Blocker> {
    use Check as C;
    let mut out = Vec::new();
    let host = &s.host;
    if !s.fresh() {
        out.push(blocker(
            C::Offline,
            "Pi offline",
            s.connection_error
                .as_deref()
                .map_or("Connect to the Pi first".to_owned(), |e| {
                    format!("The Pi is not answering: {e}")
                }),
            Some(Fix::ConnectionSettings),
        ));
    }
    if let Some(e) = &s.host_error {
        out.push(blocker(C::HostState, "Host state", e.clone(), None));
    }
    if s.fresh() && s.host_error.is_none() {
        let camera = || {
            blocker(
                C::Camera,
                "Camera",
                "Connect the camera",
                Some(Fix::ConnectCamera),
            )
        };
        // Camera-safe: a failure is said before "Connect the camera" (the
        // first blocker is the one shown): a camera the host switched off
        // after it stopped answering is disconnected, and its words say why.
        let failed = host.failure.is_some();
        if !host.connected && !failed {
            out.push(camera());
        }
        if let Some(failure) = &host.failure {
            out.push(blocker(
                C::Failure,
                "Recover",
                // With the time the camera goes off, where the host says it.
                failure
                    .message
                    .as_ref()
                    .and_then(|_| {
                        super::standing::of(s)
                            .iter()
                            .find(|m| m.kind == super::standing::Kind::Camera)
                            .map(|m| m.line())
                    })
                    .unwrap_or_else(|| "The camera needs recovery".into()),
                Some(Fix::RecoverCamera),
            ));
        } else if host.connected && !host.editable {
            out.push(blocker(
                C::NotEditable,
                "Busy",
                if host.phase.active() {
                    "A sequence is running".to_owned()
                } else {
                    format!("Wait for the camera ({})", host.phase.as_str())
                },
                None,
            ));
        } else if ui.guide_frames.running() {
            out.push(blocker(
                C::NotEditable,
                "Busy",
                "Guide frames are being taken; the stack follows them",
                None,
            ));
        }
        if !host.connected && failed {
            out.push(camera());
        }
        if host.connected
            && let Some(problem) = host.exposure_problem()
        {
            out.push(blocker(C::Exposure, "Exposure", problem, None));
        }
        if !host.start_set {
            out.push(blocker(
                C::StartMark,
                "Start mark",
                "Mark the start of the focus range",
                Some(Fix::MarkStart),
            ));
        }
        if !host.end_set {
            out.push(blocker(
                C::EndMark,
                "End mark",
                "Mark the end of the focus range",
                Some(Fix::MarkEnd),
            ));
        }
        if let Some(e) = &host.plan_error {
            out.push(blocker(C::Plan, "Plan", e.clone(), None));
        }
        if let Some(b) = marks_blocker(s, ui) {
            out.push(b);
        }
    }
    if ui.draft_dirty {
        out.push(blocker(
            C::Edits,
            "Edits",
            "Apply or discard the step and settle edits",
            Some(Fix::ApplyEdits),
        ));
    }
    if ui.focus_pending.is_some() || ui.focus_flight.is_some() {
        out.push(blocker(
            C::Focus,
            "Focus moving",
            "Wait for the focus move to finish",
            None,
        ));
    }
    if let Some(e) = capacity_error(s) {
        out.push(blocker(
            C::Capacity,
            "Disk",
            e,
            Some(Fix::ConnectionSettings),
        ));
    }
    if s.receiver["ok"] != true && !host.demo {
        out.push(blocker(
            C::Receiver,
            "Receiver",
            "Start the receiver on this PC",
            Some(Fix::StartReceiver),
        ));
    }
    // U2: the one-button pass and its proof plane use the camera too (the
    // pass drives the lens between its survey's runs, when the step
    // calibration's own state is idle).
    if ui.calibration.running() || ui.pass.running() {
        out.push(blocker(
            C::Calibration,
            "Calibrating",
            "A calibration is using the camera",
            Some(Fix::StopWaiting),
        ));
    } else if ui.proof.running() {
        out.push(blocker(
            C::Calibration,
            "Proof",
            "The proof plane is using the camera",
            None,
        ));
    }
    if ui.test_shot.running() {
        out.push(blocker(
            C::TestShot,
            "Test shot",
            "A test shot is using the camera",
            Some(Fix::StopWaiting),
        ));
    }
    if s.pending {
        out.push(blocker(
            C::Sending,
            "Sending",
            "Wait for the previous request",
            None,
        ));
    }
    if let Some(subject) = super::subject::blocker(&ui.plan_destination()) {
        out.push(subject);
    }
    if ui.schedule_ui.editing() {
        out.push(blocker(
            C::Schedule,
            "Schedule",
            "Finish or close the schedule editor",
            None,
        ));
    }
    out
}

/// Whether a stack may be scheduled: every Start condition but the open
/// schedule editor, which is where scheduling happens.
pub(crate) fn can_schedule(blockers: &[Blocker]) -> bool {
    blockers.iter().all(|b| b.check == Check::Schedule)
}

/// One chip of the pre-flight strip.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct StripChip {
    pub label: &'static str,
    pub mark: Mark,
    /// What is wrong, for an unmet chip.
    pub sentence: Option<String>,
    pub fix: Option<Fix>,
}

/// The strip's groups, in the mockup's order, and the checks each covers.
const GROUPS: &[(&str, &[Check])] = &[
    (
        "Rig",
        &[
            Check::Offline,
            Check::HostState,
            Check::Camera,
            Check::Failure,
            Check::NotEditable,
            Check::Calibration,
            Check::TestShot,
            Check::Sending,
        ],
    ),
    ("Exposure", &[Check::Exposure]),
    (
        "Bounds",
        &[Check::StartMark, Check::EndMark, Check::Plan, Check::Marks],
    ),
    ("Step", &[Check::Edits, Check::Focus]),
    ("Disk", &[Check::Capacity]),
    ("Receiver", &[Check::Receiver]),
    ("Subject", &[Check::Subject]),
    ("Schedule", &[Check::Schedule]),
];

/// The strip's chips from the blockers: one per group, unmet (with the
/// group's first sentence and fix) or met. The light is shown when the Pi
/// has studio outlets; it never blocks Start (managed power warms it). The
/// schedule chip appears only while its editor is open.
pub(crate) fn strip_chips(s: &Snapshot, blockers: &[Blocker]) -> Vec<StripChip> {
    let fresh = s.fresh() && s.host_error.is_none();
    let mut chips = Vec::new();
    for (label, checks) in GROUPS {
        let first = blockers.iter().find(|b| checks.contains(&b.check));
        if *label == "Schedule" && first.is_none() {
            continue;
        }
        let chip = match first {
            Some(b) => StripChip {
                label,
                mark: if matches!(b.check, Check::Failure | Check::HostState) {
                    Mark::Bad
                } else {
                    Mark::Warn
                },
                sentence: Some(b.sentence.clone()),
                fix: b.fix,
            },
            None => StripChip {
                label,
                mark: if fresh || *label == "Step" || *label == "Subject" {
                    Mark::Ok
                } else {
                    Mark::Idle
                },
                sentence: None,
                fix: None,
            },
        };
        chips.push(chip);
        if *label == "Rig"
            && let Some(power) = &s.host.power
        {
            let warm = power.light.on == Some(true) && power.light.watts.is_some_and(|w| w > 0.0);
            chips.push(StripChip {
                label: if warm { "Light warm" } else { "Light off" },
                mark: if warm { Mark::Ok } else { Mark::Idle },
                sentence: (!warm).then(|| {
                    if power.manage_stack {
                        "The light is switched on and warmed at the start".to_owned()
                    } else {
                        "The light is off".to_owned()
                    }
                }),
                fix: None,
            });
        }
        if *label == "Rig"
            && let Some(chip) = camera_chip(s)
        {
            chips.push(chip);
        }
    }
    chips
}

/// Survey 2026-12-05 B1: the picture walks while the camera warms. The
/// host's own law and warm-up rule where it reports them (C1), else the
/// camera plug's time on against [`CAMERA_WARM_MINUTES`]; nothing when
/// neither says the camera is on.
///
/// [`CAMERA_WARM_MINUTES`]: crate::capture_client::host::CAMERA_WARM_MINUTES
pub(crate) fn camera_chip(s: &Snapshot) -> Option<StripChip> {
    use crate::capture_client::host;
    let chip = |warm: bool, sentence: String| StripChip {
        label: if warm {
            "Camera warm"
        } else {
            "Camera warming"
        },
        mark: if warm { Mark::Ok } else { Mark::Warn },
        sentence: Some(sentence),
        fix: None,
    };
    let settings = s.host.program.as_ref().and_then(|p| p.settings.as_ref());
    if let Some(w) = &s.host.camera_warmth
        && let Some((line, warm)) = host::warmth_words(w, settings)
    {
        // Review 2026-12-07 section 5: a lower-bound age offers the warm-up;
        // the chip takes the offer ("Wait") or withdraws it.
        let offer = host::warm_up_offer(w, settings).filter(|_| s.host.capabilities.warm_up_wait);
        return Some(match offer {
            Some(asked) => StripChip {
                label: if asked {
                    "Camera warming"
                } else {
                    "Camera warm?"
                },
                fix: Some(Fix::WarmUpWait(!asked)),
                ..chip(warm, line)
            },
            None => chip(warm, line),
        });
    }
    let power = s.host.power.as_ref()?;
    let (age, warm) = host::camera_age(&power.camera)?;
    Some(chip(
        warm,
        if warm {
            format!("Camera {age}")
        } else {
            format!(
                "Camera {age}: on this rig the picture walks about 1 px a minute \
                 at switch-on and settles by about {} min",
                host::CAMERA_WARM_MINUTES
            )
        },
    ))
}

/// One row of the pre-flight strip (`.cstrip`).
pub(crate) const STRIP_ROW: f32 = 36.0;
/// The space between chips.
const CHIP_GAP: f32 = 14.0;
/// The least space between the last chip and the summary or blocker.
const TAIL_GAP: f32 = 20.0;
/// The narrowest a blocker's sentence is cut to before it takes a row of
/// its own.
const BLOCKER_MIN: f32 = 200.0;
/// The strip's inner margin at each side.
const STRIP_MARGIN: f32 = 14.0;

/// Where the strip's pieces go at a width: the chips (by index) row by row,
/// and the row whose right end holds the summary or the first blocker.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct StripLayout {
    pub rows: Vec<Vec<usize>>,
    pub tail_row: usize,
}

impl StripLayout {
    /// The strip's height: a ruled row of [`STRIP_ROW`] each.
    pub fn height(&self) -> f32 {
        self.rows.len() as f32 * STRIP_ROW
    }
}

/// Lays the strip out in `avail` px (integration, round 2: at narrow widths
/// the strip wraps onto another ruled row instead of running off its
/// panel). "Pre-flight" (`label` px) then the chips (`chips` px each),
/// 14 px apart; a chip that does not fit starts a row, aligned under the
/// first chip. The summary or blocker (`tail` px, which may be cut to
/// `tail_min`) goes at the right of the last row when that much is left
/// there, else on a row of its own. One row when everything fits, as
/// before.
pub(crate) fn strip_layout(
    label: f32,
    chips: &[f32],
    tail: f32,
    tail_min: f32,
    avail: f32,
) -> StripLayout {
    let indent = label + CHIP_GAP;
    let mut rows: Vec<Vec<usize>> = vec![Vec::new()];
    // Where the next chip would start on the current row.
    let mut x = indent;
    for (i, &w) in chips.iter().enumerate() {
        if rows.last().is_some_and(|r| !r.is_empty()) && x + w > avail {
            rows.push(Vec::new());
            x = indent;
        }
        if let Some(row) = rows.last_mut() {
            row.push(i);
        }
        x += w + CHIP_GAP;
    }
    let room = avail - (x - CHIP_GAP) - TAIL_GAP;
    let need = tail.min(tail_min);
    if need > 0.0 && room < need {
        rows.push(Vec::new());
    }
    let tail_row = rows.len() - 1;
    StripLayout { rows, tail_row }
}

/// Measures the strip's pieces as [`strip_ui`] draws them and lays them
/// out in `width` (the strip's whole width).
pub(crate) fn strip_layout_for(
    ui: &egui::Ui,
    chips: &[StripChip],
    blockers: &[Blocker],
    summary: &str,
    width: f32,
    palette: &CapturePalette,
) -> StripLayout {
    let size = |job: egui::text::LayoutJob| ui.painter().layout_job(job).size().x;
    let label = size(style::caps_job("Pre-flight", 10.5, palette.ink3));
    let chip = |t: &str| size(style::job(t, 12.0, palette.ink, 0.0)) + 13.0;
    let widths: Vec<f32> = chips.iter().map(|c| chip(c.label)).collect();
    let (tail, tail_min) = match blockers.first() {
        None if summary.is_empty() => {
            let w = chip("Ready");
            (w, w)
        }
        None => {
            let w = size(style::job(summary, 12.5, palette.ink2, 0.0)) + 10.0 + chip("Ready");
            (w, w)
        }
        Some(b) => {
            let w = chip(&b.sentence);
            (w, w.min(BLOCKER_MIN))
        }
    };
    strip_layout(label, &widths, tail, tail_min, width - 2.0 * STRIP_MARGIN)
}

/// The strip's height at `width`: one ruled row, or more where the chips
/// and the summary do not fit in one.
pub(crate) fn strip_height(
    ui: &egui::Ui,
    chips: &[StripChip],
    blockers: &[Blocker],
    summary: &str,
    width: f32,
    palette: &CapturePalette,
) -> f32 {
    strip_layout_for(ui, chips, blockers, summary, width, palette).height()
}

/// Draws the pre-flight strip (`.cstrip`, 36 px a row): the chips, and at
/// the right "Ready" with the plan's `summary`, or the first blocker. At a
/// width they do not fit in, the chips wrap onto further ruled rows
/// ([`strip_layout`]); the caller gives the strip [`strip_height`]. Returns
/// the fix of an unmet chip that was clicked.
pub(crate) fn strip_ui(
    ui: &mut egui::Ui,
    chips: &[StripChip],
    blockers: &[Blocker],
    summary: &str,
    palette: &CapturePalette,
) -> Option<Fix> {
    let rect = ui.max_rect();
    let layout = strip_layout_for(ui, chips, blockers, summary, rect.width(), palette);
    ui.painter().rect_filled(rect, 0.0, palette.panel);
    style::hairline(
        ui.painter(),
        rect.left_bottom() - egui::vec2(0.0, 0.5),
        rect.right_bottom() - egui::vec2(0.0, 0.5),
        palette.line,
    );
    let label_w = ui
        .painter()
        .layout_job(style::caps_job("Pre-flight", 10.5, palette.ink3))
        .size()
        .x;
    let mut fix = None;
    for (r, row) in layout.rows.iter().enumerate() {
        let top = rect.top() + r as f32 * STRIP_ROW;
        let row_rect = egui::Rect::from_min_max(
            egui::pos2(rect.left(), top),
            egui::pos2(rect.right(), top + STRIP_ROW),
        );
        if r > 0 {
            // Ruled rows: a hairline between each, as under the strip.
            style::hairline(
                ui.painter(),
                row_rect.left_top() + egui::vec2(0.0, 0.5),
                row_rect.right_top() + egui::vec2(0.0, 0.5),
                palette.line,
            );
        }
        ui.scope_builder(
            egui::UiBuilder::new()
                .max_rect(row_rect.shrink2(egui::vec2(STRIP_MARGIN, 0.0)))
                .layout(egui::Layout::left_to_right(egui::Align::Center)),
            |ui| {
                ui.spacing_mut().item_spacing.x = CHIP_GAP;
                if r == 0 {
                    style::caps(ui, "Pre-flight", palette);
                } else {
                    // Under the first chip: the label's column and the gap
                    // after it stay empty (`add_space` adds no item spacing).
                    ui.add_space(label_w + CHIP_GAP);
                }
                for &i in row {
                    let chip = &chips[i];
                    let color = if chip.sentence.is_some() && chip.mark != Mark::Idle {
                        palette.ink
                    } else {
                        palette.ink2
                    };
                    let r = style::chip(ui, chip.mark, chip.label, color, palette);
                    let r = match &chip.sentence {
                        Some(sentence) => r.on_hover_text(sentence),
                        None => r,
                    };
                    if r.clicked() && chip.fix.is_some() {
                        fix = chip.fix;
                    }
                }
                if r != layout.tail_row {
                    return;
                }
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    ui.spacing_mut().item_spacing.x = 10.0;
                    match blockers.first() {
                        None => {
                            style::text(ui, summary, 12.5, palette.ink2);
                            style::chip(ui, Mark::Ok, "Ready", palette.ink, palette);
                        }
                        Some(b) => {
                            // Within the space the chips leave (it ran over
                            // them), the whole sentence on hover.
                            let shown = fit_words(ui, &b.sentence, ui.available_width());
                            let r = style::chip(ui, Mark::Warn, &shown, palette.ink, palette);
                            let r = if shown == b.sentence {
                                r
                            } else {
                                r.on_hover_text(&b.sentence)
                            };
                            if r.clicked() && b.fix.is_some() {
                                fix = b.fix;
                            }
                        }
                    }
                });
            },
        );
    }
    fix
}

/// `text` as a strip chip no wider than `width`: whole words, then "…".
pub(crate) fn fit_words(ui: &egui::Ui, text: &str, width: f32) -> String {
    let wide = |t: &str| {
        ui.painter()
            .layout_job(style::job(t, 12.0, egui::Color32::WHITE, 0.0))
            .size()
            .x
            + 13.0
    };
    if wide(text) <= width {
        return text.to_owned();
    }
    let words: Vec<&str> = text.split(' ').collect();
    (1..words.len())
        .rev()
        .map(|n| {
            format!(
                "{}…",
                words[..n].join(" ").trim_end_matches([',', ';', ':', '.'])
            )
        })
        .find(|t| wide(t) <= width)
        .unwrap_or_else(|| "…".to_owned())
}

#[cfg(test)]
#[path = "capture-preflight-tests.rs"]
mod tests;

use super::super::{test_shot::TestShot, tools::Calibration};
use super::*;
use serde_json::{Value, json};
use std::time::{Duration, Instant};

/// A connected, marked, idle camera with a ready receiver and room to spare.
fn ready_state() -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"demo":false,"position":30000,
        "plan":{"start":30000,"end":30090,"step":10,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":10,"plan_error":null,"shots_per_plane":1,
        "raw_max_bytes":80000000,
        "exposure":{"iso":100,"shutter":65546,"mode":"M","problem":null,"writable":true},
        "capabilities":{"test_shot":true,"exposure_check":true}})
}

fn snapshot(state: Value) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
        ..Default::default()
    };
    s.set_state(state);
    s
}

fn checks(s: &Snapshot, ui: &CaptureWorkspace) -> Vec<Check> {
    start_blockers(s, ui).into_iter().map(|b| b.check).collect()
}

/// A workspace whose plan names a new subject (`unnamed()` names none).
fn workspace() -> (tempfile::TempDir, CaptureWorkspace) {
    let (dir, mut ui) = unnamed();
    ui.station.plan.subject = "Harvestman".into();
    (dir, ui)
}
fn unnamed() -> (tempfile::TempDir, CaptureWorkspace) {
    let dir = tempfile::tempdir().unwrap();
    let ui = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    (dir, ui)
}

#[test]
fn a_ready_rig_has_no_blockers() {
    let (_dir, ui) = workspace();
    let s = snapshot(ready_state());
    assert_eq!(start_blockers(&s, &ui), vec![]);
    assert!(can_schedule(&[]));
}

/// Each host condition, alone, is the one blocker named, with its chip,
/// sentence and fix.
#[test]
fn each_host_condition_blocks_start_on_its_own() {
    let (_dir, ui) = workspace();
    let cases: Vec<(&str, Value, Check, Option<Fix>)> = vec![
        (
            "connected",
            json!(false),
            Check::Camera,
            Some(Fix::ConnectCamera),
        ),
        ("editable", json!(false), Check::NotEditable, None),
        (
            "failure",
            json!({"message":"Lost the camera","exposure_uncertain":false,"can_reconnect":true}),
            Check::Failure,
            Some(Fix::RecoverCamera),
        ),
        (
            "start_set",
            json!(false),
            Check::StartMark,
            Some(Fix::MarkStart),
        ),
        ("end_set", json!(false), Check::EndMark, Some(Fix::MarkEnd)),
        (
            "plan_error",
            json!("Shorten Approach; the first position is too close to the lens limit"),
            Check::Plan,
            None,
        ),
    ];
    for (key, value, check, fix) in cases {
        let mut state = ready_state();
        state[key] = value;
        if key == "connected" {
            state["editable"] = json!(false);
        }
        if key == "failure" {
            state["editable"] = json!(false);
            state["phase"] = json!("fault");
        }
        let s = snapshot(state);
        let blockers = start_blockers(&s, &ui);
        assert_eq!(blockers.len(), 1, "{key}: {blockers:?}");
        assert_eq!((blockers[0].check, blockers[0].fix), (check, fix), "{key}");
        assert!(!blockers[0].chip.is_empty() && !blockers[0].sentence.is_empty());
    }
    let mut state = ready_state();
    state["failure"] = json!({"message":"Lost the camera"});
    state["editable"] = json!(false);
    assert_eq!(
        start_blockers(&snapshot(state), &ui)[0].sentence,
        "Lost the camera"
    );
    let mut state = ready_state();
    state["editable"] = json!(false);
    state["phase"] = json!("capturing");
    assert_eq!(
        start_blockers(&snapshot(state), &ui)[0].sentence,
        "A sequence is running"
    );
}

/// H1: the host's exposure problem is a blocker before Start, with the
/// host's own sentence; an older host (no `problem`) is not blocked by it.
#[test]
fn the_exposure_problem_blocks_before_start() {
    let (_dir, ui) = workspace();
    let mut state = ready_state();
    state["exposure"]["mode"] = json!("A");
    state["exposure"]["problem"] =
        json!("Set the camera to M (manual exposure) before starting a stack");
    let blockers = start_blockers(&snapshot(state.clone()), &ui);
    assert_eq!(blockers.len(), 1);
    assert_eq!(blockers[0].check, Check::Exposure);
    assert_eq!(
        blockers[0].sentence,
        "Set the camera to M (manual exposure) before starting a stack"
    );
    state["exposure"] = json!({"iso":100,"shutter":65546});
    assert!(start_blockers(&snapshot(state), &ui).is_empty());
}

#[test]
fn an_offline_or_unreadable_host_blocks_first() {
    let (_dir, ui) = workspace();
    let mut s = snapshot(ready_state());
    s.observed = None;
    s.connection_error = Some("timed out".into());
    let blockers = start_blockers(&s, &ui);
    assert_eq!(blockers[0].check, Check::Offline);
    assert_eq!(blockers[0].fix, Some(Fix::ConnectionSettings));
    assert!(blockers[0].sentence.contains("timed out"));
    assert!(
        !blockers.iter().any(|b| b.check == Check::StartMark),
        "stale host fields are not judged"
    );
    let mut state = ready_state();
    state["editable"] = json!("yes");
    let s = snapshot(state);
    assert_eq!(checks(&s, &ui), [Check::HostState]);
}

/// C6: the Disk check holds the host's own figure for the plan (its
/// receiver's history at the plan's ISO) against the free space, not every
/// RAW at the camera's limit; a plan that does not fit names both remedies
/// and opens the window that has them. An older host is judged as before.
#[test]
fn the_disk_check_uses_the_hosts_figure_and_offers_the_remedies() {
    let (_dir, ui) = workspace();
    // 121 four-shot planes at the A7CR's 160 MiB limit: 81.8 GB; 59 GB free.
    let mut state = ready_state();
    state["planned"] = json!(121);
    state["shots_per_plane"] = json!(4);
    state["raw_max_bytes"] = json!(167_772_160u64);
    let free = json!({"ok":true,"free_bytes":59_000_000_000u64});
    let mut old_host = snapshot(state.clone());
    old_host.receiver = free.clone();
    assert_eq!(checks(&old_host, &ui), [Check::Capacity]);
    // The host counts 61 MB a RAW from its ISO 100 history: 30 GB.
    state["storage_required_bytes"] = json!(30_049_000_000u64);
    state["storage_frame_bytes"] = json!(60_950_000u64);
    state["storage_frame_basis"] = json!("iso_history");
    let mut s = snapshot(state.clone());
    s.receiver = free.clone();
    assert!(checks(&s, &ui).is_empty());
    let rows = crate::capture_workspace::plan::step_rows(&s, 10, 500, &Value::Null);
    let (_, disk) = crate::capture_workspace::plan::footer_lines(&s, &rows);
    assert_eq!(disk, "59 GB free · needs up to 30.0 GB · 61 MB a RAW");
    // The footer's own disk row says the same when it fits.
    let row = crate::capture_workspace::plan::footer_disk(&s, &rows).unwrap();
    assert_eq!(row.line, disk);
    assert!(row.refused.is_none());
    // Less free than the host's figure: refused, with both remedies.
    s.receiver = json!({"ok":true,"free_bytes":20_000_000_000u64});
    // The footer: "does not fit" on the disk row, the remedies on the next.
    let row = crate::capture_workspace::plan::footer_disk(&s, &rows).unwrap();
    assert_eq!(row.line, "20 GB free · needs up to 30.0 GB · does not fit");
    assert!(
        row.refused
            .as_deref()
            .unwrap()
            .contains("Compact older stacks")
    );
    assert_eq!(
        crate::capture_workspace::plan::DISK_REMEDIES_ROW.join(" or "),
        "Compact older stacks or choose another disk"
    );
    let blockers = start_blockers(&s, &ui);
    assert_eq!(blockers.len(), 1);
    assert_eq!(blockers[0].check, Check::Capacity);
    assert_eq!(blockers[0].fix, Some(Fix::ConnectionSettings));
    assert!(
        blockers[0]
            .sentence
            .starts_with("Stack needs up to 30.05 GB including headroom; only 20.00 GB is free. Compact older stacks or choose another disk"),
        "{}",
        blockers[0].sentence
    );
}

#[test]
fn the_pc_side_conditions_block_start() {
    let (_dir, ui) = workspace();
    let mut s = snapshot(ready_state());
    s.receiver = json!({"ok":true,"free_bytes":1_000_000u64});
    assert_eq!(checks(&s, &ui), [Check::Capacity]);
    s.receiver = json!({"ok":false});
    assert_eq!(
        checks(&s, &ui),
        [Check::Receiver],
        "free space unknown: the receiver says why"
    );
    assert_eq!(start_blockers(&s, &ui)[0].fix, Some(Fix::StartReceiver));
    // The simulator needs neither.
    let mut state = ready_state();
    state["demo"] = json!(true);
    let mut demo = snapshot(state);
    demo.receiver = Value::Null;
    assert!(checks(&demo, &ui).is_empty());
    let mut s = snapshot(ready_state());
    s.pending = true;
    assert_eq!(checks(&s, &ui), [Check::Sending]);
}

/// The desktop's own state: unapplied edits, a focus move, a calibration or
/// a test shot, and the schedule editor, which still lets a stack be
/// scheduled.
#[test]
fn the_desktops_own_work_blocks_start() {
    let s = snapshot(ready_state());
    let (_dir, mut ui) = workspace();
    ui.draft_dirty = true;
    assert_eq!(checks(&s, &ui), [Check::Edits]);
    assert_eq!(start_blockers(&s, &ui)[0].fix, Some(Fix::ApplyEdits));
    let (_dir, mut ui) = workspace();
    ui.focus_pending = Some(30010);
    assert_eq!(checks(&s, &ui), [Check::Focus]);
    let (_dir, mut ui) = workspace();
    ui.focus_flight = Some((30010, 4, Instant::now()));
    assert_eq!(checks(&s, &ui), [Check::Focus]);
    let (_dir, mut ui) = workspace();
    ui.calibration = Calibration::Switching {
        restore_four: false,
        positions: vec![30000],
        round: 0,
        arm: false,
        deadline: Instant::now() + Duration::from_secs(45),
        shutters: None,
    };
    assert_eq!(checks(&s, &ui), [Check::Calibration]);
    let (_dir, mut ui) = workspace();
    ui.test_shot = TestShot::Capturing {
        run: crate::capture_workspace::own_run::OwnRun::at(
            3,
            crate::capture_workspace::own_run::Asked::new(
                crate::capture_workspace::own_run::TEST,
                Some(vec![30000]),
                None,
            ),
        ),
        deadline: Instant::now() + Duration::from_secs(60),
    };
    assert_eq!(checks(&s, &ui), [Check::TestShot]);
    let (_dir, mut ui) = workspace();
    ui.schedule_ui.open(&s);
    let blockers = start_blockers(&s, &ui);
    assert_eq!(blockers.len(), 1);
    assert_eq!(blockers[0].check, Check::Schedule);
    assert!(
        can_schedule(&blockers),
        "the editor is where scheduling happens"
    );
    ui.draft_dirty = true;
    assert!(!can_schedule(&start_blockers(&s, &ui)));
}

/// U2: the one-button pass and its proof plane use the camera between the
/// step calibration's runs; Start waits for them too.
#[test]
fn the_calibration_pass_and_its_proof_block_start() {
    let s = snapshot(ready_state());
    let (_dir, mut ui) = workspace();
    ui.pass.stage = super::super::measure::Stage::Light { sent: false };
    assert_eq!(checks(&s, &ui), [Check::Calibration]);
    assert_eq!(start_blockers(&s, &ui)[0].fix, Some(Fix::StopWaiting));
    let (_dir, mut ui) = workspace();
    ui.proof = super::super::measure::Proof::Base {
        run: super::super::own_run::OwnRun::at(
            3,
            super::super::own_run::Asked::new(super::super::own_run::TEST, None, None),
        ),
        since: Instant::now(),
    };
    assert_eq!(checks(&s, &ui), [Check::Calibration]);
}

/// W2/H9: marks the lens stands far outside (another staging's plan, as on
/// 2026-11-28: lens on the wing at 58,000, marks at 32,332 to 33,169) block
/// Start with a way to go and look; a lens near them does not.
#[test]
fn marks_far_from_the_lens_block_start() {
    let (_dir, ui) = workspace();
    let mut state = ready_state();
    state["plan"]["start"] = json!(32_332);
    state["plan"]["end"] = json!(33_169);
    state["position"] = json!(58_000);
    let blockers = start_blockers(&snapshot(state.clone()), &ui);
    assert_eq!(blockers.len(), 1, "{blockers:?}");
    assert_eq!(
        (blockers[0].check, blockers[0].fix),
        (Check::Marks, Some(Fix::GoToMarks))
    );
    assert!(
        blockers[0].sentence.contains("24,831"),
        "{}",
        blockers[0].sentence
    );
    // Inside the sweep's half-window of the marks: a look around them.
    state["position"] = json!(33_169 + MARKS_AWAY);
    assert!(start_blockers(&snapshot(state.clone()), &ui).is_empty());
    state["position"] = json!(32_332 - MARKS_AWAY - 1);
    assert_eq!(checks(&snapshot(state), &ui), [Check::Marks]);
}

/// W2: a finished calibration that found the subject in focus where the
/// marks do not reach blocks Start and offers the measured range, unless
/// the owner marked by hand after it.
#[test]
fn marks_outside_the_measured_range_block_start() {
    let (_dir, mut ui) = workspace();
    let mut state = ready_state();
    state["plan"]["start"] = json!(56_870);
    state["plan"]["end"] = json!(56_880);
    state["position"] = json!(56_875);
    let s = snapshot(state);
    ui.pass.facts.survey =
        Some(json!({"depth":{"in_focus_first":56_891.0,"in_focus_last":59_861.0}}));
    assert!(start_blockers(&s, &ui).is_empty(), "not finished yet");
    ui.pass.finished = Some(std::time::SystemTime::now());
    let blockers = start_blockers(&s, &ui);
    assert_eq!(
        (blockers[0].check, blockers[0].fix),
        (Check::Marks, Some(Fix::UseMeasuredBounds)),
        "{blockers:?}"
    );
    assert!(
        blockers[0].sentence.contains("11 units"),
        "{}",
        blockers[0].sentence
    );
    // Overlapping the range: the marks may leave part of it out (the Depth
    // line says so), but they are on the subject.
    let mut state = ready_state();
    state["plan"]["start"] = json!(56_870);
    state["plan"]["end"] = json!(57_000);
    state["position"] = json!(56_900);
    assert!(start_blockers(&snapshot(state), &ui).is_empty());
    // Marked by hand after the calibration: the owner's judgement stands.
    ui.marked_at = Some(std::time::SystemTime::now() + Duration::from_secs(1));
    assert!(start_blockers(&s, &ui).is_empty());
}

/// The list keeps the order to resolve them in: the camera before its marks,
/// the marks before the PC.
#[test]
fn blockers_come_in_the_order_to_resolve_them() {
    let (_dir, mut ui) = workspace();
    ui.draft_dirty = true;
    let mut state = ready_state();
    state["connected"] = json!(false);
    state["editable"] = json!(false);
    state["start_set"] = json!(false);
    let mut s = snapshot(state);
    s.receiver = json!({"ok":false});
    assert_eq!(
        checks(&s, &ui),
        [
            Check::Camera,
            Check::StartMark,
            Check::Edits,
            Check::Receiver
        ]
    );
}

/// Camera-safe: a camera the host switched off after it stopped answering
/// is disconnected with a failure; the failure's words are the first
/// blocker (the one the strip and the Rig step show), with Recover, and
/// "Connect the camera" follows. Without a failure the order is as before.
#[test]
fn a_failure_is_said_before_connect_the_camera() {
    let (_dir, ui) = workspace();
    let words = "The camera is not answering, so Strehl switched its power off. \
                 Reconnect to switch it on and connect afresh. USB write failed: -7, 0 bytes";
    let mut state = ready_state();
    state["connected"] = json!(false);
    state["editable"] = json!(false);
    state["phase"] = json!("disconnected");
    state["failure"] = json!({"message":words,"exposure_uncertain":true,"can_reconnect":true,
        "not_answering":"power_cut"});
    let blockers = start_blockers(&snapshot(state), &ui);
    assert_eq!(
        blockers.iter().map(|b| b.check).collect::<Vec<_>>(),
        [Check::Failure, Check::Camera]
    );
    assert_eq!(blockers[0].sentence, words);
    assert_eq!(blockers[0].fix, Some(Fix::RecoverCamera));
}

/// Owner feedback, 2026-11-22: with nothing named, the subject is the one
/// blocker, the strip's Subject chip says so and its fix puts the cursor in
/// the field; named, the chip is met.
#[test]
fn an_unnamed_subject_blocks_start_and_its_chip_says_so() {
    let (_dir, mut ui) = unnamed();
    let s = snapshot(ready_state());
    assert_eq!(checks(&s, &ui), vec![Check::Subject]);
    let blockers = start_blockers(&s, &ui);
    assert_eq!(blockers[0].fix, Some(Fix::NameSubject));
    let chips = strip_chips(&s, &blockers);
    let chip = chips.iter().find(|c| c.label == "Subject").unwrap();
    assert_eq!(chip.mark, Mark::Warn);
    assert_eq!(chip.fix, Some(Fix::NameSubject));
    ui.station.plan.subject = "Harvestman".into();
    let chips = strip_chips(&s, &start_blockers(&s, &ui));
    let chip = chips.iter().find(|c| c.label == "Subject").unwrap();
    assert_eq!((chip.mark, chip.sentence.as_ref()), (Mark::Ok, None));
}

/// Review 2026-12-07 section 5: the camera's time on is a lower bound (no
/// plug, counted from the connect), so the host offers the warm-up rather
/// than imposing it. The camera chip says so and its click asks for the
/// wait; asked, the click withdraws it. Neither blocks Start. A host without
/// the command offers no click.
#[test]
fn a_lower_bound_age_offers_the_warm_up_on_the_camera_chip() {
    let state = |asked: bool, capable: bool| {
        let mut v = ready_state();
        v["capabilities"]["warm_up_wait"] = json!(capable);
        v["program"] = json!({"settings":strehl_capture::program::ProgramSettings::default(),
            "warm_up_wait_s": if asked { 764.0 } else { 0.0 }});
        v["camera_warmth"] = json!({"age_s":60.0,"known":false,"source":"connected",
            "rate_px_min":1.34,"wait_s":if asked { 764.0 } else { 0.0 },
            "offered_wait_s":764.0,"wait_requested":asked});
        snapshot(v)
    };
    let (_dir, ui) = workspace();
    for (asked, label, fix) in [
        (false, "Camera warm?", Fix::WarmUpWait(true)),
        (true, "Camera warming", Fix::WarmUpWait(false)),
    ] {
        let s = state(asked, true);
        let blockers = start_blockers(&s, &ui);
        assert!(blockers.is_empty(), "{blockers:?}");
        let chip = camera_chip(&s).unwrap();
        assert_eq!(
            (chip.label, chip.mark, chip.fix),
            (label, Mark::Warn, Some(fix))
        );
        assert!(chip.sentence.unwrap().contains("click to"));
    }
    assert_eq!(camera_chip(&state(false, false)).unwrap().fix, None);
}

/// Rig, 2026-12-07: with every chip shown (the camera warming among them)
/// a long first blocker ran over the last chips at 1440 px. It is cut to
/// whole words within the space they leave, the whole sentence on hover.
#[test]
fn a_long_blocker_keeps_off_the_chips() {
    let labels = [
        "Rig",
        "Light warm",
        "Camera warming",
        "Exposure",
        "Bounds",
        "Step",
        "Disk",
        "Receiver",
        "Subject",
    ];
    let chips: Vec<StripChip> = labels
        .iter()
        .map(|&label| StripChip {
            label,
            mark: Mark::Ok,
            sentence: None,
            fix: None,
        })
        .collect();
    let sentence = "Name the new subject this stack starts, or choose an existing one";
    let blockers = [blocker(Check::Plan, "Subject", sentence, None)];
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let draw = |width: f32| {
        let out = ctx.run(
            egui::RawInput {
                screen_rect: Some(egui::Rect::from_min_size(
                    egui::Pos2::ZERO,
                    egui::vec2(width, 36.0),
                )),
                ..Default::default()
            },
            |ctx| {
                egui::CentralPanel::default()
                    .frame(egui::Frame::NONE)
                    .show(ctx, |ui| {
                        strip_ui(ui, &chips, &blockers, "", &CapturePalette::default())
                    });
            },
        );
        out.shapes
            .iter()
            .filter_map(|s| match &s.shape {
                egui::Shape::Text(t) => {
                    Some((t.galley.text().to_owned(), t.visual_bounding_rect()))
                }
                _ => None,
            })
            .collect::<Vec<_>>()
    };
    // Wide: the whole sentence.
    let wide = draw(1800.0);
    assert!(wide.iter().any(|(t, _)| t == sentence));
    // The live strip's width: cut, and clear of every chip.
    let texts = draw(1100.0);
    let shown = texts
        .iter()
        .find(|(t, _)| t.starts_with("Name the"))
        .unwrap();
    assert!(
        shown.0.ends_with('…') && shown.0.len() < sentence.len(),
        "{}",
        shown.0
    );
    let subject = texts.iter().find(|(t, _)| t == "Subject").unwrap();
    assert!(subject.1.right() < shown.1.left(), "{subject:?} {shown:?}");
}

/// Integration (round 2): the strip is one row while everything fits;
/// narrower, the chips wrap onto further rows under the first chip and the
/// summary or blocker takes the end of the last row, or a row of its own.
/// No row is wider than the strip.
#[test]
fn the_strip_wraps_rather_than_run_off() {
    let chips = [30.0, 70.0, 110.0, 50.0, 70.0, 60.0, 40.0, 45.0, 70.0, 65.0];
    let label = 70.0;
    let width = |rows: &[Vec<usize>], r: usize| {
        label + 14.0 + rows[r].iter().map(|&i| chips[i] + 14.0).sum::<f32>() - 14.0
    };
    // Wide: one row, the summary at its end (as before the wrap).
    let wide = strip_layout(label, &chips, 260.0, 260.0, 1300.0);
    assert_eq!(wide.rows.len(), 1);
    assert_eq!(wide.tail_row, 0);
    assert_eq!(wide.height(), STRIP_ROW);
    // Every chip fits, the summary does not: it takes a row of its own.
    let tight = strip_layout(label, &chips, 260.0, 260.0, 900.0);
    assert_eq!(tight.rows.len(), 2);
    assert_eq!(tight.rows[0].len(), chips.len());
    assert!(tight.rows[1].is_empty());
    assert_eq!(tight.tail_row, 1);
    // A blocker is cut to fit where at least its least width is left.
    let cut = strip_layout(label, &chips, 600.0, 200.0, 1100.0);
    assert_eq!((cut.rows.len(), cut.tail_row), (1, 0));
    // Narrow (the window's least width less the inspector): the chips wrap.
    for avail in [500.0, 684.0, 760.0] {
        let narrow = strip_layout(label, &chips, 260.0, 260.0, avail);
        assert!(narrow.rows.len() >= 2, "{avail}");
        let all: Vec<usize> = narrow.rows.concat();
        assert_eq!(
            all,
            (0..chips.len()).collect::<Vec<_>>(),
            "every chip, in order"
        );
        for r in 0..narrow.rows.len() {
            assert!(width(&narrow.rows, r) <= avail, "{avail}: row {r}");
        }
        assert_eq!(narrow.tail_row, narrow.rows.len() - 1);
        assert_eq!(narrow.height(), narrow.rows.len() as f32 * STRIP_ROW);
    }
}

/// Review of the integration: a wrapped row's first chip starts under the
/// first chip of the first row, as the layout ([`strip_layout`]) places it,
/// and nothing is drawn past the strip's right margin. The rows below the
/// first began 14 px further left (the label's column without the gap
/// after it).
#[test]
fn the_wrapped_rows_start_under_the_first_chip() {
    let labels = [
        "Rig",
        "Light warm",
        "Camera warming",
        "Lamp",
        "Exposure",
        "Bounds",
        "Step",
        "Disk",
        "Receiver",
        "Subject",
    ];
    let chips: Vec<StripChip> = labels
        .iter()
        .map(|&label| StripChip {
            label,
            mark: Mark::Ok,
            sentence: None,
            fix: None,
        })
        .collect();
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let width = 640.0;
    let out = ctx.run(
        egui::RawInput {
            screen_rect: Some(egui::Rect::from_min_size(
                egui::Pos2::ZERO,
                egui::vec2(width, 4.0 * STRIP_ROW),
            )),
            ..Default::default()
        },
        |ctx| {
            egui::CentralPanel::default()
                .frame(egui::Frame::NONE)
                .show(ctx, |ui| {
                    strip_ui(ui, &chips, &[], "", &CapturePalette::default())
                });
        },
    );
    let texts: Vec<(String, egui::Rect)> = out
        .shapes
        .iter()
        .filter_map(|s| match &s.shape {
            egui::Shape::Text(t) => Some((t.galley.text().to_owned(), t.visual_bounding_rect())),
            _ => None,
        })
        .filter(|(t, _)| labels.contains(&t.as_str()))
        .collect();
    assert_eq!(texts.len(), labels.len(), "{texts:?}");
    let row = |r: &egui::Rect| (r.center().y / STRIP_ROW).floor() as usize;
    let rows = texts.iter().map(|(_, r)| row(r)).max().unwrap() + 1;
    assert!(rows >= 2, "the chips wrap at {width} px: {texts:?}");
    let first = |n: usize| {
        texts
            .iter()
            .filter(|(_, r)| row(r) == n)
            .map(|(_, r)| r.left())
            .fold(f32::INFINITY, f32::min)
    };
    for n in 1..rows {
        assert!(
            (first(n) - first(0)).abs() < 0.5,
            "row {n} starts at {} px, the first row's first chip at {} px",
            first(n),
            first(0)
        );
    }
    for (t, r) in &texts {
        assert!(
            r.right() <= width - 14.0 + 0.5,
            "{t} ends at {} px",
            r.right()
        );
    }
}

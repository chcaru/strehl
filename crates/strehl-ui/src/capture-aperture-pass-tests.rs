//! The calibration pass's apertures (the owner's decision 2 of 2026-12-07):
//! f/8 before the first frame, the neighbours compared after the survey,
//! one command a frame, the arms' RAWs deleted, the survey's aperture and
//! result put back when nothing could be compared.
use super::super::measure::{self, Stage};
use super::super::tools::Calibration;
use super::*;
use crate::capture_client::TestInbox;
use serde_json::{Value, json};
use strehl_capture::focus_offset::OWNERS_LENS;

/// Sony codes: numerator << 16 | denominator.
fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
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

/// A ready host at `f_number` with the owner's lens and four RAWs a plane.
fn ready(f_number: u64) -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"position":32700,
        "plan":{"start":32400,"end":33000,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":86,"shots_per_plane":4,"raw_max_bytes":80000000,
        "lens_travel":{"near":1509,"far":63487,"lens":OWNERS_LENS},
        "exposure":{"iso":100,"shutter":code(1, 4),"mode":"M","writable":true,"iso_options":[100],
            "shutter_options":[code(1, 1), code(1, 2), code(1, 4), code(1, 8), code(2, 1)],
            "f_number":f_number,"f_number_options":[560, 800, 1100]},
        "capabilities":{"test_shot":true,"exposure_check":true,"exposure_tiers":true,"aperture":true,
            "survey_kind":true}})
}

fn workspace(state: Value) -> (tempfile::TempDir, CaptureWorkspace, TestInbox) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    ws.station.plan.subject = "Butterfly".into();
    let (connection, inbox) = Connection::detached(snapshot(state));
    ws.connection = Some(connection);
    (dir, ws, inbox)
}

/// The host's state now, and `pending` cleared (the detached connection
/// never answers).
fn host(ws: &CaptureWorkspace, state: Value) {
    ws.connection.as_ref().unwrap().replace(snapshot(state));
}

fn sent(inbox: &TestInbox) -> Option<Command> {
    inbox.command().map(|r| r.command)
}

#[test]
fn the_pass_works_at_f8_unless_the_aperture_is_held() {
    let (_dir, mut ws, _inbox) = workspace(ready(560));
    let s = ws.connection.as_ref().unwrap().snapshot();
    assert_eq!(ws.pass_apertures(&s), Ok((800, vec![560, 1100])));
    // An aperture the camera does not offer is not compared.
    let mut narrow = ready(560);
    narrow["exposure"]["f_number_options"] = json!([560, 800]);
    host(&ws, narrow);
    let s = ws.connection.as_ref().unwrap().snapshot();
    assert_eq!(ws.pass_apertures(&s), Ok((800, vec![560])));
    // The owner's own aperture: measured there, nothing compared.
    ws.held.aperture = true;
    assert!(
        ws.pass_apertures(&s)
            .unwrap_err()
            .starts_with("as you set it")
    );
    // Another lens: no preference.
    ws.held.aperture = false;
    let mut other = ready(560);
    other["lens_travel"]["lens"] = json!("FE 90mm F2.8 Macro G OSS");
    host(&ws, other);
    let s = ws.connection.as_ref().unwrap().snapshot();
    assert!(
        ws.pass_apertures(&s)
            .unwrap_err()
            .contains("no preferred aperture")
    );
}

#[test]
fn the_pass_sets_f8_before_its_first_frame() {
    let (_dir, mut ws, inbox) = workspace(ready(560));
    ws.pass = measure::Pass {
        stage: Stage::Aperture {
            f_number: 800,
            sent: None,
            since: Instant::now(),
            next: Box::new(Stage::Light { sent: false }),
        },
        exposure_before: Some((100, code(1, 4))),
        aperture_before: Some(560),
        ..Default::default()
    };
    ws.poll_tools();
    // The aperture through the fill queue: one command, this frame or the
    // next.
    ws.poll_tools();
    assert!(matches!(
        sent(&inbox),
        Some(Command::Aperture { f_number: 800 })
    ));
    assert!(inbox.command().is_none(), "one command");
    // The exposure the pass puts back follows the light: 1/4 s at f/5.6
    // is 1/2 s at f/8 (the nearest offered to 0.51 s).
    assert_eq!(ws.pass.exposure_before, Some((100, code(1, 2))));
    // Nothing the calibration fills became held.
    assert_eq!(ws.held, measure::Held::default());
    assert_eq!(ws.pass.stage_name(), "aperture");
    host(&ws, ready(800));
    ws.poll_tools();
    assert_eq!(ws.pass.stage_name(), "light");
    assert!(inbox.command().is_none());
}

/// A run folder as the receiver writes one.
fn run(dir: &std::path::Path, name: &str) -> std::path::PathBuf {
    let run = dir.join(name);
    std::fs::create_dir_all(&run).unwrap();
    std::fs::write(run.join("manifest.json"), "{}").unwrap();
    std::fs::write(run.join("events.jsonl"), "").unwrap();
    std::fs::write(run.join("frame-000001.ARW"), "").unwrap();
    run
}

/// An arm's run: a survey of single RAWs at `positions` (lane g1: a run is
/// read and deleted only when its manifest matches what was asked).
fn arm_run(dir: &std::path::Path, name: &str, positions: &[u16]) -> std::path::PathBuf {
    let run = run(dir, name);
    std::fs::write(
        run.join("manifest.json"),
        json!({"capture_kind":"survey","focus_positions":positions,"pixel_shift_shots":1})
            .to_string(),
    )
    .unwrap();
    run
}

/// The host at `f_number`, having finished sequence `sequence` into `run`.
fn finished(f_number: u64, sequence: u64, run: &std::path::Path) -> Value {
    let mut state = ready(f_number);
    state["shots_per_plane"] = json!(1);
    state["sequence_id"] = json!(sequence);
    state["phase"] = json!("complete");
    state["storage"] = json!({"receipt": {"path": run.join("frame-000001.ARW")}});
    state
}

#[test]
fn the_arms_are_taken_one_command_a_frame_and_deleted() {
    let (dir, mut ws, inbox) = workspace(ready(800));
    let result = json!({"width": 45.0, "survey": {"step": {"width": 45.0}}});
    ws.calibration = Calibration::Done(result.clone());
    ws.pass = measure::Pass {
        exposure_before: Some((100, code(1, 2))),
        four_before: true,
        ..Default::default()
    };
    ws.pass.facts.f_number = Some(800);
    ws.pass.facts.busiest = Some(32700);
    ws.pass.facts.shutters = Some((code(1, 2), code(1, 8)));
    ws.pass.facts.survey_run = Some(run(dir.path(), "survey"));
    ws.pass.compare = vec![560, 1100];
    let s = ws.connection.as_ref().unwrap().snapshot();
    let stage = ws.start_compare(&s, 32700, Instant::now()).expect("arms");
    let Stage::Compare(c) = &stage else {
        panic!("{}", ws.pass.stage_name())
    };
    // Lane qf-apcompare: 17 RAWs each, a quarter of the sharp depth apart
    // (11.25 at 45; no survey read here, so the planned 45), around the
    // busiest moved by the table's offset (f/8 to f/5.6: 11.5 higher); the
    // survey's 1/2 s by the light: 1/4 s at f/5.6, 1 s at f/11.
    assert_eq!(c.arms.len(), 2);
    let wide = &c.arms[0];
    assert_eq!(wide.f_number, 560);
    assert_eq!(wide.positions.len(), measure::ARM_POSITIONS);
    assert_eq!(measure::ARM_POSITIONS, 17);
    assert_eq!(wide.positions[8], 32712);
    assert_eq!(wide.positions[9] - wide.positions[8], 11);
    assert_eq!(wide.positions[16] - wide.positions[0], 180);
    // Their price in the snapshot: 34 RAWs.
    assert_eq!(
        ws.pass.facts.compare_plan.as_ref().unwrap()["raws"],
        json!(34)
    );
    assert!(wide.shutters.iter().all(|c| *c == code(1, 4)));
    assert!(c.arms[1].shutters.iter().all(|c| *c == code(1, 1)));
    let arm_positions = [c.arms[0].positions.clone(), c.arms[1].positions.clone()];
    ws.pass.stage = stage;
    // f/5.6 first, alone in its frame.
    ws.poll_tools();
    assert!(matches!(
        sent(&inbox),
        Some(Command::Aperture { f_number: 560 })
    ));
    host(&ws, ready(560));
    ws.poll_tools();
    // One RAW a plane, then (next frame, once the camera has it) the arm.
    assert!(matches!(
        sent(&inbox),
        Some(Command::PixelShift { shots: 1 })
    ));
    assert!(matches!(
        ws.calibration,
        Calibration::Switching {
            arm: true,
            restore_four: false,
            ..
        }
    ));
    let mut one = ready(560);
    one["shots_per_plane"] = json!(1);
    host(&ws, one);
    ws.poll_tools();
    match sent(&inbox) {
        Some(Command::CapturePositions {
            positions,
            shutters,
            kind,
            ..
        }) => {
            assert_eq!(positions.len(), 17);
            assert_eq!(shutters.map(|s| s.len()), Some(17));
            assert_eq!(kind, strehl_capture::session::PositionsKind::Survey);
        }
        other => panic!("{other:?}"),
    }
    // The arm finishes: its run comes back unread, the survey's result is
    // the calibration's again, and f/11 is next.
    let first = arm_run(dir.path(), "arm-560", &arm_positions[0]);
    host(&ws, finished(560, 3, &first));
    ws.poll_tools();
    assert!(
        inbox.command().is_none(),
        "one RAW a plane stays until the last arm"
    );
    ws.poll_tools();
    assert!(matches!(&ws.calibration, Calibration::Done(v) if *v == result));
    ws.poll_tools();
    assert!(matches!(
        sent(&inbox),
        Some(Command::Aperture { f_number: 1100 })
    ));
    let mut f11 = ready(1100);
    f11["shots_per_plane"] = json!(1);
    f11["sequence_id"] = json!(3);
    host(&ws, f11);
    ws.poll_tools();
    // Already at one RAW a plane: the arm goes at once, and as the last it
    // sets four-shot again itself.
    assert!(matches!(
        sent(&inbox),
        Some(Command::CapturePositions { .. })
    ));
    assert!(matches!(
        ws.calibration,
        Calibration::Capturing {
            arm: true,
            restore_four: true,
            ..
        }
    ));
    let second = arm_run(dir.path(), "arm-1100", &arm_positions[1]);
    host(&ws, finished(1100, 4, &second));
    ws.poll_tools();
    assert!(matches!(
        sent(&inbox),
        Some(Command::PixelShift { shots: 4 })
    ));
    let mut four = finished(1100, 4, &second);
    four["shots_per_plane"] = json!(4);
    host(&ws, four);
    ws.poll_tools();
    // No engine in a test: nothing compared, both sweeps deleted, the
    // camera back at the survey's aperture, the survey's result back.
    ws.poll_tools();
    assert!(
        !first.exists() && !second.exists(),
        "the sweeps are deleted"
    );
    assert!(
        ws.pass
            .facts
            .aperture_note
            .as_deref()
            .is_some_and(|n| n.starts_with("f/8; none compared: the Strehl engine")),
        "{:?}",
        ws.pass.facts.aperture_note
    );
    for _ in 0..3 {
        ws.poll_tools();
    }
    assert!(matches!(
        sent(&inbox),
        Some(Command::Aperture { f_number: 800 })
    ));
    host(&ws, ready(800));
    ws.poll_tools();
    assert_eq!(ws.pass.stage_name(), "return");
    assert!(matches!(&ws.calibration, Calibration::Done(v) if *v == result));
    let row = ws.pass.aperture_row().unwrap();
    assert_eq!(row[1], "f/8");
}

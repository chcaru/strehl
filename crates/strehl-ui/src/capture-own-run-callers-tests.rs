//! Lane g1: every class of caller that captures for its own use, with an
//! older host (no run names: the guessed sequence, checked by manifest) and
//! a host that names its runs. In each, the run its capture should have
//! been never arrives (it failed before the host counted it), and another
//! run takes its place: a stack, or another desktop's run of the same kind.
//! Nothing of that run is read, marked as a test run, moved or removed, and
//! the caller fails saying so. Controls: the caller's own run is still
//! found, read and removed.
use super::super::guide_frames::{self, GuideFrames};
use super::super::lamp::LampCheck;
use super::super::measure;
use super::super::own_run::{self, Asked, OwnRun, tests::write_run};
use super::super::proof_picture;
use super::super::tools::Calibration;
use super::*;
use crate::capture_client::{InProgress, TestInbox};
use serde_json::{Value, json};
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};
use strehl_capture::session::{Command, PositionsKind};

fn snapshot(state: Value, in_progress: Option<&Path>) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
        ..Default::default()
    };
    s.set_state(state);
    s.in_progress = in_progress.map(|f| InProgress {
        folder: f.to_owned(),
        idle: Duration::ZERO,
        test: false,
    });
    s
}

/// A ready host at sequence 2; `named`: it names its runs.
fn ready(shots: u64, named: bool) -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"position":37556,
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":96,"shots_per_plane":shots,"pixel_shift_options":[1,4],
        "raw_max_bytes":80000000,"storage":{"mode":"host-pc"},
        "exposure":{"iso":100,"shutter":65544,"f_number":560,"f_number_options":[560,800,1100,2200],
            "mode":"M","writable":true,"iso_options":[100],"shutter_options":[65544,131073]},
        "capabilities":{"test_shot":true,"exposure_check":true,"survey_kind":true,"aperture":true,
            "start_keep_power":true,"run_request":named},
        "capture_requests":[]})
}

/// `base` at sequence 3, in `phase`, with the last receipt in `run`; with
/// a host that names its runs, `requests` listed.
fn at_three(base: &Value, phase: &str, run: &Path, requests: Value) -> Value {
    let mut v = base.clone();
    v["sequence_id"] = json!(3);
    v["phase"] = json!(phase);
    v["busy"] = json!(phase == "capturing");
    v["editable"] = json!(phase != "capturing");
    v["storage"]["receipt"] = json!({"path": run.join("frame-000001.ARW")});
    v["capture_requests"] = requests;
    v
}

/// The request failed before the host counted it; `other` took sequence 3.
fn failed_and_taken(mine: &str, other: &Path, ended: Option<&str>) -> Value {
    json!([
        {"id":mine,"sequence_id":null,"run":null,"error":"The camera is not ready","ended":null},
        {"id":"another-desktops-request","sequence_id":3,
            "run":other.file_name().unwrap().to_str().unwrap(),"error":null,"ended":ended}
    ])
}

fn workspace(state: Value) -> (tempfile::TempDir, CaptureWorkspace, TestInbox) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let (connection, inbox) = Connection::detached(snapshot(state, None));
    ws.connection = Some(connection);
    (dir, ws, inbox)
}

fn host(ws: &CaptureWorkspace, state: Value, in_progress: Option<&Path>) {
    ws.connection
        .as_ref()
        .unwrap()
        .replace(snapshot(state, in_progress));
}

fn marked(ws: &CaptureWorkspace) -> std::collections::BTreeSet<PathBuf> {
    ws.connection.as_ref().unwrap().snapshot().test_runs
}

fn intact(run: &Path) -> bool {
    run.join("frame-000001.ARW").is_file() && run.join("manifest.json").is_file()
}

/// A calibration's survey (and so an aperture arm, which runs the same
/// stage): old host, a stack at its number; named host, another desktop's
/// identical survey at its number; control: its own survey is read.
#[test]
fn a_calibration_survey_reads_only_its_own_run() {
    for named in [false, true] {
        let (dir, mut ws, inbox) = workspace(ready(1, named));
        let positions = vec![37400u16, 37428, 37456];
        let start = |ws: &mut CaptureWorkspace| {
            ws.calibration = Calibration::Switching {
                restore_four: false,
                positions: positions.clone(),
                shutters: None,
                round: 0,
                arm: false,
                deadline: Instant::now() + Duration::from_secs(45),
            };
            ws.poll_tools();
            let request = inbox.command().expect("the survey is sent");
            assert!(matches!(request.command, Command::CapturePositions { .. }));
            request.id
        };
        let id = start(&mut ws);
        let other = if named {
            write_run(dir.path(), "stack-3-other", "survey", &positions, 1)
        } else {
            write_run(dir.path(), "stack-3-owner", "plan", &[], 4)
        };
        let requests = failed_and_taken(&id, &other, None);
        host(
            &ws,
            at_three(&ready(1, named), "capturing", &other, requests),
            Some(&other),
        );
        ws.poll_tools();
        let line = match &ws.calibration {
            Calibration::Failed(why) => why.clone(),
            c => panic!("named {named}: {}", c.stage()),
        };
        assert!(line.contains("did not arrive"), "named {named}: {line}");
        assert!(intact(&other), "named {named}");
        assert!(!marked(&ws).contains(&other), "named {named}");
        // Control: its own run (an arm's, handed back unread) is found and
        // kept out of the lists.
        let (dir, mut ws2, inbox) = workspace(ready(1, named));
        ws2.calibration = Calibration::Switching {
            restore_four: false,
            positions: positions.clone(),
            shutters: None,
            round: 0,
            arm: true,
            deadline: Instant::now() + Duration::from_secs(45),
        };
        ws2.poll_tools();
        let id = inbox.command().expect("the arm is sent").id;
        let own = write_run(dir.path(), "stack-3-own", "survey", &positions, 1);
        let requests =
            json!([{"id":id,"sequence_id":3,"run":"stack-3-own","error":null,"ended":"complete"}]);
        host(
            &ws2,
            at_three(&ready(1, named), "complete", &own, requests),
            None,
        );
        ws2.poll_tools();
        assert!(
            matches!(&ws2.calibration, Calibration::Done(v) if v["run"] == json!(own)),
            "named {named}: {}",
            ws2.calibration.stage()
        );
        assert!(marked(&ws2).contains(&own), "named {named}");
    }
}

/// The proof plane: its base group's run at the same place.
#[test]
fn the_proof_plane_reads_only_its_own_run() {
    for named in [false, true] {
        let (dir, mut ws, inbox) = workspace(ready(4, named));
        ws.pass.facts.busiest = Some(37556);
        ws.pass.facts.proofs_wanted = 1;
        ws.poll_tools();
        let request = inbox.command().expect("the proof is sent");
        assert!(matches!(
            request.command,
            Command::CapturePositions {
                kind: PositionsKind::Test,
                ..
            }
        ));
        assert!(matches!(ws.proof, measure::Proof::Base { .. }));
        let other = if named {
            write_run(dir.path(), "stack-3-other", "test", &[37556], 4)
        } else {
            write_run(dir.path(), "stack-3-owner", "plan", &[], 4)
        };
        let requests = failed_and_taken(&request.id, &other, Some("complete"));
        host(
            &ws,
            at_three(&ready(4, named), "complete", &other, requests),
            None,
        );
        ws.poll_tools();
        assert!(
            matches!(&ws.proof, measure::Proof::Failed(w) if w.contains("did not finish")),
            "named {named}: {:?}",
            ws.proof
        );
        assert!(intact(&other), "named {named}");
        assert!(!marked(&ws).contains(&other), "named {named}");
        assert_eq!(ws.pass.facts.proofs_wanted, 0, "not tried again");
    }
}

/// A stopped survey: its Stop, its run's marking and its deletion go only
/// to its own run. Old host: an owner's stack at its number is neither
/// stopped, hidden nor deleted. Control: the survey's own run is stopped,
/// hidden and deleted.
#[test]
fn a_stopped_survey_stops_hides_and_deletes_only_its_own_run() {
    let positions = vec![37400u16, 37428, 37456];
    for own in [false, true] {
        let (dir, mut ws, inbox) = workspace(ready(1, false));
        let asked = Asked::new(own_run::SURVEY, Some(positions.clone()), Some(1));
        ws.calibration = Calibration::Capturing {
            restore_four: false,
            run: OwnRun::at(3, asked),
            round: 0,
            spacing: 28,
            survey: false,
            arm: false,
            deadline: Instant::now() + Duration::from_secs(600),
        };
        ws.stop_calibration();
        let run = if own {
            write_run(dir.path(), "stack-3-survey", "survey", &positions, 1)
        } else {
            write_run(dir.path(), "stack-3-owner", "plan", &[], 4)
        };
        host(
            &ws,
            at_three(&ready(1, false), "capturing", &run, json!([])),
            Some(&run),
        );
        ws.poll_tools();
        let stop = inbox.command().map(|r| r.command);
        assert_eq!(
            matches!(stop, Some(Command::Stop {})),
            own,
            "own {own}: {stop:?}"
        );
        assert_eq!(marked(&ws).contains(&run), own, "own {own}");
        let s = ws.connection.as_ref().unwrap().snapshot();
        assert_eq!(ws.not_a_stack(&s), own, "own {own}: followed as a stack");
        host(
            &ws,
            at_three(&ready(1, false), "stopped", &run, json!([])),
            None,
        );
        ws.poll_tools();
        assert_eq!(!run.exists(), own, "own {own}: deleted");
    }
}

/// The lamp check: a stack at its number (old host), another desktop's
/// identical check (named host).
#[test]
fn the_lamp_check_reads_only_its_own_run() {
    for named in [false, true] {
        let dir = tempfile::tempdir().unwrap();
        let s = snapshot(ready(1, named), None);
        let mut lamp = LampCheck::default();
        lamp.start(&s, None).unwrap();
        let now = Instant::now();
        let mut sent = Vec::new();
        let mut send = |c: Command| -> anyhow::Result<String> {
            sent.push(c);
            Ok("lamp-request-mine".into())
        };
        assert_eq!(lamp.poll(&s, now, &mut send), None);
        let frames = vec![37556u16; super::super::lamp::FRAMES];
        let other = if named {
            write_run(dir.path(), "stack-3-other", "survey", &frames, 1)
        } else {
            write_run(dir.path(), "stack-3-owner", "plan", &[], 4)
        };
        let requests = failed_and_taken("lamp-request-mine", &other, None);
        let taken = snapshot(
            at_three(&ready(1, named), "capturing", &other, requests),
            Some(&other),
        );
        let mut marks = Vec::new();
        for _ in 0..4 {
            marks.extend(lamp.poll(&taken, now, &mut send));
        }
        assert_eq!(lamp.stage_name(), "failed", "named {named}");
        assert!(marks.is_empty(), "named {named}: {marks:?}");
        assert!(intact(&other), "named {named}");
    }
}

/// Integration (round 2): the stillness probe (C3, lane c3c2/c1) is a
/// helper capture too. Old host: a stack at its number; named host: another
/// desktop's identical probe at its number. Neither is read, marked or
/// removed, and the plan's shutter goes back. Control: its own run is found
/// (and reaches the engine step, which this test has no engine for).
#[test]
fn the_stillness_probe_reads_only_its_own_run() {
    let probe_state = |named: bool| {
        let mut v = ready(4, named);
        // The plan's 1/8 s and an offered 1/60 s: the probe's pair.
        v["exposure"]["shutter_options"] = json!([65544, 65596]);
        v
    };
    for (named, own) in [(false, false), (true, false), (false, true), (true, true)] {
        let (dir, mut ws, inbox) = workspace(probe_state(named));
        ws.pass.facts.busiest = Some(37556);
        ws.pass.facts.stillness_wanted = true;
        ws.poll_tools();
        let request = inbox.command().expect("the probe is sent");
        assert!(matches!(
            request.command,
            Command::CapturePositions {
                kind: PositionsKind::Test,
                ..
            }
        ));
        assert!(ws.still_probe.running(), "named {named}");
        let (run, requests) = if own {
            let run = write_run(dir.path(), "stack-3-probe", "test", &[37556, 37556], 4);
            let name = run.file_name().unwrap().to_str().unwrap().to_owned();
            (
                run,
                json!([{"id":request.id,"sequence_id":3,"run":name,"error":null,"ended":"complete"}]),
            )
        } else if named {
            let other = write_run(dir.path(), "stack-3-other", "test", &[37556, 37556], 4);
            let requests = failed_and_taken(&request.id, &other, Some("complete"));
            (other, requests)
        } else {
            let other = write_run(dir.path(), "stack-3-owner", "plan", &[], 4);
            let requests = failed_and_taken(&request.id, &other, Some("complete"));
            (other, requests)
        };
        host(
            &ws,
            at_three(&probe_state(named), "complete", &run, requests),
            None,
        );
        ws.poll_tools();
        let failure = match &ws.still_probe {
            measure::StillProbe::Failed(w) => w.clone(),
            other => panic!("named {named} own {own}: {other:?}"),
        };
        // The plan's shutter is put back either way.
        let back = std::iter::from_fn(|| inbox.command())
            .any(|r| matches!(r.command, Command::Exposure { shutter: 65544, .. }));
        assert!(
            back,
            "named {named} own {own}: the plan's shutter goes back"
        );
        assert!(intact(&run), "named {named} own {own}");
        if own {
            assert!(failure.contains("engine was not found"), "{failure}");
            // (Its run is marked a test run once the engine starts on it.)
        } else {
            assert!(
                failure.contains("did not arrive"),
                "named {named}: {failure}"
            );
            assert!(!marked(&ws).contains(&run), "named {named}");
        }
    }
}

/// Guide frames: a sweep whose number a stack took (old host), and a Start
/// whose number another desktop's survey took (named host): the first
/// sweep's frames are not moved into a run that is not the stack.
#[test]
fn guide_frames_go_only_into_their_own_runs() {
    let dir = tempfile::tempdir().unwrap();
    let s = snapshot(ready(1, false), None);
    let plan = guide_frames::GuidePlan {
        guide: proof_picture::Settings {
            iso: 100,
            shutter: 65544,
            f_number: 560,
            shots: 1,
        },
        restore: proof_picture::Settings {
            iso: 100,
            shutter: 65544,
            f_number: 560,
            shots: 1,
        },
        under_stops: 0.0,
        positions: vec![37100, 37400, 37764],
        power_down: false,
        focus_offset: 0.0,
    };
    let now = Instant::now();
    let mut send = |_c: Command| -> anyhow::Result<String> { Ok("guide-request-mine".into()) };
    // Old host: the before sweep's number taken by a stack.
    let mut guide = GuideFrames::start(plan.clone());
    guide.poll(&s, now, &mut send);
    let stack = write_run(dir.path(), "stack-3-owner", "plan", &[], 4);
    let taken = snapshot(
        at_three(&ready(1, false), "capturing", &stack, json!([])),
        Some(&stack),
    );
    let mut marks = Vec::new();
    for _ in 0..4 {
        marks.extend(guide.poll(&taken, now, &mut send));
    }
    assert_eq!(guide.stage(), "failed", "{:?}", guide.line());
    assert!(guide.line().unwrap().contains("did not arrive"));
    assert!(marks.is_empty() && intact(&stack));
    // Named host: the stack's Start failed; another desktop's survey took
    // the number. The first sweep's frames stay where they are.
    let before = write_run(dir.path(), "stack-2-before", "survey", &plan.positions, 1);
    let named = snapshot(ready(1, true), None);
    let mut guide = GuideFrames::Stack {
        plan: plan.clone(),
        before: before.clone(),
        run: None,
        moved: false,
        move_error: None,
        sent: None,
    };
    guide.poll(&named, now, &mut send);
    let survey = write_run(dir.path(), "stack-3-other", "survey", &[37556], 1);
    let requests = failed_and_taken("guide-request-mine", &survey, None);
    let taken = snapshot(
        at_three(&ready(1, true), "capturing", &survey, requests),
        Some(&survey),
    );
    guide.poll(&taken, now, &mut send);
    assert_eq!(guide.stage(), "failed", "{:?}", guide.line());
    assert!(guide.line().unwrap().contains("did not start"));
    assert!(intact(&before), "the first sweep's frames stay");
    assert!(!survey.join(guide_frames::GUIDE_DIR).exists());
    assert!(intact(&survey));
}

/// Review of lane g1: Start waits while the lamp check holds the camera at
/// one RAW a plane, as it already waits for a proof picture (f/22): a stack
/// started then would be taken at the check's settings. Control first: with
/// the check idle, Start passes this gate.
#[test]
fn start_waits_for_the_lamp_check() {
    let (_dir, mut ws, _inbox) = workspace(ready(4, true));
    let s = ws.connection.as_ref().unwrap().snapshot();
    if let Err(e) = ws.start_capture(&s) {
        assert!(!format!("{e:#}").contains("lamp"), "{e:#}");
    }
    let (_dir, mut ws, _inbox) = workspace(ready(4, true));
    let s = ws.connection.as_ref().unwrap().snapshot();
    ws.lamp.start(&s, None).unwrap();
    assert!(ws.lamp.running());
    let e = ws.start_capture(&s).unwrap_err();
    assert!(format!("{e:#}").contains("lamp"), "{e:#}");
}

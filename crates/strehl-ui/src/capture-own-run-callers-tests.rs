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
/// removed, and the plan's shutter goes back. Control: its own runs (the
/// long group's, then the short group's: C1 second rework, point 5) are
/// found and reach the engine step, which this test has no engine for; the
/// desktop then removes them.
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
            let run = write_run(dir.path(), "stack-3-probe", "test", &[37556], 4);
            let name = run.file_name().unwrap().to_str().unwrap().to_owned();
            (
                run,
                json!([{"id":request.id,"sequence_id":3,"run":name,"error":null,"ended":"complete"}]),
            )
        } else if named {
            let other = write_run(dir.path(), "stack-3-other", "test", &[37556], 4);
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
        let mut short_run = None;
        if own {
            // The long group's run is in: the short group's is sent, of one
            // position too, at the eighth.
            let request2 = inbox.command().expect("the short run is sent");
            assert!(
                matches!(&request2.command, Command::CapturePositions { kind: PositionsKind::Test, positions, shutters: Some(sh), .. }
                    if positions == &vec![37556] && sh == &vec![65596]),
                "{:?}",
                request2.command
            );
            let run2 = write_run(dir.path(), "stack-4-probe", "test", &[37556], 4);
            let name2 = run2.file_name().unwrap().to_str().unwrap().to_owned();
            let mut state = at_three(
                &probe_state(named),
                "complete",
                &run2,
                json!([
                {"id":request.id,"sequence_id":3,"run":run.file_name().unwrap().to_str().unwrap(),"error":null,"ended":"complete"},
                {"id":request2.id,"sequence_id":4,"run":name2,"error":null,"ended":"complete"}]),
            );
            state["sequence_id"] = json!(4);
            host(&ws, state, None);
            ws.poll_tools();
            short_run = Some(run2);
        }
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
        if own {
            assert!(failure.contains("engine was not found"), "{failure}");
            // Its own two runs are removed; nothing else.
            assert!(!run.exists() && !short_run.unwrap().exists());
        } else {
            assert!(intact(&run), "named {named} own {own}");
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

/// A ready four-shot host whose shutters allow the probe's pair: the plan's
/// 1/8 s and an offered 1/60 s.
fn probe_ready(named: bool) -> Value {
    let mut v = ready(4, named);
    v["exposure"]["shutter_options"] = json!([65544, 65596]);
    v
}

fn sent(inbox: &TestInbox) -> Vec<Command> {
    std::iter::from_fn(|| inbox.command())
        .map(|r| r.command)
        .collect()
}

fn is_probe(c: &Command) -> bool {
    matches!(c, Command::CapturePositions { kind: PositionsKind::Test, positions, .. } if positions.len() == 1)
}

/// Review of the integration (round 2's "Start, the lamp check and the
/// probe take the camera in turn"), which had no test. While the probe
/// runs, Start and Check lamp are refused and the lamp's automatic check
/// waits; while the lamp check runs, the probe is not sent; once the probe
/// has failed, nothing of it holds Start back.
#[test]
fn start_the_lamp_check_and_the_probe_take_the_camera_in_turn() {
    // The probe running.
    let (_dir, mut ws, inbox) = workspace(probe_ready(true));
    ws.pass.facts.busiest = Some(37556);
    ws.pass.facts.stillness_wanted = true;
    ws.poll_tools();
    assert!(sent(&inbox).iter().any(is_probe), "the probe is sent");
    assert!(ws.still_probe.running());
    let s = ws.connection.as_ref().unwrap().snapshot();
    let e = ws.start_capture(&s).unwrap_err();
    assert!(format!("{e:#}").contains("stillness probe"), "{e:#}");
    let e = ws.check_lamp().unwrap_err();
    assert!(format!("{e:#}").contains("stillness probe"), "{e:#}");
    ws.lamp.wanted = true;
    ws.poll_tools();
    assert!(
        !ws.lamp.running(),
        "the lamp's own check waits for the probe"
    );
    // The host answers and lists no such request: the probe fails, and
    // nothing of it holds Start back any more.
    host(&ws, probe_ready(true), None);
    ws.poll_tools();
    assert!(
        matches!(&ws.still_probe, measure::StillProbe::Failed(_)),
        "{:?}",
        ws.still_probe
    );
    let s = ws.connection.as_ref().unwrap().snapshot();
    if let Err(e) = ws.start_capture(&s) {
        assert!(!format!("{e:#}").contains("probe"), "{e:#}");
    }

    // The lamp check running: the probe is not sent and stays wanted.
    let (_dir, mut ws, inbox) = workspace(probe_ready(true));
    let s = ws.connection.as_ref().unwrap().snapshot();
    ws.lamp.start(&s, None).unwrap();
    ws.pass.facts.busiest = Some(37556);
    ws.pass.facts.stillness_wanted = true;
    ws.poll_tools();
    assert!(!sent(&inbox).iter().any(is_probe));
    assert!(!ws.still_probe.running());
    assert!(ws.pass.facts.stillness_wanted);
}

fn guide_plan() -> guide_frames::GuidePlan {
    let settings = proof_picture::Settings {
        iso: 100,
        shutter: 65544,
        f_number: 560,
        shots: 4,
    };
    guide_frames::GuidePlan {
        guide: settings,
        restore: settings,
        under_stops: 0.0,
        positions: vec![37100, 37400, 37764],
        power_down: false,
        focus_offset: 0.0,
    }
}

/// Review of the integration: with guide frames on, the stack's Start is
/// sent later, by the guide frames' own poll, once their first sweep is
/// done. The lamp's automatic check and the stillness probe wait for the
/// guide frames as Start waits for them. Before the fix both began in the
/// poll that sent the stack's Start: the lamp check then ran (as
/// `not_a_stack`) through the whole stack, and the probe's request was
/// refused and the probe lost; Check lamp by hand could start in the same
/// gap.
#[test]
fn the_lamp_check_and_the_probe_wait_for_the_guide_frames() {
    let (dir, mut ws, inbox) = workspace(probe_ready(true));
    let before = write_run(dir.path(), "stack-2-before", "survey", &[37100], 4);
    ws.guide_frames = GuideFrames::Stack {
        plan: guide_plan(),
        before,
        run: None,
        moved: false,
        move_error: None,
        sent: None,
    };
    ws.pass.facts.busiest = Some(37556);
    ws.pass.facts.stillness_wanted = true;
    ws.lamp.wanted = true;
    ws.poll_tools();
    let commands = sent(&inbox);
    assert!(
        matches!(commands.as_slice(), [Command::Start { .. }]),
        "{commands:?}"
    );
    assert!(
        !ws.lamp.running(),
        "the lamp check waits for the guide frames"
    );
    assert!(ws.lamp.wanted);
    assert!(!ws.still_probe.running(), "{:?}", ws.still_probe);
    assert!(
        ws.pass.facts.stillness_wanted,
        "the probe is still wanted, not lost"
    );
    let e = ws.check_lamp().unwrap_err();
    assert!(format!("{e:#}").contains("Guide frames"), "{e:#}");
}

/// The host's own simulator (the `Session` and `Worker` that
/// `strehl-capture-headless --demo` runs, with its simulated camera), its
/// runs under `root`.
fn demo_session(root: &Path) -> strehl_capture::session::Session {
    use std::sync::{Arc, Mutex};
    use strehl_capture::{session::Controls, worker::Worker};
    strehl_capture::session::Session::new(
        Arc::new(Worker::new(PathBuf::new(), true)),
        Arc::new(Mutex::new(Controls::new(root.into()))),
        true,
    )
}

/// Sends `command` to the simulator as request `id`, on its current
/// revisions; the host's answer.
fn dispatch(
    session: &strehl_capture::session::Session,
    id: &str,
    command: Command,
) -> anyhow::Result<()> {
    let state = session.state();
    session
        .dispatch(strehl_capture::session::CommandRequest {
            id: id.into(),
            camera_revision: state["camera_revision"].as_u64().unwrap(),
            plan_revision: state["plan_revision"].as_u64().unwrap(),
            sequence_id: state["sequence_id"].as_u64().unwrap(),
            command,
        })
        .map(|_| ())
}

/// The simulator's state once `done` holds (20 s at most).
fn demo_until(session: &strehl_capture::session::Session, done: impl Fn(&Value) -> bool) -> Value {
    let end = Instant::now() + Duration::from_secs(20);
    loop {
        let state = session.state();
        if done(&state) {
            return state;
        }
        assert!(Instant::now() < end, "{state}");
        std::thread::sleep(Duration::from_millis(10));
    }
}

/// The run the simulator is writing or wrote last, as this PC would have
/// it: its folder under `root`, by the newest request's run name.
fn demo_run(root: &Path, state: &Value) -> Option<PathBuf> {
    let name = state["capture_requests"]
        .as_array()?
        .iter()
        .rev()
        .find_map(|r| r["run"].as_str())?;
    Some(root.join(name)).filter(|p| p.join("manifest.json").is_file())
}

/// The desktop against the host's simulator: every request the desktop
/// sends goes to the simulator as it would over the wire, and the desktop
/// sees the simulator's state, until `until` holds (20 s at most). Returns
/// what the simulator refused.
fn bridge(
    session: &strehl_capture::session::Session,
    root: &Path,
    ws: &mut CaptureWorkspace,
    inbox: &TestInbox,
    seen: &mut std::collections::BTreeMap<String, Value>,
    until: impl Fn(&CaptureWorkspace) -> bool,
) -> Vec<String> {
    bridge_logged(session, root, ws, inbox, seen, &mut Vec::new(), until)
}

/// [`bridge`], keeping every command the desktop sent in `sent`.
fn bridge_logged(
    session: &strehl_capture::session::Session,
    root: &Path,
    ws: &mut CaptureWorkspace,
    inbox: &TestInbox,
    seen: &mut std::collections::BTreeMap<String, Value>,
    sent: &mut Vec<Command>,
    until: impl Fn(&CaptureWorkspace) -> bool,
) -> Vec<String> {
    let end = Instant::now() + Duration::from_secs(20);
    let mut refused = Vec::new();
    loop {
        let state = session.state();
        let run = demo_run(root, &state);
        // Each run's manifest as first seen (the desktop removes its runs).
        if let Some(r) = &run
            && let Ok(bytes) = std::fs::read(r.join("manifest.json"))
            && let Ok(m) = serde_json::from_slice::<Value>(&bytes)
        {
            seen.entry(r.file_name().unwrap().to_string_lossy().into_owned())
                .or_insert(m);
        }
        host(ws, state, run.as_deref());
        ws.poll_tools();
        while let Some(request) = inbox.command() {
            sent.push(request.command.clone());
            if let Err(e) = dispatch(session, &request.id, request.command.clone()) {
                refused.push(format!("{:?}: {e:#}", request.command));
            }
        }
        if until(ws) {
            return refused;
        }
        assert!(Instant::now() < end, "{:?} {refused:?}", ws.still_probe);
        std::thread::sleep(Duration::from_millis(20));
    }
}

/// C1 second rework, point 5 (from the integration's review): the
/// stillness probe asked for a test run at two focus positions, which every
/// host refuses ("A test shot is one focus position"), so it never took a
/// frame. Against the host's own simulator: the probe's two exposures are
/// two runs of one focus position each, both taken, each judged the
/// desktop's own; it reaches the reading with both runs (this test has no
/// engine), and the camera is left at the exposure it had.
#[test]
fn the_stillness_probe_runs_against_the_hosts_own_simulator() {
    let root = tempfile::tempdir().unwrap();
    let session = demo_session(root.path());
    dispatch(&session, "probe-connect", Command::Connect {}).unwrap();
    demo_until(&session, |s| s["phase"] == "ready" && s["busy"] == false);
    dispatch(
        &session,
        "probe-four-shot",
        Command::PixelShift { shots: 4 },
    )
    .unwrap();
    demo_until(&session, |s| {
        s["shots_per_plane"] == 4 && s["busy"] == false
    });
    // The simulator's 0.6 s, and 1/10 s the nearest it offers to an eighth.
    dispatch(
        &session,
        "probe-exposure",
        Command::Exposure {
            iso: 100,
            shutter: 393226,
        },
    )
    .unwrap();
    let state = demo_until(&session, |s| {
        s["exposure"]["shutter"] == 393226 && s["busy"] == false
    });
    let at = state["position"].as_u64().unwrap() as u16;
    let (_dir, mut ws, inbox) = workspace(state);
    ws.pass.facts.busiest = Some(at);
    ws.pass.facts.stillness_wanted = true;
    let mut seen = std::collections::BTreeMap::new();
    let mut sent = Vec::new();
    let started = Instant::now();
    let refused = bridge_logged(
        &session,
        root.path(),
        &mut ws,
        &inbox,
        &mut seen,
        &mut sent,
        |ws| !ws.still_probe.running() && !ws.pass.facts.stillness_wanted,
    );
    let took = started.elapsed();
    assert!(refused.is_empty(), "{refused:?}");
    let failure = match &ws.still_probe {
        measure::StillProbe::Failed(w) => w.clone(),
        other => panic!("{other:?}"),
    };
    assert!(failure.contains("engine was not found"), "{failure}");
    // Two runs of one position each, the long exposure's then the short's.
    let state = session.state();
    let runs: Vec<Value> = state["capture_requests"].as_array().unwrap().clone();
    let probe: Vec<&Value> = runs.iter().filter(|r| r["ended"] == "complete").collect();
    assert_eq!(probe.len(), 2, "{runs:?}");
    for r in &probe {
        let name = r["run"].as_str().unwrap();
        let m = seen.get(name).unwrap_or_else(|| panic!("{name}: {seen:?}"));
        assert_eq!(m["capture_kind"], "test", "{m}");
        assert_eq!(m["focus_positions"], json!([at]), "{m}");
        assert_eq!(m["pixel_shift_shots"], 4, "{m}");
    }
    // As the desktop asked: the long group at 0.6 s, then the short at 1/10 s.
    let asked: Vec<(Vec<u16>, Option<Vec<u64>>)> = sent
        .iter()
        .filter_map(|c| match c {
            Command::CapturePositions {
                positions,
                shutters,
                kind: PositionsKind::Test,
                ..
            } => Some((positions.clone(), shutters.clone())),
            _ => None,
        })
        .collect();
    assert_eq!(
        asked,
        vec![
            (vec![at], Some(vec![393226])),
            (vec![at], Some(vec![65546]))
        ]
    );
    eprintln!("the probe against the simulator: {took:?} (its frames take 120 ms each)");
    // The simulator has no studio outlets: no power is switched (point 7).
    assert!(!sent.iter().any(|c| matches!(c, Command::Power { .. })));
    // The desktop removed both runs once done with them (here: once it
    // found no engine).
    for r in &probe {
        assert!(!root.path().join(r["run"].as_str().unwrap()).exists());
    }
    // The camera is at the exposure it had.
    let state = bridge(&session, root.path(), &mut ws, &inbox, &mut seen, |_| true);
    assert!(state.is_empty());
    let state = demo_until(&session, |s| s["busy"] == false);
    assert_eq!(state["exposure"]["shutter"], 393226, "{state}");
}

/// A snapshot of `state` last heard from `ago` back (a host that has
/// stopped answering).
fn stale(ws: &CaptureWorkspace, state: Value, ago: Duration) {
    let mut s = snapshot(state, None);
    s.observed = Some(Instant::now() - ago);
    ws.connection.as_ref().unwrap().replace(s);
}

/// C1 second rework, point 6 (from the integration's review): a probe
/// whose host stops answering mid-run ends at the run's own limit (its
/// group by the host's timing, the warm-up and a minute) and frees Start;
/// the plan's shutter goes back once the host answers.
#[test]
fn a_probe_whose_host_stops_answering_ends_at_its_limit() {
    let (_dir, mut ws, inbox) = workspace(probe_ready(true));
    ws.pass.facts.busiest = Some(37556);
    ws.pass.facts.stillness_wanted = true;
    ws.poll_tools();
    assert!(sent(&inbox).iter().any(is_probe));
    // The limit of a 1/8 s group: 4 x 0.83 + 1 + 1.5 + 60 s.
    let limit = match &ws.still_probe {
        measure::StillProbe::Capturing {
            deadline, since, ..
        } => deadline.duration_since(*since),
        other => panic!("{other:?}"),
    };
    assert!((limit.as_secs_f64() - 65.82).abs() < 0.01, "{limit:?}");
    // The host stops answering. Control: before the limit, the probe waits.
    let mut capturing = probe_ready(true);
    capturing["phase"] = json!("capturing");
    capturing["busy"] = json!(true);
    capturing["exposure"]["shutter"] = json!(65596);
    stale(&ws, capturing.clone(), Duration::from_secs(30));
    ws.poll_tools();
    assert!(ws.still_probe.running(), "waits within its limit");
    // Past it: the probe ends, and Start is not held for it.
    if let measure::StillProbe::Capturing { deadline, .. } = &mut ws.still_probe {
        *deadline = Instant::now() - Duration::from_secs(1);
    }
    ws.poll_tools();
    let failure = match &ws.still_probe {
        measure::StillProbe::Failed(w) => w.clone(),
        other => panic!("{other:?}"),
    };
    assert!(failure.contains("stopped answering"), "{failure}");
    let s = ws.connection.as_ref().unwrap().snapshot();
    if let Err(e) = ws.start_capture(&s) {
        assert!(!format!("{e:#}").contains("probe"), "{e:#}");
    }
    // (A Start drops what the probe owed; a fresh start here keeps it.)
    ws.probe_put_back = Some(65544);
    // It answers again, idle at the probe's shutter: the plan's goes back.
    let mut back = probe_ready(true);
    back["exposure"]["shutter"] = json!(65596);
    host(&ws, back, None);
    ws.poll_tools();
    assert!(
        sent(&inbox)
            .iter()
            .any(|c| matches!(c, Command::Exposure { shutter: 65544, .. })),
        "the plan's shutter goes back"
    );
}

/// C1 second rework, point 6: Cancel mid-probe. While a run is taken the
/// host is told to stop, the probe ends at once (Start is free), and the
/// plan's shutter goes back once the host is idle; while the frames are
/// read the reading stops, and a reading past its limit is stopped too.
/// The probe's runs are removed.
#[test]
fn a_probe_cancelled_mid_run_frees_start_at_once() {
    let (dir, mut ws, inbox) = workspace(probe_ready(true));
    ws.pass.facts.busiest = Some(37556);
    ws.pass.facts.stillness_wanted = true;
    ws.poll_tools();
    assert!(sent(&inbox).iter().any(is_probe));
    let mut capturing = probe_ready(true);
    capturing["phase"] = json!("capturing");
    capturing["busy"] = json!(true);
    host(&ws, capturing, None);
    ws.cancel_still_probe().unwrap();
    assert!(!ws.still_probe.running());
    assert!(
        sent(&inbox).iter().any(|c| matches!(c, Command::Stop {})),
        "the host is told to stop"
    );
    assert_eq!(ws.probe_put_back, Some(65544));
    // Start does not fail silently: while the cancelled run is still on the
    // host it says what it waits for (the open point of the re-check).
    let s = ws.connection.as_ref().unwrap().snapshot();
    if let Err(e) = ws.start_capture(&s) {
        let e = format!("{e:#}");
        assert!(
            !e.contains("probe") || e.contains("Waiting for the cancelled stillness probe"),
            "{e}"
        );
    }
    assert!(ws.cancel_still_probe().is_err(), "nothing to cancel");

    // Reading: cancelled, and past its limit.
    for cancel in [true, false] {
        let long = write_run(dir.path(), "stack-5-long", "test", &[37556], 4);
        let short = write_run(dir.path(), "stack-6-short", "test", &[37556], 4);
        let job = super::super::tools::EngineJob::start(
            Path::new(r"C:\Windows\System32\where.exe"),
            vec!["nothing-here".into()],
        )
        .unwrap();
        ws.still_probe = measure::StillProbe::Measuring {
            runs: vec![long.clone(), short.clone()],
            job: Box::new(job),
            deadline: if cancel {
                Instant::now() + Duration::from_secs(600)
            } else {
                Instant::now() - Duration::from_secs(1)
            },
        };
        assert!(ws.still_probe.running());
        if cancel {
            ws.cancel_still_probe().unwrap();
        } else {
            host(&ws, probe_ready(true), None);
            ws.poll_tools();
        }
        let failure = match &ws.still_probe {
            measure::StillProbe::Failed(w) => w.clone(),
            other => panic!("{other:?}"),
        };
        assert!(
            failure.contains(if cancel {
                "cancelled"
            } else {
                "took longer than 180 s"
            }),
            "{failure}"
        );
        assert!(!long.exists() && !short.exists());
    }
}

/// Review of the second rework: Cancel while the probe's run is being taken
/// does not remove that run's folder under the host, which is still sending
/// its RAWs (the receiver refuses a registered run whose folder is missing,
/// and a failed upload stops the host's transfer queue until it reconnects).
/// The folder goes once the host is idle.
#[test]
fn a_cancelled_probe_run_is_removed_only_once_the_host_is_idle() {
    let (dir, mut ws, inbox) = workspace(probe_ready(true));
    ws.pass.facts.busiest = Some(37556);
    ws.pass.facts.stillness_wanted = true;
    ws.poll_tools();
    let request = inbox.command().expect("the probe is sent");
    let run = write_run(dir.path(), "stack-3-probe", "test", &[37556], 4);
    let name = run.file_name().unwrap().to_str().unwrap().to_owned();
    let mine = json!([{"id":request.id,"sequence_id":3,"run":name,"error":null,"ended":null}]);
    host(
        &ws,
        at_three(&probe_ready(true), "capturing", &run, mine.clone()),
        Some(&run),
    );
    ws.poll_tools();
    assert!(ws.still_probe.running());
    ws.cancel_still_probe().unwrap();
    assert!(!ws.still_probe.running(), "Start is free at once");
    assert!(sent(&inbox).iter().any(|c| matches!(c, Command::Stop {})));
    assert!(
        run.exists(),
        "not removed while the host is still taking it"
    );
    let mut stopped = at_three(&probe_ready(true), "stopped", &run, mine);
    stopped["capture_requests"][0]["ended"] = json!("stopped");
    host(&ws, stopped, None);
    ws.poll_tools();
    assert!(!run.exists(), "removed once the host is idle");
}

/// C1 second rework, point 6: the lamp check's reading has a limit and a
/// Cancel; while its frames are taken, Cancel stops the host and the
/// camera's shots are put back.
#[test]
fn the_lamp_check_can_be_cancelled_and_its_reading_ends_at_a_limit() {
    use super::super::lamp;
    for cancel in [true, false] {
        let (dir, mut ws, _inbox) = workspace(ready(4, true));
        let folder = write_run(dir.path(), "stack-7-lamp", "survey", &[37556; 20], 1);
        let task = crate::jobs::spawn_task("test-lamp-reading", |stop| {
            while !stop.load(std::sync::atomic::Ordering::Relaxed) {
                std::thread::sleep(Duration::from_millis(5));
            }
            anyhow::bail!("stopped")
        });
        ws.lamp.stage = lamp::Stage::Measuring {
            folder: folder.clone(),
            asked: Asked::new(own_run::SURVEY, Some(vec![37556; 20]), Some(1)),
            task,
            light_since: None,
            deadline: if cancel {
                Instant::now() + Duration::from_secs(600)
            } else {
                Instant::now() - Duration::from_secs(1)
            },
        };
        assert!(ws.lamp.running());
        if cancel {
            ws.cancel_lamp_check().unwrap();
        } else {
            ws.poll_tools();
        }
        assert!(!ws.lamp.running(), "cancel {cancel}");
        assert!(!folder.exists());
        let s = ws.connection.as_ref().unwrap().snapshot();
        if let Err(e) = ws.start_capture(&s) {
            assert!(!format!("{e:#}").contains("lamp"), "{e:#}");
        }
    }
    // While its frames are taken: the host is told to stop, and the shots
    // are put back before Start is free.
    let (_dir, mut ws, inbox) = workspace(ready(4, true));
    let s = ws.connection.as_ref().unwrap().snapshot();
    ws.lamp.start(&s, None).unwrap();
    ws.poll_tools(); // one RAW a plane
    let mut one = ready(1, true);
    one["capture_requests"] = json!([]);
    host(&ws, one.clone(), None);
    ws.poll_tools(); // the shots taken
    ws.poll_tools(); // the frames
    assert!(
        sent(&inbox)
            .iter()
            .any(|c| matches!(c, Command::CapturePositions { .. })),
        "the frames are asked for"
    );
    let mut capturing = one.clone();
    capturing["phase"] = json!("capturing");
    capturing["busy"] = json!(true);
    host(&ws, capturing, None);
    ws.cancel_lamp_check().unwrap();
    let commands = sent(&inbox);
    assert!(
        commands.iter().any(|c| matches!(c, Command::Stop {})),
        "{commands:?}"
    );
    host(&ws, one, None);
    ws.poll_tools();
    assert!(
        sent(&inbox)
            .iter()
            .any(|c| matches!(c, Command::PixelShift { shots: 4 })),
        "the shots go back"
    );
}

/// A ready host with studio outlets, "manage power" on, the light off.
fn powered(mut v: Value, light_on: bool) -> Value {
    v["power"] = json!({"available":true,"manage_stack":true,"can_manage":true,
        "light":{"on":light_on},"camera":{"on":true},"warmup_seconds":5});
    v
}

/// C1 second rework, point 7: power left as found. The host manages power:
/// it lights the lamp for the probe's runs (asked to keep the power on
/// between them). A lamp found off is switched off again once the probe is
/// over; found on, it stays on.
#[test]
fn the_probe_leaves_the_lamp_as_it_found_it() {
    for found_on in [false, true] {
        let (dir, mut ws, inbox) = workspace(powered(probe_ready(true), found_on));
        ws.pass.facts.busiest = Some(37556);
        ws.pass.facts.stillness_wanted = true;
        ws.poll_tools();
        let long = inbox.command().expect("the long run");
        let run = write_run(dir.path(), "stack-3-probe", "test", &[37556], 4);
        let lit = powered(probe_ready(true), true);
        host(
            &ws,
            at_three(
                &lit,
                "complete",
                &run,
                json!([
                {"id":long.id,"sequence_id":3,"run":"stack-3-probe","error":null,"ended":"complete"}]),
            ),
            None,
        );
        ws.poll_tools();
        let short = inbox.command().expect("the short run");
        let run2 = write_run(dir.path(), "stack-4-probe", "test", &[37556], 4);
        let mut done = at_three(
            &lit,
            "complete",
            &run2,
            json!([
            {"id":long.id,"sequence_id":3,"run":"stack-3-probe","error":null,"ended":"complete"},
            {"id":short.id,"sequence_id":4,"run":"stack-4-probe","error":null,"ended":"complete"}]),
        );
        done["sequence_id"] = json!(4);
        host(&ws, done.clone(), None);
        ws.poll_tools(); // the shutter goes back (no engine here: the probe fails)
        host(&ws, done, None);
        ws.poll_tools(); // then the light
        let off = sent(&inbox).iter().any(|c| {
            matches!(
                c,
                Command::Power {
                    device: strehl_capture::power::Outlet::Light,
                    on: false
                }
            )
        });
        assert_eq!(off, !found_on, "found on {found_on}");
    }
}

/// The lamp check too: a lamp found off goes off again after the frames.
#[test]
fn the_lamp_check_leaves_the_lamp_as_it_found_it() {
    for found_on in [false, true] {
        let (_dir, mut ws, inbox) = workspace(powered(ready(1, true), found_on));
        let s = ws.connection.as_ref().unwrap().snapshot();
        ws.lamp.start(&s, None).unwrap();
        let restore = match &ws.lamp.stage {
            super::super::lamp::Stage::Running { restore, .. } => restore.clone(),
            _ => unreachable!(),
        };
        assert_eq!(
            restore.iter().any(|r| matches!(
                r,
                super::super::lamp::Step::Power(strehl_capture::power::Outlet::Light, false)
            )),
            !found_on,
            "found on {found_on}"
        );
        drop(inbox);
    }
}

/// The simulator connected, four-shot, at 0.6 s (with 1/10 s on offer for
/// the probe's short group), Start and End marked a few units apart; the
/// desktop asked for the probe and has just sent its first run's request,
/// which the simulator has not yet seen.
fn probe_sent_not_started(
    root: &Path,
) -> (
    strehl_capture::session::Session,
    tempfile::TempDir,
    CaptureWorkspace,
    TestInbox,
) {
    let session = demo_session(root);
    dispatch(&session, "cancel-connect", Command::Connect {}).unwrap();
    demo_until(&session, |s| s["phase"] == "ready" && s["busy"] == false);
    dispatch(
        &session,
        "cancel-four-shot",
        Command::PixelShift { shots: 4 },
    )
    .unwrap();
    demo_until(&session, |s| {
        s["shots_per_plane"] == 4 && s["busy"] == false
    });
    dispatch(
        &session,
        "cancel-exposure",
        Command::Exposure {
            iso: 100,
            shutter: 393226,
        },
    )
    .unwrap();
    demo_until(&session, |s| {
        s["exposure"]["shutter"] == 393226 && s["busy"] == false
    });
    for (id, command) in [
        ("cancel-focus-start", Command::Focus { target: 60500 }),
        ("cancel-mark-start", Command::Mark { start: true }),
        ("cancel-focus-end", Command::Focus { target: 60503 }),
        ("cancel-mark-end", Command::Mark { start: false }),
    ] {
        dispatch(&session, id, command).unwrap();
        demo_until(&session, |s| s["busy"] == false);
    }
    let state = demo_until(&session, |s| s["end_set"] == true && s["busy"] == false);
    let at = state["position"].as_u64().unwrap() as u16;
    let (dir, mut ws, inbox) = workspace(state.clone());
    ws.pass.facts.busiest = Some(at);
    ws.pass.facts.stillness_wanted = true;
    host(&ws, state, None);
    ws.poll_tools();
    assert!(ws.still_probe.running(), "{:?}", ws.still_probe);
    (session, dir, ws, inbox)
}

/// The requests the desktop has sent, delivered to the simulator now (as
/// they would reach it over the wire); what it refused.
fn deliver(session: &strehl_capture::session::Session, inbox: &TestInbox) -> Vec<String> {
    deliver_logged(session, inbox, &mut Vec::new())
}

/// [`deliver`], keeping each request's id and command in `sent`.
fn deliver_logged(
    session: &strehl_capture::session::Session,
    inbox: &TestInbox,
    sent: &mut Vec<(String, Command)>,
) -> Vec<String> {
    let mut refused = Vec::new();
    while let Some(request) = inbox.command() {
        sent.push((request.id.clone(), request.command.clone()));
        if let Err(e) = dispatch(session, &request.id, request.command.clone()) {
            refused.push(format!("{:?}: {e:#}", request.command));
        }
    }
    refused
}

/// The host's record of the Start among `sent`: it began a run and the
/// run completed (a Start the host took but could not run is listed with
/// its error: a silent failure for the owner).
fn start_ran(state: &Value, sent: &[(String, Command)]) -> Result<(), String> {
    let id = sent
        .iter()
        .find(|(_, c)| matches!(c, Command::Start { .. }))
        .map(|(id, _)| id.clone())
        .ok_or("no Start was sent")?;
    let r = state["capture_requests"]
        .as_array()
        .and_then(|a| a.iter().find(|r| r["id"] == id.as_str()))
        .ok_or_else(|| format!("the host lists no Start {id}: {state}"))?;
    if r["error"].is_null() && r["ended"] == "complete" {
        Ok(())
    } else {
        Err(format!("the Start did not run: {r}"))
    }
}

/// Bridges the desktop and the simulator until the simulator has been idle
/// for half a second; returns what it refused and what the desktop sent.
fn settle(
    session: &strehl_capture::session::Session,
    root: &Path,
    ws: &mut CaptureWorkspace,
    inbox: &TestInbox,
) -> (Vec<String>, Vec<Command>) {
    let mut seen = std::collections::BTreeMap::new();
    let mut sent = Vec::new();
    let mut refused = Vec::new();
    let end = Instant::now() + Duration::from_secs(20);
    let mut quiet = 0;
    while quiet < 25 {
        assert!(Instant::now() < end, "{}", session.state());
        refused.extend(bridge_logged(
            session,
            root,
            ws,
            inbox,
            &mut seen,
            &mut sent,
            |_| true,
        ));
        let s = session.state();
        let idle = s["busy"] == false && s["phase"] != "capturing" && s["phase"] != "starting";
        quiet = if idle { quiet + 1 } else { 0 };
        std::thread::sleep(Duration::from_millis(20));
    }
    (refused, sent)
}

/// Review of the second rework (open point): a Cancel given before the host
/// has started the probe's run sent no Stop, so the run still happened and
/// left its folder. Against the host's own simulator: the request reaches
/// the host after the Cancel; the run is still the desktop's own, stopped if
/// seen running, its folder removed once the host is idle, and the plan's
/// shutter put back.
#[test]
fn a_probe_cancelled_before_its_run_starts_leaves_nothing() {
    let root = tempfile::tempdir().unwrap();
    let (session, _dir, mut ws, inbox) = probe_sent_not_started(root.path());
    ws.cancel_still_probe().unwrap();
    assert!(!ws.still_probe.running());
    // Only now does the request reach the host, which takes the run.
    deliver(&session, &inbox);
    let (refused, _) = settle(&session, root.path(), &mut ws, &inbox);
    assert!(refused.is_empty(), "{refused:?}");
    let state = session.state();
    let runs: Vec<String> = state["capture_requests"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|r| r["run"].as_str().map(str::to_owned))
        .collect();
    assert_eq!(runs.len(), 1, "the probe's one run: {state}");
    assert!(
        !root.path().join(&runs[0]).exists(),
        "its folder is removed once the host is idle"
    );
    assert_eq!(state["exposure"]["shutter"], 393226, "the plan's shutter");
}

/// Review of the second rework (open point): Start pressed straight after
/// such a Cancel either begins the capture or says plainly what it waits
/// for, never fails silently on the host. Then, once the cancelled run has
/// settled, Start begins the capture.
#[test]
fn start_straight_after_a_cancel_begins_or_says_what_it_waits_for() {
    let root = tempfile::tempdir().unwrap();
    let (session, _dir, mut ws, inbox) = probe_sent_not_started(root.path());
    ws.cancel_still_probe().unwrap();
    let s = ws.connection.as_ref().unwrap().snapshot();
    let first = ws.start_capture(&s);
    if let Err(e) = &first {
        let e = format!("{e:#}");
        assert!(
            e.contains("Waiting for the cancelled stillness probe"),
            "{e}"
        );
    }
    let mut sent = Vec::new();
    let mut refused = deliver_logged(&session, &inbox, &mut sent);
    let (more, _) = settle(&session, root.path(), &mut ws, &inbox);
    refused.extend(more);
    assert!(refused.is_empty(), "the host refused nothing: {refused:?}");
    if first.is_ok() {
        // It said nothing: then the capture must have begun.
        start_ran(&session.state(), &sent).unwrap();
        return;
    }
    // Settled: Start now begins the capture.
    let s = ws.connection.as_ref().unwrap().snapshot();
    ws.start_capture(&s).unwrap();
    let mut sent = Vec::new();
    let refused = deliver_logged(&session, &inbox, &mut sent);
    assert!(refused.is_empty(), "{refused:?}");
    settle(&session, root.path(), &mut ws, &inbox);
    start_ran(&session.state(), &sent).unwrap();
}

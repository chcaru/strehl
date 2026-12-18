//! Lane no-drop: the calibration pass's hold request and first lens move
//! (the review's fourth pass: the move made while the hold request was still
//! pending was refused, written only into the error field, and the pass
//! failed 40 s later with "The lens did not reach its position").
//!
//! Each test runs in both suites: with `STREHL_REQUEST_QUEUE` on (the
//! default) it shows the fix; with it `off` it shows main's behaviour.
use super::super::measure::{self, Stage};
use super::super::sweep;
use super::*;
use crate::capture_client::{Connection, TestInbox, outbox};
use serde_json::{Value, json};
use std::time::Instant;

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

/// A ready host with one enabled hold, Heating, whose failure stops a stack
/// (`on_fail`), and the capability to keep holds standing.
fn ready(on_fail: &str) -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"position":32700,
        "plan":{"start":32400,"end":33000,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":86,"shots_per_plane":4,"raw_max_bytes":80000000,
        "lens_travel":{"near":1509,"far":63487},
        "capabilities":{"holds":true,"hold_stand":true,"exposure_tiers":true},
        "holds":{"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true,
            "on_fail":on_fail,"desktop_connected":true}],"active":[],"desktop_requests":[]}})
}

fn workspace(state: Value) -> (tempfile::TempDir, CaptureWorkspace, TestInbox) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let (connection, inbox) = Connection::detached(snapshot(state));
    ws.connection = Some(connection);
    (dir, ws, inbox)
}

fn connection(ws: &CaptureWorkspace) -> &Connection {
    ws.connection.as_ref().unwrap()
}

/// The host's state now, the request in flight answered.
fn host(ws: &CaptureWorkspace, state: Value) {
    connection(ws).replace(snapshot(state));
}

/// A pass at its sweep, as `start_pass` leaves it after its hold request.
fn sweeping(ws: &mut CaptureWorkspace) {
    let now = Instant::now();
    let s = connection(ws).snapshot();
    ws.stand_for_pass(&s).unwrap();
    ws.pass = measure::Pass {
        stage: Stage::Sweep {
            sweep: Box::new(sweep::Sweep::new(
                sweep::window(32700, s.host.lens_travel.range()),
                now,
            )),
            moved: false,
        },
        started: Some(now),
        ..Default::default()
    };
}

fn commands(inbox: &TestInbox) -> Vec<Command> {
    std::iter::from_fn(|| inbox.command().map(|r| r.command)).collect()
}

#[test]
fn the_first_move_made_while_the_hold_request_is_pending_is_sent_after_it() {
    let (_dir, mut ws, inbox) = workspace(ready("stop"));
    sweeping(&mut ws);
    // The hold request went first; nothing has answered it yet.
    assert!(matches!(
        commands(&inbox).as_slice(),
        [Command::HoldStand { names }] if names.is_empty()
    ));
    assert!(connection(&ws).snapshot().pending);
    // The next frame: the sweep's first move.
    ws.poll_tools();
    let s = connection(&ws).snapshot();
    if outbox::on() {
        // It waits behind the hold request, in line, with no error.
        assert_eq!(ws.error, None);
        assert!(
            s.public()["queued_requests"][0]
                .as_str()
                .is_some_and(|w| w.starts_with("focus ")),
            "{}",
            s.public()["queued_requests"]
        );
        assert!(
            commands(&inbox).is_empty(),
            "not before the hold request's answer"
        );
        // The hold request answered: the move goes.
        host(&ws, ready("stop"));
        assert!(matches!(
            commands(&inbox).as_slice(),
            [Command::Focus { .. }]
        ));
        assert_eq!(ws.pass.stage_name(), "sweep");
    } else {
        // Main: refused, written into the error field, never sent again.
        assert_eq!(
            ws.error.as_deref(),
            Some("Wait for the previous control request")
        );
        host(&ws, ready("stop"));
        for _ in 0..5 {
            ws.poll_tools();
        }
        assert!(
            commands(&inbox).is_empty(),
            "main: the first move is lost and the sweep waits for it"
        );
    }
}

#[test]
fn a_stopped_pass_leaves_nothing_waiting_to_fire_later() {
    let (_dir, mut ws, inbox) = workspace(ready("stop"));
    sweeping(&mut ws);
    let _ = commands(&inbox);
    ws.poll_tools();
    ws.stop_calibration();
    host(&ws, ready("stop"));
    ws.poll_tools();
    assert!(
        !commands(&inbox)
            .iter()
            .any(|c| matches!(c, Command::Focus { .. })),
        "no move after the pass was stopped"
    );
    assert!(!connection(&ws).snapshot().pending);
}

#[test]
fn a_hold_request_the_host_refused_stops_the_pass_with_the_reason() {
    for (on_fail, stops) in [("stop", true), ("continue", false)] {
        let (_dir, mut ws, inbox) = workspace(ready(on_fail));
        sweeping(&mut ws);
        let id = ws.pass_requests.stand.clone();
        let _ = commands(&inbox);
        if !outbox::on() {
            assert_eq!(id, None, "main does not follow its hold request");
            continue;
        }
        let id = id.expect("the hold request is followed");
        let why = "Holds are being applied or tested; try again when that is done";
        connection(&ws).answer(&id, Some(why));
        host(&ws, ready(on_fail));
        ws.poll_tools();
        if stops {
            let Stage::Failed(words) = &ws.pass.stage else {
                panic!("the pass went on: {}", ws.pass.stage_name());
            };
            assert!(
                words.starts_with(&format!("Heating: the hold request was not taken: {why}"))
                    && words.contains("if it fails: do not start")
                    && words.ends_with("then calibrate again"),
                "{words}"
            );
            assert_eq!(ws.pass.stopped_in, Some("sweep"));
        } else {
            assert!(ws.pass.running(), "shoot and mark: the pass goes on");
            assert!(
                ws.error
                    .as_deref()
                    .is_some_and(|e| e.contains("goes on unheld")),
                "{:?}",
                ws.error
            );
        }
    }
}

#[test]
fn a_move_the_host_refused_ends_the_pass_at_once_not_after_40_s() {
    let (_dir, mut ws, inbox) = workspace(ready("stop"));
    sweeping(&mut ws);
    let _ = commands(&inbox);
    host(&ws, ready("stop"));
    ws.poll_tools();
    let sent: Vec<_> = std::iter::from_fn(|| inbox.command()).collect();
    assert_eq!(sent.len(), 1, "the first move");
    if !outbox::on() {
        return;
    }
    connection(&ws).answer(&sent[0].id, Some("State changed on another controller"));
    host(&ws, ready("stop"));
    ws.poll_tools();
    let Stage::Failed(words) = &ws.pass.stage else {
        panic!("still {}", ws.pass.stage_name());
    };
    assert!(
        words.starts_with("The camera host did not take focus ")
            && words.ends_with("State changed on another controller")
            && !words.contains("did not reach"),
        "{words}"
    );
}

#[test]
fn stop_goes_ahead_of_waiting_moves_and_takes_them_with_it() {
    let (_dir, ws, inbox) = workspace(ready("stop"));
    let c = connection(&ws);
    let s = c.snapshot();
    c.command(s.request(Command::Focus { target: 32000 }).unwrap())
        .unwrap();
    let second = c.command(s.request(Command::Focus { target: 32100 }).unwrap());
    let stop = c.command(s.request(Command::Stop {}).unwrap());
    if !outbox::on() {
        assert!(second.is_err() && stop.is_err(), "main: both refused");
        return;
    }
    second.unwrap();
    stop.unwrap();
    assert!(matches!(
        commands(&inbox).as_slice(),
        [Command::Focus { target: 32000 }]
    ));
    host(&ws, ready("stop"));
    assert!(
        matches!(commands(&inbox).as_slice(), [Command::Stop {}]),
        "the Stop next; the waiting move is not sent"
    );
    host(&ws, ready("stop"));
    assert!(commands(&inbox).is_empty());
    assert!(!c.snapshot().pending);
}

#[test]
fn a_request_made_behind_another_goes_with_the_revisions_of_its_time() {
    let (_dir, ws, inbox) = workspace(ready("stop"));
    let c = connection(&ws);
    let s = c.snapshot();
    c.command(s.request(Command::HoldStand { names: vec![] }).unwrap())
        .unwrap();
    // Made from the same snapshot: camera revision 4, plan revision 3.
    let behind = s.request(Command::Focus { target: 32000 }).unwrap();
    let id = behind.id.clone();
    if c.command(behind).is_err() {
        assert!(!outbox::on(), "refused only with the switch off");
        return;
    }
    let _ = commands(&inbox);
    // The host's reply to the hold request: revision 5, plan revision 6,
    // caused by this desktop's own request (review finding 1: only such a
    // change is taken; another controller's is not, see below).
    let mut next = ready("stop");
    next["camera_revision"] = json!(5);
    next["plan_revision"] = json!(6);
    next["sequence_id"] = json!(2);
    connection(&ws).answered(snapshot(next));
    let sent = inbox.command().expect("the move");
    assert_eq!(sent.id, id, "the same request");
    assert_eq!(
        (sent.camera_revision, sent.plan_revision, sent.sequence_id),
        (5, 6, 2),
        "the revisions now, the sequence it was made for"
    );
}

/// Review finding 1 (the reviewer's input, `no-drop-review/review-tests.rs`):
/// a request made at plan revision 3 waits behind another; the host answers
/// that one and another controller then moves the plan to 7. The waiting
/// request must go with its own revisions, so the host refuses it as on
/// main ("State changed on another controller").
#[test]
fn a_waiting_request_does_not_take_another_controllers_plan_change() {
    let mut state = ready("stop");
    let (_dir, ws, inbox) = workspace(state.clone());
    let c = connection(&ws);
    let s = c.snapshot();
    c.command(s.request(Command::Mark { start: true }).unwrap())
        .unwrap();
    let second = s.request(Command::Mark { start: false }).unwrap();
    if c.command(second).is_err() {
        assert!(!outbox::on(), "refused only with the switch off");
        return;
    }
    let _ = commands(&inbox);
    // Answered by a poll, not by our own request's reply: plan revision 7.
    state["plan_revision"] = json!(7);
    host(&ws, state);
    let sent = inbox.command().expect("the second request went");
    assert_eq!(
        (sent.camera_revision, sent.plan_revision),
        (4, 3),
        "its own revisions: the host refuses it"
    );
}

/// Review finding 2: a release of a hold is offered while requests wait.
#[test]
fn a_release_is_offered_while_requests_wait() {
    let mut state = ready("stop");
    state["holds"]["active"] = json!([{"name":"Heating","route":"command","state":"held",
        "standing":true}]);
    let mut s = snapshot(state);
    s.pending = true;
    let view = holds::View::read(&s).unwrap();
    let refused = holds::refusal(
        &s,
        &view,
        &holds::Local::default(),
        &holds::HoldIntent::ReleaseStanding,
    );
    if outbox::on() {
        assert_eq!(refused, None);
    } else {
        assert_eq!(
            refused.as_deref(),
            Some("Wait until the camera host answers")
        );
    }
}

/// Review finding 5: a request a calibration's tools make (here the step
/// calibration's switch to single shots) while the pass runs, still waiting
/// when the calibration is stopped, is not sent after the Stop.
#[test]
fn a_tool_request_waiting_when_the_calibration_stops_is_not_sent() {
    let (_dir, mut ws, inbox) = workspace(ready("stop"));
    sweeping(&mut ws);
    let _ = commands(&inbox);
    let s = connection(&ws).snapshot();
    ws.command(&s, Command::PixelShift { shots: 1 });
    ws.stop_calibration();
    host(&ws, ready("stop"));
    ws.poll_tools();
    host(&ws, ready("stop"));
    assert!(
        !commands(&inbox)
            .iter()
            .any(|c| matches!(c, Command::PixelShift { .. })),
        "no tool request after the Stop"
    );
}

/// Review finding 3: the proof plane's base shutter put back while another
/// request is pending (main: refused, the camera kept the highlight
/// shutter, which the next stack takes as its base) goes after it.
#[test]
fn a_shutter_put_back_while_a_request_waits_is_sent() {
    let (_dir, mut ws, inbox) = workspace(ready("stop"));
    let c = connection(&ws);
    let s = c.snapshot();
    c.command(s.request(Command::Mark { start: true }).unwrap())
        .unwrap();
    let _ = commands(&inbox);
    ws.command(
        &s,
        Command::Exposure {
            iso: 100,
            shutter: 65544,
        },
    );
    host(&ws, ready("stop"));
    let sent = commands(&inbox);
    if outbox::on() {
        assert!(matches!(
            sent.as_slice(),
            [Command::Exposure { shutter: 65544, .. }]
        ));
    } else {
        assert!(sent.is_empty(), "main: refused, never sent");
        assert_eq!(
            ws.error.as_deref(),
            Some("Wait for the previous control request")
        );
    }
}

/// Second review, finding A: a release the owner asks for while a pass runs,
/// still waiting when the calibration is stopped, is sent: a release is
/// never the pass's. An ordinary request of the owner's taken out of the
/// line then is said on the workspace's line, not only in the log.
#[test]
fn a_release_waiting_when_the_calibration_stops_is_sent() {
    let mut state = ready("stop");
    state["holds"]["active"] = json!([{"name":"Heating","route":"command","state":"held",
        "standing":true}]);
    let (_dir, mut ws, inbox) = workspace(state.clone());
    sweeping(&mut ws);
    let _ = commands(&inbox);
    let s = connection(&ws).snapshot();
    // The owner, during the pass: Release standing, and a mark.
    ws.command(&s, Command::Mark { start: true });
    ws.command(&s, Command::HoldReleaseStanding {});
    ws.stop_calibration();
    if outbox::on() {
        assert_eq!(
            ws.error.as_deref(),
            Some("Not sent, as the calibration ended: mark {\"start\":true}")
        );
    }
    host(&ws, state.clone());
    ws.poll_tools();
    host(&ws, state);
    let sent = commands(&inbox);
    if outbox::on() {
        assert!(
            sent.iter()
                .any(|c| matches!(c, Command::HoldReleaseStanding {})),
            "the release went: {sent:?}"
        );
        assert!(
            !sent.iter().any(|c| matches!(c, Command::Mark { .. })),
            "nothing that moves after the Stop: {sent:?}"
        );
    }
}

/// Second review, note D; third look, T1: the words name the next step and
/// where the setting really is: a hold made here on its row; any other in
/// the holds file on the camera host, by its key and present value (the
/// desktop's own holds file carries only programs).
#[test]
fn a_refused_hold_request_says_what_to_do() {
    let mut state = ready("stop");
    let file = holds::View::read(&snapshot(state.clone())).unwrap();
    assert_eq!(
        stand_next_step(Some(&file)),
        "Put the hold right, or set on_fail to continue (now stop, in the holds file on the camera host), then calibrate again"
    );
    state["holds"]["entries"][0]["defined"] = json!("ui");
    let here = holds::View::read(&snapshot(state.clone())).unwrap();
    assert_eq!(
        stand_next_step(Some(&here)),
        "Put the hold right, or tick \u{201c}If it fails, shoot and mark the stack\u{201d} in its settings, then calibrate again"
    );
    // One of each.
    state["holds"]["entries"] = json!([
        {"name":"Heating","route":"command","on":"desktop","enabled":true,"on_fail":"stop","defined":"file"},
        {"name":"Fan","route":"ask","enabled":true,"on_fail":"stop","defined":"ui"}]);
    let both = holds::View::read(&snapshot(state)).unwrap();
    assert_eq!(
        stand_next_step(Some(&both)),
        "Put the hold right, or for a hold made here tick \u{201c}If it fails, shoot and mark the stack\u{201d} in its settings, and for any other set on_fail to continue (now stop, in the holds file on the camera host), then calibrate again"
    );
    for words in [
        stand_next_step(Some(&file)),
        stand_next_step(Some(&both)),
        stand_next_step(None),
    ] {
        assert!(!words.contains('\u{2014}'), "no em dash: {words}");
    }
}

/// Third look, T4: a release made while a pass runs carries no pass's
/// number (`send_in_order`), and an ordinary request does; so neither guard
/// alone is all that keeps a release.
#[test]
fn a_release_made_during_a_pass_carries_no_pass_number() {
    let (_dir, mut ws, inbox) = workspace(ready("stop"));
    sweeping(&mut ws);
    let _ = commands(&inbox);
    let s = connection(&ws).snapshot();
    ws.command(&s, Command::HoldReleaseStanding {});
    ws.command(&s, Command::Mark { start: true });
    if !outbox::on() {
        return;
    }
    let epoch = ws.pass_requests.epoch;
    assert_eq!(
        connection(&ws).snapshot().outbox.owners(),
        [None, Some(epoch)],
        "the release first and unowned, the mark the pass's"
    );
}

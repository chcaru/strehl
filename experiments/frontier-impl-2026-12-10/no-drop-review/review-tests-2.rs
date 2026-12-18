//! Review of lane no-drop, second pass: can a queued request still go out
//! stamped past another controller's change? Included only while the review
//! runs (a `#[path]` module in `capture-client.rs`, never committed there).
use super::*;
use serde_json::json;
use strehl_capture::session::Command;

fn state(camera: u64, plan: u64) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        ..Default::default()
    };
    s.set_state(json!({"camera_revision":camera,"plan_revision":plan,"sequence_id":2,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":1000}));
    s
}

/// This desktop's A, then another controller's B, C queued (made at 3)
/// behind A. The host's reply to A shows plan 4; B moves the plan to 5
/// before C goes. C must not go out at 5 (the host is at 5: it would pass).
#[test]
fn review2_own_change_then_another_controller() {
    if !outbox::on() {
        return;
    }
    let (c, inbox) = Connection::detached(state(4, 3));
    let s = c.snapshot();
    c.command(s.request(Command::Mark { start: true }).unwrap()).unwrap();
    c.command(s.request(Command::Mark { start: false }).unwrap()).unwrap();
    let a = inbox.command().unwrap();
    // B is seen first by a poll (plan 5), then A's reply arrives (plan 4 is
    // what A caused, but the host is already at 5 by the time C goes).
    c.replace(state(4, 5));
    let early = inbox.command();
    eprintln!("review2 A-then-B: A made at {}, anything sent on the poll: {:?}", a.plan_revision,
        early.as_ref().map(|r| r.plan_revision));
    if early.is_none() {
        c.answered(state(4, 5));
    }
    let sent = early.or_else(|| inbox.command()).expect("C went");
    eprintln!("review2 A-then-B: C (made at 3) went at plan revision {}", sent.plan_revision);
    assert_ne!(sent.plan_revision, 5, "stamped past another controller's change");
}

/// The host's reply to A itself shows another controller's change folded
/// in (A caused 4, B made it 5 before the reply was read): C must keep 3.
#[test]
fn review2_reply_already_past_another_change() {
    if !outbox::on() {
        return;
    }
    let (c, inbox) = Connection::detached(state(4, 3));
    let s = c.snapshot();
    c.command(s.request(Command::Mark { start: true }).unwrap()).unwrap();
    c.command(s.request(Command::Mark { start: false }).unwrap()).unwrap();
    let _a = inbox.command().unwrap();
    c.answered(state(4, 5));
    let sent = inbox.command().expect("C went");
    eprintln!("review2 reply-past-B: C (made at 3) went at plan revision {}", sent.plan_revision);
}

/// B before A: another controller's change lands (plan 4) before this
/// desktop's A (made at 3) is answered; A is refused by the host, and C
/// (made at 3) must keep 3.
#[test]
fn review2_another_controller_first() {
    if !outbox::on() {
        return;
    }
    let (c, inbox) = Connection::detached(state(4, 3));
    let s = c.snapshot();
    let a = s.request(Command::Mark { start: true }).unwrap();
    let a_id = a.id.clone();
    c.command(a).unwrap();
    c.command(s.request(Command::Mark { start: false }).unwrap()).unwrap();
    let _a = inbox.command().unwrap();
    c.answer(&a_id, Some("State changed on another controller; review the current values and try again"));
    c.replace(state(4, 4));
    let sent = inbox.command().expect("C went");
    eprintln!("review2 B-first: C (made at 3) went at plan revision {}", sent.plan_revision);
    assert_eq!(sent.plan_revision, 3);
}

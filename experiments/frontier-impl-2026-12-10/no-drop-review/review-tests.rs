//! Review of lane no-drop: a request queued behind another goes out with the
//! revisions of the state as it is when it goes, so a plan change made in the
//! meantime by another controller (a phone, a second desktop) no longer stops
//! it. Included only while the review runs (a `#[path]` module in
//! `capture-client.rs`, never committed there).
use super::*;
use serde_json::json;
use strehl_capture::session::Command;

fn state(plan_revision: u64) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        ..Default::default()
    };
    s.set_state(json!({"camera_revision":4,"plan_revision":plan_revision,"sequence_id":2,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":1000}));
    s
}

#[test]
fn review_a_queued_request_takes_a_plan_change_it_never_saw() {
    if !outbox::on() {
        return;
    }
    let (c, inbox) = Connection::detached(state(3));
    let s = c.snapshot();
    // The owner's first edit goes out; the second waits behind it, made
    // against plan revision 3.
    c.command(s.request(Command::Mark { start: true }).unwrap()).unwrap();
    let second = s.request(Command::Mark { start: false }).unwrap();
    assert_eq!(second.plan_revision, 3);
    c.command(second).unwrap();
    let first = inbox.command().expect("the first request went");
    eprintln!("review: first sent with plan revision {}", first.plan_revision);
    // The host answers the first (revision 4) and another controller then
    // changes the plan (revision 7) before the client takes the second.
    c.replace(state(7));
    let sent = inbox.command().expect("the second request went");
    eprintln!(
        "review: the queued request made against plan revision 3 went out with plan revision {}",
        sent.plan_revision
    );
    assert_eq!(sent.plan_revision, 7, "the host's stale-plan check cannot refuse it");
}

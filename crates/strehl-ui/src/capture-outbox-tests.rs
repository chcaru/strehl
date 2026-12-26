//! Lane no-drop: the line of requests waiting for the camera host.
use super::*;

fn item(key: &str, kind: Kind, owner: Option<u64>, since: Instant) -> Waiting<String> {
    Waiting {
        work: key.to_owned(),
        kind,
        key: key.to_owned(),
        id: Some(format!("id-{key}")),
        owner,
        since,
        words: key.to_owned(),
        behind: true,
    }
}

fn order(o: &Outbox<String>) -> Vec<String> {
    o.listed()
}

#[test]
fn the_switch_is_off_only_for_off() {
    assert!(!off(None));
    assert!(!off(Some("")));
    assert!(!off(Some("on")));
    assert!(off(Some("off")));
    assert!(off(Some(" OFF ")));
}

#[test]
fn requests_wait_in_order_and_go_in_order() {
    let now = Instant::now();
    let mut o = Outbox::default();
    for k in ["stand", "move-a", "move-b"] {
        assert_eq!(
            o.push(item(k, Kind::Ordinary, None, now)),
            Ok((true, vec![]))
        );
    }
    assert_eq!(order(&o), ["stand", "move-a", "move-b"]);
    let mut went = Vec::new();
    while let (Some(w), late) = o.next(now) {
        assert!(late.is_empty());
        went.push(w.work);
    }
    assert_eq!(went, ["stand", "move-a", "move-b"]);
    assert!(o.is_empty());
}

#[test]
fn stop_pause_and_releases_go_first_and_stop_takes_the_ordinary_with_it() {
    let now = Instant::now();
    let mut o = Outbox::default();
    o.push(item("move-a", Kind::Ordinary, Some(1), now))
        .unwrap();
    o.push(item("move-b", Kind::Ordinary, None, now)).unwrap();
    o.push(item("release", Kind::First, None, now)).unwrap();
    o.push(item("pause", Kind::First, None, now)).unwrap();
    // Behind the release, ahead of the moves.
    assert_eq!(order(&o), ["release", "pause", "move-a", "move-b"]);
    let (kept, taken) = o.push(item("stop", Kind::Stop, None, now)).unwrap();
    assert!(kept);
    assert_eq!(
        taken.iter().map(|t| t.words.as_str()).collect::<Vec<_>>(),
        ["move-a", "move-b"]
    );
    assert_eq!(order(&o), ["release", "pause", "stop"]);
    // Each caller has its answer: not sent, and why.
    assert_eq!(
        o.outcome("id-move-a"),
        Some(Some("Not sent: Stop was asked for first"))
    );
    assert_eq!(o.outcome("id-stop"), None, "not answered yet");
    // An ordinary request made after the Stop waits behind it.
    o.push(item("after", Kind::Ordinary, None, now)).unwrap();
    assert_eq!(order(&o), ["release", "pause", "stop", "after"]);
}

#[test]
fn the_same_request_twice_in_a_row_waits_once() {
    let now = Instant::now();
    let mut o = Outbox::default();
    assert_eq!(
        o.push(item("move", Kind::Ordinary, Some(3), now)),
        Ok((true, vec![]))
    );
    assert_eq!(
        o.push(item("move", Kind::Ordinary, Some(3), now)),
        Ok((false, vec![]))
    );
    // Another pass's, or after another request: kept.
    assert_eq!(
        o.push(item("move", Kind::Ordinary, Some(4), now)),
        Ok((true, vec![]))
    );
    o.push(item("other", Kind::Ordinary, None, now)).unwrap();
    assert_eq!(
        o.push(item("move", Kind::Ordinary, Some(4), now)),
        Ok((true, vec![]))
    );
    assert_eq!(o.len(), 4);
}

#[test]
fn a_full_line_refuses_with_words() {
    let now = Instant::now();
    let mut o = Outbox::default();
    for i in 0..MAX_WAITING {
        o.push(item(&format!("m{i}"), Kind::Ordinary, None, now))
            .unwrap();
    }
    let e = o
        .push(item("one-more", Kind::Ordinary, None, now))
        .unwrap_err();
    assert!(e.contains("are waiting for the camera host already"), "{e}");
    assert_eq!(o.len(), MAX_WAITING);
}

#[test]
fn a_request_that_waited_too_long_is_not_sent_and_its_caller_is_told() {
    let now = Instant::now();
    let mut o = Outbox::default();
    o.push(item("old", Kind::Ordinary, None, now)).unwrap();
    o.push(item("new", Kind::Ordinary, None, now + MAX_AGE))
        .unwrap();
    let (next, late) = o.next(now + MAX_AGE + Duration::from_secs(1));
    assert_eq!(next.map(|w| w.work).as_deref(), Some("new"));
    assert_eq!(late.len(), 1);
    assert_eq!(late[0].words, "old");
    assert!(
        o.outcome("id-old")
            .flatten()
            .is_some_and(|w| w.starts_with("Not sent: it waited over 30 s"))
    );
}

#[test]
fn a_pass_that_ended_takes_its_requests_back() {
    let now = Instant::now();
    let mut o = Outbox::default();
    o.push(item("pass-move", Kind::Ordinary, Some(7), now))
        .unwrap();
    o.push(item("owner-click", Kind::Ordinary, None, now))
        .unwrap();
    o.push(item("pass-light", Kind::Ordinary, Some(7), now))
        .unwrap();
    o.push(item("next-pass", Kind::Ordinary, Some(8), now))
        .unwrap();
    let dropped = o.drop_owner(7, "the calibration ended");
    assert_eq!(
        dropped.iter().map(|d| d.words.as_str()).collect::<Vec<_>>(),
        ["pass-move", "pass-light"]
    );
    assert_eq!(order(&o), ["owner-click", "next-pass"]);
    assert_eq!(
        o.outcome("id-pass-light"),
        Some(Some("Not sent: the calibration ended"))
    );
}

#[test]
fn answers_are_kept_by_id_the_newest_first() {
    let mut o: Outbox<String> = Outbox::default();
    o.answer(Some("a"), None);
    o.answer(Some("b"), Some("refused".into()));
    o.answer(None, Some("no id: not kept".into()));
    assert_eq!(o.outcome("a"), Some(None));
    assert_eq!(o.outcome("b"), Some(Some("refused")));
    assert_eq!(o.outcome("c"), None);
    for i in 0..100 {
        o.answer(Some(&format!("x{i}")), None);
    }
    assert_eq!(o.outcome("a"), None, "only the newest are kept");
    assert_eq!(o.outcome("x99"), Some(None));
}

#[test]
fn each_hold_request_of_the_host_is_logged_once() {
    let mut o: Outbox<String> = Outbox::default();
    let state = serde_json::json!({"holds":{"desktop_requests":[
        {"id":4,"action":"hold","name":"Heating"},{"id":5,"action":"confirm","name":"Heating"}]}});
    assert_eq!(
        o.new_hold_requests(&state),
        [
            "hold request 4 from the host: hold Heating",
            "hold request 5 from the host: confirm Heating"
        ]
    );
    assert!(o.new_hold_requests(&state).is_empty());
    assert!(o.new_hold_requests(&serde_json::json!({})).is_empty());
}

#[test]
fn a_command_in_words() {
    assert_eq!(
        words(&Command::Focus { target: 61987 }),
        r#"focus {"target":61987}"#
    );
    assert_eq!(words(&Command::Stop {}), "stop");
    assert_eq!(
        words(&Command::HoldStand { names: Vec::new() }),
        r#"hold_stand {"names":[]}"#
    );
    let long = words(&Command::HoldOrder {
        names: (0..40).map(|i| format!("hold-{i}")).collect(),
    });
    assert!(
        long.ends_with("...") && long.chars().count() == 120,
        "{long}"
    );
    assert_eq!(kind_of(&Command::Stop {}), Kind::Stop);
    assert_eq!(kind_of(&Command::Pause {}), Kind::First);
    assert_eq!(kind_of(&Command::HoldReleaseStanding {}), Kind::First);
    assert_eq!(
        kind_of(&Command::HoldReleaseNow {
            name: "Heating".into()
        }),
        Kind::First
    );
    assert_eq!(
        kind_of(&Command::HoldStand { names: vec![] }),
        Kind::Ordinary
    );
    assert_eq!(
        kind_of(&Command::Start {
            keep_power_on: false
        }),
        Kind::Ordinary
    );
}

/// Review finding 4: the log's own file, turned over past its size, flushed
/// on request; written by its own thread (here a test path, never this
/// machine's LOCALAPPDATA).
#[test]
fn the_log_file_keeps_the_last_lines_and_turns_over() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("logs").join("capture-requests.log");
    let (tx, rx) = std::sync::mpsc::sync_channel(LOG_QUEUE);
    let writer = {
        let path = path.clone();
        std::thread::spawn(move || write_log(&rx, &path, 200))
    };
    for i in 0..20 {
        tx.send(LogMsg::Line(format!("line {i:02} of the request log")))
            .unwrap();
    }
    let (ack, done) = std::sync::mpsc::sync_channel(1);
    tx.send(LogMsg::Flush(ack)).unwrap();
    done.recv_timeout(Duration::from_secs(60)).expect("flushed");
    tx.send(LogMsg::Line("the last line".into())).unwrap();
    drop(tx);
    writer.join().unwrap();
    let now = std::fs::read_to_string(&path).unwrap();
    let before = std::fs::read_to_string(path.with_file_name("capture-requests.1.log")).unwrap();
    assert!(now.ends_with("the last line\n"), "{now:?}");
    assert!(before.contains("line 19 of the request log"), "{before:?}");
    assert!(!before.contains("the last line"));
    assert!(std::fs::metadata(&path).unwrap().len() <= 200 + 40);
}

/// Review finding 1: a request made at the revisions this desktop's last
/// request was made at goes with the revisions that request caused only
/// while the host's state still shows them; a change seen since (another
/// controller's) leaves it its own.
#[test]
fn a_waiting_request_takes_only_this_desktops_own_change() {
    use super::super::{Snapshot, Work, take_waiting};
    use std::sync::Mutex;
    let request = |camera, plan| strehl_capture::session::CommandRequest {
        id: "req-0123456789".into(),
        camera_revision: camera,
        plan_revision: plan,
        sequence_id: 2,
        command: Command::Mark { start: false },
    };
    let state = |camera: u64, plan: u64| {
        let mut s = Snapshot::default();
        s.set_state(
            serde_json::json!({"camera_revision":camera,"plan_revision":plan,"sequence_id":2,
            "phase":"ready","connected":true,"busy":false,"editable":true}),
        );
        s
    };
    let wait = |s: &mut Snapshot| {
        s.outbox
            .push(Waiting {
                work: Work::Command(request(4, 3)),
                kind: Kind::Ordinary,
                key: "mark".into(),
                id: Some("req-0123456789".into()),
                owner: None,
                since: Instant::now(),
                words: "mark".into(),
                behind: true,
            })
            .unwrap();
        s.outbox.own = Some(((4, 3), (5, 6)));
    };
    let sent = |s: Snapshot| match take_waiting(&Mutex::new(s)) {
        Some(Work::Command(r)) => (r.camera_revision, r.plan_revision),
        _ => panic!("nothing taken"),
    };
    // The host still shows what this desktop's request caused: taken.
    let mut s = state(5, 6);
    wait(&mut s);
    assert_eq!(sent(s), (5, 6));
    // A poll since shows plan revision 7: its own, for the host to refuse.
    let mut s = state(5, 7);
    wait(&mut s);
    assert_eq!(sent(s), (4, 3));
}

/// Second review, finding A: a pass's end never takes out a Stop, a Pause or
/// a release, even one that carries the pass's number.
#[test]
fn a_pass_end_never_takes_out_a_release_or_a_stop() {
    let now = Instant::now();
    let mut o = Outbox::default();
    o.push(item("pass-move", Kind::Ordinary, Some(7), now))
        .unwrap();
    o.push(item("release", Kind::First, Some(7), now)).unwrap();
    let dropped = o.drop_owner(7, "the calibration ended");
    assert_eq!(
        dropped.iter().map(|d| d.words.as_str()).collect::<Vec<_>>(),
        ["pass-move"]
    );
    assert_eq!(order(&o), ["release"]);
}

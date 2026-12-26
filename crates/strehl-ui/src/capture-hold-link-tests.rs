//! Lane no-drop: the leaving heartbeat (`STREHL_HOLD_LEAVING`).
use super::*;
use std::sync::atomic::AtomicBool;

/// A poster that records what it was asked to post.
fn recorder() -> (Poster, Arc<Mutex<Vec<Command>>>) {
    let posted = Arc::new(Mutex::new(Vec::new()));
    let seen = posted.clone();
    let poster: Poster = Arc::new(move |_: &Observed, command: Command| {
        seen.lock().unwrap().push(command);
        Ok(())
    });
    (poster, posted)
}

fn heartbeat(names: &[&str]) -> Command {
    Command::HoldDesktop {
        names: names.iter().map(|n| (*n).to_owned()).collect(),
        desktop: Some("desk-0123456789abcdef".into()),
    }
}

fn wait(done: &AtomicBool) {
    let end = Instant::now() + Duration::from_secs(60);
    while !done.load(Ordering::Acquire) {
        assert!(Instant::now() < end, "the leaving heartbeat was not posted");
        std::thread::sleep(Duration::from_millis(5));
    }
}

fn names_of(c: &Command) -> Option<(Vec<String>, Option<String>)> {
    match c {
        Command::HoldDesktop { names, desktop } => Some((names.clone(), desktop.clone())),
        _ => None,
    }
}

#[test]
fn the_switch_is_off_only_for_off() {
    assert!(!leaving_off(None));
    assert!(!leaving_off(Some("on")));
    assert!(leaving_off(Some("off")));
    assert!(leaving_off(Some(" Off ")));
}

#[test]
fn a_close_posts_one_heartbeat_with_no_holds_then_the_agents_are_held_back() {
    let (inner, posted) = recorder();
    let link = HoldLink::new(inner, false, true);
    let poster = link.poster();
    let seen = Observed::default();
    // Before the host knows this desktop, nothing to say.
    assert!(link.begin_leaving().is_none());
    poster(&seen, heartbeat(&["Heating"])).unwrap();
    let done = link.begin_leaving().expect("posted");
    wait(&done);
    // The agent's next heartbeats are not posted: it cannot list its holds
    // again after the leaving one.
    poster(&seen, heartbeat(&["Heating"])).unwrap();
    poster(&seen, heartbeat(&["Heating"])).unwrap();
    // Answers still go (a give-back still under way is not held back).
    poster(
        &seen,
        Command::HoldResult {
            request: 3,
            outcome: "released".into(),
            detail: None,
            desktop: Some("desk-0123456789abcdef".into()),
        },
    )
    .unwrap();
    let posted = posted.lock().unwrap();
    let beats: Vec<_> = posted.iter().filter_map(names_of).collect();
    assert_eq!(
        beats,
        [
            (
                vec!["Heating".to_owned()],
                Some("desk-0123456789abcdef".to_owned())
            ),
            (Vec::new(), Some("desk-0123456789abcdef".to_owned())),
        ],
        "one heartbeat with the holds, then one with none, from the same desktop"
    );
    assert!(matches!(posted.last(), Some(Command::HoldResult { .. })));
}

#[test]
fn off_posts_nothing_at_a_close() {
    let (inner, posted) = recorder();
    let link = HoldLink::new(inner, true, false);
    link.poster()(&Observed::default(), heartbeat(&["Heating"])).unwrap();
    assert!(link.begin_leaving().is_none());
    assert_eq!(posted.lock().unwrap().len(), 1);
}

#[test]
fn a_desktop_still_running_after_leaving_lists_its_holds_again() {
    let (inner, posted) = recorder();
    let link = HoldLink::new(inner, false, true);
    let poster = link.poster();
    poster(&Observed::default(), heartbeat(&["Heating"])).unwrap();
    wait(&link.begin_leaving().unwrap());
    // The close was cancelled: once REVOKE_AFTER has passed, the agent's
    // heartbeat goes again.
    *link.order.lock().unwrap() = Some(Instant::now() - REVOKE_AFTER - Duration::from_secs(1));
    poster(&Observed::default(), heartbeat(&["Heating"])).unwrap();
    poster(&Observed::default(), heartbeat(&["Heating"])).unwrap();
    let beats: Vec<_> = posted.lock().unwrap().iter().filter_map(names_of).collect();
    assert_eq!(beats.len(), 4, "{beats:?}");
    assert!(beats[2].0 == ["Heating"] && beats[3].0 == ["Heating"]);
    assert!(link.order.lock().unwrap().is_none());
}

#[test]
fn a_heartbeat_under_way_lands_before_the_leaving_one() {
    // The agent's heartbeat takes 200 ms to post; the close starts leaving
    // while it is under way. The leaving one must land after it.
    let posted = Arc::new(Mutex::new(Vec::new()));
    let seen = posted.clone();
    let slow: Poster = Arc::new(move |_: &Observed, command: Command| {
        if let Command::HoldDesktop { names, .. } = &command
            && !names.is_empty()
        {
            std::thread::sleep(Duration::from_millis(200));
        }
        seen.lock().unwrap().push(command);
        Ok(())
    });
    let link = HoldLink::new(slow, false, true);
    let poster = link.poster();
    poster(&Observed::default(), heartbeat(&["Heating"])).unwrap();
    let agent = {
        let poster = poster.clone();
        std::thread::spawn(move || poster(&Observed::default(), heartbeat(&["Heating"])).unwrap())
    };
    std::thread::sleep(Duration::from_millis(50));
    wait(&link.begin_leaving().unwrap());
    agent.join().unwrap();
    let beats: Vec<_> = posted.lock().unwrap().iter().filter_map(names_of).collect();
    assert!(
        beats.last().is_some_and(|(n, _)| n.is_empty()),
        "the leaving heartbeat is the last: {beats:?}"
    );
}

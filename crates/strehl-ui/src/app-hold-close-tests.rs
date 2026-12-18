//! Lane hold-close (review: no unit test covered the desktop side): the
//! close's wait for the holds it gives back, the second close, the log words
//! and the off value.
use super::HoldClose;
use crate::capture_client::{HoldCloseState as S, hold_close_off};
use std::time::{Duration, Instant};

fn heating(now: Instant) -> HoldClose {
    HoldClose::begin(
        Some((vec!["Heating".to_owned()], Duration::from_secs(20))),
        now,
    )
}

#[test]
fn nothing_to_give_back_waits_for_nothing() {
    let now = Instant::now();
    let mut c = HoldClose::begin(None, now);
    assert!(!c.waiting());
    assert_eq!(c.step(S::Waiting, now), (false, None));
    assert_eq!(c.closed_again(), None);
}

#[test]
fn the_close_waits_until_the_host_has_it_then_says_so_once() {
    let now = Instant::now();
    let mut c = heating(now);
    assert!(c.waiting());
    assert_eq!(
        c.step(S::Waiting, now + Duration::from_secs(5)),
        (true, None)
    );
    assert_eq!(
        c.step(S::Confirmed, now + Duration::from_secs(6)),
        (
            false,
            Some("hold close: Heating: given back; the host has it".to_owned())
        )
    );
    assert!(!c.waiting());
    assert_eq!(
        c.step(S::Waiting, now + Duration::from_secs(7)),
        (false, None)
    );
}

#[test]
fn an_unconfirmed_close_goes_on_at_once() {
    let now = Instant::now();
    let mut c = heating(now);
    assert_eq!(
        c.step(S::Unconfirmed, now),
        (
            false,
            Some(
                "hold close: Heating: not confirmed (a release failed or the host was not told)"
                    .to_owned()
            )
        )
    );
}

#[test]
fn the_close_waits_no_longer_than_its_limit() {
    let now = Instant::now();
    let mut c = heating(now);
    assert_eq!(
        c.step(S::Waiting, now + Duration::from_millis(19_999)),
        (true, None)
    );
    assert_eq!(
        c.step(S::Waiting, now + Duration::from_secs(20)),
        (
            false,
            Some("hold close: Heating: not confirmed in time".to_owned())
        )
    );
}

#[test]
fn a_second_close_closes_at_once() {
    let now = Instant::now();
    let mut c = heating(now);
    assert_eq!(
        c.closed_again().as_deref(),
        Some("hold close: closed again before it was confirmed")
    );
    assert!(!c.waiting());
    assert_eq!(c.step(S::Waiting, now), (false, None));
    assert_eq!(c.closed_again(), None, "said once");
}

#[test]
fn a_close_that_waited_only_for_a_release_under_way_says_so() {
    let now = Instant::now();
    let mut c = HoldClose::begin(Some((Vec::new(), Duration::from_secs(20))), now);
    assert!(c.waiting());
    assert_eq!(
        c.step(S::Confirmed, now).1.as_deref(),
        Some("hold close: a release under way: given back; the host has it")
    );
}

#[test]
fn only_off_turns_the_close_off() {
    for v in ["off", "OFF", "Off", " off "] {
        assert!(hold_close_off(Some(v)), "{v:?}");
    }
    for v in [
        None,
        Some(""),
        Some("on"),
        Some("0"),
        Some("false"),
        Some("offf"),
    ] {
        assert!(!hold_close_off(v), "{v:?}");
    }
}

#[test]
fn a_workspace_with_no_connection_waits_for_nothing() {
    let tmp = tempfile::tempdir().unwrap();
    let ws = crate::capture_workspace::CaptureWorkspace::new(Some(tmp.path().join("capture.json")));
    assert!(ws.begin_close_holds().is_none());
    assert_eq!(ws.close_holds_state(), S::Confirmed);
    // Lane no-drop: and no leaving heartbeat to post.
    assert!(ws.begin_leaving().is_none());
}

/// Lane no-drop: the leaving step comes only after the give-back, the close
/// waits for it while it is under way, and a second close closes at once.
#[test]
fn the_leaving_step_follows_the_give_back_and_a_second_close_skips_it() {
    use std::sync::{Arc, atomic::AtomicBool};
    let now = Instant::now();
    let mut c = heating(now);
    // Not before the give-back is over (L1).
    assert!(c.waiting());
    assert!(!c.step(S::Confirmed, now).0);
    assert!(!c.waiting(), "nothing under way yet");
    // The leaving heartbeat under way: the close waits for it.
    c.leaving = Some((
        Arc::new(AtomicBool::new(false)),
        now + Duration::from_secs(3),
    ));
    assert!(c.waiting());
    // Closed again: at once.
    assert_eq!(
        c.closed_again(),
        None,
        "the give-back was over: nothing to say"
    );
    assert!(!c.waiting());
}

use super::*;
use serde_json::json;

fn snapshot(holds: Value, capability: bool) -> Snapshot {
    let mut s = Snapshot::default();
    s.set_state(json!({
        "camera_revision": 1, "plan_revision": 1, "sequence_id": 1,
        "capabilities": {"holds": capability},
        "holds": holds,
    }));
    s
}
fn holds() -> Value {
    json!({
        "entries": [
            {"name":"Heating","route":"command","on":"host","enabled":true,"settle_s":120,"max_minutes":90,"on_fail":"stop","when":"always"},
            {"name":"Fan","route":"command","on":"desktop","enabled":true,"settle_s":0,"max_minutes":30,"on_fail":"continue","desktop_connected":false},
            {"name":"Fridge","route":"ask","line":"Fridge off?","enabled":true,"settle_s":0,"max_minutes":90,"on_fail":"stop"},
        ],
        "active": [{"name":"Heating","route":"command","state":"held","test":false,"until_unix_ms": 1_800_000_000_000u64}],
        "alerts": [{"name":"Fan","message":"Fan could not be released: exit 4"}],
        "reminders": ["Fridge"],
        "confirmed": ["Fridge"],
        "plan": {"settle_s": 120, "caps": [{"name":"Heating","after_plane":212,"planned":300,"message":"Heating will be released after plane 212 of 300"}]},
        "schedule_warnings": ["Fan is run by a desktop: if none is connected at the start, it fails (the stack is shot and marked)"],
    })
}

#[test]
fn a_host_without_holds_shows_nothing() {
    assert!(View::read(&snapshot(holds(), false)).is_none());
    let empty = View::read(&snapshot(json!({"entries": []}), true)).unwrap();
    assert!(!empty.shown(), "step 10: nothing outside the rig settings");
    assert!(schedule_warnings(&snapshot(json!({"entries": []}), true)).is_empty());
}

#[test]
fn the_view_reads_the_hosts_holds() {
    let v = View::read(&snapshot(holds(), true)).unwrap();
    assert_eq!(v.entries.len(), 3);
    assert!(v.shown());
    assert_eq!(v.caps, ["Heating will be released after plane 212 of 300"]);
    assert_eq!(v.alerts[0].0, "Fan");
    assert_eq!(v.reminders, ["Fridge"]);
    assert_eq!(v.asks().count(), 1);
    assert_eq!(v.settle_s, 120);
    assert_eq!(
        held_line(&v.active[0]),
        format!("Heating held until {}", clock_at(1_800_000_000_000))
    );
    assert!(route_words(&v.entries[1]).contains("none connected"));
    assert!(route_words(&v.entries[2]).starts_with("by hand"));
    assert_eq!(schedule_warnings(&snapshot(holds(), true)).len(), 1);
}

/// Lane linux: the host's notice that its timer watchdog has not run is
/// shown as the in-job notice is, also with no hold listed; none without it.
#[test]
fn the_hosts_timer_watchdog_notice_is_shown() {
    let text = strehl_capture::hold::WATCHDOG_TIMER_ABSENT;
    let mut h = holds();
    h["watchdog_warning"] = json!(text);
    assert_eq!(View::read(&snapshot(h, true)).unwrap().notices(), [text]);
    let only = View::read(&snapshot(
        json!({"entries": [], "watchdog_warning": text}),
        true,
    ))
    .unwrap();
    assert!(only.shown());
    // Control: without the field, no notice.
    assert!(
        View::read(&snapshot(holds(), true))
            .unwrap()
            .notices()
            .is_empty()
    );
}

#[test]
fn intents_become_hold_commands_by_name_only() {
    let v = View::read(&snapshot(holds(), true)).unwrap();
    assert!(command(&v, HoldIntent::Earlier("Heating".into())).is_none());
    match command(&v, HoldIntent::Earlier("Fridge".into())).unwrap() {
        Command::HoldOrder { names } => assert_eq!(names, ["Heating", "Fridge", "Fan"]),
        other => panic!("{other:?}"),
    }
    match command(&v, HoldIntent::Tick("Fridge".into(), false)).unwrap() {
        Command::HoldConfirm { names } => assert!(names.is_empty()),
        other => panic!("{other:?}"),
    }
    match command(&v, HoldIntent::Tick("Other".into(), true)).unwrap() {
        Command::HoldConfirm { names } => assert_eq!(names, ["Fridge", "Other"]),
        other => panic!("{other:?}"),
    }
    assert!(matches!(
        command(&v, HoldIntent::ReleaseNow("Heating".into())),
        Some(Command::HoldReleaseNow { .. })
    ));
}

/// Lane c8b: the form makes only `ask` and `outlet` holds, and says what
/// is wrong in words; a hold made here goes to the host as `hold_define`.
#[test]
fn the_form_makes_ask_and_outlet_holds_and_says_what_is_wrong() {
    let mut form = Form::new();
    // Failing inputs first.
    assert!(form.draft().is_err(), "no name");
    form.name = "Fan".into();
    form.settle = "ten".into();
    assert_eq!(form.draft().unwrap_err(), "The settle is a whole number");
    form.settle = "30".into();
    form.route = "command".into();
    assert!(form.draft().is_err(), "never a command");
    form.route = "outlet".into();
    form.outlet = "my-plug".into();
    assert!(
        form.draft().unwrap_err().contains("Shelly"),
        "a bad device id"
    );
    form.outlet = "shellyplugusg4-001122334455".into();
    form.shutter = "1".into();
    let draft = form.draft().unwrap();
    let hold = draft.ui_hold().unwrap();
    assert_eq!(hold.outlet.unwrap().id, "shellyplugusg4-001122334455");
    assert_eq!(
        hold.when,
        strehl_capture::hold::When::Shutter {
            shutter_at_least_s: 1.0
        }
    );
    form.route = "ask".into();
    let hold = form.draft().unwrap().ui_hold().unwrap();
    assert_eq!(hold.line.as_deref(), Some("Fan?"), "a line by default");
    let view = View::default();
    match command(&view, HoldIntent::Define(form.draft().unwrap(), None)) {
        Some(Command::HoldDefine { entry, previous }) => {
            assert_eq!((entry.name.as_str(), previous), ("Fan", None));
        }
        other => panic!("{other:?}"),
    }
    assert!(command(&view, HoldIntent::Measure("Fan".into())).is_none());
}

/// Acceptance lane: the screen never asks for two opposite things: no "put
/// it back now" for a hold that is held (an older host may still list it).
#[test]
fn a_held_hold_shows_no_reminder_to_put_it_back() {
    let holds = |state: &str| {
        json!({"entries":[{"name":"Fan","route":"ask","line":"Fan off?","enabled":true}],
            "active":[{"name":"Fan","route":"ask","state":state,"test":false}],
            "reminders":["Fan"]})
    };
    // Control: released, the reminder shows.
    let v = View::read(&snapshot(holds("released"), true)).unwrap();
    assert_eq!(v.reminders, vec!["Fan".to_owned()]);
    let v = View::read(&snapshot(holds("held"), true)).unwrap();
    assert!(v.reminders.is_empty(), "{:?}", v.reminders);
}

/// Lane hold-state (the rig's case d3): a desktop hold whose desktop was
/// lost reads "state unknown", not "held until ..."; its notice is
/// dismissed, not retried. Control: a failed release keeps Retry.
#[test]
fn a_hold_whose_desktop_was_lost_reads_unknown_and_its_notice_is_dismissed() {
    let v = View::read(&snapshot(
        json!({"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true}],
            "active":[{"name":"Heating","route":"command","state":"unknown","test":false,
                "desktop_lost":true,"until_unix_ms":1}],
            "alerts":[{"name":"Heating","message":"Heating: ... its state is unknown ...","unknown":true},
                {"name":"Fan","message":"Fan could not be released"}]}),
        true,
    ))
    .unwrap();
    assert_eq!(v.unknown, vec!["Heating".to_owned()]);
    assert_eq!(
        held_line(&v.active[0]),
        "Heating: its desktop was lost, state unknown"
    );
    assert!(matches!(
        command(&v, HoldIntent::Dismiss("Heating".into())),
        Some(Command::HoldDismiss { .. })
    ));
}

/// Review of hold-state (fourth reading): a hold released by "Release now"
/// with no check to read it back reads "release run, not confirmed", not
/// "released". The control interface lists the same `held_line`; the
/// phone page carries the same words.
#[test]
fn a_release_run_without_a_check_does_not_read_released() {
    let read = |state: &str| {
        let v = View::read(&snapshot(
            json!({"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true}],
                "active":[{"name":"Heating","route":"command","state":state,"test":false,
                    "standing":true,"ended":"by_hand"}]}),
            true,
        ))
        .unwrap();
        held_line(&v.active[0])
    };
    assert_eq!(read("release_run"), "Heating: release run, not confirmed");
    // Control: a check read it released.
    assert_eq!(read("released"), "Heating released");
    let phone = include_str!("../../strehl-capture/web/app.js");
    assert!(phone.contains("release_run:': release run, not confirmed'"));
    assert!(phone.contains("released:' released'"));
}

/// Rig re-test of hold-state: from a relaunched desktop, a standing hold
/// whose desktop was lost (shown "unknown", no notice yet) can be
/// dismissed, and released now when a desktop that runs it is connected;
/// Release now is not offered when none is. Failed first on 696f7c774:
/// Dismiss refused ("That hold has no reminder to put it back"), and no
/// release was offered at all.
#[test]
fn a_lost_hold_offers_release_now_and_dismiss() {
    let state = |connected: bool| {
        json!({"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true,
                "desktop_connected":connected}],
            "active":[{"name":"Heating","route":"command","state":"unknown","test":false,
                "standing":true,"desktop_lost":true,"until_unix_ms":1}],
            "alerts":[], "reminders":[]})
    };
    let local = Local::default();
    let v = View::read(&snapshot(state(true), true)).unwrap();
    assert_eq!(v.lost_names(), vec!["Heating".to_owned()]);
    assert_eq!(
        shown(&v, &local, &HoldIntent::Dismiss("Heating".into())),
        Ok(())
    );
    assert_eq!(
        shown(&v, &local, &HoldIntent::ReleaseLost("Heating".into())),
        Ok(())
    );
    assert!(matches!(
        command(&v, HoldIntent::ReleaseLost("Heating".into())),
        Some(Command::HoldReleaseLost { .. })
    ));
    // No desktop that runs it: Release now is not offered; Dismiss is.
    let v = View::read(&snapshot(state(false), true)).unwrap();
    assert!(shown(&v, &local, &HoldIntent::ReleaseLost("Heating".into())).is_err());
    assert_eq!(
        shown(&v, &local, &HoldIntent::Dismiss("Heating".into())),
        Ok(())
    );
    // Control: a held hold offers neither.
    let mut held = state(true);
    held["active"][0]["state"] = json!("held");
    let v = View::read(&snapshot(held, true)).unwrap();
    assert!(shown(&v, &local, &HoldIntent::Dismiss("Heating".into())).is_err());
    assert!(shown(&v, &local, &HoldIntent::ReleaseLost("Heating".into())).is_err());
}

/// Twelfth reading: a plain notice (`info`) offers Dismiss, not Retry.
#[test]
fn a_plain_notice_is_dismissed_not_retried() {
    let v = View::read(&snapshot(
        json!({"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true}],
            "active":[{"name":"Heating","route":"command","state":"held","test":false}],
            "alerts":[{"name":"Heating","message":"Heating: its check did not answer when this capture started, so the stack is not called held by it. Check Heating by hand.","info":true}]}),
        true,
    ))
    .unwrap();
    let local = Local::default();
    assert!(shown(&v, &local, &HoldIntent::Dismiss("Heating".into())).is_ok());
    assert!(shown(&v, &local, &HoldIntent::Retry("Heating".into())).is_err());
}

/// Thirteenth reading (the review): the button is chosen per notice, not by
/// hold name: a failed release and a plain notice for one hold each keep
/// their own (Retry, Dismiss).
#[test]
fn two_notices_for_one_hold_keep_their_own_buttons() {
    let v = View::read(&snapshot(
        json!({"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true}],
            "alerts":[{"name":"Heating","message":"Heating could not be released"},
                {"name":"Heating","message":"Heating: its check did not answer …","info":true}]}),
        true,
    ))
    .unwrap();
    assert_eq!(v.alert_kinds, vec!["failed", "info"]);
    let local = Local::default();
    assert!(shown(&v, &local, &HoldIntent::Retry("Heating".into())).is_ok());
    assert!(shown(&v, &local, &HoldIntent::Dismiss("Heating".into())).is_ok());
}

/// Sixteenth reading: a hold whose check could not say whether it held
/// reads so in the hold rows, not "held until".
#[test]
fn a_hold_whose_check_could_not_say_reads_so() {
    let v = View::read(&snapshot(
        json!({"entries":[{"name":"Heating","route":"command","on":"desktop","enabled":true}],
            "active":[{"name":"Heating","route":"command","state":"held","outcome":"unknown","test":false,"until_unix_ms":1}]}),
        true,
    ))
    .unwrap();
    assert_eq!(
        held_line(&v.active[0]),
        "Heating: its check could not say whether it held"
    );
}

/// Lane session-hold: a hold kept after a stack for the next Start reads so,
/// with until when, in the plan's rows and the flight rows alike; it has its
/// own Release now (by name); a cap counted from its first hold-on says what
/// the owner can do. Control: a calibration's standing hold (an older host
/// sends no `kept_until_unix_ms`) reads as before, and leaving Capture
/// releases it.
#[test]
fn a_hold_kept_for_the_next_stack_reads_so_with_its_own_release() {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_millis() as u64;
    let state = |kept: bool| {
        let mut h = holds();
        let mut a = json!({"name":"Heating","route":"command","state":"held","test":false,
            "standing":true,"until_unix_ms": now + 60 * 60_000,"held_at_unix_ms": now - 30 * 60_000});
        if kept {
            a["kept_until_unix_ms"] = json!(now + 12 * 60_000);
        }
        h["active"] = json!([a]);
        h["plan"]["settle_s"] = json!(0);
        h["plan"]["caps"][0]["kept"] = json!(kept);
        h
    };
    let v = View::read(&snapshot(state(true), true)).unwrap();
    assert_eq!(v.kept().count(), 1);
    assert_eq!(v.stood().count(), 0);
    let line = held_line(&v.active[0]);
    assert_eq!(line, kept_line(&v.active[0]));
    assert_eq!(standing_line(&v.active[0]), line);
    assert!(
        line.starts_with(&format!(
            "Heating held for the next stack until {} (12 min left)",
            clock_at(now + 12 * 60_000)
        )) && line
            .ends_with("a Start before then begins without its settle; after that it is released"),
        "{line}"
    );
    let release = HoldIntent::ReleaseNow("Heating".into());
    assert!(shown(&v, &Local::default(), &release).is_ok());
    assert!(matches!(
        command(&v, release),
        Some(Command::HoldReleaseNow { name }) if name == "Heating"
    ));
    assert_eq!(
        v.cap_lines(),
        [
            "Heating will be released after plane 212 of 300: release it now and Start holds it afresh after its settle, or split the stack"
        ]
    );
    // Control: a calibration's standing hold, as before.
    let v = View::read(&snapshot(state(false), true)).unwrap();
    assert_eq!((v.kept().count(), v.stood().count()), (0, 1));
    assert!(
        standing_line(&v.active[0])
            .contains("the next capture keeps it, and leaving Capture releases it"),
        "{}",
        standing_line(&v.active[0])
    );
    assert_eq!(
        v.cap_lines(),
        ["Heating will be released after plane 212 of 300: raise its cap or split the stack"]
    );
}

/// Session-hold round 2: a kept desktop hold says what a sleep or power cut
/// leaves and what to do; a kept hold a Start has taken says so; a host hold
/// gets no PC sentence.
#[test]
fn a_kept_desktop_hold_says_what_remains_and_one_taken_by_a_start_says_so() {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_millis() as u64;
    let state = |name: &str, taken: bool| {
        let mut h = holds();
        let mut a = json!({"name":name,"route":"command","state":"held","test":false,
            "standing":true,"until_unix_ms": now + 60 * 60_000,"held_at_unix_ms": now - 30 * 60_000,
            "kept_until_unix_ms": now + 12 * 60_000});
        if taken {
            a["taken_by_start"] = json!(true);
        }
        h["active"] = json!([a]);
        h
    };
    let v = View::read(&snapshot(state("Fan", false), true)).unwrap();
    let line = kept_line(&v.active[0]);
    assert!(
        line.starts_with("Fan held for the next stack until")
            && line.ends_with(
                ". A shut-down waits (up to its time limit) until it is given back; a sleep starts giving it back and, if Windows does not leave it the time, finishes when the PC wakes; a power cut leaves Fan held until the PC starts again and Strehl or its receiver runs: press Release now and wait until it reads released before you switch off"
            ),
        "{line}"
    );
    let v = View::read(&snapshot(state("Heating", true), true)).unwrap();
    assert_eq!(
        kept_line(&v.active[0]),
        "Heating held for the Start under way: it goes into the stack without its settle"
    );
    let v = View::read(&snapshot(state("Heating", false), true)).unwrap();
    assert!(!kept_line(&v.active[0]).contains("this PC"));
}

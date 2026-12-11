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

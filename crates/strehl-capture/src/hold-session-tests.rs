//! Lane session-hold: a hold kept between the stacks of a session. A
//! completed stack keeps an eligible hold for its own settle (never past its
//! cap); a Start in that time takes it over with no settle; otherwise the
//! clock releases it. The holds here run without the clock thread: a kept
//! hold's time is passed by the test (`release_kept_due` with a later
//! instant), never by the wall clock.
use super::*;

/// A rig whose holds file `build` makes, and its holds without the clock.
fn session(build: impl FnOnce(&Path) -> Vec<Value>) -> (Rig, Arc<Holds>) {
    let rig = rig_with(build);
    let holds = Arc::new(Holds::open_for_test(rig.config()));
    (rig, holds)
}
/// Heating, a host `command` on the fixture with a check, `settle_s`.
fn heating(settle_s: u32, extra: Value) -> impl FnOnce(&Path) -> Vec<Value> {
    move |d| {
        let mut e = command_entry("Heating", &d.join("heating"), extra);
        e["settle_s"] = json!(settle_s);
        vec![e]
    }
}
fn row(holds: &Holds, name: &str) -> Option<Value> {
    holds.public()["active"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["name"] == name)
        .cloned()
}
/// How many times the fixture's `hold` ran.
fn runs(rig: &Rig) -> usize {
    rig.log("heating").matches("hold was=").count()
}
/// One stack as the worker runs it: begin, the settle (waited when `wait`),
/// one shot, the end (`complete` or not). Its begun and its journal.
fn stack(holds: &Holds, rig: &Rig, name: &str, complete: bool, wait: bool) -> (Begun, String) {
    let mut log = journal(rig, name);
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    if wait {
        thread::sleep(begun.settle);
    }
    holds.settled(&mut log).unwrap();
    holds.journal_marks(1, &mut log).unwrap();
    holds.end_complete(&mut log, complete).unwrap();
    (begun, journal_text(&log))
}
/// `v` with every clock reading (keys ending `unix_ms`) taken out.
fn clockless(mut v: Value) -> Value {
    fn strip(v: &mut Value) {
        match v {
            Value::Object(m) => {
                for (k, x) in m.iter_mut() {
                    if k.ends_with("unix_ms") {
                        *x = Value::Null;
                    } else {
                        strip(x);
                    }
                }
            }
            Value::Array(a) => a.iter_mut().for_each(strip),
            _ => {}
        }
    }
    strip(&mut v);
    v
}
/// A journal without its clock readings, to compare two runs.
fn timeless(text: &str) -> Vec<Value> {
    text.lines()
        .map(|l| clockless(serde_json::from_str(l).unwrap()))
        .collect()
}

/// Point 1: three stacks in a row under one hold. The first waits the
/// settle; the next two take the kept hold over with no settle and do not
/// run `hold` again; the cap and the hold-on time stay the first's. A stack
/// that does not complete releases it, with the first hold's token.
#[test]
fn a_completed_stack_keeps_its_hold_and_the_next_start_waits_no_settle() {
    let (rig, holds) = session(heating(1, json!({})));
    let (first, text) = stack(&holds, &rig, "s1", true, true);
    assert_eq!(first.settle, Duration::from_secs(1));
    assert_eq!(rig.read("heating"), "held", "kept, not released");
    assert!(text.contains("\"event\":\"hold_kept\""), "{text}");
    assert!(!text.contains("hold_released"), "{text}");
    assert!(text.contains("\"held\":true"), "{text}");
    let r = row(&holds, "Heating").unwrap();
    assert_eq!(r["state"], "held", "{r}");
    assert_eq!(r["standing"], true, "{r}");
    let until = r["kept_until_unix_ms"].as_u64().unwrap();
    let now = unix_ms();
    assert!(
        until > now.saturating_sub(5_000) && until <= now + 1_000,
        "{r}"
    );
    let (cap, held_at) = (r["until_unix_ms"].clone(), r["held_at_unix_ms"].clone());
    for name in ["s2", "s3"] {
        let (begun, text) = stack(&holds, &rig, name, true, true);
        assert!(
            begun.settle < Duration::from_millis(100),
            "{name}: {begun:?}"
        );
        assert!(
            text.contains("\"adopted\":true")
                && text.contains("\"kept_from_stack\":true")
                && text.contains("\"settle_left_s\":0"),
            "{name}: {text}"
        );
        assert!(text.contains("\"event\":\"hold_kept\""), "{name}: {text}");
        assert_eq!(runs(&rig), 1, "{name}: taken over, not run again");
        assert_eq!(rig.read("heating"), "held");
        let r = row(&holds, "Heating").unwrap();
        assert_eq!(
            (r["until_unix_ms"].clone(), r["held_at_unix_ms"].clone()),
            (cap.clone(), held_at.clone()),
            "{name}: the cap counts from the first hold-on"
        );
    }
    let (_, text) = stack(&holds, &rig, "s4", false, true);
    assert_eq!(rig.read("heating"), "released");
    assert!(text.contains("\"ended\":\"capture_end\""), "{text}");
    assert!(!text.contains("hold_kept"), "{text}");
    assert_eq!(runs(&rig), 1);
    assert!(
        rig.log("heating")
            .contains("release arg=[TOKEN-SECRET-456 was=running]"),
        "{}",
        rig.log("heating")
    );
    assert!(row(&holds, "Heating").is_none());
}

/// Point 1 and point 5: no Start in time, so the clock releases the kept
/// hold at its time (`between_stacks`), with its own release program; not
/// before. The next Start holds it afresh and waits the full settle.
#[test]
fn a_kept_hold_is_released_at_its_time_and_the_next_start_settles_in_full() {
    let (rig, holds) = session(heating(30, json!({})));
    stack(&holds, &rig, "s1", true, false);
    holds.release_kept_due(Instant::now());
    assert_eq!(rig.read("heating"), "held", "not before its time");
    holds.release_kept_due(Instant::now() + Duration::from_secs(31));
    assert_eq!(rig.read("heating"), "released");
    let r = row(&holds, "Heating").unwrap();
    assert_eq!(r["state"], "released", "{r}");
    assert_eq!(r["ended"], "between_stacks", "{r}");
    assert!(r.get("kept_until_unix_ms").is_none(), "{r}");
    assert!(
        rig.log("heating")
            .contains("release arg=[TOKEN-SECRET-456 was=running]")
    );
    assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
    let mut log = journal(&rig, "s2");
    let begun = holds.begin(None, &mut log).unwrap();
    assert_eq!(begun.settle, Duration::from_secs(30), "{begun:?}");
    assert_eq!(runs(&rig), 2, "held afresh");
    assert!(!journal_text(&log).contains("adopted"));
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "released");
}

/// A Start stopped in its warm-ups (its end comes before any hold of its
/// own), and a fault after a completed end, give back a kept hold.
#[test]
fn a_start_that_does_not_complete_gives_back_a_kept_hold() {
    for how in ["stopped before its holds", "a fault after the end"] {
        let (rig, holds) = session(heating(30, json!({})));
        stack(&holds, &rig, "s1", true, false);
        assert_eq!(rig.read("heating"), "held", "{how}");
        if how == "stopped before its holds" {
            let mut log = journal(&rig, "s2");
            holds.end_complete(&mut log, false).unwrap();
        } else {
            holds.give_back_kept();
        }
        wait_for(how, || rig.read("heating") == "released");
        if how == "a fault after the end" {
            wait_for("the row", || {
                row(&holds, "Heating").is_some_and(|r| r["state"] == "released")
            });
            assert_eq!(row(&holds, "Heating").unwrap()["ended"], "capture_end");
        } else {
            // A run's end lists its released holds no longer.
            assert!(row(&holds, "Heating").is_none(), "{}", holds.public());
        }
        assert_eq!(
            rig.log("heating").matches("release arg").count(),
            1,
            "{how}"
        );
    }
}

/// Point 2: the cap counts from the first hold-on across the session. The
/// plan before the next Start counts the kept hold's cap left and its settle
/// left (none), and says so plainly when the stack runs past it. A hold is
/// never kept past its cap, and the cap releases a kept hold.
#[test]
fn the_cap_counts_from_the_first_hold_across_the_session() {
    let (rig, holds) = session(heating(1, json!({"max_minutes": 30})));
    let plan = |h: &Holds| {
        h.plan(
            Some(1.0),
            Some(200),
            Some(Duration::from_secs(8)),
            Duration::ZERO,
        )
    };
    assert_eq!(plan(&holds)["settle_s"], 1);
    assert!(plan(&holds)["caps"].as_array().unwrap().is_empty());
    stack(&holds, &rig, "s1", true, true);
    assert_eq!(plan(&holds)["settle_s"], 0, "no settle left");
    assert_eq!(holds.settle_for(Some(1.0)), Duration::ZERO);
    // The stacks so far used 20 of its 30 minutes: 600 s / 8 s a plane.
    holds._cap_in("Heating", Duration::from_secs(600));
    let caps = plan(&holds)["caps"].clone();
    let after = caps[0]["after_plane"].as_u64().unwrap();
    assert!((74..=75).contains(&after), "{caps}");
    assert_eq!(caps[0]["kept"], true, "{caps}");
    let message = caps[0]["message"].as_str().unwrap();
    assert!(
        message.starts_with(&format!(
            "Heating will be released after plane {after} of 200: it has been held "
        )) && message.ends_with("of its 30 minutes"),
        "{message}"
    );
    // The cap releases a kept hold (the clock's tick), marking nothing.
    holds._cap_now("Heating");
    holds.tick();
    wait_for("the cap", || {
        rig.read("heating") == "released"
            && row(&holds, "Heating").is_some_and(|r| r["state"] == "released")
    });
    assert_eq!(row(&holds, "Heating").unwrap()["ended"], "cap");
    // Never kept past its cap: a hold kept for 30 s with 2 s of cap left is
    // released by its time 3 s on.
    let (rig, holds) = session(heating(30, json!({})));
    let mut log = journal(&rig, "s1");
    holds.begin(None, &mut log).unwrap();
    holds._cap_in("Heating", Duration::from_secs(2));
    holds.settled(&mut log).unwrap();
    holds.end_complete(&mut log, true).unwrap();
    assert_eq!(rig.read("heating"), "held");
    holds.release_kept_due(Instant::now() + Duration::from_secs(3));
    assert_eq!(rig.read("heating"), "released");
    assert_eq!(row(&holds, "Heating").unwrap()["ended"], "between_stacks");
}

/// Point 3: a kept hold is released by hand, by its name (Release now) or
/// with the standing holds; the next Start holds it afresh with its settle.
#[test]
fn a_kept_hold_is_released_by_hand_and_the_next_start_settles_in_full() {
    for how in ["release_now", "release_standing"] {
        let (rig, holds) = session(heating(30, json!({})));
        stack(&holds, &rig, "s1", true, false);
        if how == "release_now" {
            holds.release_now("Heating").unwrap();
        } else {
            holds.release_standing().unwrap();
        }
        wait_for(how, || {
            rig.read("heating") == "released"
                && row(&holds, "Heating").is_some_and(|r| r["state"] == "released")
        });
        assert_eq!(row(&holds, "Heating").unwrap()["ended"], "by_hand", "{how}");
        let mut log = journal(&rig, "s2");
        let begun = holds.begin(None, &mut log).unwrap();
        assert_eq!(begun.settle, Duration::from_secs(30), "{how}");
        assert_eq!(runs(&rig), 2, "{how}");
        holds.end(&mut log).unwrap();
    }
}

/// Point 4 (off is today's behaviour): a hold with no settle, a host command
/// with no check, a hold by hand, and a hold that failed are released at a
/// completed stack's end exactly as before: the same journal (clock readings
/// aside), the same appliance, the same state, as the old end.
#[test]
fn a_hold_without_settle_read_back_or_success_is_released_as_before() {
    let cases: Vec<(&str, Value, Option<&str>)> = vec![
        ("no settle", json!({"settle_s": 0}), None),
        ("no check", json!({"settle_s": 5, "check": []}), None),
        (
            "failed, go on",
            json!({"settle_s": 5, "on_fail": "continue"}),
            Some("fail-hold"),
        ),
        (
            "by hand",
            json!({"route": "ask", "line": "Heating off?", "settle_s": 5}),
            None,
        ),
    ];
    for (case, extra, fault) in cases {
        let mut runs_seen = Vec::new();
        for complete_end in [false, true] {
            let ask = extra["route"] == "ask";
            let extra = extra.clone();
            let (rig, holds) = session(|d| {
                if ask {
                    vec![json!({"name":"Heating","route":"ask","line":"Heating off?","settle_s":5})]
                } else {
                    let mut e = command_entry("Heating", &d.join("heating"), json!({}));
                    for (k, x) in extra.as_object().unwrap() {
                        e[k] = x.clone();
                    }
                    vec![e]
                }
            });
            if let Some(f) = fault {
                std::fs::write(rig.state(&format!("heating.{f}")), "").unwrap();
            }
            if ask {
                holds.set_next(vec!["Heating".into()], false);
            }
            let mut log = journal(&rig, "s1");
            let begun = holds.begin(None, &mut log).unwrap();
            assert!(begun.refused.is_none(), "{case}");
            holds.settled(&mut log).unwrap();
            holds.journal_marks(1, &mut log).unwrap();
            if complete_end {
                holds.end_complete(&mut log, true).unwrap();
            } else {
                holds.end(&mut log).unwrap();
            }
            let mut public = clockless(holds.public());
            for k in ["boot", "settings_file", "ui_settings_file"] {
                public[k] = Value::Null;
            }
            runs_seen.push((
                timeless(&journal_text(&log)),
                rig.read("heating"),
                rig.log("heating").matches("release arg").count(),
                public,
            ));
        }
        assert_eq!(runs_seen[0], runs_seen[1], "{case}");
        assert!(
            !runs_seen[1].0.iter().any(|e| e["event"] == "hold_kept"),
            "{case}"
        );
    }
}

/// Point 5: a kept host hold read back released at the next Start (changed
/// by hand) is released by its own program and held again with its full
/// settle; no notice of a lost desktop.
#[test]
fn a_kept_hold_changed_by_hand_is_held_again_with_its_settle() {
    let (rig, holds) = session(heating(1, json!({})));
    stack(&holds, &rig, "s1", true, true);
    std::fs::write(rig.state("heating"), "running").unwrap();
    let mut log = journal(&rig, "s2");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert_eq!(begun.settle, Duration::from_secs(1), "the full settle");
    assert_eq!(runs(&rig), 2, "held again");
    assert_eq!(rig.read("heating"), "held");
    let text = journal_text(&log);
    assert!(!text.contains("adopted"), "{text}");
    let alerts = holds.public()["alerts"].clone();
    assert!(alerts.as_array().unwrap().is_empty(), "{alerts}");
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "released");
}

/// A kept hold is not released by its time while a Start begins (it takes
/// it over, releases it or is refused); the next tick takes it.
#[test]
fn a_kept_hold_is_not_released_by_its_time_while_a_start_begins() {
    let (rig, holds) = session(heating(30, json!({})));
    stack(&holds, &rig, "s1", true, false);
    holds.inner.lock().unwrap().beginning = true;
    holds.release_kept_due(Instant::now() + Duration::from_secs(31));
    assert_eq!(rig.read("heating"), "held");
    holds.inner.lock().unwrap().beginning = false;
    holds.release_kept_due(Instant::now() + Duration::from_secs(31));
    assert_eq!(rig.read("heating"), "released");
}

/// A stand (a calibration, a measure) over a kept hold makes it a plain
/// standing hold: not applied twice, and no longer released at its time.
#[test]
fn a_stand_over_a_kept_hold_makes_it_a_plain_stand() {
    let (rig, holds) = session(heating(30, json!({})));
    stack(&holds, &rig, "s1", true, false);
    holds.stand(&[]).unwrap();
    wait_for("the stand", || {
        !holds.inner.lock().unwrap().standing_applying
    });
    let r = row(&holds, "Heating").unwrap();
    assert_eq!(
        (r["state"].clone(), r["standing"].clone()),
        (json!("held"), json!(true))
    );
    assert!(r.get("kept_until_unix_ms").is_none(), "{r}");
    assert_eq!(runs(&rig), 1, "not applied twice");
    holds.release_kept_due(Instant::now() + Duration::from_secs(31));
    assert_eq!(rig.read("heating"), "held", "the stand's now");
    holds.release_standing().unwrap();
    wait_for("released", || rig.read("heating") == "released");
}

/// The host dies or restarts while a hold is kept: its record is swept like
/// any other (the watchdog's pass, or the start-up sweep), so the hold goes.
#[test]
fn a_kept_hold_is_released_when_the_host_dies_or_restarts() {
    for how in ["watchdog", "restart"] {
        let (rig, holds) = session(heating(30, json!({})));
        stack(&holds, &rig, "s1", true, false);
        assert_eq!(rig.read("heating"), "held");
        // Its lock held, a watchdog leaves it alone.
        assert!(sweep(&rig.config().records).is_empty(), "{how}");
        assert_eq!(rig.read("heating"), "held", "{how}");
        drop(holds);
        // Session-hold round 2 (the review: on Linux, with the hold tests in
        // parallel, a lock held across another test's fork can make one pass
        // see the dropped lease as alive): swept until released, as the
        // timer's next pass would, within a few seconds.
        let until = Instant::now() + Duration::from_secs(10);
        let released = |swept: &[Swept]| swept.iter().any(|s| s.name == "Heating" && s.released);
        let mut done = if how == "watchdog" {
            released(&sweep(&rig.config().records))
        } else {
            let again = Holds::open_for_test(rig.config());
            again.public()["startup_sweep"][0]["released"] == true
        };
        while !done && Instant::now() < until {
            thread::sleep(Duration::from_millis(200));
            done = released(&sweep(&rig.config().records));
        }
        assert!(done, "{how}: released by a sweep");
        assert_eq!(rig.read("heating"), "released", "{how}");
        assert!(
            rig.log("heating")
                .contains("release arg=[TOKEN-SECRET-456 was=running]"),
            "{how}"
        );
    }
}

/// An `on: desktop` hold: kept when its desktop's record has a check, and
/// taken over by the next Start with no settle; not kept without one.
#[test]
fn a_desktop_hold_is_kept_only_when_its_desktop_can_read_it_back() {
    for check in [true, false] {
        let rig = rig_with(|_| {
            vec![
                json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":1}),
            ]
        });
        let holds = Arc::new(Holds::open_for_test(rig.config()));
        let dir = rig.dir.path().join("one");
        let one = FedAgent::start(&holds, &dir, check.then_some(0.0), 10);
        wait_for("desktop one", || holds.desktop_connected("Fan"));
        let (first, _) = stack(&holds, &rig, "s1", true, true);
        assert_eq!(first.settle, Duration::from_secs(1));
        let fan = || std::fs::read_to_string(&one.st).unwrap();
        let fan_runs = || {
            std::fs::read_to_string(dir.join("fan.log"))
                .unwrap_or_default()
                .matches("hold was=")
                .count()
        };
        if check {
            assert_eq!(fan(), "held", "kept");
            let (begun, text) = stack(&holds, &rig, "s2", false, true);
            assert!(begun.settle < Duration::from_millis(100), "{begun:?}");
            assert!(text.contains("\"kept_from_stack\":true"), "{text}");
            assert_eq!(fan_runs(), 1, "taken over");
        } else {
            assert_eq!(fan(), "running", "released at the end, as before");
        }
        wait_for("released", || fan() == "running");
        drop(one);
    }
}

/// The link drops (its desktop stops calling) while an `on: desktop` hold
/// is kept: at its time the host cannot ask that desktop, so it says the
/// state is unknown and to check it by hand (the desktop's own rule puts it
/// back after 30 s without the host).
#[test]
fn a_kept_desktop_hold_whose_desktop_went_silent_is_told_at_its_time() {
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":1})]
    });
    use std::sync::atomic::{AtomicBool, Ordering};
    let mut config = rig.config();
    config.desktop_fresh = Duration::from_millis(600);
    let holds = Arc::new(Holds::open_for_test(config));
    // A living desktop whose record has a check, until its link drops.
    let alive = Arc::new(AtomicBool::new(true));
    let desk = {
        let (h, alive) = (holds.clone(), alive.clone());
        thread::spawn(move || {
            while alive.load(Ordering::SeqCst) {
                let _ = h.desktop_seen("desktop-one", vec!["Fan".into()]);
                for r in h.public()["desktop_requests"]
                    .as_array()
                    .cloned()
                    .unwrap_or_default()
                {
                    if r["desktop"] != "desktop-one" {
                        continue;
                    }
                    let (outcome, detail) = match r["action"].as_str() {
                        Some("alive") => ("held", Some("check".to_owned())),
                        Some("hold" | "confirm") => ("held", None),
                        _ => ("released", None),
                    };
                    let _ =
                        h.desktop_reply("desktop-one", r["id"].as_u64().unwrap(), outcome, detail);
                }
                thread::sleep(Duration::from_millis(20));
            }
        })
    };
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    stack(&holds, &rig, "s1", true, true);
    assert!(
        row(&holds, "Fan").is_some_and(|r| r.get("kept_until_unix_ms").is_some()),
        "{}",
        holds.public()
    );
    alive.store(false, Ordering::SeqCst);
    desk.join().unwrap();
    wait_for("silent", || !holds.desktop_connected("Fan"));
    holds.release_kept_due(Instant::now() + Duration::from_secs(2));
    let r = row(&holds, "Fan").unwrap();
    assert_eq!(
        (r["state"].clone(), r["ended"].clone()),
        (json!("unknown"), json!("desktop_lost")),
        "{r}"
    );
    let alerts = holds.public()["alerts"].clone();
    assert!(
        alerts
            .as_array()
            .unwrap()
            .iter()
            .any(|a| a["unknown"] == true
                && a["message"]
                    .as_str()
                    .unwrap_or_default()
                    .contains("check it by hand")),
        "{alerts}"
    );
}

/// The worker: a completed stack keeps the hold, the next Start begins
/// without the settle, and Stop of a stack releases it.
#[test]
fn stacks_in_a_row_through_the_worker_take_the_kept_hold_and_stop_releases_it() {
    let (rig, holds) = session(heating(1, json!({})));
    let (w, ready) = camera(&holds);
    let root = rig.dir.path().join("runs");
    start(&w, &ready, &root, 3);
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Complete, "{}", s.message);
    assert!(
        named(&events(&s), "hold_kept").len() == 1,
        "{:?}",
        events(&s)
    );
    assert_eq!(rig.read("heating"), "held");
    start(&w, &s, &root, 3);
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Complete, "{}", s.message);
    let ev = events(&s);
    let applied = named(&ev, "hold_applied");
    assert_eq!(applied[0]["data"]["kept_from_stack"], true, "{ev:?}");
    assert!(named(&ev, "holds_settled").len() == 1);
    assert_eq!(runs(&rig), 1);
    // A third stack, stopped: given back.
    let sequence = s.sequence_id;
    start(&w, &s, &root, 400);
    until(&w, "two planes", |s| {
        s.sequence_id != sequence && s.completed >= 2
    });
    w.request_stop();
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Stopped);
    assert_eq!(rig.read("heating"), "released");
    let ev = events(&s);
    let released = named(&ev, "hold_released");
    assert_eq!(released.len(), 1, "{ev:#?}");
    assert_eq!(released[0]["data"]["ended"], "capture_end");
    assert_eq!(runs(&rig), 1);
}

// ----- session-hold round 2 -----

/// Writes the holds file with Heating as `heating(settle_s, extra)` makes it.
fn rewrite(rig: &Rig, settle_s: u32, extra: Value) {
    let mut e = command_entry("Heating", &rig.dir.path().join("heating"), extra);
    e["settle_s"] = json!(settle_s);
    std::fs::write(
        &rig.settings,
        serde_json::to_vec(&json!({"watchdog":"timer","holds":[e]})).unwrap(),
    )
    .unwrap();
}

/// Decision 3 (the review's case 1 and its patch, read again): a settle
/// raised in the settings while a hold is kept counts from when the hold went
/// on; the plan and the next Start wait the rest. Lowered or set to 0, the
/// kept hold is still taken over with no settle (its settle has passed).
#[test]
fn a_settle_raised_while_kept_counts_from_the_hold_on() {
    let (rig, holds) = session(heating(1, json!({})));
    stack(&holds, &rig, "s1", true, true);
    rewrite(&rig, 30, json!({}));
    // What is left of 30 s from the hold-on (the clock is the test's, so
    // compared with the held time, not with a fixed figure).
    let held_at = row(&holds, "Heating").unwrap()["held_at_unix_ms"]
        .as_u64()
        .unwrap();
    let due = || (held_at + 30_000).saturating_sub(unix_ms()) / 1000;
    let left = holds.plan(None, None, None, Duration::ZERO)["settle_s"]
        .as_u64()
        .unwrap();
    assert!(
        left > 0 && left + 2 >= due(),
        "the plan's settle: {left}, due {}",
        due()
    );
    assert!(holds.settle_for(None) > Duration::ZERO);
    let mut log = journal(&rig, "s2");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert!(
        begun.settle > Duration::ZERO && begun.settle.as_secs() + 2 >= due(),
        "taken over, with the rest of the raised settle: {begun:?}, due {}",
        due()
    );
    assert!(journal_text(&log).contains("\"kept_from_stack\":true"));
    assert_eq!(runs(&rig), 1, "taken over, not applied again");
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "released");
    // Lowered to 0 while kept: kept (a settle of 0 keeps nothing new, but
    // this one went on with a settle), and taken over with none left.
    for lowered in [0u32, 1] {
        let (rig, holds) = session(heating(2, json!({})));
        stack(&holds, &rig, "s1", true, true);
        rewrite(&rig, lowered, json!({}));
        holds.release_kept_changed();
        assert_eq!(
            rig.read("heating"),
            "held",
            "a settle changed is no reason to release"
        );
        let mut log = journal(&rig, "s2");
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(
            begun.settle < Duration::from_millis(100),
            "{lowered}: {begun:?}"
        );
        assert_eq!(runs(&rig), 1, "{lowered}");
        holds.end(&mut log).unwrap();
    }
}

/// Decision 3, the neighbours: a kept hold switched off, taken off the list,
/// or redefined (its check, its programs, its time limit) is released at
/// once, not at its time; the next Start holds it afresh with its settle.
#[test]
fn a_kept_hold_switched_off_removed_or_redefined_is_released_at_once() {
    for how in [
        "switched off",
        "removed",
        "check changed",
        "time limit changed",
        "unreadable",
    ] {
        let (rig, holds) = session(heating(30, json!({})));
        let mut log = journal(&rig, "s0");
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{how}");
        holds.settled(&mut log).unwrap();
        holds.end_complete(&mut log, true).unwrap();
        assert_eq!(rig.read("heating"), "held", "{how}: kept");
        holds.release_kept_changed();
        assert_eq!(rig.read("heating"), "held", "{how}: nothing changed yet");
        match how {
            "switched off" => holds.set_enabled("Heating", false).unwrap(),
            "removed" => {
                std::fs::write(&rig.settings, br#"{"watchdog":"timer","holds":[]}"#).unwrap()
            }
            "check changed" => {
                let fx = fixture();
                let st = rig
                    .dir
                    .path()
                    .join("heating")
                    .to_string_lossy()
                    .into_owned();
                rewrite(&rig, 30, json!({"check": [fx, "check", st, "again"]}));
            }
            "time limit changed" => rewrite(&rig, 30, json!({"timeout_s": 20})),
            _ => std::fs::write(&rig.settings, b"{ not json").unwrap(),
        }
        holds.release_kept_changed();
        assert_eq!(rig.read("heating"), "released", "{how}: released at once");
        let r = row(&holds, "Heating").unwrap();
        assert_eq!(
            (r["state"].clone(), r["ended"].clone()),
            (json!("released"), json!("by_hand")),
            "{how}: {r}"
        );
        if how == "time limit changed" || how == "check changed" {
            let mut log = journal(&rig, "s2");
            let begun = holds.begin(None, &mut log).unwrap();
            assert_eq!(begun.settle, Duration::from_secs(30), "{how}: held afresh");
            assert_eq!(runs(&rig), 2, "{how}");
            holds.end(&mut log).unwrap();
        }
    }
}

/// Decision 2: a Start pressed takes the kept hold. Its time no longer
/// releases it (the Start's warm-ups may outlast it); the Start's holds take
/// it over with no settle; its cap still releases it. A Start that ends before
/// its holds go on gives it back at once.
#[test]
fn a_start_pressed_takes_the_kept_hold_through_its_warm_ups() {
    let (rig, holds) = session(heating(1, json!({})));
    stack(&holds, &rig, "s1", true, true);
    assert_eq!(holds.claim_kept(None), vec!["Heating".to_owned()]);
    assert_eq!(row(&holds, "Heating").unwrap()["taken_by_start"], true);
    holds.release_kept_due(Instant::now() + Duration::from_secs(3600));
    assert_eq!(
        rig.read("heating"),
        "held",
        "taken by the Start: its time does not release it"
    );
    let mut log = journal(&rig, "s2");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.settle < Duration::from_millis(100), "{begun:?}");
    assert!(journal_text(&log).contains("\"kept_from_stack\":true"));
    assert_eq!(runs(&rig), 1);
    holds.end_complete(&mut log, true).unwrap();
    assert!(
        row(&holds, "Heating")
            .unwrap()
            .get("taken_by_start")
            .is_none()
    );
    // Taken, then the Start ends before its holds (refused, stopped, failed).
    holds.claim_kept(None);
    holds.unclaim();
    wait_for("given back", || rig.read("heating") == "released");
    wait_for("the row", || {
        row(&holds, "Heating").is_some_and(|r| r["state"] == "released")
    });
    assert_eq!(row(&holds, "Heating").unwrap()["ended"], "capture_end");
    // Taken, and its cap comes: released by the cap.
    let (rig, holds) = session(heating(30, json!({})));
    stack(&holds, &rig, "s1", true, false);
    holds.claim_kept(None);
    holds._cap_now("Heating");
    holds.tick();
    wait_for("the cap", || rig.read("heating") == "released");
    wait_for("the row", || {
        row(&holds, "Heating").is_some_and(|r| r["ended"] == "cap")
    });
    // A hold this Start would not take (its `when` not met) is not taken.
    let (rig, holds) = session(heating(30, json!({"when": {"shutter_at_least_s": 2.0}})));
    let mut log = journal(&rig, "s1");
    assert!(holds.begin(Some(4.0), &mut log).unwrap().refused.is_none());
    holds.settled(&mut log).unwrap();
    holds.end_complete(&mut log, true).unwrap();
    assert_eq!(rig.read("heating"), "held");
    assert!(holds.claim_kept(Some(0.5)).is_empty());
    holds.release_kept_due(Instant::now() + Duration::from_secs(3600));
    assert_eq!(
        rig.read("heating"),
        "released",
        "not taken: released at its time"
    );
}

/// Decision 4 (the review's case C): a Start that comes while a kept hold's
/// release is under way waits for it, then holds afresh with the full
/// settle. One whose wait runs out is refused in words that are true and
/// say what to do.
#[test]
fn a_start_while_a_kept_hold_is_being_given_back_waits_then_settles_in_full() {
    for wait_long in [true, false] {
        let (rig, holds) = session(heating(30, json!({})));
        stack(&holds, &rig, "s1", true, false);
        std::fs::write(rig.state("heating.slow-release"), "1.5").unwrap();
        if !wait_long {
            holds.inner.lock().unwrap().stand_wait = Duration::from_millis(300);
        }
        let h = holds.clone();
        let releasing =
            thread::spawn(move || h.release_kept_due(Instant::now() + Duration::from_secs(31)));
        wait_for("the release started", || {
            rig.log("heating").contains("release started")
        });
        let mut log = journal(&rig, "s2");
        let begun = holds.begin(None, &mut log).unwrap();
        releasing.join().unwrap();
        if wait_long {
            assert!(begun.refused.is_none(), "{begun:?}");
            assert_eq!(begun.settle, Duration::from_secs(30), "the full settle");
            assert_eq!(runs(&rig), 2, "held afresh after the release");
            let log_text = rig.log("heating");
            let released = log_text.find("release arg").unwrap();
            let held_again = log_text.rfind("hold was=").unwrap();
            assert!(released < held_again, "{log_text}");
            assert_eq!(rig.read("heating"), "held");
        } else {
            let why = begun.refused.clone().unwrap_or_default();
            assert!(
                why == "Heating is being given back now; press Start again in a few seconds (it then settles in full)",
                "{why}"
            );
            assert_eq!(runs(&rig), 1, "nothing held over it");
        }
        holds.end(&mut log).unwrap();
        wait_for("released", || rig.read("heating") == "released");
    }
}

/// Decision 5: a hold made in the UI that is kept says how to change it now.
#[test]
fn a_kept_hold_made_here_says_release_now_is_the_way_to_change_it() {
    let (rig, holds) = session(heating(30, json!({})));
    let fan: UiHold = serde_json::from_value(
        json!({"name":"Fan","route":"ask","line":"Fan off?","settle_s":30,"max_minutes":20}),
    )
    .unwrap();
    holds.define(fan.clone(), None).unwrap();
    holds.set_enabled("Fan", false).unwrap();
    stack(&holds, &rig, "s1", true, false);
    // A kept row of a hold made here (as an outlet hold would be).
    holds.inner.lock().unwrap().active[0].entry.name = "Fan".into();
    let e = holds.define(fan, None).unwrap_err().to_string();
    assert_eq!(
        e,
        "Fan is held for the next stack; press Release now to give it back, then change it"
    );
    let e = holds.remove("Fan").unwrap_err().to_string();
    assert_eq!(
        e,
        "Fan is held for the next stack; press Release now to give it back, then remove it"
    );
    holds.inner.lock().unwrap().active[0].entry.name = "Heating".into();
    holds.release_standing().unwrap();
    wait_for("released", || rig.read("heating") == "released");
}

/// A desktop agent (the `Fan` hold of [`FedAgent`]) with a check, its host,
/// and a completed stack that kept its hold.
fn kept_desktop(limit_s: u32) -> (Rig, Arc<Holds>, FedAgent, PathBuf) {
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":30})]
    });
    let holds = Arc::new(Holds::open_for_test(rig.config()));
    let dir = rig.dir.path().join("one");
    let one = FedAgent::start(&holds, &dir, Some(0.0), limit_s);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    stack(&holds, &rig, "s1", true, false);
    (rig, holds, one, dir)
}
fn fan(dir: &Path) -> String {
    std::fs::read_to_string(dir.join("fan")).unwrap_or_default()
}

/// Decision 1a: a sleep notice with a kept desktop hold. The release starts
/// at once and the notice waits a moment for it; the host is told (its row
/// reads released, by hand); nothing is held again until the PC is back.
#[test]
fn a_sleep_notice_gives_back_a_kept_desktop_hold() {
    use super::desktop::PowerNotice;
    let (_rig, holds, one, dir) = kept_desktop(10);
    assert_eq!(fan(&dir), "held", "kept");
    let out = one.agent.notice(PowerNotice::Suspend);
    assert_eq!(out.held, 1);
    // A sleep is not held off: at most a moment, then the release goes on.
    assert!(
        out.waited <= super::desktop::SLEEP_WAIT + Duration::from_millis(500),
        "{out:?}"
    );
    wait_for("given back", || fan(&dir) == "running");
    wait_for("the host's row", || {
        row(&holds, "Fan").is_some_and(|r| r["state"] == "released")
    });
    assert_eq!(row(&holds, "Fan").unwrap()["ended"], "by_hand");
    let status = one.agent.status();
    assert!(status["held"].as_array().unwrap().is_empty(), "{status}");
    // Held again only once the PC is back.
    let (outcome, detail) = one.agent.handle("Fan", "hold", 90);
    assert_eq!(outcome, "refused", "{detail:?}");
    assert!(detail.unwrap().contains("this PC is going to sleep"));
    let back = one.agent.notice(PowerNotice::Resume);
    assert!(back.done, "{back:?}");
    let (outcome, _) = one.agent.handle("Fan", "hold", 90);
    assert_eq!(outcome, "held");
    let _ = one.agent.handle("Fan", "release", 90);
}

/// Decision 1a: a sleep notice during a capture: the hold is given back and
/// the stack is marked from the shot under way (as Release now marks it).
#[test]
fn a_sleep_notice_during_a_capture_gives_back_its_hold_and_marks_the_stack() {
    use super::desktop::PowerNotice;
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":0})]
    });
    let holds = Arc::new(Holds::open_for_test(rig.config()));
    let dir = rig.dir.path().join("one");
    let one = FedAgent::start(&holds, &dir, Some(0.0), 10);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    let mut log = journal(&rig, "s1");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.settled(&mut log).unwrap();
    holds.journal_marks(1, &mut log).unwrap();
    assert_eq!(fan(&dir), "held");
    let out = one.agent.notice(PowerNotice::Suspend);
    assert!(
        out.waited <= super::desktop::SLEEP_WAIT + Duration::from_millis(500),
        "{out:?}"
    );
    wait_for("given back", || fan(&dir) == "running");
    wait_for("marked", || !holds.inner.lock().unwrap().marks.is_empty());
    holds.journal_marks(2, &mut log).unwrap();
    holds.end_complete(&mut log, true).unwrap();
    let text = journal_text(&log);
    assert!(
        text.contains("\"event\":\"hold_marked\"") && text.contains("\"from_plane\":2"),
        "{text}"
    );
    assert!(text.contains("\"held\":false"), "{text}");
    assert!(!text.contains("hold_kept"), "{text}");
    one.agent.notice(PowerNotice::Resume);
}

/// Decision 1a: a session end with a kept desktop hold: the release is held
/// for (in `WM_QUERYENDSESSION`, the rest in `WM_ENDSESSION`), no longer than
/// the hold's own time limit. A release that hangs is given up at that limit,
/// and its record stays for the next start's sweep.
#[test]
fn a_session_end_waits_for_the_release_no_longer_than_its_time_limit() {
    use super::desktop::PowerNotice;
    // A release that takes 1 s: the session end is held while it runs (in
    // the query, the rest in the end; under load it may need both), and let
    // go once it is done, inside the hold's time limit (10 s).
    let (_rig, _holds, one, dir) = kept_desktop(10);
    std::fs::write(dir.join("fan.slow-release"), "1").unwrap();
    let t = Instant::now();
    let q = one.agent.notice(PowerNotice::QueryEndSession);
    assert!(q.waited >= Duration::from_millis(900), "{q:?}");
    let e = one.agent.notice(PowerNotice::EndSession { ending: true });
    assert!(e.done, "{q:?} {e:?}");
    assert!(
        t.elapsed() < Duration::from_millis(10_500),
        "{:?}",
        t.elapsed()
    );
    assert_eq!(fan(&dir), "running");
    // A release that takes 6 s, longer than the query is held (4 s) and well
    // inside the time limit (20 s, so load cannot run it out): the end holds
    // the session end for the rest.
    let (_rig, _holds, one, dir) = kept_desktop(20);
    std::fs::write(dir.join("fan.slow-release"), "6").unwrap();
    let q = one.agent.notice(PowerNotice::QueryEndSession);
    assert!(!q.done, "{q:?}");
    let e = one.agent.notice(PowerNotice::EndSession { ending: true });
    assert!(e.done && e.waited >= Duration::from_secs(1), "{q:?} {e:?}");
    assert_eq!(fan(&dir), "running");
    // A release that hangs past the hold's time limit (2 s): the session end
    // is held 2 s, not more; the record stays for the next start's sweep.
    let (_rig, _holds, one, dir) = kept_desktop(2);
    std::fs::write(dir.join("fan.slow-release"), "30").unwrap();
    let t = Instant::now();
    let q = one.agent.notice(PowerNotice::QueryEndSession);
    let e = one.agent.notice(PowerNotice::EndSession { ending: true });
    assert!(!q.done && !e.done, "{q:?} {e:?}");
    let held_for = t.elapsed();
    assert!(
        held_for >= Duration::from_millis(1900) && held_for < Duration::from_secs(4),
        "{held_for:?}"
    );
    let records = std::fs::read_dir(dir.join("holds"))
        .unwrap()
        .flatten()
        .filter(|e| e.path().extension().is_some_and(|x| x == "json"))
        .count();
    assert_eq!(records, 1, "kept for the next start's sweep");
}

/// Decision 1a: a release that fails at the notice is tried again; on the
/// wake notice it is finished before anything is held.
#[test]
fn a_release_that_did_not_finish_before_the_sleep_is_finished_on_waking() {
    use super::desktop::PowerNotice;
    let (_rig, _holds, one, dir) = kept_desktop(10);
    std::fs::write(dir.join("fan.fail-release"), "always").unwrap();
    let out = one.agent.notice(PowerNotice::Suspend);
    assert!(!out.done, "{out:?}");
    assert_eq!(fan(&dir), "held", "its release failed");
    // Asleep; the host's own retries of the release it was told of (60 ms
    // apart here, five) are spent meanwhile, so only the wake can finish it.
    thread::sleep(Duration::from_secs(2));
    // The appliance answers again by the time the PC wakes.
    std::fs::remove_file(dir.join("fan.fail-release")).unwrap();
    let back = one.agent.notice(PowerNotice::Resume);
    assert!(back.waited < Duration::from_secs(15), "{back:?}");
    // Finished by the wake itself, well before its retry (24 s) would run it.
    let end = Instant::now() + Duration::from_secs(5);
    while fan(&dir) != "running" {
        assert!(Instant::now() < end, "not finished on waking");
        thread::sleep(Duration::from_millis(20));
    }
    // A release still running when the PC slept (frozen) is waited out on
    // waking, not run twice over it.
    let (_rig, _holds, one, dir) = kept_desktop(10);
    std::fs::write(dir.join("fan.slow-release"), "2.5").unwrap();
    let out = one.agent.notice(PowerNotice::Suspend);
    assert!(!out.done, "{out:?}");
    let back = one.agent.notice(PowerNotice::Resume);
    assert!(back.done, "{back:?}");
    assert_eq!(fan(&dir), "running");
    let log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
    assert_eq!(log.matches("release arg").count(), 1, "{log}");
}

/// Decision 1a: a session end called off leaves what was given back given
/// back, and holding works again.
#[test]
fn a_session_end_called_off_lets_holds_go_on_again() {
    use super::desktop::PowerNotice;
    let (_rig, _holds, one, dir) = kept_desktop(10);
    one.agent.notice(PowerNotice::QueryEndSession);
    assert_eq!(fan(&dir), "running");
    let (outcome, _) = one.agent.handle("Fan", "hold", 90);
    assert_eq!(outcome, "refused");
    one.agent.notice(PowerNotice::EndSession { ending: false });
    // Held again; under load its give-back may still be reading the appliance
    // back, and until then the words say so.
    let end = Instant::now() + Duration::from_secs(10);
    loop {
        let (outcome, detail) = one.agent.handle("Fan", "hold", 90);
        if outcome == "held" {
            break;
        }
        let detail = detail.unwrap_or_default();
        assert!(
            detail.contains("being given back now") && Instant::now() < end,
            "{outcome} {detail}"
        );
        thread::sleep(Duration::from_millis(100));
    }
    let _ = one.agent.handle("Fan", "release", 90);
}

/// Decision 1b: the receiver's start-up sweep of a desktop's records: a
/// record left by a desktop that is gone is released; one whose holder is
/// alive is never; no record, nothing.
#[test]
fn the_receivers_sweep_releases_a_left_hold_and_never_a_living_one() {
    let quick = Duration::from_millis(50);
    // No record.
    let empty = tempfile::tempdir().unwrap();
    assert!(
        crate::receiver_service::sweep_desktop_holds(&empty.path().join("holds"), quick, quick)
            .is_empty()
    );
    // A living holder: its lock is held; the sweep leaves it.
    let (_rig, _holds, one, dir) = kept_desktop(10);
    let swept = crate::receiver_service::sweep_desktop_holds(&dir.join("holds"), quick, quick);
    assert!(swept.is_empty(), "{swept:?}");
    assert_eq!(fan(&dir), "held", "never a living holder's");
    // Its holder gone (the agent dropped, as a process that died): released.
    drop(one);
    let until = Instant::now() + Duration::from_secs(10);
    let mut swept = Vec::new();
    while fan(&dir) != "running" && Instant::now() < until {
        swept = crate::receiver_service::sweep_desktop_holds(&dir.join("holds"), quick, quick);
    }
    assert_eq!(fan(&dir), "running", "{swept:?}");
    let log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
    assert!(
        log.contains("release arg=[TOKEN-SECRET-456"),
        "with its own token: {log}"
    );
}

/// Session-hold round 3 (the review's R1): a notice that comes while a
/// release the host asked for is already running (the kept time's end, a
/// cap, Release now pressed just before switching off) waits for that
/// release as for one it starts: a session end is held until it is done; a
/// sleep waits its moment for it. Before, both returned at once.
#[test]
fn a_notice_waits_for_a_release_already_under_way() {
    use super::desktop::PowerNotice;
    for notice in [PowerNotice::QueryEndSession, PowerNotice::Suspend] {
        let (_rig, holds, one, dir) = kept_desktop(10);
        std::fs::write(dir.join("fan.slow-release"), "3").unwrap();
        holds.release_now("Fan").unwrap();
        wait_for("the release started", || {
            std::fs::read_to_string(dir.join("fan.log"))
                .unwrap_or_default()
                .contains("release started")
        });
        thread::sleep(Duration::from_millis(500));
        let out = one.agent.notice(notice);
        if notice == PowerNotice::QueryEndSession {
            // Held in the query and, under load, the rest in the end, until
            // the release is done (never past its time limit, 10 s).
            let end = one.agent.notice(PowerNotice::EndSession { ending: true });
            assert!(
                end.done && out.waited + end.waited >= Duration::from_millis(1500),
                "held until the release was done: {out:?} {end:?} {}",
                std::fs::read_to_string(dir.join("fan.log")).unwrap_or_default()
            );
            assert!(out.waited + end.waited < Duration::from_millis(10_500));
            assert_eq!(fan(&dir), "running");
        } else {
            assert!(
                out.waited >= Duration::from_millis(1200),
                "a sleep waits its moment for it: {out:?}"
            );
            one.agent.notice(PowerNotice::Resume);
        }
        wait_for("given back", || fan(&dir) == "running");
        let log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
        assert_eq!(log.matches("release arg").count(), 1, "run once: {log}");
    }
}

// ----- lane hold-close: a clean close of the desktop in a kept time -----

/// How the give-back at a close came out, waited for at most `limit`.
fn close_outcome(one: &FedAgent, limit: Duration) -> super::desktop::CloseState {
    use super::desktop::CloseState;
    let end = Instant::now() + limit;
    loop {
        let s = one.agent.close_state();
        if s != CloseState::Waiting || Instant::now() >= end {
            return s;
        }
        thread::sleep(Duration::from_millis(20));
    }
}
/// The `.json` hold records left in `dir`'s records folder.
fn records_left(dir: &Path) -> usize {
    std::fs::read_dir(dir.join("holds"))
        .map(|d| {
            d.filter_map(|e| e.ok())
                .filter(|e| e.path().extension().is_some_and(|x| x == "json"))
                .count()
        })
        .unwrap_or(0)
}
/// A kept desktop hold whose kept row the desktop has read (it reads the
/// host's state about twice a second).
fn kept_desktop_seen(limit_s: u32) -> (Rig, Arc<Holds>, FedAgent, PathBuf) {
    let kept = kept_desktop(limit_s);
    assert_eq!(row(&kept.1, "Fan").unwrap()["standing"], true);
    thread::sleep(Duration::from_millis(1200));
    kept
}

/// Lane hold-close (rig day 8, step 12): the desktop closed in a kept time
/// gives its hold back with its own record and token, then tells the host
/// ("Release now"). The host's row reads released (by hand), no alert
/// stands and nothing is left unsettled, so the next stack is neither
/// marked nor denied its keep; only then does the close say the host has
/// it. Nothing is held again while it closes.
#[test]
fn a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it() {
    use super::desktop::{CLOSE_CONFIRM_WAIT, CloseState};
    let (_rig, holds, one, dir) = kept_desktop_seen(10);
    assert_eq!(fan(&dir), "held", "kept");
    assert_eq!(row(&holds, "Fan").unwrap()["state"], "held");
    let (names, wait) = one.agent.begin_close();
    assert_eq!(names, vec!["Fan".to_owned()]);
    assert_eq!(wait, Duration::from_secs(10) + CLOSE_CONFIRM_WAIT);
    // Never confirmed before the host's row reads released.
    let end = Instant::now() + wait;
    let outcome = loop {
        let s = one.agent.close_state();
        if s == CloseState::Confirmed {
            let r = row(&holds, "Fan").unwrap();
            assert_eq!(r["state"], "released", "confirmed early: {r}");
        }
        if s != CloseState::Waiting || Instant::now() >= end {
            break s;
        }
        thread::sleep(Duration::from_millis(20));
    };
    assert_eq!(outcome, CloseState::Confirmed);
    assert_eq!(fan(&dir), "running", "given back");
    let r = row(&holds, "Fan").unwrap();
    assert_eq!(r["state"], "released", "{r}");
    assert_eq!(r["ended"], "by_hand", "{r}");
    {
        let inner = holds.inner.lock().unwrap();
        assert!(inner.alerts.is_empty(), "no alert");
        assert!(inner.unsettled.is_empty(), "nothing unsettled");
    }
    let status = one.agent.status();
    assert!(status["held"].as_array().unwrap().is_empty(), "{status}");
    assert_eq!(records_left(&dir), 0, "no record left for the helper");
    // The release ran once (the host's request was answered from it).
    let log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
    assert_eq!(log.matches("release arg").count(), 1, "{log}");
    // Nothing is held while it closes.
    let (outcome, detail) = one.agent.handle("Fan", "hold", 90);
    assert_eq!(outcome, "refused", "{detail:?}");
    assert!(
        detail.as_deref().unwrap().contains("Strehl is closing"),
        "{detail:?}"
    );
    assert_eq!(fan(&dir), "running");
}

/// Lane hold-close: a release that fails at the close is never reported
/// released, and the host is not told: its row stays held, as when a
/// desktop is lost (it then reads unknown, with its alert, and the next
/// stack is marked, as before this lane). The close is unconfirmed at once;
/// the record stays for the watchdog helper.
#[test]
fn a_close_whose_release_fails_is_not_confirmed() {
    use super::desktop::CloseState;
    let (_rig, holds, one, dir) = kept_desktop_seen(10);
    std::fs::write(dir.join("fan.fail-release"), "always").unwrap();
    let (names, wait) = one.agent.begin_close();
    assert_eq!(names, vec!["Fan".to_owned()]);
    assert_eq!(close_outcome(&one, wait), CloseState::Unconfirmed);
    assert_eq!(fan(&dir), "held");
    let end = Instant::now() + Duration::from_secs(3);
    while Instant::now() < end {
        let r = row(&holds, "Fan").unwrap();
        assert_eq!(r["state"], "held", "not told: {r}");
        thread::sleep(Duration::from_millis(50));
    }
    assert_eq!(one.agent.close_state(), CloseState::Unconfirmed);
    assert!(records_left(&dir) >= 1, "its record stays for the helper");
}

/// Lane hold-close: a capture's own hold is left as before at a close (the
/// watchdog helper releases it when the process has gone, and the host
/// marks the stack from its last contact); a close waits for nothing.
#[test]
fn a_close_leaves_a_captures_own_hold_as_before() {
    use super::desktop::CloseState;
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":0})]
    });
    let holds = Arc::new(Holds::open_for_test(rig.config()));
    let dir = rig.dir.path().join("one");
    let one = FedAgent::start(&holds, &dir, Some(0.0), 10);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    let mut log = journal(&rig, "s1");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.settled(&mut log).unwrap();
    assert_eq!(fan(&dir), "held");
    thread::sleep(Duration::from_millis(1200));
    let (names, wait) = one.agent.begin_close();
    assert!(names.is_empty(), "{names:?}");
    assert_eq!(wait, Duration::ZERO);
    assert_eq!(one.agent.close_state(), CloseState::Confirmed);
    assert_eq!(fan(&dir), "held");
    assert_eq!(row(&holds, "Fan").unwrap()["state"], "held");
    assert_eq!(records_left(&dir), 1);
}

/// Lane hold-close: with nothing held, a close waits for nothing.
#[test]
fn a_close_with_nothing_held_waits_for_nothing() {
    use super::desktop::CloseState;
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":30})]
    });
    let holds = Arc::new(Holds::open_for_test(rig.config()));
    let dir = rig.dir.path().join("one");
    let one = FedAgent::start(&holds, &dir, Some(0.0), 10);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    let (names, wait) = one.agent.begin_close();
    assert!(names.is_empty());
    assert_eq!(wait, Duration::ZERO);
    assert_eq!(one.agent.close_state(), CloseState::Confirmed);
}

// ----- review of lane hold-close (reviews/hold-close.md) -----

/// Review of hold-close, H1: a session end that comes while a close's own
/// release runs (the owner closes Strehl, then shuts the PC down) is held until
/// that release is done, as session-hold round 3 made it for a release the
/// host asked for. Fails on e58a1e8d9: `leave` counts only releases not yet
/// marked as a notice's, and the close marks its own.
#[test]
fn review_a_session_end_during_a_close_waits_for_its_release() {
    use super::desktop::PowerNotice;
    let (_rig, _holds, one, dir) = kept_desktop_seen(10);
    std::fs::write(dir.join("fan.slow-release"), "3").unwrap();
    let (names, _) = one.agent.begin_close();
    assert_eq!(names, vec!["Fan".to_owned()]);
    wait_for("the release started", || {
        std::fs::read_to_string(dir.join("fan.log"))
            .unwrap_or_default()
            .contains("release started")
    });
    thread::sleep(Duration::from_millis(500));
    let q = one.agent.notice(PowerNotice::QueryEndSession);
    let e = one.agent.notice(PowerNotice::EndSession { ending: true });
    assert!(
        e.done && q.waited + e.waited >= Duration::from_millis(1500),
        "held until the close's release was done: {q:?} {e:?}"
    );
    assert_eq!(fan(&dir), "running");
}

/// Review of hold-close, H1: a sleep that comes while a close's own release
/// runs waits its moment for it, as for any release under way.
#[test]
fn review_a_sleep_during_a_close_waits_its_moment() {
    use super::desktop::PowerNotice;
    let (_rig, _holds, one, dir) = kept_desktop_seen(10);
    std::fs::write(dir.join("fan.slow-release"), "3").unwrap();
    let _ = one.agent.begin_close();
    wait_for("the release started", || {
        std::fs::read_to_string(dir.join("fan.log"))
            .unwrap_or_default()
            .contains("release started")
    });
    thread::sleep(Duration::from_millis(500));
    let out = one.agent.notice(PowerNotice::Suspend);
    assert!(
        out.waited >= Duration::from_millis(1200),
        "a sleep waits its moment for it: {out:?}"
    );
    one.agent.notice(PowerNotice::Resume);
    wait_for("given back", || fan(&dir) == "running");
}

/// Review of hold-close, H1 (the other order): a close that comes between
/// `WM_QUERYENDSESSION` and `WM_ENDSESSION` does not cut the session end's
/// wait for the release the notice began. Fails on e58a1e8d9: the close
/// replaces the notice with its own, whose limit counts nothing.
#[test]
fn review_a_close_during_a_session_end_keeps_its_wait() {
    use super::desktop::PowerNotice;
    let (_rig, _holds, one, dir) = kept_desktop_seen(20);
    std::fs::write(dir.join("fan.slow-release"), "6").unwrap();
    let q = one.agent.notice(PowerNotice::QueryEndSession);
    assert!(!q.done, "{q:?}");
    let _ = one.agent.begin_close();
    let e = one.agent.notice(PowerNotice::EndSession { ending: true });
    assert!(
        e.done && e.waited >= Duration::from_secs(1),
        "the end holds for the rest: {q:?} {e:?}"
    );
    assert_eq!(fan(&dir), "running");
}

/// Review of hold-close: what the close reads in the host's state. Released
/// only when every row of this desktop reads released (not by a watchdog)
/// and nothing is asked of it; standing only a held standing row of this
/// desktop; releasing a releasing row of this desktop or a release asked of
/// it. Other desktops' rows count for none of them.
#[test]
fn a_close_reads_the_hosts_rows_of_this_desktop_only() {
    use super::desktop::host_reads_for_test as reads;
    let state = |active: Value, requests: Value| json!({"holds":{"active":active,"desktop_requests":requests}});
    let row = |desktop: &str, st: &str, ended: Value, standing: bool| json!({"name":"Fan","desktop":desktop,"state":st,"ended":ended,"standing":standing});
    let none = json!([]);
    // (released, standing, releasing)
    assert_eq!(
        reads(&state(none.clone(), none.clone()), "me", "Fan"),
        (true, false, false)
    );
    let s = state(
        json!([row("me", "released", json!("by_hand"), true)]),
        none.clone(),
    );
    assert_eq!(reads(&s, "me", "Fan"), (true, false, false));
    let s = state(
        json!([row("me", "released", json!("watchdog"), true)]),
        none.clone(),
    );
    assert_eq!(
        reads(&s, "me", "Fan"),
        (false, false, false),
        "a watchdog's"
    );
    let asked = json!([{"name":"Fan","desktop":"me","action":"release","id":1}]);
    let s = state(
        json!([row("me", "released", json!("by_hand"), true)]),
        asked.clone(),
    );
    assert_eq!(reads(&s, "me", "Fan"), (false, false, true), "still asked");
    let s = state(json!([row("me", "held", Value::Null, true)]), none.clone());
    assert_eq!(reads(&s, "me", "Fan"), (false, true, false));
    let s = state(json!([row("me", "held", Value::Null, false)]), none.clone());
    assert_eq!(reads(&s, "me", "Fan"), (false, false, false), "a capture's");
    let s = state(
        json!([row("me", "releasing", Value::Null, true)]),
        none.clone(),
    );
    assert_eq!(reads(&s, "me", "Fan"), (false, false, true));
    let s = state(
        json!([row("me", "unknown", Value::Null, true)]),
        none.clone(),
    );
    assert_eq!(reads(&s, "me", "Fan"), (false, false, false));
    let s = state(json!([row("other", "releasing", Value::Null, true)]), none);
    assert_eq!(
        reads(&s, "me", "Fan"),
        (true, false, false),
        "another desktop's"
    );
}

/// Starts the host's own release of the kept `Fan` (its kept time ended) on
/// a thread of its own, and waits until its row reads releasing.
fn host_releases_kept(holds: &Arc<Holds>) -> thread::JoinHandle<()> {
    let h = holds.clone();
    let t = thread::spawn(move || h.release_kept_due(Instant::now() + Duration::from_secs(3600)));
    wait_for("the host releasing", || {
        row(holds, "Fan").is_some_and(|r| r["state"] == "releasing")
    });
    t
}

/// Review of hold-close, H2: the kept time ends just before the close and
/// this desktop has not read it yet (its last reading shows the hold
/// standing). The close gives the hold back; "Release now" is refused (the
/// host is releasing it already); a state read after that shows the host
/// releasing, so the close waits until its request is answered, in order:
/// the row reads released, `between_stacks`. Fails on 2fd6b0141 (the close
/// ended Unconfirmed at the refusal, and the request was never answered).
#[test]
fn a_close_as_the_kept_time_ends_waits_for_the_hosts_own_release() {
    use super::desktop::CloseState;
    use std::sync::atomic::Ordering;
    let (_rig, holds, one, dir) = kept_desktop_seen(10);
    one.paused.store(true, Ordering::Relaxed);
    let release = host_releases_kept(&holds);
    let (names, wait) = one.agent.begin_close();
    assert_eq!(names, vec!["Fan".to_owned()]);
    wait_for("given back", || fan(&dir) == "running");
    // Its give-back done here (the record gone; then it is told).
    wait_for("given back here", || {
        one.agent.status()["released_here"]
            .as_array()
            .is_some_and(|r| r.iter().any(|x| x["name"] == "Fan"))
    });
    // Told now, against the reading from before the host's release: refused.
    // With no reading since, it waits (a moment) for one.
    let until = Instant::now() + Duration::from_millis(500);
    while Instant::now() < until {
        assert_eq!(one.agent.close_state(), CloseState::Waiting);
        thread::sleep(Duration::from_millis(20));
    }
    // The desktop's next reading (by hand, so its timing is the test's): the
    // host releasing it, its request in it. The desktop answers it from its
    // give-back; while that reading is the last, the close still waits.
    let read = || json!({"capabilities":{"holds":true},"holds":holds.public()});
    let reading = read();
    assert_eq!(reading["holds"]["active"][0]["state"], "releasing");
    one.agent.observe(&reading, "", "");
    wait_for("answered", || {
        row(&holds, "Fan").is_some_and(|r| r["state"] == "released")
    });
    assert_eq!(one.agent.close_state(), CloseState::Waiting);
    // The reading after it: released.
    one.agent.observe(&read(), "", "");
    let end = Instant::now() + wait;
    let outcome = loop {
        let s = one.agent.close_state();
        if s != CloseState::Waiting || Instant::now() >= end {
            break s;
        }
        thread::sleep(Duration::from_millis(20));
    };
    assert_eq!(outcome, CloseState::Confirmed);
    one.paused.store(false, Ordering::Relaxed);
    release.join().unwrap();
    let r = row(&holds, "Fan").unwrap();
    assert_eq!(
        (r["state"].clone(), r["ended"].clone()),
        (json!("released"), json!("between_stacks")),
        "{r}"
    );
    assert!(holds.inner.lock().unwrap().alerts.is_empty());
    let log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
    assert_eq!(log.matches("release arg").count(), 1, "{log}");
}

/// Review of hold-close, H2: this desktop's last reading shows the host
/// releasing the hold (its request not there yet). The close gives it back,
/// does not tell the host, and waits until the host's request is answered.
/// Fails on 2fd6b0141 (nothing standing: the close waited for nothing).
#[test]
fn a_close_gives_back_a_hold_the_host_is_releasing_and_waits_for_its_answer() {
    use super::desktop::CloseState;
    use std::sync::atomic::Ordering;
    let (_rig, holds, one, dir) = kept_desktop_seen(10);
    one.paused.store(true, Ordering::Relaxed);
    let release = host_releases_kept(&holds);
    // The reading a desktop gets between the row turning releasing and the
    // host's request: no request in it.
    let mut public = holds.public();
    public["desktop_requests"] = json!([]);
    one.agent.observe(
        &json!({"capabilities":{"holds":true},"holds":public}),
        "",
        "",
    );
    thread::sleep(Duration::from_millis(600));
    let (names, wait) = one.agent.begin_close();
    assert_eq!(names, vec!["Fan".to_owned()]);
    assert!(wait > Duration::ZERO);
    one.paused.store(false, Ordering::Relaxed);
    let end = Instant::now() + wait;
    let outcome = loop {
        let s = one.agent.close_state();
        if s == CloseState::Confirmed {
            let r = row(&holds, "Fan").unwrap();
            assert_eq!(r["state"], "released", "confirmed early: {r}");
        }
        if s != CloseState::Waiting || Instant::now() >= end {
            break s;
        }
        thread::sleep(Duration::from_millis(20));
    };
    assert_eq!(outcome, CloseState::Confirmed);
    release.join().unwrap();
    let r = row(&holds, "Fan").unwrap();
    assert_eq!(
        (r["state"].clone(), r["ended"].clone()),
        (json!("released"), json!("between_stacks")),
        "{r}"
    );
    assert_eq!(fan(&dir), "running");
    let log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
    assert_eq!(log.matches("release arg").count(), 1, "{log}");
}

/// Review of hold-close: "Release now" refused and no state read after it
/// (the host's state cannot be read): never confirmed; the close goes on as
/// before, Unconfirmed, within a few seconds.
#[test]
fn a_close_whose_host_refused_and_is_not_read_again_is_not_confirmed() {
    use super::desktop::CloseState;
    use std::sync::atomic::Ordering;
    let (_rig, holds, one, dir) = kept_desktop_seen(10);
    one.paused.store(true, Ordering::Relaxed);
    let release = host_releases_kept(&holds);
    let (_, wait) = one.agent.begin_close();
    let t = Instant::now();
    assert_eq!(close_outcome(&one, wait), CloseState::Unconfirmed);
    assert!(t.elapsed() < Duration::from_secs(6), "{:?}", t.elapsed());
    assert_eq!(fan(&dir), "running", "given back here all the same");
    one.paused.store(false, Ordering::Relaxed);
    release.join().unwrap();
}

/// Review of hold-close: a close during a release the host asked for
/// ("Release now", 3 s) waits for it (it is not of its own, but the process
/// must not end under it) and is confirmed only when it is done.
#[test]
fn a_close_during_a_release_the_host_asked_for_waits_for_it() {
    use super::desktop::CloseState;
    let (_rig, holds, one, dir) = kept_desktop_seen(10);
    std::fs::write(dir.join("fan.slow-release"), "3").unwrap();
    holds.release_now("Fan").unwrap();
    wait_for("the release started", || {
        std::fs::read_to_string(dir.join("fan.log"))
            .unwrap_or_default()
            .contains("release started")
    });
    let (names, wait) = one.agent.begin_close();
    assert!(names.is_empty(), "{names:?}");
    assert!(wait >= Duration::from_secs(10), "{wait:?}");
    assert_eq!(one.agent.close_state(), CloseState::Waiting);
    assert_eq!(close_outcome(&one, wait), CloseState::Confirmed);
    assert_eq!(fan(&dir), "running");
    wait_for("the host's row", || {
        row(&holds, "Fan").is_some_and(|r| r["state"] == "released")
    });
}

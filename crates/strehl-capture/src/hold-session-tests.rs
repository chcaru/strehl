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
        if how == "watchdog" {
            let swept = sweep(&rig.config().records);
            assert!(
                swept.iter().any(|s| s.name == "Heating" && s.released),
                "{swept:?}"
            );
        } else {
            let again = Holds::open_for_test(rig.config());
            assert_eq!(again.public()["startup_sweep"][0]["released"], true);
        }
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

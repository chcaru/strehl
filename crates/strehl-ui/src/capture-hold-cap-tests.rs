//! Lane cap-words: the cap's arithmetic at its edges, day 10's fifth stack,
//! and the words.
use super::*;
use crate::capture_workspace::fixture::{self, Fixture};
use crate::capture_workspace::holds::View;

const NOW: u64 = 1_797_543_594_000; // 2026-12-17 13:39:54 (local, the rig's)

fn times(planes: usize, plane_s: f64) -> StackTimes {
    StackTimes {
        before_s: 0.0,
        setup_s: 1.5,
        planes_s: vec![plane_s; planes],
    }
}
fn standing(cap_in_ms: u64) -> CapHold {
    CapHold::Standing {
        cap_ms: NOW + cap_in_ms,
        settle_until_ms: None,
    }
}

#[test]
fn a_plan_that_ends_exactly_at_the_cap_ends_inside_it() {
    // 10 planes of 10 s after 1.5 s: the last ends 101.5 s from now.
    let t = times(10, 10.0);
    assert_eq!(cap_fall(NOW, &t, standing(101_500)), None);
    assert_eq!(
        cap_fall(NOW, &t, standing(101_499)),
        Some(CapFall {
            cap_ms: NOW + 101_499,
            plane: 10
        })
    );
    // The cap during plane 4 (it runs from 31.5 s to 41.5 s).
    assert_eq!(cap_fall(NOW, &t, standing(35_000)).unwrap().plane, 4);
    // At a plane's end exactly, the next plane is the one without it.
    assert_eq!(cap_fall(NOW, &t, standing(41_500)).unwrap().plane, 5);
}

#[test]
fn a_hold_already_past_its_cap_falls_before_the_first_plane() {
    let t = times(10, 10.0);
    let past = CapHold::Standing {
        cap_ms: NOW - 60_000,
        settle_until_ms: None,
    };
    let fall = cap_fall(NOW, &t, past).unwrap();
    assert_eq!(fall.plane, 0);
    let line = before_start_line("Heating", fall, 10, past, Some(91), 90);
    assert!(line.contains("before the first of 10 planes"), "{line}");
    // The cap inside a standing hold's settle: before the first plane too.
    let settling = CapHold::Standing {
        cap_ms: NOW + 60_000,
        settle_until_ms: Some(NOW + 120_000),
    };
    assert_eq!(cap_fall(NOW, &t, settling).unwrap().plane, 0);
}

#[test]
fn a_fresh_hold_counts_its_settle_and_warm_up_from_when_it_goes_on() {
    // A 10 min warm-up before the hold, a 15 min settle in it, a 90 min cap:
    // 75 min of the cap are left for planes (less the 1.5 s first move).
    let t = StackTimes {
        before_s: 600.0,
        setup_s: 1.5,
        planes_s: vec![60.0; 100],
    };
    let fresh = CapHold::Fresh {
        settle_s: 900,
        max_minutes: 90,
    };
    let fall = cap_fall(NOW, &t, fresh).unwrap();
    // Plane 75 ends 75 min + 1.5 s after the settle: past the cap.
    assert_eq!(fall.plane, 75);
    assert_eq!(fall.cap_ms, NOW + 600_000 + 90 * 60_000);
    // 74 planes fit: no line.
    let short = StackTimes {
        planes_s: vec![60.0; 74],
        ..t.clone()
    };
    assert_eq!(cap_fall(NOW, &short, fresh), None);
    // A cap shorter than the settle: before the first plane.
    let tight = CapHold::Fresh {
        settle_s: 900,
        max_minutes: 10,
    };
    assert_eq!(cap_fall(NOW, &t, tight).unwrap().plane, 0);
}

/// Day 10's fifth stack (B5), as the plan view had it at 13:39:54.
fn b5(inside: bool) -> Snapshot {
    let mut s = fixture::snapshot(Fixture::Plan);
    fixture::add_cap_kept(&mut s, inside);
    s
}

#[test]
fn day_10s_fifth_stack_is_timed_as_the_plan_view_times_it() {
    let s = b5(false);
    assert!(s.host_error.is_none(), "{:?}", s.host_error);
    let t = stack_times(&s).unwrap();
    assert_eq!(t.planes_s.len(), 70);
    // The same total as the plan view's "21 min" (stack_seconds_at).
    let total = t.setup_s + t.planes_s.iter().sum::<f64>();
    let shown = crate::capture_workspace::plan::stack_seconds(&s, 70, 500).unwrap();
    assert!((total - shown).abs() < 1e-6, "{total} {shown}");
    assert_eq!((shown / 60.0).round(), 21.0);
    // The cap 948.6 s after 13:39:54 falls during plane 52 by this estimate
    // (the rig: plane 54 was being taken).
    let fall = cap_fall(
        NOW,
        &t,
        CapHold::Standing {
            cap_ms: NOW + 948_600,
            settle_until_ms: Some(NOW - 74 * 60_000 + 900_000),
        },
    )
    .unwrap();
    assert_eq!(fall.plane, 52);
}

#[test]
fn the_plan_view_says_where_a_kept_holds_cap_falls() {
    let s = b5(false);
    let view = View::read(&s).unwrap();
    // The host gave no line (as on day 10).
    assert!(view.cap_lines().is_empty());
    let now = super::super::now_unix_ms();
    let lines = plan_cap_lines(&view, &s, now);
    assert_eq!(lines.len(), 1, "{lines:?}");
    let line = &lines[0];
    assert!(
        line.starts_with("Heating will be released at about ")
            && line.contains(", during plane 52 of 70: it has been held 74 of its 90 minutes; release it now and Start holds it afresh after its settle, or split the stack"),
        "{line}"
    );
    // Inside the cap: no line.
    let s = b5(true);
    let view = View::read(&s).unwrap();
    assert!(plan_cap_lines(&view, &s, now).is_empty());
}

#[test]
fn the_plan_view_says_where_a_fresh_holds_cap_falls() {
    let mut s = fixture::snapshot(Fixture::Plan);
    fixture::add_cap_fresh(&mut s);
    assert!(s.host_error.is_none(), "{:?}", s.host_error);
    let view = View::read(&s).unwrap();
    let lines = plan_cap_lines(&view, &s, super::super::now_unix_ms());
    assert_eq!(lines.len(), 1, "{lines:?}");
    assert!(
        lines[0].contains(" of 300: its 90 minutes count from when it goes on, its 900 s settle included; raise its cap or split the stack"),
        "{}",
        lines[0]
    );
}

#[test]
fn no_hold_configured_or_switched_off_gives_no_line() {
    let now = super::super::now_unix_ms();
    // No hold configured.
    let mut s = b5(false);
    let mut state = s.state.clone();
    state["holds"]["entries"] = serde_json::json!([]);
    state["holds"]["active"] = serde_json::json!([]);
    state["holds"]["plan"]["names"] = serde_json::json!([]);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    assert!(plan_cap_lines(&view, &s, now).is_empty());
    // Switched off: not taken by the plan, and disabled.
    let mut s = b5(false);
    let mut state = s.state.clone();
    state["holds"]["entries"][0]["enabled"] = serde_json::json!(false);
    state["holds"]["plan"]["names"] = serde_json::json!([]);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    assert!(plan_cap_lines(&view, &s, now).is_empty());
    // Enabled but not taken by this plan (its `when` not met): no line.
    let mut s = b5(false);
    let mut state = s.state.clone();
    state["holds"]["plan"]["names"] = serde_json::json!(["Fan"]);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    assert!(plan_cap_lines(&view, &s, now).is_empty());
}

#[test]
fn with_no_estimate_the_hosts_line_stays() {
    let mut s = b5(false);
    let mut state = s.state.clone();
    state["exposure"]["shutter"] = serde_json::Value::Null;
    state["holds"]["plan"]["caps"] = serde_json::json!([{"name":"Heating","after_plane":50,
        "planned":70,"kept":true,"held_min":74,
        "message":"Heating will be released after plane 50 of 70: it has been held 74 of its 90 minutes"}]);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    assert_eq!(
        plan_cap_lines(&view, &s, super::super::now_unix_ms()),
        view.cap_lines()
    );
}

#[test]
fn at_the_cap_the_words_say_why_and_from_which_plane() {
    let mut s = fixture::snapshot(Fixture::Flight);
    fixture::add_capped(&mut s);
    let view = View::read(&s).unwrap();
    let a = &view.active[0];
    assert_eq!(super::super::held_line(a), "Heating released");
    let line = capped_line(a, None, cap_plane(&s, a));
    let at = super::super::clock_at(a.until_unix_ms.unwrap());
    assert_eq!(
        line,
        format!(
            "Heating released by its 90-minute cap at {at}: the stack is not held from plane 54"
        )
    );
    // No mark (yet, or a cap between stacks): the cap and its time only.
    let mut none = s.clone();
    none.cap_marks.clear();
    assert_eq!(
        capped_line(a, None, cap_plane(&none, a)),
        format!("Heating released by its 90-minute cap at {at}")
    );
    // A mark far from this cap's time is another one's.
    let mut far = s.clone();
    far.cap_marks[0].unix_ms = a.until_unix_ms.unwrap() + 6 * 60_000;
    assert_eq!(cap_plane(&far, a), None);
}

#[test]
fn the_journal_gives_the_caps_marks() {
    let journal = br#"{"event":"hold_applied","unix_ms":1,"data":{"name":"Heating"}}
{"event":"hold_marked","unix_ms":1797544558000,"data":{"name":"Heating","from_plane":54,"reason":"cap"}}
{"event":"hold_marked","unix_ms":1797544559000,"data":{"name":"Fan","from_plane":3,"reason":"by_hand"}}
not json
"#;
    assert_eq!(
        crate::capture_client::cap_marks_of(journal),
        vec![crate::capture_client::CapMark {
            name: "Heating".into(),
            from_plane: 54,
            unix_ms: 1_797_544_558_000
        }]
    );
}

/// Day 10's B5 journal line as the receiver stored it
/// (`caps\day10\stack-1797543597643-115392\events.jsonl`, sequence 495),
/// read from a run folder as the client reads it, and the plane found for
/// B5's row (its cap 1797544542628, held since 1797539142628).
#[test]
fn the_runs_journal_gives_day_10s_mark_from_plane_54() {
    let dir = tempfile::tempdir().unwrap();
    let run = dir.path().join("stack-1797543597643-115392");
    std::fs::create_dir(&run).unwrap();
    let mut journal = String::from(
        r#"{"data":{"from_plane":54,"name":"Heating","reason":"cap"},"event":"hold_marked","sequence":495,"unix_ms":1797544558217}
"#,
    );
    std::fs::write(run.join("events.jsonl"), &journal).unwrap();
    let mut s = fixture::snapshot(Fixture::Flight);
    fixture::add_capped(&mut s);
    s.cap_marks.clear();
    let mut state = s.state.clone();
    state["holds"]["active"][0]["until_unix_ms"] = serde_json::json!(1_797_544_542_628u64);
    state["holds"]["active"][0]["held_at_unix_ms"] = serde_json::json!(1_797_539_142_628u64);
    s.set_state(state);
    s.in_progress = Some(crate::capture_client::InProgress {
        folder: run.clone(),
        idle: std::time::Duration::ZERO,
        test: false,
    });
    let folders = crate::capture_client::cap_mark_folders(&s);
    // `STREHL_CAP_WORDS=off`: no journal is read, as on main.
    if !cap_words_on() {
        assert!(folders.is_empty());
        return;
    }
    assert_eq!(folders, vec![run.clone()]);
    let mut cache = std::collections::HashMap::new();
    s.cap_marks = crate::capture_client::read_cap_marks(folders.clone(), &mut cache);
    let view = View::read(&s).unwrap();
    let a = &view.active[0];
    assert_eq!(cap_plane(&s, a), Some(54));
    assert_eq!(
        capped_line(a, None, cap_plane(&s, a)),
        format!(
            "Heating released by its 90-minute cap at {}: the stack is not held from plane 54",
            super::super::clock_at(1_797_544_542_628)
        )
    );
    // The journal grows (the release at the stack's end): read again.
    journal.push_str(
        r#"{"data":{"ended":"cap","name":"Heating"},"event":"hold_released","sequence":641,"unix_ms":1797544841749}
"#,
    );
    std::fs::write(run.join("events.jsonl"), &journal).unwrap();
    assert_eq!(
        crate::capture_client::read_cap_marks(folders, &mut cache).len(),
        1
    );
    // No row ended by a cap: nothing is read.
    let mut state = s.state.clone();
    state["holds"]["active"][0]["ended"] = serde_json::json!("capture_end");
    s.set_state(state);
    assert!(crate::capture_client::cap_mark_folders(&s).is_empty());
}

#[test]
fn only_off_gives_the_words_as_before() {
    for v in ["off", "OFF", " Off "] {
        assert!(cap_words_off(Some(v)), "{v:?}");
    }
    for v in [None, Some(""), Some("on"), Some("0"), Some("offf")] {
        assert!(!cap_words_off(v), "{v:?}");
    }
}

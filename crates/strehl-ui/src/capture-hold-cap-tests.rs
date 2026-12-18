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
        line.starts_with("Heating will be released at ")
            && line.contains(", about plane 52 of 70: it has been held 74 of its 90 minutes; release it now and Start holds it afresh after its settle, or split the stack"),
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
        lines[0].contains(" of 300: its 90 minutes count from when it goes on, its 900 s settle included; split the stack, or raise this hold's limit (max_minutes, now 90, in the holds file on the camera host)"),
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
            "Heating released by its 90-minute cap at {at}: planes from 54 on were shot without Heating held"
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
            "Heating released by its 90-minute cap at {}: planes from 54 on were shot without Heating held",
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

// ----- review of lane cap-words (cap-words-review.md) -----

/// Review R1: a kept hold whose plan is longer than a fresh hold's own cap
/// would allow. "Release it now and Start holds it afresh" does not help: the
/// fresh hold (900 s settle, 90 minutes) is released by its cap too. The line
/// should not offer release-now as the remedy in that case.
#[test]
fn review_a_kept_hold_is_not_told_release_now_when_a_fresh_hold_would_be_capped_too() {
    let mut s = b5(false);
    let mut state = s.state.clone();
    state["plan"]["end"] = serde_json::json!(58000 + 299 * 17);
    state["planned"] = serde_json::json!(300);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    let lines = plan_cap_lines(&view, &s, super::super::now_unix_ms());
    assert_eq!(lines.len(), 1, "{lines:?}");
    // The same plan with a fresh hold is capped as well.
    let mut f = fixture::snapshot(Fixture::Plan);
    fixture::add_cap_fresh(&mut f);
    let fview = View::read(&f).unwrap();
    assert_eq!(
        plan_cap_lines(&fview, &f, super::super::now_unix_ms()).len(),
        1
    );
    assert!(
        !lines[0].contains("release it now and Start holds it afresh"),
        "a fresh hold would be released by its cap too: {}",
        lines[0]
    );
}

/// Review R5: a one-minute cap reads "its 1 minute count from".
#[test]
fn review_a_one_minute_cap_reads_in_good_english() {
    let fall = CapFall {
        cap_ms: NOW + 60_000,
        plane: 3,
    };
    let line = before_start_line(
        "Heating",
        fall,
        10,
        CapHold::Fresh {
            settle_s: 0,
            max_minutes: 1,
        },
        None,
        1,
    );
    assert!(!line.contains("1 minute count "), "{line}");
}

/// Review D (indicative only): how long `read_cap_marks` holds the capture
/// client's thread. `REVIEW_JOURNALS` names a folder of run folders, each
/// with an `events.jsonl`; the first is grown by one line per round, as a
/// capture in flight grows its journal between the client's reads.
#[test]
#[ignore = "review timing; needs REVIEW_JOURNALS"]
fn review_time_read_cap_marks() {
    use std::io::Write;
    let root = std::path::PathBuf::from(std::env::var("REVIEW_JOURNALS").unwrap());
    let mut folders: Vec<std::path::PathBuf> = std::fs::read_dir(&root)
        .unwrap()
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.join("events.jsonl").is_file())
        .collect();
    folders.sort();
    let total: u64 = folders
        .iter()
        .map(|f| std::fs::metadata(f.join("events.jsonl")).unwrap().len())
        .sum();
    let mut cache = std::collections::HashMap::new();
    let t = std::time::Instant::now();
    let marks = crate::capture_client::read_cap_marks(folders.clone(), &mut cache);
    println!(
        "review: first read of {} journals, {} bytes: {:.1} ms, {} marks",
        folders.len(),
        total,
        t.elapsed().as_secs_f64() * 1000.0,
        marks.len()
    );
    let grow = folders[0].join("events.jsonl");
    let mut worst = 0.0f64;
    for i in 0..10 {
        let mut f = std::fs::OpenOptions::new()
            .append(true)
            .open(&grow)
            .unwrap();
        writeln!(
            f,
            "{{\"event\":\"review_grow\",\"sequence\":{i},\"unix_ms\":0}}"
        )
        .unwrap();
        drop(f);
        let t = std::time::Instant::now();
        let _ = crate::capture_client::read_cap_marks(folders.clone(), &mut cache);
        worst = worst.max(t.elapsed().as_secs_f64() * 1000.0);
    }
    println!(
        "review: re-read after growth, {} bytes: worst of 10 {:.1} ms",
        std::fs::metadata(&grow).unwrap().len(),
        worst
    );
}

// ----- after the review -----

/// R1: day 10's kept hold over 300 planes is told what helps (a fresh hold
/// would be released by its cap too): split the stack or raise its limit,
/// named where it is set; a hold made in the desktop names its form field.
#[test]
fn a_kept_hold_capped_afresh_too_is_offered_only_what_helps() {
    let mut s = b5(false);
    let mut state = s.state.clone();
    state["plan"]["end"] = serde_json::json!(58000 + 299 * 17);
    state["planned"] = serde_json::json!(300);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    let now = super::super::now_unix_ms();
    let line = &plan_cap_lines(&view, &s, now)[0];
    assert!(
        line.contains(", about plane 52 of 300: it has been held 74 of its 90 minutes, and held afresh it would reach its limit too; split the stack, or raise this hold's limit (max_minutes, now 90, in the holds file on the camera host)"),
        "{line}"
    );
    // A hold made in the desktop: its "At most, min".
    let mut state = s.state.clone();
    state["holds"]["entries"][0]["defined"] = serde_json::json!("ui");
    state["holds"]["entries"][0]["max_minutes"] = serde_json::json!(100);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    let line = &plan_cap_lines(&view, &s, now)[0];
    assert!(
        line.ends_with(
            "; split the stack, or raise its \"At most, min\" (now 100) in the rig settings, then release it now so Start holds it afresh"
        ),
        "{line}"
    );
    // A limit set longer than the plan needs: release-now helps again.
    let mut state = s.state.clone();
    state["holds"]["entries"][0]["max_minutes"] = serde_json::json!(240);
    s.set_state(state);
    let view = View::read(&s).unwrap();
    let line = &plan_cap_lines(&view, &s, now)[0];
    assert!(
        line.ends_with(
            "; release it now and Start holds it afresh after its settle, or split the stack"
        ),
        "{line}"
    );
}

/// R5: one minute counts; more count.
#[test]
fn a_one_minute_cap_counts_and_ninety_count() {
    let fall = CapFall {
        cap_ms: NOW + 60_000,
        plane: 3,
    };
    let fresh = |m| CapHold::Fresh {
        settle_s: 0,
        max_minutes: m,
    };
    let one = before_start_line("Heating", fall, 10, fresh(1), None, 1);
    assert!(
        one.contains("its 1 minute counts from when it goes on"),
        "{one}"
    );
    let many = before_start_line("Heating", fall, 10, fresh(90), None, 90);
    assert!(
        many.contains("its 90 minutes count from when it goes on"),
        "{many}"
    );
    assert!(many.contains(", about plane 3 of 10:"), "{many}");
}

/// R4: a journal is read from where the last read ended, whole lines only;
/// one that shrank is read again; reading stops once every capped hold's
/// mark is found.
#[test]
fn the_journal_is_read_by_its_new_whole_lines_and_no_more_once_marked() {
    let dir = tempfile::tempdir().unwrap();
    let run = dir.path().join("run");
    std::fs::create_dir(&run).unwrap();
    let path = run.join("events.jsonl");
    let mark = r#"{"data":{"from_plane":54,"name":"Heating","reason":"cap"},"event":"hold_marked","sequence":495,"unix_ms":1797544558217}"#;
    let filler = r#"{"data":{"plane":53},"event":"capture_buffered","sequence":494,"unix_ms":1797544550000}"#;
    // A line still being written is not read.
    std::fs::write(&path, format!("{filler}\n{}", &mark[..40])).unwrap();
    let mut cache = std::collections::HashMap::new();
    let folders = vec![run.clone()];
    assert!(crate::capture_client::read_cap_marks(folders.clone(), &mut cache).is_empty());
    assert_eq!(cache[&run].0, filler.len() as u64 + 1);
    // Finished: found, from the offset on.
    std::fs::write(&path, format!("{filler}\n{mark}\n")).unwrap();
    let marks = crate::capture_client::read_cap_marks(folders.clone(), &mut cache);
    assert_eq!(marks.len(), 1);
    assert_eq!(cache[&run].0, std::fs::metadata(&path).unwrap().len());
    // Nothing new: the same marks, no reading.
    assert_eq!(
        crate::capture_client::read_cap_marks(folders.clone(), &mut cache),
        marks
    );
    // Replaced by a shorter file: read again from its start.
    std::fs::write(&path, format!("{filler}\n")).unwrap();
    assert!(crate::capture_client::read_cap_marks(folders, &mut cache).is_empty());
    // Complete once each capped row has its mark.
    let mut s = fixture::snapshot(Fixture::Flight);
    fixture::add_capped(&mut s);
    assert!(crate::capture_client::cap_marks_complete(&s));
    let mut none = s.clone();
    none.cap_marks.clear();
    assert!(!crate::capture_client::cap_marks_complete(&none));
    let mut state = s.state.clone();
    state["holds"]["active"][0]["ended"] = serde_json::json!("capture_end");
    s.set_state(state);
    assert!(
        !crate::capture_client::cap_marks_complete(&s),
        "no capped row"
    );
}

// ----- review of lane cap-words, second look (cap-words-review.md) -----

fn review_b5_planes(planes: u64, kept: bool) -> Snapshot {
    let mut s = if kept {
        b5(false)
    } else {
        let mut f = fixture::snapshot(Fixture::Plan);
        fixture::add_cap_fresh(&mut f);
        f
    };
    let mut state = s.state.clone();
    state["plan"]["end"] = serde_json::json!(58000 + (planes - 1) * 17);
    state["planned"] = serde_json::json!(planes);
    s.set_state(state);
    s
}
fn review_lines(s: &Snapshot) -> Vec<String> {
    let view = View::read(s).unwrap();
    plan_cap_lines(&view, s, super::super::now_unix_ms())
}

/// Second look, R1, the reviewer's own inputs either side of the line: B5's
/// kept hold (74 of 90 minutes held) with 200 planes, which a fresh hold
/// (900 s settle, 90 minutes) lasts, and 260, which it does not.
#[test]
fn review2_release_now_only_when_a_fresh_hold_lasts_the_plan() {
    let lines = review_lines(&review_b5_planes(200, true));
    assert_eq!(lines.len(), 1, "{lines:?}");
    assert!(
        lines[0].contains("release it now and Start holds it afresh"),
        "{}",
        lines[0]
    );
    assert!(
        review_lines(&review_b5_planes(200, false)).is_empty(),
        "a fresh hold lasts 200"
    );
    let lines = review_lines(&review_b5_planes(260, true));
    assert_eq!(lines.len(), 1, "{lines:?}");
    // Second look, S1 (the lane): the release now comes only after a longer
    // limit, never as the remedy alone.
    assert!(
        !lines[0].contains("release it now and Start holds it afresh after its settle"),
        "{}",
        lines[0]
    );
    assert!(
        lines[0].ends_with(", then release it now so Start holds it afresh"),
        "{}",
        lines[0]
    );
    assert!(lines[0].contains("split the stack"), "{}", lines[0]);
    assert_eq!(
        review_lines(&review_b5_planes(260, false)).len(),
        1,
        "a fresh hold is capped at 260"
    );
}

/// Second look, R2: a hold made in the desktop names its form's field; a file
/// hold names its file. Neither names the other's place.
#[test]
fn review2_the_remedy_names_where_the_limit_is_set() {
    let file = review_lines(&review_b5_planes(300, false));
    assert_eq!(file.len(), 1, "{file:?}");
    assert!(
        file[0].contains("max_minutes") && file[0].contains("holds file"),
        "{}",
        file[0]
    );
    assert!(!file[0].contains("At most"), "{}", file[0]);
    let mut s = review_b5_planes(300, false);
    let mut state = s.state.clone();
    state["holds"]["entries"][0]["defined"] = serde_json::json!("ui");
    s.set_state(state);
    let ui = review_lines(&s);
    assert_eq!(ui.len(), 1, "{ui:?}");
    assert!(ui[0].contains("At most, min"), "{}", ui[0]);
    assert!(!ui[0].contains("holds file"), "{}", ui[0]);
    println!("review2 file: {}\nreview2 ui: {}", file[0], ui[0]);
}

/// Second look, R3: a kept hold's time is exact, its plane estimated; a fresh
/// hold's both estimated.
#[test]
fn review2_about_goes_on_what_is_estimated() {
    let kept = review_lines(&review_b5_planes(70, true));
    assert_eq!(kept.len(), 1, "{kept:?}");
    assert!(
        kept[0].contains(", about plane ") && !kept[0].contains("at about"),
        "{}",
        kept[0]
    );
    let fresh = review_lines(&review_b5_planes(300, false));
    assert!(
        fresh[0].contains("at about") && fresh[0].contains(", about plane "),
        "{}",
        fresh[0]
    );
}

fn review_mark(plane: u64) -> String {
    format!(
        "{{\"event\":\"hold_marked\",\"sequence\":9,\"unix_ms\":1797543600000,\"data\":{{\"name\":\"Heating\",\"from_plane\":{plane},\"reason\":\"cap\"}}}}\n"
    )
}
fn review_filler(n: usize) -> String {
    (0..n)
        .map(|i| format!("{{\"event\":\"plane\",\"sequence\":{i},\"unix_ms\":0,\"data\":{{\"plane\":{i}}}}}\n"))
        .collect()
}
fn review_planes_of(marks: &[crate::capture_client::CapMark]) -> Vec<u64> {
    marks.iter().map(|m| m.from_plane).collect()
}

/// Second look, R4: the offset reader under a journal that grows by a half
/// line, shrinks, is replaced by a longer copy of itself, and is replaced by
/// different content.
#[test]
fn review2_the_offset_reader_survives_partial_lines_truncation_and_replacement() {
    use crate::capture_client::read_cap_marks;
    let dir = tempfile::tempdir().unwrap();
    let run = dir.path().join("run");
    std::fs::create_dir_all(&run).unwrap();
    let j = run.join("events.jsonl");
    let folders = vec![run.clone()];
    let mut cache = std::collections::HashMap::new();
    // A half line: the mark's first part only.
    let full = review_filler(50) + &review_mark(54);
    let cut = full.len() - 40;
    std::fs::write(&j, &full[..cut]).unwrap();
    assert!(
        read_cap_marks(folders.clone(), &mut cache).is_empty(),
        "half a line"
    );
    std::fs::write(&j, &full).unwrap();
    assert_eq!(
        review_planes_of(&read_cap_marks(folders.clone(), &mut cache)),
        vec![54]
    );
    // Read again unchanged: once, not twice.
    assert_eq!(
        review_planes_of(&read_cap_marks(folders.clone(), &mut cache)),
        vec![54]
    );
    // Replaced by a longer copy of itself (the receiver replaces the journal
    // with the controller's copy): still once.
    let longer = full.clone() + &review_filler(20);
    std::fs::write(&j, &longer).unwrap();
    assert_eq!(
        review_planes_of(&read_cap_marks(folders.clone(), &mut cache)),
        vec![54]
    );
    // Shrunk (a new, shorter journal): read again from its start.
    let short = review_filler(3) + &review_mark(7);
    std::fs::write(&j, &short).unwrap();
    assert_eq!(
        review_planes_of(&read_cap_marks(folders.clone(), &mut cache)),
        vec![7]
    );
    // Replaced by different content at least as long as what was read: the
    // reader cannot tell (no shrink); report what it gives.
    let other = review_filler(60) + &review_mark(61);
    std::fs::write(&j, &other).unwrap();
    let got = review_planes_of(&read_cap_marks(folders.clone(), &mut cache));
    println!("review2 replaced by other content: {got:?}");
    assert_eq!(got, vec![61], "replaced by other content");
}

/// Second look, R7: the words at the cap for a hold that is not the heating.
#[test]
fn review2_the_words_at_the_cap_for_other_names() {
    let mut s = fixture::snapshot(Fixture::Flight);
    fixture::add_capped(&mut s);
    let view = View::read(&s).unwrap();
    let mut a = view.active[0].clone();
    for name in ["Fan", "HVAC"] {
        a.name = name.to_owned();
        println!("review2 at the cap: {}", capped_line(&a, None, Some(54)));
    }
}

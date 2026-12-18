use super::*;

/// One base group of four at `ordinal` (plane `ordinal + 1`), `at` ms.
fn group(ordinal: u64, at: u64) -> String {
    let files: Vec<String> = (1..=4)
        .map(|m| {
            format!(
                r#"{{"group_id":"g{ordinal}","member_index":{m},"members":4,"plane":{},"sha256":"{:064x}","tier":"base"}}"#,
                ordinal + 1,
                ordinal * 10 + m
            )
        })
        .collect();
    format!(
        r#"{{"event":"capture_buffered","unix_ms":{at},"data":{{"exposure":{{"iso":100,"shutter":262154}},"ordinal":{ordinal},"target":1000,"tier":"base","response":{{"files":[{}],"camera_seconds":2.3}}}}}}"#,
        files.join(",")
    )
}

fn journal(extra: &[String]) -> String {
    let mut lines = vec![
        r#"{"event":"created","unix_ms":1000,"data":{}}"#.to_owned(),
        r#"{"event":"error_correction","unix_ms":1001,"data":{"enabled":true,"max_retakes":2}}"#
            .to_owned(),
        r#"{"event":"capture_intent","unix_ms":1002,"data":{"camera_status":{"model":"ILCE-7CR","pixel_shift_shots":4,"properties":{"FNumber":{"value":710},"LensName":{"value":"FE 100mm F2.8 Macro GM OSS"}}}}}"#
            .to_owned(),
    ];
    for ordinal in 0..4 {
        lines.push(group(ordinal, 2000 + ordinal * 10_000));
    }
    lines.extend(extra.iter().cloned());
    lines.join("\n")
}

#[test]
fn a_quiet_capture_lists_nothing_worth_a_look() {
    let record = read(&journal(&[]));
    assert_eq!(record.looks(), 0);
    assert_eq!(record.retakes, 0);
    assert_eq!(record.error_correction, Some(true));
    assert_eq!(record.camera.as_deref(), Some("ILCE-7CR"));
    assert_eq!(record.lens.as_deref(), Some("FE 100mm F2.8 Macro GM OSS"));
    assert_eq!(record.aperture, Some(7.1));
    assert_eq!(record.shots, 4);
    let base = &record.tiers[0];
    assert_eq!((base.name.as_str(), base.groups, base.kept), ("base", 4, 4));
    assert_eq!(base.shutter.as_deref(), Some("0.4 s"));
    assert!(record.routine >= 4);
}

#[test]
fn an_exhausted_retake_and_a_stop_are_worth_a_look() {
    let record = read(&journal(&[
        r#"{"event":"retake_intent","unix_ms":50000,"data":{"group":"g2","ordinal":2,"reason":"members disagree 0.41 px","retake":1,"target":1000}}"#.to_owned(),
        r#"{"event":"retake_exhausted","unix_ms":60000,"data":{"group":"g2","ordinal":2,"reason":"members disagree 0.40 px","retakes":2,"target":1000}}"#.to_owned(),
        r#"{"event":"finished","unix_ms":70000,"data":{"completed":3,"message":"stopped by the operator","outcome":"stopped"}}"#.to_owned(),
    ]));
    assert_eq!(record.looks(), 2);
    assert_eq!(record.retakes, 1);
    assert_eq!(record.retake_kinds, [("members disagree".to_owned(), 1)]);
    assert_eq!(record.retaken.get(&3).map(Vec::len), Some(1));
    assert_eq!(record.of_plane(3).count(), 2);
    assert_eq!(record.planes, 3);
    assert!(record.headline().contains("ended stopped"));
}

#[test]
fn a_long_gap_between_groups_is_a_pause() {
    let mut text = journal(&[]);
    text.push('\n');
    text.push_str(&group(4, 2000 + 3 * 10_000 + 300_000));
    let record = read(&text);
    let pauses: Vec<_> = record
        .events
        .iter()
        .filter(|e| e.text.starts_with("A pause"))
        .collect();
    assert_eq!(pauses.len(), 1);
    assert_eq!(pauses[0].plane, Some(5));
    assert_eq!(pauses[0].weight, Weight::Note);
}

#[test]
fn a_half_written_line_is_counted_not_fatal() {
    let mut text = journal(&[]);
    text.push_str("\n{\"event\":\"capture_buf");
    let record = read(&text);
    assert_eq!(record.unreadable, 1);
    assert_eq!(record.tiers[0].groups, 4);
}

#[test]
fn shutter_codes_read_as_photographers_write_them() {
    assert_eq!(shutter_text(262_154), "0.4 s");
    assert_eq!(shutter_text(65_556), "1/20 s");
    assert_eq!(shutter_text((1 << 16) | 125), "1/125 s");
    assert_eq!(shutter_text(2 << 16 | 1), "2 s");
    assert_eq!(shutter_text(0), "code 0");
}

#[test]
fn a_left_out_outline_is_noted_once() {
    let record = read(&journal(&[
        r#"{"event":"subject_left_out","unix_ms":1500,"data":{"reference_focus":22642,"reason":"the subject outline was drawn at focus 22642, 37859 units outside this run's planes (60501 to 60601; at most 2000): it belongs to another framing"}}"#.to_owned(),
    ]));
    let notes: Vec<_> = record
        .events
        .iter()
        .filter(|e| e.text.contains("another framing"))
        .collect();
    assert_eq!(notes.len(), 1);
    assert_eq!(notes[0].weight, Weight::Note);
    assert!(
        notes[0].text.contains("drawn at focus 22642"),
        "{}",
        notes[0].text
    );
    assert_eq!(record.looks(), 0);
}

/// C8, lane c8b: the line in every stack's report for its holds: which were
/// applied, the settle, the releases, the marks, and whether it was shot
/// held. Nothing with no hold (step 10).
#[test]
fn the_report_says_which_holds_were_applied_settled_released_and_marked() {
    // Control first: no hold, no line.
    let quiet = read(&journal(&[]));
    assert!(quiet.holds.is_empty() && quiet.shot_held.is_none());
    let lines = [
        r#"{"event":"hold_applied","unix_ms":1500,"data":{"name":"Heating","route":"command","on":"host","held_at_unix_ms":1500,"outcome":"held","on_fail":"stop"}}"#,
        r#"{"event":"hold_applied","unix_ms":1600,"data":{"name":"Fan","route":"ask","held_at_unix_ms":1600,"outcome":"held","on_fail":"stop"}}"#,
        r#"{"event":"holds_settled","unix_ms":121600,"data":{"settled_at_unix_ms":121600,"holds":["Heating","Fan"]}}"#,
        r#"{"event":"hold_marked","unix_ms":30000,"data":{"name":"Heating","from_plane":3,"reason":"cap"}}"#,
        r#"{"event":"hold_released","unix_ms":40000,"data":{"name":"Fan","route":"ask","ended":"capture_end","outcome":"held"}}"#,
        r#"{"event":"hold_released","unix_ms":40001,"data":{"name":"Heating","route":"command","ended":"cap","outcome":"held"}}"#,
        r#"{"event":"holds","unix_ms":40002,"data":{"held":false,"holds":[{"name":"Heating","route":"command","ended":"cap","outcome":"held"},{"name":"Fan","route":"ask","ended":"capture_end","outcome":"held"}]}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&lines));
    assert_eq!(record.holds.len(), 1, "{:?}", record.holds);
    let line = &record.holds[0];
    for words in [
        "Heating (command), Fan (by hand)",
        "settle 120 s",
        "Heating released at its time limit",
        "Fan released at the capture's end",
        // Lane cap-words: the cap's plain reason (`STREHL_CAP_WORDS=off`:
        // "(cap)", as before).
        if crate::capture_workspace::holds::cap::cap_words_on() {
            "Heating marked from plane 3 (released at its time limit)"
        } else {
            "Heating marked from plane 3 (cap)"
        },
        "not shot held",
    ] {
        assert!(line.contains(words), "{words:?} in {line}");
    }
    assert_eq!(
        super::mark_part("Heating", Some(3), "cap", false),
        "Heating marked from plane 3 (cap)"
    );
    assert_eq!(
        super::mark_part("Heating", Some(3), "by_hand", true),
        "Heating marked from plane 3 (by hand)"
    );
    assert_eq!(record.shot_held, Some(false));
    // The mark is worth a look, on its plane.
    assert!(record.events.iter().any(|e| e.weight == Weight::Look
        && e.plane == Some(3)
        && e.text.contains("not held from plane 3")));
    // A run held throughout, and retakes after it held too.
    let held = [
        r#"{"event":"hold_applied","unix_ms":1500,"data":{"name":"Heating","route":"command","held_at_unix_ms":1500,"outcome":"held","adopted":true}}"#,
        r#"{"event":"holds","unix_ms":40002,"data":{"held":true,"holds":[{"name":"Heating","route":"command","ended":"capture_end","outcome":"held"}]}}"#,
        r#"{"event":"hold_applied","unix_ms":50000,"data":{"name":"Heating","route":"command","held_at_unix_ms":50000,"outcome":"held"}}"#,
        r#"{"event":"holds","unix_ms":60000,"data":{"held":true,"followup":true,"holds":[{"name":"Heating","route":"command","ended":"capture_end","outcome":"held"}]}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&held));
    assert_eq!(record.holds.len(), 2);
    assert!(record.holds[0].ends_with("shot held") && !record.holds[0].contains("not shot"));
    assert!(record.holds[1].starts_with("Retakes after the capture: Heating"));
    assert_eq!(record.shot_held, Some(true));
    assert!(
        record
            .events
            .iter()
            .any(|e| e.text.contains("kept from the calibration"))
    );
}

/// Lane capture-fixes: a plane whose check did not come in time at the end
/// of the capture is worth a look, on its plane, with the host's reason;
/// error correction is not said to have gone off.
#[test]
fn a_plane_not_checked_in_time_is_said_on_its_plane() {
    let late = [r#"{"event":"check_unanswered","unix_ms":45000,"data":{"ordinal":3,"plane":4,"group":"g3","retakes":0,"waited_s":60.2,"reason":"its check did not come within 60 s of the group; the plane keeps the group it has, and the check, when it comes, is in the PC's journal"}}"#]
    .map(String::from);
    let record = read(&journal(&late));
    assert!(record.events.iter().any(|e| {
        e.weight == Weight::Look
            && e.plane == Some(4)
            && e.text
                .starts_with("Not checked in time: its check did not come within 60 s")
    }));
    assert_ne!(record.error_correction, Some(false));
}

/// Hold state (rig night 3): a stack marked because its hold went on over
/// an earlier one not confirmed put back says so, not "released".
#[test]
fn a_hold_put_on_over_an_unsettled_one_is_worded() {
    let lines = [
        r#"{"event":"hold_applied","unix_ms":1500,"data":{"name":"Heating","route":"command","on":"desktop","held_at_unix_ms":1500,"outcome":"held","on_fail":"stop"}}"#,
        r#"{"event":"hold_marked","unix_ms":1501,"data":{"name":"Heating","from_plane":1,"reason":"over_unsettled"}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&lines));
    let texts: Vec<&str> = record.events.iter().map(|e| e.text.as_str()).collect();
    assert!(
        texts.iter().any(|t| t.contains(
            "Heating put on over an earlier hold not confirmed put back: the stack is not held from plane 1"
        )),
        "{texts:?}"
    );
}

/// Sixteenth reading: a hold whose check could not say is a line to look
/// at, not a note.
#[test]
fn a_hold_whose_check_could_not_say_is_looked_at() {
    let lines = [
        r#"{"event":"hold_applied","unix_ms":1500,"data":{"name":"Heating","route":"command","on":"desktop","held_at_unix_ms":1500,"outcome":"unknown","on_fail":"continue"}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&lines));
    let e = record
        .events
        .iter()
        .find(|e| e.text.contains("could not say whether it held"))
        .expect("the line");
    assert!(matches!(e.weight, Weight::Look), "{:?}", e.weight);
}

/// Lane session-hold: a hold kept after a stack reads "kept for the next
/// stack", not released; the next stack's hold taken over from it reads
/// "kept from the stack before", with the settle it still had (none), not
/// the time since the first stack held it. Control: a hold kept from a
/// calibration keeps its words and its settle as before.
#[test]
fn a_hold_kept_between_stacks_is_told_as_kept_not_released() {
    let first = [
        r#"{"event":"hold_applied","unix_ms":1500,"data":{"name":"Heating","route":"command","on":"desktop","held_at_unix_ms":1500,"outcome":"held","on_fail":"stop"}}"#,
        r#"{"event":"holds_settled","unix_ms":901500,"data":{"settled_at_unix_ms":901500,"holds":["Heating"]}}"#,
        r#"{"event":"hold_kept","unix_ms":2000000,"data":{"name":"Heating","route":"command","held_at_unix_ms":1500,"settled_at_unix_ms":901500,"released_at_unix_ms":null,"ended":null,"outcome":"held","kept":true,"kept_until_unix_ms":2900000}}"#,
        r#"{"event":"holds","unix_ms":2000001,"data":{"held":true,"holds":[{"name":"Heating","route":"command","held_at_unix_ms":1500,"settled_at_unix_ms":901500,"released_at_unix_ms":null,"ended":null,"outcome":"held","kept":true}]}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&first));
    let line = &record.holds[0];
    for words in [
        "Heating (command)",
        "settle 900 s",
        "Heating kept for the next stack",
        "shot held",
    ] {
        assert!(line.contains(words), "{words:?} in {line}");
    }
    assert!(!line.contains("released"), "{line}");
    assert!(
        record
            .events
            .iter()
            .any(|e| e.text == "Heating kept for the next stack, not released at the capture's end")
    );
    let second = [
        r#"{"event":"hold_applied","unix_ms":2100000,"data":{"name":"Heating","route":"command","on":"desktop","held_at_unix_ms":1500,"outcome":"held","on_fail":"stop","adopted":true,"kept_from_stack":true,"settle_left_s":0}}"#,
        r#"{"event":"holds_settled","unix_ms":2100001,"data":{"settled_at_unix_ms":2100001,"holds":["Heating"]}}"#,
        r#"{"event":"hold_released","unix_ms":3000000,"data":{"name":"Heating","route":"command","ended":"capture_end","outcome":"held"}}"#,
        r#"{"event":"holds","unix_ms":3000001,"data":{"held":true,"holds":[{"name":"Heating","route":"command","ended":"capture_end","outcome":"held"}]}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&second));
    let line = &record.holds[0];
    assert!(!line.contains("settle"), "no settle waited: {line}");
    assert!(
        record
            .events
            .iter()
            .any(|e| e.text.contains("kept from the stack before"))
    );
    assert!(
        record
            .events
            .iter()
            .any(|e| e.text == "First exposure straight after the holds")
    );
    // Control: kept from a calibration, as before (its settle from its hold).
    let calibration = [
        r#"{"event":"hold_applied","unix_ms":1500,"data":{"name":"Heating","route":"command","held_at_unix_ms":1500,"outcome":"held","adopted":true}}"#,
        r#"{"event":"holds_settled","unix_ms":121500,"data":{"settled_at_unix_ms":121500,"holds":["Heating"]}}"#,
        r#"{"event":"holds","unix_ms":200000,"data":{"held":true,"holds":[{"name":"Heating","route":"command","ended":"capture_end","outcome":"held"}]}}"#,
    ]
    .map(String::from);
    let record = read(&journal(&calibration));
    assert!(
        record.holds[0].contains("settle 120 s"),
        "{}",
        record.holds[0]
    );
    assert!(
        record
            .events
            .iter()
            .any(|e| e.text.contains("kept from the calibration"))
    );
}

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

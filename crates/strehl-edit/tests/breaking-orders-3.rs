//! The reviewer's third look: orders against the damaged newest line (A) and the check of what was seen (B).
//! Copy to `crates/strehl-edit/tests/breaking-orders-3.rs` and run
//! `cargo test --locked --jobs 6 -p strehl-edit --test breaking-orders-3`. A test that fails is a finding.
//! The helpers are those of `breaking-orders.rs`.
#![allow(dead_code)]
use serde_json::{Value, json};
use std::path::PathBuf;
use strehl_edit::history::{Author, Done, History, Place, Say, Take, history_answer};
use strehl_edit::{
    AdaptiveParameters, DevelopmentRecipe, Heal, RegionAdjustment, RegionShape, SpatialTreatment,
};

struct Room(PathBuf);
impl Room {
    fn new(name: &str) -> Self {
        let dir = std::env::temp_dir().join(format!("orders-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        Self(dir)
    }
    fn edits(&self) -> PathBuf {
        self.0.join("p.strehl-edits.json")
    }
    fn file(&self) -> PathBuf {
        self.0.join("p.strehl-history.jsonl")
    }
}
impl Drop for Room {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn person() -> Author {
    Author::person("the person")
}
fn agent(name: &str) -> Author {
    Author::agent(name)
}
fn begin(room: &Room) -> History {
    History::begin(&room.edits(), &DevelopmentRecipe::default()).unwrap()
}
fn again(room: &Room) -> History {
    History::open(&room.edits()).unwrap().unwrap()
}
fn change(
    h: &mut History,
    by: &Author,
    say: &Say,
    f: impl FnOnce(&mut DevelopmentRecipe),
) -> anyhow::Result<Done> {
    let mut r = h.settings(say.on).unwrap();
    f(&mut r);
    h.step(by, &r, say)
}
fn expose(h: &mut History, by: &Author, v: f32) -> u64 {
    change(h, by, &Say::default(), |r| r.global.exposure = v)
        .unwrap()
        .lines[0]
}
fn exposure(h: &History) -> f32 {
    h.settings(0).unwrap().global.exposure
}
fn one(n: u64) -> Take {
    Take {
        number: Some(n),
        ..Take::default()
    }
}
fn region(id: &str, min: [f32; 2], max: [f32; 2]) -> RegionAdjustment {
    serde_json::from_value(json!({
        "id": id, "name": id, "feather": 0.0, "enabled": true,
        "shape": {"kind": "rectangle", "min": min, "max": max},
        "adjustments": {"exposure": 0.5}
    }))
    .unwrap()
}
fn heal(x: f32, y: f32, dx: f32) -> Heal {
    Heal {
        center: [x, y],
        radius: [0.05, 0.05],
        source_offset: [dx, 0.0],
        enabled: true,
    }
}
fn bytes(r: &DevelopmentRecipe) -> String {
    serde_json::to_string(r).unwrap()
}
fn rect(min: [f32; 2], max: [f32; 2]) -> Place {
    Place::Shape(RegionShape::Rectangle { min, max })
}

fn field(region: Option<&str>, ev: f32) -> SpatialTreatment {
    SpatialTreatment {
        version: 1,
        target_region: region.map(String::from),
        parameters: AdaptiveParameters::default(),
        amount: 1.0,
        bounds: [[0.0, 0.0], [1.0, 1.0]],
        width: 2,
        height: 2,
        levels: 2,
        log_min: -8.0,
        log_max: 0.0,
        tone_ev: vec![ev; 8],
        color_gain: vec![1.0; 4],
        delivery_ceiling: 1.0,
        centering_ev: 0.0,
    }
}

fn lines_of(room: &Room) -> Vec<String> {
    let text = std::fs::read_to_string(room.file()).unwrap();
    text.lines().map(String::from).collect()
}
fn made(room: &Room) -> History {
    let mut h = begin(room);
    for i in 1..=9 {
        change(&mut h, &person(), &Say::default(), |r| match i % 3 {
            0 => r.global.exposure = i as f32 * 0.1,
            1 => r.global.contrast = i as f32,
            _ => r.global.tint = i as f32,
        })
        .unwrap();
    }
    h
}

// ---- the second reading ----

fn quiet(h: &History) -> bool {
    h.read_only().is_none() && h.noticed().is_empty()
}
fn unseen(seen: u64) -> Say {
    Say {
        seen: Some(seen),
        ..Say::default()
    }
}

// ---- the third look ----

/// A line as the file has it, spoilt by one quotation mark.
fn spoilt(line: &str) -> String {
    line.replace("\"by\"", "\"by")
}
/// Three steps by an agent, then a person's hold; the file as text, one entry a line.
fn held_room(name: &str, why: &str) -> (Room, Vec<String>) {
    let room = Room::new(name);
    let mut h = begin(&room);
    for v in [1.0, 2.0] {
        change(&mut h, &agent("a"), &Say::default(), |r| r.global.tint = v).unwrap();
    }
    let place = Some(rect([0.7, 0.7], [0.8, 0.8]));
    let say = Say {
        why: why.into(),
        ..Say::default()
    };
    h.hold(&person(), place, &[], &say).unwrap();
    let lines = lines_of(&room);
    (room, lines)
}
/// Is it said, and does an agent stay out of the held place?
fn stays_out(room: &Room) -> bool {
    let mut h = again(room);
    let step = change(&mut h, &agent("a"), &Say::default(), |r| {
        r.heals.push(heal(0.75, 0.75, -0.2));
    });
    println!(
        "{:?}; torn {}; a step there: {}",
        h.read_only(),
        h.report(0).unwrap()["torn"],
        step.is_ok()
    );
    step.is_err()
}

#[test]
fn third_a1_the_last_two_lines_spoilt() {
    let (room, l) = held_room("a1", "");
    std::fs::write(
        room.file(),
        format!("{}\n{}\n{}\n{}\n", l[0], l[1], spoilt(&l[2]), spoilt(&l[3])),
    )
    .unwrap();
    assert!(stays_out(&room));
    // The last of the two also without its line end.
    std::fs::write(
        room.file(),
        format!("{}\n{}\n{}\n{}", l[0], l[1], spoilt(&l[2]), &l[3][..60]),
    )
    .unwrap();
    assert!(stays_out(&room));
}

#[test]
fn third_a2_a_line_end_inside_a_string() {
    // Written as two letters, so the line stays one.
    let (room, l) = held_room("a2", "the shell\nis finished\n");
    assert_eq!(l.len(), 4);
    assert!(quiet(&again(&room)) && stays_out(&room));
    // A real one, put there by hand, in the newest line and in the middle.
    let (room, l) = held_room("a2b", "the shell is finished");
    let broken = l[3].replace("shell is", "shell\nis");
    std::fs::write(
        room.file(),
        format!("{}\n{}\n{}\n{broken}\n", l[0], l[1], l[2]),
    )
    .unwrap();
    assert!(again(&room).read_only().is_some() && stays_out(&room));
}

#[test]
fn third_a3_two_line_ends_and_other_line_ends() {
    let (room, l) = held_room("a3", "");
    for end in ["\n\n", "\r\n", "\n\0\0\0", ""] {
        let _ = std::fs::remove_file(strehl_edit::history::history_spare_path(&room.edits()));
        std::fs::write(room.file(), l.join("\n") + end).unwrap();
        assert!(
            again(&room).read_only().is_none() && again(&room).noticed().is_empty(),
            "{end:?}"
        );
        assert!(stays_out(&room));
    }
    for end in ["\n\n", "\r\n", "\n\0\0\0"] {
        std::fs::write(
            room.file(),
            format!("{}\n{}\n{}\n{}{end}", l[0], l[1], l[2], spoilt(&l[3])),
        )
        .unwrap();
        assert!(again(&room).read_only().is_some(), "{end:?}");
        assert!(stays_out(&room));
    }
}

/// An editor that saves without a line end at the end of the file: the line is whole up to its check.
#[test]
fn third_a4_spoilt_and_saved_without_the_last_line_end() {
    let (room, l) = held_room("a4", "");
    std::fs::write(
        room.file(),
        format!("{}\n{}\n{}\n{}", l[0], l[1], l[2], spoilt(&l[3])),
    )
    .unwrap();
    assert!(
        stays_out(&room),
        "a line that has its check at its end is no torn write"
    );
}

/// A power cut in a line, and the next write, which begins with a line end, is cut as well.
#[test]
fn third_a5_two_power_cuts_one_after_the_other() {
    let (room, l) = held_room("a5", "");
    std::fs::write(
        room.file(),
        format!(
            "{}\n{}\n{}\n{}\n{}",
            l[0],
            l[1],
            l[2],
            &l[3][..50],
            &l[3][..70]
        ),
    )
    .unwrap();
    let said = again(&room).read_only().map(String::from);
    assert!(
        said.is_none(),
        "nobody was told of either, and it is shut for good: {said:?}"
    );
}

fn door(room: &Room, by: &str, more: Value) -> anyhow::Result<Value> {
    let mut ask =
        json!({"call": "step", "edits": room.edits(), "by": {"kind": "agent", "name": by}});
    for (k, v) in more.as_object().unwrap() {
        ask[k] = v.clone();
    }
    history_answer(&ask, false)
}
/// One honest step through the door: from what a look gave, with its line and its check.
fn honest(room: &Room, by: &str, slider: &str, v: f64) -> Value {
    let look = door(room, by, json!({"call": "begin"})).unwrap();
    let mut now = look["settings"].clone();
    now["global"][slider] = v.into();
    let way = json!({"settings": now, "seen": look["last"], "seen_check": look["check"]});
    door(room, by, way).unwrap()
}
/// Lines gone from the end. The names that Strehl gives, "agent 1", go with them and come again.
/// Gives what the first agent was handed last, with the person's 0.5 standing in the file since.
fn two_named_alike(room: &Room) -> Value {
    honest(room, "", "tint", 1.0);
    honest(room, "agent 1", "tint", 2.0);
    let mut handed = honest(room, "agent 1", "tint", 3.0);
    let lines = lines_of(room);
    std::fs::write(room.file(), lines[0].clone() + "\n").unwrap();
    expose(&mut again(room), &person(), 0.5);
    let other = honest(room, "", "blacks", 2.0);
    assert_eq!(
        other["done"]["author"], "agent 1",
        "another agent, the same name"
    );
    handed["settings"]["global"]["contrast"] = 7.0.into();
    handed
}

/// The first agent goes on with a number and no check.
#[test]
fn third_b1_a_bare_number_and_a_name_that_came_again() {
    let room = Room::new("b1");
    let handed = two_named_alike(&room);
    let got = door(
        &room,
        "agent 1",
        json!({"settings": handed["settings"], "seen": handed["last"]}),
    );
    println!(
        "{:?}",
        got.map(|g| (g["done"].clone(), g["unseen"].clone()))
            .map_err(|e| e.to_string())
    );
    assert_eq!(
        exposure(&again(&room)),
        0.5,
        "the person's word was set back in silence"
    );
}

/// With no number at all: "without it, all of them".
#[test]
fn third_b2_no_number_at_all() {
    let room = Room::new("b2");
    let handed = two_named_alike(&room);
    let got = door(&room, "agent 1", json!({"settings": handed["settings"]}));
    println!(
        "{:?}",
        got.map(|g| (g["done"].clone(), g["unseen"].clone()))
            .map_err(|e| e.to_string())
    );
    assert_eq!(
        exposure(&again(&room)),
        0.5,
        "the person's word was set back in silence"
    );
}

/// With the checks, by every way to say half of it: only one of the two, or that of another line.
#[test]
fn third_b3_with_checks_and_with_halves_of_them() {
    let room = Room::new("b3");
    let handed = two_named_alike(&room);
    let (n, check) = (handed["last"].clone(), handed["check"].clone());
    let all = json!({"settings": handed["settings"], "seen": n, "seen_check": check, "from": n, "from_check": check});
    let good = again(&room).check(1).unwrap().to_owned();
    let mut ways = vec![all.clone()];
    for (k, v) in [
        ("seen", json!(1)),
        ("seen_check", json!(good)),
        ("from", json!(1)),
        ("from_check", json!(good)),
    ] {
        let mut way = all.clone();
        way[k] = v;
        ways.push(way);
    }
    // What was seen is right; what the settings stood on is the old line.
    let mut way = all;
    way["seen"] = 1.into();
    way["seen_check"] = good.into();
    ways.push(way);
    for way in ways {
        let got = door(&room, "agent 1", way);
        println!(
            "{:?}",
            got.as_ref()
                .map(|g| g["done"].clone())
                .map_err(|e| e.to_string())
        );
        assert!(got.is_err() && exposure(&again(&room)) == 0.5);
    }
}

/// Nothing is wrong with the file: a bare number after a person's step that was seen.
#[test]
fn third_b4_a_bare_number_in_a_whole_history() {
    let room = Room::new("b4");
    let mut h = begin(&room);
    change(&mut h, &agent("a"), &Say::default(), |r| {
        r.global.tint = 1.0
    })
    .unwrap();
    expose(&mut h, &person(), 0.5);
    let mut now = h.settings(0).unwrap();
    now.global.contrast = 7.0;
    let last = h.last();
    let got = h.step(&agent("a"), &now, &unseen(last));
    println!("{got:?}");
    assert!(
        got.is_err() || got.unwrap().aside.is_none(),
        "it saw the person's step and left it alone, and is told that it came after the last look"
    );
}

//! The reviewer's second set of orders (`pass-lines-2.md` and "Second reading" in `review.md`).
//! Copy to `crates/strehl-edit/tests/breaking-orders-2.rs` and run
//! `cargo test --locked --jobs 6 -p strehl-edit --test breaking-orders-2`. A test that fails is a finding.
//! The helpers are those of `breaking-orders.rs`.
//!
//! As it came from the review, but for the next line, which clippy asks for,
//! and the check that `again_2` gives with its two numbers.
#![allow(clippy::needless_range_loop)]
use serde_json::{Value, json};
use std::path::PathBuf;
use strehl_edit::history::{Author, Done, History, Other, Place, Say, Take, history_answer};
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

/// Numbers that come again: a run that fails can be made again.
struct Dice(u64);
impl Dice {
    fn roll(&mut self, n: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) % n
    }
}
fn print(text: &[u8]) -> String {
    use sha2::Digest as _;
    let hash = sha2::Sha256::digest(text);
    hash[..8].iter().map(|b| format!("{b:02x}")).collect()
}
/// These lines with every check and link made to fit, as a hand that knows how could.
fn chained(lines: &[Value]) -> String {
    let (mut all, mut prev) = (String::new(), String::new());
    for line in lines {
        let mut line = line.clone();
        let of = line.as_object_mut().unwrap();
        of.remove("check");
        of.remove("prev");
        let mut text = line.to_string();
        text.pop();
        if !prev.is_empty() {
            text += &format!(",\"prev\":\"{prev}\"");
        }
        prev = print(text.as_bytes());
        all += &format!("{text},\"check\":\"{prev}\"}}\n");
    }
    all
}
fn quiet(h: &History) -> bool {
    h.read_only().is_none() && h.noticed().is_empty()
}
fn disk(f: impl FnOnce(&mut DevelopmentRecipe)) -> DevelopmentRecipe {
    let mut r = DevelopmentRecipe::default();
    f(&mut r);
    r
}
fn unseen(seen: u64) -> Say {
    Say {
        seen: Some(seen),
        ..Say::default()
    }
}

#[test]
fn again_1_put_back_with_an_agent_between() {
    let room = Room::new("s1");
    let mut h = begin(&room);
    h.found(&disk(|r| r.global.exposure = 0.5)).unwrap();
    change(&mut h, &agent("a"), &Say::default(), |r| {
        r.global.contrast = 5.0;
    })
    .unwrap();
    // The older Strehl never saw the agent's contrast.
    h.found(&disk(|_| {})).unwrap();
    let now = h.settings(0).unwrap().global;
    assert_eq!((now.exposure, now.contrast), (0.0, 5.0));
    // Up, back, up again to the same value.
    for v in [0.7, 0.0, 0.7, 0.7, 0.0] {
        h.found(&disk(|r| r.global.exposure = v)).unwrap();
        assert_eq!(exposure(&again(&room)), v);
    }
}

#[test]
fn again_2_an_undo_taken_back_and_a_region_taken_back() {
    let room = Room::new("s2");
    let mut h = begin(&room);
    let p = expose(&mut h, &person(), 0.5);
    let seen = h.last();
    let u = h.undo(&person(), &one(p)).unwrap().lines[0];
    h.undo(&person(), &one(u)).unwrap();
    let after = disk(|r| r.global.exposure = 0.8);
    let say = Say {
        seen_check: h.check(seen).unwrap().into(),
        ..unseen(seen)
    };
    let done = h.step(&agent("a"), &after, &say).unwrap();
    println!("{done:?}");
    assert_eq!(
        exposure(&h),
        0.5,
        "the person's last word was their own 0.5"
    );
    assert!(done.aside.is_some());

    let room = Room::new("s2b");
    let mut h = begin(&room);
    let a = agent("a");
    let made = change(&mut h, &a, &Say::default(), |r| {
        r.regions.push(region("r1", [0.1, 0.1], [0.2, 0.2]));
    })
    .unwrap()
    .lines[0];
    let mut late = h.settings(0).unwrap();
    late.regions[0].adjustments.shadows = 9.0;
    h.undo(&person(), &one(made)).unwrap();
    let say = Say {
        seen_check: h.check(made).unwrap().into(),
        ..unseen(made)
    };
    let got = h.step(&a, &late, &say);
    println!("{got:?}");
    assert!(h.settings(0).unwrap().regions.is_empty());
    assert!(got.is_err() || got.unwrap().aside.is_some());
}

/// One line of each kind that says no is spoilt, in the middle: what comes out of it?
#[test]
fn again_3_a_lost_no_is_never_offered_past() {
    let mut wrong = Vec::new();
    for kind in ["limit", "hold", "undo", "region"] {
        let room = Room::new("s3");
        let mut h = begin(&room);
        let a = agent("a");
        change(&mut h, &a, &Say::default(), |r| {
            r.regions.push(region("r1", [0.1, 0.1], [0.2, 0.2]));
        })
        .unwrap();
        let bad = change(&mut h, &a, &Say::default(), |r| {
            r.heals.push(heal(0.5, 0.5, 0.2));
        })
        .unwrap()
        .lines[0];
        h.limit(&person(), "toned", None, &Say::default()).unwrap();
        let place = Some(rect([0.7, 0.7], [0.8, 0.8]));
        h.hold(&person(), place, &[], &Say::default()).unwrap();
        h.undo(&person(), &one(bad)).unwrap();
        change(&mut h, &person(), &Say::default(), |r| {
            r.regions[0].adjustments.shadows = 3.0;
        })
        .unwrap();
        h.keep(&person(), "v", &Say::default()).unwrap();
        let kept = bytes(&h.settings(0).unwrap());
        let mut lines = lines_of(&room);
        let i = match kind {
            "limit" => 3,
            "hold" => 4,
            "undo" => 5,
            _ => 1,
        };
        lines[i] = lines[i].replace("\"by\"", "\"by");
        std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
        let mut h = again(&room);
        let mut after = h.settings(0).unwrap();
        after.heals.push(heal(0.75, 0.75, -0.2));
        let step = h.step(&a, &after, &Say::default());
        let version = h.version("v").map(|r| bytes(&r) == kept);
        let door = history_answer(&json!({"call":"settings","edits":room.edits()}), false).unwrap();
        println!(
            "{kind}: {:?}; version {version:?}; door says {}",
            h.read_only(),
            door["read_only"]
        );
        if h.offered(0).is_ok()
            || step.is_ok()
            || version.is_ok_and(|same| !same)
            || door["read_only"].is_null()
        {
            wrong.push(kind);
        }
    }
    assert!(wrong.is_empty(), "{wrong:?}");
}

/// The same for the newest line. It ends in a line's end, so it was written whole and its author was
/// told: a power cut leaves no such line.
#[test]
fn again_3b_the_newest_line_spoilt_after_it_was_written() {
    let mut silent = Vec::new();
    for kind in ["limit", "hold", "undo"] {
        let room = Room::new("s3b");
        let mut h = begin(&room);
        let bad = change(&mut h, &agent("a"), &Say::default(), |r| {
            r.heals.push(heal(0.5, 0.5, 0.2));
        })
        .unwrap()
        .lines[0];
        let place = Some(rect([0.7, 0.7], [0.8, 0.8]));
        match kind {
            "limit" => h.limit(&person(), "toned", None, &Say::default()),
            "hold" => h.hold(&person(), place, &[], &Say::default()),
            _ => h.undo(&person(), &one(bad)),
        }
        .unwrap();
        let mut lines = lines_of(&room);
        // One quotation mark goes, as when a person corrects a word by hand.
        lines[2] = lines[2].replace("\"by\"", "\"by");
        std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
        let ask = json!({"call":"begin","edits":room.edits(),"by":{"kind":"agent","name":"a"}});
        let said = history_answer(&ask, false);
        let mut h = again(&room);
        println!(
            "{kind}: read only {:?}, noticed {:?}, the door {}",
            h.read_only(),
            h.noticed(),
            said.as_ref().map_or("refuses".into(), |v| format!(
                "offers {} covers, noticed {}",
                v["offered"]["heals"].as_array().map_or(0, Vec::len),
                v["noticed"]
            ))
        );
        let next = change(&mut h, &agent("a"), &Say::default(), |r| {
            r.heals.push(heal(0.75, 0.75, -0.2));
        });
        println!(
            "   then an agent's step in the held place: {:?}",
            next.map(|d| d.lines)
        );
        if quiet(&again(&room)) {
            silent.push(kind);
        }
    }
    assert!(
        silent.is_empty(),
        "a person's newest word is lost, and nothing says so: {silent:?}"
    );
}

/// What a cover or a layer does to the light at a point, as a list in the order it is laid.
fn light(r: &DevelopmentRecipe, at: [f32; 2]) -> (String, Vec<Heal>) {
    let on = |h: &&Heal| {
        h.enabled
            && ((at[0] - h.center[0]) / h.radius[0]).hypot((at[1] - h.center[1]) / h.radius[1])
                <= 1.0
    };
    let mut plain = r.clone();
    plain.heals.clear();
    (
        format!("{:?}", plain.apply_pixel([0.1, 0.12, 0.08], at)),
        r.heals.iter().filter(on).copied().collect(),
    )
}

/// Agents in thousands of ways, above all in ways that change an order, against a held place.
#[test]
fn again_5_no_step_or_undo_of_an_agent_moves_the_held_place() {
    let (mut went, mut held, mut needed, mut other) = (0, 0, 0, 0);
    for seed in 1..=400u64 {
        let mut dice = Dice(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1);
        let room = Room::new("s5");
        let mut h = begin(&room);
        let names = ["a", "b", "c"];
        // Agents build it, so that they may take their own steps back.
        for k in 0..3 {
            let x = dice.roll(4) as f32 * 0.1;
            change(&mut h, &agent("a"), &Say::default(), |r| {
                r.regions.push(region(names[k], [x, x], [x + 0.3, x + 0.3]));
                let mut f = field(Some(names[k]), 0.3 + k as f32 * 0.2);
                f.tone_ev[k] = -0.8;
                r.spatial.push(f);
                r.heals.push(heal(x + 0.1, x + 0.1, 0.3));
            })
            .unwrap();
        }
        let at = dice.roll(6) as f32 * 0.1 + 0.05;
        let place = rect([at, at], [at + 0.04, at + 0.04]);
        h.hold(&person(), Some(place), &[], &Say::default())
            .unwrap();
        for _ in 0..12 {
            let before = h.settings(0).unwrap();
            let mut after = before.clone();
            let steps = h.steps_on(0);
            let turn = dice.roll(12);
            let (i, j) = (dice.roll(3) as usize, dice.roll(3) as usize);
            for way in [turn, dice.roll(12)] {
                match way {
                    0 if after.heals.len() > i => {
                        let x = after.heals.remove(i);
                        after.heals.push(x);
                    }
                    1 if after.heals.len() > i.max(j) => after.heals.swap(i, j),
                    2 if after.heals.len() > i => after.heals[i].enabled ^= true,
                    3 if after.spatial.len() > i.max(j) => after.spatial.swap(i, j),
                    4 if after.regions.len() > i.max(j) => after.regions.swap(i, j),
                    5 => {
                        after.layers_order = after.regions.iter().map(|r| r.id.clone()).collect();
                        let n = after.layers_order.len();
                        if n > 0 {
                            after.layers_order.rotate_left(i % n);
                        }
                    }
                    6 if after.regions.len() > i => after.regions[i].enabled ^= true,
                    7 if after.regions.len() > i => after.regions[i].name = "x".into(),
                    8 => after.heals.push(heal(0.9, 0.05 + i as f32 * 0.1, -0.3)),
                    9 if after.regions.len() > i => {
                        let mut r = after.regions.remove(i);
                        r.name = "made anew".into();
                        after.regions.push(r);
                    }
                    10 if after.spatial.len() > i => after.spatial[i].amount *= 0.5,
                    11 if after.regions.len() > i => {
                        after.regions[i].shape = RegionShape::Rectangle {
                            min: [0.8, 0.8],
                            max: [0.95, 0.95],
                        }
                    }
                    _ => {}
                }
            }
            let got = if turn == 11 && !steps.is_empty() {
                h.undo(
                    &agent("a"),
                    &one(steps[dice.roll(steps.len() as u64) as usize]),
                )
            } else {
                h.step(&agent("a"), &after, &Say::default())
            };
            match got {
                Ok(_) => went += 1,
                Err(e) if format!("{e:#}").contains("holds") => {
                    held += 1;
                    let p = [at + 0.02, at + 0.02];
                    needed += u32::from(turn != 11 && light(&before, p) != light(&after, p));
                }
                Err(_) => other += 1,
            }
            let now = h.settings(0).unwrap();
            for dx in [0.002, 0.02, 0.038] {
                for dy in [0.002, 0.02, 0.038] {
                    let p = [at + dx, at + dy];
                    assert_eq!(light(&before, p), light(&now, p), "seed {seed}, at {p:?}");
                }
            }
        }
    }
    println!("{went} went through, {held} were held ({needed} would have moved it), {other} else");
    assert!(went > 500 && needed > 100);
}

#[test]
fn again_6_whose_it_is() {
    let photo = |room: &Room, name: &str, seed: u8| {
        let bytes: Vec<u8> = (0..3_000_000u32).map(|i| (i / 7) as u8 ^ seed).collect();
        std::fs::write(room.0.join(name), bytes).unwrap();
    };
    let start = |room: &Room| {
        photo(room, "p.tiff", 1);
        let mut h = begin(room);
        expose(&mut h, &person(), 0.5);
    };
    let say = |what: &str, h: &History| {
        println!(
            "{what}: exposure {:?}, read only {:?}, noticed {:?}",
            h.settings(0).map(|r| r.global.exposure).ok(),
            h.read_only(),
            h.noticed()
        );
    };
    // 1. Rendered again in the same place.
    let room = Room::new("s6a");
    start(&room);
    photo(&room, "p.tiff", 2);
    let mut h = again(&room);
    say("rendered again", &h);
    assert!(h.read_only().is_some());
    h.belongs(&person(), "the same frames").unwrap();
    assert!(quiet(&again(&room)) && exposure(&again(&room)) == 0.5);
    // 2. One byte of it changed, as by a tag that another program writes into the file.
    let mut all = std::fs::read(room.0.join("p.tiff")).unwrap();
    all[20] ^= 1;
    std::fs::write(room.0.join("p.tiff"), &all).unwrap();
    say("a tag written at the front", &again(&room));
    // 3. Renamed with what lies beside it.
    let room = Room::new("s6b");
    start(&room);
    for end in ["tiff", "strehl-history.jsonl"] {
        std::fs::rename(
            room.0.join(format!("p.{end}")),
            room.0.join(format!("q.{end}")),
        )
        .unwrap();
    }
    let h = History::open(&room.0.join("q.strehl-edits.json"))
        .unwrap()
        .unwrap();
    say("renamed with its history", &h);
    assert!(quiet(&h));
    // 4. Its folder copied: both go on, each for itself.
    let room = Room::new("s6c");
    let two = Room::new("s6d");
    start(&room);
    std::fs::copy(room.0.join("p.tiff"), two.0.join("p.tiff")).unwrap();
    std::fs::copy(room.file(), two.file()).unwrap();
    say("copied with its folder", &again(&two));
    assert!(quiet(&again(&two)));
    // 5. Another photograph of the same name.
    photo(&two, "p.tiff", 9);
    say("another photograph of that name", &again(&two));
    assert!(again(&two).read_only().is_some());
    // 6. The photograph is moved away, or is on a drive that is not there.
    std::fs::remove_file(two.0.join("p.tiff")).unwrap();
    say("no photograph there", &again(&two));
    // 7. Begun without one; it is rendered afterwards.
    let room = Room::new("s6e");
    let mut h = begin(&room);
    expose(&mut h, &person(), 0.5);
    photo(&room, "p.tiff", 1);
    say("begun before the photograph was there", &again(&room));
    // 8. An export under the same name, beside it.
    let room = Room::new("s6f");
    start(&room);
    photo(&room, "p.png", 7);
    say("an export beside it", &again(&room));
    assert!(quiet(&again(&room)));
    // 9. An agent may not say so.
    assert!(again(&room).belongs(&agent("a"), "").is_err());
}

#[test]
fn again_7_the_last_line_edited_then_two_more() {
    let room = Room::new("s7");
    made(&room);
    let mut lines = lines_of(&room);
    let i = lines.len() - 1;
    lines[i] = lines[i].replace("\"now\":0.9", "\"now\":0.7");
    std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
    for v in [1.0, 2.0] {
        let mut h = again(&room);
        assert!(!quiet(&h));
        change(&mut h, &person(), &Say::default(), |r| r.global.whites = v).unwrap();
    }
    println!("{:?}", again(&room).noticed());
    assert!(again(&room).noticed()[0].contains("line 9"));
}

/// Lines gone from the very end while an agent is at work: its numbers are used again.
#[test]
fn again_8_the_end_gone_under_an_agent() {
    let room = Room::new("s8");
    let mut h = begin(&room);
    let a = agent("a");
    for v in [1.0, 2.0, 3.0] {
        change(&mut h, &a, &Say::default(), |r| r.global.tint = v).unwrap();
    }
    let (seen, handed) = (h.last(), h.settings(0).unwrap());
    let lines = lines_of(&room);
    std::fs::write(room.file(), lines[..2].join("\n") + "\n").unwrap();
    // The person goes on from what is there.
    let mut h = again(&room);
    println!("the end gone: noticed {:?}", h.noticed());
    expose(&mut h, &person(), 0.5);
    change(&mut h, &person(), &Say::default(), |r| {
        r.global.whites = 4.0
    })
    .unwrap();
    // The agent makes its next step from the settings it was handed last.
    let mut after = handed;
    after.global.contrast = 7.0;
    let done = h.step(&a, &after, &unseen(seen));
    let now = h.settings(0).unwrap().global;
    println!("{done:?}; now {now:?}");
    assert_eq!(
        (now.exposure, now.whites),
        (0.5, 4.0),
        "the agent's step wrote over the person's, which it never saw, and nothing said so"
    );
}

/// The end gone, and the settings file is as it was: is the picture lost with the lines?
#[test]
fn again_8b_the_settings_file_brings_the_end_back() {
    let room = Room::new("s8b");
    let mut h = begin(&room);
    for v in [1.0, 2.0, 3.0] {
        change(&mut h, &person(), &Say::default(), |r| r.global.tint = v).unwrap();
        h.saved().unwrap();
    }
    let written = h.settings(0).unwrap();
    let lines = lines_of(&room);
    std::fs::write(room.file(), lines[..3].join("\n") + "\n").unwrap();
    let mut h = again(&room);
    let found = h.found(&written).unwrap();
    println!("{found:?}: {}", h.lines().last().unwrap().words());
    assert_eq!(h.settings(0).unwrap().global.tint, 3.0);
}

/// Changed, lost, put in, spliced: what does each say, and does what is offered say it too?
#[test]
fn again_9_what_the_chain_says() {
    let mut silent = Vec::new();
    for what in [
        "changed",
        "lost",
        "a limit lost",
        "put in",
        "put in at the end",
        "spliced",
        "swapped values",
    ] {
        let (room, two) = (Room::new("s9a"), Room::new("s9b"));
        let mut h = made(&room);
        h.limit(&person(), "toned", None, &Say::default()).unwrap();
        change(&mut h, &person(), &Say::default(), |r| {
            r.global.whites = 1.0
        })
        .unwrap();
        let mut o = begin(&two);
        for v in 1..=9 {
            change(&mut o, &agent("b"), &Say::default(), |r| {
                r.global.blacks = v as f32
            })
            .unwrap();
        }
        let mut lines = lines_of(&room);
        let theirs = lines_of(&two);
        match what {
            "changed" => lines[4] = lines[4].replace("\"now\":4", "\"now\":44"),
            "lost" => drop(lines.remove(4)),
            "a limit lost" => drop(lines.remove(10)),
            "put in" => lines.insert(5, lines[4].replace("\"now\":4", "\"now\":44")),
            "put in at the end" => {
                let line = json!({"n":12,"at":1,"by":{"kind":"person","name":"the person"},"do":"step",
                    "kind":"settings","changes":[{"at":"/global/whites","now":9.0}]});
                lines.push(line.to_string());
            }
            // The first half of one, the second half of another.
            "spliced" => lines
                .splice(5.., theirs[5..].iter().cloned())
                .for_each(drop),
            _ => {
                // A whole line of another history in place of this one's.
                lines[4] = theirs[4].clone();
            }
        }
        std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
        let h = again(&room);
        let ask = json!({"call":"begin","edits":room.edits(),"by":{"kind":"agent","name":"a"}});
        println!(
            "{what}: noticed {:?}; read only {:?}; the door {:?}",
            h.noticed(),
            h.read_only(),
            history_answer(&ask, false).map(|v| v["noticed"].to_string())
        );
        if quiet(&h) {
            silent.push(what);
        }
    }
    assert!(silent.is_empty(), "{silent:?}");
}

/// My own damage: every value anywhere in a line replaced, with the checks made to fit.
#[test]
fn again_10_no_content_makes_it_fall() {
    let room = Room::new("s10");
    let mut h = begin(&room);
    let a = agent("a");
    for k in 0..3 {
        let by = if k == 1 { person() } else { a.clone() };
        change(&mut h, &by, &Say::default(), |r| {
            r.regions
                .push(region(["x", "y", "z"][k], [0.1, 0.1], [0.4, 0.4]));
            r.spatial.push(field(Some(["x", "y", "z"][k]), 0.2));
            r.heals.push(heal(0.2 + k as f32 * 0.1, 0.5, 0.3));
            r.global.exposure = k as f32;
        })
        .unwrap();
    }
    change(&mut h, &a, &Say::default(), |r| {
        r.heals.swap(0, 2);
        r.layers_order = vec!["z".into(), "x".into(), "y".into()];
    })
    .unwrap();
    h.hold(
        &person(),
        Some(rect([0.8, 0.8], [0.9, 0.9])),
        &[],
        &Say::default(),
    )
    .unwrap();
    h.limit(&person(), "toned", None, &Say::default()).unwrap();
    let cells: Place = serde_json::from_value(json!({"cells":[[3, 1, 9], [4, 1, 9]]})).unwrap();
    let other = Other {
        kind: "layer".into(),
        reaches: Some(cells),
        ..Other::default()
    };
    h.record(&a, &other, &Say::default()).unwrap();
    h.keep(&a, "v", &Say::default()).unwrap();
    let (branch, _) = h.branch(&a, "v").unwrap();
    let u = h.undo(&a, &one(1)).unwrap().lines[0];
    h.undo(&a, &one(u)).unwrap();
    h.saved().unwrap();
    let lines: Vec<Value> = lines_of(&room)
        .iter()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect();
    let mut dice = Dice(20_261_224);
    let pool = [
        json!(null),
        json!(true),
        json!(-1),
        json!(0),
        json!(1),
        json!(65_535),
        json!(65_536),
        json!(9_007_199_254_740_991u64),
        json!(u64::MAX),
        json!(1e308),
        json!(-0.0),
        json!(""),
        json!("x"),
        json!("/"),
        json!("/regions"),
        json!("/regions/x/adjustments/exposure"),
        json!("/heals/1/center"),
        json!("~2/\u{0}"),
        json!([]),
        json!([[]]),
        json!({}),
        json!([[1, 0]]),
        json!([[0, 5]]),
        json!([[200, 9, 1]]),
        json!([0.5, 0.5]),
        json!("undo"),
        json!("step"),
        json!("begin"),
        json!("cut"),
        json!("saved"),
        json!("branch"),
    ];
    fn spots(v: &Value, at: String, all: &mut Vec<String>) {
        all.push(at.clone());
        match v {
            Value::Object(o) => o.iter().for_each(|(k, v)| {
                spots(
                    v,
                    format!("{at}/{}", k.replace('~', "~0").replace('/', "~1")),
                    all,
                )
            }),
            Value::Array(o) => o
                .iter()
                .enumerate()
                .take(4)
                .for_each(|(i, v)| spots(v, format!("{at}/{i}"), all)),
            _ => {}
        }
    }
    let (mut fell, mut open, mut closed) = (Vec::new(), 0, 0);
    std::panic::set_hook(Box::new(|_| {}));
    for round in 0..1500 {
        let mut lines = lines.clone();
        let mut done = String::new();
        for _ in 0..=dice.roll(2) {
            let i = dice.roll(lines.len() as u64) as usize;
            let mut all = Vec::new();
            spots(&lines[i], String::new(), &mut all);
            all.remove(0);
            let at = all[dice.roll(all.len() as u64) as usize].clone();
            let new = pool[dice.roll(pool.len() as u64) as usize].clone();
            done += &format!("line {i}{at} = {new}; ");
            if let Some(v) = lines[i].pointer_mut(&at) {
                *v = new;
            }
        }
        std::fs::write(room.file(), chained(&lines)).unwrap();
        let got = std::panic::catch_unwind(|| {
            let Ok(Some(mut h)) = History::open(&room.edits()) else {
                return true;
            };
            let shut = h.read_only().is_some();
            for on in [0, branch, 77] {
                let _ = (h.report(on), h.settings(on), h.offered(on), h.version("v"));
            }
            let _ = h.found(&disk(|r| r.global.whites = 3.0));
            for by in [person(), agent("a"), agent("")] {
                let _ = change_if(&mut h, &by, |r| r.global.tint += 1.0);
                let _ = change_if(&mut h, &by, |r| {
                    r.heals.pop();
                    r.regions.pop();
                });
                let _ = (h.undo(&by, &Take::default()), h.redo(&by, 0));
                let _ = h.undo(&by, &one(5));
                let _ = (h.keep(&by, "w", &Say::default()), h.branch(&by, "v"));
                let _ = h.let_go(&by, &Say::default());
                let _ = h.saved();
            }
            let _ = h.report(0);
            shut
        });
        match got {
            Ok(true) => closed += 1,
            Ok(false) => open += 1,
            Err(e) => {
                let said = e.downcast_ref::<String>().cloned();
                fell.push(format!("{round}: {done} {said:?}"));
            }
        }
    }
    let _ = std::panic::take_hook();
    println!("{open} open, {closed} closed, {} fell", fell.len());
    assert!(fell.is_empty(), "{:#?}", &fell[..fell.len().min(8)]);
}
fn change_if(h: &mut History, by: &Author, f: impl FnOnce(&mut DevelopmentRecipe)) -> Option<Done> {
    let mut r = h.settings(0).ok()?;
    f(&mut r);
    h.step(by, &r, &Say::default()).ok()
}

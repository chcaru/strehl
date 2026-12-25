//! The independent reviewer's tests of the history's model, as they came from
//! the review of step P2, part one: 14 passed and 16 failed then. `order_*` are
//! ten orders of events written before the code was read; `file_*`, `model_*` and
//! `hold_*` came after.
//!
//! One word was changed since. A line edited by hand is noticed and said, and
//! does not close the history (the root's ruling), so
//! `file_last_line_edited_then_another_line` asks for either.
//! Three tests give a line's check beside its number, since a number alone is
//! refused.
use serde_json::json;
use std::path::{Path, PathBuf};
use strehl_edit::history::{Author, Done, History, Other, Place, Say, Take, settings_from};
use strehl_edit::{
    AdaptiveParameters, DevelopmentRecipe, Heal, RegionAdjustment, RegionShape, SpatialTreatment,
};

type Way = Box<dyn Fn(&mut DevelopmentRecipe)>;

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

// ---- the ten orders ----

#[test]
fn order_01_one_slider_person_first() {
    let room = Room::new("o1");
    let mut h = begin(&room);
    let p = expose(&mut h, &person(), 0.5);
    let a = expose(&mut h, &agent("night"), 0.8);
    let done = h.undo(&person(), &Take::default()).unwrap();
    assert_eq!((done.took.clone(), exposure(&h)), (vec![p], 0.8));
    assert_eq!(h.steps_on(0), [a]);
    // Is the person told that nothing moved, and whose value it is?
    println!("told: {}", serde_json::to_string(&done).unwrap());
    assert!(done.same);
    let told = serde_json::to_string(&done).unwrap();
    assert!(
        told.contains("night"),
        "not told whose value stands: {told}"
    );
}

#[test]
fn order_02_one_slider_agent_undoes() {
    let room = Room::new("o2");
    let mut h = begin(&room);
    expose(&mut h, &person(), 0.5);
    expose(&mut h, &agent("night"), 0.8);
    h.undo(&agent("night"), &Take::default()).unwrap();
    assert_eq!(exposure(&h), 0.5);
}

#[test]
fn order_03_the_ground_goes() {
    let room = Room::new("o3");
    let mut h = begin(&room);
    let a = agent("night");
    let made = change(&mut h, &a, &Say::default(), |r| {
        r.regions.push(region("r1", [0.1, 0.1], [0.2, 0.2]));
    })
    .unwrap()
    .lines[0];
    change(&mut h, &person(), &Say::default(), |r| {
        r.regions[0].adjustments.shadows = 30.0;
    })
    .unwrap();
    let refused = h.undo(&a, &Take::default());
    println!("the agent is told: {refused:?}");
    assert!(refused.is_err());
    // The person takes the region away: their own step waits, and is named.
    let done = h.undo(&person(), &one(made)).unwrap();
    assert_eq!(done.waits, [made + 1]);
    assert!(h.settings(0).unwrap().regions.is_empty());
    h.undo(&person(), &one(done.lines[0])).unwrap();
    assert_eq!(h.settings(0).unwrap().regions[0].adjustments.shadows, 30.0);
}

#[test]
fn order_03b_the_agent_takes_the_region_away_by_a_step() {
    let room = Room::new("o3b");
    let mut h = begin(&room);
    let a = agent("night");
    change(&mut h, &a, &Say::default(), |r| {
        r.regions.push(region("r1", [0.1, 0.1], [0.2, 0.2]));
    })
    .unwrap();
    change(&mut h, &person(), &Say::default(), |r| {
        r.regions[0].adjustments.shadows = 30.0;
    })
    .unwrap();
    // The same thing as a new step instead of an undo.
    let gone = change(&mut h, &a, &Say::default(), |r| r.regions.clear());
    println!("a step that removes it: {gone:?}");
    assert!(
        gone.is_err(),
        "an undo is refused here, and a step with the same effect goes through"
    );
}

#[test]
fn order_04_undo_of_undo_of_undo() {
    let room = Room::new("o4");
    let mut h = begin(&room);
    let p = person();
    let s1 = expose(&mut h, &p, 0.5);
    change(&mut h, &p, &Say::default(), |r| r.global.contrast = 9.0).unwrap();
    let full = bytes(&h.settings(0).unwrap());
    let u1 = h.undo(&p, &one(s1)).unwrap().lines[0];
    let first = bytes(&h.settings(0).unwrap());
    let u2 = h.undo(&p, &one(u1)).unwrap().lines[0];
    assert_eq!(bytes(&h.settings(0).unwrap()), full);
    h.undo(&p, &one(u2)).unwrap();
    assert_eq!(bytes(&h.settings(0).unwrap()), first);
    // Two plain presses take two steps back.
    h.redo(&p, 0).ok();
    let room = Room::new("o4b");
    let mut h = begin(&room);
    expose(&mut h, &p, 0.5);
    change(&mut h, &p, &Say::default(), |r| r.global.contrast = 9.0).unwrap();
    h.undo(&p, &Take::default()).unwrap();
    h.undo(&p, &Take::default()).unwrap();
    assert!(h.steps_on(0).is_empty());
    h.redo(&p, 0).unwrap();
    assert_eq!(h.steps_on(0), [1]);
    h.redo(&p, 0).unwrap();
    assert_eq!(h.steps_on(0), [1, 2]);
}

#[test]
fn order_05_redo_after_a_new_step() {
    let room = Room::new("o5");
    let mut h = begin(&room);
    let p = person();
    let a = expose(&mut h, &p, 0.3);
    let u = h.undo(&p, &Take::default()).unwrap().lines[0];
    expose(&mut h, &p, 0.6);
    assert!(h.redo(&p, 0).is_err());
    let done = h.undo(&p, &one(u)).unwrap();
    assert!(h.steps_on(0).contains(&a));
    assert_eq!(exposure(&h), 0.6);
    assert!(done.same);
}

#[test]
fn order_06_names() {
    let room = Room::new("o6");
    let mut h = begin(&room);
    expose(&mut h, &person(), 0.5);
    for name in ["Person", "person ", " the person", "You", "STREHL"] {
        let got = change(&mut h, &agent(name), &Say::default(), |r| {
            r.global.contrast += 1.0;
        });
        assert!(got.is_err(), "{name:?} was let through");
    }
    let done = change(&mut h, &agent("  "), &Say::default(), |r| {
        r.global.contrast = 1.0;
    });
    assert_eq!(done.unwrap().author, "agent 1");
    // Two agents with one name share an undo.
    change(&mut h, &agent("twin"), &Say::default(), |r| {
        r.global.tint = 1.0;
    })
    .unwrap();
    let theirs = change(&mut h, &agent("twin"), &Say::default(), |r| {
        r.global.whites = 1.0;
    });
    let took = h.undo(&agent("twin"), &Take::default()).unwrap().took;
    assert_eq!(took, theirs.unwrap().lines);
}

#[test]
fn order_07_two_names_and_every_way_to_the_persons_step() {
    let room = Room::new("o7");
    let mut h = begin(&room);
    let p = expose(&mut h, &person(), 0.5);
    let n = change(&mut h, &agent("night"), &Say::default(), |r| {
        r.global.contrast = 5.0;
    })
    .unwrap()
    .lines[0];
    assert!(h.undo(&agent("day"), &Take::default()).is_err());
    let undo = h.undo(&person(), &one(n)).unwrap().lines[0];
    let ways = [
        one(p),
        one(undo),
        Take {
            author: Some("person".into()),
            ..Take::default()
        },
        Take {
            author: Some("the person".into()),
            ..Take::default()
        },
        Take {
            since: Some("0".into()),
            author: Some("person".into()),
            ..Take::default()
        },
    ];
    for take in ways {
        assert!(h.undo(&agent("day"), &take).is_err(), "{take:?}");
    }
    assert_eq!(h.steps_on(0), [p]);
}

#[test]
fn order_08_a_waiting_step_whose_thing_comes_back() {
    let room = Room::new("o8");
    let mut h = begin(&room);
    let before = h.last();
    expose(&mut h, &person(), 0.5);
    let mut late = DevelopmentRecipe::default();
    late.global.exposure = 0.8;
    let say = Say {
        seen: Some(before),
        seen_check: h.check(before).unwrap().into(),
        ..Say::default()
    };
    let done = h.step(&agent("night"), &late, &say).unwrap();
    assert!(done.aside.is_some());
    assert_eq!(exposure(&h), 0.5);
    h.undo(&person(), &Take::default()).unwrap();
    assert_eq!(exposure(&h), 0.0);
    // The way back to it is the person's: they switch it on by its undo.
    h.undo(&person(), &one(done.lines[0] + 1)).unwrap();
    assert_eq!(exposure(&h), 0.8);
}

#[test]
fn order_09_a_version_whose_step_is_undone() {
    let room = Room::new("o9");
    let mut h = begin(&room);
    expose(&mut h, &person(), 0.5);
    change(&mut h, &agent("night"), &Say::default(), |r| {
        r.global.contrast = 5.0;
    })
    .unwrap();
    let kept = bytes(&h.settings(0).unwrap());
    h.keep(&person(), "deep", &Say::default()).unwrap();
    h.undo(&agent("night"), &Take::default()).unwrap();
    assert_ne!(bytes(&h.settings(0).unwrap()), kept);
    assert_eq!(bytes(&again(&room).version("deep").unwrap()), kept);
}

#[test]
fn order_10_an_undo_of_many_taken_back() {
    let room = Room::new("o10");
    let mut h = begin(&room);
    let a = agent("night");
    h.keep(&person(), "deep", &Say::default()).unwrap();
    let mut n = Vec::new();
    for i in 0..3 {
        let done = change(&mut h, &a, &Say::default(), |r| match i {
            0 => r.global.exposure = 1.0,
            1 => r.global.contrast = 1.0,
            _ => r.global.tint = 1.0,
        });
        n.push(done.unwrap().lines[0]);
    }
    h.undo(&a, &one(n[1])).unwrap();
    let take = Take {
        author: Some("agent".into()),
        since: Some("deep".into()),
        ..Take::default()
    };
    let all = h.undo(&a, &take).unwrap();
    assert_eq!(all.took, [n[0], n[2]]);
    h.undo(&a, &one(all.lines[0])).unwrap();
    assert_eq!(h.steps_on(0), [n[0], n[2]]);
}

// ---- the model, after its code was read ----

/// "Where both touch one thing yours wins": the person's last word on the slider was an undo.
#[test]
fn model_an_undo_by_the_person_is_a_word_too() {
    let room = Room::new("m1");
    let mut h = begin(&room);
    let a = agent("night");
    let n = expose(&mut h, &a, 0.8);
    let seen = h.last();
    h.undo(&person(), &one(n)).unwrap();
    let mut late = DevelopmentRecipe::default();
    late.global.exposure = 0.9;
    let say = Say {
        seen: Some(seen),
        seen_check: h.check(seen).unwrap().into(),
        ..Say::default()
    };
    let done = h.step(&a, &late, &say).unwrap();
    println!("{done:?}");
    assert!(
        done.aside.is_some() || !done.unseen.is_empty(),
        "the person took the slider back, unseen; the agent's next step moved it again, and nobody is told"
    );
}

/// The person tries a slider in a Strehl without a history and puts it back.
#[test]
fn model_a_change_put_back_in_an_older_strehl() {
    let room = Room::new("m2");
    let mut h = begin(&room);
    let mut disk = DevelopmentRecipe::default();
    change(&mut h, &agent("night"), &Say::default(), |r| {
        r.global.contrast = 5.0;
    })
    .unwrap();
    // The older desktop writes its own settings: exposure up, a look in between, then down again.
    disk.global.exposure = 0.5;
    assert!(h.found(&disk).unwrap().is_some());
    disk.global.exposure = 0.0;
    let found = h.found(&disk).unwrap();
    println!("found: {found:?}, exposure now {}", exposure(&h));
    assert_eq!(
        exposure(&h),
        0.0,
        "the person put the slider back, and the history still has it up"
    );
}

/// The same with a history that the person's own steps made: they go back to an older state by hand.
#[test]
fn model_an_older_state_chosen_again_in_an_older_strehl() {
    let room = Room::new("m3");
    let mut h = begin(&room);
    expose(&mut h, &person(), 0.5);
    expose(&mut h, &person(), 1.0);
    let mut disk = DevelopmentRecipe::default();
    disk.global.exposure = 1.0;
    assert_eq!(h.found(&disk).unwrap(), None);
    disk.global.exposure = 0.5; // moved by hand in the older desktop
    h.found(&disk).unwrap();
    assert_eq!(
        exposure(&h),
        0.5,
        "the person's change is taken for an old file"
    );
}

/// An agent makes many steps through the bench, which never writes the settings file. That file is
/// then only old, and nobody has touched it.
#[test]
fn model_a_settings_file_that_is_only_old() {
    let room = Room::new("m3b");
    let mut h = begin(&room);
    let disk = DevelopmentRecipe::default();
    for i in 1..=450 {
        change(&mut h, &agent("night"), &Say::default(), |r| match i % 2 {
            0 => r.global.exposure = (i % 40) as f32 / 10.0 + 0.1,
            _ => r.global.contrast = (i % 40) as f32 + 0.5,
        })
        .unwrap();
    }
    let before = bytes(&h.settings(0).unwrap());
    let found = h.found(&disk).unwrap();
    println!("found {found:?}: {}", h.lines().last().unwrap().words());
    assert_eq!(
        bytes(&h.settings(0).unwrap()),
        before,
        "an untouched settings file became a step of the person's"
    );
}

/// Whoever changed the settings file, it is the person's step from then on.
#[test]
fn model_a_change_on_disk_is_nobodys() {
    let room = Room::new("m4");
    let mut h = begin(&room);
    h.hold(
        &person(),
        Some(rect([0.1, 0.1], [0.2, 0.2])),
        &[],
        &Say::default(),
    )
    .unwrap();
    h.limit(&person(), "toned", None, &Say::default()).unwrap();
    // Today's agents change the settings through the desktop's control door.
    let mut disk = DevelopmentRecipe::default();
    disk.heals.push(heal(0.15, 0.15, 0.3));
    h.found(&disk).unwrap();
    let (offered, beyond) = h.offered(0).unwrap();
    println!("beyond {beyond:?}, covers offered {}", offered.heals.len());
    assert!(
        offered.heals.is_empty(),
        "a cover in the held place, past the limit, is offered as the person's own"
    );
}

/// The two lines "step" and "set aside" are one thing; a power cut may part them.
#[test]
fn model_a_cut_between_a_step_and_its_setting_aside() {
    let room = Room::new("m5");
    let mut h = begin(&room);
    let before = h.last();
    expose(&mut h, &person(), 0.5);
    let mut late = DevelopmentRecipe::default();
    late.global.exposure = 0.8;
    let say = Say {
        seen: Some(before),
        seen_check: h.check(before).unwrap().into(),
        ..Say::default()
    };
    h.step(&agent("night"), &late, &say).unwrap();
    let text = std::fs::read_to_string(room.file()).unwrap();
    let last = text.trim_end().rfind('\n').unwrap();
    std::fs::write(room.file(), &text[..last + 20]).unwrap();
    assert_eq!(
        exposure(&again(&room)),
        0.5,
        "the step that was set aside is on, over the person's"
    );
}

/// Settings of many kinds, one after another: each step off gives what it would have been without it.
#[test]
fn model_every_change_is_held_and_goes_again() {
    let make = |h: &mut History, skip: Option<usize>| {
        for k in 0..14 {
            if skip == Some(k) {
                continue;
            }
            let by = if k % 3 == 0 { person() } else { agent("a") };
            change(h, &by, &Say::default(), |r| match k {
                0 => r.global.exposure = 0.25,
                1 => r.regions.push(region("a", [0.1, 0.1], [0.3, 0.3])),
                2 => r.regions.push(region("b", [0.2, 0.2], [0.4, 0.4])),
                3 => r.heals.push(heal(0.5, 0.5, 0.2)),
                4 => r.heals.push(heal(0.6, 0.6, 0.2)),
                5 => {
                    if r.regions.len() > 1 {
                        r.layers_order = r.regions.iter().rev().map(|x| x.id.clone()).collect();
                    }
                }
                6 => {
                    r.crop =
                        serde_json::from_value(json!({"min":[0.1,0.1],"max":[0.9,0.9]})).unwrap()
                }
                7 => r.glints = Some(0.7),
                8 => {
                    r.backdrop = serde_json::from_value(
                        json!({"threshold":0.01,"softness":1.0,"key":"dark"}),
                    )
                    .unwrap()
                }
                9 => r.relief = 0.4,
                10 => {
                    if r.regions.iter().any(|x| x.id == "a") {
                        r.set_key_choice("a", Some(strehl_edit::KeyChoice::Keep));
                    }
                }
                11 => r.hdr.peak_nits = 1500.0,
                12 => {
                    if let Some(h) = r.heals.iter_mut().find(|h| h.center == [0.6, 0.6]) {
                        h.enabled = false;
                    }
                }
                _ => r.scale_bar = serde_json::from_value(json!({"length_um": 500.0})).unwrap(),
            })
            .unwrap();
        }
    };
    for k in 0..14u64 {
        let (one_room, two_room) = (Room::new("m6a"), Room::new("m6b"));
        let mut with = begin(&one_room);
        make(&mut with, None);
        with.undo(&person(), &one(k + 1)).unwrap();
        let mut without = begin(&two_room);
        make(&mut without, Some(k as usize));
        // An order that says what the list says already is no order.
        let plain = |mut r: DevelopmentRecipe| {
            if r.layers_order.iter().eq(r.regions.iter().map(|x| &x.id)) {
                r.layers_order.clear();
            }
            r
        };
        let (a, b) = (
            plain(with.settings(0).unwrap()),
            plain(without.settings(0).unwrap()),
        );
        assert!(a == b, "step {k}: {} against {}", bytes(&a), bytes(&b));
    }
}

/// A heal moved in one step while another is added: which one is it afterwards?
#[test]
fn model_covers_without_names_are_mixed_up() {
    let room = Room::new("m7");
    let mut h = begin(&room);
    let a = agent("a");
    change(&mut h, &a, &Say::default(), |r| {
        r.heals.push(heal(0.3, 0.3, 0.2));
        r.heals.push(heal(0.6, 0.6, 0.2));
    })
    .unwrap();
    // One is taken away and a new one made elsewhere, in one drag of the brush.
    change(&mut h, &person(), &Say::default(), |r| {
        r.heals.remove(0);
        r.heals.push(heal(0.8, 0.2, -0.3));
    })
    .unwrap();
    let says = h.lines()[2].words();
    println!("{says}");
    let undone = h.undo(&a, &Take::default());
    println!("{undone:?}");
    assert!(
        !says.contains("(was"),
        "a cover taken away and another made reads as one cover that was moved"
    );
}

// ---- holds ----

/// Two covers that overlap, one of them over the held place, laid in the other order.
#[test]
fn hold_covers_in_another_order() {
    let room = Room::new("h1");
    let mut h = begin(&room);
    change(&mut h, &person(), &Say::default(), |r| {
        r.heals.push(heal(0.30, 0.30, 0.2));
        r.heals.push(heal(0.32, 0.30, 0.4));
    })
    .unwrap();
    h.hold(
        &person(),
        Some(rect([0.29, 0.28], [0.33, 0.32])),
        &[],
        &Say::default(),
    )
    .unwrap();
    let got = change(&mut h, &agent("a"), &Say::default(), |r| r.heals.reverse());
    println!("{got:?}");
    assert!(
        got.is_err(),
        "the later cover wins where two overlap, so the held place moves"
    );
}

/// Every other field, one at a time, against a held place.
#[test]
fn hold_every_other_setting() {
    let ways: Vec<(&str, Way)> = vec![
        ("temperature", Box::new(|r| r.global.temperature = 3.0)),
        ("glints", Box::new(|r| r.glints = Some(0.5))),
        ("relief", Box::new(|r| r.relief = 0.2)),
        (
            "backdrop",
            Box::new(|r| {
                r.backdrop =
                    serde_json::from_value(json!({"threshold":0.01,"softness":1.0,"key":"dark"}))
                        .unwrap()
            }),
        ),
        ("peak", Box::new(|r| r.hdr.peak_nits = 1200.0)),
        (
            "a region round it",
            Box::new(|r| r.regions.push(region("x", [0.0, 0.0], [1.0, 1.0]))),
        ),
        (
            "a polygon round it",
            Box::new(|r| {
                let mut x = region("x", [0.0, 0.0], [1.0, 1.0]);
                x.shape = RegionShape::Polygon {
                    points: vec![[0.05, 0.05], [0.9, 0.05], [0.9, 0.9], [0.05, 0.9]],
                };
                r.regions.push(x);
            }),
        ),
        (
            "the region there moved away",
            Box::new(|r| {
                r.regions[0].shape = RegionShape::Rectangle {
                    min: [0.8, 0.8],
                    max: [0.9, 0.9],
                }
            }),
        ),
        (
            "the region there off",
            Box::new(|r| r.regions[0].enabled = false),
        ),
        ("a cover", Box::new(|r| r.heals.push(heal(0.4, 0.4, 0.2)))),
        (
            "a treatment of all",
            Box::new(|r| {
                r.spatial.push(field(None, 0.5));
            }),
        ),
        (
            "a treatment of the region",
            Box::new(|r| {
                r.spatial.push(field(Some("here"), 0.5));
            }),
        ),
    ];
    for (name, way) in ways {
        let room = Room::new("h2");
        let mut h = begin(&room);
        change(&mut h, &person(), &Say::default(), |r| {
            r.regions.push(region("here", [0.3, 0.3], [0.5, 0.5]));
        })
        .unwrap();
        h.hold(
            &person(),
            Some(rect([0.38, 0.38], [0.42, 0.42])),
            &[],
            &Say::default(),
        )
        .unwrap();
        let got = change(&mut h, &agent("a"), &Say::default(), |r| way(r));
        assert!(got.is_err(), "{name} went through");
    }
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

/// Two local treatments whose regions overlap over the held place, laid in the other order.
#[test]
fn hold_treatments_in_another_order() {
    let room = Room::new("h1b");
    let mut h = begin(&room);
    change(&mut h, &person(), &Say::default(), |r| {
        r.regions.push(region("a", [0.1, 0.1], [0.5, 0.5]));
        r.regions.push(region("b", [0.2, 0.2], [0.6, 0.6]));
        r.spatial = vec![field(Some("a"), 0.5), field(Some("b"), -0.5)];
        r.spatial[0].tone_ev = vec![0.9, 0.0, 0.9, 0.0, 0.9, 0.0, 0.9, 0.0];
    })
    .unwrap();
    h.hold(
        &person(),
        Some(rect([0.3, 0.3], [0.4, 0.4])),
        &[],
        &Say::default(),
    )
    .unwrap();
    let before = h.settings(0).unwrap();
    let got = change(&mut h, &agent("a"), &Say::default(), |r| {
        r.spatial.reverse()
    });
    let mut after = before.clone();
    after.spatial.reverse();
    let light = |r: &DevelopmentRecipe| r.apply_pixel([0.1, 0.1, 0.1], [0.35, 0.35]);
    println!("{:?} against {:?}; {got:?}", light(&before), light(&after));
    assert!(light(&before) == light(&after) || got.is_err());
}

/// A step of another kind that says a small reach, and one that says none.
#[test]
fn hold_other_kinds() {
    let room = Room::new("h3");
    let mut h = begin(&room);
    h.hold(
        &person(),
        Some(rect([0.38, 0.38], [0.42, 0.42])),
        &[],
        &Say::default(),
    )
    .unwrap();
    let mut other = Other {
        kind: "a kind from tomorrow".into(),
        ..Other::default()
    };
    assert!(h.record(&agent("a"), &other, &Say::default()).is_err());
    other.reaches = Some(rect([0.8, 0.8], [0.9, 0.9]));
    assert!(h.record(&agent("a"), &other, &Say::default()).is_ok());
    // The limit: what an agent says of its own step is believed.
    h.limit(&person(), "toned", None, &Say::default()).unwrap();
    assert_eq!(h.offered(0).unwrap().1.len(), 1);
}

// ---- the file ----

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

#[test]
fn file_damage_to_one_line_costs_one_line() {
    let mut bad = Vec::new();
    let mut try_one = |what: &str, spoil: &dyn Fn(&mut Vec<String>)| {
        let room = Room::new("f1");
        let whole = bytes(&made(&room).settings(0).unwrap());
        let mut lines = lines_of(&room);
        spoil(&mut lines);
        std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
        let kept = std::fs::read(room.file()).unwrap();
        let h = again(&room);
        let same = bytes(&h.settings(0).unwrap()) == whole;
        println!(
            "{what}: {} of 10 lines read, same settings {same}, says {:?}",
            h.lines().len(),
            h.read_only()
        );
        assert_eq!(std::fs::read(room.file()).unwrap(), kept);
        if h.lines().len() < 9 {
            bad.push(format!("{what}: {} of 10", h.lines().len()));
        }
    };
    try_one("torn in the middle", &|l| l[4].truncate(40));
    try_one("one letter in the middle", &|l| {
        l[4] = l[4].replace("\"at\"", "\"At\"")
    });
    try_one("a line doubled", &|l| {
        let x = l[4].clone();
        l.insert(4, x);
    });
    try_one("two lines changed places", &|l| l.swap(4, 5));
    try_one("a line gone", &|l| drop(l.remove(4)));
    try_one("the last line edited", &|l| {
        let i = l.len() - 1;
        l[i] = l[i].replace("0.9", "0.7");
    });
    assert!(bad.is_empty(), "one bad line costs all after it: {bad:?}");
}

#[test]
fn file_first_line_gone_gives_no_settings() {
    let room = Room::new("f2");
    made(&room);
    let mut lines = lines_of(&room);
    lines[0].truncate(30);
    std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
    let h = again(&room);
    println!("{:?}", h.read_only());
    assert!(
        h.settings(0).is_err(),
        "a history whose beginning cannot be read gives Strehl's own first settings as the photograph's"
    );
}

/// Edited while it was last, then another line is added: is it ever noticed?
#[test]
fn file_last_line_edited_then_another_line() {
    let room = Room::new("f3");
    made(&room);
    let mut lines = lines_of(&room);
    let i = lines.len() - 1;
    lines[i] = lines[i].replace("\"now\":0.9", "\"now\":0.7");
    std::fs::write(room.file(), lines.join("\n") + "\n").unwrap();
    let mut h = again(&room);
    let quiet = |h: &History| h.read_only().is_none() && h.noticed().is_empty();
    let quiet_at_first = quiet(&h);
    let next = change(&mut h, &person(), &Say::default(), |r| {
        r.global.whites = 1.0;
    });
    println!(
        "quiet {quiet_at_first}; next {:?}; now {:?}",
        next.is_ok(),
        again(&room).noticed()
    );
    assert!(
        !quiet_at_first && !quiet(&again(&room)),
        "it is not noticed later either: the next line takes the edited one's fingerprint"
    );
}

#[test]
fn file_of_another_photograph() {
    let (one_room, two_room) = (Room::new("f4a"), Room::new("f4b"));
    made(&one_room);
    std::fs::copy(one_room.file(), two_room.file()).unwrap();
    // This photograph has settings of its own: contrast 3, and nothing else.
    let mut h = again(&two_room);
    let mut own = DevelopmentRecipe::default();
    own.global.contrast = 3.0;
    let found = h.found(&own).unwrap();
    let now = h.settings(0).unwrap().global;
    println!("found {found:?}; its own settings are contrast 3; the history now gives {now:?}");
    assert!(
        h.read_only().is_some() || now == own.global,
        "another photograph's history is taken for this one's, and nothing says so"
    );
}

/// A line whose numbers point past the end: made by hand, or by a build with another idea.
#[test]
fn file_numbers_that_point_nowhere() {
    use sha2::Digest as _;
    let mut fell = Vec::new();
    for tail in [
        json!({"do":"keep","name":"far","pins":[[1, 40]],"state":"x"}),
        json!({"do":"undo","of":[77]}),
        json!({"do":"hold","of":[77]}),
        json!({"do":"branch","name":"x","from":77}),
        json!({"do":"step","kind":"settings","on":77}),
        json!({"do":"undo","of":[10]}),
    ] {
        let room = Room::new("f5");
        made(&room);
        let last = lines_of(&room).pop().unwrap();
        let hash = sha2::Sha256::digest(last.as_bytes());
        let prev: String = hash[..8].iter().map(|b| format!("{b:02x}")).collect();
        let mut line = json!({"n":10,"at":1,"by":{"kind":"agent","name":"x"},"prev":prev});
        for (k, v) in tail.as_object().unwrap() {
            line[k] = v.clone();
        }
        let mut text = std::fs::read_to_string(room.file()).unwrap();
        text += &format!("{line}\n");
        std::fs::write(room.file(), text).unwrap();
        let path = room.edits();
        let got = std::panic::catch_unwind(|| {
            let mut h = History::open(&path).unwrap().unwrap();
            let mut said = format!("read only {:?}", h.read_only().is_some());
            said += &format!(
                ", version {:?}",
                h.version("far").map(|_| ()).map_err(|e| e.to_string())
            );
            said += &format!(", report {}", h.report(0).is_ok());
            let mut disk = DevelopmentRecipe::default();
            disk.global.whites = 3.0;
            said += &format!(", found {:?}", h.found(&disk).map_err(|e| e.to_string()));
            said
        });
        println!("{tail}: {got:?}");
        if got.is_err() {
            fell.push(tail.to_string());
        }
    }
    assert!(fell.is_empty(), "a file made the program panic: {fell:?}");
}

/// A later build's words: an unknown key, kind, word, hand, mark, and a higher `needs`.
#[test]
fn file_from_a_newer_strehl() {
    use sha2::Digest as _;
    for (what, tail) in [
        ("key", json!({"do":"step","kind":"settings","tomorrow":[1]})),
        (
            "kind",
            json!({"do":"step","kind":"tomorrow","what":{"x":1}}),
        ),
        (
            "mark",
            json!({"do":"step","kind":"layer","marks":["tomorrow"]}),
        ),
        ("word", json!({"do":"tomorrow"})),
        (
            "hand",
            json!({"do":"step","kind":"settings","by":{"kind":"rig","name":"pi"}}),
        ),
        ("needs", json!({"do":"step","kind":"settings","needs":2})),
        (
            "setting",
            json!({"do":"step","kind":"settings","changes":[{"at":"/tomorrow","now":1}]}),
        ),
        (
            "field",
            json!({"do":"step","kind":"settings","changes":[{"at":"/global/tomorrow","now":1.0}]}),
        ),
    ] {
        let room = Room::new("f6");
        made(&room);
        let last = lines_of(&room).pop().unwrap();
        let hash = sha2::Sha256::digest(last.as_bytes());
        let prev: String = hash[..8].iter().map(|b| format!("{b:02x}")).collect();
        let mut line = json!({"n":10,"at":1,"by":{"kind":"agent","name":"x"},"prev":prev});
        for (k, v) in tail.as_object().unwrap() {
            line[k] = v.clone();
        }
        let mut text = std::fs::read_to_string(room.file()).unwrap();
        text += &format!("{line}\n");
        std::fs::write(room.file(), &text).unwrap();
        let mut h = again(&room);
        let settings = h
            .settings(0)
            .map(|_| "settings")
            .map_err(|e| format!("{e:#}"));
        let report = h.report(0).map(|_| "report").map_err(|e| format!("{e:#}"));
        let more = change_or(&mut h);
        let kept = std::fs::read_to_string(room.file())
            .unwrap()
            .starts_with(&text);
        println!(
            "{what}: read only {:?}; {settings:?}; {report:?}; one more {more}; kept {kept}",
            h.read_only()
        );
        assert!(kept);
    }
}
fn change_or(h: &mut History) -> String {
    let Ok(mut r) = h.settings(0) else {
        return "not tried".into();
    };
    r.global.whites = 2.0;
    format!(
        "{:?}",
        h.step(&person(), &r, &Say::default()).map(|d| d.lines)
    )
}

/// A build whose settings have one field more reads the same history: does a kept version still open?
/// Imitated from the other side: the fingerprint of a version was taken over one field more.
#[test]
fn file_a_version_after_a_new_slider() {
    let whole = strehl_edit::history::whole_settings(&DevelopmentRecipe::default()).unwrap();
    println!("a version's fingerprint is over: {whole}");
    let sliders = whole["global"].as_object().unwrap().len();
    // Every slider is written, also at its neutral value: a new one changes the text of old settings.
    assert!(settings_from(&whole).is_ok());
    assert!(
        sliders < 10,
        "neutral sliders are in the text, so a build with one slider more finds another fingerprint \
         and refuses every version kept before it"
    );
}

/// The cost of opening and of one more step, by length. Seconds are not timings; the growth is.
#[test]
#[ignore]
fn file_growth() {
    for n in [1000u64, 2000, 5000, 10000] {
        let room = Room::new("f7");
        begin(&room);
        // Written as the model writes them, without its flush for each line.
        long(&room.file(), n);
        let mut disk = DevelopmentRecipe::default();
        let clock = std::time::Instant::now;
        let t = clock();
        let mut h = again(&room);
        let open = t.elapsed();
        assert_eq!((h.lines().len() as u64, h.read_only()), (n + 1, None));
        let t = clock();
        disk.global = h.settings(0).unwrap().global;
        let settings = t.elapsed();
        let t = clock();
        h.found(&disk).unwrap();
        let found_same = t.elapsed();
        let t = clock();
        change(&mut h, &agent("a"), &Say::default(), |r| {
            r.global.whites = 7.0;
        })
        .unwrap();
        let step = t.elapsed();
        let t = clock();
        h.report(0).unwrap();
        let report = t.elapsed();
        disk.global.blacks = 55.0;
        let t = clock();
        let found = h.found(&disk).unwrap();
        println!(
            "{n} lines, {} bytes: open {open:?}, settings {settings:?}, found (same) {found_same:?}, \
             step {step:?}, report {report:?}, found (a change, {found:?}) {:?}",
            std::fs::metadata(room.file()).unwrap().len(),
            t.elapsed()
        );
    }
}
fn long(file: &Path, n: u64) {
    use sha2::Digest as _;
    let mut text = std::fs::read_to_string(file).unwrap();
    let mut last = text.trim_end().to_owned();
    for i in 1..=n {
        let hash = sha2::Sha256::digest(last.as_bytes());
        let prev: String = hash[..8].iter().map(|b| format!("{b:02x}")).collect();
        let names = ["exposure", "contrast", "shadows", "tint"];
        let name = names[(i % 4) as usize];
        let mut line = json!({"n":i,"at":1,"by":{"kind":"agent","name":"a"},"prev":prev});
        if i % 5 == 0 {
            line["do"] = json!("undo");
            line["of"] = json!([i - 1]);
        } else {
            line["do"] = json!("step");
            line["kind"] = json!("settings");
            line["marks"] = json!(["toned"]);
            line["changes"] = json!([{"at": format!("/global/{name}"), "was": 0.0, "now": (i % 70) as f64 / 10.0}]);
        }
        last = line.to_string();
        text += &last;
        text.push('\n');
    }
    std::fs::write(file, text).unwrap();
}

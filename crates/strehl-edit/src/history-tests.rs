//! The checks of the history's record, each with the input that fails it.
//!
//! What a test compares against is worked out without the history: by plain
//! changes to a recipe, or by rendering a small made picture.
use super::*;
use crate::{
    Backdrop, BackdropKey, Crop, DisplayRegionRequest, GroundSpot, Heal, ImageOrigin, KeyArea,
    KeyChoice, LinearImage, RegionAdjustment, RegionShape, SpatialTreatment,
};
use std::sync::atomic::AtomicBool;
use std::time::Instant;

#[path = "history-file-tests.rs"]
mod file_tests;
#[path = "history-layer-tests.rs"]
mod layer_tests;
#[path = "history-mend-tests.rs"]
mod mend_tests;
#[path = "history-merge-tests.rs"]
mod merge_tests;
#[path = "history-spare-tests.rs"]
mod spare_tests;
#[path = "history-window-tests.rs"]
mod window_tests;

type Recipe = DevelopmentRecipe;
/// A change of the settings, as a hand makes it. It does nothing when the thing
/// it changes is not there.
type Turn = Box<dyn Fn(&mut Recipe)>;

struct Photo {
    dir: tempfile::TempDir,
}

impl Photo {
    fn new() -> Self {
        let dir = tempfile::tempdir().unwrap();
        // The same photograph wherever a history is copied to.
        std::fs::write(dir.path().join("made.tiff"), b"a made photograph").unwrap();
        Self { dir }
    }

    fn edits(&self) -> PathBuf {
        self.dir.path().join("made.strehl-edits.json")
    }

    fn begin(&self, settings: &Recipe) -> History {
        History::begin(&self.edits(), settings).unwrap()
    }

    fn open(&self) -> History {
        History::open(&self.edits()).unwrap().unwrap()
    }

    fn text(&self) -> String {
        std::fs::read_to_string(history_path(&self.edits())).unwrap()
    }

    /// This text in the place of the history, and no second copy of what was there.
    fn put(&self, text: &[u8]) {
        std::fs::write(history_path(&self.edits()), text).unwrap();
        let _ = std::fs::remove_file(history_spare_path(&self.edits()));
    }

    /// No history any more, and no second copy.
    fn forget(&self) {
        self.put(b"");
        std::fs::remove_file(history_path(&self.edits())).unwrap();
    }

    /// The same history with another text.
    fn with(&self, text: &[u8]) -> (Self, History) {
        let other = Self::new();
        std::fs::write(history_path(&other.edits()), text).unwrap();
        let history = other.open();
        (other, history)
    }
}

fn me() -> Author {
    Author::person("the person")
}

fn agent() -> Author {
    Author::agent("agent 1")
}

fn turn(change: impl Fn(&mut Recipe) + 'static) -> Turn {
    Box::new(change)
}

fn region(id: &str, shape: RegionShape) -> RegionAdjustment {
    RegionAdjustment {
        id: id.into(),
        name: format!("the {id}"),
        note: String::new(),
        shape,
        feather: 0.2,
        enabled: true,
        adjustments: Default::default(),
        source_range: None,
    }
}

fn ellipse(x: f32, y: f32, r: f32) -> RegionShape {
    RegionShape::Ellipse {
        center: [x, y],
        radius: [r, r],
    }
}

fn heal(x: f32, y: f32) -> Heal {
    Heal {
        center: [x, y],
        radius: [0.01, 0.015],
        source_offset: [0.05, 0.0],
        enabled: true,
    }
}

fn treatment(region: Option<&str>) -> SpatialTreatment {
    SpatialTreatment {
        version: 1,
        target_region: region.map(Into::into),
        parameters: Default::default(),
        amount: 0.7,
        bounds: [[0.0, 0.0], [1.0, 1.0]],
        width: 2,
        height: 2,
        levels: 3,
        log_min: -8.0,
        log_max: 2.0,
        tone_ev: vec![
            -0.1, 0.05, 0.2, 0.2, 0.1, -0.1, 0.3, 0.0, -0.1, 0.2, 0.2, 0.1,
        ],
        color_gain: vec![1.0, 1.1, 1.02, 1.15],
        delivery_ceiling: 2.0,
        centering_ev: 0.0,
    }
}

/// A photograph somebody has worked on: two regions, a cover, a choice of key.
fn worked_on() -> Recipe {
    let mut recipe = Recipe::default();
    recipe.regions.push(region("shell", ellipse(0.5, 0.5, 0.2)));
    let leg = RegionShape::Rectangle {
        min: [0.1, 0.7],
        max: [0.3, 0.9],
    };
    recipe.regions.push(region("leg", leg));
    recipe.heals.push(heal(0.2, 0.2));
    recipe.global.exposure = 0.3;
    recipe.key_areas.push(KeyArea::new("leg", KeyChoice::Keep));
    recipe
}

fn change(id: &str, to: impl Fn(&mut RegionAdjustment) + 'static) -> Turn {
    let id = id.to_owned();
    turn(move |r| {
        if let Some(region) = r.regions.iter_mut().find(|x| x.id == id) {
            to(region);
        }
    })
}

fn move_heal(from: [f32; 2], to: [f32; 2]) -> Turn {
    turn(move |r| {
        if let Some(h) = r.heals.iter_mut().find(|h| h.center == from) {
            h.center = to;
        }
    })
}

/// Twelve steps of twelve kinds, some of which rest on others.
fn twelve() -> Vec<Turn> {
    vec![
        turn(|r| r.global.exposure = -0.4),
        turn(|r| r.regions.push(region("eye", ellipse(0.4, 0.3, 0.05)))),
        change("eye", |r| r.adjustments.shadows = 25.0),
        turn(|r| r.heals.push(heal(0.6, 0.6))),
        turn(|r| r.heals.push(heal(0.7, 0.2))),
        move_heal([0.6, 0.6], [0.61, 0.62]),
        turn(|r| {
            r.crop = Some(Crop {
                min: [0.1, 0.1],
                max: [0.9, 0.9],
                angle_deg: 1.5,
            })
        }),
        turn(|r| {
            (r.relief, r.relief_bare) = (0.4, true);
            r.glints = Some(0.8);
        }),
        turn(|r| {
            r.ground_spots.push(GroundSpot {
                frame: [600, 400],
                origin: [500, 300],
                lit: vec![[0, 0, 4], [1, 0, 4]],
                edge: Vec::new(),
                enabled: true,
            })
        }),
        turn(|r| {
            if r.regions.iter().any(|x| x.id == "eye") {
                r.set_key_choice("eye", Some(KeyChoice::Black));
                r.spatial.push(treatment(Some("eye")));
            }
        }),
        turn(|r| {
            r.remove_region("leg");
        }),
        turn(|r| r.global.exposure += 0.0625),
    ]
}

/// The settings without any history: every turn but one, on the first ones.
fn without(turns: &[Turn], skipped: Option<usize>) -> Recipe {
    let mut recipe = worked_on();
    for (i, turn) in turns.iter().enumerate() {
        if Some(i) != skipped {
            turn(&mut recipe);
        }
    }
    recipe
}

fn made(history: &mut History, by: &Author, turn: &Turn) -> Done {
    let mut settings = history.settings(0).unwrap();
    turn(&mut settings);
    history.step(by, &settings, &Say::default()).unwrap()
}

fn say(name: &str) -> Say {
    Say {
        name: name.into(),
        ..Say::default()
    }
}

fn number(n: u64) -> Take {
    Take {
        number: Some(n),
        ..Take::default()
    }
}

/// Today's undo: whole settings, at most 64, one list for both hands.
struct TodaysList(Vec<Recipe>, Recipe);

impl TodaysList {
    fn step(&mut self, turn: &Turn) {
        self.0.push(self.1.clone());
        if self.0.len() > 64 {
            self.0.remove(0);
        }
        turn(&mut self.1);
    }

    fn undo(&mut self) -> bool {
        self.0.pop().map(|r| self.1 = r).is_some()
    }
}

/// Seventy steps by an agent, one of which goes over the person's slider.
fn seventy() -> Vec<Turn> {
    (0..70)
        .map(|i| match i % 7 {
            0 => turn(move |r| r.global.contrast = (i + 1) as f32 / 2.0),
            1 => turn(move |r| {
                r.regions
                    .push(region(&format!("r{i}"), ellipse(0.3, 0.3, 0.1)))
            }),
            2 => change(&format!("r{}", i - 1), move |r| {
                r.adjustments.shadows = i as f32
            }),
            3 => turn(move |r| r.heals.push(heal(0.1 + i as f32 / 100.0, 0.4))),
            4 => turn(move |r| r.global.shadows = i as f32 / 3.0),
            5 => turn(move |r| (r.relief, r.relief_bare) = (i as f32 / 100.0, true)),
            _ => turn(move |r| r.global.tint = -(i as f32)),
        })
        .collect()
}

/// Step P2's part f in the history: whoever sets Relief sets the one that is measured
/// on the subject alone, and says so each time. Under it an agent may cover a crumb
/// though the person holds a place. Relief from before stays as it was, and there the
/// refusal says the way.
#[test]
fn relief_that_is_set_here_lets_a_cover_act_where_it_lies() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let relief = |to: f32| turn(move |r| r.relief = to);
    made(&mut history, &me(), &relief(0.4));
    made(&mut history, &me(), &relief(0.6));
    let hold = || Some(Place::Shape(ellipse(0.2, 0.2, 0.05)));
    history.hold(&me(), hold(), &[], &say("the head")).unwrap();
    let (first, second) = (history.line(1).unwrap(), history.line(2).unwrap());
    assert_eq!((first.needs, second.needs), (Some(5), Some(5)));
    let said = |l: &Line| l.changes.iter().map(|c| c.at.clone()).collect::<Vec<_>>();
    assert_eq!(said(first), ["/relief", "/relief_bare"]);
    assert_eq!(said(second), ["/relief", "/relief_bare"]);
    // It is said once, of what stands, and in no step's list.
    let told = history.report(0).unwrap().to_string();
    assert!(
        told.contains("relief 0.6, measured on the subject alone"),
        "{told}"
    );
    assert!(!told.contains("relief bare"), "{told}");
    made(
        &mut history,
        &agent(),
        &turn(|r| r.heals.push(heal(0.8, 0.8))),
    );
    let near = turn(|r| r.heals.push(heal(0.2, 0.2)));
    let mut settings = history.settings(0).unwrap();
    near(&mut settings);
    let why = history.step(&agent(), &settings, &say("")).unwrap_err();
    assert!(!format!("{why}").contains("Relief"), "{why}");
    // The step that set it first is taken back: the later one says it by itself.
    let done = history.undo(&me(), &number(1)).unwrap();
    let still: Vec<_> = done.still.iter().map(|s| s.at.as_str()).collect();
    assert_eq!(
        still,
        ["/relief"],
        "and the other word is no news to anybody"
    );
    let now = history.settings(0).unwrap();
    assert_eq!((now.relief, now.relief_bare), (0.6, true));
    // A window that was not shown it yet does not take it away.
    let mut late = now.clone();
    (late.relief_bare, late.global.contrast) = (false, 3.0);
    history.step(&me(), &late, &Say::default()).unwrap();
    assert!(history.settings(0).unwrap().relief_bare);
    made(&mut history, &me(), &relief(0.0));
    let off = history.settings(0).unwrap();
    assert!(!off.relief_bare && !whole_settings(&off).unwrap().to_string().contains("relief"));

    // A history that begins with it says that an older Strehl does not know it.
    let photo = Photo::new();
    let history = photo.begin(&now);
    assert_eq!(history.line(0).unwrap().needs, Some(5));
    assert_eq!(photo.open().settings(0).unwrap(), now);

    // A photograph on which Relief was set before.
    let photo = Photo::new();
    let mut old = worked_on();
    old.relief = 0.4;
    let mut history = photo.begin(&old);
    history.hold(&me(), hold(), &[], &say("")).unwrap();
    made(&mut history, &me(), &turn(|r| r.global.contrast = 4.0));
    assert!(
        !history.settings(0).unwrap().relief_bare,
        "it stays as it was"
    );
    let mut settings = history.settings(0).unwrap();
    settings.heals.push(heal(0.8, 0.8));
    let why = history.step(&agent(), &settings, &say("")).unwrap_err();
    assert!(
        format!("{why}").contains("Once the person sets it anew"),
        "{why}"
    );
    // Where the setting is off Relief set anew is the old one, so that is no way out.
    history.as_before = true;
    let why = history.step(&agent(), &settings, &say("")).unwrap_err();
    assert!(format!("{why}").contains("the person holds"), "{why}");
    assert!(!format!("{why}").contains("sets it anew"), "{why}");
    history.as_before = false;
    made(&mut history, &me(), &relief(0.5));
    let mut settings = history.settings(0).unwrap();
    settings.heals.push(heal(0.8, 0.8));
    history.step(&agent(), &settings, &say("")).unwrap();
    // The word goes with Relief: without it, it makes no difference.
    let mut word = worked_on();
    word.relief_bare = true;
    assert!(same_settings(&word, &worked_on()));
}

/// With the setting of the history off a program that asks gets Relief as it always was.
/// A test runs without the setting.
#[test]
fn with_the_setting_off_relief_is_set_as_before() {
    let photo = Photo::new();
    mend_tests::save(&photo.edits(), &worked_on());
    let by = json!({"kind": "agent", "name": "a"});
    let begin = json!({"call": "begin", "edits": photo.edits(), "by": by});
    let now = history_answer(&begin, false).unwrap();
    let mut settings = now["settings"].clone();
    settings["relief"] = json!(0.4);
    let ask = json!({"call": "step", "edits": photo.edits(), "settings": settings, "by": by,
                     "seen": now["last"], "seen_check": now["check"],
                     "from": now["last"], "from_check": now["check"]});
    history_answer(&ask, false).unwrap();
    let history = photo.open();
    let now = history.settings(0).unwrap();
    assert_eq!((now.relief, now.relief_bare), (0.4, false));
    assert_eq!(history.line(1).unwrap().needs, None);
    assert_eq!(history.line(0).unwrap().needs, Some(1));
}

// 1
#[test]
fn a_persons_undo_takes_their_own_step_from_under_seventy() {
    let own = turn(|r| r.global.exposure = -1.25);
    let mut wanted = worked_on();
    seventy().iter().for_each(|t| t(&mut wanted));

    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &own);
    seventy().iter().for_each(|t| {
        made(&mut history, &agent(), t);
    });
    assert_eq!(history.last(), 71);
    assert_eq!(history.settings(0).unwrap().global.exposure, -1.25);
    let done = history.undo(&me(), &Take::default()).unwrap();
    assert_eq!(done.took, [1]);
    assert_eq!(history.steps_on(0), (2..=71).collect::<Vec<u64>>());
    assert_eq!(history.settings(0).unwrap(), wanted);
    // There is no other step of the person's.
    let none = history.undo(&me(), &Take::default()).unwrap_err();
    assert!(
        format!("{none}").contains("nothing of yours"),
        "{none}, and no agent's step went"
    );

    // Today's list, the same seventy-one steps, one undo and as many as it has.
    let mut list = TodaysList(Vec::new(), worked_on());
    list.step(&own);
    seventy().iter().for_each(|t| list.step(t));
    let mut undos = 0;
    while list.undo() {
        undos += 1;
        assert_ne!(list.1, wanted, "after {undos}");
    }
    assert_eq!((undos, list.1.global.exposure), (64, -1.25));
}

// 2
#[test]
fn an_agents_undo_never_reaches_a_persons_step() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.exposure = -1.25));
    for t in seventy() {
        made(&mut history, &agent(), &t);
    }
    made(&mut history, &me(), &turn(|r| r.global.vibrance = 9.0));
    let mut took = 0;
    for _ in 0..80 {
        match history.undo(&agent(), &Take::default()) {
            Ok(done) => took += done.took.len(),
            Err(why) => assert!(format!("{why}").contains("nothing of yours"), "{why}"),
        }
        let now = history.settings(0).unwrap().global;
        assert_eq!((now.exposure, now.vibrance), (-1.25, 9.0));
    }
    assert_eq!((took, history.steps_on(0)), (70, vec![1, 72]));

    // By number, by hand, and since the beginning.
    let mut wanted = history.settings(0).unwrap();
    for take in [
        number(1),
        Take {
            author: Some("person".into()),
            ..Take::default()
        },
    ] {
        let why = history.undo(&agent(), &take).unwrap_err();
        assert!(format!("{why}").contains("the person's"), "{why}");
    }
    assert_eq!(history.settings(0).unwrap(), wanted);

    // An agent's region under a person's slider.
    let eye = turn(|r| r.regions.push(region("eye", ellipse(0.4, 0.3, 0.05))));
    made(&mut history, &agent(), &eye);
    let under = history.last();
    made(
        &mut history,
        &me(),
        &change("eye", |r| r.adjustments.shadows = 25.0),
    );
    wanted = history.settings(0).unwrap();
    let why = history.undo(&agent(), &Take::default()).unwrap_err();
    assert!(format!("{why}").contains("rests on"), "{why}");
    assert_eq!(history.settings(0).unwrap(), wanted);
    // The same undo without that look: the person's slider is gone.
    let blind = history.standing(0, u64::MAX, &[under]);
    let (left, waits) = history.lay(&blind);
    assert_eq!(waits, [under + 1]);
    assert!(left.recipe().unwrap().regions.iter().all(|r| r.id != "eye"));
    // The person may, and is told that their slider waits.
    let done = history.undo(&me(), &number(under)).unwrap();
    assert_eq!(done.waits, [under + 1]);
    // An undo of the person's is not an agent's to take back.
    let last = history.last();
    assert!(history.undo(&agent(), &number(last)).is_err());

    // Today's list: the agent's one undo takes the person's last step.
    let mut list = TodaysList(Vec::new(), worked_on());
    list.step(&turn(|r| r.global.contrast = 4.0));
    list.step(&turn(|r| r.global.vibrance = 9.0));
    list.undo();
    assert_eq!(list.1.global.vibrance, 0.0);
}

// 3
#[test]
fn an_undo_is_taken_back_to_the_last_bit() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    for t in twelve() {
        made(&mut history, &me(), &t);
    }
    let bytes = |h: &History| {
        serde_json::to_vec(&whole_settings(&h.settings(0).unwrap()).unwrap()).unwrap()
    };
    let before = bytes(&history);
    // By number, for a step in the middle.
    let done = history.undo(&me(), &number(7)).unwrap();
    assert_ne!(bytes(&history), before);
    history.undo(&me(), &number(done.lines[0])).unwrap();
    assert_eq!(bytes(&history), before);
    // Three back and three forward, as the keys do it.
    let mut states = vec![before.clone()];
    for _ in 0..3 {
        history.undo(&me(), &Take::default()).unwrap();
        states.push(bytes(&history));
    }
    for want in states.iter().rev().skip(1) {
        history.redo(&me(), 0).unwrap();
        assert_eq!(&bytes(&history), want);
    }
    assert!(history.redo(&me(), 0).is_err());
    assert_eq!(bytes(&history), before);
    // A step of one's own ends the way forward; another's does not.
    history.undo(&me(), &Take::default()).unwrap();
    made(&mut history, &agent(), &turn(|r| r.global.vibrance = 3.0));
    assert!(history.redo(&agent(), 0).is_err());
    history.redo(&me(), 0).unwrap();
    history.undo(&me(), &Take::default()).unwrap();
    made(&mut history, &me(), &turn(|r| r.global.vibrance = 4.0));
    assert!(history.redo(&me(), 0).is_err());

    // An undo that takes its lines out of the file has nothing to give back.
    let text = photo.text();
    let first: Vec<&str> = text.lines().take(12).collect();
    let (_other, mut dropped) = photo.with(format!("{}\n", first.join("\n")).as_bytes());
    assert_eq!(dropped.last(), 11);
    assert!(dropped.redo(&me(), 0).is_err());
    assert_ne!(bytes(&dropped), before);
}

// 4
#[test]
fn each_of_twelve_steps_goes_as_if_it_had_never_been() {
    let turns = twelve();
    let mut pile_right = Vec::new();
    for k in 0..turns.len() {
        let photo = Photo::new();
        let mut history = photo.begin(&worked_on());
        for (i, t) in turns.iter().enumerate() {
            let by = if i % 3 == 0 { me() } else { agent() };
            made(&mut history, &by, t);
        }
        assert_eq!(history.settings(0).unwrap(), without(&turns, None));
        let wanted = without(&turns, Some(k));
        // The last one is a sum of its own, not a nudge of what was there.
        let wanted = match k {
            0 => Recipe {
                global: without(&turns, None).global,
                ..wanted
            },
            _ => wanted,
        };
        let done = history.undo(&me(), &number(k as u64 + 1)).unwrap();
        assert_eq!(
            history.settings(0).unwrap(),
            wanted,
            "without step {}",
            k + 1
        );
        let waits: &[u64] = match k {
            1 => &[3, 10],
            3 => &[6],
            _ => &[],
        };
        assert_eq!(done.waits, waits, "without step {}", k + 1);

        // A pile keeps what stood after each step. With one step off, what is
        // on top of it still holds it.
        let pile: Vec<Recipe> = (0..=turns.len())
            .map(|n| without(&turns[..n], None))
            .collect();
        let left: Vec<usize> = (1..=turns.len()).filter(|n| *n != k + 1).collect();
        if pile[*left.last().unwrap()] == wanted {
            pile_right.push(k + 1);
        }
    }
    // It is right only for the last, and here for the first, which the last
    // step writes over in any case.
    assert_eq!(pile_right, [1, 12]);
}

// 5
#[test]
fn a_closed_history_opens_as_it_was() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    for t in twelve() {
        made(&mut history, &agent(), &t);
    }
    let file = photo.dir.path().join("mask.bin");
    std::fs::write(&file, b"a mask").unwrap();
    let frozen = history.freeze(&file).unwrap();
    let merge = Other {
        kind: "engine switch".into(),
        what: json!({"haze": "relative-contrast", "price": "not cleared"}),
        marks: vec!["captured".into()],
        files: vec![frozen.clone()],
        ..Other::default()
    };
    history.record(&agent(), &merge, &say("less haze")).unwrap();
    let tried = history.tried(&agent(), &merge, &say("more")).unwrap();
    history
        .undo(
            &agent(),
            &Take {
                why: "the hairs went grey".into(),
                ..number(tried.lines[0])
            },
        )
        .unwrap();
    history.keep(&agent(), "deep", &Say::default()).unwrap();
    let shell = Some(Place::Shape(ellipse(0.5, 0.5, 0.1)));
    history.hold(&me(), shell, &[], &say("the shell")).unwrap();
    history
        .limit(&me(), "toned", None, &Say::default())
        .unwrap();
    history.undo(&me(), &number(4)).unwrap();

    std::fs::remove_file(&file).unwrap();
    let again = photo.open();
    assert_eq!(again.lines(), history.lines());
    assert_eq!(again.settings(0).unwrap(), history.settings(0).unwrap());
    assert_eq!(again.offered(0).unwrap(), history.offered(0).unwrap());
    assert_eq!(again.version("deep").unwrap(), without(&twelve(), None));
    assert_eq!(again.report(0).unwrap(), history.report(0).unwrap());
    let copy = again.thawed(&frozen).unwrap();
    assert_eq!(std::fs::read(&copy).unwrap(), b"a mask");
    assert_eq!((again.read_only(), again.torn), (None, 0));

    // Nothing written: nothing there.
    assert!(History::open(&Photo::new().edits()).unwrap().is_none());
    // One line gone, one value changed: said, and the file is its person's.
    let text = photo.text();
    let gone: Vec<&str> = text
        .lines()
        .enumerate()
        .filter(|(i, _)| *i != 5)
        .map(|(_, l)| l)
        .collect();
    let changed = text.replacen("\"now\":-0.4", "\"now\":-0.5", 1);
    assert_ne!(changed, text);
    for (text, lines, said) in [
        (gone.join("\n") + "\n", 19, "line 5 is gone"),
        (changed, 20, "line 1: changed by hand"),
    ] {
        let (other, mut hurt) = photo.with(text.as_bytes());
        assert_eq!((hurt.read_only(), hurt.lines().len()), (None, lines));
        assert!(hurt.noticed()[0].starts_with(said), "{:?}", hurt.noticed());
        hurt.undo(&me(), &number(2)).unwrap();
        assert!(
            other.text().starts_with(&text),
            "nothing is written over it"
        );
        assert_eq!(other.open().noticed(), hurt.noticed(), "nor forgotten");
    }
    // A frozen file that is not what it was.
    std::fs::write(copy, b"a mast").unwrap();
    assert!(again.thawed(&frozen).is_err());
}

// 6
#[test]
fn a_held_place_keeps_agents_out() {
    let place = RegionShape::Rectangle {
        min: [0.4, 0.4],
        max: [0.6, 0.6],
    };
    // It crosses the place's upper right corner and no more.
    let stroke = RegionShape::Stroke {
        points: vec![[0.57, 0.367], [0.65, 0.447]],
        radius: [0.004, 0.004],
    };
    let beside = RegionShape::Stroke {
        points: vec![[0.59, 0.34], [0.68, 0.43]],
        radius: [0.004, 0.004],
    };
    assert!(stroke.contains([0.5995, 0.4005]) && place.contains([0.5995, 0.4005]));
    let lit = |id: &str, shape: &RegionShape| {
        let mut region = region(id, shape.clone());
        region.adjustments.exposure = 0.5;
        turn(move |r| r.regions.push(region.clone()))
    };
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let over = made(&mut history, &agent(), &lit("before", &place)).lines[0];
    let layer = |place: &RegionShape| Other {
        kind: "rule".into(),
        reaches: Some(Place::Shape(place.clone())),
        marks: vec!["drawn".into()],
        ..Other::default()
    };
    let laid = history
        .record(&agent(), &layer(&stroke), &Say::default())
        .unwrap()
        .lines[0];
    let held = history
        .hold(&me(), Some(Place::Shape(place)), &[], &say("the pits"))
        .unwrap();
    let wanted = history.settings(0).unwrap();
    let steps = history.steps_on(0);

    let refused = |history: &mut History, by: &Author, turn: &Turn| {
        let mut settings = history.settings(0).unwrap();
        turn(&mut settings);
        let lines = history.last();
        let why = history.step(by, &settings, &Say::default()).unwrap_err();
        assert!(format!("{why}").contains("the person holds"), "{why}");
        assert_eq!(history.settings(0).unwrap(), wanted);
        assert_eq!(
            (history.steps_on(0), history.last()),
            (steps.clone(), lines + 1)
        );
        let line = history.lines().last().unwrap();
        assert!(line.act == "try" && line.refused == format!("{why}"));
    };
    refused(&mut history, &agent(), &lit("corner", &stroke));
    refused(&mut history, &agent(), &turn(|r| r.global.exposure = 1.0));
    refused(
        &mut history,
        &agent(),
        &turn(|r| r.heals.push(heal(0.5, 0.5))),
    );
    refused(
        &mut history,
        &agent(),
        &change("shell", |r| r.adjustments.shadows = 9.0),
    );
    // Taking back a step that lies in it moves it too.
    assert!(history.undo(&agent(), &number(over)).is_err());
    assert_eq!(history.settings(0).unwrap(), wanted);
    // So does a layer over it, on or off; the settings do not show one.
    let why = history.undo(&agent(), &number(laid)).unwrap_err();
    assert!(format!("{why}").contains("the person holds"), "{why}");
    assert!(
        history
            .record(&agent(), &layer(&stroke), &Say::default())
            .is_err()
    );
    history.let_go(&agent(), &Say::default()).unwrap_err();
    assert!(
        history
            .undo(&agent(), &number(held.lines[0]))
            .unwrap_err()
            .to_string()
            .contains("only they let go")
    );

    // Beside it, its frame, and the person's own hand.
    made(&mut history, &agent(), &lit("beside", &beside));
    history
        .record(&agent(), &layer(&beside), &Say::default())
        .unwrap();
    let frame = turn(|r| {
        r.crop = Some(Crop {
            min: [0.25, 0.25],
            max: [0.75, 0.75],
            angle_deg: 0.0,
        })
    });
    made(&mut history, &agent(), &frame);
    made(&mut history, &me(), &lit("mine", &stroke));
    // Let go: the same stroke by the agent.
    history.let_go(&me(), &Say::default()).unwrap();
    made(&mut history, &agent(), &lit("corner", &stroke));
}

fn random(seed: &mut u64) -> f32 {
    *seed = seed
        .wrapping_mul(0x5851_f42d_4c95_7f2d)
        .wrapping_add(0x1405_7b7e_f767_814f);
    ((*seed >> 33) as f64 / (1u64 << 31) as f64) as f32
}

fn any_shape(seed: &mut u64) -> RegionShape {
    let mut r = |a: f32, b: f32| a + (b - a) * random(seed);
    let at = [r(0.05, 0.95), r(0.05, 0.95)];
    let near = |v: f32| v.clamp(0.0, 1.0);
    match (r(0.0, 4.0) as u32).min(3) {
        0 => RegionShape::Ellipse {
            center: at,
            radius: [r(0.002, 0.15), r(0.002, 0.15)],
        },
        1 => RegionShape::Rectangle {
            min: at.map(|v| near(v - 0.04)),
            max: at.map(|v| near(v + 0.03)),
        },
        2 => RegionShape::Polygon {
            points: (0..5)
                .map(|i| {
                    let a = i as f32 * 2.5;
                    let far = r(0.03, 0.12);
                    [near(at[0] + far * a.cos()), near(at[1] + far * a.sin())]
                })
                .collect(),
        },
        _ => RegionShape::Stroke {
            points: (0..4)
                .map(|_| [near(at[0] + r(-0.1, 0.1)), near(at[1] + r(-0.1, 0.1))])
                .collect(),
            radius: [r(0.001, 0.01), r(0.001, 0.02)],
        },
    }
}

/// Every pixel that differs lies in the reach that is claimed. The pictures are
/// rendered by the desktop's own path, on a frame that is not square.
#[test]
fn no_pixel_moves_outside_the_reach() {
    const SIZE: [u32; 2] = [951, 634];
    let mut seed = 7;
    let pixels = (0..SIZE[0] * SIZE[1] * 3)
        // A glint in every seventh sample, so that Glints has work everywhere.
        .map(|i| {
            let glint = if i % 7 == 0 { 30.0 } else { 1.0 };
            glint * (0.02 + random(&mut seed) * random(&mut seed) * 0.9)
        })
        .collect();
    let picture = LinearImage {
        width: SIZE[0],
        height: SIZE[1],
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    };
    let render = |recipe: &Recipe| {
        let all = DisplayRegionRequest {
            min: [0, 0],
            max: SIZE,
            stride: 1,
        };
        let never = AtomicBool::new(false);
        let shown = picture.render_display_region(recipe, all, &never).unwrap();
        shown.rgba_linear
    };
    let (mut parts, mut moved, mut tightest) = (0, 0, 0usize);
    for round in 0..44 {
        let mut before = worked_on();
        before.regions.push(region("any", any_shape(&mut seed)));
        before.regions[2].adjustments.exposure = 1.0;
        before.regions[0].adjustments.contrast = 20.0;
        if round % 3 == 0 {
            before.glints = Some(0.3);
        }
        if round % 4 == 0 {
            before.backdrop = Some(Backdrop {
                threshold: if round % 8 == 0 { 0.05 } else { 4.0 },
                softness: 0.5,
                key: if round % 8 == 0 {
                    BackdropKey::Dark
                } else {
                    BackdropKey::Ground
                },
                enabled: true,
                pedestal: 0.0,
            });
        }
        if round % 11 > 8 {
            // Two of each that overlap, for their order.
            before.regions[2].shape = ellipse(0.55, 0.5, 0.12);
            before.heals.push(heal(0.205, 0.2));
            before.heals[1].source_offset = [0.1, 0.1];
            before.spatial = vec![treatment(Some("shell")), treatment(Some("any"))];
            before.spatial[1].tone_ev.reverse();
        }
        let mut after = before.clone();
        match round % 11 {
            9 => after.heals.reverse(),
            10 => after.spatial.reverse(),
            0 => after.regions[2].shape = any_shape(&mut seed),
            1 => after.regions[2].adjustments.temperature = 40.0,
            2 => after.regions[2].enabled = false,
            3 => after.heals.push(heal(0.55, 0.1 + 0.8 * random(&mut seed))),
            4 => after.heals[0].center = [0.8 * random(&mut seed), 0.9],
            5 => after.regions[2].feather = 0.9,
            6 => after.layers_order = vec!["any".into(), "shell".into(), "leg".into()],
            7 => after.spatial.push(treatment(Some("any"))),
            _ => after.heals.clear(),
        }
        let Reach::Part(cells) = reach(&before, &after) else {
            panic!("round {round} reaches one part");
        };
        parts += 1;
        let so_far = moved;
        let (old, new) = (render(&before), render(&after));
        let mut hit = std::collections::HashSet::new();
        for (i, (a, b)) in old.chunks(4).zip(new.chunks(4)).enumerate() {
            if a != b {
                moved += 1;
                // A pixel is where its centre is, as for the renderer.
                let (x, y) = (i % SIZE[0] as usize, i / SIZE[0] as usize);
                let cell = [(x, SIZE[0]), (y, SIZE[1])]
                    .map(|(v, n)| (2 * v + 1) * GRID / (2 * n as usize));
                hit.insert(cell);
                let one = Place::Cells(vec![[cell[1] as u16, cell[0] as u16, cell[0] as u16 + 1]]);
                assert!(
                    Reach::Part(cells.clone()).touches(&one.cells()),
                    "round {round}: pixel {x}, {y} moved outside the reach: {:?} {:?}",
                    before.regions[2],
                    after.regions[2]
                );
            }
        }
        tightest = tightest.max(hit.len());
        assert!(
            round % 11 < 9 || moved > so_far,
            "round {round}: an order is light"
        );
    }
    assert_eq!(parts, 44);
    // The test has something to look at.
    assert!(moved > 20_000 && tightest > 1_000, "{moved} {tightest}");
    println!("{moved} pixels moved over {parts} changes, none outside the reach");
}

/// Two shapes that share a point always touch, and shapes a few cells apart do
/// not.
#[test]
fn places_touch_when_they_share_a_point_and_not_from_afar() {
    let mut seed = 11;
    let (mut sharing, mut apart) = (0, 0);
    for _ in 0..400 {
        let (a, b) = (any_shape(&mut seed), any_shape(&mut seed));
        let (ca, cb) = (
            Place::Shape(a.clone()).cells(),
            Place::Shape(b.clone()).cells(),
        );
        let touch = Reach::Part(ca).touches(&cb);
        let (lo, hi) = a.bounds();
        let shares = (0..4000).any(|_| {
            let p = [0, 1].map(|i| lo[i] + (hi[i] - lo[i]) * random(&mut seed));
            a.contains(p) && b.contains(p)
        });
        if shares {
            sharing += 1;
            assert!(touch, "{a:?} {b:?}");
        }
        let (blo, bhi) = b.bounds();
        let far = 3.0 / GRID as f32;
        if (0..2).any(|i| blo[i] > hi[i] + far || lo[i] > bhi[i] + far) {
            apart += 1;
            assert!(!touch, "{a:?} {b:?}");
        }
    }
    assert!(sharing > 15 && apart > 100, "{sharing} {apart}");
}

// 7
#[test]
fn a_held_step_stays_where_it_is() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let mine = |v: f32| turn(move |r| r.global.exposure = v);
    let step = made(&mut history, &agent(), &mine(-0.8)).lines[0];
    let hold = history
        .hold(&me(), None, &[step], &Say::default())
        .unwrap()
        .lines[0];
    let mut over = history.settings(0).unwrap();
    over.global.exposure = -0.2;
    for held in [true, false] {
        // Taken back, and written over.
        let undone = history.undo(&agent(), &number(step));
        assert_eq!(undone.is_err(), held);
        if let Ok(done) = undone {
            history.undo(&agent(), &number(done.lines[0])).unwrap();
        }
        let written = history.step(&agent(), &over, &Say::default());
        assert_eq!(written.is_err(), held);
        if held {
            let why = format!("{}", written.unwrap_err());
            assert!(why.contains(&format!("Step {step} is held")), "{why}");
            assert_eq!(history.settings(0).unwrap().global.exposure, -0.8);
            // Another slider is free, and so is the person's hand.
            made(&mut history, &agent(), &turn(|r| r.global.contrast = 5.0));
            assert!(history.undo(&agent(), &number(hold)).is_err());
            history.undo(&me(), &number(hold)).unwrap();
        }
    }
}

// 8
#[test]
fn a_limit_keeps_an_agents_steps_from_what_is_offered() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let cover = turn(|r| r.heals.push(heal(0.6, 0.3)));
    made(&mut history, &agent(), &cover);
    made(&mut history, &me(), &turn(|r| r.heals.push(heal(0.7, 0.3))));
    made(&mut history, &agent(), &turn(|r| r.global.contrast = 12.0));
    let layer = Other {
        kind: "rule".into(),
        ..Other::default()
    };
    history.record(&agent(), &layer, &Say::default()).unwrap();
    let shown = history.settings(0).unwrap();
    // Without a limit everything is offered.
    assert_eq!(history.offered(0).unwrap(), (shown.clone(), vec![]));

    let limit = history
        .limit(&me(), "toned", None, &Say::default())
        .unwrap();
    let (offered, beyond) = history.offered(0).unwrap();
    assert_eq!(
        beyond,
        [1, 4],
        "a cover is drawn; the layer is not declared"
    );
    assert_eq!(offered.heals, [heal(0.2, 0.2), heal(0.7, 0.3)]);
    assert_eq!(offered.global.contrast, 12.0);
    assert_eq!(history.settings(0).unwrap(), shown, "it still shows");
    let why = history
        .undo(&agent(), &number(limit.lines[0]))
        .unwrap_err()
        .to_string();
    assert!(why.contains("Only a person lifts a limit"), "{why}");
    history.undo(&me(), &number(limit.lines[0])).unwrap();
    assert_eq!(history.offered(0).unwrap().0, shown);

    // In one place only: the cover lies outside it, the layer everywhere.
    let place = Some(Place::Shape(ellipse(0.2, 0.8, 0.05)));
    history
        .limit(&me(), "toned", place, &Say::default())
        .unwrap();
    assert_eq!(history.offered(0).unwrap().1, [4]);
    // The mark is worked out from the settings, whatever is said.
    let marks: Vec<&[String]> = history.lines()[1..5].iter().map(|l| &l.marks[..]).collect();
    assert_eq!(marks, [["drawn"], ["drawn"], ["toned"], ["not declared"]]);
    assert!(
        history
            .limit(&me(), "pretty", None, &Say::default())
            .is_err()
    );
}

// 9
#[test]
fn a_kept_version_stays_what_it_was() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    twelve().iter().for_each(|t| {
        made(&mut history, &me(), t);
    });
    history.undo(&me(), &number(5)).unwrap();
    let kept = history.settings(0).unwrap();
    history.keep(&agent(), "deep", &Say::default()).unwrap();
    assert_eq!(history.lines().last().unwrap().pins, [[1, 4], [6, 12]]);
    for t in seventy() {
        made(&mut history, &agent(), &t);
    }
    history.undo(&me(), &number(1)).unwrap();
    history.undo(&me(), &number(8)).unwrap();
    assert_eq!(history.version("deep").unwrap(), kept);
    // A version that names the photograph as it stands is another picture.
    assert_ne!(history.settings(0).unwrap(), kept);

    for name in ["deep", "theirs", "12", " "] {
        assert!(
            history.keep(&me(), name, &Say::default()).is_err(),
            "{name}"
        );
    }
    // Begun again from: its own steps, and the photograph stands.
    let stands = history.settings(0).unwrap();
    let (on, _) = history.branch(&agent(), "deep").unwrap();
    assert_eq!(history.settings(on).unwrap(), kept);
    let mut other = kept.clone();
    other.global.tint = 30.0;
    let there = Say {
        on,
        ..Say::default()
    };
    history.step(&agent(), &other, &there).unwrap();
    assert_eq!(history.settings(on).unwrap(), other);
    let back = Take {
        on,
        ..Take::default()
    };
    history.undo(&agent(), &back).unwrap();
    assert_eq!(history.settings(on).unwrap(), kept);
    assert_eq!(history.settings(0).unwrap(), stands);
    // Everything after a version goes at once, and only that.
    let since = Take {
        author: Some("agent".into()),
        since: Some("deep".into()),
        ..Take::default()
    };
    assert_eq!(history.undo(&me(), &since).unwrap().took.len(), 70);
}

// 10
#[test]
fn two_hands_at_once_lose_nothing() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let hands: Vec<_> = [agent(), me()]
        .into_iter()
        .map(|by| {
            let edits = photo.edits();
            std::thread::spawn(move || {
                let mut history = History::open(&edits).unwrap().unwrap();
                for i in 1..=100 {
                    let mut settings = history.settings(0).unwrap();
                    let slider = match by.kind {
                        Hand::Agent => &mut settings.global.shadows,
                        _ => &mut settings.global.contrast,
                    };
                    *slider = i as f32 / 2.0;
                    let seen = Say {
                        seen: Some(history.last()),
                        seen_check: history.check(history.last()).unwrap().into(),
                        ..Say::default()
                    };
                    history.step(&by, &settings, &seen).unwrap();
                }
            })
        })
        .collect();
    hands.into_iter().for_each(|h| h.join().unwrap());
    let mut history = photo.open();
    assert_eq!((history.read_only(), history.last()), (None, 200));
    let global = history.settings(0).unwrap().global;
    assert_eq!((global.shadows, global.contrast), (50.0, 50.0));

    // Without the lock and the reading, both write line 201.
    let (_one, mut a) = photo.with(photo.text().as_bytes());
    let (_two, mut b) = photo.with(photo.text().as_bytes());
    made(&mut a, &me(), &turn(|r| r.global.tint = 1.0));
    made(&mut b, &agent(), &turn(|r| r.global.tint = 2.0));
    let line = |h: &History| serde_json::to_string(h.lines().last().unwrap()).unwrap();
    let both = format!("{}{}\n{}\n", photo.text(), line(&a), line(&b));
    let (_three, clash) = photo.with(both.as_bytes());
    assert!(clash.read_only().unwrap().contains("two lines"));

    // An agent that looked before the person's step on the same slider.
    let looked = history.last();
    let check = history.check(looked).unwrap().to_owned();
    let mut settings = history.settings(0).unwrap();
    settings.global.exposure = 0.75;
    made(&mut history, &me(), &turn(|r| r.global.exposure = -2.0));
    let seen = Say {
        seen: Some(looked),
        seen_check: check,
        ..Say::default()
    };
    let done = history.step(&agent(), &settings, &seen).unwrap();
    assert!(done.aside.unwrap().contains("changed the same thing"));
    assert_eq!(done.unseen, [looked + 1]);
    assert_eq!(history.settings(0).unwrap().global.exposure, -2.0);
    // Having seen it, it acts.
    let done = history.step(&agent(), &settings, &Say::default()).unwrap();
    assert_eq!(done.aside, None);
    assert_eq!(history.settings(0).unwrap().global.exposure, 0.75);
    // Two agents who have not said who they are get two numbers.
    for name in ["agent 2", "agent 3"] {
        let mut settings = history.settings(0).unwrap();
        settings.global.tint += 1.0;
        let done = history.step(&Author::agent(""), &settings, &Say::default());
        assert_eq!(done.unwrap().author, name);
    }
}

/// The threads that asked for a file and had to wait, in the order they asked, and when.
static ASKED: std::sync::Mutex<Vec<(PathBuf, u32, Instant)>> = std::sync::Mutex::new(Vec::new());

/// Said by a thread that is about to wait for the file.
pub(super) fn asks(path: &Path) {
    #[cfg(windows)]
    let thread = unsafe { windows_sys::Win32::System::Threading::GetCurrentThreadId() };
    #[cfg(not(windows))]
    let thread = 0;
    let mut asked = ASKED.lock().unwrap();
    asked.push((path.to_owned(), thread, Instant::now()));
}

/// Until so many have asked for the file and the last of them stands in the system's row.
/// Not for ever: a lock that only asks again and again never stands there. Whoever has the
/// file shows meanwhile that it goes on, or those who wait would give up.
fn stands_in_the_row(held: &File, path: &Path, many: usize) -> bool {
    let end = Instant::now() + 3 * STUCK;
    while Instant::now() < end {
        held.set_modified(SystemTime::now()).unwrap();
        let asked = ASKED.lock().unwrap();
        let last = asked.iter().filter(|(file, ..)| file == path).nth(many - 1);
        if last.is_some_and(|&(_, thread, _)| waits_for_the_system(thread)) {
            return true;
        }
        drop(asked);
        std::thread::sleep(Duration::from_millis(5));
    }
    false
}

/// Whether Windows has a request of this thread that it has not answered yet.
#[cfg(windows)]
fn waits_for_the_system(thread: u32) -> bool {
    use windows_sys::Win32::Foundation::CloseHandle;
    use windows_sys::Win32::System::Threading as threads;
    let mut waits = 0;
    // SAFETY: the handle is asked for here and closed here; the answer is a local number.
    unsafe {
        let thread = threads::OpenThread(threads::THREAD_QUERY_INFORMATION, 0, thread);
        assert!(!thread.is_null(), "the thread that waits is gone");
        let known = threads::GetThreadIOPendingFlag(thread, &mut waits);
        CloseHandle(thread);
        known != 0 && waits != 0
    }
}

/// Elsewhere nobody tells: time enough to get there.
#[cfg(not(windows))]
fn waits_for_the_system(_: u32) -> bool {
    std::thread::sleep(Duration::from_millis(400));
    true
}

/// Whoever asked first writes first, so nobody is kept out by another who never stops: that
/// one comes behind those who wait. Five hands ask one after the other while somebody has
/// the file; the next begins when the one before is seen to wait, however slow the disk is.
///
/// Windows says that somebody waits a moment before he stands in the row, under a millisecond.
/// Whoever is held up just there is overtaken, about once in some hundred thousand runs. So
/// when it fails it says what happened and when: is less than a millisecond between two who
/// asked, it was that. Is it more, the row does not keep its order.
#[test]
fn hands_that_write_at_once_take_turns() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let mut held = OpenOptions::new();
    let held = held.read(true).write(true);
    let held = held.open(history_path(&photo.edits())).unwrap();
    let mut hands: Vec<_> = (0..5).map(|_| photo.open()).collect();
    held.lock().unwrap();
    let (path, mut stood) = (history_path(&photo.edits()), true);
    let (start, times) = (Instant::now(), std::sync::Mutex::new(Vec::new()));
    let now = |what: String| times.lock().unwrap().push((Instant::now(), what));
    std::thread::scope(|all| {
        for (hand, history) in hands.iter_mut().enumerate() {
            let now = &now;
            all.spawn(move || {
                now(format!("hand {hand} begins"));
                let mut settings = history.settings(0).unwrap();
                let global = &mut settings.global;
                let sliders = [
                    &mut global.shadows,
                    &mut global.contrast,
                    &mut global.whites,
                    &mut global.blacks,
                    &mut global.tint,
                ];
                *sliders.into_iter().nth(hand).unwrap() += 1.5;
                let seen = Say {
                    seen: Some(history.last()),
                    seen_check: history.check(history.last()).unwrap().into(),
                    ..Say::default()
                };
                let by = Author::agent(&format!("hand {hand}"));
                history.step(&by, &settings, &seen).unwrap();
                now(format!("hand {hand} has written"));
            });
            stood = stood && stands_in_the_row(&held, &path, hand + 1);
            now(format!("hand {hand} is seen to wait: {stood}"));
        }
        now("the file is let go".into());
        held.unlock().unwrap();
    });
    let mut times = times.into_inner().unwrap();
    let all = ASKED.lock().unwrap().clone();
    let mine = all.into_iter().filter(|(file, ..)| *file == path);
    times.extend(
        mine.zip(1..)
            .map(|((_, _, at), n)| (at, format!("number {n} asks"))),
    );
    times.sort();
    let told: Vec<String> = times
        .iter()
        .map(|(at, what)| format!("{:9.3} ms: {what}", (*at - start).as_secs_f64() * 1e3))
        .collect();
    let told = told.join("\n");
    let now = photo.open();
    let wrote: Vec<_> = now.lines()[1..].iter().map(|l| l.by.name.clone()).collect();
    let asked = ["hand 0", "hand 1", "hand 2", "hand 3", "hand 4"];
    assert_eq!(
        wrote, asked,
        "written on the left, asked on the right\n{told}"
    );
    assert!(
        stood,
        "who waits does not stand in the system's row\n{told}"
    );
}

/// Those who only read take their turn too: a writer is not kept out by many readers. Each
/// step is written; when they shared the file and asked no turn, one was refused.
#[test]
fn readers_who_never_stop_keep_no_writer_out() {
    use std::sync::Arc;
    use std::sync::atomic::{AtomicBool, Ordering::SeqCst};
    let photo = Photo::new();
    file_tests::every_word(&photo).saved().unwrap();
    let over = Arc::new(AtomicBool::new(false));
    let readers: Vec<_> = (0..8)
        .map(|_| {
            let (edits, over) = (photo.edits(), over.clone());
            std::thread::spawn(move || {
                while !over.load(SeqCst) {
                    History::open(&edits).unwrap().unwrap();
                }
            })
        })
        .collect();
    let mut history = photo.open();
    for i in 1..=30 {
        let mut settings = history.settings(0).unwrap();
        settings.global.tint = i as f32;
        history.step(&me(), &settings, &Say::default()).unwrap();
    }
    over.store(true, SeqCst);
    readers.into_iter().for_each(|r| r.join().unwrap());
}

/// Who comes to read while a writer waits for another reader comes after that writer.
#[test]
fn a_reader_does_not_go_before_a_writer_who_waits() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let path = history_path(&photo.edits());
    let open = || OpenOptions::new().read(true).write(true).open(&path);
    let reads = open().unwrap();
    locked_to_read(&reads, &path).unwrap();
    let came = std::sync::Mutex::new(Vec::new());
    std::thread::scope(|all| {
        all.spawn(|| {
            let writes = open().unwrap();
            locked(&writes, &path).unwrap();
            came.lock().unwrap().push("the writer");
        });
        std::thread::sleep(Duration::from_millis(400));
        all.spawn(|| {
            photo.open();
            came.lock().unwrap().push("the reader");
        });
        std::thread::sleep(Duration::from_millis(400));
        drop(reads);
    });
    assert_eq!(*came.lock().unwrap(), ["the writer", "the reader"]);
}

/// While one reads, whoever only looks into the file can, and nobody writes.
#[test]
fn who_reads_keeps_nobody_out_who_only_looks() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let path = history_path(&photo.edits());
    let reads = File::open(&path).unwrap();
    locked_to_read(&reads, &path).unwrap();
    assert_eq!(std::fs::read(&path).unwrap(), photo.text().into_bytes());
    let other = OpenOptions::new().read(true).write(true).open(&path);
    let other = other.unwrap();
    assert!(matches!(other.try_lock(), Err(TryLockError::WouldBlock)));
    other.try_lock_shared().unwrap();
    other.unlock().unwrap();
    drop(reads);
    other.try_lock().unwrap();
}

/// One that has the file and writes nothing is stuck: whoever waits is told so, and nothing is
/// written. One that is only slow is waited for. And whoever gave up is in nobody's way.
#[test]
fn who_waits_is_refused_by_a_stuck_hand_and_not_by_a_slow_one() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let path = history_path(&photo.edits());
    let open = || {
        let mut file = OpenOptions::new();
        file.read(true).write(true).open(&path).unwrap()
    };
    let wait = |long: u64| locked_unless_stuck(&open(), &path, Duration::from_secs(long));
    let was = photo.text();

    let stuck = open();
    stuck.lock().unwrap();
    let refused = wait(1).unwrap_err().to_string();
    assert!(
        refused.contains("for 1 seconds. Nothing was written; try again"),
        "{refused}"
    );
    drop(stuck);
    wait(20).unwrap();
    assert_eq!(photo.text(), was);

    let mut slow = open();
    slow.lock().unwrap();
    let (tell, told) = std::sync::mpsc::channel();
    let slowly = std::thread::spawn(move || {
        slow.seek(SeekFrom::End(0)).unwrap();
        // A busy disk may take a second for one write.
        for _ in 0..60 {
            std::thread::sleep(Duration::from_millis(100));
            slow.write_all(b"\n").unwrap();
        }
        tell.send(()).unwrap();
        drop(slow);
    });
    wait(4).unwrap();
    told.try_recv().unwrap();
    slowly.join().unwrap();
}

// 11
#[test]
fn a_torn_line_costs_itself_and_a_strange_one_closes_the_book() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    twelve().iter().for_each(|t| {
        made(&mut history, &me(), t);
    });
    let whole = photo.text();
    let lines: Vec<&str> = whole.lines().collect();
    let last = lines[12];
    let upto = whole.len() - last.len() - 1;
    let eleven = without(&twelve()[..11], None);
    for cut in [1, 5, last.len() / 2, last.len() - 1] {
        for tail in ["", "\0\0\0\0"] {
            let torn = format!("{}{tail}", &whole[..upto + cut]);
            let (other, mut history) = photo.with(torn.as_bytes());
            assert_eq!((history.last(), history.torn), (11, 1), "cut at {cut}");
            assert_eq!(history.settings(0).unwrap(), eleven);
            made(&mut history, &me(), &twelve()[11]);
            let again = other.open();
            assert_eq!((again.read_only(), again.last()), (None, 12));
            assert_eq!(again.settings(0).unwrap(), without(&twelve(), None));
            assert!(other.text().starts_with(&torn), "only added to");
        }
    }
    // Only the line's end is missing: the line is whole.
    let (_o, history) = photo.with(whole.trim_end().as_bytes());
    assert_eq!((history.last(), history.torn), (12, 0));
    // The same file, whole.
    let (_o, history) = photo.with(whole.as_bytes());
    assert_eq!((history.last(), history.read_only()), (12, None));

    // From a later build: a word, a need, another form of line, another file.
    let next = last.replacen("\"n\":12", "\"n\":13", 1);
    for strange in [
        format!(
            "{whole}{}\n",
            next.replace("\"do\":\"step\"", "\"do\":\"weave\"")
        ),
        format!(
            "{whole}{}\n",
            next.replace(
                "\"do\"",
                &format!("\"needs\":{},\"do\"", HISTORY_FORMAT + 1)
            )
        ),
        format!("{whole}{{\"n\":13,\"hand\":\"person\"}}\n"),
        format!("{whole}half of something else"),
        "a file of another kind\n".into(),
    ] {
        let (other, mut history) = photo.with(strange.as_bytes());
        assert!(
            history.read_only().is_some(),
            "{}",
            &strange[strange.len() - 60..]
        );
        assert!(history.keep(&me(), "x", &Say::default()).is_err());
        assert!(history.step(&me(), &worked_on(), &Say::default()).is_err());
        assert_eq!(other.text(), strange);
    }
}

// 12
#[test]
fn what_an_older_strehl_changed_is_found() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.contrast = 3.0));
    made(
        &mut history,
        &agent(),
        &turn(|r| r.heals.push(heal(0.6, 0.3))),
    );
    let file = photo.text();
    let saved = history.settings(0).unwrap();
    // An older Strehl reads the settings file alone, which holds nothing new,
    // changes it and saves it. (Its own reader, in this build.)
    std::fs::write(photo.edits(), serde_json::to_vec_pretty(&saved).unwrap()).unwrap();
    history.saved().unwrap();
    let file = file + photo.text().lines().last().unwrap() + "\n";
    let mut older: Recipe = serde_json::from_slice(&std::fs::read(photo.edits()).unwrap()).unwrap();
    let areas = crate::KeyAreasFile::of(&saved);
    std::fs::write(
        crate::key_areas_path(&photo.edits()),
        serde_json::to_vec(&areas).unwrap(),
    )
    .unwrap();
    older.global.exposure = -0.7;
    older.heals.remove(0);
    std::fs::write(photo.edits(), serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    assert_eq!(photo.text(), file, "the older Strehl left it alone");

    let on_disk = read_settings(&photo.edits()).unwrap().unwrap();
    let found = history.found(&on_disk).unwrap();
    assert_eq!(found, Some(4));
    older.key_areas = saved.key_areas.clone();
    assert_eq!(history.settings(0).unwrap(), older);
    assert!(photo.text().starts_with(&file));
    let line = history.lines().last().unwrap();
    assert_eq!((line.by.kind, line.changes.len()), (Hand::Program, 2));
    // Found once, and it is the person's: no agent takes it back.
    assert_eq!(history.found(&on_disk).unwrap(), None);
    assert!(history.undo(&agent(), &number(4)).is_err());
    history.undo(&me(), &Take::default()).unwrap();
    assert_eq!(history.settings(0).unwrap(), saved);
    // A file that nobody touched since is only behind, and that is no change.
    assert_eq!(history.found(&on_disk).unwrap(), None);
    assert_eq!(history.settings(0).unwrap(), saved);

    // Settings that never held an agent's step are found once, not at each look,
    // and what comes next is measured from them.
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &agent(), &turn(|r| r.global.shadows = 20.0));
    let disk = |contrast: f32| {
        let mut on_disk = worked_on();
        on_disk.global.contrast = contrast;
        on_disk
    };
    for (contrast, found) in [(10.0, 2), (12.0, 3), (10.0, 4)] {
        assert_eq!(history.found(&disk(contrast)).unwrap(), Some(found));
        for _ in 0..3 {
            assert_eq!(history.found(&disk(contrast)).unwrap(), None);
        }
        let line = history.lines().last().unwrap();
        assert_eq!(line.changes.len(), 1, "{:?}", line.changes);
        let global = history.settings(0).unwrap().global;
        assert_eq!((global.contrast, global.shadows), (contrast, 20.0));
    }

    // Inside the settings the history would cost the photograph its settings.
    let mut inside: Value = serde_json::to_value(&saved).unwrap();
    inside["history"] = json!([]);
    assert!(serde_json::from_value::<Recipe>(inside).is_err());
}

// 13, as far as a program can say it
#[test]
fn the_report_names_what_was_tried_and_why_it_went() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let tries = [
        ("sharper", "halos round the hairs"),
        ("warmer", "the green went brown"),
        ("deeper", "the pits closed"),
    ];
    for (name, why) in tries {
        let what = Other {
            kind: "settings".into(),
            what: json!({"contrast": 20}),
            marks: vec!["toned".into()],
            ..Other::default()
        };
        let done = history.tried(&agent(), &what, &say(name)).unwrap();
        let drop = Take {
            why: why.into(),
            ..number(done.lines[0])
        };
        history.undo(&agent(), &drop).unwrap();
    }
    let report = history.report(0).unwrap();
    let told: Vec<(&str, &str, &str)> = report["lines"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|l| l["do"] == "try")
        .map(|l| {
            let is = &l["is"];
            let text = |v: &'_ Value| v.as_str().unwrap().to_owned().leak() as &str;
            (text(&l["name"]), text(&is["why"]), text(&is["state"]))
        })
        .collect();
    let wanted: Vec<_> = tries.iter().map(|(a, b)| (*a, *b, "dropped")).collect();
    assert_eq!(told, wanted);
    assert_eq!(history.settings(0).unwrap(), worked_on());
}

/// Two hundred walks of changes, undos and undos of undos: the settings are
/// always those of the steps that are on, put one on the other by hand.
#[test]
fn random_walks_agree_with_the_steps_laid_by_hand() {
    let mut seed = 3;
    for _ in 0..200 {
        let photo = Photo::new();
        let mut history = photo.begin(&Recipe::default());
        let mut sliders: Vec<(u64, usize, f32)> = Vec::new();
        let mut off: Vec<(u64, u64)> = Vec::new(); // the undo's line, what it took
        for _ in 0..12 {
            let by = if random(&mut seed) < 0.5 {
                me()
            } else {
                agent()
            };
            if random(&mut seed) < 0.6 {
                let which = (random(&mut seed) * 3.0) as usize;
                let value = (random(&mut seed) * 100.0).round();
                let slide = turn(move |r| {
                    let g = &mut r.global;
                    *[&mut g.contrast, &mut g.shadows, &mut g.tint][which] = value;
                });
                let done = made(&mut history, &by, &slide);
                if let Some(n) = done.lines.first() {
                    sliders.push((*n, which, value));
                }
            } else {
                let n = 1 + (random(&mut seed) * history.last() as f32) as u64;
                if let Ok(done) = history.undo(&by, &number(n)) {
                    off.push((done.lines[0], n));
                }
            }
            let mut on: HashSet<u64> = (1..=history.last()).collect();
            for (line, took) in off.iter().rev() {
                if on.contains(line) {
                    on.remove(took);
                }
            }
            let mut wanted = [0.0; 3];
            for (n, which, value) in &sliders {
                if on.contains(n) {
                    wanted[*which] = *value;
                }
            }
            let g = history.settings(0).unwrap().global;
            assert_eq!([g.contrast, g.shadows, g.tint], wanted);
        }
    }
}

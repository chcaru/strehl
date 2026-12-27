//! A layer as a step of a photograph's history. The photograph is made, and small.
use super::file_tests::chained;
use super::*;
use crate::{LayerPixels, LayerPlace};

const SIZE: [u32; 2] = [600, 300];

pub(super) struct Laid {
    pub(super) photo: Photo,
    pub(super) history: History,
}

fn plain(level: f32) -> LinearImage {
    LinearImage {
        width: SIZE[0],
        height: SIZE[1],
        pixels: vec![level; (SIZE[0] * SIZE[1] * 3) as usize],
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

/// A photograph of its size with a history that somebody worked on.
pub(super) fn photo() -> Laid {
    let photo = Photo::new();
    crate::save_linear_tiff(&photo.dir.path().join("made.tiff"), &plain(0.1)).unwrap();
    crate::allow_layers(photo.dir.path(), true).unwrap();
    // As a desktop saves it: a layer goes into this file.
    let saved = serde_json::to_vec_pretty(&worked_on()).unwrap();
    std::fs::write(photo.edits(), saved).unwrap();
    let areas = serde_json::to_vec(&crate::KeyAreasFile::of(&worked_on())).unwrap();
    std::fs::write(crate::key_areas_path(&photo.edits()), areas).unwrap();
    let history = photo.begin(&worked_on());
    Laid { photo, history }
}

/// A layer's file with light in a box of pixels.
pub(super) fn file(
    photo: &Photo,
    name: &str,
    size: [u32; 2],
    curve: LayerPlace,
    of: [u32; 4],
) -> PathBuf {
    let path = photo.dir.path().join(name);
    let inside = |x, y| x >= of[0] && y >= of[1] && x < of[2] && y < of[3];
    let bytes = LayerPixels::encode(size, curve, |x, y| {
        ([0.7, 0.2, 0.1], if inside(x, y) { 0.5 } else { 0.0 })
    });
    std::fs::write(&path, bytes.unwrap()).unwrap();
    path
}

pub(super) fn new(file: PathBuf) -> NewLayer {
    NewLayer {
        file,
        strength: 0.8,
        marks: vec!["drawn".into()],
        ..NewLayer::default()
    }
}

/// By an agent, on the left eighth of the picture.
pub(super) fn laid() -> Laid {
    let Laid { photo, mut history } = photo();
    let file = file(&photo, "l", SIZE, LayerPlace::Before, [0, 0, 60, 60]);
    let say = Say {
        name: "a light".into(),
        ..say("the shell was too dark")
    };
    let done = history.layer(&agent(), &new(file), &say).unwrap();
    assert_eq!(done.lines, [1]);
    Laid { photo, history }
}

pub(super) fn of(history: &History) -> Vec<String> {
    let now = history.settings(0).unwrap();
    now.layers.iter().map(|l| l.id.clone()).collect()
}

#[test]
fn a_layer_is_a_step_that_goes_and_comes_back() {
    let Laid { photo, mut history } = laid();
    let before = worked_on();
    let now = history.settings(0).unwrap();
    assert_eq!((now.version, now.layers.len()), (2, 1));
    assert_eq!(now.layers[0].marks, ["drawn"]);
    assert_eq!(now.layers[0].name, "a light");
    let line = history.line(1).unwrap();
    assert_eq!((line.kind.as_str(), line.needs), (LAYER, Some(3)));
    assert!(line.words().contains("a layer, drawn, before the curve"));
    // An earlier step goes, a later one comes; the layer stands.
    made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    history.undo(&me(), &number(1)).unwrap();
    assert!(of(&history).is_empty());
    let mut want = before.clone();
    want.global.tint = 5.0;
    assert_eq!(history.settings(0).unwrap(), want, "all else is as it was");
    history.redo(&me(), 0).unwrap();
    assert_eq!(of(&history), ["1"]);
    // Read again from the disk it is the same, with its pixels where they were kept.
    let mut again = photo.open().settings(0).unwrap();
    assert_eq!(photo.open().noticed(), &[] as &[String]);
    history.read_layers(&mut again);
    assert!(again.layers_not_shown().is_empty());
}

#[test]
fn only_its_own_call_writes_a_layer() {
    let Laid { photo, mut history } = laid();
    let text = photo.text();
    let other = Other {
        kind: LAYER.into(),
        ..Other::default()
    };
    for by in [me(), agent()] {
        history.record(&by, &other, &say("")).unwrap_err();
    }
    // Nor do settings: with it taken out, changed, or a second one put in.
    let now = history.settings(0).unwrap();
    let turns: [fn(&mut Recipe); 3] = [
        |r| r.layers.clear(),
        |r| r.layers[0].marks = vec!["captured".into()],
        |r| {
            let mut second = r.layers[0].clone();
            second.id = "9".into();
            r.layers.push(second);
        },
    ];
    for change in turns {
        let mut after = now.clone();
        change(&mut after);
        let after = after.numbered();
        let why = history
            .step(&me(), &after, &say(""))
            .unwrap_err()
            .to_string();
        assert!(why.contains("steps of their own"), "{why}");
    }
    assert_eq!(photo.text(), text, "and nothing is written");
    // What was only looked at has no light in it.
    history.tried(&agent(), &other, &say("")).unwrap();
    assert_eq!((of(&history).len(), history.noticed().len()), (1, 0));
}

/// A line that was put into the file past the call lays nothing, also with all its
/// checks right, and it is said.
#[test]
fn a_layer_that_was_put_into_the_file_is_not_laid() {
    let Laid { photo, history } = laid();
    let good = history.line(1).unwrap().clone();
    let with = |spoil: &dyn Fn(&mut Line)| {
        let mut line = good.clone();
        spoil(&mut line);
        let lines = [history.lines()[0].clone(), line];
        std::fs::write(history_path(&photo.edits()), chained(&lines)).unwrap();
        let read = photo.open();
        let laid = read.settings(0).map(|r| r.layers.len()).unwrap_or(0);
        (laid, read.noticed().join("; "))
    };
    assert_eq!(with(&|_| ()), (1, String::new()));
    let spoils: [&dyn Fn(&mut Line); 7] = [
        &|l| l.marks = vec!["captured".into()],
        &|l| l.changes[0].now.as_mut().unwrap()["marks"] = json!(["captured"]),
        &|l| l.files.clear(),
        &|l| l.files[0].sha256 = "a".repeat(64),
        &|l| l.place = None,
        &|l| l.kind = SETTINGS.into(),
        &|l| {
            let mut more = l.changes[0].clone();
            more.at = "/global/tint".into();
            more.now = Some(json!(3.0));
            l.changes.push(more);
        },
    ];
    for (i, spoil) in spoils.into_iter().enumerate() {
        let (laid, said) = with(spoil);
        assert_eq!(laid, 0, "{i}");
        assert!(said.contains("its own call did not write"), "{i}: {said}");
    }
    // The words of its light are asked as the call asks them (the third review's N5):
    // the same in the line and in the layer, and no layer all the same.
    for word in ["captured", "taken with the camera as it is", "Drawn"] {
        let (laid, said) = with(&|l| {
            l.marks = vec![word.into()];
            l.changes[0].now.as_mut().unwrap()["marks"] = json!([word]);
        });
        assert_eq!(laid, 0, "{word}");
        assert!(
            said.contains("its own call did not write"),
            "{word}: {said}"
        );
    }
    // Without its checks renewed the whole line is one that a hand changed.
    let text = chained(history.lines()).replace("drawn", "added");
    std::fs::write(history_path(&photo.edits()), text).unwrap();
    assert!(of(&photo.open()).is_empty());
}

#[test]
fn a_held_place_is_not_moved_by_a_layer() {
    let Laid { photo, mut history } = photo();
    let near = file(&photo, "near", SIZE, LayerPlace::Before, [0, 0, 60, 60]);
    let far = file(
        &photo,
        "far",
        SIZE,
        LayerPlace::Before,
        [300, 150, 360, 210],
    );
    let its_own = history
        .layer(&agent(), &new(near.clone()), &say(""))
        .unwrap()
        .lines[0];
    let shape = Place::Shape(RegionShape::Rectangle {
        min: [0.0, 0.0],
        max: [0.2, 0.2],
    });
    history
        .hold(&me(), Some(shape), &[], &say("the rim"))
        .unwrap();
    // Neither one more there, nor the one that is there taken back.
    let why = history
        .layer(&agent(), &new(near.clone()), &say(""))
        .unwrap_err();
    assert!(
        why.downcast_ref::<Refusal>().unwrap().hold.is_some(),
        "{why}"
    );
    let why = history.undo(&agent(), &number(its_own)).unwrap_err();
    assert!(
        why.downcast_ref::<Refusal>().unwrap().hold.is_some(),
        "{why}"
    );
    assert_eq!(of(&history), [its_own.to_string()]);
    assert_eq!(
        photo.open().noticed(),
        &[] as &[String],
        "a refusal is no forgery"
    );
    history.layer(&agent(), &new(far), &say("")).unwrap();
    // The person's own hand is not stopped.
    history.layer(&me(), &new(near), &say("")).unwrap();
    assert_eq!(of(&history).len(), 3);
}

/// The black key reads round about, so a layer reaches further with it; Relief
/// measures the whole picture. After the curve neither sees it.
#[test]
fn how_far_a_layer_reaches() {
    let Laid { photo, mut history } = photo();
    let hold = Place::Shape(RegionShape::Rectangle {
        min: [0.105, 0.0],
        max: [0.11, 0.2],
    });
    history.hold(&me(), Some(hold), &[], &say("")).unwrap();
    let of = [0, 0, 60, 60];
    let before = file(&photo, "before", SIZE, LayerPlace::Before, of);
    let after = file(&photo, "after", SIZE, LayerPlace::After, of);
    history
        .layer(&agent(), &new(before.clone()), &say(""))
        .unwrap();
    made(&mut history, &me(), &turn(|r| r.relief = 0.5));
    history.layer(&agent(), &new(before), &say("")).unwrap_err();
    history.layer(&agent(), &new(after), &say("")).unwrap();
}

/// Merged again, the layer stands, and it is told that its light is of the picture
/// before.
#[test]
fn a_layer_of_the_master_before_is_told() {
    let Laid { photo, mut history } = laid();
    assert!(history.layers_of_an_earlier_master().is_empty());
    crate::save_linear_tiff(&photo.dir.path().join("made.tiff"), &plain(0.2)).unwrap();
    history.merged_again(&me(), &say("")).unwrap();
    assert_eq!(of(&history), ["1"]);
    assert_eq!(history.layers_of_an_earlier_master(), [1]);
    let near = file(&photo, "l2", SIZE, LayerPlace::After, [0, 0, 60, 60]);
    history.layer(&agent(), &new(near), &say("")).unwrap();
    assert_eq!(history.layers_of_an_earlier_master(), [1]);
}

#[test]
fn a_file_that_is_no_layer_of_this_photograph_is_refused() {
    let Laid { photo, mut history } = photo();
    let text = photo.text();
    let whole = [0, 0, 60, 60];
    let other = file(&photo, "other", [300, 600], LayerPlace::Before, whole);
    let empty = file(&photo, "empty", SIZE, LayerPlace::Before, [0, 0, 0, 0]);
    let good = file(&photo, "good", SIZE, LayerPlace::Before, whole);
    let junk = photo.dir.path().join("junk");
    std::fs::write(&junk, b"no layer").unwrap();
    for (file, word) in [
        (other, "300 by 600"),
        (empty, "empty"),
        (junk, "no layer"),
        (photo.dir.path().join("none"), "none"),
    ] {
        let why = history.layer(&agent(), &new(file), &say("")).unwrap_err();
        assert!(format!("{why:#}").contains(word), "{why:#}");
    }
    for (marks, strength) in [
        ("captured", 1.0),
        ("pretty", 1.0),
        ("drawn", 1.5),
        ("drawn", f32::NAN),
    ] {
        let new = NewLayer {
            marks: vec![marks.into()],
            strength,
            ..new(good.clone())
        };
        history.layer(&agent(), &new, &say("")).unwrap_err();
    }
    assert_eq!(photo.text(), text);
    // Of no mark it is one that did not say.
    let new = NewLayer {
        marks: Vec::new(),
        ..new(good)
    };
    history.layer(&agent(), &new, &say("")).unwrap();
    assert_eq!(
        history.settings(0).unwrap().layers[0].marks,
        ["not declared"]
    );
}

/// An older Strehl wrote the settings without the layer. That is no word on it.
#[test]
fn settings_that_lost_a_layer_do_not_take_it_out() {
    let Laid {
        photo: _photo,
        mut history,
    } = laid();
    let mut old = history.settings(0).unwrap();
    old.layers.clear();
    let mut old = old.numbered();
    history.found(&old).unwrap();
    assert_eq!(of(&history), ["1"]);
    old.global.tint = 7.0;
    history.found(&old).unwrap();
    assert_eq!(of(&history), ["1"]);
    assert_eq!(
        history.settings(0).unwrap().global.tint,
        7.0,
        "its other work counts"
    );
}

/// The library's word is taken back then. No agent lays one there after that, nor brings
/// one back; the person may, and may allow it again.
#[test]
fn a_library_that_lost_a_layer_takes_no_more_from_an_agent() {
    let Laid { photo, mut history } = laid();
    let may = |e: anyhow::Result<Done>| e.map(|_| ()).map_err(|e| e.to_string());
    let take = |n: u64| Take {
        number: Some(n),
        ..Take::default()
    };
    let kept = history.settings(0).unwrap();
    history.found(&kept).unwrap();
    assert_eq!(history.noticed().len(), 0, "nothing was lost yet");
    let off = history.undo(&agent(), &take(1)).unwrap().lines[0];
    let mut old = history.settings(0).unwrap().numbered();
    history.found(&old).unwrap();
    assert_eq!(history.noticed().len(), 0, "it was taken off");
    let on = history.undo(&agent(), &take(off)).unwrap().lines[0];
    old.global.tint = 3.0;
    history.found(&old).unwrap();
    assert!(
        history.noticed().join(" ").contains("without the layer of"),
        "{:?}",
        history.noticed()
    );
    // It may be taken off, and then it stays off for an agent.
    let off = history.undo(&agent(), &take(on)).unwrap().lines[0];
    let why = may(history.undo(&agent(), &take(off))).unwrap_err();
    assert!(why.contains("without its layer"), "{why}");
    let why = may(history.redo(&agent(), 0)).unwrap_err();
    assert!(why.contains("Allow layers"), "{why}");
    assert_eq!(history.settings(0).unwrap().layers.len(), 0);
    crate::allow_layers(photo.dir.path(), true).unwrap();
    may(history.redo(&agent(), 0)).unwrap();
    assert_eq!(history.settings(0).unwrap().layers.len(), 1);
    // The person's new word stands, though the same old settings are met again.
    history.found(&old).unwrap();
    let edits = photo.edits();
    crate::refuse_unless_kept(&edits, None, crate::SETTINGS_WITH_LAYERS).unwrap();
    old.global.tint = 4.0;
    history.found(&old).unwrap();
    crate::refuse_unless_kept(&edits, None, crate::SETTINGS_WITH_LAYERS).unwrap_err();
}

/// What an agent may offer is without a drawn layer, once the person says so.
#[test]
fn a_limit_counts_a_layer() {
    let Laid {
        photo: _photo,
        mut history,
    } = laid();
    let (offered, beyond) = history.offered(0).unwrap();
    assert_eq!((offered.layers.len(), beyond.len()), (1, 0));
    history.limit(&me(), "toned", None, &say("")).unwrap();
    let (offered, beyond) = history.offered(0).unwrap();
    assert_eq!((offered.layers.len(), beyond), (0, vec![1]));
}

#[test]
fn a_history_that_begins_on_settings_with_a_layer_says_so() {
    let Laid { photo, history } = laid();
    let now = history.settings(0).unwrap();
    std::fs::remove_file(history_path(&photo.edits())).unwrap();
    // Its file is here, so it is a step of the new history, as it was.
    let mut begun = photo.begin(&now);
    assert_eq!(begun.begun_with(), [1]);
    let mut again = begun.settings(0).unwrap();
    assert_eq!(again.layers.len(), 1);
    assert_eq!(
        (again.layers[0].marks.as_slice(), again.layers[0].strength),
        (&["drawn".to_owned()][..], 0.8)
    );
    begun.read_layers(&mut again);
    assert!(again.layers_not_shown().is_empty());
    begun.undo(&me(), &number(1)).unwrap();
    assert_eq!(begun.settings(0).unwrap(), worked_on());
    // Without it the history begins without, and says so whenever it is read.
    std::fs::remove_file(history_path(&photo.edits())).unwrap();
    std::fs::remove_dir_all(history_files_path(&photo.edits())).unwrap();
    let begun = photo.begin(&now);
    assert!(of(&begun).is_empty() && begun.begun_with().is_empty());
    let read = photo.open();
    assert!(
        read.noticed().join("").contains("a light"),
        "{:?}",
        read.noticed()
    );
    assert_eq!(read.settings(0).unwrap(), worked_on());
}

/// The third review's N2: a layer that no window has saved. A build without the
/// history goes by the settings file alone, so that names it, with its number, at once.
#[test]
fn the_settings_file_names_a_layer_in_the_same_step() {
    let Laid { photo, mut history } = laid();
    let file_says = || -> (Value, String) {
        let bytes = std::fs::read(photo.edits()).unwrap();
        let sum = hex(&Sha256::digest(&bytes));
        (serde_json::from_slice(&bytes).unwrap(), sum)
    };
    let (now, sum) = file_says();
    assert_eq!(
        (&now["version"], &now["layers"][0]["id"]),
        (&json!(2), &json!("1"))
    );
    assert_eq!(now["layers"][0]["marks"], json!(["drawn"]));
    assert_eq!(
        now["global"]["exposure"],
        json!(0.3),
        "all else is as it was"
    );
    assert!(history.wrote_the_settings(&sum));
    history.undo(&agent(), &number(1)).unwrap();
    let (now, off) = file_says();
    assert_eq!((&now["version"], now.get("layers")), (&json!(1), None));
    assert!(history.wrote_the_settings(&off));
    history.redo(&agent(), 0).unwrap();
    assert_eq!(file_says(), (now_with(&history), sum.clone()));
    // What a hand left in the file is not touched, but for the layers.
    let mut other: Value = file_says().0;
    other["global"]["tint"] = json!(4.0);
    std::fs::write(photo.edits(), other.to_string()).unwrap();
    assert!(!history.wrote_the_settings(&file_says().1));
    history.undo(&agent(), &number(1)).unwrap();
    let (now, sum) = file_says();
    assert_eq!(
        (&now["version"], &now["global"]["tint"]),
        (&json!(1), &json!(4.0))
    );
    assert!(
        !history.wrote_the_settings(&sum),
        "it holds an edit that no line has"
    );
    // A step that touches no layer does not write it.
    let before = std::fs::read(photo.edits()).unwrap();
    made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    history.undo(&me(), &Take::default()).unwrap();
    assert_eq!(std::fs::read(photo.edits()).unwrap(), before);
    // A settings file that does not read stops the step, and nothing is written.
    std::fs::write(photo.edits(), "{ half").unwrap();
    let (text, last) = (photo.text(), history.last());
    history.redo(&agent(), 0).unwrap_err();
    assert_eq!((photo.text(), history.last()), (text, last));
    assert_eq!(std::fs::read(photo.edits()).unwrap(), b"{ half");
}

fn now_with(history: &History) -> Value {
    serde_json::from_slice(&serde_json::to_vec(&history.settings(0).unwrap()).unwrap()).unwrap()
}

/// A photograph without a settings file gets its first one, unless its settings have
/// parts that lie in files of their own.
#[test]
fn a_photograph_without_a_settings_file_gets_one() {
    let photo = Photo::new();
    crate::save_linear_tiff(&photo.dir.path().join("made.tiff"), &plain(0.1)).unwrap();
    let mut history = photo.begin(&Recipe::default());
    let light = file(&photo, "l", SIZE, LayerPlace::Before, [0, 0, 60, 60]);
    history.layer(&agent(), &new(light), &say("")).unwrap();
    let text = std::fs::read_to_string(photo.edits()).unwrap();
    assert!(
        text.contains("\"version\": 2") && text.contains("drawn"),
        "{text}"
    );
    let Laid { photo, mut history } = super::layer_tests::photo();
    std::fs::remove_file(photo.edits()).unwrap();
    let light = file(&photo, "l", SIZE, LayerPlace::Before, [0, 0, 60, 60]);
    let why = history.layer(&agent(), &new(light), &say("")).unwrap_err();
    assert!(why.to_string().contains("files of their own"), "{why}");
    assert!(!photo.edits().exists() && history.last() == 0);
}

/// The third review's N6: a settings file with a layer whose word is none. It is not
/// laid, and that is said at every look, as for one whose pixels are gone.
#[test]
fn a_layer_of_the_settings_whose_word_is_not_known_is_named() {
    for word in ["captured", "nice"] {
        let Laid { photo, history } = laid();
        let mut now = history.settings(0).unwrap();
        now.layers[0].marks = vec![word.into()];
        std::fs::remove_file(history_path(&photo.edits())).unwrap();
        let begun = photo.begin(&now);
        assert!(of(&begun).is_empty() && begun.begun_with().is_empty());
        for _ in 0..2 {
            let said = photo.open().noticed().join("; ");
            assert!(said.contains("a light") && said.contains(word), "{said}");
        }
    }
}

/// Part e: a render's debts go with its light. The layer says them, the settings get
/// number 3, and the line needs a build that knows it.
#[test]
fn a_layer_says_what_the_renders_owe_that_its_light_came_from() {
    let Laid { photo, mut history } = photo();
    let near = file(&photo, "l", SIZE, LayerPlace::After, [0, 0, 60, 60]);
    let owed = ["NOT TIMED", "the pass crossed: X = 1: NOT TIMED: no timing"].map(str::to_owned);
    let new = NewLayer {
        marks: vec!["mixed".into()],
        owed: owed.to_vec(),
        ..new(near.clone())
    };
    history.layer(&agent(), &new, &say("")).unwrap();
    let now = history.settings(0).unwrap();
    assert_eq!((now.version, now.layers[0].owed.as_slice()), (3, &owed[..]));
    let line = history.line(1).unwrap();
    assert_eq!(line.needs, Some(4));
    assert!(
        line.words().contains("mixed, NOT TIMED, after"),
        "{}",
        line.words()
    );
    let said: Value = serde_json::from_slice(&std::fs::read(photo.edits()).unwrap()).unwrap();
    assert_eq!(
        (&said["version"], &said["layers"][0]["owed"][0]),
        (&json!(3), &json!("NOT TIMED"))
    );
    // Off and on again, and a history begun anew on the settings, keep it.
    history.undo(&agent(), &number(1)).unwrap();
    assert_eq!(history.settings(0).unwrap().version, 1);
    history.redo(&agent(), 0).unwrap();
    assert_eq!(photo.open().settings(0).unwrap().layers[0].owed, owed);
    let now = history.settings(0).unwrap();
    std::fs::remove_file(history_path(&photo.edits())).unwrap();
    let begun = photo.begin(&now);
    assert_eq!(begun.settings(0).unwrap().layers[0].owed, owed);
    // One without debts keeps the numbers of before.
    let Laid {
        photo: _photo,
        history,
    } = laid();
    assert_eq!(
        (
            history.settings(0).unwrap().version,
            history.line(1).unwrap().needs
        ),
        (2, Some(3))
    );
}

#[test]
fn what_a_pass_owes_stands_in_the_record_beside_its_picture() {
    let dir = tempfile::tempdir().unwrap();
    let picture = dir.path().join("master.tiff");
    std::fs::write(&picture, b"light").unwrap();
    let of = || owed_by_passes(&[("crossed".into(), picture.clone())]).unwrap();
    assert!(of().is_empty(), "no record, no mark: as of every picture");
    let record = |sha: &str| {
        let text = format!(
            "picture_sha256 = \"{sha}\"\nmarks = [\"NOT TIMED\"]\nowed = [\"X = 1: NOT TIMED: no timing\"]\n"
        );
        std::fs::write(dir.path().join("master.tiff.made.toml"), text).unwrap();
    };
    record(&hex(&Sha256::digest(b"light")));
    assert_eq!(
        of(),
        ["NOT TIMED", "the pass crossed: X = 1: NOT TIMED: no timing"]
    );
    record(&hex(&Sha256::digest(b"other light")));
    assert!(
        of()[0] == "NOT CLEARED" && of()[1].contains("of another picture"),
        "{:?}",
        of()
    );
    let gone = ("crossed".into(), dir.path().join("none.tiff"));
    owed_by_passes(&[gone]).unwrap(); // the file's own absence is said where its light is read
}

/// Part d: a layer reckoned over others still shows them when they are gone, and the
/// history names it. One whose pixels stand for themselves never does.
#[test]
fn a_layer_over_a_step_that_went_is_named() {
    let Laid { photo, mut history } = photo();
    let place = |name: &str, curve, of| file(&photo, name, SIZE, curve, of);
    let before = |name: &str, of| new(place(name, LayerPlace::Before, of));
    let dust = before("dust", [0, 0, 60, 60]);
    history.layer(&agent(), &dust, &say("")).unwrap();
    let curve = NewLayer {
        reads: Reads::Beneath,
        marks: vec!["toned".into()],
        owed: vec!["NOT TIMED".into()],
        ..before("curve", [0, 0, 80, 60])
    };
    history.layer(&agent(), &curve, &say("")).unwrap();
    history
        .layer(&agent(), &before("array", [0, 0, 60, 60]), &say(""))
        .unwrap();
    let far = NewLayer {
        reads: Reads::Beneath,
        ..before("far", [400, 200, 440, 240])
    };
    history.layer(&agent(), &far, &say("")).unwrap();
    let picture = NewLayer {
        reads: Reads::Picture,
        ..new(place("after", LayerPlace::After, [0, 0, 60, 60]))
    };
    history.layer(&agent(), &picture, &say("")).unwrap();
    let marks = |h: &History, n: usize| h.settings(0).unwrap().layers[n].clone();
    // Its light has theirs in it, so it says what they say.
    assert_eq!(marks(&history, 1).marks, ["toned", "drawn"]);
    assert_eq!(marks(&history, 4).owed, ["NOT TIMED"]);
    assert!(marks(&history, 3).owed.is_empty(), "it lies elsewhere");
    let none: Vec<(u64, Vec<u64>)> = Vec::new();
    assert_eq!(history.layers_out_of_date(0), none);
    history.undo(&agent(), &number(1)).unwrap();
    assert_eq!(history.layers_out_of_date(0), [(2, vec![1]), (5, vec![1])]);
    assert_eq!(
        history.report(0).unwrap()["out_of_date"],
        json!([[2, [1]], [5, [1]]])
    );
    history.redo(&agent(), 0).unwrap();
    assert_eq!(history.layers_out_of_date(0), none);
    // A slider changes the finished picture, and no light before the curve.
    let n = made(&mut history, &me(), &turn(|r| r.global.tint = 5.0)).lines[0];
    assert_eq!(history.layers_out_of_date(0), [(5, vec![n])]);
    history.undo(&me(), &number(n)).unwrap();
    made(&mut history, &me(), &turn(|r| r.hdr.peak_nits = 600.0));
    assert_eq!(
        history.layers_out_of_date(0),
        none,
        "the HDR peak is no light of it"
    );
}

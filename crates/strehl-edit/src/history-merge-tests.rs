//! A photograph that was merged again. All masters are made, and small.
use super::file_tests::chained;
use super::*;

fn file(photo: &Photo, name: &str) -> PathBuf {
    photo.edits().with_file_name(name)
}

/// The photograph's own file.
fn here(photo: &Photo) -> PathBuf {
    file(photo, &format!("{}.tiff", stem(&photo.edits()).unwrap()))
}

fn put(at: &Path, level: u8) {
    std::fs::write(at, vec![level; 100_000]).unwrap();
}

/// What a render by a recipe leaves beside its picture.
fn record_of(picture: &Path, more: &str) {
    let (sha, _) = copy_and_hash(&mut File::open(picture).unwrap(), &mut std::io::sink()).unwrap();
    let mut made = picture.as_os_str().to_owned();
    made.push(".made.toml");
    std::fs::write(made, format!("picture_sha256 = \"{sha}\"\n{more}")).unwrap();
}

/// A history on the first of two masters, and the second put in its place by an
/// agent's render, with its record. The first is kept as `the-first.tiff`.
fn merged_by_an_agent(photo: &Photo) -> History {
    merged_with(photo, || {})
}

/// The same, with what else the render leaves.
fn merged_with(photo: &Photo, more: impl Fn()) -> History {
    put(&here(photo), 1);
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    put(&file(photo, "the-first.tiff"), 1);
    put(&here(photo), 2);
    more();
    record_of(&here(photo), "");
    let mut again = photo.open();
    again.merged_again(&agent(), &say("")).unwrap();
    again
}

/// The second review's M1 and M2: no general call writes such a step.
#[test]
fn only_its_own_call_writes_a_merge() {
    let photo = Photo::new();
    let mut history = merged_by_an_agent(&photo);
    let merge = history.last();
    assert_eq!(history.noticed(), &[] as &[String]);
    history.undo(&me(), &number(merge)).unwrap();
    let first = Master::At(file(&photo, "the-first.tiff"));
    assert_eq!(history.master(), first);
    let now = history.lines().iter().rev().find_map(|l| l.whose.clone());
    let text = photo.text();
    for what in [
        json!({"tried": "a merge at another place"}),
        json!({"now": now, "was": now}),
    ] {
        let other = Other {
            kind: MERGE.into(),
            what,
            ..Other::default()
        };
        for by in [me(), agent()] {
            let why = history.record(&by, &other, &say("")).unwrap_err();
            assert!(why.to_string().contains("a call of its own"), "{why}");
            history.tried(&by, &other, &say("")).unwrap_err();
        }
    }
    assert_eq!(photo.text(), text, "and nothing is written");
    assert_eq!(photo.open().master(), first);
}

/// A line that was put into the file past every call, also with all its checks
/// right, moves nothing unless it says what the call would have said.
#[test]
fn a_merge_that_was_put_into_the_file_moves_nothing() {
    let photo = Photo::new();
    let mut history = merged_by_an_agent(&photo);
    let merge = history.line(history.last()).unwrap().clone();
    history.undo(&me(), &number(merge.n)).unwrap();
    put(&file(&photo, "another.tiff"), 9);
    let other = Whose {
        name: "another.tiff".into(),
        ..Whose::look_at(&file(&photo, "another.tiff"))
    };
    let next = history.last() + 1;
    let put_in = |spoil: &dyn Fn(&mut Line)| {
        let mut line = merge.clone();
        line.n = next;
        line.what.as_mut().unwrap()["was"] = json!(merge.whose);
        spoil(&mut line);
        let mut lines = history.lines().to_vec();
        lines.push(line);
        std::fs::write(history_path(&photo.edits()), chained(&lines)).unwrap();
        let read = photo.open();
        (
            read.master(),
            read.noticed().join("; "),
            read.read_only().map(str::to_owned),
        )
    };
    let first = Master::At(file(&photo, "the-first.tiff"));
    // It names another picture, and the history is not for that one.
    let (master, said, _) = put_in(&|l| l.what.as_mut().unwrap()["now"] = json!(other));
    assert_eq!(master, first);
    assert!(said.contains("its own call did not write"), "{said}");
    // The record that it brings is another picture's.
    let (master, said, _) = put_in(&|l| l.what.as_mut().unwrap()["picture_sha256"] = "9".into());
    assert_eq!((master, said.is_empty()), (first.clone(), false));
    // It brings none.
    let (master, said, _) = put_in(&|l| l.files.clear());
    assert_eq!((master, said.is_empty()), (first.clone(), false));
    // It says that another picture lay there before.
    let (master, said, _) = put_in(&|l| l.what.as_mut().unwrap()["was"] = json!(other));
    assert_eq!((master, said.is_empty()), (first, false));
    // And with the other picture everywhere, the photograph beside it is a stranger.
    let (_, _, closed) = put_in(&|l| {
        l.what.as_mut().unwrap()["now"] = json!(other);
        l.whose = Some(other.clone());
    });
    assert!(closed.is_some());
    // As the call writes it, it counts: the failing input for all of these.
    let (master, said, closed) = put_in(&|_| {});
    assert_eq!((master, &*said, closed), (Master::Beside, "", None));
}

fn linear(photo: &Photo, name: &str, level: u8) {
    std::fs::write(file(photo, name), vec![level; 120_000]).unwrap();
}

/// The second review's M3: a render leaves the photograph and `master.tiff`, and a
/// window develops the latter. So its undo asks for that one, and for no other.
#[test]
fn a_merge_beside_a_linear_master_goes_back_to_the_linear_one() {
    let photo = Photo::new();
    linear(&photo, "master.tiff", 1);
    let mut history = merged_by_an_agent(&photo); // its linear master is the old one still
    let merge = history.last();
    history.undo(&me(), &number(merge)).unwrap();
    let there = Master::At(file(&photo, "master.tiff"));
    assert_eq!(
        history.master(),
        there,
        "the same linear master, toned anew"
    );
    linear(&photo, "master.tiff", 2);
    let said = |history: &History| match history.master() {
        Master::Gone(why) => why,
        other => panic!("{other:?}"),
    };
    assert!(said(&history).contains("master.tiff of 120000 bytes, is not in the folder"));
    linear(&photo, "master-before.tiff", 1);
    assert_eq!(
        history.master(),
        Master::At(file(&photo, "master-before.tiff"))
    );

    // Before there was a linear master the photograph itself was developed.
    let photo = Photo::new();
    let mut history = merged_with(&photo, || linear(&photo, "master.tiff", 2));
    history.undo(&me(), &number(history.last())).unwrap();
    assert_eq!(history.master(), Master::At(file(&photo, "the-first.tiff")));

    // A history of before this was asked does not know, and says so.
    let photo = Photo::new();
    linear(&photo, "master.tiff", 1);
    merged_by_an_agent(&photo);
    let mut lines = photo.open().lines().to_vec();
    for line in &mut lines {
        if let Some(whose) = &mut line.whose {
            whose.linear = None;
        }
        for key in ["now", "was"] {
            if let Some(whose) = line.what.as_mut().and_then(|w| w.get_mut(key)) {
                whose.as_object_mut().unwrap().remove("linear");
            }
        }
    }
    std::fs::write(history_path(&photo.edits()), chained(&lines)).unwrap();
    let mut history = photo.open();
    assert_eq!(
        (history.master(), history.noticed().len()),
        (Master::Beside, 0)
    );
    history.undo(&me(), &number(history.last())).unwrap();
    assert!(said(&history).contains("does not say which one belonged"));
    std::fs::remove_file(file(&photo, "master.tiff")).unwrap();
    assert_eq!(history.master(), Master::At(file(&photo, "the-first.tiff")));
}

/// A tag was written into the new master, and the person said that it is the same.
#[test]
fn a_new_master_with_a_tag_written_into_it_is_still_the_one() {
    let photo = Photo::new();
    let merge = merged_by_an_agent(&photo).last();
    put(&here(&photo), 3);
    let mut history = photo.open();
    history.belongs(&me(), "a tag").unwrap();
    assert_eq!(history.master(), Master::Beside);
    history.undo(&me(), &number(merge)).unwrap();
    assert_eq!(history.master(), Master::At(file(&photo, "the-first.tiff")));
}

/// The second review's M4: no mark is not "not declared".
#[test]
fn a_merge_without_a_mark_has_none() {
    let photo = Photo::new();
    let marks = |photo: &Photo| photo.open().marks_of_the_picture();
    merged_by_an_agent(&photo);
    assert_eq!(marks(&photo), &[] as &[String]);
    put(&here(&photo), 3);
    record_of(&here(&photo), "marks = [\"NOT TIMED\"]\n");
    photo.open().merged_again(&agent(), &say("")).unwrap();
    assert_eq!(marks(&photo), ["NOT TIMED"]);
    put(&here(&photo), 4); // the record beside it is another picture's
    photo.open().merged_again(&me(), &say("")).unwrap();
    assert_eq!(marks(&photo), &[] as &[String]);
    // For a limit of the person's it stays what it was: nobody declared it.
    let line = photo.open().lines().last().unwrap().clone();
    assert_eq!(line.marks, [Mark::NotDeclared.word()]);
    // A step that was written before the record's words were kept apart.
    let mut lines = photo.open().lines().to_vec();
    for line in &mut lines {
        if let Some(what) = line.what.as_mut().and_then(|w| w.as_object_mut()) {
            what.remove("marks");
        }
    }
    let last = lines.len() - 1;
    std::fs::write(history_path(&photo.edits()), chained(&lines[..last])).unwrap();
    assert_eq!(marks(&photo), ["NOT TIMED"]);
    std::fs::write(history_path(&photo.edits()), chained(&lines)).unwrap();
    assert_eq!(marks(&photo), &[] as &[String]);
}

/// Three masters under one name. Whichever merges are on, the picture that is
/// asked for is the one that the last of them made.
#[test]
fn a_photograph_merged_again_and_again_knows_its_masters() {
    let photo = Photo::new();
    let file = |name: &str| file(&photo, name);
    let here = here(&photo);
    put(&here, 1);
    let mut history = photo.begin(&worked_on());
    let step = made(&mut history, &me(), &turn(|r| r.global.tint = 5.0)).lines[0];
    let settings = history.settings(0).unwrap();
    assert_eq!(
        (history.master(), history.picture()),
        (Master::Beside, None)
    );
    let mut merges = Vec::new();
    for level in [2, 3] {
        put(&here, level);
        let mut again = photo.open();
        assert!(again.is_for_another_file());
        let done = again.merged_again(&me(), &say("")).unwrap();
        merges.push(done.lines[0]);
    }
    put(&file("the-first.tiff"), 1);
    put(&file("the-second.tif"), 2);
    let mut history = photo.open();
    assert_eq!(history.read_only(), None);
    assert_eq!(history.steps_on(0), [step, merges[0], merges[1]]);
    assert_eq!(history.settings(0).unwrap(), settings);
    // A build that knows no merge would show the last one whatever is off.
    let line = history.line(merges[0]).unwrap();
    assert_eq!((line.needs, line.kind.as_str()), (Some(2), MERGE));
    assert_eq!(history.master(), Master::Beside);
    let first_off = history.undo(&me(), &number(merges[0])).unwrap().lines[0];
    assert_eq!(history.master(), Master::Beside, "the last one stands");
    history.undo(&me(), &number(merges[1])).unwrap();
    assert_eq!(history.master(), Master::At(file("the-first.tiff")));
    history.undo(&me(), &number(first_off)).unwrap();
    assert_eq!(history.master(), Master::At(file("the-second.tif")));
    std::fs::remove_file(file("the-second.tif")).unwrap();
    assert!(matches!(history.master(), Master::Gone(_)));
    assert_eq!(history.settings(0).unwrap(), settings);
}

/// The third review's N9: the photograph is as it was, and `master.tiff`, which is what
/// a window develops, is another one, or a new one, or gone.
#[test]
fn another_linear_master_stops_the_history_until_a_person_says_so() {
    let photo = Photo::new();
    let mut history = merged_with(&photo, || linear(&photo, "master.tiff", 1));
    assert!(photo.open().read_only().is_none() && photo.open().noticed().is_empty());
    linear(&photo, "master.tiff", 2);
    let read = photo.open();
    assert!(read.is_for_another_file());
    assert!(read.read_only().unwrap().contains("master.tiff"));
    let text = photo.text();
    for by in [me(), agent()] {
        let step = history.step(&by, &worked_on(), &say(""));
        assert!(step.unwrap_err().to_string().contains("master.tiff"));
    }
    // The record beside the photograph is for the photograph, and says nothing of this.
    let why = photo.open().merged_again(&agent(), &say("")).unwrap_err();
    assert!(why.to_string().contains("only a person"), "{why}");
    assert_eq!(photo.text(), text, "and nothing is written");
    photo.open().merged_again(&me(), &say("")).unwrap();
    let mut history = photo.open();
    assert!(history.read_only().is_none());
    assert_eq!(history.settings(0).unwrap().global.tint, 5.0);
    let why = history.merged_again(&me(), &say("")).unwrap_err();
    assert!(why.to_string().contains("already"), "{why}");
    // Gone: the photograph itself is developed then. That is said, and work goes on.
    std::fs::remove_file(file(&photo, "master.tiff")).unwrap();
    let history = photo.open();
    assert!(history.read_only().is_none());
    assert!(history.noticed().join("").contains("master.tiff"));
}

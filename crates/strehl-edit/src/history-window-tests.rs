//! What a window needs that has a photograph open for hours: steps made from
//! settings that were shown a while ago, a settings file that holds fewer steps
//! than the history, and what Strehl itself set at the opening.
use super::*;

const KEY: &str = "the ground's key";

/// What the window shows: the steps that its settings were laid from.
fn made_from(history: &mut History, shown: &[u64], after: &Recipe) -> Done {
    let say = Say {
        shown: Some(shown.to_vec()),
        ..Say::default()
    };
    history.step(&me(), after, &say).unwrap()
}

#[test]
fn a_slider_does_not_write_over_a_step_that_the_window_had_not_shown() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let first = made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    let shown = history.steps_on(0);
    let mut window = history.settings(0).unwrap();
    // An agent adds two steps through the bench; the window still shows the old.
    made(&mut history, &agent(), &turn(|r| r.global.shadows = 25.0));
    made(
        &mut history,
        &agent(),
        &turn(|r| r.heals.push(heal(0.6, 0.6))),
    );
    window.global.contrast = 12.0;
    let done = made_from(&mut history, &shown, &window);
    let now = history.settings(0).unwrap();
    assert_eq!((now.global.shadows, now.global.contrast), (25.0, 12.0));
    assert_eq!((now.global.tint, now.heals.len()), (5.0, 2));
    let line = history.lines().last().unwrap();
    assert_eq!(line.changes.len(), 1, "{:?}", line.changes);
    // The hand's undo takes the hand's own, and the agent's stand.
    history.undo(&me(), &Take::default()).unwrap();
    history.undo(&me(), &Take::default()).unwrap();
    let left = history.settings(0).unwrap();
    assert_eq!((left.global.shadows, left.global.contrast), (25.0, 0.0));
    assert_eq!((left.global.tint, left.heals.len()), (0.0, 2));
    assert_eq!((first.lines, done.lines), (vec![1], vec![4]));

    // What fails it: taking the window's settings for those of the last line.
    let other = Photo::new();
    let mut history = other.begin(&worked_on());
    let mut window = history.settings(0).unwrap();
    made(&mut history, &agent(), &turn(|r| r.global.shadows = 25.0));
    window.global.contrast = 12.0;
    history.step(&me(), &window, &Say::default()).unwrap();
    assert_eq!(history.settings(0).unwrap().global.shadows, 0.0);
}

#[test]
fn a_settings_file_that_is_behind_the_history_is_no_other_hands() {
    for told in [true, false] {
        let photo = Photo::new();
        let mut history = photo.begin(&worked_on());
        made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
        let shown = history.steps_on(0);
        let file = history.settings(0).unwrap();
        made(&mut history, &agent(), &turn(|r| r.global.shadows = 25.0));
        // The window writes what it shows, which the agent has gone past.
        if told {
            history.save_as(&shown, || Ok(())).unwrap();
        } else {
            history.saved().unwrap(); // the failing input: the file holds all
        }
        let mut again = photo.open();
        let found = again.found(&file).unwrap();
        let shadows = again.settings(0).unwrap().global.shadows;
        if told {
            assert_eq!((found, shadows), (None, 25.0));
        } else {
            assert!(found.is_some());
            assert_eq!(shadows, 0.0, "the agent's step was taken for undone");
        }
    }
}

#[test]
fn a_save_and_a_look_at_the_same_moment_make_no_step_of_nobodys() {
    let write = |photo: &Photo, recipe: &Recipe| {
        std::fs::write(photo.edits(), serde_json::to_vec(recipe).unwrap()).unwrap();
    };
    let photo = Photo::new();
    write(&photo, &worked_on());
    let old = read_settings(&photo.edits()).unwrap().unwrap();
    let mut history = photo.begin(&old);
    made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    let (steps, new) = (history.steps_on(0), history.settings(0).unwrap());
    // Another program looks while the file is new and its line is not there yet.
    std::thread::scope(|scope| {
        let mut looks = None;
        let save = || {
            write(&photo, &new);
            let edits = photo.edits();
            let look = scope.spawn(move || {
                let mut other = History::open(&edits).unwrap().unwrap();
                other.found_by(|| Ok(read_settings(&edits)?.unwrap()))
            });
            std::thread::sleep(std::time::Duration::from_millis(100));
            assert!(!look.is_finished(), "it waits for the lock");
            looks = Some(look);
            Ok(())
        };
        history.save_as(&steps, save).unwrap();
        assert_eq!(looks.unwrap().join().unwrap().unwrap(), None);
    });
    // What fails it: settings that were read before the save, taken for a change.
    let mut other = photo.open();
    assert_eq!(other.found_by(|| Ok(new.clone())).unwrap(), None);
    let taken = other.found(&old).unwrap();
    assert!(taken.is_some());
    assert_eq!(other.settings(0).unwrap().global.tint, old.global.tint);
}

/// What an opening sets: the ground's key, where none is.
fn keyed(settings: &mut DevelopmentRecipe) -> bool {
    let none = settings.backdrop.is_none();
    if none {
        settings.backdrop = Some(Backdrop {
            threshold: 0.05,
            softness: 0.5,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.001,
        });
        settings.ground_key_seeded = true;
    }
    none
}

/// The question whether a key stands is asked of the file as it is under the
/// lock, not of what this program read before.
#[test]
fn an_opening_lays_nothing_over_a_step_that_it_did_not_read() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let mut other = photo.open();
    let theirs = made(
        &mut other,
        &agent(),
        &turn(|r| {
            keyed(r);
            r.backdrop.as_mut().unwrap().enabled = false;
        }),
    );
    let before = other.last();
    assert_eq!(history.opened_with(KEY, keyed).unwrap(), None);
    assert_eq!(history.last(), before, "nothing was added");
    assert!(history.steps_on(0).contains(&theirs.lines[0]));
    assert!(!history.settings(0).unwrap().backdrop.unwrap().enabled);
}

#[test]
fn what_strehl_set_at_the_opening_is_its_own_and_no_bare_undo_reaches_it() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &agent(), &turn(|r| r.global.shadows = 25.0));
    history.saved().unwrap();
    let file = history.settings(0).unwrap();
    assert!(!history.has_opened_with(KEY));
    let n = history.opened_with(KEY, keyed).unwrap().unwrap();
    assert!(history.has_opened_with(KEY));
    assert_eq!(history.opened_with(KEY, keyed).unwrap(), None, "once");
    // The settings file is still the one that was read: nobody else's change.
    assert_eq!(history.found(&file).unwrap(), None);
    history.limit(&me(), "captured", None, &say("")).unwrap();
    assert!(history.offered(0).unwrap().0.backdrop.is_some());

    let person = made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    assert_eq!(history.next_undo(&me(), 0), Some(person.lines[0]));
    history.undo(&me(), &Take::default()).unwrap();
    assert_eq!(history.next_undo(&me(), 0), None);
    let refused = history.undo(&me(), &Take::default()).unwrap_err();
    assert!(
        refused.to_string().starts_with("No step by you is on"),
        "{refused}"
    );
    assert!(history.settings(0).unwrap().backdrop.is_some());
    // An agent does not take it back, the person does by its switch.
    history.undo(&agent(), &number(n)).unwrap_err();
    history.undo(&me(), &number(n)).unwrap();
    assert_eq!(history.settings(0).unwrap().backdrop, None);
    assert!(photo.open().has_opened_with(KEY));
}

#[test]
fn the_keys_know_what_they_would_take() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let state = |h: &History| (h.next_undo(&me(), 0), h.next_redo(&me(), 0));
    assert_eq!(state(&history), (None, None));
    made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    for turn in seventy() {
        made(&mut history, &agent(), &turn);
    }
    assert_eq!(state(&history), (Some(1), None));
    history.undo(&me(), &Take::default()).unwrap();
    assert_eq!(state(&history), (None, Some(72)));
    history.redo(&me(), 0).unwrap();
    assert_eq!(state(&photo.open()), (Some(1), None));
}

/// How long the file gets when a window saves after each edit, whoever makes it.
#[test]
fn the_file_grows_with_the_work_and_not_with_its_square() {
    // The line is for 800; the growth shows at fewer, and each edit reads the file.
    for (hands, edits) in [
        ("the person", 200),
        ("an agent's bench", 200),
        ("both, and one in ten is taken back", 800),
    ] {
        let photo = Photo::new();
        let mut window = photo.begin(&worked_on());
        for i in 0..edits {
            let next = turn(move |r| r.global.tint = 1.0 + (i % 40) as f32);
            if hands != "the person" && (i % 2 == 0 || hands.starts_with("an agent")) {
                let mut bench = photo.open(); // each call is a program of its own
                let file = read_settings(&photo.edits()).unwrap();
                bench.found(&file.unwrap_or_else(worked_on)).unwrap();
                made(&mut bench, &agent(), &next);
                window = window.read_again().unwrap().unwrap();
            } else if i % 10 == 9 && hands.starts_with("both") {
                window.undo(&me(), &Take::default()).unwrap();
            } else {
                made(&mut window, &me(), &next);
            }
            let (steps, now) = (window.steps_on(0), window.settings(0).unwrap());
            let file = serde_json::to_vec(&now).unwrap();
            let write = || Ok(std::fs::write(photo.edits(), file)?);
            window.save_as(&steps, write).unwrap();
        }
        window.say_what_is_saved().unwrap();
        let lines = photo.open().lines().len();
        let bytes = std::fs::metadata(history_path(&photo.edits()))
            .unwrap()
            .len();
        println!("{hands}: {lines} lines, {bytes} bytes");
        assert!(lines * 5 < edits * 6, "{hands}: {lines} for {edits} edits");
        assert!(bytes * 800 < edits as u64 * 300_000, "{hands}: {bytes}");
        // It still knows whose the file is.
        let now = window.settings(0).unwrap();
        assert_eq!(photo.open().found(&now).unwrap(), None);
        let mut other = now.clone();
        other.global.contrast = 33.0;
        assert!(photo.open().found(&other).unwrap().is_some());
    }
}

/// The window was stopped, by a power cut say, before a line said what the
/// settings file holds. Whatever it held is found out, and another build's change
/// is still a change.
#[test]
fn a_file_that_nobody_spoke_of_is_known_by_what_it_holds() {
    let photo = Photo::new();
    let mut window = photo.begin(&worked_on());
    let mut stood = vec![window.settings(0).unwrap()];
    for (i, by) in [me(), agent(), me(), me()].iter().enumerate() {
        made(
            &mut window,
            by,
            &turn(move |r| r.global.tint = 5.0 + i as f32),
        );
        window.save_as(&window.steps_on(0), || Ok(())).unwrap();
        stood.push(window.settings(0).unwrap());
    }
    window.undo(&me(), &Take::default()).unwrap();
    window.save_as(&window.steps_on(0), || Ok(())).unwrap();
    let last = window.last();
    let now = window.settings(0).unwrap();
    drop(window);
    assert_eq!(photo.open().last(), last, "no line speaks of the file");
    // The last save went through, or the one before it is what lies there.
    for file in [&now, &stood[4], &stood[3]] {
        let mut history = photo.open();
        assert_eq!(history.found(file).unwrap(), None);
        assert_eq!(history.settings(0).unwrap(), now);
        assert_eq!(history.last(), last);
    }
    // The next step says what lay there, in one number.
    let text = std::fs::read(history_path(&photo.edits())).unwrap();
    let mut history = photo.open();
    history.found(&now).unwrap();
    made(&mut history, &agent(), &turn(|r| r.global.shadows = 9.0));
    let line = history.lines().last().unwrap();
    assert_eq!(
        (line.n, &line.pins[..], line.needs),
        (6, &[[5, 5]][..], Some(2))
    );
    assert_eq!(photo.open().found(&now).unwrap(), None);
    assert_eq!(photo.open().last(), 6);
    // Another build moved another slider on what the last save had left.
    std::fs::write(history_path(&photo.edits()), text).unwrap();
    let mut theirs = now.clone();
    theirs.global.contrast = 33.0;
    let mut history = photo.open();
    let step = history.found(&theirs).unwrap().expect("a change");
    let line = history.lines().last().unwrap();
    assert_eq!(
        (line.n, line.changes.len()),
        (step, 1),
        "{:?}",
        line.changes
    );
    assert_eq!(history.settings(0).unwrap(), theirs);
}

/// A program that knows what the file holds takes nothing else for its own.
#[test]
fn an_older_window_that_writes_its_old_settings_is_found_by_whoever_saved() {
    let photo = Photo::new();
    let mut window = photo.begin(&worked_on());
    made(&mut window, &me(), &turn(|r| r.global.tint = 5.0));
    let old = window.settings(0).unwrap();
    made(&mut window, &me(), &turn(|r| r.global.tint = 7.0));
    window.save_as(&window.steps_on(0), || Ok(())).unwrap();
    assert!(window.found(&old).unwrap().is_some());
    assert_eq!(window.settings(0).unwrap(), old);
}

/// Lines as the build before wrote them: each number told, and a range parted by
/// a line that is no step.
#[test]
fn ranges_run_over_lines_that_are_no_steps_and_old_ones_read_the_same() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let one = made(&mut history, &me(), &turn(|r| r.global.tint = 5.0)).lines[0];
    history.keep(&me(), "one", &Say::default()).unwrap();
    let two = made(&mut history, &me(), &turn(|r| r.global.contrast = 5.0)).lines[0];
    let off = made(&mut history, &agent(), &turn(|r| r.global.shadows = 5.0)).lines[0];
    history.undo(&me(), &number(off)).unwrap();
    let three = made(&mut history, &me(), &turn(|r| r.global.exposure = 1.0)).lines[0];
    history.saved().unwrap();
    let line = history.lines().last().unwrap().clone();
    assert_eq!(line.pins, [[one, two], [three, three]]);
    let mut older = line.clone();
    older.pins = [one, two, three].map(|n| [n, n]).into();
    assert_eq!(history.pinned(&older), [one, two, three]);
    assert_eq!(history.pinned(&line), [one, two, three]);
}

/// Three masters under one name. Whichever merges are on, the picture that is
/// asked for is the one that the last of them made.
#[test]
fn a_photograph_merged_again_and_again_knows_its_masters() {
    let photo = Photo::new();
    let file = |name: &str| photo.edits().with_file_name(name);
    let name = stem(&photo.edits()).unwrap();
    let here = file(&format!("{name}.tiff"));
    let put = |at: &Path, level: u8| std::fs::write(at, vec![level; 100_000]).unwrap();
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

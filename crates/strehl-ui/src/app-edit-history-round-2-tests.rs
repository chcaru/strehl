//! What the second reading of the history found in the desktop: an end that is gone, a render
//! to a new place, and Relief's word where edits are kept.
use super::mend::{SHUT_OUT, notes, open_closed, press, spoil_a_line};
use super::merge::merged;
use super::*;
use crate::workspace_history::photographs::read_preview_recipe;
use station::AdjustmentField::{Contrast, Exposure, Shadows};
use strehl_edit::history::{Place, history_spare_path};
use strehl_edit::{ReliefFile, relief_path};

fn person() -> Author {
    Author::person("the person")
}

/// The file without its last `n` lines.
fn cut(photo: &Photo, n: usize) {
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let lines: Vec<&str> = text.split_inclusive('\n').collect();
    std::fs::write(photo.history_file(), lines[..lines.len() - n].concat()).unwrap();
}

/// Cut, emptied or taken away while the window was closed: the person is told, the picture
/// stands as it stood, and the next edit puts the lines back.
#[test]
fn an_end_that_went_while_the_window_was_closed_is_said_and_comes_back() {
    for way in ["cut", "emptied", "taken away"] {
        let (photo, ctx) = (Photo::new(), egui::Context::default());
        let mut app = photo.open_with_history(&ctx);
        hand(&mut app, &ctx, Exposure, -0.5);
        hand(&mut app, &ctx, Contrast, 5.0);
        app.editor.flush().unwrap();
        drop(app);
        let whole = std::fs::read_to_string(photo.history_file()).unwrap();
        match way {
            "cut" => cut(&photo, 2),
            "emptied" => std::fs::write(photo.history_file(), "").unwrap(),
            _ => std::fs::remove_file(photo.history_file()).unwrap(),
        }
        let mut app = photo.open_with_history(&ctx);
        let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
        assert!(said.contains("its second copy"), "{way}: {said}");
        let now = &app.editor.recipe.global;
        assert_eq!((now.exposure, now.contrast), (-0.5, 5.0), "{way}");
        hand(&mut app, &ctx, Shadows, 9.0);
        let text = std::fs::read_to_string(photo.history_file()).unwrap();
        assert!(
            text.starts_with(&whole) && text.len() > whole.len(),
            "{way}"
        );
        let now = photo.history().settings(0).unwrap().global;
        assert_eq!((now.exposure, now.contrast, now.shadows), (-0.5, 5.0, 9.0));
    }
}

/// The same under an open window: it is told without being asked, and nothing of what the
/// person did there goes.
#[test]
fn an_end_that_goes_under_an_open_window_is_said_and_comes_back() {
    an_end_that_goes(|photo| cut(photo, 1));
    an_end_that_goes(|photo| std::fs::remove_file(photo.history_file()).unwrap());
}

fn an_end_that_goes(way: fn(&Photo)) {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    hand(&mut app, &ctx, Contrast, 5.0);
    way(&photo);
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    while !notes(&mut app, &ctx, Vec::new(), "")
        .0
        .contains("second copy")
    {
        assert!(std::time::Instant::now() < until, "nobody was told");
        std::thread::sleep(std::time::Duration::from_millis(20));
        app.poll_editing(&ctx);
    }
    let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
    assert!(!said.contains("beside this photograph is gone"), "{said}");
    hand(&mut app, &ctx, Shadows, 9.0);
    let now = photo.history().settings(0).unwrap().global;
    assert_eq!((now.exposure, now.contrast, now.shadows), (-0.5, 5.0, 9.0));
    assert_eq!(app.editor.recipe.global, now);
}

/// Both files taken away under an open window: nothing can bring the lines back, so it is
/// said, and the picture stands as the person left it.
#[test]
fn a_history_that_goes_with_its_second_copy_is_said_under_an_open_window() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    std::fs::remove_file(history_spare_path(&photo.settings)).unwrap();
    std::fs::remove_file(photo.history_file()).unwrap();
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    while !notes(&mut app, &ctx, Vec::new(), "")
        .0
        .contains("history file beside this photograph is gone")
    {
        assert!(std::time::Instant::now() < until, "nobody was told");
        std::thread::sleep(std::time::Duration::from_millis(20));
        app.poll_editing(&ctx);
    }
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
}

/// A damaged line that the second copy has whole is put back, and the window says that.
#[test]
fn a_damaged_line_is_put_back_and_not_called_shut_out() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    hand(&mut app, &ctx, Contrast, 5.0);
    app.editor.flush().unwrap();
    drop(app);
    let whole = std::fs::read_to_string(photo.history_file()).unwrap();
    spoil_a_line(&photo, 1);
    let mut app = open_closed(&photo, &ctx);
    press(&mut app, &ctx, SHUT_OUT);
    settle(&mut app, &ctx);
    assert!(app.editor.history.is_open());
    let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
    assert!(said.contains("history is whole again"), "{said}");
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    assert!(text.starts_with(&whole), "{text}");
}

/// The button stands only where it can help: not for a line of a newer Strehl that comes
/// while the window has the history open.
#[test]
fn a_newer_strehls_line_under_an_open_window_lights_no_button() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    photo.agent(|r| r.global.tint = 9.0);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let at = text.trim_end().rfind('\n').unwrap() + 1;
    let mut line: serde_json::Value = serde_json::from_str(&text[at..]).unwrap();
    line["needs"] = 99.into();
    let newer = format!("{}{line}\n", &text[..at]);
    std::fs::write(photo.history_file(), newer).unwrap();
    hand(&mut app, &ctx, Exposure, -0.7);
    assert!(!app.editor.history.is_open());
    let (said, at) = notes(&mut app, &ctx, Vec::new(), SHUT_OUT);
    assert!(at.is_none() && said.contains("newer Strehl"), "{said}");
}

/// How Relief is measured goes with its strength into a kept version, and into the file of
/// a later build where only that word is new.
#[test]
fn reliefs_word_goes_wherever_its_strength_goes() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let relief = |app: &mut StrehlApp, to: f32| {
        app.handle_develop_intents(vec![station::DevelopIntent::SetRelief(to)], 1.0);
        app.editor.commit_edit();
        quiet(app, &ctx);
        app.editor.flush().unwrap();
    };
    let mut app = photo.open_with_history(&ctx);
    relief(&mut app, 0.6);
    assert!(app.editor.recipe.relief_bare);
    app.save_edit_version("on the subject").unwrap();
    settle(&mut app, &ctx);
    let id = app.catalog.photo_versions[0].id.clone();
    let root = app.catalog.history_root().unwrap();
    let kept = read_preview_recipe(&root, &app.catalog.photo_versions[0]).unwrap();
    assert_eq!((kept.relief, kept.relief_bare), (0.6, true));
    relief(&mut app, 0.0);
    app.restore_edit_version(&id).unwrap();
    settle(&mut app, &ctx);
    quiet(&mut app, &ctx);
    let now = &app.editor.recipe;
    assert_eq!((now.relief, now.relief_bare), (0.6, true));

    // A later build's file at the same strength, without the word.
    drop(app);
    let later = br#"{"format":1,"relief":0.6,"later":"kept"}"#;
    std::fs::remove_file(photo.history_file()).unwrap();
    std::fs::remove_file(history_spare_path(&photo.settings)).unwrap();
    std::fs::write(relief_path(&photo.settings), later).unwrap();
    let mut app = photo.open_with_history(&ctx);
    assert!(!app.editor.recipe.relief_bare);
    for to in [0.0, 0.6] {
        app.handle_develop_intents(vec![station::DevelopIntent::SetRelief(to)], 1.0);
        app.editor.commit_edit();
    }
    app.editor.flush().unwrap();
    let text = std::fs::read(relief_path(&photo.settings)).unwrap();
    let file: ReliefFile = serde_json::from_slice(&text).unwrap();
    assert!(file.bare && file.extra.contains_key("later"));
}

/// The desktop on `photo` with a stack of its own, and an engine that hands over another
/// picture, as a render does.
fn with_an_engine(photo: &Photo, on: bool, ctx: &egui::Context) -> StrehlApp {
    let mut app = match on {
        true => photo.open_with_history(ctx),
        false => photo.open(ctx),
    };
    let root = photo.dir.path();
    let made = Photo::new();
    merged(&made, 9000, None);
    let master = made.path.with_file_name("master.tiff");
    let mut linear = strehl_edit::load_tiff(&master).unwrap();
    linear.baseline = Some(strehl_edit::DisplayBaseline {
        black: 0.0,
        white: 1.0,
        contrast: 0.0,
        exposure_gain: 1.0,
        shoulder: None,
    });
    std::fs::remove_file(&master).unwrap();
    strehl_edit::save_linear_tiff(&master, &linear).unwrap();
    let engine = root.join("engine.cmd");
    for name in ["result.tiff", "master.tiff"] {
        std::fs::copy(made.path.with_file_name(name), root.join(name)).unwrap();
    }
    let mut lines = String::from("@echo off\r\nset P=%~dp7\r\nset P=%P:\\\\?\\=%\r\n");
    for (from, to) in [("result.tiff", "result"), ("master.tiff", "master")] {
        let from = root.join(from);
        let from = from.display();
        lines += &format!("copy /y \"{from}\" \"%P%{to}.partial.tiff\" >nul || exit /b 3\r\n");
    }
    std::fs::write(&engine, lines).unwrap();
    let source = root.join("frames");
    std::fs::create_dir(&source).unwrap();
    let frame = |i: u8| {
        let path = source.join(format!("photo-{i:02}.arw"));
        std::fs::write(&path, [i; 42]).unwrap();
        jobs::FrameFile { path, bytes: 42 }
    };
    app.stack = Some(StackScan {
        frames: (0..3).map(frame).collect(),
        directory: source,
        total_bytes: 126,
    });
    app.engine = Some(engine);
    app.output = root.join("results");
    app.ensure_project_stack();
    app.shell.prefs.quiet = false;
    app.result = Some(photo.path.clone());
    app
}

/// Frames until `n` new renders lie there with nothing left to do. Their settings files.
fn renders(app: &mut StrehlApp, ctx: &egui::Context, n: usize) -> Vec<PathBuf> {
    let until = std::time::Instant::now() + std::time::Duration::from_secs(90);
    loop {
        if !app.activity_hub.queue.is_empty() {
            // It takes no photograph from under a developing hand.
            app.go_station(Station::Stack);
        }
        let _ = ctx.run(egui::RawInput::default(), |ctx| app.poll(ctx));
        app.poll_editing(ctx);
        let folders = std::fs::read_dir(&app.output)
            .into_iter()
            .flatten()
            .flatten();
        let mut there: Vec<PathBuf> = folders
            .map(|f| f.path().join("result.strehl-edits.json"))
            .filter(|f| f.with_file_name("result.tiff").is_file())
            .collect();
        let idle = app.job.is_none() && app.edit_pane.develop.repair.is_none();
        if idle && there.len() == n {
            there.sort();
            return there;
        }
        assert!(
            std::time::Instant::now() < until,
            "{there:?} {}",
            app.status
        );
        assert!(app.status != "Stack stopped", "{:?}", app.error);
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
}

/// A hold of the person's on a place, and a step of an agent's elsewhere.
fn held(photo: &Photo) {
    let mut history = photo.history();
    let place = Place::Shape(strehl_edit::RegionShape::Ellipse {
        center: [0.3, 0.3],
        radius: [0.1; 2],
    });
    let hold = history.hold(&person(), Some(place), &[], &Say::default());
    hold.unwrap();
}

/// An agent's change of the whole picture, on the photograph with these settings.
fn an_agent_changes_all(edits: &std::path::Path) -> anyhow::Result<()> {
    let mut history = History::open(edits)?.unwrap();
    let mut recipe = history.settings(0)?;
    recipe.global.exposure = 2.0;
    history.step(&Author::agent("bench agent"), &recipe, &Say::default())?;
    Ok(())
}

/// Started at once, from the queue, and as a depth repair: what the person holds on the
/// photograph binds for its new render too.
#[test]
fn a_new_render_keeps_what_the_person_holds() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = with_an_engine(&photo, true, &ctx);
    hand(&mut app, &ctx, Contrast, 5.0);
    app.editor.flush().unwrap();
    held(&photo);
    an_agent_changes_all(&photo.settings).unwrap_err();
    quiet(&mut app, &ctx);
    let old = std::fs::read(photo.history_file()).unwrap();
    app.start_render();
    // Opened again while it runs, and asked for once more.
    app.result = Some(photo.path.clone());
    app.editor.open(photo.path.clone());
    settle(&mut app, &ctx);
    app.controls.exposure = Some(1.25);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 1, "{}", app.status);
    for edits in renders(&mut app, &ctx, 2) {
        let why = an_agent_changes_all(&edits).unwrap_err().to_string();
        assert!(why.contains("holds"), "{why}");
        let history = History::open(&edits).unwrap().unwrap();
        assert_eq!(history.settings(0).unwrap().global.contrast, 5.0);
        assert!(history.lines().iter().any(|l| l.by == person()));
    }
    assert_eq!(std::fs::read(photo.history_file()).unwrap(), old);

    // The way by hand of a depth repair.
    app.result = Some(photo.path.clone());
    app.editor.open(photo.path.clone());
    settle(&mut app, &ctx);
    app.go_station(Station::Develop);
    app.start_depth_repair().unwrap();
    let there = renders(&mut app, &ctx, 3);
    for edits in &there {
        an_agent_changes_all(edits).unwrap_err();
    }
    // The window goes on in the repaired one, with its history.
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    while app.editor.path.as_ref() == Some(&photo.path) || !app.editor.history.is_open() {
        assert!(std::time::Instant::now() < until, "{:?}", app.editor.path);
        let _ = ctx.run(egui::RawInput::default(), |ctx| app.poll(ctx));
        app.poll_editing(&ctx);
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
    let stand = app.editor.history.stand().unwrap();
    assert!(!stand.rows.is_empty());
}

/// Its history could not come along: the new place says it, for as long as that history is.
#[test]
fn a_new_render_without_the_holds_says_so() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = with_an_engine(&photo, true, &ctx);
    hand(&mut app, &ctx, Contrast, 5.0);
    app.editor.flush().unwrap();
    held(&photo);
    quiet(&mut app, &ctx);
    std::fs::remove_file(history_spare_path(&photo.settings)).unwrap();
    spoil_a_line(&photo, 1);
    app.start_render();
    let edits = renders(&mut app, &ctx, 1).remove(0);
    drop(app);
    let photo = Photo {
        path: edits.with_file_name("result.tiff"),
        settings: edits,
        dir: photo.dir,
    };
    let mut app = photo.open_with_history(&ctx);
    for contrast in [5.0, 6.0] {
        assert_eq!(app.editor.recipe.global.contrast, contrast);
        let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
        assert!(said.contains("did not come along"), "{said}");
        hand(&mut app, &ctx, Contrast, 6.0);
    }
}

/// With the setting off a new render has what it had: no history.
#[test]
fn off_a_new_render_gets_no_history() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = with_an_engine(&photo, false, &ctx);
    photo.agent(|r| r.global.tint = 9.0);
    app.start_render();
    let edits = renders(&mut app, &ctx, 1).remove(0);
    assert!(edits.is_file() && !history_path(&edits).exists());
    assert!(!history_spare_path(&edits).exists());
}

/// Where the new place cannot be told, for it has a history of its own, the log of the
/// render says it.
#[test]
fn a_render_whose_history_did_not_come_along_says_so_in_its_log() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 5.0);
    app.editor.flush().unwrap();
    let new = Photo::new();
    std::fs::write(new.history_file(), "another\n").unwrap();
    let log = new.path.with_file_name("render.log");
    std::fs::write(&log, "rendered\n").unwrap();
    crate::jobs::take_the_history_along(Some(&photo.path), &new.path);
    let said = std::fs::read_to_string(&log).unwrap();
    assert!(said.starts_with("rendered\n"), "{said}");
    assert!(
        said.contains("did not come along") && said.contains("a history of its own"),
        "{said}"
    );
    assert_eq!(
        std::fs::read_to_string(new.history_file()).unwrap(),
        "another\n"
    );
}

/// Both files of a history went while the window was closed. Where the pixels of a layer lie
/// there still, the next opening says it, before anybody has done anything; and with the
/// setting off nothing is said.
#[test]
fn both_files_gone_while_the_window_was_closed_is_said() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 5.0);
    app.editor.flush().unwrap();
    drop(app);
    let kept = photo.dir.path().join("kept");
    std::fs::write(&kept, "pixels").unwrap();
    photo.history().freeze(&kept).unwrap();
    std::fs::remove_file(photo.history_file()).unwrap();
    std::fs::remove_file(history_spare_path(&photo.settings)).unwrap();
    let mut app = photo.open(&ctx);
    let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
    assert!(!said.contains("is gone") && app.editor.history.note.is_none());
    drop(app);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.global.contrast, 5.0);
    for contrast in [6.0, 7.0] {
        let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
        assert_eq!(
            said.matches("The history of this photograph is gone")
                .count(),
            1,
            "{said}"
        );
        hand(&mut app, &ctx, Contrast, contrast);
    }
}

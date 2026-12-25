//! After the independent review (lane qf-settings-stop): a settings file that
//! changed under Strehl, a side file that Put aside could not move, a line
//! that is no longer true, and the notices' words.
use super::*;

fn newer() -> Vec<u8> {
    let mut newer = serde_json::to_value(made()).unwrap();
    newer["version"] = 2.into();
    serde_json::to_vec_pretty(&newer).unwrap()
}

/// Settings another program wrote, which this build reads.
fn others() -> Vec<u8> {
    let mut recipe = made();
    recipe.global.contrast = 55.0;
    serde_json::to_vec_pretty(&recipe).unwrap()
}

/// Exposure and contrast on disk.
fn on_disk(photo: &Photo) -> (f32, f32) {
    let recipe: strehl_edit::DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap();
    (recipe.global.exposure, recipe.global.contrast)
}

/// The names in the photograph's folder that were put aside.
fn aside(photo: &Photo) -> Vec<String> {
    let mut names: Vec<String> = std::fs::read_dir(photo.path.parent().unwrap())
        .unwrap()
        .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
        .filter(|name| name.contains(".put-aside-"))
        .collect();
    names.sort();
    names
}

fn drawn(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64) -> egui::FullOutput {
    let mut output = None;
    for _ in 0..4 {
        *time += 0.05;
        output = Some(frame(app, ctx, *time, vec![]));
    }
    output.unwrap()
}

fn press(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64, label: &str) {
    let output = drawn(app, ctx, time);
    let at = find(&output, label)
        .or_else(|| find(&output, &label.to_uppercase()))
        .unwrap_or_else(|| panic!("{label} is not drawn: {:?}", texts(&output)));
    *time += 0.05;
    frame(app, ctx, *time, click(at.center()));
    // As the window does at every frame, also while a photograph loads.
    app.observe_edits(ctx);
    settle(app, ctx);
    app.observe_edits(ctx);
}

fn said(output: &egui::FullOutput, part: &str) -> bool {
    texts(output).iter().any(|(text, _)| text.contains(part))
}

/// The time a save waits gone by, and the save.
fn save(app: &mut StrehlApp, ctx: &egui::Context) {
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(app, ctx);
}

/// The photograph left, and opened again.
fn leave_and_return(app: &mut StrehlApp, ctx: &egui::Context) {
    app.editor.reset_document();
    settle(app, ctx);
    assert!(app.editor.loaded.is_some(), "{:?}", app.editor.error);
}

/// Another program's readable file is kept, the person is told that it
/// changed, and Read again shows it; Undo brings the person's changes back.
#[test]
fn a_file_changed_under_strehl_is_kept_and_read_again_shows_it() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let time = &mut 0.0;
    drawn(&mut app, &ctx, time);
    std::fs::write(&photo.settings, others()).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
    assert_eq!(app.editor.recipe.global.exposure, 1.25, "the change stays");
    let output = drawn(&mut app, &ctx, time);
    assert!(said(&output, "changed on disk"), "{:?}", texts(&output));
    press(&mut app, &ctx, time, "Read again");
    assert!(app.editor.settings_unread.is_none());
    assert_eq!(app.editor.recipe.global.contrast, 55.0);
    assert_eq!(app.editor.recipe.global.exposure, 0.5);
    save(&mut app, &ctx);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
    let output = drawn(&mut app, &ctx, time);
    assert!(
        !said(&output, "retained edit recipe"),
        "nothing is left over"
    );
    assert!(app.undo_edit(false), "the changes are one Undo away");
    save(&mut app, &ctx);
    assert_eq!(on_disk(&photo), (1.25, 20.0), "over a file that was read");
    assert_eq!(app.editor.error, None);
}

/// The photograph left and opened again: its changes are not put over the
/// other program's file by themselves, and Put aside keeps both.
#[test]
fn a_changed_file_is_kept_when_the_photograph_is_left_and_opened_again() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    std::fs::write(&photo.settings, others()).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    leave_and_return(&mut app, &ctx);
    save(&mut app, &ctx);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
    assert_eq!(app.editor.recipe.global.exposure, 1.25);
    app.editor.ensure_saved_on_close().unwrap();
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
    press(&mut app, &ctx, &mut 0.0, "Put aside");
    save(&mut app, &ctx);
    let names = aside(&photo);
    assert_eq!(names.len(), 1, "{names:?}");
    let kept = photo.path.with_file_name(&names[0]);
    assert_eq!(std::fs::read(kept).unwrap(), others());
    assert_eq!(on_disk(&photo), (1.25, 20.0));
    assert_eq!(app.editor.error, None);
}

/// The same with a lock at the save, and the other program's file written
/// while the photograph was away.
#[cfg(windows)]
#[test]
fn a_file_changed_after_a_lock_is_kept_when_the_photograph_is_opened_again() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let hold = held_open(&photo.settings);
    move_slider(&mut app, &ctx, 1.25);
    drop(hold);
    std::fs::write(&photo.settings, others()).unwrap();
    leave_and_return(&mut app, &ctx);
    save(&mut app, &ctx);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
}

/// A file written again with the same bytes, or taken away, stops nothing.
#[test]
fn the_same_bytes_and_a_file_taken_away_stop_nothing() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let same = std::fs::read(&photo.settings).unwrap();
    std::fs::write(&photo.settings, same).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(on_disk(&photo), (1.25, 20.0));
    std::fs::remove_file(&photo.settings).unwrap();
    move_slider(&mut app, &ctx, 1.5);
    assert_eq!(on_disk(&photo), (1.5, 20.0));
    assert!(app.editor.settings_unread.is_none());
}

/// Another Strehl's file renamed in while this one saves, over a file that
/// this window wrote itself: what the last compare leaves open. A compare
/// and a rename are two steps, so this is a share, not none.
#[test]
fn a_file_that_lands_during_a_save_is_seldom_lost() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let other = photo.settings.with_extension("other");
    let change = |app: &mut StrehlApp, i: u32| {
        let mut next = app.editor.recipe.clone();
        next.global.exposure = 0.001 * (i + 1) as f32;
        app.editor.replace(next).unwrap();
    };
    let mut took = Vec::new();
    for i in 0..20 {
        change(&mut app, i);
        let start = std::time::Instant::now();
        app.editor.flush().unwrap();
        took.push(start.elapsed());
    }
    took.sort();
    let rounds = 600;
    let mut span = took[10];
    let (mut refused, mut after, mut lost, mut held) = (0, 0, 0, 0);
    let mut mine = std::fs::read(&photo.settings).unwrap();
    for i in 0..rounds {
        std::fs::write(&photo.settings, &mine).unwrap();
        change(&mut app, 100 + i);
        std::fs::write(&other, newer()).unwrap();
        let (from, to) = (other.clone(), photo.settings.clone());
        // Spread over the time that the save before took.
        let wait = span.mul_f64(1.1 * f64::from(i * 7 % rounds) / f64::from(rounds));
        let start = std::time::Instant::now();
        let writer = std::thread::spawn(move || {
            while start.elapsed() < wait {
                std::hint::spin_loop();
            }
            std::fs::rename(&from, &to).is_ok()
        });
        let saved = app.editor.flush().is_ok();
        span = start.elapsed();
        let wrote = writer.join().unwrap();
        let now = std::fs::read(&photo.settings).unwrap();
        match (wrote, saved, now == newer()) {
            (false, _, _) => held += 1,
            (true, false, true) => refused += 1,
            (true, true, true) => after += 1,
            (true, true, false) => lost += 1,
            (true, false, false) => panic!("refused, and yet written over"),
        }
        if saved {
            mine = serde_json::to_vec_pretty(&app.editor.recipe).unwrap();
        }
    }
    println!(
        "a save takes {:?}; of {rounds}: refused {refused}, the other came after {after}, \
         LOST {lost}, the other could not write {held}",
        took[10]
    );
    assert!(refused > 0, "the compare was never met");
    assert!(lost * 5 < rounds, "lost {lost} of {rounds}");
}

/// "Saving previous photo edits: not saved" goes when all is saved.
#[cfg(windows)]
#[test]
fn a_line_that_is_no_longer_true_goes() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let hold = held_open(&photo.settings);
    move_slider(&mut app, &ctx, 1.25);
    leave_and_return(&mut app, &ctx);
    let line = app.editor.error.clone().unwrap();
    assert!(line.starts_with("Saving previous photo edits"), "{line}");
    drop(hold);
    press(&mut app, &ctx, &mut 0.0, "Read again");
    save(&mut app, &ctx);
    assert_eq!(on_disk(&photo), (1.25, 20.0));
    assert_eq!(app.editor.error, None);
}

/// Relief's file held at Put aside: it stays, and never comes back with the
/// new settings, also when Strehl was closed in between.
#[cfg(windows)]
#[test]
fn a_side_file_that_stayed_is_never_used_with_the_new_settings() {
    for closed_between in [false, true] {
        let photo = Photo::new();
        std::fs::write(&photo.settings, newer()).unwrap();
        let relief = strehl_edit::relief_path(&photo.settings);
        let bytes = serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(0.5)).unwrap();
        std::fs::write(&relief, &bytes).unwrap();
        let ctx = context();
        let mut app = photo.open(&ctx);
        let hold = held_open(&relief);
        press(&mut app, &ctx, &mut 0.0, "Put aside");
        let name = relief.file_name().unwrap().to_string_lossy().into_owned();
        let notice = app.edit_pane.develop.notice.clone().unwrap();
        assert!(notice.contains(&name), "{notice}");
        if closed_between {
            app = photo.open(&ctx);
        }
        // While it is held nothing is saved: with new settings it would be used.
        move_slider(&mut app, &ctx, 1.25);
        assert!(!photo.settings.exists());
        let why = app.editor.error.clone().unwrap();
        assert!(why.contains(&name), "{why}");
        drop(hold);
        move_slider(&mut app, &ctx, 1.5);
        assert_eq!(on_disk(&photo), (1.5, 0.0));
        assert_eq!(app.editor.error, None);
        assert!(app.editor.relief_held.is_none(), "Relief can be set again");
        assert!(!relief.exists());
        let kept: Vec<_> = aside(&photo)
            .into_iter()
            .filter(|n| n.starts_with(name.trim_end_matches(".json")))
            .collect();
        assert_eq!(kept.len(), 1, "{kept:?}");
        let kept = relief.with_file_name(&kept[0]);
        assert_eq!(std::fs::read(kept).unwrap(), bytes);
        leave_and_return(&mut app, &ctx);
        assert_eq!(app.editor.recipe.relief, 0.0);
        assert!(app.editor.warnings.is_empty(), "{:?}", app.editor.warnings);
    }
}

#[test]
fn the_notice_names_every_file_that_was_put_aside() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, newer()).unwrap();
    let mut files = vec![
        strehl_edit::ground_spots_path(&photo.settings),
        strehl_edit::relief_path(&photo.settings),
        strehl_edit::plate_path(&photo.settings),
        strehl_edit::key_areas_path(&photo.settings),
    ];
    for file in &files {
        std::fs::write(file, b"a newer one").unwrap();
    }
    files.push(photo.settings.clone());
    let ctx = context();
    let mut app = photo.open(&ctx);
    press(&mut app, &ctx, &mut 0.0, "Put aside");
    let notice = app.edit_pane.develop.notice.clone().unwrap();
    for file in &files {
        let name = file.file_name().unwrap().to_string_lossy().into_owned();
        assert!(notice.contains(&name), "{name} is not in: {notice}");
    }
    let names = aside(&photo);
    assert_eq!(names.len(), 5);
    for name in &names {
        assert!(notice.contains(name), "{name} is not in: {notice}");
    }
}

#[test]
fn an_empty_file_is_said_in_plain_words() {
    for bytes in [&b""[..], b" \r\n"] {
        let photo = Photo::new();
        std::fs::write(&photo.settings, bytes).unwrap();
        let ctx = context();
        let app = photo.open(&ctx);
        assert_eq!(app.editor.settings_unread.unwrap().why, "it is empty");
    }
}

/// "Save look..." is refused with the reason, and no name is asked for.
#[test]
fn a_look_is_refused_with_the_reason() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, newer()).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    app.edit_pane.develop.panel.groups = [false; 6];
    app.edit_pane.develop.panel.groups[3] = true;
    let time = &mut 0.0;
    for _ in 0..40 {
        app.poll_editing(&ctx);
        // The saved looks stand below: scroll the inspector down.
        *time += 0.05;
        let wheel = egui::Event::MouseWheel {
            unit: egui::MouseWheelUnit::Point,
            delta: egui::vec2(0.0, -400.0),
            modifiers: Default::default(),
        };
        let at = egui::pos2(SIZE.x - 150.0, SIZE.y * 0.6);
        frame(
            &mut app,
            &ctx,
            *time,
            vec![egui::Event::PointerMoved(at), wheel],
        );
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    press(&mut app, &ctx, time, "Save look…");
    let output = drawn(&mut app, &ctx, time);
    assert!(find(&output, "Name this look").is_none(), "a name is asked");
    assert!(said(&output, "No look was saved"), "{:?}", texts(&output));
}

/// A queued stack reads the settings of a photograph that is not open: one
/// whose folder is away has not lost them.
#[test]
fn a_photograph_that_is_away_is_not_without_settings() {
    let photo = Photo::new();
    let read = |path: &Path| crate::edit_workspace::read_saved_edits(path, &mut Vec::new());
    assert_eq!(read(&photo.path).unwrap(), Some(made()));
    let away = photo.dir.path().join("away");
    std::fs::rename(photo.path.parent().unwrap(), &away).unwrap();
    let error = read(&photo.path).unwrap_err().to_string();
    assert!(error.contains("folder could not be reached"), "{error}");
    std::fs::remove_file(away.join(photo.settings.file_name().unwrap())).unwrap();
    std::fs::rename(&away, photo.path.parent().unwrap()).unwrap();
    assert_eq!(read(&photo.path).unwrap(), None, "none, and shown so");
}

/// A close that could save nowhere says so; the line goes once all is saved.
#[cfg(windows)]
#[test]
fn the_line_of_a_close_that_could_not_save_goes() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let blocked = photo.dir.path().join("blocked");
    std::fs::write(&blocked, b"not a folder").unwrap();
    app.editor.recovery_root = Some(blocked.join("recovery"));
    let hold = held_open(&photo.settings);
    move_slider(&mut app, &ctx, 1.25);
    app.close_after_presets = true;
    app.handle_close(&ctx);
    let line = app.editor.error.clone().unwrap();
    assert!(line.starts_with("Edits could not be saved"), "{line}");
    drop(hold);
    move_slider(&mut app, &ctx, 1.5);
    assert_eq!(on_disk(&photo), (1.5, 20.0));
    assert_eq!(app.editor.error, None);
}

/// Another window's Relief renamed in while a save that changes Relief runs:
/// the side files are compared again too, last right before their rename.
#[test]
fn a_side_file_that_lands_during_a_save_is_seldom_lost() {
    let photo = Photo::new();
    let relief = strehl_edit::relief_path(&photo.settings);
    let other = photo.settings.with_extension("other");
    let bytes = |value| serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(value)).unwrap();
    let theirs = bytes(0.9);
    let ctx = context();
    let mut app = photo.open(&ctx);
    let mut mine: Option<Vec<u8>> = None;
    let mut span = std::time::Duration::from_millis(6);
    let (mut refused, mut after, mut lost) = (0, 0, 0);
    let rounds = 600;
    for i in 0..rounds {
        match &mine {
            Some(bytes) => std::fs::write(&relief, bytes).unwrap(),
            None => {
                let _ = std::fs::remove_file(&relief);
            }
        }
        let value = 0.1 + 0.001 * i as f32;
        let mut next = app.editor.recipe.clone();
        next.relief = value;
        app.editor.replace(next).unwrap();
        std::fs::write(&other, &theirs).unwrap();
        let (from, to) = (other.clone(), relief.clone());
        let wait = span.mul_f64(f64::from(i * 7 % rounds) / f64::from(rounds));
        let start = std::time::Instant::now();
        let writer = std::thread::spawn(move || {
            while start.elapsed() < wait {
                std::hint::spin_loop();
            }
            std::fs::rename(&from, &to).is_ok()
        });
        let saved = app.editor.flush();
        span = start.elapsed();
        let wrote = writer.join().unwrap();
        let kept = std::fs::read(&relief).unwrap() == theirs;
        match (wrote, &saved, kept) {
            (true, Err(why), true) => {
                refused += 1;
                let why = why.to_string();
                assert!(why.contains("by another program"), "{why}");
            }
            (true, Err(why), false) => panic!("refused, and yet written over: {why}"),
            (true, Ok(()), true) => after += 1,
            (true, Ok(()), false) => lost += 1,
            (false, ..) => {}
        }
        if saved.is_ok() {
            mine = Some(bytes(value));
        }
    }
    println!("Relief of {rounds}: refused {refused}, came after {after}, LOST {lost}");
    assert!(lost * 5 < rounds, "lost {lost} of {rounds}");
}

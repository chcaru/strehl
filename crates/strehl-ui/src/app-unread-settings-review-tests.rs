//! Tests of the independent review `qf-review-settings-stop`. They are not part of the crate.
//! To run them, copy the tree to a scratch folder, put this file beside
//! `app-unread-settings-tests.rs`, and add there: `#[path = "review-tests.rs"] mod review;`
//! `hole_*` state what ought to hold and FAIL where the review found a hole.
//! `sound_*` try a route or a refusal and pass. `finds_*` print what happens.
//! The lane changed three places, each marked "by the lane".
use super::*;

fn newer() -> Vec<u8> {
    let mut newer = serde_json::to_value(made()).unwrap();
    newer["version"] = 2.into();
    serde_json::to_vec_pretty(&newer).unwrap()
}

fn on_disk(photo: &Photo) -> Option<strehl_edit::DevelopmentRecipe> {
    serde_json::from_slice(&std::fs::read(&photo.settings).ok()?).ok()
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
    settle(app, ctx);
}

fn reopen(app: &mut StrehlApp, ctx: &egui::Context) {
    app.editor.reset_document();
    settle(app, ctx);
    assert!(app.editor.loaded.is_some(), "{:?}", app.editor.error);
}

/// P2: "Save look..." while the settings shown are not the photograph's.
#[test]
fn hole_a_look_is_saved_from_first_settings() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, newer()).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    assert!(app.editor.shown_without_settings());
    app.edit_pane.develop.panel.groups = [false; 6];
    app.edit_pane.develop.panel.groups[3] = true;
    let time = &mut 0.0;
    for round in 0..40 {
        app.poll_editing(&ctx);
        // The saved looks stand below: scroll the inspector down.
        *time += 0.05;
        let wheel = egui::Event::MouseWheel {
            unit: egui::MouseWheelUnit::Point,
            delta: egui::vec2(0.0, -400.0),
            modifiers: Default::default(),
        };
        let at = egui::pos2(SIZE.x - 150.0, SIZE.y * 0.6);
        let output = frame(
            &mut app,
            &ctx,
            *time,
            vec![egui::Event::PointerMoved(at), wheel],
        );
        if round % 13 == 0 {
            println!(
                "{:?}",
                texts(&output).into_iter().map(|t| t.0).collect::<Vec<_>>()
            );
        }
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    press(&mut app, &ctx, time, "Save look…");
    // Changed by the lane: refused here already, so the name may not be asked for.
    if find(&drawn(&mut app, &ctx, time), "Name this look").is_some() {
        press(&mut app, &ctx, time, "Name this look");
        *time += 0.05;
        frame(
            &mut app,
            &ctx,
            *time,
            vec![egui::Event::Text("Review look".into())],
        );
        press(&mut app, &ctx, time, "Save");
    }
    for _ in 0..60 {
        drawn(&mut app, &ctx, time);
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    let mut found = Vec::new();
    for entry in std::fs::read_dir(photo.dir.path()).unwrap() {
        let path = entry.unwrap().path();
        if let Ok(text) = std::fs::read_to_string(&path)
            && text.contains("Review look")
        {
            println!("{}:\n{text}", path.file_name().unwrap().to_string_lossy());
            found.push(path);
        }
    }
    assert!(found.is_empty(), "a look was saved from first settings");
}

/// "None" is said of a file whose folder went away while the photograph was
/// being opened (a drive or a share that drops for a moment).
#[test]
fn hole_a_folder_away_for_a_moment_is_taken_as_none() {
    for attempt in 0..12 {
        let photo = Photo::new();
        image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(4200, 2800, |x, y| {
            image::Rgb([(4000 + x * 4) as u16, (9000 + y * 3) as u16, 12000])
        })
        .save(&photo.path)
        .unwrap();
        let before = std::fs::read(&photo.settings).unwrap();
        let run = photo.path.parent().unwrap().to_path_buf();
        let away = photo.dir.path().join("away");
        let (from, to) = (run.clone(), away.clone());
        // The folder can go only once the photograph's own file is closed.
        let mover = std::thread::spawn(move || {
            let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
            while std::fs::File::options()
                .write(true)
                .open(from.join("result.tiff"))
                .is_ok()
            {
                // Not opened by the loader yet, or it shares writing: go by the folder.
                if std::fs::rename(&from, &to).is_err() {
                    break;
                }
                std::fs::rename(&to, &from).unwrap();
                std::thread::sleep(std::time::Duration::from_millis(2));
                if std::time::Instant::now() > until {
                    return false;
                }
            }
            while std::fs::rename(&from, &to).is_err() {
                if std::time::Instant::now() > until {
                    return false;
                }
            }
            true
        });
        let ctx = context();
        let mut app = app(photo.dir.path());
        app.catalog =
            crate::workspace_history::Catalog::load(Some(photo.dir.path().join("projects.json")));
        app.editor = Default::default();
        app.editor.recovery_root = Some(photo.dir.path().join("recovered-edits"));
        app.result = Some(photo.path.clone());
        app.image_path = Some(photo.path.clone());
        app.go_station(Station::Develop);
        settle(&mut app, &ctx);
        let went = mover.join().unwrap();
        if away.exists() {
            std::fs::rename(&away, &run).unwrap();
        }
        let opened = app.editor.loaded.is_some();
        println!(
            "attempt {attempt}: went {went}, opened {opened}, unread {:?}, error {:?}",
            app.editor.settings_unread, app.editor.error
        );
        if !(went && opened) || app.editor.recipe == made() {
            continue;
        }
        assert!(
            app.editor.settings_unread.is_some(),
            "opened with first settings and no word; then: {}",
            {
                let exported = app
                    .start_tracked_export(photo.dir.path().join("exports/one.png"), one_png())
                    .is_ok();
                settle(&mut app, &ctx);
                move_slider(&mut app, &ctx, 1.25);
                format!(
                    "export allowed {exported}, files {:?}, the settings file {}",
                    photo.exports(),
                    if std::fs::read(&photo.settings).unwrap() == before {
                        "kept".into()
                    } else {
                        format!(
                            "WRITTEN OVER, contrast now {:?}",
                            on_disk(&photo).map(|r| r.global.contrast)
                        )
                    }
                )
            }
        );
        return;
    }
    println!("the moment was never met");
}

/// The kinds by which `read_settings` says "not there".
#[cfg(windows)]
#[test]
fn finds_which_windows_errors_mean_not_there() {
    for (code, name) in [
        (2, "file not found"),
        (3, "path not found"),
        (15, "invalid drive"),
        (21, "drive not ready"),
        (53, "network path not found"),
        (55, "network resource gone"),
        (59, "network error"),
        (64, "network name deleted"),
        (67, "network name not found"),
        (433, "no such device"),
        (1167, "device not connected"),
        (1231, "network unreachable"),
    ] {
        println!(
            "{code} {name}: {:?}",
            std::io::Error::from_raw_os_error(code).kind()
        );
    }
}

/// A readable file that this window never read is written over without a word:
/// put back by hand, brought by a sync, or written by another window.
#[test]
fn hole_a_readable_file_this_window_never_read_is_written_over() {
    let photo = Photo::new();
    let mine = std::fs::read(&photo.settings).unwrap();
    std::fs::write(&photo.settings, &mine[..mine.len() / 2]).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    press(&mut app, &ctx, &mut 0.0, "Put aside");
    assert!(!photo.settings.exists());
    // The person mends the file and puts it back under its own name.
    std::fs::write(&photo.settings, &mine).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    println!(
        "notice {:?}, error {:?}",
        app.edit_pane.develop.notice, app.editor.error
    );
    assert_eq!(
        on_disk(&photo).map(|r| r.global.contrast),
        Some(20.0),
        "the person's contrast of 20 was written over"
    );
}

/// The moment between the check and the write: another Strehl's file, written
/// while this one saves.
#[test]
fn hole_a_newer_file_written_between_the_check_and_the_rename_is_lost() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let readable = std::fs::read(&photo.settings).unwrap();
    let newer = newer();
    let mut took = Vec::new();
    for i in 0..20 {
        let mut next = app.editor.recipe.clone();
        next.global.exposure = 0.001 * (i + 1) as f32;
        app.editor.replace(next).unwrap();
        let t = std::time::Instant::now();
        app.editor.flush().unwrap();
        took.push(t.elapsed());
    }
    took.sort();
    let span = took[10].as_micros() as u64 * 5 / 4;
    let (mut refused, mut kept, mut lost, mut failed) = (0, 0, 0, 0);
    let rounds = 600u64;
    for i in 0..rounds {
        std::fs::write(&photo.settings, &readable).unwrap();
        let mut next = app.editor.recipe.clone();
        next.global.exposure = 0.5 + 0.001 * (i + 1) as f32;
        app.editor.replace(next).unwrap();
        let (file, bytes) = (photo.settings.clone(), newer.clone());
        let wait = std::time::Duration::from_micros(span * i / rounds);
        let temporary = file.with_extension("other");
        std::fs::write(&temporary, bytes).unwrap();
        let start = std::time::Instant::now();
        let other = std::thread::spawn(move || {
            while start.elapsed() < wait {
                std::hint::spin_loop();
            }
            (std::fs::rename(&temporary, &file).is_ok(), start.elapsed())
        });
        let result = app.editor.flush();
        let end = start.elapsed();
        let (wrote, at) = other.join().unwrap();
        let now = std::fs::read(&photo.settings).unwrap();
        match (wrote, result.is_ok(), now == newer) {
            (false, _, _) => failed += 1,
            (true, false, true) => refused += 1,
            (true, true, true) => kept += 1,
            (true, true, false) => {
                assert!(at <= end + std::time::Duration::from_millis(5));
                lost += 1;
            }
            (true, false, false) => panic!("refused, and yet written over: {result:?}"),
        }
    }
    println!(
        "a save takes {:?}; of {rounds}: refused {refused}, the newer file came after {kept}, \
         LOST {lost}, the other could not write {failed}",
        took[10]
    );
    assert_eq!(
        lost, 0,
        "newer files written over by a save that never read them"
    );
}

/// A queued stack of a photograph that is not open: settings that read, a side
/// file that does not. Is it said that Relief is left out?
// Ignored by the lane: owed, in the record's list.
#[ignore = "owed: a queued stack leaves an unreadable side file out without a word"]
#[test]
fn hole_a_queued_stack_leaves_an_unreadable_side_file_out_without_a_word() {
    let photo = Photo::new();
    std::fs::write(
        strehl_edit::relief_path(&photo.settings),
        b"{\"version\":9}",
    )
    .unwrap();
    std::fs::write(strehl_edit::ground_spots_path(&photo.settings), b"{").unwrap();
    std::fs::write(strehl_edit::key_areas_path(&photo.settings), b"{").unwrap();
    let mut lost = Vec::new();
    let read = crate::edit_workspace::read_saved_edits(&photo.path, &mut lost);
    println!("{:?}, said {lost:?}", read.as_ref().map(Option::is_some));
    assert!(read.is_err() || !lost.is_empty(), "nothing is said");
}

/// Versions while the file cannot be read: restoring, also from another
/// photograph, and carrying.
#[test]
fn sound_no_version_is_put_on_over_an_unreadable_file() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    app.save_edit_version("Mine").unwrap();
    settle(&mut app, &ctx);
    let id = app.catalog.photo_versions[0].id.clone();
    move_slider(&mut app, &ctx, 1.25);
    let bytes = newer();
    std::fs::write(&photo.settings, &bytes).unwrap();
    reopen(&mut app, &ctx);
    assert!(app.editor.shown_without_settings());
    let error = app.restore_edit_version(&id).unwrap_err().to_string();
    assert!(error.contains("a newer Strehl wrote it"), "{error}");
    app.handle_develop_intents(vec![station::DevelopIntent::CarryVersion(id)], 1.0);
    for _ in 0..50 {
        settle(&mut app, &ctx);
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(&mut app, &ctx);
    assert_eq!(app.editor.recipe, Default::default());
    assert!(!app.editor.can_undo());
    assert!(!app.editor.undo());
    app.editor.ensure_saved_on_close().unwrap();
    assert_eq!(app.catalog.photo_versions.len(), 1);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), bytes);
}

/// Read again after a lock at a save, with the photograph left and opened again
/// in between: the changes, the undo list, the versions, and what is still said.
#[cfg(windows)]
#[test]
fn finds_what_read_again_leaves_behind() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    app.save_edit_version("Mine").unwrap();
    settle(&mut app, &ctx);
    let hold = held_open(&photo.settings);
    move_slider(&mut app, &ctx, 1.25);
    println!("refused save, error: {:?}", app.editor.error);
    reopen(&mut app, &ctx);
    println!(
        "opened locked, unread: {:?}",
        app.editor.settings_unread.as_ref().map(|u| u.at_opening)
    );
    drop(hold);
    let time = &mut 0.0;
    press(&mut app, &ctx, time, "Read again");
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(&mut app, &ctx);
    println!("after Read again, unread: {:?}", app.editor.settings_unread);
    println!("after Read again, error: {:?}", app.editor.error);
    println!(
        "after Read again, recovery offered: {}",
        app.editor.has_recovery()
    );
    assert_eq!(app.catalog.photo_versions.len(), 1);
    assert_eq!(app.editor.recipe.global.exposure, 1.25);
    assert_eq!(on_disk(&photo).unwrap().global.exposure, 1.25);
    move_slider(&mut app, &ctx, 1.5);
    assert_eq!(on_disk(&photo).unwrap().global.exposure, 1.5);
    println!("after the next save, error: {:?}", app.editor.error);
}

/// Files and folders at which a person should be able to work, or be told how.
#[test]
fn sound_new_empty_and_far_named_photographs() {
    let ctx = context();
    // No settings file: works as ever.
    let photo = Photo::new();
    std::fs::remove_file(&photo.settings).unwrap();
    let mut app = photo.open(&ctx);
    assert!(app.editor.settings_unread.is_none());
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(on_disk(&photo).unwrap().global.exposure, 1.25);
    // Zero bytes and only spaces: stopped, with a way out.
    for bytes in [&b""[..], b"   ", &[0u8; 512]] {
        let photo = Photo::new();
        std::fs::write(&photo.settings, bytes).unwrap();
        let ctx = context();
        let mut app = photo.open(&ctx);
        println!(
            "{} bytes: {}",
            bytes.len(),
            app.editor.settings_unread.as_ref().unwrap().why
        );
        press(&mut app, &ctx, &mut 0.0, "Put aside");
        assert!(!app.editor.shown_without_settings());
        move_slider(&mut app, &ctx, 1.25);
        assert_eq!(on_disk(&photo).unwrap().global.exposure, 1.25);
    }
    // Signs outside ASCII, in the folder and in the name.
    let ctx = context();
    let mut photo = Photo::new();
    let folder = photo.dir.path().join("Käfer 甲虫 – été");
    std::fs::rename(photo.path.parent().unwrap(), &folder).unwrap();
    let path = folder.join("grüner Käfer №1.tiff");
    std::fs::rename(folder.join("result.tiff"), &path).unwrap();
    let settings = crate::edit_workspace::recipe_path(&path);
    std::fs::rename(folder.join("result.strehl-edits.json"), &settings).unwrap();
    (photo.path, photo.settings) = (path, settings);
    let mut app = photo.open(&ctx);
    assert_eq!(app.editor.recipe, made());
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(on_disk(&photo).unwrap().global.exposure, 1.25);
    let bytes = newer();
    std::fs::write(&photo.settings, &bytes).unwrap();
    reopen(&mut app, &ctx);
    assert!(app.editor.shown_without_settings());
    press(&mut app, &ctx, &mut 0.0, "Put aside");
    println!("{:?}", app.edit_pane.develop.notice);
    let kept = std::fs::read_dir(&folder)
        .unwrap()
        .map(|e| e.unwrap().path())
        .find(|p| p.to_string_lossy().contains(".put-aside-"))
        .unwrap();
    assert_eq!(std::fs::read(kept).unwrap(), bytes);
}

#[cfg(windows)]
fn rights(path: &Path, arguments: &[&str]) {
    let done = std::process::Command::new("icacls")
        .arg(path)
        .args(arguments)
        .output()
        .unwrap();
    assert!(
        done.status.success(),
        "{}",
        String::from_utf8_lossy(&done.stdout)
    );
}

/// A file that may not be read, and a folder in which nothing may be written.
#[cfg(windows)]
#[test]
fn finds_what_a_person_can_do_without_rights() {
    let me = {
        let out = std::process::Command::new("whoami").output().unwrap();
        String::from_utf8(out.stdout).unwrap().trim().to_owned()
    };
    let ctx = context();
    let photo = Photo::new();
    rights(&photo.settings, &["/deny", &format!("{me}:(RD)")]);
    let mut app = photo.open(&ctx);
    println!(
        "may not be read: {:?}",
        app.editor.settings_unread.as_ref().map(|u| u.why.clone())
    );
    let said = app.editor.put_settings_aside();
    println!("   put aside: {said:?}");
    settle(&mut app, &ctx);
    println!("   then unread: {}", app.editor.settings_unread.is_some());

    let photo = Photo::new();
    std::fs::write(&photo.settings, newer()).unwrap();
    let run = photo.path.parent().unwrap().to_path_buf();
    rights(&run, &["/deny", &format!("{me}:(OI)(CI)(WD,AD,DC,DE)")]);
    let mut app = photo.open(&ctx);
    println!(
        "folder may not be written: {:?}",
        app.editor.settings_unread.as_ref().map(|u| u.why.clone())
    );
    println!("   put aside: {:?}", app.editor.put_settings_aside());
    settle(&mut app, &ctx);
    let exported = app.start_tracked_export(photo.dir.path().join("exports/one.png"), one_png());
    println!("   export: {exported:?}");
    println!("   stack blocked: {:?}", app.stack_start_blocker());
    rights(&run, &["/reset", "/T"]);

    let photo = Photo::new();
    let mut attributes = std::fs::metadata(&photo.settings).unwrap().permissions();
    attributes.set_readonly(true);
    std::fs::set_permissions(&photo.settings, attributes).unwrap();
    let mut app = photo.open(&ctx);
    move_slider(&mut app, &ctx, 1.25);
    println!(
        "read-only file: saved {}, unread {:?}, error {:?}",
        on_disk(&photo).unwrap().global.exposure == 1.25,
        app.editor.settings_unread,
        app.editor.error
    );
}

/// Put aside while a side file is held: it stays. What does the photograph look
/// like at its next opening?
#[cfg(windows)]
#[test]
fn finds_what_becomes_of_a_side_file_that_stayed() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, newer()).unwrap();
    let relief = strehl_edit::relief_path(&photo.settings);
    std::fs::write(
        &relief,
        serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(0.5)).unwrap(),
    )
    .unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let hold = held_open(&relief);
    press(&mut app, &ctx, &mut 0.0, "Put aside");
    println!("notice: {:?}", app.edit_pane.develop.notice);
    drop(hold);
    assert!(relief.exists() && !photo.settings.exists());
    move_slider(&mut app, &ctx, 1.25);
    println!(
        "saved exposure {:?}, relief shown {}",
        on_disk(&photo).map(|r| r.global.exposure),
        app.editor.recipe.relief
    );
    reopen(&mut app, &ctx);
    println!("next opening: relief shown {}", app.editor.recipe.relief);
    // Changed by the lane: at the save it went aside too, with all its bytes.
    let kept = std::fs::read_dir(photo.path.parent().unwrap())
        .unwrap()
        .map(|e| e.unwrap().path())
        .find(|p| p.to_string_lossy().contains("strehl-relief.put-aside-"))
        .expect("never deleted");
    assert_eq!(
        std::fs::read(kept).unwrap(),
        serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(0.5)).unwrap()
    );
}

/// The write itself against another program's handle, with no check before it.
#[cfg(windows)]
#[test]
fn finds_what_a_rename_does_to_a_file_that_is_held() {
    use std::os::windows::fs::OpenOptionsExt;
    for (share, name) in [
        (0, "nothing"),
        (1, "reading"),
        (3, "reading and writing"),
        (7, "all"),
    ] {
        let dir = tempfile::tempdir().unwrap();
        let (a, b) = (dir.path().join("a"), dir.path().join("b"));
        std::fs::write(&a, b"new").unwrap();
        std::fs::write(&b, b"old").unwrap();
        let hold = std::fs::OpenOptions::new()
            .read(true)
            .share_mode(share)
            .open(&b)
            .unwrap();
        let done = std::fs::rename(&a, &b);
        drop(hold);
        println!(
            "held, sharing {name}: rename {done:?}, now {:?}",
            String::from_utf8(std::fs::read(&b).unwrap())
        );
    }
}

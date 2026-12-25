//! Second look of the review `qf-review-settings-stop`, at bcd134cd6. Not part of the crate.
//! To run: in a copy of the tree, put this file beside `app-unread-settings-tests.rs` and add
//! there: `#[path = "review-tests-2.rs"] mod second;`
//! In that copy `save_current_look` was made `pub(crate)`.
//! `again_*` are new cases of the four blockers and must pass. `finds_*` print what happens.
use super::*;
use std::time::{Duration, Instant};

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

fn shown(app: &StrehlApp) -> (f32, f32) {
    let global = &app.editor.recipe.global;
    (global.exposure, global.contrast)
}

fn names(photo: &Photo) -> Vec<String> {
    let mut names: Vec<String> = std::fs::read_dir(photo.path.parent().unwrap())
        .unwrap()
        .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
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
    app.observe_edits(ctx);
    settle(app, ctx);
    app.observe_edits(ctx);
}

/// The longer lines drawn, which are the notices and the errors.
fn lines(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64) -> Vec<String> {
    texts(&drawn(app, ctx, time))
        .into_iter()
        .map(|t| t.0)
        .filter(|t| t.len() > 60)
        .collect()
}

fn save(app: &mut StrehlApp, ctx: &egui::Context) {
    app.editor.changed = Some(Instant::now() - Duration::from_secs(1));
    settle(app, ctx);
}

fn leave_and_return(app: &mut StrehlApp, ctx: &egui::Context) {
    app.editor.reset_document();
    settle(app, ctx);
    assert!(app.editor.loaded.is_some(), "{:?}", app.editor.error);
}

fn relief_bytes(value: f32) -> Vec<u8> {
    serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(value)).unwrap()
}

/// A drive letter for a scratch folder, given up when it is dropped.
#[cfg(windows)]
struct Letter(String);

#[cfg(windows)]
impl Letter {
    fn free() -> Self {
        let letter = "RSTUVWXYZ"
            .chars()
            .map(|c| format!("{c}:"))
            .find(|l| !Path::new(&format!("{l}\\")).exists())
            .unwrap();
        Self(letter)
    }

    fn there(&self, folder: &Path) {
        let done = std::process::Command::new("subst")
            .arg(&self.0)
            .arg(folder)
            .status()
            .unwrap();
        assert!(done.success());
    }

    fn gone(&self) {
        let _ = std::process::Command::new("subst")
            .args([&self.0, "/D"])
            .status();
    }
}

#[cfg(windows)]
impl Drop for Letter {
    fn drop(&mut self) {
        self.gone();
    }
}

/// Blocker 1: the drive letter goes while the photograph is being read, and
/// again at a save, when another program's settings come back with it.
#[cfg(windows)]
#[test]
fn again_a_drive_letter_that_goes_is_not_none() {
    let mut met = 0;
    for wait in [20, 60, 120, 200, 300, 450, 650, 900] {
        let mut photo = Photo::new();
        image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(4200, 2800, |x, y| {
            image::Rgb([(4000 + x * 4) as u16, (9000 + y * 3) as u16, 12000])
        })
        .save(&photo.path)
        .unwrap();
        let before = std::fs::read(&photo.settings).unwrap();
        let real = photo.settings.clone();
        let run = photo.path.parent().unwrap().to_path_buf();
        let letter = Letter::free();
        letter.there(&run);
        photo.path = PathBuf::from(format!("{}\\result.tiff", letter.0));
        photo.settings = crate::edit_workspace::recipe_path(&photo.path);
        assert!(photo.settings.exists());
        let ctx = context();
        let mut app = app(photo.dir.path());
        app.catalog =
            crate::workspace_history::Catalog::load(Some(photo.dir.path().join("projects.json")));
        app.editor = Default::default();
        app.editor.recovery_root = Some(photo.dir.path().join("recovered-edits"));
        app.result = Some(photo.path.clone());
        app.image_path = Some(photo.path.clone());
        app.go_station(Station::Develop);
        app.poll_editing(&ctx);
        std::thread::sleep(Duration::from_millis(wait));
        let loading = app.editor.loading.is_some();
        letter.gone();
        settle(&mut app, &ctx);
        println!(
            "gone after {wait} ms: loading then {loading}, opened {}, unread {:?}, error {:?}",
            app.editor.loaded.is_some(),
            app.editor.settings_unread.as_ref().map(|u| u.why.clone()),
            app.editor.error
        );
        if app.editor.loaded.is_none() || app.editor.recipe == made() {
            continue;
        }
        met += 1;
        assert!(
            app.editor.shown_without_settings(),
            "first settings, no word"
        );
        let target = photo.dir.path().join("exports/one.png");
        assert!(app.start_tracked_export(target, one_png()).is_err());
        assert!(app.save_current_look().is_err());
        letter.there(&run);
        move_slider(&mut app, &ctx, 1.25);
        app.editor.ensure_saved_on_close().unwrap();
        assert_eq!(std::fs::read(&real).unwrap(), before);
        assert!(photo.exports().is_empty());
        press(&mut app, &ctx, &mut 0.0, "Read again");
        assert_eq!(app.editor.recipe, made());
        move_slider(&mut app, &ctx, 1.25);
        assert_eq!(on_disk(&photo), (1.25, 20.0));
        // Gone at a save; it comes back with another program's settings.
        letter.gone();
        move_slider(&mut app, &ctx, 1.5);
        println!("   gone at a save: {:?}", app.editor.error);
        std::fs::write(&real, others()).unwrap();
        letter.there(&run);
        move_slider(&mut app, &ctx, 1.75);
        println!("   back, another file: {:?}", app.editor.error);
        assert_eq!(std::fs::read(&real).unwrap(), others());
        assert_eq!(shown(&app), (1.75, 20.0));
    }
    assert!(met > 0, "the moment was never met");
}

/// Blocker 1: the folder goes and comes all the time while a queue reads the
/// settings. "None" for a file that never left its folder is the fault.
#[test]
fn finds_how_often_a_flapping_folder_is_none() {
    let photo = Photo::new();
    let run = photo.path.parent().unwrap().to_path_buf();
    let away = photo.dir.path().join("away");
    let stop = std::sync::Arc::new(std::sync::atomic::AtomicBool::new(false));
    let (from, to, ended) = (run.clone(), away.clone(), stop.clone());
    let mover = std::thread::spawn(move || {
        let mut times = 0u32;
        while !ended.load(std::sync::atomic::Ordering::Relaxed) {
            if std::fs::rename(&from, &to).is_ok() {
                times += 1;
                while std::fs::rename(&to, &from).is_err() {}
            }
        }
        times
    });
    let (mut none, mut some, mut refused) = (0u32, 0u32, 0u32);
    let until = Instant::now() + Duration::from_secs(6);
    while Instant::now() < until {
        match crate::edit_workspace::read_saved_edits(&photo.path, &mut Vec::new()) {
            Ok(None) => none += 1,
            Ok(Some(_)) => some += 1,
            Err(_) => refused += 1,
        }
    }
    stop.store(true, std::sync::atomic::Ordering::Relaxed);
    let times = mover.join().unwrap();
    println!("the folder went {times} times: none {none}, read {some}, refused {refused}");
}

/// Blocker 1, the other way round: a photograph without settings, whose folder
/// is away at the second look only. It is called unread; is there a way on?
#[test]
fn again_a_new_photograph_called_unread_has_a_way_on() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, b"").unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    assert!(app.editor.shown_without_settings());
    std::fs::remove_file(&photo.settings).unwrap();
    println!("put aside: {:?}", app.editor.put_settings_aside());
    settle(&mut app, &ctx);
    assert!(app.editor.settings_unread.is_none());
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(on_disk(&photo).0, 1.25);
}

/// Blocker 2: another readable file, with its own Relief, between the opening
/// and the first slider; and another between two saves; and once more after
/// Read again.
#[test]
fn again_another_readable_file_is_kept() {
    let photo = Photo::new();
    let relief = strehl_edit::relief_path(&photo.settings);
    let ctx = context();
    let mut app = photo.open(&ctx);
    let time = &mut 0.0;
    std::fs::write(&photo.settings, others()).unwrap();
    std::fs::write(&relief, relief_bytes(0.75)).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
    assert_eq!(std::fs::read(&relief).unwrap(), relief_bytes(0.75));
    press(&mut app, &ctx, time, "Read again");
    assert_eq!(shown(&app), (0.5, 55.0));
    assert_eq!(app.editor.recipe.relief, 0.75);
    // Between two saves.
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(on_disk(&photo), (1.25, 55.0));
    let mut third = made();
    third.global.contrast = -30.0;
    let third = serde_json::to_vec_pretty(&third).unwrap();
    std::fs::write(&photo.settings, &third).unwrap();
    move_slider(&mut app, &ctx, 1.5);
    move_slider(&mut app, &ctx, 1.6);
    app.editor.ensure_saved_on_close().unwrap();
    assert_eq!(std::fs::read(&photo.settings).unwrap(), third);
    assert_eq!(shown(&app), (1.6, 55.0));
    press(&mut app, &ctx, time, "Put aside");
    save(&mut app, &ctx);
    assert_eq!(on_disk(&photo), (1.6, 55.0));
    let kept = names(&photo)
        .into_iter()
        .find(|n| n.contains("strehl-edits.put-aside-"))
        .unwrap();
    assert_eq!(
        std::fs::read(photo.path.with_file_name(kept)).unwrap(),
        third
    );
    println!(
        "after Put aside: Relief shown {}, its file there {}, files {:?}",
        app.editor.recipe.relief,
        relief.exists(),
        names(&photo)
    );
    assert_eq!(app.editor.recipe.relief, 0.75, "the person's own Relief");
    leave_and_return(&mut app, &ctx);
    assert_eq!((shown(&app), app.editor.recipe.relief), ((1.6, 55.0), 0.75));
}

/// Read again on a changed file, then Strehl is closed without Undo.
#[test]
fn finds_what_read_again_and_a_close_leave_of_the_changes() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    std::fs::write(&photo.settings, others()).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    press(&mut app, &ctx, &mut 0.0, "Read again");
    app.editor.ensure_saved_on_close().unwrap();
    let mut app = photo.open(&ctx);
    app.editor.restore_recoveries();
    println!(
        "shown {:?}, recovery offered {}, can undo {}",
        shown(&app),
        app.editor.has_recovery(),
        app.editor.can_undo()
    );
}

/// Blocker 3: refused for an unread photograph, asked for again after.
#[test]
fn again_a_look_is_refused_only_while_unread() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, [0u8; 64]).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let why = app.save_current_look().unwrap_err().to_string();
    assert!(why.contains("nothing but zeros"), "{why}");
    press(&mut app, &ctx, &mut 0.0, "Put aside");
    app.save_current_look().unwrap();
}

/// Blocker 4: two photographs. The line about the first stays while it is
/// true, and goes when the first is saved.
#[cfg(windows)]
#[test]
fn again_the_line_goes_with_the_last_photograph_that_was_owed() {
    let (a, b) = (Photo::new(), Photo::new());
    let ctx = context();
    let mut app = a.open(&ctx);
    let hold = held_open(&a.settings);
    move_slider(&mut app, &ctx, 1.25);
    let open = |app: &mut StrehlApp, photo: &Photo| {
        app.editor.reset_document();
        app.result = Some(photo.path.clone());
        app.image_path = Some(photo.path.clone());
        settle(app, &ctx);
        assert_eq!(app.editor.path.as_ref(), Some(&photo.path));
        assert!(app.editor.loaded.is_some(), "{:?}", app.editor.error);
    };
    open(&mut app, &b);
    println!("b open, a locked: {:?}", app.editor.error);
    move_slider(&mut app, &ctx, 1.5);
    assert_eq!(on_disk(&b).0, 1.5);
    println!("b saved, a locked: {:?}", app.editor.error);
    let line = app.editor.error.clone().unwrap_or_default();
    assert!(line.starts_with("Saving previous photo edits"), "{line}");
    drop(hold);
    open(&mut app, &a);
    save(&mut app, &ctx);
    assert_eq!(on_disk(&a).0, 1.25);
    assert_eq!(app.editor.error, None);
}

/// The window: what a person sees after such a loss. Two desktops hold the
/// photograph; the first one's save went over the second one's, unseen.
#[test]
fn finds_what_a_person_sees_after_a_loss_in_the_window() {
    let photo = Photo::new();
    let ctx = context();
    let mut second = photo.open(&ctx);
    second.editor.recovery_root = Some(photo.dir.path().join("recovered-2"));
    let time = &mut 0.0;
    move_slider(&mut second, &ctx, 1.5);
    assert_eq!(on_disk(&photo), (1.5, 20.0));
    let over = |contrast: f32| {
        let mut first = made();
        first.global.contrast = contrast;
        std::fs::write(&photo.settings, serde_json::to_vec_pretty(&first).unwrap()).unwrap();
    };
    over(33.0);
    save(&mut second, &ctx);
    let drawn_lines = lines(&mut second, &ctx, time);
    println!(
        "second, no further edit: error {:?}, unread {:?}, lines {:?}",
        second.editor.error, second.editor.settings_unread, drawn_lines
    );
    second.editor.ensure_saved_on_close().unwrap();
    println!(
        "second, closed: on disk {:?}, error {:?}",
        on_disk(&photo),
        second.editor.error
    );
    move_slider(&mut second, &ctx, 1.75);
    println!("second, a further edit: error {:?}", second.editor.error);
    assert_eq!(on_disk(&photo), (0.5, 33.0));
    assert_eq!(
        shown(&second),
        (1.75, 20.0),
        "its work is still in the window"
    );
    leave_and_return(&mut second, &ctx);
    println!("second, left and returned: shown {:?}", shown(&second));
}

/// The side files in the same moment. Another desktop writes its settings and
/// its Relief while a save that changes Relief runs.
#[test]
fn finds_what_becomes_of_the_side_files_of_a_refused_save() {
    let photo = Photo::new();
    let relief = strehl_edit::relief_path(&photo.settings);
    let ctx = context();
    let mut app = photo.open(&ctx);
    let change = |app: &mut StrehlApp, value: f32| {
        let mut next = app.editor.recipe.clone();
        next.relief = value;
        next.global.exposure = value;
        app.editor.replace(next).unwrap();
    };
    change(&mut app, 0.1);
    let start = Instant::now();
    app.editor.flush().unwrap();
    let mut span = start.elapsed();
    let rounds = 600u32;
    let mut mine = std::fs::read(&photo.settings).unwrap();
    let (mut refused, mut first) = (0, None);
    for i in 0..rounds {
        std::fs::write(&photo.settings, &mine).unwrap();
        let old = std::fs::read(&relief).unwrap();
        change(&mut app, 0.2 + 0.001 * i as f32);
        let other = photo.settings.with_extension("other");
        std::fs::write(&other, others()).unwrap();
        let (to, wait) = (
            photo.settings.clone(),
            span.mul_f64(f64::from(i * 7 % rounds) / f64::from(rounds)),
        );
        let start = Instant::now();
        let writer = std::thread::spawn(move || {
            while start.elapsed() < wait {
                std::hint::spin_loop();
            }
            std::fs::rename(&other, &to).is_ok()
        });
        let saved = app.editor.flush().is_ok();
        span = start.elapsed();
        writer.join().unwrap();
        if saved {
            mine = serde_json::to_vec_pretty(&app.editor.recipe).unwrap();
            // As written: the recipe file never holds Relief.
            let read = std::fs::read(&photo.settings).unwrap();
            if read != others() {
                mine = read;
            }
        } else if std::fs::read(&relief).unwrap() != old {
            refused += 1;
            if first.is_none() {
                first = Some((i, String::from_utf8(old).unwrap()));
                break;
            }
        }
    }
    println!("refused with Relief's file already written: {refused}, at {first:?}");
    let Some((i, _)) = first else { return };
    let value = 0.2 + 0.001 * i as f32;
    assert_eq!(std::fs::read(&photo.settings).unwrap(), others());
    // The window's own save, which notes the refusal.
    save(&mut app, &ctx);
    let time = &mut 0.0;
    press(&mut app, &ctx, time, "Read again");
    println!(
        "Read again: shown {:?}, Relief {} (its own was none, mine is {value})",
        shown(&app),
        app.editor.recipe.relief
    );
    assert!(app.undo_edit(false));
    save(&mut app, &ctx);
    assert_eq!(on_disk(&photo), (value, 20.0));
    assert_eq!(std::fs::read(&relief).unwrap(), relief_bytes(value));
    println!("Undo: all of mine is back and saved");
}

/// Another desktop's Relief file, written alone while a save that changes
/// Relief runs: how many are written over?
#[test]
fn finds_the_side_files_own_window() {
    let photo = Photo::new();
    let relief = strehl_edit::relief_path(&photo.settings);
    let ctx = context();
    let mut app = photo.open(&ctx);
    let mut span = Duration::from_millis(6);
    let (mut lost, mut refused, mut after) = (0, 0, 0);
    let rounds = 600u32;
    let theirs = relief_bytes(0.9);
    let mut mine: Option<Vec<u8>> = None;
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
        let other = photo.settings.with_extension("other");
        std::fs::write(&other, &theirs).unwrap();
        let (to, wait) = (
            relief.clone(),
            span.mul_f64(f64::from(i * 7 % rounds) / f64::from(rounds)),
        );
        let start = Instant::now();
        let writer = std::thread::spawn(move || {
            while start.elapsed() < wait {
                std::hint::spin_loop();
            }
            std::fs::rename(&other, &to).is_ok()
        });
        let saved = app.editor.flush().is_ok();
        span = start.elapsed();
        let wrote = writer.join().unwrap();
        let now = std::fs::read(&relief).unwrap();
        if saved {
            mine = Some(relief_bytes(value));
        }
        match (wrote, saved, now == theirs) {
            (true, true, false) => lost += 1,
            (true, false, _) => refused += 1,
            (true, true, true) => after += 1,
            _ => {}
        }
    }
    println!("Relief's file of {rounds}: LOST {lost}, refused {refused}, came after {after}");
}

/// Relief's file held for good after Put aside: what the person is told, what
/// becomes of the changes, and what gets them out.
#[cfg(windows)]
#[test]
fn finds_whether_a_person_gets_stuck() {
    let photo = Photo::new();
    std::fs::write(&photo.settings, b"").unwrap();
    let relief = strehl_edit::relief_path(&photo.settings);
    std::fs::write(&relief, relief_bytes(0.5)).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let hold = held_open(&relief);
    let time = &mut 0.0;
    press(&mut app, &ctx, time, "Put aside");
    println!("notice: {:?}", app.edit_pane.develop.notice);
    move_slider(&mut app, &ctx, 1.25);
    println!("error: {:?}", app.editor.error);
    println!("drawn: {:?}", lines(&mut app, &ctx, time));
    let target = photo.dir.path().join("exports/one.png");
    println!("export: {:?}", app.start_tracked_export(target, one_png()));
    settle(&mut app, &ctx);
    println!("exports {:?}", photo.exports());
    println!("close: {:?}", app.editor.ensure_saved_on_close());
    println!("   {:?}", app.editor.error);
    let mut app = photo.open(&ctx);
    app.editor.restore_recoveries();
    println!(
        "next session, still held: shown {:?}, recovery offered {}, warnings {:?}",
        shown(&app),
        app.editor.has_recovery(),
        app.editor.warnings
    );
    println!("drawn: {:?}", lines(&mut app, &ctx, &mut 10.0));
    drop(hold);
    // The person moves the file away by hand, or the program lets it go.
    move_slider(&mut app, &ctx, 1.5);
    println!(
        "let go: saved {:?}, error {:?}, files {:?}",
        on_disk(&photo),
        app.editor.error,
        names(&photo)
    );
    println!("said: {:?}", lines(&mut app, &ctx, &mut 20.0));
}

/// Something was put aside long ago. Later the person removes the settings
/// file by hand; Relief's file, which reads, goes aside at the next save.
#[test]
fn finds_what_an_old_put_aside_does_later() {
    let photo = Photo::new();
    std::fs::write(
        photo
            .settings
            .with_file_name("result.strehl-edits.put-aside-2026-01-01-000000.json"),
        b"old",
    )
    .unwrap();
    let relief = strehl_edit::relief_path(&photo.settings);
    std::fs::write(&relief, relief_bytes(0.5)).unwrap();
    std::fs::remove_file(&photo.settings).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    println!("warnings {:?}", app.editor.warnings);
    move_slider(&mut app, &ctx, 1.25);
    println!(
        "error {:?}, notice {:?}, files {:?}",
        app.editor.error,
        app.edit_pane.develop.notice,
        names(&photo)
    );
}

/// Blocker 4 by its other door: "Retry saving" pressed while the file is
/// locked, then all is saved by a slider. Does its line go?
#[cfg(windows)]
#[test]
fn again_the_line_of_retry_saving_goes() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let hold = held_open(&photo.settings);
    move_slider(&mut app, &ctx, 1.25);
    let time = &mut 0.0;
    press(&mut app, &ctx, time, "Retry saving");
    println!("pressed while locked: {:?}", app.editor.error);
    drop(hold);
    move_slider(&mut app, &ctx, 1.5);
    assert_eq!(on_disk(&photo).0, 1.5);
    println!("all saved: {:?}", app.editor.error);
    assert_eq!(app.editor.error, None);
}

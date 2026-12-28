//! A layer in the desktop (part c): it comes to an open window, goes and comes
//! back by its step's switch, and no picture leaves without its mark.
use super::*;
use crate::agent_interface::AgentCommand as C;
use std::time::{Duration, Instant};
use strehl_edit::history::{NewLayer, history_files_path};
use strehl_edit::{ExportFormat, ExportSettings, LayerPixels, LayerPlace};

const SIZE: [u32; 2] = [96, 64];

/// Light in a box of 24 by 24 pixels in a corner.
fn light(x: u32, y: u32) -> ([f32; 3], f32) {
    ([0.9, 0.1, 0.5], if x < 24 && y < 24 { 1.0 } else { 0.0 })
}

fn of_a_file(photo: &Photo, curve: LayerPlace) -> NewLayer {
    let file = photo.dir.path().join("layer");
    std::fs::write(&file, LayerPixels::encode(SIZE, curve, light).unwrap()).unwrap();
    NewLayer {
        file,
        strength: 1.0,
        marks: vec!["drawn".into()],
        ..NewLayer::default()
    }
}

/// The bench's hand lays it.
fn lay(photo: &Photo, curve: LayerPlace) -> u64 {
    strehl_edit::allow_layers(photo.settings.parent().unwrap(), true).unwrap();
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut history = History::begin(&photo.settings, &on_disk).unwrap();
    let say = Say {
        name: "a new corner".into(),
        ..Say::default()
    };
    let new = of_a_file(photo, curve);
    history
        .layer(&Author::agent("bench agent"), &new, &say)
        .unwrap()
        .lines[0]
}

fn until(app: &mut StrehlApp, ctx: &egui::Context, done: impl Fn(&StrehlApp) -> bool) {
    let late = Instant::now() + Duration::from_secs(60);
    while !done(app) {
        assert!(Instant::now() < late, "it never came");
        std::thread::sleep(Duration::from_millis(5));
        app.poll_editing(ctx);
    }
    quiet(app, ctx);
}

/// What the window shows, by its own renderer.
fn shown(app: &StrehlApp) -> Vec<u8> {
    let loaded = app.editor.loaded.as_ref().unwrap();
    loaded.image.render_sdr8(&app.editor.recipe).unwrap()
}

fn pixel(app: &StrehlApp, x: usize, y: usize) -> [u8; 3] {
    let i = (y * SIZE[0] as usize + x) * 3;
    shown(app)[i..i + 3].try_into().unwrap()
}

fn row(app: &StrehlApp, n: u64) -> crate::edit_workspace::history::Row {
    let rows = &app.editor.history.stand().unwrap().rows;
    rows.iter().find(|r| r.n == n).unwrap().clone()
}

fn png() -> ExportSettings {
    ExportSettings {
        format: ExportFormat::Png,
        hdr: false,
        color_space: strehl_edit::OutputColorSpace::Srgb,
        ..Default::default()
    }
}

/// With the marks in the picture and beside it, or without.
fn says(path: &std::path::Path) -> (bool, bool) {
    let bytes = std::fs::read(path).unwrap();
    let words = b"Marked by Strehl: drawn";
    let beside = std::fs::read_to_string(format!("{}.made.toml", path.display()));
    (
        bytes.windows(words.len()).any(|w| w == words),
        beside.is_ok_and(|t| t.contains("layers = [\"drawn\"]")),
    )
}

#[test]
fn a_layer_comes_goes_and_comes_back_in_an_open_window() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    let before = shown(&app);
    let n = lay(&photo, LayerPlace::After);
    until(&mut app, &ctx, |a| !a.editor.recipe.layers.is_empty());
    assert_eq!(pixel(&app, 5, 5), [230, 26, 128], "as it was handed over");
    let far = 30 * SIZE[0] as usize * 3;
    assert_eq!(shown(&app)[far..], before[far..]);
    let own = row(&app, n);
    assert!(own.on && own.agent && !own.in_merge);
    assert!(
        own.says.contains("a layer, drawn, after the curve"),
        "{}",
        own.says
    );
    // The file that is saved has the number that an older Strehl refuses.
    let saved = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(saved.contains("\"version\": 2"), "{saved}");
    // A slider afterwards moves the picture under it, and not the layer.
    hand(&mut app, &ctx, Contrast, 30.0);
    assert_eq!(pixel(&app, 5, 5), [230, 26, 128]);
    hand(&mut app, &ctx, Contrast, 20.0);
    // Off, the picture is that of before, and so is the number.
    app.editor.switch_step(&row(&app, n));
    until(&mut app, &ctx, |a| a.editor.recipe.layers.is_empty());
    assert_eq!(shown(&app), before);
    let saved = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(saved.contains("\"version\": 1") && !saved.contains("\"layers\""));
    app.editor.switch_step(&row(&app, n));
    until(&mut app, &ctx, |a| !a.editor.recipe.layers.is_empty());
    assert_eq!(pixel(&app, 5, 5), [230, 26, 128]);
    // After a restart it is there.
    app.editor.flush().unwrap();
    drop(app);
    let app = photo.open_with_history(&ctx);
    assert_eq!(pixel(&app, 5, 5), [230, 26, 128]);
    // Its maker takes it back from outside.
    let mut history = photo.history();
    let take = Take {
        number: Some(n),
        ..Take::default()
    };
    history.undo(&Author::agent("bench agent"), &take).unwrap();
    let mut app = app;
    until(&mut app, &ctx, |a| a.editor.recipe.layers.is_empty());
    assert_eq!(shown(&app), before);
}

/// The window, the batch and the tracked export with the control interface's own
/// command: each says the mark, and nobody set a limit.
#[test]
fn no_way_out_of_the_desktop_loses_the_mark() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let n = lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    until(&mut app, &ctx, |a| !a.editor.recipe.layers.is_empty());
    let out = |name: &str| photo.dir.path().join("exports").join(name);
    let run = |app: &mut StrehlApp, path: &PathBuf| {
        until(app, &ctx, |a| {
            a.editor.exporting.is_none() && path.is_file()
        });
    };
    let direct = out("direct.png");
    app.editor
        .export_with_settings(direct.clone(), png())
        .unwrap();
    run(&mut app, &direct);
    assert_eq!(says(&direct), (true, true), "the window's own");
    let job = app.editor.freeze_export_job().unwrap();
    let batch = out("batch.png");
    let go = std::sync::atomic::AtomicBool::new(false);
    job.export_with(&batch, &png(), None, None, &go).unwrap();
    assert_eq!(says(&batch), (true, true), "the batch's, and an agent's");
    // Without the layer nothing is said, and no file more is written.
    app.editor.switch_step(&row(&app, n));
    until(&mut app, &ctx, |a| a.editor.recipe.layers.is_empty());
    let plain = out("plain.png");
    app.editor
        .export_with_settings(plain.clone(), png())
        .unwrap();
    run(&mut app, &plain);
    assert_eq!(says(&plain), (false, false));
    // The exported picture itself, opened here, goes out no further without it.
    let why = strehl_cli::recipe_run::refuse_picture_without_marks(&direct).unwrap_err();
    assert!(why.to_string().contains("drawn"), "{why}");
}

/// A layer whose file is gone, or another one, is said and not drawn, and nothing
/// is exported until it is back or off.
#[test]
fn a_layer_whose_pixels_are_gone_is_said_and_stops_the_export() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let plain = shown(&photo.open_with_history(&ctx));
    let n = lay(&photo, LayerPlace::Before);
    let kept = history_files_path(&photo.settings);
    let file = std::fs::read_dir(&kept)
        .unwrap()
        .next()
        .unwrap()
        .unwrap()
        .path();
    let bytes = std::fs::read(&file).unwrap();
    let spoiled = || {
        let mut other = bytes.clone();
        *other.last_mut().unwrap() ^= 1;
        std::fs::write(&file, other).unwrap();
    };
    for gone in [true, false] {
        match gone {
            true => std::fs::remove_file(&file).unwrap(),
            false => spoiled(),
        }
        let mut app = photo.open_with_history(&ctx);
        assert_eq!(app.editor.recipe.layers.len(), 1);
        assert_eq!(shown(&app), plain, "nothing is drawn in its place");
        let said = app.editor.history.snapshot()["of_the_layers"].to_string();
        assert!(
            said.contains("a new corner") && said.contains("is not shown"),
            "{said}"
        );
        let path = photo.dir.path().join("exports/none.png");
        let failed = app.editor.export_with_settings(path.clone(), png());
        let error = failed.unwrap_err().to_string();
        assert!(
            !path.exists() && error.contains("cannot be shown"),
            "{error}"
        );
        // Off, the photograph is as any other.
        app.editor.switch_step(&row(&app, n));
        until(&mut app, &ctx, |a| a.editor.recipe.layers.is_empty());
        app.editor
            .export_with_settings(path.clone(), png())
            .unwrap();
        until(&mut app, &ctx, |_| path.is_file());
        std::fs::remove_file(&path).unwrap();
        // On again with its file back.
        std::fs::write(&file, &bytes).unwrap();
        app.editor.switch_step(&row(&app, n));
        until(&mut app, &ctx, |a| !a.editor.recipe.layers.is_empty());
        assert_ne!(shown(&app), plain);
        app.editor.flush().unwrap();
    }
}

/// With the setting off a photograph with a layer is as one of a newer Strehl:
/// looked at, not written over, not exported.
#[test]
fn off_a_layer_is_not_dropped() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    let before = std::fs::read(&photo.settings).unwrap();
    assert!(String::from_utf8_lossy(&before).contains("\"version\": 2"));
    let mut app = photo.open(&ctx);
    let why = app
        .editor
        .refuse_unread_settings("not exported")
        .unwrap_err();
    assert!(why.to_string().contains("STREHL_EDIT_HISTORY=on"), "{why}");
    let path = photo.dir.path().join("exports/off.png");
    app.editor
        .export_with_settings(path.clone(), png())
        .unwrap_err();
    move_slider(&mut app, &ctx, 1.0);
    let _ = app.editor.flush();
    assert_eq!(std::fs::read(&photo.settings).unwrap(), before);
    assert!(!path.exists());
    let saved = crate::edit_workspace::read_saved_edits(&photo.path, &mut Vec::new());
    assert!(saved.unwrap_err().to_string().contains("layers"));
}

/// Settings from elsewhere do not take a layer out: not a reset, not an agent's
/// whole settings of before.
#[test]
fn no_settings_take_a_layer_out_or_bring_one() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    let with = app.editor.recipe.clone();
    assert_eq!(with.layers.len(), 1);
    app.editor.replace(Default::default()).unwrap();
    quiet(&mut app, &ctx);
    assert_eq!(
        (
            app.editor.recipe.layers.len(),
            app.editor.recipe.global.contrast
        ),
        (1, 0.0)
    );
    assert!(app.editor.recipe.layers_not_shown().is_empty());
    let mut plain = with.clone();
    plain.layers.clear();
    plain.global.tint = 3.0;
    let set = C::SetDevelop {
        recipe: plain.numbered(),
    };
    command(&mut app, &ctx, "agent d", None, set).unwrap();
    quiet(&mut app, &ctx);
    assert_eq!(
        (
            app.editor.recipe.layers.len(),
            app.editor.recipe.global.tint
        ),
        (1, 3.0)
    );
    let mut other = with.clone();
    other.layers[0].marks = vec!["captured".into()];
    let set = C::SetDevelop { recipe: other };
    command(&mut app, &ctx, "agent d", None, set).unwrap();
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.layers[0].marks, ["drawn"]);
}

/// A photograph that comes with its settings, its layers' pixels and no history, as
/// from an archive: they are steps from the first edit on.
#[test]
fn layers_without_a_history_become_steps() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    let with = shown(&app);
    app.editor.flush().unwrap();
    drop(app);
    std::fs::remove_file(photo.history_file()).unwrap();
    std::fs::remove_file(history::history_spare_path(&photo.settings)).unwrap();
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(shown(&app), with, "it is drawn at once");
    hand(&mut app, &ctx, Contrast, 21.0);
    let rows = &app.editor.history.stand().unwrap().rows;
    assert_eq!(rows.len(), 2);
    assert_eq!(rows[0].who, "Strehl");
    assert!(rows[0].says.contains("a layer, drawn"), "{}", rows[0].says);
    hand(&mut app, &ctx, Contrast, 20.0);
    assert_eq!(shown(&app), with);
}

/// Another program holds the history's file while a layer waits to be read: the
/// frames go on.
#[test]
fn no_frame_waits_for_a_layer() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    lay(&photo, LayerPlace::Before);
    let lock = std::fs::File::options()
        .read(true)
        .write(true)
        .open(photo.history_file())
        .unwrap();
    lock.lock().unwrap();
    let mut worst = Duration::ZERO;
    let end = Instant::now() + Duration::from_secs(3);
    while Instant::now() < end {
        let began = Instant::now();
        app.poll_editing(&ctx);
        worst = worst.max(began.elapsed());
        std::thread::sleep(Duration::from_millis(4));
    }
    drop(lock);
    assert!(worst < Duration::from_millis(200), "a frame took {worst:?}");
    until(&mut app, &ctx, |a| !a.editor.recipe.layers.is_empty());
}

/// A layer of a whole picture of 6 MP. What would fail it: to read the pixels in a
/// frame, which takes as long as the control here.
#[test]
fn no_frame_waits_for_the_pixels_of_a_large_layer() {
    let size = [3000, 2000];
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(size[0], size[1], |x, y| {
        image::Rgb([(4000 + x * 10) as u16, (9000 + y * 9) as u16, 12000])
    })
    .save(&photo.path)
    .unwrap();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    let new = of_a_file(&photo, LayerPlace::After);
    let whole = |x: u32, _: u32| ([x as f32 / 3000.0, 0.4, 0.5], 0.5);
    let bytes = LayerPixels::encode(size, LayerPlace::After, whole).unwrap();
    std::fs::write(&new.file, bytes).unwrap();
    let mut history = photo.history();
    let agent = Author::agent("bench agent");
    history.layer(&agent, &new, &Say::default()).unwrap();
    let (mut worst, end) = (Duration::ZERO, Instant::now() + Duration::from_secs(60));
    while app.editor.recipe.layers.is_empty() {
        assert!(Instant::now() < end, "it never came");
        let began = Instant::now();
        app.poll_editing(&ctx);
        worst = worst.max(began.elapsed());
        std::thread::sleep(Duration::from_millis(4));
    }
    assert!(app.editor.recipe.layers_not_shown().is_empty());
    // The control: the same work, done here, on the file written anew, or the pixels
    // are only found again.
    let recipe = app.editor.recipe.clone();
    let folder = photo.dir.path().join("anew");
    std::fs::create_dir(&folder).unwrap();
    let bytes = std::fs::read(&new.file).unwrap();
    std::fs::write(folder.join(&recipe.layers[0].sha256), bytes).unwrap();
    let mut fresh: strehl_edit::DevelopmentRecipe =
        serde_json::from_value(serde_json::to_value(&recipe).unwrap()).unwrap();
    let began = Instant::now();
    fresh.read_layers(&folder, size);
    let reading = began.elapsed();
    println!("the longest frame {worst:?}, the reading {reading:?}");
    assert!(fresh.layers_not_shown().is_empty());
    assert!(worst * 3 < reading, "{worst:?} of {reading:?}");
}

/// Parts d and e: a layer that was reckoned over a step which went is named in the
/// window, and what the light in it owes goes into the exported picture's record.
#[test]
fn the_window_says_what_is_out_of_date_and_an_export_what_is_owed() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    let first = lay(&photo, LayerPlace::Before);
    until(&mut app, &ctx, |a| a.editor.recipe.layers.len() == 1);
    let mut history = History::open(&photo.settings).unwrap().unwrap();
    let line = "the pass crossed: X = 1: NOT TIMED: no timing";
    let new = NewLayer {
        reads: strehl_edit::history::Reads::Beneath,
        owed: vec!["NOT TIMED".into(), line.into()],
        ..of_a_file(&photo, LayerPlace::Before)
    };
    let done = history.layer(&Author::agent("bench agent"), &new, &Say::default());
    let n = done.unwrap().lines[0];
    until(&mut app, &ctx, |a| a.editor.recipe.layers.len() == 2);
    let said = |app: &StrehlApp| {
        app.editor
            .history
            .stand()
            .unwrap()
            .of_the_layers()
            .join(" ")
    };
    assert_eq!(said(&app), "");
    assert!(
        row(&app, n).says.contains("NOT TIMED"),
        "{}",
        row(&app, n).says
    );
    app.editor.switch_step(&row(&app, first));
    until(&mut app, &ctx, |a| a.editor.recipe.layers.len() == 1);
    let late = said(&app);
    assert!(
        late.contains(&format!("again={n}")) && late.contains(&format!("step {first} changed")),
        "{late}"
    );
    let path = photo.dir.path().join("exports/owes.png");
    app.editor
        .export_with_settings(path.clone(), png())
        .unwrap();
    until(&mut app, &ctx, |_| path.is_file() && says(&path).1);
    let beside = std::fs::read_to_string(format!("{}.made.toml", path.display())).unwrap();
    assert!(
        beside.contains(line) && beside.contains("marks = [\"NOT TIMED\"]"),
        "{beside}"
    );
    app.editor.switch_step(&row(&app, first));
    until(&mut app, &ctx, |a| a.editor.recipe.layers.len() == 2);
    assert_eq!(said(&app), "");
}

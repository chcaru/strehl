//! The third review's findings in the desktop, each with the probe that showed it.
use super::merge::{kept_as, merged, the_bench_says_so, worked_on_and_merged};
use super::*;
use crate::agent_interface::AgentCommand as C;
use crate::export_presets::Library;
use crate::export_station::*;
use std::time::{Duration, Instant};
use strehl_edit::history::{NewLayer, history_files_path};
use strehl_edit::{Backdrop, BackdropKey, LIBRARY_KEEPS, LayerPixels, LayerPlace};

const SIZE: [u32; 2] = [96, 64];

fn agent_r() -> Author {
    Author::agent("agent r")
}

fn frames(
    app: &mut StrehlApp,
    ctx: &egui::Context,
    long: Duration,
    done: impl Fn(&StrehlApp) -> bool,
) -> bool {
    let until = Instant::now() + long;
    while !done(app) {
        if Instant::now() > until {
            return false;
        }
        std::thread::sleep(Duration::from_millis(5));
        app.poll_editing(ctx);
    }
    true
}

fn source(app: &StrehlApp) -> String {
    let loaded = app.editor.loaded.as_ref();
    let name = loaded.and_then(|l| l.source.file_name());
    name.map_or("nothing".into(), |n| n.to_string_lossy().into_owned())
}

fn last_row(app: &StrehlApp) -> crate::edit_workspace::history::Row {
    let stand = app.editor.history.stand().unwrap();
    stand.rows.last().unwrap().clone()
}

fn version_error(app: &StrehlApp) -> serde_json::Value {
    app.photo_history_snapshot()["error"].clone()
}

/// Light in a box of a corner, handed over as a file.
fn layer_of(photo: &Photo, curve: LayerPlace, light: f32, side: u32) -> NewLayer {
    let file = photo.dir.path().join("layer");
    let at = |x: u32, y: u32| ([light; 3], if x < side && y < side { 1.0 } else { 0.0 });
    std::fs::write(&file, LayerPixels::encode(SIZE, curve, at).unwrap()).unwrap();
    NewLayer {
        file,
        strength: 1.0,
        marks: vec!["drawn".into()],
        what: Default::default(),
    }
}

fn lay(photo: &Photo, curve: LayerPlace) -> u64 {
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut history = History::begin(&photo.settings, &on_disk).unwrap();
    let new = layer_of(photo, curve, 0.8, 24);
    let done = history.layer(&agent_r(), &new, &Say::default()).unwrap();
    done.lines[0]
}

/// The mark in the picture, and in the note beside it.
fn says(path: &std::path::Path) -> (bool, bool) {
    let bytes = std::fs::read(path).unwrap();
    let words = b"Marked by Strehl: ";
    let beside = std::fs::read_to_string(format!("{}.made.toml", path.display()));
    (
        bytes.windows(words.len()).any(|w| w == words),
        beside.is_ok_and(|t| t.contains("layers = [")),
    )
}

/// What the photograph's versions have to do is done.
fn versions(app: &mut StrehlApp, ctx: &egui::Context) {
    let until = Instant::now() + Duration::from_secs(20);
    while app.photo_history_busy() && Instant::now() < until {
        app.poll_photo_history(ctx);
        app.poll_editing(ctx);
        std::thread::sleep(Duration::from_millis(3));
    }
}

fn last_layer(app: &StrehlApp) -> crate::edit_workspace::history::Row {
    let stand = app.editor.history.stand().unwrap();
    let mut rows = stand.rows.iter().rev();
    rows.find(|r| r.says.contains("a layer")).unwrap().clone()
}

fn number_in(photo: &Photo) -> u64 {
    let text = std::fs::read(&photo.settings).unwrap();
    let settings: serde_json::Value = serde_json::from_slice(&text).unwrap();
    settings["version"].as_u64().unwrap()
}

/// With the setting off, the control interface sets settings with a layer in them.
#[test]
fn b1_off_nobody_writes_settings_number_2() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open(&ctx);
    app.result_viewer.source_size = SIZE;
    let before = std::fs::read(&photo.settings).unwrap();
    let mut recipe = serde_json::to_value(app.editor.recipe.clone()).unwrap();
    recipe["version"] = 2.into();
    recipe["layers"] = serde_json::json!([{"id": "7", "sha256": "ab".repeat(32), "curve": "before",
        "strength": 1.0, "marks": ["captured"]}]);
    let set = C::SetDevelop {
        recipe: serde_json::from_value(recipe).unwrap(),
    };
    let done = app.apply_agent_command(set).map_err(|e| format!("{e:#}"));
    app.editor.changed = Some(Instant::now() - Duration::from_secs(1));
    settle(&mut app, &ctx);
    let saved = app.editor.flush();
    let after = std::fs::read(&photo.settings).unwrap();
    done.unwrap();
    saved.unwrap();
    assert!(before == after, "number 2 was written with the setting off");
    drop(app);
    let app = photo.open(&ctx);
    app.editor.refuse_unread_settings("not exported").unwrap();
}

/// N2: a layer that no window has seen, then a desktop with the setting off. It stops
/// at the settings' number, which the call wrote.
#[test]
fn n2_a_layer_that_no_window_saved_stops_a_desktop_without_the_setting() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    assert_eq!(number_in(&photo), 1);
    lay(&photo, LayerPlace::After);
    assert_eq!(number_in(&photo), 2);
    let app = photo.open(&ctx);
    let why = app.editor.refuse_unread_settings("not exported");
    let why = why.unwrap_err().to_string();
    assert!(why.contains("settings number 2"), "{why}");
}

/// An open window is not stopped by the file that such a step wrote, also when a hand
/// is at a slider meanwhile, and its save keeps the layer.
#[test]
fn n2_an_open_window_saves_over_the_file_of_a_layer() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Contrast, 9.0)], 1.0);
    lay(&photo, LayerPlace::After);
    app.editor.commit_edit();
    quiet(&mut app, &ctx);
    app.editor.flush().unwrap();
    let text = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(
        text.contains("drawn") && text.contains("\"contrast\": 9.0"),
        "{text}"
    );
    assert_eq!((number_in(&photo), &app.editor.error), (2, &None));
    // Another program's file in its place still stops it.
    std::fs::write(&photo.settings, text.replace("9.0", "8.0")).unwrap();
    hand(&mut app, &ctx, Contrast, 3.0);
    let _ = app.editor.flush();
    let text = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(text.contains("8.0"), "it was written over: {text}");
    // Also when the layer is switched off in between, which writes into that file.
    let row = last_layer(&app);
    app.editor.switch_step(&row);
    frames(&mut app, &ctx, Duration::from_secs(9), |a| {
        a.editor.recipe.layers.is_empty()
    });
    hand(&mut app, &ctx, Contrast, 2.0);
    let _ = app.editor.flush();
    let text = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(text.contains("8.0"), "it was written over: {text}");
}

/// The guard: with the setting on a desktop leaves word in its library that it keeps
/// a layer, in the root and not beside each photograph. Off it leaves none.
#[test]
fn n2_a_desktop_says_in_its_library_what_it_keeps() {
    let ctx = egui::Context::default();
    for (on, inside) in [(false, true), (true, true), (true, false)] {
        let (photo, library) = (Photo::new(), tempfile::tempdir().unwrap());
        let root = if inside {
            photo.dir.path()
        } else {
            library.path()
        };
        let mut app = photo.open(&ctx);
        app.editor = Default::default();
        app.editor.history.on = on;
        app.editor.history.library = Some(root.to_owned());
        app.editor.open(photo.path.clone());
        settle(&mut app, &ctx);
        let folder = photo.path.parent().unwrap();
        let root = if inside { root } else { folder };
        let word = root.join(LIBRARY_KEEPS);
        frames(
            &mut app,
            &ctx,
            Duration::from_secs(if on { 20 } else { 1 }),
            |_| word.is_file(),
        );
        assert_eq!(word.is_file(), on);
        if on {
            strehl_edit::refuse_unless_kept(&photo.settings, None).unwrap();
        }
        assert!(folder == root || !folder.join(LIBRARY_KEEPS).exists());
    }
}

/// N3: ground that is pure black, and light on it in both places. It is seen in both,
/// and more before the curve than after it: the ground key does not take it off.
#[test]
fn n3_a_layer_lights_black_ground_before_the_curve_too() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(96, 64, |x, _| {
        image::Rgb(if x < 60 { [300; 3] } else { [30000; 3] })
    })
    .save(&photo.path)
    .unwrap();
    let mut app = photo.open_with_history(&ctx);
    let mut recipe = app.editor.recipe.clone();
    recipe.backdrop = Some(Backdrop {
        threshold: 0.01,
        softness: 1.0,
        key: BackdropKey::Ground,
        enabled: true,
        pedestal: 0.0,
    });
    app.editor.replace(recipe).unwrap();
    quiet(&mut app, &ctx);
    app.editor.flush().unwrap();
    drop(app);
    let ground = || {
        let app = photo.open_with_history(&ctx);
        let loaded = app.editor.loaded.as_ref().unwrap();
        loaded.image.render_sdr8(&app.editor.recipe).unwrap()[(10 * 96 + 10) * 3]
    };
    assert_eq!(ground(), 0);
    let lit = [LayerPlace::Before, LayerPlace::After].map(|curve| {
        let new = layer_of(&photo, curve, 0.02, 24);
        let done = photo.history().layer(&agent_r(), &new, &Say::default());
        let now = ground();
        let take = Take {
            number: Some(done.unwrap().lines[0]),
            ..Take::default()
        };
        photo.history().undo(&agent_r(), &take).unwrap();
        now
    });
    assert_eq!(ground(), 0);
    assert!(
        lit[0] > 40 && lit[1] == 5,
        "before and after the curve: {lit:?}"
    );
}

/// M4: the second master has no mark, but a debt: something that is still to be
/// checked. Its own record is not kept with it. From the third back to it.
#[test]
fn a4_a_debt_of_an_earlier_master_is_not_forgotten() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let record = "second = 2";
    worked_on_and_merged(&photo, &ctx, Some(record));
    let made = format!("{}.made.toml", photo.path.display());
    let text = std::fs::read_to_string(&made).unwrap();
    std::fs::write(
        &made,
        format!("{text}owed = [\"halo: look at the edge\"]\n"),
    )
    .unwrap();
    // As it lies there the picture is refused.
    strehl_cli::recipe_run::refuse_picture_without_marks(&photo.path).unwrap_err();
    the_bench_says_so(&photo);
    kept_as(&photo, "the-second");
    merged(&photo, 50000, Some("third = 3"));
    the_bench_says_so(&photo);
    let mut app = photo.open_with_history(&ctx);
    let last = last_row(&app);
    app.editor.switch_step(&last);
    assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| source(
        a
    ) == "the-second-linear.tiff"));
    quiet(&mut app, &ctx);
    let said = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    assert!(said.is_err(), "the debt of the second master is lost");
}

/// M4: the FIRST master was marked by its own render, before any merge was a step.
/// Whoever keeps it keeps its record beside it, under the photograph's name for it.
/// From the second back to the first.
#[test]
fn a4b_the_marks_of_the_first_master_are_not_forgotten() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, Some("first = 1"));
    let made = format!("{}.made.toml", photo.path.display());
    let text = std::fs::read_to_string(&made).unwrap();
    std::fs::write(&made, format!("{text}{}", super::merge::MARKED)).unwrap();
    strehl_cli::recipe_run::refuse_picture_without_marks(&photo.path).unwrap_err();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.refuse_without_marks().unwrap_err();
    app.editor.flush().unwrap();
    drop(app);
    kept_as(&photo, "the-first");
    let beside = |name: &str| photo.path.with_file_name(name);
    std::fs::copy(&made, beside("the-first.tiff.made.toml")).unwrap();
    merged(&photo, 30000, Some("second = 2"));
    the_bench_says_so(&photo);
    let mut app = photo.open_with_history(&ctx);
    let last = last_row(&app);
    app.editor.switch_step(&last);
    assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| source(
        a
    ) == "the-first-linear.tiff"));
    quiet(&mut app, &ctx);
    let said = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    assert!(said.is_err(), "the marks of the first master are lost");
}

/// A version that was kept with a layer, brought back with the setting off.
#[test]
fn b2_off_a_kept_version_brings_no_layer() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let n = lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.layers.len(), 1);
    app.save_edit_version("with the layer").unwrap();
    versions(&mut app, &ctx);
    let id = app.catalog.photo_versions[0].id.clone();
    let row = app
        .editor
        .history
        .stand()
        .unwrap()
        .rows
        .iter()
        .find(|r| r.n == n)
        .unwrap()
        .clone();
    app.editor.switch_step(&row);
    frames(&mut app, &ctx, Duration::from_secs(9), |a| {
        a.editor.recipe.layers.is_empty()
    });
    quiet(&mut app, &ctx);
    app.editor.flush().unwrap();
    drop(app);
    let before = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(before.contains("\"version\": 1"));
    let mut app = photo.open(&ctx);
    app.restore_edit_version(&id).unwrap();
    versions(&mut app, &ctx);
    let said = app.photo_history_snapshot()["status"].to_string();
    assert!(
        said.contains("Left out") && said.contains("which is off here"),
        "{said}"
    );
    app.editor.changed = Some(Instant::now() - Duration::from_secs(1));
    settle(&mut app, &ctx);
    let _ = app.editor.flush();
    let after = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(
        !after.contains("\"version\": 2"),
        "number 2 was written with the setting off"
    );
}

/// With the setting on, a kept version with a layer that is off by now comes back.
#[test]
fn b3_on_a_kept_version_with_a_layer_is_restored_or_refused_in_words() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let n = lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    app.save_edit_version("with the layer").unwrap();
    versions(&mut app, &ctx);
    let id = app.catalog.photo_versions[0].id.clone();
    let row = app
        .editor
        .history
        .stand()
        .unwrap()
        .rows
        .iter()
        .find(|r| r.n == n)
        .unwrap()
        .clone();
    app.editor.switch_step(&row);
    frames(&mut app, &ctx, Duration::from_secs(9), |a| {
        a.editor.recipe.layers.is_empty()
    });
    quiet(&mut app, &ctx);
    app.restore_edit_version(&id).unwrap();
    versions(&mut app, &ctx);
    // Frames alone: `quiet` takes a refusal out of the window's hand.
    frames(&mut app, &ctx, Duration::from_secs(3), |_| false);
    let said = app.photo_history_snapshot()["status"].to_string();
    assert_eq!(
        (
            app.editor.recipe.layers.len(),
            version_error(&app).is_null()
        ),
        (0, true)
    );
    assert!(
        said.contains("Left out") && said.contains("switch"),
        "{said}"
    );
}

/// An HDR picture leaves out a layer after the curve: neither the file nor the note
/// beside it says that it is drawn, and whoever exports is told that it is not there.
#[test]
fn c4_an_hdr_picture_does_not_say_what_it_leaves_out() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None); // an HDR picture needs the linear master
    lay(&photo, LayerPlace::After);
    let mut app = photo.open_with_history(&ctx);
    app.set_export_directory(photo.dir.path().join("exports"))
        .unwrap();
    let export = C::Export {
        file_name: "hdr".into(),
        format: "avif".into(),
        color_space: None,
        hdr: Some(true),
        quality: Some(90),
        speed: Some(10),
        gain_map: None,
    };
    let answer = command(&mut app, &ctx, "agent r", None, export);
    let until = Instant::now() + Duration::from_secs(60);
    while (app.photo_history_busy() || app.editor.exporting.is_some()) && Instant::now() < until {
        app.poll_photo_history(&ctx);
        app.poll_editing(&ctx);
        std::thread::sleep(Duration::from_millis(3));
    }
    let path = photo.dir.path().join("exports/hdr.avif");
    let marks = path.is_file().then(|| says(&path));
    let note = std::fs::read_to_string(format!("{}.made.toml", path.display()));
    let told = format!(
        "{answer:?} {} {:?} {:?}",
        app.status, app.editor.error, app.editor.history.note
    );
    assert!(told.contains("left out"), "nobody is told: {told}");
    assert_eq!(
        marks,
        Some((false, false)),
        "it says a mark of what is not in it"
    );
    assert!(note.unwrap().contains("layers_left_out = ["));
    let status = app.photo_history_snapshot()["status"].to_string();
    assert!(status.contains("left out"), "{status}");
}

/// M3: only the linear master was made again (another program wrote it over); the
/// photograph under its own name is as it was.
#[test]
fn a3_only_the_linear_master_is_another_one() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    let toned = std::fs::read(&photo.path).unwrap();
    merged(&photo, 40000, None);
    std::fs::write(&photo.path, toned).unwrap();
    let app = {
        let mut app = photo.open(&ctx);
        app.editor = Default::default();
        app.editor.history.on = true;
        app.editor.open(photo.path.clone());
        settle(&mut app, &ctx);
        app
    };
    let export = app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None);
    // Nor does an agent say that it is the same: the record is the other file's.
    photo
        .history()
        .merged_again(&agent_r(), &Say::default())
        .unwrap_err();
    let said = app.editor.history.snapshot().to_string() + &format!("{:?}", app.editor.error);
    assert!(
        export.is_err() && said.contains("master.tiff"),
        "another linear master is developed, and nobody is told: {said}"
    );
    // The person does, and works on.
    let mut app = app;
    app.editor.belongs_here();
    assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| a
        .editor
        .history
        .is_open()));
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None)
        .unwrap();
}

/// An archive that cannot be written (its name is taken since it was planned)
/// leaves nothing behind.
#[test]
fn c3_a_refused_archive_leaves_nothing() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    let out = photo.dir.path().join("exports");
    let file = BatchFile {
        preset: "Archive".into(),
        path: out.join("a.tiff"),
        output: BatchOutput::Archive {
            master: photo.path.clone(),
            recipe: out.join("a.strehl-edits.json"),
        },
    };
    std::fs::write(&file.path, b"somebody's").unwrap();
    let done = run_batch(
        vec![file.clone()],
        &context(&mut app),
        &BatchProgress::new(&[file]),
    );
    assert_eq!(
        (done.failed.len(), photo.exports()),
        (1, vec!["a.tiff".to_owned()])
    );
}

/// `preview` hands a picture out too: it says the marks, in its answer and in itself.
#[test]
fn s4_a_preview_says_the_marks() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let n = lay(&photo, LayerPlace::After);
    let mut app = photo.open_with_history(&ctx);
    let look = |app: &mut StrehlApp| {
        let target = crate::agent_interface::PreviewTarget::Final;
        let preview = C::Preview {
            target,
            region: None,
            max_side: 256,
        };
        let task = app.agent_read_task(preview).unwrap();
        let reply = task.receiver.recv().unwrap().unwrap();
        reply.data["preview"]["layers"].clone()
    };
    assert_eq!(look(&mut app), serde_json::json!(["drawn"]));
    let row = last_row(&app);
    assert_eq!(row.n, n);
    app.editor.switch_step(&row);
    frames(&mut app, &ctx, Duration::from_secs(9), |a| {
        a.editor.recipe.layers.is_empty()
    });
    assert!(look(&mut app).is_null());
}

/// The control interface's own `export`, by an agent, in each format.
#[test]
fn c1_the_control_interfaces_export_says_the_mark() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.layers.len(), 1);
    let out = photo.dir.path().join("exports");
    app.set_export_directory(out.clone()).unwrap();
    for (format, ending) in [
        ("png", "png"),
        ("jpeg", "jpg"),
        ("tiff", "tiff"),
        ("avif", "avif"),
    ] {
        let export = C::Export {
            file_name: format!("by-an-agent-{format}"),
            format: format.into(),
            color_space: None,
            hdr: Some(false),
            quality: Some(90),
            speed: Some(10),
            gain_map: None,
        };
        command(&mut app, &ctx, "agent r", None, export).unwrap();
        let until = Instant::now() + Duration::from_secs(60);
        while (app.photo_history_busy() || app.editor.exporting.is_some()) && Instant::now() < until
        {
            app.poll_photo_history(&ctx);
            app.poll_editing(&ctx);
            std::thread::sleep(Duration::from_millis(3));
        }
        let path = out.join(format!("by-an-agent-{format}.{ending}"));
        assert!(
            path.is_file(),
            "{:?} {:?}",
            version_error(&app),
            app.editor.error
        );
        println!("c1 {format}: in the file, beside it: {:?}", says(&path));
        assert_eq!(says(&path), (true, true), "{format}");
    }
}

fn context(app: &mut StrehlApp) -> BatchContext {
    let job = app.editor.freeze_export_job().unwrap();
    let recipe = job.recipe().clone();
    BatchContext {
        recipe_json: serde_json::to_vec_pretty(&recipe).unwrap(),
        ground_spots: recipe.ground_spots.clone(),
        relief: recipe.relief,
        plate: recipe.plate,
        key_areas: strehl_edit::KeyAreasFile::of(&recipe),
        job,
        um_per_px: None,
        date: None,
        version: None,
    }
}

/// The Archive preset: the master, the settings that name the layer with its marks,
/// and its pixels. Opened with the setting on it is the same picture.
#[test]
fn c2_an_archive_keeps_the_layer_and_its_marks() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.25);
    let shown = |app: &StrehlApp| {
        let loaded = app.editor.loaded.as_ref().unwrap();
        loaded.image.render_sdr8(&app.editor.recipe).unwrap()
    };
    let picture = shown(&app);
    let mut library = Library::default();
    for preset in &mut library.presets {
        preset.enabled = preset.name == "Archive";
    }
    let out = photo.dir.path().join("exports");
    let master = app.editor.loaded.as_ref().unwrap().source.clone();
    let plan = || {
        let fields = crate::export_presets::NameFields {
            subject: "beetle",
            view: "top",
            preset: "",
            date: "2026-12-25",
        };
        plan_batch(
            &library,
            &library.template,
            &fields,
            &out,
            &master,
            &BatchText::default(),
            |p| p.exists(),
        )
        .unwrap()
    };
    let files = plan();
    let done = run_batch(
        files.clone(),
        &context(&mut app),
        &BatchProgress::new(&files),
    );
    assert!(done.failed.is_empty(), "{:?}", done.failed);
    let BatchOutput::Archive { recipe, .. } = &files[0].output else {
        panic!("no archive")
    };
    println!("c2: {:?}", photo.exports());
    let text = std::fs::read_to_string(recipe).unwrap();
    assert!(text.contains("\"version\": 2") && text.contains("drawn"));
    let kept = history_files_path(recipe).join(&app.editor.recipe.layers[0].sha256);
    assert!(kept.is_file());
    // Opened as a photograph of its own.
    let archived = files[0].path.clone();
    let edits = crate::edit_workspace::recipe_path(&archived);
    println!(
        "c2: its settings {} looked for {}",
        recipe.display(),
        edits.display()
    );
    let open = |app: &mut StrehlApp| {
        app.image_path = Some(archived.clone());
        app.result = Some(archived.clone());
        app.editor.open(archived.clone());
        settle(app, &ctx);
    };
    let mut other = photo.open_with_history(&ctx);
    open(&mut other);
    assert!(other.editor.loaded.is_some(), "{:?}", other.editor.error);
    assert_eq!(other.editor.recipe.layers.len(), 1);
    assert!(
        shown(&other) == picture,
        "the archive shows another picture"
    );
    // Its pixels gone: nothing is archived without them, and nothing half made stays.
    drop(other);
    let file = history_files_path(&photo.settings).join(&app.editor.recipe.layers[0].sha256);
    app.editor.flush().unwrap();
    drop(app);
    std::fs::remove_file(file).unwrap();
    let mut app = photo.open_with_history(&ctx);
    let before = photo.exports();
    let files = plan();
    let done = run_batch(
        files.clone(),
        &context(&mut app),
        &BatchProgress::new(&files),
    );
    println!("c2: without its pixels {:?}", done.failed);
    assert_eq!((done.failed.len(), photo.exports()), (1, before));
}

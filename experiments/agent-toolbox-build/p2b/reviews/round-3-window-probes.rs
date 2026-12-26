//! The reviewer's probes of the third round and of part c. Each says what ought to be: one that fails is a
//! finding, but those named `shows_`, which only print. Put in with two lines behind the `use` lines of
//! `app-edit-history-tests.rs`:
//!
//! #[path = "../../../experiments/agent-toolbox-build/p2b/reviews/round-3-window-probes.rs"]
//! mod review_probes_3;
use super::merge::{kept_as, merged, the_bench_says_so, worked_on_and_merged};
use super::*;
use crate::agent_interface::AgentCommand as C;
use crate::export_presets::Library;
use crate::export_station::*;
use std::time::{Duration, Instant};
use strehl_edit::history::{Master, NewLayer, Other, history_files_path};
use strehl_edit::{
    Backdrop, BackdropKey, ExportFormat, ExportSettings, LayerPixels, LayerPlace, OutputColorSpace,
};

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

fn held(photo: &Photo, long: Duration) -> std::thread::JoinHandle<()> {
    let file = std::fs::OpenOptions::new()
        .read(true)
        .write(true)
        .open(photo.history_file())
        .unwrap();
    file.lock().unwrap();
    std::thread::spawn(move || {
        std::thread::sleep(long);
        drop(file);
    })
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

fn png() -> ExportSettings {
    ExportSettings {
        format: ExportFormat::Png,
        hdr: false,
        color_space: OutputColorSpace::Srgb,
        ..Default::default()
    }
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

// ---- A. One more attack on each mend

/// M1: an agent's own record says "drawn over", a door with every general kind of call.
#[test]
fn a1_no_general_call_writes_a_merge_or_a_layer() {
    let (photo, _) = (Photo::new(), ());
    lay(&photo, LayerPlace::Before);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let begun = serde_json::from_str::<serde_json::Value>(text.lines().nth(1).unwrap()).unwrap();
    for kind in ["merge", "layer"] {
        for who in [agent_r(), Author::person("the person")] {
            let forged = Other {
                kind: kind.into(),
                what: begun["changes"].clone(),
                ..Other::default()
            };
            let done = photo.history().record(&who, &forged, &Say::default());
            assert!(done.is_err(), "{kind} by {}", who.name);
        }
    }
    // A step whose settings have a layer more, one less, or one with other marks.
    let whole = photo.history().settings(0).unwrap();
    let mut more = whole.clone();
    more.layers.push({
        let mut l = more.layers[0].clone();
        l.id = "99".into();
        l
    });
    let mut other = whole.clone();
    other.layers[0].marks = vec!["toned".into()];
    let mut none = whole.clone();
    none.layers.clear();
    for (what, recipe) in [("more", more), ("other", other), ("none", none.numbered())] {
        let done = photo.history().step(&agent_r(), &recipe, &Say::default());
        let now = photo.history().settings(0).unwrap().layers;
        println!("a1 {what}: {:?}", done.map(|d| d.lines).map_err(|e| e.to_string()));
        assert_eq!(now, whole.layers, "{what}");
    }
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
    println!(
        "a3: open {} why_not {:?} noticed {:?} export {:?}",
        app.editor.history.is_open(),
        app.editor.history.why_not,
        app.editor.history.snapshot()["noticed"],
        export.is_ok(),
    );
    let said = app.editor.history.snapshot().to_string() + &format!("{:?}", app.editor.error);
    assert!(
        export.is_err() || said.contains("master.tiff"),
        "another linear master is developed, and nobody is told"
    );
}

/// M3: a merge is taken back when the old photograph was kept and the old linear
/// master was not. Is it exported as the photograph?
#[test]
fn a3b_the_old_photograph_without_its_linear_master() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    the_bench_says_so(&photo);
    std::fs::remove_file(photo.path.with_file_name("the-first-linear.tiff")).unwrap();
    let mut app = photo.open_with_history(&ctx);
    let last = last_row(&app);
    app.editor.switch_step(&last);
    frames(&mut app, &ctx, Duration::from_secs(3), |_| false);
    quiet(&mut app, &ctx);
    let said = app.editor.history.stand().unwrap().of_the_picture.clone();
    let export = app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None);
    println!("a3b: {} {said:?} {:?}", source(&app), export.as_ref().err());
    assert!(export.is_err() && said.is_some());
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
    std::fs::write(&made, format!("{text}owed = [\"halo: look at the edge\"]\n")).unwrap();
    // As it lies there the picture is refused.
    strehl_cli::recipe_run::refuse_picture_without_marks(&photo.path).unwrap_err();
    the_bench_says_so(&photo);
    kept_as(&photo, "the-second");
    merged(&photo, 50000, Some("third = 3"));
    the_bench_says_so(&photo);
    let mut app = photo.open_with_history(&ctx);
    let last = last_row(&app);
    app.editor.switch_step(&last);
    assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| source(a)
        == "the-second-linear.tiff"));
    quiet(&mut app, &ctx);
    let said = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    println!("a4: {said:?}");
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
    assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| source(a)
        == "the-first-linear.tiff"));
    quiet(&mut app, &ctx);
    let said = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    println!("a4b: {said:?}");
    assert!(said.is_err(), "the marks of the first master are lost");
}

/// M5: the program ends (nobody goes to another photograph) while the file is held
/// for longer than it waits. An agent had worked in between. Opened again, both are there.
#[test]
fn a5_the_program_ends_under_a_long_lock() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    photo.agent(|r| r.global.tint = 7.0);
    let lock = held(&photo, Duration::from_secs(45));
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    app.editor.commit_edit();
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Contrast, 9.0)], 1.0);
    app.editor.commit_edit();
    let began = Instant::now();
    let told = app.editor.flush().map_err(|e| format!("{e:#}"));
    println!("a5: flush {told:?} after {:?}", began.elapsed());
    drop(app);
    lock.join().unwrap();
    std::thread::sleep(Duration::from_secs(3));
    let mut app = photo.open_with_history(&ctx);
    quiet(&mut app, &ctx);
    let now = app.editor.recipe.global;
    println!("a5: exposure {} contrast {} tint {}", now.exposure, now.contrast, now.tint);
    assert_eq!((now.exposure, now.contrast), (-0.5, 9.0), "an edit is lost");
    assert_eq!(now.tint, 7.0, "the agent's step is lost");
}

/// M6 and M7: the person leaves while an agent's command waits, and comes back. The
/// agent sends it once more: it is not done twice.
#[test]
fn a6_away_and_back_while_a_command_waits() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let other = Photo::new();
    let mut app = photo.open_with_history(&ctx);
    for tint in [1.0, 2.0, 3.0] {
        let mut adjustments = app.editor.recipe.global;
        adjustments.tint = tint;
        let set = C::SetAdjustments {
            adjustments,
            region_id: None,
        };
        command(&mut app, &ctx, "agent r", None, set).unwrap();
        quiet(&mut app, &ctx);
    }
    let lock = held(&photo, Duration::from_secs(8));
    let undo = C::Undo {};
    app.editor.history.signer = app.agent_signs(&undo, Some("agent r".into()), None).ok();
    let from = app.editor.history.asked();
    app.apply_agent_command(undo).unwrap();
    app.waits_for_the_history(from).unwrap();
    for path in [&other.path, &photo.path] {
        app.image_path = Some(path.clone());
        app.result = Some(path.clone());
        app.editor.open(path.clone());
        frames(&mut app, &ctx, Duration::from_secs(1), |a| a.editor.loaded.is_some());
    }
    let again = app.agent_signs(&C::Undo {}, Some("agent r".into()), None);
    println!("a6: again while it waits: {:?}", again.as_ref().err());
    let did = again.is_ok().then(|| {
        app.editor.history.signer = again.ok();
        let from = app.editor.history.asked();
        let done = app.apply_agent_command(C::Undo {}).map_err(|e| e.to_string());
        let asks = app.waits_for_the_history(from);
        println!("a6: it was taken: {done:?} {asks:?}");
    });
    frames(&mut app, &ctx, Duration::from_secs(15), |a| a.editor.loaded.is_some());
    lock.join().unwrap();
    quiet(&mut app, &ctx);
    let tint = photo.history().settings(0).unwrap().global.tint;
    println!("a6: tint {tint}, taken {did:?}");
    assert_eq!(tint, 2.0, "one undo was meant");
}

// ---- B. Layers that did not come by their own call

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
    let text = String::from_utf8_lossy(&after).into_owned();
    println!(
        "b1: {:?}, saved {saved:?}, version 2 in the file: {}",
        done.as_ref().err(),
        text.contains("\"version\": 2")
    );
    drop(app);
    let mut app = photo.open(&ctx);
    let read = app.editor.refuse_unread_settings("not exported");
    println!("b1: opened again: {:?}", read.map_err(|e| e.to_string()));
    move_slider(&mut app, &ctx, 1.0);
    assert!(before == after, "number 2 was written with the setting off");
}

/// A version that was kept with a layer, brought back with the setting off.
#[test]
fn b2_off_a_kept_version_brings_no_layer() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let n = lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.layers.len(), 1);
    let drained = |app: &mut StrehlApp| {
        let until = Instant::now() + Duration::from_secs(20);
        while app.photo_history_busy() && Instant::now() < until {
            app.poll_photo_history(&ctx);
            app.poll_editing(&ctx);
            std::thread::sleep(Duration::from_millis(3));
        }
    };
    app.save_edit_version("with the layer").unwrap();
    drained(&mut app);
    let id = app.catalog.photo_versions[0].id.clone();
    let row = app.editor.history.stand().unwrap().rows.iter().find(|r| r.n == n).unwrap().clone();
    app.editor.switch_step(&row);
    frames(&mut app, &ctx, Duration::from_secs(9), |a| a.editor.recipe.layers.is_empty());
    quiet(&mut app, &ctx);
    app.editor.flush().unwrap();
    drop(app);
    let before = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(before.contains("\"version\": 1"));
    let mut app = photo.open(&ctx);
    let done = app.restore_edit_version(&id).map_err(|e| e.to_string());
    drained(&mut app);
    println!("b2: {done:?} {:?}", version_error(&app));
    app.editor.changed = Some(Instant::now() - Duration::from_secs(1));
    settle(&mut app, &ctx);
    let _ = app.editor.flush();
    let after = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(!after.contains("\"version\": 2"), "number 2 was written with the setting off");
}

/// With the setting on, a kept version with a layer that is off by now comes back.
#[test]
fn b3_on_a_kept_version_with_a_layer_is_restored_or_refused_in_words() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let n = lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    let drained = |app: &mut StrehlApp| {
        let until = Instant::now() + Duration::from_secs(20);
        while app.photo_history_busy() && Instant::now() < until {
            app.poll_photo_history(&ctx);
            app.poll_editing(&ctx);
            std::thread::sleep(Duration::from_millis(3));
        }
    };
    app.save_edit_version("with the layer").unwrap();
    drained(&mut app);
    let id = app.catalog.photo_versions[0].id.clone();
    let row = app.editor.history.stand().unwrap().rows.iter().find(|r| r.n == n).unwrap().clone();
    app.editor.switch_step(&row);
    frames(&mut app, &ctx, Duration::from_secs(9), |a| a.editor.recipe.layers.is_empty());
    quiet(&mut app, &ctx);
    let done = app.restore_edit_version(&id).map_err(|e| e.to_string());
    drained(&mut app);
    // Frames alone: `quiet` takes a refusal out of the window's hand.
    frames(&mut app, &ctx, Duration::from_secs(3), |_| false);
    println!(
        "b3: status {:?}",
        app.photo_history_snapshot()["status"]
    );
    println!(
        "b3: {done:?} version error {:?} error {:?} note {:?} layers {}",
        version_error(&app),
        app.editor.error,
        app.editor.history.note,
        app.editor.recipe.layers.len()
    );
    let said = !version_error(&app).is_null()
        || app.editor.error.is_some()
        || app.editor.history.note.is_some();
    assert!(
        app.editor.recipe.layers.len() == 1 || said,
        "the version comes back without its layer, and nobody is told"
    );
}

/// The layer's file is written over while the window is open: before the next
/// export, is it seen?
#[test]
fn b4_a_file_swapped_under_an_open_window() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    let loaded = app.editor.loaded.as_ref().unwrap().image.clone();
    let right = loaded.render_sdr8(&app.editor.recipe).unwrap();
    let file = history_files_path(&photo.settings).join(&app.editor.recipe.layers[0].sha256);
    let other = LayerPixels::encode(SIZE, LayerPlace::Before, |_, _| ([0.0; 3], 1.0)).unwrap();
    std::fs::write(&file, other).unwrap();
    hand(&mut app, &ctx, Exposure, -0.25);
    hand(&mut app, &ctx, Exposure, 0.5);
    let now = loaded.render_sdr8(&app.editor.recipe).unwrap();
    let gone = app.editor.recipe.layers_not_shown();
    println!("b4: same picture {}, not shown {gone:?}", now == right);
    assert!(now == right || !gone.is_empty(), "other pixels are drawn");
}

// ---- C. The marks on every way out

/// The control interface's own `export`, by an agent, in each format.
#[test]
fn c1_the_control_interfaces_export_says_the_mark() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.layers.len(), 1);
    let out = photo.dir.path().join("exports");
    app.set_export_directory(out.clone()).unwrap();
    for (format, ending) in [("png", "png"), ("jpeg", "jpg"), ("tiff", "tiff"), ("avif", "avif")] {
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
        assert!(path.is_file(), "{:?} {:?}", version_error(&app), app.editor.error);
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
    let done = run_batch(files.clone(), &context(&mut app), &BatchProgress::new(&files));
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
    println!("c2: its settings {} looked for {}", recipe.display(), edits.display());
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
    assert!(shown(&other) == picture, "the archive shows another picture");
    // Its pixels gone: nothing is archived without them, and nothing half made stays.
    drop(other);
    let file = history_files_path(&photo.settings).join(&app.editor.recipe.layers[0].sha256);
    app.editor.flush().unwrap();
    drop(app);
    std::fs::remove_file(file).unwrap();
    let mut app = photo.open_with_history(&ctx);
    let before = photo.exports();
    let files = plan();
    let done = run_batch(files.clone(), &context(&mut app), &BatchProgress::new(&files));
    println!("c2: without its pixels {:?}", done.failed);
    assert_eq!((done.failed.len(), photo.exports()), (1, before));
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
    let done = run_batch(vec![file.clone()], &context(&mut app), &BatchProgress::new(&[file]));
    println!("c3: {:?} {:?}", done.failed, photo.exports());
    assert_eq!(photo.exports(), ["a.tiff"]);
}

/// An HDR picture leaves out a layer after the curve: neither the file nor the note
/// beside it says that it is drawn, and whoever exports is told that it is not there.
#[test]
fn c4_an_hdr_picture_does_not_say_what_it_leaves_out() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None); // an HDR picture needs the linear master
    lay(&photo, LayerPlace::After);
    let mut app = photo.open_with_history(&ctx);
    app.set_export_directory(photo.dir.path().join("exports")).unwrap();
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
    println!(
        "c4: answer {answer:?}\nfile {marks:?} note {note:?}\nstatus {:?} error {:?} note {:?}",
        app.status, app.editor.error, app.editor.history.note
    );
    let told = format!(
        "{answer:?} {} {:?} {:?}",
        app.status, app.editor.error, app.editor.history.note
    );
    assert!(marks.is_none() || told.contains("left out"), "nobody is told");
}

/// A description that fills its field: is the picture refused in words, or is the
/// mark lost?
#[test]
fn c5_a_full_description() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    let job = app.editor.freeze_export_job().unwrap();
    for length in [900, 1000, 2000, 2020, 2047] {
        let mut settings = png();
        settings.metadata.description = "d".repeat(length);
        if settings.metadata.validate().is_err() {
            continue;
        }
        let path = photo.dir.path().join(format!("exports/{length}.png"));
        let go = std::sync::atomic::AtomicBool::new(false);
        let done = job.export_with(&path, &settings, None, None, &go);
        println!("c5 {length}: {:?}", done.as_ref().map(|_| ()).map_err(|e| format!("{e:#}")));
        assert!(done.is_err() && !path.exists() || says(&path) == (true, true), "{length}");
    }
}

/// A cropped, turned and made smaller picture: the mark stays, and the layer lies
/// where it lies in the whole.
#[test]
fn c6_smaller_and_cropped() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::After);
    let mut app = photo.open_with_history(&ctx);
    let job = app.editor.freeze_export_job().unwrap();
    let go = std::sync::atomic::AtomicBool::new(false);
    let mut settings = png();
    settings.resize = Some(strehl_edit::Resize {
        long_edge: 48,
        filter: Default::default(),
    });
    let path = photo.dir.path().join("exports/small.png");
    job.export_with(&path, &settings, None, None, &go).unwrap();
    assert_eq!(says(&path), (true, true));
    let small = image::open(&path).unwrap().to_rgb8();
    println!("c6: {:?} {:?} {:?}", small.dimensions(), small.get_pixel(4, 4), small.get_pixel(20, 4));
    assert!(small.get_pixel(4, 4)[1].abs_diff(204) < 3);
    assert!(small.get_pixel(20, 4)[1] < 190);
    // Linear light in a TIFF: the same colour, 0.8 of the curve is 0.604.
    let linear = ExportSettings {
        format: ExportFormat::Tiff,
        linear: true,
        ..png()
    };
    let path = photo.dir.path().join("exports/linear.tiff");
    job.export_with(&path, &linear, None, None, &go).unwrap();
    let there = image::open(&path).unwrap().to_rgb16();
    println!("c6: linear {:?}", there.get_pixel(5, 5));
    assert!((f32::from(there.get_pixel(5, 5)[1]) / 65535.0 - 0.604).abs() < 0.01);
}

// ---- G. The black key

/// The ground is black, and a layer before the curve lights a part of it. Claim: it
/// goes black again, as for a heal.
#[test]
fn g1_a_layer_before_the_curve_does_not_light_the_ground() {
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
    let shown = || {
        let app = photo.open_with_history(&ctx);
        let loaded = app.editor.loaded.as_ref().unwrap();
        let whole = loaded.image.render_sdr8(&app.editor.recipe).unwrap();
        let at = |x: usize, y: usize| whole[(y * 96 + x) * 3];
        (at(10, 10), at(40, 50), at(80, 30))
    };
    println!("g1: without a layer {:?}", shown());
    let mut lit = Vec::new();
    for (light, side) in [(0.004, 24), (0.02, 24), (0.2, 24), (0.2, 4)] {
        let new = layer_of(&photo, LayerPlace::Before, light, side);
        let done = photo.history().layer(&agent_r(), &new, &Say::default()).unwrap();
        let at = if side == 4 { 2 } else { 10 };
        let app = photo.open_with_history(&ctx);
        let loaded = app.editor.loaded.as_ref().unwrap();
        let whole = loaded.image.render_sdr8(&app.editor.recipe).unwrap();
        let now = whole[(at * 96 + at) * 3];
        println!("g1: light {light} over {side} px: the ground there is {now} of 255");
        if now > 0 {
            lit.push((light, side, now));
        }
        drop(app);
        let take = Take {
            number: Some(done.lines[0]),
            ..Take::default()
        };
        photo.history().undo(&agent_r(), &take).unwrap();
    }
    assert!(lit.is_empty(), "the ground is lit: {lit:?}");
}

/// Only so that the names are used where a probe is left out.
#[allow(dead_code)]
fn unused(m: Master) -> Master {
    m
}

/// M2, another way: near spellings of the acted-on kinds, by both general calls, and a line of a merge by hand
/// with its check right. The merge that is taken back stays taken back.
#[test]
fn a2_near_spellings_of_a_merge_bring_nothing_back() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let step = the_bench_says_so(&photo);
    let mut history = photo.history();
    let take = Take {
        number: Some(step),
        ..Take::default()
    };
    history.undo(&Author::person("the person"), &take).unwrap();
    let before = format!("{:?}", history.master());
    for kind in ["merge", "Merge", " merge", "merge ", "merged", "MERGE"] {
        let words = Other {
            kind: kind.into(),
            what: serde_json::json!({"master": "result.tiff", "marks": []}),
            marks: Vec::new(),
            reaches: None,
            files: Vec::new(),
        };
        for tried in [false, true] {
            let done = match tried {
                true => history.tried(&agent_r(), &words, &Say::default()),
                false => history.record(&agent_r(), &words, &Say::default()),
            };
            let now = format!("{:?}", history.master());
            println!(
                "a2 {kind:?} tried {tried}: {:?}; the master as before: {}",
                done.map(|d| d.lines).map_err(|e| e.to_string()),
                now == before
            );
            assert_eq!(now, before, "{kind:?}, tried {tried}");
        }
    }
}

/// M8, another way: two exports of two agents wait at once, and a third asks for a look. None waits for another.
#[test]
fn a8_two_exports_wait_and_a_look_is_answered() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let door = photo.dir.path().join("door");
    app.agent.starting = Some(crate::jobs::spawn_task("test-agent-start", move |_| {
        crate::agent_interface::AgentBridge::start(&door)
    }));
    let published = photo.dir.path().join("published.json");
    app.agent_session_out = Some(published.clone());
    let until = Instant::now() + Duration::from_secs(20);
    while !published.exists() && Instant::now() < until {
        app.poll_agent(&ctx);
        std::thread::sleep(Duration::from_millis(5));
    }
    let pointer: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&published).unwrap()).unwrap();
    let session = PathBuf::from(pointer["session"].as_str().unwrap());
    let ask = |who: &str, command: C, revision: Option<u64>| {
        let (session, who) = (session.clone(), who.to_string());
        std::thread::spawn(move || {
            let request = crate::agent_interface::AgentRequest {
                expected_revision: revision,
                author: Some(who),
                why: None,
                command,
            };
            crate::agent_interface::ask_as_an_agent(&session, request).map_err(|e| e.to_string())
        })
    };
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    app.editor.drag = Some(Default::default());
    photo.agent(|r| r.global.tint = 5.0);
    let play = |app: &mut StrehlApp, long: u64, done: &dyn Fn() -> bool| {
        let begun = Instant::now();
        while !done() && begun.elapsed() < Duration::from_millis(long) {
            app.poll_agent(&ctx);
            app.poll_editing(&ctx);
            app.observe_edits(&ctx);
            std::thread::sleep(Duration::from_millis(3));
        }
        begun.elapsed()
    };
    play(&mut app, 2500, &|| false);
    let look = ask("agent r", C::Snapshot {}, None);
    play(&mut app, 5000, &|| look.is_finished());
    let revision = look.join().unwrap().unwrap().data["revision"].as_u64();
    let one = ask("agent r", C::ExportTickedPresets {}, revision);
    let two = ask("agent s", C::ExportTickedPresets {}, revision);
    play(&mut app, 500, &|| false);
    let look = ask("agent t", C::Snapshot {}, None);
    let took = play(&mut app, 15000, &|| look.is_finished());
    println!(
        "a8: exports finished {} and {}; a look took {} ms",
        one.is_finished(),
        two.is_finished(),
        took.as_millis()
    );
    assert!(took < Duration::from_secs(2), "the look waits behind them");
    app.editor.drag = None;
    play(&mut app, 30000, &|| one.is_finished() && two.is_finished());
    assert!(one.is_finished() && two.is_finished(), "an export never answers");
    for (who, asked) in [("r", one), ("s", two)] {
        println!("a8 {who}: {:?}", asked.join().unwrap().map(|r| r.error));
    }
}

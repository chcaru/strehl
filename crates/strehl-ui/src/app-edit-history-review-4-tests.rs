//! The reviewer's probes of the fourth round (`reviews/round-4-window-probes.rs`), and what they led to: an export never
//! lacks a layer without a word (O2), a file for both screens says what is in it (O1), a linear master that is gone stops an
//! export (O4), a refused archive leaves nothing (O5), and only the person's word lets a layer into a library (O3).
use super::merge::{kept_as, merged, the_bench_says_so};
use super::*;
use crate::agent_interface::AgentCommand as C;
use crate::export_station::*;
use std::time::{Duration, Instant};
use strehl_edit::history::{NewLayer, history_files_path};
use strehl_edit::{ExportFormat, ExportSettings, LayerPixels, LayerPlace};

const SIZE: [u32; 2] = [96, 64];

fn agent_r() -> Author {
    Author::agent("agent r")
}

fn person() -> Author {
    Author::person("the person")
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

fn lay(photo: &Photo, curve: LayerPlace) -> u64 {
    strehl_edit::allow_layers(photo.settings.parent().unwrap(), true).unwrap();
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut history = History::begin(&photo.settings, &on_disk).unwrap();
    let file = photo.dir.path().join("layer");
    let at = |x: u32, y: u32| ([0.8; 3], if x < 24 && y < 24 { 1.0 } else { 0.0 });
    std::fs::write(&file, LayerPixels::encode(SIZE, curve, at).unwrap()).unwrap();
    let new = NewLayer {
        file,
        strength: 1.0,
        marks: vec!["drawn".into()],
        ..NewLayer::default()
    };
    let done = history.layer(&agent_r(), &new, &Say::default()).unwrap();
    done.lines[0]
}

fn versions(app: &mut StrehlApp, ctx: &egui::Context) {
    let until = Instant::now() + Duration::from_secs(20);
    while app.photo_history_busy() && Instant::now() < until {
        app.poll_photo_history(ctx);
        app.poll_editing(ctx);
        std::thread::sleep(Duration::from_millis(3));
    }
}

fn may_an_agent_export(app: &StrehlApp) -> Result<(), String> {
    let asked = app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None);
    asked.map(|_| ()).map_err(|e| e.to_string())
}

fn context(app: &mut StrehlApp) -> BatchContext {
    let job = app.editor.freeze_export_job().unwrap();
    let recipe = job.recipe().clone();
    BatchContext {
        recipe_json: serde_json::to_vec_pretty(&recipe).unwrap(),
        ground_spots: recipe.ground_spots.clone(),
        relief: strehl_edit::ReliefFile::of(&recipe),
        plate: recipe.plate,
        key_areas: strehl_edit::KeyAreasFile::of(&recipe),
        job,
        um_per_px: None,
        date: None,
        version: None,
    }
}

/// N1: settings of number 2 whose list of layers is empty, and number 2 for a photograph that has none.
#[test]
fn r1_off_number_2_without_a_layer() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open(&ctx);
    app.result_viewer.source_size = SIZE;
    let mut recipe = serde_json::to_value(app.editor.recipe.clone()).unwrap();
    recipe["version"] = 2.into();
    recipe["global"]["contrast"] = 5.0.into();
    let set = C::SetDevelop {
        recipe: serde_json::from_value(recipe).unwrap(),
    };
    let done = app.apply_agent_command(set).map_err(|e| format!("{e:#}"));
    app.editor.changed = Some(Instant::now() - Duration::from_secs(1));
    settle(&mut app, &ctx);
    let _ = app.editor.flush();
    let text = std::fs::read_to_string(&photo.settings).unwrap();
    println!("r1: {done:?}; {}", text.contains("\"version\": 2"));
    assert!(!text.contains("\"version\": 2"));
}

/// N2: a window of this build with the setting OFF has the photograph open. Then a layer is laid from outside. Is an
/// export from that window refused, or is the person told that a layer is not in it?
#[test]
fn r2_a_window_that_was_open_with_the_setting_off() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open(&ctx);
    app.result_viewer.source_size = SIZE;
    lay(&photo, LayerPlace::After);
    frames(&mut app, &ctx, Duration::from_secs(3), |_| false);
    let may = app
        .editor
        .refuse_unread_settings("not exported")
        .and_then(|()| app.editor.refuse_without_marks());
    let may = may.map_err(|e| e.to_string());
    let told = app.editor.error.clone();
    let layers = app
        .editor
        .freeze_export_job()
        .map(|j| j.recipe().layers.len())
        .ok_or("no job");
    println!("r2: refused {may:?}, told {told:?}, the job has {layers:?} layers");
    assert!(
        may.is_err() || told.is_some() || layers.is_err(),
        "exported without the layer, and nobody is told"
    );
}

/// N2: the same window with the setting on, which exports at the very moment, before it has looked.
#[test]
fn r2b_a_window_with_the_setting_on_exports_at_once() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    lay(&photo, LayerPlace::After);
    let agent = may_an_agent_export(&app);
    let person = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    let layers = app
        .editor
        .freeze_export_job()
        .map(|j| j.recipe().layers.len());
    println!(
        "r2b: agent {agent:?}, person {person:?}, layers {layers:?}, behind {}",
        app.editor.history.is_behind()
    );
    // Whoever asks in that moment is told, and asks again.
    assert!(person.unwrap_err().contains("ask again in a moment"));
    let came = frames(&mut app, &ctx, Duration::from_secs(9), |a| {
        a.editor.recipe.layers.len() == 1
    });
    println!("r2b: it came: {came}");
    assert!(came);
    app.editor.refuse_without_marks().unwrap();
}

/// N2: laid, then taken back: the settings file is again what it was, but for its order. And with a history that is
/// read-only the file is not touched.
#[test]
fn r2c_taken_back_the_file_is_as_before() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    let read = || {
        serde_json::from_slice::<serde_json::Value>(&std::fs::read(&photo.settings).unwrap())
            .unwrap()
    };
    let before = read();
    let n = lay(&photo, LayerPlace::Before);
    assert_eq!(read()["version"], 2);
    let take = Take {
        number: Some(n),
        ..Take::default()
    };
    photo.history().undo(&agent_r(), &take).unwrap();
    println!("r2c: same {}", read() == before);
    assert_eq!(read(), before);
    photo.history().redo(&agent_r(), 0).unwrap();
    assert_eq!(read()["version"], 2);
}

/// N4: three merges, the first master marked, each kept with its record; the first one's record beside its LINEAR copy.
#[test]
fn r4_back_over_two_merges_to_a_marked_first_master() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, Some("first = 1"));
    let made = format!("{}.made.toml", photo.path.display());
    let text = std::fs::read_to_string(&made).unwrap();
    std::fs::write(&made, format!("{text}{}", super::merge::MARKED)).unwrap();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    let beside = |name: &str| photo.path.with_file_name(name);
    kept_as(&photo, "the-first");
    std::fs::copy(&made, beside("the-first.tiff.made.toml")).unwrap();
    merged(&photo, 30000, Some("second = 2"));
    let second = the_bench_says_so(&photo);
    kept_as(&photo, "the-second");
    std::fs::copy(&made, beside("the-second.tiff.made.toml")).unwrap();
    merged(&photo, 50000, Some("third = 3"));
    let third = the_bench_says_so(&photo);
    let back = |n: u64| {
        let take = Take {
            number: Some(n),
            ..Take::default()
        };
        photo.history().undo(&person(), &take).unwrap();
    };
    back(third);
    let marks = photo.history().marks_of_the_picture();
    println!("r4: on the second: {marks:?}");
    assert!(marks.is_empty());
    back(second);
    println!(
        "r4: on the first: {:?}",
        photo.history().marks_of_the_picture()
    );
    std::fs::remove_file(beside("the-first.tiff.made.toml")).unwrap();
    let mut app = photo.open_with_history(&ctx);
    assert!(frames(&mut app, &ctx, Duration::from_secs(9), |a| source(
        a
    ) == "the-first-linear.tiff"));
    let said = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    println!("r4: {said:?}");
    assert!(said.is_err());
}

/// N7: a version kept with the layer on and other sliders is brought back while the layer stands: it is there once,
/// and a version from before the layer does not take it off without a word.
#[test]
fn r7_a_version_from_before_the_layer() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, 0.5);
    app.save_edit_version("before the layer").unwrap();
    versions(&mut app, &ctx);
    let id = app.catalog.photo_versions[0].id.clone();
    lay(&photo, LayerPlace::Before);
    assert!(frames(&mut app, &ctx, Duration::from_secs(9), |a| a
        .editor
        .recipe
        .layers
        .len()
        == 1));
    hand(&mut app, &ctx, Exposure, -0.5);
    app.restore_edit_version(&id).unwrap();
    versions(&mut app, &ctx);
    quiet(&mut app, &ctx);
    let status = app.photo_history_snapshot()["status"].to_string();
    println!(
        "r7: {status}; layers {} exposure {}",
        app.editor.recipe.layers.len(),
        app.editor.recipe.global.exposure
    );
    assert_eq!(
        (
            app.editor.recipe.layers.len(),
            app.editor.recipe.global.exposure
        ),
        (1, 0.5)
    );
    assert!(status.contains("stays"));
}

/// N8: one file for SDR and HDR (a gain map). Its SDR half is what most programs show, and it has the layer after the
/// curve. Does the file say the mark, and does the record call the layer left out?
#[test]
fn r8_a_gain_map_file_has_the_drawn_light() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None);
    lay(&photo, LayerPlace::After);
    let mut app = photo.open_with_history(&ctx);
    let settings = ExportSettings {
        format: ExportFormat::Avif,
        hdr: true,
        gain_map: true,
        quality: 90,
        speed: 10,
        ..Default::default()
    };
    let job = app.editor.freeze_export_job().unwrap();
    let mut plain = job.recipe().clone();
    plain.layers.clear();
    let loaded = app.editor.loaded.as_ref().unwrap();
    let base = |r: &strehl_edit::DevelopmentRecipe| {
        let both = strehl_edit::gain_map_renditions(&loaded.image, r, &settings);
        both.unwrap().1
    };
    let moved = base(job.recipe())
        .iter()
        .zip(&base(&plain.numbered()))
        .any(|(a, b)| a != b);
    let path = photo.dir.path().join("exports/both.avif");
    let go = std::sync::atomic::AtomicBool::new(false);
    let report = job.export_with(&path, &settings, None, None, &go).unwrap();
    let bytes = std::fs::read(&path).unwrap();
    let in_file = bytes.windows(15).any(|w| *w == b"Marked by Strehl"[..15]);
    let note = std::fs::read_to_string(format!("{}.made.toml", path.display())).unwrap_or_default();
    println!(
        "r8: the SDR half has the layer: {moved}; marks {:?}, left out {:?}, in the file {in_file}\n{note}",
        report.marks, report.layers_left_out
    );
    assert!(!moved || in_file, "drawn light in the file, and no mark");
}

/// N9: the linear master is gone. The window then develops the photograph that has its tone already, under the same
/// steps. May an agent export it?
#[test]
fn r9_the_linear_master_is_gone() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    let was = source(&app);
    drop(app);
    std::fs::remove_file(photo.path.with_file_name("master.tiff")).unwrap();
    let app = photo.open_with_history(&ctx);
    let export = may_an_agent_export(&app);
    println!(
        "r9: {was} then {}; export {export:?}; noticed {}",
        source(&app),
        app.editor.history.snapshot()["noticed"]
    );
    assert!(
        export.is_err(),
        "an agent exports another kind of picture under the same steps"
    );
    // The person neither, and both hear the way out.
    let why = app.editor.refuse_without_marks().unwrap_err().to_string();
    assert!(why.contains("Put that master.tiff back"), "{why}");
    assert_eq!(export.unwrap_err(), why);
}

/// N9: the window is open when another program writes master.tiff anew. The next thing that is asked: an export.
#[test]
fn r9b_the_linear_master_is_replaced_under_an_open_window() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    let toned = std::fs::read(&photo.path).unwrap();
    merged(&photo, 40000, None);
    std::fs::write(&photo.path, toned).unwrap();
    // A step of an agent from outside is refused by the program at once.
    let step = photo
        .history()
        .tried(&agent_r(), &Default::default(), &Say::default());
    println!(
        "r9b: from outside: {:?}",
        step.map(|_| ()).map_err(|e| e.to_string())
    );
    hand(&mut app, &ctx, Exposure, 0.25);
    let saved = app.editor.flush().map_err(|e| e.to_string());
    frames(&mut app, &ctx, Duration::from_secs(4), |_| false);
    println!(
        "r9b: saved {saved:?}, open {}, why {:?}, note {:?}, error {:?}",
        app.editor.history.is_open(),
        app.editor.history.why_not,
        app.editor.history.note,
        app.editor.error
    );
    let text = std::fs::read_to_string(&photo.settings).unwrap();
    assert!(
        text.contains("0.25") || app.editor.error.is_some() || app.editor.history.note.is_some(),
        "an edit is lost, unsaid"
    );
}

/// N10: the settings' name is taken, not the picture's; a folder of that name with another's pixels stays as it was;
/// and the name of a side file is taken, which is written last.
#[test]
fn r10_a_refused_archive_in_two_other_ways() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before);
    let mut app = photo.open_with_history(&ctx);
    let out = photo.dir.path().join("exports");
    let archive = |name: &str| BatchFile {
        preset: "Archive".into(),
        path: out.join(format!("{name}.tiff")),
        output: BatchOutput::Archive {
            master: photo.path.clone(),
            recipe: out.join(format!("{name}.strehl-edits.json")),
        },
    };
    let settings = out.join("a.strehl-edits.json");
    std::fs::write(&settings, b"somebody's").unwrap();
    let pixels = history_files_path(&settings);
    std::fs::create_dir_all(&pixels).unwrap();
    std::fs::write(pixels.join("other"), b"another's").unwrap();
    let file = archive("a");
    let done = run_batch(
        vec![file.clone()],
        &context(&mut app),
        &BatchProgress::new(&[file]),
    );
    println!("r10: {:?} {:?}", done.failed, photo.exports());
    assert_eq!(photo.exports(), ["a.strehl-edits.json", "a.strehl-history"]);
    assert_eq!(std::fs::read(&settings).unwrap(), b"somebody's");
    assert_eq!(std::fs::read_dir(&pixels).unwrap().count(), 1);
    // The side file of Relief is there already.
    let file = archive("b");
    let side = strehl_edit::relief_path(&out.join("b.strehl-edits.json"));
    std::fs::write(&side, b"somebody's").unwrap();
    let mut with = context(&mut app);
    with.relief = strehl_edit::ReliefFile::new(0.5);
    let done = run_batch(vec![file.clone()], &with, &BatchProgress::new(&[file]));
    let left: Vec<String> = photo
        .exports()
        .into_iter()
        .filter(|n| n.starts_with("b."))
        .collect();
    println!("r10: side file taken: {:?} {left:?}", done.failed);
    assert!(
        done.failed.is_empty() || left.len() == 1,
        "left behind: {left:?}"
    );
}

/// O2, with a second program that knows no layers: the setting off, and the layer taken off again. Nothing stands in the way then.
#[test]
fn an_export_is_free_again_once_the_layer_is_gone() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open(&ctx);
    app.result_viewer.source_size = SIZE;
    app.editor.refuse_without_marks().unwrap();
    let n = lay(&photo, LayerPlace::Before);
    let why = app.editor.refuse_without_marks().unwrap_err().to_string();
    assert!(why.contains("STREHL_EDIT_HISTORY=on"), "{why}");
    let export = photo.dir.path().join("exports/a.png");
    let png = ExportSettings {
        format: ExportFormat::Png,
        hdr: false,
        ..Default::default()
    };
    app.editor
        .export_with_settings(export.clone(), png)
        .unwrap_err();
    assert!(!export.exists());
    let take = Take {
        number: Some(n),
        ..Take::default()
    };
    photo.history().undo(&agent_r(), &take).unwrap();
    app.editor.refuse_without_marks().unwrap();
}

/// O3: a desktop that starts, or opens a photograph, with the setting on leaves no word anywhere. The person's click does, in
/// the desktop's own library alone.
#[test]
fn a_start_leaves_no_word_and_a_click_only_in_this_library() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let folder = photo.settings.parent().unwrap().to_owned();
    let words = || {
        let mut there: Vec<_> = folder
            .ancestors()
            .take(3)
            .map(|f| f.join(strehl_edit::LIBRARY_KEEPS))
            .collect();
        there.retain(|f| f.is_file());
        there
    };
    let mut app = photo.open_with_history(&ctx);
    // A trial desktop with a library elsewhere.
    let elsewhere = tempfile::tempdir().unwrap();
    app.editor.history.library = Some(elsewhere.path().to_owned());
    frames(&mut app, &ctx, Duration::from_millis(300), |_| false);
    let why = app.editor.allow_layers(true).unwrap_err().to_string();
    assert!(why.contains("not in the library of this window"), "{why}");
    assert!(words().is_empty() && std::fs::read_dir(elsewhere.path()).unwrap().count() == 0);
    assert_eq!(app.editor.history.layers_allowed, None);
    app.editor.history.library = Some(folder.clone());
    app.editor.allow_layers(true).unwrap();
    assert_eq!(
        (words().len(), app.editor.history.layers_allowed),
        (1, Some(true))
    );
    strehl_edit::refuse_unless_kept(&photo.settings, None, 3).unwrap();
    app.editor.allow_layers(false).unwrap();
    assert_eq!(app.editor.history.layers_allowed, Some(false));
    strehl_edit::refuse_unless_kept(&photo.settings, None, 2).unwrap_err();
}

/// O3: an older Strehl opened the library all the same, and wrote number 1 over a layer. The next opening says so by the layer's
/// name, the layer stays on, and the library's word is taken back.
#[test]
fn a_layer_that_an_older_strehl_lost_is_noticed_and_the_word_goes() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let before = std::fs::read(&photo.settings).unwrap();
    let mut app = photo.open_with_history(&ctx);
    app.editor.history.library = photo.settings.parent().map(Into::into);
    app.editor.allow_layers(true).unwrap();
    lay(&photo, LayerPlace::Before);
    assert!(frames(&mut app, &ctx, Duration::from_secs(9), |a| a
        .editor
        .recipe
        .layers
        .len()
        == 1));
    // Nothing was lost yet.
    frames(&mut app, &ctx, Duration::from_secs(2), |_| false);
    assert_eq!(
        app.editor.history.snapshot()["noticed"],
        serde_json::json!([])
    );
    std::fs::write(&photo.settings, &before).unwrap();
    // The open window shows the layer, so its export has it: nothing is in the way.
    app.editor.refuse_without_marks().unwrap();
    drop(app);
    // The next opening sees what happened.
    let mut app = photo.open_with_history(&ctx);
    app.editor.history.library = photo.settings.parent().map(Into::into);
    app.editor.look_whether_layers_are_allowed();
    let noticed = app.editor.history.snapshot()["noticed"].to_string();
    assert!(noticed.contains("without the layer of"), "{noticed}");
    assert_eq!(app.editor.recipe.layers.len(), 1);
    let why = strehl_edit::refuse_unless_kept(&photo.settings, None, 2)
        .unwrap_err()
        .to_string();
    assert!(why.contains("without its layer"), "{why}");
    assert_eq!(app.editor.history.layers_allowed, Some(false));
}

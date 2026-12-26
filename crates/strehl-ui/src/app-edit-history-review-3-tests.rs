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

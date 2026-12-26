//! The reviewer's probes of the fifth round: numbers written by hand, debts without a history, a file for both screens with two
//! layers, a nearer word, a loss that an open window writes over, and a history that breaks after a layer was laid.
use super::*;
use std::time::{Duration, Instant};
use strehl_edit::history::{NewLayer, Reads};
use strehl_edit::{ExportFormat, ExportSettings, LayerPixels, LayerPlace};

const SIZE: [u32; 2] = [96, 64];
const LINE: &str = "the pass crossed: X = 1: NOT TIMED: no timing";

fn frames(app: &mut StrehlApp, ctx: &egui::Context, long: u64, done: impl Fn(&StrehlApp) -> bool) -> bool {
    let until = Instant::now() + Duration::from_millis(long);
    while !done(app) {
        if Instant::now() > until {
            return false;
        }
        std::thread::sleep(Duration::from_millis(5));
        app.poll_editing(ctx);
    }
    true
}

fn lay(photo: &Photo, curve: LayerPlace, x0: u32, owed: &[&str]) -> u64 {
    strehl_edit::allow_layers(photo.settings.parent().unwrap(), true).unwrap();
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut history = History::begin(&photo.settings, &on_disk).unwrap();
    let file = photo.dir.path().join("layer");
    let at = |x: u32, y: u32| ([0.8; 3], if (x0..x0 + 20).contains(&x) && y < 24 { 1.0 } else { 0.0 });
    std::fs::write(&file, LayerPixels::encode(SIZE, curve, at).unwrap()).unwrap();
    let new = NewLayer {
        file,
        strength: 1.0,
        marks: vec![if owed.is_empty() { "drawn" } else { "mixed" }.into()],
        owed: owed.iter().map(|s| s.to_string()).collect(),
        reads: Reads::Nothing,
        ..NewLayer::default()
    };
    history.layer(&Author::agent("agent r"), &new, &Say::default()).unwrap().lines[0]
}

/// As the window starts, whether the history opens or not.
fn open(photo: &Photo, ctx: &egui::Context, on: bool) -> StrehlApp {
    let mut app = photo.open(ctx);
    app.editor = Default::default();
    app.editor.history.on = on;
    app.editor.recovery_root = Some(photo.dir.path().join("recovered-edits"));
    app.editor.open(photo.path.clone());
    settle(&mut app, ctx);
    app.result_viewer.source_size = SIZE;
    app
}

fn may(app: &StrehlApp) -> String {
    let may = app.editor.refuse_unread_settings("not exported").and_then(|()| app.editor.refuse_without_marks());
    may.map_or_else(|e| format!("refused: {}", e.to_string().chars().take(170).collect::<String>()), |()| "ALLOWED".into())
}

fn read(photo: &Photo) -> serde_json::Value {
    serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap()
}

fn png() -> ExportSettings {
    ExportSettings { format: ExportFormat::Png, hdr: false, ..Default::default() }
}

fn record(path: &std::path::Path) -> String {
    let text = std::fs::read_to_string(format!("{}.made.toml", path.display())).unwrap_or("no record".into());
    text.lines().filter(|l| !l.starts_with("picture")).collect::<Vec<_>>().join(" ; ")
}

/// Settings whose number and layers do not go together, the setting off and on: exported? written over?
#[test]
fn n1_numbers_written_by_hand() {
    let ctx = egui::Context::default();
    for on in [false, true] {
        for (name, number, owed, empty) in [
            ("3, no debt", 3, None, false),
            ("2, with a debt", 2, Some(serde_json::json!(["NOT TIMED"])), false),
            ("1, with a layer", 1, None, false),
            ("4, with a debt", 4, Some(serde_json::json!(["NOT TIMED"])), false),
            ("3, no layer", 3, None, true),
            ("3, a debt of its own words", 3, Some(serde_json::json!(["look at the claw"])), false),
            ("3, a debt that is a word", 3, Some(serde_json::json!("NOT TIMED")), false),
            ("3, an empty debt", 3, Some(serde_json::json!([])), false),
        ] {
            let photo = Photo::new();
            lay(&photo, LayerPlace::Before, 0, &[]);
            std::fs::remove_file(photo.history_file()).unwrap();
            let mut said = read(&photo);
            said["version"] = number.into();
            if let Some(owed) = owed {
                said["layers"][0]["owed"] = owed;
            }
            if empty {
                said["layers"] = serde_json::json!([]);
            }
            std::fs::write(&photo.settings, serde_json::to_vec_pretty(&said).unwrap()).unwrap();
            let before = std::fs::read(&photo.settings).unwrap();
            let mut app = open(&photo, &ctx, on);
            let (layers, answer) = (app.editor.recipe.layers.len(), may(&app));
            let path = photo.dir.path().join("exports/a.png");
            let made = app.editor.export_with_settings(path.clone(), png()).is_ok();
            if made {
                frames(&mut app, &ctx, 20_000, |a| a.editor.exporting.is_none());
            }
            let of_it = if path.is_file() { record(&path) } else { "no file".into() };
            move_slider(&mut app, &ctx, 1.0);
            let _ = app.editor.flush();
            frames(&mut app, &ctx, 400, |_| false);
            let same = std::fs::read(&photo.settings).unwrap() == before;
            println!("n1: on {on}, {name}: shows {layers} layers; {answer}; {of_it}; the file {}",
                if same { "stays".into() } else { format!("is written: number {}, {} layers", read(&photo)["version"], read(&photo)["layers"].as_array().map_or(0, Vec::len)) });
            assert!(layers > 0 || empty || (answer != "ALLOWED" && same), "{name}");
        }
    }
}

/// A photograph with a debt whose history is not there, as an archive's: the debt is said, in the step too.
#[test]
fn n2_a_debt_without_a_history() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    lay(&photo, LayerPlace::Before, 0, &["NOT TIMED", LINE]);
    std::fs::remove_file(photo.history_file()).unwrap();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    frames(&mut app, &ctx, 1500, |_| false);
    let rows = &app.editor.history.stand().unwrap().rows;
    println!("n2: {:?}", rows.iter().map(|r| (r.n, r.who.clone(), r.says.clone())).collect::<Vec<_>>());
    println!("n2: the file: {} {}", read(&photo)["version"], read(&photo)["layers"][0]["owed"]);
    let needs: Vec<String> = std::fs::read_to_string(photo.history_file()).unwrap().lines()
        .filter_map(|l| serde_json::from_str::<serde_json::Value>(l).ok()).map(|v| v["needs"].to_string()).collect();
    println!("n2: needs of the lines {needs:?}");
    let path = photo.dir.path().join("exports/a.png");
    app.editor.export_with_settings(path.clone(), png()).unwrap();
    frames(&mut app, &ctx, 20_000, |a| a.editor.exporting.is_none());
    println!("n2: {}", record(&path));
    assert!(record(&path).contains("NOT TIMED") && read(&photo)["version"] == 3);
}

/// A file for both screens, a pure HDR one and a plain one, of a drawn layer before the curve and an owing one after it.
#[test]
fn n3_two_layers_in_three_kinds_of_file() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    super::merge::merged(&photo, 9000, None);
    lay(&photo, LayerPlace::Before, 0, &[]);
    lay(&photo, LayerPlace::After, 40, &["NOT TIMED", LINE]);
    let mut app = photo.open_with_history(&ctx);
    let job = app.editor.freeze_export_job().unwrap();
    for (name, format, hdr, gain_map) in [("plain", ExportFormat::Avif, false, false), ("hdr", ExportFormat::Avif, true, false),
        ("both", ExportFormat::Avif, true, true), ("jpeg", ExportFormat::Jpeg, false, false), ("tiff", ExportFormat::Tiff, false, false)] {
        let settings = ExportSettings { format, hdr, gain_map, quality: 90, speed: 10, ..Default::default() };
        let path = photo.dir.path().join(format!("exports/{name}.{}", if name.len() == 4 { name } else { "avif" }));
        let go = std::sync::atomic::AtomicBool::new(false);
        match job.export_with(&path, &settings, None, None, &go) {
            Ok(report) => {
                let bytes = std::fs::read(&path).unwrap();
                let at = bytes.windows(18).position(|w| w == b"Marked by Strehl: ");
                let words = at.map(|i| String::from_utf8_lossy(&bytes[i + 18..(i + 60).min(bytes.len())]).chars().take_while(|c| !c.is_control() && *c != '<').collect::<String>());
                println!("n3: {name}: marks {:?}, owed {}, left out {:?}, only in SDR {:?}\n    in the file {words:?}\n    beside it {}",
                    report.marks, report.owed.len(), report.layers_left_out, report.layers_only_in_sdr, record(&path));
            }
            Err(e) => println!("n3: {name}: {e:#}"),
        }
    }
}

/// The person clicks "Allow layers", and a folder nearer to the photograph has a word that says no.
#[test]
fn n5_a_nearer_word_says_no() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let run = photo.settings.parent().unwrap().to_owned();
    let mut app = photo.open_with_history(&ctx);
    let library = run.parent().unwrap().to_owned();
    app.editor.history.library = Some(library.clone());
    std::fs::write(run.join("strehl-keeps.json"), "{\"format\": 1, \"settings_number\": 2}").unwrap();
    app.editor.look_whether_layers_are_allowed();
    let got = app.editor.allow_layers(true).map_err(|e| e.to_string());
    println!("n5: the click {got:?}; allowed {:?}; the root's word {}; note {:?}", app.editor.history.layers_allowed,
        library.join("strehl-keeps.json").is_file(), app.editor.history.note);
    let _ = std::fs::remove_file(library.join("strehl-keeps.json"));
}

/// An older Strehl writes number 1 under an open window that shows the layer, and then a hand works in this window.
#[test]
fn n6_an_open_window_writes_over_a_loss() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let before = std::fs::read(&photo.settings).unwrap();
    let mut app = photo.open_with_history(&ctx);
    app.editor.history.library = photo.settings.parent().map(Into::into);
    lay(&photo, LayerPlace::Before, 0, &[]);
    assert!(frames(&mut app, &ctx, 9000, |a| a.editor.recipe.layers.len() == 1));
    frames(&mut app, &ctx, 1500, |_| false);
    std::fs::write(&photo.settings, &before).unwrap();
    hand(&mut app, &ctx, Exposure, -0.5);
    let flushed = app.editor.flush().map_err(|e| e.to_string());
    frames(&mut app, &ctx, 1500, |_| false);
    println!("n6: saved {flushed:?}; the file: number {}, {} layers, exposure {}; noticed {}; error {:?}", read(&photo)["version"],
        read(&photo)["layers"].as_array().map_or(0, Vec::len), read(&photo)["global"]["exposure"],
        app.editor.history.snapshot()["noticed"], app.editor.error);
    println!("n6: the word: {:?}", strehl_edit::refuse_unless_kept(&photo.settings, None, 2).map_err(|e| e.to_string().chars().take(200).collect::<String>()));
    drop(app);
    let mut app = photo.open_with_history(&ctx);
    frames(&mut app, &ctx, 1500, |_| false);
    println!("n6: opened again: {} layers, noticed {}", app.editor.recipe.layers.len(), app.editor.history.snapshot()["noticed"]);
    assert_eq!(app.editor.recipe.layers.len(), 1);
}

/// The history breaks right after a layer was laid, before the window has looked: the layer in the settings file stays, and no
/// export goes out without it.
#[test]
fn n8_the_history_breaks_after_a_layer() {
    let ctx = egui::Context::default();
    for how in ["a line in the middle", "gone"] {
        let photo = Photo::new();
        let mut app = photo.open_with_history(&ctx);
        hand(&mut app, &ctx, Exposure, -0.5);
        app.editor.flush().unwrap();
        lay(&photo, LayerPlace::Before, 0, &[]);
        let file = photo.history_file();
        if how == "gone" {
            std::fs::remove_file(&file).unwrap();
        } else {
            let text = std::fs::read_to_string(&file).unwrap();
            let mut lines: Vec<&str> = text.lines().collect();
            lines.insert(1, "{ broken");
            std::fs::write(&file, lines.join("\n") + "\n").unwrap();
        }
        frames(&mut app, &ctx, 3000, |_| false);
        println!("n8: {how}: open {}, why {:?}; shows {} layers; {}", app.editor.history.is_open(),
            app.editor.history.why_not.as_ref().map(|w| w.chars().take(120).collect::<String>()), app.editor.recipe.layers.len(), may(&app));
        move_slider(&mut app, &ctx, 1.0);
        let saved = app.editor.flush().map_err(|e| e.to_string().chars().take(200).collect::<String>());
        frames(&mut app, &ctx, 1000, |_| false);
        println!("n8: {how}: a slider then: saved {saved:?}, the file has number {} and {} layers; {}", read(&photo)["version"],
            read(&photo)["layers"].as_array().map_or(0, Vec::len), may(&app));
        let layers = read(&photo)["layers"].as_array().map_or(0, Vec::len);
        assert!(layers == 1, "{how}: the layer is gone from the settings file");
    }
}

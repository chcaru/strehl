//! A photograph whose settings file cannot be read (lane qf-settings-stop,
//! rule 56): written by a newer Strehl, damaged, over the size limit, or held
//! open by another program. Nothing is exported and nothing goes over it.
use super::*;

#[path = "app-unread-settings-changed-tests.rs"]
mod changed;
#[path = "app-edit-history-tests.rs"]
mod edit_history;
#[path = "app-unread-settings-review-tests.rs"]
mod review;
#[path = "app-unread-settings-review-tests-2.rs"]
mod second;
#[path = "app-unread-settings-ways-tests.rs"]
mod ways;

/// A photograph on disk, and beside it the settings a person made.
struct Photo {
    dir: tempfile::TempDir,
    path: PathBuf,
    settings: PathBuf,
}

impl Photo {
    fn new() -> Self {
        let dir = tempfile::tempdir().unwrap();
        let run = dir.path().join("run");
        std::fs::create_dir_all(&run).unwrap();
        let path = run.join("result.tiff");
        image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(96, 64, |x, y| {
            image::Rgb([(4000 + x * 400) as u16, (9000 + y * 300) as u16, 12000])
        })
        .save(&path)
        .unwrap();
        std::fs::create_dir_all(dir.path().join("exports")).unwrap();
        let settings = crate::edit_workspace::recipe_path(&path);
        std::fs::write(&settings, serde_json::to_vec_pretty(&made()).unwrap()).unwrap();
        Self {
            dir,
            path,
            settings,
        }
    }

    /// The desktop with this photograph open, through its own loader.
    fn open(&self, ctx: &egui::Context) -> StrehlApp {
        let mut app = app(self.dir.path());
        app.catalog =
            crate::workspace_history::Catalog::load(Some(self.dir.path().join("projects.json")));
        app.editor = Default::default();
        app.editor.recovery_root = Some(self.dir.path().join("recovered-edits"));
        app.result = Some(self.path.clone());
        app.image_path = Some(self.path.clone());
        app.go_station(Station::Develop);
        settle(&mut app, ctx);
        assert!(app.editor.loaded.is_some(), "{:?}", app.editor.error);
        app
    }

    fn exports(&self) -> Vec<String> {
        let mut names: Vec<String> = std::fs::read_dir(self.dir.path().join("exports"))
            .unwrap()
            .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
            .collect();
        names.sort();
        names
    }
}

/// The settings a person made before.
fn made() -> strehl_edit::DevelopmentRecipe {
    let mut recipe = strehl_edit::DevelopmentRecipe::default();
    recipe.global.exposure = 0.5;
    recipe.global.contrast = 20.0;
    recipe
}

/// Frames until nothing of the photograph is on its way.
fn settle(app: &mut StrehlApp, ctx: &egui::Context) {
    let until = std::time::Instant::now() + std::time::Duration::from_secs(20);
    loop {
        app.poll_editing(ctx);
        let waits = app.editor.loading.is_some()
            || app.editor.saving.is_some()
            || app.editor.exporting.is_some()
            || app.photo_history_busy()
            || app.export_pane.station.batch.is_some();
        if !waits {
            return;
        }
        assert!(std::time::Instant::now() < until, "it never settled");
        std::thread::sleep(std::time::Duration::from_millis(3));
    }
}

/// The exposure slider moved, and the time a save waits gone by.
fn move_slider(app: &mut StrehlApp, ctx: &egui::Context, exposure: f32) {
    app.handle_develop_intents(
        vec![station::DevelopIntent::Adjust(
            station::AdjustmentField::Exposure,
            exposure,
        )],
        1.0,
    );
    app.editor.commit_edit();
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(app, ctx);
}

fn one_png() -> strehl_edit::ExportSettings {
    strehl_edit::ExportSettings {
        format: strehl_edit::ExportFormat::Png,
        hdr: false,
        color_space: strehl_edit::OutputColorSpace::Srgb,
        ..Default::default()
    }
}

/// Only the Web preset, to this photograph's exports folder.
fn tick_web(app: &mut StrehlApp, folder: &Path) {
    let library = app.export_pane.station.library.as_mut().unwrap();
    for preset in &mut library.presets {
        preset.enabled = preset.name == "Web";
    }
    library.remember_destination("photo-run", folder).unwrap();
}

/// Opened by another program without sharing.
#[cfg(windows)]
fn held_open(path: &Path) -> std::fs::File {
    use std::os::windows::fs::OpenOptionsExt;
    std::fs::OpenOptions::new()
        .read(true)
        .share_mode(0)
        .open(path)
        .unwrap()
}

/// Open the photograph, export it both ways, save a version, move a slider,
/// let it save and close: everything that then went wrong. `hold` is another
/// program's handle; it is let go after the exports, before the slider.
fn faults(photo: &Photo, hold: Option<std::fs::File>) -> Vec<String> {
    let mut faults = Vec::new();
    let before = hold
        .is_none()
        .then(|| std::fs::read(&photo.settings).unwrap());
    let ctx = context();
    let folder = photo.dir.path().join("exports");
    let mut app = photo.open(&ctx);
    let _ = app.start_tracked_export(folder.join("one.png"), one_png());
    settle(&mut app, &ctx);
    tick_web(&mut app, &folder);
    let _ = app.start_export_batch(None);
    settle(&mut app, &ctx);
    if !photo.exports().is_empty() {
        faults.push(format!("exported {:?}", photo.exports()));
    }
    let _ = app.save_edit_version("Mine");
    settle(&mut app, &ctx);
    if !app.catalog.photo_versions.is_empty() {
        faults.push(format!(
            "saved {} version(s) of settings that are not the photograph's",
            app.catalog.photo_versions.len()
        ));
    }
    let before = before.unwrap_or_else(|| {
        drop(hold);
        std::fs::read(&photo.settings).unwrap()
    });
    move_slider(&mut app, &ctx, 1.25);
    if std::fs::read(&photo.settings).ok().as_ref() != Some(&before) {
        faults.push("the slider's save went over the settings file".into());
    }
    let _ = app.editor.ensure_saved_on_close();
    if std::fs::read(&photo.settings).ok().as_ref() != Some(&before) {
        faults.push("after the close the settings file is another".into());
    }
    faults
}

#[test]
fn settings_of_a_newer_strehl_are_not_written_over_and_nothing_is_exported() {
    let photo = Photo::new();
    let mut newer = serde_json::to_value(made()).unwrap();
    newer["version"] = 2.into();
    std::fs::write(&photo.settings, serde_json::to_vec_pretty(&newer).unwrap()).unwrap();
    assert_eq!(faults(&photo, None), [""; 0]);
}

#[test]
fn damaged_settings_are_not_written_over_and_nothing_is_exported() {
    let photo = Photo::new();
    let whole = std::fs::read(&photo.settings).unwrap();
    std::fs::write(&photo.settings, &whole[..whole.len() / 2]).unwrap();
    assert_eq!(faults(&photo, None), [""; 0]);
}

#[test]
fn settings_over_the_size_limit_are_not_written_over_and_nothing_is_exported() {
    let photo = Photo::new();
    let mut large = std::fs::read(&photo.settings).unwrap();
    large.resize(2 * 1024 * 1024 + 1, b' ');
    std::fs::write(&photo.settings, &large).unwrap();
    assert_eq!(faults(&photo, None), [""; 0]);
}

#[cfg(windows)]
#[test]
fn settings_another_program_held_for_a_moment_are_not_written_over_and_nothing_is_exported() {
    let photo = Photo::new();
    let hold = held_open(&photo.settings);
    assert_eq!(faults(&photo, Some(hold)), [""; 0]);
}

/// The control of the four: settings that read are saved and exported.
#[test]
fn settings_that_read_are_exported_and_saved_as_before() {
    let photo = Photo::new();
    let found = faults(&photo, None);
    assert_eq!(found.len(), 4, "{found:?}");
    let saved: strehl_edit::DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap();
    let mut expected = made();
    expected.global.exposure = 1.25;
    assert_eq!(
        (saved.global, photo.exports().len()),
        (expected.global, 2),
        "the slider is saved over the person's own settings, and both files are there"
    );
}

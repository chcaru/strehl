//! The Develop and Export action buttons, pressed through the shell after an
//! adjustment (owner feedback, 2026-11-21: "clicking Export... did nothing
//! after adjusting. same with Save version"). Every press must show
//! something: a station, a field, progress, a result or an error in words.
use super::*;

/// The shell fixture with its photograph on disk and a catalog beside it,
/// so a version can really be saved.
fn on_disk(dir: &Path) -> StrehlApp {
    let mut app = app(dir);
    let run = dir.join("run");
    std::fs::create_dir_all(&run).unwrap();
    let path = run.join("result.tiff");
    image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(96, 64, |x, y| {
        image::Rgb([(4000 + x * 400) as u16, (9000 + y * 300) as u16, 12000])
    })
    .save(&path)
    .unwrap();
    let image = Arc::new(strehl_edit::load_tiff(&path).unwrap());
    app.catalog = crate::workspace_history::Catalog::load(Some(dir.join("projects.json")));
    app.result = Some(path.clone());
    app.image_path = Some(path.clone());
    app.editor.path = Some(path.clone());
    app.editor.loaded = Some(crate::edit_workspace::LoadedPhoto {
        coverage: None,
        image: Arc::clone(&image),
        preview: image,
        recipe: Default::default(),
        source: path,
        warnings: Vec::new(),
        spots: Default::default(),
        relief: Default::default(),
        plate: Default::default(),
        key_areas: Default::default(),
    });
    app.editor.saved_revision = Some(app.editor.revision);
    app
}

fn key(key: egui::Key) -> Vec<egui::Event> {
    vec![egui::Event::Key {
        key,
        physical_key: None,
        pressed: true,
        repeat: false,
        modifiers: Default::default(),
    }]
}

/// Drag the Exposure slider to the right, as a person adjusting would.
fn adjust_exposure(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64) {
    let output = frame(app, ctx, *time, vec![]);
    let label = find(&output, "Exposure").expect("the Exposure slider is drawn");
    // Inside the track, not at its end: with the Relief row (lane relief)
    // the panel scrolls in this frame and its sliders are 6 px narrower.
    let start = egui::pos2(label.left() + 60.0, label.center().y + 18.0);
    let mut press = vec![
        egui::Event::PointerMoved(start),
        egui::Event::PointerButton {
            pos: start,
            button: egui::PointerButton::Primary,
            pressed: true,
            modifiers: Default::default(),
        },
    ];
    for step in 1..=4 {
        *time += 1.0 / 60.0;
        frame(app, ctx, *time, std::mem::take(&mut press));
        let at = start + egui::vec2(step as f32 * 20.0, 0.0);
        press.push(egui::Event::PointerMoved(at));
    }
    let end = start + egui::vec2(100.0, 0.0);
    press.push(egui::Event::PointerButton {
        pos: end,
        button: egui::PointerButton::Primary,
        pressed: false,
        modifiers: Default::default(),
    });
    *time += 1.0 / 60.0;
    frame(app, ctx, *time, press);
    assert_ne!(
        app.editor.recipe.global.exposure, 0.0,
        "the drag did not adjust the photograph"
    );
}

/// Frames (with the photograph-history and station polls the app runs each
/// frame) until
/// `done`, or fail after a minute (a loaded PC takes over ten seconds).
fn frames_until(
    app: &mut StrehlApp,
    ctx: &egui::Context,
    time: &mut f64,
    what: &str,
    done: impl Fn(&StrehlApp) -> bool,
) -> egui::FullOutput {
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    loop {
        *time += 1.0 / 60.0;
        let output = frame(app, ctx, *time, vec![]);
        app.poll_photo_history(ctx);
        app.poll_develop(ctx);
        if done(app) {
            return output;
        }
        assert!(std::time::Instant::now() < until, "{what} never happened");
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
}

/// Develop with a photograph open and the Exposure slider just dragged.
fn adjusted(dir: &Path, ctx: &egui::Context, time: &mut f64) -> StrehlApp {
    let mut app = on_disk(dir);
    app.go_station(Station::Develop);
    for _ in 0..3 {
        *time += 0.05;
        frame(&mut app, ctx, *time, vec![]);
    }
    adjust_exposure(&mut app, ctx, time);
    app
}

/// Click the drawn `label`, then let two frames settle.
fn press(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64, label: &str) {
    *time += 0.05;
    let output = frame(app, ctx, *time, vec![]);
    let at = find(&output, label).unwrap_or_else(|| panic!("{label} is not drawn"));
    *time += 0.05;
    frame(app, ctx, *time, click(at.center()));
    for _ in 0..2 {
        *time += 0.05;
        frame(app, ctx, *time, vec![]);
    }
}

#[test]
fn export_goes_to_the_export_station_after_an_adjustment() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = adjusted(dir.path(), &ctx, &mut time);
    press(&mut app, &ctx, &mut time, "Export…");
    assert_eq!(
        app.shell.navigator.station(),
        Station::Export,
        "Export… left the photograph in Develop"
    );
}

#[test]
fn save_version_asks_for_a_name_and_saves_after_an_adjustment() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = adjusted(dir.path(), &ctx, &mut time);
    press(&mut app, &ctx, &mut time, "Save version");
    // The name field has the keyboard: Enter saves.
    time += 0.05;
    frame(&mut app, &ctx, time, key(egui::Key::Enter));
    frames_until(&mut app, &ctx, &mut time, "saving the version", |app| {
        !app.photo_history_busy() && !app.catalog.photo_versions.is_empty()
    });
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    let history = app.photo_history_snapshot();
    assert!(history["error"].is_null(), "{}", history["error"]);
    let version = app.catalog.photo_versions.last().unwrap();
    assert_eq!(version.owner.output, app.editor.path.clone().unwrap());
    assert_ne!(
        version.name, "Export batch",
        "only an export batch saved a version"
    );
    // The saved version is listed where the press was made, and the press
    // ends in words.
    assert!(
        find(&output, &version.name).is_some(),
        "the saved version {:?} is not shown",
        version.name
    );
    let said = format!("Saved version \u{201c}{}\u{201d}", version.name);
    assert!(find(&output, &said).is_some(), "{said} is not shown");
}

/// Export with only `ticked` presets and this subject's folder chosen.
fn exporting(app: &mut StrehlApp, folder: &Path, ticked: &[&str]) {
    let library = app.export_pane.station.library.as_mut().unwrap();
    for preset in &mut library.presets {
        preset.enabled = ticked.contains(&preset.name.as_str());
    }
    // Without a stack in the library, the subject is the render folder.
    library.remember_destination("photo-run", folder).unwrap();
    app.go_station(Station::Export);
}

#[test]
fn export_writes_the_ticked_presets_and_says_where() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = adjusted(dir.path(), &ctx, &mut time);
    let folder = dir.path().join("exports");
    std::fs::create_dir_all(&folder).unwrap();
    exporting(&mut app, &folder, &["Web"]);
    press(&mut app, &ctx, &mut time, "Export 1 file");
    assert!(
        app.export_pane.station.batch.is_some() || app.export_pane.station.done.is_some(),
        "the press started nothing: {:?}",
        app.export_pane.station.error
    );
    frames_until(&mut app, &ctx, &mut time, "the export batch", |app| {
        app.export_pane.station.batch.is_none()
    });
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    assert!(
        app.export_pane.station.error.is_none(),
        "{:?}",
        app.export_pane.station.error
    );
    let written: Vec<PathBuf> = std::fs::read_dir(&folder)
        .unwrap()
        .map(|entry| entry.unwrap().path())
        .collect();
    assert_eq!(written.len(), 1, "{written:?}");
    assert_eq!(written[0].extension().unwrap(), "jpg");
    let said = format!("Wrote {}", crate::display_path::display_path(&written[0]));
    assert!(find(&output, &said).is_some(), "{said} is not shown");
    assert!(find(&output, "OPEN FOLDER").is_some());
    assert_eq!(app.catalog.photo_exports.len(), 1);
    // The adjusted edit is the one exported (recorded against its version).
    let version = app
        .catalog
        .photo_versions
        .iter()
        .find(|v| v.id == app.catalog.photo_exports[0].version)
        .unwrap();
    assert_eq!(version.name, "Export batch");
}

#[test]
fn a_blocked_export_says_what_it_waits_for() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = on_disk(dir.path());
    let folder = dir.path().join("exports");
    std::fs::create_dir_all(&folder).unwrap();
    exporting(&mut app, &folder, &["Web", "HDR"]);
    // A newer render is opening in place of this photograph.
    app.result = Some(dir.path().join("newer").join("result.tiff"));
    press(&mut app, &ctx, &mut time, "Export 2 files");
    assert!(app.export_pane.station.batch.is_none());
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    assert!(
        find(&output, "Wait for the photograph to finish opening").is_some(),
        "the press said nothing: {:?}",
        app.export_pane.station.error
    );
    let dismiss = find(&output, "DISMISS").unwrap();
    time += 0.05;
    frame(&mut app, &ctx, time, click(dismiss.center()));
    assert!(app.export_pane.station.error.is_none());
}

#[test]
fn a_develop_action_that_cannot_run_says_why_in_the_inspector() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = adjusted(dir.path(), &ctx, &mut time);
    // No look is chosen, so there is nothing to recalculate (an action
    // with no side effects outside the app, unlike a re-stack).
    app.handle_develop_intents(vec![station::DevelopIntent::Recalculate], time);
    let notice = app
        .edit_pane
        .develop
        .notice
        .clone()
        .expect("the refusal is kept in words");
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    assert!(
        find(&output, &notice).is_some(),
        "{notice} is not in the inspector"
    );
    let dismiss = find(&output, "DISMISS").unwrap();
    time += 0.05;
    frame(&mut app, &ctx, time, click(dismiss.center()));
    assert!(app.edit_pane.develop.notice.is_none());
}

// ------------------------------------------------- copyright and description

/// The JPEG's Exif IFD0 ASCII entries and its XMP packet, read back from the
/// file's APP1 segments.
fn jpeg_said(path: &Path) -> (Vec<(u16, String)>, String) {
    let bytes = std::fs::read(path).unwrap();
    assert_eq!(&bytes[..2], [0xff, 0xd8]);
    let (mut exif, mut xmp) = (Vec::new(), String::new());
    let mut at = 2;
    while bytes[at + 1] != 0xda {
        let n = u16::from_be_bytes([bytes[at + 2], bytes[at + 3]]) as usize;
        let payload = &bytes[at + 4..at + 2 + n];
        if bytes[at + 1] == 0xe1 && payload.starts_with(b"Exif\0\0") {
            let block = &payload[6..];
            let ifd = u32::from_le_bytes(block[4..8].try_into().unwrap()) as usize;
            let count = u16::from_le_bytes([block[ifd], block[ifd + 1]]) as usize;
            for i in 0..count {
                let e = &block[ifd + 2 + i * 12..ifd + 14 + i * 12];
                let n = u32::from_le_bytes(e[4..8].try_into().unwrap()) as usize;
                let text = if n <= 4 {
                    &e[8..8 + n]
                } else {
                    let off = u32::from_le_bytes(e[8..12].try_into().unwrap()) as usize;
                    &block[off..off + n]
                };
                exif.push((
                    u16::from_le_bytes([e[0], e[1]]),
                    String::from_utf8(text[..n - 1].to_vec()).unwrap(),
                ));
            }
        } else if bytes[at + 1] == 0xe1 && payload.starts_with(b"http://ns.adobe.com/xap/1.0/\0") {
            xmp = String::from_utf8(payload[29..].to_vec()).unwrap();
        }
        at += 2 + n;
    }
    (exif, xmp)
}

/// Every JPEG in `folder`, oldest name first.
fn jpegs(folder: &Path) -> Vec<PathBuf> {
    let mut found: Vec<PathBuf> = std::fs::read_dir(folder)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|e| e == "jpg"))
        .collect();
    found.sort();
    found
}

fn export_now(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64, label: &str) {
    press(app, ctx, time, label);
    frames_until(app, ctx, time, "the export batch", |app| {
        app.export_pane.station.batch.is_none()
    });
    assert!(
        app.export_pane.station.error.is_none(),
        "{:?}",
        app.export_pane.station.error
    );
}

/// Owner feedback, 2026-11-22: "where is the copyright and description
/// configured? i see the option in export to use it, but no idea what
/// they'll be?" Export shows exactly what the switch writes, takes the text
/// there, and the file carries it; the presets never do.
#[test]
fn copyright_and_description_show_what_they_write_and_the_file_says_it() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = on_disk(dir.path());
    app.shell.prefs.artist = "Chris Caruso".into();
    app.shell.prefs.copyright = "© 2026 Chris Caruso".into();
    let folder = dir.path().join("exports");
    std::fs::create_dir_all(&folder).unwrap();
    exporting(&mut app, &folder, &["Web"]);
    for _ in 0..3 {
        time += 0.05;
        frame(&mut app, &ctx, time, vec![]);
    }
    let output = frame(&mut app, &ctx, time, vec![]);
    // The standing text is on screen under the switch, with the stamp.
    for shown in ["Chris Caruso", "© 2026 Chris Caruso", "SOFTWARE", "Strehl"] {
        assert!(find(&output, shown).is_some(), "{shown} is not shown");
    }
    assert!(find(&output, "Not set · what it shows").is_some());
    // Turn the switch on (its toggle sits left of the label).
    let label = find(&output, "Copyright and description").unwrap();
    time += 0.05;
    frame(
        &mut app,
        &ctx,
        time,
        click(egui::pos2(label.left() - 22.0, label.center().y)),
    );
    let ticked = |app: &StrehlApp| {
        app.export_pane
            .station
            .library
            .as_ref()
            .unwrap()
            .presets
            .iter()
            .find(|p| p.name == "Web")
            .map(|p| match &p.output {
                crate::export_presets::PresetOutput::Image(i) => i.copyright && i.description,
                _ => false,
            })
            .unwrap()
    };
    assert!(ticked(&app), "the switch did not turn on");
    // Type this photograph's description where it is shown, then leave it.
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    let field = find(&output, "Not set · what it shows").unwrap();
    time += 0.05;
    frame(&mut app, &ctx, time, click(field.center()));
    time += 0.05;
    frame(
        &mut app,
        &ctx,
        time,
        vec![egui::Event::Text("Weevil on moss".into())],
    );
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    let heading = find(&output, "IN EVERY FILE").unwrap();
    time += 0.05;
    frame(&mut app, &ctx, time, click(heading.center()));
    let photo = app.editor.path.clone().unwrap();
    assert_eq!(
        app.catalog
            .photo_descriptions
            .get(&photo)
            .map(String::as_str),
        Some("Weevil on moss")
    );
    let catalog = std::fs::read_to_string(dir.path().join("projects.json")).unwrap();
    assert!(
        catalog.contains("Weevil on moss"),
        "the catalog was not saved"
    );
    let reread = crate::workspace_history::Catalog::load(Some(dir.path().join("projects.json")));
    assert_eq!(
        reread.photo_descriptions.get(&photo).map(String::as_str),
        Some("Weevil on moss"),
        "{:?}",
        reread.load_error
    );
    export_now(&mut app, &ctx, &mut time, "Export 1 file");
    let written = jpegs(&folder);
    assert_eq!(written.len(), 1, "{written:?}");
    let (exif, xmp) = jpeg_said(&written[0]);
    let tag = |t: u16| exif.iter().find(|(k, _)| *k == t).map(|(_, v)| v.as_str());
    assert_eq!(tag(270), Some("Weevil on moss"));
    assert_eq!(tag(305), Some("Strehl"));
    assert_eq!(tag(315), Some("Chris Caruso"));
    assert_eq!(tag(33_432), Some("(c) 2026 Chris Caruso"));
    assert!(xmp.contains("© 2026 Chris Caruso") && xmp.contains("Weevil on moss"));
    assert!(xmp.contains("<xmp:CreatorTool>Strehl</xmp:CreatorTool>"));
    // The presets on disk carry the switch, never the text.
    let presets = std::fs::read_to_string(crate::export_presets::library_path(
        &dir.path().join("projects.json"),
    ))
    .unwrap();
    assert!(presets.contains("\"copyright\": true"), "{presets}");
    assert!(!presets.contains("Chris") && !presets.contains("Weevil"));
    // Switched off, the next file says only that Strehl made it (and when).
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    let label = find(&output, "Copyright and description").unwrap();
    time += 0.05;
    frame(
        &mut app,
        &ctx,
        time,
        click(egui::pos2(label.left() - 22.0, label.center().y)),
    );
    assert!(!ticked(&app));
    export_now(&mut app, &ctx, &mut time, "Export 1 file");
    let written = jpegs(&folder);
    assert_eq!(written.len(), 2, "{written:?}");
    let plain = written
        .iter()
        .find(|p| p.to_string_lossy().contains("(2)"))
        .unwrap();
    let (exif, xmp) = jpeg_said(plain);
    let tags: Vec<u16> = exif.iter().map(|(k, _)| *k).collect();
    assert_eq!(tags, vec![305, 306], "{exif:?}");
    assert!(!xmp.contains("Chris") && !xmp.contains("Weevil"));
}

/// An empty field writes nothing; emptying the description removes it.
#[test]
fn an_empty_field_writes_nothing_and_a_cleared_description_is_forgotten() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = on_disk(dir.path());
    app.shell.prefs.artist = String::new();
    app.shell.prefs.copyright = "© 2026 Chris Caruso".into();
    let folder = dir.path().join("exports");
    std::fs::create_dir_all(&folder).unwrap();
    exporting(&mut app, &folder, &["Web"]);
    app.handle_export_intents(
        &ctx,
        vec![crate::export_station::ExportIntent::Edit(
            app.export_pane
                .station
                .library
                .as_ref()
                .unwrap()
                .presets
                .iter()
                .find(|p| p.name == "Web")
                .unwrap()
                .id
                .clone(),
            {
                let mut web = crate::export_presets::default_presets()[0].output.clone();
                if let crate::export_presets::PresetOutput::Image(i) = &mut web {
                    i.copyright = true;
                    i.description = true;
                }
                web
            },
        )],
    );
    let photo = app.editor.path.clone().unwrap();
    app.handle_export_intents(
        &ctx,
        vec![crate::export_station::ExportIntent::SetWords(
            crate::export_station::WordsField::Description,
            "  Weevil  \n".into(),
        )],
    );
    assert_eq!(app.catalog.photo_descriptions[&photo], "Weevil");
    app.handle_export_intents(
        &ctx,
        vec![crate::export_station::ExportIntent::SetWords(
            crate::export_station::WordsField::Description,
            "   ".into(),
        )],
    );
    assert!(!app.catalog.photo_descriptions.contains_key(&photo));
    // Reserved wording is refused in words, and nothing is kept.
    app.handle_export_intents(
        &ctx,
        vec![crate::export_station::ExportIntent::SetWords(
            crate::export_station::WordsField::Description,
            "BakedSourceRecipe: {}".into(),
        )],
    );
    assert!(app.export_pane.station.error.is_some());
    assert!(!app.catalog.photo_descriptions.contains_key(&photo));
    app.export_pane.station.dismiss();
    for _ in 0..3 {
        time += 0.05;
        frame(&mut app, &ctx, time, vec![]);
    }
    export_now(&mut app, &ctx, &mut time, "Export 1 file");
    let (exif, xmp) = jpeg_said(&jpegs(&folder)[0]);
    let tags: Vec<u16> = exif.iter().map(|(k, _)| *k).collect();
    assert_eq!(tags, vec![305, 306, 33_432], "{exif:?}");
    assert!(!xmp.contains("dc:creator") && !xmp.contains("dc:description"));
}

/// GT2: the Glints slider beside the Light controls dims the glints of the
/// whole photograph and writes nothing while it rests at 1.
#[test]
fn the_glints_slider_dims_glints_and_is_absent_at_one() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = on_disk(dir.path());
    app.go_station(Station::Develop);
    for _ in 0..3 {
        time += 0.05;
        frame(&mut app, &ctx, time, vec![]);
    }
    let output = frame(&mut app, &ctx, time, vec![]);
    let label = find(&output, "Glints").expect("the Glints slider is drawn");
    assert!(find(&output, "as captured").is_some());
    assert_eq!(app.editor.recipe.glints, None);
    let start = egui::pos2(label.left() + 100.0, label.center().y + 18.0);
    let mut press = vec![
        egui::Event::PointerMoved(start),
        egui::Event::PointerButton {
            pos: start,
            button: egui::PointerButton::Primary,
            pressed: true,
            modifiers: Default::default(),
        },
    ];
    for step in 1..=4 {
        time += 1.0 / 60.0;
        frame(&mut app, &ctx, time, std::mem::take(&mut press));
        press.push(egui::Event::PointerMoved(
            start - egui::vec2(step as f32 * 15.0, 0.0),
        ));
    }
    let end = start - egui::vec2(60.0, 0.0);
    press.push(egui::Event::PointerButton {
        pos: end,
        button: egui::PointerButton::Primary,
        pressed: false,
        modifiers: Default::default(),
    });
    time += 1.0 / 60.0;
    frame(&mut app, &ctx, time, press);
    let dimmed = app.editor.recipe.glints.expect("the drag set Glints");
    assert!((0.0..1.0).contains(&dimmed), "{dimmed}");
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    assert!(find(&output, "dimmed toward the surface").is_some());
    app.editor
        .apply_develop(&crate::develop_station::DevelopIntent::SetGlints(1.0), time)
        .unwrap();
    assert_eq!(app.editor.recipe.glints, None, "1 is the capture: absent");
    app.editor
        .apply_develop(&crate::develop_station::DevelopIntent::SetGlints(9.0), time)
        .unwrap();
    assert_eq!(app.editor.recipe.glints, Some(1.5), "clamped to the range");
}

/// Lane d6-gainmap: a preset marked "Both in one file" used while the switch
/// is off writes today's HDR file, byte for byte, and says so in the result
/// and in its history row; a batch with no such preset says nothing new.
#[test]
fn a_one_file_preset_with_the_switch_off_says_it_wrote_hdr() {
    crate::gain_map_marks::set_offered_for_test(Some(false));
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = adjusted(dir.path(), &ctx, &mut time);
    for photo in [&mut app.editor.loaded].into_iter().flatten() {
        Arc::make_mut(&mut photo.image).origin = strehl_edit::ImageOrigin::SceneLinear;
        Arc::make_mut(&mut photo.preview).origin = strehl_edit::ImageOrigin::SceneLinear;
    }
    let run = |app: &mut StrehlApp, time: &mut f64, folder: &Path| {
        std::fs::create_dir_all(folder).unwrap();
        exporting(app, folder, &["HDR"]);
        press(app, &ctx, time, "Export 1 file");
        frames_until(app, &ctx, time, "the export batch", |app| {
            app.export_pane.station.batch.is_none()
        });
        assert!(
            app.export_pane.station.error.is_none(),
            "{:?}",
            app.export_pane.station.error
        );
        let file = std::fs::read_dir(folder).unwrap().next().unwrap().unwrap();
        let said = app.export_pane.station.done.clone().unwrap().0;
        (std::fs::read(file.path()).unwrap(), said)
    };
    let (plain, said) = run(&mut app, &mut time, &dir.path().join("plain"));
    assert!(!said.contains("one file"), "{said}");
    assert!(
        app.export_history_rows()
            .iter()
            .all(|row| row.preset != crate::gain_map_marks::OFF_ROW)
    );
    // The HDR preset marked by a build with the switch on.
    let hdr = app
        .export_pane
        .station
        .library
        .as_ref()
        .unwrap()
        .presets
        .iter()
        .find(|p| p.name == "HDR")
        .unwrap()
        .id
        .clone();
    app.export_pane.station.marks =
        crate::gain_map_marks::Marks::of(std::iter::once(hdr).collect());
    let (marked, said) = run(&mut app, &mut time, &dir.path().join("marked"));
    // Byte for byte but the Exif time of writing (a second apart, measured).
    let undated = |mut bytes: Vec<u8>| {
        let at = bytes
            .windows(8)
            .position(|w| w == b"Strehl\0\0")
            .expect("the Exif software tag")
            + 8;
        assert_eq!(bytes[at + 4], b':', "an Exif date follows the software tag");
        bytes[at..at + 19].fill(0);
        bytes
    };
    assert!(undated(plain) == undated(marked), "the HDR file changed");
    assert!(
        said.contains("The HDR preset asks for both in one file, which is switched off in this build; its HDR file was written"),
        "{said}"
    );
    let rows = app.export_history_rows();
    assert_eq!(rows.len(), 2);
    assert_eq!(
        rows[0].preset,
        crate::gain_map_marks::OFF_ROW,
        "newest first"
    );
    assert_ne!(rows[1].preset, crate::gain_map_marks::OFF_ROW);
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    // Shown whole where the owner reads an export's result.
    assert!(find(&output, &said).is_some(), "{said} is not shown");
    assert!(find(&output, crate::gain_map_marks::OFF_ROW).is_some());
    // The switch stays off to the end: on is the default since 2026-12-16.
    crate::gain_map_marks::set_offered_for_test(None);
}

/// The control operation for the station's "Export N files" runs the same
/// batch, and the snapshot carries its result.
#[test]
fn the_control_interface_runs_the_ticked_presets() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = adjusted(dir.path(), &ctx, &mut time);
    let folder = dir.path().join("exports");
    std::fs::create_dir_all(&folder).unwrap();
    exporting(&mut app, &folder, &["Web"]);
    time += 0.05;
    frame(&mut app, &ctx, time, vec![]);
    let command: crate::agent_interface::AgentCommand =
        serde_json::from_value(serde_json::json!({"operation": "export_ticked_presets"})).unwrap();
    let reply = app.apply_agent_command(command).unwrap();
    assert_eq!(reply["presets"], serde_json::json!(["Web"]));
    assert!(
        serde_json::from_value::<crate::agent_interface::AgentCommand>(
            serde_json::json!({"operation": "export_ticked_presets", "folder": "x"})
        )
        .is_err(),
        "no path is taken from the caller"
    );
    frames_until(&mut app, &ctx, &mut time, "the export batch", |app| {
        app.export_pane.station.batch.is_none()
    });
    let station = app.export_station_snapshot();
    let said = format!(
        "Wrote {}",
        crate::display_path::display_path(
            &std::fs::read_dir(&folder)
                .unwrap()
                .next()
                .unwrap()
                .unwrap()
                .path()
        )
    );
    assert_eq!(station["result"], serde_json::json!(said));
    assert_eq!(station["ticked"][0]["name"], "Web");
    assert_eq!(app.catalog.photo_exports.len(), 1);
}

/// Relief (lane relief): off at first, with its words; one click on the
/// shown strength sets 1.00 and says so; undo takes it back off.
#[test]
fn relief_is_off_and_one_click_sets_the_strength_the_owner_was_shown() {
    let dir = tempfile::tempdir().unwrap();
    let ctx = context();
    let mut time = 0.0;
    let mut app = on_disk(dir.path());
    app.go_station(Station::Develop);
    for _ in 0..3 {
        time += 0.05;
        frame(&mut app, &ctx, time, vec![]);
    }
    let output = frame(&mut app, &ctx, time, vec![]);
    assert!(
        find(&output, "Relief").is_some(),
        "the Relief slider is drawn"
    );
    assert!(find(&output, "off").is_some());
    assert_eq!(app.editor.recipe.relief, 0.0);
    let warned = "ground not keyed to black: key it first";
    assert!(app.editor.recipe.backdrop.is_none());
    assert!(
        find(&output, warned).is_none(),
        "no warning while Relief is off"
    );
    let link = find(&output, "SET 1.00")
        .or_else(|| find(&output, "set 1.00"))
        .expect("the shown strength is one click away");
    time += 0.05;
    frame(&mut app, &ctx, time, click(link.center()));
    time += 0.05;
    frame(&mut app, &ctx, time, vec![]);
    assert_eq!(app.editor.recipe.relief, strehl_edit::RELIEF_REFERENCE);
    // The words follow whether an enabled key cleans the ground to black:
    // none, the measured ground key, a dark key (the weevil's), a light key,
    // a dark key switched off.
    let key = |kind: strehl_edit::BackdropKey, enabled: bool| {
        Some(strehl_edit::Backdrop {
            threshold: 1e-4,
            softness: 1.0,
            key: kind,
            enabled,
            pedestal: 0.0,
        })
    };
    use strehl_edit::BackdropKey::{Dark, Ground, Light};
    for (backdrop, warn) in [
        (None, true),
        (key(Ground, true), false),
        (key(Dark, true), false),
        (key(Light, true), true),
        (key(Dark, false), true),
    ] {
        app.editor.recipe.backdrop = backdrop;
        time += 0.05;
        let output = frame(&mut app, &ctx, time, vec![]);
        assert_eq!(find(&output, warned).is_some(), warn, "{backdrop:?}");
        assert_eq!(
            find(&output, "the look you were shown").is_some(),
            !warn,
            "{backdrop:?}"
        );
    }
    app.editor.recipe.backdrop = None;
    assert!(app.editor.undo());
    assert_eq!(app.editor.recipe.relief, 0.0);
    // Back at 0 (off), with no key: no warning, the row's own words.
    time += 0.05;
    let output = frame(&mut app, &ctx, time, vec![]);
    assert!(find(&output, warned).is_none());
    assert!(find(&output, "off").is_some());
}

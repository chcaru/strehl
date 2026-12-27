//! Relief in the editor (lane relief): its own file beside the edits (rule
//! 56), the control's undo, a held file, and the agent's replacement.
use super::*;
use crate::develop_station::DevelopIntent;

struct TemporaryDirectory(PathBuf);
impl TemporaryDirectory {
    fn new() -> Self {
        let mut random = [0; 16];
        getrandom::fill(&mut random).unwrap();
        let name = random
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        let path = std::env::temp_dir().join(format!("strehl-relief-{name}"));
        std::fs::create_dir(&path).unwrap();
        Self(path)
    }
}
impl Drop for TemporaryDirectory {
    fn drop(&mut self) {
        assert_eq!(self.0.parent(), Some(std::env::temp_dir().as_path()));
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn subject() -> LinearImage {
    let (w, h) = (256u32, 192u32);
    let mut pixels = Vec::with_capacity((w * h * 3) as usize);
    for y in 0..h {
        for x in 0..w {
            let d = (x as f32 - 128.0).hypot(y as f32 - 96.0);
            let v = if d < 60.0 {
                0.02 + 0.2 * ((x / 8 + y / 8) % 2) as f32
            } else {
                0.0
            };
            pixels.extend([v; 3]);
        }
    }
    LinearImage {
        width: w,
        height: h,
        pixels,
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn poll_until(editor: &mut EditorState, predicate: impl Fn(&EditorState) -> bool) {
    let context = egui::Context::default();
    let deadline = Instant::now() + Duration::from_secs(60);
    while !predicate(editor) {
        assert!(
            Instant::now() < deadline,
            "Worker did not finish: {:?}",
            editor.error
        );
        editor.poll(&context, 128);
        std::thread::sleep(Duration::from_millis(2));
    }
}

fn opened(path: &Path) -> EditorState {
    let mut editor = EditorState::default();
    editor.open(path.to_path_buf());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    assert!(editor.loaded.is_some(), "{:?}", editor.error);
    editor
}

/// Set, saved beside the edits (the edits file the bytes an older build
/// writes), read back, undone, and removed at 0.
#[test]
fn relief_lives_in_its_own_file_and_undoes_like_a_look_control() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let edits = recipe_path(&path);
    let file = strehl_edit::relief_path(&edits);
    let mut editor = opened(&path);
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.5),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    editor
        .apply_develop(&DevelopIntent::SetRelief(1.0), 2.0)
        .unwrap();
    editor.commit_edit();
    assert_eq!(editor.recipe.relief, 1.0);
    editor.flush().unwrap();
    let without: DevelopmentRecipe = {
        let mut r = editor.recipe.clone();
        r.relief = 0.0;
        r
    };
    assert_eq!(
        std::fs::read(&edits).unwrap(),
        serde_json::to_vec_pretty(&without).unwrap(),
        "the edits file holds no Relief"
    );
    let saved: strehl_edit::ReliefFile =
        serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!(saved, strehl_edit::ReliefFile::new(1.0));
    // An older build rewrites the edits file alone: Relief stays, and this
    // build reads both back.
    let mut older = without.clone();
    older.global.contrast = 12.0;
    std::fs::write(&edits, serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    editor.reset_document();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe.relief, 1.0);
    assert_eq!(editor.recipe.global.contrast, 12.0);
    // Undo restores the previous strength, as for any look control.
    editor
        .apply_develop(&DevelopIntent::SetRelief(0.4), 3.0)
        .unwrap();
    editor.commit_edit();
    assert!(editor.undo());
    assert_eq!(editor.recipe.relief, 1.0);
    // Off removes the file; the edits are as before.
    editor
        .apply_develop(&DevelopIntent::SetRelief(0.0), 4.0)
        .unwrap();
    editor.commit_edit();
    editor.flush().unwrap();
    assert!(!file.exists());
    assert_eq!(
        std::fs::read(&edits).unwrap(),
        serde_json::to_vec_pretty(&older).unwrap()
    );
}

/// A file this build cannot read (damaged, or a newer format) is kept byte
/// for byte, Relief stays off, the control refuses, and the edits save.
#[test]
fn an_unread_relief_file_is_kept_and_relief_stays_off() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let edits = recipe_path(&path);
    save_recipe(&edits, &DevelopmentRecipe::default()).unwrap();
    let file = strehl_edit::relief_path(&edits);
    for bytes in [
        b"{\"format\":2,\"relief\":0.8}".to_vec(),
        b"{not json".to_vec(),
    ] {
        std::fs::write(&file, &bytes).unwrap();
        let mut editor = opened(&path);
        assert_eq!(editor.recipe.relief, 0.0);
        assert!(editor.relief_held.is_some());
        assert!(
            editor
                .warnings
                .iter()
                .any(|w| w.as_str() == UNREAD_RELIEF_WARNING)
        );
        assert!(
            editor
                .apply_develop(&DevelopIntent::SetRelief(1.0), 1.0)
                .is_err()
        );
        editor
            .apply_develop(
                &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
                2.0,
            )
            .unwrap();
        editor.commit_edit();
        editor.flush().unwrap();
        assert_eq!(std::fs::read(&file).unwrap(), bytes, "kept as it was");
        editor.reset_document();
    }
}

/// Relief without its edits file is held, not applied, and kept.
#[test]
fn relief_without_its_edits_is_held() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let file = strehl_edit::relief_path(&recipe_path(&path));
    let bytes = serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(1.0)).unwrap();
    std::fs::write(&file, &bytes).unwrap();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe.relief, 0.0);
    assert_eq!(editor.relief_held.as_deref(), Some(ORPHAN_RELIEF_STATUS));
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    editor.flush().unwrap();
    assert_eq!(std::fs::read(&file).unwrap(), bytes);
}

/// Copies beside a new recipe file (a version, a re-stacked run, an
/// archive) carry Relief; a recovery record keeps it beside the record.
#[test]
fn relief_goes_with_every_copy_of_the_edits() {
    let temporary = TemporaryDirectory::new();
    let copy = temporary.0.join("copy.strehl-edits.json");
    write_new_relief(&copy, &strehl_edit::ReliefFile::new(0.0)).unwrap();
    assert!(!strehl_edit::relief_path(&copy).exists(), "nothing at 0");
    write_new_relief(&copy, &strehl_edit::ReliefFile::new(1.0)).unwrap();
    assert_eq!(load_relief(&copy).unwrap().relief, 1.0);
    assert!(
        write_new_relief(&copy, &strehl_edit::ReliefFile::new(0.6)).is_err(),
        "never replaces"
    );
    let record = temporary.0.join("photo-0123.json");
    save_relief(&record, &strehl_edit::ReliefFile::new(0.75)).unwrap();
    assert!(temporary.0.join("photo-0123.relief").exists());
    assert_eq!(load_relief(&record).unwrap().relief, 0.75);
    // That its numbers are the subject's own goes with it, on each of these ways.
    let own = DevelopmentRecipe {
        relief: 0.75,
        relief_bare: true,
        ..Default::default()
    };
    let own = strehl_edit::ReliefFile::of(&own);
    let other = temporary.0.join("other.strehl-edits.json");
    write_new_relief(&other, &own).unwrap();
    save_relief(&record, &own).unwrap();
    for file in [&other, &record] {
        let mut read = DevelopmentRecipe::default();
        load_relief(file).unwrap().give(&mut read);
        assert_eq!((read.relief, read.relief_bare), (0.75, true));
    }
    save_relief(&record, &strehl_edit::ReliefFile::new(0.0)).unwrap();
    assert!(!temporary.0.join("photo-0123.relief").exists());
}

/// Rule 56 one level down: a field a later build wrote into Relief's file is
/// read past, the file is left as it is while the strength is unchanged, and
/// the field is carried when this build writes a new strength.
#[test]
fn a_later_field_in_relief_survives_every_save() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let edits = recipe_path(&path);
    save_recipe(&edits, &DevelopmentRecipe::default()).unwrap();
    let file = strehl_edit::relief_path(&edits);
    let later = b"{\n  \"format\": 1,\n  \"relief\": 0.8,\n  \"radius_px\": 12\n}".to_vec();
    std::fs::write(&file, &later).unwrap();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe.relief, 0.8);
    assert!(editor.relief_held.is_none());
    // An edit of another control leaves the file as it is.
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    editor.flush().unwrap();
    assert_eq!(std::fs::read(&file).unwrap(), later, "kept byte for byte");
    // A new strength is written with the later field carried.
    editor
        .apply_develop(&DevelopIntent::SetRelief(1.0), 2.0)
        .unwrap();
    editor.commit_edit();
    editor.flush().unwrap();
    let written: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!(
        written,
        serde_json::json!({"format": 1, "relief": 1.0, "radius_px": 12})
    );
    // And again after reopening, through another edit and another strength.
    editor.reset_document();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe.relief, 1.0);
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.5),
            3.0,
        )
        .unwrap();
    editor.commit_edit();
    editor
        .apply_develop(&DevelopIntent::SetRelief(0.6), 4.0)
        .unwrap();
    editor.commit_edit();
    editor.flush().unwrap();
    let written: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!(
        written,
        serde_json::json!({"format": 1, "relief": 0.6, "radius_px": 12})
    );
}

/// The same for the dust dots' file: a later top-level field survives an
/// edit that leaves the dots alone and one that changes them.
#[test]
fn a_later_field_in_the_dots_file_survives_every_save() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let edits = recipe_path(&path);
    save_recipe(&edits, &DevelopmentRecipe::default()).unwrap();
    let file = strehl_edit::ground_spots_path(&edits);
    let spot = |x: u32| strehl_edit::GroundSpot {
        frame: [256, 192],
        origin: [x, 4],
        lit: vec![[0, 0, 2], [1, 0, 2]],
        edge: Vec::new(),
        enabled: true,
    };
    let mut later =
        serde_json::to_value(strehl_edit::GroundSpotsFile::new(vec![spot(4), spot(20)])).unwrap();
    later["colour"] = serde_json::json!("later");
    let later = serde_json::to_vec_pretty(&later).unwrap();
    std::fs::write(&file, &later).unwrap();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe.ground_spots.len(), 2);
    assert!(editor.spots_held.is_none());
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    editor.flush().unwrap();
    assert_eq!(std::fs::read(&file).unwrap(), later, "kept byte for byte");
    // One dot removed: the later field is carried.
    editor.recipe.ground_spots.pop();
    editor.changed();
    editor.flush().unwrap();
    let written: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!(written["colour"], serde_json::json!("later"));
    assert_eq!(written["ground_spots"].as_array().unwrap().len(), 1);
}

/// Relief's file changed by another program while the photograph is open:
/// the edits are not saved, the other file is kept, and the words say why
/// and what to do.
#[test]
fn relief_changed_by_another_program_says_why_and_what_to_do() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let edits = recipe_path(&path);
    save_recipe(&edits, &DevelopmentRecipe::default()).unwrap();
    let file = strehl_edit::relief_path(&edits);
    std::fs::write(&file, b"{\"format\":1,\"relief\":1.0}").unwrap();
    let mut editor = opened(&path);
    editor.recovery_root = Some(temporary.0.join("recovered"));
    let other = b"{\"format\":1,\"relief\":0.5}".to_vec();
    std::fs::write(&file, &other).unwrap();
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    let error = format!("{:#}", editor.flush().unwrap_err());
    assert!(error.contains("another program"), "{error}");
    assert!(error.contains("then this one again"), "{error}");
    assert_eq!(std::fs::read(&file).unwrap(), other);
    // What the words tell the owner to do works: the save fails in the
    // editor's own autosave, the edits are kept, and reopening saves them
    // with this Relief.
    editor.changed();
    poll_until(&mut editor, |state| {
        state
            .error
            .as_deref()
            .is_some_and(|e| e.starts_with("Saving edits"))
    });
    assert_eq!(std::fs::read(&file).unwrap(), other);
    assert!(
        temporary
            .0
            .join("recovered")
            .read_dir()
            .unwrap()
            .next()
            .is_some()
    );
    // Another photograph, then this one again.
    let elsewhere = temporary.0.join("other").join("result.tiff");
    std::fs::create_dir(elsewhere.parent().unwrap()).unwrap();
    strehl_edit::save_linear_tiff(&elsewhere, &subject()).unwrap();
    editor.open(elsewhere);
    poll_until(&mut editor, |state| {
        state.loaded.is_some() && state.loading.is_none()
    });
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() && state.loading.is_none()
    });
    assert_eq!(editor.recipe.relief, 1.0);
    assert_eq!(editor.recipe.global.exposure, 0.25);
    editor.flush().unwrap();
    assert_eq!(load_relief(&edits).unwrap().relief, 1.0);
    let saved: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&edits).unwrap()).unwrap();
    assert_eq!(saved.global.exposure, 0.25);
}

/// One photograph with Relief at 1.00 and two dots read from their files,
/// opened with a recovery folder; the three files' bytes as opened.
fn with_both_files(temporary: &TemporaryDirectory) -> (PathBuf, EditorState, [Vec<u8>; 3]) {
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &subject()).unwrap();
    let edits = recipe_path(&path);
    save_recipe(&edits, &DevelopmentRecipe::default()).unwrap();
    std::fs::write(
        strehl_edit::relief_path(&edits),
        serde_json::to_vec_pretty(&strehl_edit::ReliefFile::new(1.0)).unwrap(),
    )
    .unwrap();
    let spot = |x: u32| strehl_edit::GroundSpot {
        frame: [256, 192],
        origin: [x, 4],
        lit: vec![[0, 0, 2], [1, 0, 2]],
        edge: Vec::new(),
        enabled: true,
    };
    std::fs::write(
        strehl_edit::ground_spots_path(&edits),
        ground_spots_bytes(&[spot(4), spot(20)]).unwrap(),
    )
    .unwrap();
    let mut editor = opened(&path);
    editor.recovery_root = Some(temporary.0.join("recovered"));
    assert_eq!(editor.recipe.relief, 1.0);
    assert_eq!(editor.recipe.ground_spots.len(), 2);
    let bytes = [
        std::fs::read(&edits).unwrap(),
        std::fs::read(strehl_edit::relief_path(&edits)).unwrap(),
        std::fs::read(strehl_edit::ground_spots_path(&edits)).unwrap(),
    ];
    (path, editor, bytes)
}

/// The editor's own autosave refuses; then the three files on disk and the
/// recovery record (which must hold the whole edit).
fn refused(editor: &mut EditorState, path: &Path) -> ([Vec<u8>; 3], DevelopmentRecipe, f32, usize) {
    editor.changed();
    poll_until(editor, |state| {
        state
            .error
            .as_deref()
            .is_some_and(|e| e.starts_with("Saving edits"))
    });
    let edits = recipe_path(path);
    let on_disk = [
        std::fs::read(&edits).unwrap(),
        std::fs::read(strehl_edit::relief_path(&edits)).unwrap(),
        std::fs::read(strehl_edit::ground_spots_path(&edits)).unwrap(),
    ];
    let folder = editor.recovery_root.clone().unwrap();
    let record = std::fs::read_dir(&folder)
        .unwrap()
        .map(|e| e.unwrap().path())
        .find(|p| p.extension().is_some_and(|x| x == "json"))
        .expect("a recovery record");
    let value: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&record).unwrap()).unwrap();
    let recipe: DevelopmentRecipe = serde_json::from_value(value["recipe"].clone()).unwrap();
    (
        on_disk,
        recipe,
        load_relief(&record).unwrap().relief,
        load_ground_spots(&record).unwrap().len(),
    )
}

/// Another program changed the dots' file; the next edit also sets Relief.
/// The save is refused and writes nothing at all: Relief's file, the dots'
/// file and the edits file stay byte for byte; the recovery record holds the
/// whole edit (exposure, Relief, the dots).
#[test]
fn a_refused_save_writes_nothing_when_the_dots_file_changed_elsewhere() {
    let temporary = TemporaryDirectory::new();
    let (path, mut editor, before) = with_both_files(&temporary);
    let edits = recipe_path(&path);
    let other = ground_spots_bytes(&editor.recipe.ground_spots[..1]).unwrap();
    std::fs::write(strehl_edit::ground_spots_path(&edits), &other).unwrap();
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    editor
        .apply_develop(&DevelopIntent::SetRelief(0.7), 2.0)
        .unwrap();
    editor.commit_edit();
    let (on_disk, recipe, relief, spots) = refused(&mut editor, &path);
    assert_eq!(on_disk[0], before[0], "the edits file was written");
    assert_eq!(on_disk[1], before[1], "Relief's file was written");
    assert_eq!(
        on_disk[2], other,
        "the other program's dots file was replaced"
    );
    assert_eq!(recipe.global.exposure, 0.25);
    assert_eq!(relief, 0.7);
    assert_eq!(spots, 2);
}

/// The mirror: another program changed Relief's file; the next edit also
/// changes the dots. Nothing is written; the record holds the whole edit.
#[test]
fn a_refused_save_writes_nothing_when_reliefs_file_changed_elsewhere() {
    let temporary = TemporaryDirectory::new();
    let (path, mut editor, before) = with_both_files(&temporary);
    let edits = recipe_path(&path);
    let other = b"{\"format\":1,\"relief\":0.5}".to_vec();
    std::fs::write(strehl_edit::relief_path(&edits), &other).unwrap();
    editor
        .apply_develop(
            &DevelopIntent::Adjust(crate::develop_station::AdjustmentField::Exposure, 0.25),
            1.0,
        )
        .unwrap();
    editor.commit_edit();
    editor.recipe.ground_spots.pop();
    let (on_disk, recipe, relief, spots) = refused(&mut editor, &path);
    assert_eq!(on_disk[0], before[0], "the edits file was written");
    assert_eq!(
        on_disk[1], other,
        "the other program's Relief file was replaced"
    );
    assert_eq!(on_disk[2], before[2], "the dots' file was written");
    assert_eq!(recipe.global.exposure, 0.25);
    assert_eq!(relief, 1.0);
    assert_eq!(spots, 1);
}

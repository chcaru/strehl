use super::*;
use crate::develop_station::{
    AdjustmentField, DevelopIntent,
    layers::{self, LayerIntent},
};
use crate::edit_workspace::{EditorState, recipe_path};
use std::path::PathBuf;
use std::time::{Duration, Instant};
use strehl_edit::{Backdrop, BackdropKey, KeyArea, KeyChoice, RegionShape};

fn keep(id: &str) -> KeyArea {
    KeyArea::new(id, KeyChoice::Keep)
}

fn with_region(id: &str) -> DevelopmentRecipe {
    DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 0.002,
            softness: 1.0,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        }),
        regions: vec![strehl_edit::RegionAdjustment {
            id: id.into(),
            name: "Skin".into(),
            note: String::new(),
            shape: skin(),
            feather: 0.4,
            enabled: true,
            adjustments: Default::default(),
            source_range: None,
        }],
        ..Default::default()
    }
}

fn skin() -> RegionShape {
    RegionShape::Rectangle {
        min: [0.3, 0.3],
        max: [0.7, 0.6],
    }
}

/// The choices beside `edits`, for the regions `recipe` holds.
fn saved(edits: &Path, recipe: &DevelopmentRecipe) -> Vec<KeyArea> {
    let mut recipe = recipe.clone();
    assert_eq!(load_key_areas(edits, &mut recipe).unwrap(), [""; 0]);
    recipe.key_areas
}

fn save(edits: &Path, recipe: &DevelopmentRecipe, basis: &mut SpotsBasis) -> anyhow::Result<()> {
    crate::edit_workspace::save_recipe_checked(
        edits,
        recipe,
        &mut SpotsBasis::Unknown,
        &mut SpotsBasis::Unknown,
        &mut SpotsBasis::Unknown,
        basis,
    )
}

fn open(edits: &Path) -> (DevelopmentRecipe, SpotsLoad, Vec<String>) {
    let (read, mut recipe) = match std::fs::read(edits) {
        Ok(bytes) => (true, serde_json::from_slice(&bytes).unwrap()),
        Err(_) => (false, DevelopmentRecipe::default()),
    };
    let mut warnings = Vec::new();
    let load = open_key_areas(edits, read, &mut recipe, &mut warnings);
    (recipe, load, warnings)
}

#[test]
fn areas_live_beside_the_edits_and_survive_an_older_builds_save() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let file = key_areas_path(&edits);
    assert_eq!(file.file_name().unwrap(), "result.strehl-key-areas.json");
    let without = with_region("a");
    let mut recipe = without.clone();
    recipe.key_areas = vec![keep("a")];
    let mut basis = SpotsBasis::Absent;
    save(&edits, &recipe, &mut basis).unwrap();
    // The edits file is exactly what is written without the areas.
    assert_eq!(
        std::fs::read(&edits).unwrap(),
        serde_json::to_vec_pretty(&without).unwrap()
    );
    let (opened, load, warnings) = open(&edits);
    assert_eq!(opened, recipe);
    assert_eq!((load.held, warnings), (None, vec![]));
    // An older build saves its edits: the areas' file is untouched and acts.
    let bytes = std::fs::read(&file).unwrap();
    let mut older = without.clone();
    older.global.contrast = 12.0;
    std::fs::write(&edits, serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    let (opened, _, _) = open(&edits);
    assert_eq!(opened.key_areas, recipe.key_areas);
    assert_eq!(opened.global.contrast, 12.0);
    // It removes the region: the choice does nothing, a later region under
    // the same id does not take it, and the next save here puts it away.
    older.regions.clear();
    std::fs::write(&edits, serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    let (opened, load, warnings) = open(&edits);
    assert_eq!((opened.key_areas.len(), warnings.len()), (0, 0));
    assert_eq!(
        std::fs::read(&file).unwrap(),
        bytes,
        "opening writes nothing"
    );
    basis = load.basis;
    save(&edits, &opened, &mut basis).unwrap();
    assert!(!file.exists());
}

#[test]
fn an_areas_file_this_build_cannot_read_is_kept_as_it_was() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let file = key_areas_path(&edits);
    let mut recipe = with_region("a");
    std::fs::write(&edits, serde_json::to_vec_pretty(&recipe).unwrap()).unwrap();
    for unread in [
        &b"{"[..],
        br#"{"format":2,"areas":[]}"#,
        br#"{"format":1,"areas":[{"region":"a","choice":"glow"}]}"#,
    ] {
        std::fs::write(&file, unread).unwrap();
        let (opened, load, warnings) = open(&edits);
        assert!(opened.key_areas.is_empty());
        assert_eq!(load.basis, SpotsBasis::Held);
        assert_eq!(warnings, [UNREAD_AREAS_WARNING]);
        let mut basis = load.basis;
        recipe.global.exposure += 0.25;
        save(&edits, &recipe, &mut basis).unwrap();
        assert_eq!(std::fs::read(&file).unwrap(), unread, "an edit keeps it");
        let before = std::fs::read(&edits).unwrap();
        let mut chosen = recipe.clone();
        chosen.key_areas = vec![keep("a")];
        assert!(save(&edits, &chosen, &mut basis).is_err());
        assert_eq!(std::fs::read(&file).unwrap(), unread);
        assert_eq!(std::fs::read(&edits).unwrap(), before, "nothing at all");
    }
    // Areas without their edits file are kept and not applied.
    let bytes = serde_json::to_vec(&KeyAreasFile::new(vec![keep("a")])).unwrap();
    std::fs::write(&file, &bytes).unwrap();
    std::fs::remove_file(&edits).unwrap();
    let (opened, load, warnings) = open(&edits);
    assert!(opened.key_areas.is_empty());
    assert_eq!(load.basis, SpotsBasis::Held);
    assert_eq!(warnings, [ORPHAN_AREAS_WARNING]);
}

#[test]
fn another_programs_areas_and_a_later_builds_fields_are_kept() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let file = key_areas_path(&edits);
    let mut recipe = with_region("a");
    std::fs::write(&edits, serde_json::to_vec_pretty(&recipe).unwrap()).unwrap();
    std::fs::write(
        &file,
        br#"{"format":1,"areas":[{"region":"a","choice":"keep","edge":9}],"later":true}"#,
    )
    .unwrap();
    let (opened, load, _) = open(&edits);
    let mut basis = load.basis;
    recipe = opened;
    recipe.set_key_choice("a", Some(KeyChoice::Black));
    save(&edits, &recipe, &mut basis).unwrap();
    let read: serde_json::Value = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    let outline = &read["areas"][0]["outline"];
    assert_eq!(outline.as_str().map(str::len), Some(24));
    assert_eq!(
        read,
        serde_json::json!({"format":1,"later":true,
            "areas":[{"region":"a","choice":"black","edge":9,"outline":outline}]})
    );
    // The last area gone, the later build's field keeps the file.
    recipe.set_key_choice("a", None);
    save(&edits, &recipe, &mut basis).unwrap();
    let read: serde_json::Value = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!(
        read,
        serde_json::json!({"format":1,"later":true,"areas":[]})
    );
    // Changed elsewhere while the photograph is open: not written over.
    let theirs = serde_json::to_vec(&KeyAreasFile::new(vec![keep("b")])).unwrap();
    std::fs::write(&file, &theirs).unwrap();
    recipe.key_areas = vec![keep("a")];
    let refused = save(&edits, &recipe, &mut basis).unwrap_err().to_string();
    assert_eq!(refused, AREAS_CHANGED_ELSEWHERE);
    assert_eq!(std::fs::read(&file).unwrap(), theirs);
}

#[test]
fn copies_carry_the_areas_and_never_replace_them() {
    let root = tempfile::tempdir().unwrap();
    let copy = root.path().join("version.json");
    let mut a = with_region("a");
    write_new_key_areas(&copy, &KeyAreasFile::of(&a)).unwrap();
    assert!(!key_areas_path(&copy).exists());
    a.key_areas = vec![keep("a")];
    write_new_key_areas(&copy, &KeyAreasFile::of(&a)).unwrap();
    assert_eq!(saved(&copy, &a), [keep("a")]);
    assert!(write_new_key_areas(&copy, &KeyAreasFile::of(&a)).is_err());
    let mut b = with_region("b");
    b.key_areas = vec![keep("b")];
    save_key_areas(&copy, &b).unwrap();
    assert_eq!(saved(&copy, &b), [keep("b")]);
    save_key_areas(&copy, &with_region("b")).unwrap();
    assert!(saved(&copy, &b).is_empty());
}

/// A dark skin the key takes, with a bright band above it, on a darker
/// ground: 600 by 400.
fn photograph() -> strehl_edit::LinearImage {
    let mut pixels = Vec::with_capacity(600 * 400 * 3);
    for y in 0..400 {
        for x in 0..600 {
            let v = if (150..450).contains(&x) && (60..100).contains(&y) {
                0.2
            } else if (150..450).contains(&x) && (100..300).contains(&y) {
                0.0012
            } else {
                0.0002
            };
            let v = v * (1.0 + 0.1 * (((x / 3 + y / 5) % 2) as f32));
            pixels.extend([v, v * 0.8, v * 0.6]);
        }
    }
    strehl_edit::LinearImage {
        width: 600,
        height: 400,
        pixels,
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn poll_until(editor: &mut EditorState, done: impl Fn(&EditorState) -> bool) {
    let context = eframe::egui::Context::default();
    let deadline = Instant::now() + Duration::from_secs(20);
    while !done(editor) {
        assert!(Instant::now() < deadline, "{:?}", editor.error);
        editor.poll(&context, 2048);
        std::thread::sleep(Duration::from_millis(2));
    }
}

fn opened(path: &Path) -> EditorState {
    let mut editor = EditorState::default();
    editor.open(path.to_path_buf());
    poll_until(&mut editor, |e| e.loaded.is_some() || e.error.is_some());
    assert!(editor.loaded.is_some(), "{:?}", editor.error);
    editor
}

fn fixture() -> (tempfile::TempDir, PathBuf, PathBuf) {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &photograph()).unwrap();
    let edits = recipe_path(&path);
    let mut recipe = with_region("a");
    recipe.regions.clear();
    std::fs::write(&edits, serde_json::to_vec_pretty(&recipe).unwrap()).unwrap();
    (root, path, edits)
}

fn choose(editor: &mut EditorState, id: &str, choice: Option<KeyChoice>) -> anyhow::Result<()> {
    editor
        .apply_develop(&DevelopIntent::SetKeyChoice(id.into(), choice), 0.0)
        .map(|_| ())
}

/// The whole path: a drawn region, its choice, one undo step each, the save,
/// a later session, and a region's removal with its choice.
#[test]
fn a_choice_is_one_undo_step_and_a_later_session_opens_it() {
    let (_root, path, edits) = fixture();
    let mut editor = opened(&path);
    let id = editor.add_region(skin()).unwrap();
    let drawn = editor.recipe.clone();
    choose(&mut editor, &id, Some(KeyChoice::Keep)).unwrap();
    assert_eq!(editor.recipe.key_areas, [keep(&id)]);
    let kept = editor.recipe.clone();
    choose(&mut editor, &id, Some(KeyChoice::Black)).unwrap();
    assert!(editor.undo());
    assert_eq!(editor.recipe, kept);
    assert!(editor.undo());
    assert_eq!(editor.recipe, drawn);
    assert!(editor.redo());
    assert_eq!(editor.recipe, kept);
    // The same choice again is no step; a region that is gone is refused.
    let depth = editor.history_depths();
    choose(&mut editor, &id, Some(KeyChoice::Keep)).unwrap();
    assert_eq!(editor.history_depths(), depth);
    assert!(choose(&mut editor, "gone", Some(KeyChoice::Keep)).is_err());
    let rows = layers::layer_rows(&editor.recipe, |_| false);
    assert_eq!(
        rows[0].detail,
        "Region · no change · feather 0.4 · kept from the key"
    );
    editor.flush().unwrap();
    assert_eq!(saved(&edits, &kept), [keep(&id)]);
    editor.reset_document();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe, kept);
    // The region goes with its choice, and an undo brings both back.
    let next = layers::apply_layer_intent(
        &editor.recipe,
        &LayerIntent::Remove(layers::LayerId::Region(id.clone())),
    )
    .unwrap()
    .unwrap();
    editor.replace(next).unwrap();
    assert!(editor.recipe.key_areas.is_empty());
    editor.flush().unwrap();
    assert!(!key_areas_path(&edits).exists());
    assert!(editor.undo());
    assert_eq!(editor.recipe, kept);
    editor.flush().unwrap();
    assert_eq!(saved(&edits, &kept), [keep(&id)]);
}

/// A file held at opening refuses a choice in words, and another program's
/// change while the photograph is open loses nothing.
#[test]
fn a_held_file_refuses_a_choice_and_a_refused_save_is_recovered() {
    let (root, path, edits) = fixture();
    std::fs::write(key_areas_path(&edits), br#"{"format":9}"#).unwrap();
    let mut editor = opened(&path);
    assert_eq!(editor.warnings, [UNREAD_AREAS_WARNING]);
    let id = editor.add_region(skin()).unwrap();
    let refused = choose(&mut editor, &id, Some(KeyChoice::Keep)).unwrap_err();
    assert_eq!(refused.to_string(), UNREAD_AREAS_STATUS);
    editor.flush().unwrap();
    assert_eq!(
        std::fs::read(key_areas_path(&edits)).unwrap(),
        br#"{"format":9}"#
    );
    editor.reset_document();
    std::fs::remove_file(key_areas_path(&edits)).unwrap();
    let mut editor = opened(&path);
    let recovered = root.path().join("recovered");
    editor.recovery_root = Some(recovered.clone());
    let theirs = serde_json::to_vec(&KeyAreasFile::new(vec![keep("theirs")])).unwrap();
    std::fs::write(key_areas_path(&edits), &theirs).unwrap();
    choose(&mut editor, &id, Some(KeyChoice::Black)).unwrap();
    poll_until(&mut editor, |e| {
        e.error
            .as_deref()
            .is_some_and(|w| w.starts_with("Saving edits"))
    });
    assert_eq!(std::fs::read(key_areas_path(&edits)).unwrap(), theirs);
    let record = std::fs::read_dir(&recovered)
        .unwrap()
        .map(|e| e.unwrap().path())
        .find(|p| p.extension().is_some_and(|x| x == "json"))
        .expect("a recovery record");
    assert_eq!(
        saved(&record, &editor.recipe),
        [KeyArea::new(&id, KeyChoice::Black)]
    );
    // A later start reads the record back with its choice.
    let mut later = EditorState {
        recovery_root: Some(recovered),
        ..Default::default()
    };
    later.restore_recoveries();
    assert!(later.error.is_none(), "{:?}", later.error);
    let back: Vec<_> = later.recoveries.values().collect();
    assert_eq!(back.len(), 1);
    assert_eq!(back[0].key_areas, [KeyArea::new(&id, KeyChoice::Black)]);
    // An older build put its own record there, with another region under the
    // name: no choice, and the words wait for the person who restores it.
    let mut theirs: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&record).unwrap()).unwrap();
    theirs["recipe"]["regions"][0]["shape"]["min"][0] = 0.31.into();
    std::fs::write(&record, serde_json::to_vec(&theirs).unwrap()).unwrap();
    later = EditorState {
        recovery_root: later.recovery_root.take(),
        ..Default::default()
    };
    later.restore_recoveries();
    assert!(later.recoveries.values().all(|r| r.key_areas.is_empty()));
    let words: Vec<_> = later.recovery_words.values().flatten().collect();
    assert_eq!(words.len(), 1);
    assert!(words[0].starts_with("Black was taken off the region"));
}

/// An older build removes a kept region and gives its name to another: the
/// new region gets no Keep, the photograph says so, its file is touched by
/// the next save alone, and one the older build only edits keeps its choice.
#[test]
fn a_name_an_older_build_used_again_gets_no_choice_and_it_is_said() {
    let (_root, path, edits) = fixture();
    let mut recipe = with_region("region-copy-1");
    recipe.key_areas = vec![keep("region-copy-1")];
    save(&edits, &recipe, &mut SpotsBasis::Absent).unwrap();
    let file = key_areas_path(&edits);
    let bytes = std::fs::read(&file).unwrap();
    let mut older = with_region("region-copy-1");
    older.regions[0].adjustments.exposure = 1.0;
    older.regions[0].name = "Left wing".into();
    std::fs::write(&edits, serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    let (kept, _, warnings) = open(&edits);
    assert_eq!((kept.key_areas.len(), warnings.len()), (1, 0));
    older.regions[0].shape = RegionShape::Rectangle {
        min: [0.0, 0.7],
        max: [0.4, 1.0],
    };
    std::fs::write(&edits, serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    let mut editor = opened(&path);
    assert!(editor.recipe.key_areas.is_empty(), "no Keep on bare ground");
    assert_eq!(editor.warnings.len(), 1, "{:?}", editor.warnings);
    assert!(
        editor.warnings[0].starts_with("Keep was taken off the region \u{201c}Left wing\u{201d}"),
        "{:?}",
        editor.warnings
    );
    assert_eq!(
        std::fs::read(&file).unwrap(),
        bytes,
        "opening writes nothing"
    );
    let mut lost = Vec::new();
    let queued = crate::edit_workspace::read_saved_edits(&path, &mut lost)
        .unwrap()
        .unwrap();
    assert!(queued.key_areas.is_empty());
    assert_eq!(lost, editor.warnings);
    // Given again it belongs to the new region, from the next opening on.
    choose(&mut editor, "region-copy-1", Some(KeyChoice::Keep)).unwrap();
    editor.flush().unwrap();
    editor.reset_document();
    let editor = opened(&path);
    assert_eq!(editor.recipe.key_areas, [keep("region-copy-1")]);
    assert!(editor.warnings.is_empty());
}

/// A region moved here takes its choice along, saved with its new outline.
#[test]
fn a_region_moved_here_keeps_its_choice() {
    let (_root, path, _) = fixture();
    let mut editor = opened(&path);
    let id = editor.add_region(skin()).unwrap();
    choose(&mut editor, &id, Some(KeyChoice::Keep)).unwrap();
    editor.flush().unwrap();
    let mut moved = editor.recipe.clone();
    moved.regions[0].shape = RegionShape::Rectangle {
        min: [0.31, 0.3],
        max: [0.7, 0.6],
    };
    editor.replace(moved.clone()).unwrap();
    editor.flush().unwrap();
    editor.reset_document();
    let editor = opened(&path);
    assert_eq!(editor.recipe, moved);
    assert_eq!(editor.recipe.key_areas, [keep(&id)]);
    assert!(editor.warnings.is_empty());
}

/// "Measure again" and the outline read no area; Clipping's green marks are
/// what a Keep area holds from the key, ground it covers included, and end
/// with the area.
#[test]
fn the_measurement_ignores_areas_and_the_marks_show_what_a_keep_area_holds() {
    let (_root, path, _) = fixture();
    let mut editor = opened(&path);
    let measured = |editor: &mut EditorState| {
        editor
            .apply_develop(&DevelopIntent::MeasureGround, 0.0)
            .unwrap();
        poll_until(editor, |e| e.ground_status().is_none());
        (editor.recipe.backdrop, editor.ground_status())
    };
    let dark = editor.recipe.backdrop;
    let alone = measured(&mut editor);
    let id = editor
        .add_region(RegionShape::Rectangle {
            min: [0.2, 0.3],
            max: [0.7, 0.9],
        })
        .unwrap();
    choose(&mut editor, &id, Some(KeyChoice::Keep)).unwrap();
    assert_eq!(measured(&mut editor), alone);
    assert_eq!(editor.recipe.key_areas, [keep(&id)]);
    editor
        .apply_develop(&DevelopIntent::SetBackdrop(dark), 0.0)
        .unwrap();
    let job = editor.development_job(false).unwrap();
    let marks = crate::edit_workspace::kept_marks(&job, [600, 400])
        .unwrap()
        .expect("marks");
    let at = |x: usize, y: usize| marks[y * 600 + x];
    // The skin and the ground beside and under it, inside the area.
    assert!(at(300, 200) && at(135, 200) && at(300, 340));
    // Nothing outside it.
    assert!(!at(110, 200) && !at(500, 200) && !at(300, 380) && !at(300, 80));
    choose(&mut editor, &id, Some(KeyChoice::Black)).unwrap();
    let job = editor.development_job(false).unwrap();
    assert!(
        crate::edit_workspace::kept_marks(&job, [600, 400])
            .unwrap()
            .is_none()
    );
}

/// A slider's gesture and a choice in one session do not lose each other.
#[test]
fn a_choice_after_a_slider_keeps_both() {
    let (_root, path, _) = fixture();
    let mut editor = opened(&path);
    let id = editor.add_region(skin()).unwrap();
    editor
        .apply_develop(&DevelopIntent::Adjust(AdjustmentField::Exposure, 0.5), 1.0)
        .unwrap();
    choose(&mut editor, &id, Some(KeyChoice::Keep)).unwrap();
    assert_eq!(editor.recipe.regions[0].adjustments.exposure, 0.5);
    assert!(editor.undo());
    assert_eq!(editor.recipe.regions[0].adjustments.exposure, 0.5);
    assert!(editor.recipe.key_areas.is_empty());
}

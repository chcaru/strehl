use super::*;
use crate::develop_station::{
    AdjustmentField, DevelopIntent, DevelopTool,
    plate::{OutlineState, PlateAction},
};
use crate::edit_workspace::{EditorState, recipe_path};
use std::time::{Duration, Instant};

const PHOTO: Option<[u32; 2]> = Some([600, 400]);

fn plate() -> Plate {
    Plate::from_view([600, 400], [310.5, 190.25], [400.0, 600.0], 61.7)
}

fn save(edits: &Path, recipe: &DevelopmentRecipe, basis: &mut SpotsBasis) -> anyhow::Result<()> {
    crate::edit_workspace::save_recipe_checked(
        edits,
        recipe,
        &mut SpotsBasis::Unknown,
        &mut SpotsBasis::Unknown,
        basis,
        &mut SpotsBasis::Unknown,
    )
}

/// The edits file as the present builds read it: strictly.
fn read_edits(edits: &Path) -> DevelopmentRecipe {
    serde_json::from_slice(&std::fs::read(edits).unwrap()).unwrap()
}

fn open(edits: &Path) -> (DevelopmentRecipe, SpotsLoad, Vec<String>) {
    let (read, mut recipe) = match std::fs::read(edits) {
        Ok(bytes) => (true, serde_json::from_slice(&bytes).unwrap()),
        Err(_) => (false, DevelopmentRecipe::default()),
    };
    let mut warnings = Vec::new();
    let load = open_plate(edits, read, PHOTO, &mut recipe, &mut warnings);
    (recipe, load, warnings)
}

#[test]
fn a_plate_lives_beside_the_edits_and_survives_an_older_builds_save() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let file = plate_path(&edits);
    assert_eq!(file.file_name().unwrap(), "result.strehl-plate.json");
    let mut recipe = DevelopmentRecipe::default();
    recipe.global.exposure = 0.5;
    let without = recipe.clone();
    recipe.plate = Some(plate());
    let mut basis = SpotsBasis::Absent;
    save(&edits, &recipe, &mut basis).unwrap();
    // The edits file is exactly what is written without the plate.
    assert_eq!(
        std::fs::read(&edits).unwrap(),
        serde_json::to_vec_pretty(&without).unwrap()
    );
    let (opened, load, warnings) = open(&edits);
    assert_eq!(opened, recipe);
    assert_eq!((load.held, warnings), (None, vec![]));
    // An older build saves its edits, with a crop of its own: the plate's file
    // is untouched, the plate is shown and the words say so.
    let bytes = std::fs::read(&file).unwrap();
    let mut older = read_edits(&edits);
    older.global.contrast = 12.0;
    older.crop = Some(strehl_edit::Crop {
        min: [0.1, 0.1],
        max: [0.6, 0.6],
        angle_deg: 2.0,
    });
    std::fs::write(&edits, serde_json::to_vec_pretty(&older).unwrap()).unwrap();
    assert_eq!(std::fs::read(&file).unwrap(), bytes);
    let (opened, load, warnings) = open(&edits);
    assert_eq!(opened.plate, Some(plate()));
    assert_eq!(opened.crop, older.crop);
    assert_eq!(opened.global.contrast, 12.0);
    assert_eq!(warnings, [CROP_BESIDE_PLATE_WARNING]);
    // Without a plate the file goes.
    basis = load.basis;
    save(&edits, &older, &mut basis).unwrap();
    assert!(!file.exists());
    assert_eq!(open(&edits).0, older);
}

#[test]
fn a_plate_file_this_build_cannot_use_is_kept_as_it_was() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let file = plate_path(&edits);
    std::fs::write(
        &edits,
        serde_json::to_vec_pretty(&DevelopmentRecipe::default()).unwrap(),
    )
    .unwrap();
    let far = Plate {
        min: [4.0, 4.0],
        max: [5.0, 5.0],
        ..plate()
    };
    for unread in [
        b"{".to_vec(),
        br#"{"format":2,"plate":null}"#.to_vec(),
        serde_json::to_vec(&PlateFile::new(far)).unwrap(),
    ] {
        std::fs::write(&file, &unread).unwrap();
        let (opened, load, warnings) = open(&edits);
        assert_eq!(opened.plate, None);
        assert_eq!(load.basis, SpotsBasis::Held);
        assert!(load.held.is_some());
        assert_eq!(warnings, [UNREAD_PLATE_WARNING]);
        let mut basis = load.basis;
        let mut recipe = DevelopmentRecipe::default();
        recipe.global.exposure = 0.25;
        save(&edits, &recipe, &mut basis).unwrap();
        assert_eq!(std::fs::read(&file).unwrap(), unread, "an edit keeps it");
        recipe.plate = Some(plate());
        let before = std::fs::read(&edits).unwrap();
        assert!(save(&edits, &recipe, &mut basis).is_err());
        assert_eq!(std::fs::read(&file).unwrap(), unread);
        assert_eq!(std::fs::read(&edits).unwrap(), before, "nothing at all");
    }
    // A plate without its edits file is kept and not applied.
    let bytes = serde_json::to_vec(&PlateFile::new(plate())).unwrap();
    std::fs::write(&file, &bytes).unwrap();
    std::fs::remove_file(&edits).unwrap();
    let (opened, load, warnings) = open(&edits);
    assert_eq!((opened.plate, load.basis), (None, SpotsBasis::Held));
    assert_eq!(warnings, [ORPHAN_PLATE_WARNING]);
}

#[test]
fn another_programs_plate_and_a_later_builds_fields_are_kept() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let file = plate_path(&edits);
    let mut later = PlateFile::new(plate());
    later.extra.insert("later".into(), true.into());
    std::fs::write(
        &edits,
        serde_json::to_vec_pretty(&DevelopmentRecipe::default()).unwrap(),
    )
    .unwrap();
    std::fs::write(&file, serde_json::to_vec(&later).unwrap()).unwrap();
    let (mut recipe, load, _) = open(&edits);
    let mut basis = load.basis;
    recipe.plate = Some(Plate {
        turns: 3,
        ..plate()
    });
    save(&edits, &recipe, &mut basis).unwrap();
    let read: PlateFile = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!(read.plate, recipe.plate);
    assert_eq!(read.extra["later"], true);
    recipe.plate = None;
    save(&edits, &recipe, &mut basis).unwrap();
    let read: PlateFile = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
    assert_eq!((read.plate, &read.extra["later"]), (None, &true.into()));
    assert_eq!(open(&edits).0.plate, None);
    // Changed elsewhere while the photograph is open: not written over.
    let theirs = serde_json::to_vec(&PlateFile::new(Plate::whole())).unwrap();
    std::fs::write(&file, &theirs).unwrap();
    recipe.plate = Some(plate());
    let refused = save(&edits, &recipe, &mut basis).unwrap_err().to_string();
    assert_eq!(refused, PLATE_CHANGED_ELSEWHERE);
    assert_eq!(std::fs::read(&file).unwrap(), theirs);
}

#[test]
fn copies_carry_the_plate_and_never_replace_one() {
    let root = tempfile::tempdir().unwrap();
    let copy = root.path().join("version.json");
    write_new_plate(&copy, None).unwrap();
    assert!(!plate_path(&copy).exists());
    write_new_plate(&copy, Some(plate())).unwrap();
    assert_eq!(load_plate(&copy).unwrap(), Some(plate()));
    assert!(write_new_plate(&copy, Some(plate())).is_err());
    save_plate(&copy, Some(Plate::whole())).unwrap();
    assert_eq!(load_plate(&copy).unwrap(), Some(Plate::whole()));
    save_plate(&copy, None).unwrap();
    assert_eq!(load_plate(&copy).unwrap(), None);
}

/// A dark ground with a long, tilted lit body: 600 by 400.
fn photograph() -> strehl_edit::LinearImage {
    let mut pixels = Vec::with_capacity(600 * 400 * 3);
    let (sin, cos) = 30.0f32.to_radians().sin_cos();
    for y in 0..400 {
        for x in 0..600 {
            let (dx, dy) = (x as f32 + 0.5 - 330.0, y as f32 + 0.5 - 190.0);
            let (u, v) = (dx * cos + dy * sin, dy * cos - dx * sin);
            let lit = (u / 150.0).powi(2) + (v / 45.0).powi(2) < 1.0;
            let value = if lit {
                0.1 + 0.2 * (((x / 4 + y / 4) % 2) as f32)
            } else {
                0.0002
            };
            pixels.extend([value, value * 0.8, value * 0.6]);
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

fn keyed() -> DevelopmentRecipe {
    DevelopmentRecipe {
        backdrop: Some(strehl_edit::Backdrop {
            threshold: 0.002,
            softness: 1.0,
            key: strehl_edit::BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        }),
        ..Default::default()
    }
}

/// The whole path: the outline read on its worker, the one choice, the save,
/// a later session, a refused save's recovery record, and the way back.
#[test]
fn the_heads_choice_is_saved_and_a_later_session_opens_it() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &photograph()).unwrap();
    let edits = recipe_path(&path);
    std::fs::write(&edits, serde_json::to_vec_pretty(&keyed()).unwrap()).unwrap();
    let mut editor = opened(&path);
    editor
        .apply_develop(&DevelopIntent::SelectTool(DevelopTool::Crop), 0.0)
        .unwrap();
    poll_until(&mut editor, |e| {
        !matches!(
            e.develop.plate.outline,
            OutlineState::Unknown | OutlineState::Reading
        )
    });
    let OutlineState::Ready(outline) = editor.develop.plate.outline.clone() else {
        panic!("{:?}", editor.develop.plate.outline);
    };
    // The body lies 30 degrees below level: 120 clockwise from up, or its
    // other end at -60.
    let axis = outline.axis_deg.rem_euclid(180.0);
    assert!((axis - 120.0).abs() < 1.0, "{axis}");
    editor
        .apply_develop(
            &DevelopIntent::Plate(PlateAction::HeadUp { other: false }),
            1.0,
        )
        .unwrap();
    let plate = editor.recipe.plate.expect("it passes the photograph");
    editor.flush().unwrap();
    assert_eq!(load_plate(&edits).unwrap(), Some(plate));
    assert_eq!(read_edits(&edits).crop, None);
    editor.reset_document();
    let mut editor = opened(&path);
    assert_eq!(editor.recipe.plate, Some(plate));
    // Another program writes the plate's file: nothing at all is written, and
    // the recovery record has the whole edit.
    let recovered = root.path().join("recovered");
    editor.recovery_root = Some(recovered.clone());
    let theirs = serde_json::to_vec(&PlateFile::new(Plate::whole())).unwrap();
    std::fs::write(plate_path(&edits), &theirs).unwrap();
    let before = std::fs::read(&edits).unwrap();
    editor
        .apply_develop(&DevelopIntent::Adjust(AdjustmentField::Exposure, 0.25), 2.0)
        .unwrap();
    editor.commit_edit();
    let other = Plate { turns: 2, ..plate };
    editor.set_frame(Some(other)).unwrap();
    poll_until(&mut editor, |e| {
        e.error
            .as_deref()
            .is_some_and(|w| w.starts_with("Saving edits"))
    });
    assert_eq!(std::fs::read(plate_path(&edits)).unwrap(), theirs);
    assert_eq!(std::fs::read(&edits).unwrap(), before);
    let record = std::fs::read_dir(&recovered)
        .unwrap()
        .map(|e| e.unwrap().path())
        .find(|p| p.extension().is_some_and(|x| x == "json"))
        .expect("a recovery record");
    assert_eq!(load_plate(&record).unwrap(), Some(other));
}

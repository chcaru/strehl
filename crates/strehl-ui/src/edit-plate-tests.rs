use super::*;
use crate::edit_workspace::recipe_path;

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

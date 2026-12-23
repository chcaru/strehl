use super::*;

const PHOTO: [u32; 2] = [600, 400];

fn close(a: [f64; 2], b: [f64; 2]) -> bool {
    (a[0] - b[0]).abs() < 1e-4 && (a[1] - b[1]).abs() < 1e-4
}

#[test]
fn a_typed_angle_becomes_quarter_turns_and_a_small_angle() {
    for (deg, turns, angle) in [
        (0.0, 0, 0.0),
        (90.0, 1, 0.0),
        (-90.0, 3, 0.0),
        (180.0, 2, 0.0),
        (30.0, 0, -30.0),
        (-61.7, 3, -28.3),
        (118.3, 1, -28.3),
        (359.3, 0, 0.7),
        (725.0, 0, -5.0),
    ] {
        let mut plate = Plate::whole();
        plate.set_picture_turn(deg);
        assert_eq!((plate.turns, plate.angle_deg), (turns, angle), "{deg}");
        let back = (plate.picture_turn_deg() - deg).rem_euclid(360.0);
        assert!(back.min(360.0 - back) < 1e-3, "{deg} reads back {back}");
    }
}

#[test]
fn a_quarter_turn_keeps_the_picture_and_swaps_its_sides() {
    let plate = Plate::from_view(PHOTO, [300.0, 200.0], [400.0, 600.0], 90.0);
    assert_eq!(plate.output_size(600, 400), [400, 600]);
    assert!(plate.inside(600, 400));
    assert!(plate.to_crop(600, 400).is_none(), "a crop holds no turn");
    // Clockwise: the photograph's left edge is on top, its bottom at left.
    let [top_left, top_right, ..] = plate.corners_px(600, 400);
    assert!(close(top_left, [0.0, 400.0]) && close(top_right, [0.0, 0.0]));
}

#[test]
fn directions_go_to_the_photograph_and_back() {
    for turns in 0..4 {
        let plate = Plate {
            angle_deg: 12.5,
            turns,
            ..Plate::whole()
        };
        let d = [3.0, -7.0];
        assert!(close(plate.from_photo(plate.to_photo(d)), d));
    }
}

#[test]
fn a_frame_a_crop_can_express_is_saved_as_that_crop() {
    let mut recipe = DevelopmentRecipe::default();
    let crop = Crop {
        min: [0.013_721_3, 0.25],
        max: [0.7, 0.913_4],
        angle_deg: 0.0,
    };
    recipe.set_frame(Some(Plate::from_crop(&crop)), 600, 400);
    assert_eq!((recipe.crop, recipe.plate), (Some(crop), None));
    let json = serde_json::to_string(&recipe).unwrap();
    // Past the edge: a plate, and nothing of it in the recipe's own file.
    let mut plate = Plate::from_crop(&crop);
    plate.max[0] = 1.2;
    recipe.set_frame(Some(plate), 600, 400);
    assert_eq!((recipe.crop, recipe.plate), (None, Some(plate)));
    assert_eq!(recipe.frame(), Some(plate));
    let without = serde_json::to_string(&DevelopmentRecipe::default()).unwrap();
    assert_eq!(serde_json::to_string(&recipe).unwrap(), without);
    assert_ne!(json, without);
    recipe.set_frame(Some(Plate::whole()), 600, 400);
    assert_eq!(recipe, DevelopmentRecipe::default());
}

/// The everyday straighten: the file's angle is the frame's, so a picture
/// turned clockwise is saved with a negative one, as every build before wrote
/// and reads it.
#[test]
fn a_straightened_frame_is_saved_with_the_angle_an_older_build_reads() {
    for (turn, saved) in [(7.3, -7.3), (-12.6, 12.6)] {
        let mut recipe = DevelopmentRecipe::default();
        let plate = Plate::from_view([600, 400], [300.0, 200.0], [300.0, 200.0], turn);
        recipe.set_frame(Some(plate), 600, 400);
        assert_eq!(recipe.plate, None);
        let crop = recipe.crop.expect("it fits a crop");
        assert_eq!(crop.angle_deg, saved);
        // And it opens as the same picture.
        assert!((recipe.frame().unwrap().picture_turn_deg() - turn).abs() < 1e-5);
        let again = recipe.clone();
        recipe.set_frame(recipe.frame(), 600, 400);
        assert_eq!(recipe, again);
    }
}

#[test]
fn a_frame_is_bounded_and_must_show_the_photograph() {
    let at = |centre, size| Plate::from_view(PHOTO, centre, size, 0.0).check(600, 400);
    assert!(at([300.0, 200.0], [1200.0, 800.0]).is_ok());
    assert!(at([300.0, 200.0], [1300.0, 800.0]).is_err(), "over 4 times");
    assert!(at([900.0, 200.0], [500.0, 400.0]).is_err(), "beside it");
    assert!(at([840.0, 200.0], [500.0, 400.0]).is_ok());
    // A turned frame that only its bounding box would call an overlap.
    let corner = Plate::from_view(PHOTO, [-120.0, -120.0], [400.0, 60.0], 45.0);
    assert!(corner.check(600, 400).is_err());
}

#[test]
fn a_plate_is_sized_by_the_tighter_direction() {
    // The trial's three plates (qf-plates, geom.json).
    let shape = Some([2, 3]);
    let sized = |a, b| plate_size([a, b], 0.84, shape);
    assert_eq!(sized(5679.6, 5895.3), [6762.0, 10143.0]);
    assert_eq!(sized(3929.0, 9200.1), [7302.0, 10953.0]);
    assert_eq!(sized(5895.7, 8371.0), [7020.0, 10530.0]);
    assert_eq!(plate_size([84.0, 42.0], 0.84, None), [100.0, 50.0]);
    assert_eq!(lowest_terms([9504, 6336]), [3, 2]);
}

#[test]
fn a_plate_reads_back_exactly_and_keeps_a_later_builds_fields() {
    let plate = Plate::from_view([9504, 6336], [4616.123, 3220.507], [6762.0, 10143.0], -0.7);
    let mut text = serde_json::to_string(&PlateFile::new(plate)).unwrap();
    let file: PlateFile = serde_json::from_str(&text).unwrap();
    assert_eq!(file.plate, Some(plate));
    text.insert_str(1, "\"later\":[1,2],");
    let file: PlateFile = serde_json::from_str(&text).unwrap();
    file.validate().unwrap();
    assert!(
        serde_json::to_string(&file)
            .unwrap()
            .contains("\"later\":[1,2]")
    );
    let newer = PlateFile { format: 2, ..file };
    assert!(newer.validate().is_err());
}

#[test]
fn the_file_lies_beside_the_edits_and_out_of_the_way_of_json_scans() {
    let at = |p: &str| plate_path(std::path::Path::new(p));
    assert_eq!(
        at("a/b.strehl-edits.json"),
        std::path::Path::new("a/b.strehl-plate.json")
    );
    assert_eq!(at("a/v1.json"), std::path::Path::new("a/v1.plate"));
}

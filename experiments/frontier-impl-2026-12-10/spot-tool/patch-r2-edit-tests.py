"""Round 2: the save tests follow the dots into their own file; a test for the write of 0."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


patch('crates/strehl-edit/src/ground-spots-tests.rs', [
('''    assert!(both.uses_finishing());
''', '''    // The dots alone do not make the recipe one an older build refuses.
    assert_eq!(both.uses_finishing(), recipe.uses_finishing());
'''),
('''    // Saved and read back unchanged; an empty list is not written at all.
    let json = serde_json::to_string(&both).unwrap();
    assert!(json.contains("\\"ground_spots\\""));
    let back: DevelopmentRecipe = serde_json::from_str(&json).unwrap();
    assert_eq!(back, both);
    assert!(
        !serde_json::to_string(&recipe)
            .unwrap()
            .contains("ground_spots")
    );''', '''    // The recipe is written without the dots, byte for byte as without them;
    // the dots go to their own file and come back from it.
    let json = serde_json::to_vec_pretty(&both).unwrap();
    assert_eq!(json, serde_json::to_vec_pretty(&recipe).unwrap());
    let file = GroundSpotsFile::new(both.ground_spots.clone());
    let back: GroundSpotsFile =
        serde_json::from_slice(&serde_json::to_vec_pretty(&file).unwrap()).unwrap();
    back.validate().unwrap();
    assert_eq!(back.ground_spots, both.ground_spots);
    // A later field in the dots' file is ignored; a later format is refused.
    let mut later = serde_json::to_value(&file).unwrap();
    later["colour"] = serde_json::json!("later");
    let read: GroundSpotsFile = serde_json::from_value(later.clone()).unwrap();
    assert_eq!(read, file);
    later["format"] = serde_json::json!(2);
    let newer: GroundSpotsFile = serde_json::from_value(later).unwrap();
    assert!(newer.validate().is_err());
    // A recipe saved by the lane's first build, dots inline, still reads.
    let mut inline = serde_json::to_value(&recipe).unwrap();
    inline["ground_spots"] = serde_json::to_value(&both.ground_spots).unwrap();
    let legacy: DevelopmentRecipe = serde_json::from_value(inline).unwrap();
    assert_eq!(legacy, both);
    // Where the file lies beside each kind of recipe file.
    let p = |s: &str| ground_spots_path(std::path::Path::new(s));
    assert_eq!(
        p("C:/run/result.strehl-edits.json"),
        std::path::Path::new("C:/run/result.strehl-ground-spots.json")
    );
    assert_eq!(
        p("C:/history/0123abcd.json"),
        std::path::Path::new("C:/history/0123abcd.ground-spots")
    );'''),
])

add = '''
#[test]
fn a_dot_the_key_still_keeps_is_written_black() {
    // Control for the write of 0 over `lit`: a hand-made spot over pixels the
    // key keeps whatever their own light (the subject's disc), so leaving
    // their light out of the key alone would not black them. Its edge, also
    // inside the subject, is left to the key and keeps its pixels.
    let recipe = keyed();
    let image = scene(Plant {
        dust: false,
        noisy: true,
    });
    let spot = GroundSpot {
        frame: [W, H],
        origin: [495, 145],
        lit: (0..6).map(|row| [row, 0, 6]).collect(),
        edge: (6..8).map(|row| [row, 0, 6]).collect(),
        enabled: true,
    };
    spot.validate().unwrap();
    let rect = [480, 130, 520, 170];
    let before = stage(&image, &recipe, rect);
    let after = stage(&image, &with(&recipe, std::slice::from_ref(&spot)), rect);
    for y in 145..153 {
        for x in 495..501 {
            assert!(at(&before, rect, x, y)[1] > 0.0, "control: kept before at ({x}, {y})");
            if y < 151 {
                assert_eq!(at(&after, rect, x, y), [0.0; 3], "lit ({x}, {y}) is black");
            } else {
                assert_eq!(at(&after, rect, x, y), at(&before, rect, x, y), "edge ({x}, {y})");
            }
        }
    }
}
'''
p = 'crates/strehl-edit/src/ground-spots-tests.rs'
s = open(p, encoding='utf-8').read().rstrip('\n') + '\n' + add
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok')

"""Round 3 (2026-12-13 night): failing tests first: an unread dots file is never deleted or replaced."""


def append(p, text):
    s = open(p, encoding='utf-8').read().rstrip('\n') + '\n' + text
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


append('crates/strehl-ui/src/edit-development-tests.rs', '''
/// Lane spot-tool, round 3: a dots file this build cannot read (damaged, or a
/// later build's format) stays on disk as it was, whatever is saved.
#[test]
fn an_unread_ground_spots_file_is_never_deleted_or_replaced() {
    let root = tempfile::tempdir().unwrap();
    let edits = recipe_path(&root.path().join("result.tiff"));
    let spots_file = strehl_edit::ground_spots_path(&edits);
    let spot = strehl_edit::GroundSpot {
        frame: [64, 48],
        origin: [10, 12],
        lit: vec![[0, 1, 3]],
        edge: Vec::new(),
        enabled: true,
    };
    let newer = serde_json::to_vec(&serde_json::json!({
        "format": 2,
        "ground_spots": [],
        "later": true
    }))
    .unwrap();
    for unread in [b"{".to_vec(), newer] {
        std::fs::write(&spots_file, &unread).unwrap();
        assert!(load_ground_spots(&edits).is_err(), "control: it cannot be read");
        let mut recipe = DevelopmentRecipe::default();
        recipe.global.exposure = 0.5;
        // An edit without dots saves the edits and keeps the file.
        save_recipe(&edits, &recipe).unwrap();
        assert_eq!(std::fs::read(&spots_file).unwrap(), unread);
        assert_eq!(
            std::fs::read(&edits).unwrap(),
            serde_json::to_vec_pretty(&recipe).unwrap()
        );
        // Dots are never written over it: the save is refused, nothing changes.
        recipe.ground_spots = vec![spot.clone()];
        assert!(save_recipe(&edits, &recipe).is_err());
        assert_eq!(std::fs::read(&spots_file).unwrap(), unread);
    }
}
''')

append('crates/strehl-ui/src/develop-station-tests.rs', '''
#[test]
fn with_an_unread_dots_file_a_click_clears_nothing_and_says_why() {
    let mut editor = dusty_editor();
    editor.spots_unread = true;
    let before = editor.recipe.clone();
    let revision = editor.revision;
    ground_click(&mut editor, 300.0, 100.0);
    editor
        .apply_develop(&DevelopIntent::RestoreAllGround, 1.0)
        .unwrap();
    assert_eq!(editor.recipe, before);
    assert_eq!(editor.revision, revision);
    assert_eq!(
        editor.spot_status.as_deref(),
        Some(crate::edit_workspace::UNREAD_SPOTS_STATUS)
    );
}
''')
print('ok')

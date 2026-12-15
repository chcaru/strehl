"""Round 4 (2026-12-14): failing tests first, written against main's interfaces, for the review's three
open defects: (1) the queue file drops a queued request's dots; (2) orphan dots return on a photograph whose
edits file was deleted; (3) a dots file unread at opening is deleted by a save once it becomes readable."""


def append(p, text):
    s = open(p, encoding='utf-8').read().rstrip('\n') + '\n' + text
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


append('crates/strehl-ui/src/activity-queue-tests.rs', '''
/// Lane spot-tool, round 4: a queued request's cleared dust dots survive the
/// activity file (the recipe there never holds them).
#[test]
fn a_queued_requests_dust_dots_survive_a_restart() {
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("activities.json");
    let spot = strehl_edit::GroundSpot {
        frame: [64, 48],
        origin: [10, 12],
        lit: vec![[0, 1, 3], [1, 0, 4]],
        edge: vec![[2, 1, 3]],
        enabled: true,
    };
    let mut with_dots = request("captures/dusty");
    with_dots.recipe.as_mut().unwrap().ground_spots = vec![spot.clone()];
    let mut queue = StackQueue::default();
    queue
        .enqueue(entry(7, "Stack · dusty", 9, None), &request("captures/plain"), run("captures/plain"), 1)
        .unwrap();
    queue
        .enqueue(entry(8, "Stack · dusty", 9, None), &with_dots, run("captures/dusty"), 2)
        .unwrap();
    save(&path, &queue, &VecDeque::new()).unwrap();
    let (loaded, _, error) = load(&path);
    assert!(error.is_none(), "{error:?}");
    let spots: Vec<Vec<strehl_edit::GroundSpot>> = loaded
        .items()
        .map(|item| item.request.recipe.as_ref().unwrap().ground_spots.clone())
        .collect();
    assert_eq!(spots, vec![Vec::new(), vec![spot]]);
}
''')

append('crates/strehl-ui/src/edit-workspace-review-tests.rs', '''
/// Lane spot-tool, round 4: one readable dots file, its bytes.
fn dots_file_bytes() -> Vec<u8> {
    ground_spots_bytes(&[strehl_edit::GroundSpot {
        frame: [64, 48],
        origin: [10, 12],
        lit: vec![[0, 1, 3]],
        edge: Vec::new(),
        enabled: true,
    }])
    .unwrap()
}

#[test]
fn a_dots_file_unread_at_opening_is_not_deleted_when_it_becomes_readable() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &velvet(4e-4)).unwrap();
    let mut edited = DevelopmentRecipe::default();
    edited.global.exposure = 0.5;
    save_recipe(&recipe_path(&path), &edited).unwrap();
    let dots = strehl_edit::ground_spots_path(&recipe_path(&path));
    std::fs::write(&dots, b"{").unwrap();
    let mut editor = EditorState::default();
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    assert!(editor.recipe.ground_spots.is_empty());
    // Another build rewrites the file while the photograph is open.
    let readable = dots_file_bytes();
    std::fs::write(&dots, &readable).unwrap();
    editor
        .apply_develop(
            &crate::develop_station::DevelopIntent::Adjust(
                crate::develop_station::AdjustmentField::Exposure,
                1.0,
            ),
            1.0,
        )
        .unwrap();
    editor.flush().unwrap();
    assert_eq!(editor.recipe.global.exposure, 1.0);
    assert_eq!(std::fs::read(&dots).unwrap(), readable, "never deleted unread");
}

#[test]
fn dots_whose_edits_file_was_deleted_are_kept_and_not_applied() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &velvet(4e-4)).unwrap();
    let dots = strehl_edit::ground_spots_path(&recipe_path(&path));
    let bytes = dots_file_bytes();
    std::fs::write(&dots, &bytes).unwrap();
    let mut editor = EditorState::default();
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    assert!(
        editor.recipe.ground_spots.is_empty(),
        "dots without their edits are not applied to the baked recipe"
    );
    assert!(!editor.warnings.is_empty(), "the warning says they are there");
    editor
        .apply_develop(
            &crate::develop_station::DevelopIntent::Adjust(
                crate::develop_station::AdjustmentField::Exposure,
                1.0,
            ),
            1.0,
        )
        .unwrap();
    editor.flush().unwrap();
    assert!(recipe_path(&path).exists(), "the edit is saved");
    assert_eq!(std::fs::read(&dots).unwrap(), bytes, "the owner's file is kept");
}
''')
print('ok')

"""Round 5 (2026-12-14): failing tests first.

1. A queued Start carries the edits an idle Start carries, read when its run begins.
2. The same across a restart, from the photograph's saved edits and dots.
3. A queue save without dots never removes a queue dots file it did not read.
4. Dots made on a picture of another size are held.
5. A successful save clears the error line a refused save left.
"""


def append(p, text):
    s = open(p, encoding='utf-8').read().rstrip('\n') + '\n' + text
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


append('crates/strehl-ui/src/app-activities-tests.rs', '''
/// Lane spot-tool, round 5: the queue fixture with a photograph open in the
/// editor as the stack's result, edited: a crop, a heal, a look and a dot.
fn edited_queue_fixture() -> (StrehlApp, jobs::tests::TestDirectory, PathBuf) {
    let (mut app, files) = queue_fixture();
    let photo = files.path().join("result.tiff");
    let image = std::sync::Arc::new(strehl_edit::LinearImage {
        width: 64,
        height: 48,
        pixels: vec![0.2; 64 * 48 * 3],
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    });
    let mut recipe = strehl_edit::DevelopmentRecipe::default();
    recipe.crop = Some(strehl_edit::Crop {
        min: [0.1, 0.1],
        max: [0.9, 0.8],
        angle_deg: 0.0,
    });
    recipe
        .heals
        .push(crate::develop_station::auto_heal([0.5, 0.5], [0.02, 0.03]));
    recipe.global.contrast = 20.0;
    recipe.global.vibrance = 50.0;
    recipe.ground_spots = vec![strehl_edit::GroundSpot {
        frame: [64, 48],
        origin: [10, 12],
        lit: vec![[0, 1, 3], [1, 0, 4]],
        edge: vec![[2, 1, 3]],
        enabled: true,
    }];
    app.editor.loaded = Some(crate::edit_workspace::LoadedPhoto {
        coverage: None,
        preview: std::sync::Arc::new(image.preview(16)),
        image,
        recipe: recipe.clone(),
        source: photo.clone(),
        warnings: vec![],
        spots: Default::default(),
    });
    app.editor.path = Some(photo.clone());
    app.editor.recipe = recipe;
    app.result = Some(photo.clone());
    (app, files, photo)
}

fn rendering_recipe(app: &StrehlApp) -> Option<strehl_edit::DevelopmentRecipe> {
    app.activity_hub.rendering.as_ref().and_then(|r| r.recipe.clone())
}

#[test]
fn a_queued_start_carries_the_edits_an_idle_start_carries_read_when_it_begins() {
    let (mut app, _files, _photo) = edited_queue_fixture();
    // Idle: the open photograph's edits go with the render.
    app.start_render();
    assert!(app.job.is_some());
    let idle = rendering_recipe(&app).expect("an idle Start carries the edits");
    assert_eq!(idle, app.editor.recipe);
    assert_eq!(idle.ground_spots.len(), 1);
    // Busy: a changed Start waits in the queue.
    app.controls.exposure = Some(1.25);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 1, "{}", app.status);
    let queued = app.activity_hub.queue.items().next().unwrap().id;
    // An edit made while it waits goes with it: read when the run begins.
    app.editor.recipe.global.exposure = 0.5;
    app.editor.recipe.ground_spots[0].origin = [20, 20];
    let expected = app.editor.recipe.clone();
    poll_until(&mut app, |app| {
        app.activity_hub.running_queue == Some(queued)
    });
    assert_eq!(rendering_recipe(&app), Some(expected));
}

#[test]
fn a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots() {
    let (mut app, files, photo) = edited_queue_fixture();
    app.start_render();
    app.controls.exposure = Some(1.25);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 1, "{}", app.status);
    let path = files.path().join("activities.json");
    crate::activity_queue::save(
        &path,
        &app.activity_hub.queue,
        app.activity_hub.activities.history(),
    )
    .unwrap();
    // The photograph's edits, as saved beside it (with one more edit).
    let mut saved = app.editor.recipe.clone();
    saved.global.exposure = 0.75;
    std::fs::write(
        crate::edit_workspace::recipe_path(&photo),
        serde_json::to_vec_pretty(&saved).unwrap(),
    )
    .unwrap();
    std::fs::write(
        strehl_edit::ground_spots_path(&crate::edit_workspace::recipe_path(&photo)),
        crate::edit_workspace::ground_spots_bytes(&saved.ground_spots).unwrap(),
    )
    .unwrap();
    // A restart: the queue comes back paused; the editor holds nothing.
    app.catalog.path = Some(files.path().join("projects.json"));
    let restored = ActivityHub::load(&mut app.catalog, &LaunchOptions::default());
    assert_eq!(restored.queue.len(), 1);
    let queued = restored.queue.items().next().unwrap().id;
    poll_until(&mut app, |app| app.job.is_none());
    app.activity_hub = restored;
    app.activity_hub.queue.paused = false;
    app.editor = Default::default();
    poll_until(&mut app, |app| {
        app.activity_hub.running_queue == Some(queued)
    });
    assert_eq!(rendering_recipe(&app), Some(saved));
}
''')

append('crates/strehl-ui/src/activity-queue-tests.rs', '''
/// Lane spot-tool, round 5: a queue without dots never removes a queue dots
/// file this session did not read (another build's, or a damaged one).
#[test]
fn a_queue_save_without_dots_keeps_a_queue_dots_file_it_did_not_read() {
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("activities.json");
    let dots = strehl_edit::ground_spots_path(&path);
    for foreign in [b"{".to_vec(), br#"{"format":2,"items":[]}"#.to_vec()] {
        std::fs::write(&dots, &foreign).unwrap();
        save(&path, &queue_of(1), &VecDeque::new()).unwrap();
        assert_eq!(std::fs::read(&dots).unwrap(), foreign);
    }
}
''')

append('crates/strehl-ui/src/edit-workspace-review-tests.rs', '''
#[test]
fn dots_made_on_a_picture_of_another_size_are_kept_and_not_applied() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &velvet(4e-4)).unwrap();
    let mut edited = DevelopmentRecipe::default();
    edited.global.exposure = 0.5;
    save_recipe(&recipe_path(&path), &edited).unwrap();
    let dots = strehl_edit::ground_spots_path(&recipe_path(&path));
    // Made on a 64 x 48 picture; this one is 512 x 384.
    let bytes = dots_file_bytes();
    std::fs::write(&dots, &bytes).unwrap();
    let mut editor = EditorState::default();
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    assert!(editor.recipe.ground_spots.is_empty(), "not applied");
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
    assert_eq!(std::fs::read(&dots).unwrap(), bytes, "the owner's file is kept");
}

#[test]
fn a_successful_save_clears_the_error_a_refused_one_left() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &velvet(4e-4)).unwrap();
    let mut editor = EditorState::default();
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    editor.error = Some("Saving edits: refused".into());
    editor
        .apply_develop(
            &crate::develop_station::DevelopIntent::Adjust(
                crate::develop_station::AdjustmentField::Exposure,
                1.0,
            ),
            1.0,
        )
        .unwrap();
    editor.changed = Some(Instant::now() - Duration::from_secs(1));
    poll_until(&mut editor, |state| {
        state.saving.is_none() && state.saved_revision == Some(state.revision)
    });
    assert_eq!(editor.error, None);
}
''')
print('ok')

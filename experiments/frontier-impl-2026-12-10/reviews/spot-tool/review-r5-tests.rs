// Review of lane spot-tool, round 5: neighbours of the queued-Start fix the lane did not test.
// Not part of the product. To run, append this file to crates/strehl-ui/src/app-activities-tests.rs
// (it uses that module's fixtures), run `cargo test --locked -p strehl-ui review_r5`, then restore the
// file with `git checkout`.

fn review_r5_save(photo: &Path, recipe: &strehl_edit::DevelopmentRecipe) {
    let edits = crate::edit_workspace::recipe_path(photo);
    std::fs::write(&edits, serde_json::to_vec_pretty(recipe).unwrap()).unwrap();
    std::fs::write(
        strehl_edit::ground_spots_path(&edits),
        crate::edit_workspace::ground_spots_bytes(&recipe.ground_spots).unwrap(),
    )
    .unwrap();
}

/// Another photograph is open when the queued run begins: the queued run takes
/// the photograph it was queued for (as saved), never the open one's edits.
#[test]
fn review_r5_another_photograph_open_at_the_run_never_lends_its_edits() {
    let (mut app, files) = queue_fixture();
    let p = files.path().join("result.tiff");
    let q = files.path().join("other").join("result.tiff");
    std::fs::create_dir_all(q.parent().unwrap()).unwrap();
    app.start_render();
    let mut saved = open_edited_photo(&mut app, &p);
    app.controls.exposure = Some(1.25);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 1, "{}", app.status);
    let queued = app.activity_hub.queue.items().next().unwrap().id;
    // The owner closes P (its edits saved, one more made) and opens Q.
    saved.global.exposure = 0.6;
    review_r5_save(&p, &saved);
    open_edited_photo(&mut app, &q);
    app.editor.recipe.global.contrast = 77.0;
    app.editor.recipe.ground_spots[0].origin = [30, 30];
    let q_edits = app.editor.recipe.clone();
    poll_until(&mut app, |app| app.activity_hub.running_queue == Some(queued));
    let got = rendering_recipe(&app);
    assert_ne!(got.as_ref(), Some(&q_edits), "Q's edits must not go with P's queued run");
    assert_eq!(got, Some(saved), "P's saved edits and dots");
}

/// The edits file is deleted while the Start waits and nothing is open: the
/// copy frozen at the queueing stands in; the dots file beside P is untouched.
#[test]
fn review_r5_edits_deleted_while_waiting_take_the_frozen_copy_and_touch_nothing() {
    let (mut app, files) = queue_fixture();
    let p = files.path().join("result.tiff");
    app.start_render();
    let frozen = open_edited_photo(&mut app, &p);
    app.controls.exposure = Some(1.25);
    app.start_render();
    let queued = app.activity_hub.queue.items().next().unwrap().id;
    review_r5_save(&p, &frozen);
    let dots = strehl_edit::ground_spots_path(&crate::edit_workspace::recipe_path(&p));
    let dots_bytes = std::fs::read(&dots).unwrap();
    std::fs::remove_file(crate::edit_workspace::recipe_path(&p)).unwrap();
    app.editor = Default::default();
    poll_until(&mut app, |app| app.activity_hub.running_queue == Some(queued));
    assert_eq!(rendering_recipe(&app), Some(frozen));
    assert_eq!(std::fs::read(&dots).unwrap(), dots_bytes, "the dots file is untouched");
}

/// The dots file is unreadable when the run begins and nothing is open: the
/// run carries the saved edits without dots, and the file is left as it was.
#[test]
fn review_r5_an_unreadable_dots_file_is_left_out_and_left_alone() {
    let (mut app, files) = queue_fixture();
    let p = files.path().join("result.tiff");
    app.start_render();
    let mut saved = open_edited_photo(&mut app, &p);
    app.controls.exposure = Some(1.25);
    app.start_render();
    let queued = app.activity_hub.queue.items().next().unwrap().id;
    review_r5_save(&p, &saved);
    let dots = strehl_edit::ground_spots_path(&crate::edit_workspace::recipe_path(&p));
    std::fs::write(&dots, b"{\"format\":2").unwrap();
    app.editor = Default::default();
    poll_until(&mut app, |app| app.activity_hub.running_queue == Some(queued));
    saved.ground_spots.clear();
    assert_eq!(rendering_recipe(&app), Some(saved));
    assert_eq!(std::fs::read(&dots).unwrap(), b"{\"format\":2");
}

/// Two queued Starts of the same photograph: each run takes the photograph's
/// edits as they are when it begins (the second from the file the first
/// launch saved).
#[test]
fn review_r5_two_queued_starts_of_one_photograph_each_read_its_edits() {
    let (mut app, files) = queue_fixture();
    let p = files.path().join("result.tiff");
    app.start_render();
    open_edited_photo(&mut app, &p);
    app.controls.exposure = Some(1.25);
    app.start_render();
    app.controls.exposure = Some(1.5);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 2, "{}", app.status);
    let ids: Vec<u64> = app.activity_hub.queue.items().map(|i| i.id).collect();
    app.editor.recipe.global.exposure = 0.3;
    let first = app.editor.recipe.clone();
    poll_until(&mut app, |app| app.activity_hub.running_queue == Some(ids[0]));
    assert_eq!(rendering_recipe(&app), Some(first.clone()));
    // The first run's launch resets the editor (saving the photograph's edits),
    // so the second run reads them from beside the photograph.
    assert!(app.editor.loaded.is_none(), "the launch reset the editor");
    poll_until(&mut app, |app| app.activity_hub.running_queue == Some(ids[1]));
    assert_eq!(rendering_recipe(&app), Some(first));
}

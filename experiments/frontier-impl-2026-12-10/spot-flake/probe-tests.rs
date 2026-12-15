// Lane spot-flake: the probe tests used for the record. Not compiled; they were appended for the
// runs to crates/strehl-ui/src/app-activities-tests.rs (probe_spot_flake, beside the restart test)
// and crates/strehl-ui/src/activity-queue-tests.rs (probe_attach_photo), then removed.

// ---- app-activities-tests.rs

/// Lane spot-flake PROBE (not for commit): the restart test's steps in a
/// loop, with what each run did at the failing instant.
#[test]
#[ignore = "probe"]
fn probe_spot_flake() {
    let env = |k: &str, d: u64| {
        std::env::var(k)
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(d)
    };
    let delay_ms = env("PROBE_DELAY_MS", 0);
    let runs = env("PROBE_RUNS", 50);
    let mut failed = 0;
    let mut tally = std::collections::BTreeMap::<String, usize>::new();
    for run in 0..runs {
        let (mut app, files) = queue_fixture();
        let photo = files.path().join("result.tiff");
        app.start_render();
        let edits = open_edited_photo(&mut app, &photo);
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
        let mut saved = edits;
        saved.global.exposure = 0.75;
        if std::env::var_os("PROBE_DOTS_DIFFER").is_some() {
            saved.ground_spots[0].origin = [20, 20];
        }
        let edits_file = crate::edit_workspace::recipe_path(&photo);
        std::fs::write(&edits_file, serde_json::to_vec_pretty(&saved).unwrap()).unwrap();
        if std::env::var_os("PROBE_FIXED").is_some() {
            app.activity_hub.queue.paused = true;
        }
        let dots_file = strehl_edit::ground_spots_path(&edits_file);
        let dots_bytes = crate::edit_workspace::ground_spots_bytes(&saved.ground_spots).unwrap();
        std::fs::write(&dots_file, &dots_bytes).unwrap();
        app.catalog.path = Some(files.path().join("projects.json"));
        let restored = ActivityHub::load(&mut app.catalog, &LaunchOptions::default());
        let queued = restored.queue.items().next().unwrap().id;
        std::thread::sleep(Duration::from_millis(delay_ms));
        // The test's `poll_until(job.is_none())`, frame by frame.
        let ctx = egui::Context::default();
        let deadline = Instant::now() + Duration::from_secs(10);
        let mut frames = 0;
        let mut first_end_frame = None;
        let mut old_queue_started = false;
        let mut old_recipe_exposure = None;
        while app.job.is_some() {
            assert!(Instant::now() < deadline, "timed out: {}", app.status);
            let history = app.activity_hub.activities.history().len();
            let _ = ctx.run(egui::RawInput::default(), |ctx| app.poll(ctx));
            frames += 1;
            if first_end_frame.is_none() && app.activity_hub.activities.history().len() > history {
                first_end_frame = Some(frames);
            }
            if app.activity_hub.running_queue.is_some() && !old_queue_started {
                old_queue_started = true;
                old_recipe_exposure = rendering_recipe(&app).map(|r| r.global.exposure);
            }
            std::thread::sleep(Duration::from_millis(5));
        }
        let editor_error = app.editor.error.clone();
        let disk: strehl_edit::DevelopmentRecipe =
            serde_json::from_slice(&std::fs::read(&edits_file).unwrap()).unwrap();
        let dots_same = std::fs::read(&dots_file).ok().as_deref() == Some(&dots_bytes[..]);
        app.activity_hub = restored;
        app.activity_hub.queue.paused = false;
        app.editor = Default::default();
        poll_until(&mut app, |app| {
            app.activity_hub.running_queue == Some(queued)
        });
        let render = rendering_recipe(&app);
        let ok = render.as_ref() == Some(&saved);
        if !ok {
            failed += 1;
        }
        let key = format!(
            "end_frame={first_end_frame:?} old_queue_started={old_queue_started} \
             old_recipe_exposure={old_recipe_exposure:?} editor_error={:?} disk_exposure_after={} dots_file_same={dots_same} \
             render_exposure={:?} render_dots_same={:?} pass={ok}",
            editor_error.map(|e| e.chars().take(60).collect::<String>()),
            disk.global.exposure,
            render.as_ref().map(|r| r.global.exposure),
            render.as_ref().map(|r| r.ground_spots == saved.ground_spots),
        );
        println!("run {run}: frames {frames} {key}");
        *tally.entry(key).or_default() += 1;
    }
    println!("PROBE delay_ms={delay_ms} runs={runs} failed={failed}");
    for (key, count) in &tally {
        println!("PROBE {count:4} x {key}");
    }
}

// ---- activity-queue-tests.rs

/// Lane spot-flake PROBE (not for commit): give the first queued stack of a
/// real library's `activities.json` (PROBE_ACT) a photograph (PROBE_PHOTO)
/// and a frozen recipe (PROBE_RECIPE, a recipe JSON file), as a queued Start
/// made with the photograph open would carry, and save it with this build.
#[test]
#[ignore = "probe"]
fn probe_attach_photo() {
    let path = PathBuf::from(std::env::var("PROBE_ACT").unwrap());
    let photo = PathBuf::from(std::env::var("PROBE_PHOTO").unwrap());
    let recipe: strehl_edit::DevelopmentRecipe = serde_json::from_slice(
        &std::fs::read(std::env::var("PROBE_RECIPE").unwrap()).unwrap(),
    )
    .unwrap();
    let (mut queue, history, error) = load(&path);
    assert!(error.is_none(), "{error:?}");
    let item = queue.items.front_mut().expect("a queued stack");
    item.photo = Some(photo);
    item.request.recipe = Some(recipe);
    let id = item.id;
    save(&path, &queue, &history).unwrap();
    let (again, _, _) = load(&path);
    let item = again.items().find(|i| i.id == id).unwrap();
    println!(
        "PROBE attached: id {id} photo {:?} recipe exposure {:?} dots {:?} paused {}",
        item.photo,
        item.request.recipe.as_ref().map(|r| r.global.exposure),
        item.request.recipe.as_ref().map(|r| r.ground_spots.len()),
        again.paused
    );
}

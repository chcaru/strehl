//! The window's activity adapters, on an in-memory app.
use super::*;
use crate::activity::ActivityState;

fn app() -> StrehlApp {
    let mut app = StrehlApp::from_launch(4096, LaunchOptions::default());
    app.catalog = Default::default(); // In-memory catalog; never the real one.
    app
}
fn report(app: &StrehlApp) -> Activities {
    let mut activities = Activities::default();
    activities.begin();
    app.report_activities(&mut activities, None);
    activities.end(Instant::now(), 1);
    activities
}

#[test]
fn an_idle_window_reports_nothing() {
    assert!(report(&app()).statuses().is_empty());
}

#[test]
fn imports_and_bundle_copies_report_while_their_workers_run() {
    let mut app = app();
    let (release, wait) = mpsc::channel::<()>();
    app.session_import = Some((
        4,
        None,
        jobs::spawn_task("import-test", move |_| {
            let _ = wait.recv();
            anyhow::bail!("released")
        }),
    ));
    let (bundle_release, bundle_wait) = mpsc::channel::<()>();
    app.view_bundle_export = Some(jobs::spawn_reporting_task("bundle-test", move |_| {
        let _ = bundle_wait.recv();
        anyhow::bail!("released")
    }));
    let activities = report(&app);
    let kinds: Vec<ActivityKind> = activities.statuses().iter().map(|s| s.kind).collect();
    assert_eq!(kinds, [ActivityKind::ViewBundle, ActivityKind::Import]);
    assert!(
        activities
            .statuses()
            .iter()
            .all(|s| s.lane == Lane::Background && s.cancel == CancelMode::Cooperative)
    );
    app.activity_hub.activities = activities;
    let value = StrehlApp::activities_value(&app.activity_hub);
    assert_eq!(value["queue_paused"], false);
    assert_eq!(value["current"][1]["kind"], "import");
    assert_eq!(value["current"][1]["state"], "running");
    let _ = (release.send(()), bundle_release.send(()));
}

#[test]
fn a_finished_render_leaves_a_history_note_with_its_next_step() {
    let done = StrehlApp::render_outcome_note(
        Some(3),
        "Stack · Weevil",
        &jobs::RenderOutcome::Completed {
            directory: PathBuf::from("run"),
            output: PathBuf::from("run/photograph.tiff"),
            log: PathBuf::from("run/render.log"),
        },
        Some(Duration::from_secs(157)),
        10,
    );
    assert_eq!(done.outcome, "done");
    assert_eq!(
        done.action,
        Some(ActionId::Reveal {
            path: PathBuf::from("run/photograph.tiff")
        })
    );
    assert_eq!(done.took_seconds, Some(157.0));
    let failed = StrehlApp::render_outcome_note(
        Some(3),
        "Stack · Weevil",
        &jobs::RenderOutcome::Failed {
            directory: None,
            message: "Out of memory".into(),
        },
        None,
        11,
    );
    assert_eq!(
        (failed.outcome.as_str(), failed.action),
        ("needs_you", Some(ActionId::Retry { stack: 3 }))
    );
    let cancelled = StrehlApp::render_outcome_note(
        None,
        "Stack",
        &jobs::RenderOutcome::Cancelled {
            directory: PathBuf::from("run"),
        },
        None,
        12,
    );
    assert_eq!(cancelled.outcome, "stopped");
}

/// An app with a three-photo stack and an engine that cannot start: every
/// render ends at once with Failed, which is all the queue needs to move.
fn queue_fixture() -> (StrehlApp, jobs::tests::TestDirectory) {
    let files = jobs::tests::TestDirectory::new("p5-stack-queue");
    let source = files.path().join("camera-bracket");
    std::fs::create_dir(&source).unwrap();
    let frames = (0..3)
        .map(|index| {
            let path = source.join(format!("photo-{index:02}.arw"));
            std::fs::write(&path, [index as u8; 42]).unwrap();
            jobs::FrameFile { path, bytes: 42 }
        })
        .collect();
    let engine = files.path().join("deliberately-invalid.exe");
    std::fs::write(&engine, b"This is not an executable").unwrap();
    let mut app = app();
    app.stack = Some(StackScan {
        directory: source,
        frames,
        total_bytes: 126,
    });
    app.engine = Some(engine);
    app.output = files.path().join("results");
    app.controls.exposure = Some(0.75);
    app.ensure_project_stack();
    app.catalog
        .node_mut(app.active_stack.unwrap())
        .unwrap()
        .name = "Petal study".into();
    // Whatever is in front of this machine, Quiet never holds a test.
    app.shell.prefs.quiet = false;
    (app, files)
}
/// Poll frames until `done`, at most five seconds.
fn poll_until(app: &mut StrehlApp, mut done: impl FnMut(&StrehlApp) -> bool) {
    let ctx = egui::Context::default();
    let deadline = Instant::now() + Duration::from_secs(60);
    while !done(app) {
        assert!(Instant::now() < deadline, "timed out: {}", app.status);
        let _ = ctx.run(egui::RawInput::default(), |ctx| app.poll(ctx));
        std::thread::sleep(Duration::from_millis(5));
    }
}

#[test]
fn start_while_a_stack_renders_queues_a_variant_once_and_it_starts_after() {
    let (mut app, _files) = queue_fixture();
    app.start_render();
    assert!(app.job.is_some() && app.activity_hub.queue.is_empty());
    // A repeated Start is not a second copy of the running render.
    app.start_render();
    assert!(app.activity_hub.queue.is_empty());
    assert_eq!(
        app.status,
        "This stack is already rendering with these settings"
    );
    // A changed recipe queues once.
    app.controls.exposure = Some(1.25);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 1, "{}", app.status);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 1, "queued once");
    assert_eq!(
        app.status,
        "This stack already waits in the queue with these settings"
    );
    let queued = app.activity_hub.queue.items().next().unwrap().id;
    // The first render ends; the queue starts the variant with its recipe.
    poll_until(&mut app, |app| {
        app.activity_hub.running_queue == Some(queued)
    });
    assert!(app.activity_hub.queue.is_empty());
    assert!(app.job.is_some(), "the queued render runs");
    assert_eq!(app.controls.exposure, Some(1.25));
    let first = &app.activity_hub.activities.history()[0];
    assert_eq!(
        (first.title.as_str(), first.outcome.as_str()),
        ("Stack · Petal study", "needs_you")
    );
    // It ends too, and the queue is idle.
    poll_until(&mut app, |app| {
        app.job.is_none() && app.activity_hub.running_queue.is_none()
    });
    assert_eq!(app.activity_hub.activities.history().len(), 2);
    assert!(app.activity_hub.queue.running().is_none());
}

#[test]
fn queued_stacks_wait_for_the_workspace_and_quiet_and_show_in_the_tray_list() {
    let (mut app, _files) = queue_fixture();
    let stack = app.active_stack.unwrap();
    let id = app.queue_stack(stack).unwrap();
    // A file dialog in front: the stack waits and says why.
    let (_sender, receiver) = mpsc::channel();
    app.dialog = Some(receiver);
    let ctx = egui::Context::default();
    let _ = ctx.run(egui::RawInput::default(), |ctx| app.activities_frame(ctx));
    assert!(app.job.is_none());
    let waiting: Vec<_> = app.activity_hub.activities.waiting().collect();
    assert_eq!(waiting.len(), 1);
    assert_eq!(waiting[0].queued, Some(id));
    assert!(
        matches!(&waiting[0].state, ActivityState::Waiting { for_what, .. } if for_what == "the file dialog to close")
    );
    // Removed from the tray, it is gone.
    let status_id = waiting[0].id;
    app.activity_action(crate::activity_tray::TrayAction::Cancel(status_id));
    assert!(app.activity_hub.queue.is_empty());
    // The Quiet switch is the Preferences one.
    app.activity_action(crate::activity_tray::TrayAction::SetQuiet(true));
    assert!(app.shell.prefs.quiet && app.shell.prefs_dirty);
}

#[test]
fn a_restored_queue_waits_paused_and_offscreen_pictures_never_read_it() {
    let (mut app, files) = queue_fixture();
    let stack = app.active_stack.unwrap();
    app.queue_stack(stack).unwrap();
    let path = files.path().join("activities.json");
    crate::activity_queue::save(
        &path,
        &app.activity_hub.queue,
        app.activity_hub.activities.history(),
    )
    .unwrap();
    app.catalog.path = Some(files.path().join("projects.json"));
    let restored = ActivityHub::load(&mut app.catalog, &LaunchOptions::default());
    assert_eq!(restored.queue.len(), 1);
    assert!(restored.queue.paused, "heavy work never starts by itself");
    app.activity_hub = restored;
    let ctx = egui::Context::default();
    let _ = ctx.run(egui::RawInput::default(), |ctx| app.activities_frame(ctx));
    assert!(app.job.is_none());
    let waiting = app.activity_hub.activities.waiting().next().unwrap();
    assert!(
        matches!(&waiting.state, ActivityState::Waiting { for_what, .. } if for_what == "you to resume the queue")
    );
    assert_eq!(
        StrehlApp::activities_value(&app.activity_hub)["queue_paused"],
        true
    );
    let offscreen = LaunchOptions {
        offscreen: true,
        ..LaunchOptions::default()
    };
    assert!(
        ActivityHub::load(&mut app.catalog, &offscreen)
            .queue
            .is_empty()
    );
}

#[test]
fn stop_in_the_tray_reaches_each_owner_and_never_stops_a_capture_unasked() {
    let mut app = app();
    let mut activities = Activities::default();
    activities.begin();
    let capture = ActivityStatus::new(ActivityKind::Capture, "sequence:4", "Capture", Lane::Camera)
        .with_cancel(CancelMode::Cooperative);
    let compaction = ActivityStatus::running(ActivityKind::CompactApply, "Compacting", Lane::Heavy);
    let (capture_id, compaction_id) = (capture.id, compaction.id);
    activities.report(capture);
    activities.report(compaction);
    activities.end(Instant::now(), 1);
    app.activity_hub.activities = activities;
    app.activity_action(crate::activity_tray::TrayAction::Cancel(compaction_id));
    assert_eq!(app.capture.confirm, None);
    app.activity_action(crate::activity_tray::TrayAction::Cancel(capture_id));
    assert_eq!(
        app.capture.confirm,
        Some(crate::capture_workspace::Confirm::Stop),
        "the capture asks first, on its own screen"
    );
    assert_eq!(
        app.shell.navigator.station(),
        super::super::studio_route::Station::Capture
    );
}

/// Release benchmark (`cargo test --release -- --ignored benchmark_activities`):
/// the per-frame activities pass with a paused two-stack queue and a full
/// history, and the open tray painted and tessellated under a pointer sweep.
#[test]
#[ignore = "explicit release benchmark of the activities frame and the open tray"]
fn benchmark_activities_frame_and_tray_pointer_sweep() {
    let (mut app, _files) = queue_fixture();
    for index in 0..250 {
        app.activity_hub.activities.record(HistoryEntry {
            kind: ActivityKind::Export,
            title: format!("Export · {index}"),
            stack: None,
            outcome: "done".into(),
            summary: "weevil-web.jpg".into(),
            finished: crate::workspace_history::timestamp(),
            took_seconds: Some(3.0),
            action: None,
            log: None,
        });
    }
    let stack = app.active_stack.unwrap();
    app.activity_hub.queue.paused = true;
    app.queue_stack(stack).unwrap();
    app.controls.exposure = Some(1.5);
    app.save_active_draft();
    app.queue_stack(stack).unwrap();
    for index in 0..8 {
        app.shell.notices.push(
            crate::notices::Severity::Done,
            crate::notices::Source::Export,
            format!("Exported {index}"),
            None,
        );
    }
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    for _ in 0..20 {
        app.activities_frame(&ctx);
    }
    let mut frame_us = Vec::new();
    for _ in 0..6 {
        let start = Instant::now();
        for _ in 0..2000 {
            app.activities_frame(&ctx);
        }
        frame_us.push(start.elapsed().as_secs_f64() * 1e6 / 2000.0);
    }
    assert_eq!(app.activity_hub.activities.waiting().count(), 2);
    let mut tray_ms = Vec::new();
    let mut time = 0.0;
    for sweep in 0..6 {
        let start = Instant::now();
        for step in 0..80 {
            time += 1.0 / 120.0;
            let phase = if sweep % 2 == 0 { step } else { 79 - step } as f32 / 79.0;
            let at = egui::pos2(40.0 + phase * 380.0, 20.0 + phase * 600.0);
            let hub = &app.activity_hub;
            let notices = &mut app.shell.notices;
            let output = ctx.run(
                egui::RawInput {
                    screen_rect: Some(egui::Rect::from_min_size(
                        egui::Pos2::ZERO,
                        egui::vec2(1680.0, 1050.0),
                    )),
                    time: Some(time),
                    events: vec![egui::Event::PointerMoved(at)],
                    ..Default::default()
                },
                |ctx| {
                    egui::CentralPanel::default().show(ctx, |ui| {
                        crate::activity_tray::tray(
                            ui,
                            crate::activity_tray::TrayInputs {
                                activities: &hub.activities,
                                notices,
                                status: "Ready",
                                quiet: true,
                                quiet_holds: false,
                                now: Instant::now(),
                                unix: crate::workspace_history::timestamp(),
                            },
                        );
                    });
                },
            );
            let primitives = ctx.tessellate(output.shapes, output.pixels_per_point);
            std::hint::black_box(primitives);
        }
        tray_ms.push(start.elapsed().as_secs_f64() * 1000.0 / 80.0);
    }
    eprintln!(
        "activities frame: {:.2?} us/frame; open tray paint+tessellate: {:.3?} ms/frame",
        frame_us, tray_ms
    );
}

#[test]
fn a_capture_finishing_while_a_stack_renders_waits_in_the_queue() {
    let (mut app, files) = queue_fixture();
    // Keep it waiting so the test reads the queue, not the next render.
    app.activity_hub.queue.paused = true;
    app.controls.exposure = Some(0.4);
    let folder = files.path().join("bee-7").join("112MSDCF");
    std::fs::create_dir_all(&folder).unwrap();
    for index in 0..4 {
        std::fs::write(folder.join(format!("DSC{index:05}.ARW")), [index as u8; 64]).unwrap();
    }
    let stacks_before = app
        .catalog
        .nodes
        .iter()
        .filter(|n| n.kind == crate::workspace_history::NodeKind::Stack)
        .count();
    app.queue_finished_capture(folder.clone());
    assert_eq!(
        app.capture.follow_note.as_deref(),
        Some("112MSDCF is checked; it is stacked when the queue reaches it.")
    );
    let mut activities = Activities::default();
    activities.begin();
    app.report_activities(&mut activities, None);
    assert!(
        activities
            .statuses()
            .iter()
            .any(|s| s.title == "Reading 112MSDCF to queue it"),
        "the read shows in the tray while it runs"
    );
    let ctx = egui::Context::default();
    let deadline = Instant::now() + Duration::from_secs(60);
    while app.activity_hub.queue.is_empty() {
        assert!(Instant::now() < deadline, "{:?}", app.capture.follow_note);
        let _ = ctx.run(egui::RawInput::default(), |ctx| app.activities_frame(ctx));
        std::thread::sleep(Duration::from_millis(5));
    }
    let stack = app.activity_hub.queue.stacks().next().unwrap();
    let node = app.catalog.node(stack).unwrap();
    let draft = node.stack.as_ref().unwrap();
    assert_eq!(
        std::fs::canonicalize(&draft.source).unwrap(),
        std::fs::canonicalize(&folder).unwrap()
    );
    assert_eq!(draft.sources.len(), 4);
    assert_eq!(
        draft.exposure,
        Some(0.4),
        "the recipe the follow would have used"
    );
    assert_eq!(
        app.catalog
            .nodes
            .iter()
            .filter(|n| n.kind == crate::workspace_history::NodeKind::Stack)
            .count(),
        stacks_before + 1
    );
    assert_eq!(
        app.capture.follow_note.as_deref(),
        Some("112MSDCF waits in the stack queue.")
    );
}

/// Lane spot-tool, round 5: an edited photograph (a crop, a heal, a look
/// and a dot) open in the editor as the open stack's result, as after the
/// owner opens it to develop.
fn open_edited_photo(app: &mut StrehlApp, photo: &Path) -> strehl_edit::DevelopmentRecipe {
    let image = std::sync::Arc::new(strehl_edit::LinearImage {
        width: 64,
        height: 48,
        pixels: vec![0.2; 64 * 48 * 3],
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    });
    let mut recipe = strehl_edit::DevelopmentRecipe {
        crop: Some(strehl_edit::Crop {
            min: [0.1, 0.1],
            max: [0.9, 0.8],
            angle_deg: 0.0,
        }),
        ..Default::default()
    };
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
        source: photo.to_path_buf(),
        warnings: vec![],
        spots: Default::default(),
        relief: Default::default(),
        plate: Default::default(),
        key_areas: Default::default(),
    });
    app.editor.path = Some(photo.to_path_buf());
    app.editor.recipe = recipe.clone();
    app.result = Some(photo.to_path_buf());
    recipe
}

fn rendering_recipe(app: &StrehlApp) -> Option<strehl_edit::DevelopmentRecipe> {
    app.activity_hub
        .rendering
        .as_ref()
        .and_then(|r| r.recipe.clone())
}

#[test]
fn a_queued_start_carries_the_edits_an_idle_start_carries_read_when_it_begins() {
    let (mut app, files) = queue_fixture();
    let photo = files.path().join("result.tiff");
    // Idle: the open photograph's edits go with the render.
    let edits = open_edited_photo(&mut app, &photo);
    app.start_render();
    assert!(app.job.is_some());
    assert_eq!(rendering_recipe(&app), Some(edits), "the idle Start");
    // Busy: the owner opens the photograph again and presses Start with a
    // changed exposure; it waits in the queue.
    open_edited_photo(&mut app, &photo);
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
    // Without an open photograph both carry nothing, as before.
    let (mut plain, _plain_files) = queue_fixture();
    plain.start_render();
    assert_eq!(rendering_recipe(&plain), None);
    plain.controls.exposure = Some(1.25);
    plain.start_render();
    let queued = plain.activity_hub.queue.items().next().unwrap().id;
    poll_until(&mut plain, |app| {
        app.activity_hub.running_queue == Some(queued)
    });
    assert_eq!(rendering_recipe(&plain), None);
}

#[test]
fn a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots() {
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
    // This session ends here. A desktop that has quit starts nothing more, so
    // its queue is held while its render is let finish. Left free, it started
    // its own copy of the Start, from this test's open editor, whenever the
    // render's end fell in the first frame, and that editor's older edits went
    // over the file written below (lane spot-flake).
    app.activity_hub.queue.paused = true;
    // The photograph's edits as saved beside it later, one more edit made.
    let mut saved = edits;
    saved.global.exposure = 0.75;
    let edits_file = crate::edit_workspace::recipe_path(&photo);
    let edits_bytes = serde_json::to_vec_pretty(&saved).unwrap();
    std::fs::write(&edits_file, &edits_bytes).unwrap();
    let dots_file = strehl_edit::ground_spots_path(&edits_file);
    let dots_bytes = crate::edit_workspace::ground_spots_bytes(&saved.ground_spots).unwrap();
    std::fs::write(&dots_file, &dots_bytes).unwrap();
    // A restart: the queue comes back paused; the editor holds nothing.
    app.catalog.path = Some(files.path().join("projects.json"));
    let restored = ActivityHub::load(&mut app.catalog, &LaunchOptions::default());
    assert_eq!(restored.queue.len(), 1);
    let queued = restored.queue.items().next().unwrap().id;
    poll_until(&mut app, |app| app.job.is_none());
    assert_eq!(
        app.activity_hub.queue.len(),
        1,
        "the ended session started nothing"
    );
    app.activity_hub = restored;
    app.activity_hub.queue.paused = false;
    app.editor = Default::default();
    poll_until(&mut app, |app| {
        app.activity_hub.running_queue == Some(queued)
    });
    assert_eq!(rendering_recipe(&app), Some(saved));
    // The run read the photograph's saved edits and dots and left them as they were.
    assert_eq!(std::fs::read(&edits_file).unwrap(), edits_bytes);
    assert_eq!(std::fs::read(&dots_file).unwrap(), dots_bytes);
}

/// Lane qf-settings-stop: a photograph's settings file that cannot be read is
/// never taken as none. Queueing says why; a Start queued before goes with the
/// settings frozen then, and says so; without any it does not start.
#[test]
fn a_queued_start_never_takes_unreadable_settings_as_none() {
    let (mut app, files) = queue_fixture();
    let stack = app.active_stack.unwrap();
    let photo = files.path().join("result.tiff");
    // Settings are "none" only beside a photograph that is there.
    std::fs::write(&photo, b"a photograph").unwrap();
    let file = crate::edit_workspace::recipe_path(&photo);
    std::fs::write(&file, b"{\"version\":2}").unwrap();
    let error = app
        .queue_stack_with(stack, Some(photo.clone()))
        .unwrap_err()
        .to_string();
    assert!(error.contains("a newer Strehl wrote it"), "{error}");
    assert!(app.activity_hub.queue.is_empty());
    for frozen in [true, false] {
        std::fs::remove_file(&file).unwrap();
        if frozen {
            std::fs::write(&file, b"{\"version\":1}").unwrap();
        }
        app.activity_hub.queue.paused = true;
        app.controls.exposure = Some(if frozen { 1.5 } else { 1.75 });
        app.save_active_draft();
        let queued = app.queue_stack_with(stack, Some(photo.clone())).unwrap();
        std::fs::write(&file, b"{\"version\":2}").unwrap();
        app.edit_pane.develop.notice = None;
        app.activity_hub.queue.paused = false;
        let history = app.activity_hub.activities.history().len();
        poll_until(&mut app, |app| {
            app.activity_hub.running_queue == Some(queued)
                || app.activity_hub.activities.history().len() > history
        });
        let notice = app.edit_pane.develop.notice.clone().unwrap_or_default();
        if frozen {
            assert_eq!(rendering_recipe(&app), Some(Default::default()));
            assert!(
                notice.contains("settings of when it was queued"),
                "{notice}"
            );
            poll_until(&mut app, |app| {
                app.job.is_none() && app.activity_hub.running_queue.is_none()
            });
        } else {
            assert!(app.job.is_none(), "it started without the settings");
            let note = app.activity_hub.activities.history().front().unwrap();
            assert_eq!(note.outcome, "needs_you");
            assert!(note.summary.contains("a newer Strehl wrote it"));
        }
        assert_eq!(std::fs::read(&file).unwrap(), b"{\"version\":2}");
    }
}

/// Hunt log Q62: a re-stack queued without the photograph open (the
/// library's Re-stack, Retry, the control interface's `queue_stack`) carries
/// the edits saved beside the stack's newest saved photograph, as an idle
/// Start with that photograph open does; a stack with no saved photograph
/// queues with none.
#[test]
fn a_queued_restack_carries_the_saved_photographs_recipe() {
    let (mut app, files) = queue_fixture();
    let stack = app.active_stack.unwrap();
    // No saved render yet: nothing to carry.
    app.activity_hub.queue.paused = true;
    let bare = app.queue_stack(stack).unwrap();
    let item = app
        .activity_hub
        .queue
        .items()
        .find(|i| i.id == bare)
        .unwrap();
    assert!(item.photo.is_none() && item.request.recipe.is_none());
    app.activity_hub.queue = Default::default();
    app.activity_hub.queue.paused = true;
    // A saved render with edits beside its photograph, not open.
    let directory = files.path().join("results").join("run-1");
    std::fs::create_dir_all(&directory).unwrap();
    let photo = directory.join("photograph.tiff");
    std::fs::write(&photo, b"a photograph").unwrap();
    let recipe = open_edited_photo(&mut app, &photo);
    std::fs::write(
        crate::edit_workspace::recipe_path(&photo),
        serde_json::to_vec(&recipe).unwrap(),
    )
    .unwrap();
    app.editor = Default::default();
    app.result = None;
    let draft = app.catalog.node(stack).unwrap().stack.clone().unwrap();
    let run = crate::workspace_history::Run {
        directory: directory.clone(),
        source: draft.source.clone(),
        output: photo.clone(),
        log: directory.join("render.log"),
        label: "run-1".into(),
        created: crate::workspace_history::timestamp(),
        status: "Saved".into(),
        frames: draft.sources.len(),
        sources: draft.sources.clone(),
        settings: draft.settings.clone(),
        exposure: draft.exposure,
        gate: draft.gate,
        workers: draft.workers,
        pinned: false,
        imported: None,
    };
    app.catalog.add_revision(stack, run).unwrap();
    let queued = app.queue_stack(stack).unwrap();
    let item = app
        .activity_hub
        .queue
        .items()
        .find(|i| i.id == queued)
        .unwrap();
    assert_eq!(item.photo.as_deref(), Some(photo.as_path()));
    let carried = item.request.recipe.as_ref().expect("the saved edits");
    assert_eq!(carried.crop, recipe.crop);
    assert_eq!(carried.heals.len(), 1);
    assert_eq!(carried.global.contrast, recipe.global.contrast);
}

/// Lane spot-tool, round 5, rule 56 demonstration (run by hand with
/// `SPOT_TOOL_DEMO_DIR` set to a scratch folder): a library with one stack
/// and a queued Start carrying an edited photograph's edits and dots.
#[test]
#[ignore = "writes a demonstration library to SPOT_TOOL_DEMO_DIR"]
fn demo_write_a_library_with_a_queued_start() {
    let root = PathBuf::from(std::env::var("SPOT_TOOL_DEMO_DIR").unwrap());
    let source = root.join("camera-bracket");
    std::fs::create_dir_all(&source).unwrap();
    let frames = (0..3)
        .map(|index| {
            let path = source.join(format!("photo-{index:02}.arw"));
            std::fs::write(&path, [index as u8; 42]).unwrap();
            jobs::FrameFile { path, bytes: 42 }
        })
        .collect();
    let engine = root.join("deliberately-invalid.exe");
    std::fs::write(&engine, b"This is not an executable").unwrap();
    let mut app = app();
    app.catalog.path = Some(root.join("projects.json"));
    app.stack = Some(StackScan {
        directory: source,
        frames,
        total_bytes: 126,
    });
    app.engine = Some(engine);
    app.output = root.join("results");
    app.shell.prefs.quiet = false;
    app.ensure_project_stack();
    app.persist_catalog();
    let photo = root.join("result.tiff");
    // A first render that ends (it fails here), so the history has an entry.
    app.start_render();
    poll_until(&mut app, |app| app.job.is_none());
    app.start_render();
    open_edited_photo(&mut app, &photo);
    app.controls.exposure = Some(1.25);
    app.start_render();
    // A second queued Start with no photograph open.
    app.editor = Default::default();
    app.controls.exposure = Some(1.5);
    app.start_render();
    assert_eq!(app.activity_hub.queue.len(), 2, "{}", app.status);
    crate::activity_queue::save(
        &root.join("activities.json"),
        &app.activity_hub.queue,
        app.activity_hub.activities.history(),
    )
    .unwrap();
    poll_until(&mut app, |app| app.job.is_none());
}

/// The library the demonstration wrote, read by this build: the queued
/// Start still names its photograph and carries its edits and dots.
#[test]
#[ignore = "reads the demonstration library in SPOT_TOOL_DEMO_DIR"]
fn demo_check_the_queued_start() {
    let root = PathBuf::from(std::env::var("SPOT_TOOL_DEMO_DIR").unwrap());
    let (queue, history, error) = crate::activity_queue::load(&root.join("activities.json"));
    assert!(error.is_none(), "{error:?}");
    println!("history {}", history.len());
    let items: Vec<_> = queue.items().collect();
    assert_eq!(items.len(), 2, "both queued Starts");
    let item = items
        .iter()
        .find(|i| i.id == 1)
        .expect("the edited queued Start");
    let other = items
        .iter()
        .find(|i| i.id == 2)
        .expect("the plain queued Start");
    println!("order {:?}", items.iter().map(|i| i.id).collect::<Vec<_>>());
    assert!(other.photo.is_none() && other.request.recipe.is_none());
    // With SPOT_TOOL_DEMO_UNREADABLE_RECIPE set the extras file holds a recipe
    // this build cannot read: the photograph stays, the recipe is left out.
    if std::env::var_os("SPOT_TOOL_DEMO_UNREADABLE_RECIPE").is_some() {
        println!(
            "queued {}: photo {:?}; recipe {:?}",
            item.id,
            item.photo,
            item.request.recipe.is_some()
        );
        assert!(item.request.recipe.is_none());
        assert_eq!(
            item.photo.as_ref().and_then(|p| p.file_name()),
            Some(std::ffi::OsStr::new("result.tiff"))
        );
        return;
    }
    let recipe = item.request.recipe.as_ref().expect("its edits");
    println!(
        "queued {}: photo {:?}; crop {:?}; heals {}; contrast {}; dots {}",
        item.id,
        item.photo,
        recipe.crop,
        recipe.heals.len(),
        recipe.global.contrast,
        recipe.ground_spots.len()
    );
    assert_eq!(
        item.photo.as_ref().and_then(|p| p.file_name()),
        Some(std::ffi::OsStr::new("result.tiff"))
    );
    assert!(recipe.crop.is_some() && recipe.heals.len() == 1 && recipe.ground_spots.len() == 1);
}

/// Lane spot-tool, round 6: the engine arguments of a render request.
fn engine_arguments(request: &RenderRequest) -> Vec<String> {
    jobs::render_command(
        request,
        &request.source,
        Path::new("out/result.partial.tiff"),
    )
    .unwrap()
    .get_args()
    .map(|v| v.to_string_lossy().into_owned())
    .collect()
}

#[test]
fn idle_and_queued_starts_with_edits_send_the_engine_what_a_start_without_a_photograph_sends() {
    let (mut app, files) = queue_fixture();
    let photo = files.path().join("result.tiff");
    // The reference: a Start with no photograph open, at the queued exposure.
    let (mut plain, _plain_files) = queue_fixture();
    plain.controls.exposure = Some(1.25);
    plain.start_render();
    let mut reference: RenderRequest = plain.activity_hub.rendering.clone().unwrap().into();
    // Idle, with the edited photograph open.
    open_edited_photo(&mut app, &photo);
    app.controls.exposure = Some(1.25);
    app.start_render();
    let idle: RenderRequest = app.activity_hub.rendering.clone().unwrap().into();
    assert!(idle.recipe.is_some(), "the edits travel with the run");
    reference.source = idle.source.clone();
    reference.output_parent = idle.output_parent.clone();
    reference.executable = idle.executable.clone();
    assert_eq!(engine_arguments(&idle), engine_arguments(&reference));
    // Queued, with the photograph open again and another exposure.
    open_edited_photo(&mut app, &photo);
    app.controls.exposure = Some(1.5);
    app.start_render();
    let queued = app.activity_hub.queue.items().next().unwrap().id;
    poll_until(&mut app, |app| {
        app.activity_hub.running_queue == Some(queued)
    });
    let run: RenderRequest = app.activity_hub.rendering.clone().unwrap().into();
    assert!(run.recipe.is_some());
    let mut reference = reference.clone();
    reference.exposure_ev = Some(1.5);
    assert_eq!(engine_arguments(&run), engine_arguments(&reference));
}

/// A queued Start whose photograph is not open carries its key areas from
/// their file; one whose region an older build replaced is left out, in words.
#[test]
fn a_queued_start_carries_the_key_areas_of_a_photograph_that_is_not_open() {
    use strehl_edit::{Backdrop, BackdropKey, KeyArea, KeyChoice, RegionShape};
    for replaced in [false, true] {
        let (mut app, files) = queue_fixture();
        let photo = files.path().join("result.tiff");
        app.start_render();
        let mut edits = open_edited_photo(&mut app, &photo);
        edits.ground_spots.clear();
        edits.backdrop = Some(Backdrop {
            threshold: 0.004,
            softness: 1.0,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        });
        edits.regions.push(strehl_edit::RegionAdjustment {
            id: "skin".into(),
            name: "Skin".into(),
            note: String::new(),
            shape: RegionShape::Rectangle {
                min: [0.3, 0.3],
                max: [0.7, 0.6],
            },
            feather: 0.4,
            enabled: true,
            adjustments: Default::default(),
            source_range: None,
        });
        app.controls.exposure = Some(1.25);
        app.start_render();
        let queued = app.activity_hub.queue.items().next().unwrap().id;
        app.editor = Default::default();
        app.result = None;
        // The photograph's files as they lie beside it, saved after.
        let areas = vec![KeyArea::new("skin", KeyChoice::Keep)];
        let file = crate::edit_workspace::recipe_path(&photo);
        edits.key_areas = areas.clone();
        crate::edit_workspace::key_areas::save_key_areas(&file, &edits).unwrap();
        edits.key_areas.clear();
        if replaced {
            edits.regions[0].shape = RegionShape::Ellipse {
                center: [0.2, 0.8],
                radius: [0.1, 0.1],
            };
        }
        std::fs::write(&file, serde_json::to_vec_pretty(&edits).unwrap()).unwrap();
        poll_until(&mut app, |app| {
            app.activity_hub.running_queue == Some(queued)
        });
        let sent = rendering_recipe(&app).expect("the saved edits");
        assert_eq!(sent.key_areas, if replaced { vec![] } else { areas });
        let said = app.edit_pane.develop.notice.as_deref().unwrap_or_default();
        assert_eq!(said.starts_with("Keep was taken off"), replaced, "{said}");
    }
}

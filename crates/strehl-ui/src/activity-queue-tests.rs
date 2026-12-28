//! The stack queue and the activity file.
use super::*;
use crate::workspace_history::StackDraft;

fn request(source: &str) -> RenderRequest {
    RenderRequest {
        history_of: None,
        cpu_fold: false,
        executable: PathBuf::from("strehl-cli.exe"),
        source: PathBuf::from(source),
        output_parent: PathBuf::from("out"),
        exposure_ev: Some(-0.5),
        pyramid_gate: None,
        worker_threads: Some(12),
        settings: RenderSettings::default(),
        retain_master: true,
        recipe: Some(strehl_edit::DevelopmentRecipe::default()),
    }
}
fn run(source: &str) -> Run {
    serde_json::from_value(serde_json::json!({
        "directory": "", "source": source, "output": "", "log": "",
        "label": "100MSDCF", "created": 5, "status": "Stacking", "frames": 299,
        "settings": RenderSettings::default(), "exposure": null, "gate": null, "workers": 12
    }))
    .unwrap()
}
fn entry(stack: NodeId, title: &str, planes: usize, estimate_seconds: Option<f64>) -> QueueEntry {
    QueueEntry {
        stack,
        title: title.into(),
        planes,
        estimate_seconds,
    }
}
fn queue_of(n: usize) -> StackQueue {
    let mut queue = StackQueue::default();
    for i in 0..n {
        queue
            .enqueue(
                entry(
                    i as u64 + 10,
                    &format!("Stack · subject {i}"),
                    299,
                    Some(25.0 * (i + 1) as f64),
                ),
                &request(&format!("captures/{i}")),
                run(&format!("captures/{i}")),
                1_000 + i as u64,
            )
            .unwrap();
    }
    queue
}

#[test]
fn a_frozen_request_round_trips_through_the_file_format() {
    let original = request("captures/weevil");
    let frozen = FrozenRequest::from(&original);
    let json = serde_json::to_string(&frozen).unwrap();
    let back: FrozenRequest = serde_json::from_str(&json).unwrap();
    assert_eq!(back, frozen);
    let restored = RenderRequest::from(back);
    assert_eq!(FrozenRequest::from(&restored), frozen);
    assert!(
        serde_json::from_str::<FrozenRequest>(
            &json.replace("\"retain_master\"", "\"x\":1,\"retain_master\"")
        )
        .is_err(),
        "unknown fields are refused, not dropped"
    );
}

#[test]
fn the_heavy_lane_starts_one_stack_at_a_time_in_order() {
    let mut queue = queue_of(3);
    let ids: Vec<u64> = queue.items().map(|i| i.id).collect();
    assert_eq!(ids.len(), 3);
    assert!(ids.windows(2).all(|w| w[0] < w[1]));
    let free = StartGate::default();
    assert!(
        queue
            .take_next(
                StartGate {
                    heavy_busy: true,
                    quiet: false,
                    workspace: None
                },
                1
            )
            .is_none(),
        "another heavy activity holds the lane"
    );
    assert!(
        queue
            .take_next(
                StartGate {
                    heavy_busy: false,
                    quiet: true,
                    workspace: None
                },
                1
            )
            .is_none(),
        "Quiet holds the lane"
    );
    let first = queue.take_next(free, 2).unwrap();
    assert_eq!(first.id, ids[0]);
    assert_eq!(queue.running().unwrap().id, ids[0]);
    assert!(queue.take_next(free, 3).is_none(), "serial: one at a time");
    queue.finish(ids[0]);
    assert!(queue.running().is_none());
    // Reorder and remove waiting stacks.
    assert!(queue.move_to(ids[2], 0));
    assert_eq!(queue.items().next().unwrap().id, ids[2]);
    assert!(queue.remove(ids[1]).is_some());
    assert!(queue.remove(ids[1]).is_none());
    assert_eq!(queue.take_next(free, 4).unwrap().id, ids[2]);
    assert!(queue.is_empty());
    let revision = queue.revision();
    queue.finish(999);
    assert_eq!(
        queue.revision(),
        revision,
        "finishing another id changes nothing"
    );
}

#[test]
fn waiting_stacks_say_what_they_wait_for() {
    let mut queue = queue_of(2);
    let mut activities = Activities::default();
    let report = |queue: &StackQueue, activities: &mut Activities, gate| {
        activities.begin();
        queue.report(
            activities,
            gate,
            Some("the full-screen program in front to close (Quiet)"),
        );
        activities.end(std::time::Instant::now(), 1);
        activities
            .waiting()
            .map(|s| match &s.state {
                ActivityState::Waiting { for_what, .. } => (s.queued.unwrap(), for_what.clone()),
                _ => unreachable!(),
            })
            .collect::<Vec<_>>()
    };
    let waiting = report(&queue, &mut activities, StartGate::default());
    assert_eq!(waiting[0].1, "its turn");
    assert_eq!(waiting[1].1, "the stack before it");
    let quiet = StartGate {
        heavy_busy: false,
        quiet: true,
        workspace: None,
    };
    assert_eq!(
        report(&queue, &mut activities, quiet)[0].1,
        "the full-screen program in front to close (Quiet)"
    );
    queue.paused = true;
    assert_eq!(
        report(&queue, &mut activities, quiet)[0].1,
        "you to resume the queue"
    );
    let status = activities.waiting().next().unwrap();
    assert_eq!((status.lane, status.total), (Lane::Heavy, Some(299)));
    assert_eq!(status.eta, Some(Duration::from_secs(25)));
    assert_eq!(status.phase, "299 planes · about 25 s");
    queue.resume();
    assert!(!queue.paused);
}

#[test]
fn queue_and_history_survive_a_restart_through_an_atomic_file() {
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("activities.json");
    let mut queue = queue_of(2);
    queue.take_next(StartGate::default(), 50);
    let mut activities = Activities::default();
    for n in 0..(MAX_HISTORY + 5) {
        activities.record(HistoryEntry {
            kind: ActivityKind::Export,
            title: format!("Export {n}"),
            stack: None,
            outcome: "done".into(),
            summary: "Exported".into(),
            finished: n as u64,
            took_seconds: Some(1.5),
            action: Some(ActionId::Reveal {
                path: PathBuf::from("a.png"),
            }),
            log: None,
        });
    }
    let mut store = ActivityStore::new(Some(path.clone()));
    store.save_if_changed(&queue, &activities);
    assert!(store.error.is_none(), "{:?}", store.error);
    let written = std::fs::metadata(&path).unwrap().modified().unwrap();
    store.save_if_changed(&queue, &activities);
    assert_eq!(
        std::fs::metadata(&path).unwrap().modified().unwrap(),
        written,
        "nothing changed, nothing written"
    );
    // The activity file and (its requests carry recipes) the extras file.
    assert_eq!(
        std::fs::read_dir(directory.path()).unwrap().count(),
        2,
        "no temporary left"
    );
    let (loaded, history, error) = load(&path);
    assert!(error.is_none());
    assert_eq!(loaded.len(), 1);
    assert_eq!(loaded.running().unwrap().title, "Stack · subject 0");
    assert_eq!(history.len(), MAX_HISTORY);
    assert_eq!(history[0].title, format!("Export {}", MAX_HISTORY + 4));
    // A later enqueue never reuses a stored id.
    let mut loaded = loaded;
    let stored = loaded.items().next().unwrap().id;
    let new = loaded
        .enqueue(entry(3, "x", 1, None), &request("c"), run("c"), 9)
        .unwrap();
    assert!(new > stored);
}

#[test]
fn an_unreadable_or_newer_file_starts_empty_and_is_left_as_it_was() {
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("activities.json");
    assert!(load(&path).2.is_none(), "no file is not an error");
    for bytes in [
        &b"{not json"[..],
        br#"{"format":9,"queue":[],"history":[]}"#,
    ] {
        std::fs::write(&path, bytes).unwrap();
        let (queue, history, error) = load(&path);
        assert!(queue.is_empty() && history.is_empty());
        assert!(error.unwrap().contains("could not be read"));
        assert_eq!(std::fs::read(&path).unwrap(), bytes);
    }
}

#[test]
fn reconciling_after_a_restart_records_the_interrupted_stack_and_pauses_the_rest() {
    let mut catalog = Catalog::default();
    let project = catalog.create_project("Bugs").unwrap();
    let subject = catalog.create_subject(project, "Weevil").unwrap();
    let draft = StackDraft::from_run(&run("captures/0"));
    let kept = catalog
        .create_stack(subject, "Dorsal", draft.clone())
        .unwrap();
    let mut queue = StackQueue::default();
    for (stack, title) in [
        (kept, "Stack · kept"),
        (kept, "Stack · running"),
        (9_999, "Stack · gone"),
    ] {
        queue
            .enqueue(entry(stack, title, 10, None), &request("c"), run("c"), 1)
            .unwrap();
    }
    queue.take_next(StartGate::default(), 2);
    let notes = queue.reconcile(&catalog, 100);
    assert_eq!(notes.len(), 2);
    assert_eq!(notes[0].title, "Stack · kept", "the one that was running");
    assert_eq!(notes[0].action, Some(ActionId::Retry { stack: kept }));
    assert!(notes[1].summary.contains("no longer in the library"));
    assert!(queue.running().is_none());
    assert_eq!(queue.len(), 1);
    assert!(
        queue.paused,
        "heavy work never starts by itself after a restart"
    );
    assert!(queue.take_next(StartGate::default(), 3).is_none());
    queue.resume();
    assert_eq!(
        queue.take_next(StartGate::default(), 4).unwrap().title,
        "Stack · running"
    );
}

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
    let plate = strehl_edit::Plate::from_view([600, 400], [300.0, 200.0], [500.0, 750.0], -61.7);
    with_dots.recipe.as_mut().unwrap().plate = Some(plate);
    let areas = vec![strehl_edit::KeyArea::new(
        "skin",
        strehl_edit::KeyChoice::Keep,
    )];
    with_dots.recipe.as_mut().unwrap().key_areas = areas.clone();
    let mut queue = StackQueue::default();
    queue
        .enqueue(
            entry(7, "Stack · dusty", 9, None),
            &request("captures/plain"),
            run("captures/plain"),
            1,
        )
        .unwrap();
    queue
        .enqueue(
            entry(8, "Stack · dusty", 9, None),
            &with_dots,
            run("captures/dusty"),
            2,
        )
        .unwrap();
    save(&path, &queue, &VecDeque::new()).unwrap();
    let (loaded, _, error) = load(&path);
    assert!(error.is_none(), "{error:?}");
    let spots: Vec<Vec<strehl_edit::GroundSpot>> = loaded
        .items()
        .map(|item| item.request.recipe.as_ref().unwrap().ground_spots.clone())
        .collect();
    assert_eq!(spots, vec![Vec::new(), vec![spot]]);
    // And its plate (lane qf-plate).
    let plates: Vec<_> = loaded
        .items()
        .map(|item| item.request.recipe.as_ref().unwrap().plate)
        .collect();
    assert_eq!(plates, [None, Some(plate)]);
    // And its key areas (lane qf-keyarea).
    let kept: Vec<_> = loaded
        .items()
        .map(|item| item.request.recipe.as_ref().unwrap().key_areas.clone())
        .collect();
    assert_eq!(kept, [vec![], areas]);
}

/// Lane spot-tool, round 5: a queue without dots never removes a queue dots
/// file this session did not read (another build's, or a damaged one).
#[test]
fn a_queue_save_without_dots_keeps_a_queue_dots_file_it_did_not_read() {
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("activities.json");
    let dots = strehl_edit::ground_spots_path(&path);
    for foreign in [b"{".to_vec(), br#"{"format":2,"items":[]}"#.to_vec()] {
        std::fs::write(&dots, &foreign).unwrap();
        // A queue with nothing for the extras file (no recipe, no photograph).
        let mut queue = StackQueue::default();
        let mut plain = request("captures/plain");
        plain.recipe = None;
        queue
            .enqueue(
                entry(7, "Stack · plain", 9, None),
                &plain,
                run("captures/plain"),
                1,
            )
            .unwrap();
        save(&path, &queue, &VecDeque::new()).unwrap();
        assert_eq!(std::fs::read(&dots).unwrap(), foreign);
    }
}

/// Lane spot-tool, round 6: the activity file (which older builds read, and
/// refuse whole on a field they do not know) never holds a recipe; the queued
/// run's recipe and photograph live in the extras file, which tolerates a
/// recipe this build cannot read.
#[test]
fn the_activity_file_holds_no_recipe_and_the_extras_file_tolerates_one_it_cannot_read() {
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("activities.json");
    let mut edited = request("captures/dusty");
    edited.recipe.as_mut().unwrap().global.contrast = 20.0;
    let mut queue = StackQueue::default();
    let id = queue
        .enqueue(
            entry(8, "Stack · dusty", 9, None),
            &edited,
            run("captures/dusty"),
            2,
        )
        .unwrap();
    queue.set_photo(id, PathBuf::from("C:/photos/result.tiff"));
    save(&path, &queue, &VecDeque::new()).unwrap();
    let stored: serde_json::Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    assert!(
        stored["queue"][0]["request"]["recipe"].is_null(),
        "no recipe in the activity file: {}",
        stored["queue"][0]["request"]
    );
    let (loaded, _, error) = load(&path);
    assert!(error.is_none());
    let item = loaded.items().next().unwrap();
    assert_eq!(item.photo, Some(PathBuf::from("C:/photos/result.tiff")));
    assert_eq!(item.request.recipe, edited.recipe);
    // A later build's recipe, with a field this one does not know: the queue,
    // the photograph and the history are kept; the recipe is read again from
    // the photograph when the run begins.
    let extras = strehl_edit::ground_spots_path(&path);
    let mut value: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&extras).unwrap()).unwrap();
    value["items"][0]["recipe"]["later_field"] = serde_json::json!(1);
    std::fs::write(&extras, serde_json::to_vec(&value).unwrap()).unwrap();
    let (loaded, _, error) = load(&path);
    assert!(error.is_none());
    let item = loaded.items().next().unwrap();
    assert_eq!(item.photo, Some(PathBuf::from("C:/photos/result.tiff")));
    assert_eq!(item.request.recipe, None);
}

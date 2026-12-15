"""Round 6 (2026-12-14): failing tests first.

1. The engine gets `--region-recipe` only for an enabled source-range region (jobs.rs).
2. Idle and queued Starts with a crop, heal, look and dots send the engine what a Start with no
   photograph open sends.
3. The activity file holds no recipe; the queued run's recipe and photograph live in the extras file,
   which tolerates a recipe this build cannot read.
4. Held dots (orphan, another size) can be moved aside under a dated name; never deleted.
"""


def append(p, text):
    s = open(p, encoding='utf-8').read().rstrip('\n') + '\n' + text
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


# The existing jobs test asserted the defect (any recipe sends the argument): it now uses a recipe with an
# enabled source-range region, the only one that needs it.
patch('crates/strehl-ui/src/jobs.rs', [
('''        request.retain_master = true;
        request.recipe = Some(strehl_edit::DevelopmentRecipe::default());
        let partial = Path::new("output with spaces/result.partial.tiff");''',
 '''        request.retain_master = true;
        request.recipe = Some(source_range_recipe(true));
        let partial = Path::new("output with spaces/result.partial.tiff");'''),
('''    #[test]
    fn editing_master_and_recipe_are_explicit_arguments_in_the_reserved_run() {''',
 '''/// A recipe with one region that rebuilds planes 3 to 9, enabled or not.
    fn source_range_recipe(enabled: bool) -> strehl_edit::DevelopmentRecipe {
        strehl_edit::DevelopmentRecipe {
            regions: vec![strehl_edit::RegionAdjustment {
                id: "repair-1".into(),
                name: "Depth repair 1".into(),
                note: String::new(),
                shape: strehl_edit::RegionShape::Ellipse {
                    center: [0.5, 0.5],
                    radius: [0.1, 0.1],
                },
                feather: 0.4,
                enabled,
                adjustments: Default::default(),
                source_range: Some(strehl_edit::SourceRange { first: 3, last: 9 }),
            }],
            ..Default::default()
        }
    }

    /// A photograph's development: a crop, a heal, a look, the ground key and
    /// a dust dot, and no source-range region.
    fn development_recipe() -> strehl_edit::DevelopmentRecipe {
        let mut recipe = strehl_edit::DevelopmentRecipe {
            crop: Some(strehl_edit::Crop {
                min: [0.1, 0.1],
                max: [0.9, 0.8],
                angle_deg: 0.0,
            }),
            backdrop: Some(strehl_edit::Backdrop {
                threshold: 1e-4,
                softness: 1.0,
                key: strehl_edit::BackdropKey::Ground,
                enabled: true,
                pedestal: 1e-4,
            }),
            ..Default::default()
        };
        recipe
            .heals
            .push(crate::develop_station::auto_heal([0.5, 0.5], [0.02, 0.03]));
        recipe.global.contrast = 20.0;
        recipe.ground_spots = vec![strehl_edit::GroundSpot {
            frame: [64, 48],
            origin: [10, 12],
            lit: vec![[0, 1, 3]],
            edge: Vec::new(),
            enabled: true,
        }];
        recipe
    }

    fn arguments(request: &RenderRequest, sending: RegionRecipeSending) -> Vec<String> {
        let partial = Path::new("out/result.partial.tiff");
        render_command_with(request, &request.source, partial, sending)
            .unwrap()
            .get_args()
            .map(|v| v.to_string_lossy().into_owned())
            .collect()
    }

    #[test]
    fn the_engine_gets_the_recipe_only_for_a_source_range_repair() {
        let mut plain = request(PathBuf::from("captures/stack"), PathBuf::from("outputs"));
        plain.retain_master = true;
        let none = arguments(&plain, RegionRecipeSending::Repairs);
        assert!(!none.iter().any(|a| a == "--region-recipe"));
        // A development (crop, heal, look, key, dots): the engine sees what
        // it sees with no photograph open.
        let mut developed = plain.clone();
        developed.recipe = Some(development_recipe());
        assert_eq!(arguments(&developed, RegionRecipeSending::Repairs), none);
        // A disabled repair region: the same.
        let mut disabled = plain.clone();
        disabled.recipe = Some(source_range_recipe(false));
        assert_eq!(arguments(&disabled, RegionRecipeSending::Repairs), none);
        // An enabled repair region: the engine needs the recipe.
        let mut repair = plain.clone();
        repair.recipe = Some(source_range_recipe(true));
        assert!(arguments(&repair, RegionRecipeSending::Repairs)
            .iter()
            .any(|a| a == "--region-recipe"));
        // The off value restores the old sending of any recipe.
        assert!(arguments(&developed, RegionRecipeSending::Always)
            .iter()
            .any(|a| a == "--region-recipe"));
        assert_eq!(RegionRecipeSending::from_env_value(None), RegionRecipeSending::Repairs);
        assert_eq!(
            RegionRecipeSending::from_env_value(Some("always")),
            RegionRecipeSending::Always
        );
    }

    #[test]
    fn editing_master_and_recipe_are_explicit_arguments_in_the_reserved_run() {'''),
])

append('crates/strehl-ui/src/app-activities-tests.rs', '''
/// Lane spot-tool, round 6: the engine arguments of a render request.
fn engine_arguments(request: &RenderRequest) -> Vec<String> {
    jobs::render_command(request, &request.source, Path::new("out/result.partial.tiff"))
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
''')

append('crates/strehl-ui/src/activity-queue-tests.rs', '''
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
        .enqueue(entry(8, "Stack · dusty", 9, None), &edited, run("captures/dusty"), 2)
        .unwrap();
    queue.set_photo(id, PathBuf::from("C:/photos/result.tiff"));
    save(&path, &queue, &VecDeque::new()).unwrap();
    let stored: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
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
''')

append('crates/strehl-ui/src/edit-workspace-review-tests.rs', '''
#[test]
fn held_dots_are_moved_aside_under_a_dated_name_never_deleted() {
    let temporary = TemporaryDirectory::new();
    let path = temporary.0.join("result.tiff");
    strehl_edit::save_linear_tiff(&path, &velvet(4e-4)).unwrap();
    let dots = strehl_edit::ground_spots_path(&recipe_path(&path));
    let bytes = dots_file_bytes();
    std::fs::write(&dots, &bytes).unwrap();
    // Orphan dots (no edits file): held, one dot.
    let mut editor = EditorState::default();
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    assert_eq!(editor.held_spot_count(), Some(1));
    let moved = editor.discard_held_spots().unwrap();
    assert!(!dots.exists(), "moved, not left");
    assert_eq!(moved.parent(), dots.parent(), "in the same folder");
    let name = moved.file_name().unwrap().to_string_lossy().into_owned();
    assert!(name.starts_with("result.strehl-ground-spots.discarded-"), "{name}");
    assert_eq!(std::fs::read(&moved).unwrap(), bytes, "never deleted or changed");
    assert_eq!(editor.held_spot_count(), None);
    // Clearing works again: the tool is no longer held.
    assert!(editor.spots_held.is_none());
    // Unread dots cannot be discarded (their count is unknown).
    std::fs::write(&dots, b"{").unwrap();
    let mut editor = EditorState::default();
    editor.open(path.clone());
    poll_until(&mut editor, |state| {
        state.loaded.is_some() || state.error.is_some()
    });
    assert_eq!(editor.held_spot_count(), None);
    assert!(editor.discard_held_spots().is_err());
    assert_eq!(std::fs::read(&dots).unwrap(), b"{");
}
''')
print('ok')

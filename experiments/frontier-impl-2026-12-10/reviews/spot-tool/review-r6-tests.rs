// Review of lane spot-tool, round 6: "Discard these dots" against inputs the lane did not test. Not
// part of the product. To run, append to crates/strehl-ui/src/edit-workspace-review-tests.rs (it uses
// that module's fixtures), run `cargo test --locked -p strehl-ui review_r6`, then `git checkout` it.

fn review_r6_orphan(temporary: &TemporaryDirectory) -> (PathBuf, PathBuf, Vec<u8>, EditorState) {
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
    assert_eq!(editor.held_spot_count(), Some(1));
    (path, dots, bytes, editor)
}

fn review_r6_listing(dir: &Path) -> Vec<(String, Vec<u8>)> {
    let mut all: Vec<_> = std::fs::read_dir(dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.is_file())
        .map(|p| {
            (
                p.file_name().unwrap().to_string_lossy().into_owned(),
                std::fs::read(&p).unwrap(),
            )
        })
        .collect();
    all.sort();
    all
}

/// Every dated name the next few seconds could take already exists: none is
/// replaced, and the dots land under a new name.
#[test]
fn review_r6_discard_never_replaces_an_existing_aside_file() {
    let temporary = TemporaryDirectory::new();
    let (_, dots, bytes, mut editor) = review_r6_orphan(&temporary);
    let stem = "result.strehl-ground-spots";
    let now = chrono::Local::now();
    for s in 0..4 {
        let stamp = (now + chrono::Duration::seconds(s)).format("%Y-%m-%d-%H%M%S");
        for suffix in ["", "-2", "-3"] {
            let name = format!("{stem}.discarded-{stamp}{suffix}.json");
            std::fs::write(dots.with_file_name(&name), format!("planted {name}")).unwrap();
        }
    }
    let before = review_r6_listing(&temporary.0);
    let moved = editor.discard_held_spots().unwrap();
    assert!(
        !before
            .iter()
            .any(|(n, _)| n == &*moved.file_name().unwrap().to_string_lossy())
    );
    assert_eq!(std::fs::read(&moved).unwrap(), bytes);
    for (name, content) in before {
        if name != "result.strehl-ground-spots.json" {
            assert_eq!(
                std::fs::read(temporary.0.join(&name)).unwrap(),
                content,
                "{name}"
            );
        }
    }
}

/// A read-only dots file: moved aside with its bytes, or refused with the file
/// left as it was; never deleted.
#[test]
fn review_r6_discard_a_read_only_file_never_loses_it() {
    let temporary = TemporaryDirectory::new();
    let (_, dots, bytes, mut editor) = review_r6_orphan(&temporary);
    let mut permissions = std::fs::metadata(&dots).unwrap().permissions();
    permissions.set_readonly(true);
    std::fs::set_permissions(&dots, permissions).unwrap();
    match editor.discard_held_spots() {
        Ok(moved) => {
            println!("read-only: moved to {}", moved.display());
            assert_eq!(std::fs::read(&moved).unwrap(), bytes);
            assert!(!dots.exists());
        }
        Err(error) => {
            println!("read-only: refused ({error})");
            assert_eq!(std::fs::read(&dots).unwrap(), bytes);
        }
    }
}

/// Another program rewrites the dots file after the photograph opened: the
/// new bytes are what is moved aside, nothing is deleted. Removed meanwhile:
/// the discard fails and nothing else changes.
#[test]
fn review_r6_discard_after_another_program_changed_or_removed_the_file() {
    let temporary = TemporaryDirectory::new();
    let (_, dots, _, mut editor) = review_r6_orphan(&temporary);
    let newer = b"{\"format\":1,\"ground_spots\":[],\"written_by\":\"another program\"}".to_vec();
    std::fs::write(&dots, &newer).unwrap();
    let moved = editor.discard_held_spots().unwrap();
    assert_eq!(std::fs::read(&moved).unwrap(), newer);
    assert!(!dots.exists());

    let temporary = TemporaryDirectory::new();
    let (_, dots, _, mut editor) = review_r6_orphan(&temporary);
    std::fs::remove_file(&dots).unwrap();
    let before = review_r6_listing(&temporary.0);
    assert!(editor.discard_held_spots().is_err());
    assert_eq!(review_r6_listing(&temporary.0), before);
}

/// Rule 56 plants: read the queue in REVIEW_QUEUE_DIR with this build, print
/// what came back, then save it and report what became of the extras file.
#[test]
#[ignore = "reads and rewrites the planted queue in REVIEW_QUEUE_DIR"]
fn review_r6_read_a_planted_queue() {
    let root = PathBuf::from(std::env::var("REVIEW_QUEUE_DIR").unwrap());
    let path = root.join("activities.json");
    let extras = strehl_edit::ground_spots_path(&path);
    let before = std::fs::read(&extras).ok();
    let (queue, history, error) = crate::activity_queue::load(&path);
    println!("error {error:?}; history {}", history.len());
    for item in queue.items() {
        let recipe = item.request.recipe.as_ref();
        println!(
            "item {}: photo {:?}; recipe {}; crop {:?}; heals {}; dots {}",
            item.id,
            item.photo.as_ref().and_then(|p| p.file_name()),
            recipe.is_some(),
            recipe.and_then(|r| r.crop),
            recipe.map_or(0, |r| r.heals.len()),
            recipe.map_or(0, |r| r.ground_spots.len())
        );
    }
    let saved = crate::activity_queue::save(&path, &queue, &history);
    let after = std::fs::read(&extras).ok();
    println!(
        "save {:?}; extras before {:?} bytes, after {:?} bytes, same {}",
        saved.as_ref().err().map(|e| e.to_string()),
        before.as_ref().map(Vec::len),
        after.as_ref().map(Vec::len),
        before == after
    );
}

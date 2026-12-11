use super::*;
use crate::capture_client::InProgress;
use crate::capture_workspace::fixture::{self, Fixture};
use serde_json::json;

/// A run folder in a temporary library: manifest, journal and one frame.
pub(crate) fn write_run(
    library: &Path,
    name: &str,
    kind: &str,
    positions: &[u16],
    shots: u64,
) -> PathBuf {
    let run = library.join(name);
    std::fs::create_dir_all(&run).unwrap();
    std::fs::write(
        run.join("manifest.json"),
        json!({"capture_kind":kind,"focus_positions":positions,"pixel_shift_shots":shots,
            "planned_raws":positions.len() as u64 * shots})
        .to_string(),
    )
    .unwrap();
    std::fs::write(run.join("events.jsonl"), "").unwrap();
    std::fs::write(run.join("frame-000001.ARW"), b"a frame").unwrap();
    run
}

fn state(f: impl FnOnce(&mut Value)) -> Snapshot {
    let mut s = fixture::snapshot(Fixture::Plan);
    let mut v = s.state.clone();
    f(&mut v);
    s.set_state(v);
    s
}

/// Controls first: each rule refuses a run that breaks it, and only a run
/// that keeps all of them is the caller's.
#[test]
fn a_run_is_the_callers_only_when_its_manifest_matches() {
    let dir = tempfile::tempdir().unwrap();
    let asked = Asked::new(TEST, Some(vec![37556]), Some(1));
    let mine = write_run(dir.path(), "mine", "test", &[37556], 1);
    assert_eq!(asked.judge(&mine), Judgement::Mine);
    let stack = write_run(dir.path(), "stack", "plan", &[37556], 1);
    assert_eq!(
        asked.judge(&stack),
        Judgement::NotMine("it is a stack".into())
    );
    let survey = write_run(dir.path(), "survey", "survey", &[37556], 1);
    assert!(matches!(asked.judge(&survey), Judgement::NotMine(_)));
    let elsewhere = write_run(dir.path(), "elsewhere", "test", &[40000], 1);
    assert!(matches!(asked.judge(&elsewhere), Judgement::NotMine(w) if w.contains("positions")));
    let four = write_run(dir.path(), "four", "test", &[37556], 4);
    assert!(matches!(asked.judge(&four), Judgement::NotMine(w) if w.contains("RAW")));
    // Written before the request: a run that was there already.
    let later = Asked {
        sent: SystemTime::now() + Duration::from_secs(60),
        ..asked.clone()
    };
    assert!(matches!(later.judge(&mine), Judgement::NotMine(w) if w.contains("before")));
    // Not on this PC yet: neither.
    assert_eq!(asked.judge(&dir.path().join("absent")), Judgement::Unknown);
    let bare = dir.path().join("bare");
    std::fs::create_dir_all(&bare).unwrap();
    std::fs::write(bare.join("manifest.json"), "{}").unwrap();
    assert_eq!(asked.judge(&bare), Judgement::Unknown, "no journal yet");
}

/// A stack is never removed, with or without what was asked; a run that is
/// not the one asked for is left; the caller's own run goes.
#[test]
fn only_the_callers_own_run_is_removed_and_never_a_stack() {
    let dir = tempfile::tempdir().unwrap();
    let asked = Asked::new(TEST, Some(vec![37556]), Some(1));
    let stack = write_run(dir.path(), "stack", "plan", &[37556], 1);
    assert!(!remove(&stack, None));
    assert!(!remove(&stack, Some(&asked)));
    assert!(stack.join("frame-000001.ARW").is_file());
    let other = write_run(dir.path(), "other", "test", &[40000], 1);
    assert!(!remove(&other, Some(&asked)));
    assert!(other.is_dir());
    let plain = dir.path().join("plain");
    std::fs::create_dir_all(&plain).unwrap();
    std::fs::write(plain.join("photo.tif"), b"x").unwrap();
    assert!(!remove(&plain, None), "not a capture's folder");
    let mine = write_run(dir.path(), "mine", "test", &[37556], 1);
    assert!(remove(&mine, Some(&asked)));
    assert!(!mine.exists());
}

/// A host without run names: the guessed sequence is taken only with a
/// manifest that matches. A stack at the guessed number is lost, never the
/// caller's; the caller's own run is found while it runs and at its end.
#[test]
fn the_guessed_sequence_is_believed_only_with_a_matching_manifest() {
    let dir = tempfile::tempdir().unwrap();
    let s = state(|_| {});
    let q = s.host.sequence_id.unwrap() + 1;
    let now = Instant::now();
    let asked = Asked::new(SURVEY, Some(vec![1, 2, 3]), Some(1));
    let mut run = OwnRun::sent(&s, asked.clone(), now);
    assert_eq!(run.observe(&s), Sight::Waiting, "not counted yet");
    let capturing = |folder: &Path| {
        let mut s = state(|v| {
            v["sequence_id"] = json!(q);
            v["phase"] = json!("capturing");
            v["busy"] = json!(true);
        });
        s.in_progress = Some(InProgress {
            folder: folder.to_owned(),
            idle: Duration::ZERO,
            test: false,
        });
        s
    };
    // Someone else's stack took the number.
    let stack = write_run(dir.path(), "stack", "plan", &[], 4);
    let mut lost = OwnRun::sent(&s, asked.clone(), now);
    assert!(matches!(lost.observe(&capturing(&stack)), Sight::Lost(w) if w.contains("stack")));
    assert_eq!(lost.folder(), None);
    // Its own run.
    let mine = write_run(dir.path(), "mine", "survey", &[1, 2, 3], 1);
    assert_eq!(run.observe(&capturing(&mine)), Sight::Running);
    assert_eq!(run.folder(), Some(mine.as_path()));
    let complete = state(|v| {
        v["sequence_id"] = json!(q);
        v["phase"] = json!("complete");
        v["storage"]["receipt"] = json!({"path": mine.join("frame-000001.ARW")});
    });
    assert_eq!(run.observe(&complete), Sight::Complete);
    let stopped = state(|v| {
        v["sequence_id"] = json!(q);
        v["phase"] = json!("stopped");
    });
    assert!(matches!(run.observe(&stopped), Sight::Ended(_)));
    // A later run, and this one never seen: lost.
    let later = state(|v| v["sequence_id"] = json!(q + 1));
    assert!(matches!(
        OwnRun::sent(&s, asked, now).observe(&later),
        Sight::Lost(_)
    ));
}

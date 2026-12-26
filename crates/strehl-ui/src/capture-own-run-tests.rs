use super::*;
use crate::capture_client::InProgress;
use crate::capture_workspace::fixture::{self, Fixture};
use serde_json::json;

/// The run's manifest is dated after any request of this test. A test writes the
/// folder first, and on a loaded PC over 2 s pass before it asks: then the run
/// "started before this desktop asked".
pub(crate) fn dated_after_the_request(run: &Path) {
    let later = std::time::SystemTime::now() + std::time::Duration::from_secs(3600);
    std::fs::OpenOptions::new()
        .write(true)
        .open(run.join("manifest.json"))
        .and_then(|manifest| manifest.set_modified(later))
        .unwrap();
}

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
    dated_after_the_request(&run);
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
        sent: SystemTime::now() + Duration::from_secs(7200),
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
    let mut run = OwnRun::sent(&s, asked.clone(), "request-guessed".into(), now);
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
    let mut lost = OwnRun::sent(&s, asked.clone(), "request-guessed".into(), now);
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
        OwnRun::sent(&s, asked, "request-guessed".into(), now).observe(&later),
        Sight::Lost(_)
    ));
}

/// A host that names its runs (lane g1): the run listed under the
/// request's id is the caller's. Two desktops asking for the same proof
/// frame write matching manifests, so the guess cannot tell their runs
/// apart (the control: the guessed path takes the other desktop's run);
/// the name can. A request the host ended without a run, or refused, is
/// lost at once rather than after a time limit.
#[test]
fn a_host_that_names_its_runs_is_believed_by_the_name() {
    let dir = tempfile::tempdir().unwrap();
    let now = Instant::now();
    let named = |requests: Value, phase: &str, folder: Option<&Path>| {
        let mut s = state(|v| {
            v["capabilities"]["run_request"] = json!(true);
            v["capture_requests"] = requests;
            v["phase"] = json!(phase);
        });
        s.in_progress = folder.map(|f| InProgress {
            folder: f.to_owned(),
            idle: Duration::ZERO,
            test: false,
        });
        s.observed = Some(Instant::now());
        s
    };
    let ready = named(json!([]), "ready", None);
    let q = ready.host.sequence_id.unwrap() + 1;
    let asked = Asked::new(TEST, Some(vec![37556]), Some(1));
    let mut mine = OwnRun::sent(&ready, asked.clone(), "proof-mine".into(), now);
    // Not answered yet: waiting.
    let mut in_flight = named(json!([]), "ready", None);
    in_flight.pending = true;
    assert_eq!(mine.observe(&in_flight), Sight::Waiting);
    // Its capture failed before the host counted it; another desktop's
    // identical proof took the number.
    let other = write_run(dir.path(), "stack-2-other", "test", &[37556], 1);
    let requests = json!([
        {"id":"proof-mine","sequence_id":null,"run":null,"error":"Create capture-journal folder","ended":null},
        {"id":"proof-other","sequence_id":q,"run":"stack-2-other","error":null,"ended":null}
    ]);
    let mut capturing = named(requests.clone(), "capturing", Some(&other));
    capturing.host.sequence_id = Some(q);
    assert!(matches!(mine.observe(&capturing), Sight::Lost(w) if w.contains("capture-journal")));
    assert_eq!(mine.folder(), None, "the other desktop's run is not taken");
    // Control: the guess alone takes it (same kind, place, shots, time).
    let mut guessed = OwnRun::sent(&ready, asked.clone(), "proof-mine".into(), now);
    let mut old_host = capturing.clone();
    old_host.host.capabilities.run_request = false;
    assert_eq!(guessed.observe(&old_host), Sight::Running);
    assert_eq!(
        guessed.folder(),
        Some(other.as_path()),
        "the guess cannot tell"
    );
    // The other desktop's view: its own run, by name, to its end.
    let mut theirs = OwnRun::sent(&ready, asked.clone(), "proof-other".into(), now);
    assert_eq!(theirs.observe(&capturing), Sight::Running);
    assert_eq!(theirs.folder(), Some(other.as_path()));
    assert_eq!(theirs.sequence(), Some(q));
    let ended = json!([
        {"id":"proof-other","sequence_id":q,"run":"stack-2-other","error":null,"ended":"complete"}
    ]);
    assert_eq!(
        theirs.observe(&named(ended, "complete", None)),
        Sight::Complete
    );
    let stopped = json!([
        {"id":"proof-other","sequence_id":q,"run":"stack-2-other","error":null,"ended":"stopped"}
    ]);
    assert!(matches!(
        theirs.observe(&named(stopped, "stopped", None)),
        Sight::Ended(_)
    ));
    // Refused: answered, not listed.
    let mut refused = OwnRun::sent(&ready, asked, "proof-refused".into(), now);
    let mut answered = named(requests, "ready", None);
    answered.command_error = Some("Wait for the active camera operation".into());
    assert!(matches!(refused.observe(&answered), Sight::Lost(w) if w.contains("did not take")));
}

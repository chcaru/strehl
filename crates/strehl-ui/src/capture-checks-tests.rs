//! The library copy of the capture checker's verdict (round 10).
use super::*;
use serde_json::json;

/// A capture of `planes` four-shot planes (`g<plane>`, files present and
/// receipted) in `root/name`, and its checker journal under `root/cache`
/// with one line a plane flagged from `flags`, then the checker's record.
fn checked_capture(root: &Path, name: &str, flags: &str) -> (PathBuf, PathBuf) {
    let run = root.join(name);
    std::fs::create_dir_all(&run).unwrap();
    let (mut events, mut receipts) = (String::new(), String::new());
    for p in 1..=flags.len() as u64 {
        let files: Vec<Value> = (1..=4u64)
            .map(|k| {
                let file = format!("g{p}-{k}.ARW");
                std::fs::write(run.join(&file), b"raw").unwrap();
                receipts.push_str(&format!(
                    "{}\n",
                    json!({"logical_name": file, "sha256": format!("s{p}{k}"), "durable": true, "ok": true})
                ));
                json!({"name": file, "plane": p, "sha256": format!("s{p}{k}"), "group_id": format!("g{p}"),
                    "member_index": k, "members": 4})
            })
            .collect();
        events.push_str(&format!(
            "{}\n",
            json!({"event": "capture_complete", "data": {"target": 1000 + p, "response": {"files": files}}})
        ));
    }
    std::fs::write(run.join("events.jsonl"), events).unwrap();
    std::fs::write(run.join("transfer-receipts.jsonl"), receipts).unwrap();
    let used: Vec<Value> = flags
        .bytes()
        .enumerate()
        .map(|(i, b)| {
            // A flagged plane has two flagged members.
            let m: Vec<Value> = (0..4)
                .map(|k| json!({"flagged": b == b'1' && k < 2}))
                .collect();
            json!({"plane": i + 1, "group_id": format!("g{}", i + 1), "tier": "base", "members": 4,
                "verdict": "pass", "smear": {"flagged": b == b'1', "members": m}})
        })
        .collect();
    let cache = root.join("cache");
    let journal = strehl_cli::follow_journal_path(&cache, &run).unwrap();
    std::fs::create_dir_all(journal.parent().unwrap()).unwrap();
    let mut text: String = used.iter().map(|v| format!("{v}\n")).collect();
    text.push_str(&format!(
        "{}\n",
        strehl_cli::follow_smear::stack_record(&used)
    ));
    std::fs::write(journal, text).unwrap();
    (run, cache)
}

/// The review's fourth pass: the verdict lasts with the capture in the
/// library, not only in the engine cache, and every reader takes it by the
/// render's rule.
#[test]
fn the_verdict_is_kept_in_the_library_and_outlasts_the_engine_cache() {
    let dir = tempfile::tempdir().unwrap();
    let (run, cache) = checked_capture(dir.path(), "stack-1-1", "11110111");
    let store = dir.path().join("library").join(FILE_NAME);
    let words = strehl_cli::follow_smear::stack_words(strehl_cli::follow_smear::Counts {
        judged: 8,
        flagged: 7,
        members: 14,
    });
    assert!(words.is_some(), "F-on 1's counts speak");
    // The checker ended: its record stands, is shown and kept.
    assert_eq!(settle_with(&cache, &run, Some(&store)), words);
    let kept = strehl_cli::follow_smear::library_record(&store, &run).expect("kept");
    assert_eq!(kept["words"].as_str(), words.as_deref());
    assert!(kept[KEPT].as_u64().is_some());
    // The engine cache cleared: the render, given the library, says the
    // same; without it, nothing.
    std::fs::remove_dir_all(&cache).unwrap();
    let render = |library: Option<&Path>| {
        strehl_cli::follow_smear::standing_record(&cache, &run, library)
            .and_then(|r| strehl_cli::follow_smear::record_words(&r))
    };
    assert_eq!(render(Some(&store)), words);
    assert_eq!(render(None), None);
    assert_eq!(settle_with(&cache, &run, Some(&store)), words);
    // A plane deleted from the capture since: no reader says it.
    std::fs::remove_file(run.join("g2-3.ARW")).unwrap();
    assert_eq!(render(Some(&store)), None);
    assert_eq!(settle_with(&cache, &run, Some(&store)), None);
}

#[test]
fn a_silent_record_is_kept_and_says_nothing() {
    let dir = tempfile::tempdir().unwrap();
    let (run, cache) = checked_capture(dir.path(), "stack-2-2", "00000000");
    let store = dir.path().join(FILE_NAME);
    assert_eq!(settle_with(&cache, &run, Some(&store)), None);
    let kept = strehl_cli::follow_smear::library_record(&store, &run).expect("kept");
    assert!(kept["words"].is_null());
    assert_eq!(kept["judged"], 8);
}

#[test]
fn keeping_replaces_a_captures_entry_and_keeps_the_others() {
    let dir = tempfile::tempdir().unwrap();
    let store = dir.path().join(FILE_NAME);
    keep(&store, Path::new("a/stack-1"), &json!({"words": "one"})).unwrap();
    keep(&store, Path::new("b/stack-2"), &json!({"words": "two"})).unwrap();
    keep(&store, Path::new("c/stack-1"), &json!({"words": "three"})).unwrap();
    let all: Value = serde_json::from_slice(&std::fs::read(&store).unwrap()).unwrap();
    assert_eq!(all.as_object().unwrap().len(), 2);
    assert_eq!(all["stack-1"]["words"], "three");
    assert_eq!(all["stack-2"]["words"], "two");
    assert!(!store.with_extension("json.partial").exists());
}

/// Off is nothing: with the switch off (as in tests, unless set), the
/// checker's end reads and writes nothing and no render is given the file.
#[test]
fn with_the_switch_off_nothing_is_read_written_or_passed_on() {
    if switched_on() {
        return; // the test run set STREHL_FOLLOW_SMEAR=on: not this case
    }
    let dir = tempfile::tempdir().unwrap();
    let (run, cache) = checked_capture(dir.path(), "stack-3-3", "11111111");
    let store = dir.path().join(FILE_NAME);
    assert_eq!(settle(&cache, &run, Some(&store)), None);
    assert!(!store.exists());
    std::fs::write(&store, "{}").unwrap();
    set_store(Some(store.clone()));
    assert!(render_env().is_empty());
}

/// Round 11: a render is given the switch and the library file only with
/// the switch on; off, nothing (the render then reads no stored verdict).
#[test]
fn a_render_is_given_the_switch_and_the_library_only_when_on() {
    let dir = tempfile::tempdir().unwrap();
    let store = dir.path().join(FILE_NAME);
    assert!(render_env_with(false, Some(&store)).is_empty());
    std::fs::write(&store, "{}").unwrap();
    assert!(render_env_with(false, Some(&store)).is_empty());
    let on = render_env_with(true, Some(&store));
    assert_eq!(on.len(), 2);
    assert_eq!(on[0], (strehl_cli::follow_smear::ENV, "on".into()));
    assert_eq!(on[1].0, strehl_cli::follow_smear::LIBRARY_ENV);
    assert_eq!(
        render_env_with(true, None),
        vec![(strehl_cli::follow_smear::ENV, "on".into())]
    );
}

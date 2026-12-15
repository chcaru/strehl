//! The library copy of the capture checker's verdict (round 10).
use super::*;
use serde_json::json;
use strehl_cli::follow_smear::Mode;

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
    assert_eq!(settle_in(Mode::On, &cache, &run, Some(&store)), words);
    let kept = strehl_cli::follow_smear::library_record(&store, &run).expect("kept");
    assert_eq!(kept["words"].as_str(), words.as_deref());
    assert!(kept[KEPT].as_u64().is_some());
    // The engine cache cleared: the render, given the library, says the
    // same; without it, nothing.
    std::fs::remove_dir_all(&cache).unwrap();
    let render = |library: Option<&Path>| {
        strehl_cli::follow_smear::standing_record(&cache, &run, library)
            .and_then(|r| strehl_cli::follow_smear::record_words_in(&r, Mode::On))
    };
    assert_eq!(render(Some(&store)), words);
    assert_eq!(render(None), None);
    assert_eq!(settle_in(Mode::On, &cache, &run, Some(&store)), words);
    // A plane deleted from the capture since: no reader says it.
    std::fs::remove_file(run.join("g2-3.ARW")).unwrap();
    assert_eq!(render(Some(&store)), None);
    assert_eq!(settle_in(Mode::On, &cache, &run, Some(&store)), None);
}

#[test]
fn a_silent_record_is_kept_and_says_nothing() {
    let dir = tempfile::tempdir().unwrap();
    let (run, cache) = checked_capture(dir.path(), "stack-2-2", "00000000");
    let store = dir.path().join(FILE_NAME);
    assert_eq!(settle_in(Mode::On, &cache, &run, Some(&store)), None);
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

/// Off is nothing: with the switch off, the checker's end reads and writes
/// nothing, and a render is told `off` and not given the file.
#[test]
fn with_the_switch_off_nothing_is_read_written_or_passed_on() {
    let dir = tempfile::tempdir().unwrap();
    let (run, cache) = checked_capture(dir.path(), "stack-3-3", "1111111111111111");
    let store = dir.path().join(FILE_NAME);
    assert_eq!(settle_in(Mode::Off, &cache, &run, Some(&store)), None);
    assert!(!store.exists());
    std::fs::write(&store, "{}").unwrap();
    assert_eq!(
        render_env_with(Mode::Off, Some(&store)),
        vec![(strehl_cli::follow_smear::ENV, "off".into())]
    );
    // The same capture by default: 16 judged planes speak.
    assert!(settle_in(Mode::Auto, &cache, &run, Some(&store)).is_some());
}

/// Round 15: by default a stack of 16 judged planes or more speaks; a shorter
/// one only with the switch `on`.
#[test]
fn by_default_only_a_stack_of_sixteen_planes_or_more_speaks() {
    let dir = tempfile::tempdir().unwrap();
    let (run, cache) = checked_capture(dir.path(), "stack-4-4", "11110111");
    assert_eq!(settle_in(Mode::Auto, &cache, &run, None), None);
    assert!(settle_in(Mode::On, &cache, &run, None).is_some());
}

/// A render is told this desktop's mode (it strips every inherited
/// `STREHL_*`, so unset would read as the default) and given the library
/// file only when the switch is not off.
#[test]
fn a_render_is_given_the_mode_and_the_library_only_when_not_off() {
    let dir = tempfile::tempdir().unwrap();
    let store = dir.path().join(FILE_NAME);
    let env = strehl_cli::follow_smear::ENV;
    let lib = strehl_cli::follow_smear::LIBRARY_ENV;
    assert_eq!(
        render_env_with(Mode::Auto, Some(&store)),
        vec![(env, "auto".into())]
    );
    std::fs::write(&store, "{}").unwrap();
    assert_eq!(
        render_env_with(Mode::Off, Some(&store)),
        vec![(env, "off".into())]
    );
    let auto = render_env_with(Mode::Auto, Some(&store));
    assert_eq!(auto.len(), 2);
    assert_eq!(auto[0], (env, "auto".into()));
    assert_eq!(auto[1].0, lib);
    assert_eq!(render_env_with(Mode::On, None), vec![(env, "on".into())]);
}

/// Rule 51's desktop cell: the work this desktop adds at a checker's end (the
/// record read, checked against the capture and kept), on a real capture,
/// timed off the UI thread as the journal reader runs it. Run by the frame-blur
/// lane's timing script (`STREHL_SMEAR_TIMING_RUN`, `STREHL_SMEAR_TIMING_CACHE`,
/// `STREHL_SMEAR_TIMING_STORE`): `cargo test --release --locked -p strehl-ui --
/// --ignored --nocapture the_checkers_end_timed`.
#[test]
#[ignore = "a timing on a real capture, run by the lane's timing script"]
fn the_checkers_end_timed() {
    let get = |k: &str| std::env::var_os(k).map(PathBuf::from).expect(k);
    let (run, cache, store) = (
        get("STREHL_SMEAR_TIMING_RUN"),
        get("STREHL_SMEAR_TIMING_CACHE"),
        get("STREHL_SMEAR_TIMING_STORE"),
    );
    for mode in [Mode::Off, Mode::Auto] {
        let mut ms = Vec::new();
        for _ in 0..5 {
            let t = std::time::Instant::now();
            std::hint::black_box(settle_in(mode, &cache, &run, Some(&store)));
            ms.push(t.elapsed().as_secs_f64() * 1e3);
        }
        println!(
            "checker-end mode={} ms={}",
            mode.value(),
            ms.iter()
                .map(|m| format!("{m:.2}"))
                .collect::<Vec<_>>()
                .join(",")
        );
    }
}

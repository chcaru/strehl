//! Q12: the lateral-colour preview's hand-off reads for the coming pass
//! only. Opening an open shelf keeps what the hand-off read; a reader that
//! outlives its pass reads nothing into the next one.
//!
//! One test in this file: the shelf and its counts are process-wide.

use std::path::{Path, PathBuf};

use strehl_raw_codec::preload;

fn write(dir: &Path, name: &str) -> PathBuf {
    let path = dir.join(name);
    std::fs::write(&path, name.repeat(1000)).unwrap();
    path
}

fn reads() -> u64 {
    preload::take_stats().0.iter().sum()
}

#[test]
fn a_reader_fetches_for_its_own_pass_only() {
    let dir = tempfile::tempdir().unwrap();
    let [a, b, c] = ["a", "b", "c"].map(|n| write(dir.path(), n));
    let _ = reads();

    // The preview's fold has ended.
    preload::clear();
    preload::fetch(&a);
    assert_eq!(reads(), 0, "a closed shelf reads nothing");

    // The hand-off opens the coming pass and reads into it; the pass's own
    // start opens the shelf again and keeps what it holds.
    let hand_off = preload::open();
    preload::fetch_for(hand_off, &a);
    assert_eq!(preload::open(), hand_off);
    assert_eq!(reads(), 1);
    assert!(
        preload::take(&a).is_some(),
        "the main pass takes the hand-off's read"
    );

    // That pass ends; the next opens. The hand-off, still running, reads
    // nothing into it; the new pass's own readers do.
    preload::clear();
    let next = preload::open();
    assert_ne!(next, hand_off);
    preload::fetch_for(hand_off, &b);
    assert_eq!(reads(), 0, "a reader of an ended pass read into the next");
    assert!(preload::take(&b).is_none());
    preload::fetch(&c);
    assert_eq!(reads(), 1);
    assert!(preload::take(&c).is_some());
    let status = preload::status();
    assert_eq!((status.ready, status.reading, status.bytes), (0, 0, 0));
    assert!(!status.closed);
}

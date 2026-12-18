//! Q12 control 1: the read-ahead shelf at the end of a fold, as a render
//! with the lateral-colour preview drives it, replayed in a fixed order.
//!
//! A two-file budget. The preview's hand-off thread reads two files, the
//! main pass's decoders take them, and the main pass's prefetchers then
//! fetch the same two files (they start at plan position 0). The fold ends
//! (`clear`) while a prefetcher is in the middle of a four-file frame. Its
//! remaining fetches must all return, or the fold's scope never joins it.
//!
//! Whatever the interleaving of the prefetcher thread and the `clear`, the
//! old shelf hangs here: before `clear` the two re-read files fill it and
//! nothing takes them, so no fetch is admitted; after it at least three of
//! the frame's four files are fetched into a two-file shelf that nothing
//! takes. The test fails on a timeout instead of hanging the test run.
//!
//! One test in this file: the shelf and the budget are process-wide.

use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::Duration;

use strehl_raw_codec::preload;

/// 400 KiB: two fit in the 1 MiB budget, three do not.
const FILE: usize = 400 << 10;

fn write(dir: &Path, name: &str) -> PathBuf {
    let path = dir.join(name);
    let bytes: Vec<u8> = (0..FILE).map(|i| (i * 7 + name.len()) as u8).collect();
    std::fs::write(&path, bytes).unwrap();
    path
}

#[test]
fn a_fold_end_after_twice_fetched_files_lets_every_prefetcher_return() {
    // SAFETY: set before this binary's only test starts any thread.
    unsafe { std::env::set_var(preload::READ_AHEAD_ENV, "1") };
    let dir = tempfile::tempdir().unwrap();
    let [a, b] = ["a", "b"].map(|n| write(dir.path(), n));
    let frame: Vec<PathBuf> = ["c", "d", "e", "f"]
        .iter()
        .map(|n| write(dir.path(), n))
        .collect();

    // The hand-off thread reads; the decoders take; the prefetchers fetch
    // the same files after them.
    for p in [&a, &b] {
        preload::fetch(p);
        assert!(
            preload::take(p).is_some(),
            "the decode takes the hand-off's copy"
        );
        preload::fetch(p);
    }

    // A prefetcher in the middle of a frame when the fold ends.
    let (done, finished) = mpsc::channel();
    std::thread::spawn(move || {
        for p in &frame {
            preload::fetch(p);
        }
        let _ = done.send(());
    });
    // The fold's end: `ahead.stop()`, then `preload::clear()`.
    preload::clear();
    // The fold's scope joins the prefetcher.
    assert!(
        finished.recv_timeout(Duration::from_secs(20)).is_ok(),
        "a prefetcher still waits for room 20 s after the fold's end: the scope would never join"
    );
}

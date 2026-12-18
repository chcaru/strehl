//! Q12 control 1's placebo: the same fold end as `preload-fold-end.rs`
//! without the twice-fetched files. A prefetcher has read two files of a
//! four-file frame into a two-file budget and waits for room when the fold
//! ends. The old shelf passes this too: the hang needs the files read twice,
//! so the control measures that cause and not only "a full shelf at the end".
//!
//! One test in this file: the shelf, its counts and the budget are
//! process-wide.

use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::{Duration, Instant};

use strehl_raw_codec::preload;

/// 400 KiB: two fit in the 1 MiB budget, three do not.
const FILE: usize = 400 << 10;

fn write(dir: &Path, name: &str) -> PathBuf {
    let path = dir.join(name);
    let bytes: Vec<u8> = (0..FILE).map(|i| (i * 5 + name.len()) as u8).collect();
    std::fs::write(&path, bytes).unwrap();
    path
}

#[test]
fn a_fold_end_with_a_full_shelf_of_untaken_files_lets_the_prefetcher_return() {
    // SAFETY: set before this binary's only test starts any thread.
    unsafe { std::env::set_var(preload::READ_AHEAD_ENV, "1") };
    let dir = tempfile::tempdir().unwrap();
    let frame: Vec<PathBuf> = ["c", "d", "e", "f"]
        .iter()
        .map(|n| write(dir.path(), n))
        .collect();
    let _ = preload::take_stats();
    let (done, finished) = mpsc::channel();
    std::thread::spawn(move || {
        for p in &frame {
            preload::fetch(p);
        }
        let _ = done.send(());
    });
    // Wait until the first two files are read: the shelf is then full and
    // the prefetcher waits (or is about to wait) for room for the third.
    let start = Instant::now();
    let mut read = 0;
    while read < 2 {
        read += preload::take_stats().0.iter().sum::<u64>();
        assert!(
            start.elapsed() < Duration::from_secs(20),
            "two reads never finished"
        );
        std::thread::sleep(Duration::from_millis(5));
    }
    preload::clear();
    assert!(
        finished.recv_timeout(Duration::from_secs(20)).is_ok(),
        "the prefetcher still waits 20 s after the fold's end"
    );
}

//! Q12 control 3: after `clear` (a fold's end), three fetches from another
//! thread into a two-file budget all return. Nothing takes them: the pass
//! that would have decoded them is over.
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
    let bytes: Vec<u8> = (0..FILE).map(|i| (i * 11 + name.len()) as u8).collect();
    std::fs::write(&path, bytes).unwrap();
    path
}

#[test]
fn fetches_after_a_clear_all_return() {
    // SAFETY: set before this binary's only test starts any thread.
    unsafe { std::env::set_var(preload::READ_AHEAD_ENV, "1") };
    let dir = tempfile::tempdir().unwrap();
    let files: Vec<PathBuf> = ["a", "b", "c"]
        .iter()
        .map(|n| write(dir.path(), n))
        .collect();
    preload::clear();
    let (done, finished) = mpsc::channel();
    std::thread::spawn(move || {
        for p in &files {
            preload::fetch(p);
        }
        let _ = done.send(());
    });
    assert!(
        finished.recv_timeout(Duration::from_secs(20)).is_ok(),
        "a fetch after the fold's end still waits for room after 20 s"
    );
}

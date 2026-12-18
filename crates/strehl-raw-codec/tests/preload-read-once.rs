//! Q12 control 2: with a two-file budget, fetch, take, fetch of one path
//! reads the file once, and the shelf still has room for two other files.
//!
//! One test in this file: the shelf, its counts and the budget are
//! process-wide.

use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::Duration;

use strehl_raw_codec::preload;

/// 400 KiB: two fit in the 1 MiB budget, three do not.
const FILE: usize = 400 << 10;

fn write(dir: &Path, name: &str) -> PathBuf {
    let path = dir.join(name);
    let bytes: Vec<u8> = (0..FILE).map(|i| (i * 13 + name.len()) as u8).collect();
    std::fs::write(&path, bytes).unwrap();
    path
}

fn reads() -> u64 {
    preload::take_stats().0.iter().sum()
}

#[test]
fn a_file_taken_is_not_read_again_in_its_pass() {
    // SAFETY: set before this binary's only test starts any thread.
    unsafe { std::env::set_var(preload::READ_AHEAD_ENV, "1") };
    let dir = tempfile::tempdir().unwrap();
    let [a, b, c] = ["a", "b", "c"].map(|n| write(dir.path(), n));

    let _ = reads();
    preload::fetch(&a);
    let taken = preload::take(&a).expect("the decode takes the fetched file");
    assert_eq!(taken.len(), FILE);
    preload::fetch(&a);
    let after = reads();

    // The budget is whole again: two other files fit without waiting.
    let (done, finished) = mpsc::channel();
    std::thread::spawn(move || {
        preload::fetch(&b);
        preload::fetch(&c);
        let _ = done.send(());
    });
    let room = finished.recv_timeout(Duration::from_secs(20)).is_ok();
    let kept = preload::take(&a).is_some();
    assert_eq!(after, 1, "fetch, take, fetch read the file {after} times");
    assert!(!kept, "a second copy was kept that no decode will take");
    assert!(
        room,
        "two files did not fit in a two-file budget after fetch, take, fetch"
    );
}

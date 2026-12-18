//! Q12 review (`qf-review-preload`): the shelf's ends that are not the happy
//! one, each with a time-out that fails the test instead of hanging the run.
//!
//! 1. A reader waiting for room for a file whose decode comes first returns
//!    without reading it.
//! 2. A closed shelf: `fetch` and `take` return at once, reading nothing.
//! 3. The budget counts a file at its own size when its buffer is a larger
//!    reused one (the old `take` subtracted the buffer's capacity).
//! 4. A read begun in one pass and finished in the next keeps nothing and
//!    leaves the new pass's count alone.
//! 5. A decode waiting for a file being read returns when the fold ends.
//!
//! One test in this file: the shelf, its counts and the budget are
//! process-wide.

use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::Duration;

use strehl_raw_codec::preload;

/// 300 KiB (a multiple of 4 KiB): three fit in the 1 MiB budget.
const FILE: usize = 300 << 10;

fn write(dir: &Path, name: &str, len: usize) -> PathBuf {
    let path = dir.join(name);
    let bytes: Vec<u8> = (0..len).map(|i| (i * 17 + name.len()) as u8).collect();
    std::fs::write(&path, bytes).unwrap();
    path
}

fn reads() -> u64 {
    preload::take_stats().0.iter().sum()
}

/// Run `f` on its own thread; fail if it has not returned after `secs`.
fn within<T: Send + 'static>(what: &str, secs: u64, f: impl FnOnce() -> T + Send + 'static) -> T {
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(f());
    });
    rx.recv_timeout(Duration::from_secs(secs))
        .unwrap_or_else(|_| panic!("{what}: still waiting after {secs} s"))
}

#[test]
fn the_shelf_ends_that_are_not_the_happy_one() {
    // SAFETY: set before this binary's only test starts any thread.
    unsafe { std::env::set_var(preload::READ_AHEAD_ENV, "1") };
    let dir = tempfile::tempdir().unwrap();
    let d = dir.path();
    let [a, b, c, x] = ["a", "b", "c", "x"].map(|n| write(d, n, FILE));
    let _ = reads();

    // 1. A full shelf; a reader waits for room for x; x's decode comes first.
    preload::open();
    for p in [&a, &b, &c] {
        preload::fetch(p);
    }
    assert_eq!(reads(), 3);
    let (started, waiting) = mpsc::channel();
    let xr = x.clone();
    let reader = std::thread::spawn(move || {
        let _ = started.send(());
        preload::fetch(&xr);
    });
    waiting.recv().unwrap();
    let t0 = std::time::Instant::now();
    while preload::status().waiting == 0 {
        assert!(
            t0.elapsed() < Duration::from_secs(20),
            "the reader never waited"
        );
        std::thread::sleep(Duration::from_millis(2));
    }
    assert!(preload::take(&x).is_none(), "x was never read");
    within(
        "1: the reader waiting for room for a decoded file",
        20,
        move || reader.join().unwrap(),
    );
    assert_eq!(reads(), 0, "the reader read x after its decode");
    for p in [&a, &b, &c] {
        assert!(preload::take(p).is_some());
    }
    let s = preload::status();
    assert_eq!((s.ready, s.reading, s.bytes, s.waiting), (0, 0, 0, 0));
    preload::clear();

    // 2. Closed: nothing is read and nothing waits.
    let (a2, b2) = (a.clone(), b.clone());
    within("2: fetch and take on a closed shelf", 20, move || {
        for p in [&a2, &b2, &a2] {
            preload::fetch(p);
            assert!(preload::take(p).is_none());
        }
    });
    assert_eq!(reads(), 0);
    assert!(preload::status().closed);

    // 3. A reused buffer larger than its file. Read a 900 KiB file, give
    // its buffer back, read a small file into it next to another small one
    // in a fresh buffer.
    let big = write(d, "big", 900 << 10);
    let [s1, s2] = ["s1", "s2"].map(|n| write(d, n, 100 << 10));
    preload::open();
    preload::fetch(&big);
    let buf = preload::take(&big).unwrap();
    assert!(buf.capacity() >= 900 << 10);
    preload::recycle(buf);
    preload::fetch(&s1); // into the recycled 900 KiB buffer
    let spare = std::fs::metadata(&s2).unwrap().len() as usize;
    preload::fetch(&s2); // a fresh buffer
    let one = preload::take(&s1).unwrap();
    assert!(
        one.capacity() >= 900 << 10,
        "s1 was not read into the reused buffer"
    );
    assert_eq!(&one[..], &std::fs::read(&s1).unwrap()[..]);
    assert_eq!(
        preload::status().bytes,
        spare,
        "the count after taking a file read into a larger reused buffer"
    );
    assert!(preload::take(&s2).is_some());
    assert_eq!(preload::status().bytes, 0);
    let _ = reads();
    preload::clear();

    // 4. A read begun in one pass, finished in the next.
    let slow = write(d, "slow", 256 << 20);
    preload::open();
    let sr = slow.clone();
    let stale = std::thread::spawn(move || preload::fetch(&sr));
    let t0 = std::time::Instant::now();
    while preload::status().reading == 0 && !stale.is_finished() {
        assert!(t0.elapsed() < Duration::from_secs(20));
        std::thread::yield_now();
    }
    let began_in_time = !stale.is_finished();
    preload::clear();
    preload::open();
    preload::fetch(&a);
    within("4: the stale reader", 60, move || stale.join().unwrap());
    let s = preload::status();
    assert_eq!(
        (s.ready, s.reading, s.bytes),
        (1, 0, FILE),
        "the new pass's shelf after a stale read ended (began in time: {began_in_time})"
    );
    assert!(preload::take(&slow).is_none(), "the stale read was kept");
    assert!(preload::take(&a).is_some());
    let _ = reads();
    preload::clear();

    // 5. A decode waits for a file being read; the fold ends meanwhile.
    preload::open();
    let sr = slow.clone();
    let reader = std::thread::spawn(move || preload::fetch(&sr));
    let t0 = std::time::Instant::now();
    while preload::status().reading == 0 && !reader.is_finished() {
        assert!(t0.elapsed() < Duration::from_secs(20));
        std::thread::yield_now();
    }
    let sr = slow.clone();
    let decode = std::thread::spawn(move || preload::take(&sr).map(|b| b.len()));
    std::thread::sleep(Duration::from_millis(1));
    preload::clear();
    let got = within(
        "5: the decode waiting on a read at the fold's end",
        60,
        move || decode.join().unwrap(),
    );
    assert!(got.is_none_or(|n| n == 256 << 20));
    within("5: the reader", 60, move || reader.join().unwrap());
    let s = preload::status();
    assert_eq!((s.ready, s.reading, s.bytes), (0, 0, 0));
    assert!(s.closed);
}

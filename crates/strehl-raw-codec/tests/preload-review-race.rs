//! Q12 review (`qf-review-preload`): the read-ahead shelf under racing
//! orders, not one replayed order.
//!
//! Each pass runs a fold's readers against its decoders with a three-file
//! budget: a hand-off thread reads the first frames' files, four prefetchers
//! read every frame in order (also frames already decoded, so files come
//! back after their decode as often as the scheduler allows), and three
//! decoders take each frame's files, a few of them twice (a file needed
//! twice by design). Random yields and short sleeps vary the order from pass
//! to pass. Some passes end early (an error in the middle of a fold). At the
//! end the decoders have returned, the fold's end `clear`s the shelf, and
//! every reader must return. Every byte a decode gets is checked.
//!
//! A pass that does not end within its time-out fails the test; the run
//! itself never hangs. Only `open`, `fetch`, `take`, `clear` and
//! `take_stats` are used, so the file also builds against the shelf before
//! the fix (with an empty `open`), where it is expected to fail.
//!
//! One test in this file: the shelf and the budget are process-wide.

use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering::SeqCst};
use std::sync::mpsc;
use std::time::Duration;

use strehl_raw_codec::preload;

/// 300 KiB: three fit in the 1 MiB budget, four do not.
const FILE: usize = 300 << 10;
const FRAMES: usize = 16;
const PASSES: u64 = 150;

fn content(name: &str) -> Vec<u8> {
    let seed = name.bytes().fold(7usize, |h, b| h * 31 + b as usize);
    (0..FILE).map(|i| (i * 13 + seed) as u8).collect()
}

fn write(dir: &Path, name: &str) -> PathBuf {
    let path = dir.join(name);
    std::fs::write(&path, content(name)).unwrap();
    path
}

/// xorshift: the order's jitter, reproducible from the pass number.
fn jitter(state: &AtomicU64) {
    let mut x = state.load(SeqCst);
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    state.store(x, SeqCst);
    match x % 8 {
        0 => std::thread::sleep(Duration::from_micros(x % 300)),
        1..=3 => std::thread::yield_now(),
        _ => {}
    }
}

fn check(path: &Path, got: &[u8]) {
    let name = path.file_name().unwrap().to_str().unwrap();
    assert!(got == content(name).as_slice(), "{name}: wrong bytes");
}

fn one_pass(frames: &[[PathBuf; 4]], pass: u64) {
    let end_after = if pass % 5 == 4 { FRAMES / 2 } else { FRAMES };
    let late_hand_off = pass % 7 == 6;
    preload::open();
    let next_prefetch = AtomicUsize::new(0);
    let next_decode = AtomicUsize::new(0);
    let stop = AtomicBool::new(false);
    let rng: Vec<AtomicU64> = (0..8)
        .map(|t| AtomicU64::new(0x9E37_79B9_7F4A_7C15 ^ (pass * 8 + t + 1)))
        .collect();
    std::thread::scope(|scope| {
        let hand_off = |r: &AtomicU64| {
            for p in frames.iter().take(3).flatten() {
                jitter(r);
                preload::fetch(p);
            }
        };
        if !late_hand_off {
            let r = &rng[0];
            scope.spawn(move || hand_off(r));
        }
        for t in 0..4 {
            let (r, next, stop) = (&rng[1 + t], &next_prefetch, &stop);
            scope.spawn(move || {
                loop {
                    if stop.load(SeqCst) {
                        return;
                    }
                    let i = next.fetch_add(1, SeqCst);
                    if i >= FRAMES {
                        return;
                    }
                    for p in &frames[i] {
                        jitter(r);
                        preload::fetch(p);
                    }
                }
            });
        }
        let decoders: Vec<_> = (0..3)
            .map(|t| {
                let (r, next) = (&rng[5 + t], &next_decode);
                scope.spawn(move || {
                    loop {
                        let i = next.fetch_add(1, SeqCst);
                        if i >= end_after {
                            return;
                        }
                        for p in &frames[i] {
                            jitter(r);
                            match preload::take(p) {
                                Some(buf) => check(p, &buf),
                                None => check(p, &std::fs::read(p).unwrap()),
                            }
                        }
                        if i % 3 == 0 {
                            // Needed twice by design: whatever the shelf
                            // says, the bytes are the file's.
                            let p = &frames[i][1];
                            match preload::take(p) {
                                Some(buf) => check(p, &buf),
                                None => check(p, &std::fs::read(p).unwrap()),
                            }
                        }
                    }
                })
            })
            .collect();
        for d in decoders {
            d.join().unwrap();
        }
        // The fold's end: `ahead.stop()`, then `preload::clear()`.
        stop.store(true, SeqCst);
        preload::clear();
        if late_hand_off {
            // A reader that starts after the fold's end.
            let r = &rng[0];
            scope.spawn(move || hand_off(r));
        }
        // The scope joins every reader here.
    });
}

#[test]
fn every_reader_returns_at_a_folds_end_whatever_the_order() {
    // SAFETY: set before this binary's only test starts any thread.
    unsafe { std::env::set_var(preload::READ_AHEAD_ENV, "1") };
    let dir = tempfile::tempdir().unwrap();
    let frames: Vec<[PathBuf; 4]> = (0..FRAMES)
        .map(|i| ["a", "b", "c", "d"].map(|m| write(dir.path(), &format!("f{i:02}{m}"))))
        .collect();
    let frames = std::sync::Arc::new(frames);
    for pass in 0..PASSES {
        let (done, finished) = mpsc::channel();
        let f = std::sync::Arc::clone(&frames);
        std::thread::spawn(move || {
            one_pass(&f, pass);
            let _ = done.send(());
        });
        match finished.recv_timeout(Duration::from_secs(20)) {
            Ok(()) => {}
            Err(mpsc::RecvTimeoutError::Timeout) => {
                panic!("pass {pass}: a reader still waits 20 s after the fold's end")
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => panic!("pass {pass} panicked"),
        }
    }
    let _ = preload::take_stats();
}

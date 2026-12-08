//! Review 2026-12-07 section 3: a really lost device (the process's shared
//! device destroyed, as a driver reset or removal leaves it) makes the
//! device group check an error, not a panic, so the stack measures on the
//! CPU. Its own test binary: it destroys the device for the whole process.
//! Needs a Vulkan GPU with f64:
//! `cargo test -p strehl-gpu --test group-check-lost -- --ignored`.
use strehl_gpu::group_check::{self as gc, synthetic};

#[test]
#[ignore = "needs a Vulkan GPU with f64; destroys the process's device"]
fn a_lost_device_is_an_error_not_a_panic() {
    let case = &synthetic::CASES[0];
    let frames = synthetic::group(case);
    let m = synthetic::views(&frames, case);
    let noise = synthetic::noise();
    gc::group_check(&m, 2, 2, 16, &noise).expect("a working device first");
    gc::lose_device_for_test();
    for k in 0..3 {
        let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            gc::group_check(&m, 2, 2, 16, &noise)
        }));
        match r {
            Ok(Err(e)) => eprintln!("check {k} after the loss: {e}"),
            Ok(Ok(_)) => panic!("check {k} after the loss succeeded"),
            Err(_) => panic!("check {k} after the loss panicked"),
        }
    }
}

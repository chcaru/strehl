//! Review 2026-12-07 section 3: the device group check (Q13) under device
//! faults, and its device memory. A failure on the device is an error the
//! stack falls back from (to the CPU), never a panic: before this, the
//! `map_async` callbacks `expect`ed success, so a lost device panicked the
//! decoder thread. And the two slots (about 1.1 GB each at 61 MP) are let
//! go when a render's checks end, or once the checks have been idle,
//! instead of being held for the rest of the process. Needs a Vulkan GPU
//! with f64:
//! `cargo test -p strehl-gpu --test group-check-faults -- --ignored`.
use std::sync::{Mutex, MutexGuard};
use std::time::{Duration, Instant};

use strehl_gpu::group_check::{self as gc, Fault, synthetic};

/// The slots, the fault and the idle time are one for the process: the tests
/// count and change them, so they take turns, each from no slot held.
fn turn() -> MutexGuard<'static, ()> {
    static TURN: Mutex<()> = Mutex::new(());
    let turn = TURN.lock().unwrap_or_else(|e| e.into_inner());
    gc::release_slots();
    turn
}

fn group() -> (Vec<Vec<u16>>, &'static synthetic::Case) {
    let case = &synthetic::CASES[1];
    (synthetic::group(case), case)
}

/// Each injected fault (a read-back or an upload buffer whose mapping the
/// device reports failed, as it does for a lost device) makes that check an
/// error; the next check, with the fault gone, is the CPU's bit for bit.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn an_injected_device_fault_is_an_error_and_the_next_check_recovers() {
    let _turn = turn();
    gc::self_test().expect("the device checks groups as the CPU does");
    let (frames, case) = group();
    let m = synthetic::views(&frames, case);
    let noise = synthetic::noise();
    let cpu = gc::check_bits(&gc::cpu_group_check(&m, 2, 2, 16, &noise));
    for fault in [Fault::ReadBack, Fault::UploadRemap] {
        let failed = gc::with_fault(fault, || {
            let first = gc::group_check(&m, 2, 2, 16, &noise);
            // The upload buffer's re-map is reported after the check that
            // used it; the check after it finds the buffer unusable.
            let second = gc::group_check(&m, 2, 2, 16, &noise);
            first.and(second)
        });
        let e = failed.expect_err("a device fault must be an error");
        eprintln!("{fault:?}: {e}");
        let again = gc::group_check(&m, 2, 2, 16, &noise).expect("recovered");
        assert_eq!(gc::check_bits(&again), cpu, "{fault:?}: after the fault");
    }
}

/// A callback that goes unrun with a poll that wgpu stopped, for the read-back and for
/// the upload buffer: a lost device, which a render answers with a fresh one. On that
/// the check is the CPU's bit for bit.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_callback_lost_with_a_poll_is_a_lost_device() {
    let _turn = turn();
    // Once a process, and its answer is kept: before any fault.
    gc::self_test().expect("the device checks groups as the CPU does");
    let (frames, case) = group();
    let m = synthetic::views(&frames, case);
    let noise = synthetic::noise();
    let cpu = gc::check_bits(&gc::cpu_group_check(&m, 2, 2, 16, &noise));
    for fault in [Fault::ReadBackUntold, Fault::UploadUntold] {
        let failed = gc::with_fault(fault, || {
            let first = gc::group_check(&m, 2, 2, 16, &noise);
            first.and(gc::group_check(&m, 2, 2, 16, &noise))
        });
        let lost = strehl_gpu::device_lost();
        gc::release_slots();
        strehl_gpu::reset_after_loss();
        let e = failed.expect_err("the callback never came");
        assert!(e.starts_with(strehl_gpu::LOST_PREFIX), "{fault:?}: {e}");
        assert!(lost.is_some_and(|l| !l.graphics_error), "{fault:?}: {e}");
        let again = gc::group_check(&m, 2, 2, 16, &noise).expect("a fresh device");
        assert_eq!(gc::check_bits(&again), cpu, "{fault:?}: on a fresh device");
    }
}

/// A render lets its slots go when its checks end; the next check builds
/// one again with the same result.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn released_slots_are_rebuilt_with_the_same_result() {
    let _turn = turn();
    gc::set_idle_release(Duration::from_secs(60));
    let (frames, case) = group();
    let m = synthetic::views(&frames, case);
    let noise = synthetic::noise();
    let first = gc::check_bits(&gc::group_check(&m, 2, 2, 16, &noise).expect("device"));
    assert!(gc::slots_held() >= 1, "a check holds its slot afterwards");
    assert!(gc::release_slots() >= 1);
    assert_eq!(gc::slots_held(), 0);
    let again = gc::check_bits(&gc::group_check(&m, 2, 2, 16, &noise).expect("rebuilt"));
    assert_eq!(again, first);
    assert_eq!(gc::release_slots(), 1);
    assert_eq!(gc::release_slots(), 0, "nothing left to let go");
}

/// The slots are let go once no check has run for the idle time, and the
/// next check builds them again with the same result.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn idle_slots_are_released_and_rebuilt() {
    let _turn = turn();
    gc::set_idle_release(Duration::from_millis(300));
    let (frames, case) = group();
    let m = synthetic::views(&frames, case);
    let noise = synthetic::noise();
    let first = gc::check_bits(&gc::group_check(&m, 2, 2, 16, &noise).expect("device"));
    assert!(gc::slots_held() >= 1, "a check holds its slot afterwards");
    let deadline = Instant::now() + Duration::from_secs(10);
    while gc::slots_held() > 0 {
        assert!(
            Instant::now() < deadline,
            "the idle slots were never released"
        );
        std::thread::sleep(Duration::from_millis(50));
    }
    let again = gc::check_bits(&gc::group_check(&m, 2, 2, 16, &noise).expect("rebuilt"));
    assert_eq!(again, first);
    assert_eq!(
        first,
        gc::check_bits(&gc::cpu_group_check(&m, 2, 2, 16, &noise))
    );
}

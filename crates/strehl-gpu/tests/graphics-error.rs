//! X1 review: a validation error on a well device (a bug in this program's
//! use of it) is reported as a graphics error with its whole text, not as a
//! lost device, and every later wait returns it. Its own test binary: it
//! leaves the process's device flagged. Needs a Vulkan GPU with f64:
//! `cargo test -p strehl-gpu --test graphics-error -- --ignored --nocapture`.
use strehl_core::pyramid::{BandMerge, MergeConfig};

#[test]
#[ignore = "needs a Vulkan GPU with f64; flags the process's device"]
fn a_validation_error_on_a_well_device_is_a_graphics_error_with_its_text() {
    // Control: a fold on the well device builds, and nothing is flagged.
    let merge = BandMerge::new(64, 48, 4, MergeConfig::default());
    drop(strehl_gpu::GpuFold::new(&merge).expect("a well device"));
    assert!(strehl_gpu::device_lost().is_none());
    strehl_gpu::provoke_validation_error_for_test();
    let lost = strehl_gpu::device_lost().expect("the error is seen");
    eprintln!("reason: {}", lost.reason);
    assert!(
        lost.graphics_error,
        "a validation error with no loss: {lost:?}"
    );
    assert!(
        lost.reason.contains("Caused by"),
        "the whole text: {}",
        lost.reason
    );
    assert!(
        lost.reason.contains("write_buffer"),
        "the call named: {}",
        lost.reason
    );
}

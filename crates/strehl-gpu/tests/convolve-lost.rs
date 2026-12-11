//! X1 review: the device convolution on a device that became invalid after
//! the shared device was handed out (the window between `context::shared`'s
//! check and the convolution's first buffer) returns an error, never a panic,
//! so the restoration convolves on the CPU. `Device::destroy` makes that
//! window deterministic: wgpu reports a destroyed device only at its next
//! maintenance, so the lost flag is still clear when the convolution starts.
//! Its own test binary: it destroys the device for the whole process. Needs
//! a Vulkan GPU with f64:
//! `cargo test -p strehl-gpu --test convolve-lost -- --ignored --nocapture`.

#[test]
#[ignore = "needs a Vulkan GPU with f64; destroys the process's device"]
fn a_convolution_on_a_device_lost_under_it_is_an_error_not_a_panic() {
    let (w, h, radius) = (97usize, 61usize, 4usize);
    let side = 2 * radius + 1;
    let taps: Vec<f32> = (0..side * side).map(|i| (i % 5) as f32 * 0.01).collect();
    let src: Vec<f32> = (0..w * h).map(|i| (i % 13) as f32).collect();
    // Control: a well device convolves.
    strehl_gpu::convolve(&src, w, h, radius, &taps).expect("a well device convolves");
    strehl_gpu::lose_device_for_test();
    let r = std::panic::catch_unwind(|| strehl_gpu::convolve(&src, w, h, radius, &taps));
    let r = r.expect("no panic on a device lost under the convolution");
    let e = r.expect_err("a destroyed device convolves nothing");
    eprintln!("the convolution returned: {e}");
}

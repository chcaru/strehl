//! X1 step 4: the device's memory budget as `strehl_gpu::memory_room`
//! reads it. Needs a Vulkan GPU:
//! `cargo test -p strehl-gpu --test room -- --ignored --nocapture`.
use std::time::Duration;

/// A device of its own (not the fold's), to hold memory with.
fn own_device() -> (wgpu::Device, wgpu::Queue) {
    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::VULKAN;
    let instance = wgpu::Instance::new(descriptor);
    let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
        power_preference: wgpu::PowerPreference::HighPerformance,
        force_fallback_adapter: false,
        compatible_surface: None,
        apply_limit_buckets: false,
    }))
    .expect("an adapter");
    pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        label: Some("room-test-filler"),
        required_features: wgpu::Features::empty(),
        required_limits: adapter.limits(),
        experimental_features: wgpu::ExperimentalFeatures::disabled(),
        memory_hints: wgpu::MemoryHints::Performance,
        trace: wgpu::Trace::Off,
    }))
    .expect("a device")
}

/// `gib` GiB of device-local buffers, written so the driver commits them.
fn hold(device: &wgpu::Device, queue: &wgpu::Queue, gib: u64) -> Vec<wgpu::Buffer> {
    let piece = 1u64 << 30;
    let buffers: Vec<wgpu::Buffer> = (0..gib)
        .map(|_| {
            device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("room-test-filler"),
                size: piece,
                usage: wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            })
        })
        .collect();
    let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
    for b in &buffers {
        encoder.clear_buffer(b, 0, None);
    }
    queue.submit([encoder.finish()]);
    device
        .poll(wgpu::PollType::wait_indefinitely())
        .expect("filled");
    buffers
}

#[test]
#[ignore = "needs a Vulkan GPU"]
fn the_room_readout_sees_this_process_allocations() {
    let before = strehl_gpu::memory_room().expect("the backend reports a budget");
    eprintln!("before: {before:?}, free {} MB", before.free() >> 20);
    assert!(
        before.budget > 0 && before.budget <= before.heap,
        "{before:?}"
    );
    let (device, queue) = own_device();
    let held = hold(&device, &queue, 2);
    let during = strehl_gpu::memory_room().expect("a budget");
    eprintln!("holding 2 GiB: {during:?}, free {} MB", during.free() >> 20);
    // Control: the readout moves with an allocation it must see.
    assert!(
        during.used >= before.used + (3 << 29),
        "use rose by {} MB, not about 2048",
        (during.used.saturating_sub(before.used)) >> 20
    );
    drop(held);
    let _ = device.poll(wgpu::PollType::wait_indefinitely());
}

/// Not a check: holds `STREHL_TEST_FILL_GB` GiB of device memory for
/// `STREHL_TEST_FILL_SECS` seconds in this process, so that a render started
/// beside it meets a card another process has filled (X1's room check).
#[test]
#[ignore = "a tool: fills the card for a while"]
fn fill_the_card_for_a_room_check() {
    let Some(gib) = std::env::var("STREHL_TEST_FILL_GB")
        .ok()
        .and_then(|v| v.parse::<u64>().ok())
    else {
        return;
    };
    let secs = std::env::var("STREHL_TEST_FILL_SECS")
        .ok()
        .and_then(|v| v.parse::<u64>().ok())
        .unwrap_or(60);
    let (device, queue) = own_device();
    let held = hold(&device, &queue, gib);
    eprintln!("filler: holding {gib} GiB for {secs} s");
    std::thread::sleep(Duration::from_secs(secs));
    drop(held);
    let _ = device.poll(wgpu::PollType::wait_indefinitely());
    eprintln!("filler: released");
}

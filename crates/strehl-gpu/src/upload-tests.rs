//! The upload buffer's re-map, with another thread's poll holding the callback
//! that reports it. Needs a Vulkan GPU:
//! `cargo test -p strehl-gpu --lib upload_tests -- --ignored`.
use super::*;
use std::sync::atomic::{AtomicU8, Ordering};
use std::sync::mpsc::channel;
use std::time::{Duration, Instant};

fn device() -> (wgpu::Device, wgpu::Queue) {
    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::VULKAN;
    let adapter = pollster::block_on(wgpu::Instance::new(descriptor).request_adapter(
        &wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..Default::default()
        },
    ))
    .expect("an adapter");
    pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        label: Some("upload-test"),
        ..Default::default()
    }))
    .expect("a device")
}

fn buffer(device: &wgpu::Device, usage: wgpu::BufferUsages, mapped: bool) -> wgpu::Buffer {
    device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("upload-test"),
        size: 4096,
        usage,
        mapped_at_creation: mapped,
    })
}

/// The order of events is made, not hoped for. One poll of another thread
/// takes two callbacks: first a stranger's, which stays until it is let go,
/// then the upload buffer's. While it stays the buffer is mapped, and nobody
/// has said so. The next upload must wait for that word and then write.
#[test]
#[ignore = "needs a Vulkan GPU"]
fn an_upload_waits_for_a_callback_that_another_thread_holds() {
    // Other tests mark a device as lost for a moment.
    let _serial = lost::tests::SERIAL
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    let (device, queue) = device();
    let mut up = UploadSlot {
        buffer: buffer(
            &device,
            wgpu::BufferUsages::MAP_WRITE | wgpu::BufferUsages::COPY_SRC,
            true,
        ),
        copy: None,
        mapped: std::sync::Arc::new(AtomicU8::new(group_check::MAPPED)),
        asked: 0,
    };
    let dst = buffer(
        &device,
        wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::COPY_SRC,
        false,
    );
    let stranger = buffer(
        &device,
        wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
        false,
    );
    upload_frames(&device, &queue, &mut up, 4096, &[&[1u8; 4096]], &dst, 0).unwrap();
    let (entered, inside) = channel();
    let (let_go, held) = channel::<()>();
    stranger.slice(..).map_async(wgpu::MapMode::Read, move |_| {
        entered.send(()).unwrap();
        // Longer than any upload may take to give up in this test.
        let _ = held.recv_timeout(Duration::from_secs(20));
    });
    std::thread::scope(|s| {
        s.spawn(|| device.poll(wgpu::PollType::wait_indefinitely()));
        inside
            .recv_timeout(Duration::from_secs(20))
            .expect("the stranger's callback runs");
        let start = Instant::now();
        s.spawn(move || {
            std::thread::sleep(Duration::from_millis(300));
            let _ = let_go.send(());
        });
        let second = upload_frames(&device, &queue, &mut up, 4096, &[&[2u8; 4096]], &dst, 0);
        assert_eq!(second, Ok(()));
        assert!(
            start.elapsed() >= Duration::from_millis(250),
            "it did not wait"
        );
    });
    // What the second upload wrote is on the device.
    stranger.unmap();
    let mut encoder = device.create_command_encoder(&Default::default());
    encoder.copy_buffer_to_buffer(&dst, 0, &stranger, 0, 4096);
    let index = queue.submit([encoder.finish()]);
    stranger.slice(..).map_async(wgpu::MapMode::Read, |_| ());
    lost::wait(&device, Some(index), "upload test").unwrap();
    assert!(
        stranger
            .slice(..)
            .get_mapped_range()
            .unwrap()
            .iter()
            .all(|b| *b == 2)
    );
}

/// A re-map that failed stays an error, at once.
#[test]
#[ignore = "needs a Vulkan GPU"]
fn a_failed_re_map_is_still_an_error() {
    // Other tests mark a device as lost for a moment.
    let _serial = lost::tests::SERIAL
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    let (device, queue) = device();
    let mut up = UploadSlot {
        buffer: buffer(
            &device,
            wgpu::BufferUsages::MAP_WRITE | wgpu::BufferUsages::COPY_SRC,
            true,
        ),
        copy: None,
        mapped: std::sync::Arc::new(AtomicU8::new(group_check::FAILED)),
        asked: 0,
    };
    let dst = buffer(&device, wgpu::BufferUsages::COPY_DST, false);
    let said = upload_frames(&device, &queue, &mut up, 4096, &[&[1u8; 4096]], &dst, 0);
    assert_eq!(said, Err("GPU upload buffer was not re-mapped".into()));
    assert_eq!(up.mapped.load(Ordering::Acquire), group_check::FAILED);
}

/// A re-map whose callback never ran: an error, and only where wgpu stopped a poll since
/// it was asked for a lost device, which a render answers with a fresh one.
#[test]
#[ignore = "needs a Vulkan GPU"]
fn a_re_map_that_went_with_a_stopped_poll_is_a_lost_device() {
    let _serial = lost::tests::SERIAL
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    let (device, queue) = device();
    let dst = buffer(&device, wgpu::BufferUsages::COPY_DST, false);
    for stopped in [false, true] {
        let mut up = UploadSlot {
            buffer: buffer(
                &device,
                wgpu::BufferUsages::MAP_WRITE | wgpu::BufferUsages::COPY_SRC,
                true,
            ),
            copy: None,
            mapped: std::sync::Arc::new(AtomicU8::new(group_check::PENDING)),
            asked: lost::emptied(),
        };
        if stopped {
            lost::note_emptied();
        }
        let said = upload_frames(&device, &queue, &mut up, 4096, &[&[1u8; 4096]], &dst, 0);
        let lost = lost::device_lost();
        reset_after_loss();
        let said = said.expect_err("nobody said that it is mapped");
        assert_eq!(said.starts_with(lost::LOST_PREFIX), stopped, "{said}");
        assert_eq!(lost.is_some(), stopped, "{lost:?}");
    }
}

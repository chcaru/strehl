//! The admission maps' read-back, with another thread's poll holding the
//! callback that reports it. Needs a Vulkan GPU with f64:
//! `cargo test -p strehl-gpu --lib support_tests -- --ignored`.
use super::*;
use std::sync::mpsc::channel;
use std::time::{Duration, Instant};
use strehl_core::pyramid::{BandMerge, MergeConfig};

const SIZE: (usize, usize) = (64, 48);

/// One at a time with the tests that mark a device as lost, and no device of this
/// process is left behind: those tests count on there being none.
struct Alone(#[allow(dead_code)] std::sync::MutexGuard<'static, ()>);

impl Alone {
    fn new() -> Self {
        Self(
            lost::tests::SERIAL
                .lock()
                .unwrap_or_else(|e| e.into_inner()),
        )
    }
}

impl Drop for Alone {
    fn drop(&mut self) {
        lost::mark_current("the test is over".into());
        reset_after_loss();
    }
}

/// A fold of one frame whose admission maps are on their way back.
fn folded() -> GpuFold {
    let cfg = MergeConfig {
        bands: 3,
        ..Default::default()
    };
    let mut merge = BandMerge::new(SIZE.0, SIZE.1, 4, cfg);
    let mut gpu = GpuFold::new(&merge).expect("GPU fold");
    let lattices: Vec<(usize, usize)> = gpu
        .layout
        .sizes
        .iter()
        .map(|s| (s.width.min(8), s.height.min(8)))
        .collect();
    gpu.enable_support(&lattices).expect("lattices fit");
    let plane: Vec<f32> = (0..SIZE.0 * SIZE.1)
        .map(|i| (300 + (i * 37) % 200) as f32)
        .collect();
    let planes = [plane.as_slice(); 4];
    gpu.tag_support(7);
    gpu.add_frame(&mut merge, &planes, &vec![90.0; plane.len()], None);
    gpu
}

/// The order of events is made, not hoped for, as in `upload-tests.rs`: one
/// poll of another thread takes a stranger's callback, which stays until it is
/// let go, and then the maps'. While it stays the maps are there, and nobody has
/// said so. Collecting them must wait for that word.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn admission_maps_wait_for_a_callback_that_another_thread_holds() {
    let _alone = Alone::new();
    // First, for its polls run every callback of the device that is ready.
    let expected = folded().collect_support(true).expect("maps");
    let mut gpu = folded();
    let device = gpu.device.clone();
    let stranger = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("support-test"),
        size: 4096,
        usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let (entered, inside) = channel();
    let (let_go, held) = channel::<()>();
    stranger.slice(..).map_async(wgpu::MapMode::Read, move |_| {
        entered.send(()).unwrap();
        // Longer than the collection may take to give up in this test.
        let _ = held.recv_timeout(Duration::from_secs(20));
    });
    std::thread::scope(|s| {
        s.spawn(|| device.poll(wgpu::PollType::wait_indefinitely()));
        inside
            .recv_timeout(Duration::from_secs(20))
            .expect("the stranger's callback runs");
        for map in &gpu.support.as_ref().unwrap().pending {
            let state = map.state.load(std::sync::atomic::Ordering::Acquire);
            assert_eq!(state, group_check::PENDING, "a map's word was out before");
        }
        let start = Instant::now();
        s.spawn(move || {
            std::thread::sleep(Duration::from_millis(300));
            let _ = let_go.send(());
        });
        assert_eq!(gpu.collect_support(true), Ok(expected));
        assert!(
            start.elapsed() >= Duration::from_millis(250),
            "it did not wait"
        );
    });
}

/// A read-back that failed stays an error, at once.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_failed_read_back_is_still_an_error() {
    let _alone = Alone::new();
    let mut gpu = folded();
    let device = gpu.device.clone();
    lost::wait(&device, None, "support test").unwrap();
    let pending = &gpu.support.as_ref().unwrap().pending;
    group_check::settled(&device, &pending[0].state, pending[0].asked);
    pending[0]
        .state
        .store(group_check::FAILED, std::sync::atomic::Ordering::Release);
    let start = Instant::now();
    assert_eq!(
        gpu.collect_support(true),
        Err("GPU admission maps: read-back failed".into())
    );
    assert!(start.elapsed() < Duration::from_secs(1));
}

/// Maps whose callback never ran because wgpu stopped a poll are a lost device, at the
/// end and, once enough folds are behind them, before it: the rest does not pile up.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn maps_that_went_with_a_stopped_poll_are_a_lost_device() {
    let _alone = Alone::new();
    for wait in [true, false] {
        let mut gpu = folded();
        lost::wait(&gpu.device.clone(), None, "support test").unwrap();
        let support = gpu.support.as_mut().unwrap();
        let index = support.pending[0].index.clone();
        for tag in support.pending.len()..=SUPPORT_RING {
            // Folds behind it, whose maps are there.
            let buffer = gpu.device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("support-test"),
                size: support.pending[0].buffer.size(),
                usage: wgpu::BufferUsages::MAP_READ,
                mapped_at_creation: true,
            });
            support.pending.push_back(PendingSupport {
                tag,
                buffer,
                index: index.clone(),
                state: std::sync::Arc::new(group_check::MAPPED.into()),
                asked: 0,
            });
        }
        support.pending[0]
            .state
            .store(group_check::PENDING, std::sync::atomic::Ordering::Release);
        lost::note_emptied();
        let said = gpu.collect_support(wait);
        let lost = lost::device_lost();
        reset_after_loss();
        let said = said.expect_err("the first never came");
        assert!(said.starts_with(lost::LOST_PREFIX), "wait {wait}: {said}");
        assert!(lost.is_some(), "wait {wait}: {said}");
    }
}

//! Probe of the review of round 2: `collect_support` has the upload buffer's old race. Another thread's poll holds a
//! stranger's callback, and with it the one that says that the admission maps are there: every fold is done, the
//! buffer is mapped, and the last look says "a copy did not finish". Fails today; must pass after a mend.
//! Module of strehl-gpu's lib.rs; needs a card: `cargo test -p strehl-gpu --lib probe_drain -- --ignored`.
use super::*;
use std::sync::mpsc::channel;
use std::time::Duration;
use strehl_core::pyramid::{BandMerge, MergeConfig};

fn collected(held_for: Option<Duration>) -> Result<usize, String> {
    let (w, h) = (192usize, 128usize);
    let mut merge = BandMerge::new(w, h, 4, MergeConfig::default());
    let mut gpu = GpuFold::new(&merge).expect("GPU fold");
    let lattices: Vec<(usize, usize)> = merge.sizes().iter().map(|s| (s.width.min(24), s.height.min(16))).collect();
    gpu.enable_support(&lattices).unwrap();
    let planes: Vec<Vec<f32>> = (0..4).map(|c| (0..w * h).map(|i| (300 + (i * 37 + c * 11) % 400) as f32).collect()).collect();
    let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
    let var = vec![100.0f32; w * h];
    gpu.tag_support(7);
    gpu.add_frame(&mut merge, &refs, &var, None);
    let device = gpu.device.clone();
    let Some(held_for) = held_for else {
        return gpu.collect_support(true).map(|m| m.len());
    };
    let stranger = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("drain-probe"),
        size: 4096,
        usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let (entered, inside) = channel();
    let (let_go, held) = channel::<()>();
    stranger.slice(..).map_async(wgpu::MapMode::Read, move |_| {
        entered.send(()).unwrap();
        let _ = held.recv_timeout(Duration::from_secs(20));
    });
    std::thread::scope(|s| {
        s.spawn(|| device.poll(wgpu::PollType::wait_indefinitely()));
        inside.recv_timeout(Duration::from_secs(20)).expect("the stranger's callback runs");
        s.spawn(move || {
            std::thread::sleep(held_for);
            let _ = let_go.send(());
        });
        gpu.collect_support(true).map(|m| m.len())
    })
}

#[test]
#[ignore = "needs a Vulkan GPU"]
fn admission_maps_wait_for_a_callback_that_another_thread_holds() {
    let _serial = lost::tests::SERIAL.lock().unwrap_or_else(|e| e.into_inner());
    // The control: nobody holds it, the one fold's maps come back.
    assert_eq!(collected(None), Ok(1));
    assert_eq!(collected(Some(Duration::from_millis(300))), Ok(1));
}

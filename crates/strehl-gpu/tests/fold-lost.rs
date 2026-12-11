//! X1 (frontier plan 2026-12-10, section 8.5): the device destroyed in the
//! middle of a fold, from another thread while frames are being folded,
//! ends the fold within 5 s with a `GpuLost` error and no panic; a fresh
//! device then folds the same frames bit for bit as the CPU. Its own test
//! binary: it destroys the device for the whole process. Needs a Vulkan GPU
//! with f64:
//! `cargo test -p strehl-gpu --test fold-lost -- --ignored --nocapture`.
use std::time::{Duration, Instant};
use strehl_core::pyramid::{BandMerge, FrameWorkspace, MergeConfig, level_sizes};
use strehl_gpu::GpuFold;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 40) as f32 / (1u64 << 24) as f32
    }
}

fn frame(w: usize, h: usize, f: usize, rng: &mut Rng) -> Vec<Vec<f32>> {
    (0..4)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = ((i % w) as f32, (i / w) as f32);
                    let sharp = if (x as usize * 6 / w + f).is_multiple_of(6) {
                        1.0
                    } else {
                        0.15
                    };
                    let detail = 900.0 * sharp * ((x * 0.71 + c as f32).sin() * (y * 0.43).cos());
                    (300.0 + 40.0 * c as f32 + detail + (rng.next() - 0.5) * 30.0)
                        .round()
                        .max(0.0)
                })
                .collect()
        })
        .collect()
}

fn bits(v: &[Vec<f32>]) -> Vec<Vec<u32>> {
    v.iter()
        .map(|l| l.iter().map(|x| x.to_bits()).collect())
        .collect()
}

struct Case {
    w: usize,
    h: usize,
    cfg: MergeConfig,
    data: Vec<Vec<Vec<f32>>>,
}

const BETA: [f32; 4] = [0.41, 0.093, 0.021, 0.006];

fn inputs(planes: &[Vec<f32>]) -> (Vec<f32>, Vec<f32>) {
    let luma: Vec<f32> = planes[1]
        .iter()
        .zip(&planes[2])
        .map(|(a, b)| 0.5 * (a + b))
        .collect();
    let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
    (luma, var)
}

/// Fold every frame on a fresh fold, read it back and collapse it.
fn gpu_fold(case: &Case) -> Result<Vec<Vec<u32>>, String> {
    let mut merge = BandMerge::new(case.w, case.h, 4, case.cfg);
    let mut gpu = GpuFold::new(&merge)?;
    for planes in &case.data {
        let (_, var) = inputs(planes);
        let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        gpu.add_frame(&mut merge, &refs, &var, Some(&BETA));
    }
    gpu.finish_chunk(&mut merge)?;
    let sizes = level_sizes(case.w, case.h, case.cfg.bands);
    let mut ws = strehl_core::pyramid::Workspace::new(&sizes);
    Ok(bits(&merge.finish(&mut ws)))
}

#[test]
#[ignore = "needs a Vulkan GPU with f64; destroys the process's device"]
fn a_device_lost_mid_fold_ends_it_within_five_seconds_and_a_fresh_device_folds_again() {
    let (w, h) = (1600usize, 1067usize);
    let cfg = MergeConfig {
        bands: 7,
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x51F1_2026_1210);
    let case = Case {
        w,
        h,
        cfg,
        data: (0..24).map(|f| frame(w, h, f, &mut rng)).collect(),
    };
    // The CPU's answer, and the device's on a well device first.
    let mut cpu = BandMerge::new(w, h, 4, cfg);
    let mut fws = FrameWorkspace::new(&sizes, 4);
    for planes in &case.data {
        let (luma, var) = inputs(planes);
        let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        fws.next_frame();
        cpu.add_frame_with_gain(&refs, &luma, &var, Some(&BETA), &mut fws);
    }
    let mut ws = strehl_core::pyramid::Workspace::new(&sizes);
    let want = bits(&cpu.finish(&mut ws));
    assert_eq!(
        gpu_fold(&case).expect("a well device"),
        want,
        "control: the well device folds as the CPU"
    );
    assert!(strehl_gpu::device_lost().is_none());

    // The loss: another thread destroys the device while this one folds.
    let mut merge = BandMerge::new(w, h, 4, cfg);
    let mut gpu = GpuFold::new(&merge).expect("GPU fold");
    let killer = std::thread::spawn(|| {
        std::thread::sleep(Duration::from_millis(150));
        strehl_gpu::lose_device_for_test();
        Instant::now()
    });
    let folded = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        for (k, planes) in case.data.iter().enumerate() {
            let (_, var) = inputs(planes);
            let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
            gpu.add_frame(&mut merge, &refs, &var, Some(&BETA));
            if k == 5 {
                // Make sure the destroy lands before the fold's end.
                std::thread::sleep(Duration::from_millis(400));
            }
        }
        gpu.finish_chunk(&mut merge)
    }));
    let ended = Instant::now();
    let destroyed = killer.join().expect("the destroying thread");
    let result = folded.expect("no panic on a lost device");
    let e = result.expect_err("a fold on a destroyed device must fail");
    let after = ended.saturating_duration_since(destroyed);
    eprintln!(
        "fold ended {:.3} s after the destroy: {e}",
        after.as_secs_f64()
    );
    assert!(
        e.starts_with(strehl_gpu::LOST_PREFIX),
        "the error names the lost device: {e}"
    );
    assert!(
        after < Duration::from_secs(5),
        "ended {after:?} after the loss"
    );
    let lost = strehl_gpu::device_lost().expect("the flag is set");
    eprintln!("reason: {}", lost.reason);
    // A destroyed device's invalid buffers report validation errors; after
    // the loss they are the loss, not a graphics (programming) error.
    assert!(!lost.graphics_error, "{lost:?}");
    drop(gpu);

    // Every later wait on the lost device returns the loss, never a panic.
    let again = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| gpu_fold(&case)))
        .expect("no panic");
    assert!(again.is_err(), "the lost device folds nothing");

    // A fresh device after the reset folds bit for bit again.
    strehl_gpu::reset_after_loss();
    assert_eq!(
        gpu_fold(&case).expect("a fresh device"),
        want,
        "the fresh device folds as the CPU"
    );
    assert!(
        strehl_gpu::device_lost().is_none(),
        "the fresh device is well"
    );
}

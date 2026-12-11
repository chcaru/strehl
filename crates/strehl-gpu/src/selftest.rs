//! The device's own check before a render trusts it (round-2 plan stage Q0):
//! a small fold of synthetic frames through the device and through the CPU's
//! `BandMerge`, every accumulator and the collapsed output compared bit for
//! bit, four and twelve planes, two chunks each. What it guards against is a
//! driver or device whose arithmetic differs from the CPU's (flushed
//! subnormals, a fused multiply-add, an inexact division). Since survey 2's
//! E11 it also runs the device finish (the collapse the default four-shot
//! render does on the device) against `finish_with_report`. The fold's other
//! kernels are covered by the device tests of this crate.
//!
//! The verdict is kept beside the pipeline cache, keyed by adapter, driver
//! and the shader's words: a new driver or a changed shader is tested again.
use std::path::{Path, PathBuf};

use strehl_core::pyramid::{BandMerge, FrameWorkspace, MergeConfig, Workspace, level_sizes};

use crate::GpuFold;

struct Rng(u64);

impl Rng {
    fn next(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 40) as f32 / (1u64 << 24) as f32
    }
}

/// `planes` integer-valued planes as `(u16 - black).max(0)` gives them: a
/// scene whose sharp region moves with `f`, noise, and a flat third where the
/// soft-power numerator is subnormal (the case a flushing device gets wrong).
fn frame_of(planes: usize, w: usize, h: usize, f: usize, rng: &mut Rng) -> Vec<Vec<f32>> {
    (0..planes)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = ((i % w) as f32, (i / w) as f32);
                    let sharp = if (x as usize * 6 / w + f).is_multiple_of(6) {
                        1.0
                    } else {
                        0.15
                    };
                    let flat = x < w as f32 / 3.0;
                    let detail = if flat { 0.0 } else { 1.0 }
                        * 900.0
                        * sharp
                        * ((x * 0.71 + c as f32).sin() * (y * 0.43).cos());
                    let base = 300.0 + 40.0 * c as f32 + 200.0 * (x / w as f32);
                    let noise = (rng.next() - 0.5) * if flat { 60.0 } else { 30.0 };
                    (base + detail + noise).round().max(0.0)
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

fn snapshot(m: &mut BandMerge) -> Vec<Vec<Vec<u32>>> {
    let t = m.totals_mut();
    vec![
        bits(t.num),
        bits(t.usum),
        bits(t.den),
        bits(t.zmax),
        bits(t.zsum),
        bits(t.lsum),
        bits(t.esum),
        bits(t.lo),
        bits(t.hi),
    ]
}

/// One comparison: `planes` planes of `w x h`, `frames` frames per chunk.
fn compare(planes: usize, w: usize, h: usize, bands: usize, frames: usize) -> Result<(), String> {
    let cfg = MergeConfig {
        bands,
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x9E37_79B9_7F4A_7C15 ^ (w * 31 + planes) as u64);
    let data: Vec<Vec<Vec<f32>>> = (0..2 * frames)
        .map(|f| frame_of(planes, w, h, f, &mut rng))
        .collect();
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let mut cpu = BandMerge::new(w, h, planes, cfg);
    let mut gpu_merge = BandMerge::new(w, h, planes, cfg);
    let mut gpu = GpuFold::new(&gpu_merge)?;
    let mut fws = FrameWorkspace::new(&sizes, planes);
    for chunk in 0..2 {
        if chunk > 0 {
            cpu.reset_for_reuse();
            gpu_merge.reset_for_reuse();
        }
        for frame in &data[chunk * frames..(chunk + 1) * frames] {
            let luma: Vec<f32> = frame[1]
                .iter()
                .zip(&frame[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
            let refs: Vec<&[f32]> = frame.iter().map(Vec::as_slice).collect();
            fws.next_frame();
            cpu.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
            gpu.add_frame(&mut gpu_merge, &refs, &var, Some(&beta));
        }
        gpu.finish_chunk(&mut gpu_merge)?;
        if cpu.frames() != gpu_merge.frames() {
            return Err("frame counts differ".into());
        }
        let names = [
            "num", "usum", "den", "zmax", "zsum", "lsum", "esum", "lo", "hi",
        ];
        for ((x, y), name) in snapshot(&mut cpu)
            .iter()
            .zip(&snapshot(&mut gpu_merge))
            .zip(names)
        {
            if x != y {
                return Err(format!(
                    "{planes} planes {w}x{h}, chunk {chunk}: the device's {name} differs from the CPU's"
                ));
            }
        }
        let mut ws = Workspace::new(&sizes);
        if bits(&cpu.finish(&mut ws)) != bits(&gpu_merge.finish(&mut ws)) {
            return Err(format!(
                "{planes} planes {w}x{h}, chunk {chunk}: the collapsed output differs"
            ));
        }
    }
    Ok(())
}

/// The device finish (survey 2, E11): a fold of `frames` frames, then the
/// device's collapse of it (`finish_chunk_partial`, the null-window
/// remainder, `finish_planes`) against the CPU's `finish_with_report`: the
/// finished planes bit for bit, the ensemble report and the averaged
/// fraction. The default four-shot render finishes on the device.
fn compare_finish(
    planes: usize,
    w: usize,
    h: usize,
    bands: usize,
    frames: usize,
) -> Result<(), String> {
    let cfg = MergeConfig {
        bands,
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x5EED_F1A1_2026_1206 ^ (w * 31 + planes) as u64);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let mut cpu = BandMerge::new(w, h, planes, cfg);
    let mut counter = BandMerge::new(w, h, planes, cfg);
    let mut gpu = GpuFold::new(&counter)?;
    counter.release_external_totals();
    let mut fws = FrameWorkspace::new(&sizes, planes);
    for f in 0..frames {
        let data = frame_of(planes, w, h, f, &mut rng);
        let luma: Vec<f32> = data[1]
            .iter()
            .zip(&data[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        fws.next_frame();
        cpu.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        gpu.add_frame(&mut counter, &refs, &var, Some(&beta));
    }
    let mut m = BandMerge::new_device_finish(w, h, planes, cfg, true);
    gpu.finish_chunk_partial(&mut m)?;
    m.absorb_external_remainder(&counter, &gpu.null_levels(), true);
    let plan = m.finish_plan();
    let device = gpu
        .finish_planes(&plan)
        .map_err(|e| format!("the device finish failed: {e}"))?;
    let mut ws = Workspace::new(&sizes);
    let (host, report) = cpu.clone().finish_with_report(&mut ws);
    if bits(&host) != bits(&device) {
        return Err(format!(
            "{planes} planes {w}x{h}: the device finish's planes differ from the CPU's"
        ));
    }
    if report != plan.report {
        return Err(format!(
            "{planes} planes {w}x{h}: the device finish's ensemble report differs"
        ));
    }
    if cpu.averaged_fraction() != m.averaged_fraction() {
        return Err(format!(
            "{planes} planes {w}x{h}: the device finish's averaged fraction differs"
        ));
    }
    Ok(())
}

/// The verdict file for this adapter, driver and shader under `dir`. The
/// `2` is the test's scope: a device that passed the fold alone is tested
/// again for the device finish.
fn verdict_file(dir: &Path) -> Option<PathBuf> {
    let key = crate::context::self_test_key()?;
    Some(dir.join(format!("selftest2-{key}.ok")))
}

/// Whether the device folds exactly as the CPU does, tested now or recorded
/// under `dir` for this adapter, driver and shader. `Err` says why not (no
/// device, or the first difference found). About a tenth of a second when it
/// runs.
pub fn self_test(dir: Option<&Path>) -> Result<(), String> {
    let file = dir.and_then(verdict_file);
    if file.as_ref().is_some_and(|f| f.exists()) {
        return Ok(());
    }
    compare(4, 193, 131, 5, 4)?;
    compare(12, 97, 71, 4, 3)?;
    compare_finish(12, 257, 190, 6, 7)?;
    if let Some(f) = file {
        if let Some(parent) = f.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        let _ = std::fs::write(&f, b"bit-identical\n");
        crate::context::remove_siblings(&f);
    }
    Ok(())
}

//! The device's own check before a render trusts it (round-2 plan stage Q0):
//! a small fold of synthetic frames through the device and through the CPU's
//! `BandMerge`, every accumulator and the collapsed output compared bit for
//! bit, four and twelve planes, two chunks each. What it guards against is a
//! driver or device whose arithmetic differs from the CPU's (flushed
//! subnormals, a fused multiply-add, an inexact division). Since survey 2's
//! E11 it also runs the device finish (the collapse the default four-shot
//! render does on the device) against `finish_with_report`. A fold with the
//! rule of relative evidence asks a second test ([`self_test_relative`]), with
//! a verdict of its own: without the rule nothing of it runs, and a device that
//! only fails the rule still folds. The fold's other kernels are covered by the
//! device tests of this crate.
//!
//! The verdict is kept beside the pipeline cache, keyed by adapter, driver
//! and the shader's words: a new driver or a changed shader is tested again.
use std::path::{Path, PathBuf};

use strehl_core::pyramid::{
    BandMerge, FrameWorkspace, MergeConfig, RelativeEvidence, Workspace, level_sizes,
};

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

/// A frame for the rule of relative evidence: [`frame_of`]'s, but every third
/// one is out of focus. It has a broad bright wave of its own and no fine
/// detail, so the coarse levels choose it where another frame is sharp.
fn frame_or_haze(planes: usize, w: usize, h: usize, f: usize, rng: &mut Rng) -> Vec<Vec<f32>> {
    let mut data = frame_of(planes, w, h, f, rng);
    if f % 3 == 2 {
        for (c, plane) in data.iter_mut().enumerate() {
            for (i, v) in plane.iter_mut().enumerate() {
                let (x, y) = ((i % w) as f32, (i / w) as f32);
                let wave = ((x + 5.0 * f as f32) * 0.21).sin() * (y * 0.17).cos();
                *v = (2200.0 + 60.0 * c as f32 + 1700.0 * wave).round();
            }
        }
    }
    data
}

/// Another frame for the rule: tiles of 32 px over a ground of `ground` DN, each
/// flat, noisy, finely textured by an amount of its own over five decades, or
/// with a coarse wave only, and a light far over the rest. The first column of
/// tiles is as rough in every frame, so that none of them stands out there.
/// Together they have what [`frame_or_haze`] has not: places where the ensemble's gate holds
/// the selection back while the rule acts, and frames without any fine evidence
/// that decide where the rule is half ramped in.
fn frame_of_tiles(planes: usize, w: usize, h: usize, ground: f32, rng: &mut Rng) -> Vec<Vec<f32>> {
    let across = w.div_ceil(32);
    let tiles: Vec<(u32, f32, f32)> = (0..across * h.div_ceil(32))
        .map(|_| {
            let amount = 10f32.powf(5.0 * rng.next() - 1.0);
            let kind = (rng.next() * 4.0) as u32;
            (
                kind,
                if kind == 1 { 20.0 } else { amount },
                rng.next() * 6.0,
            )
        })
        .collect();
    let (lx, ly) = (rng.next() * w as f32, rng.next() * h as f32);
    let (wide, bright) = (1.0 + 12.0 * rng.next(), 60_000.0 * rng.next());
    (0..planes)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = ((i % w) as f32, (i / w) as f32);
                    let (kind, amount, phase) = match i % w / 32 {
                        0 => (1, 60.0, 0.0),
                        column => tiles[i / w / 32 * across + column],
                    };
                    let detail = match kind {
                        0 => 0.0,
                        1 => amount * (rng.next() - 0.5),
                        2 => amount * (x * 2.3 + phase + c as f32).sin() * (y * 1.9).cos(),
                        _ => 0.2 * amount * ((x + 3.0 * phase) * 0.09).sin() * (y * 0.11).cos(),
                    };
                    let far = ((x - lx).powi(2) + (y - ly).powi(2)) / (wide * wide);
                    let v = (ground + detail + bright * (-0.5 * far).exp()).max(0.0);
                    // In steps of 1/256 DN: the light's far tail would else be
                    // subnormal, which no photosite gives and a device may take
                    // for 0, with the rule or without.
                    (v * 256.0).round() / 256.0
                })
                .collect()
        })
        .collect()
}

/// One made stack for the rule.
#[derive(Clone, Copy)]
struct Made {
    planes: usize,
    size: [usize; 2],
    bands: usize,
    frames: usize,
    /// Frames of [`frame_of_tiles`] over this ground, or of [`frame_or_haze`]. A
    /// ground under 0 is black taken off too far: some light is negative there.
    tiles: Option<f32>,
    /// With the rule's contrast floor.
    floor: bool,
    /// The finest level the rule acts on.
    finest: usize,
}

/// The stacks [`self_test_relative`] folds.
const MADE: [Made; 8] = [
    Made {
        planes: 12,
        size: [161, 122],
        bands: 5,
        frames: 8,
        tiles: None,
        floor: false,
        finest: 2,
    },
    Made {
        planes: 4,
        size: [97, 74],
        bands: 4,
        frames: 6,
        tiles: None,
        floor: false,
        finest: 2,
    },
    Made {
        planes: 12,
        size: [193, 161],
        bands: 5,
        frames: 9,
        tiles: Some(100.0),
        floor: false,
        finest: 2,
    },
    Made {
        planes: 12,
        size: [193, 161],
        bands: 5,
        frames: 9,
        tiles: Some(100.0),
        floor: true,
        finest: 2,
    },
    // On black, where the floor's least light and least noise unit count.
    Made {
        planes: 4,
        size: [161, 129],
        bands: 4,
        frames: 8,
        tiles: Some(0.0),
        floor: true,
        finest: 2,
    },
    Made {
        planes: 4,
        size: [129, 97],
        bands: 4,
        frames: 6,
        tiles: Some(-40.0),
        floor: true,
        finest: 2,
    },
    // From level 1, whose slots take two parts to be joined.
    Made {
        planes: 12,
        size: [161, 161],
        bands: 5,
        frames: 9,
        tiles: Some(100.0),
        floor: true,
        finest: 1,
    },
    Made {
        planes: 4,
        size: [129, 97],
        bands: 4,
        frames: 6,
        tiles: Some(100.0),
        floor: false,
        finest: 1,
    },
];

/// Finished planes as bits: of each half, then of the two joined.
type Finished = Vec<Vec<Vec<u32>>>;

impl Made {
    /// The merge of this stack, with the rule or without it.
    fn config(&self, on: bool) -> MergeConfig {
        let rule = RelativeEvidence {
            finest: self.finest,
            ..if self.floor {
                RelativeEvidence::with_floor()
            } else {
                RelativeEvidence::reviewed()
            }
        };
        MergeConfig {
            bands: self.bands,
            relative_evidence: on.then_some(rule),
            ..Default::default()
        }
    }

    fn rng(&self) -> Rng {
        Rng(0x5EED_2026_1222_C025 ^ (self.size[0] * 31 + self.planes) as u64)
    }

    /// Frame `f`'s `(planes, luma, variance)`.
    fn frame(&self, f: usize, rng: &mut Rng) -> (Vec<Vec<f32>>, Vec<f32>, Vec<f32>) {
        let [w, h] = self.size;
        let (data, read) = match self.tiles {
            None => (frame_or_haze(self.planes, w, h, f, rng), 7.0),
            // A noise under the least unit where the ground is black.
            Some(ground) => {
                let mut data = frame_of_tiles(self.planes, w, h, ground.max(0.0), rng);
                for v in data.iter_mut().flatten() {
                    *v += ground.min(0.0);
                }
                (data, if ground > 0.0 { 7.0 } else { 0.5 })
            }
        };
        let luma: Vec<f32> = data[1]
            .iter()
            .zip(&data[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var = luma.iter().map(|l| 0.05 * l.max(0.0) + read).collect();
        (data, luma, var)
    }

    /// The CPU's half-stacks, nothing finished yet.
    fn halves(&self, cfg: MergeConfig) -> [BandMerge; 2] {
        let [w, h] = self.size;
        let mut rng = self.rng();
        let mut halves = [0, 1].map(|_| BandMerge::new(w, h, self.planes, cfg));
        let mut fws = FrameWorkspace::new(&level_sizes(w, h, cfg.bands), self.planes);
        for f in 0..self.frames {
            let (data, luma, var) = self.frame(f, &mut rng);
            let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
            fws.next_frame();
            let beta = relative_beta(f);
            halves[f % 2].add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        }
        halves
    }
}

/// Frame `f`'s band gains. Each frame has its own, as the render measures them, or
/// a device that took another frame's would pass.
fn relative_beta(f: usize) -> [f32; 4] {
    [0.41, 0.093, 0.021, 0.006].map(|b| b * (1.0 + 0.11 * f as f32))
}

/// Each half's planes under one greatest evidence, then those of both joined.
fn relative_finished([mut a, mut b]: [BandMerge; 2]) -> Finished {
    let mut ws = Workspace::new(a.sizes());
    a.share_relative_evidence(&mut b);
    let mut out = vec![bits(&a.finish(&mut ws)), bits(&b.finish(&mut ws))];
    a.absorb(&b);
    out.push(bits(&a.finish(&mut ws)));
    out
}

/// The rule of relative evidence (`strehl_core::evidence_slots`) as a render
/// with it folds and finishes: two half-stacks on the device, one greatest
/// evidence for both, each half's device finish, the two joined and finished;
/// every finished plane against the CPU's, bit for bit.
fn compare_relative(made: &Made) -> Result<(), String> {
    let (planes, [w, h]) = (made.planes, made.size);
    let cfg = made.config(true);
    let host = relative_finished(made.halves(cfg));
    let mut counter = [0, 1].map(|_| BandMerge::new(w, h, planes, cfg));
    let mut gpu = GpuFold::new(&counter[0])?;
    gpu.add_second_accumulator()?;
    for c in &mut counter {
        c.release_external_totals();
    }
    let mut rng = made.rng();
    for f in 0..made.frames {
        let (data, _, var) = made.frame(f, &mut rng);
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        gpu.select_accumulator(f % 2);
        let beta = relative_beta(f);
        gpu.add_frame(&mut counter[f % 2], &refs, &var, Some(&beta));
    }
    let mut merges = Vec::new();
    for (half, counter) in counter.iter().enumerate() {
        let mut m = BandMerge::new_device_finish(w, h, planes, cfg, true);
        gpu.select_accumulator(half);
        gpu.finish_chunk_partial(&mut m)?;
        m.absorb_external_remainder(counter, &gpu.null_levels(), true);
        merges.push(m);
    }
    gpu.share_relative_evidence()?;
    let check = |gpu: &mut GpuFold, at: usize, m: &BandMerge, what: &str| {
        gpu.select_accumulator(at % 2);
        let device = gpu
            .finish_planes(&m.finish_plan())
            .map_err(|e| format!("the device finish failed: {e}"))?;
        if bits(&device) != host[at] {
            return Err(format!(
                "{planes} planes {w}x{h}{}: {what} under the rule of relative evidence differs from \
                 the CPU's",
                if made.floor { ", contrast floor" } else { "" }
            ));
        }
        Ok(())
    };
    check(&mut gpu, 0, &merges[0], "the first half")?;
    check(&mut gpu, 1, &merges[1], "the second half")?;
    let odd = merges.pop().ok_or("no second half")?;
    let mut even = merges.pop().ok_or("no first half")?;
    gpu.absorb_second_accumulator()?;
    even.absorb_device_finish(&odd);
    check(&mut gpu, 2, &even, "the whole")
}

/// The verdict file of the test `scope` for this adapter, driver and shader
/// under `dir`. The `2` in [`FOLD`] is that test's scope: a device that passed
/// the fold alone is tested again for the device finish.
fn verdict_file(dir: &Path, scope: &str) -> Option<PathBuf> {
    let key = crate::context::self_test_key()?;
    Some(dir.join(format!("{scope}-{key}.ok")))
}

/// Whether the device folds exactly as the CPU does, tested now or recorded
/// under `dir` for this adapter, driver and shader. `Err` says why not (no
/// device, or the first difference found). About a tenth of a second when it
/// runs.
pub fn self_test(dir: Option<&Path>) -> Result<(), String> {
    once(dir, FOLD, || {
        compare(4, 193, 131, 5, 4)?;
        compare(12, 97, 71, 4, 3)?;
        compare_finish(12, 257, 190, 6, 7)
    })
}

/// [`self_test`]'s counterpart for a fold with the rule of relative evidence:
/// two half-stacks folded and finished with it on the device and on the CPU, with
/// its contrast floor and without, whichever of them the render asks for.
/// To be asked beside [`self_test`], and only for such a fold.
pub fn self_test_relative(dir: Option<&Path>) -> Result<(), String> {
    once(dir, RELATIVE, || MADE.iter().try_for_each(compare_relative))
}

const FOLD: &str = "selftest2";
const RELATIVE: &str = "selftest-relative4";

fn once(
    dir: Option<&Path>,
    scope: &str,
    test: impl FnOnce() -> Result<(), String>,
) -> Result<(), String> {
    let file = dir.and_then(|d| verdict_file(d, scope));
    if file.as_ref().is_some_and(|f| f.exists()) {
        return Ok(());
    }
    test()?;
    if let Some(f) = file {
        if let Some(parent) = f.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        let _ = std::fs::write(&f, b"bit-identical\n");
        crate::context::remove_siblings(&f);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use strehl_core::evidence_slots::{LEAST_EVIDENCE, SLOTS};

    /// The made frames reach what they are made for, or a device that got the
    /// rule wrong would pass: places where the rule acts, sums in its tail, and
    /// another picture without it, for each half and for the whole.
    #[test]
    fn the_rule_acts_on_the_self_tests_frames() {
        for made in &MADE {
            let (planes, halves) = (made.planes, made.halves(made.config(true)));
            let gate = halves[0].config().gate;
            let (mut acts, mut tail) = (0, 0);
            for m in &halves {
                for [greatest, sums] in m.relative_evidence_kept() {
                    let each = sums.len() / greatest.len();
                    for (g, sums) in greatest.iter().zip(sums.chunks_exact(each)) {
                        let on = *g > 1.4 * gate;
                        acts += usize::from(on);
                        tail += usize::from(on && sums[(SLOTS - 1) * (1 + planes)] > 0.0);
                    }
                }
            }
            assert!(acts > 100 && tail > 50, "{planes} planes: {acts} {tail}");
            let plain = made.halves(made.config(false));
            let (with, without) = (relative_finished(halves), relative_finished(plain));
            for (a, b) in with.iter().zip(&without) {
                assert_ne!(a, b, "{planes} planes: the rule changed nothing");
            }
        }
    }

    /// The tiles reach what the review of candidate 25 found the first frames did
    /// not: a selection the ensemble holds back where the rule acts, and frames of
    /// no more than the least evidence with weight where the rule is half ramped
    /// in. With the floor also evidence it lets in in part, and none. The stacks on
    /// black are there for the floor alone.
    #[test]
    fn the_tiles_reach_the_blend_the_least_evidence_and_the_floor() {
        for made in MADE.iter().filter(|m| m.tiles.is_some()) {
            let (planes, [w, h]) = (made.planes, made.size);
            let on = made.config(true);
            let halves = made.halves(on);
            let ramped = |g: f32| ((g / on.gate - 0.7) / 0.7).clamp(0.0, 1.0);
            let mut held_back = 0;
            for m in &halves {
                let plan = m.finish_plan();
                let kept = m.relative_evidence_kept();
                for (k, [greatest, _]) in m.relative_evidence_levels().zip(kept) {
                    let blend = plan.blends[k].as_deref().expect("a blend map");
                    let both = greatest.iter().zip(blend);
                    held_back += both.filter(|(g, b)| ramped(**g) > 0.0 && **b < 1.0).count();
                }
            }
            // Each frame alone gives its own evidence and weight at every place.
            let alone = |cfg: MergeConfig| -> Vec<BandMerge> {
                let (mut rng, sizes) = (made.rng(), level_sizes(w, h, cfg.bands));
                let mut fws = FrameWorkspace::new(&sizes, planes);
                let one = |f: usize| {
                    let (data, luma, var) = made.frame(f, &mut rng);
                    let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
                    let mut m = BandMerge::new(w, h, planes, cfg);
                    fws.next_frame();
                    let beta = relative_beta(f);
                    m.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
                    m
                };
                (0..made.frames).map(one).collect()
            };
            let frames = alone(on);
            let mut least = 0;
            for (f, m) in frames.iter().enumerate() {
                let theirs = halves[f % 2].relative_evidence_kept();
                for ([own, sums], [greatest, _]) in m.relative_evidence_kept().iter().zip(theirs) {
                    let each = sums.len() / own.len();
                    for ((e, g), sums) in own.iter().zip(greatest).zip(sums.chunks_exact(each)) {
                        let weighs = sums.iter().step_by(1 + planes).any(|w| *w > 0.0);
                        let half = ramped(*g) > 0.0 && ramped(*g) < 1.0;
                        least += usize::from(half && weighs && *e == LEAST_EVIDENCE);
                    }
                }
            }
            println!("{planes} planes: {held_back} held back, {least} of the least evidence");
            assert!(
                made.tiles <= Some(0.0) || held_back > 50 && least > 50,
                "{planes} planes: {held_back} held back, {least} of the least evidence"
            );
            if made.floor {
                let open = alone(MergeConfig {
                    relative_evidence: Some(RelativeEvidence::reviewed()),
                    ..on
                });
                let (mut part, mut none) = (0, 0);
                for (a, b) in open.iter().zip(&frames) {
                    let (a, b) = (a.relative_evidence_kept(), b.relative_evidence_kept());
                    for ([open, _], [held, _]) in a.iter().zip(&b) {
                        for (e, held) in open.iter().zip(*held).filter(|(e, _)| **e > on.gate) {
                            part += usize::from(held < e && *held > LEAST_EVIDENCE);
                            none += usize::from(*held == LEAST_EVIDENCE);
                        }
                    }
                }
                println!("{planes} planes: let in in part {part}, not at all {none}");
                assert!(part > 50 && none > 50, "{planes} planes: {part} {none}");
            }
        }
    }
}

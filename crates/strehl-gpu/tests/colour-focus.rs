//! F3 (moved colours) on the device against the CPU fold, bit for bit: a
//! colour folded with a mix of earlier frames' green weights (more than eight
//! terms on the last frame, so `ring_mix` continues), two half-stacks
//! sharing one ring, the totals, the device finish and the absorbed whole.
//! Needs a Vulkan GPU with f64, so it is ignored by default.
use std::sync::{Arc, Mutex};

use strehl_core::pyramid::{
    BandMerge, ColourMix, FrameWorkspace, MergeConfig, SITE_LIFT_SLOTS, WeightRing, Workspace,
    level_sizes,
};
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
    (0..12)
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

const SLOTS: usize = 10;

/// Red reads the last two frames' green; on the last frame, every slot
/// (ten terms). Blue, when moved, reads its own frame.
fn mix(j: usize, last: usize, colours: usize) -> ColourMix {
    let red: Vec<(usize, f32)> = if j == last {
        (j + 1 - SLOTS..=j)
            .map(|i| (i, 0.1 + 0.01 * i as f32))
            .collect()
    } else {
        (j.saturating_sub(2)..j)
            .map(|i| (i, if i + 2 == j { 0.3 } else { 0.7 }))
            .collect()
    };
    let mut terms = vec![red];
    if colours > 1 {
        terms.push(vec![(j, 1.0)]);
    }
    ColourMix { write: j, terms }
}

fn snapshot(m: &mut BandMerge) -> Vec<Vec<Vec<u32>>> {
    let t = m.totals_mut();
    vec![bits(t.num), bits(t.usum), bits(t.den), bits(t.cden)]
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn moved_colours_fold_bit_identically_on_the_device() {
    for (lift, colours) in [(true, 1), (false, 1), (true, 2)] {
        moved(lift, colours);
    }
}

fn moved(lift: bool, colours: usize) {
    let (w, h, frames) = (257usize, 190usize, 12usize);
    let cfg = MergeConfig {
        bands: 6,
        ..Default::default()
    };
    let what = format!("lift {lift}, {colours} colours");
    let moved_planes: Vec<[usize; 4]> =
        [SITE_LIFT_SLOTS[0], SITE_LIFT_SLOTS[2]][..colours].to_vec();
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x0F3C_0102_2026_1213);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let new = || {
        BandMerge::new(w, h, 12, cfg)
            .with_site_lift(lift)
            .with_colour_planes(&moved_planes)
    };
    let ring = Arc::new(Mutex::new(WeightRing::new(&sizes, SLOTS)));
    let mut cpu = [new(), new()];
    for m in &mut cpu {
        m.set_colour_ring(ring.clone());
    }
    let mut counter = [new(), new()];
    let mut gpu = GpuFold::with_bank_limit(&counter[0], 2_000_000).expect("GPU fold");
    gpu.add_second_accumulator().expect("second accumulator");
    gpu.enable_colour(SLOTS).expect("the ring");
    for c in &mut counter {
        c.release_external_totals();
    }
    let mut fws = FrameWorkspace::new(&sizes, 12);
    for f in 0..frames {
        let data = frame(w, h, f, &mut rng);
        let luma: Vec<f32> = data[1]
            .iter()
            .zip(&data[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        let half = f % 2;
        fws.next_frame();
        cpu[half].set_colour_mix(mix(f, frames - 1, colours));
        cpu[half].add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        gpu.select_accumulator(half);
        gpu.set_colour_mix(mix(f, frames - 1, colours));
        gpu.add_frame(&mut counter[half], &refs, &var, Some(&beta));
    }
    let mut ws = Workspace::new(&sizes);
    let mut partial: Vec<BandMerge> = Vec::new();
    for half in 0..2 {
        // Every total, read back whole.
        let mut total = new();
        gpu.select_accumulator(half);
        gpu.finish_chunk(&mut total).expect("read the chunk back");
        total.absorb_external_remainder(&counter[half], &gpu.null_levels(), true);
        for (i, (x, y)) in snapshot(&mut cpu[half])
            .iter()
            .zip(&snapshot(&mut total))
            .enumerate()
        {
            assert!(x == y, "{what}, half {half}: total {i} differs");
        }
        // The device finish.
        let mut m = BandMerge::new_device_finish(w, h, 12, cfg, false)
            .with_site_lift(lift)
            .with_colour_planes(&moved_planes);
        gpu.finish_chunk_partial(&mut m).expect("read back");
        m.absorb_external_remainder(&counter[half], &gpu.null_levels(), true);
        let plan = m.finish_plan();
        let device = gpu.finish_planes(&plan).expect("device finish");
        let host = cpu[half].clone().finish(&mut ws);
        assert_eq!(
            bits(&host),
            bits(&device),
            "{what}, half {half}: finished planes"
        );
        partial.push(m);
    }
    let odd = partial.pop().expect("odd");
    let mut even = partial.pop().expect("even");
    gpu.absorb_second_accumulator().expect("device absorb");
    even.absorb_device_finish(&odd);
    let [mut a, b] = cpu;
    a.absorb(&b);
    let device = gpu
        .finish_planes(&even.finish_plan())
        .expect("device finish of the whole");
    assert_eq!(
        bits(&a.finish(&mut ws)),
        bits(&device),
        "{what}: absorbed whole"
    );
}

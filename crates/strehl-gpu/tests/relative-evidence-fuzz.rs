//! Review of qf-hazerule: the rule of relative evidence on the device against
//! the CPU, bit for bit, on made stacks of many shapes. Written by the reviewer
//! and not from the lane's own test: random sizes, halves of unequal length,
//! planes with no detail at all, lights far over the rest, places where every
//! coarse weight is 0. Needs a Vulkan GPU with f64:
//! `cargo test -p strehl-gpu --test relative-evidence-fuzz -- --ignored`.
use strehl_core::evidence_slots::ContrastFloor;
use strehl_core::pyramid::{
    BandMerge, FrameWorkspace, MergeConfig, RelativeEvidence, Workspace, level_sizes,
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

    fn upto(&mut self, n: usize) -> usize {
        ((self.next() * n as f32) as usize).min(n - 1)
    }
}

fn bits(v: &[Vec<f32>]) -> Vec<Vec<u32>> {
    v.iter()
        .map(|p| p.iter().map(|x| x.to_bits()).collect())
        .collect()
}

fn kept(m: &BandMerge) -> Vec<Vec<u32>> {
    m.relative_evidence_kept()
        .iter()
        .flat_map(|l| l.iter().map(|v| v.iter().map(|x| x.to_bits()).collect()))
        .collect()
}

/// One frame: tiles of 32 px, each flat, noisy, finely textured by an amount of
/// its own over five decades, or with a coarse wave only; and a few lights.
/// `ground` is the light under all of it.
fn frame(planes: usize, w: usize, h: usize, ground: f32, rng: &mut Rng) -> Vec<Vec<f32>> {
    let (tw, th) = (w.div_ceil(32), h.div_ceil(32));
    let tiles: Vec<(usize, f32, f32)> = (0..tw * th)
        .map(|_| {
            let amount = 10f32.powf(5.0 * rng.next() - 1.0);
            (rng.upto(4), amount, rng.next() * 6.0)
        })
        .collect();
    let lights: Vec<(f32, f32, f32, f32)> = (0..rng.upto(4))
        .map(|_| {
            let at = (rng.next() * w as f32, rng.next() * h as f32);
            (at.0, at.1, 1.0 + 12.0 * rng.next(), 60_000.0 * rng.next())
        })
        .collect();
    let empty = rng.upto(5) == 0;
    (0..planes)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = (i % w, i / w);
                    if empty {
                        return ground;
                    }
                    let (kind, amount, phase) = tiles[y / 32 * tw + x / 32];
                    let (fx, fy) = (x as f32, y as f32);
                    let detail = match kind {
                        0 => 0.0,
                        1 => 20.0 * (rng.next() - 0.5),
                        2 => amount * (fx * 2.3 + phase + c as f32).sin() * (fy * 1.9).cos(),
                        _ => 0.2 * amount * ((fx + 3.0 * phase) * 0.09).sin() * (fy * 0.11).cos(),
                    };
                    let glow: f32 = lights
                        .iter()
                        .map(|(lx, ly, r, a)| {
                            let d = ((fx - lx).powi(2) + (fy - ly).powi(2)) / (r * r);
                            a * (-0.5 * d).exp()
                        })
                        .sum();
                    (ground + detail + glow).max(0.0)
                })
                .collect()
        })
        .collect()
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_rule_is_bit_identical_on_many_made_stacks() {
    many_made_stacks(false);
}

/// With the contrast floor, its numbers drawn for each stack; on a ground of 0
/// DN, with values under 0 as black taken off can leave them, with frames that
/// are 0 but for one photosite, and with a noise under the least noise unit.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_rule_with_a_contrast_floor_is_bit_identical_on_many_made_stacks() {
    many_made_stacks(true);
}

fn many_made_stacks(floor: bool) {
    // Counted over all stacks, so that the inputs reach what they are for.
    let mut ruled = 0usize;
    let mut no_weight = 0usize;
    let mut uneven = 0usize;
    let mut from_one = 0usize;
    for seed in 1..=24u64 {
        let mut rng = Rng(0x9E37_79B9_7F4A_7C15u64.wrapping_mul(seed) | 1);
        let planes = if seed % 3 == 0 { 4 } else { 12 };
        let (w, h) = (70 + rng.upto(330), 70 + rng.upto(260));
        let coarsest = [None, None, Some(2), Some(4)][rng.upto(4)];
        let mut own = Rng(0xF100_0A5E_2026_1223u64.wrapping_mul(seed) | 1);
        let contrast = floor.then(|| {
            let least = 0.1 * f64::from(own.next());
            ContrastFloor::new(least, least + 0.002 + 0.2 * f64::from(own.next()))
        });
        let finest = 1 + own.upto(2);
        from_one += usize::from(finest == 1);
        let (ground, read) = if floor {
            ([300.0, 0.0, 2.0][own.upto(3)], [7.0, 0.5][own.upto(2)])
        } else {
            (300.0, 7.0)
        };
        let cfg = MergeConfig {
            bands: 4 + rng.upto(3),
            relative_evidence: Some(RelativeEvidence {
                finest,
                coarsest,
                contrast,
                ..RelativeEvidence::reviewed()
            }),
            ..Default::default()
        };
        let lift = seed % 2 == 0;
        let sizes = level_sizes(w, h, cfg.bands);
        let frames = 3 + rng.upto(12);
        let what = format!(
            "seed {seed}: {planes} planes, {w}x{h}, {frames} frames, from {finest} to {coarsest:?}, {contrast:?}, \
             ground {ground}, read noise {read}"
        );
        let new = || BandMerge::new(w, h, planes, cfg).with_site_lift(lift);
        let mut cpu = [new(), new()];
        let mut counter = [new(), new()];
        let mut gpu = GpuFold::new(&counter[0]).expect("GPU fold");
        assert_eq!(
            gpu.device_bytes(),
            GpuFold::estimate_bytes(&new(), None).expect("estimate"),
            "{what}: the estimate"
        );
        gpu.add_second_accumulator().expect("second accumulator");
        for c in &mut counter {
            c.release_external_totals();
        }
        let mut fws = FrameWorkspace::new(&sizes, planes);
        let mut ws = Workspace::new(&sizes);
        let beta = [0.41f32, 0.093, 0.021, 0.006];
        let mut dealt = [0usize; 2];
        for f in 0..frames {
            // The first two frames one to each half, the rest by chance.
            let half = if f < 2 { f } else { rng.upto(2) };
            dealt[half] += 1;
            // Every frame has band gains of its own, as the render measures them.
            let beta = beta.map(|b| b * (1.0 + 0.11 * f as f32));
            let mut data = frame(planes, w, h, ground, &mut rng);
            if floor {
                // No subnormal light: the lights' far tails on black are some,
                // no photosite gives it, and a device may take it for 0.
                for v in data.iter_mut().flatten() {
                    *v = (*v * 256.0).round() / 256.0;
                }
            }
            if floor && seed % 4 == 1 {
                for v in data.iter_mut().flatten() {
                    *v -= 40.0;
                }
            }
            if floor && seed % 4 == 2 && f % 3 == 1 {
                data.iter_mut().for_each(|p| p.fill(0.0));
                data[own.upto(planes)][own.upto(w * h)] = 9000.0;
            }
            let luma: Vec<f32> = data[1]
                .iter()
                .zip(&data[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let var: Vec<f32> = luma.iter().map(|l| 0.05 * l.max(0.0) + read).collect();
            let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
            fws.next_frame();
            cpu[half].add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
            gpu.select_accumulator(half);
            gpu.add_frame(&mut counter[half], &refs, &var, Some(&beta));
        }
        uneven += usize::from(dealt[0].abs_diff(dealt[1]) > 1);
        let mut partial: Vec<BandMerge> = Vec::new();
        for (half, counter) in counter.iter().enumerate() {
            let mut m = BandMerge::new_device_finish(w, h, planes, cfg, true).with_site_lift(lift);
            gpu.select_accumulator(half);
            gpu.finish_chunk_partial(&mut m).expect("partial read");
            m.absorb_external_remainder(counter, &gpu.null_levels(), true);
            partial.push(m);
        }
        // Every other stack shares the greatest evidence before the finish, as
        // the render does; the rest join without it.
        if seed % 4 != 1 {
            let [a, b] = &mut cpu;
            a.share_relative_evidence(b);
            gpu.share_relative_evidence().expect("share");
            for half in 0..2 {
                gpu.select_accumulator(half);
                let device = gpu
                    .finish_planes(&partial[half].finish_plan())
                    .expect("device finish");
                assert!(
                    bits(&cpu[half].finish(&mut ws)) == bits(&device),
                    "{what}: half {half}"
                );
            }
        }
        let odd = partial.pop().expect("odd");
        let mut even = partial.pop().expect("even");
        gpu.absorb_second_accumulator().expect("absorb");
        even.absorb_device_finish(&odd);
        let [mut a, b] = cpu;
        a.absorb(&b);
        gpu.select_accumulator(0);
        let device = gpu.finish_planes(&even.finish_plan()).expect("finish");
        let host = bits(&a.finish(&mut ws));
        assert!(host == bits(&device), "{what}: the whole");
        let mut read = new();
        gpu.finish_chunk(&mut read).expect("read back");
        assert!(kept(&a) == kept(&read), "{what}: the slots");

        let den = a.totals_mut().den.to_vec();
        let first = a.relative_evidence_levels().start;
        for (k, [greatest, _]) in a.relative_evidence_kept().iter().enumerate() {
            for (g, d) in greatest.iter().zip(&den[first + k]) {
                let on = g / cfg.gate > 0.7;
                ruled += usize::from(on);
                no_weight += usize::from(on && *d == 0.0);
            }
        }
    }
    println!(
        "places under the rule {ruled}, of these without any weight {no_weight}; uneven halves {uneven}"
    );
    assert!(ruled > 10_000 && uneven > 4, "{ruled} {uneven}");
    assert!(
        (6..=18).contains(&from_one),
        "{from_one} stacks from level 1"
    );
}

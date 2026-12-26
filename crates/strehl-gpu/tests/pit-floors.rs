//! The second read of `STREHL_PYRAMID_PITS` on the card against the processor's:
//! every bit of its sums, of the light, of the mask and of the clamp's notes, on made
//! stacks. Needs a Vulkan GPU with f64, so it is ignored by default:
//! `cargo test -p strehl-gpu --test pit-floors -- --ignored`.
use strehl_core::pyramid::{
    BandMerge, Extremes, FrameWorkspace, Mended, MergeConfig, PitMode, PitRead, PitWeighing,
    PlaneIn, RelativeEvidence, SiteNoise,
};
use strehl_gpu::rule::Rule;
use strehl_gpu::{GpuFold, Upright};

const W: usize = 333;
const H: usize = 258;
const PLANES: usize = 14;
const BETA: [f32; 2] = [0.41, 0.093];

struct Plane {
    planes: Vec<Vec<f32>>,
    luma: Vec<f32>,
    variance: Vec<f32>,
}

impl Plane {
    fn of(planes: Vec<Vec<f32>>, more_noise: impl Fn(usize) -> f32) -> Self {
        let luma: Vec<f32> = planes[1]
            .iter()
            .zip(&planes[2])
            .map(|(a, b)| (a + b) * 0.5)
            .collect();
        let model = |v: f32| 0.5 * (1.8 + 0.4 * v.max(0.0));
        let of = |(i, v): (usize, &f32)| model(*v) * more_noise(i);
        let variance = luma.iter().enumerate().map(of).collect();
        Self {
            planes,
            luma,
            variance,
        }
    }

    fn refs(&self) -> Vec<&[f32]> {
        self.planes.iter().map(Vec::as_slice).collect()
    }
}

/// About a normal number, for a seed and a place.
fn draw(s: usize, i: usize) -> f32 {
    let mut sum = 0.0;
    let mut v = (s as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (i as u64);
    for _ in 0..4 {
        v = (v ^ (v >> 31)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        v = (v ^ (v >> 29)).wrapping_mul(0x94D0_49BB_1331_11EB);
        sum += (v >> 40) as f32 / (1u64 << 24) as f32 - 0.5;
    }
    sum * 1.732
}

/// A dark floor with grain beside a glint whose disc sweeps over it, a lit part with
/// lines, and black ground. A shorter exposure stands in the glint of every plane;
/// `bright` planes are far too bright, one of them in a corner beyond any sensor.
fn stack(bright: bool) -> Vec<Plane> {
    let short = |i: usize| (i % W).abs_diff(60) < 14 && (i / W).abs_diff(96) < 14;
    let one = |j: usize| {
        let soft = 1.0 / (1.0 + 0.7 * j.abs_diff(6) as f32);
        let r = 2.0 + 5.0 * j.abs_diff(4) as f32;
        let over = if bright && j % 5 == 3 { 9.0 } else { 1.0 };
        let sites = (0..12).map(|c| {
            let light = |i: usize| {
                let (x, y) = ((i % W) as f32, (i / W) as f32);
                let grain = soft * draw(7, i / 2);
                let base = match i % W {
                    0..150 => 90.0 + 70.0 * grain,
                    150..240 => 1500.0 + 500.0 * grain + 700.0 * soft * (x * 1.3 + y * 0.4).sin(),
                    _ => 0.0,
                };
                let (dx, dy) = (x - 60.0, y - 96.0);
                let edge = ((r - (dx * dx + dy * dy).sqrt()) / 9.0 + 0.5).clamp(0.0, 1.0);
                let corner = if bright && j == 8 && x > 300.0 && y < 30.0 {
                    4e5
                } else {
                    0.0
                };
                let v = base + 1e6 / (r * r).max(30.0) * edge * edge * (3.0 - 2.0 * edge);
                let v = v * over + corner;
                let spread = (1.8 + 0.4 * v.max(0.0)).sqrt();
                v + if short(i) { 4.0 } else { 1.0 } * spread * draw(100 + 12 * j + c, i)
            };
            (0..W * H).map(light).collect()
        });
        Plane::of(sites.collect(), |i| if short(i) { 16.0 } else { 1.0 })
    };
    (0..PLANES).map(one).collect()
}

fn config(finest: usize) -> MergeConfig {
    MergeConfig {
        relative_evidence: Some(RelativeEvidence {
            finest,
            ..RelativeEvidence::with_floor()
        }),
        bands: 6,
        ..Default::default()
    }
}

fn on_processor(stack: &[Plane], cfg: MergeConfig) -> PitRead {
    let mut halves = [0, 1].map(|_| BandMerge::new(W, H, 12, cfg));
    let mut seen = Extremes::new(W * H, SiteNoise::BY_HAND);
    let mut ws = FrameWorkspace::new(halves[0].sizes(), 12);
    for (j, p) in stack.iter().enumerate() {
        ws.next_frame();
        halves[j % 2].add_frame_with_gain(&p.refs(), &p.luma, &p.variance, Some(&BETA), &mut ws);
        seen.see(&p.luma, &p.variance);
    }
    let [mut merge, mut odd] = halves;
    merge.share_relative_evidence(&mut odd);
    merge.absorb(&odd);
    let plan = merge.finish_plan();
    let mut read = PitRead::new(merge, &plan, PitMode::Form, seen);
    for p in stack {
        read.add(PlaneIn {
            planes: &p.refs(),
            luma: &p.luma,
            variance: &p.variance,
            beta: Some(&BETA),
        });
    }
    read
}

type Otherwise = for<'a> fn(PitWeighing<'a>) -> PitWeighing<'a>;

/// The same on the card; `otherwise` may change what it weighs with, and `flip` one bit
/// of one plane of the second read.
fn on_card(
    stack: &[Plane],
    cfg: MergeConfig,
    banks: Option<u64>,
    how: (Otherwise, bool),
) -> PitRead {
    let (otherwise, flip) = how;
    let mut halves = [0, 1].map(|_| BandMerge::new_device_finish(W, H, 12, cfg, false));
    let mut card = match banks {
        Some(n) => GpuFold::with_bank_limit(&halves[0], n),
        None => GpuFold::new(&halves[0]),
    }
    .expect("GPU fold");
    if let Some(n) = banks {
        assert_eq!(card.accumulator_bank_count(), 2, "{n} floats a bank");
    }
    card.add_second_accumulator().expect("two halves");
    for (j, p) in stack.iter().enumerate() {
        card.select_accumulator(j % 2);
        card.add_frame(&mut halves[j % 2], &p.refs(), &p.variance, Some(&BETA));
    }
    for (acc, half) in halves.iter_mut().enumerate() {
        card.select_accumulator(acc);
        card.finish_chunk_partial(half).expect("read back");
    }
    let [mut merge, odd] = halves;
    card.share_relative_evidence().expect("share");
    card.absorb_second_accumulator().expect("absorb");
    merge.absorb_device_finish(&odd);
    let plan = merge.finish_plan();
    let frames = merge.frames();
    let first = card.first_read(&plan).expect("the first read");
    let mut read = PitRead::from_executor(&merge, &plan, PitMode::Form, SiteNoise::BY_HAND, first);
    card.begin_second_read(otherwise(read.for_executor()))
        .expect("begin");
    for (j, p) in stack.iter().enumerate() {
        let mut planes = p.planes.clone();
        // The sharpest plane, in the lit part. The lowest bit of a plane with little weight
        // may be rounded away.
        if flip && j == 6 {
            let v = &mut planes[7][120 * W + 200];
            *v = f32::from_bits(v.to_bits() ^ (1 << 10));
        }
        let planes: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        card.add_frame(&mut merge, &planes, &p.variance, Some(&BETA));
    }
    assert_eq!(merge.frames(), frames, "the second read counts no plane");
    let (sums, times) = card.end_second_read().expect("end");
    read.take_sums(sums, times);
    read
}

fn as_it_is(w: PitWeighing<'_>) -> PitWeighing<'_> {
    w
}

fn one_key_otherwise(w: PitWeighing<'_>) -> PitWeighing<'_> {
    let mut keys = w.keys;
    keys[2] = &[(3, 0.500_001)];
    PitWeighing { keys, ..w }
}

fn differ(a: &[Vec<u32>], b: &[Vec<u32>]) -> usize {
    assert!(!a.is_empty() && a.len() == b.len());
    let pairs = a.iter().zip(b);
    pairs
        .map(|(a, b)| {
            assert_eq!(a.len(), b.len());
            a.iter().zip(b).filter(|(a, b)| a != b).count()
        })
        .sum()
}

fn made(m: &Mended) -> Vec<Vec<u32>> {
    let bits = |v: &Vec<f32>| v.iter().map(|x| x.to_bits()).collect();
    let notes = m.by_clamp.iter().map(|b| u32::from(*b)).collect();
    let light = m.light.iter().chain([&m.mask]).map(bits);
    light.chain([notes]).collect()
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_cards_second_read_is_the_processors() {
    for (bright, finest, banks) in [
        (false, 2, None),
        (true, 2, None),
        (true, 1, None),
        // The range and what lies in it in the second binding.
        (true, 1, Some(4_300_000)),
    ] {
        let name = format!("too bright {bright}, haze from {finest}, banks {banks:?}");
        let stack = stack(bright);
        let cfg = config(finest);
        let processor = on_processor(&stack, cfg);
        let card = on_card(&stack, cfg, banks, (as_it_is, false));
        let (a, b) = (processor.summed(), card.summed());
        let each: Vec<usize> = a
            .iter()
            .zip(&b)
            .map(|(a, b)| a.iter().zip(b).filter(|(a, b)| a != b).count())
            .collect();
        let values: usize = a.iter().map(Vec::len).sum();
        println!(
            "{name}: {} of {values} sums differ {each:?}",
            differ(&a, &b)
        );
        // The best factors are the last of a size's 15 regions. Those that the processor
        // holds under the least ordinary number, which `max` in a shader makes zero.
        let small = |v: &u32| *v != 0 && f32::from_bits(*v).is_subnormal();
        let best = a.iter().skip(14).step_by(15);
        let of: Vec<usize> = best
            .map(|v| v.iter().filter(|v| small(v)).count())
            .collect();
        println!("{name}: best factors that are subnormal, by size {of:?}");
        let pairs = a.iter().zip(&b).flat_map(|(a, b)| a.iter().zip(b));
        let apart: Vec<_> = pairs.filter(|(a, b)| a != b).collect();
        if let Some((a, b)) = apart.first() {
            let lost = apart.iter().filter(|(a, b)| small(a) && **b == 0).count();
            println!(
                "{name}: the first apart {a:#x} {b:#x}; the card has 0 for a subnormal at {lost}"
            );
        }
        assert_eq!(processor.from_today(), card.from_today(), "{name}");
        // What must fail the comparison does.
        if banks.is_none() {
            for (what, how) in [
                ("a key", (one_key_otherwise as Otherwise, false)),
                ("a bit", (as_it_is as Otherwise, true)),
            ] {
                let other = on_card(&stack, cfg, None, how).summed();
                let n = differ(&a, &other);
                println!("{name}: with {what} otherwise {n} differ");
                assert!(n > 0, "{name}: {what}");
            }
        }
        assert_eq!(differ(&a, &b), 0, "{name}");
        let (a, b) = (processor.finish(), card.finish());
        let acts = a.mask.iter().filter(|m| **m > 0.5).count();
        println!("{name}: the form acts at {acts} of {} sites", a.mask.len());
        assert!(acts > 100, "{name}");
        assert!(a.by_clamp.iter().any(|b| *b != 0), "{name}: no note");
        assert_eq!(differ(&made(&a), &made(&b)), 0, "{name}");
    }
}

/// A fold is the same before a second read and after one.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_fold_after_a_second_read_is_as_ever() {
    let stack = stack(false);
    let cfg = config(2);
    let merge = || BandMerge::new_device_finish(W, H, 12, cfg, false);
    let fold = |card: &mut GpuFold| {
        let mut m = merge();
        for p in &stack[..4] {
            card.add_frame(&mut m, &p.refs(), &p.variance, None);
        }
        card.finish_chunk_partial(&mut m).expect("read back");
        let plan = m.finish_plan();
        (card.finish_planes(&plan).expect("finish"), m, plan)
    };
    let mut card = GpuFold::new(&merge()).expect("GPU fold");
    let (before, mut m, plan) = fold(&mut card);
    let first = card.first_read(&plan).expect("the first read");
    let read = PitRead::from_executor(&m, &plan, PitMode::Form, SiteNoise::BY_HAND, first);
    card.begin_second_read(read.for_executor()).expect("begin");
    card.add_frame(&mut m, &stack[0].refs(), &stack[0].variance, None);
    card.end_second_read().expect("end");
    let bits = |v: &[Vec<f32>]| -> Vec<Vec<u32>> {
        let of = |v: &Vec<f32>| v.iter().map(|x| x.to_bits()).collect();
        v.iter().map(of).collect()
    };
    let (after, ..) = fold(&mut card);
    assert_eq!(differ(&bits(&before), &bits(&after)), 0);
}

/// A rule for one window and the second read were never tried together: the fold
/// refuses both halves of it. Without the rule the same fold is taken.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_rule_is_refused_beside_the_second_read() {
    let stack = stack(false);
    let mut m = BandMerge::new_device_finish(W, H, 12, config(2), false);
    let mut card = GpuFold::new(&m).expect("GPU fold");
    let mut ruled = GpuFold::new(&m).expect("GPU fold");
    let every = "fn bounds(h: Here) -> vec2f { return vec2f(1.0); }";
    let every = Rule::read(every, &[]).unwrap();
    let upright = Upright {
        x: [0.0, 2.0, 0.0],
        y: [0.0, 0.0, 2.0],
    };
    ruled.add_rule(&every, &[], vec![upright; 12]).unwrap();
    for p in &stack[..4] {
        card.add_frame(&mut m, &p.refs(), &p.variance, None);
    }
    card.finish_chunk_partial(&mut m).expect("read back");
    let plan = m.finish_plan();
    let first = card.first_read(&plan).expect("the first read");
    let read = PitRead::from_executor(&m, &plan, PitMode::Form, SiteNoise::BY_HAND, first);
    let begun = ruled.begin_second_read(read.for_executor());
    for refused in [ruled.first_read(&plan).err(), begun.err()] {
        assert!(refused.unwrap().contains("beside a rule (--rule)"));
    }
    card.begin_second_read(read.for_executor()).expect("begin");
    card.end_second_read().expect("end");
}

/// How many dispatches a plane takes in each read. A plane more is as many again, so
/// nothing is done by site. It counts under `STREHL_GPU_PROFILE=1`, without it nothing.
#[test]
#[ignore = "needs a Vulkan GPU with f64, and STREHL_GPU_PROFILE=1"]
fn every_plane_takes_as_many_dispatches() {
    // As many sizes as a picture has: the base at 256 px.
    let (w, h) = (1332, 1068);
    let cfg = MergeConfig {
        bands: 8,
        ..config(2)
    };
    let light = |j: usize| (0..w * h).map(move |i| 100.0 + 10.0 * draw(j, i));
    let planes: Vec<Plane> = (0..4)
        .map(|j| {
            Plane::of(
                (0..12).map(|c| light(12 * j + c).collect()).collect(),
                |_| 1.0,
            )
        })
        .collect();
    let mut m = BandMerge::new_device_finish(w, h, 12, cfg, false);
    let mut card = GpuFold::new(&m).expect("GPU fold");
    let count = |card: &GpuFold| -> usize {
        let report = card.profile_report().expect("STREHL_GPU_PROFILE=1");
        let of = |line: &str| {
            line.split_once(" dispatches")?
                .0
                .split_whitespace()
                .last()?
                .parse::<usize>()
                .ok()
        };
        report.lines().filter_map(of).sum()
    };
    let add = |card: &mut GpuFold, m: &mut BandMerge| -> Vec<usize> {
        let mut before = count(card);
        let mut each = Vec::new();
        for p in &planes {
            card.add_frame(m, &p.refs(), &p.variance, Some(&BETA));
            let now = count(card);
            each.push(now - before);
            before = now;
        }
        each
    };
    let first = add(&mut card, &mut m);
    card.finish_chunk_partial(&mut m).expect("read back");
    let plan = m.finish_plan();
    let held = card.first_read(&plan).expect("the first read");
    let read = PitRead::from_executor(&m, &plan, PitMode::Form, SiteNoise::BY_HAND, held);
    card.begin_second_read(read.for_executor()).expect("begin");
    let second = add(&mut card, &mut m);
    println!("dispatches a plane: first read {first:?}, second read {second:?}");
    println!("{}", card.profile_report().unwrap_or_default());
    // The first plane of a read also resets what the fold holds.
    assert!(first[1..].iter().all(|n| *n == first[1]), "{first:?}");
    assert!(second[1..].iter().all(|n| *n == second[1]), "{second:?}");
}

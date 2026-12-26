//! The review's test (branch `impl/qf-review-pitcard`, 097c61f0d), only formatted.
//! The review's own made stacks: the card's second read against the processor's, bit for bit, on
//! shapes that the lane's test does not have. `cargo test -p strehl-gpu --test pit-review -- --ignored`
use strehl_core::pyramid::{
    BandMerge, Extremes, FrameWorkspace, Mended, MergeConfig, PitMode, PitRead, PlaneIn,
    RelativeEvidence, SiteNoise,
};
use strehl_gpu::GpuFold;

struct Plane {
    planes: Vec<Vec<f32>>,
    luma: Vec<f32>,
    variance: Vec<f32>,
    beta: Option<[f32; 2]>,
}
impl Plane {
    fn refs(&self) -> Vec<&[f32]> {
        self.planes.iter().map(Vec::as_slice).collect()
    }
}

/// Uniform in 0..1 from three numbers: xorshift-multiply, not the lane's generator.
fn u(a: usize, b: usize, c: usize) -> f32 {
    let mut v = (a as u64).wrapping_mul(0xD6E8_FEB8_6659_FD93)
        ^ (b as u64).wrapping_mul(0xA076_1D64_78BD_642F)
        ^ (c as u64 + 77);
    for _ in 0..3 {
        v ^= v >> 32;
        v = v.wrapping_mul(0xD6E8_FEB8_6659_FD93);
    }
    (v >> 40) as f32 / (1u64 << 24) as f32
}
fn normal(a: usize, b: usize, c: usize) -> f32 {
    let r = (-2.0 * (u(a, b, c) + 1e-9).ln()).sqrt();
    r * (std::f32::consts::TAU * u(a + 9999, b, c)).cos()
}

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    Plain,
    First,
    Last,
    Unequal,
    Groups,
    Dead,
    Wild,
    Twins,
}

/// Scenes: three discs of far light over a floor with scratches, a step in depth, and ground at exactly 0.
fn stack(w: usize, h: usize, n: usize, kind: Kind) -> Vec<Plane> {
    let sharp = match kind {
        Kind::First => 0,
        Kind::Last => n - 1,
        _ => n / 2,
    };
    (0..n)
        .map(|j0| {
            let j = if kind == Kind::Twins { j0 / 2 * 2 } else { j0 };
            let gain = if kind == Kind::Unequal {
                [1.0, 0.24, 3.7, 0.06, 1.9][j % 5]
            } else {
                1.0
            };
            // A highlight group: at every plane another part comes from a shot 1/16 as long.
            let group = |x: usize, y: usize| {
                kind == Kind::Groups && ((x + 37 * j) % 90 < 40) && (y + 11 * j) % 70 < 30
            };
            let light = |x: usize, y: usize, c: usize| -> f32 {
                let (fx, fy) = (x as f32 / w as f32, y as f32 / h as f32);
                let own = if fx < 0.55 {
                    sharp
                } else {
                    (sharp + n / 3).min(n - 1)
                };
                let soft = 1.0 / (1.0 + (j.abs_diff(own) as f32).powf(1.6));
                let line = if (3 * x + 2 * y) % 17 < 2 || (x * 5 + 250 - y % 250) % 41 < 2 {
                    1.0
                } else {
                    0.0
                };
                let mut v = if fy > 0.8 && fx < 0.4 {
                    0.0
                } else if fx < 0.55 {
                    140.0 + 60.0 * soft * (u(3, x / 2, y / 2) - 0.5) + 120.0 * soft * line
                } else {
                    900.0 + 800.0 * soft * line
                };
                for (cx, cy, at, p) in [
                    (0.25, 0.3, sharp + 3, 3e6),
                    (0.7, 0.6, sharp.saturating_sub(4), 8e6),
                    (0.45, 0.75, sharp + 6, 6e5f32),
                ] {
                    let r = 1.6 + 4.3 * j.abs_diff(at) as f32;
                    let d = ((x as f32 - cx * w as f32).powi(2)
                        + (y as f32 - cy * h as f32).powi(2))
                    .sqrt();
                    v += p / (r * r).max(40.0) * ((r - d) / 5.0 + 0.5).clamp(0.0, 1.0);
                }
                v * [1.0, 1.0, 1.0, 0.7, 1.0, 0.6, 1.0, 0.9, 0.8, 0.5, 1.1, 1.0][c]
            };
            let at = |i: usize| (i % w, i / w);
            let planes: Vec<Vec<f32>> = (0..12)
                .map(|c| {
                    (0..w * h)
                        .map(|i| {
                            let (x, y) = at(i);
                            let v = light(x, y, c);
                            // Dead: no noise at all, and a flat block of exactly the same number in every plane.
                            if kind == Kind::Dead {
                                return if x < w / 4 {
                                    0.0
                                } else if x < w / 3 {
                                    64.0
                                } else {
                                    v
                                };
                            }
                            let times: f32 = if group(x, y) { 16.0 } else { 1.0 };
                            let s = ((1.8 + 0.4 * v / gain) * times).sqrt();
                            let v = v + s * normal(41 + j * 12 + c, x, y);
                            if kind == Kind::Wild && u(5 + j, x / 3, y / 3) > 0.997 {
                                return [1.7e6, -900.0, 0.0][(x / 3 + j) % 3];
                            }
                            v
                        })
                        .collect()
                })
                .collect();
            let luma: Vec<f32> = planes[1]
                .iter()
                .zip(&planes[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let variance = luma
                .iter()
                .enumerate()
                .map(|(i, l)| {
                    let (x, y) = at(i);
                    let v = 0.5
                        * (1.8 + 0.4 * l.max(0.0) / gain)
                        * if group(x, y) { 16.0 } else { 1.0 };
                    if kind == Kind::Wild && x > w - 9 {
                        v * 1e-6
                    } else {
                        v
                    }
                })
                .collect();
            let beta = match kind {
                Kind::Wild if j % 3 == 0 => None,
                Kind::Unequal => Some([0.3 + 0.1 * (j % 4) as f32, 0.07]),
                _ => Some([0.41, 0.093]),
            };
            Plane {
                planes,
                luma,
                variance,
                beta,
            }
        })
        .collect()
}
fn config(finest: usize, bands: usize) -> MergeConfig {
    MergeConfig {
        relative_evidence: Some(RelativeEvidence {
            finest,
            ..RelativeEvidence::with_floor()
        }),
        bands,
        ..Default::default()
    }
}
fn processor(
    s: &[Plane],
    w: usize,
    h: usize,
    cfg: MergeConfig,
    flip: Option<(usize, usize)>,
) -> PitRead {
    let mut halves = [0, 1].map(|_| BandMerge::new(w, h, 12, cfg));
    let mut seen = Extremes::new(w * h, SiteNoise::BY_HAND);
    let mut ws = FrameWorkspace::new(halves[0].sizes(), 12);
    for (j, p) in s.iter().enumerate() {
        ws.next_frame();
        halves[j % 2].add_frame_with_gain(
            &p.refs(),
            &p.luma,
            &p.variance,
            p.beta.as_ref().map(|b| b.as_slice()),
            &mut ws,
        );
        seen.see(&p.luma, &p.variance);
    }
    let [mut merge, mut odd] = halves;
    merge.share_relative_evidence(&mut odd);
    merge.absorb(&odd);
    let plan = merge.finish_plan();
    let mut read = PitRead::new(merge, &plan, PitMode::Form, seen);
    for (j, p) in s.iter().enumerate() {
        let mut planes = p.planes.clone();
        if let Some((k, i)) = flip
            && k == j
        {
            planes[7][i] = f32::from_bits(planes[7][i].to_bits() ^ (1 << 10));
        }
        let planes: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        read.add(PlaneIn {
            planes: &planes,
            luma: &p.luma,
            variance: &p.variance,
            beta: p.beta.as_ref().map(|b| b.as_slice()),
        });
    }
    read
}
fn card(
    s: &[Plane],
    w: usize,
    h: usize,
    cfg: MergeConfig,
    flip: Option<(usize, usize)>,
) -> PitRead {
    let mut halves = [0, 1].map(|_| BandMerge::new_device_finish(w, h, 12, cfg, false));
    let mut card = GpuFold::new(&halves[0]).expect("card");
    card.add_second_accumulator().expect("two");
    for (j, p) in s.iter().enumerate() {
        card.select_accumulator(j % 2);
        card.add_frame(
            &mut halves[j % 2],
            &p.refs(),
            &p.variance,
            p.beta.as_ref().map(|b| b.as_slice()),
        );
    }
    for (a, half) in halves.iter_mut().enumerate() {
        card.select_accumulator(a);
        card.finish_chunk_partial(half).expect("read");
    }
    let [mut merge, odd] = halves;
    card.share_relative_evidence().expect("share");
    card.absorb_second_accumulator().expect("absorb");
    merge.absorb_device_finish(&odd);
    let plan = merge.finish_plan();
    let first = card.first_read(&plan).expect("first");
    let mut read = PitRead::from_executor(&merge, &plan, PitMode::Form, SiteNoise::BY_HAND, first);
    card.begin_second_read(read.for_executor()).expect("begin");
    for (j, p) in s.iter().enumerate() {
        let mut planes = p.planes.clone();
        if let Some((k, i)) = flip
            && k == j
        {
            planes[7][i] = f32::from_bits(planes[7][i].to_bits() ^ (1 << 10));
        }
        let planes: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        card.add_frame(
            &mut merge,
            &planes,
            &p.variance,
            p.beta.as_ref().map(|b| b.as_slice()),
        );
    }
    let (sums, times) = card.end_second_read().expect("end");
    read.take_sums(sums, times);
    read
}
fn apart(a: &[Vec<u32>], b: &[Vec<u32>]) -> (usize, usize, Vec<usize>, String) {
    assert_eq!(a.len(), b.len());
    let mut first = String::new();
    let each: Vec<usize> = a
        .iter()
        .zip(b)
        .enumerate()
        .map(|(r, (a, b))| {
            assert_eq!(a.len(), b.len());
            a.iter()
                .zip(b)
                .enumerate()
                .filter(|(i, (a, b))| {
                    if a != b && first.is_empty() {
                        first = format!(
                            "region {r} place {i}: {a:#x} ({}) {b:#x} ({})",
                            f32::from_bits(**a),
                            f32::from_bits(**b)
                        );
                    }
                    a != b
                })
                .count()
        })
        .collect();
    (each.iter().sum(), a.iter().map(Vec::len).sum(), each, first)
}
fn made(m: &Mended) -> [Vec<Vec<u32>>; 3] {
    let bits = |v: &Vec<f32>| v.iter().map(|x| x.to_bits()).collect::<Vec<u32>>();
    [
        m.light.iter().map(bits).collect(),
        vec![bits(&m.mask)],
        vec![m.by_clamp.iter().map(|b| u32::from(*b)).collect()],
    ]
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn on_the_reviews_own_stacks() {
    let mut bad = Vec::new();
    for (name, w, h, n, kind, bands) in [
        ("odd sizes", 331, 809, 13, Kind::Plain, 6),
        ("odd and as small as it goes", 257, 259, 9, Kind::Plain, 5),
        ("one plane", 403, 305, 1, Kind::Plain, 6),
        ("two planes", 403, 305, 2, Kind::Plain, 6),
        ("the first is sharp", 511, 383, 12, Kind::First, 6),
        ("the last is sharp", 511, 383, 12, Kind::Last, 6),
        ("unequal exposure", 601, 442, 15, Kind::Unequal, 6),
        ("a group at every plane", 601, 442, 15, Kind::Groups, 6),
        (
            "no noise, exact zeros and constants",
            511,
            513,
            11,
            Kind::Dead,
            6,
        ),
        ("wild numbers", 512, 512, 14, Kind::Wild, 6),
        ("every plane twice", 377, 540, 16, Kind::Twins, 6),
        ("large, eight sizes", 1031, 773, 21, Kind::Groups, 8),
    ] {
        let s = stack(w, h, n, kind);
        for finest in [2, 1] {
            let cfg = config(finest, bands);
            let (a, b) = (processor(&s, w, h, cfg, None), card(&s, w, h, cfg, None));
            let sums = a.summed();
            let small = sums
                .iter()
                .skip(14)
                .step_by(15)
                .map(|v| {
                    v.iter()
                        .filter(|v| f32::from_bits(**v).is_subnormal())
                        .count()
                })
                .sum::<usize>();
            let (d, of, each, first) = apart(&sums, &b.summed());
            let sharp = match kind {
                Kind::First => 0,
                Kind::Last => n - 1,
                _ => n / 2,
            };
            // One bit of one plane, at three places, given to the card and to the processor alike: both must move as many numbers.
            let at = [h / 2 * w + w * 4 / 5, h / 2 * w + w / 2, h / 3 * w + w / 4];
            let on_card =
                at.map(|i| apart(&sums, &card(&s, w, h, cfg, Some((sharp, i))).summed()).0);
            let on_processor =
                at.map(|i| apart(&sums, &processor(&s, w, h, cfg, Some((sharp, i))).summed()).0);
            let holds = at.map(|i| s[sharp].planes[7][i]);
            let (a, b) = (a.finish(), b.finish());
            let acts = a.mask.iter().filter(|m| **m > 0.5).count();
            let notes = a.by_clamp.iter().filter(|b| **b != 0).count();
            let (x, y) = (made(&a), made(&b));
            let end: Vec<usize> = (0..3).map(|i| apart(&x[i], &y[i]).0).collect();
            println!(
                "{name} {w}x{h}, {n} planes, haze from {finest}: sums {d} of {of} apart; light, mask, notes {end:?}; acts at {acts}, notes at {notes}, subnormal best {small}; a flipped bit at three places: card {on_card:?}, processor {on_processor:?}, on values {holds:?}"
            );
            if d > 0 {
                println!("    {each:?}\n    {first}");
            }
            if d > 0 || end.iter().any(|n| *n > 0) || on_card != on_processor || on_card == [0; 3] {
                bad.push((name, finest, d, end, on_card, on_processor));
            }
        }
    }
    println!("NOT AS ASKED: {bad:?}");
    assert!(bad.is_empty());
}

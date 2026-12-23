//! The fold with the rule of relative evidence: against the replay it was
//! chosen with (`golden-stack.py`), against the fold without it, in halves, and
//! on a made fault.

use super::*;
use crate::evidence_slots::Rule;

const FRAMES: usize = 12;
const W: usize = 160;
const H: usize = 128;
const BETA: [f32; 4] = [0.55, 0.15, 0.04, 0.01];

fn on(coarsest: Option<usize>) -> RelativeEvidence {
    RelativeEvidence {
        rule: Rule::reviewed(),
        coarsest,
    }
}

fn config(ensemble: bool) -> MergeConfig {
    MergeConfig {
        bands: 4,
        exponent: 4.0,
        sharpen_per_octave: 1.0,
        ensemble,
        ..Default::default()
    }
}

/// Values 0 to 1023, as in `golden-stack.py`.
fn draw(x: usize, y: usize, c: usize) -> i64 {
    let m = 0xffff_ffff_u64;
    let mut h =
        ((x as u64 * 73_856_093) ^ (y as u64 * 19_349_663) ^ ((c as u64 * 83_492_791) & m)) & m;
    h = (h * 2_654_435_761) & m;
    h ^= h >> 15;
    h = (h * 2_246_822_519) & m;
    h ^= h >> 13;
    (h >> 22) as i64
}

/// Band `c` of plane `j` of the golden stack.
fn golden_frame(j: usize, c: usize) -> Vec<f32> {
    let fade = [16, 8, 4, 2, 1][j.abs_diff(3).min(4)];
    let r = 4 + 3 * j.abs_diff(11) as i64;
    (0..W * H)
        .map(|i| {
            let (x, y) = (i % W, i / W);
            let texture = if y < 48 { 0 } else { draw(x, y, c) * fade };
            let (dx, dy) = (x as i64 - 80, y as i64 - 64);
            let disc = if dx * dx + dy * dy <= r * r {
                60_000 / (r * r)
            } else {
                0
            };
            let grain = 4 * (draw(x, y, 100 + 2 * j + c) - 511);
            ((40 + disc) * 256 + texture + grain) as f32 / 256.0
        })
        .collect()
}

fn add(m: &mut BandMerge, ws: &mut FrameWorkspace, planes: &[Vec<f32>]) {
    let var: Vec<f32> = planes[0].iter().map(|v| 1.0 + v.max(0.0) / 2.0).collect();
    let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
    ws.next_frame();
    m.add_frame_with_gain(&refs, &planes[0], &var, Some(&BETA), ws);
}

fn new_merge(rule: Option<RelativeEvidence>, ensemble: bool) -> (BandMerge, FrameWorkspace) {
    let cfg = config(ensemble);
    let m = BandMerge::new(W, H, 2, cfg);
    let m = match rule {
        Some(on) => m.with_relative_evidence(on),
        None => m,
    };
    (m, FrameWorkspace::new(&level_sizes(W, H, cfg.bands), 2))
}

fn golden_fold(
    rule: Option<RelativeEvidence>,
    ensemble: bool,
    frames: impl Iterator<Item = usize>,
) -> BandMerge {
    let (mut m, mut ws) = new_merge(rule, ensemble);
    for j in frames {
        add(&mut m, &mut ws, &[golden_frame(j, 0), golden_frame(j, 1)]);
    }
    m
}

fn finish(m: &BandMerge) -> Vec<Vec<f32>> {
    m.finish(&mut Workspace::new(&level_sizes(W, H, 4)))
}

/// Level `k` of plane `c` before the collapse, the gate of the ensemble off.
fn selected(m: &BandMerge, k: usize, c: usize) -> Vec<f32> {
    let weighed = m.relative_level(k);
    (0..m.sizes[k].pixels())
        .map(|j| {
            let (den, num) = match &weighed {
                Some(v) => (v[3 * j], v[3 * j + 1 + c]),
                None => (m.den[k][j], m.num[k * 2 + c][j]),
            };
            if den > 0.0 {
                resolve_soft_numerator(num, den)
            } else {
                m.usum[k * 2 + c][j] / m.frames as f32
            }
        })
        .collect()
}

fn bits(v: &[f32]) -> Vec<u32> {
    v.iter().map(|x| x.to_bits()).collect()
}

fn largest(a: &[f32], b: &[f32]) -> f32 {
    assert_eq!(a.len(), b.len());
    a.iter()
        .zip(b)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f32::max)
}

/// The same made stack through the replay's fold and its form of the rule. The
/// two take logarithm and power from different libraries, so weights differ in
/// their last places and the bands by [`GOLDEN_BOUND`] at most.
const GOLDEN_BOUND: f32 = 0.01;

#[test]
fn the_fold_gives_the_bands_of_the_replay() {
    let m = golden_fold(Some(on(None)), false, 0..FRAMES);
    let plain = golden_fold(None, false, 0..FRAMES);
    let mut rows = 0;
    let mut worst = [0.0_f32; 5];
    let mut moved = [0.0_f32; 5];
    let sel: Vec<Vec<Vec<f32>>> = (0..5)
        .map(|k| (0..2).map(|c| selected(&m, k, c)).collect())
        .collect();
    let off: Vec<Vec<Vec<f32>>> = (0..5)
        .map(|k| (0..2).map(|c| selected(&plain, k, c)).collect())
        .collect();
    for line in include_str!("pyramid-relative-evidence-golden.txt").lines() {
        if line.starts_with('#') {
            continue;
        }
        let f: Vec<&str> = line.split(' ').collect();
        let n = |i: usize| f[i].parse::<usize>().unwrap();
        let (k, c, y) = (n(1), n(3), n(5));
        let want: Vec<f32> = f[6..]
            .iter()
            .map(|h| f32::from_bits(u32::from_str_radix(h, 16).unwrap()))
            .collect();
        let w = m.sizes[k].width;
        let at = y * w..(y + 1) * w;
        worst[k] = worst[k].max(largest(&sel[k][c][at.clone()], &want));
        moved[k] = moved[k].max(largest(&off[k][c][at], &want));
        rows += 1;
    }
    assert_eq!(rows, 2 * (32 + 16 + 8));
    println!("largest difference by level {worst:?} DN; without the rule {moved:?} DN");
    assert!(worst.iter().all(|w| *w <= GOLDEN_BOUND), "{worst:?}");
    assert!(moved[2..].iter().all(|m| *m > 100.0 * GOLDEN_BOUND));

    // The finish uses those bands: the picture is their collapse.
    let sizes = level_sizes(W, H, 4);
    let mut ws = Workspace::new(&sizes);
    let out = finish(&m);
    for c in 0..2 {
        let mut p = Pyramid::zeros(&sizes);
        for (k, level) in sel.iter().enumerate() {
            p.level_mut(k).copy_from_slice(&level[c]);
        }
        let mut whole = p.collapse(&mut ws);
        m.clamp_hull(c, &mut whole);
        assert_eq!(bits(&out[c]), bits(&whole), "plane {c}");
    }
}

/// Turning the rule on leaves today's sums and the levels it does not act on
/// alone; a merge without it keeps nothing.
#[test]
fn the_rule_leaves_todays_sums_alone() {
    let plain = golden_fold(None, true, 0..FRAMES);
    assert_eq!(plain.relative_evidence_floats(), 0);
    for coarsest in [None, Some(2), Some(3)] {
        let m = golden_fold(Some(on(coarsest)), true, 0..FRAMES);
        for (a, b) in [
            (&m.num, &plain.num),
            (&m.den, &plain.den),
            (&m.usum, &plain.usum),
        ] {
            for (a, b) in a.iter().zip(b) {
                assert_eq!(bits(a), bits(b));
            }
        }
        for k in 0..5 {
            let acts = k >= 2 && k <= coarsest.unwrap_or(4);
            assert_eq!(m.relative_level(k).is_some(), acts, "level {k}");
        }
        assert_eq!(m.accumulator_floats(), plain.accumulator_floats());
        let places: usize = m.sizes[2..=coarsest.unwrap_or(4)]
            .iter()
            .map(LevelSize::pixels)
            .sum();
        assert_eq!(m.relative_evidence_floats(), places * (1 + 7 * 3));
        assert_ne!(finish(&m), finish(&plain));
    }
}

/// Under the ramp nothing changes. A soft pattern without fine detail is seen
/// by the coarse levels, which choose by it, and gives no evidence at the finest
/// level: the picture is the one without the rule, to the bit.
#[test]
fn without_fine_evidence_the_picture_is_todays() {
    let fold = |rule| {
        let (mut m, mut ws) = new_merge(rule, true);
        for j in 0..6 {
            let soft = |c: usize| -> Vec<f32> {
                (0..W * H)
                    .map(|i| {
                        let (x, y) = (i % W, i / W);
                        let wave = (x as f32 / 6.4).sin() * (y as f32 / 6.4).cos();
                        let grain = (draw(x, y, 100 + 2 * j + c) - 511) as f32 / 1024.0;
                        40.0 + (12 + 3 * j) as f32 * wave + grain
                    })
                    .collect()
            };
            add(&mut m, &mut ws, &[soft(0), soft(1)]);
        }
        m
    };
    let (ruled, plain) = (fold(Some(on(None))), fold(None));
    for k in 2..5 {
        let chosen = plain.den[k].iter().filter(|d| **d > 0.0).count();
        assert!(2 * chosen > plain.den[k].len(), "level {k}: {chosen}");
    }
    for (a, b) in finish(&ruled).iter().zip(&finish(&plain)) {
        assert_eq!(bits(a), bits(b));
    }
}

/// An executor may fold with the rule where this module would, and is refused
/// where it is; a merge whose totals it holds keeps the rule and no slots.
#[test]
fn an_executor_folds_with_the_rule_where_the_cpu_does() {
    let cfg = MergeConfig {
        relative_evidence: Some(on(None)),
        ..config(true)
    };
    assert_eq!(BandMerge::new_released_refusal(cfg), None);
    let released = BandMerge::new_released(W, H, 2, cfg);
    let mut let_go = BandMerge::new(W, H, 2, cfg);
    assert_eq!(let_go.relative_evidence_levels(), 2..5);
    let_go.release_external_totals();
    for m in [&released, &let_go] {
        assert_eq!(m.external_fold_refusal(), None);
        assert_eq!(m.config().relative_evidence, Some(on(None)));
        assert!(m.relative_evidence_levels().is_empty());
        assert_eq!(m.relative_evidence_floats(), 0);
    }
    let averaged = MergeConfig {
        mean_coarse: 1,
        ..cfg
    };
    let why = "coarse bands are averaged (STREHL_PYRAMID_MEAN_COARSE)";
    assert_eq!(BandMerge::new_released_refusal(averaged), Some(why));
    let without = MergeConfig {
        relative_evidence: None,
        ..averaged
    };
    assert_eq!(BandMerge::new_released_refusal(without), None);
}

/// Slots held term by term, as a device holds them, come back as they were,
/// and are joined as `absorb` joins them.
#[test]
fn slots_from_a_device_are_the_ones_it_was_given() {
    let rule = Some(on(None));
    let (a, b) = (
        golden_fold(rule, false, 0..6),
        golden_fold(rule, false, 6..FRAMES),
    );
    let held: Vec<Vec<f32>> = b
        .relative_evidence_kept()
        .iter()
        .map(|[greatest, sums]| {
            let (n, each) = (greatest.len(), sums.len() / greatest.len());
            let by_term = (0..each * n).map(|i| sums[(i % n) * each + i / n]);
            greatest.iter().copied().chain(by_term).collect()
        })
        .collect();
    let kept = |m: &BandMerge| -> Vec<[Vec<u32>; 2]> {
        let levels = m.relative_evidence_kept();
        levels.iter().map(|l| l.map(bits)).collect()
    };
    let (mut copied, _) = new_merge(rule, false);
    let mut joined = a.clone();
    let mut absorbed = a;
    absorbed.absorb(&b);
    for (k, held) in copied.relative_evidence_levels().zip(&held) {
        copied.put_relative_evidence(k, held, false);
        joined.put_relative_evidence(k, held, true);
    }
    assert_eq!(held.len(), 3);
    assert!(kept(&copied) == kept(&b));
    assert!(kept(&joined) == kept(&absorbed));
    assert!(kept(&joined) != kept(&b));
    // Nothing folded yet: a device's zero is the least evidence.
    let (mut none, _) = new_merge(rule, false);
    let fresh = kept(&none);
    none.put_relative_evidence(2, &vec![0.0; held[0].len()], false);
    assert!(kept(&none) == fresh);
}

/// Two halves absorbed, and two halves given one greatest evidence, against the
/// whole stack folded in one go.
#[test]
fn halves_are_parts_of_the_whole() {
    let rule = Some(on(None));
    let whole = golden_fold(rule, false, 0..FRAMES);
    // The first half has the texture's plane and the second the bright one's.
    let mut a = golden_fold(rule, false, 0..6);
    let mut b = golden_fold(rule, false, 6..FRAMES);
    let mut joined = a.clone();
    joined.absorb(&b);
    let mut worst = 0.0_f32;
    for k in 2..5 {
        for c in 0..2 {
            worst = worst.max(largest(&selected(&joined, k, c), &selected(&whole, k, c)));
        }
    }
    println!("joined against whole: {worst} DN");
    assert!(worst <= GOLDEN_BOUND, "{worst}");

    let alone = selected(&b, 2, 0);
    a.share_relative_evidence(&mut b);
    let greatest = |m: &BandMerge| m.relative.as_ref().unwrap().greatest_bits();
    assert_eq!(greatest(&a), greatest(&whole));
    assert_eq!(greatest(&b), greatest(&whole));
    // Shared, the second half's planes are held to the texture's evidence.
    let shared = largest(&selected(&b, 2, 0), &alone);
    println!("the second half moves by {shared} DN when it shares");
    assert!(shared > 1.0, "{shared}");
    // Raising both first changes nothing for the whole they are joined to.
    a.absorb(&b);
    assert_eq!(finish(&a), finish(&joined));
}

#[test]
fn a_reset_merge_is_a_new_one() {
    let (mut m, mut ws) = new_merge(Some(on(None)), true);
    add(&mut m, &mut ws, &[golden_frame(3, 0), golden_frame(3, 1)]);
    m.reset_for_reuse();
    for j in 5..9 {
        add(&mut m, &mut ws, &[golden_frame(j, 0), golden_frame(j, 1)]);
    }
    let fresh = golden_fold(Some(on(None)), true, 5..9);
    for (a, b) in finish(&m).iter().zip(&finish(&fresh)) {
        assert_eq!(bits(a), bits(b));
    }
}

#[test]
#[should_panic(expected = "different rule of evidence")]
fn halves_with_and_without_the_rule_do_not_join() {
    let mut a = golden_fold(Some(on(None)), false, 0..1);
    a.absorb(&golden_fold(None, false, 1..2));
}

/// How much of a dark texture is left beside a bright thing: 1 is all of it.
///
/// The texture is sharp at plane 3 and stands above its noise there, or no
/// evidence could tell its plane; a small light, sharp at plane 12, spreads
/// over it in the planes between. The texture's part of a picture is half the
/// difference of the stack with it and the stack with its negative.
fn texture_left(rule: Option<RelativeEvidence>, wrong_depth: bool) -> f64 {
    let sizes = level_sizes(W, H, 4);
    let n = 15;
    // Whole texture: patches of 1, 4 and 8 px.
    let texture = |x: usize, y: usize, d: usize| -> f32 {
        let part = |s: usize, c: usize| (draw(x / s, y / s, c) - 511) as f32 / 512.0;
        let fade = |per_plane: f32| (-per_plane * d as f32).exp();
        60.0 * fade(1.2) * part(1, 1)
            + 30.0 * fade(0.3) * part(4, 2)
            + 30.0 * fade(0.1) * part(8, 3)
    };
    let picture = |sign: f32| -> Vec<f32> {
        let (mut m, mut ws) = new_merge(rule, true);
        let frame = |j: usize| -> Vec<f32> {
            let s = 2.0 + 1.5 * j.abs_diff(12) as f32;
            (0..W * H)
                .map(|i| {
                    let (x, y) = (i % W, i / W);
                    let (dx, dy) = (x as f32 - 80.0, y as f32 - 64.0);
                    let light = 60_000.0 / (s * s) * (-(dx * dx + dy * dy) / (2.0 * s * s)).exp();
                    let grain = (draw(x, y, 100 + j) - 511) as f32 / 256.0;
                    100.0 + light + sign * texture(x, y, j.abs_diff(3)) + grain
                })
                .collect()
        };
        let mut evidence = Vec::new();
        if wrong_depth {
            for j in 0..n {
                add(&mut m, &mut ws, &[frame(j), frame(j)]);
                evidence.push(ws.chain.seen.clone());
            }
            m.reset_for_reuse();
        }
        for j in 0..n {
            ws.chain.planted = wrong_depth.then(|| evidence[(j + 6) % n].clone());
            add(&mut m, &mut ws, &[frame(j), frame(j)]);
        }
        m.finish(&mut Workspace::new(&sizes)).swap_remove(0)
    };
    let (up, down) = (picture(1.0), picture(-1.0));
    let (mut with, mut of) = (0.0, 0.0);
    for i in 0..W * H {
        let (x, y) = (i % W, i / W);
        let far = (x as f32 - 80.0).hypot(y as f32 - 64.0);
        if (14.0..34.0).contains(&far) {
            let t = f64::from(texture(x, y, 0));
            with += t * f64::from(up[i] - down[i]) / 2.0;
            of += t * t;
        }
    }
    with / of
}

#[test]
fn texture_beside_a_bright_thing_is_kept() {
    let today = texture_left(None, false);
    let ruled = texture_left(Some(on(None)), false);
    let wrong = texture_left(Some(on(None)), true);
    println!("texture left: today {today:.3}, with the rule {ruled:.3}, wrong depth {wrong:.3}");
    assert!(today < 0.8, "{today}");
    assert!(ruled > 0.9, "{ruled}");
    assert!(wrong < today + 0.05, "{wrong}");
}

//! The watch on the winning plane and the carried thresholds: what they say, and
//! that they change nothing.

use super::*;
use crate::evidence_slots::{LIVE, TAIL};

const W: usize = 96;
const H: usize = 64;
const FRAMES: usize = 9;
const BETA: [f32; 3] = [0.55, 0.15, 0.04];

/// Plane `j`: texture whose strength peaks at plane 4, on a smooth ground, with
/// its own grain.
fn frame(j: usize) -> Vec<f32> {
    let draw = |x: usize, y: usize, s: usize| {
        let mut h = (x * 73_856_093) ^ (y * 19_349_663) ^ (s * 83_492_791);
        h = (h ^ (h >> 13)).wrapping_mul(2_654_435_761) & 0xffff_ffff;
        ((h >> 7) % 1024) as f32 - 511.5
    };
    let sharp = 1.0 / (1 + j.abs_diff(4) * j.abs_diff(4)) as f32;
    (0..W * H)
        .map(|i| {
            let (x, y) = (i % W, i / W);
            let detail = if x < W / 2 {
                draw(x, y, 1) * sharp
            } else {
                0.0
            };
            900.0 + detail + 0.05 * draw(x, y, 100 + j)
        })
        .collect()
}

fn merge(rule: Option<RelativeEvidence>) -> BandMerge {
    BandMerge::new(
        W,
        H,
        3,
        MergeConfig {
            bands: 3,
            relative_evidence: rule,
            ..Default::default()
        },
    )
}

/// Fold planes `which`, `watch` looking on when there is one.
fn fold(m: &mut BandMerge, which: impl Iterator<Item = usize>, watch: &mut Option<Box<Watch>>) {
    let mut ws = FrameWorkspace::new(&m.sizes.clone(), 3);
    for j in which {
        let f = frame(j);
        let var: Vec<f32> = f.iter().map(|v| 4.0 + v.max(0.0) / 3.0).collect();
        if let Some(w) = watch {
            w.next_plane(j);
        }
        m.watch(watch.take());
        ws.next_frame();
        m.add_frame_with_gain(&[&f, &f, &f], &f, &var, Some(&BETA), &mut ws);
        *watch = m.watch(None);
    }
}

fn bits(planes: &[Vec<f32>]) -> Vec<Vec<u32>> {
    let one = |p: &Vec<f32>| p.iter().map(|v| v.to_bits()).collect();
    planes.iter().map(one).collect()
}

#[test]
fn a_watched_fold_gives_the_same_bits_and_its_sums_are_the_folds() {
    let mut plain = merge(None);
    fold(&mut plain, 0..FRAMES, &mut None);
    let mut seen = merge(None);
    let mut watch = Some(Box::new(Watch::new(&seen)));
    fold(&mut seen, 0..FRAMES, &mut watch);
    let mut ws = Workspace::new(&plain.sizes);
    assert_eq!(bits(&plain.finish(&mut ws)), bits(&seen.finish(&mut ws)));
    let watch = watch.expect("came back");
    for k in 0..seen.sizes.len() {
        for (s, d) in watch.sum[k].iter().zip(&seen.den[k]) {
            assert!((s - f64::from(*d)).abs() <= 1e-5 * s.abs(), "{k}: {s} {d}");
        }
    }
    // The textured half is plane 4's at the finest level.
    let inside = (8..H - 8).flat_map(|y| (8..W / 2 - 8).map(move |x| y * W + x));
    let (won, all) = inside.fold((0, 0), |(won, all), j| {
        (won + usize::from(watch.winner()[0][j] == 4), all + 1)
    });
    assert!(won * 100 >= all * 95, "{won} of {all}");
}

#[test]
fn halves_share_one_watch_and_name_the_same_winners() {
    let mut whole = merge(None);
    let mut one = Some(Box::new(Watch::new(&whole)));
    fold(&mut whole, 0..FRAMES, &mut one);
    let (mut even, mut odd) = (merge(None), merge(None));
    let mut two = Some(Box::new(Watch::new(&even)));
    fold(&mut even, (0..FRAMES).step_by(2), &mut two);
    fold(&mut odd, (1..FRAMES).step_by(2), &mut two);
    assert_eq!(one.unwrap().winner(), two.unwrap().winner());
}

#[test]
fn under_the_rule_the_watch_weighs_what_the_finish_weighs() {
    let finer = RelativeEvidence {
        finest: 1,
        ..RelativeEvidence::with_floor()
    };
    for rule in [
        RelativeEvidence::reviewed(),
        RelativeEvidence::with_floor(),
        finer,
    ] {
        let mut m = merge(Some(rule));
        fold(&mut m, 0..FRAMES, &mut None);
        let mut watch = Some(Box::new(Watch::new(&m)));
        fold(&mut merge(Some(rule)), 0..FRAMES, &mut watch);
        let watch = watch.expect("came back");
        let mut moved = 0;
        for (i, [greatest, sums]) in m.relative_evidence_kept().into_iter().enumerate() {
            let each = sums.len() / greatest.len();
            for (j, (g, s)) in greatest.iter().zip(sums.chunks_exact(each)).enumerate() {
                let Some(gains) = rule.rule.gains(*g, m.cfg.gate) else {
                    continue;
                };
                let kept: f64 = (0..=LIVE)
                    .map(|slot| f64::from(gains[slot]) * f64::from(s[slot * each / SLOTS]))
                    .sum();
                let sum = watch.sum[rule.finest + i][j];
                assert!((sum - kept).abs() <= 1e-4 * kept, "{i} {j}: {sum} {kept}");
                moved += usize::from(gains[TAIL] < 0.5);
            }
        }
        assert!(
            moved > 0,
            "the rule did nothing here, so this tested nothing"
        );
    }
}

#[test]
fn carried_thresholds_are_used_and_are_what_was_given() {
    let mut m = merge(None);
    fold(&mut m, 0..FRAMES, &mut None);
    let own = m.gate_thresholds();
    assert_eq!(own.len(), m.sizes.len() - 1);
    let mut ws = Workspace::new(&m.sizes);
    let before = bits(&m.finish(&mut ws));
    m.carry_thresholds(own.clone());
    assert_eq!(before, bits(&m.finish(&mut ws)));
    // Thresholds out of reach: nothing may select, which must show.
    let far = EnsembleThresholds {
        measured: true,
        dominance: (1e9, 2e9),
        coherence: (1e9, 2e9),
        wide: (1e9, 2e9),
    };
    m.carry_thresholds(vec![far; own.len()]);
    assert_eq!(m.gate_thresholds(), vec![far; own.len()]);
    assert_ne!(before, bits(&m.finish(&mut ws)));
}

//! F3 (moved colours): the plumbing is exact, the move is the move asked
//! for, and a frame never folded reads as zero.

use super::*;
use std::sync::{Arc, Mutex};

/// Deterministic values in `[-scale/2, scale/2)`.
fn noise(seed: u64, n: usize, scale: f32) -> Vec<f32> {
    let mut s = seed | 1;
    (0..n)
        .map(|_| {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            ((s >> 40) as f32 / (1u64 << 24) as f32 - 0.5) * scale
        })
        .collect()
}

fn bits(v: &[f32]) -> Vec<u32> {
    v.iter().map(|x| x.to_bits()).collect()
}

const RED: [usize; 4] = SITE_LIFT_SLOTS[0];
const GREEN: [usize; 4] = SITE_LIFT_SLOTS[1];

/// Twelve-plane frames, a different textured scene each, with noise.
fn frames(w: usize, h: usize, count: usize) -> Vec<Vec<Vec<f32>>> {
    (0..count)
        .map(|f| {
            (0..12)
                .map(|p| {
                    let n = noise((f * 12 + p) as u64 * 7919 + 3, w * h, 60.0);
                    (0..w * h)
                        .map(|i| {
                            let (x, y) = ((i % w) as f32, (i / w) as f32);
                            500.0
                                + 300.0 * (x * 0.11 * (f + 1) as f32).sin() * (y * 0.07).cos()
                                + n[i]
                        })
                        .collect()
                })
                .collect()
        })
        .collect()
}

/// Fold `frames`, setting each frame's mix from `mix` when the merge moves
/// colours.
fn fold(merge: &mut BandMerge, frames: &[Vec<Vec<f32>>], mix: &dyn Fn(usize) -> ColourMix) {
    let sizes = merge.sizes().to_vec();
    let n = sizes[0].pixels();
    let mut fws = FrameWorkspace::new(&sizes, frames[0].len());
    for (j, f) in frames.iter().enumerate() {
        let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
        let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        let var = vec![4.0f32; n];
        fws.next_frame();
        if !merge.colour_planes().is_empty() {
            merge.set_colour_mix(mix(j));
        }
        merge.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
    }
}

fn ring_for(merge: &BandMerge, slots: usize) -> Arc<Mutex<WeightRing>> {
    Arc::new(Mutex::new(WeightRing::new(merge.sizes(), slots)))
}

/// A mix of a frame's own green weight, share one, is today's fold to the
/// bit: the colour's weight is `0 + 1 w`, its denominator the shared one's.
#[test]
fn moving_a_colour_by_nothing_is_todays_fold() {
    let (w, h) = (70usize, 50usize);
    let fr = frames(w, h, 5);
    let cfg = MergeConfig::default();
    let mut today = BandMerge::new(w, h, 12, cfg);
    fold(&mut today, &fr, &|_| unreachable!());
    let mut moved = BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]);
    let ring = ring_for(&moved, 2);
    moved.set_colour_ring(ring);
    fold(&mut moved, &fr, &|j| ColourMix {
        write: j,
        terms: vec![vec![(j, 1.0)]],
    });
    let a = today.finish(&mut Workspace::new(today.sizes()));
    let b = moved.finish(&mut Workspace::new(moved.sizes()));
    for (c, (x, y)) in a.iter().zip(&b).enumerate() {
        assert_eq!(bits(x), bits(y), "plane {c}");
    }
}

/// Red's planes are green's series displaced by two frames. Moved by two
/// frames, red's totals are the totals of green over the frames it reads,
/// bit for bit: the same weights, added in the same order.
#[test]
fn a_colour_moved_by_its_offset_reads_green_where_green_was() {
    let (w, h) = (64usize, 48usize);
    let s = 2usize;
    let base = frames(w, h, 7);
    // Frame j's red is frame (j - s)'s green; zero before.
    let shifted: Vec<Vec<Vec<f32>>> = (0..base.len())
        .map(|j| {
            let mut f = base[j].clone();
            for (r, g) in RED.iter().zip(GREEN) {
                f[*r] = if j >= s {
                    base[j - s][g].clone()
                } else {
                    vec![0.0; w * h]
                };
            }
            f
        })
        .collect();
    let cfg = MergeConfig::default();
    let mut moved = BandMerge::new(w, h, 12, cfg)
        .with_site_lift(false)
        .with_colour_planes(&[RED]);
    moved.set_colour_ring(ring_for(&moved, s + 1));
    fold(&mut moved, &shifted, &|j| ColourMix {
        write: j,
        terms: vec![if j >= s {
            vec![(j - s, 1.0)]
        } else {
            Vec::new()
        }],
    });
    let mut partial = BandMerge::new(w, h, 12, cfg).with_site_lift(false);
    fold(&mut partial, &base[..base.len() - s], &|_| unreachable!());
    let nl = moved.sizes().len();
    let planes = 12;
    let m = moved.totals_mut();
    let (m_num, m_usum, m_cden) = (m.num.to_vec(), m.usum.to_vec(), m.cden.to_vec());
    let p = partial.totals_mut();
    for k in 0..nl {
        assert_eq!(bits(&m_cden[k]), bits(&p.den[k]), "red's den, level {k}");
        for (r, g) in RED.iter().zip(GREEN) {
            assert_eq!(
                bits(&m_num[k * planes + r]),
                bits(&p.num[k * planes + g]),
                "num, level {k}, plane {r}"
            );
            assert_eq!(
                bits(&m_usum[k * planes + r]),
                bits(&p.usum[k * planes + g]),
                "usum, level {k}, plane {r}"
            );
        }
    }
}

/// The placebo of the test above: moved the wrong way (a frame's red with
/// the green weight two frames later is not available causally, so read the
/// frame's own) the totals differ.
#[test]
fn the_same_colour_not_moved_does_not_read_green_where_green_was() {
    let (w, h) = (64usize, 48usize);
    let base = frames(w, h, 6);
    let cfg = MergeConfig::default();
    let mut a = BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]);
    a.set_colour_ring(ring_for(&a, 3));
    fold(&mut a, &base, &|j| ColourMix {
        write: j,
        terms: vec![vec![(j, 1.0)]],
    });
    let mut b = BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]);
    b.set_colour_ring(ring_for(&b, 3));
    fold(&mut b, &base, &|j| ColourMix {
        write: j,
        terms: vec![if j >= 2 {
            vec![(j - 2, 1.0)]
        } else {
            Vec::new()
        }],
    });
    let (ta, tb) = (a.totals_mut().num.to_vec(), b.totals_mut().num.to_vec());
    assert_ne!(bits(&ta[RED[0]]), bits(&tb[RED[0]]));
    // Green is untouched by the move.
    assert_eq!(bits(&ta[GREEN[0]]), bits(&tb[GREEN[0]]));
}

/// A term naming a frame whose slot holds another frame (planned, never
/// folded) is dropped, so it reads as zero rather than a stale weight.
#[test]
fn a_frame_never_written_reads_as_zero() {
    let mut tags = vec![None; 3];
    let first = ColourMix {
        write: 0,
        terms: vec![vec![(0, 1.0)]],
    };
    assert_eq!(first.resolve(&mut tags), (0, vec![vec![(0, 1.0)]]));
    // Frame 1 was planned and never folded; frame 3 reads 1 and 3. Slot 0
    // now holds 3, slot 1 never held 1.
    let later = ColourMix {
        write: 3,
        terms: vec![vec![(1, 0.5), (3, 0.5)]],
    };
    assert_eq!(later.resolve(&mut tags), (0, vec![vec![(0, 0.5)]]));
}

/// The colour denominators absorb as `den` does: two half-stacks absorbed
/// give the totals one merge of every frame gives, up to the order of the
/// additions (checked to rounding), and an equal split gives equal bits.
#[test]
fn moved_colour_denominators_absorb() {
    let (w, h) = (48usize, 40usize);
    let fr = frames(w, h, 4);
    let cfg = MergeConfig::default();
    let ring = |m: &BandMerge| ring_for(m, 2);
    let mix = |j: usize| ColourMix {
        write: j,
        terms: vec![if j >= 1 {
            vec![(j - 1, 1.0)]
        } else {
            Vec::new()
        }],
    };
    let mut whole = BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]);
    whole.set_colour_ring(ring(&whole));
    fold(&mut whole, &fr, &mix);
    let mut a = BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]);
    let shared = ring(&a);
    a.set_colour_ring(shared.clone());
    let mut b = BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]);
    b.set_colour_ring(shared);
    let sizes = a.sizes().to_vec();
    let n = sizes[0].pixels();
    let mut fws = FrameWorkspace::new(&sizes, 12);
    let var = vec![4.0f32; n];
    for (j, f) in fr.iter().enumerate() {
        let m = if j % 2 == 0 { &mut a } else { &mut b };
        let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
        let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(x, y)| 0.5 * (x + y)).collect();
        fws.next_frame();
        m.set_colour_mix(mix(j));
        m.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
    }
    a.absorb(&b);
    let (x, y) = (
        whole.totals_mut().cden.to_vec(),
        a.totals_mut().cden.to_vec(),
    );
    for (k, (p, q)) in x.iter().zip(&y).enumerate() {
        for (u, v) in p.iter().zip(q) {
            assert!(
                (u - v).abs() <= 1e-5 * u.abs().max(1e-30),
                "level {k}: {u} {v}"
            );
        }
    }
}

/// A planted depth edge: a neutral texture whose left half is in focus at
/// frame 3 and right half at frame 9, red focused two frames later than
/// green and blue. Folded with red moved by its offset (the push with the
/// end rule), red's difference from green at the edge and inside each half
/// is smaller than with today's shared weights; moved by twice the offset
/// (a wrong plane) it is larger than moved right. Returns nothing: asserts.
#[test]
fn a_planted_depth_edge_gains_no_fringe_when_red_is_moved() {
    let (w, h, n) = (96usize, 48usize, 14usize);
    let texture = noise(77, w * h, 400.0);
    let blur = |radius: usize| -> Vec<f32> {
        // Separable box blur of the texture, edge clamped.
        let r = radius as isize;
        let pass = |src: &[f32], horizontal: bool| -> Vec<f32> {
            (0..w * h)
                .map(|i| {
                    let (x, y) = ((i % w) as isize, (i / w) as isize);
                    let mut s = 0.0;
                    for t in -r..=r {
                        let (xx, yy) = if horizontal {
                            ((x + t).clamp(0, w as isize - 1), y)
                        } else {
                            (x, (y + t).clamp(0, h as isize - 1))
                        };
                        s += src[yy as usize * w + xx as usize];
                    }
                    s / (2 * r + 1) as f32
                })
                .collect()
        };
        pass(&pass(&texture, true), false)
    };
    let blurs: Vec<Vec<f32>> = (0..16).map(blur).collect();
    let focus = |x: usize| if x < w / 2 { 3isize } else { 9 };
    let frames: Vec<Vec<Vec<f32>>> = (0..n as isize)
        .map(|j| {
            (0..12)
                .map(|p| {
                    let lag = if RED.contains(&p) { 2 } else { 0 };
                    (0..w * h)
                        .map(|i| {
                            let d = (j - lag - focus(i % w)).unsigned_abs().min(15);
                            1000.0 + blurs[d][i]
                        })
                        .collect()
                })
                .collect()
        })
        .collect();
    // The push of `colour-focus.rs`: green i lands at i + d min(i / ceil(d), 1),
    // clamped to the last frame, split linearly (integer d here: no split).
    let push = |d: usize| -> Vec<Vec<(usize, f32)>> {
        let mut out = vec![Vec::new(); n];
        for i in 0..n {
            let p = (i + d * i.min(d) / d).min(n - 1);
            out[p].push((i, 1.0f32));
        }
        out
    };
    let fringe = |merge: BandMerge, terms: Option<Vec<Vec<(usize, f32)>>>| -> [f32; 2] {
        let mut merge = merge;
        if terms.is_some() {
            merge.set_colour_ring(ring_for(&merge, n));
        }
        let terms = terms.unwrap_or_default();
        fold(&mut merge, &frames, &|j| ColourMix {
            write: j,
            terms: vec![terms[j].clone()],
        });
        let out = merge.finish(&mut Workspace::new(merge.sizes()));
        // |R - G| at the edge's columns, and away from it (rows 8..h-8).
        let (r, g) = (&out[RED[0]], &out[GREEN[0]]);
        let mean = |cols: &mut dyn Iterator<Item = usize>| -> f32 {
            let cols: Vec<usize> = cols.collect();
            let mut s = 0.0;
            let mut k = 0;
            for y in 8..h - 8 {
                for &x in &cols {
                    s += (r[y * w + x] - g[y * w + x]).abs();
                    k += 1;
                }
            }
            s / k as f32
        };
        [
            mean(&mut (w / 2 - 4..w / 2 + 4)),
            mean(&mut (8..w / 2 - 8).chain(w / 2 + 8..w - 8)),
        ]
    };
    let cfg = MergeConfig::default();
    let today = fringe(BandMerge::new(w, h, 12, cfg), None);
    let moved = fringe(
        BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]),
        Some(push(2)),
    );
    let wrong = fringe(
        BandMerge::new(w, h, 12, cfg).with_colour_planes(&[RED]),
        Some(push(4)),
    );
    assert!(
        moved[0] < today[0] && moved[1] < today[1],
        "moved {moved:?} against today {today:?}"
    );
    assert!(
        wrong[0] > moved[0] && wrong[1] > moved[1],
        "wrong plane {wrong:?} against moved {moved:?}"
    );
    eprintln!(
        "planted depth edge |R - G| at the edge, inside: today {today:?}, moved {moved:?}, wrong plane {wrong:?}"
    );
}

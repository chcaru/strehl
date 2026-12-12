//! Arm A8 of the frontier plan's F2 ([`LIFTED_EXPONENT_ENV`]): the switch,
//! the wiring control (the arm at the election's own exponent with the gain
//! off gives the election's bits, also after `absorb`), and a known truth
//! (frames of one scene with independent noise: a lower exponent on the
//! lifted planes lowers their error against the scene, and leaves `LL`).

use super::lifted_arm::lifted_exponent_from;
use super::*;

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

/// The site of each twelve-plane slot, from [`SITE_LIFT_SLOTS`] (site order
/// `(0,0), (1,0), (0,1), (1,1)` per colour).
pub(super) fn site_of(slot: usize) -> (usize, usize) {
    for colour in SITE_LIFT_SLOTS {
        if let Some(j) = colour.iter().position(|&s| s == slot) {
            return [(0, 0), (1, 0), (0, 1), (1, 1)][j];
        }
    }
    unreachable!("slot {slot}")
}

/// One scene at every plane's photosite, `w x h` quads, plus noise.
fn frame(
    scene: &dyn Fn(f32, f32) -> f32,
    w: usize,
    h: usize,
    seed: u64,
    amp: f32,
) -> Vec<Vec<f32>> {
    (0..12)
        .map(|slot| {
            let (dx, dy) = site_of(slot);
            let n = noise(seed * 131 + slot as u64 * 7919 + 5, w * h, amp);
            (0..w * h)
                .map(|i| scene((2 * (i % w) + dx) as f32, (2 * (i / w) + dy) as f32) + n[i])
                .collect()
        })
        .collect()
}

fn fold(merge: &mut BandMerge, frames: &[Vec<Vec<f32>>]) {
    let sizes = merge.sizes().to_vec();
    let n = sizes[0].pixels();
    let mut fws = FrameWorkspace::new(&sizes, 12);
    for f in frames {
        let refs: Vec<&[f32]> = f.iter().map(|v| v.as_slice()).collect();
        let luma: Vec<f32> = f[1].iter().zip(&f[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        let var = vec![4.0f32; n];
        fws.next_frame();
        merge.add_frame_with_gain(&refs, &luma, &var, None, &mut fws);
    }
}

fn bits(planes: &[Vec<f32>]) -> Vec<u32> {
    planes.iter().flatten().map(|v| v.to_bits()).collect()
}

fn arm(p: f32, gain: bool) -> Option<LiftedExponent> {
    Some(LiftedExponent { p, levels: 2, gain })
}

#[test]
fn the_switch_reads_its_values_and_refuses_others() {
    assert_eq!(lifted_exponent_from(None, None, None), Ok(None));
    assert_eq!(lifted_exponent_from(Some("off"), Some("3"), None), Ok(None));
    assert_eq!(
        lifted_exponent_from(Some("1"), None, None),
        Ok(Some(LiftedExponent {
            p: 1.0,
            levels: 2,
            gain: true
        }))
    );
    assert_eq!(
        lifted_exponent_from(Some(" 2.5 "), Some("1"), Some("off")),
        Ok(Some(LiftedExponent {
            p: 2.5,
            levels: 1,
            gain: false
        }))
    );
    for bad in ["0", "-1", "9", "nan", "one"] {
        assert!(
            lifted_exponent_from(Some(bad), None, None).is_err(),
            "{bad}"
        );
    }
    assert!(lifted_exponent_from(Some("1"), Some("4"), None).is_err());
    assert!(lifted_exponent_from(Some("1"), None, Some("on")).is_err());
}

#[test]
fn the_arm_is_off_where_nothing_is_lifted() {
    let cfg = MergeConfig::default();
    let plain = BandMerge::new(32, 32, 12, cfg)
        .with_site_lift(false)
        .with_lifted_arm(arm(1.0, true));
    assert!(plain.lifted.is_none());
    let four = BandMerge::new(32, 32, 4, cfg).with_lifted_arm(arm(1.0, true));
    assert!(four.lifted.is_none());
    let on = BandMerge::new(32, 32, 12, cfg)
        .with_site_lift(true)
        .with_lifted_arm(arm(1.0, true));
    assert!(on.lifted.is_some());
    assert!(
        on.external_fold_refusal().is_some(),
        "the device cannot fold the arm"
    );
}

fn scene(px: f32, py: f32) -> f32 {
    600.0 + 150.0 * (px * 1.9).sin() * (py * 1.3).cos() + 90.0 * (px * 0.31 + py * 0.23).sin()
}

/// The wiring control (fold.md F2, criterion 7): at the election's own
/// exponent with the gain off the arm resolves the election's bits, folded
/// in one merge and folded in two merges absorbed.
#[test]
fn the_arm_at_the_elections_exponent_gives_its_bits() {
    let (w, h) = (96usize, 72usize);
    let frames: Vec<_> = (0..5).map(|f| frame(&scene, w, h, f, 30.0)).collect();
    let cfg = MergeConfig::default();
    let nb = level_sizes(w, h, cfg.bands).len() - 1;
    // A pyramid this small ramps its exponent below the cap at level 1, so
    // the control runs on level 0 alone (on a full frame levels 0 and 1 are
    // both at the cap, 8).
    let p0 = cfg.exponent_at(0, nb);
    let wired = Some(LiftedExponent {
        p: p0,
        levels: 1,
        gain: false,
    });
    let run = |a: Option<LiftedExponent>, split: bool| {
        let new = || {
            BandMerge::new(w, h, 12, cfg)
                .with_site_lift(true)
                .with_lifted_arm(a)
        };
        let mut m = new();
        if split {
            let mut rest = new();
            fold(&mut m, &frames[..2]);
            fold(&mut rest, &frames[2..]);
            m.absorb(&rest);
        } else {
            fold(&mut m, &frames);
        }
        assert_eq!(m.lifted.is_some(), a.is_some());
        m.finish(&mut Workspace::new(m.sizes()))
    };
    for split in [false, true] {
        let election = run(None, split);
        assert_eq!(bits(&election), bits(&run(wired, split)), "split {split}");
        // Not vacuous: a lower exponent changes the picture.
        let softer = run(arm(1.0, false), split);
        assert_ne!(bits(&election), bits(&softer), "split {split}");
        assert!(softer.iter().flatten().all(|v| v.is_finite()));
    }
}

/// Known truth: frames of one sharp scene with independent noise. Every
/// frame holds the scene equally, so the best estimate is their mean; the
/// election at exponent 8 follows its noisy weights to one or two frames,
/// exponent 1 averages more. On the lifted planes (each colour's site
/// differences) the arm's error against the scene must fall, and the
/// colours' quad means (`LL`) must not move.
#[test]
fn a_lower_exponent_lowers_the_lifted_planes_error_against_the_scene() {
    let (w, h) = (96usize, 72usize);
    let frames: Vec<_> = (0..9).map(|f| frame(&scene, w, h, 100 + f, 60.0)).collect();
    let truth = frame(&scene, w, h, 0, 0.0);
    let cfg = MergeConfig {
        hull: Hull::Unclamped,
        ..Default::default()
    };
    let run = |a: Option<LiftedExponent>| {
        let mut m = BandMerge::new(w, h, 12, cfg)
            .with_site_lift(true)
            .with_lifted_arm(a);
        fold(&mut m, &frames);
        m.finish(&mut Workspace::new(m.sizes()))
    };
    // Per colour: the quad mean's error and the site differences' error.
    let errors = |out: &[Vec<f32>]| {
        let (mut mean_err, mut diff_err) = (0f64, 0f64);
        for colour in SITE_LIFT_SLOTS {
            for i in 0..w * h {
                let e: Vec<f64> = colour
                    .iter()
                    .map(|&s| f64::from(out[s][i] - truth[s][i]))
                    .collect();
                let m = e.iter().sum::<f64>() / 4.0;
                mean_err += m * m;
                diff_err += e.iter().map(|x| (x - m).powi(2)).sum::<f64>();
            }
        }
        (mean_err, diff_err)
    };
    let (m8, d8) = errors(&run(None));
    let (m1, d1) = errors(&run(arm(1.0, false)));
    assert!(
        d1 < 0.8 * d8,
        "site differences: exponent 1 {d1}, election {d8}"
    );
    assert!(
        (m1 - m8).abs() < 0.05 * m8,
        "quad means moved: exponent 1 {m1}, election {m8}"
    );
}

#[test]
fn the_matched_switches_read_their_values_and_refuse_others() {
    use super::matched_fine::matched_fine_from;
    let env = |pairs: &'static [(&'static str, &'static str)]| {
        move |n: &str| {
            pairs
                .iter()
                .find(|(k, _)| *k == n)
                .map(|(_, v)| v.to_string())
        }
    };
    assert_eq!(matched_fine_from(&env(&[])), Ok(None));
    assert_eq!(
        matched_fine_from(&env(&[("STREHL_FUSION", "depth")])),
        Ok(None)
    );
    assert_eq!(
        matched_fine_from(&env(&[("STREHL_FUSION", "matched")])),
        Ok(Some(MatchedFine::default()))
    );
    let c = matched_fine_from(&env(&[
        ("STREHL_FUSION", "matched"),
        ("STREHL_FUSION_GATE", "off"),
        ("STREHL_FUSION_GATE_P", "10,40"),
        ("STREHL_FUSION_POOL", "0"),
    ]))
    .unwrap()
    .unwrap();
    assert!(!c.gate && c.gate_p == (10.0, 40.0) && c.pool == 0 && !c.all_slots);
    let all = matched_fine_from(&env(&[
        ("STREHL_FUSION", "matched"),
        ("STREHL_FUSION_BANDS", "all"),
    ]))
    .unwrap()
    .unwrap();
    assert!(all.all_slots);
    for bad in [
        &[
            ("STREHL_FUSION", "matched"),
            ("STREHL_FUSION_GATE_P", "40,10"),
        ][..],
        &[
            ("STREHL_FUSION", "matched"),
            ("STREHL_FUSION_BANDS", "fine+dark"),
        ][..],
        &[("STREHL_FUSION", "matched"), ("STREHL_FUSION_POOL", "3")][..],
    ] {
        let owned: Vec<(String, String)> = bad
            .iter()
            .map(|(k, v)| (k.to_string(), v.to_string()))
            .collect();
        let var = |n: &str| owned.iter().find(|(k, _)| k == n).map(|(_, v)| v.clone());
        assert!(matched_fine_from(&var).is_err(), "{bad:?}");
    }
}

/// F-A's wiring: with the gate closed everywhere (every admitted coefficient
/// above `hi`) the lifted slots keep the election's bits; open, it changes them.
#[test]
fn a_closed_gate_gives_the_elections_bits() {
    let (w, h) = (96usize, 72usize);
    let frames: Vec<_> = (0..5).map(|f| frame(&scene, w, h, 40 + f, 30.0)).collect();
    let cfg = MergeConfig::default();
    let run = |mf: Option<MatchedFine>| {
        let mut m = BandMerge::new(w, h, 12, cfg)
            .with_site_lift(true)
            .with_matched_fine(mf);
        assert_eq!(m.matched.is_some(), mf.is_some());
        fold(&mut m, &frames);
        m.finish(&mut Workspace::new(m.sizes()))
    };
    let election = run(None);
    let closed = run(Some(MatchedFine {
        gate_p: (1e-6, 2e-6),
        ..MatchedFine::default()
    }));
    assert_eq!(bits(&election), bits(&closed));
    let open = run(Some(MatchedFine {
        gate: false,
        ..MatchedFine::default()
    }));
    assert_ne!(bits(&election), bits(&open));
    assert!(open.iter().flatten().all(|v| v.is_finite()));
}

/// Known truth for F-A, as for A8: frames of one scene with independent
/// noise; with the gate open the lifted planes' error against the scene falls
/// and the quad means stay. The level gain is on: with every frame equally sharp
/// the profile is flat, not Gaussian, and `sqrt(2) S4 / S2` reads `P` 1.41 times
/// high, so the raw estimate is 1.19 times the scene (MEASURED: with the gain off
/// this test reads 5.2 times the election's error).
#[test]
fn the_matched_estimate_lowers_the_lifted_planes_error() {
    let (w, h) = (96usize, 72usize);
    let frames: Vec<_> = (0..9).map(|f| frame(&scene, w, h, 100 + f, 60.0)).collect();
    let truth = frame(&scene, w, h, 0, 0.0);
    let cfg = MergeConfig {
        hull: Hull::Unclamped,
        ..Default::default()
    };
    let run = |mf: Option<MatchedFine>| {
        let mut m = BandMerge::new(w, h, 12, cfg)
            .with_site_lift(true)
            .with_matched_fine(mf);
        fold(&mut m, &frames);
        m.finish(&mut Workspace::new(m.sizes()))
    };
    let errors = |out: &[Vec<f32>]| {
        let (mut mean_err, mut diff_err) = (0f64, 0f64);
        for colour in SITE_LIFT_SLOTS {
            for i in 0..w * h {
                let e: Vec<f64> = colour
                    .iter()
                    .map(|&s| f64::from(out[s][i] - truth[s][i]))
                    .collect();
                let m = e.iter().sum::<f64>() / 4.0;
                mean_err += m * m;
                diff_err += e.iter().map(|x| (x - m).powi(2)).sum::<f64>();
            }
        }
        (mean_err, diff_err)
    };
    let (m0, d0) = errors(&run(None));
    let (m1, d1) = errors(&run(Some(MatchedFine {
        gate: false,
        check: false,
        ..MatchedFine::default()
    })));
    assert!(
        d1 < 0.8 * d0,
        "site differences: matched {d1}, election {d0}"
    );
    assert!(
        (m1 - m0).abs() < 0.05 * m0,
        "quad means moved: {m1} against {m0}"
    );
}

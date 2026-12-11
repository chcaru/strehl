//! Lane c8b rework: phases at the same shutter, on planted groups.
use super::*;
use crate::stillness_hold::{self, HoldProbe};

const TILES: usize = 24;

/// A deterministic scatter in [-1, 1].
struct Lcg(u64);
impl Lcg {
    fn next(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((self.0 >> 11) as f64 / (1u64 << 53) as f64) * 2.0 - 1.0
    }
}

/// One group at `shutter` taken at `t` s whose detail is `detail` of the
/// quiet stand's, with a scatter of `noise` (relative).
fn group(shutter: f64, t: u64, detail: f64, noise: f64, rng: &mut Lcg) -> GroupPowers {
    let d = (detail * (1.0 + noise * rng.next())) as f32;
    GroupPowers {
        group_id: format!("g{t}"),
        shutter_s: Some(shutter),
        iso: Some(100.0),
        captured_unix_ms: Some(t * 1000),
        members: 4,
        level: vec![1000.0; TILES],
        clipped: vec![false; TILES],
        snr_b1: vec![100.0; TILES],
        cross: vec![[2e-4 * d, 1e-4 * d]; TILES],
    }
}

/// Phases in time order: (kind, groups, detail at the long shutter, at the
/// short one), 33 s a probe, a long and a short group each.
fn run(plan: &[(Phase, usize, f64, f64)], noise: f64, drift_per_probe: f64) -> Vec<PhaseGroups> {
    let mut rng = Lcg(7);
    let mut t = 1000u64;
    let mut k = 0.0;
    plan.iter()
        .map(|&(kind, n, long, short)| {
            let start = t * 1000;
            let mut groups = Vec::new();
            for _ in 0..n {
                let drift = 1.0 + drift_per_probe * k;
                groups.push(group(3.2, t, long * drift, noise, &mut rng));
                groups.push(group(0.4, t + 15, short * drift, noise, &mut rng));
                t += 33;
                k += 1.0;
            }
            PhaseGroups {
                kind,
                start_unix_ms: Some(start),
                groups,
            }
        })
        .collect()
}

use Phase::{Held as H, Released as R};

/// The reason for the rework: a disturbance that blurs the long and the
/// short exposure alike. The old pairing (the probe's long against its own
/// short) reads every probe near 1 and calls it no difference; the phases at
/// one shutter find the loss, and say it is fast.
#[test]
fn a_loss_both_exposures_share_is_missed_by_the_old_pairing_and_found_here() {
    let phases = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 0.89, 0.88), (H, 9, 1.0, 1.0)],
        0.02,
        0.0,
    );
    // The old pairing: each probe's long over its short (what the shipped
    // measure read), fed to the old verdict.
    let old: Vec<HoldProbe> = phases
        .iter()
        .flat_map(|p| {
            p.groups.chunks(2).map(move |g| {
                let ratio = f64::from(g[0].cross[0][1]) / f64::from(g[1].cross[0][1]);
                HoldProbe {
                    phase: p.kind,
                    at_unix_ms: g[0].captured_unix_ms,
                    kept: [ratio, ratio],
                    kept_err: [0.007, 0.024],
                    inconclusive: false,
                    blur_px: None,
                }
            })
        })
        .collect();
    let old = stillness_hold::measure(&old, None);
    assert_eq!(old.verdict, Verdict::NoDifference, "{:?}", old.lines);
    let c = compare(&phases, 0, 0.0);
    assert_eq!(c.verdict, Verdict::Helps, "{:?}", c.lines);
    assert!((c.arms[0].kept[1] - 0.89).abs() < 0.02, "{:?}", c.arms[0]);
    assert!((c.arms[1].kept[1] - 0.88).abs() < 0.02, "{:?}", c.arms[1]);
    assert_eq!(c.speed.as_deref(), Some("fast"));
    assert!(c.lines[1].contains("will not escape"), "{:?}", c.lines);
}

#[test]
fn only_the_long_exposure_losing_is_a_slow_disturbance() {
    let phases = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 0.9, 1.0), (H, 9, 1.0, 1.0)],
        0.02,
        0.0,
    );
    let c = compare(&phases, 0, 0.0);
    assert_eq!(c.verdict, Verdict::Helps);
    assert_eq!(c.arms[1].verdict, Verdict::NoDifference);
    assert_eq!(c.speed.as_deref(), Some("slow"));
}

/// A slow drift through the run is not the hold's doing: judged against the
/// held phases on both sides it reads no difference. Failing input first:
/// against the held phase before it alone (no held phase after) the same
/// drift reads as a loss.
#[test]
fn a_drift_is_judged_against_the_neighbours_on_both_sides() {
    let one_side = run(&[(H, 9, 1.0, 1.0), (R, 9, 1.0, 1.0)], 0.005, -0.004);
    let fooled = compare(&one_side, 0, 0.0);
    assert_eq!(fooled.verdict, Verdict::Helps);
    // ... and says that it could be.
    assert!(!fooled.arms[0].alternated);
    assert!(
        fooled.lines.iter().any(|l| l.contains("Alternate")),
        "{:?}",
        fooled.lines
    );
    let both = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 1.0, 1.0), (H, 9, 1.0, 1.0)],
        0.005,
        -0.004,
    );
    let c = compare(&both, 0, 0.0);
    // Since the root's ruling on the night series (unsettled baseline): a
    // held phase after the release that differs from the one before it is
    // not a baseline, so this drift (7 % over the run) reads as a loss
    // against the held phase before alone, and the result says that a
    // drift reads the same way. A drift within the errors still reads none.
    assert_eq!(c.verdict, Verdict::Helps, "{:?}", c.lines);
    assert!(
        c.lines.iter().any(|l| l.contains("slow drift")),
        "{:?}",
        c.lines
    );
    let small = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 1.0, 1.0), (H, 9, 1.0, 1.0)],
        0.005,
        -0.0001,
    );
    let c = compare(&small, 0, 0.0);
    assert_eq!(c.verdict, Verdict::NoDifference, "{:?}", c.lines);
    assert!(c.arms[0].alternated);
}

/// No difference says what it could have seen, and the honest sentence.
#[test]
fn no_difference_states_the_smallest_loss_and_why_it_may_read_none() {
    let phases = run(
        &[(R, 9, 1.0, 1.0), (H, 9, 1.0, 1.0), (R, 9, 1.0, 1.0)],
        0.02,
        0.0,
    );
    let c = compare(&phases, 0, 0.0);
    assert_eq!(c.verdict, Verdict::NoDifference);
    let a = &c.arms[0];
    assert!(a.smallest > 0.0 && a.smallest < 0.1, "{a:?}");
    assert!(
        c.lines[0].contains("may not have been active"),
        "{:?}",
        c.lines
    );
    assert!(c.speed.is_none());
}

/// A planted loss of the stated smallest size is found; one of half that
/// size is not claimed.
#[test]
fn a_planted_loss_of_the_smallest_size_is_found_and_half_of_it_is_not() {
    let phases = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 1.0, 1.0), (H, 9, 1.0, 1.0)],
        0.02,
        0.0,
    );
    let base = compare(&phases, 0, 0.0);
    assert_eq!(base.verdict, Verdict::NoDifference);
    let smallest = base.arms[0].smallest;
    assert_eq!(compare(&phases, 0, smallest * 1.05).verdict, Verdict::Helps);
    assert_eq!(
        compare(&phases, 0, smallest * 0.5).verdict,
        Verdict::NoDifference
    );
}

/// One group a phase: no two blocks of one kind, no error: inconclusive.
#[test]
fn too_few_groups_are_inconclusive() {
    let phases = run(&[(H, 1, 1.0, 1.0), (R, 1, 0.8, 0.8)], 0.0, 0.0);
    let c = compare(&phases, 0, 0.0);
    assert_eq!(c.verdict, Verdict::Inconclusive);
    assert!(c.lines[0].contains("measure longer"), "{:?}", c.lines);
}

/// Held groups within the settle are left out: a held phase that starts
/// disturbed (a fan running on) does not hide the hold's worth.
#[test]
fn the_held_phases_settle_is_left_out() {
    let mut phases = run(&[(R, 9, 0.9, 0.9), (H, 9, 1.0, 1.0)], 0.01, 0.0);
    for g in phases[1].groups.iter_mut().take(6) {
        for c in &mut g.cross {
            c[1] *= 0.85;
        }
    }
    let with = compare(&phases, 0, 0.0);
    let without = compare(&phases, 100, 0.0);
    assert!(without.arms[0].settling >= 3, "{:?}", without.arms[0]);
    // Without the settle, the disturbed start makes the only held phase
    // unlevelled: with no held phase before the release it is no baseline.
    assert_eq!(with.verdict, Verdict::Inconclusive, "{:?}", with.lines);
    assert!(
        (without.arms[0].kept[1] - 0.9).abs() < 0.02,
        "{:?}",
        without.arms[0]
    );
}

/// Review of c8b: a held phase whose detail levels off below the level the
/// stand had before the release (series C: about 0.95 for five minutes
/// after the furnace stopped, back to 1.00 only some eight minutes after)
/// has not settled; no settle time is offered from its own plateau. The
/// control: a held phase that comes back to the earlier level offers one.
#[test]
fn a_held_phase_that_levels_off_short_of_the_earlier_level_offers_no_settle() {
    let phases = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 0.89, 0.88), (H, 9, 0.95, 0.95)],
        0.01,
        0.0,
    );
    let c = compare(&phases, 0, 0.0);
    assert_eq!(c.verdict, Verdict::Helps, "{:?}", c.lines);
    assert_eq!(c.settle_s, None, "{:?}", c.lines);
    assert!(
        c.lines.iter().any(|l| l.contains("had not settled")),
        "{:?}",
        c.lines
    );
    let back = run(
        &[(H, 9, 1.0, 1.0), (R, 9, 0.89, 0.88), (H, 9, 1.0, 1.0)],
        0.01,
        0.0,
    );
    let c = compare(&back, 0, 0.0);
    assert!(c.settle_s.is_some(), "{:?}", c.lines);
    assert!(!c.lines.iter().any(|l| l.contains("had not settled")));
}

/// Phases from per-probe details: (kind, [(long, short) per probe]), 60 s a
/// probe, scatter `noise`.
fn series(plan: &[(Phase, Vec<(f64, f64)>)], noise: f64) -> Vec<PhaseGroups> {
    let mut rng = Lcg(11);
    let mut t = 1000u64;
    plan.iter()
        .map(|(kind, probes)| {
            let start = t * 1000;
            let mut groups = Vec::new();
            for &(l, s) in probes {
                groups.push(group(1.0, t, l, noise, &mut rng));
                groups.push(group(0.125, t + 15, s, noise, &mut rng));
                t += 60;
            }
            PhaseGroups {
                kind: *kind,
                start_unix_ms: Some(start),
                groups,
            }
        })
        .collect()
}

/// The night of 2026-12-10/11 in miniature: held 10 min, released 5 min
/// (the furnace running), held 15 min while the stand recovers slowly and
/// has not come back by the end. Judged with the unsettled held phase as a
/// baseline the short arm's loss shrinks into its error and the word was
/// "slow" (the rig lane's reading of the tool, MEASURED); judged against
/// the settled held phase it is "fast", and the result says the stand was
/// still unsettled at least fourteen minutes after the hold.
#[test]
fn an_unsettled_held_phase_after_the_release_is_not_a_baseline() {
    let h1 = vec![(1.0, 1.0); 10];
    let r = vec![(0.935, 0.953); 5];
    let h2: Vec<(f64, f64)> = (0..15)
        .map(|k| {
            let v = 0.955 + 0.0017 * k as f64;
            (v, v)
        })
        .collect();
    let phases = series(&[(H, h1.clone()), (R, r.clone()), (H, h2.clone())], 0.006);
    let c = compare(&phases, 0, 0.0);
    assert_eq!(c.verdict, Verdict::Helps, "{:?}", c.lines);
    assert!((c.arms[0].kept[1] - 0.935).abs() < 0.01, "{:?}", c.arms[0]);
    assert!((c.arms[1].kept[1] - 0.953).abs() < 0.01, "{:?}", c.arms[1]);
    assert_eq!(c.speed.as_deref(), Some("fast"), "{:?}", c.lines);
    assert!(c.arms[0].unsettled >= 14, "{:?}", c.arms[0]);
    assert!(
        c.arms[0].unsettled_at_least_s.unwrap() >= 14 * 60,
        "{:?}",
        c.arms[0]
    );
    assert!(
        c.lines.iter().any(|l| l.contains("not a baseline")),
        "{:?}",
        c.lines
    );
    assert!(
        c.lines
            .iter()
            .any(|l| l.contains("had not settled 14 min after the hold")),
        "{:?}",
        c.lines
    );
    assert!(c.settle_s.is_none());
    // Control: a stand that comes back within the phase keeps it as a
    // baseline from where it came back, and says when.
    let back: Vec<(f64, f64)> = (0..15)
        .map(|k| if k < 5 { (0.96, 0.96) } else { (1.0, 1.0) })
        .collect();
    let c = compare(
        &series(&[(H, h1), (R, r.clone()), (H, back)], 0.006),
        0,
        0.0,
    );
    assert_eq!(c.speed.as_deref(), Some("fast"), "{:?}", c.lines);
    assert!(c.arms[0].unsettled_at_least_s.is_none(), "{:?}", c.arms[0]);
    assert!(c.arms[0].settled_after_s.is_some(), "{:?}", c.arms[0]);
    // With no held phase before the release, the same never-recovering
    // held phase is no baseline at all: inconclusive, no word.
    let c = compare(&series(&[(R, r), (H, h2)], 0.006), 0, 0.0);
    assert_eq!(c.verdict, Verdict::Inconclusive, "{:?}", c.lines);
    assert!(c.speed.is_none());
    assert!(
        c.lines[0].contains("no settled held phase"),
        "{:?}",
        c.lines
    );
}

/// Root's ruling on the measure's order: a first held phase still changing
/// says the stand was not settled when the measurement began. Control: a
/// steady first held phase says nothing of the kind.
#[test]
fn a_first_held_phase_still_changing_says_the_stand_was_not_settled() {
    let rising: Vec<(f64, f64)> = (0..10)
        .map(|k| (0.94 + 0.006 * k as f64, 0.94 + 0.006 * k as f64))
        .collect();
    let r = vec![(0.9, 0.9); 5];
    let c = compare(&series(&[(H, rising), (R, r.clone())], 0.004), 0, 0.0);
    assert!(c.arms[0].first_unsettled, "{:?}", c.arms[0]);
    assert!(
        c.lines
            .iter()
            .any(|l| l.contains("not settled when the measurement began")),
        "{:?}",
        c.lines
    );
    let c = compare(&series(&[(H, vec![(1.0, 1.0); 10]), (R, r)], 0.004), 0, 0.0);
    assert!(!c.arms[0].first_unsettled, "{:?}", c.arms[0]);
}

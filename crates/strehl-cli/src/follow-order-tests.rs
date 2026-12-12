//! Lane capture-fixes (the root's ruling of 2026-12-11): the checker takes
//! base groups before highlight groups. A long stack under the rig's load of
//! step 8, sustained, checked with the order [`super::this_pass`] chooses.
use super::this_pass;

/// Each pair of planes as the rig took them (s from the pair's first group):
/// a plane with a two-group highlight ladder, then a plain plane.
const PAIR: [(f64, bool); 4] = [(0.00, true), (4.08, false), (8.10, false), (15.39, true)];
/// A pair's length on the rig (plane 3's group came 22.69 s after plane 1's).
const PERIOD: f64 = 22.69;
/// The checker's logged times for the rig's first four groups, in turn.
const TOOK: [f64; 4] = [7.26, 2.76, 8.88, 11.16];
/// RAWs on the PC after their group; a verdict on the host after its check.
const DURABLE: f64 = 1.2;
const RELAY: f64 = 0.5;
/// The host's waits (`strehl_capture::worker`, lane capture-fixes): a check
/// is awaited 15 s, longer while new checks keep arriving, never 60 s.
const VERDICT_WAIT: f64 = 15.0;
const VERDICT_BEHIND: f64 = 60.0;

struct Checked {
    /// Per group: taken at, a base group, when its verdict reached the host.
    groups: Vec<(f64, bool, f64)>,
    /// The longest time between two checks ending (the host's "progress").
    longest_gap: f64,
}

/// The checker over `pairs` pairs of planes: whenever it is free it reads
/// the groups whose RAWs are on the PC and checks the pass `this_pass`
/// chooses, one at a time, as `strehl follow` does.
fn check(pairs: usize) -> Checked {
    let mut groups: Vec<(f64, bool, f64)> = (0..pairs)
        .flat_map(|p| PAIR.map(|(at, base)| (p as f64 * PERIOD + at, base, f64::NAN)))
        .collect();
    let (mut t, mut last_end, mut longest_gap) = (0.0f64, None::<f64>, 0.0f64);
    loop {
        let fresh: Vec<usize> = (0..groups.len())
            .filter(|&i| groups[i].2.is_nan() && groups[i].0 + DURABLE <= t)
            .collect();
        if fresh.is_empty() {
            match (0..groups.len())
                .filter(|&i| groups[i].2.is_nan())
                .map(|i| groups[i].0 + DURABLE)
                .min_by(f64::total_cmp)
            {
                Some(next) => t = next,
                None => break,
            }
            continue;
        }
        let base: Vec<bool> = fresh.iter().map(|&i| groups[i].1).collect();
        for k in this_pass(&base) {
            let i = fresh[k];
            t += TOOK[i % TOOK.len()];
            groups[i].2 = t + RELAY;
            if let Some(e) = last_end {
                longest_gap = longest_gap.max(t - e);
            }
            last_end = Some(t);
        }
    }
    Checked {
        groups,
        longest_gap,
    }
}

/// 50 pairs: 100 planes, 150 groups. The checker's work, 30.06 s a pair,
/// is more than the 22.69 s the camera takes for it; its base groups' work
/// alone (18.42 s) is less. Taken in order, base verdicts fall further and
/// further behind until one is more than 60 s late, and the host turns
/// error correction off there. Base groups first, every base verdict comes
/// inside the window, while the checks keep coming (the host's progress).
/// Highlight verdicts wait; every one is still checked.
#[test]
fn base_groups_first_keep_error_correction_inside_its_window() {
    let c = check(50);
    let lag = |base: bool| {
        c.groups
            .iter()
            .enumerate()
            .filter(move |(_, g)| g.1 == base)
            .map(|(i, g)| (i, g.2 - g.0))
    };
    let worst_base = lag(true).map(|(_, l)| l).fold(0.0, f64::max);
    let worst_highlight = lag(false).map(|(_, l)| l).fold(0.0, f64::max);
    let off_at = lag(true).find(|(_, l)| *l >= VERDICT_BEHIND).map(|(i, _)| {
        // The plane, from 1: two a pair, the second base group the second.
        i / 4 * 2 + if i % 4 == 3 { 2 } else { 1 }
    });
    let last_group = c.groups.iter().map(|g| g.0).fold(0.0, f64::max);
    let all_done = c.groups.iter().map(|g| g.2).fold(0.0, f64::max);
    println!(
        "worst base verdict {worst_base:.1} s after its group; worst highlight verdict \
         {worst_highlight:.1} s; longest gap between checks {:.1} s; every check done {:.1} s \
         after the last group; error correction given up at plane {off_at:?}",
        c.longest_gap,
        all_done - last_group
    );
    assert_eq!(off_at, None, "a base verdict fell 60 s behind");
    assert!(worst_base < VERDICT_BEHIND, "{worst_base}");
    assert!(c.longest_gap < VERDICT_WAIT, "{}", c.longest_gap);
    assert!(
        c.groups.iter().all(|g| g.2.is_finite()),
        "every group checked"
    );
}

/// The pass itself: every base group waiting, in the order taken; with none,
/// only the oldest other group, so a base group arriving meanwhile is next.
#[test]
fn a_pass_takes_the_base_groups_else_one_other() {
    assert_eq!(this_pass(&[]), Vec::<usize>::new());
    assert_eq!(this_pass(&[false, true, false, true]), [1, 3]);
    assert_eq!(this_pass(&[false, false]), [0]);
    assert_eq!(this_pass(&[true, true]), [0, 1]);
}

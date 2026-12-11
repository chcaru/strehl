//! C8 step 6, rework of lane c8b (the root's ruling on the review of c8b):
//! "Measure this hold" compares **phases at the same shutter**, frames taken
//! while the hold is released against frames taken while it is held.
//!
//! Why not the probe's long-against-short ratio: a disturbance that blurs
//! the long and the short exposure alike (fast vibration, moving warm air)
//! cancels in that ratio. On the rig's series C it read "no measurable
//! difference" while the same shutter across the phases reads 0.88 to 0.89
//! with the heater running against about 1.00 with it off (review of c8b,
//! MEASURED). The ratio stays as a second line ([`super::stillness_hold`]).
//!
//! The measure, per arm (each shutter the groups use; the probe takes a
//! long and a short four-shot group each time):
//!
//! - **Detail that repeats.** Per group, every member's two green lattices'
//!   cross power ([`super::stillness::frame_powers`]: noise is independent
//!   between the lattices, so it does not count), in contrast units (the
//!   level divided out, so a lamp's slow change does not read as detail),
//!   averaged over the members, summed over the tiles clear in every group
//!   of the arm (no clip, level above the floor, B1 signal over noise above
//!   [`super::stillness::SNR_MIN`]) in B1 and B2; B2 (0.15 to 0.30
//!   cycles a photosite, the probe's band) is the verdict's.
//! - **Phases alternate; a released phase is judged against the held phases
//!   next to it in time**, so slow drift of focus or position over the run
//!   is not read as the hold's doing.
//! - **The error is the scatter between blocks of the same kind** (each
//!   phase is cut in two blocks of consecutive groups; consecutive blocks of
//!   one kind, in time order and across phases, give the scatter), never
//!   smaller than the blocks' own error. With no two blocks of one kind the
//!   reading is inconclusive.
//! - Held groups taken within `settle_s` of their phase's start are left
//!   out.
//! - **Verdict** (B2 of the longest shutter, the plan's): the loss
//!   `1 - released / held` beyond two errors is "helps", below minus two
//!   errors "worse", else "no measurable difference". The smallest loss the
//!   run could have seen is the one that would have crossed two errors from
//!   this run's reading. The shortest shutter's loss says whether the
//!   disturbance is fast (a shorter shutter does not escape it) or slow.
use super::stillness::{self, FramePowers, GroupFiles, SNR_MIN};
use super::stillness_hold::{Phase, Verdict};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

/// The tiles' level floor, DN (the probe's).
pub const LEVEL_MIN: f64 = stillness::PROBE_LEVEL_MIN;
/// Shutters closer than this (s) are one arm.
const SAME_SHUTTER: f64 = 1e-3;

/// One group's tiles, its members averaged: what the comparison needs and
/// nothing else, small enough to keep after the group's RAWs are gone.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct GroupPowers {
    pub group_id: String,
    pub shutter_s: Option<f64>,
    pub iso: Option<f32>,
    /// When its RAWs were written (the latest file's time), Unix ms.
    pub captured_unix_ms: Option<u64>,
    pub members: usize,
    /// Per tile: level (DN above black), clipped in any member, B1 signal
    /// over noise, cross power B1 and B2 (contrast units), members averaged.
    pub level: Vec<f32>,
    pub clipped: Vec<bool>,
    pub snr_b1: Vec<f32>,
    pub cross: Vec<[f32; 2]>,
}

impl GroupPowers {
    /// From the members' powers.
    pub fn of(
        group_id: &str,
        shutter_s: Option<f64>,
        iso: Option<f32>,
        captured_unix_ms: Option<u64>,
        powers: &[FramePowers],
    ) -> Self {
        let n = powers.first().map_or(0, |f| f.tiles.len());
        let k = powers.len().max(1) as f64;
        let mut g = Self {
            group_id: group_id.to_owned(),
            shutter_s,
            iso,
            captured_unix_ms,
            members: powers.len(),
            level: Vec::with_capacity(n),
            clipped: Vec::with_capacity(n),
            snr_b1: Vec::with_capacity(n),
            cross: Vec::with_capacity(n),
        };
        for t in 0..n {
            let (mut level, mut clipped, mut c, mut a) = (0.0, false, [0.0f64; 2], 0.0f64);
            for f in powers {
                let p = &f.tiles[t];
                level += p.level;
                clipped |= p.clipped;
                c[0] += p.cross[0];
                c[1] += p.cross[1];
                a += p.auto[0];
            }
            g.level.push((level / k) as f32);
            g.clipped.push(clipped);
            g.snr_b1
                .push((c[0] / (a - c[0]).max(1e-30)).min(f64::from(f32::MAX)) as f32);
            g.cross.push([(c[0] / k) as f32, (c[1] / k) as f32]);
        }
        g
    }
}

/// The groups of a run (`range`: their indices among its complete groups,
/// `a-b` inclusive), every member read.
pub fn powers_of_run(dir: &Path, range: Option<(usize, usize)>) -> Result<Vec<GroupPowers>> {
    let groups: Vec<GroupFiles> = stillness::run_groups(dir)?;
    ensure!(!groups.is_empty(), "{}: no complete groups", dir.display());
    groups
        .iter()
        .enumerate()
        .filter(|(i, _)| range.is_none_or(|(a, b)| (a..=b).contains(i)))
        .map(|(_, g)| {
            let r = stillness::read_group(&g.files, &[], 0.0)?;
            Ok(GroupPowers::of(
                &g.group_id,
                g.shutter_s,
                r.iso,
                stillness::files_written_ms(&g.files),
                &r.powers,
            ))
        })
        .collect()
}

/// One phase: held or released, when it began (for the settle), its groups.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct PhaseGroups {
    pub kind: Phase,
    pub start_unix_ms: Option<u64>,
    pub groups: Vec<GroupPowers>,
}

/// One arm's reading.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct ArmReading {
    pub shutter_s: Option<f64>,
    /// Released over held, B1 and B2.
    pub kept: [f64; 2],
    /// One sigma of `kept`.
    pub err: [f64; 2],
    /// `1 - kept[1]`: the B2 loss the hold removes.
    pub loss: f64,
    /// The smallest B2 loss this run could have seen (it would have read
    /// beyond two errors).
    pub smallest: f64,
    /// Two errors of the B2 reading: the size it resolves.
    pub two_sigma: f64,
    /// Some pair of blocks of one kind straddles a phase of the other kind,
    /// so a drift between phases is in the error. Without it (one phase of
    /// each kind) it is not.
    pub alternated: bool,
    pub verdict: Verdict,
    /// Same-kind block pairs behind the error.
    pub pairs: usize,
    pub tiles: usize,
    pub groups_used: [usize; 2],
    /// Held groups left out as settling.
    pub settling: usize,
    /// Root's ruling on the night series (lane c8b, "unsettled baseline"):
    /// held groups after a release left out because the stand had not come
    /// back to the held level before the release (or, with no held phase
    /// before it, had not levelled).
    #[serde(default)]
    pub unsettled: usize,
    /// When the held phase after a release ended still unsettled: how long
    /// after the hold its last group was taken, s (a lower bound on the
    /// settle time).
    #[serde(default)]
    pub unsettled_at_least_s: Option<u64>,
    /// When it came back within the phase: from about this long after the
    /// hold, s.
    #[serde(default)]
    pub settled_after_s: Option<u64>,
    /// The first held phase, the baseline, was itself still changing (its
    /// halves differ beyond their errors): the stand was not settled when
    /// the measurement began (root's ruling on the measure's order).
    #[serde(default)]
    pub first_unsettled: bool,
    pub reasons: Vec<String>,
}

/// The comparison's result.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Comparison {
    pub verdict: Verdict,
    /// `fast` (the shortest shutter loses as much), `slow` (only the long
    /// one loses), `partly fast`; none unless the hold helps and two arms
    /// were read.
    pub speed: Option<String>,
    pub arms: Vec<ArmReading>,
    /// The settle the stand took after the hold, offered when it helps.
    pub settle_s: Option<u32>,
    pub lines: Vec<String>,
}

fn mean(v: &[f64]) -> f64 {
    v.iter().sum::<f64>() / v.len().max(1) as f64
}
fn var_of_mean(v: &[f64]) -> f64 {
    if v.len() < 2 {
        return 0.0;
    }
    let m = mean(v);
    v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / ((v.len() - 1) * v.len()) as f64
}

/// A block: its kind, phase index, values per band, its first and last
/// groups' times.
struct Block {
    kind: Phase,
    phase: usize,
    values: [Vec<f64>; 2],
    first_ms: Option<u64>,
    last_ms: Option<u64>,
}
impl Block {
    fn mean(&self) -> f64 {
        mean(&self.values[1])
    }
    fn se2(&self) -> f64 {
        var_of_mean(&self.values[1])
    }
}

/// Compares the phases (in time order). `plant_loss`: a control that
/// multiplies the released groups' B1 and B2 detail by `1 - plant_loss`.
pub fn compare(phases: &[PhaseGroups], settle_s: u32, plant_loss: f64) -> Comparison {
    // Arms: the distinct shutters, longest first.
    let mut shutters: Vec<Option<f64>> = Vec::new();
    for g in phases.iter().flat_map(|p| &p.groups) {
        if !shutters.iter().any(|s| match (s, g.shutter_s) {
            (Some(a), Some(b)) => (a - b).abs() < SAME_SHUTTER,
            (None, None) => true,
            _ => false,
        }) {
            shutters.push(g.shutter_s);
        }
    }
    shutters.sort_by(|a, b| b.unwrap_or(0.0).total_cmp(&a.unwrap_or(0.0)));
    let arms: Vec<ArmReading> = shutters
        .iter()
        .map(|s| arm(phases, *s, settle_s, plant_loss))
        .collect();
    let mut lines = Vec::new();
    let verdict = arms.first().map_or(Verdict::Inconclusive, |a| a.verdict);
    let words = |s: Option<f64>| s.map_or("an unrecorded shutter".into(), |s| format!("{s} s"));
    if let Some(a) = arms.first() {
        let kept = |a: &ArmReading| {
            format!(
                "{:.2} +- {:.2} of the held detail kept with it released",
                a.kept[1], a.err[1]
            )
        };
        lines.push(match a.verdict {
            Verdict::Helps => format!(
                "The hold helps: at {}, {} (a loss of {:.0} %).",
                words(a.shutter_s),
                kept(a),
                100.0 * a.loss
            ),
            Verdict::Worse => format!(
                "The stand was less still with the hold applied: at {}, {}. That can also mean it was still settling from before the hold, when a released phase came first: measure again with a longer settle.",
                words(a.shutter_s),
                kept(a)
            ),
            Verdict::NoDifference => format!(
                "No measurable difference: at {}, {}. On these frames a loss of {:.0} % more would have read as one (two errors are {:.0} %). What the hold stops may not have been active while it was released: measure again while it is.",
                words(a.shutter_s),
                kept(a),
                100.0 * a.smallest,
                100.0 * a.two_sigma
            ),
            Verdict::Inconclusive => format!(
                "Inconclusive at {}: {}",
                words(a.shutter_s),
                a.reasons.join("; ")
            ),
        });
    }
    // The unsettled baseline, in one plain sentence (root's ruling).
    let unsettled = arms.first().filter(|a| a.unsettled > 0);
    if let Some(a) = unsettled
        && a.verdict != Verdict::Inconclusive
    {
        lines.push(
            "The held phase after the release had not come back to the level before it, so it is not a baseline: the loss is judged against the settled held frames only. A slow drift of the stand (focus, temperature) would read the same way and overstate the loss.".into(),
        );
    }
    if let Some(a) = arms.first()
        && a.verdict != Verdict::Inconclusive
        && !a.alternated
        && a.unsettled == 0
    {
        lines.push(
            "Only one phase of each kind: a slow drift between them would read as the hold's doing. Alternate the phases (the measure does) to tell them apart.".into(),
        );
    }
    let speed = match (arms.first(), arms.last()) {
        (Some(l), Some(s))
            if arms.len() > 1
                && l.verdict == Verdict::Helps
                && s.verdict != Verdict::Inconclusive =>
        {
            let speed = if s.verdict != Verdict::Helps {
                "slow"
            } else if s.loss >= 0.5 * l.loss {
                "fast"
            } else {
                "partly fast"
            };
            lines.push(match speed {
                "slow" => format!(
                    "Only the long exposure loses ({:.2} kept at {}): the disturbance is slow; a shorter shutter escapes it.",
                    s.kept[1],
                    words(s.shutter_s)
                ),
                "fast" => format!(
                    "The short exposure loses as much ({:.2} kept at {}): the disturbance is fast; a shorter shutter will not escape it.",
                    s.kept[1],
                    words(s.shutter_s)
                ),
                _ => format!(
                    "The short exposure loses less ({:.2} kept at {}): part of the disturbance is fast.",
                    s.kept[1],
                    words(s.shutter_s)
                ),
            });
            Some(speed.to_owned())
        }
        _ => None,
    };
    if let Some(a) = unsettled {
        match (a.unsettled_at_least_s, a.settled_after_s) {
            (Some(s), _) => lines.push(format!(
                "The stand had not settled {} min after the hold, when its held phase ended: its settle is at least that long. No settle time is offered.",
                s / 60
            )),
            (None, Some(s)) => lines.push(format!(
                "The stand came back about {} min after the hold; its settle is about that long, and the frames before it are left out.",
                s.div_ceil(60)
            )),
            _ => {}
        }
    }
    if arms.first().is_some_and(|a| a.first_unsettled) {
        lines.push(
            "The stand was not settled when the measurement began: the first held phase was still changing. Give the hold a longer settle wait and measure again.".into(),
        );
    }
    let settle = match (verdict == Verdict::Helps && unsettled.is_none())
        .then(|| settle_after(phases, shutters.first().copied().flatten()))
        .flatten()
    {
        Some(Settle::After(s)) => {
            lines.push(format!(
                "The stand settles in about {s} s after the hold; offered as its settle time."
            ));
            Some(s)
        }
        Some(Settle::NotWithin(kept)) => {
            lines.push(format!(
                "The stand had not settled by the end of the held phase: its last groups kept {kept:.2} of the detail it had before the hold was released. Its settle is longer than one phase; no settle time is offered. Measure with longer phases to find it."
            ));
            None
        }
        None => None,
    };
    Comparison {
        verdict,
        speed,
        arms,
        settle_s: settle,
        lines,
    }
}

fn same(a: Option<f64>, b: Option<f64>) -> bool {
    match (a, b) {
        (Some(a), Some(b)) => (a - b).abs() < SAME_SHUTTER,
        (None, None) => true,
        _ => false,
    }
}

/// The groups of one arm, phase by phase, with the settling held ones left
/// out; the number left out.
fn arm_groups(
    phases: &[PhaseGroups],
    shutter: Option<f64>,
    settle_s: u32,
) -> (Vec<Vec<&GroupPowers>>, usize) {
    let mut settling = 0;
    let groups = phases
        .iter()
        .map(|p| {
            let mut v: Vec<&GroupPowers> = p
                .groups
                .iter()
                .filter(|g| same(g.shutter_s, shutter))
                .filter(|g| {
                    let early = p.kind == Phase::Held
                        && settle_s > 0
                        && matches!((p.start_unix_ms, g.captured_unix_ms),
                            (Some(s), Some(t)) if t < s + u64::from(settle_s) * 1000);
                    settling += usize::from(early);
                    !early
                })
                .collect();
            v.sort_by_key(|g| g.captured_unix_ms);
            v
        })
        .collect();
    (groups, settling)
}

fn arm(phases: &[PhaseGroups], shutter: Option<f64>, settle_s: u32, plant: f64) -> ArmReading {
    let (groups, settling) = arm_groups(phases, shutter, settle_s);
    let all: Vec<&GroupPowers> = groups.iter().flatten().copied().collect();
    let mut reading = ArmReading {
        shutter_s: shutter,
        kept: [f64::NAN; 2],
        err: [f64::NAN; 2],
        loss: f64::NAN,
        smallest: f64::NAN,
        two_sigma: f64::NAN,
        alternated: false,
        verdict: Verdict::Inconclusive,
        pairs: 0,
        tiles: 0,
        groups_used: [0, 0],
        settling,
        unsettled: 0,
        unsettled_at_least_s: None,
        settled_after_s: None,
        first_unsettled: false,
        reasons: Vec::new(),
    };
    let n = all.iter().map(|g| g.level.len()).min().unwrap_or(0);
    if all.is_empty() || all.iter().any(|g| g.level.len() != n) {
        reading
            .reasons
            .push("the groups do not share one frame size".into());
        return reading;
    }
    let tiles: Vec<usize> = (0..n)
        .filter(|&t| {
            let level = all.iter().map(|g| f64::from(g.level[t])).sum::<f64>() / all.len() as f64;
            level > LEVEL_MIN
                && all
                    .iter()
                    .all(|g| !g.clipped[t] && f64::from(g.snr_b1[t]) > SNR_MIN)
        })
        .collect();
    reading.tiles = tiles.len();
    if tiles.is_empty() {
        reading
            .reasons
            .push("no tile is clear in every group".into());
        return reading;
    }
    let value = |g: &GroupPowers, b: usize, released: bool| {
        let s: f64 = tiles.iter().map(|&t| f64::from(g.cross[t][b])).sum();
        if released { s * (1.0 - plant) } else { s }
    };
    // Blocks: each phase's groups cut in two (one block under four groups).
    let mut blocks: Vec<Block> = Vec::new();
    for (i, (p, gs)) in phases.iter().zip(&groups).enumerate() {
        if gs.is_empty() {
            continue;
        }
        let released = p.kind == Phase::Released;
        let cuts: Vec<&[&GroupPowers]> = if gs.len() >= 4 {
            let h = gs.len() / 2;
            vec![&gs[..h], &gs[h..]]
        } else {
            vec![&gs[..]]
        };
        for c in cuts {
            blocks.push(Block {
                kind: p.kind,
                phase: i,
                values: [0, 1].map(|b| c.iter().map(|g| value(g, b, released)).collect()),
                first_ms: c.first().and_then(|g| g.captured_unix_ms),
                last_ms: c.last().and_then(|g| g.captured_unix_ms),
            });
        }
    }
    unsettled_baseline(phases, &mut blocks, &mut reading);
    let held_mean: [f64; 2] = [0, 1].map(|b| {
        mean(
            &blocks
                .iter()
                .filter(|k| k.kind == Phase::Held)
                .flat_map(|k| k.values[b].iter().copied())
                .collect::<Vec<_>>(),
        )
    });
    if held_mean[1].is_nan() || held_mean[1] <= 0.0 {
        reading.reasons.push(if reading.unsettled > 0 {
            "no settled held phase to judge against: the stand had not settled after the hold"
                .into()
        } else {
            "no held group was read".into()
        });
        return reading;
    }
    // Released phases and the held phases next to them in time.
    let phase_of = |kind: Phase| -> Vec<usize> {
        (0..phases.len())
            .filter(|&i| phases[i].kind == kind && blocks.iter().any(|k| k.phase == i))
            .collect()
    };
    let released = phase_of(Phase::Released);
    let held = phase_of(Phase::Held);
    let mut neighbours: Vec<usize> = Vec::new();
    for &r in &released {
        if let Some(&h) = held.iter().rev().find(|&&h| h < r) {
            neighbours.push(h);
        }
        if let Some(&h) = held.iter().find(|&&h| h > r) {
            neighbours.push(h);
        }
    }
    neighbours.sort_unstable();
    neighbours.dedup();
    reading.groups_used = [
        released.iter().map(|&i| groups[i].len()).sum(),
        neighbours.iter().map(|&i| groups[i].len()).sum(),
    ];
    if released.is_empty() || neighbours.is_empty() {
        reading.reasons.push(if reading.unsettled > 0 {
            "no settled held phase to judge against: the stand had not settled after the hold"
                .into()
        } else {
            "it needs a released phase next to a held one".into()
        });
        return reading;
    }
    for (b, &held_b) in held_mean.iter().enumerate() {
        // Block values over the held mean.
        let norm = |k: &Block| mean(&k.values[b]) / held_b;
        let within = |k: &Block| var_of_mean(&k.values[b]) / held_b.powi(2);
        // The scatter between consecutive blocks of one kind.
        let mut sq = 0.0;
        let mut pairs = 0usize;
        for kind in [Phase::Held, Phase::Released] {
            let of: Vec<&Block> = blocks.iter().filter(|k| k.kind == kind).collect();
            for w in of.windows(2) {
                sq += (norm(w[1]) - norm(w[0])).powi(2) / 2.0;
                pairs += 1;
                if w[0].phase != w[1].phase {
                    reading.alternated = true;
                }
            }
        }
        let floor = mean(&blocks.iter().map(within).collect::<Vec<_>>());
        let sigma2 = if pairs > 0 {
            (sq / pairs as f64).max(floor)
        } else {
            f64::NAN
        };
        let side = |set: &[usize]| -> (f64, usize) {
            let ks: Vec<&Block> = blocks.iter().filter(|k| set.contains(&k.phase)).collect();
            (
                mean(&ks.iter().map(|k| norm(k)).collect::<Vec<_>>()),
                ks.len(),
            )
        };
        let (r, nr) = side(&released);
        let (h, nh) = side(&neighbours);
        let kept = r / h;
        let err = (sigma2 * (1.0 / nr as f64 + 1.0 / nh as f64)).sqrt() / h;
        reading.kept[b] = kept;
        reading.err[b] = err;
        if b == 1 {
            reading.pairs = pairs;
        }
    }
    reading.loss = 1.0 - reading.kept[1];
    let (loss, e) = (reading.loss, reading.err[1]);
    if reading.pairs == 0 || !e.is_finite() {
        reading
            .reasons
            .push("no two blocks of one kind to state an error: measure longer".into());
        return reading;
    }
    // The loss that would have crossed two errors, from this reading.
    reading.smallest = (2.0 * e - loss).max(0.0);
    reading.two_sigma = 2.0 * e;
    if !reading.alternated {
        reading
            .reasons
            .push("one phase of each kind: a slow drift between them is not in this error".into());
    }
    reading.verdict = if loss > 2.0 * e {
        Verdict::Helps
    } else if loss < -2.0 * e {
        Verdict::Worse
    } else {
        Verdict::NoDifference
    };
    reading
}

/// Root's ruling on the night series (lane c8b): a held phase after a
/// release that differs from the held phase before it beyond their errors
/// is not a baseline. Its blocks are left out until they have come back
/// within error of the held level before the release (and stay there).
/// With no held phase before the release, a held phase after it counts only
/// once levelled: no earlier block may sit below its last block beyond
/// error (a rise through the phase is a recovery still under way), else all
/// of it is left out (nothing says to what level it was settling). Errors are the blocks' own (group scatter), not the
/// between-block scatter, which the unsettled blocks themselves inflate.
fn unsettled_baseline(phases: &[PhaseGroups], blocks: &mut Vec<Block>, r: &mut ArmReading) {
    let Some(first_release) = blocks
        .iter()
        .find(|k| k.kind == Phase::Released)
        .map(|k| k.phase)
    else {
        return;
    };
    let before: Vec<f64> = blocks
        .iter()
        .filter(|k| k.kind == Phase::Held && k.phase < first_release)
        .flat_map(|k| k.values[1].iter().copied())
        .collect();
    let reference = (before.len() >= 2).then(|| (mean(&before), var_of_mean(&before)));
    // The first held phase itself still changing: its blocks differ beyond
    // their own errors.
    if let Some(p0) = blocks
        .iter()
        .find(|k| k.kind == Phase::Held && k.phase < first_release)
        .map(|k| k.phase)
    {
        let own: Vec<&Block> = blocks.iter().filter(|k| k.phase == p0).collect();
        if let [a, b] = own.as_slice() {
            r.first_unsettled = (a.mean() - b.mean()).abs() > 2.0 * (a.se2() + b.se2()).sqrt();
        }
    }
    let after: Vec<usize> = {
        let mut v: Vec<usize> = blocks
            .iter()
            .filter(|k| k.kind == Phase::Held && k.phase > first_release)
            .map(|k| k.phase)
            .collect();
        v.dedup();
        v
    };
    let mut drop: Vec<usize> = Vec::new();
    for p in after {
        let idx: Vec<usize> = (0..blocks.len())
            .filter(|&i| blocks[i].phase == p)
            .collect();
        let agrees =
            |a: &Block, (m, se2): (f64, f64)| (a.mean() - m).abs() <= 2.0 * (a.se2() + se2).sqrt();
        let settled_from = match reference {
            Some(rf) => (0..idx.len()).find(|&k| idx[k..].iter().all(|&i| agrees(&blocks[i], rf))),
            // No level from before the release: a stand still recovering
            // rises through the phase, so an earlier block below the last
            // one beyond error marks it unsettled (a block above it does
            // not: that is not recovery).
            None if idx.len() >= 2 => {
                let last = &blocks[*idx.last().unwrap()];
                idx[..idx.len() - 1]
                    .iter()
                    .all(|&i| {
                        let b = &blocks[i];
                        b.mean() >= last.mean() || agrees(b, (last.mean(), last.se2()))
                    })
                    .then_some(0)
            }
            // One block and nothing to compare it with: kept.
            None => Some(0),
        };
        let start = phases[p].start_unix_ms;
        match settled_from {
            Some(0) => {}
            Some(k) => {
                drop.extend(&idx[..k]);
                r.settled_after_s = r.settled_after_s.or_else(|| {
                    Some(
                        blocks[idx[k]]
                            .first_ms?
                            .saturating_sub(start?)
                            .div_ceil(1000),
                    )
                });
            }
            None => {
                drop.extend(&idx);
                r.unsettled_at_least_s = r
                    .unsettled_at_least_s
                    .or_else(|| Some(blocks[*idx.last()?].last_ms?.saturating_sub(start?) / 1000));
            }
        }
    }
    if drop.is_empty() {
        return;
    }
    r.unsettled = drop.iter().map(|&i| blocks[i].values[1].len()).sum();
    let mut i = 0;
    blocks.retain(|_| {
        i += 1;
        !drop.contains(&(i - 1))
    });
}

/// What the held phase after a release says about the settle.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Settle {
    /// Seconds from the hold to the settled level, rounded up to 10 s.
    After(u32),
    /// The phase ended below the held phase before the release by more
    /// than two group sigmas: this share of that level at its end. The
    /// stand had not settled within the phase (review of c8b: series C's
    /// stand took about eight minutes after the furnace stopped, while the
    /// rule read its own five-minute plateau as settled and offered 90 s).
    NotWithin(f64),
}
/// The settle after the hold: in the first held phase that follows a
/// released one and has a start, the time from its start to the first
/// group from which every later group is within two group sigmas of the
/// later half's mean (B2, the arm `shutter`). Rounded up to 10 s. When a
/// held phase came before the release, the later half must also have come
/// back to its level, or the settle is longer than the phase.
fn settle_after(phases: &[PhaseGroups], shutter: Option<f64>) -> Option<Settle> {
    let (groups, _) = arm_groups(phases, shutter, 0);
    let i = (1..phases.len()).find(|&i| {
        phases[i].kind == Phase::Held
            && phases[i - 1].kind == Phase::Released
            && phases[i].start_unix_ms.is_some()
            && groups[i].len() >= 4
    })?;
    let start = phases[i].start_unix_ms?;
    let gs = &groups[i];
    let all: Vec<&GroupPowers> = groups.iter().flatten().copied().collect();
    let n = all.iter().map(|g| g.level.len()).min()?;
    let tiles: Vec<usize> = (0..n)
        .filter(|&t| {
            all.iter()
                .all(|g| !g.clipped[t] && f64::from(g.snr_b1[t]) > SNR_MIN)
                && all.iter().map(|g| f64::from(g.level[t])).sum::<f64>() / all.len() as f64
                    > LEVEL_MIN
        })
        .collect();
    let v: Vec<f64> = gs
        .iter()
        .map(|g| tiles.iter().map(|&t| f64::from(g.cross[t][1])).sum())
        .collect();
    let late = &v[v.len() / 2..];
    let m = mean(late);
    let sd = (var_of_mean(late) * late.len() as f64).sqrt();
    // The held phase before the release, when there is one: the level the
    // stand had before the disturbance.
    if let Some(j) = (0..i - 1)
        .rev()
        .find(|&j| phases[j].kind == Phase::Held && groups[j].len() >= 2)
    {
        let before: Vec<f64> = groups[j]
            .iter()
            .map(|g| tiles.iter().map(|&t| f64::from(g.cross[t][1])).sum())
            .collect();
        let m0 = mean(&before);
        let sd0 = (var_of_mean(&before) * before.len() as f64).sqrt();
        if m0 > 0.0 && m < m0 - 2.0 * sd.max(sd0) {
            return Some(Settle::NotWithin(m / m0));
        }
    }
    let first = (0..v.len()).find(|&k| v[k..].iter().all(|x| (x - m).abs() <= 2.0 * sd))?;
    let t = gs[first].captured_unix_ms?;
    let s = t.saturating_sub(start).div_ceil(1000);
    Some(Settle::After((s.div_ceil(10) * 10) as u32))
}

// ------------------------------------------------------------------ CLI

/// A phase's sources: a run (optionally some of its groups) or a powers
/// file (`strehl stillness probe --powers`).
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Source {
    #[serde(default)]
    pub run: Option<PathBuf>,
    /// `a-b`: the run's complete groups `a` to `b` (0-based, inclusive).
    #[serde(default)]
    pub groups: Option<String>,
    #[serde(default)]
    pub powers: Option<PathBuf>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PhaseSpec {
    pub kind: Phase,
    #[serde(default)]
    pub start_unix_ms: Option<u64>,
    pub sources: Vec<Source>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PhasesFile {
    #[serde(default)]
    pub settle_s: u32,
    pub phases: Vec<PhaseSpec>,
}

#[derive(clap::Args, Debug)]
pub struct CompareArgs {
    /// The phases in time order (JSON: `{"settle_s": 0, "phases": [{"kind":
    /// "released"|"held", "start_unix_ms": ..., "sources": [{"run": DIR,
    /// "groups": "0-9"} | {"powers": FILE}]}]}`).
    pub phases: PathBuf,
    /// Control: the released groups' detail multiplied by `1 - x`.
    #[arg(long, hide = true, default_value_t = 0.0)]
    pub plant_loss: f64,
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
}

/// Reads one source's groups.
pub fn read_source(s: &Source) -> Result<Vec<GroupPowers>> {
    match (&s.run, &s.powers) {
        (Some(run), None) => {
            let range = match &s.groups {
                None => None,
                Some(r) => {
                    let (a, b) = r.split_once('-').context("groups: give a-b")?;
                    Some((a.trim().parse()?, b.trim().parse()?))
                }
            };
            powers_of_run(run, range)
        }
        (None, Some(p)) => {
            let text = std::fs::read(p).with_context(|| format!("read {}", p.display()))?;
            Ok(serde_json::from_slice(&text).with_context(|| format!("{}", p.display()))?)
        }
        _ => anyhow::bail!("a source is a run or a powers file"),
    }
}

pub fn run_compare(args: &CompareArgs) -> Result<Comparison> {
    let file: PhasesFile = serde_json::from_slice(
        &std::fs::read(&args.phases).with_context(|| format!("read {}", args.phases.display()))?,
    )?;
    let phases = file
        .phases
        .iter()
        .map(|p| {
            Ok(PhaseGroups {
                kind: p.kind,
                start_unix_ms: p.start_unix_ms,
                groups: p
                    .sources
                    .iter()
                    .map(read_source)
                    .collect::<Result<Vec<_>>>()?
                    .into_iter()
                    .flatten()
                    .collect(),
            })
        })
        .collect::<Result<Vec<_>>>()?;
    Ok(compare(&phases, file.settle_s, args.plant_loss))
}

#[cfg(test)]
#[path = "stillness-phases-tests.rs"]
mod tests;

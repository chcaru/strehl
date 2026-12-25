//! What a fold of one kept rectangle of a stack needs beyond an ordinary fold
//! (`strehl window`, a bench instrument; the record is
//! `experiments/agent-toolbox-3/window/README.md`): the averaging gate's
//! thresholds as the whole render measured them, and a note of which plane won.
//!
//! Neither is there unless asked for, and neither changes a fold that is not
//! given one.

use super::relative_evidence::Own;
use super::*;
use crate::evidence_slots::{self as slots, SLOTS};

/// Which plane had the most weight at each place of each level, and its share:
/// a reading of the fold, on the processor only. It travels from one merge to
/// the next ([`BandMerge::watch`]), so half-stacks and chunks share one.
#[derive(Clone, Debug)]
pub struct Watch {
    /// The caller's number for the plane being folded.
    label: i32,
    most: Vec<Vec<f32>>,
    /// The plane with the most weight, -1 where no plane has any.
    winner: Vec<Vec<i32>>,
    sum: Vec<Vec<f64>>,
    /// By level from `finest`, where the rule begins: every place's greatest
    /// evidence of the whole stack, from a fold done before. Empty without the rule of relative
    /// evidence, whose weights are known only after the last plane.
    greatest: Vec<Vec<f32>>,
    finest: usize,
}

impl Watch {
    /// For merges of the shape of `like`. When that merge folds with the rule of
    /// relative evidence it must hold the whole stack already, and the planes
    /// are then folded once more to be watched.
    #[must_use]
    pub fn new(like: &BandMerge) -> Self {
        let each = || like.sizes.iter().map(|s| s.pixels());
        Self {
            label: -1,
            most: each().map(|n| vec![0.0; n]).collect(),
            winner: each().map(|n| vec![-1; n]).collect(),
            sum: each().map(|n| vec![0.0; n]).collect(),
            greatest: like
                .relative
                .as_ref()
                .map_or(Vec::new(), |r| r.greatest().to_vec()),
            finest: like.relative_evidence_levels().start,
        }
    }

    /// Name the plane folded next.
    pub fn next_plane(&mut self, label: usize) {
        self.label = i32::try_from(label).unwrap_or(i32::MAX);
    }

    /// Per level, the plane with the most weight at each place (-1: none had
    /// any, and the place is the plain mean).
    #[must_use]
    pub fn winner(&self) -> &[Vec<i32>] {
        &self.winner
    }

    /// Per level, the winner's share of all weight there; NaN without any.
    #[must_use]
    pub fn share(&self) -> Vec<Vec<f32>> {
        let share = |(most, sum): (&Vec<f32>, &Vec<f64>)| {
            let one = |(m, s): (&f32, &f64)| (f64::from(*m) / s) as f32;
            most.iter().zip(sum).map(one).collect()
        };
        self.most.iter().zip(&self.sum).map(share).collect()
    }

    fn note(&mut self, k: usize, weight: impl Fn(usize) -> f32 + Sync) {
        let label = self.label;
        self.most[k]
            .par_iter_mut()
            .zip(&mut self.winner[k])
            .zip(&mut self.sum[k])
            .enumerate()
            .for_each(|(j, ((most, winner), sum))| {
                let w = weight(j);
                if w > *most {
                    (*most, *winner) = (w, label);
                }
                *sum += f64::from(w);
            });
    }

    fn under_rule(&self, k: usize) -> bool {
        k >= self.finest && k - self.finest < self.greatest.len()
    }

    /// Level `k`'s weights as the fold uses them, where no rule changes them.
    pub(super) fn plain(&mut self, k: usize, w: &[f32]) {
        if !self.under_rule(k) {
            self.note(k, |j| w[j]);
        }
    }

    /// Level `k`'s weights under the rule: each times what its plane keeps of it
    /// at the finish, the gains of its two nodes in the shares `slots::add`
    /// splits a plane into.
    pub(super) fn ruled(
        &mut self,
        k: usize,
        on: RelativeEvidence,
        gate: f32,
        evidence: &[f32],
        own: Own,
        w: &[f32],
    ) {
        if !self.under_rule(k) {
            return;
        }
        let greatest = std::mem::take(&mut self.greatest[k - self.finest]);
        self.note(k, |j| {
            let Some(gains) = on.rule.gains(greatest[j], gate) else {
                return w[j];
            };
            let e = own.held_against(on.contrast, evidence, j);
            w[j] * kept_share(&gains, greatest[j], e)
        });
        self.greatest[k - self.finest] = greatest;
    }
}

/// The part of its weight a plane of evidence `e` keeps under `gains`.
pub(super) fn kept_share(gains: &[f32; SLOTS], greatest: f32, e: f32) -> f32 {
    let top = slots::top_node(greatest);
    let (n, share) = slots::split(e.max(slots::LEAST_EVIDENCE));
    (1.0 - share) * gains[slots::slot_of(n, top)] + share * gains[slots::slot_of(n + 1, top)]
}

impl BandMerge {
    /// The averaging gate's thresholds at every level it can judge, as this
    /// merge would use them now; empty when the gate is off.
    #[must_use]
    pub fn gate_thresholds(&self) -> Vec<EnsembleThresholds> {
        if self.zmax.is_empty() {
            return Vec::new();
        }
        (0..self.sizes.len() - 1)
            .map(|k| self.ensemble_thresholds(k))
            .collect()
    }

    /// Judge with these thresholds instead of measuring them: those of the whole
    /// render this merge is one rectangle of ([`Self::gate_thresholds`]).
    pub fn carry_thresholds(&mut self, from: Vec<EnsembleThresholds>) {
        self.carried = from;
    }

    /// Fold the next planes with `watch` looking on, or take it back.
    pub fn watch(&mut self, watch: Option<Box<Watch>>) -> Option<Box<Watch>> {
        std::mem::replace(&mut self.watch, watch)
    }
}

#[cfg(test)]
#[path = "pyramid-window-tests.rs"]
mod tests;

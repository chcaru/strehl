//! Relative evidence across planes in the fold: what [`BandMerge`] keeps beside
//! its sums, and how it is used at the finish. The arithmetic of one place, and
//! why sums are kept apart by evidence, is in [`crate::evidence_slots`]; the
//! record is `experiments/quality-fixes-2026-12-18/qf-hazerule.md`.
//!
//! Off unless [`BandMerge::with_relative_evidence`] turns it on. Off, nothing is
//! allocated or computed and every byte is what it was.

use super::*;
use crate::evidence_slots::{self as slots, Rule, SLOTS};

/// Most sums a slot can hold: the weight and one for each plane.
const MOST_TERMS: usize = 16;
/// Places a pool task takes at least: a place is little work.
const PLACES_PER_TASK: usize = 512;

/// The rule and the levels it acts on.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RelativeEvidence {
    pub rule: Rule,
    /// The coarsest level it acts on: a band, or the base (`None`). The finest
    /// is always 2, since levels 0 and 1 choose well by themselves.
    pub coarsest: Option<usize>,
}

/// The finest level the rule acts on.
pub(super) const FINEST: usize = 2;

/// The slots of every place of the chosen levels.
#[derive(Clone, Debug)]
pub(super) struct Kept {
    pub(super) on: RelativeEvidence,
    /// By level from [`FINEST`]: each place's greatest evidence so far.
    greatest: Vec<Vec<f32>>,
    /// The same, `SLOTS * (1 + planes)` sums a place, a place's side by side.
    sums: Vec<Vec<f32>>,
}

impl Kept {
    fn new(on: RelativeEvidence, sizes: &[LevelSize], planes: usize) -> Self {
        let base = sizes.len() - 1;
        let last = on.coarsest.unwrap_or(base).min(base);
        let levels = || sizes[..=last].iter().skip(FINEST).map(LevelSize::pixels);
        Self {
            on,
            greatest: levels().map(|n| filled(n, slots::LEAST_EVIDENCE)).collect(),
            sums: levels()
                .map(|n| filled(n * SLOTS * (1 + planes), 0.0))
                .collect(),
        }
    }

    fn holds(&self, k: usize) -> bool {
        k >= FINEST && k - FINEST < self.greatest.len()
    }

    pub(super) fn reset(&mut self) {
        for v in &mut self.greatest {
            v.fill(slots::LEAST_EVIDENCE);
        }
        for v in &mut self.sums {
            v.fill(0.0);
        }
    }

    /// One plane at level `k`: its evidence there, its weight and its
    /// coefficients, one slice for each of the merge's planes.
    pub(super) fn add(&mut self, k: usize, evidence: &[f32], w: &[f32], bands: &[&[f32]]) {
        if !self.holds(k) {
            return;
        }
        let terms = 1 + bands.len();
        self.greatest[k - FINEST]
            .par_iter_mut()
            .zip(self.sums[k - FINEST].par_chunks_exact_mut(SLOTS * terms))
            .enumerate()
            .with_min_len(PLACES_PER_TASK)
            .for_each(|(j, (greatest, sums))| {
                let mut x = [0.0_f32; MOST_TERMS];
                x[0] = w[j];
                for (x, band) in x[1..].iter_mut().zip(bands) {
                    *x = w[j] * (band[j] / SOFT_NUMERATOR_SCALE);
                }
                slots::add(greatest, sums, evidence[j], &x[..terms]);
            });
    }

    pub(super) fn join(&mut self, other: &Self) {
        assert_eq!(self.on, other.on, "cannot absorb a different rule");
        for ((greatest, sums), (theirs, others)) in self
            .greatest
            .iter_mut()
            .zip(&mut self.sums)
            .zip(other.greatest.iter().zip(&other.sums))
        {
            assert_eq!(sums.len(), others.len(), "combining unequal slots");
            let each = others.len() / theirs.len();
            greatest
                .par_iter_mut()
                .zip(sums.par_chunks_exact_mut(each))
                .zip(theirs.par_iter().zip(others.par_chunks_exact(each)))
                .with_min_len(PLACES_PER_TASK)
                .for_each(|((g, s), (t, o))| slots::join(g, s, *t, o));
        }
    }

    /// Give both the greater of their greatest evidences at every place.
    fn share_greatest(&mut self, other: &mut Self) {
        assert_eq!(self.on, other.on, "two halves under different rules");
        for ((greatest, sums), (theirs, others)) in self
            .greatest
            .iter_mut()
            .zip(&mut self.sums)
            .zip(other.greatest.iter_mut().zip(&mut other.sums))
        {
            let each = others.len() / theirs.len();
            greatest
                .par_iter_mut()
                .zip(sums.par_chunks_exact_mut(each))
                .zip(theirs.par_iter_mut().zip(others.par_chunks_exact_mut(each)))
                .with_min_len(PLACES_PER_TASK)
                .for_each(|((g, s), (t, o))| {
                    let both = g.max(*t);
                    slots::rise(g, s, both);
                    slots::rise(t, o, both);
                });
        }
    }

    /// Level `k`'s sums under the rule, `1 + planes` a place: `sum g w`, then
    /// `sum g w L / 65536` of each plane, over a scale of the place's own. Where
    /// the ramp is 0 they are `today(place, term)`, unscaled.
    pub(super) fn weighed(
        &self,
        k: usize,
        gate: f32,
        planes: usize,
        today: impl Fn(usize, usize) -> f32 + Sync,
    ) -> Option<Vec<f32>> {
        if !self.holds(k) {
            return None;
        }
        let terms = 1 + planes;
        let greatest = &self.greatest[k - FINEST];
        let mut out = filled(greatest.len() * terms, 0.0);
        out.par_chunks_exact_mut(terms)
            .zip(greatest.par_iter())
            .zip(self.sums[k - FINEST].par_chunks_exact(SLOTS * terms))
            .enumerate()
            .with_min_len(PLACES_PER_TASK)
            .for_each(|(j, ((out, greatest), sums))| {
                if let Some(gains) = self.on.rule.gains(*greatest, gate) {
                    slots::weigh(sums, &gains, out);
                } else {
                    for (term, o) in out.iter_mut().enumerate() {
                        *o = today(j, term);
                    }
                }
            });
        Some(out)
    }

    #[cfg(test)]
    pub(super) fn greatest_bits(&self) -> Vec<Vec<u32>> {
        let bits = |v: &Vec<f32>| v.iter().map(|x| x.to_bits()).collect();
        self.greatest.iter().map(bits).collect()
    }

    fn floats(&self) -> usize {
        self.greatest
            .iter()
            .chain(&self.sums)
            .map(Vec::len)
            .sum::<usize>()
    }
}

/// The finest level's evidence of the plane being folded, brought down level by
/// level. Its own chain, because the pooled evidence of the selection mixes in
/// each coarser band's energy.
#[derive(Debug, Clone, Default)]
pub(super) struct Chain {
    here: Vec<f32>,
    next: Vec<f32>,
    /// Tests only: level 1's evidence of the last plane, and evidence to use in
    /// place of the next plane's own (a placebo).
    #[cfg(test)]
    pub(super) seen: Vec<f32>,
    #[cfg(test)]
    pub(super) planted: Option<Vec<f32>>,
}

impl Chain {
    /// From level 1's reduced evidence to level 2.
    pub(super) fn start(&mut self, level1: &[f32], sizes: &[LevelSize], scratch: &mut [f32]) {
        #[cfg(test)]
        let planted = self.planted.take();
        #[cfg(test)]
        let level1 = {
            self.seen = level1.to_vec();
            planted.as_deref().unwrap_or(level1)
        };
        self.here.resize(sizes[FINEST].pixels(), 0.0);
        self.next.resize(sizes[FINEST].pixels(), 0.0);
        reduce(level1, sizes[1], &mut self.here, scratch);
    }

    /// The evidence at the level the chain has reached.
    pub(super) fn at(&self, size: LevelSize) -> &[f32] {
        &self.here[..size.pixels()]
    }

    /// From level `k` to `k + 1`.
    pub(super) fn step(&mut self, k: usize, sizes: &[LevelSize], scratch: &mut [f32]) {
        let (from, to) = (sizes[k], sizes[k + 1]);
        reduce(
            &self.here[..from.pixels()],
            from,
            &mut self.next[..to.pixels()],
            scratch,
        );
        std::mem::swap(&mut self.here, &mut self.next);
    }
}

impl BandMerge {
    /// This merge with the rule of relative evidence at its coarse levels.
    ///
    /// Panics once a frame is folded, on a merge whose totals an external
    /// executor holds, and where [`Self::relative_evidence_refusal`] has a
    /// reason.
    #[must_use]
    pub fn with_relative_evidence(mut self, on: RelativeEvidence) -> Self {
        assert_eq!(self.frames, 0, "the rule is set before the first frame");
        assert!(!self.released, "an external executor does not run the rule");
        if let Some(why) = self.relative_evidence_refusal() {
            panic!("relative evidence: {why}");
        }
        assert!(
            on.coarsest.is_none_or(|k| k >= FINEST),
            "the rule acts from level {FINEST} on"
        );
        self.relative = Some(Box::new(Kept::new(on, &self.sizes, self.planes)));
        self
    }

    /// Why this merge cannot fold with the rule, or `None`.
    pub fn relative_evidence_refusal(&self) -> Option<&'static str> {
        if let Some(why) = Self::config_refusal(self.cfg) {
            return Some(why);
        }
        if cfg!(feature = "temporal-energy") {
            return Some("a research feature is compiled into the fold");
        }
        if self.cfg.mean_coarse != 0 {
            return Some("coarse bands are averaged (STREHL_PYRAMID_MEAN_COARSE)");
        }
        if self.cfg.base != BaseBand::WeightedFromCoarsest {
            return Some("the base is not weighted");
        }
        if self.planes >= MOST_TERMS {
            return Some("too many planes");
        }
        if self.sizes.len() <= FINEST {
            return Some("the picture is too small for a level it acts on");
        }
        None
    }

    /// The rule this merge folds with.
    pub fn relative_evidence(&self) -> Option<RelativeEvidence> {
        self.relative.as_ref().map(|r| r.on)
    }

    /// f32 the rule keeps, 0 when it is off. Not part of
    /// [`Self::accumulator_floats`], which has to equal the estimate the
    /// canonical chunks are planned with: counting it there would move the
    /// chunks, and with them the bytes of the levels the rule leaves alone.
    pub fn relative_evidence_floats(&self) -> usize {
        self.relative.as_ref().map_or(0, |r| r.floats())
    }

    /// Let two half-stacks that are finished one by one use the same greatest
    /// evidence, the greater of the two at each place. Each is then a part of
    /// the full stack, as without the rule. Call it before either is finished;
    /// without the rule it does nothing. [`Self::absorb`] needs no such call.
    pub fn share_relative_evidence(&mut self, other: &mut Self) {
        match (&mut self.relative, &mut other.relative) {
            (Some(a), Some(b)) => a.share_greatest(b),
            (None, None) => {}
            _ => panic!("one half folds with the rule and one without"),
        }
    }
}

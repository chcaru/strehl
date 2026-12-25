//! Relative evidence across planes in the fold: what [`BandMerge`] keeps beside
//! its sums, and how it is used at the finish. The arithmetic of one place, and
//! why sums are kept apart by evidence, is in [`crate::evidence_slots`]; the
//! record is `experiments/quality-fixes-2026-12-18/qf-hazerule.md`.
//!
//! Off unless [`MergeConfig::relative_evidence`] turns it on, which only the
//! program's stack command does, when [`COARSE_EVIDENCE_ENV`] asks for it. Off,
//! nothing is allocated or computed and every byte is what it was.

use super::*;
use crate::evidence_slots::{self as slots, ContrastFloor, Rule, SLOTS};

/// Most sums a slot can hold: the weight and one for each plane.
const MOST_TERMS: usize = 16;
/// Places a pool task takes at least: a place is little work.
const PLACES_PER_TASK: usize = 512;

/// The rule and the levels it acts on.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RelativeEvidence {
    pub rule: Rule,
    /// The finest level it acts on: [`FINEST`], or 1 for the experiment of
    /// `experiments/quality-fixes-2026-12-18/qf-hazefine.md`. Level 0 is where
    /// the evidence comes from, so it is not possible.
    pub finest: usize,
    /// The coarsest level it acts on: a band, or the base (`None`). The program
    /// always takes the base; a band is for tests.
    pub coarsest: Option<usize>,
    /// Planes of too little contrast give no evidence; `None` is the rule alone.
    pub contrast: Option<ContrastFloor>,
}

/// The finest level the rule acts on unless [`COARSE_EVIDENCE_FINEST_ENV`] says 1.
pub(super) const FINEST: usize = 2;
/// The least bands under the base it needs: level 1 brings the evidence down.
const LEAST_BANDS: usize = 2;

/// `STREHL_PYRAMID_COARSE_EVIDENCE=relative`: fold the coarse levels with the
/// rule of relative evidence. `relative-contrast`: the same, and a plane whose
/// finest detail is faint beside its own light gives the rule no evidence
/// ([`ContrastFloor`]). Unset or `off`, the fold is today's; anything else is
/// refused ([`check_environment`]). An experiment, never a default.
///
/// [`MergeConfig::default`] does not read it. The stack command puts it into the
/// configuration, so that a route which cannot honour it says so instead of
/// folding with a rule it does not know.
pub const COARSE_EVIDENCE_ENV: &str = "STREHL_PYRAMID_COARSE_EVIDENCE";

/// Other numbers for the contrast floor, for experiments: `0.04,0.08` is the
/// contrast at which a plane begins to give evidence and the one from which it
/// gives all of it. Refused without `relative-contrast`.
pub const COARSE_EVIDENCE_CONTRAST_ENV: &str = "STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST";

/// The finest level the rule acts on, for an experiment: 1, or 2 as without it.
/// Refused where [`COARSE_EVIDENCE_ENV`] does not ask for the rule.
pub const COARSE_EVIDENCE_FINEST_ENV: &str = "STREHL_PYRAMID_COARSE_EVIDENCE_FINEST";

/// What [`COARSE_EVIDENCE_ENV`] asks for. Panics on a value it refuses, which
/// the program has reported before ([`check_environment`]).
#[must_use]
pub fn coarse_evidence_default() -> Option<RelativeEvidence> {
    static CACHED: std::sync::OnceLock<Option<RelativeEvidence>> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| coarse_evidence_check().unwrap_or_else(|e| panic!("{e}")))
}

pub(super) fn coarse_evidence_check() -> Result<Option<RelativeEvidence>, String> {
    coarse_evidence_from(
        std::env::var(COARSE_EVIDENCE_ENV),
        std::env::var(COARSE_EVIDENCE_CONTRAST_ENV),
        std::env::var(COARSE_EVIDENCE_FINEST_ENV),
    )
}

pub(super) fn coarse_evidence_from(
    var: Result<String, std::env::VarError>,
    contrast: Result<String, std::env::VarError>,
    finest: Result<String, std::env::VarError>,
) -> Result<Option<RelativeEvidence>, String> {
    let asked = match &var {
        Err(std::env::VarError::NotPresent) => None,
        Ok(raw) if raw.trim() == "off" => None,
        Ok(raw) if raw.trim() == "relative" => Some(RelativeEvidence::reviewed()),
        Ok(raw) if raw.trim() == "relative-contrast" => Some(RelativeEvidence::with_floor()),
        _ => {
            return Err(format!(
                "{COARSE_EVIDENCE_ENV}={:?} is not relative, relative-contrast or off",
                var.as_deref().unwrap_or("(not Unicode)")
            ));
        }
    };
    let asked = if finest == Err(std::env::VarError::NotPresent) {
        asked
    } else {
        let raw = finest.as_deref().unwrap_or("(not Unicode)");
        let Some(on) = asked else {
            return Err(format!(
                "{COARSE_EVIDENCE_FINEST_ENV}={raw:?} needs {COARSE_EVIDENCE_ENV}"
            ));
        };
        let finest = match raw.trim() {
            "1" => 1,
            "2" => FINEST,
            _ => {
                return Err(format!(
                    "{COARSE_EVIDENCE_FINEST_ENV}={raw:?} is not 1 or 2, the finest level the rule \
                     acts on"
                ));
            }
        };
        Some(RelativeEvidence { finest, ..on })
    };
    if contrast == Err(std::env::VarError::NotPresent) {
        return Ok(asked);
    }
    let raw = contrast.as_deref().unwrap_or("(not Unicode)");
    let Some(on) = asked.filter(|on| on.contrast.is_some()) else {
        return Err(format!(
            "{COARSE_EVIDENCE_CONTRAST_ENV}={raw:?} needs {COARSE_EVIDENCE_ENV}=relative-contrast"
        ));
    };
    let numbers: Option<Vec<f64>> = raw.split(',').map(|n| n.trim().parse().ok()).collect();
    match numbers.as_deref() {
        // Not wider apart than f32 can tell would be a step, not a ramp.
        Some(&[least, full]) if least >= 0.0 && full >= least + 1e-6 && full <= 10.0 => {
            Ok(Some(RelativeEvidence {
                contrast: Some(ContrastFloor::new(least, full)),
                ..on
            }))
        }
        _ => Err(format!(
            "{COARSE_EVIDENCE_CONTRAST_ENV}={raw:?} is not two contrasts, the lower first, as in \
             0.04,0.08"
        )),
    }
}

impl RelativeEvidence {
    /// The rule as the review of `qf-haze` judged it, from level 2 to the base.
    pub fn reviewed() -> Self {
        Self {
            rule: Rule::reviewed(),
            finest: FINEST,
            coarsest: None,
            contrast: None,
        }
    }

    /// [`Self::reviewed`] with the contrast floor.
    pub fn with_floor() -> Self {
        Self {
            contrast: Some(ContrastFloor::reviewed()),
            ..Self::reviewed()
        }
    }

    /// The value of [`COARSE_EVIDENCE_ENV`] that asks for it.
    pub fn asked_as(&self) -> &'static str {
        match self.contrast {
            Some(_) => "relative-contrast",
            None => "relative",
        }
    }

    /// The levels it acts on in a pyramid whose base is level `base`.
    pub fn levels(&self, base: usize) -> std::ops::RangeInclusive<usize> {
        self.finest..=self.coarsest.unwrap_or(base).min(base)
    }
}

/// For the render's log and record.
impl std::fmt::Display for RelativeEvidence {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "relative, levels {} to ", self.finest)?;
        match self.coarsest {
            Some(k) => write!(f, "{k}")?,
            None => write!(f, "the base")?,
        }
        write!(f, ", {}", self.rule)?;
        match self.contrast {
            Some(floor) => write!(f, ", {floor}"),
            None => Ok(()),
        }
    }
}

/// The slots of every place of the chosen levels.
#[derive(Clone, Debug)]
pub(super) struct Kept {
    pub(super) on: RelativeEvidence,
    /// By level from the finest it acts on: each place's greatest evidence so far.
    greatest: Vec<Vec<f32>>,
    /// The same, `SLOTS * (1 + planes)` sums a place, a place's side by side.
    sums: Vec<Vec<f32>>,
}

impl Kept {
    fn new(on: RelativeEvidence, sizes: &[LevelSize], planes: usize) -> Self {
        let levels = || on.levels(sizes.len() - 1).map(|k| sizes[k].pixels());
        Self {
            on,
            greatest: levels().map(|n| filled(n, slots::LEAST_EVIDENCE)).collect(),
            sums: levels()
                .map(|n| filled(n * SLOTS * (1 + planes), 0.0))
                .collect(),
        }
    }

    fn holds(&self, k: usize) -> bool {
        k >= self.on.finest && k - self.on.finest < self.greatest.len()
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
    /// coefficients, one slice for each of the merge's planes. `own` is what the
    /// contrast floor holds the evidence against, and only read with one.
    pub(super) fn add(
        &mut self,
        k: usize,
        evidence: &[f32],
        own: Own,
        w: &[f32],
        bands: &[&[f32]],
    ) {
        if !self.holds(k) {
            return;
        }
        let terms = 1 + bands.len();
        let (floor, i) = (self.on.contrast, k - self.on.finest);
        self.greatest[i]
            .par_iter_mut()
            .zip(self.sums[i].par_chunks_exact_mut(SLOTS * terms))
            .enumerate()
            .with_min_len(PLACES_PER_TASK)
            .for_each(|(j, (greatest, sums))| {
                let mut x = [0.0_f32; MOST_TERMS];
                x[0] = w[j];
                for (x, band) in x[1..].iter_mut().zip(bands) {
                    *x = w[j] * (band[j] / SOFT_NUMERATOR_SCALE);
                }
                let e = own.held_against(floor, evidence, j);
                slots::add(greatest, sums, e, &x[..terms]);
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

    /// Level `k` from an executor's device, which holds it term by term: the
    /// greatest evidence of all places (0 before the first plane), then for each
    /// slot and in it for each term the sums of all places. It takes the place
    /// of what is kept here, or is joined to it ([`Self::join`]).
    fn put(&mut self, k: usize, held: &[f32], join: bool) {
        let i = k - self.on.finest;
        let (greatest, sums) = (&mut self.greatest[i], &mut self.sums[i]);
        let places = greatest.len();
        let each = sums.len() / places;
        assert_eq!(held.len(), places * (1 + each), "level {k}'s slots");
        let (theirs, others) = held.split_at(places);
        greatest
            .par_iter_mut()
            .zip(sums.par_chunks_exact_mut(each))
            .enumerate()
            .with_min_len(PLACES_PER_TASK)
            .for_each(|(j, (greatest, sums))| {
                let mut o = [0.0_f32; SLOTS * MOST_TERMS];
                for (i, o) in o[..each].iter_mut().enumerate() {
                    *o = others[i * places + j];
                }
                let their = theirs[j].max(slots::LEAST_EVIDENCE);
                if join {
                    slots::join(greatest, sums, their, &o[..each]);
                } else {
                    *greatest = their;
                    sums.copy_from_slice(&o[..each]);
                }
            });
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
        let i = k - self.on.finest;
        let greatest = &self.greatest[i];
        let mut out = filled(greatest.len() * terms, 0.0);
        out.par_chunks_exact_mut(terms)
            .zip(greatest.par_iter())
            .zip(self.sums[i].par_chunks_exact(SLOTS * terms))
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

    /// By level from the finest it acts on, each place's greatest evidence so far.
    pub(super) fn greatest(&self) -> &[Vec<f32>] {
        &self.greatest
    }

    /// The same, for a merge that is let go.
    pub(super) fn into_greatest(self) -> Vec<Vec<f32>> {
        self.greatest
    }

    fn floats(&self) -> usize {
        self.greatest
            .iter()
            .chain(&self.sums)
            .map(Vec::len)
            .sum::<usize>()
    }
}

/// A plane at one level, as the contrast floor asks for it.
#[derive(Clone, Copy)]
pub(super) struct Own<'a> {
    /// Its light there: the luma's Gaussian level, not the band.
    pub(super) light: &'a [f32],
    /// Its luma noise variance there, the band gain of the finest level, where
    /// the evidence comes from, and the least noise unit.
    pub(super) variance: &'a [f32],
    pub(super) beta: f32,
    pub(super) unit_min: f32,
}

impl Own<'_> {
    /// The energy one unit of the finest level's evidence stands for, as
    /// `fused_pooled_level` divided by it there.
    pub(super) fn unit(&self, j: usize) -> f32 {
        (self.beta * self.variance[j].max(0.0)).max(self.unit_min)
    }

    /// The evidence the plane gives at place `j`: all of it, or what the
    /// contrast floor leaves.
    #[inline]
    pub(super) fn held_against(
        &self,
        floor: Option<ContrastFloor>,
        evidence: &[f32],
        j: usize,
    ) -> f32 {
        match floor {
            Some(floor) => floor.evidence(evidence[j], self.unit(j), self.light[j]),
            None => evidence[j],
        }
    }
}

/// The finest level's evidence of the plane being folded, brought down level by
/// level. Its own chain, because the pooled evidence of the selection mixes in
/// each coarser band's energy.
#[derive(Debug, Clone, Default)]
pub(super) struct Chain {
    here: Vec<f32>,
    next: Vec<f32>,
    /// By level from `finest` to the base: the plane's light, kept before the
    /// luma pyramid takes its differences. Empty without a contrast floor.
    light: Vec<Vec<f32>>,
    finest: usize,
    /// Tests only: level 1's evidence of the last plane, and evidence to use in
    /// place of the next plane's own (a placebo).
    #[cfg(test)]
    pub(super) seen: Vec<f32>,
    #[cfg(test)]
    pub(super) planted: Option<Vec<f32>>,
}

impl Chain {
    /// From level 1's reduced evidence to the finest level the rule acts on.
    pub(super) fn start(
        &mut self,
        level1: &[f32],
        finest: usize,
        sizes: &[LevelSize],
        scratch: &mut [f32],
    ) {
        #[cfg(test)]
        let planted = self.planted.take();
        #[cfg(test)]
        let level1 = {
            self.seen = level1.to_vec();
            planted.as_deref().unwrap_or(level1)
        };
        let px = sizes[finest].pixels();
        self.here.resize(px, 0.0);
        self.next.resize(px, 0.0);
        if finest == 1 {
            self.here[..px].copy_from_slice(level1);
        } else {
            reduce(level1, sizes[1], &mut self.here, scratch);
        }
    }

    /// Keep the plane's light from a luma pyramid that still holds Gaussian
    /// levels, for the levels `on` acts on, or let go of it where no floor asks
    /// for it.
    pub(super) fn keep_light(&mut self, gaussian: &[Vec<f32>], on: Option<RelativeEvidence>) {
        self.finest = on.map_or(FINEST, |on| on.finest);
        let levels = match on.and_then(|on| on.contrast) {
            Some(_) => &gaussian[self.finest..],
            None => &[],
        };
        self.light.resize_with(levels.len(), Vec::new);
        for (kept, level) in self.light.iter_mut().zip(levels) {
            kept.clone_from(level);
        }
    }

    /// The plane's light at level `k`; nothing where it was not kept.
    pub(super) fn light(&self, k: usize) -> &[f32] {
        self.light.get(k - self.finest).map_or(&[], Vec::as_slice)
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
    /// This merge with the rule of relative evidence at its coarse levels,
    /// as [`MergeConfig::relative_evidence`] gives it from the start.
    ///
    /// Panics once a frame is folded, on a merge whose totals an external
    /// executor holds, and where [`Self::relative_evidence_refusal`] has a
    /// reason.
    #[must_use]
    pub fn with_relative_evidence(mut self, on: RelativeEvidence) -> Self {
        assert_eq!(self.frames, 0, "the rule is set before the first frame");
        assert!(
            !self.released,
            "a merge whose totals an executor holds has the rule in its configuration"
        );
        if let Some(why) =
            Self::relative_evidence_refusal(self.cfg, self.planes, self.sizes.len() - 1)
        {
            panic!("relative evidence: {why}");
        }
        assert!(
            (1..=FINEST).contains(&on.finest) && on.coarsest.is_none_or(|k| k >= on.finest),
            "the rule acts from level 1 or {FINEST} on"
        );
        self.cfg.relative_evidence = Some(on);
        self.relative = Some(Box::new(Kept::new(on, &self.sizes, self.planes)));
        self
    }

    /// Why a merge of this configuration, with `planes` planes and `bands` bands
    /// under its base, cannot fold with the rule, or `None`.
    pub fn relative_evidence_refusal(
        cfg: MergeConfig,
        planes: usize,
        bands: usize,
    ) -> Option<&'static str> {
        if let Some(why) = Self::relative_evidence_config_refusal(cfg) {
            return Some(why);
        }
        if planes >= MOST_TERMS {
            return Some("too many planes");
        }
        if bands < LEAST_BANDS {
            return Some("the picture is too small for a level it acts on");
        }
        None
    }

    /// The part of [`Self::relative_evidence_refusal`] a configuration alone
    /// decides.
    pub(super) fn relative_evidence_config_refusal(cfg: MergeConfig) -> Option<&'static str> {
        if let Some(why) = Self::config_refusal(cfg) {
            return Some(why);
        }
        if cfg.mean_coarse != 0 {
            return Some("coarse bands are averaged (STREHL_PYRAMID_MEAN_COARSE)");
        }
        if cfg.base != BaseBand::WeightedFromCoarsest {
            return Some("the base is not weighted");
        }
        None
    }

    /// The levels whose slots this merge keeps on the host; empty without the
    /// rule, and in a merge whose totals an external executor holds.
    pub fn relative_evidence_levels(&self) -> std::ops::Range<usize> {
        self.relative.as_ref().map_or(FINEST..FINEST, |r| {
            r.on.finest..r.on.finest + r.greatest.len()
        })
    }

    /// Take level `k`'s slots from an external executor that holds them term by
    /// term: the greatest evidence of all places (0 before the first plane),
    /// then for each of [`SLOTS`] slots the weight's sums of all places and
    /// those of each plane. With `join` they are joined to this merge's, as
    /// [`Self::absorb`] joins them; without it they take their place.
    ///
    /// Panics on a level outside [`Self::relative_evidence_levels`] and on
    /// another length.
    pub fn put_relative_evidence(&mut self, k: usize, held: &[f32], join: bool) {
        let kept = self.relative.as_mut().expect("a merge that keeps slots");
        kept.put(k, held, join);
    }

    /// f32 the rule keeps, 0 when it is off. Not part of
    /// [`Self::accumulator_floats`], which has to equal the estimate the
    /// canonical chunks are planned with: counting it there would move the
    /// chunks, and with them the bytes of the levels the rule leaves alone.
    pub fn relative_evidence_floats(&self) -> usize {
        self.relative.as_ref().map_or(0, |r| r.floats())
    }

    /// [`Self::relative_evidence_floats`] of a merge of this geometry and
    /// configuration, without building one: for a memory plan.
    pub fn planning_relative_floats(
        width: usize,
        height: usize,
        planes: usize,
        cfg: MergeConfig,
    ) -> usize {
        let Some(on) = cfg.relative_evidence else {
            return 0;
        };
        let sizes = level_sizes(width, height, cfg.bands);
        let places: usize = on.levels(sizes.len() - 1).map(|k| sizes[k].pixels()).sum();
        places * (1 + SLOTS * (1 + planes))
    }

    /// Each kept level's greatest evidences, then its sums, a place's side by
    /// side: for a check of an external executor against the CPU's fold.
    #[doc(hidden)]
    pub fn relative_evidence_kept(&self) -> Vec<[&[f32]; 2]> {
        self.relative.as_ref().map_or(Vec::new(), |r| {
            let levels = r.greatest.iter().zip(&r.sums);
            levels.map(|(g, s)| [&g[..], &s[..]]).collect()
        })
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

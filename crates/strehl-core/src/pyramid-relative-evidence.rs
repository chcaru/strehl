//! Relative evidence across planes in the fold: what [`BandMerge`] keeps beside
//! its sums, and how it is used at the finish. The arithmetic of one place, and
//! why sums are kept apart by evidence, is in [`crate::evidence_slots`]; the
//! record is `experiments/quality-fixes-2026-12-18/qf-hazerule.md`.
//!
//! Off unless [`MergeConfig::relative_evidence`] turns it on, which only the
//! program's stack command does, when [`COARSE_EVIDENCE_ENV`] asks for it. Off,
//! nothing is allocated or computed and every byte is what it was.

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

/// `STREHL_PYRAMID_COARSE_EVIDENCE=relative`: fold the coarse levels with the
/// rule of relative evidence. Unset or `off`, the fold is today's; anything else
/// is refused ([`check_environment`]). An experiment, never a default.
///
/// [`MergeConfig::default`] does not read it. The stack command puts it into the
/// configuration, so that a route which cannot honour it says so instead of
/// folding with a rule it does not know.
pub const COARSE_EVIDENCE_ENV: &str = "STREHL_PYRAMID_COARSE_EVIDENCE";

/// Experiment only, never for a default or a setting: other numbers for the
/// rule, as `r0=0.5,k=16,ramp=0.7:1.4,coarsest=4`, each part optional.
/// `coarsest` is a level, or `base`. Refused unless [`COARSE_EVIDENCE_ENV`] is on.
pub const COARSE_EVIDENCE_SWEEP_ENV: &str = "STREHL_PYRAMID_COARSE_EVIDENCE_SWEEP";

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
        std::env::var(COARSE_EVIDENCE_SWEEP_ENV),
    )
}

pub(super) fn coarse_evidence_from(
    var: Result<String, std::env::VarError>,
    sweep: Result<String, std::env::VarError>,
) -> Result<Option<RelativeEvidence>, String> {
    let on = match &var {
        Err(std::env::VarError::NotPresent) => false,
        Ok(raw) if raw.trim() == "off" => false,
        Ok(raw) if raw.trim() == "relative" => true,
        _ => {
            return Err(format!(
                "{COARSE_EVIDENCE_ENV}={:?} is not relative or off",
                var.as_deref().unwrap_or("(not Unicode)")
            ));
        }
    };
    match sweep {
        Err(std::env::VarError::NotPresent) => Ok(on.then(RelativeEvidence::reviewed)),
        _ if !on => Err(format!(
            "{COARSE_EVIDENCE_SWEEP_ENV} is set without {COARSE_EVIDENCE_ENV}=relative"
        )),
        Err(e) => Err(format!("{COARSE_EVIDENCE_SWEEP_ENV}: {e}")),
        Ok(raw) => swept(&raw).map(Some).ok_or_else(|| {
            format!(
                "{COARSE_EVIDENCE_SWEEP_ENV}={raw:?} is not like \
                     r0=0.5,k=16,ramp=0.7:1.4,coarsest=4 (coarsest: 2 or more, or base)"
            )
        }),
    }
}

fn swept(raw: &str) -> Option<RelativeEvidence> {
    let (mut r0, mut k, mut ramp, mut coarsest) = (0.5, 16.0, (0.7, 1.4), None);
    let number = |v: &str| v.parse::<f64>().ok().filter(|v| v.is_finite() && *v > 0.0);
    for part in raw.split(',') {
        match part.trim().split_once('=')? {
            ("r0", v) => r0 = number(v)?,
            ("k", v) => k = number(v)?,
            ("ramp", v) => {
                let (from, to) = v.split_once(':')?;
                ramp = (number(from)?, number(to)?);
            }
            ("coarsest", "base") => coarsest = None,
            ("coarsest", v) => coarsest = Some(v.parse().ok().filter(|k| *k >= FINEST)?),
            _ => return None,
        }
    }
    (ramp.0 < ramp.1).then(|| RelativeEvidence {
        rule: Rule::new(r0, k, ramp),
        coarsest,
    })
}

impl RelativeEvidence {
    /// The rule as the review of `qf-haze` judged it, from level 2 to the base.
    pub fn reviewed() -> Self {
        Self {
            rule: Rule::reviewed(),
            coarsest: None,
        }
    }

    /// The levels it acts on in a pyramid whose base is level `base`.
    pub fn levels(&self, base: usize) -> std::ops::RangeInclusive<usize> {
        FINEST..=self.coarsest.unwrap_or(base).min(base)
    }
}

/// For the render's log and record.
impl std::fmt::Display for RelativeEvidence {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "relative, levels {FINEST} to ")?;
        match self.coarsest {
            Some(k) => write!(f, "{k}")?,
            None => write!(f, "the base")?,
        }
        write!(f, ", {}", self.rule)
    }
}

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

    /// Level `k` from an executor's device, which holds it term by term: the
    /// greatest evidence of all places (0 before the first plane), then for each
    /// slot and in it for each term the sums of all places. It takes the place
    /// of what is kept here, or is joined to it ([`Self::join`]).
    fn put(&mut self, k: usize, held: &[f32], join: bool) {
        let (greatest, sums) = (&mut self.greatest[k - FINEST], &mut self.sums[k - FINEST]);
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
            on.coarsest.is_none_or(|k| k >= FINEST),
            "the rule acts from level {FINEST} on"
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
        if bands < FINEST {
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
        if cfg!(feature = "temporal-energy") {
            return Some("a research feature is compiled into the fold");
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
        let kept = self.relative.as_ref().map_or(0, |r| r.greatest.len());
        FINEST..FINEST + kept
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

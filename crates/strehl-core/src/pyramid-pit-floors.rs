//! A second read of the stack that merges its fine sizes by how well a plane
//! fits the picture the first read made. An experiment, off unless
//! [`PITS_ENV`] asks for it; the record is
//! `experiments/quality-fixes-2026-12-18/qf-pitfit.md`, and the arithmetic is
//! `qf-pitdiscs/q3-spec.md` of the same folder ("the page" below), as of round 4.
//!
//! # Why
//!
//! Beside a pit a glint's blur sweeps over the dark floor. The merge takes its
//! finest sizes from the bright rims of that blur and its larger ones from the
//! sharp planes; the sum falls under every plane, and the last clamp writes the
//! darkest plane's value: a flat grey disc.
//!
//! # What it does
//!
//! [`PitRead::new`] takes from a finished merge what the second read needs.
//! [`PitRead::add`] sees each plane once more, works out the weight today's
//! merge gave it, and multiplies it by a factor of the evidence the haze rule
//! holds and of the plane's light against that merge's own picture.
//! [`PitRead::finish`] says where the new levels take the place of today's.
//!
//! No aligned frame is kept: what is held does not grow with the planes.

use super::window::kept_share;
use super::*;
use crate::CfaPlane;
use crate::evidence_slots::ContrastFloor;
use crate::noise::NoiseModel;
use crate::portable_math as pm;

/// `STREHL_PYRAMID_PITS=two-reads`: merge the fine sizes once more, by how well
/// each plane fits the picture of the first read. Unset or `off`, the merge is
/// today's; anything else is refused ([`check_environment`]).
///
/// [`BandMerge`] does not know it. A route that folds has to ask
/// ([`pits_default`]) and to refuse where it cannot do it.
pub const PITS_ENV: &str = "STREHL_PYRAMID_PITS";

/// Whether [`PITS_ENV`] asks for the second read. Panics on a value it refuses,
/// which the program has reported before ([`check_environment`]).
#[must_use]
pub fn pits_default() -> bool {
    static CACHED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| pits_from(std::env::var(PITS_ENV)).unwrap_or_else(|e| panic!("{e}")))
}

pub(super) fn pits_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    match &var {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Ok(raw) if raw.trim() == "off" => Ok(false),
        Ok(raw) if raw.trim() == "two-reads" => Ok(true),
        _ => Err(format!(
            "{PITS_ENV}={:?} is not two-reads or off",
            var.as_deref().unwrap_or("(not Unicode)")
        )),
    }
}

// ---- the form: its numbers ---------------------------------------------------

/// The sizes that are merged again: levels 0 to 3, 2 to 16 px.
const FINE: usize = 4;
/// The levels whose held evidence is a key.
const KEYS: std::ops::RangeInclusive<usize> = 2..=4;
/// The largest size whose light is asked for: level 5, 64 px.
const LAST_LIGHT: usize = 5;
/// How many sizes above its own a level's light is held against the picture at.
const LIGHTS: usize = 2;

/// Every number of the form. They come from the page, section 5, which says
/// where each is from; this file changes none of them.
#[derive(Clone, Debug)]
struct Numbers {
    /// For each fine level, the levels whose evidence it asks for, and the share
    /// of the greatest evidence from which a plane is let in whole.
    keys: [&'static [(usize, f32)]; FINE],
    /// The power under that share is 2 to this.
    key_squarings: u32,
    /// Added to every light before its logarithm, DN.
    pedestal: f32,
    /// How much lighter than the picture a plane may be, in the logarithm, and
    /// the width of the fall after it.
    allowance: f32,
    width: f32,
    /// A plane this much darker than the picture, in the logarithm, is not asked
    /// about its light at the first `excused` levels.
    excuse: f32,
    excused: usize,
    /// Where the best plane's factor is at or under the first, nobody is let in
    /// and today's level stays; from the second on the form's stands whole.
    nobody: (f32, f32),
    /// The form acts where the greatest evidence at 8 px is over the first,
    /// wholly from the second on.
    evidence: (f32, f32),
    /// And where today's sum lies this many noise spreads out of the planes'
    /// range, with everything this many samples round it.
    range: (f32, f32),
    grow: usize,
    /// Today stays where the form's sum lies as far out as today's: from the
    /// first share of that to the second, and from so many spreads on.
    no_nearer: (f32, f32),
    no_nearer_range: (f32, f32),
    /// How many times the smooth part of the site differences at 2 px is taken
    /// out of them.
    taken: f32,
}

/// How many times over the smooth part of the 2 px differences is taken out of them.
/// Once costs half as much of the finest detail (3 to 4 % of it at twice, all over the
/// picture) and leaves a little more weave at glints ([`PitMode::Once`]).
const SMOOTH_TAKEN: f32 = 2.0;

impl Numbers {
    const PAGE: Self = Self {
        keys: [
            &[(2, 0.7)],
            &[(2, 0.7), (3, 0.25)],
            &[(3, 0.5)],
            &[(4, 0.5)],
        ],
        key_squarings: 4,
        pedestal: 20.0,
        allowance: 0.5,
        width: 0.1,
        excuse: 0.3,
        excused: 2,
        nobody: (1e-12, 1e-3),
        evidence: (2.0, 8.0),
        range: (6.0, 12.0),
        grow: 4,
        no_nearer: (0.5, 1.0),
        no_nearer_range: (2.0, 4.0),
        taken: SMOOTH_TAKEN,
    };

    fn of(mode: PitMode) -> Self {
        match mode {
            PitMode::Neutral => Self::neutral(),
            PitMode::Once => Self {
                taken: 1.0,
                ..Self::PAGE
            },
            _ => Self::PAGE,
        }
    }

    /// Every plane let in with a factor of 1.
    fn neutral() -> Self {
        Self {
            keys: [&[]; FINE],
            allowance: 1e9,
            ..Self::PAGE
        }
    }

    /// How much of today's level stays at a place whose best plane has the factor
    /// `best`: a fade in the logarithm between the two numbers of `nobody`.
    #[inline]
    fn todays_share(&self, best: f32) -> f32 {
        let (none, whole) = self.nobody;
        if best <= none {
            return 1.0;
        }
        1.0 - (pm::ln(best / none) / pm::ln(whole / none)).clamp(0.0, 1.0)
    }

    /// The 2 px size of a site difference, `level` in place, `mean` that of all
    /// planes. What it keeps along more than a sample or two is taken out of it,
    /// `taken` times over, but never more than is there and never where the smooth
    /// part has the other sign: so a glint's rim lays nothing on the skin beside it.
    fn fine_differences(&self, level: &mut [f32], mean: &[f32], size: LevelSize, ws: &mut Scratch) {
        let mut smooth: Vec<f32> = vec![0.0; level.len()];
        put(&mut smooth, |j| level[j] - mean[j]);
        smooth5(&mut smooth, size, &mut ws.two);
        let each = level.par_iter_mut().zip(mean.par_iter().zip(&smooth));
        each.for_each(|(level, (mean, smooth))| {
            let kept = *level - mean;
            if smooth * kept > 0.0 {
                *level -= (self.taken * smooth.abs()).min(kept.abs()).copysign(kept);
            }
        });
    }
}

// ---- the second read ---------------------------------------------------------

/// Scratch of the operators.
#[derive(Debug, Clone)]
struct Scratch {
    two: Vec<f32>,
}

/// `out[j] = f(j)`, side by side.
fn put(out: &mut [f32], f: impl Fn(usize) -> f32 + Sync) {
    let parts = out.par_iter_mut().enumerate().with_min_len(1 << 12);
    parts.for_each(|(j, o)| *o = f(j));
}

fn ramp(x: f32, (low, high): (f32, f32)) -> f32 {
    ((x - low) / (high - low)).clamp(0.0, 1.0)
}

/// Whether a plane's channel holds a difference between a colour's sites, not
/// its light ([`SITE_LIFT_SLOTS`]).
fn is_difference(c: usize) -> bool {
    SITE_LIFT_SLOTS.iter().all(|slots| slots[0] != c)
}

/// The numbers the second read sums in: 32 bits, or 64 for the check.
trait Real: Copy + Send + Sync + Default {
    fn of(v: f64) -> Self;
    fn add(self, shift: Self, v: Self) -> Self;
    fn times(self, v: f32) -> Self;
    fn over(self, den: Self) -> f32;
}

macro_rules! real {
    ($t:ty) => {
        impl Real for $t {
            #[inline]
            fn of(v: f64) -> Self {
                v as $t
            }
            #[inline]
            fn add(self, shift: Self, v: Self) -> Self {
                self * shift + v
            }
            #[inline]
            #[allow(clippy::unnecessary_cast)]
            fn times(self, v: f32) -> Self {
                self * v as $t
            }
            #[inline]
            #[allow(clippy::unnecessary_cast)]
            fn over(self, den: Self) -> f32 {
                (self / den) as f32
            }
        }
    };
}
real!(f32);
real!(f64);

/// The sums of one fine level. A weight times its factor runs over more powers
/// of ten than f32 holds, and only quotients count: so each place holds its sums
/// over a power of two of its own, that of its greatest plane so far.
#[derive(Debug, Clone)]
struct Level<T> {
    num: Vec<Vec<T>>,
    den: Vec<T>,
    /// The exponent the sums are over.
    top: Vec<i32>,
    /// What one plane adds, and what the sums are multiplied by before.
    term: Vec<T>,
    shift: Vec<T>,
}

const NONE_YET: i32 = i32::MIN;

/// The power of two at or under `v`, which is over 0 and an ordinary f64.
#[inline]
fn exponent(v: f64) -> i32 {
    ((v.to_bits() >> 52) & 0x7ff) as i32 - 1023
}

impl<T: Real> Level<T> {
    fn new(places: usize, planes: usize) -> Self {
        let zeros = || vec![T::default(); places];
        Self {
            num: (0..planes).map(|_| zeros()).collect(),
            den: zeros(),
            top: vec![NONE_YET; places],
            term: zeros(),
            shift: zeros(),
        }
    }

    /// One plane: `weight(j)` and its coefficients.
    fn add(&mut self, weight: impl Fn(usize) -> f64 + Sync, bands: &[&[f32]]) {
        self.den
            .par_iter_mut()
            .zip(&mut self.top)
            .zip(self.term.par_iter_mut().zip(&mut self.shift))
            .enumerate()
            .with_min_len(1 << 12)
            .for_each(|(j, ((den, top), (term, shift)))| {
                let v = weight(j);
                (*term, *shift) = (T::default(), T::of(1.0));
                if v > 0.0 {
                    let e = exponent(v);
                    if e > *top {
                        let down = if *top == NONE_YET { -9999 } else { *top - e };
                        *shift = T::of(2f64.powi(down));
                        *top = e;
                    }
                    *term = T::of(v * 2f64.powi(-*top));
                }
                *den = den.add(*shift, *term);
            });
        let (term, shift) = (&self.term, &self.shift);
        self.num.par_iter_mut().zip(bands).for_each(|(num, band)| {
            num.par_iter_mut()
                .zip(term.par_iter().zip(shift))
                .zip(*band)
                .with_min_len(1 << 12)
                .for_each(|((num, (term, shift)), l)| *num = num.add(*shift, term.times(*l)));
        });
    }

    /// The weighted mean of channel `c` at place `j`, `None` where no weight is.
    #[inline]
    fn mean(&self, c: usize, j: usize) -> Option<f32> {
        (self.top[j] != NONE_YET).then(|| self.num[c][j].over(self.den[j]))
    }

    fn bytes(&self) -> usize {
        let each = std::mem::size_of::<T>();
        (self.num.iter().map(Vec::len).sum::<usize>() + 3 * self.den.len()) * each
            + 4 * self.top.len()
    }
}

#[derive(Debug, Clone)]
enum Sums {
    Narrow(Vec<Level<f32>>),
    Wide(Vec<Level<f64>>),
}

/// One plane as the fold takes it.
#[derive(Clone, Copy)]
pub struct PlaneIn<'a> {
    pub planes: &'a [&'a [f32]],
    pub luma: &'a [f32],
    pub variance: &'a [f32],
    pub beta: Option<&'a [f32]>,
}

/// The noise variance of one site at light `v`, in DN^2: for red, green and blue
/// the part without light and the part that `v` is multiplied by.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct SiteNoise(pub [[f32; 2]; 3]);

impl SiteNoise {
    /// What the page's reference arrays were made with: a fit by hand to one camera
    /// at one gain. A check, never the form.
    pub const BY_HAND: Self = Self([[1.8, 0.4]; 3]);

    /// The model the merge is given. Green has two planes in it: their mean, so
    /// that the luma, the mean of two sites, has half of it.
    #[must_use]
    pub fn of(model: &NoiseModel) -> Self {
        let line = |p| [model.variance(p, 0.0), model.plane(p).gain_dn_per_e];
        let (a, b) = (line(CfaPlane::G1), line(CfaPlane::G2));
        let green = std::array::from_fn(|i| 0.5 * (a[i] + b[i]));
        Self([line(CfaPlane::R), green, line(CfaPlane::B)])
    }

    #[inline]
    fn at(&self, colour: usize, v: f32) -> f32 {
        let [dark, gain] = self.0[colour];
        dark + gain * v.max(0.0)
    }

    /// The same of the green luma.
    #[inline]
    fn luma(&self, v: f32) -> f32 {
        0.5 * self.at(1, v)
    }
}

/// The darkest and the brightest plane of each site, by their luma, and what the
/// noise the engine gave the merge there was over the model's: gathered during the
/// first read. It is 1 in the light of one plain exposure, more or less than that in
/// a plane rebuilt from shots that moved, and far more where a shorter exposure was
/// fused in.
pub struct Extremes {
    noise: SiteNoise,
    /// The least luma and its noise over the model's, the greatest and its.
    seen: Vec<[f32; 4]>,
    planes: u32,
}

impl Extremes {
    #[must_use]
    pub fn new(sites: usize, noise: SiteNoise) -> Self {
        Self {
            noise,
            seen: vec![[f32::INFINITY, 1.0, f32::NEG_INFINITY, 1.0]; sites],
            planes: 0,
        }
    }

    /// A plane of the first read: its luma and the variance of that.
    pub fn see(&mut self, luma: &[f32], variance: &[f32]) {
        assert_eq!(self.seen.len(), luma.len());
        self.planes += 1;
        let (plane, noise) = (luma.par_iter().zip(variance), self.noise);
        self.seen.par_iter_mut().zip(plane).for_each(|(e, (l, v))| {
            if *l < e[0] {
                (e[0], e[1]) = (*l, v / noise.luma(*l));
            }
            if *l > e[2] {
                (e[2], e[3]) = (*l, v / noise.luma(*l));
            }
        });
    }
}

/// What a second read is made for: the form, or one of its checks.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum PitMode {
    #[default]
    Form,
    /// The form with its sums in 64 bits. A plane's factor stays in 32.
    Wide,
    /// Every plane with a factor of 1: its levels must be today's
    /// ([`PitRead::from_today`]).
    Neutral,
    /// The smooth part of the 2 px differences taken out once.
    Once,
}

/// The second read of a stack: made from the first, then given each plane again.
pub struct PitRead {
    n: Numbers,
    cfg: MergeConfig,
    sizes: Vec<LevelSize>,
    gain: BandGain,
    contrast: Option<ContrastFloor>,
    rule: RelativeEvidence,
    /// Today's merged levels and the mean of all planes, by channel.
    today: Vec<Pyramid>,
    mean: Vec<Pyramid>,
    lo: Vec<Vec<f32>>,
    hi: Vec<Vec<f32>>,
    /// For each fine level, 1 where the averaging gate chooses.
    chosen: Vec<Option<Vec<f32>>>,
    /// The greatest evidence at the levels [`KEYS`].
    most: Vec<Vec<f32>>,
    /// The same at level 1, where the haze rule acts there too; else empty.
    most_at_1: Vec<f32>,
    /// Today's green, clamped, by size from level 0 on (0 is empty).
    now: Vec<Vec<f32>>,
    /// The same, brought from the next size to the levels that excuse.
    now_above: Vec<Vec<f32>>,
    /// The model of a site's noise, and what it is times at the darkest and at the
    /// brightest plane ([`Extremes`]).
    noise: SiteNoise,
    times: Vec<[f32; 2]>,
    /// How far today's sum lies out of the planes' range.
    out: Vec<f32>,
    /// [`Mended::by_clamp`].
    by_clamp: Vec<u8>,
    sums: Sums,
    /// By fine level, the greatest factor of any plane that has a weight.
    best: Vec<Vec<f32>>,
    ws: FrameWorkspace,
    scratch: Scratch,
    /// Of the plane being looked at: its weight and its factor.
    weight: Vec<Vec<f64>>,
    factor: Vec<Vec<f32>>,
}

/// What an executor read back of the first read it folded, by channel and level:
/// today's merged levels and the mean of all planes; the planes' range by channel;
/// and the greatest evidence at 8 px.
pub struct FirstRead {
    pub today: Vec<Vec<Vec<f32>>>,
    pub mean: Vec<Vec<Vec<f32>>>,
    pub lo: Vec<Vec<f32>>,
    pub hi: Vec<Vec<f32>>,
    pub greatest: Vec<f32>,
}

impl FirstRead {
    /// The level [`Self::greatest`] is of.
    pub const GREATEST_AT: usize = *KEYS.start();
}

/// What a plane of the second read is weighed with ([`PitRead::for_executor`]).
#[derive(Clone, Copy)]
pub struct PitWeighing<'a> {
    /// By fine level, the levels whose held evidence it asks for and the share of the
    /// greatest from which a plane is let in whole; under it, squared so many times.
    pub keys: [&'static [(usize, f32)]; FINE],
    pub key_squarings: u32,
    pub pedestal: f32,
    pub allowance: f32,
    pub width: f32,
    pub excuse: f32,
    /// Green's noise variance without light, and the part light is multiplied by.
    pub noise: [f32; 2],
    /// Today's green by size, the first empty; and brought from the next size to the
    /// first levels, those that excuse a darker plane.
    pub now: &'a [Vec<f32>],
    pub now_above: &'a [Vec<f32>],
}

/// The second read's sums of one fine level, over a power of two of each place's own.
pub struct PitSums {
    pub num: Vec<Vec<f32>>,
    pub den: Vec<f32>,
    /// That power; [`Self::NONE`] where no plane has a weight.
    pub top: Vec<f32>,
    /// The greatest factor of any plane with a weight.
    pub best: Vec<f32>,
}

impl PitSums {
    pub const NONE: f32 = -1.0e9;
}

/// What the second read made.
pub struct Mended {
    /// The merged planes, clamped to the planes' range as ever.
    pub light: Vec<Vec<f32>>,
    /// Where the new fine sizes stand, 0 to 1, on the finest grid.
    pub mask: Vec<f32>,
    /// By site, a bit for each of its four greens that the last clamp wrote and not
    /// the merge: its sum lay over [`FAR_UNDER`] spreads under the least of all
    /// planes, and that over [`LIT`] DN. Bits 0 to 3 tell of this picture, 4 to 7 of
    /// today's. Such a place looks flat: the least of many planes is soft.
    pub by_clamp: Vec<u8>,
}

const FAR_UNDER: f32 = 6.0;
const LIT: f32 = 40.0;

impl Mended {
    /// Of the px where the form acts (over a half), the share that the last clamp
    /// wrote: of this picture, and of today's at the same px.
    #[must_use]
    pub fn written_by_clamp(&self) -> [f64; 2] {
        let acts = self.mask.iter().zip(&self.by_clamp);
        let (n, [now, today]) =
            acts.filter(|(m, _)| **m > 0.5)
                .fold((0u64, [0u64; 2]), |(n, [a, b]), (_, bits)| {
                    let of = |bits: u8| u64::from(bits.count_ones());
                    (n + 4, [a + of(bits & 15), b + of(bits >> 4)])
                });
        [now, today].map(|k| k as f64 / n.max(1) as f64)
    }
}

impl PitRead {
    /// Why a merge cannot be followed by the second read, or `None`. `lifted`: it
    /// lifts its sites and splits their differences by size, as the second read does.
    #[must_use]
    pub fn refusal(cfg: MergeConfig, planes: usize, lifted: bool) -> Option<&'static str> {
        // The rule may act from level 1 or 2 on: the keys ask for levels 2 to 4.
        let from_2 = |on| RelativeEvidence {
            finest: *KEYS.start(),
            ..on
        };
        if cfg.relative_evidence.map(from_2) != Some(RelativeEvidence::with_floor()) {
            return Some(
                "it stands on the haze rule: set STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast \
                 beside it, with that rule's own contrasts",
            );
        }
        if let Some(why) = BandMerge::relative_evidence_refusal(cfg, planes, cfg.bands) {
            return Some(why);
        }
        if cfg.one_exposure.is_some() {
            return Some(
                "its second read weighs with every plane's own noise (STREHL_PYRAMID_ONE_EXPOSURE)",
            );
        }
        if planes != SITE_LIFT_PLANES {
            return Some("it was only tried on stacks of four shots a plane");
        }
        if !lifted {
            return Some(
                "the site lift is off, or it keeps its differences whole \
                 (STREHL_SITE_LIFT, STREHL_SITE_LIFT_DETAIL)",
            );
        }
        if !cfg.ensemble {
            return Some("the averaging gate is off (STREHL_PYRAMID_ENSEMBLE)");
        }
        if cfg.hull != Hull::InputRange {
            return Some("the clamp to the planes' range is not today's (STREHL_HULL)");
        }
        if cfg.bands < LAST_LIGHT {
            return Some("the picture is too small for a size it asks for");
        }
        None
    }

    /// What the second read needs of the first: `merge` holds the whole stack,
    /// `plan` is its [`BandMerge::finish_plan`]. The merge's sums are let go here,
    /// before the second read's are made; its range is taken, not copied.
    /// `noise` saw every plane of the first read.
    ///
    /// Panics where [`Self::refusal`] has a reason, and where `noise` did not see as
    /// many planes as the merge holds.
    #[must_use]
    pub fn new(merge: BandMerge, plan: &FinishPlan, mode: PitMode, noise: Extremes) -> Self {
        Self::with_numbers(merge, plan, mode == PitMode::Wide, noise, Numbers::of(mode))
    }

    /// [`Self::new`] where an executor folded the first read and will take the planes
    /// of the second: `merge` is counted and holds no sums it needs, `first` is what
    /// the executor read back. Then [`Self::for_executor`] says what it weighs with,
    /// and [`Self::take_sums`] takes what it summed; [`Self::add`] is not for it.
    ///
    /// Panics as [`Self::new`], and on [`PitMode::Wide`]: an executor sums in 32 bits.
    #[must_use]
    pub fn from_executor(
        merge: &BandMerge,
        plan: &FinishPlan,
        mode: PitMode,
        noise: SiteNoise,
        first: FirstRead,
    ) -> Self {
        assert!(mode != PitMode::Wide, "an executor sums in 32 bits");
        let bands = merge.sizes.len() - 1;
        let cfg = MergeConfig { bands, ..merge.cfg };
        if let Some(why) = Self::refusal(cfg, merge.planes, merge.site_lift == Lift::On) {
            panic!("the second read: {why}");
        }
        let sizes = merge.sizes.clone();
        let FirstRead {
            today,
            mean,
            lo,
            hi,
            greatest,
        } = first;
        let by_channel = |of: Vec<Vec<Vec<f32>>>| -> Vec<Pyramid> {
            assert_eq!(of.len(), merge.planes, "channels");
            let one = |data: Vec<Vec<f32>>| {
                let right = data
                    .iter()
                    .map(Vec::len)
                    .eq(sizes.iter().map(LevelSize::pixels));
                assert!(right, "a channel's levels");
                Pyramid {
                    sizes: sizes.clone(),
                    data,
                }
            };
            of.into_iter().map(one).collect()
        };
        let one = [LevelSize {
            width: 1,
            height: 1,
        }];
        let mut read = Self {
            n: Numbers::of(mode),
            cfg,
            gain: merge.gain.clone(),
            contrast: None,
            rule: cfg.relative_evidence.expect("the refusal asks for it"),
            today: by_channel(today),
            mean: by_channel(mean),
            lo,
            hi,
            chosen: plan.blends[..FINE].to_vec(),
            most: vec![greatest],
            most_at_1: Vec::new(),
            now: Vec::new(),
            now_above: Vec::new(),
            noise,
            times: Vec::new(),
            out: Vec::new(),
            by_clamp: Vec::new(),
            sums: Sums::Narrow(Vec::new()),
            best: Vec::new(),
            // The planes' own scratch is the executor's.
            ws: FrameWorkspace::new(&one, 1),
            scratch: Scratch {
                two: vec![0.0; sizes[0].pixels() + sizes[0].width],
            },
            weight: Vec::new(),
            factor: Vec::new(),
            sizes,
        };
        let mut now = Vec::new();
        read.picture(None, &SITE_LIFT_SLOTS[1..2], |read, slots, mut sites| {
            read.clamp(slots, &mut sites);
            now = mean_of(sites.each_ref().map(Vec::as_slice));
        });
        read.note_green(now);
        read
    }

    /// What an executor weighs the second read's planes with.
    #[must_use]
    pub fn for_executor(&self) -> PitWeighing<'_> {
        PitWeighing {
            keys: self.n.keys,
            key_squarings: self.n.key_squarings,
            pedestal: self.n.pedestal,
            allowance: self.n.allowance,
            width: self.n.width,
            excuse: self.n.excuse,
            noise: self.noise.0[1],
            now: &self.now,
            now_above: &self.now_above,
        }
    }

    /// What an executor made of the second read: its sums by fine level, and by site
    /// the noise over the model's at the darkest and the brightest plane.
    pub fn take_sums(&mut self, sums: Vec<PitSums>, times: Vec<[f32; 2]>) {
        assert_eq!(sums.len(), FINE, "fine levels");
        assert_eq!(times.len(), self.sizes[0].pixels(), "sites");
        let mut levels = Vec::with_capacity(FINE);
        for (k, of) in sums.into_iter().enumerate() {
            let n = self.sizes[k].pixels();
            let right = of.num.len() == SITE_LIFT_PLANES && of.num.iter().all(|v| v.len() == n);
            assert!(right && of.den.len() == n && of.top.len() == n && of.best.len() == n);
            let top = of.top.par_iter();
            levels.push(Level {
                num: of.num,
                den: of.den,
                top: top
                    .map(|e| {
                        if *e > PitSums::NONE {
                            *e as i32
                        } else {
                            NONE_YET
                        }
                    })
                    .collect(),
                term: Vec::new(),
                shift: Vec::new(),
            });
            self.best.push(of.best);
        }
        self.sums = Sums::Narrow(levels);
        self.times = times;
        self.out = vec![f32::NEG_INFINITY; self.sizes[0].pixels()];
        self.by_clamp = vec![0; self.sizes[0].pixels()];
        let mut out = std::mem::take(&mut self.out);
        self.picture(None, &SITE_LIFT_SLOTS, |read, slots, sites| {
            read.widen(&mut out, slots, &sites);
            if slots == SITE_LIFT_SLOTS[1] {
                read.note_far_under(4, &sites);
            }
        });
        self.out = out;
    }

    fn with_numbers(
        merge: BandMerge,
        plan: &FinishPlan,
        wide: bool,
        noise: Extremes,
        n: Numbers,
    ) -> Self {
        let (noted, held) = (noise.planes, merge.frames());
        assert_eq!(noted, held, "planes noted in the first read, and merged");
        let bands = merge.sizes.len() - 1;
        let cfg = MergeConfig { bands, ..merge.cfg };
        if let Some(why) = Self::refusal(cfg, merge.planes, merge.site_lift == Lift::On) {
            panic!("the second read: {why}");
        }
        let (today, mean) = merge.resolved(plan);
        let BandMerge {
            sizes,
            planes,
            lo,
            hi,
            gain,
            relative,
            ..
        } = merge;
        let kept = relative.expect("the rule keeps its slots");
        let rule = kept.on;
        let mut greatest = kept.into_greatest();
        let most_at_1 = match rule.finest {
            1 => std::mem::take(&mut greatest[0]),
            _ => Vec::new(),
        };
        let times = noise.seen.par_iter().map(|e| [e[1], e[3]]).collect();
        let noise = noise.noise;
        let zeros = |k: usize| vec![0.0f32; sizes[k].pixels()];
        let mut read = Self {
            n,
            cfg,
            gain,
            contrast: rule.contrast,
            rule,
            today,
            mean,
            lo,
            hi,
            chosen: plan.blends[..FINE].to_vec(),
            most: KEYS
                .map(|k| std::mem::take(&mut greatest[k - rule.finest]))
                .collect(),
            most_at_1,
            now: Vec::new(),
            now_above: Vec::new(),
            noise,
            times,
            out: vec![f32::NEG_INFINITY; sizes[0].pixels()],
            by_clamp: vec![0; sizes[0].pixels()],
            sums: {
                let of = |k: usize| sizes[k].pixels();
                if wide {
                    Sums::Wide((0..FINE).map(|k| Level::new(of(k), planes)).collect())
                } else {
                    Sums::Narrow((0..FINE).map(|k| Level::new(of(k), planes)).collect())
                }
            },
            best: (0..FINE).map(zeros).collect(),
            ws: FrameWorkspace::new(&sizes, planes),
            scratch: Scratch {
                two: vec![0.0; sizes[0].pixels() + sizes[0].width],
            },
            weight: (0..FINE).map(|k| vec![0.0; sizes[k].pixels()]).collect(),
            factor: (0..FINE).map(zeros).collect(),
            sizes,
        };
        read.see_today();
        read
    }

    /// Bytes held between the reads and during the second, without the scratch
    /// of one plane: what a picture of this size costs.
    #[must_use]
    pub fn held_bytes(&self) -> usize {
        let of = |v: &[Vec<f32>]| v.iter().map(Vec::len).sum::<usize>();
        let pyramids = |v: &[Pyramid]| v.iter().map(Pyramid::floats).sum::<usize>();
        let chosen: usize = self.chosen.iter().flatten().map(Vec::len).sum();
        let floats = pyramids(&self.today)
            + pyramids(&self.mean)
            + of(&self.lo)
            + of(&self.hi)
            + of(&self.most)
            + self.most_at_1.len()
            + of(&self.now)
            + of(&self.now_above)
            + of(&self.best)
            + 2 * self.times.len()
            + self.out.len()
            + chosen;
        let sums: usize = match &self.sums {
            Sums::Narrow(s) => s.iter().map(Level::bytes).sum(),
            Sums::Wide(s) => s.iter().map(Level::bytes).sum(),
        };
        4 * floats + self.by_clamp.len() + sums
    }

    /// Today's own picture: how far its sum lies out of range, and its green.
    fn see_today(&mut self) {
        let mut out = std::mem::take(&mut self.out);
        let green = SITE_LIFT_SLOTS[1];
        let mut now = Vec::new();
        self.picture(None, &SITE_LIFT_SLOTS, |read, slots, mut sites| {
            read.widen(&mut out, slots, &sites);
            if slots == green {
                read.note_far_under(4, &sites);
                read.clamp(slots, &mut sites);
                now = mean_of(sites.each_ref().map(Vec::as_slice));
            }
        });
        self.out = out;
        self.note_green(now);
    }

    /// Today's green, clamped, by size and brought to the levels that excuse.
    fn note_green(&mut self, now: Vec<f32>) {
        self.now = self.by_size(now);
        self.now[0] = Vec::new();
        self.now_above = (0..self.n.excused)
            .map(|k| {
                let above: Vec<f32> = self.now[k + 1].iter().map(|v| v.max(0.0)).collect();
                self.brought(&above, k + 1, k)
            })
            .collect();
    }

    /// A plane's Gaussian levels, 0 to [`LAST_LIGHT`].
    fn by_size(&mut self, a: Vec<f32>) -> Vec<Vec<f32>> {
        let mut all = vec![a];
        for k in 0..LAST_LIGHT {
            let mut next = vec![0.0; self.sizes[k + 1].pixels()];
            reduce(&all[k], self.sizes[k], &mut next, &mut self.scratch.two);
            all.push(next);
        }
        all
    }

    /// `a` at level `from`, brought to the finer level `to`.
    fn brought(&mut self, a: &[f32], from: usize, to: usize) -> Vec<f32> {
        let mut a = a.to_vec();
        for k in (to..from).rev() {
            let mut finer = vec![0.0; self.sizes[k].pixels()];
            let (here, there) = (self.sizes[k + 1], self.sizes[k]);
            expand(&a, here, &mut finer, there, &mut self.scratch.two);
            a = finer;
        }
        a
    }

    /// One plane of the second read.
    pub fn add(&mut self, plane: PlaneIn) {
        self.look(plane);
        self.take();
    }

    /// The placebo: a plane with its own weight and detail, let in by the
    /// evidence and the light of `other`. It must not mend anything.
    pub fn add_judged_by(&mut self, plane: PlaneIn, other: PlaneIn) {
        self.look(other);
        let factor = std::mem::take(&mut self.factor);
        self.factor = factor.clone();
        self.look(plane);
        self.factor = factor;
        self.take();
    }

    /// The plane's weight in today's merge, by the first read's own functions,
    /// and its factor.
    fn look(&mut self, plane: PlaneIn) {
        let nb = self.sizes.len() - 1;
        let ws = &mut self.ws;
        ws.next_frame();
        {
            let FrameWorkspace {
                ws: ws_luma,
                ws_var,
                luma,
                var,
                chain,
                ..
            } = ws;
            let on = Some(self.rule);
            rayon::join(
                || luma.build_shown(plane.luma, ws_luma, |levels| chain.keep_light(levels, on)),
                || var.build_gaussian(plane.variance, ws_var),
            );
        }
        ws.plane.ensure(plane.planes, Lift::On);
        let mut keyed: Vec<Vec<f32>> = Vec::with_capacity(KEYS.count());
        for k in 0..=*KEYS.end() {
            let size = self.sizes[k];
            let px = size.pixels();
            let lv = ws.luma.level(k);
            let variance = ws.var.level(k);
            let sq = &mut ws.sq[..px];
            band_energy(lv, size, sq, &mut ws.smooth_scratch);
            if energy_leave_one_out() {
                leave_own_tap_out(lv, sq);
            }
            if k > 0 {
                let above = self.sizes[k - 1];
                reduce(
                    &ws.ev[..above.pixels()],
                    above,
                    &mut ws.ev_next[..px],
                    &mut ws.smooth_scratch,
                );
            }
            if k == 1 {
                let (sizes, scratch) = (&self.sizes, &mut ws.smooth_scratch);
                ws.chain
                    .start(&ws.ev_next[..px], self.rule.finest, sizes, scratch);
            }
            fused_pooled_level(
                FusedLevel {
                    first: k == 0,
                    beta: BandMerge::beta_for(&self.gain, plane.beta, k),
                    gate: self.cfg.gate,
                    p: self.cfg.exponent_at(k, nb),
                    r_floor: significance_floor(self.cfg.gate) * self.cfg.significance_scale,
                    ratio: self.cfg.pooled_evidence_ratio,
                    levels: pooled_levels(self.cfg.pooled_evidence_ratio, k),
                    admission: self.cfg.admission,
                    reference: SNR_REF,
                },
                sq,
                variance,
                None,
                lv,
                &ws.ev_next[..px],
                &mut ws.ev[..px],
                &mut ws.weight[..px],
                None,
            );
            let weight = &ws.weight[..px];
            if k < self.rule.finest {
                let out = self.weight[k].par_iter_mut().zip(weight);
                out.for_each(|(o, w)| *o = f64::from(*w));
                continue;
            }
            let own = relative_evidence::Own {
                light: ws.chain.light(k),
                variance,
                beta: BandMerge::beta_for(&self.gain, plane.beta, 0),
                unit_min: noise_unit_min(),
            };
            let evidence = ws.chain.at(size);
            let most = match k.checked_sub(*KEYS.start()) {
                Some(i) => &self.most[i],
                None => &self.most_at_1,
            };
            let mut held = vec![0.0f32; px];
            put(&mut held, |j| own.held_against(self.contrast, evidence, j));
            if k < FINE {
                let (rule, gate) = (self.rule.rule, self.cfg.gate);
                self.weight[k]
                    .par_iter_mut()
                    .enumerate()
                    .with_min_len(1 << 10)
                    .for_each(|(j, o)| {
                        let share = rule
                            .gains(most[j], gate)
                            .map_or(1.0, |gains| kept_share(&gains, most[j], held[j]));
                        *o = f64::from(weight[j]) * f64::from(share);
                    });
            }
            if KEYS.contains(&k) {
                held.par_iter_mut()
                    .zip(most)
                    .for_each(|(held, most)| *held /= most);
                keyed.push(held);
            }
            if k < *KEYS.end() {
                ws.chain.step(k, &self.sizes, &mut ws.smooth_scratch);
            }
        }
        self.judge(plane.planes, &keyed);
    }

    /// The factor of a plane whose held evidence over the greatest is `keyed`, by
    /// level from the first of [`KEYS`] on (the page, section 3, steps 1 and 2).
    fn judge(&mut self, planes: &[&[f32]], keyed: &[Vec<f32>]) {
        let own = self.by_size(mean_of(SITE_LIFT_SLOTS[1].map(|s| planes[s])));
        let n = self.n.clone();
        let light = |v: f32| v.max(0.0) + n.pedestal;
        // At each size how badly the plane's light fits the picture.
        let misfit: Vec<Vec<f32>> = (0..=LAST_LIGHT)
            .map(|k| {
                let mut d = vec![0.0; if k == 0 { 0 } else { own[k].len() }];
                put(&mut d, |j| {
                    let a = pm::ln(light(own[k][j]) / light(self.now[k][j]));
                    let over = (a - n.allowance).max(0.0) / n.width;
                    over * over
                });
                d
            })
            .collect();
        for k in 0..FINE {
            let mut factor = std::mem::take(&mut self.factor[k]);
            factor.fill(1.0);
            for &(level, share) in n.keys[k] {
                let key = self.brought(&keyed[level - KEYS.start()], level, k);
                factor.par_iter_mut().zip(&key).for_each(|(f, key)| {
                    let mut x = (key.max(0.0) / share).min(1.0);
                    for _ in 0..n.key_squarings {
                        x *= x;
                    }
                    *f *= x;
                });
            }
            let mut fit = vec![0.0f32; factor.len()];
            for (level, misfit) in misfit.iter().enumerate().skip(k + 1).take(LIGHTS) {
                let d = self.brought(misfit, level, k);
                fit.par_iter_mut()
                    .zip(&d)
                    .for_each(|(fit, d)| *fit += d.max(0.0));
            }
            if let Some(above) = self.now_above.get(k) {
                fit.par_iter_mut()
                    .zip(own[k].par_iter().zip(above))
                    .for_each(|(fit, (own, above))| {
                        if *fit > 0.0 {
                            let darker = -pm::ln(light(*own) / (above + n.pedestal));
                            *fit *= 1.0 - (darker / n.excuse).clamp(0.0, 1.0);
                        }
                    });
            }
            factor
                .par_iter_mut()
                .zip(&fit)
                .for_each(|(f, fit)| *f *= pm::exp(-fit.min(60.0)));
            self.factor[k] = factor;
        }
    }

    /// The plane that was looked at, into the sums.
    fn take(&mut self) {
        let pyramids = &self.ws.plane.pyramids;
        for k in 0..FINE {
            let (weight, factor) = (&self.weight[k], &self.factor[k]);
            // A plane that adds nothing cannot vouch for a place.
            self.best[k]
                .par_iter_mut()
                .zip(factor.par_iter().zip(weight))
                .filter(|(_, (_, weight))| **weight > 0.0)
                .for_each(|(best, (f, _))| *best = best.max(*f));
            let v = |j: usize| weight[j] * f64::from(factor[j]);
            let bands: Vec<&[f32]> = pyramids.iter().map(|p| p.level(k)).collect();
            match &mut self.sums {
                Sums::Narrow(s) => s[k].add(v, &bands),
                Sums::Wide(s) => s[k].add(v, &bands),
            }
        }
    }

    /// Channel `c` of level `k` as the second read has it (step 3).
    fn made(&self, k: usize, c: usize) -> Vec<f32> {
        let (today, mean) = (self.today[c].level(k), self.mean[c].level(k));
        let (best, chosen) = (&self.best[k], self.chosen[k].as_deref());
        let mut out = vec![0.0; today.len()];
        put(&mut out, |j| {
            let stays = self.n.todays_share(best[j]);
            if stays >= 1.0 {
                return today[j];
            }
            let taken = match &self.sums {
                Sums::Narrow(s) => s[k].mean(c, j),
                Sums::Wide(s) => s[k].mean(c, j),
            };
            let made = match (taken, chosen) {
                (None, _) => mean[j],
                (Some(v), Some(b)) if b[j] < 1.0 => mean[j] + b[j] * (v - mean[j]),
                (Some(v), _) => v,
            };
            if stays > 0.0 {
                stays * today[j] + (1.0 - stays) * made
            } else {
                made
            }
        });
        out
    }

    /// The sum of all sizes before the clamp, colour by colour: `each` gets the
    /// colour's slots and its four sites, for the colours `of`. With `mask` (one level for each fine
    /// size) the mix of step 6, without it today's levels as they are.
    fn picture(
        &mut self,
        mask: Option<&[Vec<f32>]>,
        of: &[[usize; 4]],
        mut each: impl FnMut(&mut Self, [usize; 4], [Vec<f32>; 4]),
    ) {
        let mut ws = Workspace::new(&self.sizes);
        let size = self.sizes[0];
        for &slots in of {
            let mut sites = slots.map(|c| {
                let mut levels = self.today[c].clone();
                if let Some(mask) = mask {
                    for (k, mask) in mask.iter().enumerate() {
                        let made = self.made(k, c);
                        let level = levels.level_mut(k).par_iter_mut();
                        level
                            .zip(&made)
                            .zip(mask)
                            .for_each(|((l, made), m)| *l = (1.0 - m) * *l + m * made);
                    }
                    if is_difference(c) {
                        let mean = &self.mean[c];
                        let level = levels.level_mut(0);
                        let n = &self.n;
                        n.fine_differences(level, mean.level(0), size, &mut self.scratch);
                        for k in 1..self.sizes.len() {
                            par_copy(levels.level_mut(k), mean.level(k));
                        }
                    }
                }
                levels.collapse(&mut ws)
            });
            site_lift_inverse_with(
                sites.each_mut().map(Vec::as_mut_slice),
                size.width,
                size.height,
                true,
            );
            each(self, slots, sites);
        }
    }

    fn clamp(&self, slots: [usize; 4], sites: &mut [Vec<f32>; 4]) {
        for (c, site) in slots.into_iter().zip(sites) {
            site.par_iter_mut()
                .zip(self.lo[c].par_iter().zip(&self.hi[c]))
                .for_each(|(v, (lo, hi))| *v = v.clamp(*lo, *hi));
        }
    }

    /// Mark the greens the clamp is about to write, in the four bits from `first` on.
    fn note_far_under(&mut self, first: u8, sites: &[Vec<f32>; 4]) {
        for (s, (c, site)) in SITE_LIFT_SLOTS[1].into_iter().zip(sites).enumerate() {
            let planes = site.par_iter().zip(&self.lo[c]).zip(&self.times);
            self.by_clamp
                .par_iter_mut()
                .zip(planes)
                .for_each(|(bits, ((v, lo), times))| {
                    let spread = (self.noise.at(1, *lo) * times[0]).sqrt();
                    let far = *lo > LIT && *v < lo - FAR_UNDER * spread;
                    *bits |= u8::from(far) << (first + s as u8);
                });
        }
    }

    /// Raise `out` to how far one colour's sites lie out of the planes' range,
    /// in spreads of the noise at its darkest and its brightest plane (step 4).
    fn widen(&self, out: &mut [f32], slots: [usize; 4], sites: &[Vec<f32>; 4]) {
        let colour = SITE_LIFT_SLOTS.iter().position(|s| *s == slots);
        let colour = colour.expect("the slots of one colour");
        for (c, site) in slots.into_iter().zip(sites) {
            out.par_iter_mut()
                .zip(site)
                .zip(self.lo[c].par_iter().zip(&self.hi[c]))
                .zip(&self.times)
                .for_each(|(((out, v), (lo, hi)), times)| {
                    let spread = |v: f32, times: f32| (self.noise.at(colour, v) * times).sqrt();
                    let under = (lo - v) / spread(*lo, times[0]);
                    *out = out.max(under.max((v - hi) / spread(*hi, times[1])));
                });
        }
    }

    /// What share of the darkest and brightest planes has the model's own noise, to
    /// one part in a hundred, and the least that any has over it. A model of
    /// another camera or gain shows here.
    #[must_use]
    pub fn plain(&self) -> (f64, f32) {
        let all = || self.times.par_iter().flatten();
        let plain = all().filter(|t| (**t - 1.0).abs() < 0.01).count();
        let least = all().copied().reduce(|| f32::INFINITY, f32::min);
        (plain as f64 / (2 * self.times.len()) as f64, least)
    }

    /// Every bit it summed, for a test: by fine level the sums, the weights' sum, their
    /// powers of two and the best factors, then the noise at the darkest and the
    /// brightest plane. Empty in 64 bits.
    #[doc(hidden)]
    #[must_use]
    pub fn summed(&self) -> Vec<Vec<u32>> {
        let bits = |v: &[f32]| v.iter().map(|x| x.to_bits()).collect::<Vec<u32>>();
        let Sums::Narrow(levels) = &self.sums else {
            return Vec::new();
        };
        let mut all = Vec::new();
        for (level, best) in levels.iter().zip(&self.best) {
            all.extend(level.num.iter().map(|v| bits(v)));
            all.push(bits(&level.den));
            all.push(level.top.iter().map(|e| e.cast_unsigned()).collect());
            all.push(bits(best));
        }
        all.push(self.times.iter().flatten().map(|x| x.to_bits()).collect());
        all
    }

    /// By fine level, how far the levels made here lie from today's at most, in
    /// DN: next to nothing under [`PitMode::Neutral`].
    #[must_use]
    pub fn from_today(&self) -> [f32; FINE] {
        std::array::from_fn(|k| {
            let off = |c: usize| {
                let (made, today) = (self.made(k, c), self.today[c].level(k));
                let pairs = made.par_iter().zip(today);
                pairs.map(|(a, b)| (a - b).abs()).reduce(|| 0.0, f32::max)
            };
            (0..SITE_LIFT_PLANES).map(off).fold(0.0, f32::max)
        })
    }

    /// The picture (the page, sections 4 to 6).
    #[must_use]
    pub fn finish(mut self) -> Mended {
        let n = self.n.clone();
        let size = self.sizes[0];
        // 1. Where today's sum lies out of the planes' range, and round it.
        let mut m = vec![0.0; size.pixels()];
        put(&mut m, |j| ramp(self.out[j], n.range));
        greatest_round(&mut m, size, n.grow);
        smooth5(&mut m, size, &mut self.scratch.two);
        smooth5(&mut m, size, &mut self.scratch.two);
        // 2. And some plane has evidence.
        let (first, full) = n.evidence;
        let most = &self.most[0];
        let mut some = vec![0.0; most.len()];
        put(&mut some, |j| {
            (pm::ln(most[j] / first) / pm::ln(full / first)).clamp(0.0, 1.0)
        });
        let some = self.brought(&some, *KEYS.start(), 0);
        m.par_iter_mut()
            .zip(&some)
            .for_each(|(m, some)| *m *= some.max(0.0));
        // 3. Today stays where the form's sum comes no nearer to the range.
        let mut out = vec![f32::NEG_INFINITY; m.len()];
        let levels = self.mask_levels(&m);
        self.picture(Some(&levels), &SITE_LIFT_SLOTS, |read, slots, sites| {
            read.widen(&mut out, slots, &sites);
        });
        let mut stays = vec![0.0; m.len()];
        put(&mut stays, |j| {
            let before = self.out[j].max(n.no_nearer_range.0);
            ramp(out[j] / before, n.no_nearer) * ramp(out[j], n.no_nearer_range)
        });
        smooth5(&mut stays, size, &mut self.scratch.two);
        m.par_iter_mut()
            .zip(&stays)
            .for_each(|(m, stays)| *m *= 1.0 - stays);
        let levels = self.mask_levels(&m);
        let mut light = vec![Vec::new(); SITE_LIFT_PLANES];
        self.picture(Some(&levels), &SITE_LIFT_SLOTS, |read, slots, mut sites| {
            if slots == SITE_LIFT_SLOTS[1] {
                read.note_far_under(0, &sites);
            }
            read.clamp(slots, &mut sites);
            for (c, site) in slots.into_iter().zip(sites) {
                light[c] = site;
            }
        });
        Mended {
            light,
            mask: m,
            by_clamp: self.by_clamp,
        }
    }

    /// The mask at each fine size.
    fn mask_levels(&mut self, m: &[f32]) -> Vec<Vec<f32>> {
        let mut all = self.by_size(m.to_vec());
        all.truncate(FINE);
        all
    }
}

/// The mean of a colour's four sites, as the lift takes it.
fn mean_of([a, b, c, d]: [&[f32]; 4]) -> Vec<f32> {
    let mut out = vec![0.0; a.len()];
    put(&mut out, |i| site_haar(a[i], b[i], c[i], d[i])[0]);
    out
}

/// The greatest value within `r` samples each way; beyond the edge nothing counts.
fn greatest_round(a: &mut [f32], size: LevelSize, r: usize) {
    let (w, h) = (size.width, size.height);
    let mut across = vec![0.0f32; a.len()];
    put(&mut across, |i| {
        let (x, row) = (i % w, i - i % w);
        let part = &a[row + x.saturating_sub(r)..=row + (x + r).min(w - 1)];
        part.iter().copied().fold(f32::NEG_INFINITY, f32::max)
    });
    put(a, |i| {
        let (x, y) = (i % w, i / w);
        (y.saturating_sub(r)..=(y + r).min(h - 1))
            .map(|y| across[y * w + x])
            .fold(f32::NEG_INFINITY, f32::max)
    });
}

impl BandMerge {
    /// The merged levels as [`Self::finish_with_report`] resolves them before it
    /// collapses them, and the plain mean of all planes, by channel; for the
    /// configurations [`PitRead::refusal`] lets through.
    fn resolved(&self, plan: &FinishPlan) -> (Vec<Pyramid>, Vec<Pyramid>) {
        let empty = || Pyramid::zeros(&self.sizes);
        let mut today: Vec<Pyramid> = (0..self.planes).map(|_| empty()).collect();
        let mut mean = today.clone();
        for k in 0..self.sizes.len() {
            let weighed = self.relative_level(k);
            let blend = plan.blends[k].as_deref();
            for c in 0..self.planes {
                let i = k * self.planes + c;
                let (num, den, usum) = (&self.num[i], &self.den[k], &self.usum[i]);
                let mean = mean[c].level_mut(k);
                put(mean, |j| usum[j] * plan.inv_n);
                put(today[c].level_mut(k), |j| {
                    let (num, den) = match &weighed {
                        Some(v) => (v[j * (1 + self.planes) + 1 + c], v[j * (1 + self.planes)]),
                        None => (num[j], den[j]),
                    };
                    if den <= 0.0 {
                        return mean[j];
                    }
                    let taken = resolve_soft_numerator(num, den);
                    match blend {
                        Some(b) if b[j] < 1.0 => mean[j] + b[j] * (taken - mean[j]),
                        _ => taken,
                    }
                });
            }
        }
        (today, mean)
    }
}

#[cfg(test)]
#[path = "pyramid-pit-floors-tests.rs"]
mod tests;

//! `STREHL_PYRAMID_ONE_EXPOSURE=on` (lane qf-joinblack, round 2): a plane's detail
//! is held against the noise of ONE exposure at that light, the long one's.
//!
//! Where a plane holds light from a shorter exposure its true noise is many times
//! larger (40 times in a core, for an exposure 80 times shorter). The fold takes a
//! plane by its detail over its own noise. So in a glint's core the sharp plane,
//! which is clipped there and filled from the shorter exposure, loses against a
//! blurred plane that is not clipped and so has the long exposure's small noise:
//! the core comes out dim. With the rule every plane is held against the same
//! noise, and what the shorter exposure adds is first taken off the detail,
//! [`TIMES`] over: bright light without detail is still averaged and not chosen.
//!
//! Only the noise that the fold weighs with is changed, never a sample. Off,
//! nothing is allocated or computed and every byte is what it was. An experiment,
//! never a default.
//!
//! `bounded` (round 4) adds two things, both where the rule went wrong.
//! [`ROOM`]: under the rule the evidence of a filled plane grows past the weights'
//! ceiling ([`WEIGHT_LN_MAX`]), where planes tie and are averaged, blurred ones
//! too: a veil in a dark gap. And a bound: in filled light a size adds to a
//! plane's evidence at most as much as its finer sizes already give, never less
//! than with the plane's true noise. A blurred plane shows much at a middle size
//! and little at the finer ones. `room` is the first of the two alone, without the
//! rule.

use super::*;

/// See the module; `on`, `bounded` or `room`, or `off` as without it.
pub const ONE_EXPOSURE_ENV: &str = "STREHL_PYRAMID_ONE_EXPOSURE";

/// How often a shorter exposure's extra noise power is taken off a plane's detail.
/// On a flat made glint the fold keeps 0.83 of one plane's noise at 0 times, 1.42
/// at 2, 0.11 at 4 and 0.075 at 6, as without the rule (0.076).
pub(super) const TIMES: f32 = 6.0;
/// How much higher the reference is that the weights are measured from, at the
/// sizes from [`ROOM_FROM`] on: planes tie at an evidence of 1.3e8 and not of 5.6e6
/// where the exponent is 8. The most seen there at the traced places of three real
/// stacks is 2.7e7. Planes
/// tie at the other end below 5.4 times their noise, and not below 2.1.
pub(super) const ROOM: f32 = 24.0;
/// The first size with [`ROOM`]: the two finest ones came to no more than half of the
/// ceiling.
pub(super) const ROOM_FROM: usize = 2;
/// A noise this much over the plane's own is a shorter exposure's, not rounding.
const OVER: f32 = 1.02;
/// A noise this many times the model's or more is never a plane's own: a plane
/// rebuilt from shots that moved has about twice the model's at most, and an
/// exposure `k` times shorter has `k` times it or more.
const NOT_OWN: f32 = 3.0;

/// Bits of a noise over the model's that [`rounded`] drops: it keeps six behind the
/// leading one.
const KEPT: u32 = f32::MANTISSA_DIGITS - 1 - 6;

fn rounded(over: f32) -> f32 {
    f32::from_bits((over.to_bits() + (1 << (KEPT - 1))) & !((1 << KEPT) - 1))
}

/// What [`ONE_EXPOSURE_ENV`] asks for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Form {
    /// The rule of rounds 2 and 3.
    On,
    /// The rule with its bound and [`ROOM`].
    Bounded,
    /// [`ROOM`] alone: every plane keeps its own noise.
    Room,
}

/// The rule and the long exposure's injected noise model for the luma: its power
/// at no light, and a DN of light.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct OneExposure {
    pub dark: f32,
    pub gain: f32,
    pub form: Form,
}

impl OneExposure {
    /// With the camera's noise by colour ([`SiteNoise`]): the luma is a mean of
    /// two green sites.
    #[must_use]
    pub fn of(noise: &SiteNoise) -> Self {
        let [dark, gain] = noise.0[1];
        Self {
            dark: 0.5 * dark,
            gain: 0.5 * gain,
            form: Form::On,
        }
    }

    #[must_use]
    pub fn with(self, form: Form) -> Self {
        Self { form, ..self }
    }

    /// Whether planes are held against the long exposure's noise at all.
    #[must_use]
    pub fn rules(&self) -> bool {
        self.form != Form::Room
    }

    /// Whether filled light is bounded by what the finer sizes show.
    #[must_use]
    pub fn bounded(&self) -> bool {
        self.form == Form::Bounded
    }

    /// The reference of size `k`'s weights over [`SNR_REF`].
    pub(super) fn room(&self, k: usize) -> f32 {
        if self.form != Form::On && k >= ROOM_FROM {
            ROOM
        } else {
            1.0
        }
    }

    /// For a plane whose own noise is `over` times the model's: one rebuilt from
    /// shots that moved. That noise is the plane's and stays with it. Rounded to a
    /// hundredth or so, so that a fold that is told `over` and one that measures it
    /// ([`Self::of_plane`]) weigh alike.
    #[must_use]
    pub fn times_over(&self, over: f32) -> Self {
        let over = rounded(over);
        if !(over.is_finite() && over > 0.0) {
            return *self;
        }
        Self {
            dark: over * self.dark,
            gain: over * self.gain,
            form: self.form,
        }
    }

    /// For a plane given by its luma and its noise: a shorter exposure fills parts
    /// of it, so what most of the rest has over the model is the plane's own, and the
    /// model's where there is no rest. The filled part does not count, or a blown
    /// ground over half of a plane would put the rule out. Not the least of the
    /// rest: a blend of two exposures has less noise than either.
    #[must_use]
    pub fn of_plane(&self, luma: impl Fn(usize) -> f32 + Sync, variance: &[f32]) -> Self {
        const PIECE: usize = 1 << 16;
        let counts = variance
            .par_chunks(PIECE)
            .enumerate()
            .fold(
                || vec![0u32; 1 << (32 - KEPT)],
                |mut n, (j, piece)| {
                    for (i, v) in piece.iter().enumerate() {
                        let over = v / self.own(luma(j * PIECE + i));
                        if over < NOT_OWN {
                            n[(rounded(over).to_bits() >> KEPT) as usize] += 1;
                        }
                    }
                    n
                },
            )
            .reduce(
                || vec![0u32; 1 << (32 - KEPT)],
                |mut a, b| {
                    a.iter_mut().zip(b).for_each(|(a, b)| *a += b);
                    a
                },
            );
        // The most frequent, and of two the smaller.
        let most = (0..counts.len()).fold(0, |a, b| if counts[b] > counts[a] { b } else { a });
        self.times_over(f32::from_bits((most as u32) << KEPT))
    }

    #[inline]
    pub(super) fn own(&self, luma: f32) -> f32 {
        self.dark + self.gain * luma.max(0.0)
    }

    /// The numbers of a device's `one_exposure`: dark, gain, over.
    #[must_use]
    pub fn numbers(&self) -> [f32; 3] {
        [self.dark, self.gain, OVER]
    }

    /// How often the extra noise is taken off the detail.
    #[must_use]
    pub fn times(&self) -> f32 {
        TIMES
    }

    /// Of one sample's luma and noise: the long exposure's part, and the rest.
    #[inline]
    fn part(&self, luma: f32, variance: f32) -> (f32, f32) {
        let own = self.own(luma);
        if variance > OVER * own {
            let more = variance - own;
            (variance - more, more)
        } else {
            (variance, 0.0)
        }
    }
}

/// What [`ONE_EXPOSURE_ENV`] asks for. Panics on a value it refuses, which the
/// program has reported before ([`check_environment`]).
#[must_use]
pub fn one_exposure_default() -> Option<Form> {
    static CACHED: std::sync::OnceLock<Option<Form>> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        one_exposure_from(std::env::var(ONE_EXPOSURE_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

pub(super) fn one_exposure_from(
    var: Result<String, std::env::VarError>,
) -> Result<Option<Form>, String> {
    match var.as_deref().map(str::trim) {
        Err(std::env::VarError::NotPresent) | Ok("off") => Ok(None),
        Ok("on") => Ok(Some(Form::On)),
        Ok("bounded") => Ok(Some(Form::Bounded)),
        Ok("room") => Ok(Some(Form::Room)),
        _ => Err(format!(
            "{ONE_EXPOSURE_ENV}={:?} is not on, bounded, room or off",
            var.as_deref().unwrap_or("(not Unicode)")
        )),
    }
}

impl BandMerge {
    /// Why a merge of this configuration cannot fold with the rule, or `None`.
    #[must_use]
    pub fn one_exposure_refusal(cfg: MergeConfig) -> Option<&'static str> {
        Self::config_refusal(cfg)
    }
}

/// The two parts of a frame's noise, the second as a pyramid. Empty until a
/// merge folds with the rule.
#[derive(Debug, Clone, Default)]
pub(super) struct Parts {
    long: Vec<f32>,
    more: Vec<f32>,
    pyramid: Option<Pyramid>,
    /// This frame holds a shorter exposure.
    on: bool,
}

impl Parts {
    /// Split `variance` and bring the second part down; returns the first.
    pub(super) fn split<'a>(
        &'a mut self,
        rule: OneExposure,
        luma: &[f32],
        variance: &[f32],
        sizes: &[LevelSize],
        ws: &mut Workspace,
    ) -> &'a [f32] {
        let rule = rule.of_plane(|i| luma[i], variance);
        self.long.resize(variance.len(), 0.0);
        self.more.resize(variance.len(), 0.0);
        self.on = self
            .long
            .par_iter_mut()
            .zip(self.more.par_iter_mut())
            .zip(luma.par_iter().zip(variance))
            .map(|((long, more), (l, v))| {
                (*long, *more) = rule.part(*l, *v);
                *more > 0.0
            })
            .reduce(|| false, |a, b| a | b);
        if self.on {
            self.pyramid
                .get_or_insert_with(|| Pyramid::zeros(sizes))
                .build_gaussian(&self.more, ws);
        }
        &self.long
    }

    /// Level `k` of the second part, `None` for a frame without one.
    pub(super) fn level(&self, k: usize) -> Option<&[f32]> {
        self.pyramid
            .as_ref()
            .filter(|_| self.on)
            .map(|p| p.level(k))
    }

    /// No rule: whatever an earlier merge left here does not count.
    pub(super) fn clear(&mut self) {
        self.on = false;
    }
}

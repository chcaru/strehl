//! Arm A8 of the frontier plan's F2 (`docs/proposals/2026-12-image-quality-frontier/fold.md`,
//! F2 item 13): the present election law with a lower exponent on the lifted
//! site planes only.
//!
//! A twelve-plane merge with the site lift folds each colour as `LL` and three
//! details `LH, HL, HH` (the lifted planes), which hold what lies above about
//! 0.25 cycles/px of the full-resolution picture. Every slot shares one weight
//! per level, read from the green luma at the power of the level's exponent
//! (8 on the finest levels). This arm folds the lifted slots of the finest
//! `levels` pyramid levels a second time, with the same pooled evidence,
//! floor and admission but the exponent `p`, into accumulators of their own,
//! and at the finish puts that estimate in place of the election's on those
//! slots and levels, scaled by a level gain (the projection of the
//! election's level on the estimate's, held to 0.7..1.5). `LL`, the coarser
//! levels, the base, the ensemble gate and the hull are unchanged.
//!
//! The election's own sums are kept as they are, so the gain can be measured
//! and so the arm with `p = 8` and the gain off reproduces the election's
//! bytes (the wiring control). Unset, nothing here is allocated or run.
//! There is no device implementation: a merge with the arm refuses the GPU
//! fold ([`super::BandMerge::external_fold_refusal`]).

use rayon::prelude::*;

use super::{
    LevelSize, Pyramid, SITE_LIFT_SLOTS, SOFT_NUMERATOR_SCALE, band_floor, noise_unit_min,
    resolve_soft_numerator, select_weight,
};

/// The exponent on the lifted planes' fine levels: unset or `off` is off,
/// otherwise a number in `(0, 8]`.
pub const LIFTED_EXPONENT_ENV: &str = "STREHL_FUSION_LIFTED_EXPONENT";
/// How many of the finest pyramid levels the arm acts on: `1`, `2`
/// (default) or `3`.
pub const LIFTED_LEVELS_ENV: &str = "STREHL_FUSION_LIFTED_LEVELS";
/// The level gain: `level` (default) or `off`.
pub const LIFTED_GAIN_ENV: &str = "STREHL_FUSION_LIFTED_GAIN";

/// The lifted slots, colour by colour (red, green, blue), `LH, HL, HH` each.
pub const LIFTED_SLOTS: [usize; 9] = [
    SITE_LIFT_SLOTS[0][1],
    SITE_LIFT_SLOTS[0][2],
    SITE_LIFT_SLOTS[0][3],
    SITE_LIFT_SLOTS[1][1],
    SITE_LIFT_SLOTS[1][2],
    SITE_LIFT_SLOTS[1][3],
    SITE_LIFT_SLOTS[2][1],
    SITE_LIFT_SLOTS[2][2],
    SITE_LIFT_SLOTS[2][3],
];

/// The bounds of the level gain (fold.md F2 item 6).
pub const LIFTED_GAIN_RANGE: (f64, f64) = (0.7, 1.5);

/// The arm's settings.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct LiftedExponent {
    pub p: f32,
    pub levels: usize,
    pub gain: bool,
}

/// [`LIFTED_EXPONENT_ENV`] and its two companions, read once. Panics on a
/// value it cannot read, for the reason [`super::HULL_ENV`] gives.
#[must_use]
pub fn lifted_exponent_default() -> Option<LiftedExponent> {
    static CACHED: std::sync::OnceLock<Option<LiftedExponent>> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        let var = |name: &str| std::env::var(name).ok();
        lifted_exponent_from(
            var(LIFTED_EXPONENT_ENV).as_deref(),
            var(LIFTED_LEVELS_ENV).as_deref(),
            var(LIFTED_GAIN_ENV).as_deref(),
        )
        .unwrap_or_else(|e| panic!("{e}"))
    })
}

pub(super) fn lifted_exponent_from(
    p: Option<&str>,
    levels: Option<&str>,
    gain: Option<&str>,
) -> Result<Option<LiftedExponent>, String> {
    let p = match p.map(str::trim) {
        None | Some("" | "off") => return Ok(None),
        Some(raw) => match raw.parse::<f32>() {
            Ok(v) if v.is_finite() && v > 0.0 && v <= super::MAX_EXPONENT => v,
            _ => {
                return Err(format!(
                    "{LIFTED_EXPONENT_ENV}={raw:?} is not off nor a number in (0, {}]",
                    super::MAX_EXPONENT
                ));
            }
        },
    };
    let levels = match levels.map(str::trim) {
        None | Some("") => 2,
        Some("1") => 1,
        Some("2") => 2,
        Some("3") => 3,
        Some(other) => return Err(format!("{LIFTED_LEVELS_ENV}={other:?} is not 1, 2 or 3")),
    };
    let gain = match gain.map(str::trim) {
        None | Some("" | "level") => true,
        Some("off") => false,
        Some(other) => return Err(format!("{LIFTED_GAIN_ENV}={other:?} is not level or off")),
    };
    Ok(Some(LiftedExponent { p, levels, gain }))
}

/// The arm's accumulators: per level below `cfg.levels`, `sum(w L / scale)`
/// for each lifted slot (`[k * 9 + j]`) and `sum(w)`.
#[derive(Debug, Clone)]
pub(super) struct LiftedArm {
    pub cfg: LiftedExponent,
    num: Vec<Vec<f32>>,
    den: Vec<Vec<f32>>,
    /// This frame's weights at the level being folded (level-0 size).
    w: Vec<f32>,
}

/// What [`LiftedArm::weights`] needs of the level being folded.
pub(super) struct LiftedLevel {
    pub beta: f32,
    pub gate: f32,
    pub r_floor: f32,
    pub levels: f32,
}

impl LiftedArm {
    pub fn new(cfg: LiftedExponent, sizes: &[LevelSize]) -> Self {
        let levels = cfg.levels.min(sizes.len().saturating_sub(1));
        let cfg = LiftedExponent { levels, ..cfg };
        let num = (0..levels)
            .flat_map(|k| (0..LIFTED_SLOTS.len()).map(move |_| k))
            .map(|k| vec![0.0f32; sizes[k].pixels()])
            .collect();
        let den = (0..levels)
            .map(|k| vec![0.0f32; sizes[k].pixels()])
            .collect();
        Self {
            cfg,
            num,
            den,
            w: vec![0.0; sizes[0].pixels()],
        }
    }

    /// Whether the arm acts on level `k`.
    pub fn acts_on(&self, k: usize) -> bool {
        k < self.cfg.levels
    }

    /// The position of `slot` among [`LIFTED_SLOTS`].
    pub fn index(slot: usize) -> Option<usize> {
        LIFTED_SLOTS.iter().position(|&s| s == slot)
    }

    /// This frame's lifted weights at a level, from the pooled evidence `ev`
    /// that `fused_pooled_level` has just written: the same `eff`, floor and
    /// excess, with the arm's exponent. With `p` equal to the level's own it
    /// gives the election's weights bit for bit.
    pub fn weights(&mut self, s: &LiftedLevel, ev: &[f32], vv: &[f32]) {
        let px = ev.len();
        let unit_min = noise_unit_min();
        let p = self.cfg.p;
        self.w[..px]
            .par_iter_mut()
            .zip(ev.par_iter())
            .zip(vv[..px].par_iter())
            .for_each(|((w, ev), &v)| {
                let unit = (s.beta * v.max(0.0)).max(unit_min);
                let eff = unit * *ev / s.levels;
                let floor = band_floor(s.gate, s.beta, v);
                let excess = (eff - floor).max(0.0);
                *w = select_weight(excess, floor, p, s.r_floor);
            });
    }

    /// Fold level `k` of the lifted slots with the weights of [`Self::weights`].
    pub fn accumulate(&mut self, k: usize, pyramids: &[Pyramid]) {
        let px = self.den[k].len();
        let w = &self.w[..px];
        self.den[k]
            .par_iter_mut()
            .zip(w)
            .for_each(|(d, wv)| *d += wv);
        let first = k * LIFTED_SLOTS.len();
        self.num[first..first + LIFTED_SLOTS.len()]
            .par_iter_mut()
            .zip(LIFTED_SLOTS.par_iter())
            .for_each(|(num, &slot)| {
                let lv = pyramids[slot].level(k);
                num[..px]
                    .par_iter_mut()
                    .zip(w.par_iter())
                    .zip(lv.par_iter())
                    .for_each(|((num, w), lv)| *num += *w * (*lv / SOFT_NUMERATOR_SCALE));
            });
    }

    /// [`super::BandMerge::absorb`] for the arm's sums.
    pub fn absorb(&mut self, other: &LiftedArm) {
        assert_eq!(self.cfg, other.cfg, "cannot absorb a different lifted arm");
        let add = |dst: &mut [f32], src: &[f32]| {
            dst.par_iter_mut().zip(src).for_each(|(a, b)| *a += b);
        };
        for (d, s) in self.den.iter_mut().zip(&other.den) {
            add(d, s);
        }
        for (d, s) in self.num.iter_mut().zip(&other.num) {
            add(d, s);
        }
    }

    /// Replace the election's level `k` of lifted slot `slot` (`out`, already
    /// resolved) by the arm's estimate times the level gain. `den` is the
    /// election's normaliser, `usum` and `inv_n` its plain mean, `blend` the
    /// ensemble gate's blend and `subgate` the value where nothing was
    /// admitted. Returns the gain used and the coefficients it was fitted on.
    #[allow(clippy::too_many_arguments)]
    pub fn resolve(
        &self,
        k: usize,
        slot: usize,
        out: &mut [f32],
        den: &[f32],
        usum: &[f32],
        inv_n: f32,
        blend: Option<&[f32]>,
        subgate: &(dyn Fn(usize) -> f32 + Sync),
    ) -> (f64, usize) {
        let j = Self::index(slot).expect("a lifted slot");
        let lden = &self.den[k];
        let lnum = &self.num[k * LIFTED_SLOTS.len() + j];
        let sel: Vec<f32> = (0..out.len())
            .into_par_iter()
            .map(|i| {
                if lden[i] > 0.0 {
                    resolve_soft_numerator(lnum[i], lden[i])
                } else {
                    0.0
                }
            })
            .collect();
        let outright =
            |i: usize| den[i] > 0.0 && lden[i] > 0.0 && blend.is_none_or(|b| b[i] >= 1.0);
        let (xy, yy, n) = (0..out.len())
            .into_par_iter()
            .filter(|&i| outright(i))
            .map(|i| {
                (
                    f64::from(out[i]) * f64::from(sel[i]),
                    f64::from(sel[i]).powi(2),
                    1usize,
                )
            })
            .reduce(|| (0.0, 0.0, 0), |a, b| (a.0 + b.0, a.1 + b.1, a.2 + b.2));
        let gain = if self.cfg.gain && yy > 0.0 {
            (xy / yy).clamp(LIFTED_GAIN_RANGE.0, LIFTED_GAIN_RANGE.1)
        } else {
            1.0
        };
        let g = gain as f32;
        out.par_iter_mut().enumerate().for_each(|(i, o)| {
            *o = if lden[i] > 0.0 {
                let s = if self.cfg.gain { g * sel[i] } else { sel[i] };
                match blend {
                    Some(b) if b[i] < 1.0 => {
                        let mean = usum[i] * inv_n;
                        mean + b[i] * (s - mean)
                    }
                    _ => s,
                }
            } else {
                subgate(i)
            };
        });
        (gain, n)
    }
}

//! Optical restoration of the finished stack (`STREHL_OPTICAL_RESTORE`): on by
//! default for pixel-shift stacks with colour carry, off otherwise, `off` or
//! `on` to override (owner's call of 2026-11-16 on one subject; to be measured
//! on a second). Defaulted, a stack it cannot measure is written unrestored
//! with a warning; asked for, that is an error. The filter is
//! `strehl_core::optical_restore`'s; this module gathers what it measures and
//! applies it at the write.
//!
//! # Why
//!
//! On the A7CR scarab (2026-11-15) the prototype's restoration lifted the
//! blended stack's fine detail by 1.25-1.4x at modest noise, and depth-guided
//! fusion (`STREHL_FUSION=depth`) trades about a fifth of the finest detail for
//! half the noise: the blend of neighbouring planes softens what restoration
//! can put back, given a measurement of what it cost.
//!
//! # What is measured, and where
//!
//! * In-focus tiles of 256 px, from the depth measurement
//!   (`depth_guide`, run for this even when the fusion is off): half the
//!   tile's cells must show a confident focus peak, and two folded frames
//!   must lie at its focus plane (finest band, median).
//! * Those two frames' prepared planes on each tile ([`observe`]) -- the
//!   reference, two single frames at focus: kept as the fold passes when
//!   the depth pre-pass ran, or, when depth was measured during the fold
//!   (`STREHL_DEPTH_PASS=fused`, the default), prepared again after it over
//!   only the tiles' rows (`gather_restoration_references`).
//! * The fold keeps alternate folded frames in separate accumulators
//!   (`BandWorker::alt`, or the GPU fold's second accumulator); their sum is
//!   the full stack, and each half is finished on its own ([`stash_halves`]).
//! * At the write ([`restore`]): every tile developed to linear RGB exactly as
//!   the output is (normalisation, then Malvar or the carried colour), the
//!   halves' and the reference's spectra, the cutoff fitted on the reference,
//!   the blend transfer, the filter, applied in the square-root domain
//!   (`sqrt(v + 25 DN)`, as the prototype's arm `f5`: a highlight fifty times
//!   its surround cannot drive its surround below zero), and kept off within
//!   about ten photosites of a sample at the raw pin (plan D3).
//! * The target's strength (plan D2): the sharpest Gaussian target, 0.70 to
//!   0.35 px, whose restored noise power in 0.30-0.50 cycles/px stays within
//!   the Detail budget (`stack --detail`, [`DETAIL_ENV`]) times the
//!   unrestored, on green's measured noise.
//!
//! # Limits
//!
//! The depth measurement (during the fold by default, else an extra gather
//! of every frame), the reference tiles' frames gathered again, twice the
//! merge's accumulator memory, and two finished halves. `--demosaic` output
//! only. The model is diffraction, photosite aperture and the blend; any
//! other blur is left in.
use super::*;
use std::sync::Mutex;
use strehl_core::optical_restore as core;

#[path = "optical-cutoffs.rs"]
mod cutoffs;

#[path = "restore-gear-probe.rs"]
mod gear_probe;

#[path = "restore-gear.rs"]
mod gear_rules;

#[path = "restore-short.rs"]
mod short_rules;

#[path = "restore-steady.rs"]
mod steady;

pub(super) const ENV: &str = "STREHL_OPTICAL_RESTORE";
/// Target Gaussian sigma, output px (experiment control): when set, this
/// target is used as given and the Detail budget ([`DETAIL_ENV`]) is not
/// consulted.
pub(super) const SIGMA_ENV: &str = "STREHL_OPTICAL_RESTORE_SIGMA";
/// Plan D2's strength, published by `stack --detail`: `natural`, `safe`
/// (the default), `crisp`, or a noise budget `B` in 1.0-6.0.
pub(crate) const DETAIL_ENV: &str = "STREHL_DETAIL";

/// The owner's Detail control (plan D2): how far the restoration may lift
/// the finest bands' noise for crispness.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Detail {
    /// The shipped target, 0.70 px, never below the system (plan Q2): no
    /// budget.
    Natural,
    /// The sharpest target whose restored noise power in 0.30-0.50
    /// cycles/px is at most `B` times the unrestored.
    Budget { name: &'static str, budget: f64 },
}

/// Detail anchors, measured on the weevil (results note Q8, noise power at
/// 0.3-0.4 / 0.4-0.5 cycles/px against the unrestored half-stack): 0.50 px
/// cost 1.74 / 1.63, 0.40 px 2.67 / 3.27.
pub(crate) const SAFE_BUDGET: f64 = 1.7;
pub(crate) const CRISP_BUDGET: f64 = 3.3;

impl Detail {
    pub(crate) fn parse(v: &str) -> Result<Self> {
        Ok(match v.trim() {
            "natural" => Self::Natural,
            "" | "safe" => Self::Budget {
                name: "safe",
                budget: SAFE_BUDGET,
            },
            "crisp" => Self::Budget {
                name: "crisp",
                budget: CRISP_BUDGET,
            },
            other => {
                let b: f64 = other.parse().map_err(|_| {
                    anyhow::anyhow!(
                        "Detail {other:?} is not natural, safe, crisp or a budget number"
                    )
                })?;
                ensure!(
                    b.is_finite() && (1.0..=6.0).contains(&b),
                    "a Detail budget lies in 1.0-6.0 (times the unrestored noise power), not {b}"
                );
                Self::Budget {
                    name: "given",
                    budget: b,
                }
            }
        })
    }

    fn from_env() -> Result<Self> {
        match std::env::var(DETAIL_ENV) {
            Err(std::env::VarError::NotPresent) => Self::parse("safe"),
            Err(e) => Err(e).context(DETAIL_ENV),
            Ok(v) => Self::parse(&v).with_context(|| format!("{DETAIL_ENV}={v:?}")),
        }
    }
}

/// Every switch that acts in the design of the kernels: with a restoration taken from
/// another render ([`restore_from`]) none of them would do anything. Not among them:
/// what the filter itself reads ([`GLINTS_ENV`], [`NOISE_GATE_ENV`]) and the instruments.
pub(super) const DESIGNS: [&str; 14] = [
    DETAIL_ENV,
    SIGMA_ENV,
    CUTOFF_ENV,
    GATHER_ENV,
    CHROMA_ENV,
    CLIP_ENV,
    TILES_ENV,
    MEMBER_FALLBACK_ENV,
    gear_rules::STORED_WHEN_SHORT_ENV,
    gear_rules::BLEND_ENV,
    gear_probe::BLEND_PIN_ENV,
    gear_probe::MIN_TILES_ENV,
    short_rules::STAND_IN_ENV,
    steady::ENV,
];

/// The prototype's arm `f5` and the Natural target: lifted detail without
/// visible grain on the scarab; 0.60 added grain.
const SIGMA_T: f64 = core::SIGMA_WIDEST;
/// The diffraction cutoffs R, G, B in cycles/px, when this stack cannot
/// measure them (a single-shot stack): measured on a four-shot run of the
/// same lens, aperture and magnification.
pub(super) const CUTOFF_ENV: &str = "STREHL_OPTICAL_RESTORE_CUTOFF";
/// A joint green cutoff at or above this is the fit's ceiling: no roll-off.
const JOINT_CEILING: f64 = 0.88;
/// A joint fit whose relative residual exceeds this is not this stack's
/// measurement: the reference spectra do not follow one aperture (fix round
/// 2, evening of 2026-12-09). Every fit in the records, and every stack
/// rendered that day but one, read 0.0003 to 0.028; the 1.6 s overexposed
/// capture of that afternoon read 0.12 to 0.18 in every arm, its red cutoff
/// fitted above its green in one, and its green cutoff 0.40 or 0.57
/// depending on which planes fused (E1, the same scene on a quiet night:
/// 0.428 at 0.016). Such a fit is neither used nor stored, and a stored one
/// does not stand in: the green channel's own fit is used instead (it read
/// 0.428 in every arm of that capture), unless it too ran to the ceiling.
const JOINT_RESIDUAL_LIMIT: f64 = 0.05;
/// Experiment hook: write the measured spectra here as JSON.
pub(super) const DUMP_ENV: &str = "STREHL_OPTICAL_RESTORE_DUMP";
/// `on` puts the gather's interpolation kernel into the system model
/// (proposal item 5): the phase-averaged Catmull-Rom response multiplies the
/// system transfer on each axis, and the reference spectra are divided by its
/// power before the cutoff fit (the reference frames were gathered too).
/// Default off. MEASURED by the proposal: without it the restoration falls
/// short of its own target by 3 / 11 / 26 % at 0.2 / 0.3 / 0.4 cycles/px on
/// an axis.
pub(super) const GATHER_ENV: &str = "STREHL_OPTICAL_RESTORE_GATHER";
/// `measured` replaces the colour carry's fixed chroma smoothing by a
/// Wiener filter of each colour difference designed from the halves' spectra
/// (proposal item 3); `smooth` (default) keeps the 1 px smoothing.
pub(super) const CHROMA_ENV: &str = "STREHL_CHROMA_FILTER";
const MAX_GAIN: f64 = 8.0;
/// Added before the square root, DN.
pub(super) const ROOT_OFFSET_DN: f32 = 25.0;
/// Samples above this fraction of the black-to-white range count as clipped
/// for the spectrum tiles (the measurement's choice of tiles; unchanged by
/// plan D3).
const CLIP_FRACTION: f32 = 0.80;
/// `STREHL_RESTORE_CLIP` (fix round 2 of 2026-12-09, highlights lane): the
/// range [`CLIP_FRACTION`] is taken of, in a render whose highlight groups
/// replaced sites on every plane (`highlight_fusion::fused_ceilings`: the
/// base's range times where each stacked exposure pins). `step` (the
/// default): the base's range, unless it leaves fewer than [`MIN_TILES`]
/// tiles not near clipping; then the next exposure's ceiling, and so on.
/// `fused`: always the shortest exposure's. `base`: always the base's
/// (before the fix). Without fusion all three are the base's range.
///
/// On E1 (a 0.4 s base clipping part of the body under 1/10 s and 1/160 s
/// rungs) the base's range refused all 200 planned tiles "near clipping" in
/// a master that is not clipped there, and the restoration was not applied;
/// `step` measures at the 1/10 s rung's ceiling, where the same capture with
/// 1/10 s as its base measures. `fused` also takes the fused glints' tiles,
/// and there the halves and the single-frame references disagree: the blend
/// transfer fell from 0.93 to 0.79 on that arm and from 0.96 to 0.81 on the
/// butterfly (MEASURED, highlights.md), so it is not the default.
pub(super) const CLIP_ENV: &str = "STREHL_RESTORE_CLIP";

/// Lane restore-plan (2026-12-13): `STREHL_RESTORE_MEMBER_FALLBACK`, `on`
/// (unset or empty) or `off`. Under windows-first the near-clip verdicts are
/// member 1's at the base exposure's range (lane gate-windows, round 5). On a
/// highlight-ladder stack whose base clips nearly every in-focus tile (E1: a
/// 0.4 s base under 1/10 s and 1/160 s rungs) that refuses every tile, and
/// the restoration is lost, though the 12-09 build (the witness gate)
/// restored it on the merged planes at [`CLIP_ENV`]'s `step` level. `on`:
/// when member 1 leaves fewer than [`MIN_TILES`] tiles cool, the plan is
/// judged as the witness path judges it (the merged planes, [`near_clip`]);
/// a plan that leaves [`MIN_TILES`] or more keeps member 1's verdicts. `off`:
/// member 1's verdicts always, as before.
pub(super) const MEMBER_FALLBACK_ENV: &str = "STREHL_RESTORE_MEMBER_FALLBACK";

fn member_fallback() -> Result<bool> {
    match std::env::var(MEMBER_FALLBACK_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(MEMBER_FALLBACK_ENV),
        Ok(v) => match v.trim() {
            "" | "on" => Ok(true),
            "off" => Ok(false),
            other => anyhow::bail!("{MEMBER_FALLBACK_ENV}={other:?} is not on or off"),
        },
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum ClipMode {
    Base,
    Step,
    Fused,
}

fn clip_mode() -> Result<ClipMode> {
    match std::env::var(CLIP_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(ClipMode::Step),
        Err(e) => Err(e).context(CLIP_ENV),
        Ok(v) => match v.trim() {
            "" | "step" => Ok(ClipMode::Step),
            "fused" => Ok(ClipMode::Fused),
            "base" => Ok(ClipMode::Base),
            other => anyhow::bail!("{CLIP_ENV}={other:?} is not step, fused or base"),
        },
    }
}

/// Frames either side of a tile's reference frames whose plane, if refused
/// by the highlight fusion, keeps the tile at the base's range. ARGUED: the
/// tile's merged samples come mostly from the frames in focus there; one
/// frame either way covers the fold's blend across the focus step.
const BLOCK_RADIUS: usize = 1;

/// A tile for the clipping test: its core's corner, and the stack frames
/// (inclusive) its merged samples are mostly drawn from.
type ClipTile = ((usize, usize), (usize, usize));

/// The tile's frames for [`near_clip`]: its reference frames, widened by
/// [`BLOCK_RADIUS`].
fn clip_tile(t: &Tile) -> ClipTile {
    let lo = t.frames[0].min(t.frames[1]);
    let hi = t.frames[0].max(t.frames[1]);
    (
        (t.x0, t.y0),
        (lo.saturating_sub(BLOCK_RADIUS), hi + BLOCK_RADIUS),
    )
}

/// The near-clip level of each tile of `tiles` for the merged `planes`
/// (rows of `w`, black-subtracted DN, base exposure's `range`)
/// ([`CLIP_ENV`]). Exactly `CLIP_FRACTION * range` whenever nothing was
/// fused, and under `step` whenever the base's range leaves [`MIN_TILES`].
/// A tile whose frames include one left on the base exposure alone (its
/// highlight ratio refused) is tested at the base's range: its pinned
/// samples sit at the base pin, which a raised level would let through.
/// The others take the fused ceilings (`highlight_fusion::
/// fused_ceilings_by_frame`); before the afternoon of 2026-12-09 any refused
/// plane held every tile at the base's range.
fn near_clip(planes: &[Vec<f32>], w: usize, range: f32, tiles: &[ClipTile]) -> Result<Vec<f32>> {
    let mode = clip_mode()?;
    if mode == ClipMode::Base {
        return Ok(vec![CLIP_FRACTION * range; tiles.len()]);
    }
    let (ceilings, blocked) = crate::highlight_fusion::fused_ceilings_by_frame();
    Ok(tile_levels(
        planes, w, range, tiles, &ceilings, &blocked, mode,
    ))
}

/// [`near_clip`] given the fused `ceilings` and the `blocked` frames (whose
/// plane was left on the base exposure alone).
fn tile_levels(
    planes: &[Vec<f32>],
    w: usize,
    range: f32,
    tiles: &[ClipTile],
    ceilings: &[f32],
    blocked: &[usize],
    mode: ClipMode,
) -> Vec<f32> {
    let held: Vec<bool> = tiles
        .iter()
        .map(|&(_, (lo, hi))| blocked.iter().any(|&f| (lo..=hi).contains(&f)))
        .collect();
    let base = CLIP_FRACTION * range;
    // Each held tile's verdict at the base's range, computed once.
    let held_cool = tiles
        .iter()
        .zip(&held)
        .filter(|&(&((x0, y0), _), &h)| h && !clipped(planes, w, base, x0, y0))
        .count();
    let clip = clip_level(range, ceilings, mode, |clip| {
        held_cool
            + tiles
                .iter()
                .zip(&held)
                .filter(|&(&((x0, y0), _), &h)| !h && !clipped(planes, w, clip, x0, y0))
                .count()
    });
    held.iter().map(|&h| if h { base } else { clip }).collect()
}

/// [`near_clip`] over the fused data's `ceilings` (ascending, the base's 1
/// first); `cool(clip)` counts the tiles not near clipping at `clip`.
fn clip_level(range: f32, ceilings: &[f32], mode: ClipMode, cool: impl Fn(f32) -> usize) -> f32 {
    let at = |k: f32| {
        if k > 1.0 {
            CLIP_FRACTION * (range * k)
        } else {
            CLIP_FRACTION * range
        }
    };
    let last = ceilings.last().copied().unwrap_or(1.0);
    match mode {
        ClipMode::Base => at(1.0),
        ClipMode::Fused => at(last),
        ClipMode::Step => ceilings
            .iter()
            .map(|&k| at(k))
            .find(|&clip| cool(clip) >= MIN_TILES)
            .unwrap_or(at(last)),
    }
}

/// Plan D3: the highlight guard keeps restoration off around merged samples
/// at or above this fraction of the raw pin (`Norm::pin`). Inside a pinned
/// plateau the merge reproduces the pin; the dilation covers its edges.
/// Before D3 the guard used [`CLIP_FRACTION`] of the white level (0.75 of
/// the pin on the A7CR), which also held back unpinned, real highlights and
/// the scales around them.
const PIN_FRACTION: f32 = 0.95;
/// Spectrum tile in plane px, and the margin each crop keeps for Malvar.
pub(super) const TP: usize = core::TILE / 2;
pub(super) const MARGIN: usize = 4;
const SIDE: usize = TP + 2 * MARGIN;
const MAX_TILES: usize = 200;
const MIN_TILES: usize = 8;

/// `STREHL_RESTORE_TILES` (specular-subject plan GR2; default `whole`): which
/// in-focus tiles measure the system's response. `whole` refuses a tile with
/// any merged sample over [`CLIP_FRACTION`] in it, as before. `capped` also
/// takes a tile whose samples over it, in any of its four images (the two
/// half-stacks and the two reference frames) or the merge, dilated by
/// [`CAPPED_GUARD`], cover at most [`CAPPED_SHARE`] of it: each masked sample
/// is replaced by its plane's median over the rest, in every image alike, so
/// the halves and the references lose the same glints. On the green scarab
/// 162 to 170 of 200 tiles held a glint and the fit fell back to another
/// stack's stored cutoffs.
pub(super) const TILES_ENV: &str = "STREHL_RESTORE_TILES";
/// Plane px the near-clip mask is grown by.
const CAPPED_GUARD: usize = 4;
/// Largest masked share of a tile `capped` takes.
const CAPPED_SHARE: f64 = 0.05;

/// `STREHL_RESTORE_GLINTS` (specular-subject plan GR1; default `carry` since
/// 2026-12-05): how the filter treats glints. `guard` keeps the unrestored
/// value within about ten photosites of a pinned merged sample, as before.
/// `carry` removes the guard and, per channel in the square-root domain,
/// filters only `min(root, cap)` and adds the excess back unfiltered, `cap`
/// the root of [`BODY_CAP`] times the local body level (the median of the
/// channel over [`BODY_BLOCK`] px blocks, the largest of each block's 3 x 3
/// neighbourhood, interpolated). A glint then cannot ring its surround: the
/// filter sees a plateau at most `sqrt(BODY_CAP)` over the body, not the
/// glint's 8 to 40 times full scale; the body under and around it, which the
/// guard left unrestored, is restored. On the green scarab (2026-12-05,
/// record `experiments/specular-subject-impl-2026-12-04/`) at cap 4: detail
/// far from glints 2.80 times the unrestored against the guard's 2.10, glint
/// cores changed 7.4 % (guard 37.5 %), 13.5 % of the samples 3 to 8 px
/// outside glints darkened by half (guard 20.0 %).
pub(super) const GLINTS_ENV: &str = "STREHL_RESTORE_GLINTS";
/// Side of the blocks the local body level is the median of, master px.
const BODY_BLOCK: usize = 32;
/// The carried layer starts at this multiple of the local body level (8 and
/// 2.5 measured too: 8 darkens as many samples beside glints as the guard,
/// 2.5 leaves bright body texture unrestored).
pub(super) const BODY_CAP: f32 = 4.0;

/// Experiment: `STREHL_RESTORE_GLINTS_CAP=k` sets [`BODY_CAP`] (1 to 64).
pub(super) const GLINTS_CAP_ENV: &str = "STREHL_RESTORE_GLINTS_CAP";

/// `STREHL_RESTORE_NOISE_GATE` (edges lane, fix round 2026-12-09; default
/// on since 2026-12-09, `off` restores the old behaviour): a noise budget on
/// the restoration, per sample. In the square-root
/// domain the filter adds `d = K * r - r` to each channel; the gate keeps
/// `k d`, `k = max(0, 1 - lambda E_n / E_d)`, where `E_d` is the local mean of
/// `d^2` (a Gaussian of [`NOISE_GATE_SIGMA`] px) and `E_n` what one frame's
/// noise alone would put there: the injected model's variance at the
/// sample's level carried into the square-root domain
/// (`var / (4 (v + offset))`), its local mean, times the kernel's white-noise
/// power `sum (K - delta)^2`. Where the increment is no larger than noise
/// would make it (flat ground, smooth defocus) the sample keeps its
/// unrestored value; where detail lifts it well above, the filter goes
/// through whole. One frame's variance bounds a merged sample's (the fold
/// selects or averages), so the gate errs towards leaving a sample alone.
/// Unset, empty or `on` is `lambda` 1; a number sets it (0.25 to 16).
pub(super) const NOISE_GATE_ENV: &str = "STREHL_RESTORE_NOISE_GATE";
/// Experiment: the gate's local window, a Gaussian sigma in px (0.5 to 8).
pub(super) const NOISE_GATE_SIGMA_ENV: &str = "STREHL_RESTORE_NOISE_GATE_SIGMA";
const NOISE_GATE_SIGMA: f64 = 2.0;

/// [`NOISE_GATE_ENV`]'s settings, when on.
#[derive(Clone, Copy, Debug, PartialEq)]
struct NoiseGate {
    lambda: f32,
    sigma: f64,
}

fn noise_gate() -> Result<Option<NoiseGate>> {
    let lambda = match std::env::var(NOISE_GATE_ENV) {
        Err(std::env::VarError::NotPresent) => 1.0,
        Err(e) => return Err(e).context(NOISE_GATE_ENV),
        Ok(v) => match v.trim() {
            "off" | "0" => return Ok(None),
            "" | "on" | "1" => 1.0,
            other => {
                let l: f32 = other.parse().map_err(|_| {
                    anyhow::anyhow!("{NOISE_GATE_ENV}={other:?} is not off, on or a number")
                })?;
                ensure!(
                    l.is_finite() && (0.25..=16.0).contains(&l),
                    "{NOISE_GATE_ENV} must be off, on or 0.25 to 16"
                );
                l
            }
        },
    };
    let sigma = match std::env::var(NOISE_GATE_SIGMA_ENV) {
        Err(std::env::VarError::NotPresent) => NOISE_GATE_SIGMA,
        Err(e) => return Err(e).context(NOISE_GATE_SIGMA_ENV),
        Ok(v) => {
            let s: f64 = v
                .trim()
                .parse()
                .with_context(|| format!("{NOISE_GATE_SIGMA_ENV}={v:?}"))?;
            ensure!(
                s.is_finite() && (0.5..=8.0).contains(&s),
                "{NOISE_GATE_SIGMA_ENV} must be 0.5 to 8"
            );
            s
        }
    };
    Ok(Some(NoiseGate { lambda, sigma }))
}

/// The log's account of one channel's gate weights `k`.
fn gate_line(c: usize, k: &[f32]) -> String {
    let n = k.len().max(1) as f64;
    let mean = k.par_iter().map(|v| f64::from(*v)).sum::<f64>() / n;
    let low = k.par_iter().filter(|v| **v < 0.1).count() as f64 / n;
    let high = k.par_iter().filter(|v| **v > 0.9).count() as f64 / n;
    format!(
        "{}: mean weight {mean:.3}; under 0.1 on {:.1} %, over 0.9 on {:.1} % of the samples",
        ["R", "G", "B"][c],
        100.0 * low,
        100.0 * high
    )
}

/// The white-noise power of the increment `K - delta` a kernel adds.
fn increment_power(k: &core::Kernel) -> f32 {
    let centre = k.radius * (2 * k.radius + 1) + k.radius;
    k.taps
        .iter()
        .enumerate()
        .map(|(i, t)| {
            let d = f64::from(*t) - if i == centre { 1.0 } else { 0.0 };
            d * d
        })
        .sum::<f64>() as f32
}

/// [`NOISE_GATE_ENV`]'s weight per sample of a `w x h` channel: `x` the
/// linear channel, `base` its square-root samples before the filter and
/// `filtered` after; `scale` the channel's DN-to-output factor, `noise` its
/// injected model `(gain DN/e, read floor DN)`, `power` the kernel's
/// [`increment_power`].
#[allow(clippy::too_many_arguments)]
fn gate_weights(
    x: &[f32],
    base: &[f32],
    filtered: &[f32],
    w: usize,
    h: usize,
    scale: f32,
    noise: (f32, f32),
    power: f32,
    gate: NoiseGate,
) -> Vec<f32> {
    let d2: Vec<f32> = base
        .par_iter()
        .zip(filtered.par_iter())
        .map(|(b, f)| (f - b) * (f - b))
        .collect();
    let ed = axial_colour::blur(&d2, w, h, gate.sigma);
    drop(d2);
    let (gain, floor) = noise;
    // One frame's variance in the square-root domain, output units: with
    // `v = scale s`, `var(sqrt(v + scale o)) = scale (g s + f^2) / (4 (s + o))`.
    let vr: Vec<f32> = x
        .par_iter()
        .map(|v| {
            let s = v.max(0.0) / scale;
            scale * (gain * s + floor * floor) / (4.0 * (s + ROOT_OFFSET_DN))
        })
        .collect();
    let en = axial_colour::blur(&vr, w, h, gate.sigma);
    drop(vr);
    ed.par_iter()
        .zip(en.par_iter())
        .map(|(e, n)| {
            if *e > 0.0 {
                (1.0 - gate.lambda * power * n / e).clamp(0.0, 1.0)
            } else {
                0.0
            }
        })
        .collect()
}

fn body_cap() -> Result<f32> {
    match std::env::var(GLINTS_CAP_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(BODY_CAP),
        Err(e) => Err(e).context(GLINTS_CAP_ENV),
        Ok(v) => {
            let k: f32 = v
                .trim()
                .parse()
                .with_context(|| format!("{GLINTS_CAP_ENV}={v:?}"))?;
            ensure!(
                (1.0..=64.0).contains(&k),
                "{GLINTS_CAP_ENV} must be 1 to 64"
            );
            Ok(k)
        }
    }
}

fn glints_carried() -> Result<bool> {
    match std::env::var(GLINTS_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(GLINTS_ENV),
        Ok(v) => match v.trim() {
            "guard" | "off" => Ok(false),
            "" | "carry" | "on" => Ok(true),
            other => anyhow::bail!("{GLINTS_ENV}={other:?} is not guard or carry"),
        },
    }
}

/// The local body level of a `w x h` channel: per [`BODY_BLOCK`] block its
/// median, then the largest over each block's 3 x 3 neighbourhood (so a
/// block at the subject's edge takes the subject's level, not the
/// ground's). Returns the block grid and its size.
pub(super) fn body_blocks(x: &[f32], w: usize, h: usize) -> (Vec<f32>, usize, usize) {
    let (bw, bh) = (w.div_ceil(BODY_BLOCK), h.div_ceil(BODY_BLOCK));
    let med: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw * BODY_BLOCK, b / bw * BODY_BLOCK);
            let mut v: Vec<f32> = (by..(by + BODY_BLOCK).min(h))
                .flat_map(|y| {
                    x[y * w + bx..y * w + (bx + BODY_BLOCK).min(w)]
                        .iter()
                        .copied()
                })
                .filter(|v| v.is_finite())
                .collect();
            if v.is_empty() {
                return 0.0;
            }
            let k = v.len() / 2;
            *v.select_nth_unstable_by(k, f32::total_cmp).1
        })
        .collect();
    (grow_blocks(&med, bw, bh), bw, bh)
}

/// The largest of each block's 3 x 3 neighbourhood of medians.
fn grow_blocks(med: &[f32], bw: usize, bh: usize) -> Vec<f32> {
    (0..bw * bh)
        .map(|b| {
            let (bx, by) = ((b % bw) as isize, (b / bw) as isize);
            let mut m = f32::NEG_INFINITY;
            for dy in -1..=1 {
                for dx in -1..=1 {
                    let (x, y) = (bx + dx, by + dy);
                    if x >= 0 && y >= 0 && x < bw as isize && y < bh as isize {
                        m = m.max(med[y as usize * bw + x as usize]);
                    }
                }
            }
            m
        })
        .collect()
}

/// [`body_blocks`] of channel `c` of the interleaved `img` (`w x h`), with
/// the medians taken only for the blocks `want(bx, by)` asks for; the others
/// read as infinity, so a level that reads one differs from the whole
/// image's (and the test comparing the two finds it). Each median is the
/// same order statistic of the same samples, so its bits are the whole
/// image's.
pub(super) fn body_blocks_where(
    img: &[f32],
    w: usize,
    h: usize,
    c: usize,
    want: impl Fn(usize, usize) -> bool + Sync,
) -> (Vec<f32>, usize, usize) {
    let (bw, bh) = (w.div_ceil(BODY_BLOCK), h.div_ceil(BODY_BLOCK));
    let med: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            if !want(b % bw, b / bw) {
                return f32::INFINITY;
            }
            let (bx, by) = (b % bw * BODY_BLOCK, b / bw * BODY_BLOCK);
            let mut v: Vec<f32> = (by..(by + BODY_BLOCK).min(h))
                .flat_map(|y| {
                    (y * w + bx..y * w + (bx + BODY_BLOCK).min(w)).map(|i| img[3 * i + c])
                })
                .filter(|v| v.is_finite())
                .collect();
            if v.is_empty() {
                return 0.0;
            }
            let k = v.len() / 2;
            *v.select_nth_unstable_by(k, f32::total_cmp).1
        })
        .collect();
    (grow_blocks(&med, bw, bh), bw, bh)
}

/// The glint layer's rows for [`restore`] (`glint_layer::Layered`).
pub(super) struct Extra<'a> {
    /// Interleaved RGB rows as wide as the picture.
    pub img: &'a mut [f32],
    /// The picture's row of `img`'s first: a multiple of [`EXTRA_TILE`].
    pub y0: usize,
    /// `Some`: the [`EXTRA_TILE`] px tiles of `img` (row-major over its own
    /// rows) whose values are read after the restoration. The filters run
    /// where they reach those tiles and nowhere else, with the same bits
    /// there; the other samples keep their values (lane glint-ship). `None`:
    /// every sample, as the picture.
    pub wanted: Option<&'a [bool]>,
}

/// Side of [`Extra::wanted`]'s tiles, master px: two body blocks, and more
/// than any kernel's radius, so the reach of each filter is a whole number
/// of tiles ([`carry_where`]).
pub(super) const EXTRA_TILE: usize = 2 * BODY_BLOCK;
const _: () = assert!(MAX_RADIUS < EXTRA_TILE && BODY_BLOCK * 2 == EXTRA_TILE);

/// `t` (a `tw x th` tile grid) grown by `n` tiles, the 8-neighbourhood.
pub(super) fn grow_tiles(t: &[bool], tw: usize, th: usize, n: usize) -> Vec<bool> {
    assert_eq!(t.len(), tw * th);
    (0..tw * th)
        .into_par_iter()
        .map(|i| {
            let (tx, ty) = (i % tw, i / tw);
            (ty.saturating_sub(n)..(ty + n + 1).min(th))
                .any(|y| (tx.saturating_sub(n)..(tx + n + 1).min(tw)).any(|x| t[y * tw + x]))
        })
        .collect()
}

/// GR1's carried restoration (the `carry` path of [`restore`]'s channels)
/// of channel `c` of the interleaved `img` (`w` wide), at the samples of the
/// `wanted` [`EXTRA_TILE`] tiles only, with the bits the whole image's path
/// gives there; the other samples keep their values.
///
/// What each output reads (lane glint-ship, DERIVED from the code): the
/// convolution, the capped part within [`MAX_RADIUS`] px, so one tile
/// further; each capped sample, the bilinear body level at the four block
/// centres around it, each the largest median of its 3 x 3 blocks, so one
/// tile further again. So the capped part is made on the wanted tiles
/// grown by one, the medians on those grown by two, both on the whole
/// image's block grid. The convolution runs on the CPU where wanted
/// ([`core::convolve_where`]), also when the picture's runs on the device:
/// MEASURED on the scarab (S1, 32 % of the tiles wanted) the device took
/// 205-244 ms a channel for the whole rows, the CPU about 150 ms for the
/// tiles, and [`restore`] runs it beside the picture's device convolution.
///
/// `gate`: [`NOISE_GATE_ENV`]'s weights made on the picture, and the
/// picture's row of `img`'s first; the filter's increment is scaled by them.
#[allow(clippy::too_many_arguments)]
fn carry_where(
    img: &mut [f32],
    w: usize,
    c: usize,
    off: f32,
    times: f32,
    kernel: &core::Kernel,
    wanted: &[bool],
    gate: Option<(&[f32], usize)>,
) -> Result<usize> {
    const T: usize = EXTRA_TILE;
    let trace = super::fold_trace::requested()?;
    let mut last = Instant::now();
    let mut step = |name: &str| {
        if trace {
            eprintln!(
                "restore trace   :   {name} {:.0} ms",
                last.elapsed().as_secs_f64() * 1e3
            );
        }
        last = Instant::now();
    };
    let h = img.len() / (3 * w);
    let (tw, th) = (w.div_ceil(T), h.div_ceil(T));
    let near = grow_tiles(wanted, tw, th, 1);
    let blocks = grow_tiles(wanted, tw, th, 2);
    let (g, bw, bh) = body_blocks_where(img, w, h, c, |bx, by| {
        blocks[(by * BODY_BLOCK / T) * tw + bx * BODY_BLOCK / T]
    });
    step("body blocks");
    // Zeroed by the allocator: rows never touched cost no pages.
    let mut capped = vec![0f32; w * h];
    let mut excess = vec![0f32; w * h];
    {
        let src: &[f32] = img;
        capped
            .par_chunks_mut(w)
            .zip(excess.par_chunks_mut(w))
            .enumerate()
            .for_each(|(y, (dl, sl))| {
                let ty = y / T;
                for tx in (0..tw).filter(|tx| near[ty * tw + tx]) {
                    for xx in tx * T..((tx + 1) * T).min(w) {
                        let r = (src[3 * (y * w + xx) + c].max(0.0) + off).sqrt();
                        let body = body_at(&g, bw, bh, xx, y).max(off);
                        let cap = (times * body + off).sqrt();
                        dl[xx] = r.min(cap);
                        sl[xx] = (r - cap).max(0.0);
                    }
                }
            });
    }
    step("split");
    let want = |x: usize, y: usize| wanted[(y / T) * tw + x / T];
    let mut y = core::convolve_where(&capped, w, h, kernel, Some(&want));
    if let Some((k, y0)) = gate {
        let k = &k[y0 * w..];
        y.par_iter_mut()
            .zip(capped.par_iter())
            .zip(k.par_iter())
            .for_each(|((y, b), k)| *y = b + k * (*y - b));
    }
    drop(capped);
    step("convolved (CPU, its tiles)");
    let n = img
        .par_chunks_mut(3 * w)
        .enumerate()
        .map(|(yy, row)| {
            let ty = yy / T;
            let mut n = 0usize;
            for tx in (0..tw).filter(|tx| wanted[ty * tw + tx]) {
                for xx in tx * T..((tx + 1) * T).min(w) {
                    let (v, s) = (y[yy * w + xx], excess[yy * w + xx]);
                    row[3 * xx + c] = (v.max(0.0) + s).powi(2) - off;
                    n += usize::from(s > 0.0);
                }
            }
            n
        })
        .sum();
    step("written");
    Ok(n)
}

/// Bilinear read of the block grid at pixel `(x, y)` (block centres at
/// `BODY_BLOCK / 2`).
#[inline]
pub(super) fn body_at(g: &[f32], bw: usize, bh: usize, x: usize, y: usize) -> f32 {
    let half = BODY_BLOCK as f32 / 2.0;
    let fx = ((x as f32 + 0.5 - half) / BODY_BLOCK as f32).clamp(0.0, (bw - 1) as f32);
    let fy = ((y as f32 + 0.5 - half) / BODY_BLOCK as f32).clamp(0.0, (bh - 1) as f32);
    let (x0, y0) = (fx as usize, fy as usize);
    let (x1, y1) = ((x0 + 1).min(bw - 1), (y0 + 1).min(bh - 1));
    let (tx, ty) = (fx - x0 as f32, fy - y0 as f32);
    let top = g[y0 * bw + x0] + (g[y0 * bw + x1] - g[y0 * bw + x0]) * tx;
    let bottom = g[y1 * bw + x0] + (g[y1 * bw + x1] - g[y1 * bw + x0]) * tx;
    top + (bottom - top) * ty
}

/// GR1's split of one channel's square-root samples: `(filtered part,
/// carried excess)`, the first `min(root, cap)`.
fn split_glints(
    x: &[f32],
    root: &[f32],
    w: usize,
    h: usize,
    off: f32,
    times: f32,
) -> (Vec<f32>, Vec<f32>) {
    let (g, bw, bh) = body_blocks(x, w, h);
    let mut d = vec![0f32; w * h];
    let mut s = vec![0f32; w * h];
    d.par_chunks_mut(w)
        .zip(s.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, (dl, sl))| {
            for xx in 0..w {
                let body = body_at(&g, bw, bh, xx, y).max(off);
                let cap = (times * body + off).sqrt();
                let r = root[y * w + xx];
                dl[xx] = r.min(cap);
                sl[xx] = (r - cap).max(0.0);
            }
        });
    (d, s)
}

fn tiles_capped() -> Result<bool> {
    match std::env::var(TILES_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(TILES_ENV),
        Ok(v) => match v.trim() {
            "" | "whole" => Ok(false),
            "capped" => Ok(true),
            other => anyhow::bail!("{TILES_ENV}={other:?} is not whole or capped"),
        },
    }
}

/// The near-clip mask of a tile's `SIDE x SIDE` images, grown by
/// [`CAPPED_GUARD`]; `None` when it covers more than [`CAPPED_SHARE`].
fn capped_mask(images: &[&[Vec<f32>]], clip: f32) -> Option<Vec<bool>> {
    let mut hot = vec![false; SIDE * SIDE];
    for planes in images {
        for p in planes.iter() {
            for (h, v) in hot.iter_mut().zip(p) {
                *h |= *v > clip;
            }
        }
    }
    let r = CAPPED_GUARD;
    let mut grown = vec![false; SIDE * SIDE];
    for y in 0..SIDE {
        for x in 0..SIDE {
            if hot[y * SIDE + x] {
                for yy in y.saturating_sub(r)..(y + r + 1).min(SIDE) {
                    for xx in x.saturating_sub(r)..(x + r + 1).min(SIDE) {
                        grown[yy * SIDE + xx] = true;
                    }
                }
            }
        }
    }
    let share = grown.iter().filter(|&&m| m).count() as f64 / (SIDE * SIDE) as f64;
    (share <= CAPPED_SHARE).then_some(grown)
}

/// `planes` with the masked samples replaced by each plane's median of the
/// unmasked ones.
fn masked<'a>(planes: &'a [Vec<f32>], mask: Option<&[bool]>) -> std::borrow::Cow<'a, [Vec<f32>]> {
    let Some(mask) = mask else {
        return std::borrow::Cow::Borrowed(planes);
    };
    let out: Vec<Vec<f32>> = planes
        .iter()
        .map(|p| {
            let mut rest: Vec<f32> = p
                .iter()
                .zip(mask)
                .filter(|(_, m)| !**m)
                .map(|(v, _)| *v)
                .collect();
            let fill = if rest.is_empty() {
                0.0
            } else {
                let k = rest.len() / 2;
                *rest.select_nth_unstable_by(k, f32::total_cmp).1
            };
            p.iter()
                .zip(mask)
                .map(|(v, m)| if *m { fill } else { *v })
                .collect()
        })
        .collect();
    std::borrow::Cow::Owned(out)
}
/// Kernel radius cap and truncation tolerance (gain units).
const MAX_RADIUS: usize = 32;
const TOLERANCE: f64 = 0.02;

/// `Some(true)` explicitly on, `Some(false)` explicitly off, `None` unset.
pub(super) fn setting() -> Result<Option<bool>> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "" => Ok(None),
            "0" | "off" => Ok(Some(false)),
            "on" | "1" => Ok(Some(true)),
            other => anyhow::bail!("{ENV}={other:?} is not off or on"),
        },
    }
}

/// Whether the operator explicitly asked for optical restoration.
pub(super) fn requested() -> Result<bool> {
    Ok(setting()? == Some(true))
}

/// Set while this render restores by default rather than on request: a
/// failure to measure then leaves the image unrestored, with a warning,
/// instead of failing the render.
static DEFAULTED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

/// Whether this render restores by default (not on request).
pub(super) fn defaulted() -> bool {
    DEFAULTED.load(std::sync::atomic::Ordering::Relaxed)
}

/// Set while a render runs again because its defaulted restoration found no
/// usable depth after a fold that measured depth as it went
/// (`depth_guide::Unmeasured`): why, for [`abandon`] at the point where the
/// pre-pass would have failed. The restoration is activated as before (the
/// fold's chunks are planned with it on) and abandoned there, so the second
/// render is exactly the render the pre-pass route gives such a stack.
static WITHOUT: Mutex<Option<String>> = Mutex::new(None);

/// Keeps a defaulted restoration abandoned while it lives.
pub(super) struct Without;

impl Without {
    pub(super) fn new(why: String) -> Self {
        *WITHOUT.lock().unwrap_or_else(|e| e.into_inner()) = Some(why);
        Self
    }
}

impl Drop for Without {
    fn drop(&mut self) {
        *WITHOUT.lock().unwrap_or_else(|e| e.into_inner()) = None;
    }
}

/// Why this render (run again) must abandon its defaulted restoration
/// before the fold, if it must.
pub(super) fn abandoned_before() -> Option<String> {
    WITHOUT.lock().unwrap_or_else(|e| e.into_inner()).clone()
}

/// Stop restoring this render (a defaulted restoration whose depth
/// measurement failed), saying why; under `short_rules::SAY_WHY_ENV` also in
/// plain words (lane restore-short).
pub(super) fn abandon_depth(why: &str) {
    abandon(why, &short_rules::depth_failed(why));
}

/// [`abandon_depth`] for a half-stack that folded no frames.
pub(super) fn abandon_half(why: &str) {
    abandon(why, &short_rules::half_empty());
}

/// Stop restoring this render (a defaulted restoration whose measurement
/// cannot run), saying why.
fn abandon(why: &str, plain: &str) {
    *state() = None;
    eprintln!(
        "optical restore : off for this render -- on by default for pixel-shift stacks, but {why}"
    );
    let plain = short_rules::say(plain);
    crate::ui_progress::optical_restore_off(why, plain.as_deref());
}

/// A defaulted restoration that failed with `e`: the image is written
/// unrestored, and the log and the desktop are told, as before; under
/// `short_rules::SAY_WHY_ENV` also in plain words (lane restore-short).
pub(super) fn not_applied(e: &anyhow::Error) {
    eprintln!(
        "optical restore : NOT APPLIED -- on by default, but {e:#}; writing the unrestored image"
    );
    let plain = short_rules::say(&short_rules::plain_of(e));
    match short_rules::fields_of(e) {
        // Lane qf-cutoff (`steady::ENV`): its tokens after today's line.
        Some(fields) => crate::ui_progress::optical_restore_off_fields(
            &format!("{e:#}"),
            plain.as_deref(),
            fields,
        ),
        None => crate::ui_progress::optical_restore_off(&format!("{e:#}"), plain.as_deref()),
    }
}

fn cutoff_override() -> Result<Option<[f64; 3]>> {
    let v = match std::env::var(CUTOFF_ENV) {
        Err(std::env::VarError::NotPresent) => return Ok(None),
        Err(e) => return Err(e).context(CUTOFF_ENV),
        Ok(v) => v,
    };
    let parts: Vec<f64> = v
        .split(',')
        .map(|p| p.trim().parse::<f64>())
        .collect::<std::result::Result<_, _>>()
        .with_context(|| format!("{CUTOFF_ENV}={v:?} is not three numbers"))?;
    ensure!(
        parts.len() == 3
            && parts
                .iter()
                .all(|c| c.is_finite() && (0.2..=1.0).contains(c)),
        "{CUTOFF_ENV}={v:?}: expected r,g,b cutoffs in 0.2-1.0 cycles/px"
    );
    Ok(Some([parts[0], parts[1], parts[2]]))
}

fn gather_in_model() -> Result<bool> {
    match std::env::var(GATHER_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(GATHER_ENV),
        Ok(v) => match v.trim() {
            "" | "0" | "off" => Ok(false),
            "1" | "on" => Ok(true),
            other => anyhow::bail!("{GATHER_ENV}={other:?} is not off or on"),
        },
    }
}

/// Whether the write's chroma filter is measured (`STREHL_CHROMA_FILTER`).
pub(super) fn chroma_measured() -> Result<bool> {
    match std::env::var(CHROMA_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(CHROMA_ENV),
        Ok(v) => match v.trim() {
            "" | "smooth" => Ok(false),
            "measured" => Ok(true),
            other => anyhow::bail!("{CHROMA_ENV}={other:?} is not smooth or measured"),
        },
    }
}

/// The target given by [`SIGMA_ENV`], if any (then the Detail budget is not
/// consulted).
fn sigma_t() -> Result<Option<f64>> {
    match std::env::var(SIGMA_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(SIGMA_ENV),
        Ok(v) => {
            let s: f64 = v
                .trim()
                .parse()
                .with_context(|| format!("{SIGMA_ENV}={v:?}"))?;
            ensure!(
                s.is_finite() && (0.3..=3.0).contains(&s),
                "{SIGMA_ENV} must lie in 0.3-3.0 px"
            );
            Ok(Some(s))
        }
    }
}

/// A tile the spectra use, with its two reference crops.
type UsableTile<'a> = (&'a Tile, &'a Vec<Vec<f32>>, &'a Vec<Vec<f32>>);

struct Tile {
    /// Top-left of the core, analysis-plane px.
    x0: usize,
    y0: usize,
    /// The folded frame nearest the tile's focus, and the next nearest.
    frames: [usize; 2],
    /// Those frames' planes, `SIDE x SIDE` about the core.
    reference: [Option<Vec<Vec<f32>>>; 2],
    /// Near clipping in the final merged planes ([`refuse_hot_tiles`]): the
    /// restoration refuses it, so its reference frames are not gathered.
    refused_hot: bool,
}

#[derive(Default)]
struct State {
    width: usize,
    tiles: Vec<Tile>,
    halves: Option<[Vec<Vec<f32>>; 2]>,
    /// Crops captured during the fold ([`capture`]), by frame and tile core.
    captured: Captured,
    /// The capture's gear and focus, for the stored cutoff fits
    /// ([`set_capture`]).
    source: Option<Source>,
    /// The injected noise model per output channel R, G, B: `(gain DN/e,
    /// read floor DN)` ([`set_noise`]; [`NOISE_GATE_ENV`]).
    noise: Option<[(f32, f32); 3]>,
    /// Lane restore-gear's probe (`gear_probe::PROBE_ENV`): what the planner
    /// knew of each planned tile, by its corner. Empty unless probing.
    probe_meta: std::collections::HashMap<(usize, usize), gear_probe::Meta>,
    /// A kept window's restoration, or one taken from another render
    /// ([`restore_from`]): what stands in for the measurement.
    given: Option<Outcome>,
}

impl State {
    /// A render's, with the restoration that it takes from another one, if it does.
    fn with(taken: Option<restore_from::Taken>) -> Self {
        Self {
            given: taken.map(|t| Outcome::Kernels(t.kernels)),
            ..Self::default()
        }
    }
}

/// The kernels for red, green and blue ([`restore`] designs them on the whole
/// picture), as a kept window's record holds them (`window`).
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub(super) struct KernelSet(pub [Taps; 3]);

/// One of them: `(2 radius + 1)^2` numbers, row by row.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub(super) struct Taps {
    pub radius: usize,
    pub taps: Vec<f32>,
}

/// Whether these kernels could have come from [`core::kernel`], for a set that a file
/// handed in ([`restore_from`]); the refusal says what is wrong with which.
///
/// A design leaves even light as it is, and its numbers are divided by their sum: so they
/// sum to 1, to the rounding of an `f32`. It reaches 4 to [`MAX_RADIUS`] px, is the same
/// seen from the other side, and lifts no wave more than [`MAX_GAIN`] times; cutting it to
/// that reach moves its response a little (the green scarab's lift 1.51 times at the
/// most), so a quarter more is let pass.
pub(super) fn ensure_designed(set: &KernelSet) -> Result<()> {
    for (colour, k) in ["red", "green", "blue"].iter().zip(&set.0) {
        let sum: f64 = k.taps.iter().map(|t| f64::from(*t)).sum();
        let lift = || {
            let kernel = core::Kernel {
                radius: k.radius,
                taps: k.taps.clone(),
                band_error: 0.0,
                max_error: 0.0,
                delivered: 1.0,
            };
            let response = core::kernel_response(&kernel, 128);
            response.iter().fold(0.0f64, |most, r| most.max(r.abs()))
        };
        let wrong = if !(4..=MAX_RADIUS).contains(&k.radius) {
            format!("it has a radius of {} px", k.radius)
        } else if (sum - 1.0).abs() > 1e-4 {
            format!("its numbers sum to {sum:.4}")
        } else if (k.taps.iter().zip(k.taps.iter().rev())).any(|(a, b)| (a - b).abs() > 1e-5) {
            "it is not the same from both sides".to_owned()
        } else if lift() > 1.25 * MAX_GAIN {
            format!("it lifts a wave by {:.1} times", lift())
        } else {
            continue;
        };
        bail!(
            "its {colour} kernel is none that a restoration designs: {wrong}. One that is designed \
             leaves even light as it is, so its numbers sum to 1; it has a radius of 4 to \
             {MAX_RADIUS} px, is the same from both sides, and lifts no wave more than {MAX_GAIN} \
             times.\n  what to do  : name the file as a render wrote it"
        );
    }
    Ok(())
}

/// What the restoration came to, and what a kept window hands [`restore`] in place
/// of its measurement.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub(super) enum Outcome {
    /// It was not switched on.
    #[default]
    Off,
    /// It could not measure the stack, and the picture was written unrestored.
    NotApplied,
    Kernels(KernelSet),
}

/// What the restoration of this pass came to, for the record that a render leaves
/// (`window::leave`).
static OUTCOME: Mutex<Outcome> = Mutex::new(Outcome::Off);

fn note_outcome(outcome: Outcome) {
    *OUTCOME.lock().unwrap_or_else(|e| e.into_inner()) = outcome;
}

pub(super) fn take_outcome() -> Outcome {
    std::mem::take(&mut *OUTCOME.lock().unwrap_or_else(|e| e.into_inner()))
}

fn note_kernels(kernels: &[core::Kernel]) {
    let taps = |k: &core::Kernel| Taps {
        radius: k.radius,
        taps: k.taps.clone(),
    };
    note_outcome(Outcome::Kernels(KernelSet(std::array::from_fn(|c| {
        taps(&kernels[c])
    }))));
}

/// Switch the restoration on for a kept window: with `given`, [`restore`] measures
/// nothing; without, it measures on what is handed over as in a render, and an
/// error is the window's.
pub(super) fn activate_for_window(noise: [(f32, f32); 3], given: Option<Outcome>) -> Active {
    // Written unrestored, as the render that could not measure it wrote it.
    let unrestored = matches!(given, Some(Outcome::NotApplied));
    DEFAULTED.store(unrestored, std::sync::atomic::Ordering::Relaxed);
    *state() = Some(State {
        noise: Some(noise),
        given,
        ..State::default()
    });
    Active
}

/// Record the fold's injected noise model, for [`NOISE_GATE_ENV`]. Nothing
/// unless restoration is on.
pub(super) fn set_noise(model: &strehl_core::noise::NoiseModel) {
    let mut guard = state();
    let Some(st) = guard.as_mut() else { return };
    st.noise = Some(noise_of(model));
}

/// The noise gate's numbers of `model`: per output channel R, G, B, `(gain DN/e,
/// read floor DN)`.
pub(super) fn noise_of(model: &strehl_core::noise::NoiseModel) -> [(f32, f32); 3] {
    use strehl_core::CfaPlane;
    let of = |p: CfaPlane| {
        let n = model.plane(p);
        (n.gain_dn_per_e, n.read_floor_dn())
    };
    [of(CfaPlane::R), of(CfaPlane::G1), of(CfaPlane::B)]
}

/// What a stored cutoff fit is keyed on, read when the render starts.
#[derive(Clone, Debug, Default)]
struct Source {
    /// The capture folder's name.
    name: String,
    camera: Option<String>,
    lens_type3: Option<u16>,
    lens_model: Option<String>,
    f_number: Option<f32>,
    /// Median planned focus position (`manifest.json`).
    focus: Option<f64>,
}

impl Source {
    /// The gear key under system model `model`, or what is missing.
    fn gear(&self, model: &str) -> std::result::Result<cutoffs::Gear, String> {
        let mut missing = Vec::new();
        if self.camera.is_none() {
            missing.push("the camera model");
        }
        if self.lens_type3.is_none() {
            missing.push("the lens (LensType3)");
        }
        if self.f_number.is_none() {
            missing.push("the f-number");
        }
        if !missing.is_empty() {
            return Err(format!(
                "the first frame does not report {}",
                missing.join(", ")
            ));
        }
        Ok(cutoffs::Gear {
            camera: self.camera.clone().unwrap_or_default(),
            lens_type3: self.lens_type3.unwrap_or_default(),
            lens_model: self.lens_model.clone(),
            f_number: self.f_number.unwrap_or_default(),
            model: model.into(),
        })
    }
}

/// Record the capture this render restores (its folder `dir` and first
/// frame), for storing a measured cutoff and finding a stored one. Nothing
/// unless restoration is on.
pub(super) fn set_capture(dir: &Path, first: Option<&Path>) {
    let mut guard = state();
    let Some(st) = guard.as_mut() else { return };
    let id = first.map(strehl_raw::identity_cached).unwrap_or_default();
    st.source = Some(Source {
        name: dir
            .file_name()
            .map(|n| n.to_string_lossy().into_owned())
            .unwrap_or_default(),
        camera: id.model,
        lens_type3: id.lens_type3,
        lens_model: id.lens_model,
        f_number: id.f_number,
        focus: cutoffs::manifest_focus(dir),
    });
}

/// One crop per plane, by (frame, tile core).
type Captured = std::collections::HashMap<(usize, (usize, usize)), Vec<Vec<f32>>>;

static STATE: Mutex<Option<State>> = Mutex::new(None);

/// Lane gate-windows, round 5 (`STREHL_PIXEL_SHIFT_OFFSETS=windows-first`):
/// the plan's near-clip test from member 1 (`member_plan`). Per frame and
/// per tile of the `tw`-wide grid, the largest sample of member 1's four
/// site planes over the tile's crop (NaN for a frame not measured).
struct Fixed {
    tw: usize,
    tiles: usize,
    max: Vec<f32>,
}

static FIXED: Mutex<Option<Fixed>> = Mutex::new(None);

fn fixed() -> std::sync::MutexGuard<'static, Option<Fixed>> {
    FIXED.lock().unwrap_or_else(|e| e.into_inner())
}

/// Install member 1's tile maxima (`member_plan::Measured::tile_max`) for
/// this render's near-clip test: the plan is then member 1's.
pub(super) fn fix_plan(tw: usize, th: usize, max: Vec<f32>) {
    *fixed() = Some(Fixed {
        tw,
        tiles: tw * th,
        max,
    });
}

/// A planned tile: its corner and its two reference frames.
pub(super) type PlannedTile = (usize, usize, [usize; 2]);

/// The planned tiles (`plan_tiles`'s choice) and the plane width, to keep
/// with the member-1 plan (lane gate-windows).
pub(super) fn planned_tiles() -> Option<(usize, Vec<PlannedTile>)> {
    state().as_ref().map(|st| {
        (
            st.width,
            st.tiles.iter().map(|t| (t.x0, t.y0, t.frames)).collect(),
        )
    })
}

/// Install tiles a member-1 plan kept from an earlier render chose, as
/// `plan_tiles` would have.
pub(super) fn install_tiles(w: usize, tiles: &[(usize, usize, [usize; 2])]) {
    let mut guard = state();
    let Some(st) = guard.as_mut() else { return };
    st.width = w;
    st.tiles = tiles
        .iter()
        .map(|&(x0, y0, frames)| Tile {
            x0,
            y0,
            frames,
            reference: [None, None],
            refused_hot: false,
        })
        .collect();
}

/// Whether this render's plan is member 1's.
fn plan_fixed() -> bool {
    fixed().is_some()
}

/// Member 1's near-clip verdict on a tile: either reference frame's member 1
/// over `clip` in the tile's crop, or not measured.
fn member_hot(f: &Fixed, t: &Tile, clip: f32) -> bool {
    let at = (t.y0 / TP) * f.tw + t.x0 / TP;
    t.frames.iter().any(|&k| {
        let v = f.max.get(k * f.tiles + at).copied().unwrap_or(f32::NAN);
        v.is_nan() || v > clip
    })
}

fn state() -> std::sync::MutexGuard<'static, Option<State>> {
    STATE.lock().unwrap_or_else(|e| e.into_inner())
}

/// Whether this render restores.
pub(super) fn active() -> bool {
    state().is_some()
}

/// Clears the restoration's state when the render ends, however it ends.
pub(super) struct Active;

impl Drop for Active {
    fn drop(&mut self) {
        *state() = None;
        *fixed() = None;
        clear_prediction();
        DEFAULTED.store(false, std::sync::atomic::Ordering::Relaxed);
    }
}

/// Switch restoration on for this render: when asked, or by default on a
/// pixel-shift stack with colour carry on (the one kind of stack whose
/// diffraction cutoff is measurable; activate the carry first). Never for a
/// lateral-CA preview. Asked for, an unsupported combination is an error; by
/// default, restoration stays off and says why.
pub(super) fn activate_if_requested(
    opts: &MergeOptions,
    temporal_active: bool,
) -> Result<Option<Active>> {
    if ca_refine::preview_active() {
        return Ok(None);
    }
    // A pass that was interrupted may have left its own.
    take_outcome();
    // Taken from another render, it is asked for: then what stops it is an error.
    let taken = restore_from::taken()?;
    let from = restore_from::ENV;
    match setting()? {
        Some(true) => {}
        Some(false) => {
            ensure!(taken.is_none(), "{from} beside {ENV}=off");
            return Ok(None);
        }
        None if crate::pixel_shift_cmd::assembly_requested() => {
            short_rules::check()?;
            let blockers = [
                (
                    !colour_carry::active(),
                    "colour carry is off (single-shot colour cannot show the lens's cutoff)",
                ),
                (!opts.demosaic, "the output is not --demosaic"),
                (opts.region_recipe.is_some(), "region repair is on"),
                (
                    strehl_core::restore::gain_cap_from_env().is_some(),
                    "STREHL_RESTORE is on",
                ),
                (temporal_active, "temporal energy is on"),
            ];
            if let Some((_, why)) = blockers.iter().find(|(b, _)| *b) {
                ensure!(taken.is_none(), "{from} cannot act here: {why}");
                eprintln!(
                    "optical restore : off for this render -- on by default for pixel-shift stacks, \
                     but {why} ({ENV}=on makes that an error)"
                );
                let plain = short_rules::say(&short_rules::blocked(why));
                crate::ui_progress::optical_restore_off(why, plain.as_deref());
                return Ok(None);
            }
            sigma_t()?;
            Detail::from_env()?;
            cutoff_override()?;
            let given = taken.is_some();
            DEFAULTED.store(!given, std::sync::atomic::Ordering::Relaxed);
            *state() = Some(State::with(taken));
            // Of one that is taken the preflight has spoken, and [`restore`] will.
            if !given {
                eprintln!(
                    "optical restore : ON by default for pixel-shift stacks with colour carry (to be \
                     confirmed on a second subject; {ENV}=off disables it)"
                );
            }
            return Ok(Some(Active));
        }
        None => {
            ensure!(
                taken.is_none(),
                "{from}: this render does not restore, so there is nothing to take one for"
            );
            return Ok(None);
        }
    }
    sigma_t()?;
    Detail::from_env()?;
    cutoff_override()?;
    short_rules::check()?;
    ensure!(opts.demosaic, "{ENV}=on needs --demosaic");
    ensure!(
        strehl_core::restore::gain_cap_from_env().is_none(),
        "{ENV}=on cannot combine with STREHL_RESTORE (the gather-kernel restoration)"
    );
    ensure!(
        opts.region_recipe.is_none(),
        "{ENV}=on cannot combine with region repair (the repair rewrites the full stack but not \
         its halves)"
    );
    *state() = Some(State::with(taken));
    Ok(Some(Active))
}

/// Whether the render after the lateral-colour preview will restore, as
/// [`activate_if_requested`] decides it there (without its messages): for
/// predicting its reference crops in the preview. The colour carry is not
/// asked: the preview runs before it is switched on. A wrong answer costs
/// only a prediction nobody uses.
pub(super) fn would_activate(opts: &MergeOptions, temporal_active: bool) -> bool {
    match setting() {
        Ok(Some(true)) => true,
        Ok(None) => {
            crate::pixel_shift_cmd::assembly_requested()
                && opts.demosaic
                && opts.region_recipe.is_none()
                && strehl_core::restore::gain_cap_from_env().is_none()
                && !temporal_active
        }
        _ => false,
    }
}

/// Choose the spectrum tiles from the depth measurement: `depth` is the
/// finest band's focus plane per cell, `confident` whether the cell showed a
/// confident peak, on a `cw x ch` grid of `cell` plane px over a `w x h`
/// plane; `folded` marks the frames the fold will take (placed by the
/// alignment and kept by `STREHL_FRAME_PARITY`).
pub(super) fn plan_tiles(
    w: usize,
    h: usize,
    cw: usize,
    cell: usize,
    depth: &[f32],
    confident: &[bool],
    folded: &[bool],
) {
    let mut guard = state();
    let Some(st) = guard.as_mut() else { return };
    let per = TP / cell;
    // The planner's view of each tile is kept for the probe and for
    // `gear_rules::BLEND_ENV`'s log.
    let probing = gear_probe::probe_path().is_some() || gear_rules::blend_one().unwrap_or(false);
    let mut found: Vec<(f64, Tile)> = Vec::new();
    // `STREHL_RESTORE_PLAN_LOG=1` (lane gate-windows): the margin, tiles a
    // few confident cells short of half.
    let mut short: Vec<(usize, usize, usize)> = Vec::new();
    for ty in 1..(h / TP).saturating_sub(1) {
        for tx in 1..(w / TP).saturating_sub(1) {
            let (x0, y0) = (tx * TP, ty * TP);
            let mut d = Vec::with_capacity(per * per);
            let mut good = 0usize;
            for cy in y0 / cell..y0 / cell + per {
                for cx in x0 / cell..x0 / cell + per {
                    if confident[cy * cw + cx] {
                        good += 1;
                        d.push(depth[cy * cw + cx]);
                    }
                }
            }
            if good * 2 < per * per {
                if (good + 4) * 2 >= per * per {
                    short.push((x0, y0, good));
                }
                continue;
            }
            d.sort_by(f32::total_cmp);
            let focus = d[d.len() / 2];
            // The nearest folded frame, then the next nearest.
            let nearest = |exclude: Option<usize>| {
                (0..folded.len())
                    .filter(|&k| folded[k] && Some(k) != exclude)
                    .min_by(|&a, &b| {
                        (a as f32 - focus)
                            .abs()
                            .total_cmp(&(b as f32 - focus).abs())
                    })
            };
            let Some(a) = nearest(None) else { continue };
            let Some(b) = nearest(Some(a)) else { continue };
            // Too far from focus to stand for the in-focus image.
            if (a as f32 - focus).abs() > 2.0 || (b as f32 - focus).abs() > 3.0 {
                continue;
            }
            if probing {
                st.probe_meta
                    .insert((x0, y0), gear_probe::meta(good, per * per, &d));
            }
            found.push((
                good as f64 / (per * per) as f64,
                Tile {
                    x0,
                    y0,
                    frames: [a, b],
                    reference: [None, None],
                    refused_hot: false,
                },
            ));
        }
    }
    found.sort_by(|a, b| b.0.total_cmp(&a.0));
    found.truncate(MAX_TILES);
    if std::env::var(PLAN_LOG_ENV).is_ok_and(|v| v.trim() == "1") {
        let cells = |n: f64| (n * (per * per) as f64).round() as usize;
        eprintln!(
            "optical restore : planner: {} tiles at or over half their {} cells confident; planned \
             tiles' confident cells {}; tiles up to 4 cells short of half {}",
            found.len(),
            per * per,
            found
                .iter()
                .map(|(g, t)| format!("({},{})c{}", t.x0, t.y0, cells(*g)))
                .collect::<Vec<_>>()
                .join(" "),
            short
                .iter()
                .map(|(x, y, g)| format!("({x},{y})c{g}"))
                .collect::<Vec<_>>()
                .join(" ")
        );
    }
    st.width = w;
    st.tiles = found.into_iter().map(|(_, t)| t).collect();
}

/// `STREHL_REFERENCE_CAPTURE=off`: no reference crops captured during the
/// fold; every planned tile's frames are gathered again after it (Q2).
pub(super) const CAPTURE_ENV: &str = "STREHL_REFERENCE_CAPTURE";
/// `STREHL_CAPTURE_CHECK=1`: capture, gather every planned tile again as
/// well, and fail the render unless each captured crop it uses equals the
/// gathered one bit for bit.
pub(super) const CAPTURE_CHECK_ENV: &str = "STREHL_CAPTURE_CHECK";
/// Frames captured either side of a tile's predicted focus. MEASURED on the
/// scarab stack (`experiments/a7cr-stacking-performance-2026-11-18/evidence/
/// q18-hit-rate.txt`): the preview's prediction is within 2.6 frames of the
/// plan's focus for every tile it predicts; three frames either side held
/// both reference frames for 186 of the 200 planned tiles.
const CAPTURE_RADIUS: f32 = 3.0;
/// Under [`PREDICT_ENV`] `cool`: frames captured before and after a tile's
/// predicted focus. MEASURED 2026-12-07 (perf lane): on the green scarab the
/// plan's reference frames lie a median 3 frames after the preview's focus
/// (p95 7), on the butterfly f/8 a median 0 (p5 -1, p95 1).
const CAPTURE_BEFORE: f32 = 3.0;
const CAPTURE_AFTER: f32 = 6.0;
/// Under [`PREDICT_ENV`] `cool`: at most this many predicted tiles (ten crops
/// each, 888 KB a crop at 12 planes: about 2.2 GB of host memory, what the
/// butterfly's `confident` prediction held).
const MAX_PREDICTED: usize = 250;

/// `STREHL_REFERENCE_PREDICT` (perf lane, 2026-12-07; default `cool`): which
/// tiles the preview predicts for capture. `confident`, as before: the tiles
/// most of whose cells show a confident peak in the preview's coarse depth
/// map, [`CAPTURE_RADIUS`] frames either side of its focus. The restoration
/// uses only planned tiles not near clipping, and on the butterfly f/8 most of
/// those had no confident preview peak (44 of 106 of their crops captured).
/// `cool`: every tile, at the preview's filled focus, unless it is near
/// clipping in the preview's own merged planes ([`keep_cool_predictions`]),
/// [`CAPTURE_BEFORE`] to [`CAPTURE_AFTER`] frames about it. Either way a
/// planned crop not captured is gathered after the fold, from the same
/// samples: the choice moves time and memory, never a pixel.
pub(super) const PREDICT_ENV: &str = "STREHL_REFERENCE_PREDICT";

fn predict_cool() -> Result<bool> {
    match std::env::var(PREDICT_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(PREDICT_ENV),
        Ok(v) => match v.trim() {
            "" | "cool" => Ok(true),
            "confident" => Ok(false),
            other => anyhow::bail!("{PREDICT_ENV}={other:?} is not cool or confident"),
        },
    }
}

/// Round-2 performance plan stage Q18. The tiles' reference frames are known
/// only after the fold (from its depth energies), and gathering them again
/// then cost about 3 s of every render (153 frames read and decoded over the
/// tiles' rows). The preview, folded first from every eighth plane, measures
/// a coarse depth map of its own: each candidate tile's focus to about a
/// frame, though not which tiles the plan will rank highest. So every
/// candidate is cropped from the frames near its predicted focus as the
/// fold gathers them (`GpuFold::add_staged_keeping_luma_cropped`, copies of
/// the gathered planes), and the plan takes what was captured; a tile whose
/// frame was not captured is gathered again as before. The crops are the
/// fold's own planes, which the gather after the fold reproduces bit for bit
/// (`STREHL_CAPTURE_CHECK`), so the photograph cannot change.
static PREDICTION: Mutex<Vec<((usize, usize), f32)>> = Mutex::new(Vec::new());

pub(super) fn capture_enabled() -> Result<bool> {
    predict_cool()?;
    match std::env::var(CAPTURE_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(CAPTURE_ENV),
        Ok(v) => match v.trim() {
            "" | "on" | "1" => Ok(true),
            "off" | "0" => Ok(false),
            other => anyhow::bail!("{CAPTURE_ENV}={other:?} is not on or off"),
        },
    }
}

fn capture_check() -> bool {
    std::env::var(CAPTURE_CHECK_ENV).is_ok_and(|v| v.trim() == "1")
}

pub(super) fn clear_prediction() {
    PREDICTION.lock().unwrap_or_else(|e| e.into_inner()).clear();
}

/// Lane gate-windows, rule 51: with no preview pass (its refinement kept
/// from an earlier render) but a member-1 plan kept, the crops to capture
/// are known exactly: each planned tile at its two reference frames (the
/// earlier of them as the tile's focus, so both lie in the capture window).
/// Nothing is installed when a preview predicted, or capture is off.
/// Returns how many tiles.
pub(super) fn predict_plan(tiles: &[(usize, usize, [usize; 2])]) -> usize {
    if !capture_enabled().unwrap_or(false) {
        return 0;
    }
    let mut p = PREDICTION.lock().unwrap_or_else(|e| e.into_inner());
    if !p.is_empty() {
        return 0;
    }
    p.extend(
        tiles
            .iter()
            .map(|&(x0, y0, [a, b])| ((x0, y0), a.min(b) as f32)),
    );
    p.len()
}

/// Keep the preview's candidate tiles and their focus (frame units of the
/// whole stack): every tile [`plan_tiles`] could choose from this depth
/// map. Returns how many.
pub(super) fn predict(
    w: usize,
    h: usize,
    cw: usize,
    cell: usize,
    depth: &[f32],
    confident: &[bool],
) -> usize {
    let per = TP / cell;
    // `cool`: every tile, at the filled depth map's focus.
    let every = predict_cool().unwrap_or(false);
    let mut found = Vec::new();
    for ty in 1..(h / TP).saturating_sub(1) {
        for tx in 1..(w / TP).saturating_sub(1) {
            let (x0, y0) = (tx * TP, ty * TP);
            let mut d = Vec::with_capacity(per * per);
            let mut sure = 0usize;
            for cy in y0 / cell..y0 / cell + per {
                for cx in x0 / cell..x0 / cell + per {
                    sure += usize::from(confident[cy * cw + cx]);
                    if every || confident[cy * cw + cx] {
                        d.push(depth[cy * cw + cx]);
                    }
                }
            }
            if d.len() * 2 < per * per {
                continue;
            }
            d.sort_by(f32::total_cmp);
            found.push((sure, ((x0, y0), d[d.len() / 2])));
        }
    }
    // `cool`: most confident first, in grid order among equals, as the plan
    // ranks its tiles ([`plan_tiles`]); [`keep_cool_predictions`] keeps the
    // first [`MAX_PREDICTED`] that are not near clipping.
    if every {
        found.sort_by_key(|a| std::cmp::Reverse(a.0));
    }
    let n = found.len();
    *PREDICTION.lock().unwrap_or_else(|e| e.into_inner()) =
        found.into_iter().map(|(_, p)| p).collect();
    n
}

/// The crops' side and the tile cores frame `index` is captured for: the
/// predicted tiles whose focus is within [`CAPTURE_RADIUS`] of it. Empty
/// unless this render restores and capture is on.
pub(super) fn capture_windows(index: usize) -> Vec<(usize, usize)> {
    if !active() {
        return Vec::new();
    }
    let (before, after) = if predict_cool().unwrap_or(false) {
        (CAPTURE_BEFORE, CAPTURE_AFTER)
    } else {
        (CAPTURE_RADIUS, CAPTURE_RADIUS)
    };
    PREDICTION
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .filter(|(_, focus)| {
            let d = index as f32 - focus.round();
            d >= -before && d <= after
        })
        .map(|&(at, _)| at)
        .collect()
}

/// Under [`PREDICT_ENV`] `cool`, in the lateral-colour preview after its
/// collapse: drop the predicted tiles near clipping in the preview's merged
/// `planes` (rows of `w`, the analysis grid both passes share), as
/// [`restore`] tests the render's. A tile hot there is likely hot in the
/// render, which the restoration refuses; one predicted wrongly either way
/// costs time or memory only.
pub(super) fn keep_cool_predictions(planes: &[Vec<f32>], w: usize, range: f32) -> Result<()> {
    if !predict_cool()? {
        return Ok(());
    }
    let mut p = PREDICTION.lock().unwrap_or_else(|e| e.into_inner());
    if p.is_empty() {
        return Ok(());
    }
    ensure!(
        w > 0 && planes.iter().all(|q| q.len() % w == 0),
        "reference crops: the preview's planes do not match its grid"
    );
    // A prediction's frames: its focus to one frame past a planned tile's
    // reach either side (the preview's focus is good to about a frame).
    let tiles: Vec<ClipTile> = p
        .iter()
        .map(|&(o, focus)| {
            let f = focus.round().max(0.0) as usize;
            (
                o,
                (f.saturating_sub(BLOCK_RADIUS + 1), f + BLOCK_RADIUS + 1),
            )
        })
        .collect();
    let clip = near_clip(planes, w, range, &tiles)?;
    let before = p.len();
    let mut k = 0;
    p.retain(|&((x0, y0), _)| {
        k += 1;
        !clipped(planes, w, clip[k - 1], x0, y0)
    });
    let cool = p.len();
    p.truncate(MAX_PREDICTED);
    eprintln!(
        "reference crops : {} of the {before} predicted tiles kept ({cool} not near clipping in \
         the preview, at most {MAX_PREDICTED}; {PREDICT_ENV}=confident predicts as before)",
        p.len()
    );
    Ok(())
}

/// A crop's corner for the tile core at `at`, and its side.
pub(super) fn crop_window(at: (usize, usize)) -> (usize, usize, usize) {
    (at.0 - MARGIN, at.1 - MARGIN, SIDE)
}

/// Keep frame `index`'s crops for `tiles` (cores, in the order captured):
/// `data` holds them window by window, plane by plane, rows of `SIDE`.
pub(super) fn capture(
    index: usize,
    tiles: &[(usize, usize)],
    data: &[f32],
    planes: usize,
) -> Result<()> {
    let per = SIDE * SIDE;
    ensure!(
        data.len() == tiles.len() * planes * per,
        "captured crops for frame {index}: {} values for {} windows",
        data.len(),
        tiles.len()
    );
    let mut guard = state();
    let Some(st) = guard.as_mut() else {
        return Ok(());
    };
    for (k, &at) in tiles.iter().enumerate() {
        let crop: Vec<Vec<f32>> = (0..planes)
            .map(|c| data[(k * planes + c) * per..(k * planes + c + 1) * per].to_vec())
            .collect();
        st.captured.insert((index, at), crop);
    }
    Ok(())
}

/// After [`plan_tiles`]: give each planned tile the crops captured for its
/// frames, and drop the rest. Returns (reference crops taken, crops
/// captured). Under [`CAPTURE_CHECK_ENV`] nothing is taken: the crops are
/// kept for [`observe`] to compare with the gathered ones.
pub(super) fn use_captured() -> (usize, usize) {
    let mut guard = state();
    let Some(st) = guard.as_mut() else {
        return (0, 0);
    };
    let captured = st.captured.len();
    if capture_check() {
        return (0, captured);
    }
    let mut taken = 0;
    for t in &mut st.tiles {
        for slot in 0..2 {
            if let Some(crop) = st.captured.remove(&(t.frames[slot], (t.x0, t.y0))) {
                t.reference[slot] = Some(crop);
                taken += 1;
            }
        }
    }
    st.captured.clear();
    (taken, captured)
}

/// Under [`CAPTURE_CHECK_ENV`]: how many captured crops [`observe`] found
/// equal to the gathered ones (any difference fails the render there).
static CHECKED: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

pub(super) fn take_checked() -> usize {
    CHECKED.swap(0, std::sync::atomic::Ordering::Relaxed)
}

/// Mark the planned tiles [`restore`] will refuse as near clipping: any
/// sample of the final merged `planes` (analysis plane, the restoration's
/// grid) over [`CLIP_FRACTION`] of `range` in the tile's crop, the test
/// `restore` applies to the same planes. Their reference frames are then not
/// gathered. Not under `capped` tiles (a hot tile may be kept), the dump (it
/// records every tile) or the capture check (it compares every capture).
pub(super) fn refuse_hot_tiles(planes: &[Vec<f32>], range: f32) -> Result<()> {
    refuse_hot_tiles_with(planes, range, member_fallback()?)
}

/// [`refuse_hot_tiles`] with [`MEMBER_FALLBACK_ENV`] given.
fn refuse_hot_tiles_with(planes: &[Vec<f32>], range: f32, fallback: bool) -> Result<()> {
    refuse_hot_tiles_in(planes, range, fallback)?;
    // `STREHL_RESTORE_PLAN_LOG=1` (a diagnostic, lane gate-windows): the
    // plan this render restores with.
    if std::env::var(PLAN_LOG_ENV).is_ok_and(|v| v.trim() == "1")
        && let Some(st) = state().as_ref()
    {
        eprintln!(
            "optical restore : this render's plan: {} tiles, {} near clipping; tiles {}",
            st.tiles.len(),
            st.tiles.iter().filter(|t| t.refused_hot).count(),
            plan_words(&st.tiles)
        );
    }
    Ok(())
}

/// `STREHL_RESTORE_PLAN_LOG=1`: log the restoration's plan (lane gate-windows).
pub(super) const PLAN_LOG_ENV: &str = "STREHL_RESTORE_PLAN_LOG";

/// A plan's tiles as the log gives them: `(x0,y0)f<frame>-<frame>`, `h` when
/// refused near clipping.
fn plan_words(tiles: &[Tile]) -> String {
    tiles
        .iter()
        .map(|t| {
            format!(
                "({},{})f{}-{}{}",
                t.x0,
                t.y0,
                t.frames[0],
                t.frames[1],
                if t.refused_hot { "h" } else { "" }
            )
        })
        .collect::<Vec<_>>()
        .join(" ")
}

fn refuse_hot_tiles_in(planes: &[Vec<f32>], range: f32, fallback: bool) -> Result<()> {
    // Lane gate-windows, round 5: under windows-first the verdicts are
    // member 1's, at the base exposure's range (member 1 holds no fused
    // highlight above its own clip, so no fused ceiling applies).
    let mut judged_by_member = false;
    if let Some(f) = fixed().as_ref() {
        let mut guard = state();
        let Some(st) = guard.as_mut() else {
            return Ok(());
        };
        let clip = CLIP_FRACTION * range;
        for t in st.tiles.iter_mut() {
            t.refused_hot = member_hot(f, t, clip);
        }
        let hot = st.tiles.iter().filter(|t| t.refused_hot).count();
        let cool = st.tiles.len() - hot;
        eprintln!(
            "reference tiles : member-1 plan: {hot} of {} planned tiles near clipping in member 1 \
             of their reference frames (over {CLIP_FRACTION} of the base's range); the restoration \
             refuses them",
            st.tiles.len()
        );
        // Lane restore-plan: too few cool tiles left to measure; judge the
        // same tiles on the merged planes, as the witness path does, when
        // that leaves enough to measure. Otherwise the stack is short either
        // way and member 1's verdicts stand, so it renders as before.
        let merged_cool = if fallback && cool < MIN_TILES {
            let w = st.width;
            if w > 0 && planes.iter().all(|p| p.len() % w == 0) {
                let tiles: Vec<ClipTile> = st.tiles.iter().map(clip_tile).collect();
                let clip = near_clip(planes, w, range, &tiles)?;
                st.tiles
                    .iter()
                    .zip(&clip)
                    .filter(|&(t, &c)| !clipped(planes, w, c, t.x0, t.y0))
                    .count()
            } else {
                0
            }
        } else {
            0
        };
        if fallback && cool < MIN_TILES && merged_cool >= MIN_TILES {
            for t in st.tiles.iter_mut() {
                t.refused_hot = false;
            }
            eprintln!(
                "reference tiles : only {cool} cool in member 1, fewer than the {MIN_TILES} the \
                 cutoff fit needs, and {merged_cool} in the merged planes: judged on the merged \
                 planes instead, as the witness gate does ({MEMBER_FALLBACK_ENV}=off keeps member \
                 1's verdicts)"
            );
        } else {
            if fallback && cool < MIN_TILES {
                eprintln!(
                    "reference tiles : only {cool} cool in member 1 and {merged_cool} in the merged \
                     planes, fewer than {MIN_TILES} either way: member 1's verdicts kept"
                );
            }
            judged_by_member = true;
        }
    }
    if judged_by_member {
        return Ok(());
    }
    // The member-1 plan gave way (lane restore-plan): the restoration's own
    // per-tile test then reads the merged planes too.
    *fixed() = None;
    if tiles_capped()? || std::env::var_os(DUMP_ENV).is_some() || capture_check() {
        return Ok(());
    }
    let mut guard = state();
    let Some(st) = guard.as_mut() else {
        return Ok(());
    };
    let w = st.width;
    ensure!(
        w > 0 && planes.iter().all(|p| p.len() % w == 0),
        "optical restoration: the merged planes do not match the planned grid"
    );
    let tiles: Vec<ClipTile> = st.tiles.iter().map(clip_tile).collect();
    let clip = near_clip(planes, w, range, &tiles)?;
    for (t, &c) in st.tiles.iter_mut().zip(&clip) {
        t.refused_hot = clipped(planes, w, c, t.x0, t.y0);
    }
    let hot = st.tiles.iter().filter(|t| t.refused_hot).count();
    let base = CLIP_FRACTION * range;
    let raised = clip.iter().copied().fold(base, f32::max) / base;
    if raised > 1.0 {
        let held = clip.iter().filter(|&&c| c <= base).count();
        eprintln!(
            "reference tiles : near clipping = over {CLIP_FRACTION} of a fused exposure's ceiling, \
             x{raised:.2} the base's range{} ({CLIP_ENV}=base tests the base's)",
            if held > 0 {
                format!(
                    "; {held} tiles beside a plane left on the base exposure alone tested at the \
                     base's"
                )
            } else {
                String::new()
            }
        );
    }
    if hot > 0 {
        eprintln!(
            "reference tiles : {hot} of {} planned tiles near clipping in the merged planes; the \
             restoration refuses them, so their reference frames are not gathered",
            st.tiles.len()
        );
    }
    Ok(())
}

/// Any sample of `planes` (rows of `w`) over `clip` in the crop about the
/// tile core at (`x0`, `y0`).
fn clipped(planes: &[Vec<f32>], w: usize, clip: f32, x0: usize, y0: usize) -> bool {
    planes.iter().any(|p| {
        (y0 - MARGIN..y0 + TP + MARGIN).any(|y| {
            p[y * w + x0 - MARGIN..y * w + x0 + TP + MARGIN]
                .iter()
                .any(|v| *v > clip)
        })
    })
}

/// The frames the planned tiles take their reference planes from, each once
/// in index order, with the analysis-plane rows and columns [`observe`]
/// crops from that frame for them (one pair per tile).
pub(super) fn reference_windows() -> Vec<(usize, Vec<Window>)> {
    let guard = state();
    let Some(st) = guard.as_ref() else {
        return Vec::new();
    };
    let mut by_frame: std::collections::BTreeMap<usize, Vec<Window>> = Default::default();
    // A tile refused near clipping ([`refuse_hot_tiles`]) needs no references.
    for t in st.tiles.iter().filter(|t| !t.refused_hot) {
        // A crop captured during the fold ([`use_captured`]) is not gathered.
        for (&k, _) in t
            .frames
            .iter()
            .zip(&t.reference)
            .filter(|(_, r)| r.is_none())
        {
            by_frame.entry(k).or_default().push(Window {
                rows: t.y0 - MARGIN..t.y0 + TP + MARGIN,
                cols: t.x0 - MARGIN..t.x0 + TP + MARGIN,
            });
        }
    }
    by_frame.into_iter().collect()
}

/// One tile's crop, analysis-plane rows and columns.
pub(super) struct Window {
    pub rows: std::ops::Range<usize>,
    pub cols: std::ops::Range<usize>,
}

/// The crops [`observe`] would keep from frame `index`'s planes, in tile
/// order (for checking a cheaper preparation against a full one).
pub(super) fn crops_of(index: usize, planes: &[Vec<f32>]) -> Vec<Vec<Vec<f32>>> {
    let guard = state();
    let Some(st) = guard.as_ref() else {
        return Vec::new();
    };
    // A slot a capture filled was not gathered: its window may not be.
    st.tiles
        .iter()
        .filter(|t| {
            !t.refused_hot
                && t.frames
                    .iter()
                    .zip(&t.reference)
                    .any(|(&k, r)| k == index && r.is_none())
        })
        .map(|t| crop(planes, st.width, t.x0, t.y0))
        .collect()
}

/// Keep frame `index`'s prepared planes on the tiles whose reference it is.
pub(super) fn observe(index: usize, planes: &[Vec<f32>]) {
    let mut guard = state();
    let Some(st) = guard.as_mut() else { return };
    let w = st.width;
    let check = capture_check();
    for t in st.tiles.iter_mut().filter(|t| !t.refused_hot) {
        let Some(slot) = t.frames.iter().position(|&k| k == index) else {
            continue;
        };
        // Filled from a crop captured during the fold (`use_captured`):
        // this frame was gathered for other tiles, and only over theirs.
        if t.reference[slot].is_some() {
            continue;
        }
        let gathered = crop(planes, w, t.x0, t.y0);
        if check && let Some(captured) = st.captured.get(&(index, (t.x0, t.y0))) {
            let same = captured.len() == gathered.len()
                && captured
                    .iter()
                    .flatten()
                    .zip(gathered.iter().flatten())
                    .all(|(a, b)| a.to_bits() == b.to_bits())
                && captured
                    .iter()
                    .map(Vec::len)
                    .eq(gathered.iter().map(Vec::len));
            if same {
                CHECKED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            } else {
                CHECK_FAILED
                    .lock()
                    .unwrap_or_else(|e| e.into_inner())
                    .get_or_insert(format!(
                        "{CAPTURE_CHECK_ENV}: frame {index}'s crop captured for the tile at {:?} \
                         differs from the gathered one",
                        (t.x0, t.y0)
                    ));
            }
        }
        t.reference[slot] = Some(gathered);
    }
}

static CHECK_FAILED: Mutex<Option<String>> = Mutex::new(None);

/// Under [`CAPTURE_CHECK_ENV`]: fail if any captured crop differed, else
/// drop the captured crops (the gathered ones are in use).
pub(super) fn capture_verdict() -> Result<()> {
    if let Some(why) = CHECK_FAILED
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .take()
    {
        anyhow::bail!(why);
    }
    if let Some(st) = state().as_mut() {
        st.captured.clear();
    }
    Ok(())
}

fn crop(planes: &[Vec<f32>], w: usize, x0: usize, y0: usize) -> Vec<Vec<f32>> {
    planes
        .iter()
        .map(|p| {
            let mut out = Vec::with_capacity(SIDE * SIDE);
            for y in y0 - MARGIN..y0 + TP + MARGIN {
                out.extend_from_slice(&p[y * w + x0 - MARGIN..y * w + x0 + TP + MARGIN]);
            }
            out
        })
        .collect()
}

/// `STREHL_RESTORE_DEVICE=off`: the restoration's convolutions on the CPU
/// (`core::convolve`) rather than the device (`strehl_gpu::convolve`, the
/// same operations in the same order; round-2 plan stage Q8).
pub(super) const RESTORE_DEVICE_ENV: &str = "STREHL_RESTORE_DEVICE";

/// `STREHL_RESTORE_CHECK=1`: every device convolution is also run on the
/// CPU and the render fails unless the two are bit-identical.
pub(super) const RESTORE_CHECK_ENV: &str = "STREHL_RESTORE_CHECK";

/// `core::convolve`, on the device when there is one (and it has not been
/// switched off), else on the CPU; the same bits either way (with
/// [`RESTORE_CHECK_ENV`], checked).
fn convolve(src: &[f32], w: usize, h: usize, k: &core::Kernel) -> Result<Vec<f32>> {
    #[cfg(feature = "gpu")]
    if !restore_device_off_from(super::env_switch(RESTORE_DEVICE_ENV)?.as_deref())?
        && std::env::var(super::GPU_FOLD_ENV).map_or(true, |v| v.trim() != "off")
        && let Some(out) = device_or_say(strehl_gpu::convolve(src, w, h, k.radius, &k.taps))
    {
        if std::env::var(RESTORE_CHECK_ENV).is_ok_and(|v| v.trim() == "1") {
            let cpu = core::convolve(src, w, h, k);
            ensure!(
                cpu.iter()
                    .zip(&out)
                    .all(|(a, b)| a.to_bits() == b.to_bits()),
                "{RESTORE_CHECK_ENV}: the device convolution differs from the CPU's"
            );
            eprintln!(
                "optical restore : device convolution checked bit for bit ({RESTORE_CHECK_ENV})"
            );
        }
        return Ok(out);
    }
    Ok(core::convolve(src, w, h, k))
}

/// The device's result, or `None` after saying why the CPU runs instead
/// (once a process; survey 2, E11: the fallback was silent). The CPU gives
/// the same bits, so only the time differs.
#[cfg(feature = "gpu")]
fn device_or_say<T, E: std::fmt::Display>(result: std::result::Result<T, E>) -> Option<T> {
    static SAID: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    match result {
        Ok(v) => Some(v),
        Err(e) => {
            if !SAID.swap(true, std::sync::atomic::Ordering::Relaxed) {
                eprintln!(
                    "optical restore : the device convolution failed ({e}); the CPU convolves instead (the same bits, slower)"
                );
            }
            None
        }
    }
}

/// [`RESTORE_DEVICE_ENV`] keeps the convolutions on the CPU: `off` does;
/// unset, empty, `on` or `1` use the device; anything else is refused rather
/// than read as the default (review item I4).
#[cfg_attr(not(feature = "gpu"), allow(dead_code))]
fn restore_device_off_from(v: Option<&str>) -> Result<bool> {
    match v.map(str::trim) {
        None | Some("" | "on" | "1") => Ok(false),
        Some("off") => Ok(true),
        Some(other) => anyhow::bail!("{RESTORE_DEVICE_ENV}={other:?} is not on or off"),
    }
}

/// Keep the two finished half-stacks (odd and even frames).
pub(super) fn stash_halves(a: Vec<Vec<f32>>, b: Vec<Vec<f32>>) {
    if let Some(st) = state().as_mut() {
        st.halves = Some([a, b]);
    }
}

/// How the write normalises a black-subtracted plane value: per channel
/// white balance, exposure gain and range.
#[derive(Clone, Copy)]
pub(super) struct Norm {
    pub gains: [f32; 3],
    pub exposure: f32,
    pub range: f32,
    /// The raw container maximum, black-subtracted DN: where a sample is
    /// pinned (16383 - black on the A7CR; not the white level, which bounds
    /// the noise model's calibrated range).
    pub pin: f32,
}

impl Norm {
    fn scale(&self, c: usize) -> f32 {
        self.gains[c] * self.exposure / self.range
    }
}

fn channel_of(p: usize, planes: usize) -> usize {
    if planes == BAND_PLANES {
        [0, 1, 1, 2][p]
    } else {
        colour_carry::plane_channel(p)
    }
}

/// A crop (`SIDE x SIDE` plane px, every plane) developed to linear RGB as
/// the output is, its `TILE x TILE` core returned per channel.
fn tile_rgb(crop: &[Vec<f32>], norm: Norm) -> [Vec<f32>; 3] {
    let n = crop.len();
    let planes: Vec<Vec<f32>> = crop
        .iter()
        .enumerate()
        .map(|(p, v)| {
            let s = norm.scale(channel_of(p, n));
            v.iter().map(|x| x.max(0.0) * s).collect()
        })
        .collect();
    let full = 2 * SIDE;
    let mut rgb = [
        vec![0f32; full * full],
        vec![0f32; full * full],
        vec![0f32; full * full],
    ];
    if n == BAND_PLANES {
        let mut mosaic = vec![0f32; full * full];
        for py in 0..SIDE {
            for px in 0..SIDE {
                let i = py * SIDE + px;
                for (p, (dx, dy)) in BAND_PLANE_OFFSETS.iter().enumerate() {
                    mosaic[(2 * py + dy) * full + 2 * px + dx] = planes[p][i];
                }
            }
        }
        let m = strehl_core::demosaic::Mosaic {
            data: &mosaic,
            width: full,
            height: full,
        };
        let [r, g, b] = &mut rgb;
        for (y, ((rr, gg), bb)) in r
            .chunks_mut(full)
            .zip(g.chunks_mut(full))
            .zip(b.chunks_mut(full))
            .enumerate()
        {
            strehl_core::demosaic::demosaic_row_planar(&m, y, rr, gg, bb);
        }
    } else {
        // As carried: the restoration runs before the chroma smoothing.
        let inter = colour_carry::interleave(&planes, SIDE, SIDE);
        for (i, px) in inter.as_chunks::<3>().0.iter().enumerate() {
            for (c, v) in px.iter().enumerate() {
                rgb[c][i] = *v;
            }
        }
    }
    let o = 2 * MARGIN;
    rgb.map(|plane| {
        let mut core_px = Vec::with_capacity(core::TILE * core::TILE);
        for y in o..o + core::TILE {
            core_px.extend_from_slice(&plane[y * full + o..y * full + o + core::TILE]);
        }
        core_px
    })
}

fn max_filter(v: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    let rows: Vec<f32> = (0..h)
        .into_par_iter()
        .flat_map_iter(|y| {
            let row = &v[y * w..(y + 1) * w];
            (0..w).map(move |x| {
                row[x.saturating_sub(r)..(x + r + 1).min(w)]
                    .iter()
                    .copied()
                    .fold(f32::MIN, f32::max)
            })
        })
        .collect();
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, o)| {
        for (x, o) in o.iter_mut().enumerate() {
            *o = (y.saturating_sub(r)..(y + r + 1).min(h))
                .map(|yy| rows[yy * w + x])
                .fold(f32::MIN, f32::max);
        }
    });
    out
}

/// The experiment record of each tile (`STREHL_OPTICAL_RESTORE_DUMP`): its
/// place, reference frames, whether the clipping test kept it out, the
/// brightest sample of the merged planes and of each reference crop over the
/// black-to-white range (per plane), and its own radial spectra per channel
/// (halves and reference, signal and noise). Nothing here reaches the image.
fn tile_records(
    tiles: &[(UsableTile<'_>, bool)],
    ha: &[Vec<f32>],
    hb: &[Vec<f32>],
    merged: &[Vec<f32>],
    gw: usize,
    norm: Norm,
) -> Vec<serde_json::Value> {
    let binner = core::SpectrumSum::new();
    let peak = |planes: &[Vec<f32>]| -> Vec<f32> {
        planes
            .iter()
            .map(|p| p.iter().copied().fold(f32::MIN, f32::max) / norm.range)
            .collect()
    };
    let over = |planes: &[Vec<f32>], f: f32| -> usize {
        planes
            .iter()
            .map(|p| p.iter().filter(|v| **v > f * norm.range).count())
            .sum()
    };
    tiles
        .par_iter()
        .map(|((t, r0, r1), is_hot)| {
            let a = tile_rgb(&crop(ha, gw, t.x0, t.y0), norm);
            let b = tile_rgb(&crop(hb, gw, t.x0, t.y0), norm);
            let ra = tile_rgb(r0, norm);
            let rb = tile_rgb(r1, norm);
            let channels: Vec<serde_json::Value> = (0..3)
                .map(|c| {
                    let own = binner.radial_terms(&binner.pair_terms(&a[c], &b[c]));
                    let ref_terms = binner.pair_terms(&ra[c], &rb[c]);
                    let reference = binner.radial_terms(&ref_terms);
                    // Survey 2, A15: the reference signal by direction sector
                    // (0, 45, 90, 135 degrees; `SpectrumSum::sector_terms`).
                    let by_sector = binner.sector_terms(&ref_terms);
                    serde_json::json!({
                        "out_signal": own.signal, "out_noise": own.noise,
                        "ref_signal": reference.signal, "ref_noise": reference.noise,
                        "ref_signal_sectors": by_sector.iter().map(|s| &s.signal).collect::<Vec<_>>(),
                        "ref_noise_sectors": by_sector.iter().map(|s| &s.noise).collect::<Vec<_>>(),
                    })
                })
                .collect();
            let m = crop(merged, gw, t.x0, t.y0);
            serde_json::json!({
                "x0": t.x0, "y0": t.y0, "frames": t.frames, "hot": is_hot,
                "merged_peak": peak(&m), "ref_peak": [peak(r0), peak(r1)],
                "ref_over_half": over(r0, 0.5) + over(r1, 0.5),
                "ref_over_clip": over(r0, CLIP_FRACTION) + over(r1, CLIP_FRACTION),
                "channels": channels,
            })
        })
        .collect()
}

/// Restore `rgb` (interleaved linear camera RGB, `mw x mh`, normalised by
/// `norm`) in place. `merged` is the full stack's planes (black-subtracted
/// DN) on the `mw / 2 x mh / 2` quad grid, for the clipping guard. Returns
/// whether the measured chroma filter (`STREHL_CHROMA_FILTER=measured`) was
/// applied, in which case the write must not smooth the chroma again.
///
/// `extra`: rows of another interleaved image as wide as the picture,
/// starting at the picture's row given (the glint layer's, `glint_layer`),
/// filtered exactly as the picture is (the same kernels, glint split and
/// chroma filter), where [`Extra::wanted`] asks. The measurement reads only
/// the election.
pub(super) fn restore(
    rgb: &mut [f32],
    mw: usize,
    mh: usize,
    merged: &[Vec<f32>],
    norm: Norm,
    mut extra: Option<Extra<'_>>,
) -> Result<bool> {
    let started = Instant::now();
    // `STREHL_FOLD_TRACE=1`: the restoration's phases, timed.
    let trace = super::fold_trace::requested()?;
    let mut last = Instant::now();
    let mut phase = |name: &str| {
        if trace {
            eprintln!(
                "restore trace   : {name} {:.0} ms",
                last.elapsed().as_secs_f64() * 1e3
            );
        }
        last = Instant::now();
    };
    let given_sigma = sigma_t()?;
    let detail = Detail::from_env()?;
    let gather =
        gather_in_model()?.then(|| core::gather_table(strehl_core::align::Resampler::CatmullRom));
    let chroma = chroma_measured()? && merged.len() == colour_carry::PLANES;
    let st = state()
        .take()
        .context("optical restoration has no measurement")?;
    note_outcome(Outcome::NotApplied);
    match &st.given {
        Some(Outcome::Kernels(set)) => {
            ensure!(
                !chroma,
                "{CHROMA_ENV}=measured measures on the whole picture; with the kernels given nothing \
                 is measured"
            );
            note_outcome(Outcome::Kernels(set.clone()));
            let kernels = set.0.clone().map(|k| core::Kernel {
                radius: k.radius,
                taps: k.taps,
                band_error: 0.0,
                max_error: 0.0,
                delivered: 1.0,
            });
            filter_picture(
                rgb, mw, mh, merged, norm, &mut extra, &kernels, st.noise, false, &mut phase,
            )?;
            // Whoever handed a file in looks for its name here: an older build says nothing.
            let whose = match restore_from::taken()? {
                Some(taken) => format!(
                    "of {} ({}, sha256 {}; ",
                    taken.file.display(),
                    restore_from::ENV,
                    taken.sha
                ),
                None => "given (".to_owned(),
            };
            eprintln!(
                "optical restore : ON, with the kernels {whose}radius {}, {} and {} px); nothing \
                 measured here",
                kernels[0].radius, kernels[1].radius, kernels[2].radius
            );
            return Ok(false);
        }
        Some(Outcome::NotApplied | Outcome::Off) => {
            anyhow::bail!("the whole render wrote its picture unrestored")
        }
        None => {}
    }
    let [ha, hb] = st
        .halves
        .context("optical restoration: the fold kept no half-stacks")?;
    let (gw, gh) = (mw / 2, mh / 2);
    ensure!(
        st.width == gw && merged.iter().all(|p| p.len() == gw * gh),
        "optical restoration: the measured grid does not match the output"
    );
    let tiles: Vec<ClipTile> = st.tiles.iter().map(clip_tile).collect();
    let clip_of = near_clip(merged, gw, norm.range, &tiles)?;
    let mut out: [core::SpectrumSum; 3] = std::array::from_fn(|_| core::SpectrumSum::new());
    let mut refs: [core::SpectrumSum; 3] = std::array::from_fn(|_| core::SpectrumSum::new());
    // Red minus green and blue minus green, for the measured chroma filter.
    let mut diffs: [core::SpectrumSum; 2] = std::array::from_fn(|_| core::SpectrumSum::new());
    // The tiles used, decided in order as before; then each tile's spectra
    // transformed in parallel, a batch at a time (about 8 MB of terms per
    // tile), and added in tile order: every sum receives the same values in
    // the same order as adding tile by tile.
    let (mut no_ref, mut hot) = (0usize, 0usize);
    let mut usable: Vec<UsableTile<'_>> = Vec::new();
    // Under `STREHL_RESTORE_TILES=capped`, each usable tile's mask (`None`:
    // nothing masked).
    let capped = tiles_capped()?;
    let mut masks: Vec<Option<Vec<bool>>> = Vec::new();
    let mut rescued = 0usize;
    // Experiment record (`STREHL_OPTICAL_RESTORE_DUMP`): every tile with its
    // reference frames, near clipping or not, measured on its own.
    let dumping = std::env::var_os(DUMP_ENV).is_some();
    let mut per_tile: Vec<(UsableTile<'_>, bool)> = Vec::new();
    // Lane restore-gear's probe (`gear_probe`): each usable tile's own radial
    // spectra, in tile order. Nothing unless asked for.
    let probe = gear_probe::probe_path();
    let mut probe_tiles: Vec<serde_json::Value> = Vec::new();
    // `gear_rules::BLEND_ENV=one`: per tile, green's own and reference signal
    // in 0.10-0.20 cycles/px and its depth extent, for the log only.
    let one = gear_rules::blend_one()?;
    let mut blend_tiles: Vec<(f64, f64, f32)> = Vec::new();
    // Round 5 (`gear_rules::STORED_WHEN_SHORT_ENV`): each usable tile's green
    // reference power in the fit band, for the screen's effective tiles.
    let candidate = gear_rules::stored_when_short()?;
    // Lane qf-cutoff (`steady::ENV`): the screen is needed under it too.
    let steady_on = steady::on()?;
    let screening = candidate || steady_on;
    let mut fit_powers: Vec<f64> = Vec::new();
    // Lane gate-windows, round 5: on member 1's plan the near-clip verdicts
    // are member 1's (`refuse_hot_tiles`), not these planes'.
    let member = plan_fixed();
    for (t, &clip) in st.tiles.iter().zip(&clip_of) {
        let clipped = |planes: &[Vec<f32>], x0: usize, y0: usize| clipped(planes, gw, clip, x0, y0);
        // Refused near clipping before the write, on these planes: its
        // references were never gathered, and the test below would refuse it.
        if t.refused_hot {
            ensure!(
                member || clipped(merged, t.x0, t.y0),
                "optical restoration: a tile refused near clipping is not near clipping in the \
                 planes restored"
            );
            hot += 1;
            continue;
        }
        let [Some(r0), Some(r1)] = &t.reference else {
            no_ref += 1;
            continue;
        };
        let is_hot = !member && clipped(merged, t.x0, t.y0);
        if dumping {
            per_tile.push(((t, r0, r1), is_hot));
        }
        if is_hot {
            let mask = capped
                .then(|| {
                    let (a, b, m) = (
                        crop(&ha, gw, t.x0, t.y0),
                        crop(&hb, gw, t.x0, t.y0),
                        crop(merged, gw, t.x0, t.y0),
                    );
                    capped_mask(&[&a, &b, &m, r0, r1], clip)
                })
                .flatten();
            let Some(mask) = mask else {
                hot += 1;
                continue;
            };
            rescued += 1;
            masks.push(Some(mask));
            usable.push((t, r0, r1));
            continue;
        }
        masks.push(None);
        usable.push((t, r0, r1));
    }
    let used = usable.len();
    if capped {
        eprintln!(
            "optical restore : {rescued} tiles with glints kept for the response, their samples over \
             {CLIP_FRACTION} of range (grown {CAPPED_GUARD} px, at most {:.0} % of a tile) replaced by \
             each plane's median in all four images ({TILES_ENV}=capped)",
            100.0 * CAPPED_SHARE
        );
    }
    let tile_dump: Vec<serde_json::Value> = if dumping {
        tile_records(&per_tile, &ha, &hb, merged, gw, norm)
    } else {
        Vec::new()
    };
    const BATCH: usize = 32;
    for (batch, batch_masks) in usable.chunks(BATCH).zip(masks.chunks(BATCH)) {
        let terms: Vec<_> = batch
            .par_iter()
            .zip(batch_masks.par_iter())
            .map(|((t, r0, r1), mask)| {
                let mask = mask.as_deref();
                let a = tile_rgb(&masked(&crop(&ha, gw, t.x0, t.y0), mask), norm);
                let b = tile_rgb(&masked(&crop(&hb, gw, t.x0, t.y0), mask), norm);
                let ra = tile_rgb(&masked(r0, mask), norm);
                let rb = tile_rgb(&masked(r1, mask), norm);
                let own: Vec<_> = (0..3).map(|c| out[c].pair_terms(&a[c], &b[c])).collect();
                let reference: Vec<_> =
                    (0..3).map(|c| refs[c].pair_terms(&ra[c], &rb[c])).collect();
                let diff = |x: &[f32], g: &[f32]| -> Vec<f32> {
                    x.iter().zip(g).map(|(x, g)| x - g).collect()
                };
                let chroma_terms: Vec<_> = if chroma {
                    [0usize, 2]
                        .into_iter()
                        .enumerate()
                        .map(|(k, c)| diffs[k].pair_terms(&diff(&a[c], &a[1]), &diff(&b[c], &b[1])))
                        .collect()
                } else {
                    Vec::new()
                };
                let record = probe.is_some().then(|| {
                    let o: Vec<core::Spectrum> =
                        (0..3).map(|c| out[c].radial_terms(&own[c])).collect();
                    let r: Vec<core::Spectrum> = (0..3)
                        .map(|c| refs[c].radial_terms(&reference[c]))
                        .collect();
                    gear_probe::tile_json(t, st.probe_meta.get(&(t.x0, t.y0)), &o, &r)
                });
                let blend_tile = one.then(|| {
                    let band = |v: &[f64]| v[10..20].iter().sum::<f64>() / 10.0;
                    let o = out[1].radial_terms(&own[1]);
                    let r = refs[1].radial_terms(&reference[1]);
                    let extent = st
                        .probe_meta
                        .get(&(t.x0, t.y0))
                        .map_or(f32::NAN, |m| m.focus[2] - m.focus[0]);
                    (band(&o.signal), band(&r.signal), extent)
                });
                let fit_power = screening.then(|| {
                    let r = refs[1].radial_terms(&reference[1]);
                    r.signal[20..45].iter().sum::<f64>() / 25.0
                });
                (own, reference, chroma_terms, record, blend_tile, fit_power)
            })
            .collect();
        for (own, reference, chroma_terms, record, blend_tile, fit_power) in terms {
            if let Some(p) = fit_power {
                fit_powers.push(p);
            }
            if let Some(b) = blend_tile {
                blend_tiles.push(b);
            }
            for c in 0..3 {
                out[c].add_terms(&own[c]);
                refs[c].add_terms(&reference[c]);
            }
            for (k, t) in chroma_terms.iter().enumerate() {
                diffs[k].add_terms(t);
            }
            if let Some(r) = record {
                probe_tiles.push(r);
            }
        }
    }
    phase("tile spectra");
    let mut probe_json = probe.as_ref().map(|_| {
        serde_json::json!({
            "schema": "strehl.restore-gear-probe.v1",
            "centres": core::centres(),
            "source": gear_probe::source_json(st.source.as_ref()),
            "planned": st.tiles.len(), "hot": hot, "no_ref": no_ref, "usable": used,
            "tiles": std::mem::take(&mut probe_tiles),
        })
    });
    if let (Some(path), Some(v)) = (&probe, &probe_json) {
        gear_probe::write(path, v)?;
    }
    let min_tiles = gear_probe::min_tiles()?;
    if min_tiles != MIN_TILES {
        eprintln!(
            "optical restore : EXPERIMENT {}={min_tiles}: at least {min_tiles} usable tiles accepted \
             (shipped: {MIN_TILES})",
            gear_probe::MIN_TILES_ENV
        );
    }
    // Lane restore-gear, round 4 (`gear_rules::STORED_WHEN_SHORT_ENV`, on by
    // default since 2026-12-11): a short stack may take a stored cutoff
    // instead of nothing.
    let short = match gear_rules::short_rule(used, min_tiles, candidate) {
        gear_rules::ShortRule::Measure => None,
        gear_rules::ShortRule::UseStored => Some(used),
        gear_rules::ShortRule::Refuse => {
            return Err(short_rules::skipped(
                format!(
                    "optical restoration: {used} usable in-focus tiles ({} planned, {no_ref} missing a reference frame, \
                     {hot} near clipping); at least {min_tiles} are needed to measure the system",
                    st.tiles.len()
                ),
                short_rules::too_few_tiles(used, st.tiles.len(), no_ref, hot),
            ));
        }
    };
    let centres = core::centres();
    let at = |v: &[f64], f: f64| v[((f / core::BIN_WIDTH) as usize).min(v.len() - 1)];
    let mut kernels = Vec::new();
    let mut lines = Vec::new();
    let mut dump = Vec::new();
    let spectra: Vec<(core::Spectrum, core::Spectrum)> = (0..3)
        .map(|c| (out[c].radial(), refs[c].radial()))
        .collect();
    // The reference frames' signal as the cutoff fit sees it: with the
    // gather in the model, its power divided out first.
    let ref_signal: Vec<Vec<f64>> = spectra
        .iter()
        .map(|(_, sr)| match &gather {
            None => sr.signal.clone(),
            Some(g) => sr
                .signal
                .iter()
                .zip(&centres)
                .map(|(s, f)| s / core::gather_annulus_power(g, *f).max(1e-6))
                .collect(),
        })
        .collect();
    let fits: Vec<(f64, f64, Option<f64>)> = ref_signal
        .iter()
        .map(|signal| {
            let (fc, _, rms) = core::fit_cutoff(&centres, signal);
            (fc, rms, core::cube_root_cutoff(&centres, signal, fc))
        })
        .collect();
    for (c, (so, sr)) in spectra.iter().enumerate() {
        dump.push(serde_json::json!({
            "out_signal": so.signal, "out_noise": so.noise,
            "ref_signal": sr.signal, "ref_noise": sr.noise, "count": so.count,
            "fitted_cutoff": fits[c].0, "fit_rms": fits[c].1, "cube_root_cutoff": fits[c].2,
        }));
    }
    // Experiment hook (`STREHL_OPTICAL_RESTORE_DUMP`, declared in
    // check-defaults.py): the measured spectra as JSON, written before any
    // refusal so a refused stack can still be inspected.
    if let Ok(path) = std::env::var(DUMP_ENV) {
        std::fs::write(
            &path,
            serde_json::to_string(&serde_json::json!({
                "centres": centres, "tiles": used, "channels": dump, "tile_records": tile_dump,
            }))?,
        )?;
    }
    let (joint, joint_rms) =
        core::fit_cutoff_joint(&centres, [&ref_signal[0], &ref_signal[1], &ref_signal[2]]);
    let screen = screening.then(|| {
        let (_, sr) = &spectra[1];
        let past = gear_rules::cutoff_check(
            fits[1].0, joint, true, &centres, &sr.signal, &sr.noise, &sr.count,
        )
        .past_snr;
        gear_rules::screen(
            joint,
            [fits[0].0, fits[1].0, fits[2].0],
            gear_rules::effective_tiles(&fit_powers),
            past,
        )
    });
    // Lane qf-cutoff: each channel's own fit and its own test, and the
    // screen, for the steady rule (`steady::ENV`).
    let found = match (&screen, steady_on) {
        (Some(s), true) => {
            let (_, sr) = &spectra[1];
            let green_past = gear_rules::cutoff_check(
                fits[1].0, fits[1].0, true, &centres, &sr.signal, &sr.noise, &sr.count,
            )
            .past_snr;
            Some(steady::Found {
                screen: s.clone(),
                own: std::array::from_fn(|c| {
                    steady::Own::of(
                        fits[c].0,
                        fits[c].2,
                        (c == 1).then_some(green_past).flatten(),
                    )
                }),
            })
        }
        _ => None,
    };
    let Choice {
        cutoffs,
        source,
        event,
    } = choose_cutoffs_steady(
        Fitted {
            green: joint,
            residual: joint_rms,
            per_channel: [fits[0].0, fits[1].0, fits[2].0],
            tiles: used,
        },
        cutoff_override()?,
        st.source.as_ref(),
        cutoffs::model_name(gather.is_some()),
        &cutoffs::store_path(),
        short,
        screen,
        found.as_ref(),
    )
    .map_err(|e| short_rules::recount(e, used, st.tiles.len(), no_ref, hot))
    .map_err(|e| match &found {
        Some(f) => {
            let report = steady::Report {
                used: steady::Used::None,
                cutoff: None,
                joint,
                found: f.clone(),
                rise: None,
            };
            eprintln!("{}", report.line());
            short_rules::with_fields(e, report.tokens())
        }
        None => e,
    })?;
    // Lane restore-gear, round 4 (`gear_rules::CUTOFF_CHECK_ENV`): checks on
    // the cutoff used; the log and the desktop's report only.
    let check = if gear_rules::cutoff_check_on()? {
        let state = if event.starts_with("state=measured") {
            "measured"
        } else if event.starts_with("state=stored") {
            "stored"
        } else {
            "given"
        };
        let (_, sr) = &spectra[1];
        let k = gear_rules::cutoff_check(
            fits[1].0,
            cutoffs[1],
            state == "measured",
            &centres,
            &sr.signal,
            &sr.noise,
            &sr.count,
        );
        eprintln!(
            "cutoff check    : {} ({}=on)",
            gear_rules::check_words(&k, fits[1].0, cutoffs[1], state, 0.40),
            gear_rules::CUTOFF_CHECK_ENV
        );
        Some(k)
    } else {
        None
    };
    let mut models = Vec::with_capacity(3);
    // Lane restore-gear (experiment): a pinned blend transfer.
    let pin = gear_probe::blend_pin(centres.len())?;
    if let Some(p) = &pin {
        eprintln!(
            "optical restore : EXPERIMENT {}: blend transfer PINNED, R/G/B at 0.2 {:.3}/{:.3}/{:.3}, \
             not measured on the tiles",
            gear_probe::BLEND_PIN_ENV,
            at(&p[0], 0.2),
            at(&p[1], 0.2),
            at(&p[2], 0.2)
        );
    }
    // Round 5: the short path (`gear_rules::STORED_WHEN_SHORT_ENV`) takes a
    // blend transfer of 1; a stack that measures its own cutoff keeps today's.
    let asked_one = one;
    let one = gear_rules::blend_is_one(asked_one, short.is_some());
    // Experiment arm `gear_rules::BLEND_ENV=floor`: the measured transfer held
    // at no less than `gear_rules::BLEND_FLOOR` (not on the short path).
    let floor = !one && gear_rules::blend_mode()? == gear_rules::BlendMode::Floor;
    if floor && pin.is_none() {
        eprintln!(
            "optical restore : EXPERIMENT {}=floor: the measured blend transfer held at no less than {}",
            gear_rules::BLEND_ENV,
            gear_rules::BLEND_FLOOR
        );
    }
    if one && pin.is_none() {
        let measured = core::blend_transfer(&centres, &spectra[1].0, &spectra[1].1);
        let why = if asked_one {
            format!("{}=one", gear_rules::BLEND_ENV)
        } else {
            "a short stack on a stored cutoff".to_string()
        };
        eprintln!(
            "optical restore : blend transfer SET TO 1 ({why}); measured, not used: {}",
            gear_rules::blend_words(at(&measured, 0.2), at(&measured, 0.3), &blend_tiles)
        );
    }
    // Each channel's model: independent, so fitted side by side.
    let fitted_models: Vec<Result<(Vec<f64>, core::ChannelModel)>> = (0..3)
        .into_par_iter()
        .map(|c| {
            let (so, sr) = &spectra[c];
            let m = match &pin {
                Some(p) => p[c].clone(),
                None if floor => gear_rules::floored(
                    core::blend_transfer(&centres, so, sr),
                    gear_rules::BLEND_FLOOR,
                ),
                None => gear_rules::blend_for(one, core::blend_transfer(&centres, so, sr)),
            };
            let noise: Vec<f64> = so.noise.iter().map(|n| n / 2.0).collect();
            let model = core::ChannelModel::new_with_gather(
                &centres,
                &so.signal,
                noise,
                cutoffs[c],
                m.clone(),
                gather.clone(),
            )
            .with_context(|| {
                format!("optical restoration: channel {c}'s signal spectrum could not be modelled")
            })?;
            Ok((m, model))
        })
        .collect();
    let fitted_models: Vec<(Vec<f64>, core::ChannelModel)> =
        fitted_models.into_iter().collect::<Result<_>>()?;
    // Plan D2: one target for the three channels, chosen on green against
    // the Detail budget. Green, because the write's chroma smoothing hands
    // red and blue green's finest bands, so green's is the noise the
    // picture's fine grain carries.
    let (sigma, strength) = match (given_sigma, detail) {
        (Some(s), _) => (s, None),
        (None, Detail::Natural) => (SIGMA_T, None),
        (None, Detail::Budget { budget, .. }) => {
            let s = core::choose_sigma(&fitted_models[1].1, 128, budget, MAX_GAIN);
            (s.sigma, Some(s))
        }
    };
    // Each channel's gain grid and kernel, side by side.
    let designs: Vec<(Vec<f64>, core::ChannelModel, core::Kernel)> = fitted_models
        .into_par_iter()
        .map(|(m, model)| {
            let g = core::gain_grid(&model, 128, sigma, MAX_GAIN);
            // Judged where the filter does its work: below the taper.
            let k = core::kernel(&g, 128, MAX_RADIUS, TOLERANCE, (0.25, 0.40));
            (m, model, k)
        })
        .collect();
    // The strength's account, per channel: designed and delivered noise
    // rise in the budget band, and the signal's amplitude gain by band.
    let mut strength_lines = Vec::new();
    for (c, (_, model, k)) in designs.iter().enumerate() {
        let designed = core::gain_grid(model, 128, sigma, MAX_GAIN);
        let delivered = core::kernel_response(k, 128);
        strength_lines.push(format!(
            "{}: noise power in {:.2}-{:.2} cycles/px x{:.2} designed, x{:.2} delivered; signal \
             amplitude at 0.1-0.2/0.2-0.3/0.3-0.4/0.4-0.5 cycles/px {}",
            ["R", "G", "B"][c],
            core::NOISE_BAND.0,
            core::NOISE_BAND.1,
            core::noise_rise(model, &designed, 128, core::NOISE_BAND),
            core::noise_rise(model, &delivered, 128, core::NOISE_BAND),
            [(0.1, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.5)]
                .iter()
                .map(|&b| format!("x{:.2}", core::signal_gain(model, &delivered, 128, b)))
                .collect::<Vec<_>>()
                .join("/")
        ));
    }
    let mut blend_used: Vec<Vec<f64>> = Vec::with_capacity(3);
    for (c, design) in designs.into_iter().enumerate() {
        let fc = cutoffs[c];
        let (fitted, fit_rms, cube) = fits[c];
        let (m, model, k) = design;
        if probe.is_some() {
            blend_used.push(m.clone());
        }
        let mtf = |f: f64| core::system_mtf(&model, f, 0.0);
        let gain = |f: f64| core::gain_at(&model, f, 0.0, sigma, MAX_GAIN);
        lines.push(format!(
            "{}: cutoff {fc:.3} cycles/px (fitted {fitted:.3}, cube-root {}, fit rms {fit_rms:.4}); blend transfer at \
             0.2/0.3/0.4 {:.2}/{:.2}/{:.2}; system -> restored (target) MTF at 0.2/0.3/0.4 {}; \
             kernel radius {} delivers {:.3} of the designed gain in 0.25-0.40 cycles/px (worst {:.3} \
             of the peak gain there, {:.3} anywhere)",
            ["R", "G", "B"][c],
            cube.map_or("-".into(), |v| format!("{v:.3}")),
            at(&m, 0.2),
            at(&m, 0.3),
            at(&m, 0.4),
            [0.2, 0.3, 0.4]
                .iter()
                .map(|&f| format!(
                    "{:.2}->{:.2} ({:.2})",
                    mtf(f),
                    gain(f) * mtf(f),
                    core::target(sigma, f)
                ))
                .collect::<Vec<_>>()
                .join(" "),
            k.radius,
            k.delivered,
            k.band_error,
            k.max_error
        ));
        kernels.push(k);
        models.push(model);
    }
    // Experiment hook (`STREHL_OPTICAL_RESTORE_DUMP`, declared in
    // check-defaults.py): the measured spectra as JSON.
    if let Ok(path) = std::env::var(DUMP_ENV) {
        std::fs::write(
            &path,
            serde_json::to_string(&serde_json::json!({
                "centres": centres, "tiles": used, "channels": dump, "tile_records": tile_dump,
            }))?,
        )?;
    }
    if let (Some(path), Some(v)) = (&probe, probe_json.as_mut()) {
        v["result"] = serde_json::json!({
            "cutoffs": cutoffs, "event": event, "sigma": sigma,
            "rise": strength.map(|s| s.rise), "within": strength.map(|s| s.within),
            "joint": [joint, joint_rms], "per_channel_fit": [fits[0].0, fits[1].0, fits[2].0],
            "blend": blend_used, "pinned_blend": pin.is_some(), "lines": lines,
        });
        gear_probe::write(path, v)?;
    }
    phase("fits and kernel design");
    let Filtered {
        carry,
        times,
        carried,
        gate,
        gate_lines,
        guarded,
        pinned_share,
    } = filter_picture(
        rgb, mw, mh, merged, norm, &mut extra, &kernels, st.noise, chroma, &mut phase,
    )?;
    note_kernels(&kernels);
    if carry {
        let n = (mw * mh) as f64;
        eprintln!(
            "                  glints carried around the filter ({GLINTS_ENV}=carry): no highlight \
             guard; samples over {times} x the local body level ({BODY_BLOCK} px block medians) \
             R/G/B {:.3}/{:.3}/{:.3} % of the frame",
            100.0 * carried[0] as f64 / n,
            100.0 * carried[1] as f64 / n,
            100.0 * carried[2] as f64 / n
        );
    }
    // The measured chroma filter, on the restored image: per colour
    // difference, the Wiener filter of the difference the restored halves
    // share against their noise. Where the difference carries detail above
    // noise, red and blue keep their own; where it does not, they take
    // green's (the fixed smoothing's behaviour at every frequency).
    let mut chroma_line = None;
    if chroma {
        let diff_spectra = [diffs[0].radial(), diffs[1].radial()];
        let mut filters = Vec::with_capacity(2);
        for (k, c) in [0usize, 2].into_iter().enumerate() {
            let sd = &diff_spectra[k];
            let raw: Vec<f64> = centres
                .iter()
                .enumerate()
                .map(|(i, &f)| {
                    let gc = core::gain_at(&models[c], f, 0.0, sigma, MAX_GAIN);
                    let gg = core::gain_at(&models[1], f, 0.0, sigma, MAX_GAIN);
                    let (sc, sg) = (spectra[c].0.signal[i], spectra[1].0.signal[i]);
                    let (nc, ng) = (spectra[c].0.noise[i], spectra[1].0.noise[i]);
                    // The channels' shared signal, from the difference's.
                    let scg = 0.5 * (sc + sg - sd.signal[i]);
                    let s = (gc * gc * sc + gg * gg * sg - 2.0 * gc * gg * scg).max(0.0);
                    let n = 0.5 * (gc * gc * nc.max(0.0) + gg * gg * ng.max(0.0));
                    if s + n > 0.0 { s / (s + n) } else { 0.0 }
                })
                .collect();
            // A three-bin running mean: per-bin estimates are noisy.
            let smooth: Vec<f64> = (0..raw.len())
                .map(|i| {
                    let lo = i.saturating_sub(1);
                    let hi = (i + 2).min(raw.len());
                    raw[lo..hi].iter().sum::<f64>() / (hi - lo) as f64
                })
                .collect();
            filters.push(smooth);
        }
        let mut parts = Vec::new();
        for (k, c) in [0usize, 2].into_iter().enumerate() {
            let grid = core::radial_grid(&filters[k], 128);
            let kern = core::kernel(&grid, 128, MAX_RADIUS, TOLERANCE, (0.05, 0.45));
            let filter = |img: &mut [f32]| -> Result<()> {
                let ih = img.len() / (3 * mw);
                let d: Vec<f32> = img.par_chunks_exact(3).map(|p| p[c] - p[1]).collect();
                let fd = convolve(&d, mw, ih, &kern)?;
                img.par_chunks_exact_mut(3)
                    .zip(fd.par_iter())
                    .for_each(|(p, d)| p[c] = p[1] + d);
                Ok(())
            };
            filter(rgb)?;
            // The glint layer's rows whole: where it reads them, the
            // restoration ran (its tiles grown by one, above).
            if let Some(e) = extra.as_mut() {
                filter(e.img)?;
            }
            let at_f =
                |f: f64| filters[k][((f / core::BIN_WIDTH) as usize).min(filters[k].len() - 1)];
            parts.push(format!(
                "{} minus green {:.2}/{:.2}/{:.2}/{:.2} (kernel radius {}, delivers {:.3})",
                ["red", "", "blue"][c],
                at_f(0.1),
                at_f(0.2),
                at_f(0.3),
                at_f(0.4),
                kern.radius,
                kern.delivered
            ));
        }
        chroma_line = Some(format!(
            "chroma filter   : MEASURED ({CHROMA_ENV}=measured) in place of the 1 px smoothing -- \
             each colour difference kept where the restored halves share it above their noise; at \
             0.1/0.2/0.3/0.4 cycles/px {}",
            parts.join(", ")
        ));
    }
    let detail_line = match (given_sigma, detail, strength) {
        (Some(_), _, _) => format!(
            "target GIVEN by {SIGMA_ENV}; the Detail budget ({DETAIL_ENV}) is not consulted"
        ),
        (None, Detail::Natural, _) => {
            format!("NATURAL: the shipped target {SIGMA_T:.2} px, no noise budget")
        }
        (None, Detail::Budget { name, budget }, Some(s)) => format!(
            "{} (budget: restored noise power in {:.2}-{:.2} cycles/px at most {budget:.2} x the \
             unrestored, green, on the half-stacks' noise): target {:.2} px chosen of {:.2}-{:.2} \
             in {:.2} px steps, designed rise x{:.2}{}",
            name.to_uppercase(),
            core::NOISE_BAND.0,
            core::NOISE_BAND.1,
            s.sigma,
            core::SIGMA_WIDEST,
            core::SIGMA_SHARPEST,
            core::SIGMA_STEP,
            s.rise,
            if s.within {
                ""
            } else {
                " -- even the widest target exceeds the budget, so it is used"
            }
        ),
        (None, Detail::Budget { .. }, None) => unreachable!("a budget always chooses"),
    };
    eprintln!(
        "optical restore : ON ({}) -- target Gaussian sigma {sigma:.2} px, Wiener against the \
         measured noise, never below the system's response, gain cap {MAX_GAIN}, square-root \
         domain{}",
        if defaulted() {
            "default for pixel-shift stacks".to_string()
        } else {
            format!("{ENV}=on")
        },
        if gather.is_some() {
            format!(
                "; the gather's Catmull-Rom kernel IN THE MODEL ({GATHER_ENV}=on: phase-averaged \
                 response per axis, divided out of the reference before the cutoff fit)"
            )
        } else {
            String::new()
        }
    );
    eprintln!(
        "                  {used} in-focus tiles of {} px ({} planned; {no_ref} missing a reference \
         frame, {hot} near clipping): halves' signal and noise, reference = the two frames at \
         each tile's focus",
        core::TILE,
        st.tiles.len()
    );
    for l in &lines {
        eprintln!("                  {l}");
    }
    eprintln!("detail          : {detail_line}");
    if let Some(g) = gate {
        eprintln!(
            "noise gate      : ON ({NOISE_GATE_ENV}) -- the increment kept where it exceeds \
             {} x what one frame's noise (the injected model) would add, local Gaussian {} px",
            g.lambda, g.sigma
        );
        for l in &gate_lines {
            eprintln!("                  {l}");
        }
    }
    for l in &strength_lines {
        eprintln!("                  {l}");
    }
    eprintln!(
        "                  cutoffs R/G/B {:.3}/{:.3}/{:.3}: {source}; highlight guard covers {:.2}% of \
         the frame (around the {:.4}% of sites with a merged sample at or above {PIN_FRACTION} of \
         the raw pin, {:.0} DN over black); {:.1} s",
        cutoffs[0],
        cutoffs[1],
        cutoffs[2],
        100.0 * guarded,
        100.0 * pinned_share,
        norm.pin,
        started.elapsed().as_secs_f64()
    );
    if let Some(line) = &chroma_line {
        eprintln!("{line}");
    }
    // GU1: the tiles that measured the response, and how glints were kept
    // out of the filter.
    let mut event = format!(
        "{event} tiles={used} planned={} hot={hot} glints={}{}",
        st.tiles.len(),
        if carry { "carried" } else { "guarded" },
        check
            .as_ref()
            .map_or(String::new(), |k| format!(" check={}", k.token()))
    );
    // Lane qf-cutoff (`steady::ENV`): which cutoff was used, each channel's
    // own fit and test, and the designed rise against the budget.
    if let Some(f) = &found {
        let report = steady::Report {
            used: steady::Used::of_event(&event),
            cutoff: Some(cutoffs[1]),
            joint,
            found: f.clone(),
            rise: match (detail, strength) {
                (Detail::Budget { budget, .. }, Some(s)) => Some((s.rise, budget, s.within)),
                _ => None,
            },
        };
        eprintln!("{}", report.line());
        event = format!("{event} {}", report.tokens());
    } else if let (Detail::Budget { budget, .. }, Some(s)) = (detail, strength) {
        // Hunt log Q25: the designed rise against the budget, as the steady
        // report carries it, so the desktop can mark a rise over budget.
        event = format!(
            "{event} rise={:.2} budget={budget:.2} rise_within={}",
            s.rise,
            if s.within { "yes" } else { "no" }
        );
    }
    crate::ui_progress::optical_restore(&event, None);
    Ok(chroma_line.is_some())
}

/// What [`filter_picture`] did, for the log.
struct Filtered {
    carry: bool,
    times: f32,
    carried: [usize; 3],
    gate: Option<NoiseGate>,
    gate_lines: Vec<String>,
    guarded: f64,
    pinned_share: f64,
}

/// The second half of [`restore`], after its measurement: `rgb`, and the glint
/// layer's rows `extra`, filtered with the three `kernels`, glints carried or
/// guarded, the increment gated by the injected `noise`. It reads about a hundred
/// px round a sample and nothing of the whole picture, so a kept window runs it
/// with the kernels its whole render measured (`window`).
#[allow(clippy::too_many_arguments)]
fn filter_picture(
    rgb: &mut [f32],
    mw: usize,
    mh: usize,
    merged: &[Vec<f32>],
    norm: Norm,
    extra: &mut Option<Extra<'_>>,
    kernels: &[core::Kernel],
    noise: Option<[(f32, f32); 3]>,
    chroma: bool,
    phase: &mut dyn FnMut(&str),
) -> Result<Filtered> {
    let (gw, gh) = (mw / 2, mh / 2);
    // Highlight guard: keep the unrestored value within about ten photosites
    // of a sample at the raw pin, with a smooth hand-over (quad grid). Plan
    // D3: pinned, not merely bright (`PIN_FRACTION`).
    let pinned = PIN_FRACTION * norm.pin;
    let hotq: Vec<f32> = (0..gw * gh)
        .into_par_iter()
        .map(|i| f32::from(u8::from(merged.iter().any(|p| p[i] >= pinned))))
        .collect();
    let pinned_share = hotq.iter().filter(|v| **v > 0.0).count() as f64 / hotq.len() as f64;
    let near = max_filter(&hotq, gw, gh, 5);
    let soft = axial_colour::blur(&near, gw, gh, 2.0);
    let keep: Vec<f32> = soft.iter().map(|v| 1.0 - v.clamp(0.0, 1.0)).collect();
    let guarded = keep.iter().filter(|v| **v < 0.999).count() as f64 / keep.len() as f64;
    phase("highlight guard");
    let carry = glints_carried()?;
    let times = body_cap()?;
    let mut carried = [0usize; 3];
    // `STREHL_RESTORE_NOISE_GATE`: the noise budget per sample, from the
    // injected model; each channel's weights are made on the picture and
    // reused for the glint layer's rows.
    let gate = noise_gate()?;
    let gate_noise = match gate {
        Some(_) => {
            Some(noise.context("optical restoration: the noise gate has no injected noise model")?)
        }
        None => None,
    };
    let powers: Vec<f32> = kernels.iter().map(increment_power).collect();
    let mut gate_lines: Vec<String> = Vec::new();
    // The gate's weight per sample of the picture, `k` (the picture's rows
    // from `y0`), applied to the filter's increment `filtered - base`.
    let gated = |base: &[f32], filtered: &mut [f32], k: Option<&[f32]>, y0: usize| {
        if let Some(k) = k {
            let k = &k[y0 * mw..];
            filtered
                .par_iter_mut()
                .zip(base.par_iter())
                .zip(k.par_iter())
                .for_each(|((y, b), k)| *y = b + k * (*y - b));
        }
    };
    // One channel of an interleaved image `mw` wide whose first row is the
    // picture's row `y0` (the picture itself, or the glint layer's rows):
    // filtered in the square-root domain, glints carried or guarded.
    // `wanted`: only those tiles are read afterwards (`Extra::wanted`; the
    // guard, not the default, filters every sample regardless).
    // `given`: the gate's weights made on the picture (for the glint layer's
    // rows); without them, and the gate on, they are made here and returned.
    let channel = |img: &mut [f32],
                   y0: usize,
                   c: usize,
                   wanted: Option<&[bool]>,
                   given: Option<&[f32]>|
     -> Result<(usize, Option<Vec<f32>>)> {
        let ih = img.len() / (3 * mw);
        let off = ROOT_OFFSET_DN * norm.scale(c);
        if let (true, Some(wanted)) = (carry, wanted) {
            let n = carry_where(
                img,
                mw,
                c,
                off,
                times,
                &kernels[c],
                wanted,
                given.map(|k| (k, y0)),
            )?;
            return Ok((n, None));
        }
        let x: Vec<f32> = img.par_chunks_exact(3).map(|p| p[c]).collect();
        let root: Vec<f32> = x.par_iter().map(|v| (v.max(0.0) + off).sqrt()).collect();
        // The gate's weights for these samples: given, or made here.
        let weights = |base: &[f32], y: &[f32]| -> Option<Vec<f32>> {
            match (gate, gate_noise, given) {
                (Some(g), Some(noise), None) => Some(gate_weights(
                    &x,
                    base,
                    y,
                    mw,
                    ih,
                    norm.scale(c),
                    noise[c],
                    powers[c],
                    g,
                )),
                _ => None,
            }
        };
        if carry {
            // GR1: filter the capped layer, add the excess back; no guard.
            let (capped, excess) = split_glints(&x, &root, mw, ih, off, times);
            drop(root);
            let n = excess.par_iter().filter(|s| **s > 0.0).count();
            let mut y = convolve(&capped, mw, ih, &kernels[c])?;
            let made = weights(&capped, &y);
            gated(&capped, &mut y, made.as_deref().or(given), y0);
            img.par_chunks_exact_mut(3)
                .zip(y.par_iter().zip(excess.par_iter()))
                .for_each(|(p, (y, s))| {
                    p[c] = (y.max(0.0) + s).powi(2) - off;
                });
            return Ok((n, made));
        }
        let mut y = convolve(&root, mw, ih, &kernels[c])?;
        let made = weights(&root, &y);
        gated(&root, &mut y, made.as_deref().or(given), y0);
        img.par_chunks_exact_mut(3)
            .zip(y.par_iter().zip(x.par_iter()))
            .enumerate()
            .for_each(|(i, (p, (y, x)))| {
                let restored = y.max(0.0).powi(2) - off;
                let k = keep[((i / mw + y0) / 2) * gw + (i % mw) / 2];
                p[c] = x + k * (restored - x);
            });
        Ok((0, made))
    };
    // The glint layer's rows are restored where they are read and, with the
    // measured chroma filter (whose kernels reach less than a tile), one
    // tile further.
    let extra_tiles: Option<Vec<bool>> = extra.as_ref().and_then(|e| {
        let rows = e.img.len() / (3 * mw);
        let (tw, th) = (mw.div_ceil(EXTRA_TILE), rows.div_ceil(EXTRA_TILE));
        e.wanted.map(|t| {
            if chroma {
                grow_tiles(t, tw, th, 1)
            } else {
                t.to_vec()
            }
        })
    });
    for (c, slot) in carried.iter_mut().enumerate() {
        match (extra.as_mut(), extra_tiles.as_deref()) {
            // The glint layer's tiles on the CPU beside the picture's channel
            // (whose convolution is on the device when there is one): two
            // independent images, so the bits are those of the one after the
            // other.
            // With the noise gate, the layer's rows take the picture's
            // weights, so the picture's channel goes first.
            (Some(e), Some(tiles)) if gate.is_some() => {
                let (n, k) = channel(&mut *rgb, 0, c, None, None)?;
                *slot = n;
                channel(&mut *e.img, e.y0, c, Some(tiles), k.as_deref())?;
                if let Some(k) = &k {
                    gate_lines.push(gate_line(c, k));
                }
                phase("a channel's restoration, noise-gated, then the glint layer's tiles");
            }
            (Some(e), Some(tiles)) => {
                let (picture, layer) = rayon::join(
                    || channel(&mut *rgb, 0, c, None, None),
                    || channel(&mut *e.img, e.y0, c, Some(tiles), None),
                );
                *slot = picture?.0;
                layer?;
                phase(if carry {
                    "a channel's restoration (glints carried), beside the glint layer's tiles"
                } else {
                    "a channel's restoration, beside the glint layer's tiles"
                });
            }
            (e, _) => {
                let (n, k) = channel(rgb, 0, c, None, None)?;
                *slot = n;
                phase(if carry {
                    "a channel's restoration (glints carried)"
                } else {
                    "a channel's restoration"
                });
                if let Some(e) = e {
                    channel(e.img, e.y0, c, None, k.as_deref())?;
                    phase("the glint layer's rows, that channel");
                }
                if let Some(k) = &k {
                    gate_lines.push(gate_line(c, k));
                }
            }
        }
    }
    Ok(Filtered {
        carry,
        times,
        carried,
        gate,
        gate_lines,
        guarded,
        pinned_share,
    })
}

/// This stack's one-aperture fit, as [`choose_cutoffs`] weighs it.
struct Fitted {
    green: f64,
    residual: f64,
    /// Each channel's own fit ([`core::fit_cutoff`]), for the log.
    per_channel: [f64; 3],
    tiles: usize,
}

/// The cutoffs a render restores with, the log's account of them and the
/// desktop's report (`event=optical-restore`).
struct Choice {
    cutoffs: [f64; 3],
    source: String,
    event: String,
}

/// The cutoffs R, G, B to restore with: given by [`CUTOFF_ENV`]; else this
/// stack's joint fit below [`JOINT_CEILING`], which is kept in the store at
/// `store`; else the nearest stored fit for the same gear
/// ([`cutoffs::nearest`]); else an error saying why none could stand in.
/// The render calls [`choose_cutoffs_short`]; this is its form for a stack
/// with enough tiles.
#[cfg(test)]
fn choose_cutoffs(
    fitted: Fitted,
    given: Option<[f64; 3]>,
    source: Option<&Source>,
    model: &str,
    store: &Path,
) -> Result<Choice> {
    choose_cutoffs_short(fitted, given, source, model, store, None, None)
}

/// [`choose_cutoffs_steady`] without the steady rule (the render's choice
/// with `steady::ENV` off).
#[cfg(test)]
fn choose_cutoffs_short(
    fitted: Fitted,
    given: Option<[f64; 3]>,
    source: Option<&Source>,
    model: &str,
    store: &Path,
    short: Option<usize>,
    screen: Option<cutoffs::Screen>,
) -> Result<Choice> {
    choose_cutoffs_steady(fitted, given, source, model, store, short, screen, None)
}

/// [`choose_cutoffs`], and with `short` the number of usable tiles of a stack
/// too short to fit its cutoff (`gear_rules::STORED_WHEN_SHORT_ENV`): then a
/// given cutoff, else the nearest stored fit, else an error; its own fit is
/// neither used nor stored. With `steady` (lane qf-cutoff, `steady::ENV`) a
/// long stack whose own fit does not both measure and pass the screen takes
/// the rule of `steady` ([`steady_cutoffs`]), and a short stack never takes
/// the long path's stand-in.
#[allow(clippy::too_many_arguments)]
fn choose_cutoffs_steady(
    fitted: Fitted,
    given: Option<[f64; 3]>,
    source: Option<&Source>,
    model: &str,
    store: &Path,
    short: Option<usize>,
    screen: Option<cutoffs::Screen>,
    steady: Option<&steady::Found>,
) -> Result<Choice> {
    let Fitted {
        green: joint,
        residual: joint_rms,
        per_channel,
        tiles,
    } = fitted;
    let from_green = |g: f64| -> [f64; 3] {
        std::array::from_fn(|c| g * core::WAVELENGTH_UM[1] / core::WAVELENGTH_UM[c])
    };
    if let Some(given) = given {
        return Ok(Choice {
            cutoffs: given,
            source: format!(
                "GIVEN by {CUTOFF_ENV}, not measured on this stack (its own joint fit: green {joint:.3})"
            ),
            event: format!("state=given cutoff={:.3}", given[1]),
        });
    }
    if let Some(n) = short {
        let why = format!(
            "only {n} usable in-focus tiles, fewer than the {MIN_TILES} this stack needs to measure its own \
             cutoff ({} is on; its own fit, green {joint:.3}, is neither used nor stored)",
            gear_rules::STORED_WHEN_SHORT_ENV
        );
        // The value an earlier render of this stack used, if recorded.
        let choices = cutoffs::choices_path(store);
        if let Some(pin) = pinned_choice(source, model, &choices) {
            return Ok(Choice {
                cutoffs: from_green(pin.green),
                source: format!(
                    "RECORDED for this stack by an earlier render ({}): the STORED fit of {} (focus \
                     {:.0}, this stack {:.0}), because {why}; the store is not read again; blend \
                     transfer 1",
                    choices.display(),
                    pin.from_capture,
                    pin.from_focus,
                    pin.focus
                ),
                event: format!(
                    "state=stored cutoff={:.3} from={} from_focus={:.0} focus={:.0} fitted={joint:.3} \
                     why=too-few-tiles pinned=recorded",
                    pin.green, pin.from_capture, pin.from_focus, pin.focus
                ),
            });
        }
        return match stand_in_screened(source, model, store) {
            Ok((fit, focus)) => Ok(Choice {
                cutoffs: from_green(fit.green),
                source: format!(
                    "STORED fit of {} (focus {:.0}, this stack {focus:.0}; {} tiles, relative residual \
                     {:.4}; {}; screened: {}), because {why}; blend transfer 1; taken afresh from the \
                     store (no record of an earlier render of this stack: its first render, or the \
                     cache was cleared), {}",
                    fit.capture,
                    fit.focus,
                    fit.tiles,
                    fit.residual,
                    fit.origin,
                    fit.screen.as_ref().map_or(String::new(), screen_words),
                    pin_choice(source, model, &choices, &fit, focus)
                ),
                event: format!(
                    "state=stored cutoff={:.3} from={} from_focus={:.0} focus={focus:.0} fitted={joint:.3} \
                     why=too-few-tiles{}",
                    fit.green,
                    fit.capture,
                    fit.focus,
                    fit_tokens(&fit)
                ),
            }),
            // Lane restore-short (`short_rules::STAND_IN_ENV`): a short stack
            // whose own fit cannot measure the cutoff either takes the stored
            // fit a long stack of the same gear takes then.
            Err(none)
                if steady.is_none()
                    && short_rules::stand_in_on()?
                    && short_rules::own_fit_cannot_measure(joint, joint_rms, per_channel[1]) =>
            {
                match stand_in(source, model, store) {
                    Ok((fit, focus)) => {
                        Ok(Choice {
                            cutoffs: from_green(fit.green),
                            source: format!(
                                "STORED fit of {} (focus {:.0}, this stack {focus:.0}; {} tiles, relative \
                             residual {:.4}; {}; {}), because {why}, no screened stored fit stands in \
                             ({none}), and its own fit cannot measure the cutoff either (joint green \
                             {joint:.3}, relative residual {joint_rms:.4}; green's own {:.3}): the fit a \
                             long stack of this gear takes then ({}=on); blend transfer 1; not recorded",
                                fit.capture,
                                fit.focus,
                                fit.tiles,
                                fit.residual,
                                fit.origin,
                                fit.screen.as_ref().map_or(
                                    "not screened".to_string(),
                                    |s| format!("screened: {}", screen_words(s))
                                ),
                                per_channel[1],
                                short_rules::STAND_IN_ENV
                            ),
                            event: format!(
                                "state=stored cutoff={:.3} from={} from_focus={:.0} focus={focus:.0} \
                             fitted={joint:.3} why=too-few-tiles stand-in=long-path{}",
                                fit.green,
                                fit.capture,
                                fit.focus,
                                fit_tokens(&fit)
                            ),
                        })
                    }
                    Err(also) => Err(short_rules::skipped_short(
                        format!(
                            "optical restoration: {why}, and no stored fit can stand in: {none}; nor \
                             the fit a long stack would take ({}=on): {also}",
                            short_rules::STAND_IN_ENV
                        ),
                        n,
                    )),
                }
            }
            Err(none) => Err(short_rules::skipped_short(
                format!("optical restoration: {why}, and no stored fit can stand in: {none}"),
                n,
            )),
        };
    }
    let measured = joint < JOINT_CEILING && joint_rms <= JOINT_RESIDUAL_LIMIT;
    if let Some(found) = steady
        && !(measured && found.screen.pass)
    {
        return steady_cutoffs(
            joint,
            joint_rms,
            measured,
            per_channel,
            found,
            source,
            model,
            store,
        );
    }
    if measured {
        let stored = match screen {
            None => store_fit(source, model, joint, joint_rms, tiles, store, None),
            Some(s) if s.pass => {
                let words = screen_words(&s);
                format!(
                    "{}; screened: {words}",
                    store_fit(source, model, joint, joint_rms, tiles, store, Some(s))
                )
            }
            Some(s) => format!(
                "not stored: it fails the screen ({}; {})",
                s.reasons.join("; "),
                screen_words(&s)
            ),
        };
        return Ok(Choice {
            cutoffs: from_green(joint),
            source: format!(
                "one aperture fitted to all three reference channels (relative residual \
                 {joint_rms:.4}; diffraction ratios from nominal wavelengths 600/535/465 nm); {stored}"
            ),
            event: format!("state=measured cutoff={joint:.3}"),
        });
    }
    // One aperture does not fit the three channels, but green's own fit
    // stands: the channel with the most signal, and the one that held on
    // the overexposed capture where red fitted above it (0.428 in its every
    // arm; E1 and M1, the same lens and framing, 0.404 and 0.408).
    let green_own = per_channel[1];
    if joint < JOINT_CEILING && green_own < JOINT_CEILING {
        return Ok(Choice {
            cutoffs: from_green(green_own),
            source: format!(
                "the green channel's own fit, with diffraction ratios for red and blue, because one \
                 aperture does not fit the three reference channels (relative residual \
                 {joint_rms:.4} over {JOINT_RESIDUAL_LIMIT}; joint green {joint:.3}; per channel \
                 {:.3}/{:.3}/{:.3}); not stored",
                per_channel[0], per_channel[1], per_channel[2]
            ),
            event: format!("state=measured cutoff={green_own:.3} fit=green"),
        });
    }
    let unmeasurable = format!(
        "the diffraction cutoff is not measurable on this stack (the one-aperture fit of the \
         reference frames {}: green {joint:.3} cycles/px; per channel {:.3}/{:.3}/{:.3})",
        if joint < JOINT_CEILING {
            format!(
                "does not fit them, relative residual {joint_rms:.4} over {JOINT_RESIDUAL_LIMIT}"
            )
        } else {
            "ran to its ceiling".to_string()
        },
        per_channel[0],
        per_channel[1],
        per_channel[2]
    );
    match stand_in(source, model, store) {
        Ok((fit, focus)) => Ok(Choice {
            cutoffs: from_green(fit.green),
            source: format!(
                "STORED fit of {} (focus {:.0}, this stack {focus:.0}; {} tiles, relative \
                 residual {:.4}; {}), because {unmeasurable}",
                fit.capture, fit.focus, fit.tiles, fit.residual, fit.origin
            ),
            // Hunt log Q25: why this stack's own fit was not used, for the
            // desktop's row (the other stored branches name theirs).
            event: format!(
                "state=stored cutoff={:.3} from={} from_focus={:.0} focus={focus:.0} fitted={joint:.3} \
                 why={}{}",
                fit.green,
                fit.capture,
                fit.focus,
                if joint < JOINT_CEILING {
                    "own-fit-mismatch"
                } else {
                    "own-fit-at-limit"
                },
                fit_tokens(&fit)
            ),
        }),
        Err(why) => Err(short_rules::skipped(
            format!(
                "optical restoration: {unmeasurable}, and no stored fit can stand in: {why}. A \
                 single-shot frame cannot sample the lens's roll-off above its 0.5 cycles/px \
                 Nyquist, and its demosaic structure reads as signal there. Measure the cutoff on \
                 a four-shot run of the same setup (STREHL_CARRY_RGB=on) and pass it as \
                 {CUTOFF_ENV}=r,g,b"
            ),
            short_rules::unmeasurable_no_stored(),
        )),
    }
}

/// Lane qf-cutoff (`steady::ENV`): the cutoff of a long stack whose joint fit
/// does not both measure (`measured`) and pass the screen. In order
/// (`steady::decide`): a screened stored fit of this gear within
/// `gear_rules::FOCUS_WINDOW` focus units ([`stand_in_screened`]), else
/// green's own fit when it stands on its own, else not restored. The joint
/// fit is never used here, so no channel that fails its own test can lift
/// the cutoff; nothing is stored and nothing is recorded.
#[allow(clippy::too_many_arguments)]
fn steady_cutoffs(
    joint: f64,
    joint_rms: f64,
    measured: bool,
    per_channel: [f64; 3],
    found: &steady::Found,
    source: Option<&Source>,
    model: &str,
    store: &Path,
) -> Result<Choice> {
    let from_green = |g: f64| -> [f64; 3] {
        std::array::from_fn(|c| g * core::WAVELENGTH_UM[1] / core::WAVELENGTH_UM[c])
    };
    let fails = if measured {
        format!(
            "its joint fit (green {joint:.3}, relative residual {joint_rms:.4}) fails the screen ({})",
            found.screen.reasons.join("; ")
        )
    } else if joint < JOINT_CEILING {
        format!(
            "its joint fit (green {joint:.3}) does not fit the reference channels (relative residual \
             {joint_rms:.4} over {JOINT_RESIDUAL_LIMIT})"
        )
    } else {
        format!("its joint fit ran to its ceiling (green {joint:.3})")
    };
    let stored = stand_in_screened(source, model, store);
    let green = &found.own[1];
    match steady::decide(measured, found.screen.pass, stored.is_ok(), green) {
        steady::Used::Stored => {
            let (fit, focus) = stored.expect("decided on a stored fit");
            Ok(Choice {
                cutoffs: from_green(fit.green),
                source: format!(
                    "STORED fit of {} (focus {:.0}, this stack {focus:.0}; {} tiles, relative residual \
                     {:.4}; {}; screened: {}), because {fails} ({}=on: a screened fit of this lens, \
                     converter and aperture within {:.0} focus units, never another focus band's); not \
                     recorded",
                    fit.capture,
                    fit.focus,
                    fit.tiles,
                    fit.residual,
                    fit.origin,
                    fit.screen.as_ref().map_or(String::new(), screen_words),
                    steady::ENV,
                    gear_rules::FOCUS_WINDOW
                ),
                event: format!(
                    "state=stored cutoff={:.3} from={} from_focus={:.0} focus={focus:.0} fitted={joint:.3} \
                     why=screen-failed{}",
                    fit.green,
                    fit.capture,
                    fit.focus,
                    fit_tokens(&fit)
                ),
            })
        }
        steady::Used::Green => Ok(Choice {
            cutoffs: from_green(green.fit),
            source: format!(
                "the green channel's own fit, with diffraction ratios for red and blue, because {fails}, \
                 no screened stored fit stands in ({}), and green's own fit stands on its own ({}=on; \
                 per channel {:.3}/{:.3}/{:.3}); not stored",
                stored.err().unwrap_or_default(),
                steady::ENV,
                per_channel[0],
                per_channel[1],
                per_channel[2]
            ),
            event: format!("state=measured cutoff={:.3} fit=green", green.fit),
        }),
        _ => Err(short_rules::skipped(
            format!(
                "optical restoration: {fails}, no screened stored fit stands in ({}), and green's own \
                 fit does not stand on its own ({:.3}); {}=on borrows no fit from another focus band",
                stored.err().unwrap_or_default(),
                green.fit,
                steady::ENV
            ),
            steady::plain_none(),
        )),
    }
}

/// Why this render keeps no cutoff for other renders: a setting that changes
/// the samples, their merge or the fit is off its default, and neither file
/// could say so. The register of switches answers for all of them; the three
/// named here are also asked through their own readers. `None` with every
/// setting at its default.
fn trial_setting() -> Option<String> {
    let mut on: Vec<String> = [
        (
            matches!(crate::site_hits::active(), Ok(true)),
            crate::site_hits::ENV,
        ),
        (crate::hot_sites::requested(), crate::hot_sites::ENV),
        (coarse_evidence::asked().is_some(), coarse_evidence::ENV),
    ]
    .into_iter()
    .filter(|(on, _)| *on)
    .map(|(_, name)| name.to_string())
    .collect();
    for name in crate::switches::trials(&crate::switches::environment()) {
        if !on.contains(&name) {
            on.push(name);
        }
    }
    (!on.is_empty()).then(|| {
        format!(
            "skipped: a trial render with {} on, whose cutoff no other render may take",
            on.join(" and ")
        )
    })
}

/// Keep a measured joint fit in the store ([`cutoffs`]), and say so for the
/// log. A fit that cannot be keyed or written is not kept; the render goes on.
fn store_fit(
    source: Option<&Source>,
    model: &str,
    green: f64,
    residual: f64,
    tiles: usize,
    path: &Path,
    screen: Option<cutoffs::Screen>,
) -> String {
    if let Some(why) = trial_setting() {
        return format!("not stored ({why})");
    }
    let Some(source) = source else {
        return "not stored (no capture recorded)".into();
    };
    let gear = match source.gear(model) {
        Ok(g) => g,
        Err(why) => return format!("not stored ({why})"),
    };
    let Some(focus) = source.focus else {
        return "not stored (the capture manifest records no focus positions)".into();
    };
    let fit = cutoffs::Fit {
        gear,
        focus,
        green,
        residual,
        tiles,
        capture: source.name.clone(),
        origin: "measured".into(),
        build: crate::VERSION.into(),
        recorded_unix_ms: std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_millis() as u64),
        screen,
    };
    match cutoffs::record(path, fit) {
        Ok(()) => format!(
            "stored for stacks that cannot measure it ({})",
            path.display()
        ),
        Err(e) => format!("NOT stored: {e:#}"),
    }
}

/// A screen's numbers, for the log.
fn screen_words(s: &cutoffs::Screen) -> String {
    format!(
        "{:.1} effective tiles, red {:.2} x green, green signal past the cutoff {}",
        s.effective_tiles,
        s.red_over_green,
        s.signal_past_cutoff
            .map_or("-".into(), |v| format!("{v:.2}"))
    )
}

/// The recorded choice of this stack (`cutoffs::CHOICES_FILE`), if any.
fn pinned_choice(source: Option<&Source>, model: &str, path: &Path) -> Option<cutoffs::Pinned> {
    let source = source?;
    let gear = source.gear(model).ok()?;
    let pins = cutoffs::load_choices(path).unwrap_or_else(|e| {
        eprintln!("optical restore : the recorded choices are unreadable ({e:#}); taken afresh");
        Vec::new()
    });
    cutoffs::recorded(&pins, &gear, &source.name).cloned()
}

/// Record the stored fit `fit` as this stack's choice, and say so.
fn pin_choice(
    source: Option<&Source>,
    model: &str,
    path: &Path,
    fit: &cutoffs::Fit,
    focus: f64,
) -> String {
    if let Some(why) = trial_setting() {
        return format!("not recorded ({why})");
    }
    let Some(source) = source else {
        return "not recorded (no capture recorded)".into();
    };
    let gear = match source.gear(model) {
        Ok(g) => g,
        Err(why) => return format!("not recorded ({why})"),
    };
    let pin = cutoffs::Pinned {
        gear,
        capture: source.name.clone(),
        focus,
        green: fit.green,
        from_capture: fit.capture.clone(),
        from_focus: fit.focus,
        build: crate::VERSION.into(),
        recorded_unix_ms: std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_millis() as u64),
    };
    match cutoffs::record_choice(path, pin) {
        Ok(()) => format!(
            "recorded for later renders of this stack ({})",
            path.display()
        ),
        Err(e) => format!("NOT recorded: {e:#}"),
    }
}

/// [`stand_in`] for the candidate (`gear_rules::STORED_WHEN_SHORT_ENV`): only
/// screened, passing records within `gear_rules::FOCUS_WINDOW` focus units
/// ([`cutoffs::nearest_screened`]); never a seed.
fn stand_in_screened(
    source: Option<&Source>,
    model: &str,
    path: &Path,
) -> std::result::Result<(cutoffs::Fit, f64), String> {
    let source = source.ok_or("no capture recorded for this render")?;
    let gear = source.gear(model)?;
    let focus = source
        .focus
        .ok_or("the capture manifest records no focus positions")?;
    let stored = cutoffs::load(path).unwrap_or_else(|e| {
        eprintln!("optical restore : the stored cutoff fits are unreadable ({e:#}); none is used");
        Vec::new()
    });
    let total = stored.len();
    cutoffs::nearest_screened(
        &stored,
        &gear,
        focus,
        &source.name,
        gear_rules::FOCUS_WINDOW,
    )
    .map(|f| (f.clone(), focus))
    .ok_or_else(|| {
        format!(
            "none of {total} stored fits is a screened fit for {} / lens {} / f/{:.1} ({}) within {:.0} \
             focus units of {focus:.0}",
            gear.camera,
            gear.lens_type3,
            gear.f_number,
            gear.model,
            gear_rules::FOCUS_WINDOW
        )
    })
}

/// Hunt log Q60: which stored fit a picture used, as tokens on its
/// restoration event, so the render's log (the picture's record) says: a
/// built-in seed or a fit a render measured, the build that recorded it and
/// when (ms since 1970; 0 for a seed). With the capture already in `from=`,
/// a measured record is named exactly.
fn fit_tokens(fit: &cutoffs::Fit) -> String {
    let token = |s: &str| -> String {
        s.chars()
            .take(40)
            .map(|c| {
                if c.is_ascii_alphanumeric() || "._-".contains(c) {
                    c
                } else {
                    '_'
                }
            })
            .collect()
    };
    let origin = fit.origin.split(':').next().unwrap_or("").trim();
    format!(
        " fit_origin={} fit_build={} fit_recorded={}",
        token(origin),
        token(&fit.build),
        fit.recorded_unix_ms
    )
}

/// The stored fit to stand in for this stack's cutoff, with this stack's
/// focus position, or why there is none.
fn stand_in(
    source: Option<&Source>,
    model: &str,
    path: &Path,
) -> std::result::Result<(cutoffs::Fit, f64), String> {
    let source = source.ok_or("no capture recorded for this render")?;
    let gear = source.gear(model)?;
    let focus = source
        .focus
        .ok_or("the capture manifest records no focus positions")?;
    let stored = cutoffs::load(path).unwrap_or_else(|e| {
        eprintln!("optical restore : the stored cutoff fits are unreadable ({e:#}); using the built-in ones only");
        Vec::new()
    });
    // A fit stored before the residual limit, and over it, does not stand in.
    let all: Vec<cutoffs::Fit> = cutoffs::candidates(stored)
        .into_iter()
        .filter(|f| f.residual <= JOINT_RESIDUAL_LIMIT)
        .collect();
    cutoffs::nearest(&all, &gear, focus, &source.name)
        .map(|f| (f.clone(), focus))
        .ok_or_else(|| {
            format!(
                "none of {} stored fits is for {} / lens {} / f/{:.1} ({}) within {:.0} focus units of {focus:.0}",
                all.len(),
                gear.camera,
                gear.lens_type3,
                gear.f_number,
                gear.model,
                cutoffs::MAX_FOCUS_DISTANCE
            )
        })
}

#[cfg(test)]
mod tests {
    // The restoration's state is one for the process, and a render beside a test
    // that sets it would restore by it: those tests run in a process of their own.
    use super::*;

    /// Lane glint-ship: the carried restoration at the wanted tiles only
    /// equals the whole image's there, bit for bit, and leaves every other
    /// sample as it was. The image holds glints (over the cap) and partial
    /// tiles and blocks at its right and bottom edges; the wanted tiles are
    /// scattered, one touching each edge.
    #[test]
    fn the_carried_restoration_at_its_tiles_equals_the_whole_images() {
        let (w, h, c) = (5 * EXTRA_TILE + 23, 4 * EXTRA_TILE + 9, 1);
        let r = 9;
        let side = 2 * r + 1;
        let kernel = core::Kernel {
            radius: r,
            taps: (0..side * side)
                .map(|i| ((i * 7919) % 211) as f32 / 211.0 - 0.3)
                .collect(),
            band_error: 0.0,
            max_error: 0.0,
            delivered: 1.0,
        };
        let img: Vec<f32> = (0..w * h * 3)
            .map(|i| {
                let v = ((i * 40_503) % 65_521) as f32 * 0.01 - 20.0;
                if i % 997 == 5 { v + 9000.0 } else { v }
            })
            .collect();
        let (off, times) = (2.5f32, 4.0f32);
        // The whole image's path (`restore`'s channel, carried).
        let x: Vec<f32> = img.as_chunks::<3>().0.iter().map(|p| p[c]).collect();
        let root: Vec<f32> = x.iter().map(|v| (v.max(0.0) + off).sqrt()).collect();
        let (capped, excess) = split_glints(&x, &root, w, h, off, times);
        let y = core::convolve(&capped, w, h, &kernel);
        let whole: Vec<f32> = y
            .iter()
            .zip(&excess)
            .map(|(y, s)| (y.max(0.0) + s).powi(2) - off)
            .collect();
        let (tw, th) = (w.div_ceil(EXTRA_TILE), h.div_ceil(EXTRA_TILE));
        let wanted: Vec<bool> = (0..tw * th)
            .map(|t| [2, 9, 17, tw * th - 1].contains(&t))
            .collect();
        let mut sparse = img.clone();
        let n = carry_where(&mut sparse, w, c, off, times, &kernel, &wanted, None).unwrap();
        assert!(n > 0, "some glint is carried in the wanted tiles");
        let mut checked = 0;
        for (i, p) in sparse.as_chunks::<3>().0.iter().enumerate() {
            let t = (i / w / EXTRA_TILE) * tw + (i % w) / EXTRA_TILE;
            for k in 0..3 {
                let expect = if wanted[t] && k == c {
                    whole[i]
                } else {
                    img[3 * i + k]
                };
                assert_eq!(p[k].to_bits(), expect.to_bits(), "pixel {i} channel {k}");
            }
            checked += usize::from(wanted[t]);
        }
        assert!(checked > 4 * EXTRA_TILE * EXTRA_TILE / 2);
        // Wanting every tile is the whole image's path.
        let mut all = img.clone();
        carry_where(
            &mut all,
            w,
            c,
            off,
            times,
            &kernel,
            &vec![true; tw * th],
            None,
        )
        .unwrap();
        for (i, p) in all.as_chunks::<3>().0.iter().enumerate() {
            assert_eq!(p[c].to_bits(), whole[i].to_bits(), "pixel {i}");
        }
    }

    /// GR1: with nothing over the cap the split is the identity (the filtered
    /// part is the whole root, nothing carried); a glint is carried only
    /// where it exceeds 8 times the body, and the two parts always add back
    /// to the root exactly, so an identity filter returns the input.
    #[test]
    fn the_glint_split_carries_only_the_excess_and_adds_back() {
        let (w, h) = (128usize, 96usize);
        let off = 25.0f32;
        let body: Vec<f32> = (0..w * h)
            .map(|i| {
                400.0 + 50.0 * ((i % w) as f32 * 0.3).sin() + 30.0 * ((i / w) as f32 * 0.2).cos()
            })
            .collect();
        let root = |x: &[f32]| {
            x.iter()
                .map(|v| (v.max(0.0) + off).sqrt())
                .collect::<Vec<_>>()
        };
        let (d, s) = split_glints(&body, &root(&body), w, h, off, BODY_CAP);
        assert!(
            s.iter().all(|v| *v == 0.0),
            "a body under the cap carried something"
        );
        assert_eq!(d, root(&body));
        let mut glint = body.clone();
        for y in 40..44 {
            for x in 60..64 {
                glint[y * w + x] = 40.0 * 16000.0;
            }
        }
        let r = root(&glint);
        let (d, s) = split_glints(&glint, &r, w, h, off, BODY_CAP);
        let carried: Vec<usize> = (0..w * h).filter(|&i| s[i] > 0.0).collect();
        assert_eq!(carried.len(), 16, "only the glint is carried");
        assert!(
            carried
                .iter()
                .all(|&i| (40..44).contains(&(i / w)) && (60..64).contains(&(i % w)))
        );
        let cap = d[42 * w + 62];
        assert!(
            cap * cap < BODY_CAP * 520.0 + off && cap * cap > BODY_CAP * 300.0,
            "cap {}",
            cap * cap
        );
        for i in 0..w * h {
            let back = (d[i] + s[i]).powi(2) - off;
            assert!(
                (back - glint[i]).abs() <= 1e-3 * glint[i].max(1.0),
                "{i}: {back} vs {}",
                glint[i]
            );
        }
    }

    /// GR2: one hot sample in one image masks a guard square in every
    /// image alike; the masked samples take each plane's median of the rest;
    /// too many hot samples refuse the tile; no mask borrows the planes.
    #[test]
    fn a_capped_tile_masks_the_same_samples_everywhere() {
        let n = SIDE * SIDE;
        let plane = |seed: f32| -> Vec<f32> { (0..n).map(|i| seed + (i % 7) as f32).collect() };
        let a = vec![plane(10.0), plane(20.0)];
        let mut b = vec![plane(10.0), plane(20.0)];
        let (cx, cy) = (40usize, 50usize);
        b[1][cy * SIDE + cx] = 1000.0;
        let mask = capped_mask(&[&a, &b], 500.0).expect("one glint is a small share");
        let side = 2 * CAPPED_GUARD + 1;
        assert_eq!(mask.iter().filter(|&&m| m).count(), side * side);
        assert!(mask[(cy + CAPPED_GUARD) * SIDE + cx - CAPPED_GUARD]);
        assert!(!mask[(cy + CAPPED_GUARD + 1) * SIDE + cx]);
        let ma = masked(&a, Some(&mask));
        let mb = masked(&b, Some(&mask));
        assert_eq!(
            mb[1][cy * SIDE + cx],
            ma[1][cy * SIDE + cx],
            "same fill in both images"
        );
        assert!(ma[1][cy * SIDE + cx] >= 20.0 && ma[1][cy * SIDE + cx] <= 26.0);
        assert_eq!(ma[0][0], a[0][0], "unmasked samples are kept");
        assert!(matches!(masked(&a, None), std::borrow::Cow::Borrowed(_)));
        let mut many = vec![plane(0.0)];
        for i in (0..n).step_by(16) {
            many[0][i] = 1000.0;
        }
        assert!(
            capped_mask(&[&many], 500.0).is_none(),
            "a tile full of glints is refused"
        );
    }

    #[test]
    fn a_base_that_clips_every_tile_is_tested_at_the_next_ceiling() {
        // Fix round 2 (E1): every planned tile holds a merged sample at twice
        // the base's range, which a rung four times shorter measured (the
        // body); three also hold a glint at 50 x. At the base's range all are
        // refused (the bug: no restoration); `step` tests at the 4x rung's
        // ceiling, where the glints' three are still refused; `fused` at the
        // shortest's, where none is.
        let (w, h) = (14 * TP, 4 * TP);
        let range = 1000.0f32;
        let origins: Vec<(usize, usize)> = (0..12).map(|i| (TP + i * TP, TP)).collect();
        let mut planes = vec![vec![100.0f32; w * h]; 4];
        let put = |planes: &mut [Vec<f32>], (x0, y0): (usize, usize), v: f32| {
            planes[1][(y0 + 3) * w + x0 + 5] = v;
        };
        for &o in &origins {
            put(&mut planes, o, 2.0 * range);
        }
        for &o in &origins[..3] {
            planes[2][(o.1 + 9) * w + o.0 + 9] = 50.0 * range;
        }
        let count = |planes: &[Vec<f32>], clip: f32| {
            origins
                .iter()
                .filter(|&&(x0, y0)| !clipped(planes, w, clip, x0, y0))
                .count()
        };
        let ladder = [1.0f32, 4.0, 64.0];
        let base = CLIP_FRACTION * range;
        assert_eq!(count(&planes, base), 0, "the bug: every tile refused");
        let step = clip_level(range, &ladder, ClipMode::Step, |c| count(&planes, c));
        assert_eq!(step, CLIP_FRACTION * (range * 4.0));
        assert_eq!(count(&planes, step), 9);
        let fused = clip_level(range, &ladder, ClipMode::Fused, |c| count(&planes, c));
        assert_eq!(fused, CLIP_FRACTION * (range * 64.0));
        assert_eq!(count(&planes, fused), 12);
        assert_eq!(
            clip_level(range, &ladder, ClipMode::Base, |c| count(&planes, c)),
            base
        );
        // Enough tiles at the base's range (nine with nothing over it): the
        // base's range, bit for bit, as without fusion.
        for &o in &origins[3..] {
            put(&mut planes, o, 100.0);
        }
        for mode in [ClipMode::Step, ClipMode::Base] {
            let clip = clip_level(range, &ladder, mode, |c| count(&planes, c));
            assert_eq!(clip.to_bits(), base.to_bits(), "{mode:?}");
        }
        for mode in [ClipMode::Step, ClipMode::Fused, ClipMode::Base] {
            let clip = clip_level(range, &[1.0], mode, |c| count(&planes, c));
            assert_eq!(clip.to_bits(), base.to_bits(), "{mode:?}");
        }
        // Nothing cool at any ceiling: the shortest's, as `fused`.
        let all_hot = |_: f32| 0;
        assert_eq!(
            clip_level(range, &ladder, ClipMode::Step, all_hot),
            CLIP_FRACTION * (range * 64.0)
        );
    }

    /// Fix round 2, afternoon (the 1.6 s overexposed capture): a refused
    /// plane holds only the tiles drawn from its frame (and one either side)
    /// at the base's range; the rest take the step. With nothing refused the
    /// levels are `clip_level`'s, bit for bit. Control: under `base` every
    /// tile is at the base's range.
    #[test]
    fn a_refused_plane_holds_only_its_own_tiles_at_the_base() {
        let (w, h) = (14 * TP, 4 * TP);
        let range = 1000.0f32;
        let base = CLIP_FRACTION * range;
        let mut planes = vec![vec![100.0f32; w * h]; 3];
        // Twelve tiles, tile i in focus at frames (i, i + 1); each holds a
        // sample at twice the base's range (the body a shorter rung measured).
        let tiles: Vec<ClipTile> = (0..12)
            .map(|i| ((TP + i * TP, TP), (i.saturating_sub(1), i + 2)))
            .collect();
        for &((x0, y0), _) in &tiles {
            planes[1][(y0 + 3) * w + x0 + 5] = 2.0 * range;
        }
        let ladder = [1.0f32, 4.0, 64.0];
        let step = CLIP_FRACTION * (range * 4.0);
        // Nothing refused: every tile at the step, as `clip_level` alone.
        let levels = tile_levels(&planes, w, range, &tiles, &ladder, &[], ClipMode::Step);
        let alone = clip_level(range, &ladder, ClipMode::Step, |c| {
            tiles
                .iter()
                .filter(|&&((x0, y0), _)| !clipped(&planes, w, c, x0, y0))
                .count()
        });
        assert!(levels.iter().all(|l| l.to_bits() == alone.to_bits()));
        assert_eq!(alone, step);
        // Frame 3 refused: tiles 1 to 4 (frames 0-3 .. 3-6) are held at the
        // base and refused; the other eight still measure at the step.
        let levels = tile_levels(&planes, w, range, &tiles, &ladder, &[3], ClipMode::Step);
        let held: Vec<usize> = (0..12).filter(|&i| levels[i] == base).collect();
        assert_eq!(held, vec![1, 2, 3, 4]);
        assert!(
            (0..12)
                .filter(|i| !held.contains(i))
                .all(|i| levels[i] == step)
        );
        let cool = tiles
            .iter()
            .zip(&levels)
            .filter(|&(&((x0, y0), _), &c)| !clipped(&planes, w, c, x0, y0))
            .count();
        assert_eq!(cool, 8);
        // Refused frames everywhere: fewer than MIN_TILES cool at any
        // ceiling, so the unheld tiles take the last (as `clip_level`).
        let levels = tile_levels(
            &planes,
            w,
            range,
            &tiles,
            &ladder,
            &[1, 5, 9],
            ClipMode::Step,
        );
        let unheld: Vec<f32> = levels.iter().copied().filter(|&l| l != base).collect();
        assert!(unheld.len() < MIN_TILES, "{levels:?}");
        assert!(unheld.iter().all(|&l| l == CLIP_FRACTION * (range * 64.0)));
        // Control: `base` holds every tile.
        let levels = tile_levels(&planes, w, range, &tiles, &ladder, &[], ClipMode::Base);
        assert!(levels.iter().all(|&l| l == base));
    }

    /// Perf lane 2026-12-07: a tile is refused near clipping exactly when a
    /// merged sample over the clip lies in its crop (core and margin), and a
    /// refused tile's frames are neither planned for the gather nor filled by
    /// it. Controls: the same sample one px outside the crop, and at the clip.
    #[test]
    fn a_tile_near_clipping_is_refused_and_not_gathered() {
        if !crate::test_alone::alone(
            "merge_cmd::optical_restore::tests::a_tile_near_clipping_is_refused_and_not_gathered",
        ) {
            return;
        }
        let (w, h) = (8 * TP, 6 * TP);
        let (x0, y0) = (2 * TP, 2 * TP);
        let mut planes = vec![vec![0.0f32; w * h], vec![0.0f32; w * h]];
        assert!(!clipped(&planes, w, 0.5, x0, y0));
        // Inside the margin, left of the core: hot.
        planes[1][(y0 + 3) * w + x0 - MARGIN] = 0.6;
        assert!(clipped(&planes, w, 0.5, x0, y0));
        // At the clip, not over it: not hot.
        assert!(!clipped(&planes, w, 0.6, x0, y0));
        // One px further out: outside the crop.
        planes[1][(y0 + 3) * w + x0 - MARGIN] = 0.0;
        planes[1][(y0 + 3) * w + x0 - MARGIN - 1] = 0.6;
        assert!(!clipped(&planes, w, 0.5, x0, y0));
        // Below the crop's last row: outside; on it: inside.
        planes[0][(y0 + TP + MARGIN) * w + x0] = 0.6;
        assert!(!clipped(&planes, w, 0.5, x0, y0));
        planes[0][(y0 + TP + MARGIN - 1) * w + x0] = 0.6;
        assert!(clipped(&planes, w, 0.5, x0, y0));

        // Through the render's state: one hot tile and one cool one.
        let cool = (4 * TP, 2 * TP);
        let tile = |(x0, y0): (usize, usize), frames: [usize; 2]| Tile {
            x0,
            y0,
            frames,
            reference: [None, None],
            refused_hot: false,
        };
        *state() = Some(State {
            width: w,
            tiles: vec![tile((x0, y0), [3, 4]), tile(cool, [4, 5])],
            ..State::default()
        });
        // range 1: the clip is CLIP_FRACTION (0.8); the hot sample is 0.9.
        planes[0][(y0 + TP + MARGIN - 1) * w + x0] = 0.9;
        refuse_hot_tiles(&planes, 1.0).unwrap();
        let windows: Vec<usize> = reference_windows().into_iter().map(|(k, _)| k).collect();
        assert_eq!(
            windows,
            vec![4, 5],
            "only the cool tile's frames are gathered"
        );
        let frame: Vec<Vec<f32>> = vec![vec![1.0; w * h]; 2];
        observe(4, &frame);
        {
            let st = state();
            let st = st.as_ref().unwrap();
            assert!(st.tiles[0].refused_hot && !st.tiles[1].refused_hot);
            assert!(
                st.tiles[0].reference[1].is_none(),
                "the refused tile is not filled"
            );
            assert!(st.tiles[1].reference[0].is_some());
        }
        *state() = None;
    }

    /// Lane gate-windows, round 5: on member 1's plan the near-clip verdicts
    /// are member 1's maxima of the tile's reference frames, whatever the
    /// merged planes show: hot in the merge but cool in member 1 is kept,
    /// cool in the merge but hot in member 1 of either reference frame is
    /// refused, and a reference frame never measured refuses its tile.
    #[test]
    fn a_member_plan_refuses_on_member_1s_maxima() {
        if !crate::test_alone::alone(
            "merge_cmd::optical_restore::tests::a_member_plan_refuses_on_member_1s_maxima",
        ) {
            return;
        }
        let (w, h) = (8 * TP, 6 * TP);
        let (tw, th) = (w / TP, h / TP);
        let tile = |(x0, y0): (usize, usize), frames: [usize; 2]| Tile {
            x0,
            y0,
            frames,
            reference: [None, None],
            refused_hot: false,
        };
        let (a, b, c) = ((2 * TP, 2 * TP), (4 * TP, 2 * TP), (4 * TP, 3 * TP));
        *state() = Some(State {
            width: w,
            tiles: vec![tile(a, [3, 4]), tile(b, [4, 5]), tile(c, [6, 7])],
            ..State::default()
        });
        // Member 1's maxima: frame 5 hot at b; frame 7 never measured.
        let frames = 8;
        let mut max = vec![0.1f32; frames * tw * th];
        let at = |(x0, y0): (usize, usize)| (y0 / TP) * tw + x0 / TP;
        max[5 * tw * th + at(b)] = 0.9;
        for v in &mut max[7 * tw * th..] {
            *v = f32::NAN;
        }
        fix_plan(tw, th, max);
        // The merged planes: hot at a only. Three tiles are fewer than
        // MIN_TILES, so member 1's verdicts are read with the fallback off
        // (lane restore-plan; its own test covers the fallback).
        let mut planes = vec![vec![0.0f32; w * h]; 2];
        planes[0][(a.1 + 3) * w + a.0 + 3] = 0.9;
        refuse_hot_tiles_with(&planes, 1.0, false).unwrap();
        {
            let st = state();
            let got: Vec<bool> = st
                .as_ref()
                .unwrap()
                .tiles
                .iter()
                .map(|t| t.refused_hot)
                .collect();
            assert_eq!(got, vec![false, true, true]);
        }
        *state() = None;
        *fixed() = None;
    }

    /// Lane restore-plan: under windows-first, a member-1 plan that leaves
    /// fewer than [`MIN_TILES`] tiles cool is judged as the witness path
    /// judges (the merged planes, the `step` level); one that leaves
    /// [`MIN_TILES`] keeps member 1's verdicts; `off` keeps them always. A
    /// tile hot in the merged planes too stays refused.
    #[test]
    fn a_member_plan_short_of_cool_tiles_is_judged_on_the_merged_planes() {
        if !crate::test_alone::alone(
            "merge_cmd::optical_restore::tests::a_member_plan_short_of_cool_tiles_is_judged_on_the_merged_planes",
        ) {
            return;
        }
        let (w, h) = (12 * TP, 6 * TP);
        let (tw, th) = (w / TP, h / TP);
        let corners: Vec<(usize, usize)> = (0..10).map(|i| ((1 + i) * TP, 2 * TP)).collect();
        let at = |(x0, y0): (usize, usize)| (y0 / TP) * tw + x0 / TP;
        // Merged planes: cool everywhere but the last tile.
        let mut planes = vec![vec![0.0f32; w * h]; 2];
        let last = corners[9];
        planes[1][(last.1 + 5) * w + last.0 + 5] = 0.95;
        let run = |cool_in_member: usize, fallback: bool| -> (Vec<bool>, bool) {
            *state() = Some(State {
                width: w,
                tiles: corners
                    .iter()
                    .map(|&(x0, y0)| Tile {
                        x0,
                        y0,
                        frames: [2, 3],
                        reference: [None, None],
                        refused_hot: false,
                    })
                    .collect(),
                ..State::default()
            });
            let mut max = vec![0.1f32; 4 * tw * th];
            for &c in &corners[cool_in_member..] {
                max[2 * tw * th + at(c)] = 0.9;
            }
            fix_plan(tw, th, max);
            refuse_hot_tiles_with(&planes, 1.0, fallback).unwrap();
            let got = state()
                .as_ref()
                .unwrap()
                .tiles
                .iter()
                .map(|t| t.refused_hot)
                .collect();
            let member = plan_fixed();
            *state() = None;
            *fixed() = None;
            (got, member)
        };
        // 7 cool in member 1: judged on the merged planes; only the tile hot
        // there too is refused, and the plan is no longer member 1's.
        let (got, member) = run(7, true);
        assert_eq!(got, (0..10).map(|i| i == 9).collect::<Vec<_>>());
        assert!(!member);
        // Off: member 1's verdicts, as before.
        let (got, member) = run(7, false);
        assert_eq!(got, (0..10).map(|i| i >= 7).collect::<Vec<_>>());
        assert!(member);
        // Exactly 8 cool: member 1's verdicts whatever the switch.
        let (got, member) = run(8, true);
        assert_eq!(got, (0..10).map(|i| i >= 8).collect::<Vec<_>>());
        assert!(member);
    }

    /// Lane restore-plan: a stack short in member 1 and short in the merged
    /// planes too (no rung lifts it: a base clipped everywhere) keeps member
    /// 1's verdicts, so it renders exactly as before.
    #[test]
    fn a_member_plan_short_either_way_keeps_member_1s_verdicts() {
        if !crate::test_alone::alone(
            "merge_cmd::optical_restore::tests::a_member_plan_short_either_way_keeps_member_1s_verdicts",
        ) {
            return;
        }
        let (w, h) = (12 * TP, 6 * TP);
        let (tw, th) = (w / TP, h / TP);
        let corners: Vec<(usize, usize)> = (0..10).map(|i| ((1 + i) * TP, 2 * TP)).collect();
        let at = |(x0, y0): (usize, usize)| (y0 / TP) * tw + x0 / TP;
        // Merged planes hot at the last three tiles: 7 cool there.
        let mut planes = vec![vec![0.0f32; w * h]; 2];
        for &(x0, y0) in &corners[7..] {
            planes[0][(y0 + 5) * w + x0 + 5] = 0.95;
        }
        *state() = Some(State {
            width: w,
            tiles: corners
                .iter()
                .map(|&(x0, y0)| Tile {
                    x0,
                    y0,
                    frames: [2, 3],
                    reference: [None, None],
                    refused_hot: false,
                })
                .collect(),
            ..State::default()
        });
        // Member 1 hot at all but the first two tiles.
        let mut max = vec![0.1f32; 4 * tw * th];
        for &c in &corners[2..] {
            max[2 * tw * th + at(c)] = 0.9;
        }
        fix_plan(tw, th, max);
        refuse_hot_tiles_with(&planes, 1.0, true).unwrap();
        let got: Vec<bool> = state()
            .as_ref()
            .unwrap()
            .tiles
            .iter()
            .map(|t| t.refused_hot)
            .collect();
        assert_eq!(got, (0..10).map(|i| i >= 2).collect::<Vec<_>>());
        assert!(plan_fixed(), "the plan stays member 1's");
        *state() = None;
        *fixed() = None;
    }

    /// Perf lane 2026-12-07, `STREHL_REFERENCE_PREDICT=cool`: every tile is
    /// predicted at the filled focus whether or not its cells are confident;
    /// the preview's hot tiles are dropped; a frame is captured from 3 before
    /// to 6 after the rounded focus. `confident` keeps the old rule.
    #[test]
    fn the_cool_prediction_takes_every_tile_but_the_hot_ones() {
        if !crate::test_alone::alone(
            "merge_cmd::optical_restore::tests::the_cool_prediction_takes_every_tile_but_the_hot_ones",
        ) {
            return;
        }
        let (w, h, cell) = (6 * TP, 4 * TP, 8);
        let (cw, ch) = (w / cell, h / cell);
        let depth = vec![10.4f32; cw * ch];
        let confident = vec![false; cw * ch];
        // SAFETY: test-only; this process runs no other test.
        unsafe { std::env::set_var(PREDICT_ENV, "confident") };
        assert_eq!(predict(w, h, cw, cell, &depth, &confident), 0);
        unsafe { std::env::remove_var(PREDICT_ENV) };
        // 4 x 2 interior tiles.
        assert_eq!(predict(w, h, cw, cell, &depth, &confident), 8);
        let mut planes = vec![vec![0.0f32; w * h]];
        planes[0][(TP + 5) * w + TP + 5] = 0.9;
        keep_cool_predictions(&planes, w, 1.0).unwrap();
        *state() = Some(State::default());
        let at = |k: usize| capture_windows(k).len();
        assert_eq!(
            (at(6), at(7), at(16), at(17)),
            (0, 7, 7, 0),
            "7 of 8 tiles, frames 7..=16"
        );
        assert!(
            !capture_windows(10).contains(&(TP, TP)),
            "the hot tile is not captured"
        );
        *state() = None;
        clear_prediction();
    }

    /// E11: a failed device convolution hands over to the CPU (said once a
    /// process in the log); a result is passed through.
    #[cfg(feature = "gpu")]
    #[test]
    fn a_failed_device_convolution_hands_over_to_the_cpu() {
        assert_eq!(
            device_or_say::<_, String>(Ok(vec![1.0f32])),
            Some(vec![1.0])
        );
        assert_eq!(device_or_say::<Vec<f32>, _>(Err("no adapter")), None);
        assert_eq!(device_or_say::<Vec<f32>, _>(Err("again")), None);
    }

    #[test]
    fn the_identity_kernel_adds_no_noise_and_a_sharpener_does() {
        let mut taps = vec![0f32; 9];
        taps[4] = 1.0;
        let k = |taps: Vec<f32>| core::Kernel {
            radius: 1,
            taps,
            band_error: 0.0,
            max_error: 0.0,
            delivered: 1.0,
        };
        assert_eq!(increment_power(&k(taps.clone())), 0.0);
        // 2 at the centre, -0.25 on the four sides: (2 - 1)^2 + 4 x 0.0625.
        let sharp = vec![0.0, -0.25, 0.0, -0.25, 2.0, -0.25, 0.0, -0.25, 0.0];
        assert!((increment_power(&k(sharp)) - 1.25).abs() < 1e-6);
    }

    /// The noise gate leaves an increment no larger than the model's noise
    /// would make alone (weight near 0) and passes one well above it (near
    /// 1): a planted increment of the predicted noise power, then of 25
    /// times it, on a flat level.
    #[test]
    fn the_noise_gate_drops_noise_sized_increments_and_keeps_detail() {
        let (w, h) = (96usize, 96usize);
        let scale = 1.0e-4f32;
        let noise = (0.4f32, 3.0f32);
        let level_dn = 400.0f32;
        let x = vec![level_dn * scale; w * h];
        let vr =
            scale * (noise.0 * level_dn + noise.1 * noise.1) / (4.0 * (level_dn + ROOT_OFFSET_DN));
        let base = vec![(level_dn * scale + ROOT_OFFSET_DN * scale).sqrt(); w * h];
        let power = 1.25f32;
        // A deterministic uniform deviate of unit variance.
        let mut s = 12345u64;
        let mut unit = || {
            s = s
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((s >> 40) as f32 / (1u64 << 24) as f32 - 0.5) * 12f32.sqrt()
        };
        let d: Vec<f32> = (0..w * h).map(|_| unit()).collect();
        let gate = NoiseGate {
            lambda: 1.0,
            sigma: NOISE_GATE_SIGMA,
        };
        let mean_k = |amp: f32| {
            let f: Vec<f32> = base.iter().zip(&d).map(|(b, d)| b + amp * d).collect();
            let k = gate_weights(&x, &base, &f, w, h, scale, noise, power, gate);
            k.iter().map(|v| f64::from(*v)).sum::<f64>() / k.len() as f64
        };
        let at_noise = mean_k((power * vr).sqrt());
        let at_detail = mean_k((25.0 * power * vr).sqrt());
        assert!(at_noise < 0.25, "noise-sized increment kept at {at_noise}");
        assert!(
            at_detail > 0.9,
            "detail-sized increment kept at {at_detail}"
        );
    }

    #[test]
    fn restore_device_refuses_a_typo_and_keeps_its_values() {
        assert!(!restore_device_off_from(None).unwrap());
        for on in ["", "on", "1", " on "] {
            assert!(!restore_device_off_from(Some(on)).unwrap(), "{on:?}");
        }
        assert!(restore_device_off_from(Some("off")).unwrap());
        assert!(restore_device_off_from(Some(" off\n")).unwrap());
        for typo in ["of", "0", "OFF", "cpu"] {
            let err = restore_device_off_from(Some(typo)).unwrap_err().to_string();
            assert!(err.starts_with("STREHL_RESTORE_DEVICE="), "{typo:?}: {err}");
        }
    }

    fn weevil() -> Source {
        Source {
            name: "stack-weevil".into(),
            camera: Some("ILCE-7CR".into()),
            lens_type3: Some(33094),
            lens_model: None,
            f_number: Some(5.6),
            focus: Some(25_175.0),
        }
    }

    fn store(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "strehl-optical-choice-{name}-{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        dir.join(cutoffs::STORE_FILE)
    }

    /// `--detail`'s spellings: the three names, a budget number in range,
    /// and refusals for anything else.
    #[test]
    fn detail_names_and_budgets_parse() {
        assert_eq!(Detail::parse("natural").unwrap(), Detail::Natural);
        assert_eq!(
            Detail::parse("safe").unwrap(),
            Detail::Budget {
                name: "safe",
                budget: SAFE_BUDGET
            }
        );
        assert_eq!(
            Detail::parse("crisp").unwrap(),
            Detail::Budget {
                name: "crisp",
                budget: CRISP_BUDGET
            }
        );
        assert_eq!(
            Detail::parse("2.5").unwrap(),
            Detail::Budget {
                name: "given",
                budget: 2.5
            }
        );
        for bad in ["sharp", "0.9", "7", "NaN"] {
            assert!(Detail::parse(bad).is_err(), "{bad}");
        }
    }

    /// The joint fit over planted spectra: three channels with no roll-off.
    fn fitted_on(signals: [Vec<f64>; 3]) -> Fitted {
        let c = core::centres();
        let (green, residual) = core::fit_cutoff_joint(&c, [&signals[0], &signals[1], &signals[2]]);
        Fitted {
            green,
            residual,
            per_channel: [green; 3],
            tiles: 50,
        }
    }

    /// A spectrum with no roll-off runs the fit to its ceiling; the nearest
    /// stored fit for the same gear stands in, and the log and the desktop's
    /// report both name it.
    #[test]
    fn a_short_stack_takes_the_stored_fit_even_when_its_own_fit_stands() {
        let path = store("short");
        let fitted = Fitted {
            green: 0.45,
            residual: 0.01,
            per_channel: [0.42, 0.45, 0.52],
            tiles: 3,
        };
        // Not short: its own joint fit, as today.
        let own = choose_cutoffs_short(
            fitted,
            None,
            Some(&weevil()),
            "diffraction",
            &path,
            None,
            None,
        )
        .unwrap();
        assert!(own.event.starts_with("state=measured"), "{}", own.event);
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
        // Short: seeds do not stand in on the candidate's path; a screened,
        // passing record near this focus does, and the log says why.
        let short = || Fitted {
            green: 0.45,
            residual: 0.01,
            per_channel: [0.42, 0.45, 0.52],
            tiles: 3,
        };
        let none = choose_cutoffs_short(
            short(),
            None,
            Some(&weevil()),
            "diffraction",
            &path,
            Some(3),
            None,
        )
        .err()
        .expect("the seeds are not screened")
        .to_string();
        assert!(none.contains("no stored fit"), "{none}");
        let mut good = weevil();
        good.name = "stack-good".into();
        good.focus = Some(25_400.0);
        let pass = gear_rules::screen(0.452, [0.412, 0.432, 0.444], 8.8, Some(0.05));
        let _ = store_fit(
            Some(&good),
            "diffraction",
            0.452,
            0.004,
            13,
            &path,
            Some(pass),
        );
        let c = choose_cutoffs_short(
            short(),
            None,
            Some(&weevil()),
            "diffraction",
            &path,
            Some(3),
            None,
        )
        .unwrap();
        assert!(
            c.event.starts_with("state=stored cutoff=0.452"),
            "{}",
            c.event
        );
        assert!(c.source.contains("only 3 usable"), "{}", c.source);
        assert_eq!(
            cutoffs::load(&path).unwrap().len(),
            1,
            "a short stack stores nothing"
        );
        // A measured fit that fails the screen is not stored.
        let fail = gear_rules::screen(0.572, [0.612, 0.472, 0.544], 4.5, Some(0.2));
        let mut b5 = weevil();
        b5.name = "stack-b5".into();
        let m = choose_cutoffs_short(
            Fitted {
                green: 0.572,
                residual: 0.02,
                per_channel: [0.612, 0.472, 0.544],
                tiles: 8,
            },
            None,
            Some(&b5),
            "diffraction",
            &path,
            None,
            Some(fail),
        )
        .unwrap();
        assert!(
            m.source.contains("not stored: it fails the screen"),
            "{}",
            m.source
        );
        assert_eq!(cutoffs::load(&path).unwrap().len(), 1);
        // Short and no stored fit for the gear: an error that says both.
        let mut far = weevil();
        far.f_number = Some(11.0);
        let err = choose_cutoffs_short(
            short(),
            None,
            Some(&far),
            "diffraction",
            &path,
            Some(3),
            None,
        )
        .err()
        .expect("no stored fit for f/11")
        .to_string();
        assert!(err.contains("only 3 usable"), "{err}");
        assert!(err.contains("no stored fit"), "{err}");
    }

    /// Lane qf-cutoff: the close-up's full render as its log read it
    /// (qh-capture's review): joint 0.460 within the residual limit, per
    /// channel R 0.400 / G 0.428 / B 0.764, blue with no zero inside the fit
    /// window, 2.5 effective tiles.
    fn close_up() -> (Fitted, steady::Found) {
        let own = [0.400, 0.428, 0.764];
        (
            Fitted {
                green: 0.460,
                residual: 0.012,
                per_channel: own,
                tiles: 9,
            },
            steady::Found {
                screen: gear_rules::screen(0.460, own, 2.5, Some(0.1)),
                own: [
                    steady::Own::of(0.400, Some(0.396), None),
                    steady::Own::of(0.428, Some(0.427), Some(0.1)),
                    steady::Own::of(0.764, None, None),
                ],
            },
        )
    }

    fn the_close_up() -> Source {
        Source {
            name: "stack-close-up".into(),
            camera: Some("ILCE-7CR".into()),
            lens_type3: Some(33094),
            lens_model: None,
            f_number: Some(8.0),
            focus: Some(60_535.5),
        }
    }

    /// A screened, passing fit of `capture` at `focus` for the gear of
    /// `like`, stored at `path`.
    fn store_screened(path: &Path, like: &Source, capture: &str, focus: f64, green: f64) {
        let mut s = like.clone();
        s.name = capture.into();
        s.focus = Some(focus);
        let pass = gear_rules::screen(green, [green * 0.94, green, green * 1.1], 20.0, Some(0.05));
        assert!(pass.pass);
        let words = store_fit(Some(&s), "diffraction", green, 0.004, 40, path, Some(pass));
        assert!(words.starts_with("stored"), "{words}");
    }

    /// Rule test 1: a channel that fails its own test cannot lift the
    /// cutoff. Today the close-up restores on the joint 0.460 that blue's
    /// 0.764 lifted; under the rule, with nothing stored near, on green's own
    /// 0.428; with a screened fit of the gear stored 721 units away, on that.
    /// Without blue's lift the joint and green's own fit would not differ by
    /// this much (the screen fails here on effective tiles alone).
    #[test]
    fn a_failed_channel_cannot_lift_the_joint_cutoff() {
        let path = store("steady-lift");
        let (fitted, found) = close_up();
        assert!(!found.own[2].stands() && found.own[1].stands() && !found.screen.pass);
        let today = choose_cutoffs_short(
            fitted,
            None,
            Some(&the_close_up()),
            "diffraction",
            &path,
            None,
            Some(found.screen.clone()),
        )
        .unwrap();
        assert!(
            (today.cutoffs[1] - 0.460).abs() < 1e-12,
            "{:?}",
            today.cutoffs
        );
        let (fitted, found) = close_up();
        let steady = choose_cutoffs_steady(
            fitted,
            None,
            Some(&the_close_up()),
            "diffraction",
            &path,
            None,
            Some(found.screen.clone()),
            Some(&found),
        )
        .unwrap();
        assert!(
            (steady.cutoffs[1] - 0.428).abs() < 1e-12,
            "{:?}",
            steady.cutoffs
        );
        assert_eq!(steady.event, "state=measured cutoff=0.428 fit=green");
        assert_eq!(steady::Used::of_event(&steady.event), steady::Used::Green);
        assert!(
            steady.source.contains("green's own fit stands"),
            "{}",
            steady.source
        );
        assert!(
            cutoffs::load(&path).unwrap().is_empty(),
            "nothing is stored"
        );
        // A screened fit of the gear in the focus band stands in first.
        store_screened(&path, &the_close_up(), "stack-held", 59_814.0, 0.436);
        let (fitted, found) = close_up();
        let stored = choose_cutoffs_steady(
            fitted,
            None,
            Some(&the_close_up()),
            "diffraction",
            &path,
            None,
            Some(found.screen.clone()),
            Some(&found),
        )
        .unwrap();
        assert!(
            (stored.cutoffs[1] - 0.436).abs() < 1e-12,
            "{:?}",
            stored.cutoffs
        );
        assert!(
            stored
                .event
                .starts_with("state=stored cutoff=0.436 from=stack-held from_focus=59814"),
            "{}",
            stored.event
        );
        // Hunt log Q60: the stored fit's identity follows the reason.
        assert!(
            stored.event.contains(" why=screen-failed fit_origin=")
                && stored.event.contains(" fit_recorded="),
            "{}",
            stored.event
        );
        // Green failing its own test too, and nothing stored: not restored.
        let empty = store("steady-lift-none");
        let (fitted, mut found) = close_up();
        found.own[1] = steady::Own::of(0.428, Some(0.427), Some(1.6));
        let err = choose_cutoffs_steady(
            fitted,
            None,
            Some(&the_close_up()),
            "diffraction",
            &empty,
            None,
            Some(found.screen.clone()),
            Some(&found),
        )
        .err()
        .expect("nothing stands");
        assert!(format!("{err:#}").contains("borrows no fit"), "{err:#}");
        assert_eq!(short_rules::plain_of(&err), steady::plain_none());
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// Rule test 2: a stored fit from another focus band is not borrowed.
    /// The green-gold scarab (f/5.6, focus 23 023): its own fits all at the
    /// ceiling. Today it takes the harlequin's seed at 16 120 (0.768), or an
    /// unscreened record 356 units away; under the rule neither, nor a
    /// screened fit 1 477 units away; a screened fit 377 units away does.
    #[test]
    fn a_stored_fit_from_another_focus_band_is_not_borrowed() {
        let path = store("steady-band");
        let scarab = Source {
            name: "stack-1796516720085-650".into(),
            focus: Some(23_023.0),
            ..weevil()
        };
        let own = [0.900, 0.900, 0.900];
        let fitted = || Fitted {
            green: 0.900,
            residual: 0.002,
            per_channel: own,
            tiles: 60,
        };
        let found = steady::Found {
            screen: gear_rules::screen(0.900, own, 30.0, Some(0.0)),
            own: own.map(|f| steady::Own::of(f, None, None)),
        };
        let today = choose_cutoffs(fitted(), None, Some(&scarab), "diffraction", &path).unwrap();
        assert!(
            today
                .event
                .starts_with("state=stored cutoff=0.768 from=stack-1795371396674-6430"),
            "{}",
            today.event
        );
        let steady = |path: &Path| {
            choose_cutoffs_steady(
                fitted(),
                None,
                Some(&scarab),
                "diffraction",
                path,
                None,
                Some(found.screen.clone()),
                Some(&found),
            )
        };
        assert!(steady(&path).is_err(), "no seed from 16 120");
        // An unscreened record in the band (the owner's 0.876 at 22 667).
        let mut old = scarab.clone();
        old.name = "stack-1796590004308-2293".into();
        old.focus = Some(22_667.0);
        let _ = store_fit(Some(&old), "diffraction", 0.876, 0.004, 63, &path, None);
        let today = choose_cutoffs(fitted(), None, Some(&scarab), "diffraction", &path).unwrap();
        assert!(
            today.event.starts_with("state=stored cutoff=0.876"),
            "{}",
            today.event
        );
        assert!(steady(&path).is_err(), "no unscreened record");
        store_screened(&path, &scarab, "stack-out-of-band", 24_500.0, 0.81);
        let err = steady(&path)
            .err()
            .expect("no screened fit within 1 000 units");
        assert!(
            format!("{err:#}").contains("within 1000 focus units"),
            "{err:#}"
        );
        store_screened(&path, &scarab, "stack-in-band", 23_400.0, 0.84);
        let c = steady(&path).unwrap();
        assert!(
            c.event
                .starts_with("state=stored cutoff=0.840 from=stack-in-band"),
            "{}",
            c.event
        );
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// Rule test 3: a fit that measures and passes the screen is unchanged:
    /// the same cutoffs, log text and report, and the same record stored.
    #[test]
    fn a_passing_fit_is_unchanged() {
        let own = [0.424, 0.436, 0.544];
        let fitted = || Fitted {
            green: 0.464,
            residual: 0.004,
            per_channel: own,
            tiles: 33,
        };
        let screen = gear_rules::screen(0.464, own, 20.4, Some(0.05));
        assert!(screen.pass);
        let found = steady::Found {
            screen: screen.clone(),
            own: [
                steady::Own::of(0.424, Some(0.42), None),
                steady::Own::of(0.436, Some(0.43), Some(0.05)),
                // Blue fails its own test; the passing joint fit stands as before.
                steady::Own::of(0.544, None, None),
            ],
        };
        let product = Source {
            focus: Some(56_270.0),
            f_number: Some(8.0),
            ..weevil()
        };
        let (a, b) = (store("steady-pass-off"), store("steady-pass-on"));
        let off = choose_cutoffs_short(
            fitted(),
            None,
            Some(&product),
            "diffraction",
            &a,
            None,
            Some(screen.clone()),
        )
        .unwrap();
        let on = choose_cutoffs_steady(
            fitted(),
            None,
            Some(&product),
            "diffraction",
            &b,
            None,
            Some(screen),
            Some(&found),
        )
        .unwrap();
        assert_eq!(off.cutoffs, on.cutoffs);
        assert_eq!(off.event, on.event);
        assert_eq!(
            off.source.replace(&a.display().to_string(), "STORE"),
            on.source.replace(&b.display().to_string(), "STORE")
        );
        let strip = |mut f: cutoffs::Fit| {
            f.recorded_unix_ms = 0;
            f
        };
        assert_eq!(
            cutoffs::load(&a)
                .unwrap()
                .into_iter()
                .map(strip)
                .collect::<Vec<_>>(),
            cutoffs::load(&b)
                .unwrap()
                .into_iter()
                .map(strip)
                .collect::<Vec<_>>()
        );
        assert_eq!(cutoffs::load(&b).unwrap().len(), 1);
        for p in [a, b] {
            let _ = std::fs::remove_dir_all(p.parent().unwrap());
        }
    }

    #[test]
    fn a_spectrum_without_roll_off_takes_the_nearest_stored_fit() {
        let c = core::centres();
        let flat: Vec<f64> = c.iter().map(|f| f.powf(-2.0)).collect();
        let fitted = fitted_on([flat.clone(), flat.clone(), flat]);
        assert!(fitted.green >= JOINT_CEILING, "{}", fitted.green);
        let path = store("fallback");
        let choice = choose_cutoffs(fitted, None, Some(&weevil()), "diffraction", &path).unwrap();
        assert!(
            (choice.cutoffs[1] - 0.776).abs() < 1e-12,
            "{:?}",
            choice.cutoffs
        );
        assert!(
            (choice.cutoffs[0] - 0.776 * 535.0 / 600.0).abs() < 1e-12,
            "the channels keep one aperture"
        );
        assert!(
            choice
                .source
                .starts_with("STORED fit of stack-1795433406862-8651")
        );
        assert!(choice.source.contains("ran to its ceiling"));
        // Hunt log Q25: the event names why (its own fit ran to the limit);
        // Q60: and which stored fit it used (a built-in seed here).
        assert_eq!(
            choice.event,
            "state=stored cutoff=0.776 from=stack-1795433406862-8651 from_focus=31239 \
             focus=25175 fitted=0.900 why=own-fit-at-limit fit_origin=seed \
             fit_build=0.1.0-alpha.6 fit_recorded=0"
        );
        // Nothing was stored for a fit that failed.
        assert!(cutoffs::load(&path).unwrap().is_empty());
    }

    /// Fix round 2, evening: a joint fit that does not fit its reference
    /// spectra (the 1.6 s overexposed capture's: green 0.568, red fitted
    /// above green, relative residual 0.125) is neither used nor stored; the
    /// green channel's own fit is used, not stored, and the log says why.
    /// When green's own fit ran to the ceiling too, the stored fit for the
    /// gear stands in. Control: the same joint fit at E1's residual (0.016)
    /// is measured and stored.
    #[test]
    fn a_joint_fit_that_does_not_fit_is_not_used() {
        let path = store("residual");
        let fitted = |residual, green_own| Fitted {
            green: 0.568,
            residual,
            per_channel: [0.548, green_own, 0.548],
            tiles: 93,
        };
        let choice = choose_cutoffs(
            fitted(0.1247, 0.428),
            None,
            Some(&weevil()),
            "diffraction",
            &path,
        )
        .unwrap();
        assert_eq!(choice.event, "state=measured cutoff=0.428 fit=green");
        assert!(
            (choice.cutoffs[1] - 0.428).abs() < 1e-12,
            "{:?}",
            choice.cutoffs
        );
        assert!(choice.cutoffs[0] < choice.cutoffs[1] && choice.cutoffs[1] < choice.cutoffs[2]);
        assert!(
            choice.source.contains("relative residual 0.1247 over 0.05"),
            "{}",
            choice.source
        );
        assert!(cutoffs::load(&path).unwrap().is_empty(), "nothing stored");
        let choice = choose_cutoffs(
            fitted(0.1247, 0.9),
            None,
            Some(&weevil()),
            "diffraction",
            &path,
        )
        .unwrap();
        assert!(
            choice.source.starts_with("STORED fit of "),
            "{}",
            choice.source
        );
        assert!(
            choice
                .source
                .contains("does not fit them, relative residual 0.1247 over 0.05"),
            "{}",
            choice.source
        );
        assert!(cutoffs::load(&path).unwrap().is_empty(), "nothing stored");
        let choice = choose_cutoffs(
            fitted(0.0161, 0.428),
            None,
            Some(&weevil()),
            "diffraction",
            &path,
        )
        .unwrap();
        assert_eq!(choice.event, "state=measured cutoff=0.568");
        assert_eq!(cutoffs::load(&path).unwrap().len(), 1);
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// A measured fit is used and stored; a later stack nearer to it in
    /// focus takes it over the seeds. Unknown gear has no stand-in, and the
    /// error says so.
    #[test]
    fn a_measured_fit_is_stored_and_stands_in_later() {
        let c = core::centres();
        let planted: [Vec<f64>; 3] = std::array::from_fn(|ch| {
            let fc = 0.70 * core::WAVELENGTH_UM[1] / core::WAVELENGTH_UM[ch];
            c.iter()
                .map(|f| f.powf(-1.5) * (core::mtf_diffraction(f / fc) * core::sinc(*f)).powi(2))
                .collect()
        });
        let path = store("measured");
        let mut first = weevil();
        first.name = "stack-measured".into();
        first.focus = Some(24_000.0);
        let choice =
            choose_cutoffs(fitted_on(planted), None, Some(&first), "diffraction", &path).unwrap();
        assert!(
            (choice.cutoffs[1] - 0.70).abs() < 0.0081,
            "{:?}",
            choice.cutoffs
        );
        assert!(choice.event.starts_with("state=measured cutoff="));
        assert!(
            choice
                .source
                .contains("stored for stacks that cannot measure it")
        );
        let stored = cutoffs::load(&path).unwrap();
        assert_eq!(stored.len(), 1);
        assert_eq!(stored[0].capture, "stack-measured");
        let flat: Vec<f64> = c.iter().map(|f| f.powf(-2.0)).collect();
        let later = choose_cutoffs(
            fitted_on([flat.clone(), flat.clone(), flat.clone()]),
            None,
            Some(&weevil()),
            "diffraction",
            &path,
        )
        .unwrap();
        assert!(
            later.source.starts_with("STORED fit of stack-measured"),
            "{}",
            later.source
        );
        let mut other = weevil();
        other.lens_type3 = Some(1);
        let err = choose_cutoffs(
            fitted_on([flat.clone(), flat.clone(), flat]),
            None,
            Some(&other),
            "diffraction",
            &path,
        )
        .err()
        .unwrap()
        .to_string();
        assert!(err.contains("no stored fit can stand in"), "{err}");
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// Lane restore-short, the review's planted case: documents why
    /// `short_rules::STAND_IN_ENV` stays off. The owner's unscreened f/5.6
    /// record (0.876 at 22 667) and a wrong unscreened one planted near the
    /// weevil (0.55 at 25 300, as an older build could have written): the
    /// stand-in's reader takes the planted value, the nearest, with nothing
    /// to check it against, while the short path's screened reader takes
    /// neither.
    #[test]
    fn the_stand_in_takes_a_planted_unscreened_value_unchecked() {
        let path = store("planted");
        let mut source = weevil();
        source.name = "stack-1796590004308-2293".into();
        source.focus = Some(22_667.0);
        let _ = store_fit(Some(&source), "diffraction", 0.876, 0.0021, 63, &path, None);
        source.name = "stack-planted".into();
        source.focus = Some(25_300.0);
        let _ = store_fit(Some(&source), "diffraction", 0.55, 0.002, 63, &path, None);
        let (fit, _) = stand_in(Some(&weevil()), "diffraction", &path).unwrap();
        assert_eq!(fit.capture, "stack-planted");
        assert!((fit.green - 0.55).abs() < 1e-9, "{}", fit.green);
        assert!(fit.screen.is_none(), "taken although never screened");
        assert!(stand_in_screened(Some(&weevil()), "diffraction", &path).is_err());
        // And the stand-in's own condition holds for the weevil's window
        // (joint 0.900, green's own 0.876), so with the switch on it is used.
        assert!(short_rules::own_fit_cannot_measure(0.900, 0.0028, 0.876));
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// Round 5: a short stack's second render takes the value its first
    /// render recorded, whatever the store holds then; with the record gone (a
    /// cleared cache) it takes a value afresh and says so.
    #[test]
    fn a_short_stack_reads_its_recorded_value_not_the_store() {
        let path = store("pinned");
        let short = || Fitted {
            green: 0.45,
            residual: 0.01,
            per_channel: [0.42, 0.45, 0.52],
            tiles: 3,
        };
        let put = |name: &str, focus: f64, green: f64| {
            let mut s = weevil();
            s.name = name.into();
            s.focus = Some(focus);
            let pass =
                gear_rules::screen(green, [green * 0.94, green, green * 1.1], 20.0, Some(0.05));
            let _ = store_fit(Some(&s), "diffraction", green, 0.004, 30, &path, Some(pass));
        };
        let choose = || {
            choose_cutoffs_short(
                short(),
                None,
                Some(&weevil()),
                "diffraction",
                &path,
                Some(3),
                None,
            )
            .unwrap()
        };
        put("stack-a", 25_600.0, 0.452);
        let first = choose();
        assert!(
            first.event.starts_with("state=stored cutoff=0.452"),
            "{}",
            first.event
        );
        assert!(first.source.contains("taken afresh"), "{}", first.source);
        // Another stack's fit, nearer, enters the store.
        put("stack-b", 25_200.0, 0.480);
        let again = choose();
        assert!(
            again.event.starts_with("state=stored cutoff=0.452"),
            "{}",
            again.event
        );
        assert!(again.source.contains("RECORDED"), "{}", again.source);
        // The cache cleared of the record: afresh, the nearer one.
        std::fs::remove_file(cutoffs::choices_path(&path)).unwrap();
        let fresh = choose();
        assert!(
            fresh.event.starts_with("state=stored cutoff=0.480"),
            "{}",
            fresh.event
        );
        assert!(fresh.source.contains("taken afresh"), "{}", fresh.source);
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// A render under trial settings (`under`) keeps no cutoff for other
    /// renders, in neither file, and names `on`. With them off again the same
    /// calls write both.
    fn keeps_no_cutoff(dir: &str, on: &str, under: impl Fn(&Keep) -> [String; 2]) {
        let path = store(dir);
        let choices = cutoffs::choices_path(&path);
        let mut other = weevil();
        other.name = "stack-other".into();
        let pass = || gear_rules::screen(0.452, [0.42, 0.452, 0.5], 20.0, Some(0.05));
        let keep = || {
            store_fit(
                Some(&other),
                "diffraction",
                0.452,
                0.004,
                30,
                &path,
                Some(pass()),
            )
        };
        let fit = cutoffs::Fit {
            gear: weevil().gear("diffraction").unwrap(),
            focus: 25_000.0,
            green: 0.452,
            residual: 0.004,
            tiles: 30,
            capture: "stack-other".into(),
            origin: "measured".into(),
            build: "test".into(),
            recorded_unix_ms: 1,
            screen: Some(pass()),
        };
        let pin = || pin_choice(Some(&weevil()), "diffraction", &choices, &fit, 25_100.0);
        let both = || [keep(), pin()];
        let names = format!("a trial render with {on} on,");
        let [kept, pinned] = under(&both);
        assert!(kept.starts_with("not stored (skipped: "), "{kept}");
        assert!(pinned.starts_with("not recorded (skipped: "), "{pinned}");
        assert!(kept.contains(&names) && pinned.contains(&names), "{kept}");
        assert!(!path.exists() && !choices.exists(), "{names}");
        let [kept, pinned] = both();
        assert!(kept.starts_with("stored for"), "{kept}");
        assert!(pinned.starts_with("recorded for"), "{pinned}");
        assert!(path.exists() && choices.exists());
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    /// Both calls that keep a cutoff, and what each said.
    type Keep<'a> = dyn Fn() -> [String; 2] + 'a;

    // One test for each name the guard holds: taken out of it, that test fails.
    #[test]
    fn a_render_that_rejects_site_hits_keeps_no_cutoff() {
        keeps_no_cutoff("trial-specks", "STREHL_SITE_HITS", |keep| {
            crate::site_hits::with_reject_keys(keep)
        });
    }

    #[test]
    fn a_render_that_repairs_hot_sites_keeps_no_cutoff() {
        keeps_no_cutoff("trial-hot", "STREHL_HOT_SITES", |keep| {
            crate::hot_sites::with_identity("map", keep)
        });
    }

    #[test]
    fn a_render_with_relative_evidence_keeps_no_cutoff() {
        keeps_no_cutoff("trial-coarse", "STREHL_PYRAMID_COARSE_EVIDENCE", |keep| {
            coarse_evidence::with_rule(keep)
        });
    }

    /// Any other setting that is off its default holds the fit back too: the
    /// register names it, no list here.
    #[test]
    fn a_render_with_any_setting_off_its_default_keeps_no_cutoff() {
        for (name, value) in [
            ("STREHL_SELF_FLAT", "on"),
            ("STREHL_HULL", "unclamped"),
            ("STREHL_GLINT_LAYER_RING", "layer"),
        ] {
            keeps_no_cutoff(&format!("trial-{name}"), name, |keep| {
                crate::switches::pretend(&[(name, value)], false, keep)
            });
        }
    }

    /// The desktop's own choices, each off its default: without a recipe the
    /// render keeps its fit for others and its first value, as it always has;
    /// under a recipe it keeps neither.
    #[test]
    fn a_desktop_choice_keeps_its_cutoff_unless_a_recipe_is_in_force() {
        for (name, value) in [
            ("STREHL_GUIDE_ALIGN", "on"),
            ("STREHL_ALIGN_TILES", "ladder"),
            ("STREHL_PIXEL_SHIFT_ASSEMBLY", "gated"),
            ("STREHL_HIGHLIGHT_SHIFT", "refuse"),
            ("STREHL_RESTORE_GLINTS", "guard"),
            ("STREHL_TEMPORAL_ENERGY", "on"),
            ("STREHL_FIX_CA", "off"),
            ("STREHL_REFINE_CA", "off"),
            ("--fix-ca", "off"),
            ("--refine-ca", "off"),
            ("--pyramid-gate", "2.5"),
            ("--pyramid-bands", "8"),
            ("--pyramid-exponent", "2.25"),
            ("--pyramid-sharpen", "1.6"),
            ("--limit", "7"),
            ("--resampler", "lanczos3"),
            ("--binned", ""),
        ] {
            let said = match name.strip_prefix("--") {
                Some(_) => format!("{name}={value}"),
                None => name.to_string(),
            };
            let dir = format!("offered-{}", name.trim_matches('-'));
            keeps_no_cutoff(&dir, &said, |keep| {
                crate::switches::pretend(&[(name, value)], true, keep)
            });
            let trial = || crate::switches::pretend(&[(name, value)], false, trial_setting);
            assert_eq!(trial(), None, "{name}={value} without a recipe");
        }
    }

    #[test]
    fn a_render_under_all_three_trial_settings_names_them_all() {
        let all = "STREHL_SITE_HITS and STREHL_HOT_SITES and STREHL_PYRAMID_COARSE_EVIDENCE";
        keeps_no_cutoff("trial-all", all, |keep| {
            crate::hot_sites::with_identity("map", || {
                crate::site_hits::with_reject_keys(|| coarse_evidence::with_rule(keep))
            })
        });
    }
}

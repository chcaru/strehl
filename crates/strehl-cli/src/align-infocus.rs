//! GA: registration on what is in focus (specular-subject plan, section 3,
//! `docs/proposals/2026-12-specular-subject-quality-plan.md`;
//! `experiments/green-scarab-quality-2026-12-04/`).
//!
//! # What was wrong
//!
//! The ladder matches tiles on linear data with no brightness cap, weights
//! every tile and every edge alike, and fits one similarity per pair. On a
//! glinting subject the brightest structure in a tile is defocused glare, and
//! glare moves through focus on its own (0.09 half-resolution px per plane on
//! the green scarab, in every direction). On a subject with legs, the in-focus
//! content of a tile is a thin feature: the tile measures its shift across the
//! leg and not along it, and an equal-weight fit then reads the along-leg
//! component (where scale lives) as noise. On the green scarab the first half
//! of the stack came out with almost no magnification change and a 23 px
//! vertical walk; in-focus tiles sat 0.67 plane px apart at span 4.
//!
//! # What this does instead
//!
//! 1. **Register on stabilised, capped texture.** Member 1's green at half
//!    resolution, variance-stabilised with the injected noise model and capped
//!    at eight times the subject's median, not below 2 % of full scale (one
//!    stack-wide level for the tiles; each plane's own for its survey, so the
//!    survey depends on the file alone and `strehl follow` can make it, see
//!    [`journal`]). A fine band (difference of Gaussians 1 and 3 px).
//! 2. **Only what is in focus in both planes votes.** A survey pass over every
//!    plane measures pooled band energy on a 1/8 grid; a cell is in focus in a
//!    plane when its energy is at least [`DEFAULT_IN_FOCUS`] of its own most
//!    through focus (cells placed by the ordinary map). Samples near a glint
//!    (above the cap, dilated [`GLINT_RADIUS`] px) do not vote at all.
//! 3. **Each tile measures what it can.** Weighted Lucas-Kanade translation per
//!    192 px tile, weight the smaller of the two planes' pooled energies. The
//!    tile keeps its 2 x 2 structure tensor and residual, so the global solve
//!    weights a leg across itself and not along itself.
//! 4. **One solve over every measurement.** Per plane log-scale, translation
//!    (and rotation, held at zero by default for a lens-focused stack), with
//!    second-difference priors in commanded focus position; information-weighted
//!    data term with a per-stack variance inflation `kappa` measured from the
//!    span-1 residuals; Huber. A low-order scale model is tried and kept when
//!    the held-out census allows.
//! 5. **Never worse, said out loud.** The in-focus census (tiles of odd parity,
//!    the fit using the even ones) is computed for the new map and for the
//!    ordinary map; the lower wins and both are printed.
//!
//! Every default span is measured where the survey finds content in focus in
//! both planes; an edge with none is absent and counted, never discarded by
//! span.
//!
//! # Switches (default off; unset is the ordinary solve, unchanged)
//!
//! - [`TILES_ENV`] `infocus`: this solve. Hashed into the solve key only when set.
//! - [`CAP_ENV`] a fraction of full scale for the registration cap.
//! - [`GLINTS_ENV`] `mask` (default) | `keep`.
//! - [`FOCUS_ENV`] the in-focus fraction (default 0.3).
//! - [`FLOOR_ENV`] the content floor, a multiple of the band's noise energy
//!   (default 4; 0 restores the relative test alone).
//! - [`ROTATION_ENV`] `zero` (default) | `free`.
//! - [`SCALE_ENV`] `auto` (default) | `track` | `poly`.
//! - [`CHOICE_ENV`] `census` (default) | `infocus` | `ladder`: force a map
//!   (controls only).
//! - [`PLANT_ENV`] `<frame>:<dx>:<dy>`: shift one frame of the ordinary map in
//!   the census only (the instrument's planted control); the render is not
//!   changed by it.
//! - [`REPORT_ENV`] a directory: tile rows, census and tracks for research.
//! - [`MASK_ENV`] `shifted` (default) | `same`: where frame j's mask and
//!   glint weight are read in a tile fit (survey 2, A6).
//! - [`PASSES_ENV`] `1` (default) | `2`: a second solve from the first's map
//!   when it moved a frame more than a survey cell (survey 2, A5; refused).

use std::collections::HashMap;
use std::hash::{Hash, Hasher};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use anyhow::{Context, Result, bail};
use rayon::prelude::*;
use serde::Serialize;
use strehl_core::align::{Cx, Similarity};
use strehl_core::plane::PlaneGeometry;
use strehl_core::warpmap::WarpMap;

pub(crate) const TILES_ENV: &str = "STREHL_ALIGN_TILES";
pub(crate) const CAP_ENV: &str = "STREHL_ALIGN_CAP";
pub(crate) const GLINTS_ENV: &str = "STREHL_ALIGN_GLINTS";
pub(crate) const FOCUS_ENV: &str = "STREHL_ALIGN_INFOCUS";
pub(crate) const ROTATION_ENV: &str = "STREHL_ALIGN_INFOCUS_ROTATION";
pub(crate) const SCALE_ENV: &str = "STREHL_ALIGN_SCALE";
pub(crate) const CHOICE_ENV: &str = "STREHL_ALIGN_CHOICE";
pub(crate) const PLANT_ENV: &str = "STREHL_ALIGN_CENSUS_PLANT";
pub(crate) const REPORT_ENV: &str = "STREHL_ALIGN_INFOCUS_REPORT";
/// Research only: stop the render once the in-focus solve has reported.
pub(crate) const STOP_ENV: &str = "STREHL_ALIGN_INFOCUS_STOP";
/// The content floor, a multiple of the band's noise energy.
pub(crate) const FLOOR_ENV: &str = "STREHL_ALIGN_INFOCUS_FLOOR";
/// Survey 2, A6: where frame j's in-focus mask and glint weight are read in a
/// tile fit. `shifted` (unset, the default since 2026-12-06): at the sample
/// the ordinary map predicts in frame j, where j's band is read; `same`: at
/// frame i's sample, the first build's reading (a control). MEASURED
/// (`experiments/opportunities-impl-2026-12-05`, A6): held-out census 0.532 ->
/// 0.523 px on the green scarab, fine dim detail +1 to +3 %; 0.401 -> 0.403 px
/// and the subject within 0.2 % on the green-and-gold scarab.
pub(crate) const MASK_ENV: &str = "STREHL_ALIGN_INFOCUS_MASK";
/// Survey 2, A5: `1` (unset): one pass, its masks built from the ordinary
/// map; `2`: when the first pass's map moved some frame by more than a
/// survey cell from the ordinary map, solve once more from the first pass's
/// map (masks, tile starts and the census's other arm), kept by the census.
/// MEASURED, not the default (`experiments/opportunities-impl-2026-12-05`,
/// A5): on the green scarab, whose first pass moved a frame 38 px from the
/// ordinary map, the second pass kept 0.3 % more tiles, tied the census
/// (0.539 against 0.539 px on its own tiles), moved no frame more than
/// 2.2 px from the first pass and was not kept, for 11.6 s more.
pub(crate) const PASSES_ENV: &str = "STREHL_ALIGN_INFOCUS_PASSES";

/// Strategy name written into the sidecar when this solve's map is chosen.
pub(crate) const STRATEGY: &str = "S4-infocus-information-v1";
/// Cache-key generation of this solve. **Bump whenever its method or a
/// default changes**, so a cached map from an earlier method is not served.
/// 5: frame j's mask read where its band is (A6, [`MASK_ENV`]).
const GENERATION: u32 = 5;

/// Tile side on the half-resolution plane (the guide registration's grid
/// pitch on an A7CR plane: 24 x 16 tiles).
pub(crate) const TILE: usize = 192;
/// Survey cell side, plane px.
pub(crate) const CELL: usize = 8;
/// Fraction of a cell's own through-focus maximum at which it counts as in
/// focus (the prototype's 0.30).
pub(crate) const DEFAULT_IN_FOCUS: f64 = 0.30;
/// A cell is content only when its best energy through focus is at least this
/// many times the energy unit noise leaves in the band. Without it a flat
/// ground is "in focus" in every plane (its noise is its own best), and on the
/// green scarab about nine tiles in ten were ground fitted at every span and
/// all refused (structure at the noise's level, 0.013 per unit weight against
/// at least 0.79 in every kept tile).
pub(crate) const DEFAULT_FLOOR: f64 = 4.0;
/// Dilation of the glint mask, plane px.
pub(crate) const GLINT_RADIUS: usize = 6;
/// The registration cap: this many times the subject's median.
const CAP_TIMES_MEDIAN: f64 = 8.0;
/// ... and never below this fraction of full scale.
const CAP_FLOOR: f64 = 0.02;
/// A tile is a measurement when at least this share of it is in focus in both planes.
const MIN_COVER: f64 = 0.05;
/// A tile is kept when its standard error along its best direction is below this, plane px.
const KEEP_SIGMA: f64 = 0.5;
/// Covariance floor of a tile shift, plane px.
const SHIFT_FLOOR: f64 = 0.03;
/// Huber threshold on the whitened residual norm.
const HUBER: f64 = 2.0;
/// Second-difference prior widths per median focus step: log-scale, rotation, translation (px).
const PRIOR_SCALE: f64 = 3e-7;
const PRIOR_ROT: f64 = 1e-6;
const PRIOR_SHIFT: f64 = 0.03;
/// Lucas-Kanade iterations per tile.
const LK_ITERS: usize = 6;
/// Spans the census reports.
pub(crate) const CENSUS_SPANS: [usize; 4] = [1, 2, 4, 8];
/// The longest span measured. On the green scarab spans 64, 96 and 128
/// measured 74 thousand tiles and kept none, span 32 kept 109 of 45 thousand:
/// the same surface is not in focus in two planes that far apart. Measuring
/// them held about 136 prepared frames (16 GB) at once.
pub(crate) const MAX_SPAN: usize = 32;
/// Frames decoded side by side (the decoder is one thread per file).
const DECODE_BATCH: usize = 16;
/// Median of a 2-degree chi distribution: what a whitened residual norm's
/// median is when the covariance is right.
const CHI2_MEDIAN_NORM: f64 = 1.177_410_022_515_474_7;
/// Share of planes that may rest on the prior alone before the map is refused.
const MAX_PRIOR_ONLY: f64 = 0.25;
/// A low-order scale model is kept when its held-out census is within this factor of the track's.
const POLY_TOLERANCE: f64 = 1.05;
/// Degree of the low-order scale model (Chebyshev, in focus position).
const POLY_DEGREE: usize = 3;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub(crate) enum ScaleModel {
    Auto,
    Track,
    Poly,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub(crate) enum Choice {
    Census,
    Infocus,
    Ladder,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct Tuning {
    pub cap_fraction: Option<f64>,
    pub glint_mask: bool,
    pub in_focus: f64,
    pub floor: f64,
    pub rotation_free: bool,
    pub scale: ScaleModel,
    pub choice: Choice,
    pub plant: Option<(usize, f64, f64)>,
    pub report: Option<PathBuf>,
    /// [`MASK_ENV`]: frame j's mask read where its band is.
    pub mask_shifted: bool,
    /// [`PASSES_ENV`]: 1 or 2.
    pub passes: u8,
}

impl Default for Tuning {
    fn default() -> Self {
        Self {
            cap_fraction: None,
            glint_mask: true,
            in_focus: DEFAULT_IN_FOCUS,
            floor: DEFAULT_FLOOR,
            rotation_free: false,
            scale: ScaleModel::Auto,
            choice: Choice::Census,
            plant: None,
            report: None,
            mask_shifted: true,
            passes: 1,
        }
    }
}

fn var(name: &str) -> Result<Option<String>> {
    match std::env::var(name) {
        Ok(v) if v.trim().is_empty() => Ok(None),
        Ok(v) => Ok(Some(v.trim().to_string())),
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => bail!("{name}: {e}"),
    }
}

/// `STREHL_ALIGN_TILES=infocus` selects this solve; unset or `ladder` is the
/// ordinary one. Anything else is an error naming the choices.
pub(crate) fn enabled() -> Result<bool> {
    match var(TILES_ENV)?
        .as_deref()
        .map(str::to_ascii_lowercase)
        .as_deref()
    {
        // On by default since 2026-12-04 (rule 51 record:
        // experiments/specular-subject-impl-2026-12-04/).
        Some("ladder") | Some("off") => Ok(false),
        None | Some("") | Some("infocus") | Some("in-focus") | Some("on") => Ok(true),
        Some(other) => bail!("{TILES_ENV}={other:?}: expected infocus or ladder"),
    }
}

pub(crate) fn tuning_from_env() -> Result<Tuning> {
    let mut t = Tuning::default();
    if let Some(v) = var(CAP_ENV)? {
        let f: f64 = v
            .parse()
            .ok()
            .filter(|f: &f64| f.is_finite() && *f > 0.0 && *f <= 1.0)
            .with_context(|| {
                format!("{CAP_ENV}={v:?}: expected a fraction of full scale in (0, 1]")
            })?;
        t.cap_fraction = Some(f);
    }
    match var(GLINTS_ENV)?.as_deref() {
        None | Some("mask") => {}
        Some("keep") => t.glint_mask = false,
        Some(v) => bail!("{GLINTS_ENV}={v:?}: expected mask or keep"),
    }
    if let Some(v) = var(FOCUS_ENV)? {
        t.in_focus = v
            .parse()
            .ok()
            .filter(|f: &f64| f.is_finite() && *f >= 0.0 && *f < 1.0)
            .with_context(|| format!("{FOCUS_ENV}={v:?}: expected a fraction in [0, 1)"))?;
    }
    if let Some(v) = var(FLOOR_ENV)? {
        t.floor = v
            .parse()
            .ok()
            .filter(|f: &f64| f.is_finite() && *f >= 0.0)
            .with_context(|| {
                format!("{FLOOR_ENV}={v:?}: expected a multiple of the noise energy, 0 or more")
            })?;
    }
    match var(ROTATION_ENV)?.as_deref() {
        None | Some("zero") => {}
        Some("free") => t.rotation_free = true,
        Some(v) => bail!("{ROTATION_ENV}={v:?}: expected zero or free"),
    }
    t.scale = match var(SCALE_ENV)?.as_deref() {
        None | Some("auto") => ScaleModel::Auto,
        Some("track") => ScaleModel::Track,
        Some("poly") => ScaleModel::Poly,
        Some(v) => bail!("{SCALE_ENV}={v:?}: expected auto, track or poly"),
    };
    t.choice = match var(CHOICE_ENV)?.as_deref() {
        None | Some("census") => Choice::Census,
        Some("infocus") => Choice::Infocus,
        Some("ladder") => Choice::Ladder,
        Some(v) => bail!("{CHOICE_ENV}={v:?}: expected census, infocus or ladder"),
    };
    if let Some(v) = var(PLANT_ENV)? {
        let parts: Vec<&str> = v.split(':').collect();
        let parsed = (parts.len() == 3)
            .then(|| {
                Some((
                    parts[0].parse::<usize>().ok()?,
                    parts[1].parse::<f64>().ok().filter(|x| x.is_finite())?,
                    parts[2].parse::<f64>().ok().filter(|x| x.is_finite())?,
                ))
            })
            .flatten();
        t.plant = Some(parsed.with_context(|| {
            format!("{PLANT_ENV}={v:?}: expected <frame>:<dx>:<dy> in plane px")
        })?);
    }
    t.report = var(REPORT_ENV)?.map(PathBuf::from);
    t.mask_shifted = match var(MASK_ENV)?.as_deref() {
        None | Some("shifted") => true,
        Some("same") => false,
        Some(v) => bail!("{MASK_ENV}={v:?}: expected same or shifted"),
    };
    t.passes = match var(PASSES_ENV)?.as_deref() {
        None | Some("1") => 1,
        Some("2") => 2,
        Some(v) => bail!("{PASSES_ENV}={v:?}: expected 1 or 2"),
    };
    Ok(t)
}

/// Fold the switch and its tuning into a solve key, only when it is on, so
/// every default key (and so every cached map) is what it was.
pub(crate) fn hash_into(h: &mut impl Hasher) -> Result<()> {
    if !enabled()? {
        return Ok(());
    }
    let t = tuning_from_env()?;
    STRATEGY.hash(h);
    GENERATION.hash(h);
    // `STREHL_PLACEMENT_FIELD`: the field is measured by the solve and kept
    // beside its map, so a render that wants one solves (once) under its own
    // key; the map itself is unchanged. Off hashes nothing.
    if crate::merge_cmd::placement_field::mode()? != crate::merge_cmd::placement_field::Mode::Off {
        crate::merge_cmd::placement_field::ENV.hash(h);
        crate::merge_cmd::placement_field::FIELD_GENERATION.hash(h);
    }
    t.cap_fraction.map(f64::to_bits).hash(h);
    t.glint_mask.hash(h);
    t.in_focus.to_bits().hash(h);
    t.floor.to_bits().hash(h);
    t.rotation_free.hash(h);
    format!("{:?}{:?}", t.scale, t.choice).hash(h);
    // The census plant changes no placement, but a planted run must solve.
    t.plant
        .map(|(k, x, y)| (k, x.to_bits(), y.to_bits()))
        .hash(h);
    // The control only; the default is in GENERATION.
    if !t.mask_shifted {
        MASK_ENV.hash(h);
    }
    // Only when set, so the default key is what it was.
    if t.passes != 1 {
        (PASSES_ENV, t.passes).hash(h);
    }
    Ok(())
}

// ===========================================================================
// planes: stabilise, cap, band, energy
// ===========================================================================

/// The registration transform for one stack: `s = 2 sqrt((L + b/a) / a)`
/// for green-luma variance `a L + b` (unit noise), on `min(L, cap)`.
#[derive(Clone, Copy, Debug, Serialize)]
pub(crate) struct Stabiliser {
    pub a: f64,
    pub b: f64,
    pub cap_dn: f64,
    pub full_scale_dn: f64,
    pub subject_median_dn: f64,
}

impl Stabiliser {
    fn from_frame(
        raw: &strehl_raw::Frame,
        plane: &[f32],
        subject: Option<&[bool]>,
        cap_fraction: Option<f64>,
    ) -> Self {
        let noise = strehl_core::profile::noise_model_for(&raw.camera, raw.iso, raw.levels);
        let v0 = f64::from(noise.green_luma_sigma(0.0)).powi(2);
        let v1 = f64::from(noise.green_luma_sigma(1000.0)).powi(2);
        let a = ((v1 - v0) / 1000.0).max(1e-6);
        let b = v0.max(1e-6);
        let full = f64::from(raw.levels.range()).max(1.0);
        // The subject: its outline when the capture records one, else the
        // samples well clear of the read noise.
        let floor = 10.0 * b.sqrt();
        let mut subject: Vec<f32> = match subject {
            Some(m) if m.iter().filter(|v| **v).count() > 1000 => plane
                .iter()
                .zip(m)
                .step_by(7)
                .filter(|(_, m)| **m)
                .map(|(v, _)| *v)
                .collect(),
            _ => plane
                .iter()
                .step_by(7)
                .copied()
                .filter(|&v| f64::from(v) > floor)
                .collect(),
        };
        let median = if subject.is_empty() {
            0.0
        } else {
            let mid = subject.len() / 2;
            let (_, m, _) = subject.select_nth_unstable_by(mid, |x, y| x.total_cmp(y));
            f64::from(*m)
        };
        let cap = match cap_fraction {
            Some(f) => f * full,
            None => (CAP_TIMES_MEDIAN * median).max(CAP_FLOOR * full).min(full),
        };
        Self {
            a,
            b,
            cap_dn: cap,
            full_scale_dn: full,
            subject_median_dn: median,
        }
    }

    #[inline]
    fn apply(&self, l: f32) -> f32 {
        let l = f64::from(l).min(self.cap_dn).max(0.0);
        (2.0 * ((l + self.b / self.a) / self.a).sqrt()) as f32
    }
}

fn gaussian(sigma: f64) -> Vec<f32> {
    let r = (3.0 * sigma + 0.5) as usize;
    let mut k: Vec<f64> = (0..=2 * r)
        .map(|i| {
            let x = i as f64 - r as f64;
            (-0.5 * (x / sigma).powi(2)).exp()
        })
        .collect();
    let s: f64 = k.iter().sum();
    k.iter_mut().for_each(|v| *v /= s);
    k.into_iter().map(|v| v as f32).collect()
}

/// The energy unit white noise leaves in the fine band (difference of the
/// 2-D Gaussians 1 and 3 px, as built): the sum of the band kernel's squared
/// taps. The survey pools that energy, so a cell of noise reads about this.
pub(crate) fn noise_energy() -> f64 {
    let k1 = gaussian(1.0);
    let k3 = gaussian(3.0);
    let (r1, r3) = (k1.len() / 2, k3.len() / 2);
    let at = |k: &[f32], r: usize, x: isize| -> f64 {
        let i = x + r as isize;
        if i < 0 || i >= k.len() as isize {
            0.0
        } else {
            f64::from(k[i as usize])
        }
    };
    let r = r1.max(r3) as isize;
    let mut sum = 0.0;
    for y in -r..=r {
        for x in -r..=r {
            let v = at(&k1, r1, x) * at(&k1, r1, y) - at(&k3, r3, x) * at(&k3, r3, y);
            sum += v * v;
        }
    }
    sum
}

/// Separable Gaussian blur with clamped borders, parallel over rows. Both
/// passes run tap-outer along a row: every output adds its taps in kernel
/// order starting from zero, exactly as a per-output loop does, and the inner
/// loop vectorises.
pub(crate) fn blur(src: &[f32], w: usize, h: usize, sigma: f64) -> Vec<f32> {
    let k = gaussian(sigma);
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        blur_row(&src[y * w..(y + 1) * w], &k, out);
    });
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, o)| {
        blur_column(&tmp, w, h, y, &k, o);
    });
    out
}

/// The horizontal pass of [`blur`] for one row into `out` (overwritten).
fn blur_row(row: &[f32], k: &[f32], out: &mut [f32]) {
    let w = row.len();
    let r = k.len() / 2;
    let clamped = |x: usize| {
        let mut acc = 0f32;
        for (t, kv) in k.iter().enumerate() {
            let xx = (x + t).saturating_sub(r).min(w - 1);
            acc += row[xx] * kv;
        }
        acc
    };
    if w > 2 * r {
        let n = w - 2 * r;
        let inner = &mut out[r..r + n];
        inner.fill(0.0);
        for (t, &kv) in k.iter().enumerate() {
            for (o, &a) in inner.iter_mut().zip(&row[t..t + n]) {
                *o += a * kv;
            }
        }
        for x in (0..r).chain(w - r..w) {
            out[x] = clamped(x);
        }
    } else {
        for (x, o) in out.iter_mut().enumerate() {
            *o = clamped(x);
        }
    }
}

/// The vertical pass of [`blur`]: row `y` of `src` (`w x h`) into `o` (overwritten).
fn blur_column(src: &[f32], w: usize, h: usize, y: usize, k: &[f32], o: &mut [f32]) {
    let r = k.len() / 2;
    o.fill(0.0);
    for (t, kv) in k.iter().enumerate() {
        let yy = (y + t).saturating_sub(r).min(h - 1);
        let row = &src[yy * w..(yy + 1) * w];
        for (a, b) in o.iter_mut().zip(row) {
            *a += b * kv;
        }
    }
}

/// Boolean dilation by a square of half-side `r`, through running counts.
fn dilate(mask: &[bool], w: usize, h: usize, r: usize) -> Vec<bool> {
    let mut rows = vec![false; w * h];
    rows.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        let m = &mask[y * w..(y + 1) * w];
        let mut last: Option<usize> = None;
        // nearest set sample at or left of x, and right of x
        let mut next = vec![usize::MAX; w];
        let mut nx = usize::MAX;
        for x in (0..w).rev() {
            if m[x] {
                nx = x;
            }
            next[x] = nx;
        }
        for x in 0..w {
            if m[x] {
                last = Some(x);
            }
            let left = last.is_some_and(|l| x - l <= r);
            let right = next[x] != usize::MAX && next[x] - x <= r;
            out[x] = left || right;
        }
    });
    let mut out = vec![false; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, o)| {
        let y0 = y.saturating_sub(r);
        let y1 = (y + r).min(h - 1);
        for yy in y0..=y1 {
            let row = &rows[yy * w..(yy + 1) * w];
            for (a, &b) in o.iter_mut().zip(row) {
                *a |= b;
            }
        }
    });
    out
}

/// A frame's registration planes.
pub(crate) struct Prepared {
    /// Fine band of the stabilised, capped plane, full resolution.
    pub band: Vec<f32>,
    /// Band energy: the squared band's mean on [`QUARTER`] px blocks, blurred
    /// [`ENERGY_SIGMA`] blocks.
    pub energy: Vec<f32>,
    pub ew: usize,
    pub eh: usize,
    /// Samples within [`GLINT_RADIUS`] of a glint (empty: none, or the mask is off).
    pub near: Vec<bool>,
}

/// Block size of the energy field. The field is a 6 px blur of the squared
/// band, smooth at this scale, so it is built and read on blocks; built at
/// full resolution it was two thirds of a frame's preparation.
pub(crate) const QUARTER: usize = 4;
/// The energy blur in blocks: the 6 px of the first build.
const ENERGY_SIGMA: f64 = 6.0 / QUARTER as f64;

/// The survey's blur on its cells: the first build's 2 cells after its 6 px
/// energy blur, now one blur of the cells' mean squared band.
fn survey_sigma() -> f64 {
    (2.0f64.powi(2) + (6.0 / CELL as f64).powi(2)).sqrt()
}

impl Prepared {
    /// The fit's weight at plane sample (x, y), `w` the plane's width: the
    /// energy, bilinear between block centres, and zero near a glint.
    #[inline]
    pub(crate) fn weight_at(&self, x: usize, y: usize, w: usize) -> f32 {
        if !self.near.is_empty() && self.near[y * w + x] {
            return 0.0;
        }
        let q = QUARTER as f32;
        let gx = ((x as f32 + 0.5) / q - 0.5).clamp(0.0, (self.ew - 1) as f32);
        let gy = ((y as f32 + 0.5) / q - 0.5).clamp(0.0, (self.eh - 1) as f32);
        let (x0, y0) = (gx as usize, gy as usize);
        let (x1, y1) = ((x0 + 1).min(self.ew - 1), (y0 + 1).min(self.eh - 1));
        let (fx, fy) = (gx - x0 as f32, gy - y0 as f32);
        let e = &self.energy;
        let a = e[y0 * self.ew + x0] * (1.0 - fx) + e[y0 * self.ew + x1] * fx;
        let b = e[y1 * self.ew + x0] * (1.0 - fx) + e[y1 * self.ew + x1] * fx;
        a * (1.0 - fy) + b * fy
    }

    /// The energy of a band.
    pub(crate) fn from_band(band: Vec<f32>, geom: PlaneGeometry, near: Vec<bool>) -> Self {
        let w = geom.width;
        let (ew, eh) = (geom.width / QUARTER, geom.height / QUARTER);
        let mut pooled = vec![0f32; ew * eh];
        pooled.par_chunks_mut(ew).enumerate().for_each(|(qy, out)| {
            for (qx, o) in out.iter_mut().enumerate() {
                let mut acc = 0f32;
                for y in qy * QUARTER..(qy + 1) * QUARTER {
                    for &v in &band[y * w + qx * QUARTER..y * w + (qx + 1) * QUARTER] {
                        acc += v * v;
                    }
                }
                *o = acc / (QUARTER * QUARTER) as f32;
            }
        });
        let energy = blur(&pooled, ew, eh, ENERGY_SIGMA);
        Self {
            band,
            energy,
            ew,
            eh,
            near,
        }
    }
}

/// Survey grid size for a plane.
pub(crate) fn survey_size(geom: PlaneGeometry) -> (usize, usize) {
    (geom.width / CELL, geom.height / CELL)
}

/// Buffers one thread reuses across the frames it prepares.
#[derive(Default)]
pub(crate) struct PrepScratch {
    s: Vec<f32>,
    hf: Vec<f32>,
    hc: Vec<f32>,
}

/// The fine band into `band`: the stabilised plane's blur at 1 px less its
/// blur at 3 px, the same arithmetic as two calls of [`blur`], each pass
/// computing both blurs of a row.
fn band_into(
    plane: &[f32],
    geom: PlaneGeometry,
    st: &Stabiliser,
    sc: &mut PrepScratch,
    band: &mut Vec<f32>,
) {
    let (w, h) = (geom.width, geom.height);
    let n = w * h;
    let PrepScratch { s, hf, hc } = sc;
    for v in [&mut *s, &mut *hf, &mut *hc, &mut *band] {
        v.resize(n, 0.0);
    }
    s.par_iter_mut()
        .zip(plane)
        .for_each(|(o, &l)| *o = st.apply(l));
    let (k1, k3) = (gaussian(1.0), gaussian(3.0));
    let s = &*s;
    hf.par_chunks_mut(w)
        .zip(hc.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, (of, oc))| {
            let row = &s[y * w..(y + 1) * w];
            blur_row(row, &k1, of);
            blur_row(row, &k3, oc);
        });
    let (hf, hc) = (&*hf, &*hc);
    band.par_chunks_mut(w).enumerate().for_each_init(
        || (vec![0f32; w], vec![0f32; w]),
        |(f, c), (y, o)| {
            blur_column(hf, w, h, y, &k1, f);
            blur_column(hc, w, h, y, &k3, c);
            for ((o, a), b) in o.iter_mut().zip(f.iter()).zip(c.iter()) {
                *o = a - b;
            }
        },
    );
}

/// The survey samples the band every [`SURVEY_STRIDE`] rows and columns
/// (half a stride in): each sample is exactly the full band's value there,
/// and a cell's energy is its samples' mean square, an unbiased estimate of
/// the cell's mean squared band at a quarter of the band's cost.
pub(crate) const SURVEY_STRIDE: usize = 4;

/// [`blur_row`]'s value at `x` alone, by the same arithmetic.
fn blur_at(row: &[f32], k: &[f32], x: usize) -> f32 {
    let w = row.len();
    let r = k.len() / 2;
    let mut acc = 0f32;
    if w > 2 * r && x >= r && x < w - r {
        for (t, &kv) in k.iter().enumerate() {
            acc += row[x - r + t] * kv;
        }
    } else {
        for (t, kv) in k.iter().enumerate() {
            let xx = (x + t).saturating_sub(r).min(w - 1);
            acc += row[xx] * kv;
        }
    }
    acc
}

/// The band at the survey's sample positions: rows `rows`, columns `cols`
/// (`rows.len() x cols.len()`, row-major).
fn band_samples(
    plane: &[f32],
    geom: PlaneGeometry,
    st: &Stabiliser,
    sc: &mut PrepScratch,
    rows: &[usize],
    cols: &[usize],
) -> Vec<f32> {
    let (w, h) = (geom.width, geom.height);
    let nc = cols.len();
    let PrepScratch { s, hf, hc } = sc;
    s.resize(w * h, 0.0);
    s.par_iter_mut()
        .zip(plane)
        .for_each(|(o, &l)| *o = st.apply(l));
    let (k1, k3) = (gaussian(1.0), gaussian(3.0));
    hf.resize(h * nc, 0.0);
    hc.resize(h * nc, 0.0);
    let s = &*s;
    hf.par_chunks_mut(nc)
        .zip(hc.par_chunks_mut(nc))
        .enumerate()
        .for_each(|(y, (of, oc))| {
            let row = &s[y * w..(y + 1) * w];
            for ((f, c), &x) in of.iter_mut().zip(oc.iter_mut()).zip(cols) {
                *f = blur_at(row, &k1, x);
                *c = blur_at(row, &k3, x);
            }
        });
    let (hf, hc) = (&*hf, &*hc);
    let mut out = vec![0f32; rows.len() * nc];
    out.par_chunks_mut(nc).zip(rows).for_each_init(
        || (vec![0f32; nc], vec![0f32; nc]),
        |(f, c), (o, &y)| {
            blur_column(hf, nc, h, y, &k1, f);
            blur_column(hc, nc, h, y, &k3, c);
            for ((o, a), b) in o.iter_mut().zip(f.iter()).zip(c.iter()) {
                *o = a - b;
            }
        },
    );
    out
}

/// The survey positions: `SURVEY_STRIDE` apart, half a stride in, over the cells.
fn survey_positions(geom: PlaneGeometry) -> (Vec<usize>, Vec<usize>) {
    let (sw, sh) = survey_size(geom);
    let per = CELL / SURVEY_STRIDE;
    let at = |i: usize| i * SURVEY_STRIDE + SURVEY_STRIDE / 2;
    (
        (0..sh * per).map(at).collect(),
        (0..sw * per).map(at).collect(),
    )
}

/// A plane's survey: the mean square of each cell's band samples, blurred
/// [`survey_sigma`] cells.
pub(crate) fn survey_of_plane(
    plane: &[f32],
    geom: PlaneGeometry,
    st: &Stabiliser,
    sc: &mut PrepScratch,
) -> Vec<f32> {
    let (sw, sh) = survey_size(geom);
    let per = CELL / SURVEY_STRIDE;
    let (rows, cols) = survey_positions(geom);
    let nc = cols.len();
    let b = band_samples(plane, geom, st, sc, &rows, &cols);
    let mut cells = vec![0f32; sw * sh];
    cells.par_chunks_mut(sw).enumerate().for_each(|(cy, out)| {
        for (cx, o) in out.iter_mut().enumerate() {
            let mut acc = 0f32;
            for j in cy * per..(cy + 1) * per {
                for i in cx * per..(cx + 1) * per {
                    let v = b[j * nc + i];
                    acc += v * v;
                }
            }
            *o = acc / (per * per) as f32;
        }
    });
    blur(&cells, sw, sh, survey_sigma())
}

/// Stabilise, cap, band-pass and pool one alignment plane, on reused
/// buffers, the band written into `band`.
pub(crate) fn prepare_with(
    sc: &mut PrepScratch,
    mut band: Vec<f32>,
    plane: &[f32],
    geom: PlaneGeometry,
    st: &Stabiliser,
    glint_mask: bool,
) -> Prepared {
    let (w, h) = (geom.width, geom.height);
    band_into(plane, geom, st, sc, &mut band);
    let mut near = Vec::new();
    if glint_mask {
        let cap = st.cap_dn as f32;
        if plane.par_iter().any(|&l| l >= cap) {
            let hot: Vec<bool> = plane.par_iter().map(|&l| l >= cap).collect();
            near = dilate(&hot, w, h, GLINT_RADIUS);
        }
    }
    Prepared::from_band(band, geom, near)
}

// ===========================================================================
// the survey: what is in focus where
// ===========================================================================

/// Bilinear sample of a survey grid at plane coordinates (x, y), cell centres
/// at `CELL * c + (CELL - 1) / 2`.
fn survey_at(grid: &[f32], sw: usize, sh: usize, x: f64, y: f64) -> f32 {
    let half = (CELL as f64 - 1.0) * 0.5;
    let gx = ((x - half) / CELL as f64).clamp(0.0, (sw - 1) as f64);
    let gy = ((y - half) / CELL as f64).clamp(0.0, (sh - 1) as f64);
    let (x0, y0) = (gx.floor() as usize, gy.floor() as usize);
    let (x1, y1) = ((x0 + 1).min(sw - 1), (y0 + 1).min(sh - 1));
    let (fx, fy) = ((gx - x0 as f64) as f32, (gy - y0 as f64) as f32);
    let a = grid[y0 * sw + x0] * (1.0 - fx) + grid[y0 * sw + x1] * fx;
    let b = grid[y1 * sw + x0] * (1.0 - fx) + grid[y1 * sw + x1] * fx;
    a * (1.0 - fy) + b * fy
}

/// Per-plane in-focus masks on the survey grid, from every plane's survey
/// energy and the placements that put cells into reference coordinates. A
/// cell is in focus in a plane when its energy is at least `fraction` of its
/// best through focus and that best is above `floor` (content, not noise).
/// Also the share of reference cells that are content.
pub(crate) fn in_focus_masks(
    surveys: &[Vec<f32>],
    geom: PlaneGeometry,
    placements: &[Option<Similarity>],
    fraction: f64,
    floor: f64,
) -> (Vec<Vec<bool>>, f64) {
    let (sw, sh) = survey_size(geom);
    let (cx, cy) = (geom.width as f64 * 0.5, geom.height as f64 * 0.5);
    let half = (CELL as f64 - 1.0) * 0.5;
    let centre =
        |c: usize, r: usize| (CELL as f64 * c as f64 + half, CELL as f64 * r as f64 + half);
    // Through-focus maximum in reference coordinates.
    let mut emax = vec![0f32; sw * sh];
    emax.par_chunks_mut(sw).enumerate().for_each(|(r, out)| {
        for (c, o) in out.iter_mut().enumerate() {
            let (x, y) = centre(c, r);
            let q = Cx::new(x - cx, y - cy);
            let mut m = 0f32;
            for (k, s) in surveys.iter().enumerate() {
                let Some(p) = placements.get(k).copied().flatten() else {
                    continue;
                };
                let pk = p.apply(q);
                m = m.max(survey_at(s, sw, sh, pk.re + cx, pk.im + cy));
            }
            *o = m;
        }
    });
    let content = emax.iter().filter(|&&m| f64::from(m) > floor).count() as f64 / emax.len() as f64;
    let masks = surveys
        .par_iter()
        .enumerate()
        .map(|(k, s)| {
            let Some(inv) = placements
                .get(k)
                .copied()
                .flatten()
                .and_then(|p| p.invert())
            else {
                return vec![false; sw * sh];
            };
            let mut mask = vec![false; sw * sh];
            for r in 0..sh {
                for c in 0..sw {
                    let (x, y) = centre(c, r);
                    let q = inv.apply(Cx::new(x - cx, y - cy));
                    let m = survey_at(&emax, sw, sh, q.re + cx, q.im + cy);
                    let e = s[r * sw + c];
                    mask[r * sw + c] =
                        m > 0.0 && f64::from(m) > floor && f64::from(e) >= fraction * f64::from(m);
                }
            }
            mask
        })
        .collect();
    (masks, content)
}

/// The tile grid: centred in the plane, [`TILE`] px tiles.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Grid {
    pub nx: usize,
    pub ny: usize,
    pub ox: usize,
    pub oy: usize,
}

impl Grid {
    pub(crate) fn of(geom: PlaneGeometry) -> Self {
        let nx = geom.width / TILE;
        let ny = geom.height / TILE;
        Self {
            nx,
            ny,
            ox: (geom.width - nx * TILE) / 2,
            oy: (geom.height - ny * TILE) / 2,
        }
    }

    /// Tile centre relative to the plane centre.
    fn centre(&self, tx: usize, ty: usize, geom: PlaneGeometry) -> Cx {
        let half = (TILE as f64 - 1.0) * 0.5;
        Cx::new(
            (self.ox + tx * TILE) as f64 + half - geom.width as f64 * 0.5,
            (self.oy + ty * TILE) as f64 + half - geom.height as f64 * 0.5,
        )
    }
}

/// One pair to measure, and the tiles of it in focus in both planes.
#[derive(Clone, Debug)]
pub(crate) struct PairPlan {
    pub i: usize,
    pub j: usize,
    /// (tx, ty) of tiles worth measuring.
    pub tiles: Vec<(usize, usize)>,
}

fn rel(placements: &[Option<Similarity>], i: usize, j: usize) -> Option<Similarity> {
    let pi = placements.get(i).copied().flatten()?;
    let pj = placements.get(j).copied().flatten()?;
    Some(pi.invert()?.then(pj))
}

/// Pairs and tiles in focus in both planes, by the survey.
pub(crate) fn plan_pairs(
    masks: &[Vec<bool>],
    geom: PlaneGeometry,
    placements: &[Option<Similarity>],
    spans: &[usize],
) -> (Vec<PairPlan>, Vec<(usize, usize, usize)>) {
    let n = masks.len();
    let grid = Grid::of(geom);
    let (sw, sh) = survey_size(geom);
    let (cx, cy) = (geom.width as f64 * 0.5, geom.height as f64 * 0.5);
    let per_tile = TILE / CELL;
    let mut pairs: Vec<(usize, usize)> = Vec::new();
    for &s in spans {
        for i in 0..n.saturating_sub(s) {
            pairs.push((i, i + s));
        }
    }
    pairs.sort_unstable_by_key(|&(i, j)| (j, i));
    pairs.dedup();
    let planned: Vec<Option<PairPlan>> = pairs
        .par_iter()
        .map(|&(i, j)| {
            let t = rel(placements, i, j)?;
            let (mi, mj) = (&masks[i], &masks[j]);
            let mut tiles = Vec::new();
            for ty in 0..grid.ny {
                for tx in 0..grid.nx {
                    let mut both = 0usize;
                    let c0 = (grid.ox / CELL) + tx * per_tile;
                    let r0 = (grid.oy / CELL) + ty * per_tile;
                    for r in r0..(r0 + per_tile).min(sh) {
                        for c in c0..(c0 + per_tile).min(sw) {
                            if !mi[r * sw + c] {
                                continue;
                            }
                            let half = (CELL as f64 - 1.0) * 0.5;
                            let p = Cx::new(
                                CELL as f64 * c as f64 + half - cx,
                                CELL as f64 * r as f64 + half - cy,
                            );
                            let q = t.apply(p);
                            let (qc, qr) = (
                                ((q.re + cx) / CELL as f64).floor(),
                                ((q.im + cy) / CELL as f64).floor(),
                            );
                            if qc < 0.0 || qr < 0.0 || qc >= sw as f64 || qr >= sh as f64 {
                                continue;
                            }
                            if mj[qr as usize * sw + qc as usize] {
                                both += 1;
                            }
                        }
                    }
                    if both as f64 >= MIN_COVER * (per_tile * per_tile) as f64 {
                        tiles.push((tx, ty));
                    }
                }
            }
            (!tiles.is_empty()).then_some(PairPlan { i, j, tiles })
        })
        .collect();
    let mut absent = Vec::new();
    let mut out = Vec::new();
    for (p, &(i, j)) in planned.into_iter().zip(&pairs) {
        match p {
            Some(p) => out.push(p),
            None => absent.push((i, j, j - i)),
        }
    }
    (out, absent)
}

// ===========================================================================
// one tile
// ===========================================================================

/// One tile's measurement: frame i coordinates to frame j coordinates at the
/// tile centre `p` (centre-relative), `d` = displacement.
#[derive(Clone, Copy, Debug, Serialize)]
pub(crate) struct TileShift {
    pub i: usize,
    pub j: usize,
    pub tx: usize,
    pub ty: usize,
    pub px: f64,
    pub py: f64,
    pub dx: f64,
    pub dy: f64,
    pub a11: f64,
    pub a12: f64,
    pub a22: f64,
    pub wsum: f64,
    pub resid: f64,
    pub cover: f64,
    /// The last Lucas-Kanade step, plane px.
    pub last_step: f64,
    /// Where the search started (the ordinary map's prediction).
    pub start_dx: f64,
    pub start_dy: f64,
}

impl TileShift {
    /// Held out of the fit and scored by the census.
    pub(crate) fn scored(&self) -> bool {
        (self.tx + self.ty) % 2 == 1
    }

    fn best_direction(&self) -> (f64, f64) {
        let th = 0.5 * (2.0 * self.a12).atan2(self.a11 - self.a22);
        (th.cos(), th.sin())
    }

    fn lambda_max(&self) -> f64 {
        let tr = self.a11 + self.a22;
        let det = self.a11 * self.a22 - self.a12 * self.a12;
        0.5 * (tr + (tr * tr - 4.0 * det).max(0.0).sqrt())
    }
}

#[inline]
fn catmull_rom(t: f32) -> [f32; 4] {
    let t2 = t * t;
    let t3 = t2 * t;
    [
        0.5 * (-t3 + 2.0 * t2 - t),
        0.5 * (3.0 * t3 - 5.0 * t2 + 2.0),
        0.5 * (-3.0 * t3 + 4.0 * t2 + t),
        0.5 * (t3 - t2),
    ]
}

/// A tile fit's buffers, reused across the tiles one thread measures.
pub(crate) struct TileScratch {
    wt: Vec<f32>,
    bi: Vec<f32>,
    gxa: Vec<f32>,
    gya: Vec<f32>,
    bs: Vec<f32>,
    gxb: Vec<f32>,
    gyb: Vec<f32>,
    tmp: Vec<f32>,
}

impl TileScratch {
    pub(crate) fn new() -> Self {
        let z = || vec![0f32; TILE * TILE];
        Self {
            wt: z(),
            bi: z(),
            gxa: z(),
            gya: z(),
            bs: z(),
            gxb: z(),
            gyb: z(),
            tmp: vec![0f32; (TILE + 3) * TILE],
        }
    }
}

/// Rows and columns of a tile, half-open.
#[derive(Clone, Copy, Debug)]
struct Region {
    r0: usize,
    r1: usize,
    c0: usize,
    c1: usize,
}

impl Region {
    /// Grown by one sample, inside the tile.
    fn grown(self) -> Self {
        Self {
            r0: self.r0.saturating_sub(1),
            r1: (self.r1 + 1).min(TILE),
            c0: self.c0.saturating_sub(1),
            c1: (self.c1 + 1).min(TILE),
        }
    }
}

/// `src` sampled at `(x0 + c + dx, y0 + r + dy)` over `reg` of a
/// `TILE x TILE` tile (the rest of `out` is left as it was), Catmull-Rom,
/// clamped borders. `tmp` holds `(TILE + 3) x TILE`.
#[allow(clippy::too_many_arguments)]
fn sample_shifted(
    src: &[f32],
    w: usize,
    h: usize,
    (x0, y0): (usize, usize),
    (dx, dy): (f64, f64),
    reg: Region,
    tmp: &mut [f32],
    out: &mut [f32],
) {
    let ix = dx.floor();
    let iy = dy.floor();
    let wx = catmull_rom((dx - ix) as f32);
    let wy = catmull_rom((dy - iy) as f32);
    let (ix, iy) = (ix as isize, iy as isize);
    let clampx = |x: isize| x.clamp(0, w as isize - 1) as usize;
    let clampy = |y: isize| y.clamp(0, h as isize - 1) as usize;
    let base = x0 as isize + ix - 1;
    let inside = base >= 0 && (base + TILE as isize + 3) <= w as isize;
    // horizontal pass over the region's rows and the three below
    for rr in reg.r0..reg.r1 + 3 {
        let y = clampy(y0 as isize + iy + rr as isize - 1);
        let row = &src[y * w..(y + 1) * w];
        let t = &mut tmp[rr * TILE + reg.c0..rr * TILE + reg.c1];
        if inside {
            let b = base as usize;
            for (c, o) in (reg.c0..reg.c1).zip(t.iter_mut()) {
                let s = &row[b + c..b + c + 4];
                *o = s[0] * wx[0] + s[1] * wx[1] + s[2] * wx[2] + s[3] * wx[3];
            }
        } else {
            for (c, o) in (reg.c0..reg.c1).zip(t.iter_mut()) {
                let mut acc = 0f32;
                for (n, wv) in wx.iter().enumerate() {
                    acc += row[clampx(base + c as isize + n as isize)] * wv;
                }
                *o = acc;
            }
        }
    }
    for r in reg.r0..reg.r1 {
        let o = &mut out[r * TILE + reg.c0..r * TILE + reg.c1];
        o.fill(0.0);
        for (m, wv) in wy.iter().enumerate() {
            let t = &tmp[(r + m) * TILE + reg.c0..(r + m) * TILE + reg.c1];
            for (a, b) in o.iter_mut().zip(t) {
                *a += b * wv;
            }
        }
    }
}

/// Central differences (one-sided at the tile's edges) over `reg`.
fn gradients(t: &[f32], reg: Region, gx: &mut [f32], gy: &mut [f32]) {
    for r in reg.r0..reg.r1 {
        for c in reg.c0..reg.c1 {
            let i = r * TILE + c;
            let (l, rr) = (c.saturating_sub(1), (c + 1).min(TILE - 1));
            gx[i] = (t[r * TILE + rr] - t[r * TILE + l]) / (rr - l) as f32;
            let (u, d) = (r.saturating_sub(1), (r + 1).min(TILE - 1));
            gy[i] = (t[d * TILE + c] - t[u * TILE + c]) / (d - u) as f32;
        }
    }
}

/// Weighted Lucas-Kanade translation of one tile, frame i to frame j.
#[cfg(test)]
#[allow(clippy::too_many_arguments)]
pub(crate) fn measure_tile(
    a: &Prepared,
    b: &Prepared,
    mask_a: &[bool],
    mask_b: &[bool],
    geom: PlaneGeometry,
    grid: &Grid,
    tile: (usize, usize),
    pair: (usize, usize),
    start: Cx,
) -> Option<TileShift> {
    measure_tile_with(
        &mut TileScratch::new(),
        a,
        b,
        mask_a,
        mask_b,
        geom,
        grid,
        tile,
        pair,
        start,
        false,
    )
}

/// [`measure_tile`] on reused buffers. Only the box holding the tile's
/// weighted samples is sampled, differentiated and summed (grown by one sample
/// for the differences); the sums visit the weighted samples in the same
/// order as a whole-tile pass, so the result is the same to the bit.
///
/// `shifted` ([`MASK_ENV`], A6): frame j's mask and glint weight are read at
/// the sample `start` predicts in frame j, where its band is read; otherwise
/// at frame i's sample (each mask lives in its own plane's coordinates, so
/// that is off by the shift: at span 32 about 7.7 px at a corner).
#[allow(clippy::too_many_arguments)]
pub(crate) fn measure_tile_with(
    sc: &mut TileScratch,
    a: &Prepared,
    b: &Prepared,
    mask_a: &[bool],
    mask_b: &[bool],
    geom: PlaneGeometry,
    grid: &Grid,
    (tx, ty): (usize, usize),
    (i, j): (usize, usize),
    start: Cx,
    shifted: bool,
) -> Option<TileShift> {
    let (w, h) = (geom.width, geom.height);
    let (sw, _) = survey_size(geom);
    let (ox, oy) = if shifted {
        (start.re.round() as isize, start.im.round() as isize)
    } else {
        (0, 0)
    };
    let in_b = |v: usize, o: isize, n: usize| (v as isize + o).clamp(0, n as isize - 1) as usize;
    let x0 = grid.ox + tx * TILE;
    let y0 = grid.oy + ty * TILE;
    let TileScratch {
        wt,
        bi,
        gxa,
        gya,
        bs,
        gxb,
        gyb,
        tmp,
    } = sc;
    // weights and the reference tile
    wt.fill(0.0);
    let mut covered = 0usize;
    let mut reg = Region {
        r0: TILE,
        r1: 0,
        c0: TILE,
        c1: 0,
    };
    for r in 0..TILE {
        let y = y0 + r;
        let cr = (y / CELL).min(mask_a.len() / sw - 1);
        let yb = in_b(y, oy, h);
        let crb = (yb / CELL).min(mask_b.len() / sw - 1);
        for c in 0..TILE {
            let x = x0 + c;
            let cc = (x / CELL).min(sw - 1);
            let xb = in_b(x, ox, w);
            let ccb = (xb / CELL).min(sw - 1);
            let both = mask_a[cr * sw + cc] && mask_b[crb * sw + ccb];
            let k = r * TILE + c;
            bi[k] = a.band[y * w + x];
            if both {
                covered += 1;
                let v = a.weight_at(x, y, w).min(b.weight_at(xb, yb, w));
                wt[k] = v;
                if v > 0.0 || v.is_nan() {
                    reg.r0 = reg.r0.min(r);
                    reg.r1 = reg.r1.max(r + 1);
                    reg.c0 = reg.c0.min(c);
                    reg.c1 = reg.c1.max(c + 1);
                }
            }
        }
    }
    let cover = covered as f64 / (TILE * TILE) as f64;
    if cover < MIN_COVER || reg.r1 == 0 {
        return None;
    }
    let near = reg.grown();
    gradients(bi, reg, gxa, gya);
    let (mut dx, mut dy) = (start.re, start.im);
    let mut last = f64::INFINITY;
    let mut sums = [0f64; 7];
    for it in 0..=LK_ITERS {
        sample_shifted(&b.band, w, h, (x0, y0), (dx, dy), near, tmp, bs);
        gradients(bs, reg, gxb, gyb);
        sums = [0f64; 7];
        for r in reg.r0..reg.r1 {
            for k in r * TILE + reg.c0..r * TILE + reg.c1 {
                let wv = wt[k];
                if wv <= 0.0 {
                    continue;
                }
                let gx = 0.5 * (gxa[k] + gxb[k]);
                let gy = 0.5 * (gya[k] + gyb[k]);
                let e = bi[k] - bs[k];
                let (wv, gx, gy, e) = (f64::from(wv), f64::from(gx), f64::from(gy), f64::from(e));
                sums[0] += wv * gx * gx;
                sums[1] += wv * gx * gy;
                sums[2] += wv * gy * gy;
                sums[3] += wv * gx * e;
                sums[4] += wv * gy * e;
                sums[5] += wv * e * e;
                sums[6] += wv;
            }
        }
        if it == LK_ITERS {
            break;
        }
        let det = sums[0] * sums[2] - sums[1] * sums[1];
        if det.is_nan() || det <= 1e-12 {
            return None;
        }
        let sx = ((sums[2] * sums[3] - sums[1] * sums[4]) / det).clamp(-2.0, 2.0);
        let sy = ((sums[0] * sums[4] - sums[1] * sums[3]) / det).clamp(-2.0, 2.0);
        dx += sx;
        dy += sy;
        last = sx.hypot(sy);
        if last < 1e-3 {
            sample_shifted(&b.band, w, h, (x0, y0), (dx, dy), near, tmp, bs);
            gradients(bs, reg, gxb, gyb);
            sums = [0f64; 7];
            for r in reg.r0..reg.r1 {
                for k in r * TILE + reg.c0..r * TILE + reg.c1 {
                    let wv = wt[k];
                    if wv <= 0.0 {
                        continue;
                    }
                    let gx = f64::from(0.5 * (gxa[k] + gxb[k]));
                    let gy = f64::from(0.5 * (gya[k] + gyb[k]));
                    let e = f64::from(bi[k] - bs[k]);
                    let wv = f64::from(wv);
                    sums[0] += wv * gx * gx;
                    sums[1] += wv * gx * gy;
                    sums[2] += wv * gy * gy;
                    sums[5] += wv * e * e;
                    sums[6] += wv;
                }
            }
            break;
        }
    }
    if sums[6].is_nan() || sums[6] <= 0.0 || !dx.is_finite() || !dy.is_finite() {
        return None;
    }
    let p = grid.centre(tx, ty, geom);
    Some(TileShift {
        i,
        j,
        tx,
        ty,
        px: p.re,
        py: p.im,
        dx,
        dy,
        a11: sums[0],
        a12: sums[1],
        a22: sums[2],
        wsum: sums[6],
        resid: sums[5] / sums[6],
        cover,
        last_step: last,
        start_dx: start.re,
        start_dy: start.im,
    })
}

// ===========================================================================
// the solve
// ===========================================================================

/// A measurement ready for the solve: displacement, location, whitening.
#[derive(Clone, Copy, Debug)]
struct Row {
    i: usize,
    j: usize,
    p: Cx,
    d: Cx,
    /// Upper-triangular whitening `U` with `U^T U = C^-1`.
    u11: f64,
    u12: f64,
    u22: f64,
    span: usize,
}

fn rows_of(meas: &[TileShift], keep: &[bool], kappa: f64) -> Vec<Row> {
    meas.iter()
        .zip(keep)
        .filter(|(_, k)| **k)
        .filter_map(|(m, _)| {
            let det = m.a11 * m.a22 - m.a12 * m.a12;
            let k2 = kappa * kappa * m.resid;
            let floor = SHIFT_FLOOR * SHIFT_FLOOR;
            let c11 = k2 * m.a22 / det + floor;
            let c12 = -k2 * m.a12 / det;
            let c22 = k2 * m.a11 / det + floor;
            let cd = c11 * c22 - c12 * c12;
            if cd.is_nan() || cd <= 0.0 {
                return None;
            }
            let (i11, i12, i22) = (c22 / cd, -c12 / cd, c11 / cd);
            let u11 = i11.sqrt();
            let u12 = i12 / u11;
            let u22 = (i22 - u12 * u12).max(1e-30).sqrt();
            Some(Row {
                i: m.i,
                j: m.j,
                p: Cx::new(m.px, m.py),
                d: Cx::new(m.dx, m.dy),
                u11,
                u12,
                u22,
                span: m.j - m.i,
            })
        })
        .collect()
}

/// Which measurements are good enough to enter at all, for a given `kappa`.
fn keep_mask(meas: &[TileShift], kappa: f64) -> Vec<bool> {
    meas.iter()
        .map(|m| {
            let det = m.a11 * m.a22 - m.a12 * m.a12;
            let lmax = m.lambda_max();
            let sig = kappa * (m.resid / lmax.max(1e-30)).sqrt();
            let moved = (m.dx - m.start_dx).hypot(m.dy - m.start_dy);
            m.cover > MIN_COVER
                && m.resid > 0.0
                && det > 0.0
                && sig < KEEP_SIGMA
                && moved < 4.0
                && m.last_step < 0.05
        })
        .collect()
}

/// Per-plane placement parameters, reference to frame: `A = (1 + g) + i rot`, `B = (tx, ty)`.
#[derive(Clone, Debug, Serialize)]
pub(crate) struct Track {
    pub g: Vec<f64>,
    pub rot: Vec<f64>,
    pub tx: Vec<f64>,
    pub ty: Vec<f64>,
}

impl Track {
    fn identity(n: usize) -> Self {
        Self {
            g: vec![0.0; n],
            rot: vec![0.0; n],
            tx: vec![0.0; n],
            ty: vec![0.0; n],
        }
    }

    fn a(&self, k: usize) -> Cx {
        Cx::new(1.0 + self.g[k], self.rot[k])
    }

    fn b(&self, k: usize) -> Cx {
        Cx::new(self.tx[k], self.ty[k])
    }

    pub(crate) fn placements(&self) -> Vec<Option<Similarity>> {
        (0..self.g.len())
            .map(|k| {
                Some(Similarity {
                    a: self.a(k),
                    b: self.b(k),
                })
            })
            .collect()
    }
}

/// Predicted displacement at `p` in frame i for a placement set.
fn predict(p: &[Option<Similarity>], i: usize, j: usize, at: Cx) -> Option<Cx> {
    let t = rel(p, i, j)?;
    Some(t.apply(at) - at)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Model {
    Track,
    Poly,
}

/// Positions normalised to unit median step, from commanded focus or index.
fn normalised_positions(positions: Option<&[f64]>, n: usize) -> Vec<f64> {
    let raw: Vec<f64> = match positions {
        Some(p) if p.len() == n && p.iter().all(|v| v.is_finite()) => p.to_vec(),
        _ => (0..n).map(|k| k as f64).collect(),
    };
    let mut steps: Vec<f64> = raw
        .windows(2)
        .map(|w| (w[1] - w[0]).abs())
        .filter(|s| *s > 0.0)
        .collect();
    if steps.is_empty() {
        return (0..n).map(|k| k as f64).collect();
    }
    let mid = steps.len() / 2;
    steps.select_nth_unstable_by(mid, f64::total_cmp);
    let step = steps[mid];
    let sign = if raw.last() >= raw.first() { 1.0 } else { -1.0 };
    raw.iter().map(|v| sign * (v - raw[0]) / step).collect()
}

fn chebyshev(m: usize, u: f64) -> f64 {
    match m {
        0 => 1.0,
        1 => u,
        _ => {
            let (mut a, mut b) = (1.0, u);
            for _ in 2..=m {
                let c = 2.0 * u * b - a;
                a = b;
                b = c;
            }
            b
        }
    }
}

struct Layout {
    n: usize,
    reference: usize,
    rot: bool,
    model: Model,
    /// Columns: per non-reference plane (g?, rot?, tx, ty); poly coefficients first.
    poly_cols: usize,
    per: usize,
    u: Vec<f64>,
}

impl Layout {
    fn new(n: usize, reference: usize, rot: bool, model: Model, t: &[f64]) -> Self {
        let lo = t.iter().copied().fold(f64::INFINITY, f64::min);
        let hi = t.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        let u = t
            .iter()
            .map(|v| {
                if hi > lo {
                    2.0 * (v - lo) / (hi - lo) - 1.0
                } else {
                    0.0
                }
            })
            .collect();
        let poly_cols = if model == Model::Poly { POLY_DEGREE } else { 0 };
        let per = (if model == Model::Track { 1 } else { 0 }) + usize::from(rot) + 2;
        Self {
            n,
            reference,
            rot,
            model,
            poly_cols,
            per,
            u,
        }
    }

    fn cols(&self) -> usize {
        self.poly_cols + self.per * (self.n - 1)
    }

    fn slot(&self, k: usize) -> Option<usize> {
        match k.cmp(&self.reference) {
            std::cmp::Ordering::Equal => None,
            std::cmp::Ordering::Less => Some(self.poly_cols + self.per * k),
            std::cmp::Ordering::Greater => Some(self.poly_cols + self.per * (k - 1)),
        }
    }

    /// (column, d g_k / d column) for plane k's scale.
    fn g_cols(&self, k: usize) -> Vec<(usize, f64)> {
        match self.model {
            Model::Track => self.slot(k).map(|s| vec![(s, 1.0)]).unwrap_or_default(),
            Model::Poly => (1..=POLY_DEGREE)
                .map(|m| {
                    (
                        m - 1,
                        chebyshev(m, self.u[k]) - chebyshev(m, self.u[self.reference]),
                    )
                })
                .collect(),
        }
    }

    fn rot_col(&self, k: usize) -> Option<usize> {
        if !self.rot {
            return None;
        }
        self.slot(k)
            .map(|s| s + usize::from(self.model == Model::Track))
    }

    fn t_cols(&self, k: usize) -> Option<(usize, usize)> {
        self.slot(k).map(|s| {
            let o = s + usize::from(self.model == Model::Track) + usize::from(self.rot);
            (o, o + 1)
        })
    }

    fn apply(&self, track: &mut Track, delta: &[f64], poly: &mut [f64]) {
        if self.model == Model::Poly {
            for (m, c) in poly.iter_mut().enumerate() {
                *c += delta[m];
            }
        }
        for k in 0..self.n {
            if self.model == Model::Poly {
                track.g[k] = (1..=POLY_DEGREE)
                    .map(|m| {
                        poly[m - 1]
                            * (chebyshev(m, self.u[k]) - chebyshev(m, self.u[self.reference]))
                    })
                    .sum();
            } else if let Some(s) = self.slot(k) {
                track.g[k] += delta[s];
            }
            if let Some(c) = self.rot_col(k) {
                track.rot[k] += delta[c];
            }
            if let Some((cx, cy)) = self.t_cols(k) {
                track.tx[k] += delta[cx];
                track.ty[k] += delta[cy];
            }
        }
    }
}

/// Dense symmetric positive definite solve by Cholesky (in place).
fn cholesky_solve(mut a: Vec<f64>, mut b: Vec<f64>, n: usize) -> Option<Vec<f64>> {
    for j in 0..n {
        let mut s = a[j * n + j];
        for k in 0..j {
            s -= a[j * n + k] * a[j * n + k];
        }
        if s.is_nan() || s <= 0.0 {
            return None;
        }
        let d = s.sqrt();
        a[j * n + j] = d;
        for i in j + 1..n {
            let mut s = a[i * n + j];
            for k in 0..j {
                s -= a[i * n + k] * a[j * n + k];
            }
            a[i * n + j] = s / d;
        }
    }
    for i in 0..n {
        let mut s = b[i];
        for k in 0..i {
            s -= a[i * n + k] * b[k];
        }
        b[i] = s / a[i * n + i];
    }
    for i in (0..n).rev() {
        let mut s = b[i];
        for k in i + 1..n {
            s -= a[k * n + i] * b[k];
        }
        b[i] = s / a[i * n + i];
    }
    Some(b)
}

/// Accumulate one whitened row pair (x and y components) into the normal equations.
fn add_rows(
    nm: &mut [f64],
    rhs: &mut [f64],
    cols: usize,
    jac: &[(usize, Cx)],
    r: Cx,
    row: &Row,
    w: f64,
) {
    // whitened: e1 = u11 rx + u12 ry, e2 = u22 ry
    let e1 = row.u11 * r.re + row.u12 * r.im;
    let e2 = row.u22 * r.im;
    let j1: Vec<(usize, f64)> = jac
        .iter()
        .map(|(c, v)| (*c, row.u11 * v.re + row.u12 * v.im))
        .collect();
    let j2: Vec<(usize, f64)> = jac.iter().map(|(c, v)| (*c, row.u22 * v.im)).collect();
    for (jj, e) in [(&j1, e1), (&j2, e2)] {
        for &(ca, va) in jj.iter() {
            rhs[ca] += w * va * e;
            for &(cb, vb) in jj.iter() {
                nm[ca * cols + cb] += w * va * vb;
            }
        }
    }
}

fn add_prior(
    nm: &mut [f64],
    rhs: &mut [f64],
    cols: usize,
    terms: &[(Option<usize>, f64, f64)],
    sigma: f64,
) {
    // residual = -(sum coef * value) / sigma; jacobian coef / sigma
    let value: f64 = terms.iter().map(|(_, c, v)| c * v).sum();
    let e = -value / sigma;
    let live: Vec<(usize, f64)> = terms
        .iter()
        .filter_map(|(c, k, _)| c.map(|c| (c, k / sigma)))
        .collect();
    for &(ca, va) in &live {
        rhs[ca] += va * e;
        for &(cb, vb) in &live {
            nm[ca * cols + cb] += va * vb;
        }
    }
}

/// Whitened residual norm of a row under a track.
fn whitened(track: &Track, row: &Row) -> f64 {
    let ai = track.a(row.i);
    let aj = track.a(row.j);
    let q = (row.p - track.b(row.i)) * ai.recip().unwrap_or(Cx::ONE);
    let pred = aj * q + track.b(row.j) - row.p;
    let r = row.d - pred;
    let e1 = row.u11 * r.re + row.u12 * r.im;
    let e2 = row.u22 * r.im;
    e1.hypot(e2)
}

fn solve_track(
    rows: &[Row],
    n: usize,
    reference: usize,
    t: &[f64],
    rot: bool,
    model: Model,
) -> Option<Track> {
    let lay = Layout::new(n, reference, rot, model, t);
    let cols = lay.cols();
    let mut track = Track::identity(n);
    let mut poly = vec![0.0; lay.poly_cols];
    let mut weights = vec![1.0; rows.len()];
    for _ in 0..8 {
        let mut nm = vec![0.0; cols * cols];
        let mut rhs = vec![0.0; cols];
        for (row, w) in rows.iter().zip(&weights) {
            let ai = track.a(row.i);
            let aj = track.a(row.j);
            let inv = ai.recip()?;
            let q = (row.p - track.b(row.i)) * inv;
            let pred = aj * q + track.b(row.j) - row.p;
            let r = row.d - pred;
            let mut jac: Vec<(usize, Cx)> = Vec::with_capacity(12);
            let i_unit = Cx::new(0.0, 1.0);
            let dq_i = -(aj * q * inv); // d pred / d A_i (complex)
            for (c, k) in lay.g_cols(row.j) {
                jac.push((c, q.scale(k)));
            }
            for (c, k) in lay.g_cols(row.i) {
                jac.push((c, dq_i.scale(k)));
            }
            if let Some(c) = lay.rot_col(row.j) {
                jac.push((c, i_unit * q));
            }
            if let Some(c) = lay.rot_col(row.i) {
                jac.push((c, i_unit * dq_i));
            }
            if let Some((cx, cy)) = lay.t_cols(row.j) {
                jac.push((cx, Cx::ONE));
                jac.push((cy, i_unit));
            }
            if let Some((cx, cy)) = lay.t_cols(row.i) {
                let d = -(aj * inv);
                jac.push((cx, d));
                jac.push((cy, i_unit * d));
            }
            // merge duplicate columns (poly coefficients appear for both planes)
            jac.sort_by_key(|(c, _)| *c);
            let mut merged: Vec<(usize, Cx)> = Vec::with_capacity(jac.len());
            for (c, v) in jac {
                match merged.last_mut() {
                    Some((lc, lv)) if *lc == c => *lv = *lv + v,
                    _ => merged.push((c, v)),
                }
            }
            add_rows(&mut nm, &mut rhs, cols, &merged, r, row, *w);
        }
        // second-difference priors in focus position
        for k in 1..n - 1 {
            let h0 = (t[k] - t[k - 1]).abs().max(1e-6);
            let h1 = (t[k + 1] - t[k]).abs().max(1e-6);
            let cm = 2.0 / (h0 * (h0 + h1));
            let c0 = -2.0 / (h0 * h1);
            let cp = 2.0 / (h1 * (h0 + h1));
            let ks = [(k - 1, cm), (k, c0), (k + 1, cp)];
            if model == Model::Track {
                let terms: Vec<(Option<usize>, f64, f64)> = ks
                    .iter()
                    .map(|&(q, c)| (lay.slot(q), c, track.g[q]))
                    .collect();
                add_prior(&mut nm, &mut rhs, cols, &terms, PRIOR_SCALE);
            }
            if rot {
                let terms: Vec<(Option<usize>, f64, f64)> = ks
                    .iter()
                    .map(|&(q, c)| (lay.rot_col(q), c, track.rot[q]))
                    .collect();
                add_prior(&mut nm, &mut rhs, cols, &terms, PRIOR_ROT);
            }
            let tx: Vec<(Option<usize>, f64, f64)> = ks
                .iter()
                .map(|&(q, c)| (lay.t_cols(q).map(|t| t.0), c, track.tx[q]))
                .collect();
            add_prior(&mut nm, &mut rhs, cols, &tx, PRIOR_SHIFT);
            let ty: Vec<(Option<usize>, f64, f64)> = ks
                .iter()
                .map(|&(q, c)| (lay.t_cols(q).map(|t| t.1), c, track.ty[q]))
                .collect();
            add_prior(&mut nm, &mut rhs, cols, &ty, PRIOR_SHIFT);
        }
        for c in 0..cols {
            nm[c * cols + c] += 1e-12;
        }
        let delta = cholesky_solve(nm, rhs, cols)?;
        lay.apply(&mut track, &delta, &mut poly);
        for (row, w) in rows.iter().zip(weights.iter_mut()) {
            let rn = whitened(&track, row);
            *w = if rn > HUBER { HUBER / rn } else { 1.0 };
        }
        let step = delta.iter().fold(0.0f64, |m, v| m.max(v.abs()));
        if step < 1e-9 {
            break;
        }
    }
    Some(track)
}

// ===========================================================================
// the census
// ===========================================================================

#[derive(Clone, Debug, Default, Serialize)]
pub(crate) struct CensusCell {
    pub span: usize,
    pub part: usize,
    pub median: f64,
    pub p90: f64,
    pub count: usize,
}

#[derive(Clone, Debug, Default, Serialize)]
pub(crate) struct Census {
    pub cells: Vec<CensusCell>,
    /// Median, 90th percentile and count per census span, whole stack.
    pub by_span: Vec<(usize, f64, f64, usize)>,
    /// Mean over the census spans of the median and the 90th percentile's
    /// average: the score the choice compares. The tail is in it because a
    /// tile on a leg scores only across the leg, where a scale error does not
    /// show; the median alone can miss what the tail carries.
    pub score: f64,
}

impl Census {
    pub(crate) fn span(&self, s: usize) -> Option<f64> {
        self.by_span.iter().find(|r| r.0 == s).map(|r| r.1)
    }
}

fn quantile(v: &mut [f64], q: f64) -> f64 {
    if v.is_empty() {
        return f64::NAN;
    }
    let k = ((v.len() - 1) as f64 * q).round() as usize;
    let (_, x, _) = v.select_nth_unstable_by(k, f64::total_cmp);
    *x
}

/// Residual of scored, kept tiles against a placement set, along each tile's
/// best-measured direction, by span and third of the stack.
pub(crate) fn census(
    meas: &[TileShift],
    keep: &[bool],
    placements: &[Option<Similarity>],
    n: usize,
) -> Census {
    let mut groups: HashMap<(usize, usize), Vec<f64>> = HashMap::new();
    let mut spans: HashMap<usize, Vec<f64>> = HashMap::new();
    for (m, k) in meas.iter().zip(keep) {
        if !*k || !m.scored() || !CENSUS_SPANS.contains(&(m.j - m.i)) {
            continue;
        }
        let Some(pred) = predict(placements, m.i, m.j, Cx::new(m.px, m.py)) else {
            continue;
        };
        let (nx, ny) = m.best_direction();
        let e = ((m.dx - pred.re) * nx + (m.dy - pred.im) * ny).abs();
        let part = (3 * m.j / n.max(1)).min(2);
        groups.entry((m.j - m.i, part)).or_default().push(e);
        spans.entry(m.j - m.i).or_default().push(e);
    }
    let mut c = Census::default();
    for s in CENSUS_SPANS {
        for part in 0..3 {
            let mut v = groups.remove(&(s, part)).unwrap_or_default();
            let count = v.len();
            c.cells.push(CensusCell {
                span: s,
                part,
                median: quantile(&mut v, 0.5),
                p90: quantile(&mut v, 0.9),
                count,
            });
        }
        let mut v = spans.remove(&s).unwrap_or_default();
        let count = v.len();
        let median = quantile(&mut v, 0.5);
        let p90 = quantile(&mut v, 0.9);
        c.by_span.push((s, median, p90, count));
    }
    let finite: Vec<f64> = c
        .by_span
        .iter()
        .map(|r| 0.5 * (r.1 + r.2))
        .filter(|v| v.is_finite())
        .collect();
    c.score = if finite.is_empty() {
        f64::INFINITY
    } else {
        finite.iter().sum::<f64>() / finite.len() as f64
    };
    c
}

fn census_table(name: &str, c: &Census) -> String {
    let mut s = format!(
        "in-focus census, {name}: |residual| along each tile's best direction, plane px, median / p90 (tiles) by third\n"
    );
    for span in CENSUS_SPANS {
        let cells: Vec<String> = c
            .cells
            .iter()
            .filter(|x| x.span == span)
            .map(|x| format!("{:.3} / {:.3} ({})", x.median, x.p90, x.count))
            .collect();
        s += &format!("                  span {span}: {}\n", cells.join("   "));
    }
    s
}

// ===========================================================================
// the whole solve
// ===========================================================================

#[derive(Debug, Serialize)]
pub(crate) struct Outcome {
    /// The chosen placements (reference -> frame).
    #[serde(skip)]
    pub placements: Vec<Option<Similarity>>,
    pub chose_infocus: bool,
    pub census_infocus: Census,
    pub census_ladder: Census,
    pub kappa: f64,
    pub model: String,
    pub stabiliser: Stabiliser,
    pub measured_pairs: usize,
    pub absent_pairs: usize,
    pub absent_by_span: Vec<(usize, usize)>,
    pub tiles: usize,
    pub kept: usize,
    pub prior_only_planes: Vec<usize>,
    pub seconds_survey: f64,
    pub seconds_measure: f64,
    pub seconds_solve: f64,
    pub track: Track,
    pub line: String,
    /// How far the in-focus map moved any frame from the starting map: the
    /// largest displacement over a 9 x 9 grid of the plane, plane px (A5).
    pub largest_move_px: f64,
    /// `STREHL_PLACEMENT_FIELD` (when not off): each frame's local placement
    /// correction against [`Self::placements`] ([`field::measure`]).
    #[serde(skip)]
    pub field: Option<Vec<Option<strehl_core::align::LocalField>>>,
}

/// The largest displacement between two placement sets over a 9 x 9 grid
/// of the plane (centred plane px), over every frame placed in both.
pub(crate) fn largest_move(
    a: &[Option<Similarity>],
    b: &[Option<Similarity>],
    geom: PlaneGeometry,
) -> f64 {
    let (w, h) = (geom.width as f64, geom.height as f64);
    let grid: Vec<Cx> = (0..9)
        .flat_map(|i| {
            (0..9).map(move |j| Cx::new(w * (i as f64 / 8.0 - 0.5), h * (j as f64 / 8.0 - 0.5)))
        })
        .collect();
    a.iter()
        .zip(b)
        .filter_map(|(p, q)| Some(((*p)?, (*q)?)))
        .flat_map(|(p, q)| grid.iter().map(move |&g| (p.apply(g) - q.apply(g)).abs()))
        .fold(0.0, f64::max)
}

/// Thread-seconds spent in each part of the in-focus solve, for its log line.
#[derive(Default)]
struct Spent {
    decode: AtomicU64,
    prepare: AtomicU64,
    tiles: AtomicU64,
}

impl Spent {
    fn add(slot: &AtomicU64, since: std::time::Instant) {
        slot.fetch_add(since.elapsed().as_nanos() as u64, Ordering::Relaxed);
    }

    fn secs(slot: &AtomicU64) -> f64 {
        slot.load(Ordering::Relaxed) as f64 * 1e-9
    }
}

/// Bytes a prepared frame holds.
fn prepared_bytes(geom: PlaneGeometry) -> usize {
    // the band (f32), the glint neighbourhood (bool), the energy blocks
    geom.pixels() * 5 + geom.pixels() / (QUARTER * QUARTER) * 4
}

fn decode_plane(path: &Path) -> Result<(strehl_raw::Frame, PlaneGeometry, Vec<f32>)> {
    let raw = strehl_raw::decode(path).with_context(|| format!("decoding {}", path.display()))?;
    let (geom, plane) = super::alignment_plane(&raw);
    Ok((raw, geom, plane))
}

/// The capture's subject outline (`manifest.json` `plan.subject.rings`,
/// normalised to the active area) on the alignment plane, when it has one.
/// Read here rather than through the tone's parser so the examples that
/// include `align_cmd.rs` by path build without the writer; a malformed
/// outline is no outline (the cap then comes from the frame).
fn subject_mask(dir: &Path, geom: PlaneGeometry) -> Option<Vec<bool>> {
    let text = std::fs::read_to_string(dir.join("manifest.json")).ok()?;
    let v: serde_json::Value = serde_json::from_str(&text).ok()?;
    let rings = v.get("plan")?.get("subject")?.get("rings")?;
    let rings: Vec<Vec<[f32; 2]>> = serde_json::from_value(rings.clone()).ok()?;
    let valid = |r: &Vec<[f32; 2]>| {
        r.len() >= 3
            && r.iter()
                .flatten()
                .all(|c| c.is_finite() && (-0.001..=1.001).contains(c))
    };
    if rings.is_empty() || !rings.iter().all(valid) {
        return None;
    }
    Some(strehl_core::subject::rasterize(
        &rings,
        geom.width,
        geom.height,
        [1.0 / geom.width as f64, 1.0 / geom.height as f64],
    ))
}

/// Solve placements on in-focus tiles. `ladder` is the ordinary map (its
/// placements put survey cells into reference coordinates, start each tile's
/// search, and are the census's other arm).
pub(crate) fn solve(
    dir: &Path,
    paths: &[PathBuf],
    positions: Option<&[f64]>,
    ladder: &WarpMap,
    reference: usize,
    spans: &[usize],
    tuning: &Tuning,
) -> Result<Outcome> {
    let n = paths.len();
    let ladder_p: Vec<Option<Similarity>> = (0..n).map(|k| ladder.placement(k).ok()).collect();
    let t0 = std::time::Instant::now();

    // the stack's stabiliser, from the reference plane
    let (raw, geom, plane) = decode_plane(&paths[reference])?;
    let subject = subject_mask(dir, geom);
    let st = Stabiliser::from_frame(&raw, &plane, subject.as_deref(), tuning.cap_fraction);
    drop((raw, plane));
    eprintln!(
        "alignment      : in-focus tiles ({TILES_ENV}=infocus): cap {:.0} DN ({:.3} of full scale; {} median {:.0} DN; each plane's survey capped on its own frame), glints {}, in focus at {:.2} of a cell's best",
        st.cap_dn,
        st.cap_dn / st.full_scale_dn,
        if subject.is_some() {
            "the outlined subject's"
        } else {
            "the lit samples'"
        },
        st.subject_median_dn,
        if tuning.glint_mask { "masked" } else { "kept" },
        tuning.in_focus
    );

    // survey pass: planes the follower surveyed are read from its journal;
    // the rest are decoded a batch side by side (one thread per file) while
    // the previous batch is surveyed one frame at a time across every thread.
    // A plane's survey is stabilised on its own frame, so it is the same
    // whoever makes it.
    let batch = rayon::current_num_threads().clamp(2, DECODE_BATCH);
    let spent = Spent::default();
    // A decoded plane, with its own stabiliser when asked for (the survey's).
    type Decoded = Vec<(usize, Vec<f32>, Option<Stabiliser>)>;
    let decode = |ks: &[usize], own: bool| -> Result<Decoded> {
        ks.par_iter()
            .map(|&k| {
                let t = std::time::Instant::now();
                let (raw, g, plane) = decode_plane(&paths[k])?;
                if g != geom {
                    bail!(
                        "{}: plane size differs from the reference's",
                        paths[k].display()
                    );
                }
                let own = own.then(|| {
                    Stabiliser::from_frame(&raw, &plane, subject.as_deref(), tuning.cap_fraction)
                });
                Spent::add(&spent.decode, t);
                Ok((k, plane, own))
            })
            .collect()
    };
    let journal = journal::SurveyJournal::open(dir, tuning);
    let mut surveys: Vec<Vec<f32>> = vec![Vec::new(); n];
    if let Some(j) = &journal {
        let got: Vec<Option<Vec<f32>>> = paths
            .par_iter()
            .map(|p| strehl_raw::archive_sha256(p).and_then(|sha| j.get(&sha, geom)))
            .collect();
        for (k, g) in got.into_iter().enumerate() {
            if let Some(g) = g {
                surveys[k] = g;
            }
        }
    }
    let missing: Vec<usize> = (0..n).filter(|&k| surveys[k].is_empty()).collect();
    let journalled = n - missing.len();
    let mut scratch = PrepScratch::default();
    let chunks: Vec<&[usize]> = missing.chunks(batch).collect();
    let mut decoded = match chunks.first() {
        Some(ks) => decode(ks, true)?,
        None => Vec::new(),
    };
    for c in 1..=chunks.len() {
        let (next, done) = rayon::join(
            || chunks.get(c).map(|ks| decode(ks, true)).transpose(),
            || {
                decoded
                    .iter()
                    .map(|(k, plane, own)| {
                        let t = std::time::Instant::now();
                        let own = own.as_ref().expect("decoded with its stabiliser");
                        let survey = survey_of_plane(plane, geom, own, &mut scratch);
                        Spent::add(&spent.prepare, t);
                        (*k, survey)
                    })
                    .collect::<Vec<_>>()
            },
        );
        for (k, sv) in done {
            surveys[k] = sv;
        }
        decoded = next?.unwrap_or_default();
    }
    eprintln!(
        "alignment      : in-focus survey: {journalled} of {n} planes from the follower's journal, {} surveyed here",
        n - journalled
    );
    let unit = noise_energy();
    let floor = tuning.floor * unit;
    // The model's check: the quietest cells of the reference plane read the
    // noise energy when the stabiliser gives unit noise.
    let quiet = {
        let mut v = surveys[reference].clone();
        let k = v.len() / 20;
        let (_, q, _) = v.select_nth_unstable_by(k, |x, y| x.total_cmp(y));
        f64::from(*q)
    };
    let (masks, content) = in_focus_masks(&surveys, geom, &ladder_p, tuning.in_focus, floor);
    eprintln!(
        "alignment      : in-focus content floor {:.1} x the band's noise energy {unit:.4} ({FLOOR_ENV}); the reference plane's quietest 5 % of cells read {quiet:.4}; {:.1} % of cells are content",
        tuning.floor,
        100.0 * content
    );
    if !tuning.mask_shifted {
        eprintln!(
            "alignment      : frame j's in-focus mask and glint weight read at frame i's sample ({MASK_ENV}=same, the first build's reading)"
        );
    }
    drop(surveys);
    let spans: Vec<usize> = spans.iter().copied().filter(|&s| s <= MAX_SPAN).collect();
    let (plans, absent) = plan_pairs(&masks, geom, &ladder_p, &spans);
    let seconds_survey = t0.elapsed().as_secs_f64();

    // measure pass: the same overlap, and each prepared batch's ready pairs
    // measured before the next is taken in
    let t1 = std::time::Instant::now();
    let grid = Grid::of(geom);
    let mut last_use = vec![None::<usize>; n];
    for p in &plans {
        for k in [p.i, p.j] {
            last_use[k] = Some(last_use[k].map_or(p.j, |u: usize| u.max(p.j)));
        }
    }
    let needed: Vec<usize> = (0..n).filter(|&k| last_use[k].is_some()).collect();
    let mut window: HashMap<usize, Prepared> = HashMap::new();
    let mut meas: Vec<TileShift> = Vec::new();
    let mut next = 0usize;
    let mut peak = 0usize;
    // Each frame is prepared on the thread that decoded it, on buffers
    // recycled from frames that left the window.
    let pool: std::sync::Mutex<Vec<(PrepScratch, Vec<f32>)>> = std::sync::Mutex::new(Vec::new());
    let decode_prepared = |ks: &[usize]| -> Result<Vec<(usize, Prepared)>> {
        decode(ks, false)?
            .into_par_iter()
            .map(|(k, plane, _)| {
                let t = std::time::Instant::now();
                let (mut sc, buf) = pool
                    .lock()
                    .unwrap_or_else(|e| e.into_inner())
                    .pop()
                    .unwrap_or_default();
                let prepared = prepare_with(&mut sc, buf, &plane, geom, &st, tuning.glint_mask);
                pool.lock()
                    .unwrap_or_else(|e| e.into_inner())
                    .push((sc, Vec::new()));
                Spent::add(&spent.prepare, t);
                Ok((k, prepared))
            })
            .collect()
    };
    let chunks: Vec<&[usize]> = needed.chunks(batch).collect();
    let mut decoded = match chunks.first() {
        Some(ks) => decode_prepared(ks)?,
        None => Vec::new(),
    };
    for c in 1..=chunks.len() {
        let upto = *chunks[c - 1].last().expect("chunk is not empty");
        let (got, measured) = rayon::join(
            || chunks.get(c).map(|ks| decode_prepared(ks)).transpose(),
            || {
                for (k, prepared) in decoded.drain(..) {
                    window.insert(k, prepared);
                }
                peak = peak.max(window.len() * prepared_bytes(geom));
                let start = next;
                while next < plans.len() && plans[next].j <= upto {
                    next += 1;
                }
                let ready = &plans[start..next];
                let window = &window;
                ready
                    .par_iter()
                    .map(|p| {
                        let (a, b) = (&window[&p.i], &window[&p.j]);
                        p.tiles
                            .par_iter()
                            .map_init(TileScratch::new, |sc, &(tx, ty)| {
                                let c = grid.centre(tx, ty, geom);
                                let s = predict(&ladder_p, p.i, p.j, c).unwrap_or(Cx::ZERO);
                                let t = std::time::Instant::now();
                                let m = measure_tile_with(
                                    sc,
                                    a,
                                    b,
                                    &masks[p.i],
                                    &masks[p.j],
                                    geom,
                                    &grid,
                                    (tx, ty),
                                    (p.i, p.j),
                                    s,
                                    tuning.mask_shifted,
                                );
                                Spent::add(&spent.tiles, t);
                                m
                            })
                            .flatten()
                            .collect::<Vec<_>>()
                    })
                    .collect::<Vec<_>>()
            },
        );
        meas.extend(measured.into_iter().flatten());
        let done: Vec<usize> = window
            .keys()
            .copied()
            .filter(|k| !last_use[*k].is_some_and(|u| u > upto))
            .collect();
        {
            let mut pool = pool.lock().unwrap_or_else(|e| e.into_inner());
            for k in done {
                if let Some(p) = window.remove(&k) {
                    match pool.iter_mut().find(|(_, b)| b.is_empty()) {
                        Some(slot) => slot.1 = p.band,
                        None => pool.push((PrepScratch::default(), p.band)),
                    }
                }
            }
        }
        decoded = got?.unwrap_or_default();
    }
    drop(window);
    let seconds_measure = t1.elapsed().as_secs_f64();

    // solve
    let t2 = std::time::Instant::now();
    let t = normalised_positions(positions, n);
    let rot = tuning.rotation_free;
    // kappa: start where the prototype ended, then measure it from span 1
    let mut kappa = 12.0;
    let mut keep = keep_mask(&meas, kappa);
    let fit_set = |keep: &[bool], all: bool| -> Vec<bool> {
        meas.iter()
            .zip(keep)
            .map(|(m, k)| *k && (all || !m.scored()))
            .collect()
    };
    for _ in 0..3 {
        let rows = rows_of(&meas, &fit_set(&keep, false), kappa);
        let track = solve_track(&rows, n, reference, &t, rot, Model::Track)
            .context("the in-focus solve is singular")?;
        let mut norms: Vec<f64> = rows
            .iter()
            .filter(|r| r.span == 1)
            .map(|r| whitened(&track, r))
            .collect();
        if norms.len() < 20 {
            break;
        }
        let med = quantile(&mut norms, 0.5);
        let next_kappa = (kappa * med / CHI2_MEDIAN_NORM).clamp(0.5, 500.0);
        let settled = (next_kappa / kappa - 1.0).abs() < 0.05;
        kappa = next_kappa;
        keep = keep_mask(&meas, kappa);
        if settled {
            break;
        }
    }
    let even_rows = rows_of(&meas, &fit_set(&keep, false), kappa);
    let track_even = solve_track(&even_rows, n, reference, &t, rot, Model::Track)
        .context("the in-focus solve is singular")?;
    let census_track = census(&meas, &keep, &track_even.placements(), n);
    let mut model = Model::Track;
    let mut census_new = census_track.clone();
    if tuning.scale != ScaleModel::Track
        && let Some(poly_even) = solve_track(&even_rows, n, reference, &t, rot, Model::Poly)
    {
        let census_poly = census(&meas, &keep, &poly_even.placements(), n);
        eprintln!(
            "alignment      : scale model, held-out census score: track {:.3} px, Chebyshev degree {POLY_DEGREE} {:.3} px",
            census_track.score, census_poly.score
        );
        if tuning.scale == ScaleModel::Poly
            || census_poly.score <= POLY_TOLERANCE * census_track.score
        {
            model = Model::Poly;
            census_new = census_poly;
        }
    }
    let mut ladder_census_p = ladder_p.clone();
    if let Some((k, dx, dy)) = tuning.plant
        && let Some(Some(s)) = ladder_census_p.get_mut(k)
    {
        s.b = s.b + Cx::new(dx, dy);
        eprintln!(
            "alignment      : census plant ({PLANT_ENV}): frame {k} of the ordinary map moved by ({dx}, {dy}) px in the census only"
        );
        plant_readout(&meas, &keep, &ladder_p, &ladder_census_p, k);
    }
    let census_old = census(&meas, &keep, &ladder_census_p, n);
    let all_rows = rows_of(&meas, &fit_set(&keep, true), kappa);
    let final_track = solve_track(&all_rows, n, reference, &t, rot, model)
        .context("the in-focus solve is singular")?;
    let mut touched = vec![false; n];
    for r in &all_rows {
        touched[r.i] = true;
        touched[r.j] = true;
    }
    let prior_only: Vec<usize> = (0..n).filter(|&k| k != reference && !touched[k]).collect();
    let seconds_solve = t2.elapsed().as_secs_f64();

    eprint!(
        "{}",
        census_table("this solve (fitted on even tiles)", &census_new)
    );
    eprint!("{}", census_table("the ordinary map", &census_old));
    let too_sparse = prior_only.len() as f64 > MAX_PRIOR_ONLY * n as f64;
    let chose = match tuning.choice {
        Choice::Infocus => true,
        Choice::Ladder => false,
        Choice::Census => !too_sparse && census_new.score <= census_old.score,
    };
    let s4 = |c: &Census| {
        c.span(4)
            .map_or("n/a".to_string(), |v| format!("{v:.2} px"))
    };
    let line = format!(
        "in-focus census, span 4: {} (the ordinary map {}); score {:.3} against {:.3} px; {} chosen{}",
        s4(&census_new),
        s4(&census_old),
        census_new.score,
        census_old.score,
        if chose {
            "in-focus map"
        } else {
            "ordinary map"
        },
        if too_sparse {
            format!("; {} planes rest on the prior alone", prior_only.len())
        } else {
            String::new()
        }
    );
    eprintln!("alignment      : {line}");
    crate::ui_progress::alignment_census(
        census_new.span(4),
        census_old.span(4),
        (census_new.score, census_old.score),
        chose,
    );
    eprintln!(
        "alignment      : in-focus solve: {} pairs measured, {} absent (nothing in focus in both); {} tiles, {} kept; kappa {:.1}; scale {}; rotation {}; {} planes on the prior alone; spans {spans:?}; survey {:.1} s, tiles {:.1} s (prepared frames held at most {:.1} GB), solve {:.1} s (thread-seconds: decode {:.1}, prepare {:.1}, tile fits {:.1})",
        plans.len(),
        absent.len(),
        meas.len(),
        keep.iter().filter(|k| **k).count(),
        kappa,
        if model == Model::Poly {
            "Chebyshev degree 3 in focus position"
        } else {
            "track"
        },
        if rot { "free" } else { "zero" },
        prior_only.len(),
        seconds_survey,
        seconds_measure,
        peak as f64 / 1e9,
        seconds_solve,
        Spent::secs(&spent.decode),
        Spent::secs(&spent.prepare),
        Spent::secs(&spent.tiles)
    );
    let mut absent_by_span: Vec<(usize, usize)> = Vec::new();
    for &s in &spans {
        let c = absent.iter().filter(|a| a.2 == s).count();
        absent_by_span.push((s, c));
    }
    let placements = if chose {
        final_track.placements()
    } else {
        ladder_p.clone()
    };
    let largest_move_px = largest_move(&final_track.placements(), &ladder_p, geom);
    let field = if crate::merge_cmd::placement_field::mode()?
        != crate::merge_cmd::placement_field::Mode::Off
    {
        let t3 = std::time::Instant::now();
        let f = field::measure(&meas, &keep, &placements, geom);
        eprintln!(
            "alignment      : placement field ({}): {} of {n} frames, {} x {} tile nodes, {:.2} s",
            crate::merge_cmd::placement_field::ENV,
            f.iter().flatten().count(),
            Grid::of(geom).nx,
            Grid::of(geom).ny,
            t3.elapsed().as_secs_f64()
        );
        Some(f)
    } else {
        None
    };
    let outcome = Outcome {
        largest_move_px,
        placements,
        chose_infocus: chose,
        census_infocus: census_new,
        census_ladder: census_old,
        kappa,
        model: if model == Model::Poly {
            "poly3".into()
        } else {
            "track".into()
        },
        stabiliser: st,
        measured_pairs: plans.len(),
        absent_pairs: absent.len(),
        absent_by_span,
        tiles: meas.len(),
        kept: keep.iter().filter(|k| **k).count(),
        prior_only_planes: prior_only,
        seconds_survey,
        seconds_measure,
        seconds_solve,
        track: final_track,
        line,
        field,
    };
    if let Some(dir) = &tuning.report {
        write_report(dir, &outcome, &meas, &keep, &ladder_p)?;
    }
    if var(STOP_ENV)?.is_some() {
        bail!("{STOP_ENV} is set: stopped after the in-focus solve (research)");
    }
    Ok(outcome)
}

/// The planted control: residual of the planted frame's span-1 edges, signed, before and after the plant.
fn plant_readout(
    meas: &[TileShift],
    keep: &[bool],
    base: &[Option<Similarity>],
    planted: &[Option<Similarity>],
    k: usize,
) {
    for (i, j) in [(k.wrapping_sub(1), k), (k, k + 1)] {
        let mut before = (Vec::new(), Vec::new());
        let mut after = (Vec::new(), Vec::new());
        for (m, kk) in meas.iter().zip(keep) {
            if !*kk || m.i != i || m.j != j || !m.scored() {
                continue;
            }
            let at = Cx::new(m.px, m.py);
            if let (Some(p0), Some(p1)) = (predict(base, i, j, at), predict(planted, i, j, at)) {
                before.0.push(m.dx - p0.re);
                before.1.push(m.dy - p0.im);
                after.0.push(m.dx - p1.re);
                after.1.push(m.dy - p1.im);
            }
        }
        let n = before.0.len();
        eprintln!(
            "alignment      : census plant, edge {i}-{j}: median signed residual x {:+.3} -> {:+.3}, y {:+.3} -> {:+.3} px ({n} tiles)",
            quantile(&mut before.0, 0.5),
            quantile(&mut after.0, 0.5),
            quantile(&mut before.1, 0.5),
            quantile(&mut after.1, 0.5)
        );
    }
}

fn write_report(
    dir: &Path,
    o: &Outcome,
    meas: &[TileShift],
    keep: &[bool],
    ladder: &[Option<Similarity>],
) -> Result<()> {
    std::fs::create_dir_all(dir).with_context(|| format!("creating {}", dir.display()))?;
    std::fs::write(
        dir.join("infocus-outcome.json"),
        serde_json::to_string_pretty(o)?,
    )?;
    let mut csv = String::from(
        "i,j,tx,ty,px,py,dx,dy,a11,a12,a22,wsum,resid,cover,last_step,start_dx,start_dy,kept,scored\n",
    );
    for (m, k) in meas.iter().zip(keep) {
        csv += &format!(
            "{},{},{},{},{:.3},{:.3},{:.6},{:.6},{:.6e},{:.6e},{:.6e},{:.6e},{:.6e},{:.4},{:.2e},{:.6},{:.6},{},{}\n",
            m.i,
            m.j,
            m.tx,
            m.ty,
            m.px,
            m.py,
            m.dx,
            m.dy,
            m.a11,
            m.a12,
            m.a22,
            m.wsum,
            m.resid,
            m.cover,
            m.last_step,
            m.start_dx,
            m.start_dy,
            u8::from(*k),
            u8::from(m.scored())
        );
    }
    std::fs::write(dir.join("infocus-tiles.csv"), csv)?;
    let mut tr = String::from("frame,g,rot,tx,ty,ladder_g,ladder_rot,ladder_tx,ladder_ty\n");
    for k in 0..o.track.g.len() {
        let l = ladder
            .get(k)
            .copied()
            .flatten()
            .unwrap_or(Similarity::IDENTITY);
        tr += &format!(
            "{k},{:.9e},{:.9e},{:.5},{:.5},{:.9e},{:.9e},{:.5},{:.5}\n",
            o.track.g[k],
            o.track.rot[k],
            o.track.tx[k],
            o.track.ty[k],
            l.a.re - 1.0,
            l.a.im,
            l.b.re,
            l.b.im
        );
    }
    std::fs::write(dir.join("infocus-tracks.csv"), tr)?;
    eprintln!(
        "alignment      : in-focus report written to {}",
        dir.display()
    );
    Ok(())
}

#[path = "align-infocus-journal.rs"]
pub(crate) mod journal;

#[path = "align-infocus-field.rs"]
pub(crate) mod field;

#[cfg(test)]
#[path = "align-infocus-tests.rs"]
mod tests;

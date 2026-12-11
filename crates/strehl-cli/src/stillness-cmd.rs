//! `strehl stillness`: how still the stand was, measured from RAWs (the
//! image-quality frontier plan, capture item C3,
//! `docs/proposals/2026-12-image-quality-frontier/capture.md`).
//!
//! **The unit.** The two green lattices of one RAW (RGGB from the active
//! origin: `a` at (x 1, y 0), `b` at (x 0, y 1), so `b` sits (+0.5, -0.5)
//! lattice samples from `a`) see the same scene through the same exposure
//! with independent noise. Per 256 px tile (128 lattice samples, Hann
//! window, tile mean removed) their real cross-spectrum, de-phased by that
//! half-photosite offset and divided by the window's energy, the samples and
//! the tile mean squared, is the contrast power of the signal in a band,
//! free of noise bias; the mean auto-spectrum minus it is the noise. Bands
//! B1 0.06-0.15 and B2 0.15-0.30 cycles per photosite, bins within one and a
//! half bins of an axis left out (row and column banding is common to both
//! lattices). This is the audit's `lattice_powers`
//! (`experiments/audit-2026-12-08/capture/bands.py`), the estimator of
//! `experiments/frontier-2026-12-10/rig/single.py`, ported.
//!
//! **Aliasing.** One lattice samples every second photosite on each axis, so
//! detail above 0.25 cycles/px on an axis folds into the lattice's bins. In
//! the de-phased cross a fold along one axis enters with a negative sign
//! (the two lattices see it in opposite phase), and under a blur it is
//! attenuated at its true, higher frequency: the uncorrected ratio reads
//! stiller than the motion (review of lane c3c2, finding 4: about 10 % low in
//! `s` with optics passing to 0.55 cycles/px). The same fold makes the
//! lattices differ: per bin, auto minus cross is the noise plus twice the
//! folded power. The noise is white (independent sites); its level per bin
//! is the camera profile's noise model at the tile's level (the engine's
//! model, injected: `strehl_core::profile::noise_model_for`), or, for a
//! camera without a profile, auto minus cross over a low annulus
//! ([`NOISE_RING`]) where little folds; the folded power per band follows
//! ([`TilePowers::alias`], with the radius its source sits at). The blur fit models it ([`alias_kept`]): the band's
//! signal at the long exposure is the true spectrum blurred at its own
//! frequency less the folded power blurred at its source's. A fold across
//! both axes (from beyond 0.35 cycles/px, entering with a positive sign) is
//! not separated; see the record for its residual.
//!
//! **The probe** ([`probe`]): one group at the long exposure and one at a
//! short one of the same scene. Per member, the signal summed over the tiles
//! the short exposure shows clearly (B1 signal over eight times its noise in
//! every short member, no clipped sample in any frame, a level floor) at the
//! long exposure over the same at the short: the power the motion inside
//! the long exposure removed, `M_s(T)^2`. One member suffices, so drift
//! between members does not enter.
//!
//! A level offset between the two exposures (a fraction of a DN that black
//! subtraction leaves, review finding 1) changes every tile's contrast and
//! reads as blur. Per member pair the tiles' levels are regressed, `L_long =
//! g L_short + c` ([`level_fit`]); the intercept, in the short frame's DN, is
//! added to the short tiles' levels before they normalise the contrast. A
//! pure gain (lamp level, exposure ratio, ISO) cancels in contrast units.
//!
//! One Gaussian blur, `M_s(f)^2 = exp(-4 pi^2 s^2 f^2)`, is fitted to the two
//! bands as `s^2` (signed: below zero the long exposure kept more than the
//! short). Motion loses power as `f^2`; a level offset or a change of the
//! lamp's contrast loses it alike in every band, and a focus change between
//! the exposures loses it more evenly than motion (the through-focus width
//! narrows less than `1/f`). A second fit adds a flat loss `d` (power kept
//! `exp(-d)` in every band) to the blur; a flat loss that the errors cannot
//! explain makes the pair **inconclusive**: it is not motion. On a subject
//! with depth a focus change also moves some tiles toward focus and others
//! away, where motion blurs every tile alike: tiles whose B2 ratios spread
//! far beyond the members' noise make the pair inconclusive too (on the
//! dense f/8 stack the bands alone did not catch a focus move; the tiles
//! did).
//!
//! **Errors.** A pair's departure from the stand's typical stillness is
//! dominated by what the stand did during those exposures, not by the tiles:
//! each group is one draw. The error reported for every figure is the root
//! sum of squares of the tile bootstrap, the members' scatter (each member is
//! a probe of its own) over the root of their count, and a floor measured on
//! same-exposure pairs of other runs ([`FLOOR_KEPT`]; the record holds the
//! held-out check). It is the error of one probe as a prediction of the
//! stand at that time, not of the tiles alone.
//!
//! **Member offsets** ([`group_placement`]): where each shot of a four-shot
//! group landed against the first, by the engine's own registration
//! (`pixel_shift::Reference::register`: block luma Lucas-Kanade at photosite
//! resolution, not binned) on up to ten 512 px windows of member 1. Only the
//! window choice uses the 2 x 2 binned frame: the largest high-pass energy
//! over the mean level (photon noise alone gives a constant, scene structure
//! rises above it), no clipped sample in any member, every quarter of the
//! window at least 40 DN a site. A window on the dark ground registers the
//! sensor's fixed pattern at zero shift (MEASURED by the root's
//! `memberstack.py`, whose first window choice did that); the level floor and
//! the ranking keep such windows out (`stillness-cmd-tests.rs` shows both).
//! Each member's offset is the median over the windows; its place the
//! nearest whole photosite; the group's drift is the rms of the members'
//! displacements from their places about their mean (member 1 at zero), the
//! unit of the record's table; a member whose place another member already
//! holds has slipped a whole photosite and is reported. On the furnace
//! series the windows' offsets agree to 0.004-0.022 photosite (sd), where
//! `memberstack.py`'s phase correlation of binned cells spreads 0.02-0.22 and
//! is biased on the members whose place is odd in x (review of lane c3c2,
//! finding 3, MEASURED): this function, not that script, is the reference.
//!
//! **The series** ([`series`]): every group of a run at one position, one
//! member each, on one fixed set of tiles: per group the signal over the
//! series' mean (the record's furnace unit, `furnace_an.py`) and the
//! members' offsets. The stillness trace of a hold. Its band ratios are the
//! lattice cross, uncorrected for aliasing (pulled toward 1).
//!
//! How it can be fooled: (1) a scene that changes between the exposures (a
//! moving subject) reads as blur; a focus change reads partly as blur and
//! partly as a flat loss; (2) the lamp's brightness does not enter (contrast
//! units) unless it changes inside an exposure; (3) a tile set dominated by
//! one glint; clipped tiles are left out; (4) the probe sees one
//! half-minute: a disturbance that comes later is not in it.
//!
//! Read-only over the runs.

use anyhow::{Context, Result, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::path::{Path, PathBuf};
use strehl_core::CfaPlane;
use strehl_core::noise::NoiseModel;
use strehl_core::pixel_shift::{self, MemberView};

use crate::aperture_check_cmd::{C64, fft2_any, freq, hann2};
use crate::pixel_shift_cmd::{RecordedGroup, Tier, all_groups, shutter_seconds};

// ------------------------------------------------------------------ the unit

/// Tile edge in lattice samples (256 photosites).
pub const TILE: usize = 128;
/// Bands in cycles per photosite: B1, B2, B3 (B3 is above the lattices'
/// Nyquist frequency and reads aliases only; it is carried, never used).
pub const BANDS: [(f64, f64); 3] = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.50)];
/// Fine rings for the blur fit: 0.01 cycles/px from 0.02 to 0.50.
pub const FINE_LO: f64 = 0.02;
pub const FINE_WIDTH: f64 = 0.01;
pub const FINE: usize = 48;
/// The annulus (cycles/px) whose auto-minus-cross is the noise: a fold into
/// it comes from 0.40 cycles/px and beyond. Below it, on bright textured
/// tiles, the lattices' windows (half a sample apart on the scene) leak the
/// strong low-frequency signal into auto-minus-cross (MEASURED on the
/// furnace series: 13 % at 0.035 cycles/px, flat from 0.055 to 0.095); where
/// a sharp lens folds detail into this annulus it reads above
/// [`NOISE_RING_LOW`] by more than [`NOISE_RING_AGREE`], and the lower
/// annulus is taken instead.
pub const NOISE_RING: (f64, f64) = (0.05, 0.10);
pub const NOISE_RING_LOW: (f64, f64) = (0.03, 0.05);
pub const NOISE_RING_AGREE: f64 = 1.15;
/// A sample at or above this share of black-to-white is clipped.
pub const CLIP_SHARE: f32 = 0.94;
/// Tiles: B1 signal over noise at least this in every short frame.
pub const SNR_MIN: f64 = 8.0;
/// Tiles: the short frames' level at least this many DN.
pub const PROBE_LEVEL_MIN: f64 = 40.0;
/// The series' level floor (the record's `level > 300` DN at ISO 100).
pub const SERIES_LEVEL_MIN: f64 = 300.0;
/// The level regression: tiles whose short level is at least this (DN), at
/// least [`LEVEL_FIT_TILES`] of them, spanning a factor of
/// [`LEVEL_FIT_SPAN`] in level.
pub const LEVEL_FIT_MIN: f64 = 5.0;
pub const LEVEL_FIT_TILES: usize = 12;
pub const LEVEL_FIT_SPAN: f64 = 4.0;
/// The error floor of a probe's power kept (B1, B2), of its `s^2`
/// (photosites^2) and of its flat loss: one pair's departure from the
/// stand's typical stillness that neither the tiles nor the members show.
/// The smallest floors that put 95 % of the furnace series' held-in
/// same-exposure pairs (the 15 with an even first group) within two
/// errors of 1 (of 0); checked on the 14 held out and on 24 probes of
/// another session (the lane's record, "Rework after review"). Two groups
/// of one exposure are two draws of the stand, so for a probe whose short
/// group is far shorter than its long one they are conservative.
pub const FLOOR_KEPT: [f64; 2] = [0.007, 0.024];
pub const FLOOR_S2: f64 = 0.016;
pub const FLOOR_FLAT: f64 = 0.002;
/// A flat loss makes the pair inconclusive when it exceeds
/// [`FLAT_SIGMAS`] of its error and [`FLAT_MIN`] (power, natural log).
pub const FLAT_SIGMAS: f64 = 2.0;
pub const FLAT_MIN: f64 = 0.01;
/// Tiles that disagree make the pair inconclusive: the spread of the
/// tiles' B2 ratios about the pooled one (weighted by signal) above
/// [`TILE_SPREAD_ONE`] plus the B2 loss, and (with two members or more)
/// above [`TILE_SPREAD_MAX`] times the members' noise in a tile (median
/// over tiles). Motion blurs every tile alike; a focus change on a subject
/// with depth moves some tiles toward focus and others away. MEASURED (the
/// lane's record): motion and same-exposure pairs of three runs spread at
/// most 0.031 (0.15 to 2.5 times the members' noise); focus moves of 6 to
/// 60 lens units on the dense f/8 stack 0.10 to 1.5 (16 to 148 times).
pub const TILE_SPREAD_MAX: f64 = 5.0;
pub const TILE_SPREAD_ONE: f64 = 0.03;

/// Per frequency bin of a tile: its band and fine ring (or none), the
/// de-phasing factor of lattice `b` against lattice `a`, where a fold into
/// it comes from, and the geometry's sums the tile's figures use.
struct Spectrum {
    band: Vec<i8>,
    fine: Vec<i16>,
    dephase: Vec<C64>,
    /// The squared radius (cycles/px) of the nearer single-axis fold's
    /// source: `(fx, fy)` receives `(fx -+ 0.5, fy)` and `(fx, fy -+ 0.5)`.
    alias_f2: Vec<f64>,
    /// 1: inside [`NOISE_RING_LOW`]; 2: inside [`NOISE_RING`].
    noise_bin: Vec<u8>,
    noise_bins: [f64; 2],
    /// Bins per fine ring.
    ring_bins: [f64; FINE],
    /// Per band B1, B2: the sum over its bins of `alias_f2^j`, j = 0, 1, 2.
    band_alias: [[f64; 3]; 2],
    window: Vec<f64>,
    window_sq: f64,
}

impl Spectrum {
    fn new() -> Self {
        let n = TILE;
        let mut band = vec![-1i8; n * n];
        let mut fine = vec![-1i16; n * n];
        let mut dephase = vec![C64::default(); n * n];
        let mut alias_f2 = vec![0.0; n * n];
        let mut noise_bin = vec![0u8; n * n];
        let mut ring_bins = [0.0; FINE];
        let mut band_alias = [[0.0; 3]; 2];
        for y in 0..n {
            for x in 0..n {
                let i = y * n + x;
                // Cycles per photosite: the lattice pitch is two.
                let (fy, fx) = (freq(y, n) / 2.0, freq(x, n) / 2.0);
                let fr = fy.hypot(fx);
                let axis = y.min(n - y) < 2 || x.min(n - x) < 2;
                let f2 =
                    ((0.5 - fx.abs()).powi(2) + fy * fy).min(fx * fx + (0.5 - fy.abs()).powi(2));
                alias_f2[i] = f2;
                if !axis {
                    if let Some(b) = BANDS.iter().position(|(lo, hi)| (*lo..*hi).contains(&fr)) {
                        band[i] = b as i8;
                        if b < 2 {
                            band_alias[b][0] += 1.0;
                            band_alias[b][1] += f2;
                            band_alias[b][2] += f2 * f2;
                        }
                    }
                    let r = ((fr - FINE_LO) / FINE_WIDTH).floor();
                    if (0.0..FINE as f64).contains(&r) {
                        fine[i] = r as i16;
                        ring_bins[r as usize] += 1.0;
                    }
                    noise_bin[i] = if (NOISE_RING_LOW.0..NOISE_RING_LOW.1).contains(&fr) {
                        1
                    } else if (NOISE_RING.0..NOISE_RING.1).contains(&fr) {
                        2
                    } else {
                        0
                    };
                }
                // b's sites are (+1, -1) photosites (y, x) from a's.
                let ang = 2.0 * std::f64::consts::PI * (fy - fx);
                dephase[i] = C64 {
                    re: ang.cos(),
                    im: ang.sin(),
                };
            }
        }
        let window = hann2(n);
        let window_sq = window.iter().map(|w| w * w).sum();
        Self {
            band,
            fine,
            dephase,
            alias_f2,
            noise_bins: [1, 2].map(|c| noise_bin.iter().filter(|v| **v == c).count() as f64),
            noise_bin,
            ring_bins,
            band_alias,
            window,
            window_sq,
        }
    }
}

fn spectrum() -> &'static Spectrum {
    static S: std::sync::OnceLock<Spectrum> = std::sync::OnceLock::new();
    S.get_or_init(Spectrum::new)
}

/// Bins per fine ring of a tile (axis bins left out).
pub fn ring_bins() -> &'static [f64; FINE] {
    &spectrum().ring_bins
}

/// One tile of one frame: signal (cross) and signal plus noise (auto) per
/// band in contrast units, the signal per fine ring, the level (DN above
/// black) and whether a sample clipped; the noise per bin and the folded
/// power per band.
#[derive(Clone, Debug, Default, Serialize)]
pub struct TilePowers {
    pub cross: [f64; 3],
    pub auto: [f64; 3],
    /// Signal (cross) and signal plus noise (auto) per fine ring.
    #[serde(skip)]
    pub fine: Vec<f64>,
    #[serde(skip)]
    pub fine_auto: Vec<f64>,
    pub level: f64,
    pub clipped: bool,
    /// The noise per bin (contrast units): the injected noise model's
    /// variance at the tile's level, or without one [`TilePowers::noise_annulus`].
    /// The folded power of fine ring `r` is `(fine_auto[r] - fine[r] - noise
    /// * ring_bins()[r]) / 2`.
    #[serde(skip)]
    pub noise: f64,
    /// Auto minus cross averaged over [`NOISE_RING`] (or [`NOISE_RING_LOW`],
    /// see there): the noise where nothing else is known; on bright, sharp
    /// tiles it holds folded power too (an upper bound).
    #[serde(skip)]
    pub noise_annulus: f64,
    /// `noise` is the injected model's.
    #[serde(skip)]
    pub noise_model: bool,
    /// Per band B1, B2: the folded power `A` (single-axis folds, entering
    /// the cross with a negative sign) summed over the band's bins, and its
    /// sums weighted by the source radius squared and to the fourth:
    /// `[sum A, sum A f^2, sum A f^4]`.
    #[serde(skip)]
    pub alias: [[f64; 3]; 2],
}

impl TilePowers {
    /// Signal over noise in band `b` (noise floored at a tiny positive).
    pub fn snr(&self, b: usize) -> f64 {
        self.cross[b] / (self.auto[b] - self.cross[b]).max(1e-30)
    }

    /// The folded power of fine ring `r` ([`TilePowers::noise`]).
    pub fn fine_alias(&self, r: usize) -> f64 {
        0.5 * (self.fine_auto[r] - self.fine[r] - self.noise * ring_bins()[r])
    }
}

/// The powers of one tile's two lattices (`TILE` x `TILE` each, above
/// black), the noise from the annulus ([`tile_powers_with`]).
pub fn tile_powers(a: &[f32], b: &[f32], clipped: bool) -> TilePowers {
    tile_powers_with(a, b, clipped, None)
}

/// A sample's noise variance (DN^2) on the green lattices at a level (DN
/// above black): the mean of G1's and G2's, fixed pattern included.
fn green_variance(model: &NoiseModel, level: f64) -> f64 {
    let s = level as f32;
    0.5 * f64::from(
        model.variance_with_fixed_pattern(CfaPlane::G1, s)
            + model.variance_with_fixed_pattern(CfaPlane::G2, s),
    )
}

/// [`tile_powers`] with the noise per bin from `model` (the camera's).
pub fn tile_powers_with(
    a: &[f32],
    b: &[f32],
    clipped: bool,
    model: Option<&NoiseModel>,
) -> TilePowers {
    let s = spectrum();
    let n = TILE;
    let ma = a.iter().map(|v| f64::from(*v)).sum::<f64>() / (n * n) as f64;
    let mb = b.iter().map(|v| f64::from(*v)).sum::<f64>() / (n * n) as f64;
    let m = 0.5 * (ma + mb);
    let load = |v: &[f32]| -> Vec<C64> {
        v.iter()
            .zip(&s.window)
            .map(|(x, w)| C64 {
                re: (f64::from(*x) - m) * w,
                im: 0.0,
            })
            .collect()
    };
    let (mut fa, mut fb) = (load(a), load(b));
    fft2_any(&mut fa, n, false);
    fft2_any(&mut fb, n, false);
    let mut out = TilePowers {
        fine: vec![0.0; FINE],
        fine_auto: vec![0.0; FINE],
        level: m,
        clipped,
        ..Default::default()
    };
    let mut noise = [0.0; 2];
    let mut alias = [[0.0; 3]; 2];
    for i in 0..n * n {
        let (band, fine) = (s.band[i], s.fine[i]);
        if band < 0 && fine < 0 && s.noise_bin[i] == 0 {
            continue;
        }
        let (pa, pb) = (fa[i], fb[i]);
        // Re(a conj(b) dephase).
        let re = pa.re * pb.re + pa.im * pb.im;
        let im = pa.im * pb.re - pa.re * pb.im;
        let c = re * s.dephase[i].re - im * s.dephase[i].im;
        let p = 0.5 * (pa.re * pa.re + pa.im * pa.im + pb.re * pb.re + pb.im * pb.im);
        if band >= 0 {
            let b = band as usize;
            out.cross[b] += c;
            out.auto[b] += p;
            if b < 2 {
                let (d, f2) = (p - c, s.alias_f2[i]);
                alias[b][0] += d;
                alias[b][1] += d * f2;
                alias[b][2] += d * f2 * f2;
            }
        }
        if fine >= 0 {
            out.fine[fine as usize] += c;
            out.fine_auto[fine as usize] += p;
        }
        if s.noise_bin[i] > 0 {
            noise[usize::from(s.noise_bin[i] - 1)] += p - c;
        }
    }
    let norm = s.window_sq * (n * n) as f64 * m.max(1e-3).powi(2);
    for v in out
        .cross
        .iter_mut()
        .chain(out.auto.iter_mut())
        .chain(out.fine.iter_mut())
        .chain(out.fine_auto.iter_mut())
    {
        *v /= norm;
    }
    let (low, mid) = (
        noise[0] / norm / s.noise_bins[0].max(1.0),
        noise[1] / norm / s.noise_bins[1].max(1.0),
    );
    out.noise_annulus = if mid > NOISE_RING_AGREE * low {
        low
    } else {
        mid
    };
    out.noise = match model {
        Some(model) => {
            out.noise_model = true;
            green_variance(model, m) / ((n * n) as f64 * m.max(1e-3).powi(2))
        }
        None => out.noise_annulus,
    };
    let noise = out.noise;
    out.alias = std::array::from_fn(|b| {
        std::array::from_fn(|j| 0.5 * (alias[b][j] / norm - noise * s.band_alias[b][j]))
    });
    out
}

/// Every tile of one frame: the grid of `cols` x `rows` tiles of 256
/// photosites from the active origin (the last partial row and column are
/// not tiled).
#[derive(Clone, Debug, Default)]
pub struct FramePowers {
    pub cols: usize,
    pub rows: usize,
    pub tiles: Vec<TilePowers>,
}

/// A frame's two green lattices, black removed, as two planes of
/// `w` x `h` lattice samples.
pub fn lattices(f: &strehl_raw::Frame) -> (Vec<f32>, Vec<f32>, usize, usize, f32) {
    let (w, h) = (f.active.width / 2, f.active.height / 2);
    let black = f.levels.black;
    let clip = CLIP_SHARE * (f.levels.white - black);
    let mut a = vec![0f32; w * h];
    let mut b = vec![0f32; w * h];
    a.par_chunks_mut(w)
        .zip(b.par_chunks_mut(w))
        .enumerate()
        .for_each(|(ly, (ra, rb))| {
            let r0 = &f.data[(f.active.y + 2 * ly) * f.stride + f.active.x..];
            let r1 = &f.data[(f.active.y + 2 * ly + 1) * f.stride + f.active.x..];
            for lx in 0..w {
                ra[lx] = f32::from(r0[2 * lx + 1]) - black;
                rb[lx] = f32::from(r1[2 * lx]) - black;
            }
        });
    (a, b, w, h, clip)
}

/// The planted control's block: a tile and this margin of photosites on
/// every side (384 = 3 x 128, an [`fft2_any`] length).
const PLANT_BLOCK: usize = 384;
const PLANT_MARGIN: usize = 64;

/// The planted control ([`frame_powers`] with a blur): tile `(tx, ty)`'s two
/// lattices after the frame's green is blurred by a Gaussian of `sigma`
/// photosites **at the scene's frequency**. The green sites form a
/// quincunx, whose spectrum repeats with a shift of (1/2, 1/2) cycles/px and
/// is alias-free in the diamond `|fx| + |fy| < 1/2`; the transfer
/// `exp(-2 pi^2 sigma^2 f^2)` is applied with `f` folded into that diamond,
/// so detail a lattice folds (up to 0.5 cycles/px on an axis, the nearer
/// single-axis source of every lattice bin) is blurred where it really sits.
/// Detail beyond the diamond is already folded in the green and is blurred
/// at its folded frequency. A blur of the lattices after they are split
/// (this unit's first plant) blurs every fold at its folded frequency and
/// cannot show aliasing (review of lane c3c2, finding 4).
fn planted_tile(f: &strehl_raw::Frame, tx: usize, ty: usize, sigma: f64) -> (Vec<f32>, Vec<f32>) {
    let nb = PLANT_BLOCK;
    let (w, h) = (f.active.width as isize, f.active.height as isize);
    let (x0, y0) = (
        (tx * 2 * TILE) as isize - PLANT_MARGIN as isize,
        (ty * 2 * TILE) as isize - PLANT_MARGIN as isize,
    );
    // A whole-sample reflection (`-i`, `2 (n - 1) - i`) keeps a site's
    // parity, so the reflected margin keeps the quincunx.
    let mirror = |i: isize, n: isize| -> usize {
        let mut i = i;
        while i < 0 || i >= n {
            i = if i < 0 { -i } else { 2 * (n - 1) - i };
        }
        i as usize
    };
    let black = f64::from(f.levels.black);
    // The green quincunx (RGGB from the active origin: x + y odd), zero at
    // red and blue.
    let mut z = vec![C64::default(); nb * nb];
    for j in 0..nb {
        let y = y0 + j as isize;
        for i in 0..nb {
            let x = x0 + i as isize;
            if (x + y).rem_euclid(2) == 1 {
                z[j * nb + i].re = f64::from(f.sample(mirror(x, w), mirror(y, h))) - black;
            }
        }
    }
    fft2_any(&mut z, nb, false);
    let k = 2.0 * std::f64::consts::PI.powi(2) * sigma * sigma;
    for y in 0..nb {
        for x in 0..nb {
            let (mut fy, mut fx) = (freq(y, nb), freq(x, nb));
            if fx.abs() + fy.abs() > 0.5 {
                fx -= 0.5 * fx.signum();
                fy -= 0.5 * fy.signum();
            }
            let g = (-k * (fx * fx + fy * fy)).exp();
            let v = &mut z[y * nb + x];
            v.re *= g;
            v.im *= g;
        }
    }
    fft2_any(&mut z, nb, true);
    let m = PLANT_MARGIN;
    let mut a = vec![0f32; TILE * TILE];
    let mut b = vec![0f32; TILE * TILE];
    for ly in 0..TILE {
        for lx in 0..TILE {
            // a at (x 1, y 0), b at (x 0, y 1) of each 2 x 2 cell.
            a[ly * TILE + lx] = z[(m + 2 * ly) * nb + m + 2 * lx + 1].re as f32;
            b[ly * TILE + lx] = z[(m + 2 * ly + 1) * nb + m + 2 * lx].re as f32;
        }
    }
    (a, b)
}

/// The camera profile's noise model for a frame, when the camera has one
/// (`strehl_core::profile::noise_model_for`; a fallback is not used).
pub fn profile_noise(f: &strehl_raw::Frame) -> Option<NoiseModel> {
    let m = strehl_core::profile::noise_model_for(
        &f.camera,
        f.iso,
        strehl_core::noise::Levels {
            black: f.levels.black,
            white: f.levels.white,
        },
    );
    m.is_trustworthy().then_some(m)
}

/// [`FramePowers`] of a frame; `plant_blur_px` > 0 blurs the frame's green
/// by a Gaussian of that sigma in photosites at the scene's frequency first
/// (the planted control, [`planted_tile`]); the clip mask stays the captured
/// frame's. The noise per bin is the camera profile's ([`profile_noise`]),
/// else the annulus's.
pub fn frame_powers(f: &strehl_raw::Frame, plant_blur_px: f64) -> FramePowers {
    frame_powers_with_noise(f, plant_blur_px, profile_noise(f).as_ref())
}

/// [`frame_powers`] with a given noise model (`None`: the annulus).
pub fn frame_powers_with_noise(
    f: &strehl_raw::Frame,
    plant_blur_px: f64,
    model: Option<&NoiseModel>,
) -> FramePowers {
    let (a, b, w, h, clip) = lattices(f);
    let (cols, rows) = (w / TILE, h / TILE);
    let n = TILE;
    let tiles = (0..cols * rows)
        .into_par_iter()
        .map(|t| {
            let (tx, ty) = (t % cols, t / cols);
            let mut ta = vec![0f32; n * n];
            let mut tb = vec![0f32; n * n];
            let mut clipped = false;
            for j in 0..n {
                let row = (ty * n + j) * w + tx * n;
                ta[j * n..(j + 1) * n].copy_from_slice(&a[row..row + n]);
                tb[j * n..(j + 1) * n].copy_from_slice(&b[row..row + n]);
                clipped |= a[row..row + n]
                    .iter()
                    .chain(&b[row..row + n])
                    .any(|v| *v >= clip);
            }
            if plant_blur_px > 0.0 {
                (ta, tb) = planted_tile(f, tx, ty, plant_blur_px);
            }
            tile_powers_with(&ta, &tb, clipped, model)
        })
        .collect();
    FramePowers { cols, rows, tiles }
}

// ------------------------------------------------------------------ the blur

/// The power one Gaussian blur of `s_px` photosites rms keeps at `f`
/// cycles per photosite: `exp(-4 pi^2 s^2 f^2)`.
pub fn power_kept(s_px: f64, f: f64) -> f64 {
    (-4.0 * std::f64::consts::PI.powi(2) * s_px * s_px * f * f).exp()
}

/// [`power_kept`] for a signed `s^2` (photosites^2): below zero, more power
/// at the long exposure than at the short.
pub fn power_kept_s2(s2: f64, f: f64) -> f64 {
    (-4.0 * std::f64::consts::PI.powi(2) * s2 * f * f).exp()
}

/// Fine ring `r`'s centre, cycles per photosite.
fn fine_centre(r: usize) -> f64 {
    FINE_LO + (r as f64 + 0.5) * FINE_WIDTH
}

/// The band a fine ring belongs to (by its centre).
fn fine_band(r: usize) -> Option<usize> {
    let f = fine_centre(r);
    BANDS.iter().position(|(lo, hi)| (*lo..*hi).contains(&f))
}

/// The power a blur of `s_px` keeps in band `b` of a scene whose signal per
/// fine ring is `spectrum` (non-negative rings only). No folds: the model
/// of a band-limited scene ([`alias_kept`] is the probe's).
pub fn band_kept(s_px: f64, b: usize, spectrum: &[f64]) -> f64 {
    let (mut num, mut den) = (0.0, 0.0);
    for (r, p) in spectrum.iter().enumerate() {
        if fine_band(r) == Some(b) && *p > 0.0 {
            num += p * power_kept(s_px, fine_centre(r));
            den += p;
        }
    }
    if den > 0.0 { num / den } else { f64::NAN }
}

/// The blur `s` (photosites rms, 0 to 3) whose predicted B1 and B2 ratios
/// fit `ratio` best under [`band_kept`] (no folds), each band weighted by
/// its error; 0 when the ratios show no loss.
pub fn fit_blur(ratio: [f64; 2], se: [f64; 2], spectrum: &[f64]) -> f64 {
    let mut best = (f64::INFINITY, 0.0);
    for i in 0..=3000 {
        let s = i as f64 * 0.001;
        let mut e = 0.0;
        for b in 0..2 {
            let p = band_kept(s, b, spectrum);
            if p.is_finite() && ratio[b].is_finite() {
                e += ((ratio[b] - p) / se[b].max(1e-3)).powi(2);
            }
        }
        if e < best.0 {
            best = (e, s);
        }
    }
    best.1
}

/// What the short exposure shows, for the blur model: per fine ring the
/// signal (cross) and the folded power, and per band B1, B2 the folded
/// power's sums `[A, A f^2, A f^4]` ([`TilePowers::alias`]).
#[derive(Clone, Debug, Default, Serialize)]
pub struct Spectra {
    pub cross: Vec<f64>,
    pub folded: Vec<f64>,
    pub alias: [[f64; 3]; 2],
}

impl Spectra {
    fn new() -> Self {
        Self {
            cross: vec![0.0; FINE],
            folded: vec![0.0; FINE],
            alias: [[0.0; 3]; 2],
        }
    }

    fn add(&mut self, t: &TilePowers, scale: f64) {
        for r in 0..FINE {
            self.cross[r] += scale * t.fine[r];
            self.folded[r] += scale * t.fine_alias(r);
        }
        for b in 0..2 {
            for j in 0..3 {
                self.alias[b][j] += scale * t.alias[b][j];
            }
        }
    }

    /// The share of band `b`'s cross that single-axis folds remove: `A / C`.
    pub fn folded_share(&self, b: usize) -> f64 {
        let (mut c, mut a) = (0.0, 0.0);
        for r in 0..FINE {
            if fine_band(r) == Some(b) {
                c += self.cross[r];
                a += self.folded[r];
            }
        }
        a / c
    }
}

/// The power kept in band `b`'s lattice cross under a blur of signed
/// `s2` (photosites^2) of a scene the short exposure shows as `sp`: per
/// ring the true signal (cross plus folded power) blurred at the ring's
/// frequency, less the folded power blurred at its source's, over the
/// short exposure's cross. The source radii's spread within the band is
/// carried as two points of the same mean and variance. With no folded
/// power it is [`band_kept`].
pub fn alias_kept(s2: f64, b: usize, sp: &Spectra) -> f64 {
    let k = 4.0 * std::f64::consts::PI.powi(2);
    let (mut num, mut den, mut fold) = (0.0, 0.0, 0.0);
    for r in 0..FINE {
        if fine_band(r) == Some(b) {
            let f = fine_centre(r);
            num += (-k * s2 * f * f).exp() * (sp.cross[r] + sp.folded[r]);
            den += sp.cross[r];
            fold += sp.folded[r];
        }
    }
    let [m0, m1, m2] = sp.alias[b];
    if fold > 0.0 && m0 > 0.0 {
        let mu = m1 / m0;
        let sd = (m2 / m0 - mu * mu).max(0.0).sqrt();
        let e = 0.5 * ((-k * s2 * (mu - sd)).exp() + (-k * s2 * (mu + sd)).exp());
        num -= fold * e;
    } else {
        // No measurable fold: the band-limited model.
        num = 0.0;
        for r in 0..FINE {
            if fine_band(r) == Some(b) {
                let f = fine_centre(r);
                num += (-k * s2 * f * f).exp() * sp.cross[r];
            }
        }
    }
    num / den
}

/// The signed `s` grid the fits search (`s2 = s |s|`, -0.15 to 9
/// photosites^2). Where folds are strong a band's cross can rise under a
/// blur (the folds lose faster than the signal), so the models are not
/// monotone far below zero; a long exposure much stiller than the short is
/// not a case the probe needs.
fn s_grid() -> impl Iterator<Item = f64> {
    (0..=339).map(|i| -0.38 + i as f64 * 0.01)
}

/// The signed `s2` (photosites^2, -0.15 to 9) whose [`alias_kept`] fits
/// `kept` in B1 and B2 best, each band weighted by `err`.
pub fn fit_s2(kept: [f64; 2], err: [f64; 2], sp: &Spectra) -> f64 {
    let cost = |s2: f64| -> f64 {
        (0..2)
            .map(|b| ((kept[b] - alias_kept(s2, b, sp)) / err[b].max(1e-4)).powi(2))
            .sum()
    };
    // Coarse grid in s (signed), then golden section around the best.
    let mut best = (f64::INFINITY, 0.0);
    for s in s_grid() {
        let c = cost(s * s.abs());
        if c < best.0 {
            best = (c, s);
        }
    }
    let (mut lo, mut hi) = (best.1 - 0.01, best.1 + 0.01);
    let g = 0.5 * (5f64.sqrt() - 1.0);
    for _ in 0..40 {
        let (a, b) = (hi - g * (hi - lo), lo + g * (hi - lo));
        if cost(a * a.abs()) < cost(b * b.abs()) {
            hi = b;
        } else {
            lo = a;
        }
    }
    let s = (0.5 * (lo + hi)).max(-0.38);
    s * s.abs()
}

/// The blur and the flat loss that fit B1 and B2 exactly: `kept_b =
/// exp(-flat) alias_kept(s2, b)`. Motion has `flat` near zero; a level
/// offset or a change of contrast is flat; a focus change sits between.
/// Of the solutions (folds can make more than one), the one whose `s2` is
/// nearest `near` (the one-blur fit's). Returns `(s2, flat)`; `flat` is NaN
/// when no `s2` in the grid ([`fit_s2`]'s) solves it.
pub fn fit_flat(kept: [f64; 2], sp: &Spectra, near: f64) -> (f64, f64) {
    let want = (kept[1] / kept[0]).ln();
    let g = |s2: f64| (alias_kept(s2, 1, sp) / alias_kept(s2, 0, sp)).ln() - want;
    let grid: Vec<f64> = s_grid().map(|s| s * s.abs()).collect();
    let vals: Vec<f64> = grid.iter().map(|&s2| g(s2)).collect();
    let mut best: Option<(f64, f64, f64)> = None;
    for k in 0..grid.len() - 1 {
        if vals[k].is_finite()
            && vals[k + 1].is_finite()
            && (vals[k] <= 0.0) != (vals[k + 1] <= 0.0)
        {
            let mid = 0.5 * (grid[k] + grid[k + 1]);
            if best.is_none_or(|b| (mid - near).abs() < (0.5 * (b.0 + b.1) - near).abs()) {
                best = Some((grid[k], grid[k + 1], vals[k]));
            }
        }
    }
    let Some((mut lo, mut hi, glo)) = best else {
        return (near, f64::NAN);
    };
    for _ in 0..50 {
        let mid = 0.5 * (lo + hi);
        if (g(mid) <= 0.0) == (glo <= 0.0) {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    let s2 = 0.5 * (lo + hi);
    (s2, alias_kept(s2, 0, sp).ln() - kept[0].ln())
}

// ------------------------------------------------------------------ the probe

/// One member pair's level regression over the tiles: `L_long = gain
/// L_short + intercept`, unclipped in both frames, short level at least
/// [`LEVEL_FIT_MIN`] DN, one pass trimming residuals past four robust
/// sigmas.
#[derive(Clone, Debug, Default, Serialize)]
pub struct LevelFit {
    pub tiles: usize,
    pub gain: f64,
    /// DN of the long frame.
    pub intercept: f64,
    /// The intercept in the short frame's DN (`intercept / gain`): what is
    /// added to the short tiles' levels; and its standard error.
    pub offset_dn: f64,
    pub offset_se: f64,
    /// The short levels it spans (DN).
    pub level_lo: f64,
    pub level_hi: f64,
    /// At least [`LEVEL_FIT_TILES`] tiles over a factor of
    /// [`LEVEL_FIT_SPAN`] in level: the offset is applied. Otherwise the
    /// probe normalises by each tile's own levels (offset not removed).
    pub used: bool,
}

/// [`LevelFit`] of one member pair.
pub fn level_fit(long: &FramePowers, short: &FramePowers) -> LevelFit {
    let pts: Vec<(f64, f64)> = long
        .tiles
        .iter()
        .zip(&short.tiles)
        .filter(|(l, s)| !l.clipped && !s.clipped && s.level >= LEVEL_FIT_MIN)
        .map(|(l, s)| (s.level, l.level))
        .collect();
    let ols = |p: &[(f64, f64)]| -> Option<(f64, f64, f64, f64)> {
        let n = p.len() as f64;
        if p.len() < 3 {
            return None;
        }
        let (mx, my) = (
            p.iter().map(|v| v.0).sum::<f64>() / n,
            p.iter().map(|v| v.1).sum::<f64>() / n,
        );
        let sxx: f64 = p.iter().map(|v| (v.0 - mx).powi(2)).sum();
        if sxx <= 0.0 {
            return None;
        }
        let g = p.iter().map(|v| (v.0 - mx) * (v.1 - my)).sum::<f64>() / sxx;
        let c = my - g * mx;
        let rss: f64 = p.iter().map(|v| (v.1 - g * v.0 - c).powi(2)).sum();
        let s2 = rss / (n - 2.0);
        let c_se = (s2 * (1.0 / n + mx * mx / sxx)).sqrt();
        Some((g, c, c_se, s2.sqrt()))
    };
    let Some((g, c, _, _)) = ols(&pts) else {
        return LevelFit::default();
    };
    let mut res: Vec<f64> = pts.iter().map(|v| (v.1 - g * v.0 - c).abs()).collect();
    res.sort_by(f64::total_cmp);
    let mad = 1.4826 * res[res.len() / 2];
    let kept: Vec<(f64, f64)> = pts
        .iter()
        .copied()
        .filter(|v| (v.1 - g * v.0 - c).abs() <= 4.0 * mad.max(1e-9))
        .collect();
    let Some((g, c, c_se, _)) = ols(&kept) else {
        return LevelFit::default();
    };
    let lo = kept.iter().map(|v| v.0).fold(f64::INFINITY, f64::min);
    let hi = kept.iter().map(|v| v.0).fold(0.0, f64::max);
    LevelFit {
        tiles: kept.len(),
        gain: g,
        intercept: c,
        offset_dn: c / g,
        offset_se: c_se / g.abs(),
        level_lo: lo,
        level_hi: hi,
        used: kept.len() >= LEVEL_FIT_TILES && hi >= LEVEL_FIT_SPAN * lo && g > 0.0,
    }
}

/// The stillness probe's result (C3 spec 2 to 5).
#[derive(Clone, Debug, Default, Serialize)]
pub struct Probe {
    /// Tiles used: no clip in any frame, the short frames' level at least
    /// [`PROBE_LEVEL_MIN`], B1 signal over noise above [`SNR_MIN`] in every
    /// short frame.
    pub tiles: usize,
    pub tiles_total: usize,
    /// Members compared (pairs long k against short k).
    pub members: usize,
    /// Per member: B1, B2 kept (long over short, summed over the tiles).
    pub per_member: Vec<[f64; 2]>,
    /// Pooled over members and tiles: `M_s(T)^2` in B1 and B2 (the lattice
    /// cross, offset removed), and the bootstrap error over tiles alone.
    pub kept: [f64; 2],
    pub kept_se: [f64; 2],
    /// The one blur that fits both bands, photosites rms (zero when the
    /// long exposure kept more), and its error over the tile bootstrap
    /// alone (sd of the bootstrap's blurs), like [`Probe::kept_se`]: not the
    /// probe's error. The probe's error is [`Probe::blur_px_err`].
    pub blur_px: f64,
    pub blur_px_se: f64,
    /// One probe's error of `blur_px` (photosites): a quarter of its
    /// two-sigma interval [`Probe::blur_px_lo`] to [`Probe::blur_px_hi`],
    /// from [`Probe::blur_s2_err`] (tiles, members and the floor), like
    /// [`Probe::kept_err`]. Read this, not `blur_px_se`, as the sigma.
    pub blur_px_err: f64,
    /// What that blur keeps of B3 (0.30-0.50 cycles/px, flat spectrum) and
    /// at 0.25, 0.35 and 0.45 cycles/px: the predicted loss in the finest
    /// band with signal, wherever R1 puts it.
    pub kept_b3_flat: f64,
    pub kept_at: Vec<[f64; 2]>,
    /// The short frames' B1 / B2 signal over noise, median over tiles (how
    /// well the probe could see).
    pub short_snr: [f64; 2],
    /// The error of `kept` as one probe's prediction of the stand: tile
    /// bootstrap, members' scatter over root count and [`FLOOR_KEPT`], in
    /// quadrature.
    pub kept_err: [f64; 2],
    /// The members' scatter part of it (sd over root count; zero with one
    /// member).
    pub kept_members_se: [f64; 2],
    /// `kept` without the level regression (each tile normalised by its own
    /// levels): what the unit read before the rework.
    pub kept_uncorrected: [f64; 2],
    /// Per member pair: the level regression.
    pub levels: Vec<LevelFit>,
    /// The blur as signed `s^2` (photosites^2) with folds modelled
    /// ([`alias_kept`]), and its error (as `kept_err`); `blur_px` is its
    /// root when positive. The two-sigma bounds of the blur in photosites.
    pub blur_s2: f64,
    pub blur_s2_err: f64,
    pub blur_px_lo: f64,
    pub blur_px_hi: f64,
    /// The blur the band-limited model (no folds) would read from the same
    /// ratios: the aliasing's pull.
    pub blur_px_no_folds: f64,
    /// The short frames' folded share per band (single-axis folds over the
    /// cross).
    pub folded_share: [f64; 2],
    /// The noise under the folds came from the camera profile's model in
    /// every short tile used (otherwise from the frames' annulus, which
    /// holds folds too on a sharp lens: see [`ALIAS_RESIDUAL`]).
    pub noise_model: bool,
    /// The two-parameter fit: blur and flat loss (`exp(-flat)` kept in
    /// every band), with the flat loss's error.
    pub flat_s2: f64,
    pub flat: f64,
    pub flat_err: f64,
    /// Residuals of the one-blur fit per band in units of `kept_err`.
    pub misfit: [f64; 2],
    /// The tiles' agreement: the spread of their B2 ratios about `kept[1]`
    /// (weighted by signal), and that over the members' noise in a tile
    /// (median over tiles; NaN with one member).
    pub tile_spread: f64,
    pub tile_spread_ratio: f64,
    /// The bands do not fit motion: a flat loss of more than
    /// [`FLAT_SIGMAS`] errors and [`FLAT_MIN`]. The blur is then not a
    /// measurement of motion.
    pub inconclusive: bool,
    /// Why, in plain words (empty when conclusive).
    pub reasons: Vec<String>,
    /// Per member: its own `s^2` and flat loss (each member is a probe).
    pub per_member_s2: Vec<f64>,
    pub per_member_flat: Vec<f64>,
}

/// The tiles a probe compares: no clip in any frame, the short frames' level
/// at least `level_min`, B1 signal over noise above [`SNR_MIN`] in every
/// short frame.
pub fn probe_tiles(long: &[FramePowers], short: &[FramePowers], level_min: f64) -> Vec<usize> {
    let n = short.first().map_or(0, |f| f.tiles.len());
    (0..n)
        .filter(|&t| {
            long.iter().chain(short).all(|f| !f.tiles[t].clipped)
                && short
                    .iter()
                    .all(|f| f.tiles[t].level >= level_min && f.tiles[t].snr(0) > SNR_MIN)
        })
        .collect()
}

/// Per member, per tile: the long and the short tile's B1, B2 signal in
/// contrast units with the short level corrected by the member pair's
/// offset, and the short tile's scale (its contrast at the corrected
/// level over its own).
struct Prepared {
    num: Vec<Vec<[f64; 2]>>,
    den: Vec<Vec<[f64; 2]>>,
    scale: Vec<Vec<f64>>,
}

fn prepare(
    long: &[FramePowers],
    short: &[FramePowers],
    fits: &[LevelFit],
    correct: bool,
) -> Prepared {
    let n = short[0].tiles.len();
    let mut p = Prepared {
        num: Vec::new(),
        den: Vec::new(),
        scale: Vec::new(),
    };
    for ((l, s), fit) in long.iter().zip(short).zip(fits) {
        let o = if correct && fit.used {
            fit.offset_dn
        } else {
            0.0
        };
        let mut num = Vec::with_capacity(n);
        let mut den = Vec::with_capacity(n);
        let mut scale = Vec::with_capacity(n);
        for t in 0..n {
            let (tl, ts) = (&l.tiles[t], &s.tiles[t]);
            let lev = ts.level.max(1e-3);
            let k = (lev / (lev + o).max(1.0)).powi(2);
            num.push([tl.cross[0], tl.cross[1]]);
            den.push([k * ts.cross[0], k * ts.cross[1]]);
            scale.push(k);
        }
        p.num.push(num);
        p.den.push(den);
        p.scale.push(scale);
    }
    p
}

/// Long over short, pooled over `members` and `tiles` (a multiset).
fn pooled_kept(p: &Prepared, members: &[usize], tiles: &[usize]) -> [f64; 2] {
    let (mut num, mut den) = ([0.0; 2], [0.0; 2]);
    for &k in members {
        for &t in tiles {
            for b in 0..2 {
                num[b] += p.num[k][t][b];
                den[b] += p.den[k][t][b];
            }
        }
    }
    [num[0] / den[0], num[1] / den[1]]
}

/// The short frames' [`Spectra`] over `members` and `tiles`.
fn pooled_spectra(
    short: &[FramePowers],
    p: &Prepared,
    members: &[usize],
    tiles: &[usize],
) -> Spectra {
    let mut sp = Spectra::new();
    for &k in members {
        for &t in tiles {
            sp.add(&short[k].tiles[t], p.scale[k][t]);
        }
    }
    sp
}

fn sd(v: &[f64]) -> f64 {
    if v.len() < 2 {
        return 0.0;
    }
    let m = v.iter().sum::<f64>() / v.len() as f64;
    (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / (v.len() as f64 - 1.0)).sqrt()
}

/// The error floors a probe adds ([`FLOOR_KEPT`], [`FLOOR_S2`],
/// [`FLOOR_FLAT`]).
#[derive(Clone, Copy, Debug, Serialize)]
pub struct Floors {
    pub kept: [f64; 2],
    pub s2: f64,
    pub flat: f64,
}

impl Default for Floors {
    fn default() -> Self {
        Self {
            kept: FLOOR_KEPT,
            s2: FLOOR_S2,
            flat: FLOOR_FLAT,
        }
    }
}

/// The probe of `long` against `short` (member k against member k; one
/// member each is enough).
pub fn probe(long: &[FramePowers], short: &[FramePowers], level_min: f64) -> Result<Probe> {
    probe_with_floors(long, short, level_min, Floors::default())
}

/// [`probe`] with other error floors (zero floors give the tiles' and the
/// members' parts alone: how the floors were fitted).
pub fn probe_with_floors(
    long: &[FramePowers],
    short: &[FramePowers],
    level_min: f64,
    floors: Floors,
) -> Result<Probe> {
    ensure!(
        !long.is_empty() && long.len() == short.len(),
        "the probe needs as many long frames as short ones (got {} and {})",
        long.len(),
        short.len()
    );
    let tiles = probe_tiles(long, short, level_min);
    ensure!(
        tiles.len() >= 4,
        "only {} tiles show detail clearly in the short frames: the probe needs a lit, textured subject in focus",
        tiles.len()
    );
    let m = long.len();
    let all: Vec<usize> = (0..m).collect();
    let levels: Vec<LevelFit> = long
        .iter()
        .zip(short)
        .map(|(l, s)| level_fit(l, s))
        .collect();
    let prep = prepare(long, short, &levels, true);
    let kept = pooled_kept(&prep, &all, &tiles);
    let kept_uncorrected = pooled_kept(&prepare(long, short, &levels, false), &all, &tiles);
    let spec = pooled_spectra(short, &prep, &all, &tiles);
    let per_member: Vec<[f64; 2]> = (0..m).map(|k| pooled_kept(&prep, &[k], &tiles)).collect();
    // Bootstrap over tiles (fixed seed: the result is reproducible).
    let mut rng = 0x2545_f491_4f6c_dd1du64;
    let mut next = |n: usize| {
        rng ^= rng << 13;
        rng ^= rng >> 7;
        rng ^= rng << 17;
        (rng % n as u64) as usize
    };
    const BOOTS: usize = 200;
    let boots: Vec<([f64; 2], Spectra)> = (0..BOOTS)
        .map(|_| {
            let pick: Vec<usize> = (0..tiles.len()).map(|_| tiles[next(tiles.len())]).collect();
            (
                pooled_kept(&prep, &all, &pick),
                pooled_spectra(short, &prep, &all, &pick),
            )
        })
        .collect();
    let kept_se = [0, 1].map(|b| sd(&boots.iter().map(|x| x.0[b]).collect::<Vec<_>>()));
    let root_m = (m as f64).sqrt();
    let kept_members_se =
        [0, 1].map(|b| sd(&per_member.iter().map(|x| x[b]).collect::<Vec<_>>()) / root_m);
    let kept_err = [0, 1]
        .map(|b| (kept_se[b].powi(2) + kept_members_se[b].powi(2) + floors.kept[b].powi(2)).sqrt());
    // The blur, its tile bootstrap and its members' scatter.
    let blur_s2 = fit_s2(kept, kept_err, &spec);
    let s2_boot: Vec<f64> = boots
        .iter()
        .map(|(k, sp)| fit_s2(*k, kept_err, sp))
        .collect();
    let s2_members: Vec<f64> = per_member
        .iter()
        .map(|k| fit_s2(*k, kept_err, &spec))
        .collect();
    let blur_s2_err =
        (sd(&s2_boot).powi(2) + (sd(&s2_members) / root_m).powi(2) + floors.s2.powi(2)).sqrt();
    let blur_px = blur_s2.max(0.0).sqrt();
    let blur_px_lo = (blur_s2 - 2.0 * blur_s2_err).max(0.0).sqrt();
    let blur_px_hi = (blur_s2 + 2.0 * blur_s2_err).max(0.0).sqrt();
    // The band-limited model's reading of the same ratios.
    let blur_px_no_folds = {
        let mut flat = spec.clone();
        flat.folded.iter_mut().for_each(|v| *v = 0.0);
        flat.alias = [[0.0; 3]; 2];
        fit_s2(kept, kept_err, &flat).max(0.0).sqrt()
    };
    // The flat loss.
    let (flat_s2, flat) = fit_flat(kept, &spec, blur_s2);
    let finite = |v: Vec<f64>| -> Vec<f64> { v.into_iter().filter(|x| x.is_finite()).collect() };
    let flat_boot = finite(
        boots
            .iter()
            .map(|(k, sp)| fit_flat(*k, sp, blur_s2).1)
            .collect(),
    );
    let flat_members = finite(
        per_member
            .iter()
            .map(|k| fit_flat(*k, &spec, blur_s2).1)
            .collect(),
    );
    let flat_err = if flat.is_finite() {
        (sd(&flat_boot).powi(2) + (sd(&flat_members) / root_m).powi(2) + floors.flat.powi(2)).sqrt()
    } else {
        f64::NAN
    };
    let misfit = [0, 1].map(|b| (kept[b] - alias_kept(blur_s2, b, &spec)) / kept_err[b]);
    // The tiles' agreement in B2.
    let (mut wsum, mut spread) = (0.0, 0.0);
    let mut member_se = Vec::with_capacity(tiles.len());
    for &t in &tiles {
        let (n, d): (f64, f64) = (0..m).fold((0.0, 0.0), |(a, b), k| {
            (a + prep.num[k][t][1], b + prep.den[k][t][1])
        });
        wsum += d;
        spread += d * (n / d - kept[1]).powi(2);
        let rk: Vec<f64> = (0..m)
            .map(|k| prep.num[k][t][1] / prep.den[k][t][1])
            .collect();
        member_se.push(sd(&rk) / root_m);
    }
    let tile_spread = (spread / wsum).sqrt();
    member_se.sort_by(f64::total_cmp);
    let tile_spread_ratio = if m >= 2 {
        tile_spread / member_se[member_se.len() / 2].max(1e-9)
    } else {
        f64::NAN
    };
    let mut reasons = Vec::new();
    let disagree = tile_spread > TILE_SPREAD_ONE + (1.0 - kept[1]).abs()
        && (m < 2 || tile_spread_ratio > TILE_SPREAD_MAX);
    if disagree {
        reasons.push(format!(
            "the tiles disagree (their B2 ratios spread {tile_spread:.3}{}): part of the subject lost detail while part kept or gained it, a focus change or a subject that moved, not the stand",
            if m >= 2 {
                format!(", {tile_spread_ratio:.0} times the members' noise")
            } else {
                String::new()
            }
        ));
    }
    if !flat.is_finite() && kept[1] > 1.0 + FLAT_SIGMAS * kept_err[1] {
        // The fits' grid stops at a long exposure a little stiller than
        // the short; far beyond it the short group itself was blurred
        // (MEASURED by the review: C-hold probe 7's groups, B2 1.23-1.32).
        reasons.push(format!(
            "the long exposure kept far more than the short (B2 {:.3} +- {:.3}): the short group was blurred, so it is no reference",
            kept[1], kept_err[1]
        ));
    } else if !flat.is_finite() {
        reasons.push(
            "the two bands cannot be read as one blur and a flat loss (strong folds): the bands' shape was not tested".into(),
        );
    } else if flat.abs() > FLAT_SIGMAS * flat_err && flat.abs() > FLAT_MIN {
        reasons.push(format!(
            "the bands lost alike, not as motion loses (a flat {} of {:.1} % +- {:.1} %): a level or contrast change between the exposures, or a focus change",
            if flat > 0.0 { "loss" } else { "gain" },
            100.0 * flat.abs(),
            100.0 * flat_err
        ));
    }
    // B3 (0.30-0.50 cycles/px) with a flat spectrum: area-weighted rings.
    let (mut num, mut den) = (0.0, 0.0);
    for r in 0..FINE {
        if fine_band(r) == Some(2) {
            let f = fine_centre(r);
            num += f * power_kept(blur_px, f);
            den += f;
        }
    }
    let median = |mut v: Vec<f64>| {
        v.sort_by(f64::total_cmp);
        v.get(v.len() / 2).copied().unwrap_or(f64::NAN)
    };
    let short_snr = [0, 1].map(|b| {
        median(
            tiles
                .iter()
                .flat_map(|&t| short.iter().map(move |f| f.tiles[t].snr(b)))
                .collect(),
        )
    });
    Ok(Probe {
        tiles: tiles.len(),
        tiles_total: short[0].tiles.len(),
        members: m,
        per_member,
        kept,
        kept_se,
        blur_px,
        blur_px_se: sd(&s2_boot
            .iter()
            .map(|s2| s2.max(0.0).sqrt())
            .collect::<Vec<_>>()),
        blur_px_err: 0.25 * (blur_px_hi - blur_px_lo),
        kept_b3_flat: num / den,
        kept_at: [0.25, 0.35, 0.45]
            .iter()
            .map(|&f| [f, power_kept(blur_px, f)])
            .collect(),
        short_snr,
        kept_err,
        kept_members_se,
        kept_uncorrected,
        levels,
        blur_s2,
        blur_s2_err,
        blur_px_lo,
        blur_px_hi,
        blur_px_no_folds,
        folded_share: [spec.folded_share(0), spec.folded_share(1)],
        noise_model: tiles
            .iter()
            .all(|&t| short.iter().all(|f| f.tiles[t].noise_model)),
        flat_s2,
        flat,
        flat_err,
        misfit,
        tile_spread,
        tile_spread_ratio,
        inconclusive: !reasons.is_empty(),
        reasons,
        per_member_s2: s2_members,
        per_member_flat: flat_members,
    })
}

// ------------------------------------------------------------------ member offsets

/// Window edge (photosites), the step windows are placed on, how many are
/// used, and the margin kept from the active area's edges.
pub const WINDOW: usize = 512;
const WINDOW_STEP: usize = 256;
pub const WINDOWS: usize = 10;
const WINDOW_MARGIN: usize = 128;
/// A window's mean level at least this many DN a site.
pub const WINDOW_LEVEL_MIN: f64 = 40.0;
/// The registration's search radius (photosites) and position step.
const SEARCH: isize = 3;
const STEP: usize = 2;
/// A window's fit is used when its structure (the attenuation factor) is at
/// least this.
const STRUCTURE_MIN: f64 = 0.5;

/// One member's landing against member 1 (active photosites, x then y).
#[derive(Clone, Debug, Default, Serialize)]
pub struct MemberPlacement {
    /// Member index (1-based; member 1 is the reference at zero).
    pub member: usize,
    /// The measured offset: member k's photosite `p + offset` sees what
    /// member 1's photosite `p` sees (the engine's convention). Median over
    /// the windows.
    pub offset: [f64; 2],
    /// The whole-photosite place nearest it.
    pub place: [i64; 2],
    /// `offset - place`.
    pub displacement: [f64; 2],
    /// Spread of the windows' offsets: with the engine's measurement
    /// ([`group_placement`]) its robust standard deviation over the windows;
    /// with [`group_placement_in`] the plain one.
    pub spread: [f64; 2],
    pub windows: usize,
    /// The stated uncertainty (one standard deviation) of `offset`,
    /// photosites `[x, y]`, from the engine's measurement
    /// (`pixel_shift_windows::MemberPosition::sigma`); `NaN` (JSON null)
    /// from [`group_placement_in`] and for member 1.
    pub sigma: [f64; 2],
    /// Whether the engine's measurement accepted this member's position for
    /// the exact assembly, and why not. The offset is reported either way
    /// (a member that moved between windows is what a stillness reading is
    /// for); only a member with no position is unmeasured.
    pub accepted: bool,
    pub reason: Option<String>,
}

/// Where the four shots of one group landed.
#[derive(Clone, Debug, Default, Serialize)]
pub struct GroupPlacement {
    pub members: Vec<MemberPlacement>,
    /// The windows used ([x, y] of their top-left, active photosites).
    pub windows: Vec<[usize; 2]>,
    /// No member measured (no window qualified).
    pub unmeasured: bool,
    /// The members' nearest whole-photosite places cover the four CFA
    /// parities (each site then has red, blue and two greens).
    pub parities_covered: bool,
    /// Pairs of members (1-based) whose nearest places share a parity: one
    /// of them is more than half a photosite from its place, or slipped a
    /// whole photosite. The places reported are then the covering ones
    /// nearest the measurement (C3 spec 4).
    pub shared_parity: Vec<[usize; 2]>,
    /// Members (1-based) more than a quarter, and more than half, a
    /// photosite from their places on either axis (C1 spec 6's shares).
    pub past_quarter: Vec<usize>,
    pub past_half: Vec<usize>,
    /// Rms of the displacements about the group's mean (x, y), member 1 at
    /// zero: the record's "drift between a group's members".
    pub drift_rms: [f64; 2],
    /// The largest displacement of a member from its place (photosites,
    /// either axis), member 1 at zero.
    pub worst: f64,
}

fn view(f: &strehl_raw::Frame) -> MemberView<'_> {
    MemberView {
        data: &f.data,
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    }
}

/// Member 1's windows for [`group_placement`]: the [`WINDOWS`] windows of
/// [`WINDOW`] photosites with the largest high-pass energy over the mean
/// level (on the 2 x 2 binned frame), none with a clipped sample in any
/// member, none with a quarter under [`WINDOW_LEVEL_MIN`] DN a site (the
/// root's `memberstack.py` floored the whole window's mean; a window mostly
/// on dark ground with a corner of subject passed that and ranked high), no
/// two overlapping by more than half. Active coordinates of their top-left
/// corners.
pub fn placement_windows(members: &[&strehl_raw::Frame]) -> Vec<[usize; 2]> {
    let f = members[0];
    let (bw, bh) = (f.active.width / 2, f.active.height / 2);
    let at = |fr: &strehl_raw::Frame, x: usize, y: usize| -> f32 {
        f32::from(fr.data[(fr.active.y + y) * fr.stride + fr.active.x + x]) - fr.levels.black
    };
    // Binned sums and a clip mask over every member.
    let mut bin = vec![0f32; bw * bh];
    let mut clip = vec![false; bw * bh];
    bin.par_chunks_mut(bw)
        .zip(clip.par_chunks_mut(bw))
        .enumerate()
        .for_each(|(y, (row, crow))| {
            for x in 0..bw {
                row[x] = at(f, 2 * x, 2 * y)
                    + at(f, 2 * x + 1, 2 * y)
                    + at(f, 2 * x, 2 * y + 1)
                    + at(f, 2 * x + 1, 2 * y + 1);
                crow[x] = members.iter().any(|m| {
                    let c = CLIP_SHARE * (m.levels.white - m.levels.black);
                    (0..2).any(|dy| (0..2).any(|dx| at(m, 2 * x + dx, 2 * y + dy) >= c))
                });
            }
        });
    // High-pass energy: the cell minus the mean of the cells two away.
    let hp = |x: usize, y: usize| -> f64 {
        let c = f64::from(bin[y * bw + x]);
        let n = f64::from(bin[(y - 2) * bw + x])
            + f64::from(bin[(y + 2) * bw + x])
            + f64::from(bin[y * bw + x - 2])
            + f64::from(bin[y * bw + x + 2]);
        let d = c - n / 4.0;
        d * d
    };
    let (size, step, margin) = (WINDOW / 2, WINDOW_STEP / 2, WINDOW_MARGIN / 2);
    let mut cands: Vec<(f64, usize, usize)> = Vec::new();
    let mut y = margin;
    while y + size + margin <= bh {
        let mut x = margin;
        while x + size + margin <= bw {
            let clipped =
                (y..y + size).any(|yy| clip[yy * bw + x..yy * bw + x + size].iter().any(|c| *c));
            if !clipped {
                let (mut quarter, mut e) = ([0.0f64; 4], 0.0f64);
                let half = size / 2;
                for yy in y..y + size {
                    for xx in x..x + size {
                        quarter[usize::from(yy >= y + half) * 2 + usize::from(xx >= x + half)] +=
                            f64::from(bin[yy * bw + xx]);
                        e += hp(xx, yy);
                    }
                }
                let cells = (size * size) as f64;
                let mean = quarter.iter().sum::<f64>() / cells;
                // Every quarter lit: variance over mean favours a window that
                // is mostly dark ground with a little subject in a corner.
                let lit = quarter
                    .iter()
                    .all(|q| q / (cells / 4.0) >= 4.0 * WINDOW_LEVEL_MIN);
                if lit {
                    cands.push((e / cells / mean, x, y));
                }
            }
            x += step;
        }
        y += step;
    }
    cands.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut chosen: Vec<(usize, usize)> = Vec::new();
    for (_, x, y) in cands {
        if chosen
            .iter()
            .all(|(cx, cy)| x.abs_diff(*cx) >= size / 2 || y.abs_diff(*cy) >= size / 2)
        {
            chosen.push((x, y));
        }
        if chosen.len() == WINDOWS {
            break;
        }
    }
    chosen.into_iter().map(|(x, y)| [2 * x, 2 * y]).collect()
}

/// Where the shots of a group landed against member 1 ([`group_placement`]),
/// on the given windows (active top-left corners, [`WINDOW`] photosites).
pub fn group_placement_in(
    members: &[&strehl_raw::Frame],
    windows: &[[usize; 2]],
) -> GroupPlacement {
    let views: Vec<MemberView<'_>> = members.iter().map(|f| view(f)).collect();
    // Per window, per member k > 1: the fit's offset + residual.
    let fits: Vec<Vec<Option<[f64; 2]>>> = windows
        .par_iter()
        .map(|w| {
            let roi = [
                w[0] as isize,
                w[1] as isize,
                WINDOW as isize,
                WINDOW as isize,
            ];
            let reference = pixel_shift::Reference::new_in(&views[0], SEARCH, roi);
            views[1..]
                .iter()
                .map(|m| {
                    let fit = reference.register(m, STEP);
                    (fit.structure >= STRUCTURE_MIN && fit.residual.iter().all(|r| r.is_finite()))
                        .then(|| {
                            [
                                fit.offset.0 as f64 + fit.residual[0],
                                fit.offset.1 as f64 + fit.residual[1],
                            ]
                        })
                })
                .collect()
        })
        .collect();
    let median = |mut v: Vec<f64>| -> f64 {
        v.sort_by(f64::total_cmp);
        let n = v.len();
        if n == 0 {
            f64::NAN
        } else if n % 2 == 1 {
            v[n / 2]
        } else {
            0.5 * (v[n / 2 - 1] + v[n / 2])
        }
    };
    let mut out = GroupPlacement {
        windows: windows.to_vec(),
        ..Default::default()
    };
    out.members.push(MemberPlacement {
        member: 1,
        windows: windows.len(),
        sigma: [f64::NAN; 2],
        accepted: true,
        ..Default::default()
    });
    for k in 1..members.len() {
        let got: Vec<[f64; 2]> = fits.iter().filter_map(|w| w[k - 1]).collect();
        if got.is_empty() {
            out.unmeasured = true;
            out.members.push(MemberPlacement {
                member: k + 1,
                offset: [f64::NAN; 2],
                displacement: [f64::NAN; 2],
                spread: [f64::NAN; 2],
                ..Default::default()
            });
            continue;
        }
        let offset = [0, 1].map(|a| median(got.iter().map(|g| g[a]).collect()));
        let spread = [0, 1].map(|a| {
            let m = got.iter().map(|g| g[a]).sum::<f64>() / got.len() as f64;
            (got.iter().map(|g| (g[a] - m).powi(2)).sum::<f64>() / got.len() as f64).sqrt()
        });
        let place = offset.map(|v| v.round() as i64);
        out.members.push(MemberPlacement {
            member: k + 1,
            offset,
            place,
            displacement: [offset[0] - place[0] as f64, offset[1] - place[1] as f64],
            spread,
            windows: got.len(),
            sigma: [f64::NAN; 2],
            accepted: true,
            reason: None,
        });
    }
    finish_placement(&mut out, members.len());
    out
}

/// The parities, slips and drift of a group whose members' offsets are in
/// `out` (`n` members): what [`group_placement`] and
/// [`group_placement_in`] report beside the offsets.
fn finish_placement(out: &mut GroupPlacement, n_members: usize) {
    let members_len = n_members;
    if !out.unmeasured {
        let places: Vec<(isize, isize)> = out
            .members
            .iter()
            .map(|m| (m.place[0] as isize, m.place[1] as isize))
            .collect();
        out.parities_covered = members_len == 4 && pixel_shift::covers_all_parities(&places);
        for i in 0..places.len() {
            for j in i + 1..places.len() {
                let pi = (places[i].0.rem_euclid(2), places[i].1.rem_euclid(2));
                let pj = (places[j].0.rem_euclid(2), places[j].1.rem_euclid(2));
                if pi == pj {
                    out.shared_parity.push([i + 1, j + 1]);
                }
            }
        }
        // Four shots whose nearest places do not cover the parities: the
        // places that do, nearest the measured offsets (each member within
        // one photosite of its rounding). A member then more than half a
        // photosite from its place is reported as past half, and one a whole
        // photosite off (a slip onto another's place) reads about 1.
        if members_len == 4
            && !out.parities_covered
            && let Some(best) = covering_places(&out.members)
        {
            for (m, p) in out.members.iter_mut().zip(best) {
                m.place = p;
                m.displacement = [m.offset[0] - p[0] as f64, m.offset[1] - p[1] as f64];
            }
        }
        out.past_quarter = out
            .members
            .iter()
            .filter(|m| m.displacement.iter().any(|d| d.abs() > 0.25))
            .map(|m| m.member)
            .collect();
        out.past_half = out
            .members
            .iter()
            .filter(|m| m.displacement.iter().any(|d| d.abs() > 0.5))
            .map(|m| m.member)
            .collect();
        let n = out.members.len() as f64;
        out.drift_rms = [0, 1].map(|a| {
            let mean = out.members.iter().map(|m| m.displacement[a]).sum::<f64>() / n;
            (out.members
                .iter()
                .map(|m| (m.displacement[a] - mean).powi(2))
                .sum::<f64>()
                / n)
                .sqrt()
        });
        out.worst = out
            .members
            .iter()
            .flat_map(|m| m.displacement)
            .fold(0.0, |a: f64, v| a.max(v.abs()));
    }
}

/// The whole-photosite places (member 1 at zero, each other member within
/// one photosite of its measured offset's rounding) that cover the four
/// parities with the least summed squared displacement; `None` when none
/// does.
fn covering_places(members: &[MemberPlacement]) -> Option<Vec<[i64; 2]>> {
    let candidates: Vec<Vec<[i64; 2]>> = members
        .iter()
        .enumerate()
        .map(|(k, m)| {
            if k == 0 {
                return vec![[0, 0]];
            }
            let mut c = Vec::new();
            for dy in -1..=1 {
                for dx in -1..=1 {
                    c.push([m.place[0] + dx, m.place[1] + dy]);
                }
            }
            c
        })
        .collect();
    let mut best: Option<(f64, Vec<[i64; 2]>)> = None;
    let mut pick = vec![[0i64; 2]; members.len()];
    fn walk(
        k: usize,
        members: &[MemberPlacement],
        candidates: &[Vec<[i64; 2]>],
        pick: &mut Vec<[i64; 2]>,
        best: &mut Option<(f64, Vec<[i64; 2]>)>,
    ) {
        if k == members.len() {
            let places: Vec<(isize, isize)> = pick
                .iter()
                .map(|p| (p[0] as isize, p[1] as isize))
                .collect();
            if pixel_shift::covers_all_parities(&places) {
                let cost: f64 = members
                    .iter()
                    .zip(pick.iter())
                    .map(|(m, p)| {
                        (m.offset[0] - p[0] as f64).powi(2) + (m.offset[1] - p[1] as f64).powi(2)
                    })
                    .sum();
                if best.as_ref().is_none_or(|(c, _)| cost < *c) {
                    *best = Some((cost, pick.clone()));
                }
            }
            return;
        }
        for c in &candidates[k] {
            pick[k] = *c;
            walk(k + 1, members, candidates, pick, best);
        }
    }
    walk(0, members, &candidates, &mut pick, &mut best);
    best.map(|(_, p)| p)
}

/// Where the shots of a group landed against member 1.
///
/// Four members (integration, round 3: one measurement of member offsets
/// for the stack and the stillness): the engine's
/// [`strehl_core::pixel_shift_windows::measure`] with the plan's settings
/// (green alone, iterated to a vanishing remainder, a stated sigma per
/// member, every quarter of a window lit: this lane's rule), its level
/// floor from the camera profile's noise model
/// ([`strehl_core::pixel_shift_windows::level_floor_dn`]), else
/// [`WINDOW_LEVEL_MIN`]. A member's position is reported whether or not the
/// engine accepts it for the exact assembly ([`MemberPlacement::accepted`]);
/// a member with no position is unmeasured. Any other count of members:
/// member 1's [`placement_windows`] and [`group_placement_in`].
pub fn group_placement(members: &[&strehl_raw::Frame]) -> GroupPlacement {
    use strehl_core::pixel_shift_windows as windows;
    if members.len() != 4 {
        let w = placement_windows(members);
        let mut p = group_placement_in(members, &w);
        if w.is_empty() {
            p.unmeasured = true;
        }
        return p;
    }
    let views: [MemberView<'_>; 4] = std::array::from_fn(|k| view(members[k]));
    let floor = profile_noise(members[0]).map_or(WINDOW_LEVEL_MIN as f32, |n| {
        let g = n.plane(CfaPlane::G1);
        windows::level_floor_dn(g.read_floor_dn(), g.gain_dn_per_e)
    });
    let placement = windows::measure(&views, &windows::settings(floor));
    placement_from(&placement)
}

/// A [`GroupPlacement`] from the engine's measurement of a four-shot group.
pub fn placement_from(p: &strehl_core::pixel_shift_windows::Placement) -> GroupPlacement {
    let mut out = GroupPlacement {
        windows: p.windows.clone(),
        unmeasured: p.windows.is_empty(),
        ..Default::default()
    };
    out.members.push(MemberPlacement {
        member: 1,
        windows: p.windows.len(),
        sigma: [f64::NAN; 2],
        accepted: true,
        ..Default::default()
    });
    for (i, m) in p.members.iter().enumerate() {
        let reason = m.reason.map(str::to_owned);
        if !m.position.iter().all(|v| v.is_finite()) {
            out.unmeasured = true;
            out.members.push(MemberPlacement {
                member: i + 2,
                offset: [f64::NAN; 2],
                displacement: [f64::NAN; 2],
                spread: [f64::NAN; 2],
                sigma: [f64::NAN; 2],
                accepted: false,
                reason,
                ..Default::default()
            });
            continue;
        }
        let place = m.position.map(|v| v.round() as i64);
        out.members.push(MemberPlacement {
            member: i + 2,
            offset: m.position,
            place,
            displacement: [
                m.position[0] - place[0] as f64,
                m.position[1] - place[1] as f64,
            ],
            spread: m.spread,
            windows: m.windows_used,
            sigma: m.sigma,
            accepted: m.accepted,
            reason,
        });
    }
    finish_placement(&mut out, 4);
    out
}

// ------------------------------------------------------------------ runs

/// A group of a run as the stillness reads it: its files (member order),
/// shutter (seconds), ISO and target.
#[derive(Clone, Debug, Serialize)]
pub struct GroupFiles {
    pub plane: u64,
    pub group_id: String,
    pub target: Option<u64>,
    pub shutter_s: Option<f64>,
    pub tier: String,
    pub files: Vec<PathBuf>,
}

/// The complete groups of a run in journal order (every tier: the probe's
/// two groups are taken as tests; nothing is dropped as a retake).
pub fn run_groups(dir: &Path) -> Result<Vec<GroupFiles>> {
    let groups: Vec<RecordedGroup> = all_groups(dir)?;
    Ok(groups
        .into_iter()
        .filter(|g| g.complete)
        .map(|g| GroupFiles {
            plane: g.plane,
            group_id: g.group_id.clone(),
            target: g.target,
            shutter_s: g.shutter.and_then(shutter_seconds),
            tier: match &g.tier {
                Tier::Base => "base".into(),
                t => t.name().to_owned(),
            },
            files: g.files.iter().map(|f| f.path.clone()).collect(),
        })
        .collect())
}

fn decode(path: &Path) -> Result<strehl_raw::Frame> {
    strehl_raw::decode(path).with_context(|| format!("decode {}", path.display()))
}

/// What one group gives: the powers of the chosen members and, for a
/// four-shot group, the placement.
pub struct GroupRead {
    pub powers: Vec<FramePowers>,
    pub placement: Option<GroupPlacement>,
    pub iso: Option<f32>,
}

/// Reads a group: every member decoded once, its powers taken (members
/// `which`, 0-based; all when empty) and, with four members, its
/// placement.
pub fn read_group(files: &[PathBuf], which: &[usize], plant_blur_px: f64) -> Result<GroupRead> {
    let frames: Vec<strehl_raw::Frame> = files.iter().map(|p| decode(p)).collect::<Result<_>>()?;
    let pick: Vec<usize> = if which.is_empty() {
        (0..frames.len()).collect()
    } else {
        which
            .iter()
            .copied()
            .filter(|k| *k < frames.len())
            .collect()
    };
    let powers = pick
        .iter()
        .map(|&k| frame_powers(&frames[k], plant_blur_px))
        .collect();
    let refs: Vec<&strehl_raw::Frame> = frames.iter().collect();
    let placement = (frames.len() == 4).then(|| group_placement(&refs));
    Ok(GroupRead {
        powers,
        placement,
        iso: frames[0].iso,
    })
}

// ------------------------------------------------------------------ the series

/// One group of a series.
#[derive(Clone, Debug, Serialize)]
pub struct SeriesGroup {
    pub index: usize,
    pub plane: u64,
    pub group_id: String,
    pub shutter_s: Option<f64>,
    /// The member's summed signal over the series' tiles (B1, B2) and the
    /// same over the series' mean.
    pub signal: [f64; 2],
    pub relative: [f64; 2],
    pub placement: Option<GroupPlacement>,
}

/// A series' result.
#[derive(Clone, Debug, Serialize)]
pub struct Series {
    pub member: usize,
    pub tiles: usize,
    pub tiles_total: usize,
    /// The first group's tile levels (DN above black), `cols` a row, and
    /// the tiles used (indices).
    pub cols: usize,
    pub first_levels: Vec<f64>,
    pub used: Vec<usize>,
    pub groups: Vec<SeriesGroup>,
}

/// The series unit over per-group powers of one member each: tiles with no
/// clip in any group, a mean level of at least `level_min` and B1 signal
/// over noise above [`SNR_MIN`] in every group; per group the summed signal
/// and the same over the mean of the groups.
pub fn series_tiles(powers: &[&FramePowers], level_min: f64) -> Vec<usize> {
    let n = powers.first().map_or(0, |f| f.tiles.len());
    (0..n)
        .filter(|&t| {
            let mean_level =
                powers.iter().map(|f| f.tiles[t].level).sum::<f64>() / powers.len() as f64;
            mean_level > level_min
                && powers
                    .iter()
                    .all(|f| !f.tiles[t].clipped && f.tiles[t].snr(0) > SNR_MIN)
        })
        .collect()
}

pub fn series(dir: &Path, member: usize, level_min: f64, decodes: usize) -> Result<Series> {
    let groups = run_groups(dir)?;
    ensure!(!groups.is_empty(), "{}: no complete groups", dir.display());
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(decodes.max(1))
        .build()?;
    let reads: Vec<Result<(FramePowers, Option<GroupPlacement>)>> = pool.install(|| {
        groups
            .par_iter()
            .map(|g| {
                let r = read_group(&g.files, &[member - 1], 0.0)?;
                Ok((
                    r.powers.into_iter().next().context("no member")?,
                    r.placement,
                ))
            })
            .collect()
    });
    let reads: Vec<(FramePowers, Option<GroupPlacement>)> =
        reads.into_iter().collect::<Result<_>>()?;
    let refs: Vec<&FramePowers> = reads.iter().map(|r| &r.0).collect();
    let tiles = series_tiles(&refs, level_min);
    ensure!(!tiles.is_empty(), "no tile is clear in every group");
    let signal: Vec<[f64; 2]> = refs
        .iter()
        .map(|f| [0, 1].map(|b| tiles.iter().map(|&t| f.tiles[t].cross[b]).sum()))
        .collect();
    let mean = [0, 1].map(|b| signal.iter().map(|s| s[b]).sum::<f64>() / signal.len() as f64);
    Ok(Series {
        member,
        tiles: tiles.len(),
        tiles_total: refs[0].tiles.len(),
        cols: refs[0].cols,
        first_levels: refs[0].tiles.iter().map(|t| t.level).collect(),
        used: tiles.clone(),
        groups: groups
            .iter()
            .zip(reads)
            .zip(&signal)
            .enumerate()
            .map(|(i, ((g, r), s))| SeriesGroup {
                index: i,
                plane: g.plane,
                group_id: g.group_id.clone(),
                shutter_s: g.shutter_s,
                signal: *s,
                relative: [s[0] / mean[0], s[1] / mean[1]],
                placement: r.1,
            })
            .collect(),
    })
}

// ------------------------------------------------------------------ CLI

#[derive(clap::Args, Debug)]
pub struct StillnessArgs {
    #[command(subcommand)]
    pub action: StillnessAction,
}

#[derive(clap::Subcommand, Debug)]
pub enum StillnessAction {
    /// The probe: a long exposure against a short one of the same scene.
    /// Give a run holding both groups (the longer shutter is the long one),
    /// or the frames by hand with --long and --short (any RAWs: one member
    /// each is enough; four give the members' offsets too).
    Probe(ProbeArgs),
    /// Every group of a run at one position: per group the signal over the
    /// series' mean and the members' offsets (the stillness trace of a hold).
    Series(SeriesArgs),
    /// C8 step 6: phases held against released at the same shutter
    /// ("Measure this hold"; lane c8b rework).
    Compare(crate::stillness_phases::CompareArgs),
    /// The detail per tile of a run's groups (members averaged), for
    /// `compare` without decoding again.
    Powers(PowersArgs),
    /// "Measure this hold": probes with a hold released against probes with
    /// it applied (capture item C8 step 6).
    Hold(crate::stillness_hold::HoldArgs),
    /// A stack's stillness trace from its four-shot group record (capture
    /// item C8 step 7).
    Trace(crate::stillness_trace::TraceArgs),
}

#[derive(clap::Args, Debug)]
pub struct ProbeArgs {
    /// A run with the probe's two groups.
    pub dir: Option<PathBuf>,
    /// The long exposure's frames, by hand (repeat or list); or one run
    /// folder, whose last complete group is the long exposure (the probe
    /// taken as two runs of one focus position each).
    #[arg(long, num_args = 1..)]
    pub long: Vec<PathBuf>,
    /// The short exposure's frames, by hand; or one run folder.
    #[arg(long, num_args = 1..)]
    pub short: Vec<PathBuf>,
    /// In a run with more groups: the long group is the last taken at the
    /// shutter nearest this (seconds); default the longest.
    #[arg(long)]
    pub long_shutter: Option<f64>,
    /// ... and the short group the last at the shutter nearest this;
    /// default the shortest.
    #[arg(long)]
    pub short_shutter: Option<f64>,
    /// In a run: the long and the short group by their index among the
    /// run's complete groups in journal order (0-based), `<long>,<short>`;
    /// they may have the same shutter (a control: the same exposure against
    /// itself must read 1).
    #[arg(long)]
    pub pair: Option<String>,
    /// The short frames' level floor, DN.
    #[arg(long, default_value_t = PROBE_LEVEL_MIN)]
    pub level_min: f64,
    /// Planted control: blur the long frames by a band-limited Gaussian of
    /// this sigma (photosites) before the measure.
    #[arg(long, hide = true, default_value_t = 0.0)]
    pub plant_blur: f64,
    /// Planted control: replace member k (1-based) of the long group by
    /// member j's frame (`k=j`): a whole-photosite slip.
    #[arg(long, hide = true)]
    pub plant_slip: Option<String>,
    /// A control: also place the long group's members on this one window
    /// (`x,y`, active photosites, its top-left; [`WINDOW`] square), chosen
    /// by hand and unguarded: a window on dark ground reads the sensor's
    /// fixed pattern at zero shift.
    #[arg(long, hide = true)]
    pub window: Option<String>,
    /// Write the JSON here.
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
    /// C8 step 6 (lane c8b rework): also write the two groups' detail per
    /// tile here (`stillness_phases::GroupPowers`, long then short), for a
    /// comparison of phases after the RAWs are gone.
    #[arg(long)]
    pub powers: Option<PathBuf>,
}

#[derive(clap::Args, Debug)]
pub struct PowersArgs {
    pub dir: PathBuf,
    /// `a-b`: only these complete groups (0-based, inclusive).
    #[arg(long)]
    pub groups: Option<String>,
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
}

#[derive(clap::Args, Debug)]
pub struct SeriesArgs {
    pub dir: PathBuf,
    /// The member read for the signal (1-based).
    #[arg(long, default_value_t = 1)]
    pub member: usize,
    /// The tiles' mean level floor, DN.
    #[arg(long, default_value_t = SERIES_LEVEL_MIN)]
    pub level_min: f64,
    /// Groups decoded at once.
    #[arg(long, default_value_t = 3)]
    pub decodes: usize,
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
}

/// The probe's JSON (`strehl stillness probe`).
#[derive(Clone, Debug, Serialize)]
pub struct ProbeReport {
    pub kind: &'static str,
    /// When the probe was measured (Unix ms): C1 treats a probe older than
    /// the session as absent.
    pub measured_unix_ms: u64,
    /// When its RAWs were written (Unix ms, the latest file's modification
    /// time; the receiver writes a RAW as it arrives): the age of the
    /// measurement itself, which a probe of old RAWs by hand does not share
    /// with `measured_unix_ms`.
    pub captured_unix_ms: Option<u64>,
    pub long_s: Option<f64>,
    pub short_s: Option<f64>,
    pub long_iso: Option<f32>,
    pub short_iso: Option<f32>,
    pub long_files: Vec<PathBuf>,
    pub short_files: Vec<PathBuf>,
    pub probe: Probe,
    /// The members' offsets in the long and the short group (four-shot
    /// groups only).
    pub long_placement: Option<GroupPlacement>,
    pub short_placement: Option<GroupPlacement>,
    /// `--window`'s control: the long group placed on one window by hand,
    /// and that window's mean level (DN).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub by_hand_window: Option<(GroupPlacement, f64)>,
    /// Plain-words lines for a report.
    pub lines: Vec<String>,
}

fn now_ms() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

/// The latest modification time of `files` (Unix ms).
pub(crate) fn files_written_ms(files: &[PathBuf]) -> Option<u64> {
    files
        .iter()
        .filter_map(|p| std::fs::metadata(p).ok()?.modified().ok())
        .filter_map(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
        .map(|d| d.as_millis() as u64)
        .max()
}

/// What the aliasing leaves after its model, said with its sign (the
/// lane's record, "Rework after review": a synthetic sweep of blurs 0.1 to
/// 1 px through lenses passing detail to 0.55 and 0.75 cycles/px), with the
/// camera profile's noise and without it.
pub const ALIAS_RESIDUAL: &str = "with the camera's noise model the fold model leaves under 2 % of the blur from 0.2 px up and reads up to 8 % high at 0.1 px (synthetic lenses to 0.55 and 0.75 cycles/px); detail beyond 0.35 cycles/px folded across both axes is not modelled";
pub const ALIAS_RESIDUAL_NO_PROFILE: &str = "no noise model for this camera: the noise is read from the frames, which hold folds too on a sharp lens, so the blur can read low (stiller): within 2 % with detail to 0.55 cycles/px, 18 to 35 % low with detail to 0.75 (synthetic)";

/// The report's plain-words lines.
pub fn probe_lines(r: &ProbeReport) -> Vec<String> {
    let p = &r.probe;
    let plural = if p.members == 1 { "" } else { "s" };
    let mut out = vec![format!(
        "Stillness from RAWs: the long exposure kept {:.3} of B1 and {:.3} of B2 against the short (+-{:.3} / {:.3}, one probe's error: tiles, members and the stand's floor; {} tiles, {} member{plural})",
        p.kept[0], p.kept[1], p.kept_err[0], p.kept_err[1], p.tiles, p.members,
    )];
    let applied: Vec<&LevelFit> = p.levels.iter().filter(|l| l.used).collect();
    if applied.is_empty() {
        out.push(
            "Level offset between the exposures: not measured (too few tiles or too narrow a range of levels); an offset of a DN would read as blur".into(),
        );
    } else {
        let lo = applied
            .iter()
            .map(|l| l.offset_dn)
            .fold(f64::INFINITY, f64::min);
        let hi = applied
            .iter()
            .map(|l| l.offset_dn)
            .fold(f64::NEG_INFINITY, f64::max);
        out.push(format!(
            "Level offset between the exposures: the short frames' levels corrected by {lo:+.2} to {hi:+.2} DN (uncorrected the bands read {:.3} / {:.3})",
            p.kept_uncorrected[0], p.kept_uncorrected[1]
        ));
    }
    if p.inconclusive {
        out.push(format!(
            "Inconclusive: {}. Blur not reported as motion (it would read {:.2} px rms)",
            p.reasons.join("; "),
            p.blur_px
        ));
    } else if p.blur_s2 - 2.0 * p.blur_s2_err > 0.0 {
        out.push(format!(
            "One blur of {:.2} px rms (two-sigma {:.2} to {:.2}) fits both bands; it keeps {:.2} of the power at 0.35 cycles/px",
            p.blur_px,
            p.blur_px_lo,
            p.blur_px_hi,
            power_kept(p.blur_px, 0.35)
        ));
    } else {
        out.push(format!(
            "No blur measured: {} (s^2 {:+.4} +- {:.4} px^2){}",
            if p.blur_s2 < 0.0 {
                "the long exposure kept more than the short"
            } else {
                "within the error"
            },
            p.blur_s2,
            p.blur_s2_err,
            if p.blur_px_hi > 0.0 {
                format!("; under {:.2} px rms at two sigma", p.blur_px_hi)
            } else {
                String::new()
            }
        ));
    }
    out.push(format!(
        "Aliasing: the lattices' folds remove {:.0} % / {:.0} % of the short frames' B1 / B2 cross; modelled (without the model the blur would read {:.2} px); {}",
        100.0 * p.folded_share[0],
        100.0 * p.folded_share[1],
        p.blur_px_no_folds,
        if p.noise_model {
            ALIAS_RESIDUAL
        } else {
            ALIAS_RESIDUAL_NO_PROFILE
        }
    ));
    for (name, g) in [("long", &r.long_placement), ("short", &r.short_placement)] {
        if let Some(g) = g {
            if g.unmeasured {
                out.push(format!(
                    "Members of the {name} group: not measured (no window with detail)"
                ));
            } else {
                let names = |v: &[usize]| {
                    v.iter()
                        .map(|k| k.to_string())
                        .collect::<Vec<_>>()
                        .join(", ")
                };
                out.push(format!(
                    "Members of the {name} group: drift {:.2} px rms (x {:.2}, y {:.2}), worst {:.2} px{}{}",
                    g.drift_rms[0].hypot(g.drift_rms[1]),
                    g.drift_rms[0],
                    g.drift_rms[1],
                    g.worst,
                    if g.shared_parity.is_empty() {
                        String::new()
                    } else {
                        format!(
                            "; members {} share a photosite parity",
                            g.shared_parity
                                .iter()
                                .map(|p| format!("{} and {}", p[0], p[1]))
                                .collect::<Vec<_>>()
                                .join(", ")
                        )
                    },
                    if g.past_half.is_empty() {
                        String::new()
                    } else {
                        format!("; member {} more than half a photosite from its place", names(&g.past_half))
                    }
                ));
            }
        }
    }
    out
}

fn plant_slip(spec: &str) -> Result<(usize, usize)> {
    let (k, j) = spec
        .split_once('=')
        .with_context(|| format!("--plant-slip {spec}: give k=j"))?;
    let (k, j): (usize, usize) = (k.trim().parse()?, j.trim().parse()?);
    ensure!(
        (1..=4).contains(&k) && (1..=4).contains(&j) && k != j,
        "--plant-slip {spec}: members 1 to 4, two different"
    );
    Ok((k, j))
}

pub fn run_probe(args: &ProbeArgs) -> Result<ProbeReport> {
    let (long, short, long_s, short_s) = match &args.dir {
        Some(dir) => {
            ensure!(
                args.long.is_empty() && args.short.is_empty(),
                "give a run or --long/--short, not both"
            );
            let groups = run_groups(dir)?;
            if let Some(pair) = &args.pair {
                let (l, s) = pair
                    .split_once(',')
                    .with_context(|| format!("--pair {pair}: give <long>,<short>"))?;
                let (l, s): (usize, usize) = (l.trim().parse()?, s.trim().parse()?);
                let (gl, gs) = (
                    groups.get(l).with_context(|| format!("no group {l}"))?,
                    groups.get(s).with_context(|| format!("no group {s}"))?,
                );
                return finish_probe(
                    args,
                    gl.files.clone(),
                    gs.files.clone(),
                    gl.shutter_s,
                    gs.shutter_s,
                );
            }
            let timed: Vec<&GroupFiles> = groups.iter().filter(|g| g.shutter_s.is_some()).collect();
            ensure!(
                timed.len() >= 2,
                "{}: the probe needs two complete groups with recorded shutters (found {})",
                dir.display(),
                timed.len()
            );
            // The longest and the shortest shutter, or those nearest the
            // ones asked for (in stops); the last taken of each.
            let nearest = |want: f64| {
                timed
                    .iter()
                    .rev()
                    .min_by(|a, b| {
                        let da = (a.shutter_s.unwrap() / want).log2().abs();
                        let db = (b.shutter_s.unwrap() / want).log2().abs();
                        da.total_cmp(&db)
                    })
                    .copied()
                    .unwrap()
            };
            let long = match args.long_shutter {
                Some(t) => nearest(t),
                // `max_by` keeps the last of equals: the last taken.
                None => timed
                    .iter()
                    .max_by(|a, b| a.shutter_s.unwrap().total_cmp(&b.shutter_s.unwrap()))
                    .copied()
                    .unwrap(),
            };
            let short = match args.short_shutter {
                Some(t) => nearest(t),
                None => timed
                    .iter()
                    .rev()
                    .min_by(|a, b| a.shutter_s.unwrap().total_cmp(&b.shutter_s.unwrap()))
                    .copied()
                    .unwrap(),
            };
            ensure!(
                long.shutter_s > short.shutter_s,
                "{}: the probe's groups have the same shutter",
                dir.display()
            );
            (
                long.files.clone(),
                short.files.clone(),
                long.shutter_s,
                short.shutter_s,
            )
        }
        None => {
            ensure!(
                !args.long.is_empty() && !args.short.is_empty(),
                "give a run, or the frames with --long and --short"
            );
            let (long, long_s) = frames_or_run(&args.long)?;
            let (short, short_s) = frames_or_run(&args.short)?;
            (long, short, long_s, short_s)
        }
    };
    finish_probe(args, long, short, long_s, short_s)
}

/// `--long` / `--short`: the frames as given, or, for one run folder, its
/// last complete group and that group's recorded shutter.
fn frames_or_run(paths: &[PathBuf]) -> Result<(Vec<PathBuf>, Option<f64>)> {
    match paths {
        [dir] if dir.is_dir() => {
            let group = run_groups(dir)?
                .into_iter()
                .last()
                .with_context(|| format!("{}: no complete group", dir.display()))?;
            Ok((group.files, group.shutter_s))
        }
        _ => Ok((paths.to_vec(), None)),
    }
}

fn finish_probe(
    args: &ProbeArgs,
    long: Vec<PathBuf>,
    short: Vec<PathBuf>,
    long_s: Option<f64>,
    short_s: Option<f64>,
) -> Result<ProbeReport> {
    ensure!(
        long.len() == short.len(),
        "the long and the short exposure need as many frames each (got {} and {})",
        long.len(),
        short.len()
    );
    let mut long = long;
    if let Some(spec) = &args.plant_slip {
        let (k, j) = plant_slip(spec)?;
        ensure!(long.len() == 4, "--plant-slip needs a four-shot long group");
        long[k - 1] = long[j - 1].clone();
    }
    let l = read_group(&long, &[], args.plant_blur)?;
    let s = read_group(&short, &[], 0.0)?;
    if let Some(path) = &args.powers {
        let groups = [
            crate::stillness_phases::GroupPowers::of(
                "long",
                long_s,
                l.iso,
                files_written_ms(&long),
                &l.powers,
            ),
            crate::stillness_phases::GroupPowers::of(
                "short",
                short_s,
                s.iso,
                files_written_ms(&short),
                &s.powers,
            ),
        ];
        std::fs::write(path, serde_json::to_vec(&groups)?)
            .with_context(|| format!("write {}", path.display()))?;
    }
    let probe = probe(&l.powers, &s.powers, args.level_min)?;
    let by_hand_window = match &args.window {
        None => None,
        Some(w) => {
            let (x, y) = w.split_once(',').context("--window x,y")?;
            let at = [x.trim().parse::<usize>()?, y.trim().parse::<usize>()?];
            let frames: Vec<strehl_raw::Frame> =
                long.iter().map(|p| decode(p)).collect::<Result<_>>()?;
            let refs: Vec<&strehl_raw::Frame> = frames.iter().collect();
            let p = group_placement_in(&refs, &[at]);
            let level = {
                let f = &frames[0];
                let mut sum = 0.0f64;
                for yy in at[1]..at[1] + WINDOW {
                    for xx in at[0]..at[0] + WINDOW {
                        sum += f64::from(f.sample(xx, yy)) - f64::from(f.levels.black);
                    }
                }
                sum / (WINDOW * WINDOW) as f64
            };
            eprintln!(
                "by-hand window {at:?} (level {level:.1} DN): members {}",
                p.members
                    .iter()
                    .map(|m| format!("{} ({:+.2}, {:+.2})", m.member, m.offset[0], m.offset[1]))
                    .collect::<Vec<_>>()
                    .join(", ")
            );
            Some((p, level))
        }
    };
    let mut report = ProbeReport {
        kind: "stillness-probe",
        measured_unix_ms: now_ms(),
        captured_unix_ms: files_written_ms(&long).max(files_written_ms(&short)),
        long_s,
        short_s,
        long_iso: l.iso,
        short_iso: s.iso,
        long_files: long,
        short_files: short,
        probe,
        long_placement: l.placement,
        short_placement: s.placement,
        by_hand_window,
        lines: Vec::new(),
    };
    report.lines = probe_lines(&report);
    Ok(report)
}

pub fn run(args: &StillnessArgs) -> Result<()> {
    let (value, json) = match &args.action {
        StillnessAction::Probe(a) => {
            let r = run_probe(a)?;
            for l in &r.lines {
                eprintln!("{l}");
            }
            (serde_json::to_value(&r)?, a.json.clone())
        }
        StillnessAction::Series(a) => {
            ensure!(a.member >= 1, "--member is 1-based");
            let s = series(&a.dir, a.member, a.level_min, a.decodes)?;
            eprintln!(
                "{} groups, member {}, {} of {} tiles",
                s.groups.len(),
                s.member,
                s.tiles,
                s.tiles_total
            );
            for g in &s.groups {
                eprintln!(
                    "group {:2}  {:>5} s  B1 {:.4}  B2 {:.4}{}",
                    g.index,
                    g.shutter_s.map_or("-".into(), |v| format!("{v:.2}")),
                    g.relative[0],
                    g.relative[1],
                    g.placement.as_ref().map_or(String::new(), |p| format!(
                        "  drift x {:.3} y {:.3} worst {:.2}{}",
                        p.drift_rms[0],
                        p.drift_rms[1],
                        p.worst,
                        if p.past_half.is_empty() {
                            ""
                        } else {
                            "  past half"
                        }
                    ))
                );
            }
            (serde_json::to_value(&s)?, a.json.clone())
        }
        StillnessAction::Hold(a) => {
            let m = crate::stillness_hold::run_hold(a)?;
            for l in &m.lines {
                eprintln!("{l}");
            }
            (serde_json::to_value(&m)?, a.json.clone())
        }
        StillnessAction::Powers(a) => {
            let g = crate::stillness_phases::read_source(&crate::stillness_phases::Source {
                run: Some(a.dir.clone()),
                groups: a.groups.clone(),
                powers: None,
            })?;
            eprintln!("{} groups", g.len());
            (serde_json::to_value(&g)?, a.json.clone())
        }
        StillnessAction::Compare(a) => {
            let c = crate::stillness_phases::run_compare(a)?;
            for l in &c.lines {
                eprintln!("{l}");
            }
            for a in &c.arms {
                eprintln!(
                    "arm {} s: B1 {:.4} +- {:.4}, B2 {:.4} +- {:.4}, {:?}, {} pairs, {} tiles, groups {:?}, settling {}, smallest {:.4}{}",
                    a.shutter_s.map_or("-".into(), |s| s.to_string()),
                    a.kept[0],
                    a.err[0],
                    a.kept[1],
                    a.err[1],
                    a.verdict,
                    a.pairs,
                    a.tiles,
                    a.groups_used,
                    a.settling,
                    a.smallest,
                    if a.reasons.is_empty() {
                        String::new()
                    } else {
                        format!(" ({})", a.reasons.join("; "))
                    }
                );
            }
            (serde_json::to_value(&c)?, a.json.clone())
        }
        StillnessAction::Trace(a) => {
            let t = crate::stillness_trace::run_trace(a)?;
            for l in &t.lines {
                eprintln!("{l}");
            }
            (serde_json::to_value(&t)?, a.json.clone())
        }
    };
    let text = serde_json::to_string_pretty(&value)?;
    match json {
        Some(p) => {
            std::fs::write(&p, text + "\n").with_context(|| format!("write {}", p.display()))?
        }
        None => println!("{text}"),
    }
    Ok(())
}

#[cfg(test)]
#[path = "stillness-cmd-tests.rs"]
mod tests;

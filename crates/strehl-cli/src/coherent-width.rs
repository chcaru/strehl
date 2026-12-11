//! The through-focus coherent width of each band, from a focus series of
//! RAWs (the image-quality frontier plan, capture item C2,
//! `docs/proposals/2026-12-image-quality-frontier/capture.md`; the fusion
//! lane's estimator, `experiments/frontier-2026-12-10/fusion.md` 3.1 and 3.3,
//! `fusion/core.py`, ported).
//!
//! A detail of spatial frequency `f` is carried by the planes within its
//! coherent width `s(f)`: the sigma of the amplitude's through-focus curve,
//! `h(z) = exp(-z^2 / 2 s^2)`. For two planes `a` and `b` the real
//! cross-spectrum of their images is `A(m) exp(-(b - a)^2 / 4 s^2)` with
//! `m = (a + b) / 2`: the lag between the planes carries the width, the
//! midpoint the depth. With a free amplitude per tile and midpoint the fit
//! reads the width at a point, whatever relief the tile holds: a surface
//! sloping across the tile changes `A(m)`, not the lag dependence (for a
//! Gaussian `h` exactly; for any `h` across a wide ramp the lag curve is
//! `h`'s autocorrelation, which the fitted `s` matches). A width read from a
//! tile's through-focus energy curve instead is broadened by the relief: the
//! record's 5,482-unit "width" from 256 px tiles on a steeply sloped head,
//! the audit's widths 1.2 to 1.4 times the coherent ones. That energy width
//! is reported beside, per tile (`kappa`), as the relief diagnostic; the
//! tests show the energy width failing on a planted slope where the lag fit
//! holds.
//!
//! Per frame the green of one RAW at full resolution: both green lattices
//! (RGGB from the active origin) at their own sites, and at each red and
//! blue site the mean of its four green neighbours. A single RAW a plane,
//! so the survey's dense cluster serves, and a four-shot stack's member 1.
//! Rings are read to 0.26 cycles per photosite (the record's finest band on
//! the dense f/8 stack, 0.19 to 0.25, is inside). The quincunx of greens is
//! free of aliases inside the diamond `|fx| + |fy| < 0.5`, which holds every
//! ring read; one lattice alone aliases above 0.25 cycles/px, and its
//! aliases move against the registration under focus breathing (the first
//! build read one lattice: 35 to 37 units at 0.23 to 0.25 cycles/px on the
//! dense stack against the record's 42.5). The interpolation's transfer is
//! the same for every plane, so it scales a ring's pairs alike and leaves
//! the lag dependence. Between different planes the noise is independent,
//! so every pair `a != b` is noise-free in expectation; a plane with itself
//! is not used.
//!
//! Steps, per tile (256 px inside a 384 px crop):
//!
//! 1. Its depth: the peak of a Gaussian through its in-focus energy (the
//!    two lattices' cross power in 0.06 to 0.30 cycles/px per plane).
//! 2. Registration: focus breathing moves the picture 0.07 to 0.36 px a
//!    plane, and unregistered planes read the widths 12 to 40 % narrower
//!    (record, 3.3). Each plane is registered to its neighbour (phase
//!    correlation band-passed to 0.03 to 0.25 cycles/px, refined on a grid
//!    of 1/50 photosite), the increments summed, a quadratic in focus
//!    fitted through the sums, and a sum more than 0.15 px off it replaced
//!    by the quadratic (the record's chained registration for steep relief).
//! 3. The planes' spectra (shifted by Fourier phase, Hann window, contrast
//!    units) and their cross power per 0.02 cycles/px ring for every pair
//!    within the lag reach.
//! 4. Pooled over tiles: pairs whose midpoint lies within two steps of the
//!    tile's depth, grouped by tile and midpoint (at least four pairs), and
//!    per ring or band the `s` on a log grid that fits best with each
//!    group's amplitude free.
//!
//! The step offered is 0.45 of the finest band's width that carries signal,
//! rounded down to whole lens units (C2 spec 2): its worst election error,
//! half a step, keeps `exp(-(step / 2 s)^2 / 2)` = 98 % of that band's
//! amplitude. A band carries signal when its in-focus signal over noise,
//! pooled over the tiles, is at least [`SIGNAL_SNR`]; without it the next
//! band down is used ("no signal" is reported).
//!
//! How it can be fooled: (1) a tile whose depth sits within four steps of
//! the series' ends is not used (its curve is cut); (2) registration
//! failures read as narrower widths (the quadratic guard); (3) a glint or a
//! clipped sample in a tile (left out); (4) a lens whose amplitude curve is
//! far from Gaussian (the fit is then the width of its autocorrelation).
// `!(x > limit)` is deliberate throughout: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]

use anyhow::{Context, Result, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::path::{Path, PathBuf};

use crate::aperture_check_cmd::{C64, fft};
use crate::stillness::{FramePowers, frame_powers};

/// The tile (photosites, as the stillness unit's 256 px tiles) and the crop
/// around it: a margin of 64 for the planes' shifts.
pub const TILE: usize = 256;
pub const CROP: usize = 384;
const MARGIN: usize = (CROP - TILE) / 2;
/// Rings of 0.02 cycles/px from 0.02 to 0.26.
pub const RING_LO: f64 = 0.02;
pub const RING_WIDTH: f64 = 0.02;
pub const RINGS: usize = 12;
/// Bands by ring centre, cycles/px: W1, W2, W3. W3 is the record's finest
/// band on the dense f/8 stack (0.19 to 0.25).
pub const BANDS: [(f64, f64); 3] = [(0.06, 0.12), (0.12, 0.18), (0.18, 0.26)];
/// The step is this share of the finest band's width (C2 spec 2).
pub const STEP_SHARE: f64 = 0.45;
/// A band carries signal when its in-focus signal over noise, pooled over
/// the tiles (ratio of sums), is at least this.
pub const SIGNAL_SNR: f64 = 1.0;
/// Tiles: in-focus B1 signal over noise at least this (one plane, the two
/// lattices), a level of at least `LEVEL_MIN` DN, no clip in any plane.
pub const TILE_SNR: f64 = 16.0;
pub const LEVEL_MIN: f64 = 40.0;
/// At most this many tiles, the strongest in the finest band.
pub const MAX_TILES: usize = 24;
/// The midpoint window, in steps, and the fewest pairs a group needs.
const M_WINDOW: f64 = 2.0;
const MIN_PAIRS: usize = 4;
/// The lag reach: this many energy-curve sigmas, within 8 and 40 planes.
const REACH_SIGMAS: f64 = 5.0;
const REACH_MIN: usize = 8;
const REACH_MAX: usize = 40;
/// Registration: up-sampling of the peak, band-pass (cycles/px), and the
/// chain's quadratic guard (photosites).
const UPSAMPLE: f64 = 50.0;
const PASS_LO: f64 = 0.03;
const PASS_HI: f64 = 0.25;
const CHAIN_KEEP_PX: f64 = 0.3;
const CHAIN_REPLACE_PX: f64 = 0.15;
/// Planes registered: in-focus energy at least this share of the tile's
/// peak (the rest take the chain's quadratic).
const TRUSTED_SHARE: f64 = 0.1;

// ------------------------------------------------------------------ FFT

/// In-place FFT of a length `2^k` or `3 2^k` (numpy's convention).
pub fn fft_any(x: &mut [C64]) {
    let n = x.len();
    if n.is_power_of_two() {
        fft(x);
        return;
    }
    assert!(
        n.is_multiple_of(3) && (n / 3).is_power_of_two(),
        "fft_any: length {n}"
    );
    let m = n / 3;
    let mut parts: [Vec<C64>; 3] = std::array::from_fn(|r| (0..m).map(|j| x[3 * j + r]).collect());
    for p in &mut parts {
        fft(p);
    }
    for (k, out) in x.iter_mut().enumerate() {
        let mut acc = C64::default();
        for (r, p) in parts.iter().enumerate() {
            let ang = -2.0 * std::f64::consts::PI * (r * k) as f64 / n as f64;
            let (c, s) = (ang.cos(), ang.sin());
            let v = p[k % m];
            acc.re += v.re * c - v.im * s;
            acc.im += v.re * s + v.im * c;
        }
        *out = acc;
    }
}

/// 2-D FFT of an `n` x `n` block; `inverse` uses the conjugate trick and
/// scales by `1 / n^2`.
fn fft2(x: &mut [C64], n: usize, inverse: bool) {
    if inverse {
        for v in x.iter_mut() {
            v.im = -v.im;
        }
    }
    for row in x.chunks_mut(n) {
        fft_any(row);
    }
    let mut col = vec![C64::default(); n];
    for c in 0..n {
        for r in 0..n {
            col[r] = x[r * n + c];
        }
        fft_any(&mut col);
        for r in 0..n {
            x[r * n + c] = col[r];
        }
    }
    if inverse {
        let s = 1.0 / (n * n) as f64;
        for v in x.iter_mut() {
            v.re *= s;
            v.im *= -s;
        }
    }
}

fn freq(k: usize, n: usize) -> f64 {
    if k < n.div_ceil(2) {
        k as f64 / n as f64
    } else {
        k as f64 / n as f64 - 1.0
    }
}

fn hann(n: usize) -> Vec<f64> {
    let h: Vec<f64> = (0..n)
        .map(|k| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * k as f64 / (n as f64 - 1.0)).cos())
        .collect();
    (0..n * n).map(|i| h[i / n] * h[i % n]).collect()
}

/// The tile window's tables: the bins inside the rings (index, ring), the
/// band-pass mask and the frequencies it passes along an axis, the Hann
/// window and its energy.
struct Tables {
    ring_bins: Vec<(usize, usize)>,
    pass: Vec<bool>,
    pass_axis: Vec<usize>,
    window: Vec<f64>,
    window_sq: f64,
}

fn tables() -> &'static Tables {
    static T: std::sync::OnceLock<Tables> = std::sync::OnceLock::new();
    T.get_or_init(|| {
        let n = TILE;
        let mut ring_bins = Vec::new();
        let mut pass = vec![false; n * n];
        for y in 0..n {
            for x in 0..n {
                let (fy, fx) = (freq(y, n), freq(x, n));
                let fr = fy.hypot(fx);
                let axis = y.min(n - y) < 2 || x.min(n - x) < 2;
                let r = ((fr - RING_LO) / RING_WIDTH).floor();
                if !axis && (0.0..RINGS as f64).contains(&r) {
                    ring_bins.push((y * n + x, r as usize));
                }
                pass[y * n + x] = fr > PASS_LO && fr < PASS_HI;
            }
        }
        let pass_axis = (0..n).filter(|&k| freq(k, n).abs() < PASS_HI).collect();
        let window = hann(n);
        let window_sq = window.iter().map(|w| w * w).sum();
        Tables {
            ring_bins,
            pass,
            pass_axis,
            window,
            window_sq,
        }
    })
}

pub fn ring_centre(r: usize) -> f64 {
    RING_LO + (r as f64 + 0.5) * RING_WIDTH
}

fn ring_band(r: usize) -> Option<usize> {
    let f = ring_centre(r);
    BANDS.iter().position(|(lo, hi)| (*lo..*hi).contains(&f))
}

// ------------------------------------------------------------------ registration

/// The central tile of a crop, mean removed and windowed, transformed.
fn window_spectrum(crop: &[f32], level: f64) -> Vec<C64> {
    let t = tables();
    let n = TILE;
    let mut mean = 0.0;
    for j in 0..n {
        for i in 0..n {
            mean += f64::from(crop[(j + MARGIN) * CROP + i + MARGIN]);
        }
    }
    mean /= (n * n) as f64;
    let mut x: Vec<C64> = (0..n * n)
        .map(|k| {
            let (j, i) = (k / n, k % n);
            C64 {
                re: (f64::from(crop[(j + MARGIN) * CROP + i + MARGIN]) - mean) * t.window[k],
                im: 0.0,
            }
        })
        .collect();
    fft2(&mut x, n, false);
    let s = 1.0 / (level.max(1e-3) * t.window_sq.sqrt() * n as f64);
    for v in &mut x {
        v.re *= s;
        v.im *= s;
    }
    x
}

/// The shift `(dy, dx)` in photosites that brings `mov` onto `refr`
/// (both window spectra): the band-passed cross-correlation's integer peak,
/// refined on a 1/[`UPSAMPLE`] grid within +-0.75 samples by the
/// up-sampled DFT (separable matrix products, as `skimage`'s).
fn register(refr: &[C64], mov: &[C64]) -> (f64, f64) {
    let t = tables();
    let n = TILE;
    let prod: Vec<C64> = (0..n * n)
        .map(|k| {
            if !t.pass[k] {
                return C64::default();
            }
            let (a, b) = (refr[k], mov[k]);
            // a conj(b)
            C64 {
                re: a.re * b.re + a.im * b.im,
                im: a.im * b.re - a.re * b.im,
            }
        })
        .collect();
    let mut cc = prod.clone();
    fft2(&mut cc, n, true);
    let (mut best, mut at) = (f64::NEG_INFINITY, 0usize);
    for (k, v) in cc.iter().enumerate() {
        if v.re > best {
            best = v.re;
            at = k;
        }
    }
    let wrap = |k: usize| {
        if k > n / 2 {
            k as f64 - n as f64
        } else {
            k as f64
        }
    };
    let (py, px) = (wrap(at / n), wrap(at % n));
    // Up-sampled DFT around (py, px): cc(y, x) = sum_k prod(k) e^{+2 pi i k.(y, x) / n}.
    let m = (1.5 * UPSAMPLE).ceil() as usize + 1;
    let offs: Vec<f64> = (0..m)
        .map(|i| (i as f64 - (m / 2) as f64) / UPSAMPLE)
        .collect();
    let fy: Vec<f64> = (0..n).map(|k| freq(k, n)).collect();
    // Row kernel: E_y[i][ky] = e^{2 pi i fy[ky] (py + offs[i])}.
    let ey: Vec<C64> = offs
        .iter()
        .flat_map(|o| {
            fy.iter().map(move |f| {
                let a = 2.0 * std::f64::consts::PI * f * (py + o);
                C64 {
                    re: a.cos(),
                    im: a.sin(),
                }
            })
        })
        .collect();
    let ex: Vec<C64> = offs
        .iter()
        .flat_map(|o| {
            fy.iter().map(move |f| {
                let a = 2.0 * std::f64::consts::PI * f * (px + o);
                C64 {
                    re: a.cos(),
                    im: a.sin(),
                }
            })
        })
        .collect();
    // T[i][kx] = sum_ky E_y[i][ky] prod[ky][kx]
    let mut tmp = vec![C64::default(); m * n];
    for i in 0..m {
        for &ky in &t.pass_axis {
            let e = ey[i * n + ky];
            let row = &prod[ky * n..(ky + 1) * n];
            let out = &mut tmp[i * n..(i + 1) * n];
            for (o, p) in out.iter_mut().zip(row) {
                o.re += e.re * p.re - e.im * p.im;
                o.im += e.re * p.im + e.im * p.re;
            }
        }
    }
    let (mut best, mut by, mut bx) = (f64::NEG_INFINITY, 0.0, 0.0);
    for i in 0..m {
        for j in 0..m {
            let mut re = 0.0;
            for &kx in &t.pass_axis {
                let (a, e) = (tmp[i * n + kx], ex[j * n + kx]);
                re += a.re * e.re - a.im * e.im;
            }
            if re > best {
                best = re;
                by = py + offs[i];
                bx = px + offs[j];
            }
        }
    }
    (by, bx)
}

/// A crop shifted by `(dy, dx)` photosites by Fourier phase (periodic:
/// only the central tile is read).
fn shift_crop(crop: &[f32], dy: f64, dx: f64) -> Vec<f32> {
    if dy == 0.0 && dx == 0.0 {
        return crop.to_vec();
    }
    let n = CROP;
    let mut x: Vec<C64> = crop
        .iter()
        .map(|v| C64 {
            re: f64::from(*v),
            im: 0.0,
        })
        .collect();
    fft2(&mut x, n, false);
    for y in 0..n {
        for xx in 0..n {
            let a = -2.0 * std::f64::consts::PI * (freq(y, n) * dy + freq(xx, n) * dx);
            let (c, s) = (a.cos(), a.sin());
            let v = x[y * n + xx];
            x[y * n + xx] = C64 {
                re: v.re * c - v.im * s,
                im: v.re * s + v.im * c,
            };
        }
    }
    fft2(&mut x, n, true);
    x.iter().map(|v| v.re as f32).collect()
}

// ------------------------------------------------------------------ the peak

/// A Gaussian through non-negative samples `e(z)`: (peak, sigma of the
/// curve, amplitude); the record's `gauss_peak` (log-parabola on samples
/// over a fifth of the largest, then Gauss-Newton).
pub fn gauss_peak(z: &[f64], e: &[f64]) -> Option<(f64, f64, f64)> {
    let max = e.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    if !(max > 0.0) || e.iter().any(|v| !v.is_finite()) {
        return None;
    }
    let pts: Vec<(f64, f64)> = z
        .iter()
        .zip(e)
        .filter(|(_, v)| **v > 0.2 * max)
        .map(|(a, b)| (*a, *b))
        .collect();
    if pts.len() < 3 {
        return None;
    }
    // Weighted least squares of log e on (1, z, z^2), weights e (numpy's
    // polyfit weights multiply the residuals).
    let zc = pts.iter().map(|p| p.0).sum::<f64>() / pts.len() as f64;
    let mut a = [[0f64; 3]; 3];
    let mut b = [0f64; 3];
    for (zz, v) in &pts {
        let w2 = v * v;
        let u = zz - zc;
        let row = [1.0, u, u * u];
        for i in 0..3 {
            for j in 0..3 {
                a[i][j] += w2 * row[i] * row[j];
            }
            b[i] += w2 * row[i] * v.ln();
        }
    }
    let c = solve3(a, b)?;
    if !(c[2] < 0.0) {
        return None;
    }
    let mut d = zc - c[1] / (2.0 * c[2]);
    let mut w = (-1.0 / (2.0 * c[2])).sqrt();
    let mut amp = (c[0] - c[1] * c[1] / (4.0 * c[2])).exp();
    for _ in 0..8 {
        let (mut jtj, mut jtr) = ([[0f64; 3]; 3], [0f64; 3]);
        for (zz, v) in z.iter().zip(e) {
            let g = (-(zz - d).powi(2) / (2.0 * w * w)).exp();
            let r = v - amp * g;
            let j = [
                g,
                amp * g * (zz - d) / (w * w),
                amp * g * (zz - d).powi(2) / (w * w * w),
            ];
            for p in 0..3 {
                for q in 0..3 {
                    jtj[p][q] += j[p] * j[q];
                }
                jtr[p] += j[p] * r;
            }
        }
        let Some(s) = solve3(jtj, jtr) else { break };
        amp += s[0];
        d += s[1];
        w = (w + s[2]).abs();
        if !(amp.is_finite() && d.is_finite() && w > 0.2) {
            return None;
        }
    }
    Some((d, w, amp))
}

fn solve3(a: [[f64; 3]; 3], b: [f64; 3]) -> Option<[f64; 3]> {
    let det = |m: [[f64; 3]; 3]| {
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    };
    let d = det(a);
    if d.abs() < 1e-300 || !d.is_finite() {
        return None;
    }
    let mut out = [0.0; 3];
    for (k, o) in out.iter_mut().enumerate() {
        let mut m = a;
        for r in 0..3 {
            m[r][k] = b[r];
        }
        *o = det(m) / d;
    }
    Some(out)
}

// ------------------------------------------------------------------ one tile

/// One tile's planes, ready to be fitted: focus positions near its depth,
/// and the cross power per ring of every pair of them.
#[derive(Clone, Debug, Serialize)]
pub struct TileFit {
    pub tile: usize,
    /// Depth (lens units) and the sigma of its energy curve (lens units).
    pub depth: f64,
    pub energy_sigma: f64,
    pub level: f64,
    /// The registration's shift slope (photosites per lens unit, y then x).
    pub shift_slope: [f64; 2],
    #[serde(skip)]
    pub near: Vec<f64>,
    /// `pairs[(i, j)]`, i < j: cross power per ring.
    #[serde(skip)]
    pub pairs: Vec<(usize, usize, [f64; RINGS])>,
    /// The tile's energy width over the band's coherent width (`sqrt 2` x
    /// energy sigma over `s` of W1): about 1 on a flat tile, above it with
    /// relief.
    pub kappa: Option<f64>,
}

/// One tile from its crops (focus order, full-resolution green, [`CROP`]
/// square each, black removed)
/// and its in-focus energy per plane. `reach` limits the planes to that
/// many either side of the depth (in planes); `None` when the depth lies
/// within four steps of the ends.
pub fn tile_fit(
    tile: usize,
    z: &[f64],
    crops: &[Vec<f32>],
    energy: &[f64],
    register_planes: bool,
) -> Option<TileFit> {
    let (depth, sigma, _) = gauss_peak(z, &energy.iter().map(|v| v.max(0.0)).collect::<Vec<_>>())?;
    let step = median_step(z)?;
    if depth < z[0] + 4.0 * step || depth > z[z.len() - 1] - 4.0 * step {
        return None;
    }
    let reach = ((REACH_SIGMAS * sigma / step).ceil() as usize).clamp(REACH_MIN, REACH_MAX);
    let near: Vec<usize> = (0..z.len())
        .filter(|&k| (z[k] - depth).abs() <= reach as f64 * step + 0.5 * step)
        .collect();
    if near.len() < 5 {
        return None;
    }
    let level = near
        .iter()
        .map(|&k| {
            let c = &crops[k];
            let mut s = 0.0;
            for j in 0..TILE {
                for i in 0..TILE {
                    s += f64::from(c[(j + MARGIN) * CROP + i + MARGIN]);
                }
            }
            s / (TILE * TILE) as f64
        })
        .sum::<f64>()
        / near.len() as f64;
    let kref = *near
        .iter()
        .min_by(|a, b| (z[**a] - depth).abs().total_cmp(&(z[**b] - depth).abs()))?;
    // Chained registration: plane i+1 onto plane i, summed from the plane
    // nearest the depth; a quadratic in focus guards the sums.
    let mut cum = vec![(0.0f64, 0.0f64); near.len()];
    if register_planes {
        // Only planes that hold the tile's detail are registered: the
        // contiguous run around the depth whose in-focus energy is at least
        // [`TRUSTED_SHARE`] of the peak. A plane of noise registers
        // anywhere, and summed into the chain it would carry every plane
        // beyond it off (and pull the guard's quadratic). The others take
        // the quadratic through the registered ones.
        let i0 = near.iter().position(|k| *k == kref)?;
        let peak = near
            .iter()
            .map(|&k| energy[k])
            .fold(f64::NEG_INFINITY, f64::max);
        let trusted = |i: usize| energy[near[i]] >= TRUSTED_SHARE * peak;
        let mut lo = i0;
        while lo > 0 && trusted(lo - 1) {
            lo -= 1;
        }
        let mut hi = i0;
        while hi + 1 < near.len() && trusted(hi + 1) {
            hi += 1;
        }
        let spectra: Vec<Vec<C64>> = near[lo..=hi]
            .iter()
            .map(|&k| window_spectrum(&crops[k], level))
            .collect();
        for i in lo..hi {
            let inc = register(&spectra[i - lo], &spectra[i + 1 - lo]);
            cum[i + 1] = (cum[i].0 + inc.0, cum[i].1 + inc.1);
        }
        let base = cum[i0];
        for c in &mut cum[lo..=hi] {
            c.0 -= base.0;
            c.1 -= base.1;
        }
        let zs: Vec<f64> = near.iter().map(|&k| z[k]).collect();
        let inside: Vec<bool> = (0..near.len()).map(|i| (lo..=hi).contains(&i)).collect();
        for axis in 0..2 {
            let v: Vec<f64> = cum
                .iter()
                .map(|c| if axis == 0 { c.0 } else { c.1 })
                .collect();
            let mut keep = inside.clone();
            // Too few registered planes for a quadratic: a line through
            // zero (fewer still: nothing moves).
            let mut fit = poly2(&zs, &v, &keep).unwrap_or([0.0, 0.0, 0.0, zs[i0]]);
            for _ in 0..2 {
                let next: Vec<bool> = (0..v.len())
                    .map(|i| inside[i] && (v[i] - eval2(&fit, zs[i])).abs() <= CHAIN_KEEP_PX)
                    .collect();
                if next.iter().filter(|k| **k).count() >= 3 {
                    keep = next;
                    if let Some(f) = poly2(&zs, &v, &keep) {
                        fit = f;
                    }
                }
            }
            for (i, c) in cum.iter_mut().enumerate() {
                let f = eval2(&fit, zs[i]);
                let val = if axis == 0 { &mut c.0 } else { &mut c.1 };
                if !inside[i] || (*val - f).abs() > CHAIN_REPLACE_PX {
                    *val = f;
                }
            }
        }
    }
    let slope = {
        let zs: Vec<f64> = near.iter().map(|&k| z[k]).collect();
        let line = |v: Vec<f64>| -> f64 {
            let (mz, mv) = (
                zs.iter().sum::<f64>() / zs.len() as f64,
                v.iter().sum::<f64>() / v.len() as f64,
            );
            let (mut sxy, mut sxx) = (0.0, 0.0);
            for (a, b) in zs.iter().zip(&v) {
                sxy += (a - mz) * (b - mv);
                sxx += (a - mz).powi(2);
            }
            sxy / sxx.max(1e-12)
        };
        [
            line(cum.iter().map(|c| c.0).collect()),
            line(cum.iter().map(|c| c.1).collect()),
        ]
    };
    let t = tables();
    // The registered planes' spectra at the rings' bins; register(ref, mov)
    // gives the shift that brings mov onto ref, so plane i is shifted by its
    // sum.
    let spectra: Vec<Vec<C64>> = near
        .iter()
        .zip(&cum)
        .map(|(&k, c)| {
            let full = window_spectrum(&shift_crop(&crops[k], c.0, c.1), level);
            t.ring_bins.iter().map(|(b, _)| full[*b]).collect()
        })
        .collect();
    let mut pairs = Vec::new();
    for i in 0..near.len() {
        for j in i + 1..near.len() {
            let mut r = [0.0; RINGS];
            for ((a, b), (_, ring)) in spectra[i].iter().zip(&spectra[j]).zip(&t.ring_bins) {
                r[*ring] += a.re * b.re + a.im * b.im;
            }
            pairs.push((i, j, r));
        }
    }
    Some(TileFit {
        tile,
        depth,
        energy_sigma: sigma,
        level,
        shift_slope: slope,
        near: near.iter().map(|&k| z[k]).collect(),
        pairs,
        kappa: None,
    })
}

fn median_step(z: &[f64]) -> Option<f64> {
    let mut g: Vec<f64> = z
        .windows(2)
        .map(|w| w[1] - w[0])
        .filter(|d| *d > 0.0)
        .collect();
    g.sort_by(f64::total_cmp);
    g.get(g.len() / 2).copied()
}

fn poly2(z: &[f64], v: &[f64], keep: &[bool]) -> Option<[f64; 4]> {
    let pts: Vec<(f64, f64)> = z
        .iter()
        .zip(v)
        .zip(keep)
        .filter(|(_, k)| **k)
        .map(|((a, b), _)| (*a, *b))
        .collect();
    if pts.len() < 3 {
        return None;
    }
    let zc = pts.iter().map(|p| p.0).sum::<f64>() / pts.len() as f64;
    let (mut a, mut b) = ([[0f64; 3]; 3], [0f64; 3]);
    for (zz, vv) in &pts {
        let u = zz - zc;
        let row = [1.0, u, u * u];
        for i in 0..3 {
            for j in 0..3 {
                a[i][j] += row[i] * row[j];
            }
            b[i] += row[i] * vv;
        }
    }
    let c = solve3(a, b)?;
    Some([c[0], c[1], c[2], zc])
}

fn eval2(c: &[f64; 4], z: f64) -> f64 {
    let u = z - c[3];
    c[0] + c[1] * u + c[2] * u * u
}

// ------------------------------------------------------------------ the fit

/// The log grid of widths, in steps: 0.6 to 160, 0.7 % apart (the
/// record's grid was 2.9 % apart: 7.09 and 7.30 planes were neighbours).
fn s_grid(step: f64) -> Vec<f64> {
    const N: usize = 800;
    (0..N)
        .map(|i| {
            step * (0.6f64.ln() + (160f64.ln() - 0.6f64.ln()) * i as f64 / (N - 1) as f64).exp()
        })
        .collect()
}

/// The coherent width (lens units) of each of `rings` summed together, from
/// the tiles' pairs: groups of pairs by tile and midpoint (within two steps
/// of the tile's depth, at least four pairs), each group's amplitude free.
pub fn fit_width(tiles: &[TileFit], rings: &[usize], step: f64) -> Option<f64> {
    let mut groups: Vec<(Vec<f64>, Vec<f64>)> = Vec::new();
    for t in tiles {
        let mut by_m: std::collections::BTreeMap<i64, (Vec<f64>, Vec<f64>)> = Default::default();
        for (i, j, r) in &t.pairs {
            let (a, b) = (t.near[*i], t.near[*j]);
            let m = 0.5 * (a + b);
            if (m - t.depth).abs() > M_WINDOW * step {
                continue;
            }
            let e = by_m.entry((2.0 * m).round() as i64).or_default();
            e.0.push(b - a);
            e.1.push(rings.iter().map(|q| r[*q]).sum());
        }
        groups.extend(by_m.into_values().filter(|g| g.0.len() >= MIN_PAIRS));
    }
    if groups.is_empty() {
        return None;
    }
    let total: f64 = groups.iter().flat_map(|g| g.1.iter()).map(|x| x * x).sum();
    if !(total > 0.0) {
        return None;
    }
    let grid = s_grid(step);
    let mut best = (f64::INFINITY, None);
    for (gi, s) in grid.iter().enumerate() {
        let mut tot = 0.0;
        for (lag, x) in &groups {
            let g: Vec<f64> = lag
                .iter()
                .map(|l| (-(l * l) / (4.0 * s * s)).exp())
                .collect();
            let gg: f64 = g.iter().map(|v| v * v).sum();
            let a = g.iter().zip(x).map(|(g, x)| g * x).sum::<f64>() / gg.max(1e-300);
            tot += g
                .iter()
                .zip(x)
                .map(|(g, x)| (x - a * g).powi(2))
                .sum::<f64>();
        }
        if tot < best.0 {
            // A best width at either end of the grid is not a measurement.
            best = (tot, (gi > 0 && gi + 1 < grid.len()).then_some(*s));
        }
    }
    best.1
}

// ------------------------------------------------------------------ a series

/// One band's result.
#[derive(Clone, Debug, Serialize)]
pub struct BandWidth {
    pub lo: f64,
    pub hi: f64,
    /// Coherent width, lens units and planes.
    pub width: Option<f64>,
    pub width_planes: Option<f64>,
    /// In-focus signal over noise, pooled over the tiles; the band carries
    /// signal when it is at least [`SIGNAL_SNR`].
    pub snr: f64,
    pub signal: bool,
}

/// What the series gives (`step.coherent` of `strehl survey`).
#[derive(Clone, Debug, Serialize)]
pub struct CoherentWidth {
    pub positions: usize,
    pub step: f64,
    pub tiles: usize,
    pub tiles_considered: usize,
    pub bands: Vec<BandWidth>,
    /// Per ring: centre (cycles/px) and width (lens units).
    pub rings: Vec<(f64, Option<f64>)>,
    /// The finest band carrying signal (index into `bands`) and its width.
    pub finest_band: Option<usize>,
    pub width: Option<f64>,
    /// The step offered: [`STEP_SHARE`] of `width`, rounded down to whole
    /// lens units (C2 spec 2).
    pub step_offered: Option<u32>,
    /// Bands with no signal (finer than the finest used).
    pub no_signal: Vec<usize>,
    /// Relief: the tiles' median `kappa` (energy width over coherent width,
    /// W1); widths from energy curves would be this much too wide.
    pub kappa_median: Option<f64>,
    pub tile_fits: Vec<TileFit>,
    pub notes: Vec<String>,
}

/// One plane of a series: focus position and RAW.
#[derive(Clone, Debug)]
pub struct Plane {
    pub focus: f64,
    pub path: PathBuf,
}

/// A [`CROP`]-square crop of a frame's green at full resolution from
/// active `(x0, y0)` (even): the green samples where the CFA has green
/// (RGGB: `x + y` odd), elsewhere the rounded mean of the four green
/// neighbours (edges clamped inside the active area). Black stays in.
pub fn green_crop(f: &strehl_raw::Frame, x0: usize, y0: usize) -> Vec<u16> {
    let (w, h) = (f.active.width, f.active.height);
    let at = |x: isize, y: isize| -> u32 {
        let x = x.clamp(0, w as isize - 1) as usize;
        let y = y.clamp(0, h as isize - 1) as usize;
        u32::from(f.sample(x, y))
    };
    let mut c = vec![0u16; CROP * CROP];
    for j in 0..CROP {
        for i in 0..CROP {
            let (x, y) = ((x0 + i) as isize, (y0 + j) as isize);
            c[j * CROP + i] = if (x + y) % 2 == 1 {
                at(x, y) as u16
            } else {
                ((at(x - 1, y) + at(x + 1, y) + at(x, y - 1) + at(x, y + 1) + 2) / 4) as u16
            };
        }
    }
    c
}

fn decode(path: &Path) -> Result<strehl_raw::Frame> {
    strehl_raw::decode(path).with_context(|| format!("decode {}", path.display()))
}

/// In-focus signal over noise per band (0.01 rings of the stillness unit,
/// by centre), at one tile of one frame: (signal, noise).
fn band_snr_parts(p: &FramePowers, t: usize, band: usize) -> (f64, f64) {
    let tp = &p.tiles[t];
    let (lo, hi) = BANDS[band];
    let (mut s, mut a) = (0.0, 0.0);
    for r in 0..tp.fine.len() {
        let f = crate::stillness::FINE_LO + (r as f64 + 0.5) * crate::stillness::FINE_WIDTH;
        if f >= lo && f < hi {
            s += tp.fine[r];
            a += tp.fine_auto[r];
        }
    }
    (s, a - s)
}

/// The coherent widths of a focus series (planes in any order; sorted by
/// focus here). `decodes` frames are decoded at once.
pub fn measure(planes: &[Plane], decodes: usize, register_planes: bool) -> Result<CoherentWidth> {
    let mut planes = planes.to_vec();
    planes.sort_by(|a, b| a.focus.total_cmp(&b.focus));
    ensure!(
        planes.len() >= 9,
        "a coherent width needs at least nine planes (got {})",
        planes.len()
    );
    let z: Vec<f64> = planes.iter().map(|p| p.focus).collect();
    let step = median_step(&z).context("the planes share one focus position")?;
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(decodes.max(1))
        .build()?;
    // Pass 1: every plane's tile powers.
    let powers: Vec<FramePowers> = pool.install(|| {
        planes
            .par_iter()
            .map(|p| Ok(frame_powers(&decode(&p.path)?, 0.0)))
            .collect::<Result<_>>()
    })?;
    let (cols, rows) = (powers[0].cols, powers[0].rows);
    ensure!(
        powers.iter().all(|p| p.cols == cols && p.rows == rows),
        "frames of different sizes"
    );
    // Candidate tiles: inside the grid's border (their crops fit), never
    // clipped, lit, in focus inside the series with a margin, clearly
    // textured; ranked by the finest band's in-focus signal.
    let mut cands: Vec<(f64, usize)> = Vec::new();
    for ty in 1..rows.saturating_sub(1) {
        for tx in 1..cols.saturating_sub(1) {
            let t = ty * cols + tx;
            if powers.iter().any(|p| p.tiles[t].clipped) {
                continue;
            }
            let e: Vec<f64> = powers
                .iter()
                .map(|p| (p.tiles[t].cross[0] + p.tiles[t].cross[1]).max(0.0))
                .collect();
            let Some((d, _, _)) = gauss_peak(&z, &e) else {
                continue;
            };
            if d < z[0] + 4.0 * step || d > z[z.len() - 1] - 4.0 * step {
                continue;
            }
            let k = (0..z.len())
                .min_by(|a, b| (z[*a] - d).abs().total_cmp(&(z[*b] - d).abs()))
                .unwrap();
            let tp = &powers[k].tiles[t];
            if tp.level < LEVEL_MIN || tp.snr(0) < TILE_SNR {
                continue;
            }
            cands.push((band_snr_parts(&powers[k], t, 2).0, t));
        }
    }
    let considered = cands.len();
    cands.sort_by(|a, b| b.0.total_cmp(&a.0));
    cands.truncate(MAX_TILES);
    let chosen: Vec<usize> = cands.iter().map(|c| c.1).collect();
    ensure!(
        !chosen.is_empty(),
        "no tile is in focus, lit and textured inside the series"
    );
    // Pass 2: the chosen tiles' crops of the full-resolution green, every
    // plane, kept as samples (u16, black still in) until a tile is fitted.
    let crops: Vec<(Vec<Vec<u16>>, f32)> = pool.install(|| {
        planes
            .par_iter()
            .map(|p| {
                let f = decode(&p.path)?;
                Ok((
                    chosen
                        .iter()
                        .map(|&t| {
                            let (tx, ty) = (t % cols, t / cols);
                            green_crop(&f, tx * TILE - MARGIN, ty * TILE - MARGIN)
                        })
                        .collect::<Vec<_>>(),
                    f.levels.black,
                ))
            })
            .collect::<Result<_>>()
    })?;
    let mut fits: Vec<TileFit> = pool.install(|| {
        chosen
            .par_iter()
            .enumerate()
            .filter_map(|(ci, &t)| {
                let c: Vec<Vec<f32>> = crops
                    .iter()
                    .map(|(plane, black)| plane[ci].iter().map(|v| f32::from(*v) - black).collect())
                    .collect();
                let e: Vec<f64> = powers
                    .iter()
                    .map(|p| p.tiles[t].cross[0] + p.tiles[t].cross[1])
                    .collect();
                tile_fit(t, &z, &c, &e, register_planes)
            })
            .collect()
    });
    drop(crops);
    let band_rings =
        |b: usize| -> Vec<usize> { (0..RINGS).filter(|r| ring_band(*r) == Some(b)).collect() };
    let rings: Vec<(f64, Option<f64>)> = (0..RINGS)
        .map(|r| (ring_centre(r), fit_width(&fits, &[r], step)))
        .collect();
    let bands: Vec<BandWidth> = (0..BANDS.len())
        .map(|b| {
            let width = fit_width(&fits, &band_rings(b), step);
            let (mut s, mut n) = (0.0, 0.0);
            for f in &fits {
                let k = (0..z.len())
                    .min_by(|a, c| (z[*a] - f.depth).abs().total_cmp(&(z[*c] - f.depth).abs()))
                    .unwrap();
                let (ss, nn) = band_snr_parts(&powers[k], f.tile, b);
                s += ss;
                n += nn;
            }
            let snr = s / n.max(1e-30);
            BandWidth {
                lo: BANDS[b].0,
                hi: BANDS[b].1,
                width,
                width_planes: width.map(|w| w / step),
                snr,
                signal: snr >= SIGNAL_SNR && width.is_some(),
            }
        })
        .collect();
    let finest_band = (0..bands.len()).rev().find(|&b| bands[b].signal);
    let width = finest_band.and_then(|b| bands[b].width);
    let no_signal: Vec<usize> = (finest_band.map_or(0, |b| b + 1)..bands.len()).collect();
    if let Some(w1) = bands[0].width {
        for f in &mut fits {
            f.kappa = Some(std::f64::consts::SQRT_2 * f.energy_sigma / w1);
        }
    }
    let mut kap: Vec<f64> = fits.iter().filter_map(|f| f.kappa).collect();
    kap.sort_by(f64::total_cmp);
    let mut notes = Vec::new();
    if !no_signal.is_empty() {
        notes.push(format!(
            "no signal in {}: the width is the next band down's",
            no_signal
                .iter()
                .map(|b| format!("{:.2}-{:.2} cycles/px", BANDS[*b].0, BANDS[*b].1))
                .collect::<Vec<_>>()
                .join(", ")
        ));
    }
    Ok(CoherentWidth {
        positions: planes.len(),
        step,
        tiles: fits.len(),
        tiles_considered: considered,
        rings,
        finest_band,
        width,
        step_offered: width.map(|w| (STEP_SHARE * w).floor().max(1.0) as u32),
        no_signal,
        kappa_median: kap.get(kap.len() / 2).copied(),
        bands,
        tile_fits: fits,
        notes,
    })
}

// ------------------------------------------------------------------ CLI

#[derive(clap::Args, Debug)]
pub struct CoherentWidthArgs {
    /// Capture runs (a stack in several folders is one series): the base
    /// groups' first members, one per focus position, or single RAWs.
    #[arg(required = true)]
    pub dirs: Vec<PathBuf>,
    /// Only every k-th position (a control: the same stack at a coarser
    /// step must read the same width).
    #[arg(long, default_value_t = 1)]
    pub every: usize,
    /// Only positions inside `<low>..<high>` (lens units).
    #[arg(long)]
    pub window: Option<String>,
    /// Do not register the planes (a control: the widths read narrower).
    #[arg(long, hide = true)]
    pub no_register: bool,
    #[arg(long, default_value_t = 4)]
    pub decodes: usize,
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
}

/// The planes of one or more runs: each base group's first member, the
/// last taken per focus position.
pub fn run_planes(dirs: &[PathBuf]) -> Result<Vec<Plane>> {
    let mut by_focus: std::collections::BTreeMap<u64, PathBuf> = Default::default();
    for dir in dirs {
        for g in crate::pixel_shift_cmd::all_groups(dir)? {
            if g.tier != crate::pixel_shift_cmd::Tier::Base {
                continue;
            }
            let (Some(target), Some(first)) = (
                g.target,
                g.files.iter().find(|f| f.member_index == 1 && f.durable),
            ) else {
                continue;
            };
            by_focus.insert(target, first.path.clone());
        }
    }
    Ok(by_focus
        .into_iter()
        .map(|(f, path)| Plane {
            focus: f as f64,
            path,
        })
        .collect())
}

pub fn run(args: &CoherentWidthArgs) -> Result<()> {
    let mut planes = run_planes(&args.dirs)?;
    if let Some(w) = &args.window {
        let (lo, hi) = w.split_once("..").context("--window <low>..<high>")?;
        let (lo, hi): (f64, f64) = (lo.trim().parse()?, hi.trim().parse()?);
        planes.retain(|p| (lo..=hi).contains(&p.focus));
    }
    let planes: Vec<Plane> = planes.into_iter().step_by(args.every.max(1)).collect();
    let r = measure(&planes, args.decodes, !args.no_register)?;
    eprintln!(
        "{} positions, step {:.1}, {} tiles of {} considered",
        r.positions, r.step, r.tiles, r.tiles_considered
    );
    for b in &r.bands {
        eprintln!(
            "band {:.2}-{:.2} cycles/px: width {} ({} planes), in-focus SNR {:.1}{}",
            b.lo,
            b.hi,
            b.width.map_or("-".into(), |w| format!("{w:.1} units")),
            b.width_planes.map_or("-".into(), |w| format!("{w:.2}")),
            b.snr,
            if b.signal { "" } else { ", no signal" }
        );
    }
    for (f, w) in &r.rings {
        eprintln!(
            "  ring {f:.2}: {}",
            w.map_or("-".into(), |w| format!("{w:.1}"))
        );
    }
    eprintln!(
        "finest band with signal: {}; step offered {}; relief kappa median {}",
        r.width.map_or("none".into(), |w| format!("{w:.1} units")),
        r.step_offered.map_or("-".into(), |s| s.to_string()),
        r.kappa_median.map_or("-".into(), |k| format!("{k:.2}"))
    );
    let text = serde_json::to_string_pretty(&r)?;
    match &args.json {
        Some(p) => {
            std::fs::write(p, text + "\n").with_context(|| format!("write {}", p.display()))?
        }
        None => println!("{text}"),
    }
    Ok(())
}

#[cfg(test)]
#[path = "coherent-width-tests.rs"]
mod tests;

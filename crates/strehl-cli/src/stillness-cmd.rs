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
//! lattices). Above 0.25 cycles/px a lattice aliases: B2 is read where the
//! lattices are valid and B3 is not used. This is the audit's
//! `lattice_powers` (`experiments/audit-2026-12-08/capture/bands.py`), the
//! estimator of `experiments/frontier-2026-12-10/rig/single.py`, ported.
//!
//! **The probe** ([`probe`]): one group at the long exposure and one at a
//! short one of the same scene. Per member, the signal summed over the tiles
//! the short exposure shows clearly (B1 signal over eight times its noise in
//! every short member, no clipped sample in any frame, a level floor) at the
//! long exposure over the same at the short: the power the motion inside
//! the long exposure removed, `M_s(T)^2`. One member suffices, so drift
//! between members does not enter. Pooled over members as a ratio of sums
//! (the estimator the record measured: the same shutter against itself read
//! 1.000 +- 0.002); a bootstrap over tiles gives its error. One Gaussian
//! blur, `M_s(f)^2 = exp(-4 pi^2 s^2 f^2)`, is fitted to the two bands with
//! each band's own spectrum as weights, and `s` reported in photosites rms.
//!
//! **Member offsets** ([`group_placement`]): where each shot of a four-shot
//! group landed against the first, by the engine's own registration
//! (`pixel_shift::Reference`, block luma Lucas-Kanade) on up to ten 512 px
//! windows of member 1 chosen for structure: the largest high-pass energy
//! over the mean level (photon noise alone gives a constant, scene structure
//! rises above it), no clipped sample in any member, at least 40 DN a site.
//! A window on the dark ground registers the sensor's fixed pattern at zero
//! shift (MEASURED by the root's `memberstack.py`, whose first window choice
//! did that); the level floor and the ranking keep such windows out
//! (`stillness-cmd-tests.rs` shows both). Each member's offset is the median
//! over the windows; its place the nearest whole photosite; the group's
//! drift is the rms of the members' displacements from their places about
//! their mean (member 1 at zero), the unit of the record's table; a member
//! whose place another member already holds has slipped a whole photosite
//! and is reported.
//!
//! **The series** ([`series`]): every group of a run at one position, one
//! member each, on one fixed set of tiles: per group the signal over the
//! series' mean (the record's furnace unit, `furnace_an.py`) and the
//! members' offsets. The stillness trace of a hold.
//!
//! How it can be fooled: (1) a scene that changes between the exposures
//! (focus creep, a moving subject) reads as blur; (2) the lamp's brightness
//! does not enter (contrast units) unless it changes inside an exposure;
//! (3) a tile set dominated by one glint; clipped tiles are left out;
//! (4) the probe sees one half-minute: a disturbance that comes later is not
//! in it.
//!
//! Read-only over the runs.

use anyhow::{Context, Result, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::path::{Path, PathBuf};
use strehl_core::pixel_shift::{self, MemberView};

use crate::aperture_check_cmd::{C64, fft};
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
/// A sample at or above this share of black-to-white is clipped.
pub const CLIP_SHARE: f32 = 0.94;
/// Tiles: B1 signal over noise at least this in every short frame.
pub const SNR_MIN: f64 = 8.0;
/// Tiles: the short frames' level at least this many DN.
pub const PROBE_LEVEL_MIN: f64 = 40.0;
/// The series' level floor (the record's `level > 300` DN at ISO 100).
pub const SERIES_LEVEL_MIN: f64 = 300.0;

/// Per frequency bin of a tile: its band and fine ring (or none), and the
/// de-phasing factor of lattice `b` against lattice `a`.
struct Spectrum {
    band: Vec<i8>,
    fine: Vec<i16>,
    dephase: Vec<C64>,
    window: Vec<f64>,
    window_sq: f64,
}

/// numpy's `fftfreq(n)[k]`.
fn freq(k: usize, n: usize) -> f64 {
    if k < n.div_ceil(2) {
        k as f64 / n as f64
    } else {
        k as f64 / n as f64 - 1.0
    }
}

impl Spectrum {
    fn new() -> Self {
        let n = TILE;
        let mut band = vec![-1i8; n * n];
        let mut fine = vec![-1i16; n * n];
        let mut dephase = vec![C64::default(); n * n];
        for y in 0..n {
            for x in 0..n {
                // Cycles per photosite: the lattice pitch is two.
                let (fy, fx) = (freq(y, n) / 2.0, freq(x, n) / 2.0);
                let fr = fy.hypot(fx);
                let axis = y.min(n - y) < 2 || x.min(n - x) < 2;
                if !axis {
                    if let Some(b) = BANDS.iter().position(|(lo, hi)| (*lo..*hi).contains(&fr)) {
                        band[y * n + x] = b as i8;
                    }
                    let r = ((fr - FINE_LO) / FINE_WIDTH).floor();
                    if (0.0..FINE as f64).contains(&r) {
                        fine[y * n + x] = r as i16;
                    }
                }
                // b's sites are (+1, -1) photosites (y, x) from a's.
                let ang = 2.0 * std::f64::consts::PI * (fy - fx);
                dephase[y * n + x] = C64 {
                    re: ang.cos(),
                    im: ang.sin(),
                };
            }
        }
        // numpy's hanning(n).
        let h: Vec<f64> = (0..n)
            .map(|k| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * k as f64 / (n as f64 - 1.0)).cos())
            .collect();
        let window: Vec<f64> = (0..n * n).map(|i| h[i / n] * h[i % n]).collect();
        let window_sq = window.iter().map(|w| w * w).sum();
        Self {
            band,
            fine,
            dephase,
            window,
            window_sq,
        }
    }
}

fn spectrum() -> &'static Spectrum {
    static S: std::sync::OnceLock<Spectrum> = std::sync::OnceLock::new();
    S.get_or_init(Spectrum::new)
}

/// 2-D FFT of an `n` x `n` row-major block (numpy's convention).
fn fft2(x: &mut [C64], n: usize) {
    for row in x.chunks_mut(n) {
        fft(row);
    }
    let mut col = vec![C64::default(); n];
    for c in 0..n {
        for r in 0..n {
            col[r] = x[r * n + c];
        }
        fft(&mut col);
        for r in 0..n {
            x[r * n + c] = col[r];
        }
    }
}

/// One tile of one frame: signal (cross) and signal plus noise (auto) per
/// band in contrast units, the signal per fine ring, the level (DN above
/// black) and whether a sample clipped.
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
}

impl TilePowers {
    /// Signal over noise in band `b` (noise floored at a tiny positive).
    pub fn snr(&self, b: usize) -> f64 {
        self.cross[b] / (self.auto[b] - self.cross[b]).max(1e-30)
    }
}

/// The powers of one tile's two lattices (`TILE` x `TILE` each, above
/// black).
pub fn tile_powers(a: &[f32], b: &[f32], clipped: bool) -> TilePowers {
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
    fft2(&mut fa, n);
    fft2(&mut fb, n);
    let mut out = TilePowers {
        fine: vec![0.0; FINE],
        fine_auto: vec![0.0; FINE],
        level: m,
        clipped,
        ..Default::default()
    };
    for i in 0..n * n {
        let (band, fine) = (s.band[i], s.fine[i]);
        if band < 0 && fine < 0 {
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
        }
        if fine >= 0 {
            out.fine[fine as usize] += c;
            out.fine_auto[fine as usize] += p;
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

/// [`FramePowers`] of a frame; `plant_blur_px` > 0 blurs both lattices by a
/// band-limited Gaussian of that sigma in photosites first (the planted
/// control, [`blur_lattice`]); the clip mask stays the captured frame's.
pub fn frame_powers(f: &strehl_raw::Frame, plant_blur_px: f64) -> FramePowers {
    let (mut a, mut b, w, h, clip) = lattices(f);
    let clipped_a: Option<Vec<bool>> = (plant_blur_px > 0.0).then(|| {
        a.iter()
            .zip(&b)
            .map(|(x, y)| *x >= clip || *y >= clip)
            .collect()
    });
    if plant_blur_px > 0.0 {
        blur_lattice(&mut a, w, h, plant_blur_px / 2.0);
        blur_lattice(&mut b, w, h, plant_blur_px / 2.0);
    }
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
                clipped |= match &clipped_a {
                    Some(c) => c[row..row + n].iter().any(|v| *v),
                    None => a[row..row + n]
                        .iter()
                        .chain(&b[row..row + n])
                        .any(|v| *v >= clip),
                };
            }
            tile_powers(&ta, &tb, clipped)
        })
        .collect();
    FramePowers { cols, rows, tiles }
}

/// The taps of a band-limited Gaussian of `sigma` samples: the inverse
/// transform of `exp(-2 pi^2 sigma^2 f^2)` over |f| < 1/2, tapered by a
/// Hann over +-`R` taps. Its transfer is the continuous Gaussian's to
/// within about 1 % below 0.4 cycles a sample (unit test); a sampled
/// Gaussian of a sub-sample sigma is nearly a delta, and a discrete
/// Gaussian's transfer departs from the continuous one toward Nyquist.
pub fn band_limited_gaussian(sigma: f64) -> Vec<f64> {
    const R: i64 = 24;
    const STEPS: usize = 4096;
    let mut k = Vec::with_capacity((2 * R + 1) as usize);
    for n in -R..=R {
        // integral over f in (-1/2, 1/2) of H(f) cos(2 pi f n), midpoint rule.
        let mut s = 0.0;
        for i in 0..STEPS {
            let f = -0.5 + (i as f64 + 0.5) / STEPS as f64;
            let h = (-2.0 * std::f64::consts::PI.powi(2) * sigma * sigma * f * f).exp();
            s += h * (2.0 * std::f64::consts::PI * f * n as f64).cos();
        }
        s /= STEPS as f64;
        let taper = 0.5 + 0.5 * (std::f64::consts::PI * n as f64 / (R as f64 + 1.0)).cos();
        k.push(s * taper);
    }
    let sum: f64 = k.iter().sum();
    k.into_iter().map(|v| v / sum).collect()
}

/// [`band_limited_gaussian`] of `sigma` lattice samples over a `w` x `h`
/// plane, separably, mirrored at the edges.
pub fn blur_lattice(p: &mut [f32], w: usize, h: usize, sigma: f64) {
    let k = band_limited_gaussian(sigma);
    let r = (k.len() / 2) as isize;
    let mirror = |i: isize, n: usize| -> usize {
        let n = n as isize;
        let mut i = i;
        while i < 0 || i >= n {
            i = if i < 0 { -i - 1 } else { 2 * n - i - 1 };
        }
        i as usize
    };
    p.par_chunks_mut(w).for_each(|row| {
        let src = row.to_vec();
        for (x, v) in row.iter_mut().enumerate() {
            *v = k
                .iter()
                .enumerate()
                .map(|(j, kv)| kv * f64::from(src[mirror(x as isize + j as isize - r, w)]))
                .sum::<f64>() as f32;
        }
    });
    let src = p.to_vec();
    p.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, v) in row.iter_mut().enumerate() {
            *v = k
                .iter()
                .enumerate()
                .map(|(j, kv)| kv * f64::from(src[mirror(y as isize + j as isize - r, h) * w + x]))
                .sum::<f64>() as f32;
        }
    });
}

// ------------------------------------------------------------------ the blur

/// The power one Gaussian blur of `s_px` photosites rms keeps at `f`
/// cycles per photosite: `exp(-4 pi^2 s^2 f^2)`.
pub fn power_kept(s_px: f64, f: f64) -> f64 {
    (-4.0 * std::f64::consts::PI.powi(2) * s_px * s_px * f * f).exp()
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
/// fine ring is `spectrum` (non-negative rings only).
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
/// fit `ratio` best, each band weighted by its error; 0 when the ratios
/// show no loss.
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

// ------------------------------------------------------------------ the probe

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
    /// Pooled over members and tiles: `M_s(T)^2` in B1 and B2, and the
    /// bootstrap error over tiles.
    pub kept: [f64; 2],
    pub kept_se: [f64; 2],
    /// The one blur that fits both bands, photosites rms, and its error
    /// (the fit repeated over the bootstrap).
    pub blur_px: f64,
    pub blur_px_se: f64,
    /// What that blur keeps of B3 (0.30-0.50 cycles/px, flat spectrum) and
    /// at 0.25, 0.35 and 0.45 cycles/px: the predicted loss in the finest
    /// band with signal, wherever R1 puts it.
    pub kept_b3_flat: f64,
    pub kept_at: Vec<[f64; 2]>,
    /// The short frames' B1 / B2 signal over noise, median over tiles (how
    /// well the probe could see).
    pub short_snr: [f64; 2],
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

/// Long over short, pooled: (B1, B2) ratio of sums over `tiles` and
/// members, and the short frames' summed fine spectrum.
fn pooled(long: &[FramePowers], short: &[FramePowers], tiles: &[usize]) -> ([f64; 2], Vec<f64>) {
    let (mut num, mut den) = ([0.0; 2], [0.0; 2]);
    let mut spec = vec![0.0; FINE];
    for (l, s) in long.iter().zip(short) {
        for &t in tiles {
            for b in 0..2 {
                num[b] += l.tiles[t].cross[b];
                den[b] += s.tiles[t].cross[b];
            }
            for (acc, v) in spec.iter_mut().zip(&s.tiles[t].fine) {
                *acc += v;
            }
        }
    }
    ([num[0] / den[0], num[1] / den[1]], spec)
}

/// The probe of `long` against `short` (member k against member k; one
/// member each is enough).
pub fn probe(long: &[FramePowers], short: &[FramePowers], level_min: f64) -> Result<Probe> {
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
    let (kept, spec) = pooled(long, short, &tiles);
    let per_member = long
        .iter()
        .zip(short)
        .map(|(l, s)| pooled(std::slice::from_ref(l), std::slice::from_ref(s), &tiles).0)
        .collect();
    // Bootstrap over tiles (fixed seed: the result is reproducible).
    let mut rng = 0x2545_f491_4f6c_dd1du64;
    let mut next = |n: usize| {
        rng ^= rng << 13;
        rng ^= rng >> 7;
        rng ^= rng << 17;
        (rng % n as u64) as usize
    };
    const BOOTS: usize = 300;
    let mut boots = Vec::with_capacity(BOOTS);
    for _ in 0..BOOTS {
        let pick: Vec<usize> = (0..tiles.len()).map(|_| tiles[next(tiles.len())]).collect();
        boots.push(pooled(long, short, &pick));
    }
    let sd = |v: &[f64]| {
        let m = v.iter().sum::<f64>() / v.len() as f64;
        (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / (v.len() as f64 - 1.0)).sqrt()
    };
    let kept_se = [0, 1].map(|b| sd(&boots.iter().map(|x| x.0[b]).collect::<Vec<_>>()));
    let blur_px = fit_blur(kept, kept_se, &spec);
    let blur_boots: Vec<f64> = boots
        .iter()
        .map(|(r, sp)| fit_blur(*r, kept_se, sp))
        .collect();
    let blur_px_se = sd(&blur_boots);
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
        members: long.len(),
        per_member,
        kept,
        kept_se,
        blur_px,
        blur_px_se,
        kept_b3_flat: num / den,
        kept_at: [0.25, 0.35, 0.45]
            .iter()
            .map(|&f| [f, power_kept(blur_px, f)])
            .collect(),
        short_snr,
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
    /// Spread (sd) of the windows' offsets.
    pub spread: [f64; 2],
    pub windows: usize,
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
        });
    }
    if !out.unmeasured {
        let places: Vec<(isize, isize)> = out
            .members
            .iter()
            .map(|m| (m.place[0] as isize, m.place[1] as isize))
            .collect();
        out.parities_covered = members.len() == 4 && pixel_shift::covers_all_parities(&places);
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
        if members.len() == 4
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
    out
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

/// Where the shots of a group landed against member 1, on member 1's
/// [`placement_windows`].
pub fn group_placement(members: &[&strehl_raw::Frame]) -> GroupPlacement {
    let windows = placement_windows(members);
    let mut p = group_placement_in(members, &windows);
    if windows.is_empty() {
        p.unmeasured = true;
    }
    p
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
}

#[derive(clap::Args, Debug)]
pub struct ProbeArgs {
    /// A run with the probe's two groups.
    pub dir: Option<PathBuf>,
    /// The long exposure's frames, by hand (repeat or list).
    #[arg(long, num_args = 1..)]
    pub long: Vec<PathBuf>,
    /// The short exposure's frames, by hand.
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

/// The report's plain-words lines.
pub fn probe_lines(r: &ProbeReport) -> Vec<String> {
    let p = &r.probe;
    let mut out = vec![format!(
        "Stillness from RAWs: the long exposure kept {:.3} of B1 and {:.3} of B2 against the short (+-{:.3} / {:.3}, {} tiles, {} member{})",
        p.kept[0],
        p.kept[1],
        p.kept_se[0],
        p.kept_se[1],
        p.tiles,
        p.members,
        if p.members == 1 { "" } else { "s" }
    )];
    out.push(format!(
        "One blur of {:.2} px rms (+-{:.2}) fits both; it keeps {:.2} of the power at 0.35 cycles/px",
        p.blur_px,
        p.blur_px_se,
        power_kept(p.blur_px, 0.35)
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
            (args.long.clone(), args.short.clone(), None, None)
        }
    };
    finish_probe(args, long, short, long_s, short_s)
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

/// Parse helper for tests and the desktop: the probe report from its JSON.
pub fn probe_from_json(v: &serde_json::Value) -> Option<(f64, f64, f64)> {
    Some((
        v["probe"]["kept"][0].as_f64()?,
        v["probe"]["kept"][1].as_f64()?,
        v["probe"]["blur_px"].as_f64()?,
    ))
}

#[cfg(test)]
#[path = "stillness-cmd-tests.rs"]
mod tests;

//! `strehl aperture-check`: which aperture gives the finest detail on this
//! subject at this magnification, from short through-focus sweeps at each
//! aperture (the owner's decision 2 of 2026-12-07; record
//! `experiments/decisions-2026-12-07/aperture.md`).
//!
//! Each arm is a run of single RAWs at one aperture over a few lens
//! positions around the same subject. Per frame, per 128 px tile, the cross
//! spectrum of the two green lattices (noise is independent between them, so
//! it does not enter the cross power in expectation) per ring of spatial
//! frequency, over the squared mean level (so the exposure does not enter):
//! survey 2's `aperture-sharpness.py`, ported. Per tile and arm, the cross
//! power of the 0.06 to 0.15 cycles/px band against focus is fitted with
//! `A exp(-(z - z0)^2 / 2 s^2)` (z0 on a 1-unit grid, s on a 2-unit grid, A
//! linear), then each ring's height at the arm's own z0 with its own width:
//! the detail each tile carries at its own best focus, which is what a stack
//! keeps of it.
//!
//! Tiles: lit (above the 40th percentile of the reference arm's brightest
//! frame) and **clean**: no green sample at the clip in any frame of any
//! arm. A tile-frame with a clipped sample left out of its fit biased the
//! butterfly's verdict from 1.29 to 1.04 (the brighter arm loses its
//! near-focus frames); MEASURED, `aperture/variants.py`. A good fit in both
//! arms compared: R^2 over 0.6, the peak one spacing inside the frames, two
//! frames each side, the width off the grid's ends.
//!
//! The control is free: the reference arm's even and odd frames are two
//! sweeps of one aperture and must read 1.00. The verdict is "could not
//! tell" when it does not, or when too few tiles are clean.
//!
//! The choice: each arm's fine-detail amplitude (0.10 to 0.25 cycles/px)
//! over the reference's, with an error from a bootstrap over tiles and a
//! delete-one jackknife over frames (lane qf-apcompare). The best is the
//! largest; any aperture within max(2 sigma, 10 %) of it ties. A tie keeps
//! the reference, the standing aperture ([`choose`]); a clear winner moves
//! the choice to the widest aperture tied with it (shorter exposure, the
//! same detail). The 10 % is the size of the biases that favour the
//! narrower aperture ([`TIE_SHARE`]).
//!
//! Read-only over the runs.

use anyhow::{Context, Result, bail, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::path::{Path, PathBuf};

use crate::survey_cmd::{Shot, code_seconds, shots};

#[derive(clap::Args, Debug)]
pub struct ApertureCheckArgs {
    /// An arm: `<f-number value>=<run folder>` (f/8 is 800). Repeat.
    #[arg(long = "arm", required = true)]
    pub arms: Vec<String>,
    /// The arm the others are compared with (its f-number value).
    #[arg(long)]
    pub reference: u64,
    /// Only an arm's frames inside this focus window:
    /// `<f-number value>=<low>..<high>`. Repeat.
    #[arg(long = "window")]
    pub windows: Vec<String>,
    /// Start an arm's tiles this many sensor px down and right (even):
    /// `<f-number value>=<dy>,<dx>`. For arms captured apart, when the
    /// subject moved between them; a calibration's arms need none.
    #[arg(long = "shift")]
    pub shifts: Vec<String>,
    /// Every k-th of an arm's frames: `<f-number value>=<k>`. For reading
    /// a stack as a short sweep.
    #[arg(long = "stride")]
    pub strides: Vec<String>,
    /// Only an arm's frames of this capture tier (`base`, or a highlight
    /// tier's name as the journal records it): `<f-number value>=<tier>`.
    /// A control: one aperture's base frames against its highlight frames
    /// (another key for the same folder) is a two-shutter placebo.
    #[arg(long = "tier", hide = true)]
    pub tiers: Vec<String>,
    /// Blur an arm's two green lattices by a Gaussian of this sigma, in
    /// lattice samples, before they are measured: `<f-number value>=<sigma>`.
    /// A planted control on real frames (review 2026-12-07 section 4): the
    /// loss read must follow the plant, and a blurred narrower arm must lose.
    #[arg(long = "plant-blur", hide = true)]
    pub plant_blurs: Vec<String>,
    /// Write the JSON here.
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
    /// Print the JSON on stdout.
    #[arg(long)]
    pub print_json: bool,
    /// Exposures decoded at once.
    #[arg(long, default_value_t = 4)]
    pub decodes: usize,
}

/// Tile edge in green-lattice samples (128 sensor px). 256 px tiles left
/// the butterfly 24 clean tiles, 128 px tiles 322 (MEASURED).
pub const TILE: usize = 64;
/// Ring edges in cycles per lattice sample (half that per sensor px).
pub const EDGES: [f64; 7] = [0.03, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50];
pub const RINGS: usize = 6;
/// The fitted band (0.06 to 0.15 cycles/px), the fine band (0.10 to 0.25)
/// and the middle band (0.03 to 0.10).
const REF_RINGS: [usize; 2] = [2, 3];
const FINE_RINGS: [usize; 3] = [3, 4, 5];
const MID_RINGS: [usize; 2] = [1, 2];
/// A green sample at or above this share of black-to-white is clipped.
const CLIP_SHARE: f32 = 0.94;
const R2_MIN: f64 = 0.6;
const S_MIN: f64 = 10.0;
/// The width grid's top at least; a third of the frames' span when that is
/// more ([`s_max`]).
const S_MAX: f64 = 80.0;
const S_STEP: f64 = 2.0;
/// Fewer tiles than this: the arm cannot be judged.
pub const MIN_TILES: usize = 12;
/// A tie: within this share or two bootstrap errors of the best, so a
/// narrower aperture is chosen only when it beats every wider one by about
/// 10 %. Review 2026-12-07 section 4: both known biases favour the narrower
/// aperture (lattice aliasing about 2 %, 128 px tiles about 5 % against 32
/// px) and the bootstrap error understates the spread between regions (the
/// rig's f/11 against f/8 read 1.008, 1.012 and 0.940 on three tile sets,
/// half the range 3.6 %): 7 % of bias and 3 % of spread. 5 % until then.
/// The butterfly's f/8 over f/5.6 (x1.21 to x1.37) is far outside it.
pub const TIE_SHARE: f64 = 0.10;
const TIE_SIGMAS: f64 = 2.0;
/// The control passes within this share or three of its errors of 1.
const CONTROL_SHARE: f64 = 0.05;
const BOOTS: usize = 400;

// --------------------------------------------------------------------- FFT

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct C64 {
    pub re: f64,
    pub im: f64,
}

impl C64 {
    fn mul(self, o: Self) -> Self {
        Self {
            re: self.re * o.re - self.im * o.im,
            im: self.re * o.im + self.im * o.re,
        }
    }
}

/// In-place radix-2 FFT, `e^{-2 pi i k n / N}` (numpy's convention); `N` a
/// power of two.
pub fn fft(x: &mut [C64]) {
    let n = x.len();
    debug_assert!(n.is_power_of_two());
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j |= bit;
        if i < j {
            x.swap(i, j);
        }
    }
    let mut len = 2;
    while len <= n {
        let ang = -2.0 * std::f64::consts::PI / len as f64;
        let w = C64 {
            re: ang.cos(),
            im: ang.sin(),
        };
        for start in (0..n).step_by(len) {
            let mut wk = C64 { re: 1.0, im: 0.0 };
            for k in 0..len / 2 {
                let a = x[start + k];
                let b = x[start + k + len / 2].mul(wk);
                x[start + k] = C64 {
                    re: a.re + b.re,
                    im: a.im + b.im,
                };
                x[start + k + len / 2] = C64 {
                    re: a.re - b.re,
                    im: a.im - b.im,
                };
                wk = wk.mul(w);
            }
        }
        len <<= 1;
    }
}

/// In-place FFT of a length `2^k` or `3 2^k` (numpy's convention); a power
/// of two is [`fft`] itself. Shared with `coherent_width` and `stillness`.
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

/// 2-D FFT of an `n` x `n` row-major block ([`fft_any`] lengths);
/// `inverse` uses the conjugate trick and scales by `1 / n^2`.
pub fn fft2_any(x: &mut [C64], n: usize, inverse: bool) {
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

/// 2-D FFT of an `n` x `n` row-major block.
fn fft2(x: &mut [C64], n: usize) {
    fft2_any(x, n, false);
}

/// numpy's `hanning(n)` as an `n` x `n` separable window, row-major.
pub fn hann2(n: usize) -> Vec<f64> {
    // 0.5 - 0.5 cos(2 pi k / (n - 1)).
    let h: Vec<f64> = (0..n)
        .map(|k| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * k as f64 / (n as f64 - 1.0)).cos())
        .collect();
    (0..n * n).map(|i| h[i / n] * h[i % n]).collect()
}

/// numpy's `fftfreq(n)[k]`.
pub fn freq(k: usize, n: usize) -> f64 {
    if k < n.div_ceil(2) {
        k as f64 / n as f64
    } else {
        k as f64 / n as f64 - 1.0
    }
}

/// Per frequency bin of a `TILE` x `TILE` block: its ring (or none: outside
/// the edges, or within one and a half bins of an axis, where banding is
/// common to both lattices) and the de-phasing factor for lattice b sitting
/// `delta` (dy, dx) lattice samples from lattice a.
pub struct Spectrum {
    ring: Vec<Option<usize>>,
    dephase: Vec<C64>,
    window: Vec<f64>,
    window_sq: f64,
}

impl Spectrum {
    pub fn new(delta: (f64, f64)) -> Self {
        let n = TILE;
        let mut ring = vec![None; n * n];
        let mut dephase = vec![C64::default(); n * n];
        for y in 0..n {
            for x in 0..n {
                let (fy, fx) = (freq(y, n), freq(x, n));
                let fr = fy.hypot(fx);
                let axis = (fy * n as f64).abs() < 1.5 || (fx * n as f64).abs() < 1.5;
                if !axis && (EDGES[0]..EDGES[RINGS]).contains(&fr) {
                    ring[y * n + x] = (0..RINGS).find(|&r| (EDGES[r]..EDGES[r + 1]).contains(&fr));
                }
                let ang = 2.0 * std::f64::consts::PI * (fy * delta.0 + fx * delta.1);
                dephase[y * n + x] = C64 {
                    re: ang.cos(),
                    im: ang.sin(),
                };
            }
        }
        let window = hann2(n);
        let window_sq = window.iter().map(|w| w * w).sum();
        Self {
            ring,
            dephase,
            window,
            window_sq,
        }
    }

    /// One tile of both lattices (`TILE` x `TILE` each, above black): the
    /// cross power per ring over the squared level, and the level.
    pub fn tile(&self, a: &[f32], b: &[f32]) -> ([f64; RINGS], f64) {
        let n = TILE;
        let m = (a.iter().chain(b).map(|v| f64::from(*v)).sum::<f64>()) / (2 * n * n) as f64;
        let load = |v: &[f32]| -> Vec<C64> {
            v.iter()
                .zip(&self.window)
                .map(|(s, w)| C64 {
                    re: (f64::from(*s) - m) * w,
                    im: 0.0,
                })
                .collect()
        };
        let (mut fa, mut fb) = (load(a), load(b));
        fft2(&mut fa, n);
        fft2(&mut fb, n);
        let mut cross = [0.0; RINGS];
        for i in 0..n * n {
            if let Some(r) = self.ring[i] {
                let conj = C64 {
                    re: fb[i].re,
                    im: -fb[i].im,
                };
                cross[r] += fa[i].mul(conj).mul(self.dephase[i]).re;
            }
        }
        let norm = self.window_sq * m.max(1e-3).powi(2);
        for c in &mut cross {
            *c /= norm;
        }
        (cross, m)
    }
}

// ------------------------------------------------------------------ frames

/// What one frame gives each tile.
#[derive(Clone, Debug, Default)]
pub struct FramePowers {
    pub focus: f64,
    pub cross: Vec<[f64; RINGS]>,
    pub level: Vec<f64>,
    pub clipped: Vec<bool>,
}

/// The tile grid of a frame's active area less `reserve` (dy, dx) sensor
/// px: columns and rows.
pub fn grid(active_width: usize, active_height: usize, reserve: (usize, usize)) -> (usize, usize) {
    (
        active_width.saturating_sub(reserve.1) / 2 / TILE,
        active_height.saturating_sub(reserve.0) / 2 / TILE,
    )
}

/// The discrete Gaussian of variance `t` (Lindeberg): `exp(-t) I_n(t)`
/// for n in -r..=r. Its transfer along an axis is exactly
/// `exp(-t (1 - cos 2 pi f))` at f cycles a sample, at any `t`, where a
/// sampled continuous Gaussian is near a delta below a sample's width.
pub fn discrete_gaussian(t: f64) -> Vec<f64> {
    let r = (4.0 * t.sqrt()).ceil() as usize + 2;
    let bessel = |n: usize| -> f64 {
        // I_n(t) by its series, with exp(-t) taken in at each term.
        let half = t / 2.0;
        let mut term = (-t).exp();
        for j in 1..=n {
            term *= half / j as f64;
        }
        let mut sum = 0.0;
        for k in 0..200 {
            sum += term;
            term *= half * half / ((k + 1) as f64 * (k + 1 + n) as f64);
            if term < 1e-18 * sum {
                break;
            }
        }
        sum
    };
    let half: Vec<f64> = (0..=r).map(bessel).collect();
    let k: Vec<f64> = (0..=2 * r).map(|i| half[i.abs_diff(r)]).collect();
    let sum: f64 = k.iter().sum();
    k.into_iter().map(|v| v / sum).collect()
}

/// A separable discrete Gaussian of `sigma` samples ([`discrete_gaussian`]
/// of variance sigma^2) over the `w` x `h` plane `p`, in place, mirrored at
/// the edges (`--plant-blur`).
pub fn gaussian_blur(p: &mut [f32], w: usize, h: usize, sigma: f64) {
    let k: Vec<f32> = discrete_gaussian(sigma * sigma)
        .into_iter()
        .map(|v| v as f32)
        .collect();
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
                .map(|(j, kv)| kv * src[mirror(x as isize + j as isize - r, w)])
                .sum();
        }
    });
    let src = p.to_vec();
    p.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, v) in row.iter_mut().enumerate() {
            *v = k
                .iter()
                .enumerate()
                .map(|(j, kv)| kv * src[mirror(y as isize + j as isize - r, h) * w + x])
                .sum();
        }
    });
}

/// The two green lattices of the active area (RGGB from the active origin:
/// a at (x 1, y 0), b at (x 0, y 1), so b sits (+0.5, -0.5) lattice samples
/// from a), tiled from `start` (dy, dx, even) over a grid that leaves
/// `reserve` (the largest start of any arm) so every arm has the same tiles.
fn frame_powers(
    f: &strehl_raw::Frame,
    focus: f64,
    spec: &Spectrum,
    start: (usize, usize),
    reserve: (usize, usize),
    blur: f64,
) -> FramePowers {
    let (ax, ay) = (f.active.x + start.1, f.active.y + start.0);
    let (cols, rows) = grid(f.active.width, f.active.height, reserve);
    let black = f.levels.black;
    let clip = CLIP_SHARE * (f.levels.white - black);
    let n = TILE;
    // The planted control's blurred lattices, whole (so tiles see the blur
    // their neighbours spread into them, as an optical one does).
    let blurred = (blur > 0.0).then(|| {
        let (w, h) = (cols * n, rows * n);
        let plane = |dx: usize, dy: usize| {
            let mut p = vec![0f32; w * h];
            p.par_chunks_mut(w).enumerate().for_each(|(ly, row)| {
                let r = &f.data[(ay + 2 * ly + dy) * f.stride + ax..];
                for (lx, v) in row.iter_mut().enumerate() {
                    *v = f32::from(r[2 * lx + dx]) - black;
                }
            });
            gaussian_blur(&mut p, w, h, blur);
            p
        };
        (plane(1, 0), plane(0, 1), w)
    });
    let tiles: Vec<([f64; RINGS], f64, bool)> = (0..cols * rows)
        .into_par_iter()
        .map(|t| {
            let (tx, ty) = (t % cols, t / cols);
            let mut a = vec![0f32; n * n];
            let mut b = vec![0f32; n * n];
            let mut clipped = false;
            for j in 0..n {
                let ly = ty * n + j;
                let ra = &f.data[(ay + 2 * ly) * f.stride + ax..];
                let rb = &f.data[(ay + 2 * ly + 1) * f.stride + ax..];
                for i in 0..n {
                    let lx = tx * n + i;
                    let va = f32::from(ra[2 * lx + 1]) - black;
                    let vb = f32::from(rb[2 * lx]) - black;
                    // The clip mask is the captured frame's, blurred or not.
                    clipped |= va >= clip || vb >= clip;
                    (a[j * n + i], b[j * n + i]) = match &blurred {
                        Some((pa, pb, w)) => (pa[ly * w + lx], pb[ly * w + lx]),
                        None => (va, vb),
                    };
                }
            }
            let (cross, level) = spec.tile(&a, &b);
            (cross, level, clipped)
        })
        .collect();
    FramePowers {
        focus,
        cross: tiles.iter().map(|t| t.0).collect(),
        level: tiles.iter().map(|t| t.1).collect(),
        clipped: tiles.iter().map(|t| t.2).collect(),
    }
}

/// One arm as read: its aperture, frames sorted by focus, and its shutter.
#[derive(Clone, Debug, Default)]
pub struct Arm {
    pub f_number: u64,
    pub frames: Vec<FramePowers>,
    pub shutter: Option<u64>,
    pub dir: Option<PathBuf>,
}

/// The arm's shots: inside the window, at the arm's commonest shutter (the
/// survey's long frames), one per focus position (the last taken).
pub fn arm_shots(all: &[Shot], window: Option<(f64, f64)>) -> Vec<Shot> {
    let inside: Vec<&Shot> = all
        .iter()
        .filter(|s| window.is_none_or(|(lo, hi)| (lo..=hi).contains(&(s.focus as f64))))
        .collect();
    let mut counts: std::collections::BTreeMap<u64, usize> = Default::default();
    for s in &inside {
        *counts.entry(s.shutter).or_default() += 1;
    }
    let Some(code) = counts
        .into_iter()
        .max_by(|a, b| {
            a.1.cmp(&b.1).then(
                code_seconds(a.0)
                    .unwrap_or(0.0)
                    .total_cmp(&code_seconds(b.0).unwrap_or(0.0)),
            )
        })
        .map(|(c, _)| c)
    else {
        return Vec::new();
    };
    let mut by_focus: std::collections::BTreeMap<u64, &Shot> = Default::default();
    for s in inside.into_iter().filter(|s| s.shutter == code) {
        match by_focus.get(&s.focus) {
            Some(prev) if prev.order > s.order => {}
            _ => {
                by_focus.insert(s.focus, s);
            }
        }
    }
    by_focus.into_values().cloned().collect()
}

/// How one arm is read: its window, stride, start, tier and planted blur.
#[derive(Clone, Debug, Default)]
struct ArmRead<'a> {
    window: Option<(f64, f64)>,
    stride: usize,
    start: (usize, usize),
    tier: Option<&'a str>,
    blur: f64,
}

fn read_arm(
    f_number: u64,
    dir: &Path,
    how: &ArmRead<'_>,
    reserve: (usize, usize),
    pool: &rayon::ThreadPool,
) -> Result<Arm> {
    let ArmRead {
        window,
        stride,
        start,
        tier,
        blur,
    } = *how;
    let (mut all, _) = shots(dir)?;
    if let Some(tier) = tier {
        all.retain(|s| s.tier == tier);
    }
    let chosen: Vec<Shot> = arm_shots(&all, window)
        .into_iter()
        .step_by(stride.max(1))
        .collect();
    ensure!(
        chosen.len() >= 5,
        "{}: {} frames at one shutter{}; five or more are needed",
        dir.display(),
        chosen.len(),
        if window.is_some() {
            " in the window"
        } else {
            ""
        }
    );
    let spec = Spectrum::new((0.5, -0.5));
    // A few decodes at once (memory), the tiles of each on every core.
    let mut frames = Vec::with_capacity(chosen.len());
    for chunk in chosen.chunks(pool.current_num_threads().max(1)) {
        let decoded: Vec<Result<strehl_raw::Frame>> = pool.install(|| {
            chunk
                .par_iter()
                .map(|s| strehl_raw::decode(&s.path).with_context(|| s.path.display().to_string()))
                .collect()
        });
        for (s, f) in chunk.iter().zip(decoded) {
            frames.push(frame_powers(
                &f?,
                s.focus as f64,
                &spec,
                start,
                reserve,
                blur,
            ));
        }
    }
    frames.sort_by(|a, b| a.focus.total_cmp(&b.focus));
    Ok(Arm {
        f_number,
        frames,
        shutter: chosen.first().map(|s| s.shutter),
        dir: Some(dir.to_path_buf()),
    })
}

// --------------------------------------------------------------------- fit

/// One tile's through-focus fit in one arm.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct TileFit {
    pub a: f64,
    pub z0: f64,
    pub s: f64,
    pub r2: f64,
    pub good: bool,
    pub rings: [f64; RINGS],
    /// Each ring's fitted width (its height is at `z0` with it).
    pub ring_s: [f64; RINGS],
}

fn s_grid(top: f64) -> impl Iterator<Item = f64> {
    (0..)
        .map(|k| S_MIN + S_STEP * f64::from(k))
        .take_while(move |s| *s <= top + 1e-9)
}

/// The width grid's top for frames at `z`: [`S_MAX`], or a third of their
/// span when that is more (lane qf-apcompare). A Gaussian a third of the
/// span wide still has frames 1.5 widths out on each side of a centred
/// peak; f/11 at the close-up (s about 80, FWHM 188 units) sat on the old
/// top and was never judged.
pub fn s_max(z: &[f64]) -> f64 {
    let (lo, hi) = z
        .iter()
        .fold((f64::MAX, f64::MIN), |(a, b), v| (a.min(*v), b.max(*v)));
    if hi > lo {
        S_MAX.max((hi - lo) / 3.0)
    } else {
        S_MAX
    }
}

/// `c` against `z`: the least-squares `A exp(-(z - z0)^2 / 2 s^2)` with A
/// positive, z0 on a 1-unit grid from 30 units outside the frames (or fixed),
/// s on the grid. Returns (A, z0, s, R^2).
pub fn gauss_fit(c: &[f64], z: &[f64], z0_fixed: Option<f64>) -> (f64, f64, f64, f64) {
    let n = c.len() as f64;
    let mean = c.iter().sum::<f64>() / n.max(1.0);
    let tot: f64 = c.iter().map(|v| (v - mean).powi(2)).sum();
    let cc: f64 = c.iter().map(|v| v * v).sum();
    let (lo, hi) = z
        .iter()
        .fold((f64::MAX, f64::MIN), |(a, b), v| (a.min(*v), b.max(*v)));
    let mut best = (f64::INFINITY, 0.0, 0.0, 0.0);
    let centres: Vec<f64> = match z0_fixed {
        Some(z0) => vec![z0],
        None => {
            let k = ((hi - lo) + 60.0).floor() as usize;
            (0..=k).map(|i| lo - 30.0 + i as f64).collect()
        }
    };
    // Lens positions and the 1-unit grid are whole units: the Gaussian at
    // each whole distance once per width, the same values as computed in
    // the loop (lane qf-apcompare: the jackknife refits every arm).
    let whole = centres.len() > 1 && z.iter().chain(&centres).all(|v| v.fract() == 0.0);
    let reach = if whole {
        (hi - lo + 32.0).max(0.0) as usize
    } else {
        0
    };
    let mut table = vec![0.0f64; reach + 1];
    for s in s_grid(s_max(z)) {
        if whole {
            for (d, t) in table.iter_mut().enumerate() {
                *t = (-(d as f64).powi(2) / (2.0 * s * s)).exp();
            }
        }
        for &z0 in &centres {
            let mut cg = 0.0;
            let mut gg = 0.0;
            for (ci, zi) in c.iter().zip(z) {
                let g = if whole {
                    table[(zi - z0).abs() as usize]
                } else {
                    (-(zi - z0).powi(2) / (2.0 * s * s)).exp()
                };
                cg += ci * g;
                gg += g * g;
            }
            if gg <= 1e-30 {
                continue;
            }
            let a = cg / gg;
            if a <= 0.0 {
                continue;
            }
            let res = cc - a * a * gg;
            if res < best.0 {
                best = (res, a, z0, s);
            }
        }
    }
    let r2 = if best.0.is_finite() {
        1.0 - best.0 / tot.max(1e-30)
    } else {
        f64::NEG_INFINITY
    };
    (best.1, best.2, best.3, r2)
}

/// Per tile, the arm's fit over `frames` (indices into the arm's frames).
pub fn fit_arm(arm: &Arm, frames: &[usize], tiles: &[usize]) -> Vec<TileFit> {
    fit_arm_with(arm, frames, tiles, None)
}

/// [`fit_arm`], each ring's width free, or held at `held`'s (placed over
/// all tiles): the jackknife's refits keep the full fit's ring widths, so a
/// frame left out tests what that frame's values carry, not a fit given a
/// gap twice the arm's spacing (where a free width finds again the narrow,
/// overshooting peak the dense arms are there to prevent).
fn fit_arm_with(
    arm: &Arm,
    frames: &[usize],
    tiles: &[usize],
    held: Option<&[TileFit]>,
) -> Vec<TileFit> {
    let z: Vec<f64> = frames.iter().map(|&i| arm.frames[i].focus).collect();
    let spacing = {
        let mut d: Vec<f64> = z
            .windows(2)
            .map(|w| w[1] - w[0])
            .filter(|d| *d > 0.0)
            .collect();
        d.sort_by(f64::total_cmp);
        d.get(d.len() / 2).copied().unwrap_or(1.0)
    };
    let (zmin, zmax) = z
        .iter()
        .fold((f64::MAX, f64::MIN), |(a, b), v| (a.min(*v), b.max(*v)));
    let top = s_max(&z);
    tiles
        .par_iter()
        .map(|&t| {
            let refc: Vec<f64> = frames
                .iter()
                .map(|&i| REF_RINGS.iter().map(|&r| arm.frames[i].cross[t][r]).sum())
                .collect();
            let (a, z0, s, r2) = gauss_fit(&refc, &z, None);
            let mut rings = [0.0; RINGS];
            let mut ring_s = [0.0; RINGS];
            for r in 0..RINGS {
                let c: Vec<f64> = frames.iter().map(|&i| arm.frames[i].cross[t][r]).collect();
                (rings[r], ring_s[r]) = match held {
                    Some(h) => (height_at(&c, &z, z0, h[t].ring_s[r]), h[t].ring_s[r]),
                    None => {
                        let (a, _, rs, _) = gauss_fit(&c, &z, Some(z0));
                        (a, rs)
                    }
                };
            }
            let below = z.iter().filter(|v| **v < z0).count();
            let above = z.iter().filter(|v| **v > z0).count();
            let good = r2 > R2_MIN
                && z0 >= zmin + spacing
                && z0 <= zmax - spacing
                && s > S_MIN
                && s < top
                && a > 0.0
                && z.len() >= 5
                && below >= 2
                && above >= 2;
            TileFit {
                a,
                z0,
                s,
                r2,
                good,
                rings,
                ring_s,
            }
        })
        .collect()
}

/// The least-squares height of `exp(-(z - z0)^2 / 2 s^2)` through `c`, at
/// least 0 ([`gauss_fit`]'s at one centre and one width).
fn height_at(c: &[f64], z: &[f64], z0: f64, s: f64) -> f64 {
    if s <= 0.0 {
        // The full fit found no positive height at any width.
        return 0.0;
    }
    let (mut cg, mut gg) = (0.0, 0.0);
    for (ci, zi) in c.iter().zip(z) {
        let g = (-(zi - z0).powi(2) / (2.0 * s * s)).exp();
        cg += ci * g;
        gg += g * g;
    }
    if gg > 1e-30 { (cg / gg).max(0.0) } else { 0.0 }
}

// ------------------------------------------------------------------ verdict

/// One arm against the reference.
#[derive(Clone, Debug, Default, Serialize, PartialEq)]
pub struct Compared {
    pub f_number: u64,
    pub tiles: usize,
    /// Amplitude of detail at best focus over the reference's, by ring.
    pub by_ring: Vec<f64>,
    pub by_ring_error: Vec<f64>,
    /// 0.10 to 0.25 cycles/px, and 0.03 to 0.10.
    pub fine: f64,
    pub fine_error: f64,
    pub mid: f64,
    pub mid_error: f64,
    /// Best focus here less best focus at the reference, lens units (the
    /// median over tiles), with its error.
    pub focus_shift: f64,
    pub focus_shift_error: f64,
    /// The width of the through-focus peak over the reference's.
    pub width_ratio: f64,
    /// Enough tiles to judge.
    pub measured: bool,
    /// Lane qf-apcompare: the error of `fine` from the frames, a
    /// delete-one-frame jackknife over this arm's frames and the
    /// reference's (each refitted on the same tiles, the focus band free,
    /// each ring's width held at the full fit's): how much the reading rests
    /// on single frames. `fine_error` stays the bootstrap over tiles.
    pub fine_error_frames: f64,
    /// Both together (`fine_error` and `fine_error_frames` in quadrature):
    /// the error the choice uses ([`Compared::error`]).
    pub fine_error_total: f64,
    /// The jackknife's readings: `fine` with each of this arm's frames left
    /// out in turn, then each of the reference's.
    pub fine_leave_one_out: Vec<f64>,
}

impl Compared {
    /// The error the choice uses: the tiles' and the frames' together.
    pub fn error(&self) -> f64 {
        self.fine_error.hypot(self.fine_error_frames)
    }
}

/// Small deterministic generator for the bootstrap.
struct Rng(u64);
impl Rng {
    fn below(&mut self, n: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 % n as u64) as usize
    }
}

fn amp(arm: &[TileFit], refs: &[TileFit], idx: &[usize], rings: &[usize]) -> f64 {
    let s = |f: &[TileFit]| {
        idx.iter()
            .map(|&i| rings.iter().map(|&r| f[i].rings[r]).sum::<f64>())
            .sum::<f64>()
    };
    (s(arm) / s(refs).max(1e-300)).max(0.0).sqrt()
}

fn sd(v: &[f64]) -> f64 {
    let m = v.iter().sum::<f64>() / v.len().max(1) as f64;
    (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / v.len().max(1) as f64).sqrt()
}

fn median(v: &mut [f64]) -> f64 {
    v.sort_by(f64::total_cmp);
    if v.is_empty() {
        return f64::NAN;
    }
    v[v.len() / 2]
}

/// `arm` against `refs` over the tiles `use_` (indices into the fits).
pub fn compare(
    f_number: u64,
    arm: &[TileFit],
    refs: &[TileFit],
    idx: &[usize],
    seed: u64,
) -> Compared {
    let n = idx.len();
    if n == 0 {
        return Compared {
            f_number,
            ..Default::default()
        };
    }
    let all: Vec<usize> = (0..RINGS).collect();
    let by_ring: Vec<f64> = all.iter().map(|&r| amp(arm, refs, idx, &[r])).collect();
    let mut rng = Rng(seed | 1);
    let mut boots_ring: Vec<Vec<f64>> = (0..RINGS).map(|_| Vec::with_capacity(BOOTS)).collect();
    let (mut boots_fine, mut boots_mid) = (Vec::with_capacity(BOOTS), Vec::with_capacity(BOOTS));
    let mut pick = vec![0usize; n];
    for _ in 0..BOOTS {
        for p in pick.iter_mut() {
            *p = idx[rng.below(n)];
        }
        for (r, b) in boots_ring.iter_mut().enumerate() {
            b.push(amp(arm, refs, &pick, &[r]));
        }
        boots_fine.push(amp(arm, refs, &pick, &FINE_RINGS));
        boots_mid.push(amp(arm, refs, &pick, &MID_RINGS));
    }
    let mut dz: Vec<f64> = idx.iter().map(|&i| arm[i].z0 - refs[i].z0).collect();
    let shift = median(&mut dz);
    let mut dev: Vec<f64> = dz.iter().map(|d| (d - shift).abs()).collect();
    let mad = median(&mut dev);
    let mut w: Vec<f64> = idx.iter().map(|&i| arm[i].s / refs[i].s).collect();
    Compared {
        f_number,
        tiles: n,
        by_ring,
        by_ring_error: boots_ring.iter().map(|b| sd(b)).collect(),
        fine: amp(arm, refs, idx, &FINE_RINGS),
        fine_error: sd(&boots_fine),
        mid: amp(arm, refs, idx, &MID_RINGS),
        mid_error: sd(&boots_mid),
        focus_shift: shift,
        focus_shift_error: 1.2533 * 1.4826 * mad / (n as f64).sqrt(),
        width_ratio: median(&mut w),
        measured: n >= MIN_TILES,
        fine_error_frames: 0.0,
        fine_error_total: sd(&boots_fine),
        fine_leave_one_out: Vec::new(),
    }
}

/// Fits of `arm` with each of `frames` left out in turn, on `tiles`
/// (placed over `ntiles`), each ring's width held at `held`'s.
fn leave_one_out(
    arm: &Arm,
    frames: &[usize],
    tiles: &[usize],
    ntiles: usize,
    held: &[TileFit],
) -> Vec<Vec<TileFit>> {
    (0..frames.len())
        .map(|k| {
            let kept: Vec<usize> = frames
                .iter()
                .enumerate()
                .filter(|(j, _)| *j != k)
                .map(|(_, &f)| f)
                .collect();
            let fits = fit_arm_with(arm, &kept, tiles, Some(held));
            let mut full = vec![TileFit::default(); ntiles];
            for (i, &t) in tiles.iter().enumerate() {
                full[t] = fits[i];
            }
            full
        })
        .collect()
}

/// The delete-one jackknife's variance of the values `v`.
fn jackknife_var(v: &[f64]) -> f64 {
    let n = v.len() as f64;
    if n < 2.0 {
        return 0.0;
    }
    let m = v.iter().sum::<f64>() / n;
    (n - 1.0) / n * v.iter().map(|x| (x - m).powi(2)).sum::<f64>()
}

/// Lane qf-apcompare: the frames' error of `fine` over `idx`: the arm's
/// frames left out one at a time (`arm_out`) against the full reference,
/// and the reference's (`ref_out`) against the full arm, the two
/// jackknife variances added; with the readings. On rig day 12's aperture
/// series it covered the miss of every sparse (old) arm and read about 0.01
/// for the dense ones, as their spread over sampling offsets.
fn frame_error(
    arm: &[TileFit],
    refs: &[TileFit],
    arm_out: &[Vec<TileFit>],
    ref_out: &[Vec<TileFit>],
    idx: &[usize],
) -> (f64, Vec<f64>) {
    let a: Vec<f64> = arm_out
        .iter()
        .map(|f| amp(f, refs, idx, &FINE_RINGS))
        .collect();
    let r: Vec<f64> = ref_out
        .iter()
        .map(|f| amp(arm, f, idx, &FINE_RINGS))
        .collect();
    let error = (jackknife_var(&a) + jackknife_var(&r)).sqrt();
    (error, a.into_iter().chain(r).collect())
}

#[derive(Clone, Debug, Default, Serialize, PartialEq)]
pub struct Control {
    pub tiles: usize,
    pub fine: f64,
    pub fine_error: f64,
    pub passed: bool,
}

#[derive(Clone, Debug, Serialize, PartialEq)]
pub struct ArmJson {
    pub f_number: u64,
    pub frames: usize,
    pub first: f64,
    pub last: f64,
    pub shutter_code: Option<u64>,
    pub dir: Option<PathBuf>,
}

#[derive(Clone, Debug, Serialize, PartialEq)]
pub struct Check {
    pub reference: u64,
    pub arms: Vec<ArmJson>,
    pub rings_cycles_per_px: Vec<[f64; 2]>,
    pub tile_px: usize,
    pub tiles: usize,
    pub lit: usize,
    pub clean: usize,
    pub control: Control,
    pub compared: Vec<Compared>,
    /// The aperture chosen, and whether it was measured or the reference
    /// kept for want of a verdict.
    pub choice: u64,
    pub verdict: &'static str,
    pub reason: String,
    pub seconds: f64,
    /// Lane qf-apcompare: the apertures within the error of the best
    /// reading (the reference among them keeps it), and whether the choice
    /// is the reference kept so.
    pub within_error: Vec<u64>,
    pub kept_within_error: bool,
}

/// "f/8" for 800.
pub fn f_label(f: u64) -> String {
    let v = f as f64 / 100.0;
    if (v - v.round()).abs() < 1e-9 {
        format!("f/{v:.0}")
    } else {
        format!("f/{v:.1}")
    }
}

/// Whether two readings (f-number, amplitude, error) lie within the error
/// of each other: max(2 sigma of both, 10 % of the larger).
fn within_error(a: (u64, f64, f64), b: (u64, f64, f64)) -> bool {
    let margin = (TIE_SIGMAS * a.2.hypot(b.2)).max(TIE_SHARE * a.1.max(b.1));
    (a.1 - b.1).abs() <= margin
}

/// The candidates: the reference (1, no error) and the measured arms with
/// their whole error ([`Compared::error`]).
fn candidates(reference: u64, compared: &[Compared]) -> Vec<(u64, f64, f64)> {
    let mut cands: Vec<(u64, f64, f64)> = vec![(reference, 1.0, 0.0)];
    cands.extend(
        compared
            .iter()
            .filter(|c| c.measured)
            .map(|c| (c.f_number, c.fine, c.error())),
    );
    cands
}

/// The apertures within the error of the best reading.
pub fn tied_with_best(reference: u64, compared: &[Compared]) -> Vec<u64> {
    let cands = candidates(reference, compared);
    let best = cands
        .iter()
        .copied()
        .max_by(|a, b| a.1.total_cmp(&b.1))
        .expect("the reference");
    let mut tied: Vec<u64> = cands
        .iter()
        .filter(|c| within_error(**c, best))
        .map(|c| c.0)
        .collect();
    tied.sort_unstable();
    tied
}

/// The choice among the reference and the measured arms. Lane
/// qf-apcompare: **within the error the standing aperture stays.** The
/// reference is the standing aperture (the pass surveys at the lens's
/// preferred one, the owner's f/8, and compares only from it), so when it
/// is within the error of the best reading it is kept: a tie never moves the
/// plan, for exposure or anything else. Only a reading clearly beyond the
/// error moves it, then as before: the widest aperture within the error of
/// the best (the same detail for less exposure). Before, the widest tied
/// aperture was chosen even over the reference, and two of rig day 12's
/// three calibrations moved the close-up to f/5.6 on a tie.
pub fn choose(reference: u64, compared: &[Compared]) -> u64 {
    let tied = tied_with_best(reference, compared);
    if tied.contains(&reference) {
        return reference;
    }
    tied.into_iter().min().unwrap_or(reference)
}

/// The whole check over arms already read.
pub fn analyse(reference: u64, arms: &[Arm]) -> Result<Check> {
    let r = arms
        .iter()
        .position(|a| a.f_number == reference)
        .context("no arm at the reference aperture")?;
    let ntiles = arms[r].frames.first().map_or(0, |f| f.cross.len());
    ensure!(ntiles > 0, "the reference arm has no tiles");
    ensure!(
        arms.iter()
            .all(|a| a.frames.iter().all(|f| f.cross.len() == ntiles)),
        "the arms' frames are not the same size"
    );
    // Lit: above the 40th percentile of the reference's brightest frame.
    let lit_level: Vec<f64> = (0..ntiles)
        .map(|t| {
            arms[r]
                .frames
                .iter()
                .map(|f| f.level[t])
                .fold(0.0, f64::max)
        })
        .collect();
    let mut sorted = lit_level.clone();
    sorted.sort_by(f64::total_cmp);
    let cut = sorted[(0.4 * (sorted.len() - 1) as f64).round() as usize];
    let lit: Vec<bool> = lit_level.iter().map(|l| *l > cut).collect();
    let clean: Vec<bool> = (0..ntiles)
        .map(|t| arms.iter().all(|a| a.frames.iter().all(|f| !f.clipped[t])))
        .collect();
    let tiles: Vec<usize> = (0..ntiles).filter(|&t| lit[t] && clean[t]).collect();
    let all_frames = |a: &Arm| (0..a.frames.len()).collect::<Vec<_>>();
    let place = |fits: Vec<TileFit>| {
        let mut full = vec![TileFit::default(); ntiles];
        for (k, &t) in tiles.iter().enumerate() {
            full[t] = fits[k];
        }
        full
    };
    let ref_fit = place(fit_arm(&arms[r], &all_frames(&arms[r]), &tiles));
    // The control: the reference's even and odd frames.
    let nref = arms[r].frames.len();
    let control = if nref >= 10 {
        let even: Vec<usize> = (0..nref).step_by(2).collect();
        let odd: Vec<usize> = (1..nref).step_by(2).collect();
        let fe = place(fit_arm(&arms[r], &even, &tiles));
        let fo = place(fit_arm(&arms[r], &odd, &tiles));
        let idx: Vec<usize> = tiles
            .iter()
            .copied()
            .filter(|&t| fe[t].good && fo[t].good)
            .collect();
        let c = compare(reference, &fo, &fe, &idx, 11);
        Control {
            tiles: c.tiles,
            fine: c.fine,
            fine_error: c.fine_error,
            passed: c.tiles >= MIN_TILES
                && (c.fine - 1.0).abs() <= (3.0 * c.fine_error).max(CONTROL_SHARE),
        }
    } else {
        Control::default()
    };
    let mut compared = Vec::new();
    let mut judged = Vec::new();
    for (k, a) in arms.iter().enumerate() {
        if k == r {
            continue;
        }
        let fit = place(fit_arm(a, &all_frames(a), &tiles));
        let idx: Vec<usize> = tiles
            .iter()
            .copied()
            .filter(|&t| ref_fit[t].good && fit[t].good)
            .collect();
        let c = compare(a.f_number, &fit, &ref_fit, &idx, 5 + k as u64);
        if c.measured {
            judged.push((compared.len(), k, fit, idx));
        }
        compared.push(c);
    }
    // Lane qf-apcompare: the frames' error, each judged arm's frames and the
    // reference's left out in turn on the tiles judged.
    if !judged.is_empty() {
        let mut union: Vec<usize> = judged.iter().flat_map(|j| j.3.iter().copied()).collect();
        union.sort_unstable();
        union.dedup();
        let ref_out = leave_one_out(&arms[r], &all_frames(&arms[r]), &union, ntiles, &ref_fit);
        for (i, k, fit, idx) in &judged {
            let arm_out = leave_one_out(&arms[*k], &all_frames(&arms[*k]), idx, ntiles, fit);
            let c = &mut compared[*i];
            (c.fine_error_frames, c.fine_leave_one_out) =
                frame_error(fit, &ref_fit, &arm_out, &ref_out, idx);
            c.fine_error_total = c.error();
        }
    }
    compared.sort_by_key(|c| c.f_number);
    let measurable = control.passed && compared.iter().any(|c| c.measured);
    let choice = if measurable {
        choose(reference, &compared)
    } else {
        reference
    };
    let within = if measurable {
        tied_with_best(reference, &compared)
    } else {
        Vec::new()
    };
    let kept_within_error = choice == reference && within.iter().any(|f| *f != reference);
    let reason = reason(reference, choice, &compared, &control);
    Ok(Check {
        reference,
        arms: arms
            .iter()
            .map(|a| ArmJson {
                f_number: a.f_number,
                frames: a.frames.len(),
                first: a.frames.first().map_or(0.0, |f| f.focus),
                last: a.frames.last().map_or(0.0, |f| f.focus),
                shutter_code: a.shutter,
                dir: a.dir.clone(),
            })
            .collect(),
        rings_cycles_per_px: (0..RINGS)
            .map(|i| [EDGES[i] / 2.0, EDGES[i + 1] / 2.0])
            .collect(),
        tile_px: 2 * TILE,
        tiles: ntiles,
        lit: lit.iter().filter(|v| **v).count(),
        clean: tiles.len(),
        control,
        compared,
        choice,
        verdict: if measurable {
            "measured"
        } else {
            "could_not_tell"
        },
        reason,
        seconds: 0.0,
        within_error: within,
        kept_within_error,
    })
}

/// The verdict in a line: "f/8: finest detail x1.30 over f/5.6; f/11 no
/// better and twice the exposure".
fn reason(reference: u64, choice: u64, compared: &[Compared], control: &Control) -> String {
    if !control.passed {
        return if control.tiles < MIN_TILES {
            format!(
                "could not tell: {} clean tiles in focus (the highlights clip); {} kept",
                control.tiles,
                f_label(reference)
            )
        } else {
            format!(
                "could not tell: two sweeps at one aperture differed by \u{d7}{:.2}; {} kept",
                control.fine,
                f_label(reference)
            )
        };
    }
    // Fine detail relative to the chosen aperture.
    let level = |f: u64| -> Option<(f64, f64)> {
        if f == reference {
            Some((1.0, 0.0))
        } else {
            compared
                .iter()
                .find(|c| c.f_number == f && c.measured)
                .map(|c| (c.fine, c.error()))
        }
    };
    if !compared.iter().any(|c| c.measured) {
        let most = compared.iter().map(|c| c.tiles).max().unwrap_or(0);
        return format!(
            "could not tell: {most} tiles in focus in both sweeps, {MIN_TILES} needed; {} kept",
            f_label(reference)
        );
    }
    let Some((chosen, chosen_error)) = level(choice) else {
        return format!(
            "{} kept: no other aperture could be judged",
            f_label(reference)
        );
    };
    let mut parts = Vec::new();
    let mut others: Vec<u64> = std::iter::once(reference)
        .chain(compared.iter().filter(|c| c.measured).map(|c| c.f_number))
        .filter(|f| *f != choice)
        .collect();
    others.sort_unstable();
    for f in others {
        let Some((v, e)) = level(f) else { continue };
        let x = chosen / v;
        // Lane qf-apcompare: the words follow the choice's own rule (the
        // whole error, `within_error`), not a fixed 10 %: rig day 12's pass 2
        // said "finest detail x1.17 over f/8" of a reading inside its error.
        let tied = within_error((choice, chosen, chosen_error), (f, v, e));
        let light = (f as f64 / choice as f64).powi(2);
        let exposure = if f > choice {
            format!(
                " and {} the exposure",
                if (light - 2.0).abs() < 0.3 {
                    "twice".to_string()
                } else {
                    format!("\u{d7}{light:.1}")
                }
            )
        } else {
            String::new()
        };
        let words = if !tied && x > 1.0 {
            format!("finest detail \u{d7}{x:.2} over {}", f_label(f))
        } else if x > 0.98 {
            // Within the error and reading no more than the choice.
            format!("{} no better{exposure}", f_label(f))
        } else if !tied {
            format!("{} \u{d7}{:.2}{exposure}", f_label(f), 1.0 / x)
        } else {
            format!(
                "{} \u{d7}{:.2}, within the error{exposure}",
                f_label(f),
                1.0 / x
            )
        };
        parts.push(words);
    }
    for c in compared.iter().filter(|c| !c.measured) {
        parts.push(format!(
            "{} not judged ({} tiles)",
            f_label(c.f_number),
            c.tiles
        ));
    }
    format!("{}: {}", f_label(choice), parts.join("; "))
}

// --------------------------------------------------------------------- run

fn parse_arm(s: &str) -> Result<(u64, PathBuf)> {
    let (f, dir) = s
        .split_once('=')
        .context("an arm is <f-number value>=<folder>")?;
    Ok((
        f.trim().parse().context("the arm's f-number value")?,
        PathBuf::from(dir),
    ))
}

fn parse_shift(s: &str) -> Result<(u64, (usize, usize))> {
    let (f, w) = s
        .split_once('=')
        .context("a shift is <f-number value>=<dy>,<dx>")?;
    let (dy, dx) = w.split_once(',').context("a shift is <dy>,<dx>")?;
    let (dy, dx): (usize, usize) = (dy.trim().parse()?, dx.trim().parse()?);
    ensure!(
        dy % 2 == 0 && dx % 2 == 0,
        "a shift keeps the colour pattern: even px"
    );
    Ok((f.trim().parse()?, (dy, dx)))
}

fn parse_window(s: &str) -> Result<(u64, (f64, f64))> {
    let (f, w) = s
        .split_once('=')
        .context("a window is <f-number value>=<low>..<high>")?;
    let (lo, hi) = w.split_once("..").context("a window is <low>..<high>")?;
    Ok((f.trim().parse()?, (lo.trim().parse()?, hi.trim().parse()?)))
}

pub fn run(args: &ApertureCheckArgs) -> Result<()> {
    let started = std::time::Instant::now();
    let windows = args
        .windows
        .iter()
        .map(|w| parse_window(w))
        .collect::<Result<Vec<_>>>()?;
    let shifts = args
        .shifts
        .iter()
        .map(|w| parse_shift(w))
        .collect::<Result<Vec<_>>>()?;
    let reserve = shifts
        .iter()
        .fold((0, 0), |r, (_, (dy, dx))| (r.0.max(*dy), r.1.max(*dx)));
    let strides = args
        .strides
        .iter()
        .map(|w| -> Result<(u64, usize)> {
            let (f, k) = w
                .split_once('=')
                .context("a stride is <f-number value>=<k>")?;
            Ok((f.trim().parse()?, k.trim().parse()?))
        })
        .collect::<Result<Vec<_>>>()?;
    let keyed = |list: &[String], what: &str| -> Result<Vec<(u64, String)>> {
        list.iter()
            .map(|w| {
                let (f, v) = w
                    .split_once('=')
                    .with_context(|| format!("a {what} is <f-number value>=<value>"))?;
                Ok((f.trim().parse()?, v.trim().to_string()))
            })
            .collect()
    };
    let tiers = keyed(&args.tiers, "tier")?;
    let blurs = keyed(&args.plant_blurs, "planted blur")?
        .into_iter()
        .map(|(f, s)| {
            let sigma: f64 = s.parse().context("a planted blur's sigma")?;
            ensure!(
                sigma.is_finite() && (0.0..=4.0).contains(&sigma),
                "a planted blur is 0 to 4 lattice samples"
            );
            Ok((f, sigma))
        })
        .collect::<Result<Vec<_>>>()?;
    let arms = args
        .arms
        .iter()
        .map(|a| parse_arm(a))
        .collect::<Result<Vec<_>>>()?;
    if !arms.iter().any(|(f, _)| *f == args.reference) {
        bail!("no --arm at the reference aperture {}", args.reference);
    }
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(args.decodes.max(1))
        .build()?;
    let mut read = Vec::new();
    for (f, dir) in &arms {
        let window = windows.iter().find(|(wf, _)| wf == f).map(|(_, w)| *w);
        let start = shifts
            .iter()
            .find(|(sf, _)| sf == f)
            .map_or((0, 0), |(_, s)| *s);
        let stride = strides
            .iter()
            .find(|(sf, _)| sf == f)
            .map_or(1, |(_, k)| *k);
        let how = ArmRead {
            window,
            stride,
            start,
            tier: tiers
                .iter()
                .find(|(tf, _)| tf == f)
                .map(|(_, t)| t.as_str()),
            blur: blurs
                .iter()
                .find(|(bf, _)| bf == f)
                .map_or(0.0, |(_, s)| *s),
        };
        read.push(read_arm(*f, dir, &how, reserve, &pool)?);
    }
    let mut check = analyse(args.reference, &read)?;
    check.seconds = started.elapsed().as_secs_f64();
    eprintln!(
        "aperture check: {} ({} clean tiles; control x{:.3}); {:.1} s",
        check.reason, check.clean, check.control.fine, check.seconds
    );
    let text = serde_json::to_vec_pretty(&check)?;
    if let Some(path) = &args.json {
        std::fs::write(path, &text)?;
    }
    if args.print_json {
        println!("{}", String::from_utf8_lossy(&text));
    }
    Ok(())
}

#[cfg(test)]
#[path = "aperture-check-cmd-tests.rs"]
mod tests;

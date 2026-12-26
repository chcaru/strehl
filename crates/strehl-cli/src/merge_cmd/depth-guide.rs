//! Depth-guided fusion for the pyramid merge (`STREHL_FUSION=depth`, default
//! off). The weights are `strehl_core::pyramid::DepthGuide`'s; this module
//! measures what they need from the stack itself, before the fold.
//!
//! # Why
//!
//! On the A7CR scarab stack the A7CR full-potential prototype's fusion
//! (`experiments/a7cr-full-potential-2026-11-14/`, arm `m1c`), run on the same
//! demosaiced single shots the shipped merge folds, read 1.05 / 1.26 / 1.26
//! times the shipped stack's fine-detail signal at 0.47-0.55 of its noise
//! (same-capture halves). The shipped merge elects per coefficient from that
//! coefficient's own noisy energy; the prototype weights every frame by its
//! measured through-focus transfer at its distance from a focus plane
//! measured once from the whole stack.
//!
//! # The measurement
//!
//! Every placed frame is gathered exactly as the fold gathers it
//! (`load_frame`: decode, warp, lateral colour), and its green luma split
//! into three bands (Gaussian differences, sigma 0-1, 1-2 and 2-4 plane px:
//! the pyramid's three finest levels). Each band's energy is averaged over
//! cells of `CELL` plane px. Per cell, the through-focus peak of the middle
//! band (the axial-colour module's log-parabola) is the focus plane, its
//! contrast the confidence; weak cells are filled by confidence-weighted
//! smoothing at growing radii. Each band has its own map.
//!
//! The transfer width is the COHERENT one (`Coherence`): in sampled tiles,
//! the band product of frames `j` apart about the tile's focus, over the
//! product of frames one apart, fitted with `exp(-(j^2 - 1) / 2 s^2)`.
//! Products of different frames carry no noise, and they include whatever
//! keeps two frames from adding up -- residual misregistration, highlight
//! walk -- which the energy curve (printed for reference) cannot see. Coarser
//! levels extrapolate the third band's width by `COARSER` per octave.
//!
//! # Measured (A7CR scarab, single-shot run, 2026-11-15)
//!
//! Odd/even half-stacks, ratios to the default merge's halves
//! (`experiments/a7cr-full-potential-2026-11-14/results.md`): finest-band
//! detail (0.25-0.40 cycles per sensor px) 0.78-0.80, its noise 0.53-0.54,
//! signal-to-noise power 2.15x; mid band 0.90-0.93. Widths scaled by
//! `STREHL_FUSION_WIDTH` trace the trade: 0.3 reads 1.03-1.06 detail at 0.85
//! noise, 0.18 reads 1.11-1.15 at 1.0. The finest sensor-scale detail lives
//! above the half-resolution planes' own bands, decorrelates between frames
//! faster than the finest band this module can measure, and so is blended
//! slightly too wide: the fusion is meant to be followed by restoration
//! that knows its transfer (`STREHL_OPTICAL_RESTORE`, `optical-restore.rs`).
//! With it, the single-shot scarab reads 1.23 / 1.06 / 0.82 the default's
//! finest detail at 0.82 / 0.70 / 0.55 its noise; with colour carry on the
//! four-shot run, 1.16-1.38x plain pixel shift's detail at 0.60-0.78x its
//! noise. Still off by default: one subject, not independently reviewed.
//!
//! # Limits
//!
//! One extra gather of every frame (about the fold's own cost). Red and blue
//! take green's weights; where their focus differs (axial colour) the blend
//! leaves a faint coloured rim at bright-on-dark edges. Refused with the GPU
//! fold, temporal energy, hard-max selection and the estimator; skipped in
//! the lateral-CA refinement preview (that pass only measures channel
//! alignment).
use super::*;
use std::sync::{Arc, RwLock};
use strehl_core::pyramid::{DepthGuide, LevelSize};

#[path = "surface-depth.rs"]
mod surface;

pub(super) const ENV: &str = "STREHL_FUSION";
/// Experiment-only multiplier on every measured transfer width.
pub(super) const WIDTH_ENV: &str = "STREHL_FUSION_WIDTH";
/// Cell edge of the depth map, plane px.
const CELL: usize = 8;
/// Weights below this transfer are zero (the prototype's floor).
const FLOOR: f32 = 0.3;
/// Width growth per octave past the third band.
const COARSER: f32 = 1.25;
/// Cells with a peak contrast below this do not inform the depth map or the
/// widths.
const MIN_CONTRAST: f64 = 1.0;

/// Lane restore-short (2026-12-14): `STREHL_DEPTH_PEAK_FOCUS`, `on` or `off`
/// (default). `on`: in a stack whose focus step is coarser than
/// [`PEAK_REF_STEP`] lens units, the focus-peak test smooths and counts its
/// run in focus distance, not frames ([`axial_colour::peak_scaled`]); at that
/// step or finer it is today's test, unchanged. MEASURED on night 5's beetle
/// (lane record): cells that keep 2 frames of travel at steps 18 to 36 still
/// show a peak (94 to 96 %) but fall under the planner's contrast of 5,
/// because the smoothing and the sampling, both counted in frames, lower the
/// peak at a coarse step.
pub(super) const PEAK_FOCUS_ENV: &str = "STREHL_DEPTH_PEAK_FOCUS";
/// The step, lens units, at and below which the peak test is today's: the
/// coarsest step of the standing masters (the product stack, B7: 20; E1 15;
/// the owner's stacks 6 to 8).
pub(super) const PEAK_REF_STEP: f64 = 20.0;

/// The capture's planes and focus step (median spacing of the manifest's
/// focus positions), recorded when the render starts.
static FOCUS_STEP: std::sync::Mutex<Option<(usize, f64)>> = std::sync::Mutex::new(None);

/// Record the capture's plane count and focus step (`manifest.json`), for
/// [`PEAK_FOCUS_ENV`]; checks the switch's value.
pub(super) fn set_focus_step(dir: &std::path::Path) -> Result<()> {
    peak_focus_on()?;
    let step = std::fs::read_to_string(dir.join("manifest.json"))
        .ok()
        .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok())
        .and_then(|v| {
            let f: Vec<f64> = v
                .get("focus_positions")?
                .as_array()?
                .iter()
                .filter_map(serde_json::Value::as_f64)
                .collect();
            focus_step(&f).map(|s| (f.len(), s))
        });
    *FOCUS_STEP.lock().unwrap_or_else(|e| e.into_inner()) = step;
    Ok(())
}

/// The median spacing of `focus` (lens units), if it has two or more.
fn focus_step(focus: &[f64]) -> Option<f64> {
    let mut d: Vec<f64> = focus.windows(2).map(|w| (w[1] - w[0]).abs()).collect();
    if d.is_empty() {
        return None;
    }
    d.sort_by(f64::total_cmp);
    let s = d[d.len() / 2];
    (s > 0.0).then_some(s)
}

fn peak_focus_on() -> Result<bool> {
    match std::env::var(PEAK_FOCUS_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(PEAK_FOCUS_ENV),
        Ok(v) => match v.trim() {
            "" | "off" => Ok(false),
            "on" => Ok(true),
            other => anyhow::bail!("{PEAK_FOCUS_ENV}={other:?} is not on or off"),
        },
    }
}

/// [`PEAK_REF_STEP`] over the step, when [`PEAK_FOCUS_ENV`] is on, the
/// curve's frames are the capture's planes and the step is coarser than the
/// reference; `None` (today's test) otherwise.
fn peak_scale(frames: usize) -> Result<Option<f64>> {
    if !peak_focus_on()? {
        return Ok(None);
    }
    let step = *FOCUS_STEP.lock().unwrap_or_else(|e| e.into_inner());
    Ok(scale_for(frames, step))
}

fn scale_for(frames: usize, step: Option<(usize, f64)>) -> Option<f64> {
    let (planes, step) = step?;
    (planes == frames && step > PEAK_REF_STEP).then(|| PEAK_REF_STEP / step)
}
/// Coherence sampling: tiles of this edge (plane px), every `COH_STRIDE`-th
/// tile in each direction, frame pairs up to `MAX_LAG` apart.
const COH_TILE: usize = 64;
const COH_STRIDE: usize = 3;
const MAX_LAG: usize = 12;

fn requested_mode() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "" | "0" | "off" | "election" => Ok(false),
            "depth" | "prior" | "surface" => Ok(true),
            // Calibrated fusion (`fusion_calibrated`): its first pass is the
            // plain election, its second the fusion.
            "calibrated" => Ok(!fusion_calibrated::election_pass()),
            other => {
                anyhow::bail!("{ENV}={other:?} is not off, depth, prior, surface or calibrated")
            }
        },
    }
}

/// The surface prior (specular-subject plan GS2): `STREHL_FUSION=prior`
/// measures the same depth map as `depth` but keeps the merge's election,
/// multiplying each frame's weights by its closeness to the surface
/// ([`DepthGuide::into_prior`]), with each level's width capped at
/// [`PRIOR_CAP`] frames.
fn prior_requested() -> bool {
    std::env::var(ENV).is_ok_and(|v| matches!(v.trim(), "prior" | "surface"))
}

/// GS1 (`STREHL_FUSION=surface`): the prior on the surface depth map
/// ([`surface`]), with its uncertainty, in place of the per-band peak maps.
fn surface_requested() -> bool {
    std::env::var(ENV).is_ok_and(|v| v.trim() == "surface")
}

/// The prior's widest window, frames: a coarse level's own transfer width
/// (17 to 27 frames on the green scarab) is what lets a far plane's veil in.
const PRIOR_CAP: f32 = 6.0;
/// Experiment: `STREHL_FUSION_PRIOR_CAP=f` sets [`PRIOR_CAP`] (1 to 30 frames).
pub(super) const PRIOR_CAP_ENV: &str = "STREHL_FUSION_PRIOR_CAP";

fn prior_cap() -> Result<f32> {
    match std::env::var(PRIOR_CAP_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(PRIOR_CAP),
        Err(e) => Err(e).context(PRIOR_CAP_ENV),
        Ok(v) => {
            let f: f32 = v
                .trim()
                .parse()
                .with_context(|| format!("{PRIOR_CAP_ENV}={v:?}"))?;
            ensure!((1.0..=30.0).contains(&f), "{PRIOR_CAP_ENV} must be 1 to 30");
            Ok(f)
        }
    }
}

/// Whether the operator asked for depth-guided fusion.
pub(super) fn requested() -> Result<bool> {
    requested_mode()
}

/// Experiment control: `election` leaves levels past the three measured
/// ones to the merge's own election; `guide` (the default) guides them all.
pub(super) const COARSE_ENV: &str = "STREHL_FUSION_COARSE";

fn coarse_election() -> Result<bool> {
    match std::env::var(COARSE_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(COARSE_ENV),
        Ok(v) => match v.trim() {
            "" | "guide" => Ok(false),
            "election" => Ok(true),
            other => anyhow::bail!("{COARSE_ENV}={other:?} is not guide or election"),
        },
    }
}

fn width_scale() -> Result<f32> {
    match std::env::var(WIDTH_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(1.0),
        Err(e) => Err(e).context(WIDTH_ENV),
        Ok(v) => {
            let s: f32 = v
                .trim()
                .parse()
                .with_context(|| format!("{WIDTH_ENV}={v:?}"))?;
            ensure!(s.is_finite() && s > 0.0, "{WIDTH_ENV} must be positive");
            Ok(s)
        }
    }
}

static ACTIVE: RwLock<Option<Arc<DepthGuide>>> = RwLock::new(None);

/// The installed guide, if this render uses one.
pub(super) fn active() -> Option<Arc<DepthGuide>> {
    ACTIVE.read().unwrap_or_else(|e| e.into_inner()).clone()
}

/// Clears the installed guide when the render ends, however it ends.
pub(super) struct Installed;

impl Drop for Installed {
    fn drop(&mut self) {
        *ACTIVE.write().unwrap_or_else(|e| e.into_inner()) = None;
    }
}

/// The three band images of one luma plane (Gaussian differences, sigma 0-1,
/// 1-2 and 2-4 plane px).
fn band_images(luma: &[f32], w: usize, h: usize) -> [Vec<f32>; 3] {
    let [d0, d1, g2] = two_band_images(luma, w, h);
    let g4 = axial_colour::blur(&g2, w, h, 12f64.sqrt());
    [d0, d1, difference(&g2, &g4)]
}

fn difference(a: &[f32], b: &[f32]) -> Vec<f32> {
    a.par_iter().zip(b).map(|(a, b)| a - b).collect()
}

/// The first two of [`band_images`] (the only ones the optical restoration's
/// tile plan reads), and the sigma-2 blur the third would start from.
fn two_band_images(luma: &[f32], w: usize, h: usize) -> [Vec<f32>; 3] {
    let g1 = axial_colour::blur(luma, w, h, 1.0);
    let g2 = axial_colour::blur(&g1, w, h, 3f64.sqrt());
    [difference(luma, &g1), difference(&g1, &g2), g2]
}

/// Band energies per cell: `[band][cell]`.
fn cell_energy(bands: &[Vec<f32>; 3], w: usize, h: usize) -> [Vec<f32>; 3] {
    let [a, b, c] = bands;
    [
        cell_energy_of(a, w, h),
        cell_energy_of(b, w, h),
        cell_energy_of(c, w, h),
    ]
}

/// One band image's mean square per `CELL x CELL` cell.
fn cell_energy_of(band: &[f32], w: usize, h: usize) -> Vec<f32> {
    let (cw, ch) = (w / CELL, h / CELL);
    let pool = |a: &[f32]| -> Vec<f32> {
        (0..cw * ch)
            .into_par_iter()
            .map(|c| {
                let (cy, cx) = (c / cw, c % cw);
                let mut s = 0f64;
                for y in cy * CELL..(cy + 1) * CELL {
                    let o = y * w + cx * CELL;
                    for v in &a[o..o + CELL] {
                        let d = f64::from(*v);
                        s += d * d;
                    }
                }
                (s / (CELL * CELL) as f64) as f32
            })
            .collect()
    };
    pool(band)
}

/// The coherent through-focus transfer, measured: in sampled tiles, the band
/// product of every pair of frames up to `MAX_LAG` apart. Different frames
/// carry independent noise, so these products are noise-free estimates of the
/// coefficients' common part -- what a matched filter can actually use --
/// including any residual misregistration between the two frames, which an
/// energy curve cannot see (the prototype's `coherence.py`).
struct Coherence {
    /// Tile origins, plane px.
    tiles: Vec<(usize, usize)>,
    /// The last `MAX_LAG` placed frames: index and band samples, tile by tile.
    ring: std::collections::VecDeque<(usize, [Vec<f32>; 3])>,
    /// `[band][tile][frame][lag - 1]`: sum of band products of frame `k` and
    /// `k + lag` over the tile; NaN where a frame was refused.
    sums: Vec<f64>,
    frames: usize,
}

impl Coherence {
    fn new(w: usize, h: usize, frames: usize) -> Self {
        let tiles: Vec<(usize, usize)> = (0..h / COH_TILE)
            .step_by(COH_STRIDE)
            .flat_map(|ty| {
                (0..w / COH_TILE)
                    .step_by(COH_STRIDE)
                    .map(move |tx| (tx * COH_TILE, ty * COH_TILE))
            })
            .collect();
        let sums = vec![f64::NAN; 3 * tiles.len() * frames * MAX_LAG];
        Self {
            tiles,
            ring: std::collections::VecDeque::new(),
            sums,
            frames,
        }
    }

    fn at(&self, b: usize, t: usize, k: usize, lag: usize) -> usize {
        ((b * self.tiles.len() + t) * self.frames + k) * MAX_LAG + lag - 1
    }

    fn add(&mut self, index: usize, bands: &[Vec<f32>; 3], w: usize) {
        let n = COH_TILE * COH_TILE;
        let samples: [Vec<f32>; 3] = std::array::from_fn(|b| {
            let mut v = Vec::with_capacity(self.tiles.len() * n);
            for &(x0, y0) in &self.tiles {
                for y in y0..y0 + COH_TILE {
                    v.extend_from_slice(&bands[b][y * w + x0..y * w + x0 + COH_TILE]);
                }
            }
            v
        });
        while self.ring.front().is_some_and(|(k, _)| index - k > MAX_LAG) {
            self.ring.pop_front();
        }
        for (k, old) in &self.ring {
            let lag = index - k;
            for b in 0..3 {
                let products: Vec<f64> = (0..self.tiles.len())
                    .into_par_iter()
                    .map(|t| {
                        samples[b][t * n..(t + 1) * n]
                            .iter()
                            .zip(&old[b][t * n..(t + 1) * n])
                            .map(|(a, c)| f64::from(*a) * f64::from(*c))
                            .sum()
                    })
                    .collect();
                for (t, p) in products.into_iter().enumerate() {
                    let i = self.at(b, t, *k, lag);
                    self.sums[i] = p;
                }
            }
        }
        self.ring.push_back((index, samples));
    }

    /// Band `b`'s coherent width in frames, from tiles whose focus (by the
    /// band's depth map) lies at least `MAX_LAG` frames inside the stack:
    /// per tile, the product at lag `j` about its focus frame (the mean of
    /// the pair starting there and the pair ending there) over the product
    /// at lag 1; the median over tiles; and `r(j) = exp(-(j^2 - 1) / 2 s^2)`
    /// fitted. Also returns the median ratios at lags 2, 4 and 8 and the
    /// number of tiles used.
    fn width(
        &self,
        b: usize,
        depth: &[f32],
        cw: usize,
        ok: &[bool],
    ) -> (Option<f64>, [f64; 3], usize) {
        let per = COH_TILE / CELL;
        let mut by_lag: Vec<Vec<f64>> = vec![Vec::new(); MAX_LAG + 1];
        let mut used = 0usize;
        for (t, &(x0, y0)) in self.tiles.iter().enumerate() {
            let (cx0, cy0) = (x0 / CELL, y0 / CELL);
            let mut d = Vec::with_capacity(per * per);
            let mut good = 0usize;
            for cy in cy0..cy0 + per {
                for cx in cx0..cx0 + per {
                    d.push(f64::from(depth[cy * cw + cx]));
                    good += usize::from(ok[cy * cw + cx]);
                }
            }
            if good * 5 < per * per * 4 {
                continue;
            }
            let k0 = median(&mut d).unwrap_or(0.0).round() as usize;
            if k0 < MAX_LAG || k0 + MAX_LAG >= self.frames {
                continue;
            }
            let c = |j: usize| -> Option<f64> {
                let f = self.sums[self.at(b, t, k0, j)];
                let r = self.sums[self.at(b, t, k0 - j, j)];
                match (f.is_finite(), r.is_finite()) {
                    (true, true) => Some(0.5 * (f + r)),
                    (true, false) => Some(f),
                    (false, true) => Some(r),
                    _ => None,
                }
            };
            let Some(c1) = c(1).filter(|c1| *c1 > 0.0) else {
                continue;
            };
            used += 1;
            for (j, slot) in by_lag.iter_mut().enumerate().skip(1) {
                if let Some(cj) = c(j) {
                    slot.push(cj / c1);
                }
            }
        }
        let r: Vec<Option<f64>> = by_lag.iter_mut().map(|v| median(v)).collect();
        let (mut num, mut den) = (0f64, 0f64);
        for (j, rj) in r.iter().enumerate().skip(2) {
            if let Some(rj) = rj.filter(|v| *v > 0.1 && *v < 0.98) {
                let x = (j * j - 1) as f64;
                num += x * x;
                den += 2.0 * x * (-rj.ln());
            }
        }
        let pick = |j: usize| r[j].unwrap_or(f64::NAN);
        (
            (den > 0.0 && used >= 8).then(|| (num / den).sqrt()),
            [pick(2), pick(4), pick(8)],
            used,
        )
    }
}

/// Confidence-weighted smoothing of `v` (Gaussian, `sigma` cells) where
/// `c > 0`; returns the smoothed value and its support.
fn normalised(v: &[f64], c: &[f64], w: usize, h: usize, sigma: f64) -> (Vec<f64>, Vec<f64>) {
    let num: Vec<f32> = v.iter().zip(c).map(|(v, c)| (v * c) as f32).collect();
    let den: Vec<f32> = c.iter().map(|c| *c as f32).collect();
    let n = axial_colour::blur(&num, w, h, sigma);
    let d = axial_colour::blur(&den, w, h, sigma);
    (
        n.iter()
            .zip(&d)
            .map(|(n, d)| f64::from(*n) / f64::from(*d).max(1e-12))
            .collect(),
        d.iter().map(|d| f64::from(*d)).collect(),
    )
}

/// Gaussian width `s` of a normalised amplitude curve `a(j)`, from
/// `ln a = -j^2 / (2 s^2)` over the offsets where `a` is informative.
fn gaussian_width(a: &[(i32, f64)]) -> Option<f64> {
    let (mut num, mut den) = (0f64, 0f64);
    for &(j, v) in a {
        if j != 0 && v > 0.15 && v < 0.98 {
            let j2 = f64::from(j * j);
            num += j2 * (-v.ln());
            den += j2 * j2;
        }
    }
    (den > 0.0 && num > 0.0).then(|| (den / (2.0 * num)).sqrt())
}

fn median(v: &mut [f64]) -> Option<f64> {
    if v.is_empty() {
        return None;
    }
    v.sort_by(f64::total_cmp);
    Some(v[v.len() / 2])
}

/// Measure and install, when `STREHL_FUSION=depth`. Prints the measurement.
#[allow(clippy::too_many_arguments)]
pub(super) fn install_if_requested(
    source: &impl PyramidFrameSource,
    frames: usize,
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    bands: usize,
    noise: &NoiseModel,
) -> Result<Option<Installed>> {
    // Optical restoration reads its in-focus tiles and reference frames from
    // the same measurement, so it runs for that too.
    let fusion = requested()?;
    if !(fusion || optical_restore::active()) || ca_refine::preview_active() {
        return Ok(None);
    }
    let scale = width_scale()?;
    let started = Instant::now();
    let g = domain.analysis();
    let (w, h) = (g.width, g.height);
    let (cw, ch) = (w / CELL, h / CELL);
    ensure!(
        cw >= 4 && ch >= 4,
        "{ENV}=depth: the frame is too small for a depth map"
    );
    let cells = cw * ch;
    // energy[band][frame * cells + cell]; NaN for a frame the alignment refused.
    let mut energy = [
        vec![f32::NAN; frames * cells],
        vec![f32::NAN; frames * cells],
        vec![f32::NAN; frames * cells],
    ];
    let mut scratch = WarpScratch::new(domain.full);
    let mut planes: Vec<Vec<f32>> = (0..BAND_PLANES).map(|_| vec![0.0; g.pixels()]).collect();
    let mut luma = vec![0.0; g.pixels()];
    let mut placed = 0usize;
    let mut placed_frames = vec![false; frames];
    let mut coherence = Coherence::new(w, h, frames);
    let mut surface_acc = (fusion && surface_requested())
        .then(|| surface::Accum::new(cw, ch, frames, noise, levels, w, h));
    for i in 0..frames {
        let ok = load_frame(
            source,
            i,
            domain,
            levels,
            warps,
            None,
            &mut scratch,
            None,
            &mut planes,
            &mut luma,
        )
        .with_context(|| format!("{ENV}=depth: gathering frame {i}"))?;
        if !ok {
            continue;
        }
        placed += 1;
        placed_frames[i] = true;
        let images = band_images(&luma, w, h);
        for (b, e) in cell_energy(&images, w, h).into_iter().enumerate() {
            energy[b][i * cells..(i + 1) * cells].copy_from_slice(&e);
        }
        coherence.add(i, &images, w);
        if let Some(acc) = surface_acc.as_mut() {
            acc.add(i, &luma, w, h);
        }
    }
    let Analysis {
        fits,
        valid,
        depths,
        conf0,
    } = analyse(&energy, &placed_frames, cells, cw, ch)?;
    let band_curve = |b: usize, c: usize| curve(&energy[b], frames, cells, c);
    if optical_restore::active() {
        plan_restoration(&fits, &depths, &placed_frames, w, h, cw)?;
    }
    if !fusion {
        eprintln!(
            "depth map       : measured for the optical restoration's in-focus tiles ({cw} x {ch}              cells of {CELL} plane px from {placed} placed frames, {:.1} s); fusion off",
            started.elapsed().as_secs_f64()
        );
        return Ok(None);
    }
    let surface = surface_acc.map(surface::Accum::finish);
    fusion_guide(
        &fits,
        &valid,
        &depths,
        &conf0,
        &band_curve,
        &coherence,
        surface.as_ref(),
        FusionShape {
            frames,
            cells,
            cw,
            ch,
            w,
            h,
            bands,
            placed,
            scale,
            started,
        },
    )
}

/// Band `b`'s energy curve over the frames at cell `c`. A refused frame
/// takes its nearest placed neighbour's value, so the curve stays defined;
/// the peak fit smooths across it.
fn curve(energy: &[f32], frames: usize, cells: usize, c: usize) -> Vec<f64> {
    let raw: Vec<Option<f64>> = (0..frames)
        .map(|k| {
            let v = energy[k * cells + c];
            v.is_finite().then_some(f64::from(v))
        })
        .collect();
    (0..frames)
        .map(|k| {
            raw[k].unwrap_or_else(|| {
                (1..frames)
                    .find_map(|d| {
                        raw.get(k.wrapping_sub(d))
                            .copied()
                            .flatten()
                            .or_else(|| raw.get(k + d).copied().flatten())
                    })
                    .unwrap_or(0.0)
            })
        })
        .collect()
}

/// What the depth measurement derives from the band energies, per band.
struct Analysis {
    /// Per band and cell: the focus plane and its contrast, where confident.
    fits: Vec<Vec<Option<(f64, f64)>>>,
    /// Per band: cells with a peak.
    valid: Vec<usize>,
    /// Per band: the filled focus-plane map.
    depths: Vec<Vec<f32>>,
    /// Band 0's peak confidence per cell.
    conf0: Vec<f32>,
}

/// The depth maps from `energy[band][frame * cells + cell]` (NaN for a frame
/// the alignment refused). Shared by the pre-pass and the measurement taken
/// during the fold, which differ only in how many bands they keep: every band
/// is derived from its own energies alone.
fn analyse(
    energy: &[Vec<f32>],
    placed_frames: &[bool],
    cells: usize,
    cw: usize,
    ch: usize,
) -> Result<Analysis> {
    let frames = placed_frames.len();
    let placed = placed_frames.iter().filter(|p| **p).count();
    ensure!(
        placed >= 7,
        "{ENV}=depth: {placed} placed frames; a depth map needs at least 7"
    );
    // Per band and cell: focus plane and confidence. Each band gets its own
    // map: on the A7CR scarab stack single-frame renders are sharpest about
    // 4.5 frames after the plane the 2-4 sensor px band peaks at (spherical
    // aberration focuses fine detail elsewhere), so one map from a coarser
    // band put the finest band's weights on defocused frames (2026-11-15).
    // Lane restore-short (`PEAK_FOCUS_ENV`): the peak test in focus distance
    // for a step coarser than `PEAK_REF_STEP`; otherwise today's.
    let scale = peak_scale(frames)?;
    if let Some(q) = scale {
        eprintln!(
            "depth map       : {PEAK_FOCUS_ENV}=on: the focus-peak test smoothed and counted in focus \
             distance (reference step {PEAK_REF_STEP:.0} units over this stack's {:.1}; \
             smoothing {:.3} of a frame squared, run at least {} intervals)",
            PEAK_REF_STEP / q,
            q * q,
            ((3.0 * q).round() as usize).max(2)
        );
    }
    let fits: Vec<Vec<Option<(f64, f64)>>> = energy
        .iter()
        .map(|e| {
            (0..cells)
                .into_par_iter()
                .map(|c| {
                    let k = curve(e, frames, cells, c);
                    match scale {
                        None => axial_colour::peak(&k),
                        Some(q) => axial_colour::peak_scaled(&k, q),
                    }
                    .filter(|(_, con)| *con >= MIN_CONTRAST)
                })
                .collect()
        })
        .collect();
    // Lane restore-short diagnostic (`PEAK_WIDTHS_ENV`): the finest band's
    // smoothed curve's width over 30 % of its peak, per cell with a peak.
    if let Some(path) = std::env::var_os(PEAK_WIDTHS_ENV) {
        write_peak_widths(
            std::path::Path::new(&path),
            &energy[0],
            frames,
            cells,
            cw,
            ch,
            &fits[0],
        )?;
    }
    let valid: Vec<usize> = fits
        .iter()
        .map(|f| f.iter().filter(|f| f.is_some()).count())
        .collect();
    ensure!(
        valid[1] > cells / 50,
        "{ENV}=depth: only {} of {cells} cells show a focus peak; this stack has no usable depth",
        valid[1]
    );
    let mut depths: Vec<Vec<f32>> = Vec::new();
    let mut conf0: Vec<f32> = Vec::new();
    for f in &fits {
        let d0: Vec<f64> = f.iter().map(|f| f.map_or(0.0, |f| f.0)).collect();
        let c0: Vec<f64> = f.iter().map(|f| f.map_or(0.0, |f| f.1.min(50.0))).collect();
        // Fill: the finest smoothing whose support reaches 5 % of the most
        // confident cell's, else coarser.
        let mut depth = vec![f64::NAN; cells];
        let full = c0.iter().copied().fold(0.0, f64::max).max(1e-9);
        for sigma in [1.5, 4.0, 12.0, 40.0] {
            let (v, s) = normalised(&d0, &c0, cw, ch, sigma);
            for i in 0..cells {
                if depth[i].is_nan() && s[i] >= 0.05 * full {
                    depth[i] = v[i];
                }
            }
        }
        let mut known: Vec<f64> = depth.iter().copied().filter(|d| d.is_finite()).collect();
        let fallback = median(&mut known).unwrap_or((frames - 1) as f64 / 2.0);
        if conf0.is_empty() {
            conf0 = c0.iter().map(|c| *c as f32).collect();
        }
        depths.push(
            depth
                .iter()
                .map(|d| {
                    let d = if d.is_finite() { *d } else { fallback };
                    d.clamp(0.0, (frames - 1) as f64) as f32
                })
                .collect(),
        );
    }
    Ok(Analysis {
        fits,
        valid,
        depths,
        conf0,
    })
}

/// Lane restore-short: `STREHL_DEPTH_PEAK_WIDTHS=<path>`, a diagnostic that
/// changes no render: for every cell where the finest band's focus-peak test
/// ([`axial_colour::peak`] as it ran) found a peak, the width of the curve as
/// that test smooths it (two passes of [1 2 1] / 4 over frames) over 30 % of
/// its peak above its floor, in frames, interpolated at both crossings; NaN
/// elsewhere. Written as little-endian f32, `ch` rows of `cw`, with a JSON
/// sidecar (`<path>.json`: cells, frames, the capture's focus step).
pub(super) const PEAK_WIDTHS_ENV: &str = "STREHL_DEPTH_PEAK_WIDTHS";

fn write_peak_widths(
    path: &std::path::Path,
    energy: &[f32],
    frames: usize,
    cells: usize,
    cw: usize,
    ch: usize,
    fits: &[Option<(f64, f64)>],
) -> Result<()> {
    let widths: Vec<f32> = (0..cells)
        .into_par_iter()
        .map(|c| {
            fits[c]
                .and_then(|_| smoothed_width(&curve(energy, frames, cells, c)))
                .map_or(f32::NAN, |w| w as f32)
        })
        .collect();
    let bytes: Vec<u8> = widths.iter().flat_map(|w| w.to_le_bytes()).collect();
    std::fs::write(path, bytes).with_context(|| format!("{}", path.display()))?;
    let step = *FOCUS_STEP.lock().unwrap_or_else(|e| e.into_inner());
    let meta = serde_json::json!({
        "schema": "strehl.depth-peak-widths.v1", "cw": cw, "ch": ch, "cell_plane_px": CELL,
        "frames": frames, "planes": step.map(|s| s.0), "step": step.map(|s| s.1),
        "unit": "frames, the width over 30 % of the peak above the floor of the smoothed curve",
    });
    let mut side = path.as_os_str().to_owned();
    side.push(".json");
    std::fs::write(&side, serde_json::to_string_pretty(&meta)?)?;
    eprintln!(
        "depth map       : {PEAK_WIDTHS_ENV}: {} of {cells} cells' peak widths written to {}",
        widths.iter().filter(|w| w.is_finite()).count(),
        path.display()
    );
    Ok(())
}

/// The width, in frames, of `curve` smoothed as [`axial_colour::peak`]
/// smooths it, over 30 % of its peak above its floor: the contiguous run
/// about the highest sample, its ends interpolated where the curve crosses
/// 30 %. `None` for a curve with no rise.
fn smoothed_width(curve: &[f64]) -> Option<f64> {
    let n = curve.len();
    let mut s = curve.to_vec();
    for _ in 0..2 {
        let p = s.clone();
        for i in 0..n {
            let a = p[i.saturating_sub(1)];
            let b = p[(i + 1).min(n - 1)];
            s[i] = 0.25 * a + 0.5 * p[i] + 0.25 * b;
        }
    }
    let floor = s.iter().copied().fold(f64::INFINITY, f64::min);
    let (k, top) = s
        .iter()
        .copied()
        .enumerate()
        .fold(
            (0, f64::NEG_INFINITY),
            |m, (i, v)| if v > m.1 { (i, v) } else { m },
        );
    let amp = top - floor;
    if amp.is_nan() || amp <= 0.0 {
        return None;
    }
    let level = floor + 0.3 * amp;
    let (mut lo, mut hi) = (k, k);
    while lo > 0 && s[lo - 1] > level {
        lo -= 1;
    }
    while hi + 1 < n && s[hi + 1] > level {
        hi += 1;
    }
    let left = if lo > 0 {
        lo as f64 - (s[lo] - level) / (s[lo] - s[lo - 1])
    } else {
        0.0
    };
    let right = if hi + 1 < n {
        hi as f64 + (s[hi] - level) / (s[hi] - s[hi + 1])
    } else {
        (n - 1) as f64
    };
    Some(right - left)
}

/// The optical restoration's spectrum tiles from band 0's depth map.
fn plan_restoration(
    fits: &[Vec<Option<(f64, f64)>>],
    depths: &[Vec<f32>],
    placed_frames: &[bool],
    w: usize,
    h: usize,
    cw: usize,
) -> Result<()> {
    let confident: Vec<bool> = fits[0]
        .iter()
        .map(|f| f.is_some_and(|f| f.1 >= 5.0))
        .collect();
    let folded: Vec<bool> = placed_frames
        .iter()
        .enumerate()
        .map(|(i, p)| Ok(*p && frame_parity_keeps(i)?))
        .collect::<Result<_>>()?;
    optical_restore::plan_tiles(w, h, cw, CELL, &depths[0], &confident, &folded);
    Ok(())
}

/// The depth-guided fusion's sizes and settings.
struct FusionShape {
    frames: usize,
    cells: usize,
    cw: usize,
    ch: usize,
    w: usize,
    h: usize,
    bands: usize,
    placed: usize,
    scale: f32,
    started: Instant,
}

/// Measure the transfer widths and install the depth guide
/// (`STREHL_FUSION=depth`).
#[allow(clippy::too_many_arguments)]
fn fusion_guide(
    fits: &[Vec<Option<(f64, f64)>>],
    valid: &[usize],
    depths: &[Vec<f32>],
    conf0: &[f32],
    curve: &dyn Fn(usize, usize) -> Vec<f64>,
    coherence: &Coherence,
    surface: Option<&surface::Surface>,
    shape: FusionShape,
) -> Result<Option<Installed>> {
    let FusionShape {
        frames,
        cells,
        cw,
        ch,
        w,
        h,
        bands,
        placed,
        scale,
        started,
    } = shape;
    // Per band: the through-focus amplitude of confident cells about the
    // band's own peak.
    let mut widths = Vec::new();
    let mut profile_lines = Vec::new();
    for b in 0..3 {
        let confident: Vec<usize> = (0..cells)
            .filter(|&c| {
                fits[b][c].is_some_and(|(k, con)| {
                    con >= 5.0 && k >= 12.0 && k + 12.0 <= (frames - 1) as f64
                })
            })
            .collect();
        let mut by_offset: Vec<Vec<f64>> = vec![Vec::new(); 25];
        for &c in &confident {
            let e = curve(b, c);
            let floor = e.iter().copied().fold(f64::INFINITY, f64::min);
            let k0 = fits[b][c].expect("confident").0.round() as usize;
            let top = e[k0] - floor;
            if top <= 0.0 {
                continue;
            }
            for (slot, j) in (-12i32..=12).enumerate() {
                let k = (k0 as i32 + j) as usize;
                by_offset[slot].push(((e[k] - floor).max(0.0) / top).sqrt());
            }
        }
        let curve_a: Vec<(i32, f64)> = by_offset
            .iter_mut()
            .zip(-12i32..=12)
            .filter_map(|(v, j)| median(v).map(|m| (j, m)))
            .collect();
        let s = gaussian_width(&curve_a);
        let mut lead: Vec<f64> = (0..cells)
            .filter_map(|c| Some(fits[b][c]?.0 - fits[1][c]?.0))
            .collect();
        profile_lines.push(format!(
            "band {b}: {} cells with a peak, {} confident; focus {:+.2} frames from band 1's (median); \
             energy amplitude at -8/-4/+4/+8 frames {}; energy width {}",
            valid[b],
            confident.len(),
            median(&mut lead).unwrap_or(0.0),
            [-8, -4, 4, 8]
                .iter()
                .map(|j| curve_a
                    .iter()
                    .find(|(o, _)| o == j)
                    .map_or("-".into(), |(_, v)| format!("{v:.2}")))
                .collect::<Vec<_>>()
                .join("/"),
            s.map_or("not measured".into(), |s| format!("{s:.2} frames"))
        ));
        widths.push(s);
    }
    // The coherent widths, which set the weights. The energy-curve widths
    // above read 10-17 frames on the A7CR scarab, where weights that wide
    // lost 40 % of the finest detail: frames several apart do not add
    // coherently at that scale.
    let mut coherent = Vec::new();
    for b in 0..3 {
        let ok: Vec<bool> = fits[b]
            .iter()
            .map(|f| f.is_some_and(|f| f.1 >= 5.0))
            .collect();
        let (s, r, used) = coherence.width(b, &depths[b], cw, &ok);
        profile_lines.push(format!(
            "band {b} coherent: product of frames 2/4/8 apart about focus over 1 apart {:.2}/{:.2}/{:.2} \
             ({used} tiles); width {}",
            r[0],
            r[1],
            r[2],
            s.map_or("not measured".into(), |s| format!("{s:.2} frames"))
        ));
        coherent.push(s);
    }
    ensure!(
        coherent.iter().any(|s| s.is_some()),
        "{ENV}=depth: the coherent transfer could not be measured on any band (too few in-focus tiles \
         at least {MAX_LAG} frames inside the stack)"
    );
    let widths = coherent;
    // A band whose width could not be measured takes its finer neighbour's
    // scaled by `COARSER`, or the next coarser one's.
    let mut ws: Vec<f32> = Vec::new();
    for b in 0..3 {
        let s = widths[b]
            .or_else(|| {
                (b > 0)
                    .then(|| widths[b - 1].map(|s| s * f64::from(COARSER)))
                    .flatten()
            })
            .or_else(|| widths.iter().skip(b + 1).find_map(|s| *s))
            .with_context(|| {
                format!("{ENV}=depth: no band's through-focus width could be measured")
            })?;
        ws.push(s as f32);
    }
    let sizes: Vec<LevelSize> = strehl_core::pyramid::level_sizes(w, h, bands);
    let cap = (frames as f32 / 2.0).max(1.0);
    let level_widths: Vec<f32> = (0..sizes.len())
        .map(|k| {
            let s = if k < 3 {
                ws[k]
            } else {
                ws[2] * COARSER.powi(k as i32 - 2)
            };
            (s * scale).min(cap)
        })
        .collect();
    let coarse_election = coarse_election()?;
    let prior = prior_requested();
    let level_widths: Vec<f32> = if prior {
        let cap = prior_cap()?;
        level_widths.iter().map(|s| s.min(cap)).collect()
    } else {
        level_widths
    };
    let guide = if let Some(s) = surface {
        DepthGuide::from_cells(
            &sizes,
            CELL,
            cw,
            ch,
            std::slice::from_ref(&s.depth),
            &level_widths,
            0.0,
            0,
        )
        .into_prior()
        .with_uncertainty(&sizes, CELL, cw, ch, &s.uncertainty)
    } else if prior {
        DepthGuide::from_cells(&sizes, CELL, cw, ch, depths, &level_widths, 0.0, 0).into_prior()
    } else {
        DepthGuide::from_cells(&sizes, CELL, cw, ch, depths, &level_widths, FLOOR, 3)
    };
    let guide = if coarse_election && !prior {
        guide.with_guided_levels(3)
    } else {
        guide
    };
    // Experiment hook (`STREHL_FUSION_DUMP`, declared in check-defaults.py):
    // the three bands' depth maps and band 0's peak confidence as raw
    // little-endian f32 [4, ch, cw]; `<path>.txt` holds "cw ch cell 4".
    if let Ok(path) = std::env::var("STREHL_FUSION_DUMP") {
        let mut bytes = Vec::with_capacity(16 * cells);
        for v in depths.iter().flatten().chain(conf0) {
            bytes.extend_from_slice(&v.to_le_bytes());
        }
        std::fs::write(&path, bytes)?;
        std::fs::write(format!("{path}.txt"), format!("{cw} {ch} {CELL} 4\n"))?;
    }
    let mut dq: Vec<f64> = depths[0].iter().map(|d| f64::from(*d)).collect();
    dq.sort_by(f64::total_cmp);
    let q = |p: f64| dq[((dq.len() - 1) as f64 * p).round() as usize];
    if let Some(s) = surface {
        let cells = (cw * ch) as f64;
        let mut u: Vec<f32> = s.uncertainty.clone();
        u.sort_by(f32::total_cmp);
        eprintln!(
            "fusion          : SURFACE PRIOR ON THE SURFACE MAP ({ENV}=surface, plan GS1) -- the election's \
             weights times exp(-j^2 / 2 (a^2 + u^2)), j the frame's distance from the surface map, u its \
             uncertainty; map from capped contrast energy, two candidates per cell, regularised; \
             {:.1} % of cells confident ({:.1} % with a competing second surface, {} switched to it), \
             {:.1} % filled, {:.1} % ground; uncertainty median {:.1}, p90 {:.1} frames",
            100.0 * s.confident as f64 / cells,
            100.0 * s.competing as f64 / cells,
            s.switched,
            100.0 * s.filled as f64 / cells,
            100.0 * s.grounds as f64 / cells,
            u[u.len() / 2],
            u[u.len() * 9 / 10],
        );
        // `STREHL_FUSION_DUMP`: the surface map as [3, ch, cw] f32 (depth,
        // uncertainty, ground 0/1) at `<path>.surface`.
        if let Ok(path) = std::env::var("STREHL_FUSION_DUMP") {
            let mut bytes = Vec::with_capacity(12 * cw * ch);
            for v in s
                .depth
                .iter()
                .chain(&s.uncertainty)
                .copied()
                .chain(s.ground.iter().map(|g| f32::from(u8::from(*g))))
            {
                bytes.extend_from_slice(&v.to_le_bytes());
            }
            std::fs::write(format!("{path}.surface"), bytes)?;
        }
    } else if prior {
        eprintln!(
            "fusion          : SURFACE PRIOR ({ENV}=prior) -- the election's own weights, each frame's times \
             exp(-j^2 / 2 a^2) at its distance j from that band's focus plane (measured once from the stack), \
             a the level's transfer width capped at {PRIOR_CAP} frames; averaged levels stay a plain mean"
        );
    } else {
        eprintln!(
            "fusion          : DEPTH-GUIDED ({ENV}=depth) -- every frame weighted by its band's measured through-focus \
             transfer at its distance from that band's focus plane, measured once from the stack; sum(t L) / sum(t^2)"
        );
    }
    eprintln!(
        "                  depth maps {cw} x {ch} cells of {CELL} plane px, one per band, from {placed} placed \
         frames; finest band's focus plane 5/50/95 % {:.1} / {:.1} / {:.1}; {:.1} s",
        q(0.05),
        q(0.5),
        q(0.95),
        started.elapsed().as_secs_f64()
    );
    for l in &profile_lines {
        eprintln!("                  {l}");
    }
    eprintln!(
        "                  {} per level, frames: {}{}{}",
        if prior {
            "prior width"
        } else {
            "transfer width"
        },
        level_widths
            .iter()
            .map(|s| format!("{s:.1}"))
            .collect::<Vec<_>>()
            .join(" "),
        if scale == 1.0 {
            String::new()
        } else {
            format!(" (x{scale} by {WIDTH_ENV}, an experiment)")
        },
        if prior {
            String::new()
        } else {
            format!("; weights under {FLOOR} are zero")
        }
    );
    if coarse_election && !prior {
        eprintln!(
            "                  levels past the third take the merge's own election ({COARSE_ENV}=election)"
        );
    }
    *ACTIVE.write().unwrap_or_else(|e| e.into_inner()) = Some(Arc::new(guide));
    Ok(Some(Installed))
}

/// `STREHL_DEPTH_PASS`: where the optical restoration's depth map is
/// measured when fusion is off. `fused` (the default where eligible) takes
/// the band energies from the fold's own green luma as each frame is
/// prepared, and gathers the reference tiles' frames again after the fold;
/// `prepass` keeps the separate gather of every frame before the fold. The
/// two give byte-identical output: the luma is the same array (same decode,
/// group measurement, warp and expression) and everything after it is the
/// same code. Measured on the A7CR scarab four-shot run (2026-11-18): the
/// pre-pass cost 128 s of a 346 s render.
pub(super) const PASS_ENV: &str = "STREHL_DEPTH_PASS";

fn prepass_forced() -> Result<bool> {
    match std::env::var(PASS_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(PASS_ENV),
        Ok(v) => match v.trim() {
            "" | "fused" => Ok(false),
            "prepass" => Ok(true),
            other => anyhow::bail!("{PASS_ENV}={other:?} is not fused or prepass"),
        },
    }
}

/// The band energies recorded during the fold.
struct Tap {
    w: usize,
    h: usize,
    cw: usize,
    ch: usize,
    /// `energy[band][frame * cells + cell]`, bands 0 and 1; NaN for a frame
    /// that was not recorded.
    energy: [Vec<f32>; 2],
    placed: Vec<bool>,
    started: Instant,
}

static TAP: std::sync::Mutex<Option<Tap>> = std::sync::Mutex::new(None);

fn tap() -> std::sync::MutexGuard<'static, Option<Tap>> {
    TAP.lock().unwrap_or_else(|e| e.into_inner())
}

/// Clears the tap when the render ends, however it ends.
pub(super) struct TapGuard;

impl Drop for TapGuard {
    fn drop(&mut self) {
        *tap() = None;
        member_plan::end();
    }
}

/// The measurement failed after the fold: the stack shows no usable depth.
/// A defaulted restoration renders again without restoring (the fold it
/// ran folded in half-stacks, whose sums are associated differently from
/// an unrestored fold's).
#[derive(Debug)]
pub(super) struct Unmeasured(pub String);

impl std::fmt::Display for Unmeasured {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for Unmeasured {}

/// Start measuring depth during the fold instead of before it, when this
/// render only needs the measurement for the optical restoration's tiles
/// and nothing makes the fold's frames differ from the pre-pass's: fusion
/// off, no `STREHL_FRAME_PARITY` (the pre-pass measures frames the fold
/// skips), no defect correction (the pre-pass gathers without it), no
/// temporal energy, and not `STREHL_DEPTH_PASS=prepass`. The failures the
/// pre-pass would raise before the fold are raised here, with its messages.
pub(super) fn begin_tap(
    frames: usize,
    domain: PyramidDomain,
    warps: Option<&WarpMap>,
    defect: bool,
    temporal: bool,
) -> Result<Option<TapGuard>> {
    if !optical_restore::active()
        || requested()?
        || ca_refine::preview_active()
        || std::env::var_os("STREHL_FRAME_PARITY").is_some()
        || defect
        || temporal
        || prepass_forced()?
    {
        return Ok(None);
    }
    let g = domain.analysis();
    let (w, h) = (g.width, g.height);
    let (cw, ch) = (w / CELL, h / CELL);
    ensure!(
        cw >= 4 && ch >= 4,
        "{ENV}=depth: the frame is too small for a depth map"
    );
    let placed = match warps {
        Some(map) => (0..frames)
            .filter(|&i| matches!(map.warp(i), Ok(FrameWarp::Placed(_))))
            .count(),
        None => frames,
    };
    ensure!(
        placed >= 7,
        "{ENV}=depth: {placed} placed frames; a depth map needs at least 7"
    );
    let cells = cw * ch;
    *tap() = Some(Tap {
        w,
        h,
        cw,
        ch,
        energy: [
            vec![f32::NAN; frames * cells],
            vec![f32::NAN; frames * cells],
        ],
        placed: vec![false; frames],
        started: Instant::now(),
    });
    // Lane gate-windows: under windows-first, member 1's measurement beside
    // it (a no-op otherwise).
    member_plan::begin(frames, w, h, cw, ch);
    Ok(Some(TapGuard))
}

/// The lateral-colour preview's depth measurement, for predicting the
/// optical restoration's reference crops (round-2 plan stage Q18,
/// `optical_restore::predict`): the same tap as [`begin_tap`]'s, over the
/// frames the preview folds. Only under GPU preparation (the caller's
/// condition), where the device measures the energies.
pub(super) fn begin_preview_tap(frames: usize, domain: PyramidDomain) -> Option<TapGuard> {
    optical_restore::clear_prediction();
    if !ca_refine::preview_active() || tap().is_some() {
        return None;
    }
    let g = domain.analysis();
    let (w, h) = (g.width, g.height);
    let (cw, ch) = (w / CELL, h / CELL);
    if cw < 4 || ch < 4 {
        return None;
    }
    let cells = cw * ch;
    *tap() = Some(Tap {
        w,
        h,
        cw,
        ch,
        energy: [
            vec![f32::NAN; frames * cells],
            vec![f32::NAN; frames * cells],
        ],
        placed: vec![false; frames],
        started: Instant::now(),
    });
    Some(TapGuard)
}

/// Finish the preview's tap: the depth map of the frames it recorded alone
/// (`analyse` builds every cell's curve from all the energies it is given,
/// whatever its mask says, so it is given only those frames), its focus in
/// the whole stack's frame units, and the restoration's candidate tiles
/// predicted from it. Ends the tap. A failure only means nothing is
/// captured: it is reported, never the render's error.
pub(super) fn finish_preview_tap() {
    let Some(t) = tap().take() else { return };
    let cells = t.cw * t.ch;
    let kept: Vec<usize> = (0..t.placed.len()).filter(|&k| t.placed[k]).collect();
    let energy: Vec<Vec<f32>> = t
        .energy
        .iter()
        .map(|e| {
            kept.iter()
                .flat_map(|&k| e[k * cells..(k + 1) * cells].iter().copied())
                .collect()
        })
        .collect();
    let a = match analyse(&energy, &vec![true; kept.len()], cells, t.cw, t.ch) {
        Ok(a) => a,
        Err(e) => {
            eprintln!("reference crops : not predicted ({e:#}); gathered after the fold");
            return;
        }
    };
    // A focus between the j-th and (j+1)-th recorded frames, in frames.
    let at = |d: f32| -> f32 {
        let j = (d.max(0.0).floor() as usize).min(kept.len().saturating_sub(2));
        let (a, b) = (kept[j] as f32, kept[(j + 1).min(kept.len() - 1)] as f32);
        a + (d - j as f32) * (b - a)
    };
    let depth: Vec<f32> = a.depths[0].iter().map(|&d| at(d)).collect();
    let confident: Vec<bool> = a.fits[0]
        .iter()
        .map(|f| f.is_some_and(|f| f.1 >= 5.0))
        .collect();
    let n = optical_restore::predict(t.w, t.h, t.cw, CELL, &depth, &confident);
    eprintln!(
        "reference crops : {n} candidate tiles predicted from the preview's {} frames, to be \
         captured during the fold",
        kept.len()
    );
}

/// [`record`]'s blur buffers, kept between frames (a fresh 60 MB plane per
/// blur cost first-touch page faults on every frame).
static RECORD_BUFFERS: std::sync::Mutex<Vec<[Vec<f32>; 3]>> = std::sync::Mutex::new(Vec::new());

/// [`cell_energy_of`] the difference `a - b`, without materialising it.
fn cell_energy_of_difference(a: &[f32], b: &[f32], w: usize, h: usize) -> Vec<f32> {
    let (cw, ch) = (w / CELL, h / CELL);
    (0..cw * ch)
        .into_par_iter()
        .map(|c| {
            let (cy, cx) = (c / cw, c % cw);
            let mut s = 0f64;
            for y in cy * CELL..(cy + 1) * CELL {
                let o = y * w + cx * CELL;
                for (p, q) in a[o..o + CELL].iter().zip(&b[o..o + CELL]) {
                    let d = f64::from(p - q);
                    s += d * d;
                }
            }
            (s / (CELL * CELL) as f64) as f32
        })
        .collect()
}

/// Whether depth is being measured during the fold ([`begin_tap`]).
pub(super) fn tap_active() -> bool {
    tap().is_some()
}

/// Record frame `index`'s band 0 and 1 cell energies from the fold's green
/// luma (`prepare_frame_into`, right after the gather). A no-op unless
/// [`begin_tap`] started a measurement.
pub(super) fn record(index: usize, luma: &[f32]) {
    let Some((w, h)) = tap().as_ref().map(|t| (t.w, t.h)) else {
        return;
    };
    let e = energies(luma, w, h);
    store(index, &e[0], &e[1]);
}

/// The two blurs [`record`] takes the band energies between: their sigmas,
/// in order (`GpuFold::enable_depth` blurs with the same taps).
pub(super) fn record_sigmas() -> [f64; 2] {
    [1.0, 3f64.sqrt()]
}

/// The cell side of the energies (plane px).
pub(super) const RECORD_CELL: usize = CELL;

/// [`record`]'s band 0 and 1 cell energies of a `w x h` luma.
pub(super) fn energies(luma: &[f32], w: usize, h: usize) -> [Vec<f32>; 2] {
    // `two_band_images` and `cell_energy_of`, through reused buffers and
    // without materialising the differences: each cell sums the same
    // `f64::from(a - b)` squares in the same order.
    let [mut tmp, mut g1, mut g2] = RECORD_BUFFERS
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .pop()
        .unwrap_or_default();
    let [s1, s2] = record_sigmas();
    axial_colour::blur_into(luma, w, h, s1, &mut tmp, &mut g1);
    axial_colour::blur_into(&g1, w, h, s2, &mut tmp, &mut g2);
    let e = [
        cell_energy_of_difference(luma, &g1, w, h),
        cell_energy_of_difference(&g1, &g2, w, h),
    ];
    RECORD_BUFFERS
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .push([tmp, g1, g2]);
    e
}

/// [`record`] of energies measured elsewhere (the GPU fold's, which are
/// [`energies`] bit for bit): `cells` holds band 0's cell grid then band 1's.
pub(super) fn record_energies(index: usize, cells: &[f32]) -> Result<()> {
    if let Some(t) = tap().as_ref() {
        ensure!(
            cells.len() == 2 * t.cw * t.ch,
            "depth energies for frame {index}: {} values for 2 x {} cells",
            cells.len(),
            t.cw * t.ch
        );
    }
    let half = cells.len() / 2;
    store(index, &cells[..half], &cells[half..]);
    Ok(())
}

fn store(index: usize, band0: &[f32], band1: &[f32]) {
    let mut guard = tap();
    let Some(t) = guard.as_mut() else { return };
    let cells = t.cw * t.ch;
    for (band, e) in t.energy.iter_mut().zip([band0, band1]) {
        band[index * cells..(index + 1) * cells].copy_from_slice(e);
    }
    t.placed[index] = true;
}

/// Frame `index`'s band-0 cell energies, once the measurement taken during
/// the fold has recorded them (the glint layer's weights, `glint_layer`).
pub(super) fn tap_band0(index: usize) -> Option<Vec<f32>> {
    let guard = tap();
    let t = guard.as_ref()?;
    if !t.placed.get(index).copied().unwrap_or(false) {
        return None;
    }
    let cells = t.cw * t.ch;
    Some(t.energy[0][index * cells..(index + 1) * cells].to_vec())
}

/// The luma plane's size while a measurement runs ([`begin_tap`]).
pub(super) fn tap_size() -> Option<(usize, usize)> {
    tap().as_ref().map(|t| (t.w, t.h))
}

/// Finish the measurement taken during the fold: what the pre-pass does
/// after its loop, for the restoration's tiles only (bands 0 and 1). Ends
/// the tap. A failure is an [`Unmeasured`] error.
pub(super) fn finish_tap() -> Result<()> {
    let member = member_plan::take();
    let Some(t) = tap().take() else {
        return Ok(());
    };
    // Lane gate-windows, round 5: under windows-first the plan is member
    // 1's; the fold's own energies (kept for the glint layer) plan nothing.
    if let Some(s) = member_plan::take_stored() {
        return finish_stored(s, t.started);
    }
    if let Some(m) = member {
        return finish_member(m, t.started);
    }
    let cells = t.cw * t.ch;
    let placed = t.placed.iter().filter(|p| **p).count();
    // Asked for, the failure is the render's error, as the pre-pass's is.
    let a = analyse(&t.energy, &t.placed, cells, t.cw, t.ch).map_err(|e| {
        if optical_restore::defaulted() {
            anyhow::Error::new(Unmeasured(format!("{e:#}")))
        } else {
            e
        }
    })?;
    plan_restoration(&a.fits, &a.depths, &t.placed, t.w, t.h, t.cw)?;
    if map_requested()? {
        *LAST_MAP.lock().unwrap_or_else(|e| e.into_inner()) = Some(MeasuredMap {
            cw: t.cw,
            ch: t.ch,
            depth: a.depths[0].clone(),
            contrast: a.conf0.clone(),
            placed,
        });
    }
    eprintln!(
        "depth map       : measured during the fold for the optical restoration's in-focus tiles \
         ({} x {} cells of {CELL} plane px from {placed} placed frames, {:.1} s since the fold \
         began); fusion off",
        t.cw,
        t.ch,
        t.started.elapsed().as_secs_f64()
    );
    Ok(())
}

/// [`finish_tap`] on member 1's measurement (`member_plan`): the same
/// analysis and tile choice on its energies, its tile maxima installed for
/// the near-clip test.
fn finish_member(m: member_plan::Measured, started: Instant) -> Result<()> {
    let cells = m.cw * m.ch;
    let placed = m.placed.iter().filter(|p| **p).count();
    let a = analyse(&m.energy, &m.placed, cells, m.cw, m.ch).map_err(|e| {
        if optical_restore::defaulted() {
            anyhow::Error::new(Unmeasured(format!("{e:#}")))
        } else {
            e
        }
    })?;
    plan_restoration(&a.fits, &a.depths, &m.placed, m.w, m.h, m.cw)?;
    // Kept for a later render of the capture (rule 51).
    member_plan::keep(
        m.tw,
        m.th,
        &m.tile_max,
        (m.cw, m.ch, placed, &a.depths[0], &a.conf0),
    );
    optical_restore::fix_plan(m.tw, m.th, m.tile_max);
    if map_requested()? {
        *LAST_MAP.lock().unwrap_or_else(|e| e.into_inner()) = Some(MeasuredMap {
            cw: m.cw,
            ch: m.ch,
            depth: a.depths[0].clone(),
            contrast: a.conf0.clone(),
            placed,
        });
    }
    eprintln!(
        "depth map       : measured from member 1 of every group for the optical restoration's \
         in-focus tiles ({} x {} cells of {CELL} plane px from {placed} placed frames, {:.1} s \
         since the fold began; lane gate-windows, windows-first)",
        m.cw,
        m.ch,
        started.elapsed().as_secs_f64()
    );
    Ok(())
}

/// [`finish_tap`] on a member-1 plan kept from an earlier render of the
/// capture (`member_plan::prepare_store`): what [`finish_member`] would
/// install, read instead of measured.
fn finish_stored(s: member_plan::Stored, started: Instant) -> Result<()> {
    let map = s.install();
    if map_requested()?
        && let Some((cw, ch, placed, depth, contrast)) = map
    {
        *LAST_MAP.lock().unwrap_or_else(|e| e.into_inner()) = Some(MeasuredMap {
            cw,
            ch,
            depth,
            contrast,
            placed,
        });
    }
    eprintln!(
        "depth map       : the member-1 plan kept from an earlier render of this capture ({:.1} s \
         since the fold began; lane gate-windows, windows-first)",
        started.elapsed().as_secs_f64()
    );
    Ok(())
}

/// `STREHL_DEPTH_MAP=on` (default off; O1 of the 2026-11-28 survey): the
/// depth map this render measured for the optical restoration, written
/// beside the output as `<stem>.depth.tif` (two 32-bit float pages: the
/// focus in frames, fractional, of the frames listed in the sidecar; and the
/// peak's contrast, 0 where a cell showed no peak and its depth was filled
/// from its neighbours) and `<stem>.depth.json`. Cells are `CELL` plane px
/// (two sensor px a plane px) of the analysis domain. Measured on every
/// restored four-shot render and until now discarded after planning the
/// restoration's tiles; nothing in the render reads this file.
pub(super) const MAP_ENV: &str = "STREHL_DEPTH_MAP";

fn map_requested() -> Result<bool> {
    match std::env::var(MAP_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(MAP_ENV),
        Ok(v) => match v.trim() {
            "" | "off" | "0" => Ok(false),
            "on" | "1" => Ok(true),
            other => anyhow::bail!("{MAP_ENV}={other:?} is not on or off"),
        },
    }
}

/// The last depth map [`finish_tap`] measured, kept for [`write_map`] when
/// [`MAP_ENV`] asks for it.
struct MeasuredMap {
    cw: usize,
    ch: usize,
    depth: Vec<f32>,
    contrast: Vec<f32>,
    placed: usize,
}

static LAST_MAP: std::sync::Mutex<Option<MeasuredMap>> = std::sync::Mutex::new(None);

/// Hunt log Q19: how the result's plane px map to the reference frame's,
/// for a consumer lining the depth map up with the RAWs or aligned frames.
/// `fit` is the render's cover fit and `plane` the plane's width and height;
/// placements act about the plane centre (`strehl_core::align`), so the
/// scale path's `k` reads the reference frame at `centre + k (p - centre)`.
fn cover_json(fit: Option<crate::align_cmd::CoverFit>, plane: [usize; 2]) -> serde_json::Value {
    use crate::align_cmd::CoverFit;
    let centre = [plane[0] as f64 * 0.5, plane[1] as f64 * 0.5];
    match fit {
        Some(CoverFit::Scaled(k)) => serde_json::json!({
            "mode": "scaled",
            "k": k,
            "centre_plane_px": centre,
            "reference_plane_px": "centre + k * (result plane px - centre)",
        }),
        Some(CoverFit::Cropped { k, rect }) => serde_json::json!({
            "mode": "cropped",
            "k": k,
            "scale": 1.0,
            "rect_plane_px": [rect.x, rect.y, rect.width, rect.height],
            "reference_plane_px": "result plane px, already offset by the analysis origin",
        }),
        Some(CoverFit::Uncovered) => serde_json::json!({ "mode": "uncovered", "k": 1.0 }),
        None => serde_json::json!({ "mode": "unaligned" }),
    }
}

/// Writes the depth map beside `out` when [`MAP_ENV`] is on and this render
/// measured one; `frames` are the folded frames in index order, `origin`
/// and `size` the analysis domain in plane px, `cover` the render's cover
/// fit and the plane's size ([`cover_json`]). Returns what it wrote.
pub(super) fn write_map(
    out: &std::path::Path,
    frames: &[std::path::PathBuf],
    origin: [usize; 2],
    size: [usize; 2],
    cover: (Option<crate::align_cmd::CoverFit>, [usize; 2]),
) -> Result<Option<std::path::PathBuf>> {
    let Some(m) = LAST_MAP.lock().unwrap_or_else(|e| e.into_inner()).take() else {
        return Ok(None);
    };
    let stem = out.with_extension("");
    let tif = std::path::PathBuf::from(format!("{}.depth.tif", stem.display()));
    let json = std::path::PathBuf::from(format!("{}.depth.json", stem.display()));
    let mut file = std::io::BufWriter::new(std::fs::File::create(&tif)?);
    {
        let mut encoder = tiff::encoder::TiffEncoder::new(&mut file)?;
        for page in [&m.depth, &m.contrast] {
            encoder.write_image::<tiff::encoder::colortype::Gray32Float>(
                m.cw as u32,
                m.ch as u32,
                page,
            )?;
        }
    }
    std::io::Write::flush(&mut file)?;
    let names: Vec<String> = frames
        .iter()
        .map(|p| {
            p.file_name()
                .map_or_else(String::new, |n| n.to_string_lossy().into_owned())
        })
        .collect();
    let sidecar = serde_json::json!({
        "schema": "strehl-depth-map-v1",
        "image": tif.file_name().map(|n| n.to_string_lossy().into_owned()),
        "cells": [m.cw, m.ch],
        "cell_plane_px": CELL,
        "plane_px_sensor_px": 2,
        "analysis_origin_plane_px": origin,
        "analysis_size_plane_px": size,
        "pages": ["focus: fractional index into frames", "contrast: the peak's, 0 where filled from neighbours"],
        "placed_frames": m.placed,
        "frames": names,
        "cover": cover_json(cover.0, cover.1),
    });
    std::fs::write(&json, serde_json::to_vec_pretty(&sidecar)?)?;
    eprintln!(
        "depth map       : WRITTEN ({MAP_ENV}=on) {} x {} cells of {CELL} plane px to {}",
        m.cw,
        m.ch,
        tif.display()
    );
    Ok(Some(tif))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Lane restore-short: the focus-distance peak test applies only above
    /// the reference step and only when the curve's frames are the
    /// capture's planes; the step is the median spacing.
    /// Lane restore-short: a planted Gaussian of sigma 4 frames reads its
    /// width over 30 % (2 sqrt(2 ln(1/0.3)) = 3.1 sigma, widened a little by
    /// the smoothing's 1 frame squared) to a tenth of a frame.
    #[test]
    fn the_smoothed_width_of_a_planted_peak_is_its_own() {
        let sigma: f64 = 4.0;
        let curve: Vec<f64> = (0..60)
            .map(|k| 1.0 + 20.0 * (-0.5 * ((k as f64 - 30.0) / sigma).powi(2)).exp())
            .collect();
        let want = 2.0 * (2.0 * (1.0_f64 / 0.3).ln()).sqrt() * (sigma * sigma + 1.0).sqrt();
        let got = smoothed_width(&curve).unwrap();
        assert!((got - want).abs() < 0.1, "{got} against {want}");
        assert_eq!(smoothed_width(&[2.0; 12]), None);
    }

    #[test]
    fn the_focus_distance_peak_test_applies_only_to_coarse_steps() {
        assert_eq!(focus_step(&[100.0, 109.0, 118.0, 127.0]), Some(9.0));
        assert_eq!(focus_step(&[100.0]), None);
        assert_eq!(
            scale_for(32, Some((32, 9.0))),
            None,
            "the owner's steps: today's test"
        );
        assert_eq!(
            scale_for(52, Some((52, 20.0))),
            None,
            "the product stack's step 20: today's test"
        );
        assert_eq!(scale_for(11, Some((11, 27.0))), Some(20.0 / 27.0));
        assert_eq!(
            scale_for(10, Some((11, 27.0))),
            None,
            "frames are not the planes"
        );
        assert_eq!(scale_for(11, None), None, "no manifest");
    }

    /// O1: a stored map is written as two float pages with its sidecar,
    /// once.
    #[test]
    fn a_measured_depth_map_is_written_beside_the_output() {
        // The map is one for the process: a render beside it takes or replaces it.
        if !crate::test_alone::alone(
            "merge_cmd::depth_guide::tests::a_measured_depth_map_is_written_beside_the_output",
        ) {
            return;
        }
        let root = std::env::temp_dir().join(format!("strehl-depth-map-{}", std::process::id()));
        std::fs::create_dir_all(&root).unwrap();
        struct Gone(std::path::PathBuf);
        impl Drop for Gone {
            fn drop(&mut self) {
                let _ = std::fs::remove_dir_all(&self.0);
            }
        }
        let dir = Gone(root);
        let dir = &dir.0;
        let out = dir.join("render.tif");
        *LAST_MAP.lock().unwrap() = Some(MeasuredMap {
            cw: 3,
            ch: 2,
            depth: vec![0.0, 1.5, 2.0, 3.25, 4.0, 5.0],
            contrast: vec![9.0, 0.0, 7.0, 6.0, 5.0, 4.0],
            placed: 6,
        });
        let frames: Vec<std::path::PathBuf> =
            (0..6).map(|i| format!("frame-{i:06}.ARW").into()).collect();
        let cover = (
            Some(crate::align_cmd::CoverFit::Scaled(0.9872)),
            [9504, 6336],
        );
        let tif = write_map(&out, &frames, [4, 6], [24, 16], cover)
            .unwrap()
            .unwrap();
        assert_eq!(tif, dir.join("render.depth.tif"));
        let mut decoder = tiff::decoder::Decoder::new(std::fs::File::open(&tif).unwrap()).unwrap();
        assert_eq!(decoder.dimensions().unwrap(), (3, 2));
        match decoder.read_image().unwrap() {
            tiff::decoder::DecodingResult::F32(v) => assert_eq!(v[3], 3.25),
            other => panic!("{other:?}"),
        }
        assert!(decoder.more_images());
        let side: serde_json::Value =
            serde_json::from_slice(&std::fs::read(dir.join("render.depth.json")).unwrap()).unwrap();
        assert_eq!(side["cells"], serde_json::json!([3, 2]));
        assert_eq!(side["frames"][5], "frame-000005.ARW");
        // Hunt log Q19: the cover scale and its centre, so a consumer can
        // line the map up with the frames (k 0.9872: the review's render).
        assert_eq!(side["cover"]["mode"], "scaled");
        assert_eq!(side["cover"]["k"], 0.9872);
        assert_eq!(
            side["cover"]["centre_plane_px"],
            serde_json::json!([4752.0, 3168.0])
        );
        assert!(
            write_map(&out, &frames, [0, 0], [1, 1], cover)
                .unwrap()
                .is_none(),
            "once"
        );
    }

    /// Hunt log Q19: a crop records its window at unity scale; no alignment
    /// records none.
    #[test]
    fn the_cover_record_names_a_crop_and_no_alignment() {
        let rect = crate::align_cmd::CropRect {
            x: 3,
            y: 2,
            width: 5,
            height: 4,
        };
        let crop = cover_json(
            Some(crate::align_cmd::CoverFit::Cropped { k: 0.99, rect }),
            [12, 8],
        );
        assert_eq!(crop["mode"], "cropped");
        assert_eq!(crop["scale"], 1.0);
        assert_eq!(crop["rect_plane_px"], serde_json::json!([3, 2, 5, 4]));
        assert_eq!(cover_json(None, [12, 8])["mode"], "unaligned");
    }

    /// The fold's record takes each band's cell energy from the two blurs
    /// directly; the pre-pass from the materialised difference. Same bits.
    #[test]
    fn cell_energy_of_a_difference_is_that_of_the_band_image() {
        let (w, h) = (8 * 9 + 5, 8 * 7 + 3);
        let a: Vec<f32> = (0..w * h)
            .map(|i| ((i * 7919) % 1013) as f32 * 0.73)
            .collect();
        let b: Vec<f32> = (0..w * h)
            .map(|i| ((i * 104_729) % 997) as f32 * 0.61)
            .collect();
        let want = cell_energy_of(&difference(&a, &b), w, h);
        let got = cell_energy_of_difference(&a, &b, w, h);
        assert_eq!(
            want.iter().map(|v| v.to_bits()).collect::<Vec<_>>(),
            got.iter().map(|v| v.to_bits()).collect::<Vec<_>>()
        );
    }

    #[test]
    fn a_planted_gaussian_width_is_recovered() {
        let a: Vec<(i32, f64)> = (-12..=12)
            .map(|j| (j, (-f64::from(j * j) / (2.0 * 5.0 * 5.0)).exp()))
            .collect();
        let s = gaussian_width(&a).expect("informative");
        assert!((s - 5.0).abs() < 1e-6, "{s}");
        assert!(gaussian_width(&[(0, 1.0)]).is_none());
    }

    #[test]
    fn smoothing_fills_a_hole_from_its_confident_neighbours() {
        let (w, h) = (9, 9);
        let mut v = vec![7.0; w * h];
        let mut c = vec![1.0; w * h];
        v[40] = 0.0;
        c[40] = 0.0;
        let (out, support) = normalised(&v, &c, w, h, 1.5);
        assert!((out[40] - 7.0).abs() < 1e-4, "{}", out[40]);
        assert!(support[40] > 0.5);
    }
}

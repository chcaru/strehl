//! N3: guide frames as an alignment anchor (survey section 5.1,
//! `experiments/n3-guide-align-2026-11-29/`).
//!
//! # What this adds to the solve
//!
//! The ordinary solve registers each focal plane against its neighbours along
//! a span ladder and solves every direct edge at once. Its long-range geometry
//! rests on long spans, and beyond span 32 a deep A7CR stack shares almost
//! nothing in focus between the two planes of an edge (Q2). A guide frame is a
//! single stopped-down exposure of the same staging, in focus over roughly
//! +-600 focus units at f/22. Each focal plane within [`DEFAULT_WINDOW`] of a
//! guide frame's position gets a **direct** edge to it, and the guide frames
//! enter the global solve as nodes of their own (no smoothness prior links
//! them to the plane track or to each other). Guide frames close to one another
//! in focus are registered to each other too, so a sweep taken before the
//! stack and one taken after it measure the walk between them directly.
//!
//! Every edge is still a direct pairwise measurement by the engine's own
//! estimator ([`strehl_core::align::align_pair`] through the ladder's own
//! `measure_pair`); nothing is chained, and a plane's placement comes from the
//! one least squares over the reference's measured connected component. The
//! sidecar is rebased to the ordinary reference plane, as the merge requires.
//!
//! # Which tiles an edge rests on
//!
//! A focal plane at f/5.6 is sharp in a thin band; elsewhere its content is
//! defocused, and defocused content seen through a vignetted off-axis pupil
//! moves with defocus (survey Q7, Q12, section 3.10's residuals). A guide edge
//! therefore uses only the tiles of the ladder's own fine grid where the plane
//! is **near its best focus**: its band energy at about 0.15 cycles per plane
//! px (each frame normalised by its own mean level) is at least
//! [`DEFAULT_SHARP`] of the most any plane of the stack has at that tile. Such
//! content is in focus in the plane, and so within the guide frame's depth of
//! field because the plane is within the window. Guide-to-guide edges use
//! every tile: both are at f/22.
//!
//! The gate needs every plane's energies before it can choose, but the edge
//! does not need measuring again: each pair is measured once on every tile
//! while the ladder holds the plane, and fitted on the admitted tiles after
//! the pass ([`PairTiles`], [`fit_tiles`]). A first gate, "the plane at least
//! as sharp as the guide frame", was measured and dropped: near the guide's own
//! focus the guide is sharp too, so it admitted 1 to 5 tiles there and 12 to
//! 15 where the guide was soft, the opposite of what is wanted (2026-11-28
//! wing, record).
//!
//! # Switches (all default off; unset is the ordinary solve on its own path)
//!
//! - [`GUIDE_ALIGN_ENV`] `on`: the merge's solve and `strehl align` use guide
//!   edges when the stack has guide frames ([`super::guide_frames`]). Hashed
//!   into the solve key only when on.
//! - [`GUIDE_SWEEP_ENV`] `both` (default) | `before` | `after`.
//! - [`GUIDE_WINDOW_ENV`] focus units (default 600), [`GUIDE_SHARP_ENV`] the
//!   gate's fraction of best focus (default 0.5; 0 uses every tile).
//! - Research, `strehl align` only: [`GUIDE_REPORT_ENV`] writes the arms report
//!   (measures guide edges whether or not they enter the solve);
//!   [`GUIDE_PLACEBO_ENV`] `offset:<units>` records every guide frame at the
//!   wrong position; [`GUIDE_PLANT_ENV`] `ppm:mrad:dx:dy` re-measures every
//!   guide edge against guide frames warped by a known similarity.

use std::hash::{Hash, Hasher};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

use anyhow::{Context, Result, bail, ensure};
use rayon::prelude::*;
use serde::Serialize;
use strehl_core::align::{
    AlignConfig, AlignEdge, AlignFrame, Cx, GlobalOptions, Observation, PairTrace, Placement,
    PlaneRef, Similarity, SimilarityParams, align_pair_observed, corner_radius, edge_errors,
    fit_similarity, reachable_from, sample_catmull_rom, solve_global_in_tracks,
};
use strehl_core::plane::PlaneGeometry;

use super::guide_frames::{GuideFrame, GuideSet, When};
use super::{LadderFrame, ladder_frame, ladder_spots, measure_pair};

pub(crate) const GUIDE_ALIGN_ENV: &str = "STREHL_GUIDE_ALIGN";
pub(crate) const GUIDE_SWEEP_ENV: &str = "STREHL_GUIDE_SWEEP";
pub(crate) const GUIDE_WINDOW_ENV: &str = "STREHL_GUIDE_WINDOW";
pub(crate) const GUIDE_SHARP_ENV: &str = "STREHL_GUIDE_SHARP";
pub(crate) const GUIDE_REPORT_ENV: &str = "STREHL_GUIDE_REPORT";
pub(crate) const GUIDE_PLACEBO_ENV: &str = "STREHL_GUIDE_PLACEBO";
pub(crate) const GUIDE_PLANT_ENV: &str = "STREHL_GUIDE_PLANT";
pub(crate) const GUIDE_GRID_ENV: &str = "STREHL_GUIDE_GRID";

/// Focus units either side of a guide frame within which a plane is
/// registered to it: section 3.10 measured the f/22 frame itself out of focus
/// beyond about 600 units on the 2026-11-28 wing.
pub(crate) const DEFAULT_WINDOW: f64 = 600.0;
/// Minimum fraction of a tile's best band energy over the stack for the tile
/// to enter a plane's guide edges.
pub(crate) const DEFAULT_SHARP: f64 = 0.5;
/// The guide edges' fine tile grid (128 px tiles), columns by rows: four times
/// the ladder's 12 x 8. On the 2026-11-28 wing the ladder's grid left a plane
/// a median of 5 tiles near its best focus (8 are needed), and 16 of 86 guide
/// edges were accepted; this grid gave 86 of 86, on a median of 25 tiles.
pub(crate) const DEFAULT_GRID: (usize, usize) = (24, 16);

/// Which recorded sweeps enter.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize)]
#[serde(rename_all = "lowercase")]
pub(crate) enum Sweep {
    Both,
    Before,
    After,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
pub(crate) struct Tuning {
    pub sweep: Sweep,
    pub window: f64,
    pub sharp: f64,
    /// Placebo: added to every guide frame's recorded position.
    pub position_offset: f64,
    /// The guide edges' fine tile grid, columns by rows ([`DEFAULT_GRID`]).
    pub grid: (usize, usize),
}

fn parse_switch(name: &str) -> Result<bool> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) => match v.trim().to_ascii_lowercase().as_str() {
            "" | "off" | "0" => Ok(false),
            "on" | "1" => Ok(true),
            other => bail!("{name}={other:?}: expected on or off"),
        },
    }
}

/// Whether guide edges enter the solve.
pub(crate) fn enabled() -> Result<bool> {
    parse_switch(GUIDE_ALIGN_ENV)
}

fn number_env(name: &str, default: f64) -> Result<f64> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(default),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) => match v.trim().parse::<f64>() {
            Ok(x) if x.is_finite() && x >= 0.0 => Ok(x),
            _ => bail!("{name}={v:?}: expected a finite number >= 0"),
        },
    }
}

pub(crate) fn tuning_from_env() -> Result<Tuning> {
    let sweep = match std::env::var(GUIDE_SWEEP_ENV) {
        Err(std::env::VarError::NotPresent) => Sweep::Both,
        Err(e) => return Err(e).context(GUIDE_SWEEP_ENV),
        Ok(v) => match v.trim().to_ascii_lowercase().as_str() {
            "" | "both" => Sweep::Both,
            "before" => Sweep::Before,
            "after" => Sweep::After,
            other => bail!("{GUIDE_SWEEP_ENV}={other:?}: expected both, before or after"),
        },
    };
    let position_offset = match std::env::var(GUIDE_PLACEBO_ENV) {
        Err(std::env::VarError::NotPresent) => 0.0,
        Err(e) => return Err(e).context(GUIDE_PLACEBO_ENV),
        Ok(v) => {
            let t = v.trim().to_ascii_lowercase();
            match t.strip_prefix("offset:").map(|x| x.trim().parse::<f64>()) {
                Some(Ok(x)) if x.is_finite() => x,
                _ if t.is_empty() || t == "off" => 0.0,
                _ => bail!("{GUIDE_PLACEBO_ENV}={v:?}: expected offset:<focus units> or off"),
            }
        }
    };
    let window = number_env(GUIDE_WINDOW_ENV, DEFAULT_WINDOW)?;
    ensure!(window > 0.0, "{GUIDE_WINDOW_ENV} must be > 0");
    let grid = match std::env::var(GUIDE_GRID_ENV) {
        Err(std::env::VarError::NotPresent) => DEFAULT_GRID,
        Err(e) => return Err(e).context(GUIDE_GRID_ENV),
        Ok(v) => {
            let parsed = v
                .trim()
                .to_ascii_lowercase()
                .split_once('x')
                .and_then(|(a, b)| Some((a.parse::<usize>().ok()?, b.parse::<usize>().ok()?)))
                .filter(|&(a, b)| (2..=64).contains(&a) && (2..=64).contains(&b));
            parsed.with_context(|| {
                format!("{GUIDE_GRID_ENV}={v:?}: expected <columns>x<rows>, each 2 to 64")
            })?
        }
    };
    Ok(Tuning {
        sweep,
        window,
        sharp: number_env(GUIDE_SHARP_ENV, DEFAULT_SHARP)?,
        position_offset,
        grid,
    })
}

/// The plant of [`GUIDE_PLANT_ENV`]: content at `x` in a guide frame moves to
/// `plant(x)` (centre-relative plane px).
fn plant_from_env() -> Result<Option<Similarity>> {
    let Ok(v) = std::env::var(GUIDE_PLANT_ENV) else {
        return Ok(None);
    };
    let parts: Vec<f64> = v
        .split(':')
        .map(|s| s.trim().parse::<f64>())
        .collect::<std::result::Result<_, _>>()
        .ok()
        .filter(|p: &Vec<f64>| p.len() == 4 && p.iter().all(|x| x.is_finite()))
        .with_context(|| format!("{GUIDE_PLANT_ENV}={v:?}: expected ppm:mrad:dx:dy"))?;
    let (s, r) = (1.0 + parts[0] * 1e-6, parts[1] * 1e-3);
    Ok(Some(Similarity {
        a: Cx::new(s * r.cos(), s * r.sin()),
        b: Cx::new(parts[2], parts[3]),
    }))
}

/// Extend a solve key with the guide configuration and the guide record's
/// identity, **only when guide alignment is on**; otherwise `key` unchanged.
pub(crate) fn extend_key(key: u64, dir: &Path) -> Result<u64> {
    if !enabled()? {
        return Ok(key);
    }
    let mut h = std::collections::hash_map::DefaultHasher::new();
    key.hash(&mut h);
    GUIDE_ALIGN_ENV.hash(&mut h);
    let t = tuning_from_env()?;
    t.sweep.hash(&mut h);
    t.window.to_bits().hash(&mut h);
    t.sharp.to_bits().hash(&mut h);
    t.position_offset.to_bits().hash(&mut h);
    t.grid.hash(&mut h);
    if let Some(json) = super::guide_frames::record_path(dir)? {
        super::guide_frames::read_record(&json)?.hash_into(&mut h);
    }
    Ok(h.finish())
}

/// The guide frames a solve of `dir` should use: `None` when the stack has no
/// guide record. An error when the record is unreadable or the sweep selects
/// nothing, never a quiet ordinary solve.
pub(crate) fn select(dir: &Path, tuning: &Tuning) -> Result<Option<GuideSet>> {
    let Some(json) = super::guide_frames::record_path(dir)? else {
        return Ok(None);
    };
    let mut set = super::guide_frames::read_record(&json)?;
    set.frames.retain(|f| match tuning.sweep {
        Sweep::Both => true,
        Sweep::Before => f.when == When::Before,
        Sweep::After => f.when == When::After,
    });
    ensure!(
        !set.frames.is_empty(),
        "{}: {GUIDE_SWEEP_ENV}={:?} selects no guide frame",
        json.display(),
        tuning.sweep
    );
    for f in &mut set.frames {
        f.position += tuning.position_offset;
    }
    Ok(Some(set))
}

// ===========================================================================
// tile sharpness
// ===========================================================================

fn gaussian(sigma: f64) -> Vec<f32> {
    let r = (3.0 * sigma).ceil() as i32;
    let w: Vec<f64> = (-r..=r)
        .map(|k| (-(k as f64).powi(2) / (2.0 * sigma * sigma)).exp())
        .collect();
    let s: f64 = w.iter().sum();
    w.iter().map(|v| (v / s) as f32).collect()
}

/// Mean square of a difference-of-Gaussians band (sigma 1 and 2 plane px,
/// peak near 0.15 cycles/px) over each tile's interior.
fn band_energy(plane: PlaneRef<'_>, spots: &[(usize, usize)], tile: usize) -> Vec<f32> {
    let (k1, k2) = (gaussian(1.0), gaussian(2.0));
    let (r1, r2) = (k1.len() / 2, k2.len() / 2);
    // Horizontal pass of one kernel over rows of the tile, clamped at the
    // tile's own edge, then the vertical pass over the interior only.
    let horizontal = |tx: usize, ty: usize, k: &[f32], r: usize, out: &mut [f32]| {
        for y in 0..tile {
            for x in 0..tile {
                let mut acc = 0f32;
                for (i, w) in k.iter().enumerate() {
                    let xx = (x + i).saturating_sub(r).min(tile - 1);
                    acc += w * plane.at(tx + xx, ty + y);
                }
                out[y * tile + x] = acc;
            }
        }
    };
    let mut h1 = vec![0f32; tile * tile];
    let mut h2 = vec![0f32; tile * tile];
    spots
        .iter()
        .map(|&(tx, ty)| {
            horizontal(tx, ty, &k1, r1, &mut h1);
            horizontal(tx, ty, &k2, r2, &mut h2);
            let mut sum = 0f64;
            let mut count = 0usize;
            for y in r2..tile - r2 {
                for x in r2..tile - r2 {
                    let mut a = 0f32;
                    for (i, w) in k1.iter().enumerate() {
                        a += w * h1[(y + i - r1) * tile + x];
                    }
                    let mut b = 0f32;
                    for (i, w) in k2.iter().enumerate() {
                        b += w * h2[(y + i - r2) * tile + x];
                    }
                    let d = (a - b) as f64;
                    sum += d * d;
                    count += 1;
                }
            }
            (sum / count.max(1) as f64) as f32
        })
        .collect()
}

/// Mean level of a plane, the normaliser that makes two exposures' band
/// energies comparable.
fn mean_level(plane: &[f32]) -> f64 {
    let s: f64 = plane.iter().map(|&v| v as f64).sum();
    (s / plane.len().max(1) as f64).max(1e-6)
}

/// A guide frame's alignment plane with its pyramid and tile energies.
pub(crate) struct Prepared {
    frame: LadderFrame,
    energy: Vec<f32>,
}

/// Each tile's band energy over the square of the frame's mean level.
fn energies(plane: &[f32], geom: PlaneGeometry, spots: &[(usize, usize)], tile: usize) -> Vec<f32> {
    let level = mean_level(plane);
    match PlaneRef::from_geometry(plane, geom) {
        Some(p) => band_energy(p, spots, tile)
            .into_iter()
            .map(|e| (e as f64 / (level * level)) as f32)
            .collect(),
        None => vec![0.0; spots.len()],
    }
}

fn prepare(
    frame: LadderFrame,
    geom: PlaneGeometry,
    spots: &[(usize, usize)],
    tile: usize,
) -> Prepared {
    let energy = energies(&frame.plane, geom, spots, tile);
    Prepared { frame, energy }
}

/// Which tiles of the grid a plane's guide edges rest on: those where the
/// plane's band energy is at least `sharp` times the most any plane of the
/// stack has at that tile (its best focus). `sharp <= 0` is every tile.
pub(crate) fn sharp_mask(plane: &[f32], best: &[f32], sharp: f64) -> Vec<bool> {
    plane
        .iter()
        .zip(best)
        .map(|(&p, &b)| sharp <= 0.0 || (p > 0.0 && p as f64 >= sharp * b as f64))
        .collect()
}

/// `plane` warped so content at `x` appears at `plant(x)`, exact inverse,
/// Catmull-Rom.
fn planted(plane: &[f32], geom: PlaneGeometry, plant: Similarity) -> Vec<f32> {
    let inv = plant.invert().expect("an invertible plant");
    let src = PlaneRef::from_geometry(plane, geom).expect("plane view");
    let (cx, cy) = (geom.width as f64 * 0.5, geom.height as f64 * 0.5);
    let mut out = vec![0f32; geom.pixels()];
    out.par_chunks_mut(geom.width)
        .enumerate()
        .for_each(|(y, row)| {
            for (x, v) in row.iter_mut().enumerate() {
                let (sx, sy) = inv.apply_at(x as f64, y as f64, cx, cy);
                *v = sample_catmull_rom(src, sx, sy);
            }
        });
    out
}

// ===========================================================================
// measurement
// ===========================================================================

/// One pair's fine-stage tile observations, in grid order: what the
/// estimator measured at each tile given the pair's coarse seed. `None` for
/// the whole pair when the coarse ladder failed (no fine stage ran).
///
/// # Why a subset can be fitted afterwards
///
/// The ordinary configuration ([`AlignConfig::deep`]) runs **one** fine pass
/// (`fine_iters` 1, no tile warping): every tile is correlated independently
/// about the offset the coarse seed predicts at that tile, and the coarse
/// seed does not depend on the fine grid. So the observations a pair yields
/// on a subset of tiles are exactly those it yields on every tile, restricted;
/// and [`fit_tiles`] is the stage's own fit (least squares, one MAD pass,
/// refit), so its edge equals `align_pair` on that subset bit for bit (unit
/// test `a_subset_refit_is_the_estimator_on_that_subset_bit_for_bit`, and the
/// report's on-data check). A configuration with more fine passes would break
/// this, and [`Session::open`] refuses one.
pub(crate) type PairTiles = Option<Vec<Option<Observation>>>;

fn observe_pair(
    plane: &LadderFrame,
    guide: &LadderFrame,
    geom: PlaneGeometry,
    spots: &[(usize, usize)],
    cfg: &AlignConfig,
) -> PairTiles {
    let fa = AlignFrame {
        plane: PlaneRef::from_geometry(&plane.plane, geom)?,
        pyramid: plane.pyramid.as_ref()?,
    };
    let fb = AlignFrame {
        plane: PlaneRef::from_geometry(&guide.plane, geom)?,
        pyramid: guide.pyramid.as_ref()?,
    };
    let mut tiles: PairTiles = None;
    let _ = align_pair_observed(
        fa,
        fb,
        spots,
        cfg,
        Some(&mut |trace: &PairTrace| {
            if let Some(pass) = trace.fine_passes.first() {
                tiles = Some(
                    pass.stage
                        .measurements
                        .tiles
                        .iter()
                        .map(|t| t.observation)
                        .collect(),
                );
            }
        }),
    );
    tiles
}

/// The fine stage's fit over the tiles `keep` admits, as `fit_stage` computes
/// it: refuse below `min_tiles`, fit, drop residuals above the median plus
/// `outlier_mads` scaled MADs, refuse below `min_tiles`, refit.
pub(crate) fn fit_tiles(
    tiles: &[Option<Observation>],
    keep: &[bool],
    cfg: &AlignConfig,
    (i, j): (usize, usize),
) -> Option<AlignEdge> {
    let obs: Vec<Observation> = tiles
        .iter()
        .zip(keep)
        .filter(|(_, k)| **k)
        .filter_map(|(o, _)| *o)
        .collect();
    if obs.len() < cfg.min_tiles {
        return None;
    }
    let residuals = |obs: &[Observation], f: SimilarityParams| -> Vec<f32> {
        obs.iter()
            .map(|o| {
                let (ux, uy) = (o.ux as f64, o.uy as f64);
                let (px, py) = (f.ax + f.g * ux - f.rot * uy, f.ay + f.rot * ux + f.g * uy);
                let ex = o.dx as f64 - px;
                let ey = o.dy as f64 - py;
                (ex * ex + ey * ey).sqrt() as f32
            })
            .collect()
    };
    let f0 = fit_similarity(&obs)?;
    let res = residuals(&obs, f0);
    let mut sorted = res.clone();
    sorted.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let med = sorted[sorted.len() / 2];
    let mut devs: Vec<f32> = res.iter().map(|r| (r - med).abs()).collect();
    devs.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let mad = devs[devs.len() / 2].max(1e-3);
    let cut = med + cfg.outlier_mads * 1.4826 * mad;
    let kept: Vec<Observation> = obs
        .iter()
        .zip(&res)
        .filter(|(_, r)| **r <= cut)
        .map(|(o, _)| *o)
        .collect();
    if kept.len() < cfg.min_tiles {
        return None;
    }
    let fit = fit_similarity(&kept)?;
    let kres = residuals(&kept, fit);
    let rms = (kres.iter().map(|r| r * r).sum::<f32>() / kres.len() as f32).sqrt();
    let lever_rms = (kept
        .iter()
        .map(|o| (o.ux * o.ux + o.uy * o.uy) as f64)
        .sum::<f64>()
        / kept.len() as f64)
        .sqrt() as f32;
    Some(AlignEdge {
        i,
        j,
        t: Similarity::from_params(fit),
        rms: rms as f64,
        used: kept.len(),
        lever: lever_rms as f64,
    })
}

/// One plane-to-guide pair as measured: its tiles (and, under a plant, the
/// same pair against the planted guide frame).
#[derive(Clone, Debug)]
pub(crate) struct PairRecord {
    pub plane: usize,
    pub guide: usize,
    pub tiles: PairTiles,
    pub planted: Option<PairTiles>,
    /// Report mode only: whether [`fit_tiles`] on a fixed two-thirds subset
    /// equalled a direct measurement on that subset, bit for bit.
    pub verify: Option<bool>,
}

/// The fixed subset the report's on-data check measures directly.
fn verify_mask(len: usize, plane: usize) -> Vec<bool> {
    (0..len).map(|k| !(k + plane).is_multiple_of(3)).collect()
}

fn same_bits(a: Option<AlignEdge>, b: Option<AlignEdge>) -> bool {
    let key = |e: AlignEdge| {
        let mut v: Vec<u64> = [e.t.a.re, e.t.a.im, e.t.b.re, e.t.b.im, e.rms, e.lever]
            .map(f64::to_bits)
            .to_vec();
        v.extend([e.used as u64, e.i as u64, e.j as u64]);
        v
    };
    match (a, b) {
        (None, None) => true,
        (Some(a), Some(b)) => key(a) == key(b),
        _ => false,
    }
}

/// One plane-to-guide edge under a given gate.
#[derive(Clone, Copy, Debug)]
pub(crate) struct GuideEdge {
    pub plane: usize,
    pub guide: usize,
    /// Tiles the gate admitted (before the estimator's own refusals).
    pub sharp_tiles: usize,
    pub edge: Option<AlignEdge>,
}

/// Everything measured for the guide frames of one solve.
pub(crate) struct Measured {
    pub n: usize,
    pub cfg: AlignConfig,
    pub guides: Vec<GuideFrame>,
    pub positions: Vec<f64>,
    pub tuning: Tuning,
    pub spots: Vec<(usize, usize)>,
    /// Every plane's normalised tile energies, and each tile's best.
    pub energy: Vec<Vec<f32>>,
    pub best: Vec<f32>,
    pub guide_energy: Vec<Vec<f32>>,
    /// Every plane-to-guide pair within the measured window, by plane then
    /// guide.
    pub pairs: Vec<PairRecord>,
    /// Guide-to-guide edges, nodes `n + a`, `n + b`, `a < b`; refused omitted.
    pub guide_edges: Vec<AlignEdge>,
    /// Pairs of guides that were within the window of each other.
    pub guide_pairs: usize,
    pub plant: Option<Similarity>,
}

impl Measured {
    /// Plane-to-guide edges under a gate and a window (at most the measured
    /// one); `planted` reads the planted measurements instead.
    pub(crate) fn plane_edges(&self, sharp: f64, window: f64, planted: bool) -> Vec<GuideEdge> {
        let n = self.n;
        self.pairs
            .iter()
            .filter(|r| (self.guides[r.guide].position - self.positions[r.plane]).abs() <= window)
            .map(|r| {
                let keep = sharp_mask(&self.energy[r.plane], &self.best, sharp);
                let tiles = if planted {
                    r.planted.as_ref().and_then(|t| t.as_ref())
                } else {
                    r.tiles.as_ref()
                };
                let sharp_tiles = keep.iter().filter(|k| **k).count();
                GuideEdge {
                    plane: r.plane,
                    guide: r.guide,
                    sharp_tiles,
                    edge: tiles
                        .and_then(|t| fit_tiles(t, &keep, &self.cfg, (r.plane, n + r.guide))),
                }
            })
            .collect()
    }

    /// Every accepted guide edge at the configured gate and window, in a
    /// fixed order: plane edges by (plane, guide), then guide-to-guide edges.
    pub(crate) fn edges(&self) -> Vec<AlignEdge> {
        self.plane_edges(self.tuning.sharp, self.tuning.window, false)
            .iter()
            .filter_map(|g| g.edge)
            .chain(self.guide_edges.iter().copied())
            .collect()
    }

    pub(crate) fn nodes(&self) -> usize {
        self.n + self.guides.len()
    }
}

/// One plane's measurements: its tile energies and its guide pairs.
struct PlaneRecord {
    energy: Vec<f32>,
    pairs: Vec<PairRecord>,
}

/// The measuring side, built before the ladder and fed each plane the
/// ladder decodes ([`Session::on_frame`]), so no plane is decoded twice.
pub(crate) struct Session {
    cfg: AlignConfig,
    tuning: Tuning,
    guides: Vec<GuideFrame>,
    prepared: Vec<Prepared>,
    planted: Option<(Similarity, Vec<Prepared>)>,
    geom: PlaneGeometry,
    spots: Vec<(usize, usize)>,
    positions: Vec<f64>,
    pairs_of: Vec<Vec<usize>>,
    results: Vec<Mutex<Option<PlaneRecord>>>,
    /// Report mode: also measure a fixed subset directly ([`PairRecord::verify`]).
    verify: bool,
}

impl Session {
    /// Decode the guide frames and plan which planes pair with which.
    pub(crate) fn open(
        dir: &Path,
        paths: &[PathBuf],
        set: GuideSet,
        tuning: Tuning,
        cfg: &AlignConfig,
        threads: usize,
    ) -> Result<Self> {
        ensure!(
            cfg.fine_iters <= 1 && !cfg.warp_tiles,
            "guide edges fit tile subsets after one fine pass; this estimator iterates"
        );
        ensure!(!paths.is_empty(), "no planes to register to guide frames");
        let positions = super::guide_frames::plane_positions(dir, paths)?;
        let plant = plant_from_env()?;
        // The guide edges' own tile grid; only the fine grid differs, and the
        // pair estimator reads its tiles from the spot list, not the config.
        let cfg = &AlignConfig {
            fine_grid: tuning.grid,
            ..cfg.clone()
        };
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(threads)
            .build()
            .context("guide pool")?;
        let decoded: Vec<(PlaneGeometry, Vec<f32>)> = pool.install(|| {
            set.frames
                .par_iter()
                .map(super::guide_frames::decode_plane)
                .collect::<Result<_>>()
        })?;
        let geom = decoded[0].0;
        ensure!(
            decoded.iter().all(|(g, _)| *g == geom),
            "guide frames do not share a plane geometry"
        );
        let spots = ladder_spots(geom, &decoded[0].1, cfg)?;
        let tile = cfg.fine_tile;
        let planted = plant.map(|p| {
            let frames = pool.install(|| {
                decoded
                    .par_iter()
                    .map(|(_, plane)| {
                        prepare(
                            ladder_frame(geom, planted(plane, geom, p), cfg),
                            geom,
                            &spots,
                            tile,
                        )
                    })
                    .collect()
            });
            (p, frames)
        });
        let prepared: Vec<Prepared> = pool.install(|| {
            decoded
                .into_par_iter()
                .map(|(_, plane)| prepare(ladder_frame(geom, plane, cfg), geom, &spots, tile))
                .collect()
        });
        let pairs_of: Vec<Vec<usize>> = positions
            .iter()
            .map(|&p| {
                set.frames
                    .iter()
                    .enumerate()
                    .filter(|(_, g)| (g.position - p).abs() <= tuning.window)
                    .map(|(k, _)| k)
                    .collect()
            })
            .collect();
        let pairs: usize = pairs_of.iter().map(Vec::len).sum();
        eprintln!(
            "guide frames   : {} from {} ({:?} sweep, window {} units, sharp {}, grid {}x{}), \
             {pairs} plane pairs{}{}",
            set.frames.len(),
            set.source.display(),
            tuning.sweep,
            tuning.window,
            tuning.sharp,
            tuning.grid.0,
            tuning.grid.1,
            if tuning.position_offset != 0.0 {
                format!(", PLACEBO positions offset by {}", tuning.position_offset)
            } else {
                String::new()
            },
            if planted.is_some() {
                ", PLANT measured too"
            } else {
                ""
            }
        );
        let results = (0..paths.len()).map(|_| Mutex::new(None)).collect();
        Ok(Self {
            cfg: cfg.clone(),
            tuning,
            guides: set.frames,
            prepared,
            planted,
            geom,
            spots,
            positions,
            pairs_of,
            results,
            verify: std::env::var_os(GUIDE_REPORT_ENV).is_some(),
        })
    }

    fn measure_plane(&self, index: usize, frame: &LadderFrame) -> PlaneRecord {
        let energy = energies(&frame.plane, self.geom, &self.spots, self.cfg.fine_tile);
        let n = self.positions.len();
        let pairs = self.pairs_of[index]
            .par_iter()
            .map(|&k| {
                let guide = &self.prepared[k].frame;
                let tiles = observe_pair(frame, guide, self.geom, &self.spots, &self.cfg);
                let verify = self.verify.then(|| {
                    let mask = verify_mask(self.spots.len(), index);
                    let subset: Vec<(usize, usize)> = self
                        .spots
                        .iter()
                        .zip(&mask)
                        .filter(|(_, m)| **m)
                        .map(|(s, _)| *s)
                        .collect();
                    let direct =
                        measure_pair(frame, guide, self.geom, &subset, &self.cfg, (index, n + k));
                    let refit = tiles
                        .as_ref()
                        .and_then(|t| fit_tiles(t, &mask, &self.cfg, (index, n + k)));
                    same_bits(direct, refit)
                });
                PairRecord {
                    plane: index,
                    guide: k,
                    tiles,
                    planted: self.planted.as_ref().map(|(_, frames)| {
                        observe_pair(frame, &frames[k].frame, self.geom, &self.spots, &self.cfg)
                    }),
                    verify,
                }
            })
            .collect();
        PlaneRecord { energy, pairs }
    }

    /// The ladder's per-frame hook: this plane's tile energies, and its guide
    /// pairs measured on every tile, now, on the decoder thread, while the
    /// ladder holds its plane and pyramid. Every plane's energies are kept:
    /// they define each tile's best focus.
    pub(super) fn on_frame(&self, index: usize, geom: PlaneGeometry, frame: &LadderFrame) {
        if index >= self.results.len() || geom != self.geom {
            return;
        }
        let mut slot = self.results[index].lock().expect("guide results");
        if slot.is_none() {
            *slot = Some(self.measure_plane(index, frame));
        }
    }

    /// Measure what the ladder did not decode (a journalled ladder decodes
    /// nothing), then the guide-to-guide edges.
    pub(crate) fn finish(self, paths: &[PathBuf], threads: usize) -> Result<Measured> {
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(threads)
            .build()
            .context("guide pool")?;
        let missing: Vec<usize> = (0..paths.len())
            .filter(|&k| self.results[k].lock().expect("results").is_none())
            .collect();
        if !missing.is_empty() {
            eprintln!(
                "guide frames   : decoding {} planes the ladder did not",
                missing.len()
            );
        }
        pool.install(|| {
            missing.par_iter().try_for_each(|&k| -> Result<()> {
                let raw = strehl_raw::decode(&paths[k])
                    .with_context(|| format!("decoding {}", paths[k].display()))?;
                let (g, plane) = super::alignment_plane(&raw);
                ensure!(
                    g == self.geom,
                    "plane {k} and the guide frames differ in size"
                );
                let frame = ladder_frame(g, plane, &self.cfg);
                let r = self.measure_plane(k, &frame);
                *self.results[k].lock().expect("results") = Some(r);
                Ok(())
            })
        })?;
        let n = paths.len();
        let mut gpairs = Vec::new();
        for a in 0..self.guides.len() {
            for b in a + 1..self.guides.len() {
                if (self.guides[a].position - self.guides[b].position).abs() <= self.tuning.window {
                    gpairs.push((a, b));
                }
            }
        }
        let guide_edges: Vec<AlignEdge> = pool.install(|| {
            gpairs
                .par_iter()
                .filter_map(|&(a, b)| {
                    measure_pair(
                        &self.prepared[a].frame,
                        &self.prepared[b].frame,
                        self.geom,
                        &self.spots,
                        &self.cfg,
                        (n + a, n + b),
                    )
                })
                .collect()
        });
        let mut energy = Vec::with_capacity(n);
        let mut pairs = Vec::new();
        for slot in self.results {
            let r = slot
                .into_inner()
                .expect("results")
                .expect("every plane measured");
            energy.push(r.energy);
            pairs.extend(r.pairs);
        }
        let mut best = vec![0f32; self.spots.len()];
        for e in &energy {
            for (b, v) in best.iter_mut().zip(e) {
                *b = b.max(*v);
            }
        }
        let measured = Measured {
            n,
            cfg: self.cfg,
            guide_energy: self.prepared.iter().map(|p| p.energy.clone()).collect(),
            guides: self.guides,
            positions: self.positions,
            tuning: self.tuning,
            spots: self.spots,
            energy,
            best,
            pairs,
            guide_edges,
            guide_pairs: gpairs.len(),
            plant: self.planted.map(|(p, _)| p),
        };
        let edges = measured.plane_edges(measured.tuning.sharp, measured.tuning.window, false);
        eprintln!(
            "guide frames   : {}/{} plane edges and {}/{} guide-to-guide edges accepted",
            edges.iter().filter(|e| e.edge.is_some()).count(),
            edges.len(),
            measured.guide_edges.len(),
            measured.guide_pairs
        );
        Ok(measured)
    }
}

// ===========================================================================
// the solve
// ===========================================================================

/// One least squares over plane edges and guide edges: the plane track
/// `0..n` keeps the ordinary smoothness prior; each guide frame is a node of
/// its own that no prior touches. Placements of `nodes` frames.
pub(crate) fn solve(
    edges: &[AlignEdge],
    n: usize,
    nodes: usize,
    opts: &GlobalOptions,
    reference: usize,
) -> Option<Placement> {
    let mut tracks: Vec<Vec<usize>> = vec![(0..n).collect()];
    tracks.extend((n..nodes).map(|k| vec![k]));
    solve_global_in_tracks(edges, nodes, opts, reference, &tracks).ok()
}

/// M10's test set among **plane** edges only (a guide edge is never a test
/// edge; its node index is not a plane index).
fn is_m10_test(e: &AlignEdge, n: usize) -> bool {
    e.j < n && super::heldout_is_test(e)
}

fn is_span32_test(e: &AlignEdge, n: usize) -> bool {
    e.j < n && super::rotation::is_test_span32(e)
}

/// Median worst-corner error of the test edges against a solve trained on
/// everything else (guide edges included), and the rows.
fn heldout(
    edges: &[AlignEdge],
    n: usize,
    nodes: usize,
    opts: &GlobalOptions,
    reference: usize,
    is_test: &dyn Fn(&AlignEdge) -> bool,
) -> (Option<f64>, Vec<strehl_core::align::EdgeError>) {
    let (train, test): (Vec<AlignEdge>, Vec<AlignEdge>) =
        edges.iter().copied().partition(|e| !is_test(e));
    if train.is_empty() || test.is_empty() {
        return (None, Vec::new());
    }
    let Some(g) = solve(&train, n, nodes, opts, reference) else {
        return (None, Vec::new());
    };
    let rows = edge_errors(&g, &test, opts.geometry);
    let mut e: Vec<f64> = rows.iter().map(|r| r.err).collect();
    e.sort_by(f64::total_cmp);
    (e.get(e.len() / 2).copied(), rows)
}

/// The edges of the reference's measured component over all nodes.
fn component(edges: &[AlignEdge], nodes: usize, reference: usize) -> Vec<AlignEdge> {
    let admitted = reachable_from(edges, nodes, reference);
    edges
        .iter()
        .copied()
        .filter(|e| e.i < nodes && e.j < nodes && admitted[e.i] && admitted[e.j])
        .collect()
}

/// The guided solve the sidecar carries: placements of the `n` planes,
/// the M10 held-out figure (guide edges in training), and a note.
pub(crate) struct Guided {
    pub placements: Placement,
    pub heldout: Option<f64>,
    pub note: String,
}

pub(crate) fn solve_guided(
    ladder: &[AlignEdge],
    measured: &Measured,
    opts: &GlobalOptions,
    reference: usize,
) -> Result<Guided> {
    let n = measured.n;
    let nodes = measured.nodes();
    let mut edges = ladder.to_vec();
    edges.extend(measured.edges());
    let full = solve(&edges, n, nodes, opts, reference)
        .context("the guided global system is not full rank")?;
    let comp = component(&edges, nodes, reference);
    let (heldout, _) = heldout(&comp, n, nodes, opts, reference, &|e| is_m10_test(e, n));
    let unplaced: Vec<&str> = measured
        .guides
        .iter()
        .enumerate()
        .filter(|(k, _)| full[n + k].is_none())
        .map(|(_, g)| g.name.as_str())
        .collect();
    if !unplaced.is_empty() {
        eprintln!(
            "guide frames   : {} not connected to the reference by any measured edge: {}",
            unplaced.len(),
            unplaced.join(", ")
        );
    }
    let accepted = measured
        .plane_edges(measured.tuning.sharp, measured.tuning.window, false)
        .iter()
        .filter(|e| e.edge.is_some())
        .count();
    let note = format!(
        "; guide frames N3 ({GUIDE_ALIGN_ENV}=on): {} guides ({:?} sweep), {accepted} plane and \
         {} guide edges, window {} units, sharp ratio {}, {} unplaced guides; held-out is M10's \
         test set of plane edges with guide edges in training",
        measured.guides.len(),
        measured.tuning.sweep,
        measured.guide_edges.len(),
        measured.tuning.window,
        measured.tuning.sharp,
        unplaced.len()
    ) + &if measured.tuning.position_offset != 0.0 {
        format!(
            "; PLACEBO guide positions offset by {}",
            measured.tuning.position_offset
        )
    } else {
        String::new()
    };
    Ok(Guided {
        placements: full[..n].to_vec(),
        heldout,
        note,
    })
}

// ===========================================================================
// the research report (`strehl align` with STREHL_GUIDE_REPORT)
// ===========================================================================

fn rebased(p: &Placement, reference: usize) -> Placement {
    let inv = p.get(reference).copied().flatten().and_then(|t| t.invert());
    p.iter()
        .map(|t| match (t, inv) {
            (Some(t), Some(inv)) => Some(inv.then(*t)),
            _ => None,
        })
        .collect()
}

#[derive(Serialize)]
struct Params {
    scale_ppm: f64,
    rotation_mrad: f64,
    tx_px: f64,
    ty_px: f64,
}

fn params(t: Similarity) -> Params {
    Params {
        scale_ppm: (t.scale() - 1.0) * 1e6,
        rotation_mrad: t.rotation() * 1e3,
        tx_px: t.b.re,
        ty_px: t.b.im,
    }
}

#[derive(Serialize)]
struct NodeRow {
    node: usize,
    placed: bool,
    #[serde(flatten)]
    p: Option<Params>,
}

#[derive(Serialize)]
struct HeldRow {
    i: usize,
    j: usize,
    span: usize,
    err_px: f64,
    err_scale_px: f64,
    err_trans_px: f64,
}

fn held_rows(rows: &[strehl_core::align::EdgeError]) -> Vec<HeldRow> {
    rows.iter()
        .map(|r| HeldRow {
            i: r.i,
            j: r.j,
            span: r.span,
            err_px: r.err,
            err_scale_px: r.err_scale,
            err_trans_px: r.err_trans,
        })
        .collect()
}

#[derive(Serialize)]
struct ConsistencyRow {
    guide: usize,
    plane: usize,
    /// Worst-corner distance between where this plane's placement and its
    /// edge put the guide frame, and where all of the guide's planes put it.
    err_px: f64,
    err_scale_px: f64,
    err_trans_px: f64,
    inlier: bool,
}

/// How consistently `placement` (rebased to the reference) places the planes
/// a guide frame sees, measured through that guide frame's own edges: each
/// edge `p -> g` says the guide sits at `P_p then t`; the guide's fitted
/// placement is their mean (the least-squares node for fixed planes), refit
/// once without residuals above three times the median.
fn consistency(
    placement: &Placement,
    edges: &[AlignEdge],
    guide: usize,
    geom: PlaneGeometry,
) -> Vec<ConsistencyRow> {
    let views: Vec<(usize, Similarity)> = edges
        .iter()
        .filter_map(|e| Some((e.i, placement.get(e.i).copied().flatten()?.then(e.t))))
        .collect();
    if views.len() < 2 {
        return Vec::new();
    }
    let mean = |keep: &dyn Fn(usize) -> bool| {
        let (mut a, mut b, mut c) = (Cx::ZERO, Cx::ZERO, 0usize);
        for (k, (_, v)) in views.iter().enumerate() {
            if keep(k) {
                a = a + v.a;
                b = b + v.b;
                c += 1;
            }
        }
        let s = 1.0 / c.max(1) as f64;
        Similarity {
            a: a.scale(s),
            b: b.scale(s),
        }
    };
    let first = mean(&|_| true);
    let mut r: Vec<f64> = views
        .iter()
        .map(|(_, v)| v.corner_err(first, geom))
        .collect();
    let mut sorted = r.clone();
    sorted.sort_by(f64::total_cmp);
    let cut = 3.0 * sorted[sorted.len() / 2].max(1e-6);
    let fitted = mean(&|k| r[k] <= cut);
    r = views
        .iter()
        .map(|(_, v)| v.corner_err(fitted, geom))
        .collect();
    views
        .iter()
        .zip(&r)
        .map(|((p, v), err)| {
            let (s, t) = v.corner_err_parts(fitted, geom);
            ConsistencyRow {
                guide,
                plane: *p,
                err_px: *err,
                err_scale_px: s,
                err_trans_px: t,
                inlier: *err <= cut,
            }
        })
        .collect()
}

#[derive(Serialize)]
struct ArmReport {
    name: String,
    guides: Vec<usize>,
    edges: usize,
    placed_planes: usize,
    placed_guides: usize,
    m10_median_px: Option<f64>,
    m10: Vec<HeldRow>,
    span32_median_px: Option<f64>,
    span32: Vec<HeldRow>,
    /// Per guide frame: scored against a solve without that guide's edges
    /// when the arm contains it (leave one guide out), else the arm's solve.
    consistency: Vec<ConsistencyRow>,
    planes: Vec<NodeRow>,
    guide_nodes: Vec<NodeRow>,
    /// Bit-identity of the arm's plane placements with the ordinary solve
    /// (meaningful for the `none` arm).
    planes_bit_identical_to_ordinary: bool,
}

#[derive(Serialize)]
struct GuideRow {
    index: usize,
    node: usize,
    name: String,
    position: f64,
    when: &'static str,
    f_number: Option<f64>,
    iso: Option<f64>,
    shutter_s: Option<f64>,
}

#[derive(Serialize)]
struct PlaneEdgeRow {
    plane: usize,
    guide: usize,
    sharp_tiles: usize,
    accepted: bool,
    used: Option<usize>,
    rms_px: Option<f64>,
    #[serde(flatten)]
    p: Option<Params>,
}

#[derive(Serialize)]
struct GuideGuideRow {
    a: usize,
    b: usize,
    used: usize,
    rms_px: f64,
    #[serde(flatten)]
    p: Params,
}

#[derive(Serialize)]
struct PlantReport {
    planted: Params,
    /// Per accepted pair: `t^-1 then t'`, the plant as the estimator reads it.
    recovered: Vec<PlantRow>,
    /// The guided (all guides) solve's guide nodes, planted against not.
    nodes: Vec<PlantNode>,
    /// Largest change of any plane's placement between the two solves,
    /// worst corner px.
    plane_shift_max_px: Option<f64>,
}

#[derive(Serialize)]
struct PlantRow {
    plane: usize,
    guide: usize,
    #[serde(flatten)]
    p: Params,
}

#[derive(Serialize)]
struct PlantNode {
    guide: usize,
    #[serde(flatten)]
    p: Params,
}

#[derive(Serialize)]
struct Report<'a> {
    stack: &'a str,
    frames: usize,
    reference: usize,
    plane: [usize; 2],
    corner_radius_px: f64,
    tuning: Tuning,
    positions: &'a [f64],
    guides: Vec<GuideRow>,
    ladder_edges: usize,
    /// The fine grid's tile origins, and every plane's normalised band
    /// energy per tile (plane-major), each tile's best, each guide's.
    spots: &'a [(usize, usize)],
    energy: &'a [Vec<f32>],
    best: &'a [f32],
    guide_energy: &'a [Vec<f32>],
    /// Plane-to-guide edges at the configured gate and window.
    plane_edges: Vec<PlaneEdgeRow>,
    guide_edges: Vec<GuideGuideRow>,
    guide_pairs: usize,
    /// On-data check of the subset refit: pairs whose fixed two-thirds subset
    /// was measured directly as well, and how many differed in any bit.
    subset_checked: usize,
    subset_mismatched: usize,
    /// Per measured pair (plane, guide): which grid tiles correlated, one
    /// character per tile (`1` correlated, `0` refused), or `-` when the
    /// coarse ladder failed.
    pair_tiles: Vec<(usize, usize, String)>,
    arms: Vec<ArmReport>,
    plant: Option<PlantReport>,
}

/// Relabel each plane edge of a guide to another plane that guide also has
/// an edge with (a seeded permutation per guide): the placebo arm. The
/// measurements are real; the correspondence is wrong.
fn relabelled(edges: &[AlignEdge], n: usize, seed: u64) -> Vec<AlignEdge> {
    let mut out: Vec<AlignEdge> = edges
        .iter()
        .copied()
        .filter(|e| e.j < n || e.i >= n)
        .collect();
    let mut guides: Vec<usize> = edges
        .iter()
        .filter(|e| e.i < n && e.j >= n)
        .map(|e| e.j)
        .collect();
    guides.sort_unstable();
    guides.dedup();
    let mut state = seed.max(1);
    let mut next = || {
        // xorshift64*: a fixed, dependency-free sequence.
        state ^= state >> 12;
        state ^= state << 25;
        state ^= state >> 27;
        state.wrapping_mul(0x2545_f491_4f6c_dd1d)
    };
    for g in guides {
        let mine: Vec<AlignEdge> = edges
            .iter()
            .copied()
            .filter(|e| e.i < n && e.j == g)
            .collect();
        let mut planes: Vec<usize> = mine.iter().map(|e| e.i).collect();
        for k in (1..planes.len()).rev() {
            let r = (next() % (k as u64 + 1)) as usize;
            planes.swap(k, r);
        }
        for (e, p) in mine.iter().zip(planes) {
            out.push(AlignEdge { i: p, ..*e });
        }
    }
    out
}

/// One arm's inputs: which guide frames enter, and their training edges.
struct ArmSpec<'a> {
    name: String,
    members: Vec<usize>,
    /// Guide edges available to this arm (filtered to `members` here).
    guide_edges: &'a [AlignEdge],
    placebo: bool,
}

/// What every arm shares: the ladder, the solve options and the scoring
/// edges (the configured gate's plane-to-guide edges, the same for all arms).
struct ArmCommon<'a> {
    n: usize,
    nodes: usize,
    ladder: &'a [AlignEdge],
    truth: &'a [AlignEdge],
    opts: &'a GlobalOptions,
    reference: usize,
    ordinary: &'a Placement,
}

fn arm(spec: &ArmSpec<'_>, c: &ArmCommon<'_>) -> ArmReport {
    let (n, nodes, reference, opts) = (c.n, c.nodes, c.reference, c.opts);
    let members = &spec.members;
    let keep = |e: &AlignEdge| {
        let ok = |k: usize| k < n || members.contains(&(k - n));
        ok(e.i) && ok(e.j)
    };
    let mut guide_part: Vec<AlignEdge> = spec.guide_edges.iter().copied().filter(keep).collect();
    if spec.placebo {
        guide_part = relabelled(&guide_part, n, 0x5eed_0003);
    }
    let mut edges = c.ladder.to_vec();
    edges.extend(guide_part.iter().copied());
    let geom = opts.geometry;
    let full = solve(&edges, n, nodes, opts, reference).unwrap_or_else(|| vec![None; nodes]);
    let comp = component(&edges, nodes, reference);
    let (m10_median_px, m10) = heldout(&comp, n, nodes, opts, reference, &|e| is_m10_test(e, n));
    let (span32_median_px, span32) =
        heldout(&comp, n, nodes, opts, reference, &|e| is_span32_test(e, n));
    let full_r = rebased(&full, reference);
    let guides: Vec<usize> = {
        let mut g: Vec<usize> = c
            .truth
            .iter()
            .filter(|e| e.j >= n)
            .map(|e| e.j - n)
            .collect();
        g.sort_unstable();
        g.dedup();
        g
    };
    let consistency_rows: Vec<ConsistencyRow> = guides
        .par_iter()
        .flat_map_iter(|&g| {
            let node = n + g;
            let test: Vec<AlignEdge> = c
                .truth
                .iter()
                .copied()
                .filter(|e| e.i < n && e.j == node)
                .collect();
            let placement = if members.contains(&g) {
                let train: Vec<AlignEdge> = edges
                    .iter()
                    .copied()
                    .filter(|e| e.i != node && e.j != node)
                    .collect();
                solve(&train, n, nodes, opts, reference)
                    .map(|p| rebased(&p, reference))
                    .unwrap_or_else(|| vec![None; nodes])
            } else {
                full_r.clone()
            };
            consistency(&placement, &test, g, geom)
        })
        .collect();
    let row = |node: usize, t: Option<Similarity>| NodeRow {
        node,
        placed: t.is_some(),
        p: t.map(params),
    };
    ArmReport {
        name: spec.name.clone(),
        guides: members.clone(),
        edges: edges.len(),
        placed_planes: full[..n].iter().filter(|t| t.is_some()).count(),
        placed_guides: full[n..].iter().filter(|t| t.is_some()).count(),
        m10_median_px,
        m10: held_rows(&m10),
        span32_median_px,
        span32: held_rows(&span32),
        consistency: consistency_rows,
        planes: (0..n).map(|k| row(k, full_r[k])).collect(),
        guide_nodes: (n..nodes).map(|k| row(k, full_r[k])).collect(),
        planes_bit_identical_to_ordinary: full[..n] == c.ordinary[..],
    }
}

fn accepted(edges: &[GuideEdge], guide_edges: &[AlignEdge]) -> Vec<AlignEdge> {
    edges
        .iter()
        .filter_map(|g| g.edge)
        .chain(guide_edges.iter().copied())
        .collect()
}

/// Write the arms report: the ordinary solve and guided solves over each
/// sweep, gate and window variants, the relabel placebo, the direct guide
/// walk and the plant.
pub(crate) fn write_report(
    path: &Path,
    stack: &str,
    ladder: &[AlignEdge],
    measured: &Measured,
    opts: &GlobalOptions,
    reference: usize,
    ordinary: &Placement,
) -> Result<()> {
    let n = measured.n;
    let geom = opts.geometry;
    let t = measured.tuning;
    let plane_edges = measured.plane_edges(t.sharp, t.window, false);
    let truth = accepted(&plane_edges, &measured.guide_edges);
    let by_when = |w: When| -> Vec<usize> {
        (0..measured.guides.len())
            .filter(|&k| measured.guides[k].when == w)
            .collect()
    };
    let all: Vec<usize> = (0..measured.guides.len()).collect();
    let common = ArmCommon {
        n,
        nodes: measured.nodes(),
        ladder,
        truth: &truth,
        opts,
        reference,
        ordinary,
    };
    let spec = |name: &str, members: &[usize], guide_edges, placebo| ArmSpec {
        name: name.to_string(),
        members: members.to_vec(),
        guide_edges,
        placebo,
    };
    let mut specs = vec![spec("none", &[], &truth[..], false)];
    let before = by_when(When::Before);
    let after = by_when(When::After);
    if !before.is_empty() && before.len() < all.len() {
        specs.push(spec("before", &before, &truth[..], false));
    }
    if !after.is_empty() && after.len() < all.len() {
        specs.push(spec("after", &after, &truth[..], false));
    }
    specs.push(spec("all", &all, &truth[..], false));
    specs.push(spec("placebo-relabel", &all, &truth[..], true));
    // Gate and window variants of the all-guides arm, refitted from the same
    // tile measurements (nothing is measured again).
    let gates: Vec<(String, Vec<AlignEdge>)> = [0.0, 0.25, 0.75]
        .into_iter()
        .filter(|&s| s != t.sharp)
        .map(|s| {
            (
                format!("all-sharp-{s}"),
                accepted(
                    &measured.plane_edges(s, t.window, false),
                    &measured.guide_edges,
                ),
            )
        })
        .chain([300.0].into_iter().filter(|&w| w < t.window).map(|w| {
            (
                format!("all-window-{w}"),
                accepted(
                    &measured.plane_edges(t.sharp, w, false),
                    &measured.guide_edges,
                ),
            )
        }))
        .collect();
    for (name, edges) in &gates {
        specs.push(spec(name, &all, &edges[..], false));
    }
    let arms: Vec<ArmReport> = specs.iter().map(|s| arm(s, &common)).collect();

    let plant = measured.plant.map(|p| {
        let planted = measured.plane_edges(t.sharp, t.window, true);
        let recovered = plane_edges
            .iter()
            .zip(&planted)
            .filter_map(|(a, b)| {
                let (ta, tb) = (a.edge?.t, b.edge?.t);
                Some(PlantRow {
                    plane: a.plane,
                    guide: a.guide,
                    p: params(ta.invert()?.then(tb)),
                })
            })
            .collect();
        let mut planted_edges = ladder.to_vec();
        planted_edges.extend(planted.iter().filter_map(|e| e.edge));
        let mut plain_edges = ladder.to_vec();
        plain_edges.extend(plane_edges.iter().filter_map(|e| e.edge));
        let nodes = measured.nodes();
        let a = solve(&plain_edges, n, nodes, opts, reference).map(|p| rebased(&p, reference));
        let b = solve(&planted_edges, n, nodes, opts, reference).map(|p| rebased(&p, reference));
        let (nodes_rows, shift) = match (a, b) {
            (Some(a), Some(b)) => {
                let rows = (0..measured.guides.len())
                    .filter_map(|g| {
                        let (x, y) = (a[n + g]?, b[n + g]?);
                        Some(PlantNode {
                            guide: g,
                            p: params(x.invert()?.then(y)),
                        })
                    })
                    .collect();
                let shift = (0..n)
                    .filter_map(|k| Some(a[k]?.corner_err(b[k]?, geom)))
                    .fold(None, |m: Option<f64>, v| Some(m.map_or(v, |m| m.max(v))));
                (rows, shift)
            }
            _ => (Vec::new(), None),
        };
        PlantReport {
            planted: params(p),
            recovered,
            nodes: nodes_rows,
            plane_shift_max_px: shift,
        }
    });
    let checks: Vec<bool> = measured.pairs.iter().filter_map(|r| r.verify).collect();
    let report = Report {
        stack,
        frames: n,
        reference,
        plane: [geom.width, geom.height],
        corner_radius_px: corner_radius(geom),
        tuning: t,
        positions: &measured.positions,
        guides: measured
            .guides
            .iter()
            .enumerate()
            .map(|(k, g)| GuideRow {
                index: k,
                node: n + k,
                name: g.name.clone(),
                position: g.position,
                when: g.when.name(),
                f_number: g.f_number,
                iso: g.iso,
                shutter_s: g.shutter_s,
            })
            .collect(),
        ladder_edges: ladder.len(),
        spots: &measured.spots,
        energy: &measured.energy,
        best: &measured.best,
        guide_energy: &measured.guide_energy,
        plane_edges: plane_edges
            .iter()
            .map(|e| PlaneEdgeRow {
                plane: e.plane,
                guide: e.guide,
                sharp_tiles: e.sharp_tiles,
                accepted: e.edge.is_some(),
                used: e.edge.map(|x| x.used),
                rms_px: e.edge.map(|x| x.rms),
                p: e.edge.map(|x| params(x.t)),
            })
            .collect(),
        guide_edges: measured
            .guide_edges
            .iter()
            .map(|e| GuideGuideRow {
                a: e.i - n,
                b: e.j - n,
                used: e.used,
                rms_px: e.rms,
                p: params(e.t),
            })
            .collect(),
        guide_pairs: measured.guide_pairs,
        subset_checked: checks.len(),
        subset_mismatched: checks.iter().filter(|ok| !**ok).count(),
        pair_tiles: measured
            .pairs
            .iter()
            .map(|r| {
                let s = match &r.tiles {
                    None => "-".to_string(),
                    Some(t) => t
                        .iter()
                        .map(|o| if o.is_some() { '1' } else { '0' })
                        .collect(),
                };
                (r.plane, r.guide, s)
            })
            .collect(),
        arms,
        plant,
    };
    let json = serde_json::to_string(&report).context("guide report")?;
    std::fs::write(path, json).with_context(|| format!("writing {}", path.display()))?;
    println!("  wrote guide report {}", path.display());
    Ok(())
}

/// The parameters of a similarity, for tests and reports.
#[allow(dead_code)]
pub(crate) fn similarity_of(ppm: f64, mrad: f64, dx: f64, dy: f64) -> Similarity {
    let (s, r) = (1.0 + ppm * 1e-6, mrad * 1e-3);
    Similarity::from_params(SimilarityParams {
        ax: dx,
        ay: dy,
        g: s * r.cos() - 1.0,
        rot: s * r.sin(),
    })
}

#[cfg(test)]
#[path = "guide-align-tests.rs"]
mod tests;

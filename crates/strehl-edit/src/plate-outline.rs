//! The subject's outline for the plate tool: its box in any turned frame and
//! its long axis.
//!
//! There is no detector here. The outline is what the photograph's own ground
//! key keeps at full light, or the outline the capture saved. Small parts
//! (dust the key let through) are left out by size. The axis is the body's:
//! legs and antennae are opened away, the body's main direction gives a
//! start, and mirror symmetry refines it (`qf-plate`, 2026-12-23; the rule of
//! the trial `qf-plates`).
use crate::{BackdropKey, DevelopmentRecipe, LinearImage, Neighbourhood, Plate};
use anyhow::{Result, bail, ensure};
use rayon::prelude::*;
use std::sync::atomic::{AtomicBool, Ordering};

/// The outline's grid: this many cells along the long edge (4 px each on the
/// 9504 px master).
const CELLS: f64 = 2376.0;
/// A part smaller than this share of the photograph is not the subject.
const LEAST_PART: f64 = 1.33e-3;
/// The opening's radius, as a share of the largest disc inside the outline.
const OPENING: f32 = 0.27;
const BAND_CELLS: usize = 64;

/// What the outline was read from.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum OutlineSource {
    Key(BackdropKey),
    Capture,
}

#[derive(Clone, Debug, PartialEq)]
pub struct SubjectOutline {
    pub photo: [u32; 2],
    pub source: OutlineSource,
    /// The convex hull of the outline's cells, photograph pixels: enough for
    /// its box at any angle.
    pub hull: Vec<[f64; 2]>,
    /// Cell side in photograph pixels.
    pub cell: f64,
    /// The outline's share of the photograph, and its parts.
    pub share: f64,
    pub parts: usize,
    /// One end of the long axis, degrees clockwise from the photograph's up,
    /// 0 to 180. Nobody has said which end is the head.
    pub axis_deg: f64,
    /// The two ends of the outline along the axis, photograph pixels: the
    /// first lies towards `axis_deg`.
    pub ends: [[f64; 2]; 2],
    /// The body's length over its width. Near 1 the axis is a guess.
    pub elongation: f64,
}

impl SubjectOutline {
    /// The outline's box in the finished picture of a frame turned as `plate`
    /// is: its centre in photograph pixels and its width and height.
    pub fn bounds(&self, plate: &Plate) -> ([f64; 2], [f64; 2]) {
        let mut lo = [f64::INFINITY; 2];
        let mut hi = [f64::NEG_INFINITY; 2];
        for p in &self.hull {
            let q = plate.from_photo(*p);
            for i in 0..2 {
                lo[i] = lo[i].min(q[i]);
                hi[i] = hi[i].max(q[i]);
            }
        }
        let centre = plate.to_photo([(lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5]);
        (
            centre,
            [hi[0] - lo[0] + self.cell, hi[1] - lo[1] + self.cell],
        )
    }

    /// The outline comes to the photograph's edge (within a cell and a half):
    /// it may hold ground, or lack a part of the subject.
    pub fn reaches_edge(&self) -> bool {
        self.hull.iter().any(|p| {
            (0..2).any(|i| {
                p[i] < 1.5 * self.cell || p[i] > f64::from(self.photo[i]) - 1.5 * self.cell
            })
        })
    }

    /// The clockwise turn of the picture that puts one end of the axis up:
    /// the end at `axis_deg`, or with `other` the opposite one.
    pub fn turn_for(&self, other: bool) -> f64 {
        let end = if other {
            self.axis_deg + 180.0
        } else {
            self.axis_deg
        };
        (-end).rem_euclid(360.0)
    }
}

/// The outline the photograph's own key keeps. `Ok(None)` without a key.
/// `Err` says why the key gives no outline.
pub fn subject_outline(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    cancel: &AtomicBool,
) -> Result<Option<SubjectOutline>> {
    let Some(backdrop) = recipe.backdrop.filter(|b| b.enabled) else {
        return Ok(None);
    };
    image.validate()?;
    let stage = Neighbourhood::new(image, recipe);
    let (w, h) = (image.width as usize, image.height as usize);
    let cell = (w.max(h) as f64 / CELLS).round().max(1.0) as usize;
    let grid = [w.div_ceil(cell), h.div_ceil(cell)];
    let mut mask = vec![false; grid[0] * grid[1]];
    for (band, rows) in mask.chunks_mut(grid[0] * BAND_CELLS).enumerate() {
        ensure!(!cancel.load(Ordering::Relaxed), "stopped");
        let top = band * BAND_CELLS * cell;
        let deep = (rows.len() / grid[0] * cell).min(h - top);
        let kept = stage.kept([0, top as i64], [w, deep]);
        rows.par_chunks_mut(grid[0])
            .enumerate()
            .for_each(|(row, line)| {
                let y0 = row * cell;
                let y1 = (y0 + cell).min(deep);
                for (col, out) in line.iter_mut().enumerate() {
                    let x0 = col * cell;
                    let x1 = (x0 + cell).min(w);
                    let n = (y0..y1)
                        .map(|y| kept[y * w + x0..y * w + x1].iter().filter(|k| **k).count())
                        .sum::<usize>();
                    *out = 2 * n > (y1 - y0) * (x1 - x0);
                }
            });
    }
    analyse(
        mask,
        grid,
        cell as f64,
        [image.width, image.height],
        OutlineSource::Key(backdrop.key),
        cancel,
    )
    .map(Some)
}

/// The outline of a polygon in photograph fractions: the capture's own.
pub fn outline_from_polygon(
    points: &[[f32; 2]],
    photo: [u32; 2],
    cancel: &AtomicBool,
) -> Result<SubjectOutline> {
    ensure!(points.len() >= 3, "the capture's outline has no area");
    let cell = (f64::from(photo[0].max(photo[1])) / CELLS).round().max(1.0);
    let grid = photo.map(|n| (f64::from(n) / cell).ceil() as usize);
    let p: Vec<[f64; 2]> = points
        .iter()
        .map(|p| std::array::from_fn(|i| f64::from(p[i]) * f64::from(photo[i]) / cell))
        .collect();
    let mut mask = vec![false; grid[0] * grid[1]];
    // Even-odd fill at the cells' centres.
    for (row, line) in mask.chunks_mut(grid[0]).enumerate() {
        let y = row as f64 + 0.5;
        let mut cuts: Vec<f64> = (0..p.len())
            .filter_map(|i| {
                let (a, b) = (p[i], p[(i + 1) % p.len()]);
                ((a[1] <= y) != (b[1] <= y))
                    .then(|| a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
            })
            .collect();
        cuts.sort_by(f64::total_cmp);
        for pair in cuts.as_chunks::<2>().0 {
            let lo = (pair[0] - 0.5).ceil().max(0.0) as usize;
            let hi = ((pair[1] - 0.5).floor() + 1.0).clamp(0.0, grid[0] as f64) as usize;
            if lo < hi {
                line[lo..hi].fill(true);
            }
        }
    }
    analyse(mask, grid, cell, photo, OutlineSource::Capture, cancel)
}

fn analyse(
    mut mask: Vec<bool>,
    grid: [usize; 2],
    cell: f64,
    photo: [u32; 2],
    source: OutlineSource,
    cancel: &AtomicBool,
) -> Result<SubjectOutline> {
    let parts = keep_large_parts(&mut mask, grid);
    let cells = mask.iter().filter(|m| **m).count();
    if cells == 0 {
        bail!("the key keeps nothing large enough to be the subject");
    }
    let share = cells as f64 / mask.len() as f64;
    ensure!(
        share < 0.97,
        "the key keeps the whole photograph, so it draws no outline"
    );
    let centre_of = |x: usize, y: usize| [(x as f64 + 0.5) * cell, (y as f64 + 0.5) * cell];
    let mut points = Vec::new();
    for (y, line) in mask.chunks(grid[0]).enumerate() {
        if let Some(first) = line.iter().position(|m| *m) {
            let last = line.iter().rposition(|m| *m).unwrap_or(first);
            points.push(centre_of(first, y));
            points.push(centre_of(last, y));
        }
    }
    let hull = convex_hull(points);
    ensure!(!cancel.load(Ordering::Relaxed), "stopped");

    // The body on cells twice as wide: legs opened away.
    let half = [grid[0].div_ceil(2), grid[1].div_ceil(2)];
    let coarse: Vec<bool> = (0..half[0] * half[1])
        .map(|i| {
            let x = (i % half[0] * 2 + 1).min(grid[0] - 1);
            let y = (i / half[0] * 2 + 1).min(grid[1] - 1);
            mask[y * grid[0] + x]
        })
        .collect();
    let body = body_of(&coarse, half);
    ensure!(!cancel.load(Ordering::Relaxed), "stopped");
    let (axis_deg, elongation) = long_axis(&body, half)?;

    // The outline's ends along the axis, on the line through its box.
    let upright = Plate::whole().with_picture_turn(photo, -axis_deg);
    let mut outline = SubjectOutline {
        photo,
        source,
        hull,
        cell,
        share,
        parts,
        axis_deg,
        ends: [[0.0; 2]; 2],
        elongation,
    };
    let (centre, size) = outline.bounds(&upright);
    outline.ends = [-0.5, 0.5].map(|s| {
        let d = upright.to_photo([0.0, size[1] * s]);
        [centre[0] + d[0], centre[1] + d[1]]
    });
    Ok(outline)
}

/// Leave only the parts (joined over corners) of at least [`LEAST_PART`].
fn keep_large_parts(mask: &mut [bool], [w, h]: [usize; 2]) -> usize {
    let least = (LEAST_PART * mask.len() as f64).max(1.0) as usize;
    let mut seen = vec![false; mask.len()];
    let mut stack = Vec::new();
    let mut part = Vec::new();
    let mut parts = 0;
    for start in 0..mask.len() {
        if !mask[start] || seen[start] {
            continue;
        }
        part.clear();
        seen[start] = true;
        stack.push(start);
        while let Some(i) = stack.pop() {
            part.push(i);
            let (x, y) = (i % w, i / w);
            for ny in y.saturating_sub(1)..=(y + 1).min(h - 1) {
                for nx in x.saturating_sub(1)..=(x + 1).min(w - 1) {
                    let j = ny * w + nx;
                    if mask[j] && !seen[j] {
                        seen[j] = true;
                        stack.push(j);
                    }
                }
            }
        }
        if part.len() > least {
            parts += 1;
        } else {
            part.iter().for_each(|&i| mask[i] = false);
        }
    }
    parts
}

/// Andrew's monotone chain.
fn convex_hull(mut p: Vec<[f64; 2]>) -> Vec<[f64; 2]> {
    p.sort_by(|a, b| a[0].total_cmp(&b[0]).then(a[1].total_cmp(&b[1])));
    p.dedup();
    if p.len() < 3 {
        return p;
    }
    let cross = |o: [f64; 2], a: [f64; 2], b: [f64; 2]| {
        (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    };
    let chain = |points: &mut dyn Iterator<Item = [f64; 2]>| {
        let mut out: Vec<[f64; 2]> = Vec::new();
        for q in points {
            while out.len() >= 2 && cross(out[out.len() - 2], out[out.len() - 1], q) <= 0.0 {
                out.pop();
            }
            out.push(q);
        }
        out.pop();
        out
    };
    let mut hull = chain(&mut p.iter().copied());
    hull.extend(chain(&mut p.iter().rev().copied()));
    hull
}

/// Squared distance of each cell to the nearest cell where `mask` is `to`
/// (exact, two passes of a lower envelope).
fn distance2(mask: &[bool], [w, h]: [usize; 2], to: bool) -> Vec<f32> {
    let far = (w * w + h * h) as f32 * 4.0;
    let envelope = |f: &[f32], out: &mut [f32]| {
        let n = f.len();
        let mut v = vec![0usize; n];
        let mut z = vec![0.0f32; n + 1];
        let mut k = 0usize;
        z[0] = f32::NEG_INFINITY;
        z[1] = f32::INFINITY;
        for q in 1..n {
            let meet = |r: usize| {
                ((f[q] + (q * q) as f32) - (f[r] + (r * r) as f32)) / (2.0 * (q - r) as f32)
            };
            let mut s = meet(v[k]);
            while s <= z[k] {
                k -= 1;
                s = meet(v[k]);
            }
            k += 1;
            v[k] = q;
            z[k] = s;
            z[k + 1] = f32::INFINITY;
        }
        k = 0;
        for (q, o) in out.iter_mut().enumerate() {
            while z[k + 1] < q as f32 {
                k += 1;
            }
            let d = q as f32 - v[k] as f32;
            *o = d * d + f[v[k]];
        }
    };
    let mut rows = vec![0.0f32; w * h];
    rows.par_chunks_mut(w)
        .zip(mask.par_chunks(w))
        .for_each(|(out, src)| {
            let f: Vec<f32> = src
                .iter()
                .map(|m| if *m == to { 0.0 } else { far })
                .collect();
            envelope(&f, out);
        });
    let columns: Vec<Vec<f32>> = (0..w)
        .into_par_iter()
        .map(|x| {
            let f: Vec<f32> = (0..h).map(|y| rows[y * w + x]).collect();
            let mut out = vec![0.0; h];
            envelope(&f, &mut out);
            out
        })
        .collect();
    rows.par_chunks_mut(w).enumerate().for_each(|(y, line)| {
        for (x, o) in line.iter_mut().enumerate() {
            *o = columns[x][y];
        }
    });
    rows
}

/// The outline opened by a disc of [`OPENING`] of the largest disc inside it.
fn body_of(mask: &[bool], size: [usize; 2]) -> Vec<bool> {
    let inner = distance2(mask, size, false);
    let radius = inner.iter().copied().fold(0.0f32, f32::max).sqrt() * OPENING;
    let core: Vec<bool> = inner.iter().map(|d| *d > radius * radius).collect();
    if !core.iter().any(|c| *c) {
        return mask.to_vec();
    }
    distance2(&core, size, true)
        .iter()
        .map(|d| *d <= radius * radius)
        .collect()
}

/// A blurred copy of the body: what a mirrored point is compared with.
fn soften(mask: &[bool], [w, h]: [usize; 2]) -> Vec<f32> {
    let kernel = [0.0376f32, 0.1118, 0.2131, 0.2659, 0.2131, 0.1118, 0.0376];
    let source: Vec<f32> = mask.iter().map(|m| f32::from(u8::from(*m))).collect();
    let mut across = vec![0.0f32; w * h];
    across.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        let line = &source[y * w..(y + 1) * w];
        for (x, o) in out.iter_mut().enumerate() {
            *o = (0..7)
                .map(|k| kernel[k] * line[(x + k).saturating_sub(3).min(w - 1)])
                .sum();
        }
    });
    let mut out = vec![0.0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, line)| {
        for (k, weight) in kernel.iter().enumerate() {
            let row = (y + k).saturating_sub(3).min(h - 1);
            for (o, s) in line.iter_mut().zip(&across[row * w..(row + 1) * w]) {
                *o += weight * s;
            }
        }
    });
    out
}

/// The body's long axis, degrees clockwise from up (0 to 180), and its length
/// over its width.
fn long_axis(body: &[bool], [w, h]: [usize; 2]) -> Result<(f64, f64)> {
    let mut n = 0.0f64;
    let mut mean = [0.0f64; 2];
    let cells = || {
        body.iter()
            .enumerate()
            .filter(|(_, m)| **m)
            .map(|(i, _)| [(i % w) as f64, (i / w) as f64])
    };
    for p in cells() {
        n += 1.0;
        mean[0] += p[0];
        mean[1] += p[1];
    }
    ensure!(n > 0.0, "the outline has no body");
    mean = mean.map(|v| v / n);
    let mut m = [0.0f64; 3];
    for p in cells() {
        let d = [p[0] - mean[0], p[1] - mean[1]];
        m[0] += d[0] * d[0];
        m[1] += d[1] * d[1];
        m[2] += d[0] * d[1];
    }
    let m = m.map(|v| v / n);
    let spread = ((m[0] - m[1]).powi(2) + 4.0 * m[2] * m[2]).sqrt();
    let elongation = ((m[0] + m[1] + spread) / (m[0] + m[1] - spread).max(1e-9)).sqrt();
    // The long direction in (x, y); the same line clockwise from up.
    let along = 0.5 * (2.0 * m[2]).atan2(m[0] - m[1]);
    let start = (along.to_degrees() + 90.0).rem_euclid(180.0);

    let soft = soften(body, [w, h]);
    let points: Vec<([f64; 2], f32)> = (0..h)
        .step_by(2)
        .flat_map(|y| (0..w).step_by(2).map(move |x| (x, y)))
        .filter_map(|(x, y)| {
            let v = soft[y * w + x];
            (v > 0.02).then_some(([x as f64, y as f64], v))
        })
        .collect();
    let read = |x: f64, y: f64| -> f32 {
        if x < 0.0 || y < 0.0 || x > (w - 1) as f64 || y > (h - 1) as f64 {
            return 0.0;
        }
        let (x0, y0) = (x as usize, y as usize);
        let (x1, y1) = ((x0 + 1).min(w - 1), (y0 + 1).min(h - 1));
        let (tx, ty) = ((x - x0 as f64) as f32, (y - y0 as f64) as f32);
        let top = soft[y0 * w + x0] + (soft[y0 * w + x1] - soft[y0 * w + x0]) * tx;
        let bottom = soft[y1 * w + x0] + (soft[y1 * w + x1] - soft[y1 * w + x0]) * tx;
        top + (bottom - top) * ty
    };
    // How badly the body matches its own mirror image over the line at
    // `angle` that passes `offset` cells beside the centre.
    let cost = |[angle, offset]: [f64; 2]| -> f64 {
        let (sin, cos) = angle.to_radians().sin_cos();
        // Across the line; the line itself runs along (sin, -cos).
        let across = [cos, sin];
        let sum: f64 = points
            .par_chunks(4096)
            .map(|chunk| {
                chunk
                    .iter()
                    .map(|(p, v)| {
                        let s =
                            (p[0] - mean[0]) * across[0] + (p[1] - mean[1]) * across[1] - offset;
                        let r = read(p[0] - 2.0 * s * across[0], p[1] - 2.0 * s * across[1]);
                        f64::from(r - v).powi(2)
                    })
                    .sum::<f64>()
            })
            .collect::<Vec<_>>()
            .iter()
            .sum();
        sum
    };
    // A round body's main direction says little: then look all the way round.
    let reach = if elongation < 1.15 { 90 } else { 12 };
    let width = (m[0] + m[1] - spread).max(1.0).sqrt();
    let mut best = ([start, 0.0], f64::INFINITY);
    for a in (-reach..=reach).step_by(2) {
        for o in -2..=2 {
            let at = [start + f64::from(a), f64::from(o) * width * 0.04];
            let c = cost(at);
            if c < best.1 {
                best = (at, c);
            }
        }
    }
    let mut step = [1.0, width * 0.02];
    while step[0] > 0.01 {
        let mut moved = false;
        for d in [
            [1.0, 0.0],
            [-1.0, 0.0],
            [0.0, 1.0],
            [0.0, -1.0],
            [1.0, 1.0],
            [-1.0, -1.0],
            [1.0, -1.0],
            [-1.0, 1.0],
        ] {
            let at = [best.0[0] + d[0] * step[0], best.0[1] + d[1] * step[1]];
            let c = cost(at);
            if c < best.1 {
                best = (at, c);
                moved = true;
            }
        }
        if !moved {
            step = step.map(|s| s * 0.5);
        }
    }
    Ok((best.0[0].rem_euclid(180.0), elongation))
}

#[cfg(test)]
#[path = "plate-outline-tests.rs"]
mod tests;

//! Ground spots: dust dots on the keyed ground, cleared by hand (lane
//! spot-tool, owner's yes of 2026-12-13).
//!
//! A spot is a small mask in the photograph's pixels, in two parts. Its
//! `lit` pixels are the dot: the ground key's neighbourhood stage leaves
//! their light out of the key and writes 0, pure black. Its `edge` pixels
//! are the dot's faint rim: their light is left out of the key, and they
//! keep whatever the key makes of them without the dot (black on bare
//! ground; the faint kept ground beside a bristle stays). So a pixel outside
//! `lit` changes only through the key, as it would if the dot were not
//! there. Nothing is written into the master. Spots act only while the
//! measured ground key (`BackdropKey::Ground`) is on.
//!
//! The mask is found once, by a click, on the master ([`find_ground_spot`]):
//! `lit` is the area of the key's own blurred light over the key's threshold
//! under the pointer, if it is no larger than [`ground_spot_limit_px`] each
//! way; `edge` is the unlit pixels within the key's blur reach of it.
//! Anything lit and larger is the subject or a part of it and is refused.
//! A lit pixel of another area is never in a mask.
//!
//! The mask is kept in the recipe as runs on the frame it was found on, so
//! every raster of the photograph (preview, detail tile, export) maps the
//! same pixels: a smaller raster takes each raster pixel that holds a mask
//! pixel.
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

use crate::{BackdropKey, DevelopmentRecipe, LinearImage, neighbourhood::GroundKernel};

/// At most this many cleared spots per photograph.
pub const MAX_GROUND_SPOTS: usize = 256;
/// The largest dot a click clears: its lit area, each way, as a fraction of
/// the long edge (48 px on the A7CR's 9504 px master).
pub const GROUND_SPOT_LIMIT_FRACTION: f64 = 48.0 / 9504.0;
/// A stored mask's largest side and run count; validation bounds only.
const MAX_MASK_SIDE: u32 = 1024;
const MAX_MASK_RUNS: usize = 4096;

fn enabled() -> bool {
    true
}

fn is_enabled(value: &bool) -> bool {
    *value
}

/// One cleared dot. Runs are `[row, first, end)` relative to `origin`, in
/// the pixels of a photograph `frame` pixels in size: `lit` is cleared to
/// black, `edge` is left out of the ground key.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct GroundSpot {
    pub frame: [u32; 2],
    pub origin: [u32; 2],
    pub lit: Vec<[u32; 3]>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub edge: Vec<[u32; 3]>,
    #[serde(default = "enabled", skip_serializing_if = "is_enabled")]
    pub enabled: bool,
}

/// The dots' own file: `format` and the list. It carries no field an older
/// build must understand. Unknown fields are kept (`extra`) and written back
/// as they were (rule 56), so a later field added here can neither make an
/// older build refuse the file nor be lost by its saves.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GroundSpotsFile {
    pub format: u32,
    pub ground_spots: Vec<GroundSpot>,
    /// Fields a later build wrote, kept as they were.
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
}

/// The format [`GroundSpotsFile`] is written in.
pub const GROUND_SPOTS_FORMAT: u32 = 1;

impl GroundSpotsFile {
    pub fn new(ground_spots: Vec<GroundSpot>) -> Self {
        Self {
            format: GROUND_SPOTS_FORMAT,
            ground_spots,
            extra: serde_json::Map::new(),
        }
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.format == GROUND_SPOTS_FORMAT,
            "ground spots in format {} are newer than this build",
            self.format
        );
        ensure!(
            self.ground_spots.len() <= MAX_GROUND_SPOTS,
            "at most {MAX_GROUND_SPOTS} ground spots are supported"
        );
        for spot in &self.ground_spots {
            spot.validate()?;
        }
        Ok(())
    }
}

/// The dots' file beside a recipe file: `X.strehl-edits.json` has
/// `X.strehl-ground-spots.json`; any other file (a saved version, a recovery
/// record) has its extension replaced by `ground-spots`, so a folder another
/// build scans for `*.json` records never meets it.
pub fn ground_spots_path(recipe_file: &std::path::Path) -> std::path::PathBuf {
    let name = recipe_file
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    match name.strip_suffix(".strehl-edits.json") {
        Some(stem) => recipe_file.with_file_name(format!("{stem}.strehl-ground-spots.json")),
        None => recipe_file.with_extension("ground-spots"),
    }
}

/// The lit area's limit in pixels on a photograph with this long edge.
pub fn ground_spot_limit_px(long_edge: u32) -> u32 {
    ((f64::from(long_edge) * GROUND_SPOT_LIMIT_FRACTION).round() as u32).max(4)
}

impl GroundSpot {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.frame[0] > 0 && self.frame[1] > 0,
            "a ground spot needs its frame's size"
        );
        ensure!(
            !self.lit.is_empty() && self.lit.len() + self.edge.len() <= MAX_MASK_RUNS,
            "a ground spot holds 1 to {MAX_MASK_RUNS} runs"
        );
        for &[row, first, end] in self.lit.iter().chain(&self.edge) {
            ensure!(first < end, "a ground spot's run must not be empty");
            ensure!(
                row < MAX_MASK_SIDE && end <= MAX_MASK_SIDE,
                "a ground spot is at most {MAX_MASK_SIDE} pixels each way"
            );
            ensure!(
                u64::from(self.origin[0]) + u64::from(end) <= u64::from(self.frame[0])
                    && u64::from(self.origin[1]) + u64::from(row) < u64::from(self.frame[1]),
                "a ground spot must lie inside its frame"
            );
        }
        Ok(())
    }

    /// The mask's bounds `[x0, y0, x1, y1)` in frame pixels.
    pub fn bounds(&self) -> [u32; 4] {
        runs_bounds(self.origin, self.lit.iter().chain(&self.edge))
    }

    /// The dot's own bounds `[x0, y0, x1, y1)` in frame pixels.
    pub fn lit_bounds(&self) -> [u32; 4] {
        runs_bounds(self.origin, self.lit.iter())
    }

    /// Pixels cleared to black.
    pub fn area(&self) -> u64 {
        self.lit.iter().map(|r| u64::from(r[2] - r[1])).sum()
    }

    /// The dot's centre in normalized photograph coordinates.
    pub fn centre_uv(&self) -> [f32; 2] {
        let [x0, y0, x1, y1] = self.lit_bounds();
        [
            ((f64::from(x0) + f64::from(x1)) * 0.5 / f64::from(self.frame[0].max(1))) as f32,
            ((f64::from(y0) + f64::from(y1)) * 0.5 / f64::from(self.frame[1].max(1))) as f32,
        ]
    }

    /// The dot's bounds in normalized photograph coordinates, `[min, max]`.
    pub fn bounds_uv(&self) -> [[f32; 2]; 2] {
        let [x0, y0, x1, y1] = self.lit_bounds();
        let (w, h) = (
            f64::from(self.frame[0].max(1)),
            f64::from(self.frame[1].max(1)),
        );
        [
            [(f64::from(x0) / w) as f32, (f64::from(y0) / h) as f32],
            [(f64::from(x1) / w) as f32, (f64::from(y1) / h) as f32],
        ]
    }

    /// True when the normalized point `at` lies on the mask's bounds grown by
    /// `slack` frame pixels.
    pub fn hit(&self, at: [f32; 2], slack: f64) -> bool {
        let [x0, y0, x1, y1] = self.bounds();
        let x = f64::from(at[0]) * f64::from(self.frame[0]);
        let y = f64::from(at[1]) * f64::from(self.frame[1]);
        x >= f64::from(x0) - slack
            && x <= f64::from(x1) + slack
            && y >= f64::from(y0) - slack
            && y <= f64::from(y1) + slack
    }
}

fn runs_bounds<'a>(origin: [u32; 2], runs: impl Iterator<Item = &'a [u32; 3]>) -> [u32; 4] {
    let mut b = [u32::MAX, u32::MAX, 0, 0];
    for &[row, first, end] in runs {
        b[0] = b[0].min(origin[0] + first);
        b[1] = b[1].min(origin[1] + row);
        b[2] = b[2].max(origin[0] + end);
        b[3] = b[3].max(origin[1] + row + 1);
    }
    if b[0] > b[2] { [0; 4] } else { b }
}

impl DevelopmentRecipe {
    /// The spot whose mask lies under `at` (normalized), within `slack`
    /// frame pixels, the nearest first.
    pub fn ground_spot_at(&self, at: [f32; 2], slack: f64) -> Option<usize> {
        let distance = |s: &GroundSpot| {
            let c = s.centre_uv();
            let dx = f64::from(c[0] - at[0]) * f64::from(s.frame[0]);
            let dy = f64::from(c[1] - at[1]) * f64::from(s.frame[1]);
            dx.hypot(dy)
        };
        self.ground_spots
            .iter()
            .enumerate()
            .filter(|(_, s)| s.hit(at, slack))
            .min_by(|(_, a), (_, b)| distance(a).total_cmp(&distance(b)))
            .map(|(i, _)| i)
    }

    /// True when the measured ground key is on, so ground spots act.
    pub fn ground_key_on(&self) -> bool {
        self.backdrop
            .is_some_and(|b| b.enabled && b.key == BackdropKey::Ground)
    }
}

/// One spot's mask on a raster: per pixel, 0 none, 1 edge, 2 lit.
#[derive(Clone, Debug)]
struct RasterSpot {
    lo: [i64; 2],
    size: [usize; 2],
    marks: Vec<u8>,
}

/// The enabled spots on one raster (the photograph or a preview of it).
#[derive(Clone, Debug)]
pub(crate) struct PreparedSpots {
    spots: Vec<RasterSpot>,
}

impl PreparedSpots {
    /// `None` when no spot is enabled.
    pub(crate) fn new(spots: &[GroundSpot], width: u32, height: u32) -> Option<Self> {
        let spots: Vec<RasterSpot> = spots
            .iter()
            .filter(|s| s.enabled && s.frame[0] > 0 && s.frame[1] > 0)
            .filter_map(|s| raster_spot(s, width, height))
            .collect();
        (!spots.is_empty()).then_some(Self { spots })
    }

    /// Over the rectangle at `origin` of `size`, row major: true where a
    /// spot's pixel lies (any part with `lit_only` false, its lit part with
    /// `lit_only` true). `None` when no spot meets the rectangle.
    pub(crate) fn window(
        &self,
        origin: [i64; 2],
        size: [usize; 2],
        lit_only: bool,
    ) -> Option<Vec<bool>> {
        let least = if lit_only { 2 } else { 1 };
        let end = [origin[0] + size[0] as i64, origin[1] + size[1] as i64];
        let mut out: Option<Vec<bool>> = None;
        for spot in &self.spots {
            let x0 = spot.lo[0].max(origin[0]);
            let y0 = spot.lo[1].max(origin[1]);
            let x1 = (spot.lo[0] + spot.size[0] as i64).min(end[0]);
            let y1 = (spot.lo[1] + spot.size[1] as i64).min(end[1]);
            if x0 >= x1 || y0 >= y1 {
                continue;
            }
            let mask = out.get_or_insert_with(|| vec![false; size[0] * size[1]]);
            for y in y0..y1 {
                let src = &spot.marks[(y - spot.lo[1]) as usize * spot.size[0]..][..spot.size[0]];
                let dst = &mut mask[(y - origin[1]) as usize * size[0]..][..size[0]];
                for x in x0..x1 {
                    if src[(x - spot.lo[0]) as usize] >= least {
                        dst[(x - origin[0]) as usize] = true;
                    }
                }
            }
        }
        out
    }
}

/// A spot's mask on a `width` x `height` raster: every raster pixel that
/// holds a mask pixel, and every raster pixel whose centre falls on one. A
/// raster pixel holding any lit pixel is lit.
fn raster_spot(spot: &GroundSpot, width: u32, height: u32) -> Option<RasterSpot> {
    let [x0, y0, x1, y1] = spot.bounds();
    if x0 >= x1 || y0 >= y1 || width == 0 || height == 0 {
        return None;
    }
    let (fw, fh) = (u64::from(spot.frame[0]), u64::from(spot.frame[1]));
    let (w, h) = (u64::from(width), u64::from(height));
    // The mask on its own frame.
    let fwid = (x1 - x0) as usize;
    let mut frame = vec![0u8; fwid * (y1 - y0) as usize];
    for (runs, mark) in [(&spot.edge, 1u8), (&spot.lit, 2u8)] {
        for &[row, first, end] in runs {
            let y = (spot.origin[1] + row - y0) as usize;
            for x in first..end {
                let i = y * fwid + (spot.origin[0] + x - x0) as usize;
                frame[i] = frame[i].max(mark);
            }
        }
    }
    if fw == w && fh == h {
        return Some(RasterSpot {
            lo: [i64::from(x0), i64::from(y0)],
            size: [fwid, (y1 - y0) as usize],
            marks: frame,
        });
    }
    let to_raster = |f: u32, n: u64, of: u64| ((u64::from(f) * n / of).min(n - 1)) as i64;
    let rx0 = to_raster(x0, w, fw);
    let ry0 = to_raster(y0, h, fh);
    // The end: the raster pixel holding the last frame pixel's far edge.
    let rx1 = ((u64::from(x1) * w).div_ceil(fw)).min(w) as i64;
    let ry1 = ((u64::from(y1) * h).div_ceil(fh)).min(h) as i64;
    let size = [(rx1 - rx0) as usize, (ry1 - ry0) as usize];
    let mut marks = vec![0u8; size[0] * size[1]];
    for fy in y0..y1 {
        let ry = to_raster(fy, h, fh);
        for fx in x0..x1 {
            let mark = frame[(fy - y0) as usize * fwid + (fx - x0) as usize];
            if mark > 0 {
                let rx = to_raster(fx, w, fw);
                let i = (ry - ry0) as usize * size[0] + (rx - rx0) as usize;
                marks[i] = marks[i].max(mark);
            }
        }
    }
    for ry in ry0..ry1 {
        let fy = ((ry as f64 + 0.5) * fh as f64 / h as f64).floor() as i64;
        if fy < i64::from(y0) || fy >= i64::from(y1) {
            continue;
        }
        for rx in rx0..rx1 {
            let fx = ((rx as f64 + 0.5) * fw as f64 / w as f64).floor() as i64;
            if fx >= i64::from(x0) && fx < i64::from(x1) {
                let mark =
                    frame[(fy - i64::from(y0)) as usize * fwid + (fx - i64::from(x0)) as usize];
                let i = (ry - ry0) as usize * size[0] + (rx - rx0) as usize;
                marks[i] = marks[i].max(mark);
            }
        }
    }
    Some(RasterSpot {
        lo: [rx0, ry0],
        size,
        marks,
    })
}

/// What a click on the photograph finds.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SpotFinding {
    /// A dot within the limit: the spot that clears it.
    Found(GroundSpot),
    /// Nothing lit near the pointer: it is ground already.
    Ground,
    /// The lit area under the pointer is larger than the limit each way: the
    /// subject or a part of it. Nothing is cleared.
    Subject { limit_px: u32 },
    /// The measured ground key is off, so there is no ground to clear to.
    NoKey,
}

/// Find the dot under `at` (normalized photograph coordinates) on the
/// photograph `image` developed by `recipe` (its heals, ground key and
/// existing spots). `reach_px` is how far from `at`, in the photograph's
/// pixels, the nearest lit pixel may be.
pub fn find_ground_spot(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    at: [f32; 2],
    reach_px: u32,
) -> SpotFinding {
    let Some(backdrop) = recipe
        .backdrop
        .filter(|b| b.enabled && b.key == BackdropKey::Ground)
    else {
        return SpotFinding::NoKey;
    };
    let (w, h) = (i64::from(image.width), i64::from(image.height));
    if w == 0 || h == 0 || !at.iter().all(|v| v.is_finite()) {
        return SpotFinding::Ground;
    }
    let stage = crate::Neighbourhood::new(image, recipe);
    let long = image.width.max(image.height);
    let kernel = GroundKernel::new(long);
    let limit = i64::from(ground_spot_limit_px(long));
    let ring = kernel.reach() as i64;
    let reach = i64::from(reach_px.max(1));
    let c = [
        ((f64::from(at[0]) * w as f64).floor() as i64).clamp(0, w - 1),
        ((f64::from(at[1]) * h as f64).floor() as i64).clamp(0, h - 1),
    ];
    let half = limit + ring + reach + 2;
    let lo = [(c[0] - half).max(0), (c[1] - half).max(0)];
    let hi = [(c[0] + half + 1).min(w), (c[1] + half + 1).min(h)];
    let size = [(hi[0] - lo[0]) as usize, (hi[1] - lo[1]) as usize];
    let blurred = stage.ground_blurred(lo, size, backdrop.pedestal, &kernel);
    let lit = |i: usize| blurred[i] > backdrop.threshold;
    let index = |x: i64, y: i64| (y - lo[1]) as usize * size[0] + (x - lo[0]) as usize;
    // The seed: the lit pixel nearest the pointer, the brightest of equals.
    let mut seed: Option<(i64, f32, i64, i64)> = None;
    for y in (c[1] - reach).max(lo[1])..=(c[1] + reach).min(hi[1] - 1) {
        for x in (c[0] - reach).max(lo[0])..=(c[0] + reach).min(hi[0] - 1) {
            let d = (x - c[0]).pow(2) + (y - c[1]).pow(2);
            let i = index(x, y);
            if d > reach * reach || !lit(i) {
                continue;
            }
            if seed.is_none_or(|(bd, bv, _, _)| d < bd || (d == bd && blurred[i] > bv)) {
                seed = Some((d, blurred[i], x, y));
            }
        }
    }
    let Some((_, _, sx, sy)) = seed else {
        return SpotFinding::Ground;
    };
    // The lit area, 8-connected, refused as soon as it outgrows the limit.
    let mut core = vec![false; size[0] * size[1]];
    let mut stack = vec![(sx, sy)];
    core[index(sx, sy)] = true;
    let mut b = [sx, sy, sx, sy];
    while let Some((x, y)) = stack.pop() {
        for dy in -1..=1 {
            for dx in -1..=1 {
                let (nx, ny) = (x + dx, y + dy);
                if (dx, dy) == (0, 0) || nx < lo[0] || ny < lo[1] || nx >= hi[0] || ny >= hi[1] {
                    continue;
                }
                let i = index(nx, ny);
                if core[i] || !lit(i) {
                    continue;
                }
                // The window is cut out of the photograph: a lit area that
                // reaches its cut edge goes on beyond it.
                let cut = (nx == lo[0] && lo[0] > 0)
                    || (ny == lo[1] && lo[1] > 0)
                    || (nx == hi[0] - 1 && hi[0] < w)
                    || (ny == hi[1] - 1 && hi[1] < h);
                b = [b[0].min(nx), b[1].min(ny), b[2].max(nx), b[3].max(ny)];
                if cut || b[2] - b[0] + 1 > limit || b[3] - b[1] + 1 > limit {
                    return SpotFinding::Subject {
                        limit_px: limit as u32,
                    };
                }
                core[i] = true;
                stack.push((nx, ny));
            }
        }
    }
    // The dot's faint rim: unlit pixels within the blur's reach of it, never
    // a lit pixel of anything else.
    let (gx0, gy0) = ((b[0] - ring).max(lo[0]), (b[1] - ring).max(lo[1]));
    let (gx1, gy1) = ((b[2] + ring).min(hi[0] - 1), (b[3] + ring).min(hi[1] - 1));
    let core_pixels: Vec<(i64, i64)> = (b[1]..=b[3])
        .flat_map(|y| (b[0]..=b[2]).map(move |x| (x, y)))
        .filter(|&(x, y)| core[index(x, y)])
        .collect();
    let edge = |x: i64, y: i64| {
        let i = index(x, y);
        !core[i]
            && !lit(i)
            && core_pixels
                .iter()
                .any(|&(px, py)| (px - x).pow(2) + (py - y).pow(2) <= ring * ring)
    };
    let runs = |member: &dyn Fn(i64, i64) -> bool| {
        let mut runs = Vec::new();
        for y in gy0..=gy1 {
            let mut x = gx0;
            while x <= gx1 {
                if member(x, y) {
                    let first = x;
                    while x <= gx1 && member(x, y) {
                        x += 1;
                    }
                    runs.push([(y - gy0) as u32, (first - gx0) as u32, (x - gx0) as u32]);
                } else {
                    x += 1;
                }
            }
        }
        runs
    };
    SpotFinding::Found(GroundSpot {
        frame: [image.width, image.height],
        origin: [gx0 as u32, gy0 as u32],
        lit: runs(&|x, y| core[index(x, y)]),
        edge: runs(&edge),
        enabled: true,
    })
}

#[cfg(test)]
#[path = "ground-spots-tests.rs"]
mod tests;

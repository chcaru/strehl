//! Areas in which a person decides what the black key does (lane
//! qf-keyarea). No rule tells an animal's dark skin from the ground, so an
//! ordinary region may say it: in a `Keep` area the key takes nothing, in a
//! `Black` area everything is ground. They act with the two keys that clean
//! to black, the measured ground key and the dark key, on the key's share of
//! each pixel and nowhere else: a pixel outside every area is untouched.
//!
//! An area has an edge of its own, inwards only and as wide at every size of
//! the picture ([`KEY_AREA_EDGE_FRACTION`]). The region's Feather is not
//! used: it spreads over a large part of the region and leaves the key's
//! black patches and discs standing there.
//!
//! The choices never go into the recipe file: every build refuses a recipe
//! with a field it does not know. Their file is [`KeyAreasFile`].
use crate::{BackdropKey, DevelopmentRecipe, RegionShape, recipe::PreparedShape};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

/// The edge over which an area comes in, as a fraction of the photograph's
/// long edge: 64 px on the 9504 px master.
pub const KEY_AREA_EDGE_FRACTION: f64 = 64.0 / 9504.0;
/// The narrowest edge of a small area, in the same terms: 4 px there.
const NARROWEST_EDGE_FRACTION: f64 = 4.0 / 9504.0;
/// Pixels of one row tested together against an outline.
const RUN: usize = 64;
/// Choices in one file.
pub const MAX_KEY_AREAS: usize = 256;

/// What the black key does inside a region.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum KeyChoice {
    /// The key takes nothing here.
    Keep,
    /// Everything here is ground. Wins over `Keep` where two areas overlap.
    Black,
}

/// One region's choice. A region without one leaves the key as it is.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct KeyArea {
    /// The region's id in the recipe. One that is not there does nothing.
    pub region: String,
    pub choice: KeyChoice,
    /// Which outline the choice was given to ([`KeyAreasFile::of`]). Only in
    /// a file: a recipe in memory holds its regions and choices together.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub outline: Option<String>,
    /// Fields a later build wrote, kept as they were.
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
}

impl KeyArea {
    pub fn new(region: impl Into<String>, choice: KeyChoice) -> Self {
        Self {
            region: region.into(),
            choice,
            outline: None,
            extra: serde_json::Map::new(),
        }
    }
}

/// A region's outline as a short text, the same for the same shape and place
/// and for no other: the shape's kind and its exact numbers, hashed.
fn outline_text(shape: &RegionShape) -> String {
    use sha2::Digest as _;
    let (kind, points, last): (u8, &[[f32; 2]], &[[f32; 2]]) = match shape {
        RegionShape::Ellipse { center, radius } => (
            0,
            std::slice::from_ref(center),
            std::slice::from_ref(radius),
        ),
        RegionShape::Rectangle { min, max } => {
            (1, std::slice::from_ref(min), std::slice::from_ref(max))
        }
        RegionShape::Polygon { points } => (2, points, &[]),
        RegionShape::Stroke { points, radius } => (3, points, std::slice::from_ref(radius)),
    };
    let mut hash = sha2::Sha256::new();
    hash.update([kind]);
    for value in points.iter().chain(last).flatten() {
        hash.update(value.to_le_bytes());
    }
    hash.finalize()[..12]
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

pub(crate) fn validate_areas(areas: &[KeyArea]) -> Result<()> {
    ensure!(
        areas.len() <= MAX_KEY_AREAS,
        "at most {MAX_KEY_AREAS} key areas are supported"
    );
    let mut ids = std::collections::HashSet::new();
    for area in areas {
        ensure!(
            !area.region.is_empty() && area.region.len() <= 128 && ids.insert(&area.region),
            "a key area names one region, once"
        );
    }
    Ok(())
}

impl DevelopmentRecipe {
    /// What the key does in region `id`; `None` leaves it as it is.
    pub fn key_choice(&self, id: &str) -> Option<KeyChoice> {
        self.key_areas
            .iter()
            .find(|a| a.region == id)
            .map(|a| a.choice)
    }

    pub fn set_key_choice(&mut self, id: &str, choice: Option<KeyChoice>) {
        let at = self.key_areas.iter().position(|a| a.region == id);
        match (at, choice) {
            (Some(i), Some(choice)) => self.key_areas[i].choice = choice,
            (Some(i), None) => {
                self.key_areas.remove(i);
            }
            (None, Some(choice)) => self.key_areas.push(KeyArea::new(id, choice)),
            (None, None) => {}
        }
    }

    /// The backdrop in effect is one of the two keys areas act on.
    pub fn takes_key_areas(&self) -> bool {
        self.backdrop
            .is_some_and(|b| b.enabled && b.key != BackdropKey::Light)
    }

    /// Whether a `Keep` area is in effect.
    pub(crate) fn keeps_from_key(&self) -> bool {
        !self.key_areas.is_empty()
            && self.takes_key_areas()
            && self.key_areas.iter().any(|a| {
                a.choice == KeyChoice::Keep
                    && self.regions.iter().any(|r| r.enabled && r.id == a.region)
            })
    }

    /// Forget choices whose region is gone, so that a region made later
    /// under the same id does not take one over.
    pub fn prune_key_areas(&mut self) {
        let regions = &self.regions;
        self.key_areas
            .retain(|a| regions.iter().any(|r| r.id == a.region));
    }
}

/// One area ready for a raster of a given size, in its pixels.
struct Prepared<'a> {
    choice: KeyChoice,
    shape: Shape<'a>,
    edge: f32,
    /// Columns and rows outside which the share is 0: `[x0, y0, x1, y1)`.
    bounds: [i64; 4],
}

/// One side of an outline, in pixels. The area does not fade at a side that
/// lies along the photograph's own border.
#[derive(Clone, Copy)]
struct Side {
    a: [f32; 2],
    b: [f32; 2],
    border: bool,
}

enum Shape<'a> {
    Outline(Vec<Side>),
    Ellipse {
        centre: [f32; 2],
        radius: [f32; 2],
    },
    Stroke {
        shape: PreparedShape<'a>,
        /// The brush's smaller radius in pixels.
        radius: f32,
        size: [f32; 2],
    },
}

/// The areas in effect on a raster of `size` pixels.
pub(crate) struct KeyAreas<'a> {
    areas: Vec<Prepared<'a>>,
}

impl<'a> KeyAreas<'a> {
    /// `None` when no area is in effect: nothing of this runs then.
    pub(crate) fn new(recipe: &'a DevelopmentRecipe, size: [u32; 2]) -> Option<Self> {
        if recipe.key_areas.is_empty() || !recipe.takes_key_areas() {
            return None;
        }
        let mut areas: Vec<Prepared<'a>> = recipe
            .key_areas
            .iter()
            .filter_map(|area| {
                let region = recipe
                    .regions
                    .iter()
                    .find(|r| r.id == area.region && r.enabled)?;
                Some(Prepared::new(&region.shape, area.choice, size))
            })
            .collect();
        // `Black` last: it wins.
        areas.sort_by_key(|a| a.choice == KeyChoice::Black);
        (!areas.is_empty()).then_some(Self { areas })
    }

    /// The `Keep` areas in effect alone, for Relief: in them the picture is
    /// the one without the key.
    pub(crate) fn kept(recipe: &'a DevelopmentRecipe, size: [u32; 2]) -> Option<Self> {
        let mut kept = Self::new(recipe, size)?;
        kept.areas.retain(|a| a.choice == KeyChoice::Keep);
        (!kept.areas.is_empty()).then_some(kept)
    }

    /// Correct the key's shares `m` (1 is black) of the pixels of row `y`
    /// from column `x0`. A share changes only inside an area.
    pub(crate) fn row(&self, x0: i64, y: i64, m: &mut [f32]) {
        let mut shares = [0.0f32; RUN];
        for area in &self.areas {
            if y < area.bounds[1] || y >= area.bounds[3] {
                continue;
            }
            let from = (area.bounds[0] - x0).clamp(0, m.len() as i64) as usize;
            let to = (area.bounds[2] - x0).clamp(0, m.len() as i64) as usize;
            let mut at = from;
            while at < to {
                let run = &mut m[at..(at + RUN).min(to)];
                let shares = &mut shares[..run.len()];
                let idle = match area.choice {
                    KeyChoice::Keep => run.iter().all(|m| *m <= 0.0),
                    KeyChoice::Black => run.iter().all(|m| *m >= 1.0),
                };
                if !idle && area.shares(x0 + at as i64, y, shares) {
                    match area.choice {
                        KeyChoice::Keep => {
                            for (m, w) in run.iter_mut().zip(shares) {
                                *m *= 1.0 - *w;
                            }
                        }
                        KeyChoice::Black => {
                            for (m, w) in run.iter_mut().zip(shares) {
                                *m = m.max(*w);
                            }
                        }
                    }
                }
                at += RUN;
            }
        }
    }
}

impl<'a> Prepared<'a> {
    fn new(shape: &'a RegionShape, choice: KeyChoice, size: [u32; 2]) -> Self {
        let long = f64::from(size[0].max(size[1]));
        let size = size.map(|n| n as f32);
        let px = |p: [f32; 2]| [p[0] * size[0], p[1] * size[1]];
        let (shape, room) = match shape {
            RegionShape::Ellipse { center, radius } => {
                let radius = px(*radius);
                (
                    Shape::Ellipse {
                        centre: px(*center),
                        radius,
                    },
                    radius[0].min(radius[1]) * 0.5,
                )
            }
            RegionShape::Rectangle { min, max } => {
                outline(&[*min, [max[0], min[1]], *max, [min[0], max[1]]], size)
            }
            RegionShape::Polygon { points } => outline(points, size),
            RegionShape::Stroke { radius, .. } => {
                let small = px(*radius)[0].min(px(*radius)[1]);
                (
                    Shape::Stroke {
                        shape: shape.prepare(),
                        radius: small,
                        size,
                    },
                    small * 0.5,
                )
            }
        };
        // A small area gets a narrower edge, so its middle is still whole.
        let edge = ((long * KEY_AREA_EDGE_FRACTION) as f32)
            .min(room.max((long * NARROWEST_EDGE_FRACTION) as f32));
        let bounds = match &shape {
            Shape::Outline(sides) => {
                let mut b = [f32::MAX, f32::MAX, f32::MIN, f32::MIN];
                for p in sides.iter().flat_map(|s| [s.a, s.b]) {
                    b = [
                        b[0].min(p[0]),
                        b[1].min(p[1]),
                        b[2].max(p[0]),
                        b[3].max(p[1]),
                    ];
                }
                b
            }
            Shape::Ellipse { centre, radius } => [
                centre[0] - radius[0],
                centre[1] - radius[1],
                centre[0] + radius[0],
                centre[1] + radius[1],
            ],
            Shape::Stroke { shape, .. } => {
                let (lo, hi) = shape.cull;
                let (lo, hi) = (px(lo), px(hi));
                [lo[0], lo[1], hi[0], hi[1]]
            }
        };
        Self {
            choice,
            shape,
            edge,
            bounds: [
                bounds[0].floor() as i64 - 1,
                bounds[1].floor() as i64 - 1,
                bounds[2].ceil() as i64 + 1,
                bounds[3].ceil() as i64 + 1,
            ],
        }
    }

    /// The area's share of each pixel from column `x` of row `y`; false when
    /// all are 0. A run far from the outline is decided by its middle.
    fn shares(&self, x: i64, y: i64, out: &mut [f32]) -> bool {
        let at = |i: f32| [x as f32 + i + 0.5, y as f32 + 0.5];
        if let Shape::Outline(sides) = &self.shape {
            let half = (out.len() - 1) as f32 * 0.5;
            let (inside, distance) = outline_distance(sides, at(half));
            // A tenth of a pixel for rounding.
            if !inside && distance > half + 0.1 {
                return false;
            }
            if inside && distance > half + self.edge + 0.1 {
                out.fill(1.0);
                return true;
            }
        }
        let mut any = false;
        for (i, o) in out.iter_mut().enumerate() {
            *o = self.share(at(i as f32));
            any |= *o > 0.0;
        }
        any
    }

    fn share(&self, p: [f32; 2]) -> f32 {
        let distance = match &self.shape {
            Shape::Outline(sides) => match outline_distance(sides, p) {
                (true, d) => d,
                (false, _) => return 0.0,
            },
            Shape::Ellipse { centre, radius } => {
                // How far inside, to first order: exact on the outline.
                let q = [
                    (p[0] - centre[0]) / radius[0],
                    (p[1] - centre[1]) / radius[1],
                ];
                let r = q[0].hypot(q[1]);
                let slope = (q[0] / radius[0]).hypot(q[1] / radius[1]) / r.max(1e-6);
                (1.0 - r) / slope.max(1e-6)
            }
            Shape::Stroke {
                shape,
                radius,
                size,
            } => shape.depth([p[0] / size[0], p[1] / size[1]]) * radius,
        };
        crate::recipe::feathered_weight(distance, self.edge)
    }
}

/// An outline's sides in pixels, and its area over its length. That is half
/// the radius of a circle or of a square, and in any shape no more than the
/// distance from its deepest point to its outline.
fn outline<'a>(points: &[[f32; 2]], size: [f32; 2]) -> (Shape<'a>, f32) {
    let (mut area, mut length) = (0.0f64, 0.0f64);
    let sides = points
        .iter()
        .zip(points.iter().cycle().skip(1))
        .map(|(&p, &q)| {
            let border = (0..2).any(|c| p[c] == q[c] && (p[c] <= 0.0 || p[c] >= 1.0));
            let [a, b] = [p, q].map(|p| [p[0] * size[0], p[1] * size[1]]);
            area += f64::from(a[0]) * f64::from(b[1]) - f64::from(b[0]) * f64::from(a[1]);
            length += f64::from((b[0] - a[0]).hypot(b[1] - a[1]));
            Side { a, b, border }
        })
        .collect();
    let room = area.abs() * 0.5 / length.max(1e-9);
    (Shape::Outline(sides), room as f32)
}

/// Whether `p` lies inside, and how far from the nearest side that is not on
/// the photograph's own border.
#[inline]
fn outline_distance(sides: &[Side], p: [f32; 2]) -> (bool, f32) {
    let mut inside = false;
    let mut nearest = f32::MAX;
    for &Side { a, b, border } in sides {
        let d = [b[0] - a[0], b[1] - a[1]];
        let q = [p[0] - a[0], p[1] - a[1]];
        if (a[1] > p[1]) != (b[1] > p[1]) && q[0] < d[0] * q[1] / d[1] {
            inside = !inside;
        }
        if border {
            continue;
        }
        let t =
            ((q[0] * d[0] + q[1] * d[1]) / (d[0] * d[0] + d[1] * d[1]).max(1e-12)).clamp(0.0, 1.0);
        let e = [q[0] - t * d[0], q[1] - t * d[1]];
        nearest = nearest.min(e[0] * e[0] + e[1] * e[1]);
    }
    (inside, nearest.sqrt())
}

/// Over a picture of `size`, how much of the key's black each area lets it
/// take, 1 where no area says otherwise; `None` without an area in effect.
/// For Develop's marks: under a half, a `Keep` area holds the pixel.
pub fn key_area_shares(recipe: &DevelopmentRecipe, size: [u32; 2]) -> Option<Vec<f32>> {
    let areas = KeyAreas::new(recipe, size)?;
    let width = size[0].max(1) as usize;
    let mut shares = vec![1.0f32; width * size[1] as usize];
    for (y, row) in shares.chunks_mut(width).enumerate() {
        areas.row(0, y as i64, row);
    }
    Some(shares)
}

/// The areas' own file beside a photograph's edits (engineering rule 56).
/// Unknown fields are kept, in the file and in each area, and written back
/// as they were.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct KeyAreasFile {
    pub format: u32,
    pub areas: Vec<KeyArea>,
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
}

/// The format [`KeyAreasFile`] is written in.
pub const KEY_AREAS_FORMAT: u32 = 1;

impl KeyAreasFile {
    pub fn new(areas: Vec<KeyArea>) -> Self {
        Self {
            format: KEY_AREAS_FORMAT,
            areas,
            extra: serde_json::Map::new(),
        }
    }

    /// The file for `recipe`: its choices, each with the outline of the
    /// region it was given to. The name alone does not bind a choice: every
    /// build calls a duplicated region `region-copy-N` with the lowest free
    /// number, so an older build, which knows nothing of this file, gives a
    /// removed region's name to another one.
    pub fn of(recipe: &DevelopmentRecipe) -> Self {
        Self::new(
            recipe
                .key_areas
                .iter()
                .filter_map(|area| {
                    let region = recipe.regions.iter().find(|r| r.id == area.region)?;
                    Some(KeyArea {
                        outline: Some(outline_text(&region.shape)),
                        ..area.clone()
                    })
                })
                .collect(),
        )
    }

    /// Give `recipe` this file's choices. One whose region is gone, or has
    /// another outline than it was given to, is left out; the second kind is
    /// returned, with the region's present name, to be said on screen. A
    /// choice without an outline (written by hand) goes by its name.
    pub fn give(self, recipe: &mut DevelopmentRecipe) -> Vec<(KeyChoice, String)> {
        let mut lost = Vec::new();
        recipe.key_areas.clear();
        for mut area in self.areas {
            let Some(region) = recipe.regions.iter().find(|r| r.id == area.region) else {
                continue;
            };
            match area.outline.take() {
                Some(outline) if outline != outline_text(&region.shape) => {
                    lost.push((area.choice, region.name.clone()));
                }
                _ => recipe.key_areas.push(area),
            }
        }
        lost
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.format == KEY_AREAS_FORMAT,
            "key areas in format {} are newer than this build",
            self.format
        );
        validate_areas(&self.areas)
    }
}

/// What is said of a choice [`KeyAreasFile::give`] left out.
pub fn lost_key_choice_words(choice: KeyChoice, region: &str) -> String {
    let word = match choice {
        KeyChoice::Keep => "Keep",
        KeyChoice::Black => "Black",
    };
    format!(
        "{word} was taken off the region \u{201c}{region}\u{201d}: the region is not the one it was given to. \
         Another version of Strehl moved it, or made a new region under its name. Choose {word} \
         again if it belongs there."
    )
}

/// The areas' file beside `recipe_file`: `<name>.strehl-key-areas.json` beside
/// `<name>.strehl-edits.json`, else `<recipe>.key-areas` (beside a saved
/// version's payload or a recovery record, which are scanned for `*.json`).
pub fn key_areas_path(recipe_file: &std::path::Path) -> std::path::PathBuf {
    let name = recipe_file
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    match name.strip_suffix(".strehl-edits.json") {
        Some(stem) => recipe_file.with_file_name(format!("{stem}.strehl-key-areas.json")),
        None => recipe_file.with_extension("key-areas"),
    }
}

#[cfg(test)]
#[path = "key-areas-tests.rs"]
mod tests;

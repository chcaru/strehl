//! Where a change of the settings reaches, and what it does to the light there.
//!
//! No pixel is looked at. A place is laid on a grid of [`GRID`] by [`GRID`]
//! cells over the photograph, and a cell counts as touched if any of it may be.
//! So a held place is never missed; a change that passes within a cell or two of
//! it (some 20 px each on a 9504 px master) is held off too.
use crate::{Adjustments, DevelopmentRecipe, KeyChoice, RegionAdjustment, RegionShape};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

/// Cells along each side of a place's grid.
pub const GRID: usize = 512;
const WORDS: usize = GRID / 64;

/// A place on the photograph, in fractions of the file as it lies.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Place {
    Shape(RegionShape),
    /// `[row, first, end)` on the grid: a mask of any form.
    Cells(Vec<[u16; 3]>),
}

impl Place {
    pub fn validate(&self) -> Result<()> {
        match self {
            Self::Shape(shape) => shape.validate(),
            Self::Cells(runs) => {
                ensure!(!runs.is_empty(), "this mask covers nothing");
                ensure!(
                    runs.iter().all(|[y, a, b]| usize::from(*y) < GRID
                        && a < b
                        && usize::from(*b) <= GRID),
                    "a mask's rows lie on a grid of {GRID} by {GRID}"
                );
                Ok(())
            }
        }
    }

    /// Its box: left, top, right, bottom.
    pub fn bounds(&self) -> [f32; 4] {
        let (lo, hi) = match self {
            Self::Shape(shape) => shape.bounds(),
            Self::Cells(runs) => {
                let at = |v: Option<u16>| f32::from(v.unwrap_or(0)) / GRID as f32;
                let of = |f: fn(&[u16; 3]) -> u16| runs.iter().map(f);
                (
                    [at(of(|r| r[1]).min()), at(of(|r| r[0]).min())],
                    [at(of(|r| r[2]).max()), at(of(|r| r[0] + 1).max())],
                )
            }
        };
        [lo[0], lo[1], hi[0], hi[1]]
    }

    pub(super) fn cells(&self) -> Cells {
        let mut cells = Cells::none();
        match self {
            Self::Shape(shape) => cells.add(shape),
            Self::Cells(runs) => {
                for [y, a, b] in runs {
                    cells.run(usize::from(*y), usize::from(*a), usize::from(*b));
                }
            }
        }
        cells
    }
}

#[derive(Clone, PartialEq, Debug)]
pub(super) struct Cells(Vec<u64>);

impl Cells {
    fn none() -> Self {
        Self(vec![0; GRID * WORDS])
    }

    fn set(&mut self, x: usize, y: usize) {
        self.0[y * WORDS + x / 64] |= 1 << (x % 64);
    }

    fn run(&mut self, y: usize, first: usize, end: usize) {
        (first..end.min(GRID)).for_each(|x| self.set(x, y));
    }

    fn touches(&self, other: &Self) -> bool {
        self.0.iter().zip(&other.0).any(|(a, b)| a & b != 0)
    }

    /// Every cell that any of `shape` lies in, and none that is a whole cell off.
    fn add(&mut self, shape: &RegionShape) {
        let n = GRID as f32;
        let (lo, hi) = shape.bounds();
        let cell = |v: f32| ((v * n).floor().max(0.0) as usize).min(GRID - 1);
        let grid = |p: [f32; 2]| [p[0] * n, p[1] * n];
        let half = std::f32::consts::FRAC_1_SQRT_2;
        for y in cell(lo[1])..=cell(hi[1]) {
            for x in cell(lo[0])..=cell(hi[0]) {
                let (left, top) = (x as f32, y as f32);
                let centre = [left + 0.5, top + 0.5];
                let touched = match shape {
                    RegionShape::Rectangle { .. } => true,
                    RegionShape::Ellipse { center, radius } => {
                        // The cell's nearest point to the centre.
                        let (c, r) = (grid(*center), grid(*radius));
                        let near = [c[0].clamp(left, left + 1.0), c[1].clamp(top, top + 1.0)];
                        ((near[0] - c[0]) / r[0]).hypot((near[1] - c[1]) / r[1]) <= 1.001
                    }
                    RegionShape::Polygon { points } => {
                        shape.contains([centre[0] / n, centre[1] / n])
                            || points
                                .iter()
                                .zip(points.iter().cycle().skip(1))
                                .any(|(a, b)| distance(centre, grid(*a), grid(*b)) <= half)
                    }
                    RegionShape::Stroke { points, radius } => {
                        // In a space where the brush is a disc of radius 1.
                        let r = grid(*radius);
                        let round = |p: [f32; 2]| [p[0] / r[0], p[1] / r[1]];
                        let reach = 1.001 + (0.5 / r[0]).hypot(0.5 / r[1]);
                        let dot = [points[0], points[0]];
                        let ends = if points.len() == 1 { &dot[..] } else { points };
                        ends.array_windows::<2>().any(|[a, b]| {
                            distance(round(centre), round(grid(*a)), round(grid(*b))) <= reach
                        })
                    }
                };
                if touched {
                    self.set(x, y);
                }
            }
        }
    }

    /// `by` cells further on every side.
    pub(super) fn wider(&self, by: usize) -> Self {
        let mut out = self.clone();
        for y in 0..GRID {
            for x in 0..GRID {
                if self.0[y * WORDS + x / 64] >> (x % 64) & 1 == 1 {
                    for row in y.saturating_sub(by)..=(y + by).min(GRID - 1) {
                        out.run(row, x.saturating_sub(by), x + by + 1);
                    }
                }
            }
        }
        out
    }
}

/// From `p` to the line between `a` and `b`.
fn distance(p: [f32; 2], a: [f32; 2], b: [f32; 2]) -> f32 {
    let d = [b[0] - a[0], b[1] - a[1]];
    let t = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] * d[0] + d[1] * d[1]).max(1e-12);
    let t = t.clamp(0.0, 1.0);
    (p[0] - a[0] - t * d[0]).hypot(p[1] - a[1] - t * d[1])
}

/// Which part of the picture's light a change may alter.
#[derive(Clone, PartialEq, Debug)]
pub(super) enum Reach {
    Nowhere,
    Part(Cells),
    Everywhere,
}

impl Reach {
    pub(super) fn touches(&self, place: &Cells) -> bool {
        match self {
            Self::Nowhere => false,
            Self::Part(cells) => cells.touches(place),
            Self::Everywhere => true,
        }
    }
}

/// Where the picture may differ between two settings. The frame, a scale bar, a
/// name and a note change no light.
pub(super) fn reach(before: &DevelopmentRecipe, after: &DevelopmentRecipe) -> Reach {
    let mut near = Cells::none(); // what the neighbourhood stage may carry further
    let mut cells = Cells::none();
    let mut any = false;
    let everywhere = before.global != after.global
        || before.glints() != after.glints()
        || before.relief != after.relief
        || (before.relief_bare != after.relief_bare && after.relief > 0.0)
        || before.backdrop != after.backdrop
        || before.hdr.reference_white_nits != after.hdr.reference_white_nits
        || before.hdr.peak_nits != after.hdr.peak_nits;
    if everywhere {
        return Reach::Everywhere;
    }
    let region = |r: &DevelopmentRecipe, id: &str| r.regions.iter().find(|x| x.id == id).cloned();
    let mut add_region = |id: &str| {
        for shape in [region(before, id), region(after, id)]
            .into_iter()
            .flatten()
            .filter(|r| r.enabled)
        {
            cells.add(&shape.shape);
            any = true;
        }
    };
    let bare = |r: Option<RegionAdjustment>| {
        r.filter(|r| r.enabled).map(|r| RegionAdjustment {
            name: String::new(),
            note: String::new(),
            ..r
        })
    };
    let ids = |r: &DevelopmentRecipe| -> Vec<String> {
        let order = r.application_order();
        order.iter().map(|i| r.regions[*i].id.clone()).collect()
    };
    let (old, new) = (ids(before), ids(after));
    let both = |of: &[String], other: &[String]| -> Vec<String> {
        of.iter().filter(|id| other.contains(id)).cloned().collect()
    };
    let list = |r: &DevelopmentRecipe| r.regions.iter().map(|r| r.id.clone()).collect::<Vec<_>>();
    let moved = both(&old, &new) != both(&new, &old)
        || both(&list(before), &new) != both(&list(after), &old);
    for id in old.iter().chain(&new) {
        if moved
            || bare(region(before, id)) != bare(region(after, id))
            || before.key_choice(id) != after.key_choice(id)
            || before.adaptive_scope(Some(id)) != after.adaptive_scope(Some(id))
        {
            add_region(id);
        }
    }
    if before.adaptive_scope(None) != after.adaptive_scope(None) {
        return Reach::Everywhere;
    }
    // Local treatments act one on the other, in the order of their list.
    let laid = |r: &DevelopmentRecipe| -> Vec<Option<String>> {
        r.spatial.iter().map(|s| s.target_region.clone()).collect()
    };
    for id in reordered(&laid(before), &laid(after)) {
        match id {
            None => return Reach::Everywhere,
            Some(id) => add_region(&id),
        }
    }
    let on = |r: &DevelopmentRecipe| -> Vec<crate::Heal> {
        r.heals.iter().filter(|h| h.enabled).copied().collect()
    };
    let (old, new) = (on(before), on(after));
    // Where two covers overlap the later one wins, so their order is light too.
    for heal in unlike(&old, &new).into_iter().chain(reordered(&old, &new)) {
        near.add(&RegionShape::Ellipse {
            center: heal.center,
            radius: heal.radius,
        });
        any = true;
    }
    let lit = |r: &DevelopmentRecipe| -> Vec<crate::GroundSpot> {
        r.ground_spots
            .iter()
            .filter(|s| s.enabled)
            .cloned()
            .collect()
    };
    for spot in unlike(&lit(before), &lit(after)) {
        for [y, a, b] in spot.lit.iter().chain(&spot.edge) {
            let cell = |v: u32, i: usize| {
                let at = u64::from(spot.origin[i] + v) * GRID as u64;
                (at / u64::from(spot.frame[i].max(1))) as usize
            };
            let row = cell(*y, 1).min(GRID - 1);
            let last = cell(*y + 1, 1).min(GRID - 1);
            for row in row..=last {
                near.run(row, cell(*a, 0).min(GRID - 1), cell(*b, 0) + 1);
            }
        }
        any = true;
    }
    if !any {
        return Reach::Nowhere;
    }
    if before.relief > 0.0 && !before.relief_bare {
        // Relief as it was measured before step P2's part f reads the covers and the
        // regions too, so a change anywhere may move all of the picture.
        return Reach::Everywhere;
    }
    // The black key reads covered samples 17 px round it on a 9504 px master:
    // 1.4 cells on the short side of a picture of 3 by 2, 1.9 of one of 2 by 1.
    // Glints read the master itself, so a cover does not travel through them.
    let spreads = after.backdrop.is_some_and(|b| b.enabled);
    let by = if spreads { 3 } else { 1 };
    for (all, more) in cells.0.iter_mut().zip(&near.wider(by).0) {
        *all |= more;
    }
    Reach::Part(cells)
}

/// Of what stands in both lists, that which is not in the same order: all
/// between the first and the last difference.
fn reordered<T: PartialEq + Clone>(a: &[T], b: &[T]) -> Vec<T> {
    let both = |of: &[T], other: &[T]| -> Vec<T> {
        of.iter().filter(|x| other.contains(x)).cloned().collect()
    };
    let (a, b) = (both(a, b), both(b, a));
    let ends = a.iter().rev().zip(b.iter().rev());
    let same_end = ends.take_while(|(x, y)| x == y).count();
    let same_start = a.iter().zip(&b).take_while(|(x, y)| x == y).count();
    let end = a.len().saturating_sub(same_end);
    a.get(same_start..end).unwrap_or_default().to_vec()
}

/// What stands in one list and not in the other.
fn unlike<T: PartialEq + Clone>(a: &[T], b: &[T]) -> Vec<T> {
    let mut left = b.to_vec();
    let mut out = Vec::new();
    for item in a {
        match left.iter().position(|other| other == item) {
            Some(i) => drop(left.remove(i)),
            None => out.push(item.clone()),
        }
    }
    out.append(&mut left);
    out
}

/// What was done to the light, the words of section 11 of the design. In this
/// order: a limit allows its own word and all before it. *Toned* allows *cut to
/// black* too: the ground renders black, also in what is offered.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Mark {
    Captured,
    Chosen,
    Toned,
    CutToBlack,
    Mixed,
    Moved,
    Parted,
    Added,
    Drawn,
    NotDeclared,
}

impl Mark {
    pub const ALL: [Self; 10] = [
        Self::Captured,
        Self::Chosen,
        Self::Toned,
        Self::CutToBlack,
        Self::Mixed,
        Self::Moved,
        Self::Parted,
        Self::Added,
        Self::Drawn,
        Self::NotDeclared,
    ];

    /// Does a limit of this word leave a step with `mark` in what is offered?
    pub fn allows(self, mark: Self) -> bool {
        mark <= self || (self, mark) == (Self::Toned, Self::CutToBlack)
    }

    pub fn word(self) -> &'static str {
        match self {
            Self::Captured => "captured",
            Self::Chosen => "chosen",
            Self::Toned => "toned",
            Self::CutToBlack => "cut to black",
            Self::Mixed => "mixed",
            Self::Moved => "moved",
            Self::Parted => "parted",
            Self::Added => "added",
            Self::Drawn => "drawn",
            Self::NotDeclared => "not declared",
        }
    }

    /// A word that this build does not know counts as not declared.
    pub fn of(word: &str) -> Self {
        Self::ALL
            .into_iter()
            .find(|m| m.word() == word)
            .unwrap_or(Self::NotDeclared)
    }
}

/// What a change of Develop's settings does to the light. The model says it, not
/// whoever made the step. Taking a cover off marks nothing.
pub(super) fn marks(before: &DevelopmentRecipe, after: &DevelopmentRecipe) -> Vec<Mark> {
    let mut marks = Vec::new();
    let regions = |r: &DevelopmentRecipe, of: &dyn Fn(&RegionAdjustment) -> bool| {
        let on = r.regions.iter().filter(|x| x.enabled && of(x));
        on.map(|x| (x.shape.clone(), x.adjustments, x.source_range.clone()))
            .collect::<Vec<_>>()
    };
    let more = |of: &dyn Fn(&RegionAdjustment) -> bool| {
        let (old, new) = (regions(before, of), regions(after, of));
        new.iter().any(|r| !old.contains(r))
    };
    if more(&|r| r.source_range.is_some()) {
        marks.push(Mark::Chosen);
    }
    let toned = before.global != after.global
        || before.glints() != after.glints()
        || before.relief != after.relief
        || (before.relief_bare != after.relief_bare && after.relief > 0.0)
        || before.spatial != after.spatial
        || before.hdr.reference_white_nits != after.hdr.reference_white_nits
        || before.hdr.peak_nits != after.hdr.peak_nits
        || regions(before, &|r| r.adjustments != Adjustments::default())
            != regions(after, &|r| r.adjustments != Adjustments::default());
    if toned {
        marks.push(Mark::Toned);
    }
    let black = |r: &DevelopmentRecipe| {
        let areas = r.key_areas.iter();
        areas
            .filter(|a| a.choice == KeyChoice::Black)
            .map(|a| a.region.clone())
            .collect::<Vec<_>>()
    };
    if black(after).iter().any(|a| !black(before).contains(a))
        || after
            .ground_spots
            .iter()
            .any(|s| s.enabled && !before.ground_spots.contains(s))
        || (before.backdrop != after.backdrop && after.backdrop.is_some_and(|b| b.enabled))
    {
        marks.push(Mark::CutToBlack);
    }
    if after
        .heals
        .iter()
        .any(|h| h.enabled && !before.heals.contains(h))
    {
        marks.push(Mark::Drawn);
    }
    marks
}

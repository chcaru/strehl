//! A plate: the crop and straighten frame with two limits lifted. It may
//! extend past the photograph, where it is pure black, and it carries whole
//! quarter turns beside the small angle.
//!
//! A frame today's [`Crop`] can express is saved as that crop, so an older
//! build reads it exactly. Any other frame is a [`Plate`] in a file of its own
//! ([`PlateFile`]): the recipe is read strictly by every build, and an older
//! one would refuse all of a photograph's edits for one field it does not
//! know.
use crate::{Crop, DevelopmentRecipe};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

/// A frame holds at most this many times the photograph's own pixels.
pub const PLATE_MAX_AREA: f64 = 4.0;
/// No side is longer than this: JPEG's limit, and the smallest of the
/// formats an export writes.
pub const PLATE_MAX_SIDE: f64 = 65_535.0;
/// The outline's share of the frame in its tighter direction, at first.
pub const PLATE_FILL: f64 = 0.84;
/// The fills the tool accepts.
pub const PLATE_FILL_RANGE: std::ops::RangeInclusive<f64> = 0.2..=1.0;

/// The frame `min..max` in photograph fractions (it may pass 0 and 1), turned
/// about its own centre by `angle_deg` as a [`Crop`] is, then the picture in
/// it turned clockwise by `turns` quarter turns.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct Plate {
    pub min: [f64; 2],
    pub max: [f64; 2],
    #[serde(default)]
    pub angle_deg: f32,
    #[serde(default)]
    pub turns: u8,
}

/// Where an output pixel of a plate comes from.
#[derive(Clone, Copy, Debug)]
pub(crate) enum PlateMap {
    /// No small angle: output pixels are source pixels.
    Placed {
        x0: i64,
        y0: i64,
        frame: [i64; 2],
        turns: u8,
    },
    /// Sampled once, with Catmull-Rom in linear light.
    Tilted {
        centre: [f64; 2],
        cos: f64,
        sin: f64,
        half: [f64; 2],
        turns: u8,
    },
}

/// `d`, a direction in the turned picture, in the picture before `turns`
/// clockwise quarter turns.
#[inline]
pub(crate) fn unturn(d: [f64; 2], turns: u8) -> [f64; 2] {
    match turns % 4 {
        0 => d,
        1 => [d[1], -d[0]],
        2 => [-d[0], -d[1]],
        _ => [-d[1], d[0]],
    }
}

/// `d` after `turns` clockwise quarter turns.
#[inline]
pub(crate) fn turn(d: [f64; 2], turns: u8) -> [f64; 2] {
    unturn(d, (4 - turns % 4) % 4)
}

/// Nine decimals (a hundred-thousandth of a pixel), so that a saved plate
/// reads back exactly and two ways to the same frame compare equal.
fn tidy(v: f64) -> f64 {
    let t = (v * 1e9).round() / 1e9;
    if t == 0.0 { 0.0 } else { t }
}

fn tidy_angle(v: f64) -> f32 {
    let t = ((v * 1e4).round() / 1e4) as f32;
    if t == 0.0 { 0.0 } else { t }
}

impl Plate {
    /// The whole photograph, unturned.
    pub fn whole() -> Self {
        Self {
            min: [0.0; 2],
            max: [1.0; 2],
            angle_deg: 0.0,
            turns: 0,
        }
    }

    /// A frame from its centre and its finished size, both in the
    /// photograph's pixels, and the clockwise turn of the picture in degrees.
    pub fn from_view(
        photo: [u32; 2],
        centre: [f64; 2],
        output: [f64; 2],
        picture_turn_deg: f64,
    ) -> Self {
        let mut plate = Self::whole();
        plate.set_picture_turn(picture_turn_deg);
        let frame = plate.swap(output);
        for i in 0..2 {
            let size = f64::from(photo[i].max(1));
            plate.min[i] = tidy((centre[i] - frame[i] * 0.5) / size);
            plate.max[i] = tidy((centre[i] + frame[i] * 0.5) / size);
        }
        plate
    }

    pub fn from_crop(crop: &Crop) -> Self {
        Self {
            min: crop.min.map(f64::from),
            max: crop.max.map(f64::from),
            angle_deg: crop.angle_deg,
            turns: 0,
        }
    }

    /// The same frame as a [`Crop`], when one can express it: no quarter
    /// turn and nothing past the photograph.
    pub fn to_crop(&self, width: u32, height: u32) -> Option<Crop> {
        if self.turns != 0 {
            return None;
        }
        let inside = |v: f64| (-1e-7..=1.0 + 1e-7).contains(&v);
        if !self.min.iter().chain(&self.max).all(|v| inside(*v)) {
            return None;
        }
        let narrow = |v: [f64; 2]| v.map(|v| v.clamp(0.0, 1.0) as f32);
        let crop = Crop {
            min: narrow(self.min),
            max: narrow(self.max),
            angle_deg: self.angle_deg,
        };
        (crop.validate().is_ok() && crop.fits(width, height)).then_some(crop)
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.min
                .iter()
                .chain(&self.max)
                .all(|v| v.is_finite() && v.abs() <= 64.0),
            "the frame's edges must be finite and near the photograph"
        );
        ensure!(
            self.max[0] - self.min[0] >= 1e-4 && self.max[1] - self.min[1] >= 1e-4,
            "the frame must have positive area"
        );
        ensure!(self.turns < 4, "a frame holds 0 to 3 quarter turns");
        crate::recipe::bounded(
            self.angle_deg,
            -Crop::MAX_ANGLE_DEG,
            Crop::MAX_ANGLE_DEG,
            "straighten angle",
        )
    }

    /// [`Self::validate`], and the limits that need the photograph's size.
    pub fn check(&self, width: u32, height: u32) -> Result<()> {
        self.validate()?;
        let [w, h] = self.output_size(width, height).map(f64::from);
        ensure!(
            w * h <= PLATE_MAX_AREA * f64::from(width) * f64::from(height) + 1.0
                && w.max(h) <= PLATE_MAX_SIDE,
            "the frame, {w} x {h} px, is too large: at most {PLATE_MAX_AREA} times the photograph's \
             area and {PLATE_MAX_SIDE} px a side"
        );
        ensure!(
            self.overlaps(width, height),
            "the frame lies outside the photograph"
        );
        Ok(())
    }

    /// Sides `[a, b]` of the frame as the finished picture has them, or back.
    #[inline]
    pub fn swap<T: Copy>(&self, sides: [T; 2]) -> [T; 2] {
        if self.turns % 2 == 1 {
            [sides[1], sides[0]]
        } else {
            sides
        }
    }

    /// Centre and half extents of the unturned frame, photograph pixels.
    fn frame(&self, width: u32, height: u32) -> ([f64; 2], [f64; 2]) {
        let size = [f64::from(width), f64::from(height)];
        (
            std::array::from_fn(|i| (self.min[i] + self.max[i]) * 0.5 * size[i]),
            std::array::from_fn(|i| (self.max[i] - self.min[i]) * 0.5 * size[i]),
        )
    }

    pub fn centre_px(&self, width: u32, height: u32) -> [f64; 2] {
        self.frame(width, height).0
    }

    /// The finished picture's size in pixels, before any export resize.
    pub fn output_size(&self, width: u32, height: u32) -> [u32; 2] {
        self.swap(self.frame_px(width, height))
    }

    fn frame_px(&self, width: u32, height: u32) -> [u32; 2] {
        let (_, half) = self.frame(width, height);
        half.map(|h| ((2.0 * h).round().min(PLATE_MAX_SIDE * 64.0) as u32).max(1))
    }

    /// How far the picture is turned clockwise, degrees, -180 to 180.
    pub fn picture_turn_deg(&self) -> f64 {
        let t = f64::from(self.turns) * 90.0 - f64::from(self.angle_deg);
        if t > 180.0 { t - 360.0 } else { t }
    }

    /// Turn the picture to `deg` clockwise. The frame's stored sides are left
    /// alone, so a caller that keeps the finished size sets them again.
    pub fn set_picture_turn(&mut self, deg: f64) {
        let deg = if deg.is_finite() {
            deg.rem_euclid(360.0)
        } else {
            0.0
        };
        let turns = (deg / 90.0).round();
        self.angle_deg = tidy_angle(turns * 90.0 - deg);
        self.turns = (turns as i64).rem_euclid(4) as u8;
    }

    /// The same finished size and centre with the picture turned to `deg`.
    pub fn with_picture_turn(&self, photo: [u32; 2], deg: f64) -> Self {
        let (centre, half) = self.frame(photo[0], photo[1]);
        Self::from_view(photo, centre, self.swap(half.map(|h| h * 2.0)), deg)
    }

    /// A finished-picture offset from the frame's centre, in photograph
    /// pixels, as an offset in the photograph.
    pub fn to_photo(&self, d: [f64; 2]) -> [f64; 2] {
        let d = unturn(d, self.turns);
        let (sin, cos) = f64::from(self.angle_deg).to_radians().sin_cos();
        [cos * d[0] - sin * d[1], sin * d[0] + cos * d[1]]
    }

    /// The inverse of [`Self::to_photo`].
    pub fn from_photo(&self, d: [f64; 2]) -> [f64; 2] {
        let (sin, cos) = f64::from(self.angle_deg).to_radians().sin_cos();
        turn(
            [cos * d[0] + sin * d[1], -sin * d[0] + cos * d[1]],
            self.turns,
        )
    }

    /// The photograph pixel under each corner of the finished picture,
    /// clockwise from its top left.
    pub fn corners_px(&self, width: u32, height: u32) -> [[f64; 2]; 4] {
        let (c, h) = self.frame(width, height);
        let h = self.swap(h);
        [[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]].map(|[sx, sy]| {
            let d = self.to_photo([sx * h[0], sy * h[1]]);
            [c[0] + d[0], c[1] + d[1]]
        })
    }

    /// [`Self::corners_px`] of the pixels an export writes: an untilted
    /// frame lies on whole photograph pixels there.
    pub fn output_corners(&self, width: u32, height: u32) -> [[f64; 2]; 4] {
        let (centre, half) = match self.map(width, height) {
            PlateMap::Placed { x0, y0, frame, .. } => {
                let half = frame.map(|n| n as f64 * 0.5);
                ([x0 as f64 + half[0], y0 as f64 + half[1]], self.swap(half))
            }
            PlateMap::Tilted { centre, half, .. } => (centre, half),
        };
        [[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]].map(|[sx, sy]| {
            let d = self.to_photo([sx * half[0], sy * half[1]]);
            [centre[0] + d[0], centre[1] + d[1]]
        })
    }

    /// True when no part of the frame passes the photograph's edge.
    pub fn inside(&self, width: u32, height: u32) -> bool {
        let tolerance = 1e-3;
        self.corners_px(width, height).iter().all(|p| {
            (-tolerance..=f64::from(width) + tolerance).contains(&p[0])
                && (-tolerance..=f64::from(height) + tolerance).contains(&p[1])
        })
    }

    /// True when the frame shows some of the photograph (separating axes of
    /// two rectangles).
    fn overlaps(&self, width: u32, height: u32) -> bool {
        let size = [f64::from(width), f64::from(height)];
        let corners = self.corners_px(width, height);
        for i in 0..2 {
            if corners.iter().all(|p| p[i] <= 0.0) || corners.iter().all(|p| p[i] >= size[i]) {
                return false;
            }
        }
        let (c, h) = self.frame(width, height);
        let h = self.swap(h);
        let photo = [
            [0.0, 0.0],
            [size[0], 0.0],
            [size[0], size[1]],
            [0.0, size[1]],
        ]
        .map(|p: [f64; 2]| self.from_photo([p[0] - c[0], p[1] - c[1]]));
        (0..2).all(|i| photo.iter().any(|p| p[i] > -h[i]) && photo.iter().any(|p| p[i] < h[i]))
    }

    pub(crate) fn map(&self, width: u32, height: u32) -> PlateMap {
        let (centre, _) = self.frame(width, height);
        let frame = self.frame_px(width, height);
        if self.angle_deg == 0.0 {
            // The frame keeps its size; its corner goes to the nearest pixel.
            let corner = |i: usize| (centre[i] - f64::from(frame[i]) * 0.5).round() as i64;
            return PlateMap::Placed {
                x0: corner(0),
                y0: corner(1),
                frame: frame.map(i64::from),
                turns: self.turns,
            };
        }
        let (sin, cos) = f64::from(self.angle_deg).to_radians().sin_cos();
        PlateMap::Tilted {
            centre,
            cos,
            sin,
            half: self.swap(frame).map(|n| f64::from(n) * 0.5),
            turns: self.turns,
        }
    }
}

impl PlateMap {
    /// The photograph pixel under output pixel `(x, y)` of an untilted plate.
    #[inline]
    pub fn placed(x0: i64, y0: i64, frame: [i64; 2], turns: u8, x: i64, y: i64) -> [i64; 2] {
        let [fx, fy] = match turns {
            0 => [x, y],
            1 => [y, frame[1] - 1 - x],
            2 => [frame[0] - 1 - x, frame[1] - 1 - y],
            _ => [frame[0] - 1 - y, x],
        };
        [x0 + fx, y0 + fy]
    }

    /// The part of the finished picture the photograph fills, `[x0, y0, x1,
    /// y1)`, for an untilted plate that passes the photograph's edge. `None`
    /// for a plate that does not, and for a tilted one: its edge crosses
    /// pixels at an angle and no rectangle describes it.
    pub fn photo_area(&self, width: u32, height: u32, output: [u32; 2]) -> Option<[u32; 4]> {
        let Self::Placed {
            x0,
            y0,
            frame,
            turns,
        } = *self
        else {
            return None;
        };
        let (w, h) = (i64::from(width), i64::from(height));
        // The photograph inside the frame, frame coordinates.
        let lo = [(-x0).max(0), (-y0).max(0)];
        let hi = [(w - x0).min(frame[0]), (h - y0).min(frame[1])];
        if lo == [0, 0] && hi == frame {
            return None;
        }
        let [fw, fh] = frame;
        let r = match turns {
            0 => [lo[0], lo[1], hi[0], hi[1]],
            1 => [fh - hi[1], lo[0], fh - lo[1], hi[0]],
            2 => [fw - hi[0], fh - hi[1], fw - lo[0], fh - lo[1]],
            _ => [lo[1], fw - hi[0], hi[1], fw - lo[0]],
        };
        let [ow, oh] = output.map(i64::from);
        Some([
            r[0].clamp(0, ow) as u32,
            r[1].clamp(0, oh) as u32,
            r[2].clamp(0, ow) as u32,
            r[3].clamp(0, oh) as u32,
        ])
    }
}

impl DevelopmentRecipe {
    /// The frame in effect: the plate, else the crop, else none.
    pub fn frame(&self) -> Option<Plate> {
        self.plate
            .or_else(|| self.crop.as_ref().map(Plate::from_crop))
    }

    /// Set the frame as it will be saved: nothing for the whole photograph,
    /// a crop where today's crop can express it, otherwise a plate.
    pub fn set_frame(&mut self, frame: Option<Plate>, width: u32, height: u32) {
        self.crop = None;
        self.plate = None;
        let Some(frame) = frame.filter(|f| *f != Plate::whole()) else {
            return;
        };
        match frame.to_crop(width, height) {
            Some(crop) => self.crop = Some(crop),
            None => self.plate = Some(frame),
        }
    }

    /// The finished picture's size before any export resize.
    pub fn frame_size(&self, width: u32, height: u32) -> [u32; 2] {
        match (&self.plate, &self.crop) {
            (Some(plate), _) => plate.output_size(width, height),
            (None, Some(crop)) => crop.output_size(width, height),
            (None, None) => [width, height],
        }
    }
}

/// The plate's own file beside a photograph's edits (engineering rule 56).
/// Unknown fields are kept (`extra`) and written back as they were. Written
/// only for a frame the edits file cannot hold as a crop.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct PlateFile {
    pub format: u32,
    /// None only in a file kept for the fields a later build wrote.
    pub plate: Option<Plate>,
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
}

/// The format [`PlateFile`] is written in.
pub const PLATE_FORMAT: u32 = 1;

impl PlateFile {
    pub fn new(plate: Plate) -> Self {
        Self {
            format: PLATE_FORMAT,
            plate: Some(plate),
            extra: serde_json::Map::new(),
        }
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.format == PLATE_FORMAT,
            "a plate in format {} is newer than this build",
            self.format
        );
        self.plate.as_ref().map_or(Ok(()), Plate::validate)
    }
}

/// The plate's file beside `recipe_file`: `<name>.strehl-plate.json` beside
/// `<name>.strehl-edits.json`, else `<recipe>.plate` (beside a saved version's
/// payload or a recovery record, which are scanned for `*.json`).
pub fn plate_path(recipe_file: &std::path::Path) -> std::path::PathBuf {
    let name = recipe_file
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    match name.strip_suffix(".strehl-edits.json") {
        Some(stem) => recipe_file.with_file_name(format!("{stem}.strehl-plate.json")),
        None => recipe_file.with_extension("plate"),
    }
}

/// A finished size of the given shape (width to height) that holds `outline`
/// (width, height) with the outline filling `fill` of its tighter direction.
/// Without an aspect each side keeps its own margin.
pub fn plate_size(outline: [f64; 2], fill: f64, aspect: Option<[u32; 2]>) -> [f64; 2] {
    let fill = fill.clamp(*PLATE_FILL_RANGE.start(), *PLATE_FILL_RANGE.end());
    let [w, h] = outline.map(|v| v.max(1.0) / fill);
    match aspect {
        None => [w, h].map(f64::ceil),
        Some(shape) => {
            let [a, b] = lowest_terms(shape).map(f64::from);
            // Whole units of the ratio keep it exact; a ratio of large
            // numbers (an odd photograph's own) is rounded instead.
            let k = (w / a).max(h / b);
            if a.max(b) <= 32.0 {
                [a, b].map(|v| v * (k - 1e-9).ceil().max(1.0))
            } else {
                [a, b].map(|v| (v * k - 1e-6).ceil())
            }
        }
    }
}

/// `shape` divided by its greatest common divisor.
pub fn lowest_terms(shape: [u32; 2]) -> [u32; 2] {
    let [mut a, mut b] = shape.map(|v| v.max(1));
    while b != 0 {
        (a, b) = (b, a % b);
    }
    shape.map(|v| v.max(1) / a)
}

#[cfg(test)]
#[path = "plate-tests.rs"]
mod tests;

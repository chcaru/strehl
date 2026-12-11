//! Photosites the camera fills in (frontier plan P6).
//!
//! On the ILCE-7CR, 520 of the blue rows that were measured hold values the
//! camera computed from neighbouring sites before it wrote the RAW: their
//! photon variance is about 0.59 of a plain blue site's at the same level (their
//! read-noise variance about 0.79),
//! and their noise is shared with their neighbours (correlation 0.09 to 0.17,
//! where plain sites read 0.00 to 0.01). MEASURED on flat fields,
//! `experiments/frontier-impl-2026-12-10/p6.md`.
//!
//! The list of rows is **calibration data**, not code: it lives in the
//! camera's data profile (`crates/strehl-core/profiles/<model>.json`, read by
//! [`crate::profile::filled_sites_map`]) in sensor rows, and is turned into a
//! [`FilledSites`] for one frame geometry by
//! [`FilledSitesMap::for_active`]. A body with no map, or a frame whose active
//! area is not the one the map was measured on, gets no map and behaves as
//! before.
//!
//! The noise model carries it only when a caller attaches it
//! ([`crate::noise::NoiseModel::with_filled_sites`]); every entry point that
//! existed before ignores it, so a model without a map is the model it was.

use crate::CfaPlane;

/// The parsed data-profile entry: rows in **sensor** coordinates (rows of the
/// decoder's full buffer), as measured.
#[derive(Debug, Clone, PartialEq)]
pub struct FilledSitesMap {
    /// The plane whose sites are filled (blue on the ILCE-7CR).
    pub plane: CfaPlane,
    /// The decoder's full buffer the rows refer to, `[width, height]`.
    pub buffer: [usize; 2],
    /// The active area the map was measured in, `[x, y, width, height]`.
    pub active_area: [usize; 4],
    /// First and last sensor row the measurement could class (inclusive).
    /// Rows outside it are not known and are treated as plain.
    pub measured_rows: [usize; 2],
    /// The filled rows, sensor coordinates, ascending, each a row of `plane`.
    pub rows: Vec<usize>,
    /// A filled site's photon (shot) variance over a plain site's at one
    /// level, measured on lit flat fields.
    pub variance_factor: f32,
    /// The same ratio for the read-noise part, measured on darks.
    pub read_variance_factor: f32,
    /// The factors from higher ISOs on (`[[filled_sites.by_iso]]` in the
    /// profile), ascending by `from_iso`; [`Self::variance_factor`] and
    /// [`Self::read_variance_factor`] hold below the first. Empty: one pair
    /// for every ISO.
    pub by_iso: Vec<IsoFactors>,
    /// Correlation of a filled site's temporal residual with the same plane's
    /// sites one, two, ... sites along its row (same row, so also filled).
    pub along_row: Vec<f32>,
    /// Correlation with the same plane's sites one, two, ... rows of that
    /// plane above or below (plain rows).
    pub across_rows: Vec<f32>,
}

/// The filled sites' variance factors from one ISO up (the review of lane
/// p6: 0.59 at ISO 100, about 0.54 from ISO 400, where the ILCE-7CR's second
/// conversion gain starts).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct IsoFactors {
    /// The least ISO these factors hold at.
    pub from_iso: f32,
    /// Photon variance factor (see [`FilledSitesMap::variance_factor`]).
    pub variance_factor: f32,
    /// Read variance factor (see [`FilledSitesMap::read_variance_factor`]).
    pub read_variance_factor: f32,
}

/// Why a map cannot be used.
#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
pub enum FilledSitesError {
    #[error("filled-sites map: {0}")]
    Invalid(String),
    #[error(
        "filled-sites map measured on active area {map:?}, this frame's is {frame:?}: not applied"
    )]
    OtherGeometry { map: [usize; 4], frame: [usize; 4] },
}

impl FilledSitesMap {
    /// Check the map's own consistency (sorted unique rows inside the measured
    /// range, every row a row of `plane` given the active area's origin, a
    /// finite positive factor, correlations inside [-1, 1]).
    pub fn validate(&self) -> Result<(), FilledSitesError> {
        let bad = |m: String| Err(FilledSitesError::Invalid(m));
        let [ax, ay, aw, ah] = self.active_area;
        if ax + aw > self.buffer[0] || ay + ah > self.buffer[1] || aw == 0 || ah == 0 {
            return bad(format!(
                "active area {:?} outside buffer {:?}",
                self.active_area, self.buffer
            ));
        }
        let [lo, hi] = self.measured_rows;
        if lo > hi || lo < ay || hi >= ay + ah {
            return bad(format!("measured rows {lo}..{hi} outside the active area"));
        }
        for k in [self.variance_factor, self.read_variance_factor]
            .into_iter()
            .chain(
                self.by_iso
                    .iter()
                    .flat_map(|f| [f.variance_factor, f.read_variance_factor]),
            )
        {
            if !(k.is_finite() && k > 0.0) {
                return bad(format!("variance factor {k}"));
            }
        }
        for w in self.by_iso.windows(2) {
            if w[0].from_iso >= w[1].from_iso {
                return bad(format!("by_iso not ascending at ISO {}", w[1].from_iso));
            }
        }
        if self
            .by_iso
            .iter()
            .any(|f| !(f.from_iso.is_finite() && f.from_iso > 0.0))
        {
            return bad("by_iso with an ISO that is not positive".into());
        }
        if self
            .along_row
            .iter()
            .chain(&self.across_rows)
            .any(|r| !(r.is_finite() && (-1.0..=1.0).contains(r)))
        {
            return bad("a correlation outside [-1, 1]".into());
        }
        let parity = match self.plane {
            CfaPlane::R | CfaPlane::G1 => 0,
            CfaPlane::B | CfaPlane::G2 => 1,
        };
        for w in self.rows.windows(2) {
            if w[0] >= w[1] {
                return bad(format!("rows not ascending at {}", w[1]));
            }
        }
        for &r in &self.rows {
            if r < lo || r > hi {
                return bad(format!("row {r} outside the measured rows {lo}..{hi}"));
            }
            if (r - ay) % 2 != parity {
                return bad(format!("row {r} is not a row of {:?}", self.plane));
            }
        }
        Ok(())
    }

    /// The map for one frame, in that frame's active-area coordinates. The
    /// frame's active area (`[x, y, width, height]` in the decoder's buffer)
    /// must be the one the map was measured in.
    pub fn for_active(&self, active: [usize; 4]) -> Result<FilledSites, FilledSitesError> {
        self.for_active_with(active, self.variance_factor, self.read_variance_factor)
    }

    /// The photon and read variance factors at `iso`: those of the last
    /// [`Self::by_iso`] entry whose `from_iso` is at most `iso`, else the
    /// map's own.
    pub fn factors_at(&self, iso: f32) -> (f32, f32) {
        self.by_iso
            .iter()
            .rev()
            .find(|f| f.from_iso <= iso)
            .map_or((self.variance_factor, self.read_variance_factor), |f| {
                (f.variance_factor, f.read_variance_factor)
            })
    }

    /// [`Self::for_active`] with the factors for frames taken at `iso`
    /// ([`Self::factors_at`]).
    pub fn for_active_at(
        &self,
        active: [usize; 4],
        iso: f32,
    ) -> Result<FilledSites, FilledSitesError> {
        let (k, k_r) = self.factors_at(iso);
        self.for_active_with(active, k, k_r)
    }

    fn for_active_with(
        &self,
        active: [usize; 4],
        variance_factor: f32,
        read_variance_factor: f32,
    ) -> Result<FilledSites, FilledSitesError> {
        self.validate()?;
        if active != self.active_area {
            return Err(FilledSitesError::OtherGeometry {
                map: self.active_area,
                frame: active,
            });
        }
        let [_, ay, _, ah] = active;
        let mut filled = vec![false; ah];
        for &r in &self.rows {
            filled[r - ay] = true;
        }
        Ok(FilledSites {
            plane: self.plane,
            active_y: ay,
            filled,
            measured: [self.measured_rows[0] - ay, self.measured_rows[1] - ay],
            variance_factor,
            read_variance_factor,
            along_row: self.along_row.clone(),
            across_rows: self.across_rows.clone(),
        })
    }
}

/// The filled sites of one frame geometry, in active-area coordinates (the
/// coordinates of `CfaPlane::rggb_at`).
#[derive(Debug, Clone, PartialEq)]
pub struct FilledSites {
    plane: CfaPlane,
    active_y: usize,
    filled: Vec<bool>,
    measured: [usize; 2],
    variance_factor: f32,
    read_variance_factor: f32,
    along_row: Vec<f32>,
    across_rows: Vec<f32>,
}

impl FilledSites {
    /// The plane whose sites are filled.
    pub fn plane(&self) -> CfaPlane {
        self.plane
    }

    /// A filled site's photon (shot) variance over a plain site's.
    pub fn variance_factor(&self) -> f32 {
        self.variance_factor
    }

    /// A filled site's read-noise variance over a plain site's.
    pub fn read_variance_factor(&self) -> f32 {
        self.read_variance_factor
    }

    /// Number of filled rows.
    pub fn rows(&self) -> usize {
        self.filled.iter().filter(|f| **f).count()
    }

    /// First and last active row the map classes (inclusive).
    pub fn measured_rows(&self) -> [usize; 2] {
        self.measured
    }

    /// Whether active row `y` is a filled row.
    pub fn row_is_filled(&self, y: usize) -> bool {
        self.filled.get(y).copied().unwrap_or(false)
    }

    /// Whether sensor (buffer) row `row` is a filled row.
    pub fn sensor_row_is_filled(&self, row: usize) -> bool {
        row.checked_sub(self.active_y)
            .is_some_and(|y| self.row_is_filled(y))
    }

    /// Whether the site at active `(x, y)` is filled.
    pub fn is_filled(&self, x: usize, y: usize) -> bool {
        CfaPlane::rggb_at(x, y) == self.plane && self.row_is_filled(y)
    }

    /// The variance of the **mean** of plane `p`'s samples over active rows
    /// `y0..=y1` (a block many sites wide, one exposure), over the variance of
    /// the mean of as many independent plain samples, where a filled site's
    /// variance is `k` times a plain one's (at the block's level: the caller
    /// combines the two factors, [`crate::noise::NoiseModel::mean_variance_scale`]).
    ///
    /// Filled sites are not independent: with `f` the share
    /// of the block's rows of `p` that are filled, `a_i` the correlation with
    /// the sites `i` along the row (filled too) and `c_j` with the plain sites
    /// `j` rows of `p` away, a filled site adds `k (1 + 2 sum a_i)` and its
    /// cross terms with the plain rows `4 sqrt(k) sum c_j` (each such pair
    /// counted on both sides), so the ratio is
    /// `(1 - f) + f (k (1 + 2 sum a_i) + 4 sqrt(k) sum c_j)`. Edges of the
    /// block are ignored (a block much wider than the correlation length).
    /// Exactly 1 for any other plane or a block with no filled row.
    pub fn mean_scale(&self, p: CfaPlane, y0: usize, y1: usize, k: f32) -> f32 {
        if p != self.plane || y1 < y0 {
            return 1.0;
        }
        let parity = match p {
            CfaPlane::R | CfaPlane::G1 => 0,
            CfaPlane::B | CfaPlane::G2 => 1,
        };
        let (mut n, mut nf) = (0usize, 0usize);
        for y in (y0..=y1).filter(|y| y % 2 == parity) {
            n += 1;
            nf += usize::from(self.row_is_filled(y));
        }
        if nf == 0 {
            return 1.0;
        }
        let f = nf as f32 / n as f32;
        let along: f32 = self.along_row.iter().sum();
        let across: f32 = self.across_rows.iter().sum();
        let filled = k * (1.0 + 2.0 * along) + 4.0 * k.sqrt() * across;
        (1.0 - f) + f * filled
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn map() -> FilledSitesMap {
        FilledSitesMap {
            plane: CfaPlane::B,
            buffer: [40, 60],
            active_area: [2, 4, 32, 48],
            measured_rows: [9, 47],
            rows: vec![11, 17, 23, 41],
            variance_factor: 0.5,
            read_variance_factor: 0.8,
            by_iso: Vec::new(),
            along_row: vec![0.1],
            across_rows: vec![0.2],
        }
    }

    #[test]
    fn rows_land_on_their_active_rows_and_nowhere_else() {
        let s = map().for_active([2, 4, 32, 48]).unwrap();
        assert_eq!(s.rows(), 4);
        for y in 0..48 {
            let want = [7, 13, 19, 37].contains(&y);
            assert_eq!(s.row_is_filled(y), want, "{y}");
            assert_eq!(s.sensor_row_is_filled(y + 4), want, "{y}");
            assert_eq!(s.is_filled(1, y), want, "{y}");
            // the green beside a filled blue site is not filled
            assert!(!s.is_filled(0, y));
        }
        assert!(!s.sensor_row_is_filled(0));
        assert_eq!(s.variance_factor(), 0.5);
        assert_eq!(s.read_variance_factor(), 0.8);
        assert_eq!(s.measured_rows(), [5, 43]);
    }

    #[test]
    fn another_geometry_or_a_broken_map_is_refused() {
        assert!(matches!(
            map().for_active([2, 6, 32, 48]),
            Err(FilledSitesError::OtherGeometry { .. })
        ));
        // a row shifted by one is a green row: refused, never applied
        let mut m = map();
        m.rows[1] += 1;
        assert!(matches!(m.validate(), Err(FilledSitesError::Invalid(_))));
        let mut m = map();
        m.rows.swap(0, 1);
        assert!(m.validate().is_err());
        let mut m = map();
        m.variance_factor = f32::NAN;
        assert!(m.validate().is_err());
        let mut m = map();
        m.rows.push(49);
        assert!(m.validate().is_err());
    }

    #[test]
    fn the_mean_scale_follows_its_formula() {
        let s = map().for_active([2, 4, 32, 48]).unwrap();
        // blue rows 1, 3, ..., 11: six rows, row 7 filled
        let f = 1.0 / 6.0;
        let filled = 0.5 * (1.0 + 0.2) + 4.0 * 0.5f32.sqrt() * 0.2;
        let want = (1.0 - f) + f * filled;
        assert!((s.mean_scale(CfaPlane::B, 0, 11, 0.5) - want).abs() < 1e-6);
        assert_eq!(s.mean_scale(CfaPlane::B, 20, 30, 0.5), 1.0);
        assert_eq!(s.mean_scale(CfaPlane::R, 0, 47, 0.5), 1.0);
    }

    #[test]
    fn the_noise_model_changes_only_filled_sites_and_only_when_attached() {
        use crate::noise::{Levels, NoiseModel, PlaneNoise, Provenance};
        let p = PlaneNoise {
            gain_dn_per_e: 0.404,
            read_noise_e: 3.3,
            levels: Levels {
                black: 512.0,
                white: 15360.0,
            },
        };
        let plain = NoiseModel::new([p; 4], 100.0, Provenance::Profile);
        let mapped = plain
            .clone()
            .with_filled_sites(map().for_active([2, 4, 32, 48]).unwrap());
        assert!(plain.filled_sites().is_none());
        assert_eq!(mapped.filled_sites().map(FilledSites::rows), Some(4));
        let read = 3.3f32 * 0.404;
        for s in [0.0f32, 10.0, 1000.0, 9000.0] {
            for y in 0..48 {
                for x in 0..4 {
                    let q = CfaPlane::rggb_at(x, y);
                    let base = plain.variance(q, s);
                    // without a map, bit for bit the plain model
                    assert_eq!(plain.variance_at(q, x, y, s).to_bits(), base.to_bits());
                    let got = mapped.variance_at(q, x, y, s);
                    if q == CfaPlane::B && [7, 13, 19, 37].contains(&y) {
                        let want = 0.5 * 0.404 * s + 0.8 * read * read;
                        assert!((got - want).abs() <= 1e-4 * want, "{x} {y} {s}");
                    } else {
                        assert_eq!(got.to_bits(), base.to_bits(), "{x} {y} {s}");
                    }
                    // the plain entry points ignore the map
                    assert_eq!(mapped.variance(q, s).to_bits(), base.to_bits());
                }
            }
            assert_eq!(plain.mean_variance_scale(CfaPlane::B, 0, 11, s), 1.0);
            assert!(mapped.mean_variance_scale(CfaPlane::B, 0, 11, s) != 1.0);
            assert_eq!(mapped.mean_variance_scale(CfaPlane::G1, 0, 11, s), 1.0);
        }
        // a derived model keeps the map
        assert!(mapped.with_variance_scale(2.0).filled_sites().is_some());
    }
}

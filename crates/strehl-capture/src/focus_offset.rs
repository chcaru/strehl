//! V5 with A29 (survey 2, section 3.4): best focus moves as the lens stops
//! down. A frame taken at another aperture "at the same position" is
//! focused away from the plane it is meant to match: on the scarab, 5.5
//! lens units by f/6.3, 7.5 by f/7.1, 10 to 13 by f/8 and 13.5 by f/11, all
//! towards lower focus numbers (MEASURED 2026-12-05, glints and body
//! texture, `experiments/improvement-opportunities-2026-12-05`).
//!
//! The offsets are data, per lens, with a by-hand table in their place when
//! the owner gives one. A position focused at aperture `from` is focused at
//! aperture `to` at `position + between(from, to)`.
use serde::{Deserialize, Serialize};

/// Best focus at `f_number` less best focus at the table's reference.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct OffsetPoint {
    /// The camera's FNumber value (f/8 is 800).
    pub f_number: u64,
    /// Lens focus units.
    pub units: f64,
    /// Measured, else carried from the nearest measured aperture.
    #[serde(default)]
    pub measured: bool,
}

/// One lens's focus offsets by aperture.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct FocusOffsets {
    /// The lens they belong to, as the camera names it (`LensName`); `None`
    /// for any lens.
    #[serde(default)]
    pub lens: Option<String>,
    /// The aperture the offsets are against (its own offset is 0).
    pub reference: u64,
    pub points: Vec<OffsetPoint>,
    /// Where the numbers come from ("by hand" for the owner's own).
    #[serde(default)]
    pub source: String,
}

impl FocusOffsets {
    /// The owner's macro lens behind its 2x converter on the A7CR, f/5.6
    /// wide open (survey 2, section 3.4, both experiments): f/8 is the mean
    /// of -13.3 (glints), -11.0 and -10.3 (body, two runs); f/11 of -13.8
    /// (glints) and -13.5 (body). f/16 and f/22 are not measured; the shift
    /// had nearly stopped by f/11, so they carry its value.
    pub fn measured_scarab() -> Self {
        let p = |f_number, units, measured| OffsetPoint {
            f_number,
            units,
            measured,
        };
        Self {
            lens: None,
            reference: 560,
            points: vec![
                p(560, 0.0, true),
                p(630, -5.5, true),
                p(710, -7.5, true),
                p(800, -11.5, true),
                p(1100, -13.6, true),
                p(1600, -13.6, false),
                p(2200, -13.6, false),
            ],
            source: "measured on the scarab, 2026-12-05 (survey 2 section 3.4)".into(),
        }
    }

    /// The table's offset at `f_number`: linear in stops between its
    /// points, the end points' values beyond them. `None` for an empty table
    /// or a zero aperture.
    pub fn at(&self, f_number: u64) -> Option<f64> {
        if f_number == 0 {
            return None;
        }
        let mut points: Vec<&OffsetPoint> = self.points.iter().filter(|p| p.f_number > 0).collect();
        points.sort_by_key(|p| p.f_number);
        let (first, last) = (points.first()?, points.last()?);
        if f_number <= first.f_number {
            return Some(first.units);
        }
        if f_number >= last.f_number {
            return Some(last.units);
        }
        let stops = |f: u64| (f as f64).log2();
        points.windows(2).find_map(|w| {
            let (a, b) = (w[0], w[1]);
            (a.f_number..=b.f_number).contains(&f_number).then(|| {
                let t = (stops(f_number) - stops(a.f_number))
                    / (stops(b.f_number) - stops(a.f_number)).max(1e-12);
                a.units + t * (b.units - a.units)
            })
        })
    }

    /// Lens units to add to a position focused at aperture `from` so the
    /// same plane is in focus at `to` (0 when either is unknown).
    pub fn between(&self, from: u64, to: u64) -> f64 {
        match (self.at(from), self.at(to)) {
            (Some(a), Some(b)) => b - a,
            _ => 0.0,
        }
    }

    /// Whether `to` lies where the table was measured (not carried).
    pub fn measured_at(&self, f_number: u64) -> bool {
        let mut points: Vec<&OffsetPoint> = self.points.iter().collect();
        points.sort_by_key(|p| p.f_number);
        let last_measured = points.iter().rev().find(|p| p.measured).map(|p| p.f_number);
        last_measured.is_some_and(|m| f_number <= m)
    }

    /// Whether the table belongs to `lens` (any lens when it names none).
    pub fn fits(&self, lens: Option<&str>) -> bool {
        match (&self.lens, lens) {
            (None, _) => true,
            (Some(mine), Some(theirs)) => mine == theirs,
            (Some(_), None) => false,
        }
    }

    /// `position` moved by `units`, rounded and kept on the lens's scale.
    pub fn shift(position: u16, units: f64) -> u16 {
        (f64::from(position) + units).round().clamp(0.0, 65535.0) as u16
    }
}

/// The owner's lens as the camera names it (`LensName`, census 2026-11-28).
pub const OWNERS_LENS: &str = "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter";

/// The aperture a calibration starts from for a lens, and the apertures it
/// compares with it (the owner's decision 2 of 2026-12-07: "f/8 looks good as
/// the default ... would be good for calibration to auto select").
///
/// On the owner's lens f/8 gave more fine detail than f/5.6 on every subject
/// measured: the scarab 6 to 42 % (survey 2), the butterfly 28 % at 0.10 to
/// 0.25 cycles/px (`experiments/decisions-2026-12-07/aperture.md`). Wide open
/// the converter's aberrations limit it; by f/11 diffraction (cutoff 0.27
/// cycles/px) takes what f/8 kept. Both were measured near life size only, so
/// a calibration checks the neighbours at the subject's own magnification.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct AperturePreference {
    /// The lens, as the camera names it; `None` for any lens.
    #[serde(default)]
    pub lens: Option<String>,
    /// FNumber values (f/8 is 800).
    pub preferred: u64,
    pub compare: Vec<u64>,
    #[serde(default)]
    pub source: String,
}

impl AperturePreference {
    pub fn owners_macro() -> Self {
        Self {
            lens: Some(OWNERS_LENS.into()),
            preferred: 800,
            compare: vec![560, 1100],
            source: "measured on the scarab and the butterfly, 2026-12-05 and 2026-12-07".into(),
        }
    }

    /// Whether it belongs to `lens`. A host that does not name the lens is
    /// taken as the owner's (hosts name it since H29; a calibration's check
    /// corrects a wrong preference).
    pub fn fits(&self, lens: Option<&str>) -> bool {
        match (&self.lens, lens) {
            (None, _) | (Some(_), None) => true,
            (Some(mine), Some(theirs)) => mine == theirs,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_owners_lens_prefers_f8_and_checks_its_neighbours() {
        let p = AperturePreference::owners_macro();
        assert_eq!((p.preferred, p.compare.as_slice()), (800, &[560, 1100][..]));
        assert!(p.fits(Some(OWNERS_LENS)));
        assert!(p.fits(None));
        assert!(!p.fits(Some("FE 90mm F2.8 Macro G OSS")));
        let json = serde_json::to_string(&p).unwrap();
        assert_eq!(
            serde_json::from_str::<AperturePreference>(&json).unwrap(),
            p
        );
    }

    #[test]
    fn the_measured_offsets_and_between_apertures() {
        let t = FocusOffsets::measured_scarab();
        assert_eq!(t.at(560), Some(0.0));
        assert_eq!(t.at(630), Some(-5.5));
        assert_eq!(t.at(800), Some(-11.5));
        assert_eq!(t.at(2200), Some(-13.6));
        // Wider than the table: its first point.
        assert_eq!(t.at(400), Some(0.0));
        // Between points: linear in stops (f/9 between f/8 and f/11).
        let f9 = t.at(900).unwrap();
        let s = (900f64.log2() - 800f64.log2()) / (1100f64.log2() - 800f64.log2());
        assert!((f9 - (-11.5 + s * (-13.6 + 11.5))).abs() < 1e-9);
        // A plane focused at f/5.6 is in focus at f/8 11.5 units lower.
        assert!((t.between(560, 800) + 11.5).abs() < 1e-9);
        // From f/8 to f/22 (guide frames of an f/8 stack): 2.1 lower.
        assert!((t.between(800, 2200) + 2.1).abs() < 1e-9);
        assert_eq!(t.between(800, 800), 0.0);
        assert_eq!(t.between(0, 800), 0.0);
        assert!(t.measured_at(1100));
        assert!(!t.measured_at(2200));
        assert_eq!(FocusOffsets::shift(30000, -11.5), 29989);
        assert_eq!(FocusOffsets::shift(5, -11.5), 0);
        // The lens it belongs to.
        assert!(t.fits(Some("any")));
        let mine = FocusOffsets {
            lens: Some("FE 90mm F2.8 Macro G OSS".into()),
            ..t.clone()
        };
        assert!(mine.fits(Some("FE 90mm F2.8 Macro G OSS")));
        assert!(!mine.fits(Some("Another lens")));
        assert!(!mine.fits(None));
        // An empty table offsets nothing.
        let empty = FocusOffsets {
            points: vec![],
            ..t
        };
        assert_eq!(empty.between(560, 800), 0.0);
    }
}

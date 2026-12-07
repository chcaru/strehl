//! V5 with A29 (survey 2, section 3.4): best focus moves as the lens stops
//! down, so a position focused at one aperture is out of focus at another.
//! The desktop moves its positions by the measured offset where a frame or a
//! mark is made at another aperture than the one it is meant to match:
//!
//! - guide frames (taken stopped down) are commanded at the stack plane's
//!   position plus the offset from the stack's aperture to theirs, and
//!   `guide.json` records the plane they match as `position` (the engine
//!   compares it with the planes) with the lens's own `lens_position`;
//! - a new aperture moves marked Start and End by the offset between the
//!   two apertures;
//! - a calibration measured at another aperture gives bounds moved by the
//!   offset when they are taken.
//!
//! The offsets are data (`strehl_capture::focus_offset`). The owner's
//! choice lives beside `capture.json` in `capture-focus-offsets.json`: on or
//! off, and a table of their own in place of the measured one (by hand,
//! no driver needed). A missing file is the measured table, on.
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};
use strehl_capture::focus_offset::FocusOffsets;

/// The file beside `capture.json`.
pub(crate) const FILE: &str = "capture-focus-offsets.json";

/// The owner's focus-offset setting.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub(crate) struct FocusOffsetSetting {
    /// Positions follow the aperture.
    pub on: bool,
    /// The owner's own table, by hand; `None` uses the measured one.
    #[serde(default)]
    pub by_hand: Option<FocusOffsets>,
}

impl Default for FocusOffsetSetting {
    fn default() -> Self {
        Self {
            on: true,
            by_hand: None,
        }
    }
}

impl FocusOffsetSetting {
    pub fn path(capture_json: &Path) -> PathBuf {
        capture_json.with_file_name(FILE)
    }
    /// The setting at `path`: the default when there is no file; an error
    /// names a file that cannot be read (and the default is used).
    pub fn load(path: &Path) -> (Self, Option<String>) {
        match std::fs::read(path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (Self::default(), None),
            Err(e) => (Self::default(), Some(format!("{}: {e}", path.display()))),
            Ok(bytes) => match serde_json::from_slice::<Self>(&bytes) {
                Ok(s) => (s, None),
                Err(e) => (
                    Self::default(),
                    Some(format!(
                        "{}: {e}; the measured offsets are used",
                        path.display()
                    )),
                ),
            },
        }
    }
    pub fn save(&self, path: &Path) -> anyhow::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(path, serde_json::to_vec_pretty(self)?)?;
        Ok(())
    }
    /// The table in use for `lens` (the camera's lens name, when known):
    /// none when off or when the owner's table is for another lens.
    pub fn table(&self, lens: Option<&str>) -> Option<FocusOffsets> {
        if !self.on {
            return None;
        }
        let table = self
            .by_hand
            .clone()
            .unwrap_or_else(FocusOffsets::measured_scarab);
        table.fits(lens).then_some(table)
    }
    /// Lens units from a position focused at `from` to the same plane at
    /// `to` (0 when off, either is unknown, or they are the same).
    pub fn between(&self, lens: Option<&str>, from: Option<u64>, to: Option<u64>) -> f64 {
        match (self.table(lens), from, to) {
            (Some(t), Some(a), Some(b)) if a > 0 && b > 0 && a != b => t.between(a, b),
            _ => 0.0,
        }
    }
    /// The setting's line for the rig settings.
    pub fn help(&self) -> String {
        let table = self
            .by_hand
            .clone()
            .unwrap_or_else(FocusOffsets::measured_scarab);
        let points: Vec<String> = table
            .points
            .iter()
            .filter(|p| p.f_number != table.reference && p.measured)
            .map(|p| format!("{} {:+.1}", super::aperture::f_label(p.f_number), p.units))
            .collect();
        format!(
            "Best focus moves as the lens stops down: {} units from {} ({}). Guide frames, the marks on a new aperture and a calibration from another aperture move by it. Your own table: {FILE} beside the capture settings.",
            points.join(", "),
            super::aperture::f_label(table.reference),
            if self.by_hand.is_some() {
                "your table"
            } else {
                "measured on the scarab, 2026-12-05"
            }
        )
    }
}

/// `position` moved by `units` (rounded, kept on the lens's scale).
pub(crate) fn shift(position: u16, units: f64) -> u16 {
    FocusOffsets::shift(position, units)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_setting_defaults_to_the_measured_table_and_reads_the_owners() {
        let dir = tempfile::tempdir().unwrap();
        let path = FocusOffsetSetting::path(&dir.path().join("capture.json"));
        assert_eq!(path.file_name().unwrap(), FILE);
        let (s, error) = FocusOffsetSetting::load(&path);
        assert_eq!((s.clone(), error), (FocusOffsetSetting::default(), None));
        assert!(s.on);
        // f/5.6 to f/8 on the measured table: 11.5 units lower.
        assert!((s.between(None, Some(560), Some(800)) + 11.5).abs() < 1e-9);
        assert_eq!(s.between(None, Some(800), Some(800)), 0.0);
        assert_eq!(s.between(None, None, Some(800)), 0.0);
        // Off: nothing moves.
        let off = FocusOffsetSetting {
            on: false,
            ..s.clone()
        };
        off.save(&path).unwrap();
        let (read, error) = FocusOffsetSetting::load(&path);
        assert_eq!((read.clone(), error), (off, None));
        assert_eq!(read.between(None, Some(560), Some(800)), 0.0);
        // The owner's own table, for their lens only.
        std::fs::write(
            &path,
            r#"{"on":true,"by_hand":{"lens":"Lens A","reference":560,
                "points":[{"f_number":560,"units":0},{"f_number":800,"units":-20,"measured":true}],
                "source":"by hand"}}"#,
        )
        .unwrap();
        let (mine, error) = FocusOffsetSetting::load(&path);
        assert_eq!(error, None);
        assert!((mine.between(Some("Lens A"), Some(560), Some(800)) + 20.0).abs() < 1e-9);
        assert_eq!(mine.between(Some("Lens B"), Some(560), Some(800)), 0.0);
        assert!(mine.help().contains("your table"));
        // A file that cannot be read says so and uses the measured table.
        std::fs::write(&path, "{not json").unwrap();
        let (fallback, error) = FocusOffsetSetting::load(&path);
        assert_eq!(fallback, FocusOffsetSetting::default());
        assert!(error.unwrap().contains("measured offsets are used"));
        assert_eq!(shift(30000, -11.5), 29989);
    }
}

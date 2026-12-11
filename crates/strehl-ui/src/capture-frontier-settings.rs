//! The image-quality frontier plan's capture switches of lane `c3c2`
//! (`docs/proposals/2026-12-image-quality-frontier/capture.md`, C2 and C3).
//! Both are off by default; off is the desktop as it was.
//!
//! - `plan_step`: `as-today` (default) or `coherent-width`. With
//!   `coherent-width` a calibration sets the step `strehl survey` offers
//!   from the measured through-focus width of the finest band with signal
//!   (`step.coherent.step_offered`, 0.45 of that width) instead of the
//!   sharp-depth rule; the readout shows the width either way.
//! - `stillness_probe`: after a calibration, take the stillness probe at the
//!   busiest position (one four-shot group at the plan's shutter and one at
//!   an eighth of it) and read it with `strehl stillness probe`. Off by
//!   default because it spends capture time (eight exposures, about half a
//!   minute); the electronic shutter spends no actuations.
//!
//! They live beside `capture.json` in `capture-frontier.json`, read when
//! the Capture workspace opens; set by hand (or by an agent writing the
//! file), no driver needed. Fields this desktop does not know (other lanes'
//! switches) are kept by a save. A missing file is every switch off.
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

/// The file beside `capture.json`.
pub(crate) const FILE: &str = "capture-frontier.json";

/// Where a calibration's step comes from (C2).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub(crate) enum StepRule {
    /// The sharp-depth rule (`step_for`), as before the frontier plan.
    #[default]
    AsToday,
    /// 0.45 of the finest band's measured coherent width.
    CoherentWidth,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct FrontierSettings {
    pub plan_step: StepRule,
    pub stillness_probe: bool,
    /// Other lanes' fields, kept.
    #[serde(flatten)]
    pub other: serde_json::Map<String, serde_json::Value>,
}

impl FrontierSettings {
    pub fn path(capture_json: &Path) -> PathBuf {
        capture_json.with_file_name(FILE)
    }
    /// The settings at `path`: every switch off when there is no file; an
    /// error names a file that cannot be read (and the defaults are used).
    pub fn load(path: &Path) -> (Self, Option<String>) {
        match std::fs::read(path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (Self::default(), None),
            Err(e) => (Self::default(), Some(format!("{}: {e}", path.display()))),
            Ok(bytes) => match serde_json::from_slice::<Self>(&bytes) {
                Ok(s) => (s, None),
                Err(e) => (
                    Self::default(),
                    Some(format!(
                        "{}: {e}; the frontier switches are off",
                        path.display()
                    )),
                ),
            },
        }
    }
    /// Written by tests (and by a later switch in the UI); this desktop
    /// only reads the file. Other lanes' fields survive a save.
    #[cfg(test)]
    pub fn save(&self, path: &Path) -> anyhow::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(path, serde_json::to_vec_pretty(self)?)?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_is_off_and_other_fields_survive_a_save() {
        let dir = tempfile::tempdir().unwrap();
        let path = FrontierSettings::path(&dir.path().join("capture.json"));
        assert_eq!(path.file_name().unwrap(), FILE);
        let (s, error) = FrontierSettings::load(&path);
        assert_eq!(error, None);
        assert_eq!(s.plan_step, StepRule::AsToday);
        assert!(!s.stillness_probe);
        std::fs::write(
            &path,
            r#"{"plan_step":"coherent-width","stillness_probe":true,"plan_exposure":"by-capture-time"}"#,
        )
        .unwrap();
        let (s, error) = FrontierSettings::load(&path);
        assert_eq!(error, None);
        assert_eq!(s.plan_step, StepRule::CoherentWidth);
        assert!(s.stillness_probe);
        s.save(&path).unwrap();
        let v: serde_json::Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        assert_eq!(v["plan_exposure"], "by-capture-time");
        std::fs::write(&path, "{not json").unwrap();
        let (s, error) = FrontierSettings::load(&path);
        assert_eq!(s, FrontierSettings::default());
        assert!(error.unwrap().contains("switches are off"));
    }
}

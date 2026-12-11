//! The planner's switches (image-quality plan, capture items C1, C2 and C3:
//! `docs/proposals/2026-12-image-quality-frontier/capture.md`). Every switch
//! is off by default, and off is the planner as it was.
//!
//! - `plan.step`: `as-today` (default) or `coherent-width`. With
//!   `coherent-width` a calibration sets the step `strehl survey` offers from
//!   the measured through-focus width of the finest band with signal
//!   (`step.coherent.step_offered`, 0.45 of that width) instead of the
//!   sharp-depth rule. The survey measures that width only when this switch
//!   is on: off, a calibration does the work it did before.
//! - `plan.exposure`: `as-today` (default) or `by-capture-time`. With
//!   `by-capture-time` a calibration fills the shutter and ISO by the light
//!   a capture collects per second of capture time (C1,
//!   `capture-exposure-rule.rs`), held by the stillness the probe measured.
//! - `plan.stillness_probe`: after a calibration, take the stillness probe
//!   at the busiest position (one four-shot group at the plan's shutter and
//!   one at an eighth of it) and read it with `strehl stillness probe`. Off
//!   by default because it spends capture time (eight exposures, about half a
//!   minute); the electronic shutter spends no actuations.
//!
//! The desktop keeps each capture setting of its own in a small file beside
//! `capture.json` (`capture-focus-offsets.json`, `capture-lens-memory.json`);
//! `capture.json` itself is the connection and refuses fields it does not
//! know. The planner's switches are one `plan` group in `capture-plan.json`,
//! read when the Capture workspace opens; set by hand (or by an agent writing
//! the file), no driver needed. Fields this desktop does not know are kept by
//! a save, at the top level and inside `plan`. A missing file is every switch
//! off.
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

/// The file beside `capture.json`.
pub(crate) const FILE: &str = "capture-plan.json";

/// Where a calibration's step comes from (C2).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub(crate) enum StepRule {
    /// The sharp-depth rule (`step_for`).
    #[default]
    AsToday,
    /// 0.45 of the finest band's measured coherent width.
    CoherentWidth,
}

/// How a calibration chooses the exposure (C1).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub(crate) enum ExposureRule {
    /// The survey's advice at the camera's ISO.
    #[default]
    AsToday,
    /// Shutter and ISO by the light collected per second of capture time.
    ByCaptureTime,
}

/// The `plan` group.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct PlanSwitches {
    pub step: StepRule,
    pub exposure: ExposureRule,
    pub stillness_probe: bool,
    /// Fields this desktop does not know, kept.
    #[serde(flatten)]
    pub other: serde_json::Map<String, serde_json::Value>,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct PlanSettings {
    pub plan: PlanSwitches,
    /// Fields this desktop does not know, kept.
    #[serde(flatten)]
    pub other: serde_json::Map<String, serde_json::Value>,
}

impl PlanSettings {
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
                        "{}: {e}; the planner's switches are off",
                        path.display()
                    )),
                ),
            },
        }
    }
    /// Written by tests (and by a later switch in the UI); this desktop
    /// only reads the file. Unknown fields survive a save.
    #[cfg(test)]
    pub fn save(&self, path: &Path) -> anyhow::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(path, serde_json::to_vec_pretty(self)?)?;
        Ok(())
    }
    /// C2's switch is on.
    pub fn coherent_step(&self) -> bool {
        self.plan.step == StepRule::CoherentWidth
    }
    /// C1's switch is on.
    pub fn by_capture_time(&self) -> bool {
        self.plan.exposure == ExposureRule::ByCaptureTime
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_is_off_and_unknown_fields_survive_a_save() {
        let dir = tempfile::tempdir().unwrap();
        let path = PlanSettings::path(&dir.path().join("capture.json"));
        assert_eq!(path.file_name().unwrap(), FILE);
        let (s, error) = PlanSettings::load(&path);
        assert_eq!(error, None);
        assert_eq!(s, PlanSettings::default());
        assert_eq!(s.plan.step, StepRule::AsToday);
        assert_eq!(s.plan.exposure, ExposureRule::AsToday);
        assert!(!s.plan.stillness_probe && !s.coherent_step() && !s.by_capture_time());
        std::fs::write(
            &path,
            r#"{"plan":{"step":"coherent-width","exposure":"by-capture-time",
                "stillness_probe":true,"later":1},"lamp":{"x":2}}"#,
        )
        .unwrap();
        let (s, error) = PlanSettings::load(&path);
        assert_eq!(error, None);
        assert_eq!(s.plan.step, StepRule::CoherentWidth);
        assert_eq!(s.plan.exposure, ExposureRule::ByCaptureTime);
        assert!(s.plan.stillness_probe && s.coherent_step() && s.by_capture_time());
        s.save(&path).unwrap();
        let v: serde_json::Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        assert_eq!(v["plan"]["later"], 1);
        assert_eq!(v["lamp"]["x"], 2);
        assert_eq!(v["plan"]["exposure"], "by-capture-time");
        // A group naming one switch leaves the others off.
        std::fs::write(&path, r#"{"plan":{"exposure":"by-capture-time"}}"#).unwrap();
        let (s, _) = PlanSettings::load(&path);
        assert!(s.by_capture_time() && !s.coherent_step() && !s.plan.stillness_probe);
        // An unknown value is an error, and every switch is off.
        std::fs::write(&path, r#"{"plan":{"exposure":"brightest"}}"#).unwrap();
        let (s, error) = PlanSettings::load(&path);
        assert_eq!(s, PlanSettings::default());
        assert!(error.unwrap().contains("switches are off"));
        std::fs::write(&path, "{not json").unwrap();
        let (s, error) = PlanSettings::load(&path);
        assert_eq!(s, PlanSettings::default());
        assert!(error.unwrap().contains("switches are off"));
    }

    /// The effort's working name is in no file name, key or value.
    #[test]
    fn the_file_names_what_it_holds() {
        let saved = serde_json::to_string(&PlanSettings {
            plan: PlanSwitches {
                step: StepRule::CoherentWidth,
                exposure: ExposureRule::ByCaptureTime,
                stillness_probe: true,
                ..Default::default()
            },
            ..Default::default()
        })
        .unwrap();
        let name = ["fron", "tier"].concat();
        for text in [saved.as_str(), FILE] {
            assert!(!text.to_lowercase().contains(&name), "{text}");
        }
    }
}

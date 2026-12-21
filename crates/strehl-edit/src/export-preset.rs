//! One image export preset: the export's settings and two text switches. The
//! desktop's export presets (`strehl-ui`'s `export-presets.rs`) store it and
//! the command line's `develop --export-presets` reads it (hunt log Q53), so
//! both resolve a preset into the same [`ExportSettings`].
use crate::{ExportMetadata, ExportSettings};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

/// One photograph file, encoded from the developed master.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ImagePreset {
    /// `metadata` stays empty here; the switches below fill it per batch.
    pub settings: ExportSettings,
    /// Write the preferences' artist and copyright.
    #[serde(default)]
    pub copyright: bool,
    /// Write the photograph's description.
    #[serde(default)]
    pub description: bool,
}

impl ImagePreset {
    pub fn validate(&self) -> Result<()> {
        self.settings.validate()?;
        ensure!(
            self.settings.metadata.is_empty(),
            "A preset carries metadata switches, not the text itself"
        );
        Ok(())
    }

    /// The settings for one export, with the batch's text filled in.
    pub fn resolve(
        &self,
        artist: &str,
        copyright: &str,
        description: &str,
    ) -> Result<ExportSettings> {
        let mut settings = self.settings.clone();
        settings.metadata = ExportMetadata {
            artist: if self.copyright {
                artist.trim().into()
            } else {
                String::new()
            },
            copyright: if self.copyright {
                copyright.trim().into()
            } else {
                String::new()
            },
            description: if self.description {
                description.trim().into()
            } else {
                String::new()
            },
        };
        settings.validate()?;
        Ok(settings)
    }
}

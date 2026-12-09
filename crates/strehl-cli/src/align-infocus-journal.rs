//! The in-focus survey, measured once per file (GA with `strehl follow`).
//!
//! # Why
//!
//! The in-focus solve surveys every plane before it can plan a single tile:
//! a decode and a band per plane, about a sixth of the solve on the green
//! scarab. A plane's survey depends only on its own file: the band of its
//! alignment plane, stabilised with the camera's noise model and capped at
//! eight times the median of its own outlined subject. `strehl follow`
//! already decodes each plane's first member as it arrives, so it surveys
//! the plane then and the closing render reads the result instead.
//!
//! # What makes an entry valid
//!
//! An entry is a file named by the plane file's archive SHA-256 (the hash a
//! full decode verifies) and the survey's identity: [`SURVEY_VERSION`], the
//! subject outline the cap was measured on, the cap override, and the
//! survey grid. Every value is stored as its bits, so a journalled survey is
//! the computed survey bit for bit. Files that are not archives have no
//! declared hash and are never journalled.
//!
//! The entries live under the cache root (`infocus/<run>-<digest>/`), never in
//! the capture. Once a finished run's in-focus map is cached the render
//! removes them: they are needed again only if that map is.

use std::path::{Path, PathBuf};

use anyhow::{Context, Result};
use strehl_core::plane::PlaneGeometry;

use super::{PrepScratch, Stabiliser, Tuning, survey_of_plane, survey_size};

/// Bump when anything that changes a survey changes outside the identity:
/// the band, the stride, the pooling, the blur, the stabiliser's rule.
pub(crate) const SURVEY_VERSION: u32 = 1;

const MAGIC: &[u8; 8] = b"STRHSV01";

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

/// One run's survey entries.
pub(crate) struct SurveyJournal {
    dir: PathBuf,
    identity: String,
}

impl SurveyJournal {
    /// The journal of `run` under the cache root, for this tuning. `None`
    /// when the cache cannot be created.
    pub(crate) fn open(run: &Path, tuning: &Tuning) -> Option<Self> {
        use sha2::Digest;
        let canonical = run.canonicalize().ok()?;
        let name = canonical
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("run")
            .to_string();
        let digest = hex(&sha2::Sha256::digest(
            canonical.to_string_lossy().to_lowercase().as_bytes(),
        ));
        let dir = super::super::cache_root()
            .join("infocus")
            .join(format!("{name}-{}", &digest[..16]));
        let rings = std::fs::read_to_string(run.join("manifest.json"))
            .ok()
            .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok())
            // The rings the survey used: "null" for none, as for a
            // manifest without an outline (fix round 2 of 2026-12-09: one
            // from another framing is not used, so not journalled as used).
            .map(|v| super::manifest_rings(&v).map_or_else(|| "null".to_owned(), |r| r.to_string()))
            .unwrap_or_default();
        let identity = hex(&sha2::Sha256::digest(
            format!(
                "v{SURVEY_VERSION} rings {rings} cap {:?}",
                tuning.cap_fraction.map(f64::to_bits)
            )
            .as_bytes(),
        ))[..16]
            .to_string();
        Some(Self { dir, identity })
    }

    fn path(&self, sha: &str) -> PathBuf {
        self.dir.join(format!("{sha}-{}.survey", self.identity))
    }

    /// The journalled survey of the file with archive hash `sha`, if any.
    pub(crate) fn get(&self, sha: &str, geom: PlaneGeometry) -> Option<Vec<f32>> {
        let bytes = std::fs::read(self.path(sha)).ok()?;
        let (sw, sh) = survey_size(geom);
        if bytes.len() != 16 + 4 * sw * sh || &bytes[..8] != MAGIC {
            return None;
        }
        let dim = |at: usize| u32::from_le_bytes(bytes[at..at + 4].try_into().unwrap()) as usize;
        if dim(8) != sw || dim(12) != sh {
            return None;
        }
        Some(
            bytes[16..]
                .as_chunks::<4>()
                .0
                .iter()
                .map(|c| f32::from_le_bytes(*c))
                .collect(),
        )
    }

    /// Keep a survey; a failure to write is reported, never fatal.
    pub(crate) fn put(&self, sha: &str, geom: PlaneGeometry, survey: &[f32]) {
        let (sw, sh) = survey_size(geom);
        if survey.len() != sw * sh {
            return;
        }
        let mut bytes = Vec::with_capacity(16 + 4 * survey.len());
        bytes.extend_from_slice(MAGIC);
        bytes.extend_from_slice(&(sw as u32).to_le_bytes());
        bytes.extend_from_slice(&(sh as u32).to_le_bytes());
        for v in survey {
            bytes.extend_from_slice(&v.to_le_bytes());
        }
        let path = self.path(sha);
        let tmp = path.with_extension(format!("{}.tmp", std::process::id()));
        let done = std::fs::create_dir_all(&self.dir)
            .and_then(|()| std::fs::write(&tmp, &bytes))
            .and_then(|()| std::fs::rename(&tmp, &path));
        if let Err(e) = done {
            let _ = std::fs::remove_file(&tmp);
            eprintln!("alignment      : could not keep an in-focus survey ({e}); continuing");
        }
    }

    /// Remove the run's entries (every identity).
    pub(crate) fn remove(&self) -> Result<()> {
        if self.dir.exists() {
            std::fs::remove_dir_all(&self.dir)
                .with_context(|| format!("removing {}", self.dir.display()))?;
        }
        Ok(())
    }
}

/// A plane's survey from its own frame: the stabiliser measured on this
/// frame (its outlined subject's median), so the survey depends on the file
/// alone.
pub(crate) fn frame_survey(
    raw: &strehl_raw::Frame,
    plane: &[f32],
    geom: PlaneGeometry,
    subject: Option<&[bool]>,
    tuning: &Tuning,
    sc: &mut PrepScratch,
) -> Vec<f32> {
    let st = Stabiliser::from_frame(raw, plane, subject, tuning.cap_fraction);
    survey_of_plane(plane, geom, &st, sc)
}

/// `strehl follow`'s side: survey each plane as it arrives.
pub(crate) struct LiveSurveys {
    run: PathBuf,
    journal: SurveyJournal,
    tuning: Tuning,
    subject: Option<(PlaneGeometry, Option<Vec<bool>>)>,
    scratch: PrepScratch,
}

impl LiveSurveys {
    /// `None` when the render would not run the in-focus solve.
    pub(crate) fn open(run: &Path) -> Result<Option<Self>> {
        if !super::enabled()? {
            return Ok(None);
        }
        let tuning = super::tuning_from_env()?;
        Ok(SurveyJournal::open(run, &tuning).map(|journal| Self {
            run: run.to_path_buf(),
            journal,
            tuning,
            subject: None,
            scratch: PrepScratch::default(),
        }))
    }

    /// Survey the alignment frame `raw` of `path` unless it is journalled.
    /// Returns whether a survey was made.
    pub(crate) fn push(&mut self, path: &Path, raw: &strehl_raw::Frame) -> bool {
        let Some(sha) = strehl_raw::archive_sha256(path) else {
            return false;
        };
        let (geom, plane) = super::super::alignment_plane(raw);
        if self.journal.get(&sha, geom).is_some() {
            return false;
        }
        if self.subject.as_ref().is_none_or(|(g, _)| *g != geom) {
            self.subject = Some((geom, super::subject_mask(&self.run, geom)));
        }
        let subject = self.subject.as_ref().and_then(|(_, m)| m.as_deref());
        let survey = frame_survey(raw, &plane, geom, subject, &self.tuning, &mut self.scratch);
        self.journal.put(&sha, geom, &survey);
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Failing input: a survey written in another byte order or truncated, a
    /// plane of another size, or another identity read back as this one.
    #[test]
    fn a_survey_reads_back_to_the_bit_and_only_for_its_own_key() {
        let root =
            std::env::temp_dir().join(format!("strehl-survey-journal-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        let j = SurveyJournal {
            dir: root.join("run"),
            identity: "a".into(),
        };
        let geom = PlaneGeometry {
            width: 203,
            height: 117,
        };
        let (sw, sh) = survey_size(geom);
        let survey: Vec<f32> = (0..sw * sh)
            .map(|k| (k as f32 * 0.37).sin() * 1e-3 + f32::EPSILON)
            .collect();
        j.put("abc", geom, &survey);
        let got = j.get("abc", geom).expect("journalled");
        assert!(
            got.iter()
                .zip(&survey)
                .all(|(a, b)| a.to_bits() == b.to_bits())
        );
        assert!(j.get("abd", geom).is_none(), "another file");
        let other = PlaneGeometry {
            width: 211,
            height: 117,
        };
        assert!(j.get("abc", other).is_none(), "another plane size");
        let k = SurveyJournal {
            dir: root.join("run"),
            identity: "b".into(),
        };
        assert!(k.get("abc", geom).is_none(), "another identity");
        let path = j.path("abc");
        let bytes = std::fs::read(&path).unwrap();
        std::fs::write(&path, &bytes[..bytes.len() - 4]).unwrap();
        assert!(j.get("abc", geom).is_none(), "truncated");
        j.remove().unwrap();
        assert!(!root.join("run").exists());
        let _ = std::fs::remove_dir_all(&root);
    }
}

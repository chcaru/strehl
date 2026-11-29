//! Guide frames (survey section 5.1, N3 and N4): single stopped-down RAWs of
//! the same staging as a focus stack, recorded beside it.
//!
//! # Where they are found
//!
//! A capture records its guide frames in `<stack>/guide/guide.json`
//! (schema `strehl-guide-v1`): one entry per frame with its `file` (relative
//! to the JSON's folder, or absolute), the lens focus `position` in the
//! stack's own units, `when` it was taken (`before` or `after` the stack) and
//! the exposure. [`GUIDE_FRAMES_ENV`] names another `guide.json` (or a folder
//! holding one) instead, for a capture whose guide frames live elsewhere.
//!
//! Nothing here writes anything, and nothing is read unless a caller asks
//! for guide frames: discovery is only reached behind a default-off switch.
//!
//! # How they are decoded
//!
//! Exactly as a capture's frames: [`strehl_raw::decode`] (an `.ARW.straw`
//! archive or a plain `.ARW`), then the same alignment plane the solve builds
//! for every focal plane ([`super::alignment_plane`]).

use std::hash::{Hash, Hasher};
use std::path::{Path, PathBuf};

use anyhow::{Context, Result, bail, ensure};
use serde_json::Value;
use strehl_core::plane::PlaneGeometry;

/// Names a `guide.json` (or a folder containing one) to use instead of
/// `<stack>/guide/guide.json`.
pub(crate) const GUIDE_FRAMES_ENV: &str = "STREHL_GUIDE_FRAMES";

/// The schema a guide record must declare.
pub(crate) const GUIDE_SCHEMA: &str = "strehl-guide-v1";

/// When a guide frame was taken, relative to the stack.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, serde::Serialize)]
#[serde(rename_all = "lowercase")]
pub(crate) enum When {
    Before,
    After,
    /// Recorded without a `when`, or with another word.
    Other,
}

impl When {
    fn parse(v: &Value) -> Self {
        match v.as_str().map(|s| s.trim().to_ascii_lowercase()).as_deref() {
            Some("before") => When::Before,
            Some("after") => When::After,
            _ => When::Other,
        }
    }

    pub(crate) fn name(self) -> &'static str {
        match self {
            When::Before => "before",
            When::After => "after",
            When::Other => "other",
        }
    }
}

/// One guide frame as its record describes it.
#[derive(Clone, Debug)]
pub(crate) struct GuideFrame {
    /// The record's `file` as written.
    pub name: String,
    pub path: PathBuf,
    /// Lens focus position, in the stack's units.
    pub position: f64,
    pub when: When,
    pub f_number: Option<f64>,
    pub iso: Option<f64>,
    pub shutter_s: Option<f64>,
    /// File size, for identity.
    pub bytes: u64,
}

/// A stack's guide frames, in record order.
#[derive(Clone, Debug)]
pub(crate) struct GuideSet {
    /// The `guide.json` they were read from.
    pub source: PathBuf,
    pub frames: Vec<GuideFrame>,
}

impl GuideSet {
    /// Fold the record's identity into a key: every frame's path, size,
    /// position and sweep, in order.
    pub(crate) fn hash_into(&self, h: &mut impl Hasher) {
        GUIDE_SCHEMA.hash(h);
        for f in &self.frames {
            f.path.hash(h);
            f.bytes.hash(h);
            f.position.to_bits().hash(h);
            f.when.hash(h);
        }
    }
}

/// The record to read for `stack`: [`GUIDE_FRAMES_ENV`] if set, else
/// `<stack>/guide/guide.json` if it exists, else `None`.
pub(crate) fn record_path(stack: &Path) -> Result<Option<PathBuf>> {
    match std::env::var_os(GUIDE_FRAMES_ENV) {
        Some(p) if !p.is_empty() => {
            let p = PathBuf::from(p);
            let json = if p.is_dir() { p.join("guide.json") } else { p };
            ensure!(
                json.is_file(),
                "{GUIDE_FRAMES_ENV} names {}, which is not a guide record",
                json.display()
            );
            Ok(Some(json))
        }
        _ => {
            let json = stack.join("guide").join("guide.json");
            Ok(json.is_file().then_some(json))
        }
    }
}

/// Read a guide record. Every listed file must exist; a record that names a
/// missing frame is an error, never a smaller set.
pub(crate) fn read_record(json: &Path) -> Result<GuideSet> {
    let text =
        std::fs::read_to_string(json).with_context(|| format!("reading {}", json.display()))?;
    parse_record(json, &text)
}

fn parse_record(json: &Path, text: &str) -> Result<GuideSet> {
    let v: Value =
        serde_json::from_str(text).with_context(|| format!("parsing {}", json.display()))?;
    let schema = v["schema"].as_str().unwrap_or("");
    ensure!(
        schema == GUIDE_SCHEMA,
        "{}: schema {schema:?}, expected {GUIDE_SCHEMA:?}",
        json.display()
    );
    let base = json.parent().unwrap_or(Path::new("."));
    let Some(list) = v["frames"].as_array() else {
        bail!("{}: no frames array", json.display());
    };
    let mut frames = Vec::with_capacity(list.len());
    for (k, f) in list.iter().enumerate() {
        let name = f["file"]
            .as_str()
            .with_context(|| format!("{}: frame {k} has no file", json.display()))?;
        let position = f["position"]
            .as_f64()
            .filter(|p| p.is_finite())
            .with_context(|| format!("{}: frame {k} has no focus position", json.display()))?;
        let path = {
            let p = PathBuf::from(name);
            if p.is_absolute() { p } else { base.join(p) }
        };
        let bytes = std::fs::metadata(&path)
            .with_context(|| format!("{}: guide frame {}", json.display(), path.display()))?
            .len();
        ensure!(
            strehl_raw::is_raw_path(&path),
            "{}: guide frame {} is not a RAW or RAW archive",
            json.display(),
            path.display()
        );
        frames.push(GuideFrame {
            name: name.to_string(),
            path,
            position,
            when: When::parse(&f["when"]),
            f_number: f["f_number"].as_f64(),
            iso: f["iso"].as_f64(),
            shutter_s: f["shutter_s"].as_f64(),
            bytes,
        });
    }
    ensure!(!frames.is_empty(), "{}: no guide frames", json.display());
    Ok(GuideSet {
        source: json.to_path_buf(),
        frames,
    })
}

/// Decode one guide frame to the alignment plane every focal plane gets.
pub(crate) fn decode_plane(frame: &GuideFrame) -> Result<(PlaneGeometry, Vec<f32>)> {
    let raw = strehl_raw::decode(&frame.path)
        .with_context(|| format!("decoding guide frame {}", frame.path.display()))?;
    Ok(super::alignment_plane(&raw))
}

/// The lens focus position of each of `paths` (the focal planes, in stack
/// order), from the capture's own records.
///
/// A capture journal (`events.jsonl`) binds every file to the target its
/// group was taken at, which is authoritative. Without one, the manifest's
/// planned `focus_positions` are used if there is exactly one per plane.
pub(crate) fn plane_positions(dir: &Path, paths: &[PathBuf]) -> Result<Vec<f64>> {
    let events = dir.join("events.jsonl");
    if let Ok(text) = std::fs::read_to_string(&events) {
        // The capture journal binds each file name to its group's target (the
        // same records `pixel_shift_cmd::all_groups` reads); a torn final line
        // is ignored. A plane path is `<name>.straw` when archived, else
        // `<name>`.
        let mut by_path = std::collections::HashMap::new();
        for line in text.lines() {
            let Ok(e) = serde_json::from_str::<Value>(line) else {
                continue;
            };
            if !matches!(
                e["event"].as_str(),
                Some("capture_buffered" | "capture_complete")
            ) {
                continue;
            }
            let (Some(target), Some(files)) = (
                e["data"]["target"].as_f64(),
                e["data"]["response"]["files"].as_array(),
            ) else {
                continue;
            };
            for f in files {
                if let Some(name) = f["name"].as_str() {
                    by_path.insert(dir.join(format!("{name}.straw")), target);
                    by_path.insert(dir.join(name), target);
                }
            }
        }
        let found: Option<Vec<f64>> = paths.iter().map(|p| by_path.get(p).copied()).collect();
        if let Some(v) = found {
            return Ok(v);
        }
    }
    let manifest = dir.join("manifest.json");
    if let Ok(text) = std::fs::read_to_string(&manifest) {
        let v: Value = serde_json::from_str(&text)
            .with_context(|| format!("parsing {}", manifest.display()))?;
        if let Some(list) = v["focus_positions"].as_array() {
            let f: Vec<f64> = list.iter().filter_map(Value::as_f64).collect();
            if f.len() == paths.len() {
                return Ok(f);
            }
        }
    }
    bail!(
        "{}: the capture does not record a focus position for every one of its {} planes, \
         so guide frames cannot be matched to planes",
        dir.display(),
        paths.len()
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_record_parses_and_resolves_relative_files() {
        let dir = std::env::temp_dir().join(format!("strehl-guide-test-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join("a.ARW"), b"x").unwrap();
        let json = dir.join("guide.json");
        let text = r#"{"schema":"strehl-guide-v1","frames":[
            {"file":"a.ARW","position":58000,"when":"before","f_number":22.0}]}"#;
        let set = parse_record(&json, text).unwrap();
        assert_eq!(set.frames.len(), 1);
        assert_eq!(set.frames[0].path, dir.join("a.ARW"));
        assert_eq!(set.frames[0].position, 58000.0);
        assert_eq!(set.frames[0].when, When::Before);
        assert_eq!(set.frames[0].f_number, Some(22.0));

        // Failing inputs: wrong schema, a missing file, no position.
        let wrong = text.replace("strehl-guide-v1", "strehl-guide-v0");
        assert!(parse_record(&json, &wrong).is_err());
        let missing = text.replace("a.ARW", "b.ARW");
        assert!(parse_record(&json, &missing).is_err());
        let unplaced = text.replace("\"position\":58000,", "");
        assert!(parse_record(&json, &unplaced).is_err());
        std::fs::remove_dir_all(&dir).unwrap();
    }
}

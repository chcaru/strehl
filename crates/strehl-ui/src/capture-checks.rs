//! Lane frame-blur, round 10: the capture checker's "moved while shooting"
//! verdict kept in the library, beside the catalog, so that it lasts with the
//! capture and not only in the engine cache (the blur review's fourth and
//! fifth passes).
//!
//! The checker writes its verdict into its own journal in the engine cache
//! (`strehl_cli::follow_smear::stack_record`). When this desktop's checker
//! ends, the record that stands for the capture
//! (`strehl_cli::follow_smear::standing_record`) is copied here, into
//! `capture-checks.json` beside the catalog, keyed by the capture folder's
//! name. A render this desktop starts is given the switch and names the file
//! to the engine (`strehl_cli::follow_smear::LIBRARY_ENV`), which reads it
//! only when the
//! engine cache holds no standing record (cleared, or the capture copied or
//! moved), and only while it still describes the capture as it is now. So
//! the render's line, the Checks summary and this copy follow one rule.
//!
//! Only with the switch on (`STREHL_FOLLOW_SMEAR`): with it off, nothing is
//! read, written or passed on, and the render reads no stored verdict (round
//! 11); stored records stay untouched and are shown again when the switch is
//! on and they still stand. Never in a capture or run folder.
use anyhow::{Context, Result};
use serde_json::{Map, Value};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

pub(crate) const FILE_NAME: &str = "capture-checks.json";
/// The most captures kept; the oldest leave first.
const MAX_ENTRIES: usize = 4096;
/// A file larger than this is not read (it is rebuilt from nothing).
const MAX_FILE_BYTES: u64 = 32 << 20;
/// The field each entry carries for its age (Unix milliseconds).
const KEPT: &str = "kept_unix_ms";

/// The file beside the catalog this desktop opened; `None` before it opened
/// one, or with none.
static STORE: Mutex<Option<PathBuf>> = Mutex::new(None);

pub(crate) fn path_beside(catalog: &Path) -> Option<PathBuf> {
    catalog.parent().map(|dir| dir.join(FILE_NAME))
}

/// Called once the catalog is open.
pub(crate) fn set_store(path: Option<PathBuf>) {
    *STORE.lock().unwrap() = path;
}

pub(crate) fn store() -> Option<PathBuf> {
    STORE.lock().unwrap().clone()
}

/// Whether this desktop measures smear (its `STREHL_FOLLOW_SMEAR`, as passed
/// to the checker; an unknown value is off).
pub(crate) fn switched_on() -> bool {
    strehl_cli::follow_smear::enabled_or_warn().0
}

/// What a render this desktop starts is given (round 11: off is nothing).
/// With the switch on: the switch itself, so that the render reads and
/// shows a stored verdict, and the library file when it exists. With it
/// off: nothing, and the render reads no stored verdict.
pub(crate) fn render_env() -> Vec<(&'static str, std::ffi::OsString)> {
    render_env_with(switched_on(), store().as_deref())
}

pub(crate) fn render_env_with(
    on: bool,
    store: Option<&Path>,
) -> Vec<(&'static str, std::ffi::OsString)> {
    if !on {
        return Vec::new();
    }
    let mut env = vec![(strehl_cli::follow_smear::ENV, "on".into())];
    if let Some(store) = store.filter(|p| p.is_file()) {
        env.push((strehl_cli::follow_smear::LIBRARY_ENV, store.into()));
    }
    env
}

fn read(path: &Path) -> Map<String, Value> {
    std::fs::metadata(path)
        .ok()
        .filter(|m| m.len() <= MAX_FILE_BYTES)
        .and_then(|_| std::fs::read_to_string(path).ok())
        .and_then(|t| serde_json::from_str::<Value>(&t).ok())
        .and_then(|v| v.as_object().cloned())
        .unwrap_or_default()
}

/// Keeps `record` (the object under `stack_smear`) for the capture `run` in
/// the file at `path`, replacing an older one; written whole to a temporary
/// file and renamed over the old.
pub(crate) fn keep(path: &Path, run: &Path, record: &Value) -> Result<()> {
    let name = run
        .file_name()
        .and_then(|n| n.to_str())
        .context("A capture folder without a name")?;
    let mut all = read(path);
    let mut entry = record.clone();
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64);
    entry[KEPT] = Value::from(now);
    all.insert(name.to_owned(), entry);
    while all.len() > MAX_ENTRIES {
        let oldest = all
            .iter()
            .min_by_key(|(_, v)| v[KEPT].as_u64().unwrap_or(0))
            .map(|(k, _)| k.clone());
        match oldest {
            Some(k) => {
                all.remove(&k);
            }
            None => break,
        }
    }
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir)?;
    }
    let tmp = path.with_extension("json.partial");
    std::fs::write(&tmp, serde_json::to_vec(&Value::Object(all))?)
        .with_context(|| format!("Writing {}", tmp.display()))?;
    std::fs::rename(&tmp, path).with_context(|| format!("Replacing {}", path.display()))?;
    Ok(())
}

/// When this desktop's checker of `run` has ended: the record that stands
/// for the capture now (the checker's own, else this library's copy), kept
/// here when it came from the checker, and its words. Nothing with the switch
/// off.
pub(crate) fn settle(cache: &Path, run: &Path, store: Option<&Path>) -> Option<String> {
    if !switched_on() {
        return None;
    }
    settle_with(cache, run, store)
}

/// [`settle`] without the switch (tests).
pub(crate) fn settle_with(cache: &Path, run: &Path, store: Option<&Path>) -> Option<String> {
    let record = strehl_cli::follow_smear::standing_record(cache, run, store)?;
    if let Some(store) = store {
        let kept = strehl_cli::follow_smear::library_record(store, run);
        let same = kept.as_ref().is_some_and(|k| {
            strehl_cli::follow_smear::covered(k) == strehl_cli::follow_smear::covered(&record)
                && k["words"] == record["words"]
        });
        if !same {
            // A failure to keep it costs only its later copy.
            let _ = keep(store, run, &record);
        }
    }
    strehl_cli::follow_smear::record_words(&record)
}

#[cfg(test)]
#[path = "capture-checks-tests.rs"]
mod tests;

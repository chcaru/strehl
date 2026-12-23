//! The highlight-plan journal (`STREHL_HIGHLIGHT_PLAN_JOURNAL`, default on
//! since 2026-12-08 by the owner's decision; plan lane, round of 2026-12-08,
//! `experiments/round-2026-12-08/plan.md`).
//!
//! A tiered capture's highlight planning measures, from the RAWs, a few
//! numbers per plane that every later render measures again: each
//! companion's shift against its plane's base group, each base frame's
//! exposure ratio fit to its companion, and each ladder rung's shift and
//! ratio against the rung before. They are pure results of the files, the
//! placements and the settings, as the group measurements the group journal
//! keeps are. This journal keeps them beside it, under the same cache root
//! (`STREHL_CACHE_DIR`, never the capture folder), so a later render reads
//! them instead of measuring.
//!
//! A record's key is the SHA-256 of everything its measurement reads: each
//! file's archive SHA-256 (the hash its full decode verifies), the exact
//! bits of every number passed in (placements, scales, commanded ratios,
//! the lateral-colour profile), and a fingerprint of the settings: this
//! journal's version, the group check's version, the build's identity and
//! every `STREHL_*` variable of the environment except the few that cannot
//! change a measurement ([`IGNORED`]). A file that is not an archive, or a
//! setting changed, finds no record and is measured, as without the journal.
//! Values are stored as exact bits, so a journaled measurement is the
//! measurement (VERIFIED on the butterfly and scarab: masters and photograph
//! pixels bit-identical with and without it, plan.md).
use anyhow::{Context, Result};
use serde_json::{Value, json};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

/// `STREHL_HIGHLIGHT_PLAN_JOURNAL`: unset, empty or `on` (the default since
/// 2026-12-08: 46-76 KB per capture, a later render 11-15 s faster, pixels
/// bit-identical) keeps the highlight plan's measurements per capture for
/// later renders; `off` measures them in every render, as before.
pub const ENV: &str = "STREHL_HIGHLIGHT_PLAN_JOURNAL";

/// Raise with any change to what a journaled measurement computes or how a
/// record is keyed or stored. 2: the exposure ratio fit's hand-over is taken
/// over flat windows by default (`highlight_fusion::HANDOVER_ENV`, fix round
/// 2, evening of 2026-12-09).
pub const VERSION: u32 = 2;

/// `STREHL_*` variables that cannot change a measurement the journal keeps:
/// where things are written, traces and reports, and scheduling. Every other
/// one is in the fingerprint, so a setting not listed here invalidates.
const IGNORED: &[&str] = &[
    "STREHL_CACHE_DIR",
    "STREHL_FOLD_TRACE",
    "STREHL_HIGHLIGHT_REPORT",
    "STREHL_HIGHLIGHT_PLAN_JOURNAL",
    "STREHL_HIGHLIGHT_LOADERS",
    "STREHL_HIGHLIGHT_LOAD_AHEAD",
    "STREHL_HIGHLIGHT_WARM",
    "STREHL_PERF_OUT",
    "STREHL_UI_PROGRESS",
];

/// [`ENV`]: on or off; anything else is refused.
pub(crate) fn enabled() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(ENV),
        Ok(v) => enabled_from(&v),
    }
}

fn enabled_from(v: &str) -> Result<bool> {
    match v.trim() {
        "off" | "0" => Ok(false),
        "" | "on" | "1" => Ok(true),
        other => anyhow::bail!("{ENV}={other:?} is not on or off"),
    }
}

/// The settings a record was measured under (see the module comment).
fn fingerprint() -> &'static str {
    static FP: std::sync::OnceLock<String> = std::sync::OnceLock::new();
    FP.get_or_init(|| {
        let mut vars: Vec<(String, String)> = std::env::vars_os()
            .filter_map(|(k, v)| Some((k.into_string().ok()?, v.to_string_lossy().into_owned())))
            .filter(|(k, _)| in_fingerprint(k))
            .collect();
        vars.sort();
        let mut text = format!(
            "highlight plan journal {VERSION}\ngroup check {}\nbuild {}\n",
            crate::pixel_shift_cmd::group_check_version(),
            env!("STREHL_BUILD_ID")
        );
        for (k, v) in vars {
            text += &format!("{k}={v}\n");
        }
        sha256_hex(text.as_bytes())
    })
}

/// Whether the fingerprint names this variable.
pub(crate) fn in_fingerprint(k: &str) -> bool {
    k.to_ascii_uppercase().starts_with("STREHL_")
        && !IGNORED.iter().any(|i| i.eq_ignore_ascii_case(k))
}

fn sha256_hex(bytes: &[u8]) -> String {
    use sha2::Digest;
    sha2::Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

/// Each file's archive SHA-256 (read once per process), or `None` if any is
/// not an archive: then nothing about it is journaled.
pub(crate) fn file_ids(paths: &[&Path]) -> Option<Vec<String>> {
    static IDS: std::sync::OnceLock<Mutex<HashMap<PathBuf, Option<String>>>> =
        std::sync::OnceLock::new();
    let ids = IDS.get_or_init(Default::default);
    paths
        .iter()
        .map(|p| {
            if let Some(known) = ids.lock().unwrap_or_else(|e| e.into_inner()).get(*p) {
                return known.clone();
            }
            let id = strehl_raw::archive_sha256(p);
            ids.lock()
                .unwrap_or_else(|e| e.into_inner())
                .insert(p.to_path_buf(), id.clone());
            id
        })
        .collect()
}

/// A record's key: `kind` and its inputs `parts`, under the fingerprint.
pub(crate) fn key(kind: &str, parts: &[String]) -> String {
    let mut text = format!("{}\n{kind}\n", fingerprint());
    for p in parts {
        text += p;
        text.push('\n');
    }
    sha256_hex(text.as_bytes())
}

/// A float as its exact bits, and back.
pub(crate) fn fbits(v: f64) -> String {
    format!("{:016x}", v.to_bits())
}

pub(crate) fn unfbits(v: &Value) -> Option<f64> {
    u64::from_str_radix(v.as_str()?, 16)
        .ok()
        .map(f64::from_bits)
}

/// The journal of one capture folder.
pub(crate) struct PlanJournal {
    path: PathBuf,
    records: Mutex<HashMap<String, Value>>,
    used: std::sync::atomic::AtomicUsize,
    written: std::sync::atomic::AtomicUsize,
}

impl PlanJournal {
    /// The journal of the capture folder `dir` with its readable records of
    /// this version (a torn or foreign line is skipped), or `None` when
    /// [`ENV`] is off.
    pub(crate) fn open(dir: &Path) -> Result<Option<Self>> {
        if !enabled()? {
            return Ok(None);
        }
        let canonical = std::fs::canonicalize(dir).unwrap_or_else(|_| dir.to_path_buf());
        let digest = sha256_hex(canonical.to_string_lossy().as_bytes());
        let leaf = dir
            .file_name()
            .map(|n| n.to_string_lossy().into_owned())
            .unwrap_or_else(|| "stack".into());
        let path = crate::align_cmd::cache_root()
            .join("highlight-plans")
            .join(format!("{leaf}-{}.jsonl", &digest[..16]));
        Ok(Some(Self::at(path)))
    }

    /// The journal file `path` (tests).
    pub(crate) fn at(path: PathBuf) -> Self {
        let mut records = HashMap::new();
        if let Ok(text) = std::fs::read_to_string(&path) {
            for line in text.lines() {
                let Ok(r) = serde_json::from_str::<Value>(line) else {
                    continue;
                };
                if r["v"].as_u64() != Some(u64::from(VERSION)) {
                    continue;
                }
                if let Some(k) = r["key"].as_str() {
                    records.insert(k.to_string(), r["value"].clone());
                }
            }
        }
        Self {
            path,
            records: Mutex::new(records),
            used: Default::default(),
            written: Default::default(),
        }
    }

    pub(crate) fn get(&self, key: &str) -> Option<Value> {
        let v = self
            .records
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .get(key)
            .cloned();
        if v.is_some() {
            self.used.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        }
        v
    }

    /// Append one record (one line, flushed); a failure to write costs only
    /// the next render a measurement, so it is reported, not fatal.
    pub(crate) fn put(&self, key: String, value: Value) {
        use std::io::Write;
        let mut records = self.records.lock().unwrap_or_else(|e| e.into_inner());
        if records.contains_key(&key) {
            return;
        }
        let line = json!({ "v": VERSION, "key": key, "value": value }).to_string();
        let written = self
            .path
            .parent()
            .map_or(Ok(()), std::fs::create_dir_all)
            .and_then(|()| {
                let mut f = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&self.path)?;
                writeln!(f, "{line}")?;
                f.flush()
            });
        match written {
            Ok(()) => {
                self.written
                    .fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                records.insert(key, value);
            }
            Err(e) => eprintln!(
                "highlights      : could not journal a highlight-plan measurement in {}: {e}",
                self.path.display()
            ),
        }
    }

    /// Records used and written by this process so far, and the file.
    pub(crate) fn counts(&self) -> (usize, usize, &Path) {
        (
            self.used.load(std::sync::atomic::Ordering::Relaxed),
            self.written.load(std::sync::atomic::Ordering::Relaxed),
            &self.path,
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_record_survives_a_reopen_and_a_torn_line_is_skipped() {
        let dir =
            std::env::temp_dir().join(format!("strehl-plan-journal-test-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let path = dir.join("j.jsonl");
        let j = PlanJournal::at(path.clone());
        j.put("a".into(), json!({ "x": fbits(0.1 + 0.2) }));
        j.put(
            "a".into(),
            json!({ "x": "ignored: the first record stands" }),
        );
        // A torn line and a foreign version are skipped.
        {
            use std::io::Write;
            let mut f = std::fs::OpenOptions::new()
                .append(true)
                .open(&path)
                .unwrap();
            writeln!(f, "{{\"v\":{VERSION},\"key\":\"b\",\"val").unwrap();
            writeln!(f, "{{\"v\":999,\"key\":\"c\",\"value\":1}}").unwrap();
        }
        let again = PlanJournal::at(path);
        let x = again.get("a").and_then(|v| unfbits(&v["x"]));
        assert_eq!(x.map(f64::to_bits), Some((0.1f64 + 0.2).to_bits()));
        assert!(again.get("b").is_none() && again.get("c").is_none());
        assert_eq!(again.counts().0, 1);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_key_changes_with_every_part_and_the_kind() {
        let k = |kind: &str, parts: &[&str]| {
            key(
                kind,
                &parts.iter().map(|s| s.to_string()).collect::<Vec<_>>(),
            )
        };
        let base = k("fit", &["a", "b"]);
        assert_eq!(base, k("fit", &["a", "b"]));
        assert_ne!(base, k("fit", &["a", "c"]));
        assert_ne!(base, k("fit", &["ab"]));
        assert_ne!(base, k("shift", &["a", "b"]));
    }

    #[test]
    fn the_switch_refuses_a_typo() {
        for (v, want) in [
            ("on", true),
            ("1", true),
            ("off", false),
            ("", true),
            (" 0 ", false),
        ] {
            assert_eq!(enabled_from(v).unwrap(), want, "{v:?}");
        }
        for typo in ["yes", "true", "o n"] {
            let err = enabled_from(typo).unwrap_err().to_string();
            assert!(err.starts_with(ENV), "{typo:?}: {err}");
        }
    }
}

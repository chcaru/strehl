//! Which exports and presets are one-file gain-map AVIFs (lane d6-gainmap;
//! `STREHL_GAIN_MAP`, on by default since 2026-12-16, `off` for the build
//! before), kept in files of their own (engineering ledger rule 56, the dust
//! tool's pattern).
//!
//! `ExportSettings::gain_map` is never serialised, so the presets file and
//! the projects catalog stay exactly what older builds write and read (their
//! settings refuse unknown fields). The mark lives beside each:
//!
//! - `export-presets.gain-map.json` beside `export-presets.json`: the ids of
//!   presets set to "SDR and HDR in one file";
//! - `projects.gain-map.json` beside `projects.json`: the ids of recorded
//!   exports written that way.
//!
//! Each holds `{"format": 1, "ids": [...]}`. Fields this build does not
//! know are kept: read into the marks and written back unchanged with every
//! rewrite (engineering ledger rule 56: a newer build's field is never lost
//! by an older build's save). A later build that adds a field whose meaning
//! depends on the ids must also raise `format`; this build then keeps the
//! whole file as it is (below). Written before its main file on every save
//! while the switch is on, under the main file's lock (the presets' marks
//! are merged there with what another window wrote, [`merge`]); removed when
//! empty and nothing else is in it; read after the main file. A file this
//! build cannot read (damaged, or a later format) is kept as it was: never
//! replaced or removed, and no choice is marked until a build that reads it
//! opens it. With the switch off nothing here is written; the presets'
//! marks are read, only to say that a marked preset wrote an HDR file.
//!
//! An older build rewrites the main files without touching these. What it
//! can lose is a mark whose id it changes: an entry restored from a recovery
//! copy keeps its id, but a preset it deletes and makes again gets a new one.
//! Such a preset reads as HDR, and exports today's HDR AVIF; a history entry
//! whose mark is gone is still recognised by its file (an AVIF with the
//! `tmap` brand), see [`is_gain_map_file`].
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    io::{Read, Write},
    path::{Path, PathBuf},
};

/// The marks file's format this build writes and reads.
pub(crate) const FORMAT: u32 = 1;
const MAX_BYTES: u64 = 4 * 1024 * 1024;
const MAX_IDS: usize = 100_000;

/// What a desktop shows when a marks file cannot be read.
pub(crate) const UNREAD: &str = "The one-file (SDR and HDR) choices could not be read (a damaged file, or one from a newer build). They are kept as they were; this window shows those exports and presets as HDR and offers no one-file choice until a build that reads them opens them.";

/// Fields of a marks file this build does not know, kept as they were.
pub(crate) type Extra = BTreeMap<String, serde_json::Value>;

#[derive(Serialize, Deserialize)]
struct MarksFile {
    format: u32,
    #[serde(default)]
    ids: BTreeSet<String>,
    #[serde(flatten)]
    extra: Extra,
}

/// One marks file as read.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) enum Marks {
    /// No file: nothing is marked.
    #[default]
    Absent,
    Read {
        ids: BTreeSet<String>,
        /// Written back with every rewrite.
        extra: Extra,
    },
    /// Kept as it was; the reason in words.
    Unreadable(String),
}

impl Marks {
    /// Marks with these ids and nothing else (as this build writes them).
    pub fn of(ids: BTreeSet<String>) -> Self {
        Self::Read {
            ids,
            extra: Extra::new(),
        }
    }

    pub fn contains(&self, id: &str) -> bool {
        matches!(self, Self::Read { ids, .. } if ids.contains(id))
    }

    pub fn ids(&self) -> BTreeSet<String> {
        match self {
            Self::Read { ids, .. } => ids.clone(),
            _ => BTreeSet::new(),
        }
    }

    pub fn unreadable(&self) -> bool {
        matches!(self, Self::Unreadable(_))
    }
}

/// A window's marks merged with the file another window may have written
/// since this one read it: what this window added since `base` is added,
/// what it removed is removed, everything else is the file's.
pub(crate) fn merge(
    base: &BTreeSet<String>,
    mine: &BTreeSet<String>,
    disk: &BTreeSet<String>,
) -> BTreeSet<String> {
    let mut out: BTreeSet<String> = disk.difference(&(base - mine)).cloned().collect();
    out.extend(mine.difference(base).cloned());
    out
}

/// Whether the desktop offers the one-file export at all.
pub(crate) fn offered() -> bool {
    #[cfg(test)]
    if let Some(on) = TEST_OFFERED.with(std::cell::Cell::get) {
        return on;
    }
    strehl_edit::finish_switches::gain_map_offered()
}

#[cfg(test)]
thread_local! {
    /// A test's own answer for [`offered`], on its thread only (the switch is
    /// read once per process).
    static TEST_OFFERED: std::cell::Cell<Option<bool>> = const { std::cell::Cell::new(None) };
}

/// For tests: what [`offered`] answers on this thread.
#[cfg(test)]
pub(crate) fn set_offered_for_test(on: Option<bool>) {
    TEST_OFFERED.with(|cell| cell.set(on));
}

/// The marks file beside `main` (`export-presets.json`, `projects.json`).
pub(crate) fn path_beside(main: &Path) -> PathBuf {
    main.with_extension("gain-map.json")
}

/// Read the marks beside `main`.
pub(crate) fn read(main: &Path) -> Marks {
    let path = path_beside(main);
    let bytes = match std::fs::File::open(&path) {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Marks::Absent,
        Err(e) => return Marks::Unreadable(e.to_string()),
        Ok(file) => {
            let mut bytes = Vec::new();
            if let Err(e) = file.take(MAX_BYTES + 1).read_to_end(&mut bytes) {
                return Marks::Unreadable(e.to_string());
            }
            bytes
        }
    };
    let parsed = (|| -> Result<MarksFile> {
        ensure!(bytes.len() as u64 <= MAX_BYTES, "too large");
        let file: MarksFile = serde_json::from_slice(&bytes)?;
        ensure!(
            file.format == FORMAT,
            "format {} (this build reads {FORMAT})",
            file.format
        );
        ensure!(file.ids.len() <= MAX_IDS, "too many ids");
        Ok(file)
    })();
    match parsed {
        Ok(file) => Marks::Read {
            ids: file.ids,
            extra: file.extra,
        },
        Err(e) => Marks::Unreadable(e.to_string()),
    }
}

/// Write `ids` beside `main` and return the marks as now on disk. A file
/// that could not be read is kept as it was and nothing is written; fields
/// this build does not know are written back as they were; an empty set
/// removes the file when nothing else is in it.
pub(crate) fn write(main: &Path, current: &Marks, ids: &BTreeSet<String>) -> Result<Marks> {
    let extra = match current {
        Marks::Unreadable(_) => return Ok(current.clone()),
        Marks::Read { ids: old, .. } if old == ids => return Ok(current.clone()),
        Marks::Absent if ids.is_empty() => return Ok(Marks::Absent),
        Marks::Read { extra, .. } => extra.clone(),
        Marks::Absent => Extra::new(),
    };
    let path = path_beside(main);
    if ids.is_empty() && extra.is_empty() {
        match std::fs::remove_file(&path) {
            Err(e) if e.kind() != std::io::ErrorKind::NotFound => return Err(e.into()),
            _ => return Ok(Marks::Absent),
        }
    }
    ensure!(ids.len() <= MAX_IDS, "Too many one-file marks");
    let bytes = serde_json::to_vec_pretty(&MarksFile {
        format: FORMAT,
        ids: ids.clone(),
        extra: extra.clone(),
    })?;
    let parent = path.parent().context("The marks file needs a folder")?;
    std::fs::create_dir_all(parent)?;
    let mut nonce = [0u8; 8];
    getrandom::fill(&mut nonce).map_err(|e| anyhow::anyhow!("Marks file name: {e}"))?;
    let temporary = path.with_extension(format!(
        "pending-{}",
        nonce.iter().map(|b| format!("{b:02x}")).collect::<String>()
    ));
    let result = (|| -> Result<()> {
        let mut file = std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&temporary)?;
        file.write_all(&bytes)?;
        file.sync_all()?;
        drop(file);
        std::fs::rename(&temporary, &path)?;
        Ok(())
    })();
    if result.is_err() {
        let _ = std::fs::remove_file(&temporary);
    }
    result?;
    Ok(Marks::Read {
        ids: ids.clone(),
        extra,
    })
}

/// Set the one-file choice on the presets the marks name (an AVIF HDR image
/// preset only; any other kind ignores its mark).
pub(crate) fn apply_to_presets(library: &mut crate::export_presets::Library, marks: &Marks) {
    for preset in &mut library.presets {
        if let crate::export_presets::PresetOutput::Image(image) = &mut preset.output {
            let s = &mut image.settings;
            s.gain_map =
                marks.contains(&preset.id) && s.format == strehl_edit::ExportFormat::Avif && s.hdr;
        }
    }
}

/// The ids of the presets set to write one file for SDR and HDR.
pub(crate) fn preset_ids(library: &crate::export_presets::Library) -> BTreeSet<String> {
    library
        .presets
        .iter()
        .filter(|p| {
            matches!(&p.output, crate::export_presets::PresetOutput::Image(i) if i.settings.gain_map)
        })
        .map(|p| p.id.clone())
        .collect()
}

/// The history's words for an export from a preset that asks for one file,
/// written as HDR because the choice is switched off (the column is narrow).
pub(crate) const OFF_ROW: &str = "AVIF HDR · one file off";

/// The sentence a batch's result adds when presets that ask for one file for
/// SDR and HDR ran with the choice switched off (empty when none did).
pub(crate) fn off_note(names: &[String]) -> String {
    match names {
        [] => String::new(),
        [one] => format!(
            ". The {one} preset asks for both in one file, which is switched off in this build; its HDR file was written"
        ),
        [first @ .., last] => format!(
            ". The {} and {last} presets ask for both in one file, which is switched off in this build; their HDR files were written",
            first.join(", ")
        ),
    }
}

/// Whether `path` is an AVIF with a gain map: its `ftyp` box names the
/// `tmap` brand. Reads at most the first 64 bytes; any failure is `false`.
pub(crate) fn is_gain_map_file(path: &Path) -> bool {
    let mut head = [0u8; 64];
    let Ok(mut file) = std::fs::File::open(path) else {
        return false;
    };
    let Ok(n) = file.read(&mut head) else {
        return false;
    };
    let head = &head[..n];
    if head.len() < 16 || &head[4..8] != b"ftyp" {
        return false;
    }
    let size = (u32::from_be_bytes([head[0], head[1], head[2], head[3]]) as usize).min(head.len());
    size >= 16
        && head[16..size]
            .as_chunks::<4>()
            .0
            .iter()
            .any(|brand| brand == b"tmap")
}

#[cfg(test)]
#[path = "gain-map-marks-tests.rs"]
mod tests;

//! A photograph's settings file that is there and cannot be read (lane
//! qf-settings-stop, rule 56): an error with its reason, never "none". The
//! photograph can be looked at; nothing is changed, saved or exported, and
//! nothing goes over the file, until it reads or the person puts it aside.
use super::*;

const LIMIT: usize = 2 * 1024 * 1024;

/// What is beside a photograph.
pub(crate) enum SavedSettings {
    Absent,
    /// The settings, and the SHA-256 of the file's bytes.
    Read(Box<DevelopmentRecipe>, String),
    /// There, and not readable: why, in words that end a sentence.
    Unread(String),
}

/// A settings file this session could not read, or that changed under it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct UnreadSettings {
    pub why: String,
    /// The file's own name.
    file: String,
    /// It could not be read when the photograph opened, so what is shown are
    /// not its settings. Otherwise it was read, and only a save found it so.
    pub at_opening: bool,
    /// It reads, and it is not the file this session read or wrote.
    pub changed: bool,
}

/// The files that stop a save, by path, shared with the save worker and kept
/// across photographs.
pub(crate) type UnreadFiles = Arc<std::sync::Mutex<BTreeMap<PathBuf, UnreadSettings>>>;

pub(crate) const READ_AGAIN: &str = "Read again";
pub(crate) const SAVE_AGAIN: &str = "Save again";
pub(crate) const PUT_ASIDE: &str = "Put aside";

/// What the Export page, its button and Start say while the open photograph's settings
/// file could not be read.
pub(crate) const UNREAD_BLOCKER: &str = "This photograph's settings file could not be read, so nothing is exported or stacked with it. \
     Develop says why and what to do.";

const CHANGED: &str = "this photograph's settings file changed on disk after Strehl read it";

/// In every refusal's words while a file cannot be read.
pub(crate) const REFUSED: &str = "this photograph's settings file could not be read";

impl UnreadSettings {
    pub(super) fn new(path: &Path, why: String, at_opening: bool) -> Self {
        Self {
            why,
            file: file_name(path),
            at_opening,
            changed: false,
        }
    }

    fn changed(path: &Path) -> Self {
        Self {
            changed: true,
            ..Self::new(path, CHANGED.into(), false)
        }
    }

    /// The notice in Develop, and the two actions under it.
    pub(crate) fn notice(&self) -> (String, [&'static str; 2]) {
        let Self { why, file, .. } = self;
        if self.changed {
            (
                format!(
                    "Your changes are not saved: {file} changed on disk after Strehl read it, by \
                     another program or another Strehl window. Nothing goes over it. {READ_AGAIN} \
                     shows the file as it is now, and Undo then brings your changes back. \
                     {PUT_ASIDE} renames it in its folder and saves your changes in a new one; \
                     nothing is deleted."
                ),
                [READ_AGAIN, PUT_ASIDE],
            )
        } else if self.at_opening {
            (
                format!(
                    "This photograph's settings file could not be read: {why}. The photograph is shown \
                     with first settings, to look at only. Nothing is changed, saved or exported, and {file} \
                     stays as it is. {PUT_ASIDE} renames that file in its folder and starts from \
                     first settings; nothing is deleted."
                ),
                [READ_AGAIN, PUT_ASIDE],
            )
        } else {
            (
                format!(
                    "Your changes are not saved: the settings file on disk cannot be read now: \
                     {why}. Nothing goes over it. {PUT_ASIDE} renames {file} in its folder and \
                     saves your changes in a new one; nothing is deleted."
                ),
                [SAVE_AGAIN, PUT_ASIDE],
            )
        }
    }

    /// Why something was refused, for whoever asked.
    fn refusal(&self) -> String {
        let Self { why, file, .. } = self;
        let first = if self.at_opening || self.changed {
            READ_AGAIN
        } else {
            SAVE_AGAIN
        };
        let what = if self.changed {
            why.clone()
        } else {
            format!("{REFUSED}: {why}")
        };
        format!("{what}. {file} is kept as it is. In Develop, choose {first} or {PUT_ASIDE}.")
    }
}

/// What a refused save says.
impl std::fmt::Display for UnreadSettings {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "not saved, {}", self.refusal())
    }
}

impl std::error::Error for UnreadSettings {}

/// Settings number 2, with the setting off.
pub(super) const LAYERS_WITHOUT_HISTORY: &str = "it has layers (settings number 2), which this \
     Strehl shows only with its edit history switched on (STREHL_EDIT_HISTORY=on)";

fn file_name(path: &Path) -> String {
    path.file_name()
        .unwrap_or_default()
        .to_string_lossy()
        .into_owned()
}

/// The settings beside `photo`. "None" is believed only while the photograph
/// itself is there, looked at again after: a folder, a drive or a share that
/// was away for a moment has not lost its settings.
pub(crate) fn settings_beside(photo: &Path) -> SavedSettings {
    let file = recipe_path(photo);
    for _ in 0..2 {
        match read_settings(&file) {
            SavedSettings::Absent if photo.is_file() => {}
            SavedSettings::Absent => {
                return SavedSettings::Unread(
                    "the photograph's folder could not be reached when it was looked for".into(),
                );
            }
            found => return found,
        }
    }
    SavedSettings::Absent
}

/// The settings file `path`, read as this build reads it.
fn read_settings(path: &Path) -> SavedSettings {
    read_file(path).map_or_else(|other| other, |bytes| parse(&bytes))
}

fn read_file(path: &Path) -> Result<Vec<u8>, SavedSettings> {
    read_bounded(path, LIMIT).map_err(|error| {
        let Some(io) = error.downcast_ref::<std::io::Error>() else {
            return SavedSettings::Unread("it is larger than the 2 MiB that Strehl reads".into());
        };
        use std::io::ErrorKind::{NotADirectory, NotFound};
        match (io.kind(), io.raw_os_error()) {
            (NotFound | NotADirectory, _) => SavedSettings::Absent,
            // ERROR_SHARING_VIOLATION and ERROR_LOCK_VIOLATION.
            (_, Some(32 | 33)) if cfg!(windows) => {
                SavedSettings::Unread("another program has it open".into())
            }
            _ => SavedSettings::Unread(format!("it could not be opened ({io})")),
        }
    })
}

fn parse(bytes: &[u8]) -> SavedSettings {
    let error = match serde_json::from_slice::<DevelopmentRecipe>(bytes) {
        Ok(recipe) => match recipe.validate() {
            Ok(()) => return SavedSettings::Read(Box::new(recipe), sha256_hex(bytes)),
            Err(error) => format!("{error:#}"),
        },
        Err(error) => error.to_string(),
    };
    if bytes.iter().all(u8::is_ascii_whitespace) {
        return SavedSettings::Unread("it is empty".into());
    }
    if bytes.iter().all(|byte| *byte == 0) {
        return SavedSettings::Unread("it holds nothing but zeros".into());
    }
    // Whole JSON is not a broken file: it holds what this build does not know.
    let reads = match super::history::switched_on() {
        true => strehl_edit::SETTINGS_WITH_LAYERS,
        false => DevelopmentRecipe::default().version,
    };
    SavedSettings::Unread(match serde_json::from_slice::<serde_json::Value>(bytes) {
        Ok(value) => match value.get("version").and_then(serde_json::Value::as_u64) {
            Some(number) if number > u64::from(reads) => format!(
                "a newer Strehl wrote it (settings number {number}; this one reads number {reads})"
            ),
            _ => format!("it holds something this Strehl does not know ({error})"),
        },
        Err(_) => format!("it is damaged ({error})"),
    })
}

/// The settings file at `path` is known if a step of the photograph's history wrote it.
pub(super) fn know_ours(path: &Path, basis: &mut SpotsBasis, ours: &dyn Fn(&str) -> bool) {
    if let Ok(bytes) = read_file(path) {
        let hash = sha256_hex(&bytes);
        if !matches!(basis, SpotsBasis::Read(known) if *known == hash) && ours(&hash) {
            *basis = SpotsBasis::Read(hash);
        }
    }
}

/// Whether a save of `want` may go over `path` now: the file is the one this
/// session read or wrote (`basis`), holds what is written, or is not there.
pub(super) fn may_go_over(
    path: &Path,
    basis: &SpotsBasis,
    want: &[u8],
) -> Result<(), UnreadSettings> {
    let found = match read_file(path) {
        Ok(bytes) => {
            let known = matches!(basis, SpotsBasis::Read(hash) if *hash == sha256_hex(&bytes));
            if known || bytes == want {
                return Ok(());
            }
            parse(&bytes)
        }
        Err(other) => other,
    };
    match found {
        SavedSettings::Absent => Ok(()),
        SavedSettings::Unread(why) => Err(UnreadSettings::new(path, why, false)),
        SavedSettings::Read(..) => Err(UnreadSettings::changed(path)),
    }
}

/// Before a save: refuse where the file could not be read at the opening.
pub(super) fn refuse_unopened(files: &UnreadFiles, path: &Path) -> anyhow::Result<()> {
    let files = files
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner);
    match files.get(path) {
        Some(unread) if unread.at_opening => Err(unread.clone().into()),
        _ => Ok(()),
    }
}

/// After a save: keep its refusal in `files`, or let an older one go.
pub(super) fn note_save(files: &UnreadFiles, path: &Path, result: &anyhow::Result<()>) {
    let mut files = files
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner);
    match result.as_ref().err().and_then(|e| e.downcast_ref()) {
        Some(refused) => files.insert(path.into(), UnreadSettings::clone(refused)),
        None => files.remove(path),
    };
}

/// `file`'s name once it is put aside with `suffix`.
fn aside_name(file: &Path, suffix: &str) -> PathBuf {
    let name = file_name(file);
    let stem = name.trim_end_matches(".json");
    file.with_file_name(format!("{stem}.put-aside-{suffix}.json"))
}

/// The first suffix of now that is free for each of `files`.
fn free_suffix(files: &[PathBuf]) -> String {
    let stamp = chrono::Local::now().format("%Y-%m-%d-%H%M%S");
    (1..)
        .map(|n| match n {
            1 => stamp.to_string(),
            n => format!("{stamp}-{n}"),
        })
        .find(|suffix| files.iter().all(|file| !aside_name(file, suffix).exists()))
        .unwrap_or_default()
}

/// Settings file `path` is about to be written anew. A side file that Put
/// aside could not move would then be used with it, though it belongs to the
/// settings put aside: it goes aside first, or nothing is saved.
pub(super) fn put_left_behind_aside<'a>(
    path: &Path,
    sides: impl IntoIterator<Item = (PathBuf, &'a mut SpotsBasis)>,
) -> anyhow::Result<()> {
    if path.exists() {
        return Ok(());
    }
    let mut left = sides
        .into_iter()
        .filter(|(file, basis)| {
            matches!(basis, SpotsBasis::Held | SpotsBasis::Unknown) && file.exists()
        })
        .peekable();
    if left.peek().is_none() {
        return Ok(());
    }
    let start = file_name(&aside_name(path, ""));
    let start = start.trim_end_matches(".json");
    let was_put_aside = path
        .parent()
        .and_then(|folder| std::fs::read_dir(folder).ok())
        .is_some_and(|mut entries| {
            entries.any(|entry| {
                entry.is_ok_and(|entry| entry.file_name().to_string_lossy().starts_with(start))
            })
        });
    if !was_put_aside {
        return Ok(());
    }
    for (file, basis) in left {
        let suffix = free_suffix(std::slice::from_ref(&file));
        crate::workspace_history::photographs::move_new(&file, &aside_name(&file, &suffix))
            .map_err(|error| {
                anyhow::anyhow!(
                    "not saved, {} belongs to the settings that were put aside and cannot be moved \
                     yet ({error}); with new settings beside it, it would be used again",
                    file_name(&file)
                )
            })?;
        *basis = SpotsBasis::Absent;
    }
    Ok(())
}

impl EditorState {
    /// Refuse, with the reason, while the settings shown are not the
    /// photograph's own: `what` ("not exported") heads the words.
    pub(crate) fn refuse_unread_settings(&self, what: &str) -> anyhow::Result<()> {
        match &self.settings_unread {
            Some(unread) if unread.at_opening => anyhow::bail!("{what}, {}", unread.refusal()),
            _ => Ok(()),
        }
    }

    /// The settings shown are not the photograph's: its file could not be read.
    pub(crate) fn shown_without_settings(&self) -> bool {
        self.settings_unread
            .as_ref()
            .is_some_and(|unread| unread.at_opening)
    }

    /// The opening's finding for the photograph's settings file. Edits kept
    /// from a refused save do not go over a file that is another by now.
    pub(super) fn opened_settings(&mut self, found: &SpotsLoad) {
        if let Some(path) = &self.path {
            let file = recipe_path(path);
            let kept = !self.file_first
                && self.recoveries.contains_key(path)
                && !self.recovered_from_disk.contains(path);
            let mut stop = found
                .edits_unread
                .as_ref()
                .map(|why| UnreadSettings::new(&file, why.clone(), true));
            if stop.is_none() {
                let mut bases = self
                    .spot_bases
                    .lock()
                    .unwrap_or_else(std::sync::PoisonError::into_inner);
                let known = bases.get(&file).cloned().unwrap_or_default();
                if kept
                    && matches!(found.edits_basis, SpotsBasis::Read(_))
                    && known != SpotsBasis::Unknown
                    && known != found.edits_basis
                {
                    stop = Some(UnreadSettings::changed(&file));
                } else {
                    bases.insert(file.clone(), found.edits_basis.clone());
                }
            }
            let mut files = self
                .unread_files
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner);
            match stop {
                Some(stop) => files.insert(file, stop),
                None => files.remove(&file),
            };
        }
        self.note_unread_settings();
    }

    /// After Read again on a file that changed: the file is shown, and the
    /// changes that were not saved are one Undo away.
    pub(super) fn give_way_to_the_file(&mut self) {
        if !std::mem::take(&mut self.file_first) || self.shown_without_settings() {
            return;
        }
        let Some(path) = self.path.clone() else {
            return;
        };
        if !self.recovered_from_disk.contains(&path)
            && let Some(mine) = self.recoveries.get(&path).cloned()
        {
            self.undo.push(mine);
            self.history_revision = self.history_revision.wrapping_add(1);
            self.history_commits = self.history_commits.wrapping_add(1);
            self.forget_recovery(&path);
            self.clear_save_error();
        }
    }

    /// A side file that stayed at Put aside went aside with a save: its tool
    /// is free again.
    pub(super) fn free_side_files(&mut self) {
        let Some(edits) = self.path.as_ref().map(|path| recipe_path(path)) else {
            return;
        };
        let bases = self
            .spot_bases
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        for (file, held, said) in [
            (
                strehl_edit::ground_spots_path(&edits),
                &mut self.spots_held,
                [ORPHAN_SPOTS_WARNING, UNREAD_SPOTS_WARNING],
            ),
            (
                strehl_edit::relief_path(&edits),
                &mut self.relief_held,
                [ORPHAN_RELIEF_WARNING, UNREAD_RELIEF_WARNING],
            ),
            (
                strehl_edit::plate_path(&edits),
                &mut self.plate_held,
                [plate::ORPHAN_PLATE_WARNING, plate::UNREAD_PLATE_WARNING],
            ),
            (
                strehl_edit::key_areas_path(&edits),
                &mut self.key_areas_held,
                [
                    key_areas::ORPHAN_AREAS_WARNING,
                    key_areas::UNREAD_AREAS_WARNING,
                ],
            ),
        ] {
            if held.is_some() && bases.get(&file) == Some(&SpotsBasis::Absent) {
                *held = None;
                self.warnings.retain(|line| !said.contains(&line.as_str()));
            }
        }
        if self.spots_held.is_none() {
            self.held_count = None;
        }
    }

    /// What `unread_files` holds of the open photograph's settings file.
    pub(super) fn note_unread_settings(&mut self) {
        self.settings_unread = self.path.as_ref().and_then(|path| {
            self.unread_files
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner)
                .get(&recipe_path(path))
                .cloned()
        });
    }

    /// The notice's first action: open the photograph again from its files, or
    /// where only a save was refused, save again.
    pub(crate) fn retry_unread_settings(&mut self) {
        let changed = self.settings_unread.as_ref().is_some_and(|u| u.changed);
        if changed || self.shown_without_settings() {
            self.reopen();
            // The changes stay kept for recovery until the file was read.
            self.file_first = changed;
        } else {
            self.save_failed = false;
            self.changed = Some(Instant::now());
        }
    }

    /// Leave the photograph, as opening another does, and open it again.
    fn reopen(&mut self) {
        let Some(path) = self.path.clone() else {
            return;
        };
        self.reset_document();
        let error = self.error.take();
        self.open(path);
        self.error = error;
    }

    /// The notice's second action: rename the settings file, and the files
    /// that belong to it, in their folder. Nothing is deleted or replaced. The
    /// photograph opens again without them; changes that a save refused are
    /// saved in a new file. Returns what was done, in words.
    pub(crate) fn put_settings_aside(&mut self) -> anyhow::Result<String> {
        let (Some(unread), Some(path)) = (self.settings_unread.clone(), self.path.clone()) else {
            anyhow::bail!("This photograph's settings file was read");
        };
        anyhow::ensure!(
            self.saving.is_none() && self.exporting.is_none(),
            "Wait for the current save or export to finish"
        );
        let edits = recipe_path(&path);
        let now = if unread.at_opening {
            match settings_beside(&path) {
                SavedSettings::Unread(_) => None,
                SavedSettings::Read(..) => Some("can be read now"),
                SavedSettings::Absent => Some("is not there now"),
            }
        } else {
            let basis = self
                .spot_bases
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner)
                .get(&edits)
                .cloned()
                .unwrap_or_default();
            may_go_over(&edits, &basis, &[])
                .is_ok()
                .then_some("is as Strehl last read it, or not there")
        };
        if let Some(now) = now {
            // The reason has gone, so there is nothing to put aside.
            self.retry_unread_settings();
            return Ok(format!("{} {now}, so nothing was put aside", unread.file));
        }
        let files = [
            edits.clone(),
            strehl_edit::ground_spots_path(&edits),
            strehl_edit::relief_path(&edits),
            strehl_edit::plate_path(&edits),
            strehl_edit::key_areas_path(&edits),
        ];
        let suffix = free_suffix(&files);
        let (mut moved, mut stayed) = (Vec::new(), Vec::new());
        for file in files.iter().filter(|file| file.exists()) {
            // The settings file first: while it cannot be moved, nothing is.
            let to = aside_name(file, &suffix);
            match crate::workspace_history::photographs::move_new(file, &to) {
                Ok(()) => moved.push(format!("{} as {}", file_name(file), file_name(&to))),
                Err(error) if file == &edits => {
                    anyhow::bail!("{} was not put aside: {error}", unread.file)
                }
                Err(_) => stayed.push(file_name(file)),
            }
        }
        self.unread_files
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .remove(&edits);
        let mut bases = self
            .spot_bases
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        for file in &files {
            bases.remove(file);
        }
        drop(bases);
        if unread.at_opening {
            self.reopen();
        } else {
            self.settings_unread = None;
            self.retry_unread_settings();
        }
        let mut said = moved.remove(0).replacen(" as ", " was put aside as ", 1);
        if !moved.is_empty() {
            said += &format!("; with it {}", moved.join(", "));
        }
        if !stayed.is_empty() {
            said += &format!(
                "; {} could not be moved and stayed: it is not used, and goes aside at the next save",
                stayed.join(", ")
            );
        }
        Ok(said)
    }
}

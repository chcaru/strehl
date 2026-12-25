//! A photograph's settings file that is there and cannot be read (lane
//! qf-settings-stop, rule 56): an error with its reason, never "none". The
//! photograph can be looked at; nothing is changed, saved or exported, and
//! nothing goes over the file, until it reads or the person puts it aside.
use super::*;

const LIMIT: usize = 2 * 1024 * 1024;

/// What is beside a photograph.
pub(crate) enum SavedSettings {
    Absent,
    Read(Box<DevelopmentRecipe>),
    /// There, and not readable: why, in words that end a sentence.
    Unread(String),
}

/// A settings file this session could not read.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct UnreadSettings {
    pub why: String,
    /// The file's own name.
    file: String,
    /// It could not be read when the photograph opened, so what is shown are
    /// not its settings. Otherwise it was read, and only a save found it so.
    pub at_opening: bool,
}

/// The files that could not be read, by path, shared with the save worker and
/// kept across photographs.
pub(crate) type UnreadFiles = Arc<std::sync::Mutex<BTreeMap<PathBuf, UnreadSettings>>>;

pub(crate) const READ_AGAIN: &str = "Read again";
pub(crate) const SAVE_AGAIN: &str = "Save again";
pub(crate) const PUT_ASIDE: &str = "Put aside";

/// What the Export page, its button and Start say while the open photograph's settings
/// file could not be read.
pub(crate) const UNREAD_BLOCKER: &str = "This photograph's settings file could not be read, so nothing is exported or stacked with it. \
     Develop says why and what to do.";

/// In every refusal's words.
pub(crate) const REFUSED: &str = "this photograph's settings file could not be read";

impl UnreadSettings {
    pub(super) fn new(path: &Path, why: String, at_opening: bool) -> Self {
        Self {
            why,
            file: file_name(path),
            at_opening,
        }
    }

    /// The notice in Develop, and the two actions under it.
    pub(crate) fn notice(&self) -> (String, [&'static str; 2]) {
        let Self { why, file, .. } = self;
        if self.at_opening {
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
        let first = if self.at_opening {
            READ_AGAIN
        } else {
            SAVE_AGAIN
        };
        format!(
            "{REFUSED}: {why}. {file} is kept as it is. In \
             Develop, choose {first} or {PUT_ASIDE}."
        )
    }
}

fn file_name(path: &Path) -> String {
    path.file_name()
        .unwrap_or_default()
        .to_string_lossy()
        .into_owned()
}

/// The settings file `path`, read as this build reads it.
pub(crate) fn read_settings(path: &Path) -> SavedSettings {
    let bytes = match read_bounded(path, LIMIT) {
        Ok(bytes) => bytes,
        Err(error) => {
            let Some(io) = error.downcast_ref::<std::io::Error>() else {
                return SavedSettings::Unread(
                    "it is larger than the 2 MiB that Strehl reads".into(),
                );
            };
            use std::io::ErrorKind::{NotADirectory, NotFound};
            return match (io.kind(), io.raw_os_error()) {
                (NotFound | NotADirectory, _) => SavedSettings::Absent,
                // ERROR_SHARING_VIOLATION and ERROR_LOCK_VIOLATION.
                (_, Some(32 | 33)) if cfg!(windows) => {
                    SavedSettings::Unread("another program has it open".into())
                }
                _ => SavedSettings::Unread(format!("it could not be opened ({io})")),
            };
        }
    };
    let error = match serde_json::from_slice::<DevelopmentRecipe>(&bytes) {
        Ok(recipe) => match recipe.validate() {
            Ok(()) => return SavedSettings::Read(Box::new(recipe)),
            Err(error) => format!("{error:#}"),
        },
        Err(error) => error.to_string(),
    };
    // Whole JSON is not a broken file: it holds what this build does not know.
    let reads = DevelopmentRecipe::default().version;
    SavedSettings::Unread(match serde_json::from_slice::<serde_json::Value>(&bytes) {
        Ok(value) => match value.get("version").and_then(serde_json::Value::as_u64) {
            Some(number) if number > u64::from(reads) => format!(
                "a newer Strehl wrote it (settings number {number}; this one reads number {reads})"
            ),
            _ => format!("it holds something this Strehl does not know ({error})"),
        },
        Err(_) => format!("it is damaged ({error})"),
    })
}

/// Before a save goes over `path`: refuse where the file could not be read at
/// the opening, or cannot be read now. A refusal is kept in `files`.
pub(super) fn check_before_save(files: &UnreadFiles, path: &Path) -> anyhow::Result<()> {
    let lock = || {
        files
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
    };
    let mut unread = lock().get(path).filter(|unread| unread.at_opening).cloned();
    if unread.is_none() {
        // Read with the map free: the window looks into it.
        if let SavedSettings::Unread(why) = read_settings(path) {
            unread = Some(UnreadSettings::new(path, why, false));
        }
        match &unread {
            Some(unread) => lock().insert(path.into(), unread.clone()),
            None => lock().remove(path),
        };
    }
    match unread {
        Some(unread) => anyhow::bail!("not saved, {}", unread.refusal()),
        None => Ok(()),
    }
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

    /// The opening's finding for the photograph's settings file.
    pub(super) fn opened_settings(&mut self, unread: Option<String>) {
        if let Some(path) = &self.path {
            let file = recipe_path(path);
            let mut files = self
                .unread_files
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner);
            match unread {
                Some(why) => {
                    let unread = UnreadSettings::new(&file, why, true);
                    files.insert(file, unread);
                }
                None => {
                    files.remove(&file);
                }
            }
        }
        self.note_unread_settings();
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
        if !self.shown_without_settings() {
            self.save_failed = false;
            self.changed = Some(Instant::now());
        } else {
            self.reopen();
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
        let now = match read_settings(&edits) {
            SavedSettings::Unread(_) => None,
            SavedSettings::Read(_) => Some("can be read now"),
            SavedSettings::Absent => Some("is no longer there"),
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
        let stamp = chrono::Local::now().format("%Y-%m-%d-%H%M%S");
        let aside = |file: &Path, n: u32| {
            let name = file_name(file);
            let stem = name.trim_end_matches(".json");
            let again = if n > 1 {
                format!("-{n}")
            } else {
                String::new()
            };
            file.with_file_name(format!("{stem}.put-aside-{stamp}{again}.json"))
        };
        let n = (1..)
            .find(|n| files.iter().all(|file| !aside(file, *n).exists()))
            .unwrap_or(1);
        let mut stayed = Vec::new();
        for file in files.iter().filter(|file| file.exists()) {
            // The settings file first: while it cannot be moved, nothing is.
            match crate::workspace_history::photographs::move_new(file, &aside(file, n)) {
                Ok(()) => {}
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
        let mut said = format!(
            "{} was put aside as {}",
            unread.file,
            file_name(&aside(&edits, n))
        );
        if !stayed.is_empty() {
            said += &format!("; {} could not be moved and stayed", stayed.join(", "));
        }
        Ok(said)
    }
}

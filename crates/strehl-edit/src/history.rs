//! A photograph's history: one file beside it, a line for each thing done.
//!
//! Lines are only ever added. The settings are worked out from them: the ones
//! that the history began with, and every step that is on, in order. An undo is
//! a line that names lines, and a line is on when no undo that is on names it.
//! So each author has an undo of their own, an undo is itself undone, and a step
//! in the middle goes as if it had never been.
//!
//! A person's undo takes a person's steps and leaves the agents'. An agent's
//! never takes back what a person did, never moves what is held, and never lifts
//! a limit. The person may take back anything.
//!
//! Nothing here changes a pixel. The settings file is its writers' own, but for the
//! layers that it names and their number: a step that lays one or takes one off puts
//! them there itself, for a build that does not read this file goes by them.
use crate::DevelopmentRecipe;
use anyhow::{Context, Result, bail, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::HashSet;
use std::fs::{File, OpenOptions, TryLockError};
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

#[path = "history-door.rs"]
mod door;
#[path = "history-layer.rs"]
mod layer;
#[path = "history-mend.rs"]
mod mend;
#[path = "history-merge.rs"]
mod merge;
#[path = "history-place.rs"]
mod place;
#[path = "history-read.rs"]
mod read;
#[path = "history-render.rs"]
mod render;
#[path = "history-report.rs"]
mod report;
#[path = "history-settings.rs"]
mod settings;
#[path = "history-spare.rs"]
mod spare;
#[cfg(test)]
#[path = "history-tests.rs"]
mod tests;

pub use door::{history_answer, history_refusal, history_serves, read_settings};
pub use layer::{LAYER, NewLayer, Reads};
pub use mend::ShutOut;
pub use merge::{MERGE, Master};
pub use place::{GRID, Mark, Place};
pub use read::Whose;
pub use render::history_for_a_new_render;
pub use settings::{Change, same_settings, settings_from, whole_settings};
pub use spare::{history_is_gone, history_spare_path};

use layer::Named;
use merge::owed_by_passes;
use place::{Reach, marks, reach};
use read::{link, listed_words, sane, written};
use report::listed;
use settings::{LISTS, RELIEF_BARE, Settings, all_settings, names, needs, overlap};
use spare::Spare;

/// The format of the file. A line that only a later build understands names a
/// higher one in `needs`, so that this one says so instead of guessing: see
/// `needs` in `history-settings.rs` for a new setting.
pub const HISTORY_FORMAT: u32 = 5;
/// The format that a history begins with. A line that means more says so itself.
const FIRST_FORMAT: u32 = 1;
/// The format in which a new master is a step, a range runs over lines that are no steps, and a step or an
/// undo speaks of the settings file. An older build would take that file for
/// another state of the photograph; so such a line needs this one.
const SPOKEN: u32 = 2;
const MAX_BYTES: u64 = 512 * 1024 * 1024;
const MAX_LINE: usize = 16 * 1024 * 1024;
/// Names that would read as another hand, or as all of one kind.
const TAKEN: [&str; 6] = ["agent", "person", "the person", "you", "program", "strehl"];
/// A step of Develop's own settings. Every other kind is somebody else's to run.
const SETTINGS: &str = "settings";
/// How Strehl signs a change that a build without a history made.
const ANOTHER_BUILD: &str = "a build without a history";
/// How it signs what it set by itself when a photograph was opened.
const OPENING: &str = "opening the photograph";

/// The history beside a settings file: `X.strehl-edits.json` has
/// `X.strehl-history.jsonl`; any other file has its extension replaced by
/// `history`, so a folder scanned for `*.json` never meets it.
pub fn history_path(edits: &Path) -> PathBuf {
    match stem(edits) {
        Some(stem) => edits.with_file_name(format!("{stem}.strehl-history.jsonl")),
        None => edits.with_extension("history"),
    }
}

/// The folder that keeps the files its steps name.
pub fn history_files_path(edits: &Path) -> PathBuf {
    match stem(edits) {
        Some(stem) => edits.with_file_name(format!("{stem}.strehl-history")),
        None => edits.with_extension("history-files"),
    }
}

fn stem(edits: &Path) -> Option<String> {
    let name = edits.file_name()?.to_string_lossy().into_owned();
    Some(name.strip_suffix(".strehl-edits.json")?.to_owned())
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Hand {
    Person,
    Agent,
    /// Strehl itself: a change found on disk, or a step set aside.
    Program,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Author {
    pub kind: Hand,
    pub name: String,
}

impl Author {
    pub fn person(name: &str) -> Self {
        Self {
            kind: Hand::Person,
            name: name.into(),
        }
    }

    /// An agent under a name of its own; without one the history gives it a
    /// number, `agent 1`.
    pub fn agent(name: &str) -> Self {
        Self {
            kind: Hand::Agent,
            name: name.into(),
        }
    }

    fn strehl(name: &str) -> Self {
        Self {
            kind: Hand::Program,
            name: name.into(),
        }
    }

    pub fn is_agent(&self) -> bool {
        self.kind == Hand::Agent
    }

    /// Set at the opening, by nobody's hand: no bare undo reaches it, and it is
    /// within every limit, as the settings are that a history begins with.
    fn is_opening(&self) -> bool {
        self.kind == Hand::Program && self.name == OPENING
    }

    /// Whose undo reaches this. One person's undo reaches every person's steps,
    /// and what a Strehl without a history did in their name.
    fn owns(&self, other: &Self) -> bool {
        if self.is_agent() {
            self == other
        } else {
            !other.is_agent()
        }
    }

    fn words(&self) -> String {
        match self.kind {
            Hand::Person => "the person".into(),
            Hand::Agent => self.name.clone(),
            Hand::Program => format!("Strehl ({})", self.name),
        }
    }
}

/// A file that a step names, kept as a copy under its own fingerprint.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Frozen {
    pub name: String,
    pub sha256: String,
    pub bytes: u64,
}

fn none<T: Default + PartialEq>(value: &T) -> bool {
    *value == T::default()
}

/// One line. `act` says what it is; the rest is there where that needs it.
///
/// `begin`, `step`, `undo`, `keep`, `hold`, `limit`, `try` and `branch` are what
/// hands do. `saved` says that the settings file now holds what stands, and
/// `photograph` that the history goes on with another file of the same
/// photograph. `cut` stands where a line was taken out for good: it has that
/// line's number, its `prev`, and its check in `stood`, and nothing else of it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Line {
    pub n: u64,
    /// Seconds since 1970.
    pub at: u64,
    pub by: Author,
    #[serde(rename = "do")]
    pub act: String,
    /// The lowest format of a build that may work with this file, when it is
    /// not 1.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub needs: Option<u32>,
    /// `begin`: the settings that every step is laid over.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub settings: Option<Value>,
    #[serde(default, skip_serializing_if = "none")]
    pub name: String,
    #[serde(default, skip_serializing_if = "none")]
    pub why: String,
    /// A step or a try: `settings`, or `engine switch`, `rule`, `layer`,
    /// `retouch` and what else a call makes.
    #[serde(default, skip_serializing_if = "none")]
    pub kind: String,
    #[serde(default, skip_serializing_if = "none")]
    pub changes: Vec<Change>,
    /// What a step of another kind is, in its own caller's words.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub what: Option<Value>,
    #[serde(default, skip_serializing_if = "none")]
    pub files: Vec<Frozen>,
    #[serde(default, skip_serializing_if = "none")]
    pub marks: Vec<String>,
    /// `undo`: the lines it takes back. `hold`: the steps it holds.
    #[serde(default, skip_serializing_if = "none")]
    pub of: Vec<u64>,
    /// `keep`, `saved`: the steps that were on, as ranges, both ends in; a range
    /// runs over lines that are no steps. A step that was found on disk: the
    /// steps that lay under it there. Any other step, and an undo: one line,
    /// `[[n, n]]`; the settings file held what stood after it when this was made.
    #[serde(default, skip_serializing_if = "none")]
    pub pins: Vec<[u64; 2]>,
    /// `keep`: a fingerprint of the settings those steps gave, of what differs
    /// from neutral in them.
    #[serde(default, skip_serializing_if = "none")]
    pub state: String,
    /// `hold`, `limit`: where. A step of another kind: how far it reaches.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub place: Option<Place>,
    /// `limit`: the last mark that is allowed.
    #[serde(default, skip_serializing_if = "none")]
    pub only: String,
    /// `branch`: the kept version it begins from.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub from: Option<u64>,
    /// The branch this line belongs to, by its number. 0 is the photograph.
    #[serde(default, skip_serializing_if = "none")]
    pub on: u64,
    /// Several steps that are one: the number of the first.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub group: Option<u64>,
    /// The last line that its author had seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub seen: Option<u64>,
    /// The try that a step came from.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub took: Option<u64>,
    /// A step that is off from the start: another hand was there first. The
    /// next line says so and may be taken back; without that line it stays off.
    #[serde(default, skip_serializing_if = "none")]
    pub aside: bool,
    /// `begin`, `photograph`, a step of the merge: which photograph this is the history of.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub whose: Option<Whose>,
    /// A try that was refused: what was said.
    #[serde(default, skip_serializing_if = "none")]
    pub refused: String,
    /// And the hold that it ran into.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub held: Option<u64>,
    /// `cut`: the check that the line had, so that the next one still follows.
    #[serde(default, skip_serializing_if = "none")]
    pub stood: String,
    /// The check of the line before.
    #[serde(default, skip_serializing_if = "none")]
    pub prev: String,
    /// The check of this line: of all its text up to here. Always the last.
    #[serde(default, skip_serializing_if = "none")]
    pub check: String,
}

const ACTS: [&str; 11] = [
    "begin",
    "step",
    "undo",
    "keep",
    "hold",
    "limit",
    "try",
    "branch",
    "saved",
    "photograph",
    "cut",
];

/// Kinds that a program acts upon. Each is written by its own call, with its own
/// check, and by no general one. Another spelling is another kind.
/// Signs the layers that the settings had when their history began.
const BEGUN_WITH: &str = "begun with";
/// Said where a history went along and a file that it keeps did not.
const NOT_ALL: &str = "Not all that it keeps came along: ";
/// Said where a history begins on settings whose layers cannot be had; and what it
/// begins with, also where an earlier build said it.
const LEFT_OUT: &str = "the settings had layers that were left out: ";
const LEFT_OUT_BEGINS: &str = "the settings had layers ";
const OWN_DOOR: [&str; 2] = [MERGE, LAYER];

impl Line {
    fn new(by: &Author, act: &str) -> Self {
        Self {
            n: 0,
            at: 0,
            by: by.clone(),
            act: act.into(),
            needs: None,
            settings: None,
            name: String::new(),
            why: String::new(),
            kind: String::new(),
            changes: Vec::new(),
            what: None,
            files: Vec::new(),
            marks: Vec::new(),
            of: Vec::new(),
            pins: Vec::new(),
            state: String::new(),
            place: None,
            only: String::new(),
            from: None,
            on: 0,
            group: None,
            seen: None,
            took: None,
            aside: false,
            whose: None,
            refused: String::new(),
            held: None,
            stood: String::new(),
            prev: String::new(),
            check: String::new(),
        }
    }

    fn is(&self, act: &str) -> bool {
        self.act == act
    }
}

/// What goes with a step: its name, its reason, and where its author stands.
#[derive(Debug, Clone, Default)]
pub struct Say {
    pub name: String,
    pub why: String,
    /// The branch it is made on; 0 is the photograph.
    pub on: u64,
    /// The last line its author has seen. Without it, all of them.
    pub seen: Option<u64>,
    /// That line's [`History::check`], which goes with the number always:
    /// numbers are used again when lines are gone from the end. A number alone is
    /// refused, and so is one under which another line stands.
    pub seen_check: String,
    /// The line after which the settings stood that the step was made from.
    /// Without it, the last one seen.
    pub from: Option<u64>,
    /// The same for that line.
    pub from_check: String,
    /// The steps that those settings were laid from, for a window that has not
    /// shown every line up to its own last one. It goes before `from`.
    pub shown: Option<Vec<u64>>,
    /// The first step of the group it belongs to.
    pub group: Option<u64>,
    /// The try it came from.
    pub took: Option<u64>,
}

/// A step or a try that Develop's settings do not hold: a merge, a rule, a
/// layer. The history keeps it and its switch; its own caller runs it.
#[derive(Debug, Clone, Default)]
pub struct Other {
    pub kind: String,
    pub what: Value,
    /// Words of [`Mark`]. None is *not declared*.
    pub marks: Vec<String>,
    /// How far it reaches; without it, everywhere.
    pub reaches: Option<Place>,
    pub files: Vec<Frozen>,
}

/// Which steps an undo is meant for.
#[derive(Debug, Clone, Default)]
pub struct Take {
    /// One line, by its number.
    pub number: Option<u64>,
    /// Every step of that name.
    pub name: Option<String>,
    /// `agent`, `person`, or an agent's own name.
    pub author: Option<String>,
    /// Only what came after this kept version, or after this number.
    pub since: Option<String>,
    pub why: String,
    pub on: u64,
    /// The last line its author has seen, and its check, as in [`Say`].
    pub seen: Option<u64>,
    pub seen_check: String,
}

/// A setting that a taken back step had set, and that a later one sets still.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct Still {
    pub at: String,
    pub value: Option<Value>,
    pub step: u64,
    pub by: String,
}

/// What came of a call.
#[derive(Debug, Clone, Default, PartialEq, Serialize)]
pub struct Done {
    /// The author as the history has it.
    pub author: String,
    /// The lines that were added. None: there was nothing to change.
    pub lines: Vec<u64>,
    /// What an undo took back.
    pub took: Vec<u64>,
    /// Steps that are on and have nothing left to act on.
    pub waits: Vec<u64>,
    /// What others did that this author had not seen: their steps that are on,
    /// their undos, holds and limits.
    pub unseen: Vec<u64>,
    /// What the undo did not change, since a later step sets it.
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub still: Vec<Still>,
    /// The new step is switched off, and why.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub aside: Option<String>,
    /// The settings are the same as before.
    pub same: bool,
}

/// Why something was not done, and the hold that stands in the way.
#[derive(Debug)]
pub struct Refusal {
    why: String,
    /// The hold's line, and its box in fractions of the file as it lies.
    pub hold: Option<(u64, Option<[f32; 4]>)>,
}

impl std::fmt::Display for Refusal {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.why)
    }
}

impl std::error::Error for Refusal {}

/// What is said to whoever gives a line's number without its check, or an
/// agent's step without either.
const GIVE_BOTH: &str = "Give the number of the last line you saw and its check, both: seen and \
     seen_check, and for the settings that a step was made from, from and from_check. A number \
     alone may be another line's by now. Every answer of strehl-history has the two, as last and \
     check; the call \u{201c}report\u{201d} gives them and writes nothing. Nothing was done";

/// The history is not the one that the caller saw: they have to look again.
#[derive(Debug)]
pub struct LookAgain(String);

/// Nothing is left to say: the picture beside a history is the one that it is for.
#[derive(Debug)]
pub struct IsItsPicture(pub(super) String);

impl std::fmt::Display for IsItsPicture {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "{} is the picture that this history is for already",
            self.0
        )
    }
}

impl std::error::Error for IsItsPicture {}

impl std::fmt::Display for LookAgain {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for LookAgain {}

/// Lines to add, and what to say once they are on disk: a refusal is kept too.
type Made = Result<(Vec<Line>, Result<Done>)>;

#[derive(Debug)]
pub struct History {
    edits: PathBuf,
    path: PathBuf,
    files: PathBuf,
    /// In the order of their numbers. A number may be missing.
    lines: Vec<Line>,
    /// What the line after each names as the one before it.
    links: Vec<String>,
    /// The settings it began with, where they can be read.
    base: Option<Settings>,
    /// Why nothing is added to it and nothing offered: it cannot be read whole.
    closed: Option<String>,
    /// The lines that close it, as they lie in the file.
    damage: Vec<mend::Damage>,
    /// The same, since it is another photograph's.
    stranger: Option<String>,
    noticed: Vec<String>,
    linear_gone: Option<String>,
    /// Lines that somebody changed or put in by hand.
    by_hand: HashSet<u64>,
    /// Lines that name a layer and were not written by its own call: they lay none.
    no_layers: HashSet<u64>,
    torn: usize,
    file: OnDisk,
    /// The setting of the history is off where this is asked: who sets Relief gets the
    /// old one, and no second copy is begun.
    as_before: bool,
    /// Its end was gone, and is read from the second copy.
    short: bool,
}

/// What this program knows of the settings file.
#[derive(Debug, Clone, Copy, PartialEq)]
enum OnDisk {
    /// It has not looked, or others were there since.
    Unknown,
    /// What the last line that speaks of it says.
    AsSaid,
    /// What stood after this line, and no line says so yet: the next step or undo
    /// does.
    After(u64),
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn print(text: &[u8]) -> String {
    hex(&Sha256::digest(text)[..8])
}

fn checked(name: &str, what: &str) -> Result<String> {
    let name = name.trim();
    ensure!(
        !name.is_empty() && name.chars().count() <= 120 && !name.chars().any(char::is_control),
        "{what} needs a name of 1 to 120 characters, on one line"
    );
    Ok(name.to_owned())
}

/// As long as this nothing is written by the one who has the file, and then somebody who
/// waits is told so. While others go on, it only waits for its turn.
const STUCK: Duration = Duration::from_secs(20);

/// The file for oneself, until it is closed.
fn locked(file: &File, path: &Path) -> Result<()> {
    locked_unless_stuck(file, path, STUCK)
}

/// The file to read. It waits for its turn as a writer does: readers that only share the
/// file, one after the other, would never let a writer in. Then it shares it, for whoever
/// only looks into the file is kept out by a lock of one's own.
fn locked_to_read(file: &File, path: &Path) -> Result<()> {
    locked(file, path)?;
    file.lock_shared().context("locking the history")?;
    let_others_look(file).context("locking the history")
}

/// Windows has both locks on the file then: the first to go is one's own, and the shared
/// one stays. `File::unlock` would take both.
#[cfg(windows)]
fn let_others_look(file: &File) -> std::io::Result<()> {
    use std::os::windows::io::AsRawHandle;
    use windows_sys::Win32::Storage::FileSystem::UnlockFile;
    // SAFETY: the handle is this file's, open as long as `file` is borrowed.
    match unsafe { UnlockFile(file.as_raw_handle().cast(), 0, 0, u32::MAX, u32::MAX) } {
        0 => Err(std::io::Error::last_os_error()),
        _ => Ok(()),
    }
}

/// Elsewhere the one lock has become the other.
#[cfg(not(windows))]
fn let_others_look(_: &File) -> std::io::Result<()> {
    Ok(())
}

/// Whoever asked first has it first. So nobody asks again and again: the system keeps those
/// who wait in a row, and gives the file on to the next as it is let go. Only one who finds
/// nobody there gets it at once.
fn locked_unless_stuck(file: &File, path: &Path, stuck: Duration) -> Result<()> {
    match file.try_lock() {
        Ok(()) => return Ok(()),
        Err(TryLockError::Error(error)) => return Err(error).context("locking the history"),
        Err(TryLockError::WouldBlock) => {}
    }
    // It waits without an end, so in a thread. The lock is the file's, not the handle's. If
    // it comes after this has given up, the thread has the last handle, and lets it go.
    let mine = file.try_clone().context("locking the history")?;
    let (tell, told) = std::sync::mpsc::channel();
    #[cfg(test)]
    let row = path.to_owned();
    std::thread::Builder::new()
        .name("history-turn".into())
        .spawn(move || {
            #[cfg(test)]
            tests::asks(&row);
            let got = mine.lock();
            drop(mine);
            let _ = tell.send(got);
        })
        .context("locking the history")?;
    // By its name: this handle answers nothing while it waits.
    let written = || {
        let now = std::fs::metadata(path).ok()?;
        Some((now.len(), now.modified().ok()))
    };
    let mut was = written();
    loop {
        match told.recv_timeout(stuck) {
            Ok(got) => return got.context("locking the history"),
            Err(_) => {
                let now = written();
                ensure!(
                    now != was,
                    "another program has held this photograph's history for {} seconds. Nothing \
                     was written; try again",
                    stuck.as_secs()
                );
                was = now;
            }
        }
    }
}

impl History {
    /// The history beside `edits`, or `None` when there is none yet.
    pub fn open(edits: &Path) -> Result<Option<Self>> {
        let path = history_path(edits);
        let file = match File::open(&path) {
            // The second copy may be there still.
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => None,
            other => Some(other.with_context(|| format!("opening {}", path.display()))?),
        };
        Self::read_beside(edits, file)
    }

    /// What the first file has, if it was there, and the second copy beside it.
    fn read_beside(edits: &Path, mut file: Option<File>) -> Result<Option<Self>> {
        let (mut bytes, path) = (Vec::new(), history_path(edits));
        if let Some(file) = &mut file {
            locked_to_read(file, &path)?;
            bytes = whole(file)?;
        }
        // Under the lock: a writer in between would have written one more line into both.
        let history = Self::read_both(edits, &bytes);
        if file.is_none() && history.short && history.path.exists() {
            return Self::open(edits); // begun in between
        }
        drop(file);
        Ok((!history.lines.is_empty() || history.closed.is_some()).then_some(history))
    }

    /// The history beside `edits`, begun with these settings if there is none.
    pub fn begin(edits: &Path, settings: &DevelopmentRecipe) -> Result<Self> {
        Self::begin_as(edits, settings, false, "")
    }

    /// The same, where the setting of the history is off, or not. `why`: what is to be
    /// said of it for good.
    fn begin_as(
        edits: &Path,
        settings: &DevelopmentRecipe,
        as_before: bool,
        why: &str,
    ) -> Result<Self> {
        if let Some(history) = Self::open(edits)? {
            return Ok(history);
        }
        let mut line = Line::new(&Author::strehl("begin"), "begin");
        // An older build would refuse the settings, and could not say why.
        line.needs = Some(match settings.relief_bare {
            true => HISTORY_FORMAT,
            false => FIRST_FORMAT,
        });
        settings.validate()?;
        // A layer is a step, and the history that had it is not here. With its file
        // it becomes a step of this one; without, it is left out, said for good.
        let mut settings = settings.clone();
        let layers = std::mem::take(&mut settings.layers);
        settings = settings.numbered();
        let (layers, gone) = layer::that_can_be_had(edits, layers);
        line.why = why.into();
        if !gone.is_empty() {
            line.why = format!("{LEFT_OUT}{}", listed_words(&gone));
        }
        // The one that it had is lost: that is said first, and for good.
        if let Some(lost) = history_is_gone(edits).filter(|_| !as_before) {
            line.why = match line.why.is_empty() {
                true => lost,
                false => format!("{lost}. Also, {}", line.why),
            };
        }
        let settings = &settings;
        line.settings = Some(all_settings(settings)?);
        line.whose = Some(Whose::with_linear(edits));
        // A beginning that is broken off, by a full disk or a crash, leaves the first file
        // empty. The second says then that there was more: see [`history_is_gone`].
        if line.why.starts_with(spare::GONE) {
            let _ = OpenOptions::new()
                .create(true)
                .append(true)
                .open(history_spare_path(edits));
        }
        // Another program may begin it at the same moment: the first one wins.
        let path = history_path(edits);
        OpenOptions::new()
            .create(true)
            .append(true)
            .open(&path)
            .with_context(|| format!("beginning {}", path.display()))?;
        let mut history = Self::read(edits, b"");
        history.as_before = as_before;
        let mut mine = false;
        history.add(|now| {
            let lines = if now.lines.is_empty() {
                mine = true;
                vec![line]
            } else {
                Vec::new()
            };
            Ok((lines, Ok(Done::default())))
        })?;
        if mine {
            for (new, name) in &layers {
                let say = Say {
                    name: name.clone(),
                    ..Say::default()
                };
                history.layer(&Author::strehl(BEGUN_WITH), new, &say)?;
            }
            history.file = OnDisk::AsSaid; // it began with what lies there
        }
        Ok(history)
    }

    /// A history that was begun for a first step, and that step was refused: as if nobody
    /// had asked. The file stays, empty, for another program may wait for it by now; only
    /// where it has no line but the first. One that begins with the word of a loss stays: once
    /// taken back, nothing would say it any more.
    fn take_back_a_beginning(edits: &Path) -> Result<()> {
        let path = history_path(edits);
        let mut file = OpenOptions::new().read(true).write(true).open(&path)?;
        locked(&file, &path)?;
        let now = Self::read(edits, &whole(&mut file)?);
        let word = [spare::GONE, render::NOT_ALONG];
        let stays = |l: &Line| word.iter().any(|w| l.why.starts_with(w));
        if now.closed.is_none()
            && matches!(&now.lines[..], [first] if first.is("begin") && !stays(first))
        {
            file.set_len(0)?;
            let _ = std::fs::remove_file(history_spare_path(edits));
        }
        Ok(())
    }

    /// Add lines, under a lock and after reading what others added.
    fn add(&mut self, make: impl FnOnce(&Self) -> Made) -> Result<Done> {
        self.add_if(|h| h.read_only().map(Into::into), make)
    }

    fn add_if(
        &mut self,
        stop: impl FnOnce(&Self) -> Option<String>,
        make: impl FnOnce(&Self) -> Made,
    ) -> Result<Done> {
        let mut file = OpenOptions::new()
            .read(true)
            .write(true)
            .create(self.short) // all of it was gone, and the file with it
            .truncate(false)
            .open(&self.path)
            .with_context(|| format!("opening {}", self.path.display()))?;
        locked(&file, &self.path)?;
        let bytes = whole(&mut file)?;
        let bytes = self.mended_by_the_spare(&mut file, bytes)?;
        let mut now = Self::read(&self.edits, &bytes);
        now.file = now.still_so(self);
        now.as_before = self.as_before;
        *self = now;
        if let Some(why) = stop(self) {
            bail!("{why}");
        }
        let (mut lines, done) = make(self)?;
        self.speak_of_the_file(&mut lines);
        if lines.is_empty() {
            return done;
        }
        let at = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |t| t.as_secs());
        let mut text = Vec::new();
        if bytes.last().is_some_and(|b| *b != b'\n') {
            text.push(b'\n');
        }
        let next = self.lines.last().map_or(0, |l| l.n + 1);
        let mut prev = self.links.last().cloned().unwrap_or_default();
        for (n, line) in (next..).zip(&mut lines) {
            (line.n, line.at, line.prev) = (n, at, prev);
            // Never a line that this build would not read again.
            sane(line)?;
            let one = written(line)?;
            ensure!(
                one.len() <= MAX_LINE,
                "this step is too large for the history"
            );
            text.extend_from_slice(&one);
            text.push(b'\n');
            prev = line.check.clone();
        }
        let written = file
            .seek(SeekFrom::End(0))
            .and_then(|_| file.write_all(&text))
            .and_then(|()| file.sync_data());
        if let Err(error) = written {
            // Only what this call had begun to write goes.
            let _ = file.set_len(bytes.len() as u64);
            return Err(error).context("writing the history");
        }
        let mut now = bytes;
        now.extend_from_slice(&text);
        self.copy_to_the_spare(&now);
        for line in lines {
            if let (0, Some(settings)) = (line.n, &line.settings) {
                self.base = Some(Settings::begin(&settings_from(settings)?)?);
            }
            if line.whose.is_some() {
                self.stranger = None;
            }
            self.links.push(link(&line, b""));
            if !line.pins.is_empty() && !line.is("keep") {
                self.file = OnDisk::AsSaid; // by this line
            }
            self.lines.push(line);
        }
        done
    }

    // ---- whose it is ----

    /// This history belongs to the photograph beside it, whatever it says: a
    /// person's word, as after a new render in the same place.
    pub fn belongs(&mut self, by: &Author, why: &str) -> Result<Done> {
        ensure!(
            by.kind == Hand::Person,
            "only a person says which photograph a history belongs to"
        );
        self.goes_on_here(by, why)
    }

    fn goes_on_here(&mut self, by: &Author, why: &str) -> Result<Done> {
        let whose = Whose::with_linear(&self.edits);
        self.add_if(
            |h| h.closed.clone(),
            |h| {
                let by = h.signed(by)?;
                let mut line = Line::new(&by, "photograph");
                line.whose = Some(whose);
                line.why = why.trim().into();
                Ok((vec![line], Ok(h.added(&by, true))))
            },
        )
    }

    /// The same history for another file of this photograph, as for a new
    /// render of its frames: a copy, and a line that says so.
    pub fn copy_to(&self, by: &Author, edits: &Path, why: &str) -> Result<Self> {
        if let Some(why) = self.read_only() {
            bail!("{why}");
        }
        let path = history_path(edits);
        ensure!(
            !path.exists(),
            "{} has a history of its own",
            edits.display()
        );
        let mut from = File::open(&self.path)?;
        locked_to_read(&from, &self.path)?;
        let mut bytes = whole(&mut from)?;
        if let Spare::HasMore(whole, _) = Spare::of(&self.edits, &bytes) {
            bytes = whole;
        }
        let mut to = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&path)?;
        to.write_all(&bytes)?;
        to.sync_all()?;
        drop(to);
        let mut copy = Self::read(edits, &bytes);
        // The lines count without them: a hold needs no file. So one that does not come is
        // said, and stops nothing.
        let (mut told, mut known, mut all) = (Vec::new(), HashSet::new(), true);
        for line in &copy.lines {
            for frozen in line.files.iter().filter(|f| known.insert(&f.sha256)) {
                let what = match line.kind == LAYER {
                    true => format!("the layer \u{201c}{}\u{201d} (step {})", line.name, line.n),
                    false => format!("the file {} (step {})", frozen.name, line.n),
                };
                told.push(match self.give(frozen, &copy.files) {
                    Ok(()) => format!("{what} came along"),
                    Err(why) => {
                        all = false;
                        format!("{what} did not come along: {why:#}")
                    }
                });
            }
        }
        let why = match all {
            true => why.to_owned(),
            false => format!("{why}. {NOT_ALL}{}", told.join("; ")),
        };
        copy.goes_on_here(by, &why)?;
        Ok(copy)
    }

    /// The copy of a file, also in the folder of another place.
    fn give(&self, frozen: &Frozen, folder: &Path) -> Result<()> {
        let kept = self.thawed(frozen)?;
        std::fs::create_dir_all(folder)?;
        let there = folder.join(&frozen.sha256);
        // It is never written again, so two names for one file do.
        if std::fs::hard_link(&kept, &there).is_err() {
            std::fs::copy(kept, there)?;
        }
        Ok(())
    }

    // ---- what is on ----

    pub fn lines(&self) -> &[Line] {
        &self.lines
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// Why nothing can be added, if so.
    pub fn read_only(&self) -> Option<&str> {
        self.closed.as_deref().or(self.stranger.as_deref())
    }

    /// The number of the last line.
    pub fn last(&self) -> u64 {
        self.lines.last().map_or(0, |l| l.n)
    }

    /// What tells line `n` from any other that may come to stand under its
    /// number. Whoever looks keeps it, and gives it along with `seen`.
    pub fn check(&self, n: u64) -> Option<&str> {
        let i = self.lines.binary_search_by_key(&n, |l| l.n).ok()?;
        self.links.get(i).map(String::as_str)
    }

    /// How far somebody has seen, from the line that they name and its check.
    /// Who names none has seen everything: the caller has just read it.
    pub fn saw(&self, n: Option<u64>, check: &str) -> Result<u64> {
        let n = match (n, check.is_empty()) {
            (None, true) => return Ok(self.last()),
            (Some(n), false) => n,
            _ => bail!("{GIVE_BOTH}"),
        };
        let now = match self.check(n) {
            Some(there) if there == check => return Ok(n),
            Some(_) => "is another one now",
            None => "is gone",
        };
        Err(LookAgain(format!(
            "This is not the history that you saw: line {n}, the last you knew, {now}. Lines were \
             taken from its end since then, or the file was put back from a copy. Nothing was \
             done. Look at the history again, and go on from what stands there"
        ))
        .into())
    }

    fn line(&self, n: u64) -> Result<&Line> {
        // Where no number is missing, line n is the nth.
        let there = self.lines.get(n as usize).filter(|l| l.n == n);
        let found = there.or_else(|| {
            let i = self.lines.binary_search_by_key(&n, |l| l.n).ok()?;
            self.lines.get(i)
        });
        found.with_context(|| format!("there is no line {n}. The last is {}", self.last()))
    }

    /// Is `n` a line of an agent's? One that is not there is nobody's.
    fn is_agents(&self, n: u64) -> bool {
        self.line(n).is_ok_and(|l| l.by.is_agent())
    }

    /// The lines that an undo which is itself on takes back: on one branch, or
    /// on all of them for what belongs to none (a hold, a limit, a try).
    fn off(&self, on: Option<u64>, upto: u64, more: &[u64]) -> HashSet<u64> {
        let mut off: HashSet<u64> = more.iter().copied().collect();
        let mut said: HashSet<u64> = HashSet::new();
        for line in self.lines.iter().rev().filter(|l| l.n <= upto) {
            if line.is("undo") {
                if line.by.kind == Hand::Program {
                    said.extend(&line.of);
                }
                if on.is_none_or(|on| line.on == on) && !off.contains(&line.n) {
                    off.extend(&line.of);
                }
            } else if line.aside && !said.contains(&line.n) {
                // A power cut took the line that set it aside.
                off.insert(line.n);
            }
        }
        off
    }

    /// These steps as ranges. A line between them that is no step parts nothing,
    /// so a long history of saves and undos is not told again in every line.
    fn ranges(&self, steps: &[u64]) -> Vec<[u64; 2]> {
        let mut out: Vec<[u64; 2]> = Vec::new();
        for n in steps {
            let after = |end: u64| {
                let from = self.lines.partition_point(|l| l.n <= end);
                let mut between = self.lines[from..].iter().take_while(|l| l.n < *n);
                between.all(|l| !l.is("step") && !l.is("cut"))
            };
            match out.last_mut() {
                Some([_, end]) if after(*end) => *end = *n,
                _ => out.push([*n, *n]),
            }
        }
        out
    }

    /// The steps within the ranges of `line`: those that are there, and those that
    /// were cut out for good.
    fn pinned(&self, line: &Line) -> Vec<u64> {
        let mut steps = Vec::new();
        for [first, end] in &line.pins {
            let from = self.lines.partition_point(|l| l.n < *first);
            let within = self.lines[from..].iter().take_while(|l| l.n <= *end);
            let steps_or_cut = within.filter(|l| l.is("step") || l.is("cut"));
            steps.extend(steps_or_cut.map(|l| l.n));
        }
        steps
    }

    /// The steps that are on, in order. `more` are taken back besides.
    fn standing(&self, on: u64, upto: u64, more: &[u64]) -> Vec<u64> {
        let off = self.off(Some(on), upto, more);
        let own = self.lines.iter().filter(|l| l.is("step") && l.on == on);
        let mut steps: Vec<u64> = own.map(|l| l.n).filter(|n| *n <= upto).collect();
        let version = self.line(on).ok().and_then(|l| l.from);
        if let Some(line) = version.and_then(|n| self.line(n).ok()) {
            steps.extend(self.pinned(line));
            steps.sort_unstable();
            steps.dedup();
        }
        steps.retain(|n| !off.contains(n));
        steps
    }

    /// The settings that these steps give, and which of them have nothing to
    /// act on.
    fn lay(&self, steps: &[u64]) -> (Settings, Vec<u64>) {
        let mut settings = self.base.clone().unwrap_or_default();
        let mut waits = Vec::new();
        for line in steps.iter().filter_map(|n| self.line(*n).ok()) {
            let mut acted = true;
            if self.no_layers.contains(&line.n) {
                waits.push(line.n);
                continue;
            }
            for change in &line.changes {
                acted &= settings.apply(change);
            }
            if !acted {
                waits.push(line.n);
            }
        }
        (settings, waits)
    }

    fn now(&self, on: u64) -> (Settings, Vec<u64>) {
        self.lay(&self.standing(on, u64::MAX, &[]))
    }

    /// The numbers of the steps that are on.
    pub fn steps_on(&self, on: u64) -> Vec<u64> {
        self.standing(on, u64::MAX, &[])
    }

    /// The settings as they stand, as far as the file can be read: ask
    /// [`Self::read_only`] whether that is all of it. None are made up: without
    /// the ones it began with there are none.
    pub fn settings(&self, on: u64) -> Result<DevelopmentRecipe> {
        if self.base.is_none() {
            bail!("{}", self.read_only().unwrap_or("this history is empty"));
        }
        self.now(on).0.recipe()
    }

    /// The settings that an agent may offer or export: as they stand, without
    /// the steps beyond the person's limits. And the numbers of those. A history
    /// that cannot be read whole, or is another photograph's, offers nothing.
    pub fn offered(&self, on: u64) -> Result<(DevelopmentRecipe, Vec<u64>)> {
        if let Some(why) = self.read_only() {
            bail!("{why}");
        }
        let beyond = self.beyond(on);
        let mut within = self.steps_on(on);
        within.retain(|n| !beyond.contains(n));
        Ok((self.lay(&within).0.recipe()?, beyond))
    }

    /// The steps that lie beyond a limit. The person's own never do; one that
    /// was found on disk is of a hand that nobody knows, so it may.
    fn beyond(&self, on: u64) -> Vec<u64> {
        let off = self.off(None, u64::MAX, &[]);
        let limits: Vec<(Mark, Option<place::Cells>)> = self
            .lines
            .iter()
            .filter(|l| l.is("limit") && !off.contains(&l.n))
            .map(|l| (Mark::of(&l.only), l.place.as_ref().map(Place::cells)))
            .collect();
        let mut beyond = Vec::new();
        if limits.is_empty() {
            return beyond;
        }
        let mut settings = self.base.clone().unwrap_or_default();
        for line in self.steps_on(on).iter().filter_map(|n| self.line(*n).ok()) {
            let before = settings.clone();
            for change in &line.changes {
                if !self.no_layers.contains(&line.n) {
                    settings.apply(change);
                }
            }
            if line.by.kind == Hand::Person || line.by.is_opening() {
                continue;
            }
            let undeclared = line.kind != SETTINGS && line.marks.is_empty();
            let over = limits.iter().any(|(only, place)| {
                (undeclared || line.marks.iter().any(|m| !only.allows(Mark::of(m))))
                    && match place {
                        None => true,
                        Some(place) => match self.reach_of(line, &before, &settings) {
                            Some(reach) => reach.touches(place),
                            None => true,
                        },
                    }
            });
            if over {
                beyond.push(line.n);
            }
        }
        beyond
    }

    /// Where a step acts; `None` when that cannot be said.
    fn reach_of(&self, line: &Line, before: &Settings, after: &Settings) -> Option<Reach> {
        if line.kind == SETTINGS {
            return Some(reach(&before.recipe().ok()?, &after.recipe().ok()?));
        }
        Some(
            line.place
                .as_ref()
                .map_or(Reach::Everywhere, |p| Reach::Part(p.cells())),
        )
    }

    // ---- who may ----

    fn signed(&self, by: &Author) -> Result<Author> {
        if by.is_agent() && by.name.trim().is_empty() {
            let used = self.lines.iter().filter(|l| l.by.is_agent());
            let used = used.filter_map(|l| l.by.name.strip_prefix("agent ")?.parse::<u64>().ok());
            return Ok(Author::agent(&format!(
                "agent {}",
                used.max().unwrap_or(0) + 1
            )));
        }
        let name = checked(&by.name, "an author")?;
        ensure!(
            !by.is_agent() || !TAKEN.contains(&name.to_lowercase().as_str()),
            "\u{201c}{name}\u{201d} means somebody else here. Sign with a name of your own"
        );
        Ok(Author {
            kind: by.kind,
            name,
        })
    }

    /// Why an agent's work from `before` to `after` is held off, if it is.
    /// `reaches` is what else of it reaches somewhere that the settings do not
    /// show.
    fn held(
        &self,
        before: (&Settings, &[u64]),
        after: (&Settings, &[u64]),
        mut reaches: Vec<Reach>,
    ) -> Result<Option<Refusal>> {
        let off = self.off(None, u64::MAX, &[]);
        let holds = self
            .lines
            .iter()
            .filter(|l| l.is("hold") && !off.contains(&l.n));
        let (old, new) = (before.0.recipe()?, after.0.recipe()?);
        reaches.push(reach(&old, &new));
        for n in before.1.iter().filter(|n| !after.1.contains(n)) {
            reaches.extend(self.layer_reach(self.line(*n)?, &new));
        }
        for n in after.1.iter().filter(|n| !before.1.contains(n)) {
            reaches.extend(self.line(*n).ok().and_then(|l| self.layer_reach(l, &new)));
        }
        for hold in holds {
            let whose = hold.by.words();
            let called = if hold.name.is_empty() {
                String::new()
            } else {
                format!(", \u{201c}{}\u{201d}", hold.name)
            };
            if let Some(there) = &hold.place {
                let place = there.cells();
                if reaches.iter().any(|far| far.touches(&place)) {
                    let all = if reaches.contains(&Reach::Everywhere) {
                        "This changes the whole picture, and in it"
                    } else {
                        "This reaches into"
                    };
                    let why = format!(
                        "{all} a place that {whose} holds (line {}{called}). A region that leaves \
                         the place out can do it for the rest; or ask to let go of it",
                        hold.n
                    );
                    // Only the old way of Relief stands in its way, and there is another
                    // one where the setting is on.
                    let bare = |r: &DevelopmentRecipe| DevelopmentRecipe {
                        relief_bare: true,
                        ..r.clone()
                    };
                    let old_way = !self.as_before
                        && old.relief > 0.0
                        && !old.relief_bare
                        && new.relief == old.relief
                        && !reach(&bare(&old), &bare(&new)).touches(&place);
                    let why = match old_way {
                        true => format!(
                            "{why}. Relief was set here when it still read the covers and the regions \
                             too, so with it on they reach everywhere. Once the person sets it anew, \
                             to another strength or off and on, they act only where they lie"
                        ),
                        false => why,
                    };
                    let hold = Some((hold.n, Some(there.bounds())));
                    return Ok(Some(Refusal { why, hold }));
                }
            }
            for n in hold.of.iter().filter(|n| before.1.contains(n)) {
                let mut changes = self.line(*n)?.changes.iter();
                let moved = changes.any(|c| before.0.at(&c.at) != after.0.at(&c.at));
                if moved || !after.1.contains(n) {
                    let why = format!(
                        "Step {n} is held by {whose} (line {}{called}): no agent takes it back or \
                         writes over it",
                        hold.n
                    );
                    let hold = Some((hold.n, None));
                    return Ok(Some(Refusal { why, hold }));
                }
            }
        }
        Ok(None)
    }

    // ---- what can be done ----

    /// One step of Develop's settings: from what its author last saw to `after`.
    pub fn step(&mut self, by: &Author, after: &DevelopmentRecipe, say: &Say) -> Result<Done> {
        self.add(|h| h.made(by, after, say))
    }

    /// The lines of that step. It reads what stands, so it runs under the lock.
    fn made(&self, by: &Author, after: &DevelopmentRecipe, say: &Say) -> Made {
        let h = self;
        let by = h.signed(by)?;
        h.branch_known(say.on)?;
        let seen = h.saw(say.seen, &say.seen_check)?;
        let from = match say.from {
            Some(_) => h.saw(say.from, &say.from_check)?,
            None => seen,
        };
        let (saw, _) = match &say.shown {
            Some(steps) => h.lay(steps),
            None => h.lay(&h.standing(say.on, from, &[])),
        };
        let mut line = Line::new(&by, "step");
        line.kind = SETTINGS.into();
        line.changes = saw.changes_with_relief(after, h.last() + 1, h.as_before)?;
        ensure!(
            !line.changes.iter().any(settings::is_of_layers),
            "The layers of a photograph are steps of their own: a layer is made by its own call, and \
             goes and comes back by the switch of its step. These settings have others, so nothing \
             was changed"
        );
        let mut done = Done {
            author: by.name.clone(),
            unseen: h.others(&by, say.on, seen),
            ..Done::default()
        };
        if line.changes.is_empty() {
            done.same = true;
            return Ok((Vec::new(), Ok(done)));
        }
        h.tell(&mut line, say)?;
        line.seen = Some(seen);
        let on = h.standing(say.on, u64::MAX, &[]);
        let (now, waited) = h.lay(&on);
        let mut next = now.clone();
        let mut acted = true;
        for change in &mut line.changes {
            change.was = now.at(&change.at);
            acted &= next.apply(change);
        }
        line.needs = needs(&line.changes);
        // The other hand was here first, and this one had not seen it.
        let first = by.is_agent().then(|| h.word_after(seen, &line)).flatten();
        if let Some(first) = first {
            let n = first.n;
            let what = match first.act.as_str() {
                "undo" => format!("took the same thing back at line {n}"),
                _ => format!("changed the same thing at step {n}"),
            };
            let whose = match first.by.kind {
                Hand::Program if first.by.is_opening() => "Strehl",
                Hand::Program => "somebody in another Strehl",
                _ => "the person",
            };
            let why = format!(
                "{whose} {what}, after you last looked. That stands; look at it, and make \
                 yours again if it is still wanted"
            );
            line.marks = Vec::new();
            line.aside = true;
            let mut aside = Line::new(&Author::strehl("two hands"), "undo");
            aside.of = vec![h.last() + 1];
            aside.on = say.on;
            aside.why = why.clone();
            done.lines = vec![h.last() + 1];
            done.aside = Some(why);
            done.waits = waited;
            done.same = true;
            return Ok((vec![line, aside], Ok(done)));
        }
        let (old, new) = (now.recipe()?, next.recipe());
        let new = new.context("with what others changed meanwhile, these settings do not fit")?;
        line.marks = marks(&old, &new).iter().map(|m| m.word().into()).collect();
        if by.is_agent() {
            let why = h.takes_away(&line, &on);
            if let Some(why) = why.or(h.held((&now, &on), (&next, &on), Vec::new())?) {
                return Ok(h.refusal(line, why));
            }
        }
        done.lines = vec![h.last() + 1];
        done.waits = waited;
        if !acted {
            done.waits.push(h.last() + 1);
        }
        done.same = old == new;
        Ok((vec![line], Ok(done)))
    }

    /// The last word of another hand than an agent's on what `line` changes,
    /// after line `seen`: a step that is on, or an undo.
    fn word_after(&self, seen: u64, line: &Line) -> Option<&Line> {
        let off = self.off(Some(line.on), u64::MAX, &[]);
        let theirs = self.lines.iter().rev().take_while(|l| l.n > seen);
        theirs
            .filter(|l| !l.by.is_agent() && l.on == line.on && !off.contains(&l.n))
            .find(|l| match l.act.as_str() {
                "step" => self.same_thing(l, line),
                "undo" if l.by.kind == Hand::Person => {
                    let mut under = self.steps_under(l).into_iter();
                    under.any(|s| self.same_thing(s, line))
                }
                _ => false,
            })
    }

    /// The steps that an undo switched, through every undo between.
    fn steps_under(&self, undo: &Line) -> Vec<&Line> {
        let (mut open, mut met) = (undo.of.clone(), HashSet::new());
        let mut steps = Vec::new();
        while let Some(n) = open.pop() {
            if let Some(line) = self.line(n).ok().filter(|_| met.insert(n)) {
                match line.act.as_str() {
                    "undo" => open.extend(&line.of),
                    "step" => steps.push(line),
                    _ => {}
                }
            }
        }
        steps
    }

    /// Why an agent's step may not take a thing away: one that a person's step
    /// made or works on. An agent's undo may not do it either.
    fn takes_away(&self, line: &Line, on: &[u64]) -> Option<Refusal> {
        for change in line.changes.iter().filter(|c| c.now.is_none()) {
            let names = names(&change.at);
            let [list, name] = &names[..] else { continue };
            if !LISTS.contains(&list.as_str()) {
                continue;
            }
            // What hangs on a region goes with it.
            let hangs = ["spatial", "key_areas"].map(|l| change.at.replacen("regions", l, 1));
            let rests = |at: &str| {
                overlap(at, &change.at)
                    || (list == "regions" && hangs.iter().any(|h| overlap(at, h)))
            };
            let theirs = on.iter().filter_map(|n| self.line(*n).ok());
            let mut theirs = theirs.filter(|l| !l.by.is_agent());
            if let Some(step) = theirs.find(|l| l.changes.iter().any(|c| rests(&c.at))) {
                let what = match list.as_str() {
                    "regions" => "region",
                    "heals" => "cover",
                    "ground_spots" => "cleared dot",
                    "key_areas" => "key area of region",
                    _ => "local treatment of region",
                };
                let why = format!(
                    "The person's step {} rests on the {what} {name}, so only they can take it \
                     away. It can be switched off, where it has a switch; or ask them",
                    step.n
                );
                return Some(Refusal { why, hold: None });
            }
        }
        None
    }

    /// A step that the settings do not hold: the history keeps it and its
    /// switch.
    pub fn record(&mut self, by: &Author, what: &Other, say: &Say) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            let mut line = h.other(&by, "step", what)?;
            h.tell(&mut line, say)?;
            let seen = h.saw(say.seen, &say.seen_check)?;
            line.seen = Some(seen);
            let on = h.standing(say.on, u64::MAX, &[]);
            let (now, waits) = h.lay(&on);
            let far = what
                .reaches
                .as_ref()
                .map_or(Reach::Everywhere, |p| Reach::Part(p.cells()));
            if by.is_agent()
                && let Some(why) = h.held((&now, &on), (&now, &on), vec![far])?
            {
                return Ok(h.refusal(line, why));
            }
            Ok((
                vec![line],
                Ok(Done {
                    unseen: h.others(&by, say.on, seen),
                    author: by.name,
                    lines: vec![h.last() + 1],
                    waits,
                    ..Done::default()
                }),
            ))
        })
    }

    /// Something that was tried and changes nothing. An undo of it, with its
    /// reason, says why it was dropped.
    pub fn tried(&mut self, by: &Author, what: &Other, say: &Say) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            let mut line = h.other(&by, "try", what)?;
            line.marks = what.marks.clone();
            h.tell(&mut line, say)?;
            Ok((
                vec![line],
                Ok(h.told(&by, say.on, (say.seen, &say.seen_check))?),
            ))
        })
    }

    /// Take steps back. An undo is a line of its own: taking it back in turn
    /// brings the steps again.
    pub fn undo(&mut self, by: &Author, take: &Take) -> Result<Done> {
        self.add_naming(|h, file| {
            let by = h.signed(by)?;
            h.branch_known(take.on)?;
            let of = h.meant(&by, take)?;
            h.taken_back(by, of, take, file)
        })
    }

    /// Take back the author's last undo, while they have made no step since.
    pub fn redo(&mut self, by: &Author, on: u64) -> Result<Done> {
        self.add_naming(|h, file| {
            let by = h.signed(by)?;
            h.branch_known(on)?;
            let last = h
                .next_redo(&by, on)
                .context("There is no undo of yours to take back")?;
            let take = Take {
                on,
                ..Take::default()
            };
            h.taken_back(by.clone(), vec![last], &take, file)
        })
    }

    /// The undo that the next redo of this author takes back.
    pub fn next_redo(&self, by: &Author, on: u64) -> Option<u64> {
        let off = self.off(Some(on), u64::MAX, &[]);
        let mine = |l: &&Line| l.on == on && by.owns(&l.by) && l.by.kind != Hand::Program;
        let mine = self.lines.iter().rev().filter(mine);
        mine.take_while(|l| !l.is("step"))
            .find(|l| {
                let step = |n: &u64| self.line(*n).is_ok_and(|l| l.is("step"));
                l.is("undo") && !off.contains(&l.n) && l.of.iter().any(step)
            })
            .map(|l| l.n)
    }

    /// The step that the next bare undo of this author takes back: their last
    /// one that is on.
    pub fn next_undo(&self, by: &Author, on: u64) -> Option<u64> {
        let mine = |n: &u64| {
            self.line(*n)
                .is_ok_and(|l| by.owns(&l.by) && !l.by.is_opening())
        };
        self.steps_on(on).into_iter().rfind(mine)
    }

    fn taken_back(&self, by: Author, of: Vec<u64>, take: &Take, file: &mut Named) -> Made {
        let mut line = Line::new(&by, "undo");
        line.of = of.clone();
        line.on = take.on;
        line.why = take.why.trim().into();
        let before = self.standing(take.on, u64::MAX, &[]);
        let after = self.standing(take.on, u64::MAX, &of);
        let (old, waited) = self.lay(&before);
        let (new, waits) = self.lay(&after);
        let (was, now) = (old.recipe()?, new.recipe());
        let now = now.with_context(|| {
            format!(
                "Without {} the settings that are left do not fit each other. Take back what was \
                 built on it as well",
                listed(&of)
            )
        })?;
        if by.is_agent() {
            // A layer that comes back is one more in this library.
            let comes = |l: &crate::Layer| was.layers.iter().all(|w| w.id != l.id);
            if take.on == 0 && now.layers.iter().any(comes) {
                let store = std::env::var_os("BENCH_STORE").map(PathBuf::from);
                crate::refuse_unless_kept(&self.edits, store.as_deref(), now.version)?;
            }
            let silenced: Vec<u64> = waits
                .iter()
                .copied()
                .filter(|n| !waited.contains(n) && !self.is_agents(*n))
                .collect();
            ensure!(
                silenced.is_empty(),
                "The person's step {} rests on what this would take away, so only they can take it \
                 back",
                listed(&silenced)
            );
            // A step that the settings do not hold: it reaches where it says.
            let turned = before.iter().filter(|n| !after.contains(n));
            let turned = turned.chain(after.iter().filter(|n| !before.contains(n)));
            let reaches = turned
                .filter_map(|n| self.line(*n).ok())
                .filter(|l| l.kind != SETTINGS)
                .map(|l| {
                    l.place
                        .as_ref()
                        .map_or(Reach::Everywhere, |p| Reach::Part(p.cells()))
                })
                .collect();
            if let Some(why) = self.held((&old, &before), (&new, &after), reaches)? {
                return Ok(self.refusal(line, why));
            }
        }
        let mut done = self.told(&by, take.on, (take.seen, &take.seen_check))?;
        done.still = self.still(&before, &after, &old, &new);
        (done.took, done.waits, done.same) = (of, waits, was == now);
        if take.on == 0 && !(was.layers.is_empty() && now.layers.is_empty()) {
            self.name_the_layers(&now.layers, &mut line, file)?;
        }
        Ok((vec![line], Ok(done)))
    }

    /// What the steps that went had set and is as it was, since a later step
    /// that is on sets it.
    fn still(&self, before: &[u64], after: &[u64], old: &Settings, new: &Settings) -> Vec<Still> {
        let mut still: Vec<Still> = Vec::new();
        let gone = before.iter().filter(|n| after.binary_search(n).is_err());
        for line in gone.filter_map(|n| self.line(*n).ok()) {
            for change in line.changes.iter().filter(|c| c.at != RELIEF_BARE) {
                let value = new.at(&change.at);
                if value != old.at(&change.at) || still.iter().any(|s| s.at == change.at) {
                    continue;
                }
                let later = after.iter().rev().take_while(|n| **n > line.n);
                let mut later = later.filter_map(|n| self.line(*n).ok());
                let set = later.find(|l| l.changes.iter().any(|c| overlap(&c.at, &change.at)));
                still.extend(set.map(|l| Still {
                    at: change.at.clone(),
                    value,
                    step: l.n,
                    by: l.by.words(),
                }));
            }
        }
        still
    }

    /// The lines that an undo names, once it is clear that its author may.
    fn meant(&self, by: &Author, take: &Take) -> Result<Vec<u64>> {
        let on = self.standing(take.on, u64::MAX, &[]);
        if let Some(n) = take.number {
            return self.meant_one(by, n, take, &on);
        }
        // Every step that is on is there.
        let at = |n: u64| self.lines.partition_point(|l| l.n < n);
        let step = |n: u64| &self.lines[at(n)];
        let since = match &take.since {
            None => 0,
            Some(since) => match since.parse::<u64>() {
                Ok(n) => n,
                Err(_) => self.version_line(since)?.n,
            },
        };
        let all_of = |author: &str| -> Result<Vec<u64>> {
            let known = |l: &Line| match author {
                "agent" => l.by.is_agent(),
                "person" => !l.by.is_agent(),
                name => l.by.name == name,
            };
            ensure!(
                self.lines.iter().any(known),
                "nobody called \u{201c}{author}\u{201d} has done anything here"
            );
            Ok(on.iter().copied().filter(|n| known(step(*n))).collect())
        };
        let mut of: Vec<u64> = match (&take.name, &take.author) {
            (Some(name), author) => {
                let whose = match author {
                    Some(author) => all_of(author)?,
                    None => on.clone(),
                };
                let mut named: Vec<u64> = whose
                    .into_iter()
                    .filter(|n| step(*n).name == *name)
                    .collect();
                // One's own first: two authors may have used the same name.
                if author.is_none() && named.iter().any(|n| by.owns(&step(*n).by)) {
                    named.retain(|n| by.owns(&step(*n).by));
                }
                ensure!(
                    !named.is_empty(),
                    "no step that is on is called \u{201c}{name}\u{201d}"
                );
                named
            }
            (None, Some(author)) => all_of(author)?,
            (None, None) => {
                let mut mine: Vec<u64> = on
                    .iter()
                    .copied()
                    .filter(|n| by.owns(&step(*n).by) && !step(*n).by.is_opening())
                    .collect();
                if take.since.is_none() {
                    let last = mine.last().copied().with_context(|| {
                        let who = if by.is_agent() { &by.name } else { "you" };
                        format!("No step by {who} is on, so there is nothing of yours to take back")
                    })?;
                    // The first step of a group carries no mark of it.
                    let group = |n: u64| step(n).group.unwrap_or(n);
                    mine.retain(|n| group(*n) == group(last));
                }
                mine
            }
        };
        of.retain(|n| *n > since);
        ensure!(!of.is_empty(), "nothing that is on fits that");
        if by.is_agent()
            && let Some(n) = of.iter().find(|n| !step(**n).by.is_agent())
        {
            bail!("Step {n} is the person's. No agent takes it back; ask them");
        }
        Ok(of)
    }

    fn meant_one(&self, by: &Author, n: u64, take: &Take, on: &[u64]) -> Result<Vec<u64>> {
        let line = self.line(n)?;
        let whose = line.by.words();
        let everywhere = self.off(None, u64::MAX, &[]);
        match line.act.as_str() {
            "step" => ensure!(on.contains(&n), "step {n} is off already"),
            "undo" => {
                ensure!(line.on == take.on, "line {n} belongs to another branch");
                let off = self.off(Some(take.on), u64::MAX, &[]);
                ensure!(!off.contains(&n), "that undo has been taken back already");
            }
            "limit" => ensure!(
                !by.is_agent(),
                "Only a person lifts a limit. Work beyond it stays a try until they do"
            ),
            "hold" => ensure!(
                !by.is_agent() || *by == line.by,
                "{whose} holds this, so only they let go of it"
            ),
            "cut" => bail!("line {n} was cut out for good; nothing of it is left"),
            "try" => ensure!(
                !by.is_agent() || *by == line.by,
                "line {n} is a try of another's. Its own author says why it was dropped"
            ),
            "keep" => bail!(
                "a kept version stays. Give new work a new name, and begin from the version with \
                 version=\u{201c}{}\u{201d}",
                line.name
            ),
            _ => bail!("line {n} is not a step"),
        }
        ensure!(
            !matches!(line.act.as_str(), "limit" | "hold" | "try") || !everywhere.contains(&n),
            "line {n} was taken back already"
        );
        ensure!(
            !by.is_agent() || line.by.is_agent() || !matches!(line.act.as_str(), "step" | "undo"),
            "Line {n} is {}. No agent takes it back; ask the person",
            match line.by.kind {
                Hand::Program => "Strehl's own, on the person's behalf",
                _ => "the person's",
            }
        );
        Ok(vec![n])
    }

    /// Name the settings as they stand. The version keeps the steps that made
    /// it, whatever is taken back later.
    pub fn keep(&mut self, by: &Author, name: &str, say: &Say) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            let name = checked(name, "a version")?;
            ensure!(
                name != "theirs" && name.parse::<u64>().is_err(),
                "\u{201c}{name}\u{201d} means something else here; choose another name"
            );
            if let Ok(line) = h.version_line(&name) {
                bail!(
                    "There is a version \u{201c}{name}\u{201d} already, by {}. New work gets a new \
                     name",
                    line.by.words()
                );
            }
            let mut line = Line::new(&by, "keep");
            line.name = name;
            line.why = say.why.trim().into();
            line.on = say.on;
            let steps = h.steps_on(say.on);
            line.state = h.lay(&steps).0.print()?;
            line.pins = h.ranges(&steps);
            Ok((
                vec![line],
                Ok(h.told(&by, say.on, (say.seen, &say.seen_check))?),
            ))
        })
    }

    fn version_line(&self, name: &str) -> Result<&Line> {
        self.lines
            .iter()
            .find(|l| l.is("keep") && l.name == name)
            .with_context(|| {
                let names = self.lines.iter().filter(|l| l.is("keep"));
                let names: Vec<&str> = names.map(|l| l.name.as_str()).collect();
                match names.is_empty() {
                    true => {
                        format!("no version is called \u{201c}{name}\u{201d}; none is kept yet")
                    }
                    false => format!(
                        "no version is called \u{201c}{name}\u{201d}. There are: {}",
                        names.join(", ")
                    ),
                }
            })
    }

    /// The settings of a kept version, the same as on the day it was kept.
    pub fn version(&self, name: &str) -> Result<DevelopmentRecipe> {
        // In a file that cannot be read whole, a version whose steps are all
        // there still gives its settings, and its fingerprint shows it.
        if let Some(why) = &self.stranger {
            bail!("{why}");
        }
        if let (Some(why), None) = (&self.closed, &self.base) {
            bail!("{why}");
        }
        let line = self.version_line(name)?;
        let steps = self.pinned(line);
        let cut = |n: &&u64| self.line(**n).is_ok_and(|l| l.is("cut"));
        let cut: Vec<u64> = steps.iter().filter(cut).copied().collect();
        ensure!(
            cut.is_empty(),
            "the version \u{201c}{name}\u{201d} rests on {}, cut out for good since",
            listed(&cut)
        );
        let (settings, _) = self.lay(&steps);
        ensure!(
            settings.print()? == line.state,
            "the version \u{201c}{name}\u{201d} no longer gives the settings that were kept{}",
            match self.closed.as_ref().or(self.noticed.first()) {
                Some(why) => format!(": {why}"),
                None => String::new(),
            }
        );
        settings.recipe()
    }

    /// Begin again from a kept version. Its steps are shared and the new ones
    /// are not: the photograph stands as it stood. Gives the branch's number.
    pub fn branch(&mut self, by: &Author, version: &str) -> Result<(u64, Done)> {
        let done = self.add(|h| {
            let by = h.signed(by)?;
            let from = h.version_line(version)?;
            let mut line = Line::new(&by, "branch");
            line.name = from.name.clone();
            line.from = Some(from.n);
            Ok((vec![line], Ok(h.added(&by, true))))
        })?;
        Ok((done.lines[0], done))
    }

    /// Hold a place, or steps: no agent changes them until they are let go.
    pub fn hold(
        &mut self,
        by: &Author,
        place: Option<Place>,
        steps: &[u64],
        say: &Say,
    ) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            ensure!(
                place.is_some() != !steps.is_empty(),
                "a hold is on a place or on steps"
            );
            if let Some(place) = &place {
                place.validate()?;
            }
            let on = h.steps_on(say.on);
            for n in steps {
                ensure!(on.contains(n), "{n} is not a step that is on");
            }
            let mut line = Line::new(&by, "hold");
            line.place = place;
            line.of = steps.to_vec();
            line.name = say.name.trim().into();
            line.why = say.why.trim().into();
            line.on = say.on;
            Ok((
                vec![line],
                Ok(h.told(&by, say.on, (say.seen, &say.seen_check))?),
            ))
        })
    }

    /// Let go of everything that this author may let go of. What a person holds
    /// stays held when an agent asks.
    pub fn let_go(&mut self, by: &Author, say: &Say) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            let off = h.off(None, u64::MAX, &[]);
            let held = h
                .lines
                .iter()
                .filter(|l| l.is("hold") && !off.contains(&l.n));
            let (mine, others): (Vec<&Line>, Vec<&Line>) =
                held.partition(|l| !by.is_agent() || l.by == by);
            if mine.is_empty() {
                match others.first() {
                    Some(l) => bail!(
                        "{} holds it (line {}), so only they let go of it",
                        l.by.words(),
                        l.n
                    ),
                    None => bail!("nothing is held"),
                }
            }
            let mut line = Line::new(&by, "undo");
            line.of = mine.iter().map(|l| l.n).collect();
            line.why = say.why.trim().into();
            let mut done = h.told(&by, say.on, (say.seen, &say.seen_check))?;
            done.took = line.of.clone();
            Ok((vec![line], Ok(done)))
        })
    }

    /// Allow an agent's work up to `only`, everywhere or in one place. Beyond
    /// it an agent may try, and what is offered leaves it out.
    pub fn limit(
        &mut self,
        by: &Author,
        only: &str,
        inside: Option<Place>,
        say: &Say,
    ) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            let mark = Mark::of(only);
            ensure!(
                mark != Mark::NotDeclared,
                "a limit is one of: {}",
                Mark::ALL[..9]
                    .iter()
                    .map(|m| m.word())
                    .collect::<Vec<_>>()
                    .join(", ")
            );
            if let Some(place) = &inside {
                place.validate()?;
            }
            let mut line = Line::new(&by, "limit");
            line.only = mark.word().into();
            line.place = inside;
            line.why = say.why.trim().into();
            Ok((
                vec![line],
                Ok(h.told(&by, say.on, (say.seen, &say.seen_check))?),
            ))
        })
    }

    /// The settings file now holds what stands here. Whoever writes the file
    /// from a history says so, or the next look takes it for another hand's.
    pub fn saved(&mut self) -> Result<()> {
        self.add(|h| Ok((h.saved_line(&h.steps_on(0)), Ok(Done::default()))))?;
        Ok(())
    }

    /// The same from a window that has not shown every step yet: `write` puts
    /// what these steps give in the settings file. It runs under the history's
    /// lock, so nobody meets the new file before the line that explains it.
    ///
    /// When all that stands is in the file, no line is added for it: the next step
    /// says it, or [`Self::say_what_is_saved`]. A window saves after every edit.
    pub fn save_as(&mut self, steps: &[u64], write: impl FnOnce() -> Result<()>) -> Result<()> {
        self.save_with(steps, |_| write())
    }

    /// The same, and `write` is given the history as it stands under the lock.
    pub fn save_with(
        &mut self,
        steps: &[u64],
        write: impl FnOnce(&Self) -> Result<()>,
    ) -> Result<()> {
        let mut file = OnDisk::AsSaid;
        self.add(|h| {
            write(h)?;
            let mut lines = Vec::new();
            if steps == h.said() {
            } else if steps == h.steps_on(0) {
                file = OnDisk::After(h.last());
            } else {
                lines.push(h.holds(steps));
            }
            Ok((lines, Ok(Done::default())))
        })?;
        self.file = file;
        Ok(())
    }

    /// Whoever saved and goes away says which steps the settings file holds, if no
    /// line says it yet.
    pub fn say_what_is_saved(&mut self) -> Result<()> {
        if matches!(self.file, OnDisk::After(_)) {
            self.add(|h| {
                let line = match h.file {
                    OnDisk::After(_) => vec![h.holds(&h.on_disk())],
                    _ => Vec::new(),
                };
                Ok((line, Ok(Done::default())))
            })?;
        }
        Ok(())
    }

    fn saved_line(&self, steps: &[u64]) -> Vec<Line> {
        if steps == self.said() {
            return Vec::new();
        }
        vec![self.holds(steps)]
    }

    fn holds(&self, steps: &[u64]) -> Line {
        let mut line = Line::new(&Author::strehl("the settings file"), "saved");
        line.pins = self.ranges(steps);
        line
    }

    /// The same history read again, after another program added to it.
    pub fn read_again(&self) -> Result<Option<Self>> {
        let mut now = Self::open(&self.edits)?;
        if let Some(now) = &mut now {
            now.file = now.still_so(self);
        }
        Ok(now)
    }

    /// The first of these lines that moves the photograph says what lay in the
    /// settings file, if no line said it; and whatever an older build would read
    /// otherwise says which build it needs.
    fn speak_of_the_file(&self, lines: &mut [Line]) {
        let mut moves = lines
            .iter_mut()
            .filter(|l| l.pins.is_empty() && (l.is("step") || l.is("undo")));
        if let Some(line) = moves.next() {
            let unsaid = match self.file {
                OnDisk::AsSaid => false,
                OnDisk::Unknown => self.said() != self.steps_on(0),
                OnDisk::After(n) => {
                    line.pins = vec![[n, n]];
                    true
                }
            };
            if unsaid {
                line.needs = line.needs.max(Some(SPOKEN));
            }
        }
        for line in lines {
            let over = |[first, end]: &[u64; 2]| {
                let within = self.lines.iter().filter(|l| (*first..=*end).contains(&l.n));
                within.clone().any(|l| !l.is("step"))
            };
            if line.pins.iter().any(over) {
                line.needs = line.needs.max(Some(SPOKEN));
            }
        }
    }

    /// What `before` knew holds as long as its line is there and no line that it
    /// did not know speaks of the file.
    fn still_so(&self, before: &Self) -> OnDisk {
        let (last, check) = (before.last(), before.check(before.last()));
        let word = self.last_word_on_the_file().map_or(0, |l| l.n);
        if self.check(last) == check && word <= last {
            before.file
        } else {
            OnDisk::Unknown
        }
    }

    /// The last line that says what the settings file held.
    fn last_word_on_the_file(&self) -> Option<&Line> {
        self.lines.iter().rfind(|l| {
            l.is("saved")
                || (l.is("step") && l.by == Author::strehl(ANOTHER_BUILD))
                || (!l.pins.is_empty() && (l.is("step") || l.is("undo")))
        })
    }

    /// What Strehl set by itself when the photograph was opened, as the ground's
    /// key: a step that Strehl signs. `set` puts it into the settings as they
    /// stand under the lock, or says no: another hand's is there by then.
    pub fn opened_with(
        &mut self,
        name: &str,
        set: impl FnOnce(&mut DevelopmentRecipe) -> bool,
    ) -> Result<Option<u64>> {
        let done = self.add(|h| {
            let mut settings = h.settings(0)?;
            if h.has_opened_with(name) || !set(&mut settings) {
                return Ok((Vec::new(), Ok(Done::default())));
            }
            let say = Say {
                name: name.into(),
                shown: Some(h.steps_on(0)),
                ..Say::default()
            };
            h.made(&Author::strehl(OPENING), &settings, &say)
        })?;
        Ok(done.lines.first().copied())
    }

    /// The settings that these steps give.
    pub fn given_by(&self, steps: &[u64]) -> Result<DevelopmentRecipe> {
        self.lay(steps).0.recipe()
    }

    /// The layers that the settings had when their history began.
    pub fn begun_with(&self) -> Vec<u64> {
        let by = Author::strehl(BEGUN_WITH);
        let theirs = self.lines.iter().filter(|l| l.is("step") && l.by == by);
        theirs.map(|l| l.n).collect()
    }

    /// Did Strehl ever set something of this name at an opening, taken back
    /// since or not? Then it is not done again.
    pub fn has_opened_with(&self, name: &str) -> bool {
        let mut lines = self.lines.iter();
        lines.any(|l| l.is("step") && l.by.is_opening() && l.name == name)
    }

    /// The steps whose settings the file held when it was last looked at.
    fn on_disk(&self) -> Vec<u64> {
        match self.file {
            OnDisk::After(n) => self.standing(0, n, &[]),
            _ => self.said(),
        }
    }

    /// The same by the lines alone.
    fn said(&self) -> Vec<u64> {
        let Some(line) = self.last_word_on_the_file() else {
            return Vec::new();
        };
        let found = line.by == Author::strehl(ANOTHER_BUILD);
        if !found && !line.is("saved") {
            return self.standing(0, line.pins[0][1], &[]);
        }
        let mut steps = self.pinned(line);
        steps.extend(line.is("step").then_some(line.n));
        steps
    }

    /// Settings that some build with this history saved, and nobody said so: it
    /// was stopped. The line after which they stood, looked for back to where the
    /// file was last spoken of.
    fn saved_after(&self, settings: &DevelopmentRecipe) -> Result<Option<u64>> {
        let spoken = self.last_word_on_the_file().map_or(0, |l| l.n);
        let moves = self.lines.iter().rev().take_while(|l| l.n >= spoken);
        for line in moves.filter(|l| l.is("step") || l.is("undo")).take(64) {
            let stood = self.lay(&self.standing(0, line.n, &[])).0;
            if stood
                .changes_but_layers(settings, self.last() + 1)?
                .is_empty()
            {
                return Ok(Some(line.n));
            }
        }
        Ok(None)
    }

    /// Take in the settings that lie on disk. If they are not the ones that lay
    /// there when this was last asked, a Strehl that keeps no history changed
    /// them, and what it changed becomes a step. Whose it is, nobody knows: only
    /// the person takes it back, and a limit holds for it.
    pub fn found(&mut self, settings: &DevelopmentRecipe) -> Result<Option<u64>> {
        self.found_by(|| Ok(settings.clone()))
    }

    /// The same, with the settings read under the history's lock. Read before
    /// it, they may be older than a save that another program has made since,
    /// and pass for a change back.
    pub fn found_by(
        &mut self,
        read: impl FnOnce() -> Result<DevelopmentRecipe>,
    ) -> Result<Option<u64>> {
        if self.read_only().is_some() {
            return Ok(None);
        }
        let mut file = OnDisk::AsSaid;
        let (mut lost, mut print) = (Vec::new(), String::new());
        let mut named = Vec::new();
        let done = self.add(|h| {
            let settings = &read()?;
            named = h.never_written_down(settings);
            let n = h.last() + 1;
            let mut over = h.on_disk();
            lost = h.lost_layers(settings)?;
            if !lost.is_empty() {
                print = hex(&Sha256::digest(serde_json::to_vec(settings)?));
            }
            // A Strehl that knows no layers leaves them out. That is no hand's word on
            // them, so they stay.
            let mut changes = h.lay(&over).0.changes_but_layers(settings, n)?;
            if changes.is_empty() {
                if h.file != OnDisk::Unknown {
                    file = h.file;
                }
                return Ok((Vec::new(), Ok(Done::default())));
            }
            let (now, _) = h.now(0);
            // It was written from here, and nobody said so.
            let here = match now.changes_but_layers(settings, n)?.as_slice() {
                [] => Some(h.last()),
                _ if h.file != OnDisk::Unknown => None, // it is known what lay there
                _ => h.saved_after(settings)?,
            };
            if let Some(n) = here {
                file = OnDisk::After(n);
                return Ok((Vec::new(), Ok(Done::default())));
            }
            // Another build changed what it found: that was what stands now, if
            // less is changed so, and else what was last said to be there.
            let since = now.changes_but_layers(settings, n)?;
            if since.len() < changes.len() {
                (over, changes) = (h.steps_on(0), since);
            }
            let line = h.found_line(&now, changes, &over)?;
            let done = Done {
                lines: vec![n],
                ..Done::default()
            };
            Ok((vec![line], Ok(done)))
        })?;
        self.file = file;
        self.say_that_layers_were_lost(&lost, &print);
        self.write_down(named);
        Ok(done.lines.first().copied())
    }

    /// The step that takes in what lies on disk: nobody can say whose it is. `over`: the
    /// steps that lay under it there.
    fn found_line(&self, now: &Settings, changes: Vec<Change>, over: &[u64]) -> Result<Line> {
        let mut next = now.clone();
        let mut line = Line::new(&Author::strehl(ANOTHER_BUILD), "step");
        line.kind = SETTINGS.into();
        line.name = "changed in another Strehl, nobody knows by whom".into();
        line.needs = needs(&changes);
        line.changes = changes;
        line.pins = self.ranges(over);
        for change in &mut line.changes {
            change.was = now.at(&change.at);
            next.apply(change);
        }
        let (old, new) = (now.recipe()?, next.recipe()?);
        line.marks = marks(&old, &new).iter().map(|m| m.word().into()).collect();
        Ok(line)
    }

    // ---- the files that a step names ----

    /// Keep a copy of a file under its fingerprint. The same file twice is one
    /// copy.
    pub fn freeze(&self, file: &Path) -> Result<Frozen> {
        std::fs::create_dir_all(&self.files)?;
        let mut from = File::open(file).with_context(|| format!("opening {}", file.display()))?;
        let part = self.files.join(format!(
            "{}-{}.part",
            std::process::id(),
            SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()
        ));
        let mut to = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&part)?;
        let copied = copy_and_hash(&mut from, &mut to).and_then(|got| {
            to.sync_all()?;
            Ok(got)
        });
        drop(to);
        let frozen = copied.and_then(|(sha256, bytes)| {
            let frozen = Frozen {
                name: file
                    .file_name()
                    .map(|n| n.to_string_lossy().into_owned())
                    .unwrap_or_default(),
                sha256,
                bytes,
            };
            if self.thawed(&frozen).is_err() {
                std::fs::rename(&part, self.files.join(&frozen.sha256))?;
            }
            Ok(frozen)
        });
        let _ = std::fs::remove_file(&part);
        frozen
    }

    /// The copy of a file that a step names, checked against its fingerprint.
    pub fn thawed(&self, frozen: &Frozen) -> Result<PathBuf> {
        let hex = |s: &str| s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit());
        ensure!(hex(&frozen.sha256), "this is no fingerprint");
        let path = self.files.join(&frozen.sha256);
        let mut file =
            File::open(&path).with_context(|| format!("the copy of {} is gone", frozen.name))?;
        let (hash, _) = copy_and_hash(&mut file, &mut std::io::sink())?;
        ensure!(
            hash == frozen.sha256,
            "the copy of {} is not as it was kept",
            frozen.name
        );
        Ok(path)
    }

    // ---- small parts ----

    fn branch_known(&self, on: u64) -> Result<()> {
        ensure!(
            on == 0 || self.line(on)?.is("branch"),
            "{on} is not a branch of this history"
        );
        Ok(())
    }

    fn added(&self, by: &Author, same: bool) -> Done {
        Done {
            author: by.name.clone(),
            lines: vec![self.last() + 1],
            same,
            ..Done::default()
        }
    }

    /// The same, with what this author had not seen.
    fn told(&self, by: &Author, on: u64, seen: (Option<u64>, &str)) -> Result<Done> {
        let seen = self.saw(seen.0, seen.1)?;
        Ok(Done {
            unseen: self.others(by, on, seen),
            ..self.added(by, true)
        })
    }

    fn other(&self, by: &Author, act: &str, what: &Other) -> Result<Line> {
        let mut line = Line::new(by, act);
        line.kind = checked(&what.kind, "a kind of step")?;
        ensure!(
            line.kind != SETTINGS || act == "try",
            "a step of the settings is made with the settings themselves"
        );
        ensure!(
            // A try of a layer has none in it, and changes nothing.
            !OWN_DOOR.contains(&&*line.kind) || (act == "try" && line.kind == LAYER),
            "a step of the kind \u{201c}{}\u{201d} is acted upon, so it has a call of its own that \
             checks it, and this is not that call",
            line.kind
        );
        line.what = (!what.what.is_null()).then(|| what.what.clone());
        for frozen in &what.files {
            self.thawed(frozen)?;
        }
        line.files = what.files.clone();
        if let Some(place) = &what.reaches {
            place.validate()?;
        }
        line.place = what.reaches.clone();
        line.marks = match what.marks.is_empty() {
            true => vec![Mark::NotDeclared.word().into()],
            false => what.marks.clone(),
        };
        Ok(line)
    }

    /// The name, the reason and the ties of a step.
    fn tell(&self, line: &mut Line, say: &Say) -> Result<()> {
        if !say.name.trim().is_empty() {
            line.name = checked(&say.name, "a step")?;
        }
        line.why = say.why.trim().into();
        line.on = say.on;
        if let Some(group) = say.group {
            let first = self.line(group)?;
            ensure!(
                first.is("step") && first.by == line.by && first.on == say.on,
                "{group} is not a step of yours here"
            );
            line.group = Some(first.group.unwrap_or(group));
        }
        if let Some(took) = say.took {
            ensure!(self.line(took)?.is("try"), "{took} is not a try");
            line.took = Some(took);
        }
        Ok(())
    }

    /// The refused step as a try, so that the next one can read what was said.
    fn refusal(&self, mut line: Line, why: Refusal) -> (Vec<Line>, Result<Done>) {
        if line.is("undo") {
            line.kind = "undo".into();
            line.what = Some(json!({"of": std::mem::take(&mut line.of)}));
        }
        line.act = "try".into();
        line.refused = why.why.clone();
        line.held = why.hold.map(|h| h.0);
        (vec![line], Err(why.into()))
    }

    /// What other hands did after `seen` and still counts.
    pub fn others(&self, by: &Author, on: u64, seen: u64) -> Vec<u64> {
        let standing: HashSet<u64> = self.steps_on(on).into_iter().collect();
        let counts = |l: &&Line| match l.act.as_str() {
            "step" => standing.contains(&l.n),
            "undo" => l.on == on && l.by.kind != Hand::Program,
            "hold" | "limit" => true,
            _ => false,
        };
        let later = self.lines.iter().filter(|l| l.n > seen && l.by != *by);
        later.filter(counts).map(|l| l.n).collect()
    }

    fn same_thing(&self, a: &Line, b: &Line) -> bool {
        a.changes
            .iter()
            .any(|x| b.changes.iter().any(|y| overlap(&x.at, &y.at)))
    }
}

impl Settings {
    fn print(&self) -> Result<String> {
        Ok(print(&serde_json::to_vec(&whole_settings(
            &self.recipe()?,
        )?)?))
    }
}

/// The SHA-256 of what was copied, and its bytes.
fn copy_and_hash(from: &mut impl Read, to: &mut impl Write) -> Result<(String, u64)> {
    let (mut hash, mut bytes) = (Sha256::new(), 0);
    let mut block = vec![0u8; 1 << 20];
    loop {
        let read = from.read(&mut block)?;
        if read == 0 {
            break;
        }
        hash.update(&block[..read]);
        to.write_all(&block[..read])?;
        bytes += read as u64;
    }
    let hash = hash.finalize();
    Ok((hash.iter().map(|b| format!("{b:02x}")).collect(), bytes))
}

fn whole(file: &mut File) -> Result<Vec<u8>> {
    let bytes = file.metadata()?.len();
    ensure!(
        bytes <= MAX_BYTES,
        "this photograph's history is over 512 MB"
    );
    let mut all = Vec::with_capacity(bytes as usize);
    file.read_to_end(&mut all)?;
    Ok(all)
}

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
//! Nothing here reads or writes the settings file, and nothing changes a pixel.
use crate::DevelopmentRecipe;
use anyhow::{Context, Result, bail, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::{BTreeSet, HashSet};
use std::fs::{File, OpenOptions, TryLockError};
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

#[path = "history-door.rs"]
mod door;
#[path = "history-place.rs"]
mod place;
#[path = "history-settings.rs"]
mod settings;
#[cfg(test)]
#[path = "history-tests.rs"]
mod tests;

pub use door::{history_answer, read_settings};
pub use place::{GRID, Mark, Place};
pub use settings::{Change, settings_from, whole_settings};

use place::{Reach, marks, reach};
use settings::{Settings, names, overlap};

/// The format of the file. A line that only a later build understands names a
/// higher one in `needs`.
pub const HISTORY_FORMAT: u32 = 1;
const MAX_BYTES: u64 = 512 * 1024 * 1024;
const MAX_LINE: usize = 16 * 1024 * 1024;
/// How far back a photograph's settings are looked for among earlier states.
const LOOK_BACK: u64 = 400;
/// Names that would read as another hand, or as all of one kind.
const TAKEN: [&str; 6] = ["agent", "person", "the person", "you", "program", "strehl"];
/// A step of Develop's own settings. Every other kind is somebody else's to run.
const SETTINGS: &str = "settings";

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

    fn is_agent(&self) -> bool {
        self.kind == Hand::Agent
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

/// One line. `act` says what it is: `begin`, `step`, `undo`, `keep`, `hold`,
/// `limit`, `try` or `branch`; the rest is there where that needs it.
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
    /// `keep`: the steps that were on, as ranges, both ends in. A step that was
    /// found on disk: the steps that lay under it there.
    #[serde(default, skip_serializing_if = "none")]
    pub pins: Vec<[u64; 2]>,
    /// `keep`: a fingerprint of the settings those steps gave.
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
    /// A try that was refused: what was said.
    #[serde(default, skip_serializing_if = "none")]
    pub refused: String,
    /// A fingerprint of the line before, so that a changed line shows.
    #[serde(default, skip_serializing_if = "none")]
    pub prev: String,
}

const ACTS: [&str; 8] = [
    "begin", "step", "undo", "keep", "hold", "limit", "try", "branch",
];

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
            refused: String::new(),
            prev: String::new(),
        }
    }

    fn is(&self, act: &str) -> bool {
        self.act == act
    }

    /// The line in a few words, for a list.
    pub fn words(&self) -> String {
        let called = if self.name.is_empty() {
            String::new()
        } else {
            format!("\u{201c}{}\u{201d}", self.name)
        };
        match self.act.as_str() {
            "step" | "try" => {
                let what = if !self.changes.is_empty() {
                    changes_in_words(&self.changes)
                } else {
                    let what = self.what.as_ref().map(short).unwrap_or_default();
                    [self.kind.clone(), what].join(" ").trim().to_owned()
                };
                if called.is_empty() {
                    what
                } else {
                    format!("{called}: {what}")
                }
            }
            "undo" => format!("took back {}", listed(&self.of)),
            "keep" => format!("kept the version {called}"),
            "hold" if self.of.is_empty() => format!("holds a place {called}").trim().to_owned(),
            "hold" => format!("holds {}", listed(&self.of)),
            "limit" => format!(
                "only {}{}",
                self.only,
                if self.place.is_some() {
                    ", in one place"
                } else {
                    ""
                }
            ),
            "branch" => format!("began again from {called}"),
            _ => "the history begins".into(),
        }
    }
}

fn listed(numbers: &[u64]) -> String {
    let shown: Vec<String> = numbers.iter().take(12).map(u64::to_string).collect();
    let more = match numbers.len().saturating_sub(12) {
        0 => String::new(),
        n => format!(" and {n} more"),
    };
    format!("{}{more}", shown.join(", "))
}

fn short(value: &Value) -> String {
    let text = match value {
        Value::Object(all) => {
            let parts = all.iter().map(|(k, v)| match v {
                Value::String(v) => format!("{k} {v}"),
                v => format!("{k} {v}"),
            });
            parts.collect::<Vec<_>>().join(", ")
        }
        Value::String(text) => text.clone(),
        other => other.to_string(),
    };
    if text.chars().count() > 160 {
        text.chars().take(157).chain("...".chars()).collect()
    } else {
        text
    }
}

fn changes_in_words(changes: &[Change]) -> String {
    let side = |v: &Option<Value>| match v {
        Some(Value::Number(n)) => n.to_string(),
        Some(Value::Bool(on)) => if *on { "on" } else { "off" }.into(),
        Some(Value::String(text)) => format!("\u{201c}{text}\u{201d}"),
        Some(_) => "set".into(),
        None => "none".to_owned(),
    };
    let mut said = Vec::new();
    for change in changes.iter().take(8) {
        let names = names(&change.at);
        let last = names.last().map_or("", String::as_str).replace('_', " ");
        let thing = match names[0].as_str() {
            "regions" => "region",
            "heals" => "cover",
            "ground_spots" => "cleared dot",
            "spatial" => "local treatment",
            "key_areas" => "key area",
            _ => "",
        };
        said.push(match (thing, names.len(), &change.was, &change.now) {
            ("", ..) => format!("{last} {} (was {})", side(&change.now), side(&change.was)),
            (_, 1, ..) => format!("order of the {thing}s"),
            (_, 2, None, _) => format!("new {thing} {}", names[1]),
            (_, 2, _, None) => format!("{thing} {} taken away", names[1]),
            (_, 2, ..) => format!("{thing} {} made anew", names[1]),
            _ => format!(
                "{thing} {}: {last} {} (was {})",
                names[1],
                side(&change.now),
                side(&change.was)
            ),
        });
    }
    if changes.len() > 8 {
        said.push(format!("and {} more", changes.len() - 8));
    }
    said.join("; ")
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
    /// Steps by others that this author had not seen.
    pub unseen: Vec<u64>,
    /// The new step is switched off, and why.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub aside: Option<String>,
    /// The settings are the same as before.
    pub same: bool,
}

/// Lines to add, and what to say once they are on disk: a refusal is kept too.
type Made = Result<(Vec<Line>, Result<Done>)>;

#[derive(Debug)]
pub struct History {
    path: PathBuf,
    files: PathBuf,
    lines: Vec<Line>,
    /// Each line's own text, as a fingerprint.
    prints: Vec<String>,
    base: Settings,
    read_only: Option<String>,
    torn: usize,
}

fn print(text: &[u8]) -> String {
    let hash = Sha256::digest(text);
    hash[..8].iter().map(|b| format!("{b:02x}")).collect()
}

fn checked(name: &str, what: &str) -> Result<String> {
    let name = name.trim();
    ensure!(
        !name.is_empty() && name.chars().count() <= 120 && !name.chars().any(char::is_control),
        "{what} needs a name of 1 to 120 characters, on one line"
    );
    Ok(name.to_owned())
}

fn locked<T>(file: &File, lock: impl Fn(&File) -> Result<T, TryLockError>) -> Result<T> {
    let begun = Instant::now();
    loop {
        match lock(file) {
            Ok(got) => return Ok(got),
            Err(TryLockError::Error(error)) => return Err(error).context("locking the history"),
            Err(TryLockError::WouldBlock) => ensure!(
                begun.elapsed() < Duration::from_secs(20),
                "another program has held this photograph's history for 20 seconds. Nothing was \
                 written; try again"
            ),
        }
        std::thread::sleep(Duration::from_millis(5));
    }
}

impl History {
    /// The history beside `edits`, or `None` when there is none yet.
    pub fn open(edits: &Path) -> Result<Option<Self>> {
        let path = history_path(edits);
        let mut file = match File::open(&path) {
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            other => other.with_context(|| format!("opening {}", path.display()))?,
        };
        locked(&file, File::try_lock_shared)?;
        let bytes = whole(&mut file)?;
        let history = Self::read(&path, &history_files_path(edits), &bytes);
        Ok((!history.lines.is_empty() || history.read_only.is_some()).then_some(history))
    }

    /// The history beside `edits`, begun with these settings if there is none.
    pub fn begin(edits: &Path, settings: &DevelopmentRecipe) -> Result<Self> {
        if let Some(history) = Self::open(edits)? {
            return Ok(history);
        }
        let mut line = Line::new(&Author::strehl("begin"), "begin");
        line.needs = Some(HISTORY_FORMAT);
        settings.validate()?;
        line.settings = Some(whole_settings(settings)?);
        // Another program may begin it at the same moment: the first one wins.
        let path = history_path(edits);
        OpenOptions::new()
            .create(true)
            .append(true)
            .open(&path)
            .with_context(|| format!("beginning {}", path.display()))?;
        let mut history = Self::read(&path, &history_files_path(edits), b"");
        history.add(|now| {
            let lines = if now.lines.is_empty() {
                vec![line]
            } else {
                Vec::new()
            };
            Ok((lines, Ok(Done::default())))
        })?;
        Ok(history)
    }

    /// Read a file. What cannot be trusted makes the history read only; nothing
    /// is ever written over it.
    fn read(path: &Path, files: &Path, bytes: &[u8]) -> Self {
        let mut history = Self {
            path: path.into(),
            files: files.into(),
            lines: Vec::new(),
            prints: Vec::new(),
            base: Settings::default(),
            read_only: None,
            torn: 0,
        };
        for text in bytes.split(|b| *b == b'\n') {
            // A power cut may leave zeros where the text should be.
            let zeros = text.iter().rev().take_while(|b| **b == 0).count();
            let text = text[..text.len() - zeros].trim_ascii();
            if text.is_empty() {
                history.torn += usize::from(zeros > 0);
                continue;
            }
            let taken = match serde_json::from_slice::<Line>(text) {
                Ok(line) => history.take_in(line, text),
                // A line that a power cut left unfinished: nobody was told that
                // it was written, and the next one bears its number.
                Err(_) if cut_short(text, history.lines.len()) => {
                    history.torn += 1;
                    continue;
                }
                Err(_) => Err(anyhow::anyhow!(
                    "line {} is not one that this Strehl knows",
                    history.lines.len()
                )),
            };
            if let Err(why) = taken {
                history.read_only = Some(format!(
                    "This photograph's history can be read and not added to: {why:#}. The file is \
                     kept as it is"
                ));
                break;
            }
        }
        history
    }

    fn take_in(&mut self, line: Line, text: &[u8]) -> Result<()> {
        let n = line.n;
        ensure!(
            line.needs.is_none_or(|f| f <= HISTORY_FORMAT) && ACTS.contains(&line.act.as_str()),
            "a newer Strehl wrote line {n}"
        );
        let next = self.lines.len() as u64;
        ensure!(n <= next, "line {next} is missing");
        ensure!(n == next, "two lines have the number {n}");
        ensure!(
            self.prints.last().is_none_or(|print| *print == line.prev),
            "line {} is not as it was written",
            next.saturating_sub(1)
        );
        if n == 0 {
            let settings = line.settings.as_ref();
            let settings = settings.context("the settings it began with are missing")?;
            let settings = settings_from(settings).context("the settings it began with")?;
            self.base = Settings::begin(&settings)?;
        }
        self.lines.push(line);
        self.prints.push(print(text));
        Ok(())
    }

    /// Add lines, under a lock and after reading what others added.
    fn add(&mut self, make: impl FnOnce(&Self) -> Made) -> Result<Done> {
        let mut file = OpenOptions::new()
            .read(true)
            .write(true)
            .open(&self.path)
            .with_context(|| format!("opening {}", self.path.display()))?;
        locked(&file, File::try_lock)?;
        let bytes = whole(&mut file)?;
        *self = Self::read(&self.path, &self.files, &bytes);
        if let Some(why) = &self.read_only {
            bail!("{why}");
        }
        let (lines, done) = make(self)?;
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
        for mut line in lines {
            line.n = self.lines.len() as u64;
            line.at = at;
            line.prev = self.prints.last().cloned().unwrap_or_default();
            let one = serde_json::to_vec(&line)?;
            ensure!(
                one.len() <= MAX_LINE,
                "this step is too large for the history"
            );
            text.extend_from_slice(&one);
            text.push(b'\n');
            self.take_in(line, &one)?;
        }
        let written = file
            .seek(SeekFrom::End(0))
            .and_then(|_| file.write_all(&text))
            .and_then(|()| file.sync_data());
        if let Err(error) = written {
            // Only what this call had begun to write goes.
            let _ = file.set_len(bytes.len() as u64);
            *self = Self::read(&self.path, &self.files, &bytes);
            return Err(error).context("writing the history");
        }
        done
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
        self.read_only.as_deref()
    }

    /// The number of the last line.
    pub fn last(&self) -> u64 {
        (self.lines.len() as u64).saturating_sub(1)
    }

    fn line(&self, n: u64) -> Result<&Line> {
        self.lines
            .get(n as usize)
            .with_context(|| format!("there is no line {n}. The last is {}", self.last()))
    }

    /// The lines that an undo which is itself on takes back: on one branch, or
    /// on all of them for what belongs to none (a hold, a limit, a try).
    fn off(&self, on: Option<u64>, upto: u64, more: &[u64]) -> HashSet<u64> {
        let mut off: HashSet<u64> = more.iter().copied().collect();
        for line in self.lines.iter().rev() {
            if line.n <= upto
                && line.is("undo")
                && on.is_none_or(|on| line.on == on)
                && !off.contains(&line.n)
            {
                off.extend(&line.of);
            }
        }
        off
    }

    fn pinned(line: &Line) -> impl Iterator<Item = u64> {
        line.pins.iter().flat_map(|[a, b]| *a..=*b)
    }

    /// The steps that are on, in order. `more` are taken back besides.
    fn standing(&self, on: u64, upto: u64, more: &[u64]) -> Vec<u64> {
        let off = self.off(Some(on), upto, more);
        let mut steps: BTreeSet<u64> = self
            .lines
            .iter()
            .filter(|l| l.is("step") && l.on == on && l.n <= upto)
            .map(|l| l.n)
            .collect();
        let version = self.lines.get(on as usize).and_then(|l| l.from);
        if let Some(line) = version.and_then(|n| self.lines.get(n as usize)) {
            steps.extend(Self::pinned(line));
        }
        steps.into_iter().filter(|n| !off.contains(n)).collect()
    }

    /// The settings that these steps give, and which of them have nothing to
    /// act on.
    fn lay(&self, steps: &[u64]) -> (Settings, Vec<u64>) {
        let mut settings = self.base.clone();
        let mut waits = Vec::new();
        for n in steps {
            let mut acted = true;
            for change in &self.lines[*n as usize].changes {
                acted &= settings.apply(change);
            }
            if !acted {
                waits.push(*n);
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

    /// The settings as they stand.
    pub fn settings(&self, on: u64) -> Result<DevelopmentRecipe> {
        self.now(on).0.recipe()
    }

    /// The settings that an agent may offer or export: as they stand, without
    /// its steps beyond the person's limits. And the numbers of those.
    pub fn offered(&self, on: u64) -> Result<(DevelopmentRecipe, Vec<u64>)> {
        let off = self.off(None, u64::MAX, &[]);
        let limits: Vec<(Mark, Option<place::Cells>)> = self
            .lines
            .iter()
            .filter(|l| l.is("limit") && !off.contains(&l.n))
            .map(|l| (Mark::of(&l.only), l.place.as_ref().map(Place::cells)))
            .collect();
        let steps = self.steps_on(on);
        let mut beyond = Vec::new();
        let mut settings = self.base.clone();
        for n in &steps {
            let line = &self.lines[*n as usize];
            let before = settings.clone();
            line.changes.iter().for_each(|c| {
                settings.apply(c);
            });
            let mark = line.marks.iter().map(|m| Mark::of(m)).max();
            let undeclared = (line.kind != SETTINGS).then_some(Mark::NotDeclared);
            let Some(mark) = mark.or(undeclared).filter(|_| line.by.is_agent()) else {
                continue;
            };
            let mut over = false;
            for (only, place) in &limits {
                over |= mark > *only
                    && match place {
                        None => true,
                        Some(place) => match self.reach_of(line, &before, &settings) {
                            Some(reach) => reach.touches(place),
                            None => true,
                        },
                    };
            }
            if over {
                beyond.push(*n);
            }
        }
        let within: Vec<u64> = steps.into_iter().filter(|n| !beyond.contains(n)).collect();
        Ok((self.lay(&within).0.recipe()?, beyond))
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
    ) -> Result<Option<String>> {
        let off = self.off(None, u64::MAX, &[]);
        let holds = self
            .lines
            .iter()
            .filter(|l| l.is("hold") && !off.contains(&l.n));
        reaches.push(reach(&before.0.recipe()?, &after.0.recipe()?));
        for hold in holds {
            let whose = hold.by.words();
            let called = if hold.name.is_empty() {
                String::new()
            } else {
                format!(", \u{201c}{}\u{201d}", hold.name)
            };
            if let Some(place) = &hold.place {
                let place = place.cells();
                if reaches.iter().any(|far| far.touches(&place)) {
                    let all = if reaches.contains(&Reach::Everywhere) {
                        "This changes the whole picture, and in it"
                    } else {
                        "This reaches into"
                    };
                    return Ok(Some(format!(
                        "{all} a place that {whose} holds (line {}{called}). A region that leaves \
                         the place out can do it for the rest; or ask to let go of it",
                        hold.n
                    )));
                }
            }
            for n in hold.of.iter().filter(|n| before.1.contains(n)) {
                let moved = self.lines[*n as usize]
                    .changes
                    .iter()
                    .any(|c| before.0.at(&c.at) != after.0.at(&c.at));
                if moved || !after.1.contains(n) {
                    return Ok(Some(format!(
                        "Step {n} is held by {whose} (line {}{called}): no agent takes it back or \
                         writes over it",
                        hold.n
                    )));
                }
            }
        }
        Ok(None)
    }

    // ---- what can be done ----

    /// One step of Develop's settings: from what its author last saw to `after`.
    pub fn step(&mut self, by: &Author, after: &DevelopmentRecipe, say: &Say) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            let seen = say.seen.unwrap_or(u64::MAX).min(h.last());
            let (saw, _) = h.lay(&h.standing(say.on, seen, &[]));
            let mut line = Line::new(&by, "step");
            line.kind = SETTINGS.into();
            line.changes = saw.changes_to(after, h.last() + 1)?;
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
            // The other hand was here first, and this one had not seen it.
            let first = by.is_agent().then(|| {
                let clash = |n: &&u64| {
                    let other = &h.lines[**n as usize];
                    **n > seen && !other.by.is_agent() && h.same_thing(other, &line)
                };
                on.iter().find(clash).copied()
            });
            if let Some(first) = first.flatten() {
                let why = format!(
                    "the person changed the same thing at step {first}, after you last looked. \
                     Their step stands; look at it, and make yours again if it is still wanted"
                );
                line.marks = Vec::new();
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
            let new =
                new.context("with what others changed meanwhile, these settings do not fit")?;
            line.marks = marks(&old, &new).iter().map(|m| m.word().into()).collect();
            if by.is_agent()
                && let Some(why) = h.held((&now, &on), (&next, &on), Vec::new())?
            {
                return Ok(h.refusal(line, why));
            }
            done.lines = vec![h.last() + 1];
            done.waits = waited;
            if !acted {
                done.waits.push(h.last() + 1);
            }
            done.same = old == new;
            Ok((vec![line], Ok(done)))
        })
    }

    /// A step that the settings do not hold: the history keeps it and its
    /// switch.
    pub fn record(&mut self, by: &Author, what: &Other, say: &Say) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            let mut line = h.other(&by, "step", what)?;
            h.tell(&mut line, say)?;
            let seen = say.seen.unwrap_or(u64::MAX).min(h.last());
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
                Ok(Done {
                    author: by.name,
                    lines: vec![h.last() + 1],
                    same: true,
                    ..Done::default()
                }),
            ))
        })
    }

    /// Take steps back. An undo is a line of its own: taking it back in turn
    /// brings the steps again.
    pub fn undo(&mut self, by: &Author, take: &Take) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(take.on)?;
            let of = h.meant(&by, take)?;
            h.taken_back(by, of, take)
        })
    }

    /// Take back the author's last undo, while they have made no step since.
    pub fn redo(&mut self, by: &Author, on: u64) -> Result<Done> {
        self.add(|h| {
            let by = h.signed(by)?;
            h.branch_known(on)?;
            let off = h.off(Some(on), u64::MAX, &[]);
            let mine = |l: &&Line| l.on == on && by.owns(&l.by) && l.by.kind != Hand::Program;
            let last = h
                .lines
                .iter()
                .rev()
                .filter(mine)
                .take_while(|l| !l.is("step"))
                .find(|l| {
                    let step = |n: &u64| h.lines[*n as usize].is("step");
                    l.is("undo") && !off.contains(&l.n) && l.of.iter().any(step)
                });
            let last = last.context("There is no undo of yours to take back")?;
            let take = Take {
                on,
                ..Take::default()
            };
            h.taken_back(by.clone(), vec![last.n], &take)
        })
    }

    fn taken_back(&self, by: Author, of: Vec<u64>, take: &Take) -> Made {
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
            let silenced: Vec<u64> = waits
                .iter()
                .copied()
                .filter(|n| !waited.contains(n) && !self.lines[*n as usize].by.is_agent())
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
                .map(|n| &self.lines[*n as usize])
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
        let done = Done {
            author: by.name,
            lines: vec![self.last() + 1],
            took: of,
            waits,
            same: was == now,
            ..Done::default()
        };
        Ok((vec![line], Ok(done)))
    }

    /// The lines that an undo names, once it is clear that its author may.
    fn meant(&self, by: &Author, take: &Take) -> Result<Vec<u64>> {
        let on = self.standing(take.on, u64::MAX, &[]);
        let step = |n: u64| &self.lines[n as usize];
        if let Some(n) = take.number {
            return self.meant_one(by, n, take, &on);
        }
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
                    .filter(|n| by.owns(&step(*n).by))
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
            line.pins = ranges(&steps);
            Ok((vec![line], Ok(h.added(&by, true))))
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
        let line = self.version_line(name)?;
        let steps: Vec<u64> = Self::pinned(line).collect();
        let (settings, _) = self.lay(&steps);
        ensure!(
            settings.print()? == line.state,
            "the version \u{201c}{name}\u{201d} no longer gives the settings that were kept"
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
            Ok((vec![line], Ok(h.added(&by, true))))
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
            let mut done = h.added(&by, true);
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
            Ok((vec![line], Ok(h.added(&by, true))))
        })
    }

    /// Take in settings that lie on disk. If a Strehl that keeps no history
    /// changed them, that change becomes a step and belongs to the person.
    /// Settings that the history has passed through are only behind, and stay
    /// as they are.
    pub fn found(&mut self, settings: &DevelopmentRecipe) -> Result<Option<u64>> {
        let done = self.add(|h| {
            let n = h.last() + 1;
            let mut nearest: Option<(Vec<Change>, Vec<u64>)> = None;
            let last = h.last();
            let versions = h.lines.iter().filter(|l| l.is("keep"));
            let versions = versions.map(|l| Self::pinned(l).collect::<Vec<u64>>());
            // What lay there when this was last asked: it may lack steps that were
            // made here since, and so be no state that the history was ever in.
            let lay = h
                .lines
                .iter()
                .rfind(|l| l.is("step") && l.by.kind == Hand::Program)
                .map(|l| Self::pinned(l).chain([l.n]).collect());
            let earlier = (last.saturating_sub(LOOK_BACK)..=last)
                .rev()
                .map(|k| h.standing(0, k, &[]));
            let first = [lay.unwrap_or_default()].into_iter();
            for steps in first.chain(earlier).chain(versions) {
                let changes = h.lay(&steps).0.changes_to(settings, n)?;
                if changes.is_empty() {
                    return Ok((Vec::new(), Ok(Done::default())));
                }
                if nearest.as_ref().is_none_or(|n| changes.len() < n.0.len()) {
                    nearest = Some((changes, steps));
                }
            }
            let (changes, over) = nearest.unwrap_or_default();
            let (now, _) = h.now(0);
            let mut next = now.clone();
            let mut line = Line::new(&Author::strehl("a build without a history"), "step");
            line.kind = SETTINGS.into();
            line.name = "changed in another Strehl".into();
            line.changes = changes;
            line.pins = ranges(&over);
            for change in &mut line.changes {
                change.was = now.at(&change.at);
                next.apply(change);
            }
            let (old, new) = (now.recipe()?, next.recipe()?);
            line.marks = marks(&old, &new).iter().map(|m| m.word().into()).collect();
            Ok((
                vec![line],
                Ok(Done {
                    lines: vec![n],
                    ..Done::default()
                }),
            ))
        })?;
        Ok(done.lines.first().copied())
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

    fn other(&self, by: &Author, act: &str, what: &Other) -> Result<Line> {
        let mut line = Line::new(by, act);
        line.kind = checked(&what.kind, "a kind of step")?;
        ensure!(
            line.kind != SETTINGS || act == "try",
            "a step of the settings is made with the settings themselves"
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
    fn refusal(&self, mut line: Line, why: String) -> (Vec<Line>, Result<Done>) {
        if line.is("undo") {
            line.kind = "undo".into();
            line.what = Some(json!({"of": std::mem::take(&mut line.of)}));
        }
        line.act = "try".into();
        line.refused = why.clone();
        (vec![line], Err(anyhow::anyhow!("{why}")))
    }

    /// Steps that are on, by other hands, after `seen`.
    fn others(&self, by: &Author, on: u64, seen: u64) -> Vec<u64> {
        self.steps_on(on)
            .into_iter()
            .filter(|n| *n > seen && self.lines[*n as usize].by != *by)
            .collect()
    }

    fn same_thing(&self, a: &Line, b: &Line) -> bool {
        a.changes
            .iter()
            .any(|x| b.changes.iter().any(|y| overlap(&x.at, &y.at)))
    }

    /// The history as one value: each line with its words and its state, the
    /// versions, what is held, the limits.
    pub fn report(&self, on: u64) -> Result<Value> {
        self.branch_known(on)?;
        let standing = self.steps_on(on);
        let (_, waits) = self.lay(&standing);
        let beyond = self.offered(on).map(|o| o.1).unwrap_or_default();
        let everywhere = self.off(None, u64::MAX, &[]);
        let here = self.off(Some(on), u64::MAX, &[]);
        // The undo that keeps a line off.
        let taker = |n: u64, on: Option<u64>, off: &HashSet<u64>| {
            self.lines.iter().rev().find(|l| {
                l.is("undo")
                    && on.is_none_or(|on| l.on == on)
                    && !off.contains(&l.n)
                    && l.of.contains(&n)
            })
        };
        let lines: Vec<Value> = self
            .lines
            .iter()
            .map(|line| {
                let n = line.n;
                let undone = |l: Option<&Line>, word: &str| match l {
                    Some(l) => json!({"state": word, "by_line": l.n, "by": l.by, "why": l.why}),
                    None => json!({"state": word}),
                };
                let state = match line.act.as_str() {
                    "step" if standing.contains(&n) && waits.contains(&n) => {
                        json!({"state": "waits", "why": "what it changes is not there"})
                    }
                    "step" if standing.contains(&n) => json!({"state": "on"}),
                    "step" if line.on != on && taker(n, Some(on), &here).is_none() => {
                        json!({"state": "on another branch"})
                    }
                    "step" => undone(taker(n, Some(on), &here), "off"),
                    "try" if !line.refused.is_empty() => {
                        json!({"state": "refused", "why": line.refused})
                    }
                    "try" => {
                        let took = self.lines.iter().find(|l| l.took == Some(n));
                        match (taker(n, None, &everywhere), took) {
                            (Some(l), _) => undone(Some(l), "dropped"),
                            (None, Some(l)) => json!({"state": "taken", "by_line": l.n}),
                            (None, None) => json!({"state": "open"}),
                        }
                    }
                    "undo" => {
                        let off = self.off(Some(line.on), u64::MAX, &[]);
                        match off.contains(&n) {
                            true => undone(taker(n, Some(line.on), &off), "taken back"),
                            false => json!({"state": "on"}),
                        }
                    }
                    "hold" | "limit" if everywhere.contains(&n) => {
                        undone(taker(n, None, &everywhere), "lifted")
                    }
                    _ => json!({"state": "on"}),
                };
                let mut out = json!({
                    "n": n, "at": line.at, "by": line.by, "do": line.act, "says": line.words(),
                    "is": state,
                });
                let all = serde_json::to_value(line)?;
                for key in [
                    "name", "why", "kind", "what", "changes", "files", "marks", "of", "only",
                    "place", "group", "took", "on",
                ] {
                    if let Some(value) = all.get(key) {
                        out[key] = value.clone();
                    }
                }
                if beyond.contains(&n) {
                    out["beyond_the_limit"] = true.into();
                }
                Ok(out)
            })
            .collect::<Result<_>>()?;
        Ok(json!({
            "file": self.path, "last": self.last(), "on": on, "read_only": self.read_only,
            "torn": self.torn, "steps_on": standing, "waits": waits, "beyond": beyond,
            "lines": lines,
        }))
    }
}

impl Settings {
    fn print(&self) -> Result<String> {
        Ok(print(&serde_json::to_vec(&whole_settings(
            &self.recipe()?,
        )?)?))
    }
}

/// The beginning of line `n` and no more: not a whole line in another form.
fn cut_short(text: &[u8], n: usize) -> bool {
    let begins = format!("{{\"n\":{n},");
    let begins = begins.as_bytes();
    let shared = text.len().min(begins.len());
    text[..shared] == begins[..shared] && serde_json::from_slice::<Value>(text).is_err()
}

fn ranges(steps: &[u64]) -> Vec<[u64; 2]> {
    let mut out: Vec<[u64; 2]> = Vec::new();
    for n in steps {
        match out.last_mut() {
            Some([_, end]) if *end + 1 == *n => *end = *n,
            _ => out.push([*n, *n]),
        }
    }
    out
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

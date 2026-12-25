//! The open photograph's history on disk (build step P2 of the agent toolbox,
//! part b): the same file that the bench reads and writes, through the same
//! model, `strehl_edit::history`. Only with `STREHL_EDIT_HISTORY=on`; without it
//! nothing here opens, begins or writes a history.
//!
//! One thread for each open photograph does all work on the file, in the order
//! in which it was asked: a step, an undo, the save of the settings and the line
//! that says so. The window never waits for it, but for an agent's command, which
//! has to be told of a refusal.
//!
//! The window may show less than the file holds: an agent adds a step through
//! the bench while a hand is at a slider. So the thread keeps the steps that the
//! shown settings were laid from, and a hand's step is the difference to those.
use super::*;
use std::sync::OnceLock;
use std::sync::mpsc::{self, Receiver, RecvTimeoutError, Sender};
use strehl_edit::history::{
    Author, Done, History, LookAgain, Say, Take, history_path, read_settings,
};

/// The setting. It is read once, when the desktop starts, and is no control and
/// no default (rule 51: its smoothness is not measured yet).
pub(crate) const SETTING: &str = "STREHL_EDIT_HISTORY";
/// The step that Strehl signs when the opening seeds the ground's key.
const KEY: &str = "the ground's black key";
/// Why a photograph has no history here while one of its files is held.
pub(super) const UNREAD: &str = "One of the files beside this photograph could not be used, so its \
     history is left alone until that is mended";
const NOTHING_YET: &str = "Nobody has made a step on this photograph yet";
/// How often the file is looked at for what other hands added.
const LOOK: Duration = Duration::from_secs(1);
/// How long an agent's command waits for its answer.
pub(crate) const AGENT_WAITS: Duration = Duration::from_secs(2);
/// How long a photograph that is closed waits: longer than the model waits for
/// another program's lock.
const CLOSE_WAITS: Duration = Duration::from_secs(25);

pub(crate) fn switched_on() -> bool {
    std::env::var(SETTING).is_ok_and(|v| v.trim().eq_ignore_ascii_case("on"))
}

fn the_person() -> Author {
    Author::person("the person")
}

/// Whose hand a change is, when it is not the person's at the window.
#[derive(Clone, Debug)]
pub(crate) struct Signer {
    pub author: Author,
    pub why: String,
}

/// One step as the list shows it.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Row {
    pub n: u64,
    /// Seconds since 1970.
    pub at: u64,
    pub who: String,
    pub agent: bool,
    pub says: String,
    pub why: String,
    pub on: bool,
    /// On, and what it changes is not there.
    pub waits: bool,
    /// Its work is done by the merge: its switch changes the settings only.
    pub in_merge: bool,
    /// Who took it back and why, when it is off.
    pub off_by: String,
    /// The undo to take back, which switches it on again.
    pub undo: Option<u64>,
}

/// The photograph as the history has it.
#[derive(Debug)]
pub(crate) struct Stand {
    settings: DevelopmentRecipe,
    /// The steps that `settings` were laid from, and the last line.
    steps: Vec<u64>,
    last: (u64, String),
    /// What the keys would take back.
    undo: Option<u64>,
    redo: Option<u64>,
    pub rows: Vec<Row>,
    /// What somebody did to the file by hand.
    pub noticed: Vec<String>,
    /// Steps beyond a limit of the person's: no agent exports them.
    pub beyond: Vec<u64>,
}

enum Ask {
    Step {
        after: Box<DevelopmentRecipe>,
        signer: Option<Signer>,
        name: String,
    },
    /// The author's own last step, or the line of this number.
    Undo {
        signer: Option<Signer>,
        number: Option<u64>,
    },
    Redo {
        signer: Option<Signer>,
    },
    Save {
        recipe: Box<DevelopmentRecipe>,
        answer: Sender<Result<(), String>>,
    },
    /// The window shows this now. It is no question: nothing answers it.
    Shown(Arc<Stand>),
}

enum Told {
    Stands(Arc<Stand>),
    /// Nothing was done, and why; and what stands, to which the window goes back.
    Refused(Option<Arc<Stand>>, String),
    /// A save, of a photograph without a history.
    Nothing,
    /// Nothing was changed on the picture, or not all, and why.
    Note(String),
    /// The history can be used no more: undo is the list in memory again.
    Closed(String),
}

/// What the opening found.
pub(crate) enum Opened {
    With(Box<Start>),
    /// There is a history, and it is not used: why.
    Without(String),
}

/// What the thread begins with.
pub(crate) struct Start {
    edits: PathBuf,
    /// The settings that a new history begins with, or that Strehl's step at the
    /// opening gives.
    opened: DevelopmentRecipe,
    /// The opening seeded the ground's key, and no line says so yet.
    seeded: bool,
    /// The window shows that key, and no line that it was shown gives it.
    unwritten: bool,
    stand: Option<Arc<Stand>>,
}

/// Look for a history while the photograph is loaded. `recipe` are the settings
/// of its files, with the key that this opening seeded, if it did; they become
/// what the history says.
pub(super) fn opening(
    edits: &Path,
    on_disk: bool,
    seeded: bool,
    recipe: &mut DevelopmentRecipe,
) -> Opened {
    match look_in(edits, on_disk, seeded, recipe) {
        Ok(opened) => opened,
        Err(error) => Opened::Without(format!("{error:#}")),
    }
}

fn look_in(
    edits: &Path,
    on_disk: bool,
    seeded: bool,
    recipe: &mut DevelopmentRecipe,
) -> anyhow::Result<Opened> {
    let mut start = Start {
        edits: edits.into(),
        opened: recipe.clone(),
        seeded,
        unwritten: seeded,
        stand: None,
    };
    let Some(mut history) = History::open(edits)? else {
        return Ok(Opened::With(Box::new(start)));
    };
    if let Some(why) = history.read_only() {
        return Ok(Opened::Without(why.to_owned()));
    }
    let now = history.settings(0)?;
    if on_disk {
        // Without the key that nobody has written down yet. A history that holds
        // one was begun by a window that closed before it saved.
        history.found_by(|| {
            let mut file = read_settings(edits)?.unwrap_or_else(|| recipe.clone());
            if seeded {
                file.backdrop = now.backdrop.filter(|_| now.ground_key_seeded);
                file.ground_key_seeded = now.ground_key_seeded;
            }
            Ok(file)
        })?;
    }
    let mut now = history.settings(0)?;
    start.seeded =
        seeded && now.backdrop.is_none() && !now.ground_key_seeded && !history.has_opened_with(KEY);
    start.unwritten = start.seeded;
    start.stand = Some(Arc::new(Stand::of(&history)?));
    if start.seeded {
        now.backdrop = recipe.backdrop;
        now.ground_key_seeded = true;
    }
    *recipe = now;
    start.opened = recipe.clone();
    Ok(Opened::With(Box::new(start)))
}

impl Stand {
    fn of(history: &History) -> anyhow::Result<Self> {
        let steps = history.steps_on(0);
        let me = the_person();
        let last = history.last();
        Ok(Self {
            settings: history.settings(0)?,
            last: (last, history.check(last).unwrap_or_default().to_owned()),
            undo: history.next_undo(&me, 0),
            redo: history.next_redo(&me, 0),
            rows: rows(history)?,
            noticed: history.noticed().to_vec(),
            beyond: history.offered(0)?.1,
            steps,
        })
    }
}

fn rows(history: &History) -> anyhow::Result<Vec<Row>> {
    let report = history.report(0)?;
    let text = |v: &serde_json::Value| v.as_str().unwrap_or_default().to_owned();
    let who = |by: &serde_json::Value| match by["kind"].as_str() {
        Some("person") => "you".to_owned(),
        Some("program") => "Strehl".to_owned(),
        _ => text(&by["name"]),
    };
    let lines = report["lines"].as_array().into_iter().flatten();
    Ok(lines
        .filter(|l| l["do"] == "step" && l["is"]["state"] != "on another branch")
        .map(|l| {
            let state = l["is"]["state"].as_str().unwrap_or_default();
            let on = matches!(state, "on" | "waits");
            let why = text(&l["is"]["why"]);
            let by = who(&l["is"]["by"]);
            Row {
                n: l["n"].as_u64().unwrap_or_default(),
                at: l["at"].as_u64().unwrap_or_default(),
                who: who(&l["by"]),
                agent: l["by"]["kind"] == "agent",
                says: text(&l["says"]),
                why: text(&l["why"]),
                on,
                waits: state == "waits",
                in_merge: l["kind"] != "settings" || touches_the_master(&l["changes"]),
                off_by: match (on, why.is_empty()) {
                    (true, _) => String::new(),
                    (_, true) => by,
                    (_, false) => format!("{by}: {why}"),
                },
                undo: l["is"]["by_line"].as_u64().filter(|_| !on),
            }
        })
        .collect())
}

/// A region with a range of planes is merged into the master, so a step that
/// makes, moves or takes away one is done in pixels only by the next merge.
fn touches_the_master(changes: &serde_json::Value) -> bool {
    let ranged = |v: &serde_json::Value| !v["source_range"].is_null();
    changes.as_array().into_iter().flatten().any(|c| {
        c["at"]
            .as_str()
            .is_some_and(|at| at.ends_with("/source_range"))
            || ranged(&c["was"])
            || ranged(&c["now"])
    })
}

type Saver = Box<dyn Fn(&DevelopmentRecipe) -> anyhow::Result<()> + Send>;
type Repaint = Arc<OnceLock<egui::Context>>;

/// The thread's side.
struct Worker {
    start: Start,
    history: Option<History>,
    /// The steps that the window's settings were laid from.
    shown: Vec<u64>,
    /// The last line that the window was shown, with its check.
    seen: Option<(u64, String)>,
    /// The file's length and time when it was last read here.
    file: Option<(u64, std::time::SystemTime)>,
    save: Saver,
    tell: Sender<(u64, Told)>,
    repaint: Repaint,
    /// Asks that were answered.
    answered: u64,
}

impl Worker {
    fn run(mut self, asks: &Receiver<Ask>) {
        if let Some(stand) = self.start.stand.take() {
            self.shown.clone_from(&stand.steps);
            self.seen = Some(stand.last.clone());
            match History::open(&self.start.edits) {
                Ok(history) => self.history = history,
                Err(error) => return self.say(Told::Closed(format!("{error:#}"))),
            }
            self.file = self.stat();
            // Somebody added since the loading: that is told, or never shown.
            let last = self.history.as_ref().map(History::last);
            if last != self.seen.as_ref().map(|s| s.0) {
                self.say(self.stands());
            }
        }
        loop {
            let went = match asks.recv_timeout(LOOK) {
                Ok(Ask::Shown(stand)) => {
                    self.shown.clone_from(&stand.steps);
                    self.seen = Some(stand.last.clone());
                    self.start.unwritten = self.start.seeded;
                    continue;
                }
                Ok(ask) => {
                    let went = self.answer(ask);
                    self.answered += 1;
                    // Another hand may have added right after: look once more.
                    self.file = None;
                    went.map(|()| true)
                }
                Err(RecvTimeoutError::Timeout) => self.look(),
                Err(RecvTimeoutError::Disconnected) => return,
            };
            let told = match went {
                Ok(false) => continue,
                Ok(true) => self.stands(),
                Err(error) => self.refused(&error),
            };
            let closed = matches!(told, Told::Closed(_));
            self.say(told);
            if closed {
                // Whoever still asks to save is answered: its way is the old one.
                while let Ok(ask) = asks.recv() {
                    if let Ask::Save { recipe, answer } = ask {
                        let saved = (self.save)(&recipe).map_err(|e| format!("{e:#}"));
                        let _ = answer.send(saved);
                    }
                }
                return;
            }
        }
    }

    fn say(&self, told: Told) {
        let _ = self.tell.send((self.answered, told));
        if let Some(ctx) = self.repaint.get() {
            ctx.request_repaint();
        }
    }

    fn stat(&self) -> Option<(u64, std::time::SystemTime)> {
        let file = std::fs::metadata(history_path(&self.start.edits)).ok()?;
        Some((file.len(), file.modified().ok()?))
    }

    fn stands(&self) -> Told {
        let Some(history) = &self.history else {
            return Told::Nothing;
        };
        if let Some(why) = history.read_only() {
            return Told::Closed(why.to_owned());
        }
        match Stand::of(history) {
            Ok(mut stand) => {
                // The key that the opening seeded is shown before a line says so.
                let now = &mut stand.settings;
                if self.start.seeded && now.backdrop.is_none() && !now.ground_key_seeded {
                    now.backdrop = self.start.opened.backdrop;
                    now.ground_key_seeded = true;
                }
                Told::Stands(Arc::new(stand))
            }
            Err(error) => Told::Closed(format!("{error:#}")),
        }
    }

    /// Nothing was done. What stands is read again and told first, so that the
    /// window goes back to it.
    fn refused(&mut self, error: &anyhow::Error) -> Told {
        let why = format!("{error:#}");
        if error.is::<LookAgain>() {
            self.seen = None;
        }
        match History::open(&self.start.edits) {
            Ok(Some(history)) => {
                self.history = Some(history);
                match self.stands() {
                    Told::Stands(stand) => Told::Refused(Some(stand), why),
                    closed => closed,
                }
            }
            Ok(None) if self.history.is_none() => Told::Refused(None, why),
            Ok(None) => Told::Closed(why),
            Err(error) => Told::Closed(format!("{error:#}")),
        }
    }

    /// Did another hand add to the file?
    fn look(&mut self) -> anyhow::Result<bool> {
        let file = self.stat();
        if file == self.file || (file.is_none() && self.history.is_none()) {
            return Ok(false);
        }
        anyhow::ensure!(
            file.is_some(),
            "The history file beside this photograph is gone"
        );
        let end = |h: &History| h.check(h.last()).map(str::to_owned);
        let before = self.history.as_ref().and_then(end);
        self.history = History::open(&self.start.edits)?;
        self.file = file;
        Ok(self
            .history
            .as_ref()
            .is_some_and(|h| h.read_only().is_some() || end(h) != before))
    }

    /// The history, begun if there is none, with Strehl's own step in it if the
    /// opening seeded the key.
    fn begun(&mut self) -> anyhow::Result<&mut History> {
        if self.history.is_none() {
            self.history = Some(History::begin(&self.start.edits, &self.start.opened)?);
        }
        let history = self.history.as_mut().expect("begun above");
        if self.start.seeded {
            let key = self.start.opened.backdrop;
            // The key and nothing else, and only where no hand has set one.
            let written = history.opened_with(KEY, |now| {
                let none = now.backdrop.is_none() && !now.ground_key_seeded;
                if none {
                    now.backdrop = key;
                    now.ground_key_seeded = true;
                }
                none
            })?;
            if let Some(n) = written {
                self.shown.push(n);
                self.start.unwritten = false;
                // The window shows the key, so its line is no news to it.
                if let Some((seen, check)) = &mut self.seen
                    && *seen + 1 == n
                    && history.check(*seen) == Some(check.as_str())
                {
                    *seen = n;
                    *check = history.check(n).unwrap_or_default().to_owned();
                }
            }
        }
        self.start.seeded = false;
        Ok(history)
    }

    /// The window's settings without a key that only the window has: another hand
    /// set one meanwhile, and nobody at the window touched this.
    fn without_the_openings_key(&self, recipe: &mut DevelopmentRecipe) -> anyhow::Result<()> {
        if let Some(history) = self.history.as_ref().filter(|_| self.start.unwritten) {
            let shown = history.given_by(&self.shown)?;
            if shown.backdrop.is_none() && recipe.backdrop == self.start.opened.backdrop {
                recipe.backdrop = None;
                recipe.ground_key_seeded = shown.ground_key_seeded;
            }
        }
        Ok(())
    }

    fn answer(&mut self, ask: Ask) -> anyhow::Result<()> {
        let signed = |signer: Option<Signer>| {
            signer.map_or_else(|| (the_person(), String::new()), |s| (s.author, s.why))
        };
        if matches!(ask, Ask::Step { .. }) {
            self.begun()?;
        }
        let seen = self.seen.clone();
        let (seen, seen_check) = seen.map_or((None, String::new()), |(n, c)| (Some(n), c));
        let done: Done = match ask {
            Ask::Shown(_) => return Ok(()),
            Ask::Step {
                mut after,
                signer,
                name,
            } => {
                let (by, why) = signed(signer);
                self.without_the_openings_key(&mut after)?;
                let say = Say {
                    name,
                    why,
                    seen,
                    seen_check,
                    shown: Some(self.shown.clone()),
                    ..Say::default()
                };
                let done = self.begun()?.step(&by, &after, &say)?;
                // Only an agent's step is ever set aside, and it is told so.
                if let Some(aside) = &done.aside {
                    let n = done.lines.first().copied().unwrap_or_default();
                    anyhow::bail!(
                        "Nothing was changed: this is step {n} in the history, and it is \
                         switched off: {aside}"
                    );
                }
                self.shown.extend(&done.lines);
                done
            }
            Ask::Undo { signer, number } => {
                anyhow::ensure!(self.history.is_some(), NOTHING_YET);
                let (by, why) = signed(signer);
                let take = Take {
                    number,
                    why,
                    seen,
                    seen_check,
                    ..Take::default()
                };
                self.begun()?.undo(&by, &take)?
            }
            Ask::Redo { signer } => {
                anyhow::ensure!(self.history.is_some(), NOTHING_YET);
                let (by, _) = signed(signer);
                self.begun()?.redo(&by, 0)?
            }
            Ask::Save { mut recipe, answer } => {
                if self.history.is_some() {
                    self.begun()?;
                    self.without_the_openings_key(&mut recipe)?;
                }
                let mut saved = None;
                let mut said = Ok(());
                if let Some(history) = &mut self.history {
                    said = history.save_as(&self.shown, || {
                        let done = (self.save)(&recipe);
                        let went = done.is_ok();
                        saved = Some(done);
                        anyhow::ensure!(went, "not saved");
                        Ok(())
                    });
                }
                // Without a history, and when the history cannot be added to.
                let saved = saved.unwrap_or_else(|| (self.save)(&recipe));
                let failed = saved.is_err();
                let _ = answer.send(saved.map_err(|e| format!("{e:#}")));
                // Why it was not saved is said by whoever asked.
                return if failed { Ok(()) } else { said };
            }
        };
        if let Some(still) = done.still.first() {
            let name = still.at.rsplit('/').next().unwrap_or_default();
            let by = if still.by == "the person" {
                "you"
            } else {
                &still.by
            };
            self.say(Told::Note(format!(
                "{} stays as it is: step {} by {by} sets it.",
                name.replace('_', " "),
                still.step
            )));
        }
        Ok(())
    }
}

/// The window's side.
struct Open {
    ask: Sender<Ask>,
    told: Receiver<(u64, Told)>,
    asked: u64,
    answered: u64,
    /// Steps of the person's that were asked for since `stand`.
    own: bool,
    stand: Option<Arc<Stand>>,
    /// `stand` was not looked at yet.
    fresh: bool,
    refused: Option<String>,
    repaint: Repaint,
}

#[derive(Default)]
pub(crate) struct HistoryLink {
    /// The setting, as it was when the desktop started.
    pub on: bool,
    open: Option<Open>,
    /// Why the open photograph's history is not used, or what the last ask came
    /// to, in words for Develop.
    pub why_not: Option<String>,
    pub note: Option<String>,
    /// The agent whose command runs.
    pub signer: Option<Signer>,
    /// Agents whose work comes in later, by the kind of work.
    later: BTreeMap<&'static str, Signer>,
    /// What the opening finds, while the photograph is loaded.
    opened: Option<Receiver<Opened>>,
}

impl HistoryLink {
    /// The same setting, for the next photograph.
    pub fn next(&self) -> Self {
        Self {
            on: self.on,
            signer: self.signer.clone(),
            ..Self::default()
        }
    }

    /// Where the loading of a photograph sends what it found; `None` while the
    /// setting is off.
    pub(super) fn expects(&mut self) -> Option<Sender<Opened>> {
        self.on.then(|| {
            let (found, opened) = mpsc::channel();
            self.opened = Some(opened);
            found
        })
    }

    pub fn is_open(&self) -> bool {
        self.open.is_some()
    }

    pub fn stand(&self) -> Option<&Stand> {
        self.open.as_ref()?.stand.as_deref()
    }

    /// Why nothing of this photograph may be offered or exported by an agent: its
    /// history is there and is not used, so nobody can say what a limit in it
    /// forbids.
    pub fn offers_nothing(&self, photograph: Option<&Path>) -> Option<&str> {
        let why = self.why_not.as_deref()?;
        let there = photograph.is_some_and(|p| history_path(&recipe_path(p)).exists());
        (there || why != UNREAD).then_some(why)
    }

    /// Work that ends later was begun: by the agent whose command runs, else by
    /// the person.
    pub fn work_begins(&mut self, what: &'static str) {
        match &self.signer {
            Some(signer) => self.later.insert(what, signer.clone()),
            None => self.later.remove(what),
        };
    }

    /// That work comes in. What it changes is signed by whoever began it, up to
    /// [`EditorState::work_came_in`].
    pub fn work_ends(&mut self, what: &'static str) {
        self.signer = self.later.remove(what);
    }

    /// For a snapshot: whether the photograph has a history, its last two
    /// hundred steps with their switches, and what was said last.
    pub fn snapshot(&self) -> serde_json::Value {
        let stand = self.stand();
        let all = stand.map_or(&[][..], |s| s.rows.as_slice());
        let steps: Vec<_> = all[all.len().saturating_sub(200)..]
            .iter()
            .map(|r| {
                serde_json::json!({"n": r.n, "at": r.at, "by": r.who, "says": r.says, "why": r.why,
                    "on": r.on, "waits": r.waits, "in_merge": r.in_merge, "off_by": r.off_by})
            })
            .collect();
        serde_json::json!({
            "kept": self.is_open(), "why_not": self.why_not, "note": self.note, "steps": steps,
            "steps_in_all": all.len(),
            "last": stand.map(|s| s.last.0), "check": stand.map(|s| s.last.1.as_str()),
            "noticed": stand.map(|s| s.noticed.as_slice()).unwrap_or_default(),
            "beyond_the_limit": stand.map(|s| s.beyond.as_slice()).unwrap_or_default(),
        })
    }

    fn ask(&mut self, ask: Ask) {
        let Some(open) = &mut self.open else { return };
        open.asked += 1;
        if open.ask.send(ask).is_err() {
            // The thread has ended; why was told, or it is told now.
            open.asked -= 1;
        }
    }

    pub(super) fn step(&mut self, after: &DevelopmentRecipe, name: &str) {
        let signer = self.signer.clone();
        self.note = None;
        if let Some(open) = &mut self.open {
            open.own |= signer.is_none();
        }
        self.ask(Ask::Step {
            after: Box::new(after.clone()),
            signer,
            name: name.into(),
        });
    }

    pub(crate) fn undo(&mut self, number: Option<u64>) {
        let signer = self.signer.clone();
        self.note = None;
        self.ask(Ask::Undo { signer, number });
    }

    pub(crate) fn redo(&mut self) {
        let signer = self.signer.clone();
        self.note = None;
        self.ask(Ask::Redo { signer });
    }

    pub(super) fn can_undo(&self) -> bool {
        self.open
            .as_ref()
            .is_some_and(|o| o.own || o.stand.as_ref().is_some_and(|s| s.undo.is_some()))
    }

    pub(super) fn can_redo(&self) -> bool {
        self.open
            .as_ref()
            .is_some_and(|o| !o.own && o.stand.as_ref().is_some_and(|s| s.redo.is_some()))
    }

    /// A save has to wait: a hand is at a slider, or what was asked is not
    /// answered yet. The file holds what the steps give, and nothing between.
    pub(super) fn waits_to_save(&self, at_a_slider: bool) -> bool {
        let open = self.open.as_ref();
        open.is_some_and(|o| at_a_slider || o.answered < o.asked)
    }

    /// Save through the thread, after everything that was asked before.
    pub(super) fn save(&mut self, recipe: &DevelopmentRecipe) -> Receiver<Result<(), String>> {
        let (answer, saved) = mpsc::channel();
        self.ask(Ask::Save {
            recipe: Box::new(recipe.clone()),
            answer,
        });
        saved
    }

    /// The photograph is loaded: its thread begins, if it has one.
    pub(super) fn begin(&mut self, save: Saver) {
        let found = self.opened.take().and_then(|o| o.try_recv().ok());
        let start = match found {
            None => return,
            Some(Opened::With(start)) => *start,
            Some(Opened::Without(why)) => {
                self.why_not = Some(why);
                return;
            }
        };
        let stand = start.stand.clone();
        let (ask, asks) = mpsc::channel();
        let (tell, told) = mpsc::channel();
        let repaint = Repaint::default();
        let worker = Worker {
            start,
            history: None,
            shown: Vec::new(),
            seen: None,
            file: None,
            save,
            tell,
            repaint: Arc::clone(&repaint),
            answered: 0,
        };
        let spawned = std::thread::Builder::new()
            .name("strehl-edit-history".into())
            .spawn(move || worker.run(&asks));
        match spawned {
            Ok(_) => {
                self.open = Some(Open {
                    ask,
                    told,
                    asked: 0,
                    answered: 0,
                    own: false,
                    stand,
                    fresh: false,
                    refused: None,
                    repaint,
                });
            }
            Err(error) => self.why_not = Some(format!("Starting its thread: {error}")),
        }
    }
}

impl EditorState {
    /// For a desktop that starts: with the setting as it is now.
    pub fn started() -> Self {
        let mut editor = Self::default();
        editor.history.on = switched_on();
        editor
    }

    /// The photograph has arrived. Edits kept from a save that failed are shown
    /// instead of what the history says: they are a step of the person's.
    pub(super) fn begin_history(&mut self, kept: bool) {
        let Some(path) = self.path.as_deref().map(recipe_path) else {
            return;
        };
        let bases = Arc::clone(&self.spot_bases);
        let unread = Arc::clone(&self.unread_files);
        self.history.begin(Box::new(move |recipe| {
            save_recipe_for(&bases, &unread, &path, recipe)
        }));
        if kept {
            let recipe = self.recipe.clone();
            self.history
                .step(&recipe, "edits kept from a save that failed");
        }
    }

    /// Take in what the thread said.
    fn hear(&mut self, (answered, told): (u64, Told)) {
        let Some(open) = &mut self.history.open else {
            return;
        };
        open.answered = answered;
        match told {
            Told::Stands(stand) => {
                open.own &= open.answered < open.asked;
                open.stand = Some(stand);
                open.fresh = true;
            }
            Told::Refused(stand, why) => {
                open.own &= open.answered < open.asked;
                open.fresh |= stand.is_some();
                open.stand = stand.or(open.stand.take());
                open.refused = Some(why.clone());
                self.history.note = Some(why);
            }
            Told::Note(note) => self.history.note = Some(note),
            Told::Nothing => {}
            Told::Closed(why) => {
                self.history.open = None;
                self.history.why_not = Some(why);
                // The window's order of undo asks again, and finds nothing here.
                self.history_revision = self.history_revision.wrapping_add(1);
            }
        }
    }

    pub(super) fn poll_history(&mut self, ctx: &egui::Context) {
        if let Some(open) = &self.history.open {
            open.repaint.get_or_init(|| ctx.clone());
        }
        while let Some(told) = self
            .history
            .open
            .as_ref()
            .and_then(|o| o.told.try_recv().ok())
        {
            self.hear(told);
        }
        self.show_what_stands();
    }

    /// Show the last stand, once nothing of this window's is on its way and no
    /// hand is at a slider.
    fn show_what_stands(&mut self) {
        let busy = self.pending_edit.is_some() || self.drag.is_some();
        let Some(open) = &mut self.history.open else {
            return;
        };
        if busy || !open.fresh || open.answered < open.asked {
            return;
        }
        open.fresh = false;
        let Some(stand) = open.stand.clone() else {
            return;
        };
        let _ = open.ask.send(Ask::Shown(Arc::clone(&stand)));
        if !strehl_edit::history::same_settings(&stand.settings, &self.recipe) {
            self.recipe = stand.settings.clone();
            self.changed();
            self.reconcile_selection();
        }
    }

    /// Wait until all that was asked is answered, and show it. An error says
    /// what was refused, or that it still goes on.
    pub(crate) fn settle_history(&mut self, most: Duration) -> anyhow::Result<()> {
        let until = Instant::now() + most;
        if let Some(open) = &mut self.history.open {
            open.refused = None;
        }
        while let Some(open) = self.history.open.as_ref().filter(|o| o.answered < o.asked) {
            let left = until.saturating_duration_since(Instant::now());
            match open.told.recv_timeout(left) {
                Ok(told) => self.hear(told),
                Err(RecvTimeoutError::Timeout) => {
                    anyhow::bail!(
                        "The history file is busy, and this still waits for it. Take a fresh \
                         snapshot to see what came of it"
                    )
                }
                Err(RecvTimeoutError::Disconnected) => {
                    self.history.open = None;
                    self.history.why_not = Some("Its thread ended".into());
                }
            }
        }
        self.show_what_stands();
        let refused = self.history.open.as_mut().and_then(|o| o.refused.take());
        refused.map_or(Ok(()), |why| Err(anyhow::anyhow!(why)))
    }

    /// Save the settings as they stand and wait for it: through the thread while
    /// there is a history, so that every step is on disk before them.
    pub(super) fn save_and_wait(&mut self, path: &Path) -> anyhow::Result<()> {
        if !self.history.is_open() {
            return save_recipe_for(&self.spot_bases, &self.unread_files, path, &self.recipe);
        }
        let saved = self.history.save(&self.recipe);
        saved
            .recv_timeout(CLOSE_WAITS)
            .map_err(|_| anyhow::anyhow!("another program holds this photograph's history"))?
            .map_err(anyhow::Error::msg)
    }

    /// Every step that was made is on disk. What was refused is said, and the
    /// window shows what stands.
    pub(super) fn finish_history(&mut self) {
        if self.history.is_open() {
            self.commit_edit();
            if let Err(error) = self.settle_history(CLOSE_WAITS) {
                self.error = Some(format!("The history: {error:#}"));
            }
        }
    }

    /// Sign what the running command changes, and nothing after it.
    pub(crate) fn work_came_in(&mut self) {
        if self.history.on {
            self.commit_edit();
            self.history.signer = None;
        }
    }

    /// Switch one step off, or on again: the person's hand in the list.
    pub(crate) fn switch_step(&mut self, row: &Row) {
        self.commit_edit();
        self.history
            .undo(if row.on { Some(row.n) } else { row.undo });
        if row.in_merge {
            self.history.note = Some(IN_MERGE.into());
        }
    }
}

/// What is said of a step whose work is in the master's pixels, or waits for it.
pub(crate) const IN_MERGE: &str =
    "This step acts in the merge: the picture changes when the stack is merged again.";

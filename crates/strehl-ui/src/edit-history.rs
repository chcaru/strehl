//! The open photograph's history on disk (build step P2 of the agent toolbox,
//! part b): the same file that the bench reads and writes, through the same
//! model, `strehl_edit::history`. Only with `STREHL_EDIT_HISTORY=on`; without it
//! nothing here opens, begins or writes a history.
//!
//! One thread for each open photograph does all work on the file, in the order
//! in which it was asked: a step, an undo, the save of the settings and the line
//! that says so. The window never waits for it. An agent's command is answered in
//! a later frame, when it is known what came of it; until its step stands the
//! window shows what it showed, so a hand goes on from that. A photograph that is
//! left is saved by its thread, and opening it again waits for that in the loader.
//!
//! The window may show less than the file holds: an agent adds a step through
//! the bench while a hand is at a slider. So the thread keeps the steps that the
//! shown settings were laid from, and a hand's step is the difference to those.
use super::*;
use std::sync::OnceLock;
use std::sync::mpsc::{self, Receiver, RecvTimeoutError, Sender};
use strehl_edit::history::{
    Author, Done, History, IsItsPicture, LAYER, LookAgain, MERGE, Master, Say, Take, Whose,
    history_path, read_settings,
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
/// How long an agent's command waits for its answer. No frame waits with it.
pub(crate) const AGENT_WAITS: Duration = Duration::from_secs(10);
/// How long the end of the program and the loader of a photograph that was just
/// left wait: longer than the model waits for another program's lock.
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
    /// What it sent, by its name.
    pub command: String,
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
    /// It is a new master: its switch changes the picture.
    pub merge: bool,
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
    /// The picture that the steps ask for, or the last one if that is gone.
    picture: Option<Whose>,
    /// What to say of it, when it is not the one under the photograph's name.
    pub of_the_picture: Option<String>,
    /// The marks of the merge that made it: what is still to be checked.
    marks_of_the_picture: Vec<String>,
    /// It is gone: the picture is not what the steps say.
    pub picture_gone: bool,
    /// The linear master that the steps were made on is not beside it, in words.
    linear_gone: Option<String>,
    /// Layers whose pixels are not what their step says, and why: nothing is drawn
    /// for them, and nothing exported without them.
    pub layers_not_shown: Vec<(String, String)>,
    /// Layers of before the last merge.
    pub older_layers: Vec<u64>,
    /// Layers that were reckoned over steps which went or came since.
    pub layers_out_of_date: Vec<(u64, Vec<u64>)>,
}

impl Stand {
    /// What a hand has to be told of the layers.
    pub fn of_the_layers(&self) -> Vec<String> {
        let gone = self.layers_not_shown.iter().map(|(layer, why)| {
            format!(
                "The layer of {layer} is not shown: {why}. Nothing is exported without it. Bring its \
                 file back, or switch the step off."
            )
        });
        let old = self.older_layers.iter().map(|n| {
            format!(
                "The layer of step {n} was made before the stack was merged again: its light is of \
                 the picture before."
            )
        });
        let late = self.layers_out_of_date.iter().map(|(n, others)| {
            let others: Vec<String> = others.iter().map(u64::to_string).collect();
            format!(
                "The layer of step {n} still shows the picture as it was before step {} changed. Run \
                 it again in the toolbox with layer(S, again={n}), or switch it off.",
                others.join(", ")
            )
        });
        gone.chain(old).chain(late).collect()
    }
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
    /// The window went back from what an agent's command did, until it stands.
    /// No question either.
    Back,
    /// The photograph is left: save what stands, if it is not saved, and end.
    Leave {
        recipe: Box<DevelopmentRecipe>,
        unsaved: bool,
        /// An edit in it was refused, and the window has not gone back yet.
        lost: bool,
        answer: Sender<Left>,
    },
    /// The program ends: say what the settings file holds.
    SayWhatIsSaved(Sender<()>),
}

/// What became of a photograph that was left.
struct Left {
    /// What was to be saved.
    recipe: Box<DevelopmentRecipe>,
    saved: Result<(), String>,
    /// What was refused after the window had stopped listening.
    refused: Vec<String>,
    /// An edit of the person's was among that: what the window showed with it.
    lost: Option<Box<DevelopmentRecipe>>,
}

/// Raised when the thread of a photograph has ended, however it ended.
#[derive(Clone, Default)]
struct Ended(Arc<(std::sync::Mutex<bool>, std::sync::Condvar)>);

impl Ended {
    fn wait(&self, most: Duration) -> bool {
        let (ended, told) = &*self.0;
        let ended = ended.lock().unwrap_or_else(|e| e.into_inner());
        let waited = told.wait_timeout_while(ended, most, |ended| !*ended);
        *waited.unwrap_or_else(|e| e.into_inner()).0
    }
}

struct RaisedAtTheEnd(Ended);

impl Drop for RaisedAtTheEnd {
    fn drop(&mut self) {
        let (ended, told) = &*self.0.0;
        *ended.lock().unwrap_or_else(|e| e.into_inner()) = true;
        told.notify_all();
    }
}

/// A photograph that was left while its thread still works.
struct Leaving {
    path: PathBuf,
    /// What the window last showed: kept if the thread ends without a word.
    shown: Box<DevelopmentRecipe>,
    left: Receiver<Left>,
    ended: Ended,
}

/// For the loader: the last thread of the same photograph, which may still save.
pub(super) struct Before(Option<Ended>);

impl Before {
    /// Given up as soon as the loading is: whoever drops it waits for it to end.
    pub fn wait(self, cancelled: &std::sync::atomic::AtomicBool) -> anyhow::Result<()> {
        let Some(ended) = self.0 else { return Ok(()) };
        let until = Instant::now() + CLOSE_WAITS;
        while !ended.wait(Duration::from_millis(5)) {
            anyhow::ensure!(
                !cancelled.load(std::sync::atomic::Ordering::Relaxed),
                "cancelled"
            );
            anyhow::ensure!(
                Instant::now() < until,
                "This photograph's last edits are still being saved: another program holds its \
                 history"
            );
        }
        Ok(())
    }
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
    ///
    /// And what the person can do about it.
    Closed(String, Way),
}

/// The person's way out where a history is not used.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(crate) enum Way {
    Nothing,
    /// Another file lies under the photograph's name: to say that it is the same. With
    /// what the history's file was before it was read.
    Belongs(Stat),
    /// Lines of it are damaged: to shut them out.
    ShutOut,
}

/// What the person said of a history that is not used. Written at the next opening.
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub(super) enum Word {
    #[default]
    Nothing,
    Belongs,
    ShutOut,
}

/// What the opening found.
pub(crate) enum Opened {
    With(Box<Start>),
    /// There is a history, and it is not used: why, and can its damaged lines be shut out?
    Without(String, bool),
    /// So too, since another file lies under the photograph's name: perhaps a new
    /// master of the same. With the history's file as it was BEFORE this was read.
    AnotherFile(String, Stat),
}

/// Which picture the loader takes.
#[derive(Default)]
pub(super) struct Picture {
    /// The master of an earlier merge, if the history asks for that one.
    pub file: Option<PathBuf>,
    /// Which one it is, as the history knows it.
    asked: Option<Whose>,
    /// The person said that this is the photograph, and that did not go: why, and the
    /// history's file before it was asked.
    refused: Option<(String, Stat)>,
    /// What came of shutting out a damaged line.
    shut_out: Option<String>,
}

/// Before the photograph is loaded: which master do the steps ask for? `word`: what the
/// person has just said of its history.
pub(super) fn picture_of(edits: &Path, word: Word) -> Picture {
    let mut picture = Picture::default();
    let before = history_stat(edits);
    let Ok(Some(mut history)) = History::open(edits) else {
        return picture; // why is said when the settings are looked at
    };
    if word == Word::ShutOut {
        let shut = history.shut_out(&the_person(), || read_settings(edits));
        picture.shut_out = Some(match shut {
            Ok(shut) => format!(
                "{}: {}. The history as it was is kept beside it, in {}",
                match shut.lines.is_empty() && !shut.put_back.is_empty() {
                    true => "This photograph's history is whole again",
                    false => "Shut out of this photograph's history",
                },
                shut.said.join(". "),
                shut.kept_as
            ),
            Err(error) => format!("{error:#}"),
        });
    }
    if word == Word::Belongs
        && let Err(error) = history.merged_again(&the_person(), &Say::default())
    {
        // Another hand said it first: then the person is right, and it is read anew.
        match error.is::<IsItsPicture>().then(|| History::open(edits)) {
            Some(Ok(Some(again))) => history = again,
            _ => picture.refused = Some((format!("{error:#}"), before)),
        }
    }
    if history.read_only().is_none() {
        picture.asked = history.shown_picture();
        if let Master::At(file) = history.master() {
            picture.file = Some(file);
        }
    }
    picture
}

/// The history's file by its length and time: did somebody write to it?
type Stat = Option<(u64, std::time::SystemTime)>;

fn history_stat(edits: &Path) -> Stat {
    let file = std::fs::metadata(history_path(edits)).ok()?;
    Some((file.len(), file.modified().ok()?))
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
    /// The picture that was loaded.
    picture: Option<Whose>,
    /// What the window says first.
    note: Option<String>,
}

/// Look for a history while the photograph is loaded. `recipe` are the settings
/// of its files, with the key that this opening seeded, if it did; they become
/// what the history says.
pub(super) fn opening(
    edits: &Path,
    on_disk: bool,
    seeded: bool,
    recipe: &mut DevelopmentRecipe,
    picture: Picture,
) -> Opened {
    if let Some((why, before)) = picture.refused {
        return Opened::AnotherFile(why, before);
    }
    match look_in(edits, on_disk, seeded, recipe) {
        Ok(Opened::With(mut start)) => {
            start.picture = picture.asked;
            start.note = picture.shut_out.or(start.note);
            Opened::With(start)
        }
        Ok(opened) => opened,
        Err(error) => Opened::Without(format!("{error:#}"), false),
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
        picture: None,
        note: None,
    };
    let before = history_stat(edits);
    let Some(mut history) = History::open(edits)? else {
        start.note = strehl_edit::history::history_is_gone(edits);
        return Ok(Opened::With(Box::new(start)));
    };
    if let Some(why) = history.read_only() {
        let why = why.to_owned();
        return Ok(match history.is_for_another_file() {
            true => Opened::AnotherFile(why, before),
            false => Opened::Without(why, history.can_shut_out()),
        });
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
    history.read_layers(&mut now);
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
        let mut settings = history.settings(0)?;
        history.read_layers(&mut settings);
        Ok(Self {
            layers_not_shown: settings.layers_not_shown(),
            older_layers: history.layers_of_an_earlier_master(),
            layers_out_of_date: history.layers_out_of_date(0),
            settings,
            last: (last, history.check(last).unwrap_or_default().to_owned()),
            undo: history.next_undo(&me, 0),
            redo: history.next_redo(&me, 0),
            rows: rows(history)?,
            noticed: history.noticed().to_vec(),
            beyond: history.offered(0)?.1,
            picture: history.shown_picture(),
            of_the_picture: history.master_in_words(),
            marks_of_the_picture: history.marks_of_the_picture(),
            picture_gone: matches!(history.master(), Master::Gone(_)),
            linear_gone: history.linear_gone().map(str::to_owned),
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
                merge: l["kind"] == MERGE,
                in_merge: !["settings", MERGE, LAYER].iter().any(|k| l["kind"] == *k)
                    || touches_the_master(&l["changes"]),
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

/// Saves settings. The second says of the file that lies there, by its SHA-256, whether
/// this history wrote it: then it is no other hand's.
type Saver = Box<dyn Fn(&DevelopmentRecipe, &dyn Fn(&str) -> bool) -> anyhow::Result<()> + Send>;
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
    file: Stat,
    /// Look once more, whatever these say.
    look_again: bool,
    /// The same before it was last read, whoever asked. A window that hears of another
    /// file under the photograph's name compares with this: what is written between the
    /// reading and the hearing is news to it.
    before: Stat,
    save: Saver,
    tell: Sender<(u64, Told)>,
    repaint: Repaint,
    /// Asks that were answered.
    answered: u64,
    /// Agents' steps among `shown`, until the window goes back from them.
    agents: Vec<u64>,
    /// Refusals that no window heard.
    unheard: std::cell::RefCell<Vec<String>>,
    /// An edit of the person's was among them.
    lost: bool,
    /// Dropped last, with the thread.
    _ended: RaisedAtTheEnd,
}

impl Worker {
    fn run(mut self, asks: &Receiver<Ask>) {
        if let Some(stand) = self.start.stand.take() {
            self.shown.clone_from(&stand.steps);
            self.seen = Some(stand.last.clone());
            self.before = history_stat(&self.start.edits);
            match History::open(&self.start.edits) {
                Ok(history) => self.history = history,
                Err(error) => {
                    self.say(Told::Closed(format!("{error:#}"), Way::Nothing));
                    return;
                }
            }
            self.file = self.before;
            // Somebody added since the loading: that is told, or never shown.
            let last = self.history.as_ref().map(History::last);
            if last != self.seen.as_ref().map(|s| s.0) {
                self.say(self.stands());
            }
        }
        loop {
            let mut hands_step = false;
            let went = match asks.recv_timeout(LOOK) {
                Ok(Ask::Shown(stand)) => {
                    self.shown.clone_from(&stand.steps);
                    self.seen = Some(stand.last.clone());
                    self.start.unwritten = self.start.seeded;
                    self.agents.clear();
                    continue;
                }
                Ok(Ask::Back) => {
                    let agents = std::mem::take(&mut self.agents);
                    self.shown.retain(|n| !agents.contains(n));
                    continue;
                }
                Ok(Ask::Leave {
                    recipe,
                    unsaved,
                    lost,
                    answer,
                }) => {
                    self.lost |= lost;
                    return self.leave(recipe, unsaved, &answer);
                }
                Ok(Ask::SayWhatIsSaved(answer)) => {
                    self.say_what_is_saved();
                    let _ = answer.send(());
                    continue;
                }
                Ok(ask) => {
                    let hands = matches!(ask, Ask::Step { signer: None, .. });
                    let went = self.answer(ask);
                    hands_step = hands && went.is_err();
                    self.answered += 1;
                    // Another hand may have added right after: look once more.
                    self.look_again = true;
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
            let closed = matches!(told, Told::Closed(..));
            self.lost |= !self.say(told) && hands_step;
            if closed {
                // Whoever still asks to save is answered: its way is the old one.
                while let Ok(ask) = asks.recv() {
                    match ask {
                        Ask::Save { recipe, answer } => {
                            let saved = (self.save)(&recipe, &|_| false);
                            let saved = saved.map_err(|e| format!("{e:#}"));
                            let _ = answer.send(saved);
                        }
                        Ask::Leave {
                            recipe,
                            unsaved,
                            answer,
                            ..
                        } => {
                            self.history = None;
                            return self.leave(recipe, unsaved, &answer);
                        }
                        _ => {}
                    }
                }
                return;
            }
        }
    }

    /// The window has gone on. What stands is saved, or what the window showed if
    /// there is no history.
    fn leave(&mut self, mut recipe: Box<DevelopmentRecipe>, unsaved: bool, answer: &Sender<Left>) {
        let mut why = None;
        let lost = self.lost.then(|| recipe.clone());
        if self.history.is_some() && unsaved {
            // Every step was asked before this, so the lines have it all.
            match self.look().map(|_| self.stands()) {
                Ok(Told::Stands(stand)) => {
                    recipe = Box::new(stand.settings.clone());
                    self.shown.clone_from(&stand.steps);
                }
                Ok(Told::Closed(said, _)) => why = Some(said),
                Ok(_) => {}
                Err(error) => why = Some(format!("{error:#}")),
            }
        }
        if let Some(why) = why {
            self.unheard.borrow_mut().push(why);
            self.history = None;
        }
        let saved = if unsaved {
            self.save_it(&mut recipe).0
        } else {
            Ok(())
        };
        self.say_what_is_saved();
        let refused = self.unheard.take();
        let _ = answer.send(Left {
            recipe,
            saved,
            refused,
            lost,
        });
        if let Some(ctx) = self.repaint.get() {
            ctx.request_repaint();
        }
    }

    /// Without that line the next look still finds it out, unless a Strehl that
    /// keeps no history was there first. So a fault here is none of the person's.
    fn say_what_is_saved(&mut self) {
        if let Some(history) = &mut self.history {
            let _ = history.say_what_is_saved();
        }
    }

    /// Write the settings under the history's lock, which remembers it.
    /// First what the writer is told, then what the history says.
    fn save_it(
        &mut self,
        recipe: &mut DevelopmentRecipe,
    ) -> (Result<(), String>, anyhow::Result<()>) {
        let mut said = Ok(());
        if self.history.is_some() {
            said = self
                .begun()
                .map(|_| ())
                .and_then(|()| self.without_the_openings_key(recipe));
        }
        let mut saved = None;
        if let (Some(history), Ok(())) = (&mut self.history, &said) {
            said = history.save_with(&self.shown, |history| {
                // The file names every layer that stands, also one that came just now
                // and is not shown yet.
                recipe.layers = history.settings(0)?.layers;
                *recipe = std::mem::take(recipe).numbered();
                let done = (self.save)(recipe, &|sha256| history.wrote_the_settings(sha256));
                let went = done.is_ok();
                saved = Some(done);
                anyhow::ensure!(went, "not saved");
                Ok(())
            });
        }
        // Without a history, and when the history cannot be added to.
        let saved = saved.unwrap_or_else(|| (self.save)(recipe, &|_| false));
        // Why it was not saved is said by whoever asked.
        let said = if saved.is_err() { Ok(()) } else { said };
        (saved.map_err(|e| format!("{e:#}")), said)
    }

    /// `false`: no window hears it any more.
    fn say(&self, told: Told) -> bool {
        let told = self.tell.send((self.answered, told));
        let heard = told.is_ok();
        if let Err(unheard) = told
            && let (_, Told::Refused(_, why) | Told::Closed(why, _)) = unheard.0
        {
            self.unheard.borrow_mut().push(why);
        }
        if let Some(ctx) = self.repaint.get() {
            ctx.request_repaint();
        }
        heard
    }

    fn stands(&self) -> Told {
        let Some(history) = &self.history else {
            return Told::Nothing;
        };
        if let Some(why) = history.read_only() {
            let way = match history.is_for_another_file() {
                true => Way::Belongs(self.before),
                false if history.can_shut_out() => Way::ShutOut,
                false => Way::Nothing,
            };
            return Told::Closed(why.to_owned(), way);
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
            Err(error) => Told::Closed(format!("{error:#}"), Way::Nothing),
        }
    }

    /// Nothing was done. What stands is read again and told first, so that the
    /// window goes back to it.
    fn refused(&mut self, error: &anyhow::Error) -> Told {
        let why = format!("{error:#}");
        if error.is::<LookAgain>() {
            self.seen = None;
        }
        self.before = history_stat(&self.start.edits);
        match History::open(&self.start.edits) {
            Ok(Some(history)) => {
                self.history = Some(history);
                match self.stands() {
                    Told::Stands(stand) => Told::Refused(Some(stand), why),
                    closed => closed,
                }
            }
            Ok(None) if self.history.is_none() => Told::Refused(None, why),
            Ok(None) => Told::Closed(why, Way::Nothing),
            Err(error) => Told::Closed(format!("{error:#}"), Way::Nothing),
        }
    }

    /// Did another hand add to the file?
    fn look(&mut self) -> anyhow::Result<bool> {
        let file = history_stat(&self.start.edits);
        let again = std::mem::take(&mut self.look_again);
        if (file == self.file && !again) || (file.is_none() && self.history.is_none()) {
            return Ok(false);
        }
        let end = |h: &History| h.check(h.last()).map(str::to_owned);
        let stood = self.history.as_ref().and_then(end);
        self.before = file;
        self.history = match &self.history {
            Some(history) => history.read_again()?,
            None => History::open(&self.start.edits)?,
        };
        // With its second copy it is there still.
        anyhow::ensure!(
            file.is_some() || self.history.is_some(),
            "The history file beside this photograph is gone"
        );
        self.file = file;
        Ok(self
            .history
            .as_ref()
            .is_some_and(|h| h.read_only().is_some() || h.lost_its_end() || end(h) != stood))
    }

    /// The history, begun if there is none, with Strehl's own step in it if the
    /// opening seeded the key.
    fn begun(&mut self) -> anyhow::Result<&mut History> {
        if self.history.is_none() {
            let history = History::begin(&self.start.edits, &self.start.opened)?;
            // The window shows them: they are steps now, and no news to it.
            self.shown.extend(history.begun_with());
            self.history = Some(history);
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

    /// The layers are what their steps say. Settings that bring none, or the
    /// person's of another time, leave them as they are.
    fn with_the_steps_layers(
        &self,
        recipe: &mut DevelopmentRecipe,
        agent: bool,
    ) -> anyhow::Result<()> {
        if let Some(history) = &self.history
            && (!agent || recipe.layers.is_empty())
        {
            recipe.layers = history.given_by(&self.shown)?.layers;
            *recipe = std::mem::take(recipe).numbered();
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
            Ask::Shown(_) | Ask::Back | Ask::Leave { .. } | Ask::SayWhatIsSaved(_) => {
                return Ok(());
            }
            Ask::Step {
                mut after,
                signer,
                name,
            } => {
                let (by, why) = signed(signer);
                self.without_the_openings_key(&mut after)?;
                self.with_the_steps_layers(&mut after, by.is_agent())?;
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
                if by.is_agent() {
                    self.agents.extend(&done.lines);
                }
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
                let (saved, said) = self.save_it(&mut recipe);
                let _ = answer.send(saved);
                return said;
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
    path: PathBuf,
    ended: Ended,
    ask: Sender<Ask>,
    told: Receiver<(u64, Told)>,
    asked: u64,
    answered: u64,
    /// The last number before this photograph's first.
    before: u64,
    /// Steps of the person's that were asked for since `stand`.
    own: bool,
    stand: Option<Arc<Stand>>,
    /// `stand` was not looked at yet.
    fresh: bool,
    /// The refusals, each with the number of its ask.
    refused: Vec<(u64, String)>,
    repaint: Repaint,
}

/// An agent's command on its way to the history.
struct Waits {
    by: String,
    command: String,
    since: Instant,
    /// The number of its last ask.
    ask: u64,
}

#[derive(Default)]
pub(crate) struct HistoryLink {
    /// The folder that this desktop puts photographs in: the library's root.
    pub library: Option<PathBuf>,
    /// Has a person said that layers may be laid there? `None`: the open photograph is
    /// not in it, or no history is kept.
    pub layers_allowed: Option<bool>,
    /// The setting, as it was when the desktop started.
    pub on: bool,
    open: Option<Open>,
    /// The number of the last ask, of this photograph or of one before it.
    asked: u64,
    /// Why the open photograph's history is not used, or what the last ask came
    /// to, in words for Develop.
    pub why_not: Option<String>,
    pub note: Option<String>,
    /// The agent whose command runs.
    pub signer: Option<Signer>,
    /// Agents' commands that the history has not answered yet.
    waiting: Vec<Waits>,
    /// Agents whose work comes in later, by the kind of work.
    later: BTreeMap<&'static str, Signer>,
    /// What the opening finds, while the photograph is loaded.
    opened: Option<Receiver<Opened>>,
    /// What the window showed before the running command of an agent.
    before: Option<DevelopmentRecipe>,
    /// What the window showed before each of the person's edits that the history has
    /// not answered yet, with the number of its ask. If the history closes, they are
    /// the list of undo without one.
    unanswered: Vec<(u64, DevelopmentRecipe)>,
    /// The region that such a command selected, to be selected when it stands.
    select: Option<String>,
    /// Another file lies under the photograph's name: when the history was last
    /// looked at, and what it was then. The bench may say that it belongs.
    stranger: Option<(Instant, Stat)>,
    /// Lines of it are damaged, and the person can shut them out.
    pub(crate) can_shut_out: bool,
    /// What the person said of it. It is written when the photograph is opened again.
    pub(super) word: Word,
    /// The picture that was loaded.
    picture: Option<Whose>,
    /// Photographs that were left, whose threads still work.
    leaving: Vec<Leaving>,
}

impl HistoryLink {
    /// The same setting, for the next photograph.
    pub fn next(&mut self) -> Self {
        Self {
            on: self.on,
            library: self.library.clone(),
            signer: self.signer.clone(),
            leaving: std::mem::take(&mut self.leaving),
            word: std::mem::take(&mut self.word),
            asked: self.asked,
            ..Self::default()
        }
    }

    pub(super) fn is_leaving(&self, path: &Path) -> bool {
        self.leaving.iter().any(|l| l.path == path)
    }

    /// The window showed this before the step that was just asked.
    pub(super) fn shown_before(&mut self, before: DevelopmentRecipe) {
        if self.signer.is_some() {
            self.before.get_or_insert(before);
        } else {
            self.unanswered.push((self.asked(), before));
        }
    }

    /// For the loader of `path`: what it has to wait for first.
    pub(super) fn before_opening(&self, path: &Path) -> Before {
        let last = self.leaving.iter().rev().find(|l| l.path == path);
        Before(last.map(|l| l.ended.clone()))
    }

    /// How many asks were made: a later look at [`Self::answer`] names those
    /// after it.
    pub(crate) fn asked(&self) -> u64 {
        self.asked
    }

    /// An agent's command was asked of the history.
    pub(crate) fn waits_for(&mut self, by: String, command: String) {
        self.waiting.push(Waits {
            by,
            command,
            since: Instant::now(),
            ask: self.asked,
        });
    }

    /// What the history has not answered yet, while this photograph is open.
    fn still_waiting(&self) -> impl Iterator<Item = &Waits> {
        let answered = self.open.as_ref().map_or(u64::MAX, |o| o.answered);
        self.waiting.iter().filter(move |w| w.ask > answered)
    }

    /// The command that this agent sent before and that is still to be done.
    pub(crate) fn waits_of(&self, by: &str) -> Option<&str> {
        let mut own = self.still_waiting().filter(|w| w.by == by);
        own.next().map(|w| w.command.as_str())
    }

    /// Something of an agent's or of another program's stands, and is not shown.
    pub(crate) fn is_behind(&self) -> bool {
        self.open.as_ref().is_some_and(|o| o.fresh) || self.wants_another_picture()
    }

    /// The steps ask for another master than the one that was loaded.
    fn wants_another_picture(&self) -> bool {
        let stand = self.stand();
        stand.is_some_and(|s| s.picture != self.picture)
    }

    /// May the person say that this is the photograph, merged again?
    pub(crate) fn may_belong(&self) -> bool {
        self.stranger.is_some()
    }

    /// What came of the asks after `from`, up to `to`; `None` while that is not
    /// known, or not shown though no hand is at a slider.
    pub(crate) fn answer(&self, from: u64, to: u64, busy: bool) -> Option<Result<(), String>> {
        let open = match (&self.open, &self.why_not) {
            (Some(open), _) if to > open.before => open,
            (None, Some(why)) => return Some(Err(format!("Nothing was changed: {why}"))),
            // Its thread still does what was asked.
            _ => {
                return Some(Err(
                    "The photograph was left before this was answered. The step may still be \
                     written: look at its history when it is open again"
                        .into(),
                ));
            }
        };
        if open.answered < to || (open.fresh && open.answered == open.asked && !busy) {
            return None;
        }
        let refused = open.refused.iter().find(|(n, _)| *n > from && *n <= to);
        Some(refused.map_or(Ok(()), |(_, why)| Err(why.clone())))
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
    fn work_ends(&mut self, what: &'static str) {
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
        let waiting: Vec<_> = self
            .still_waiting()
            .map(|w| {
                serde_json::json!({"by": w.by, "command": w.command,
                    "seconds": w.since.elapsed().as_secs()})
            })
            .collect();
        serde_json::json!({
            "waiting": waiting,
            "kept": self.is_open(), "why_not": self.why_not, "note": self.note, "steps": steps,
            "steps_in_all": all.len(),
            "last": stand.map(|s| s.last.0), "check": stand.map(|s| s.last.1.as_str()),
            "noticed": stand.map(|s| s.noticed.as_slice()).unwrap_or_default(),
            "of_the_layers": stand.map(Stand::of_the_layers).unwrap_or_default(),
            "layers_allowed": self.layers_allowed,
            "of_the_picture": stand.and_then(|s| s.of_the_picture.as_deref()),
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
        self.asked = open.asked;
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
        open.is_some_and(|o| at_a_slider || o.fresh || o.answered < o.asked)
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
    pub(super) fn begin(&mut self, path: PathBuf, save: Saver) {
        let found = self.opened.take().and_then(|o| o.try_recv().ok());
        let start = match found {
            None => return,
            Some(Opened::With(start)) => *start,
            Some(Opened::Without(why, can_shut_out)) => {
                self.why_not = Some(why);
                self.can_shut_out = can_shut_out;
                return;
            }
            Some(Opened::AnotherFile(why, before)) => {
                self.why_not = Some(why);
                self.stranger = Some((Instant::now(), before));
                return;
            }
        };
        self.picture.clone_from(&start.picture);
        self.note = start.note.clone().or(self.note.take());
        let stand = start.stand.clone();
        let (ask, asks) = mpsc::channel();
        let (tell, told) = mpsc::channel();
        let repaint = Repaint::default();
        let ended = Ended::default();
        let worker = Worker {
            start,
            history: None,
            shown: Vec::new(),
            seen: None,
            file: None,
            look_again: false,
            before: None,
            save,
            tell,
            repaint: Arc::clone(&repaint),
            answered: self.asked,
            agents: Vec::new(),
            unheard: Default::default(),
            lost: false,
            _ended: RaisedAtTheEnd(ended.clone()),
        };
        let spawned = std::thread::Builder::new()
            .name("strehl-edit-history".into())
            .spawn(move || worker.run(&asks));
        match spawned {
            Ok(_) => {
                self.open = Some(Open {
                    path,
                    ended,
                    ask,
                    told,
                    asked: self.asked,
                    answered: self.asked,
                    before: self.asked,
                    own: false,
                    stand,
                    fresh: false,
                    refused: Vec::new(),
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
        let Some(photograph) = self.path.clone() else {
            return;
        };
        let path = recipe_path(&photograph);
        self.look_whether_layers_are_allowed();
        let bases = Arc::clone(&self.spot_bases);
        let unread = Arc::clone(&self.unread_files);
        let save = move |recipe: &DevelopmentRecipe, ours: &dyn Fn(&str) -> bool| {
            save_recipe_over_ours(&bases, &unread, &path, recipe, ours)
        };
        self.history.begin(photograph, Box::new(save));
        if kept {
            let recipe = self.recipe.clone();
            self.history
                .step(&recipe, "edits kept from a save that failed");
        }
    }

    /// The open photograph lies in this desktop's library: only there can its person
    /// say anything of layers.
    fn library_of_the_photograph(&self) -> Option<&Path> {
        let library = self.history.library.as_deref()?;
        let photograph = self.path.as_deref()?;
        let whole = |p: &Path| std::fs::canonicalize(p).unwrap_or_else(|_| p.into());
        whole(photograph)
            .starts_with(whole(library))
            .then_some(library)
    }

    pub(crate) fn look_whether_layers_are_allowed(&mut self) {
        let edits = self.path.as_ref().map(|photograph| recipe_path(photograph));
        let known = edits.filter(|_| self.history.on && self.library_of_the_photograph().is_some());
        self.history.layers_allowed = known.map(|edits| {
            strehl_edit::refuse_unless_kept(&edits, None, strehl_edit::SETTINGS_WITH_DEBTS).is_ok()
        });
    }

    /// The person says that every Strehl which opens this library keeps layers, or
    /// takes that back. No desktop says so by itself, and none says it for a library
    /// that is not its own.
    pub(crate) fn allow_layers(&mut self, allow: bool) -> anyhow::Result<()> {
        let library = self.library_of_the_photograph().ok_or_else(|| {
            anyhow::anyhow!(
                "The open photograph is not in the library of this window, so nothing can be said \
                 of layers for it here. Open the library that it is in, or a copy of the photograph \
                 in a library for trials"
            )
        })?;
        strehl_edit::allow_layers(library, allow)?;
        self.look_whether_layers_are_allowed();
        let edits = self.path.as_ref().map(|photograph| recipe_path(photograph));
        let nearer = edits.and_then(|edits| strehl_edit::whose_word_counts(&edits));
        anyhow::ensure!(
            self.history.layers_allowed == Some(allow),
            "That is said now for the whole library. But {} in {} lies nearer to this photograph, \
             says {}, and counts before it. Somebody put it there for that folder: take it away \
             if it is not meant",
            strehl_edit::LIBRARY_KEEPS,
            nearer.unwrap_or_default(),
            if allow { "no" } else { "yes" }
        );
        Ok(())
    }

    /// Another program has laid a layer that this window does not show yet, or cannot
    /// show: an export from here would not have what the settings file says. In words
    /// that end a sentence. One that is shown and not in the file is in the export.
    pub(crate) fn lacks_a_layer_on_disk(&self) -> Option<String> {
        let file = recipe_path(self.path.as_ref()?);
        let bytes = std::fs::read(&file).ok()?;
        // Cheap for the many without a layer: no such name is in them.
        if !bytes.windows(8).any(|w| w == b"\"layers\"") {
            return None;
        }
        {
            let bases = self
                .spot_bases
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner);
            // The file that this session read or wrote: what is shown is newer.
            if let Some(SpotsBasis::Read(known)) = bases.get(&file)
                && *known == sha256_hex(&bytes)
            {
                return None;
            }
        }
        let found: serde_json::Value = serde_json::from_slice(&bytes).ok()?;
        let of = |layer: &serde_json::Value| {
            ["id", "sha256", "curve", "strength", "marks", "owed"].map(|k| {
                let value = layer.get(k).cloned().unwrap_or_default();
                value
                    .as_f64()
                    .map_or(value.to_string(), |n| format!("{n:.4}"))
            })
        };
        let there: Vec<_> = found["layers"]
            .as_array()
            .into_iter()
            .flatten()
            .map(of)
            .collect();
        let here = serde_json::to_value(&self.recipe.layers).ok()?;
        let here: Vec<_> = here.as_array().into_iter().flatten().map(of).collect();
        let lacks = there.iter().any(|layer| !here.contains(layer));
        lacks.then(|| match self.history.on {
            // Nothing looks any more, so no moment brings it.
            true if !self.history.is_open() => format!(
                "another program has laid a layer on this photograph, and this window does not show \
                 it: its history is not used here since it was opened{}. Open the photograph again, \
                 and it is shown",
                match self.history.can_shut_out {
                    true => ". Develop says why, and can shut out the damaged line",
                    false => "",
                }
            ),
            true => "another program has laid a layer on this photograph, and this window does not \
                     show it yet. It looks once a second: ask again in a moment"
                .to_owned(),
            false => format!(
                "this photograph's settings file changed after Strehl read it: {}. An export from here \
                 would be without them, and nobody would see it",
                super::unread::LAYERS_WITHOUT_HISTORY
            ),
        })
    }

    /// Take in what the thread said.
    fn hear(&mut self, (answered, told): (u64, Told)) {
        let Some(open) = &mut self.history.open else {
            return;
        };
        open.answered = answered;
        self.history.waiting.retain(|w| w.ask > answered);
        if !matches!(told, Told::Closed(..)) {
            self.history.unanswered.retain(|(n, _)| *n > answered);
        }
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
                open.refused.push((answered, why.clone()));
                let old = open.refused.len().saturating_sub(16);
                open.refused.drain(..old);
                self.history.note = Some(why);
            }
            Told::Note(note) => self.history.note = Some(note),
            Told::Nothing => {}
            Told::Closed(why, way) => {
                self.history.stranger = match way {
                    Way::Belongs(before) => Some((Instant::now(), before)),
                    _ => None,
                };
                self.history.can_shut_out = way == Way::ShutOut;
                self.history.open = None;
                self.history.why_not = Some(why);
                // The edits that met the damage are shown and saved. Without this
                // nothing would take them back.
                let kept = std::mem::take(&mut self.history.unanswered);
                self.undo.extend(kept.into_iter().map(|(_, before)| before));
                self.undo.drain(..self.undo.len().saturating_sub(64));
                self.redo.clear();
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
            // A layer that was lost takes the library's word back.
            let stand = self.history.stand();
            if stand.is_some_and(|s| !s.noticed.is_empty()) {
                self.look_whether_layers_are_allowed();
            }
        }
        self.show_what_stands();
    }

    /// No export from here of a picture that carries marks: the record beside it
    /// says them. The master of an earlier merge is asked for its own, and the
    /// history is too: a render may have written over the record since. Nor of one
    /// whose layer has no pixels: the asker hears it at once, not from the job. Nor one
    /// without a layer that the settings file has by now, or on another light than the
    /// steps were made on.
    pub(crate) fn refuse_without_marks(&self) -> anyhow::Result<()> {
        let Some(photo) = &self.path else {
            return Ok(());
        };
        if let Some(why) = self.lacks_a_layer_on_disk() {
            anyhow::bail!("Not exported, {why}");
        }
        if let Some(why) = self.without_its_linear_master() {
            anyhow::bail!("{why}");
        }
        if let Some(loaded) = &self.loaded {
            let size = [loaded.image.width, loaded.image.height];
            self.recipe.refuse_without_layers(size)?;
        }
        let source = self.loaded.as_ref().map(|loaded| &loaded.source);
        let earlier = source
            .filter(|file| self.history.on && *file != photo && !file.ends_with("master.tiff"));
        let Some(earlier) = earlier else {
            return strehl_cli::recipe_run::refuse_without_marks(photo);
        };
        strehl_cli::recipe_run::refuse_picture_without_marks(earlier)?;
        let stand = self.history.stand();
        let marks = stand.map(|s| s.marks_of_the_picture.join(", "));
        let marks = marks.unwrap_or_default();
        anyhow::ensure!(
            marks.is_empty(),
            "This photograph is on the master of an earlier merge, {}, which is marked {marks} in \
             its history. An export from here would lose that",
            earlier.file_name().unwrap_or_default().to_string_lossy()
        );
        Ok(())
    }

    /// The steps were made on the light of a linear master that is gone: what is shown
    /// is the photograph itself, which has its tone already.
    pub(crate) fn without_its_linear_master(&self) -> Option<String> {
        let gone = self.history.stand()?.linear_gone.as_ref()?;
        let shown = &self.loaded.as_ref()?.source;
        // One that was read while the master still lay there is right.
        (Some(shown) == self.path.as_ref()).then(|| {
            format!(
                "Nothing was exported: {gone}, which has its tone already, under steps that were made \
                 on linear light. Put that master.tiff back and open the photograph again"
            )
        })
    }

    /// The person says that this is the same photograph, merged again. The new
    /// master becomes a step, in the thread that opens it.
    pub(crate) fn belongs_here(&mut self) {
        self.history.word = Word::Belongs;
        self.open_again();
    }

    /// The person shuts out the damaged lines, so that the others go on. That too is done
    /// in the thread that opens the photograph.
    pub(crate) fn shut_out_damaged_lines(&mut self) {
        self.history.word = Word::ShutOut;
        self.open_again();
    }

    /// Open the photograph anew, where its master changed: another one is asked for
    /// by its steps, or somebody has said that the new one belongs to it. Not while
    /// a hand is at work, and not while something is on its way to the history.
    pub(crate) fn follow_the_master(&mut self, ctx: &egui::Context) {
        let busy = self.pending_edit.is_some() || self.drag.is_some() || self.loaded.is_none();
        if busy || self.loading.is_some() || self.exporting.is_some() {
            return;
        }
        let another = match (&self.history.open, &mut self.history.stranger) {
            (Some(open), _) => {
                !open.fresh && open.answered == open.asked && self.history.wants_another_picture()
            }
            (None, Some((looked, stat))) => {
                ctx.request_repaint_after(LOOK);
                if looked.elapsed() < LOOK {
                    return;
                }
                *looked = Instant::now();
                let now = |path: &PathBuf| history_stat(&recipe_path(path));
                self.path.as_ref().map(now) != Some(*stat)
            }
            _ => false,
        };
        if another {
            self.open_again();
        }
    }

    fn open_again(&mut self) {
        if let Some(path) = self.path.clone() {
            self.reset_document();
            self.open(path);
        }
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
        // The same layers are another picture when one of their files is gone.
        let same = strehl_edit::history::same_settings(&stand.settings, &self.recipe)
            && stand.settings.layers == self.recipe.layers;
        if !same {
            self.recipe = stand.settings.clone();
            self.changed();
            self.reconcile_selection();
        }
        // An agent's command selected what it made, and that is here now.
        let made = self.history.select.take();
        self.selected = self.selected.take().or(made);
        self.reconcile_selection();
    }

    /// Nothing is on its way to the history, of this photograph or of one that
    /// was left, and what stands is shown and saved. If not, this hurries it.
    pub(crate) fn history_rests(&mut self) -> bool {
        if self.history.is_open() {
            self.commit_edit();
            let unsaved = !self.save_failed
                && self.changed.is_some()
                && self.saved_revision != Some(self.revision);
            if self.saving.is_some() || unsaved || self.history.waits_to_save(false) {
                let due = Instant::now().checked_sub(Duration::from_secs(1));
                self.changed = self.changed.and(due);
                return false;
            }
        }
        self.history.leaving.is_empty()
    }

    /// The photograph is left: its thread does what was asked, saves and ends, and
    /// the window goes on at once. `false` if it has no such thread.
    pub(super) fn leave_history(&mut self) -> bool {
        if !self.history.is_open() {
            return false;
        }
        self.commit_edit();
        // A refusal that is heard only now was never shown: the window has the edit.
        let mut lost = false;
        while let Some(told) = self
            .history
            .open
            .as_ref()
            .and_then(|o| o.told.try_recv().ok())
        {
            let own = self.history.unanswered.iter().any(|(n, _)| *n == told.0);
            lost |= own && matches!(told.1, Told::Refused(..));
            self.hear(told);
        }
        let unsaved = self.loaded.is_some()
            && (self.saved_revision != Some(self.revision) || self.history.waits_to_save(false));
        let Some(open) = self.history.open.take() else {
            return false; // it had closed: the window saves, as without a history
        };
        // A save that is on its way comes before this in the thread's order.
        self.saving = None;
        let (answer, left) = mpsc::channel();
        let ask = Ask::Leave {
            recipe: Box::new(self.recipe.clone()),
            unsaved,
            lost,
            answer,
        };
        if open.ask.send(ask).is_err() {
            return false;
        }
        self.history.leaving.push(Leaving {
            path: open.path,
            shown: Box::new(self.recipe.clone()),
            left,
            ended: open.ended,
        });
        true
    }

    /// What became of the photographs that were left; `most` is how long to wait
    /// for each. Edits that could not be saved are kept, as after any failed save.
    pub(super) fn poll_left(&mut self, most: Duration) -> anyhow::Result<()> {
        let mut failed = None;
        for one in std::mem::take(&mut self.history.leaving) {
            let left = match one.left.recv_timeout(most) {
                Ok(left) => left,
                Err(RecvTimeoutError::Timeout) => {
                    self.history.leaving.push(one);
                    continue;
                }
                Err(RecvTimeoutError::Disconnected) => Left {
                    recipe: one.shown,
                    saved: Err(format!("the thread of {} ended", one.path.display())),
                    refused: Vec::new(),
                    lost: None,
                },
            };
            if let Some(why) = left.refused.first() {
                self.error = Some(format!("The history of the last photograph: {why}"));
            }
            // What the file holds is the steps before an edit that was refused, so the
            // edit is kept as after a save that failed.
            let saved = match (left.saved, &left.lost) {
                (Ok(()), Some(_)) => Err(left.refused.first().cloned().unwrap_or_default()
                    + ". That edit is kept, and is there when you open the photograph again"),
                (saved, _) => saved,
            };
            match saved {
                Ok(()) => self.forget_recovery(&one.path),
                Err(why) => {
                    self.recovered_from_disk.remove(&one.path);
                    let kept = left.lost.unwrap_or(left.recipe);
                    self.recoveries.insert(one.path, *kept);
                    let kept = self.persist_recoveries();
                    failed = Some(match kept {
                        Ok(()) => why,
                        Err(also) => format!("{why}. Recovery backup also failed: {also:#}"),
                    });
                }
            }
        }
        failed.map_or(Ok(()), |why| Err(anyhow::anyhow!(why)))
    }

    /// The program ends, and the open photograph is saved.
    pub(super) fn say_what_is_saved(&self) {
        if let Some(open) = &self.history.open {
            let (answer, said) = mpsc::channel();
            let _ = open.ask.send(Ask::SayWhatIsSaved(answer));
            let _ = said.recv_timeout(CLOSE_WAITS);
        }
    }

    /// For the end of the program: the threads of photographs that were left.
    pub(super) fn wait_for_the_left(&mut self) -> anyhow::Result<()> {
        self.poll_left(CLOSE_WAITS)?;
        anyhow::ensure!(
            self.history.leaving.is_empty(),
            "another program holds the history of a photograph that was left"
        );
        Ok(())
    }

    /// Wait until all that was asked is answered, and show it. An error says
    /// what was refused, or that it still goes on. Only where the program ends,
    /// and in tests: no frame waits.
    pub(crate) fn settle_history(&mut self, most: Duration) -> anyhow::Result<()> {
        let until = Instant::now() + most;
        if let Some(open) = &mut self.history.open {
            open.refused.clear();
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
        let refused = self.history.open.as_mut().and_then(|o| o.refused.pop());
        refused.map_or(Ok(()), |(_, why)| Err(anyhow::anyhow!(why)))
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

    /// Work that began earlier ends: what a hand had begun is the hand's, and what
    /// comes now is signed by whoever began that work.
    pub(crate) fn work_ends(&mut self, what: &'static str) {
        if self.history.on {
            self.commit_edit();
        }
        self.history.work_ends(what);
    }

    /// Sign what the running command changes, and nothing after it. An agent's
    /// step is shown when it stands; until then a hand goes on from what it saw.
    pub(crate) fn work_came_in(&mut self) {
        if !self.history.on {
            return;
        }
        self.commit_edit();
        self.history.signer = None;
        if let Some(before) = self.history.before.take() {
            let made = self.selected.clone();
            self.recipe = before;
            self.changed();
            self.reconcile_selection();
            if made != self.selected {
                self.history.select = made;
            }
            if let Some(open) = &self.history.open {
                let _ = open.ask.send(Ask::Back);
            }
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

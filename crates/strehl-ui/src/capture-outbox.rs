//! Lane no-drop (2026-12-17): no control request is lost without a word.
//!
//! The capture client sends one request to the camera host at a time. Before
//! this lane a second request made while one was pending was refused with
//! "Wait for the previous control request", and most automatic callers only
//! wrote that into an error field and went on as if it had been sent: the
//! calibration's first lens move after its hold request was lost that way,
//! and the pass then waited 40 s for a lens that never moved.
//!
//! With `STREHL_REQUEST_QUEUE` on (the default; only `off` turns it off), a
//! request made while one is pending waits here, in order, and the client
//! thread sends it as soon as the one before has its answer:
//! - Stop, Pause and every release go ahead of the requests waiting (never
//!   ahead of the one already sent), and a Stop takes the waiting ordinary
//!   requests with it: they are not sent, and the log says so.
//! - A request a calibration pass made is dropped, with a word, when the pass
//!   ends ([`Outbox::drop_owner`]).
//! - A request that has waited longer than [`MAX_AGE`] is not sent: its
//!   caller has its answer as an error ([`Outbox::outcome`]).
//! - The same request made twice in a row while it waits is kept once.
//! - At most [`MAX_WAITING`] wait; one more is refused with words.
//!
//! Each request's answer (accepted, or the reason it was refused or not sent)
//! is kept by its id for its caller ([`Outbox::outcome`]), and the desktop's
//! log gets a line with a clock time for each request sent, queued, accepted,
//! refused or not sent, for each hold request the host makes of this desktop,
//! and for each answer the desktop posts to one. `off` is the client as
//! before: one request at a time, a second refused, no log lines.
use std::collections::VecDeque;
use std::time::{Duration, Instant};

use serde_json::Value;
use strehl_capture::session::Command;

/// `STREHL_REQUEST_QUEUE`: only `off` (any case) turns the queue off.
pub(crate) fn off(value: Option<&str>) -> bool {
    value.is_some_and(|v| v.trim().eq_ignore_ascii_case("off"))
}

/// The switch as this process has it.
pub(crate) fn on() -> bool {
    !off(std::env::var("STREHL_REQUEST_QUEUE").ok().as_deref())
}

/// Requests waiting at most.
pub(crate) const MAX_WAITING: usize = 16;
/// A request waiting longer is not sent.
pub(crate) const MAX_AGE: Duration = Duration::from_secs(30);
/// Answers kept for their callers.
const OUTCOMES_KEPT: usize = 64;

/// How a waiting request is ordered.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Kind {
    /// In order, behind every request made before it.
    Ordinary,
    /// Ahead of ordinary requests: Pause and the releases.
    First,
    /// Ahead of ordinary requests, which it takes with it: Stop.
    Stop,
}

/// The kind of a camera command.
pub(crate) fn kind_of(command: &Command) -> Kind {
    match command {
        Command::Stop {} => Kind::Stop,
        Command::Pause {}
        | Command::HoldReleaseStanding {}
        | Command::HoldReleaseNow { .. }
        | Command::HoldReleaseLost { .. }
        | Command::HoldRetry { .. } => Kind::First,
        _ => Kind::Ordinary,
    }
}

/// A command in a few words for the log: its op and its arguments, never
/// more than 120 characters. Commands carry no programs and no keys.
pub(crate) fn words(command: &Command) -> String {
    let v = serde_json::to_value(command).unwrap_or(Value::Null);
    let op = v["op"].as_str().unwrap_or("?").to_owned();
    let mut rest = v;
    if let Some(map) = rest.as_object_mut() {
        map.remove("op");
    }
    let args = match &rest {
        Value::Object(m) if m.is_empty() => String::new(),
        Value::Null => String::new(),
        other => format!(" {other}"),
    };
    let mut line = format!("{op}{args}");
    if line.chars().count() > 120 {
        line = line.chars().take(117).collect::<String>() + "...";
    }
    line
}

/// One request waiting.
#[derive(Clone, Debug)]
pub(crate) struct Waiting<W> {
    pub work: W,
    pub kind: Kind,
    /// What it repeats: the same key twice in a row is kept once.
    pub key: String,
    /// The request's id, when it has one (a camera command).
    pub id: Option<String>,
    /// The calibration pass that made it, if one did.
    pub owner: Option<u64>,
    pub since: Instant,
    /// For the log.
    pub words: String,
    /// Made while another request was pending: its revisions are those of
    /// the state before that one, so the client thread sends it with the
    /// state's revisions as they are when it goes (its sequence stays).
    pub behind: bool,
}

/// A request not sent, and why.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct NotSent {
    pub id: Option<String>,
    pub words: String,
    pub why: String,
}

/// The requests waiting, and the answers kept for their callers.
#[derive(Clone, Debug)]
pub(crate) struct Outbox<W> {
    waiting: VecDeque<Waiting<W>>,
    /// The client thread has taken a request and has not had its answer.
    pub sending: bool,
    /// Review finding 1: the revisions (camera, plan) the request being sent
    /// was made at (for one sent with new revisions, those it was made at
    /// before), and, once this desktop's own request was answered with the
    /// host's state, the revisions it was made at and those it caused. Only
    /// a request made at the first may go with the second, and only while
    /// the host's state still shows them: a change made by anyone else lets
    /// the host refuse it, as on main.
    pub in_flight_made: Option<(u64, u64)>,
    pub own: Option<((u64, u64), (u64, u64))>,
    /// Each answered request's id and its error (`None`: accepted).
    outcomes: VecDeque<(String, Option<String>)>,
    /// Hold requests of the host already written to the log.
    seen_hold_requests: VecDeque<u64>,
}

impl<W> Default for Outbox<W> {
    fn default() -> Self {
        Self {
            waiting: VecDeque::new(),
            sending: false,
            in_flight_made: None,
            own: None,
            outcomes: VecDeque::new(),
            seen_hold_requests: VecDeque::new(),
        }
    }
}

impl<W> Outbox<W> {
    pub fn len(&self) -> usize {
        self.waiting.len()
    }
    pub fn is_empty(&self) -> bool {
        self.waiting.is_empty()
    }
    /// The waiting requests' pass numbers, in order (third look, T4).
    #[cfg(test)]
    pub fn owners(&self) -> Vec<Option<u64>> {
        self.waiting.iter().map(|w| w.owner).collect()
    }
    /// Takes back the request just put in line (it could not be sent).
    pub fn take_last(&mut self) -> Option<Waiting<W>> {
        self.waiting.pop_back()
    }
    /// The waiting requests' words, in the order they will go.
    pub fn listed(&self) -> Vec<String> {
        self.waiting.iter().map(|w| w.words.clone()).collect()
    }
    /// Puts `item` in line. `Ok(true)`: it waits; `Ok(false)`: the same
    /// request waits last already, so it is kept once. The second value is
    /// what a Stop took out of the line (never sent).
    pub fn push(&mut self, item: Waiting<W>) -> Result<(bool, Vec<NotSent>), String> {
        if self
            .waiting
            .back()
            .is_some_and(|w| w.key == item.key && w.owner == item.owner)
        {
            return Ok((false, Vec::new()));
        }
        let mut taken = Vec::new();
        if item.kind == Kind::Stop {
            let mut kept = VecDeque::new();
            for w in self.waiting.drain(..) {
                if w.kind == Kind::Ordinary {
                    taken.push(NotSent {
                        id: w.id,
                        words: w.words,
                        why: "Stop was asked for first".into(),
                    });
                } else {
                    kept.push_back(w);
                }
            }
            self.waiting = kept;
        }
        if self.waiting.len() >= MAX_WAITING {
            return Err(format!(
                "{} control requests are waiting for the camera host already; wait for it to answer",
                self.waiting.len()
            ));
        }
        match item.kind {
            Kind::Ordinary => self.waiting.push_back(item),
            // Behind the Stops, Pauses and releases already waiting.
            Kind::First | Kind::Stop => {
                let at = self
                    .waiting
                    .iter()
                    .position(|w| w.kind == Kind::Ordinary)
                    .unwrap_or(self.waiting.len());
                self.waiting.insert(at, item);
            }
        }
        for t in &taken {
            self.answer(t.id.as_deref(), Some(format!("Not sent: {}", t.why)));
        }
        Ok((true, taken))
    }
    /// The next request to send at `now`, and those that waited too long
    /// (not sent; their callers get the reason).
    pub fn next(&mut self, now: Instant) -> (Option<Waiting<W>>, Vec<NotSent>) {
        let mut late = Vec::new();
        while let Some(w) = self.waiting.pop_front() {
            if now.duration_since(w.since) > MAX_AGE {
                let why = format!(
                    "it waited over {} s behind earlier requests",
                    MAX_AGE.as_secs()
                );
                self.answer(w.id.as_deref(), Some(format!("Not sent: {why}")));
                late.push(NotSent {
                    id: w.id,
                    words: w.words,
                    why,
                });
                continue;
            }
            return (Some(w), late);
        }
        (None, late)
    }
    /// Takes out every request `owner` made (its pass ended): never sent. A
    /// Stop, a Pause or a release is never taken out, whoever made it
    /// (second review, finding A): it goes.
    pub fn drop_owner(&mut self, owner: u64, why: &str) -> Vec<NotSent> {
        let mut dropped = Vec::new();
        let mut kept = VecDeque::new();
        for w in self.waiting.drain(..) {
            if w.owner == Some(owner) && w.kind == Kind::Ordinary {
                dropped.push(NotSent {
                    id: w.id,
                    words: w.words,
                    why: why.to_owned(),
                });
            } else {
                kept.push_back(w);
            }
        }
        self.waiting = kept;
        for d in &dropped {
            self.answer(d.id.as_deref(), Some(format!("Not sent: {why}")));
        }
        dropped
    }
    /// Keeps a request's answer for its caller.
    pub fn answer(&mut self, id: Option<&str>, error: Option<String>) {
        let Some(id) = id else {
            return;
        };
        if self.outcomes.len() >= OUTCOMES_KEPT {
            self.outcomes.pop_front();
        }
        self.outcomes.push_back((id.to_owned(), error));
    }
    /// The answer to request `id`: `None` while it has none; `Some(None)`
    /// accepted; `Some(Some(why))` refused or not sent.
    pub fn outcome(&self, id: &str) -> Option<Option<&str>> {
        self.outcomes
            .iter()
            .rev()
            .find(|(i, _)| i == id)
            .map(|(_, e)| e.as_deref())
    }
    /// The host's hold requests of this desktop not yet written to the log.
    pub fn new_hold_requests(&mut self, state: &Value) -> Vec<String> {
        let mut lines = Vec::new();
        for r in state["holds"]["desktop_requests"]
            .as_array()
            .into_iter()
            .flatten()
        {
            let Some(id) = r["id"].as_u64() else {
                continue;
            };
            if self.seen_hold_requests.contains(&id) {
                continue;
            }
            if self.seen_hold_requests.len() >= OUTCOMES_KEPT {
                self.seen_hold_requests.pop_front();
            }
            self.seen_hold_requests.push_back(id);
            let to = r["desktop"]
                .as_str()
                .map_or(String::new(), |d| format!(" (to desktop {})", short(d)));
            lines.push(format!(
                "hold request {id} from the host: {} {}{to}",
                r["action"].as_str().unwrap_or("?"),
                r["name"].as_str().unwrap_or("?")
            ));
        }
        lines
    }
}

/// One line in the desktop's log, with the local clock time: on its standard
/// error (which the control helper keeps beside the session file) and in
/// its own file, [`log_path`] (review finding 4: a desktop started from its
/// shortcut has no standard error). Written by a thread of its own; a line
/// that cannot wait (more than [`LOG_QUEUE`] behind) is counted and said
/// with the next one.
pub(crate) fn log(line: &str) {
    let now = chrono::Local::now();
    eprintln!("{} capture request {line}", now.format("%H:%M:%S%.3f"));
    if let Some(tx) = log_sender() {
        let mut text = format!("{} {line}", now.format("%Y-%m-%d %H:%M:%S%.3f"));
        let missed = LOG_MISSED.swap(0, std::sync::atomic::Ordering::Relaxed);
        if missed > 0 {
            text = format!(
                "({missed} lines before this one were not written: the log was busy)\n{text}"
            );
        }
        if tx.try_send(LogMsg::Line(text)).is_err() {
            LOG_MISSED.fetch_add(1 + missed, std::sync::atomic::Ordering::Relaxed);
        }
    }
}

/// The request log's file: `%LOCALAPPDATA%\Strehl\logs\capture-requests.log`
/// (the desktop's own folder; a test desktop started with a scratch
/// LOCALAPPDATA writes into that). Past [`LOG_MAX`] bytes it becomes
/// `capture-requests.1.log` (the one before is replaced) and a new file
/// starts, so at most twice that is kept.
pub(crate) fn log_path() -> std::path::PathBuf {
    super::local_data()
        .join("Strehl")
        .join("logs")
        .join("capture-requests.log")
}
/// The request log's size before it is turned over.
pub(crate) const LOG_MAX: u64 = 1024 * 1024;
/// Lines waiting for the log's thread at most.
pub(crate) const LOG_QUEUE: usize = 4096;
static LOG_MISSED: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
static LOG_FILE: std::sync::OnceLock<Option<std::sync::mpsc::SyncSender<LogMsg>>> =
    std::sync::OnceLock::new();
enum LogMsg {
    Line(String),
    Flush(std::sync::mpsc::SyncSender<()>),
}

/// The log thread, started with the first line (never in unit tests, which
/// must not write into this machine's LOCALAPPDATA).
fn log_sender() -> Option<&'static std::sync::mpsc::SyncSender<LogMsg>> {
    if cfg!(test) {
        return None;
    }
    LOG_FILE
        .get_or_init(|| {
            let (tx, rx) = std::sync::mpsc::sync_channel(LOG_QUEUE);
            let path = log_path();
            std::thread::Builder::new()
                .name("capture-request-log".into())
                .spawn(move || write_log(&rx, &path, LOG_MAX))
                .ok()?;
            Some(tx)
        })
        .as_ref()
}

/// The log thread: appends what comes, flushes when nothing more waits,
/// turns the file over past `max` bytes.
fn write_log(rx: &std::sync::mpsc::Receiver<LogMsg>, path: &std::path::Path, max: u64) {
    use std::io::Write;
    let open = || -> Option<std::io::BufWriter<std::fs::File>> {
        std::fs::create_dir_all(path.parent()?).ok()?;
        std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(path)
            .ok()
            .map(std::io::BufWriter::new)
    };
    let mut file = open();
    while let Ok(first) = rx.recv() {
        let mut acks = Vec::new();
        for msg in std::iter::once(first).chain(std::iter::from_fn(|| rx.try_recv().ok())) {
            match msg {
                LogMsg::Line(text) => {
                    if let Some(f) = file.as_mut() {
                        let _ = writeln!(f, "{text}");
                    }
                }
                LogMsg::Flush(ack) => acks.push(ack),
            }
        }
        if let Some(f) = file.as_mut() {
            let _ = f.flush();
        }
        for ack in acks {
            let _ = ack.try_send(());
        }
        if std::fs::metadata(path).is_ok_and(|m| m.len() > max) {
            drop(file.take());
            let _ = std::fs::rename(path, path.with_file_name("capture-requests.1.log"));
            file = open();
        } else if file.is_none() {
            file = open();
        }
    }
}

/// Waits at most `wait` for the log's lines so far to reach its file (the
/// desktop's close). Nothing when no line was ever logged.
pub(crate) fn flush_log(wait: Duration) {
    if let Some(tx) = LOG_FILE.get().and_then(Option::as_ref) {
        let (ack, done) = std::sync::mpsc::sync_channel(1);
        if tx.try_send(LogMsg::Flush(ack)).is_ok() {
            let _ = done.recv_timeout(wait);
        }
    }
}

/// A short form of a request id for the log.
pub(crate) fn short(id: &str) -> &str {
    &id[..id.len().min(8)]
}

#[cfg(test)]
#[path = "capture-outbox-tests.rs"]
mod tests;

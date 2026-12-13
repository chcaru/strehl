//! Stacking during capture.
//!
//! While a capture is being written to this PC, the engine's `follow` checks
//! each focal plane as soon as every one of its RAWs has a durable receipt:
//! it decodes the plane, checks a four-shot group exactly as the stack will,
//! and measures the plane's alignment pairs. Those measurements go to the
//! shared engine cache (the group and alignment-edge journals), so the stack
//! that closes the capture reads them instead of measuring again, and its
//! photograph is the one an offline stack of the same folder makes.
//!
//! The checker runs in its own process at below-normal priority, so the
//! receiver, the camera link and this window keep the machine first. Its
//! per-plane journal (also in the cache) is the progress shown here, and lets
//! a restarted checker resume.
use anyhow::{Context, Result};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet, HashSet},
    fs,
    io::{Read, Seek, SeekFrom, Write},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    time::{Duration, Instant},
};

/// A run whose records have not changed for this long, with the camera not
/// capturing, is no longer followed.
pub(crate) const ABANDONED: Duration = Duration::from_secs(600);
/// With error correction the camera host holds focus until a group's check
/// arrives, so the journal is read often and the checker polls quickly.
const POLL: Duration = Duration::from_millis(200);
const FOLLOW_INTERVAL_MS: &str = "250";

/// The most planes whose journal lines [`Progress::planes`] keeps: above a
/// 6,000-plane stack. Beyond it the lowest planes are dropped first; the
/// counts still cover every plane.
pub(crate) const MAX_PLANE_RECORDS: usize = 8192;
/// The most journal bytes one poll reads. A plane's line is under 2 KiB,
/// so a restarted desktop catches up with a long run in a few seconds while
/// no frame waits on a large read.
const JOURNAL_STEP: u64 = 64 * 1024;

/// What the checker has recorded for a run so far.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Progress {
    /// Focal planes checked (decoded, and for four-shot groups measured).
    pub checked: usize,
    /// Four-shot groups the stack will assemble.
    pub passed: usize,
    /// Planes the stack will not assemble as recorded: a group it demotes, a
    /// plane that failed to decode, or (once the capture ended) one whose
    /// RAWs never all arrived.
    pub attention: usize,
    /// Focus positions of the planes worth taking again, ascending.
    pub retake: Vec<u64>,
    /// Alignment pairs measured while capturing.
    pub align_pairs: u64,
    /// Planes taken again during the capture (error correction).
    pub retaken: usize,
    /// The planes taken again (more than one group recorded).
    pub retaken_planes: BTreeSet<u64>,
    /// Each plane's last journal line, by plane: its `verdict`, `reason`,
    /// `retake`, `target`, `group_id`, member `names`, `seconds` and
    /// `align_seconds` as the engine wrote them. The newest
    /// [`MAX_PLANE_RECORDS`] planes.
    pub planes: BTreeMap<u64, Value>,
    /// Every checked group in the order the checker wrote it: a plane's
    /// first try and each retake are separate items (the in-flight feed).
    /// The newest [`MAX_FEED_ITEMS`].
    pub feed: Vec<FeedItem>,
    /// Groups checked beyond each plane's first: the retakes taken.
    pub retakes: usize,
    /// Each plane's outcome so far, by how it got there.
    pub tally: Tally,
    /// Plan X5: sites at the pin in each plane's latest base group (in the
    /// subject when the capture has one; `pinned_scope` says), by plane.
    pub pinned: BTreeMap<u64, u64>,
    /// Plan X3/X5: each plane's latest highlight (or shadow) group line,
    /// kept apart from its base group: never a retake, never the plane.
    pub tiers: BTreeMap<u64, Value>,
    /// C1, V3: sentinel groups checked (repeats of a plane for the drift
    /// record), kept out of the plane's lines and the highlight groups.
    pub sentinels: usize,
    /// Lane frame-blur (`STREHL_FOLLOW_SMEAR`, default off): each plane's
    /// four-shot group as last checked, whether a member was smeared along
    /// one direction. Only planes the checker judged; empty with the switch
    /// off.
    pub smear: BTreeMap<u64, bool>,
    /// The verdicts the checker recorded at the end of its sessions (its
    /// `stack_smear` lines), and which one still stands for the journal as
    /// read (`strehl_cli::follow_smear::RecordTracker`).
    pub smear_record: strehl_cli::follow_smear::RecordTracker,
}

impl Progress {
    /// The stack's "moved while shooting" line, once the checker has judged
    /// enough planes and at least half carry a smeared frame (the engine's
    /// rule, `strehl_cli::follow_smear::stack_words`); `None` otherwise,
    /// which never means the stack was still.
    pub fn smear_words(&self) -> Option<String> {
        // The checker's own record wins while it stands: it counted the
        // groups the stack uses, and nothing has been checked since.
        if let Some(recorded) = self.smear_record.words() {
            return recorded;
        }
        let flagged = self.smear.values().filter(|&&f| f).count();
        strehl_cli::follow_smear::stack_words(self.smear.len(), flagged)
    }
    /// Planes whose base group pinned sites and no highlight group holds
    /// them yet (one that pinned too counts as not holding them), and the
    /// sites pinned there, ascending by plane.
    pub fn unheld_highlights(&self) -> (Vec<u64>, u64) {
        let mut planes = Vec::new();
        let mut sites = 0;
        for (&plane, &n) in &self.pinned {
            let held = self
                .tiers
                .get(&plane)
                .is_some_and(|v| v["pinned"].as_u64() == Some(0));
            if n > 0 && !held {
                planes.push(plane);
                sites += n;
            }
        }
        (planes, sites)
    }
    /// Planes whose highlight group still pinned: a shorter one is due.
    pub fn highlights_still_pinned(&self) -> Vec<u64> {
        self.tiers
            .iter()
            .filter(|(_, v)| {
                v["tier"] == "highlight" && v["pinned"].as_u64().is_some_and(|n| n > 0)
            })
            .map(|(&p, _)| p)
            .collect()
    }
}

/// The most feed items [`Progress::feed`] keeps: every group of a
/// 6,000-plane stack with every plane retaken twice fits; beyond it the
/// oldest are dropped (the counts still cover every plane).
pub(crate) const MAX_FEED_ITEMS: usize = 32_768;

/// A checked group's verdict (`strehl follow`'s `verdict`).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) enum Verdict {
    /// A four-shot group the stack assembles.
    #[default]
    Pass,
    /// A single shot, decoded and aligned.
    Decoded,
    /// A four-shot group the stack folds to its first shot.
    Demote,
    /// A refused four-shot group the stack rebuilds from where its shots
    /// landed (survey N11: `demote` with `rebuilt`); not taken again.
    Rebuilt,
    /// Not readable.
    Failed,
    /// Its RAWs did not all arrive.
    Incomplete,
    /// A verdict this desktop does not know.
    Other,
}

impl Verdict {
    pub fn of(verdict: &str) -> Self {
        match verdict {
            "pass" => Self::Pass,
            "decoded" => Self::Decoded,
            "demote" => Self::Demote,
            "failed" => Self::Failed,
            "incomplete" => Self::Incomplete,
            _ => Self::Other,
        }
    }
    /// A checker line's verdict: `verdict`, and `rebuilt` on a refused
    /// group the stack rebuilds.
    pub fn of_line(v: &Value) -> Self {
        match Self::of(v["verdict"].as_str().unwrap_or("")) {
            Self::Demote if v["rebuilt"] == true => Self::Rebuilt,
            other => other,
        }
    }
    /// The stack uses the group's four shots (as taken, or rebuilt).
    pub fn passed(self) -> bool {
        matches!(self, Self::Pass | Self::Decoded | Self::Rebuilt)
    }
}

/// One checked group, as the feed shows it.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct FeedItem {
    pub plane: u64,
    /// 1 for the plane's first group, 2 for its first retake, ...
    pub attempt: u32,
    pub verdict: Verdict,
    /// The checker asked for another try (`retake`).
    pub retake: bool,
    /// The engine's reason, as it wrote it.
    pub reason: Option<Arc<str>>,
    /// How long the check took.
    pub seconds: Option<f32>,
    pub target: Option<u16>,
    /// Members in the group (4 for a four-shot group).
    pub members: u8,
    /// The group's first RAW (`names[0]`).
    pub first: Option<Arc<str>>,
    /// How many items later the plane's next try is, once it was checked.
    pub next: Option<u32>,
}

impl FeedItem {
    fn of(v: &Value, plane: u64, attempt: u32) -> Self {
        Self {
            plane,
            attempt,
            verdict: Verdict::of_line(v),
            retake: v["retake"] == true,
            reason: v["reason"].as_str().map(Arc::from),
            seconds: v["seconds"].as_f64().map(|s| s as f32),
            target: v["target"].as_u64().and_then(|t| u16::try_from(t).ok()),
            members: v["members"]
                .as_u64()
                .map_or(0, |m| u8::try_from(m).unwrap_or(u8::MAX)),
            first: v["names"][0].as_str().map(Arc::from),
            next: None,
        }
    }
}

/// Each plane's outcome, by its last checked group and how many it had.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Tally {
    /// Planes in the journal.
    pub planes: usize,
    /// Passed with their first group.
    pub first_try: usize,
    /// Failed, retaken, and a retake passed.
    pub retake_passed: usize,
    /// Retaken, and the last try failed too: the stack folds it to that
    /// try's first shot.
    pub retake_failed: usize,
    /// Failed once and not retaken (the checker does not ask for a retake
    /// of that failure): folded to its first shot.
    pub not_retaken: usize,
    /// The last try failed and asked for a retake the host can still take
    /// (fewer retakes so far than the run's limit, [`Tally::max`]).
    pub asked: usize,
    /// Its RAWs did not all arrive.
    pub incomplete: usize,
    /// Of the passed planes (first try or retake), those whose last try was
    /// refused and is rebuilt from where its shots landed (N11).
    pub rebuilt: usize,
    /// The run's limit on error correction's retakes of a plane, which the
    /// counts above are resolved by (h-retake; 2 unless told).
    pub max: usize,
    /// The raw counts the resolved ones come from: planes whose last try
    /// failed and asked for a retake, by tries (index `min(tries, 7)`), and
    /// those whose last try failed without asking, after a retake or not.
    asked_by_tries: [usize; 8],
    kept_after_retake: usize,
    kept_first: usize,
}

/// A plane's last line and how many groups it had: what the tally counts.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct Outcome {
    verdict: Verdict,
    retake: bool,
    attempts: u32,
}

impl Default for Tally {
    fn default() -> Self {
        Self {
            planes: 0,
            first_try: 0,
            retake_passed: 0,
            retake_failed: 0,
            not_retaken: 0,
            asked: 0,
            incomplete: 0,
            rebuilt: 0,
            max: strehl_capture::worker::MAX_RETAKES,
            asked_by_tries: [0; 8],
            kept_after_retake: 0,
            kept_first: 0,
        }
    }
}

impl Tally {
    fn add(&mut self, o: Outcome, by: isize) {
        let slot = if o.verdict.passed() {
            if o.attempts > 1 {
                &mut self.retake_passed
            } else {
                &mut self.first_try
            }
        } else if o.verdict == Verdict::Incomplete {
            &mut self.incomplete
        } else if o.retake {
            &mut self.asked_by_tries[(o.attempts as usize).clamp(1, 7)]
        } else if o.attempts > 1 {
            &mut self.kept_after_retake
        } else {
            &mut self.kept_first
        };
        *slot = slot.saturating_add_signed(by);
        if o.verdict == Verdict::Rebuilt {
            self.rebuilt = self.rebuilt.saturating_add_signed(by);
        }
        self.planes = self.planes.saturating_add_signed(by);
        self.resolve(self.max);
    }
    /// The counts for a run that retakes a plane at most `max` times: a
    /// last try asking for a retake is still to be retaken while the plane
    /// has had fewer than `max` retakes (at most `max` tries); past that
    /// it failed every try (or, with no retakes allowed, was not retaken).
    pub fn resolve(&mut self, max: usize) {
        self.max = max;
        let (mut asked, mut exhausted_after, mut exhausted_first) = (0, 0, 0);
        for (tries, n) in self.asked_by_tries.iter().enumerate().skip(1) {
            if tries <= max {
                asked += n;
            } else if tries > 1 {
                exhausted_after += n;
            } else {
                exhausted_first += n;
            }
        }
        self.asked = asked;
        self.retake_failed = self.kept_after_retake + exhausted_after;
        self.not_retaken = self.kept_first + exhausted_first;
    }
    /// The resolved counts in order: planes, first try, retake passed,
    /// retake failed, not retaken, asked, incomplete.
    #[cfg(test)]
    pub fn counts(&self) -> [usize; 7] {
        [
            self.planes,
            self.first_try,
            self.retake_passed,
            self.retake_failed,
            self.not_retaken,
            self.asked,
            self.incomplete,
        ]
    }
    /// Planes the check refused and that were not (or no longer) taken
    /// again: the default assembly will not take them. Not all of them end
    /// as one shot: the render rebuilds a refused group from where its shots
    /// landed (survey N11) wherever it can place its members, which the check
    /// does not measure (it marks only a slip `rebuilt`). On the rig's case g
    /// of 2026-12-11 the check refused 20 planes and the render rebuilt 9.
    pub fn single_shot(&self) -> usize {
        self.retake_failed + self.not_retaken
    }

    /// The checks' words for [`Self::single_shot`], or `None` for none:
    /// what the check knows (refused) and what the render will do with them,
    /// not a count of one-shot planes it cannot know.
    pub fn refused_words(&self) -> Option<String> {
        let n = self.single_shot();
        (n > 0)
            .then(|| format!("{n} refused, rebuilt where the shots can be placed, else one shot"))
    }
    /// Planes taken again at least once.
    pub fn retaken(&self) -> usize {
        self.retake_passed + self.retake_failed
    }
}

/// For the in-flight screen's last planes and rail (Studio 2, 7.4).
#[allow(dead_code)]
impl Progress {
    /// The journal line of `plane`, if kept.
    pub fn plane(&self, plane: u64) -> Option<&Value> {
        self.planes.get(&plane)
    }
    /// The newest `n` planes (highest plane numbers), newest first.
    pub fn latest(&self, n: usize) -> impl Iterator<Item = (&u64, &Value)> {
        self.planes.iter().rev().take(n)
    }
}

/// What one plane's last line adds to the counts.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct Counted {
    checked: bool,
    passed: bool,
    attention: bool,
    /// The plane's focus position, when it is worth taking again.
    retake: Option<u64>,
    align_pairs: u64,
}

impl Counted {
    fn of(v: &Value) -> Self {
        let verdict = v["verdict"].as_str().unwrap_or("");
        let rebuilt = Verdict::of_line(v) == Verdict::Rebuilt;
        Self {
            checked: verdict != "incomplete",
            passed: verdict == "pass" || rebuilt,
            attention: verdict != "pass" && verdict != "decoded" && !rebuilt,
            retake: v["target"].as_u64().filter(|_| v["retake"] == true),
            align_pairs: v["align_pairs"].as_u64().unwrap_or(0),
        }
    }
}

/// Reads the checker's journal as it grows: one JSON line per checked
/// group, a later line for a plane (its retake) replacing an earlier one, as
/// the stack uses the plane's last group. Only complete lines are taken; a
/// line still being written is kept and read again with its end. The
/// [`Progress`] is kept up to date line by line: reading a new line costs
/// the same at plane 10 as at plane 6,000.
#[derive(Default)]
pub(crate) struct JournalReader {
    /// Bytes of the journal consumed.
    offset: u64,
    /// The start of a line whose end has not been written yet.
    partial: Vec<u8>,
    progress: Progress,
    /// Every plane's contribution to the counts (small; never dropped).
    counted: BTreeMap<u64, Counted>,
    /// The groups recorded per plane: more than one means it was retaken.
    groups: BTreeMap<u64, BTreeSet<String>>,
    /// Each plane's tries so far, its last line's outcome, and its last
    /// feed item (counted from the first item ever made).
    tries: BTreeMap<u64, (Outcome, usize)>,
    /// Feed items dropped from the front ([`MAX_FEED_ITEMS`]).
    dropped: usize,
}

impl JournalReader {
    /// The run's limit on retakes of a plane (h-retake): the tally's counts
    /// are resolved by it. `true` when it changed.
    pub fn set_max_retakes(&mut self, max: usize) -> bool {
        if self.progress.tally.max == max {
            return false;
        }
        self.progress.tally.resolve(max);
        true
    }
    /// Takes the next bytes of the journal; returns the complete lines read,
    /// parsed (the caller relays their verdicts).
    pub fn feed(&mut self, bytes: &[u8]) -> Vec<Value> {
        self.offset += bytes.len() as u64;
        self.partial.extend_from_slice(bytes);
        let Some(end) = self.partial.iter().rposition(|b| *b == b'\n') else {
            return Vec::new();
        };
        let rest = self.partial.split_off(end + 1);
        let complete = std::mem::replace(&mut self.partial, rest);
        let lines: Vec<Value> = complete
            .split(|b| *b == b'\n')
            .filter_map(|line| serde_json::from_slice::<Value>(line).ok())
            .collect();
        self.take(&lines);
        lines
    }
    /// The last line, once the journal is known to be finished, even without
    /// its newline.
    pub fn flush(&mut self) -> Vec<Value> {
        let line = std::mem::take(&mut self.partial);
        let lines: Vec<Value> = serde_json::from_slice::<Value>(&line)
            .ok()
            .into_iter()
            .collect();
        self.take(&lines);
        lines
    }
    fn take(&mut self, lines: &[Value]) {
        let p = &mut self.progress;
        let mut retakes_changed = false;
        for v in lines {
            // Lane frame-blur: every line goes past the record tracker (a
            // plane line after a record retires it); a record line is no
            // plane.
            if p.smear_record.take(v) {
                continue;
            }
            let Some(plane) = v["plane"].as_u64() else {
                continue;
            };
            // C1, V3: a sentinel group repeats a plane to measure drift; it
            // is neither the plane nor its highlight groups.
            if v["tier"] == "sentinel" {
                p.sentinels += 1;
                continue;
            }
            // Plan X3: a highlight or shadow group is kept apart: it is not
            // a retake and does not stand for the plane.
            if v["tier"].as_str().is_some_and(|t| t != "base") {
                p.tiers.insert(plane, v.clone());
                continue;
            }
            if let Some(n) = v["pinned"].as_u64() {
                p.pinned.insert(plane, n);
            }
            // The plane's latest base group decides: a retake without a
            // verdict ("no witness", one shot, incomplete) leaves the plane
            // not judged, whatever its first group said.
            match v["smear"]["flagged"].as_bool() {
                Some(f) if v["members"] == 4 => {
                    p.smear.insert(plane, f);
                }
                _ => {
                    p.smear.remove(&plane);
                }
            }
            // A line for a group already read (a resumed checker) is not a
            // new try.
            let mut new_try = true;
            if let Some(group) = v["group_id"].as_str() {
                let groups = self.groups.entry(plane).or_default();
                new_try = groups.insert(group.to_owned());
                if new_try && groups.len() == 2 {
                    p.retaken += 1;
                    p.retaken_planes.insert(plane);
                }
            }
            let item = self.dropped + p.feed.len();
            let (before, last) = self.tries.get(&plane).copied().unzip();
            let attempts = before.map_or(0, |o| o.attempts) + u32::from(new_try);
            let outcome = Outcome {
                verdict: Verdict::of_line(v),
                retake: v["retake"] == true,
                attempts: attempts.max(1),
            };
            if let Some(before) = before {
                p.tally.add(before, -1);
            }
            p.tally.add(outcome, 1);
            if new_try {
                if attempts > 1 {
                    p.retakes += 1;
                }
                if let Some(last) = last.filter(|l| *l >= self.dropped) {
                    p.feed[last - self.dropped].next = u32::try_from(item - last).ok();
                }
                p.feed.push(FeedItem::of(v, plane, outcome.attempts));
                self.tries.insert(plane, (outcome, item));
                if p.feed.len() > MAX_FEED_ITEMS {
                    let drop = MAX_FEED_ITEMS / 8;
                    p.feed.drain(..drop);
                    self.dropped += drop;
                }
            } else {
                // The same group again: its item says what the line says.
                if let Some(last) = last.filter(|l| *l >= self.dropped) {
                    let next = p.feed[last - self.dropped].next;
                    p.feed[last - self.dropped] = FeedItem {
                        next,
                        ..FeedItem::of(v, plane, outcome.attempts)
                    };
                }
                self.tries.insert(plane, (outcome, last.unwrap_or(item)));
            }
            let new = Counted::of(v);
            let old = self.counted.insert(plane, new).unwrap_or_default();
            p.checked = p.checked + usize::from(new.checked) - usize::from(old.checked);
            p.passed = p.passed + usize::from(new.passed) - usize::from(old.passed);
            p.attention = p.attention + usize::from(new.attention) - usize::from(old.attention);
            p.align_pairs = p.align_pairs + new.align_pairs - old.align_pairs;
            retakes_changed |= new.retake != old.retake;
            p.planes.insert(plane, v.clone());
            if p.planes.len() > MAX_PLANE_RECORDS {
                p.planes.pop_first();
            }
        }
        if retakes_changed {
            p.retake = self.counted.values().filter_map(|c| c.retake).collect();
            p.retake.sort_unstable();
        }
    }
    pub fn offset(&self) -> u64 {
        self.offset
    }
    /// The counts over every plane read, and the newest planes' lines.
    pub fn progress(&self) -> &Progress {
        &self.progress
    }
}

/// Reads a whole journal (see [`JournalReader`]).
pub(crate) fn progress(journal: &str) -> Progress {
    let mut reader = JournalReader::default();
    reader.feed(journal.as_bytes());
    reader.flush();
    reader.progress
}

#[derive(Clone, Debug, PartialEq)]
pub(crate) enum State {
    Running,
    /// Every recorded plane is checked and the capture has ended.
    Finished,
    Failed(String),
    Stopped(String),
}

pub(crate) struct Follower {
    pub run: PathBuf,
    pub log: PathBuf,
    child: Option<crate::jobs::OwnedChild>,
    /// Another process (another Strehl window, or `strehl follow`) holds the
    /// run's lock: this one only shows its progress.
    pub observing: bool,
    pub state: State,
    /// The journal reader thread's output (spec 5.2: the UI thread reads no
    /// file while a capture is followed).
    shared: Arc<ReaderShared>,
    progress: Arc<Progress>,
    revision: u64,
    /// The checker's exit, once seen; the state follows when the reader has
    /// read the journal to its end.
    exit: Option<std::process::ExitStatus>,
    polled: Option<Instant>,
    pub started: Instant,
    /// Set once the finished capture was offered to Projects.
    pub offered: bool,
    /// Error correction: each checked group's verdict goes to this PC's
    /// receiver, where the camera host reads it.
    relaying: bool,
}

/// What the journal reader thread publishes.
#[derive(Default)]
struct Published {
    progress: Arc<Progress>,
    revision: u64,
    /// The checker exited and its journal was read to the end.
    drained: bool,
    /// The engine's own error line, read from its log after it exited.
    error: Option<String>,
    /// Observing: the other checker's lock was released.
    released: bool,
}

#[derive(Default)]
struct ReaderShared {
    out: Mutex<Published>,
    /// Set by the UI when the checker exited: read to the end, then stop.
    exited: AtomicBool,
    /// Set when the follower is stopped or dropped.
    stop: AtomicBool,
    /// The run's limit on retakes of a plane (h-retake), set by the UI.
    max_retakes: std::sync::atomic::AtomicUsize,
}

/// The paths the reader thread needs.
struct ReaderPaths {
    journal: PathBuf,
    lock: PathBuf,
    log: PathBuf,
    observing: bool,
}

/// Hands the new groups' verdicts to the relay (error correction).
fn send_verdicts(
    relay: &Option<mpsc::Sender<Vec<Value>>>,
    relayed: &mut HashSet<String>,
    lines: Vec<Value>,
) {
    let Some(relay) = relay else { return };
    let fresh: Vec<Value> = lines
        .into_iter()
        .filter_map(verdict)
        .filter(|v| relayed.insert(v["group_id"].as_str().unwrap_or_default().to_owned()))
        .collect();
    if !fresh.is_empty() {
        let _ = relay.send(fresh);
    }
}

/// Reads the journal as it grows, relays verdicts and watches the lock, on
/// its own thread. Publishes a new progress whenever lines arrive.
fn reader_thread(
    paths: ReaderPaths,
    shared: Arc<ReaderShared>,
    relay: Option<mpsc::Sender<Vec<Value>>>,
) {
    let mut reader = JournalReader::default();
    let mut relayed = HashSet::new();
    let mut revision = 0u64;
    loop {
        if shared.stop.load(Ordering::SeqCst) {
            return;
        }
        let exited = shared.exited.load(Ordering::SeqCst);
        let resolved = reader.set_max_retakes(shared.max_retakes.load(Ordering::SeqCst));
        let before = reader.offset();
        loop {
            let (lines, more) = read_chunk(&paths.journal, &mut reader);
            send_verdicts(&relay, &mut relayed, lines);
            if !more {
                break;
            }
        }
        let mut changed = reader.offset() != before || resolved;
        if exited {
            let last = reader.flush();
            send_verdicts(&relay, &mut relayed, last);
            revision += 1;
            let mut out = shared.out.lock().unwrap();
            out.progress = Arc::new(reader.progress().clone());
            out.revision = revision;
            out.error = last_error(&paths.log);
            out.drained = true;
            return;
        }
        let released = paths.observing && !locked_elsewhere(&paths.lock);
        if released {
            changed = true;
        }
        if changed {
            revision += 1;
            let mut out = shared.out.lock().unwrap();
            out.progress = Arc::new(reader.progress().clone());
            out.revision = revision;
            out.released = released;
        }
        if released {
            return;
        }
        std::thread::sleep(POLL);
    }
}

/// Reads up to [`JOURNAL_STEP`] new bytes of `journal` into `reader`;
/// returns the complete lines read and whether more remain. A journal
/// shorter than what was read (rewritten) is read again from its start.
fn read_chunk(journal: &Path, reader: &mut JournalReader) -> (Vec<Value>, bool) {
    let Some(len) = fs::metadata(journal).map(|m| m.len()).ok() else {
        return (Vec::new(), false);
    };
    if len < reader.offset() {
        *reader = JournalReader::default();
    }
    if len == reader.offset() {
        return (Vec::new(), false);
    }
    let Ok(mut file) = fs::File::open(journal) else {
        return (Vec::new(), false);
    };
    let mut chunk = Vec::new();
    if file.seek(SeekFrom::Start(reader.offset())).is_err()
        || file
            .take(JOURNAL_STEP.min(len - reader.offset()))
            .read_to_end(&mut chunk)
            .is_err()
        || chunk.is_empty()
    {
        return (Vec::new(), false);
    }
    let lines = reader.feed(&chunk);
    (lines, reader.offset() < len)
}

/// The journal lines the camera host needs, keyed by group: the checker's
/// verdict on each checked group.
#[cfg(test)]
pub(crate) fn verdicts(journal: &str) -> Vec<Value> {
    journal
        .lines()
        .filter_map(|line| serde_json::from_str::<Value>(line).ok())
        .filter_map(verdict)
        .collect()
}

/// One journal line's verdict for the camera host, if it checked a group.
/// A highlight (or shadow) group's line goes as its group's own check
/// (`group_verdict`; its `verdict` names the tier, which the receiver does
/// not take, and would refuse the whole batch with it), never a retake,
/// with its tier and the sites pinned in it (survey N16).
fn verdict(v: Value) -> Option<Value> {
    let tiered = v["tier"].as_str().is_some_and(|t| t != "base");
    let verdict = if tiered {
        v["group_verdict"].clone()
    } else {
        v["verdict"].clone()
    };
    (v["group_id"].is_string() && verdict.is_string()).then(|| {
        let mut out = json!({"group_id":v["group_id"],"plane":v["plane"],"verdict":verdict,
            "retake":v["retake"] == true && !tiered,"reason":v["reason"]});
        if tiered {
            out["tier"] = v["tier"].clone();
        }
        if let Some(n) = v["pinned"].as_u64() {
            out["pinned"] = json!(n);
        }
        out
    })
}

/// Posts verdicts in order, retrying briefly: the camera host waits for them.
fn relay_thread(config: crate::capture_client::Config, run: String) -> mpsc::Sender<Vec<Value>> {
    let (sender, receiver) = mpsc::channel::<Vec<Value>>();
    let _ = std::thread::Builder::new()
        .name("strehl-verdict-relay".into())
        .spawn(move || {
            for batch in receiver {
                for attempt in 0..10 {
                    match crate::capture_client::post_verdicts(&config, &run, &batch) {
                        Ok(()) => break,
                        Err(_) if attempt < 9 => std::thread::sleep(Duration::from_millis(200)),
                        Err(_) => {}
                    }
                }
            }
        });
    sender
}

/// The engine invocation: `follow <run>` with the desktop's shared cache and
/// none of the inherited `STREHL_*` overrides, as renders are configured, so
/// the measurements are keyed exactly as the closing render looks them up.
pub(crate) fn command(engine: &Path, run: &Path, cache: &Path) -> Result<Command> {
    let mut command = crate::engine::command(engine)?;
    command
        .args(["follow", "--interval-ms", FOLLOW_INTERVAL_MS])
        .arg(run);
    crate::jobs::remove_experimental_overrides(&mut command, std::env::vars_os());
    // Lane frame-blur: the report-only smear check is passed on when this
    // desktop was started with it (default off).
    if let Some(v) = std::env::var_os(strehl_cli::follow_smear::ENV) {
        command.env(strehl_cli::follow_smear::ENV, v);
    }
    command.env("STREHL_CACHE_DIR", cache);
    command.env_remove("RAYON_NUM_THREADS");
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        // CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
        command.creation_flags(0x0800_0000 | 0x0000_4000);
    }
    Ok(command)
}

impl Follower {
    /// `relay`: the capture settings naming this PC's receiver, to hand each
    /// verdict to the camera host (error correction).
    pub fn start(
        engine: &Path,
        run: &Path,
        relay: Option<crate::capture_client::Config>,
    ) -> Result<Self> {
        let cache = strehl_cli::default_cache_root();
        fs::create_dir_all(&cache).context("Creating the engine cache")?;
        let journal = strehl_cli::follow_journal_path(&cache, run)
            .context("Locating the capture checker's journal")?;
        let lock = strehl_cli::follow_lock_path(&journal);
        let log = journal.with_extension("log");
        let observing = locked_elsewhere(&lock);
        let mut follower = Self {
            run: run.to_owned(),
            log: log.clone(),
            child: None,
            observing,
            state: State::Running,
            shared: Arc::new(ReaderShared {
                max_retakes: strehl_capture::worker::MAX_RETAKES.into(),
                ..ReaderShared::default()
            }),
            progress: Arc::new(Progress::default()),
            revision: 0,
            exit: None,
            polled: None,
            started: Instant::now(),
            // The other checker's own window opens the finished capture.
            offered: observing,
            relaying: false,
        };
        let mut relay_sender = None;
        if !observing {
            let mut command = command(engine, run, &cache)?;
            let mut out = fs::OpenOptions::new()
                .create(true)
                .append(true)
                .open(&log)
                .with_context(|| format!("Opening {}", crate::display_path::display_path(&log)))?;
            writeln!(
                out,
                "\nStrehl desktop: following {}\nProgram: {:?}\nArguments: {:?}\nInherited STREHL_* overrides removed; STREHL_CACHE_DIR set to the shared engine cache {}.",
                crate::display_path::display_path(run),
                command.get_program(),
                command.get_args().collect::<Vec<_>>(),
                crate::display_path::display_path(&cache)
            )?;
            command
                .stdin(Stdio::null())
                .stdout(out.try_clone()?)
                .stderr(out);
            let child = command
                .spawn()
                .context("Starting the engine's capture checker")?;
            follower.child = Some(crate::jobs::OwnedChild(child));
            relay_sender = relay
                .zip(run.file_name().and_then(|n| n.to_str()))
                .map(|(config, name)| relay_thread(config, name.to_owned()));
            follower.relaying = relay_sender.is_some();
        }
        let paths = ReaderPaths {
            journal,
            lock,
            log,
            observing,
        };
        let shared = follower.shared.clone();
        std::thread::Builder::new()
            .name("strehl-follow-journal".into())
            .spawn(move || reader_thread(paths, shared, relay_sender))
            .context("Starting the journal reader")?;
        Ok(follower)
    }

    pub fn running(&self) -> bool {
        self.state == State::Running
    }

    /// The run's limit on retakes of a plane, which the counts are resolved
    /// by (h-retake): the host's setting while it runs.
    pub fn set_max_retakes(&self, max: usize) {
        self.shared.max_retakes.store(max, Ordering::SeqCst);
    }

    /// What the checker has recorded so far, with each plane's journal line.
    pub fn progress(&self) -> &Progress {
        &self.progress
    }

    /// The same, shared: a clone costs one reference count, not the planes.
    pub fn progress_arc(&self) -> Arc<Progress> {
        self.progress.clone()
    }

    /// Takes the reader thread's newest progress and notices the checker's
    /// exit. Reads no file: a lock and a process status only, at most five
    /// times a second.
    pub fn poll(&mut self) {
        if self.polled.is_some_and(|t| t.elapsed() < POLL) {
            return;
        }
        self.polled = Some(Instant::now());
        let (drained, released, error) = {
            let out = self.shared.out.lock().unwrap();
            if out.revision != self.revision {
                self.progress = out.progress.clone();
                self.revision = out.revision;
            }
            (out.drained, out.released, out.error.clone())
        };
        if self.observing {
            if self.running() && released {
                self.state = State::Stopped("Checked by another Strehl window or process".into());
            }
            return;
        }
        if self.exit.is_none() {
            match self
                .child
                .as_mut()
                .map(|child| child.0.try_wait())
                .transpose()
            {
                Ok(Some(Some(status))) => {
                    self.child = None;
                    self.exit = Some(status);
                    self.shared.exited.store(true, Ordering::SeqCst);
                }
                Ok(_) => {}
                Err(e) => {
                    self.child = None;
                    self.shared.stop.store(true, Ordering::SeqCst);
                    self.state = State::Failed(format!("Checking the capture checker: {e}"));
                }
            }
        }
        if let Some(status) = self.exit
            && drained
            && self.running()
        {
            self.state = if status.success() {
                State::Finished
            } else {
                State::Failed(
                    error.unwrap_or_else(|| format!("The capture checker stopped ({status})")),
                )
            };
        }
    }

    /// Ends the checker; its journal keeps every plane checked so far.
    pub fn stop(&mut self, reason: &str) {
        // Dropping the owned child ends it and waits.
        self.child = None;
        self.shared.stop.store(true, Ordering::SeqCst);
        if self.running() {
            self.state = State::Stopped(reason.into());
        }
    }

    pub fn public(&self) -> Value {
        let (state, message) = match &self.state {
            State::Running => ("running", None),
            State::Finished => ("finished", None),
            State::Failed(m) => ("failed", Some(m)),
            State::Stopped(m) => ("stopped", Some(m)),
        };
        json!({"run":self.run,"state":state,"message":message,"log":self.log,"observing":self.observing,
            "seconds":self.started.elapsed().as_secs_f64(),
            "checked":self.progress().checked,"passed":self.progress().passed,
            "attention":self.progress().attention,"retake_positions":self.progress().retake,
            "align_pairs":self.progress().align_pairs,"retaken":self.progress().retaken,
            "planes_kept":self.progress().planes.len(),
            "relaying_verdicts":self.relaying})
    }
}

impl Drop for Follower {
    fn drop(&mut self) {
        self.shared.stop.store(true, Ordering::SeqCst);
    }
}

/// Whether a running checker holds the run's lock. A lock that cannot be
/// opened at all is treated as free: starting the checker reports why.
fn locked_elsewhere(lock: &Path) -> bool {
    let Ok(file) = fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(lock)
    else {
        return false;
    };
    // Released when `file` drops at the end of this call.
    matches!(file.try_lock(), Err(fs::TryLockError::WouldBlock))
}

/// The engine's own error line from the end of the log, if it wrote one.
fn last_error(log: &Path) -> Option<String> {
    let text = fs::read_to_string(log).ok()?;
    let tail: Vec<&str> = text.lines().rev().take(40).collect();
    tail.iter()
        .find_map(|l| l.strip_prefix("Error: "))
        .or_else(|| tail.iter().copied().find(|l| !l.trim().is_empty()))
        .map(|l| l.chars().take(400).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The rig's case g (2026-12-11): the check refused planes as
    /// "offsets unmeasurable" and asked for no retake; the render then
    /// rebuilt 9 of 20 from where their shots landed. The checks' words say
    /// what the check knows, refused, not "stacked from one shot", and a
    /// slip the check marks `rebuilt` is not among them.
    #[test]
    fn refused_planes_are_not_called_one_shot() {
        let mut r = JournalReader::default();
        r.feed(concat!(
            r#"{"plane":1,"group_id":"g1","tier":"base","verdict":"demote","reason":"offsets unmeasurable (too little scene structure)","retake":false}"#,
            "\n",
            r#"{"plane":2,"group_id":"g2","tier":"base","verdict":"demote","reason":"offsets unmeasurable (too little scene structure)","retake":false}"#,
            "\n",
            r#"{"plane":3,"group_id":"g3","tier":"base","verdict":"demote","rebuilt":true,"retake":false}"#,
            "\n",
            r#"{"plane":4,"group_id":"g4","tier":"base","verdict":"pass"}"#,
            "\n",
        ).as_bytes());
        let t = &r.progress.tally;
        assert_eq!(t.single_shot(), 2);
        let words = t.refused_words().unwrap();
        assert_eq!(
            words,
            "2 refused, rebuilt where the shots can be placed, else one shot"
        );
        assert!(!words.contains("stacked from one shot"));
        assert_eq!(Tally::default().refused_words(), None);
    }

    /// Plan X3/X5: a highlight group's line is kept apart (never a retake,
    /// never the plane); base lines' pinned counts make the offer: planes
    /// pinned and not held, and planes whose highlight group pinned too.
    #[test]
    fn highlight_lines_stay_apart_and_pinned_planes_are_offered() {
        let journal = [
            r#"{"plane":1,"group_id":"g1","tier":"base","verdict":"pass","pinned":40}"#,
            r#"{"plane":1,"group_id":"h1","tier":"highlight","verdict":"pass","pinned":0}"#,
            r#"{"plane":2,"group_id":"g2","tier":"base","verdict":"pass","pinned":12}"#,
            r#"{"plane":3,"group_id":"g3","verdict":"pass","pinned":0}"#,
            r#"{"plane":4,"group_id":"g4","tier":"base","verdict":"pass","pinned":7}"#,
            r#"{"plane":4,"group_id":"h4","tier":"highlight","verdict":"pass","pinned":3}"#,
            // C1, V3: a sentinel of plane 4 is neither it nor its highlight.
            r#"{"plane":4,"group_id":"s4","tier":"sentinel","verdict":"pass","pinned":9}"#,
        ]
        .join("\n");
        let p = progress(&journal);
        assert_eq!(p.sentinels, 1);
        assert_eq!(p.tiers[&4]["group_id"], "h4");
        assert_eq!(p.planes[&4]["group_id"], "g4");
        assert_eq!(p.retaken, 0, "a highlight group is not a retake");
        assert_eq!(
            p.planes[&1]["group_id"], "g1",
            "the plane is its base group"
        );
        assert_eq!(p.tiers.len(), 2);
        assert_eq!(p.unheld_highlights(), (vec![2, 4], 19));
        assert_eq!(p.highlights_still_pinned(), [4]);
    }

    #[test]
    fn the_smear_line_speaks_only_when_the_checker_measured_and_half_are_smeared() {
        let line = |plane: u64, group: &str, flagged: Option<bool>| {
            let mut v = json!({"plane": plane, "group_id": group, "tier": "base", "members": 4, "verdict": "pass"});
            if let Some(f) = flagged {
                v["smear"] = json!({"flagged": f, "tiles": 16});
            }
            v.to_string()
        };
        // Switch off: no line carries `smear`, nothing is said.
        let off: Vec<String> = (1..=32).map(|p| line(p, &format!("g{p}"), None)).collect();
        assert_eq!(progress(&off.join("\n")).smear_words(), None);
        // 32 planes, 27 smeared (the beetle's n3 had 32 of 32, n2 29).
        let on: Vec<String> = (1..=32)
            .map(|p| line(p, &format!("g{p}"), Some(p > 5)))
            .collect();
        assert_eq!(
            progress(&on.join("\n")).smear_words().as_deref(),
            Some(
                "Moved while shooting: 27 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced."
            )
        );
        // A retake replaces its plane's verdict; under half: nothing.
        let mut few: Vec<String> = (1..=16)
            .map(|p| line(p, &format!("g{p}"), Some(p <= 8)))
            .collect();
        few.push(line(1, "g1-retake", Some(false)));
        assert_eq!(progress(&few.join("\n")).smear_words(), None);
        // Fifteen planes: never.
        let short: Vec<String> = (1..=15)
            .map(|p| line(p, &format!("g{p}"), Some(true)))
            .collect();
        assert_eq!(progress(&short.join("\n")).smear_words(), None);
        // A highlight group never counts.
        let mut hl = on.clone();
        hl.push(
            json!({"plane": 40, "group_id": "h", "tier": "highlight", "members": 4, "smear": {"flagged": true}})
                .to_string(),
        );
        assert_eq!(progress(&hl.join("\n")).smear.len(), 32);
    }

    /// Round 7: a plane's latest base group decides. A retake without a
    /// verdict (no witness tiles) leaves the plane not judged, even when its
    /// first group was flagged.
    #[test]
    fn a_final_group_without_a_verdict_replaces_an_earlier_flag() {
        let mut lines: Vec<String> = (1..=16)
            .map(|p| {
                json!({"plane": p, "group_id": format!("g{p}"), "tier": "base", "members": 4,
                    "verdict": "pass", "smear": {"flagged": p <= 8}})
                .to_string()
            })
            .collect();
        assert!(
            progress(&lines.join("\n")).smear_words().is_some(),
            "8 of 16"
        );
        lines.push(
            json!({"plane": 1, "group_id": "g1-retake", "tier": "base", "members": 4,
                "verdict": "pass", "smear": {"verdict": "no witness"}})
            .to_string(),
        );
        let p = progress(&lines.join("\n"));
        assert!(!p.smear.contains_key(&1), "plane 1 is not judged now");
        assert_eq!(p.smear.len(), 15);
        assert_eq!(p.smear_words(), None, "15 judged planes: nothing");
        // An incomplete last group does the same.
        let mut inc = lines[..16].to_vec();
        inc.push(json!({"plane": 2, "group_id": "g2-retake", "verdict": "incomplete"}).to_string());
        assert!(!progress(&inc.join("\n")).smear.contains_key(&2));
    }

    /// Round 7 and 8: the checker's recorded verdict is what the desktop
    /// shows, spoken or not, while it stands; a journal without one, or with
    /// one retired by a later plane line, falls back to the plane lines.
    #[test]
    fn the_checkers_recorded_verdict_is_shown_while_it_stands() {
        let line = |p: u64, group: &str, flagged: bool| {
            json!({"plane": p, "group_id": group, "tier": "base", "members": 4,
                "verdict": "pass", "smear": {"flagged": flagged}})
            .to_string()
        };
        let planes: Vec<String> = (1..=32).map(|p| line(p, &format!("g{p}"), true)).collect();
        let covered: Vec<Value> = (1..=32u64).map(|p| json!([p, format!("g{p}")])).collect();
        let record = |words: Value| {
            json!({"stack_smear": {"judged": 32, "flagged": 32, "words": words, "planes": covered}})
                .to_string()
        };
        let recorded = "recorded words";
        let mut spoke = planes.clone();
        spoke.push(record(json!(recorded)));
        let p = progress(&spoke.join("\n"));
        assert_eq!(p.smear_words().as_deref(), Some(recorded));
        assert_eq!(p.tally.planes, 32, "the verdict line is not a plane");
        let mut silent = planes.clone();
        silent.push(record(Value::Null));
        assert_eq!(progress(&silent.join("\n")).smear_words(), None);
        // Retired by a retake after it: the plane lines decide (31 of 32).
        spoke.push(line(5, "g5-retake", false));
        assert_eq!(
            progress(&spoke.join("\n")).smear_words().as_deref(),
            Some(
                "Moved while shooting: 31 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced."
            )
        );
        // A record that does not cover the final groups is ignored.
        let mut stale = planes.clone();
        stale.push(line(9, "g9-retake", true));
        stale.push(record(json!(recorded)));
        assert_ne!(
            progress(&stale.join("\n")).smear_words().as_deref(),
            Some(recorded)
        );
    }

    /// Compatibility, both ways: the field is additive. A desktop that does
    /// not know `smear` reads every other field of the same lines exactly as
    /// before (the tally, the plane records and the feed are what they are
    /// without it); a desktop that knows it reads a journal written without
    /// it (an older checker, or the switch off) as no verdict.
    #[test]
    fn a_journal_with_or_without_the_smear_field_counts_the_same() {
        let lines = |with: bool| -> String {
            (1..=20)
                .map(|p| {
                    let mut v = json!({"plane": p, "group_id": format!("g{p}"), "tier": "base",
                        "members": 4, "verdict": if p == 7 { "demote" } else { "pass" },
                        "retake": p == 7, "target": 1000 + p, "seconds": 1.5});
                    if with {
                        v["smear"] = json!({"flagged": p % 2 == 0, "tiles": 16,
                            "members": [{"score": 0.9, "anisotropy": 0.9, "axis": "y", "flagged": true}]});
                        v["smear_seconds"] = json!(0.1);
                    }
                    v.to_string()
                })
                .collect::<Vec<_>>()
                .join("\n")
        };
        let (new, old) = (progress(&lines(true)), progress(&lines(false)));
        assert_eq!(new.tally, old.tally);
        assert_eq!(new.retake, old.retake);
        assert_eq!(new.feed, old.feed);
        assert_eq!(new.planes.len(), old.planes.len());
        assert_eq!(new.attention, old.attention);
        assert_eq!(new.smear.len(), 20);
        assert!(old.smear.is_empty());
        assert_eq!(old.smear_words(), None);
        assert!(new.smear_words().is_some(), "10 of 20 smeared");
    }

    #[test]
    fn progress_counts_planes_as_the_engine_resumes_them() {
        let journal = [
            r#"{"plane":1,"target":100,"verdict":"pass","retake":false,"align_pairs":0}"#,
            r#"{"plane":2,"target":110,"verdict":"demote","reason":"x","retake":true,"align_pairs":1}"#,
            "torn line {",
            r#"{"plane":3,"target":120,"verdict":"failed","retake":true}"#,
            r#"{"plane":3,"target":120,"verdict":"pass","retake":false,"align_pairs":2}"#,
            r#"{"plane":4,"target":90,"verdict":"incomplete","retake":true}"#,
            r#"{"plane":5,"target":130,"verdict":"decoded","retake":false,"align_pairs":3}"#,
        ]
        .join("\n");
        let p = progress(&journal);
        assert_eq!(
            (
                p.checked,
                p.passed,
                p.attention,
                p.retake.clone(),
                p.align_pairs,
                p.retaken,
                p.retaken_planes.clone()
            ),
            (4, 2, 2, vec![90, 110], 6, 0, BTreeSet::new())
        );
        // Lines without group ids: each is a try of its plane.
        assert_eq!(p.feed.len(), 6);
        assert_eq!(p.retakes, 1);
        // planes, first try, retake passed, retake failed, not retaken,
        // asked, incomplete
        assert_eq!(p.tally.counts(), [5, 2, 1, 0, 0, 1, 1]);
        // h-retake: resolved by the run's own limit. With none allowed,
        // plane 2's retake asked for will never come: not retaken.
        let mut none = p.tally;
        none.resolve(0);
        assert_eq!(none.counts(), [5, 2, 1, 0, 1, 0, 1]);
        none.resolve(2);
        assert_eq!(none, p.tally);
        assert_eq!(progress(""), Progress::default());
        // Each plane keeps its last line, as the stack uses its last group.
        assert_eq!(p.planes.len(), 5);
        assert_eq!(p.plane(3).unwrap()["verdict"], "pass");
        assert_eq!(p.plane(2).unwrap()["reason"], "x");
        let newest: Vec<u64> = p.latest(2).map(|(k, _)| *k).collect();
        assert_eq!(newest, [5, 4]);
    }

    /// Lines arriving in pieces give the same progress as the whole journal;
    /// a torn line waits for its end, and the last line counts once the
    /// journal is finished.
    #[test]
    fn the_journal_reads_incrementally_as_it_is_written() {
        let lines = [
            r#"{"plane":1,"target":100,"group_id":"g1","verdict":"pass","retake":false,"seconds":1.5}"#,
            r#"{"plane":2,"target":110,"group_id":"g2","verdict":"demote","reason":"x","retake":true}"#,
            r#"{"plane":2,"target":110,"group_id":"g2b","verdict":"pass","retake":false}"#,
            r#"{"plane":3,"target":120,"group_id":"g3","verdict":"pass","retake":false}"#,
        ];
        let whole = lines.join("\n");
        let mut reader = JournalReader::default();
        let mut seen = Vec::new();
        for piece in whole.as_bytes().chunks(17) {
            seen.extend(reader.feed(piece));
        }
        assert_eq!(seen.len(), 3, "the last line has no newline yet");
        assert_eq!(reader.progress().checked, 2);
        seen.extend(reader.flush());
        assert_eq!(seen.len(), 4);
        assert_eq!(*reader.progress(), progress(&whole));
        assert_eq!(reader.offset(), whole.len() as u64);
        let p = reader.progress();
        assert_eq!((p.retaken, p.passed), (1, 3));
        assert_eq!(p.retaken_planes.iter().copied().collect::<Vec<_>>(), [2]);
        assert_eq!(p.plane(1).unwrap()["seconds"], 1.5);
        assert_eq!(p.plane(2).unwrap()["group_id"], "g2b");
        // The relayed verdicts are the same whichever way it was read.
        let relayed: Vec<Value> = seen.into_iter().filter_map(verdict).collect();
        assert_eq!(relayed, verdicts(&whole));
    }

    /// A highlight group's line goes to the camera host as its group's own
    /// check (the receiver refuses a batch with a tier name for a verdict),
    /// never a retake, with its tier and pinned sites (survey N16).
    #[test]
    fn a_highlight_line_is_relayed_as_its_groups_check() {
        let journal = concat!(
            r#"{"plane":2,"group_id":"g2","verdict":"pass","retake":false,"pinned":40}"#,
            "\n",
            r#"{"plane":2,"group_id":"h2","verdict":"highlight","tier":"highlight","group_verdict":"demote","retake":false,"pinned":512,"reason":"x"}"#,
            "\n"
        );
        let v = verdicts(journal);
        assert_eq!(v.len(), 2);
        assert_eq!(v[0]["verdict"], "pass");
        assert!(v[0].get("tier").is_none());
        assert_eq!(v[1]["verdict"], "demote");
        assert_eq!(v[1]["tier"], "highlight");
        assert_eq!(v[1]["pinned"], 512);
        assert_eq!(v[1]["retake"], false);
    }

    /// The per-plane records are bounded; the counts still cover every plane.
    #[test]
    fn plane_records_are_bounded_and_keep_the_newest() {
        let mut journal = String::new();
        for plane in 1..=(MAX_PLANE_RECORDS as u64 + 10) {
            journal.push_str(&format!(
                "{{\"plane\":{plane},\"target\":{plane},\"verdict\":\"decoded\",\"retake\":false}}\n"
            ));
        }
        let p = progress(&journal);
        assert_eq!(p.checked, MAX_PLANE_RECORDS + 10);
        assert_eq!(p.planes.len(), MAX_PLANE_RECORDS);
        assert!(p.plane(10).is_none() && p.plane(11).is_some());
        assert_eq!(
            *p.planes.keys().next_back().unwrap(),
            MAX_PLANE_RECORDS as u64 + 10
        );
    }

    #[test]
    fn a_retake_replaces_its_plane_and_every_group_is_relayed() {
        let journal = [
            r#"{"plane":1,"target":100,"group_id":"g1","verdict":"pass","retake":false}"#,
            r#"{"plane":2,"target":110,"group_id":"g2","verdict":"demote","reason":"witness tiles disagree locally","retake":true}"#,
            r#"{"plane":2,"target":110,"group_id":"g2b","verdict":"pass","retake":false}"#,
            r#"{"plane":3,"target":120,"verdict":"pass"}"#,
        ]
        .join("\n");
        let p = progress(&journal);
        assert_eq!((p.checked, p.passed, p.attention, p.retaken), (3, 3, 0, 1));
        assert!(p.retake.is_empty(), "the retake passed");
        let v = verdicts(&journal);
        let groups: Vec<_> = v.iter().map(|v| v["group_id"].as_str().unwrap()).collect();
        assert_eq!(
            groups,
            ["g1", "g2", "g2b"],
            "lines without a group are not relayed"
        );
        assert_eq!(v[1]["retake"], true);
        assert_eq!(v[1]["reason"], "witness tiles disagree locally");
    }

    #[test]
    fn checker_runs_follow_with_the_shared_cache_and_no_overrides() {
        let engine = std::env::current_exe().unwrap();
        let cache = Path::new("cache-root");
        // An inherited override is removed whatever its value.
        // SAFETY: test-local variable name, read only by this test.
        unsafe { std::env::set_var("STREHL_FOLLOW_TEST_OVERRIDE", "1") };
        let command = command(&engine, Path::new("run-folder"), cache).unwrap();
        unsafe { std::env::remove_var("STREHL_FOLLOW_TEST_OVERRIDE") };
        let args: Vec<_> = command.get_args().collect();
        assert_eq!(
            &args[args.len() - 4..],
            ["follow", "--interval-ms", FOLLOW_INTERVAL_MS, "run-folder"]
        );
        let envs: BTreeMap<_, _> = command.get_envs().collect();
        assert_eq!(
            envs.get(std::ffi::OsStr::new("STREHL_CACHE_DIR")),
            Some(&Some(cache.as_os_str()))
        );
        assert_eq!(
            envs.get(std::ffi::OsStr::new("STREHL_FOLLOW_TEST_OVERRIDE")),
            Some(&None)
        );
        assert_eq!(
            envs.get(std::ffi::OsStr::new("RAYON_NUM_THREADS")),
            Some(&None)
        );
    }

    /// The journal is read on its own thread: lines appear in the published
    /// progress as they are written, and after the checker's exit the last
    /// line (without its newline) and the engine's error line are read.
    #[test]
    fn the_journal_is_read_off_the_ui_thread() {
        let dir = tempfile::tempdir().unwrap();
        let journal = dir.path().join("run.jsonl");
        let log = dir.path().join("run.log");
        fs::write(&log, "plane 1 : pass\nError: the disk filled\n").unwrap();
        fs::write(&journal, "{\"plane\":1,\"verdict\":\"pass\"}\n").unwrap();
        let shared = Arc::new(ReaderShared::default());
        let paths = ReaderPaths {
            journal: journal.clone(),
            lock: dir.path().join("run.lock"),
            log,
            observing: false,
        };
        let thread_shared = shared.clone();
        let handle = std::thread::spawn(move || reader_thread(paths, thread_shared, None));
        let wait = |want: usize| {
            let end = Instant::now() + Duration::from_secs(10);
            loop {
                let checked = shared.out.lock().unwrap().progress.checked;
                if checked >= want {
                    return checked;
                }
                assert!(Instant::now() < end, "only {checked} planes read");
                std::thread::sleep(Duration::from_millis(20));
            }
        };
        assert_eq!(wait(1), 1);
        let mut f = fs::OpenOptions::new().append(true).open(&journal).unwrap();
        f.write_all(b"{\"plane\":2,\"verdict\":\"pass\"}\n{\"plane\":3,\"verdict\"")
            .unwrap();
        assert_eq!(wait(2), 2, "the torn line waits");
        f.write_all(b":\"decoded\"}").unwrap();
        shared.exited.store(true, Ordering::SeqCst);
        handle.join().unwrap();
        let out = shared.out.lock().unwrap();
        assert!(out.drained);
        assert_eq!(
            out.progress.checked, 3,
            "the last line counts once finished"
        );
        assert_eq!(out.error.as_deref(), Some("the disk filled"));
    }

    #[test]
    fn a_held_run_lock_is_seen_and_a_released_one_is_not() {
        let dir = std::env::temp_dir().join(format!("strehl-follow-lock-{}", std::process::id()));
        fs::create_dir_all(&dir).unwrap();
        let lock = dir.join("run.lock");
        assert!(!locked_elsewhere(&lock), "a missing lock file is free");
        let held = fs::OpenOptions::new().write(true).open(&lock).unwrap();
        held.try_lock().unwrap();
        assert!(locked_elsewhere(&lock));
        drop(held);
        assert!(!locked_elsewhere(&lock), "the lock ends with its holder");
        fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn last_error_prefers_the_engine_error_line() {
        let dir = std::env::temp_dir().join(format!("strehl-follow-log-{}", std::process::id()));
        fs::create_dir_all(&dir).unwrap();
        let log = dir.join("follow.log");
        fs::write(
            &log,
            "plane 1 : pass\nError: resolve run\n\nCaused by: gone\n",
        )
        .unwrap();
        assert_eq!(last_error(&log).as_deref(), Some("resolve run"));
        fs::write(&log, "plane 1 : pass\nexit\n\n").unwrap();
        assert_eq!(last_error(&log).as_deref(), Some("exit"));
        fs::remove_dir_all(&dir).unwrap();
    }
}

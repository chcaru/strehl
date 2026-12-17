//! C8 step 3: holds whose `command` runs on the desktop (`on: desktop`). The
//! host owns the sequence and asks; this agent, inside the desktop process,
//! runs the desktop's own programs from the desktop's own settings file and
//! answers with an outcome. The programs and the token never leave this
//! machine. A record per hold and a detached watchdog release it if the
//! desktop dies; the agent's start-up sweep releases what a previous run
//! left.
use super::{
    DEFAULT_TIMEOUT_S, Lease, Reading, Swept, Undo, WatchdogMode, check_argv, check_name, reading,
    run_program, sweep, undo,
};
use crate::session::{Command, CommandRequest};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::HashMap,
    ffi::OsString,
    path::{Path, PathBuf},
    sync::{Arc, Condvar, Mutex, mpsc},
    thread,
    time::{Duration, Instant},
};

/// Session-hold round 2 (the root's decision 1): the hidden window that
/// hears Windows say it is going to sleep or ending the session.
#[cfg(windows)]
#[path = "hold-notice.rs"]
mod notice;

/// One hold this desktop runs: its programs, defined only here.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DesktopCommand {
    /// The name the host's entry (`route: command`, `on: desktop`) has.
    pub name: String,
    pub hold: Vec<String>,
    pub release: Vec<String>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub check: Vec<String>,
    #[serde(default = "default_timeout")]
    pub timeout_s: u32,
}
fn default_timeout() -> u32 {
    DEFAULT_TIMEOUT_S
}
/// The desktop's holds file.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DesktopFile {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub watchdog: Option<WatchdogMode>,
    #[serde(default)]
    pub holds: Vec<DesktopCommand>,
}
impl DesktopFile {
    pub fn validate(&self) -> Result<()> {
        ensure!(self.holds.len() <= 16, "At most 16 holds");
        for (i, h) in self.holds.iter().enumerate() {
            check_name(&h.name)?;
            check_argv(&h.name, "hold", &h.hold)?;
            check_argv(&h.name, "release", &h.release)?;
            if !h.check.is_empty() {
                check_argv(&h.name, "check", &h.check)?;
            }
            ensure!(
                (1..=600).contains(&h.timeout_s),
                "{}: timeout_s is 1 to 600",
                h.name
            );
            ensure!(
                !self.holds[..i].iter().any(|o| o.name == h.name),
                "Two holds are named {:?}",
                h.name
            );
        }
        Ok(())
    }
    /// Reads `path`; a missing file is no holds.
    pub fn load(path: &Path) -> Result<Self> {
        let bytes = match std::fs::read(path) {
            Ok(b) => b,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(Self::default()),
            Err(e) => return Err(e).with_context(|| format!("Read {}", path.display())),
        };
        ensure!(bytes.len() <= 256 * 1024, "{} is too large", path.display());
        let file: Self =
            serde_json::from_slice(&bytes).map_err(|e| super::parse_error(path, &e))?;
        file.validate()
            .with_context(|| format!("Holds in {}", path.display()))?;
        Ok(file)
    }
}

/// Where the desktop's holds live.
#[derive(Clone, Debug)]
pub struct AgentConfig {
    pub settings: PathBuf,
    pub records: PathBuf,
    /// The program and arguments that run the watchdog (records appended).
    pub watchdog: Vec<OsString>,
    /// How often the agent tells the host it is here.
    pub heartbeat: Duration,
    /// A hold the host's state has not shown as held by this desktop for
    /// this long (over fresh readings of it) is released (R2).
    pub unwanted_after: Duration,
    /// With no contact with the host (no state read, no call answered) for
    /// this long, every hold is released (R2). Longer than the host's own
    /// wait before it marks the stack (`HoldsConfig::desktop_fresh`).
    pub lost_after: Duration,
    /// A release this agent began on its own that failed is tried again
    /// this often.
    pub retry_every: Duration,
}
impl AgentConfig {
    /// `holds.json` and `holds/` in `folder` (the desktop's settings
    /// folder); this executable with [`super::WATCHDOG_ARG`] as the helper.
    pub fn in_folder(folder: &Path) -> Self {
        Self {
            settings: folder.join("holds.json"),
            records: folder.join("holds"),
            watchdog: std::env::current_exe()
                .map(|exe| vec![exe.into_os_string(), super::WATCHDOG_ARG.into()])
                .unwrap_or_default(),
            heartbeat: Duration::from_secs(4),
            unwanted_after: Duration::from_secs(10),
            lost_after: Duration::from_secs(30),
            retry_every: Duration::from_secs(24),
        }
    }
}

/// Sends a command to the host; the default posts it over HTTP.
pub type Poster = Arc<dyn Fn(&Observed, Command) -> Result<()> + Send + Sync>;

/// The host's state as last read, and where to answer it.
#[derive(Clone, Debug, Default)]
pub struct Observed {
    pub state: Value,
    pub controller: String,
    pub key: String,
}

/// A hold this desktop applied for a host.
struct Held {
    lease: Lease,
    /// The host's `holds.boot` when it asked.
    boot: Option<String>,
    /// When a reading of the host's state last showed it held by us.
    wanted: Instant,
    /// A release begun here failed: tried again then.
    retry_at: Option<Instant>,
    /// The host's `boot` changed since it asked: it restarted.
    host_restarted: bool,
    /// The host's last state shows this hold applied by another desktop
    /// (or being asked of one). The record is kept and its release waits
    /// until that hold has ended: holds are put back in the reverse order
    /// they were applied, each restoring what it found (fifth reading of
    /// hold-state: a desktop that dropped its record here lost the token
    /// that knew the appliance's state before any hold).
    elsewhere: bool,
    /// Session-hold round 2: to be given back because this PC is going to
    /// sleep or its session is ending ([`PowerNotice`]), whatever the host
    /// wants; tried again until it is.
    leave: bool,
}

/// Session-hold round 2 (the root's decision 1): what Windows tells this
/// desktop. Delivered by the agent's hidden window (Windows), or by a test.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PowerNotice {
    /// `WM_POWERBROADCAST` with `PBT_APMSUSPEND`: going to sleep now. A
    /// sleep cannot be held off: the releases start, and are waited for a
    /// moment ([`SLEEP_WAIT`]).
    Suspend,
    /// `PBT_APMRESUMEAUTOMATIC` or `PBT_APMRESUMESUSPEND`: awake again.
    /// Releases begun at the sleep and not finished are finished first.
    Resume,
    /// `WM_QUERYENDSESSION`: a shut-down, restart or log-off is asked.
    QueryEndSession,
    /// `WM_ENDSESSION`: `ending` true, the session ends; false, it was
    /// called off.
    EndSession { ending: bool },
}
/// What a [`PowerNotice`] came to.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct NoticeOutcome {
    /// Holds this desktop had applied when it came.
    pub held: usize,
    /// Every hold given back by the time it returned.
    pub done: bool,
    /// How long it held the notice (the session end's block).
    pub waited: Duration,
}
/// How long a sleep notice waits for its releases before it lets the PC
/// sleep (Windows allows about two seconds).
pub const SLEEP_WAIT: Duration = Duration::from_millis(1500);
/// How long `WM_QUERYENDSESSION` is held at most; the rest of a hold's time
/// limit is waited in `WM_ENDSESSION` (Windows waits about five seconds for
/// each before it may end the program).
pub const QUERY_END_WAIT: Duration = Duration::from_secs(4);
/// A notice older than this no longer refuses a hold (a sleep that never
/// came, or a resume that was missed).
const NOTICE_STALE: Duration = Duration::from_secs(120);
const SLEEP: &str = "this PC is going to sleep";
const SESSION_END: &str = "this PC's session is ending";
/// Lane hold-close: the desktop is closing (its window, or a headless
/// shutdown).
const CLOSING: &str = "Strehl is closing";

/// Lane hold-close: how the give-back at a close stands
/// ([`Agent::begin_close`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CloseState {
    /// Still being given back, or the host has not yet been seen to have it.
    Waiting,
    /// Given back here, and the host's state read after it shows none of
    /// them held, being released or unknown for this desktop: the host has
    /// this desktop's answer. A close after this leaves no lost hold.
    Confirmed,
    /// A release failed, or the host could not be told: the close goes on
    /// as before (the record stays for the watchdog helper, and the host
    /// takes this desktop as lost).
    Unconfirmed,
}
#[derive(Clone, Copy, Debug)]
struct Notice {
    at: Instant,
    why: &'static str,
    /// The longest time limit of the holds it gives back.
    limit: Duration,
}

struct Shared {
    config: AgentConfig,
    /// This agent's id: the host addresses its requests by it.
    id: String,
    held: Mutex<HashMap<String, Held>>,
    startup: Vec<Swept>,
    /// Requests answered: id and when, so a restarted host's reused ids
    /// are told apart by their age.
    answered: Mutex<HashMap<u64, Instant>>,
    error: Mutex<Option<String>>,
    /// Holds this agent released on its own, and why (for the status).
    released: Mutex<Vec<Value>>,
    /// Holds this agent put back with its own token at a time the host's
    /// state showed no other desktop holding them: a later "release" for
    /// one is answered released (in order), not "watchdog".
    in_order: Mutex<HashMap<String, Instant>>,
    poster: Poster,
    /// Lane c8b: the last helper was started inside this process's job.
    watchdog_in_job: Mutex<bool>,
    /// Session-hold round 2: the holds being given back now for a
    /// [`PowerNotice`] or a release the host asked for (true: for a notice,
    /// or a release of a hold a notice gives back), and its signal when one
    /// is done.
    leaving: Mutex<HashMap<String, bool>>,
    left: Condvar,
    /// The last sleep or session-end notice.
    notice: Mutex<Option<Notice>>,
    /// The host's state as last read, to tell it at a notice.
    seen: Mutex<Option<Observed>>,
    /// Lane hold-close (review H2): when `seen` was last read fresh.
    seen_at: Mutex<Option<Instant>>,
    /// The host could not be told at a notice: no call to it until then, so
    /// it takes this desktop as lost and marks a capture from its last
    /// contact, as for a PC that slept.
    quiet_until: Mutex<Option<Instant>>,
    /// Lane hold-close: the holds a close gives back ([`Agent::begin_close`]).
    closing: Mutex<Option<Closing>>,
}
/// The desktop side of the holds.
pub struct Agent {
    tx: mpsc::Sender<Observed>,
    shared: Arc<Shared>,
    #[cfg(windows)]
    _window: Option<notice::Window>,
}

/// Posts `command` to the host's `/api/command` with a fresh request id.
pub fn http_poster() -> Poster {
    let client = reqwest::blocking::Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .connect_timeout(Duration::from_secs(2))
        .timeout(Duration::from_secs(5))
        .build()
        .ok();
    Arc::new(move |seen: &Observed, command: Command| {
        let client = client.as_ref().context("No HTTP client")?;
        let s = &seen.state;
        let request = CommandRequest {
            id: crate::lan::new_key()?,
            camera_revision: s["camera_revision"].as_u64().unwrap_or(0),
            plan_revision: s["plan_revision"].as_u64().unwrap_or(0),
            sequence_id: s["sequence_id"].as_u64().unwrap_or(0),
            command,
        };
        let response = client
            .post(format!("{}/api/command", seen.controller))
            .bearer_auth(&seen.key)
            .json(&request)
            .send()?;
        ensure!(
            response.status().is_success(),
            "The host refused the hold's answer (HTTP {})",
            response.status()
        );
        Ok(())
    })
}

impl Agent {
    /// Releases what a previous run of this desktop left (the start-up
    /// sweep), then answers the host's requests as they appear.
    pub fn start(config: AgentConfig, poster: Poster) -> Self {
        let startup = sweep(&config.records);
        let shared = Arc::new(Shared {
            config,
            id: crate::lan::new_key().unwrap_or_else(|_| format!("desktop-{}", std::process::id())),
            held: Mutex::new(HashMap::new()),
            startup,
            answered: Mutex::new(HashMap::new()),
            error: Mutex::new(None),
            released: Mutex::new(Vec::new()),
            in_order: Mutex::new(HashMap::new()),
            poster,
            watchdog_in_job: Mutex::new(false),
            leaving: Mutex::new(HashMap::new()),
            left: Condvar::new(),
            notice: Mutex::new(None),
            seen: Mutex::new(None),
            seen_at: Mutex::new(None),
            quiet_until: Mutex::new(None),
            closing: Mutex::new(None),
        });
        let (tx, rx) = mpsc::channel::<Observed>();
        let s = shared.clone();
        let _ = thread::Builder::new()
            .name("desktop-holds".into())
            .spawn(move || run(s, rx));
        // Session-hold round 2: in this process, on a thread of its own, so it
        // hears Windows whether the desktop's own window is open, hidden or
        // closed; it goes with the agent.
        #[cfg(windows)]
        let _window = notice::Window::start(Arc::downgrade(&shared));
        Self {
            tx,
            shared,
            #[cfg(windows)]
            _window,
        }
    }
    /// Session-hold round 2 (the root's decision 1): this PC is going to
    /// sleep, waking, or ending its session. Every hold this desktop has
    /// applied (kept between stacks, a stand, or a capture's own) is given
    /// back at a sleep or a session end, the host told first (so a capture
    /// in flight is marked from here, as "Release now" marks it). The
    /// agent's hidden window calls this; a test may too.
    pub fn notice(&self, n: PowerNotice) -> NoticeOutcome {
        on_notice(&self.shared, n)
    }
    /// Lane hold-close: this desktop is closing (its window, or a headless
    /// shutdown). Each hold it has applied that the host shows standing
    /// (kept for the next stack, or a stand) is given back now with its own
    /// record and token, and only once that succeeded is the host told
    /// ("Release now", by [`Agent::close_state`]), so the host's row reads
    /// released rather than lost once the process has gone. A release that
    /// fails is never told: the close goes on as before. Nothing is held
    /// after this call. The names given back, and how long to wait for them
    /// at most (their own time limits, and a margin for the host to ask and
    /// be answered). Without this call a close is as before: the process
    /// ends and its watchdog helper releases what it held.
    pub fn begin_close(&self) -> (Vec<String>, Duration) {
        let (limit, names) = leave(&self.shared, CLOSING, true);
        // Told only of those it shows standing (review H2: one it is
        // releasing itself is answered when it asks).
        let tell = {
            let seen = self.shared.seen.lock().unwrap();
            names
                .iter()
                .filter(|n| {
                    seen.as_ref()
                        .is_some_and(|s| host_shows_standing(&s.state, &self.shared.id, n))
                })
                .cloned()
                .collect()
        };
        *self.shared.closing.lock().unwrap() = Some(Closing {
            names: names.clone(),
            tell,
            told: Told::Not,
        });
        // A release already under way (one the host asked for) is waited
        // for too; with nothing held and nothing under way, nothing is.
        let wait = if limit.is_zero() {
            Duration::ZERO
        } else {
            limit + CLOSE_CONFIRM_WAIT
        };
        (names, wait)
    }
    /// Lane hold-close: whether the holds [`Agent::begin_close`] gave back
    /// are given back here and the host has been seen to have that. The
    /// first call after they are all given back tells the host, on a thread
    /// of its own. Never [`CloseState::Confirmed`] on hope: a release that
    /// failed is [`CloseState::Unconfirmed`] at once; a host that could not
    /// be told is, unless its next state read shows it releasing them itself
    /// (it then asks, and is answered in order).
    pub fn close_state(&self) -> CloseState {
        close_state(&self.shared)
    }
    /// The host's state after a poll.
    pub fn observe(&self, state: &Value, controller: &str, key: &str) {
        if state["capabilities"]["holds"] != true {
            return;
        }
        let _ = self.tx.send(Observed {
            state: state.clone(),
            controller: controller.to_owned(),
            key: key.to_owned(),
        });
    }
    /// For the desktop's settings: where its holds are defined, which, and
    /// what its start-up sweep released.
    pub fn status(&self) -> Value {
        let file = DesktopFile::load(&self.shared.config.settings);
        let held: Vec<String> = self.shared.held.lock().unwrap().keys().cloned().collect();
        json!({
            "settings_file": self.shared.config.settings,
            "names": file.as_ref().map(|f| f.holds.iter().map(|h| h.name.clone()).collect::<Vec<_>>()).unwrap_or_default(),
            "error": file.err().map(|e| format!("{e:#}")).or_else(|| self.shared.error.lock().unwrap().clone()),
            "held": held,
            "watchdog_warning": (*self.shared.watchdog_in_job.lock().unwrap()).then_some(super::WATCHDOG_IN_JOB),
            "released_here": *self.shared.released.lock().unwrap(),
            "startup_sweep": self.shared.startup.iter().map(|s| json!({"name":s.name,"released":s.released,"failure":s.failure})).collect::<Vec<_>>(),
        })
    }
    /// Runs one request (`hold` or `release`) now: (outcome, detail).
    pub fn handle(&self, name: &str, action: &str, max_minutes: u32) -> (String, Option<String>) {
        handle(&self.shared, name, action, max_minutes, None)
    }
    /// This agent's id, as the host knows it.
    pub fn id(&self) -> &str {
        &self.shared.id
    }
}

/// Whether the host's state shows `name` held for this desktop: an
/// applied hold of ours, or a request to us for it.
/// [`wanted`], for the host's tests.
#[cfg(test)]
pub(crate) fn wanted_for_test(state: &Value, id: &str, name: &str) -> bool {
    wanted(state, id, name)
}
fn wanted(state: &Value, id: &str, name: &str) -> bool {
    let holds = &state["holds"];
    holds["active"].as_array().into_iter().flatten().any(|a| {
        a["name"] == name
            && a["desktop"] == id
            // "unknown": the host lost this desktop for a while and has not
            // released the hold; a desktop that comes back keeps it rather
            // than drop it mid-capture (review of hold-state, MEASURED: after
            // a 20 s stall the desktop released the heater within 6 s of
            // coming back, for the rest of the stack).
            && matches!(a["state"].as_str(), Some("held" | "releasing" | "unknown"))
    }) || holds["desktop_requests"]
        .as_array()
        .into_iter()
        .flatten()
        .any(|r| r["name"] == name && r["desktop"] == id)
}

fn run(shared: Arc<Shared>, rx: mpsc::Receiver<Observed>) {
    let mut latest: Option<Observed> = None;
    let mut beat = Instant::now() - Duration::from_secs(3600);
    // The last contact with the host: a state read or a call it answered.
    let mut contact = Instant::now();
    let mut watchdog_checked = Instant::now() - Duration::from_secs(3600);
    let mut last_turn = Instant::now();
    // Set after a gap this process slept through: nothing is released until
    // a fresh reading of the host's state, or `lost_after` without one.
    let mut woke: Option<Instant> = None;
    loop {
        // Review of hold-state: a turn of this loop takes about a quarter of
        // a second. A much longer gap is time this process did not run (it
        // hung, or the machine slept): the host was not unreachable, this
        // desktop was. Read the host before releasing anything for it (MEASURED:
        // a desktop that hung and woke during the next capture undid the hold
        // another desktop had applied for it).
        if last_turn.elapsed() >= Duration::from_secs(10) {
            woke = Some(Instant::now());
            contact = Instant::now();
        }
        let mut fresh = false;
        last_turn = Instant::now();
        match rx.recv_timeout(Duration::from_millis(250)) {
            Ok(seen) => {
                latest = Some(seen);
                fresh = true;
            }
            Err(mpsc::RecvTimeoutError::Timeout) => {}
            Err(mpsc::RecvTimeoutError::Disconnected) => return,
        }
        while let Ok(seen) = rx.try_recv() {
            latest = Some(seen);
            fresh = true;
        }
        // Session-hold round 2: holds a sleep or session-end notice gives
        // back come off before anything else (after a wake, first).
        retry_leaving(&shared);
        let quiet = shared
            .quiet_until
            .lock()
            .unwrap()
            .is_some_and(|t| Instant::now() < t);
        if fresh {
            contact = Instant::now();
            woke = None;
            if let Some(seen) = &latest {
                note_wanted(&shared, &seen.state);
                *shared.seen.lock().unwrap() = Some(seen.clone());
                *shared.seen_at.lock().unwrap() = Some(Instant::now());
            }
        }
        if woke.is_some_and(|t| t.elapsed() >= shared.config.lost_after) {
            woke = None;
        }
        if woke.is_none() {
            release_unwanted(&shared, contact);
        }
        if watchdog_checked.elapsed() >= Duration::from_secs(5) {
            watchdog_checked = Instant::now();
            keep_watchdog(&shared);
        }
        let Some(seen) = latest.clone() else {
            continue;
        };
        if quiet {
            // Session-hold round 2: the host could not be told of a notice;
            // it is to take this desktop as lost (no call, no answer) until
            // then, and mark a capture from its last contact.
            continue;
        }
        let names: Vec<String> = DesktopFile::load(&shared.config.settings)
            .map(|f| f.holds.into_iter().map(|h| h.name).collect())
            .unwrap_or_default();
        let wanted = seen.state["holds"]["entries"]
            .as_array()
            .is_some_and(|e| e.iter().any(|h| h["on"] == "desktop"));
        if (wanted || !shared.held.lock().unwrap().is_empty())
            && beat.elapsed() >= shared.config.heartbeat
        {
            beat = Instant::now();
            let result = (shared.poster)(
                &seen,
                Command::HoldDesktop {
                    names,
                    desktop: Some(shared.id.clone()),
                },
            );
            if result.is_ok() {
                contact = Instant::now();
            }
            *shared.error.lock().unwrap() = result.err().map(|e| format!("{e:#}"));
        }
        if !fresh {
            continue;
        }
        let boot = seen.state["holds"]["boot"].as_str().map(str::to_owned);
        for request in seen.state["holds"]["desktop_requests"]
            .as_array()
            .into_iter()
            .flatten()
        {
            let (Some(id), Some(name), Some(action)) = (
                request["id"].as_u64(),
                request["name"].as_str(),
                request["action"].as_str(),
            ) else {
                continue;
            };
            // Asked of another desktop (two may define the same hold).
            if request["desktop"].as_str().is_some_and(|d| d != shared.id) {
                continue;
            }
            let age = Duration::from_secs_f64(request["age_s"].as_f64().unwrap_or(0.0).max(0.0));
            {
                let mut answered = shared.answered.lock().unwrap();
                if answered
                    .get(&id)
                    .is_some_and(|t| t.elapsed() < age + Duration::from_secs(2))
                {
                    continue;
                }
                answered.insert(id, Instant::now());
                answered.retain(|_, t| t.elapsed() < Duration::from_secs(3600));
            }
            let max_minutes = request["max_minutes"].as_u64().unwrap_or(90) as u32;
            let (name, action) = (name.to_owned(), action.to_owned());
            let (s, seen, boot) = (shared.clone(), seen.clone(), boot.clone());
            let _ = thread::Builder::new()
                .name("desktop-hold".into())
                .spawn(move || {
                    let (outcome, detail) = handle(&s, &name, &action, max_minutes, boot);
                    let result = (s.poster)(
                        &seen,
                        Command::HoldResult {
                            request: id,
                            outcome,
                            detail,
                            desktop: Some(s.id.clone()),
                        },
                    );
                    if let Err(e) = result {
                        *s.error.lock().unwrap() = Some(format!("{e:#}"));
                    }
                });
        }
    }
}

/// A fresh reading of the host's state: each hold it shows held for this
/// desktop is still wanted; one held for a host that has since restarted
/// is not.
fn note_wanted(shared: &Shared, state: &Value) {
    let boot = state["holds"]["boot"].as_str();
    let now = Instant::now();
    let mut held = shared.held.lock().unwrap();
    for (name, h) in held.iter_mut() {
        // Before the restart test: a host that restarted while this desktop
        // hung may have had another desktop apply the hold since (third
        // reading of a6453a463, MEASURED: the restart was noticed first and
        // the old release undid the other desktop's hold).
        h.elsewhere = held_elsewhere(state, &shared.id, name);
        if h.elsewhere {
            continue;
        }
        if boot.is_some() && h.boot.is_some() && boot != h.boot.as_deref() {
            h.host_restarted = true;
            continue;
        }
        if wanted(state, &shared.id, name) {
            h.wanted = now;
        }
    }
}

/// Whether the host's state shows `name` applied by a desktop other than
/// this one, or its `hold` being asked of one (fifth reading: a restart let
/// an old release race the other desktop's `hold` while it was asked).
///
/// Tenth reading: only a hold put on over this one counts: one listed after
/// this desktop's own entry (the host lists holds in the order they went on),
/// or any when this desktop's entry is gone (it was superseded). One beneath
/// it (an older desktop's, lost) waits for this one; blocking on it held both
/// (MEASURED: a stand over a dead desktop's hold could not be released). The
/// host's order, not clocks: a desktop's clock may differ from the host's.
fn held_elsewhere(state: &Value, id: &str, name: &str) -> bool {
    let holds = &state["holds"];
    let active: Vec<&Value> = holds["active"].as_array().into_iter().flatten().collect();
    let mine = active
        .iter()
        .rposition(|a| a["name"] == name && a["desktop"].as_str() == Some(id));
    active.iter().enumerate().any(|(i, a)| {
        mine.is_none_or(|m| i > m)
            && a["name"] == name
            && a["desktop"].as_str().is_some_and(|d| d != id)
            && matches!(
                a["state"].as_str(),
                Some("held" | "releasing" | "unknown" | "failing")
            )
    }) || holds["desktop_requests"]
        .as_array()
        .into_iter()
        .flatten()
        .any(|r| {
            r["name"] == name
                && r["action"] == "hold"
                && r["desktop"].as_str().is_some_and(|d| d != id)
        })
}

/// R2 (review of c8a: a killed host left a desktop's hold applied for 94
/// minutes and through its restart): releases what this desktop holds for a
/// host that no longer asks for it. That is, the host restarted (its
/// `boot` changed), its state stopped showing the hold for
/// `unwanted_after`, or it has not been reached for `lost_after`. The host
/// marks its stack when the desktop stops calling, before this fires. A
/// release that fails is tried again; the record stays for the watchdog.
fn release_unwanted(shared: &Shared, contact: Instant) {
    let now = Instant::now();
    let due: Vec<(String, &'static str)> = {
        let held = shared.held.lock().unwrap();
        held.iter()
            // Session-hold round 2: those a notice gives back have their own
            // retries ([`retry_leaving`]).
            .filter(|(_, h)| !h.leave)
            .filter(|(_, h)| h.retry_at.is_none_or(|t| t <= now))
            .filter_map(|(name, h)| {
                // Unreachable first: with no host to ask, it is put back
                // (the house before the picture; the host has marked the
                // stack by then). Else not while another desktop holds it.
                let why = if contact.elapsed() >= shared.config.lost_after {
                    UNREACHABLE
                } else if h.elsewhere {
                    return None;
                } else if h.host_restarted {
                    "the host restarted"
                } else if contact.saturating_duration_since(h.wanted)
                    >= shared.config.unwanted_after
                {
                    "the host no longer holds it"
                } else {
                    return None;
                };
                Some((name.clone(), why))
            })
            .collect()
    };
    for (name, why) in due {
        let Some(h) = shared.held.lock().unwrap().remove(&name) else {
            continue;
        };
        let present = h.lease.present();
        let result = if present {
            undo(&h.lease.record)
        } else {
            Ok(())
        };
        match result {
            Ok(()) => {
                h.lease.remove();
                if present && why != UNREACHABLE {
                    note_in_order(shared, &name);
                }
                // Eighth reading: an earlier hold below this one comes off
                // now, after it.
                let _ = sweep(&shared.config.records);
                shared
                    .released
                    .lock()
                    .unwrap()
                    .push(json!({"name": name, "why": why}));
            }
            Err(e) => {
                *shared.error.lock().unwrap() = Some(format!("{name} could not be released: {e}"));
                let mut h = h;
                h.retry_at = Some(now + shared.config.retry_every);
                shared.held.lock().unwrap().insert(name, h);
            }
        }
    }
}

const UNREACHABLE: &str = "the host could not be reached";

fn note_in_order(shared: &Shared, name: &str) {
    let mut in_order = shared.in_order.lock().unwrap();
    in_order.retain(|_, t| t.elapsed() < Duration::from_secs(24 * 3600));
    in_order.insert(name.to_owned(), Instant::now());
}

// ----- sleep and session end (session-hold round 2, decision 1) -----

/// The last notice, while it still counts.
fn notice_active(shared: &Shared) -> Option<Notice> {
    (*shared.notice.lock().unwrap()).filter(|n| n.at.elapsed() < NOTICE_STALE)
}
/// A record's own time limit (its release, and its check after it).
fn record_limit(h: &Held) -> Duration {
    match &h.lease.record.undo {
        Undo::Command { timeout_s, .. } => Duration::from_secs(u64::from(*timeout_s)),
        _ => Duration::from_secs(u64::from(DEFAULT_TIMEOUT_S)),
    }
}
fn on_notice(shared: &Arc<Shared>, n: PowerNotice) -> NoticeOutcome {
    let t = Instant::now();
    let held = shared.held.lock().unwrap().len();
    let done = match n {
        PowerNotice::Suspend => {
            let (limit, _) = leave(shared, SLEEP, false);
            wait_left(shared, t + SLEEP_WAIT.min(limit))
        }
        PowerNotice::QueryEndSession => {
            let (limit, _) = leave(shared, SESSION_END, false);
            wait_left(shared, t + QUERY_END_WAIT.min(limit))
        }
        PowerNotice::EndSession { ending: true } => {
            // No longer than the holds' own time limit from the notice.
            let until = notice_active(shared).map_or(t, |n| n.at + n.limit);
            wait_left(shared, until)
        }
        PowerNotice::EndSession { ending: false } => {
            // Called off: what was given back stays given back; a Start
            // holds it afresh, with its settle.
            *shared.notice.lock().unwrap() = None;
            all_left(shared)
        }
        PowerNotice::Resume => {
            // Awake: a release the sleep froze finishes (its program is
            // waited out), and one that failed or never ran is run now,
            // before this desktop holds anything again.
            let limit = notice_active(shared).map_or(Duration::ZERO, |n| n.limit);
            wait_left(shared, t + limit);
            let names: Vec<String> = shared
                .held
                .lock()
                .unwrap()
                .iter()
                .filter(|(_, h)| h.leave)
                .map(|(n, _)| n.clone())
                .collect();
            let why = notice_active(shared).map_or(SLEEP, |n| n.why);
            for name in names {
                give_back_now(shared, &name, why);
            }
            *shared.notice.lock().unwrap() = None;
            all_left(shared)
        }
    };
    NoticeOutcome {
        held,
        done,
        waited: t.elapsed(),
    }
}
/// Starts giving back every hold this desktop holds (one under another
/// desktop's hold waits for that one, as ever: they come off in the reverse
/// order they went on), each on a thread of its own, and tells the host.
/// Returns the longest time limit among them, and the names it gives back.
///
/// Lane hold-close, `close`: only the holds the host's last state shows
/// standing for this desktop (kept for the next stack, or a stand), and the
/// host is not told here: it is told by [`close_state`] once each is given
/// back. A capture's own hold is left as before (the watchdog helper, and
/// the host's "lost" with the stack marked from the last contact).
fn leave(shared: &Arc<Shared>, why: &'static str, close: bool) -> (Duration, Vec<String>) {
    let seen = shared.seen.lock().unwrap().clone();
    let standing = |name: &str| {
        seen.as_ref()
            .is_some_and(|s| host_shows_standing(&s.state, &shared.id, name))
    };
    // Review of hold-close, H2: one the host is releasing itself (the end of
    // the kept time, Release now, a cap) whose request this desktop has not
    // picked up yet is given back too; the host is not told of it, and the
    // close waits until its own request is answered, in order.
    let releasing = |name: &str| {
        seen.as_ref()
            .is_some_and(|s| host_shows_releasing(&s.state, &shared.id, name))
    };
    let names: Vec<(String, Duration)> = {
        let mut held = shared.held.lock().unwrap();
        held.iter_mut()
            .filter(|(n, h)| !h.elsewhere && (!close || standing(n) || releasing(n)))
            .map(|(n, h)| {
                h.leave = true;
                h.retry_at = None;
                (n.clone(), record_limit(h))
            })
            .collect()
    };
    // Review of session-hold, round 2: a release already under way (one the
    // host asked for: the kept time's end, Release now, a cap) counts as this
    // notice's too, so a session end is held for it and a sleep waits for it
    // (MEASURED: a session end 0.5 s into a 3 s release returned at once, and
    // a real one would have ended the desktop with its release).
    // Review of hold-close, H1: every release under way, also one an earlier
    // notice or a close began (already marked), counts in this one's time
    // limit (MEASURED: a session end during a close's own release was held
    // 0 ms). Marking one already marked changes nothing.
    let under_way: Vec<String> = {
        let mut leaving = shared.leaving.lock().unwrap();
        leaving
            .iter_mut()
            .map(|(name, notice)| {
                *notice = true;
                name.clone()
            })
            .collect()
    };
    let file = DesktopFile::load(&shared.config.settings).ok();
    let under_way_limit = under_way
        .iter()
        .map(|name| {
            let s = file
                .as_ref()
                .and_then(|f| f.holds.iter().find(|h| h.name == *name))
                .map_or(DEFAULT_TIMEOUT_S, |h| h.timeout_s);
            Duration::from_secs(u64::from(s))
        })
        .max()
        .unwrap_or_default();
    let limit = names
        .iter()
        .map(|(_, l)| *l)
        .max()
        .unwrap_or_default()
        .max(under_way_limit);
    *shared.notice.lock().unwrap() = Some(Notice {
        at: Instant::now(),
        why,
        limit,
    });
    if names.is_empty() {
        return (limit, Vec::new());
    }
    let given: Vec<String> = names.iter().map(|(n, _)| n.clone()).collect();
    // The host first: a capture in flight is marked from here, as "Release
    // now" marks it, and its row reads released (not lost). If it cannot be
    // told, this desktop stays silent until the host takes it as lost and
    // marks the capture from its last contact, as it does for a PC asleep.
    if !close {
        let (s, told) = (shared.clone(), names.clone());
        let _ = thread::Builder::new()
            .name("desktop-hold-notice-host".into())
            .spawn(move || {
                let ok = seen.is_some_and(|seen| {
                    told.iter().all(|(name, _)| {
                        (s.poster)(&seen, Command::HoldReleaseNow { name: name.clone() }).is_ok()
                    })
                });
                if !ok {
                    *s.quiet_until.lock().unwrap() = Some(Instant::now() + s.config.lost_after);
                }
            });
    }
    for (name, _) in names {
        {
            // One the host asked to release now is waited for as this
            // notice's (it may be the release that gives it back).
            let mut leaving = shared.leaving.lock().unwrap();
            let under_way = leaving.contains_key(&name);
            leaving.insert(name.clone(), true);
            if under_way {
                continue;
            }
        }
        let s = shared.clone();
        let spawned = thread::Builder::new()
            .name("desktop-hold-leave".into())
            .spawn({
                let name = name.clone();
                move || give_back_taken(&s, &name, why)
            });
        if spawned.is_err() {
            give_back_taken(shared, &name, why);
        }
    }
    (limit, given)
}
/// Lane hold-close: after a close's holds are given back here, how long the
/// host has at most to ask for each and read this desktop's answer (it asks
/// on its next state read; this desktop reads it at least once a second).
pub const CLOSE_CONFIRM_WAIT: Duration = Duration::from_secs(10);

/// Whether the host's `state` shows `name` released by this desktop (`id`):
/// every row of it for this desktop reads released (not by a watchdog, which
/// the host cannot place), and nothing is being asked of it. No row at all:
/// the host holds nothing of it for this desktop.
fn host_has_released(state: &Value, id: &str, name: &str) -> bool {
    let holds = &state["holds"];
    let rows_released = holds["active"]
        .as_array()
        .into_iter()
        .flatten()
        .filter(|a| a["name"] == name && a["desktop"].as_str() == Some(id))
        .all(|a| a["state"] == "released" && a["ended"] != "watchdog");
    let asked = holds["desktop_requests"]
        .as_array()
        .into_iter()
        .flatten()
        .any(|r| r["name"] == name && r["desktop"].as_str().is_none_or(|d| d == id));
    rows_released && !asked
}
/// Whether the host's `state` shows `name` held for this desktop (`id`) and
/// standing: kept for the next stack, or a stand; not a capture's own.
fn host_shows_standing(state: &Value, id: &str, name: &str) -> bool {
    state["holds"]["active"]
        .as_array()
        .into_iter()
        .flatten()
        .any(|a| {
            a["name"] == name
                && a["desktop"].as_str() == Some(id)
                && a["state"] == "held"
                && a["standing"] == true
        })
}
/// Review of hold-close, H2: whether the host's `state` shows itself
/// releasing `name` of this desktop (`id`): its row `releasing`, or a
/// release asked of this desktop.
fn host_shows_releasing(state: &Value, id: &str, name: &str) -> bool {
    let holds = &state["holds"];
    holds["active"].as_array().into_iter().flatten().any(|a| {
        a["name"] == name && a["desktop"].as_str() == Some(id) && a["state"] == "releasing"
    }) || holds["desktop_requests"]
        .as_array()
        .into_iter()
        .flatten()
        .any(|r| r["name"] == name && r["action"] == "release" && r["desktop"].as_str() == Some(id))
}
/// [`host_has_released`], [`host_shows_standing`] and
/// [`host_shows_releasing`], for the host's tests.
#[cfg(test)]
pub(crate) fn host_reads_for_test(state: &Value, id: &str, name: &str) -> (bool, bool, bool) {
    (
        host_has_released(state, id, name),
        host_shows_standing(state, id, name),
        host_shows_releasing(state, id, name),
    )
}
/// Lane hold-close: what a close gave back, and whether the host was told.
#[derive(Clone, Debug)]
struct Closing {
    names: Vec<String>,
    /// Those the host is told of ("Release now"): the ones it showed
    /// standing. One it was releasing itself is not told (review H2).
    tell: Vec<String>,
    /// Whether the host was told; it is told once every hold is given back.
    told: Told,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Told {
    Not,
    Telling,
    /// It took "Release now" for each (or none was to be told).
    Yes,
    /// It could not be told, or refused, then.
    Failed(Instant),
}
/// How long after a refused or failed telling a fresh state read is waited
/// for (the desktop reads the host at least once a second).
const TOLD_FAILED_READ: Duration = Duration::from_secs(3);
fn close_state(shared: &Arc<Shared>) -> CloseState {
    let Some(closing) = shared.closing.lock().unwrap().clone() else {
        return CloseState::Waiting;
    };
    // Given back here first: nothing under way, nothing left with a failure.
    {
        let leaving = shared.leaving.lock().unwrap();
        if leaving.values().any(|notice| *notice) {
            return CloseState::Waiting;
        }
        let held = shared.held.lock().unwrap();
        if closing.names.iter().any(|n| held.contains_key(n)) || held.values().any(|h| h.leave) {
            // Never told: the host keeps it held, then takes this desktop
            // as lost, as before this lane.
            return CloseState::Unconfirmed;
        }
    }
    if closing.names.is_empty() {
        return CloseState::Confirmed;
    }
    // Each is given back: now the host is told, once, as "Release now" (it
    // asks this desktop, which answers released, in order).
    let seen = shared.seen.lock().unwrap().clone();
    if let Some(seen) = &seen
        && closing
            .names
            .iter()
            .all(|n| host_has_released(&seen.state, &shared.id, n))
    {
        return CloseState::Confirmed;
    }
    match closing.told {
        Told::Not if closing.tell.is_empty() => {
            // Only ones the host is releasing itself: it asks, and is
            // answered in order.
            if let Some(c) = shared.closing.lock().unwrap().as_mut() {
                c.told = Told::Yes;
            }
            CloseState::Waiting
        }
        Told::Not => {
            if let Some(c) = shared.closing.lock().unwrap().as_mut() {
                c.told = Told::Telling;
            }
            // On a thread of its own: the caller may be the window's.
            let (s, names) = (shared.clone(), closing.tell);
            let tell = move || {
                let ok = seen.as_ref().is_some_and(|seen| {
                    names.iter().all(|name| {
                        (s.poster)(seen, Command::HoldReleaseNow { name: name.clone() }).is_ok()
                    })
                });
                if let Some(c) = s.closing.lock().unwrap().as_mut() {
                    c.told = if ok {
                        Told::Yes
                    } else {
                        Told::Failed(Instant::now())
                    };
                }
            };
            if let Err(e) = thread::Builder::new()
                .name("desktop-hold-close-host".into())
                .spawn(tell)
            {
                *shared.error.lock().unwrap() = Some(format!("{e}"));
                if let Some(c) = shared.closing.lock().unwrap().as_mut() {
                    c.told = Told::Failed(Instant::now());
                }
            }
            CloseState::Waiting
        }
        Told::Telling | Told::Yes => CloseState::Waiting,
        Told::Failed(at) => {
            // Review H2: refused, perhaps because the host had begun its own
            // release (the kept time ended) after this desktop's last read.
            // A state read after the refusal decides: the host releasing
            // them itself is waited for (it asks, and is answered in order);
            // otherwise, or with no read in time, the host could not be told
            // and takes this desktop as lost, as before this lane.
            let fresh = shared.seen_at.lock().unwrap().is_some_and(|t| t > at);
            if fresh {
                // Read after `seen_at`: at least as new (it is set first).
                let seen = shared.seen.lock().unwrap().clone();
                let releasing = seen.as_ref().is_some_and(|s| {
                    closing
                        .names
                        .iter()
                        .any(|n| host_shows_releasing(&s.state, &shared.id, n))
                });
                if releasing {
                    CloseState::Waiting
                } else {
                    CloseState::Unconfirmed
                }
            } else if at.elapsed() < TOLD_FAILED_READ {
                CloseState::Waiting
            } else {
                CloseState::Unconfirmed
            }
        }
    }
}

/// Gives `name` back now unless that is under way already.
fn give_back_now(shared: &Shared, name: &str, why: &'static str) {
    {
        let mut leaving = shared.leaving.lock().unwrap();
        let under_way = leaving.contains_key(name);
        leaving.insert(name.to_owned(), true);
        if under_way {
            return;
        }
    }
    give_back_taken(shared, name, why);
}
/// Gives `name` back (it is in `leaving`, by the caller): its release with
/// this desktop's own record and token; on success the record goes, as in
/// order; on failure it stays, to be tried again ([`retry_leaving`]).
fn give_back_taken(shared: &Shared, name: &str, why: &'static str) {
    let taken = shared.held.lock().unwrap().remove(name);
    if let Some(h) = taken {
        let started = Instant::now();
        let present = h.lease.present();
        let result = if present {
            undo(&h.lease.record)
        } else {
            Ok(())
        };
        match result {
            Ok(()) => {
                h.lease.remove();
                if present {
                    note_in_order(shared, name);
                }
                let _ = sweep(&shared.config.records);
                // Names, reasons and times only; never a program or a token.
                shared.released.lock().unwrap().push(json!({
                    "name": name, "why": why, "took_ms": started.elapsed().as_millis() as u64,
                }));
            }
            Err(e) => {
                *shared.error.lock().unwrap() = Some(format!("{name} could not be released: {e}"));
                let mut h = h;
                h.leave = true;
                h.retry_at = Some(Instant::now() + shared.config.retry_every);
                shared.held.lock().unwrap().insert(name.to_owned(), h);
            }
        }
    }
    shared.leaving.lock().unwrap().remove(name);
    shared.left.notify_all();
}
/// Whether nothing is being given back for a notice and nothing is left to
/// give back (a release the host asked for of a hold that was not to be
/// given back does not count).
fn all_left(shared: &Shared) -> bool {
    // One snapshot: the set first, then the holds (the order every taker
    // locks them in).
    let leaving = shared.leaving.lock().unwrap();
    !leaving.values().any(|notice| *notice)
        && !shared.held.lock().unwrap().values().any(|h| h.leave)
}
/// Waits until nothing is being given back, or `until`; then [`all_left`].
fn wait_left(shared: &Shared, until: Instant) -> bool {
    let mut leaving = shared.leaving.lock().unwrap();
    while leaving.values().any(|notice| *notice) {
        let now = Instant::now();
        if now >= until {
            break;
        }
        leaving = shared.left.wait_timeout(leaving, until - now).unwrap().0;
    }
    drop(leaving);
    all_left(shared)
}
/// Waits while `name` is being given back (at most `limit`), then marks it
/// as being released by the caller, who removes it and signals when done.
fn take_name(shared: &Shared, name: &str, limit: Duration) {
    let until = Instant::now() + limit;
    let mut leaving = shared.leaving.lock().unwrap();
    while leaving.contains_key(name) {
        let now = Instant::now();
        if now >= until {
            break;
        }
        leaving = shared.left.wait_timeout(leaving, until - now).unwrap().0;
    }
    leaving.insert(name.to_owned(), false);
}
/// A hold a notice gives back whose release failed is tried again when its
/// retry is due.
fn retry_leaving(shared: &Shared) {
    let now = Instant::now();
    let due: Vec<String> = shared
        .held
        .lock()
        .unwrap()
        .iter()
        .filter(|(_, h)| h.leave && h.retry_at.is_none_or(|t| t <= now))
        .map(|(n, _)| n.clone())
        .collect();
    let why = notice_active(shared).map_or(SLEEP, |n| n.why);
    for name in due {
        give_back_now(shared, &name, why);
    }
}

/// [`super::ensure_watchdog_started`] for this desktop's records, noting a
/// helper left in this process's job (lane c8b: a standing notice).
fn ensure_watchdog_noting(shared: &Shared) -> Result<()> {
    if let Some(start) =
        super::ensure_watchdog_started(&shared.config.watchdog, &shared.config.records)?
    {
        *shared.watchdog_in_job.lock().unwrap() = start == super::WatchdogStart::InJob;
    }
    Ok(())
}
/// While this desktop has hold records, a helper runs.
fn keep_watchdog(shared: &Shared) {
    let mode = DesktopFile::load(&shared.config.settings)
        .ok()
        .and_then(|f| f.watchdog)
        .unwrap_or(WatchdogMode::Helper);
    if mode == WatchdogMode::Helper && !shared.config.watchdog.is_empty() {
        let _ = ensure_watchdog_noting(shared);
    }
}

fn handle(
    shared: &Shared,
    name: &str,
    action: &str,
    max_minutes: u32,
    boot: Option<String>,
) -> (String, Option<String>) {
    let failed = |why: String| ("failed".to_owned(), Some(why));
    match action {
        "hold" | "hold_unchecked" => {
            // Fifteenth reading: after a silent check, the host asks it held
            // again without its check (it would wait the whole limit twice).
            let unchecked = action == "hold_unchecked";
            // Session-hold round 2: nothing is held while this PC is going
            // to sleep or ending its session, nor over one being given back.
            if let Some(n) = notice_active(shared) {
                let again = if n.why == CLOSING {
                    "press Start again once Strehl is open on this PC"
                } else {
                    "press Start again when this PC is back"
                };
                return (
                    "refused".to_owned(),
                    Some(format!(
                        "{name} is not held now: {}; {again} (it then settles in full)",
                        n.why
                    )),
                );
            }
            if shared.leaving.lock().unwrap().get(name) == Some(&true) {
                return (
                    "refused".to_owned(),
                    Some(format!(
                        "{name} is being given back now; press Start again in a few seconds (it then settles in full)"
                    )),
                );
            }
            // R4: one record per hold. One not yet released (its release
            // failing) is not applied again over it.
            if shared.held.lock().unwrap().contains_key(name) {
                // Tenth reading: say which action clears it. A record kept
                // because its release is failing: Retry. One kept because
                // the host lost this desktop while it held it: Dismiss.
                let failing = shared
                    .held
                    .lock()
                    .unwrap()
                    .get(name)
                    .is_some_and(|h| h.retry_at.is_some());
                // Twelfth reading: the action that clears it, where there is
                // one. Listed by the host still (wanted lately): the host
                // shows it as a lost hold, with Dismiss. Not listed: nothing
                // to do; it comes off by itself shortly.
                let listed = shared
                    .held
                    .lock()
                    .unwrap()
                    .get(name)
                    .is_some_and(|h| h.wanted.elapsed() < shared.config.unwanted_after);
                // Thirteenth reading: "refused": nothing was run.
                let refused = |why: String| ("refused".to_owned(), Some(why));
                return refused(if failing {
                    format!(
                        "{name} is still held on this desktop from before; its release has not succeeded yet: Retry it"
                    )
                } else if listed {
                    format!(
                        "{name} is still held on this desktop by an earlier hold, shown as lost: Dismiss it, and this desktop lets it go within about 10 s"
                    )
                } else {
                    format!(
                        "{name} is still held on this desktop by an earlier hold; this desktop lets it go within about 10 s, then try again"
                    )
                });
            }
            let file = match DesktopFile::load(&shared.config.settings) {
                Ok(f) => f,
                Err(e) => return failed(format!("{e:#}")),
            };
            let Some(cmd) = file.holds.iter().find(|h| h.name == name) else {
                return failed(format!("this desktop has no hold named {name:?}"));
            };
            let timeout = Duration::from_secs(u64::from(cmd.timeout_s));
            let deadline = Duration::from_secs(u64::from(max_minutes.clamp(1, 1440)) * 60 + 4 * 60);
            // Fifth reading of hold-state: applied over another hold (its
            // desktop lost), the release puts back what it found, which is
            // held, and `check` will read held after it. That release is
            // done, not failed: retried, it would put that state back again
            // after the earlier hold's own release. Its record keeps no
            // `check`, for every release of it, the watchdog's too.
            // Ninth reading: no sweep in this folder undoes an older record
            // of this hold while this one is put on (until it is in `held`).
            let _apply = super::apply_mutex(&shared.config.records);
            let found_held = !unchecked
                && !cmd.check.is_empty()
                && reading(&run_program(&cmd.check, None, Some(""), timeout)) == Reading::Held;
            let mut lease = match Lease::create_applying(
                &shared.config.records,
                name,
                Undo::Command {
                    release: cmd.release.clone(),
                    check: if found_held {
                        Vec::new()
                    } else {
                        cmd.check.clone()
                    },
                    timeout_s: cmd.timeout_s,
                },
                deadline,
                Some(timeout),
            ) {
                Ok(l) => l,
                Err(e) => return failed(format!("{e:#}")),
            };
            let mode = file.watchdog.unwrap_or(WatchdogMode::Helper);
            if mode == WatchdogMode::Helper
                && let Err(e) = ensure_watchdog_noting(shared)
            {
                lease.remove();
                return failed(format!("{e:#}"));
            }
            let ran = lease.run_hold(&cmd.hold, timeout);
            let result = if !ran.ok() {
                failed(ran.describe("hold", timeout))
            } else if cmd.check.is_empty() {
                // Review of hold-state (91f58e80c): `hold_unchecked` skips
                // only the check before the hold. The check after it is what
                // says the hold took; skipped, a hold that did not switch the
                // appliance was journalled held.
                ("held".into(), None)
            } else {
                let c = run_program(&cmd.check, None, Some(&lease.record.token), timeout);
                match reading(&c) {
                    Reading::Held => ("held".into(), None),
                    Reading::Released => failed("`check` reads released after `hold`".into()),
                    Reading::Unknown => ("unknown".into(), Some(c.describe("check", timeout))),
                }
            };
            // Kept whatever `hold` did: the host asks for its release.
            shared.held.lock().unwrap().insert(
                name.to_owned(),
                Held {
                    lease,
                    boot,
                    wanted: Instant::now(),
                    retry_at: None,
                    host_restarted: false,
                    elsewhere: false,
                    leave: false,
                },
            );
            // Applied again: an earlier "put back in order" no longer answers.
            shared.in_order.lock().unwrap().remove(name);
            // Session-hold round 2: a sleep or session-end notice came while
            // `hold` ran: given back at once, and the host told it failed.
            if let Some(n) = notice_active(shared) {
                if let Some(h) = shared.held.lock().unwrap().get_mut(name) {
                    h.leave = true;
                }
                give_back_now(shared, name, n.why);
                return (
                    "failed".into(),
                    Some(format!("{name} was given back: {}", n.why)),
                );
            }
            result
        }
        "release" | "release_unchecked" => {
            // Session-hold round 2: being given back for a notice: answered
            // when that is done (each program has its own time limit). This
            // release is then the one under way, so a notice meanwhile waits
            // for it rather than run it twice.
            take_name(shared, name, Duration::from_secs(2 * 600 + 30));
            let answer = (|| {
                // One a notice gives back, its release run here: counted as
                // the notice's until it ends (taken and marked at once, so a
                // notice waiting never sees it neither held nor under way).
                let held = {
                    let mut leaving = shared.leaving.lock().unwrap();
                    let held = shared.held.lock().unwrap().remove(name);
                    if held.as_ref().is_some_and(|h| h.leave) {
                        leaving.insert(name.to_owned(), true);
                    }
                    held
                };
                let Some(h) = held else {
                    // Put back already, in order, by this desktop: as released.
                    if shared.in_order.lock().unwrap().contains_key(name) {
                        return ("released".into(), None);
                    }
                    // Released already: by this desktop's watchdog, its own
                    // release of a hold the host could not be reached for, or
                    // its start-up sweep after a restart.
                    return ("released".into(), Some("watchdog".into()));
                };
                if h.elsewhere {
                    shared.held.lock().unwrap().insert(name.to_owned(), h);
                    return failed(format!(
                        "another desktop holds {name} now; this desktop puts it back after that hold ends"
                    ));
                }
                if !h.lease.present() {
                    h.lease.remove();
                    return ("released".into(), Some("watchdog".into()));
                }
                // Rig night 3: "checked" when its `check` read the appliance
                // released after the release (the host then knows it is back).
                let mut record = h.lease.record.clone();
                if action == "release_unchecked"
                    && let Undo::Command { check, .. } = &mut record.undo
                {
                    check.clear();
                }
                // Sixteenth reading: "checked" only when its check read the
                // appliance released (a check that could not say is no read-back;
                // MEASURED: a release that did nothing settled the hold).
                match super::undo_read(&record) {
                    Ok(_) if action == "release_unchecked" => {
                        // Sixteenth reading: run without its check, so nothing
                        // confirms it: "release_run", not released, and not in
                        // order (a broken release would read as put back).
                        h.lease.remove();
                        let _ = sweep(&shared.config.records);
                        ("release_run".into(), None)
                    }
                    Ok(checked) => {
                        h.lease.remove();
                        note_in_order(shared, name);
                        // Eighth reading: an earlier hold of this name that this
                        // one was put on over, whose owner is gone, comes off
                        // now, after this one (the sweep takes newest first). It
                        // put back what the first hold found: the host may
                        // settle the name as with a check.
                        let below = sweep(&shared.config.records)
                            .iter()
                            .any(|s| s.name == name && s.released);
                        (
                            "released".into(),
                            (checked || below).then(|| "checked".to_owned()),
                        )
                    }
                    Err(why) => {
                        // Fifteenth reading: a release the host asked for that
                        // failed is a failing release here too (its refusal then
                        // says Retry), and is tried again.
                        let mut h = h;
                        h.retry_at = Some(Instant::now() + shared.config.retry_every);
                        // Session-hold round 2: with a sleep or session end under
                        // way, it is one to give back whatever the host wants.
                        h.leave |= notice_active(shared).is_some();
                        shared.held.lock().unwrap().insert(name.to_owned(), h);
                        failed(why)
                    }
                }
            })();
            shared.leaving.lock().unwrap().remove(name);
            shared.left.notify_all();
            answer
        }
        // Eleventh reading: alive, answered at once from this desktop's own
        // records (no program run): "held" (detail "check" when its record
        // has a check the host may then ask for), or "released".
        "alive" => {
            let held = shared.held.lock().unwrap();
            match held.get(name) {
                Some(h) if h.lease.present() => {
                    let check = matches!(&h.lease.record.undo, Undo::Command { check, .. } if !check.is_empty());
                    ("held".into(), check.then(|| "check".to_owned()))
                }
                _ => ("released".into(), Some("not held here".into())),
            }
        }
        // Tenth reading: is this hold still on? Held here, and its `check`
        // (when it has one in its record) reads held now.
        "confirm" => {
            let held = shared.held.lock().unwrap();
            let Some(h) = held.get(name) else {
                return ("released".into(), Some("not held here".into()));
            };
            if !h.lease.present() {
                return ("released".into(), Some("watchdog".into()));
            }
            let record = h.lease.record.clone();
            drop(held);
            match &record.undo {
                Undo::Command {
                    check, timeout_s, ..
                } if !check.is_empty() => {
                    let timeout = Duration::from_secs(u64::from(*timeout_s));
                    match reading(&run_program(check, None, Some(&record.token), timeout)) {
                        Reading::Held => ("held".into(), None),
                        Reading::Released => {
                            ("released".into(), Some("check reads released".into()))
                        }
                        Reading::Unknown => ("unknown".into(), None),
                    }
                }
                _ => ("held".into(), None),
            }
        }
        // Review of hold-state (eighth reading): the host's own no-token
        // restore after the last hold over an unsettled one. It asks only
        // for an appliance nobody holds: if this desktop holds the hold now
        // (the next capture applied it meanwhile), nothing is run; "restore"
        // would release that capture's hold.
        "restore_idle" => {
            // Ninth reading: after any `hold` of it being put on here has
            // finished (it holds the folder's apply mutex until it is in
            // `held`), so this cannot run beside it.
            let _apply = super::apply_mutex(&shared.config.records);
            if shared.held.lock().unwrap().contains_key(name) {
                return failed(format!("this desktop holds {name} now; nothing was run"));
            }
            handle(shared, name, "restore", max_minutes, boot)
        }
        // Lane hold-state (rig re-test): run the release program whatever
        // this desktop holds: with its own record's token when it holds the
        // hold, else with none (a release is a restore, safe to run twice).
        // Answers "released" only when `check` reads released afterwards;
        // else "release_run": the program ran and exited 0, which says
        // nothing of the appliance (review of hold-state: a script that does
        // nothing without a token would read released).
        "restore" => {
            let file = match DesktopFile::load(&shared.config.settings) {
                Ok(f) => f,
                Err(e) => return failed(format!("{e:#}")),
            };
            let Some(cmd) = file.holds.iter().find(|h| h.name == name) else {
                return failed(format!("this desktop has no hold named {name:?}"));
            };
            let timeout = Duration::from_secs(u64::from(cmd.timeout_s));
            if shared.held.lock().unwrap().contains_key(name) {
                let (outcome, detail) = handle(shared, name, "release", max_minutes, boot);
                if outcome != "released" {
                    return (outcome, detail);
                }
            } else {
                let ran = run_program(&cmd.release, Some(""), Some(""), timeout);
                if !ran.ok() {
                    return failed(ran.describe("release", timeout));
                }
            }
            if cmd.check.is_empty() {
                return ("release_run".into(), Some("no check".into()));
            }
            let c = run_program(&cmd.check, None, Some(""), timeout);
            match reading(&c) {
                Reading::Released => ("released".into(), None),
                Reading::Held => failed("`check` still reads held after `release`".into()),
                Reading::Unknown => ("release_run".into(), Some(c.describe("check", timeout))),
            }
        }
        _ => failed("unknown request".into()),
    }
}

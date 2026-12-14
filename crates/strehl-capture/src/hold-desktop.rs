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
    sync::{Arc, Mutex, mpsc},
    thread,
    time::{Duration, Instant},
};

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
}
/// The desktop side of the holds.
pub struct Agent {
    tx: mpsc::Sender<Observed>,
    shared: Arc<Shared>,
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
        });
        let (tx, rx) = mpsc::channel::<Observed>();
        let s = shared.clone();
        let _ = thread::Builder::new()
            .name("desktop-holds".into())
            .spawn(move || run(s, rx));
        Self { tx, shared }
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
        if fresh {
            contact = Instant::now();
            woke = None;
            if let Some(seen) = &latest {
                note_wanted(&shared, &seen.state);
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
                },
            );
            // Applied again: an earlier "put back in order" no longer answers.
            shared.in_order.lock().unwrap().remove(name);
            result
        }
        "release" | "release_unchecked" => {
            let held = shared.held.lock().unwrap().remove(name);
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
                    shared.held.lock().unwrap().insert(name.to_owned(), h);
                    failed(why)
                }
            }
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

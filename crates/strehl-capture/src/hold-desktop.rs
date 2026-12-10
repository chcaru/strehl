//! C8 step 3: holds whose `command` runs on the desktop (`on: desktop`). The
//! host owns the sequence and asks; this agent, inside the desktop process,
//! runs the desktop's own programs from the desktop's own settings file and
//! answers with an outcome. The programs and the token never leave this
//! machine. A record per hold and a detached watchdog release it if the
//! desktop dies; the agent's start-up sweep releases what a previous run
//! left.
use super::{
    DEFAULT_TIMEOUT_S, Lease, Reading, Swept, Undo, WatchdogMode, check_argv, check_name, reading,
    run_program, spawn_watchdog, sweep, undo,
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
        let file: Self = serde_json::from_slice(&bytes)
            .with_context(|| format!("Read the holds in {}", path.display()))?;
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

struct Shared {
    config: AgentConfig,
    held: Mutex<HashMap<String, Lease>>,
    startup: Vec<Swept>,
    /// Requests answered: id and when, so a restarted host's reused ids
    /// are told apart by their age.
    answered: Mutex<HashMap<u64, Instant>>,
    error: Mutex<Option<String>>,
    poster: Poster,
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
            held: Mutex::new(HashMap::new()),
            startup,
            answered: Mutex::new(HashMap::new()),
            error: Mutex::new(None),
            poster,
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
            "startup_sweep": self.shared.startup.iter().map(|s| json!({"name":s.name,"released":s.released,"failure":s.failure})).collect::<Vec<_>>(),
        })
    }
    /// Runs one request (`hold` or `release`) now: (outcome, detail).
    pub fn handle(&self, name: &str, action: &str, max_minutes: u32) -> (String, Option<String>) {
        handle(&self.shared, name, action, max_minutes)
    }
}

fn run(shared: Arc<Shared>, rx: mpsc::Receiver<Observed>) {
    let mut latest: Option<Observed> = None;
    let mut beat = Instant::now() - Duration::from_secs(3600);
    loop {
        match rx.recv_timeout(Duration::from_millis(250)) {
            Ok(seen) => latest = Some(seen),
            Err(mpsc::RecvTimeoutError::Timeout) => {}
            Err(mpsc::RecvTimeoutError::Disconnected) => return,
        }
        while let Ok(seen) = rx.try_recv() {
            latest = Some(seen);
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
        if wanted && beat.elapsed() >= shared.config.heartbeat {
            beat = Instant::now();
            let result = (shared.poster)(&seen, Command::HoldDesktop { names });
            *shared.error.lock().unwrap() = result.err().map(|e| format!("{e:#}"));
        }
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
            let s = shared.clone();
            let seen = seen.clone();
            let _ = thread::Builder::new()
                .name("desktop-hold".into())
                .spawn(move || {
                    let (outcome, detail) = handle(&s, &name, &action, max_minutes);
                    let result = (s.poster)(
                        &seen,
                        Command::HoldResult {
                            request: id,
                            outcome,
                            detail,
                        },
                    );
                    if let Err(e) = result {
                        *s.error.lock().unwrap() = Some(format!("{e:#}"));
                    }
                });
        }
    }
}

fn handle(shared: &Shared, name: &str, action: &str, max_minutes: u32) -> (String, Option<String>) {
    let failed = |why: String| ("failed".to_owned(), Some(why));
    match action {
        "hold" => {
            if shared.held.lock().unwrap().contains_key(name) {
                return ("held".into(), None);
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
            let mut lease = match Lease::create(
                &shared.config.records,
                name,
                Undo::Command {
                    release: cmd.release.clone(),
                    check: cmd.check.clone(),
                    timeout_s: cmd.timeout_s,
                },
                deadline,
            ) {
                Ok(l) => l,
                Err(e) => return failed(format!("{e:#}")),
            };
            let mode = file.watchdog.unwrap_or(WatchdogMode::Helper);
            if mode == WatchdogMode::Helper
                && let Err(e) = spawn_watchdog(&shared.config.watchdog, &shared.config.records)
            {
                lease.remove();
                return failed(format!("{e:#}"));
            }
            let ran = run_program(&cmd.hold, None, None, timeout);
            let _ = lease.set_token(&ran.first_line);
            let result = if !ran.ok() {
                failed(ran.describe("hold", timeout))
            } else if cmd.check.is_empty() {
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
            shared.held.lock().unwrap().insert(name.to_owned(), lease);
            result
        }
        "release" => {
            let lease = shared.held.lock().unwrap().remove(name);
            let Some(lease) = lease else {
                // Released already: by this desktop's watchdog or its
                // start-up sweep after a restart.
                return ("released".into(), Some("watchdog".into()));
            };
            if !lease.present() {
                lease.remove();
                return ("released".into(), Some("watchdog".into()));
            }
            match undo(&lease.record) {
                Ok(()) => {
                    lease.remove();
                    ("released".into(), None)
                }
                Err(why) => {
                    shared.held.lock().unwrap().insert(name.to_owned(), lease);
                    failed(why)
                }
            }
        }
        _ => failed("unknown request".into()),
    }
}

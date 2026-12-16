//! C8: holds. Something the user names (the heating, a fan, a pump), put
//! into a quiet state before a capture and put back afterwards by a route the
//! user supplies. Strehl ships no driver for any appliance and knows nothing
//! about what a hold is: a `command` (two programs, run without a shell), an
//! `outlet` (a plug of the kind the host already drives) or `ask` (by hand).
//!
//! Security: a `command` is read only from a settings file on the machine
//! that runs it. Nothing here writes that file, and nothing received over the
//! network can add, change or name a program: the network can enable,
//! disable, reorder, test and release holds by name. The journal and the
//! state never carry a program's arguments or the token `hold` printed.
//!
//! Release always happens: at the capture's end (complete, stopped, failed),
//! at the hold's cap, by hand, and when the process that applied it dies (a
//! record on disk, locked while its owner lives, released by a watchdog
//! outside the process and by the sweep every start makes).
use crate::{
    journal::{Journal, now_ms},
    lan::Lan,
};
use anyhow::{Context, Result, bail, ensure};
use reqwest::blocking::Client;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::HashMap,
    ffi::OsString,
    fs::{File, OpenOptions},
    io::{Read, Write},
    net::{IpAddr, Ipv4Addr, ToSocketAddrs},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::{Arc, Condvar, Mutex, mpsc},
    thread,
    time::{Duration, Instant, SystemTime},
};

#[path = "hold-desktop.rs"]
pub mod desktop;
#[path = "hold-sys.rs"]
pub mod sys;

/// The environment variable `release` (and `check`) receive the token in.
pub const TOKEN_ENV: &str = "STREHL_HOLD_TOKEN";
/// The longest first line of `hold`'s output kept as its token.
pub const TOKEN_BYTES: usize = 256;
/// A program's timeout when the settings give none.
pub const DEFAULT_TIMEOUT_S: u32 = 20;
/// A hold's cap when the settings give none.
pub const DEFAULT_MAX_MINUTES: u32 = 90;
/// The argument the executables take to run as a hold watchdog.
pub const WATCHDOG_ARG: &str = "--hold-watchdog";

// ---------------------------------------------------------------------------
// Settings
// ---------------------------------------------------------------------------

/// An `outlet` hold's plug: bound by its device id, as the rig's own
/// outlets are (`power::Plug`), with an optional fixed address.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plug {
    pub id: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ip: Option<Ipv4Addr>,
}

/// `route`: how a hold is applied (step 2).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RouteKind {
    Command,
    Outlet,
    Ask,
}
impl RouteKind {
    pub fn name(self) -> &'static str {
        match self {
            Self::Command => "command",
            Self::Outlet => "outlet",
            Self::Ask => "ask",
        }
    }
}
/// Where a `command` runs: on the capture host or on the desktop.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Side {
    #[default]
    Host,
    Desktop,
}
/// `on_fail`: `stop`, the capture does not start; `continue`, it starts and
/// the stack is marked.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum OnFail {
    #[default]
    Stop,
    Continue,
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum WhenWord {
    #[default]
    Always,
}
/// `when`: `"always"`, or `{"shutter_at_least_s": 1.0}`: only for plans
/// whose shutter is at least that long.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
#[serde(untagged)]
pub enum When {
    Word(WhenWord),
    Shutter { shutter_at_least_s: f64 },
}
impl Default for When {
    fn default() -> Self {
        Self::Word(WhenWord::Always)
    }
}
impl When {
    /// Whether a plan at `shutter_s` takes the hold. An unknown shutter
    /// takes it: holding when unsure is the conservative reading.
    pub fn applies(&self, shutter_s: Option<f64>) -> bool {
        match *self {
            Self::Word(WhenWord::Always) => true,
            Self::Shutter { shutter_at_least_s } => {
                shutter_s.is_none_or(|s| s + 1e-9 >= shutter_at_least_s)
            }
        }
    }
}
/// The longest of a run's shutters (the camera's property values) in
/// seconds, for [`When::applies`]: a run takes a hold when any shutter it
/// uses reaches the threshold (review of c8a). `None` (every hold applies)
/// when any is unknown.
pub fn longest_shutter(shutters: impl IntoIterator<Item = Option<u64>>) -> Option<f64> {
    let mut longest = 0.0f64;
    for shutter in shutters {
        longest = longest.max(shutter.and_then(crate::timing::shutter_seconds)?);
    }
    Some(longest)
}
/// How the network sees a [`When`].
fn when_json(when: &When) -> Value {
    match when {
        When::Word(_) => json!("always"),
        When::Shutter { shutter_at_least_s } => json!({"shutter_at_least_s": shutter_at_least_s}),
    }
}

/// One hold (step 1). Read from the settings file of the machine that runs
/// its route; never written by Strehl.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HoldEntry {
    /// The user's own words ("Heating"); shown and journalled.
    pub name: String,
    pub route: RouteKind,
    /// `command` only: where it runs. A `desktop` command's programs are in
    /// that desktop's own file, not here.
    #[serde(default)]
    pub on: Side,
    /// `command` on this machine: the program and its arguments.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub hold: Vec<String>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub release: Vec<String>,
    /// Optional: exit 0 held, 1 released, anything else unknown.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub check: Vec<String>,
    #[serde(default = "default_timeout")]
    pub timeout_s: u32,
    /// `outlet` only: the plug, bound by its device id as the rig's are.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub outlet: Option<Plug>,
    /// `ask` only: the user's own line ("Heating off?").
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub line: Option<String>,
    /// Wait between the hold and the first exposure.
    #[serde(default)]
    pub settle_s: u32,
    /// The longest the hold may last; then it is released whatever the
    /// capture is doing.
    #[serde(default = "default_cap")]
    pub max_minutes: u32,
    #[serde(default)]
    pub when: When,
    #[serde(default)]
    pub on_fail: OnFail,
    #[serde(default = "yes")]
    pub enabled: bool,
}
fn default_timeout() -> u32 {
    DEFAULT_TIMEOUT_S
}
fn default_cap() -> u32 {
    DEFAULT_MAX_MINUTES
}
fn yes() -> bool {
    true
}
/// How a hold that dies with its owner is released (step 5).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum WatchdogMode {
    /// A detached helper process, started before the hold (Windows, macOS,
    /// and a Linux desktop).
    Helper,
    /// Something outside Strehl runs `--hold-watchdog <dir> --once`
    /// periodically: the systemd timer on a Linux host.
    Timer,
}
impl WatchdogMode {
    /// A systemd timer on a Linux host; a detached helper elsewhere.
    pub fn platform_default() -> Self {
        if cfg!(target_os = "linux") {
            Self::Timer
        } else {
            Self::Helper
        }
    }
}
/// Where a host whose watchdog is the systemd timer keeps its `command`
/// hold programs and the files they read (lane linux): a folder both the
/// host's service and the watchdog's service can read. The deploy creates
/// it owned by root, mode 0755. What the programs write goes in the host's
/// state folder, the only place those services may write.
pub const HOLD_PROGRAMS_DIR: &str = "/usr/local/lib/strehl-capture/holds";
/// Folders the host's and the watchdog's systemd services do not show their
/// programs: `ProtectHome=yes` hides the first three, and each service has a
/// private `/tmp` and `/var/tmp`.
const TIMER_UNREACHABLE: [&str; 5] = ["/home", "/root", "/run/user", "/tmp", "/var/tmp"];
/// The watchdog's heartbeat in the records folder, written by every
/// `--hold-watchdog <dir> --once` pass (lane linux): its boot-clock time.
const HEARTBEAT: &str = "watchdog.heartbeat";
/// A heartbeat older than this says the timer's passes have stopped: three
/// missed passes of its 20 s period, and a margin.
const HEARTBEAT_FRESH_MS: u64 = 65_000;
/// The words of the standing notice when the host's watchdog is the timer
/// and no pass of it has been seen (lane linux; the same notice as
/// [`WATCHDOG_IN_JOB`], for the timer).
pub const WATCHDOG_TIMER_ABSENT: &str = "The hold watchdog has not run recently on this machine (its timer, strehl-hold-watchdog.timer, is missing or stopped): if this program stops unexpectedly while a hold is applied, the hold is not released until this program starts again. Release holds by hand after a crash.";

/// A path with `.` and `..` worked out from the text alone.
fn lexical(path: &str) -> PathBuf {
    let mut out = PathBuf::from("/");
    for c in Path::new(path).components() {
        match c {
            std::path::Component::Normal(n) => out.push(n),
            std::path::Component::ParentDir => {
                out.pop();
            }
            _ => {}
        }
    }
    out
}
/// The folder the timer watchdog's service cannot see under which an
/// argument of `argv` (or the value of a `name=/path` argument) names a
/// path, read as written and, where it exists, with its links resolved.
/// Only the folder is returned: an argument may carry a secret.
fn timer_unreachable(argv: &[String]) -> Option<&'static str> {
    argv.iter()
        .flat_map(|a| [Some(a.as_str()), a.split_once('=').map(|(_, v)| v)])
        .flatten()
        .filter(|p| p.starts_with('/'))
        .find_map(|p| {
            // Links are resolved only where the path is one of this
            // machine's (a Unix host).
            let real = if cfg!(unix) {
                std::fs::canonicalize(p).ok()
            } else {
                None
            };
            let forms = [Some(lexical(p)), real];
            TIMER_UNREACHABLE
                .into_iter()
                .find(|d| forms.iter().flatten().any(|f| f.starts_with(d)))
        })
}
/// Whether `program` may be run by a `command` hold of a Linux host
/// ([`HoldFile::check_programs`]): inside `dir` as written and as resolved,
/// a file, and neither it nor a folder from it up to `dir` writable by this
/// process's user (by its mode bits, owner and group; a read-only mount is
/// not looked at, so the check can only refuse more).
#[cfg(target_os = "linux")]
fn program_allowed(program: &str, dir: &Path) -> bool {
    use std::os::unix::fs::MetadataExt;
    let Some(dir_text) = dir.to_str() else {
        return false;
    };
    if !program.starts_with('/') || !lexical(program).starts_with(lexical(dir_text)) {
        return false;
    }
    let (Ok(real), Ok(real_dir)) = (std::fs::canonicalize(program), std::fs::canonicalize(dir))
    else {
        return false;
    };
    if real == real_dir || !real.starts_with(&real_dir) || !real.is_file() {
        return false;
    }
    let (uid, groups) = sys::user_and_groups();
    let writable = |p: &Path| {
        std::fs::metadata(p).map_or(true, |m| {
            let mode = m.mode();
            (m.uid() == uid && mode & 0o200 != 0)
                || (groups.contains(&m.gid()) && mode & 0o020 != 0)
                || mode & 0o002 != 0
        })
    };
    real.ancestors()
        .take_while(|p| p.starts_with(&real_dir))
        .all(|p| !writable(p))
}
#[cfg(not(target_os = "linux"))]
fn program_allowed(_program: &str, _dir: &Path) -> bool {
    true
}
/// Whether a watchdog pass left its heartbeat in `records` recently, on
/// this boot.
pub fn heartbeat_fresh(records: &Path) -> bool {
    let Ok(text) = std::fs::read_to_string(records.join(HEARTBEAT)) else {
        return false;
    };
    let now = sys::boot_ms();
    serde_json::from_str::<Value>(&text)
        .ok()
        .and_then(|v| v["boot_ms"].as_u64())
        .is_some_and(|at| at <= now && now - at <= HEARTBEAT_FRESH_MS)
}
fn write_heartbeat(records: &Path) -> Result<()> {
    let tmp = records.join(format!("{HEARTBEAT}.tmp"));
    {
        let mut f = private_file(&tmp)?;
        serde_json::to_writer(
            &mut f,
            &json!({"boot_ms": sys::boot_ms(), "unix_ms": unix_ms()}),
        )?;
        f.write_all(b"\n")?;
    }
    std::fs::rename(&tmp, records.join(HEARTBEAT)).context("Keep the watchdog's heartbeat")?;
    Ok(())
}

/// The host's settings file (`holds.json`).
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HoldFile {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub watchdog: Option<WatchdogMode>,
    #[serde(default)]
    pub holds: Vec<HoldEntry>,
}

fn check_argv(name: &str, what: &str, argv: &[String]) -> Result<()> {
    ensure!(
        !argv.is_empty() && !argv[0].trim().is_empty(),
        "{name}: `{what}` needs a program"
    );
    ensure!(
        argv.len() <= 64 && argv.iter().all(|a| a.len() <= 4096 && !a.contains('\0')),
        "{name}: `{what}` has too many or too long arguments"
    );
    Ok(())
}
pub(crate) fn check_name(name: &str) -> Result<()> {
    ensure!(
        (1..=48).contains(&name.chars().count())
            && name.trim() == name
            && name.chars().all(|c| !c.is_control()),
        "A hold's name is 1 to 48 printable characters: {name:?}"
    );
    Ok(())
}
/// A Shelly Plug US Gen4 device id, as the rig's own outlets are bound.
pub(crate) fn check_plug_id(id: &str) -> bool {
    id.strip_prefix("shellyplugusg4-").is_some_and(|id| {
        id.len() == 12
            && id
                .bytes()
                .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
    })
}
impl HoldEntry {
    /// The entry as its route allows. `local`: this machine runs its
    /// `command` (the host for `on: host`).
    pub fn validate(&self) -> Result<()> {
        check_name(&self.name)?;
        let n = &self.name;
        ensure!(
            (1..=600).contains(&self.timeout_s),
            "{n}: timeout_s is 1 to 600"
        );
        ensure!(self.settle_s <= 3600, "{n}: settle_s is at most 3600");
        ensure!(
            (1..=1440).contains(&self.max_minutes),
            "{n}: max_minutes is 1 to 1440"
        );
        if let When::Shutter { shutter_at_least_s } = self.when {
            ensure!(
                shutter_at_least_s.is_finite() && shutter_at_least_s > 0.0,
                "{n}: when.shutter_at_least_s must be a positive number of seconds"
            );
        }
        let programs = !(self.hold.is_empty() && self.release.is_empty() && self.check.is_empty());
        match self.route {
            RouteKind::Command => {
                ensure!(
                    self.outlet.is_none() && self.line.is_none(),
                    "{n}: a command hold takes no outlet or line"
                );
                match self.on {
                    Side::Host => {
                        check_argv(n, "hold", &self.hold)?;
                        check_argv(n, "release", &self.release)?;
                        if !self.check.is_empty() {
                            check_argv(n, "check", &self.check)?;
                        }
                    }
                    Side::Desktop => ensure!(
                        !programs,
                        "{n}: a desktop command's programs are defined in that desktop's own holds file, not on the host"
                    ),
                }
            }
            RouteKind::Outlet => {
                ensure!(
                    !programs && self.line.is_none() && self.on == Side::Host,
                    "{n}: an outlet hold takes only `outlet`"
                );
                let plug = self
                    .outlet
                    .as_ref()
                    .with_context(|| format!("{n}: an outlet hold needs `outlet` (id, ip)"))?;
                ensure!(
                    check_plug_id(&plug.id),
                    "{n}: expected a Shelly Plug US Gen4 device id"
                );
            }
            RouteKind::Ask => {
                ensure!(
                    !programs && self.outlet.is_none() && self.on == Side::Host,
                    "{n}: an ask hold takes only `line`"
                );
                let line = self
                    .line
                    .as_deref()
                    .with_context(|| format!("{n}: an ask hold needs its `line`"))?;
                ensure!(
                    (1..=120).contains(&line.chars().count())
                        && line.chars().all(|c| !c.is_control()),
                    "{n}: the line is 1 to 120 printable characters"
                );
            }
        }
        Ok(())
    }
    /// What the network may see of this entry: never a program or argument.
    pub fn public(&self, enabled: bool) -> Value {
        let mut v = json!({
            "name": self.name,
            "route": self.route.name(),
            "settle_s": self.settle_s,
            "max_minutes": self.max_minutes,
            "when": when_json(&self.when),
            "on_fail": self.on_fail,
            "enabled": enabled,
        });
        match self.route {
            RouteKind::Command => {
                v["on"] = json!(self.on);
                v["has_check"] = json!(self.on == Side::Host && !self.check.is_empty());
            }
            RouteKind::Ask => v["line"] = json!(self.line),
            RouteKind::Outlet => {}
        }
        v
    }
}
impl HoldFile {
    pub fn validate(&self) -> Result<()> {
        ensure!(self.holds.len() <= 16, "At most 16 holds");
        for (i, h) in self.holds.iter().enumerate() {
            h.validate()?;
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
        let file: Self = serde_json::from_slice(&bytes).map_err(|e| parse_error(path, &e))?;
        file.validate()
            .with_context(|| format!("Holds in {}", path.display()))?;
        Ok(file)
    }
    /// On a Linux host, a `command` hold runs a program only from `programs`
    /// ([`HOLD_PROGRAMS_DIR`]), and only one that this program's own user
    /// cannot change (the root's ruling on the review of lane linux: what
    /// can make the host write a file must not thereby gain a way to run a
    /// program). Each of `hold`, `release` and `check` must name, as its
    /// program, a file whose path as written and whose real path (links
    /// resolved) are both inside `programs`, with neither that file nor any
    /// folder from it up to `programs` writable by this user. Elsewhere (a
    /// Windows desktop runs as the user who owns its settings): no check.
    pub fn check_programs(&self, programs: &Path) -> Result<()> {
        if !cfg!(target_os = "linux") {
            return Ok(());
        }
        for h in &self.holds {
            if h.route != RouteKind::Command || h.on != Side::Host {
                continue;
            }
            for (what, argv) in [
                ("hold", &h.hold),
                ("release", &h.release),
                ("check", &h.check),
            ] {
                if let Some(program) = argv.first()
                    && !program_allowed(program, programs)
                {
                    anyhow::bail!(
                        "{}: `{what}` runs a program from outside {dir}, or one this program's own user could change. On this machine a hold's program must be a file in {dir} that this user cannot write, in a folder it cannot write (the deploy makes {dir} root:root, mode 0755); keep what the program writes in the host's state folder.",
                        h.name,
                        dir = programs.display()
                    );
                }
            }
        }
        Ok(())
    }
    /// With the timer as its watchdog, a host refuses a `command` hold whose
    /// programs or files the watchdog's service cannot reach (lane linux):
    /// it could apply the hold and never release it after a crash.
    pub fn check_timer_reach(&self) -> Result<()> {
        if self.watchdog.unwrap_or_else(WatchdogMode::platform_default) != WatchdogMode::Timer {
            return Ok(());
        }
        for h in &self.holds {
            if h.route != RouteKind::Command || h.on != Side::Host {
                continue;
            }
            for (what, argv) in [
                ("hold", &h.hold),
                ("release", &h.release),
                ("check", &h.check),
            ] {
                if let Some(folder) = timer_unreachable(argv) {
                    anyhow::bail!(
                        "{}: `{what}` uses a file under {folder}, which the hold watchdog cannot reach (its service does not see /home, /root, /run/user or this host's /tmp). Put hold programs and the files they read in {HOLD_PROGRAMS_DIR}, and keep what they write in the host's state folder.",
                        h.name
                    );
                }
            }
        }
        Ok(())
    }
}

/// A hold made in the UI (lane c8b; the root's ruling on the review of
/// c8a): `ask` or `outlet` only. It has no field that could carry a
/// program, so nothing received over the network can make one run: a
/// `command` stays defined only in the settings file of the machine that
/// runs it. Kept in `holds-ui.json` beside `holds-state.json`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct UiHold {
    pub name: String,
    pub route: RouteKind,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub outlet: Option<Plug>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub line: Option<String>,
    #[serde(default)]
    pub settle_s: u32,
    #[serde(default = "default_cap")]
    pub max_minutes: u32,
    #[serde(default)]
    pub when: When,
    #[serde(default)]
    pub on_fail: OnFail,
    #[serde(default = "yes")]
    pub enabled: bool,
}
impl UiHold {
    /// The hold as every other is.
    pub fn entry(&self) -> HoldEntry {
        HoldEntry {
            name: self.name.clone(),
            route: self.route,
            on: Side::Host,
            hold: Vec::new(),
            release: Vec::new(),
            check: Vec::new(),
            timeout_s: DEFAULT_TIMEOUT_S,
            outlet: self.outlet.clone(),
            line: self.line.clone(),
            settle_s: self.settle_s,
            max_minutes: self.max_minutes,
            when: self.when,
            on_fail: self.on_fail,
            enabled: self.enabled,
        }
    }
    /// As [`HoldEntry::validate`], and never a `command`.
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.route != RouteKind::Command,
            "{}: a command hold is defined only in the settings file of the machine that runs it",
            self.name
        );
        self.entry().validate()
    }
}
/// `holds-ui.json`: the holds made in the UI.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct UiFile {
    holds: Vec<UiHold>,
}
impl UiFile {
    fn load(path: &Path) -> (Self, Option<String>) {
        let bytes = match std::fs::read(path) {
            Ok(b) => b,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return (Self::default(), None),
            Err(e) => {
                return (
                    Self::default(),
                    Some(format!("Read {}: {e}", path.display())),
                );
            }
        };
        let parsed: Result<Self> = if bytes.len() > 256 * 1024 {
            Err(anyhow::anyhow!("{} is too large", path.display()))
        } else {
            serde_json::from_slice::<Self>(&bytes)
                .map_err(|e| parse_error(path, &e))
                .and_then(|f| {
                    for h in &f.holds {
                        h.validate()?;
                    }
                    Ok(f)
                })
        };
        match parsed {
            Ok(f) => (f, None),
            Err(e) => (Self::default(), Some(format!("{e:#}"))),
        }
    }
}

/// A holds file's parse error without the text it quotes. serde names the
/// offending value (`invalid type: string "..."`), which may be a program's
/// argument carrying a key, and this error reaches the journal and the
/// network (review of c8a). Unknown and missing fields name only a key.
pub(crate) fn parse_error(path: &Path, e: &serde_json::Error) -> anyhow::Error {
    use serde_json::error::Category;
    let message = e.to_string();
    let what = if message.starts_with("unknown field") || message.starts_with("missing field") {
        message
    } else {
        let what = match e.classify() {
            Category::Data => "a field has the wrong type or value",
            Category::Syntax => "it is not valid JSON",
            Category::Eof => "it ends too early",
            Category::Io => "it could not be read",
        };
        format!("{what} at line {} column {}", e.line(), e.column())
    };
    anyhow::anyhow!("Read the holds in {}: {what}", path.display())
}

/// The settings the network may change (step 4): order and enabled ticks,
/// kept apart from the commands file, which this process never writes.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct Overrides {
    order: Vec<String>,
    enabled: std::collections::BTreeMap<String, bool>,
}

// ---------------------------------------------------------------------------
// Programs
// ---------------------------------------------------------------------------

/// What running one program came to. Its stderr is never read: it may carry
/// what the journal must not.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Ran {
    pub code: Option<i32>,
    pub timed_out: bool,
    /// The program could not be started (the I/O error's kind, no path).
    pub not_started: Option<String>,
    /// Its first line of output, at most [`TOKEN_BYTES`] bytes.
    pub first_line: String,
}
impl Ran {
    pub fn ok(&self) -> bool {
        self.code == Some(0)
    }
    /// Words for the journal: no path, no argument, no output.
    pub fn describe(&self, what: &str, timeout: Duration) -> String {
        if let Some(kind) = &self.not_started {
            format!("`{what}` could not be started ({kind})")
        } else if self.timed_out {
            format!("`{what}` did not finish in {} s", timeout.as_secs())
        } else {
            match self.code {
                Some(c) => format!("`{what}` exited with {c}"),
                None => format!("`{what}` ended without an exit code"),
            }
        }
    }
}
fn first_line(bytes: &[u8]) -> String {
    let end = bytes
        .iter()
        .position(|&b| b == b'\n')
        .unwrap_or(bytes.len());
    let text = String::from_utf8_lossy(&bytes[..end]);
    let text = text.trim_end_matches('\r');
    let mut cut = text.len().min(TOKEN_BYTES);
    while !text.is_char_boundary(cut) {
        cut -= 1;
    }
    text[..cut].to_owned()
}
/// Runs `argv` directly (no shell) with `extra` as its last argument and the
/// token in [`TOKEN_ENV`]; kills it at `timeout`. The program is contained
/// ([`sys::spawn_contained`]): if this process dies while it runs, it dies
/// too, and at its timeout what it started is killed with it (Windows).
pub fn run_program(
    argv: &[String],
    extra: Option<&str>,
    token: Option<&str>,
    timeout: Duration,
) -> Ran {
    run_program_noting(argv, extra, token, timeout, &mut |_, _| {})
}
/// [`run_program`], telling `started` the program's process id and whether
/// it is contained as soon as it runs (lane c8b).
pub fn run_program_noting(
    argv: &[String],
    extra: Option<&str>,
    token: Option<&str>,
    timeout: Duration,
    started: &mut dyn FnMut(u32, bool),
) -> Ran {
    let not_started = |kind: String| Ran {
        code: None,
        timed_out: false,
        not_started: Some(kind),
        first_line: String::new(),
    };
    let Some(program) = argv.first() else {
        return not_started("no program".into());
    };
    let mut command = Command::new(program);
    command.args(&argv[1..]);
    if let Some(extra) = extra {
        command.arg(extra);
    }
    match token {
        Some(t) => command.env(TOKEN_ENV, t),
        None => command.env_remove(TOKEN_ENV),
    };
    command
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    let mut proc = match sys::spawn_contained(&mut command) {
        Ok(c) => c,
        Err(e) => return not_started(format!("{:?}", e.kind())),
    };
    started(proc.child.id(), proc.contained());
    let (tx, rx) = mpsc::channel();
    if let Some(mut out) = proc.child.stdout.take() {
        thread::spawn(move || {
            let mut line = Vec::new();
            let mut buf = [0u8; 512];
            let mut sent = false;
            loop {
                match out.read(&mut buf) {
                    Ok(0) | Err(_) => break,
                    Ok(n) => {
                        if !sent {
                            line.extend_from_slice(&buf[..n]);
                            if line.contains(&b'\n') || line.len() >= 4096 {
                                let _ = tx.send(std::mem::take(&mut line));
                                sent = true;
                            }
                        }
                    }
                }
            }
            if !sent {
                let _ = tx.send(line);
            }
        });
    }
    let end = Instant::now() + timeout;
    let (code, timed_out) = loop {
        match proc.child.try_wait() {
            Ok(Some(status)) => {
                proc.finished();
                break (status.code(), false);
            }
            Ok(None) if Instant::now() >= end => {
                proc.kill();
                break (None, true);
            }
            Ok(None) => thread::sleep(Duration::from_millis(20)),
            Err(_) => {
                proc.kill();
                break (None, false);
            }
        }
    };
    // The reader sends at the first line's end or at end of output. Under
    // load it can lag the exit; a short wait here lost the token once
    // (rework of c8a: `release` got an empty token on a loaded machine).
    let bytes = rx.recv_timeout(Duration::from_secs(5)).unwrap_or_default();
    Ran {
        code,
        timed_out,
        not_started: None,
        first_line: first_line(&bytes),
    }
}

/// `check`'s reading: exit 0 held, 1 released, anything else unknown.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Reading {
    Held,
    Released,
    Unknown,
}
fn reading(ran: &Ran) -> Reading {
    match ran.code {
        Some(0) => Reading::Held,
        Some(1) => Reading::Released,
        _ => Reading::Unknown,
    }
}

// ---------------------------------------------------------------------------
// Outlets
// ---------------------------------------------------------------------------

/// A plug of the kind the capture host already drives (a Shelly Plug US
/// Gen4 bound by its device id), switched on its own for an `outlet` hold.
pub struct PlugSwitch {
    lan: Lan,
    client: Client,
}
impl PlugSwitch {
    pub fn new(lan: Lan) -> Result<Self> {
        Ok(Self {
            lan,
            client: crate::power::plug_client()?,
        })
    }
    #[cfg(test)]
    pub(crate) fn with_client(lan: Lan, client: Client) -> Self {
        Self { lan, client }
    }
    fn rpc(&self, ip: Ipv4Addr, method: &str, params: Value) -> Result<Value> {
        let response = self
            .client
            .post(format!("http://{ip}/rpc/{method}"))
            .json(&params)
            .send()?
            .error_for_status()?;
        let mut body = Vec::new();
        response.take(8193).read_to_end(&mut body)?;
        ensure!(body.len() <= 8192, "Unexpected outlet reply size");
        let reply: Value = serde_json::from_slice(&body)?;
        ensure!(
            reply.is_object() && reply.get("error").is_none() && reply.get("code").is_none(),
            "Outlet refused {method}"
        );
        Ok(reply)
    }
    fn verify(&self, plug: &Plug, ip: Ipv4Addr) -> Result<()> {
        ensure!(
            ip.is_private() && self.lan.permits(IpAddr::V4(ip)),
            "Outlet is outside the capture LAN"
        );
        let info = self.rpc(ip, "Shelly.GetDeviceInfo", json!({}))?;
        ensure!(
            info["id"] == plug.id && info["model"] == "S4PL-00116US" && info["gen"] == 4,
            "Outlet identity mismatch"
        );
        Ok(())
    }
    fn address(&self, plug: &Plug) -> Result<Ipv4Addr> {
        ensure!(check_plug_id(&plug.id), "Expected a Shelly Plug US Gen4 id");
        if let Some(ip) = plug.ip
            && self.verify(plug, ip).is_ok()
        {
            return Ok(ip);
        }
        if let Ok(addrs) = (format!("{}.local", plug.id).as_str(), 80).to_socket_addrs() {
            for a in addrs {
                if let IpAddr::V4(ip) = a.ip()
                    && Some(ip) != plug.ip
                    && self.verify(plug, ip).is_ok()
                {
                    return Ok(ip);
                }
            }
        }
        bail!("Could not verify the hold's outlet on the LAN")
    }
    fn state(&self, ip: Ipv4Addr) -> Result<bool> {
        let v = self.rpc(ip, "Switch.GetStatus", json!({"id":0}))?;
        v["output"].as_bool().context("Missing relay readback")
    }
    /// Whether the plug is on now.
    pub fn read(&self, plug: &Plug) -> Result<bool> {
        let ip = self.address(plug)?;
        self.state(ip)
    }
    /// Switches the plug and reads it back; a lost write reply is read back,
    /// never replayed.
    pub fn set(&self, plug: &Plug, on: bool) -> Result<()> {
        let ip = self.address(plug)?;
        if self.state(ip)? == on {
            return Ok(());
        }
        let sent = self.rpc(ip, "Switch.Set", json!({"id":0,"on":on}));
        if self.state(ip)? != on {
            sent?;
            bail!("The hold's outlet did not confirm the requested state");
        }
        Ok(())
    }
}

// ---------------------------------------------------------------------------
// Records on disk and the watchdog
// ---------------------------------------------------------------------------

/// How a record is released by whoever finds it.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Undo {
    Command {
        release: Vec<String>,
        #[serde(default)]
        check: Vec<String>,
        timeout_s: u32,
    },
    Outlet {
        plug: Plug,
        lan: String,
        /// The plug's state when it was read, before the hold.
        restore_on: bool,
    },
    /// Camera-safe: the plugs the host manages (the camera's, then the
    /// light's), switched off by whoever finds the record of a host that
    /// died. Written while managed power is on ([`Holds::guard_power`]).
    PowerOff {
        plugs: Vec<Plug>,
        lan: String,
        /// The host itself has powered or connected the camera and not yet
        /// powered it off (the root's ruling, second review): only then does
        /// a start undo the record. The watchdog undoes it either way.
        #[serde(default)]
        engaged: bool,
    },
}
/// The name of the managed-power record ([`Undo::PowerOff`]).
pub const POWER_RECORD: &str = "Managed power";
/// A hold's record (step 5): written before `hold` runs, removed after a
/// successful release. Private to the machine that runs the hold.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Record {
    pub schema: String,
    pub id: String,
    pub name: String,
    pub undo: Undo,
    /// What `hold` printed: handed to `release`. Never leaves this machine.
    pub token: String,
    pub created_unix_ms: u64,
    /// The deadline on the wall clock, for a person reading the file. Not
    /// used: a clock change would move it (review of c8a).
    pub deadline_unix_ms: u64,
    pub owner_pid: u32,
    /// When it was written, on [`sys::boot_ms`]'s clock.
    #[serde(default)]
    pub created_boot_ms: u64,
    /// After this ([`sys::boot_ms`]'s clock) a watchdog releases the hold
    /// whether or not its owner lives: the cap and the release's retries,
    /// with a margin. Consulted only while the owner lives, so always on
    /// the same boot. 0: none.
    #[serde(default)]
    pub deadline_boot_ms: u64,
    /// While `hold` runs: until when it may still be running. A watchdog
    /// that finds the owner gone waits until then before it releases, so a
    /// `hold` that outlived its owner cannot apply the hold after the
    /// release (review of c8a, R1; where the program is contained it died
    /// with its owner and the wait only delays the release). After a restart
    /// the boot clock starts again below `created_boot_ms`, and there is no
    /// wait.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub applying_until_boot_ms: Option<u64>,
    /// While `hold` runs: the program as it was started (lane c8b). A
    /// watchdog that finds the owner gone and this program gone with it
    /// ([`sys::program_gone`]) releases at once instead of waiting out
    /// [`Record::applying_until_boot_ms`]. Written only while `hold` runs,
    /// so a watchdog of an older build meets it only then (it skips the
    /// record, as it would have waited).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub program: Option<RecordProgram>,
}
/// A `hold` program in its record: its process id and whether it is
/// contained ([`sys::Contained::contained`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RecordProgram {
    pub pid: u32,
    pub contained: bool,
}
const RECORD_SCHEMA: &str = "strehl-hold-record-v1";
/// How long past a `hold`'s timeout a watchdog still waits for it.
const APPLY_MARGIN: Duration = Duration::from_secs(10);

fn unix_ms() -> u64 {
    now_ms() as u64
}
fn private_file(path: &Path) -> Result<File> {
    let mut o = OpenOptions::new();
    o.create(true).write(true).truncate(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        o.mode(0o600);
    }
    o.open(path)
        .with_context(|| format!("Create {}", path.display()))
}
fn write_record(dir: &Path, record: &Record) -> Result<()> {
    let tmp = dir.join(format!("{}.json.tmp", record.id));
    {
        let mut f = private_file(&tmp)?;
        serde_json::to_writer_pretty(&mut f, record)?;
        f.write_all(b"\n")?;
        f.sync_all()?;
    }
    std::fs::rename(&tmp, dir.join(format!("{}.json", record.id)))
        .context("Keep the hold record")?;
    Ok(())
}
fn read_record(path: &Path) -> Result<Record> {
    let bytes = std::fs::read(path)?;
    ensure!(bytes.len() <= 64 * 1024, "Hold record too large");
    let r: Record = serde_json::from_slice(&bytes)?;
    ensure!(r.schema == RECORD_SCHEMA, "Unknown hold record");
    Ok(r)
}
fn records_dir(dir: &Path) -> Result<()> {
    std::fs::create_dir_all(dir).with_context(|| format!("Create {}", dir.display()))?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(dir, std::fs::Permissions::from_mode(0o700));
    }
    Ok(())
}

/// A hold record and the lock its owner keeps while it lives. Dropping the
/// lease (the owner dies or panics) leaves the record for a watchdog.
pub struct Lease {
    dir: PathBuf,
    pub record: Record,
    lock: Option<File>,
}
impl Lease {
    /// Writes the record, locked, before anything is held.
    pub fn create(dir: &Path, name: &str, undo: Undo, deadline: Duration) -> Result<Self> {
        Self::create_applying(dir, name, undo, deadline, None)
    }
    /// Camera-safe: a record with no deadline, undone only once its owner
    /// is gone (the managed-power record lives as long as managed power is
    /// on).
    pub fn create_standing(dir: &Path, name: &str, undo: Undo) -> Result<Self> {
        Self::create_with(dir, name, undo, None, None)
    }
    /// [`Lease::create`] before a `hold` program that may run for up to
    /// `program_timeout`: a watchdog that finds the owner gone waits that
    /// long (and a margin) before it releases. [`Lease::set_token`] ends
    /// the wait.
    pub fn create_applying(
        dir: &Path,
        name: &str,
        undo: Undo,
        deadline: Duration,
        program_timeout: Option<Duration>,
    ) -> Result<Self> {
        Self::create_with(dir, name, undo, Some(deadline), program_timeout)
    }
    /// The record, written once: `deadline` `None` has none (both deadline
    /// fields 0).
    fn create_with(
        dir: &Path,
        name: &str,
        undo: Undo,
        deadline: Option<Duration>,
        program_timeout: Option<Duration>,
    ) -> Result<Self> {
        records_dir(dir)?;
        static COUNTER: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        let n = COUNTER.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let now = unix_ms();
        let id = format!("hold-{now}-{}-{n}", std::process::id());
        let lock = OpenOptions::new()
            .create(true)
            .truncate(false)
            .write(true)
            .open(dir.join(format!("{id}.lock")))
            .context("Create the hold's lock")?;
        lock.try_lock()
            .map_err(|e| anyhow::anyhow!("Lock the hold record: {e}"))?;
        let boot = sys::boot_ms();
        let record = Record {
            schema: RECORD_SCHEMA.into(),
            id,
            name: name.into(),
            undo,
            token: String::new(),
            created_unix_ms: now,
            deadline_unix_ms: deadline.map_or(0, |d| now + d.as_millis() as u64),
            owner_pid: std::process::id(),
            created_boot_ms: boot,
            deadline_boot_ms: deadline.map_or(0, |d| boot + d.as_millis() as u64),
            applying_until_boot_ms: program_timeout
                .map(|t| boot + (t + APPLY_MARGIN).as_millis() as u64),
            program: None,
        };
        write_record(dir, &record)?;
        Ok(Self {
            dir: dir.to_owned(),
            record,
            lock: Some(lock),
        })
    }
    /// Keeps the token `hold` printed; `hold` has returned.
    pub fn set_token(&mut self, token: &str) -> Result<()> {
        self.record.token = token.to_owned();
        self.record.applying_until_boot_ms = None;
        self.record.program = None;
        write_record(&self.dir, &self.record)
    }
    /// Notes the `hold` program just started (lane c8b): if this owner dies
    /// while it runs, a watchdog that sees it gone too releases at once.
    pub fn set_program(&mut self, pid: u32, contained: bool) -> Result<()> {
        self.record.program = Some(RecordProgram { pid, contained });
        write_record(&self.dir, &self.record)
    }
    /// Runs `hold` for this record: the program is noted while it runs
    /// ([`Lease::set_program`]) and its first line kept as the token.
    pub fn run_hold(&mut self, argv: &[String], timeout: Duration) -> Ran {
        let ran = run_program_noting(argv, None, None, timeout, &mut |pid, contained| {
            let _ = self.set_program(pid, contained);
        });
        let _ = self.set_token(&ran.first_line);
        ran
    }
    /// Whether the record is still on disk (a watchdog removes it after its
    /// own release).
    pub fn present(&self) -> bool {
        self.dir.join(format!("{}.json", self.record.id)).exists()
    }
    /// Removes the record after a successful release, then the lock.
    pub fn remove(mut self) {
        let _ = std::fs::remove_file(self.dir.join(format!("{}.json", self.record.id)));
        drop(self.lock.take());
        let _ = std::fs::remove_file(self.dir.join(format!("{}.lock", self.record.id)));
    }
}

/// Sixteenth reading: [`undo`] for a `command` record, also saying whether
/// its `check` read the appliance released afterwards (`true`), as opposed
/// to having no check or one that could not say (`false`).
pub(crate) fn undo_read(record: &Record) -> std::result::Result<bool, String> {
    match &record.undo {
        Undo::Command {
            release,
            check,
            timeout_s,
        } => {
            let timeout = Duration::from_secs(u64::from(*timeout_s));
            let ran = run_program(release, Some(&record.token), Some(&record.token), timeout);
            if !ran.ok() {
                return Err(ran.describe("release", timeout));
            }
            if check.is_empty() {
                return Ok(false);
            }
            match reading(&run_program(check, None, Some(&record.token), timeout)) {
                Reading::Held => Err("`check` still reads held after `release`".into()),
                Reading::Released => Ok(true),
                Reading::Unknown => Ok(false),
            }
        }
        _ => undo(record).map(|()| false),
    }
}
/// Releases what a record says; `Err` says why it did not.
pub fn undo(record: &Record) -> std::result::Result<(), String> {
    undo_with(record, None)
}
/// [`undo`], an outlet switched through `switch` when given (the host's
/// own; otherwise one made for the record's LAN).
pub fn undo_with(record: &Record, switch: Option<&PlugSwitch>) -> std::result::Result<(), String> {
    match &record.undo {
        Undo::Command {
            release,
            check,
            timeout_s,
        } => {
            let timeout = Duration::from_secs(u64::from(*timeout_s));
            let ran = run_program(release, Some(&record.token), Some(&record.token), timeout);
            if !ran.ok() {
                return Err(ran.describe("release", timeout));
            }
            if !check.is_empty() {
                let c = run_program(check, None, Some(&record.token), timeout);
                if reading(&c) == Reading::Held {
                    return Err("`check` still reads held after `release`".into());
                }
            }
            Ok(())
        }
        Undo::Outlet {
            plug,
            lan,
            restore_on,
        } => {
            if !restore_on {
                return Ok(());
            }
            if let Some(switch) = switch {
                return switch.set(plug, true).map_err(|e| format!("{e:#}"));
            }
            let lan = Lan::parse(lan).map_err(|e| format!("{e:#}"))?;
            let switch = PlugSwitch::new(lan).map_err(|e| format!("{e:#}"))?;
            switch.set(plug, true).map_err(|e| format!("{e:#}"))
        }
        Undo::PowerOff { plugs, lan, .. } => {
            let own;
            let switch = match switch {
                Some(s) => s,
                None => {
                    let lan = Lan::parse(lan).map_err(|e| format!("{e:#}"))?;
                    own = PlugSwitch::new(lan).map_err(|e| format!("{e:#}"))?;
                    &own
                }
            };
            // Every plug is tried, the camera's first, whatever the one
            // before it answered.
            let failed: Vec<String> = plugs
                .iter()
                .filter_map(|p| {
                    switch
                        .set(p, false)
                        .err()
                        .map(|e| format!("{}: {e:#}", p.id))
                })
                .collect();
            if failed.is_empty() {
                Ok(())
            } else {
                Err(failed.join("; "))
            }
        }
    }
}

/// What a sweep did with one record.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Swept {
    pub name: String,
    /// `owner gone` or `deadline`.
    pub why: &'static str,
    pub released: bool,
    pub failure: Option<String>,
}
/// Releases every record in `dir` whose owner is gone (its lock is free)
/// or whose deadline has passed; the watchdog's pass and every start-up's.
pub fn sweep(dir: &Path) -> Vec<Swept> {
    sweep_with(dir, None)
}
/// [`sweep`], plugs switched through `switch` when given (the host's own;
/// otherwise one made for each record's LAN).
pub fn sweep_with(dir: &Path, switch: Option<&PlugSwitch>) -> Vec<Swept> {
    sweep_impl(dir, switch, false)
}
/// What a start-up sweep says of a managed-power record whose host was not
/// answerable for the camera: removed, nothing switched.
const NOT_ENGAGED: &str = "the host had not powered or connected the camera";
/// [`sweep_with`]; `at_start`: a start's sweep, which undoes a managed-power
/// record only when its host was answerable for the camera (it had powered
/// or connected it and not powered it off) and otherwise removes it (the
/// root's ruling, second review). The watchdog's passes undo it either way.
/// Ninth reading of hold-state: held while a hold is put on in this records
/// folder (its record written and `hold` run) and while a sweep undoes a
/// record in it, so an older record never comes off around a newer hold
/// being put on over it. Not a `.lock` file: the sweep removes stale ones.
pub(crate) fn apply_mutex(dir: &Path) -> Option<File> {
    let f = OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(dir.join("apply.mutex"))
        .ok()?;
    f.lock().ok()?;
    Some(f)
}
/// A record of `name` newer than `at` is on disk in `dir` (read now).
fn newer_on_disk(dir: &Path, name: &str, at: u64, this: &Path) -> bool {
    std::fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .any(|e| {
            let q = e.path();
            q != this
                && q.extension().is_some_and(|x| x == "json")
                && read_record(&q).is_ok_and(|r| r.name == name && r.created_unix_ms > at)
        })
}
fn sweep_impl(dir: &Path, switch: Option<&PlugSwitch>, at_start: bool) -> Vec<Swept> {
    let mut done = Vec::new();
    let Ok(entries) = std::fs::read_dir(dir) else {
        return done;
    };
    let mut paths: Vec<PathBuf> = entries.flatten().map(|e| e.path()).collect();
    paths.sort();
    // Eighth reading of hold-state: holds come off in the reverse order they
    // went on, each putting back what it found. Newest first; a record with
    // a newer one of its name still on disk (another hold put on over it,
    // still on, or not yet put back) waits for it (MEASURED: a killed
    // desktop's helper put the heater back under the next desktop's hold,
    // whose release then left it off).
    let created = |p: &Path| read_record(p).map(|r| (r.name, r.created_unix_ms)).ok();
    paths.sort_by_key(|p| std::cmp::Reverse(created(p).map_or(0, |(_, c)| c)));
    for path in &paths {
        if path.extension().is_none_or(|e| e != "json") {
            continue;
        }
        let Some(id) = path.file_stem().and_then(|s| s.to_str()) else {
            continue;
        };
        if let Some((name, at)) = created(path)
            && paths.iter().any(|q| {
                q != path
                    && q.extension().is_some_and(|e| e == "json")
                    && q.exists()
                    && created(q).is_some_and(|(n, c)| n == name && c > at)
            })
        {
            continue;
        }
        let lock_path = dir.join(format!("{id}.lock"));
        let Ok(lock) = OpenOptions::new()
            .create(true)
            .truncate(false)
            .write(true)
            .open(&lock_path)
        else {
            continue;
        };
        let owner_gone = lock.try_lock().is_ok();
        // Read after the lock: an owner that released and removed it has
        // nothing left for us.
        let Ok(record) = read_record(path) else {
            continue;
        };
        let now = sys::boot_ms();
        let why = if owner_gone {
            // Its `hold` may still be running (an owner killed mid-`hold`
            // whose program was not contained): wait until it would have
            // timed out, so it cannot apply the hold after this release.
            // A restart puts the clock below the record's start: no wait.
            // A program seen gone with its owner is not waited for (lane
            // c8b: the wait was the program's whole time limit plus 10 s).
            let applying = record
                .applying_until_boot_ms
                .is_some_and(|until| (record.created_boot_ms..until).contains(&now));
            if applying {
                match record.program {
                    Some(p) if sys::program_gone(p.pid, p.contained) => {
                        "owner gone; its hold program died with it"
                    }
                    _ => continue,
                }
            } else {
                "owner gone"
            }
        } else if record.deadline_boot_ms > 0 && now >= record.deadline_boot_ms {
            "deadline"
        } else {
            continue;
        };
        if at_start && owner_gone && matches!(record.undo, Undo::PowerOff { engaged: false, .. }) {
            let _ = std::fs::remove_file(path);
            drop(lock);
            let _ = std::fs::remove_file(&lock_path);
            done.push(Swept {
                name: record.name,
                why: NOT_ENGAGED,
                released: true,
                failure: None,
            });
            continue;
        }
        // Ninth reading: no newer hold of this name is being put on while
        // this one comes off, and none went on since the listing.
        let apply = apply_mutex(dir);
        if newer_on_disk(dir, &record.name, record.created_unix_ms, path) {
            continue;
        }
        let result = undo_with(&record, switch);
        drop(apply);
        if result.is_ok() {
            let _ = std::fs::remove_file(path);
            if owner_gone {
                drop(lock);
                let _ = std::fs::remove_file(&lock_path);
            }
        }
        done.push(Swept {
            name: record.name,
            why,
            released: result.is_ok(),
            failure: result.err(),
        });
    }
    // Locks left by owners that released (or never wrote a record).
    for path in &paths {
        if path.extension().is_some_and(|e| e == "lock")
            && !path.with_extension("json").exists()
            && let Ok(f) = OpenOptions::new().write(true).open(path)
            && f.try_lock().is_ok()
        {
            drop(f);
            let _ = std::fs::remove_file(path);
        }
    }
    done
}
/// The start-up alert for a record a previous run left that could not be
/// undone.
fn restart_alert(name: &str, failure: Option<&str>) -> String {
    let failure = failure.unwrap_or_default();
    if name == POWER_RECORD {
        format!(
            "Strehl could not switch the camera's power off after a restart ({failure}). \
             Switch the camera off and on by hand."
        )
    } else {
        format!("{name} could not be released after a restart: {failure}")
    }
}
/// Camera-safe: what the start-up sweep did with a managed-power record, in
/// words.
fn power_swept_words(s: &Swept) -> String {
    if s.released {
        "Strehl stopped while it managed the camera's power: at this start it \
         switched the camera and the light off. Connect to switch the camera on."
            .into()
    } else {
        restart_alert(&s.name, s.failure.as_deref())
    }
}
/// The names of the holds whose records are in `dir`.
fn record_names(dir: &Path) -> Vec<String> {
    std::fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.extension().is_some_and(|x| x == "json"))
        .filter_map(|p| read_record(&p).ok().map(|r| r.name))
        .collect()
}
fn has_records(dir: &Path) -> bool {
    std::fs::read_dir(dir).is_ok_and(|entries| {
        entries
            .flatten()
            .any(|e| e.path().extension().is_some_and(|x| x == "json"))
    })
}
/// The watchdog (`--hold-watchdog <dir> [--once]`): one sweep (a systemd
/// timer runs it), or a detached helper that sweeps every few seconds until
/// no record is left. Returns the process's exit code.
pub fn watchdog_main(args: &[OsString]) -> i32 {
    let mut dir = None;
    let mut once = false;
    for a in args {
        if a == "--once" {
            once = true;
        } else if dir.is_none() {
            dir = Some(PathBuf::from(a));
        } else {
            eprintln!("Usage: {WATCHDOG_ARG} <records folder> [--once]");
            return 2;
        }
    }
    let Some(dir) = dir else {
        eprintln!("Usage: {WATCHDOG_ARG} <records folder> [--once]");
        return 2;
    };
    let report = |swept: Vec<Swept>| {
        for s in swept {
            // Names and outcomes only; never a program or a token.
            eprintln!(
                "hold watchdog: {} ({}): {}",
                s.name,
                s.why,
                if s.released {
                    "released".to_owned()
                } else {
                    format!("not released: {}", s.failure.unwrap_or_default())
                }
            );
        }
    };
    if once {
        report(sweep(&dir));
        // Lane linux: the host reads this to know its timer's passes run
        // (and that they sweep its records folder).
        if let Err(e) = records_dir(&dir).and_then(|()| write_heartbeat(&dir)) {
            eprintln!("hold watchdog: {e:#}");
            return 1;
        }
        return 0;
    }
    if records_dir(&dir).is_err() {
        return 1;
    }
    // One helper sweeps at a time. One more started meanwhile stands by
    // while records remain and takes over if the first dies (review of
    // c8a: a helper inside a job died with its starter).
    let Ok(guard) = OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(dir.join("watchdog.lock"))
    else {
        return 1;
    };
    let every = std::env::var("STREHL_HOLD_WATCHDOG_EVERY_MS")
        .ok()
        .and_then(|v| v.parse().ok())
        .map_or(Duration::from_secs(5), Duration::from_millis);
    let end = Instant::now() + Duration::from_secs(48 * 3600);
    while guard.try_lock().is_err() {
        if !has_records(&dir) || Instant::now() >= end {
            return 0;
        }
        thread::sleep(every);
    }
    loop {
        report(sweep(&dir));
        if !has_records(&dir) {
            // Let a helper started now take over, then look once more: a
            // record written before it started is seen by one of us.
            let _ = guard.unlock();
            if !has_records(&dir) || guard.try_lock().is_err() {
                return 0;
            }
        }
        if Instant::now() >= end {
            return 0;
        }
        thread::sleep(every);
    }
}
/// Whether a helper is sweeping `dir` now (it holds `watchdog.lock`).
pub fn watchdog_running(dir: &Path) -> bool {
    let Ok(f) = OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(dir.join("watchdog.lock"))
    else {
        return false;
    };
    match f.try_lock() {
        Ok(()) => {
            let _ = f.unlock();
            false
        }
        Err(_) => true,
    }
}
/// Starts a helper for `dir` when it has records and none is sweeping it:
/// before a hold, and every few seconds while this process holds one, so a
/// helper that was killed is replaced (review of c8a).
pub fn ensure_watchdog(watchdog: &[OsString], dir: &Path) -> Result<()> {
    ensure_watchdog_started(watchdog, dir).map(|_| ())
}
/// Where a watchdog helper was started (lane c8b).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WatchdogStart {
    /// Outside every job of its starter: it outlives the starter.
    Outside,
    /// Inside the starter's job, which may kill it with the starter: release
    /// after a crash is not guaranteed.
    InJob,
}
/// The words of the standing notice when the helper could not be started
/// outside its starter's process group (lane c8b).
pub const WATCHDOG_IN_JOB: &str = "The hold watchdog could not be started outside this program's process group: if this program stops unexpectedly while a hold is applied, the hold is not released until this program starts again. Release holds by hand after a crash.";
/// [`ensure_watchdog`], saying where a helper it had to start was started;
/// `None` when none was needed (no record, or one already sweeps).
pub fn ensure_watchdog_started(watchdog: &[OsString], dir: &Path) -> Result<Option<WatchdogStart>> {
    if !has_records(dir) || watchdog_running(dir) {
        return Ok(None);
    }
    start_watchdog(watchdog, dir).map(Some)
}
/// Starts the detached helper (`watchdog` program and arguments, the
/// records folder appended). It outlives this process. On Windows it is
/// started out of this process's job; where the job forbids that (or the
/// helper still lands in a job) Windows' own process service starts it
/// instead ([`sys::spawn_outside_jobs`]), and only if that fails too is it
/// left in the job, standing by (review of c8a, MEASURED there: a helper in
/// a kill-on-close job died with the host).
pub fn spawn_watchdog(watchdog: &[OsString], dir: &Path) -> Result<()> {
    start_watchdog(watchdog, dir).map(|_| ())
}
/// [`spawn_watchdog`], saying whether the helper is outside every job of
/// this process ([`WatchdogStart`]; lane c8b: that failure was silent).
pub fn start_watchdog(watchdog: &[OsString], dir: &Path) -> Result<WatchdogStart> {
    let program = watchdog.first().context("No watchdog program")?;
    let build = |breakaway: bool| {
        let mut c = Command::new(program);
        c.args(&watchdog[1..])
            .arg(dir)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            // DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, and out of the
            // starter's job where the job allows it.
            c.creation_flags(0x0000_0008 | 0x0000_0200 | if breakaway { 0x0100_0000 } else { 0 });
        }
        #[cfg(unix)]
        {
            use std::os::unix::process::CommandExt;
            let _ = breakaway;
            c.process_group(0);
        }
        c
    };
    let reap = |mut child: std::process::Child| {
        let _ = thread::Builder::new()
            .name("hold-watchdog-reaper".into())
            .spawn(move || {
                let _ = child.wait();
            });
    };
    // `Some(true)`: started and in no job; `Some(false)`: started but in a
    // job (it stands by); `None`: breaking away was refused.
    let started = build(true).spawn().ok().map(|child| {
        let free = !sys::in_job(&child);
        reap(child);
        free
    });
    if started == Some(true) {
        return Ok(WatchdogStart::Outside);
    }
    #[cfg(windows)]
    {
        let mut argv = watchdog.to_vec();
        argv.push(dir.as_os_str().to_owned());
        if !test_hooks::wmi_refused() {
            match sys::spawn_outside_jobs(&argv) {
                Ok(_) => return Ok(WatchdogStart::Outside),
                Err(e) => eprintln!("hold watchdog: could not start it outside this job: {e:#}"),
            }
        }
    }
    // Last resort: in the job. It dies with it if the job kills on close.
    if started.is_none() {
        reap(build(false).spawn().context("Start the hold watchdog")?);
    }
    Ok(WatchdogStart::InJob)
}

/// Lane c8b: the process-level test of the in-job notice cannot make
/// Windows' own process service refuse; this variable stands in for that
/// refusal. Read only on Windows when breaking away was already refused.
/// Debug builds only (review of c8b): a release build has no switch that
/// makes the watchdog fail, and never reads the variable.
mod test_hooks {
    #[cfg(all(windows, debug_assertions))]
    pub fn wmi_refused() -> bool {
        std::env::var_os("STREHL_HOLD_TEST_REFUSE_WMI").is_some_and(|v| v == "1")
    }
    #[cfg(all(windows, not(debug_assertions)))]
    pub fn wmi_refused() -> bool {
        false
    }
}

// ---------------------------------------------------------------------------
// The host's holds
// ---------------------------------------------------------------------------

/// How a hold ended (step 9).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Ended {
    CaptureEnd,
    Cap,
    Watchdog,
    ByHand,
    /// Lane hold-state: an `on: desktop` hold whose desktop was lost (not
    /// calling) when it was to be released. That desktop releases it on its
    /// own (its watchdog, or on losing this host); this host cannot know
    /// when, or whether it did.
    DesktopLost,
    /// Lane session-hold: kept after a completed stack for the next one,
    /// and no Start took it over before its time ([`Holds::end_complete`]).
    BetweenStacks,
}
impl Ended {
    /// The journal's word.
    pub fn word(self) -> &'static str {
        match self {
            Self::CaptureEnd => "capture_end",
            Self::Cap => "cap",
            Self::Watchdog => "watchdog",
            Self::ByHand => "by_hand",
            Self::DesktopLost => "desktop_lost",
            Self::BetweenStacks => "between_stacks",
        }
    }
}
/// Lane session-hold: clears [`Inner::beginning`] whichever way a begin ends.
struct Beginning<'a>(&'a Mutex<Inner>);
impl Drop for Beginning<'_> {
    fn drop(&mut self) {
        // Also after a panic that poisoned the lock: a flag left set would
        // keep every kept hold to its cap.
        let mut inner = self
            .0
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        inner.beginning = false;
    }
}
/// One release to run: taken under the lock, run outside it.
struct Work {
    id: u64,
    entry: HoldEntry,
    lease: Option<Lease>,
    desktop: Option<String>,
}
/// Where the host's holds live and how they are released.
#[derive(Clone, Debug)]
pub struct HoldsConfig {
    /// The commands file; read, never written.
    pub settings: PathBuf,
    /// Order and enabled ticks the network may change.
    pub state: PathBuf,
    /// Hold records.
    pub records: PathBuf,
    /// The capture LAN, for `outlet` holds.
    pub lan: Option<String>,
    /// The program and arguments that run [`watchdog_main`] (the records
    /// folder is appended).
    pub watchdog: Vec<OsString>,
    /// Retries of a failed release, and their spacing (step 5: five over
    /// two minutes).
    pub retries: u32,
    pub retry_every: Duration,
    /// How long a desktop's last call keeps it "connected".
    pub desktop_fresh: Duration,
    /// When the watchdog is the timer, check what it needs (lane linux):
    /// its heartbeat (a standing notice without it) and that the `command`
    /// holds' programs are where its service can reach them. The host's
    /// own configuration does; tests about other things do not.
    pub timer_checks: bool,
    /// The only folder a `command` hold of a Linux host may run a program
    /// from ([`HOLD_PROGRAMS_DIR`]; checked with `timer_checks`).
    pub programs: PathBuf,
}
impl HoldsConfig {
    /// The host's: `settings` beside its configuration, the rest in its state
    /// folder, the helper this executable with [`WATCHDOG_ARG`].
    pub fn host(settings: PathBuf, state_directory: &Path, lan: Option<String>) -> Self {
        Self {
            settings,
            state: state_directory.join("holds-state.json"),
            records: state_directory.join("holds"),
            lan,
            watchdog: std::env::current_exe()
                .map(|exe| vec![exe.into_os_string(), WATCHDOG_ARG.into()])
                .unwrap_or_default(),
            retries: 5,
            retry_every: Duration::from_secs(24),
            desktop_fresh: Duration::from_secs(15),
            timer_checks: true,
            programs: PathBuf::from(HOLD_PROGRAMS_DIR),
        }
    }
}
/// Where the holds made in the UI are kept: beside the network's order and
/// ticks (`holds-ui.json`).
fn ui_path(config: &HoldsConfig) -> PathBuf {
    config.state.with_file_name("holds-ui.json")
}

/// The state of one hold applied for a capture or a test.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Phase {
    Held,
    Releasing,
    Released,
    /// Its release failed; retried, then an alert.
    Failing,
}
struct Active {
    id: u64,
    entry: HoldEntry,
    /// The host's record, for a `command` on the host or an `outlet`.
    lease: Option<Lease>,
    phase: Phase,
    /// Applied, in failure or unknown, as journalled.
    outcome: &'static str,
    failure: Option<String>,
    held_at: u64,
    settled_at: Option<u64>,
    released_at: Option<u64>,
    ended: Option<Ended>,
    release_failure: Option<String>,
    cap_at: Instant,
    cap_unix_ms: u64,
    /// Retries left and when the next is due.
    retries_left: u32,
    next_retry: Option<Instant>,
    /// A test's, not a capture's.
    test: bool,
    /// `on: desktop`: the desktop that ran `hold` (its release goes there).
    desktop: Option<String>,
    /// That desktop stopped calling while the hold was applied: the stack
    /// was marked, as the desktop releases a hold whose host it lost.
    lost: bool,
    /// Ended `desktop_lost`, unconfirmed, and its notice dismissed by the
    /// owner: no longer listed as `unknown`, so a desktop that comes back
    /// lets it go instead of keeping it until its own deadline.
    dismissed: bool,
    /// Released by "Release now" through a desktop whose release program
    /// ran but no `check` read the appliance released afterwards: shown
    /// `release_run`, not `released`.
    release_run: bool,
    /// `Releasing` for a retry of a failed release (not an applied hold).
    retrying: bool,
    /// The capture (or retakes) that applied it: [`Holds::end`] reports
    /// only its own run's holds, not an earlier run's still retrying.
    run: u64,
    /// Lane c8b (steps 6 and 8): applied outside a capture, for a
    /// calibration and its review or to measure the hold; the next capture
    /// takes it over ([`Holds::stand`]).
    standing: bool,
    /// When its settle ends (Unix ms), for a standing hold.
    settle_until: Option<u64>,
    /// Lane session-hold: kept after a completed stack for the next Start
    /// until then (never after its cap); the clock releases it at that time
    /// ([`Holds::end_complete`], [`Holds::take_kept_due`]). Set only by a
    /// completed stack's end; cleared when a Start or a stand takes it.
    kept_until: Option<Instant>,
    kept_until_unix_ms: Option<u64>,
    /// Session-hold round 2 (the root's decision 2): a kept hold a Start has
    /// taken when it was pressed ([`Holds::claim_kept`]). Its time to be kept
    /// no longer releases it: it stays through that Start's warm-ups, bounded
    /// by its cap and Stop, until the Start's holds go on and take it over. A
    /// Start that ends before then gives it back ([`Holds::unclaim`]).
    claimed: bool,
}
/// What applying one hold came to.
struct Applied {
    outcome: &'static str,
    failure: Option<String>,
    lease: Option<Lease>,
    /// `on: desktop`: the desktop asked.
    desktop: Option<String>,
}
impl Applied {
    fn failed(why: impl Into<String>) -> Self {
        Self {
            outcome: "failed",
            failure: Some(why.into()),
            lease: None,
            desktop: None,
        }
    }
}
/// A hold released (or possibly released) mid-capture: every shot recorded
/// after its `hold_marked` event is not held by it.
#[derive(Clone, Debug)]
pub struct Mark {
    pub name: String,
    /// `cap`, `by_hand` or `desktop_lost`.
    pub reason: &'static str,
    pub failure: Option<String>,
    /// Tenth reading: when the hold may have stopped holding (its desktop's
    /// last contact), so the shots since are marked too, not only those
    /// after the host noticed.
    pub since: Option<Instant>,
}
/// A standing alert: a release that failed through its retries, or (lane
/// hold-state) a desktop hold whose desktop was lost, its state unknown.
#[derive(Clone, Debug, Serialize)]
struct Alert {
    name: String,
    message: String,
    /// The state is unknown (not a failed release): cleared by a desktop
    /// that runs the hold reporting it released, or by Dismiss.
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    unknown: bool,
    /// The hold, to ask a desktop that comes back.
    #[serde(skip)]
    entry: Option<HoldEntry>,
    /// The desktop that applied it: only that one (calling again under
    /// the same id) can say it is released (review of hold-state: another
    /// desktop that defines the same hold, or a second instance beside a
    /// hung one, answered "released" for a hold it never held).
    #[serde(skip)]
    desktop: Option<String>,
    /// Fifth reading: a hold applied over an earlier one not confirmed put
    /// back may have left the appliance as that one left it.
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    stacked: bool,
    /// Twelfth reading: a plain notice, cleared by Dismiss; it refuses
    /// nothing and offers no Retry or Release now.
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    info: bool,
}
impl Alert {
    fn failed(name: String, message: String) -> Self {
        Self {
            name,
            message,
            unknown: false,
            entry: None,
            desktop: None,
            stacked: false,
            info: false,
        }
    }
}
/// Fifth reading of hold-state: an `on: desktop` hold whose own desktop has
/// not said it put the appliance back (lost, dismissed, released through
/// another desktop without a check, or held when this host restarted).
/// Each hold's release puts back what that hold found, so holds come off
/// in the reverse order they went on: that desktop releases after any
/// later hold has ended, and is asked until it says so. A later hold
/// applied over it is `stacked`: when that one ends, the owner is told the
/// appliance may not be as it was, unless that desktop then says it put it
/// back in order.
#[derive(Clone, Debug)]
struct Unsettled {
    name: String,
    desktop: String,
    entry: Option<HoldEntry>,
    stacked: bool,
    /// Its "may not be as it was" notice was raised: Dismiss settles it.
    noticed: bool,
    asked: Option<Instant>,
    /// Sixteenth reading: its release ran without a check (after a silent
    /// one) and nothing confirmed it. Any later hold of the name is put on
    /// over it, its own desktop's too, and that desktop is not asked (it may
    /// hold the new hold).
    any: bool,
}
/// Tenth reading: how long a holder has to confirm a standing hold before
/// it is taken as lost (a desktop reads the host's state about twice a
/// second; a check program runs in that time too).
const CONFIRM_WAIT: Duration = Duration::from_secs(3);
/// Where the desktop holds applied and the unsettled ones are kept across
/// a restart of this host (beside the network's order and ticks).
fn unsettled_path(config: &HoldsConfig) -> PathBuf {
    config.state.with_file_name("holds-desktop.json")
}
fn stacked_message(name: &str) -> String {
    format!(
        "{name} was applied while an earlier hold on it had not been confirmed put back. Each release puts back what its hold found, so {name} may now be as that earlier hold left it, not as it was before. Check {name} by hand, then dismiss this. It clears on its own if that desktop reports it put {name} back after this hold."
    )
}
fn unplaced_message(name: &str) -> String {
    format!(
        "{name}: the desktop of an earlier hold put it back at a time this host cannot place, while or after a later hold on it was applied. {name} may not be as it was before. Check it by hand, then dismiss this."
    )
}
fn restarted_message(name: &str) -> String {
    format!(
        "{name}: this host restarted while a desktop held it, so its state is unknown. That desktop is asked to report it put {name} back; check it by hand, or dismiss this."
    )
}
/// What releasing one hold came to (lane hold-state).
enum Freed {
    /// Released here, or by the desktop asked.
    Here,
    /// A watchdog (or the desktop on its own) had released it already.
    Watchdog,
    /// An `on: desktop` hold with no desktop that runs it connected: its
    /// state is unknown.
    Unknown,
}
/// The words for a desktop hold whose desktop was lost.
fn unknown_message(name: &str) -> String {
    format!(
        "{name}: the desktop that applied it was lost, so its state is unknown. That desktop puts it back on its own (its watchdog, or 30 s after losing this host); check it by hand. This clears when that desktop reports it released, or when you dismiss it."
    )
}
#[derive(Clone, Debug, Default)]
struct NextStart {
    confirmed: Vec<String>,
    scheduled: bool,
    /// When the ticks were given: forgotten after ten minutes.
    at: Option<Instant>,
    /// Lane capture-fixes: when a start was admitted with these ticks
    /// fresh ([`Holds::admit_start`]). The holds go on after the warm-ups,
    /// which can last longer than ten minutes, so the ticks count for that
    /// start, up to [`TICKS_KEPT_FOR_START`] after it.
    admitted: Option<Instant>,
}
/// Ticks given before a start are forgotten after this long.
const TICKS_FRESH: Duration = Duration::from_secs(600);
/// Lane capture-fixes: how long ticks a start was admitted with are kept
/// for it at most. They end with the start (`begin` takes them, `end`
/// clears them), so this only bounds a start that never ran; it is longer
/// than its warm-ups can last (the camera's at most `max_wait_min`, which
/// takes up to 60; the light's at most 300 s; a pause meanwhile adds).
const TICKS_KEPT_FOR_START: Duration = Duration::from_secs(2 * 3600);
impl NextStart {
    /// The ticks count now: given within ten minutes, or kept for a start
    /// admitted with them.
    fn valid(&self) -> bool {
        self.at.is_some_and(|t| t.elapsed() <= TICKS_FRESH)
            || self
                .admitted
                .is_some_and(|a| a.elapsed() <= TICKS_KEPT_FOR_START)
    }
}
/// A request for the desktop that runs a hold (`on: desktop`).
#[derive(Clone, Debug, Serialize)]
struct DesktopRequest {
    id: u64,
    /// The desktop asked: only it answers (two desktops may define the
    /// same hold; one runs it).
    desktop: String,
    name: String,
    /// `hold` or `release`.
    action: &'static str,
    max_minutes: u32,
    #[serde(skip)]
    since: Instant,
}
/// A desktop's answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DesktopReply {
    /// `held`, `released`, `unknown` or `failed`.
    pub outcome: String,
    pub detail: Option<String>,
}
/// One connected desktop's calls.
struct DesktopSeen {
    first: Instant,
    last: Instant,
    names: Vec<String>,
}
#[derive(Default)]
struct DesktopLink {
    /// By the id each desktop's agent gives itself.
    desktops: HashMap<String, DesktopSeen>,
    next_id: u64,
    requests: Vec<DesktopRequest>,
    replies: HashMap<u64, DesktopReply>,
    /// Twelfth reading: desktops set aside because they did not answer in
    /// time (alive a moment ago), with the holds they run and when.
    silent: HashMap<String, (Vec<String>, Instant, bool)>,
}
/// A desktop's id: what its agent chose, 1 to 80 letters, digits or `-`
/// (an agent that sent none is `""`).
fn check_desktop_id(id: &str) -> Result<()> {
    ensure!(
        id.len() <= 80 && id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-'),
        "Invalid desktop id"
    );
    Ok(())
}
struct Loaded {
    file: HoldFile,
    error: Option<String>,
    stamp: Option<(SystemTime, u64)>,
}
impl Inner {
    /// Fifth reading: `desktop`'s hold of `entry` is unsettled.
    fn unsettle(&mut self, entry: &HoldEntry, desktop: &str) {
        if !self
            .unsettled
            .iter()
            .any(|u| u.name == entry.name && u.desktop == desktop)
        {
            self.unsettled.push(Unsettled {
                name: entry.name.clone(),
                desktop: desktop.to_owned(),
                entry: Some(entry.clone()),
                stacked: false,
                noticed: false,
                asked: None,
                any: false,
            });
        }
    }
    /// Seventeenth reading (the review of b14a5c479): `name` was held again
    /// after a silent check, and its check then read it held. The release
    /// run without its check (unsettled for any later hold) is settled: the
    /// hold reads held, the stack is not marked, and nothing is said.
    /// Not covered (listed in the record): a release that did nothing then
    /// leaves the hold put on again holding "was held".
    fn settle_release_run(&mut self, name: &str) {
        self.unsettled.retain(|u| !(u.any && u.name == name));
    }
    /// The hold just pushed was applied: over an unsettled one of its name
    /// (another desktop's)?
    fn mark_over_last(&mut self) {
        let Some(a) = self.active.last() else {
            return;
        };
        // Only a hold that was applied (a record or a desktop's answer): a
        // hold refused before anything ran is shown held for a moment
        // (MEASURED: a capture refused by a restart's notice was told it had
        // been applied over the earlier hold).
        if a.phase != Phase::Held || (a.lease.is_none() && a.desktop.is_none()) {
            return;
        }
        let (id, entry, desktop) = (a.id, a.entry.clone(), a.desktop.clone());
        let name = entry.name.clone();
        let mut over = false;
        for u in self
            .unsettled
            .iter_mut()
            .filter(|u| u.name == name && (u.any || Some(&u.desktop) != desktop.as_ref()))
        {
            u.stacked = true;
            over = true;
        }
        if over {
            self.over.push((id, entry));
        }
    }
    /// The owner is told `name` may not be as it was (one notice a name).
    fn notice_stacked(&mut self, entry: &HoldEntry, message: String) {
        let name = entry.name.clone();
        self.alerts.retain(|al| !(al.stacked && al.name == name));
        self.alerts.push(Alert {
            name: name.clone(),
            message,
            unknown: true,
            entry: Some(entry.clone()),
            desktop: None,
            stacked: true,
            info: false,
        });
        for u in self
            .unsettled
            .iter_mut()
            .filter(|u| u.name == name && u.stacked)
        {
            u.noticed = true;
        }
    }
}
struct Inner {
    loaded: Loaded,
    overrides: Overrides,
    active: Vec<Active>,
    marks: Vec<Mark>,
    alerts: Vec<Alert>,
    reminders: Vec<String>,
    next: NextStart,
    test: Option<Value>,
    /// What the start-up sweep did (names and outcomes).
    startup: Vec<Value>,
    ids: u64,
    /// A capture's [`Holds::begin`] is applying its holds: no test starts
    /// meanwhile (review of c8a: a test overlapping a start released the
    /// capture's hold).
    starting: bool,
    /// Holds whose `hold_marked` was journalled before a shot this run:
    /// the run was not shot held by them.
    marked: Vec<String>,
    /// The holds were begun for retakes or a pass after the capture.
    followup: bool,
    /// When the clock last made sure a watchdog helper runs.
    watchdog_checked: Option<Instant>,
    /// Counts the runs [`Holds::begin`] began.
    run: u64,
    /// Lane c8b: the last helper had to be started inside this process's
    /// job ([`WatchdogStart::InJob`]): a standing notice until one starts
    /// outside.
    watchdog_in_job: bool,
    /// Lane linux: [`HoldsConfig::timer_checks`], and whether the timer is
    /// the watchdog and no recent pass of it was seen (a standing notice).
    timer_checks: bool,
    timer_missing: bool,
    /// [`HoldsConfig::programs`].
    programs: PathBuf,
    /// Lane c8b: the holds made in the UI (`holds-ui.json`), and why that
    /// file could not be read.
    ui: UiFile,
    ui_error: Option<String>,
    /// The rig's own outlets (the light's and the camera's): never a hold.
    reserved_plugs: Vec<String>,
    /// Standing holds are being applied ([`Holds::stand`]).
    standing_applying: bool,
    /// Camera-safe: the plugs the host manages and their LAN
    /// ([`Holds::manage_power_plugs`]), and the record kept while managed
    /// power is on ([`Holds::guard_power`]).
    power_plugs: Option<(Vec<Plug>, String)>,
    power_lease: Option<Lease>,
    /// Fifth reading of hold-state ([`Unsettled`]).
    unsettled: Vec<Unsettled>,
    /// Holds applied over an unsettled one (their ids): the owner is told
    /// when each has ended (released, or gone from `active`).
    over: Vec<(u64, HoldEntry)>,
    /// What `holds-desktop.json` last held.
    persisted: Option<Value>,
    /// This run's shots as journalled (when, plane), for marks dated back.
    shots: Vec<(Instant, usize)>,
    /// Sixteenth reading (d): how long a start waits for a stand being
    /// applied (a minute; tests shorten it).
    stand_wait: Duration,
    /// Thirteenth reading: standing holds released to be held again because
    /// their check did not answer.
    reapplying: Vec<String>,
    /// What the start-up sweep did with a managed-power record a previous
    /// run left, in words.
    power_at_start: Option<String>,
    /// Lane session-hold: a Start's [`Holds::begin`] is confirming or taking
    /// over standing holds: a kept hold's time does not release it meanwhile
    /// (the Start takes it, or releases it, or is refused and the clock then
    /// does).
    beginning: bool,
}
impl Inner {
    fn testing(&self) -> bool {
        self.test.as_ref().is_some_and(|t| t["state"] == "testing")
    }
    /// An earlier release of `name` has not succeeded yet (retrying, an
    /// alert, or a record a previous run left): applying it again would
    /// leave two records of one hold, and the old one's release would undo
    /// the new one mid-capture (review of c8a, R4).
    fn release_pending(&self, name: &str) -> bool {
        self.active
            .iter()
            .any(|a| a.entry.name == name && (a.phase == Phase::Failing || a.retrying))
            // Rig night 3 (MEASURED): a notice that the state is unknown (a
            // desktop lost, a restart, a hold applied over one) is not a
            // release that failed. It blocked the next hold as "its earlier
            // release has not succeeded yet", which Retry could not clear.
            // A hold applied over it is told at its end instead.
            || self.alerts.iter().any(|a| a.name == name && !a.unknown && !a.info)
    }
}
/// Thirteenth reading: says a start's progress ([`Holds::set_progress`]).
pub type Progress = Box<dyn Fn(&str) + Send + Sync>;
/// The capture host's holds: settings, the sequence's steps, release with
/// retries and alerts, the desktop link and the public state.
pub struct Holds {
    /// Thirteenth reading: [`Holds::set_progress`].
    progress: Mutex<Option<Progress>>,
    config: HoldsConfig,
    inner: Mutex<Inner>,
    desktop: Mutex<DesktopLink>,
    replied: Condvar,
    plugs: Option<PlugSwitch>,
    /// Chosen at each start: a desktop that sees it change knows the host
    /// restarted and releases what it held for the old one (R2).
    boot: String,
    /// Camera-safe, review finding 1: a dead run's managed-power record this
    /// start could not undo, adopted ([`PowerDebt`]).
    debt: Mutex<PowerDebt>,
}

/// Camera-safe (review of camera-safe, finding 1; the root's ruling): a
/// managed-power record a dead run left and this start's sweep could not
/// undo (the plug did not answer). This process adopts it, holding its lock,
/// so a watchdog leaves it alone while this process lives; and if this
/// process dies too, the record is a dead owner's again and is undone. While
/// nobody has taken the camera back this process retries the cut it owes;
/// the debt is dropped when a connect request switches the camera on or
/// connects it, or managed power is switched on. No retry runs while such a
/// request is under way.
#[derive(Default)]
struct PowerDebt {
    lease: Option<Lease>,
    /// A connect or power-on request is under way.
    claimed: bool,
    /// When the next retry is due.
    next: Option<Instant>,
}

/// Adopts the managed-power records in `dir` whose owner is gone (left after
/// the start-up sweep: their plugs did not answer). The first is kept;
/// any other is removed (they undo the same plugs).
fn adopt_power_records(dir: &Path) -> Option<Lease> {
    let mut adopted: Option<Lease> = None;
    let mut paths: Vec<PathBuf> = std::fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.extension().is_some_and(|x| x == "json"))
        .collect();
    paths.sort();
    for path in paths {
        let Some(id) = path.file_stem().and_then(|s| s.to_str()).map(str::to_owned) else {
            continue;
        };
        let Ok(lock) = OpenOptions::new()
            .create(true)
            .truncate(false)
            .write(true)
            .open(dir.join(format!("{id}.lock")))
        else {
            continue;
        };
        if lock.try_lock().is_err() {
            continue;
        }
        let Ok(record) = read_record(&path) else {
            continue;
        };
        if !matches!(record.undo, Undo::PowerOff { .. }) {
            continue;
        }
        let lease = Lease {
            dir: dir.to_owned(),
            record,
            lock: Some(lock),
        };
        if adopted.is_none() {
            adopted = Some(lease);
        } else {
            lease.remove();
        }
    }
    adopted
}

/// What [`Holds::begin`] came to.
#[derive(Clone, Debug, Default)]
pub struct Begun {
    /// The wait before the first exposure: the longest `settle_s` of the
    /// holds applied.
    pub settle: Duration,
    /// A hold failed with `on_fail: stop`: the capture does not start.
    pub refused: Option<String>,
    /// Names held, for the starting stage.
    pub names: Vec<String>,
}

fn stamp(path: &Path) -> Option<(SystemTime, u64)> {
    let m = std::fs::metadata(path).ok()?;
    Some((m.modified().ok()?, m.len()))
}
/// Reads the host's holds file; `timer_checks`: also
/// [`HoldFile::check_timer_reach`].
fn load(path: &Path, timer_checks: bool, programs: &Path) -> Loaded {
    let file = HoldFile::load(path).and_then(|f| {
        if timer_checks {
            f.check_programs(programs)
                .and_then(|()| f.check_timer_reach())
                .with_context(|| format!("Holds in {}", path.display()))?;
        }
        Ok(f)
    });
    match file {
        Ok(file) => Loaded {
            file,
            error: None,
            stamp: stamp(path),
        },
        Err(e) => Loaded {
            file: HoldFile::default(),
            error: Some(format!("{e:#}")),
            stamp: stamp(path),
        },
    }
}
impl Holds {
    /// Opens the host's holds: reads the settings, releases every record a
    /// previous run left (step 5's start-up sweep) and starts the clock
    /// that releases holds at their caps and retries failed releases.
    pub fn start(config: HoldsConfig) -> Arc<Self> {
        let holds = Arc::new(Self::open(config));
        let weak = Arc::downgrade(&holds);
        let _ = thread::Builder::new()
            .name("capture-holds".into())
            .spawn(move || {
                while let Some(h) = weak.upgrade() {
                    h.tick();
                    drop(h);
                    thread::sleep(Duration::from_millis(200));
                }
            });
        holds
    }
    fn open(config: HoldsConfig) -> Self {
        Self::open_switching(config, None)
    }
    /// [`Holds::open`]; the start-up sweep switches plugs through `switch`
    /// when given (tests), else through one made for each record's LAN.
    fn open_switching(config: HoldsConfig, switch: Option<PlugSwitch>) -> Self {
        let loaded = load(&config.settings, config.timer_checks, &config.programs);
        let timer_missing = Self::timer_missing_now(&config, &loaded.file);
        let overrides: Overrides = std::fs::read(&config.state)
            .ok()
            .and_then(|b| serde_json::from_slice(&b).ok())
            .unwrap_or_default();
        let swept = sweep_impl(&config.records, switch.as_ref(), true);
        // Review finding 1: what the sweep could not undo is this run's debt.
        let debt = adopt_power_records(&config.records);
        let (ui, ui_error) = UiFile::load(&ui_path(&config));
        let mut alerts = Vec::new();
        // Fifth reading: desktop holds applied or unsettled when this host
        // last ran. Their desktops are asked; until then, unknown.
        let mut unsettled: Vec<Unsettled> = Vec::new();
        let before: Vec<Value> = std::fs::read(unsettled_path(&config))
            .ok()
            .and_then(|b| serde_json::from_slice(&b).ok())
            .unwrap_or_default();
        for v in &before {
            let (Some(name), Some(desktop)) = (v["name"].as_str(), v["desktop"].as_str()) else {
                continue;
            };
            if unsettled
                .iter()
                .any(|u| u.name == name && u.desktop == desktop)
            {
                continue;
            }
            unsettled.push(Unsettled {
                name: name.to_owned(),
                desktop: desktop.to_owned(),
                entry: None,
                stacked: v["stacked"] == true,
                noticed: false,
                asked: None,
                any: v["any"] == true,
            });
            if !alerts.iter().any(|al: &Alert| al.name == name) {
                alerts.push(Alert {
                    name: name.to_owned(),
                    message: restarted_message(name),
                    unknown: true,
                    entry: None,
                    desktop: Some(desktop.to_owned()),
                    stacked: false,
                    info: false,
                });
            }
        }
        let mut power_at_start = None;
        let startup = swept
            .iter()
            .map(|s| {
                if s.name == POWER_RECORD && s.why != NOT_ENGAGED {
                    // Camera-safe: the previous run of this host ended while
                    // it managed the camera's power.
                    power_at_start = Some(power_swept_words(s));
                }
                if !s.released {
                    alerts.push(Alert::failed(
                        s.name.clone(),
                        restart_alert(&s.name, s.failure.as_deref()),
                    ));
                }
                json!({"name":s.name,"released":s.released,"failure":s.failure})
            })
            .collect();
        let plugs = switch.or_else(|| {
            config
                .lan
                .as_deref()
                .and_then(|l| Lan::parse(l).ok())
                .and_then(|lan| PlugSwitch::new(lan).ok())
        });
        Self {
            inner: Mutex::new(Inner {
                loaded,
                overrides,
                active: Vec::new(),
                marks: Vec::new(),
                alerts,
                reminders: Vec::new(),
                next: NextStart::default(),
                test: None,
                startup,
                ids: 0,
                starting: false,
                marked: Vec::new(),
                followup: false,
                watchdog_checked: None,
                run: 0,
                watchdog_in_job: false,
                timer_checks: config.timer_checks,
                programs: config.programs.clone(),
                timer_missing,
                ui,
                ui_error,
                reserved_plugs: Vec::new(),
                standing_applying: false,
                power_plugs: None,
                power_lease: None,
                power_at_start,
                unsettled,
                over: Vec::new(),
                persisted: None,
                shots: Vec::new(),
                stand_wait: Duration::from_secs(60),
                reapplying: Vec::new(),
                beginning: false,
            }),
            desktop: Mutex::new(DesktopLink::default()),
            progress: Mutex::new(None),
            replied: Condvar::new(),
            plugs,
            config,
            boot: crate::lan::new_key()
                .unwrap_or_else(|_| format!("{}-{}", std::process::id(), unix_ms())),
            debt: Mutex::new(PowerDebt {
                lease: debt,
                claimed: false,
                next: None,
            }),
        }
    }
    #[cfg(test)]
    pub(crate) fn set_plugs(&mut self, plugs: PlugSwitch) {
        self.plugs = Some(plugs);
    }
    /// A test instance without the clock thread whose start-up sweep and
    /// outlets go through `plugs`.
    #[cfg(test)]
    pub(crate) fn open_for_test_with(config: HoldsConfig, plugs: PlugSwitch) -> Self {
        Self::open_switching(config, Some(plugs))
    }
    /// Starts a test instance without the clock thread.
    #[cfg(test)]
    pub(crate) fn open_for_test(config: HoldsConfig) -> Self {
        Self::open(config)
    }
    fn reload(inner: &mut Inner, path: &Path) {
        if stamp(path) != inner.loaded.stamp {
            inner.loaded = load(path, inner.timer_checks, &inner.programs);
        }
    }
    /// Whether the timer is the watchdog and no recent pass of it left its
    /// heartbeat in the records folder (lane linux).
    fn timer_missing_now(config: &HoldsConfig, file: &HoldFile) -> bool {
        config.timer_checks
            && file.watchdog.unwrap_or_else(WatchdogMode::platform_default) == WatchdogMode::Timer
            && !heartbeat_fresh(&config.records)
    }
    /// Looks for the timer's heartbeat again: at start-up, every few
    /// seconds, and before a hold is applied.
    fn note_timer(&self) {
        let mut inner = self.inner.lock().unwrap();
        Self::reload(&mut inner, &self.config.settings);
        inner.timer_missing = Self::timer_missing_now(&self.config, &inner.loaded.file);
    }
    /// The holds in their effective order with their effective ticks, and
    /// the settings file's error, if any.
    fn effective(inner: &mut Inner, path: &Path) -> (Vec<(HoldEntry, bool)>, Option<String>) {
        Self::reload(inner, path);
        let mut list: Vec<HoldEntry> = inner.loaded.file.holds.clone();
        // Lane c8b: the holds made in the UI, after the file's; a name the
        // file also uses is the file's.
        for h in &inner.ui.holds {
            if !list.iter().any(|f| f.name == h.name) {
                list.push(h.entry());
            }
        }
        let order = &inner.overrides.order;
        list.sort_by_key(|h| {
            order
                .iter()
                .position(|n| *n == h.name)
                .unwrap_or(usize::MAX)
        });
        let list = list
            .into_iter()
            .map(|h| {
                let on = inner
                    .overrides
                    .enabled
                    .get(&h.name)
                    .copied()
                    .unwrap_or(h.enabled);
                (h, on)
            })
            .collect();
        let error = match (&inner.loaded.error, &inner.ui_error) {
            (Some(a), Some(b)) => Some(format!("{a}; {b}")),
            (a, b) => a.clone().or_else(|| b.clone()),
        };
        (list, error)
    }
    pub fn watchdog_mode(&self) -> WatchdogMode {
        let mut inner = self.inner.lock().unwrap();
        Self::reload(&mut inner, &self.config.settings);
        inner
            .loaded
            .file
            .watchdog
            .unwrap_or_else(WatchdogMode::platform_default)
    }
    /// Whether any hold is configured (step 10: nothing shown otherwise).
    pub fn configured(&self) -> bool {
        let mut inner = self.inner.lock().unwrap();
        let (list, error) = Self::effective(&mut inner, &self.config.settings);
        !list.is_empty() || error.is_some()
    }
    fn save_overrides(&self, o: &Overrides) -> Result<()> {
        if let Some(parent) = self.config.state.parent() {
            std::fs::create_dir_all(parent)?;
        }
        crate::receiver::save_json(&self.config.state, o).context("Keep the holds' order")
    }
    /// Enables or disables a hold by name (step 4).
    pub fn set_enabled(&self, name: &str, enabled: bool) -> Result<()> {
        let mut inner = self.inner.lock().unwrap();
        let (list, _) = Self::effective(&mut inner, &self.config.settings);
        ensure!(
            list.iter().any(|(h, _)| h.name == name),
            "No hold is named {name:?}"
        );
        let mut o = inner.overrides.clone();
        o.enabled.insert(name.to_owned(), enabled);
        self.save_overrides(&o)?;
        inner.overrides = o;
        Ok(())
    }
    /// Puts the holds in this order (every name once).
    pub fn set_order(&self, names: &[String]) -> Result<()> {
        let mut inner = self.inner.lock().unwrap();
        let (list, _) = Self::effective(&mut inner, &self.config.settings);
        let mut have: Vec<&str> = list.iter().map(|(h, _)| h.name.as_str()).collect();
        let mut want: Vec<&str> = names.iter().map(String::as_str).collect();
        have.sort_unstable();
        want.sort_unstable();
        ensure!(have == want, "Give every hold's name once to reorder them");
        let mut o = inner.overrides.clone();
        o.order = names.to_vec();
        self.save_overrides(&o)?;
        inner.overrides = o;
        Ok(())
    }
    /// What the next capture's start was given: the `ask` holds ticked, and
    /// whether it is a scheduled stack.
    pub fn set_next(&self, confirmed: Vec<String>, scheduled: bool) {
        self.inner.lock().unwrap().next = NextStart {
            confirmed,
            scheduled,
            at: Some(Instant::now()),
            admitted: None,
        };
    }
    fn any_active(inner: &Inner) -> bool {
        inner
            .active
            .iter()
            .any(|a| a.phase == Phase::Held || (a.phase == Phase::Releasing && !a.retrying))
    }
    /// Session-hold round 2: a hold whose release is under way (not a retry
    /// of a failed one), by name.
    fn releasing_name(&self) -> Option<String> {
        Self::releasing_in(&self.inner.lock().unwrap())
    }
    fn releasing_in(inner: &Inner) -> Option<String> {
        inner
            .active
            .iter()
            .find(|a| a.phase == Phase::Releasing && !a.retrying)
            .map(|a| a.entry.name.clone())
    }
    /// Why a Start cannot take its holds now, in words that are true
    /// (session-hold round 2: a release under way is named, and the Start
    /// is to be pressed again).
    fn busy_words(inner: &Inner) -> Option<String> {
        if let Some(name) = Self::releasing_in(inner) {
            return Some(format!(
                "{name} is being given back now; press Start again in a few seconds (it then settles in full)"
            ));
        }
        Self::any_active_but_standing(inner).then(|| {
            "A hold from an earlier capture or test is still applied or coming off; start again when it has come off".to_owned()
        })
    }
    /// [`Holds::any_active`] without the standing holds a capture takes
    /// over (lane c8b).
    fn any_active_but_standing(inner: &Inner) -> bool {
        inner.active.iter().any(|a| {
            !(a.standing && a.phase == Phase::Held)
                && (a.phase == Phase::Held || (a.phase == Phase::Releasing && !a.retrying))
        })
    }

    // ----- the desktop link -----

    /// Desktop `desktop` said it is connected and runs these holds.
    pub fn desktop_seen(&self, desktop: &str, names: Vec<String>) -> Result<()> {
        check_desktop_id(desktop)?;
        ensure!(names.len() <= 16, "At most 16 holds");
        for n in &names {
            check_name(n)?;
        }
        let mut d = self.desktop.lock().unwrap();
        let now = Instant::now();
        d.desktops
            .retain(|_, s| now.duration_since(s.last) < Duration::from_secs(600));
        ensure!(d.desktops.len() < 16, "Too many desktops");
        let seen = d.desktops.entry(desktop.to_owned()).or_insert(DesktopSeen {
            first: now,
            last: now,
            names: Vec::new(),
        });
        seen.last = now;
        seen.names = names;
        Ok(())
    }
    /// Desktop `desktop`'s answer to request `id` (only the desktop asked
    /// may answer it).
    pub fn desktop_reply(
        &self,
        desktop: &str,
        id: u64,
        outcome: &str,
        detail: Option<String>,
    ) -> Result<()> {
        ensure!(
            matches!(
                outcome,
                "held" | "released" | "release_run" | "unknown" | "failed" | "refused"
            ),
            "Unknown hold outcome"
        );
        ensure!(
            detail.as_ref().is_none_or(|d| d.len() <= 300),
            "Hold detail too long"
        );
        let mut d = self.desktop.lock().unwrap();
        ensure!(
            d.requests
                .iter()
                .any(|r| r.id == id && r.desktop == desktop),
            "That hold request is no longer waiting"
        );
        if let Some(s) = d.desktops.get_mut(desktop) {
            s.last = Instant::now();
        }
        d.replies.insert(
            id,
            DesktopReply {
                outcome: outcome.to_owned(),
                detail,
            },
        );
        self.replied.notify_all();
        Ok(())
    }
    /// Whether a desktop that runs `name` is connected now.
    pub fn desktop_connected(&self, name: &str) -> bool {
        self.desktop_for(name).is_some()
    }
    /// The desktop that runs `name` when one is asked: of those connected
    /// that define it, the one connected longest. Two desktops defining the
    /// same hold therefore never both run it.
    fn desktop_for(&self, name: &str) -> Option<String> {
        let d = self.desktop.lock().unwrap();
        d.desktops
            .iter()
            .filter(|(_, s)| {
                s.last.elapsed() < self.config.desktop_fresh && s.names.iter().any(|n| n == name)
            })
            .min_by_key(|(id, s)| (s.first, (*id).clone()))
            .map(|(id, _)| id.clone())
    }
    /// Whether `desktop` called recently.
    fn desktop_fresh(&self, desktop: &str) -> bool {
        self.desktop
            .lock()
            .unwrap()
            .desktops
            .get(desktop)
            .is_some_and(|s| s.last.elapsed() < self.config.desktop_fresh)
    }
    /// Asks a desktop to `hold` (the one [`Holds::desktop_for`] picks) or to
    /// `release` (`to`: the one that held it). The reply, and the desktop.
    fn desktop_call(
        &self,
        entry: &HoldEntry,
        action: &'static str,
        to: Option<&str>,
    ) -> (DesktopReply, Option<String>) {
        self.desktop_call_within(entry, action, to, None)
    }
    /// [`Holds::desktop_call`], waiting at most `wait` when given.
    fn desktop_call_within(
        &self,
        entry: &HoldEntry,
        action: &'static str,
        to: Option<&str>,
        wait: Option<Duration>,
    ) -> (DesktopReply, Option<String>) {
        let failed = |why: &str| DesktopReply {
            outcome: "failed".into(),
            detail: Some(why.into()),
        };
        let desktop = match to {
            Some(d) if self.desktop_fresh(d) => d.to_owned(),
            Some(d) => {
                return (
                    failed("the desktop that holds it is not connected"),
                    Some(d.to_owned()),
                );
            }
            None => match self.desktop_for(&entry.name) {
                Some(d) => d,
                None => {
                    return (failed(&self.no_desktop_words(&entry.name)), None);
                }
            },
        };
        let wait = wait.unwrap_or(Duration::from_secs(u64::from(entry.timeout_s) * 2 + 15));
        let id = self.desktop_send(entry, action, &desktop);
        (self.desktop_wait(id, wait), Some(desktop))
    }
    /// Twelfth reading: why no desktop can run `name` now, in words true in
    /// that state: one that holds it was set aside a moment ago for not
    /// answering in time, or none is connected.
    fn no_desktop_words(&self, name: &str) -> String {
        // Thirteenth reading: words for the state. Still calling while it
        // did not answer: stalled, and trying again can help. Not calling
        // since: it may have stopped, or not called yet; say only what is
        // known.
        let d = self.desktop.lock().unwrap();
        let silent = d
            .silent
            .values()
            .filter(|(names, at, _)| {
                at.elapsed() < Duration::from_secs(120) && names.iter().any(|n| n == name)
            })
            .map(|(_, _, calling)| *calling)
            .max();
        match silent {
            Some(true) => {
                "the desktop that runs this hold is connected but did not answer in time; try again"
                    .into()
            }
            Some(false) => {
                "the desktop that runs this hold did not answer and has not called since; if Strehl is still running on it, try again; if not, start it again".into()
            }
            None => "no desktop that runs this hold is connected".into(),
        }
    }
    /// Puts a request for `desktop`; its id.
    fn desktop_send(&self, entry: &HoldEntry, action: &'static str, desktop: &str) -> u64 {
        let mut d = self.desktop.lock().unwrap();
        d.next_id += 1;
        let id = d.next_id;
        d.requests.push(DesktopRequest {
            id,
            desktop: desktop.to_owned(),
            name: entry.name.clone(),
            action,
            max_minutes: entry.max_minutes,
            since: Instant::now(),
        });
        id
    }
    /// The reply to request `id`, or "failed" after `wait`.
    fn desktop_wait(&self, id: u64, wait: Duration) -> DesktopReply {
        let failed = |why: &str| DesktopReply {
            outcome: "failed".into(),
            detail: Some(why.into()),
        };
        let mut d = self.desktop.lock().unwrap();
        let end = Instant::now() + wait;
        loop {
            if let Some(reply) = d.replies.remove(&id) {
                d.requests.retain(|r| r.id != id);
                return reply;
            }
            let now = Instant::now();
            if now >= end {
                d.requests.retain(|r| r.id != id);
                return failed("the desktop did not answer in time");
            }
            d = self.replied.wait_timeout(d, end - now).unwrap().0;
        }
    }

    // ----- applying and releasing one hold -----

    /// Applies `entry`.
    fn apply(&self, entry: &HoldEntry, next: &NextStart) -> Applied {
        let deadline = Duration::from_secs(u64::from(entry.max_minutes) * 60)
            + self.config.retry_every * (self.config.retries + 1)
            + Duration::from_secs(60);
        let done = |outcome, failure, lease| Applied {
            outcome,
            failure,
            lease,
            desktop: None,
        };
        // Lane linux: before a hold the watchdog would release, look for the
        // timer's heartbeat again.
        if entry.route != RouteKind::Ask {
            self.note_timer();
        }
        match entry.route {
            RouteKind::Ask => {
                if next.confirmed.contains(&entry.name) {
                    done("held", None, None)
                } else if next.scheduled {
                    done("reminder", None, None)
                } else {
                    Applied::failed(format!(
                        "\"{}\" was not ticked before the start",
                        entry.line.as_deref().unwrap_or(&entry.name)
                    ))
                }
            }
            RouteKind::Command if entry.on == Side::Desktop => {
                let unchecked = self.inner.lock().unwrap().reapplying.contains(&entry.name);
                let action = if unchecked { "hold_unchecked" } else { "hold" };
                let (r, desktop) = self.desktop_call(entry, action, None);
                // Thirteenth reading: "refused" (that desktop still holds an
                // earlier hold of it) ran nothing: not applied, so nothing
                // is asked of that desktop at the end (the review: Dismiss
                // could leave a failed release alert only Retry cleared).
                let desktop = if r.outcome == "refused" {
                    None
                } else {
                    desktop
                };
                let (outcome, failure) = match r.outcome.as_str() {
                    "held" => ("held", None),
                    "unknown" => ("unknown", r.detail),
                    _ => ("failed", r.detail),
                };
                Applied {
                    outcome,
                    failure,
                    lease: None,
                    desktop,
                }
            }
            RouteKind::Command => {
                let timeout = Duration::from_secs(u64::from(entry.timeout_s));
                let undo = Undo::Command {
                    release: entry.release.clone(),
                    check: entry.check.clone(),
                    timeout_s: entry.timeout_s,
                };
                let mut lease = match Lease::create_applying(
                    &self.config.records,
                    &entry.name,
                    undo,
                    deadline,
                    Some(timeout),
                ) {
                    Ok(l) => l,
                    Err(e) => return Applied::failed(format!("{e:#}")),
                };
                if self.watchdog_mode() == WatchdogMode::Helper
                    && let Err(e) = self.ensure_watchdog_noting()
                {
                    // Nothing is held yet: the record goes.
                    lease.remove();
                    return Applied::failed(format!("{e:#}"));
                }
                let ran = lease.run_hold(&entry.hold, timeout);
                if !ran.ok() {
                    return done("failed", Some(ran.describe("hold", timeout)), Some(lease));
                }
                if !entry.check.is_empty() {
                    let c = run_program(&entry.check, None, Some(&lease.record.token), timeout);
                    match reading(&c) {
                        Reading::Held => {}
                        Reading::Released => {
                            return done(
                                "failed",
                                Some("`check` reads released after `hold`".into()),
                                Some(lease),
                            );
                        }
                        Reading::Unknown => {
                            return done(
                                "unknown",
                                Some(c.describe("check", timeout)),
                                Some(lease),
                            );
                        }
                    }
                }
                done("held", None, Some(lease))
            }
            RouteKind::Outlet => {
                let Some(plug) = entry.outlet.clone() else {
                    return Applied::failed("no outlet");
                };
                let (Some(switch), Some(lan)) = (&self.plugs, &self.config.lan) else {
                    return Applied::failed(
                        "outlet holds need the capture LAN in the host's settings",
                    );
                };
                let was_on = match switch.read(&plug) {
                    Ok(on) => on,
                    Err(e) => return Applied::failed(format!("{e:#}")),
                };
                let undo = Undo::Outlet {
                    plug: plug.clone(),
                    lan: lan.clone(),
                    restore_on: was_on,
                };
                let mut lease =
                    match Lease::create(&self.config.records, &entry.name, undo, deadline) {
                        Ok(l) => l,
                        Err(e) => return Applied::failed(format!("{e:#}")),
                    };
                let _ = lease.set_token(if was_on { "on" } else { "off" });
                if self.watchdog_mode() == WatchdogMode::Helper
                    && let Err(e) = self.ensure_watchdog_noting()
                {
                    lease.remove();
                    return Applied::failed(format!("{e:#}"));
                }
                if let Err(e) = switch.set(&plug, false) {
                    return done("failed", Some(format!("{e:#}")), Some(lease));
                }
                match switch.read(&plug) {
                    Ok(false) => done("held", None, Some(lease)),
                    Ok(true) => done(
                        "failed",
                        Some("the outlet reads on after the hold".into()),
                        Some(lease),
                    ),
                    Err(e) => done("unknown", Some(format!("{e:#}")), Some(lease)),
                }
            }
        }
    }
    /// Releases one hold: how, or why it was not.
    fn release_one(
        &self,
        entry: &HoldEntry,
        lease: &mut Option<Lease>,
        desktop: Option<&str>,
    ) -> std::result::Result<Freed, String> {
        match entry.route {
            RouteKind::Ask => Ok(Freed::Here),
            RouteKind::Command if entry.on == Side::Desktop => {
                let Some(desktop) = desktop else {
                    // No desktop was ever asked to hold it.
                    return Ok(Freed::Here);
                };
                // Lane hold-state: the desktop that holds it. Once it is lost
                // the state is unknown, not a failed release. No other
                // desktop is asked: one that never held it (another PC
                // defining the same hold, or a second instance beside a hung
                // one) answers "released" for a hold still applied (review
                // of hold-state, MEASURED).
                if !self.desktop_fresh(desktop) {
                    return Ok(Freed::Unknown);
                }
                let to = desktop.to_owned();
                let (r, _) = self.desktop_call(entry, "release", Some(&to));
                match r.outcome.as_str() {
                    "released" | "unknown" if r.detail.as_deref() == Some("watchdog") => {
                        Ok(Freed::Watchdog)
                    }
                    "released" if r.detail.as_deref() == Some("checked") => {
                        // Its `check` read the appliance released after the
                        // release: nothing is held, whatever an earlier
                        // desktop left (rig night 3: such a stack left the
                        // earlier lost hold unsettled, and a restart then
                        // showed it unknown).
                        self.settle(&entry.name);
                        Ok(Freed::Here)
                    }
                    "released" | "unknown" => Ok(Freed::Here),
                    _ => Err(r
                        .detail
                        .unwrap_or_else(|| "the desktop could not release it".into())),
                }
            }
            _ => {
                let Some(l) = lease.as_ref() else {
                    return Ok(Freed::Here);
                };
                if !l.present() {
                    // A watchdog released it and removed the record.
                    lease.take().unwrap().remove();
                    return Ok(Freed::Watchdog);
                }
                undo_with(&l.record, self.plugs.as_ref())?;
                lease.take().unwrap().remove();
                Ok(Freed::Here)
            }
        }
    }
    /// A desktop hold released with its desktop lost: no time, and a
    /// standing notice that its state is unknown.
    fn note_unknown(inner: &mut Inner, entry: &HoldEntry, desktop: Option<String>) {
        let name = entry.name.clone();
        if let Some(d) = &desktop {
            inner.unsettle(entry, d);
        }
        inner.alerts.retain(|al| al.name != name);
        inner.alerts.push(Alert {
            message: unknown_message(&name),
            name,
            unknown: true,
            entry: Some(entry.clone()),
            desktop,
            stacked: false,
            info: false,
        });
    }
    /// Takes the active holds `pick` selects for release, in reverse order:
    /// they become `Releasing`, and a capture's are marked when the release
    /// is a cap or by hand. [`Holds::finish_release`] runs the programs.
    fn take_release(&self, ended: Ended, pick: impl Fn(&Active) -> bool) -> Vec<Work> {
        let mut inner = self.inner.lock().unwrap();
        let mut work = Vec::new();
        let mut marks = Vec::new();
        for a in inner.active.iter_mut().rev() {
            if a.phase == Phase::Held && pick(a) {
                a.phase = Phase::Releasing;
                work.push(Work {
                    id: a.id,
                    entry: a.entry.clone(),
                    lease: a.lease.take(),
                    desktop: a.desktop.clone(),
                });
                // Marked from the shot the release begins in or before: the
                // stand may be disturbed from then on.
                if !a.test && !a.standing && !a.lost && matches!(ended, Ended::Cap | Ended::ByHand)
                {
                    marks.push(Mark {
                        since: None,
                        name: a.entry.name.clone(),
                        reason: ended.word(),
                        failure: None,
                    });
                }
            }
        }
        inner.marks.extend(marks);
        work
    }
    /// Runs the releases [`Holds::take_release`] took. Not under the lock.
    fn finish_release(&self, ended: Ended, work: Vec<Work>) {
        for Work {
            id,
            entry,
            mut lease,
            desktop,
        } in work
        {
            let result = self.release_one(&entry, &mut lease, desktop.as_deref());
            let mut inner = self.inner.lock().unwrap();
            let retries = self.config.retries;
            let every = self.config.retry_every;
            let Some(a) = inner.active.iter_mut().find(|a| a.id == id) else {
                continue;
            };
            a.lease = lease;
            match result {
                Ok(Freed::Unknown) => {
                    a.phase = Phase::Released;
                    a.ended = Some(Ended::DesktopLost);
                    let (entry, desktop) = (a.entry.clone(), a.desktop.clone());
                    // Dismissed while the capture ran: the owner has seen it.
                    if !a.dismissed {
                        Self::note_unknown(&mut inner, &entry, desktop);
                    }
                    continue;
                }
                Ok(freed) => {
                    a.phase = Phase::Released;
                    a.released_at = Some(unix_ms());
                    a.ended = Some(if matches!(freed, Freed::Watchdog) {
                        Ended::Watchdog
                    } else {
                        ended
                    });
                }
                Err(why) => {
                    a.phase = Phase::Failing;
                    a.ended = Some(ended);
                    a.release_failure = Some(why);
                    a.retries_left = retries;
                    a.next_retry = Some(Instant::now() + every);
                }
            }
            if a.entry.route == RouteKind::Ask && !a.test {
                let name = a.entry.name.clone();
                if !inner.reminders.contains(&name) {
                    inner.reminders.push(name);
                }
            }
        }
    }
    /// Releases the active holds `pick` selects, in reverse order; marks
    /// them as `ended`. Not under the lock while programs run.
    fn release_where(&self, ended: Ended, pick: impl Fn(&Active) -> bool) {
        let work = self.take_release(ended, pick);
        self.finish_release(ended, work);
    }
    /// Runs `f` on a thread of its own (here if none can be started).
    fn in_background(self: &Arc<Self>, name: &str, f: impl FnOnce(&Self) + Send + 'static) {
        type Job = Box<dyn FnOnce(&Holds) + Send>;
        let job: Arc<Mutex<Option<Job>>> = Arc::new(Mutex::new(Some(Box::new(f))));
        let (me, j) = (self.clone(), job.clone());
        let started = thread::Builder::new().name(name.into()).spawn(move || {
            if let Some(f) = j.lock().unwrap().take() {
                f(&me);
            }
        });
        if started.is_err()
            && let Some(f) = job.lock().unwrap().take()
        {
            f(self);
        }
    }
    /// The clock: caps, the retries of failed releases, desktops lost, and
    /// the watchdog helper kept running. Caps and retries run on threads of
    /// their own, so a release that hangs (up to its timeout) does not hold
    /// up another hold's cap or retry (review of c8a).
    fn tick(self: &Arc<Self>) {
        let now = Instant::now();
        let work = self.take_release(Ended::Cap, |a| {
            a.cap_at <= now && a.entry.route != RouteKind::Ask
        });
        if !work.is_empty() {
            self.in_background("capture-hold-cap", move |h| {
                h.finish_release(Ended::Cap, work)
            });
        }
        // Lane session-hold: a hold kept after a stack whose time is up.
        let work = self.take_kept_due(now);
        if !work.is_empty() {
            self.in_background("capture-hold-kept", move |h| {
                h.finish_release(Ended::BetweenStacks, work)
            });
        }
        // Session-hold round 2: one switched off, removed or redefined.
        let work = self.take_kept_changed();
        if !work.is_empty() {
            self.in_background("capture-hold-kept", move |h| {
                h.finish_release(Ended::ByHand, work)
            });
        }
        let work = self.take_retries(false, None);
        if !work.is_empty() {
            self.in_background("capture-hold-retry", move |h| {
                h.run_retries(work, false);
            });
        }
        self.desktops_lost();
        self.keep_watchdog();
        self.settle_unsettled();
        self.drop_released_standing();
        self.confirm_unknown();
        if self.power_debt_due() {
            self.in_background("capture-power-debt", |h| {
                h.pay_power_debt();
            });
        }
        // Desktop requests nobody answered are dropped by their caller.
    }
    /// A capture's `on: desktop` hold whose desktop stopped calling: that
    /// desktop releases it when it loses the host (R2), so the stack is
    /// marked from here. The hold stays listed; the end still asks for its
    /// release.
    fn desktops_lost(&self) {
        let held: Vec<(u64, String)> = {
            let inner = self.inner.lock().unwrap();
            inner
                .active
                .iter()
                .filter(|a| !a.test && !a.lost && a.phase == Phase::Held)
                .filter_map(|a| a.desktop.clone().map(|d| (a.id, d)))
                .collect()
        };
        let lost: Vec<u64> = held
            .into_iter()
            .filter(|(_, d)| !self.desktop_fresh(d))
            .map(|(id, _)| id)
            .collect();
        if lost.is_empty() {
            return;
        }
        let last_contact: HashMap<String, Instant> = {
            let d = self.desktop.lock().unwrap();
            d.desktops
                .iter()
                .map(|(k, s)| (k.clone(), s.last))
                .collect()
        };
        let mut inner = self.inner.lock().unwrap();
        let mut marks = Vec::new();
        for a in inner
            .active
            .iter_mut()
            .filter(|a| lost.contains(&a.id) && a.phase == Phase::Held)
        {
            a.lost = true;
            let since = a
                .desktop
                .as_deref()
                .and_then(|d| last_contact.get(d).copied());
            marks.push(Mark {
                name: a.entry.name.clone(),
                reason: "desktop_lost",
                failure: None,
                since,
            });
        }
        inner.marks.extend(marks);
    }
    /// [`ensure_watchdog_started`] for this host's records, noting where a
    /// helper it started runs (lane c8b: a helper left in this process's
    /// job is a standing notice, never silent).
    fn ensure_watchdog_noting(&self) -> Result<()> {
        let started = ensure_watchdog_started(&self.config.watchdog, &self.config.records)?;
        if let Some(start) = started {
            self.note_watchdog(start);
        }
        Ok(())
    }
    /// Where the last helper was started.
    pub(crate) fn note_watchdog(&self, start: WatchdogStart) {
        self.inner.lock().unwrap().watchdog_in_job = start == WatchdogStart::InJob;
    }
    /// While this process has hold records, a helper runs (one that was
    /// killed is replaced within a few seconds).
    fn keep_watchdog(&self) {
        {
            let mut inner = self.inner.lock().unwrap();
            if inner
                .watchdog_checked
                .is_some_and(|t| t.elapsed() < Duration::from_secs(5))
            {
                return;
            }
            inner.watchdog_checked = Some(Instant::now());
        }
        if self.watchdog_mode() == WatchdogMode::Helper && !self.config.watchdog.is_empty() {
            let _ = self.ensure_watchdog_noting();
        }
        self.note_timer();
    }
    /// Takes the due retries (`force`: those of `name`, now, as Retry asks).
    fn take_retries(&self, force: bool, name: Option<&str>) -> Vec<Work> {
        let now = Instant::now();
        let mut work = Vec::new();
        let mut inner = self.inner.lock().unwrap();
        for a in inner.active.iter_mut() {
            let due = if force {
                a.phase == Phase::Failing && name.is_none_or(|n| n == a.entry.name)
            } else {
                a.phase == Phase::Failing
                    && a.retries_left > 0
                    && a.next_retry.is_some_and(|t| t <= now)
            };
            if due {
                a.phase = Phase::Releasing;
                a.retrying = true;
                work.push(Work {
                    id: a.id,
                    entry: a.entry.clone(),
                    lease: a.lease.take(),
                    desktop: a.desktop.clone(),
                });
            }
        }
        work
    }
    /// Runs the retries taken; the names still failing.
    fn run_retries(&self, work: Vec<Work>, force: bool) -> Vec<String> {
        let mut failed = Vec::new();
        for Work {
            id,
            entry,
            mut lease,
            desktop,
        } in work
        {
            let result = self.release_one(&entry, &mut lease, desktop.as_deref());
            let mut inner = self.inner.lock().unwrap();
            let every = self.config.retry_every;
            let Some(a) = inner.active.iter_mut().find(|a| a.id == id) else {
                continue;
            };
            a.lease = lease;
            a.retrying = false;
            match result {
                Ok(Freed::Unknown) => {
                    a.phase = Phase::Released;
                    a.ended = Some(Ended::DesktopLost);
                    let (entry, desktop) = (a.entry.clone(), a.desktop.clone());
                    if !a.dismissed {
                        Self::note_unknown(&mut inner, &entry, desktop);
                    }
                }
                Ok(freed) => {
                    a.phase = Phase::Released;
                    a.released_at = Some(unix_ms());
                    if matches!(freed, Freed::Watchdog) {
                        a.ended = Some(Ended::Watchdog);
                    }
                    let n = a.entry.name.clone();
                    inner.alerts.retain(|al| al.name != n);
                }
                Err(why) => {
                    a.phase = Phase::Failing;
                    a.release_failure = Some(why.clone());
                    if !force {
                        a.retries_left = a.retries_left.saturating_sub(1);
                    }
                    a.next_retry = Some(Instant::now() + every);
                    let exhausted = a.retries_left == 0;
                    let n = a.entry.name.clone();
                    if exhausted || force {
                        failed.push(n.clone());
                        let message = format!("{n} could not be released: {why}");
                        match inner.alerts.iter_mut().find(|al| al.name == n) {
                            Some(al) => al.message = message,
                            None => inner.alerts.push(Alert::failed(n, message)),
                        }
                    }
                }
            }
        }
        failed
    }
    /// Runs the due retries (`force`: those of `name`, now, as Retry asks).
    fn retry_due(&self, force: bool, name: Option<&str>) -> Vec<String> {
        let work = self.take_retries(force, name);
        self.run_retries(work, force)
    }

    // ----- the capture's sequence -----

    /// Step 3: applies every enabled hold that applies at `shutter_s` (the
    /// longest shutter the run uses), in order, and journals each. On a
    /// `stop` failure releases what was applied and says why the capture
    /// does not start.
    pub fn begin(&self, shutter_s: Option<f64>, log: &mut Journal) -> Result<Begun> {
        self.begin_run(shutter_s, false, log, &|| false)
    }
    /// [`Holds::begin`], whose wait for a stand being applied ends at once
    /// when `stopped` says so (the capture's Stop; sixteenth reading, d).
    pub fn begin_cancellable(
        &self,
        shutter_s: Option<f64>,
        log: &mut Journal,
        stopped: &dyn Fn() -> bool,
    ) -> Result<Begun> {
        self.begin_run(shutter_s, false, log, stopped)
    }
    /// [`Holds::begin`] for retakes or a pass after a capture: every frame
    /// that ends up in a stack is taken under its holds (R3). Its summary
    /// says `followup`.
    pub fn begin_followup(&self, shutter_s: Option<f64>, log: &mut Journal) -> Result<Begun> {
        self.begin_run(shutter_s, true, log, &|| false)
    }
    fn begin_run(
        &self,
        shutter_s: Option<f64>,
        followup: bool,
        log: &mut Journal,
        stopped: &dyn Fn() -> bool,
    ) -> Result<Begun> {
        let refused = |why: &str| {
            Ok(Begun {
                refused: Some(why.to_owned()),
                ..Begun::default()
            })
        };
        // Fifteenth reading: a stand still being applied (it confirms its
        // holds first, which may run a check) is waited for, up to a minute,
        // rather than refused: a start right after a stand is the normal way.
        let wait = self.inner.lock().unwrap().stand_wait;
        let until = Instant::now() + wait;
        while self.inner.lock().unwrap().standing_applying && Instant::now() < until {
            // Sixteenth reading (d): Stop ends the wait at once.
            if stopped() {
                return refused(
                    "Stopped while a stand's holds were still going on; nothing was started",
                );
            }
            thread::sleep(Duration::from_millis(50));
        }
        // Session-hold round 2 (the root's decision 4; review case C: Starts
        // pressed as a kept hold's time ended were refused, "...still applied
        // or coming off"): a release under way (a kept hold's time, Release
        // now, a cap) is waited for, then the hold goes on afresh with its full
        // settle. Stop ends the wait; a release still running at the end of it
        // refuses the Start in words that say what to do.
        while let Some(name) = self.releasing_name()
            && Instant::now() < until
        {
            if stopped() {
                return refused(&format!(
                    "Stopped while {name} was being given back; nothing was started"
                ));
            }
            thread::sleep(Duration::from_millis(50));
        }
        if let Some(name) = self.releasing_name() {
            return refused(&format!(
                "{name} is being given back now; press Start again in a few seconds (it then settles in full)"
            ));
        }
        // Lane session-hold: no kept hold is released by its time while this
        // Start confirms, takes over or releases the standing holds.
        self.inner.lock().unwrap().beginning = true;
        let _beginning = Beginning(&self.inner);
        // Fifteenth reading (the review, by reading): the refusals below come
        // first, so a start that is refused has confirmed, released or
        // re-applied no standing hold; they are checked again under the lock.
        {
            let inner = self.inner.lock().unwrap();
            if inner.testing() {
                return Ok(Begun {
                    refused: Some(
                        "A hold is being tested; start again when its test is done".into(),
                    ),
                    ..Begun::default()
                });
            }
            // Sixteenth reading (d): refusals in plain words, not errors
            // (an error here faulted the worker, and the owner had to
            // reconnect).
            if inner.standing_applying {
                return refused(
                    "A stand is still being applied: its holds are going on; start again when they are on",
                );
            }
            if let Some(why) = Self::busy_words(&inner) {
                return refused(&why);
            }
        }
        self.inner.lock().unwrap().reapplying.clear();
        // Tenth reading (MEASURED: a capture begun 3 s after a standing
        // hold's desktop was killed took that hold over, and shot 46 planes
        // unheld and unmarked): a standing hold is taken over only when its
        // holder confirms it now; else it is lost and put on again.
        let standing: Vec<String> = self
            .inner
            .lock()
            .unwrap()
            .active
            .iter()
            .filter(|a| a.standing && !a.lost && a.phase == Phase::Held)
            .map(|a| a.entry.name.clone())
            .collect();
        for name in standing {
            self.confirm_standing(&name);
        }
        let (list, error, next) = {
            let mut inner = self.inner.lock().unwrap();
            // A test applies and releases the same holds: the capture waits
            // for it rather than have its hold undone by the test's release.
            if inner.testing() {
                return Ok(Begun {
                    refused: Some(
                        "A hold is being tested; start again when its test is done".into(),
                    ),
                    ..Begun::default()
                });
            }
            let mut next = std::mem::take(&mut inner.next);
            if !next.valid() {
                next.confirmed.clear();
            }
            if inner.standing_applying {
                return refused(
                    "A stand is still being applied: its holds are going on; start again when they are on",
                );
            }
            if let Some(why) = Self::busy_words(&inner) {
                return refused(&why);
            }
            // Rig (candidate 3): a lost standing hold is not taken over.
            let names: Vec<String> = inner.active.iter().map(|a| a.entry.name.clone()).collect();
            Self::supersede_lost(&mut inner, &names);
            inner.active.retain(|a| {
                a.phase == Phase::Failing || a.retrying || (a.standing && a.phase == Phase::Held)
            });
            inner.marks.clear();
            inner.marked.clear();
            inner.shots.clear();
            inner.followup = followup;
            inner.run += 1;
            inner.starting = true;
            let (list, error) = Self::effective(&mut inner, &self.config.settings);
            (list, error, next)
        };
        // Lane c8b (step 8): holds a calibration applied and kept through
        // its review are taken over, not applied again; the rest go now.
        let adopt: Vec<String> = list
            .iter()
            .filter(|(h, on)| *on && h.when.applies(shutter_s))
            .map(|(h, _)| h.name.clone())
            .collect();
        let leftover = self.take_release(Ended::ByHand, |a| {
            a.standing && !adopt.contains(&a.entry.name)
        });
        self.finish_release(Ended::ByHand, leftover);
        let begun = self.apply_all(list, error, &next, shutter_s, log);
        self.inner.lock().unwrap().starting = false;
        begun
    }
    /// [`Holds::begin`]'s applying, in order, with `starting` set.
    fn apply_all(
        &self,
        list: Vec<(HoldEntry, bool)>,
        error: Option<String>,
        next: &NextStart,
        shutter_s: Option<f64>,
        log: &mut Journal,
    ) -> Result<Begun> {
        if let Some(e) = error {
            log.record("holds_unreadable", json!({"error": e}))?;
            return Ok(Begun {
                refused: Some(format!("The holds settings cannot be read: {e}")),
                ..Begun::default()
            });
        }
        let applicable: Vec<HoldEntry> = list
            .into_iter()
            .filter(|(h, on)| *on && h.when.applies(shutter_s))
            .map(|(h, _)| h)
            .collect();
        let mut begun = Begun::default();
        for entry in applicable {
            if let Some((held_at, settle_until, outcome, kept)) = self.adopt(&entry.name) {
                // Held already (standing): no reminder to put it back.
                self.forget_reminder(&entry.name);
                let mut data = json!({
                    "name": entry.name, "route": entry.route.name(), "held_at_unix_ms": held_at,
                    "outcome": outcome, "on_fail": entry.on_fail, "adopted": true,
                });
                if entry.route == RouteKind::Command {
                    data["on"] = json!(entry.on);
                }
                // Session-hold round 2 (the review's case 1, its patch read
                // again): a settle raised in the settings since the hold went
                // on counts from its hold-on too (MEASURED by the review: raised
                // from 6 s to 40 s while kept, the next stack shot 8 s after the
                // hold went on). A settle lowered or set to 0 meanwhile keeps
                // the longer one: the later of the two ends is waited.
                let settle_until = Self::settle_end(held_at, settle_until, &entry);
                let left = settle_until.map_or(0, |u| u.saturating_sub(unix_ms()));
                // Lane session-hold: kept from the stack before (not from a
                // calibration), with the settle it still had.
                if kept {
                    data["kept_from_stack"] = json!(true);
                    data["settle_left_s"] = json!(left.div_ceil(1000));
                }
                log.record("hold_applied", data)?;
                begun.settle = begun.settle.max(Duration::from_millis(left));
                begun.names.push(entry.name.clone());
                continue;
            }
            let held_at = unix_ms();
            // R4: one live record per hold. An earlier release still owed
            // fails this hold by its `on_fail`; nothing is run.
            let pending = self.inner.lock().unwrap().release_pending(&entry.name);
            let Applied {
                outcome,
                failure,
                lease,
                desktop,
            } = if pending {
                Applied::failed(
                    "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry",
                )
            } else {
                self.apply(&entry, next)
            };
            let mut data = json!({
                "name": entry.name, "route": entry.route.name(), "held_at_unix_ms": held_at,
                "outcome": outcome, "on_fail": entry.on_fail,
            });
            if entry.route == RouteKind::Command {
                data["on"] = json!(entry.on);
            }
            if let Some(f) = &failure {
                data["failure"] = json!(f);
            }
            log.record("hold_applied", data)?;
            let failed = outcome == "failed";
            let applied = lease.is_some() || desktop.is_some();
            // Thirteenth reading: held again because its check did not answer,
            // and that failed: said plainly (the stack is marked by the failed
            // hold, and the start goes by its failure setting).
            let reapplied = {
                let mut inner = self.inner.lock().unwrap();
                let was = inner.reapplying.contains(&entry.name);
                inner.reapplying.retain(|n| *n != entry.name);
                was
            };
            if failed && reapplied && entry.on_fail == OnFail::Continue {
                let name = entry.name.clone();
                let mut inner = self.inner.lock().unwrap();
                inner.alerts.retain(|al| !(al.info && al.name == name));
                inner.alerts.push(Alert {
                    message: format!(
                        "{name}: its check did not answer when this capture started, and holding it again failed, so the stack is not called held by it. Check {name} by hand."
                    ),
                    name,
                    unknown: false,
                    entry: None,
                    desktop: None,
                    stacked: false,
                    info: true,
                });
            }
            let confirmed = reapplied && outcome == "held";
            if !failed {
                // Applied again: "you can put it back now" no longer holds
                // (acceptance lane: the reminder stood through the next
                // capture). A hold that failed was not applied: it stays.
                self.forget_reminder(&entry.name);
            }
            let cap = Duration::from_secs(u64::from(entry.max_minutes) * 60);
            let active = Active {
                id: 0,
                cap_at: Instant::now() + cap,
                cap_unix_ms: held_at + cap.as_millis() as u64,
                entry: entry.clone(),
                lease,
                phase: Phase::Held,
                outcome,
                failure: failure.clone(),
                held_at,
                settled_at: None,
                released_at: None,
                ended: None,
                release_failure: None,
                retries_left: 0,
                next_retry: None,
                test: false,
                desktop,
                lost: false,
                dismissed: false,
                release_run: false,
                retrying: false,
                run: 0,
                standing: false,
                settle_until: None,
                kept_until: None,
                kept_until_unix_ms: None,
                claimed: false,
            };
            {
                let mut inner = self.inner.lock().unwrap();
                inner.ids += 1;
                let mut active = active;
                active.id = inner.ids;
                active.run = inner.run;
                inner.active.push(active);
                if confirmed {
                    inner.settle_release_run(&entry.name);
                }
                inner.mark_over_last();
                if failed && !applied && entry.route != RouteKind::Ask {
                    // Nothing was put into a quiet state: nothing to release.
                    let a = inner.active.last_mut().unwrap();
                    a.phase = Phase::Released;
                    a.released_at = Some(unix_ms());
                    a.ended = Some(Ended::CaptureEnd);
                }
                if failed && entry.route == RouteKind::Ask {
                    let a = inner.active.last_mut().unwrap();
                    a.phase = Phase::Released;
                }
            }
            if failed && entry.on_fail == OnFail::Stop {
                begun.refused = Some(format!(
                    "{}: {}; the capture did not start",
                    entry.name,
                    failure.unwrap_or_default()
                ));
                break;
            }
            if failed {
                log.record(
                    "hold_marked",
                    json!({"name": entry.name, "from_plane": 1, "reason": "failed"}),
                )?;
                self.inner.lock().unwrap().marked.push(entry.name.clone());
            } else {
                begun.settle = begun
                    .settle
                    .max(Duration::from_secs(u64::from(entry.settle_s)));
                begun.names.push(entry.name.clone());
            }
        }
        if begun.refused.is_none() {
            // Sixteenth reading: a hold whose check could not say whether it
            // held (outcome "unknown"): one plain notice, as the capture goes
            // on with it (its row and the journal say so too).
            {
                let mut inner = self.inner.lock().unwrap();
                let run = inner.run;
                let unknown: Vec<String> = inner
                    .active
                    .iter()
                    .filter(|a| {
                        a.run == run && !a.test && a.phase == Phase::Held && a.outcome == "unknown"
                    })
                    .map(|a| a.entry.name.clone())
                    .collect();
                for name in unknown {
                    inner.alerts.retain(|al| !(al.info && al.name == name));
                    inner.alerts.push(Alert {
                        message: format!(
                            "{name}: its check could not say whether it held when this capture started, so the stack is not called held by it. Check {name} by hand."
                        ),
                        name,
                        unknown: false,
                        entry: None,
                        desktop: None,
                        stacked: false,
                        info: true,
                    });
                }
            }
            // Review of hold-state (rig night 3): a hold put on over one never
            // confirmed put back (its desktop lost) can be undone under the
            // capture at any moment by that desktop's own watchdog, with no
            // sign here (MEASURED: dismiss-kill, a stack shot partly unheld,
            // unmarked). Since an unknown state no longer refuses the next
            // hold, every such capture is marked from its first shot.
            let over: Vec<String> = {
                let inner = self.inner.lock().unwrap();
                begun
                    .names
                    .iter()
                    .filter(|n| inner.over.iter().any(|(_, e)| e.name == **n))
                    .cloned()
                    .collect()
            };
            for name in over {
                log.record(
                    "hold_marked",
                    json!({"name": name, "from_plane": 1, "reason": "over_unsettled"}),
                )?;
                self.inner.lock().unwrap().marked.push(name);
            }
        }
        if begun.refused.is_some() {
            self.end(log)?;
            begun.settle = Duration::ZERO;
            begun.names.clear();
        }
        Ok(begun)
    }
    /// The settle wait is over: journalled with the time.
    pub fn settled(&self, log: &mut Journal) -> Result<()> {
        let now = unix_ms();
        let names: Vec<String> = {
            let mut inner = self.inner.lock().unwrap();
            inner
                .active
                .iter_mut()
                .filter(|a| !a.test && a.phase == Phase::Held)
                .map(|a| {
                    a.settled_at = Some(now);
                    a.entry.name.clone()
                })
                .collect()
        };
        if !names.is_empty() {
            log.record(
                "holds_settled",
                json!({"settled_at_unix_ms": now, "holds": names}),
            )?;
        }
        Ok(())
    }
    /// Holds released (or possibly released) since the last call: the
    /// stack is marked from the shot about to be recorded.
    pub fn take_marks(&self) -> Vec<Mark> {
        std::mem::take(&mut self.inner.lock().unwrap().marks)
    }
    /// Journals the marks before the record of a shot of `plane` (numbered
    /// from 1). Every shot whose record (`capture_complete` or
    /// `capture_buffered`) follows a hold's `hold_marked` event is not held
    /// by it; the run's summary then says `held: false`. The capture calls
    /// this after each group's exposure and before its record, so a release
    /// that began during the exposure marks that group, and plane, retake,
    /// highlight and sentinel groups alike are covered (R3).
    pub fn journal_marks(&self, plane: usize, log: &mut Journal) -> Result<()> {
        let shots = {
            let mut inner = self.inner.lock().unwrap();
            inner.shots.push((Instant::now(), plane));
            inner.shots.clone()
        };
        for m in self.take_marks() {
            // Tenth reading (MEASURED: planes 1 to 46 shot unheld, unmarked,
            // before the host noticed its desktop was gone): from the first
            // shot recorded after the hold may have stopped holding.
            let from = m
                .since
                .and_then(|t| {
                    shots
                        .iter()
                        .filter(|(at, _)| *at >= t)
                        .map(|(_, p)| *p)
                        .min()
                })
                .unwrap_or(plane)
                .min(plane);
            let mut data = json!({"name": m.name, "from_plane": from, "reason": m.reason});
            if let Some(f) = m.failure {
                data["failure"] = json!(f);
            }
            log.record("hold_marked", data)?;
            self.inner.lock().unwrap().marked.push(m.name);
        }
        Ok(())
    }
    /// Step 5: the capture ended (complete, stopped or failed): releases
    /// every hold still applied, in reverse order, and journals each with
    /// how it ended, then a summary. A failed release is retried in the
    /// background and becomes an alert.
    pub fn end(&self, log: &mut Journal) -> Result<()> {
        self.end_run(log, false)
    }
    /// Lane session-hold: [`Holds::end`], saying whether the run completed.
    /// A completed run keeps each eligible hold for the next Start (see
    /// [`Holds::keep_for_next`]) instead of releasing it: journalled
    /// `hold_kept`, it stands until its hold's own settle has passed again
    /// (never after its cap), and the clock then releases it. A run that did
    /// not complete (stopped, failed, refused) keeps nothing, and also
    /// releases any hold kept from an earlier stack: Stop gives everything
    /// back. A hold with no settle, no read-back or by hand is released as
    /// [`Holds::end`] releases it.
    pub fn end_complete(&self, log: &mut Journal, complete: bool) -> Result<()> {
        self.end_run(log, complete)
    }
    fn end_run(&self, log: &mut Journal, complete: bool) -> Result<()> {
        let run = {
            let mut inner = self.inner.lock().unwrap();
            // Lane capture-fixes (second reading of f5183c0c7): ticks kept
            // for a start are that start's; one that ends before `begin`
            // (stopped in its warm-up) gives them back to the ten minutes,
            // so the page no longer shows ticks a new Start would refuse.
            inner.next.admitted = None;
            inner.run
        };
        let kept = if complete {
            self.keep_for_next(run)
        } else {
            // Not completed: a hold kept from an earlier stack and not taken
            // over by this run is given back too.
            self.release_where(Ended::CaptureEnd, |a| a.standing && a.kept_until.is_some());
            Vec::new()
        };
        self.release_where(Ended::CaptureEnd, |a| {
            !a.test && a.run == run && !kept.contains(&a.id)
        });
        // A cap's or a "Release now" still running on its own thread: its
        // outcome belongs in this summary (each program has its timeout).
        let until = Instant::now() + Duration::from_secs(30 * 60);
        while Instant::now() < until
            && self
                .inner
                .lock()
                .unwrap()
                .active
                .iter()
                .any(|a| !a.test && a.run == run && !a.retrying && a.phase == Phase::Releasing)
        {
            thread::sleep(Duration::from_millis(20));
        }
        // Marks no shot followed: a release after the last exposure. Kept
        // in the journal; they do not unmark the shots.
        for m in self.take_marks() {
            log.record(
                "hold_marked",
                json!({"name": m.name, "from_plane": null, "reason": m.reason,
                    "after_last_shot": true}),
            )?;
        }
        let (records, summary, marked, followup) = {
            let mut inner = self.inner.lock().unwrap();
            let mut records = Vec::new();
            let mut summary = Vec::new();
            for a in inner.active.iter().filter(|a| !a.test && a.run == run) {
                let mut r = json!({
                    "name": a.entry.name, "route": a.entry.route.name(),
                    "held_at_unix_ms": a.held_at, "settled_at_unix_ms": a.settled_at,
                    "released_at_unix_ms": a.released_at, "ended": a.ended,
                    "outcome": a.outcome,
                });
                if let Some(f) = &a.failure {
                    r["failure"] = json!(f);
                }
                if let Some(f) = &a.release_failure {
                    r["release_failure"] = json!(f);
                }
                if a.phase == Phase::Failing {
                    r["retrying"] = json!(true);
                }
                // Lane session-hold: kept for the next Start, not released.
                let kept_now = a.phase == Phase::Held && kept.contains(&a.id);
                if kept_now {
                    r["kept"] = json!(true);
                }
                summary.push(r.clone());
                if kept_now {
                    r["kept_until_unix_ms"] = json!(a.kept_until_unix_ms);
                }
                records.push(r);
            }
            // Lane session-hold: a hold kept for the next Start stands now;
            // the clock releases it at its time.
            for a in inner
                .active
                .iter_mut()
                .filter(|a| a.phase == Phase::Held && kept.contains(&a.id))
            {
                a.standing = true;
            }
            // Successful captures' holds leave the list; failing ones stay
            // for their retries and alerts.
            inner.active.retain(|a| {
                a.test
                    || a.phase == Phase::Failing
                    || a.retrying
                    || (a.standing && a.phase == Phase::Held && a.kept_until.is_some())
            });
            // Reported once: a refused start ends here and then again in the
            // capture's own end (second review of c8a: the failed release and
            // the summary were journalled twice).
            for a in inner.active.iter_mut().filter(|a| !a.test) {
                a.run = 0;
            }
            let followup = std::mem::take(&mut inner.followup);
            (
                records,
                summary,
                std::mem::take(&mut inner.marked),
                followup,
            )
        };
        if summary.is_empty() {
            return Ok(());
        }
        for r in records {
            let event = if r.get("kept").is_some() {
                "hold_kept"
            } else if r.get("release_failure").is_some() {
                "hold_release_failed"
            } else {
                "hold_released"
            };
            log.record(event, r)?;
        }
        // Shot held: every hold applied and held from its settle through the
        // last shot (no shot recorded after a mark of it). A hold a watchdog
        // released was released at a time the host does not know.
        let held = summary.iter().all(|r| {
            r["outcome"] == "held"
                && r["ended"] != "watchdog"
                && !marked.iter().any(|n| r["name"] == n.as_str())
        });
        let mut data = json!({"held": held, "holds": summary});
        if followup {
            data["followup"] = json!(true);
        }
        log.record("holds", data)?;
        Ok(())
    }

    /// Takes over the standing hold `name` for the run being begun: its
    /// held time, the end of its settle, its outcome, and whether it was
    /// kept from the stack before (lane session-hold; its time to be kept
    /// ends here: the run owns it, and its end decides again).
    fn adopt(&self, name: &str) -> Option<(u64, Option<u64>, &'static str, bool)> {
        let mut inner = self.inner.lock().unwrap();
        let run = inner.run;
        let a = inner
            .active
            .iter_mut()
            .find(|a| a.standing && !a.lost && a.phase == Phase::Held && a.entry.name == name)?;
        a.standing = false;
        a.run = run;
        a.claimed = false;
        let kept = a.kept_until.take().is_some();
        a.kept_until_unix_ms = None;
        Some((a.held_at, a.settle_until, a.outcome, kept))
    }

    // ----- kept between the stacks of a session (lane session-hold) -----

    /// Which of run `run`'s holds a completed stack keeps for the next
    /// Start, and until when: each held and applied (outcome `held`), not
    /// marked in the run, not put on over an unsettled hold, its desktop not
    /// lost, with a settle above zero, not by hand, before its cap, and with
    /// a read-back the next Start can use: a host `command` with a `check`,
    /// an `outlet` (its plug is read), or an `on: desktop` command whose
    /// desktop says now that its record has a check. It is kept for its
    /// own `settle_s` from now, never after its cap: holding it that long
    /// holds the appliance no longer than releasing it and holding it again
    /// at the next Start would, and that Start saves the settle. Returns the
    /// holds kept (their `kept_until` set; they stand from the run's summary).
    fn keep_for_next(&self, run: u64) -> Vec<u64> {
        let now = Instant::now();
        let candidates: Vec<(u64, HoldEntry, Option<String>)> = {
            let mut inner = self.inner.lock().unwrap();
            // Only a hold the next Start would take: still listed and
            // enabled, its settings readable (a hold switched off or taken
            // off the list during the stack is released at its end).
            let (list, error) = Self::effective(&mut inner, &self.config.settings);
            if error.is_some() {
                return Vec::new();
            }
            let listed = |name: &str| list.iter().any(|(h, on)| *on && h.name == name);
            inner
                .active
                .iter()
                .filter(|a| {
                    let read_back = match a.entry.route {
                        RouteKind::Command if a.entry.on == Side::Desktop => a.desktop.is_some(),
                        RouteKind::Command => !a.entry.check.is_empty() && a.lease.is_some(),
                        RouteKind::Outlet => a.lease.is_some() && self.plugs.is_some(),
                        RouteKind::Ask => false,
                    };
                    !a.test
                        && a.run == run
                        && !a.standing
                        && a.phase == Phase::Held
                        && a.outcome == "held"
                        && !a.lost
                        && !a.dismissed
                        && a.entry.settle_s > 0
                        && a.cap_at > now
                        && read_back
                        && listed(&a.entry.name)
                        && !inner.marked.contains(&a.entry.name)
                        && !inner.over.iter().any(|(id, _)| *id == a.id)
                })
                .map(|a| (a.id, a.entry.clone(), a.desktop.clone()))
                .collect()
        };
        let mut kept = Vec::new();
        for (id, entry, desktop) in candidates {
            if let Some(d) = desktop {
                // Its record's check is the desktop's to say: asked now,
                // answered from its records (no program run).
                let (r, _) =
                    self.desktop_call_within(&entry, "alive", Some(&d), Some(CONFIRM_WAIT));
                if !(r.outcome == "held" && r.detail.as_deref() == Some("check")) {
                    continue;
                }
            }
            kept.push(id);
        }
        let mut inner = self.inner.lock().unwrap();
        let (now, now_ms) = (Instant::now(), unix_ms());
        kept.retain(|id| {
            let Some(a) = inner
                .active
                .iter_mut()
                .find(|a| a.id == *id && a.phase == Phase::Held && !a.lost)
            else {
                return false;
            };
            let linger = Duration::from_secs(u64::from(a.entry.settle_s));
            // Its settle began when it went on; a completed stack waited it.
            a.settle_until = a
                .settle_until
                .or(Some(a.held_at + u64::from(a.entry.settle_s) * 1000));
            a.kept_until = Some((now + linger).min(a.cap_at));
            a.kept_until_unix_ms = Some((now_ms + linger.as_millis() as u64).min(a.cap_unix_ms));
            true
        });
        kept
    }
    /// The kept holds whose time is up at `now`, taken for release (the
    /// clock passes `Instant::now()`; tests a later instant). None while a
    /// Start begins or a stand is applied: either takes or releases them, or
    /// ends, and the next tick takes them then.
    fn take_kept_due(&self, now: Instant) -> Vec<Work> {
        let mut inner = self.inner.lock().unwrap();
        if inner.beginning || inner.starting || inner.standing_applying {
            return Vec::new();
        }
        let mut work = Vec::new();
        for a in inner.active.iter_mut().rev() {
            // Session-hold round 2: one a Start has taken stays for it.
            if a.standing
                && !a.claimed
                && a.phase == Phase::Held
                && a.kept_until.is_some_and(|t| t <= now)
            {
                a.phase = Phase::Releasing;
                work.push(Work {
                    id: a.id,
                    entry: a.entry.clone(),
                    lease: a.lease.take(),
                    desktop: a.desktop.clone(),
                });
            }
        }
        work
    }
    /// Releases what [`Holds::take_kept_due`] took, here (tests).
    #[cfg(test)]
    pub(crate) fn release_kept_due(&self, now: Instant) {
        let work = self.take_kept_due(now);
        self.finish_release(Ended::BetweenStacks, work);
    }
    /// Session-hold round 2 (the root's decision 2; the review's question 3):
    /// a Start was pressed. Each hold kept from the stack before that this
    /// Start would take (enabled, its `when` met at `shutter_s`) is taken now:
    /// its time to be kept no longer releases it, so it stays through the
    /// Start's warm-ups and its holds take it over with no settle. Its cap
    /// (from its first hold-on) and Stop still release it; a Start that ends
    /// before its holds go on gives it back ([`Holds::unclaim`]). Returns the
    /// names taken.
    pub fn claim_kept(&self, shutter_s: Option<f64>) -> Vec<String> {
        let mut inner = self.inner.lock().unwrap();
        let (list, error) = Self::effective(&mut inner, &self.config.settings);
        if error.is_some() {
            return Vec::new();
        }
        let wanted: Vec<String> = list
            .into_iter()
            .filter(|(h, on)| *on && h.when.applies(shutter_s))
            .map(|(h, _)| h.name)
            .collect();
        let mut names = Vec::new();
        for a in inner.active.iter_mut().filter(|a| {
            a.standing
                && !a.lost
                && a.phase == Phase::Held
                && a.kept_until.is_some()
                && wanted.contains(&a.entry.name)
        }) {
            a.claimed = true;
            names.push(a.entry.name.clone());
        }
        names
    }
    /// The Start that took kept holds ([`Holds::claim_kept`]) has ended: any
    /// it took and did not take over (it was refused, stopped or failed
    /// before its holds went on) is given back now, in the background.
    pub fn unclaim(self: &Arc<Self>) {
        let work = self.take_release(Ended::CaptureEnd, |a| a.standing && a.claimed);
        if !work.is_empty() {
            self.in_background("capture-hold-release", move |h| {
                h.finish_release(Ended::CaptureEnd, work)
            });
        }
    }
    /// Session-hold round 2 (the root's decision 3): a kept hold whose hold is
    /// switched off, taken off the list, or whose definition changed (its
    /// route, programs, check, time limit or outlet) since it went on is
    /// released now, not at its time; the settings cannot be read: the same.
    /// A settle or cap changed meanwhile does not release it: the settle
    /// counts from its hold-on ([`Holds::settle_end`]), the cap is the one set
    /// when it went on. Not while a Start begins or a stand is applied (they
    /// take, release or refuse it; the next tick looks again).
    fn take_kept_changed(&self) -> Vec<Work> {
        let mut inner = self.inner.lock().unwrap();
        if inner.beginning || inner.starting || inner.standing_applying {
            return Vec::new();
        }
        if !inner
            .active
            .iter()
            .any(|a| a.standing && a.phase == Phase::Held && a.kept_until.is_some())
        {
            return Vec::new();
        }
        let (list, error) = Self::effective(&mut inner, &self.config.settings);
        let same = |was: &HoldEntry| {
            error.is_none()
                && list.iter().any(|(h, on)| {
                    *on && h.name == was.name
                        && h.route == was.route
                        && h.on == was.on
                        && h.hold == was.hold
                        && h.release == was.release
                        && h.check == was.check
                        && h.timeout_s == was.timeout_s
                        && h.outlet == was.outlet
                })
        };
        let mut work = Vec::new();
        for a in inner.active.iter_mut().rev() {
            if a.standing && a.phase == Phase::Held && a.kept_until.is_some() && !same(&a.entry) {
                a.phase = Phase::Releasing;
                work.push(Work {
                    id: a.id,
                    entry: a.entry.clone(),
                    lease: a.lease.take(),
                    desktop: a.desktop.clone(),
                });
            }
        }
        work
    }
    /// A hold kept for the next stack (standing and held, with its time).
    fn kept_row(a: &Active) -> bool {
        a.standing && a.phase == Phase::Held && a.kept_until.is_some()
    }
    /// Releases what [`Holds::take_kept_changed`] took, here (tests).
    #[cfg(test)]
    fn release_kept_changed(&self) {
        let work = self.take_kept_changed();
        self.finish_release(Ended::ByHand, work);
    }
    /// A capture that faulted after its end kept holds (its RAWs could not be
    /// saved): they are given back, in the background.
    pub fn give_back_kept(self: &Arc<Self>) {
        let work = self.take_release(Ended::CaptureEnd, |a| a.standing && a.kept_until.is_some());
        if !work.is_empty() {
            self.in_background("capture-hold-release", move |h| {
                h.finish_release(Ended::CaptureEnd, work)
            });
        }
    }
    /// The settle a Start would still wait for `entry` now: what is left of a
    /// kept hold's (it is taken over), else its own.
    fn settle_now(inner: &Inner, entry: &HoldEntry) -> u64 {
        let now = unix_ms();
        inner
            .active
            .iter()
            .find(|a| {
                a.standing
                    && !a.lost
                    && a.phase == Phase::Held
                    && a.kept_until.is_some()
                    && a.entry.name == entry.name
            })
            .map_or(u64::from(entry.settle_s), |a| {
                Self::settle_end(a.held_at, a.settle_until, entry)
                    .map_or(0, |u| u.saturating_sub(now).div_ceil(1000))
            })
    }
    /// Session-hold round 2: when a standing hold's settle ends (Unix ms),
    /// with the settle as the settings say now (`entry`): the later of the
    /// end it had and its hold-on plus that settle. Raised while it stood,
    /// the rest is waited; lowered or set to 0, the longer is kept.
    fn settle_end(held_at: u64, settle_until: Option<u64>, entry: &HoldEntry) -> Option<u64> {
        settle_until.max(Some(held_at + u64::from(entry.settle_s) * 1000))
    }

    // ----- standing holds (lane c8b, steps 6 and 8) -----

    /// Applies holds outside a capture and keeps them: for a calibration
    /// and its review (step 8: `names` empty, every enabled hold), or to
    /// measure one (step 6: its name). Applied in the background, in list
    /// order; the state shows each as it is held, with the end of its
    /// settle. Their caps still release them; the next capture takes them
    /// over ([`Holds::begin`]); [`Holds::release_standing`] releases them.
    /// A hold already standing is not applied again.
    pub fn stand(self: &Arc<Self>, names: &[String]) -> Result<()> {
        let list = {
            let mut inner = self.inner.lock().unwrap();
            ensure!(
                !inner.starting && !inner.testing() && !inner.standing_applying,
                "Holds are being applied or tested; try again when that is done"
            );
            ensure!(
                !inner
                    .active
                    .iter()
                    .any(|a| !a.standing && !a.test && a.phase == Phase::Held),
                "A capture's holds are applied"
            );
            let (list, error) = Self::effective(&mut inner, &self.config.settings);
            if let Some(e) = error {
                bail!("The holds settings cannot be read: {e}");
            }
            for n in names {
                ensure!(
                    list.iter().any(|(h, _)| h.name == *n),
                    "No hold is named {n:?}"
                );
            }
            let list: Vec<HoldEntry> = list
                .into_iter()
                .filter(|(h, on)| {
                    if names.is_empty() {
                        *on
                    } else {
                        names.contains(&h.name)
                    }
                })
                .map(|(h, _)| h)
                .collect();
            // A release still running would undo the hold applied now.
            if let Some(a) = inner.active.iter().find(|a| {
                a.phase == Phase::Releasing && list.iter().any(|h| h.name == a.entry.name)
            }) {
                bail!(
                    "{} is being released; apply it again when that is done",
                    a.entry.name
                );
            }
            let names: Vec<String> = list.iter().map(|h| h.name.clone()).collect();
            Self::supersede_lost(&mut inner, &names);
            // Held already, by a capture or a test: not applied twice. A
            // standing one is confirmed by its holder before it is skipped
            // ([`Holds::apply_standing`], tenth reading).
            let list: Vec<HoldEntry> =
                list.into_iter()
                    .filter(|h| {
                        !inner.active.iter().any(|a| {
                            a.entry.name == h.name && a.phase == Phase::Held && !a.standing
                        })
                    })
                    .collect();
            // Standing holds released earlier leave the list.
            inner
                .active
                .retain(|a| !(a.standing && a.phase == Phase::Released));
            if list.is_empty() {
                return Ok(());
            }
            inner.standing_applying = true;
            list
        };
        let me = self.clone();
        let started = thread::Builder::new()
            .name("capture-hold-stand".into())
            .spawn(move || me.apply_standing(list));
        if started.is_err() {
            self.inner.lock().unwrap().standing_applying = false;
            bail!("Could not start applying the holds");
        }
        Ok(())
    }
    /// Tenth reading of hold-state: whether the standing hold `name` (if any)
    /// is still on, on evidence fresh now. A desktop's hold: its desktop
    /// answers `confirm` within [`CONFIRM_WAIT`], running its `check` when it
    /// has one. A host `command` with a `check`: the check reads held. Other
    /// routes: the record. Returns true when there is no standing hold of
    /// that name or it is not confirmed (then it is ended lost, and the hold
    /// is to be put on again); false when it is confirmed on.
    fn confirm_standing(&self, name: &str) -> bool {
        let found = {
            let inner = self.inner.lock().unwrap();
            inner
                .active
                .iter()
                .find(|a| a.standing && !a.lost && a.phase == Phase::Held && a.entry.name == name)
                .map(|a| {
                    (
                        a.id,
                        a.entry.clone(),
                        a.desktop.clone(),
                        a.lease.as_ref().map(|l| l.record.clone()),
                        a.kept_until.is_some(),
                    )
                })
        };
        let Some((id, entry, desktop, record, kept)) = found else {
            return true;
        };
        // Lane session-hold: a hold kept after a stack is taken over only
        // when it is read back held now (the brief's point 5: if the product
        // cannot tell, it pays the settle). A host hold that is not is
        // released by its own program and put on again, with its settle.
        if kept && desktop.is_none() {
            let on = match record.as_ref().map(|r| &r.undo) {
                Some(Undo::Command {
                    check, timeout_s, ..
                }) if !check.is_empty() => {
                    let timeout = Duration::from_secs(u64::from(*timeout_s));
                    let token = record.as_ref().map(|r| r.token.as_str());
                    reading(&run_program(check, None, token, timeout)) == Reading::Held
                }
                Some(Undo::Outlet { plug, .. }) => self
                    .plugs
                    .as_ref()
                    .is_some_and(|s| matches!(s.read(plug), Ok(false))),
                _ => false,
            };
            if on {
                return false;
            }
            let work = self.take_release(Ended::ByHand, |a| a.id == id && a.phase == Phase::Held);
            self.finish_release(Ended::ByHand, work);
            return true;
        }
        let on = match (&desktop, &record) {
            (Some(d), _) => {
                // Eleventh reading: alive first, answered at once from the
                // desktop's own records (a dead holder is found in 3 s); then
                // its check, within that check's own time limit (MEASURED: a
                // living desktop whose check took 2.8 s was taken as lost).
                // Twelfth reading: both asked at once, so a quick check costs
                // one read of the host's state by the desktop, not two
                // (MEASURED by the review: +1.1 s with an instant check).
                let fresh = self.desktop_fresh(d);
                let asked = Instant::now();
                let (alive, confirm) = if fresh {
                    let confirm = self.desktop_send(&entry, "confirm", d);
                    let alive = self.desktop_send(&entry, "alive", d);
                    (self.desktop_wait(alive, CONFIRM_WAIT), Some(confirm))
                } else {
                    let (r, _) =
                        self.desktop_call_within(&entry, "alive", Some(d), Some(CONFIRM_WAIT));
                    (r, None)
                };
                let confirmed = |h: &Self| {
                    confirm.map(|c| {
                        h.desktop_wait(c, Duration::from_secs(u64::from(entry.timeout_s) * 2 + 15))
                    })
                };
                match alive.outcome.as_str() {
                    "held" if alive.detail.as_deref() == Some("check") => {
                        let changed = |h: &Self| h.end_changed(id, &entry, d, false);
                        let r = confirmed(self).unwrap_or(DesktopReply {
                            outcome: "failed".into(),
                            detail: None,
                        });
                        if r.outcome == "released" {
                            // Changed while held (by hand): that desktop lets
                            // its hold go, and the hold goes on again.
                            return changed(self);
                        }
                        if r.outcome != "held" {
                            // Thirteenth reading (the architect's answer):
                            // its check did not answer (or could not tell).
                            // Its desktop releases its record and the hold is
                            // put on again, with its full settle, by its own
                            // failure setting. If the old record cannot be
                            // released it is lost, and the new hold goes on
                            // over it.
                            self.progress(&format!(
                                "{}: its check did not answer; holding it again",
                                entry.name
                            ));
                            self.inner
                                .lock()
                                .unwrap()
                                .reapplying
                                .push(entry.name.clone());
                            return self.end_changed(id, &entry, d, true);
                        }
                        true
                    }
                    "held" => {
                        if let Some(c) = confirm {
                            // Not needed: no check. Withdrawn.
                            self.desktop.lock().unwrap().requests.retain(|r| r.id != c);
                        }
                        if kept {
                            // Lane session-hold: kept, and nothing can read
                            // it back now (no check in its record): released
                            // by its desktop and put on again, with its settle.
                            return self.end_changed(id, &entry, d, false);
                        }
                        true
                    }
                    "released" => {
                        // Alive, and holds nothing: its hold came off (its
                        // watchdog, or after losing this host). Gone, not lost.
                        if let Some(c) = confirm {
                            // Review of hold-state (ef3d8a050): withdrawn, or
                            // it stays listed and that desktop reads the hold
                            // as wanted for the life of this host.
                            self.desktop.lock().unwrap().requests.retain(|r| r.id != c);
                        }
                        let mut inner = self.inner.lock().unwrap();
                        if let Some(a) = inner
                            .active
                            .iter_mut()
                            .find(|a| a.id == id && a.phase == Phase::Held)
                        {
                            a.phase = Phase::Released;
                            a.ended = Some(Ended::Watchdog);
                            a.released_at = Some(unix_ms());
                        }
                        return true;
                    }
                    _ => {
                        // No answer: that desktop is not taken as connected
                        // until it calls again, so the hold goes on through
                        // another. Kept as silent, so a hold that then finds
                        // no desktop says so truly (twelfth reading).
                        let mut link = self.desktop.lock().unwrap();
                        if let Some(c) = confirm {
                            link.requests.retain(|r| r.id != c);
                        }
                        if let Some(seen) = link.desktops.remove(d.as_str()) {
                            // Thirteenth reading: whether it still called
                            // while it did not answer (stalled), or not.
                            let calling = seen.last > asked;
                            link.silent
                                .insert(d.clone(), (seen.names, Instant::now(), calling));
                        }
                        false
                    }
                }
            }
            (None, Some(record)) => match &record.undo {
                Undo::Command {
                    check, timeout_s, ..
                } if !check.is_empty() => {
                    let timeout = Duration::from_secs(u64::from(*timeout_s));
                    reading(&run_program(check, None, Some(&record.token), timeout))
                        == Reading::Held
                }
                _ => true,
            },
            (None, None) => true,
        };
        if on {
            return false;
        }
        let mut inner = self.inner.lock().unwrap();
        if let Some(a) = inner
            .active
            .iter_mut()
            .find(|a| a.id == id && a.phase == Phase::Held)
        {
            a.lost = true;
        }
        Self::supersede_lost(&mut inner, &[name.to_owned()]);
        true
    }
    /// Eleventh reading: a standing hold whose living holder's check reads
    /// released (the appliance was changed by hand while it was held). That
    /// desktop releases its record (its release puts back what it found,
    /// which is what the hand set too, or near it), the hold ends by hand,
    /// and the caller puts it on again: a stand or a capture holds it anew.
    /// Nothing else is told: it is journalled by the new hold.
    fn end_changed(&self, id: u64, entry: &HoldEntry, desktop: &str, unchecked: bool) -> bool {
        // Fifteenth reading: with a silent check, its release is not checked
        // (it would wait the check's whole limit again).
        let action = if unchecked {
            "release_unchecked"
        } else {
            "release"
        };
        let (r, _) = self.desktop_call(entry, action, Some(desktop));
        let mut inner = self.inner.lock().unwrap();
        let Some(a) = inner
            .active
            .iter_mut()
            .find(|a| a.id == id && a.phase == Phase::Held)
        else {
            return true;
        };
        if r.outcome == "release_run" {
            // Sixteenth reading: its release ran without a check (after a
            // silent one); nothing confirmed it. Ended, but unsettled: the
            // hold put on again is put on over it, and the owner is told at
            // its end unless a check settles it (a broken release would
            // otherwise leave the appliance held, untold).
            a.phase = Phase::Released;
            a.ended = Some(Ended::ByHand);
            a.released_at = Some(unix_ms());
            let entry = a.entry.clone();
            inner.unsettle(&entry, desktop);
            if let Some(u) = inner
                .unsettled
                .iter_mut()
                .find(|u| u.name == entry.name && u.desktop == desktop)
            {
                u.any = true;
            }
        } else if matches!(r.outcome.as_str(), "released" | "unknown") {
            a.phase = Phase::Released;
            a.ended = Some(Ended::ByHand);
            a.released_at = Some(unix_ms());
        } else {
            // Fifteenth reading (the review, MEASURED): its release failed,
            // its desktop connected. An ordinary failing release: retried,
            // then a notice with Retry; the hold is not put on again over it
            // (it reads "its earlier release has not succeeded yet"). Before,
            // it read as a lost desktop.
            a.phase = Phase::Failing;
            a.ended = Some(Ended::ByHand);
            a.release_failure = Some(
                r.detail
                    .unwrap_or_else(|| "the desktop could not release it".into()),
            );
            a.retries_left = self.config.retries;
            a.next_retry = Some(Instant::now() + self.config.retry_every);
            let name = a.entry.name.clone();
            inner.reapplying.retain(|n| *n != name);
        }
        true
    }
    /// Fifteenth reading (rig trap): a standing hold released (or refused)
    /// leaves the list 10 minutes after it ended, so the screen shows the
    /// release for a while and nothing lists it for ever. Kept: a hold whose
    /// state is unknown (its desktop lost, unconfirmed), which has its
    /// notice.
    fn drop_released_standing(&self) {
        self.drop_released_standing_at(unix_ms());
    }
    /// [`Holds::drop_released_standing`] by the clock `now` (Unix ms): gone
    /// at 10 minutes after it ended.
    pub(crate) fn drop_released_standing_at(&self, now: u64) {
        self.inner.lock().unwrap().active.retain(|a| {
            !(a.standing
                && a.phase == Phase::Released
                && a.released_at
                    .or(Some(a.held_at))
                    .is_some_and(|t| now.saturating_sub(t) >= 10 * 60 * 1000)
                && !(a.ended == Some(Ended::DesktopLost) && a.released_at.is_none()))
        });
    }
    /// Thirteenth reading: where a start's progress is said (the capture's
    /// message), when one is attached.
    pub fn set_progress(&self, say: Progress) {
        *self.progress.lock().unwrap() = Some(say);
    }
    fn progress(&self, words: &str) {
        if let Some(say) = self.progress.lock().unwrap().as_ref() {
            say(words);
        }
    }
    /// The standing holds a start will confirm with their holders first.
    pub fn standing_names(&self) -> Vec<String> {
        self.inner
            .lock()
            .unwrap()
            .active
            .iter()
            .filter(|a| a.standing && !a.lost && a.phase == Phase::Held)
            .map(|a| a.entry.name.clone())
            .collect()
    }
    /// Rig (candidate 3): a standing hold whose desktop was lost is not
    /// "held already": nothing here knows whether it is on. It ends as
    /// `desktop_lost` (unsettled, with its notice), and the hold asked for
    /// now is put on over it, by the rule for a hold over an unsettled one
    /// (MEASURED: a stand over it was accepted and ran nothing, the heater
    /// on, the host showing "unknown").
    fn supersede_lost(inner: &mut Inner, names: &[String]) {
        let lost: Vec<(HoldEntry, Option<String>)> = inner
            .active
            .iter_mut()
            .filter(|a| {
                a.standing && a.lost && a.phase == Phase::Held && names.contains(&a.entry.name)
            })
            .map(|a| {
                a.phase = Phase::Released;
                a.ended = Some(Ended::DesktopLost);
                (a.entry.clone(), a.desktop.clone())
            })
            .collect();
        for (entry, desktop) in lost {
            Self::note_unknown(inner, &entry, desktop);
        }
    }
    /// A hold applied again: its reminder to put it back goes.
    fn forget_reminder(&self, name: &str) {
        self.inner.lock().unwrap().reminders.retain(|n| n != name);
    }
    fn apply_standing(&self, list: Vec<HoldEntry>) {
        let next = self.inner.lock().unwrap().next.clone();
        for entry in list {
            // Tenth reading: standing already, and its holder confirms it now:
            // not applied twice. Else it is lost, and the hold goes on over
            // it (MEASURED: a stand 3 s after its desktop was killed was
            // accepted and ran nothing).
            if !self.confirm_standing(&entry.name) {
                // Lane session-hold: a hold kept after a stack, now stood for
                // a calibration or a measure: theirs from now (no longer
                // released at the end of its time to be kept).
                let mut inner = self.inner.lock().unwrap();
                for a in inner
                    .active
                    .iter_mut()
                    .filter(|a| a.standing && a.phase == Phase::Held && a.entry.name == entry.name)
                {
                    a.kept_until = None;
                    a.kept_until_unix_ms = None;
                    a.claimed = false;
                }
                continue;
            }
            let pending = self.inner.lock().unwrap().release_pending(&entry.name);
            let held_at = unix_ms();
            let Applied {
                outcome,
                failure,
                lease,
                desktop,
            } = if pending {
                Applied::failed(
                    "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry",
                )
            } else {
                self.apply(&entry, &next)
            };
            let applied = lease.is_some() || desktop.is_some();
            let failed = outcome == "failed";
            if !failed {
                // Applied again: its reminder goes (not when it failed).
                self.forget_reminder(&entry.name);
            }
            let cap = Duration::from_secs(u64::from(entry.max_minutes) * 60);
            let mut inner = self.inner.lock().unwrap();
            if inner.reapplying.contains(&entry.name) && outcome == "held" {
                inner.settle_release_run(&entry.name);
            }
            inner.reapplying.retain(|n| *n != entry.name);
            inner.ids += 1;
            let id = inner.ids;
            inner.active.push(Active {
                id,
                cap_at: Instant::now() + cap,
                // Rig night 3: a hold refused before anything ran has no cap
                // to show ("until 04:01" read as a hold still on).
                cap_unix_ms: if applied {
                    held_at + cap.as_millis() as u64
                } else {
                    0
                },
                entry: entry.clone(),
                lease,
                phase: if failed && !applied {
                    Phase::Released
                } else {
                    Phase::Held
                },
                outcome,
                failure,
                held_at,
                settled_at: None,
                released_at: None,
                ended: None,
                release_failure: None,
                retries_left: 0,
                next_retry: None,
                test: false,
                desktop,
                lost: false,
                dismissed: false,
                release_run: false,
                retrying: false,
                run: 0,
                standing: true,
                settle_until: Some(held_at + u64::from(entry.settle_s) * 1000),
                kept_until: None,
                kept_until_unix_ms: None,
                claimed: false,
            });
            inner.mark_over_last();
        }
        self.inner.lock().unwrap().standing_applying = false;
        // A hold that failed half-way is released now: a standing hold that
        // did not hold is of no use to the calibration or the measure.
        self.release_where(Ended::ByHand, |a| a.standing && a.outcome == "failed");
    }
    /// Releases every standing hold (leaving the Capture step, the end of a
    /// measure), in reverse order, in the background.
    pub fn release_standing(self: &Arc<Self>) -> Result<()> {
        // Tenth reading (MEASURED in the rule's window cases): asked while
        // standing holds were still being applied, it released nothing and
        // the hold being applied stayed on. Refused, so it is never accepted
        // and silent.
        ensure!(
            !self.inner.lock().unwrap().standing_applying,
            "Holds are being applied; release them when that is done"
        );
        let work = self.take_release(Ended::ByHand, |a| a.standing);
        if !work.is_empty() {
            self.in_background("capture-hold-release", move |h| {
                h.finish_release(Ended::ByHand, work)
            });
        }
        // Released standing holds leave the list once released; failing
        // ones stay for their retries and alerts. One refused before
        // anything ran leaves now (rig night 3: it stayed listed to its cap).
        self.inner.lock().unwrap().active.retain(|a| {
            !(a.standing
                && a.phase == Phase::Released
                && a.outcome == "failed"
                && a.lease.is_none()
                && a.desktop.is_none())
        });
        Ok(())
    }

    // ----- holds made in the UI (lane c8b) -----

    /// The rig's own outlets (the light's, the camera's): an `outlet` hold
    /// made in the UI may not name them.
    pub fn reserve_plugs(&self, ids: Vec<String>) {
        self.inner.lock().unwrap().reserved_plugs = ids;
    }
    /// Camera-safe: the plugs this host manages (the camera's, then the
    /// light's) and their LAN, switched off by a watchdog or the next start
    /// if this host dies while managed power is on ([`Holds::guard_power`]).
    pub fn manage_power_plugs(&self, plugs: Vec<Plug>, lan: String) {
        self.inner.lock().unwrap().power_plugs = Some((plugs, lan));
    }
    /// Camera-safe: with `on`, keeps a record ([`POWER_RECORD`]) that
    /// switches the managed plugs off once this process is gone (the
    /// watchdog helper or timer, and the next start's sweep); without, removes
    /// it. Nothing to do when no plugs are managed. A record already kept is
    /// kept.
    pub fn guard_power(&self, on: bool) -> Result<()> {
        let mut inner = self.inner.lock().unwrap();
        if !on {
            if let Some(lease) = inner.power_lease.take() {
                lease.remove();
            }
            return Ok(());
        }
        let Some((plugs, lan)) = inner.power_plugs.clone() else {
            return Ok(());
        };
        if inner.power_lease.as_ref().is_some_and(Lease::present) {
            return Ok(());
        }
        // A record a watchdog removed (it cannot while this process lives)
        // is written again.
        if let Some(stale) = inner.power_lease.take() {
            stale.remove();
        }
        inner.power_lease = Some(Lease::create_standing(
            &self.config.records,
            POWER_RECORD,
            Undo::PowerOff {
                plugs,
                lan,
                engaged: false,
            },
        )?);
        drop(inner);
        if self.watchdog_mode() == WatchdogMode::Helper
            && !self.config.watchdog.is_empty()
            && let Err(e) = self.ensure_watchdog_noting()
        {
            // No record without the helper that would act on it: managed
            // power stays as it was.
            if let Some(lease) = self.inner.lock().unwrap().power_lease.take() {
                lease.remove();
            }
            return Err(e);
        }
        Ok(())
    }
    /// Whether the managed-power record is kept now.
    /// The root's ruling (second review): marks this host's managed-power
    /// record answerable for the camera (`true`: the host powered or
    /// connected it) or not (it powered it off). Rewritten only on change.
    pub fn set_power_engaged(&self, engaged: bool) {
        let mut inner = self.inner.lock().unwrap();
        if let Some(lease) = inner.power_lease.as_mut()
            && let Undo::PowerOff { engaged: e, .. } = &mut lease.record.undo
            && *e != engaged
        {
            *e = engaged;
            let _ = write_record(&lease.dir, &lease.record);
        }
    }
    /// A clean stop: the record goes without being undone (the setting kept
    /// in the state folder is untouched). Not after a failed power-off: the
    /// record is then left for the watchdog.
    pub fn release_power_record(&self) {
        if let Some(lease) = self.inner.lock().unwrap().power_lease.take() {
            lease.remove();
        }
    }
    pub fn power_guarded(&self) -> bool {
        self.inner.lock().unwrap().power_lease.is_some()
    }
    /// What this start's sweep did with a managed-power record the previous
    /// run left, in words (`None`: there was none).
    pub fn power_at_start(&self) -> Option<String> {
        self.inner.lock().unwrap().power_at_start.clone()
    }
    /// Camera-safe (review finding 1): this run owes a dead run's cut.
    pub fn power_debt(&self) -> bool {
        self.debt.lock().unwrap().lease.is_some()
    }
    /// Whether a retry of the debt is due (and marks the next one).
    fn power_debt_due(&self) -> bool {
        let Ok(mut d) = self.debt.try_lock() else {
            return false;
        };
        if d.lease.is_none() || d.claimed || d.next.is_some_and(|t| Instant::now() < t) {
            return false;
        }
        d.next = Some(Instant::now() + self.config.retry_every);
        true
    }
    /// Retries the cut this run owes, unless a connect request is under way
    /// (it waits for none: a request that starts meanwhile waits for this).
    /// `true` when it was paid.
    pub fn pay_power_debt(&self) -> bool {
        let mut d = self.debt.lock().unwrap();
        if d.claimed {
            return false;
        }
        let Some(lease) = d.lease.as_ref() else {
            return false;
        };
        let result = undo_with(&lease.record, self.plugs.as_ref());
        match result {
            Ok(()) => {
                d.lease.take().unwrap().remove();
                drop(d);
                let mut inner = self.inner.lock().unwrap();
                inner.alerts.retain(|a| a.name != POWER_RECORD);
                eprintln!("{POWER_RECORD}: the dead run's cut was paid");
                true
            }
            Err(why) => {
                drop(d);
                if let Some(al) = self
                    .inner
                    .lock()
                    .unwrap()
                    .alerts
                    .iter_mut()
                    .find(|a| a.name == POWER_RECORD)
                {
                    al.message = restart_alert(POWER_RECORD, Some(&why));
                }
                false
            }
        }
    }
    /// A connect or power-on request begins: no retry of the debt runs until
    /// it ends (one in flight is waited for).
    pub fn camera_claim(&self) {
        self.debt.lock().unwrap().claimed = true;
    }
    /// The request ended; `taken_back`: it switched the camera on or
    /// connected it, and the debt is dropped.
    pub fn camera_claim_end(&self, taken_back: bool) {
        let mut d = self.debt.lock().unwrap();
        d.claimed = false;
        if taken_back {
            Self::drop_debt(&mut d, &self.inner);
        }
    }
    /// Managed power switched on by a request: the debt is dropped.
    pub fn drop_power_debt(&self) {
        let mut d = self.debt.lock().unwrap();
        Self::drop_debt(&mut d, &self.inner);
    }
    fn drop_debt(d: &mut PowerDebt, inner: &Mutex<Inner>) {
        if let Some(lease) = d.lease.take() {
            lease.remove();
            inner
                .lock()
                .unwrap()
                .alerts
                .retain(|a| a.name != POWER_RECORD);
        }
    }
    /// Adds or changes (`previous`: its name before) a hold made in the UI.
    /// Never a `command`; never a hold of the settings file; not while it
    /// is applied. An outlet must answer as itself on the capture LAN, and
    /// may not be one of the rig's own.
    pub fn define(&self, hold: UiHold, previous: Option<&str>) -> Result<()> {
        hold.validate()?;
        if hold.route == RouteKind::Outlet {
            let plug = hold
                .outlet
                .as_ref()
                .context("An outlet hold needs its outlet")?;
            ensure!(
                !self.inner.lock().unwrap().reserved_plugs.contains(&plug.id),
                "{} is one of the rig's own outlets (the light or the camera); a hold may not switch it",
                plug.id
            );
            let switch = self
                .plugs
                .as_ref()
                .context("Outlet holds need the capture LAN in the host's settings")?;
            switch
                .read(plug)
                .context("That outlet did not answer as itself on the capture LAN")?;
        }
        let mut inner = self.inner.lock().unwrap();
        Self::reload(&mut inner, &self.config.settings);
        ensure!(
            inner.ui_error.is_none(),
            "The holds made here cannot be read; fix or remove {}",
            ui_path(&self.config).display()
        );
        let file_names: Vec<String> = inner
            .loaded
            .file
            .holds
            .iter()
            .map(|h| h.name.clone())
            .collect();
        ensure!(
            !file_names.contains(&hold.name),
            "{} is defined in the settings file; choose another name",
            hold.name
        );
        let replaced = previous.unwrap_or(&hold.name).to_owned();
        if let Some(p) = previous {
            ensure!(
                inner.ui.holds.iter().any(|h| h.name == p),
                "No hold made here is named {p:?}"
            );
        }
        if let Some(a) = inner.active.iter().find(|a| {
            (a.entry.name == hold.name || a.entry.name == replaced)
                && matches!(a.phase, Phase::Held | Phase::Releasing | Phase::Failing)
        }) {
            // Session-hold round 2 (the review's words): a hold kept for the
            // next stack says how to free it now.
            if Self::kept_row(a) {
                bail!(
                    "{} is held for the next stack; press Release now to give it back, then change it",
                    a.entry.name
                );
            }
            bail!("{} is applied; change it when it is released", hold.name);
        }
        let mut ui = inner.ui.clone();
        ensure!(
            hold.name == replaced || !ui.holds.iter().any(|h| h.name == hold.name),
            "Two holds are named {:?}",
            hold.name
        );
        match ui.holds.iter().position(|h| h.name == replaced) {
            Some(i) => ui.holds[i] = hold.clone(),
            None => ui.holds.push(hold.clone()),
        }
        ensure!(file_names.len() + ui.holds.len() <= 16, "At most 16 holds");
        self.save_ui(&ui)?;
        inner.ui = ui;
        if replaced != hold.name {
            let mut o = inner.overrides.clone();
            for n in o.order.iter_mut().filter(|n| **n == replaced) {
                n.clone_from(&hold.name);
            }
            if let Some(on) = o.enabled.remove(&replaced) {
                o.enabled.insert(hold.name.clone(), on);
            }
            self.save_overrides(&o)?;
            inner.overrides = o;
        }
        Ok(())
    }
    /// Removes a hold made in the UI (not while it is applied).
    pub fn remove(&self, name: &str) -> Result<()> {
        let mut inner = self.inner.lock().unwrap();
        ensure!(
            inner.ui.holds.iter().any(|h| h.name == name),
            "No hold made here is named {name:?}; holds of the settings file are removed there"
        );
        if let Some(a) = inner.active.iter().find(|a| {
            a.entry.name == name
                && matches!(a.phase, Phase::Held | Phase::Releasing | Phase::Failing)
        }) {
            if Self::kept_row(a) {
                bail!(
                    "{name} is held for the next stack; press Release now to give it back, then remove it"
                );
            }
            bail!("{name} is applied; remove it when it is released");
        }
        let mut ui = inner.ui.clone();
        ui.holds.retain(|h| h.name != name);
        self.save_ui(&ui)?;
        inner.ui = ui;
        let mut o = inner.overrides.clone();
        o.order.retain(|n| n != name);
        o.enabled.remove(name);
        self.save_overrides(&o)?;
        inner.overrides = o;
        Ok(())
    }
    fn save_ui(&self, ui: &UiFile) -> Result<()> {
        let path = ui_path(&self.config);
        if let Some(parent) = path.parent() {
            std::fs::create_dir_all(parent)?;
        }
        crate::receiver::save_json(&path, ui).context("Keep the holds made here")
    }

    // ----- by hand -----

    /// "Release now": the capture carries on; the stack is marked from the
    /// shot under way or the next. The release runs in the background; the
    /// state shows it.
    pub fn release_now(self: &Arc<Self>, name: &str) -> Result<()> {
        self.held_by_name(name)?;
        let work = self.take_release(Ended::ByHand, |a| a.entry.name == name);
        self.in_background("capture-hold-release", move |h| {
            h.finish_release(Ended::ByHand, work)
        });
        Ok(())
    }
    fn held_by_name(&self, name: &str) -> Result<()> {
        let inner = self.inner.lock().unwrap();
        ensure!(
            inner
                .active
                .iter()
                .any(|a| a.entry.name == name && a.phase == Phase::Held),
            "{name} is not held"
        );
        Ok(())
    }
    fn failing_by_name(&self, name: &str) -> Result<()> {
        let inner = self.inner.lock().unwrap();
        ensure!(
            inner
                .active
                .iter()
                .any(|a| a.entry.name == name && (a.phase == Phase::Failing || a.retrying)),
            "{name} has no failed release"
        );
        Ok(())
    }
    /// Retry from a standing alert, in the background: the alert clears
    /// once the release succeeds.
    pub fn retry(self: &Arc<Self>, name: &str) -> Result<()> {
        if self.failing_by_name(name).is_err() {
            // An alert the start-up sweep raised (review of c8a): no hold of
            // this run is failing; its record is still on disk. Sweep again.
            ensure!(
                self.inner
                    .lock()
                    .unwrap()
                    .alerts
                    .iter()
                    .any(|a| a.name == name),
                "{name} has no failed release"
            );
            let me = self.clone();
            thread::Builder::new()
                .name("capture-hold-retry".into())
                .spawn(move || me.sweep_again())?;
            return Ok(());
        }
        let me = self.clone();
        let name = name.to_owned();
        thread::Builder::new()
            .name("capture-hold-retry".into())
            .spawn(move || {
                me.retry_due(true, Some(&name));
            })?;
        Ok(())
    }
    /// Retry of a start-up alert: the records a previous run left are swept
    /// again; an alert clears once its record is released.
    fn sweep_again(&self) {
        let swept = sweep(&self.config.records);
        let mut inner = self.inner.lock().unwrap();
        for s in swept {
            let failing = inner
                .active
                .iter()
                .any(|a| a.entry.name == s.name && a.phase == Phase::Failing);
            if s.released && !failing {
                inner.alerts.retain(|a| a.name != s.name);
            } else if let (false, Some(al)) = (
                s.released,
                inner.alerts.iter_mut().find(|a| a.name == s.name),
            ) {
                al.message = restart_alert(&s.name, s.failure.as_deref());
            }
        }
        // A record a watchdog released meanwhile is gone: its alert too
        // (else it would keep refusing the hold, R4).
        let left = record_names(&self.config.records);
        let failing: Vec<String> = inner
            .active
            .iter()
            .filter(|a| a.phase == Phase::Failing)
            .map(|a| a.entry.name.clone())
            .collect();
        inner
            .alerts
            .retain(|a| a.unknown || left.contains(&a.name) || failing.contains(&a.name));
    }
    /// The "You can put it back now" reminder was seen; or (lane
    /// hold-state) the owner dismisses a desktop hold's unknown state.
    pub fn dismiss(&self, name: &str) {
        let mut inner = self.inner.lock().unwrap();
        inner.reminders.retain(|n| n != name);
        inner
            .alerts
            .retain(|al| !((al.unknown || al.info) && al.name == name));
        // Fifth reading: a "may not be as it was" notice dismissed: the
        // owner has checked it. An unknown one dismissed is not settled: a
        // later hold over it is still told at its end.
        inner.unsettled.retain(|u| !(u.name == name && u.noticed));
        // Third reading: nothing will ask its desktop any more; it must not
        // read as still wanted.
        for a in inner.active.iter_mut().filter(|a| {
            a.entry.name == name && a.ended == Some(Ended::DesktopLost) && a.released_at.is_none()
        }) {
            a.dismissed = true;
        }
        // Rig re-test: a hold still applied as far as this host knows, its
        // desktop lost. Standing (no capture uses it): ended unknown and
        // dismissed, nothing run. A capture's: it stays the capture's (a
        // desktop that comes back keeps it); only its notice is dismissed.
        for a in inner
            .active
            .iter_mut()
            .filter(|a| a.entry.name == name && a.lost && a.phase == Phase::Held)
        {
            a.dismissed = true;
            if a.standing {
                a.phase = Phase::Released;
                a.ended = Some(Ended::DesktopLost);
            }
        }
        let lost: Vec<(HoldEntry, String)> = inner
            .active
            .iter()
            .filter(|a| a.entry.name == name && a.standing && a.dismissed)
            .filter_map(|a| a.desktop.clone().map(|d| (a.entry.clone(), d)))
            .collect();
        for (entry, d) in lost {
            inner.unsettle(&entry, &d);
        }
    }
    /// Rig re-test (the owner could not clear a desktop-lost hold): a
    /// desktop that runs `name` (any that is connected: the relaunched one,
    /// or a second instance beside a hung one) runs the hold's release
    /// program itself, with the token it holds or none (a release is a
    /// restore and is safe to run twice). On success the hold reads
    /// released, because that desktop did release it; that is not a
    /// confirmation of another desktop's release. In the background; the
    /// outcome is in the state (`active`, `alerts`).
    pub fn release_lost(self: &Arc<Self>, name: &str) -> Result<()> {
        let entry = {
            let inner = self.inner.lock().unwrap();
            let from_active = inner
                .active
                .iter()
                .find(|a| {
                    a.entry.name == name
                        && ((a.lost && a.phase == Phase::Held)
                            || (a.ended == Some(Ended::DesktopLost) && a.released_at.is_none()))
                })
                .map(|a| a.entry.clone());
            let from_alert = inner
                .alerts
                .iter()
                .find(|al| al.unknown && al.name == name)
                .and_then(|al| al.entry.clone());
            from_active
                .or(from_alert)
                .with_context(|| format!("{name} is not in an unknown state"))?
        };
        ensure!(
            self.desktop_for(name).is_some(),
            "No desktop that runs {name} is connected; release it by hand and dismiss the notice"
        );
        self.in_background("capture-hold-restore", move |h| {
            let Some(d) = h.desktop_for(&entry.name) else {
                return;
            };
            let (r, _) = h.desktop_call(&entry, "restore", Some(&d));
            let mut inner = h.inner.lock().unwrap();
            let n = entry.name.clone();
            if r.outcome == "released" || r.outcome == "release_run" {
                let run_only = r.outcome == "release_run";
                let now = unix_ms();
                let mut desktops = Vec::new();
                for a in inner.active.iter_mut().filter(|a| {
                    a.entry.name == n
                        && ((a.lost && a.phase == Phase::Held)
                            || (a.ended == Some(Ended::DesktopLost) && a.released_at.is_none()))
                }) {
                    a.phase = Phase::Released;
                    a.ended = Some(Ended::ByHand);
                    a.released_at = Some(now);
                    a.dismissed = false;
                    a.release_run = run_only;
                    desktops.extend(a.desktop.clone());
                }
                inner.alerts.retain(|al| !(al.unknown && al.name == n));
                if run_only {
                    // Ran, not confirmed: the earlier desktop is still asked.
                    for d in desktops {
                        inner.unsettle(&entry, &d);
                    }
                } else {
                    // A check read it released: nothing is left held.
                    inner.unsettled.retain(|u| u.name != n);
                }
            } else {
                let why = r.detail.unwrap_or_else(|| "no reason given".into());
                let message = format!(
                    "{n}: the desktop could not run its release ({why}); its state is still unknown. Release it by hand and dismiss this."
                );
                inner.alerts.retain(|al| !(al.unknown && al.name == n));
                inner.alerts.push(Alert {
                    name: n,
                    message,
                    unknown: true,
                    entry: Some(entry.clone()),
                    desktop: None,
                    stacked: false,
                    info: false,
                });
            }
        });
        Ok(())
    }
    /// Lane hold-state: a desktop hold whose state is unknown is asked of a
    /// desktop that runs it once one is connected again (every 10 s at
    /// most, in the background); its notice clears when that desktop says
    /// it is released (as a relaunched desktop does: its watchdog or its
    /// start-up sweep put it back and removed the record).
    fn confirm_unknown(self: &Arc<Self>) {
        let due: Vec<(HoldEntry, String)> = {
            let mut inner = self.inner.lock().unwrap();
            let mut due = Vec::new();
            for u in inner.unsettled.iter_mut().filter(|u| !u.any) {
                if u.asked
                    .is_some_and(|t| t.elapsed() < Duration::from_secs(10))
                {
                    continue;
                }
                if let Some(e) = &u.entry
                    && self.desktop_fresh(&u.desktop)
                {
                    u.asked = Some(Instant::now());
                    due.push((e.clone(), u.desktop.clone()));
                }
            }
            due
        };
        for (entry, d) in due {
            self.in_background("capture-hold-confirm", move |h| {
                let (r, _) = h.desktop_call(&entry, "release", Some(&d));
                // "released" with no detail: put back by that desktop with
                // its own token while no other hold was on (in order).
                // With a detail ("watchdog") or "unknown": put back at a
                // time it cannot place. "failed" (another desktop holds it
                // now): asked again.
                let in_order = r.outcome == "released"
                    && matches!(r.detail.as_deref(), None | Some("checked"));
                if !in_order && !matches!(r.outcome.as_str(), "released" | "unknown") {
                    return;
                }
                let n = entry.name.clone();
                let mut inner = h.inner.lock().unwrap();
                let stacked = inner
                    .unsettled
                    .iter()
                    .any(|u| u.name == n && u.desktop == d && u.stacked);
                inner.unsettled.retain(|u| !(u.name == n && u.desktop == d));
                inner.alerts.retain(|al| {
                    !(al.unknown
                        && !al.stacked
                        && al.name == n
                        && al.desktop.as_deref() == Some(&d))
                });
                for a in inner.active.iter_mut().filter(|a| {
                    a.entry.name == n
                        && a.ended == Some(Ended::DesktopLost)
                        && a.desktop.as_deref() == Some(&d)
                }) {
                    a.released_at = a.released_at.or(Some(unix_ms()));
                }
                if in_order || !stacked {
                    if !inner.unsettled.iter().any(|u| u.name == n) {
                        inner.alerts.retain(|al| !(al.stacked && al.name == n));
                    }
                } else {
                    inner.notice_stacked(&entry, unplaced_message(&n));
                }
            });
        }
    }
    /// The appliance of `name` is known released (a check read it): no
    /// earlier hold of it is unsettled, and no notice says its state is
    /// unknown.
    fn settle(&self, name: &str) {
        let mut inner = self.inner.lock().unwrap();
        inner.unsettled.retain(|u| u.name != name);
        inner.alerts.retain(|al| !(al.unknown && al.name == name));
        inner.over.retain(|(_, e)| e.name != name);
    }
    /// Fifth reading of hold-state: fills in the hold an unsettled record
    /// (or its notice) is for, tells the owner when a hold applied over an
    /// unsettled one has ended, and keeps `holds-desktop.json`.
    fn settle_unsettled(self: &Arc<Self>) {
        let mut inner = self.inner.lock().unwrap();
        let missing = inner.unsettled.iter().any(|u| u.entry.is_none())
            || inner
                .alerts
                .iter()
                .any(|al| al.unknown && al.entry.is_none());
        if missing {
            let (list, _) = Self::effective(&mut inner, &self.config.settings);
            let find = |n: &str| {
                list.iter()
                    .find(|(h, _)| h.name == n)
                    .map(|(h, _)| h.clone())
            };
            for u in inner.unsettled.iter_mut().filter(|u| u.entry.is_none()) {
                u.entry = find(&u.name);
            }
            for al in inner
                .alerts
                .iter_mut()
                .filter(|al| al.unknown && al.entry.is_none())
            {
                al.entry = find(&al.name);
            }
        }
        let over = std::mem::take(&mut inner.over);
        let mut ended = Vec::new();
        for (id, entry) in over {
            let gone = inner
                .active
                .iter()
                .find(|a| a.id == id)
                .is_none_or(|a| a.phase == Phase::Released);
            if gone {
                ended.push(entry);
            } else {
                inner.over.push((id, entry));
            }
        }
        let mut restore = Vec::new();
        for entry in ended {
            if inner
                .unsettled
                .iter()
                .any(|u| u.name == entry.name && u.stacked)
            {
                inner.notice_stacked(&entry, stacked_message(&entry.name));
                restore.push(entry);
            }
        }
        let mut now: Vec<Value> = inner
            .active
            .iter()
            .filter(|a| {
                a.desktop.is_some()
                    && matches!(a.phase, Phase::Held | Phase::Releasing | Phase::Failing)
            })
            .map(|a| json!({"name": a.entry.name, "desktop": a.desktop}))
            .collect();
        now.extend(inner.unsettled.iter().map(
            |u| json!({"name": u.name, "desktop": u.desktop, "stacked": u.stacked, "any": u.any}),
        ));
        let now = Value::Array(now);
        if inner.persisted.as_ref() != Some(&now) {
            let path = unsettled_path(&self.config);
            let tmp = path.with_extension("json.tmp");
            // The state folder may not exist yet (MEASURED: a host with
            // only desktop holds never made it, and a restart forgot them).
            if let Some(dir) = path.parent() {
                let _ = std::fs::create_dir_all(dir);
            }
            let written =
                std::fs::write(&tmp, now.to_string()).and_then(|()| std::fs::rename(&tmp, &path));
            if written.is_ok() {
                inner.persisted = Some(now);
            }
        }
        drop(inner);
        // Eighth reading: the last hold over an unsettled one has ended and
        // nothing said the appliance is back. A desktop that runs the hold
        // runs its release with no token, which a hold program must answer
        // by putting back its normal setting ("Release now", unasked). Read
        // back released: settled, the notice goes. Otherwise the notice
        // stays, saying what was run.
        // Review of hold-state: not while a hold of that name is on again (the
        // next capture's): its release would undo it. That hold, applied over
        // the same unsettled one, runs this again when it ends.
        let held_again =
            |h: &Self, name: &str| {
                h.inner.lock().unwrap().active.iter().any(|a| {
                    a.entry.name == name && matches!(a.phase, Phase::Held | Phase::Releasing)
                })
            };
        for entry in restore {
            if self.desktop_for(&entry.name).is_none() || held_again(self, &entry.name) {
                continue;
            }
            self.in_background("capture-hold-restore-stacked", move |h| {
                let Some(d) = h.desktop_for(&entry.name) else {
                    return;
                };
                if held_again(h, &entry.name) {
                    return;
                }
                let (r, _) = h.desktop_call(&entry, "restore_idle", Some(&d));
                if r.outcome == "released" {
                    h.settle(&entry.name);
                    return;
                }
                if r.outcome == "failed"
                    && r.detail.as_deref().is_some_and(|d| d.contains("holds") && d.contains("now; nothing was run"))
                {
                    // A hold went on meanwhile; the notice stands as it was.
                    return;
                }
                let mut inner = h.inner.lock().unwrap();
                if inner.alerts.iter().any(|al| al.stacked && al.name == entry.name) {
                    let ran = if r.outcome == "release_run" {
                        "A desktop ran its release again with no token, to put back its normal setting; nothing could read it back."
                    } else {
                        "A desktop could not run its release again with no token."
                    };
                    let message = format!("{} {ran}", stacked_message(&entry.name));
                    inner.notice_stacked(&entry, message);
                }
            });
        }
    }
    /// "Test": applies the hold and releases it straight away, between
    /// captures; the result is in the state's `test`.
    pub fn test(self: &Arc<Self>, name: &str) -> Result<()> {
        let entry = {
            let mut inner = self.inner.lock().unwrap();
            ensure!(
                !Self::any_active(&inner) && !inner.starting,
                "A hold is applied; test between captures"
            );
            ensure!(!inner.testing(), "A hold is being tested already");
            let (list, error) = Self::effective(&mut inner, &self.config.settings);
            if let Some(e) = error {
                bail!("The holds settings cannot be read: {e}");
            }
            let entry = list
                .into_iter()
                .map(|(h, _)| h)
                .find(|h| h.name == name)
                .with_context(|| format!("No hold is named {name:?}"))?;
            ensure!(
                entry.route != RouteKind::Ask,
                "{name} is applied by hand; there is nothing to test"
            );
            // R4: not while an earlier release of it is still owed.
            ensure!(
                !inner.release_pending(name),
                "{name}'s earlier release has not succeeded yet; Retry it first"
            );
            inner.test =
                Some(json!({"name": name, "state": "testing", "started_unix_ms": unix_ms()}));
            entry
        };
        let me = self.clone();
        thread::Builder::new()
            .name("capture-hold-test".into())
            .spawn(move || me.run_test(entry))?;
        Ok(())
    }
    fn run_test(&self, entry: HoldEntry) {
        let Applied {
            outcome,
            failure,
            lease,
            desktop,
        } = self.apply(&entry, &NextStart::default());
        let applied = lease.is_some() || desktop.is_some();
        {
            let mut inner = self.inner.lock().unwrap();
            inner.ids += 1;
            let id = inner.ids;
            inner.active.push(Active {
                id,
                cap_at: Instant::now() + Duration::from_secs(u64::from(entry.max_minutes) * 60),
                cap_unix_ms: 0,
                entry: entry.clone(),
                lease,
                phase: if applied {
                    Phase::Held
                } else {
                    Phase::Released
                },
                outcome,
                failure: failure.clone(),
                held_at: unix_ms(),
                settled_at: None,
                released_at: None,
                ended: None,
                release_failure: None,
                retries_left: 0,
                next_retry: None,
                test: true,
                desktop,
                lost: false,
                dismissed: false,
                release_run: false,
                retrying: false,
                run: 0,
                standing: false,
                settle_until: None,
                kept_until: None,
                kept_until_unix_ms: None,
                claimed: false,
            });
            inner.mark_over_last();
        }
        self.release_where(Ended::ByHand, |a| a.test && a.entry.name == entry.name);
        let mut inner = self.inner.lock().unwrap();
        let release = inner
            .active
            .iter()
            .find(|a| a.test && a.entry.name == entry.name)
            .map(|a| (a.phase, a.release_failure.clone()));
        let released = release.as_ref().is_none_or(|(p, _)| *p == Phase::Released);
        inner.test = Some(json!({
            "name": entry.name, "state": "done", "finished_unix_ms": unix_ms(),
            "hold": outcome, "hold_failure": failure,
            "released": released,
            "release_failure": release.and_then(|(_, f)| f),
        }));
        // A test whose release failed stays for its retries and alert.
        inner
            .active
            .retain(|a| !(a.test && a.phase == Phase::Released));
    }

    // ----- what the planner and the UIs see -----

    /// The holds a plan at `shutter_s` takes, with their settle.
    pub fn settle_for(&self, shutter_s: Option<f64>) -> Duration {
        let mut inner = self.inner.lock().unwrap();
        let (list, _) = Self::effective(&mut inner, &self.config.settings);
        list.iter()
            .filter(|(h, on)| *on && h.when.applies(shutter_s))
            // Lane session-hold: a hold kept from the stack before is taken
            // over with what is left of its settle.
            .map(|(h, _)| Duration::from_secs(Self::settle_now(&inner, h)))
            .max()
            .unwrap_or_default()
    }
    /// The planner's view (step 5): for each hold the plan takes, the plane
    /// after which its cap releases it, when that is before the last.
    /// `setup`: the time from the hold to the first plane beyond its settle.
    pub fn plan(
        &self,
        shutter_s: Option<f64>,
        planned: Option<usize>,
        cycle: Option<Duration>,
        setup: Duration,
    ) -> Value {
        let mut inner = self.inner.lock().unwrap();
        let (list, _) = Self::effective(&mut inner, &self.config.settings);
        let taken: Vec<&HoldEntry> = list
            .iter()
            .filter(|(h, on)| *on && h.when.applies(shutter_s))
            .map(|(h, _)| h)
            .collect();
        // Lane session-hold: a hold kept from the stack before waits only
        // what is left of its settle (none, once a stack has completed).
        let settle = taken
            .iter()
            .map(|h| Self::settle_now(&inner, h))
            .max()
            .unwrap_or(0);
        let caps: Vec<Value> = match (planned, cycle) {
            (Some(n), Some(cycle)) if cycle > Duration::ZERO => taken
                .iter()
                .filter(|h| h.route != RouteKind::Ask)
                .filter_map(|h| {
                    // A hold standing since a calibration is taken over with
                    // the cap it has left, not a fresh one (review of c8b).
                    let standing = inner.active.iter().find(|a| {
                        a.standing && !a.lost && a.phase == Phase::Held && a.entry.name == h.name
                    });
                    let left =
                        standing.map(|a| a.cap_at.saturating_duration_since(Instant::now()));
                    let cap = left
                        .unwrap_or_else(|| Duration::from_secs(u64::from(h.max_minutes) * 60));
                    let room = cap
                        .checked_sub(Duration::from_secs(settle) + setup)
                        .unwrap_or_default();
                    let after = (room.as_secs_f64() / cycle.as_secs_f64()).floor() as usize;
                    if after >= n {
                        return None;
                    }
                    let mut cap = json!({"name": h.name, "after_plane": after, "planned": n,
                        "message": format!("{} will be released after plane {after} of {n}", h.name)});
                    // Lane session-hold: kept from the stack before, its cap
                    // counted from when it first went on; said so plainly.
                    if let Some(a) = standing.filter(|a| a.kept_until.is_some()) {
                        let held_min = unix_ms().saturating_sub(a.held_at) / 60_000;
                        cap["kept"] = json!(true);
                        cap["held_min"] = json!(held_min);
                        cap["message"] = json!(format!(
                            "{} will be released after plane {after} of {n}: it has been held {held_min} of its {} minute{}",
                            h.name,
                            h.max_minutes,
                            if h.max_minutes == 1 { "" } else { "s" }
                        ));
                    }
                    Some(cap)
                })
                .collect(),
            _ => Vec::new(),
        };
        let ask: Vec<Value> = taken
            .iter()
            .filter(|h| h.route == RouteKind::Ask)
            .map(|h| json!({"name": h.name, "line": h.line}))
            .collect();
        let desktop: Vec<&str> = taken
            .iter()
            .filter(|h| h.route == RouteKind::Command && h.on == Side::Desktop)
            .map(|h| h.name.as_str())
            .collect();
        json!({"names": taken.iter().map(|h| &h.name).collect::<Vec<_>>(), "settle_s": settle,
            "caps": caps, "ask": ask, "desktop": desktop})
    }
    /// Lane capture-fixes: why a capture whose longest shutter is
    /// `shutter_s` would be refused by [`Holds::begin`], for what is known
    /// when it is asked for, so it is refused then, before any warm-up,
    /// light or settle (rig, 2026-12-11: refused after a 13 min warm-up).
    /// For each enabled hold the capture takes, `stop` if it fails, and not
    /// standing since a calibration (taken over as it is): run by a desktop
    /// and none that runs it is connected; `ask`, not ticked (`scheduled`:
    /// a scheduled stack proceeds past its reminder); its earlier release
    /// failed and waits for the owner (an alert). Or the holds settings
    /// cannot be read. The words are [`Holds::begin`]'s.
    ///
    /// `None`: nothing known now refuses it, and ticks given within ten
    /// minutes are kept for this start however long its warm-ups take
    /// ([`TICKS_KEPT_FOR_START`]). [`Holds::begin`] still decides after the
    /// warm-ups (a desktop that leaves meanwhile, a hold that fails).
    pub fn admit_start(&self, shutter_s: Option<f64>, scheduled: bool) -> Option<String> {
        let refuse =
            |name: &str, why: &str| Some(format!("{name}: {why}; the capture did not start"));
        let desktop_run: Vec<String> = {
            let mut inner = self.inner.lock().unwrap();
            let (list, error) = Self::effective(&mut inner, &self.config.settings);
            if let Some(e) = error {
                return Some(format!("The holds settings cannot be read: {e}"));
            }
            // Judged on ticks given within ten minutes: ticks kept for an
            // earlier start that never applied its holds (stopped in its
            // warm-up) do not admit this one.
            let ticks = inner.next.at.is_some_and(|t| t.elapsed() <= TICKS_FRESH);
            let taken: Vec<HoldEntry> = list
                .into_iter()
                .filter(|(h, on)| {
                    // Tenth reading: a standing hold is not taken as on
                    // here; `begin` confirms it with its holder.
                    *on && h.when.applies(shutter_s) && h.on_fail == OnFail::Stop
                })
                .map(|(h, _)| h)
                .collect();
            for h in &taken {
                if inner.release_pending(&h.name) {
                    return refuse(
                        &h.name,
                        "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry",
                    );
                }
                if h.route == RouteKind::Ask
                    && !scheduled
                    && !(ticks && inner.next.confirmed.contains(&h.name))
                {
                    return refuse(
                        &h.name,
                        &format!(
                            "\"{}\" was not ticked before the start",
                            h.line.as_deref().unwrap_or(&h.name)
                        ),
                    );
                }
            }
            inner.next.admitted = ticks.then(Instant::now);
            taken
                .into_iter()
                .filter(|h| h.route == RouteKind::Command && h.on == Side::Desktop)
                .map(|h| h.name)
                .collect()
        };
        let refused = desktop_run
            .into_iter()
            .find(|name| !self.desktop_connected(name))
            .and_then(|name| refuse(&name, "no desktop that runs this hold is connected"));
        if refused.is_some() {
            // Not admitted: the ticks are not kept for a start that was not.
            self.inner.lock().unwrap().next.admitted = None;
        }
        refused
    }
    /// Words for the Schedule dialog: holds a scheduled stack cannot rely on.
    pub fn schedule_warnings(&self, shutter_s: Option<f64>) -> Vec<String> {
        let mut inner = self.inner.lock().unwrap();
        let (list, _) = Self::effective(&mut inner, &self.config.settings);
        list.iter()
            .filter(|(h, on)| *on && h.when.applies(shutter_s))
            .filter_map(|(h, _)| match (h.route, h.on) {
                (RouteKind::Command, Side::Desktop) => Some(format!(
                    "{} is run by a desktop: if none is connected at the start, it fails ({})",
                    h.name,
                    match h.on_fail {
                        OnFail::Stop => "the stack will not start",
                        OnFail::Continue => "the stack is shot and marked",
                    }
                )),
                (RouteKind::Ask, _) => Some(format!(
                    "{} is by hand: the scheduled stack lists the reminder and proceeds",
                    h.name
                )),
                _ => None,
            })
            .collect()
    }
    /// The state the desktop and the web page read. Never a program, an
    /// argument or a token.
    pub fn public(&self) -> Value {
        let mut inner = self.inner.lock().unwrap();
        let (list, error) = Self::effective(&mut inner, &self.config.settings);
        let entries: Vec<Value> = list
            .iter()
            .map(|(h, on)| {
                let mut v = h.public(*on);
                if h.route == RouteKind::Command && h.on == Side::Desktop {
                    v["desktop_connected"] = json!(self.desktop_connected(&h.name));
                }
                // Lane c8b: where it is defined; a hold made in the UI is
                // edited there, and its outlet shown for that.
                let ui = !inner.loaded.file.holds.iter().any(|f| f.name == h.name);
                v["defined"] = json!(if ui { "ui" } else { "file" });
                if ui && let Some(plug) = &h.outlet {
                    v["outlet"] = json!({"id": plug.id});
                }
                v
            })
            .collect();
        // Lane linux: a hold this host's watchdog would release (a host
        // command or an outlet), ticked or applied.
        let needs_release = |h: &HoldEntry| {
            h.route == RouteKind::Outlet || (h.route == RouteKind::Command && h.on == Side::Host)
        };
        let timer_needed = list.iter().any(|(h, on)| *on && needs_release(h))
            || inner.active.iter().any(|a| needs_release(&a.entry));
        let active: Vec<Value> = inner
            .active
            .iter()
            .map(|a| {
                // Lane hold-state: a desktop hold whose desktop stopped
                // calling is not shown held: that desktop puts it back on its
                // own, and this host cannot see whether it has.
                // Nor shown released when its release could not be asked of
                // that desktop and nothing has confirmed it (review of
                // hold-state: the row read "released" beside the notice that
                // its state is unknown).
                let unconfirmed = a.ended == Some(Ended::DesktopLost)
                    && a.released_at.is_none()
                    && !a.dismissed;
                let state = if (a.lost && a.phase == Phase::Held) || unconfirmed {
                    json!("unknown")
                } else if a.dismissed {
                    // Not "released": nothing confirmed it.
                    json!("dismissed")
                } else if a.release_run && a.phase == Phase::Released {
                    // Its release program ran; nothing read the appliance.
                    json!("release_run")
                } else {
                    json!(a.phase)
                };
                let mut v = json!({"name": a.entry.name, "route": a.entry.route.name(), "state": state,
                    "desktop_lost": a.lost, "dismissed": a.dismissed,
                    "test": a.test, "outcome": a.outcome, "failure": a.failure,
                    "held_at_unix_ms": a.held_at, "settled_at_unix_ms": a.settled_at,
                    "until_unix_ms": (a.entry.route != RouteKind::Ask && a.cap_unix_ms > 0).then_some(a.cap_unix_ms),
                    "released_at_unix_ms": a.released_at, "ended": a.ended,
                    "release_failure": a.release_failure, "retries_left": a.retries_left,
                    "desktop": a.desktop, "standing": a.standing,
                    "settle_until_unix_ms": a.settle_until.filter(|_| a.standing)});
                // Lane session-hold: kept for the next Start until then (only
                // for such a hold, so every other row is as before).
                if let Some(until) = a
                    .kept_until_unix_ms
                    .filter(|_| a.standing && a.phase == Phase::Held)
                {
                    v["kept_until_unix_ms"] = json!(until);
                    // Session-hold round 2: a Start pressed has taken it; it
                    // stays through that Start's warm-ups.
                    if a.claimed {
                        v["taken_by_start"] = json!(true);
                    }
                }
                v
            })
            .collect();
        let requests: Vec<Value> = {
            let d = self.desktop.lock().unwrap();
            d.requests
                .iter()
                .map(|r| {
                    json!({"id": r.id, "desktop": r.desktop, "name": r.name, "action": r.action,
                    "max_minutes": r.max_minutes, "age_s": r.since.elapsed().as_secs_f64()})
                })
                .collect()
        };
        json!({
            "entries": entries,
            "error": error,
            "settings_file": self.config.settings,
            "watchdog": inner.loaded.file.watchdog.unwrap_or_else(WatchdogMode::platform_default),
            // Lane c8b: the helper runs inside this host's job; release
            // after a crash is not guaranteed (a standing notice).
            // Lane linux: the same notice when the watchdog is the timer and
            // no pass of it was seen, while a hold of this host needs it.
            // Sixteenth reading (d): a stand being applied (for the deploy
            // tool, which refuses then as for an applied hold).
            "applying": inner.standing_applying,
            "watchdog_warning": if inner.watchdog_in_job {
                Some(WATCHDOG_IN_JOB)
            } else {
                (inner.timer_missing && timer_needed).then_some(WATCHDOG_TIMER_ABSENT)
            },
            "active": active,
            "alerts": inner.alerts,
            "reminders": inner.reminders,
            // The `ask` holds ticked for the next start (forgotten after
            // ten minutes, as the start forgets them).
            "confirmed": if inner.next.valid() {
                inner.next.confirmed.clone()
            } else {
                Vec::new()
            },
            "test": inner.test,
            "desktop_requests": requests,
            "startup_sweep": inner.startup,
            // Lane c8b: holds made in the UI live here; standing holds are
            // being applied.
            "ui_settings_file": ui_path(&self.config),
            "standing_applying": inner.standing_applying,
            // Chosen at each start: a desktop that sees it change releases
            // what it held for the host's previous run.
            "boot": self.boot,
        })
    }
    #[cfg(test)]
    pub(crate) fn _cap_in(&self, name: &str, left: Duration) {
        let mut inner = self.inner.lock().unwrap();
        for a in inner.active.iter_mut().filter(|a| a.entry.name == name) {
            a.cap_at = Instant::now() + left;
        }
    }
    #[cfg(test)]
    pub(crate) fn _cap_now(&self, name: &str) {
        let mut inner = self.inner.lock().unwrap();
        for a in inner.active.iter_mut().filter(|a| a.entry.name == name) {
            a.cap_at = Instant::now();
        }
    }
}

#[cfg(test)]
#[path = "hold-power-tests.rs"]
mod power_tests;
#[cfg(test)]
#[path = "hold-tests.rs"]
mod tests;

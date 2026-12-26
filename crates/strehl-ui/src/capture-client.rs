//! Native LAN client. Network, JPEG decoding and receiver I/O never run on egui.
//! Mutations are sent once with the revisions seen at the time of the click.
use anyhow::{Context, Result, ensure};
use eframe::egui;
use reqwest::blocking::{Client, Response};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet, HashMap},
    io::Read,
    net::IpAddr,
    path::{Path, PathBuf},
    sync::{
        Arc, Mutex, OnceLock,
        atomic::{AtomicU8, Ordering},
        mpsc,
    },
    time::{Duration, Instant},
};
use strehl_capture::{
    lan::Lan,
    receiver::{ReceiverConfig, save_json},
    session::{Command, CommandRequest},
};

#[path = "capture-host.rs"]
pub(crate) mod host;
use host::HostState;
#[path = "capture-hold-link.rs"]
pub(crate) mod hold_link;
#[path = "capture-outbox.rs"]
pub(crate) mod outbox;

#[derive(Clone, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub(crate) struct Config {
    pub controller: String,
    pub pairing_key: String,
    pub lan: String,
    pub receiver_config: PathBuf,
}
impl Default for Config {
    fn default() -> Self {
        Self {
            controller: String::new(),
            pairing_key: String::new(),
            lan: "10.0.0.0/24".into(),
            receiver_config: local_data().join("StrehlCaptureReceiver/receiver.json"),
        }
    }
}
fn local_data() -> PathBuf {
    // A test never reads the settings of whoever runs it: they can hold a lamp, a
    // plug and the heating of a house. Nothing makes this folder.
    if cfg!(test) {
        return std::env::temp_dir().join(format!("strehl-ui-tests-{}", std::process::id()));
    }
    std::env::var_os("LOCALAPPDATA")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("XDG_CONFIG_HOME").map(PathBuf::from))
        .unwrap_or_else(|| {
            std::env::var_os("HOME")
                .map(PathBuf::from)
                .unwrap_or_default()
                .join(".config")
        })
}
pub(crate) fn default_path() -> PathBuf {
    local_data().join("Strehl/capture.json")
}
/// C8: the holds this desktop runs (`holds.json`) and their records, in
/// the Capture settings' folder ([`settings_folder`]).
pub(crate) fn holds_agent_config(
    capture_json: &Path,
) -> strehl_capture::hold::desktop::AgentConfig {
    strehl_capture::hold::desktop::AgentConfig::in_folder(&settings_folder(capture_json))
}
/// Session-hold round 3 (the review's R2): the desktop hold records a
/// receiver started as `--capture-receiver --config <config>
/// [--capture-settings <settings>]` sweeps once it holds its port. Named
/// settings: their records. Without: the default desktop's records
/// (`default_settings`, whose programs switch a real appliance) only when
/// `config` is the default receiver's own file (`default_config`, the
/// receiver the PC starts at log-on, as the owner's start script does);
/// a receiver started on any other config (a test's, a copy) sweeps
/// nothing. Both paths are compared as the file system resolves them.
pub(crate) fn receiver_sweep_records(
    config: &Path,
    settings: Option<&Path>,
    default_config: &Path,
    default_settings: &Path,
) -> Option<PathBuf> {
    if let Some(settings) = settings {
        return Some(holds_agent_config(settings).records);
    }
    let default_receiver = matches!(
        (
            std::fs::canonicalize(config),
            std::fs::canonicalize(default_config)
        ),
        (Ok(a), Ok(b)) if a == b
    );
    default_receiver.then(|| holds_agent_config(default_settings).records)
}
/// The folder this desktop's Capture settings live in: the folder of
/// `capture.json` (`--capture-settings` moves it). Every settings file the
/// Capture step keeps (`capture-*.json`, the holds' `holds.json` and their
/// records) is in it, so an instance started with `--capture-settings`
/// reads and writes nothing in the default folder.
pub(crate) fn settings_folder(capture_json: &Path) -> PathBuf {
    match capture_json.parent() {
        Some(folder) if !folder.as_os_str().is_empty() => folder.to_owned(),
        _ => PathBuf::from("."),
    }
}
impl Config {
    pub fn load(path: &Path) -> Result<Self> {
        if !path.exists() {
            return Ok(Self::default());
        }
        serde_json::from_slice(&read_file(path, 64 * 1024)?).context("Read capture settings")
    }
    pub fn normalize(&mut self) -> Result<()> {
        let mut url =
            reqwest::Url::parse(self.controller.trim()).context("Enter the Pi's LAN address")?;
        if let Some(fragment) = url.fragment() {
            self.pairing_key = fragment
                .strip_prefix("key=")
                .context("Invalid pairing link")?
                .to_owned();
        }
        ensure!(
            url.scheme() == "http"
                && url.username().is_empty()
                && url.password().is_none()
                && url.query().is_none()
                && matches!(url.path(), "" | "/"),
            "Use a local http://IP:port address or pairing link"
        );
        let ip: IpAddr = url
            .host_str()
            .context("Missing Pi address")?
            .parse()
            .context("Use the Pi's numeric LAN address")?;
        ensure!(
            Lan::parse(&self.lan)?.permits(ip),
            "The Pi address must be in your configured LAN"
        );
        ensure!(
            (16..=256).contains(&self.pairing_key.len())
                && self
                    .pairing_key
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_'),
            "Paste the complete pairing key or link"
        );
        ensure!(
            self.receiver_config.is_absolute(),
            "Use an absolute receiver configuration path"
        );
        url.set_fragment(None);
        self.controller = url.as_str().trim_end_matches('/').into();
        Ok(())
    }
}

#[derive(Clone, Debug, Serialize)]
pub(crate) struct CompletedStack {
    pub folder: PathBuf,
    pub frames: usize,
    pub planes: usize,
    pub shots_per_plane: usize,
}
/// A registered run that ended before its plan did: its `result.json` says
/// `stopped` (an orderly Stop) or `uncertain` (a fault). Listed beside the
/// completed stacks (Studio 2, D13) and opened like any folder; nothing
/// about it is promoted to "complete".
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct StoppedCapture {
    pub folder: PathBuf,
    /// `stopped` or `uncertain`.
    pub outcome: String,
    /// Focal planes the camera completed (`completed_camera_events`).
    pub planes: usize,
    /// RAWs on this PC with a durable receipt and their recorded length.
    pub frames: usize,
    /// RAWs whose receipt is missing, not durable or whose file changed.
    pub unverified: usize,
    pub shots_per_plane: usize,
    pub message: Option<String>,
}
impl StoppedCapture {
    /// "stopped · N planes".
    pub fn label(&self) -> String {
        format!(
            "stopped · {} plane{}",
            self.planes,
            if self.planes == 1 { "" } else { "s" }
        )
    }
}
/// The newest run registered with this PC's receiver while it has no
/// `result.json`: the capture being written now, or one that ended without
/// finishing. `idle` is the time since its records last changed.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct InProgress {
    pub folder: PathBuf,
    pub idle: Duration,
    /// Not a stack: a test shot or a survey (manifest `capture_kind` "test"
    /// or "survey", or a run this desktop took as one on a host without the
    /// capture kind): never followed.
    pub test: bool,
}
/// What a past capture's RAWs took on disk: the newest registered run of
/// each camera model with RAW receipts. The basis of the capture screen's
/// expected stack size.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct StoredRaws {
    pub folder: PathBuf,
    pub model: String,
    /// The manifest's `raw_format` (`sony-uncompressed` is a plain CFA strip).
    pub raw_format: String,
    pub raws: usize,
    /// Mean original RAW bytes and mean bytes stored per RAW.
    pub original: u64,
    pub stored: u64,
    /// The receipts' storage encoding (one per run).
    pub encoding: String,
    /// Lane closeup-cal (`STREHL_PLAN_BYTES`): mean bytes stored per RAW at
    /// each shutter the run took, from its journal, once it is finished
    /// (`None`: not read, as with the switch off; empty: not a size sample,
    /// see [`size_sample`]). Not in snapshots.
    #[serde(skip)]
    pub by_shutter: Option<Vec<ShutterStored>>,
    /// Lane closeup-cal (after rig day 10): the ISO every RAW of a size
    /// sample was taken at. Not in snapshots.
    #[serde(skip)]
    pub iso: Option<u64>,
}

/// Lane closeup-cal (after rig day 10): a size sample has at least this many
/// RAWs (two four-shot groups).
pub(crate) const SAMPLE_MIN_RAWS: usize = 8;

/// Lane closeup-cal: a run's RAWs at one shutter (its ShutterSpeed code),
/// how many, and their mean bytes on disk.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct ShutterStored {
    pub shutter: u64,
    pub raws: usize,
    pub stored: u64,
}

/// Lane closeup-cal: `STREHL_PLAN_BYTES`, on unless `off`. On, the plan's
/// expected size counts every RAW the plan takes (its highlight groups
/// too), each at what the newest run stored at the same exposure below its
/// base. `off` gives the estimate before (the run's mean over the base
/// groups' RAWs only).
pub(crate) const PLAN_BYTES_ENV: &str = "STREHL_PLAN_BYTES";

/// [`PLAN_BYTES_ENV`]'s value: off only for `off` (trimmed, any case).
pub(crate) fn plan_bytes_off(value: Option<&str>) -> bool {
    value.is_some_and(|v| v.trim().eq_ignore_ascii_case("off"))
}

/// Whether the plan's expected size is reckoned by kind ([`PLAN_BYTES_ENV`]).
pub(crate) fn plan_bytes_on() -> bool {
    !plan_bytes_off(std::env::var(PLAN_BYTES_ENV).ok().as_deref())
}

/// Lane closeup-cal: the ISO and shutter of each RAW a run's journal says
/// it took, in the order the host took them (`capture_buffered`'s files,
/// group by group), with each file's original bytes.
fn journal_raws(text: &[u8]) -> Vec<(Option<u64>, u64, u64)> {
    let mut out = Vec::new();
    for line in text.split(|b| *b == b'\n').filter(|l| !l.is_empty()) {
        let Ok(e) = serde_json::from_slice::<Value>(line) else {
            continue;
        };
        if e["event"] != "capture_buffered" {
            continue;
        }
        let d = &e["data"];
        let Some(shutter) = d["exposure"]["shutter"].as_u64() else {
            continue;
        };
        let iso = d["exposure"]["iso"].as_u64();
        for f in d["response"]["camera_reply"]["files"]
            .as_array()
            .into_iter()
            .flatten()
        {
            if let Some(bytes) = f["bytes"].as_u64() {
                out.push((iso, shutter, bytes));
            }
        }
    }
    out
}

/// Lane closeup-cal: mean stored bytes by shutter, pairing the receipts
/// (`(logical name, original bytes, stored bytes)`, in frame order) with
/// the journal's RAWs in order. Empty unless they pair one to one with the
/// same original byte counts.
pub(crate) fn stored_by_shutter(
    receipts: &[(String, u64, u64)],
    journal: &[(u64, u64)],
) -> Vec<ShutterStored> {
    if receipts.is_empty()
        || receipts.len() != journal.len()
        || receipts
            .iter()
            .zip(journal)
            .any(|(r, (_, bytes))| r.1 != *bytes)
    {
        return Vec::new();
    }
    let mut by: BTreeMap<u64, (usize, u64)> = BTreeMap::new();
    for (r, (shutter, _)) in receipts.iter().zip(journal) {
        let e = by.entry(*shutter).or_default();
        e.0 += 1;
        e.1 += r.2;
    }
    by.into_iter()
        .map(|(shutter, (raws, sum))| ShutterStored {
            shutter,
            raws,
            stored: sum / raws as u64,
        })
        .collect()
}

/// Format 2's size against format 1's on plain-CFA RAWs. MEASURED on the
/// A7CR scarab capture (784 RAWs, 51.21 GB to 49.00 GB, 2026-11-19).
pub(crate) const FORMAT_2_OVER_1: f64 = 49.00 / 51.21;

impl StoredRaws {
    /// Expected bytes on disk per RAW of a new capture with this camera, and
    /// how that was reckoned: the receiver now compresses (`compress`) in
    /// archive `format`.
    pub fn expected(&self, compress: bool, format: u8) -> (u64, String) {
        let last = format!("your last {} capture", self.model);
        match (compress, self.encoding.as_str()) {
            (false, _) => (self.original, format!("uncompressed, as {last}")),
            (true, "strehl-archive-v2") => (self.stored, format!("as {last}")),
            (true, "strehl-archive-v1")
                if format == 2 && self.raw_format == "sony-uncompressed" =>
            {
                (
                    (self.stored as f64 * FORMAT_2_OVER_1) as u64,
                    format!("{last} less 4 % for archive format 2"),
                )
            }
            (true, "strehl-archive-v1") => (self.stored, format!("as {last}")),
            _ => (self.original, format!("uncompressed size of {last}")),
        }
    }
}

/// [`StoredRaws`] of one run folder, or `None` without a manifest naming the
/// camera or with fewer than four RAW receipts.
pub(crate) fn stored_raws(folder: &Path) -> Option<StoredRaws> {
    let manifest: Value =
        serde_json::from_slice(&read_file(&folder.join("manifest.json"), 4 * 1024 * 1024).ok()?)
            .ok()?;
    let model = manifest["initial_status"]["model"].as_str()?.to_owned();
    let raw_format = manifest["raw_format"].as_str().unwrap_or("").to_owned();
    let text = read_file(&folder.join("transfer-receipts.jsonl"), 64 * 1024 * 1024).ok()?;
    let (mut raws, mut original, mut stored) = (0u64, 0u64, 0u64);
    let mut encoding = String::new();
    for line in text.split(|b| *b == b'\n').filter(|l| !l.is_empty()) {
        let Ok(r) = serde_json::from_slice::<Value>(line) else {
            continue;
        };
        if !r["logical_name"]
            .as_str()
            .is_some_and(|n| n.ends_with(".ARW"))
            || r["ok"] != true
        {
            continue;
        }
        let (Some(b), Some(s)) = (r["bytes"].as_u64(), r["storage_bytes"].as_u64()) else {
            continue;
        };
        raws += 1;
        original += b;
        stored += s;
        encoding = r["storage_encoding"]
            .as_str()
            .unwrap_or("identity")
            .to_owned();
    }
    (raws >= 4).then(|| StoredRaws {
        folder: folder.to_owned(),
        model,
        raw_format,
        raws: raws as usize,
        original: original / raws,
        stored: stored / raws,
        encoding,
        by_shutter: None,
        iso: None,
    })
}

/// Lane closeup-cal (after rig day 10): whether a run is a size sample, and
/// if it is, the ISO its RAWs were taken at and its mean stored bytes per RAW
/// at each shutter ([`stored_by_shutter`] over its receipts and journal). A
/// sample is a finished capture stack: `result.json` written, the manifest's
/// `capture_kind` `plan` (never a test shot, a proof plane, a survey, an
/// aperture arm (`positions`) or a run of a host too old to say), at least
/// [`SAMPLE_MIN_RAWS`] RAWs, every RAW at one ISO, and receipts that pair with
/// the journal one to one. `None` otherwise.
pub(crate) fn size_sample(folder: &Path) -> Option<(u64, Vec<ShutterStored>)> {
    if !folder.join("result.json").is_file() {
        return None;
    }
    let manifest: Value =
        serde_json::from_slice(&read_file(&folder.join("manifest.json"), 4 * 1024 * 1024).ok()?)
            .ok()?;
    if manifest["capture_kind"] != "plan" {
        return None;
    }
    let text = read_file(&folder.join("transfer-receipts.jsonl"), 64 * 1024 * 1024).ok()?;
    let journal = journal_raws(&read_file(&folder.join("events.jsonl"), 64 * 1024 * 1024).ok()?);
    let mut each: Vec<(String, u64, u64)> = Vec::new();
    for line in text.split(|b| *b == b'\n').filter(|l| !l.is_empty()) {
        let Ok(r) = serde_json::from_slice::<Value>(line) else {
            continue;
        };
        let Some(name) = r["logical_name"].as_str().filter(|n| n.ends_with(".ARW")) else {
            continue;
        };
        if r["ok"] != true {
            continue;
        }
        if let (Some(b), Some(s)) = (r["bytes"].as_u64(), r["storage_bytes"].as_u64()) {
            each.push((name.to_owned(), b, s));
        }
    }
    if each.len() < SAMPLE_MIN_RAWS {
        return None;
    }
    let iso = journal.first()?.0?;
    if journal.iter().any(|j| j.0 != Some(iso)) {
        return None;
    }
    // Frame names number the RAWs in the order they were taken.
    each.sort_by(|a, b| a.0.cmp(&b.0));
    let pairs: Vec<(u64, u64)> = journal.iter().map(|j| (j.1, j.2)).collect();
    let sizes = stored_by_shutter(&each, &pairs);
    (!sizes.is_empty()).then_some((iso, sizes))
}

/// Lane closeup-cal (after rig day 10, question 1): reads the receiver's
/// registry every 5 s on a thread of its own ([`stored_by_model`] with the
/// size samples) and puts the newest run of each camera and the samples into
/// the snapshot; a read that fails keeps the last good lists. Ends with the
/// connection (the snapshot is gone).
fn start_stored_reader(output: std::sync::Weak<Mutex<Snapshot>>, path: Arc<Mutex<PathBuf>>) {
    let _ = std::thread::Builder::new()
        .name("capture-stored".into())
        .spawn(move || {
            let mut cache = StoredCache::new();
            loop {
                let p = path.lock().unwrap().clone();
                let read = stored_by_model(&p, &mut cache, true);
                let Some(out) = output.upgrade() else {
                    return;
                };
                if let Ok((stored, samples)) = read {
                    let mut s = out.lock().unwrap();
                    s.stored = stored;
                    s.samples = samples;
                }
                drop(out);
                std::thread::sleep(Duration::from_secs(5));
            }
        });
}

/// Run folders' [`StoredRaws`] by the receipts' modification time, so an
/// unchanged run is not read again.
pub(crate) type StoredCache =
    BTreeMap<PathBuf, (Option<std::time::SystemTime>, Option<StoredRaws>)>;

/// The newest [`StoredRaws`] of each camera model among the registered runs,
/// and (`samples`, lane closeup-cal) the newest size sample of each camera
/// model and ISO ([`size_sample`]), each run read once and kept in `cache`
/// with its receipts' time. With `samples` false nothing more than main's
/// reading is done and the second list is empty.
fn stored_by_model(
    config_path: &Path,
    cache: &mut StoredCache,
    samples: bool,
) -> Result<(Vec<StoredRaws>, Vec<StoredRaws>)> {
    let mut found: Vec<StoredRaws> = Vec::new();
    let mut sampled: Vec<StoredRaws> = Vec::new();
    let runs = registered_runs(config_path)?;
    cache.retain(|folder, _| runs.contains(folder));
    for folder in &runs {
        let changed = folder
            .join("transfer-receipts.jsonl")
            .metadata()
            .and_then(|m| m.modified())
            .ok();
        let entry = match cache.get(folder) {
            Some((when, s)) if *when == changed => s.clone(),
            _ => {
                let s = stored_raws(folder);
                cache.insert(folder.clone(), (changed, s.clone()));
                s
            }
        };
        if let Some(s) = entry
            && !found.iter().any(|f| f.model == s.model)
        {
            found.push(s);
        }
        if !samples {
            continue;
        }
        // A run still being written is read again once it has finished.
        if let Some((_, Some(c))) = cache.get_mut(folder) {
            if c.by_shutter.is_none() && folder.join("result.json").is_file() {
                let read = size_sample(folder);
                c.iso = read.as_ref().map(|r| r.0);
                c.by_shutter = Some(read.map(|r| r.1).unwrap_or_default());
            }
            if c.by_shutter.as_ref().is_some_and(|v| !v.is_empty())
                && !sampled.iter().any(|x| x.model == c.model && x.iso == c.iso)
            {
                sampled.push(c.clone());
            }
        }
    }
    Ok((found, sampled))
}

#[derive(Clone, Default)]
pub(crate) struct Snapshot {
    pub in_progress: Option<InProgress>,
    pub stored: Vec<StoredRaws>,
    /// Lane closeup-cal (after rig day 10, `STREHL_PLAN_BYTES`): the newest
    /// size sample of each camera model and ISO ([`size_sample`]), the only
    /// runs the plan's expected size is priced from. Empty with the switch
    /// off.
    pub samples: Vec<StoredRaws>,
    /// The host's state as sent: passed through to the agent snapshot.
    pub state: Value,
    /// [`Self::state`], typed (see `capture-host.rs`). Set together with it
    /// by [`Self::set_state`].
    pub host: HostState,
    /// The state could not be read as [`HostState`]; `host` is then the
    /// default (disconnected, nothing editable).
    pub host_error: Option<String>,
    pub online: bool,
    pub observed: Option<Instant>,
    pub connection_error: Option<String>,
    pub command_error: Option<String>,
    /// The last success notice ("Request accepted"); see [`Self::notice_id`].
    pub notice: Option<String>,
    /// Counts notices set, so a reader can tell a new one from one it saw.
    pub notice_id: u64,
    pub pending: bool,
    pub receiver: Value,
    pub receiver_error: Option<String>,
    pub completed: Vec<CompletedStack>,
    /// Stopped and uncertain captures, newest first.
    pub stopped: Vec<StoppedCapture>,
    pub preview: Option<(u64, Arc<egui::ColorImage>)>,
    pub peaking: Option<(u64, Arc<crate::capture_aids::Peaking>)>,
    /// The live JPEG's histogram and clipped share, from the same image as
    /// `peaking` (an estimate, not the RAW).
    pub levels: Option<(u64, Arc<crate::capture_aids::PreviewLevels>)>,
    pub preview_error: Option<String>,
    pub handoff: Option<PathBuf>,
    /// Test shots this desktop took (bounded): kept out of the lists even
    /// on a host whose manifests cannot say so.
    pub test_runs: BTreeSet<PathBuf>,
    /// C8: the holds this desktop runs itself (`on: desktop`): its settings
    /// file, their names, its error and what its start-up sweep released
    /// (`strehl_capture::hold::desktop::Agent::status`). Never a program.
    pub holds_desktop: Value,
    /// Lane cap-words: where a hold's cap marked a recent run, from its
    /// journal ([`cap_marks_of`]); read only while the host shows a hold its
    /// cap released, and not with `STREHL_CAP_WORDS=off`.
    pub cap_marks: Vec<CapMark>,
    /// Lane no-drop (`STREHL_REQUEST_QUEUE`): the requests waiting for the
    /// one before them, and each answered request's outcome by id. Empty
    /// with the switch off.
    pub(crate) outbox: outbox::Outbox<Work>,
}
/// Lane cap-words: a run's `hold_marked` with reason `cap`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct CapMark {
    pub name: String,
    pub from_plane: u64,
    pub unix_ms: u64,
}
/// The `hold_marked` events with reason `cap` in a run's journal.
pub(crate) fn cap_marks_of(journal: &[u8]) -> Vec<CapMark> {
    const EVENT: &[u8] = b"hold_marked";
    journal
        .split(|b| *b == b'\n')
        // Review R4: only a line naming the event is parsed.
        .filter(|l| l.windows(EVENT.len()).any(|w| w == EVENT))
        .filter_map(|l| serde_json::from_slice::<Value>(l).ok())
        .filter(|e| e["event"] == "hold_marked" && e["data"]["reason"] == "cap")
        .filter_map(|e| {
            Some(CapMark {
                name: e["data"]["name"].as_str()?.to_owned(),
                from_plane: e["data"]["from_plane"].as_u64()?,
                unix_ms: e["unix_ms"].as_u64()?,
            })
        })
        .collect()
}
/// Lane cap-words: which runs to read for cap marks (the capture being
/// written, then the newest completed and stopped ones): none unless the
/// host shows a hold its cap released (and the words are on).
pub(crate) fn cap_mark_folders(s: &Snapshot) -> Vec<PathBuf> {
    let capped = s.state["holds"]["active"]
        .as_array()
        .into_iter()
        .flatten()
        .any(|a| a["ended"] == "cap");
    if !capped || !crate::capture_workspace::holds::cap::cap_words_on() {
        return Vec::new();
    }
    s.in_progress
        .iter()
        .map(|r| r.folder.clone())
        .chain(s.completed.iter().take(3).map(|c| c.folder.clone()))
        .chain(s.stopped.iter().take(3).map(|c| c.folder.clone()))
        .collect()
}
/// Whether every hold the host shows released by its cap already has its
/// mark in `s.cap_marks` (within 5 minutes of its cap): no journal need be
/// read again (review R4).
pub(crate) fn cap_marks_complete(s: &Snapshot) -> bool {
    let capped: Vec<(&str, u64)> = s.state["holds"]["active"]
        .as_array()
        .into_iter()
        .flatten()
        .filter(|a| a["ended"] == "cap")
        .filter_map(|a| Some((a["name"].as_str()?, a["until_unix_ms"].as_u64()?)))
        .collect();
    !capped.is_empty()
        && capped.iter().all(|(name, cap)| {
            s.cap_marks
                .iter()
                .any(|m| m.name == *name && m.unix_ms.abs_diff(*cap) <= 5 * 60_000)
        })
}
/// What [`read_cap_marks`] keeps of a journal: the offset read to, the marks
/// found, and the bytes it read at its start and just before the offset.
pub(crate) type CapMarkCache = HashMap<PathBuf, (u64, Vec<CapMark>, Vec<u8>)>;
/// Second look, S3: up to [`FINGERPRINT`] bytes at a journal's start and as
/// many just before `offset`: a journal replaced by other content differs in
/// them; one replaced by a longer copy of itself (the receiver's) does not.
const FINGERPRINT: u64 = 256;
fn journal_fingerprint(file: &mut std::fs::File, offset: u64) -> std::io::Result<Vec<u8>> {
    use std::io::{Read as _, Seek as _, SeekFrom};
    let n = offset.min(FINGERPRINT);
    let mut out = vec![0; 2 * n as usize];
    let (head, tail) = out.split_at_mut(n as usize);
    file.seek(SeekFrom::Start(0))?;
    file.read_exact(head)?;
    file.seek(SeekFrom::Start(offset - n))?;
    file.read_exact(tail)?;
    Ok(out)
}
/// The cap marks of `folders`' journals. Each journal is read from where
/// the last read ended, whole lines only (review R4: a journal only grows,
/// and a `hold_marked` line is never rewritten). One that shrank, or whose
/// bytes at its start or just before the offset changed (second look, S3:
/// replaced by other content), is read again from its start. `cache`: each
/// folder's offset, marks and those bytes.
pub(crate) fn read_cap_marks(folders: Vec<PathBuf>, cache: &mut CapMarkCache) -> Vec<CapMark> {
    use std::io::{Read as _, Seek as _, SeekFrom};
    const MAX_READ: u64 = 64 * 1024 * 1024;
    if folders.is_empty() {
        cache.clear();
        return Vec::new();
    }
    let mut marks = Vec::new();
    for folder in folders {
        let journal = folder.join("events.jsonl");
        let Ok(mut file) = std::fs::File::open(&journal) else {
            continue;
        };
        let Ok(len) = file.metadata().map(|m| m.len()) else {
            continue;
        };
        let entry = cache.entry(folder).or_insert((0, Vec::new(), Vec::new()));
        if len < entry.0 {
            *entry = (0, Vec::new(), Vec::new());
        } else if entry.0 > 0 {
            match journal_fingerprint(&mut file, entry.0) {
                Ok(now) if now != entry.2 => *entry = (0, Vec::new(), Vec::new()),
                Ok(_) => {}
                // Not readable now: tried again next time, nothing re-read.
                Err(_) => {
                    marks.extend(entry.1.iter().cloned());
                    continue;
                }
            }
        }
        if len > entry.0 {
            let mut bytes = Vec::new();
            let read = file.seek(SeekFrom::Start(entry.0)).and_then(|_| {
                (&mut file)
                    .take((len - entry.0).min(MAX_READ))
                    .read_to_end(&mut bytes)
            });
            if read.is_ok()
                && let Some(end) = bytes.iter().rposition(|b| *b == b'\n')
            {
                entry.1.extend(cap_marks_of(&bytes[..=end]));
                entry.0 += end as u64 + 1;
                entry.2 = journal_fingerprint(&mut file, entry.0).unwrap_or_default();
            }
        }
        marks.extend(entry.1.iter().cloned());
    }
    marks
}
/// A host is silent once its last answer is this old, longer than one late
/// reply can make it: a poll waits three seconds ([`client`]) and the next
/// follows within one, so after ten at least two polls in a row went unanswered.
pub(crate) const SILENT_AFTER: Duration = Duration::from_secs(10);
impl Snapshot {
    /// C6 step 4: why the host refused the run a flow asked for, when it
    /// did. `sequence` is the sequence the run would have been; the answer
    /// has come back as an error (the host answers a run it cannot start,
    /// such as one the PC disk cannot hold, with 409 and the reason) and the
    /// host has not moved to it. A refused run never starts: a flow fails on
    /// this at once rather than at its time limit. A request that got no
    /// answer is not a refusal: the host may have started the run.
    pub fn run_refused(&self, sequence: u64) -> Option<&str> {
        if self.pending || self.host.sequence_id.is_some_and(|q| q >= sequence) {
            return None;
        }
        self.command_error
            .as_deref()
            .filter(|e| !e.starts_with(NO_ACKNOWLEDGEMENT))
    }
    pub fn fresh(&self) -> bool {
        self.online
            && self
                .observed
                .is_some_and(|t| t.elapsed() < Duration::from_secs(5))
    }
    /// Lane qf-lightwarn: how long the host has been silent, once that is
    /// [`SILENT_AFTER`] or more. `None` before the first answer.
    pub(crate) fn silent_for(&self) -> Option<Duration> {
        self.observed
            .map(|t| t.elapsed())
            .filter(|d| *d >= SILENT_AFTER)
    }
    pub fn public(&self) -> Value {
        let mut v = self.public_before();
        // Lane closeup-cal: the runs the expected size is priced from, only
        // when there are any (with the switch off, the snapshot as before).
        if !self.samples.is_empty() {
            v["size_samples"] = Value::Array(
                self.samples
                    .iter()
                    .map(|x| {
                        json!({"folder":x.folder,"model":x.model,"iso":x.iso,"raws":x.raws,
                            "stored":x.stored,"by_shutter":x.by_shutter.as_ref().map(|b| b.iter()
                                .map(|s| json!({"shutter":s.shutter,"raws":s.raws,"stored":s.stored}))
                                .collect::<Vec<_>>())})
                    })
                    .collect(),
            );
        }
        // Lane no-drop: the requests waiting, in the order they will go,
        // only while some wait (with the switch off, none ever do).
        if !self.outbox.is_empty() {
            v["queued_requests"] = json!(self.outbox.listed());
        }
        v
    }
    /// Lane no-drop (review finding 2): a Stop, a Pause or a release can be
    /// asked for now. With the request queue they go ahead of whatever waits,
    /// so only a fresh state is needed; off, as before, nothing pending.
    pub fn takes_first(&self) -> bool {
        self.fresh() && (outbox::on() || !self.pending)
    }
    /// Lane no-drop: the answer to request `id` (see [`outbox::Outbox::outcome`]).
    pub fn outcome(&self, id: &str) -> Option<Option<&str>> {
        self.outbox.outcome(id)
    }
    fn public_before(&self) -> Value {
        json!({"online":self.fresh(),"answer_age_s":self.observed.map(|t| t.elapsed().as_secs_f64()),"state":self.state,"pending":self.pending,
            "connection_error":self.connection_error,"command_error":self.command_error,"notice":self.notice,
            "receiver":self.receiver,"receiver_error":self.receiver_error,"completed":self.completed,
            "stopped":self.stopped,"host_state_error":self.host_error,
            "preview":self.preview.as_ref().map(|(generation,image)|json!({"generation":generation,"width":image.width(),"height":image.height()})),
            "preview_levels":self.levels.as_ref().map(|(generation,l)|json!({"generation":generation,"clipped_share":l.clipped_share,
                "median":l.percentile(0.5),"caution":crate::capture_aids::PreviewLevels::CAUTION})),
            "preview_error":self.preview_error,"stored_raws":self.stored,
            "in_progress":self.in_progress.as_ref().map(|r| json!({"folder":r.folder,"idle_seconds":r.idle.as_secs_f64()}))})
    }
    /// Replaces the host's state and its typed reading together.
    pub fn set_state(&mut self, state: Value) {
        match HostState::parse(&state) {
            Ok(host) => {
                self.host = host;
                self.host_error = None;
            }
            Err(e) => {
                self.host = HostState::default();
                self.host_error = Some(format!(
                    "The camera host sent a state this desktop cannot read ({e}); update the desktop or the host"
                ));
            }
        }
        self.state = state;
    }
    pub fn request(&self, command: Command) -> Result<CommandRequest> {
        ensure!(
            self.fresh(),
            "Reconnect to the Pi before sending a camera command"
        );
        if let Some(e) = &self.host_error {
            anyhow::bail!("{e}");
        }
        Ok(CommandRequest {
            id: strehl_capture::lan::new_key()?,
            camera_revision: self
                .host
                .camera_revision
                .context("Missing camera revision")?,
            plan_revision: self.host.plan_revision.context("Missing plan revision")?,
            sequence_id: self.host.sequence_id.context("Missing sequence")?,
            command,
        })
    }
    fn set_notice(&mut self, notice: &str) {
        self.notice = Some(notice.into());
        self.notice_id += 1;
    }
}

/// How often the client asks the camera host for its state, and whether it
/// fetches the live preview (Studio 2, section 7.4). The shell chooses it
/// through [`Cadence::choose`]; the client's loop waits this long between
/// polls, so a command or a cadence change is answered at once.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Cadence {
    /// The Capture station is closed and no sequence runs: 1 Hz, no preview.
    Background,
    /// A sequence runs with the station closed: 5 Hz, no preview.
    Sequence,
    /// The Capture station is open: 5 Hz with the live preview.
    Live,
}
impl Cadence {
    pub fn choose(station_open: bool, sequence_running: bool) -> Self {
        match (station_open, sequence_running) {
            (true, _) => Self::Live,
            (false, true) => Self::Sequence,
            (false, false) => Self::Background,
        }
    }
    pub fn interval(self) -> Duration {
        match self {
            Self::Background => Duration::from_millis(1000),
            Self::Sequence | Self::Live => Duration::from_millis(200),
        }
    }
    pub fn preview(self) -> bool {
        self == Self::Live
    }
    fn code(self) -> u8 {
        match self {
            Self::Background => 0,
            Self::Sequence => 1,
            Self::Live => 2,
        }
    }
    fn from_code(code: u8) -> Self {
        match code {
            0 => Self::Background,
            1 => Self::Sequence,
            _ => Self::Live,
        }
    }
}

/// Test shots remembered by the desktop, so a host without the capture kind
/// cannot list them; the newest few are enough.
const TEST_RUNS_KEPT: usize = 32;

/// Lane no-drop: `Clone` so a request can wait in [`outbox::Outbox`]; never
/// `Debug` (a configuration carries the pairing key).
#[derive(Clone)]
pub(crate) enum Work {
    Command(CommandRequest),
    Configure(Config),
    StartReceiver,
    Storage {
        folder: PathBuf,
        compress_raw: bool,
    },
    Handoff(PathBuf),
    /// The cadence changed: poll now rather than at the old interval's end.
    /// Not a request: it neither waits for nor sets `pending`.
    Cadence,
}
pub(crate) struct Connection {
    shared: Arc<Mutex<Snapshot>>,
    sender: mpsc::SyncSender<Work>,
    /// [`Cadence`], read by the client thread before every wait.
    cadence: Arc<AtomicU8>,
    /// A fixture's state stays fresh: it has no client thread.
    fixture: bool,
    /// Lane hold-close: the desktop's holds agent, once the client thread
    /// has started it, so a close can give its holds back.
    holds: Arc<OnceLock<Arc<HoldAgent>>>,
    /// Lane no-drop: the link the agent posts through, once the client
    /// thread has made it, so a close can say this desktop is leaving.
    link: Arc<OnceLock<Arc<hold_link::HoldLink>>>,
    /// Lane no-drop: a test's connection, with no client thread; its first
    /// request goes straight to the inbox and [`Connection::replace`] hands
    /// it the next one waiting.
    detached: bool,
}
type HoldAgent = strehl_capture::hold::desktop::Agent;
pub(crate) use strehl_capture::hold::desktop::CloseState as HoldCloseState;
/// Lane hold-close: `STREHL_HOLD_CLOSE`'s value turns the close's give-back
/// off only when it is `off` (any case).
pub(crate) fn hold_close_off(value: Option<&str>) -> bool {
    value.is_some_and(|v| v.trim().eq_ignore_ascii_case("off"))
}
impl Connection {
    /// Lane hold-close: this desktop is closing. Gives back the holds this
    /// desktop has applied that the host shows standing or is releasing, the
    /// host told after each succeeded (see the agent); the names and how long to
    /// wait at most for [`Connection::close_holds_state`]. `None`: nothing
    /// to wait for (no agent, or nothing held and nothing being released).
    /// `STREHL_HOLD_CLOSE=off`: a close as before this lane (the process ends
    /// and its watchdog helper releases; the host takes the desktop as lost).
    pub fn begin_close_holds(&self) -> Option<(Vec<String>, Duration)> {
        if hold_close_off(std::env::var("STREHL_HOLD_CLOSE").ok().as_deref()) {
            return None;
        }
        let (names, wait) = self.holds.get()?.begin_close();
        (!wait.is_zero()).then_some((names, wait))
    }
    /// Lane hold-close: see [`strehl_capture::hold::desktop::Agent::close_state`].
    pub fn close_holds_state(&self) -> HoldCloseState {
        self.holds
            .get()
            .map_or(HoldCloseState::Confirmed, |a| a.close_state())
    }
    /// Lane no-drop (`STREHL_HOLD_LEAVING`): the close's last step, after
    /// its give-back: tells the host, on a thread of its own, that this
    /// desktop runs no holds now (see [`hold_link`]). `None`: nothing was
    /// posted; else the flag set once it has been posted or has failed.
    pub fn begin_leaving(&self) -> Option<Arc<std::sync::atomic::AtomicBool>> {
        self.link.get()?.begin_leaving()
    }
    /// A fixture's connection: it sends nothing, and nothing drives the
    /// camera from it.
    pub fn is_fixture(&self) -> bool {
        self.fixture
    }
    pub fn start(config: Config, path: PathBuf, ctx: egui::Context) -> Result<Self> {
        let shared = Arc::new(Mutex::new(Snapshot::default()));
        let (sender, receiver) = mpsc::sync_channel(2);
        let output = shared.clone();
        // Live until told otherwise: the cadence today's screen always had.
        let cadence = Arc::new(AtomicU8::new(Cadence::Live.code()));
        let thread_cadence = cadence.clone();
        let holds = Arc::new(OnceLock::new());
        let thread_holds = holds.clone();
        let link = Arc::new(OnceLock::new());
        let thread_link = link.clone();
        std::thread::Builder::new()
            .name("strehl-capture-client".into())
            .spawn(move || {
                if let Err(error) = run(
                    config,
                    path,
                    &output,
                    receiver,
                    &thread_cadence,
                    &ctx,
                    &thread_holds,
                    &thread_link,
                ) {
                    output.lock().unwrap().connection_error = Some(format!("{error:#}"));
                    ctx.request_repaint();
                }
            })?;
        Ok(Self {
            shared,
            sender,
            cadence,
            fixture: false,
            holds,
            link,
            detached: false,
        })
    }
    pub fn cadence(&self) -> Cadence {
        Cadence::from_code(self.cadence.load(Ordering::Relaxed))
    }
    /// Sets how often the host is polled; a change wakes the client.
    pub fn set_cadence(&self, cadence: Cadence) {
        if self.cadence.swap(cadence.code(), Ordering::Relaxed) != cadence.code() {
            // Best effort: a full channel already wakes the client.
            let _ = self.sender.try_send(Work::Cadence);
        }
    }
    /// Keeps a run that is not a stack (a test shot this desktop took, or a
    /// calibration survey it stopped waiting for) out of the completed and
    /// stopped lists and out of following, whatever its manifest says.
    pub fn mark_test_run(&self, folder: PathBuf) {
        let mut s = self.shared.lock().unwrap();
        s.test_runs.insert(folder);
        while s.test_runs.len() > TEST_RUNS_KEPT {
            let first = s.test_runs.iter().next().cloned().unwrap();
            s.test_runs.remove(&first);
        }
        let runs = s.test_runs.clone();
        s.completed.retain(|c| !runs.contains(&c.folder));
        s.stopped.retain(|c| !runs.contains(&c.folder));
    }
    pub fn snapshot(&self) -> Snapshot {
        let mut s = self.shared.lock().unwrap().clone();
        // A fixture's host always answers, but for the one that is silent.
        if self.fixture && s.silent_for().is_none() {
            s.observed = Some(Instant::now());
        }
        s
    }
    /// A request is waiting for its answer now (not as of a snapshot taken
    /// earlier in the same poll).
    pub fn pending(&self) -> bool {
        self.shared.lock().unwrap().pending
    }
    fn send(&self, work: Work) -> Result<()> {
        if outbox::on() {
            return self.send_in_order(work, None);
        }
        let mut s = self.shared.lock().unwrap();
        ensure!(!s.pending, "Wait for the previous control request");
        self.sender
            .try_send(work)
            .context("Capture connection is unavailable")?;
        s.pending = true;
        s.command_error = None;
        s.notice = None;
        Ok(())
    }
    /// Lane no-drop: every request waits in [`Snapshot::outbox`] and the
    /// client thread takes it from there in order; the channel only wakes
    /// the thread. A request made while another is pending is not refused.
    fn send_in_order(&self, work: Work, owner: Option<u64>) -> Result<()> {
        let (id, words, kind) = describe(&work);
        // Second review, finding A: a Stop, a Pause or a release is never a
        // pass's, so a pass's end never takes it out of the line.
        let owner = owner.filter(|_| kind == outbox::Kind::Ordinary);
        let key = match &work {
            Work::Command(r) => serde_json::to_string(&r.command).unwrap_or_default(),
            _ => words.clone(),
        };
        let mut s = self.shared.lock().unwrap();
        let behind = s.pending;
        let tag = id
            .as_deref()
            .map_or(String::new(), |i| format!(" ({})", outbox::short(i)));
        // A test's connection has no client thread: the first request goes
        // to its inbox as the client thread would take it.
        if self.detached && !behind {
            if let Work::Command(r) = &work {
                s.outbox.in_flight_made = Some((r.camera_revision, r.plan_revision));
            }
            self.sender
                .try_send(work)
                .context("Capture connection is unavailable")?;
            s.outbox.sending = true;
            s.pending = true;
            s.command_error = None;
            s.notice = None;
            outbox::log(&format!("sent {words}{tag}"));
            return Ok(());
        }
        let waiting = s.outbox.len();
        let pushed = s.outbox.push(outbox::Waiting {
            work,
            kind,
            key,
            id: id.clone(),
            owner,
            since: Instant::now(),
            words: words.clone(),
            behind,
        });
        let (kept, taken) = match pushed {
            Ok(v) => v,
            Err(why) => {
                outbox::log(&format!("refused {words}{tag}: {why}"));
                anyhow::bail!("{why}");
            }
        };
        for t in &taken {
            outbox::log(&format!("not sent {}: {}", t.words, t.why));
        }
        if !kept {
            outbox::log(&format!("kept once {words}{tag}: the same request waits"));
            return Ok(());
        }
        if !self.detached
            && let Err(mpsc::TrySendError::Disconnected(_)) = self.sender.try_send(Work::Cadence)
        {
            s.outbox.take_last();
            outbox::log(&format!(
                "refused {words}{tag}: the capture connection is closed"
            ));
            anyhow::bail!("Capture connection is unavailable");
        }
        s.pending = true;
        s.command_error = None;
        s.notice = None;
        if behind {
            outbox::log(&format!(
                "queued {words}{tag} behind {waiting} waiting and one sent"
            ));
        } else {
            outbox::log(&format!("sent {words}{tag}"));
        }
        Ok(())
    }
    pub fn command(&self, request: CommandRequest) -> Result<()> {
        self.send(Work::Command(request))
    }
    /// Lane no-drop: [`Self::command`] for a calibration pass, `owner` its
    /// number: what still waits when the pass ends is not sent
    /// ([`Self::drop_owned`]). With the switch off, [`Self::command`].
    pub fn command_owned(&self, request: CommandRequest, owner: u64) -> Result<()> {
        if outbox::on() {
            self.send_in_order(Work::Command(request), Some(owner))
        } else {
            self.command(request)
        }
    }
    /// Lane no-drop: the pass `owner` ended; its requests still waiting are
    /// not sent (each logged, each caller answered).
    pub fn drop_owned(&self, owner: u64, why: &str) -> Vec<outbox::NotSent> {
        let mut s = self.shared.lock().unwrap();
        let dropped = s.outbox.drop_owner(owner, why);
        for d in &dropped {
            outbox::log(&format!("not sent {}: {}", d.words, d.why));
        }
        s.pending = s.outbox.sending || !s.outbox.is_empty();
        dropped
    }
    pub fn configure(&self, config: Config) -> Result<()> {
        self.send(Work::Configure(config))
    }
    pub fn start_receiver(&self) -> Result<()> {
        self.send(Work::StartReceiver)
    }
    pub fn handoff(&self, folder: PathBuf) -> Result<()> {
        self.send(Work::Handoff(folder))
    }
    pub fn take_handoff(&self) -> Option<PathBuf> {
        self.shared.lock().unwrap().handoff.take()
    }
    pub fn storage(&self, folder: PathBuf, compress_raw: bool) -> Result<()> {
        self.send(Work::Storage {
            folder,
            compress_raw,
        })
    }
}

/// Lane no-drop: a request's id, its words for the log and its place in line.
fn describe(work: &Work) -> (Option<String>, String, outbox::Kind) {
    match work {
        Work::Command(r) => (
            Some(r.id.clone()),
            outbox::words(&r.command),
            outbox::kind_of(&r.command),
        ),
        Work::Configure(_) => (
            None,
            "configure the connection".into(),
            outbox::Kind::Ordinary,
        ),
        Work::StartReceiver => (None, "start the receiver".into(), outbox::Kind::Ordinary),
        Work::Storage { .. } => (
            None,
            "storage for new stacks".into(),
            outbox::Kind::Ordinary,
        ),
        Work::Handoff(_) => (
            None,
            "hand a capture to Projects".into(),
            outbox::Kind::Ordinary,
        ),
        Work::Cadence => (None, "cadence".into(), outbox::Kind::Ordinary),
    }
}

/// Lane no-drop: the client thread's next request from the line, if one
/// waits; what waited too long is answered as not sent. A request made
/// behind another goes with new revisions only when the change since it was
/// made is this desktop's own (review finding 1): it was made at the
/// revisions this desktop's last answered request was made at, and the
/// host's state still shows those that request caused. Any other change, by
/// another controller, leaves it its own, and the host refuses it as on main.
fn take_waiting(output: &Mutex<Snapshot>) -> Option<Work> {
    let mut s = output.lock().unwrap();
    let (next, late) = s.outbox.next(Instant::now());
    for l in &late {
        outbox::log(&format!("not sent {}: {}", l.words, l.why));
        s.command_error = Some(format!("Not sent ({}): {}", l.words, l.why));
    }
    let Some(w) = next else {
        if !late.is_empty() {
            s.pending = s.outbox.sending;
        }
        return None;
    };
    s.outbox.sending = true;
    s.pending = true;
    let mut work = w.work;
    s.outbox.in_flight_made = None;
    if let Work::Command(r) = &mut work {
        let made = (r.camera_revision, r.plan_revision);
        let now = s.host.camera_revision.zip(s.host.plan_revision);
        match s.outbox.own {
            Some((base, caused)) if w.behind && made == base && now == Some(caused) => {
                (r.camera_revision, r.plan_revision) = caused;
                s.outbox.in_flight_made = Some(base);
            }
            _ => s.outbox.in_flight_made = Some(made),
        }
    }
    Some(work)
}

/// What a [`Connection::detached`] was asked to send.
#[cfg(test)]
pub(crate) struct TestInbox(mpsc::Receiver<Work>);

#[cfg(test)]
impl TestInbox {
    /// The next camera command sent, if any.
    pub fn command(&self) -> Option<CommandRequest> {
        loop {
            match self.0.try_recv().ok()? {
                Work::Command(request) => return Some(request),
                _ => continue,
            }
        }
    }
}

impl Connection {
    /// A connection without a client thread that shows `snapshot` and sends
    /// nothing (every request fails as "unavailable"): the offscreen
    /// fixtures (`--capture-fixture`).
    pub fn fixture(snapshot: Snapshot) -> Self {
        let (sender, _) = mpsc::sync_channel(1);
        Self {
            shared: Arc::new(Mutex::new(snapshot)),
            sender,
            cadence: Arc::new(AtomicU8::new(Cadence::Live.code())),
            fixture: true,
            holds: Arc::new(OnceLock::new()),
            link: Arc::new(OnceLock::new()),
            detached: false,
        }
    }
}

#[cfg(test)]
impl Connection {
    /// A connection without a client thread, showing `snapshot`; what it is
    /// asked to send waits in the inbox.
    pub fn detached(snapshot: Snapshot) -> (Self, TestInbox) {
        let (sender, receiver) = mpsc::sync_channel(8);
        (
            Self {
                shared: Arc::new(Mutex::new(snapshot)),
                sender,
                cadence: Arc::new(AtomicU8::new(Cadence::Live.code())),
                fixture: false,
                holds: Arc::new(OnceLock::new()),
                link: Arc::new(OnceLock::new()),
                detached: true,
            },
            TestInbox(receiver),
        )
    }
    /// Lane no-drop: the host's answer to request `id`, as the client thread
    /// would keep it (`None`: accepted).
    pub fn answer(&self, id: &str, error: Option<&str>) {
        self.shared
            .lock()
            .unwrap()
            .outbox
            .answer(Some(id), error.map(str::to_owned));
    }
    /// Replaces the snapshot, as the client thread would after a poll.
    /// Lane no-drop, switch on: the requests still waiting stay waiting, and
    /// when the new snapshot has nothing pending (the one sent has its
    /// answer) the next one goes to the inbox, as the client thread would
    /// take it.
    pub fn replace(&self, snapshot: Snapshot) {
        self.replace_as(snapshot, false);
    }
    /// Lane no-drop: [`Self::replace`] with the new state as the host's reply
    /// to the request in flight (its revisions caused by this desktop), not a
    /// poll that may show another controller's change.
    pub fn answered(&self, snapshot: Snapshot) {
        self.replace_as(snapshot, true);
    }
    fn replace_as(&self, snapshot: Snapshot, reply: bool) {
        let mut s = self.shared.lock().unwrap();
        if !outbox::on() {
            *s = snapshot;
            return;
        }
        let mut line = std::mem::take(&mut s.outbox);
        *s = snapshot;
        line.own = match (reply, line.in_flight_made) {
            (true, Some(made)) => s
                .host
                .camera_revision
                .zip(s.host.plan_revision)
                .map(|now| (made, now)),
            _ => None,
        };
        line.in_flight_made = None;
        line.sending = s.pending;
        s.outbox = line;
        if !s.pending {
            drop(s);
            let next = take_waiting(&self.shared);
            if let Some(work) = next {
                let _ = self.sender.try_send(work);
            }
        }
    }
}

fn client() -> Result<Client> {
    Ok(Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .connect_timeout(Duration::from_secs(1))
        .timeout(Duration::from_secs(3))
        .build()?)
}
fn read_response(response: Response, limit: u64) -> Result<Vec<u8>> {
    ensure!(
        response.status().is_success(),
        "Server refused request (HTTP {})",
        response.status()
    );
    let mut bytes = Vec::new();
    response.take(limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 <= limit,
        "Response exceeds the capture preview limit"
    );
    Ok(bytes)
}
fn get_json(client: &Client, base: &str, path: &str, key: &str) -> Result<Value> {
    Ok(serde_json::from_slice(&read_response(
        client
            .get(format!("{base}{path}"))
            .bearer_auth(key)
            .send()?,
        1024 * 1024,
    )?)?)
}
/// A command that got no answer: the host may have acted on it.
pub(crate) const NO_ACKNOWLEDGEMENT: &str =
    "No acknowledgement; request was not retried. Check camera status before trying again";
fn post_json(
    client: &Client,
    base: &str,
    path: &str,
    key: &str,
    value: &impl Serialize,
) -> Result<Value> {
    // There is intentionally no retry loop here. An unanswered exposure request
    // may have succeeded; read state and explicitly recover instead of replaying.
    let response = client
        .post(format!("{base}{path}"))
        .bearer_auth(key)
        .json(value)
        .send()
        .context(NO_ACKNOWLEDGEMENT)?;
    let status = response.status();
    let mut bytes = Vec::new();
    response.take(1024 * 1024 + 1).read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= 1024 * 1024, "Oversized command reply");
    let value: Value = serde_json::from_slice(&bytes)?;
    ensure!(
        status.is_success(),
        "{}",
        value["error"]
            .as_str()
            .unwrap_or("Request refused; refresh state and try again")
    );
    Ok(value)
}
/// Error correction: hands the in-capture checker's verdicts to this PC's
/// receiver, where the camera host reads them by group.
pub(crate) fn post_verdicts(config: &Config, run: &str, verdicts: &[Value]) -> Result<()> {
    let (settings, url) = receiver_config(config)?;
    post_json(
        &client()?,
        &url,
        &format!("/api/runs/{run}/verdicts"),
        &settings.key,
        &json!({"verdicts":verdicts}),
    )?;
    Ok(())
}
fn receiver_config(config: &Config) -> Result<(ReceiverConfig, String)> {
    let value: ReceiverConfig = serde_json::from_slice(&read_file(&config.receiver_config, 65536)?)
        .context("Read this PC's receiver settings")?;
    ensure!(
        value.bind.ip().is_unspecified() || value.bind.ip().is_loopback(),
        "Receiver must also listen on loopback for native settings"
    );
    Ok((
        value.clone(),
        format!("http://127.0.0.1:{}", value.bind.port()),
    ))
}
/// Session-hold round 2: `capture_json` is this desktop's Capture settings;
/// the receiver sweeps their hold records once it has its port.
fn start_receiver(config: &Config, client: &Client, capture_json: &Path) -> Result<()> {
    let (settings, url) = receiver_config(config)?;
    if get_json(client, &url, "/api/status", &settings.key).is_ok() {
        return Ok(());
    }
    let parent = config
        .receiver_config
        .parent()
        .context("Receiver settings directory")?;
    let log = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(parent.join("strehl-receiver.log"))?;
    let mut process = std::process::Command::new(std::env::current_exe()?);
    process
        .args(["--capture-receiver", "--config"])
        .arg(&config.receiver_config)
        .arg("--capture-settings")
        .arg(capture_json)
        .stdin(std::process::Stdio::null())
        .stdout(log.try_clone()?)
        .stderr(log);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        process.creation_flags(0x08000000 | 0x00000200); // no console; separate Ctrl-C group
    }
    let mut child = process.spawn().context("Start background receiver")?;
    // Reap only our own child, without tying its lifetime to the editing window.
    std::thread::spawn(move || {
        let _ = child.wait();
    });
    Ok(())
}

#[allow(clippy::too_many_arguments)]
fn run(
    mut config: Config,
    path: PathBuf,
    output: &Arc<Mutex<Snapshot>>,
    requests: mpsc::Receiver<Work>,
    cadence: &AtomicU8,
    ctx: &egui::Context,
    agent: &OnceLock<Arc<HoldAgent>>,
    link_out: &OnceLock<Arc<hold_link::HoldLink>>,
) -> Result<()> {
    let client = client()?;
    let mut configured = config.normalize().is_ok();
    let mut receiver_due = Instant::now();
    let mut history_due = Instant::now();
    let mut stored_cache = StoredCache::new();
    let mut kind_cache = KindCache::new();
    let mut cap_cache = CapMarkCache::new();
    let mut last_preview = None;
    // C8: the holds this desktop runs when the host asks; its start-up
    // sweep releases what a previous run of this desktop left held.
    // Lane no-drop: with the request queue on, requests come from the
    // snapshot's line in order, and the log gets each request and each hold
    // answer. Off: the channel alone, no log lines, as before.
    let queue_on = outbox::on();
    let leave_on = hold_link::leaving_on();
    let mut poster = strehl_capture::hold::desktop::http_poster();
    // The link wraps the agent's poster for the log and the leaving
    // heartbeat; with both switches off the agent posts as before.
    if queue_on || leave_on {
        let link = hold_link::HoldLink::new(poster, queue_on, leave_on);
        poster = link.poster();
        let _ = link_out.set(link);
    }
    let holds = Arc::new(HoldAgent::start(holds_agent_config(&path), poster));
    // Lane hold-close: a close gives back through it.
    let _ = agent.set(holds.clone());
    let mut holds_due = Instant::now();
    // Lane closeup-cal (after rig day 10, question 1): with the size samples
    // on, the registry is read on a thread of its own, never on this one,
    // which polls the host and so feeds the holds agent its requests. Off,
    // it is read here as before.
    let sizes_on = plan_bytes_on();
    let receiver_path = Arc::new(Mutex::new(config.receiver_config.clone()));
    if sizes_on {
        start_stored_reader(Arc::downgrade(output), receiver_path.clone());
    }
    loop {
        let pace = Cadence::from_code(cadence.load(Ordering::Relaxed));
        let got = match queue_on.then(|| take_waiting(output)).flatten() {
            Some(work) => Ok(work),
            None => match requests.recv_timeout(pace.interval()) {
                // A wake for a request just put in line: take it now.
                Ok(Work::Cadence) if queue_on => Ok(take_waiting(output).unwrap_or(Work::Cadence)),
                other => other,
            },
        };
        match got {
            Err(mpsc::RecvTimeoutError::Disconnected) => return Ok(()),
            Err(mpsc::RecvTimeoutError::Timeout) => {}
            Ok(Work::Cadence) => {}
            Ok(work) => {
                let described = queue_on.then(|| describe(&work));
                // Lane no-drop: the revisions the host's reply to this
                // desktop's own request showed (review finding 1).
                let mut caused: Option<(u64, u64)> = None;
                let result = (|| -> Result<&str> {
                    match work {
                        Work::Command(request) => {
                            ensure!(configured, "Configure the Pi connection first");
                            let reply = post_json(
                                &client,
                                &config.controller,
                                "/api/command",
                                &config.pairing_key,
                                &request,
                            )?;
                            if let Some(live) =
                                reply.get("state").filter(|v| v["camera_revision"].is_u64())
                            {
                                let mut s = output.lock().unwrap();
                                s.set_state(live.clone());
                                s.observed = Some(Instant::now());
                                s.online = true;
                                s.connection_error = None;
                                caused = s.host.camera_revision.zip(s.host.plan_revision);
                            }
                            Ok("Request accepted")
                        }
                        Work::Configure(mut next) => {
                            next.normalize()?;
                            save_json(&path, &next)?;
                            config = next;
                            *receiver_path.lock().unwrap() = config.receiver_config.clone();
                            configured = true;
                            last_preview = None;
                            let mut s = output.lock().unwrap();
                            s.set_state(Value::Null);
                            s.preview = None;
                            s.online = false;
                            Ok("Connection saved")
                        }
                        Work::StartReceiver => {
                            start_receiver(&config, &client, &path)?;
                            Ok("Receiver started or already available")
                        }
                        Work::Storage {
                            folder,
                            compress_raw,
                        } => {
                            let (settings, url) = receiver_config(&config)?;
                            post_json(
                                &client,
                                &url,
                                "/api/folder",
                                &settings.key,
                                &json!({"folder":folder,"compress_raw":compress_raw}),
                            )?;
                            Ok("Storage saved for new stacks; active stacks keep their destination")
                        }
                        Work::Handoff(folder) => {
                            let tests = output.lock().unwrap().test_runs.clone();
                            let registered = registered_runs(&config.receiver_config)?;
                            ensure!(
                                registered.contains(&folder) && !tests.contains(&folder),
                                "Choose a capture registered with this receiver"
                            );
                            let notice = if verify_completed(&folder).is_ok() {
                                "Completed capture ready for Projects"
                            } else {
                                verify_stopped(&folder).context(
                                    "Choose a completed or stopped capture registered with this receiver",
                                )?;
                                "Stopped capture ready for Projects"
                            };
                            output.lock().unwrap().handoff = Some(folder);
                            Ok(notice)
                        }
                        Work::Cadence => Ok("Cadence changed"),
                    }
                })();
                let mut s = output.lock().unwrap();
                s.pending = false;
                if let Some((id, words, _)) = described {
                    // Lane no-drop: its caller's answer, the log's line, and
                    // pending while more wait.
                    let tag = id
                        .as_deref()
                        .map_or(String::new(), |i| format!(" ({})", outbox::short(i)));
                    let error = result.as_ref().err().map(|e| format!("{e:#}"));
                    match &error {
                        None => outbox::log(&format!("accepted {words}{tag}")),
                        Some(e) => outbox::log(&format!("refused {words}{tag}: {e}")),
                    }
                    // What this desktop's own accepted request changed, for
                    // those made at the same revisions behind it.
                    s.outbox.own = match (error.is_none(), s.outbox.in_flight_made, caused) {
                        (true, Some(made), Some(now)) => Some((made, now)),
                        _ => None,
                    };
                    s.outbox.in_flight_made = None;
                    s.outbox.answer(id.as_deref(), error);
                    s.outbox.sending = false;
                    s.pending = !s.outbox.is_empty();
                }
                match result {
                    Ok(notice) => s.set_notice(notice),
                    Err(e) => s.command_error = Some(format!("{e:#}")),
                }
                receiver_due = Instant::now();
            }
        }
        if configured {
            match get_json(
                &client,
                &config.controller,
                "/api/state",
                &config.pairing_key,
            )
            .and_then(|state| {
                ensure!(
                    state["camera_revision"].is_u64(),
                    "Unexpected camera state response"
                );
                Ok(state)
            }) {
                Ok(state) => {
                    let generation = state["preview"]["generation"].as_u64();
                    let available = state["preview"]["available"] == true;
                    holds.observe(&state, &config.controller, &config.pairing_key);
                    if queue_on {
                        let asked = output.lock().unwrap().outbox.new_hold_requests(&state);
                        for line in asked {
                            outbox::log(&line);
                        }
                    }
                    let holds_status = (holds_due <= Instant::now()).then(|| {
                        holds_due = Instant::now() + Duration::from_secs(2);
                        holds.status()
                    });
                    {
                        let mut s = output.lock().unwrap();
                        if let Some(status) = holds_status {
                            s.holds_desktop = status;
                        }
                        s.set_state(state);
                        s.online = true;
                        s.observed = Some(Instant::now());
                        s.connection_error = None;
                    }
                    // No preview is fetched while nobody shows it.
                    if pace.preview() && available && generation != last_preview {
                        let preview = (|| -> Result<egui::ColorImage> {
                            let bytes = read_response(
                                client
                                    .get(format!("{}/api/preview", config.controller))
                                    .bearer_auth(&config.pairing_key)
                                    .send()?,
                                8 * 1024 * 1024,
                            )?;
                            let mut reader = image::ImageReader::with_format(
                                std::io::Cursor::new(bytes),
                                image::ImageFormat::Jpeg,
                            );
                            let mut limits = image::Limits::default();
                            limits.max_image_width = Some(8192);
                            limits.max_image_height = Some(8192);
                            limits.max_alloc = Some(128 * 1024 * 1024);
                            reader.limits(limits);
                            let rgb = reader.decode()?.to_rgb8();
                            Ok(egui::ColorImage::from_rgb(
                                [rgb.width() as usize, rgb.height() as usize],
                                rgb.as_raw(),
                            ))
                        })();
                        let peaks = preview
                            .as_ref()
                            .ok()
                            .map(crate::capture_aids::Peaking::analyze);
                        let levels = preview
                            .as_ref()
                            .ok()
                            .map(crate::capture_aids::PreviewLevels::analyze);
                        let mut s = output.lock().unwrap();
                        match preview {
                            Ok(image) => {
                                s.peaking = peaks.map(|p| (generation.unwrap_or(0), Arc::new(p)));
                                s.levels = levels.map(|l| (generation.unwrap_or(0), Arc::new(l)));
                                s.preview = Some((generation.unwrap_or(0), Arc::new(image)));
                                s.preview_error = None;
                                last_preview = generation;
                            }
                            Err(e) => s.preview_error = Some(format!("{e:#}")),
                        }
                    }
                }
                Err(error) => {
                    let mut s = output.lock().unwrap();
                    s.online = false;
                    s.connection_error = Some(format!("{error:#}"));
                }
            }
        }
        if Instant::now() >= receiver_due {
            let tests = output.lock().unwrap().test_runs.clone();
            let mut in_progress = in_progress_run(&config.receiver_config).unwrap_or(None);
            if let Some(run) = &mut in_progress {
                run.test = tests.contains(&run.folder) || is_test_run(&run.folder, &mut kind_cache);
            }
            output.lock().unwrap().in_progress = in_progress;
            // Lane cap-words: where a hold's cap marked the stack.
            // Only a journal's new bytes, and nothing once every capped
            // hold's mark is found (review R4).
            let (folders, complete) = {
                let s = output.lock().unwrap();
                (cap_mark_folders(&s), cap_marks_complete(&s))
            };
            if !complete {
                let marks = read_cap_marks(folders, &mut cap_cache);
                output.lock().unwrap().cap_marks = marks;
            }
            let result = receiver_config(&config)
                .and_then(|(settings, url)| get_json(&client, &url, "/api/status", &settings.key));
            let mut s = output.lock().unwrap();
            match result {
                Ok(receiver) => {
                    s.receiver = receiver;
                    s.receiver_error = None;
                }
                Err(e) => {
                    s.receiver = Value::Null;
                    s.receiver_error = Some(format!("{e:#}"));
                }
            }
            receiver_due = Instant::now() + Duration::from_secs(2);
        }
        if Instant::now() >= history_due {
            let tests = output.lock().unwrap().test_runs.clone();
            let (completed, stopped) =
                finished_captures(&config.receiver_config, &tests).unwrap_or_default();
            let stored = (!sizes_on).then(|| {
                stored_by_model(&config.receiver_config, &mut stored_cache, false)
                    .map(|r| r.0)
                    .unwrap_or_default()
            });
            let mut s = output.lock().unwrap();
            s.completed = completed;
            s.stopped = stopped;
            if let Some(stored) = stored {
                s.stored = stored;
            }
            drop(s);
            history_due = Instant::now() + Duration::from_secs(5);
        }
        ctx.request_repaint();
    }
}

fn read_file(path: &Path, max: u64) -> Result<Vec<u8>> {
    let mut bytes = Vec::new();
    std::fs::File::open(path)?
        .take(max + 1)
        .read_to_end(&mut bytes)?;
    ensure!(bytes.len() as u64 <= max, "Capture metadata too large");
    Ok(bytes)
}
/// Handoff trusts the receiver's durable checksum acknowledgements and rechecks
/// completeness and file lengths. RAW decoding independently verifies archives.
pub(crate) fn verify_completed(folder: &Path) -> Result<CompletedStack> {
    let result: Value = serde_json::from_slice(&read_file(&folder.join("result.json"), 65536)?)?;
    ensure!(
        result["outcome"] == "complete" && result["raw_file_verification"] == "pc-durable-sha256",
        "Capture is not durably complete"
    );
    let manifest: Value =
        serde_json::from_slice(&read_file(&folder.join("manifest.json"), 4 * 1024 * 1024)?)?;
    ensure!(
        !not_a_stack_kind(&manifest),
        "A test shot or a calibration survey is not a stack"
    );
    let planes = manifest["focus_positions"]
        .as_array()
        .context("Missing focal planes")?
        .len();
    let shots = manifest["camera"]["pixel_shift_shots"]
        .as_u64()
        .unwrap_or(1) as usize;
    ensure!(
        planes > 0 && planes <= 65536 && matches!(shots, 1 | 4 | 16),
        "Invalid capture count"
    );
    ensure!(
        result["completed_camera_events"].as_u64() == Some(planes as u64),
        "Incomplete focal planes"
    );
    let mut receipts = BTreeMap::new();
    for line in read_file(&folder.join("transfer-receipts.jsonl"), 64 * 1024 * 1024)?
        .split(|b| *b == b'\n')
        .filter(|l| !l.is_empty())
    {
        let r: Value = serde_json::from_slice(line)?;
        if let Some(name) = r["logical_name"].as_str().filter(|n| n.ends_with(".ARW")) {
            receipts.insert(name.to_owned(), r);
        }
    }
    // Error correction can take a plane's group again during the capture, so
    // a complete run has at least one group a plane, in whole groups, with
    // every RAW it numbered received.
    let frames = receipts.len();
    ensure!(
        frames >= planes * shots && frames.is_multiple_of(shots),
        "Incomplete RAW receipts"
    );
    for ordinal in 1..=frames {
        let name = format!("frame-{ordinal:06}.ARW");
        let r = receipts.get(&name).context("Missing RAW member")?;
        ensure!(
            r["durable"] == true
                && r["ok"] == true
                && r["sha256"].as_str().is_some_and(|h| h.len() == 64),
            "RAW has no durable receipt"
        );
        let stored = match r["storage_encoding"].as_str() {
            Some("strehl-archive-v1" | "strehl-archive-v2") => format!("{name}.straw"),
            Some("identity") | None => name,
            _ => anyhow::bail!("Unknown RAW storage format"),
        };
        let file = folder.join(stored);
        ensure!(
            file.canonicalize()?.parent() == Some(folder.canonicalize()?.as_path()),
            "RAW escapes capture folder"
        );
        let expected = r["storage_bytes"]
            .as_u64()
            .or_else(|| r["bytes"].as_u64())
            .context("Missing RAW length")?;
        ensure!(
            expected > 0 && file.metadata()?.len() == expected,
            "RAW length changed after receipt"
        );
    }
    Ok(CompletedStack {
        folder: folder.to_owned(),
        frames,
        planes,
        shots_per_plane: shots,
    })
}
/// The relaxed check for a capture that ended early (see [`StoppedCapture`]):
/// its result says `stopped` or `uncertain`, it is not a test shot, the
/// camera completed at least one plane, and at least one RAW has a durable
/// receipt with its file at the recorded length. Unlike
/// [`verify_completed`] it does not require every planned plane or a
/// gapless set of RAWs; it counts what it could not verify instead.
pub(crate) fn verify_stopped(folder: &Path) -> Result<StoppedCapture> {
    let result: Value = serde_json::from_slice(&read_file(&folder.join("result.json"), 65536)?)?;
    let outcome = result["outcome"].as_str().unwrap_or_default().to_owned();
    ensure!(
        matches!(outcome.as_str(), "stopped" | "uncertain"),
        "Not a stopped capture"
    );
    let manifest: Value =
        serde_json::from_slice(&read_file(&folder.join("manifest.json"), 4 * 1024 * 1024)?)?;
    ensure!(
        !not_a_stack_kind(&manifest),
        "A test shot or a calibration survey is not a stack"
    );
    let planes = result["completed_camera_events"].as_u64().unwrap_or(0) as usize;
    ensure!(planes > 0, "No focal plane was captured");
    let shots = manifest["camera"]["pixel_shift_shots"]
        .as_u64()
        .or_else(|| manifest["pixel_shift_shots"].as_u64())
        .unwrap_or(1) as usize;
    let canonical = folder.canonicalize()?;
    let (mut frames, mut unverified) = (0, 0);
    let mut seen = BTreeSet::new();
    for line in read_file(&folder.join("transfer-receipts.jsonl"), 64 * 1024 * 1024)?
        .split(|b| *b == b'\n')
        .filter(|l| !l.is_empty())
    {
        let Ok(r) = serde_json::from_slice::<Value>(line) else {
            unverified += 1;
            continue;
        };
        let Some(name) = r["logical_name"].as_str().filter(|n| n.ends_with(".ARW")) else {
            continue;
        };
        if !seen.insert(name.to_owned()) {
            continue;
        }
        let stored = match r["storage_encoding"].as_str() {
            Some("strehl-archive-v1" | "strehl-archive-v2") => format!("{name}.straw"),
            Some("identity") | None => name.to_owned(),
            _ => {
                unverified += 1;
                continue;
            }
        };
        let file = folder.join(stored);
        let expected = r["storage_bytes"].as_u64().or_else(|| r["bytes"].as_u64());
        let good = r["durable"] == true
            && r["ok"] == true
            && r["sha256"].as_str().is_some_and(|h| h.len() == 64)
            && file
                .canonicalize()
                .is_ok_and(|f| f.parent() == Some(canonical.as_path()))
            && expected.is_some_and(|n| n > 0 && file.metadata().is_ok_and(|m| m.len() == n));
        if good {
            frames += 1;
        } else {
            unverified += 1;
        }
    }
    ensure!(frames > 0, "No RAW of this capture is saved on this PC");
    Ok(StoppedCapture {
        folder: folder.to_owned(),
        outcome,
        planes,
        frames,
        unverified,
        shots_per_plane: shots,
        message: result["message"].as_str().map(str::to_owned),
    })
}
/// Whether a manifest names a run that is not a stack: a test shot (H2) or
/// a calibration's survey (W8b; on 2026-11-28 a kept survey was followed and
/// stacked as a photograph).
pub(crate) fn not_a_stack_kind(manifest: &Value) -> bool {
    matches!(manifest["capture_kind"].as_str(), Some("test" | "survey"))
}
/// Whether a run's manifest names it a test shot or a survey, cached per
/// folder (a manifest never changes once written).
type KindCache = BTreeMap<PathBuf, bool>;
fn is_test_run(folder: &Path, cache: &mut KindCache) -> bool {
    if let Some(known) = cache.get(folder) {
        return *known;
    }
    let Some(manifest) = read_file(&folder.join("manifest.json"), 4 * 1024 * 1024)
        .ok()
        .and_then(|b| serde_json::from_slice::<Value>(&b).ok())
    else {
        // Not written yet: ask again next time.
        return false;
    };
    let test = not_a_stack_kind(&manifest);
    if cache.len() > 64 {
        cache.clear();
    }
    cache.insert(folder.to_owned(), test);
    test
}
/// The receiver's existing run folders, most recently active first.
/// Identifiers do not order runs: most are `stack-<unix ms>-<pid>`, but a
/// hand-named run (`stack-wifi-check-...`) sorts after all of them.
fn registered_runs(config_path: &Path) -> Result<Vec<PathBuf>> {
    let registry: BTreeMap<String, Value> = serde_json::from_slice(&read_file(
        &config_path.with_extension("runs.json"),
        8 * 1024 * 1024,
    )?)?;
    let mut runs: Vec<(std::time::SystemTime, PathBuf)> = registry
        .values()
        .filter_map(|entry| entry.as_str().or_else(|| entry["folder"].as_str()))
        .map(PathBuf::from)
        .filter_map(|folder| last_activity(&folder).map(|t| (t, folder)))
        .collect();
    runs.sort_by_key(|(changed, _)| std::cmp::Reverse(*changed));
    Ok(runs
        .into_iter()
        .take(32)
        .map(|(_, folder)| folder)
        .collect())
}
/// When a run folder last changed: the folder itself (a file was added) or
/// the two records the receiver appends to and replaces.
fn last_activity(folder: &Path) -> Option<std::time::SystemTime> {
    [
        folder.to_path_buf(),
        folder.join("events.jsonl"),
        folder.join("transfer-receipts.jsonl"),
    ]
    .iter()
    .filter_map(|p| p.metadata().and_then(|m| m.modified()).ok())
    .max()
}
/// See [`InProgress`]. Only the most recently active registered run is
/// considered, and only once its capture journal exists (the engine follows
/// nothing without it).
pub(crate) fn in_progress_run(config_path: &Path) -> Result<Option<InProgress>> {
    let Some(folder) = registered_runs(config_path)?.into_iter().next() else {
        return Ok(None);
    };
    let events = folder.join("events.jsonl");
    if folder.join("result.json").exists() || !events.is_file() {
        return Ok(None);
    }
    let changed = [events, folder.join("transfer-receipts.jsonl")]
        .iter()
        .filter_map(|p| p.metadata().and_then(|m| m.modified()).ok())
        .max();
    let idle = changed
        .and_then(|t| t.elapsed().ok())
        .unwrap_or(Duration::ZERO);
    Ok(Some(InProgress {
        folder,
        idle,
        test: false,
    }))
}
/// Up to eight completed stacks and eight stopped captures among the newest
/// registered runs, newest first; never a run in `tests`.
fn finished_captures(
    config_path: &Path,
    tests: &BTreeSet<PathBuf>,
) -> Result<(Vec<CompletedStack>, Vec<StoppedCapture>)> {
    let (mut completed, mut stopped) = (Vec::new(), Vec::new());
    for folder in registered_runs(config_path)? {
        if tests.contains(&folder) {
            continue;
        }
        if completed.len() < 8
            && let Ok(stack) = verify_completed(&folder)
        {
            completed.push(stack);
        } else if stopped.len() < 8
            && let Ok(run) = verify_stopped(&folder)
        {
            stopped.push(run);
        }
        if completed.len() == 8 && stopped.len() == 8 {
            break;
        }
    }
    Ok((completed, stopped))
}

#[cfg(test)]
mod tests {
    use super::*;
    /// No test of the desktop reads the settings of whoever runs it: they can
    /// hold a lamp, a plug and the heating of a house.
    #[test]
    fn no_test_reaches_the_real_settings_folder() {
        let real = std::env::var_os("LOCALAPPDATA").map(PathBuf::from);
        let named = [
            default_path(),
            Config::default().receiver_config,
            outbox::log_path(),
        ];
        for path in &named {
            assert!(path.starts_with(std::env::temp_dir()), "{path:?}");
            for folder in ["Strehl", "StrehlCaptureReceiver"] {
                let real = real.as_ref().map(|r| r.join(folder));
                assert!(real.is_none_or(|r| !path.starts_with(r)), "{path:?}");
            }
        }
        // The list of the owner's projects lies there too, with what is kept beside
        // it: under test it has no place at all.
        assert_eq!(crate::workspace_history::default_path(), None);
        // Nobody else asks for the folder: a new reader needs its own stop.
        let source = Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
        let asks = |path: &Path| {
            let text = std::fs::read_to_string(path).unwrap();
            path.extension().is_some_and(|e| e == "rs")
                && text.contains(concat!("var_os(\"LOCAL", "APPDATA\")"))
        };
        let mut readers: Vec<String> = std::fs::read_dir(source)
            .unwrap()
            .map(|entry| entry.unwrap().path())
            .filter(|path| path.is_file() && asks(path))
            .map(|path| path.file_name().unwrap().to_string_lossy().into_owned())
            .collect();
        readers.sort();
        // The first two have their stop, asked above. The last only asks so that it
        // can refuse a catalog that lies there.
        let known = [
            "capture-client.rs",
            "workspace-history.rs",
            "catalog-subjects-tests.rs",
        ];
        assert!(
            readers.iter().all(|r| known.contains(&r.as_str())),
            "{readers:?}"
        );
    }

    /// Session-hold round 3 (the review's R2): every way a receiver is
    /// started, and the hold records it sweeps. Only the default receiver
    /// (its config the default file) sweeps the default desktop's records
    /// unasked; a named `--capture-settings` sweeps its own; anything else
    /// sweeps nothing.
    #[test]
    fn a_receiver_sweeps_the_default_records_only_as_the_default_receiver() {
        let local = tempfile::tempdir().unwrap();
        let default_config = local.path().join("StrehlCaptureReceiver/receiver.json");
        let default_settings = local.path().join("Strehl/capture.json");
        let default_records = local.path().join("Strehl/holds");
        std::fs::create_dir_all(default_config.parent().unwrap()).unwrap();
        std::fs::write(&default_config, "{}").unwrap();
        let sweep = |config: &Path, settings: Option<&Path>| {
            receiver_sweep_records(config, settings, &default_config, &default_settings)
        };
        // The default receiver, as the owner's start script starts it.
        assert_eq!(sweep(&default_config, None), Some(default_records.clone()));
        // The same file by another spelling of its path.
        let spelled = local
            .path()
            .join("StrehlCaptureReceiver/../StrehlCaptureReceiver/receiver.json");
        assert_eq!(sweep(&spelled, None), Some(default_records));
        // A test's scratch config, no settings: nothing.
        let scratch = tempfile::tempdir().unwrap();
        let config = scratch.path().join("receiver.json");
        std::fs::write(&config, "{}").unwrap();
        assert_eq!(sweep(&config, None), None);
        // A copy of the default config at another path: nothing.
        let copy = scratch.path().join("StrehlCaptureReceiver/receiver.json");
        std::fs::create_dir_all(copy.parent().unwrap()).unwrap();
        std::fs::copy(&default_config, &copy).unwrap();
        assert_eq!(sweep(&copy, None), None);
        // A config that does not exist: nothing (the receiver then fails).
        assert_eq!(sweep(&scratch.path().join("missing.json"), None), None);
        // Settings named: their records, whatever the config.
        let named = scratch.path().join("desk/capture.json");
        assert_eq!(
            sweep(&config, Some(&named)),
            Some(scratch.path().join("desk/holds"))
        );
        assert_eq!(
            sweep(&default_config, Some(&named)),
            Some(scratch.path().join("desk/holds"))
        );
    }
    #[test]
    fn pairing_is_numeric_lan_only_and_removes_secret_from_url() {
        let mut c = Config {
            controller: "http://10.0.0.178:8787/#key=abcdefghijklmnop".into(),
            ..Config::default()
        };
        c.normalize().unwrap();
        assert_eq!(c.controller, "http://10.0.0.178:8787");
        for url in [
            "https://10.0.0.178:8787",
            "http://example.org",
            "http://8.8.8.8",
            "http://10.0.1.2",
            "http://u:p@10.0.0.2",
            "http://10.0.0.2/?key=secret",
        ] {
            c.controller = url.into();
            assert!(c.normalize().is_err(), "{url}");
        }
    }
    #[test]
    fn request_preserves_camera_revisions_and_requires_fresh_state() {
        let mut s = Snapshot {
            online: true,
            observed: Some(Instant::now()),
            ..Default::default()
        };
        s.set_state(json!({"camera_revision":7,"plan_revision":9,"sequence_id":4}));
        let a = s
            .request(Command::Start {
                keep_power_on: false,
            })
            .unwrap();
        s.set_state(json!({"camera_revision":8,"plan_revision":9,"sequence_id":4}));
        assert_eq!(a.camera_revision, 7);
        assert_eq!(a.plan_revision, 9);
        assert_eq!(a.sequence_id, 4);
        assert_eq!(
            s.request(Command::Start {
                keep_power_on: false
            })
            .unwrap()
            .camera_revision,
            8
        );
        s.online = false;
        assert!(
            s.request(Command::Start {
                keep_power_on: false
            })
            .is_err()
        );
    }
    /// A state the desktop cannot read sends nothing: the typed state falls
    /// back to "disconnected" and every request names the problem.
    #[test]
    fn an_unreadable_host_state_refuses_every_request() {
        let mut s = Snapshot {
            online: true,
            observed: Some(Instant::now()),
            ..Default::default()
        };
        s.set_state(
            json!({"camera_revision":7,"plan_revision":9,"sequence_id":4,"editable":"yes"}),
        );
        assert!(s.host_error.as_deref().unwrap().contains("cannot read"));
        assert!(!s.host.editable && s.host.camera_revision.is_none());
        assert_eq!(s.state["editable"], "yes", "the raw state passes through");
        let error = s
            .request(Command::Start {
                keep_power_on: false,
            })
            .unwrap_err()
            .to_string();
        assert!(error.contains("cannot read"), "{error}");
        s.set_state(json!({"camera_revision":7,"plan_revision":9,"sequence_id":4,"editable":true}));
        assert!(s.host_error.is_none() && s.host.editable);
        assert!(s.public()["host_state_error"].is_null());
    }
    #[test]
    fn cadence_is_slow_only_with_the_station_closed_and_nothing_running() {
        assert_eq!(Cadence::choose(false, false), Cadence::Background);
        assert_eq!(Cadence::choose(false, true), Cadence::Sequence);
        assert_eq!(Cadence::choose(true, false), Cadence::Live);
        assert_eq!(Cadence::choose(true, true), Cadence::Live);
        assert_eq!(Cadence::Background.interval(), Duration::from_secs(1));
        assert_eq!(Cadence::Sequence.interval(), Duration::from_millis(200));
        assert!(Cadence::Live.preview() && !Cadence::Sequence.preview());
        for c in [Cadence::Background, Cadence::Sequence, Cadence::Live] {
            assert_eq!(Cadence::from_code(c.code()), c);
        }
    }
    /// A run folder with `n` RAW receipts (single shot), its manifest and
    /// result; `kind` is the manifest's capture kind.
    fn run_folder(
        root: &Path,
        name: &str,
        outcome: &str,
        planned: usize,
        done: usize,
        kind: &str,
    ) -> PathBuf {
        let folder = root.join(name);
        std::fs::create_dir(&folder).unwrap();
        save_json(
            &folder.join("manifest.json"),
            &json!({"focus_positions":(0..planned).collect::<Vec<_>>(),"camera":{"pixel_shift_shots":1},
                "capture_kind":kind}),
        )
        .unwrap();
        let verification = if outcome == "uncertain" {
            "partial-see-transfer-receipts"
        } else {
            "pc-durable-sha256"
        };
        save_json(
            &folder.join("result.json"),
            &json!({"outcome":outcome,"raw_file_verification":verification,
                "completed_camera_events":done,"message":"Stopped by request"}),
        )
        .unwrap();
        let receipts: Vec<String> = (1..=done)
            .map(|n| {
                let name = format!("frame-{n:06}.ARW");
                std::fs::write(folder.join(format!("{name}.straw")), b"fixture").unwrap();
                json!({"logical_name":name,"ok":true,"durable":true,"sha256":"a".repeat(64),
                    "storage_bytes":7,"storage_encoding":"strehl-archive-v2"})
                .to_string()
            })
            .collect();
        std::fs::write(folder.join("transfer-receipts.jsonl"), receipts.join("\n")).unwrap();
        std::fs::write(folder.join("events.jsonl"), b"{}\n").unwrap();
        std::thread::sleep(Duration::from_millis(20));
        folder
    }
    /// The listing rules over real runs, read only: every run folder under
    /// `STREHL_CAPTURE_RUNS` is judged complete, stopped, test or neither.
    /// `cargo test -p strehl-ui real_runs_are_listed -- --ignored --nocapture`
    #[test]
    #[ignore = "reads real capture folders named by STREHL_CAPTURE_RUNS"]
    fn real_runs_are_listed() {
        let root = PathBuf::from(std::env::var_os("STREHL_CAPTURE_RUNS").unwrap());
        let mut seen = BTreeMap::<String, usize>::new();
        for entry in std::fs::read_dir(&root).unwrap() {
            let folder = entry.unwrap().path();
            if !folder.join("result.json").is_file() {
                continue;
            }
            let verdict = match (verify_completed(&folder), verify_stopped(&folder)) {
                (Ok(c), _) => format!("complete ({} planes)", c.planes),
                (Err(_), Ok(s)) => {
                    println!(
                        "{}: {} · {} RAWs, {} unverified ({})",
                        folder.display(),
                        s.label(),
                        s.frames,
                        s.unverified,
                        s.outcome
                    );
                    format!("{} ({})", s.label(), s.outcome)
                }
                (Err(c), Err(s)) => format!("neither: {c:#} / {s:#}"),
            };
            *seen.entry(verdict).or_default() += 1;
        }
        for (verdict, n) in seen {
            println!("{n:>4}  {verdict}");
        }
    }
    /// Stopped and uncertain captures are listed beside the completed ones
    /// with what was verified; a complete run is never "stopped", a stopped
    /// run is never "complete", and test shots are in neither list.
    #[test]
    fn stopped_captures_are_listed_and_test_shots_are_not() {
        stopped_captures_are_listed_and_test_shots_are_not_body();
    }

    /// Plan Q6's gate on a real capture stopped by hand
    /// (`STREHL_RIG_STOPPED` = its folder): it passes the stopped-capture
    /// check with its planes, so the review offers to stack them.
    #[test]
    #[ignore = "needs a rig capture (STREHL_RIG_STOPPED)"]
    fn a_rig_capture_stopped_by_hand_is_offered() {
        let Some(folder) = std::env::var_os("STREHL_RIG_STOPPED").map(PathBuf::from) else {
            return;
        };
        let run = verify_stopped(&folder).unwrap();
        println!(
            "{} · {} planes, {} RAWs, {} unverified",
            run.outcome, run.planes, run.frames, run.unverified
        );
        assert!(run.planes.min(run.frames / run.shots_per_plane.max(1)) >= 2);
    }

    fn stopped_captures_are_listed_and_test_shots_are_not_body() {
        let dir = tempfile::tempdir().unwrap();
        let config = dir.path().join("receiver.json");
        let complete = run_folder(dir.path(), "stack-1", "complete", 3, 3, "plan");
        let stopped = run_folder(dir.path(), "stack-2", "stopped", 10, 4, "plan");
        let uncertain = run_folder(dir.path(), "stack-3", "uncertain", 10, 2, "plan");
        let empty = run_folder(dir.path(), "stack-4", "stopped", 10, 0, "plan");
        let test = run_folder(dir.path(), "stack-5", "complete", 1, 1, "test");
        let old_host_test = run_folder(dir.path(), "stack-6", "complete", 1, 1, "positions");
        let registry: BTreeMap<String, Value> = [
            &complete,
            &stopped,
            &uncertain,
            &empty,
            &test,
            &old_host_test,
        ]
        .iter()
        .map(|f| {
            (
                f.file_name().unwrap().to_string_lossy().into_owned(),
                json!({ "folder": f }),
            )
        })
        .collect();
        save_json(&config.with_extension("runs.json"), &registry).unwrap();

        assert!(verify_completed(&complete).is_ok());
        assert!(
            verify_stopped(&complete).is_err(),
            "complete is not stopped"
        );
        assert!(
            verify_completed(&stopped).is_err(),
            "stopped is not complete"
        );
        let s = verify_stopped(&stopped).unwrap();
        assert_eq!((s.planes, s.frames, s.unverified), (4, 4, 0));
        assert_eq!(s.label(), "stopped · 4 planes");
        assert_eq!(s.outcome, "stopped");
        let u = verify_stopped(&uncertain).unwrap();
        assert_eq!((u.outcome.as_str(), u.planes), ("uncertain", 2));
        assert!(verify_stopped(&empty).is_err(), "nothing captured");
        let error = verify_completed(&test).unwrap_err().to_string();
        assert!(error.contains("test shot"), "{error}");

        // A file that changed after its receipt is counted, not trusted.
        std::fs::write(stopped.join("frame-000002.ARW.straw"), b"truncated!").unwrap();
        let s = verify_stopped(&stopped).unwrap();
        assert_eq!((s.frames, s.unverified), (3, 1));

        // The desktop remembers a test shot taken on an older host.
        let tests: BTreeSet<PathBuf> = [old_host_test.clone()].into_iter().collect();
        let (completed, listed) = finished_captures(&config, &tests).unwrap();
        let names = |f: &[PathBuf]| -> Vec<String> {
            f.iter()
                .map(|f| f.file_name().unwrap().to_string_lossy().into_owned())
                .collect()
        };
        assert_eq!(
            names(
                &completed
                    .iter()
                    .map(|c| c.folder.clone())
                    .collect::<Vec<_>>()
            ),
            ["stack-1"]
        );
        assert_eq!(
            names(&listed.iter().map(|c| c.folder.clone()).collect::<Vec<_>>()),
            ["stack-3", "stack-2"],
            "newest first"
        );
        let (completed, _) = finished_captures(&config, &BTreeSet::new()).unwrap();
        assert_eq!(
            completed.len(),
            2,
            "without the memory, a positions run is listed"
        );

        // A test shot in progress is recognised from its manifest.
        let mut cache = KindCache::new();
        assert!(is_test_run(&test, &mut cache));
        assert!(!is_test_run(&stopped, &mut cache));
        assert!(!is_test_run(&dir.path().join("missing"), &mut cache));
        assert_eq!(cache.len(), 2, "a missing manifest is asked again");
    }
    #[test]
    fn completed_handoff_requires_every_pixel_shift_member_and_durable_result() {
        let dir = tempfile::tempdir().unwrap();
        let folder = dir.path();
        save_json(
            &folder.join("manifest.json"),
            &json!({"focus_positions":[123],"camera":{"pixel_shift_shots":4}}),
        )
        .unwrap();
        let complete = json!({"outcome":"complete","raw_file_verification":"pc-durable-sha256","completed_camera_events":1});
        save_json(&folder.join("result.json"), &complete).unwrap();
        let mut receipts = Vec::new();
        for n in 1..=4 {
            let name = format!("frame-{n:06}.ARW");
            std::fs::write(folder.join(format!("{name}.straw")), b"fixture").unwrap();
            receipts.push(json!({"logical_name":name,"ok":true,"durable":true,"sha256":"a".repeat(64),"storage_bytes":7,"storage_encoding":"strehl-archive-v1"}).to_string());
        }
        let journal = folder.join("transfer-receipts.jsonl");
        std::fs::write(&journal, receipts[..3].join("\n")).unwrap();
        assert!(
            verify_completed(folder).is_err(),
            "a three-member group must fail"
        );
        std::fs::write(&journal, receipts.join("\n")).unwrap();
        assert_eq!(verify_completed(folder).unwrap().frames, 4);
        std::fs::write(folder.join("frame-000004.ARW.straw"), b"truncated").unwrap();
        assert!(
            verify_completed(folder).is_err(),
            "a changed file must fail"
        );
        std::fs::write(folder.join("frame-000004.ARW.straw"), b"fixture").unwrap();
        save_json(&folder.join("result.json"), &json!({"outcome":"stopped"})).unwrap();
        assert!(
            verify_completed(folder).is_err(),
            "stopped stacks must not be promoted"
        );
    }
    #[test]
    fn a_completed_capture_may_hold_whole_retaken_groups() {
        let dir = tempfile::tempdir().unwrap();
        let folder = dir.path();
        save_json(
            &folder.join("manifest.json"),
            &json!({"focus_positions":[123],"camera":{"pixel_shift_shots":4}}),
        )
        .unwrap();
        save_json(
            &folder.join("result.json"),
            &json!({"outcome":"complete","raw_file_verification":"pc-durable-sha256","completed_camera_events":1}),
        )
        .unwrap();
        let receipt = |n: usize| {
            let name = format!("frame-{n:06}.ARW");
            std::fs::write(folder.join(format!("{name}.straw")), b"fixture").unwrap();
            json!({"logical_name":name,"ok":true,"durable":true,"sha256":"a".repeat(64),"storage_bytes":7,"storage_encoding":"strehl-archive-v1"}).to_string()
        };
        let journal = folder.join("transfer-receipts.jsonl");
        // The plane's group, then its retake taken during the capture.
        let all: Vec<String> = (1..=8).map(receipt).collect();
        std::fs::write(&journal, all.join("\n")).unwrap();
        assert_eq!(verify_completed(folder).unwrap().frames, 8);
        std::fs::write(&journal, all[..7].join("\n")).unwrap();
        assert!(verify_completed(folder).is_err(), "a partial retake group");
        let gap: Vec<String> = all
            .iter()
            .take(4)
            .cloned()
            .chain([receipt(12)])
            .chain(all[5..8].iter().cloned())
            .collect();
        std::fs::write(&journal, gap.join("\n")).unwrap();
        assert!(verify_completed(folder).is_err(), "a missing frame number");
    }
    /// The newest run of each camera with RAW receipts gives its mean sizes;
    /// a run without a model or with too few RAWs gives nothing; an unchanged
    /// run is served from the cache, a changed one is read again.
    #[test]
    fn stored_sizes_come_from_each_cameras_newest_run() {
        let dir = tempfile::tempdir().unwrap();
        let config = dir.path().join("receiver.json");
        let run = |name: &str, model: Option<&str>, raws: usize, stored: u64, encoding: &str| {
            let folder = dir.path().join(name);
            std::fs::create_dir(&folder).unwrap();
            let mut manifest = json!({"raw_format":"sony-uncompressed"});
            if let Some(m) = model {
                manifest["initial_status"] = json!({"model": m});
            }
            save_json(&folder.join("manifest.json"), &manifest).unwrap();
            let lines: Vec<String> = (1..=raws)
                .map(|n| {
                    json!({"logical_name":format!("frame-{n:06}.ARW"),"ok":true,"bytes":100 + n as u64,
                        "storage_bytes":stored,"storage_encoding":encoding})
                    .to_string()
                })
                .chain([json!({"logical_name":"manifest.json","ok":true,"bytes":9,"storage_bytes":9,
                    "storage_encoding":"identity"})
                .to_string()])
                .collect();
            std::fs::write(folder.join("transfer-receipts.jsonl"), lines.join("\n")).unwrap();
            std::thread::sleep(Duration::from_millis(30));
            folder
        };
        let old_r = run("stack-1", Some("ILCE-7CR"), 8, 60, "strehl-archive-v1");
        let ii = run("stack-2", Some("ILCE-7CM2"), 4, 40, "strehl-archive-v1");
        let _few = run("stack-3", Some("ILCE-7CR"), 3, 10, "strehl-archive-v2");
        let _anonymous = run("stack-4", None, 8, 10, "strehl-archive-v2");
        let new_r = run("stack-5", Some("ILCE-7CR"), 4, 50, "strehl-archive-v2");
        save_json(
            &config.with_extension("runs.json"),
            &json!({"stack-1":old_r,"stack-2":ii,"stack-3":dir.path().join("stack-3"),
                "stack-4":dir.path().join("stack-4"),"stack-5":{"folder":new_r,"compress_raw":true}}),
        )
        .unwrap();
        let mut cache = StoredCache::new();
        let found = stored_by_model(&config, &mut cache, false).unwrap().0;
        assert_eq!(found.len(), 2);
        assert_eq!(found[0].folder, new_r);
        assert_eq!(
            (found[0].raws, found[0].original, found[0].stored),
            (4, 102, 50)
        );
        assert_eq!(found[0].encoding, "strehl-archive-v2");
        assert_eq!(
            (found[1].model.as_str(), found[1].stored),
            ("ILCE-7CM2", 40)
        );
        assert_eq!(cache.len(), 5);
        // The cache answers for unchanged runs; a changed run is read again.
        let ii_stored = |cache: &mut StoredCache| {
            stored_by_model(&config, cache, false)
                .unwrap()
                .0
                .into_iter()
                .find(|s| s.model == "ILCE-7CM2")
                .unwrap()
                .stored
        };
        cache.get_mut(&ii).unwrap().1.as_mut().unwrap().stored = 41;
        assert_eq!(ii_stored(&mut cache), 41);
        std::fs::write(
            ii.join("transfer-receipts.jsonl"),
            (1..=4)
                .map(|n| {
                    json!({"logical_name":format!("frame-{n:06}.ARW"),"ok":true,"bytes":100,
                        "storage_bytes":30,"storage_encoding":"strehl-archive-v1"})
                    .to_string()
                })
                .collect::<Vec<_>>()
                .join("\n"),
        )
        .unwrap();
        assert_eq!(ii_stored(&mut cache), 30);
        // What a new capture is expected to take, by the receiver's storage.
        let r = &found[0];
        assert_eq!(r.expected(true, 2).0, 50);
        assert_eq!(r.expected(false, 2).0, 102, "uncompressed: the originals");
        let v1 = StoredRaws {
            encoding: "strehl-archive-v1".into(),
            stored: 1000,
            ..r.clone()
        };
        assert_eq!(v1.expected(true, 2).0, (1000.0 * FORMAT_2_OVER_1) as u64);
        assert_eq!(
            v1.expected(true, 1).0,
            1000,
            "an older receiver keeps format 1"
        );
        let compressed_raws = StoredRaws {
            raw_format: "sony-lossless-compressed-raw-l".into(),
            ..v1.clone()
        };
        assert_eq!(
            compressed_raws.expected(true, 2).0,
            1000,
            "not a plain strip: format 1"
        );
    }
    #[test]
    fn only_the_newest_run_with_a_journal_and_no_result_is_in_progress() {
        let dir = tempfile::tempdir().unwrap();
        let config = dir.path().join("receiver.json");
        assert!(in_progress_run(&config).is_err(), "no registry");
        // A hand-named run sorts after every timestamped one; activity, not
        // the name, says which run is current.
        let old = dir.path().join("stack-wifi-check-1794458669");
        let new = dir.path().join("stack-1794000000500-2");
        std::fs::create_dir(&old).unwrap();
        std::fs::write(old.join("events.jsonl"), b"{}\n").unwrap();
        std::thread::sleep(Duration::from_millis(50));
        std::fs::create_dir(&new).unwrap();
        save_json(
            &config.with_extension("runs.json"),
            &json!({"stack-1794000000500-2":{"folder":new},"stack-wifi-check-1794458669":old,
                "stack-1794000000000-9":dir.path().join("deleted")}),
        )
        .unwrap();
        assert_eq!(
            in_progress_run(&config).unwrap(),
            None,
            "the newest run has no capture journal yet; an older run is never followed"
        );
        std::fs::write(new.join("events.jsonl"), b"{}\n").unwrap();
        let found = in_progress_run(&config).unwrap().unwrap();
        assert_eq!(found.folder, new);
        assert!(found.idle < Duration::from_secs(60));
        std::fs::write(new.join("result.json"), b"{}").unwrap();
        assert_eq!(in_progress_run(&config).unwrap(), None, "finished");
    }
    #[test]
    fn lost_acknowledgement_does_not_replay_an_exposure() {
        use std::net::TcpListener;
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}", listener.local_addr().unwrap());
        listener.set_nonblocking(true).unwrap();
        let thread = std::thread::spawn(move || {
            let deadline = Instant::now() + Duration::from_secs(60);
            let mut socket = loop {
                if let Ok((socket, _)) = listener.accept() {
                    break socket;
                }
                assert!(
                    Instant::now() < deadline,
                    "The test client did not reach the listener"
                );
                std::thread::sleep(Duration::from_millis(10));
            };
            // Windows can inherit the listening socket's nonblocking mode.
            // Read the full request before simulating a lost acknowledgement.
            socket.set_nonblocking(false).unwrap();
            socket
                .set_read_timeout(Some(Duration::from_secs(3)))
                .unwrap();
            let mut bytes = Vec::new();
            let mut buf = [0; 2048];
            loop {
                let count = socket.read(&mut buf).unwrap();
                if count == 0 {
                    break;
                }
                bytes.extend_from_slice(&buf[..count]);
                if bytes.windows(7).any(|w| w == b"\"start\"") {
                    break;
                }
            }
            assert!(bytes.windows(7).any(|w| w == b"\"start\""));
            drop(socket);
            listener.set_nonblocking(true).unwrap();
            std::thread::sleep(Duration::from_millis(250));
            assert!(
                listener.accept().is_err(),
                "capture was retried after the server accepted it"
            );
        });
        let result = post_json(
            &client().unwrap(),
            &url,
            "/api/command",
            "abcdefghijklmnop",
            &json!({"operation":"start"}),
        );
        assert!(result.is_err());
        thread.join().unwrap();
    }
}

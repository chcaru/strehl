//! Background file work and an owned CLI child. No processing runs on the UI thread.

use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, ExitStatus, Stdio};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::mpsc::{self, Receiver, SyncSender};
use std::sync::{Arc, OnceLock};
use std::thread::{self, JoinHandle};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use anyhow::{Context, Result, bail, ensure};

use crate::pipeline::Utf8LogDecoder;
#[path = "jobs-session.rs"]
mod session;
pub(crate) use session::scan_session;

static NEXT_JOB: AtomicU64 = AtomicU64::new(0);
const EVENT_CAPACITY: usize = 96;
const LOG_CHUNK: usize = 8 * 1024;
const LOG_READS_PER_TICK: usize = 64;
const LOG_RETRY: Duration = Duration::from_millis(5);
/// Evidence-file bytes read per poll: at most about 40 plane maps, so one
/// event's ingestion on the UI thread stays a few hundred microseconds.
const EVIDENCE_CHUNK: usize = 64 * 1024;

/// Available execution capacity. This controls pool limits only: it never
/// changes the engine's canonical reduction partition or image settings.
#[derive(Clone, Copy, Debug)]
pub(crate) struct MachineResources {
    pub logical_processors: usize,
    pub physical_memory_bytes: Option<u64>,
}

impl MachineResources {
    pub(crate) fn detect() -> Self {
        static MACHINE: OnceLock<MachineResources> = OnceLock::new();
        *MACHINE.get_or_init(|| Self {
            logical_processors: thread::available_parallelism().map_or(1, usize::from),
            physical_memory_bytes: physical_memory_bytes(),
        })
    }

    pub(crate) fn maximum_workers(self) -> usize {
        self.logical_processors.clamp(1, 1024)
    }

    /// Default session RAM budget: half of physical memory within 8..=48 GiB
    /// (16 GiB when unknown). Best result merges lighting and pose groups
    /// concurrently in 9 GiB shares, so a larger budget is also faster.
    pub(crate) fn default_session_memory_gib(self) -> f64 {
        self.physical_memory_bytes.map_or(16.0, |bytes| {
            (bytes as f64 / (1u64 << 30) as f64 / 2.0)
                .floor()
                .clamp(8.0, 48.0)
        })
    }
}

#[cfg(test)]
#[test]
fn default_session_memory_is_half_of_physical_within_bounds() {
    let machine = |gib: Option<u64>| MachineResources {
        logical_processors: 8,
        physical_memory_bytes: gib.map(|g| g << 30),
    };
    assert_eq!(machine(Some(64)).default_session_memory_gib(), 32.0);
    assert_eq!(machine(Some(8)).default_session_memory_gib(), 8.0);
    assert_eq!(machine(Some(256)).default_session_memory_gib(), 48.0);
    assert_eq!(machine(None).default_session_memory_gib(), 16.0);
}

#[cfg(windows)]
fn physical_memory_bytes() -> Option<u64> {
    use windows_sys::Win32::System::SystemInformation::{GlobalMemoryStatusEx, MEMORYSTATUSEX};
    // MEMORYSTATUSEX contains only integers; zero is valid for each field.
    let mut memory: MEMORYSTATUSEX = unsafe { std::mem::zeroed() };
    memory.dwLength = std::mem::size_of::<MEMORYSTATUSEX>() as u32;
    // The call fills this owned, correctly sized structure synchronously.
    let read = unsafe { GlobalMemoryStatusEx(&mut memory) };
    (read != 0 && memory.ullTotalPhys > 0).then_some(memory.ullTotalPhys)
}

#[cfg(not(windows))]
fn physical_memory_bytes() -> Option<u64> {
    // Unknown is not zero capacity; other platforms still use their actual
    // available CPU count without inventing a memory budget.
    None
}

pub struct Task<T> {
    pub receiver: Receiver<Result<T, String>>,
    cancelled: Arc<AtomicBool>,
}

impl<T> Task<T> {
    /// Signal cooperative cancellation without releasing this worker's lane.
    /// Keep polling the receiver until it disconnects before starting a
    /// replacement: a codec already inside a decode may need time to return.
    pub(crate) fn cancel(&self) {
        self.cancelled.store(true, Ordering::Relaxed);
    }

    pub(crate) fn is_cancelled(&self) -> bool {
        self.cancelled.load(Ordering::Relaxed)
    }
}

impl<T> Drop for Task<T> {
    fn drop(&mut self) {
        self.cancelled.store(true, Ordering::Relaxed);
    }
}

pub(crate) fn spawn_task<T: Send + 'static>(
    name: &str,
    work: impl FnOnce(Arc<AtomicBool>) -> Result<T> + Send + 'static,
) -> Task<T> {
    let (sender, receiver) = mpsc::sync_channel(1);
    let cancelled = Arc::new(AtomicBool::new(false));
    let worker_cancelled = Arc::clone(&cancelled);
    let errors = sender.clone();
    if let Err(error) = thread::Builder::new().name(name.into()).spawn(move || {
        let result = work(Arc::clone(&worker_cancelled)).map_err(|error| format!("{error:#}"));
        if !worker_cancelled.load(Ordering::Relaxed) {
            let _ = sender.send(result);
        }
    }) {
        let _ = errors.send(Err(format!("Starting background work: {error}")));
    }
    Task {
        receiver,
        cancelled,
    }
}

/// A publication worker reports its terminal result even if cancellation races
/// with a completed commit. The work itself must check the cancellation token.
pub(crate) fn spawn_reporting_task<T: Send + 'static>(
    name: &str,
    work: impl FnOnce(Arc<AtomicBool>) -> Result<T> + Send + 'static,
) -> Task<T> {
    let (sender, receiver) = mpsc::sync_channel(1);
    let cancelled = Arc::new(AtomicBool::new(false));
    let worker_cancelled = Arc::clone(&cancelled);
    let errors = sender.clone();
    if let Err(error) = thread::Builder::new().name(name.into()).spawn(move || {
        let result = work(worker_cancelled).map_err(|error| format!("{error:#}"));
        let _ = sender.send(result);
    }) {
        let _ = errors.send(Err(format!("Starting background work: {error}")));
    }
    Task {
        receiver,
        cancelled,
    }
}

struct CompletionNotice<T> {
    sender: Option<SyncSender<Result<T, String>>>,
    notify: Arc<dyn Fn() + Send + Sync>,
}

impl<T> Drop for CompletionNotice<T> {
    fn drop(&mut self) {
        // Notification promises a readable result OR a disconnected channel.
        // Drop the sole sender first, including during cancellation/unwinding.
        drop(self.sender.take());
        (self.notify)();
    }
}

/// Like `spawn_task`, with exactly one completion notice after publication.
/// The receiver needs no polling timer: a failed/cancelled/panicking worker
/// also notifies, after its channel becomes readable or disconnected.
pub(crate) fn spawn_notifying_task<T: Send + 'static>(
    name: &str,
    work: impl FnOnce(Arc<AtomicBool>) -> Result<T> + Send + 'static,
    notify: impl Fn() + Send + Sync + 'static,
) -> Task<T> {
    let (sender, receiver) = mpsc::sync_channel(1);
    let cancelled = Arc::new(AtomicBool::new(false));
    let worker_cancelled = Arc::clone(&cancelled);
    let notify: Arc<dyn Fn() + Send + Sync> = Arc::new(notify);
    let worker_notify = Arc::clone(&notify);
    let started = thread::Builder::new().name(name.into()).spawn(move || {
        let completion = CompletionNotice {
            sender: Some(sender),
            notify: worker_notify,
        };
        let result = work(Arc::clone(&worker_cancelled)).map_err(|error| format!("{error:#}"));
        if !worker_cancelled.load(Ordering::Relaxed) {
            let _ = completion.sender.as_ref().unwrap().send(result);
        }
    });
    if started.is_err() {
        // The failed spawn has already dropped its closure and sole sender.
        // No CompletionNotice was constructed, so this is the only notice.
        notify();
    }
    Task {
        receiver,
        cancelled,
    }
}

#[cfg(test)]
#[path = "jobs-worker-tests.rs"]
mod worker_tests;

#[cfg(test)]
#[path = "temporal-energy-tests.rs"]
mod temporal_energy_tests;

#[derive(Clone, Debug)]
pub struct FrameFile {
    pub path: PathBuf,
    pub bytes: u64,
}

#[derive(Clone, Debug)]
pub struct StackScan {
    pub directory: PathBuf,
    pub frames: Vec<FrameFile>,
    pub total_bytes: u64,
}

pub fn scan_stack(directory: PathBuf) -> Task<StackScan> {
    spawn_task("strehl-scan", move |cancelled| scan(&directory, &cancelled))
}

fn scan(directory: &Path, cancelled: &AtomicBool) -> Result<StackScan> {
    let directory = canonical_directory(directory)?;
    let mut frames = Vec::new();
    let mut total_bytes = 0_u64;
    for entry in fs::read_dir(&directory).context("Reading the stack folder")? {
        ensure!(!cancelled.load(Ordering::Relaxed), "Folder scan cancelled");
        let entry = entry.context("Reading a folder entry")?;
        let path = entry.path();
        if !strehl_raw::is_raw_path(&path) {
            continue;
        }
        let metadata = entry
            .metadata()
            .with_context(|| format!("Reading {}", crate::display_path::display_path(&path)))?;
        if !metadata.is_file() {
            continue;
        }
        total_bytes = total_bytes
            .checked_add(metadata.len())
            .context("Stack byte count overflow")?;
        frames.push(FrameFile {
            path,
            bytes: metadata.len(),
        });
    }
    // Match the CLI's filename order, including case-sensitive Path ordering.
    frames.sort_by(|left, right| left.path.cmp(&right.path));
    ensure!(
        !frames.is_empty(),
        "This folder contains no .ARW or .ARW.straw frames"
    );
    // A four-shot pixel-shift capture stacks one frame per focal plane, so
    // its captures are the engine's planes, in the engine's order: timeline
    // indices, capture limits and source ranges then mean what the stack
    // means by them. The folder's size still counts every member.
    if let Some(planes) = strehl_cli::pixel_shift_cmd::four_shot_planes(&directory)
        .context("Reading the capture's pixel-shift groups")?
    {
        let mut by_name: std::collections::HashMap<_, _> = frames
            .drain(..)
            .map(|frame| (frame.path.file_name().map(ToOwned::to_owned), frame))
            .collect();
        frames = planes
            .iter()
            .map(|plane| {
                by_name
                    .remove(&plane.file_name().map(ToOwned::to_owned))
                    .with_context(|| {
                        format!(
                            "The capture records {}, but it is missing",
                            crate::display_path::display_path(plane)
                        )
                    })
            })
            .collect::<Result<_>>()?;
    }
    strehl_raw::validate_raw_paths(&frames.iter().map(|f| f.path.clone()).collect::<Vec<_>>())?;
    Ok(StackScan {
        directory,
        frames,
        total_bytes,
    })
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum Resampler {
    Nearest,
    Bilinear,
    #[default]
    CatmullRom,
    ClampedCatmull,
    Lanczos2,
    Lanczos3,
}

impl Resampler {
    pub const ALL: [Self; 6] = [
        Self::CatmullRom,
        Self::ClampedCatmull,
        Self::Lanczos3,
        Self::Lanczos2,
        Self::Bilinear,
        Self::Nearest,
    ];

    pub fn label(self) -> &'static str {
        match self {
            Self::Nearest => "Nearest neighbour",
            Self::Bilinear => "Bilinear",
            Self::CatmullRom => "Catmull–Rom · default",
            Self::ClampedCatmull => "Clamped Catmull–Rom",
            Self::Lanczos2 => "Lanczos 2",
            Self::Lanczos3 => "Lanczos 3",
        }
    }

    pub fn cli_name(self) -> &'static str {
        match self {
            Self::Nearest => "nearest",
            Self::Bilinear => "bilinear",
            Self::CatmullRom => "catmull-rom",
            Self::ClampedCatmull => "clamped-catmull",
            Self::Lanczos2 => "lanczos2",
            Self::Lanczos3 => "lanczos3",
        }
    }
}

/// Controls consumed by the shipping pyramid backend. Omitted numeric values
/// deliberately leave the engine's measured defaults in charge.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
#[serde(default)]
pub struct RenderSettings {
    /// Explicit multi-pass recipe; absent for every existing ordinary stack.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub(crate) session: Option<crate::session_workspace::SessionDraft>,
    pub pyramid_bands: Option<usize>,
    pub pyramid_exponent: Option<f32>,
    pub pyramid_sharpen: Option<f32>,
    /// Experimental adjacent-capture guidance; never inherited from the environment.
    pub temporal_energy: bool,
    pub resampler: Resampler,
    pub binned: bool,
    pub correct_lateral_ca: bool,
    /// Measure what the CA profile leaves on a preview of every Nth frame and
    /// render with the refined correction (`--refine-ca`). Only acts while
    /// `correct_lateral_ca` is on.
    pub refine_lateral_ca: bool,
    pub crop_to_coverage: bool,
    /// The first N captures in filename order. None keeps the whole bracket.
    pub frame_limit: Option<usize>,
    pub auto_exposure: bool,
    /// An optional second pass writes a centrality rank, not a quality score.
    /// Off for new stacks: it decodes and warps every frame again on the CPU.
    pub confidence_map: bool,
    /// How crisp the optical restoration makes the finest detail
    /// (`--detail`, plan D2). Only four-shot stacks are restored.
    pub detail: Detail,
    /// N3: align every plane to the capture's guide frames as well (only
    /// where the capture has `guide/guide.json`; `STREHL_GUIDE_ALIGN`).
    pub guide_align: bool,
    /// N11: four-shot groups the gate refuses are rebuilt from where their
    /// members were measured instead of falling back to one exposure
    /// (`STREHL_PIXEL_SHIFT_ASSEMBLY`, the engine's default `refused`; off
    /// passes `gated`; four-shot captures only). On by default since
    /// 2026-11-29; saved under a new key so settings saved while it was off
    /// by default (`rebuild_refused_groups`) take the new default.
    #[serde(rename = "rebuild_refused")]
    pub rebuild_refused_groups: bool,
    /// Specular-subject plan GA: register on in-focus tiles, the held-out
    /// census keeping that map or the ordinary one, whichever is lower
    /// (`STREHL_ALIGN_TILES`: `infocus`; off passes `ladder`, the ordinary
    /// map alone). The engine's default since 2026-12-04.
    pub infocus_alignment: bool,
    /// GH1: a highlight companion whose shift fails the structure test is
    /// fused with its measured shift when that is precise, else at zero,
    /// instead of leaving the plane's pinned light on the base exposure
    /// (`STREHL_HIGHLIGHT_SHIFT`: `fallback`; off passes `refuse`).
    /// Captures with highlight groups only.
    pub highlight_shift_fallback: bool,
    /// GR1: glints are split off before the optical restoration and carried
    /// around its filter (`STREHL_RESTORE_GLINTS`: `carry`; off passes
    /// `guard`, the earlier highlight guard). Four-shot captures only.
    pub carry_glints: bool,
    /// GT1: the engine's photograph keys its dark ground to black
    /// (`STREHL_TONE_GROUND`: `key`; off passes `off`). The Develop key is
    /// the recipe's own and separate.
    pub ground_key: bool,
    /// The fix round of 2026-12-09: the ground is measured over every pocket
    /// of dark backdrop, not only the largest connected region
    /// (`STREHL_GROUND_REGION`: `robust`; off passes `off`, the first rule).
    /// Develop's measured key follows it too. On by default.
    pub ground_robust: bool,
}

/// The Detail control (plan D2): how far the restoration may raise the
/// finest bands' noise for crispness. The engine measures each stack's own
/// signal-to-noise and takes the sharpest target inside the budget.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Detail {
    /// The earlier fixed target: lifts nothing the lens already delivers.
    Natural,
    /// Fine noise at most 1.7 times the unrestored (owner's default).
    #[default]
    Safe,
    /// Fine noise at most 3.3 times the unrestored.
    Crisp,
}

impl Detail {
    pub const ALL: [Self; 3] = [Self::Natural, Self::Safe, Self::Crisp];

    pub fn label(self) -> &'static str {
        match self {
            Self::Natural => "Natural",
            Self::Safe => "Safe",
            Self::Crisp => "Crisp",
        }
    }

    pub fn cli_name(self) -> &'static str {
        match self {
            Self::Natural => "natural",
            Self::Safe => "safe",
            Self::Crisp => "crisp",
        }
    }

    pub fn description(self) -> &'static str {
        match self {
            Self::Natural => {
                "Restore to the lens's own response and no further; the finest grain stays as captured."
            }
            Self::Safe => {
                "Sharpen the finest detail while its grain rises at most 1.7 times (fine detail about 1.3 times, measured on one stack)."
            }
            Self::Crisp => {
                "Sharper again; the finest grain may rise 3.3 times (fine detail about 1.6 to 1.8 times, measured on one stack)."
            }
        }
    }
}

impl Default for RenderSettings {
    fn default() -> Self {
        Self {
            session: None,
            pyramid_bands: None,
            pyramid_exponent: None,
            pyramid_sharpen: None,
            temporal_energy: false,
            resampler: Resampler::default(),
            binned: false,
            correct_lateral_ca: true,
            refine_lateral_ca: true,
            crop_to_coverage: false,
            frame_limit: None,
            auto_exposure: false,
            confidence_map: false,
            detail: Detail::Safe,
            guide_align: false,
            rebuild_refused_groups: true,
            infocus_alignment: true,
            highlight_shift_fallback: true,
            carry_glints: true,
            ground_key: true,
            ground_robust: true,
        }
    }
}

/// Shared by the launch affordance and worker validation. Saved development
/// edits are compatible; enabled source-range repairs are not.
pub(crate) fn temporal_settings_blocker(
    settings: &RenderSettings,
    gate: Option<f32>,
    recipe: Option<&strehl_edit::DevelopmentRecipe>,
) -> Option<&'static str> {
    if !settings.temporal_energy {
        return None;
    }
    if settings.binned {
        Some("Turn off Half-size TIFF to use temporal detail smoothing")
    } else if gate.is_some_and(|value| !value.is_finite() || value <= 0.0) {
        Some("Temporal detail smoothing needs a Noise gate above zero")
    } else if recipe.is_some_and(|recipe| {
        recipe
            .regions
            .iter()
            .any(|region| region.enabled && region.source_range.is_some())
    }) {
        Some("Turn off temporal detail smoothing or disable source-range repairs")
    } else {
        None
    }
}

#[derive(Clone, Debug)]
pub struct RenderRequest {
    pub executable: PathBuf,
    pub source: PathBuf,
    pub output_parent: PathBuf,
    pub exposure_ev: Option<f32>,
    pub pyramid_gate: Option<f32>,
    pub worker_threads: Option<usize>,
    pub settings: RenderSettings,
    /// Keep scene-linear pixels for reversible development and HDR export.
    pub retain_master: bool,
    /// Immutable snapshot of this run's regional repairs and development.
    pub recipe: Option<strehl_edit::DevelopmentRecipe>,
    /// The photograph whose edits `recipe` are, where the history of edits is kept: it goes
    /// along with them.
    pub history_of: Option<PathBuf>,
    /// Fold on the CPU (`STREHL_GPU_FOLD=off`) instead of where the engine
    /// chooses: "Render again on the CPU" after a device failure (X2). The
    /// pixels are identical either way.
    pub cpu_fold: bool,
}

/// The original render a region-only depth repair rebuilds against
/// (implementation plan E4): its linear master, photograph and log.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RegionOnlySource {
    pub master: PathBuf,
    pub photo: PathBuf,
    /// Its render log, for the lateral-CA refinement it measured.
    pub log: PathBuf,
    /// The run's own warp map, where it kept one in its folder; otherwise
    /// the engine finds the stack's map in the shared cache.
    pub warp_map: Option<PathBuf>,
}

#[derive(Debug)]
pub enum RenderEvent {
    Started {
        directory: PathBuf,
        output: PathBuf,
        log: PathBuf,
    },
    Log(String),
    /// Maps decoded from the run's evidence file, in file order, after every
    /// log line that preceded them on disk.
    Evidence(Box<crate::evidence_file::EvidenceBatch>),
    Finished(RenderOutcome),
}

#[derive(Debug)]
pub enum RenderOutcome {
    Completed {
        directory: PathBuf,
        output: PathBuf,
        log: PathBuf,
    },
    Cancelled {
        directory: PathBuf,
    },
    Failed {
        directory: Option<PathBuf>,
        message: String,
    },
}

pub struct RenderJob {
    pub receiver: Receiver<RenderEvent>,
    cancelled: Arc<AtomicBool>,
    closing: Arc<AtomicBool>,
    worker: Option<JoinHandle<()>>,
}

impl RenderJob {
    pub fn is_cancelling(&self) -> bool {
        self.cancelled.load(Ordering::Relaxed)
    }
    pub fn cancel(&self) {
        self.cancelled.store(true, Ordering::Relaxed);
    }
}

impl Drop for RenderJob {
    fn drop(&mut self) {
        self.closing.store(true, Ordering::Relaxed);
        self.cancel();
        // Completion delivery is nonblocking, so shutdown cannot deadlock on
        // a full event queue. Join ensures the owned process is reaped.
        if let Some(worker) = self.worker.take() {
            let _ = worker.join();
        }
    }
}

pub fn start_render(request: RenderRequest) -> RenderJob {
    start_render_with(request, None)
}

/// A render, or with `region_only` a depth repair that rebuilds only the
/// recipe's painted regions against that original render.
pub fn start_render_with(
    request: RenderRequest,
    region_only: Option<RegionOnlySource>,
) -> RenderJob {
    let (sender, receiver) = mpsc::sync_channel(EVENT_CAPACITY);
    let cancelled = Arc::new(AtomicBool::new(false));
    let closing = Arc::new(AtomicBool::new(false));
    let worker_cancelled = Arc::clone(&cancelled);
    let worker_closing = Arc::clone(&closing);
    let errors = sender.clone();
    let worker = match thread::Builder::new()
        .name("strehl-render".into())
        .spawn(move || {
            let outcome = run_render(&request, region_only.as_ref(), &worker_cancelled, &sender);
            // Logs use try_send and can fill the queue. The terminal state must
            // eventually be delivered while the UI is alive, yet allow Drop to join.
            deliver_terminal(&sender, outcome, &worker_closing);
        }) {
        Ok(worker) => Some(worker),
        Err(error) => {
            let _ = errors.try_send(RenderEvent::Finished(RenderOutcome::Failed {
                directory: None,
                message: format!("Starting the render worker: {error}"),
            }));
            None
        }
    };
    RenderJob {
        receiver,
        cancelled,
        closing,
        worker,
    }
}

fn deliver_terminal(
    sender: &SyncSender<RenderEvent>,
    outcome: RenderOutcome,
    closing: &AtomicBool,
) {
    let mut terminal = RenderEvent::Finished(outcome);
    loop {
        match sender.try_send(terminal) {
            Ok(()) | Err(mpsc::TrySendError::Disconnected(_)) => break,
            Err(mpsc::TrySendError::Full(event)) => {
                if closing.load(Ordering::Relaxed) {
                    break;
                }
                terminal = event;
                thread::sleep(Duration::from_millis(20));
            }
        }
    }
}

/// The run's edit recipe in its new folder: what the engine is sent, and the
/// photograph's own edits with their side files.
fn save_run_recipe(directory: &Path, recipe: &strehl_edit::DevelopmentRecipe) -> Result<()> {
    // A layer is light over the picture that it was made for. It stays with that one.
    let recipe = &strehl_edit::DevelopmentRecipe {
        layers: Vec::new(),
        ..recipe.clone()
    }
    .numbered();
    let bytes = serde_json::to_vec_pretty(recipe)?;
    for name in ["region-recipe.json", "result.strehl-edits.json"] {
        let mut file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(directory.join(name))
            .context("Saving the run's edit recipe")?;
        file.write_all(&bytes)?;
        file.sync_all()?;
    }
    // The new run's photograph keeps its cleared dust dots.
    crate::edit_workspace::write_new_ground_spots(
        &directory.join("result.strehl-edits.json"),
        &recipe.ground_spots,
    )?;
    // And its Relief (lane relief).
    crate::edit_workspace::write_new_relief(
        &directory.join("result.strehl-edits.json"),
        &strehl_edit::ReliefFile::of(recipe),
    )?;
    // And its plate (lane qf-plate): the render itself never turns.
    crate::edit_workspace::plate::write_new_plate(
        &directory.join("result.strehl-edits.json"),
        recipe.plate,
    )?;
    // And its key areas (lane qf-keyarea).
    crate::edit_workspace::key_areas::write_new_key_areas(
        &directory.join("result.strehl-edits.json"),
        &strehl_edit::KeyAreasFile::of(recipe),
    )?;
    Ok(())
}

fn run_render(
    request: &RenderRequest,
    region_only: Option<&RegionOnlySource>,
    cancelled: &Arc<AtomicBool>,
    sender: &SyncSender<RenderEvent>,
) -> RenderOutcome {
    if request.settings.session.is_some() && region_only.is_none() {
        return session::run_session_render(request, cancelled, sender);
    }
    let mut job_directory = None;
    let result = (|| -> Result<RenderOutcome> {
        validate_settings(request)?;
        let source = canonical_directory(&request.source)?;
        let output_parent = prepare_output_parent(&source, &request.output_parent)?;
        // Re-scan immediately before launch; a stale UI scan must not authorize
        // a folder that is now empty. Only names and sizes are read here.
        let captures = scan(&source, cancelled)?;
        if let Some(recipe) = &request.recipe {
            let count = request
                .settings
                .frame_limit
                .unwrap_or(captures.frames.len())
                .min(captures.frames.len());
            for region in recipe.regions.iter().filter(|region| region.enabled) {
                if let Some(range) = &region.source_range {
                    ensure!(
                        range.last < count,
                        "Region {} needs capture {}, but this run includes only {count}",
                        region.name,
                        range.last + 1
                    );
                }
            }
        }
        let directory = create_job_directory(&output_parent)?;
        job_directory = Some(directory.clone());
        let directory = fs::canonicalize(&directory).context("Resolving the new output folder")?;
        ensure!(
            !path_is_within(&directory, &source) && !path_is_within(&source, &directory),
            "The render folder overlaps the input stack"
        );
        let partial = directory.join("result.partial.tiff");
        let output = directory.join("result.tiff");
        let log = directory.join("render.log");
        // The engine's shared cache, as the CLI and `strehl follow` use it:
        // warp maps, group and alignment-pair journals, verified-archive
        // records and GPU caches are keyed by their inputs, so a later render
        // of the same capture reuses them instead of measuring again.
        let cache = strehl_cli::default_cache_root();
        fs::create_dir_all(&cache).context("Creating the engine cache")?;
        if let Some(recipe) = &request.recipe {
            save_run_recipe(&directory, recipe)?;
        }
        let mut command = render_command(request, &source, &partial)?;
        command.env("STREHL_CACHE_DIR", &cache);
        // Lane frame-blur: this desktop's smear switch, told explicitly (the
        // inherited overrides were removed, and unset reads as the default),
        // and, unless it is off, the library copy of capture verdicts.
        for (key, value) in crate::capture_checks::render_env() {
            command.env(key, value);
        }
        if let Some(original) = region_only {
            ensure!(
                request.recipe.is_some()
                    && request.retain_master
                    && request.settings.session.is_none(),
                "A region-only repair needs its recipe, a retained master and an ordinary stack"
            );
            region_only_arguments(&mut command, original, &directory)?;
        }
        let mut log_file = OpenOptions::new()
            .append(true)
            .create_new(true)
            .open(&log)
            .context("Creating the render log")?;
        let workers = request
            .worker_threads
            .map(|count| count.to_string())
            .unwrap_or_else(|| "engine default".into());
        writeln!(
            log_file,
            "Strehl desktop render\nProgram: {:?}\nArguments: {:?}\nInherited STREHL_* overrides removed; STREHL_CACHE_DIR explicitly set to the shared engine cache {}.\nPixel shift: {}.\nRAYON_NUM_THREADS: {workers}. STREHL_PYRAMID_WORKERS: {workers}.\nExecution limits only; engine canonical reduction order and memory plan preserved.\nTemporal detail smoothing: {} (experimental saved recipe setting).\n",
            command.get_program(),
            command.get_args().collect::<Vec<_>>(),
            crate::display_path::display_path(&cache),
            if pixel_shift_requested(&command) {
                "four-shot groups assembled from measured channels (STREHL_PIXEL_SHIFT=remosaic)"
            } else {
                "off (no recorded four-shot group)"
            },
            if request.settings.temporal_energy {
                "on"
            } else {
                "off"
            }
        )?;
        if let Some(original) = region_only {
            writeln!(
                log_file,
                "Region-only repair: only the painted regions are rebuilt, against {}; alignment {}.\n",
                original.master.display(),
                match &original.warp_map {
                    Some(map) => format!("from {}", map.display()),
                    None => "from the shared engine cache".into(),
                }
            )?;
        }
        command.stdout(Stdio::from(log_file.try_clone()?));
        command.stderr(Stdio::from(log_file));
        command.stdin(Stdio::null());
        command.current_dir(&directory);
        let _ = sender.try_send(RenderEvent::Started {
            directory: directory.clone(),
            output: output.clone(),
            log: log.clone(),
        });
        match run_process(&mut command, cancelled, sender, &log)? {
            ProcessResult::Cancelled => Ok(RenderOutcome::Cancelled { directory }),
            ProcessResult::Exited(status) => {
                ensure!(
                    status.success(),
                    "The engine exited with {status}. Full output: {}",
                    crate::display_path::display_path(&log)
                );
                ensure!(
                    !cancelled.load(Ordering::Relaxed),
                    "Render cancelled before publication"
                );
                publish_completed_render(request, &directory, &partial, &output, cancelled)?;
                Ok(RenderOutcome::Completed {
                    directory,
                    output,
                    log,
                })
            }
        }
    })();
    let outcome = match result {
        Ok(outcome) => outcome,
        Err(_) if cancelled.load(Ordering::Relaxed) && job_directory.is_some() => {
            RenderOutcome::Cancelled {
                directory: job_directory.unwrap(),
            }
        }
        Err(error) => RenderOutcome::Failed {
            directory: job_directory,
            message: format!("{error:#}"),
        },
    };
    match &outcome {
        RenderOutcome::Cancelled { directory }
        | RenderOutcome::Failed {
            directory: Some(directory),
            ..
        } => discard_partial_record(directory),
        _ => {}
    }
    outcome
}

fn validate_settings(request: &RenderRequest) -> Result<()> {
    if let Some(reason) = temporal_settings_blocker(
        &request.settings,
        request.pyramid_gate,
        request.recipe.as_ref(),
    ) {
        bail!("{reason}");
    }
    if let Some(recipe) = &request.recipe {
        recipe.validate()?;
        ensure!(
            request.retain_master,
            "Regional edits require a retained linear master"
        );
    }
    ensure!(
        !(request.settings.auto_exposure && request.exposure_ev.is_some()),
        "Choose either automatic exposure or an explicit exposure, not both"
    );
    if let Some(limit) = request.settings.frame_limit {
        ensure!(limit > 0, "Capture limit must be at least one");
    }
    if let Some(exposure) = request.exposure_ev {
        ensure!(
            exposure.is_finite() && (-12.0..=12.0).contains(&exposure),
            "Exposure must be finite and between -12 and +12 EV"
        );
    }
    if let Some(gate) = request.pyramid_gate {
        ensure!(
            gate.is_finite() && gate >= 0.0,
            "The pyramid gate must be finite and nonnegative"
        );
    }
    if let Some(threads) = request.worker_threads {
        ensure!(
            threads > 0 && threads <= 1024,
            "Worker count must be between 1 and 1024"
        );
    }
    if let Some(bands) = request.settings.pyramid_bands {
        ensure!(
            (1..=12).contains(&bands),
            "Detail bands must be between 1 and 12"
        );
    }
    if let Some(exponent) = request.settings.pyramid_exponent {
        ensure!(
            exponent.is_finite() && exponent > 0.0,
            "Selection exponent must be finite and positive"
        );
    }
    if let Some(sharpen) = request.settings.pyramid_sharpen {
        ensure!(
            sharpen.is_finite() && sharpen >= 1.0,
            "Selection ramp must be finite and at least 1.0"
        );
    }
    ensure!(
        !request.executable.as_os_str().is_empty(),
        "Choose the Strehl engine executable"
    );
    Ok(())
}

/// The engine arguments of a region-only repair, and its alignment: the
/// original run's warp map copied into the new run's folder, so the engine
/// reads that copy and never writes the original run or a capture sidecar.
pub(crate) fn region_only_arguments(
    command: &mut Command,
    original: &RegionOnlySource,
    directory: &Path,
) -> Result<()> {
    command
        .arg("--region-only-master")
        .arg(&original.master)
        .arg("--region-only-photo")
        .arg(&original.photo)
        .arg("--reuse-ca-from")
        .arg(&original.log);
    if let Some(map) = &original.warp_map {
        let copy = directory.join("original.warpmap.txt");
        fs::copy(map, &copy).context("Copying the original render's warp map")?;
        command.env("STREHL_WARPMAP", &copy);
    }
    Ok(())
}

/// The switch that restores the old sending of every recipe (`always`).
pub(crate) const REGION_RECIPE_ENV: &str = "STREHL_REGION_RECIPE";

/// When the engine gets the run's recipe as `--region-recipe` (lane
/// spot-tool, round 6). The engine reads it only for enabled source-range
/// regions (`merge_cmd/region-repair.rs` `Repairs::regions`), and on a
/// pixel-shift stack its presence alone turns colour carry off and, with it,
/// the optical restoration (`colour-carry.rs` and `optical-restore.rs`
/// `activate_if_requested`: "region repair is on"). A development (crop,
/// heals, look, ground key, dots) is applied when the photograph is
/// developed, never at stacking.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum RegionRecipeSending {
    /// Only a recipe with an enabled source-range region (the default).
    Repairs,
    /// Any recipe, as before (`STREHL_REGION_RECIPE=always`).
    Always,
}

impl RegionRecipeSending {
    pub(crate) fn from_env_value(value: Option<&str>) -> Self {
        match value.map(str::trim) {
            Some("always") => Self::Always,
            _ => Self::Repairs,
        }
    }

    fn sends(self, recipe: &strehl_edit::DevelopmentRecipe) -> bool {
        self == Self::Always || recipe.has_source_repairs()
    }
}

pub(crate) fn render_command(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
) -> Result<Command> {
    let sending =
        RegionRecipeSending::from_env_value(std::env::var(REGION_RECIPE_ENV).ok().as_deref());
    render_command_with(request, source, partial, sending)
}

pub(crate) fn render_command_with(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
    sending: RegionRecipeSending,
) -> Result<Command> {
    if let Some(reason) = temporal_settings_blocker(
        &request.settings,
        request.pyramid_gate,
        request.recipe.as_ref(),
    ) {
        bail!("{reason}");
    }
    let mut command = crate::engine::command(&request.executable)?;
    command
        .arg("stack")
        .arg(source)
        .args(["--merge", "pyramid", "--srgb", "--out"])
        .arg(partial);
    let directory = partial
        .parent()
        .context("The render output needs a parent directory")?;
    if request.retain_master {
        command
            .arg("--linear-master")
            .arg(directory.join("master.partial.tiff"));
    }
    // Temporal mode refuses the repair consumer. A development-only recipe
    // stays saved beside the output, without sending an inert repair argument
    // (which would turn colour carry and the restoration off). An enabled
    // source-range repair was explicitly refused above in temporal mode.
    if request.recipe.as_ref().is_some_and(|r| sending.sends(r))
        && !request.settings.temporal_energy
    {
        command
            .arg("--region-recipe")
            .arg(directory.join("region-recipe.json"));
    }
    if let Some(exposure) = request.exposure_ev {
        command.arg(format!("--exposure={exposure}"));
    }
    if request.settings.auto_exposure {
        command.arg("--auto-exposure");
    }
    if let Some(limit) = request.settings.frame_limit {
        command.arg(format!("--limit={limit}"));
    }
    if request.settings.confidence_map {
        command.arg("--confidence-map").arg(
            partial
                .parent()
                .context("The render output needs a parent directory")?
                .join("confidence.partial.tiff"),
        );
    }
    if let Some(gate) = request.pyramid_gate {
        command.arg(format!("--pyramid-gate={gate}"));
    }
    if let Some(bands) = request.settings.pyramid_bands {
        command.arg(format!("--pyramid-bands={bands}"));
    }
    if let Some(exponent) = request.settings.pyramid_exponent {
        command.arg(format!("--pyramid-exponent={exponent}"));
    }
    if let Some(sharpen) = request.settings.pyramid_sharpen {
        command.arg(format!("--pyramid-sharpen={sharpen}"));
    }
    if request.settings.resampler != Resampler::CatmullRom {
        command.arg(format!(
            "--resampler={}",
            request.settings.resampler.cli_name()
        ));
    }
    if request.settings.binned {
        command.arg("--binned");
    }
    if !request.settings.correct_lateral_ca {
        command.arg("--fix-ca=off");
    }
    // Only the departure from the engine default is passed, like `--fix-ca`;
    // an inherited STREHL_REFINE_CA is removed with every other STREHL_ override.
    if !(request.settings.correct_lateral_ca && request.settings.refine_lateral_ca) {
        command.arg("--refine-ca=off");
    }
    if request.settings.crop_to_coverage {
        command.arg("--cover=crop");
    }
    // Only the departure from the engine's default (safe), like `--fix-ca`.
    if request.settings.detail != Detail::Safe {
        command.arg(format!("--detail={}", request.settings.detail.cli_name()));
    }
    configure_render_environment(&mut command, request, std::env::vars_os());
    // X15: the records "This region" reads, beside the photograph: the depth
    // map the restoration measures anyway, and one line per highlight plane.
    // Neither changes a pixel (survey 2, X15; timed in
    // experiments/night-2026-12-07/desktop.md).
    command.env(crate::region_provenance::DEPTH_MAP_ENV, "on");
    command.env(
        crate::region_provenance::HIGHLIGHT_REPORT_ENV,
        crate::region_provenance::highlight_report_path(directory),
    );
    // The specular-subject switches, named either way so the choice never
    // rests on the engine's default (an engine without them ignores them).
    let s = &request.settings;
    command.env(
        "STREHL_ALIGN_TILES",
        if s.infocus_alignment {
            "infocus"
        } else {
            "ladder"
        },
    );
    command.env(
        "STREHL_HIGHLIGHT_SHIFT",
        if s.highlight_shift_fallback {
            "fallback"
        } else {
            "refuse"
        },
    );
    command.env(
        "STREHL_TONE_GROUND",
        if s.ground_key { "key" } else { "off" },
    );
    command.env(
        strehl_edit::finish_switches::GROUND_REGION,
        if s.ground_robust { "robust" } else { "off" },
    );
    // N3: only a capture that has guide frames is aligned to them.
    if request.settings.guide_align && has_guide_frames(source) {
        command.env("STREHL_GUIDE_ALIGN", "on");
    }
    // A capture that records four-shot groups is stacked as its focal planes,
    // each assembled from its four members' measured channels, as `scan`
    // lists it. Set after the inherited overrides are removed.
    if strehl_cli::pixel_shift_cmd::four_shot_planes(source)
        .context("Reading the capture's pixel-shift groups")?
        .is_some()
    {
        command.env(strehl_cli::pixel_shift_cmd::PIXEL_SHIFT_ENV, "remosaic");
        // N11, named either way so the choice never rests on the engine's
        // default.
        command.env(
            "STREHL_PIXEL_SHIFT_ASSEMBLY",
            if request.settings.rebuild_refused_groups {
                "refused"
            } else {
                "gated"
            },
        );
        command.env(
            "STREHL_RESTORE_GLINTS",
            if request.settings.carry_glints {
                "carry"
            } else {
                "guard"
            },
        );
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x0800_0000); // CREATE_NO_WINDOW, no shell involved.
    }
    Ok(command)
}

/// A capture recorded as four-shot groups (its manifest), for the options
/// that only apply to them; the render decides from the groups themselves.
pub(crate) fn records_four_shot(source: &Path) -> bool {
    fs::read(source.join("manifest.json"))
        .ok()
        .and_then(|bytes| serde_json::from_slice::<serde_json::Value>(&bytes).ok())
        .and_then(|m| m["pixel_shift_shots"].as_u64())
        .is_some_and(|shots| shots >= 4)
}

/// A capture planned with highlight groups (its manifest's `plan.highlight`),
/// for the options that only apply to them.
pub(crate) fn records_highlight_groups(source: &Path) -> bool {
    fs::read(source.join("manifest.json"))
        .ok()
        .and_then(|bytes| serde_json::from_slice::<serde_json::Value>(&bytes).ok())
        .is_some_and(|m| m["plan"]["highlight"].is_object())
}

/// The capture's guide frames' record (N3/N4), as the engine discovers it.
pub(crate) fn has_guide_frames(source: &Path) -> bool {
    source.join("guide").join("guide.json").is_file()
}

/// Whether `command` assembles four-shot groups (see [`render_command`]).
pub(crate) fn pixel_shift_requested(command: &Command) -> bool {
    command.get_envs().any(|(name, value)| {
        name == strehl_cli::pixel_shift_cmd::PIXEL_SHIFT_ENV
            && value == Some(std::ffi::OsStr::new("remosaic"))
    })
}

fn configure_render_environment(
    command: &mut Command,
    request: &RenderRequest,
    environment: impl IntoIterator<Item = (std::ffi::OsString, std::ffi::OsString)>,
) {
    // Keep OS variables, but bind every processing override to the saved recipe.
    remove_experimental_overrides(command, environment);
    command.env("STREHL_UI_PROGRESS", "1");
    // Fold on the GPU when this machine has an eligible one; the engine says
    // which it used, and the pixels are identical either way. A render asked
    // for on the CPU after a device failure folds there (X2).
    command.env(
        "STREHL_GPU_FOLD",
        if request.cpu_fold { "off" } else { "auto" },
    );
    command.env(
        "STREHL_TEMPORAL_ENERGY",
        if request.settings.temporal_energy {
            "on"
        } else {
            "off"
        },
    );
    // The library's photograph compressed (Deflate, horizontal predictor):
    // the same pixels, about 38 % smaller; the master is not (the editor
    // opens it) (survey 2, E12).
    command.env(strehl_cli::TIFF_COMPRESS_ENV, "deflate");
    command.env_remove("RAYON_NUM_THREADS");
    if let Some(threads) = request.worker_threads {
        command.env("RAYON_NUM_THREADS", threads.to_string());
        command.env("STREHL_PYRAMID_WORKERS", threads.to_string());
    }
}

pub(crate) fn remove_experimental_overrides(
    command: &mut Command,
    environment: impl IntoIterator<Item = (std::ffi::OsString, std::ffi::OsString)>,
) {
    for (name, _) in environment {
        if name
            .to_string_lossy()
            .to_ascii_uppercase()
            .starts_with("STREHL_")
        {
            command.env_remove(name);
        }
    }
}

fn canonical_directory(path: &Path) -> Result<PathBuf> {
    let canonical = fs::canonicalize(path)
        .with_context(|| format!("Finding {}", crate::display_path::display_path(path)))?;
    ensure!(
        canonical.is_dir(),
        "{} is not a folder",
        crate::display_path::display_path(path)
    );
    Ok(canonical)
}

/// Resolve existing ancestors before any write. In particular, creating a new
/// export folder must not quietly create a directory inside the RAW corpus.
pub(crate) fn prepare_output_parent(source: &Path, requested: &Path) -> Result<PathBuf> {
    ensure!(
        !requested.as_os_str().is_empty(),
        "Choose an output folder in Adjust > Destination"
    );
    if requested
        .try_exists()
        .context("Checking the output folder")?
    {
        let directory = canonical_directory(requested)?;
        validate_output_parent(source, &directory)?;
        return Ok(directory);
    }
    ensure!(
        !requested
            .components()
            .any(|component| component == std::path::Component::ParentDir),
        "Choose a new output folder without parent-directory (..) components"
    );
    let absolute = if requested.is_absolute() {
        requested.to_path_buf()
    } else {
        std::env::current_dir()
            .context("Finding the working folder")?
            .join(requested)
    };
    let mut ancestor = absolute.as_path();
    let mut missing = Vec::new();
    while !ancestor
        .try_exists()
        .context("Checking the output folder's ancestors")?
    {
        missing.push(
            ancestor
                .file_name()
                .context("The output path has no existing ancestor")?
                .to_os_string(),
        );
        ancestor = ancestor
            .parent()
            .context("The output path has no existing ancestor")?;
    }
    let mut directory = canonical_directory(ancestor)?;
    validate_output_parent(source, &directory)?;
    let mut intended = directory.clone();
    for component in missing.iter().rev() {
        intended.push(component);
    }
    validate_output_parent(source, &intended)?;
    for component in missing.into_iter().rev() {
        directory.push(component);
        fs::create_dir(&directory).with_context(|| {
            format!(
                "Creating output folder {}",
                crate::display_path::display_path(&directory)
            )
        })?;
        directory = canonical_directory(&directory)?;
        validate_output_parent(source, &directory)?;
    }
    Ok(directory)
}

fn path_is_within(path: &Path, root: &Path) -> bool {
    #[cfg(windows)]
    {
        // Windows canonical paths use a verbatim prefix; compare ancestry with
        // the OS's normal case-insensitive drive/path spelling convention.
        fn normal(path: &Path) -> String {
            path.to_string_lossy()
                .replace('/', "\\")
                .trim_start_matches(r"\\?\")
                .trim_end_matches('\\')
                .to_lowercase()
        }
        let path = normal(path);
        let root = normal(root);
        path == root
            || path
                .strip_prefix(&root)
                .is_some_and(|suffix| suffix.starts_with('\\'))
    }
    #[cfg(not(windows))]
    {
        path.starts_with(root)
    }
}

pub(crate) fn validate_output_parent(source: &Path, output_parent: &Path) -> Result<()> {
    ensure!(
        !path_is_within(output_parent, source),
        "Choose an output folder outside the input stack"
    );
    validate_corpus_destination(output_parent)
}

fn validate_corpus_destination(output_parent: &Path) -> Result<()> {
    #[cfg(not(windows))]
    let _ = output_parent;
    #[cfg(windows)]
    for corpus in [Path::new(r"C:\dev\macro"), Path::new(r"D:\personal\macro")] {
        let corpus = fs::canonicalize(corpus).unwrap_or_else(|_| corpus.to_path_buf());
        ensure!(
            !path_is_within(output_parent, &corpus),
            "The photograph corpus is read-only; choose an output folder elsewhere"
        );
    }
    Ok(())
}

pub(crate) fn validate_export_destination(
    source: Option<&Path>,
    output_parent: &Path,
) -> Result<()> {
    let parent = canonical_directory(output_parent)?;
    if let Some(source) = source {
        return validate_output_parent(source, &parent);
    }
    validate_corpus_destination(&parent)
}

pub(crate) fn create_job_directory(parent: &Path) -> Result<PathBuf> {
    let timestamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .context("The system clock precedes 1970")?
        .as_millis();
    for _ in 0..100 {
        let sequence = NEXT_JOB.fetch_add(1, Ordering::Relaxed);
        let directory = parent.join(format!(
            "strehl-{timestamp}-{}-{sequence}",
            std::process::id()
        ));
        match fs::create_dir(&directory) {
            Ok(()) => return Ok(directory),
            Err(error) if error.kind() == std::io::ErrorKind::AlreadyExists => continue,
            Err(error) => {
                return Err(error).with_context(|| {
                    format!(
                        "Creating render folder {}. Choose another folder in Adjust > Destination",
                        crate::display_path::display_path(&directory)
                    )
                });
            }
        }
    }
    bail!("Could not reserve a new render folder")
}

fn publish_completed_render(
    request: &RenderRequest,
    directory: &Path,
    partial: &Path,
    output: &Path,
    cancelled: &AtomicBool,
) -> Result<()> {
    // An external worker that ignored the requested mode must not publish as On.
    let temporal = request
        .settings
        .temporal_energy
        .then(|| prepare_temporal_publication(directory, request.retain_master, cancelled))
        .transpose()?;
    if request.retain_master {
        publish_linear_master(directory, cancelled)?;
    }
    publish_render_outputs(partial, output, request.settings.confidence_map, cancelled)?;
    if let Some(receipt) = temporal {
        publish_temporal_mapping(directory, &receipt, cancelled)?;
    }
    take_the_history_along(request.history_of.as_deref(), output);
    Ok(())
}

/// What the person holds on the photograph that this render was asked from, and how far an
/// agent may go there, binds for the new one too. A fault stops no render that is done: the
/// new photograph's own history says it, or, where not even that can be written, the log.
pub(crate) fn take_the_history_along(photo: Option<&Path>, output: &Path) {
    let Some(photo) = photo else {
        return;
    };
    let edits = crate::edit_workspace::recipe_path;
    if let Err(error) =
        strehl_edit::history::history_for_a_new_render(&edits(photo), &edits(output))
        && let Ok(mut log) = OpenOptions::new()
            .append(true)
            .open(output.with_file_name("render.log"))
    {
        let _ = writeln!(
            log,
            "The history of the photograph that this render was asked from did not come along: {error:#}"
        );
    }
}

fn temporal_file_identity(path: &Path, cancelled: &AtomicBool) -> Result<(u64, String)> {
    use sha2::{Digest, Sha256};
    let mut file = File::open(path).context("Reading a temporal output identity")?;
    let mut hash = Sha256::new();
    let mut bytes = 0_u64;
    let mut buffer = [0_u8; 64 * 1024];
    loop {
        ensure!(
            !cancelled.load(Ordering::Relaxed),
            "Render cancelled before publication"
        );
        let count = file.read(&mut buffer)?;
        if count == 0 {
            break;
        }
        bytes += count as u64;
        hash.update(&buffer[..count]);
    }
    let digest = hash
        .finalize()
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect();
    Ok((bytes, digest))
}

fn prepare_temporal_publication(
    directory: &Path,
    retain_master: bool,
    cancelled: &AtomicBool,
) -> Result<serde_json::Value> {
    ensure!(
        !directory.join("temporal-publication.json").exists(),
        "Temporal publication record already exists"
    );
    let worker_path = directory.join("result.partial.tiff.temporal-energy.json");
    // Source paths and the resolved warp map grow with bracket length.
    let worker_bytes = crate::edit_workspace::read_bounded(&worker_path, 64 * 1024 * 1024)
        .context("Temporal detail smoothing requires its completed engine receipt")?;
    let worker: serde_json::Value =
        serde_json::from_slice(&worker_bytes).context("Reading the temporal engine receipt")?;
    ensure!(
        worker["schema"] == "strehl-experimental-temporal-energy-v1"
            && worker["mode"] == "On"
            && worker["completion"] == "images written and hashed",
        "The engine receipt does not confirm temporal detail smoothing On"
    );
    let mut artifacts = Vec::new();
    for (key, from, to) in [
        ("completed_output", "result.partial.tiff", "result.tiff"),
        (
            "completed_linear_master",
            "master.partial.tiff",
            "master.tiff",
        ),
    ] {
        if key == "completed_linear_master" && !retain_master {
            ensure!(
                worker[key].is_null(),
                "Unexpected temporal editing master identity"
            );
            continue;
        }
        let staging = directory.join(from);
        ensure!(
            worker[key]["path"]
                .as_str()
                .is_some_and(|value| Path::new(value) == staging),
            "Temporal engine receipt has the wrong {key} path"
        );
        let (bytes, sha256) = temporal_file_identity(&staging, cancelled)?;
        ensure!(
            bytes > 0
                && worker[key]["bytes"].as_u64() == Some(bytes)
                && worker[key]["sha256"].as_str() == Some(sha256.as_str()),
            "Temporal engine receipt does not match the {key} bytes"
        );
        artifacts.push(serde_json::json!({
            "worker_path":staging, "published_path":directory.join(to),
            "bytes":bytes, "sha256":sha256,
        }));
    }
    use sha2::{Digest, Sha256};
    let worker_hash: String = Sha256::digest(&worker_bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect();
    Ok(serde_json::json!({
        "schema":"strehl-desktop-temporal-publication-v1", "mode":"on",
        "worker_receipt":{"path":worker_path,"bytes":worker_bytes.len(),"sha256":worker_hash},
        "artifacts":artifacts,
        "identity_scope":"Worker bytes verified before same-directory no-replace publication; original worker receipt remains unchanged.",
        "completion":"images published",
    }))
}

fn publish_temporal_mapping(
    directory: &Path,
    receipt: &serde_json::Value,
    cancelled: &AtomicBool,
) -> Result<()> {
    ensure!(
        !cancelled.load(Ordering::Relaxed),
        "Render cancelled before publication"
    );
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(directory.join("temporal-publication.json"))
        .context("Saving the temporal output publication record")?;
    let mut bytes = serde_json::to_vec_pretty(receipt)?;
    bytes.push(b'\n');
    file.write_all(&bytes)?;
    file.sync_all()
        .context("Syncing the temporal output publication record")
}

fn publish_render_outputs(
    partial: &Path,
    output: &Path,
    confidence_map: bool,
    cancelled: &AtomicBool,
) -> Result<()> {
    // C8 step 7 (lane c8b): the engine writes the four-shot groups' record
    // beside its `--out`, so a desktop render leaves it under the partial
    // name; it is given its final name with the other outputs, or the
    // stillness trace never finds it.
    publish_group_record(partial, output, cancelled)
        .context("Publishing the four-shot groups' record")?;
    if confidence_map {
        let directory = output
            .parent()
            .context("The render output needs a parent directory")?;
        publish_output(
            &directory.join("confidence.partial.tiff"),
            &directory.join("confidence.tiff"),
            cancelled,
        )
        .context("Publishing the requested confidence map")?;
    }
    publish_output(partial, output, cancelled)
}

/// The per-group record beside a partial output, under its final name: read
/// whole and checked to be a record first. A render without one (not four
/// shots) has nothing to publish.
fn publish_group_record(partial: &Path, output: &Path, cancelled: &AtomicBool) -> Result<()> {
    let from = strehl_cli::stillness_trace::record_path(partial);
    if !from.is_file() {
        return Ok(());
    }
    let bytes = crate::edit_workspace::read_bounded(&from, 64 * 1024 * 1024)?;
    let record: serde_json::Value =
        serde_json::from_slice(&bytes).context("The engine's group record is not JSON")?;
    ensure!(
        record["version"].is_u64() && record["groups"].is_array(),
        "The engine's group record is incomplete"
    );
    ensure!(
        !cancelled.load(Ordering::Relaxed),
        "Render cancelled before publication"
    );
    publish_no_replace(&from, &strehl_cli::stillness_trace::record_path(output))
}

/// A render that failed or was cancelled keeps no record under its partial
/// name to be read as a finished render's (lane c8b).
pub(crate) fn discard_partial_record(directory: &Path) {
    let _ = fs::remove_file(strehl_cli::stillness_trace::record_path(
        &directory.join("result.partial.tiff"),
    ));
}

fn publish_linear_master(directory: &Path, cancelled: &AtomicBool) -> Result<()> {
    let partial = directory.join("master.partial.tiff");
    // Validate the complete float image, including embedded color and recipe
    // metadata. The SDR viewer would accept a wrongly encoded integer TIFF.
    let image = strehl_edit::load_tiff(&partial).context("Validating the linear master")?;
    ensure!(
        image.origin == strehl_edit::ImageOrigin::SceneLinear,
        "The engine's editing master is not scene-linear"
    );
    ensure!(
        image.baseline.is_some(),
        "The editing master has no display baseline"
    );
    let recipe_path = directory.join("region-recipe.json");
    let expected = if recipe_path.is_file() {
        let bytes = crate::edit_workspace::read_bounded(&recipe_path, 2 * 1024 * 1024)?;
        serde_json::from_slice::<strehl_edit::DevelopmentRecipe>(&bytes)?
    } else {
        strehl_edit::DevelopmentRecipe::default()
    };
    image
        .validate_source_repairs(&expected)
        .context("The engine did not apply the requested source-region repairs")?;
    let result_size = image::image_dimensions(directory.join("result.partial.tiff"))
        .context("Reading the SDR photograph dimensions")?;
    ensure!(
        (image.width, image.height) == result_size,
        "The editing master and photograph have different dimensions"
    );
    drop(image);
    ensure!(
        !cancelled.load(Ordering::Relaxed),
        "Render cancelled before publication"
    );
    publish_no_replace(&partial, &directory.join("master.tiff"))
}

fn publish_output(partial: &Path, output: &Path, cancelled: &AtomicBool) -> Result<()> {
    let metadata = fs::metadata(partial).context("The engine did not write its TIFF output")?;
    ensure!(
        metadata.is_file() && metadata.len() > 0,
        "The engine wrote no image data"
    );
    crate::preview::validate_tiff(partial)
        .context("The engine's TIFF is incomplete or exceeds the viewer's allocation limit")?;
    ensure!(
        !cancelled.load(Ordering::Relaxed),
        "Render cancelled before publication"
    );
    publish_no_replace(partial, output)
        .context("Publishing the completed TIFF without replacing existing files")
}

pub(crate) fn publish_no_replace(partial: &Path, output: &Path) -> Result<()> {
    ensure!(
        partial.parent() == output.parent(),
        "The completed image must stay in its reserved render folder"
    );
    #[cfg(windows)]
    {
        use windows_sys::Win32::Storage::FileSystem::MoveFileExW;

        let source = windows_path(partial)?;
        let destination = windows_path(output)?;
        // SAFETY: both owned buffers contain valid, NUL-terminated UTF-16 path
        // representations without interior NULs and live across this call.
        // Flags = 0 deliberately omits REPLACE_EXISTING and COPY_ALLOWED:
        // this same-directory rename fails if the final name already exists.
        // https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw
        if unsafe { MoveFileExW(source.as_ptr(), destination.as_ptr(), 0) } == 0 {
            return Err(std::io::Error::last_os_error()).context("Renaming the completed TIFF");
        }
        Ok(())
    }
    #[cfg(not(windows))]
    {
        // A new hard-link entry cannot replace an existing destination.
        fs::hard_link(partial, output).context("Creating the completed TIFF's final name")?;
        fs::remove_file(partial).context("Removing the completed render's temporary name")?;
        Ok(())
    }
}

#[cfg(windows)]
fn windows_path(path: &Path) -> Result<Vec<u16>> {
    use std::os::windows::ffi::OsStrExt;

    let mut encoded: Vec<u16> = path.as_os_str().encode_wide().collect();
    ensure!(
        !encoded.contains(&0),
        "An image path contains a NUL character"
    );
    encoded.push(0);
    Ok(encoded)
}

enum ProcessResult {
    Exited(ExitStatus),
    Cancelled,
}

pub(crate) struct OwnedChild(pub(crate) Child);

impl Drop for OwnedChild {
    fn drop(&mut self) {
        if !matches!(self.0.try_wait(), Ok(Some(_))) {
            let _ = self.0.kill();
        }
        let _ = self.0.wait();
    }
}

fn run_process(
    command: &mut Command,
    cancelled: &AtomicBool,
    sender: &SyncSender<RenderEvent>,
    log: &Path,
) -> Result<ProcessResult> {
    if cancelled.load(Ordering::Relaxed) {
        return Ok(ProcessResult::Cancelled);
    }
    let mut child = OwnedChild(command.spawn().context("Starting the Strehl engine")?);
    let mut live_log = File::open(log).context("Opening live render output")?;
    let mut reader = LiveLogReader {
        evidence: log.parent().map(|directory| {
            crate::evidence_file::EvidenceTail::new(directory.join(crate::evidence_file::FILE_NAME))
        }),
        live: log.parent().map(|directory| {
            crate::evidence_file::LiveTail::new(
                directory.join(crate::evidence_file::LIVE_FILE_NAME),
            )
        }),
        ..LiveLogReader::default()
    };
    loop {
        if cancelled.load(Ordering::Relaxed) {
            let _ = child.0.kill();
            child.0.wait().context("Waiting for the cancelled engine")?;
            tail_log(&mut live_log, sender, &mut reader, true)?;
            return Ok(ProcessResult::Cancelled);
        }
        let caught_up = tail_log(&mut live_log, sender, &mut reader, false)?;
        if let Some(status) = child
            .0
            .try_wait()
            .context("Checking the owned engine process")?
        {
            if !drain_log(&mut live_log, sender, &mut reader, cancelled)? {
                return Ok(ProcessResult::Cancelled);
            }
            return Ok(ProcessResult::Exited(status));
        }
        thread::sleep(if caught_up {
            Duration::from_millis(50)
        } else {
            LOG_RETRY
        });
    }
}

#[derive(Default)]
struct LiveLogReader {
    decoder: Utf8LogDecoder,
    pending: Option<String>,
    disconnected: bool,
    /// The run's evidence file, followed by its length beside the log.
    evidence: Option<crate::evidence_file::EvidenceTail>,
    /// Its live side file, re-read whole when the engine replaces it.
    live: Option<crate::evidence_file::LiveTail>,
    pending_evidence: Option<Box<crate::evidence_file::EvidenceBatch>>,
}

impl LiveLogReader {
    fn flush(&mut self, sender: &SyncSender<RenderEvent>) -> bool {
        let Some(text) = self.pending.take() else {
            return true;
        };
        match sender.try_send(RenderEvent::Log(text)) {
            Ok(()) => true,
            Err(mpsc::TrySendError::Full(RenderEvent::Log(text))) => {
                self.pending = Some(text);
                false
            }
            Err(mpsc::TrySendError::Disconnected(_)) => {
                self.disconnected = true;
                true
            }
            Err(mpsc::TrySendError::Full(_)) => unreachable!("only a log was sent"),
        }
    }

    fn flush_evidence(&mut self, sender: &SyncSender<RenderEvent>) -> bool {
        let Some(batch) = self.pending_evidence.take() else {
            return true;
        };
        match sender.try_send(RenderEvent::Evidence(batch)) {
            Ok(()) => true,
            Err(mpsc::TrySendError::Full(RenderEvent::Evidence(batch))) => {
                self.pending_evidence = Some(batch);
                false
            }
            Err(mpsc::TrySendError::Disconnected(_)) => {
                self.disconnected = true;
                true
            }
            Err(mpsc::TrySendError::Full(_)) => unreachable!("only evidence was sent"),
        }
    }

    /// Forward the evidence file's new records, read only once the log is
    /// caught up, so the log lines the engine wrote before a map (its
    /// analysis domain) always arrive first. Like the log, a full queue keeps
    /// one batch and stops reading; the file stays complete on disk. True when
    /// nothing more is waiting. A read failure stops following the file
    /// without failing the render: reopening reads it whole.
    fn tail_evidence(&mut self, sender: &SyncSender<RenderEvent>) -> bool {
        for _ in 0..LOG_READS_PER_TICK {
            if !self.flush_evidence(sender) {
                return false;
            }
            if self.disconnected {
                return true;
            }
            let Some(tail) = self.evidence.as_mut() else {
                return true;
            };
            let Ok((batch, more)) = tail.poll(EVIDENCE_CHUNK) else {
                self.evidence = None;
                return true;
            };
            self.pending_evidence = batch.map(Box::new);
            if !more {
                if !self.flush_evidence(sender) {
                    return false;
                }
                // The newest live generation, once the evidence is caught up.
                let live = self
                    .live
                    .as_mut()
                    .and_then(crate::evidence_file::LiveTail::poll);
                self.pending_evidence = live.map(|live| {
                    Box::new(crate::evidence_file::EvidenceBatch {
                        header: None,
                        records: Vec::new(),
                        live: Some(live),
                    })
                });
                return self.flush_evidence(sender);
            }
        }
        false
    }
}

/// The file is the spool: a full queue retains one chunk and stops reading.
/// Successful completion drains it before the terminal event can be sent.
/// Cancellation and closing may stop the live drain; the complete log remains
/// on disk, and neither can wait indefinitely for an abandoned UI receiver.
fn drain_log(
    log: &mut File,
    sender: &SyncSender<RenderEvent>,
    reader: &mut LiveLogReader,
    cancelled: &AtomicBool,
) -> Result<bool> {
    loop {
        if cancelled.load(Ordering::Relaxed) {
            return Ok(false);
        }
        if tail_log(log, sender, reader, true)? {
            return Ok(true);
        }
        thread::sleep(LOG_RETRY);
    }
}

fn tail_log(
    log: &mut File,
    sender: &SyncSender<RenderEvent>,
    reader: &mut LiveLogReader,
    finished: bool,
) -> Result<bool> {
    if !reader.flush(sender) {
        return Ok(false);
    }
    if reader.disconnected {
        return Ok(true);
    }
    let mut buffer = [0_u8; LOG_CHUNK];
    // Bound both worker scheduling and memory, independently of log size.
    // UTF-8 replacement can expand invalid bytes by 3x; valid diagnostic text
    // occupies at most one 8 KiB chunk here plus the bounded event queue.
    for _ in 0..LOG_READS_PER_TICK {
        let count = log.read(&mut buffer)?;
        if count == 0 {
            if finished {
                let text = reader.decoder.decode(&[], true);
                reader.pending = (!text.is_empty()).then_some(text);
            }
            return Ok(reader.flush(sender) && reader.tail_evidence(sender));
        }
        let text = reader.decoder.decode(&buffer[..count], false);
        reader.pending = (!text.is_empty()).then_some(text);
        if !reader.flush(sender) {
            return Ok(false);
        }
        if reader.disconnected {
            return Ok(true);
        }
    }
    Ok(false)
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use std::ffi::OsStr;

    #[test]
    fn a_region_only_repair_names_its_original_and_reads_a_copy_of_its_warp_map() {
        let dir = tempfile::tempdir().unwrap();
        let original = dir.path().join("original");
        let fresh = dir.path().join("fresh");
        fs::create_dir_all(original.join("cache")).unwrap();
        fs::create_dir_all(&fresh).unwrap();
        let map = original.join("cache").join("stack-0011.warpmap.txt");
        fs::write(&map, b"warp map of the original run").unwrap();
        let source = RegionOnlySource {
            master: original.join("master.tiff"),
            photo: original.join("result.tiff"),
            log: original.join("render.log"),
            warp_map: Some(map.clone()),
        };
        let mut command = Command::new("strehl");
        region_only_arguments(&mut command, &source, &fresh).unwrap();
        let args: Vec<&OsStr> = command.get_args().collect();
        for (flag, value) in [
            ("--region-only-master", &source.master),
            ("--region-only-photo", &source.photo),
            ("--reuse-ca-from", &source.log),
        ] {
            let at = args.iter().position(|a| *a == OsStr::new(flag)).unwrap();
            assert_eq!(args[at + 1], value.as_os_str(), "{flag}");
        }
        let copy = fresh.join("original.warpmap.txt");
        let warp: Vec<_> = command
            .get_envs()
            .filter(|(k, _)| *k == OsStr::new("STREHL_WARPMAP"))
            .collect();
        assert_eq!(
            warp,
            vec![(OsStr::new("STREHL_WARPMAP"), Some(copy.as_os_str()))]
        );
        assert_eq!(fs::read(&copy).unwrap(), fs::read(&map).unwrap());
        // Without a map of its own, the shared cache's is used: no override.
        let mut command = Command::new("strehl");
        let shared = RegionOnlySource {
            warp_map: None,
            ..source
        };
        region_only_arguments(&mut command, &shared, &fresh).unwrap();
        assert_eq!(command.get_envs().count(), 0);
    }

    pub(crate) struct TestDirectory(PathBuf);

    impl TestDirectory {
        pub(crate) fn new(label: &str) -> Self {
            let directory = create_job_directory(&std::env::temp_dir()).unwrap();
            let path = directory.join(label);
            fs::create_dir(&path).unwrap();
            Self(path)
        }

        pub(crate) fn path(&self) -> &Path {
            &self.0
        }
    }

    impl Drop for TestDirectory {
        fn drop(&mut self) {
            // Only remove the fresh directory reserved by this fixture.
            if let Some(parent) = self.0.parent() {
                let _ = fs::remove_dir_all(parent);
            }
        }
    }

    fn request(source: PathBuf, output_parent: PathBuf) -> RenderRequest {
        RenderRequest {
            history_of: None,
            cpu_fold: false,
            executable: PathBuf::from("strehl"),
            source,
            output_parent,
            exposure_ev: None,
            pyramid_gate: None,
            worker_threads: None,
            settings: RenderSettings::default(),
            retain_master: false,
            recipe: None,
        }
    }

    /// A recipe with one region that rebuilds planes 3 to 9, enabled or not.
    fn source_range_recipe(enabled: bool) -> strehl_edit::DevelopmentRecipe {
        strehl_edit::DevelopmentRecipe {
            regions: vec![strehl_edit::RegionAdjustment {
                id: "repair-1".into(),
                name: "Depth repair 1".into(),
                note: String::new(),
                shape: strehl_edit::RegionShape::Ellipse {
                    center: [0.5, 0.5],
                    radius: [0.1, 0.1],
                },
                feather: 0.4,
                enabled,
                adjustments: Default::default(),
                source_range: Some(strehl_edit::SourceRange { first: 3, last: 9 }),
            }],
            ..Default::default()
        }
    }

    /// A photograph's development: a crop, a heal, a look, the ground key and
    /// a dust dot, and no source-range region.
    fn development_recipe() -> strehl_edit::DevelopmentRecipe {
        let mut recipe = strehl_edit::DevelopmentRecipe {
            crop: Some(strehl_edit::Crop {
                min: [0.1, 0.1],
                max: [0.9, 0.8],
                angle_deg: 0.0,
            }),
            backdrop: Some(strehl_edit::Backdrop {
                threshold: 1e-4,
                softness: 1.0,
                key: strehl_edit::BackdropKey::Ground,
                enabled: true,
                pedestal: 1e-4,
            }),
            ..Default::default()
        };
        recipe
            .heals
            .push(crate::develop_station::auto_heal([0.5, 0.5], [0.02, 0.03]));
        recipe.global.contrast = 20.0;
        recipe.ground_spots = vec![strehl_edit::GroundSpot {
            frame: [64, 48],
            origin: [10, 12],
            lit: vec![[0, 1, 3]],
            edge: Vec::new(),
            enabled: true,
        }];
        recipe
    }

    fn arguments(request: &RenderRequest, sending: RegionRecipeSending) -> Vec<String> {
        let partial = Path::new("out/result.partial.tiff");
        render_command_with(request, &request.source, partial, sending)
            .unwrap()
            .get_args()
            .map(|v| v.to_string_lossy().into_owned())
            .collect()
    }

    #[test]
    fn the_engine_gets_the_recipe_only_for_a_source_range_repair() {
        let mut plain = request(PathBuf::from("captures/stack"), PathBuf::from("outputs"));
        plain.retain_master = true;
        let none = arguments(&plain, RegionRecipeSending::Repairs);
        assert!(!none.iter().any(|a| a == "--region-recipe"));
        // A development (crop, heal, look, key, dots): the engine sees what
        // it sees with no photograph open.
        let mut developed = plain.clone();
        developed.recipe = Some(development_recipe());
        assert_eq!(arguments(&developed, RegionRecipeSending::Repairs), none);
        // A disabled repair region: the same.
        let mut disabled = plain.clone();
        disabled.recipe = Some(source_range_recipe(false));
        assert_eq!(arguments(&disabled, RegionRecipeSending::Repairs), none);
        // An enabled repair region: the engine needs the recipe.
        let mut repair = plain.clone();
        repair.recipe = Some(source_range_recipe(true));
        assert!(
            arguments(&repair, RegionRecipeSending::Repairs)
                .iter()
                .any(|a| a == "--region-recipe")
        );
        // The off value restores the old sending of any recipe.
        assert!(
            arguments(&developed, RegionRecipeSending::Always)
                .iter()
                .any(|a| a == "--region-recipe")
        );
        assert_eq!(
            RegionRecipeSending::from_env_value(None),
            RegionRecipeSending::Repairs
        );
        assert_eq!(
            RegionRecipeSending::from_env_value(Some("always")),
            RegionRecipeSending::Always
        );
    }

    #[test]
    fn editing_master_and_recipe_are_explicit_arguments_in_the_reserved_run() {
        let mut request = request(PathBuf::from("input with spaces"), PathBuf::from("outputs"));
        request.retain_master = true;
        request.recipe = Some(source_range_recipe(true));
        let partial = Path::new("output with spaces/result.partial.tiff");
        let command = render_command(&request, &request.source, partial).unwrap();
        let args = command
            .get_args()
            .map(|v| v.to_string_lossy().into_owned())
            .collect::<Vec<_>>();
        let has_pair = |key: &str, path: &Path| {
            args.windows(2)
                .any(|pair| pair[0] == key && pair[1] == path.to_string_lossy())
        };
        assert!(has_pair(
            "--linear-master",
            &partial.parent().unwrap().join("master.partial.tiff")
        ));
        assert!(has_pair(
            "--region-recipe",
            &partial.parent().unwrap().join("region-recipe.json")
        ));
        request.retain_master = false;
        assert!(validate_settings(&request).is_err());
    }

    #[test]
    fn master_publication_rejects_wrong_pixels_and_preserves_existing_output() {
        let directory = TestDirectory::new("editing-master-publication");
        let root = directory.path();
        image::RgbImage::new(16, 12)
            .save(root.join("result.partial.tiff"))
            .unwrap();
        let cancelled = AtomicBool::new(false);
        assert!(publish_linear_master(root, &cancelled).is_err());
        fs::copy(
            root.join("result.partial.tiff"),
            root.join("master.partial.tiff"),
        )
        .unwrap();
        assert!(
            publish_linear_master(root, &cancelled).is_err(),
            "an SDR TIFF is not a linear master"
        );
        fs::remove_file(root.join("master.partial.tiff")).unwrap();
        let mut master = strehl_edit::LinearImage {
            width: 16,
            height: 12,
            pixels: vec![1.7; 16 * 12 * 3],
            origin: strehl_edit::ImageOrigin::SceneLinear,
            baseline: Some(strehl_edit::DisplayBaseline {
                black: 0.0,
                white: 1.0,
                contrast: 0.0,
                exposure_gain: 1.0,
                shoulder: None,
            }),
            baked_recipe: None,
        };
        strehl_edit::save_linear_tiff(&root.join("master.partial.tiff"), &master).unwrap();
        cancelled.store(true, Ordering::Relaxed);
        assert!(publish_linear_master(root, &cancelled).is_err());
        assert!(!root.join("master.tiff").exists());
        cancelled.store(false, Ordering::Relaxed);
        fs::write(root.join("master.tiff"), b"existing-image").unwrap();
        assert!(publish_linear_master(root, &cancelled).is_err());
        assert_eq!(
            fs::read(root.join("master.tiff")).unwrap(),
            b"existing-image"
        );
        fs::remove_file(root.join("master.tiff")).unwrap();
        publish_linear_master(root, &cancelled).unwrap();
        let published = strehl_edit::load_tiff(&root.join("master.tiff")).unwrap();
        assert_eq!(published.pixels, master.pixels);
        assert!(!root.join("master.partial.tiff").exists());
        master.width = 12;
        master.height = 16;
        strehl_edit::save_linear_tiff(&root.join("master.partial.tiff"), &master).unwrap();
        assert!(
            publish_linear_master(root, &cancelled).is_err(),
            "same sample count, different shape must fail"
        );
    }

    #[test]
    fn scan_sorts_case_insensitive_arw_filter_and_does_not_recurse() {
        let directory = TestDirectory::new("scan");
        fs::write(directory.path().join("b.ARW"), [1_u8; 3]).unwrap();
        fs::write(directory.path().join("a.arw"), [1_u8; 2]).unwrap();
        fs::write(directory.path().join("ignored.jpg"), [1_u8; 7]).unwrap();
        let nested = directory.path().join("nested");
        fs::create_dir(&nested).unwrap();
        fs::write(nested.join("c.arw"), [1_u8; 11]).unwrap();
        fs::create_dir(directory.path().join("directory.arw")).unwrap();
        let scan = scan(directory.path(), &AtomicBool::new(false)).unwrap();
        assert_eq!(scan.frames.len(), 2);
        assert_eq!(scan.frames[0].path.file_name(), Some(OsStr::new("a.arw")));
        assert_eq!(scan.frames[1].path.file_name(), Some(OsStr::new("b.ARW")));
        assert_eq!(scan.frames[0].bytes, 2);
        assert_eq!(scan.total_bytes, 5);
    }

    #[test]
    fn scan_includes_archived_raws_and_refuses_duplicate_originals() {
        let directory = TestDirectory::new("archive-scan");
        let archived = directory.path().join("frame-000001.ARW.straw");
        fs::write(&archived, b"metadata-only scan fixture").unwrap();
        let scan = scan(directory.path(), &AtomicBool::new(false)).unwrap();
        assert_eq!(scan.frames.len(), 1);
        assert_eq!(scan.frames[0].path.file_name(), archived.file_name());
        fs::write(directory.path().join("frame-000001.ARW"), b"duplicate").unwrap();
        assert!(super::scan(directory.path(), &AtomicBool::new(false)).is_err());
    }

    /// A capture folder recording `groups` (plane, file prefix, members) with a
    /// durable receipt for every file except those named in `unreceipted`.
    fn capture_folder(
        label: &str,
        groups: &[(u64, &str, u64)],
        unreceipted: &[&str],
    ) -> TestDirectory {
        let directory = TestDirectory::new(label);
        let (mut events, mut receipts) = (String::new(), String::new());
        let mut size = 1;
        for &(plane, prefix, members) in groups {
            let files: Vec<_> = (1..=members)
                .map(|member| {
                    let name = format!("{prefix}-{member}.ARW");
                    let sha = format!("{:064x}", plane * 10 + member);
                    size += 1;
                    fs::write(directory.path().join(format!("{name}.straw")), vec![0_u8; size])
                        .unwrap();
                    if !unreceipted.contains(&name.as_str()) {
                        receipts += &format!(
                            "{}\n",
                            serde_json::json!({"logical_name": name, "sha256": sha, "durable": true, "ok": true})
                        );
                    }
                    serde_json::json!({"name": name, "plane": plane, "sha256": sha,
                        "group_id": format!("g{plane}"), "member_index": member, "members": members})
                })
                .collect();
            events += &format!(
                "{}\n",
                serde_json::json!({"event": "capture_complete", "data": {"target": plane, "response": {"files": files}}})
            );
        }
        fs::write(directory.path().join("events.jsonl"), events).unwrap();
        fs::write(directory.path().join("transfer-receipts.jsonl"), receipts).unwrap();
        directory
    }

    /// A four-shot capture is listed and stacked as its focal planes, in the
    /// engine's plane order (not filename order), with every member counted
    /// in its size; the render assembles the groups. A capture with no
    /// complete four-shot group stays an ordinary stack of every RAW.
    /// N3: guide alignment reaches the engine only for a capture that has
    /// guide frames, and only when asked; the guide folder is not a frame.
    #[test]
    fn guide_alignment_is_asked_only_where_the_capture_has_guide_frames() {
        let partial = Path::new("out/result.partial.tiff");
        let four = capture_folder("guided", &[(0, "b", 4), (1, "a", 4)], &[]);
        let guided = |command: &Command| {
            command
                .get_envs()
                .any(|(n, v)| n == "STREHL_GUIDE_ALIGN" && v == Some(std::ffi::OsStr::new("on")))
        };
        let mut request = request(four.path().to_path_buf(), PathBuf::from("out"));
        request.settings.guide_align = true;
        assert!(!guided(
            &render_command(&request, four.path(), partial).unwrap()
        ));
        let guide = four.path().join("guide");
        fs::create_dir_all(&guide).unwrap();
        fs::write(guide.join("guide.json"), b"{}").unwrap();
        fs::write(guide.join("before-1.ARW.straw"), b"raw").unwrap();
        assert!(guided(
            &render_command(&request, four.path(), partial).unwrap()
        ));
        request.settings.guide_align = false;
        assert!(!guided(
            &render_command(&request, four.path(), partial).unwrap()
        ));
        let scan = scan(four.path(), &AtomicBool::new(false)).unwrap();
        assert_eq!(scan.frames.len(), 2, "the guide frames are not planes");
        // N11: refused groups are rebuilt by default on a four-shot capture,
        // and the choice is named to the engine either way.
        let assembly = |command: &Command| {
            command
                .get_envs()
                .find(|(n, _)| *n == "STREHL_PIXEL_SHIFT_ASSEMBLY")
                .and_then(|(_, v)| v.map(|v| v.to_string_lossy().into_owned()))
        };
        assert!(RenderSettings::default().rebuild_refused_groups);
        assert_eq!(
            assembly(&render_command(&request, four.path(), partial).unwrap()).as_deref(),
            Some("refused")
        );
        request.settings.rebuild_refused_groups = false;
        assert_eq!(
            assembly(&render_command(&request, four.path(), partial).unwrap()).as_deref(),
            Some("gated")
        );
        request.settings.rebuild_refused_groups = true;
        let single = capture_folder("single", &[(0, "a", 1), (1, "b", 1)], &[]);
        assert_eq!(
            assembly(&render_command(&request, single.path(), partial).unwrap()),
            None
        );
        // Settings saved while it was off by default take the new default.
        let old: RenderSettings =
            serde_json::from_str(r#"{"rebuild_refused_groups": false}"#).unwrap();
        assert!(old.rebuild_refused_groups);
        let off: RenderSettings = serde_json::from_str(r#"{"rebuild_refused": false}"#).unwrap();
        assert!(!off.rebuild_refused_groups);
    }

    /// GU2: the specular-subject switches are on by default, named to the
    /// engine either way (an inherited override never decides), and the
    /// glints switch reaches only four-shot renders.
    #[test]
    fn the_specular_subject_switches_are_named_to_the_engine_either_way() {
        let partial = Path::new("out/result.partial.tiff");
        let four = capture_folder("specular", &[(0, "b", 4), (1, "a", 4)], &[]);
        let single = capture_folder("specular-single", &[(0, "a", 1), (1, "b", 1)], &[]);
        let env = |command: &Command, name: &str| {
            command
                .get_envs()
                .find(|(n, _)| *n == name)
                .and_then(|(_, v)| v.map(|v| v.to_string_lossy().into_owned()))
        };
        let names = [
            "STREHL_ALIGN_TILES",
            "STREHL_HIGHLIGHT_SHIFT",
            "STREHL_RESTORE_GLINTS",
            "STREHL_TONE_GROUND",
            "STREHL_GROUND_REGION",
        ];
        let defaults = RenderSettings::default();
        assert!(
            defaults.infocus_alignment
                && defaults.highlight_shift_fallback
                && defaults.carry_glints
                && defaults.ground_key
                && defaults.ground_robust
        );
        let mut request = request(four.path().to_path_buf(), PathBuf::from("out"));
        let on = render_command(&request, four.path(), partial).unwrap();
        assert_eq!(
            names.map(|n| env(&on, n)),
            [
                Some("infocus".into()),
                Some("fallback".into()),
                Some("carry".into()),
                Some("key".into()),
                Some("robust".into())
            ]
        );
        request.settings.infocus_alignment = false;
        request.settings.highlight_shift_fallback = false;
        request.settings.carry_glints = false;
        request.settings.ground_key = false;
        request.settings.ground_robust = false;
        let off = render_command(&request, four.path(), partial).unwrap();
        assert_eq!(
            names.map(|n| env(&off, n)),
            [
                Some("ladder".into()),
                Some("refuse".into()),
                Some("guard".into()),
                Some("off".into()),
                Some("off".into())
            ]
        );
        let plain = render_command(&request, single.path(), partial).unwrap();
        assert_eq!(env(&plain, "STREHL_RESTORE_GLINTS"), None, "four-shot only");
        assert_eq!(env(&plain, "STREHL_ALIGN_TILES").as_deref(), Some("ladder"));
        // Settings saved before these switches take their defaults.
        let old: RenderSettings = serde_json::from_str(r#"{"binned": true}"#).unwrap();
        assert!(old.infocus_alignment && old.highlight_shift_fallback);
        assert!(old.carry_glints && old.ground_key && old.ground_robust);
        // A highlight-group capture is recognised from its plan.
        assert!(!records_highlight_groups(four.path()));
        fs::write(
            four.path().join("manifest.json"),
            br#"{"plan":{"highlight":{"shutter":65561,"every":2}}}"#,
        )
        .unwrap();
        assert!(records_highlight_groups(four.path()));
    }

    /// X2: "Render again on the CPU" folds on the CPU; every other render
    /// lets the engine choose.
    #[test]
    fn a_cpu_render_turns_the_gpu_fold_off() {
        let partial = Path::new("out/result.partial.tiff");
        let single = capture_folder("cpu-fold", &[(0, "a", 1), (1, "b", 1)], &[]);
        let fold = |command: &Command| {
            command
                .get_envs()
                .find(|(n, _)| *n == "STREHL_GPU_FOLD")
                .and_then(|(_, v)| v.map(|v| v.to_string_lossy().into_owned()))
        };
        let mut request = request(single.path().to_path_buf(), PathBuf::from("out"));
        let auto = render_command(&request, single.path(), partial).unwrap();
        assert_eq!(fold(&auto).as_deref(), Some("auto"));
        request.cpu_fold = true;
        let cpu = render_command(&request, single.path(), partial).unwrap();
        assert_eq!(fold(&cpu).as_deref(), Some("off"));
    }

    #[test]
    fn four_shot_captures_scan_and_stack_as_focal_planes() {
        let partial = Path::new("out/result.partial.tiff");
        let four = capture_folder("four-shot", &[(0, "b", 4), (1, "a", 4), (2, "c", 1)], &[]);
        let scan = scan(four.path(), &AtomicBool::new(false)).unwrap();
        let names: Vec<_> = scan
            .frames
            .iter()
            .map(|frame| {
                frame
                    .path
                    .file_name()
                    .unwrap()
                    .to_string_lossy()
                    .into_owned()
            })
            .collect();
        assert_eq!(names, ["b-1.ARW.straw", "a-1.ARW.straw", "c-1.ARW.straw"]);
        assert_eq!(
            scan.frames
                .iter()
                .map(|frame| frame.bytes)
                .collect::<Vec<_>>(),
            [2, 6, 10]
        );
        assert_eq!(scan.total_bytes, (2..=10).sum::<u64>());
        let request = request(four.path().to_path_buf(), PathBuf::from("out"));
        let command = render_command(&request, four.path(), partial).unwrap();
        assert!(pixel_shift_requested(&command));

        // Member 3 of the only four-shot group never arrived durably: no
        // complete group, so every RAW is an ordinary frame, unassembled.
        let broken = capture_folder(
            "incomplete-four-shot",
            &[(0, "b", 4), (1, "c", 1)],
            &["b-3.ARW"],
        );
        let scan = super::scan(broken.path(), &AtomicBool::new(false)).unwrap();
        assert_eq!(scan.frames.len(), 5);
        let request = super::tests::request(broken.path().to_path_buf(), PathBuf::from("out"));
        assert!(!pixel_shift_requested(
            &render_command(&request, broken.path(), partial).unwrap()
        ));

        // A deleted member 1 leaves its group incomplete: the plane is its
        // first durable member, exactly as the engine stacks it.
        let missing = capture_folder("missing-member", &[(0, "b", 4), (1, "a", 4)], &[]);
        fs::remove_file(missing.path().join("a-1.ARW.straw")).unwrap();
        let scan = super::scan(missing.path(), &AtomicBool::new(false)).unwrap();
        assert_eq!(
            scan.frames
                .iter()
                .map(|frame| frame
                    .path
                    .file_name()
                    .unwrap()
                    .to_string_lossy()
                    .into_owned())
                .collect::<Vec<_>>(),
            ["b-1.ARW.straw", "a-2.ARW.straw"]
        );
        assert_eq!(
            strehl_cli::pixel_shift_cmd::four_shot_planes(missing.path())
                .unwrap()
                .unwrap()
                .iter()
                .map(|plane| plane.file_name().unwrap().to_owned())
                .collect::<Vec<_>>(),
            scan.frames
                .iter()
                .map(|frame| frame.path.file_name().unwrap().to_owned())
                .collect::<Vec<_>>()
        );
    }

    /// The desktop's whole render path on a real capture, as the app starts it
    /// (all workers, a retained master, default settings). Opt-in: set
    /// `STREHL_UI_E2E_STACK` (capture folder), `STREHL_UI_E2E_ENGINE` (engine
    /// executable) and `STREHL_UI_E2E_OUT` (output parent).
    #[test]
    #[ignore = "renders a real capture; needs STREHL_UI_E2E_STACK, _ENGINE and _OUT"]
    fn desktop_render_of_a_real_capture() {
        let var = |name: &str| PathBuf::from(std::env::var_os(name).expect(name));
        let mut request = request(var("STREHL_UI_E2E_STACK"), var("STREHL_UI_E2E_OUT"));
        request.executable = var("STREHL_UI_E2E_ENGINE");
        request.worker_threads = Some(MachineResources::detect().maximum_workers());
        request.retain_master = true;
        // Drained as the app drains it: a full queue blocks the render worker.
        let (sender, receiver) = mpsc::sync_channel(EVENT_CAPACITY);
        let drain = thread::spawn(move || receiver.iter().count());
        let started = std::time::Instant::now();
        let outcome = run_render(&request, None, &Arc::new(AtomicBool::new(false)), &sender);
        drop(sender);
        drain.join().unwrap();
        let seconds = started.elapsed().as_secs_f64();
        let RenderOutcome::Completed { output, log, .. } = outcome else {
            panic!("render did not complete: {outcome:?}");
        };
        println!(
            "desktop render: {seconds:.1} s, {}, log {}",
            output.display(),
            log.display()
        );
    }

    #[test]
    fn a_new_stacks_photograph_keeps_the_plate_and_the_key_areas() {
        let directory = TestDirectory::new("run-recipe");
        let plate = strehl_edit::Plate {
            min: [-0.1, 0.0],
            max: [1.1, 1.0],
            angle_deg: 0.0,
            turns: 1,
        };
        let recipe = strehl_edit::DevelopmentRecipe {
            plate: Some(plate),
            regions: vec![strehl_edit::RegionAdjustment {
                id: "skin".into(),
                name: "Skin".into(),
                note: String::new(),
                shape: strehl_edit::RegionShape::Rectangle {
                    min: [0.2, 0.2],
                    max: [0.7, 0.8],
                },
                feather: 0.4,
                enabled: true,
                adjustments: Default::default(),
                source_range: None,
            }],
            key_areas: vec![strehl_edit::KeyArea::new(
                "skin",
                strehl_edit::KeyChoice::Keep,
            )],
            ..Default::default()
        };
        super::save_run_recipe(directory.path(), &recipe).unwrap();
        let edits = directory.path().join("result.strehl-edits.json");
        assert!(edits.is_file());
        assert_eq!(
            crate::edit_workspace::plate::load_plate(&edits).unwrap(),
            Some(plate)
        );
        let mut read = recipe.clone();
        read.key_areas.clear();
        crate::edit_workspace::key_areas::load_key_areas(&edits, &mut read).unwrap();
        assert_eq!(read, recipe);
        // The engine's copy is without it: a render never turns.
        let sent = directory.path().join("region-recipe.json");
        assert!(!strehl_edit::plate_path(&sent).exists());
        assert!(!fs::read_to_string(&sent).unwrap().contains("turns"));
    }

    #[test]
    fn destination_failure_identifies_attempted_folder_and_recovery() {
        let directory = TestDirectory::new("destination-failure");
        let parent = directory.path().join("file-instead-of-folder");
        fs::write(&parent, b"preserve").unwrap();
        let error = create_job_directory(&parent).unwrap_err();
        let message = format!("{error:#}");
        assert!(message.contains(&parent.join("strehl-").display().to_string()));
        assert!(message.contains("Adjust > Destination"));
        assert!(error.downcast_ref::<std::io::Error>().is_some());
        assert_eq!(fs::read(&parent).unwrap(), b"preserve");
        assert!(prepare_output_parent(directory.path(), Path::new("")).is_err());
    }

    #[test]
    fn output_guard_rejects_input_descendants_and_fresh_jobs_never_reuse() {
        let directory = TestDirectory::new("safety");
        let source = directory.path().join("source");
        fs::create_dir(&source).unwrap();
        let source = canonical_directory(&source).unwrap();
        assert!(validate_output_parent(&source, &source).is_err());
        assert!(validate_output_parent(&source, &source.join("exports")).is_err());
        let outside = canonical_directory(directory.path()).unwrap();
        assert!(validate_output_parent(&source, &outside).is_ok());
        let first = create_job_directory(&outside).unwrap();
        fs::write(first.join("keep.txt"), b"preserve").unwrap();
        let second = create_job_directory(&outside).unwrap();
        assert_ne!(first, second);
        assert_eq!(fs::read(first.join("keep.txt")).unwrap(), b"preserve");
        let nested = outside.join("exports").join("desktop");
        assert_eq!(
            prepare_output_parent(&source, &nested).unwrap(),
            canonical_directory(&nested).unwrap()
        );
        let forbidden = source.join("must-not-be-created").join("desktop");
        assert!(prepare_output_parent(&source, &forbidden).is_err());
        assert!(!source.join("must-not-be-created").exists());
        #[cfg(windows)]
        {
            assert!(
                validate_output_parent(&source, Path::new(r"c:\DEV\macro\new-output")).is_err()
            );
            assert!(
                validate_output_parent(&source, Path::new(r"D:\PERSONAL\macro\new-output"))
                    .is_err()
            );
            assert!(path_is_within(
                Path::new(r"\\?\C:\INPUT\exports"),
                Path::new(r"c:\input")
            ));
            assert!(!path_is_within(
                Path::new(r"C:\input-sibling"),
                Path::new(r"C:\input")
            ));
        }
    }

    #[test]
    fn command_routes_spaces_as_arguments_and_only_explicit_processing_options() {
        let mut request = request(PathBuf::from("input with spaces"), PathBuf::from("output"));
        let partial = Path::new("new output/result.partial.tiff");
        let defaults = render_command(&request, &request.source, partial).unwrap();
        let arguments: Vec<_> = defaults
            .get_args()
            .map(|value| value.to_string_lossy().into_owned())
            .collect();
        assert_eq!(
            arguments,
            [
                "stack",
                "input with spaces",
                "--merge",
                "pyramid",
                "--srgb",
                "--out",
                "new output/result.partial.tiff",
            ]
        );
        request.exposure_ev = Some(-1.5);
        request.pyramid_gate = Some(2.5);
        request.worker_threads = Some(3);
        request.settings = RenderSettings {
            pyramid_bands: Some(8),
            pyramid_exponent: Some(2.25),
            pyramid_sharpen: Some(1.6),
            resampler: Resampler::Lanczos3,
            binned: true,
            correct_lateral_ca: false,
            crop_to_coverage: true,
            confidence_map: true,
            detail: Detail::Crisp,
            ..RenderSettings::default()
        };
        let explicit = render_command(&request, &request.source, partial).unwrap();
        let arguments: Vec<_> = explicit
            .get_args()
            .map(|value| value.to_string_lossy().into_owned())
            .collect();
        assert!(arguments.contains(&"--exposure=-1.5".into()));
        assert!(arguments.contains(&"--pyramid-gate=2.5".into()));
        for argument in [
            "--pyramid-bands=8",
            "--pyramid-exponent=2.25",
            "--pyramid-sharpen=1.6",
            "--resampler=lanczos3",
            "--binned",
            "--fix-ca=off",
            "--refine-ca=off",
            "--cover=crop",
            "--confidence-map",
            "--detail=crisp",
        ] {
            assert!(
                arguments.iter().any(|value| value == argument),
                "missing {argument}"
            );
        }
        assert!(
            explicit
                .get_envs()
                .any(|(name, value)| name == "RAYON_NUM_THREADS" && value == Some(OsStr::new("3")))
        );
        assert!(
            explicit
                .get_envs()
                .any(|(name, value)| name == "STREHL_PYRAMID_WORKERS"
                    && value == Some(OsStr::new("3"))),
            "the pyramid pool does not consume RAYON_NUM_THREADS"
        );
        assert!(explicit.get_envs().any(|(name, value)| name == "STREHL_UI_PROGRESS" && value == Some(OsStr::new("1"))));
        assert!(
            !arguments
                .iter()
                .any(|value| value == "--auto-exposure" || value == "--gate")
        );
        let mut isolated = Command::new("strehl");
        remove_experimental_overrides(
            &mut isolated,
            [
                ("STREHL_MERGE".into(), "estimator".into()),
                ("STREHL_EXPERIMENT".into(), "enabled".into()),
                ("PATH".into(), "system path".into()),
            ],
        );
        assert_eq!(
            isolated
                .get_envs()
                .filter(
                    |(name, value)| name.to_string_lossy().starts_with("STREHL_")
                        && value.is_none()
                )
                .count(),
            2
        );
        assert!(!isolated.get_envs().any(|(name, _)| name == "PATH"));
    }

    #[test]
    fn publication_rejects_empty_and_truncated_output_and_never_clobbers_destination() {
        let directory = TestDirectory::new("publication");
        let partial = directory.path().join("result.partial.tiff");
        let output = directory.path().join("result.tiff");
        let cancelled = AtomicBool::new(false);
        fs::write(&partial, []).unwrap();
        assert!(publish_output(&partial, &output, &cancelled).is_err());
        assert!(!output.exists());
        fs::write(&partial, b"II*\0\x08\0\0\0").unwrap();
        assert!(publish_output(&partial, &output, &cancelled).is_err());
        image::RgbImage::new(2, 2).save(&partial).unwrap();
        fs::write(&output, b"existing user file").unwrap();
        assert!(publish_output(&partial, &output, &cancelled).is_err());
        assert_eq!(fs::read(&output).unwrap(), b"existing user file");
        fs::remove_file(&output).unwrap();
        cancelled.store(true, Ordering::Relaxed);
        assert!(publish_output(&partial, &output, &cancelled).is_err());
        assert!(!output.exists());
        cancelled.store(false, Ordering::Relaxed);
        publish_output(&partial, &output, &cancelled).unwrap();
        assert!(!partial.exists());
        crate::preview::validate_tiff(&output).unwrap();
    }

    #[test]
    fn new_settings_reopen_legacy_runs_and_round_trip_explicit_choices() {
        // A v18 run has none of the new fields. Deserialization must retain
        // its image settings while supplying the unchanged engine defaults.
        let legacy = r#"{"pyramid_bands":8,"pyramid_exponent":2.25,"pyramid_sharpen":1.6,"resampler":"Lanczos3","binned":true,"correct_lateral_ca":false,"crop_to_coverage":true}"#;
        let mut settings: RenderSettings = serde_json::from_str(legacy).unwrap();
        assert_eq!(settings.frame_limit, None);
        assert!(!settings.auto_exposure && !settings.confidence_map);
        assert_eq!(settings.pyramid_bands, Some(8));
        assert_eq!(settings.resampler, Resampler::Lanczos3);
        // A recipe saved before the Detail control renders at the default.
        assert_eq!(settings.detail, Detail::Safe);
        settings.frame_limit = Some(17);
        settings.auto_exposure = true;
        settings.confidence_map = true;
        settings.detail = Detail::Natural;
        let round_trip: RenderSettings =
            serde_json::from_str(&serde_json::to_string(&settings).unwrap()).unwrap();
        assert_eq!(round_trip, settings);
    }

    /// Lane c8b (acceptance lane's finding): the engine writes the per-group
    /// record beside the partial output; the render's finishing path gives
    /// it its final name, where the stillness trace looks
    /// (`record_path(run.output)`). A failed or cancelled render leaves no
    /// partial record behind. Failed first: the record stayed at
    /// `result.partial.four-shot-groups.json`.
    #[test]
    fn the_group_record_is_published_with_the_render_and_the_trace_reads_it() {
        use strehl_cli::stillness_trace::{record_path, trace};
        let directory = TestDirectory::new("group-record");
        let partial = directory.path().join("result.partial.tiff");
        let output = directory.path().join("result.tiff");
        let cancelled = AtomicBool::new(false);
        image::RgbImage::new(2, 2).save(&partial).unwrap();
        let groups: Vec<serde_json::Value> = (1..=8u64)
            .map(|p| {
                serde_json::json!({"frame": p - 1, "plane": p, "captured_unix_ms": 1000 * p,
                    "members": (2..=4u64).map(|m| serde_json::json!({"member": m,
                        "offset": [0, 0], "residual": [0.01 * m as f64, 0.0],
                        "position": [0.01 * m as f64, 0.0], "structure": 1.0, "gain": 1.0}))
                        .collect::<Vec<_>>(),
                    "verdict": "assembled"})
            })
            .collect();
        fs::write(
            record_path(&partial),
            serde_json::to_vec(&serde_json::json!({"version": 1, "groups": groups})).unwrap(),
        )
        .unwrap();
        publish_render_outputs(&partial, &output, false, &cancelled).unwrap();
        assert!(output.exists());
        assert!(!record_path(&partial).exists(), "no partial record left");
        let record: serde_json::Value =
            serde_json::from_slice(&fs::read(record_path(&output)).unwrap()).unwrap();
        let t = trace(&record, None).unwrap();
        assert_eq!(t.groups.len(), 8);
        // A render that did not finish keeps no partial record.
        let failed = TestDirectory::new("group-record-failed");
        let stale = record_path(&failed.path().join("result.partial.tiff"));
        fs::write(&stale, b"{\"version\":1,\"groups\":[]}").unwrap();
        discard_partial_record(failed.path());
        assert!(!stale.exists());
        // A record that is not one is refused, not published.
        let bad = TestDirectory::new("group-record-bad");
        let partial = bad.path().join("result.partial.tiff");
        image::RgbImage::new(2, 2).save(&partial).unwrap();
        fs::write(record_path(&partial), b"{}").unwrap();
        assert!(
            publish_render_outputs(&partial, &bad.path().join("result.tiff"), false, &cancelled)
                .is_err()
        );
    }

    #[test]
    fn requested_evidence_must_validate_before_a_finished_photograph_is_published() {
        let directory = TestDirectory::new("confidence-publication");
        let partial = directory.path().join("result.partial.tiff");
        let output = directory.path().join("result.tiff");
        let evidence_partial = directory.path().join("confidence.partial.tiff");
        let evidence = directory.path().join("confidence.tiff");
        let cancelled = AtomicBool::new(false);
        image::RgbImage::new(2, 2).save(&partial).unwrap();
        assert!(publish_render_outputs(&partial, &output, true, &cancelled).is_err());
        assert!(partial.exists() && !output.exists() && !evidence.exists());
        fs::write(&evidence_partial, b"not a TIFF").unwrap();
        assert!(publish_render_outputs(&partial, &output, true, &cancelled).is_err());
        assert!(!output.exists() && !evidence.exists());
        image::ImageBuffer::<image::Luma<u16>, Vec<u16>>::from_raw(
            2,
            2,
            vec![0, 400, 1000, u16::MAX],
        )
        .unwrap()
        .save(&evidence_partial)
        .unwrap();
        publish_render_outputs(&partial, &output, true, &cancelled).unwrap();
        assert!(output.exists() && evidence.exists());
        assert!(!partial.exists() && !evidence_partial.exists());
        assert_eq!(
            image::open(evidence).unwrap().into_luma16().into_raw(),
            vec![0, 400, 1000, u16::MAX]
        );
    }

    #[test]
    fn production_options_route_to_valid_pyramid_arguments_and_owned_artifacts() {
        let mut request = request(PathBuf::from("input with spaces"), PathBuf::from("output"));
        request.settings.auto_exposure = true;
        request.settings.frame_limit = Some(7);
        request.settings.confidence_map = true;
        validate_settings(&request).unwrap();
        let partial = Path::new("new output/result.partial.tiff");
        let command = render_command(&request, &request.source, partial).unwrap();
        let args: Vec<_> = command
            .get_args()
            .map(|s| s.to_string_lossy().into_owned())
            .collect();
        assert!(args.contains(&"--auto-exposure".into()));
        assert!(args.contains(&"--limit=7".into()));
        let index = args.iter().position(|s| s == "--confidence-map").unwrap();
        assert_eq!(
            Path::new(&args[index + 1]),
            Path::new("new output/confidence.partial.tiff")
        );
        assert!(
            !args
                .iter()
                .any(|s| s.starts_with("--exposure") || s.starts_with("--photometric"))
        );
        request.exposure_ev = Some(0.0);
        assert!(
            validate_settings(&request)
                .unwrap_err()
                .to_string()
                .contains("either automatic")
        );
        request.exposure_ev = None;
        request.settings.frame_limit = Some(0);
        assert!(
            validate_settings(&request)
                .unwrap_err()
                .to_string()
                .contains("at least one")
        );
    }

    #[cfg(windows)]
    #[test]
    fn native_publication_rejects_interior_nul_before_calling_windows() {
        use std::ffi::OsString;
        use std::os::windows::ffi::OsStringExt;

        let invalid = PathBuf::from(OsString::from_wide(&[b'a' as u16, 0, b'b' as u16]));
        assert!(windows_path(&invalid).is_err());
        let valid = windows_path(Path::new("render with spaces.tiff")).unwrap();
        assert_eq!(valid.last(), Some(&0));
        assert!(!valid[..valid.len() - 1].contains(&0));
    }

    #[test]
    fn invalid_settings_reject_nonfinite_and_empty_worker_values() {
        let mut request = request(PathBuf::from("input"), PathBuf::from("output"));
        request.exposure_ev = Some(f32::NAN);
        assert!(validate_settings(&request).is_err());
        request.exposure_ev = None;
        request.pyramid_gate = Some(-1.0);
        assert!(validate_settings(&request).is_err());
        request.pyramid_gate = None;
        request.worker_threads = Some(0);
        assert!(validate_settings(&request).is_err());
        request.worker_threads = Some(4);
        assert!(validate_settings(&request).is_ok());
        request.settings.pyramid_bands = Some(0);
        assert!(validate_settings(&request).is_err());
        request.settings.pyramid_bands = Some(7);
        request.settings.pyramid_exponent = Some(f32::INFINITY);
        assert!(validate_settings(&request).is_err());
        request.settings.pyramid_exponent = Some(2.0);
        request.settings.pyramid_sharpen = Some(0.9);
        assert!(validate_settings(&request).is_err());
        request.settings.pyramid_sharpen = Some(1.0);
        assert!(validate_settings(&request).is_ok());
    }

    fn child_command(mode: &str) -> Command {
        let mut command = Command::new(std::env::current_exe().unwrap());
        command.args([
            "--ignored",
            "--exact",
            "jobs::tests::engine_fixture",
            "--nocapture",
        ]);
        command.env("STREHL_UI_TEST_CHILD", mode);
        command
    }

    #[test]
    #[ignore = "invoked only as a separately owned child by lifecycle tests"]
    fn engine_fixture() {
        match std::env::var("STREHL_UI_TEST_CHILD").as_deref() {
            Ok("success") => {
                println!("fake child succeeded");
            }
            Ok("failure") => std::process::exit(7),
            Ok("wait") => loop {
                let ready = std::env::var_os("STREHL_UI_TEST_READY").expect("readiness path");
                fs::write(ready, std::process::id().to_string()).unwrap();
                thread::sleep(Duration::from_millis(25));
            },
            _ => panic!("fixture requires an explicit child mode"),
        }
    }

    #[test]
    fn owned_child_lifecycle_observes_success_failure_and_cancellation_without_shell() {
        let directory = TestDirectory::new("lifecycle");
        let log = directory.path().join("render.log");
        fs::write(&log, []).unwrap();
        let (sender, _receiver) = mpsc::sync_channel(EVENT_CAPACITY);
        let cancelled = AtomicBool::new(false);
        for (mode, expected_success) in [("success", true), ("failure", false)] {
            let mut command = child_command(mode);
            command.stdout(Stdio::null()).stderr(Stdio::null());
            match run_process(&mut command, &cancelled, &sender, &log).unwrap() {
                ProcessResult::Exited(status) => assert_eq!(status.success(), expected_success),
                ProcessResult::Cancelled => panic!("child was never cancelled"),
            }
        }
        let cancelled = Arc::new(AtomicBool::new(false));
        let worker_cancelled = Arc::clone(&cancelled);
        let worker_log = log.clone();
        let ready = directory.path().join("child-ready.txt");
        let worker_ready = ready.clone();
        let worker = thread::spawn(move || {
            let mut command = child_command("wait");
            command.env("STREHL_UI_TEST_READY", worker_ready);
            command.stdout(Stdio::null()).stderr(Stdio::null());
            run_process(&mut command, &worker_cancelled, &sender, &worker_log).unwrap()
        });
        let deadline = std::time::Instant::now() + Duration::from_secs(60);
        while !ready.exists() && std::time::Instant::now() < deadline {
            thread::sleep(Duration::from_millis(10));
        }
        cancelled.store(true, Ordering::Relaxed);
        assert!(matches!(worker.join().unwrap(), ProcessResult::Cancelled));
        assert!(
            ready.exists(),
            "The fake child must actually start before cancellation"
        );
    }

    #[test]
    fn evidence_follows_the_log_and_waits_behind_a_full_queue() {
        use crate::evidence_file::tests::{header_bytes, record_bytes, support_payload};
        let directory = TestDirectory::new("evidence-follow");
        let log_path = directory.path().join("render.log");
        let evidence_path = directory.path().join(crate::evidence_file::FILE_NAME);
        fs::write(&log_path, "planes: 4 x 2 per CFA plane\n").unwrap();
        let mut bytes = header_bytes(&[([2, 1], [4, 2])], 3);
        bytes.extend(record_bytes(0, 0, 0, 1, &support_payload(&[true, false])));
        fs::write(&evidence_path, &bytes).unwrap();
        let (sender, receiver) = mpsc::sync_channel(1);
        let mut log = File::open(&log_path).unwrap();
        let mut reader = LiveLogReader {
            evidence: Some(crate::evidence_file::EvidenceTail::new(
                evidence_path.clone(),
            )),
            ..LiveLogReader::default()
        };
        // A queue of one: the log's text takes it, so the file's maps wait.
        assert!(!tail_log(&mut log, &sender, &mut reader, false).unwrap());
        assert!(
            matches!(receiver.try_recv(), Ok(RenderEvent::Log(text)) if text.contains("planes"))
        );
        assert!(
            reader.pending_evidence.is_some(),
            "one batch is held, not dropped"
        );
        assert!(tail_log(&mut log, &sender, &mut reader, false).unwrap());
        let Ok(RenderEvent::Evidence(batch)) = receiver.try_recv() else {
            panic!("the held batch follows the log");
        };
        assert_eq!(batch.records.len(), 1);
        assert_eq!(batch.header.as_ref().unwrap().frames_total, 3);
        // Growth is followed by length; nothing is read twice.
        let mut file = OpenOptions::new()
            .append(true)
            .open(&evidence_path)
            .unwrap();
        file.write_all(&record_bytes(1, 0, 0, 2, &support_payload(&[false, true])))
            .unwrap();
        assert!(tail_log(&mut log, &sender, &mut reader, true).unwrap());
        let Ok(RenderEvent::Evidence(batch)) = receiver.try_recv() else {
            panic!("an appended record is forwarded");
        };
        assert_eq!(
            batch
                .records
                .iter()
                .map(|record| record.surface.sequence)
                .collect::<Vec<_>>(),
            [2]
        );
        assert!(receiver.try_recv().is_err());
    }

    #[test]
    fn live_log_backpressure_retains_one_chunk_without_seeking() {
        use std::io::Seek;
        let directory = TestDirectory::new("log-backpressure");
        let path = directory.path().join("render.log");
        fs::write(&path, vec![b'x'; 1024 * 1024]).unwrap();
        let (sender, receiver) = mpsc::sync_channel(1);
        let mut file = File::open(path).unwrap();
        let mut reader = LiveLogReader::default();
        assert!(!tail_log(&mut file, &sender, &mut reader, false).unwrap());
        assert_eq!(file.stream_position().unwrap(), (2 * LOG_CHUNK) as u64);
        assert_eq!(reader.pending.as_ref().unwrap().len(), LOG_CHUNK);
        for _ in 0..12 {
            assert!(!tail_log(&mut file, &sender, &mut reader, true).unwrap());
            assert_eq!(file.stream_position().unwrap(), (2 * LOG_CHUNK) as u64);
            assert_eq!(reader.pending.as_ref().unwrap().len(), LOG_CHUNK);
        }
        assert_eq!(receiver.try_iter().count(), 1);
    }

    #[test]
    fn every_maximum_preview_survives_slow_consumption_and_the_final_burst() {
        use crate::pipeline::{DiagnosticKind, PipelineProgress};
        use std::io::Seek;
        let directory = TestDirectory::new("maximum-live-previews");
        let path = directory.path().join("render.log");
        let mut source = String::new();
        // Rechoose a non-power-of-two population beyond the retired 32-frame
        // sampler. Every image is maximum size, not only the final image.
        for frame in 0..41 {
            let payload = format!("{:02x}{:02x}", frame, 255 - frame).repeat(512 * 384 / 2);
            let sequence = frame * 2 + 1;
            source.push_str(&format!(
                "STREHL_UI_PROGRESS event=diagnostic seq={sequence} frame={frame} level=0 kind=gate-support scope=frame scale=linear width=1 height=1 min=0 max=1 folded=1 total=41 sampling=nearest data=ff\n"
            ));
            source.push_str(&format!(
                "STREHL_UI_PROGRESS event=diagnostic seq={} frame={frame} level=3 kind=preview scope=stack scale=linear width=512 height=384 min=-4 max=200 folded={} total=41 sampling=nearest data={payload}\n",
                sequence + 1, frame + 1
            ));
        }
        assert!(source.len() > 15 * 1024 * 1024);
        fs::write(&path, &source).unwrap();
        let mut file = File::open(&path).unwrap();
        let (sender, receiver) = mpsc::sync_channel(2);
        let mut reader = LiveLogReader::default();
        let mut received = String::new();
        let mut progress = PipelineProgress::default();
        let mut blocked_ticks = 0;
        loop {
            let caught_up = tail_log(&mut file, &sender, &mut reader, true).unwrap();
            if reader.pending.is_some() {
                blocked_ticks += 1;
                let position = file.stream_position().unwrap();
                // A second worker tick without a UI tick cannot consume or
                // overwrite any bytes. Exactly two queued chunks + one held.
                assert!(!tail_log(&mut file, &sender, &mut reader, true).unwrap());
                assert_eq!(file.stream_position().unwrap(), position);
                assert!(reader.pending.as_ref().unwrap().len() <= LOG_CHUNK);
            }
            assert!(
                file.stream_position().unwrap() - received.len() as u64 <= (3 * LOG_CHUNK) as u64
            );
            if let Ok(event) = receiver.try_recv() {
                let RenderEvent::Log(text) = event else {
                    panic!("only logs were produced")
                };
                assert!(text.len() <= LOG_CHUNK);
                progress.ingest(&text);
                received.push_str(&text);
            }
            if caught_up {
                break;
            }
        }
        for event in receiver.try_iter() {
            let RenderEvent::Log(text) = event else {
                panic!("only logs were produced")
            };
            progress.ingest(&text);
            received.push_str(&text);
        }
        assert!(
            blocked_ticks > 1_000,
            "slow consumption must actually fill the queue repeatedly"
        );
        assert_eq!(received, source, "no earlier or final bytes may be skipped");
        assert!(reader.pending.is_none());
        assert!(!reader.disconnected);
        assert_eq!(progress.diagnostic_surfaces.len(), 82);
        let previews: Vec<_> = progress
            .diagnostic_surfaces
            .iter()
            .filter(|surface| surface.kind == DiagnosticKind::Preview)
            .collect();
        assert_eq!(previews.len(), 41);
        for (frame, preview) in previews.into_iter().enumerate() {
            assert_eq!((preview.frame, preview.folded), (frame, frame + 1));
            assert_eq!(
                (preview.width, preview.height, preview.level),
                (512, 384, 3)
            );
            assert_eq!(preview.pixels.len(), 512 * 384);
            assert!(
                preview
                    .pixels
                    .iter()
                    .enumerate()
                    .all(|(index, value)| *value
                        == if index % 2 == 0 {
                            frame as u8
                        } else {
                            255 - frame as u8
                        })
            );
        }
    }

    #[test]
    fn log_reads_keep_split_utf8_and_pending_chunks_in_order() {
        let directory = TestDirectory::new("log-decoder");
        let path = directory.path().join("render.log");
        fs::write(&path, b"camera: caf\xc3").unwrap();
        let mut file = File::open(&path).unwrap();
        let (sender, receiver) = mpsc::sync_channel(1);
        let mut reader = LiveLogReader::default();
        assert!(tail_log(&mut file, &sender, &mut reader, false).unwrap());
        let mut writer = OpenOptions::new().append(true).open(&path).unwrap();
        writer.write_all(b"\xa9\r\n").unwrap();
        assert!(!tail_log(&mut file, &sender, &mut reader, false).unwrap());
        assert_eq!(reader.pending.as_deref(), Some("\u{e9}\r\n"));
        writer
            .write_all(b"frames: 42 from the intact line\n")
            .unwrap();
        let mut text = String::new();
        loop {
            let RenderEvent::Log(chunk) = receiver.recv().unwrap() else {
                panic!("expected log")
            };
            text.push_str(&chunk);
            if tail_log(&mut file, &sender, &mut reader, true).unwrap() {
                break;
            }
        }
        for event in receiver.try_iter() {
            let RenderEvent::Log(chunk) = event else {
                panic!("expected log")
            };
            text.push_str(&chunk);
        }
        assert_eq!(
            text,
            "camera: caf\u{e9}\r\nframes: 42 from the intact line\n"
        );
        let mut progress = crate::pipeline::PipelineProgress::default();
        progress.ingest(&text);
        assert_eq!(progress.frames_total, Some(42));
    }

    #[test]
    fn cancelled_or_disconnected_log_drain_does_not_wait_on_a_full_queue() {
        use std::io::Seek;
        let directory = TestDirectory::new("log-cancel-drain");
        let path = directory.path().join("render.log");
        fs::write(&path, vec![b'x'; 1024 * 1024]).unwrap();
        let mut file = File::open(path).unwrap();
        let (sender, receiver) = mpsc::sync_channel(1);
        let mut reader = LiveLogReader::default();
        assert!(!tail_log(&mut file, &sender, &mut reader, true).unwrap());
        assert!(
            reader.pending.is_some(),
            "fixture must actually be backpressured"
        );
        let position = file.stream_position().unwrap();
        assert!(!drain_log(&mut file, &sender, &mut reader, &AtomicBool::new(true)).unwrap());
        assert_eq!(file.stream_position().unwrap(), position);
        drop(receiver);
        assert!(drain_log(&mut file, &sender, &mut reader, &AtomicBool::new(false)).unwrap());
        assert!(reader.disconnected);
        assert_eq!(file.stream_position().unwrap(), position);
    }

    #[test]
    fn successful_process_drains_its_entire_final_log_before_completion() {
        let directory = TestDirectory::new("log-terminal-order");
        let path = directory.path().join("render.log");
        let source = "final diagnostic burst\n".repeat(50_000);
        fs::write(&path, &source).unwrap();
        let (sender, receiver) = mpsc::sync_channel(1);
        let worker = thread::spawn(move || {
            let mut command = child_command("success");
            command.stdout(Stdio::null()).stderr(Stdio::null());
            let result =
                run_process(&mut command, &AtomicBool::new(false), &sender, &path).unwrap();
            assert!(matches!(result, ProcessResult::Exited(status) if status.success()));
            deliver_terminal(
                &sender,
                RenderOutcome::Completed {
                    directory: PathBuf::from("job"),
                    output: PathBuf::from("result.tiff"),
                    log: path,
                },
                &AtomicBool::new(false),
            );
        });
        let mut received = String::new();
        loop {
            match receiver.recv_timeout(Duration::from_secs(60)).unwrap() {
                RenderEvent::Log(text) => {
                    received.push_str(&text);
                    thread::sleep(Duration::from_millis(1));
                }
                RenderEvent::Finished(RenderOutcome::Completed { .. }) => break,
                _ => panic!("unexpected worker event"),
            }
        }
        worker.join().unwrap();
        assert_eq!(
            received, source,
            "completion cannot overtake the final diagnostic burst"
        );
    }

    #[test]
    fn full_live_log_queue_cannot_discard_cancellation_terminal_and_close_cannot_deadlock() {
        // The rejecting fixture must really fill the event queue before the
        // cancelled outcome is sent. Only closing, not cancelling, may skip it.
        let (sender, receiver) = mpsc::sync_channel(1);
        sender
            .send(RenderEvent::Log("queue is full".into()))
            .unwrap();
        let worker = thread::spawn(move || {
            deliver_terminal(
                &sender,
                RenderOutcome::Cancelled {
                    directory: PathBuf::from("job"),
                },
                &AtomicBool::new(false),
            );
        });
        assert!(matches!(receiver.recv().unwrap(), RenderEvent::Log(_)));
        assert!(matches!(
            receiver.recv_timeout(Duration::from_secs(60)).unwrap(),
            RenderEvent::Finished(RenderOutcome::Cancelled { .. })
        ));
        worker.join().unwrap();
        let (sender, _receiver) = mpsc::sync_channel(1);
        sender
            .send(RenderEvent::Log("queue is full".into()))
            .unwrap();
        deliver_terminal(
            &sender,
            RenderOutcome::Cancelled {
                directory: PathBuf::from("job"),
            },
            &AtomicBool::new(true),
        );
    }
}

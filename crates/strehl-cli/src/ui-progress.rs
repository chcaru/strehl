//! Opt-in, line-oriented observations for the desktop's live pipeline view.
//!
//! This observer receives identities and results at existing operation boundaries.
//! It owns no image data and supplies no value back to the processing pipeline.
//! Output equality must be checked with cold-cache enabled/disabled/placebo
//! render hashes using `scripts/verify-ui-progress.py`.

use std::sync::{Mutex, OnceLock};

#[path = "ui-diagnostics.rs"]
mod diagnostics;
#[path = "ui-evidence.rs"]
mod evidence;
pub(crate) use diagnostics::{FrameTap, lattice};
pub(crate) use evidence::Kind as EvidenceKind;
#[cfg(test)]
pub(crate) use evidence::MAX_SUMMARY_BYTES as MAX_FOCUS_SUMMARY_BYTES;

/// The focus field's records (`merge_cmd/focus-evidence.rs`) in the
/// evidence file beside `out`, whose grids the render's `sizes` give.
pub(crate) fn write_focus_records(
    out: &std::path::Path,
    sizes: &[strehl_core::pyramid::LevelSize],
    frames: usize,
    records: impl FnOnce([usize; 2]) -> Vec<(EvidenceKind, Vec<u8>)>,
) -> Result<std::path::PathBuf, String> {
    let directory = out
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .unwrap_or(std::path::Path::new("."));
    let header = evidence::Header {
        levels: sizes
            .iter()
            .map(|&size| (lattice(size), [size.width, size.height]))
            .collect(),
        frames,
    };
    evidence::write_focus(directory, header, records)
}

const ENV: &str = "STREHL_UI_PROGRESS";

pub(crate) struct Progress {
    enabled: bool,
    total: usize,
    counts: Mutex<Counts>,
    confidence: Mutex<Counts>,
    alignment: Mutex<AlignmentCounts>,
    diagnostics: Mutex<diagnostics::DiagnosticCounts>,
    #[cfg(test)]
    capture: Option<std::sync::Arc<Mutex<Vec<String>>>>,
}

const MAX_PHASE_SNAPSHOTS: usize = 512;

#[derive(Default, Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct AlignmentCounts {
    pub planes: usize,
    pub pyramids: usize,
    pub pairs_started: usize,
    pub pairs: usize,
    pub accepted: usize,
    pub current_pair: Option<[usize; 2]>,
}

#[derive(Default)]
struct Counts {
    processed: usize,
    accepted: usize,
}

/// Silences every [`Progress`] created while set. The lateral-CA preview
/// pass (`merge_cmd::ca_refine`) is a second, partial run of the stage
/// sequence; the desktop's stage display only moves forward, so a preview that
/// reported "rendering" would freeze it there for the whole real fold.
static MUTED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

pub(crate) fn set_muted(muted: bool) {
    MUTED.store(muted, std::sync::atomic::Ordering::Relaxed);
}

/// The lateral-CA preview's own progress (`merge_cmd::ca_refine`): separate
/// from the stage sequence the mute silences, so the desktop can say what is
/// happening without that preview moving its stage display.
pub(crate) fn fringe_preview(state: &str, completed: usize, total: usize) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!(
            "STREHL_UI_PROGRESS event=fringe-preview state={state} completed={completed} total={total}"
        );
    }
}

/// X1: the graphics device was lost, or made a graphics error, during a
/// pass: the `count`-th of this render, what the render does about it
/// (`action=retry|cpu|fail|stop`), the `cause` (`lost|graphics-error`) and
/// the reason's words. Not silenced by the lateral-CA preview's mute: the
/// desktop says it at once, whichever pass it happened in.
pub(crate) fn gpu_lost(count: usize, action: &str, cause: &str, reason: &str) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!("{}", gpu_lost_line(count, action, cause, reason));
    }
}

fn gpu_lost_line(count: usize, action: &str, cause: &str, reason: &str) -> String {
    format!(
        "STREHL_UI_PROGRESS event=gpu-lost count={count} action={action} cause={cause} reason={}",
        long_reason_token(reason)
    )
}

/// X1 step 4: no room on the device for a fold (`state=waiting`, then
/// `refused` when the GPU is refused for it, or `room` when room came).
pub(crate) fn gpu_room(state: &str, free_mb: u64, need_mb: u64, wait_s: u64) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!(
            "STREHL_UI_PROGRESS event=gpu-room state={state} free_mb={free_mb} need_mb={need_mb} \
             wait_s={wait_s}"
        );
    }
}

/// X1 review: a heartbeat for the desktop's stall report, while the
/// process does work. Every [`HEARTBEAT_EVERY`] the process's CPU time is
/// read; a beat is printed only when it rose by at least [`HEARTBEAT_CPU`]
/// and no device wait has lasted [`HEARTBEAT_DEVICE_WAIT`] or more. A
/// process blocked on a lock, a channel or a hung device call uses no CPU and
/// stops beating, so the desktop's 60 s stall report still sees it; a long
/// encode, fusion or CPU fold keeps beating.
pub(crate) const HEARTBEAT_EVERY: std::time::Duration = std::time::Duration::from_secs(10);
/// CPU seconds a beat needs over [`HEARTBEAT_EVERY`] (a tenth of one core).
pub(crate) const HEARTBEAT_CPU: f64 = 1.0;
/// A device wait this long stops the beat, even if a driver spins the CPU
/// while it waits.
pub(crate) const HEARTBEAT_DEVICE_WAIT: std::time::Duration = std::time::Duration::from_secs(30);

/// Start the heartbeat thread once, when progress lines are on.
pub(crate) fn start_heartbeat() {
    static STARTED: std::sync::Once = std::sync::Once::new();
    if !enabled_value(std::env::var(ENV).ok().as_deref()) {
        return;
    }
    STARTED.call_once(|| {
        let _ = std::thread::Builder::new()
            .name("strehl-heartbeat".into())
            .spawn(|| {
                let mut last = process_cpu_seconds();
                loop {
                    std::thread::sleep(HEARTBEAT_EVERY);
                    let now = process_cpu_seconds();
                    if let Some(line) = heartbeat_line(last, now, device_wait()) {
                        eprintln!("{line}");
                    }
                    last = now;
                }
            });
    });
}

#[cfg(feature = "gpu")]
fn device_wait() -> Option<std::time::Duration> {
    strehl_gpu::longest_device_wait()
}

#[cfg(not(feature = "gpu"))]
fn device_wait() -> Option<std::time::Duration> {
    None
}

/// The beat for CPU time going from `last` to `now`, or `None`.
fn heartbeat_line(
    last: Option<f64>,
    now: Option<f64>,
    device_wait: Option<std::time::Duration>,
) -> Option<String> {
    let busy = now? - last?;
    if busy < HEARTBEAT_CPU || device_wait.is_some_and(|w| w >= HEARTBEAT_DEVICE_WAIT) {
        return None;
    }
    Some(format!(
        "STREHL_UI_PROGRESS event=heartbeat cpu_s={busy:.1}"
    ))
}

/// This process's CPU time (user and kernel, every thread) in seconds, or
/// `None` where it cannot be read.
#[cfg(windows)]
fn process_cpu_seconds() -> Option<f64> {
    use windows_sys::Win32::Foundation::FILETIME;
    use windows_sys::Win32::System::Threading::{GetCurrentProcess, GetProcessTimes};
    let zero = FILETIME {
        dwLowDateTime: 0,
        dwHighDateTime: 0,
    };
    let (mut created, mut exited, mut kernel, mut user) = (zero, zero, zero, zero);
    // SAFETY: the pseudo-handle of this process and four out-parameters
    // owned here.
    let ok = unsafe {
        GetProcessTimes(
            GetCurrentProcess(),
            &mut created,
            &mut exited,
            &mut kernel,
            &mut user,
        )
    };
    let ticks =
        |t: FILETIME| ((u64::from(t.dwHighDateTime) << 32) | u64::from(t.dwLowDateTime)) as f64;
    (ok != 0).then(|| (ticks(kernel) + ticks(user)) * 1e-7)
}

/// This process's CPU time from `/proc/self/stat` (fields 14 and 15, in the
/// kernel's user ticks of 1/100 s), or `None`.
#[cfg(not(windows))]
fn process_cpu_seconds() -> Option<f64> {
    let stat = std::fs::read_to_string("/proc/self/stat").ok()?;
    let rest = &stat[stat.rfind(')')? + 2..];
    let fields: Vec<&str> = rest.split_whitespace().collect();
    let user: f64 = fields.get(11)?.parse().ok()?;
    let system: f64 = fields.get(12)?.parse().ok()?;
    Some((user + system) / 100.0)
}

/// What the optical restoration did with this render
/// (`merge_cmd/optical-restore.rs`), for the Stack station's checks:
/// `state=measured|stored|given|off`, the green cutoff used, and for `stored`
/// the capture whose fit stood in and both focus positions. `fields` are
/// `key=value` tokens without the event name; `reason`, free text, is
/// appended as one token.
pub(crate) fn optical_restore(fields: &str, reason: Option<&str>) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!("{}", optical_restore_line(fields, reason));
    }
}

/// [`optical_restore`] for a render written without its defaulted
/// restoration: `state=off` with the engine's `reason`, and (lane
/// restore-short, `STREHL_RESTORE_SAY_WHY=on`) `plain`, the owner's words, as
/// one more token. Without `plain` the line is [`optical_restore`]'s.
pub(crate) fn optical_restore_off(reason: &str, plain: Option<&str>) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!("{}", optical_restore_off_line(reason, plain));
    }
}

/// [`optical_restore_off`] with `fields`, `key=value` tokens added after the
/// line (lane qf-cutoff, `STREHL_RESTORE_STEADY_CUTOFF`); every token of
/// [`optical_restore_off`]'s line stays as it was.
pub(crate) fn optical_restore_off_fields(reason: &str, plain: Option<&str>, fields: &str) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!("{}", optical_restore_off_fields_line(reason, plain, fields));
    }
}

fn optical_restore_off_fields_line(reason: &str, plain: Option<&str>, fields: &str) -> String {
    format!("{} {fields}", optical_restore_off_line(reason, plain))
}

/// Plain words may be longer than an engine reason: one short paragraph.
const PLAIN_LIMIT: usize = 480;

fn optical_restore_off_line(reason: &str, plain: Option<&str>) -> String {
    let line = optical_restore_line("state=off", Some(reason));
    match plain {
        Some(p) => format!("{line} plain={}", reason_token_of(p, PLAIN_LIMIT)),
        None => line,
    }
}

/// Whether a capture's highlight groups reached the picture (capture
/// calibration spec 5.7 point 6), for the Stack station's checks: `planes`
/// had a highlight companion, `used` of them were fused, and why the first
/// unused one was not.
///
/// `ceiling` (GH3, plan GU1) is set only when some plane was left unfused
/// while others were fused: `raised` when the develop ceiling still rises for
/// the whole picture (an unfused plane's pins may render coloured), `held`
/// under `STREHL_HIGHLIGHT_CEILING=guarded`.
///
/// `clipped` (lane qf-pinned, log Q17) is set when planes' highlights stayed
/// clipped in the shortest exposure: how many planes, the first and the last
/// (`clipped_planes`, `clipped_first`, `clipped_last`), and whether
/// `STREHL_HIGHLIGHT_PINNED_HUE=lift` lifted the clipped colours
/// (`clipped_hue=lift`).
pub(crate) fn highlights(
    planes: usize,
    used: usize,
    reason: Option<&str>,
    ceiling: Option<&str>,
    clipped: Option<(crate::highlight_fusion::StillClipped, bool)>,
) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!(
            "{}",
            highlights_line(planes, used, reason, ceiling, clipped)
        );
    }
}

fn highlights_line(
    planes: usize,
    used: usize,
    reason: Option<&str>,
    ceiling: Option<&str>,
    clipped: Option<(crate::highlight_fusion::StillClipped, bool)>,
) -> String {
    let mut line = format!("STREHL_UI_PROGRESS event=highlights planes={planes} used={used}");
    if let Some(c) = ceiling {
        line.push_str(&format!(" ceiling={c}"));
    }
    if let Some((c, lifted)) = clipped {
        line.push_str(&format!(
            " clipped_planes={} clipped_first={} clipped_last={}",
            c.planes, c.first, c.last
        ));
        if lifted {
            line.push_str(" clipped_hue=lift");
        }
    }
    if let Some(r) = reason {
        line.push_str(&format!(" reason={}", reason_token(r)));
    }
    line
}

/// The in-focus alignment's census (plan GU1), for the Stack station's
/// checks: span-4 medians of this solve and of the ordinary map, in px (`na`
/// when a span had no tiles), the held-out scores, and the map chosen
/// (`infocus` or `ordinary`).
pub(crate) fn alignment_census(
    new_span4: Option<f64>,
    old_span4: Option<f64>,
    scores: (f64, f64),
    chose_infocus: bool,
) {
    if enabled_value(std::env::var(ENV).ok().as_deref()) {
        eprintln!(
            "{}",
            alignment_census_line(new_span4, old_span4, scores, chose_infocus)
        );
    }
}

fn alignment_census_line(
    new_span4: Option<f64>,
    old_span4: Option<f64>,
    scores: (f64, f64),
    chose_infocus: bool,
) -> String {
    let v = |x: Option<f64>| {
        x.filter(|x| x.is_finite())
            .map_or("na".to_string(), |x| format!("{x:.3}"))
    };
    format!(
        "STREHL_UI_PROGRESS event=alignment-census span4={} ordinary_span4={} score={:.3} ordinary_score={:.3} chosen={}",
        v(new_span4),
        v(old_span4),
        scores.0,
        scores.1,
        if chose_infocus { "infocus" } else { "ordinary" }
    )
}

#[cfg(test)]
mod gu1_tests {
    /// GU1's lines: the desktop parses `key=value` tokens, so nothing may
    /// carry a space inside a value, and absent facts are omitted or `na`.
    #[test]
    fn the_checks_lines_are_tokens() {
        assert_eq!(
            super::highlights_line(182, 181, Some("ratio refused"), Some("raised"), None),
            "STREHL_UI_PROGRESS event=highlights planes=182 used=181 ceiling=raised reason=ratio-refused"
        );
        // X58: signs, brackets and `=` survive; the token has no space.
        assert_eq!(
            super::reason_token("remainder [-1.81, -4.47] px, a=b 50%"),
            "remainder-%5B%2D1.81,-%2D4.47%5D-px,-a%3Db-50%25"
        );
        assert_eq!(super::reason_token("  "), "unstated");
        assert_eq!(super::reason_token("µm"), "%C2%B5m");
        assert_eq!(
            super::highlights_line(151, 151, None, None, None),
            "STREHL_UI_PROGRESS event=highlights planes=151 used=151"
        );
        // Lane qf-pinned: planes still clipped in the shortest exposure.
        let c = crate::highlight_fusion::StillClipped {
            planes: 128,
            first: 4,
            last: 137,
        };
        assert_eq!(
            super::highlights_line(135, 135, None, None, Some((c, false))),
            "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=128 \
             clipped_first=4 clipped_last=137"
        );
        assert_eq!(
            super::highlights_line(135, 135, None, None, Some((c, true))),
            "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=128 \
             clipped_first=4 clipped_last=137 clipped_hue=lift"
        );
        assert_eq!(
            super::alignment_census_line(Some(0.4321), None, (0.5, 0.61), true),
            "STREHL_UI_PROGRESS event=alignment-census span4=0.432 ordinary_span4=na score=0.500 \
             ordinary_score=0.610 chosen=infocus"
        );
    }
}

fn optical_restore_line(fields: &str, reason: Option<&str>) -> String {
    match reason {
        Some(r) => format!(
            "STREHL_UI_PROGRESS event=optical-restore {fields} reason={}",
            reason_token(r)
        ),
        None => format!("STREHL_UI_PROGRESS event=optical-restore {fields}"),
    }
}

impl Progress {
    pub(crate) fn new(total: usize) -> Self {
        static ENABLED: OnceLock<bool> = OnceLock::new();
        let enabled = *ENABLED.get_or_init(|| enabled_value(std::env::var(ENV).ok().as_deref()))
            && !MUTED.load(std::sync::atomic::Ordering::Relaxed);
        Self {
            enabled,
            total,
            counts: Mutex::new(Counts::default()),
            confidence: Mutex::new(Counts::default()),
            alignment: Mutex::new(AlignmentCounts::default()),
            diagnostics: Mutex::new(diagnostics::DiagnosticCounts::default()),
            #[cfg(test)]
            capture: None,
        }
    }

    pub(crate) fn observer(&self) -> Option<&Self> {
        self.enabled.then_some(self)
    }

    /// Actual source-constrained reconstruction, separate from the original
    /// global admission diagnostics. No image data returns to the worker.
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn source_repair(
        &self,
        region: usize,
        regions: usize,
        first: usize,
        last: usize,
        index: usize,
        completed: usize,
        accepted: usize,
        state: &str,
    ) {
        if self.enabled {
            self.emit(format!(
                "event=source-repair region={region} regions={regions} first={first} last={last} \
                 index={index} completed={completed} accepted={accepted} total={} state={state}",
                last - first + 1,
            ));
        }
    }

    #[cfg(test)]
    pub(crate) fn captured_enabled(enabled: bool) -> (Self, std::sync::Arc<Mutex<Vec<String>>>) {
        let (mut p, lines) = Self::captured(0);
        p.enabled = enabled;
        (p, lines)
    }

    fn emit(&self, fields: String) {
        #[cfg(test)]
        if let Some(lines) = &self.capture {
            lines
                .lock()
                .expect("progress capture lock poisoned")
                .push(format!("STREHL_UI_PROGRESS {fields}"));
            return;
        }
        eprintln!("STREHL_UI_PROGRESS {fields}");
    }

    pub(crate) fn alignment_phase(&self, name: &str, total: usize) {
        if self.enabled {
            self.emit(format!(
                "event=align-phase name={name} total={total} frames={}",
                self.total
            ));
        }
    }

    pub(crate) fn alignment_plane_started(&self, index: usize) {
        if self.enabled {
            self.emit(format!(
                "event=align-plane-start index={index} total={} frames={}",
                self.total, self.total
            ));
        }
    }

    pub(crate) fn alignment_plane_finished(&self, index: usize) {
        if self.enabled {
            let mut counts = self
                .alignment
                .lock()
                .expect("alignment progress lock poisoned");
            counts.planes += 1;
            self.emit(format!(
                "event=align-plane index={index} completed={} total={} frames={}",
                counts.planes, self.total, self.total
            ));
        }
    }

    /// Emitted by the whole-stack alignment reference only; the ordinary solve
    /// streams and builds each pyramid with its plane.
    #[cfg(any(test, feature = "research-lens-warp"))]
    pub(crate) fn alignment_pyramid_finished(&self, index: usize) {
        if self.enabled {
            let mut counts = self
                .alignment
                .lock()
                .expect("alignment progress lock poisoned");
            counts.pyramids += 1;
            self.emit(format!(
                "event=align-pyramid index={index} completed={} total={} frames={}",
                counts.pyramids, self.total, self.total
            ));
        }
    }

    pub(crate) fn alignment_pair_started(&self, i: usize, j: usize, total: usize) {
        if self.enabled {
            let mut counts = self
                .alignment
                .lock()
                .expect("alignment progress lock poisoned");
            counts.pairs_started += 1;
            if snapshot(counts.pairs_started, total) {
                counts.current_pair = Some([i, j]);
                self.emit(format!(
                    "event=align-pair-start i={i} j={j} started={} total={total} frames={}",
                    counts.pairs_started, self.total
                ));
            }
        }
    }

    pub(crate) fn alignment_pair_finished(&self, i: usize, j: usize, accepted: bool, total: usize) {
        if self.enabled {
            // Count and emit under one lock so parallel workers cannot print
            // an older completion after a newer one. Refused attempts count.
            let mut counts = self
                .alignment
                .lock()
                .expect("alignment progress lock poisoned");
            counts.pairs += 1;
            counts.accepted += usize::from(accepted);
            let displayed_finished = counts.current_pair == Some([i, j]);
            if displayed_finished {
                counts.current_pair = None;
            }
            // Also retire each displayed comparison even between aggregate
            // snapshots. This adds at most one finish per sampled start.
            if snapshot(counts.pairs, total) || displayed_finished {
                self.emit(format!(
                    "event=align-pair i={i} j={j} completed={} accepted={} total={total} frames={}",
                    counts.pairs, counts.accepted, self.total
                ));
            }
        }
    }

    pub(crate) fn alignment_result(
        &self,
        source: &str,
        reference: usize,
        placed: usize,
        refused: usize,
    ) {
        if self.enabled {
            self.emit(format!("event=align-result source={source} reference={reference} placed={placed} refused={refused} total={} frames={}", self.total, self.total));
        }
    }

    /// Each frame the alignment could not place, with the solve's reason
    /// (implementation plan E3), so a view can mark it refused rather than
    /// missing. Its own key: the byte-freeze tests parse `alignment`,
    /// `workers` and `memory plan` lines, never these.
    pub(crate) fn unplaced_frames(&self, map: &strehl_core::warpmap::WarpMap) {
        if !self.enabled {
            return;
        }
        for frame in 0..map.len() {
            if let Ok(strehl_core::warpmap::FrameWarp::Refused(reason)) = map.warp(frame) {
                self.emit(format!(
                    "event=frame-unplaced frame={frame} reason={} total={}",
                    reason_token(reason),
                    self.total
                ));
            }
        }
    }

    #[cfg(test)]
    pub(crate) fn captured(total: usize) -> (Self, std::sync::Arc<Mutex<Vec<String>>>) {
        let capture = std::sync::Arc::new(Mutex::new(Vec::new()));
        (
            Self {
                enabled: true,
                total,
                counts: Mutex::new(Counts::default()),
                confidence: Mutex::new(Counts::default()),
                alignment: Mutex::new(AlignmentCounts::default()),
                diagnostics: Mutex::new(diagnostics::DiagnosticCounts::default()),
                capture: Some(std::sync::Arc::clone(&capture)),
            },
            capture,
        )
    }

    #[cfg(test)]
    pub(crate) fn alignment_counts(&self) -> AlignmentCounts {
        *self.alignment.lock().unwrap()
    }

    pub(crate) fn stage(&self, name: &str) {
        if self.enabled {
            eprintln!(
                "STREHL_UI_PROGRESS event=stage name={name} total={}",
                self.total
            );
        }
    }

    pub(crate) fn frame_started(&self, index: usize) {
        if self.enabled {
            self.emit(format!(
                "event=frame-started index={index} total={}",
                self.total
            ));
        }
    }

    pub(crate) fn confidence_started(&self) {
        if self.enabled {
            *self
                .confidence
                .lock()
                .expect("confidence progress lock poisoned") = Counts::default();
            self.emit(format!(
                "event=confidence-pass state=started completed=0 compared=0 total={}",
                self.total
            ));
        }
    }

    /// Completion includes refused load attempts; only mapped frames reached
    /// the green-luma comparison. Emit under one lock in parallel chunk order.
    pub(crate) fn confidence_frame_finished(&self, index: usize, mapped: bool) {
        if self.enabled {
            let mut counts = self
                .confidence
                .lock()
                .expect("confidence progress lock poisoned");
            counts.processed += 1;
            counts.accepted += usize::from(mapped);
            self.emit(format!("event=confidence-frame index={index} completed={} compared={} mapped={mapped} total={}", counts.processed, counts.accepted, self.total));
        }
    }

    pub(crate) fn confidence_finished(&self) {
        if self.enabled {
            let counts = self
                .confidence
                .lock()
                .expect("confidence progress lock poisoned");
            self.emit(format!(
                "event=confidence-pass state=finished completed={} compared={} total={}",
                counts.processed, counts.accepted, self.total
            ));
        }
    }

    pub(crate) fn frame_finished(&self, index: usize, accepted: bool) {
        if self.enabled {
            let (processed, accepted) = self.observe(accepted);
            self.emit(format!(
                "event=frame-finished index={index} processed={processed} accepted={accepted} total={}",
                self.total
            ));
        }
    }

    fn observe(&self, accepted: bool) -> (usize, usize) {
        // Both values describe the same completed set. Independent atomics
        // could expose accepted > processed while another worker was between
        // increments, yielding an impossible event that the viewer rejects.
        let mut counts = self.counts.lock().expect("progress counter lock poisoned");
        if accepted {
            counts.accepted += 1;
        }
        counts.processed += 1;
        (counts.processed, counts.accepted)
    }
}

fn enabled_value(value: Option<&str>) -> bool {
    value == Some("1")
}

/// [`reason_token`] for a graphics device's error, whose words run long:
/// at most 1000 characters (the log has them all).
fn long_reason_token(reason: &str) -> String {
    reason_token_of(reason, 1000)
}

/// A refusal reason as one `key=value` token, at most 160 characters of it:
/// whitespace becomes `-`; a `-` of its own and every character outside a
/// plain set are percent-encoded (UTF-8 bytes as `%2D`), so the desktop
/// gets the words back exactly (X58: "remainder [-1.81, -4.47] px" read as
/// "remainder _ 1.81, 4.47_ px"). Older tokens had no `%`: `-` for both,
/// `_` for the rest.
fn reason_token(reason: &str) -> String {
    reason_token_of(reason, 160)
}

fn reason_token_of(reason: &str, limit: usize) -> String {
    let mut token = String::new();
    for c in reason.trim().chars().take(limit) {
        match c {
            c if c.is_ascii_alphanumeric() => token.push(c),
            '_' | '.' | ',' | ':' | '(' | ')' | '/' | '+' => token.push(c),
            c if c.is_whitespace() => token.push('-'),
            c => {
                let mut bytes = [0u8; 4];
                for b in c.encode_utf8(&mut bytes).bytes() {
                    token.push_str(&format!("%{b:02X}"));
                }
            }
        }
    }
    if token.is_empty() {
        "unstated".into()
    } else {
        token
    }
}

fn snapshot(completed: usize, total: usize) -> bool {
    completed == 1
        || completed == total
        || completed.is_multiple_of(total.div_ceil(MAX_PHASE_SNAPSHOTS).max(1))
}

#[cfg(test)]
mod tests {
    #[test]
    fn a_heartbeat_needs_cpu_work_and_no_long_device_wait() {
        use std::time::Duration;
        // Busy: a beat.
        assert_eq!(
            heartbeat_line(Some(10.0), Some(14.5), None).as_deref(),
            Some("STREHL_UI_PROGRESS event=heartbeat cpu_s=4.5")
        );
        // Blocked (a deadlock, a hung call that sleeps): no beat.
        assert_eq!(heartbeat_line(Some(10.0), Some(10.2), None), None);
        // Busy, but a device wait has lasted 30 s (a driver that spins while
        // it hangs): no beat.
        assert_eq!(
            heartbeat_line(Some(10.0), Some(20.0), Some(Duration::from_secs(31))),
            None
        );
        assert!(heartbeat_line(Some(10.0), Some(20.0), Some(Duration::from_secs(2))).is_some());
        // No reading: no beat (the desktop then judges by progress alone).
        assert_eq!(heartbeat_line(None, Some(20.0), None), None);
        // The reading moves with work done in this process.
        let before = process_cpu_seconds().expect("a CPU time");
        let mut x = 0u64;
        let t = std::time::Instant::now();
        while t.elapsed() < Duration::from_millis(300) {
            x = x.wrapping_mul(6364136223846793005).wrapping_add(1);
        }
        std::hint::black_box(x);
        let after = process_cpu_seconds().expect("a CPU time");
        assert!(after - before >= 0.2, "{before} -> {after}");
    }

    /// Lane restore-short: without plain words the line is the one written
    /// before; with them, one more token that the desktop decodes back.
    #[test]
    fn a_skipped_restoration_line_adds_plain_words_only_when_given() {
        let reason = "optical restoration: 0 usable in-focus tiles (0 planned); at least 8";
        assert_eq!(
            optical_restore_off_line(reason, None),
            optical_restore_line("state=off", Some(reason))
        );
        let plain = "no area of the subject came sharply into focus. Fine detail is softer.";
        let line = optical_restore_off_line(reason, Some(plain));
        assert!(
            line.starts_with(&optical_restore_line("state=off", Some(reason))),
            "{line}"
        );
        assert!(
            line.ends_with(
                " plain=no-area-of-the-subject-came-sharply-into-focus.-Fine-detail-is-softer."
            ),
            "{line}"
        );
        assert_eq!(line.split_whitespace().count(), 5, "{line}");
    }

    /// Lane qf-cutoff: added fields follow today's line, which is unchanged.
    #[test]
    fn a_skipped_restoration_line_keeps_its_tokens_before_added_fields() {
        let reason = "optical restoration: the joint fit fails the screen";
        let today = optical_restore_off_line(reason, Some("plain words"));
        let with = optical_restore_off_fields_line(
            reason,
            Some("plain words"),
            "steady=on cutoff_from=none",
        );
        assert!(with.starts_with(&today));
        assert_eq!(with.split_whitespace().count(), 7, "{with}");
    }

    #[test]
    fn a_lost_device_line_keeps_the_whole_reason() {
        let reason = "a device error nobody captured: Validation Error / Caused by: / In \
                      Buffer::map_async / Buffer with 'fold-readback' label is invalid";
        let line = gpu_lost_line(1, "cpu", "graphics-error", reason);
        assert!(line.starts_with(
            "STREHL_UI_PROGRESS event=gpu-lost count=1 action=cpu cause=graphics-error reason="
        ));
        assert!(line.contains("label-is-invalid"), "{line}");
    }

    use super::*;
    use std::sync::Barrier;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use strehl_core::pyramid::MergeObserver;

    #[test]
    fn every_frame_keeps_its_alignment_and_merge_steps_above_the_pair_snapshot_budget() {
        // 1,025 inputs exercise the old stride-three frame suppression.
        // Pair fits have a separate, intentionally bounded event budget.
        let (progress, lines) = Progress::captured(1025);
        for index in 0..1025 {
            progress.alignment_plane_started(index);
            progress.alignment_plane_finished(index);
            progress.alignment_pyramid_finished(index);
            progress.frame_started(index);
            progress.merge_step(index, "decode", None, "started");
            progress.merge_step(index, "decode", None, "finished");
            FrameTap::new(&progress, index, 1)
                .phase(strehl_core::pyramid::FoldPhase::FoldFinished(0));
            progress.frame_finished(index, true);
        }
        let lines = lines.lock().unwrap();
        let mut events = std::collections::BTreeMap::new();
        let mut decode = std::collections::BTreeMap::new();
        for line in &*lines {
            let fields: std::collections::BTreeMap<_, _> = line
                .split_whitespace()
                .filter_map(|field| field.split_once('='))
                .collect();
            let index: usize = fields["index"].parse().unwrap();
            *events.entry((fields["event"], index)).or_insert(0) += 1;
            if fields["event"] == "merge-step" && fields["name"] == "decode" {
                *decode.entry((index, fields["state"])).or_insert(0) += 1;
            }
        }
        for index in 0..1025 {
            for event in [
                "align-plane-start",
                "align-plane",
                "align-pyramid",
                "frame-started",
                "frame-finished",
                "band-work",
            ] {
                assert_eq!(
                    events.get(&(event, index)),
                    Some(&1),
                    "{event} for frame{index} cannot be sampled away"
                );
            }
            for state in ["started", "finished"] {
                assert_eq!(decode.get(&(index, state)), Some(&1));
            }
        }
        assert!(lines.iter().any(|line| {
            line.contains("event=band-work index=1024 level=0 completed=1025 total=1025")
        }));
    }

    #[test]
    fn alignment_snapshots_are_bounded_and_include_the_actual_last_operation() {
        let bounded = |count: usize| count <= MAX_PHASE_SNAPSHOTS + 2;
        for total in [1, 3, 512, 513, 10_000, 1_000_000] {
            let emitted: Vec<_> = (1..=total).filter(|&done| snapshot(done, total)).collect();
            assert!(
                bounded(emitted.len()),
                "{total} operations emitted {} snapshots",
                emitted.len()
            );
            assert_eq!(emitted.first(), Some(&1));
            assert_eq!(emitted.last(), Some(&total));
        }
        assert!(
            !bounded(10_000),
            "An unthrottled producer must fail the event-budget criterion"
        );
        let (mut disabled, lines) = Progress::captured(3);
        disabled.enabled = false;
        assert!(disabled.observer().is_none());
        disabled.alignment_phase("pairs", 3);
        disabled.alignment_pair_started(0, 1, 3);
        disabled.alignment_pair_finished(0, 1, true, 3);
        disabled.alignment_result("solved", 1, 3, 0);
        disabled.confidence_started();
        disabled.confidence_frame_finished(0, true);
        disabled.confidence_frame_finished(1, false);
        disabled.confidence_finished();
        assert!(lines.lock().unwrap().is_empty());
        assert_eq!(disabled.alignment_counts(), AlignmentCounts::default());
        let confidence = disabled.confidence.lock().unwrap();
        assert_eq!((confidence.processed, confidence.accepted), (0, 0));
    }

    #[test]
    fn opt_in_has_an_inert_placebo_and_refusals_count_as_processed_only() {
        assert!(enabled_value(Some("1")));
        for value in [None, Some("0"), Some("placebo"), Some("")] {
            assert!(!enabled_value(value));
        }
        let observer = Progress {
            enabled: true,
            total: 3,
            counts: Mutex::new(Counts::default()),
            confidence: Mutex::new(Counts::default()),
            alignment: Mutex::new(AlignmentCounts::default()),
            diagnostics: Mutex::new(diagnostics::DiagnosticCounts::default()),
            capture: None,
        };
        assert_eq!(observer.observe(true), (1, 1));
        assert_eq!(observer.observe(false), (2, 1));
        assert_eq!(observer.observe(true), (3, 2));
    }

    #[test]
    fn concurrent_observations_keep_coherent_counts_with_real_refusals() {
        const WORKERS: usize = 4;
        const PER_WORKER: usize = 240;
        const TOTAL: usize = WORKERS * PER_WORKER;
        let observer = Progress {
            enabled: true,
            total: TOTAL,
            counts: Mutex::new(Counts::default()),
            confidence: Mutex::new(Counts::default()),
            alignment: Mutex::new(AlignmentCounts::default()),
            diagnostics: Mutex::new(diagnostics::DiagnosticCounts::default()),
            capture: None,
        };
        let ready = AtomicUsize::new(0);
        let start = Barrier::new(WORKERS + 1);
        let mut snapshots = std::thread::scope(|scope| {
            let workers: Vec<_> = (0..WORKERS)
                .map(|worker| {
                    let observer = &observer;
                    let ready = &ready;
                    let start = &start;
                    scope.spawn(move || {
                        ready.fetch_add(1, Ordering::SeqCst);
                        start.wait();
                        (0..PER_WORKER)
                            .map(|index| {
                                // Every worker supplies both accepted and
                                // refused frames; exactly one third refuse.
                                let snapshot = observer.observe((worker + index) % 3 != 0);
                                assert!(snapshot.1 <= snapshot.0);
                                assert!(snapshot.0 <= TOTAL);
                                snapshot
                            })
                            .collect::<Vec<_>>()
                    })
                })
                .collect();
            start.wait();
            assert_eq!(
                ready.load(Ordering::SeqCst),
                WORKERS,
                "all four live workers must rendezvous before observations start"
            );
            workers
                .into_iter()
                .flat_map(|worker| worker.join().unwrap())
                .collect::<Vec<_>>()
        });
        snapshots.sort_unstable();
        assert_eq!(snapshots.len(), TOTAL);
        assert!(
            snapshots
                .iter()
                .enumerate()
                .all(|(index, snapshot)| snapshot.0 == index + 1),
            "every operation must appear exactly once in the processed count"
        );
        assert_eq!(snapshots.last(), Some(&(TOTAL, 640)));
        let counts = observer.counts.lock().unwrap();
        assert_eq!((counts.processed, counts.accepted), (TOTAL, 640));
    }
}

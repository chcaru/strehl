//! X1 (frontier plan 2026-12-10, section 8.5): what a render does when the
//! graphics device is lost during a pass, and the room check before a GPU
//! fold starts.
//!
//! `STREHL_GPU_LOST` (a bug fix, so on by default):
//! - `retry` (default): the pass stops (every wait on the device returns an
//!   error), the render waits [`RETRY_WAIT`], lets the lost device go and
//!   runs the interrupted pass again from its start on a fresh device.
//!   Passes are deterministic and the journals and the solved warp map are
//!   on disk, so the second attempt reuses them and writes the same
//!   photograph. A second loss in the same render finishes on the CPU fold
//!   (identical pixels) and says so in the fold's banner line.
//! - `cpu`: the first loss finishes on the CPU fold.
//! - `fail`: the first loss stops the render with a message naming the cause.
//!
//! The room check ([`room_refusal`]): before a GPU fold allocates, the
//! device's memory budget for this process, less its use, is compared with
//! the fold's own estimate plus [`ROOM_MARGIN`]. When it does not fit the
//! render says which and waits up to `STREHL_GPU_ROOM_WAIT` seconds
//! (default [`ROOM_WAIT_DEFAULT`]) for room; then the GPU is refused for this
//! fold (`auto` folds on the CPU, `on` stops).
use anyhow::{Result, bail};
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::time::{Duration, Instant};

pub const ENV: &str = "STREHL_GPU_LOST";
pub const ROOM_WAIT_ENV: &str = "STREHL_GPU_ROOM_WAIT";
/// How long the default policy waits before a fresh device.
pub const RETRY_WAIT: Duration = Duration::from_secs(10);
/// Seconds the room check waits for room by default.
pub const ROOM_WAIT_DEFAULT: u64 = 30;
/// Device memory a fold uses beyond its estimate (its workspace and
/// accumulators): the staged RAW members, read-back buffers and the group
/// checks' slots. ARGUED, not measured per stack.
pub const ROOM_MARGIN: u64 = 1 << 30;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Policy {
    Retry,
    Cpu,
    Fail,
}

impl Policy {
    fn name(self) -> &'static str {
        match self {
            Policy::Retry => "retry",
            Policy::Cpu => "cpu",
            Policy::Fail => "fail",
        }
    }
}

pub(crate) fn policy() -> Result<Policy> {
    parse_policy(std::env::var(ENV).ok().as_deref())
}

fn parse_policy(value: Option<&str>) -> Result<Policy> {
    match value.map(str::trim) {
        None | Some("") | Some("retry") => Ok(Policy::Retry),
        Some("cpu") => Ok(Policy::Cpu),
        Some("fail") => Ok(Policy::Fail),
        Some(other) => bail!("{ENV}={other:?} is not retry, cpu or fail"),
    }
}

/// Losses seen by this render (process).
static LOSSES: AtomicUsize = AtomicUsize::new(0);
/// The rest of the render folds on the CPU, and why.
static FORCE_CPU: AtomicBool = AtomicBool::new(false);
static FORCE_WHY: Mutex<Option<String>> = Mutex::new(None);

/// Why the rest of this render folds on the CPU after a lost device, or
/// `None`.
pub(crate) fn forced_cpu() -> Option<String> {
    if !FORCE_CPU.load(Ordering::Acquire) {
        return None;
    }
    FORCE_WHY.lock().unwrap_or_else(|e| e.into_inner()).clone()
}

fn force_cpu(why: String) {
    *FORCE_WHY.lock().unwrap_or_else(|e| e.into_inner()) = Some(why);
    FORCE_CPU.store(true, Ordering::Release);
}

/// What the render does after its `n`-th loss under `policy` (with the rest
/// already forced to the CPU or not).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Next {
    /// Return the error as it is (not a device loss we act on).
    Return,
    /// Stop with the cause named.
    Fail,
    /// Wait, a fresh device, the pass again.
    Retry,
    /// The pass again on the CPU fold.
    Cpu,
}

fn next(policy: Policy, losses: usize, already_cpu: bool) -> Next {
    if already_cpu {
        // The CPU attempt itself failed: nothing more to try.
        return Next::Return;
    }
    match (policy, losses) {
        (Policy::Fail, _) => Next::Fail,
        (Policy::Cpu, _) => Next::Cpu,
        (Policy::Retry, 1) => Next::Retry,
        (Policy::Retry, _) => Next::Cpu,
    }
}

/// Run one pass (`attempt`) under the lost-device policy: a pass that fails
/// while the device is lost is run again as [`ENV`] says.
pub(crate) fn surviving<T>(mut attempt: impl FnMut() -> Result<T>) -> Result<T> {
    let policy = policy()?;
    loop {
        let started = Instant::now();
        let out = attempt();
        let Err(error) = &out else {
            return out;
        };
        #[cfg(feature = "gpu")]
        let lost = strehl_gpu::device_lost();
        #[cfg(not(feature = "gpu"))]
        let lost: Option<String> = None;
        let Some(lost) = lost else {
            return out;
        };
        let losses = LOSSES.fetch_add(1, Ordering::AcqRel) + 1;
        let step = next(policy, losses, forced_cpu().is_some());
        let reason = lost_reason(&lost);
        #[cfg(feature = "gpu")]
        let stopped = strehl_gpu::lost_since()
            .map(|d| format!("{:.1} s after the loss", d.as_secs_f64()))
            .unwrap_or_else(|| "when the loss was seen".to_owned());
        #[cfg(not(feature = "gpu"))]
        let stopped = String::new();
        eprintln!(
            "gpu lost        : {reason}; the pass stopped {stopped} ({:.1} s into it); loss {losses} \
             of this render, {ENV}={}",
            started.elapsed().as_secs_f64(),
            policy.name()
        );
        eprintln!(
            "STREHL_UI_PROGRESS event=gpu-lost count={losses} action={}",
            match step {
                Next::Return => "stop",
                Next::Fail => "fail",
                Next::Retry => "retry",
                Next::Cpu => "cpu",
            }
        );
        match step {
            Next::Return => return out,
            Next::Fail => bail!(
                "the graphics device was lost during the render ({reason}); {ENV}=fail stops here \
                 ({ENV}=retry, the default, renders the pass again; cpu finishes it on the CPU \
                 fold): {error:#}"
            ),
            Next::Retry => {
                eprintln!(
                    "gpu lost        : waiting {} s, then a fresh device and this pass again from its \
                     start (the solved alignment and the journals on disk are reused)",
                    RETRY_WAIT.as_secs()
                );
                std::thread::sleep(RETRY_WAIT);
                #[cfg(feature = "gpu")]
                strehl_gpu::reset_after_loss();
            }
            Next::Cpu => {
                let why = if policy == Policy::Cpu {
                    format!("the graphics device was lost ({reason}); {ENV}=cpu")
                } else {
                    format!("the graphics device was lost twice in this render ({reason})")
                };
                eprintln!(
                    "gpu lost        : this pass again on the CPU fold (identical pixels, more slowly)"
                );
                force_cpu(why);
            }
        }
    }
}

#[cfg(feature = "gpu")]
fn lost_reason(lost: &strehl_gpu::GpuLost) -> String {
    lost.reason.clone()
}

#[cfg(not(feature = "gpu"))]
fn lost_reason(lost: &str) -> String {
    lost.to_owned()
}

fn room_wait() -> Result<Duration> {
    match std::env::var(ROOM_WAIT_ENV) {
        Err(_) => Ok(Duration::from_secs(ROOM_WAIT_DEFAULT)),
        Ok(v) => match v.trim().parse::<u64>() {
            Ok(s) => Ok(Duration::from_secs(s)),
            Err(_) => bail!("{ROOM_WAIT_ENV}={v:?} is not a whole number of seconds"),
        },
    }
}

const MB: u64 = 1 << 20;

/// Whether `free` bytes hold a fold estimated at `estimate`.
fn fits(free: u64, estimate: u64) -> bool {
    free >= estimate.saturating_add(ROOM_MARGIN)
}

/// Step 4: room for a fold estimated at `estimate` bytes. Prints one line;
/// waits for room when there is none; `Err` with the reason when there is
/// still none (the GPU is refused for this fold).
#[cfg(feature = "gpu")]
pub(crate) fn room_refusal(estimate: u64) -> std::result::Result<(), String> {
    let wait = room_wait().map_err(|e| format!("{e:#}"))?;
    let Some(room) = strehl_gpu::memory_room() else {
        eprintln!(
            "gpu memory      : the backend reports no memory budget; the fold's {} MB is not checked",
            estimate / MB
        );
        return Ok(());
    };
    let need = estimate.saturating_add(ROOM_MARGIN);
    let card = |r: &strehl_gpu::Room| match r.card_free {
        Some(c) => format!(
            "{} MB free on the {} MB card over every process",
            c / MB,
            r.heap / MB
        ),
        None => format!("{} MB card; other processes' use not reported", r.heap / MB),
    };
    if fits(room.free(), estimate) {
        eprintln!(
            "gpu memory      : {} MB free ({} MB left of this process's budget; {}); the fold \
             needs about {} MB (+{} MB margin)",
            room.free() / MB,
            room.budget.saturating_sub(room.used) / MB,
            card(&room),
            estimate / MB,
            ROOM_MARGIN / MB
        );
        return Ok(());
    }
    eprintln!(
        "gpu memory      : NO ROOM -- {} MB free ({} MB left of this process's budget; {}), the \
         fold needs about {} MB (+{} MB margin); waiting up to {} s ({ROOM_WAIT_ENV}) before \
         refusing the GPU for this fold",
        room.free() / MB,
        room.budget.saturating_sub(room.used) / MB,
        card(&room),
        estimate / MB,
        ROOM_MARGIN / MB,
        wait.as_secs()
    );
    let t = Instant::now();
    let mut last = room;
    while t.elapsed() < wait {
        std::thread::sleep(Duration::from_secs(1).min(wait.saturating_sub(t.elapsed())));
        if let Some(now) = strehl_gpu::memory_room() {
            last = now;
            if fits(now.free(), estimate) {
                eprintln!(
                    "gpu memory      : room after {:.0} s: {} MB free",
                    t.elapsed().as_secs_f64(),
                    now.free() / MB
                );
                return Ok(());
            }
        }
    }
    Err(format!(
        "no room on the device: {} MB free ({}), the fold needs {} MB (waited {} s)",
        last.free() / MB,
        card(&last),
        need / MB,
        wait.as_secs()
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_policy_defaults_to_retry_and_refuses_a_typo() {
        assert_eq!(parse_policy(None).unwrap(), Policy::Retry);
        assert_eq!(parse_policy(Some("")).unwrap(), Policy::Retry);
        assert_eq!(parse_policy(Some("retry")).unwrap(), Policy::Retry);
        assert_eq!(parse_policy(Some(" cpu ")).unwrap(), Policy::Cpu);
        assert_eq!(parse_policy(Some("fail")).unwrap(), Policy::Fail);
        assert!(parse_policy(Some("retyr")).is_err());
    }

    #[test]
    fn retry_once_then_the_cpu_and_never_a_third_attempt() {
        assert_eq!(next(Policy::Retry, 1, false), Next::Retry);
        assert_eq!(next(Policy::Retry, 2, false), Next::Cpu);
        assert_eq!(next(Policy::Retry, 3, true), Next::Return);
        assert_eq!(next(Policy::Cpu, 1, false), Next::Cpu);
        assert_eq!(next(Policy::Cpu, 2, true), Next::Return);
        assert_eq!(next(Policy::Fail, 1, false), Next::Fail);
    }

    #[test]
    fn room_counts_the_margin() {
        let estimate = 2364 * MB;
        assert!(fits(estimate + ROOM_MARGIN, estimate));
        assert!(!fits(estimate + ROOM_MARGIN - 1, estimate));
        assert!(!fits(0, estimate));
    }
}

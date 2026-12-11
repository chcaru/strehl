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

/// What this render (process) has lost so far, and whether the rest of it
/// folds on the CPU and why.
pub(crate) struct Render {
    losses: AtomicUsize,
    forced: AtomicBool,
    why: Mutex<Option<String>>,
}

impl Render {
    pub(crate) const fn new() -> Self {
        Self {
            losses: AtomicUsize::new(0),
            forced: AtomicBool::new(false),
            why: Mutex::new(None),
        }
    }

    fn forced_cpu(&self) -> Option<String> {
        if !self.forced.load(Ordering::Acquire) {
            return None;
        }
        self.why.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    fn force_cpu(&self, why: String) {
        *self.why.lock().unwrap_or_else(|e| e.into_inner()) = Some(why);
        self.forced.store(true, Ordering::Release);
    }
}

static RENDER: Render = Render::new();

/// Why the rest of this render folds on the CPU after a lost device, or
/// `None`.
pub(crate) fn forced_cpu() -> Option<String> {
    RENDER.forced_cpu()
}

/// A lost device as [`surviving`] sees it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Lost {
    pub reason: String,
    /// A validation error with no loss before it: this program's mistake,
    /// which a fresh device would repeat.
    pub graphics_error: bool,
}

/// The device as [`surviving`] sees it: the process's, or a test's.
pub(crate) trait Device {
    fn lost(&self) -> Option<Lost>;
    /// How long ago the loss was first seen.
    fn since(&self) -> Option<Duration>;
    /// Wait `wait`, then let the lost device go for a fresh one.
    fn wait_then_reset(&self, wait: Duration);
}

struct ProcessDevice;

impl Device for ProcessDevice {
    fn lost(&self) -> Option<Lost> {
        #[cfg(feature = "gpu")]
        return strehl_gpu::device_lost().map(|l| Lost {
            reason: l.reason,
            graphics_error: l.graphics_error,
        });
        #[cfg(not(feature = "gpu"))]
        None
    }
    fn since(&self) -> Option<Duration> {
        #[cfg(feature = "gpu")]
        return strehl_gpu::lost_since();
        #[cfg(not(feature = "gpu"))]
        None
    }
    fn wait_then_reset(&self, wait: Duration) {
        std::thread::sleep(wait);
        #[cfg(feature = "gpu")]
        strehl_gpu::reset_after_loss();
    }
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
    /// A graphics (programming) error: the pass again on the CPU fold, said
    /// loudly; no retry on the device, which would repeat it.
    GraphicsCpu,
    /// A graphics error in a debug or test build: stop, so the bug is seen.
    GraphicsFail,
}

impl Next {
    fn action(self) -> &'static str {
        match self {
            Next::Return => "stop",
            Next::Fail | Next::GraphicsFail => "fail",
            Next::Retry => "retry",
            Next::Cpu | Next::GraphicsCpu => "cpu",
        }
    }
}

/// `strict`: a debug or test build, where a graphics error stops the render.
fn next(policy: Policy, losses: usize, already_cpu: bool, graphics: bool, strict: bool) -> Next {
    if already_cpu {
        // The CPU attempt itself failed: nothing more to try.
        return Next::Return;
    }
    // A graphics error is a bug: a fresh device would repeat it. A debug or
    // test build stops so it is caught; a release build still gives the user
    // a picture, from the CPU fold, and says why.
    if graphics {
        return if strict || policy == Policy::Fail {
            Next::GraphicsFail
        } else {
            Next::GraphicsCpu
        };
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
pub(crate) fn surviving<T>(attempt: impl FnMut() -> Result<T>) -> Result<T> {
    surviving_with(
        policy()?,
        cfg!(debug_assertions),
        &ProcessDevice,
        &RENDER,
        attempt,
    )
}

fn surviving_with<T>(
    policy: Policy,
    strict: bool,
    device: &dyn Device,
    render: &Render,
    mut attempt: impl FnMut() -> Result<T>,
) -> Result<T> {
    loop {
        let started = Instant::now();
        // X1 review: a device lost before this pass (after the last one
        // ended, before this one's fold) is a loss like one inside a pass.
        let before = match render.forced_cpu() {
            None => device.lost(),
            Some(_) => None,
        };
        let (out, lost) = match before {
            Some(lost) => (None, lost),
            None => {
                let out = attempt();
                if out.is_ok() {
                    return out;
                }
                let Some(lost) = device.lost() else {
                    return out;
                };
                (Some(out), lost)
            }
        };
        let error = match &out {
            Some(Err(e)) => format!("{e:#}"),
            _ => "the device was lost before this pass started".to_owned(),
        };
        let losses = render.losses.fetch_add(1, Ordering::AcqRel) + 1;
        let step = next(
            policy,
            losses,
            render.forced_cpu().is_some(),
            lost.graphics_error,
            strict,
        );
        let reason = &lost.reason;
        let stopped = device
            .since()
            .map(|d| format!("{:.1} s after the loss", d.as_secs_f64()))
            .unwrap_or_else(|| "when the loss was seen".to_owned());
        if lost.graphics_error {
            eprintln!(
                "gpu error       : GRAPHICS ERROR (a mistake in this program's use of the device, not \
                 a lost device): {reason}; the pass stopped {stopped} ({:.1} s into it)",
                started.elapsed().as_secs_f64()
            );
        } else {
            eprintln!(
                "gpu lost        : {reason}; the pass stopped {stopped} ({:.1} s into it); loss \
                 {losses} of this render, {ENV}={}",
                started.elapsed().as_secs_f64(),
                policy.name()
            );
        }
        crate::ui_progress::gpu_lost(
            losses,
            step.action(),
            if lost.graphics_error {
                "graphics-error"
            } else {
                "lost"
            },
            reason,
        );
        match step {
            Next::Return => {
                return out.unwrap_or_else(|| Err(anyhow::anyhow!("{error}: {reason}")));
            }
            Next::Fail => bail!(
                "the graphics device was lost during the render ({reason}); {ENV}=fail stops here \
                 ({ENV}=retry, the default, renders the pass again; cpu finishes it on the CPU \
                 fold): {error}"
            ),
            Next::GraphicsFail => bail!(
                "graphics error (a mistake in this program's use of the device; a debug build \
                 stops here, a release build finishes on the CPU): {reason}: {error}"
            ),
            Next::Retry => {
                eprintln!(
                    "gpu lost        : waiting {} s, then a fresh device and this pass again from its \
                     start (the solved alignment and the journals on disk are reused)",
                    RETRY_WAIT.as_secs()
                );
                device.wait_then_reset(RETRY_WAIT);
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
                render.force_cpu(why);
            }
            Next::GraphicsCpu => {
                eprintln!(
                    "gpu error       : graphics error, this pass again on the CPU fold and the rest \
                     of the render there (identical pixels, more slowly); no retry on the device, \
                     which would repeat it"
                );
                render.force_cpu(format!("graphics error, finished on the CPU: {reason}"));
            }
        }
    }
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
            "{} MB free on the {} MB card over every process{}",
            c / MB,
            r.heap / MB,
            card_match_words(r.card)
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
    crate::ui_progress::gpu_room("waiting", room.free() / MB, need / MB, wait.as_secs());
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
                crate::ui_progress::gpu_room("room", now.free() / MB, need / MB, wait.as_secs());
                return Ok(());
            }
        }
    }
    crate::ui_progress::gpu_room("refused", last.free() / MB, need / MB, wait.as_secs());
    Err(format!(
        "no room on the device: {} MB free ({}), the fold needs {} MB (waited {} s)",
        last.free() / MB,
        card(&last),
        need / MB,
        wait.as_secs()
    ))
}

/// How the card's free memory was matched to the adapter, as words after
/// the reading (X1 review): nothing when by its PCI address.
#[cfg(feature = "gpu")]
fn card_match_words(how: strehl_gpu::CardMatch) -> String {
    match how {
        strehl_gpu::CardMatch::Name { same_name } if same_name > 1 => format!(
            " (matched by name only: {same_name} cards carry that name, so the reading may be \
             another card's)"
        ),
        strehl_gpu::CardMatch::Name { .. } => {
            " (matched by name only; the backend gave no PCI address)".to_owned()
        }
        strehl_gpu::CardMatch::Bus | strehl_gpu::CardMatch::None => String::new(),
    }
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
        assert_eq!(next(Policy::Retry, 1, false, false, false), Next::Retry);
        assert_eq!(next(Policy::Retry, 2, false, false, false), Next::Cpu);
        assert_eq!(next(Policy::Retry, 3, true, false, false), Next::Return);
        assert_eq!(next(Policy::Cpu, 1, false, false, false), Next::Cpu);
        assert_eq!(next(Policy::Cpu, 2, true, false, false), Next::Return);
        assert_eq!(next(Policy::Fail, 1, false, false, false), Next::Fail);
    }

    /// A test's device: lost (or not) until a reset, counting resets.
    struct Fake {
        lost: std::cell::RefCell<Option<Lost>>,
        resets: std::cell::Cell<usize>,
    }

    impl Fake {
        fn new(lost: Option<Lost>) -> Self {
            Self {
                lost: std::cell::RefCell::new(lost),
                resets: std::cell::Cell::new(0),
            }
        }
        fn lose(&self, graphics_error: bool) {
            *self.lost.borrow_mut() = Some(Lost {
                reason: if graphics_error {
                    "a device error nobody captured: Validation Error / Caused by: / In \
                     Queue::write_buffer / Copy of 0..8 would end up overrunning the bounds"
                        .into()
                } else {
                    "the driver lost the device".into()
                },
                graphics_error,
            });
        }
    }

    impl Device for Fake {
        fn lost(&self) -> Option<Lost> {
            self.lost.borrow().clone()
        }
        fn since(&self) -> Option<Duration> {
            self.lost
                .borrow()
                .as_ref()
                .map(|_| Duration::from_millis(400))
        }
        fn wait_then_reset(&self, _: Duration) {
            self.resets.set(self.resets.get() + 1);
            *self.lost.borrow_mut() = None;
        }
    }

    #[test]
    fn a_graphics_error_is_not_retried_on_the_device_but_finished_on_the_cpu() {
        let (device, render) = (Fake::new(None), Render::new());
        let mut calls = 0;
        let out = surviving_with(Policy::Retry, false, &device, &render, || {
            calls += 1;
            if calls == 1 {
                device.lose(true);
                anyhow::bail!("GPU device lost: ... (in GPU fold wait)");
            }
            // The second attempt folds on the CPU: the device is not reset.
            assert!(
                render.forced_cpu().is_some(),
                "the second attempt is on the CPU"
            );
            Ok(7)
        });
        assert_eq!(out.unwrap(), 7);
        assert_eq!(calls, 2);
        assert_eq!(device.resets.get(), 0, "no retry on the device");
        let why = render.forced_cpu().expect("the rest on the CPU");
        assert!(
            why.starts_with("graphics error, finished on the CPU: "),
            "{why}"
        );
        assert!(
            why.contains("overrunning the bounds"),
            "the full text: {why}"
        );
        assert!(!why.contains("lost twice"), "{why}");
    }

    #[test]
    fn a_graphics_error_stops_a_debug_build() {
        let (device, render) = (Fake::new(None), Render::new());
        let out: Result<()> = surviving_with(Policy::Retry, true, &device, &render, || {
            device.lose(true);
            anyhow::bail!("GPU device lost: ... (in GPU fold wait)")
        });
        let e = format!("{:#}", out.unwrap_err());
        assert!(e.starts_with("graphics error"), "{e}");
        assert!(e.contains("overrunning the bounds"), "{e}");
        assert_eq!(device.resets.get(), 0);
    }

    #[test]
    fn a_loss_seen_before_a_pass_is_retried_like_one_inside_it() {
        // The previous pass ended well; the device was lost after it.
        let device = Fake::new(None);
        device.lose(false);
        let render = Render::new();
        let mut on_fresh_device = Vec::new();
        let out = surviving_with(Policy::Retry, false, &device, &render, || {
            on_fresh_device.push(device.lost().is_none());
            Ok(())
        });
        out.unwrap();
        assert_eq!(device.resets.get(), 1, "a fresh device before the pass");
        assert_eq!(
            on_fresh_device,
            [true],
            "the pass ran once, on the fresh device"
        );
        assert!(render.forced_cpu().is_none());
        assert_eq!(
            render.losses.load(Ordering::Acquire),
            1,
            "counted as a loss"
        );
    }

    #[test]
    fn a_loss_inside_a_pass_is_still_retried_once_then_the_cpu() {
        let (device, render) = (Fake::new(None), Render::new());
        let mut calls = 0;
        let out = surviving_with(Policy::Retry, false, &device, &render, || {
            calls += 1;
            if calls <= 2 {
                device.lose(false);
                anyhow::bail!("GPU device lost: the driver lost the device (in GPU fold wait)");
            }
            Ok(())
        });
        out.unwrap();
        assert_eq!(calls, 3);
        assert_eq!(device.resets.get(), 1);
        let why = render
            .forced_cpu()
            .expect("the second loss finishes on the CPU");
        assert!(why.contains("lost twice"), "{why}");
    }

    #[test]
    fn room_counts_the_margin() {
        let estimate = 2364 * MB;
        assert!(fits(estimate + ROOM_MARGIN, estimate));
        assert!(!fits(estimate + ROOM_MARGIN - 1, estimate));
        assert!(!fits(0, estimate));
    }
}

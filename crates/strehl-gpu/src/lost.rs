//! X1 (frontier plan 2026-12-10, section 8.5): a lost graphics device ends
//! a render cleanly instead of hanging it.
//!
//! At device creation ([`register`]) wgpu's device-lost callback and its
//! uncaptured-error handler are installed. Both set one process-wide flag for
//! the device that registered them and record why. Every blocking wait on
//! the device ([`wait`], [`poll_now`]) checks the flag first and after, and
//! waits in bounded slices ([`SLICE`]), so a thread waiting when the device
//! is lost wakes within one slice and returns [`GpuLost`]'s message instead
//! of blocking or panicking.
//!
//! wgpu 30 panics inside `Device::poll` when the driver reports the device
//! lost (`handle_error_fatal`, "Error in Device::poll ... Parent device is
//! lost"; `experiments/frontier-2026-12-10/rig/product-device-lost.log`).
//! wgpu-core calls the lost callback before that panic (`handle_hal_error`
//! loses the device first), so the flag is already set when it unwinds; the
//! panic is contained here ([`contain`]), its default report replaced by one
//! line, and the wait returns the error.
//!
//! None of this runs while the device is well: the handlers are called only
//! on an error, a slice that the device finishes inside returns exactly as
//! an unbounded wait would, and the checks are an atomic load.
use std::cell::Cell;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, Once, OnceLock};
use std::time::{Duration, Instant};

/// Every message of a lost device begins with this.
pub const LOST_PREFIX: &str = "GPU device lost";

/// The longest a waiting thread sleeps in the driver before it looks at the
/// flag again.
pub(crate) const SLICE: Duration = Duration::from_millis(250);

/// The device was lost (or reported an error nobody captured): why, as the
/// message every wait on it returns.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GpuLost {
    pub reason: String,
    /// A validation error nobody captured, with no loss seen before it: a
    /// programming error in this program's use of the device, which would
    /// happen again on a fresh device (X1 review). A render does not retry
    /// it on the device.
    pub graphics_error: bool,
}

impl std::fmt::Display for GpuLost {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{LOST_PREFIX}: {}", self.reason)
    }
}

impl std::error::Error for GpuLost {}

static LOST: AtomicBool = AtomicBool::new(false);
/// The device whose handlers may set [`LOST`]: a callback of an older device
/// (dropped after a loss) changes nothing.
static GENERATION: AtomicU64 = AtomicU64::new(0);
/// The first reason, and whether it is a graphics (programming) error.
static REASON: Mutex<Option<(String, bool)>> = Mutex::new(None);
/// When the loss was first seen: the flag set, or the test hook's destroy
/// ([`after_frame`]), whichever came first.
static LOST_AT: Mutex<Option<Instant>> = Mutex::new(None);

thread_local! {
    /// Whether this thread is inside [`contain`].
    static CONTAINING: Cell<bool> = const { Cell::new(false) };
}

/// Install the handlers on a new device and make it the current one (its
/// flag clear). Returns its generation.
pub(crate) fn register(device: &wgpu::Device) -> u64 {
    install_panic_filter();
    let generation = GENERATION.fetch_add(1, Ordering::AcqRel) + 1;
    *REASON.lock().unwrap_or_else(|e| e.into_inner()) = None;
    *LOST_AT.lock().unwrap_or_else(|e| e.into_inner()) = None;
    LOST.store(false, Ordering::Release);
    device.set_device_lost_callback(move |reason, message| {
        let why = match reason {
            wgpu::DeviceLostReason::Destroyed => "the device was destroyed".to_owned(),
            wgpu::DeviceLostReason::Unknown => "the driver lost the device".to_owned(),
        };
        mark(
            generation,
            if message.is_empty() {
                why
            } else {
                format!("{why} ({})", message.trim())
            },
            false,
        );
    });
    device.on_uncaptured_error(Arc::new(move |error: wgpu::Error| {
        let kind = match &error {
            wgpu::Error::OutOfMemory { .. } => "out of device memory",
            wgpu::Error::Validation { .. } => "a device error nobody captured",
            wgpu::Error::Internal { .. } => "an internal device error",
        };
        let text = error.to_string();
        // A validation error before any loss was seen is this program's
        // own mistake; after a loss (or the test hook's destroy) it is what
        // the lost device's invalid resources report.
        let graphics = matches!(error, wgpu::Error::Validation { .. })
            && LOST_AT.lock().unwrap_or_else(|e| e.into_inner()).is_none();
        if graphics && generation == GENERATION.load(Ordering::Acquire) {
            eprintln!(
                "gpu device      : GRAPHICS ERROR, a mistake in this program's use of the device \
                 (not a lost device):\n{}",
                text.trim_end()
            );
        }
        mark(generation, uncaptured_reason(kind, &text), graphics);
    }));
    generation
}

/// An uncaptured error's reason: its whole text on one line, not its first
/// line (wgpu's first line is only "Validation Error"; the cause is in the
/// "Caused by" lines below it).
fn uncaptured_reason(kind: &str, text: &str) -> String {
    let text = one_line(text);
    if text.is_empty() {
        kind.to_owned()
    } else {
        format!("{kind}: {text}")
    }
}

fn mark(generation: u64, reason: String, graphics: bool) {
    if generation != GENERATION.load(Ordering::Acquire) {
        return;
    }
    let mut slot = REASON.lock().unwrap_or_else(|e| e.into_inner());
    if slot.is_none() {
        *slot = Some((reason, graphics));
    }
    drop(slot);
    LOST_AT
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get_or_insert_with(Instant::now);
    LOST.store(true, Ordering::Release);
}

/// How long ago the current device's loss was first seen (or destroyed by
/// the test hook), or `None` while it is well.
pub fn lost_since() -> Option<Duration> {
    LOST_AT
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .map(|t| t.elapsed())
}

/// `STREHL_GPU_LOSE_AT=N[,M...]`, a test hook: destroy the process's device
/// when a fold has folded its `N`-th frame (counted per fold from 1), then
/// at the next listed count in a later fold, and so on; `0` destroys it as a
/// fold is created, before its first frame (a loss between two passes). Each
/// listed count is used once. Unset, nothing is destroyed; the per-frame cost is one atomic
/// load.
#[doc(hidden)]
pub const LOSE_AT_ENV: &str = "STREHL_GPU_LOSE_AT";

static LOSE_ARMED: AtomicBool = AtomicBool::new(false);

fn lose_plan() -> &'static Mutex<std::collections::VecDeque<usize>> {
    static PLAN: OnceLock<Mutex<std::collections::VecDeque<usize>>> = OnceLock::new();
    PLAN.get_or_init(|| {
        let plan: std::collections::VecDeque<usize> = std::env::var(LOSE_AT_ENV)
            .ok()
            .map(|v| {
                v.split(',')
                    .filter_map(|s| s.trim().parse::<usize>().ok())
                    .collect()
            })
            .unwrap_or_default();
        LOSE_ARMED.store(!plan.is_empty(), Ordering::Release);
        Mutex::new(plan)
    })
}

/// Read the hook's plan (once per process); called at fold creation.
pub(crate) fn arm_test_hook() {
    let _ = lose_plan();
}

/// As a fold is created: the test hook's destroy for a listed `0`. wgpu
/// reports a destroyed device at its next maintenance; it is asked for at
/// once, as a driver's loss is reported when it is found.
pub(crate) fn at_fold_creation(device: &wgpu::Device) {
    if !LOSE_ARMED.load(Ordering::Relaxed) {
        return;
    }
    let mut plan = lose_plan().lock().unwrap_or_else(|e| e.into_inner());
    if plan.front() != Some(&0) {
        return;
    }
    plan.pop_front();
    if plan.is_empty() {
        LOSE_ARMED.store(false, Ordering::Release);
    }
    drop(plan);
    eprintln!(
        "gpu test        : destroying the device as a fold is created, before its first frame \
         ({LOSE_AT_ENV}=0)"
    );
    LOST_AT
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get_or_insert_with(Instant::now);
    device.destroy();
    let _ = contain(|| device.poll(wgpu::PollType::Poll));
}

/// After a fold has folded its `folded`-th frame: the test hook's destroy.
pub(crate) fn after_frame(device: &wgpu::Device, folded: usize) {
    if !LOSE_ARMED.load(Ordering::Relaxed) {
        return;
    }
    let mut plan = lose_plan().lock().unwrap_or_else(|e| e.into_inner());
    if plan.front() != Some(&folded) {
        return;
    }
    plan.pop_front();
    if plan.is_empty() {
        LOSE_ARMED.store(false, Ordering::Release);
    }
    drop(plan);
    eprintln!(
        "gpu test        : destroying the device after the fold's frame {folded} ({LOSE_AT_ENV})"
    );
    LOST_AT
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get_or_insert_with(Instant::now);
    device.destroy();
}

/// Destroy the process's current device, as a driver reset leaves it (for
/// tests).
#[doc(hidden)]
pub fn lose_device_for_test() {
    if let Ok(ctx) = crate::context::shared() {
        LOST_AT
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .get_or_insert_with(Instant::now);
        ctx.device.destroy();
    }
}

/// Make a validation error on the process's current, well device (a write at
/// an offset that is not a multiple of four), as a bug in this program would
/// (for tests).
#[doc(hidden)]
pub fn provoke_validation_error_for_test() {
    if let Ok(ctx) = crate::context::shared() {
        let buffer = ctx.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("validation-error-test"),
            size: 16,
            usage: wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        ctx.queue.write_buffer(&buffer, 3, &[0u8; 4]);
    }
}

/// After the lost device is let go ([`crate::reset_after_loss`]): no device
/// is current until a fresh one registers, so the flag is clear and a late
/// callback of the old one (its generation retired here) changes nothing.
///
/// `retired` is the let-go device's generation (`None`: the current one).
/// X1 second review: when a fresh device registered after the old one was
/// let go and before this call (another thread's `context::shared`, such as
/// the group checks' release thread), that device is current and keeps its
/// generation and flag; retiring it here would leave its lost callback and
/// error handler marking nothing.
pub(crate) fn forget_loss(retired: Option<u64>) {
    let retired = retired.unwrap_or_else(|| GENERATION.load(Ordering::Acquire));
    if GENERATION
        .compare_exchange(retired, retired + 1, Ordering::AcqRel, Ordering::Acquire)
        .is_err()
    {
        return;
    }
    *REASON.lock().unwrap_or_else(|e| e.into_inner()) = None;
    *LOST_AT.lock().unwrap_or_else(|e| e.into_inner()) = None;
    LOST.store(false, Ordering::Release);
}

/// Mark the current device lost (a contained wgpu panic, a test).
pub(crate) fn mark_current(reason: String) {
    mark(GENERATION.load(Ordering::Acquire), reason, false);
}

/// Why the process's current device is lost, or `None` while it is well.
pub fn device_lost() -> Option<GpuLost> {
    if !LOST.load(Ordering::Acquire) {
        return None;
    }
    let (reason, graphics_error) = REASON
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .clone()
        .unwrap_or_else(|| ("no reason recorded".to_owned(), false));
    Some(GpuLost {
        reason,
        graphics_error,
    })
}

/// `Err` with the lost device's message (naming `what` was waiting).
pub(crate) fn check(what: &str) -> Result<(), String> {
    if LOST.load(Ordering::Acquire) {
        let lost = device_lost().expect("flag set");
        Err(format!("{lost} (in {what})"))
    } else {
        Ok(())
    }
}

/// Run `f`, turning a panic inside it into `Err` with its message. The
/// panic hook prints one line instead of the default report.
pub(crate) fn contain<R>(f: impl FnOnce() -> R) -> Result<R, String> {
    let outer = CONTAINING.with(|c| c.replace(true));
    let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(f));
    CONTAINING.with(|c| c.set(outer));
    r.map_err(|payload| {
        payload
            .downcast_ref::<String>()
            .cloned()
            .or_else(|| payload.downcast_ref::<&str>().map(|s| (*s).to_owned()))
            .unwrap_or_else(|| "a panic without a message".to_owned())
    })
}

fn install_panic_filter() {
    static ONCE: Once = Once::new();
    ONCE.call_once(|| {
        let previous = std::panic::take_hook();
        std::panic::set_hook(Box::new(move |info| {
            if CONTAINING.with(Cell::get) {
                let message = info
                    .payload()
                    .downcast_ref::<String>()
                    .map(String::as_str)
                    .or_else(|| info.payload().downcast_ref::<&str>().copied())
                    .unwrap_or("");
                let first = message
                    .lines()
                    .map(str::trim)
                    .filter(|l| !l.is_empty())
                    .collect::<Vec<_>>()
                    .join(" / ");
                eprintln!(
                    "gpu device      : contained a device panic, the wait returns an error: {first}"
                );
            } else {
                previous(info);
            }
        }));
    });
}

/// Device waits in progress, by when each began: a wait that has lasted
/// long is a device (or driver) that stopped answering, which the render's
/// heartbeat must not cover (X1 review).
static WAITS: Mutex<Vec<(u64, Instant)>> = Mutex::new(Vec::new());
static WAIT_ID: AtomicU64 = AtomicU64::new(0);

struct WaitGuard(u64);

impl WaitGuard {
    fn new() -> Self {
        let id = WAIT_ID.fetch_add(1, Ordering::Relaxed);
        WAITS
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .push((id, Instant::now()));
        Self(id)
    }
}

impl Drop for WaitGuard {
    fn drop(&mut self) {
        let mut waits = WAITS.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(i) = waits.iter().position(|w| w.0 == self.0) {
            waits.swap_remove(i);
        }
    }
}

/// How long the oldest device wait still in progress has lasted, or `None`
/// when no thread waits on the device.
pub fn longest_device_wait() -> Option<Duration> {
    WAITS
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .map(|w| w.1.elapsed())
        .max()
}

/// Wait for `index` (or everything submitted) to finish, in slices of
/// [`SLICE`], checking the lost flag between them. A lost device, an error
/// nobody captured, or a wgpu panic inside the poll is `Err`; so is any
/// other poll error, named by `what`.
pub(crate) fn wait(
    device: &wgpu::Device,
    index: Option<wgpu::SubmissionIndex>,
    what: &str,
) -> Result<(), String> {
    let _waiting = WaitGuard::new();
    loop {
        check(what)?;
        let polled = contain(|| {
            device.poll(wgpu::PollType::Wait {
                submission_index: index.clone(),
                timeout: Some(SLICE),
            })
        });
        match polled {
            Ok(Ok(_)) => return check(what),
            Ok(Err(wgpu::PollError::Timeout)) => {}
            Ok(Err(e)) => {
                check(what)?;
                return Err(format!("{what}: {e:?}"));
            }
            Err(panic) => {
                mark_current(format!("wgpu panicked in its poll: {}", one_line(&panic)));
                return check(what);
            }
        }
    }
}

/// Poll without blocking (mapping callbacks, freed memory), with the same
/// containment as [`wait`].
pub(crate) fn poll_now(device: &wgpu::Device, what: &str) -> Result<(), String> {
    check(what)?;
    match contain(|| device.poll(wgpu::PollType::Poll)) {
        Ok(Ok(_)) => check(what),
        Ok(Err(e)) => {
            check(what)?;
            Err(format!("{what}: {e:?}"))
        }
        Err(panic) => {
            mark_current(format!("wgpu panicked in its poll: {}", one_line(&panic)));
            check(what)
        }
    }
}

fn one_line(text: &str) -> String {
    text.lines()
        .map(str::trim)
        .filter(|l| !l.is_empty())
        .collect::<Vec<_>>()
        .join(" / ")
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;

    #[test]
    fn a_panic_inside_contain_is_an_error_with_its_message() {
        install_panic_filter();
        let r: Result<(), String> =
            contain(|| panic!("Error in Device::poll: Parent device is lost"));
        assert_eq!(
            r.unwrap_err(),
            "Error in Device::poll: Parent device is lost"
        );
        // Nested: the outer containment survives the inner one.
        let r = contain(|| contain(|| panic!("inner")).unwrap_err());
        assert_eq!(r.unwrap(), "inner");
        assert!(!CONTAINING.with(Cell::get));
    }

    #[test]
    fn an_uncaptured_error_keeps_its_cause() {
        // wgpu 30's text for a validation error (`format_error`).
        let text =
            "Validation Error\n\nCaused by:\n  In Queue::submit\n    Parent device is invalid.\n";
        assert_eq!(
            uncaptured_reason("a device error nobody captured", text),
            "a device error nobody captured: Validation Error / Caused by: / In Queue::submit / \
             Parent device is invalid."
        );
        assert_eq!(
            uncaptured_reason("out of device memory", ""),
            "out of device memory"
        );
    }

    /// X1 review: after `reset_after_loss` the device is no longer reported
    /// lost, so the pass that follows starts on a fresh device instead of
    /// counting the old loss again (found by the STREHL_GPU_LOSE_AT=0 render:
    /// the retry was counted as a second loss and went to the CPU).
    #[test]
    fn a_reset_clears_the_loss_before_the_fresh_device_is_built() {
        let _serial = SERIAL.lock().unwrap_or_else(|e| e.into_inner());
        mark_current("the driver lost the device".into());
        assert!(device_lost().is_some());
        crate::reset_after_loss();
        assert!(device_lost().is_none(), "{:?}", device_lost());
        assert!(lost_since().is_none());
        // A callback of the old device, late, changes nothing.
        mark(GENERATION.load(Ordering::Acquire) - 1, "late".into(), false);
        assert!(device_lost().is_none());
    }

    /// X1 second review: a fresh device that registered between the old
    /// device's release and `forget_loss` stays current, so its own loss is
    /// still seen. (Before: `forget_loss` retired it too, and its callbacks
    /// marked nothing.)
    #[test]
    fn a_device_registered_during_the_reset_keeps_its_handlers() {
        let _serial = SERIAL.lock().unwrap_or_else(|e| e.into_inner());
        let old = GENERATION.load(Ordering::Acquire);
        mark(old, "the driver lost the device".into(), false);
        assert!(device_lost().is_some());
        // Another thread builds the fresh device first (what `register`
        // does to the process-wide state).
        let fresh = GENERATION.fetch_add(1, Ordering::AcqRel) + 1;
        *REASON.lock().unwrap() = None;
        *LOST_AT.lock().unwrap() = None;
        LOST.store(false, Ordering::Release);
        // Then the reset that let the old device go retires it.
        forget_loss(Some(old));
        assert_eq!(GENERATION.load(Ordering::Acquire), fresh);
        mark(fresh, "the fresh device was lost".into(), false);
        assert_eq!(
            device_lost().map(|l| l.reason).as_deref(),
            Some("the fresh device was lost"),
            "the fresh device's loss is seen"
        );
        // Without a newer device, the retired generation is the current one.
        forget_loss(Some(fresh));
        assert!(device_lost().is_none());
        mark(fresh, "late".into(), false);
        assert!(device_lost().is_none());
    }

    /// The tests that move the process-wide flag run one at a time.
    pub(crate) static SERIAL: Mutex<()> = Mutex::new(());

    #[test]
    fn only_the_current_generation_marks_the_flag() {
        let _serial = SERIAL.lock().unwrap_or_else(|e| e.into_inner());
        // The flag is process-wide; this test owns it (no device here).
        let generation = GENERATION.fetch_add(1, Ordering::AcqRel) + 1;
        *REASON.lock().unwrap() = None;
        LOST.store(false, Ordering::Release);
        mark(generation - 1, "an older device".into(), false);
        assert!(device_lost().is_none());
        assert!(check("a wait").is_ok());
        mark(generation, "the driver lost the device".into(), false);
        mark(generation, "a second reason is not kept".into(), true);
        let lost = device_lost().expect("marked");
        assert_eq!(lost.reason, "the driver lost the device");
        assert!(
            !lost.graphics_error,
            "the first reason's kind is kept with it"
        );
        let e = check("the probe read-back").unwrap_err();
        assert_eq!(
            e,
            "GPU device lost: the driver lost the device (in the probe read-back)"
        );
        assert!(e.starts_with(LOST_PREFIX));
        // A later device starts well.
        GENERATION.fetch_add(1, Ordering::AcqRel);
        *REASON.lock().unwrap() = None;
        LOST.store(false, Ordering::Release);
        assert!(device_lost().is_none());
    }
}

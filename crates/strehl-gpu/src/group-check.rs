//! The four-shot group check on the device (round-2 performance plan stage
//! Q13): `strehl_core::pixel_shift`'s member registration and green witness,
//! operand for operand (`group-check.wgsl`), on the process's shared device.
//!
//! Only the sums run on the device. Every f64 sum is formed by one
//! invocation in the CPU's order, from zero; the host finishes them with
//! the CPU's own code: the per-row normal equations through
//! [`pixel_shift::normal_from_rows`] and [`pixel_shift::fit_with`] (the
//! Gauss-Newton loop reads back each step's equations), the witness's tile
//! rows through [`pixel_shift::witness_from_tile_rows`]. So a measurement is
//! bit for bit the CPU's when the device's arithmetic is IEEE: float results
//! are decorated NoContraction and denormals preserved (`strict`), and f64
//! division is the device's own, which [`self_test`] compares with the CPU's
//! on a synthetic group before the device is used.
//!
//! MEASURED before this (2026-11-18, `experiments/a7cr-stacking-performance-2026-11-18`):
//! a group cost about 1.3 core-seconds on a decoder thread (reference
//! integral 119 ms, three fits 590 ms, witness 628 ms).
use std::sync::{Condvar, Mutex, OnceLock};

use strehl_core::noise::PlaneNoise;
use strehl_core::pixel_shift::{
    self, CLIP_FRACTION, Fit, MemberView, ReferencePlan, Witness, WitnessTileRow,
};

use crate::{context, strict};

const SHADER: &str = include_str!("group-check.wgsl");

/// Entry points and their workgroup sizes.
const ENTRIES: [(&str, u32); 6] = [
    ("int_rows", 32),
    ("int_cols", 32),
    ("ref_terms", 32),
    ("normal", 32),
    ("wit_tiles", 32),
    ("wit_pairs", 256),
];
const INT_ROWS: usize = 0;
const INT_COLS: usize = 1;
const REF_TERMS: usize = 2;
const NORMAL: usize = 3;
const WIT_TILES: usize = 4;
const WIT_PAIRS: usize = 5;

/// Groups checked on the device at once; a decoder finding none free waits.
/// Each holds four members (about 0.5 GB at 61 MP) and two integrals and the
/// reference terms (about 0.35 GB).
const SLOTS: usize = 2;

/// `STREHL_GROUP_CHECK_PROFILE=1`: each device group check prints when its
/// steps ended (slot and upload, reference, each member, witness).
pub const PROFILE_ENV: &str = "STREHL_GROUP_CHECK_PROFILE";

/// Words of the uniform block (`P` in the shader).
const UNIFORM_WORDS: usize = 96;

struct Pipelines {
    bgl: wgpu::BindGroupLayout,
    pipelines: Vec<wgpu::ComputePipeline>,
}

/// The pipelines of the device `generation` (X1: a fresh device after a
/// loss builds its own; the lost device's set is leaked, one per loss).
fn pipelines(device: &wgpu::Device, generation: u64) -> Result<&'static Pipelines, String> {
    static PIPELINES: Mutex<Option<(u64, &'static Pipelines)>> = Mutex::new(None);
    let mut slot = PIPELINES.lock().unwrap_or_else(|e| e.into_inner());
    if let Some((g, p)) = *slot
        && g == generation
    {
        return Ok(p);
    }
    let (words, _) = strict::compile(SHADER)?;
    let entry = |binding, ty| wgpu::BindGroupLayoutEntry {
        binding,
        visibility: wgpu::ShaderStages::COMPUTE,
        ty: wgpu::BindingType::Buffer {
            ty,
            has_dynamic_offset: false,
            min_binding_size: None,
        },
        count: None,
    };
    let bgl = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
        label: Some("group-check-layout"),
        entries: &[
            entry(0, wgpu::BufferBindingType::Uniform),
            entry(1, wgpu::BufferBindingType::Storage { read_only: true }),
            entry(2, wgpu::BufferBindingType::Storage { read_only: false }),
            entry(3, wgpu::BufferBindingType::Storage { read_only: false }),
            entry(4, wgpu::BufferBindingType::Storage { read_only: false }),
        ],
    });
    let layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
        label: Some("group-check-pipeline-layout"),
        bind_group_layouts: &[Some(&bgl)],
        immediate_size: 0,
    });
    // SAFETY: this crate's own shader, validated by naga and altered only by
    // added NoContraction and DenormPreserve decorations (`strict`).
    let module = unsafe {
        device.create_shader_module_passthrough(wgpu::ShaderModuleDescriptorPassthrough {
            label: Some("strehl-group-check"),
            spirv: Some(std::borrow::Cow::Borrowed(&words)),
            entry_points: std::borrow::Cow::Owned(
                ENTRIES
                    .iter()
                    .map(|(name, size)| wgpu::PassthroughShaderEntryPoint {
                        name: std::borrow::Cow::Borrowed(*name),
                        workgroup_size: (*size, 1, 1),
                    })
                    .collect(),
            ),
            ..Default::default()
        })
    };
    let pipelines = ENTRIES
        .iter()
        .map(|(name, _)| {
            device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
                label: Some(name),
                layout: Some(&layout),
                module: &module,
                entry_point: Some(name),
                compilation_options: Default::default(),
                cache: None,
            })
        })
        .collect();
    let p: &'static Pipelines = Box::leak(Box::new(Pipelines { bgl, pipelines }));
    *slot = Some((generation, p));
    Ok(p)
}

/// One group's device memory, reused by later groups (grown when a group
/// needs more).
#[derive(Default)]
struct Slot {
    raw: Option<wgpu::Buffer>,
    ints: Option<wgpu::Buffer>,
    terms: Option<wgpu::Buffer>,
    out: Option<wgpu::Buffer>,
    readback: Option<wgpu::Buffer>,
    uniform: Option<wgpu::Buffer>,
    bind: Option<wgpu::BindGroup>,
    /// The members' samples on their way: a host-visible buffer, mapped for
    /// writing whenever it is idle, copied into `raw` by the first submission.
    stage: Option<wgpu::Buffer>,
    /// The last copy out of `stage`, after which it is re-mapped.
    stage_copy: Option<wgpu::SubmissionIndex>,
    stage_mapped: std::sync::Arc<std::sync::atomic::AtomicU8>,
    /// [`crate::lost::emptied`] when that re-map was asked for.
    stage_asked: u64,
}

struct Pool {
    free: Vec<Slot>,
    made: usize,
    /// When a slot was last given back.
    last_given: Option<std::time::Instant>,
    /// Whether the thread that lets idle slots go is running.
    reaper: bool,
}

static POOL: Mutex<Pool> = Mutex::new(Pool {
    free: Vec::new(),
    made: 0,
    last_given: None,
    reaper: false,
});
static FREED: Condvar = Condvar::new();
/// Milliseconds without a check after which the slots are let go. Review
/// 2026-12-07 section 3: the two slots (about 1.1 GB each at 61 MP) were
/// held for the rest of the process. A render lets them go when its checks
/// end ([`release_slots`]); this bounds every other holder. Not shorter: a
/// render's preview and main pass check groups up to about 18 s apart
/// (MEASURED, butterfly, verifying, a busy host), and a slot built again
/// costs its allocation (though no number: every buffer is written before
/// it is read).
static IDLE_MS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(60_000);

/// A mapping's outcome as its callback reports it.
pub(crate) const PENDING: u8 = 0;
pub(crate) const MAPPED: u8 = 1;
pub(crate) const FAILED: u8 = 2;

/// The outcome of a mapping whose submission has been waited for. The
/// mapping is then done, but its callback may still be running on another
/// thread whose poll took it (two slots poll one device): wait for it,
/// polling, at most two seconds. MEASURED on the butterfly before this
/// wait: a read-back found its callback not yet run, and the stack went to
/// the CPU after 87 of 199 groups.
///
/// `asked` is [`crate::lost::emptied`] when the mapping was asked for. A poll
/// that wgpu stopped since then may have taken the callback along, which then
/// never comes: the device is marked lost, and the pass runs again on a fresh one.
pub(crate) fn settled(
    device: &wgpu::Device,
    state: &std::sync::atomic::AtomicU8,
    asked: u64,
) -> u8 {
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(2);
    loop {
        let s = state.load(std::sync::atomic::Ordering::Acquire);
        if s != PENDING {
            return s;
        }
        if std::time::Instant::now() >= deadline {
            if crate::lost::emptied() == asked {
                return s;
            }
            crate::lost::mark_current(
                "a mapping's callback never ran: wgpu stopped a poll as the queue emptied".into(),
            );
            return FAILED;
        }
        // X1: a lost device ends the wait at once.
        if crate::lost::poll_now(device, "a mapping").is_err() {
            return FAILED;
        }
        std::thread::sleep(std::time::Duration::from_micros(100));
    }
}

/// A device fault a test injects ([`with_fault`]).
#[doc(hidden)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Fault {
    None,
    /// The read-back buffer's mapping reports failure (a lost device).
    ReadBack,
    /// The upload buffer's re-mapping after its copy reports failure.
    UploadRemap,
    /// The read-back's callback goes unrun with a poll that wgpu stopped.
    ReadBackUntold,
    /// The upload buffer's callback goes so.
    UploadUntold,
}

thread_local! {
    static FAULT: std::cell::Cell<Fault> = const { std::cell::Cell::new(Fault::None) };
}

/// Run `f` with `fault` injected into this thread's device group checks.
#[doc(hidden)]
pub fn with_fault<R>(fault: Fault, f: impl FnOnce() -> R) -> R {
    FAULT.with(|c| c.set(fault));
    let r = f();
    FAULT.with(|c| c.set(Fault::None));
    r
}

/// Slots made and not yet let go (each up to about 1.1 GB at 61 MP).
#[doc(hidden)]
pub fn slots_held() -> usize {
    POOL.lock().unwrap_or_else(|e| e.into_inner()).made
}

/// The idle time after which the slots are let go (60 s unless set).
#[doc(hidden)]
pub fn set_idle_release(idle: std::time::Duration) {
    IDLE_MS.store(
        u64::try_from(idle.as_millis()).unwrap_or(u64::MAX),
        std::sync::atomic::Ordering::Relaxed,
    );
}

/// Destroy the process's shared device, as a driver reset leaves it.
#[doc(hidden)]
pub fn lose_device_for_test() {
    crate::lost::lose_device_for_test();
}

fn take_slot() -> Slot {
    let mut pool = POOL.lock().unwrap_or_else(|e| e.into_inner());
    loop {
        if let Some(s) = pool.free.pop() {
            return s;
        }
        if pool.made < SLOTS {
            pool.made += 1;
            return Slot::default();
        }
        pool = FREED.wait(pool).unwrap_or_else(|e| e.into_inner());
    }
}

fn give_slot(slot: Slot) {
    let mut pool = POOL.lock().unwrap_or_else(|e| e.into_inner());
    pool.free.push(slot);
    pool.last_given = Some(std::time::Instant::now());
    if !pool.reaper {
        let spawned = std::thread::Builder::new()
            .name("strehl-group-check-release".into())
            .spawn(release_idle_slots);
        pool.reaper = spawned.is_ok();
    }
    drop(pool);
    FREED.notify_one();
}

/// Let go every slot no check holds now: for a render whose group checks
/// have ended. A later check builds its slot again. The number let go.
pub fn release_slots() -> usize {
    let t = std::time::Instant::now();
    let mut pool = POOL.lock().unwrap_or_else(|e| e.into_inner());
    let slots = take_free(&mut pool);
    drop(pool);
    let n = let_go(slots);
    if n > 0 && std::env::var_os(PROFILE_ENV).is_some() {
        eprintln!(
            "group check device: {n} slot(s) let go in {:.2} ms, the render's checks ended",
            t.elapsed().as_secs_f64() * 1e3
        );
    }
    n
}

/// The pool's free slots, no longer counted as made.
fn take_free(pool: &mut Pool) -> Vec<Slot> {
    let slots = std::mem::take(&mut pool.free);
    pool.made -= slots.len();
    slots
}

/// Drop `slots` (outside the pool's lock); the device frees them at its next
/// maintenance, asked for here. The number dropped.
fn let_go(slots: Vec<Slot>) -> usize {
    let n = slots.len();
    drop(slots);
    if n > 0
        && let Ok(ctx) = context::shared()
    {
        let _ = crate::lost::poll_now(&ctx.device, "group check release");
    }
    n
}

/// Let every slot go once all are free and none has been given back for
/// the idle time; then end (the next slot given back starts it again).
fn release_idle_slots() {
    loop {
        let idle =
            std::time::Duration::from_millis(IDLE_MS.load(std::sync::atomic::Ordering::Relaxed));
        let mut pool = POOL.lock().unwrap_or_else(|e| e.into_inner());
        let since = pool.last_given.map_or(idle, |t| t.elapsed());
        if pool.made == 0 {
            pool.reaper = false;
            return;
        }
        if pool.free.len() == pool.made && since >= idle {
            let slots = take_free(&mut pool);
            pool.reaper = false;
            drop(pool);
            let n = let_go(slots);
            if std::env::var_os(PROFILE_ENV).is_some() {
                eprintln!(
                    "group check device: {n} idle slot(s) let go after {:.1} s",
                    since.as_secs_f64()
                );
            }
            return;
        }
        drop(pool);
        // At most a second at a time, so a changed idle time takes effect.
        std::thread::sleep(idle.saturating_sub(since).clamp(
            std::time::Duration::from_millis(50),
            std::time::Duration::from_secs(1),
        ));
    }
}

/// A buffer of at least `bytes` in `slot`, kept if large enough.
fn ensure(
    device: &wgpu::Device,
    buf: &mut Option<wgpu::Buffer>,
    bytes: u64,
    usage: wgpu::BufferUsages,
    label: &str,
    grown: &mut bool,
) {
    if buf.as_ref().is_some_and(|b| b.size() >= bytes) {
        return;
    }
    *buf = Some(device.create_buffer(&wgpu::BufferDescriptor {
        label: Some(label),
        size: bytes.max(8).next_multiple_of(8),
        usage,
        mapped_at_creation: false,
    }));
    *grown = true;
}

/// A group on the device: its members uploaded, its slot held until drop.
struct Session {
    ctx: context::Context,
    pipes: &'static Pipelines,
    slot: Option<Slot>,
    uniform: [u32; UNIFORM_WORDS],
    /// Element of the member integral in `ints`.
    member_int: u32,
    ny: usize,
    tiles: [usize; 2],
    /// Bytes of `stage` the next submission copies into `raw` first.
    upload: u64,
    /// The registration's gain-term form (lane qf-gate, Q13): the normal
    /// equations' rows carry `pixel_shift::GAIN_ROW` sums, not nine.
    gain: bool,
}

impl Drop for Session {
    fn drop(&mut self) {
        if let Some(s) = self.slot.take() {
            give_slot(s);
        }
    }
}

/// Everything about a group's size that sizes its buffers.
struct Shape {
    raw_words: u64,
    bases: [u32; 4],
    int_len: u64,
    nx: usize,
    ny: usize,
    tiles: [usize; 2],
}

fn shape(m: &[MemberView<'_>; 4], plan: &ReferencePlan, step: usize, tile: usize) -> Option<Shape> {
    let mut bases = [0u32; 4];
    let mut at = 0u64;
    for (k, v) in m.iter().enumerate() {
        let len = (v.stride * v.buffer_height) as u64;
        if v.data.len() < len as usize {
            return None;
        }
        bases[k] = u32::try_from(at).ok()?;
        at += len.next_multiple_of(4);
    }
    let int_len = (plan.iw as u64 + 1) * (plan.ih as u64 + 1);
    let (w, h) = (m[0].active[2], m[0].active[3]);
    Some(Shape {
        raw_words: at / 2,
        bases,
        int_len,
        nx: (plan.roi[2].max(0) as usize).div_ceil(step),
        ny: (plan.roi[3].max(0) as usize).div_ceil(step),
        tiles: [w.div_ceil(tile), h.div_ceil(tile)],
    })
}

impl Session {
    /// Take a slot, size it for `m` and upload the four members.
    fn begin(
        m: &[MemberView<'_>; 4],
        plan: &ReferencePlan,
        step: usize,
        tile: usize,
        control: u32,
        gain: bool,
    ) -> Result<Self, String> {
        let s = shape(m, plan, step, tile).ok_or("group check: member buffers do not fit")?;
        if s.nx == 0 || s.ny == 0 || s.tiles[0] == 0 || s.tiles[1] == 0 {
            return Err("group check: nothing to register".into());
        }
        let ctx = context::shared()?;
        let pipes = pipelines(&ctx.device, ctx.generation)?;
        let binding = ctx
            .limits
            .max_storage_buffer_binding_size
            .min(ctx.limits.max_buffer_size);
        let raw_bytes = s.raw_words * 4;
        let int_bytes = 2 * s.int_len * 8;
        let gain_rows = if gain { 3 * s.ny } else { 0 };
        let terms_bytes = (3 * s.nx * s.ny + 5 * s.ny + gain_rows) as u64 * 8;
        let row = if gain { pixel_shift::GAIN_ROW } else { 9 };
        let out_len = (row * s.ny).max(18 * s.tiles[0] * s.tiles[1] + 40 * s.tiles[1]);
        let out_bytes = out_len as u64 * 8;
        if [raw_bytes, int_bytes, terms_bytes, out_bytes]
            .iter()
            .any(|b| *b > binding)
            || s.int_len * 2 > u64::from(u32::MAX)
            || 3 * (s.nx * s.ny) as u64 > u64::from(u32::MAX)
        {
            return Err("group check: a buffer is above the device's binding limit".into());
        }
        let mut session = Session {
            ctx,
            pipes,
            slot: Some(take_slot()),
            uniform: [0; UNIFORM_WORDS],
            member_int: s.int_len as u32,
            ny: s.ny,
            tiles: s.tiles,
            upload: 0,
            gain,
        };
        let device = session.ctx.device.clone();
        let slot = session.slot.as_mut().expect("held");
        let scope = device.push_error_scope(wgpu::ErrorFilter::OutOfMemory);
        let mut grown = false;
        use wgpu::BufferUsages as U;
        ensure(
            &device,
            &mut slot.raw,
            raw_bytes,
            U::STORAGE | U::COPY_DST,
            "group-check-raw",
            &mut grown,
        );
        ensure(
            &device,
            &mut slot.ints,
            int_bytes,
            U::STORAGE,
            "group-check-ints",
            &mut grown,
        );
        ensure(
            &device,
            &mut slot.terms,
            terms_bytes,
            U::STORAGE,
            "group-check-terms",
            &mut grown,
        );
        ensure(
            &device,
            &mut slot.out,
            out_bytes,
            U::STORAGE | U::COPY_SRC,
            "group-check-out",
            &mut grown,
        );
        ensure(
            &device,
            &mut slot.readback,
            out_bytes,
            U::MAP_READ | U::COPY_DST,
            "group-check-readback",
            &mut grown,
        );
        ensure(
            &device,
            &mut slot.uniform,
            UNIFORM_WORDS as u64 * 4,
            U::UNIFORM | U::COPY_DST,
            "group-check-params",
            &mut grown,
        );
        if slot.stage.as_ref().is_none_or(|b| b.size() < raw_bytes) {
            slot.stage = Some(device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("group-check-upload"),
                size: raw_bytes.next_multiple_of(8),
                usage: U::MAP_WRITE | U::COPY_SRC,
                mapped_at_creation: true,
            }));
            slot.stage_copy = None;
            slot.stage_mapped = std::sync::Arc::new(std::sync::atomic::AtomicU8::new(MAPPED));
        }
        if let Some(e) = pollster::block_on(scope.pop()) {
            // Nothing kept: a later group tries again from nothing.
            *slot = Slot::default();
            return Err(format!("group check: device memory: {e}"));
        }
        if grown || slot.bind.is_none() {
            slot.bind = Some(device.create_bind_group(&wgpu::BindGroupDescriptor {
                label: Some("group-check-bind"),
                layout: &session.pipes.bgl,
                entries: &[
                    wgpu::BindGroupEntry {
                        binding: 0,
                        resource: whole(&slot.uniform),
                    },
                    wgpu::BindGroupEntry {
                        binding: 1,
                        resource: whole(&slot.raw),
                    },
                    wgpu::BindGroupEntry {
                        binding: 2,
                        resource: whole(&slot.ints),
                    },
                    wgpu::BindGroupEntry {
                        binding: 3,
                        resource: whole(&slot.terms),
                    },
                    wgpu::BindGroupEntry {
                        binding: 4,
                        resource: whole(&slot.out),
                    },
                ],
            }));
        }
        // The members' samples into the upload buffer, once its last copy is
        // done and it is mapped again; the first submission copies them.
        if let Some(index) = slot.stage_copy.take()
            && let Err(e) = crate::lost::wait(&device, Some(index), "group check upload wait")
        {
            *slot = Slot::default();
            return Err(e);
        }
        if settled(&device, &slot.stage_mapped, slot.stage_asked) != MAPPED {
            *slot = Slot::default();
            crate::lost::check("group check upload")?;
            return Err("group check: the upload buffer was not re-mapped".into());
        }
        if let Err(e) = fill_stage(slot.stage.as_ref().expect("made"), m, &s.bases) {
            *slot = Slot::default();
            return Err(e);
        }
        slot.stage_mapped
            .store(PENDING, std::sync::atomic::Ordering::Release);
        slot.stage.as_ref().expect("made").unmap();
        session.upload = raw_bytes;
        // The uniform's fixed part.
        let u = &mut session.uniform;
        for (k, v) in m.iter().enumerate() {
            u[4 * k..4 * k + 4].copy_from_slice(&[
                v.stride as u32,
                v.buffer_height as u32,
                v.active[0] as u32,
                v.active[1] as u32,
            ]);
            u[16 + 4 * k] = s.bases[k];
            u[16 + 4 * k + 1] = v.black.to_bits();
            u[16 + 4 * k + 2] = (CLIP_FRACTION * (v.white - v.black)).to_bits();
        }
        u[64..68].copy_from_slice(&[
            plan.x0 as i32 as u32,
            plan.y0 as i32 as u32,
            plan.iw as u32,
            plan.ih as u32,
        ]);
        u[68..72].copy_from_slice(&[
            plan.roi[0] as i32 as u32,
            plan.roi[1] as i32 as u32,
            s.nx as u32,
            s.ny as u32,
        ]);
        u[72] = step as u32;
        u[78] = m[0].active[2] as u32;
        u[79] = m[0].active[3] as u32;
        u[80..84].copy_from_slice(&[tile as u32, s.tiles[0] as u32, s.tiles[1] as u32, control]);
        u[84..87].copy_from_slice(&plan.bal.map(f32::to_bits));
        u[92] = u32::from(gain);
        Ok(session)
    }

    /// Run `steps` (entry, invocations) in one submission with the current
    /// uniform; read back `read` f64 of `out` when asked. On a device
    /// failure nothing of the slot is kept (its buffers may be lost or left
    /// mapped): a later group starts it again from nothing.
    fn run(&mut self, steps: &[(usize, usize)], read: usize) -> Result<Vec<f64>, String> {
        let r = self.submit(steps, read);
        if r.is_err()
            && let Some(slot) = self.slot.as_mut()
        {
            *slot = Slot::default();
        }
        r
    }

    fn submit(&mut self, steps: &[(usize, usize)], read: usize) -> Result<Vec<f64>, String> {
        let slot = self.slot.as_ref().expect("held");
        let (device, queue) = (&self.ctx.device, &self.ctx.queue);
        queue.write_buffer(
            slot.uniform.as_ref().expect("ensured"),
            0,
            bytemuck::cast_slice(&self.uniform),
        );
        let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("group-check"),
        });
        let upload = std::mem::take(&mut self.upload);
        if upload > 0 {
            encoder.copy_buffer_to_buffer(
                slot.stage.as_ref().expect("made"),
                0,
                slot.raw.as_ref().expect("ensured"),
                0,
                upload,
            );
        }
        for &(entry, invocations) in steps {
            // Each step reads what the one before wrote: a pass apiece.
            let mut pass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor {
                label: Some(ENTRIES[entry].0),
                timestamp_writes: None,
            });
            pass.set_pipeline(&self.pipes.pipelines[entry]);
            pass.set_bind_group(0, slot.bind.as_ref(), &[]);
            let groups = (invocations as u32).div_ceil(ENTRIES[entry].1).max(1);
            let gx = groups.min(65_535);
            pass.dispatch_workgroups(gx, groups.div_ceil(gx), 1);
        }
        let bytes = read as u64 * 8;
        let readback = slot.readback.as_ref().expect("ensured");
        if read > 0 {
            encoder.copy_buffer_to_buffer(
                slot.out.as_ref().expect("ensured"),
                0,
                readback,
                0,
                bytes,
            );
        }
        let index = queue.submit([encoder.finish()]);
        let fault = FAULT.with(std::cell::Cell::get);
        if upload > 0 {
            let slot = self.slot.as_mut().expect("held");
            let mapped = slot.stage_mapped.clone();
            slot.stage_asked = crate::lost::emptied();
            // A failed re-map (a lost device) is recorded; the next group's
            // [`Session::begin`] finds it so and starts again.
            slot.stage.as_ref().expect("made").slice(..).map_async(
                wgpu::MapMode::Write,
                move |r| {
                    if fault == Fault::UploadUntold {
                        return crate::lost::note_emptied();
                    }
                    let ok = r.is_ok() && fault != Fault::UploadRemap;
                    mapped.store(
                        if ok { MAPPED } else { FAILED },
                        std::sync::atomic::Ordering::Release,
                    );
                },
            );
            slot.stage_copy = Some(index.clone());
        }
        let slot = self.slot.as_ref().expect("held");
        let readback = slot.readback.as_ref().expect("ensured");
        if read == 0 {
            return Ok(Vec::new());
        }
        let state = std::sync::Arc::new(std::sync::atomic::AtomicU8::new(PENDING));
        let told = state.clone();
        let asked = crate::lost::emptied();
        readback
            .slice(..bytes)
            .map_async(wgpu::MapMode::Read, move |r| {
                if fault == Fault::ReadBackUntold {
                    return crate::lost::note_emptied();
                }
                let ok = r.is_ok() && fault != Fault::ReadBack;
                told.store(
                    if ok { MAPPED } else { FAILED },
                    std::sync::atomic::Ordering::Release,
                );
            });
        crate::lost::wait(device, Some(index), "group check wait")?;
        let word = settled(device, &state, asked);
        crate::lost::check("group check read-back")?;
        match word {
            MAPPED => {}
            FAILED => return Err("group check read-back: the device could not map it".into()),
            _ => return Err("group check read-back: the device never mapped it".into()),
        }
        let values = {
            let view = readback
                .slice(..bytes)
                .get_mapped_range()
                .map_err(|e| format!("group check read-back: {e:?}"))?;
            bytemuck::cast_slice::<u8, f64>(&view).to_vec()
        };
        readback.unmap();
        Ok(values)
    }

    /// The reference's integral (member 1) and its terms.
    fn reference(&mut self) -> Result<(), String> {
        let u = &mut self.uniform;
        u[73] = 0; // the integral built: the reference's
        u[74] = 0; // from member 1
        u[75] = 0; // the reference integral read by the terms
        let (iw, ih, ny) = (u[66] as usize, u[67] as usize, self.ny);
        self.run(
            &[(INT_ROWS, ih + 1), (INT_COLS, iw + 1), (REF_TERMS, ny)],
            0,
        )
        .map(|_| ())
    }

    /// Member `k`'s integral, then its normal equations at `(0, 0)`.
    fn member(&mut self, k: usize) -> Result<[f64; 9], String> {
        let u = &mut self.uniform;
        u[73] = self.member_int;
        u[74] = k as u32;
        u[76] = 0;
        u[77] = 0;
        let (iw, ih, ny) = (u[66] as usize, u[67] as usize, self.ny);
        let rows = self.run(
            &[(INT_ROWS, ih + 1), (INT_COLS, iw + 1), (NORMAL, ny)],
            self.row() * ny,
        )?;
        Ok(self.finish(&rows))
    }

    /// The current member's normal equations at read offset `o`.
    fn normal(&mut self, o: (isize, isize)) -> Result<[f64; 9], String> {
        self.uniform[76] = o.0 as i32 as u32;
        self.uniform[77] = o.1 as i32 as u32;
        let ny = self.ny;
        let rows = self.run(&[(NORMAL, ny)], self.row() * ny)?;
        Ok(self.finish(&rows))
    }

    /// Sums a row of positions carries in this session's form.
    fn row(&self) -> usize {
        if self.gain { pixel_shift::GAIN_ROW } else { 9 }
    }

    /// The normal equations from the device's per-row sums, finished by the
    /// CPU's own code (in the gain-term form, `pixel_shift::gain_normal`).
    fn finish(&self, rows: &[f64]) -> [f64; 9] {
        if self.gain {
            let rows = rows
                .as_chunks::<{ pixel_shift::GAIN_ROW }>()
                .0
                .iter()
                .copied();
            pixel_shift::gain_normal(pixel_shift::normal_from_rows(rows))
        } else {
            pixel_shift::normal_from_rows(rows_of(rows))
        }
    }

    /// The witness's tile rows.
    fn witness(
        &mut self,
        offsets: &[(isize, isize); 4],
        gains: &[f64; 4],
        noise: &PlaneNoise,
    ) -> Result<Vec<WitnessTileRow>, String> {
        let (inv, table) = pixel_shift::witness_inputs(offsets, gains);
        let u = &mut self.uniform;
        for k in 0..4 {
            u[16 + 4 * k + 3] = inv[k].to_bits();
            u[32 + 4 * k] = offsets[k].0 as i32 as u32;
            u[32 + 4 * k + 1] = offsets[k].1 as i32 as u32;
        }
        for (p, sm) in table.iter().enumerate() {
            let (a, b) = (sm[1], sm[2]);
            let ivar = inv[a] * inv[a] + inv[b] * inv[b];
            u[48 + 4 * p..48 + 4 * p + 4].copy_from_slice(&[a as u32, b as u32, ivar.to_bits(), 0]);
        }
        // `PlaneNoise::variance`'s two factors, as it forms them.
        let read_dn = noise.read_noise_e * noise.gain_dn_per_e;
        u[88] = noise.gain_dn_per_e.to_bits();
        u[89] = (read_dn * read_dn).to_bits();
        let [tx, ty] = self.tiles;
        let n = tx * ty;
        let v = self.run(
            &[(WIT_TILES, n), (WIT_PAIRS, 2 * ty * 256)],
            18 * n + 40 * ty,
        )?;
        let pairs = &v[18 * n..];
        Ok((0..ty)
            .map(|row| {
                let tiles = &v[18 * row * tx..18 * (row + 1) * tx];
                let mut pair = [[[0f64; 5]; 2]; 4];
                for half in 0..2 {
                    let a = &pairs[20 * (2 * row + half)..20 * (2 * row + half + 1)];
                    for qy in 0..2 {
                        for (class, sums) in pair[half + 2 * qy].iter_mut().enumerate() {
                            let at = 10 * qy + 5 * class;
                            sums.copy_from_slice(&a[at..at + 5]);
                        }
                    }
                }
                WitnessTileRow {
                    z2: tiles.chunks(18).map(|t| t[0]).collect(),
                    n: tiles.chunks(18).map(|t| t[1] as u64).collect(),
                    pair,
                    local: tiles
                        .chunks(18)
                        .map(|t| {
                            let mut l = [[0f64; 8]; 2];
                            l[0].copy_from_slice(&t[2..10]);
                            l[1].copy_from_slice(&t[10..18]);
                            l
                        })
                        .collect(),
                }
            })
            .collect())
    }
}

/// Copy the four members' samples into the mapped upload buffer at `bases`
/// (u16 elements), each region zero-padded to whole 8-byte words, in pieces
/// on a few threads: the copy is write-only memory traffic, about 0.5 GB a
/// group at 61 MP.
fn fill_stage(
    stage: &wgpu::Buffer,
    m: &[MemberView<'_>; 4],
    bases: &[u32; 4],
) -> Result<(), String> {
    const PIECE: usize = 1 << 22;
    let mut jobs: Vec<(usize, usize, usize)> = Vec::new();
    for (k, v) in m.iter().enumerate() {
        let bytes = (v.stride * v.buffer_height).next_multiple_of(4) * 2;
        jobs.extend(
            (0..bytes.div_ceil(PIECE)).map(|i| (k, i * PIECE, ((i + 1) * PIECE).min(bytes))),
        );
    }
    let next = std::sync::atomic::AtomicUsize::new(0);
    let failed: Mutex<Option<String>> = Mutex::new(None);
    let work = || {
        loop {
            let j = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            let Some(&(k, at, end)) = jobs.get(j) else {
                break;
            };
            let v = &m[k];
            let src: &[u8] = bytemuck::cast_slice(&v.data[..v.stride * v.buffer_height]);
            let base = u64::from(bases[k]) * 2;
            // A lost device destroys the buffer under its mapping.
            let mut view = match stage
                .slice(base + at as u64..base + end as u64)
                .get_mapped_range_mut()
            {
                Ok(view) => view,
                Err(e) => {
                    let mut f = failed.lock().unwrap_or_else(|e| e.into_inner());
                    f.get_or_insert(format!("group check upload: {e:?}"));
                    next.store(jobs.len(), std::sync::atomic::Ordering::Relaxed);
                    break;
                }
            };
            let have = src.len().saturating_sub(at).min(end - at);
            view.slice(..have).copy_from_slice(&src[at..at + have]);
            if have < end - at {
                view.slice(have..)
                    .copy_from_slice(&vec![0u8; end - at - have]);
            }
        }
    };
    std::thread::scope(|s| {
        for _ in 0..3 {
            s.spawn(work);
        }
        work();
    });
    match failed.into_inner().unwrap_or_else(|e| e.into_inner()) {
        Some(e) => Err(e),
        None => Ok(()),
    }
}

/// The whole of an ensured buffer, as a binding.
fn whole(buf: &Option<wgpu::Buffer>) -> wgpu::BindingResource<'_> {
    buf.as_ref().expect("ensured").as_entire_binding()
}

fn rows_of(v: &[f64]) -> impl Iterator<Item = [f64; 9]> + '_ {
    v.as_chunks::<9>().0.iter().copied()
}

/// A group check measured on the device: members 2-4's fits against member
/// 1 and, when their offsets cover the four CFA parities, the witness
/// without its photon-transfer bins.
#[derive(Clone, Debug)]
pub struct DeviceGroupCheck {
    pub fits: [Fit; 3],
    pub witness: Option<Witness>,
}

/// The group check of `members` on the device, bit for bit as on the CPU:
/// `pixel_shift::Reference::new(&members[0], search)` registering members
/// 2-4 at `step`, then, when the offsets cover the lattice,
/// `pixel_shift::witness_without_ptc` with the gains of the fits, `noise`'s
/// variance and tiles of `tile`. `Err` when there is no device, the group
/// does not fit it, or [`self_test`] has failed on it.
pub fn group_check(
    members: &[MemberView<'_>; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
) -> Result<DeviceGroupCheck, String> {
    self_test()?;
    group_check_with_control(members, search, step, tile, noise, 0)
}

/// [`group_check`] with the members fitted with the gain term when
/// `gain_term` (lane qf-gate, Q13: `pixel_shift::Reference::with_gain_term`,
/// bit for bit as [`cpu_group_check_gain`]); `false` is [`group_check`].
/// With it on, [`self_test_gain`] runs first as well.
pub fn group_check_gain_term(
    members: &[MemberView<'_>; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
    gain_term: bool,
) -> Result<DeviceGroupCheck, String> {
    if !gain_term {
        return group_check(members, search, step, tile, noise);
    }
    self_test()?;
    self_test_gain()?;
    group_check_with_control_gain(members, search, step, tile, noise, 0, true)
}

/// The witness alone of `members` at given `offsets` and `gains`, on the
/// device, bit for bit as `pixel_shift::witness_without_ptc` with `noise`'s
/// variance and tiles of `tile`: for a group whose positions were measured
/// elsewhere (lane gate-windows: the witness at the windows' offsets). The
/// same kernels as [`group_check`]'s witness. `Err` when there is no device,
/// the group does not fit it, the offsets miss a parity, or [`self_test`]
/// has failed on it.
pub fn witness_at(
    members: &[MemberView<'_>; 4],
    offsets: &[(isize, isize); 4],
    gains: &[f64; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
) -> Result<Witness, String> {
    self_test()?;
    witness_at_unchecked(members, offsets, gains, search, step, tile, noise)
}

fn witness_at_unchecked(
    members: &[MemberView<'_>; 4],
    offsets: &[(isize, isize); 4],
    gains: &[f64; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
) -> Result<Witness, String> {
    if !pixel_shift::covers_all_parities(offsets) {
        return Err("group check: the offsets miss a parity".into());
    }
    let plan = ReferencePlan::new(&members[0], search);
    let device = context::shared()?.device;
    let scope = device.push_error_scope(wgpu::ErrorFilter::Validation);
    let measured = (|| {
        let mut s = Session::begin(members, &plan, step, tile, 0, false)?;
        let rows = s.witness(offsets, gains, noise)?;
        let (w, h) = (members[0].active[2], members[0].active[3]);
        Ok(pixel_shift::witness_from_tile_rows(
            rows, offsets, w, h, tile,
        ))
    })();
    if let Some(e) = pollster::block_on(scope.pop()) {
        return Err(format!("group check: {e}"));
    }
    measured
}

/// Whether the device's group check equals the CPU's, bit for bit, on
/// synthetic groups (a planted one, one with clipping and exposure gains,
/// one whose offsets miss a parity): once per process; the verdict is
/// kept. [`group_check`] runs it first.
pub fn self_test() -> Result<(), String> {
    static VERDICT: OnceLock<Result<(), String>> = OnceLock::new();
    VERDICT.get_or_init(run_self_test).clone()
}

/// [`self_test`] for the gain-term form ([`group_check_gain_term`]): the
/// same synthetic groups fitted with the gain term, on the device and the
/// CPU, bit for bit; once per process, and only in a process that asks for
/// the gain term.
pub fn self_test_gain() -> Result<(), String> {
    static VERDICT: OnceLock<Result<(), String>> = OnceLock::new();
    VERDICT.get_or_init(run_self_test_gain).clone()
}

fn run_self_test_gain() -> Result<(), String> {
    for (k, case) in synthetic::CASES.iter().enumerate() {
        let frames = synthetic::group(case);
        let m = synthetic::views(&frames, case);
        let noise = synthetic::noise();
        let cpu = cpu_group_check_gain(&m, 2, 2, 16, &noise, true);
        let dev = group_check_with_control_gain(&m, 2, 2, 16, &noise, 0, true)?;
        if check_bits(&cpu) != check_bits(&dev) {
            return Err(format!(
                "group check self-test: the device's gain-term measurement of synthetic group {k} differs from the CPU's"
            ));
        }
    }
    Ok(())
}

fn run_self_test() -> Result<(), String> {
    for (k, case) in synthetic::CASES.iter().enumerate() {
        let frames = synthetic::group(case);
        let m = synthetic::views(&frames, case);
        let noise = synthetic::noise();
        let cpu = cpu_group_check(&m, 2, 2, 16, &noise);
        let dev = group_check_with_control(&m, 2, 2, 16, &noise, 0)?;
        if check_bits(&cpu) != check_bits(&dev) {
            return Err(format!(
                "group check self-test: the device's measurement of synthetic group {k} differs from the CPU's"
            ));
        }
        // The witness alone at offsets and gains given from elsewhere
        // ([`witness_at`]): the fits' offsets, gains moved off the fits'.
        let (offsets, gains) = offsets_and_gains(&cpu.fits);
        if pixel_shift::covers_all_parities(&offsets) {
            let gains = gains.map(|g| g * 1.003);
            let cpu_w =
                pixel_shift::witness_without_ptc(&m, &offsets, &gains, |s| noise.variance(s), 16);
            let dev_w = witness_at_unchecked(&m, &offsets, &gains, 2, 2, 16, &noise)?;
            let bits = |w: Witness| {
                check_bits(&DeviceGroupCheck {
                    fits: cpu.fits,
                    witness: Some(w),
                })
            };
            if bits(cpu_w) != bits(dev_w) {
                return Err(format!(
                    "group check self-test: the device's witness at given offsets of synthetic group {k} differs from the CPU's"
                ));
            }
        }
    }
    Ok(())
}

/// [`group_check`] on the CPU, through `strehl_core::pixel_shift` as the
/// stack's group check calls it: the reference the device mirrors.
pub fn cpu_group_check(
    members: &[MemberView<'_>; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
) -> DeviceGroupCheck {
    cpu_group_check_gain(members, search, step, tile, noise, false)
}

/// [`cpu_group_check`] with the members fitted with the gain term when
/// `gain_term` (`pixel_shift::Reference::with_gain_term`): the reference
/// [`group_check_gain_term`] mirrors.
pub fn cpu_group_check_gain(
    members: &[MemberView<'_>; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
    gain_term: bool,
) -> DeviceGroupCheck {
    let reference = pixel_shift::Reference::new(&members[0], search).with_gain_term(gain_term);
    let fits: [Fit; 3] = std::array::from_fn(|k| reference.register(&members[k + 1], step));
    let (offsets, gains) = offsets_and_gains(&fits);
    let witness = pixel_shift::covers_all_parities(&offsets).then(|| {
        pixel_shift::witness_without_ptc(members, &offsets, &gains, |s| noise.variance(s), tile)
    });
    DeviceGroupCheck { fits, witness }
}

fn offsets_and_gains(fits: &[Fit; 3]) -> ([(isize, isize); 4], [f64; 4]) {
    let mut offsets = [(0, 0); 4];
    let mut gains = [1.0; 4];
    for (k, f) in fits.iter().enumerate() {
        offsets[k + 1] = f.offset;
        gains[k + 1] = f.gain;
    }
    (offsets, gains)
}

/// Every number of a check, as bits (NaN payloads included).
pub fn check_bits(c: &DeviceGroupCheck) -> Vec<u64> {
    let mut v = Vec::new();
    for f in &c.fits {
        v.extend([f.offset.0 as u64, f.offset.1 as u64]);
        v.extend(f.residual.map(f64::to_bits));
        v.extend([f.structure.to_bits(), f.gain.to_bits(), f.se.to_bits()]);
    }
    if let Some(w) = &c.witness {
        v.extend([w.tile as u64, w.tiles[0] as u64, w.tiles[1] as u64]);
        v.extend(w.tile_z2.iter().map(|x| u64::from(x.to_bits())));
        v.push(w.ptc.len() as u64);
        v.push(w.mean_z2.to_bits());
        v.extend(w.pair_shift.iter().flatten().map(|x| x.to_bits()));
        v.extend(w.pair_members.iter().flatten().map(|x| *x as u64));
        v.extend(
            w.pair_shift_quadrants
                .iter()
                .flatten()
                .flatten()
                .map(|x| x.to_bits()),
        );
        v.extend(w.tile_local_px.iter().map(|x| u64::from(x.to_bits())));
    } else {
        v.push(u64::MAX);
    }
    v
}

/// [`group_check`] without the self-test, with `control` perturbing the
/// device's summation order (1: the normal equations' positions backwards;
/// 2: each half tile row's pair sums backwards; 3: each witness tile column
/// by column) so a test can show the equality checks catch an order change.
/// `control` 0 is the mirror.
#[doc(hidden)]
pub fn group_check_with_control(
    members: &[MemberView<'_>; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
    control: u32,
) -> Result<DeviceGroupCheck, String> {
    group_check_with_control_gain(members, search, step, tile, noise, control, false)
}

/// [`group_check_with_control`] in the gain-term form when `gain_term`
/// (without [`self_test_gain`]).
#[doc(hidden)]
pub fn group_check_with_control_gain(
    members: &[MemberView<'_>; 4],
    search: isize,
    step: usize,
    tile: usize,
    noise: &PlaneNoise,
    control: u32,
    gain_term: bool,
) -> Result<DeviceGroupCheck, String> {
    let plan = ReferencePlan::new(&members[0], search);
    let device = context::shared()?.device;
    let scope = device.push_error_scope(wgpu::ErrorFilter::Validation);
    let profile = std::env::var_os(PROFILE_ENV).is_some();
    let t0 = std::time::Instant::now();
    let mut marks: Vec<(&str, f64)> = Vec::new();
    let mut mark = |what: &'static str| {
        if profile {
            marks.push((what, t0.elapsed().as_secs_f64() * 1e3));
        }
    };
    let measured = (|| {
        let mut s = Session::begin(members, &plan, step, tile, control, gain_term)?;
        mark("slot and upload");
        s.reference()?;
        mark("reference");
        let mut fits = Vec::with_capacity(3);
        for k in 1..4 {
            let mut first = Some(s.member(k)?);
            let mut failed = None;
            let fit = pixel_shift::fit_with(search, step, |o| {
                if let Some(a) = first.take() {
                    debug_assert_eq!(o, (0, 0));
                    return a;
                }
                match s.normal(o) {
                    Ok(a) => a,
                    Err(e) => {
                        failed.get_or_insert(e);
                        [f64::NAN; 9]
                    }
                }
            });
            if let Some(e) = failed {
                return Err(e);
            }
            fits.push(fit);
            mark("member");
        }
        let fits: [Fit; 3] = fits.try_into().expect("three");
        let (offsets, gains) = offsets_and_gains(&fits);
        let witness = if pixel_shift::covers_all_parities(&offsets) {
            let rows = s.witness(&offsets, &gains, noise)?;
            let (w, h) = (members[0].active[2], members[0].active[3]);
            Some(pixel_shift::witness_from_tile_rows(
                rows, &offsets, w, h, tile,
            ))
        } else {
            None
        };
        mark("witness");
        Ok(DeviceGroupCheck { fits, witness })
    })();
    if profile {
        let line: Vec<String> = marks.iter().map(|(w, ms)| format!("{w} {ms:.1}")).collect();
        eprintln!("group check device (ms since start): {}", line.join(", "));
    }
    if let Some(e) = pollster::block_on(scope.pop()) {
        return Err(format!("group check: {e}"));
    }
    measured
}

/// Small deterministic four-shot groups for [`self_test`] and the tests.
#[doc(hidden)]
pub mod synthetic {
    use strehl_core::noise::{Levels, PlaneNoise};
    use strehl_core::pixel_shift::MemberView;

    /// Buffer stride, height, active area, member shifts, exposure gains,
    /// and whether bright patches clip.
    pub struct Case {
        pub stride: usize,
        pub height: usize,
        pub active: [usize; 4],
        pub shifts: [(isize, isize); 4],
        pub gains: [f32; 4],
        pub clip: bool,
    }

    pub const CASES: [Case; 3] = [
        Case {
            stride: 180,
            height: 140,
            active: [8, 6, 160, 124],
            shifts: [(0, 0), (1, 0), (1, 1), (0, 1)],
            gains: [1.0, 1.004, 0.997, 1.0],
            clip: false,
        },
        Case {
            stride: 217,
            height: 163,
            active: [11, 7, 194, 148],
            shifts: [(0, 0), (-1, 0), (0, 1), (1, 1)],
            gains: [1.0, 0.93, 1.06, 1.01],
            clip: true,
        },
        Case {
            stride: 181,
            height: 141,
            active: [9, 5, 162, 128],
            shifts: [(0, 0), (1, 0), (0, 0), (0, 1)],
            gains: [1.0, 1.0, 1.0, 1.0],
            clip: false,
        },
    ];

    pub const BLACK: f32 = 512.0;
    pub const WHITE: f32 = 15360.0;

    pub fn noise() -> PlaneNoise {
        PlaneNoise {
            gain_dn_per_e: 0.37,
            read_noise_e: 2.6,
            levels: Levels {
                black: BLACK,
                white: WHITE,
            },
        }
    }

    /// Four RGGB mosaics of one textured scene, member k shifted by
    /// `shifts[k]` photosites, with deterministic noise.
    pub fn group(c: &Case) -> Vec<Vec<u16>> {
        let mut seed = 0x9E37_79B9_7F4A_7C15u64 ^ (c.stride as u64 * 31 + c.height as u64);
        let mut noise = move || {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            ((seed >> 40) as f32 / (1u64 << 24) as f32 - 0.5) * 24.0
        };
        let scene = |colour: usize, x: isize, y: isize| -> f32 {
            let (xf, yf) = (x as f32, y as f32);
            let base = 1500.0 + 900.0 * ((xf * 0.19).sin() * (yf * 0.23).cos());
            let tex = 600.0 * (((x * 7 + y * 13).rem_euclid(17)) as f32 / 17.0);
            let bright = if c.clip && (x / 23 + y / 19).rem_euclid(5) == 0 {
                12_000.0
            } else {
                0.0
            };
            [1.0, 1.6, 0.8][colour] * (base + tex) + bright
        };
        c.shifts
            .iter()
            .zip(c.gains)
            .map(|(s, g)| {
                let mut d = vec![0u16; c.stride * c.height];
                for by in 0..c.height {
                    for bx in 0..c.stride {
                        let x = bx as isize - c.active[0] as isize;
                        let y = by as isize - c.active[1] as isize;
                        // Member k's photosite (x, y) sees member 1's (x - s).
                        let (sx, sy) = (x - s.0, y - s.1);
                        let colour = match (x.rem_euclid(2), y.rem_euclid(2)) {
                            (0, 0) => 0,
                            (1, 1) => 2,
                            _ => 1,
                        };
                        let v = BLACK + g * scene(colour, sx, sy) + noise();
                        d[by * c.stride + bx] = v.clamp(0.0, 16383.0) as u16;
                    }
                }
                d
            })
            .collect()
    }

    pub fn views<'a>(frames: &'a [Vec<u16>], c: &Case) -> [MemberView<'a>; 4] {
        std::array::from_fn(|k| MemberView {
            data: &frames[k],
            stride: c.stride,
            buffer_height: c.height,
            active: c.active,
            black: BLACK,
            white: WHITE,
        })
    }
}

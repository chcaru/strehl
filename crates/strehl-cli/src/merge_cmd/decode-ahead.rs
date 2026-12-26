//! Decode RAW frames ahead of the pyramid fold on dedicated threads.
//!
//! # Why
//!
//! `strehl_raw::decode` is single-threaded and costs about 177 ms per 33 MP
//! frame on one core, while everything after it in frame preparation is
//! data-parallel. With two frames prepared at a time, that serial decode sat at
//! the head of every frame's critical path with most of the machine idle. A
//! small pool of decoder threads now keeps a bounded window of upcoming frames
//! decoded, in the order the fold will ask for them.
//!
//! # Why the output cannot change
//!
//! Decoding is a pure function of the file. The fold still asks for each frame
//! by index and receives exactly what [`PyramidFrameSource::decode`] would have
//! returned, error included, and it still folds in index order. Only *when* the
//! decode happened moves. A frame outside the plan is decoded on demand, as
//! before.
//!
//! # Memory
//!
//! At most `window` frames are claimed and not yet taken by the fold, those
//! being decoded included: with GPU preparation on 32 logical cores, 16
//! decoders and a window of 18, about 1.3 GB at 33 MP. Sample buffers of
//! frames the fold has finished with wait for the next decodes (at most
//! `window` of them; each frame the fold takes lets one more decode claim
//! one).

use std::collections::BTreeMap;
use std::sync::{Condvar, Mutex};

use anyhow::Result;
use strehl_raw::Frame;

use super::PyramidFrameSource;

/// Decoder threads. Four keeps one decoded frame ready per ~45 ms, faster than
/// the fold consumes them, without competing much with the data-parallel pool.
pub(super) const DECODERS: usize = 4;

/// Prefetch threads, and how many planned frames past the last claimed decode
/// they read into the file cache (~35 MB each at 33 MP, so ~1.1 GB of cache).
pub(super) const PREFETCHERS: usize = 2;
pub(super) const PREFETCH_AHEAD: usize = 32;

/// Override the decoder thread count (1..=64). Scheduling only: decoding is a
/// pure function of the file.
pub const DECODERS_ENV: &str = "STREHL_DECODE_THREADS";

/// Decoder threads for a render. When the GPU prepares frames the CPU's
/// data-parallel work mostly leaves, and decoding becomes the fold's limit:
/// then use half the logical cores, at least [`DECODERS`] and at most 16.
/// Sony's lossless files decode on one thread each (`strehl_raw`'s own
/// decoder, ~60 ms per 33 MP frame alone, ~85 ms with eight at once), so the
/// thread count is the decoding parallelism. MEASURED on bug-7 (RTX 5090,
/// 32 logical cores): 8 threads left the fold waiting ~11 ms per frame for
/// decodes, 16 left it waiting on the GPU. Decoding is a pure function of the
/// file, so the count cannot change output (see the module docs).
pub(super) fn decoders(gpu_prep: bool) -> usize {
    if let Some(n) = std::env::var(DECODERS_ENV)
        .ok()
        .and_then(|v| v.trim().parse::<usize>().ok())
        .filter(|n| (1..=64).contains(n))
    {
        return n;
    }
    if !gpu_prep {
        return DECODERS;
    }
    let cores = std::thread::available_parallelism().map_or(DECODERS, |n| n.get());
    (cores / 2).clamp(DECODERS, 16)
}

/// How many frames a fold that prepares `lookahead` at once holds decoded or
/// being decoded: two beyond the decoders' own, what the fold takes next and
/// one more. (It was never under eight, which held two more groups and one
/// more companion than four decoders fill: 1.5 GB at 61 MP.)
pub(super) fn window(lookahead: usize, decoders: usize) -> usize {
    (2 * lookahead).max(decoders + 2)
}

/// `STREHL_DECODE_PIN=off` leaves decoder threads where the scheduler puts
/// them (see [`pin_decoder`]). Scheduling only: it cannot change output.
pub const DECODE_PIN_ENV: &str = "STREHL_DECODE_PIN";

/// Give decoder `i` of `n` a physical core of its own, spread evenly over the
/// cores (Windows; elsewhere nothing). Decoding is one thread per frame and
/// compute-bound, so two decoders on one core's two hardware threads each run
/// at about half speed. MEASURED on a 16-core, 32-thread Ryzen 9 9950X3D
/// under Windows 11: 16 concurrent decodes ran on both hardware threads of 9
/// cores while 7 cores idled (per-CPU load), 128-130 ms per 33 MP frame; one
/// decoder per core, 90 ms, and the batch's wall time 2.6 s to 1.95 s.
pub(super) fn pin_decoder(i: usize, n: usize) {
    if std::env::var(DECODE_PIN_ENV).is_ok_and(|v| v.trim().eq_ignore_ascii_case("off")) {
        return;
    }
    #[cfg(windows)]
    {
        use windows_sys::Win32::System::Threading::{GetCurrentThread, SetThreadGroupAffinity};
        let cores = physical_cores();
        if cores.len() < 2 || n == 0 {
            return;
        }
        let core = if n <= cores.len() {
            i * cores.len() / n
        } else {
            i % cores.len()
        };
        // SAFETY: a valid affinity of an existing core for the calling thread;
        // the previous affinity is not wanted. A failure leaves it unpinned.
        unsafe {
            SetThreadGroupAffinity(GetCurrentThread(), &cores[core], std::ptr::null_mut());
        }
    }
    #[cfg(not(windows))]
    let _ = i;
}

/// Each physical core's processor group and logical-processor mask, in
/// (group, mask) order; empty if the system cannot report them.
#[cfg(windows)]
fn physical_cores() -> &'static [windows_sys::Win32::System::SystemInformation::GROUP_AFFINITY] {
    use windows_sys::Win32::System::SystemInformation::{
        GROUP_AFFINITY, GetLogicalProcessorInformationEx, PROCESSOR_RELATIONSHIP,
        RelationProcessorCore, SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX,
    };
    static CORES: std::sync::OnceLock<Vec<GROUP_AFFINITY>> = std::sync::OnceLock::new();
    CORES.get_or_init(|| {
        let mut len = 0u32;
        // SAFETY: a null buffer asks for the required length.
        unsafe {
            GetLogicalProcessorInformationEx(RelationProcessorCore, std::ptr::null_mut(), &mut len)
        };
        // u64 storage keeps the records 8-byte aligned.
        let mut buf = vec![0u64; (len as usize).div_ceil(8)];
        // SAFETY: `buf` holds `len` bytes.
        if unsafe {
            GetLogicalProcessorInformationEx(
                RelationProcessorCore,
                buf.as_mut_ptr().cast(),
                &mut len,
            )
        } == 0
        {
            return Vec::new();
        }
        let bytes: &[u8] = &bytemuck_bytes(&buf)[..len as usize];
        // Each record: relationship, size, then (for a core) its processor
        // relationship, whose first group mask is the core's (a core lies in
        // one group). Read by offset: records are `size` bytes, shorter than
        // the union-sized struct.
        let mask_at = std::mem::offset_of!(SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX, Anonymous)
            + std::mem::offset_of!(PROCESSOR_RELATIONSHIP, GroupMask);
        let mut cores = Vec::new();
        let mut at = 0usize;
        while at + 8 <= bytes.len() {
            let word = |o: usize| u32::from_ne_bytes(bytes[at + o..at + o + 4].try_into().unwrap());
            let (relationship, size) = (word(0) as i32, word(4) as usize);
            if size == 0 || at + size > bytes.len() {
                break;
            }
            let end = mask_at + std::mem::size_of::<GROUP_AFFINITY>();
            if relationship == RelationProcessorCore && size >= end {
                // SAFETY: `end <= size` bytes of this record are in `bytes`.
                let mask = unsafe {
                    bytes
                        .as_ptr()
                        .add(at + mask_at)
                        .cast::<GROUP_AFFINITY>()
                        .read_unaligned()
                };
                if mask.Mask != 0 {
                    cores.push(mask);
                }
            }
            at += size;
        }
        cores.sort_by_key(|g| (g.Group, g.Mask));
        cores
    })
}

#[cfg(windows)]
fn bytemuck_bytes(words: &[u64]) -> &[u8] {
    // SAFETY: any u64 is valid as eight bytes; the length is in bytes.
    unsafe { std::slice::from_raw_parts(words.as_ptr().cast::<u8>(), words.len() * 8) }
}

/// Wraps a frame source, serving planned indices from decode-ahead threads.
pub(super) struct DecodeAhead<'s, S: PyramidFrameSource> {
    inner: &'s S,
    /// Plan position of each frame index, `None` when not planned.
    position: Vec<Option<usize>>,
    plan: Vec<usize>,
    window: usize,
    state: Mutex<State>,
    changed: Condvar,
}

#[derive(Default)]
struct State {
    /// Next plan position a decoder may claim.
    claimed: usize,
    /// Planned frames handed to the fold so far.
    taken: usize,
    ready: BTreeMap<usize, Result<Frame>>,
    /// Frames the fold has finished with, freed by the decoders.
    retired: Vec<Frame>,
    /// Sample buffers of frames the fold has finished with, at most `window`,
    /// which the next decodes write into instead of new memory
    /// (`PyramidFrameSource::decode_reusing`).
    spare: Vec<Vec<u16>>,
    /// Next plan position a prefetcher may read ahead.
    prefetched: usize,
    stop: bool,
}

impl<'s, S: PyramidFrameSource> DecodeAhead<'s, S> {
    /// `plan` lists frame indices in the order the fold will request them.
    /// `window` bounds how far decoding may run ahead of the fold; it must be
    /// at least the number of frames the fold prepares concurrently, or a
    /// consumer could wait on a frame no decoder is allowed to claim.
    pub(super) fn new(inner: &'s S, plan: Vec<usize>, window: usize) -> Self {
        let mut position = vec![None; inner.len()];
        for (p, &index) in plan.iter().enumerate() {
            position[index] = Some(p);
        }
        Self {
            inner,
            position,
            plan,
            window: window.max(1),
            state: Mutex::new(State::default()),
            changed: Condvar::new(),
        }
    }

    fn lock(&self) -> std::sync::MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(|e| e.into_inner())
    }

    /// One decoder thread's loop: claim the next planned frame when the window
    /// allows, decode it outside the lock, publish it.
    pub(super) fn run_decoder(&self) {
        loop {
            let claimed = super::fold_trace::time(super::fold_trace::Step::DecoderIdle, || {
                let mut st = self.lock();
                loop {
                    if !st.retired.is_empty() {
                        let retired = std::mem::take(&mut st.retired);
                        drop(st);
                        drop(retired);
                        st = self.lock();
                        continue;
                    }
                    if st.stop || st.claimed >= self.plan.len() {
                        return None;
                    }
                    if st.claimed < st.taken + self.window {
                        break;
                    }
                    st = self.changed.wait(st).unwrap_or_else(|e| e.into_inner());
                }
                let index = self.plan[st.claimed];
                st.claimed += 1;
                Some((index, st.spare.pop()))
            });
            let Some((index, spare)) = claimed else {
                return;
            };
            // A panic here must still publish a result: the fold is waiting for
            // this index and would otherwise wait forever instead of failing.
            let frame = super::fold_trace::time(super::fold_trace::Step::Decode, || {
                std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| match spare {
                    Some(buffer) => self.inner.decode_reusing(index, buffer),
                    None => self.inner.decode(index),
                }))
            })
            .unwrap_or_else(|_| Err(anyhow::anyhow!("decoding frame {index} panicked")));
            let mut st = self.lock();
            st.ready.insert(index, frame);
            drop(st);
            self.changed.notify_all();
        }
    }

    /// One prefetch thread's loop: read the files of planned frames into the
    /// operating system's file cache, up to `ahead` plan positions past the
    /// last decode claimed, so decoders do not wait on storage. Only the file
    /// cache holds what it reads; frame memory is unchanged.
    ///
    /// MEASURED on bug-7 (47 GB, more than the file cache keeps between
    /// passes, so much of each pass comes from disk): once decoding stopped
    /// reading every whole file for metadata (`strehl_raw`), the fold became
    /// bound by decoders waiting on page faults for file data: without
    /// prefetching, 8 / 12 / 16 / 24 decoders folded in 27 / 21 / 17.6 /
    /// 15.0 s; with two prefetchers 32 frames ahead, 16 decoders fold in
    /// 14.4-14.6 s and more do not help.
    pub(super) fn run_prefetcher(&self, ahead: usize) {
        loop {
            let index = {
                let mut st = self.lock();
                loop {
                    if st.stop || st.prefetched >= self.plan.len() {
                        return;
                    }
                    if st.prefetched < st.claimed {
                        // Already being decoded: nothing to gain.
                        st.prefetched = st.claimed;
                        continue;
                    }
                    if st.prefetched < st.claimed + ahead {
                        break;
                    }
                    st = self.changed.wait(st).unwrap_or_else(|e| e.into_inner());
                }
                let index = self.plan[st.prefetched];
                st.prefetched += 1;
                index
            };
            self.inner.prefetch(index);
        }
    }

    /// The sample buffers kept for decodes to come, for a caller that knows
    /// there will be none.
    pub(super) fn take_spare(&self) -> Vec<Vec<u16>> {
        std::mem::take(&mut self.lock().spare)
    }

    /// Stop the decoder threads; frames not yet taken are dropped.
    pub(super) fn stop(&self) {
        let mut st = self.lock();
        st.stop = true;
        st.ready.clear();
        drop(st);
        self.changed.notify_all();
    }

    /// A guard for the fold's own thread inside the decoders' scope: should
    /// the fold panic, it ends the pass on the way out, as the fold's normal
    /// end does, so the scope can join the decoders and re-raise the panic.
    pub(super) fn end_on_unwind(&self) -> EndOnUnwind<'_, 's, S> {
        EndOnUnwind(self)
    }
}

/// [`DecodeAhead::end_on_unwind`].
pub(super) struct EndOnUnwind<'a, 's, S: PyramidFrameSource>(&'a DecodeAhead<'s, S>);

impl<S: PyramidFrameSource> Drop for EndOnUnwind<'_, '_, S> {
    fn drop(&mut self) {
        // Only on a panic: the fold's normal end stops and clears itself, in
        // its own order (hunt log Q45).
        if std::thread::panicking() {
            self.0.stop();
            // The review's change: wake a decoder waiting for a companion's
            // shift at once, not after its 20 s guard, and close the pass.
            crate::highlight_fusion::end_pass();
            strehl_raw::preload::clear();
        }
    }
}

impl<S: PyramidFrameSource> PyramidFrameSource for DecodeAhead<'_, S> {
    #[cfg(feature = "research-lens-warp")]
    fn lens_pull(&self, index: usize) -> Result<Option<&crate::lens_research::FramePull>> {
        self.inner.lens_pull(index)
    }
    #[cfg(feature = "research-lens-warp")]
    fn lens_envelope(&self) -> Option<&serde_json::Value> {
        self.inner.lens_envelope()
    }
    fn len(&self) -> usize {
        self.inner.len()
    }
    fn take_measured(&self, index: usize) -> Option<crate::align_cmd::MeasuredGroup> {
        self.inner.take_measured(index)
    }
    fn decode_direct(&self, index: usize) -> Result<Frame> {
        self.inner.decode_direct(index)
    }
    #[cfg(feature = "gpu")]
    fn retire(&self, frame: Frame) {
        let mut st = self.lock();
        if st.stop || st.claimed >= self.plan.len() {
            // No decoder is left to reuse or free it.
            drop(st);
            drop(frame);
            return;
        }
        if st.spare.len() < self.window {
            // The next decode writes into this buffer: no new 73 MB
            // allocation, so none of its pages fault in again.
            let Frame { data, .. } = frame;
            st.spare.push(data);
            drop(st);
            return;
        }
        st.retired.push(frame);
        drop(st);
        self.changed.notify_all();
    }
    fn decode(&self, index: usize) -> Result<Frame> {
        if self.position.get(index).copied().flatten().is_none() {
            return self.inner.decode(index);
        }
        let mut st = self.lock();
        loop {
            if let Some(frame) = st.ready.remove(&index) {
                st.taken += 1;
                drop(st);
                self.changed.notify_all();
                return frame;
            }
            if st.stop {
                drop(st);
                return self.inner.decode(index);
            }
            st = self.changed.wait(st).unwrap_or_else(|e| e.into_inner());
        }
    }
    #[cfg(feature = "native-green-cue")]
    fn green_cue_enabled(&self) -> bool {
        self.inner.green_cue_enabled()
    }
    #[cfg(all(test, feature = "native-direct-planes"))]
    fn observe_direct_inputs(
        &self,
        index: usize,
        planes: &[Vec<f32>],
        luma: &[f32],
        beta: Option<&[f32]>,
    ) -> Result<()> {
        self.inner.observe_direct_inputs(index, planes, luma, beta)
    }
    #[cfg(all(test, feature = "native-direct-planes"))]
    fn observe_direct_collapsed(&self, planes: &[Vec<f32>]) -> Result<()> {
        self.inner.observe_direct_collapsed(planes)
    }
    #[cfg(feature = "native-boundary-radiance")]
    fn boundary_config(&self) -> Option<super::native_boundary_radiance::Configuration> {
        self.inner.boundary_config()
    }
    #[cfg(feature = "native-boundary-radiance")]
    fn observe_boundary(&self, index: usize, frame: &Frame) -> Result<()> {
        self.inner.observe_boundary(index, frame)
    }
}

/// The fold's decoder and prefetch threads still running, for a watchdog at
/// the fold's end (Q12): its scope joins them, and a thread that never
/// returns used to leave the render waiting with nothing said. Counting only:
/// a thread's guard is taken when it starts and dropped when it returns.
pub(super) struct Running {
    /// Decoders, prefetchers.
    threads: Mutex<[usize; 2]>,
    changed: Condvar,
}

/// Which kind of fold thread a [`Running`] guard counts.
#[derive(Clone, Copy)]
pub(super) enum FoldThread {
    Decoder = 0,
    Prefetcher = 1,
}

/// Held by a running fold thread; dropped when it returns (or unwinds).
pub(super) struct RunningGuard<'r>(&'r Running, FoldThread);

impl Drop for RunningGuard<'_> {
    fn drop(&mut self) {
        let mut threads = self.0.threads.lock().unwrap_or_else(|e| e.into_inner());
        threads[self.1 as usize] -= 1;
        drop(threads);
        self.0.changed.notify_all();
    }
}

impl Running {
    pub(super) fn new() -> Running {
        Running {
            threads: Mutex::new([0, 0]),
            changed: Condvar::new(),
        }
    }

    /// Count a thread as running; call it before the thread is spawned, so
    /// the count cannot miss one that has not started yet.
    pub(super) fn start(&self, kind: FoldThread) -> RunningGuard<'_> {
        self.threads.lock().unwrap_or_else(|e| e.into_inner())[kind as usize] += 1;
        RunningGuard(self, kind)
    }

    /// Wait until every counted thread has returned, calling `say` with a
    /// line naming what is still running (and `extra`'s words) each time
    /// `every` passes first. Only says: what the threads do is unchanged.
    pub(super) fn watch(
        &self,
        every: std::time::Duration,
        extra: impl Fn() -> String,
        say: impl Fn(String),
    ) {
        let start = std::time::Instant::now();
        let mut threads = self.threads.lock().unwrap_or_else(|e| e.into_inner());
        while *threads != [0, 0] {
            let (next, timeout) = self
                .changed
                .wait_timeout(threads, every)
                .unwrap_or_else(|e| e.into_inner());
            threads = next;
            if timeout.timed_out() && *threads != [0, 0] {
                let [decoders, prefetchers] = *threads;
                // Not under this lock: `extra` may take others.
                drop(threads);
                say(format!(
                    "fold end        : still waiting after {:.0} s for {decoders} decoder and \
                     {prefetchers} prefetch threads to return; {}",
                    start.elapsed().as_secs_f64(),
                    extra()
                ));
                threads = self.threads.lock().unwrap_or_else(|e| e.into_inner());
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};

    /// Each reported core is a non-empty set of logical processors, no two
    /// cores share one, and together they cover every logical processor this
    /// process can use; pinning a thread to one leaves it runnable.
    #[cfg(windows)]
    #[test]
    fn physical_cores_partition_the_logical_processors() {
        let cores = physical_cores();
        assert!(!cores.is_empty());
        for (i, a) in cores.iter().enumerate() {
            assert_ne!(a.Mask, 0);
            for b in &cores[i + 1..] {
                assert!(a.Group != b.Group || a.Mask & b.Mask == 0, "cores overlap");
            }
        }
        let logical: u32 = cores.iter().map(|c| c.Mask.count_ones()).sum();
        let available = std::thread::available_parallelism().map_or(1, |n| n.get());
        assert!(logical as usize >= available, "{logical} < {available}");
        std::thread::spawn(|| {
            pin_decoder(cores.len() - 1, cores.len());
            std::hint::black_box((0..1000u64).sum::<u64>())
        })
        .join()
        .expect("a pinned thread runs");
    }

    /// A source whose "frames" are errors naming their index, so results can
    /// be checked without RAW files, and which counts the decodes it served.
    struct Counting {
        n: usize,
        decoded: AtomicUsize,
        panic_at: Option<usize>,
    }

    impl PyramidFrameSource for Counting {
        fn len(&self) -> usize {
            self.n
        }
        fn decode(&self, index: usize) -> Result<Frame> {
            assert!(Some(index) != self.panic_at, "planted decoder panic");
            self.decoded.fetch_add(1, SeqCst);
            Err(anyhow::anyhow!("frame {index}"))
        }
    }

    /// A source that records the frames prefetched from it.
    struct Prefetching {
        n: usize,
        prefetched: std::sync::Mutex<Vec<usize>>,
    }

    impl PyramidFrameSource for Prefetching {
        fn len(&self) -> usize {
            self.n
        }
        fn decode(&self, index: usize) -> Result<Frame> {
            Err(anyhow::anyhow!("frame {index}"))
        }
        fn prefetch(&self, index: usize) {
            self.prefetched.lock().unwrap().push(index);
        }
    }

    #[test]
    fn prefetchers_read_planned_frames_at_most_once_and_stop_with_the_plan() {
        let src = Prefetching {
            n: 60,
            prefetched: std::sync::Mutex::new(Vec::new()),
        };
        let plan: Vec<usize> = (0..60).rev().filter(|i| i % 4 != 2).collect();
        let ahead = DecodeAhead::new(&src, plan.clone(), 4);
        // The scope returning is the check that every thread stopped by itself.
        std::thread::scope(|scope| {
            for _ in 0..3 {
                scope.spawn(|| ahead.run_prefetcher(6));
            }
            // Decoders start once the prefetchers have read their first
            // window: this source decodes instantly, so otherwise the decoders
            // could claim every frame before a prefetcher ran.
            while ahead.lock().prefetched < 6 {
                std::thread::yield_now();
            }
            for _ in 0..DECODERS {
                scope.spawn(|| ahead.run_decoder());
            }
            for (taken, &index) in plan.iter().enumerate() {
                assert_eq!(
                    ahead.decode(index).unwrap_err().to_string(),
                    format!("frame {index}")
                );
                // Never more than `ahead` plan positions past the claimed decodes.
                let st = ahead.lock();
                assert!(st.prefetched <= st.claimed.max(taken + 1) + 6);
            }
        });
        let got = src.prefetched.into_inner().unwrap();
        let mut unique = got.clone();
        unique.sort_unstable();
        unique.dedup();
        assert_eq!(unique.len(), got.len(), "a frame was prefetched twice");
        assert!(
            got.iter().all(|i| plan.contains(i)),
            "an unplanned frame was prefetched"
        );
        assert!(!got.is_empty(), "nothing was prefetched");
    }

    #[test]
    fn planned_frames_arrive_in_order_within_the_window_and_others_on_demand() {
        let src = Counting {
            n: 50,
            decoded: AtomicUsize::new(0),
            panic_at: None,
        };
        let plan: Vec<usize> = (0..50).filter(|i| i % 3 != 1).collect();
        let window = 5;
        let ahead = DecodeAhead::new(&src, plan.clone(), window);
        std::thread::scope(|scope| {
            for _ in 0..DECODERS {
                scope.spawn(|| ahead.run_decoder());
            }
            for (taken, &index) in plan.iter().enumerate() {
                let got = ahead.decode(index).unwrap_err().to_string();
                assert_eq!(got, format!("frame {index}"));
                // Decoding never runs more than `window` frames past the fold.
                assert!(src.decoded.load(SeqCst) <= taken + 1 + window);
            }
            // An index outside the plan is decoded on demand.
            assert_eq!(ahead.decode(1).unwrap_err().to_string(), "frame 1");
            ahead.stop();
        });
        assert_eq!(src.decoded.load(SeqCst), plan.len() + 1);
    }

    #[test]
    fn the_window_is_two_beyond_the_decoders_and_never_under_what_is_prepared() {
        assert_eq!(
            [(1, 4), (2, 4), (1, 16), (4, 1)].map(|(l, d)| window(l, d)),
            [6, 6, 18, 8]
        );
    }

    #[test]
    fn a_panicking_decode_is_an_error_for_that_frame_not_a_hang() {
        let src = Counting {
            n: 12,
            decoded: AtomicUsize::new(0),
            panic_at: Some(7),
        };
        let plan: Vec<usize> = (0..12).collect();
        let ahead = DecodeAhead::new(&src, plan.clone(), 4);
        std::thread::scope(|scope| {
            for _ in 0..DECODERS {
                scope.spawn(|| ahead.run_decoder());
            }
            for &index in &plan {
                let got = ahead.decode(index).unwrap_err().to_string();
                if index == 7 {
                    assert_eq!(got, "decoding frame 7 panicked");
                } else {
                    assert_eq!(got, format!("frame {index}"));
                }
            }
            ahead.stop();
        });
    }

    /// Hunt log Q45 (a): a panic on the fold's own thread, with decoders
    /// waiting for room in the decode window, ends the pass through the
    /// guard, so the scope joins and the panic reaches the caller instead of
    /// the process waiting forever.
    #[test]
    fn a_panic_in_the_fold_ends_the_pass_and_does_not_hang() {
        let (sent, got) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let src = Counting {
                n: 40,
                decoded: AtomicUsize::new(0),
                panic_at: None,
            };
            let ahead = DecodeAhead::new(&src, (0..40).collect(), 2);
            let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                std::thread::scope(|scope| {
                    for _ in 0..DECODERS {
                        scope.spawn(|| ahead.run_decoder());
                    }
                    let _end = ahead.end_on_unwind();
                    // The decoders fill the window and wait for room.
                    while src.decoded.load(SeqCst) < 2 {
                        std::thread::yield_now();
                    }
                    panic!("planted fold panic");
                })
            }));
            let _ = sent.send(unwound.is_err());
        });
        let answer = got.recv_timeout(std::time::Duration::from_secs(20));
        assert_eq!(
            answer,
            Ok(true),
            "the fold's panic left the scope waiting on its decoders"
        );
    }

    /// Hunt log Q45, the review's change: a fold panic in a render with
    /// highlight groups ends the highlight pass as well, as the fold's
    /// normal end does, so a decoder waiting for a companion's shift is woken
    /// at once instead of after its 20 s guard (`SHIFT_WAIT`).
    #[test]
    fn a_panic_in_the_fold_wakes_a_decoder_waiting_for_a_shift() {
        crate::highlight_fusion::open_named_pass_for_tests();
        let (sent, got) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let t = std::time::Instant::now();
            let none = crate::highlight_fusion::await_shift_for_tests("q45-review-fold-panic");
            let _ = sent.send((none, t.elapsed()));
        });
        // The decoder is in the wait.
        std::thread::sleep(std::time::Duration::from_millis(300));
        let src = Counting {
            n: 4,
            decoded: AtomicUsize::new(0),
            panic_at: None,
        };
        let ahead = DecodeAhead::new(&src, (0..4).collect(), 2);
        let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            std::thread::scope(|_| {
                let _end = ahead.end_on_unwind();
                panic!("planted fold panic");
            })
        }));
        assert!(
            unwound.is_err(),
            "the planted panic did not reach the caller"
        );
        let waited = got.recv_timeout(std::time::Duration::from_secs(5));
        assert!(
            matches!(waited, Ok((true, _))),
            "the fold's panic left a decoder in the shift wait: {waited:?}"
        );
    }

    #[test]
    fn the_fold_end_watchdog_names_the_threads_still_running_and_then_returns() {
        let running = Running::new();
        let said = Mutex::new(Vec::new());
        let release = std::sync::atomic::AtomicBool::new(false);
        std::thread::scope(|scope| {
            let decoder = running.start(FoldThread::Decoder);
            scope.spawn(move || drop(decoder)).join().unwrap();
            let prefetcher = running.start(FoldThread::Prefetcher);
            let release = &release;
            scope.spawn(move || {
                while !release.load(SeqCst) {
                    std::thread::yield_now();
                }
                drop(prefetcher);
            });
            let said = &said;
            let running = &running;
            scope.spawn(move || {
                running.watch(
                    std::time::Duration::from_millis(5),
                    || "shelf".into(),
                    |line| {
                        said.lock().unwrap().push(line);
                        release.store(true, SeqCst);
                    },
                )
            });
        });
        let said = said.into_inner().unwrap();
        assert!(!said.is_empty(), "nothing was said while a thread ran");
        assert!(
            said[0].contains("0 decoder and 1 prefetch threads") && said[0].ends_with("; shelf"),
            "{}",
            said[0]
        );
        // With nothing running it returns at once and says nothing.
        let quiet = Running::new();
        quiet.watch(std::time::Duration::from_secs(3600), String::new, |_| {
            panic!("said something with nothing running")
        });
    }
}

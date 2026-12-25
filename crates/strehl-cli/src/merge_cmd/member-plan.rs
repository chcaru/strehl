//! Lane gate-windows, round 5 (`STREHL_PIXEL_SHIFT_OFFSETS=windows-first`,
//! default off): the optical restoration's plan measured from member 1 of
//! every group, as decoded.
//!
//! The plan is the restoration's in-focus tiles, the two reference frames of
//! each, which tiles are refused near clipping, and so whether it runs (at
//! least `MIN_TILES` usable). Today it is measured on what the fold gathers:
//! the band energies of each frame's fold luma (`depth_guide::record`) and
//! the merged planes (`optical_restore::refuse_hot_tiles`). Both move with
//! the four-shot gate, which decides group by group whether the fold takes
//! the assembled group or member 1 alone, rebuilt where it can be; under
//! windows-first the gate decides differently, and on B5 one tile lost one
//! confident cell and with it the restoration (round 3).
//!
//! Member 1 as decoded is the same samples whatever the gate decides, and
//! its placement is the alignment's, fitted before any group is judged. Here
//! each frame's member 1 is demosaiced and gathered as an unassembled frame
//! is (Malvar, then its four sites through the frame's pulls), never
//! assembled, rebuilt or highlight-fused, and two things are measured on
//! it: the depth guide's band energies of its green luma, cell for cell as
//! `depth_guide::energies` measures the fold's, and per tile of the
//! restoration's grid the largest sample of its four site planes over the
//! tile's crop. The depth analysis and the tile choice then run on those
//! energies (`depth_guide::finish_tap`), and a tile is refused near clipping
//! when member 1 of either reference frame exceeds `CLIP_FRACTION` of the
//! base exposure's range there (`optical_restore::refuse_hot_tiles`). The
//! restoration itself, its references and its halves, still measure the
//! fold's own data.
//!
//! On the device ([`strehl_gpu::GpuFold::member_plan_submit`]) the gather,
//! the energies and the maxima are submitted per frame before its fold;
//! member 1 of a refused group (whose decoded frame is rebuilt or folded
//! from its members before the fold sees it) is kept by the decoder
//! ([`park`]) and uploaded beside the rebuilt frame. On the CPU
//! ([`measure_cpu`]) the same gather runs on the preparing thread.

use std::collections::HashMap;
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};

use anyhow::{Result, ensure};
use rayon::prelude::*;

use super::{MergeOptions, PyramidDomain, optical_restore};

/// The restoration's tile and crop margin, in analysis-plane px.
pub(super) const TILE: usize = optical_restore::TP;
pub(super) const MARGIN: usize = optical_restore::MARGIN;

static ENABLED: AtomicBool = AtomicBool::new(false);

/// Ends the member-1 plan when the render ends, however it ends.
pub(super) struct Enabled;

impl Drop for Enabled {
    fn drop(&mut self) {
        ENABLED.store(false, Ordering::Relaxed);
        *parked() = None;
        *tap() = None;
        *store_lock() = None;
    }
}

/// Switch the member-1 plan on for this render: under windows-first, when
/// the render would restore. Off, nothing here runs and nothing is kept.
pub(super) fn enable_if_requested(opts: &MergeOptions) -> Result<Option<Enabled>> {
    if !crate::pixel_shift_cmd::windows_first_in_force()?
        || !optical_restore::would_activate(opts, false)
    {
        return Ok(None);
    }
    ENABLED.store(true, Ordering::Relaxed);
    eprintln!(
        "optical restore : windows-first plans the restoration from member 1 of every group, \
         which the gate cannot move: depth from its green luma, near clipping from its planes"
    );
    Ok(Some(Enabled))
}

/// Whether this render plans the restoration from member 1.
pub(super) fn enabled() -> bool {
    ENABLED.load(Ordering::Relaxed)
}

static PARKED: Mutex<Option<HashMap<usize, Vec<u16>>>> = Mutex::new(None);

fn parked() -> std::sync::MutexGuard<'static, Option<HashMap<usize, Vec<u16>>>> {
    PARKED.lock().unwrap_or_else(|e| e.into_inner())
}

/// Keep member 1 of frame `index` as decoded (a refused group's, before its
/// rebuild or fold replaces the frame's samples).
pub(super) fn park(index: usize, data: Vec<u16>) {
    parked()
        .get_or_insert_with(HashMap::new)
        .insert(index, data);
}

/// Member 1 of frame `index` as decoded, when the frame's samples are not
/// it. Every consumer of a decode takes it, used or not.
pub(super) fn take_parked(index: usize) -> Option<Vec<u16>> {
    if !enabled() {
        return None;
    }
    parked().as_mut()?.remove(&index)
}

/// The measurement taken during the fold.
pub(super) struct Measured {
    pub(super) w: usize,
    pub(super) h: usize,
    pub(super) cw: usize,
    pub(super) ch: usize,
    /// The tile grid.
    pub(super) tw: usize,
    pub(super) th: usize,
    /// `energy[band][frame * cells + cell]`, bands 0 and 1; NaN for a frame
    /// not recorded.
    pub(super) energy: [Vec<f32>; 2],
    pub(super) placed: Vec<bool>,
    /// `tile_max[frame * tw * th + tile]`, NaN for a frame not recorded.
    pub(super) tile_max: Vec<f32>,
}

static TAP: Mutex<Option<Measured>> = Mutex::new(None);

fn tap() -> std::sync::MutexGuard<'static, Option<Measured>> {
    TAP.lock().unwrap_or_else(|e| e.into_inner())
}

/// Start measuring (with the depth guide's tap, `depth_guide::begin_tap`):
/// `w x h` analysis plane, `cw x ch` cells.
pub(super) fn begin(frames: usize, w: usize, h: usize, cw: usize, ch: usize) {
    if !enabled() || stored() {
        return;
    }
    let cells = cw * ch;
    let (tw, th) = (w / TILE, h / TILE);
    *tap() = Some(Measured {
        w,
        h,
        cw,
        ch,
        tw,
        th,
        energy: [
            vec![f32::NAN; frames * cells],
            vec![f32::NAN; frames * cells],
        ],
        placed: vec![false; frames],
        tile_max: vec![f32::NAN; frames * tw * th],
    });
}

/// Whether a measurement is running.
pub(super) fn active() -> bool {
    tap().is_some()
}

/// Forget the measurement (the depth guide's tap ended).
pub(super) fn end() {
    *tap() = None;
}

/// The measurement, ending it.
pub(super) fn take() -> Option<Measured> {
    tap().take()
}

/// `STREHL_MEMBER_PLAN_CHECK=1` (a diagnostic): each frame's member-1 plan
/// measured on the device is also measured on the CPU, and every value must
/// agree bit for bit.
pub(super) const CHECK_ENV: &str = "STREHL_MEMBER_PLAN_CHECK";

pub(super) fn check_requested() -> bool {
    std::env::var(CHECK_ENV).is_ok_and(|v| v.trim() == "1")
}

/// The CPU's values per frame, kept for [`record`] to compare.
static CHECK: Mutex<Option<HashMap<usize, Vec<f32>>>> = Mutex::new(None);

/// Under [`CHECK_ENV`]: frame `index`'s member-1 plan on the CPU, kept for
/// the device's read-back to be compared with.
#[allow(clippy::too_many_arguments)]
pub(super) fn check_cpu(
    index: usize,
    frame: &strehl_raw::Frame,
    member1: Option<Vec<u16>>,
    t: strehl_core::align::Similarity,
    domain: PyramidDomain,
    resampler: strehl_core::align::Resampler,
) -> Result<()> {
    let mut f = frame.clone();
    let (_, _, e, tiles) = values(
        index,
        &mut f,
        member1,
        t,
        domain,
        resampler,
        &crate::align_cmd::WarpScratch::default(),
    )?;
    let mut v = e[0].clone();
    v.extend_from_slice(&e[1]);
    v.extend_from_slice(&tiles);
    CHECK
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get_or_insert_with(HashMap::new)
        .insert(index, v);
    Ok(())
}

/// Record frame `index`'s read-back: band 0's cells, band 1's, then the
/// tile maxima (`GpuFold::member_plan_submit`).
pub(super) fn record(index: usize, data: &[f32]) -> Result<()> {
    let cpu = CHECK
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .as_mut()
        .and_then(|m| m.remove(&index));
    let mut guard = tap();
    let Some(t) = guard.as_mut() else {
        return Ok(());
    };
    let cells = t.cw * t.ch;
    let tiles = t.tw * t.th;
    ensure!(
        data.len() == 2 * cells + tiles && index < t.placed.len(),
        "member-1 plan of frame {index}: {} values for 2 x {cells} cells and {tiles} tiles",
        data.len()
    );
    if let Some(cpu) = cpu {
        let differ = |a: &[f32], b: &[f32]| {
            a.iter()
                .zip(b)
                .filter(|(x, y)| x.to_bits() != y.to_bits())
                .count()
        };
        let (b0, b1, tm) = (
            differ(&data[..cells], &cpu[..cells]),
            differ(&data[cells..2 * cells], &cpu[cells..2 * cells]),
            differ(&data[2 * cells..], &cpu[2 * cells..]),
        );
        eprintln!(
            "member-1 check  : frame {index}: device against CPU, {b0} of {cells} band-0 cells, \
             {b1} band-1 cells, {tm} of {tiles} tile maxima differ ({CHECK_ENV})"
        );
    }
    store(
        t,
        index,
        &data[..cells],
        &data[cells..2 * cells],
        &data[2 * cells..],
    );
    Ok(())
}

fn store(t: &mut Measured, index: usize, band0: &[f32], band1: &[f32], tiles: &[f32]) {
    let cells = t.cw * t.ch;
    for (band, e) in t.energy.iter_mut().zip([band0, band1]) {
        band[index * cells..(index + 1) * cells].copy_from_slice(e);
    }
    let n = t.tw * t.th;
    t.tile_max[index * n..(index + 1) * n].copy_from_slice(tiles);
    t.placed[index] = true;
}

/// Per tile of a `tile`-px grid over `w x h` planes (row-major), the largest
/// sample of the first four planes over the tile widened by `margin` each
/// way, clipped to the plane: `fold.wgsl`'s `tile_max`.
pub(super) fn tile_max(
    planes: &[Vec<f32>],
    w: usize,
    h: usize,
    tile: usize,
    margin: usize,
) -> Vec<f32> {
    let (tw, th) = (w / tile, h / tile);
    (0..tw * th)
        .into_par_iter()
        .map(|t| {
            let (x0, y0) = ((t % tw) * tile, (t / tw) * tile);
            let (xa, ya) = (x0.saturating_sub(margin), y0.saturating_sub(margin));
            let (xb, yb) = ((x0 + tile + margin).min(w), (y0 + tile + margin).min(h));
            let mut best = -3.0e38f32;
            for p in &planes[..4] {
                for y in ya..yb {
                    for v in &p[y * w + xa..y * w + xb] {
                        best = best.max(*v);
                    }
                }
            }
            best
        })
        .collect()
}

/// The CPU's buffers per preparing thread: a warp scratch, the four planes
/// and the luma.
type CpuBuffers = (crate::align_cmd::WarpScratch, Vec<Vec<f32>>, Vec<f32>);

thread_local! {
    static CPU: std::cell::RefCell<CpuBuffers> = std::cell::RefCell::new(Default::default());
}

/// `f` with this thread's buffers. They are taken, not borrowed: a rayon thread that
/// waits inside `f` may begin another frame's measurement, which then has buffers
/// of its own.
fn with_buffers<R>(f: impl FnOnce(&mut CpuBuffers) -> R) -> R {
    let mut buffers = CPU.take();
    let done = f(&mut buffers);
    CPU.set(buffers);
    done
}

/// The member-1 plan of frame `index` on the CPU: member 1 (`member1`, else
/// the frame's own samples, which are then member 1) gathered through `t`
/// as an unassembled frame is, under the fold's flat field and valid rows
/// (`fold`), its energies and tile maxima recorded. `frame` is unchanged.
#[allow(clippy::too_many_arguments)]
pub(super) fn measure_cpu(
    index: usize,
    frame: &mut strehl_raw::Frame,
    member1: Option<Vec<u16>>,
    t: strehl_core::align::Similarity,
    domain: PyramidDomain,
    resampler: strehl_core::align::Resampler,
    fold: &crate::align_cmd::WarpScratch,
) -> Result<()> {
    if !active() {
        return Ok(());
    }
    super::fold_trace::time(super::fold_trace::Step::MemberCpu, || {
        let (w, h, e, tiles) = values(index, frame, member1, t, domain, resampler, fold)?;
        let mut guard = tap();
        if let Some(t) = guard.as_mut() {
            ensure!(
                t.w == w && t.h == h && index < t.placed.len(),
                "member-1 plan of frame {index}: the plane does not match the measurement"
            );
            store(t, index, &e[0], &e[1], &tiles);
        }
        Ok(())
    })
}

/// [`measure_cpu`]'s values: the plane's size, the two bands' cell energies
/// and the tile maxima.
#[allow(clippy::type_complexity)]
fn values(
    index: usize,
    frame: &mut strehl_raw::Frame,
    member1: Option<Vec<u16>>,
    t: strehl_core::align::Similarity,
    domain: PyramidDomain,
    resampler: strehl_core::align::Resampler,
    fold: &crate::align_cmd::WarpScratch,
) -> Result<(usize, usize, [Vec<f32>; 2], Vec<f32>)> {
    let _ = index;
    {
        let data = match member1 {
            Some(d) => d,
            None => frame.data.clone(),
        };
        // The frame's description without its samples, then member 1's.
        let mut m1 = {
            let keep = std::mem::take(&mut frame.data);
            let c = frame.clone();
            frame.data = keep;
            c
        };
        m1.data = data;
        let g = domain.analysis();
        let (w, h) = (g.width, g.height);
        let n0 = w * h;
        with_buffers(|(s, planes, luma)| {
            s.measured = None;
            s.assembled = false;
            s.noise_scales = None;
            s.carry_rgb = false;
            s.carried_fresh = false;
            s.flat = fold.flat.clone();
            s.bands = None;
            s.columns = None;
            s.valid_rows = fold.valid_rows.clone();
            s.fusion = None;
            crate::align_cmd::warp_frame_in_place(&mut m1, t, domain.full, resampler, s)?;
            planes.resize_with(super::BAND_PLANES, Vec::new);
            for p in planes.iter_mut() {
                p.resize(n0, 0.0);
            }
            super::extract_planes_bands(
                &m1.data,
                m1.stride,
                m1.active.x,
                m1.active.y,
                m1.levels.black,
                domain,
                &super::BAND_PLANE_OFFSETS,
                planes,
                None,
                None,
            )?;
            luma.resize(n0, 0.0);
            luma.par_iter_mut()
                .zip(planes[1].par_iter().zip(planes[2].par_iter()))
                .for_each(|(l, (g1, g2))| *l = 0.5 * (*g1 + *g2));
            let e = super::depth_guide::energies(luma, w, h);
            let tiles = tile_max(planes, w, h, TILE, MARGIN);
            Ok((w, h, e, tiles))
        })
    }
}

/// Bump when the preview, the refinement's measurement or what is kept of
/// it changes.
const REFINEMENT_STORE_VERSION: u32 = 1;

/// Variables that name where a render writes or how much it says, never what
/// it computes: left out of the refinement's key so one capture's renders
/// share it.
const KEY_FREE_ENV: [&str; 6] = [
    "STREHL_CACHE_DIR",
    "STREHL_HIGHLIGHT_REPORT",
    "STREHL_UI_PROGRESS",
    "STREHL_FOLD_TRACE",
    "STREHL_RESTORE_PLAN_LOG",
    "STREHL_MEMBER_PLAN_CHECK",
];

/// Flags whose value is an output path: left out of the key.
const KEY_FREE_FLAGS: [&str; 4] = [
    "--out",
    "--linear-master",
    "--sensor-master",
    "--election-map",
];

/// Lane gate-windows, rule 51: the key of a windows-first render's
/// lateral-colour refinement. The refinement is what the preview pass
/// measures from the capture's files under this binary, its arguments and
/// its environment, through the alignment: the SHA-256 of the running
/// binary, the arguments (output paths left out), every `STREHL_*` variable
/// but [`KEY_FREE_ENV`], every RAW file's archive SHA-256 and every frame's
/// placement. `None` (nothing kept or read) outside windows-first (or on a
/// single-shot render, [`crate::pixel_shift_cmd::windows_first_in_force`]), or when a
/// RAW file is not an archive.
pub(super) fn refinement_key(
    raws: &[std::path::PathBuf],
    map: Option<&strehl_core::warpmap::WarpMap>,
) -> Option<String> {
    if !crate::pixel_shift_cmd::windows_first_in_force().ok()? {
        return None;
    }
    let build = crate::pixel_shift_cmd::build_identity()?;
    let args: Vec<String> = std::env::args().skip(1).collect();
    let env: Vec<(String, String)> = std::env::vars().collect();
    let raws: Vec<String> = raws
        .iter()
        .map(|p| strehl_raw::archive_sha256(p))
        .collect::<Option<_>>()?;
    let warps: Option<Vec<String>> = map.map(|m| {
        (0..)
            .map_while(|i| m.warp(i).ok().map(|w| format!("{w:?}")))
            .collect()
    });
    Some(refinement_key_of(
        build,
        &args,
        &env,
        &raws,
        warps.as_deref(),
    ))
}

/// [`refinement_key`] of its inputs: the build, the arguments (the values
/// of [`KEY_FREE_FLAGS`] left out), the `STREHL_*` variables but
/// [`KEY_FREE_ENV`] (in name order; other variables left out), the RAW
/// archives' SHA-256 and each frame's placement (`None`: no alignment).
fn refinement_key_of(
    build: &str,
    args: &[String],
    env: &[(String, String)],
    raws: &[String],
    warps: Option<&[String]>,
) -> String {
    use sha2::Digest;
    let mut h = sha2::Sha256::new();
    h.update(format!("v{REFINEMENT_STORE_VERSION} build {build}\n"));
    let mut skip = false;
    for a in args {
        if skip {
            skip = false;
            continue;
        }
        if KEY_FREE_FLAGS.contains(&a.as_str()) {
            skip = true;
            h.update(format!("{a} <path>\n"));
            continue;
        }
        h.update(format!("arg {a}\n"));
    }
    let mut env: Vec<&(String, String)> = env
        .iter()
        .filter(|(k, _)| k.starts_with("STREHL_") && !KEY_FREE_ENV.contains(&k.as_str()))
        .collect();
    env.sort();
    for (k, v) in env {
        h.update(format!("env {k}={v}\n"));
    }
    for r in raws {
        h.update(format!("raw {r}\n"));
    }
    match warps {
        Some(ws) => {
            for (i, w) in ws.iter().enumerate() {
                h.update(format!("warp {i} {w}\n"));
            }
        }
        None => h.update("no alignment\n"),
    }
    h.finalize().iter().map(|b| format!("{b:02x}")).collect()
}

fn refinement_path(key: &str) -> std::path::PathBuf {
    crate::align_cmd::cache_root()
        .join("ca-refinements")
        .join(format!("{key}.json"))
}

/// The refinement kept under `key`: `Some(None)` when that render applied
/// none, `None` when nothing (readable) is kept.
pub(super) fn kept_refinement(key: &str) -> Option<Option<strehl_core::optics::CaRefinement>> {
    let v: serde_json::Value =
        serde_json::from_slice(&std::fs::read(refinement_path(key)).ok()?).ok()?;
    refinement_from_json(&v)
}

/// [`refinement_json`] read back.
fn refinement_from_json(
    v: &serde_json::Value,
) -> Option<Option<strehl_core::optics::CaRefinement>> {
    (v["v"].as_u64()? == u64::from(REFINEMENT_STORE_VERSION)).then_some(())?;
    let f = |x: &serde_json::Value| -> Option<f64> {
        Some(f64::from_bits(u64::from_str_radix(x.as_str()?, 16).ok()?))
    };
    let ch = |c: &serde_json::Value| -> Option<strehl_core::optics::ChannelRefinement> {
        Some(strehl_core::optics::ChannelRefinement {
            scale: f(&c[0])?,
            translation: (f(&c[1])?, f(&c[2])?),
        })
    };
    match &v["r"] {
        serde_json::Value::Null => Some(None),
        r => Some(Some(strehl_core::optics::CaRefinement {
            red: ch(&r["red"])?,
            blue: ch(&r["blue"])?,
        })),
    }
}

/// A temporary file beside `path` that no other write uses: this process's
/// id and a count, so two renders (or two writes in one) keeping the same
/// key never rename each other's half-written file.
fn temp_beside(path: &std::path::Path) -> std::path::PathBuf {
    static COUNT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let n = COUNT.fetch_add(1, Ordering::Relaxed);
    let mut name = path.file_name().unwrap_or_default().to_os_string();
    name.push(format!(".{}-{n}.tmp", std::process::id()));
    path.with_file_name(name)
}

/// Write `bytes` to `path` whole or not at all: into [`temp_beside`], then
/// renamed over it.
fn write_through_temp(path: &std::path::Path, bytes: &[u8]) -> std::io::Result<()> {
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir)?;
    }
    let tmp = temp_beside(path);
    let written = std::fs::write(&tmp, bytes).and_then(|()| std::fs::rename(&tmp, path));
    if written.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    written
}

/// A refinement as kept: every float as its bits.
fn refinement_json(r: Option<strehl_core::optics::CaRefinement>) -> serde_json::Value {
    let b = |x: f64| format!("{:016x}", x.to_bits());
    let ch = |c: strehl_core::optics::ChannelRefinement| {
        serde_json::json!([b(c.scale), b(c.translation.0), b(c.translation.1)])
    };
    serde_json::json!({
        "v": REFINEMENT_STORE_VERSION,
        "r": r.map(|r| serde_json::json!({"red": ch(r.red), "blue": ch(r.blue)})),
    })
}

/// Keep the refinement this render decided under `key` (every float as its
/// bits); a failure to write costs only the next render its preview.
pub(super) fn keep_refinement(key: &str, r: Option<strehl_core::optics::CaRefinement>) {
    let v = refinement_json(r);
    let path = refinement_path(key);
    let written = write_through_temp(&path, v.to_string().as_bytes());
    if let Err(e) = written {
        eprintln!(
            "CA refinement   : could not keep the refinement in {}: {e}",
            path.display()
        );
    }
}

/// Bump when the member-1 measurement, the depth analysis, the tile choice
/// or what the plan keeps changes: a stored plan of another version is not
/// read.
const PLAN_STORE_VERSION: u32 = 1;

/// Lane gate-windows, rule 51: the member-1 plan of a capture, kept so a
/// later render of it reads the plan instead of measuring member 1 again.
/// The plan is a pure function of every frame's member 1 (its archive's
/// SHA-256), its placement (the alignment, through `STREHL_REFINE_FRAMES`),
/// its channels' lateral-colour transforms (the profile and this render's
/// refinement), the analysis domain and the resampler, and the code
/// ([`PLAN_STORE_VERSION`]); the key is the SHA-256 of all of them. What is
/// kept is everything the measurement hands on: the tiles and their
/// reference frames, the tile maxima, and the depth map.
pub(super) struct Stored {
    w: usize,
    tiles: Vec<(usize, usize, [usize; 2])>,
    tw: usize,
    th: usize,
    tile_max: Vec<f32>,
    map: Option<DepthMap>,
}

/// The depth map kept with a plan: its grid (cell, width, height), the
/// focus plane per cell and its confidence.
pub(super) type DepthMap = (usize, usize, usize, Vec<f32>, Vec<f32>);

/// [`DepthMap`] borrowed, for writing.
type DepthMapRef<'a> = (usize, usize, usize, &'a [f32], &'a [f32]);

/// This render's key and, after a hit, its stored plan.
static STORE: Mutex<Option<(String, Option<Stored>)>> = Mutex::new(None);

fn store_lock() -> std::sync::MutexGuard<'static, Option<(String, Option<Stored>)>> {
    STORE.lock().unwrap_or_else(|e| e.into_inner())
}

fn store_path(key: &str) -> std::path::PathBuf {
    crate::align_cmd::cache_root()
        .join("member-plans")
        .join(format!("{key}.bin"))
}

/// The repairs of the samples member 1 is measured from: the hot-site map
/// and the speck test (`STREHL_HOT_SITES`, `STREHL_SITE_HITS`), and with the
/// latter the assembly, which decides whether a group is tested. Empty with
/// both off; `None` when the plan may not be kept.
fn samples_suffix(assembly: &str) -> Option<String> {
    let specks = crate::site_hits::key_suffix()?;
    let assembly = if specks.is_empty() {
        String::new()
    } else {
        format!(" assembly {assembly}")
    };
    Some(crate::hot_sites::kept_key_suffix()? + &specks + &assembly)
}

/// With the speck test on, every file of a plane's group: members 2 to 4
/// are what a hit in member 1 is judged by. Empty with it off; `None` when
/// a file is not known or not an archive.
fn witnesses(
    files: &[std::path::PathBuf],
    sha: impl Fn(&std::path::Path) -> Option<String>,
) -> Option<String> {
    if !matches!(crate::site_hits::active(), Ok(true)) {
        return Some(String::new());
    }
    if files.is_empty() {
        return None;
    }
    let all: Option<Vec<String>> = files.iter().map(|p| sha(p)).collect();
    Some(format!(" group {}", all?.join(",")))
}

/// Before the render's fold (once the alignment and the refinement are
/// set): this render's key, and the stored plan when one is kept. No key
/// (nothing kept or read) when a frame is not an archive or
/// `STREHL_SELF_FLAT` is set.
pub(super) fn prepare_store(
    paths: &[std::path::PathBuf],
    domain: PyramidDomain,
    warps: Option<&strehl_core::warpmap::WarpMap>,
    files_of: &dyn Fn(usize) -> Vec<std::path::PathBuf>,
) {
    *store_lock() = None;
    if !enabled()
        || super::ca_refine::preview_active()
        || std::env::var_os(super::self_flat::ENV).is_some()
    {
        return;
    }
    let Some(map) = warps else { return };
    let Some(build) = crate::pixel_shift_cmd::build_identity() else {
        return;
    };
    let assembly = crate::measured_assembly::Mode::from_env();
    let Some(repairs) = samples_suffix(assembly.map_or("unreadable", |m| m.name())) else {
        return;
    };
    let head = format!(
        "{domain:?} {:?} {TILE} {MARGIN} {} {:?} {:?} {}{}",
        map.resampler(),
        super::depth_guide::RECORD_CELL,
        super::depth_guide::record_sigmas(),
        strehl_core::optics::ca_refinement(),
        std::env::var("STREHL_FRAME_PARITY").unwrap_or_default(),
        repairs,
    );
    let mut frames = Vec::with_capacity(paths.len());
    for (i, p) in paths.iter().enumerate() {
        let Some(sha) = strehl_raw::archive_sha256(p) else {
            return;
        };
        let ident = strehl_raw::identity_cached(p);
        let profile =
            strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3)
                .ok()
                .flatten();
        let placed = match map.warp(i) {
            Ok(strehl_core::warpmap::FrameWarp::Placed(t)) => {
                format!("{:?}", super::frame_refine::adjust(i, *t))
            }
            Ok(_) => "refused".to_string(),
            Err(_) => return,
        };
        let Some(group) = witnesses(&files_of(i), strehl_raw::archive_sha256) else {
            return;
        };
        frames.push(format!("{sha} {placed} {profile:?}{group}"));
    }
    let key = plan_key(build, &head, &frames);
    let stored = read_store(&store_path(&key));
    if let Some(st) = &stored {
        // No preview predicted the crops when the refinement was kept too.
        optical_restore::predict_plan(&st.tiles);
    }
    if stored.is_some() {
        eprintln!(
            "optical restore : the member-1 plan of this capture is kept from an earlier render \
             (member-plans/{}); member 1 is not measured again",
            &key[..16]
        );
    }
    *store_lock() = Some((key, stored));
}

/// The member-1 plan's key: the SHA-256 of the store's version, the
/// build, the render-wide inputs (`head`: domain, resampler, tile, cell,
/// blurs, refinement, frame parity) and each frame's (its member-1
/// archive's SHA-256, its placement, its lateral-colour profile).
fn plan_key(build: &str, head: &str, frames: &[String]) -> String {
    use sha2::Digest;
    let mut h = sha2::Sha256::new();
    h.update(format!("v{PLAN_STORE_VERSION} build {build}\n{head}\n"));
    for (i, f) in frames.iter().enumerate() {
        h.update(format!("{i} {f}\n"));
    }
    h.finalize().iter().map(|b| format!("{b:02x}")).collect()
}

/// Whether this render's plan is read from the store.
pub(super) fn stored() -> bool {
    store_lock().as_ref().is_some_and(|(_, s)| s.is_some())
}

/// The stored plan, once (`depth_guide::finish_tap`).
pub(super) fn take_stored() -> Option<Stored> {
    store_lock().as_mut().and_then(|(_, s)| s.take())
}

impl Stored {
    /// Install the stored plan as [`super::depth_guide`]'s analysis of a
    /// measurement would: the tiles, the maxima, and the depth map.
    pub(super) fn install(self) -> Option<DepthMap> {
        optical_restore::install_tiles(self.w, &self.tiles);
        optical_restore::fix_plan(self.tw, self.th, self.tile_max);
        self.map
    }
}

/// Keep this render's plan under its key (after the analysis of a
/// measurement): a failure to write costs only the next render the
/// measurement.
pub(super) fn keep(
    tw: usize,
    th: usize,
    tile_max: &[f32],
    map: (usize, usize, usize, &[f32], &[f32]),
) {
    let map = Some(map);
    let Some(key) = store_lock().as_ref().map(|(k, _)| k.clone()) else {
        return;
    };
    let Some((w, tiles)) = optical_restore::planned_tiles() else {
        return;
    };
    let bytes = encode(w, &tiles, tw, th, tile_max, map);
    let path = store_path(&key);
    let written = write_through_temp(&path, &bytes);
    if let Err(e) = written {
        eprintln!(
            "optical restore : could not keep the member-1 plan in {}: {e}",
            path.display()
        );
    }
}

/// A plan as [`keep`] writes it: `GWMP`, the version, a JSON header's
/// length and the header, then the tile maxima and the depth map's two
/// planes as little-endian f32 bits.
fn encode(
    w: usize,
    tiles: &[(usize, usize, [usize; 2])],
    tw: usize,
    th: usize,
    tile_max: &[f32],
    map: Option<DepthMapRef<'_>>,
) -> Vec<u8> {
    let header = serde_json::json!({
        "w": w,
        "tiles": tiles.iter().map(|t| [t.0, t.1, t.2[0], t.2[1]]).collect::<Vec<_>>(),
        "tw": tw,
        "th": th,
        "max": tile_max.len(),
        "map": map.map(|(cw, ch, placed, _, _)| [cw, ch, placed]),
    })
    .to_string();
    let mut bytes = Vec::with_capacity(16 + header.len() + 4 * tile_max.len());
    bytes.extend_from_slice(b"GWMP");
    bytes.extend_from_slice(&PLAN_STORE_VERSION.to_le_bytes());
    bytes.extend_from_slice(&(header.len() as u32).to_le_bytes());
    bytes.extend_from_slice(header.as_bytes());
    let mut floats = |v: &[f32]| {
        for x in v {
            bytes.extend_from_slice(&x.to_bits().to_le_bytes());
        }
    };
    floats(tile_max);
    if let Some((_, _, _, depth, contrast)) = map {
        floats(depth);
        floats(contrast);
    }
    bytes
}

fn read_store(path: &std::path::Path) -> Option<Stored> {
    decode(&std::fs::read(path).ok()?)
}

fn decode(bytes: &[u8]) -> Option<Stored> {
    (bytes.get(..4)? == b"GWMP").then_some(())?;
    let word = |at: usize| -> Option<u32> {
        Some(u32::from_le_bytes(bytes.get(at..at + 4)?.try_into().ok()?))
    };
    (word(4)? == PLAN_STORE_VERSION).then_some(())?;
    let len = word(8)? as usize;
    let h: serde_json::Value = serde_json::from_slice(bytes.get(12..12 + len)?).ok()?;
    let mut at = 12 + len;
    let mut floats = |n: usize| -> Option<Vec<f32>> {
        let v = bytes
            .get(at..at + 4 * n)?
            .as_chunks::<4>()
            .0
            .iter()
            .map(|c| f32::from_bits(u32::from_le_bytes(*c)))
            .collect();
        at += 4 * n;
        Some(v)
    };
    let tiles: Vec<(usize, usize, [usize; 2])> = h["tiles"]
        .as_array()?
        .iter()
        .map(|t| {
            let t = t.as_array()?;
            let u = |k: usize| t.get(k)?.as_u64().map(|v| v as usize);
            Some((u(0)?, u(1)?, [u(2)?, u(3)?]))
        })
        .collect::<Option<_>>()?;
    let tile_max = floats(h["max"].as_u64()? as usize)?;
    let map = match &h["map"] {
        serde_json::Value::Null => None,
        m => {
            let u = |k: usize| m.get(k)?.as_u64().map(|v| v as usize);
            let (cw, ch, placed) = (u(0)?, u(1)?, u(2)?);
            let depth = floats(cw * ch)?;
            let contrast = floats(cw * ch)?;
            Some((cw, ch, placed, depth, contrast))
        }
    };
    (at == bytes.len()).then_some(())?;
    Some(Stored {
        w: h["w"].as_u64()? as usize,
        tiles,
        tw: h["tw"].as_u64()? as usize,
        th: h["th"].as_u64()? as usize,
        tile_max,
        map,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A thread that waits inside one measurement and begins another: a made render
    /// ended there ("RefCell already borrowed").
    #[test]
    fn a_measurement_may_begin_inside_another() {
        let inner = with_buffers(|outer| {
            outer.2 = vec![1.0; 3];
            let inner = with_buffers(|inner| std::mem::replace(&mut inner.2, vec![2.0]).len());
            assert_eq!(outer.2, [1.0; 3]);
            inner
        });
        assert_eq!((inner, with_buffers(|b| b.2.len())), (0, 3));
    }

    /// Lane gate-windows: every write of a store goes through its own
    /// temporary file (two writers of one key never share one), beside the
    /// store, and leaves only the store.
    #[test]
    fn each_store_write_has_its_own_temporary_file() {
        let dir = std::env::temp_dir().join(format!("gw-temp-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let path = dir.join("member-plans").join("k.bin");
        let (a, b) = (temp_beside(&path), temp_beside(&path));
        assert_ne!(a, b);
        assert_eq!(a.parent(), path.parent());
        assert!(a.to_string_lossy().ends_with(".tmp"));
        write_through_temp(&path, b"one").unwrap();
        write_through_temp(&path, b"two").unwrap();
        assert_eq!(std::fs::read(&path).unwrap(), b"two");
        let left: Vec<_> = std::fs::read_dir(path.parent().unwrap())
            .unwrap()
            .map(|e| e.unwrap().file_name())
            .collect();
        assert_eq!(left, vec![std::ffi::OsString::from("k.bin")]);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Member 1 is measured after the hot-site and the speck repair: a plan
    /// kept under either is not another render's, and with both off the key
    /// carries nothing more.
    #[test]
    fn the_member_plan_key_names_the_repairs_of_its_samples() {
        let suffix = || samples_suffix("refused").unwrap();
        assert_eq!(suffix(), "");
        let hot = crate::hot_sites::with_identity("map", suffix);
        let specks = crate::site_hits::with_reject_keys(suffix);
        let both =
            crate::hot_sites::with_identity("map", || crate::site_hits::with_reject_keys(suffix));
        assert!(!hot.is_empty() && !specks.is_empty());
        assert!(hot != specks && both != hot && both != specks);
    }

    /// With the speck test on the plan's key also names the assembly and
    /// every file of a group; with it off, neither, whatever they are.
    #[test]
    fn the_member_plan_key_names_the_assembly_and_the_witnesses_under_the_speck_test() {
        let files = |last: &str| ["a", "b", "c", last].map(std::path::PathBuf::from).to_vec();
        let sha = |p: &std::path::Path| Some(format!("sha-{}", p.display()));
        let part = |assembly: &str, last: &str| {
            samples_suffix(assembly).unwrap() + &witnesses(&files(last), sha).unwrap()
        };
        assert_eq!(part("refused", "d"), "");
        assert_eq!(part("exact", "e"), "");
        assert_eq!(witnesses(&[], |_| None).as_deref(), Some(""));
        crate::site_hits::with_reject_keys(|| {
            let key = part("refused", "d");
            assert!(
                key.ends_with(" assembly refused group sha-a,sha-b,sha-c,sha-d"),
                "{key}"
            );
            assert_ne!(part("exact", "d"), key);
            assert_ne!(part("refused", "e"), key);
            assert_eq!(witnesses(&[], sha), None);
            assert_eq!(witnesses(&files("d"), |_| None), None);
        });
    }

    /// Lane gate-windows, rule 51: the kept member-1 plan's key moves with
    /// every input it stands for: a frame's member 1 (a retaken RAW), its
    /// placement (another alignment), the render-wide inputs (here this
    /// render's refinement) and the build; and only with them.
    #[test]
    fn the_member_plan_key_moves_with_each_input() {
        let frames = vec![
            "sha-0 Similarity { a: 1 } None".to_string(),
            "sha-1 Similarity { a: 1.0001 } None".to_string(),
        ];
        let head = "domain resampler 64 4 8 refinement Some(r1) ";
        let key = plan_key("build-1", head, &frames);
        assert_eq!(key, plan_key("build-1", head, &frames));
        let mut retaken = frames.clone();
        retaken[1] = "sha-1-retaken Similarity { a: 1.0001 } None".into();
        let mut moved = frames.clone();
        moved[0] = "sha-0 Similarity { a: 1.00001 } None".into();
        for other in [
            plan_key("build-1", head, &retaken),
            plan_key("build-1", head, &moved),
            plan_key(
                "build-1",
                "domain resampler 64 4 8 refinement Some(r2) ",
                &frames,
            ),
            plan_key("build-2", head, &frames),
            plan_key("build-1", head, &frames[..1]),
        ] {
            assert_ne!(other, key);
        }
    }

    /// Lane gate-windows, rule 51: the kept refinement's key moves with a
    /// retaken RAW, a changed `STREHL_*` setting, an added argument, another
    /// alignment and another build; it does not move with an output path,
    /// the cache's own location, or a variable outside `STREHL_*`.
    #[test]
    fn the_refinement_key_moves_with_each_input_and_not_with_paths() {
        let s = |v: &[&str]| v.iter().map(|x| x.to_string()).collect::<Vec<String>>();
        let env = |v: &[(&str, &str)]| {
            v.iter()
                .map(|(k, x)| (k.to_string(), x.to_string()))
                .collect::<Vec<_>>()
        };
        let args = s(&["stack", "D:/cap", "--merge", "pyramid", "--out", "a.tiff"]);
        let base_env = env(&[
            ("STREHL_PIXEL_SHIFT", "remosaic"),
            ("STREHL_CACHE_DIR", "C:/c1"),
            ("PATH", "x"),
        ]);
        let raws = s(&["r0", "r1", "r2", "r3"]);
        let warps = s(&["Placed(t0)", "Placed(t1)"]);
        let key = refinement_key_of("b1", &args, &base_env, &raws, Some(&warps));
        // Paths and variables that do not feed it: the same key.
        let other_out = s(&["stack", "D:/cap", "--merge", "pyramid", "--out", "b.tiff"]);
        let other_cache = env(&[
            ("STREHL_PIXEL_SHIFT", "remosaic"),
            ("STREHL_CACHE_DIR", "C:/c2"),
            ("PATH", "y"),
        ]);
        assert_eq!(
            refinement_key_of("b1", &other_out, &base_env, &raws, Some(&warps)),
            key
        );
        assert_eq!(
            refinement_key_of("b1", &args, &other_cache, &raws, Some(&warps)),
            key
        );
        // Each input that feeds it: another key.
        let retaken = s(&["r0", "r1", "r2-retaken", "r3"]);
        let setting = env(&[
            ("STREHL_PIXEL_SHIFT", "remosaic"),
            ("STREHL_CACHE_DIR", "C:/c1"),
            ("STREHL_REFINE_CA", "on"),
        ]);
        let more_args = s(&["stack", "D:/cap", "--merge", "pyramid", "--limit", "8"]);
        let moved = s(&["Placed(t0)", "Placed(t1b)"]);
        for other in [
            refinement_key_of("b1", &args, &base_env, &retaken, Some(&warps)),
            refinement_key_of("b1", &args, &setting, &raws, Some(&warps)),
            refinement_key_of("b1", &more_args, &base_env, &raws, Some(&warps)),
            refinement_key_of("b1", &args, &base_env, &raws, Some(&moved)),
            refinement_key_of("b1", &args, &base_env, &raws, None),
            refinement_key_of("b2", &args, &base_env, &raws, Some(&warps)),
        ] {
            assert_ne!(other, key);
        }
    }

    /// Rule 52: what is kept under the settings' key keeps a render with the
    /// rule of relative evidence apart from one without it.
    #[test]
    fn the_kept_keys_name_relative_evidence() {
        use strehl_core::pyramid::{
            COARSE_EVIDENCE_CONTRAST_ENV, COARSE_EVIDENCE_ENV as ENV, COARSE_EVIDENCE_FINEST_ENV,
            PITS_ENV,
        };
        let key = |env: &[(String, String)]| refinement_key_of("b1", &[], env, &[], None);
        let on = (ENV.to_string(), "relative".to_string());
        let floor = (ENV.to_string(), "relative-contrast".to_string());
        let numbers = (COARSE_EVIDENCE_CONTRAST_ENV.to_string(), "0.03,0.06".into());
        let keys = [
            key(&[]),
            key(&[on]),
            key(std::slice::from_ref(&floor)),
            key(&[floor.clone(), numbers]),
            key(&[
                floor.clone(),
                (COARSE_EVIDENCE_FINEST_ENV.to_string(), "1".into()),
            ]),
            key(&[floor, (PITS_ENV.to_string(), "two-reads".into())]),
        ];
        for (i, a) in keys.iter().enumerate() {
            assert!(!keys[..i].contains(a));
        }
        for name in [
            ENV,
            COARSE_EVIDENCE_CONTRAST_ENV,
            COARSE_EVIDENCE_FINEST_ENV,
            PITS_ENV,
        ] {
            assert!(crate::highlight_fusion::plan_journal::in_fingerprint(name));
        }
    }

    /// A kept refinement reads back to the bit, and "none applied" reads
    /// back as none, not as nothing kept.
    #[test]
    fn a_kept_refinement_reads_back_to_the_bit() {
        use strehl_core::optics::{CaRefinement, ChannelRefinement};
        let r = CaRefinement {
            red: ChannelRefinement {
                scale: 3.612408527216064e-5,
                translation: (-0.010761570904704776, -0.0),
            },
            blue: ChannelRefinement {
                scale: -1.884330444488154e-5,
                translation: (-0.13978279300572607, 0.0904909337365955),
            },
        };
        let text = refinement_json(Some(r)).to_string();
        let back = refinement_from_json(&serde_json::from_str(&text).unwrap());
        assert_eq!(back, Some(Some(r)));
        assert_eq!(
            back.unwrap().unwrap().red.translation.1.to_bits(),
            (-0.0f64).to_bits()
        );
        assert_eq!(refinement_from_json(&refinement_json(None)), Some(None));
        let mut v = refinement_json(Some(r));
        v["v"] = serde_json::json!(REFINEMENT_STORE_VERSION + 1);
        assert_eq!(refinement_from_json(&v), None);
    }

    /// A kept plan reads back as written, every float's bits included (NaN
    /// for a frame not measured); a truncated or foreign file is not read.
    #[test]
    fn a_kept_plan_reads_back_as_written() {
        let tiles = vec![(128, 256, [3, 4]), (384, 256, [5, 4])];
        let max = vec![0.5, f32::NAN, -0.0, 1e-30, 7.25, 3.0];
        let (depth, contrast) = (
            vec![1.5f32, 2.5, f32::NAN, 0.0],
            vec![0.0f32, 6.0, 50.0, 1.0],
        );
        let bytes = encode(4752, &tiles, 3, 1, &max, Some((2, 2, 9, &depth, &contrast)));
        let s = decode(&bytes).expect("readable");
        assert_eq!((s.w, s.tw, s.th), (4752, 3, 1));
        assert_eq!(s.tiles, tiles);
        let bits = |v: &[f32]| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert_eq!(bits(&s.tile_max), bits(&max));
        let (cw, ch, placed, d, c) = s.map.expect("map");
        assert_eq!((cw, ch, placed), (2, 2, 9));
        assert_eq!((bits(&d), bits(&c)), (bits(&depth), bits(&contrast)));
        assert!(decode(&bytes[..bytes.len() - 1]).is_none());
        let mut other = bytes.clone();
        other[4] ^= 1;
        assert!(decode(&other).is_none());
    }

    /// The CPU's tile maxima read each tile's crop on all four planes, and
    /// only it: a sample just outside the margin is not counted, one just
    /// inside is, and an edge tile's crop is clipped to the plane.
    #[test]
    fn a_tile_maximum_reads_its_crop_and_nothing_else() {
        let (w, h, tile, margin) = (12, 8, 4, 1);
        let mut planes = vec![vec![0.0f32; w * h]; 4];
        // Tile (1, 0) covers x 4..8, crop x 3..9, y 0..5.
        planes[3][2 * w + 8] = 5.0; // inside the margin
        planes[0][5 * w + 5] = 9.0; // row 5: outside tile (1, 0)'s crop
        let m = tile_max(&planes, w, h, tile, margin);
        assert_eq!(m.len(), 3 * 2);
        assert_eq!(m[1], 5.0);
        // Tile (1, 1) (y 4..8, crop y 3..8) holds row 5.
        assert_eq!(m[3 + 1], 9.0);
        // Tile (0, 0): crop x 0..5 clipped at the left, y 0..5: nothing.
        assert_eq!(m[0], 0.0);
    }
}

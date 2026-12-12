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
    }
}

/// Switch the member-1 plan on for this render: under windows-first, when
/// the render would restore. Off, nothing here runs and nothing is kept.
pub(super) fn enable_if_requested(opts: &MergeOptions) -> Result<Option<Enabled>> {
    use crate::pixel_shift_cmd::OffsetsMode;
    if OffsetsMode::from_env()? != OffsetsMode::WindowsFirst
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
    if !enabled() {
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
        CPU.with(|c| -> Result<(usize, usize, [Vec<f32>; 2], Vec<f32>)> {
            let mut c = c.borrow_mut();
            let (s, planes, luma) = &mut *c;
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

#[cfg(test)]
mod tests {
    use super::*;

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

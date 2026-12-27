//! Laplacian-pyramid (multi-band) merging.
//!
//! # Why this module exists
//!
//! The shipped merge is a **per-pixel selection followed by a gather**: a focus
//! measure is computed in a fixed window, one winner frame is elected per
//! pixel, the winner field is regularised, and the output pixel is taken from
//! the elected frame. That has one structural property which no amount of
//! tuning removes:
//!
//! > wherever the elected frame changes, the output has a **discontinuity at
//! > every spatial frequency at once**, including the low frequencies.
//!
//! A step in the low frequencies is exactly what a "cut-out sticker" rim is,
//! and it is what the eye finds first in a print. The subject detail can be
//! perfect and the frame is still unusable.
//!
//! A multi-band merge cannot produce that artefact, for a reason that is
//! structural rather than empirical:
//!
//! * the image is split into octave bands, and each band is merged separately;
//! * the **weights are themselves band-limited**, because they are formed from
//!   a smoothed statistic at that band's own scale and, at coarse levels, live
//!   on a grid that is 2^k times coarser than the output;
//! * so a selection error at level `k` can only inject an error whose spatial
//!   extent and amplitude are those of level `k`. A wrong choice in the finest
//!   band is a faint, high-frequency blemish. There is **no path** by which it
//!   becomes a hard low-frequency step.
//!
//! This is the most widely deployed anti-seam technique in image compositing
//! (Burt & Adelson 1983, "A multiresolution spline with application to image
//! mosaics") and it is what focus-stacking products mean by "pyramid" or
//! "PMax" methods.
//!
//! # What this module adds over a textbook pyramid stacker
//!
//! A naive pyramid stacker takes, at each coefficient, the frame with the
//! largest `|L|`. That is a maximum over `n` noisy numbers, so **in a flat
//! region it reliably selects the frame whose noise happened to be largest**.
//! The result is the blotchy, high-contrast mottle that this project has been
//! burned by before, and it is worse the deeper the stack.
//!
//! This module refuses to select on evidence the calibrated sensor noise model
//! says is not there. Every band coefficient is compared against the noise
//! floor **at that band's scale**, propagated from the same per-pixel
//! `sigma^2(S) = g*S + (RN*g)^2` relation that gates the shipped merge. Where
//! no frame's band energy clears the floor, the merge falls back to the plain
//! mean across frames — which is not a compromise but the *correct* estimator
//! when there is no information: it is the only operation that gets below
//! single-frame noise.
//!
//! # Streaming
//!
//! Real stacks here are 20-300 frames at 33 MP. Holding every frame's pyramid
//! is not an option. Every accumulator in [`BandMerge`] is a **sum**, so the
//! merge is a fold: build one frame's pyramid, accumulate, drop it. [`BandMerge::absorb`]
//! lets a caller run several accumulators over disjoint frame chunks in
//! parallel and combine them. The mathematical result is the same, but the
//! floating-point bits are not: changing chunk boundaries changes the
//! association of the sums. A caller that promises byte reproducibility must
//! therefore keep those boundaries canonical.
//!
//! Spatial operators are parallel over independent destination samples. That
//! gives a caller useful thread-level parallelism without changing the order
//! in which any one coefficient sees frames. Frame chunking remains a caller
//! decision because it owns the much larger decode and warp working sets.

#[path = "session-fusion.rs"]
pub mod session_fusion;

use std::sync::{Mutex, OnceLock};

use crate::noise::NoiseModel;
use rayon::prelude::*;

#[path = "pyramid-depth-guide.rs"]
mod depth_guide;
#[path = "pyramid-observer.rs"]
mod observer;
#[path = "pyramid-one-exposure.rs"]
mod one_exposure;
#[path = "pyramid-pit-floors.rs"]
mod pit_floors;
#[path = "pyramid-relative-evidence.rs"]
mod relative_evidence;
#[path = "pyramid-window.rs"]
mod window;
pub use depth_guide::DepthGuide;
pub use observer::{AccumulatorObservation, BandObservation, FoldPhase, MergeObserver};
pub use one_exposure::{
    Form as OneExposureForm, ONE_EXPOSURE_ENV, OneExposure, one_exposure_default,
};
pub use pit_floors::{
    Extremes, FirstRead, Mended, PITS_ENV, PitMode, PitRead, PitSums, PitWeighing, PlaneIn,
    SiteNoise, pits_default,
};
pub use relative_evidence::{
    COARSE_EVIDENCE_CONTRAST_ENV, COARSE_EVIDENCE_ENV, COARSE_EVIDENCE_FINEST_ENV,
    RelativeEvidence, coarse_evidence_default,
};
pub use window::Watch;

#[cfg(feature = "temporal-energy")]
#[path = "temporal-energy.rs"]
pub mod temporal_energy;

#[cfg(feature = "m194h-pedestal-causality")]
pub mod m194h {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/m194h-pedestal-causality/core-hook.rs"
    ));
}

#[cfg(feature = "native-sensor-transfer")]
pub mod native_sensor_transfer {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-sensor-transfer/source/core-hook.rs"
    ));
}

#[cfg(feature = "native-green-cue")]
pub mod native_green_cue {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-green-cue/implementation.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod correction_variance_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-correction-variance/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod donor_consistency_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/donor-consistency/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod shared_source_field_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/shared-source-field/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod cross_scale_source_prior_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/cross-scale-source-prior/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod garnet_spatial_trace {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/garnet-spatial-trace/core-observer.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod optical_support_veto_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/optical-support-veto/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod rb_own_guide_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/rb-own-guide/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod real_source_contributions {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/real-source-contributions/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod band_source_agreement_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/band-source-agreement/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod chip_shared_source_observation_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chip-shared-source-observation/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod rb_residual_guard_diagnostic {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/rb-residual-guard/core-bridge.rs"
    ));
}

#[cfg(feature = "native-correction-variance")]
pub mod fine_support_candidate {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/fine-support-guidance/core-candidate.rs"
    ));
}

/// The 5-tap binomial generating kernel, `[1, 4, 6, 4, 1] / 16`.
///
/// Burt & Adelson's `a = 0.4` member of the generating-kernel family, which is
/// the one that is exactly binomial. It is chosen here for the usual reasons —
/// separable, non-negative (so no ringing is manufactured by the operator
/// itself), unit DC gain — plus one that matters specifically for this
/// application: it is the widest kernel whose support is still small enough
/// that a level's coefficients depend on a genuinely *local* neighbourhood, so
/// a depth boundary cannot influence a coefficient many pixels away.
pub const KERNEL: [f32; 5] = [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0];

/// Dimensions of one pyramid level.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LevelSize {
    pub width: usize,
    pub height: usize,
}

impl LevelSize {
    pub const fn pixels(&self) -> usize {
        self.width * self.height
    }

    /// The size of the next coarser level. Ceiling division, so an odd
    /// dimension keeps its last sample rather than dropping it.
    pub const fn reduced(&self) -> LevelSize {
        LevelSize {
            width: self.width.div_ceil(2),
            height: self.height.div_ceil(2),
        }
    }
}

/// The size of every level of a pyramid with `bands` Laplacian levels.
///
/// Returns `bands + 1` entries: levels `0..bands` are the Laplacian bands and
/// the last is the base (coarsest Gaussian residual).
///
/// Levels stop early if a further reduction would take a dimension below
/// [`MIN_LEVEL_EXTENT`], because a 3-pixel-wide band carries no usable
/// selection signal and its border handling would dominate it.
pub fn level_sizes(width: usize, height: usize, bands: usize) -> Vec<LevelSize> {
    let mut out = vec![LevelSize { width, height }];
    for _ in 0..bands {
        let next = out[out.len() - 1].reduced();
        if next.width < MIN_LEVEL_EXTENT || next.height < MIN_LEVEL_EXTENT {
            break;
        }
        out.push(next);
    }
    out
}

/// Smallest dimension a pyramid level may have.
///
/// The 5-tap kernel reads two samples either side, so below this the level is
/// mostly border-replicated and its statistics stop meaning anything.
pub const MIN_LEVEL_EXTENT: usize = 8;

/// Default number of Laplacian bands.
///
/// Seven octaves takes a 3516 x 2344 quad plane down to a 28 x 19 base. That is
/// deliberately deep: the whole point of the exercise is that the **low**
/// frequencies must be blended rather than switched, and stopping at four or
/// five levels leaves a band at ~100 px scale still being selected, which is
/// visible as exactly the halo this is meant to remove.
pub const DEFAULT_BANDS: usize = 7;

// ---------------------------------------------------------------------------
// the two operators
// ---------------------------------------------------------------------------

/// `REDUCE`: blur with [`KERNEL`] and decimate by two.
///
/// Borders replicate. Replication is the right choice here rather than
/// reflection or zero-padding: the merge runs on registered frames whose
/// outermost pixels are already the least trustworthy, and zero-padding would
/// manufacture a huge artificial gradient all the way round the frame that the
/// selection statistic would then treat as detail.
///
/// `scratch` must hold at least `dst_size.width * src_size.height` floats.
pub fn reduce(src: &[f32], src_size: LevelSize, dst: &mut [f32], scratch: &mut [f32]) {
    let dst_size = src_size.reduced();
    assert_eq!(
        src.len(),
        src_size.pixels(),
        "reduce: source is not level-sized"
    );
    assert_eq!(
        dst.len(),
        dst_size.pixels(),
        "reduce: destination is not level-sized"
    );
    let (sw, sh) = (src_size.width, src_size.height);
    let dw = dst_size.width;
    assert!(scratch.len() >= dw * sh, "reduce: scratch is too small");

    // Horizontal: sw -> dw, all sh rows. Rows are independent; each output
    // sample retains the exact serial tap order.
    scratch[..dw * sh]
        .par_chunks_mut(dw)
        .enumerate()
        .for_each(|(y, out)| {
            let row = &src[y * sw..y * sw + sw];
            for (x, o) in out.iter_mut().enumerate() {
                let c = 2 * x;
                let mut acc = 0.0f32;
                for (t, k) in KERNEL.iter().enumerate() {
                    let sx = clamp_tap(c, t, sw);
                    acc += k * row[sx];
                }
                *o = acc;
            }
        });
    // Vertical: sh -> dh.
    dst.par_chunks_mut(dw).enumerate().for_each(|(y, out)| {
        let c = 2 * y;
        out.fill(0.0);
        for (t, k) in KERNEL.iter().enumerate() {
            let sy = clamp_tap(c, t, sh);
            let row = &scratch[sy * dw..sy * dw + dw];
            for (o, v) in out.iter_mut().zip(row) {
                *o += k * v;
            }
        }
    });
}

/// `dst.copy_from_slice(src)` in parallel chunks. A serial 33 MB copy opened
/// every level-0 pyramid build and showed up as a floor on the fold's speed.
fn par_copy(dst: &mut [f32], src: &[f32]) {
    assert_eq!(dst.len(), src.len(), "par_copy: lengths differ");
    const CHUNK: usize = 1 << 16;
    dst.par_chunks_mut(CHUNK)
        .zip(src.par_chunks(CHUNK))
        .for_each(|(d, s)| d.copy_from_slice(s));
}

/// Index of tap `t` (of 5, centred) at centre `c`, clamped into `0..n`.
#[inline]
fn clamp_tap(c: usize, t: usize, n: usize) -> usize {
    let i = c as isize + t as isize - 2;
    i.clamp(0, n as isize - 1) as usize
}

/// `EXPAND`: upsample by two and interpolate with [`KERNEL`].
///
/// Implemented as an explicit two-phase filter rather than "insert zeros,
/// convolve, multiply by four", because that form makes the two properties this
/// merge depends on checkable by inspection:
///
/// * the **even** phase is `[1, 6, 1] / 8` and the **odd** phase is
///   `[1, 1] / 2`. Both sum to one, so a constant expands to itself exactly and
///   no DC step can be introduced by the operator.
/// * both phases reproduce a linear ramp exactly, so the operator adds no
///   curvature of its own to a smooth region.
///
/// `dst_size` must be either `2 * src` or `2 * src - 1` per axis — i.e. it must
/// be a size whose [`LevelSize::reduced`] is `src_size`.
///
/// `scratch` must hold at least `dst_size.width * src_size.height` floats.
pub fn expand(
    src: &[f32],
    src_size: LevelSize,
    dst: &mut [f32],
    dst_size: LevelSize,
    scratch: &mut [f32],
) {
    assert_eq!(
        src.len(),
        src_size.pixels(),
        "expand: source is not level-sized"
    );
    assert_eq!(
        dst.len(),
        dst_size.pixels(),
        "expand: destination is not level-sized"
    );
    assert_eq!(
        dst_size.reduced(),
        src_size,
        "expand: destination does not reduce to the source size"
    );
    let (sh, dw) = (src_size.height, dst_size.width);
    expand_rows(src, src_size, dw, scratch);
    dst.par_chunks_mut(dw).enumerate().for_each(|(y, out)| {
        if y % 2 == 0 {
            let c = y / 2;
            let a = &scratch[clamp_idx(c as isize - 1, sh) * dw..][..dw];
            let b = &scratch[c * dw..][..dw];
            let d = &scratch[clamp_idx(c as isize + 1, sh) * dw..][..dw];
            for (i, o) in out.iter_mut().enumerate() {
                *o = 0.125 * a[i] + 0.75 * b[i] + 0.125 * d[i];
            }
        } else {
            let c = y / 2;
            let a = &scratch[c * dw..][..dw];
            let b = &scratch[clamp_idx(c as isize + 1, sh) * dw..][..dw];
            for (i, o) in out.iter_mut().enumerate() {
                *o = 0.5 * (a[i] + b[i]);
            }
        }
    });
}

/// `expand`'s horizontal pass: every source row upsampled to `dw` columns.
fn expand_rows(src: &[f32], src_size: LevelSize, dw: usize, scratch: &mut [f32]) {
    let (sw, sh) = (src_size.width, src_size.height);
    assert!(scratch.len() >= dw * sh, "expand: scratch is too small");
    scratch[..dw * sh]
        .par_chunks_mut(dw)
        .enumerate()
        .for_each(|(y, out)| {
            let row = &src[y * sw..y * sw + sw];
            for (x, o) in out.iter_mut().enumerate() {
                *o = expand_tap(row, sw, x);
            }
        });
}

/// `dst = base - expand(src)`, or `dst -= expand(src)` when `base` is `None`,
/// without materialising the expanded level.
///
/// The expanded value is the same expression [`expand`] stores, and a store
/// and reload of an `f32` is exact, so subtracting it here gives the same bits
/// as expanding into a buffer and subtracting that. What it saves is writing
/// and re-reading one full level -- the largest single traffic item in a
/// Laplacian build.
fn expand_subtract(
    src: &[f32],
    src_size: LevelSize,
    base: Option<&[f32]>,
    dst: &mut [f32],
    dst_size: LevelSize,
    scratch: &mut [f32],
) {
    assert_eq!(
        src.len(),
        src_size.pixels(),
        "expand: source is not level-sized"
    );
    assert_eq!(
        dst.len(),
        dst_size.pixels(),
        "expand: destination is not level-sized"
    );
    assert_eq!(
        dst_size.reduced(),
        src_size,
        "expand: destination does not reduce to the source size"
    );
    if let Some(base) = base {
        assert_eq!(base.len(), dst.len(), "expand: base is not level-sized");
    }
    let (sh, dw) = (src_size.height, dst_size.width);
    expand_rows(src, src_size, dw, scratch);
    let scratch = &scratch[..dw * sh];
    dst.par_chunks_mut(dw).enumerate().for_each(|(y, out)| {
        let row = |r: usize| &scratch[r * dw..][..dw];
        let base_row = base.map(|b| &b[y * dw..][..dw]);
        let c = y / 2;
        if y % 2 == 0 {
            let (a, b, d) = (
                row(clamp_idx(c as isize - 1, sh)),
                row(c),
                row(clamp_idx(c as isize + 1, sh)),
            );
            match base_row {
                Some(s) => {
                    for (i, o) in out.iter_mut().enumerate() {
                        *o = s[i] - (0.125 * a[i] + 0.75 * b[i] + 0.125 * d[i]);
                    }
                }
                None => {
                    for (i, o) in out.iter_mut().enumerate() {
                        *o -= 0.125 * a[i] + 0.75 * b[i] + 0.125 * d[i];
                    }
                }
            }
        } else {
            let (a, b) = (row(c), row(clamp_idx(c as isize + 1, sh)));
            match base_row {
                Some(s) => {
                    for (i, o) in out.iter_mut().enumerate() {
                        *o = s[i] - 0.5 * (a[i] + b[i]);
                    }
                }
                None => {
                    for (i, o) in out.iter_mut().enumerate() {
                        *o -= 0.5 * (a[i] + b[i]);
                    }
                }
            }
        }
    });
}

#[inline]
fn clamp_idx(i: isize, n: usize) -> usize {
    i.clamp(0, n as isize - 1) as usize
}

#[inline]
fn expand_tap(row: &[f32], n: usize, x: usize) -> f32 {
    let c = x / 2;
    if x % 2 == 0 {
        0.125 * row[clamp_idx(c as isize - 1, n)]
            + 0.75 * row[c]
            + 0.125 * row[clamp_idx(c as isize + 1, n)]
    } else {
        0.5 * (row[c] + row[clamp_idx(c as isize + 1, n)])
    }
}

// ---------------------------------------------------------------------------
// pyramids
// ---------------------------------------------------------------------------

/// A Laplacian pyramid: `bands` difference levels plus a base residual.
///
/// `data[k]` is level `k`; the last entry is the base. [`Pyramid::collapse`]
/// inverts the decomposition exactly (to float rounding).
#[derive(Debug, Clone)]
pub struct Pyramid {
    sizes: Vec<LevelSize>,
    data: Vec<Vec<f32>>,
}

impl Pyramid {
    /// An all-zero pyramid with the given level sizes.
    pub fn zeros(sizes: &[LevelSize]) -> Self {
        Self {
            sizes: sizes.to_vec(),
            data: sizes.iter().map(|s| vec![0.0; s.pixels()]).collect(),
        }
    }

    pub fn sizes(&self) -> &[LevelSize] {
        &self.sizes
    }

    /// Number of levels, Laplacian bands **plus** the base.
    pub fn levels(&self) -> usize {
        self.sizes.len()
    }

    /// Number of Laplacian bands, i.e. every level except the base.
    pub fn bands(&self) -> usize {
        self.sizes.len() - 1
    }

    pub fn level(&self, k: usize) -> &[f32] {
        &self.data[k]
    }

    pub fn level_mut(&mut self, k: usize) -> &mut [f32] {
        &mut self.data[k]
    }

    /// Total float count across every level. `~4/3` of the base image.
    pub fn floats(&self) -> usize {
        self.sizes.iter().map(LevelSize::pixels).sum()
    }

    /// Decompose `src` into this pyramid, reusing its allocation.
    pub fn build(&mut self, src: &[f32], ws: &mut Workspace) {
        self.build_shown(src, ws, |_| ());
    }

    /// [`Self::build`], which shows its levels to `shown` while those from 1 on
    /// are still Gaussian. Level 0 is not written yet at that point.
    fn build_shown(&mut self, src: &[f32], ws: &mut Workspace, shown: impl FnOnce(&[Vec<f32>])) {
        assert_eq!(
            src.len(),
            self.sizes[0].pixels(),
            "pyramid: source is not level-0 sized"
        );
        let n = self.levels();
        if n == 1 {
            par_copy(&mut self.data[0], src);
            return;
        }
        // Gaussian levels first, into the pyramid's own storage. Level 1 is
        // reduced straight from the source: level 0 is never a plain copy, it
        // is formed below as the source minus the expanded level 1.
        reduce(src, self.sizes[0], &mut self.data[1], &mut ws.scratch);
        for k in 2..n {
            let (lo, hi) = self.data.split_at_mut(k);
            reduce(&lo[k - 1], self.sizes[k - 1], &mut hi[0], &mut ws.scratch);
        }
        shown(&self.data);
        // Then the differences, **fine to coarse**, so that when level `k` is
        // differenced its source `k+1` is still a Gaussian. Running this the
        // other way round expands an already-differenced level and silently
        // produces a pyramid that does not reconstruct. Each difference is
        // fused with its expansion (see `expand_subtract`).
        for k in 0..n - 1 {
            let (lo, hi) = self.data.split_at_mut(k + 1);
            let base = (k == 0).then_some(src);
            expand_subtract(
                &hi[0],
                self.sizes[k + 1],
                base,
                &mut lo[k],
                self.sizes[k],
                &mut ws.scratch,
            );
        }
    }

    /// The pre-fusion build, kept verbatim as the bit-identity reference.
    #[cfg(test)]
    fn build_reference(&mut self, src: &[f32], ws: &mut Workspace) {
        let n = self.levels();
        self.data[0].copy_from_slice(src);
        for k in 1..n {
            let (lo, hi) = self.data.split_at_mut(k);
            reduce(&lo[k - 1], self.sizes[k - 1], &mut hi[0], &mut ws.scratch);
        }
        for k in 0..n - 1 {
            let px = self.sizes[k].pixels();
            expand(
                &self.data[k + 1],
                self.sizes[k + 1],
                &mut ws.expanded[..px],
                self.sizes[k],
                &mut ws.scratch,
            );
            self.data[k]
                .iter_mut()
                .zip(&ws.expanded[..px])
                .for_each(|(d, e)| *d -= e);
        }
    }

    /// Rebuild the level-0 image from the bands and the base.
    pub fn collapse(&self, ws: &mut Workspace) -> Vec<f32> {
        self.collapse_with(ws, |_, _| {})
    }

    /// Reconstruct with an optional bound after each level's addition.
    ///
    /// One output allocation alternates with the workspace's existing expansion
    /// buffer. Only the active prefix is read: the rest is scratch left over
    /// from a smaller level. Swapping buffers avoids copying or allocating every
    /// expanded level, without changing expand/add/bound arithmetic or order.
    fn collapse_with(
        &self,
        ws: &mut Workspace,
        mut bound: impl FnMut(&mut [f32], usize),
    ) -> Vec<f32> {
        let n = self.levels();
        // Both buffers retain the caller's maximum working extent. Otherwise
        // an odd number of swaps on a smaller pyramid shrinks the workspace
        // and a later reconstruction at its original size can panic.
        let mut acc = vec![0.0; self.sizes[0].pixels().max(ws.expanded.len())];
        let base_px = self.sizes[n - 1].pixels();
        acc[..base_px].copy_from_slice(&self.data[n - 1]);
        bound(&mut acc[..base_px], n - 1);
        for k in (0..n - 1).rev() {
            let px = self.sizes[k].pixels();
            expand(
                &acc[..self.sizes[k + 1].pixels()],
                self.sizes[k + 1],
                &mut ws.expanded[..px],
                self.sizes[k],
                &mut ws.scratch,
            );
            ws.expanded[..px]
                .par_iter_mut()
                .zip(&self.data[k])
                .for_each(|(a, l)| *a += l);
            bound(&mut ws.expanded[..px], k);
            std::mem::swap(&mut acc, &mut ws.expanded);
        }
        // A caller may provide a workspace sized for a larger photograph.
        acc.truncate(self.sizes[0].pixels());
        acc
    }

    /// Build the **Gaussian** pyramid of `src` in place — every level holds a
    /// blurred, decimated copy rather than a difference.
    ///
    /// Used for fields that are not images and must not be differenced: the
    /// per-pixel noise variance, and any weight field a caller wants carried to
    /// coarser grids.
    pub fn build_gaussian(&mut self, src: &[f32], ws: &mut Workspace) {
        assert_eq!(
            src.len(),
            self.sizes[0].pixels(),
            "pyramid: source is not level-0 sized"
        );
        par_copy(&mut self.data[0], src);
        for k in 1..self.levels() {
            let (lo, hi) = self.data.split_at_mut(k);
            reduce(&lo[k - 1], self.sizes[k - 1], &mut hi[0], &mut ws.scratch);
        }
    }

    /// A field already in level 0 ([`Self::level_mut`]`(0)`) that is not to be
    /// split: all of it stays there, and every coarser level is zero. It
    /// collapses to itself, as [`Self::build_in_place`]'s levels do.
    fn keep_whole(&mut self) {
        for level in &mut self.data[1..] {
            level.fill(0.0);
        }
    }

    /// [`Self::build`] for a source a caller already wrote into level 0
    /// ([`Self::level_mut`]`(0)`): the same operators in the same order, so
    /// the same bits, without a separate source plane. Level 0 becomes
    /// `source - expand(level 1)` in place, which is the expression `build`
    /// stores (see `expand_subtract`).
    pub fn build_in_place(&mut self, ws: &mut Workspace) {
        let n = self.levels();
        for k in 1..n {
            let (lo, hi) = self.data.split_at_mut(k);
            reduce(&lo[k - 1], self.sizes[k - 1], &mut hi[0], &mut ws.scratch);
        }
        for k in 0..n.saturating_sub(1) {
            let (lo, hi) = self.data.split_at_mut(k + 1);
            expand_subtract(
                &hi[0],
                self.sizes[k + 1],
                None,
                &mut lo[k],
                self.sizes[k],
                &mut ws.scratch,
            );
        }
    }
}

// ---------------------------------------------------------------------------
// site lift
// ---------------------------------------------------------------------------

/// The twelve-plane (colour-carry) merge's slots of one colour's four
/// photosites, in site order `(0,0), (1,0), (0,1), (1,1)`: red, green, blue.
///
/// The plane order is the CLI's `BAND_PLANE_OFFSETS` followed by its
/// `CARRIED_SITES`; a test there derives this table from those constants.
/// While a merge lifts, a colour's slots hold `LL, LH, HL, HH` in this order
/// (green's `LL` is slot 4). See `docs/proposals/2026-12-site-lift-fold-spec.md`.
pub const SITE_LIFT_SLOTS: [[usize; 4]; 3] = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]];

/// The plane count of a merge the site lift applies to.
pub const SITE_LIFT_PLANES: usize = 12;

/// Environment switch for the site lift: `on` or `off`.
///
/// A twelve-plane merge folds each colour's four site planes, which are one
/// image sampled half a photosite either side of the quad centre, under one
/// weight map. Folded as they are, the merged site-to-site differences miss
/// the change of the weights over that half photosite, which leaves a
/// period-2 pattern where the fold hands over between frames across a steep
/// ramp (the four-shot zipper). With the lift, each colour is folded as its
/// quad mean and three details from which the mean's own gradient has been
/// taken out, and the prediction is put back from the merged mean after the
/// collapse. Weights, election and hull bounds do not change.
///
/// Unset is on (the default since spec W7, after the real-stack proof and
/// the rule-51 timings); `off` folds the site planes as supplied, as before.
/// Any other value is refused, for [`HULL_ENV`]'s reason.
pub const SITE_LIFT_ENV: &str = "STREHL_SITE_LIFT";

/// Whether twelve-plane merges lift their site planes, honouring
/// [`SITE_LIFT_ENV`].
#[must_use]
pub fn site_lift_default() -> bool {
    static CACHED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        site_lift_from(std::env::var(SITE_LIFT_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn site_lift_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    lift_switch_from(SITE_LIFT_ENV, var, true)
}

/// Environment switch for how a site-lifted merge folds a colour's three
/// differences between its sites: `sizes` or `whole`.
///
/// `sizes` (unset) splits each difference into the pyramid's sizes, as the
/// mean is split, and every size elects its own frames. A frame's sizes of
/// one difference cancel wherever the difference itself is nothing, beside a
/// glint for example; elected from different frames they do not, and what is
/// left of a coarse size is one offset between neighbouring sites over many
/// quads: a net of one pixel on and one off (MEASURED on the green scarab,
/// `experiments/quality-fixes-2026-12-18/qf-glintnet.md`). It shows beside
/// light over the long exposure's white, which a shorter exposure filled in:
/// the brighter the light, the larger the pieces that must cancel.
///
/// `whole` does not split them. A difference between two sites of one quad is
/// detail of the finest size, so each frame's whole difference is folded with
/// that size's weights: a weighted mean of what the frames hold there, which
/// nothing coarse can offset. The mean of the four sites, the weights, the
/// election and the hull stay as they are. Twelve planes only.
///
/// An experiment, off by default and not timed. Any other value is refused.
pub const SITE_DETAIL_ENV: &str = "STREHL_SITE_LIFT_DETAIL";

/// Whether a lifted twelve-plane merge keeps its differences whole, honouring
/// [`SITE_DETAIL_ENV`].
#[must_use]
pub fn site_detail_whole_default() -> bool {
    static CACHED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        site_detail_from(std::env::var(SITE_DETAIL_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn site_detail_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    match var {
        Err(_) => Ok(false),
        Ok(raw) => match raw.trim() {
            "sizes" => Ok(false),
            "whole" => Ok(true),
            other => Err(format!(
                "{SITE_DETAIL_ENV}={other:?} is not one of sizes, whole"
            )),
        },
    }
}

/// [`site_detail_from`] beside [`SITE_LIFT_ENV`]: `whole` without the lift
/// would do nothing, and is refused.
fn site_detail_beside(
    detail: Result<String, std::env::VarError>,
    lifted: bool,
) -> Result<bool, String> {
    let whole = site_detail_from(detail)?;
    if whole && !lifted {
        return Err(format!(
            "{SITE_DETAIL_ENV}=whole needs the site lift, and {SITE_LIFT_ENV}=off turns it off"
        ));
    }
    Ok(whole)
}

/// Whether slot `c` of a site-lifted twelve-plane merge holds a difference
/// (`LH`, `HL` or `HH`) and not a colour's mean ([`SITE_LIFT_SLOTS`]).
#[must_use]
pub fn is_site_detail(c: usize) -> bool {
    SITE_LIFT_SLOTS.iter().any(|slots| slots[1..].contains(&c))
}

/// An `on` / `off` lift switch; `unset` when the variable is absent.
fn lift_switch_from(
    name: &str,
    var: Result<String, std::env::VarError>,
    unset: bool,
) -> Result<bool, String> {
    match var {
        Err(_) => Ok(unset),
        Ok(raw) => match raw.trim() {
            "on" => Ok(true),
            "off" => Ok(false),
            other => Err(format!("{name}={other:?} is not one of on, off")),
        },
    }
}

/// The four-plane (Bayer) merge's two green slots, sites `(1,0)` and
/// `(0,1)` (the CLI's `BAND_PLANE_OFFSETS`; the decoder accepts RGGB only).
/// While such a merge lifts, slot 1 holds the pair's mean and slot 2 half
/// their difference.
pub const GREEN_PAIR_SLOTS: [usize; 2] = [1, 2];

/// The plane count of a merge the green-pair lift applies to.
pub const GREEN_PAIR_PLANES: usize = 4;

/// Environment switch for the green-pair lift: `on` or `off`.
///
/// A four-plane merge folds its two green sites, one image sampled half a
/// photosite apart along each axis, under one weight map, as the twelve-plane
/// merge folds a colour's four sites ([`SITE_LIFT_ENV`]), and the merged
/// green pair misses the weights' change across that offset: a checker in
/// green where the fold hands over between frames across a steep ramp
/// (MEASURED on the ladder scarab folded four-plane: up to 85 % of a dark
/// level against 0.2 % in one frame). With the lift, green is folded as the
/// pair's mean and half their difference, from which the part the mean's
/// gradient predicts has been taken out and is put back from the merged mean
/// after the collapse. Red, blue, weights, election and hull bounds do not
/// change.
///
/// Unset is on (the default since the real-stack proof and the rule-51
/// timings); `off` folds the pair as supplied, as before. Any other value is
/// refused, for [`HULL_ENV`]'s reason.
pub const GREEN_PAIR_ENV: &str = "STREHL_GREEN_PAIR_LIFT";

/// Whether four-plane merges lift their green pair, honouring
/// [`GREEN_PAIR_ENV`].
#[must_use]
pub fn green_pair_default() -> bool {
    static CACHED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        green_pair_from(std::env::var(GREEN_PAIR_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn green_pair_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    lift_switch_from(GREEN_PAIR_ENV, var, true)
}

/// The switch that decides the lift of a merge of `planes` planes, if any.
fn lift_env(planes: usize) -> Option<&'static str> {
    match planes {
        SITE_LIFT_PLANES => Some(SITE_LIFT_ENV),
        GREEN_PAIR_PLANES => Some(GREEN_PAIR_ENV),
        _ => None,
    }
}

/// One green pair as its mean and half its difference; powers of two, so
/// the GPU kernel `site_haar` (pair mode) gives the same bits.
#[inline]
fn pair_haar(a: f32, b: f32) -> [f32; 2] {
    [0.5 * (a + b), 0.5 * (a - b)]
}

/// The inverse of [`pair_haar`].
#[inline]
fn pair_unhaar(m: f32, d: f32) -> [f32; 2] {
    [m + d, m - d]
}

/// [`site_predict_row`] for a green pair: the sites sit at `(+1/2, 0)` and
/// `(0, +1/2)` quads, so a smooth mean `m` makes half their difference a
/// quarter of `gx - gy`, which is an eighth of the difference of `m`'s
/// central differences. Exact for a quadratic field (the pair is symmetric
/// about its mean's position).
#[inline]
fn pair_predict_row([up, mid, down]: [&[f32]; 3], d: &mut [f32], restore: bool) {
    let w = mid.len();
    for x in 0..w {
        let (xm, xp) = (x.saturating_sub(1), (x + 1).min(w - 1));
        let p = 0.125 * ((mid[xp] - mid[xm]) - (down[x] - up[x]));
        if restore {
            d[x] += p;
        } else {
            d[x] -= p;
        }
    }
}

/// The green-pair lift's forward step: `src` holds the sites `(1,0)` and
/// `(0,1)` (level-0, `w x h` quads), `dst` receives the mean and half the
/// difference with the prediction taken out, in one pass as
/// [`site_lift_forward_with`].
fn pair_lift_forward_with(
    [a, b]: [&[f32]; 2],
    [m, d]: [&mut [f32]; 2],
    w: usize,
    h: usize,
    predict: bool,
) {
    let n = w * h;
    assert!(
        a.len() == n && b.len() == n && m.len() == n && d.len() == n,
        "green-pair lift: a plane is not {w} x {h}"
    );
    m.par_chunks_mut(w)
        .zip(d.par_chunks_mut(w))
        .enumerate()
        .for_each_init(
            || vec![0f32; if predict { 2 * w } else { 0 }],
            |near, (y, (m, d))| {
                let i0 = y * w;
                for x in 0..w {
                    [m[x], d[x]] = pair_haar(a[i0 + x], b[i0 + x]);
                }
                if predict {
                    let (up, down) = near.split_at_mut(w);
                    let (u0, d0) = (y.saturating_sub(1) * w, (y + 1).min(h - 1) * w);
                    for x in 0..w {
                        up[x] = pair_haar(a[u0 + x], b[u0 + x])[0];
                        down[x] = pair_haar(a[d0 + x], b[d0 + x])[0];
                    }
                    pair_predict_row([&*up, &*m, &*down], d, false);
                }
            },
        );
}

/// The green-pair lift's inverse, in place: the merged mean and half
/// difference become the sites `(1,0)` and `(0,1)`, the prediction put back
/// from the merged mean first.
fn pair_lift_inverse_with([m, d]: [&mut [f32]; 2], w: usize, h: usize, predict: bool) {
    let n = w * h;
    assert!(
        m.len() == n && d.len() == n,
        "green-pair lift: a plane is not {w} x {h}"
    );
    if predict {
        let m = &*m;
        d.par_chunks_mut(w).enumerate().for_each(|(y, d)| {
            let row = |r: usize| &m[r * w..][..w];
            let rows = [row(y.saturating_sub(1)), row(y), row((y + 1).min(h - 1))];
            pair_predict_row(rows, d, true);
        });
    }
    m.par_chunks_mut(w)
        .zip(d.par_chunks_mut(w))
        .for_each(|(m, d)| {
            for x in 0..m.len() {
                [m[x], d[x]] = pair_unhaar(m[x], d[x]);
            }
        });
}

/// How a merge treats its site planes. `BasisOnly` (tests) changes the basis
/// without the prediction: the causal placebo, which must equal `Off`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Lift {
    Off,
    On,
    /// `On`, with the differences not split into sizes ([`SITE_DETAIL_ENV`]).
    Whole,
    #[cfg(test)]
    BasisOnly,
}

/// One quad's four site values as their mean and three details. Every
/// constant is a power of two, so the result depends only on the order of
/// the additions; the GPU kernel `site_haar` keeps the same order.
#[inline]
fn site_haar(a: f32, b: f32, c: f32, d: f32) -> [f32; 4] {
    [
        0.25 * (((a + b) + c) + d),
        0.25 * (((b + d) - a) - c),
        0.25 * (((c + d) - a) - b),
        0.25 * (((a + d) - b) - c),
    ]
}

/// The inverse of [`site_haar`].
#[inline]
fn site_unhaar(ll: f32, lh: f32, hl: f32, hh: f32) -> [f32; 4] {
    [
        ((ll - lh) - hl) + hh,
        ((ll + lh) - hl) - hh,
        ((ll - lh) + hl) - hh,
        ((ll + lh) + hl) + hh,
    ]
}

/// Take out of (`restore` false) or put back into (`restore` true) the
/// details the part a smooth `ll` predicts: a quarter of its central gradient
/// for `lh` and `hl`, a sixty-fourth of its mixed second difference for `hh`.
/// Quad indices, edges replicated. `x * 0.015625` is `x / 64` exactly.
fn site_predict(
    ll: &[f32],
    lh: &mut [f32],
    hl: &mut [f32],
    hh: &mut [f32],
    w: usize,
    h: usize,
    restore: bool,
) {
    lh.par_chunks_mut(w)
        .zip(hl.par_chunks_mut(w))
        .zip(hh.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, ((lh, hl), hh))| {
            let row = |r: usize| &ll[r * w..][..w];
            let rows = [row(y.saturating_sub(1)), row(y), row((y + 1).min(h - 1))];
            site_predict_row(rows, [lh, hl, hh], restore);
        });
}

/// [`site_predict`] on one row of quads: `rows` are `ll`'s rows above, at
/// and below it (edges replicated by the caller).
#[inline]
fn site_predict_row([up, mid, down]: [&[f32]; 3], [lh, hl, hh]: [&mut [f32]; 3], restore: bool) {
    let w = mid.len();
    for x in 0..w {
        let (xm, xp) = (x.saturating_sub(1), (x + 1).min(w - 1));
        let gx = 0.5 * (mid[xp] - mid[xm]);
        let gy = 0.5 * (down[x] - up[x]);
        let gxy = ((down[xp] - down[xm]) - up[xp]) + up[xm];
        let (px, py, pxy) = (0.25 * gx, 0.25 * gy, gxy * 0.015625);
        if restore {
            lh[x] += px;
            hl[x] += py;
            hh[x] += pxy;
        } else {
            lh[x] -= px;
            hl[x] -= py;
            hh[x] -= pxy;
        }
    }
}

/// The site lift's forward step for one colour: `src` holds the colour's
/// planes at sites `(0,0), (1,0), (0,1), (1,1)` (level-0, `w x h` quads),
/// `dst` receives `LL, LH, HL, HH` with the prediction taken out.
pub fn site_lift_forward(src: [&[f32]; 4], dst: [&mut [f32]; 4], w: usize, h: usize) {
    site_lift_forward_with(src, dst, w, h, true);
}

fn site_lift_forward_with(
    src: [&[f32]; 4],
    dst: [&mut [f32]; 4],
    w: usize,
    h: usize,
    predict: bool,
) {
    let n = w * h;
    assert!(
        src.iter().all(|p| p.len() == n),
        "site lift: a source is not {w} x {h}"
    );
    assert!(
        dst.iter().all(|p| p.len() == n),
        "site lift: a destination is not {w} x {h}"
    );
    let [a, b, c, d] = src;
    let [ll, lh, hl, hh] = dst;
    // One pass over the planes: each row's prediction is taken out as the row
    // is written, from its neighbours' `ll` recomputed from the sources (the
    // same expression, so the same bits as reading them back), not by a
    // second pass over the twelve planes (rule 51; about 40 ms a frame on the
    // A7CR's planes when it was a second pass).
    ll.par_chunks_mut(w)
        .zip(lh.par_chunks_mut(w))
        .zip(hl.par_chunks_mut(w))
        .zip(hh.par_chunks_mut(w))
        .enumerate()
        .for_each_init(
            || vec![0f32; if predict { 2 * w } else { 0 }],
            |near, (y, (((ll, lh), hl), hh))| {
                let i0 = y * w;
                for x in 0..w {
                    let i = i0 + x;
                    [ll[x], lh[x], hl[x], hh[x]] = site_haar(a[i], b[i], c[i], d[i]);
                }
                if predict {
                    let (up, down) = near.split_at_mut(w);
                    let (u0, d0) = (y.saturating_sub(1) * w, (y + 1).min(h - 1) * w);
                    for x in 0..w {
                        up[x] = site_haar(a[u0 + x], b[u0 + x], c[u0 + x], d[u0 + x])[0];
                        down[x] = site_haar(a[d0 + x], b[d0 + x], c[d0 + x], d[d0 + x])[0];
                    }
                    site_predict_row([&*up, &*ll, &*down], [lh, hl, hh], false);
                }
            },
        );
}

/// The site lift's inverse for one colour, in place: `planes` hold the merged
/// `LL, LH, HL, HH` and receive the sites `(0,0), (1,0), (0,1), (1,1)`, with
/// the prediction put back from the merged `LL`.
pub fn site_lift_inverse(planes: [&mut [f32]; 4], w: usize, h: usize) {
    site_lift_inverse_with(planes, w, h, true);
}

fn site_lift_inverse_with(planes: [&mut [f32]; 4], w: usize, h: usize, predict: bool) {
    let n = w * h;
    assert!(
        planes.iter().all(|p| p.len() == n),
        "site lift: a plane is not {w} x {h}"
    );
    let [ll, lh, hl, hh] = planes;
    if predict {
        site_predict(ll, lh, hl, hh, w, h, true);
    }
    ll.par_chunks_mut(w)
        .zip(lh.par_chunks_mut(w))
        .zip(hl.par_chunks_mut(w))
        .zip(hh.par_chunks_mut(w))
        .for_each(|(((a, b), c), d)| {
            for x in 0..a.len() {
                [a[x], b[x], c[x], d[x]] = site_unhaar(a[x], b[x], c[x], d[x]);
            }
        });
}

#[cfg(test)]
#[path = "pyramid-collapse-tests.rs"]
mod collapse_tests;

/// Reusable scratch for the pyramid operators, so a per-frame fold allocates
/// once rather than 300 times.
#[derive(Debug, Clone)]
pub struct Workspace {
    scratch: Vec<f32>,
    expanded: Vec<f32>,
}

impl Workspace {
    pub fn new(sizes: &[LevelSize]) -> Self {
        let n = sizes[0].pixels();
        Self {
            scratch: vec![0.0; n + sizes[0].width],
            expanded: vec![0.0; n],
        }
    }
}

// ---------------------------------------------------------------------------
// the band noise floor
// ---------------------------------------------------------------------------

/// How much of a white-noise input's variance survives into each Laplacian
/// band, MEASURED on the operators in this module rather than assumed.
///
/// # Why this is measured and not derived
///
/// The tempting derivation is "the kernel's squared weights sum to `70/256`, so
/// each reduction cuts the variance by `0.0748` per axis". That is right for
/// the *first* reduction and wrong for every one after it, because after one
/// blur the samples are no longer independent and the second reduction removes
/// much less than the formula claims. Compounding a wrong factor over seven
/// octaves is how a noise floor ends up an order of magnitude too low, at which
/// point the gate stops gating and the merge is a naive argmax again — the
/// exact failure this module exists to avoid.
///
/// So `beta[k] = E[L_k^2] / sigma_0^2` is obtained by pushing a deterministic
/// unit-variance white field through the real [`Pyramid::build`] and reading
/// the answer off. It is a property of the operators, so it is the same for
/// every stack and every camera; only the per-pixel `sigma_0^2` it multiplies
/// is scene dependent.
#[derive(Debug, Clone)]
pub struct BandGain {
    beta: Vec<f32>,
}

impl BandGain {
    /// Measure the per-band variance gain for a pyramid of the given depth.
    ///
    /// Deterministic: the probe fields come from fixed-seed LCGs, so two runs
    /// of the same binary produce the same floor and a render is reproducible.
    /// Memoised per band count, so the cost is paid once per process however
    /// many workers ask for it.
    pub fn measure(bands: usize) -> Self {
        static CACHE: OnceLock<Mutex<Vec<(usize, BandGain)>>> = OnceLock::new();
        let cache = CACHE.get_or_init(|| Mutex::new(Vec::new()));
        if let Ok(c) = cache.lock() {
            if let Some((_, g)) = c.iter().find(|(b, _)| *b == bands) {
                return g.clone();
            }
        }
        let g = Self::measure_uncached(bands);
        if let Ok(mut c) = cache.lock() {
            c.push((bands, g.clone()));
        }
        g
    }

    fn measure_uncached(bands: usize) -> Self {
        // The probe must be big enough that it actually *reaches* the requested
        // depth: `level_sizes` truncates below `MIN_LEVEL_EXTENT`, so a probe
        // that bottoms out early returns a short `beta` and the merge indexes
        // off the end of it. Size the probe from the depth, do not assume a
        // fixed 256.
        let n = (MIN_LEVEL_EXTENT << bands.min(12)).max(256);
        let sizes = level_sizes(n, n, bands);
        debug_assert_eq!(
            sizes.len(),
            bands + 1,
            "the probe is too small for {bands} bands"
        );
        let mut ws = Workspace::new(&sizes);
        let mut pyr = Pyramid::zeros(&sizes);

        // The coarsest level of a single probe has only a handful of interior
        // samples -- at `bands` deep it is `MIN_LEVEL_EXTENT` across, so ~16 of
        // them, and an `E[X^2]` estimate from 16 samples carries a ~35%
        // standard error. That is far too loose for something the gate
        // multiplies. Pool independent realisations instead of growing the
        // probe: pooling costs the same arithmetic but keeps only one field
        // resident, where a probe wide enough to give the coarsest level 512
        // samples would be 32x the memory.
        const REALISATIONS: usize = 32;
        let mut acc = vec![0.0f64; sizes.len()];
        let mut counts = vec![0usize; sizes.len()];
        for r in 0..REALISATIONS {
            let mut state: u64 =
                0x2545_F491_4F6C_DD1D ^ (r as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15);
            let mut field: Vec<f32> = (0..n * n)
                .map(|_| {
                    // The band gain of a linear operator depends on the input's
                    // variance and its whiteness, not on its distribution, so a
                    // uniform field is as good as a Gaussian one here.
                    state = state
                        .wrapping_mul(6364136223846793005)
                        .wrapping_add(1442695040888963407);
                    ((state >> 33) as f32) / ((1u64 << 31) as f32) - 1.0
                })
                .collect();
            // Centred and normalised to exactly unit sample variance, so the
            // ratio below is not itself a noisy estimate of the input variance.
            let mean = field.iter().sum::<f32>() / field.len() as f32;
            for v in field.iter_mut() {
                *v -= mean;
            }
            let var = field.iter().map(|v| v * v).sum::<f32>() / field.len() as f32;
            let s = var.sqrt().recip();
            for v in field.iter_mut() {
                *v *= s;
            }

            pyr.build(&field, &mut ws);
            for (k, sz) in sizes.iter().enumerate() {
                // Interior only. The replicated border is correlated with
                // itself and would bias the estimate downward.
                let m = 4usize.min(sz.width / 4).min(sz.height / 4);
                let lv = pyr.level(k);
                for y in m..sz.height.saturating_sub(m) {
                    for x in m..sz.width.saturating_sub(m) {
                        let v = f64::from(lv[y * sz.width + x]);
                        acc[k] += v * v;
                        counts[k] += 1;
                    }
                }
            }
        }
        let beta = (0..sizes.len())
            .map(|k| {
                if counts[k] == 0 {
                    1.0
                } else {
                    (acc[k] / counts[k] as f64) as f32
                }
            })
            .collect();
        Self { beta }
    }

    /// `E[L_k^2] / sigma_0^2` for band `k`.
    pub fn beta(&self, k: usize) -> f32 {
        self.beta[k]
    }

    pub fn all(&self) -> &[f32] {
        &self.beta
    }
}

/// The per-pixel green-luma **variance** of one frame, in DN^2, from the
/// calibrated noise model.
///
/// This is the level-0 input to the band noise floor. It is a variance and not
/// a sigma on purpose: variances are what add, and what the pyramid's linear
/// operators act on.
pub fn luma_variance(luma: &[f32], noise: &NoiseModel, dst: &mut [f32]) {
    assert_eq!(luma.len(), dst.len());
    dst.par_iter_mut().zip(luma).for_each(|(d, l)| {
        let s = noise.green_luma_sigma(*l);
        *d = s * s;
    });
}

// ---------------------------------------------------------------------------
// the merge
// ---------------------------------------------------------------------------

/// How a band coefficient is chosen across frames.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SelectMode {
    /// Weighted mean, weight `= excess_band_power^exponent`.
    ///
    /// **This is the default and it should stay the default.** Two independent
    /// reasons:
    ///
    /// 1. *Sign coherence comes free.* The classic failure of coefficient-wise
    ///    argmax-of-magnitude is that adjacent coefficients get taken from
    ///    frames whose detail has opposite sign, which is ringing. A weighted
    ///    mean cannot do that: it is a convex combination, so its output is
    ///    bounded by the inputs and neighbouring outputs move continuously.
    /// 2. *It degrades to averaging.* Where several frames are genuinely
    ///    indistinguishable the weights are equal and the merge averages them,
    ///    which is the only operation that gets below single-frame noise. A
    ///    hard maximum inherits one frame's noise everywhere, and because the
    ///    pick is made using that same frame's noise the two are correlated and
    ///    the noise is *amplified* rather than merely retained.
    SoftPower,
    /// Take the coefficient of the frame with the largest excess band power.
    ///
    /// Present as a **control arm**, not as an option to ship. This is the
    /// textbook "PMax" rule, and having it reachable is what makes the claim
    /// that the soft rule is better a measurement rather than an assertion.
    HardMax,
}

/// How band energy becomes a weight. Experimental modes require explicit API use.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AdmissionMode {
    /// Existing exact rejection below the measured floor.
    HardFloor,
    /// M194d's uncalibrated positive baseline weight, never enabled by default.
    FloorPedestalV1,
}

/// How the coarsest residual — the band that carries overall tone — is merged.
///
/// This was the one design decision here taken on argument rather than
/// measurement, and the argument lost. Measured on `flower-bud-alone-cpl`
/// (205 frames, linear camera-native, differenced against a `STREHL_ONLY_FRAME`
/// render of the alignment reference, which performs no election at all):
///
/// | base band            | far-field offset | spatial structure, subject-free quadrant |
/// |----------------------|------------------|------------------------------------------|
/// | `WeightedFromCoarsest` | −475.0 DN      | 835.0 DN                                 |
/// | `Mean`                 | **+11.0 DN**   | **45.0 DN**                              |
/// | shipped selection merge (for scale) | +9.3 DN | 29.7 DN                     |
///
/// Both blend arms removed the shipped merge's broad aura equally well, so the
/// base band is not what buys that. What it decides is whether the frame's
/// overall level is allowed to drift, and weighting it let the level follow
/// whichever frames won locally — a −2.5% global error with a further ~4% of
/// position-dependent structure on top. `Mean` cannot do that, because it does
/// not depend on position at all.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BaseBand {
    /// Plain mean across frames. The conservative choice: it cannot introduce a
    /// low-frequency discontinuity of any kind, because it does not depend on
    /// position at all.
    ///
    /// The default, on the measurement above.
    Mean,
    /// Weighted by the coarsest Laplacian band's weight, reduced once onto the
    /// base grid.
    ///
    /// The argument for this was that the base grid is 2^bands coarser than the
    /// output, so even a hard mask on it is, after the collapse, a transition
    /// spread over ~2^bands output pixels — smooth by construction — and that
    /// what it buys is local tone: at a depth boundary the in-focus frame's low
    /// frequencies win locally instead of being averaged with every defocused
    /// frame's veil.
    ///
    /// The first half of that is true and the second half is the problem. The
    /// weights are a function of position, so the merged level is too, and on a
    /// featureless backdrop — where there is no focus signal to justify any
    /// particular weighting — that shows up as the level wandering. Kept as a
    /// control arm, because a default chosen by measurement needs the arm it
    /// beat to remain reachable.
    WeightedFromCoarsest,
}

/// Number of coarsest **Laplacian** bands merged as a plain mean across frames
/// rather than by selection. The base residual is not counted here; it has its
/// own control in [`BaseBand`].
///
/// # Why this exists, and why it is not the base band
///
/// ORCH measured a broad shallow depression in the background around the
/// subject -- deeper than the control from `d ~ 175 px` out to `d ~ 550 px`,
/// about 1.2% of level, never converging inside the frame -- and identified it
/// as the Burt-Adelson coarse-level halo: blending at a level whose support is
/// hundreds of pixels wide smears subject luminance into the surrounding
/// background over exactly that support.
///
/// **The mechanism is right and the prescribed address was not.** The fix
/// proposed was to take the base band from the mean instead of the blend.
/// [`BaseBand::Mean`] is already the default, and it already routes every base
/// coefficient through the unweighted fallback, so the base band is a plain
/// mean across frames today. The `BaseBand` table records the measurement that
/// settles it: *both* base arms removed the broad aura equally well, so the
/// base band is not what carries it.
///
/// The level that does carry it is the coarsest few **Laplacian** bands. On a
/// 7040 px frame with 7 bands, level 6 sits on a 110 px grid, so one coefficient
/// spans 64 output pixels and the 5x5 binomial kernel that forms it reaches
/// about 320 output pixels. That is the measured scale of the bowl. Those bands
/// are still *selected* -- [`MergeConfig::exponent_at`] gives the coarsest band
/// `exponent` itself, 2.0 by default, which is gentler than the fine bands but
/// is not an average.
///
/// So this applies the principle at the level that shows the defect: at low
/// spatial frequencies there is nothing for selection to add, because defocus is
/// a low-pass and leaves the low frequencies of every frame near MTF 1.0. There
/// is only position-dependent bias to introduce, which is what a bowl is.
///
/// Implemented with the same mechanism [`BaseBand::Mean`] uses -- zero the
/// weight field for those bands, which routes every coefficient through the
/// unweighted fallback in [`BandMerge::finish_level`]. It is therefore exactly a
/// mean, not a very soft selection.
///
/// `0` restores the previous behaviour bit-for-bit.
pub const DEFAULT_MEAN_COARSE: usize = 0;

/// Environment override for [`DEFAULT_MEAN_COARSE`].
///
/// Exists so the ladder that chooses this value can be run without one build
/// per rung. Read once per process.
///
/// **A malformed value panics rather than falling back.** A sweep that silently
/// rendered every rung at the default would look like a flat curve and would
/// refute the very effect it was built to measure -- the same reasoning as
/// [`crate::focus::WINDOW_RADIUS_ENV`].
pub const MEAN_COARSE_ENV: &str = "STREHL_PYRAMID_MEAN_COARSE";

/// Diagnostic switch: dump the per-band selection weight maps to this path
/// prefix.
///
/// Unset, every field it drives is empty and the merge is bit-identical — the
/// dump arms are all guarded on `dmax.is_empty()`, which is a property of the
/// allocation and not of a flag read per pixel.
///
/// This exists because the claim "in a flat region the weight collapses onto
/// one frame, chosen by noise, independently at each pixel" is a claim about a
/// quantity the merge never emits. It was argued from the exponent ladder for
/// two briefings running, against two code paths that turned out not to
/// execute. An argued mechanism and a measured one are not the same evidence,
/// and this is the cheapest way to make it measurable rather than arguable.
///
/// A set-but-unusable value is refused rather than silently skipping the dump
/// (an error from [`check_environment`], a panic here), for
/// [`MEAN_COARSE_ENV`]'s reason: a diagnostic that quietly writes nothing is
/// indistinguishable at the terminal from one that found nothing to report.
pub const WEIGHT_DUMP_ENV: &str = "STREHL_PYRAMID_WEIGHT_DUMP";

/// The dump prefix, if [`WEIGHT_DUMP_ENV`] is set to a non-empty value.
#[must_use]
pub fn weight_dump_prefix() -> Option<String> {
    weight_dump_from(std::env::var(WEIGHT_DUMP_ENV)).unwrap_or_else(|e| panic!("{e}"))
}

/// Weight dump: side of a `ztile` tile at level 0, in level-0 coefficients
/// (halved per level, at least one).
pub const DUMP_TILE0: usize = 128;

/// Weight dump: the levels whose per-frame `ztile` is recorded.
pub const DUMP_Z_LEVELS: usize = 4;

fn dump_tile(k: usize) -> usize {
    (DUMP_TILE0 >> k).max(1)
}

/// `(tile side, tiles across, tiles down)` of level `k`'s `ztile` grid.
fn dump_tile_grid(sz: LevelSize, k: usize) -> (usize, usize, usize) {
    let t = dump_tile(k);
    (t, sz.width.div_ceil(t), sz.height.div_ceil(t))
}

/// Mean over each `t x t` tile (the last row and column of tiles partial) of
/// `z = e / max(beta * v, unit_min)`, the ensemble gate's energy in noise
/// units, in row-major tile order.
fn z_tile_means(
    e: &[f32],
    v: &[f32],
    sz: LevelSize,
    beta: f32,
    unit_min: f32,
    t: usize,
) -> Vec<f32> {
    let (w, h) = (sz.width, sz.height);
    let (tx, ty) = (w.div_ceil(t), h.div_ceil(t));
    (0..ty)
        .into_par_iter()
        .flat_map_iter(|j| {
            let mut sum = vec![0.0f64; tx];
            let mut n = vec![0usize; tx];
            for y in j * t..((j + 1) * t).min(h) {
                for x in 0..w {
                    let i = y * w + x;
                    sum[x / t] += f64::from(e[i] / (beta * v[i].max(0.0)).max(unit_min));
                    n[x / t] += 1;
                }
            }
            sum.into_iter()
                .zip(n)
                .map(|(s, n)| (s / n.max(1) as f64) as f32)
                .collect::<Vec<_>>()
        })
        .collect()
}

fn weight_dump_from(var: Result<String, std::env::VarError>) -> Result<Option<String>, String> {
    match var {
        Err(_) => Ok(None),
        Ok(raw) => {
            let t = raw.trim();
            if t.is_empty() {
                return Err(format!(
                    "{WEIGHT_DUMP_ENV} is set but empty; unset it or give a path prefix"
                ));
            }
            Ok(Some(t.to_string()))
        }
    }
}

/// The number of coarsest Laplacian bands averaged, honouring
/// [`MEAN_COARSE_ENV`].
#[must_use]
pub fn mean_coarse_default() -> usize {
    static CACHED: std::sync::OnceLock<usize> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        mean_coarse_from(std::env::var(MEAN_COARSE_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn mean_coarse_from(var: Result<String, std::env::VarError>) -> Result<usize, String> {
    match var {
        Err(_) => Ok(DEFAULT_MEAN_COARSE),
        Ok(raw) => {
            let n: usize = raw
                .trim()
                .parse()
                .map_err(|_| format!("{MEAN_COARSE_ENV}={raw:?} is not a non-negative integer"))?;
            if n > 16 {
                return Err(format!(
                    "{MEAN_COARSE_ENV}={n} is outside the supported range 0..=16"
                ));
            }
            Ok(n)
        }
    }
}

/// Every research knob of this module read from the environment, as the
/// cached defaults above and below read it, with the first unusable value
/// returned as an error rather than a panic.
///
/// The defaults themselves still panic on such a value (they are read deep
/// inside `MergeConfig::default()`, which cannot fail), so an engine that
/// calls this first turns a typo into an ordinary error exit -- which the
/// desktop, running the engine as a child, reads from its exit status and
/// stderr -- instead of a crash. Values that parse resolve exactly as
/// before; this changes no default.
pub fn check_environment() -> Result<(), String> {
    use std::env::var;
    weight_dump_from(var(WEIGHT_DUMP_ENV))?;
    mean_coarse_from(var(MEAN_COARSE_ENV))?;
    hull_from(var(HULL_ENV))?;
    let lifted = site_lift_from(var(SITE_LIFT_ENV))?;
    site_detail_beside(var(SITE_DETAIL_ENV), lifted)?;
    green_pair_from(var(GREEN_PAIR_ENV))?;
    significance_scale_from(var(SIGNIFICANCE_ENV))?;
    null_quantiles_from(var(ENSEMBLE_Q_ENV))?;
    pooled_evidence_ratio_from(var(POOLED_EVIDENCE_RATIO_ENV))?;
    pooled_evidence_from(var(POOLED_EVIDENCE_ENV))?;
    ensemble_gate_from(var(ENSEMBLE_ENV))?;
    platform_weight_math_from(var(WEIGHT_MATH_ENV))?;
    relative_evidence::coarse_evidence_check()?;
    pit_floors::pits_from(var(PITS_ENV))?;
    one_exposure::one_exposure_from(var(ONE_EXPOSURE_ENV))?;
    Ok(())
}

/// Which [`Hull`] mode the merge runs, overriding the built-in default.
///
/// The mode is not on the CLI -- `strehl stack` exposes `--pyramid-bands`,
/// `--pyramid-gate`, `--pyramid-exponent`, `--pyramid-sharpen`,
/// `--pyramid-select` and `--pyramid-base`, and none of them reaches this
/// field. That is fine for a setting nobody needs to change, but it also makes
/// the clamp the one part of the merge whose effect cannot be measured from
/// outside the crate: [`Hull::Unclamped`] is documented as "kept reachable
/// because a fix whose defect can no longer be reproduced cannot be measured
/// interventionally", and until now it was not in fact reachable on a real
/// render. The excursion is the only direct evidence the clamp does anything,
/// so there has to be a way to turn it off on a real subject.
///
/// Accepts `input-range`, `per-level` or `unclamped`. Unset leaves the default
/// untouched and is byte-identical to the code before this existed.
///
/// A set-but-unrecognised value is refused rather than falling back (an error
/// from [`check_environment`], a panic in [`hull_default`]), for
/// [`MEAN_COARSE_ENV`]'s reason and for the one the `--merge` help states
/// outright: a flag that parses and does nothing is indistinguishable from one
/// that works, and this project has shipped that failure before.
pub const HULL_ENV: &str = "STREHL_HULL";

/// The [`Hull`] mode, honouring [`HULL_ENV`].
#[must_use]
pub fn hull_default() -> Hull {
    static CACHED: std::sync::OnceLock<Hull> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| hull_from(std::env::var(HULL_ENV)).unwrap_or_else(|e| panic!("{e}")))
}

fn hull_from(var: Result<String, std::env::VarError>) -> Result<Hull, String> {
    match var {
        Err(_) => Ok(Hull::InputRange),
        Ok(raw) => match raw.trim() {
            "input-range" => Ok(Hull::InputRange),
            "per-level" => Ok(Hull::PerLevel),
            "unclamped" => Ok(Hull::Unclamped),
            other => Err(format!(
                "{HULL_ENV}={other:?} is not one of \
                 input-range, per-level, unclamped"
            )),
        },
    }
}

/// Whether the reconstruction is confined to the range of values the input
/// frames actually support at each pixel.
///
/// # The safety property this exists to restore
///
/// This module's selection is a convex combination *within a band*, and that
/// was stated in the preflight log every run as though it protected the
/// output. It does not, and the gap is structural: **each band computes its own
/// weight field**. Band 0 may be dominated by frame 12 while band 5 is
/// dominated by frame 80, and a sum of convex combinations taken under
/// *different* weightings is not a convex combination of the original pixels.
/// Per-band convexity is true and does not imply reconstruction convexity.
///
/// ORCH established this by construction rather than by reading the code — a
/// 1-D pyramid over 8 frames each sharp in a different region, scored against
/// the per-pixel hull `[min_k, max_k]`:
///
/// | case | violating | worst excursion |
/// |---|---:|---:|
/// | control: one weighting shared by every band | 0 / 102,400 | 0.000 |
/// | measured: independent per-band weights | 7 / 102,400 | 0.140 × span |
///
/// The rate is driven by the selection exponent, not the gate: 0 violations at
/// exponent ≤ 1, 72 at exponent 8, 511 at 16. The shipped per-band ramp is
/// `2.000 2.800 3.920 5.488 7.683 8.000 8.000` (coarsest to finest, over
/// `DEFAULT_BANDS = 7`), so **the three finest bands sit exactly where this
/// turns severe**.
///
/// In a real render the excursion is downward into darkness, where the hull
/// sits near zero and crossing it clips: on `flower-bud-alone-cpl` the
/// unclamped merge emitted **122,416 exact-zero pixels (0.371%)** in a region
/// the shipped merge renders at median 3117 DN, blue leading red 3.7×, because
/// blue carries the least signal and so its hull is nearest zero.
///
/// # Why clamping cannot cost anything real
///
/// The argument is not aesthetic. A merge that claims to combine N observations
/// has no basis for emitting a value none of them support, so anything outside
/// `[min_k, max_k]` is unsupported by the data *by definition* and the clamp
/// can only remove excursions that were never justified. It degrades gracefully
/// in both directions: where the frames agree the hull is tight and the clamp
/// binds constantly while changing nothing, and where they disagree it is loose
/// and never binds.
///
/// It also cannot introduce a seam of its own, which matters in a module whose
/// entire purpose is not printing hard boundaries. `min(max(x, lo), hi)` is
/// continuous in all three arguments and `lo`/`hi` are themselves order
/// statistics of smooth images, so the clamped result is continuous — it agrees
/// with the reconstruction where it does not bind, and the two are equal at the
/// crossing. The clamp costs a gradient discontinuity, never a step.
///
/// The alternative fix — lowering the exponent until the violations stop —
/// trades a localised artifact for a diffuse one, because loss is monotone in
/// selectivity. That is the wrong trade and this is not it.
/// What to emit where the gate refused every frame.
///
/// `den[j] <= 0.0` means no frame's smoothed band energy cleared
/// `gate * beta * var`. The shipped answer is the unweighted mean over all
/// frames. That is correct for the DC base band -- every frame carries the
/// same DC -- and a far stronger claim for a BAND-PASS coefficient, where the
/// detail exists only in the handful of frames that have that pixel in focus.
/// A mean over `N` frames then returns roughly `n_focus / N` of it, an
/// attenuation that worsens as the stack deepens.
///
/// Whether that is a defect turns on something not yet measured: whether a
/// sub-gate coefficient is real signal or pure noise. If it is noise, the mean
/// is the correct estimator and the only one that gets below single-frame
/// noise. This enum exists so the two readings can be told apart by
/// measurement instead of argued.
impl MergeConfig {
    /// How many `(key, value)` slots per pixel the fallback accumulators need.
    ///
    /// Zero means no accumulator is allocated at all, which is why
    /// [`Fallback::Mean`] costs nothing.
    fn fallback_slots(&self) -> usize {
        match self.fallback {
            Fallback::Mean => 0,
            Fallback::Best | Fallback::Power => 1,
            Fallback::TopK => self.fallback_k.clamp(1, MAX_FALLBACK_K),
        }
    }
}

/// Upper bound on [`MergeConfig::fallback_k`], so [`BandMerge::absorb`] can
/// merge two sorted runs on the stack.
const MAX_FALLBACK_K: usize = 64;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fallback {
    /// `usum[j] / frames`. The shipped behaviour and the control arm.
    Mean,
    /// The coefficient from the frame with the largest `|L|` at that location.
    ///
    /// Selected on the GREEN plane alone and then applied to every plane, for
    /// the same reason `den` is: a per-plane decision would let chroma noise
    /// elect itself into structure.
    Best,
    /// Mean of the `k` largest `|L|` across frames. See
    /// [`MergeConfig::fallback_k`].
    ///
    /// Keeps a sparse real coefficient nearly intact while still averaging
    /// down by `sqrt(k)` where the content genuinely is noise. Elected on
    /// GREEN, applied to every plane, as [`Best`](Self::Best) is.
    TopK,
    /// Frame weights proportional to `|L_green|^p`, normalised. See
    /// [`MergeConfig::fallback_power`].
    ///
    /// Not requested; offered because it dominates [`TopK`](Self::TopK) on
    /// three axes and answers the guard rail directly.
    ///
    /// The discriminator the notch needs is not "how big is the largest
    /// coefficient" but "how PEAKED is the distribution of `|L|` across
    /// frames". In a flat region every frame reads a similar small `|L|`, the
    /// weights come out near uniform, and this degrades gracefully to the
    /// mean -- which is what the flat bins are already doing correctly. In
    /// the notch a handful of in-focus frames dominate, the weights
    /// concentrate on them, and the coefficient survives. One estimator, both
    /// ends, no threshold to tune.
    ///
    /// It also costs `planes + 1` accumulators instead of `k * (planes + 1)`,
    /// and it folds as two plain sums, so [`BandMerge::absorb`] is exact with
    /// no tie-break caveat at all.
    Power,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Hull {
    /// Clamp each output pixel to `[min_k, max_k]` over the aligned input
    /// frames at that pixel. The default.
    InputRange,
    /// [`InputRange`](Self::InputRange), plus the same bound applied to the
    /// **partial reconstruction at every pyramid level** during collapse.
    ///
    /// # Why bounding only the final sum is not enough
    ///
    /// Collapse runs coarse to fine, and at each step
    ///
    /// ```text
    ///   acc_k     = expand(acc_k+1)     + merged_Lap_k
    ///   Gauss_f,k = expand(Gauss_f,k+1) + Lap_f,k        for a single frame f
    /// ```
    ///
    /// [`SelectMode::SoftPower`] makes `merged_Lap_k` a convex combination
    /// *within* band `k`, so it lies inside the frames' Laplacian hull there.
    /// Bounding the band itself is therefore a no-op — the coefficient is
    /// already inside. The leak is in the **sum**: because
    /// `min(a + b) >= min a + min b`, the admissible range of `acc_k` is
    /// strictly wider than `[min_f Gauss_f,k, max_f Gauss_f,k]`, and that slack
    /// compounds through every remaining expand. Clamping once at level 0 lets
    /// the excursion born at the coarsest level ride all the way down.
    ///
    /// # Why this is aimed at the coarse end
    ///
    /// Measured, not assumed. A 2x2 factorial separating the two things a band
    /// count change does at once (see `docs/research/BUILD-BLEND.md` s18)
    /// attributes the excursion to the newly *selected* coarsest band, not to
    /// the exponent ramp that shifts with it: the new band alone explains 56%
    /// of the effect and the ramp alone 3%. Independently, a risk map binned on
    /// control-arm luminance and gradient finds the clipped population is dark
    /// and **flat**, not dark and edgy — risk falls 5.5x as gradient rises. Both
    /// point at broad, low-frequency, flat-region excursion, which is what a
    /// coarse-band inconsistency produces and what this bounds.
    ///
    /// Bounding every level rather than only the coarse ones is the cheaper
    /// choice to justify: at fine levels the bound is nearly inactive precisely
    /// because little slack has accumulated yet, so it costs almost nothing to
    /// include them and removes a free parameter that would otherwise have to be
    /// tuned.
    ///
    /// # What it does not do
    ///
    /// It does not touch selection. The exponent ramp, the band count and
    /// `sharpen_per_octave` are all unchanged, which matters because every one
    /// of those is a way to make the excursion disappear by turning the stacker
    /// off: `--sharpen 0` scores a perfect zero clip count and renders the
    /// subject as a featureless grey smudge. A bound is not a softener.
    PerLevel,
    /// Emit the reconstruction as-is.
    ///
    /// Kept reachable because a fix whose defect can no longer be reproduced
    /// cannot be measured interventionally, and because the excursion is the
    /// only direct evidence that the clamp is doing anything.
    Unclamped,
}

impl Hull {
    /// Whether this mode maintains the level-0 hull of the input frames.
    ///
    /// Both clamping modes need it: [`Hull::PerLevel`] is a strict tightening
    /// of [`Hull::InputRange`] and still applies the level-0 bound, so every
    /// site that asks "am I accumulating a hull?" must accept both. Writing it
    /// as a method rather than repeating `== InputRange || == PerLevel` at each
    /// site exists because that comparison is load-bearing in five places and a
    /// missed one would silently leave a hull unaccumulated, which reads as a
    /// merge that simply has no clamp.
    #[must_use]
    pub fn bounds(self) -> bool {
        matches!(self, Hull::InputRange | Hull::PerLevel)
    }

    /// Whether the partial reconstruction is bounded at every pyramid level.
    #[must_use]
    pub fn bounds_each_level(self) -> bool {
        matches!(self, Hull::PerLevel)
    }
}

/// Everything the multi-band merge is parameterised by.
#[derive(Debug, Clone, Copy)]
pub struct MergeConfig {
    /// Number of Laplacian bands. See [`DEFAULT_BANDS`].
    pub bands: usize,
    /// How many multiples of the modelled band-noise power a coefficient's
    /// local energy must exceed before it is allowed to influence the
    /// selection.
    ///
    /// The energy statistic is a smoothed mean of ~13 squared samples, so under
    /// pure noise it fluctuates by about 39% of its mean. `2.0` therefore sits
    /// roughly 2.6 of its own standard deviations above the noise expectation:
    /// high enough that noise essentially never wins a selection, low enough
    /// that real low-contrast detail is not thrown away.
    pub gate: f32,
    /// Exponent on the noise-corrected band power, at the COARSEST band.
    ///
    /// `1.0` is a Wiener-like weighting and blends generously; `2.0` is sharply
    /// selective while remaining a convex combination. The trade is real: with
    /// a 300-frame stack, twenty defocused frames each carrying 5% of the
    /// in-focus frame's band power contribute 45% of the weight at exponent 1
    /// and 3% at exponent 2. Defocus is a low-pass, so that contamination is
    /// *blur*, and 45% of it is visible.
    ///
    /// The default is **4** since pooled evidence (`pooled_evidence`): a
    /// coarse band now selects on its finer bands' focus evidence, not on its
    /// own energy, so a sharper coarse selection follows focus rather than
    /// defocus spread. Measured against 2 (image-quality-2026-11-02 §1d):
    /// synthetic truth error 0.930x (geometric mean of 120 cells, coarse
    /// strong texture 0.73x, worst cell +3.7% coarse smooth), burst truth
    /// within 0.3%, scene-linear replicates within 2% on six subjects (5% on
    /// low-SNR wrapped-text tiles), less glow on the slide and bee. With
    /// `pooled_evidence` off, 2 remains the measured choice.
    ///
    /// See [`exponent_at`](MergeConfig::exponent_at): this is the floor of a
    /// ramp, not a single global value.
    pub exponent: f32,
    /// How much sharper the selection is at the finest band than at the
    /// coarsest, in multiplicative steps per octave.
    ///
    /// # Why the sharpness must depend on scale
    ///
    /// The whole argument for a multi-band merge is that **a selection error at
    /// a fine scale injects only a small-amplitude, high-frequency error, while
    /// a selection error at a coarse scale is a visible step**. That is an
    /// asymmetry, and a single global exponent throws it away by treating every
    /// band with the same caution.
    ///
    /// Read it in each direction:
    ///
    /// * **Fine bands: be aggressive.** Acuity lives here, and it is precisely
    ///   here that being wrong is cheap. Blending a fine band across frames is
    ///   a low-pass of the sharpest information in the stack -- it is exactly
    ///   the softness that a conservative merge is criticised for. Near-argmax
    ///   costs nothing a viewer can see and buys all the acuity.
    /// * **Coarse bands: be gentle.** A hard mask edge in a coarse band, once
    ///   expanded through the collapse, is a step spanning many output pixels
    ///   at the low frequencies the eye is most sensitive to. That is what a
    ///   "cut-out sticker" rim *is*, and it is the defect this module exists to
    ///   remove. Softness here costs nothing: the low frequencies of a scene
    ///   barely differ between adjacent focus slices anyway.
    ///
    /// `1.0` disables the ramp and restores a single global exponent.
    pub sharpen_per_octave: f32,
    pub select: SelectMode,
    /// Explicit experimental admission; independent of the coefficient selector.
    pub admission: AdmissionMode,
    pub base: BaseBand,
    /// See [`DEFAULT_MEAN_COARSE`]. Number of coarsest Laplacian bands merged
    /// as a plain mean instead of by selection. The base residual is separate.
    pub mean_coarse: usize,
    /// See [`Hull`]. Confines the reconstruction to what the inputs support.
    pub hull: Hull,
    /// Margin on the per-level hull, in units of the calibrated noise sigma at
    /// that level. Only meaningful under [`Hull::PerLevel`].
    ///
    /// # Why a margin is required rather than optional
    ///
    /// Measured. A hard per-level projection (`hull_lambda = 0`) removes the
    /// excursion but costs 4.7% of edge acuity and 8.3% of fine-band energy on
    /// `dry-erase-marker-head-cpl` -- it confiscates genuine resolution along
    /// with the artifact. That is the trade this project exists to refuse: the
    /// merge is *supposed* to be able to beat any single frame, and a bound that
    /// forbids it from leaving the frames' range at a coarse scale forbids the
    /// deconvolution gain that makes stacking worth doing.
    ///
    /// # Why noise sets it, and not taste
    ///
    /// The excursion distribution is bimodal: the bulk sits near 1 sigma, which
    /// is indistinguishable from recovered detail, and the destructive tail runs
    /// 20-200 sigma. A threshold in sigma therefore separates the two
    /// populations on their own scale, adapting to exposure, ISO and the local
    /// signal level without a hand-tuned DN anywhere. An absolute epsilon would
    /// have to be re-chosen per capture and would be wrong for both tails.
    pub hull_lambda: f32,

    /// Bound only the *low* side of the per-level hull.
    ///
    /// Measured, by ORCH, on the acceptance gate: the excursion that reaches
    /// the output is one-sided. `flower-bud-alone-cpl` clips 3.01% at hard
    /// black, and `flower-bud-with-background-fern-cpl` collapses `p1` from
    /// 8431 to 110. Both are the shadow end. Nothing in that data implicates
    /// the highlight side.
    ///
    /// The upper bound, meanwhile, is the one with a cost: a merged Gaussian
    /// legitimately exceeds the frames' Gaussian hull wherever the merge is
    /// recovering contrast a single frame did not have, which is the entire
    /// point of the exercise. A symmetric bound pays for a dark-end fix with
    /// bright-end detail.
    ///
    /// `false` reproduces the symmetric behaviour measured at 0.953 acuity /
    /// 0.917 fine-band, so that result stays reproducible from defaults.
    pub hull_low_only: bool,

    /// What to emit where the gate refused every frame. See [`Fallback`].
    pub fallback: Fallback,

    /// How many frames [`Fallback::TopK`] averages. Ignored otherwise.
    pub fallback_k: usize,

    /// The exponent [`Fallback::Power`] raises `|L_green|` to. Ignored
    /// otherwise. `0.0` reproduces the mean exactly; large values approach
    /// [`Fallback::Best`].
    pub fallback_power: f32,

    /// Finest pyramid level at which the per-level bound acts. `1` bounds every
    /// level that has a hull (level 0 is handled by the final clamp).
    ///
    /// The 2x2 factorial attributes 56% of the clip to the newly *selected*
    /// coarsest band and 3% to the exponent ramp, so the excursion is born
    /// coarse and compounds downward through the expands. Raising this confines
    /// the bound to where the defect originates.
    ///
    /// This is the knob that decides whether the fix can pay in acuity at all.
    /// The acuity statistics are a p99.9 gradient and a 2 px high-pass; a bound
    /// applied only at level 5 or 6 (110 px and 55 px wide) has no mechanism to
    /// move either. If clipping falls under a coarse-only bound, the fix is
    /// sharp-by-construction rather than sharp-by-measurement.
    pub hull_from_level: usize,

    /// Scale the selection exponent by each coefficient's own significance.
    ///
    /// A **multiplier on the derived significance floor**, not a flag.
    /// `0.0` reproduces the shipping merge byte for byte; `1.0` is the value
    /// derived from the noise model and adds no tunable constant. Values above
    /// `1.0` exaggerate the effect and exist so the change can be *commissioned*
    /// — see [`significance_scale_default`].
    pub significance_scale: f32,

    /// Judge each coefficient against the whole stack before letting any frame
    /// select it: the ensemble gate. See [`ensemble_gate_default`]. Applies to
    /// [`SelectMode::SoftPower`] only.
    pub ensemble: bool,

    /// Select every band on pooled focus evidence -- its own energy and every
    /// finer band's, each in its own noise units, the finer ones reduced onto
    /// this grid -- rather than on its own energy alone. See
    /// [`pooled_evidence_default`].
    pub pooled_evidence: bool,
    /// How much more each finer level counts than its next coarser one in
    /// pooled evidence: level `j` enters band `k`'s evidence with weight
    /// `ratio^(k - j)`, normalised. `1.0` is the plain mean over levels.
    ///
    /// Next to a very bright edge, frames a little out of focus spread light
    /// several pixels into the dark beside it; their own mid-band energy there
    /// is large, so with every level counted equally they still win part of
    /// the coarse bands and draw a glow. Finer levels carry the focus cue, so
    /// counting them more removes it. Measured (image-quality-2026-11-02 §1e):
    /// `2.0` lowered synthetic truth error to 0.922x (1 of 120 cells worse,
    /// +3.7%), cut coarse flat error on a fixed-focus burst by 14%, and halved
    /// the glow 8-16 px beside a bright edge on bug-4; `4.0` (close to
    /// finer-only evidence) made coarse texture up to 1.48x worse. Ignored when
    /// `pooled_evidence` is off. See [`pooled_evidence_ratio_default`].
    pub pooled_evidence_ratio: f32,

    /// At the coarse levels, take weight from a plane where another plane shows
    /// fine detail that it lacks ([`crate::evidence_slots`]). `None`, the
    /// default whatever the environment says: only the stack command turns it
    /// on ([`COARSE_EVIDENCE_ENV`]).
    pub relative_evidence: Option<RelativeEvidence>,

    /// Hold every plane's detail against the long exposure's noise, wherever a
    /// shorter one fills a clipped highlight ([`OneExposure`]). `None`, the default
    /// whatever the environment says: only the stack command and the bench's
    /// window turn it on ([`ONE_EXPOSURE_ENV`]).
    pub one_exposure: Option<OneExposure>,
}

/// Judge each coefficient against its own measurement noise before selecting.
///
/// The exponent is a single number per band, and three measured defects pull
/// it in two directions at once: mottle in flat regions and manufactured
/// detail both want it lower, while depth softening on deep stacks wants it
/// higher. No fixed value satisfies all three, because the parameterisation is
/// wrong rather than the value.
///
/// The measurement that says so: on `coffee-bubbles` at 19 frames, selection
/// **concentration is higher in flat regions than in detail regions at every
/// band** — 1.0000 against 0.8214 at band 0 and 0.7837 against 0.2989 at band
/// 2, where a plain mean reads 0.0526 and winner-take-all reads 1.0. One frame
/// in nineteen owns essentially the whole coefficient exactly where there is
/// nothing to choose on. That is a merge selecting on noise.
///
/// This makes the exponent **local**: full strength where a coefficient stands
/// above its own noise, falling to a plain mean where it does not. See
/// [`select_weight`] for the arithmetic and [`NU_SMOOTH`] for why it adds no
/// tunable constant.
///
/// Set `STREHL_PYRAMID_SIGNIFICANCE=1` to enable it at the derived strength;
/// **it is off by default**, so unset reproduces the shipping merge bit for
/// bit. Any other non-negative finite number is a multiplier on the derived
/// floor.
///
/// # Why it is off, when the mechanism is sound
///
/// MEASURED, `coffee-bean` 20 frames, `--merge pyramid`, one binary
/// (`6A9FABB7`), three arms differing only in this variable. Concentration
/// `max_i(w_i) / sum_i(w_i)`, flat vs detail sites classified by local SD:
///
/// ```text
///          FLAT                        DETAIL
/// band  off      x1       x1000     off      x1       x1000
///   0   1.0000   1.0000   1.0000    0.9999   0.9990   0.5000
///   1   0.8997   0.8444   0.1667    0.8340   0.8106   0.0958
///   2   0.6440   0.6325   0.0909    0.6917   0.6876   0.2802
///   3   0.3074   0.3071   0.0556    0.3955   0.3953   0.3244
///   6   0.0583   0.0583   0.0582    0.0567   0.0567   0.0565
/// ```
///
/// At the derived strength the flat/detail inversion does **not** collapse: it
/// narrows at band 1 (gap 0.0657 -> 0.0338) and moves bands 2-6 by under 0.2%.
/// At 1000x it collapses and reverses to the correct polarity at bands 2-4 —
/// so the mechanism is real, and the derived scale is simply far too small to
/// reach it. Reaching it needs a fitted multiplier, which is the constant this
/// design existed to avoid.
///
/// **Band 0 is out of reach of any weighting change at all**, and that is
/// arithmetic rather than a tuning problem: `conc = 1.0000` exactly means every
/// other frame's weight is exactly zero, and `select_weight` returns zero on
/// `excess <= 0` before it ever looks at the floor. One frame cleared the gate
/// and the rest did not. That is a decision of the *gate*, upstream of the
/// weight, which is why the refused fractions (0.6176 flat, 0.4958 detail) are
/// identical in all three arms.
///
/// So it stays off. It moves every byte of a shipping render — three arms, three
/// distinct output hashes — while failing the criterion it was built for, and a
/// behaviour change that is live but unjustified silently invalidates every
/// other lane's baseline. It is kept, not deleted, because it is the instrument
/// that establishes the band-0 result above.
///
/// A value that is negative, NaN, or unparseable panics rather than being
/// silently read as off, because an A/B whose arms are decided by a typo is not
/// an A/B.
pub fn significance_scale_default() -> f32 {
    static CACHED: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        significance_scale_from(std::env::var(SIGNIFICANCE_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn significance_scale_from(var: Result<String, std::env::VarError>) -> Result<f32, String> {
    match var {
        Err(_) => Ok(0.0),
        Ok(raw) => match raw.trim() {
            "0" | "off" | "false" => Ok(0.0),
            "1" | "on" | "true" => Ok(1.0),
            other => match other.parse::<f32>() {
                Ok(v) if v.is_finite() && v >= 0.0 => Ok(v),
                _ => Err(format!(
                    "{SIGNIFICANCE_ENV}={other:?} is not 0/1/off/on/false/true \
                     nor a finite non-negative multiplier"
                )),
            },
        },
    }
}

/// Environment override for [`significance_scale_default`].
pub const SIGNIFICANCE_ENV: &str = "STREHL_PYRAMID_SIGNIFICANCE";

impl MergeConfig {
    /// The selection exponent for band `k`, `k = 0` finest.
    ///
    /// A geometric ramp: `exponent * sharpen_per_octave^(bands - 1 - k)`, so
    /// the coarsest Laplacian band gets exactly `exponent` and each octave finer
    /// is `sharpen_per_octave` times more selective. Geometric rather than
    /// linear because band power itself falls geometrically with scale, so a
    /// fixed *ratio* per octave is the scale-free choice and the only one that
    /// does not privilege whatever band count happens to be configured.
    pub fn exponent_at(&self, k: usize, bands: usize) -> f32 {
        if self.sharpen_per_octave == 1.0 || bands == 0 {
            return self.exponent;
        }
        let steps = (bands.saturating_sub(1)).saturating_sub(k.min(bands.saturating_sub(1)));
        // Capped so a deep pyramid plus an aggressive ramp cannot produce an
        // exponent that overflows `powf` or makes the weights denormal.
        (self.exponent * self.sharpen_per_octave.powi(steps as i32)).min(MAX_EXPONENT)
    }
}

/// Default [`MergeConfig::exponent`]: the coarsest band's selection exponent.
/// See the field's documentation for why it is 4 with pooled evidence.
pub const DEFAULT_EXPONENT: f32 = 4.0;

/// Ceiling on the per-band selection exponent.
///
/// Set by what `f32` can actually represent, not by taste. The weight spans
/// `(snr/SNR_REF)^p`, and a real stack contains coefficients from around the
/// noise floor up to `snr ~ 1e5` on a bright, sharp edge — a log range of about
/// 7.4 either side of the reference. The overflow-safe bound on `p * ln(r)` is
/// 80, so `p` above about 10 can no longer rank the sharpest coefficients
/// against each other: they all pin to the ceiling and get averaged.
///
/// `8` leaves real headroom and is already close to winner-take-all — a frame
/// with twice another's band energy gets 256 times the weight. If more
/// selectivity than this is ever wanted, the right answer is
/// [`SelectMode::HardMax`], which is exact and cannot overflow, not a larger
/// exponent.
pub const MAX_EXPONENT: f32 = 8.0;

impl Default for MergeConfig {
    fn default() -> Self {
        Self {
            bands: DEFAULT_BANDS,
            gate: 2.0,
            exponent: DEFAULT_EXPONENT,
            // 1.4x per octave. Over a 7-band pyramid this runs 2.000, 2.800,
            // 3.920, 5.488, 7.683, 8.000, 8.000 from coarsest to finest -- the
            // last two capped from 10.756 and 15.059 by `MAX_EXPONENT`. So the
            // fine bands -- where all the acuity is, and where a wrong pick is
            // a single high-frequency coefficient nobody can see -- are near
            // winner-take-all, while the coarse bands, where a wrong pick is
            // the rim, stay gently blended.
            //
            // Stated to three decimals because the rounded form `2 3 4 5 8 8 8`
            // that used to sit here is wrong by up to 0.488, and a rounded
            // constant in a doc comment is how the next reader inherits a wrong
            // premise. `DEFAULT_BANDS` is 7, so any reading of this ladder over
            // six bands is also shifted one index.
            //
            // Chosen by sweeping 1.0 / 1.4 / 2.0 on an 80-frame subsample of
            // `couch-fibers-cpl` (acuity) and `flower-bud-with-background-fern`
            // (rim) and looking at the frames. 1.4 and 2.0 were
            // indistinguishable on both; 1.0 was visibly softer than either on
            // couch-fibers. The gentler of two equals wins, because the risk
            // being traded against sits in the coarse bands.
            sharpen_per_octave: 1.4,
            select: SelectMode::SoftPower,
            admission: AdmissionMode::HardFloor,
            // Weighted since 2026-11-02, together with pooled evidence. The
            // earlier measurement (weighting cost -475 DN of global level on
            // flower-bud-alone-cpl against the mean) took the mean as the
            // reference; but the mean of every frame's base band includes every
            // defocused frame's spread light, which is the glow around bright
            // and dark features on deep stacks. Against truth (synthetic stacks,
            // a held-out burst) and against a locally in-focus composite of a
            // tilted calibration slide, pooled evidence with a weighted base is
            // better: experiments/image-quality-2026-11-02/results.md.
            // `--pyramid-base mean` keeps the earlier arm reachable.
            base: BaseBand::WeightedFromCoarsest,
            // See `DEFAULT_MEAN_COARSE`. 0 until the ladder that chooses it has
            // been run, so this field cannot move a byte until it is measured.
            mean_coarse: mean_coarse_default(),
            // A merge has no basis for emitting a value none of its inputs
            // support. Per-band convexity does not imply reconstruction
            // convexity -- see `Hull`. `hull_default` reads `HULL_ENV`, which
            // is unset in every shipping run and returns `InputRange`.
            hull: hull_default(),
            // See `MergeConfig::hull_lambda`. Chosen by the ladder in
            // `docs/research/BUILD-BLEND.md`; inert unless `hull` is `PerLevel`.
            hull_lambda: 2.0,
            // Both default to the behaviour measured in `BUILD-BLEND.md`, so
            // that the committed 0.953 / 0.917 figures remain reproducible from
            // defaults. The targeted forms are opt-in until they are measured.
            hull_low_only: false,
            fallback: Fallback::Mean,
            fallback_k: 3,
            fallback_power: 4.0,
            hull_from_level: 1,
            significance_scale: significance_scale_default(),
            ensemble: ensemble_gate_default(),
            pooled_evidence: pooled_evidence_default(),
            pooled_evidence_ratio: pooled_evidence_ratio_default(),
            relative_evidence: None,
            one_exposure: None,
        }
    }
}

/// A streaming multi-band merge over any number of frames and colour planes.
///
/// Every field is a sum over frames, which is what makes this a fold.
/// [`absorb`](Self::absorb) is mathematically exact, but floating-point
/// addition is not associative: callers that require byte identity must use
/// worker-independent chunk boundaries and absorb order.
#[derive(Debug, Clone)]
pub struct BandMerge {
    cfg: MergeConfig,
    sizes: Vec<LevelSize>,
    planes: usize,
    /// SoftPower: `sum(w * (L / SOFT_NUMERATOR_SCALE))`, indexed
    /// `[level * planes + plane]`. HardMax stores its selected `L` unscaled.
    num: Vec<Vec<f32>>,
    /// `sum(L)`, same indexing. The fallback numerator where no frame cleared
    /// the noise floor.
    usum: Vec<Vec<f32>>,
    /// `sum(w)`, per level. Shared by every plane, because the selection is
    /// made on green luma only — the same rule the shipped election uses, and
    /// for the same reason: letting a colour plane's own noise drive the
    /// decision is how chroma noise becomes structure.
    den: Vec<Vec<f32>>,
    /// For [`SelectMode::HardMax`]: the best weight seen so far, per level.
    best: Vec<Vec<f32>>,
    /// For [`Fallback::Best`]: the largest `|L|` on the GREEN plane seen so
    /// far, per level. Empty under [`Fallback::Mean`].
    ///
    /// This cannot reuse [`Self::best`]. That field maxes over the gated
    /// weight `w[i]`, and the whole population this serves is the one where
    /// every `w[i]` is zero, so `best` carries no ordering there at all.
    fkey: Vec<Vec<f32>>,
    /// For [`Fallback::Best`]: the coefficient of the frame elected by
    /// [`Self::fkey`], per level and plane. Empty under [`Fallback::Mean`].
    fval: Vec<Vec<f32>>,
    /// Running per-pixel minimum and maximum of the aligned inputs, indexed by
    /// plane, at level-0 size. Empty under [`Hull::Unclamped`].
    ///
    /// Both are folds — `min` and `max` are associative and commutative — so
    /// they stream over any number of frames and [`absorb`](Self::absorb)
    /// stays exact.
    lo: Vec<Vec<f32>>,
    hi: Vec<Vec<f32>>,
    /// Per-level hulls of the frames' **Gaussian** pyramids for levels
    /// `1..sizes.len()`, indexed `(k - 1) * planes + c`. See [`Hull::PerLevel`].
    /// Empty in every other mode.
    lo_lv: Vec<Vec<f32>>,
    hi_lv: Vec<Vec<f32>>,
    /// Per-level noise sigma, same indexing as `lo_lv`. Held as a running
    /// maximum over frames, which is the conservative direction: a wider margin
    /// permits more genuine gain and clamps less, so an error here costs
    /// artifact suppression rather than resolution.
    sig_lv: Vec<Vec<f32>>,
    frames: u32,
    #[cfg(feature = "temporal-energy")]
    temporal_source_range: Option<std::ops::Range<usize>>,
    /// Frames whose contribution was entirely below the noise floor at every
    /// level. Reported, because a stack where this is large is one where the
    /// gate is wrong.
    gain: BandGain,
    /// DIAGNOSTIC ONLY, and empty unless [`WEIGHT_DUMP_ENV`] is set: the
    /// largest weight seen so far at each coefficient, and the index of the
    /// frame that achieved it.
    ///
    /// This cannot reuse [`Self::best`], which is populated only under
    /// [`SelectMode::HardMax`] — the arm that does *not* ship — and carries no
    /// frame index at all.
    ///
    /// Held as a running max rather than a full per-frame history because the
    /// merge is a single-pass fold and storing every frame's weight at every
    /// coefficient is `frames * pixels` floats. The two questions this exists
    /// to answer — is the weight concentrated on one frame, and is that choice
    /// spatially coherent — are both answerable from the max and its argument.
    dmax: Vec<Vec<f32>>,
    darg: Vec<Vec<i32>>,

    /// DIAGNOSTIC ONLY, and empty unless [`WEIGHT_DUMP_ENV`] is set: the sum of
    /// the SQUARED weights at each coefficient, which with [`Self::den`] gives
    /// the participation ratio `n_eff = den^2 / dsq`.
    ///
    /// This exists because [`Self::dmax`] alone cannot answer a question across
    /// DIFFERENT FRAME COUNTS. The winner's share `max(w)/sum(w)` has null value
    /// `1/N` under a plain mean, so it falls as `N` rises whatever the merge
    /// does — comparing it at `N = 63` against `N = 32` would report "the winner
    /// is diluted by depth" for a merge that behaved identically at both, and
    /// for one that behaved randomly. It is a statistic that cannot fail the
    /// hypothesis it would be used to test.
    ///
    /// `n_eff` is the scale-free form of the same question: it counts how many
    /// frames effectively contribute, reading `N` for a plain mean and `1.0` for
    /// winner-take-all, so `n_eff` at one frame count is directly comparable
    /// with `n_eff` at another.
    ///
    /// Like `den` it absorbs by summation. Its diagnostic value is numerically
    /// stable, but its last bits still depend on the association of those
    /// floating-point additions.
    ///
    /// HELD IN `f64`, AND THAT IS NOT FASTIDIOUSNESS. `select_weight` clamps
    /// `p * ln(r)` to `[-80, 80]`, so a thoroughly out-of-focus frame lands at
    /// `exp(-80) ~= 1.8e-35`. That is a perfectly ordinary `f32`, but its SQUARE
    /// is `3.2e-70`, which is below `f32::MIN_POSITIVE` and flushes to zero. In
    /// `f32` this sum reads zero at every coefficient where the whole frame set
    /// sits on the clamp floor, `n_eff` is then `0/0`, and the coefficients most
    /// thoroughly averaged — every frame pinned to an identical floor weight is
    /// exactly a plain mean — are reported as having no answer.
    ///
    /// MEASURED, not anticipated: the `f32` version failed this lane's
    /// commissioning bound on 965 647 coefficients of a 19-frame subject, which
    /// is why the bound is checked rather than assumed.
    dsq: Vec<Vec<f64>>,
    /// DIAGNOSTIC ONLY, empty unless [`WEIGHT_DUMP_ENV`] is set: the caller's
    /// label (its frame index) for each folded frame, in fold order, from
    /// [`Self::label_next_frame`]. [`Self::darg`] numbers frames in the order
    /// the accumulators were absorbed, which is not the stack's order under
    /// half-stacks and chunks; `dlabel[darg]` is the frame (survey Q26 noise
    /// follow-up, 2026-11-28).
    dlabel: Vec<i32>,
    /// DIAGNOSTIC ONLY, empty unless [`WEIGHT_DUMP_ENV`] is set: per level
    /// below [`DUMP_Z_LEVELS`], each folded frame's mean band energy in units
    /// of its own modelled noise energy (the ensemble gate's `z`) over square
    /// tiles of [`DUMP_TILE0`] level-0 coefficients (halved per level), one
    /// row of tiles per frame in fold order. On plain ground this reads each
    /// frame's real noise against the model that gates it.
    dztile: Vec<Vec<f32>>,
    /// Ensemble gate (see [`ensemble_gate_default`]): per selected level, the
    /// largest and the summed band energy over frames, each in units of that
    /// frame's own modelled noise energy. Empty when the gate is off. Both
    /// absorb exactly (max) or by summation (sum).
    zmax: Vec<Vec<f32>>,
    zsum: Vec<Vec<f32>>,
    /// Ensemble gate coherence: per selected level, the sum over frames of the
    /// luma coefficient and of its raw smoothed energy. Signal shared by several
    /// frames adds coherently in the first; independent noise does not.
    lsum: Vec<Vec<f32>>,
    esum: Vec<Vec<f32>>,
    /// The ensemble gate's measured null: the same accumulators as `zmax` ..
    /// `esum`, fed by noise-only probe frames (each frame's own warp and
    /// floor, independent noise), over a central window of each level. Their
    /// statistics' quantiles are the gate's thresholds. Empty when off.
    null: Vec<NullWindow>,
    /// [`Self::release_external_totals`] freed the totals: an external
    /// executor's counter only.
    released: bool,
    /// [`Self::new_device_finish`]: released, but holding what the finish
    /// computes on the host, so it takes a chunk's counts and null windows.
    device_finish: bool,
    /// Depth-guided fusion (`DepthGuide`) and the stack index of the frame
    /// being folded. `None` is the shipping election. Set per frame by
    /// [`Self::set_guide`]; under it `den` sums `t^2`, so the output is the
    /// matched filter `sum(t L) / sum(t^2)`.
    guide: Option<(std::sync::Arc<DepthGuide>, f32)>,
    /// Whether the site planes are folded lifted ([`SITE_LIFT_ENV`]): decided
    /// at construction ([`Self::site_lift`]), read by every executor.
    site_lift: Lift,
    /// Relative evidence across planes ([`MergeConfig::relative_evidence`]):
    /// what it keeps at the coarse levels. `None`, and nothing allocated, when
    /// it is off.
    relative: Option<Box<relative_evidence::Kept>>,
    /// The gate's thresholds of the whole render this merge is one rectangle of
    /// ([`Self::carry_thresholds`]); empty in every ordinary merge.
    carried: Vec<EnsembleThresholds>,
    /// Which plane wins ([`Self::watch`]); `None` in every ordinary merge.
    watch: Option<Box<Watch>>,
}

/// One level's window of the ensemble gate's null accumulators.
#[derive(Debug, Clone, Default)]
struct NullWindow {
    x0: usize,
    y0: usize,
    w: usize,
    h: usize,
    frames: u32,
    zmax: Vec<f32>,
    zsum: Vec<f32>,
    lsum: Vec<f32>,
    esum: Vec<f32>,
}

/// Largest side of a null window, in samples of its level.
const NULL_WINDOW_MAX: usize = 512;
/// Smallest side worth measuring a null on.
const NULL_WINDOW_MIN: usize = 16;
/// Null percentiles at which a statistic's selection ramp starts and ends.
/// The start sits deep in the tail on purpose: a selected coefficient keeps
/// one frame's noise, tens of times the power of an averaged one, so even a
/// small false-alarm rate dominates what is left of the noise. Three tests are
/// combined, so the joint rate is up to three times this.
///
/// MEASURED trade (experiments/image-quality-2026-11-02/results.md): a later
/// start (99.9/99.99) lowered error against truth further on synthetic and
/// burst stacks, but on real paper texture it thinned weak fibres more than
/// 99/99.9 does, and whether that is detail or removed selection inflation is
/// unresolved. The shipped ramp is the conservative one.
const NULL_Q_LO: f64 = 0.99;
const NULL_Q_HI: f64 = 0.999;

/// The ramp percentiles, overridable for commissioning only by
/// `STREHL_PYRAMID_ENSEMBLE_Q=lo,hi` (both in (0, 1), lo < hi).
fn null_quantiles() -> (f64, f64) {
    static CACHED: std::sync::OnceLock<(f64, f64)> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        null_quantiles_from(std::env::var(ENSEMBLE_Q_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

/// Environment override for the ensemble gate's ramp percentiles.
pub const ENSEMBLE_Q_ENV: &str = "STREHL_PYRAMID_ENSEMBLE_Q";

fn null_quantiles_from(var: Result<String, std::env::VarError>) -> Result<(f64, f64), String> {
    match var {
        Err(_) => Ok((NULL_Q_LO, NULL_Q_HI)),
        Ok(raw) => {
            let v: Vec<f64> = raw
                .split(',')
                .filter_map(|t| t.trim().parse().ok())
                .collect();
            match v[..] {
                [lo, hi] if 0.0 < lo && lo < hi && hi < 1.0 => Ok((lo, hi)),
                _ => Err(format!(
                    "{ENSEMBLE_Q_ENV}={raw:?} is not lo,hi with 0 < lo < hi < 1"
                )),
            }
        }
    }
}
/// Null samples expected above a percentile before it is read rather than
/// extrapolated: the ramp start needs `NULL_ABOVE_LO`, the end `NULL_ABOVE_HI`.
const NULL_ABOVE_LO: f64 = 20.0;
const NULL_ABOVE_HI: f64 = 10.0;

// The weight cap protects sum(w), not sum(w * L): exp(80) times a bright
// legal RAW coefficient can overflow f32. A fixed binary scale preserves the
// weights and leaves ample range for 1024 u16-domain frames, including absorb.
// Restore DN only AFTER division by the denominator. Very small products can
// underflow; this is bounded in the independent range controls, not assumed
// bit-identical for arbitrary f32 inputs.
const SOFT_NUMERATOR_SCALE: f32 = 65536.0;

/// The selection weight's log bounds: `w = exp(clamp(p ln r, MIN, MAX))`.
/// The lower bound was -80 until survey 2026-12-05 E10: `exp(-80)` times a
/// coefficient over SOFT_NUMERATOR_SCALE is below the smallest normal f32
/// for every coefficient under 43 DN, so the numerator was subnormal by
/// design and a device that flushes subnormals changed 3.5 % of samples by
/// up to 6,213 DN. At -60 it stays normal for every coefficient above about
/// 1e-7 DN. Only a site where a frame's weight would fall under `exp(-60)`
/// changes (its `r` is under about 1e-3 at the default exponents: noise far
/// under the floor), and there the frames' weights move toward equal. The
/// upper bound stays: lowering it would weigh the two sharpest frames of a
/// strong edge alike.
pub const WEIGHT_LN_MIN: f32 = -60.0;
pub const WEIGHT_LN_MAX: f32 = 80.0;

#[inline]
fn resolve_soft_numerator(numerator: f32, denominator: f32) -> f32 {
    (numerator / denominator) * SOFT_NUMERATOR_SCALE
}

/// `vec![v; n]`, written by the whole pool.
///
/// A zeroed allocation is only free when the memory comes fresh from the
/// OS. The CLI's allocator (mimalloc) reuses what the fold just freed and
/// zeroes it on the calling thread: two sets of totals at 61 MP with colour
/// carry took 0.36-0.59 s each to allocate after a GPU fold (MEASURED on
/// the scarab stack, 2026-11-18). The values are the same in any order.
fn filled(n: usize, v: f32) -> Vec<f32> {
    let mut out = Vec::with_capacity(n);
    out.par_extend(rayon::iter::repeat_n(v, n));
    out
}

impl BandMerge {
    pub fn new(width: usize, height: usize, planes: usize, cfg: MergeConfig) -> Self {
        Self::build(width, height, planes, cfg, false)
    }

    /// The merge [`Self::new`] followed by [`Self::release_external_totals`]
    /// would leave, without allocating (and touching) the totals first: for a
    /// fold an external executor holds on its device from the first frame.
    /// Panics where `release_external_totals` would.
    pub fn new_released(width: usize, height: usize, planes: usize, cfg: MergeConfig) -> Self {
        let merge = Self::build(width, height, planes, cfg, true);
        assert!(
            merge.external_fold_refusal().is_none(),
            "only a merge an external executor folds can release its totals"
        );
        merge
    }

    fn build(width: usize, height: usize, planes: usize, cfg: MergeConfig, released: bool) -> Self {
        assert!(planes > 0, "a merge needs at least one plane");
        if cfg.admission == AdmissionMode::FloorPedestalV1 {
            assert!(
                cfg.select == SelectMode::SoftPower
                    && cfg.gate.is_finite()
                    && cfg.gate > 0.0
                    && cfg.exponent.is_finite()
                    && cfg.exponent > 0.0
                    && cfg.exponent <= MAX_EXPONENT
                    && cfg.sharpen_per_octave.is_finite()
                    && cfg.sharpen_per_octave > 0.0
                    && cfg.significance_scale == 0.0
                    && cfg.base == BaseBand::Mean
                    && cfg.fallback == Fallback::Mean
                    && cfg.mean_coarse == 0
                    && !cfg.hull.bounds_each_level(),
                "FloorPedestalV1: unsupported experimental configuration"
            );
        }
        let sizes = level_sizes(width, height, cfg.bands);
        let nl = sizes.len();
        // A total an external executor holds: empty when `released`, exactly
        // as `release_external_totals` leaves it (`best` is never one: an
        // external fold is soft-power, where it is empty anyway).
        let total =
            |n: usize, v: f32| -> Vec<f32> { if released { Vec::new() } else { filled(n, v) } };
        let per_level =
            || -> Vec<Vec<f32>> { sizes.iter().map(|s| total(s.pixels(), 0.0)).collect() };
        let merge = Self {
            cfg,
            planes,
            num: (0..nl * planes)
                .map(|i| total(sizes[i / planes].pixels(), 0.0))
                .collect(),
            usum: (0..nl * planes)
                .map(|i| total(sizes[i / planes].pixels(), 0.0))
                .collect(),
            den: per_level(),
            fkey: match cfg.fallback {
                Fallback::Mean => Vec::new(),
                _ => {
                    let s = cfg.fallback_slots();
                    (0..nl).map(|k| vec![0.0; sizes[k].pixels() * s]).collect()
                }
            },
            fval: match cfg.fallback {
                Fallback::Mean => Vec::new(),
                _ => {
                    let s = cfg.fallback_slots();
                    (0..nl * planes)
                        .map(|i| vec![0.0; sizes[i / planes].pixels() * s])
                        .collect()
                }
            },
            best: match cfg.select {
                SelectMode::HardMax => sizes.iter().map(|s| vec![0.0; s.pixels()]).collect(),
                SelectMode::SoftPower => Vec::new(),
            },
            // Seeded at the identities so the first frame sets both, rather
            // than seeding from frame 0 and special-casing it.
            lo: match cfg.hull.bounds() {
                true => (0..planes)
                    .map(|_| total(sizes[0].pixels(), f32::INFINITY))
                    .collect(),
                false => Vec::new(),
            },
            hi: match cfg.hull.bounds() {
                true => (0..planes)
                    .map(|_| total(sizes[0].pixels(), f32::NEG_INFINITY))
                    .collect(),
                false => Vec::new(),
            },
            // Coarser-level hulls, indexed `(k - 1) * planes + c` for
            // `k` in `1..sizes.len()`. Level 0 is already `lo`/`hi` and is not
            // duplicated here. Allocated only under [`Hull::PerLevel`], so the
            // default configuration carries no extra memory at all.
            lo_lv: if cfg.hull.bounds_each_level() {
                let mut v = Vec::with_capacity((sizes.len() - 1) * planes);
                for k in 1..sizes.len() {
                    for _ in 0..planes {
                        v.push(vec![f32::INFINITY; sizes[k].pixels()]);
                    }
                }
                v
            } else {
                Vec::new()
            },
            hi_lv: if cfg.hull.bounds_each_level() {
                let mut v = Vec::with_capacity((sizes.len() - 1) * planes);
                for k in 1..sizes.len() {
                    for _ in 0..planes {
                        v.push(vec![f32::NEG_INFINITY; sizes[k].pixels()]);
                    }
                }
                v
            } else {
                Vec::new()
            },
            sig_lv: if cfg.hull.bounds_each_level() {
                let mut v = Vec::with_capacity((sizes.len() - 1) * planes);
                for k in 1..sizes.len() {
                    for _ in 0..planes {
                        v.push(vec![0.0f32; sizes[k].pixels()]);
                    }
                }
                v
            } else {
                Vec::new()
            },
            frames: 0,
            #[cfg(feature = "temporal-energy")]
            temporal_source_range: None,
            // Measured for the depth this plane geometry ACTUALLY reaches, not
            // for `cfg.bands`: `level_sizes` truncates a shallow plane, and a
            // gain vector measured for the requested depth would then be longer
            // or shorter than the pyramid it gates.
            gain: BandGain::measure(sizes.len() - 1),
            dmax: match weight_dump_prefix() {
                None => Vec::new(),
                Some(_) => sizes.iter().map(|s| vec![0.0f32; s.pixels()]).collect(),
            },
            darg: match weight_dump_prefix() {
                None => Vec::new(),
                Some(_) => sizes.iter().map(|s| vec![-1i32; s.pixels()]).collect(),
            },
            dsq: match weight_dump_prefix() {
                None => Vec::new(),
                Some(_) => sizes.iter().map(|s| vec![0.0f64; s.pixels()]).collect(),
            },
            dlabel: Vec::new(),
            dztile: match weight_dump_prefix() {
                None => Vec::new(),
                Some(_) => vec![Vec::new(); DUMP_Z_LEVELS.min(sizes.len() - 1)],
            },
            zmax: if cfg.ensemble {
                per_level()
            } else {
                Vec::new()
            },
            zsum: if cfg.ensemble {
                per_level()
            } else {
                Vec::new()
            },
            lsum: if cfg.ensemble {
                per_level()
            } else {
                Vec::new()
            },
            esum: if cfg.ensemble {
                per_level()
            } else {
                Vec::new()
            },
            null: if cfg.ensemble {
                sizes[..nl - 1]
                    .iter()
                    .map(|sz| {
                        let side = |n: usize| {
                            let margin = (n / 8).max(8);
                            n.saturating_sub(2 * margin).min(NULL_WINDOW_MAX)
                        };
                        let (w, h) = (side(sz.width), side(sz.height));
                        if w < NULL_WINDOW_MIN || h < NULL_WINDOW_MIN {
                            return NullWindow::default();
                        }
                        NullWindow {
                            x0: (sz.width - w) / 2,
                            y0: (sz.height - h) / 2,
                            w,
                            h,
                            frames: 0,
                            zmax: vec![0.0; w * h],
                            zsum: vec![0.0; w * h],
                            lsum: vec![0.0; w * h],
                            esum: vec![0.0; w * h],
                        }
                    })
                    .collect()
            } else {
                Vec::new()
            },
            released,
            device_finish: false,
            guide: None,
            site_lift: Self::site_lift_for(planes, cfg),
            relative: None,
            carried: Vec::new(),
            watch: None,
            sizes,
        };
        match cfg.relative_evidence {
            Some(on) if !released => merge.with_relative_evidence(on),
            _ => merge,
        }
    }

    /// The site lift a new merge of this shape runs: for twelve planes on
    /// unless [`SITE_LIFT_ENV`] turns it off, for four planes (the green
    /// pair) as [`GREEN_PAIR_ENV`] says, when the configuration is the
    /// default route ([`Self::config_refusal`]: the per-level hull's bounds
    /// are per slot and level, which a lifted fold cannot honour, and the
    /// research features read the planes' pyramids).
    fn site_lift_for(planes: usize, cfg: MergeConfig) -> Lift {
        let switch = match planes {
            SITE_LIFT_PLANES => site_lift_default(),
            GREEN_PAIR_PLANES => green_pair_default(),
            _ => false,
        };
        Self::site_lift_decision(planes, cfg, switch)
    }

    /// [`Self::site_lift_for`] with the switch given.
    fn site_lift_decision(planes: usize, cfg: MergeConfig, switch: bool) -> Lift {
        let Some(env) = lift_env(planes) else {
            return Lift::Off;
        };
        if !switch {
            return Lift::Off;
        }
        match Self::config_refusal(cfg) {
            None if planes == SITE_LIFT_PLANES && site_detail_whole_default() => Lift::Whole,
            None => Lift::On,
            Some(why) => {
                static SAID: std::sync::Once = std::sync::Once::new();
                SAID.call_once(|| {
                    eprintln!("site lift       : off for this merge ({why}; {env})");
                });
                Lift::Off
            }
        }
    }

    /// Whether this merge folds its site planes lifted (see [`SITE_LIFT_ENV`]
    /// and [`SITE_LIFT_SLOTS`] for twelve planes, [`GREEN_PAIR_ENV`] and
    /// [`GREEN_PAIR_SLOTS`] for four). An external executor must do the same.
    pub fn site_lift(&self) -> bool {
        self.site_lift != Lift::Off
    }

    /// Whether a lifted merge folds its differences whole ([`SITE_DETAIL_ENV`]).
    /// An external executor must do the same.
    pub fn site_detail_whole(&self) -> bool {
        self.site_lift == Lift::Whole
    }

    /// This lifted twelve-plane merge with its differences folded whole or by
    /// sizes, whatever [`SITE_DETAIL_ENV`] says: for tests and controls. Panics
    /// unless the merge lifts twelve planes and has folded nothing.
    #[must_use]
    pub fn with_site_detail_whole(mut self, whole: bool) -> Self {
        assert!(
            self.planes == SITE_LIFT_PLANES && self.site_lift(),
            "whole differences need twelve lifted planes"
        );
        assert_eq!(self.frames, 0, "set before the first frame");
        self.site_lift = if whole { Lift::Whole } else { Lift::On };
        self
    }

    /// This merge with the site lift set explicitly, whatever
    /// [`SITE_LIFT_ENV`] or [`GREEN_PAIR_ENV`] says: for tests and controls.
    /// Panics unless the merge has twelve or four planes and has folded
    /// nothing, or when asked to lift a configuration
    /// [`Self::config_refusal`] refuses.
    #[must_use]
    pub fn with_site_lift(mut self, on: bool) -> Self {
        assert!(
            lift_env(self.planes).is_some(),
            "the site lift needs twelve or four planes"
        );
        assert_eq!(
            self.frames, 0,
            "the site lift is set before the first frame"
        );
        assert!(
            !on || Self::config_refusal(self.cfg).is_none(),
            "the site lift needs the default route"
        );
        // A device-finish merge holds the green view's totals: move them to
        // the planes the new lift state views.
        let before = self.green_view_planes();
        self.site_lift = if on { Lift::On } else { Lift::Off };
        let after = self.green_view_planes();
        if self.device_finish && before != after {
            let held = before.clone().any(|c| !self.num[c].is_empty());
            for k in 0..self.sizes.len() {
                let n = self.sizes[k].pixels();
                for c in before.clone() {
                    self.num[k * self.planes + c] = Vec::new();
                    self.usum[k * self.planes + c] = Vec::new();
                }
                if held {
                    for c in after.clone() {
                        self.num[k * self.planes + c] = filled(n, 0.0);
                        self.usum[k * self.planes + c] = filled(n, 0.0);
                    }
                }
            }
        }
        self
    }

    /// The placebo: the change of basis without the prediction.
    #[cfg(test)]
    fn with_site_basis_only(mut self) -> Self {
        self = self.with_site_lift(true);
        self.site_lift = Lift::BasisOnly;
        self
    }

    pub fn sizes(&self) -> &[LevelSize] {
        &self.sizes
    }

    /// Fold one noise-only probe frame into the ensemble gate's null.
    ///
    /// `levels` are the probe's Laplacian bands (finest first) for this frame's
    /// own warp, `beta` its measured band floor and `variance` the luma
    /// variance the floor is relative to. Bands beyond any of the three, or
    /// without a window, are skipped and keep the parametric thresholds. A
    /// no-op when the gate is off.
    pub fn add_null_frame(&mut self, levels: &[&[f32]], beta: &[f32], variance: f32) {
        let windows: Vec<Option<Vec<f32>>> = self
            .null_window_rects()
            .into_iter()
            .zip(levels)
            .zip(&self.sizes)
            .map(|((rect, level), sz)| {
                let [x, y, w, h] = rect?;
                (level.len() == sz.pixels()).then(|| {
                    (y..y + h)
                        .flat_map(|r| {
                            level[r * sz.width + x..r * sz.width + x + w]
                                .iter()
                                .copied()
                        })
                        .collect()
                })
            })
            .collect();
        let refs: Vec<Option<&[f32]>> = windows.iter().map(|w| w.as_deref()).collect();
        self.add_null_windows(&refs, beta, variance);
    }

    /// Each level's null window widened by the smoothing kernel's 2-sample
    /// reach, as `[x, y, w, h]` in that level's samples: the only part of a
    /// probe band [`Self::add_null_frame`] reads. `None` where a level has no
    /// window (or the gate is off).
    pub fn null_window_rects(&self) -> Vec<Option<[usize; 4]>> {
        self.null
            .iter()
            .map(|win| (win.w > 0).then(|| [win.x0 - 2, win.y0 - 2, win.w + 4, win.h + 4]))
            .collect()
    }

    /// Count a null frame whose windows are accumulated elsewhere (the GPU),
    /// exactly where [`Self::add_null_windows`] would have accumulated it:
    /// returns each level's energy unit `(beta * variance).max(MIN_POSITIVE)`,
    /// or `None` where that level is skipped. The accumulators themselves come
    /// back through [`Self::null_totals_mut`].
    pub fn note_external_null_frame(&mut self, beta: &[f32], variance: f32) -> Vec<Option<f32>> {
        let n = beta.len().min(self.null.len());
        self.null
            .iter_mut()
            .enumerate()
            .map(|(k, win)| {
                if k >= n || win.w == 0 || beta[k].is_nan() || beta[k] <= 0.0 {
                    return None;
                }
                win.frames += 1;
                Some((beta[k] * variance).max(f32::MIN_POSITIVE))
            })
            .collect()
    }

    /// The ensemble null's accumulators per level, `[zmax, zsum, lsum, esum]`
    /// over its window (`None` without one), for an external fold to write.
    pub fn null_totals_mut(&mut self) -> Vec<Option<[&mut [f32]; 4]>> {
        self.null
            .iter_mut()
            .map(|win| {
                (win.w > 0).then(|| {
                    [
                        &mut win.zmax[..],
                        &mut win.zsum[..],
                        &mut win.lsum[..],
                        &mut win.esum[..],
                    ]
                })
            })
            .collect()
    }

    /// [`Self::add_null_frame`] given only each level's widened window
    /// ([`Self::null_window_rects`]), row-major.
    pub fn add_null_windows(&mut self, windows: &[Option<&[f32]>], beta: &[f32], variance: f32) {
        let n = windows.len().min(beta.len()).min(self.null.len());
        // Levels are independent windows, so they run in parallel; each
        // level's arithmetic is unchanged.
        self.null[..n]
            .par_iter_mut()
            .enumerate()
            .for_each(|(k, win)| {
                // The window plus the smoothing kernel's 2-sample reach, so the
                // window's own energies are exactly the full level's.
                let esz = LevelSize {
                    width: win.w + 4,
                    height: win.h + 4,
                };
                let Some(lv) = windows[k].filter(|lv| lv.len() == esz.pixels()) else {
                    return;
                };
                if win.w == 0 || beta[k].is_nan() || beta[k] <= 0.0 {
                    return;
                }
                let mut e = lv.to_vec();
                let mut scratch = vec![0.0f32; esz.pixels() + esz.width];
                band_energy(lv, esz, &mut e, &mut scratch);
                let unit = (beta[k] * variance).max(f32::MIN_POSITIVE);
                for y in 0..win.h {
                    for x in 0..win.w {
                        let i = y * win.w + x;
                        let j = (y + 2) * esz.width + x + 2;
                        let z = e[j] / unit;
                        win.zmax[i] = win.zmax[i].max(z);
                        win.zsum[i] += z;
                        win.lsum[i] += lv[j];
                        win.esum[i] += e[j];
                    }
                }
                win.frames += 1;
            });
    }
    /// Thresholds for level `k`'s three ensemble statistics: each its null's
    /// `NULL_Q_LO` and `NULL_Q_HI` percentiles, measured from the probe frames when every
    /// folded frame contributed one, else from the white-noise parametric
    /// model. The flag says which.
    fn ensemble_thresholds(&self, k: usize) -> EnsembleThresholds {
        if let Some(carried) = self.carried.get(k) {
            return *carried;
        }
        let frames = self.frames;
        let side = (2 * COHERENCE_WIDE_RADIUS + 1) as f32;
        let p_dominance = dominance_null(frames.max(2) as usize, NU_SMOOTH);
        let p_coherence = chi2_null(NU_SMOOTH);
        // A box of side^2 samples pools about side^2 degrees of freedom where
        // the 5-tap kernel pools NU_SMOOTH from its ~13 samples.
        let p_wide = chi2_null(side * side);
        let parametric = EnsembleThresholds {
            measured: false,
            dominance: p_dominance.ramp(),
            coherence: p_coherence.ramp(),
            wide: p_wide.ramp(),
        };
        if let Some(win) = self
            .null
            .get(k)
            .filter(|w| w.w > 0 && w.frames == frames && frames > 1)
        {
            let rest = |zmax: f32, zsum: f32| (zsum - zmax).max(0.0) / (frames - 1) as f32;
            let dominance: Vec<f32> = win
                .zmax
                .iter()
                .zip(&win.zsum)
                .filter_map(|(m, s)| {
                    let r = rest(*m, *s);
                    (r > 0.0).then(|| m / r)
                })
                .collect();
            let wsz = LevelSize {
                width: win.w,
                height: win.h,
            };
            let mut local: Vec<f32> = win.lsum.iter().map(|v| v * v).collect();
            let mut scratch = vec![0.0f32; wsz.pixels() + wsz.width];
            smooth5(&mut local, wsz, &mut scratch);
            let mut wide_num: Vec<f32> = win.lsum.iter().map(|v| v * v).collect();
            let mut wide_den = win.esum.clone();
            box_smooth(&mut wide_num, wsz, COHERENCE_WIDE_RADIUS);
            box_smooth(&mut wide_den, wsz, COHERENCE_WIDE_RADIUS);
            let interior = |m: usize| {
                (m..win.h - m).flat_map(move |y| (m..win.w - m).map(move |x| y * win.w + x))
            };
            let coherence: Vec<f32> = interior(2)
                .filter(|&i| win.esum[i] > 0.0)
                .map(|i| local[i] / win.esum[i])
                .collect();
            let wide: Vec<f32> = interior(COHERENCE_WIDE_RADIUS)
                .filter(|&i| wide_den[i] > 0.0)
                .map(|i| wide_num[i] / wide_den[i])
                .collect();
            if let (Some(dominance), Some(coherence), Some(wide)) = (
                quantile_pair(dominance, &p_dominance),
                quantile_pair(coherence, &p_coherence),
                quantile_pair(wide, &p_wide),
            ) {
                return EnsembleThresholds {
                    measured: true,
                    dominance,
                    coherence,
                    wide,
                };
            }
        }
        parametric
    }

    /// The ensemble gate's selection blend for every coefficient of level `k`:
    /// `1` keeps the ordinary soft-power selection, `0` takes the plain mean of
    /// all frames, values between interpolate. `None` where the gate does not
    /// judge this level (gate off, a single frame, or an averaged level).
    ///
    /// A coefficient falls back toward the mean only when **every** test below
    /// reads it as noise; any one of them finding signal keeps selection.
    ///
    /// * **Dominance** -- the strongest frame's band energy over the mean energy
    ///   of the *other* frames, both in that frame's own noise units, against
    ///   the same statistic for `N` frames of pure noise (from its
    ///   `NULL_Q_LO` to its `NULL_Q_HI` percentile). Catches detail sharp in one or a few frames.
    /// * **Coherence** -- `smooth5((sum_i L_i)^2) / sum_i smooth5(L_i^2)`. Signal
    ///   shared by `m` frames adds coherently and reads ~`m`; independent noise
    ///   reads ~1, distributed as `chi^2_nu / nu`. Catches weak detail seen by
    ///   many frames, which no single frame's energy can. Needs no noise model.
    ///   Also pooled over a `2r+1` box, which finds weak detail spread over an
    ///   area that one 5x5 window cannot.
    /// * **Typical level** -- the other frames' mean energy above 2-4x the
    ///   modelled noise means real structure everywhere (coarse bands, plateau
    ///   detail), which must not be averaged across focus.
    ///
    /// `nu` is the measured degrees of freedom of the smoothed noise energy for
    /// this stack's actual warps where the probe reported it (resampling and
    /// demosaicing correlate the noise, so it reads well below the white value),
    /// else the white value.
    fn ensemble_blend_level(&self, k: usize) -> Option<Vec<f32>> {
        let nb = self.sizes.len() - 1;
        if self.zmax.is_empty()
            || self.frames < 2
            || self.cfg.select != SelectMode::SoftPower
            || k >= nb
            || k + self.cfg.mean_coarse >= nb
        {
            return None;
        }
        let sz = self.sizes[k];
        let px = sz.pixels();
        let t = self.ensemble_thresholds(k);
        let ((dlo, dhi), (clo, chi), (wlo, whi)) = (
            t.dominance,
            depth_scaled(t.coherence, self.frames, ensemble_n_ref()),
            depth_scaled(t.wide, self.frames, ensemble_n_ref()),
        );
        let mut local: Vec<f32> = self.lsum[k][..px].iter().map(|v| v * v).collect();
        let mut scratch = vec![0.0f32; px + sz.width];
        smooth5(&mut local, sz, &mut scratch);
        let mut wide_num: Vec<f32> = self.lsum[k][..px].iter().map(|v| v * v).collect();
        let mut wide_den: Vec<f32> = self.esum[k][..px].to_vec();
        box_smooth(&mut wide_num, sz, COHERENCE_WIDE_RADIUS);
        box_smooth(&mut wide_den, sz, COHERENCE_WIDE_RADIUS);
        let frames = self.frames;
        let b = (0..px)
            .into_par_iter()
            .map(|j| {
                let e = self.esum[k][j];
                let dominance = dominance_blend(self.zmax[k][j], self.zsum[k][j], frames, dlo, dhi);
                let coherent = if e > 0.0 {
                    log_ramp(local[j] / e, clo, chi)
                } else {
                    1.0
                };
                let wide = if wide_den[j] > 0.0 {
                    log_ramp(wide_num[j] / wide_den[j], wlo, whi)
                } else {
                    0.0
                };
                dominance.max(coherent).max(wide)
            })
            .collect();
        Some(b)
    }

    pub fn frames(&self) -> u32 {
        self.frames
    }

    /// Diagnostic: name the next frame this merge folds (its index in the
    /// stack) for the weight dump's `labels`. Does nothing unless
    /// [`WEIGHT_DUMP_ENV`] is set; changes no arithmetic either way.
    pub fn label_next_frame(&mut self, label: usize) {
        if !self.dmax.is_empty() {
            self.dlabel.push(i32::try_from(label).unwrap_or(i32::MAX));
        }
    }

    /// Why an external executor (the GPU fold) cannot reproduce
    /// [`Self::add_frame_with_gain`] for this merge, or `None` if it can.
    ///
    /// The external fold implements exactly the default route: soft-power
    /// selection, hard-floor admission, pooled evidence, no significance floor,
    /// mean fallback, an input-range hull or none, either base band, portable
    /// weight math, and no diagnostics or research hooks; and with it the rule
    /// of relative evidence ([`MergeConfig::relative_evidence`]).
    pub fn external_fold_refusal(&self) -> Option<&'static str> {
        if !self.dmax.is_empty() {
            return Some("weight diagnostics are on");
        }
        if self.watch.is_some() {
            return Some("the winning plane is noted on the processor only");
        }
        if self.cfg.relative_evidence.is_some() {
            return Self::relative_evidence_refusal(self.cfg, self.planes, self.sizes.len() - 1);
        }
        Self::config_refusal(self.cfg)
    }

    /// Why [`Self::new_released`] would refuse a merge of this configuration
    /// now, or `None`: [`Self::external_fold_refusal`] of the merge
    /// [`Self::new`] would build, but for what the rule of relative evidence
    /// asks of its size ([`Self::relative_evidence_refusal`]).
    pub fn new_released_refusal(cfg: MergeConfig) -> Option<&'static str> {
        if weight_dump_prefix().is_some() {
            return Some("weight diagnostics are on");
        }
        if cfg.relative_evidence.is_some() {
            return Self::relative_evidence_config_refusal(cfg);
        }
        Self::config_refusal(cfg)
    }

    fn config_refusal(c: MergeConfig) -> Option<&'static str> {
        if cfg!(any(
            feature = "m194h-pedestal-causality",
            feature = "native-sensor-transfer",
            feature = "spatial-noise-floor",
            feature = "native-correction-variance",
            feature = "native-green-cue"
        )) {
            return Some("a research feature is compiled into the fold");
        }
        if c.select != SelectMode::SoftPower {
            return Some("selection is not soft-power");
        }
        if c.admission != AdmissionMode::HardFloor {
            return Some("admission is not the hard floor");
        }
        if !c.pooled_evidence {
            return Some("pooled evidence is off");
        }
        if significance_floor(c.gate) * c.significance_scale != 0.0 {
            return Some("the significance floor is on");
        }
        if c.fallback != Fallback::Mean {
            return Some("the fallback is not the mean");
        }
        if c.hull.bounds_each_level() {
            return Some("the per-level hull is on");
        }
        if platform_weight_math() {
            return Some("STREHL_WEIGHT_MATH=platform");
        }
        None
    }

    /// The scalars [`Self::add_frame_with_gain`] uses at each Laplacian level
    /// for a frame with this measured floor, from the same functions.
    pub fn level_scalars(&self, frame_beta: Option<&[f32]>) -> Vec<LevelScalars> {
        let nb = self.sizes.len() - 1;
        (0..nb)
            .map(|k| LevelScalars {
                averaged: k + self.cfg.mean_coarse >= nb,
                beta: Self::beta_for(&self.gain, frame_beta, k),
                gate: self.cfg.gate,
                p: self.cfg.exponent_at(k, nb),
                ratio: self.cfg.pooled_evidence_ratio,
                levels: pooled_levels(self.cfg.pooled_evidence_ratio, k),
                reference: self.weight_reference(k),
            })
            .collect()
    }

    /// What level `k`'s weights are measured from: [`SNR_REF`], and higher with a rule
    /// that needs the room ([`one_exposure::ROOM`]).
    fn weight_reference(&self, k: usize) -> f32 {
        SNR_REF * self.cfg.one_exposure.map_or(1.0, |one| one.room(k))
    }

    pub fn config(&self) -> MergeConfig {
        self.cfg
    }

    pub fn planes(&self) -> usize {
        self.planes
    }

    /// The accumulators an external executor fills, in this merge's own
    /// layout: `num`/`usum` indexed `[level * planes + plane]`, `den` and the
    /// ensemble sums per level (empty when the gate is off), `lo`/`hi` per
    /// plane at level 0 (empty without a hull).
    /// [`Self::totals_mut`] and [`Self::null_totals_mut`] at once, for a caller
    /// writing both.
    pub fn all_totals_mut(&mut self) -> (FoldTotalsMut<'_>, Vec<Option<[&mut [f32]; 4]>>) {
        let null = self
            .null
            .iter_mut()
            .map(|win| {
                (win.w > 0).then(|| {
                    [
                        &mut win.zmax[..],
                        &mut win.zsum[..],
                        &mut win.lsum[..],
                        &mut win.esum[..],
                    ]
                })
            })
            .collect();
        (
            FoldTotalsMut {
                num: &mut self.num,
                usum: &mut self.usum,
                den: &mut self.den,
                zmax: &mut self.zmax,
                zsum: &mut self.zsum,
                lsum: &mut self.lsum,
                esum: &mut self.esum,
                lo: &mut self.lo,
                hi: &mut self.hi,
            },
            null,
        )
    }

    pub fn totals_mut(&mut self) -> FoldTotalsMut<'_> {
        FoldTotalsMut {
            num: &mut self.num,
            usum: &mut self.usum,
            den: &mut self.den,
            zmax: &mut self.zmax,
            zsum: &mut self.zsum,
            lsum: &mut self.lsum,
            esum: &mut self.esum,
            lo: &mut self.lo,
            hi: &mut self.hi,
        }
    }

    /// Count a frame an external executor folded into [`Self::totals_mut`].
    pub fn note_external_frame(&mut self) {
        self.frames += 1;
    }

    /// How [`Self::absorb`] combines each accumulator [`Self::all_totals_mut`]
    /// exposes, for a merge an external executor folds
    /// ([`Self::external_fold_refusal`] is `None`): `absorbed = op(self, other)`
    /// element by element, `self` first. An executor holding a chunk's totals
    /// can apply these straight into the merge it would have absorbed into,
    /// with [`Self::absorb_external_remainder`], instead of first copying them
    /// into a second merge. Kept beside `absorb`, and checked against it.
    pub const EXTERNAL_ABSORB: FoldCombine = FoldCombine {
        num: Combine::Add,
        usum: Combine::Add,
        den: Combine::Add,
        zmax: Combine::Max,
        zsum: Combine::Add,
        lsum: Combine::Add,
        esum: Combine::Add,
        lo: Combine::Min,
        hi: Combine::Max,
        null: [Combine::Max, Combine::Add, Combine::Add, Combine::Add],
    };

    /// The rest of [`Self::absorb`] once an external executor has written the
    /// totals it holds into this merge: `other`'s frame counts, and its
    /// ensemble-null windows at the levels the executor does **not** hold
    /// (`device_null[k]` false or absent), which were accumulated on the host
    /// (`add_null_frame`). With `first`, this merge is new and the executor
    /// copied its totals, so those windows are copied too, as moving `other`
    /// would have; otherwise they are combined as `absorb` combines them.
    /// `other` may have released its totals (its null windows are kept).
    pub fn absorb_external_remainder(
        &mut self,
        other: &BandMerge,
        device_null: &[bool],
        first: bool,
    ) {
        assert!(
            self.external_fold_refusal().is_none() && other.external_fold_refusal().is_none(),
            "external absorption needs a merge an external executor can fold"
        );
        assert!(
            !first || (self.frames == 0 && self.null.iter().all(|n| n.frames == 0)),
            "a first chunk is copied into a new merge"
        );
        assert!(
            !self.released || self.device_finish,
            "cannot absorb into released totals"
        );
        assert_eq!(
            self.site_lift, other.site_lift,
            "cannot absorb a merge with a different site lift"
        );
        assert_eq!(
            (
                &self.sizes,
                self.planes,
                self.cfg.admission,
                self.null.len()
            ),
            (
                &other.sizes,
                other.planes,
                other.cfg.admission,
                other.null.len()
            ),
            "cannot absorb a differently shaped merge"
        );
        let ops = Self::EXTERNAL_ABSORB.null;
        for (k, (dst, src)) in self.null.iter_mut().zip(&other.null).enumerate() {
            dst.frames += src.frames;
            if device_null.get(k).copied().unwrap_or(false) {
                continue;
            }
            let pairs = [
                (&mut dst.zmax, &src.zmax),
                (&mut dst.zsum, &src.zsum),
                (&mut dst.lsum, &src.lsum),
                (&mut dst.esum, &src.esum),
            ];
            for ((d, s), op) in pairs.into_iter().zip(ops) {
                if first {
                    d.copy_from_slice(s);
                } else {
                    op.apply(d, s);
                }
            }
        }
        self.frames += other.frames;
    }

    /// Free the totals an external executor holds on its device
    /// ([`Self::all_totals_mut`] except the small null windows), keeping the
    /// configuration, geometry and counters that its per-frame calls read
    /// ([`Self::level_scalars`], [`Self::note_external_frame`],
    /// [`Self::note_external_null_frame`]). A released merge cannot fold on the
    /// CPU, be absorbed or be collapsed; its counts move with
    /// [`Self::absorb_external_remainder`].
    pub fn release_external_totals(&mut self) {
        assert!(
            self.external_fold_refusal().is_none(),
            "only a merge an external executor folds can release its totals"
        );
        for totals in [
            &mut self.num,
            &mut self.usum,
            &mut self.den,
            &mut self.zmax,
            &mut self.zsum,
            &mut self.lsum,
            &mut self.esum,
            &mut self.lo,
            &mut self.hi,
        ] {
            for values in totals.iter_mut() {
                *values = Vec::new();
            }
        }
        self.relative = None;
        self.released = true;
    }

    /// A merge whose resolve, collapse and hull clamp an external executor
    /// (the GPU fold) performs from totals it keeps on its device (round-3
    /// plan R2). The host holds only what the finish computes on the CPU and
    /// what the run log reads: `den` ([`Self::averaged_fraction`]), the
    /// ensemble sums and null windows ([`Self::finish_plan`]). With
    /// `green_view` it also holds the green planes' `num` and `usum` at every
    /// level, which the desktop's accumulator view reads. The rest is released
    /// as in [`Self::new_released`]: this merge cannot fold, finish or
    /// [`Self::absorb`] on the CPU; it absorbs another of its kind with
    /// [`Self::absorb_device_finish`].
    pub fn new_device_finish(
        width: usize,
        height: usize,
        planes: usize,
        cfg: MergeConfig,
        green_view: bool,
    ) -> Self {
        let mut merge = Self::new_released(width, height, planes, cfg);
        merge.device_finish = true;
        let sizes = merge.sizes.clone();
        for totals in [
            &mut merge.den,
            &mut merge.zmax,
            &mut merge.zsum,
            &mut merge.lsum,
            &mut merge.esum,
        ] {
            for (values, size) in totals.iter_mut().zip(&sizes) {
                *values = filled(size.pixels(), 0.0);
            }
        }
        if green_view {
            let view = merge.green_view_planes();
            for (k, size) in sizes.iter().enumerate() {
                for c in view.clone() {
                    merge.num[k * planes + c] = filled(size.pixels(), 0.0);
                    merge.usum[k * planes + c] = filled(size.pixels(), 0.0);
                }
            }
        }
        merge
    }

    /// The planes the accumulator view resolves (`pyramid-observer.rs`):
    /// green's two CFA sites, averaged; for a lifted merge green's mean
    /// alone (twelve planes: `LL`, slot 4, the mean of its four sites; four
    /// planes: slot 1, the pair's mean), because slot 2 then holds a detail.
    pub fn green_view_planes(&self) -> std::ops::Range<usize> {
        let green_ll = SITE_LIFT_SLOTS[1][0];
        let pair_mean = GREEN_PAIR_SLOTS[0];
        match (self.planes, self.site_lift()) {
            (GREEN_PAIR_PLANES, true) => pair_mean..pair_mean + 1,
            (_, true) => green_ll..green_ll + 1,
            (3.., false) => 1..3,
            _ => 0..1,
        }
    }

    /// [`Self::absorb`] for two [`Self::new_device_finish`] merges: the
    /// totals they hold, combined exactly as `absorb` combines them, and the
    /// frame counts. The executor combines the rest on its device.
    pub fn absorb_device_finish(&mut self, other: &BandMerge) {
        assert!(
            self.device_finish && other.device_finish,
            "absorb_device_finish combines merges whose totals a device holds"
        );
        assert_eq!(
            (
                &self.sizes,
                self.planes,
                self.cfg.admission,
                self.null.len(),
                self.zmax.len()
            ),
            (
                &other.sizes,
                other.planes,
                other.cfg.admission,
                other.null.len(),
                other.zmax.len()
            ),
            "cannot absorb a differently shaped merge"
        );
        assert_eq!(
            self.cfg.select,
            SelectMode::SoftPower,
            "a device finish is soft-power"
        );
        assert_eq!(
            self.cfg.relative_evidence, other.cfg.relative_evidence,
            "cannot absorb a merge with a different rule of evidence"
        );
        assert_eq!(
            self.cfg.one_exposure, other.cfg.one_exposure,
            "cannot absorb a merge that weighs with a different noise"
        );
        assert_eq!(
            self.site_lift, other.site_lift,
            "cannot absorb a merge with a different site lift"
        );
        // `absorb`'s soft-power additions, for the totals held here.
        let add = |dst: &mut [f32], src: &[f32]| {
            assert_eq!(dst.len(), src.len(), "combining unequal accumulators");
            dst.par_iter_mut().zip(src).for_each(|(a, b)| *a += b);
        };
        for k in 0..self.sizes.len() {
            add(&mut self.den[k], &other.den[k]);
            for c in 0..self.planes {
                let i = k * self.planes + c;
                if !self.num[i].is_empty() && !other.num[i].is_empty() {
                    add(&mut self.num[i], &other.num[i]);
                    add(&mut self.usum[i], &other.usum[i]);
                }
            }
        }
        for (dst, src) in self.zmax.iter_mut().zip(&other.zmax) {
            for (a, b) in dst.iter_mut().zip(src) {
                *a = a.max(*b);
            }
        }
        for (dst, src) in self
            .zsum
            .iter_mut()
            .chain(self.lsum.iter_mut())
            .chain(self.esum.iter_mut())
            .zip(other.zsum.iter().chain(&other.lsum).chain(&other.esum))
        {
            for (a, b) in dst.iter_mut().zip(src) {
                *a += b;
            }
        }
        for (dst, src) in self.null.iter_mut().zip(&other.null) {
            dst.frames += src.frames;
            for (a, b) in dst.zmax.iter_mut().zip(&src.zmax) {
                *a = a.max(*b);
            }
            for (a, b) in dst
                .zsum
                .iter_mut()
                .chain(dst.lsum.iter_mut())
                .chain(dst.esum.iter_mut())
                .zip(src.zsum.iter().chain(&src.lsum).chain(&src.esum))
            {
                *a += b;
            }
        }
        self.frames += other.frames;
    }

    pub fn band_gain(&self) -> &BandGain {
        &self.gain
    }

    /// The legacy buffer estimate used to choose canonical reduction chunks.
    ///
    /// This deliberately matches [`Self::accumulator_floats`] without
    /// allocating an accumulator. Its value is part of the output contract:
    /// changing the resulting chunk boundaries changes floating-point
    /// association and therefore output bytes.
    pub fn planning_accumulator_floats(
        width: usize,
        height: usize,
        planes: usize,
        cfg: MergeConfig,
    ) -> usize {
        let sizes = level_sizes(width, height, cfg.bands);
        let per_level: usize = sizes.iter().map(LevelSize::pixels).sum();
        per_level
            * (2 * planes
                + 1
                + 4 * usize::from(cfg.ensemble)
                + usize::from(cfg.select == SelectMode::HardMax)
                + usize::from(cfg.fallback != Fallback::Mean) * cfg.fallback_slots() * (planes + 1))
            + usize::from(cfg.hull.bounds()) * 2 * planes * sizes[0].pixels()
    }

    /// Legacy accumulator estimate retained for canonical chunk planning.
    ///
    /// This excludes optional per-level hull and diagnostic storage, so it is
    /// not a process-peak measurement.
    pub fn accumulator_floats(&self) -> usize {
        let per_level: usize = self.sizes.iter().map(LevelSize::pixels).sum();
        per_level
            * (2 * self.planes
                + 1
                + 4 * usize::from(!self.zmax.is_empty())
                + usize::from(!self.best.is_empty())
                + usize::from(!self.fkey.is_empty())
                    * self.cfg.fallback_slots()
                    * (self.planes + 1))
            + self.lo.iter().chain(&self.hi).map(Vec::len).sum::<usize>()
    }

    /// Restore the additive, extrema and diagnostic identities without
    /// releasing any of the accumulator's storage.
    ///
    /// This is the bounded-memory counterpart to [`Self::absorb`]: a caller
    /// can fold one canonical chunk, absorb it left-to-right, reset this
    /// scratch accumulator and fold the next chunk without retaining one
    /// full-frame accumulator per chunk.
    /// Fold the next frame with depth-guided weights (`DepthGuide`): `frame`
    /// is its index in the stack (the depth map's units). Requires
    /// [`SelectMode::SoftPower`] and the ensemble gate off, which the merge
    /// would otherwise apply on top of weights it did not compute.
    pub fn set_guide(&mut self, guide: std::sync::Arc<DepthGuide>, frame: f32) {
        assert!(
            self.cfg.select == SelectMode::SoftPower && (guide.is_prior() || !self.cfg.ensemble),
            "depth-guided fusion needs soft selection with the ensemble gate off"
        );
        assert!(frame.is_finite());
        self.guide = Some((guide, frame));
    }

    pub fn reset_for_reuse(&mut self) {
        #[cfg(feature = "m194h-pedestal-causality")]
        m194h::reset(self);
        for values in self
            .num
            .iter_mut()
            .chain(&mut self.usum)
            .chain(&mut self.den)
            .chain(&mut self.best)
            .chain(&mut self.fkey)
            .chain(&mut self.fval)
            .chain(&mut self.sig_lv)
            .chain(&mut self.dmax)
            .chain(&mut self.zmax)
            .chain(&mut self.zsum)
            .chain(&mut self.lsum)
            .chain(&mut self.esum)
        {
            values.fill(0.0);
        }
        for values in self.lo.iter_mut().chain(&mut self.lo_lv) {
            values.fill(f32::INFINITY);
        }
        for values in self.hi.iter_mut().chain(&mut self.hi_lv) {
            values.fill(f32::NEG_INFINITY);
        }
        for values in &mut self.darg {
            values.fill(-1);
        }
        for values in &mut self.dsq {
            values.fill(0.0);
        }
        if let Some(relative) = &mut self.relative {
            relative.reset();
        }
        self.dlabel.clear();
        for rows in &mut self.dztile {
            rows.clear();
        }
        for win in &mut self.null {
            win.frames = 0;
            for v in [&mut win.zmax, &mut win.zsum, &mut win.lsum, &mut win.esum] {
                v.fill(0.0);
            }
        }
        self.frames = 0;
        #[cfg(feature = "temporal-energy")]
        {
            self.temporal_source_range = None;
        }
    }

    /// The band-noise floor to use at level `k`: the caller's measured value if
    /// it supplied one for that band, else the white-noise model.
    ///
    /// The length fallback is load-bearing, not defensive. BUILD-GATE measured
    /// the warp's effect as **-35% to -46% at band 0, -4% to -12% at band 1 and
    /// under 2% at bands 2-3**, so a caller correcting only the bands where the
    /// effect is real passes a short slice and the rest stay white. Silently
    /// extending a short slice with its last element would instead push a
    /// band-0-sized correction into bands that measurably do not have one.
    fn beta_for(gain: &BandGain, frame_beta: Option<&[f32]>, k: usize) -> f32 {
        let beta = match frame_beta {
            Some(fb) if k < fb.len() => fb[k],
            _ => gain.beta(k),
        };
        match band_noise_scale().get(k) {
            Some(&scale) => beta * scale,
            None => beta,
        }
    }

    /// The weight cap bounds weights, not weighted sums. Refuse overflow before
    /// a hull clamp or writer could turn unsupported arithmetic into an image.
    fn assert_pedestal_accumulators_finite(&self) {
        if self.cfg.admission == AdmissionMode::FloorPedestalV1 {
            assert!(
                self.num
                    .iter()
                    .chain(&self.den)
                    .chain(&self.usum)
                    .flatten()
                    .all(|v| v.is_finite()),
                "FloorPedestalV1: nonfinite accumulator"
            );
        }
    }

    /// Fold one frame in.
    ///
    /// `planes` are the frame's colour planes, black-subtracted, all at level-0
    /// size. `luma` is the plane the selection is made on — green luma, so that
    /// the decision is the same one the shipped election makes. `variance` is
    /// the per-pixel level-0 noise variance of `luma`, from [`luma_variance`].
    ///
    /// Exactly [`add_frame_with_gain`](Self::add_frame_with_gain) with
    /// `frame_beta: None`. Kept as a separate entry point rather than adding a
    /// parameter to two dozen call sites: `None` restores the shipping
    /// white-noise floor, so every caller that has not opted in is bit-identical
    /// *by construction* and not by a test that each `None` was typed correctly.
    pub fn add_frame(
        &mut self,
        planes: &[&[f32]],
        luma: &[f32],
        variance: &[f32],
        ws: &mut FrameWorkspace,
    ) {
        self.add_frame_with_gain(planes, luma, variance, None, ws);
    }

    /// Fold one frame in, with an optional **measured** band-noise floor for
    /// *this frame*.
    ///
    /// # Why this exists
    ///
    /// [`BandGain`] measures `beta[k]` by pushing white noise through the
    /// pyramid, so it is the noise transfer of a frame whose samples are
    /// independent. That describes an **unwarped** frame and nothing else. Once
    /// a frame has been resampled onto the reference grid its noise is
    /// correlated by the interpolation kernel, its band-0 power falls, and the
    /// white-noise `beta` over-states the floor — so the gate averages pixels it
    /// should have let select.
    ///
    /// BUILD-GATE measured that over-statement at band 0 as
    /// `beta_actual / beta_white` in **0.3432 … 0.9981** over eight
    /// representative warps, in **both** gather arms, every entry below 1.0.
    /// With `gate = 2.0` that puts the bar at up to **3.7x** the true noise
    /// power rather than the intended 2.0x. It is not a property of the gather
    /// arm and it is not a constant: the two arms are different *periodic
    /// functions* of sub-pixel warp phase, with periods of one plane-pixel and
    /// one full-res pixel respectively, and their curves cross. No scalar
    /// correction can be right for both, which is why this takes a measurement
    /// and not a factor.
    ///
    /// # Contract
    ///
    /// `frame_beta[k]` is the measured `E[L_k^2] / sigma_0^2` for this frame's
    /// actual warp, on the same grid and through the same operators
    /// [`BandGain`] uses. Bands beyond its length fall back to the white value,
    /// which is what lets a caller correct only the bands where the effect is
    /// real. `None` is the shipping white-noise floor, unchanged.
    ///
    /// An **unwarped** frame must pass `None` or a slice equal to
    /// [`BandGain::all`]; BUILD-GATE's C1 and C4 controls both return the white
    /// value to 0.00% and +0.000% for the identity warp, so an unwarped frame
    /// is bit-identical either way. That is what keeps an align-refused stack,
    /// and a `--no-align` render, byte-frozen.
    pub fn add_frame_with_gain(
        &mut self,
        planes: &[&[f32]],
        luma: &[f32],
        variance: &[f32],
        frame_beta: Option<&[f32]>,
        ws: &mut FrameWorkspace,
    ) {
        self.add_frame_with_gain_impl(
            planes,
            luma,
            variance,
            frame_beta,
            ws,
            #[cfg(feature = "native-green-cue")]
            None,
            #[cfg(feature = "native-correction-variance")]
            fine_support_candidate::environment_mode(),
            None,
            #[cfg(feature = "temporal-energy")]
            None,
        );
    }

    /// The ordinary fold with a read-only observer at existing work boundaries.
    /// Observations return nothing and are not part of any numerical decision.
    pub fn add_frame_with_gain_observed(
        &mut self,
        planes: &[&[f32]],
        luma: &[f32],
        variance: &[f32],
        frame_beta: Option<&[f32]>,
        ws: &mut FrameWorkspace,
        observer: &dyn MergeObserver,
    ) {
        self.add_frame_with_gain_impl(
            planes,
            luma,
            variance,
            frame_beta,
            ws,
            #[cfg(feature = "native-green-cue")]
            None,
            #[cfg(feature = "native-correction-variance")]
            fine_support_candidate::environment_mode(),
            Some(observer),
            #[cfg(feature = "temporal-energy")]
            None,
        );
    }

    /// Explicit experimental mode for generated controls. Ordinary consumers
    /// use the validated, default-off environment route above.
    #[cfg(feature = "native-correction-variance")]
    pub fn add_frame_with_fine_support(
        &mut self,
        planes: &[&[f32]],
        luma: &[f32],
        variance: &[f32],
        frame_beta: Option<&[f32]>,
        ws: &mut FrameWorkspace,
        mode: fine_support_candidate::Mode,
    ) {
        self.add_frame_with_gain_impl(
            planes,
            luma,
            variance,
            frame_beta,
            ws,
            #[cfg(feature = "native-green-cue")]
            None,
            mode,
            None,
            #[cfg(feature = "temporal-energy")]
            None,
        );
    }

    #[cfg(feature = "native-green-cue")]
    pub fn add_frame_with_green_cue(
        &mut self,
        planes: &[&[f32]],
        luma: &[f32],
        variance: &[f32],
        frame_beta: Option<&[f32]>,
        ws: &mut FrameWorkspace,
        cue: &native_green_cue::Cue,
    ) {
        let n = self.sizes[0].pixels();
        assert_eq!(cue.energy.len(), n);
        assert_eq!(cue.variance.len(), n);
        assert_eq!(cue.valid.len(), n);
        self.add_frame_with_gain_impl(
            planes,
            luma,
            variance,
            frame_beta,
            ws,
            Some(cue),
            #[cfg(feature = "native-correction-variance")]
            fine_support_candidate::environment_mode(),
            None,
            #[cfg(feature = "temporal-energy")]
            None,
        );
    }

    fn build_guide_fields(&self, luma: &[f32], variance: &[f32], ws: &mut FrameWorkspace) {
        // Independent pyramids with their own workspaces: built concurrently.
        let FrameWorkspace {
            ws: ws_luma,
            ws_var,
            luma: luma_pyr,
            var: var_pyr,
            chain,
            parts,
            ..
        } = ws;
        let on = self.relative.as_ref().map(|r| r.on);
        rayon::join(
            || luma_pyr.build_shown(luma, ws_luma, |levels| chain.keep_light(levels, on)),
            || {
                let variance = match self.cfg.one_exposure {
                    Some(rule) => parts.split(rule, luma, variance, &self.sizes, ws_var),
                    None => {
                        parts.clear();
                        variance
                    }
                };
                var_pyr.build_gaussian(variance, ws_var);
            },
        );
        #[cfg(feature = "spatial-noise-floor")]
        ws.spatial_noise_floor.prepare(variance, &self.sizes);
    }

    // Keep the optional temporal guide on the shared arithmetic seam.
    #[cfg_attr(feature = "temporal-energy", allow(clippy::too_many_arguments))]
    fn add_frame_with_gain_impl(
        &mut self,
        planes: &[&[f32]],
        luma: &[f32],
        variance: &[f32],
        frame_beta: Option<&[f32]>,
        ws: &mut FrameWorkspace,
        #[cfg(feature = "native-green-cue")] cue: Option<&native_green_cue::Cue>,
        #[cfg(feature = "native-correction-variance")] fine_mode: fine_support_candidate::Mode,
        observer: Option<&dyn MergeObserver>,
        #[cfg(feature = "temporal-energy")] temporal: Option<&temporal_energy::Ready>,
    ) {
        assert_eq!(planes.len(), self.planes, "wrong number of planes");
        let n0 = self.sizes[0].pixels();
        assert_eq!(luma.len(), n0);
        assert_eq!(variance.len(), n0);
        assert!(
            self.relative.is_none() || self.guide.is_none(),
            "relative evidence needs the fold's own selection, not a depth guide"
        );
        assert!(
            self.cfg.one_exposure.is_none()
                || self.guide.is_none() && Self::one_exposure_refusal(self.cfg).is_none(),
            "one exposure's noise needs the fold's own selection"
        );
        // Compiled into every desktop package, and `None` there unless
        // `STREHL_TEMPORAL_ENERGY` asks for it.
        #[cfg(feature = "temporal-energy")]
        assert!(
            self.relative.is_none() || temporal.is_none(),
            "relative evidence needs the frame's own evidence, not a temporal guide's"
        );

        #[cfg(feature = "native-correction-variance")]
        fine_support_candidate::validate_config(fine_mode, self.cfg);
        #[cfg(all(feature = "native-correction-variance", feature = "native-green-cue"))]
        assert!(
            fine_mode == fine_support_candidate::Mode::Off || cue.is_none(),
            "fine support cannot combine with the original-CFA green cue"
        );

        #[cfg(feature = "m194h-pedestal-causality")]
        m194h::begin_frame(self, frame_beta);

        #[cfg(feature = "native-sensor-transfer")]
        native_sensor_transfer::begin_frame(self, frame_beta);

        // 1. The selection pyramid, and the noise pyramid beside it.
        if let Some(observer) = observer {
            observer.phase(FoldPhase::PyramidStarted);
        }
        self.build_guide_fields(luma, variance, ws);
        #[cfg(all(feature = "temporal-energy", feature = "spatial-noise-floor"))]
        if temporal.is_some() {
            assert!(
                ws.spatial_noise_floor.level(0).is_none(),
                "temporal experiment cannot combine an active spatial floor"
            );
        }
        if let Some(observer) = observer {
            observer.phase(FoldPhase::PyramidReady);
        }

        // 2. Per band, a noise-corrected local energy, then a weight.
        let nb = self.sizes.len() - 1;
        for k in 0..nb {
            if let Some(observer) = observer {
                observer.phase(FoldPhase::FocusStarted(k));
            }
            let sz = self.sizes[k];
            let px = sz.pixels();
            let lv = ws.luma.level(k);
            let sq = &mut ws.sq[..px];
            band_energy(lv, sz, sq, &mut ws.smooth_scratch);
            if energy_leave_one_out() {
                leave_own_tap_out(lv, sq);
            }
            #[cfg(feature = "temporal-energy")]
            if let Some(band) = temporal.and_then(|ready| ready.band(k)) {
                sq.copy_from_slice(&band.energy);
            }
            // Diagnostic (`STREHL_PYRAMID_WEIGHT_DUMP` only): this frame's
            // energy in its own noise units, per tile. Reads, writes nothing
            // the merge uses.
            if k < self.dztile.len() {
                let beta = Self::beta_for(&self.gain, frame_beta, k);
                let tiles = z_tile_means(
                    sq,
                    ws.var.level(k),
                    sz,
                    beta,
                    noise_unit_min(),
                    dump_tile(k),
                );
                self.dztile[k].extend_from_slice(&tiles);
            }
            // The coarsest `mean_coarse` bands are averaged, not selected: see
            // `DEFAULT_MEAN_COARSE`. Zeroing the weight routes every coefficient
            // through the unweighted fallback in `finish_level`, which is the
            // same mechanism `BaseBand::Mean` uses -- so this is exactly a mean,
            // not a very soft selection.
            //
            // Interaction with `BaseBand::WeightedFromCoarsest`, stated because
            // it is silent otherwise: that arm reduces `ws.weight` from band
            // `nb - 1` onto the base grid, so if that band is averaged the base
            // weight it derives is zero and the base becomes a mean too. That is
            // the consistent reading -- a base weighted by a band that carries
            // no selection is not weighted -- and it affects only the non-default
            // arm.
            let averaged = k + self.cfg.mean_coarse >= nb;
            let w = &mut ws.weight[..px];
            if let Some((guide, frame)) = &self.guide
                && guide.guides(k)
            {
                // Depth-guided fusion: the weight is the band's transfer at
                // this frame's distance from the measured focus plane. See
                // `DepthGuide`. A `mean_coarse` band is still a plain mean.
                if averaged {
                    w.fill(0.0);
                } else {
                    guide.fill(k, *frame, w);
                }
            } else if averaged {
                w.fill(0.0);
            } else {
                let beta = Self::beta_for(&self.gain, frame_beta, k);
                let gate = self.cfg.gate;
                // Sharper toward the fine bands: see `MergeConfig::sharpen_per_octave`.
                let p = self.cfg.exponent_at(k, nb);
                // Zero disables the significance test and restores the shipping
                // weight bit for bit: see `select_weight`.
                let r_floor = significance_floor(gate) * self.cfg.significance_scale;
                let vv = ws.var.level(k);
                #[cfg(feature = "spatial-noise-floor")]
                let vv = ws.spatial_noise_floor.level(k).unwrap_or(vv);
                let pooled = self.cfg.pooled_evidence;
                #[cfg(feature = "temporal-energy")]
                let temporal_band = temporal.and_then(|ready| ready.band(k)).is_some();
                #[cfg(not(feature = "temporal-energy"))]
                let temporal_band = false;
                #[cfg(test)]
                let temporal_band = temporal_band || FORCE_GENERAL_ROUTE.with(|f| f.get());
                if pooled && !temporal_band {
                    // The default route: every per-coefficient step of the
                    // general route below, in one sweep. See
                    // `fused_pooled_level`.
                    let reference = self.weight_reference(k);
                    let ensemble = (!self.zmax.is_empty()).then(|| EnsembleSums {
                        zmax: &mut self.zmax[k][..px],
                        zsum: &mut self.zsum[k][..px],
                        lsum: &mut self.lsum[k][..px],
                        esum: &mut self.esum[k][..px],
                    });
                    if k > 0 {
                        let prev = self.sizes[k - 1];
                        reduce(
                            &ws.ev[..prev.pixels()],
                            prev,
                            &mut ws.ev_next[..px],
                            &mut ws.smooth_scratch,
                        );
                    }
                    // Level 1 is the only one whose reduced evidence is the
                    // finest level's alone: from there it goes on by itself.
                    if let Some(relative) = self.relative.as_ref().filter(|_| k == 1) {
                        ws.chain.start(
                            &ws.ev_next[..px],
                            relative.on.finest,
                            &self.sizes,
                            &mut ws.smooth_scratch,
                        );
                    }
                    fused_pooled_level(
                        FusedLevel {
                            first: k == 0,
                            beta,
                            gate,
                            p,
                            r_floor,
                            ratio: self.cfg.pooled_evidence_ratio,
                            levels: pooled_levels(self.cfg.pooled_evidence_ratio, k),
                            admission: self.cfg.admission,
                            reference,
                        },
                        sq,
                        vv,
                        ws.parts.level(k),
                        lv,
                        &ws.ev_next[..px],
                        &mut ws.ev[..px],
                        w,
                        ensemble,
                    );
                } else {
                    if pooled {
                        // Pooled focus evidence: this band's energy in its own
                        // noise units, plus the finer bands' evidence reduced onto
                        // this grid. Coarse band energy barely depends on focus (a
                        // defocused frame's blur spreads light, which can raise it),
                        // while the finer bands it summarises do.
                        let unit_min = noise_unit_min();
                        let unit = |v: f32| (beta * v.max(0.0)).max(unit_min);
                        let ratio = self.cfg.pooled_evidence_ratio;
                        // Element-wise, so parallel: these were serial passes over
                        // every coefficient and set a floor on the fold's speed.
                        if k == 0 {
                            ws.ev[..px]
                                .par_iter_mut()
                                .zip(sq.par_iter())
                                .zip(vv.par_iter())
                                .for_each(|((ev, e), v)| *ev = *e / unit(*v));
                        } else {
                            let prev = self.sizes[k - 1];
                            reduce(
                                &ws.ev[..prev.pixels()],
                                prev,
                                &mut ws.ev_next[..px],
                                &mut ws.smooth_scratch,
                            );
                            ws.ev[..px]
                                .par_iter_mut()
                                .zip(ws.ev_next[..px].par_iter())
                                .zip(sq.par_iter().zip(vv.par_iter()))
                                .for_each(|((ev, n), (e, v))| *ev = ratio * *n + *e / unit(*v));
                        }
                        // The mean over the pooled levels, back in this band's
                        // energy units: its noise expectation is unchanged, so the
                        // floor and the weight need no other change.
                        let levels = pooled_levels(ratio, k);
                        ws.eff[..px]
                            .par_iter_mut()
                            .zip(ws.ev[..px].par_iter())
                            .zip(vv.par_iter())
                            .for_each(|((out, ev), v)| *out = unit(*v) * *ev / levels);
                    }
                    let sel: &[f32] = if pooled { &ws.eff[..px] } else { sq };
                    w.par_iter_mut()
                        .zip(sel.par_iter())
                        .zip(vv)
                        .enumerate()
                        .for_each(|(_i, ((w, e), v))| {
                            // The floor at this band's scale: the level-0 variance
                            // carried down to this grid, times the measured band gain.
                            let floor = band_floor(gate, beta, *v);
                            #[cfg(feature = "temporal-energy")]
                            let floor = temporal
                                .and_then(|ready| ready.band(k))
                                .map_or(floor, |band| band.floor[_i]);
                            match self.cfg.admission {
                                AdmissionMode::HardFloor => {
                                    let excess = (*e - floor).max(0.0);
                                    *w = select_weight(excess, floor, p, r_floor);
                                }
                                AdmissionMode::FloorPedestalV1 => {
                                    assert!(v.is_finite(), "FloorPedestalV1: invalid variance");
                                    *w = pedestal_weight(*e, floor, p);
                                }
                            }
                        });
                    if !self.zmax.is_empty() {
                        // Energy in units of this frame's own expected noise energy
                        // (the floor without the gate multiplier).
                        self.zmax[k][..px]
                            .par_iter_mut()
                            .zip(self.zsum[k][..px].par_iter_mut())
                            .zip(sq.par_iter())
                            .zip(vv)
                            .for_each(|(((zm, zs), e), v)| {
                                let z = *e / (beta * v.max(0.0)).max(noise_unit_min());
                                *zm = zm.max(z);
                                *zs += z;
                            });
                        self.lsum[k][..px]
                            .par_iter_mut()
                            .zip(self.esum[k][..px].par_iter_mut())
                            .zip(lv.par_iter())
                            .zip(sq.par_iter())
                            .for_each(|(((ls, es), l), e)| {
                                *ls += l;
                                *es += e;
                            });
                    }
                }
            }
            #[cfg(feature = "native-green-cue")]
            if k == 0 && !averaged {
                if let Some(cue) = cue {
                    let gate = self.cfg.gate;
                    let p = self.cfg.exponent_at(k, nb);
                    let r_floor = significance_floor(gate) * self.cfg.significance_scale;
                    w.par_iter_mut().enumerate().for_each(|(i, w)| {
                        if cue.valid[i] {
                            let e = cue.energy[i];
                            let floor = gate * cue.variance[i];
                            *w = match self.cfg.admission {
                                AdmissionMode::HardFloor => {
                                    select_weight((e - floor).max(0.0), floor, p, r_floor)
                                }
                                AdmissionMode::FloorPedestalV1 => pedestal_weight(e, floor, p),
                            };
                        }
                    });
                }
            }
            #[cfg(feature = "native-correction-variance")]
            if k == 0 && !averaged {
                fine_support_candidate::rewrite_weights(
                    fine_mode,
                    sq,
                    ws.var.level(0),
                    sz,
                    Self::beta_for(&self.gain, frame_beta, 0),
                    self.cfg.gate,
                    self.cfg.exponent_at(0, nb),
                    significance_floor(self.cfg.gate) * self.cfg.significance_scale,
                    w,
                    &mut ws.smooth_scratch,
                    &mut ws.fine_support,
                );
            }
            #[cfg(feature = "m194h-pedestal-causality")]
            m194h::band(
                self,
                k,
                planes,
                &mut ws.plane,
                sq,
                ws.var.level(k),
                Self::beta_for(&self.gain, frame_beta, k),
                w,
            );
            #[cfg(feature = "native-sensor-transfer")]
            native_sensor_transfer::band(self, k, averaged, frame_beta, lv, ws.var.level(k), sq, w);
            // The surface prior (`DepthGuide::into_prior`): the election's own
            // weights, times this frame's closeness to the measured surface.
            // An averaged level's zero weights stay zero (a plain mean).
            if let Some((guide, frame)) = &self.guide
                && guide.is_prior()
                && !averaged
            {
                guide.multiply(k, *frame, w);
            }
            if let Some(observer) = observer {
                let observed_variance = ws.var.level(k);
                #[cfg(feature = "spatial-noise-floor")]
                let observed_variance =
                    ws.spatial_noise_floor.level(k).unwrap_or(observed_variance);
                let observed_variance = Some(observed_variance);
                let floor_multiplier = self.cfg.gate * Self::beta_for(&self.gain, frame_beta, k);
                #[cfg(feature = "temporal-energy")]
                let absolute_floor = temporal
                    .and_then(|ready| ready.band(k))
                    .map(|band| band.floor.as_slice());
                #[cfg(feature = "temporal-energy")]
                let observed_variance = if absolute_floor.is_some() {
                    None
                } else {
                    observed_variance
                };
                #[cfg(feature = "temporal-energy")]
                let floor_multiplier = if absolute_floor.is_some() {
                    1.0
                } else {
                    floor_multiplier
                };
                observer.band(BandObservation {
                    level: k,
                    size: sz,
                    energy: Some(sq),
                    variance: observed_variance,
                    floor_multiplier,
                    weights: w,
                    #[cfg(feature = "temporal-energy")]
                    absolute_floor,
                });
                observer.phase(FoldPhase::FoldStarted(k));
            }
            self.accumulate_level(k, planes, &mut ws.plane, w);
            self.accumulate_relative(k, frame_beta, ws);
            if let Some(observer) = observer {
                observer.phase(FoldPhase::FoldFinished(k));
            }
        }

        #[cfg(feature = "m194h-pedestal-causality")]
        m194h::base(self, planes, &mut ws.plane);

        // 3. The base band.
        //
        // `ws.weight` still holds the coarsest Laplacian band's weight from the
        // loop above, so the base weight is that field reduced once onto the
        // base grid — carried through the same operator, so it is band-limited
        // in exactly the way every other level's weight is. Under
        // [`BaseBand::Mean`] it is simply zero everywhere, which routes every
        // base coefficient through the unweighted fallback.
        let kb = nb;
        let szb = self.sizes[kb];
        match self.cfg.base {
            // With no Laplacian band there is no selection to weight by: the
            // base is the mean (and `nb - 1` below would underflow).
            BaseBand::Mean => ws.coarse[..szb.pixels()].fill(0.0),
            BaseBand::WeightedFromCoarsest if nb == 0 => ws.coarse[..szb.pixels()].fill(0.0),
            BaseBand::WeightedFromCoarsest => {
                let prev = self.sizes[nb - 1];
                reduce(
                    &ws.weight[..prev.pixels()],
                    prev,
                    &mut ws.coarse[..szb.pixels()],
                    &mut ws.smooth_scratch,
                );
            }
        }
        #[cfg(feature = "native-sensor-transfer")]
        native_sensor_transfer::base(
            self,
            kb,
            ws.luma.level(kb),
            ws.var.level(kb),
            &ws.coarse[..szb.pixels()],
        );
        if let Some(observer) = observer {
            observer.band(BandObservation {
                level: kb,
                size: szb,
                energy: None,
                variance: None,
                floor_multiplier: 0.0,
                weights: &ws.coarse[..szb.pixels()],
                #[cfg(feature = "temporal-energy")]
                absolute_floor: None,
            });
            observer.phase(FoldPhase::FoldStarted(kb));
        }
        Self::accumulate_level(self, kb, planes, &mut ws.plane, &ws.coarse[..szb.pixels()]);
        self.accumulate_relative(kb, frame_beta, ws);
        if let Some(observer) = observer {
            observer.phase(FoldPhase::FoldFinished(kb));
        }

        // 4. The hull of the aligned inputs, which the reconstruction will be
        //    confined to. Taken from the frames as supplied — before any
        //    decomposition — because it is a statement about the observations,
        //    not about the representation.
        if self.cfg.hull.bounds() {
            self.lo
                .par_iter_mut()
                .zip(self.hi.par_iter_mut())
                .zip(planes.par_iter())
                .for_each(|((lo, hi), plane)| {
                    lo[..n0]
                        .par_iter_mut()
                        .zip(hi[..n0].par_iter_mut())
                        .zip(plane.par_iter())
                        .for_each(|((l, h), v)| {
                            *l = l.min(*v);
                            *h = h.max(*v);
                        });
                });
        }
        // 4b. The same statement about the observations, made at every coarser
        //     scale. See [`Hull::PerLevel`]. The frame's GAUSSIAN pyramid is the
        //     right object here, not its Laplacian: during collapse the partial
        //     reconstruction at level `k` is an estimate of the frames' Gaussian
        //     at level `k`, so that is what it has to be confined to. Bounding
        //     the Laplacian band instead would be a no-op, because SoftPower
        //     already makes each band a convex combination within itself.
        if self.cfg.hull.bounds_each_level() {
            for c in 0..self.planes {
                ws.ghull.build_gaussian(planes[c], &mut ws.ws);
                for k in 1..self.sizes.len() {
                    let idx = (k - 1) * self.planes + c;
                    let g = ws.ghull.level(k);
                    let (lo, hi) = (&mut self.lo_lv[idx], &mut self.hi_lv[idx]);
                    lo.par_iter_mut()
                        .zip(hi.par_iter_mut())
                        .zip(g)
                        .for_each(|((l, h), v)| {
                            *l = l.min(*v);
                            *h = h.max(*v);
                        });
                    // The margin's scale. `beta * var` is the module's own
                    // calibrated statement of noise power at level `k` -- the
                    // identical quantity the selection gate thresholds on -- so
                    // the bound and the gate cannot disagree about what counts
                    // as noise. Reusing it rather than deriving a second
                    // estimate is deliberate: two noise models in one merge is
                    // two things to keep in step.
                    //
                    // **That is now enforced rather than merely intended.** Both
                    // sites read through `beta_for`, so a caller that supplies a
                    // measured per-frame floor moves the hull margin with the
                    // gate in the same call. Correcting one and not the other
                    // would have the hull calling a pixel noise at a scale the
                    // gate had already decided was signal -- the exact
                    // divergence this comment was written to warn about.
                    let beta = Self::beta_for(&self.gain, frame_beta, k.min(self.sizes.len() - 2));
                    let vv = ws.var.level(k);
                    let sig = &mut self.sig_lv[idx];
                    sig.par_iter_mut().zip(vv).for_each(|(s, v)| {
                        let cur = (beta * v.max(0.0)).sqrt();
                        *s = s.max(cur);
                    });
                }
            }
        }

        self.assert_pedestal_accumulators_finite();
        self.frames += 1;
    }

    /// Relative evidence at level `k`, after [`Self::accumulate_level`]: the
    /// same weight and coefficients once more, kept apart by evidence.
    fn accumulate_relative(
        &mut self,
        k: usize,
        frame_beta: Option<&[f32]>,
        ws: &mut FrameWorkspace,
    ) {
        let Some(relative) = &mut self.relative else {
            return;
        };
        if k < relative.on.finest {
            return;
        }
        let base = self.sizes.len() - 1;
        let px = self.sizes[k].pixels();
        let w = if k == base { &ws.coarse } else { &ws.weight };
        let bands: Vec<&[f32]> = ws.plane.pyramids.iter().map(|p| p.level(k)).collect();
        let own = relative_evidence::Own {
            light: ws.chain.light(k),
            variance: ws.var.level(k),
            beta: Self::beta_for(&self.gain, frame_beta, 0),
            unit_min: noise_unit_min(),
        };
        if let Some(watch) = &mut self.watch {
            let evidence = ws.chain.at(self.sizes[k]);
            watch.ruled(k, relative.on, self.cfg.gate, evidence, own, &w[..px]);
        }
        relative.add(k, ws.chain.at(self.sizes[k]), own, &w[..px], &bands);
        if k < base {
            ws.chain.step(k, &self.sizes, &mut ws.smooth_scratch);
        }
    }

    /// Decompose each colour plane and fold level `k` of it into the
    /// accumulators with the shared weight `w`.
    ///
    /// The plane pyramids are rebuilt per level, which looks wasteful and is
    /// not: `ws.plane` holds them for the whole frame and is built once, on the
    /// first level touched.
    fn accumulate_level(&mut self, k: usize, planes: &[&[f32]], cache: &mut PlaneCache, w: &[f32]) {
        cache.ensure(planes, self.site_lift);
        #[cfg(feature = "native-sensor-transfer")]
        native_sensor_transfer::coefficients(k, &cache.pyramids);
        let px = self.sizes[k].pixels();
        // Diagnostic, and deliberately before the accumulators are borrowed:
        // `self.frames` is still this frame's 0-based index here, because it is
        // incremented at the end of `add_frame`.
        if !self.dmax.is_empty() {
            let fr = self.frames as i32;
            let dm = &mut self.dmax[k][..px];
            let da = &mut self.darg[k][..px];
            let ds = &mut self.dsq[k][..px];
            dm.par_iter_mut()
                .zip(da.par_iter_mut())
                .zip(ds.par_iter_mut())
                .zip(w.par_iter())
                .for_each(|(((dm, da), ds), w)| {
                    if *w > *dm {
                        *dm = *w;
                        *da = fr;
                    }
                    *ds += f64::from(*w) * f64::from(*w);
                });
        }
        if let Some(watch) = &mut self.watch {
            watch.plain(k, &w[..px]);
        }
        let den = &mut self.den[k][..px];
        match self.cfg.select {
            SelectMode::SoftPower => {
                if self
                    .guide
                    .as_ref()
                    .is_some_and(|(g, _)| g.guides(k) && g.matched(k))
                {
                    den.par_iter_mut().zip(w).for_each(|(d, wv)| *d += wv * wv);
                } else {
                    den.par_iter_mut().zip(w).for_each(|(d, wv)| *d += wv);
                }
                let first = k * self.planes;
                self.num[first..first + self.planes]
                    .par_iter_mut()
                    .zip(self.usum[first..first + self.planes].par_iter_mut())
                    .zip(cache.pyramids.par_iter())
                    .for_each(|((num, usum), pyramid)| {
                        let lv = pyramid.level(k);
                        num[..px]
                            .par_iter_mut()
                            .zip(usum[..px].par_iter_mut())
                            .zip(w.par_iter())
                            .zip(lv.par_iter())
                            .for_each(|(((num, usum), w), lv)| {
                                *num += *w * (*lv / SOFT_NUMERATOR_SCALE);
                                *usum += *lv;
                            });
                    });
            }
            SelectMode::HardMax => {
                let best = &mut self.best[k][..px];
                let first = k * self.planes;
                self.num[first..first + self.planes]
                    .par_iter_mut()
                    .zip(self.usum[first..first + self.planes].par_iter_mut())
                    .zip(cache.pyramids.par_iter())
                    .for_each(|((num, usum), pyramid)| {
                        let lv = pyramid.level(k);
                        num[..px]
                            .par_iter_mut()
                            .zip(usum[..px].par_iter_mut())
                            .zip(best.par_iter())
                            .zip(w.par_iter())
                            .zip(lv.par_iter())
                            .for_each(|((((num, usum), best), w), lv)| {
                                if *w > *best {
                                    *num = *lv;
                                }
                                *usum += *lv;
                            });
                    });
                best.par_iter_mut().zip(w).for_each(|(b, wv)| {
                    if wv > b {
                        *b = *wv;
                    }
                });
                den.par_iter_mut()
                    .zip(w)
                    .for_each(|(d, wv)| *d = d.max(*wv));
            }
        }
        if self.cfg.fallback != Fallback::Mean {
            // Elect on GREEN alone, then take that frame's coefficient in
            // every plane. Deciding per plane would let chroma noise elect
            // itself into structure -- the same reason `den` is luma-only.
            let gp = usize::from(self.planes >= 3);
            let slots = self.cfg.fallback_slots();
            if self.cfg.fallback == Fallback::Power {
                let p = self.cfg.fallback_power;
                let wt = {
                    let gl = cache.pyramids[gp].level(k);
                    let key = &mut self.fkey[k][..px];
                    let mut wt = vec![0.0f32; px];
                    for i in 0..px {
                        let m = gl[i].abs().powf(p);
                        wt[i] = m;
                        key[i] += m;
                    }
                    wt
                };
                for c in 0..self.planes {
                    let lv = cache.pyramids[c].level(k);
                    let val = &mut self.fval[k * self.planes + c][..px];
                    for i in 0..px {
                        val[i] += wt[i] * lv[i];
                    }
                }
                return;
            }
            // Best and TopK share one sorted insert: Best is TopK with k = 1.
            // The slot is decided once, on green, then replayed into every
            // plane so all planes carry the same frame's coefficient.
            let slot = {
                let gl = cache.pyramids[gp].level(k);
                let key = &mut self.fkey[k][..px * slots];
                let mut slot = vec![u8::MAX; px];
                for i in 0..px {
                    let m = gl[i].abs();
                    let base = i * slots;
                    let mut s = slots;
                    for t in 0..slots {
                        if m > key[base + t] {
                            s = t;
                            break;
                        }
                    }
                    if s < slots {
                        for t in (s + 1..slots).rev() {
                            key[base + t] = key[base + t - 1];
                        }
                        key[base + s] = m;
                        slot[i] = s as u8;
                    }
                }
                slot
            };
            for c in 0..self.planes {
                let lv = cache.pyramids[c].level(k);
                let val = &mut self.fval[k * self.planes + c][..px * slots];
                for i in 0..px {
                    let s = slot[i] as usize;
                    if s < slots {
                        let base = i * slots;
                        for t in (s + 1..slots).rev() {
                            val[base + t] = val[base + t - 1];
                        }
                        val[base + s] = lv[i];
                    }
                }
            }
        }
    }

    /// Combine another accumulator's frames into this one.
    ///
    /// Mathematically exact for [`SelectMode::SoftPower`], because every field
    /// is a sum, but not bit-associative in floating point. Callers promising
    /// byte identity must keep chunk boundaries and absorb order canonical.
    /// For [`SelectMode::HardMax`] maxima are bit-associative except for ties,
    /// where which frame wins depends on fold order. Ties on a continuous
    /// statistic are measure-zero and only arise where both weights are exactly
    /// zero, in which case the fallback mean is used and the tie does not reach
    /// the output.
    pub fn absorb(&mut self, other: &BandMerge) {
        #[cfg(feature = "m194h-pedestal-causality")]
        m194h::absorb(self, other);
        assert!(
            !self.released && !other.released,
            "cannot absorb released totals (see `absorb_external_remainder`)"
        );
        assert_eq!(
            self.sizes, other.sizes,
            "cannot absorb a differently shaped merge"
        );
        assert_eq!(
            self.planes, other.planes,
            "cannot absorb a different plane count"
        );
        assert_eq!(
            self.site_lift, other.site_lift,
            "cannot absorb a merge with a different site lift"
        );
        assert_eq!(
            self.cfg.admission, other.cfg.admission,
            "cannot absorb a different admission mode"
        );
        assert_eq!(
            self.zmax.is_empty(),
            other.zmax.is_empty(),
            "cannot absorb a merge with a different ensemble gate"
        );
        if self.cfg.fallback != Fallback::Mean {
            assert_eq!(
                other.cfg.fallback, self.cfg.fallback,
                "cannot absorb a merge with a different fallback mode"
            );
            let slots = self.cfg.fallback_slots();
            for k in 0..self.sizes.len() {
                if self.cfg.fallback == Fallback::Power {
                    // Two plain sums. Associative and commutative with no tie
                    // to break, so grouping cannot change the result at all.
                    for (a, b) in self.fkey[k].iter_mut().zip(&other.fkey[k]) {
                        *a += b;
                    }
                    for c in 0..self.planes {
                        let i = k * self.planes + c;
                        let (dst, src) = (&mut self.fval[i], &other.fval[i]);
                        for (a, b) in dst.iter_mut().zip(src) {
                            *a += b;
                        }
                    }
                    continue;
                }
                // Merge two descending runs and keep the largest `slots`.
                // Exact: the top-k of a union is the top-k of the two top-ks.
                // Padding entries are key 0.0 AND value 0.0, and a real
                // coefficient of magnitude 0.0 also has value 0.0, so a tie
                // between padding and real content yields the same number
                // either way.
                let px = self.sizes[k].pixels();
                let mut picks = vec![0u8; px * slots];
                {
                    let (ak, bk) = (&mut self.fkey[k], &other.fkey[k]);
                    let mut tmp = [0.0f32; MAX_FALLBACK_K];
                    for j in 0..px {
                        let base = j * slots;
                        let (mut ia, mut ib) = (0usize, 0usize);
                        for t in 0..slots {
                            let take_b =
                                ia >= slots || (ib < slots && bk[base + ib] > ak[base + ia]);
                            if take_b {
                                tmp[t] = bk[base + ib];
                                picks[base + t] = 0x80 | ib as u8;
                                ib += 1;
                            } else {
                                tmp[t] = ak[base + ia];
                                picks[base + t] = ia as u8;
                                ia += 1;
                            }
                        }
                        ak[base..base + slots].copy_from_slice(&tmp[..slots]);
                    }
                }
                for c in 0..self.planes {
                    let i = k * self.planes + c;
                    let mut tmp = [0.0f32; MAX_FALLBACK_K];
                    for j in 0..px {
                        let base = j * slots;
                        for t in 0..slots {
                            let p = picks[base + t];
                            let idx = base + (p & 0x7f) as usize;
                            tmp[t] = if p & 0x80 != 0 {
                                other.fval[i][idx]
                            } else {
                                self.fval[i][idx]
                            };
                        }
                        self.fval[i][base..base + slots].copy_from_slice(&tmp[..slots]);
                    }
                }
            }
        }
        if self.cfg.hull.bounds() {
            assert_eq!(
                other.cfg.hull, self.cfg.hull,
                "cannot absorb a merge with a different hull mode"
            );
            for c in 0..self.planes {
                self.lo[c]
                    .par_iter_mut()
                    .zip(&other.lo[c])
                    .zip(self.hi[c].par_iter_mut().zip(&other.hi[c]))
                    .for_each(|((a, b), (x, y))| {
                        *a = a.min(*b);
                        *x = x.max(*y);
                    });
            }
            // The coarser-level hulls are min/max folds exactly as level 0 is,
            // so they absorb identically. Missing this is the failure mode the
            // `Hull::bounds` helper exists to prevent: a chunked render would
            // then clamp each chunk to its OWN per-level hull and produce a
            // result no serial render could, which is precisely the seam this
            // module exists to remove.
            for i in 0..self.lo_lv.len() {
                for ((a, b), (x, y)) in self.lo_lv[i]
                    .iter_mut()
                    .zip(&other.lo_lv[i])
                    .zip(self.hi_lv[i].iter_mut().zip(&other.hi_lv[i]))
                {
                    *a = a.min(*b);
                    *x = x.max(*y);
                }
                for (a, b) in self.sig_lv[i].iter_mut().zip(&other.sig_lv[i]) {
                    *a = a.max(*b);
                }
            }
        }
        match (&mut self.relative, &other.relative) {
            (Some(a), Some(b)) => a.join(b),
            (None, None) => {}
            _ => panic!("cannot absorb a merge with a different rule of evidence"),
        }
        match self.cfg.select {
            SelectMode::SoftPower => {
                // One addition per element, elements side by side.
                let add = |dst: &mut [f32], src: &[f32]| {
                    dst.par_iter_mut().zip(src).for_each(|(a, b)| *a += b);
                };
                for k in 0..self.sizes.len() {
                    add(&mut self.den[k], &other.den[k]);
                    for c in 0..self.planes {
                        let i = k * self.planes + c;
                        add(&mut self.num[i], &other.num[i]);
                        add(&mut self.usum[i], &other.usum[i]);
                    }
                }
            }
            SelectMode::HardMax => {
                for k in 0..self.sizes.len() {
                    for c in 0..self.planes {
                        let i = k * self.planes + c;
                        let (bs, os) = (&other.best[k], &other.num[i]);
                        for j in 0..self.num[i].len() {
                            if bs[j] > self.best[k][j] {
                                self.num[i][j] = os[j];
                            }
                        }
                        for (a, b) in self.usum[i].iter_mut().zip(&other.usum[i]) {
                            *a += b;
                        }
                    }
                    for (a, b) in self.best[k].iter_mut().zip(&other.best[k]) {
                        if *b > *a {
                            *a = *b;
                        }
                    }
                    for (a, b) in self.den[k].iter_mut().zip(&other.den[k]) {
                        *a = a.max(*b);
                    }
                }
            }
        }
        // Diagnostic, and it must run BEFORE `self.frames` is updated: the
        // absorbed merge numbered its frames 0-based within its own chunk, so
        // its winner labels are only meaningful once offset by the number of
        // frames already folded here. The resulting global numbering need not
        // match the order the frames were supplied in, but it is *consistent*
        // across the image, which is the only property the spatial-coherence
        // question depends on. The concentration map needs no such care: a max
        // absorbed by max and a sum by sum are both exact.
        if !self.dmax.is_empty() && !other.dmax.is_empty() {
            let base = self.frames as i32;
            for k in 0..self.sizes.len() {
                let px = self.sizes[k].pixels();
                for i in 0..px {
                    if other.dmax[k][i] > self.dmax[k][i] {
                        self.dmax[k][i] = other.dmax[k][i];
                        self.darg[k][i] = if other.darg[k][i] < 0 {
                            -1
                        } else {
                            other.darg[k][i] + base
                        };
                    }
                    self.dsq[k][i] += other.dsq[k][i];
                }
            }
            // The other merge's frames follow this one's, as `base` numbers them.
            self.dlabel.extend_from_slice(&other.dlabel);
            for (rows, theirs) in self.dztile.iter_mut().zip(&other.dztile) {
                rows.extend_from_slice(theirs);
            }
        }
        self.assert_pedestal_accumulators_finite();
        for (dst, src) in self.zmax.iter_mut().zip(&other.zmax) {
            for (a, b) in dst.iter_mut().zip(src) {
                *a = a.max(*b);
            }
        }
        for (dst, src) in self
            .zsum
            .iter_mut()
            .chain(self.lsum.iter_mut())
            .chain(self.esum.iter_mut())
            .zip(other.zsum.iter().chain(&other.lsum).chain(&other.esum))
        {
            for (a, b) in dst.iter_mut().zip(src) {
                *a += b;
            }
        }
        for (dst, src) in self.null.iter_mut().zip(&other.null) {
            dst.frames += src.frames;
            for (a, b) in dst.zmax.iter_mut().zip(&src.zmax) {
                *a = a.max(*b);
            }
            for (a, b) in dst
                .zsum
                .iter_mut()
                .chain(dst.lsum.iter_mut())
                .chain(dst.esum.iter_mut())
                .zip(src.zsum.iter().chain(&src.lsum).chain(&src.esum))
            {
                *a += b;
            }
        }
        self.frames += other.frames;
    }

    /// Fraction of coefficients, per level, where no frame cleared the noise
    /// floor and the merge therefore averaged.
    ///
    /// This is the single most informative diagnostic this merge produces. Near
    /// 1.0 at the fine levels means the gate is refusing everything and the
    /// output is a plain average — soft, but honest. Near 0.0 everywhere means
    /// the gate is not gating and this has become a naive pyramid stacker.
    pub fn averaged_fraction(&self) -> Vec<f64> {
        self.den
            .iter()
            .map(|d| d.iter().filter(|v| **v <= 0.0).count() as f64 / d.len().max(1) as f64)
            .collect()
    }

    /// Write the per-band selection weight diagnostics, if [`WEIGHT_DUMP_ENV`]
    /// asked for them.
    ///
    /// Emits, per Laplacian band `k`, at that band's own grid size:
    ///
    /// - `<prefix>-b<k>-conc.f32` — `max_i(w_i) / sum_i(w_i)`, the share of the
    ///   total weight held by the single most-favoured frame. `1.0` is
    ///   winner-take-all; `1/frames` is a plain mean. Written as `NaN` where
    ///   `sum(w) == 0`, which is the population the gate refused outright and
    ///   which averaged instead — those coefficients have no winner and must
    ///   not be counted as unanimous ones.
    /// - `<prefix>-b<k>-arg.i32` — the index of that frame, or `-1` where the
    ///   gate admitted nothing.
    /// - `<prefix>-b<k>-neff.f32` — `sum(w)^2 / sum(w^2)`, the participation
    ///   ratio: how many frames effectively contribute. `1.0` is
    ///   winner-take-all and `frames` is a plain mean. This is the form to use
    ///   when comparing runs with DIFFERENT frame counts, because `conc` has
    ///   null value `1/frames` and therefore falls with depth whatever the merge
    ///   does.
    ///
    /// - `<prefix>-b<k>-blend.f32` — the ensemble gate's blend at each
    ///   coefficient (`1` keeps the selection, `0` takes the plain mean of all
    ///   frames), on the levels the gate judges. So a winner in `arg` is the
    ///   render's winner only where the blend is high.
    /// - `<prefix>-b<k>-ztile.f32` — for `k` below [`DUMP_Z_LEVELS`], each
    ///   frame's mean band energy in its own noise units per tile, `frames`
    ///   rows of `tiles[1] x tiles[0]` (fold order; see `labels`).
    ///
    /// `dims.json` also carries `labels`: the caller's label of each folded
    /// frame in the numbering `arg` and the `ztile` rows use
    /// ([`Self::label_next_frame`]), or `null` when the caller did not label
    /// every frame.
    ///
    /// Raw little-endian arrays with a sidecar `<prefix>-dims.json`, rather than
    /// an image format, because these are measurements and any image writer
    /// would tone-map or quantise them.
    fn dump_weights(&self) {
        let Some(prefix) = weight_dump_prefix() else {
            return;
        };
        self.dump_weights_to(&prefix);
    }

    fn dump_weights_to(&self, prefix: &str) {
        if self.dmax.is_empty() {
            return;
        }
        let mut dims = String::from("{\"frames\":");
        dims.push_str(&self.frames.to_string());
        dims.push_str(",\"labels\":");
        if self.dlabel.len() == self.frames as usize {
            dims.push('[');
            dims.push_str(
                &self
                    .dlabel
                    .iter()
                    .map(|l| l.to_string())
                    .collect::<Vec<_>>()
                    .join(","),
            );
            dims.push(']');
        } else {
            dims.push_str("null");
        }
        dims.push_str(&format!(",\"tile0\":{DUMP_TILE0}"));
        dims.push_str(",\"bands\":[");
        for (k, sz) in self.sizes.iter().enumerate() {
            if k > 0 {
                dims.push(',');
            }
            let (tile, tx, ty) = dump_tile_grid(*sz, k);
            let blend = self.ensemble_blend_level(k);
            dims.push_str(&format!(
                "{{\"k\":{},\"w\":{},\"h\":{},\"exponent\":{},\"blend\":{},\"ztile\":{}}}",
                k,
                sz.width,
                sz.height,
                self.cfg.exponent_at(k, self.sizes.len() - 1),
                blend.is_some(),
                if k < self.dztile.len() {
                    format!("{{\"tile\":{tile},\"tiles\":[{tx},{ty}]}}")
                } else {
                    "null".to_string()
                }
            ));
            let write = |suffix: &str, bytes: &[u8]| {
                let path = format!("{prefix}-b{k}-{suffix}");
                std::fs::write(&path, bytes)
                    .unwrap_or_else(|e| panic!("{WEIGHT_DUMP_ENV}: cannot write {path}: {e}"));
            };
            if let Some(b) = blend {
                write(
                    "blend.f32",
                    &b.iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<u8>>(),
                );
            }
            if let Some(rows) = self.dztile.get(k) {
                write(
                    "ztile.f32",
                    &rows.iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<u8>>(),
                );
            }
            let px = sz.pixels();
            let mut conc: Vec<u8> = Vec::with_capacity(px * 4);
            let mut arg: Vec<u8> = Vec::with_capacity(px * 4);
            let mut neff: Vec<u8> = Vec::with_capacity(px * 4);
            for i in 0..px {
                let d = self.den[k][i];
                let share = if d > 0.0 {
                    self.dmax[k][i] / d
                } else {
                    f32::NAN
                };
                conc.extend_from_slice(&share.to_le_bytes());
                arg.extend_from_slice(&self.darg[k][i].to_le_bytes());
                let q = self.dsq[k][i];
                let n = if d > 0.0 && q > 0.0 {
                    (f64::from(d) * f64::from(d) / q) as f32
                } else {
                    f32::NAN
                };
                neff.extend_from_slice(&n.to_le_bytes());
            }
            write("conc.f32", &conc);
            write("arg.i32", &arg);
            write("neff.f32", &neff);
        }
        dims.push_str("]}");
        let path = format!("{prefix}-dims.json");
        std::fs::write(&path, dims.as_bytes())
            .unwrap_or_else(|e| panic!("{WEIGHT_DUMP_ENV}: cannot write {path}: {e}"));
    }

    /// Resolve the accumulators into one merged Laplacian pyramid per plane and
    /// collapse each to a level-0 image.
    ///
    /// Returns `planes` images at level-0 size, in the order they were supplied
    /// to [`add_frame`](Self::add_frame).
    pub fn finish(&self, ws: &mut Workspace) -> Vec<Vec<f32>> {
        self.finish_with_report(ws).0
    }

    /// [`finish`](Self::finish), also returning what the ensemble gate did at
    /// each level it judged (`None` when the gate is off).
    pub fn finish_with_report(
        &self,
        ws: &mut Workspace,
    ) -> (Vec<Vec<f32>>, Option<Vec<EnsembleLevel>>) {
        assert!(self.frames > 0, "cannot finish a merge with no frames");
        self.assert_pedestal_accumulators_finite();
        self.dump_weights();
        let FinishPlan {
            blends,
            report,
            inv_n,
            ..
        } = self.finish_plan();
        #[cfg(feature = "native-correction-variance")]
        let mut census = garnet_spatial_trace::start(self);
        let lift = self.site_lift != Lift::Off;
        let weighed: Vec<Option<Vec<f32>>> = (0..self.sizes.len())
            .map(|k| self.relative_level(k))
            .collect();
        let planes: Vec<Vec<f32>> = (0..self.planes)
            .map(|c| {
                let mut pyr = Pyramid::zeros(&self.sizes);
                for k in 0..self.sizes.len() {
                    let i = k * self.planes + c;
                    let den = &self.den[k];
                    let num = &self.num[i];
                    let usum = &self.usum[i];
                    let fval = match self.cfg.fallback {
                        Fallback::Mean => None,
                        _ => Some(&self.fval[i]),
                    };
                    let slots = self.cfg.fallback_slots();
                    let nk = slots.min(self.frames as usize).max(1) as f32;
                    let fkey = if self.cfg.fallback == Fallback::Power {
                        Some(&self.fkey[k])
                    } else {
                        None
                    };
                    let subgate = |j: usize| match (fval, fkey) {
                        // Power: a normalised weighted mean. A pixel where
                        // every frame read |L| == 0 has key 0; fall back to
                        // the unweighted mean there rather than divide by it.
                        (Some(v), Some(kk)) => {
                            if kk[j] > 0.0 {
                                v[j] / kk[j]
                            } else {
                                usum[j] * inv_n
                            }
                        }
                        (Some(v), None) => {
                            let base = j * slots;
                            v[base..base + slots].iter().sum::<f32>() / nk
                        }
                        _ => usum[j] * inv_n,
                    };
                    let out = pyr.level_mut(k);
                    match self.cfg.select {
                        SelectMode::SoftPower => {
                            // Each coefficient resolved on its own: in parallel.
                            let blend = blends[k].as_deref();
                            let resolve = |j: usize, num: f32, den: f32| {
                                if den > 0.0 {
                                    let sel = resolve_soft_numerator(num, den);
                                    match blend {
                                        Some(b) if b[j] < 1.0 => {
                                            let mean = usum[j] * inv_n;
                                            mean + b[j] * (sel - mean)
                                        }
                                        _ => sel,
                                    }
                                } else {
                                    subgate(j)
                                }
                            };
                            let out = out.par_iter_mut().enumerate();
                            if let Some(v) = &weighed[k] {
                                let at = |j: usize| j * (1 + self.planes);
                                out.for_each(|(j, o)| {
                                    *o = resolve(j, v[at(j) + 1 + c], v[at(j)]);
                                });
                            } else {
                                out.for_each(|(j, o)| *o = resolve(j, num[j], den[j]));
                            }
                        }
                        SelectMode::HardMax => {
                            for j in 0..out.len() {
                                out[j] = if den[j] > 0.0 { num[j] } else { subgate(j) };
                            }
                        }
                    }
                    if self.cfg.admission == AdmissionMode::FloorPedestalV1 {
                        assert!(
                            out.iter().all(|v| v.is_finite()),
                            "FloorPedestalV1: nonfinite resolved coefficient"
                        );
                    }
                    #[cfg(feature = "m194h-pedestal-causality")]
                    m194h::resolved(self, c, k, out);
                    #[cfg(feature = "native-correction-variance")]
                    garnet_spatial_trace::resolved(census.as_mut(), self, c, k, out);
                }
                let mut img = if self.cfg.hull.bounds_each_level() {
                    // Bound the partial reconstruction at every level on the way
                    // down, so an excursion born in a coarse band cannot be
                    // carried through the remaining expands and amplified. See
                    // [`Hull::PerLevel`] for why the final clamp alone is not
                    // sufficient.
                    self.collapse_bounded(&pyr, c, ws)
                } else {
                    pyr.collapse(ws)
                };
                if self.cfg.admission == AdmissionMode::FloorPedestalV1 {
                    assert!(
                        img.iter().all(|v| v.is_finite()),
                        "FloorPedestalV1: nonfinite reconstruction before hull"
                    );
                }
                // Confine the reconstruction to what the inputs support. See
                // [`Hull`]: per-band convexity does not imply reconstruction
                // convexity, so this is the only stage that can make the
                // module's stated safety property true of its output.
                //
                // Still applied under `PerLevel`: the per-level pass bounds
                // levels `1..n`, and this is level 0. Together they bound every
                // level, and running this unconditionally means `PerLevel` is a
                // strict tightening of `InputRange` rather than a replacement
                // whose weaker cases would have to be argued separately.
                #[cfg(feature = "m194h-pedestal-causality")]
                m194h::pre_hull(self, c, &img);
                #[cfg(feature = "native-correction-variance")]
                garnet_spatial_trace::pre_hull(census.as_mut(), self, c, &img);
                // A lifted merge clamps below, once its site planes exist
                // again (the research hooks around here never run lifted:
                // `config_refusal` turns the lift off when they are built).
                if self.cfg.hull.bounds() && !lift {
                    self.clamp_hull(c, &mut img);
                }
                #[cfg(feature = "m194h-pedestal-causality")]
                m194h::post_hull(c, &img);
                #[cfg(feature = "native-correction-variance")]
                garnet_spatial_trace::post_hull(census.as_mut(), self, c, &img);
                img
            })
            .collect();
        let mut planes = planes;
        if lift {
            self.site_lift_undo(&mut planes);
            // The hull is a statement about the site planes: their own
            // bounds, applied to them. Clamping the lifted planes instead
            // leaves a two-photosite staircase where the clamp is active.
            if self.cfg.hull.bounds() {
                for (c, img) in planes.iter_mut().enumerate() {
                    self.clamp_hull(c, img);
                }
            }
        }
        (planes, report)
    }

    /// Level `k`'s `den` and `num` under the rule of relative evidence, side by
    /// side for each place; `None` where the level keeps today's.
    fn relative_level(&self, k: usize) -> Option<Vec<f32>> {
        let first = k * self.planes;
        self.relative
            .as_ref()?
            .weighed(k, self.cfg.gate, self.planes, |j, term| match term {
                0 => self.den[k][j],
                _ => self.num[first + term - 1][j],
            })
    }

    /// Confine plane `c`'s reconstruction to its input range.
    fn clamp_hull(&self, c: usize, img: &mut [f32]) {
        img.par_iter_mut()
            .zip(&self.lo[c])
            .zip(&self.hi[c])
            .for_each(|((p, l), h)| *p = p.clamp(*l, *h));
    }

    /// Turn a lifted merge's collapsed planes back into site planes (the
    /// inverse of the fold's forward step; [`SITE_LIFT_SLOTS`]).
    fn site_lift_undo(&self, planes: &mut [Vec<f32>]) {
        let LevelSize {
            width: w,
            height: h,
        } = self.sizes[0];
        let predict = matches!(self.site_lift, Lift::On | Lift::Whole);
        if self.planes == GREEN_PAIR_PLANES {
            let [m, d] = planes
                .get_disjoint_mut(GREEN_PAIR_SLOTS)
                .expect("the green pair's slots are distinct");
            pair_lift_inverse_with([m, d].map(Vec::as_mut_slice), w, h, predict);
            return;
        }
        for slots in SITE_LIFT_SLOTS {
            let [a, b, c, d] = planes
                .get_disjoint_mut(slots)
                .expect("the site lift's slots are distinct");
            site_lift_inverse_with([a, b, c, d].map(Vec::as_mut_slice), w, h, predict);
        }
    }

    /// Survey 2026-12-05 E3: the median over level `k`'s coefficients that
    /// all three ensemble tests leave at their null (blend 0) of `zsum / N`,
    /// each coefficient's mean band energy across the frames in the model's
    /// noise units. 1.0 when the injected model is right; the tests that pick
    /// the coefficients are scale-free ratios, so the pick does not set the
    /// scale. Where `beta_k * v` is under [`noise_unit_min`] the unit is
    /// clamped up and the figure reads low. `None` with nothing at its null.
    /// MEASURED: on the green-and-gold scarab even band 0 is dominated by
    /// that clamp (its dark ground): scaling the model by 0.265 or by 0.5
    /// ([`band_noise_scale`]) left the figure at 0.319 both times, where an
    /// unclamped reading would have risen to about 1.0 and 0.53. So 0.265
    /// there is not "the model is four times too high".
    /// A regular subsample of at most about [`NOISE_UNIT_SAMPLES`]
    /// coefficients keeps the report's cost negligible on 60 M-pixel levels.
    fn measured_noise_unit(&self, k: usize, blend: &[f32]) -> Option<f64> {
        let n = self.frames as f32;
        let stride = blend.len().div_ceil(NOISE_UNIT_SAMPLES).max(1);
        let mut z: Vec<f32> = self.zsum[k][..blend.len()]
            .iter()
            .zip(blend)
            .step_by(stride)
            .filter(|(_, b)| **b <= 0.0)
            .map(|(s, _)| s / n)
            .collect();
        if z.is_empty() {
            return None;
        }
        let mid = z.len() / 2;
        let (_, m, _) = z.select_nth_unstable_by(mid, f32::total_cmp);
        Some(f64::from(*m))
    }

    /// What [`Self::finish_with_report`] computes before it resolves any
    /// coefficient: the per-level ensemble blend maps (the base's reduced from
    /// the coarsest band's when the base is weighted), the gate's report, and
    /// `1 / frames`. They read only the ensemble sums, the null windows and
    /// the frame count, so a merge whose other totals an external executor
    /// holds ([`Self::new_device_finish`]) has them on the host, and the
    /// executor resolves, collapses and clamps with them (round-3 plan R2).
    pub fn finish_plan(&self) -> FinishPlan {
        assert!(self.frames > 0, "cannot finish a merge with no frames");
        // Per level, how far each coefficient may select (1) versus fall back to
        // the plain mean of every frame (0). Computed once, shared by planes.
        let mut blends: Vec<Option<Vec<f32>>> = (0..self.sizes.len())
            .map(|k| self.ensemble_blend_level(k))
            .collect();
        // A weighted base band takes its weights from the coarsest band's
        // selection, so it must also take that band's ensemble judgement:
        // where the coarsest band is noise, the base is the plain mean too.
        let nb = self.sizes.len() - 1;
        if self.cfg.base == BaseBand::WeightedFromCoarsest
            && nb >= 1
            && let Some(coarsest) = blends[nb - 1].clone()
        {
            let from = self.sizes[nb - 1];
            let mut base = vec![0.0f32; self.sizes[nb].pixels()];
            let mut scratch = vec![0.0f32; from.pixels() + from.width];
            reduce(&coarsest, from, &mut base, &mut scratch);
            blends[nb] = Some(base);
        }
        let report = (!self.zmax.is_empty()).then(|| {
            blends
                .iter()
                .enumerate()
                .take(nb)
                .filter_map(|(k, b)| {
                    b.as_ref().map(|b| EnsembleLevel {
                        level: k,
                        thresholds: self.ensemble_thresholds(k),
                        averaged: b.iter().filter(|v| **v <= 0.0).count() as f64 / b.len() as f64,
                        mean_blend: b.iter().map(|v| f64::from(*v)).sum::<f64>() / b.len() as f64,
                        noise_unit: self.measured_noise_unit(k, b),
                    })
                })
                .collect()
        });
        FinishPlan {
            blends,
            report,
            inv_n: 1.0 / self.frames as f32,
            clamp: self.cfg.hull.bounds(),
            site_lift: self.site_lift(),
        }
    }

    /// [`Pyramid::collapse`], with the partial reconstruction clamped to the
    /// frames' Gaussian hull at each level before it is expanded again.
    ///
    /// Mirrors `collapse` exactly apart from the clamp, deliberately: any
    /// divergence in the reconstruction arithmetic itself would show up as a
    /// difference between hull modes and be misread as an effect of the bound.
    fn collapse_bounded(&self, pyr: &Pyramid, c: usize, ws: &mut Workspace) -> Vec<f32> {
        pyr.collapse_with(ws, |acc, k| {
            // Include the base residual: a nearly inactive bound is not an
            // inactive bound. Level 0 retains its separate final hull clamp.
            if k > 0 {
                self.clamp_level(acc, k, c);
            }
        })
    }

    /// Apply the per-level hull bound to a partial reconstruction at level `k`.
    ///
    /// Factored out of `collapse_bounded` because that function applied the
    /// same clamp at two sites -- the base residual and each expand -- and a
    /// bound that is narrowed at one site and not the other is silent: the
    /// output changes, no test fails, and the measured effect is attributed to
    /// whichever knob was nominally turned.
    ///
    /// Honours `hull_from_level` and `hull_low_only`; see both for why.
    fn clamp_level(&self, acc: &mut [f32], k: usize, c: usize) {
        debug_assert!(k >= 1, "level 0 is bounded by the final clamp, not here");
        if k < self.cfg.hull_from_level.max(1) {
            return;
        }
        let idx = (k - 1) * self.planes + c;
        let lam = self.cfg.hull_lambda;
        let low_only = self.cfg.hull_low_only;
        for (((p, l), h), s) in acc
            .iter_mut()
            .zip(&self.lo_lv[idx])
            .zip(&self.hi_lv[idx])
            .zip(&self.sig_lv[idx])
        {
            let lo = l - lam * s;
            if *p < lo {
                *p = lo;
            } else if !low_only {
                let hi = h + lam * s;
                if *p > hi {
                    *p = hi;
                }
            }
        }
    }

    /// Fraction of output pixels, per plane, where the hull clamp moved the
    /// value by more than `tol`.
    ///
    /// `tol` is explicit and not defaulted because the answer at `tol = 0` is
    /// not the one anybody wants: a stack of identical frames has a *point*
    /// hull, so every float error in the collapse is formally outside it and
    /// the honest reading of "0 excursions" would be drowned in dust. In DN, a
    /// fraction of a DN is the right order.
    ///
    /// Reported rather than inferred. Near zero means the reconstruction was
    /// already inside the range its inputs support and the clamp is inert;
    /// large means the merge is routinely emitting values no frame observed,
    /// which is a statement about the selection exponent and not about the
    /// clamp. Empty under [`Hull::Unclamped`].
    pub fn clamped_fraction(&self, ws: &mut Workspace, tol: f32) -> Vec<f64> {
        if !self.cfg.hull.bounds() {
            return Vec::new();
        }
        let unclamped = BandMerge {
            cfg: MergeConfig {
                hull: Hull::Unclamped,
                ..self.cfg
            },
            lo: Vec::new(),
            hi: Vec::new(),
            lo_lv: Vec::new(),
            hi_lv: Vec::new(),
            ..self.clone()
        };
        unclamped
            .finish(ws)
            .iter()
            .enumerate()
            .map(|(c, img)| {
                let n = img.len().max(1) as f64;
                img.iter()
                    .zip(&self.lo[c])
                    .zip(&self.hi[c])
                    .filter(|((p, l), h)| **p < **l - tol || **p > **h + tol)
                    .count() as f64
                    / n
            })
            .collect()
    }
}

/// Per-frame reusable buffers. One of these per worker, not per frame.
#[derive(Debug, Clone)]
pub struct FrameWorkspace {
    ws: Workspace,
    /// The variance pyramid's own workspace, so it builds beside the luma's.
    ws_var: Workspace,
    luma: Pyramid,
    var: Pyramid,
    /// Gaussian pyramid of one plane, reused plane-by-plane to fold the
    /// per-level hulls under [`Hull::PerLevel`]. Allocated always (it is one
    /// pyramid per worker, not per frame) but only written in that mode.
    ghull: Pyramid,
    plane: PlaneCache,
    sq: Vec<f32>,
    weight: Vec<f32>,
    coarse: Vec<f32>,
    smooth_scratch: Vec<f32>,
    /// Pooled-evidence selection (see [`pooled_evidence_default`]): the running pooled
    /// evidence at the previous level, a reduce target, and the effective
    /// energy the weight is computed from. Empty when the mode is off.
    ev: Vec<f32>,
    ev_next: Vec<f32>,
    eff: Vec<f32>,
    /// Relative evidence only: the finest level's evidence, brought down. Empty
    /// until a merge folds with the rule; not in [`Self::floats`], as its
    /// merge's own sums are not in the merge's.
    chain: relative_evidence::Chain,
    /// The noise of one exposure only: a frame's noise in two parts.
    parts: one_exposure::Parts,
    /// Diagnostic storage is empty when disabled. Excluded from the legacy
    /// planning formula so the experiment cannot change arithmetic chunks.
    #[cfg(feature = "native-correction-variance")]
    fine_support: fine_support_candidate::Scratch,
    #[cfg(feature = "spatial-noise-floor")]
    spatial_noise_floor: crate::spatial_noise_floor::Scratch,
}

impl FrameWorkspace {
    /// Explicit experiment mode for deterministic controls without changing
    /// process environment. Available only in the experimental feature build.
    #[cfg(feature = "spatial-noise-floor")]
    pub fn set_spatial_noise_floor_mode(&mut self, mode: crate::spatial_noise_floor::Mode) {
        self.spatial_noise_floor.set_mode(mode);
    }

    pub fn new(sizes: &[LevelSize], planes: usize) -> Self {
        let n0 = sizes[0].pixels();
        Self {
            ws: Workspace::new(sizes),
            ws_var: Workspace::new(sizes),
            luma: Pyramid::zeros(sizes),
            var: Pyramid::zeros(sizes),
            ghull: Pyramid::zeros(sizes),
            plane: PlaneCache::new(sizes, planes),
            sq: vec![0.0; n0],
            weight: vec![0.0; n0],
            coarse: vec![0.0; n0],
            smooth_scratch: vec![0.0; n0 + sizes[0].width],
            ev: vec![0.0; n0],
            ev_next: vec![0.0; n0],
            eff: vec![0.0; n0],
            chain: relative_evidence::Chain::default(),
            parts: one_exposure::Parts::default(),
            #[cfg(feature = "native-correction-variance")]
            fine_support: fine_support_candidate::Scratch::default(),
            #[cfg(feature = "spatial-noise-floor")]
            spatial_noise_floor: crate::spatial_noise_floor::Scratch::default(),
        }
    }

    /// Legacy workspace estimate retained for canonical chunk planning.
    ///
    /// This excludes `ghull` and the plane cache's workspace, so it is not a
    /// process-peak measurement.
    pub fn floats(&self) -> usize {
        self.ws.scratch.len()
            + self.ws.expanded.len()
            + self.luma.floats()
            + self.var.floats()
            + self
                .plane
                .pyramids
                .iter()
                .map(Pyramid::floats)
                .sum::<usize>()
            + self.sq.len()
            + self.weight.len()
            + self.coarse.len()
            + self.smooth_scratch.len()
    }

    /// The legacy workspace estimate used to choose canonical reduction
    /// chunks, computed without allocating the workspace.
    ///
    /// Keep this paired with [`Self::floats`]. The estimate predates the
    /// reusable bounded fold and now defines arithmetic grouping rather than a
    /// claim about the process peak.
    pub fn planning_floats(sizes: &[LevelSize], planes: usize) -> usize {
        let n0 = sizes[0].pixels();
        let pyramid = sizes.iter().map(LevelSize::pixels).sum::<usize>();
        6 * n0 + 2 * sizes[0].width + (planes + 2) * pyramid
    }

    /// Drop the memoised plane pyramids, so the next frame rebuilds them.
    pub fn next_frame(&mut self) {
        self.plane.valid = false;
    }
}

#[derive(Debug, Clone)]
struct PlaneCache {
    pyramids: Vec<Pyramid>,
    /// One workspace per plane, so the planes' pyramids build concurrently.
    /// Each build is the same deterministic operator sequence whichever thread
    /// runs it; building them one after another through a single workspace
    /// left most of the machine idle between the short parallel passes.
    ws: Vec<Workspace>,
    valid: bool,
}

impl PlaneCache {
    fn new(sizes: &[LevelSize], planes: usize) -> Self {
        Self {
            pyramids: (0..planes).map(|_| Pyramid::zeros(sizes)).collect(),
            ws: (0..planes).map(|_| Workspace::new(sizes)).collect(),
            valid: false,
        }
    }

    fn ensure(&mut self, planes: &[&[f32]], lift: Lift) {
        if self.valid {
            return;
        }
        if lift == Lift::Off {
            self.pyramids
                .par_iter_mut()
                .zip(self.ws.par_iter_mut())
                .zip(planes.par_iter())
                .for_each(|((p, ws), src)| p.build(src, ws));
        } else {
            // Each colour's lifted planes straight into level 0 of its
            // slots' pyramids, then those decomposed where they sit: no
            // per-frame allocation and no copy of the caller's planes, which
            // the hull still reads as supplied.
            let LevelSize {
                width: w,
                height: h,
            } = self.pyramids[0].sizes()[0];
            let predict = matches!(lift, Lift::On | Lift::Whole);
            if planes.len() == GREEN_PAIR_PLANES {
                // The green pair lifted into its slots' level 0; red and
                // blue built from the planes as supplied.
                let [m, d] = self
                    .pyramids
                    .get_disjoint_mut(GREEN_PAIR_SLOTS)
                    .expect("the green pair's slots are distinct");
                pair_lift_forward_with(
                    GREEN_PAIR_SLOTS.map(|s| planes[s]),
                    [m.level_mut(0), d.level_mut(0)],
                    w,
                    h,
                    predict,
                );
                self.pyramids
                    .par_iter_mut()
                    .zip(self.ws.par_iter_mut())
                    .zip(planes.par_iter())
                    .enumerate()
                    .for_each(|(c, ((p, ws), src))| {
                        if GREEN_PAIR_SLOTS.contains(&c) {
                            p.build_in_place(ws);
                        } else {
                            p.build(src, ws);
                        }
                    });
                self.valid = true;
                return;
            }
            for slots in SITE_LIFT_SLOTS {
                let [p0, p1, p2, p3] = self
                    .pyramids
                    .get_disjoint_mut(slots)
                    .expect("the site lift's slots are distinct");
                site_lift_forward_with(
                    slots.map(|s| planes[s]),
                    [
                        p0.level_mut(0),
                        p1.level_mut(0),
                        p2.level_mut(0),
                        p3.level_mut(0),
                    ],
                    w,
                    h,
                    predict,
                );
            }
            self.pyramids
                .par_iter_mut()
                .zip(self.ws.par_iter_mut())
                .enumerate()
                .for_each(|(c, (p, ws))| {
                    if lift == Lift::Whole && is_site_detail(c) {
                        p.keep_whole();
                    } else {
                        p.build_in_place(ws);
                    }
                });
        }
        self.valid = true;
    }
}

// These are the actual ordinary guide producers, also used by the isolated
// temporal-energy measurement API. Operation order stays identical.
/// Environment override for pooled-evidence selection (`0`/`off` disables).
pub const POOLED_EVIDENCE_ENV: &str = "STREHL_PYRAMID_POOLED_EVIDENCE";

/// Environment override for [`pooled_evidence_ratio_default`].
pub const POOLED_EVIDENCE_RATIO_ENV: &str = "STREHL_PYRAMID_POOLED_RATIO";

/// Default [`MergeConfig::pooled_evidence_ratio`]: `2.0`, honouring
/// [`POOLED_EVIDENCE_RATIO_ENV`] (a finite value of at least 1).
#[must_use]
pub fn pooled_evidence_ratio_default() -> f32 {
    static CACHED: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        pooled_evidence_ratio_from(std::env::var(POOLED_EVIDENCE_RATIO_ENV))
            .unwrap_or_else(|e| panic!("{e}"))
    })
}

fn pooled_evidence_ratio_from(var: Result<String, std::env::VarError>) -> Result<f32, String> {
    match var {
        Err(_) => Ok(2.0),
        Ok(raw) => match raw.trim().parse::<f32>() {
            Ok(v) if v.is_finite() && v >= 1.0 => Ok(v),
            _ => Err(format!(
                "{POOLED_EVIDENCE_RATIO_ENV}={raw:?} is not a finite number >= 1"
            )),
        },
    }
}

/// The total weight of pooled levels `0..=k` when each finer level counts
/// `ratio` times its next coarser one: `sum_{j<=k} ratio^(k-j)`.
pub(crate) fn pooled_levels(ratio: f32, k: usize) -> f32 {
    if ratio == 1.0 {
        (k + 1) as f32
    } else {
        (ratio.powi(k as i32 + 1) - 1.0) / (ratio - 1.0)
    }
}

/// Whether bands select on pooled focus evidence. ON unless
/// [`POOLED_EVIDENCE_ENV`] says otherwise.
///
/// A coarse band's own energy barely depends on focus: a defocused frame's
/// blur spreads light, which keeps or even raises coarse-band energy beside a
/// bright or dark feature. Selecting coarse bands on it blends in defocused
/// frames and draws a glow (halo) around edges and fine structure, and lifts
/// dark ground near bright detail. The finer bands at the same place do tell
/// focus apart, so each band selects on the mean of its own and every finer
/// band's energy in noise units, the finer ones reduced onto its grid. The
/// shipping floor, gate and exponent ladder are unchanged.
pub fn pooled_evidence_default() -> bool {
    static CACHED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        pooled_evidence_from(std::env::var(POOLED_EVIDENCE_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn pooled_evidence_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    on_off_from(POOLED_EVIDENCE_ENV, var)
}

/// A default-on `0/1/off/on/false/true` research switch (empty is on).
fn on_off_from(name: &str, var: Result<String, std::env::VarError>) -> Result<bool, String> {
    match var {
        Err(_) => Ok(true),
        Ok(raw) => match raw.trim() {
            "" | "1" | "on" | "true" => Ok(true),
            "0" | "off" | "false" => Ok(false),
            other => Err(format!("{name}={other:?} is not 0/1/off/on/false/true")),
        },
    }
}

/// Environment override for the ensemble gate's default (`0`/`off` disables).
pub const ENSEMBLE_ENV: &str = "STREHL_PYRAMID_ENSEMBLE";

/// What [`BandMerge::finish_with_report`] computes on the host before it
/// resolves any coefficient ([`BandMerge::finish_plan`]).
#[derive(Debug, Clone)]
pub struct FinishPlan {
    /// Per level, the ensemble blend map (`None`: select everywhere).
    pub blends: Vec<Option<Vec<f32>>>,
    pub report: Option<Vec<EnsembleLevel>>,
    /// `1.0 / frames as f32`, the mean's factor.
    pub inv_n: f32,
    /// Whether the reconstruction is clamped to the input-range hull.
    pub clamp: bool,
    /// Whether the planes were folded lifted ([`BandMerge::site_lift`]): the
    /// collapsed planes are then `LL, LH, HL, HH` per colour until the
    /// finish undoes the lift, before the clamp.
    pub site_lift: bool,
}

/// Coefficients [`BandMerge::finish_plan`] samples per level for the
/// measured noise unit (survey 2026-12-05 E3).
const NOISE_UNIT_SAMPLES: usize = 1 << 20;

/// What the ensemble gate did at one level, for the run log.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct EnsembleLevel {
    pub level: usize,
    pub thresholds: EnsembleThresholds,
    /// Fraction of coefficients sent entirely to the plain mean.
    pub averaged: f64,
    /// Mean selection blend (1 = ordinary selection everywhere).
    pub mean_blend: f64,
    /// The band's measured noise in the model's units, over the coefficients
    /// sent entirely to the mean (survey 2026-12-05 E3; 1.0 when the model
    /// is right).
    pub noise_unit: Option<f64>,
}

/// Whether the merge judges each coefficient's frames as an ensemble before
/// letting any one of them select it. ON unless [`ENSEMBLE_ENV`] says
/// otherwise.
///
/// The per-frame gate asks "is this frame above its own noise floor?". Across
/// `N` frames of pure noise some frame answers yes almost everywhere (a gate at
/// 2x expected power is exceeded with probability ~1.5% per frame, so ~99% of
/// coefficients at N = 299), and that frame is then selected: the merge keeps
/// single-frame noise, amplified by the selection, exactly where averaging
/// should have removed it. The ensemble gate asks the family-wise question
/// instead and averages where the stack as a whole shows no signal. See
/// [`BandMerge::ensemble_blend_level`] for the tests and
/// `experiments/image-quality-2026-11-02/results.md` for the measurements.
pub fn ensemble_gate_default() -> bool {
    static CACHED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        ensemble_gate_from(std::env::var(ENSEMBLE_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn ensemble_gate_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    on_off_from(ENSEMBLE_ENV, var)
}

/// The ramp ends (null `NULL_Q_LO` and `NULL_Q_HI` percentiles) of one level's statistics.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct EnsembleThresholds {
    /// Measured from this stack's probe frames, rather than parametric.
    pub measured: bool,
    pub dominance: (f32, f32),
    pub coherence: (f32, f32),
    pub wide: (f32, f32),
}

/// The ramp ends of a measured null, kept increasing.
///
/// Each end is read directly where the null has enough samples above it
/// (`NULL_ABOVE_LO` / `NULL_ABOVE_HI`). Where it does not, the highest
/// percentile on [`NULL_LADDER`] that it can support is read instead and
/// carried up by the parametric model's ratio between the two percentiles, so
/// the measured scale is always used and only the far tail's shape is modelled.
/// `None` when not even the lowest rung is supported.
fn quantile_pair(mut values: Vec<f32>, parametric: &Parametric) -> Option<(f32, f32)> {
    values.retain(|v| v.is_finite());
    let n = values.len();
    let (qlo, qhi) = null_quantiles();
    let mut read = |q: f64| {
        let i = ((n as f64 * q) as usize).min(n.saturating_sub(1));
        *values.select_nth_unstable_by(i, |a, b| a.total_cmp(b)).1
    };
    let supported = |q: f64, above: f64| (n as f64) * (1.0 - q) >= above;
    let mut end = |q: f64, above: f64| -> Option<f32> {
        if supported(q, above) {
            return Some(read(q));
        }
        let rung = NULL_LADDER
            .iter()
            .copied()
            .find(|r| *r < q && supported(*r, NULL_ABOVE_LO))?;
        Some(read(rung) * parametric.quantile(q) / parametric.quantile(rung))
    };
    let lo = end(qlo, NULL_ABOVE_LO)?;
    let hi = end(qhi, NULL_ABOVE_HI)?;
    Some((lo, hi.max(lo * 1.0001)))
}

/// Percentiles a sparse null may be read at before extrapolation, highest first.
const NULL_LADDER: [f64; 4] = [0.999, 0.99, 0.95, 0.90];

/// Sorted Monte Carlo samples of a parametric null, cached by its parameters:
/// one cell per key, so a caller arriving while another computes it waits for
/// that result instead of computing it again.
type NullCell = std::sync::Arc<std::sync::OnceLock<std::sync::Arc<Vec<f32>>>>;
type NullCache<K> = std::sync::OnceLock<std::sync::Mutex<std::collections::HashMap<K, NullCell>>>;

/// The cached null for `key`, computed by `make` once per process.
fn cached_null<K: std::hash::Hash + Eq>(
    cache: &'static NullCache<K>,
    key: K,
    make: impl FnOnce() -> Vec<f32>,
) -> Parametric {
    let cell = cache
        .get_or_init(Default::default)
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .entry(key)
        .or_default()
        .clone();
    Parametric(cell.get_or_init(|| std::sync::Arc::new(make())).clone())
}

/// Compute the ensemble gate's parametric dominance null for a merge with
/// `cfg` that will hold `frames` frames, so finishing it finds the null ready.
/// It costs about 100,000 x `frames` gamma draws on one thread (~2.7 s at
/// 1,444 frames) and depends on nothing but the frame count, so a caller can
/// run this on a spare thread while the frames are folded. The cached value is
/// exactly the one [`BandMerge::finish`] would compute; a wrong count only
/// wastes the work.
pub fn prepare_ensemble_null(cfg: &MergeConfig, frames: usize) {
    if cfg.ensemble && frames > 1 {
        let _ = dominance_null(frames, NU_SMOOTH);
    }
}

/// A parametric null as sorted Monte Carlo samples, queried at any percentile.
struct Parametric(std::sync::Arc<Vec<f32>>);

impl Parametric {
    fn quantile(&self, q: f64) -> f32 {
        let n = self.0.len();
        self.0[((n as f64 * q) as usize).min(n - 1)]
    }

    fn ramp(&self) -> (f32, f32) {
        let (lo, hi) = null_quantiles();
        (self.quantile(lo), self.quantile(hi))
    }
}

/// `STREHL_NOISE_UNIT_MIN` (survey 2026-12-05 E1, an option): the smallest
/// noise unit, in the level's DN^2, a band's energy is measured in for the
/// evidence pool and the ensemble gate's `z`, on the CPU fold, the device's
/// (`fold.wgsl` reads it as `g.y`) and session fusion alike. Default 1.0;
/// `on` gives [`NOISE_UNIT_MIN_E1`], a guard against a zero variance only.
/// The floor the evidence is compared with is never clamped, so where
/// `beta_k * v` falls below 1 (the coarse bands of dark tone) the clamp
/// weights the finer bands' focus evidence above a band's own energy.
/// MEASURED both ways (experiments/opportunities-impl-2026-12-05): `on`
/// lowers ground noise power to 0.51-0.87 of before in the four coarse
/// rings of the green-and-gold scarab's half-stacks, but narrow bright
/// detail loses level: the glow test's bars err 16.3 DN of 1000 against 8.6
/// (glow 0.52 against 0.94), and the scarab's subject cross power in the
/// lowest ring reads 0.993. Not the default for that.
pub fn noise_unit_min() -> f32 {
    static MIN: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    *MIN.get_or_init(|| noise_unit_min_from(std::env::var("STREHL_NOISE_UNIT_MIN").ok()))
}

/// `STREHL_ENERGY_LOO` (survey 2026-12-05 E5, default off): elect a
/// coefficient's weight on its neighbours' energy only. The 5 x 5 energy has
/// a 14 % centre tap, so a frame's own noise at a coefficient raises the
/// weight that coefficient is then multiplied by. `on` removes the centre
/// tap and rescales by `1 / (1 - c)` so white noise keeps its expectation
/// (and the floor its meaning); the energy's degrees of freedom move from
/// 13.37 to 13.43. CPU fold only. MEASURED on the green-and-gold scarab's
/// half-stacks (experiments/opportunities-impl-2026-12-05): noise power
/// falls (subject 0.57-0.90 of before by ring) but the subject's cross power
/// falls with it, to 0.95 in the coarsest ring and 0.67 in the finest, and
/// the finest ground noise rises 1.44x: the centre tap carries the
/// election's localisation, not only its own noise. Not the default.
pub fn energy_leave_one_out() -> bool {
    static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *ON.get_or_init(|| {
        match std::env::var("STREHL_ENERGY_LOO")
            .ok()
            .as_deref()
            .map(str::trim)
        {
            None | Some("" | "off" | "0") => false,
            Some("on" | "1") => true,
            Some(v) => panic!("STREHL_ENERGY_LOO={v:?}: give on or off"),
        }
    })
}

/// The 5 x 5 binomial's centre tap, `(6/16)^2`.
const ENERGY_CENTRE_TAP: f32 = (6.0 / 16.0) * (6.0 / 16.0);

/// Remove each coefficient's own square from its smoothed energy
/// ([`energy_leave_one_out`]). At the border the replicated taps stay in.
fn leave_own_tap_out(lv: &[f32], energy: &mut [f32]) {
    let scale = 1.0 / (1.0 - ENERGY_CENTRE_TAP);
    energy.par_iter_mut().zip(lv).for_each(|(e, l)| {
        *e = ((*e - ENERGY_CENTRE_TAP * l * l) * scale).max(0.0);
    });
}

/// `STREHL_BAND_NOISE_SCALE` (survey 2026-12-05 E3, the apply half; an
/// experiment, default off): multiply band `k`'s noise model by the `k`-th
/// of a comma-separated list (bands past its end keep the model). E3's
/// report reads the stack's measured unit per band; this is the arm that
/// asks whether believing it helps. CPU fold only. MEASURED on the
/// green-and-gold scarab's half-stacks (experiments/opportunities-impl-
/// 2026-12-05): band 0 at 0.265 raises the ground's noise power 1.37-2.46x
/// by ring for subject cross power +0.3 to +2.9 %; at 0.5, 1.29-2.17x for
/// +0.1 to +1.3 %. Refused: the ground must stay black.
pub fn band_noise_scale() -> &'static [f32] {
    static SCALE: std::sync::OnceLock<Vec<f32>> = std::sync::OnceLock::new();
    SCALE.get_or_init(|| band_noise_scale_from(std::env::var("STREHL_BAND_NOISE_SCALE").ok()))
}

fn band_noise_scale_from(v: Option<String>) -> Vec<f32> {
    match v.as_deref().map(str::trim) {
        None | Some("" | "off") => Vec::new(),
        Some(list) => list
            .split(',')
            .map(|n| match n.trim().parse::<f32>() {
                Ok(n) if n.is_finite() && n > 0.0 => n,
                _ => panic!("STREHL_BAND_NOISE_SCALE={list:?}: give positive factors"),
            })
            .collect(),
    }
}

/// The noise unit's floor by default (every render before E1).
pub const NOISE_UNIT_MIN_DEFAULT: f32 = 1.0;
/// The floor `STREHL_NOISE_UNIT_MIN=on` gives: a guard against a zero
/// variance only.
pub const NOISE_UNIT_MIN_E1: f32 = 1e-6;

fn noise_unit_min_from(v: Option<String>) -> f32 {
    match v.as_deref().map(str::trim) {
        None | Some("" | "off") => NOISE_UNIT_MIN_DEFAULT,
        Some("on") => NOISE_UNIT_MIN_E1,
        Some(n) => match n.parse::<f32>() {
            Ok(n) if n.is_finite() && n > 0.0 => n,
            _ => panic!("STREHL_NOISE_UNIT_MIN={n:?}: give a positive DN^2, on or off"),
        },
    }
}

/// `STREHL_ENSEMBLE_N_REF` (survey 2026-12-05 E2; on by default since
/// 2026-12-05): the stack depth at which the coherence tests keep their
/// measured thresholds. A component common to all `N` frames reads about
/// `1 + N s^2 / sigma^2` in either test, so at fixed thresholds a deep stack
/// kept selecting on structure far weaker than its noise: the green-and-gold
/// scarab's 135-frame pass averaged 20 %, 0 %, 0 % of bands 0 to 2 where its
/// 17-frame preview averaged 69 %, 59 %, 29 %. Each coherence threshold `t`
/// becomes `1 + (t - 1) * max(1, N / N_ref)`: the same per-frame
/// signal-to-noise as at `N_ref` frames. Default 17 (the preview's depth, at
/// which the thresholds were commissioned); `off` restores fixed thresholds.
/// MEASURED on two scarabs' half-stacks: ground noise power 35 to 65 % lower
/// in the coarse bands, subject and dim-edge tiles unchanged in noise and
/// cross power (experiments/opportunities-impl-2026-12-05).
pub fn ensemble_n_ref() -> Option<f32> {
    static REF: std::sync::OnceLock<Option<f32>> = std::sync::OnceLock::new();
    *REF.get_or_init(|| ensemble_n_ref_from(std::env::var("STREHL_ENSEMBLE_N_REF").ok()))
}

fn ensemble_n_ref_from(v: Option<String>) -> Option<f32> {
    match v.as_deref().map(str::trim) {
        None | Some("" | "on") => Some(ENSEMBLE_N_REF_DEFAULT),
        Some("off" | "0") => None,
        Some(n) => match n.parse::<f32>() {
            Ok(n) if n.is_finite() && n >= 2.0 => Some(n),
            _ => panic!("STREHL_ENSEMBLE_N_REF={n:?}: give a stack depth of 2 or more, or off"),
        },
    }
}

/// The depth the ensemble gate's coherence thresholds were commissioned at.
pub const ENSEMBLE_N_REF_DEFAULT: f32 = 17.0;

fn depth_scaled(t: (f32, f32), frames: u32, n_ref: Option<f32>) -> (f32, f32) {
    match n_ref {
        Some(n_ref) => {
            let k = (frames as f32 / n_ref).max(1.0);
            (1.0 + (t.0 - 1.0) * k, 1.0 + (t.1 - 1.0) * k)
        }
        None => t,
    }
}

/// `(ln x - ln lo) / (ln hi - ln lo)`, clamped to `[0, 1]`; 0 for `x <= lo`.
#[inline]
fn log_ramp(x: f32, lo: f32, hi: f32) -> f32 {
    if x.is_nan() || x <= lo {
        0.0
    } else {
        ((x.ln() - lo.ln()) / (hi.ln() - lo.ln())).clamp(0.0, 1.0)
    }
}

/// Leave-one-out dominance `zmax / mean(others)` and its blend into selection./// Leave-one-out dominance `zmax / mean(others)` and its blend into selection.
#[inline]
fn dominance_blend(zmax: f32, zsum: f32, frames: u32, lo: f32, hi: f32) -> f32 {
    let rest = (zsum - zmax).max(0.0) / (frames - 1) as f32;
    if rest.is_nan() || rest <= 0.0 {
        return 1.0;
    }
    // Only coefficients whose typical frame is itself at noise level are
    // candidates for averaging: where the other frames carry real structure
    // (coarse bands, or detail sharp in many frames) the existing selection
    // stands. Ramp from 2x to 4x the modelled noise energy.
    let typical = ((rest / 2.0).ln() / std::f32::consts::LN_2).clamp(0.0, 1.0);
    log_ramp(zmax / rest, lo, hi).max(typical)
}

/// The leave-one-out dominance statistic for `n` frames of pure noise whose
/// smoothed band energies are independent `chi^2_nu / nu`: deterministic Monte
/// Carlo (fixed seed), cached per `(n, nu)`.
fn dominance_null(n: usize, nu: f32) -> Parametric {
    static CACHE: NullCache<(usize, u32)> = std::sync::OnceLock::new();
    cached_null(&CACHE, (n, nu.to_bits()), || {
        let mut gamma = gamma_sampler(nu, 0x9E37_79B9_7F4A_7C15 ^ n as u64);
        let trials = 100_000usize;
        let mut stats: Vec<f32> = (0..trials)
            .map(|_| {
                let (mut mx, mut sum) = (0.0f64, 0.0f64);
                for _ in 0..n {
                    let z = gamma();
                    mx = mx.max(z);
                    sum += z;
                }
                (mx / ((sum - mx) / (n - 1) as f64)) as f32
            })
            .collect();
        stats.sort_by(|a, b| a.total_cmp(b));
        stats
    })
}

/// `chi^2_nu / nu`: deterministic Monte Carlo (fixed seed), cached per `nu`.
fn chi2_null(nu: f32) -> Parametric {
    static CACHE: NullCache<u32> = std::sync::OnceLock::new();
    cached_null(&CACHE, nu.to_bits(), || {
        let mut gamma = gamma_sampler(nu, 0xD1B5_4A32_D192_ED03);
        let mut v: Vec<f32> = (0..400_000).map(|_| gamma() as f32).collect();
        v.sort_by(|a, b| a.total_cmp(b));
        v
    })
}

/// Deterministic `chi^2_nu / nu` deviates: xorshift uniforms, Box-Muller
/// normals and Marsaglia-Tsang gamma (shape `nu / 2 >= 1`).
fn gamma_sampler(nu: f32, seed: u64) -> impl FnMut() -> f64 {
    let mut state = seed | 1;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        ((state >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    };
    let shape = f64::from(nu.max(2.0)) / 2.0;
    let d = shape - 1.0 / 3.0;
    let c = 1.0 / (9.0 * d).sqrt();
    move || loop {
        let (u1, u2) = (uniform(), uniform());
        let x = (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos();
        let v = (1.0 + c * x).powi(3);
        if v <= 0.0 {
            continue;
        }
        if uniform().ln() < 0.5 * x * x + d - d * v + d * v.ln() {
            return d * v / shape;
        }
    }
}

/// Half-width of the wide coherence window, in samples of the level.
const COHERENCE_WIDE_RADIUS: usize = 7;

#[cfg(test)]
thread_local! {
    /// Test-only: send the default configuration through the general
    /// per-level route, so the fused sweep can be compared against it.
    static FORCE_GENERAL_ROUTE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// One Laplacian level's fold scalars for one frame; see
/// [`BandMerge::level_scalars`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct LevelScalars {
    /// The level is averaged (`mean_coarse`): its weight is zero.
    pub averaged: bool,
    pub beta: f32,
    pub gate: f32,
    pub p: f32,
    pub ratio: f32,
    pub levels: f32,
    /// What the level's weights are measured from.
    pub reference: f32,
}

/// See [`BandMerge::totals_mut`].
pub struct FoldTotalsMut<'a> {
    pub num: &'a mut [Vec<f32>],
    pub usum: &'a mut [Vec<f32>],
    pub den: &'a mut [Vec<f32>],
    pub zmax: &'a mut [Vec<f32>],
    pub zsum: &'a mut [Vec<f32>],
    pub lsum: &'a mut [Vec<f32>],
    pub esum: &'a mut [Vec<f32>],
    pub lo: &'a mut [Vec<f32>],
    pub hi: &'a mut [Vec<f32>],
}

/// One element of [`BandMerge::absorb`]: `a = op(a, b)`, `a` the absorbing merge.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Combine {
    /// `a += b`
    Add,
    /// `a = a.min(b)`
    Min,
    /// `a = a.max(b)`
    Max,
}

impl Combine {
    /// Combine `other` into `dst`, element by element, exactly as
    /// [`BandMerge::absorb`] does.
    pub fn apply(self, dst: &mut [f32], other: &[f32]) {
        assert_eq!(dst.len(), other.len(), "combining unequal accumulators");
        match self {
            Combine::Add => dst.iter_mut().zip(other).for_each(|(a, b)| *a += b),
            Combine::Min => dst.iter_mut().zip(other).for_each(|(a, b)| *a = a.min(*b)),
            Combine::Max => dst.iter_mut().zip(other).for_each(|(a, b)| *a = a.max(*b)),
        }
    }
}

/// The [`Combine`] of each [`FoldTotalsMut`] field, and of a null window's
/// `[zmax, zsum, lsum, esum]`. See [`BandMerge::EXTERNAL_ABSORB`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FoldCombine {
    pub num: Combine,
    pub usum: Combine,
    pub den: Combine,
    pub zmax: Combine,
    pub zsum: Combine,
    pub lsum: Combine,
    pub esum: Combine,
    pub lo: Combine,
    pub hi: Combine,
    pub null: [Combine; 4],
}

use one_exposure::TIMES as ONE_EXPOSURE_TIMES;

/// Scalars for [`fused_pooled_level`].
#[derive(Clone, Copy)]
struct FusedLevel {
    first: bool,
    beta: f32,
    gate: f32,
    p: f32,
    r_floor: f32,
    ratio: f32,
    levels: f32,
    admission: AdmissionMode,
    /// [`SNR_REF`], or higher where the weights need room.
    reference: f32,
}

/// One level's ensemble accumulators.
struct EnsembleSums<'a> {
    zmax: &'a mut [f32],
    zsum: &'a mut [f32],
    lsum: &'a mut [f32],
    esum: &'a mut [f32],
}

/// The default fold's per-coefficient work for one level, in one sweep:
/// pooled evidence (`ev`), the effective energy, the selection weight (`w`)
/// and the ensemble gate's four running sums.
///
/// # Why
///
/// The general route makes five separate passes over the level -- evidence,
/// effective energy, weight, dominance sums, coherence sums -- each re-reading
/// the energy, the variance or the previous pass's output. The fold is
/// memory-bandwidth bound (ARCHITECTURE section 9), so those re-reads, and the
/// effective-energy buffer written only to be read back, were the cost.
///
/// # Why the bits cannot change
///
/// Every value is the same expression as the general route, evaluated in the
/// same order: `e / unit(v)` or `ratio * n + e / unit(v)` for the evidence,
/// `unit(v) * ev / levels` from the stored evidence for the effective energy,
/// `band_floor` and `select_weight`/`pedestal_weight` for the weight, and the
/// same `z`, `max` and `+=` updates. Each coefficient is independent, so the
/// sweep order does not matter. Pinned by
/// `the_fused_level_sweep_is_bit_identical_to_the_general_route`.
#[allow(clippy::too_many_arguments)]
fn fused_pooled_level(
    s: FusedLevel,
    sq: &[f32],
    vv: &[f32],
    more: Option<&[f32]>,
    lv: &[f32],
    ev_next: &[f32],
    ev: &mut [f32],
    w: &mut [f32],
    ensemble: Option<EnsembleSums<'_>>,
) {
    const CHUNK: usize = 1 << 13;
    let px = ev.len();
    assert!(sq.len() >= px && vv.len() >= px && lv.len() >= px && w.len() == px);
    assert!(s.first || ev_next.len() >= px);
    let unit_min = noise_unit_min();
    let unit = |v: f32| (s.beta * v.max(0.0)).max(unit_min);
    // The detail that counts: its energy, less a shorter exposure's extra noise.
    let detail = |i: usize| match more {
        None => sq[i],
        Some(more) => (sq[i] - ONE_EXPOSURE_TIMES * (s.beta * more[i].max(0.0))).max(0.0),
    };
    let one = |i: usize, ev: &mut f32, w: &mut f32| {
        let (v, e) = (vv[i], detail(i));
        *ev = if s.first {
            e / unit(v)
        } else {
            s.ratio * ev_next[i] + e / unit(v)
        };
        let eff = unit(v) * *ev / s.levels;
        let floor = band_floor(s.gate, s.beta, v);
        *w = match s.admission {
            AdmissionMode::HardFloor => {
                let excess = (eff - floor).max(0.0);
                select_weight_from(excess, floor, s.p, s.r_floor, s.reference)
            }
            AdmissionMode::FloorPedestalV1 => {
                assert!(v.is_finite(), "FloorPedestalV1: invalid variance");
                pedestal_weight(eff, floor, s.p)
            }
        };
    };
    match ensemble {
        None => ev
            .par_chunks_mut(CHUNK)
            .zip(w.par_chunks_mut(CHUNK))
            .enumerate()
            .for_each(|(c, (evc, wc))| {
                for (j, (ev, w)) in evc.iter_mut().zip(wc.iter_mut()).enumerate() {
                    one(c * CHUNK + j, ev, w);
                }
            }),
        Some(EnsembleSums {
            zmax,
            zsum,
            lsum,
            esum,
        }) => ev
            .par_chunks_mut(CHUNK)
            .zip(w.par_chunks_mut(CHUNK))
            .zip(zmax[..px].par_chunks_mut(CHUNK))
            .zip(zsum[..px].par_chunks_mut(CHUNK))
            .zip(lsum[..px].par_chunks_mut(CHUNK))
            .zip(esum[..px].par_chunks_mut(CHUNK))
            .enumerate()
            .for_each(|(c, (((((evc, wc), zmc), zsc), lsc), esc))| {
                for j in 0..evc.len() {
                    let i = c * CHUNK + j;
                    one(i, &mut evc[j], &mut wc[j]);
                    let e = sq[i];
                    let z = detail(i) / (s.beta * vv[i].max(0.0)).max(unit_min);
                    zmc[j] = zmc[j].max(z);
                    zsc[j] += z;
                    lsc[j] += lv[i];
                    esc[j] += e;
                }
            }),
    }
}

/// In-place separable box mean of half-width `r`; windows are truncated at the
/// borders (the mean is over the samples that exist).
pub fn box_smooth(data: &mut [f32], size: LevelSize, r: usize) {
    let (w, h) = (size.width, size.height);
    assert_eq!(data.len(), w * h, "box_smooth: wrong buffer size");
    fn line(src: impl Iterator<Item = f32>, n: usize, r: usize, out: &mut [f32]) {
        let mut prefix = Vec::with_capacity(n + 1);
        prefix.push(0.0f64);
        let mut acc = 0.0f64;
        for v in src {
            acc += f64::from(v);
            prefix.push(acc);
        }
        for (i, o) in out.iter_mut().enumerate().take(n) {
            let (a, b) = (i.saturating_sub(r), (i + r + 1).min(n));
            *o = ((prefix[b] - prefix[a]) / (b - a) as f64) as f32;
        }
    }
    let mut rows = vec![0.0f32; w * h];
    rows.par_chunks_mut(w)
        .zip(data.par_chunks(w))
        .for_each(|(out, src)| line(src.iter().copied(), w, r, out));
    let mut cols = vec![0.0f32; w * h];
    cols.par_chunks_mut(h).enumerate().for_each(|(x, out)| {
        line((0..h).map(|y| rows[y * w + x]), h, r, out);
    });
    data.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        for (x, o) in out.iter_mut().enumerate() {
            *o = cols[x * h + y];
        }
    });
}

#[inline]
fn band_floor(gate: f32, beta: f32, variance: f32) -> f32 {
    gate * beta * variance.max(0.0)
}
fn band_energy(lv: &[f32], size: LevelSize, sq: &mut [f32], scratch: &mut [f32]) {
    sq.par_iter_mut().zip(lv).for_each(|(s, l)| *s = l * l);
    smooth5(sq, size, scratch);
}

/// In-place separable 5-tap binomial smoothing at one level's own scale.
fn smooth5(data: &mut [f32], size: LevelSize, scratch: &mut [f32]) {
    let (w, h) = (size.width, size.height);
    assert!(scratch.len() >= w * h + w, "smooth5: scratch is too small");
    // Write the horizontal pass to a full image before touching `data`.
    // This is the same two-pass arithmetic as the former row-at-a-time copy,
    // but makes rows independent work units for Rayon.
    scratch[..w * h]
        .par_chunks_mut(w)
        .enumerate()
        .for_each(|(y, out)| {
            let row = &data[y * w..y * w + w];
            for (x, o) in out.iter_mut().enumerate() {
                let mut acc = 0.0f32;
                for (t, k) in KERNEL.iter().enumerate() {
                    acc += k * row[clamp_tap(x, t, w)];
                }
                *o = acc;
            }
        });
    let col = &scratch[..w * h];
    data.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        out.fill(0.0);
        for (t, k) in KERNEL.iter().enumerate() {
            let sy = clamp_tap(y, t, h);
            let row = &col[sy * w..sy * w + w];
            for (o, v) in out.iter_mut().zip(row) {
                *o += k * v;
            }
        }
    });
}

/// The signal-to-noise ratio at which a coefficient is considered plainly real.
///
/// Only a *reference point*: the weight is `(snr / SNR_REF)^p`, and since every
/// weight at a level is divided by the same constant, the merge is
/// mathematically unchanged by it. What it buys is dynamic range. Without it,
/// weights at the fine-band exponents are all astronomically large and, once
/// clamped, all astronomically large *and equal* — see [`select_weight`].
const SNR_REF: f32 = 64.0;

/// Effective degrees of freedom of the smoothed band-power estimate.
///
/// `add_frame_with_gain` squares the band coefficients and then runs
/// [`smooth5`] over them, so `e` at a coefficient is a weighted mean of squared
/// samples, not one sample. For a normalised kernel `a` the effective sample
/// count of that mean is `(sum a)^2 / sum a^2 = 1 / sum a^2`, and the 2-D
/// separable form squares the 1-D figure:
///
/// ```text
/// sum a^2 (1-D)  = (1 + 16 + 36 + 16 + 1) / 256 = 70/256 = 0.2734375
/// sum A^2 (2-D)  = 0.2734375^2              = 0.07476807
/// nu             = 1 / 0.07476807           = 13.374690
/// ```
///
/// **Derived from [`KERNEL`], not fitted.** If the kernel changes this changes
/// with it, which is the property that lets the significance test below ship on
/// the default path: it introduces no constant anybody chose.
///
/// # The assumption, and which way it errs
///
/// This treats the pre-smoothing squared coefficients as independent. They are
/// not — a Laplacian band is band-limited, so neighbours are correlated and the
/// true `nu` is *lower*. A lower `nu` means a larger `SIGMA_REL`, a smaller `z`,
/// and therefore *more* shrinkage. Assuming independence is the conservative
/// end: it is the choice that intervenes least and stays closest to the
/// shipping merge. Measuring the real `nu` would strengthen the effect, not
/// reverse it.
const NU_SMOOTH: f32 = 13.374_69;

/// Relative standard deviation of the band-power estimate, `sqrt(2 / nu)`.
///
/// A power estimate averaging `nu` independent squared Gaussian samples is
/// chi-squared with `nu` degrees of freedom, whose standard deviation is
/// `sqrt(2/nu)` of its mean. This is the scale against which an `excess` is
/// judged real: it is the noise of the *measurement*, not of the image.
///
/// Computed from [`NU_SMOOTH`] rather than written out, so the kernel stays the
/// single source of truth and the two cannot drift apart.
#[inline]
fn sigma_rel() -> f32 {
    (2.0 / NU_SMOOTH).sqrt()
}

/// The soft floor on the SNR ratio that makes selection strength local.
///
/// Returns `1 / Z_REF`, where `Z_REF` is the significance `z` corresponding to
/// `r = 1`. Since `r = excess / floor / SNR_REF` and
/// `z = excess / (floor/gate * SIGMA_REL)`, the two differ by exactly the
/// constant `Z_REF = gate * SNR_REF / SIGMA_REL`, so `r = z / Z_REF` and the
/// significance test can be applied without ever forming `z`.
///
/// At the shipping `gate = 2.0` this is `0.386699 / 128 = 0.0030211`.
///
/// **`gate <= 0` returns 0, which disables the fix.** The significance scale is
/// `floor / gate`, so a gate of zero makes it `0 / 0` — the noise estimate is
/// still there, but the caller has thrown away the only handle this function
/// has on it. There is no scale to judge against, so decline to judge: the
/// coefficient falls back to the shipping weight rather than to a fabricated
/// one. `NaN` takes the same branch, deliberately.
#[inline]
fn significance_floor(gate: f32) -> f32 {
    if !(gate > 0.0) {
        return 0.0;
    }
    sigma_rel() / (gate * SNR_REF)
}

/// Turn a noise-corrected band energy into a selection weight, safely.
///
/// The weight is `(excess / floor / SNR_REF)^p` — a **signal-to-noise ratio**
/// raised to the exponent, not the raw energy. Two reasons, and the first is a
/// correctness bug the scale-dependent exponent would otherwise introduce:
///
/// 1. **`excess` is in DN^2 and reaches ~1e7.** At the fine-band exponents the
///    ramp produces, `excess^p` overflows `f32` outright (`1e7^8 = 1e56`), and
///    every weight becomes `inf`. `inf/inf` is `NaN`, and a single NaN
///    coefficient propagates through the collapse into a black hole in the
///    output.
/// 2. **A ratio is the meaningful quantity anyway.** "This coefficient is 40x
///    its own noise floor" is scene-independent; "this coefficient is 900000"
///    is not, and would make the selection behave differently in bright and
///    dark parts of the same frame purely through the units.
///
/// # The clamp has to be centred, and that is not a detail
///
/// A clamp on `p * ln(snr)` alone is worse than useless at high `p`. With
/// `p = 16` and a bound of 60, everything above `snr = 42` saturates, so every
/// frame that is clearly in focus receives the *same* weight and the merge
/// silently averages all of them — maximum blur, produced by the parameter
/// meant to maximise acuity. This was observed: it turned a sharp render into a
/// glowing mush.
///
/// Dividing by `SNR_REF` first centres the log near zero, so the weights
/// straddle 1 instead of piling up against the ceiling, and the clamp becomes
/// what it was meant to be — an overflow guard that never binds in practice
/// rather than a silent averaging switch.
///
/// # `r_floor`: making the exponent local instead of global
///
/// With `r_floor = 0.0` this is exactly the shipping weight, bit for bit.
///
/// A positive `r_floor` replaces `r` with `hypot(r, r_floor)`, which is the
/// whole of the significance fix. Writing `z` for the significance
/// `excess / (floor/gate * SIGMA_REL)` and `Z_REF = gate * SNR_REF / SIGMA_REL`
/// so that `r = z / Z_REF` and `r_floor = 1 / Z_REF`:
///
/// ```text
/// w = (sqrt(r^2 + r_floor^2))^p = (sqrt(1 + z^2) / Z_REF)^p
/// ```
///
/// so `ln w = (p/2) * ln(1 + z^2) - p * ln(Z_REF)`. The second term is the same
/// for every frame at a coefficient, so it cancels in `w_i / sum w_j` and
/// exists only to keep the log centred. The first is the entire behaviour:
///
/// * **`z >> 1`** (the coefficient is plainly above its own measurement noise):
///   `(p/2) ln(1+z^2) -> p ln z`, so the weight is the shipping weight and the
///   band runs at full selection strength. The two agree to `p / (2 z^2)` in
///   the log — 3.6e-5 at `z = Z_REF`.
/// * **`z << 1`** (the excess is indistinguishable from a fluctuation of the
///   noise estimate itself): `(p/2) ln(1+z^2) -> 0`, every frame lands on the
///   same weight `Z_REF^-p`, and the coefficient becomes a plain mean.
///
/// This is `p_eff = p * f(z)` with `f(z) = ln(1+z^2) / (2 ln z)`, expressed in
/// the form that costs one `sqrt` and cannot overflow. It is strictly monotone
/// in `z`, which the more obvious `p * z^2/(1+z^2)` is not — that form dips
/// below its own `z -> 0` limit around `z = 0.61` and would hand a coefficient
/// with *more* signal *less* weight than one with less.
///
/// **Why the floor must sit at `z = 1` and not at `r = 1`.** A per-frame
/// exponent breaks the invariance that makes `SNR_REF` inert. Shrinking `p`
/// toward 0 drives `r^p` toward **1**, so if the reference point is not also
/// the bottom of the weight range, an insignificant coefficient at weight ~1
/// outranks a significant one at `r < 1` — an inversion across the whole band
/// `1 < z < Z_REF`. Anchoring at `z = 1` puts "no evidence" at the bottom by
/// construction.
#[inline]
fn select_weight(excess: f32, floor: f32, p: f32, r_floor: f32) -> f32 {
    select_weight_from(excess, floor, p, r_floor, SNR_REF)
}

/// [`select_weight`] measured from another reference than [`SNR_REF`]: the planes'
/// weights keep their ratios, and stand elsewhere between the two ends of the range.
#[inline]
fn select_weight_from(excess: f32, floor: f32, p: f32, r_floor: f32, reference: f32) -> f32 {
    if excess <= 0.0 {
        return 0.0;
    }
    // `floor` is zero only where the noise model says this pixel has no noise
    // at all, which cannot happen physically but can happen at a clamped black
    // pixel. Treat it as "one DN^2" rather than dividing by zero.
    let mut r = excess / floor.max(1.0) / reference;
    if r_floor > 0.0 {
        // Branch rather than always calling `hypot`: with the fix disabled the
        // arithmetic must be untouched, so the null arm is byte-exact by
        // construction rather than by an appeal to `hypot(r, 0.0) == r`.
        //
        // `hypot` and not `(r*r + rf*rf).sqrt()`: `r` is `excess / floor`, and
        // at a clamped black pixel `floor` is 1 while `excess` can be the whole
        // dynamic range, so `r` reaches ~5e36 and `r*r` overflows `f32` to
        // `inf`. `hypot` is specified to scale first and cannot.
        r = r.hypot(r_floor);
    }
    if p == 1.0 {
        r
    } else if p == 2.0 {
        r * r
    } else {
        // `exp([-60, 80])` spans `[9e-27, 6e34]`; its sum stays inside f32
        // on a 1000-frame stack. The weighted coefficient sum additionally
        // needs SOFT_NUMERATOR_SCALE: finite weights alone do not make it
        // safe. See [`WEIGHT_LN_MIN`] for the lower bound.
        weight_exp((p * weight_ln(r)).clamp(WEIGHT_LN_MIN, WEIGHT_LN_MAX))
    }
}

/// `STREHL_WEIGHT_MATH=platform` evaluates the selection weight's `ln` and
/// `exp` with the C runtime, as every render before 2026-11-08 did. The
/// default is [`crate::portable_math`], which a GPU reproduces bit for bit.
/// The switch exists to attribute that one-time output change, not as a mode.
pub const WEIGHT_MATH_ENV: &str = "STREHL_WEIGHT_MATH";

fn platform_weight_math() -> bool {
    static CHOICE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CHOICE.get_or_init(|| {
        platform_weight_math_from(std::env::var(WEIGHT_MATH_ENV)).unwrap_or_else(|e| panic!("{e}"))
    })
}

fn platform_weight_math_from(var: Result<String, std::env::VarError>) -> Result<bool, String> {
    match var {
        Err(_) => Ok(false),
        Ok(v) => match v.trim() {
            "" | "portable" => Ok(false),
            "platform" => Ok(true),
            other => Err(format!(
                "{WEIGHT_MATH_ENV}={other:?} is not portable or platform"
            )),
        },
    }
}

#[inline]
fn weight_ln(r: f32) -> f32 {
    if platform_weight_math() {
        r.ln()
    } else {
        crate::portable_math::ln(r)
    }
}

#[inline]
fn weight_exp(x: f32) -> f32 {
    if platform_weight_math() {
        x.exp()
    } else {
        crate::portable_math::exp(x)
    }
}

/// M194d's fixed continuous weight. E and F are both in DN²; this is a
/// heuristic floor ratio, not an energy standard error or admission probability.
/// Every frame gets positive weight, including those with no positive excess.
#[inline]
fn pedestal_weight(energy: f32, floor: f32, p: f32) -> f32 {
    assert!(
        energy.is_finite()
            && energy >= 0.0
            && floor.is_finite()
            && floor >= 0.0
            && p.is_finite()
            && p > 0.0
            && p <= MAX_EXPONENT,
        "FloorPedestalV1: invalid energy, floor or exponent"
    );
    let excess = (energy - floor).max(0.0);
    let a = excess / floor.max(1.0);
    let r = a.hypot(1.0) / SNR_REF;
    weight_exp((p * weight_ln(r)).clamp(WEIGHT_LN_MIN, WEIGHT_LN_MAX))
}

#[cfg(test)]
mod m194d_author_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/m194d-band-admission/author-core-tests.rs"
    ));
}

#[cfg(test)]
mod m194d_independent_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/m194d-band-admission/independent-core-tests.rs"
    ));
}

#[cfg(test)]
mod accumulator_range_independent {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/pyramid-accumulator-range/independent-controls.rs"
    ));
}

#[cfg(test)]
mod accumulator_range_bounds {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/pyramid-accumulator-range/range-bound-controls.rs"
    ));
}

#[cfg(test)]
#[path = "pyramid-site-lift-tests.rs"]
mod site_lift_tests;

#[cfg(test)]
#[path = "pyramid-relative-evidence-tests.rs"]
mod relative_evidence_tests;

#[cfg(test)]
#[path = "pyramid-one-exposure-tests.rs"]
mod one_exposure_tests;

#[cfg(test)]
mod environment_tests {
    use super::*;
    use std::env::VarError;

    fn set(v: &str) -> Result<String, VarError> {
        Ok(v.to_string())
    }

    #[test]
    fn research_knobs_refuse_a_typo_and_resolve_what_they_accepted() {
        let unset = || Err(VarError::NotPresent);
        // Unset: the shipped defaults, exactly as before.
        assert_eq!(weight_dump_from(unset()), Ok(None));
        assert_eq!(mean_coarse_from(unset()), Ok(DEFAULT_MEAN_COARSE));
        assert_eq!(hull_from(unset()), Ok(Hull::InputRange));
        assert_eq!(significance_scale_from(unset()), Ok(0.0));
        assert_eq!(null_quantiles_from(unset()), Ok((NULL_Q_LO, NULL_Q_HI)));
        assert_eq!(pooled_evidence_ratio_from(unset()), Ok(2.0));
        assert_eq!(pooled_evidence_from(unset()), Ok(true));
        assert_eq!(ensemble_gate_from(unset()), Ok(true));
        assert_eq!(platform_weight_math_from(unset()), Ok(false));
        assert_eq!(site_lift_from(unset()), Ok(true));
        assert_eq!(site_lift_from(set("on")), Ok(true));
        assert_eq!(site_lift_from(set(" off ")), Ok(false));
        assert_eq!(site_detail_from(unset()), Ok(false));
        assert_eq!(site_detail_from(set("sizes")), Ok(false));
        assert_eq!(site_detail_from(set(" whole ")), Ok(true));
        assert_eq!(site_detail_beside(set("whole"), true), Ok(true));
        assert_eq!(site_detail_beside(set("sizes"), false), Ok(false));
        let alone = site_detail_beside(set("whole"), false).unwrap_err();
        assert!(alone.contains(SITE_DETAIL_ENV) && alone.contains(SITE_LIFT_ENV));
        assert_eq!(green_pair_from(unset()), Ok(true));
        assert_eq!(green_pair_from(set("on")), Ok(true));
        assert_eq!(green_pair_from(set("off")), Ok(false));
        // Every value accepted before resolves as before.
        assert_eq!(weight_dump_from(set(" d/p ")), Ok(Some("d/p".into())));
        assert_eq!(mean_coarse_from(set("16")), Ok(16));
        assert_eq!(hull_from(set("per-level")), Ok(Hull::PerLevel));
        assert_eq!(hull_from(set("unclamped")), Ok(Hull::Unclamped));
        assert_eq!(hull_from(set("input-range")), Ok(Hull::InputRange));
        assert_eq!(significance_scale_from(set("on")), Ok(1.0));
        assert_eq!(significance_scale_from(set("false")), Ok(0.0));
        assert_eq!(significance_scale_from(set("2.5")), Ok(2.5));
        assert_eq!(null_quantiles_from(set("0.9, 0.99")), Ok((0.9, 0.99)));
        assert_eq!(pooled_evidence_ratio_from(set("1")), Ok(1.0));
        assert_eq!(pooled_evidence_from(set("off")), Ok(false));
        assert_eq!(pooled_evidence_from(set("")), Ok(true));
        assert_eq!(ensemble_gate_from(set("0")), Ok(false));
        assert_eq!(platform_weight_math_from(set("platform")), Ok(true));
        assert_eq!(platform_weight_math_from(set("portable")), Ok(false));
        let coarse =
            |switch, contrast| relative_evidence::coarse_evidence_from(switch, contrast, unset());
        assert_eq!(coarse(unset(), unset()), Ok(None));
        assert_eq!(coarse(set("off"), unset()), Ok(None));
        let reviewed = RelativeEvidence::reviewed();
        assert_eq!(coarse(set(" relative "), unset()), Ok(Some(reviewed)));
        let floor = || set("relative-contrast");
        let asked = Ok(Some(RelativeEvidence::with_floor()));
        assert_eq!(coarse(floor(), unset()), asked);
        assert_eq!(coarse(floor(), set("0.04, 0.08")), asked);
        let other = coarse(floor(), set("0.03,0.06")).unwrap().unwrap();
        assert_ne!(Ok(Some(other)), asked);
        assert_eq!(other.contrast.unwrap().numbers(), [0.03, 0.06]);
        assert_eq!(reviewed.contrast, None);
        // The floor's numbers are refused where nothing would read them.
        for (switch, numbers) in [
            (unset(), "0.04,0.08"),
            (set("off"), "0.04,0.08"),
            (set("relative"), "0.04,0.08"),
            (floor(), ""),
            (floor(), "0.04"),
            (floor(), "0.08,0.04"),
            (floor(), "0.04,0.04"),
            (floor(), "0.04,0.06,0.08"),
            (floor(), "-0.01,0.04"),
            (floor(), "nan,0.04"),
            (floor(), "0.04,inf"),
        ] {
            let why = coarse(switch, set(numbers)).expect_err(numbers);
            assert!(why.starts_with(COARSE_EVIDENCE_CONTRAST_ENV), "{why}");
        }
        // The finest level the rule acts on: 1, or 2 as without it.
        let from =
            |switch, finest| relative_evidence::coarse_evidence_from(switch, unset(), set(finest));
        assert_eq!(from(floor(), "2"), asked);
        for (switch, on) in [
            (floor(), RelativeEvidence::with_floor()),
            (set("relative"), reviewed),
        ] {
            let one = RelativeEvidence { finest: 1, ..on };
            assert_eq!(from(switch, " 1 "), Ok(Some(one)));
            assert_eq!(one.levels(5), 1..=5);
            assert_eq!(on.levels(5), 2..=5);
        }
        let both = relative_evidence::coarse_evidence_from(floor(), set("0.03,0.06"), set("1"));
        assert_eq!(both, Ok(Some(RelativeEvidence { finest: 1, ..other })));
        for (switch, finest) in [
            (unset(), "1"),
            (set("off"), "1"),
            (floor(), "0"),
            (floor(), "3"),
            (floor(), ""),
        ] {
            let why = from(switch, finest).expect_err(finest);
            assert!(why.starts_with(COARSE_EVIDENCE_FINEST_ENV), "{why}");
        }
        // A typo is an error naming the switch, not a default.
        for (err, name) in [
            (coarse(set("relativ"), unset()).err(), COARSE_EVIDENCE_ENV),
            (coarse(set(""), unset()).err(), COARSE_EVIDENCE_ENV),
            (coarse(set("on"), unset()).err(), COARSE_EVIDENCE_ENV),
            (
                coarse(set("relative-contrast2"), unset()).err(),
                COARSE_EVIDENCE_ENV,
            ),
            (weight_dump_from(set("  ")).err(), WEIGHT_DUMP_ENV),
            (mean_coarse_from(set("two")).err(), MEAN_COARSE_ENV),
            (mean_coarse_from(set("17")).err(), MEAN_COARSE_ENV),
            (hull_from(set("perlevel")).err(), HULL_ENV),
            (significance_scale_from(set("-1")).err(), SIGNIFICANCE_ENV),
            (null_quantiles_from(set("0.99,0.9")).err(), ENSEMBLE_Q_ENV),
            (
                pooled_evidence_ratio_from(set("0.5")).err(),
                POOLED_EVIDENCE_RATIO_ENV,
            ),
            (pooled_evidence_from(set("of")).err(), POOLED_EVIDENCE_ENV),
            (ensemble_gate_from(set("yes")).err(), ENSEMBLE_ENV),
            (site_lift_from(set("1")).err(), SITE_LIFT_ENV),
            (site_detail_from(set("on")).err(), SITE_DETAIL_ENV),
            (green_pair_from(set("yes")).err(), GREEN_PAIR_ENV),
            (
                platform_weight_math_from(set("native")).err(),
                WEIGHT_MATH_ENV,
            ),
        ] {
            let err = err.unwrap_or_else(|| panic!("{name}: a typo was accepted"));
            assert!(err.starts_with(name), "{name}: {err}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ramp(w: usize, h: usize) -> Vec<f32> {
        (0..w * h)
            .map(|i| (i % 97) as f32 * 0.37 + (i / 97) as f32 * 0.11)
            .collect()
    }

    /// `new_released` is `new` then `release_external_totals`, field for
    /// field, with and without the ensemble gate and the hull.
    #[test]
    fn new_released_is_new_then_release() {
        for (ensemble, hull) in [(true, true), (false, true), (true, false)] {
            let defaults = MergeConfig::default();
            let cfg = MergeConfig {
                ensemble,
                hull: if hull { defaults.hull } else { Hull::Unclamped },
                ..defaults
            };
            for (w, h, planes) in [(300, 200, 4), (97, 61, 12), (8, 8, 1)] {
                let mut released = BandMerge::new(w, h, planes, cfg);
                if released.external_fold_refusal().is_some() {
                    continue;
                }
                released.release_external_totals();
                let direct = BandMerge::new_released(w, h, planes, cfg);
                assert_eq!(format!("{released:?}"), format!("{direct:?}"));
            }
        }
    }

    /// `EXTERNAL_ABSORB` with `absorb_external_remainder` must be `absorb` (or,
    /// for a first chunk, the chunk itself), bit for bit, on every total and null
    /// window whether the device or the host held the windows, with signed zeros
    /// and infinities among the values; and a released merge must refuse `absorb`.
    #[test]
    fn external_absorption_is_absorb() {
        let (w, h) = (300, 200);
        let cfg = MergeConfig::default();
        let mut seed = 0x2545_F491_4F6C_DD1Du64;
        let mut value = move || {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            match seed % 11 {
                0 => 0.0,
                1 => -0.0,
                2 => f32::INFINITY,
                3 => f32::NEG_INFINITY,
                _ => ((seed >> 40) as f32 / (1u64 << 24) as f32 - 0.5) * 1.0e4,
            }
        };
        let mut filled = |frames: u32| {
            let mut m = BandMerge::new(w, h, 4, cfg);
            assert!(m.external_fold_refusal().is_none());
            let (t, null) = m.all_totals_mut();
            for v in [
                t.num, t.usum, t.den, t.zmax, t.zsum, t.lsum, t.esum, t.lo, t.hi,
            ] {
                v.iter_mut().flatten().for_each(|x| *x = value());
            }
            null.into_iter()
                .flatten()
                .flatten()
                .flat_map(|v| v.iter_mut())
                .for_each(|x| *x = value());
            m.frames = frames;
            for (k, win) in m.null.iter_mut().enumerate() {
                win.frames = frames + k as u32;
            }
            m
        };
        let (a, b) = (filled(7), filled(5));
        assert!(!a.zmax.is_empty() && !a.lo.is_empty() && a.null.iter().any(|n| n.w > 0));

        // What a device fold leaves after reading `from` back into `into`
        // (copied for a first chunk, combined otherwise), with the null
        // windows on the device or accumulated on the host.
        let external = |into: &BandMerge, from: &BandMerge, device_null: bool, first: bool| {
            let mut got = into.clone();
            let mut other = from.clone();
            let ops = BandMerge::EXTERNAL_ABSORB;
            let put = |op: Combine, d: &mut [f32], s: &[f32]| {
                if first {
                    d.copy_from_slice(s)
                } else {
                    op.apply(d, s)
                }
            };
            {
                let (t, null) = got.all_totals_mut();
                let (o, onull) = other.all_totals_mut();
                for (dst, src, op) in [
                    (t.num, o.num, ops.num),
                    (t.usum, o.usum, ops.usum),
                    (t.den, o.den, ops.den),
                    (t.zmax, o.zmax, ops.zmax),
                    (t.zsum, o.zsum, ops.zsum),
                    (t.lsum, o.lsum, ops.lsum),
                    (t.esum, o.esum, ops.esum),
                    (t.lo, o.lo, ops.lo),
                    (t.hi, o.hi, ops.hi),
                ] {
                    assert_eq!(dst.len(), src.len());
                    for (d, s) in dst.iter_mut().zip(src.iter()) {
                        put(op, d, s);
                    }
                }
                for (d, s) in null.into_iter().zip(onull).filter(|_| device_null) {
                    if let (Some(d), Some(s)) = (d, s) {
                        for ((d, s), op) in d.into_iter().zip(s).zip(ops.null) {
                            put(op, d, s);
                        }
                    }
                }
            }
            // The rest comes from a merge whose totals are already released.
            other.release_external_totals();
            // As the device reports it: every window, or none at all.
            let held = if device_null {
                vec![true; other.null.len()]
            } else {
                Vec::new()
            };
            got.absorb_external_remainder(&other, &held, first);
            (got, other)
        };
        let bits = |m: &BandMerge| -> Vec<Vec<u32>> {
            [
                &m.num, &m.usum, &m.den, &m.zmax, &m.zsum, &m.lsum, &m.esum, &m.lo, &m.hi,
            ]
            .into_iter()
            .flatten()
            .chain(
                m.null
                    .iter()
                    .flat_map(|n| [&n.zmax, &n.zsum, &n.lsum, &n.esum]),
            )
            .map(|v| v.iter().map(|x| x.to_bits()).collect())
            .collect()
        };
        let counts = |m: &BandMerge| {
            (
                m.frames,
                m.null.iter().map(|n| n.frames).collect::<Vec<_>>(),
            )
        };
        let mut absorbed = a.clone();
        absorbed.absorb(&b);
        let fresh = BandMerge::new(w, h, 4, cfg);
        let mut other = b.clone();
        for device_null in [true, false] {
            // A later chunk: `absorb`. A first chunk: the chunk itself, moved.
            for (into, first, expected) in [(&a, false, &absorbed), (&fresh, true, &b)] {
                let (got, released) = external(into, &b, device_null, first);
                assert!(
                    bits(expected) == bits(&got),
                    "external absorption differs (device null {device_null}, first {first})"
                );
                assert_eq!(counts(expected), counts(&got));
                other = released;
            }
        }

        // A released merge holds no totals and refuses to be absorbed.
        assert!(other.num.iter().chain(&other.lo).all(Vec::is_empty));
        let refused =
            std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| a.clone().absorb(&other)));
        assert!(refused.is_err());
    }

    #[test]
    fn the_generating_kernel_is_binomial_and_sums_to_one() {
        assert_eq!(
            KERNEL,
            [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0]
        );
        assert!((KERNEL.iter().sum::<f32>() - 1.0).abs() < 1e-7);
    }

    #[test]
    fn reduce_and_expand_preserve_a_constant_exactly() {
        let size = LevelSize {
            width: 37,
            height: 23,
        };
        let src = vec![4.25f32; size.pixels()];
        let ds = size.reduced();
        let mut small = vec![0.0; ds.pixels()];
        let mut scratch = vec![0.0; size.pixels() + size.width];
        reduce(&src, size, &mut small, &mut scratch);
        for v in &small {
            assert!((v - 4.25).abs() < 1e-5, "reduce moved a constant: {v}");
        }
        let mut back = vec![0.0; size.pixels()];
        expand(&small, ds, &mut back, size, &mut scratch);
        for v in &back {
            assert!((v - 4.25).abs() < 1e-5, "expand moved a constant: {v}");
        }
    }

    #[test]
    fn expand_reproduces_a_linear_ramp() {
        // Both phases are exact on a ramp, which is what keeps the operator
        // from adding curvature of its own inside a smooth region. A kernel
        // that failed this would put a low-amplitude checkerboard into every
        // flat gradient in the frame.
        let ss = LevelSize {
            width: 16,
            height: 1,
        };
        let src: Vec<f32> = (0..16).map(|i| i as f32).collect();
        let ds = LevelSize {
            width: 32,
            height: 1,
        };
        let mut out = vec![0.0; 32];
        let mut scratch = vec![0.0; 64];
        expand(&src, ss, &mut out, ds, &mut scratch);
        // Interior only: the ends are clamped, which is correct behaviour and
        // is not a ramp.
        for x in 4..28 {
            let want = x as f32 * 0.5;
            assert!(
                (out[x] - want).abs() < 1e-4,
                "expand is not exact on a ramp at {x}: {} vs {want}",
                out[x]
            );
        }
    }

    #[test]
    fn the_fused_build_is_bit_identical_to_the_reference_build() {
        let mut s = 0x2545_f491_4f6c_dd1du64;
        let mut next = move || {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            ((s >> 40) as f32 / (1u64 << 24) as f32 - 0.3) * 9000.0
        };
        for (w, h, bands) in [
            (64usize, 64usize, 4usize),
            (37, 23, 3),
            (129, 71, 7),
            (5, 3, 1),
            (9, 9, 0),
        ] {
            let sizes = level_sizes(w, h, bands);
            let src: Vec<f32> = (0..w * h).map(|_| next()).collect();
            let mut ws = Workspace::new(&sizes);
            let mut fused = Pyramid::zeros(&sizes);
            // Stale contents must not leak into the result.
            for k in 0..fused.levels() {
                fused.level_mut(k).fill(f32::NAN);
            }
            fused.build(&src, &mut ws);
            let mut reference = Pyramid::zeros(&sizes);
            reference.build_reference(&src, &mut Workspace::new(&sizes));
            for k in 0..sizes.len() {
                let (a, b) = (fused.level(k), reference.level(k));
                assert!(
                    a.iter().zip(b).all(|(x, y)| x.to_bits() == y.to_bits()),
                    "{w}x{h} bands {bands}: level {k} differs"
                );
            }
        }
    }

    #[test]
    fn a_laplacian_pyramid_reconstructs_its_input() {
        // The property everything else rests on. If the decomposition is not
        // invertible then every "improvement" measured through it is confounded
        // with a reconstruction error.
        for (w, h) in [(64usize, 64usize), (37, 23), (129, 71)] {
            let sizes = level_sizes(w, h, 4);
            let mut ws = Workspace::new(&sizes);
            let mut pyr = Pyramid::zeros(&sizes);
            let src = ramp(w, h);
            pyr.build(&src, &mut ws);
            let back = pyr.collapse(&mut ws);
            let err = src
                .iter()
                .zip(&back)
                .map(|(a, b)| (a - b).abs())
                .fold(0.0f32, f32::max);
            assert!(err < 1e-2, "{w}x{h}: reconstruction error {err}");
        }
    }

    #[test]
    fn a_constant_image_has_zero_detail_bands() {
        let sizes = level_sizes(64, 64, 4);
        let mut ws = Workspace::new(&sizes);
        let mut pyr = Pyramid::zeros(&sizes);
        pyr.build(&vec![7.0; 64 * 64], &mut ws);
        for k in 0..pyr.bands() {
            let m = pyr.level(k).iter().fold(0.0f32, |a, v| a.max(v.abs()));
            assert!(m < 1e-4, "band {k} of a constant image is not zero: {m}");
        }
        let base = pyr.level(pyr.bands());
        for v in base {
            assert!((v - 7.0).abs() < 1e-4);
        }
    }

    #[test]
    fn levels_stop_before_a_band_becomes_meaningless() {
        let sizes = level_sizes(3516, 2344, 7);
        assert_eq!(sizes.len(), 8, "7 bands plus a base");
        assert_eq!(
            sizes[0],
            LevelSize {
                width: 3516,
                height: 2344
            }
        );
        assert!(sizes[7].width >= MIN_LEVEL_EXTENT && sizes[7].height >= MIN_LEVEL_EXTENT);
        // And a small plane truncates rather than producing 2x1 levels.
        let small = level_sizes(40, 40, 7);
        assert!(small.len() < 8);
        assert!(small.last().unwrap().width >= MIN_LEVEL_EXTENT);
    }

    #[test]
    fn the_band_noise_gain_falls_with_scale_and_is_never_zero() {
        // The number the gate multiplies. If this were computed by compounding
        // the kernel's squared-weight sum it would read 0.0748^k and be an
        // order of magnitude too small by level 3, at which point the gate
        // stops gating. These are the operators' real numbers.
        let g = BandGain::measure(5);
        assert_eq!(g.all().len(), 6);
        for (k, b) in g.all().iter().enumerate() {
            assert!(*b > 0.0 && b.is_finite(), "beta[{k}] = {b}");
        }
        assert!(
            g.beta(0) > g.beta(1),
            "the finest band must carry the most noise"
        );
        assert!(g.beta(1) > g.beta(2));
        // Level 0 keeps most of a white input: REDUCE removes almost all of it,
        // so the difference keeps almost all of it.
        assert!(g.beta(0) > 0.5, "beta[0] = {}", g.beta(0));
        // And it is deterministic.
        let again = BandGain::measure(5);
        assert_eq!(
            g.all(),
            again.all(),
            "the band gain probe is not reproducible"
        );
    }

    #[test]
    fn the_band_gain_probe_reaches_the_depth_it_is_asked_for() {
        // Regression. The probe was a fixed 256 x 256, which truncates at five
        // bands, so a real 3520 x 2344 plane merged at the default seven bands
        // indexed off the end of `beta` and panicked mid-render. The probe size
        // must be derived from the depth.
        for bands in 1..=DEFAULT_BANDS + 1 {
            let g = BandGain::measure(bands);
            assert_eq!(
                g.all().len(),
                bands + 1,
                "beta is {} long for {bands} bands",
                g.all().len()
            );
        }
        // And a real plane geometry merges without indexing off the end.
        let cfg = MergeConfig::default();
        let m = BandMerge::new(3520, 2344, 4, cfg);
        assert_eq!(m.sizes().len(), DEFAULT_BANDS + 1);
        assert_eq!(m.band_gain().all().len(), m.sizes().len());
    }

    #[test]
    fn the_band_gain_is_a_property_of_the_operators_not_the_probe_size() {
        // `beta` is the variance gain of a fixed linear cascade on white noise,
        // so it must not depend on how big a field it was measured on. If it
        // did, the floor would be an artefact of the probe and the gate would
        // mean something different on every image size.
        let small = BandGain::measure(3);
        let deep = BandGain::measure(6);
        for k in 0..=3 {
            let (a, b) = (small.beta(k), deep.beta(k));
            // The base band is excluded: level 3 is a Laplacian band in the
            // 6-band pyramid but the *base* residual in the 3-band one, and
            // those are genuinely different operators.
            if k == 3 {
                continue;
            }
            assert!(
                (a - b).abs() / b < 0.05,
                "beta[{k}] is {a} measured at depth 3 but {b} at depth 6"
            );
        }
    }

    #[test]
    fn the_selection_sharpens_toward_the_fine_bands() {
        let cfg = MergeConfig::default();
        let nb = DEFAULT_BANDS;
        // Coarsest Laplacian band gets exactly `exponent`.
        assert_eq!(cfg.exponent_at(nb - 1, nb), cfg.exponent);
        // And it is monotonically sharper toward fine.
        for k in 0..nb - 1 {
            assert!(
                cfg.exponent_at(k, nb) >= cfg.exponent_at(k + 1, nb),
                "band {k} is not at least as selective as band {}",
                k + 1
            );
        }
        assert!(
            cfg.exponent_at(0, nb) > cfg.exponent_at(nb - 1, nb),
            "the ramp is flat, so the fine bands get no more acuity than the coarse ones"
        );
        // Never past the ceiling, at any depth.
        for k in 0..nb {
            assert!(cfg.exponent_at(k, nb) <= MAX_EXPONENT);
        }
        // And `1.0` restores a single global exponent, so the ramp is opt-out.
        let flat = MergeConfig {
            sharpen_per_octave: 1.0,
            ..MergeConfig::default()
        };
        for k in 0..nb {
            assert_eq!(flat.exponent_at(k, nb), flat.exponent);
        }
    }

    #[test]
    fn a_large_band_energy_does_not_overflow_the_weight() {
        // Regression, and the reason the weight is an SNR rather than a raw
        // energy. Band energies are in DN^2 and reach ~1e7 on a bright subject;
        // `1e7^8` is `1e56`, which is `inf` in f32. Every weight becomes `inf`,
        // `inf/inf` is `NaN`, and one NaN coefficient spreads through the
        // collapse into a black hole in the output image.
        for p in [1.0, 2.0, 4.0, 8.0, MAX_EXPONENT] {
            for excess in [1e-8f32, 1.0, 1e4, 1e7, 1e12] {
                for floor in [0.0f32, 1.0, 1e3] {
                    let w = select_weight(excess, floor, p, 0.0);
                    assert!(
                        w.is_finite() && w >= 0.0,
                        "weight {w} for excess {excess}, floor {floor}, p {p}"
                    );
                }
            }
        }
        // Ordering is still strictly preserved where it matters -- a stronger
        // coefficient must always outweigh a weaker one at the same floor.
        let p = 8.0;
        assert!(select_weight(1e5, 100.0, p, 0.0) > select_weight(1e4, 100.0, p, 0.0));
        assert!(select_weight(1e4, 100.0, p, 0.0) > select_weight(1e3, 100.0, p, 0.0));
        // And nothing below the floor may carry any weight at all.
        assert_eq!(select_weight(0.0, 100.0, p, 0.0), 0.0);
    }

    #[test]
    fn a_high_exponent_still_discriminates_between_sharp_frames() {
        // The bug this is here to stop, which shipped a render of glowing mush:
        // an UNCENTRED log clamp saturates at high `p`, so every frame above a
        // modest SNR gets an identical weight and the merge averages all of
        // them. The parameter meant to maximise acuity produced maximum blur.
        //
        // The property that matters is not "no overflow" -- the buggy version
        // did not overflow either -- it is that the weight keeps ORDERING
        // frames across the whole range of sharpness a real stack contains.
        for p in [2.0, 4.0, 8.0, MAX_EXPONENT] {
            let floor = 100.0;
            // Two clearly-in-focus frames a factor of 2 apart in band energy.
            // A 300-frame bracket has many such pairs, and telling them apart
            // is the entire job.
            for snr in [10.0f32, 100.0, 1_000.0, 10_000.0, 100_000.0] {
                let lo = select_weight(snr * floor, floor, p, 0.0);
                let hi = select_weight(2.0 * snr * floor, floor, p, 0.0);
                assert!(
                    hi > lo * 1.5,
                    "at p={p}, snr={snr}: doubling the band energy moved the weight from \
                     {lo:e} to only {hi:e}. The clamp is averaging frames it should be \
                     ranking."
                );
                assert!(hi.is_finite(), "weight {hi:e} at p={p}, snr={snr}");
            }
        }
    }

    #[test]
    fn the_weight_sum_cannot_overflow_over_a_long_stack() {
        // 300 frames is a real bracket here, and every weight is summed into
        // one f32 accumulator. If that sum saturates to `inf`, the normalised
        // output is NaN everywhere the sum saturated.
        let mut sum = 0.0f32;
        for _ in 0..1000 {
            sum += select_weight(1e9, 1.0, MAX_EXPONENT, 0.0);
        }
        assert!(sum.is_finite(), "the weight sum overflowed to {sum}");
    }

    #[test]
    fn nu_smooth_is_derived_from_the_kernel_and_not_chosen() {
        // The claim that the significance test adds no tunable constant rests
        // entirely on this. If someone changes KERNEL, `NU_SMOOTH` must be
        // wrong immediately and loudly, not silently stale.
        let s1: f32 = KERNEL.iter().map(|a| a * a).sum();
        let nu = 1.0 / (s1 * s1);
        assert!(
            (nu - NU_SMOOTH).abs() < 1e-4,
            "NU_SMOOTH is {NU_SMOOTH} but the kernel gives {nu}; it is a derived \
             quantity and must track KERNEL"
        );
        // And the DC gain assumption the derivation rests on.
        let dc: f32 = KERNEL.iter().sum();
        assert!((dc - 1.0).abs() < 1e-6, "KERNEL is not unit-DC: {dc}");
        // sigma_rel is sqrt(2/nu), not anything else.
        assert!((sigma_rel() - (2.0f32 / nu).sqrt()).abs() < 1e-6);
    }

    #[test]
    fn the_null_arm_is_byte_exact() {
        // ORCH requires an arm where the fix is disabled and reproduces the
        // shipping render exactly. If `r_floor = 0.0` perturbs even one ULP,
        // the A/B has no control and every difference is unattributable.
        for p in [1.0, 2.0, 3.92, 8.0, MAX_EXPONENT] {
            for excess in [1e-6f32, 1.0, 37.5, 1e4, 1e7] {
                for floor in [0.0f32, 1.0, 100.0, 1e3] {
                    let shipping = {
                        let r = excess / floor.max(1.0) / SNR_REF;
                        if excess <= 0.0 {
                            0.0
                        } else if p == 1.0 {
                            r
                        } else if p == 2.0 {
                            r * r
                        } else {
                            weight_exp((p * weight_ln(r)).clamp(WEIGHT_LN_MIN, WEIGHT_LN_MAX))
                        }
                    };
                    let got = select_weight(excess, floor, p, 0.0);
                    assert_eq!(
                        got.to_bits(),
                        shipping.to_bits(),
                        "null arm differs at excess {excess}, floor {floor}, p {p}"
                    );
                }
            }
        }
    }

    #[test]
    fn significance_never_inverts_the_weight_ordering() {
        // The property that rules out the obvious `p_eff = p * z^2/(1+z^2)`
        // form, which dips below its own `z -> 0` limit near z = 0.61 and hands
        // a coefficient with MORE signal LESS weight. A merge that does that is
        // selecting backwards in exactly the regime this fix exists to repair.
        let floor = 100.0f32;
        let rf = significance_floor(2.0);
        for p in [1.0, 2.0, 3.92, 8.0] {
            let mut prev = -1.0f32;
            let mut e = 1e-4f32;
            while e < 1e8 {
                let w = select_weight(e, floor, p, rf);
                assert!(
                    w >= prev - prev.abs() * 1e-6,
                    "weight fell from {prev:e} to {w:e} as excess rose to {e:e} at p={p}"
                );
                prev = w;
                e *= 1.2;
            }
        }
    }

    #[test]
    fn leaving_the_own_tap_out_removes_a_coefficients_own_square() {
        // An isolated spike: the full energy keeps 14 % of its square at its
        // own site; leaving it out keeps none there, and the neighbours keep
        // theirs, rescaled.
        let size = LevelSize {
            width: 9,
            height: 9,
        };
        let mut lv = vec![0.0f32; 81];
        lv[40] = 10.0;
        let mut e = vec![0.0f32; 81];
        let mut scratch = vec![0.0f32; 81 + 9];
        band_energy(&lv, size, &mut e, &mut scratch);
        assert!((e[40] - 100.0 * ENERGY_CENTRE_TAP).abs() < 1e-4);
        let next = e[41];
        leave_own_tap_out(&lv, &mut e);
        assert_eq!(e[40], 0.0);
        assert!((e[41] - next / (1.0 - ENERGY_CENTRE_TAP)).abs() < 1e-4);
        // White noise keeps its expected energy.
        let mut rng = 12345u64;
        let size = LevelSize {
            width: 256,
            height: 256,
        };
        let lv: Vec<f32> = (0..256 * 256)
            .map(|_| {
                rng = rng
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                ((rng >> 40) as f32 / (1u64 << 24) as f32) * 2.0 - 1.0
            })
            .collect();
        let mut e = vec![0.0f32; lv.len()];
        let mut scratch = vec![0.0f32; lv.len() + 256];
        band_energy(&lv, size, &mut e, &mut scratch);
        let full: f64 = e.iter().map(|&v| f64::from(v)).sum::<f64>() / e.len() as f64;
        leave_own_tap_out(&lv, &mut e);
        let loo: f64 = e.iter().map(|&v| f64::from(v)).sum::<f64>() / e.len() as f64;
        assert!((loo / full - 1.0).abs() < 0.01, "{loo} against {full}");
    }

    #[test]
    fn an_insignificant_coefficient_collapses_to_a_plain_mean() {
        // THE CLAIM. Two frames whose excess is far below the noise of the
        // power estimate itself must end up with near-equal weight, because
        // there is no evidence either is better. Shipping gives one of them
        // 256x the other purely on a noise fluctuation -- that is the mottle
        // mechanism stated arithmetically.
        // Exponent 7 and z = 0.015 and 0.03: both far inside the noise of
        // the estimate. (Exponent 8 and z = 0.01, 0.02 until survey
        // 2026-12-05 E10: there the shipping weights now sit at
        // WEIGHT_LN_MIN, equal, as this test asks of the fix, so the
        // potency check below could not hold.)
        let (floor, p) = (100.0f32, 7.0);
        let rf = significance_floor(2.0);
        let (lo, hi) = (1.5f32, 3.0f32);
        assert!(
            p * (lo / floor / SNR_REF).ln() > WEIGHT_LN_MIN,
            "above the clamp"
        );

        let ship_ratio = select_weight(hi, floor, p, 0.0) / select_weight(lo, floor, p, 0.0);
        let fix_ratio = select_weight(hi, floor, p, rf) / select_weight(lo, floor, p, rf);

        // Potency: without this the test could pass on an inert fix.
        assert!(
            ship_ratio > 100.0,
            "the shipping merge should concentrate hard here; got {ship_ratio}"
        );
        assert!(
            fix_ratio < 1.10,
            "an insignificant coefficient still concentrates {fix_ratio}x (shipping \
             {ship_ratio}x); the significance test is not reaching the noise regime"
        );
    }

    #[test]
    fn a_significant_coefficient_keeps_the_shipping_weight() {
        // DO NO HARM, and it is the half that decides whether this can ship.
        // Where a coefficient plainly stands above its own noise the fix must
        // be arithmetically absent, so acuity cannot be traded for smoothness
        // without that showing up somewhere else.
        let floor = 100.0f32;
        let rf = significance_floor(2.0);
        for p in [2.0, 3.92, 8.0] {
            for snr in [1e3f32, 1e4, 1e5] {
                let excess = snr * floor;
                let ship = select_weight(excess, floor, p, 0.0);
                let fixed = select_weight(excess, floor, p, rf);
                let rel = (fixed - ship).abs() / ship;
                assert!(
                    rel < 1e-5,
                    "at p={p}, snr={snr} the fix moved a plainly-significant weight by \
                     {rel:e} ({ship:e} -> {fixed:e})"
                );
            }
        }
    }

    #[test]
    fn a_planted_improvement_is_scored_better_not_merely_differently() {
        // A suite of planted degradations cannot distinguish a metric that is
        // BLIND to a defect from one that is PERVERSE on it. So: make one frame
        // genuinely, unambiguously the best coefficient in the stack and
        // require the fix to give it MORE of the share than it had when every
        // frame was noise. If the fix only ever dilutes, this fails.
        let (floor, p) = (100.0f32, 8.0);
        let rf = significance_floor(2.0);

        let share = |excesses: &[f32]| -> f32 {
            let w: Vec<f32> = excesses
                .iter()
                .map(|e| select_weight(*e, floor, p, rf))
                .collect();
            let sum: f32 = w.iter().sum();
            w[0] / sum
        };

        // All noise: the winner is a fluctuation and must get ~1/N.
        let noise = share(&[2.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]);
        // Frame 0 is now genuinely in focus, far above the estimate noise.
        let real = share(&[1e6, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]);

        assert!(
            noise < 0.20,
            "a noise fluctuation still takes {noise:.3} of the coefficient"
        );
        assert!(
            real > 0.99,
            "a genuinely sharp frame only takes {real:.3}; the fix is diluting real \
             detail, which is the falsification"
        );
        assert!(
            real > noise * 4.0,
            "improvement {real:.3} vs noise {noise:.3}"
        );
    }

    #[test]
    fn the_fix_cannot_overflow_or_produce_a_nan() {
        // A NaN in a weight is not inert: `NaN > x` is false, so a NaN silently
        // satisfies every one-sided acceptance check downstream, and one NaN
        // coefficient spreads through the collapse into a black hole.
        //
        // The claim is *relative*: wherever the shipping weight is finite, the
        // fixed weight must be too. That is the only claim this change is
        // entitled to make, and it is the stronger test -- an absolute
        // "the fix is finite" can always be satisfied by quietly dropping the
        // input that breaks it, which is how the pre-existing overflow below
        // would have gone unrecorded.
        let mut sum = 0.0f32;
        let mut shipping_overflows = 0usize;
        for gate in [0.0f32, -1.0, f32::NAN, 1e-6, 2.0, 64.0] {
            let rf = significance_floor(gate);
            if gate > 0.0 {
                assert!(
                    rf.is_finite() && rf > 0.0,
                    "significance_floor({gate}) = {rf}"
                );
            } else {
                // Documented: no usable noise scale, so decline to judge and
                // fall back to the shipping weight. Asserted rather than
                // tolerated, because a silently-disabled fix is this
                // campaign's most expensive recurring failure.
                assert_eq!(rf, 0.0, "significance_floor({gate}) should disable the fix");
            }
            for p in [1.0, 2.0, 8.0, MAX_EXPONENT] {
                for excess in [0.0f32, 1e-12, 1.0, 1e7, 1e12, f32::MAX] {
                    for floor in [0.0f32, 1.0, 1e3, f32::MAX] {
                        let ship = select_weight(excess, floor, p, 0.0);
                        let w = select_weight(excess, floor, p, rf);
                        assert!(!w.is_nan(), "NaN for excess {excess}, floor {floor}, p {p}");
                        if ship.is_finite() {
                            assert!(
                                w.is_finite() && w >= 0.0,
                                "the fix overflowed where shipping did not: weight {w} \
                                 for excess {excess}, floor {floor}, p {p}, gate {gate}"
                            );
                            sum += w;
                        } else {
                            shipping_overflows += 1;
                        }
                    }
                }
            }
        }
        assert!(sum.is_finite(), "the weight sum overflowed to {sum}");
        // Potency guard: if the sweep ever stops reaching the shipping
        // overflow, the relative claim above has become vacuous and this test
        // is passing on an input set that no longer contains the hard case.
        assert!(
            shipping_overflows > 0,
            "the torture sweep no longer reaches the pre-existing overflow; \
             the finiteness claim is now untested"
        );
    }

    #[test]
    fn the_squared_fast_path_overflows_before_the_clamped_one_does() {
        // PRE-EXISTING, not introduced by the significance fix, and left in
        // place deliberately: `p == 2.0` returns `r * r` with no bound, while
        // the general path clamps `p * ln(r)` to +-80. So the fast path
        // overflows at `r > sqrt(f32::MAX) = 1.844e19` where the general path
        // never can. Band 0 ships at exactly `p = 2.0`, so the branch is live.
        //
        // It is recorded rather than fixed because the headroom is enormous and
        // the fix is out of this change's scope: `r = excess / max(floor, 1) /
        // SNR_REF`, so overflow needs `excess > 1.18e21` DN^2, against a
        // largest physically possible single coefficient of `65535^2 = 4.3e9`
        // on a 16-bit sensor -- eleven orders of magnitude of margin. A test
        // that names the bug cannot be lost the way a comment can.
        let r_overflow = (f32::MAX).sqrt() * 1.01;
        let excess = r_overflow * SNR_REF;
        assert!(!select_weight(excess, 1.0, 2.0, 0.0).is_finite());
        assert!(select_weight(excess, 1.0, MAX_EXPONENT, 0.0).is_finite());
        // And the margin claim, so it fails loudly if SNR_REF ever moves.
        let smallest_overflowing_excess = (f32::MAX).sqrt() * SNR_REF;
        assert!(
            smallest_overflowing_excess > 1e21,
            "overflow now needs only {smallest_overflowing_excess:e} DN^2; the \
             headroom argument for leaving this unfixed no longer holds"
        );
    }

    #[test]
    fn the_significance_fix_is_off_by_default_and_still_works_when_asked() {
        // Two claims, because either alone rots. The default must be OFF -- it
        // failed its acceptance criterion and moves every byte of a shipping
        // render, so defaulting it on would invalidate other lanes' baselines.
        // And it must still DO something when switched on, or this becomes dead
        // code that a later reader deletes along with the band-0 result it is
        // the evidence for.
        assert_eq!(MergeConfig::default().significance_scale, 0.0);

        let (floor, p, e) = (100.0f32, 8.0, 150.0f32);
        let off = select_weight(e, floor, p, 0.0);
        let on = select_weight(e, floor, p, significance_floor(2.0) * 1000.0);
        assert!(
            on > off * 1.01,
            "enabled at 1000x, the fix moved the weight {off:e} -> {on:e}"
        );
    }

    #[test]
    fn the_scale_is_a_multiplier_and_can_be_turned_up() {
        // The potency handle. A change that renders byte-identical output is
        // indistinguishable from one that was never wired in; this makes the
        // difference testable by letting the arm be exaggerated until it must
        // show. Zero must remain exactly off, or the null arm is not a null.
        let (floor, p, e) = (100.0f32, 8.0, 150.0f32);
        let base = significance_floor(2.0);
        assert_eq!(
            select_weight(e, floor, p, base * 0.0),
            select_weight(e, floor, p, 0.0)
        );
        let mut prev = select_weight(e, floor, p, 0.0);
        let mut moved = 0;
        for scale in [1.0f32, 10.0, 100.0, 1000.0] {
            let w = select_weight(e, floor, p, base * scale);
            assert!(
                w >= prev,
                "a larger floor lowered the weight at scale {scale}"
            );
            if w > prev {
                moved += 1;
            }
            prev = w;
        }
        assert!(
            moved >= 3,
            "turning the scale up 1000x moved the weight {moved} times"
        );
    }

    #[test]
    fn a_sharpened_merge_still_reconstructs_a_single_frame_exactly() {
        // where the answer is known: with every frame identical, any convex
        // combination has to return that frame. If the sharpening had broken
        // normalisation this would drift.
        let (w, h) = (96, 72);
        let img = ramp(w, h);
        let cfg = MergeConfig {
            sharpen_per_octave: 2.0,
            ..MergeConfig::default()
        };
        let mut m = BandMerge::new(w, h, 1, cfg);
        let sizes = level_sizes(w, h, cfg.bands);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for _ in 0..5 {
            fws.next_frame();
            m.add_frame(&[&img], &img, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = m.finish(&mut ws);
        for (i, (a, b)) in out[0].iter().zip(&img).enumerate() {
            assert!(
                (a - b).abs() < 0.05,
                "pixel {i}: merged {a} but every input frame was {b}"
            );
        }
    }

    /// Build a frame that is sharp on the left and blurred on the right, and
    /// its mirror image. This is a synthetic depth boundary with a known right
    /// answer.
    fn split_focus(w: usize, h: usize, sharp_left: bool) -> Vec<f32> {
        let mut v = vec![0.0f32; w * h];
        for y in 0..h {
            for x in 0..w {
                // A fine texture on a smooth background, so there is genuine
                // detail to select and a genuine low frequency to blend.
                let bg = 1000.0 + 400.0 * ((x as f32 / w as f32) * 3.0).sin();
                let fine = 120.0 * (((x * 7 + y * 5) % 11) as f32 / 11.0 - 0.5);
                let is_sharp = (x < w / 2) == sharp_left;
                v[y * w + x] = if is_sharp { bg + fine } else { bg };
            }
        }
        v
    }

    #[test]
    fn the_merge_recovers_detail_from_both_frames() {
        let (w, h) = (128usize, 96usize);
        let a = split_focus(w, h, true);
        let b = split_focus(w, h, false);
        let cfg = MergeConfig {
            bands: 4,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        // A tiny, uniform variance: the synthetic detail is far above it.
        let var = vec![4.0f32; w * h];
        for f in [&a, &b] {
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = merge.finish(&mut ws)[0].clone();

        // Detail amplitude, measured well away from the seam so this is about
        // selection and not about the transition.
        let amp = |img: &[f32], x0: usize, x1: usize| -> f32 {
            let mut acc = 0.0f64;
            let mut n = 0;
            for y in 8..h - 8 {
                for x in x0..x1 {
                    let c = img[y * w + x];
                    let m = 0.25
                        * (img[y * w + x - 1]
                            + img[y * w + x + 1]
                            + img[(y - 1) * w + x]
                            + img[(y + 1) * w + x]);
                    acc += f64::from((c - m) * (c - m));
                    n += 1;
                }
            }
            (acc / n as f64).sqrt() as f32
        };
        let left_a = amp(&a, 8, w / 2 - 8);
        let right_b = amp(&b, w / 2 + 8, w - 8);
        let left_out = amp(&out, 8, w / 2 - 8);
        let right_out = amp(&out, w / 2 + 8, w - 8);
        assert!(
            left_out > 0.75 * left_a,
            "left detail lost: {left_out} vs {left_a}"
        );
        assert!(
            right_out > 0.75 * right_b,
            "right detail lost: {right_out} vs {right_b}"
        );
    }

    #[test]
    fn the_merge_does_not_step_across_the_seam() {
        // THE structural claim. A per-pixel selection followed by a gather puts
        // a discontinuity into the LOW frequencies wherever the elected frame
        // changes; a multi-band merge cannot. Both frames here share the same
        // smooth background, so any low-frequency step at the seam was
        // manufactured by the merge.
        let (w, h) = (128usize, 96usize);
        let a = split_focus(w, h, true);
        let b = split_focus(w, h, false);
        let cfg = MergeConfig {
            bands: 4,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for f in [&a, &b] {
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = merge.finish(&mut ws)[0].clone();

        // Low-pass both the input and the output the same way, then compare
        // near the seam. Working on the low-passed image is the point: a rim is
        // a LOW-frequency step, and measuring the raw pixels would just find
        // the fine texture.
        let lowpass = |img: &[f32]| -> Vec<f32> {
            let s = LevelSize {
                width: w,
                height: h,
            };
            let mut p = Pyramid::zeros(&sizes);
            let mut lws = Workspace::new(&sizes);
            p.build_gaussian(img, &mut lws);
            // Expand the coarsest level back to full size.
            let mut cur = p.level(sizes.len() - 1).to_vec();
            for k in (0..sizes.len() - 1).rev() {
                let mut up = vec![0.0; sizes[k].pixels()];
                expand(&cur, sizes[k + 1], &mut up, sizes[k], &mut lws.scratch);
                cur = up;
            }
            assert_eq!(cur.len(), s.pixels());
            cur
        };
        let lo_in = lowpass(&a);
        let lo_out = lowpass(&out);
        // The residual of the output's low frequencies against a frame that has
        // the same low frequencies everywhere. A selection seam shows up here
        // as a localised spike at x = w/2.
        let seam = (0..h)
            .map(|y| (lo_out[y * w + w / 2] - lo_in[y * w + w / 2]).abs())
            .fold(0.0f32, f32::max);
        let away = (0..h)
            .map(|y| (lo_out[y * w + 12] - lo_in[y * w + 12]).abs())
            .fold(0.0f32, f32::max);
        let bg = 400.0f32; // the background's own peak-to-peak swing
        assert!(
            seam < 0.02 * bg,
            "a low-frequency step appeared at the seam: {seam} DN against a {bg} DN background"
        );
        assert!(
            seam < away + 0.01 * bg,
            "the seam is worse than a non-seam column"
        );
    }

    #[test]
    fn pure_noise_is_averaged_not_selected() {
        // The failure mode of every naive pyramid stacker: argmax over n noisy
        // coefficients reliably picks the largest noise excursion, so a flat
        // region gains contrast instead of losing it. The noise gate is what
        // stops that, and this is the test that says it works.
        let (w, h) = (96usize, 96usize);
        let n = 16usize;
        let sigma = 10.0f32;
        let var = vec![sigma * sigma; w * h];
        let mut state: u64 = 12345;
        let mut rnd = move || {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (((state >> 33) as f32) / ((1u64 << 31) as f32) - 1.0) * sigma * 1.732
        };
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|_| (0..w * h).map(|_| 500.0 + rnd()).collect())
            .collect();
        let cfg = MergeConfig {
            bands: 4,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        for f in &frames {
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = merge.finish(&mut ws)[0].clone();

        let sd = |img: &[f32]| -> f32 {
            let inner: Vec<f32> = (8..h - 8)
                .flat_map(|y| (8..w - 8).map(move |x| (y, x)))
                .map(|(y, x)| img[y * w + x])
                .collect();
            let m = inner.iter().sum::<f32>() / inner.len() as f32;
            (inner.iter().map(|v| (v - m) * (v - m)).sum::<f32>() / inner.len() as f32).sqrt()
        };
        let single = sd(&frames[0]);
        let merged = sd(&out);
        let ideal = single / (n as f32).sqrt();
        // A selector would land at or ABOVE `single`. Averaging lands at
        // `ideal`. Allow generous slack for the fact that the gate lets a few
        // coefficients through, but the answer must be on the averaging side by
        // a wide margin.
        assert!(
            merged < 0.35 * single,
            "pure noise was selected, not averaged: merged sd {merged}, single {single}, ideal {ideal}"
        );
    }

    #[test]
    fn chunked_folding_is_close_but_proves_why_boundaries_must_be_canonical() {
        // The streaming property and its floating-point limit, both asserted
        // rather than assumed. A 300-frame stack at 33 MP must be chunkable,
        // but regrouping f32 sums is not bit-identical. The CLI therefore keeps
        // this partition canonical while varying execution threads.
        let (w, h) = (64usize, 48usize);
        let cfg = MergeConfig {
            bands: 3,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![9.0f32; w * h];
        let frames: Vec<Vec<f32>> = (0..6)
            .map(|i| {
                let mut v = split_focus(w, h, i % 2 == 0);
                for (j, x) in v.iter_mut().enumerate() {
                    *x += ((i * 31 + j * 17) % 13) as f32;
                }
                v
            })
            .collect();

        let run = |chunks: usize| -> Vec<f32> {
            let per = frames.len().div_ceil(chunks);
            let mut acc: Option<BandMerge> = None;
            for c in frames.chunks(per) {
                let mut m = BandMerge::new(w, h, 1, cfg);
                let mut fws = FrameWorkspace::new(&sizes, 1);
                for f in c {
                    fws.next_frame();
                    m.add_frame(&[f.as_slice()], f, &var, &mut fws);
                }
                match &mut acc {
                    Some(a) => a.absorb(&m),
                    None => acc = Some(m),
                }
            }
            let mut ws = Workspace::new(&sizes);
            acc.unwrap().finish(&mut ws)[0].clone()
        };
        let one = run(1);
        let three = run(3);
        let err = one
            .iter()
            .zip(&three)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0f32, f32::max);
        let scale = one.iter().fold(0.0f32, |a, v| a.max(v.abs()));
        assert_ne!(
            one, three,
            "negative control did not expose the worker-dependent f32 reduction"
        );
        assert!(
            err < 1e-3 * scale,
            "chunking changed the merge: {err} on a scale of {scale}"
        );
    }

    #[test]
    fn spatial_parallelism_is_bit_identical_across_worker_counts() {
        let (w, h) = (64usize, 48usize);
        let cfg = MergeConfig {
            bands: 3,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![9.0f32; w * h];
        let frames: Vec<Vec<f32>> = (0..6)
            .map(|i| {
                let mut v = split_focus(w, h, i % 2 == 0);
                for (j, x) in v.iter_mut().enumerate() {
                    *x += ((i * 31 + j * 17) % 13) as f32;
                }
                v
            })
            .collect();

        let run = |workers: usize| -> Vec<f32> {
            rayon::ThreadPoolBuilder::new()
                .num_threads(workers)
                .build()
                .unwrap()
                .install(|| {
                    let mut merge = BandMerge::new(w, h, 1, cfg);
                    let mut fws = FrameWorkspace::new(&sizes, 1);
                    for frame in &frames {
                        fws.next_frame();
                        merge.add_frame(&[frame.as_slice()], frame, &var, &mut fws);
                    }
                    let mut ws = Workspace::new(&sizes);
                    merge.finish(&mut ws)[0].clone()
                })
        };

        assert_eq!(
            run(1),
            run(4),
            "spatial work scheduling changed a destination sample's arithmetic"
        );
    }

    #[test]
    fn resetting_a_merge_restores_fresh_state_without_reallocating() {
        let (w, h) = (64usize, 48usize);
        let cfg = MergeConfig {
            bands: 3,
            select: SelectMode::HardMax,
            fallback: Fallback::TopK,
            fallback_k: 3,
            hull: Hull::PerLevel,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![9.0f32; w * h];
        let mut merge = BandMerge::new(w, h, 2, cfg);
        let mut fresh = BandMerge::new(w, h, 2, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 2);
        assert_eq!(
            BandMerge::planning_accumulator_floats(w, h, 2, cfg),
            merge.accumulator_floats(),
            "allocation-free planning changed the canonical accumulator estimate"
        );
        assert_eq!(
            FrameWorkspace::planning_floats(&sizes, 2),
            fws.floats(),
            "allocation-free planning changed the canonical workspace estimate"
        );
        for i in 0..3 {
            let mut a = split_focus(w, h, i % 2 == 0);
            let mut b = split_focus(w, h, i % 2 != 0);
            for (j, v) in a.iter_mut().enumerate() {
                *v += ((i * 19 + j * 7) % 11) as f32;
            }
            for (j, v) in b.iter_mut().enumerate() {
                *v += ((i * 13 + j * 5) % 17) as f32;
            }
            fws.next_frame();
            merge.add_frame(&[&a, &b], &a, &var, &mut fws);
        }

        // Diagnostics are normally allocated only when their output is
        // requested. Plant them directly so reset coverage does not depend on
        // a process-global environment variable.
        let diagnostic_f32 = || sizes.iter().map(|s| vec![7.0f32; s.pixels()]).collect();
        let diagnostic_i32 = || sizes.iter().map(|s| vec![23i32; s.pixels()]).collect();
        let diagnostic_f64 = || sizes.iter().map(|s| vec![11.0f64; s.pixels()]).collect();
        merge.dmax = diagnostic_f32();
        merge.darg = diagnostic_i32();
        merge.dsq = diagnostic_f64();
        fresh.dmax = sizes.iter().map(|s| vec![0.0f32; s.pixels()]).collect();
        fresh.darg = sizes.iter().map(|s| vec![-1i32; s.pixels()]).collect();
        fresh.dsq = sizes.iter().map(|s| vec![0.0f64; s.pixels()]).collect();

        let num_ptr = merge.num[0].as_ptr();
        let fallback_ptr = merge.fval[0].as_ptr();
        let hull_ptr = merge.lo_lv[0].as_ptr();
        let diagnostic_ptr = merge.dsq[0].as_ptr();
        merge.reset_for_reuse();

        assert_eq!(merge.num, fresh.num);
        assert_eq!(merge.usum, fresh.usum);
        assert_eq!(merge.den, fresh.den);
        assert_eq!(merge.best, fresh.best);
        assert_eq!(merge.fkey, fresh.fkey);
        assert_eq!(merge.fval, fresh.fval);
        assert_eq!(merge.lo, fresh.lo);
        assert_eq!(merge.hi, fresh.hi);
        assert_eq!(merge.lo_lv, fresh.lo_lv);
        assert_eq!(merge.hi_lv, fresh.hi_lv);
        assert_eq!(merge.sig_lv, fresh.sig_lv);
        assert_eq!(merge.dmax, fresh.dmax);
        assert_eq!(merge.darg, fresh.darg);
        assert_eq!(merge.dsq, fresh.dsq);
        assert_eq!(merge.frames, 0);
        assert_eq!(merge.band_gain().all(), fresh.band_gain().all());

        assert_eq!(merge.num[0].as_ptr(), num_ptr);
        assert_eq!(merge.fval[0].as_ptr(), fallback_ptr);
        assert_eq!(merge.lo_lv[0].as_ptr(), hull_ptr);
        assert_eq!(merge.dsq[0].as_ptr(), diagnostic_ptr);
    }

    #[test]
    fn recycled_canonical_chunks_are_bit_identical_to_retained_partials() {
        let (w, h, nf) = (64usize, 48usize, 10usize);
        let cfg = MergeConfig {
            bands: 3,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![9.0f32; w * h];
        let frames: Vec<Vec<f32>> = (0..nf)
            .map(|i| {
                let mut v = split_focus(w, h, i % 2 == 0);
                for (j, x) in v.iter_mut().enumerate() {
                    *x += ((i * 31 + j * 17) % 13) as f32;
                }
                v
            })
            .collect();
        let per_chunk = nf.div_ceil(4);

        let fold_into = |merge: &mut BandMerge, fws: &mut FrameWorkspace, chunk: &[Vec<f32>]| {
            for frame in chunk {
                fws.next_frame();
                merge.add_frame(&[frame.as_slice()], frame, &var, fws);
            }
        };

        let mut retained: Vec<BandMerge> = frames
            .chunks(per_chunk)
            .map(|chunk| {
                let mut merge = BandMerge::new(w, h, 1, cfg);
                let mut fws = FrameWorkspace::new(&sizes, 1);
                fold_into(&mut merge, &mut fws, chunk);
                merge
            })
            .collect();
        let mut retained_acc = retained.remove(0);
        for part in &retained {
            retained_acc.absorb(part);
        }

        let mut scratch = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let mut recycled_acc: Option<BandMerge> = None;
        for chunk in frames.chunks(per_chunk) {
            fold_into(&mut scratch, &mut fws, chunk);
            match recycled_acc.as_mut() {
                Some(acc) => {
                    acc.absorb(&scratch);
                    scratch.reset_for_reuse();
                }
                None => {
                    recycled_acc = Some(std::mem::replace(
                        &mut scratch,
                        BandMerge::new(w, h, 1, cfg),
                    ));
                }
            }
        }

        let output_bits = |merge: BandMerge| {
            merge.finish(&mut Workspace::new(&sizes))[0]
                .iter()
                .map(|v| v.to_bits())
                .collect::<Vec<_>>()
        };
        assert_eq!(
            output_bits(retained_acc),
            output_bits(recycled_acc.unwrap()),
            "reusing the scratch accumulator changed the canonical four-chunk result"
        );
    }

    #[test]
    fn best_fallback_folds_exactly_and_is_not_inert() {
        // `absorb` is how the parallel band workers combine, so a fallback
        // that is not an associative, commutative fold would make the render
        // depend on the worker count. A max over |L| is one. Assert it bit
        // for bit, which is the contract `absorb` already carries.
        let (w, h) = (64usize, 48usize);
        let sizes = level_sizes(w, h, 3);
        let var = vec![9.0f32; w * h];
        let frames: Vec<Vec<f32>> = (0..6)
            .map(|i| {
                let mut v = split_focus(w, h, i % 2 == 0);
                for (j, x) in v.iter_mut().enumerate() {
                    *x += ((i * 31 + j * 17) % 13) as f32;
                }
                v
            })
            .collect();

        let run = |cfg: MergeConfig, chunks: usize| -> Vec<f32> {
            let per = frames.len().div_ceil(chunks);
            let mut acc: Option<BandMerge> = None;
            for c in frames.chunks(per) {
                let mut m = BandMerge::new(w, h, 1, cfg);
                let mut fws = FrameWorkspace::new(&sizes, 1);
                for f in c {
                    fws.next_frame();
                    m.add_frame(&[f.as_slice()], f, &var, &mut fws);
                }
                match &mut acc {
                    Some(a) => a.absorb(&m),
                    None => acc = Some(m),
                }
            }
            let mut ws = Workspace::new(&sizes);
            acc.unwrap().finish(&mut ws)[0].clone()
        };

        // A gate nothing can clear puts every coefficient on the fallback
        // path, so this measures the fallback rather than the weighted sum.
        let base = MergeConfig {
            bands: 3,
            gate: 1e9,
            ..Default::default()
        };
        let mean = run(base, 1);

        for (name, exact, cfg) in [
            (
                "Best",
                true,
                MergeConfig {
                    fallback: Fallback::Best,
                    ..base
                },
            ),
            (
                "TopK",
                true,
                MergeConfig {
                    fallback: Fallback::TopK,
                    fallback_k: 3,
                    ..base
                },
            ),
            // Power folds as a SUM, and float addition is not associative, so
            // regrouping perturbs the last bits. That is not a defect special
            // to it: `num`, `usum` and `den` are sums too, which is why
            // `chunked_folding_gives_the_same_merge` asserts a tolerance
            // rather than equality. Bit-identity is available to max-based
            // folds and to no sum-based fold, shipped or new.
            (
                "Power",
                false,
                MergeConfig {
                    fallback: Fallback::Power,
                    ..base
                },
            ),
        ] {
            let one = run(cfg, 1);
            let three = run(cfg, 3);
            let two = run(cfg, 2);
            if exact {
                assert_eq!(one, three, "chunking 1 vs 3 changed the {name} fallback");
                assert_eq!(one, two, "chunking 1 vs 2 changed the {name} fallback");
            } else {
                let scale = one.iter().fold(0.0f32, |a, v| a.max(v.abs()));
                for (n, other) in [(3, &three), (2, &two)] {
                    let e = one
                        .iter()
                        .zip(other)
                        .map(|(a, b)| (a - b).abs())
                        .fold(0.0f32, f32::max);
                    assert!(
                        e < 1e-5 * scale,
                        "chunking 1 vs {n} moved {name} by {e}/{scale}"
                    );
                }
            }

            // A negative control on the instrument: were the mode silently
            // doing what Mean does, the equalities above would pass for the
            // wrong reason and this test would be measuring nothing.
            let differing = one.iter().zip(&mean).filter(|(a, b)| a != b).count();
            assert!(
                differing > 0,
                "Fallback::{name} is inert: it matched Mean on all {} coefficients",
                one.len()
            );
        }

        // Power with p = 0 weights every frame equally, so it must reproduce
        // Mean exactly. That pins the estimator's zero point -- without it,
        // `Power` differing from `Mean` above proves only that it differs,
        // not that it differs in the intended direction.
        let flat = MergeConfig {
            fallback: Fallback::Power,
            fallback_power: 0.0,
            ..base
        };
        let flat_out = run(flat, 3);
        let err = flat_out
            .iter()
            .zip(&mean)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0f32, f32::max);
        let scale = mean.iter().fold(0.0f32, |a, v| a.max(v.abs()));
        assert!(
            err <= 1e-4 * scale,
            "Power(p=0) is not the mean: {err} on a scale of {scale}"
        );
    }

    #[test]
    fn the_selection_is_shared_across_planes() {
        // Colour planes must be gathered by the SAME decision the green luma
        // made. If each plane elected for itself, chroma noise would drive the
        // selection and the merge would manufacture colour speckle.
        let (w, h) = (64usize, 64usize);
        let cfg = MergeConfig {
            bands: 3,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![4.0f32; w * h];
        let mut merge = BandMerge::new(w, h, 2, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 2);
        for sharp_left in [true, false] {
            let luma = split_focus(w, h, sharp_left);
            // Second plane is the first scaled by 3. A shared selection must
            // reproduce that ratio exactly in the output.
            let scaled: Vec<f32> = luma.iter().map(|v| v * 3.0).collect();
            fws.next_frame();
            merge.add_frame(&[luma.as_slice(), scaled.as_slice()], &luma, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = merge.finish(&mut ws);
        let err = out[0]
            .iter()
            .zip(&out[1])
            .map(|(a, b)| (a * 3.0 - b).abs())
            .fold(0.0f32, f32::max);
        let scale = out[1].iter().fold(0.0f32, |a, v| a.max(v.abs()));
        assert!(
            err < 1e-3 * scale,
            "planes did not share one selection: {err} of {scale}"
        );
    }

    #[test]
    fn a_merge_of_identical_frames_returns_the_frame() {
        // The identity a merge must satisfy: if every frame is the same
        // photograph, the merge is that photograph. Any pyramid bug -- a
        // mis-sized level, a border that does not replicate, a collapse that
        // does not invert the build -- shows up here as a difference.
        let (w, h) = (100usize, 60usize);
        let cfg = MergeConfig::default();
        let sizes = level_sizes(w, h, cfg.bands);
        let src = ramp(w, h);
        let var = vec![25.0f32; w * h];
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        for _ in 0..5 {
            fws.next_frame();
            merge.add_frame(&[src.as_slice()], &src, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = merge.finish(&mut ws)[0].clone();
        let err = src
            .iter()
            .zip(&out)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0f32, f32::max);
        assert!(
            err < 1e-2,
            "merging a frame with itself moved it by {err} DN"
        );
    }

    #[test]
    fn hard_max_is_reachable_as_a_control() {
        // Kept honest: the soft rule is only defensibly better than the
        // textbook one if the textbook one can actually be run.
        let (w, h) = (64usize, 64usize);
        let cfg = MergeConfig {
            bands: 3,
            select: SelectMode::HardMax,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![4.0f32; w * h];
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        for sharp_left in [true, false] {
            let f = split_focus(w, h, sharp_left);
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], &f, &var, &mut fws);
        }
        let mut ws = Workspace::new(&sizes);
        let out = merge.finish(&mut ws)[0].clone();
        assert!(out.iter().all(|v| v.is_finite()));
        assert_eq!(merge.frames(), 2);
    }

    #[test]
    fn the_averaged_fraction_reports_where_the_gate_refused() {
        let (w, h) = (64usize, 64usize);
        let cfg = MergeConfig {
            bands: 3,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let flat = vec![800.0f32; w * h];
        // A huge declared noise floor: nothing can clear it, so every level
        // must report that it averaged.
        let var = vec![1.0e6f32; w * h];
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        for _ in 0..3 {
            fws.next_frame();
            merge.add_frame(&[flat.as_slice()], &flat, &var, &mut fws);
        }
        let frac = merge.averaged_fraction();
        for (k, f) in frac.iter().enumerate().take(sizes.len() - 1) {
            assert!(
                *f > 0.999,
                "level {k} claims it selected on pure noise: {f}"
            );
        }
    }

    /// The base band default is a measurement, so pin it.
    ///
    /// It was flipped from [`BaseBand::WeightedFromCoarsest`] to
    /// [`BaseBand::Mean`] on `flower-bud-alone-cpl`: weighting cost −475 DN of
    /// global level and 835 DN of position-dependent structure against +11 DN
    /// and 45 DN for the mean, with no difference in aura removal. Nothing in
    /// the suite noticed that change when it was made, which is exactly the
    /// condition this test exists to remove.
    /// Frames engineered so that different bands prefer different frames at the
    /// same pixel — the precondition for a hull violation.
    ///
    /// Frame `f` carries fine texture in one vertical stripe and a coarse blob
    /// in a *different* stripe, so the finest band's weight field and the
    /// coarsest band's weight field are dominated by different frames over the
    /// same ground. Part of the field is dark, because that is where an
    /// excursion crosses zero and clips.
    fn disagreeing_bands(w: usize, h: usize, nf: usize, f: usize) -> Vec<f32> {
        let mut v = vec![0.0f32; w * h];
        let stripe = w / nf;
        let fine_lo = f * stripe;
        let coarse_lo = ((f + nf / 2) % nf) * stripe;
        for y in 0..h {
            for x in 0..w {
                // A dark left third, so the hull sits near zero there.
                let bg = if x < w / 3 { 60.0 } else { 900.0 };
                let coarse = if x >= coarse_lo && x < coarse_lo + stripe {
                    700.0
                } else {
                    0.0
                };
                let fine = if x >= fine_lo && x < fine_lo + stripe {
                    260.0 * (((x * 5 + y * 3) % 7) as f32 / 7.0 - 0.5)
                } else {
                    0.0
                };
                v[y * w + x] = bg + coarse + fine;
            }
        }
        v
    }

    /// Merge `nf` disagreeing frames and count output pixels outside the
    /// per-pixel hull of the inputs.
    fn hull_violations(hull: Hull) -> (usize, usize, f32) {
        let (w, h, nf) = (192usize, 144usize, 8usize);
        let frames: Vec<Vec<f32>> = (0..nf).map(|f| disagreeing_bands(w, h, nf, f)).collect();
        let cfg = MergeConfig {
            hull,
            ..legacy_merge()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for f in &frames {
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        let out = merge.finish(&mut Workspace::new(&sizes))[0].clone();

        let (mut bad, mut worst) = (0usize, 0.0f32);
        for i in 0..out.len() {
            let lo = frames.iter().fold(f32::INFINITY, |a, f| a.min(f[i]));
            let hi = frames.iter().fold(f32::NEG_INFINITY, |a, f| a.max(f[i]));
            let d = (lo - out[i]).max(out[i] - hi);
            if d > 1e-3 {
                bad += 1;
                worst = worst.max(d / (hi - lo).max(1.0));
            }
        }
        (bad, out.len(), worst)
    }

    #[test]
    fn unclamped_the_reconstruction_leaves_the_hull_of_its_inputs() {
        // The negative control, and it is the load-bearing half of this pair.
        // A clamp that is never asked to do anything passes its own test
        // trivially, so this asserts the defect is genuinely present in the
        // construction before the next test asserts it is gone.
        let (bad, n, worst) = hull_violations(Hull::Unclamped);
        assert!(
            bad > 0,
            "no hull violation to clamp: the construction does not exercise the defect, \
             so the clamp test below would be vacuous ({n} px)"
        );
        // Not a hair outside: a violation at the noise level would not be the
        // phenomenon ORCH measured.
        assert!(
            worst > 0.01,
            "violations are trivially small (worst {worst} of span)"
        );
    }

    #[test]
    fn the_reconstruction_never_leaves_the_hull_of_its_inputs() {
        let (bad, n, worst) = hull_violations(Hull::InputRange);
        assert_eq!(
            bad, 0,
            "{bad}/{n} output pixels outside the input hull, worst {worst} of span"
        );
    }

    #[test]
    fn per_level_also_never_leaves_the_hull_of_its_inputs() {
        // `PerLevel` is a strict tightening of `InputRange`, so it inherits the
        // safety property rather than trading it away.
        let (bad, n, worst) = hull_violations(Hull::PerLevel);
        assert_eq!(
            bad, 0,
            "{bad}/{n} output pixels outside the input hull, worst {worst} of span"
        );
    }

    /// Pixels the FINAL level-0 clamp had to rescue, i.e. sitting exactly on the
    /// hull boundary in the output.
    ///
    /// This is the statistic that separates the two clamping modes. Both end up
    /// inside the hull, so counting violations cannot tell them apart -- both
    /// read zero. What `PerLevel` claims is that the excursion is caught at the
    /// coarse level where it is born, so that by the time the reconstruction
    /// reaches level 0 there is far less for the last clamp to do. A pixel
    /// pinned exactly at `lo` or `hi` is one the last clamp rescued.
    fn pinned_to_hull(hull: Hull) -> (usize, usize) {
        let (w, h, nf) = (192usize, 144usize, 8usize);
        let frames: Vec<Vec<f32>> = (0..nf).map(|f| disagreeing_bands(w, h, nf, f)).collect();
        let cfg = MergeConfig {
            hull,
            ..legacy_merge()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for f in &frames {
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        let out = merge.finish(&mut Workspace::new(&sizes))[0].clone();
        let mut pinned = 0usize;
        for i in 0..out.len() {
            let lo = frames.iter().fold(f32::INFINITY, |a, f| a.min(f[i]));
            let hi = frames.iter().fold(f32::NEG_INFINITY, |a, f| a.max(f[i]));
            if (out[i] - lo).abs() < 1e-3 || (out[i] - hi).abs() < 1e-3 {
                pinned += 1;
            }
        }
        (pinned, out.len())
    }

    /// Render the standard disagreeing-bands fixture under an arbitrary config.
    fn render_cfg(cfg: MergeConfig) -> Vec<f32> {
        let (w, h, nf) = (192usize, 144usize, 8usize);
        let frames: Vec<Vec<f32>> = (0..nf).map(|f| disagreeing_bands(w, h, nf, f)).collect();
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for f in &frames {
            fws.next_frame();
            merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        merge.finish(&mut Workspace::new(&sizes))[0].clone()
    }

    fn differing(a: &[f32], b: &[f32]) -> usize {
        a.iter()
            .zip(b)
            .filter(|(x, y)| (*x - *y).abs() > 1e-3)
            .count()
    }

    #[test]
    fn hull_from_level_gates_the_bound_and_is_not_inert() {
        // Commissioning, and it exists because `hull_lambda` shipped WIRED AND
        // INERT: it was plumbed correctly, had a plausible rationale, and moved
        // the output by 0.008% between lambda 2 and lambda 4. That was caught
        // only by rendering a full 400s ladder. A knob that cannot be shown to
        // act in a unit test will be measured as "no effect" and the effect
        // will be attributed to the physics rather than to the plumbing.
        //
        // Both directions are asserted. Raising the floor above every level
        // must reproduce `InputRange` exactly (the bound is fully gated), and
        // the intermediate settings must differ from each other (the gate is
        // not stuck open or shut).
        let base = MergeConfig {
            hull: Hull::PerLevel,
            ..legacy_merge()
        };
        let all = render_cfg(MergeConfig {
            hull_from_level: 1,
            ..base
        });
        let none = render_cfg(MergeConfig {
            hull_from_level: 999,
            ..base
        });
        let flat = render_cfg(MergeConfig {
            hull: Hull::InputRange,
            ..legacy_merge()
        });

        assert_eq!(
            differing(&none, &flat),
            0,
            "hull_from_level past the top level did not fully gate the per-level \
             bound; it is still acting somewhere"
        );
        assert!(
            differing(&all, &none) > 0,
            "the per-level bound is inert: gating it off changed nothing, so \
             every measurement attributed to it would be measuring noise"
        );
    }

    #[test]
    fn hull_low_only_bounds_the_dark_side_alone() {
        // ORCH's acceptance data is one-sided -- 3.01% clipped at hard black
        // and p1 collapsing 8431 -> 110 -- so the low side is the side with a
        // defect and the high side is the side with a cost. This asserts the
        // knob does exactly that and nothing else: every pixel where the two
        // modes disagree must be one the symmetric bound pushed DOWN.
        let base = MergeConfig {
            hull: Hull::PerLevel,
            ..legacy_merge()
        };
        let sym = render_cfg(MergeConfig {
            hull_low_only: false,
            ..base
        });
        let low = render_cfg(MergeConfig {
            hull_low_only: true,
            ..base
        });
        let off = render_cfg(MergeConfig {
            hull_from_level: 999,
            ..base
        });

        // MEASURED, and it redirected the plan. The first version of this test
        // asserted `differing(&sym, &low) > 0` and FAILED: dropping the upper
        // bound changed not one pixel, because on this fixture the per-level
        // bound only ever fires downward. The clamp is already one-sided in
        // practice.
        //
        // The consequence is the useful part. PerLevel's measured 4.7% acuity
        // cost cannot be blamed on the upper bound, since the upper bound never
        // acted -- it is the LOWER bound, the same clamp that fixes the clip.
        // So making the bound one-sided is free and cures nothing, and the knob
        // that can separate the fix from its cost is `hull_from_level`.
        assert_eq!(
            differing(&sym, &low),
            0,
            "the upper per-level bound has become active; the finding that the \
             clamp is one-sided in practice no longer holds and the acuity \
             attribution above must be re-measured"
        );
        for (i, (s, l)) in sym.iter().zip(&low).enumerate() {
            assert!(
                *l >= *s - 1e-3,
                "pixel {i}: dropping the upper bound made the output DARKER \
                 ({l} vs {s}); the two sides are coupled and the knob is not \
                 the one-sided bound it claims to be"
            );
        }
        // Without this the assertion above is satisfied by a bound that does
        // nothing at all, which is the `hull_lambda` failure exactly.
        assert!(
            differing(&low, &off) > 0,
            "the low-side bound is inert too, so this test compares two \
             identical renders and proves nothing"
        );
    }

    #[test]
    fn per_level_leaves_the_final_clamp_less_to_do() {
        // The whole claim of `Hull::PerLevel`, stated as something that can
        // fail. If bounding each level did nothing, the last clamp would rescue
        // the same pixels it always did and these two counts would match.
        let (pinned_flat, n) = pinned_to_hull(Hull::InputRange);
        let (pinned_deep, _) = pinned_to_hull(Hull::PerLevel);
        assert!(
            pinned_flat > 0,
            "the fixture does not exercise the clamp at all ({n} px), so this \
             comparison would be vacuous"
        );
        assert!(
            pinned_deep < pinned_flat,
            "bounding every level did not reduce the work left to the final clamp: \
             {pinned_deep} pinned vs {pinned_flat} of {n} px"
        );
    }

    #[test]
    fn per_level_is_exact_when_every_frame_agrees() {
        // The do-no-harm case. With identical frames the hull is a point at
        // every level, so a correct bound is inert and the output must be the
        // frame itself. A bound that damaged this would be clamping to
        // something other than what the frames actually support.
        let (w, h) = (96usize, 72usize);
        let frame = disagreeing_bands(w, h, 4, 1);
        let cfg = MergeConfig {
            hull: Hull::PerLevel,
            ..legacy_merge()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for _ in 0..5 {
            fws.next_frame();
            merge.add_frame(&[frame.as_slice()], &frame, &var, &mut fws);
        }
        let out = merge.finish(&mut Workspace::new(&sizes))[0].clone();
        let worst = out
            .iter()
            .zip(&frame)
            .fold(0.0f32, |a, (o, f)| a.max((o - f).abs()));
        assert!(
            worst < 1e-2,
            "identical frames did not reconstruct themselves: worst {worst} DN"
        );
    }

    #[test]
    fn the_clamp_is_exact_on_a_single_frame() {
        // The clamp must be inert where the answer is known. With one frame the
        // hull is the frame itself, so `[lo, hi]` is a point and clamping to it
        // is either exact or catastrophic -- there is no middle.
        let (w, h) = (96, 72);
        let img = ramp(w, h);
        let sizes = level_sizes(w, h, MergeConfig::default().bands);
        let mut m = BandMerge::new(w, h, 1, MergeConfig::default());
        let mut fws = FrameWorkspace::new(&sizes, 1);
        m.add_frame(&[&img], &img, &vec![4.0f32; w * h], &mut fws);
        let out = m.finish(&mut Workspace::new(&sizes));
        for (i, (a, b)) in out[0].iter().zip(&img).enumerate() {
            assert_eq!(
                *a, *b,
                "pixel {i}: clamped to {a} from a single input of {b}"
            );
        }
    }

    #[test]
    fn the_hull_survives_chunked_folding() {
        // `absorb` must fold the hull as exactly as it folds the sums, or a
        // chunked render and a serial one are different merges.
        let (w, h, nf) = (128usize, 96usize, 8usize);
        let frames: Vec<Vec<f32>> = (0..nf).map(|f| disagreeing_bands(w, h, nf, f)).collect();
        let cfg = MergeConfig::default();
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![4.0f32; w * h];
        let fold = |range: std::ops::Range<usize>| {
            let mut m = BandMerge::new(w, h, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            for f in range {
                fws.next_frame();
                m.add_frame(&[frames[f].as_slice()], &frames[f], &var, &mut fws);
            }
            m
        };
        let serial = fold(0..nf);
        let mut chunked = fold(0..3);
        chunked.absorb(&fold(3..nf));
        for i in 0..w * h {
            assert_eq!(
                serial.lo[0][i], chunked.lo[0][i],
                "hull floor differs at {i}"
            );
            assert_eq!(
                serial.hi[0][i], chunked.hi[0][i],
                "hull ceiling differs at {i}"
            );
        }
    }

    #[test]
    fn the_clamped_fraction_reports_what_the_clamp_did() {
        // The diagnostic must move with the phenomenon, not merely exist.
        let (w, h, nf) = (192usize, 144usize, 8usize);
        let frames: Vec<Vec<f32>> = (0..nf).map(|f| disagreeing_bands(w, h, nf, f)).collect();
        let sizes = level_sizes(w, h, legacy_merge().bands);
        let mut m = BandMerge::new(w, h, 1, legacy_merge());
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let var = vec![4.0f32; w * h];
        for f in &frames {
            fws.next_frame();
            m.add_frame(&[f.as_slice()], f, &var, &mut fws);
        }
        let frac = m.clamped_fraction(&mut Workspace::new(&sizes), 1.0);
        assert_eq!(frac.len(), 1);
        assert!(
            frac[0] > 0.0,
            "the clamp bound on this stack but reported {}",
            frac[0]
        );

        // And it is silent where nothing is wrong: identical frames have a
        // POINT hull, so the collapse's own float error is formally outside it.
        // That dust is why `clamped_fraction` takes a tolerance -- assert it is
        // dust, then assert the diagnostic is not fooled by it.
        let img = ramp(w, h);
        let mut flat = BandMerge::new(w, h, 1, MergeConfig::default());
        for _ in 0..4 {
            fws.next_frame();
            flat.add_frame(&[&img], &img, &var, &mut fws);
        }
        let raw = flat.clamped_fraction(&mut Workspace::new(&sizes), 0.0);
        let worst = flat.finish(&mut Workspace::new(&sizes))[0]
            .iter()
            .zip(&img)
            .fold(0.0f32, |a, (p, b)| a.max((p - b).abs()));
        assert!(
            worst < 1.0,
            "identical frames reconstructed {worst} DN off, which is not dust"
        );
        assert!(
            raw[0] > 0.0,
            "no dust at tol=0, so this test is not exercising the tolerance"
        );
        let q = flat.clamped_fraction(&mut Workspace::new(&sizes), 1.0);
        assert_eq!(
            q[0], 0.0,
            "the clamp bound on identical frames, reporting {}",
            q[0]
        );
    }

    #[test]
    fn the_hull_is_on_by_default() {
        assert_eq!(MergeConfig::default().hull, Hull::InputRange);
    }

    #[test]
    fn the_base_band_default_is_the_measured_one() {
        // Weighted since 2026-11-02, measured against truth together with
        // pooled evidence: see `pooled_evidence_and_a_weighted_base_remove_the_
        // glow_around_bright_detail` and experiments/image-quality-2026-11-02.
        assert_eq!(MergeConfig::default().base, BaseBand::WeightedFromCoarsest);
        assert!(MergeConfig::default().pooled_evidence);
        assert_eq!(MergeConfig::default().pooled_evidence_ratio, 2.0);
        assert_eq!(MergeConfig::default().exponent, DEFAULT_EXPONENT);
    }

    /// The merge the hull plants were built to break: own-band selection and a
    /// plain-mean base. Its excursions are what the hull modes exist to bound,
    /// so the hull tests keep exercising them on it.
    fn legacy_merge() -> MergeConfig {
        MergeConfig {
            pooled_evidence: false,
            exponent: 2.0,
            base: BaseBand::Mean,
            ..MergeConfig::default()
        }
    }

    /// The arm the default was measured against has to stay reachable and has
    /// to actually differ, or the comparison that chose the default was between
    /// a thing and itself.
    #[test]
    fn the_two_base_bands_are_not_the_same_merge() {
        let (w, h) = (64usize, 64usize);
        let sizes = level_sizes(w, h, 3);
        let var = vec![1.0f32; w * h];
        // Two frames that differ in overall LEVEL, and a detail patch that
        // gives the weighting something to prefer on one side of the frame.
        let mut a = vec![500.0f32; w * h];
        let mut b = vec![900.0f32; w * h];
        for y in 0..h {
            for x in 0..w / 2 {
                a[y * w + x] += if (x + y) % 2 == 0 { 300.0 } else { -300.0 };
            }
            for x in w / 2..w {
                b[y * w + x] += if (x + y) % 2 == 0 { 300.0 } else { -300.0 };
            }
        }
        let run = |base: BaseBand| {
            let cfg = MergeConfig {
                bands: 3,
                base,
                ..Default::default()
            };
            let mut merge = BandMerge::new(w, h, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            for f in [&a, &b] {
                fws.next_frame();
                merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
            }
            merge.finish(&mut Workspace::new(&sizes))[0].clone()
        };
        let mean = run(BaseBand::Mean);
        let weighted = run(BaseBand::WeightedFromCoarsest);
        let diff: f32 = mean
            .iter()
            .zip(&weighted)
            .map(|(m, w)| (m - w).abs())
            .fold(0.0, f32::max);
        assert!(
            diff > 1.0,
            "the two base bands produced the same image (max |diff| = {diff}), \
             so the measurement that chose between them compared nothing"
        );
    }

    /// `mean_coarse` must ship at 0 until a ladder has chosen it, because any
    /// other value changes every rendered byte.
    #[test]
    fn the_mean_coarse_default_cannot_move_a_byte_unmeasured() {
        assert_eq!(MergeConfig::default().mean_coarse, DEFAULT_MEAN_COARSE);
        assert_eq!(DEFAULT_MEAN_COARSE, 0);
    }

    /// A knob that does not change the picture is not a knob. Without this, a
    /// sweep over `mean_coarse` that came back flat would be indistinguishable
    /// from the setting never having been plumbed through at all -- which is
    /// the exact failure this project has shipped three times.
    #[test]
    fn averaging_the_coarse_bands_is_not_the_same_merge() {
        let (w, h, bands) = (64usize, 64usize, 3usize);
        let (a, b) = two_frames_differing_in_level_and_detail(w, h);
        let run = |mean_coarse: usize| {
            run_merge(
                w,
                h,
                bands,
                &a,
                &b,
                MergeConfig {
                    bands,
                    mean_coarse,
                    ..Default::default()
                },
            )
        };
        let selected = run(0);
        let averaged = run(2);
        let diff: f32 = selected
            .iter()
            .zip(&averaged)
            .map(|(s, a)| (s - a).abs())
            .fold(0.0, f32::max);
        assert!(
            diff > 1.0,
            "averaging the two coarsest bands produced the same image as \
             selecting them (max |diff| = {diff}), so the knob is not wired"
        );
    }

    /// The claim in `DEFAULT_MEAN_COARSE` is that zeroing the weight yields
    /// *exactly* a mean rather than a very soft selection. That is a checkable
    /// property, so check it: average every Laplacian band, leave the base at
    /// its default `Mean`, and the reconstruction must be the arithmetic mean
    /// of the input frames to within round-trip error.
    ///
    /// If this ever fails, the fallback is not the fallback it is documented to
    /// be and every conclusion drawn from a `mean_coarse` sweep is void.
    #[test]
    fn averaging_every_band_reconstructs_the_plain_frame_mean() {
        let (w, h, bands) = (64usize, 64usize, 3usize);
        let (a, b) = two_frames_differing_in_level_and_detail(w, h);
        let got = run_merge(
            w,
            h,
            bands,
            &a,
            &b,
            MergeConfig {
                bands,
                // Every Laplacian band averaged; the base is `Mean` by default.
                mean_coarse: bands,
                ..Default::default()
            },
        );
        let worst = got
            .iter()
            .enumerate()
            .map(|(i, g)| (g - 0.5 * (a[i] + b[i])).abs())
            .fold(0.0, f32::max);
        assert!(
            worst < 1e-2,
            "averaging every band did not reconstruct the frame mean \
             (max |diff| = {worst}), so the unweighted fallback is not a mean"
        );
    }

    /// Two frames that differ in overall LEVEL and carry detail on opposite
    /// halves, so both a level-sensitive and a selection-sensitive difference
    /// exist for a merge to get wrong.
    fn two_frames_differing_in_level_and_detail(w: usize, h: usize) -> (Vec<f32>, Vec<f32>) {
        let mut a = vec![500.0f32; w * h];
        let mut b = vec![900.0f32; w * h];
        for y in 0..h {
            for x in 0..w / 2 {
                a[y * w + x] += if (x + y) % 2 == 0 { 300.0 } else { -300.0 };
            }
            for x in w / 2..w {
                b[y * w + x] += if (x + y) % 2 == 0 { 300.0 } else { -300.0 };
            }
        }
        (a, b)
    }

    fn run_merge(
        w: usize,
        h: usize,
        bands: usize,
        a: &[f32],
        b: &[f32],
        cfg: MergeConfig,
    ) -> Vec<f32> {
        let sizes = level_sizes(w, h, bands);
        let var = vec![1.0f32; w * h];
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        for f in [a, b] {
            fws.next_frame();
            merge.add_frame(&[f], f, &var, &mut fws);
        }
        merge.finish(&mut Workspace::new(&sizes))[0].clone()
    }

    // ---- the ensemble gate --------------------------------------------------

    /// Deterministic approximately-normal deviates (sum of 4 uniforms) from
    /// splitmix64. Not an LCG: a power-of-two stride through an LCG (one test
    /// frame is 2^20 draws) correlates successive frames' high bits, which
    /// made "independent" noise frames average to 3.6x the ideal.
    fn ens_normal(state: &mut u64) -> f32 {
        let mut acc = 0.0f32;
        for _ in 0..4 {
            *state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = *state;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            z ^= z >> 31;
            acc += ((z >> 40) as f32) / ((1u64 << 23) as f32) - 1.0;
        }
        acc * 0.866_025_4
    }

    /// Noise as a resampled frame carries it: white deviates of variance
    /// `sigma^2` passed through a separable `[1, 2, 1] / 4`, which correlates
    /// neighbours the way interpolation does and gives the smoothed band
    /// energy the heavier tail measured on real warped frames.
    fn ens_noise(w: usize, h: usize, sigma: f32, state: &mut u64) -> Vec<f32> {
        let white: Vec<f32> = (0..w * h).map(|_| sigma * ens_normal(state)).collect();
        let at = |x: isize, y: isize| {
            white[(y.clamp(0, h as isize - 1) as usize) * w + x.clamp(0, w as isize - 1) as usize]
        };
        let mut out = vec![0.0f32; w * h];
        for y in 0..h as isize {
            for x in 0..w as isize {
                let mut acc = 0.0;
                for (dy, a) in [(-1isize, 1.0f32), (0, 2.0), (1, 1.0)] {
                    for (dx, b) in [(-1isize, 1.0f32), (0, 2.0), (1, 1.0)] {
                        acc += a * b * at(x + dx, y + dy);
                    }
                }
                out[y as usize * w + x as usize] = acc / 16.0;
            }
        }
        out
    }

    /// Fold `frames` as the CLI folds warped frames: each with its own probe,
    /// an independent realisation of the same noise through the same pyramid,
    /// which supplies that frame's measured floor and its null for the
    /// ensemble gate.
    fn ens_fold(frames: &[Vec<f32>], sigma: f32, w: usize, h: usize, ensemble: bool) -> Vec<f32> {
        // Three bands keep every selected level of a test-sized image large
        // enough for a measured null window, as every level is on a real frame.
        let cfg = MergeConfig {
            bands: 3,
            ensemble,
            significance_scale: 0.0,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let var = vec![sigma * sigma; w * h];
        let mut merge = BandMerge::new(w, h, 1, cfg);
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let mut ws = Workspace::new(&sizes);
        let mut st = 0xABCDu64;
        for f in frames {
            let noise = ens_noise(w, h, sigma, &mut st);
            let mut pyr = Pyramid::zeros(&sizes);
            pyr.build(&noise, &mut ws);
            let beta: Vec<f32> = (0..sizes.len() - 1)
                .map(|k| {
                    let lv = pyr.level(k);
                    lv.iter().map(|v| v * v).sum::<f32>() / lv.len() as f32 / (sigma * sigma)
                })
                .collect();
            let levels: Vec<&[f32]> = (0..sizes.len() - 1).map(|k| pyr.level(k)).collect();
            merge.add_null_frame(&levels, &beta, sigma * sigma);
            fws.next_frame();
            merge.add_frame_with_gain(&[f.as_slice()], f, &var, Some(&beta), &mut fws);
        }
        merge.finish(&mut ws)[0].clone()
    }

    #[test]
    fn the_fused_level_sweep_is_bit_identical_to_the_general_route() {
        let (w, h, sigma) = (96usize, 72usize, 3.0f32);
        let mut st = 0x5EED_u64;
        let frames: Vec<Vec<f32>> = (0..5)
            .map(|f| {
                let noise = ens_noise(w, h, sigma, &mut st);
                (0..w * h)
                    .map(|i| {
                        let (x, y) = ((i % w) as f32, (i / w) as f32);
                        let sharp = 40.0 * ((x * 0.9 + f as f32).sin() * (y * 0.7).cos());
                        200.0
                            + if (x as usize / 24) % 5 == f {
                                sharp
                            } else {
                                0.0
                            }
                            + noise[i]
                    })
                    .collect()
            })
            .collect();
        let var: Vec<f32> = (0..w * h)
            .map(|i| sigma * sigma * (0.5 + (i % 7) as f32 * 0.3))
            .collect();
        let run = |cfg: MergeConfig, general: bool| -> Vec<u32> {
            FORCE_GENERAL_ROUTE.with(|f| f.set(general));
            let sizes = level_sizes(w, h, cfg.bands);
            let mut merge = BandMerge::new(w, h, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            let mut ws = Workspace::new(&sizes);
            let beta = vec![0.37f32, 0.11, 0.05];
            for f in &frames {
                fws.next_frame();
                merge.add_frame_with_gain(&[f.as_slice()], f, &var, Some(&beta), &mut fws);
            }
            FORCE_GENERAL_ROUTE.with(|f| f.set(false));
            merge.finish(&mut ws)[0]
                .iter()
                .map(|v| v.to_bits())
                .collect()
        };
        for ensemble in [true, false] {
            for significance_scale in [0.0, 1.0] {
                for admission in [AdmissionMode::HardFloor, AdmissionMode::FloorPedestalV1] {
                    let pedestal = admission == AdmissionMode::FloorPedestalV1;
                    if pedestal && significance_scale != 0.0 {
                        continue; // The pedestal arm refuses a significance floor.
                    }
                    let cfg = MergeConfig {
                        bands: 3,
                        ensemble,
                        significance_scale,
                        admission,
                        pooled_evidence: true,
                        base: if pedestal {
                            BaseBand::Mean
                        } else {
                            MergeConfig::default().base
                        },
                        ..Default::default()
                    };
                    assert_eq!(
                        run(cfg, false),
                        run(cfg, true),
                        "ensemble {ensemble} significance {significance_scale} {admission:?}"
                    );
                }
            }
        }
    }

    /// Interior standard deviation, and the least-squares slope of `img` on
    /// `truth` (both mean-removed) over the same interior.
    fn ens_stats(img: &[f32], truth: &[f32], w: usize, h: usize) -> (f32, f32) {
        let idx: Vec<usize> = (10..h - 10)
            .flat_map(|y| (10..w - 10).map(move |x| y * w + x))
            .collect();
        let n = idx.len() as f32;
        let mi = idx.iter().map(|&i| img[i]).sum::<f32>() / n;
        let mt = idx.iter().map(|&i| truth[i]).sum::<f32>() / n;
        let sd = (idx.iter().map(|&i| (img[i] - mi).powi(2)).sum::<f32>() / n).sqrt();
        let cov = idx
            .iter()
            .map(|&i| (img[i] - mi) * (truth[i] - mt))
            .sum::<f32>();
        let vt = idx.iter().map(|&i| (truth[i] - mt).powi(2)).sum::<f32>();
        (sd, if vt > 0.0 { cov / vt } else { 0.0 })
    }

    #[test]
    fn the_ensemble_gate_averages_noise_the_per_frame_gate_lets_one_frame_select() {
        // Across many frames of pure (resampling-correlated) noise some frame
        // clears the per-frame gate at most coefficients and is selected, so
        // the merge keeps single-frame noise. Judged as an ensemble nothing
        // stands out, and the coefficient becomes the plain mean.
        let (w, h, n, sigma) = (512usize, 512usize, 64usize, 10.0f32);
        let mut st = 99u64;
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|_| {
                ens_noise(w, h, sigma, &mut st)
                    .iter()
                    .map(|v| 500.0 + v)
                    .collect()
            })
            .collect();
        let flat = vec![500.0f32; w * h];
        let (single, _) = ens_stats(&frames[0], &flat, w, h);
        let (off, _) = ens_stats(&ens_fold(&frames, sigma, w, h, false), &flat, w, h);
        let (on, _) = ens_stats(&ens_fold(&frames, sigma, w, h, true), &flat, w, h);
        let ideal = single / (n as f32).sqrt();
        assert!(
            off > 4.0 * ideal,
            "control: the per-frame gate no longer selects noise: off {off}, ideal {ideal}"
        );
        assert!(
            on < 2.0 * ideal && on < 0.5 * off,
            "ensemble gate did not average pure noise: on {on}, off {off}, ideal {ideal}"
        );
    }

    #[test]
    fn the_ensemble_gate_keeps_detail_that_one_frame_holds_sharply() {
        // A texture in exactly one frame of many, over noise. It adds nothing
        // coherent across frames (m = 1), so only dominance can keep it.
        let (w, h, n, sigma) = (96usize, 96usize, 61usize, 4.0f32);
        let mut st = 7u64;
        let texture: Vec<f32> = (0..w * h).map(|_| 12.0 * ens_normal(&mut st)).collect();
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|i| {
                let a = if i == 30 { 1.0 } else { 0.0 };
                let noise = ens_noise(w, h, sigma, &mut st);
                (0..w * h)
                    .map(|j| 500.0 + a * texture[j] + noise[j])
                    .collect()
            })
            .collect();
        let (_, off) = ens_stats(&ens_fold(&frames, sigma, w, h, false), &texture, w, h);
        let (_, on) = ens_stats(&ens_fold(&frames, sigma, w, h, true), &texture, w, h);
        assert!(
            off > 0.5,
            "control: the merge did not find the sharp frame: slope {off}"
        );
        assert!(
            on > 0.97 * off,
            "ensemble gate lost single-frame detail: slope on {on}, off {off}"
        );
    }

    #[test]
    fn the_ensemble_gate_keeps_weak_detail_shared_by_a_subset_of_frames() {
        // Weak texture in 12 of 60 frames; the others see none of it. No frame
        // dominates, so the energy tests read noise, and a plain mean would
        // attenuate the texture to 12/60. It adds coherently across the frames
        // that hold it, and the coherence test must keep it.
        let (w, h, n, sigma) = (96usize, 96usize, 60usize, 10.0f32);
        let mut st = 3u64;
        let texture: Vec<f32> = (0..w * h).map(|_| 6.0 * ens_normal(&mut st)).collect();
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|i| {
                let a = if (24..36).contains(&i) { 1.0 } else { 0.0 };
                let noise = ens_noise(w, h, sigma, &mut st);
                (0..w * h)
                    .map(|j| 500.0 + a * texture[j] + noise[j])
                    .collect()
            })
            .collect();
        let (_, off) = ens_stats(&ens_fold(&frames, sigma, w, h, false), &texture, w, h);
        let (_, on) = ens_stats(&ens_fold(&frames, sigma, w, h, true), &texture, w, h);
        assert!(
            on > 0.9 * off,
            "ensemble gate averaged away weak shared detail: slope on {on}, off {off}"
        );
    }

    #[test]
    fn the_ensemble_gate_absorbs_chunks_like_one_fold() {
        let (w, h, n, sigma) = (64usize, 48usize, 40usize, 6.0f32);
        let var = vec![sigma * sigma; w * h];
        let mut st = 11u64;
        let texture: Vec<f32> = (0..w * h).map(|_| 10.0 * ens_normal(&mut st)).collect();
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|i| {
                let a = (-((i as f32 - 20.0).powi(2)) / 8.0).exp();
                (0..w * h)
                    .map(|j| 400.0 + a * texture[j] + sigma * ens_normal(&mut st))
                    .collect()
            })
            .collect();
        let cfg = MergeConfig {
            bands: 4,
            ensemble: true,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let fold = |range: std::ops::Range<usize>| {
            let mut merge = BandMerge::new(w, h, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            for f in &frames[range] {
                fws.next_frame();
                merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
            }
            merge
        };
        let whole = fold(0..n).finish(&mut Workspace::new(&sizes))[0].clone();
        let mut a = fold(0..17);
        a.absorb(&fold(17..n));
        let parts = a.finish(&mut Workspace::new(&sizes))[0].clone();
        let worst = whole
            .iter()
            .zip(&parts)
            .map(|(x, y)| (x - y).abs())
            .fold(0.0f32, f32::max);
        assert!(
            worst < 1e-2,
            "absorbed ensemble merge differs by {worst} DN"
        );
    }

    /// Survey 2026-12-05 E3: pure noise in every frame, so every
    /// coefficient sits at its null. Told the right variance the band-0
    /// figure reads about 1; told twice it, half (the review's plant).
    #[test]
    fn the_measured_noise_unit_reads_the_model_error() {
        let (w, h, n, sigma) = (96usize, 96usize, 24usize, 10.0f32);
        let mut st = 11u64;
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|_| {
                ens_noise(w, h, sigma, &mut st)
                    .iter()
                    .map(|v| 500.0 + v)
                    .collect()
            })
            .collect();
        let unit = |scale: f32| {
            let cfg = MergeConfig {
                bands: 3,
                ensemble: true,
                significance_scale: 0.0,
                ..Default::default()
            };
            let sizes = level_sizes(w, h, cfg.bands);
            let var = vec![scale * sigma * sigma; w * h];
            let mut merge = BandMerge::new(w, h, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            let mut ws = Workspace::new(&sizes);
            let mut st = 0xABCDu64;
            for f in &frames {
                let noise = ens_noise(w, h, sigma, &mut st);
                let mut pyr = Pyramid::zeros(&sizes);
                pyr.build(&noise, &mut ws);
                let beta: Vec<f32> = (0..sizes.len() - 1)
                    .map(|k| {
                        let lv = pyr.level(k);
                        lv.iter().map(|v| v * v).sum::<f32>() / lv.len() as f32 / (sigma * sigma)
                    })
                    .collect();
                let levels: Vec<&[f32]> = (0..sizes.len() - 1).map(|k| pyr.level(k)).collect();
                merge.add_null_frame(&levels, &beta, sigma * sigma);
                fws.next_frame();
                merge.add_frame_with_gain(&[f.as_slice()], f, &var, Some(&beta), &mut fws);
            }
            let report = merge.finish_plan().report.expect("the gate ran");
            report[0].noise_unit.expect("coefficients at their null")
        };
        let (one, two) = (unit(1.0), unit(2.0));
        assert!((0.8..1.25).contains(&one), "right variance: {one}");
        assert!(
            (two / one - 0.5).abs() < 0.02,
            "doubled variance: {two} against {one}"
        );
    }

    #[test]
    fn the_noise_unit_floor_is_one_unless_switched_on() {
        assert_eq!(noise_unit_min_from(None), 1.0);
        assert_eq!(noise_unit_min_from(Some("off".into())), 1.0);
        assert_eq!(noise_unit_min_from(Some("on".into())), NOISE_UNIT_MIN_E1);
        assert_eq!(noise_unit_min_from(Some(" 0.25 ".into())), 0.25);
        assert!(std::panic::catch_unwind(|| noise_unit_min_from(Some("0".into()))).is_err());
        assert!(std::panic::catch_unwind(|| noise_unit_min_from(Some("low".into()))).is_err());
    }

    #[test]
    fn the_coherence_thresholds_scale_with_depth_beyond_the_reference() {
        assert_eq!(ensemble_n_ref_from(None), Some(ENSEMBLE_N_REF_DEFAULT));
        assert_eq!(ensemble_n_ref_from(Some("on".into())), Some(17.0));
        assert_eq!(ensemble_n_ref_from(Some(" off ".into())), None);
        assert_eq!(ensemble_n_ref_from(Some("23".into())), Some(23.0));
        assert!(std::panic::catch_unwind(|| ensemble_n_ref_from(Some("1".into()))).is_err());
        assert!(std::panic::catch_unwind(|| ensemble_n_ref_from(Some("deep".into()))).is_err());
        let t = (2.5, 3.0);
        assert_eq!(depth_scaled(t, 135, None), t);
        assert_eq!(depth_scaled(t, 10, Some(17.0)), t);
        assert_eq!(depth_scaled(t, 17, Some(17.0)), t);
        assert_eq!(depth_scaled(t, 68, Some(17.0)), (7.0, 9.0));
    }

    #[test]
    fn the_ensemble_thresholds_are_deterministic_and_ordered() {
        let a = dominance_null(150, 9.5).ramp();
        assert_eq!(a, dominance_null(150, 9.5).ramp());
        assert!(1.0 < a.0 && a.0 < a.1, "{a:?}");
        // More frames: the strongest of them stands further above the rest.
        assert!(dominance_null(300, 9.5).ramp().0 > dominance_null(20, 9.5).ramp().0);
        // Heavier-tailed noise (fewer degrees of freedom): higher thresholds.
        assert!(dominance_null(150, 6.0).ramp().0 > a.0);
        let c = chi2_null(9.5).ramp();
        assert_eq!(c, chi2_null(9.5).ramp());
        assert!(1.0 < c.0 && c.0 < c.1, "{c:?}");
        // A sparse measured null is carried up the parametric tail from the
        // highest percentile it supports, preserving its measured scale.
        let p = chi2_null(9.5);
        let sparse: Vec<f32> = (0..3_000)
            .map(|i| 2.0 * p.quantile((i as f64 + 0.5) / 3_000.0))
            .collect();
        let (lo, _) = quantile_pair(sparse, &p).unwrap();
        assert!(
            (lo / (2.0 * p.ramp().0) - 1.0).abs() < 0.1,
            "{lo} vs {}",
            2.0 * p.ramp().0
        );
    }

    #[test]
    fn the_box_mean_matches_a_direct_sum() {
        let sz = LevelSize {
            width: 9,
            height: 7,
        };
        let src: Vec<f32> = (0..63).map(|i| ((i * 37) % 11) as f32).collect();
        let mut fast = src.clone();
        box_smooth(&mut fast, sz, 2);
        for y in 0..7usize {
            for x in 0..9usize {
                let (mut s, mut c) = (0.0f32, 0.0f32);
                for yy in y.saturating_sub(2)..(y + 3).min(7) {
                    for xx in x.saturating_sub(2)..(x + 3).min(9) {
                        s += src[yy * 9 + xx];
                        c += 1.0;
                    }
                }
                // Separable truncated means equal the 2-D truncated mean.
                assert!((fast[y * 9 + x] - s / c).abs() < 1e-4, "({x},{y})");
            }
        }
    }

    /// Separable Gaussian blur with clamped borders (test-only).
    fn halo_blur(img: &[f32], w: usize, h: usize, sigma: f32) -> Vec<f32> {
        let r = (3.0 * sigma).ceil() as isize;
        let k: Vec<f32> = (-r..=r)
            .map(|i| (-(i * i) as f32 / (2.0 * sigma * sigma)).exp())
            .collect();
        let sum: f32 = k.iter().sum();
        let pass = |src: &[f32], horizontal: bool| -> Vec<f32> {
            let mut out = vec![0.0f32; w * h];
            for y in 0..h as isize {
                for x in 0..w as isize {
                    let mut acc = 0.0;
                    for (t, kv) in (-r..=r).zip(&k) {
                        let (xx, yy) = if horizontal {
                            ((x + t).clamp(0, w as isize - 1), y)
                        } else {
                            (x, (y + t).clamp(0, h as isize - 1))
                        };
                        acc += kv * src[yy as usize * w + xx as usize];
                    }
                    out[y as usize * w + x as usize] = acc / sum;
                }
            }
            out
        };
        pass(&pass(img, true), false)
    }

    #[test]
    fn pooled_evidence_and_a_weighted_base_remove_the_glow_around_bright_detail() {
        // Bright bars on dark ground, the left half in focus at frame 10 and
        // the right half at frame 30. In every other frame each half's bars are
        // blurred, spreading light into the dark ground beside them. A merge
        // that selects coarse bands on their own (focus-blind) energy and
        // averages the base over every frame paints that light back in as a
        // glow; the dark ground of the truth is level.
        let (w, h, n, sigma) = (192usize, 128usize, 41usize, 2.0f32);
        let truth: Vec<f32> = (0..w * h)
            .map(|j| {
                if (j % w) % 32 < 5 && (j / w) % 64 > 8 {
                    1000.0
                } else {
                    20.0
                }
            })
            .collect();
        let mut st = 5u64;
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|i| {
                let left = halo_blur(&truth, w, h, 0.6 + 1.2 * (i as f32 - 10.0).abs());
                let right = halo_blur(&truth, w, h, 0.6 + 1.2 * (i as f32 - 30.0).abs());
                (0..w * h)
                    .map(|j| if j % w < w / 2 { left[j] } else { right[j] } + sigma * ens_normal(&mut st))
                    .collect()
            })
            .collect();
        let var = vec![sigma * sigma; w * h];
        let fold_ratio = |pooled: bool, base: BaseBand, exponent: f32, ratio: f32| {
            let cfg = MergeConfig {
                bands: 6,
                pooled_evidence: pooled,
                pooled_evidence_ratio: ratio,
                base,
                exponent,
                ensemble: true,
                ..Default::default()
            };
            let sizes = level_sizes(w, h, cfg.bands);
            let mut merge = BandMerge::new(w, h, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            for f in &frames {
                fws.next_frame();
                merge.add_frame(&[f.as_slice()], f, &var, &mut fws);
            }
            merge.finish(&mut Workspace::new(&sizes))[0].clone()
        };
        let fold = |pooled: bool, base: BaseBand, exponent: f32| fold_ratio(pooled, base, exponent, 1.0);
        // Dark ground 3..14 px from a bar, away from the depth seam and borders.
        let ground = |j: usize| {
            let (x, y) = (j % w, j / w);
            let d = (x % 32).saturating_sub(4);
            truth[j] < 100.0
                && (3..14).contains(&d)
                && (16..h - 8).contains(&y)
                && (16..w - 16).contains(&x)
                && !(w / 2 - 12..w / 2 + 12).contains(&x)
        };
        let glow = |img: &[f32]| {
            let v: Vec<f32> = (0..w * h)
                .filter(|&j| ground(j))
                .map(|j| img[j] - truth[j])
                .collect();
            v.iter().sum::<f32>() / v.len() as f32
        };
        let bars = |img: &[f32]| {
            let v: Vec<f32> = (0..w * h)
                .filter(|&j| truth[j] > 100.0 && (j / w) % 64 > 12 && (j % w) % 32 == 2)
                .map(|j| img[j])
                .collect();
            v.iter().sum::<f32>() / v.len() as f32
        };
        let before = fold(false, BaseBand::Mean, 2.0);
        let after = fold(true, BaseBand::WeightedFromCoarsest, 2.0);
        let (g0, g1) = (glow(&before), glow(&after));
        assert!(
            g0 > 5.0,
            "control: the focus-blind merge drew no glow ({g0})"
        );
        assert!(
            g1 < 0.5 * g0,
            "glow beside bright detail: before {g0}, after {g1}"
        );
        // Coarse bands chosen from defocused frames also dim narrow bright
        // detail; the bars' level error against truth must fall substantially.
        let (e0, e1) = (1000.0 - bars(&before), 1000.0 - bars(&after));
        assert!(e1 < 0.6 * e0, "bar level error: before {e0}, after {e1}");
        // With pooled evidence a coarse band selects on focus, so the sharper
        // default coarse exponent follows focus further: the bars recover more
        // of their level and the ground gains no glow.
        let sharper = fold(true, BaseBand::WeightedFromCoarsest, DEFAULT_EXPONENT);
        let (g2, e2) = (glow(&sharper), 1000.0 - bars(&sharper));
        // Measured: glow 2.0 -> 0.94 DN, bar error 33 -> 8.6 DN.
        assert!(g2 <= g1, "glow at the default exponent: {g1} at 2, {g2} at {DEFAULT_EXPONENT}");
        assert!(e2 < 0.5 * e1, "bar level error: {e1} at 2, {e2} at {DEFAULT_EXPONENT}");
    }

    #[test]
    fn pooled_levels_is_the_total_weight_of_the_pooled_levels() {
        for ratio in [1.0f32, 1.5, 2.0, 4.0] {
            for k in 0..8 {
                let direct: f32 = (0..=k).map(|j| ratio.powi((k - j) as i32)).sum();
                assert!((pooled_levels(ratio, k) - direct).abs() <= 1e-4 * direct, "ratio {ratio} k {k}");
            }
        }
    }

    /// Survey Q26 noise follow-up: the weight dump's buffers on, as
    /// [`WEIGHT_DUMP_ENV`] would allocate them (set directly: a process-wide
    /// variable would turn the dump on for every test running beside this).
    fn with_dump(mut merge: BandMerge) -> BandMerge {
        let sizes = merge.sizes.clone();
        merge.dmax = sizes.iter().map(|s| vec![0.0f32; s.pixels()]).collect();
        merge.darg = sizes.iter().map(|s| vec![-1i32; s.pixels()]).collect();
        merge.dsq = sizes.iter().map(|s| vec![0.0f64; s.pixels()]).collect();
        merge.dztile = vec![Vec::new(); DUMP_Z_LEVELS.min(sizes.len() - 1)];
        merge
    }

    /// Fold `frames[range]` of flat ground, each frame's noise `real[i]` (an
    /// SD) gated against a model of SD `model[i]` (its variance plane and its
    /// probe), labelled by index. The probe is the CLI's: the model's noise
    /// through the same pyramid.
    fn q26_fold(
        frames: &[Vec<f32>],
        model: &[f32],
        range: std::ops::Range<usize>,
        w: usize,
        h: usize,
        dump: bool,
    ) -> BandMerge {
        let cfg = MergeConfig {
            bands: 3,
            ensemble: true,
            significance_scale: 0.0,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let merge = BandMerge::new(w, h, 1, cfg);
        let mut merge = if dump { with_dump(merge) } else { merge };
        let mut fws = FrameWorkspace::new(&sizes, 1);
        let mut ws = Workspace::new(&sizes);
        let mut st = 0x5126u64 + range.start as u64;
        for i in range {
            let sigma = model[i];
            let var = vec![sigma * sigma; w * h];
            let noise = ens_noise(w, h, sigma, &mut st);
            let mut pyr = Pyramid::zeros(&sizes);
            pyr.build(&noise, &mut ws);
            let beta: Vec<f32> = (0..sizes.len() - 1)
                .map(|k| {
                    let lv = pyr.level(k);
                    lv.iter().map(|v| v * v).sum::<f32>() / lv.len() as f32 / (sigma * sigma)
                })
                .collect();
            let levels: Vec<&[f32]> = (0..sizes.len() - 1).map(|k| pyr.level(k)).collect();
            merge.add_null_frame(&levels, &beta, sigma * sigma);
            fws.next_frame();
            merge.label_next_frame(i);
            let f = &frames[i];
            merge.add_frame_with_gain(&[f.as_slice()], f, &var, Some(&beta), &mut fws);
        }
        merge
    }

    /// Per frame (by label), its mean `ztile` over level `k`; and the share of
    /// level `k`'s coefficients the ensemble gate leaves selecting (blend over
    /// one half) whose winner is in `planted`.
    fn q26_read(m: &BandMerge, k: usize, planted: &[usize]) -> (Vec<f32>, f64) {
        let n = m.frames as usize;
        assert_eq!(m.dlabel.len(), n, "every folded frame labelled");
        let rows = &m.dztile[k];
        let per = rows.len() / n;
        assert_eq!(per * n, rows.len());
        let mut z = vec![0.0f32; n];
        for (pos, label) in m.dlabel.iter().enumerate() {
            let r = &rows[pos * per..(pos + 1) * per];
            z[*label as usize] = r.iter().sum::<f32>() / per as f32;
        }
        let blend = m.ensemble_blend_level(k).expect("the gate judges this level");
        let sz = m.sizes[k];
        let (mut sel, mut hit) = (0usize, 0usize);
        // The interior: the pyramid's edges carry boundary energy.
        for y in 8..sz.height - 8 {
            for x in 8..sz.width - 8 {
                let i = y * sz.width + x;
                let a = m.darg[k][i];
                if blend[i] > 0.5 && a >= 0 {
                    sel += 1;
                    hit += usize::from(planted.contains(&(m.dlabel[a as usize] as usize)));
                }
            }
        }
        (z, hit as f64 / sel.max(1) as f64)
    }

    #[test]
    fn the_weight_dump_names_the_noisier_frames_that_win_plain_ground() {
        // 40 planes of flat ground gated against one model. Most carry half
        // the model's variance (assembled four-shot planes); four carry all
        // of it (single exposures). The dump must read the four at twice the
        // others in their own noise units and name them as the winners where
        // the ensemble gate selects. Folded in two parts absorbed out of
        // order, so only the labels can say which frame won.
        let (w, h, n, sigma) = (192usize, 192usize, 40usize, 10.0f32);
        let planted = [5usize, 13, 26, 34];
        let real = |noisy: &[usize]| -> Vec<f32> {
            (0..n)
                .map(|i| {
                    if noisy.contains(&i) {
                        sigma
                    } else {
                        sigma * std::f32::consts::FRAC_1_SQRT_2
                    }
                })
                .collect()
        };
        let frames_for = |sd: &[f32]| -> Vec<Vec<f32>> {
            let mut st = 77u64;
            sd.iter()
                .map(|s| {
                    ens_noise(w, h, *s, &mut st)
                        .iter()
                        .map(|v| 600.0 + v)
                        .collect()
                })
                .collect()
        };
        let model = vec![sigma; n];
        let fold = |frames: &[Vec<f32>], model: &[f32]| {
            let mut m = q26_fold(frames, model, 20..n, w, h, true);
            m.absorb(&q26_fold(frames, model, 0..20, w, h, true));
            m
        };
        let mixed = frames_for(&real(&planted));
        let m = fold(&mixed, &model);
        assert_eq!(m.dlabel[0], 20, "the absorbed order is not the stack's");
        let (z, share) = q26_read(&m, 0, &planted);
        let zp = planted.iter().map(|&i| z[i]).sum::<f32>() / 4.0;
        let za = (0..n).filter(|i| !planted.contains(i)).map(|i| z[i]).sum::<f32>() / 36.0;
        assert!(
            (zp / za - 2.0).abs() < 0.2,
            "planted frames' noise in model units {zp}, the others' {za}"
        );
        eprintln!("q26 dump: planted z {zp:.3}, others {za:.3}, planted share of winners {share:.3}");
        // Measured when written: 4 of 40 frames hold most of the winners.
        assert!(share > 0.5, "planted frames win {share} of selected coefficients");

        // The failing input's null: every frame alike. The same four frames
        // then win about their share, 4 / 40.
        let alike = frames_for(&real(&[]));
        let (z0, null) = q26_read(&fold(&alike, &model), 0, &planted);
        eprintln!("q26 dump: null share {null:.3}");
        assert!(null < 0.2, "a null names the planted frames: {null}");
        let spread = z0.iter().cloned().fold(0.0f32, f32::max)
            / z0.iter().cloned().fold(f32::INFINITY, f32::min);
        assert!(spread < 1.3, "null frames' noise in model units spread {spread}");

        // The model change: each frame gated at its own noise (the assembled
        // planes' model at half the variance). The planted frames stop
        // winning, and the dump reads every frame alike.
        let own = real(&planted);
        let (z1, fixed) = q26_read(&fold(&mixed, &own), 0, &planted);
        eprintln!("q26 dump: own-noise share {fixed:.3}");
        assert!(fixed < 0.2, "frames at their own noise still name the planted ones: {fixed}");
        let spread = z1.iter().cloned().fold(0.0f32, f32::max)
            / z1.iter().cloned().fold(f32::INFINITY, f32::min);
        assert!(spread < 1.3, "own-noise frames' noise in model units spread {spread}");
    }

    #[test]
    fn the_weight_dump_changes_no_pixel_and_writes_its_labels() {
        let (w, h, n, sigma) = (96usize, 96usize, 12usize, 8.0f32);
        let mut st = 5u64;
        let frames: Vec<Vec<f32>> = (0..n)
            .map(|_| ens_noise(w, h, sigma, &mut st).iter().map(|v| 300.0 + v).collect())
            .collect();
        let model = vec![sigma; n];
        let sizes = level_sizes(w, h, 3);
        let bits = |m: &BandMerge| -> Vec<u32> {
            m.finish(&mut Workspace::new(&sizes))[0]
                .iter()
                .map(|v| v.to_bits())
                .collect()
        };
        let plain = q26_fold(&frames, &model, 0..n, w, h, false);
        let mut dumped = q26_fold(&frames, &model, 6..n, w, h, true);
        dumped.absorb(&q26_fold(&frames, &model, 0..6, w, h, true));
        let mut plain_parts = q26_fold(&frames, &model, 6..n, w, h, false);
        plain_parts.absorb(&q26_fold(&frames, &model, 0..6, w, h, false));
        assert_eq!(bits(&plain_parts), bits(&dumped), "the dump moved a pixel");
        assert!(plain.dlabel.is_empty() && plain.dztile.is_empty());
        let dir = std::env::temp_dir().join(format!("strehl-q26-dump-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let prefix = dir.join("d").to_string_lossy().into_owned();
        dumped.dump_weights_to(&prefix);
        let dims = std::fs::read_to_string(format!("{prefix}-dims.json")).unwrap();
        assert!(
            dims.contains("\"labels\":[6,7,8,9,10,11,0,1,2,3,4,5]"),
            "{dims}"
        );
        let z = std::fs::read(format!("{prefix}-b0-ztile.f32")).unwrap();
        let (_, tx, ty) = dump_tile_grid(sizes[0], 0);
        assert_eq!(z.len(), 4 * n * tx * ty);
        assert!(std::path::Path::new(&format!("{prefix}-b0-blend.f32")).is_file());
        // A merge whose frames were not all labelled says so.
        let mut unlabelled = q26_fold(&frames, &model, 0..n, w, h, true);
        unlabelled.dlabel.pop();
        unlabelled.dump_weights_to(&prefix);
        let dims = std::fs::read_to_string(format!("{prefix}-dims.json")).unwrap();
        assert!(dims.contains("\"labels\":null"), "{dims}");
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn z_tile_means_average_each_tile_in_noise_units() {
        let sz = LevelSize {
            width: 5,
            height: 3,
        };
        // Energy 8 over variance 2 at beta 2: z = 2; one cell at 4 times.
        let mut e = vec![8.0f32; 15];
        e[0] = 32.0;
        let v = vec![2.0f32; 15];
        let z = z_tile_means(&e, &v, sz, 2.0, 1.0, 2);
        // Tiles 2 x 2 over a 5 x 3 grid: 3 across, 2 down, edges partial.
        assert_eq!(z.len(), 6);
        assert!((z[0] - (8.0 + 3.0 * 2.0) / 4.0).abs() < 1e-6, "{z:?}");
        assert!(z[1..].iter().all(|v| (v - 2.0).abs() < 1e-6), "{z:?}");
        // A variance under one noise unit is floored as the gate floors it.
        let z = z_tile_means(&[3.0; 15], &[0.0; 15], sz, 2.0, 1.0, 5);
        assert_eq!(z, vec![3.0]);
    }
}
